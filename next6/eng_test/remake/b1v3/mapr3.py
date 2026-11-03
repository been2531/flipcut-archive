"""mapr3 — satellite map renderer (skia + numpy), FlipCut country series.
Base: Sentinel-2 cloudless 2016 (EOX, CC BY 4.0) + Terrain Tiles hillshade (Mapzen/AWS: SRTM, GMTED, ETOPO1)
      + NASA Blue Marble bathymetry ocean; Natural Earth vectors. Mosaics are web-mercator so every layer is an affine skia draw."""
import math, json, pickle, os, sys, re, numpy as np, skia
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
W,H,FPS=1080,1920,30
CY=880
try:
    _GT = os.path.join(os.environ.get("FLIPCUT_ROOT", "/workspace/next6"), "eng_test", "geo_template")
    if _GT not in sys.path:
        sys.path.insert(0, _GT)
    from fc_paths import MAPS3, ENG_TEST
    M3 = MAPS3
    D = os.path.join(ENG_TEST, "b1")
except Exception:
    M3 = "/workspace/next6/eng_test/maps3"
    D = "/workspace/next6/eng_test/b1"
FONTS="/usr/share/fonts/truetype/sand-box/google"
TF_LAB=skia.Typeface.MakeFromFile(f"{FONTS}/Montserrat/static/Montserrat-ExtraBold.ttf") if os.path.exists(f"{FONTS}/Montserrat/static/Montserrat-ExtraBold.ttf") else skia.Typeface.MakeFromFile(f"{FONTS}/Poppins/Poppins-ExtraBold.ttf")
TF_CAP=skia.Typeface.MakeFromFile(f"{FONTS}/Poppins/Poppins-SemiBold.ttf")
TF_NUM=skia.Typeface.MakeFromFile(f"{FONTS}/Poppins/Poppins-Black.ttf")
def merc(lon,lat):
    lat=np.clip(lat,-85,85); return np.radians(lon), np.log(np.tan(np.pi/4+np.radians(lat)/2))
def mview(lon,lat,s):
    x,y=merc(lon,lat); return (float(x),float(y),float(s))
def lerpview(a,b,t):
    s=math.exp(math.log(a[2])+(math.log(b[2])-math.log(a[2]))*t)
    w=t if abs(1/a[2]-1/b[2])<1e-12 else (1/a[2]-1/s)/(1/a[2]-1/b[2])
    dx=((b[0]-a[0]+math.pi)%(2*math.pi))-math.pi
    cx=((a[0]+dx*w+math.pi)%(2*math.pi))-math.pi
    return (cx, a[1]+(b[1]-a[1])*w, s)
def to_screen(view,lon,lat):
    cx,cy,s=view[:3]; x,y=merc(np.asarray(lon,float),np.asarray(lat,float))
    dx=((x-cx+math.pi)%(2*math.pi))-math.pi
    return W/2+dx*s, CY-(y-cy)*s
clamp=lambda x,a=0.,b=1.:max(a,min(b,x))
ease=lambda t:(lambda u:u*u*(3-2*u))(clamp(t))
eio=lambda t:(lambda u:4*u**3 if u<.5 else 1-(-2*u+2)**3/2)(clamp(t))
eo=lambda t:1-(1-clamp(t))**3
def spring(t,k=16,z=0.42):
    if t<=0: return 0.0
    return 1-math.exp(-z*k*t)*math.cos(k*math.sqrt(1-z*z)*t)
# ---------------------------------------------------------------- raster layers
GRADES={}    # opt-in extra grades: name -> fn(uint8 RGB array) -> uint8 RGB (registered by e.g. ggt_kit)
GRADE=None   # optional colour grade applied to every mosaic at load (None = original look). set_grade("clean1")
def set_grade(g):
    global GRADE; GRADE=g; LAY.clear()
def _rgb2hsv(a):
    r,g,b=a[...,0],a[...,1],a[...,2]; mx=a.max(-1); mn=a.min(-1); d=mx-mn+1e-6
    h=np.where(mx==r,((g-b)/d)%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))/6; s=np.where(mx>0,(mx-mn)/(mx+1e-6),0); return h,s,mx
def _hsv2rgb(h,s,v):
    i=np.floor(h*6)%6; f=h*6-np.floor(h*6); p=v*(1-s); q=v*(1-f*s); t=v*(1-(1-f)*s)
    r=np.select([i==0,i==1,i==2,i==3,i==4,i==5],[v,q,p,p,t,v]); g=np.select([i==0,i==1,i==2,i==3,i==4,i==5],[t,v,v,q,p,p]); b=np.select([i==0,i==1,i==2,i==3,i==4,i==5],[p,p,t,v,v,q])
    return np.stack([r,g,b],-1)
def grade_clean1(a):
    """FlipCut Clean v1: sea hue -> 193 deg (teal), land sat x0.88, value x1.08+0.02"""
    out=np.empty_like(a)
    for y0 in range(0,a.shape[0],256):
        x=a[y0:y0+256].astype(np.float32)/255; h,s,v=_rgb2hsv(x)
        sea=np.clip(((x[...,2]-np.maximum(x[...,0],x[...,1]*0.92))*12),0,1)*np.clip((0.62-v)*6,0,1)   # bluish & darkish
        dh=((193/360-h+0.5)%1)-0.5; h=(h+dh*0.85*sea)%1
        s=s*(1-sea)*0.88+s*sea*0.95; v=(v*1.08+0.02)*(1-sea)+v*sea
        out[y0:y0+256]=np.clip(_hsv2rgb(h,s,np.clip(v,0,1))*255+0.5,0,255).astype(np.uint8)
    return out
def grade_clean2(a):
    """Clean v2: like clean1 but a lighter teal sea (hue 193, V x1.28+0.05) so frame edges are not muddy"""
    out=np.empty_like(a)
    for y0 in range(0,a.shape[0],256):
        x=a[y0:y0+256].astype(np.float32)/255; h,s,v=_rgb2hsv(x)
        sea=np.clip(((x[...,2]-np.maximum(x[...,0],x[...,1]*0.92))*12),0,1)*np.clip((0.62-v)*6,0,1)
        dh=((193/360-h+0.5)%1)-0.5; h=(h+dh*1.0*sea)%1
        s=s*(1-sea)*0.88+s*sea*0.85; v=(v*1.08+0.02)*(1-sea)+(v*1.28+0.05)*sea
        out[y0:y0+256]=np.clip(_hsv2rgb(h,s,np.clip(v,0,1))*255+0.5,0,255).astype(np.uint8)
    return out
# ---------------------------------------------------------------- opt-in pre-grade clean-up ("destreak")
# The steep GGT LUT grades amplified two texture defects into visible streaks/blocks: JPEG 4:2:0 chroma blocks (16 px MCUs that line
# up in columns -> faint vertical streaks / patchwork in the sea) and bathymetry relief (ridges, fracture zones).  PRECLEAN (None = off,
# existing episodes unchanged) = dict(chroma=σpx, sea=σ in radians of map (scaled by the mosaic's px/rad, clipped to sea_px), dither=LSB):
#   chroma blur everywhere, masked (normalised) luma+chroma blur on open sea only (sea = polygon sea AND colour sea, so islands stay), dither.
PRECLEAN=None
def set_preclean(p):
    global PRECLEAN; PRECLEAN=p; LAY.clear()
def _boxb(x,k,ax):
    if k<1: return x
    n=x.shape[ax]; pad=[(k+1,k) if i==ax else (0,0) for i in range(x.ndim)]
    c=np.cumsum(np.pad(x,pad,mode="edge"),axis=ax,dtype=np.float64)
    hi=np.take(c,np.arange(2*k+1,2*k+1+n),axis=ax); lo=np.take(c,np.arange(0,n),axis=ax)
    return ((hi-lo)/(2*k+1)).astype(np.float32)
def gblur(x,sig):
    """~Gaussian blur (3 box passes per axis), float32, any trailing channels"""
    if sig<=0.3: return x
    k=max(1,int(round((math.sqrt(4*sig*sig/3+1)-1)/2)))
    for _ in range(3): x=_boxb(_boxb(x,k,0),k,1)
    return x
_LANDP=[None]
def _polysea(j,h,w):
    """1 = sea by Natural Earth polygons over this mosaic's mercator extent"""
    import skia as _sk
    if _LANDP[0] is None:
        p=_sk.Path(); p.setFillType(_sk.PathFillType.kWinding)
        for c in COUNTRIES:
            for r in c["rings"]:
                if len(r)<3: continue
                x,y=merc(np.asarray(r)[:,0],np.asarray(r)[:,1]); p.moveTo(float(x[0]),float(y[0]))
                for u,v in zip(x[1:],y[1:]): p.lineTo(float(u),float(v))
                p.close()
        _LANDP[0]=p
    sf=_sk.Surface(w,h); c=sf.getCanvas(); c.clear(_sk.ColorWHITE)
    c.scale(w/(j["x1"]-j["x0"]),-h/(j["ytop"]-j["ybot"])); c.translate(-j["x0"],-j["ytop"])
    c.drawPath(_LANDP[0],_sk.Paint(AntiAlias=True,Color=_sk.ColorBLACK))
    return sf.makeImageSnapshot().toarray()[...,0].astype(np.float32)/255
def destripe_fft(Y,land,ang=18,pmin=12,pmax=150,att=0.85):
    """remove near-vertical stripes (within ±ang deg of vertical, periods pmin..pmax px) from luma Y on land; sea is filled with the land mean"""
    h,w=Y.shape; m=land>0.5
    if not m.any() or pmax<=pmin*1.2: return Y
    mu=float(Y[m].mean()); fill=np.where(m,Y,mu).astype(np.float32)
    F=np.fft.rfft2(fill-mu); ky=np.fft.fftfreq(h)[:,None]; kx=np.fft.rfftfreq(w)[None,:]
    k=np.hypot(kx,ky); an=np.degrees(np.arctan2(np.abs(ky),np.abs(kx)+1e-12))     # 0 deg = horizontal frequency = vertical stripes
    wedge=np.clip((ang+4-an)/4,0,1); bk=np.clip((k-1/pmax)/(0.3/pmax),0,1)*np.clip((1/pmin-k)/(0.3/pmin),0,1)
    out=np.fft.irfft2(F*(1-att*wedge*bk),s=(h,w))+mu
    return np.where(m,out,Y).astype(np.float32)
PRECLEAN_VER="v5"   # land_hz_m (2026-11-03) is a new opt-in key: it changes the cache key only for specs that set it   # bump when preclean() changes (cache key)
def preclean(name,a,P=None):
    P=P or PRECLEAN; j=json.load(open(f"{M3}/{name}.json")); f=a.astype(np.float32); h,w=f.shape[:2]
    Y=f@np.array([0.299,0.587,0.114],np.float32); Cb=f[...,2]-Y; Cr=f[...,0]-Y
    sat0=f.max(-1)-f.min(-1); wb=1-np.clip((Y-165)/40,0,1)*np.clip((45-sat0)/25,0,1)       # ice/snow/cloud weight 0: no chroma bleed into or out of white
    C0=np.dstack([Cb,Cr]); cs=P.get("chroma",4.0)
    C=gblur(C0*wb[...,None],cs)/np.maximum(gblur(wb,cs),1e-3)[...,None]; C=C*wb[...,None]+C0*(1-wb[...,None])   # edge-aware JPEG chroma deblock
    native=w/(j["x1"]-j["x0"]); sp=float(np.clip(P.get("sea",0.006)*native,1.5,P.get("sea_px",40)))
    r,g,b=f[...,0],f[...,1],f[...,2]; csea=((b>r+8)&(f.max(-1)<215)).astype(np.float32)
    sea=_polysea(j,h,w)*csea*(wb>0.5)*np.clip((150-Y)/25,0,1)   # light shelf/ice-edge water stays sharp (no glow)
    sea=np.clip(gblur(sea,1.5)*1.6-0.3,0,1)                                            # soft, slightly eroded edge (coasts keep their line)
    m=sea[...,None]; S=gblur(np.dstack([Y,C[...,0],C[...,1]])*m,sp); N=gblur(m,sp)
    sm=S/np.maximum(N,1e-3); k=np.clip(N*4,0,1)*m                                      # normalised (sea-only) smoothing
    Y2=Y*(1-k[...,0])+sm[...,0]*k[...,0]; Cb2=C[...,0]*(1-k[...,0])+sm[...,1]*k[...,0]; Cr2=C[...,1]*(1-k[...,0])+sm[...,2]*k[...,0]
    if P.get("land_destripe"):                                                         # Sentinel-2 swath stripes on land (near-vertical bands)
        sat=f.max(-1)-f.min(-1); bright=np.clip((Y2-170)/40,0,1)*np.clip((40-sat)/25,0,1)   # ice/snow/cloud: never destripe (LUT turns tiny shifts there into pink/green)
        lm=np.clip(gblur((1-sea)*(1-bright),3.0)*1.4-0.2,0,1)
        Yd=destripe_fft(Y2,lm,ang=P.get("ds_ang",18),pmin=P.get("ds_pmin",0.018)*native,pmax=min(P.get("ds_pmax",0.23)*native,min(h,w)/2),att=float(P["land_destripe"]))
        Y2=Y2+np.clip(Yd-Y2,-P.get("ds_clip",8),P.get("ds_clip",8))*lm*(Y2<235)                  # bounded, land-only correction
    R_=Y2+Cr2; B_=Y2+Cb2; G_=(Y2-0.299*R_-0.114*B_)/0.587
    out=np.dstack([R_,G_,B_])
    bmf=f"{M3}/{name}_bmng.jpg"
    if P.get("land_src")=="bmng" and os.path.exists(bmf) and int(j.get("z",0))<=P.get("land_zmax",9) and (not P.get("land_layers") or name in str(P["land_layers"]).split("+")):   # land_layers: optional "a+b" subset   # seam-free land: NASA Blue Marble NG (public domain)
        bm=np.asarray(Image.open(bmf).convert("RGB")).astype(np.float32)
        if bm.shape[:2]==out.shape[:2]:
            land=1.0-_polysea(j,h,w); lw=np.clip(gblur(land,P.get("land_feather",1.2)),0,1)                 # Natural Earth land, ~1 px soft coast
            lm=land>0.99
            if lm.sum()>1000:
                mt=P.get("land_match",0.5)                                                         # shift BMNG land mean toward the S2 land mean (keeps the fitted LUT valid)
                for c_ in range(3): bm[...,c_]+=mt*(float(out[...,c_][lm].mean())-float(bm[...,c_][lm].mean()))
            dt=P.get("land_detail",0.0)
            if dt>0:                                                                               # optional fine S2 texture (sigma 1.5 px high-pass, clipped: no band steps survive)
                d=out-gblur(out,1.5); bm+=np.clip(d,-10,10)*dt
            out=out*(1-lw[...,None])+bm*lw[...,None]
    elif P.get("land_src")=="bmng" and P.get("land_hz_m") and os.path.exists(bmf) and int(j.get("z",0))>P.get("land_zmax",9):
        # (2026-11-03) high-zoom swath de-seam: z>land_zmax keeps ALL S2 detail finer than land_hz_m; only the low-frequency land tone
        # (swath brightness/colour bands) is replaced by the seam-free BMNG tone (mean-matched).  Bounded (+-ds_hz_clip), snow/cloud skipped.
        bm=np.asarray(Image.open(bmf).convert("RGB")).astype(np.float32)
        if bm.shape[:2]==out.shape[:2]:
            land=1.0-_polysea(j,h,w); lm=land>0.99
            mpp=(j["x1"]-j["x0"])*6378137/w*math.cos(2*math.atan(math.exp((j["ytop"]+j["ybot"])/2))-math.pi/2)
            sg=max(1.5,float(P["land_hz_m"])/max(mpp,1e-3))
            sat=out.max(-1)-out.min(-1); Yo=out@np.array([0.299,0.587,0.114],np.float32)
            wv=lm*(1-np.clip((Yo-185)/30,0,1)*np.clip((45-sat)/25,0,1))                              # land weight, not snow/ice/cloud
            if wv.sum()>1000:
                for c_ in range(3): bm[...,c_]+=float(out[...,c_][wv>0.5].mean())-float(bm[...,c_][wv>0.5].mean())
                N=gblur(wv,sg); lo_o=gblur(out*wv[...,None],sg)/np.maximum(N,1e-3)[...,None]; lo_b=gblur(bm*wv[...,None],sg)/np.maximum(N,1e-3)[...,None]
                cl=P.get("ds_hz_clip",18.0); corr=np.clip(lo_b-lo_o,-cl,cl)*np.clip(N*1.4-0.2,0,1)[...,None]
                lw=np.clip(gblur(land,P.get("land_feather",1.2)),0,1)
                out=out+corr*float(P.get("land_hz",1.0))*lw[...,None]
    if P.get("dither",0.5): out+=(np.random.default_rng(7).random(out.shape[:2],np.float32)[...,None]-np.random.default_rng(8).random(out.shape[:2],np.float32)[...,None])*P.get("dither",0.5)
    return np.clip(out+0.5,0,255).astype(np.uint8)
def _graded(name,a):   # opt-in per-mosaic grade: GRADES["<grade>:<layer>"] wins over GRADES["<grade>"]; opt-in PRECLEAN before it
    gd=f"{M3}/_grade"; pc=("_pc"+PRECLEAN_VER+"_".join(f"{k}{v}" for k,v in sorted(PRECLEAN.items()))) if PRECLEAN else ""; fn=f"{gd}/{name}_{GRADE}{pc}.png"
    _bm=f"{M3}/{name}_bmng.jpg"; _bmt=os.path.getmtime(_bm) if (PRECLEAN and PRECLEAN.get("land_src")=="bmng" and os.path.exists(_bm)) else 0   # (2026-11-03) a newer _bmng.jpg invalidates the graded cache
    if os.path.exists(fn) and os.path.getmtime(fn)>=max(os.path.getmtime(f"{M3}/{name}.jpg"),_bmt): return np.asarray(Image.open(fn).convert("RGB"))
    if PRECLEAN: a=preclean(name,a)
    os.makedirs(gd,exist_ok=True); g=(GRADES.get(f"{GRADE}:{name}") or GRADES.get(GRADE) or {"clean1":grade_clean1,"clean2":grade_clean2}[GRADE])(a); tmp=fn+f".{os.getpid()}.tmp.png"; Image.fromarray(g).save(tmp,compress_level=1); os.replace(tmp,fn); return g
LCACHE=os.environ.get("FC_LAYER_CACHE",f"{M3}/_grade/_lcache")   # final graded+feathered RGBA per (layer,grade,preclean,feather): raw .npy, mmap-loaded
LCACHE_MAX_GB=float(os.environ.get("FC_LAYER_CACHE_GB","12"))
def _layer_key(name,feather):
    src=f"{M3}/{name}.jpg"; pc=("_pc"+PRECLEAN_VER+"_".join(f"{k}{v}" for k,v in sorted(PRECLEAN.items()))) if (PRECLEAN and GRADE) else ""
    gfn=f"{M3}/_grade/{name}_{GRADE}{pc}.png" if GRADE else ""
    _bm=f"{M3}/{name}_bmng.jpg"
    sig=f"{name}|{GRADE}|{pc}|{feather}|{os.path.getmtime(src):.0f}|{os.path.getmtime(gfn) if gfn and os.path.exists(gfn) else 0:.0f}|{os.path.getmtime(_bm) if (pc and os.path.exists(_bm)) else 0:.0f}"
    import hashlib; return f"{LCACHE}/{name}_{hashlib.sha1(sig.encode()).hexdigest()[:16]}.npy"
def _lcache_prune():
    try:
        import time as _time
        cutoff=_time.time()-30*86400
        allf=[(os.path.getatime(f),os.path.getsize(f),f) for f in (os.path.join(LCACHE,x) for x in os.listdir(LCACHE)) if f.endswith(".npy")]
        tot=sum(z for _,z,_ in allf)
        evict=sorted((t for t in allf if t[0]<cutoff))   # never LRU-evict layers touched in the last 30 days
        while evict and tot>LCACHE_MAX_GB*1e9: _,z,f=evict.pop(0); os.remove(f); tot-=z
    except Exception: pass
def _layer(name,feather=0.06):
    j=json.load(open(f"{M3}/{name}.json"))
    ck=_layer_key(name,feather) if os.environ.get("FC_NO_LAYER_CACHE")!="1" else None
    if ck and os.path.exists(ck) and (not GRADE or os.path.exists(ck)):
        rgba=np.load(ck,mmap_mode="r"); os.utime(ck)
    else:
        a=np.asarray(Image.open(f"{M3}/{name}.jpg").convert("RGB"))
        if GRADE: a=_graded(name,a)
        h,w=a.shape[:2]; al=np.full((h,w),255,np.float32)
        if feather>0:
            fx=np.clip(np.minimum(np.arange(w),w-1-np.arange(w))/(feather*w),0,1); fy=np.clip(np.minimum(np.arange(h),h-1-np.arange(h))/(feather*h),0,1)
            al=255*np.outer(fy*fy*(3-2*fy),fx*fx*(3-2*fx))
        rgba=np.dstack([a,al.astype(np.uint8)])
        if ck:
            try:
                os.makedirs(LCACHE,exist_ok=True); ck=_layer_key(name,feather)   # grade png may have just been written
                tmp=f"{ck}.{os.getpid()}.tmp.npy"; np.save(tmp,rgba); os.replace(tmp,ck); _lcache_prune()
            except Exception: pass
    h,w=rgba.shape[:2]
    img=skia.Image.fromarray(np.ascontiguousarray(rgba),colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps()
    j["img"]=img; j["native"]=w/(j["x1"]-j["x0"]); return j
LAY={}
LAYER_SPEC=[("world4",0,0,0),("asia6",500,1300,0.05),("kor9",1900,4200,0.05)]   # (mosaic, ramp start s, ramp full s, edge feather)
def set_layers(spec):
    global LAYER_SPEC; LAYER_SPEC=spec; LAY.clear()
def prewarm_layer_cache():
    """Grade+feather every mosaic in LAYER_SPEC once (mmap .npy in LCACHE) before per-frame render."""
    for nm, a, b, fe in LAYER_SPEC:
        _layer(nm, fe)
    layers()


def layers():
    if not LAY:
        for nm,a,b,fe in LAYER_SPEC: LAY[nm]=_layer(nm,fe)
    return LAY
SAMP=skia.SamplingOptions(skia.FilterMode.kLinear,skia.MipmapMode.kLinear)
def zw(s,a,b):  # weight ramp in log-scale
    return ease((math.log(s)-math.log(a))/(math.log(b)-math.log(a)))
def draw_base(cv,view):
    L=layers(); cx,cy,s=view[:3]
    cv.save(); cv.translate(W/2,CY); cv.scale(s,-s); cv.translate(-cx,-cy)
    def put(l,alpha,offs=(0,)):
        if alpha<=0.003: return
        p=skia.Paint(AntiAlias=False); p.setAlphaf(alpha)
        for o in offs:
            r=skia.Rect(l["x0"]+o,l["ybot"],l["x1"]+o,l["ytop"])
            cv.save(); cv.translate(r.left(),r.bottom()); cv.scale(r.width()/l["w"],-r.height()/l["h"])
            cv.drawImage(l["img"],0,0,SAMP,p); cv.restore()
    half=(W/2)/s; offs=[o for o in (-2*math.pi,0,2*math.pi) if cx+half>-math.pi+o and cx-half<math.pi+o]
    alphas=[(1.0 if a==0 else zw(s,a,b)) for nm,a,b,fe in LAYER_SPEC]
    # occlusion cull (pixel-identical): layers under a fully-opaque layer whose feather-free interior covers the whole frame are invisible
    first=0
    for i in range(len(LAYER_SPEC)-1,0,-1):
        if alphas[i]>=1.0 and _covers(L[LAYER_SPEC[i][0]],LAYER_SPEC[i][3],cx,cy,s): first=i; break
    if first==0: cv.drawColor(skia.Color(12,30,60))
    for i,(nm,a,b,fe) in enumerate(LAYER_SPEC):
        if i<first: continue
        if alphas[i] <= 0.003:
            continue
        if not _layer_on_screen(L[nm], cx, cy, s):
            continue
        put(L[nm],alphas[i],offs)
    cv.restore()
def _layer_on_screen(l, cx, cy, s):
    """False when this mosaic's mercator extent cannot intersect the current view (pixel-identical skip)."""
    if os.environ.get("FC_NO_CULL") == "1":
        return True
    half = (W / 2) / max(s, 1e-9)
    y0 = CY - (l["ytop"] - cy) * s
    y1 = CY - (l["ybot"] - cy) * s
    if max(y0, y1) < -4 or min(y0, y1) > H + 4:
        return False
    for o in (-2 * math.pi, 0, 2 * math.pi):
        xc = cx + o
        x0 = W / 2 + (l["x0"] - xc) * s
        x1 = W / 2 + (l["x1"] - xc) * s
        if x1 >= -4 and x0 <= W + 4:
            return True
    return False


def _covers(l,fe,cx,cy,s):
    """True if the alpha==255 interior of layer l (feather fe, minus a mip-safe margin) covers the whole W x H frame"""
    if os.environ.get("FC_NO_CULL")=="1": return False
    lw,lh=l["x1"]-l["x0"],l["ytop"]-l["ybot"]; tpp=(l["w"]/lw)/max(s,1e-9)      # layer texels per screen pixel
    mx=fe*lw+max(16.0,32.0*tpp)*lw/l["w"]; my=fe*lh+max(16.0,32.0*tpp)*lh/l["h"]
    X0=W/2+(l["x0"]+mx-cx)*s; X1=W/2+(l["x1"]-mx-cx)*s; Y0=CY-(l["ytop"]-my-cy)*s; Y1=CY-(l["ybot"]+my-cy)*s
    return X0<=-2 and X1>=W+2 and Y0<=-2 and Y1>=H+2
# ---------------------------------------------------------------- globe (orthographic, numpy)
_G={}
def _gtex():
    if not _G:
        w4=np.asarray(Image.open(f"{M3}/world4.jpg").convert("RGB"))
        _G["w"]=w4.astype(np.float32); _G["w2"]=np.asarray(Image.fromarray(w4).resize((2048,2048),Image.LANCZOS)).astype(np.float32)
        a=json.load(open(f"{M3}/asia6.json")); _G["a"]=np.asarray(Image.open(f"{M3}/asia6.jpg").convert("RGB")).astype(np.float32); _G["aj"]=a
        rg=np.random.default_rng(3); _G["stars"]=rg.random((220,3))
    return _G
def _samp(img,u,v):
    h,w,_=img.shape; u=np.clip(u,0,w-1.001); v=np.clip(v,0,h-1.001); x0=u.astype(np.int32); y0=v.astype(np.int32); fx=(u-x0)[:,None]; fy=(v-y0)[:,None]
    return img[y0,x0]*(1-fx)*(1-fy)+img[y0,x0+1]*fx*(1-fy)+img[y0+1,x0]*(1-fx)*fy+img[y0+1,x0+1]*fx*fy
YY,XX=np.mgrid[0:H,0:W].astype(np.float32)
def globe(cv,lon0,lat0,R,f=0,cxs=W/2,cys=CY):
    G=_gtex()
    X=(XX-cxs)/R; Y=(cys-YY)/R; r2=X*X+Y*Y; m=r2<1
    g=np.clip(1-np.hypot(XX-W/2,YY-H*0.45)/(H*0.85),0,1)[...,None]
    out=(np.array([4,10,28],np.float32)*(0.5+0.9*g)).astype(np.float32)*np.ones((H,W,3),np.float32)
    Xm,Ym=X[m],Y[m]; Z=np.sqrt(np.maximum(0,1-Xm*Xm-Ym*Ym)); p0=math.radians(lat0)
    lat=np.arcsin(np.clip(Ym*math.cos(p0)+Z*math.sin(p0),-1,1))
    lon=math.radians(lon0)+np.arctan2(Xm,Z*math.cos(p0)-Ym*math.sin(p0)); lon=(lon+np.pi)%(2*np.pi)-np.pi
    my=np.log(np.tan(np.pi/4+np.clip(lat,-1.48,1.48)/2))
    tex=G["w2"] if R<700 else G["w"]; n=tex.shape[0]
    col=_samp(tex,(lon+np.pi)/(2*np.pi)*n,(np.pi-my)/(2*np.pi)*n)
    if R>900:
        aj=G["aj"]; a=G["a"]; ina=(lon>aj["x0"]+.02)&(lon<aj["x1"]-.02)&(my<aj["ytop"]-.02)&(my>aj["ybot"]+.02)
        if ina.any():
            ca=_samp(a,(lon[ina]-aj["x0"])/(aj["x1"]-aj["x0"])*aj["w"],(aj["ytop"]-my[ina])/(aj["ytop"]-aj["ybot"])*aj["h"])
            k=clamp((R-900)/600); col[ina]=col[ina]*(1-k)+ca*k
    shade=(0.42+0.62*np.clip(Z*0.85+Xm*-0.25+Ym*0.3,0,1))[:,None]
    col=np.clip(col*shade+np.array([30,70,140])*(1-Z[:,None])**2*0.9,0,255)
    out[m]=col
    rr=np.sqrt(r2); rim=np.clip(1-np.abs(rr-1.0)/0.05,0,1)**1.5*(rr>0.965); halo=np.clip(1-(rr-1)/0.12,0,1)**2*(rr>1)
    out+=(rim[...,None]*0.9+halo[...,None]*0.35)*np.array([80,160,255])
    img=np.clip(out,0,255).astype(np.uint8)
    cv.drawImage(skia.Image.fromarray(np.dstack([img,np.full((H,W),255,np.uint8)]),colorType=skia.kRGBA_8888_ColorType),0,0)
    for sx,sy,sz in G["stars"]:
        x,y=sx*W,sy*H
        if (x-cxs)**2+(y-cys)**2>(R*1.08)**2:
            a=0.35+0.65*abs(math.sin(f*0.05+sz*9)); cv.drawCircle(x,y,0.8+1.8*sz,skia.Paint(AntiAlias=True,Color=skia.Color4f(1,1,1,0.55*a)))
def globe_proj(lon0,lat0,R,lon,lat,cxs=W/2,cys=CY):
    p0=math.radians(lat0); l=np.radians(np.asarray(lon)-lon0); ph=np.radians(np.asarray(lat))
    x=R*np.cos(ph)*np.sin(l); y=R*(math.cos(p0)*np.sin(ph)-math.sin(p0)*np.cos(ph)*np.cos(l))
    vis=(math.sin(p0)*np.sin(ph)+math.cos(p0)*np.cos(ph)*np.cos(l))>0
    return cxs+x,cys-y,vis
# ---------------------------------------------------------------- clouds (procedural, parallax)
_C={}
def _clouds():
    if not _C:
        rg=np.random.default_rng(11); n=1024; acc=np.zeros((n,n),np.float32)
        fx=np.fft.fftfreq(n)[:,None]; fy=np.fft.fftfreq(n)[None,:]; fr=np.sqrt(fx*fx+fy*fy)+1e-6
        spec=(rg.normal(size=(n,n))+1j*rg.normal(size=(n,n)))/fr**1.9; spec[0,0]=0
        acc=np.real(np.fft.ifft2(spec)); acc=(acc-acc.mean())/acc.std()
        c=np.clip((acc-0.55)/1.3,0,1)**1.4
        a=(c*235).astype(np.uint8); rgb=np.full((n,n,3),255,np.uint8)
        _C["img"]=skia.Image.fromarray(np.dstack([rgb,a]),colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps()
        _C["sh"]=skia.Image.fromarray(np.dstack([np.zeros((n,n,3),np.uint8),(c*90).astype(np.uint8)]),colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps()
    return _C
def draw_clouds(cv,view,t,amount=1.0):
    """clouds sit 'above' the map: they scale faster than the ground when zooming (parallax) and fade out at close zoom"""
    cx,cy,s=view[:3]
    a=amount*zw(s,700,1600)*(1-zw(s,5500,9000))*0.6
    if a<=0.01: return
    C=_clouds(); k=(s/3000.0)**0.35          # parallax factor
    tile=0.45                                  # merc radians per tile at k=1
    sc=s*k; px=tile*sc                        # tile size on screen
    ox=W/2-((cx+0.004*t)*sc)%px; oy=CY+((cy)*sc)%px
    for shadow in (1,0):
        p=skia.Paint(); p.setAlphaf(a*(0.8 if shadow else 1.0))
        img=C["sh"] if shadow else C["img"]; d=(14 if shadow else 0)
        i0=-int(math.ceil(ox/px))-1; j0=-int(math.ceil(oy/px))-1
        for i in range(i0,i0+int(W/px)+3):
            for j in range(j0,j0+int(H/px)+3):
                cv.drawImageRect(img,skia.Rect.MakeXYWH(ox+i*px+d,oy+j*px+d*1.4,px+1,px+1),SAMP,p)
# ---------------------------------------------------------------- vectors
G=pickle.load(open(f"{D}/data/geo.pkl","rb"))
def ring_path(r):
    x,y=merc(r[:,0],r[:,1]); p=skia.Path(); p.moveTo(float(x[0]),float(y[0]))
    for a,b in zip(x[1:],y[1:]): p.lineTo(float(a),float(b))
    p.close(); return p
COUNTRIES=[]
_hi={c["iso"] for c in G["w10"]}
for c in G["w50"]:
    if c["iso"] in _hi or c["iso"]=="ATA": continue
    COUNTRIES.append(dict(c))
COUNTRIES+=[dict(c) for c in G["w10"]]
for c in COUNTRIES:
    p=skia.Path()
    for r in c["rings"]: p.addPath(ring_path(r))
    p.setFillType(skia.PathFillType.kEvenOdd); c["path"]=p
BYISO={c["iso"]:c for c in COUNTRIES}
def main_ring_bounds(c):
    r=max(c["rings"],key=len); x,y=merc(r[:,0],r[:,1]); return float(x.min()),float(y.min()),float(x.max()),float(y.max())
def path_len(p):
    m=skia.PathMeasure(p,False); L=0
    while True:
        L+=m.getLength()
        if not m.nextContour(): break
    return L
class MapCanvas:
    """context manager: canvas transformed into mercator space for `view`"""
    def __init__(s,cv,view): s.cv=cv; s.v=view
    def __enter__(s):
        cx,cy,sc=s.v[:3]; s.cv.save(); s.cv.translate(W/2,CY); s.cv.scale(sc,-sc); s.cv.translate(-cx,-cy); return s.cv
    def __exit__(s,*a): s.cv.restore()
def glow_border(cv,view,path,t_draw=1.0,col=(255,214,90),alpha=1.0,width=3.0,glow=14,plen=None):
    """animated draw-on stroke + blurred glow, widths in screen px"""
    if alpha<=0.01 or t_draw<=0: return
    s=view[2]
    eff=None
    if t_draw<0.999:
        L=plen or path_len(path); eff=skia.DashPathEffect.Make([L*t_draw,L*2],0)
    with MapCanvas(cv,view) as c:
        for wmul,blur,a in ((glow,glow*0.7,0.85),(glow*0.45,glow*0.25,0.9)):
            p=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=wmul/s,Color=skia.Color(*col),StrokeJoin=skia.Paint.kRound_Join,StrokeCap=skia.Paint.kRound_Cap,
                         MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,blur/s))
            p.setAlphaf(a*alpha)
            if eff: p.setPathEffect(eff)
            c.drawPath(path,p)
        p=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=width/s,Color=0xFFFFFFFF,StrokeJoin=skia.Paint.kRound_Join,StrokeCap=skia.Paint.kRound_Cap)
        p.setAlphaf(alpha)
        if eff: p.setPathEffect(eff)
        c.drawPath(path,p)
def fill_country(cv,view,path,col,alpha):
    if alpha<=0.01: return
    with MapCanvas(cv,view) as c:
        p=skia.Paint(AntiAlias=True,Color=skia.Color(*col)); p.setAlphaf(alpha); c.drawPath(path,p)
def flag_fill(cv,view,path,flag_img,bounds,alpha,wave=0.0,t=0):
    """flag clipped to the territory; bounds=(x0,y0,x1,y1) merc of area the flag should cover"""
    if alpha<=0.01: return
    x0,y0,x1,y1=bounds; bw,bh=x1-x0,y1-y0; fw,fh=flag_img.width(),flag_img.height()
    k=max(bw/fw,bh/fh)*1.04; cxm,cym=(x0+x1)/2,(y0+y1)/2
    with MapCanvas(cv,view) as c:
        c.save(); c.clipPath(path,doAntiAlias=True)
        p=skia.Paint(); p.setAlphaf(alpha)
        c.translate(cxm,cym); c.scale(k,-k); c.translate(-fw/2,-fh/2)
        c.drawImage(flag_img,0,0,SAMP,p)
        # soft fabric shading
        if wave>0:
            sh=skia.GradientShader.MakeLinear([(0,0),(fw,0)],[skia.Color4f(0,0,0,0.0).toColor(),skia.Color4f(0,0,0,0.18*wave).toColor(),skia.Color4f(1,1,1,0.12*wave).toColor(),skia.Color4f(0,0,0,0.0).toColor()],
                                              [0,0.33+0.1*math.sin(t*2),0.66,1],skia.TileMode.kMirror)
            q=skia.Paint(Shader=sh); q.setAlphaf(alpha); c.drawRect(skia.Rect(0,0,fw,fh),q)
        c.restore()
def load_flag(name):
    return skia.Image.open(f"{M3}/flags/{name}.png").withDefaultMipmaps()
def japan_flag(w=1500,h=1000):
    surf=skia.Surface(w,h); c=surf.getCanvas(); c.clear(0xFFFFFFFF); c.drawCircle(w/2,h/2,h*0.3,skia.Paint(AntiAlias=True,Color=skia.Color(188,0,45))); return surf.makeImageSnapshot().withDefaultMipmaps()
# ---------------------------------------------------------------- text
def label(cv,txt,x,y,size,alpha=1.0,k=1.0,col=0xFFFFFFFF,track=0.06,tf=None,shadow=True,align="c",glowcol=None):
    """map label sitting on terrain: bold caps, letter-spaced, soft shadow"""
    if alpha<=0.01 or k<=0.01: return 0
    f=skia.Font(tf or TF_LAB,size); f.setSubpixel(True)
    gl=[f.measureText(ch) for ch in txt]; sp=size*track; tw=sum(gl)+sp*(len(txt)-1)
    ox={"c":-tw/2,"l":0,"r":-tw}[align]
    cv.save(); cv.translate(x,y); cv.scale(k,k)
    bld=skia.TextBlobBuilder(); pos=[]; xx=ox
    for g in gl: pos.append(skia.Point(xx,0)); xx+=g+sp
    bld.allocRunPos(f,f.textToGlyphs(txt),pos); blob=bld.make()
    if shadow:
        sh=skia.Paint(AntiAlias=True,Color=skia.Color4f(0,0,0,0.55*alpha),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,size*0.12)); cv.drawTextBlob(blob,size*0.04,size*0.08,sh)
    if glowcol is not None:
        g=skia.Paint(AntiAlias=True,Color=glowcol,MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,size*0.22)); g.setAlphaf(0.9*alpha); cv.drawTextBlob(blob,0,0,g)
    st=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=size*0.07,Color=skia.Color4f(0.05,0.07,0.12,0.6*alpha).toColor(),StrokeJoin=skia.Paint.kRound_Join)
    cv.drawTextBlob(blob,0,0,st)
    p=skia.Paint(AntiAlias=True,Color=col); p.setAlphaf(alpha); cv.drawTextBlob(blob,0,0,p)
    cv.restore(); return tw
CAP_Y=int(H*0.675); CAP_MAXW=int(W*0.78)
CAP_STYLE=None   # None = original Poppins+stroke; "clean" = Inter 500 52px at 0.70H, soft shadow, no stroke
_TF_INTER={}
def inter(wt=500):
    if wt not in _TF_INTER: _TF_INTER[wt]=skia.FontMgr().matchFamilyStyle("Inter",skia.FontStyle(wt,5,skia.FontStyle.kUpright_Slant)) or TF_CAP
    return _TF_INTER[wt]
def caption(cv,txt,alpha=1.0,k=1.0):
    """the only on-screen sentence text: small single white line in the safe area"""
    if not txt or alpha<=0.01: return
    if CAP_STYLE=="clean":
        size=52; f=skia.Font(inter(500),size); f.setSubpixel(True); w=f.measureText(txt)
        while w>CAP_MAXW and size>38: size-=2; f=skia.Font(inter(500),size); f.setSubpixel(True); w=f.measureText(txt)
        blob=skia.TextBlob.MakeFromString(txt,f); cv.save(); cv.translate(W/2,int(H*0.70))
        cv.drawTextBlob(blob,-w/2,3,skia.Paint(AntiAlias=True,Color=skia.Color4f(0,0,0,0.55*alpha),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,7)))
        p=skia.Paint(AntiAlias=True,Color=0xFFFFFFFF); p.setAlphaf(alpha); cv.drawTextBlob(blob,-w/2,0,p); cv.restore(); return
    size=54
    f=skia.Font(TF_CAP,size); w=f.measureText(txt)
    while w>CAP_MAXW and size>36: size-=2; f=skia.Font(TF_CAP,size); w=f.measureText(txt)
    blob=skia.TextBlob.MakeFromString(txt,f)
    cv.save(); cv.translate(W/2,CAP_Y); cv.scale(k,k)
    sh=skia.Paint(AntiAlias=True,Color=skia.Color4f(0,0,0,0.75*alpha),MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,9)); cv.drawTextBlob(blob,-w/2+2,4,sh)
    st=skia.Paint(AntiAlias=True,Style=skia.Paint.kStroke_Style,StrokeWidth=5,Color=skia.Color4f(0,0,0,0.55*alpha).toColor(),StrokeJoin=skia.Paint.kRound_Join); cv.drawTextBlob(blob,-w/2,0,st)
    p=skia.Paint(AntiAlias=True,Color=0xFFFFFFFF); p.setAlphaf(alpha); cv.drawTextBlob(blob,-w/2,0,p)
    cv.restore()
def chunk_captions(subs,tempo=1.0,maxw=4):
    """split narration lines into 3-5 word chunks, times proportional to characters"""
    out=[]
    for s in subs:
        txt=re.sub(r"\[\[|\]\]","",s["text"]).strip(); words=txt.split()
        n=len(words); parts=[]
        if n<=maxw+1: parts=[words]
        else:
            k=math.ceil(n/maxw); sz=[n//k+(1 if i<n%k else 0) for i in range(k)]; i=0
            for z in sz: parts.append(words[i:i+z]); i+=z
        a,b=s["start"]/tempo,s["end"]/tempo; tot=sum(len(" ".join(p)) for p in parts); t=a
        for p in parts:
            d=(b-a)*len(" ".join(p))/tot; out.append(dict(start=t,end=t+d,text=" ".join(p))); t+=d
    return out
# ---------------------------------------------------------------- icons (no faces)
def P(): return skia.Paint(AntiAlias=True)
def bolt(cv,x,y,size,alpha=1,col=(255,226,90),glow=True):
    if alpha<=0.01: return
    p=skia.Path(); pts=[(0.15,-1),(-0.55,0.12),(-0.05,0.12),(-0.2,1),(0.55,-0.18),(0.05,-0.18),(0.25,-1)]
    p.moveTo(x+pts[0][0]*size,y+pts[0][1]*size)
    for a,b in pts[1:]: p.lineTo(x+a*size,y+b*size)
    p.close()
    if glow:
        g=P(); g.setColor(skia.Color(*col)); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,size*0.35)); g.setAlphaf(0.9*alpha); cv.drawPath(p,g)
    f=P(); f.setColor(skia.Color(*col)); f.setAlphaf(alpha); cv.drawPath(p,f)
    o=P(); o.setStyle(skia.Paint.kStroke_Style); o.setStrokeWidth(max(2,size*0.08)); o.setColor(0xFFFFFFFF); o.setAlphaf(alpha); o.setStrokeJoin(skia.Paint.kRound_Join); cv.drawPath(p,o)
def disc_glow(cv,x,y,r,col,alpha=1):
    if alpha<=0.01: return
    g=P(); g.setColor(skia.Color(*col)); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,r*0.9)); g.setAlphaf(alpha*0.8); cv.drawCircle(x,y,r*1.6,g)
    f=P(); f.setColor(skia.Color(*col)); f.setAlphaf(alpha); cv.drawCircle(x,y,r,f)
    w=P(); w.setColor(0xFFFFFFFF); w.setAlphaf(alpha*0.9); cv.drawCircle(x,y,r*0.45,w)
def plug(cv,x,y,size,morph=0.0,alpha=1.0,rot=0.0):
    """3D-ish plug icon, morph 0 = flat blades (110V type A), 1 = round pins (220V type C/F)"""
    if alpha<=0.01: return
    cv.save(); cv.translate(x,y); cv.rotate(rot); cv.scale(size/100,size/100)
    sh=P(); sh.setColor(skia.Color4f(0,0,0,0.45*alpha)); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,10)); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-52,-30,52,78),26,26),sh)
    body=skia.RRect.MakeRectXY(skia.Rect(-50,-38,50,70),24+20*morph,24+20*morph)
    g=skia.GradientShader.MakeLinear([(-50,-38),(50,70)],[skia.Color(250,250,246),skia.Color(196,200,208)])
    b=P(); b.setShader(g); b.setAlphaf(alpha); cv.drawRRect(body,b)
    hl=P(); hl.setColor(skia.Color4f(1,1,1,0.7*alpha)); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-38,-30,-14,40),12,12),hl)
    cord=P(); cord.setStyle(skia.Paint.kStroke_Style); cord.setStrokeWidth(16); cord.setStrokeCap(skia.Paint.kRound_Cap); cord.setColor(skia.Color(70,74,86)); cord.setAlphaf(alpha)
    pc=skia.Path(); pc.moveTo(0,70); pc.cubicTo(0,110,40,120,40,160); cv.drawPath(pc,cord)
    pin=P(); pin.setShader(skia.GradientShader.MakeLinear([(-10,0),(10,0)],[skia.Color(160,140,90),skia.Color(240,220,150),skia.Color(150,130,80)])); pin.setAlphaf(alpha)
    for sx in (-24,24):
        wdt=8+10*morph; hgt=62-8*morph; r=wdt/2*morph
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(sx-wdt/2,-38-hgt,sx+wdt/2,-34),r,r),pin)
    cv.restore()
def socket(cv,x,y,size,alpha=1.0):
    if alpha<=0.01: return
    cv.save(); cv.translate(x,y); cv.scale(size/100,size/100)
    sh=P(); sh.setColor(skia.Color4f(0,0,0,0.45*alpha)); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,12)); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-70,-62,70,86),30,30),sh)
    b=P(); b.setShader(skia.GradientShader.MakeLinear([(-70,-70),(70,70)],[skia.Color(252,252,250),skia.Color(206,210,218)])); b.setAlphaf(alpha)
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-70,-70,70,70),26,26),b)
    rc=P(); rc.setColor(skia.Color(232,234,238)); rc.setAlphaf(alpha); cv.drawCircle(0,0,48,rc)
    e=P(); e.setStyle(skia.Paint.kStroke_Style); e.setStrokeWidth(3); e.setColor(skia.Color(170,174,184)); e.setAlphaf(alpha); cv.drawCircle(0,0,48,e)
    h=P(); h.setColor(skia.Color(40,42,50)); h.setAlphaf(alpha)
    for sx in (-20,20): cv.drawCircle(sx,0,9,h)
    cv.restore()
def appliance(cv,kind,x,y,size,alpha=1.0,on=1.0):
    if alpha<=0.01: return
    cv.save(); cv.translate(x,y); cv.scale(size/100,size/100)
    sh=P(); sh.setColor(skia.Color4f(0,0,0,0.4*alpha)); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,10))
    body=P(); body.setShader(skia.GradientShader.MakeLinear([(-60,-60),(60,60)],[skia.Color(250,250,248),skia.Color(190,196,206)])); body.setAlphaf(alpha)
    dark=P(); dark.setColor(skia.Color(36,40,52)); dark.setAlphaf(alpha)
    if kind=="tv":
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-62,-40,62,58),18,18),sh)
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-60,-48,60,48),16,16),body)
        scr=P(); scr.setShader(skia.GradientShader.MakeLinear([(0,-36),(0,36)],[skia.Color4f(0.35*on+0.1,0.6*on+0.12,0.95*on+0.15,1).toColor(),skia.Color(30,44,80)])); scr.setAlphaf(alpha)
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-48,-36,34,36),10,10),scr)
        cv.drawCircle(46,-16,5,dark); cv.drawCircle(46,4,5,dark)
        l=P(); l.setStyle(skia.Paint.kStroke_Style); l.setStrokeWidth(5); l.setColor(skia.Color(80,84,96)); l.setAlphaf(alpha); l.setStrokeCap(skia.Paint.kRound_Cap)
        cv.drawLine(-14,-48,-34,-78,l); cv.drawLine(14,-48,34,-78,l)
    elif kind=="fridge":
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-36,-70,40,82),14,14),sh)
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-38,-78,38,78),14,14),body)
        ln=P(); ln.setStyle(skia.Paint.kStroke_Style); ln.setStrokeWidth(3); ln.setColor(skia.Color(150,156,168)); ln.setAlphaf(alpha); cv.drawLine(-38,-18,38,-18,ln)
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(22,-60,28,-30),3,3),dark); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(22,-6,28,30),3,3),dark)
    elif kind=="bulb":
        gl=P(); gl.setColor(skia.Color(255,214,110)); gl.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,30)); gl.setAlphaf(alpha*on); cv.drawCircle(0,-18,70,gl)
        bb=P(); bb.setColor(skia.Color4f(1,0.93*on+0.07*(1-on)+0,0.6*on+0.5*(1-on),1).toColor()); bb.setAlphaf(alpha); cv.drawCircle(0,-18,44,bb)
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-20,22,20,56),6,6),body)
    elif kind=="fan":
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-12,10,12,70),6,6),body); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-40,64,40,78),7,7),body)
        rr=P(); rr.setStyle(skia.Paint.kStroke_Style); rr.setStrokeWidth(6); rr.setColor(skia.Color(230,232,236)); rr.setAlphaf(alpha); cv.drawCircle(0,-22,48,rr)
        bl=P(); bl.setColor(skia.Color(120,170,230)); bl.setAlphaf(alpha)
        for k in range(3):
            cv.save(); cv.translate(0,-22); cv.rotate(k*120+on*400); cv.drawOval(skia.Rect(-12,-44,12,-4),bl); cv.restore()
        cv.drawCircle(0,-22,9,dark)
    cv.restore()
def pin(cv,x,y,k,col=0xFFE8323C):
    if k<=0: return
    cv.save(); cv.translate(x,y); cv.scale(k,k)
    sh=P(); sh.setColor(0x66000000); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,5)); cv.drawOval(skia.Rect(-20,-7,20,7),sh)
    p=skia.Path(); p.moveTo(0,0); p.cubicTo(-14,-30,-34,-46,-34,-70); p.arcTo(skia.Rect(-34,-104,34,-36),180,180,False); p.cubicTo(34,-46,14,-30,0,0); p.close()
    q=P(); q.setShader(skia.GradientShader.MakeLinear([(-34,-100),(34,0)],[skia.Color(255,96,96),skia.Color(190,20,36)])); cv.drawPath(p,q)
    cv.drawCircle(0,-70,13,skia.Paint(AntiAlias=True,Color=0xFFFFFFFF)); cv.restore()
def ring(cv,x,y,u,col=(255,211,77),maxr=140,width=7):
    for j in range(3):
        if u<j*0.33: continue
        v=(u-j*0.33)%1.0
        p=P(); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(width*(1-v)+1); p.setColor(skia.Color(*col)); p.setAlphaf(0.9*(1-v)); cv.drawCircle(x,y,16+maxr*v,p)
# ---------------------------------------------------------------- post
def post(surf,f,vign=0.55,sep=0.0,bright=1.0,flash=0.0):
    cv=surf.getCanvas()
    if sep>0:
        img=surf.makeImageSnapshot()
        M=[0.393,0.769,0.189,0,0.03, 0.349,0.686,0.168,0,0.01, 0.272,0.534,0.131,0,0, 0,0,0,1,0]
        p=skia.Paint(ColorFilter=skia.ColorFilters.Matrix(M)); p.setAlphaf(sep); cv.drawImage(img,0,0,skia.SamplingOptions(),p)
        rg=np.random.default_rng(f); n=(rg.random((H//3,W//3))*255).astype(np.uint8)
        nimg=skia.Image.fromarray(np.dstack([n,n,n,np.full_like(n,int(46*sep))]),colorType=skia.kRGBA_8888_ColorType)
        cv.drawImageRect(nimg,skia.Rect(0,0,W,H),skia.SamplingOptions(),skia.Paint(BlendMode=skia.BlendMode.kOverlay))
    if bright<1: cv.drawRect(skia.Rect(0,0,W,H),skia.Paint(Color=skia.Color4f(0,0,0.02,1-bright)))
    if flash>0: cv.drawRect(skia.Rect(0,0,W,H),skia.Paint(Color=skia.Color4f(1,0.97,0.85,flash),BlendMode=skia.BlendMode.kScreen))
    _vignette(cv,vign)
_VIG={}
def _vignette(cv,vign):
    """radial vignette; the gradient paint is built once per strength (same shader, same pixels) instead of every frame"""
    p=_VIG.get(vign)
    if p is None:
        p=_VIG[vign]=skia.Paint(Shader=skia.GradientShader.MakeRadial((W/2,H*0.46),H*0.72,[0x00000000,0x00000000,skia.Color4f(0,0.01,0.04,vign).toColor()],[0,0.55,1]))
    # the gradient is exactly transparent inside 0.55*R: skip those pixels (bit-identical, ~3x faster)
    cv.save(); pa=skia.Path(); pa.addCircle(W/2,H*0.46,0.55*H*0.72-2); cv.clipPath(pa,skia.ClipOp.kDifference,False)
    cv.drawRect(skia.Rect(0,0,W,H),p); cv.restore()
def to_np(surf): return surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
