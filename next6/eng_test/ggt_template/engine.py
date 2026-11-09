"""GlobeFlip GGT engine v3 (2026-11-04; v3 = anim kit: spring pops+motion blur, breathing, beats, people/route/border primitives in anim.py): Web-Mercator multi-resolution S2-2016 layers + glow fills + sprite labels/props/badges,
progressive loops/arrows/routes, real-size shape overlays, word-timed captions, overlap/cut checker, chunked render, mix, sheet.
Episode scene files: `from engine import *`, call setup(HERE, layers=[...], fills=[...]) then define CAM/elements, then main()."""
import math, json, os, sys, subprocess, numpy as np, shapefile
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance
import soundfile as sf
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import anim as AN
from anim import Person,Hero,Inset,FlipLabel,Connector,DoubleArrow,FacingPair,FillWipe,OutlineDraw,PathProp,CountUp,YearTicker,InvasionArrow,Flash,Carry,FlagFill,CountryFill,Whip,TypeLabel,icon_sprite,text_sprite as anim_text,flag_texture
Image.MAX_IMAGE_PIXELS=None
W,H,FPS=1080,1920,30; ZW=8; WPX=256*2**ZW
FONT='/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf'
M3="/workspace/next6/eng_test/maps3"; NE0='/tmp/ne/ne_10m_admin_0_countries'
def wx(lon): return (lon+180)/360*WPX
def wy(lat): r=math.radians(lat); return (1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*WPX
def XY(lo,la): return wx(lo),wy(la)
def lat_of(y): return math.degrees(math.atan(math.sinh(math.pi*(1-2*y/WPX))))
G=dict()
# ------------------------------------------------------------------ layers
def rings(iso,keep=lambda r:True,shp=NE0,key='ADM0_A3'):
    s=shapefile.Reader(shp); fl=[f[0] for f in s.fields[1:]]; out=[]
    for sr in s.iterShapeRecords():
        if dict(zip(fl,sr.record))[key]==iso:
            p=sr.shape.points; pa=list(sr.shape.parts)+[len(p)]; out+=[p[pa[i]:pa[i+1]] for i in range(len(pa)-1) if keep(p[pa[i]:pa[i+1]])]
    return out
def _fill(bg,m,col,a,gs):
    g=m.filter(ImageFilter.MaxFilter(max(3,int(9*gs)|1))).filter(ImageFilter.GaussianBlur(26*min(gs,1.2))).point(lambda v:min(255,int(v*1.4)))
    g=Image.fromarray((np.array(g,int)*(1-np.array(m,int)/255*0.9)).astype('uint8'))
    out=bg.copy(); out.paste(Image.new('RGB',bg.size,tuple(min(255,c+60) for c in col)),(0,0),g)
    out.paste(Image.new('RGB',bg.size,col),(0,0),m.point(lambda v:int(v*a)))
    ew=max(3,int(5*min(gs,1.6))|1)
    edge=Image.fromarray(np.clip(np.array(m.filter(ImageFilter.MaxFilter(ew)),int)-np.array(m.filter(ImageFilter.MinFilter(3)),int),0,255).astype('uint8'))
    out.paste(Image.new('RGB',bg.size,tuple(min(255,c+120) for c in col)),(0,0),edge); return out
def river_reveal(bg,m,gs,land=None,desat=0.55,col=(150,255,170)):
    """t884u natural river/valley highlight (replaces the painted green band): the REAL satellite pixels inside the mask stay
    (slightly richer), the land around it is desaturated + dimmed so the valley reads by contrast, plus a faint soft glow and a
    1-2 px light edge that follow the true mask geometry.  No paint over the terrain."""
    mf=m.filter(ImageFilter.GaussianBlur(1.2*gs)); A=np.array(mf,float)[...,None]/255
    base=np.array(bg,float); grey=np.array(ImageEnhance.Color(bg).enhance(1-desat),float)*0.86
    rich=np.array(ImageEnhance.Contrast(ImageEnhance.Color(bg).enhance(1.25)).enhance(1.06),float)
    if land is not None: L=np.array(land.filter(ImageFilter.GaussianBlur(3*gs)),float)[...,None]/255
    else: L=1.0
    out=base*(1-L)+L*(grey*(1-A)+rich*A)
    gl=np.array(m.filter(ImageFilter.MaxFilter(max(3,int(5*gs)|1))).filter(ImageFilter.GaussianBlur(10*min(gs,1.5))),float)[...,None]/255
    gl=gl*(1-A)*0.30; out=out*(1-gl)+np.array(col,float)*gl
    ew=max(3,int(3*min(gs,1.6))|1)
    edge=np.clip(np.array(m.filter(ImageFilter.MaxFilter(ew)),float)-np.array(m,float),0,255)[...,None]/255*0.45
    out=out*(1-edge)+np.array((225,255,225),float)*edge
    return Image.fromarray(np.clip(out,0,255).astype('uint8'))
def fill_spec(key,rs,line=None,flag=None,col=(255,170,60),alpha=None,odd=False,emph=None):
    """static-layer fill chosen by emphasis (anim.resolve_emphasis): flag -> flag_spec, glow -> solid glow, mute -> grey wash,
    outline (why beat, not the oddity) -> None (no fill; build_layer skips it, satellite stays visible)."""
    m=AN.resolve_emphasis(line,flag,odd,emph)
    if m=='flag': return flag_spec(key,rs,flag,alpha or 0.93)
    if m=='glow': return (key,rs,col,alpha or 0.5)
    if m=='mute': return (key,rs,(120,120,125),alpha or 0.35)
    return None
def flag_spec(key,rs,flag,alpha=0.93):
    """fill spec for build_layer: country rings filled with its own flag (flag = file name in ggt/props/, PD, in ASSET_LICENSES.json)"""
    return (key,rs,flag if flag.startswith('/') else f"{G['PR']}/{flag}",alpha)
def build_layer(name,fills,cache,ocean=True):
    """name: maps3 mosaic; fills: [(key,rings,col,alpha)] or [(key,mask_fn,col,alpha)]; returns dict(img,x0,y0,f).
    Country fills: build specs with fill_spec(...) so the look follows the beat emphasis (flag | glow | mute | oddity, TYPES.md);
    col = flag path -> flag_texture (flag on the map surface, relief shading, thin outline); RGB tuple -> solid glow fill."""
    meta=json.load(open(f"{M3}/{name}.json")); im=Image.open(f"{M3}/{name}.jpg").convert('RGB')
    x0=(meta['x0']/math.pi+1)/2*WPX; x1=(meta['x1']/math.pi+1)/2*WPX; y0=(1-meta['ytop']/math.pi)/2*WPX; y1=(1-meta['ybot']/math.pi)/2*WPX
    f=im.width/(x1-x0); L=dict(x0=x0,y0=y0,f=f,w=im.width,h=im.height,name=name)
    fills=[fl for fl in fills if fl]
    for fl in fills:   # QC rubric natural_highlights: what each static fill does to the terrain
        AN.STATIC_FILLS.append(('reveal' if fl[2]=='reveal' else 'flag' if isinstance(fl[2],str) else 'paint' if callable(fl[1]) else 'glow',fl[0]))
    keyset=json.dumps([name,'v5reveal']+[(k[0],k[2:],os.path.getsize(k[2]) if isinstance(k[2],str) and os.path.exists(k[2]) else 0) if not callable(k[1]) else (k[0],'fn',k[2:]) for k in fills],default=str)
    import hashlib; hk=hashlib.md5(keyset.encode()).hexdigest()[:10]; cp=f"{cache}/L_{name}_{hk}.jpg"
    if os.path.exists(cp): L['img']=Image.open(cp); L['img'].load(); return L
    gs=max(0.6,min(3.0,f*0.7))
    bm=meta.get('src')=='bm'
    bg=im if bm else ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(1.05)).enhance(1.05)
    a=np.array(im).astype(np.int16); r_,g_,b_=a[...,0],a[...,1],a[...,2]
    sea0=((b_>r_+18)&(b_>g_+12)&(r_<70)) if bm else ((a.max(2)<80)&(b_>=r_+6)&(b_>=g_-3))
    om=Image.fromarray(sea0.astype('uint8')*255).filter(ImageFilter.MedianFilter(9 if not bm else 5)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.MaxFilter(5)); land=om.point(lambda v:255-v).filter(ImageFilter.MaxFilter(3))
    if ocean and not bm:   # gently lift S2's near-black sea toward GGT teal-blue
        omb=om.filter(ImageFilter.GaussianBlur(2*gs)); sea=np.clip(np.array(bg).astype(float)*np.array([1.0,1.25,1.4])+np.array([4,18,36]),0,255).astype('uint8')
        bg.paste(Image.fromarray(sea),(0,0),omb)
    toL=lambda lo,la:((wx(lo)-x0)*f,(wy(la)-y0)*f)
    fills=[fl for fl in fills if fl]
    for fl in fills:
        key,rs,col,al=fl
        if callable(rs): m=rs(L,toL)
        else:
            m=Image.new('L',bg.size,0); d=ImageDraw.Draw(m)
            for r in rs: d.polygon([toL(*p) for p in r],fill=255)
            if not (key.endswith('_noclip') and f<10): m=Image.fromarray(np.minimum(np.array(m),np.array(land)))
        bg=river_reveal(bg,m,gs,land) if col=='reveal' else flag_texture(bg,m,col,gs,alpha=al) if isinstance(col,str) else _fill(bg,m,col,al,gs)
    bg.save(cp,quality=93); L['img']=bg; return L
# ------------------------------------------------------------------ timeline
def setup(here,lead=0.30,gap=0.28,extra=None,tail=0.6):
    G['HERE']=here; G['WK']=here+'/work'; G['PR']=here+'/props'; os.makedirs(G['WK'],exist_ok=True)
    G['LINES']=json.load(open(here+'/lines.json')); G['WORDS']=json.load(open(here+'/tts/words.json'))
    TL={}; t=lead
    for k in G['LINES']:
        t+=(extra or {}).get(k,0); d=sf.info(f'{here}/tts/{k}_c.wav').duration; TL[k]=(t,t+d); t+=d+gap
    G['TL']=TL; G['TOTAL']=round(t-gap+tail,3); G['NF']=int(round(G['TOTAL']*FPS))
    ep=json.load(open(here+'/episode.json')) if os.path.exists(here+'/episode.json') else {}
    G['EP']=ep; G['TYPE']=ep.get('type'); AN.set_episode(ep); return TL,G['TOTAL']
def beg(k): return G['TL'][k][0]
def end(k): return G['TL'][k][1]
def wt(k,i):
    L=G['LINES']; toks=L[k].split(); i=i%len(toks); a,b=G['TL'][k]; ws=G['WORDS'].get(k) or []
    if len(ws)==len(toks): return a+max(0,ws[i][0])
    return a+len(' '.join(toks[:i]))/max(1,len(L[k]))*(b-a)
def wi(k,word,occ=0):
    toks=[x.strip('.,?!"').lower() for x in G['LINES'][k].split()]; n=-1
    for i,x in enumerate(toks):
        if x.startswith(word.lower()):
            n+=1
            if n==occ: return wt(k,i)
    raise KeyError((k,word))
# ------------------------------------------------------------------ sprites
def _font(sz): return ImageFont.truetype(FONT,sz)
def text_sprite(t,size=70,col='white',rot=0,stroke=None):
    AN.log_rot(t,rot)
    ft=_font(size); st=stroke or max(4,size//12); bb=ImageDraw.Draw(Image.new('L',(1,1))).textbbox((0,0),t,font=ft,stroke_width=st)
    w,h=bb[2]-bb[0]+60,bb[3]-bb[1]+60; im=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(im)
    d.text((w//2+5,h//2+6),t,font=ft,fill=(0,0,0,150),anchor='mm',stroke_width=st+2,stroke_fill=(0,0,0,150)); im=im.filter(ImageFilter.GaussianBlur(4))
    d=ImageDraw.Draw(im); d.text((w//2,h//2),t,font=ft,fill=col,anchor='mm',stroke_width=st,stroke_fill=(20,20,30))
    return im.rotate(rot,expand=True,resample=Image.BICUBIC) if rot else im
def prop_sprite(name,w,rot=0):
    # t949u: prefer colored models3d library when name maps to a stem
    lib=AN.load_library_prop_sprite(name, w=w, rot=rot, with_shadow=True)
    if lib is not None: return lib
    pr=G['PR']
    cands=[name, f'{name}.png', f'{name}.jpg', f'{name}.jpeg', f'raw_{name}.jpg']
    alias={'pyramid':'raw_pyr.jpg','pyr':'raw_pyr.jpg'}
    if name in alias: cands.append(alias[name])
    src=next((f'{pr}/{c}' for c in cands if os.path.isfile(f'{pr}/{c}')), None)
    if src is None:
        raise FileNotFoundError(f'prop {name!r} not in library or {pr}')
    im=np.array(Image.open(src).convert('RGB')).astype(int); r,g,b=im[...,0],im[...,1],im[...,2]
    key=(g>140)&(g>r+50)&(g>b+50); a=np.where(key,0,255).astype('uint8')
    im[...,1]=np.where(~key&(g>r+10)&(g>b+10),np.maximum(r,b)+10,g)
    p=Image.fromarray(np.clip(im,0,255).astype('uint8')); p.putalpha(Image.fromarray(a).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1)))
    p=p.crop(p.getbbox()); p=p.resize((w,int(p.height*w/p.width)),Image.LANCZOS)
    if rot: p=p.rotate(rot,expand=True,resample=Image.BICUBIC)
    pad=40; o=Image.new('RGBA',(p.width+2*pad,p.height+2*pad)); sh=Image.new('RGBA',p.size,(0,0,0,0)); sh.putalpha(p.getchannel('A').point(lambda v:int(v*0.5)))
    o.paste(sh,(pad+14,pad+22),sh); o=o.filter(ImageFilter.GaussianBlur(10))
    # t902u COPY (GGT O96/mB1U stickers): white die-cut outline ~2.2 % of width around the prop, under the art, over the shadow
    st=max(4,int(round(w*0.022))); A=Image.new('L',o.size,0); A.paste(p.getchannel('A'),(pad,pad)); ring=A.filter(ImageFilter.MaxFilter(2*st+1)).filter(ImageFilter.GaussianBlur(1.2))
    wl=Image.new('RGBA',o.size,(255,255,255,0)); wl.putalpha(ring); o.alpha_composite(wl)
    o.alpha_composite(p,(pad,pad)); return o
def badge_sprite(name,d=96):
    return AN.premium_medallion(Image.open(f"{G['PR']}/{name}"),d)   # t911u: layered 3D-shaded medallion (unified spec ICON_QUALITY)
# ------------------------------------------------------------------ camera
def ease(u): u=min(1,max(0,u)); return u*u*u*(u*(6*u-15)+10)
CAM=[]; HOLD=set()
import director as DR; Focus=DR.Focus   # t916u: scenes declare what a beat is about (anchor + km extent); the director derives the camera
# COPY (MOTION.md / GGT medians): holds must read as moving under the optical-flow bar (zoom>1%/s or pan>0.02 H/s).
# rate 0.10 ≈ 10 %/s zoom on a hold (GGT zoom median 11.85 %/s); pan_frac adds a micro follow-pan so pan is not ~0.
DRIFT=dict(rate=0.01,cap=0.06,min_dt=0.50,sign=-1,pan_frac=0.0)   # GGT destination hold: w_start/w_end <= 1.12 (master analysis Dim A); lesson ah gate 1.22
def _ref_th():
    """thresholds written by refmeasure.py: per-type when episode.json declares a type with >= 3 refs, else the GGT medians"""
    return AN.ref_thresholds()
_TH=_ref_th()
CAM_STILL_LIM=float(_TH.get('cam_still_max_s',3.5))   # per-type (or GGT) median longest_no_camera_s
GFX_STILL_LIM=float(_TH.get('gfx_still_max_s',3.5))   # GGT median longest_no_graphic_s
AN.CFG.update(entrance_per_10s=float(_TH.get('entrance_min_per_10s',2.5)),snap_tol=_TH.get('sync_tol_ms',80)/1000,snap_lead=_TH.get('snap_lead_ms',40)/1000)
def apply_drift():
    """turn every camera hold into a visible zoom + micro follow-pan (COPY of GGT hold-drift; never freeze the frame)"""
    CAM.sort(key=lambda k:k[0]); orig=[tuple(k) for k in CAM]
    for i in range(1,len(CAM)):
        a,b=orig[i-1],orig[i]; dt=b[0]-a[0]
        if dt>=DRIFT['min_dt'] and abs(a[1]-b[1])<1e-6 and abs(a[2]-b[2])<1e-6 and abs(a[3]-b[3])<1e-6:
            rate=DRIFT['rate']   # round 2: same calm breathing everywhere (<= cap)
            z=1-DRIFT['sign']*min(DRIFT['cap'],rate*dt)
            dlon=DRIFT['pan_frac']*a[3]*DRIFT['sign']*((-1)**i)
            dlat=DRIFT['pan_frac']*a[3]*0.35*((-1)**(i+1))
            CAM[i]=(b[0],a[1]+dlon,a[2]+dlat,a[3]*z); HOLD.add(round(a[0],4))
def _of_moving(c0,c1,dt,margin=1.0):
    """optical-flow-aligned moving test (MOTION.md): zoom >1 %/s or pan >0.02 screen-heights/s"""
    if dt<=1e-9: return False
    zoom=abs(math.log(max(1e-9,c1[2])/max(1e-9,c0[2])))/dt*100
    pan=math.hypot((c1[0]-c0[0])*math.cos(math.radians((c0[1]+c1[1])/2)), c1[1]-c0[1])/max(c1[2],1e-9)/dt
    return zoom>1.0*margin or pan>0.02*margin
def ensure_cam_motion(total=None):
    """COPY (t899u/t901u): no camera still longer than CAM_STILL_LIM (3.5 s). Insert eased push+micro-pan keys into long holds."""
    CAM.sort(key=lambda k:k[0]); total=total or (CAM[-1][0] if CAM else 0)
    if len(CAM)<2 or total<=0: return
    # sample still runs
    step=0.25; prev=cam_at(0); last_move=0.0; inserts=[]
    t=step
    while t<=total+1e-6:
        c=cam_at(t)
        if _of_moving(prev,c,step,margin=2.0): last_move=t   # 2x safety margin: eased drift tails read as still in the video OF
        elif t-last_move>CAM_STILL_LIM*0.75:
            mid=last_move+CAM_STILL_LIM*0.4; lo,la,hd=cam_at(mid)
            if hd<5.0:
                last_move=t  # close-up: do not insert (city labels CUT); graphic pops cover STATIC gfx
            else:
                inserts.append((mid, lo, la, hd*0.90)); last_move=mid
        prev=c; t=round(t+step,4)
    if not inserts: return
    for k in inserts:
        # avoid colliding with an existing key within 0.2 s (engine episodes: retargeting drift keys overshot the ref moving share 0.846 -> 0.891 and masked pops)
        if any(abs(k[0]-c[0])<0.2 for c in CAM): continue
        CAM.append(k)
    CAM.sort(key=lambda k:k[0])
def hook_flyin(hv,settle=1.0,k=1.7,cover_after=0.15):
    raise SystemExit('HAND_CAM: hook_flyin is retired (t916u) -- the director flies in onto the L01 anchors; declare Focus() instead')
    """first second: fly in from a wider view onto the hero framing; cover frame = hero once settled"""
    CAM[:]=[c for c in CAM if c[0]>0.001]; CAM.extend([(0,hv[0],hv[1],hv[2]*k),(settle,*hv)]); G['COVER_T']=round(settle+cover_after,2)
def ppd_lat(la): return WPX/360/math.cos(math.radians(la))
def cam_at(t):
    if t<=CAM[0][0]: k=CAM[0]; return k[1],k[2],k[3]
    for a,b in zip(CAM,CAM[1:]):
        if a[0]<=t<=b[0]:
            u0=(t-a[0])/max(1e-6,b[0]-a[0]); u=u0 if round(a[0],4) in HOLD else ease(u0)
            lo=a[1]+(b[1]-a[1])*u; la=a[2]+(b[2]-a[2])*u; hd=math.exp(math.log(a[3])+(math.log(b[3])-math.log(a[3]))*u)
            far=math.hypot((b[1]-a[1])*math.cos(math.radians(la)),b[2]-a[2])/max(a[3],b[3])
            if far>0.6: hd*=1+min(0.5,far*0.25)*math.sin(math.pi*u)
            return lo,la,hd
    k=CAM[-1]; return k[1],k[2],k[3]
class View:
    NOCLAMP=False
    def __init__(s,t):
        s.lon,s.lat,s.hd=cam_at(t); s.k=s.hd*ppd_lat(s.lat)/H; s.Xc,s.Yc=XY(s.lon,s.lat)
        if View.NOCLAMP: return   # director framing fit (t916u): unclamped projection
        L0=G['LAYERS'][0]; s.k=min(s.k,L0['w']/L0['f']/W*0.999,L0['h']/L0['f']/H*0.999); hw,hh=W/2*s.k,H/2*s.k
        s.Xc=min(max(s.Xc,L0['x0']+hw),L0['x0']+L0['w']/L0['f']-hw); s.Yc=min(max(s.Yc,L0['y0']+hh),L0['y0']+L0['h']/L0['f']-hh)
    def box(s): return (s.Xc-W/2*s.k,s.Yc-H/2*s.k,s.Xc+W/2*s.k,s.Yc+H/2*s.k)
    def __call__(s,lo,la): X,Y=XY(lo,la); return ((X-s.Xc)/s.k+W/2,(Y-s.Yc)/s.k+H/2)
    def pxkm(s,la): return WPX/(40075.0*math.cos(math.radians(la)))/s.k
# ------------------------------------------------------------------ elements
EL=[]; CANW=[]; AN.HOST=EL; on=AN.on
AN.VIEW[0]=lambda t: View(t)   # t893u dwell scheduler: never hold a label into a cut / UI frame
def pop_env(t,a,b,dur=None):
    """v3 envelope (anim.env): pop-in 0->110->100 % in 0.25 s (C1 spring), pop-out 100->108->0 in 0.18 s"""
    al,sc,_=AN.env(t,a,b,dur); return al,sc
geo=lambda lo,la:('geo',lo,la); scr=lambda x,y:('scr',x,y)
def Label(text,anchor,a,b,size=70,col='white',rot=0,dx=0,dy=0): EL.append(dict(kind='spr',spr=text_sprite(text,size,col,rot),anchor=anchor,a=a,b=b,dx=dx,dy=dy,txt=text,size=size,label=True))
def Prop(name,anchor,a,b,w='M',rot=0,dx=0,dy=0,bob=True):
    """props on the S/M/L scale (anim.LAY: 11/15/19 % of frame width; legacy pixel widths map to the nearest token); screen anchors
    snap to the 12 px grid inside the safe area.
    t949u: name may be a models3d library stem / raw_*.jpg mapped via anim.EPISODE_PROP_MAP."""
    w=AN.prop_width(w); spr=prop_sprite(name,w,rot)
    if anchor[0]=='scr': anchor=('scr',)+AN.snap_scr(anchor[1],anchor[2],w,spr.height-80)
    meta=dict(kind='spr',spr=spr,anchor=anchor,a=a,b=b,dx=dx,dy=dy,bob=bob,txt=name,size_px=w,skind='prop')
    if isinstance(spr,Image.Image):
        meta['motion_preset']=spr.info.get('motion_preset')
        meta['icon_slug']=spr.info.get('icon_slug') or spr.info.get('library_stem') or name
    EL.append(meta)
def Badge(name,anchor,a,b,d=96,dx=0,dy=0): EL.append(dict(kind='spr',spr=badge_sprite(name,d),anchor=anchor,a=a,b=b,dx=dx,dy=dy,txt='badge:'+name,size_px=d,skind='badge'))
def Loop(anchor,a,b,r=60,col=(255,220,0)): EL.append(dict(kind='loop',anchor=anchor,a=a,b=b,r=r,col=col))
def Arrow(p0,p1,a,b,col=(255,255,255),bend=0.25,dur=0.6): EL.append(dict(kind='arrow',p0=p0,p1=p1,a=a,b=b,col=col,bend=bend,dur=dur))
def Shape(rings_km,anchor,a,b,col,alpha=120): EL.append(dict(kind='shape',rk=rings_km,anchor=anchor,a=a,b=b,col=col,alpha=alpha))
def GeoPoly(rs,a,b,col,alpha=90): EL.append(dict(kind='geopoly',rings=rs,a=a,b=b,col=col,alpha=alpha))
def Dot(anchor,a,b,r=13,col=(230,30,40)): EL.append(dict(kind='dot',anchor=anchor,a=a,b=b,r=r,col=col))
def km_rings(rs,min_pts=4):
    allp=[q for r in rs for q in r]; lo_c=(min(q[0] for q in allp)+max(q[0] for q in allp))/2; la_c=(min(q[1] for q in allp)+max(q[1] for q in allp))/2
    return [[((q[0]-lo_c)*111.32*math.cos(math.radians(q[1])),(q[1]-la_c)*110.57) for q in r] for r in rs if len(r)>=min_pts]
def apos(v,anc,dx,dy):
    if anc[0]=='on': return AN.apos(v,anc,dx,dy)
    if anc[0]=='geo': x,y=v(anc[1],anc[2]); return x+dx,y+dy
    return anc[1]+dx,anc[2]+dy
def _paste_clip(fr,s,x,y):
    if x>=W or y>=H or x+s.width<=0 or y+s.height<=0: return
    l,t=max(0,-x),max(0,-y); r,b=min(s.width,W-x),min(s.height,H-y); fr.alpha_composite(s.crop((l,t,r,b)),(x+l,y+t))
def paste_spr(fr,spr,x,y,al,sc,rot=0):
    if sc<=0 or al<=0: return
    s=spr
    if abs(sc-1)>0.005: s=spr.resize((max(1,int(spr.width*sc)),max(1,int(spr.height*sc))),Image.BILINEAR)
    if rot: s=s.rotate(rot,resample=Image.BILINEAR,expand=True)
    if al<1: s=s.copy(); s.putalpha(s.getchannel('A').point(lambda v:int(v*al)))
    _paste_clip(fr,s,int(x-s.width/2),int(y-s.height/2))
def loop_pts(x,y,r,frac):
    pts=[]
    for i in range(0,int(400*frac)+1,6):
        a=math.radians(i-90); rr=r*(1+0.08*math.sin(3*a))+i*0.03; pts.append((x+rr*math.cos(a)*1.15,y+rr*math.sin(a)))
    return pts
def thick(d,pts,col,w):
    if len(pts)<2: return
    d.line(pts,fill=(20,20,30,200),width=w+6,joint='curve'); d.line(pts,fill=col,width=w,joint='curve')
def draw_el(fr,d,v,e,t):
    al,sc,dsc=AN.env(t,e['a'],e['b'])
    if al<=0: return
    k=e['kind']
    if k=='spr':
        x,y=AN.lead(fr,v,e,t,al,e['spr'].height*0.3) if e.get('label') else apos(v,e['anchor'],e['dx'],e['dy']); rot=0
        x,y=AN.pin_safe(x,y,e,sc)   # round 2: screen-safe pin during fast moves
        spr=e['spr']; sem=isinstance(spr,Image.Image) and spr.info.get('icon_system') in ('silhouette_v1','extrude_v1','hero_prop_v1')
        if sem:
            dy,r,sm,over=AN.semantic_icon_transform(e,t); y+=dy; rot=r; sc*=sm; spr=over or spr
        elif e.get('bob'): y+=6*math.sin(2*math.pi*(t-e['a'])/2.4); rot=1.5*math.sin(2*math.pi*(t-e['a'])/3.1)
        elif not e.get('label'): y+=AN.live_float(t,e['a']); rot=2.0*math.sin(2*math.pi*(t-e['a'])/2.9)   # flags / non-system props
        if not sem: sc*=AN.breathe(t,e['a'])*AN.beat_gain(t)
        else: sc*=AN.beat_gain(t)   # semantic icons: no generic breathe
        AN.paste(fr,AN.gloss_sweep(spr,t,e['a']) if e.get('skind')=='badge' else spr,x,y,al,sc,rot,dsc)
    elif k=='loop':
        x,y=apos(v,e['anchor'],0,0); frac=1 if e['a']<=0.001 else min(1,(t-e['a'])/0.55)
        rr=e['r']*(AN.live_ring_r(t,e['a']) if frac>=1 else 1); P=loop_pts(x,y,rr,frac); thick(d,P,tuple(e['col'])+(int(255*al),),9)
        if frac>=1: AN.live_glint(d,P,t,e['a']+0.55,al,9)   # round 2: rotating highlight (lesson al)
    elif k=='dot':
        x,y=apos(v,e['anchor'],0,0); r=e['r']*sc; d.ellipse([x-r,y-r,x+r,y+r],fill=tuple(e['col'])+(int(255*al),),outline=(255,255,255,int(255*al)),width=4)
    elif k=='arrow':
        p0=apos(v,e['p0'],0,0); p1=apos(v,e['p1'],0,0); frac=min(1,(t-e['a'])/e['dur'])
        mx,my=(p0[0]+p1[0])/2,(p0[1]+p1[1])/2; nx,ny=-(p1[1]-p0[1]),p1[0]-p0[0]; mx+=nx*e['bend']; my+=ny*e['bend']
        pts=[((1-u)**2*p0[0]+2*(1-u)*u*mx+u*u*p1[0],(1-u)**2*p0[1]+2*(1-u)*u*my+u*u*p1[1]) for u in np.linspace(0,frac,max(2,int(40*frac)))]
        c=tuple(e['col'])+(int(255*al),); thick(d,pts,c,7)
        if frac>=1:
            q=pts[-4]; ang=math.atan2(p1[1]-q[1],p1[0]-q[0])
            for s2 in (2.55,-2.55): thick(d,[p1,(p1[0]+34*math.cos(ang+s2),p1[1]+34*math.sin(ang+s2))],c,7)
            AN.live_glint(d,pts,t,e['a']+e['dur'],al,7,closed=False)   # round 2: pulse travels along the arrow (lesson al)
    elif k=='shape':
        lo,la=e['anchor'][1],e['anchor'][2]; cx,cy=v(lo,la); pk=v.pxkm(la)*sc
        if e.get('drop'):   # real-size 'drop it on' beat: shape falls in from above and lands with a squash (GGT copy + bounce)
            u=(t-e['a'])/e['drop']; cy-=(1-AN.ease_in(min(1,max(0,u))))*720 if u<1 else 0; pk=v.pxkm(la)*(1+0.06*math.sin(math.pi*min(1,max(0,(u-1)/0.35))) if 1<=u<1.35 else 1)
        ov=Image.new('RGBA',(W,H)); od=ImageDraw.Draw(ov)
        for r in e['rk']:
            pts=[(cx+x*pk,cy-y*pk) for x,y in r]; od.polygon(pts,fill=tuple(e['col'])+(int(e['alpha']*al),)); od.line(pts+[pts[0]],fill=(255,255,255,int(255*al)),width=5)
            if t>e['a']+(e.get('drop') or 0)+0.35: AN.live_glint(od,pts[::max(1,len(pts)//120)],t,e['a'],al,6)   # round 2: highlighter sweeps the outline (lesson al)
        fr.alpha_composite(ov)
    elif k=='geopoly':
        ov=Image.new('RGBA',(W,H)); od=ImageDraw.Draw(ov)
        for r in e['rings']:
            pts=[v(*p) for p in r[::max(1,len(r)//400)]]; od.polygon(pts,fill=tuple(e['col'])+(int(e['alpha']*al),)); od.line(pts+[pts[0]],fill=tuple(min(255,c+120) for c in e['col'])+(int(255*al),),width=5)
        fr.alpha_composite(ov)
    elif k=='mask':   # time-faded overlay drawn from a geo mask fn (e.g. glowing ribbon)
        e['fn'](fr,v,al)
# ------------------------------------------------------------------ captions
CAPS=[]; DISP={}
def build_caps(disp=None):
    disp=disp or {}
    for k,txt in G['LINES'].items():
        toks=txt.split(); i=0; items=[]
        while i<len(toks):
            hit=None
            for ph,rep in disp.items():
                n=len(ph.split())
                if ' '.join(toks[i:i+n]).lower()==ph.lower(): hit=(n,rep)
            if hit: items.append((wt(k,i),' '.join(hit[1]))); i+=hit[0]
            else: items.append((wt(k,i),toks[i])); i+=1
        chunk=[]
        for j,(st,w) in enumerate(items):
            chunk.append((st,w)); cl=len(' '.join(c[1] for c in chunk)); nxt=items[j+1][0] if j+1<len(items) else end(k)+0.15
            if len(chunk)>=3 or cl>=14 or w[-1] in '.,?!' or j==len(items)-1: CAPS.append([chunk[0][0],nxt,' '.join(c[1] for c in chunk)]); chunk=[]
    for c in CAPS: c.append(text_sprite(c[2],56,'white',0,6))
CAP_Y=1400
SAFE=dict(bottom=1500,right_x=950,right_y0=880)   # Shorts overlay: title/channel bottom, action buttons right
def draw_cap(fr,t):
    for a,b,txt,spr in CAPS:
        if a<=t<b: u=min(1,(t-a)/0.12); paste_spr(fr,spr,W/2,CAP_Y,1,0.9+0.1*ease(u)); return
# ------------------------------------------------------------------ frame
def _sample(L,bx):
    f=L['f']; b=((bx[0]-L['x0'])*f,(bx[1]-L['y0'])*f,(bx[2]-L['x0'])*f,(bx[3]-L['y0'])*f)
    return L['img'].resize((W,H),Image.BILINEAR,box=b,reducing_gap=2.0 if (b[2]-b[0])>2*W else None), b
def _inside(L,bx): f=L['f']; return bx[0]>=L['x0'] and bx[1]>=L['y0'] and bx[2]<=L['x0']+L['w']/f and bx[3]<=L['y0']+L['h']/f
def frame(t,captions=True):
    v=View(t); bx=v.box(); LS=G['LAYERS']
    fr,_=_sample(LS[0],bx)
    for L in LS[1:]:
        if not _inside(L,bx): continue
        res=LS[0]['f']*v.k   # coarse px per screen px; <1 means coarse under-resolved
        cur=max(l['f'] for l in LS if _inside(l,bx) and l['f']<L['f']) if any(_inside(l,bx) and l['f']<L['f'] for l in LS) else LS[0]['f']
        r=cur*v.k; w=min(1,max(0,(1.3-r)/0.6))
        if w>0: f2,_=_sample(L,bx); fr=Image.blend(fr,f2,w) if w<1 else f2
    fr=fr.convert('RGBA'); vp=View(max(0,t-1/FPS))
    AN.draw(fr,v,t,'under',vp); d=ImageDraw.Draw(fr,'RGBA')
    for e in EL: draw_el(fr,d,v,e,t)
    AN.draw(fr,v,t,'over',vp); AN.draw(fr,v,t,'top',vp)
    if captions: draw_cap(fr,t)
    return fr.convert('RGB')
# ------------------------------------------------------------------ checks / render / mix
def bboxes(t):
    v=View(t); out=[]
    for e in EL:
        al,sc=pop_env(t,e['a'],e['b'])
        if al<0.6 or e['kind']!='spr' or t>e['b']: continue   # exiting (pop-out) elements don't count
        sc_pin=max(sc,1.0); x,y=AN.pin_safe(*apos(v,e['anchor'],e['dx'],e['dy']),e,sc_pin); s=e['spr']; bb=s.getchannel('A').point(lambda q:255 if q>90 else 0).getbbox()
        w,h=(bb[2]-bb[0])*sc,(bb[3]-bb[1])*sc; cx=x-s.width*sc/2+(bb[0]+bb[2])/2*sc; cy=y-s.height*sc/2+(bb[1]+bb[3])/2*sc
        box=(cx-w/2,cy-h/2,cx+w/2,cy+h/2)
        if box[2]>988:
            d=box[2]-988; box=(box[0]-d,box[1],988,box[3])
        if box[3]>1488:
            d=box[3]-1488; box=(box[0],box[1]-d,box[2],1488)
        nm=('prop:'+e['txt']) if e.get('skind')=='prop' else e['txt']
        out.append((nm,box))
    for a,b,txt,spr in CAPS:
        if a<=t<b:
            bb=spr.getchannel('A').point(lambda q:255 if q>90 else 0).getbbox(); w,h=bb[2]-bb[0],bb[3]-bb[1]; out.append(('CAP:'+txt,(W/2-w/2,CAP_Y-h/2,W/2+w/2,CAP_Y+h/2)))
    return out+AN.bboxes(v,t)

def _cam_moves(b0,b1):
    p=None
    for i in range(int(b0*8),int(b1*8)+1):
        c=cam_at(i/8)
        if p and (abs(math.log(c[2]/p[2]))>0.002 or math.hypot(c[0]-p[0],c[1]-p[1])/c[2]>0.001): return True
        p=c
    return False
def _prop_family(name):
    A_=json.load(open('/workspace/next6/eng_test/ggt_template/ASSET_LICENSES.json')); n=os.path.basename(str(name))
    for f in A_.get('files',[]):
        if f.get('kind')=='prop' and os.path.basename(f.get('path',''))==n and G['HERE'].rstrip('/').split('/')[-2] in f.get('path',''): return f.get('style_family')
    return None
def _el_span(name):
    """lifetime of the element that produced a bbox name, or None."""
    raw=name[5:] if name.startswith('prop:') else name
    for e in list(EL)+list(AN.A):
        tx=str(e.get('txt') or '')
        if tx==name or tx==raw or name.endswith(tx) and tx:
            return e.get('a'), e.get('b')
        if e.get('kind')=='count' and ('count:'+e['fmt'].format(e['v1'])==name or e['fmt'].format(e['v1'])==raw):
            return e.get('a'), e.get('b')
    return None

def check(ignore=()):
    bad=[]; seen=set()
    for i in range(0,G['NF'],5):
        t=i/FPS; bs=bboxes(t)
        for j,(n1,b1) in enumerate(bs):
            if b1[0]<8 or b1[1]<8 or b1[2]>W-8 or b1[3]>H-8: bad.append((round(t,2),'CUT',n1,''))
            if not n1.startswith(('badge:','CAP:')) and (b1[3]>SAFE['bottom'] or (b1[2]>SAFE['right_x']+40 and b1[3]>SAFE['right_y0'])): bad.append((round(t,2),'UI',n1,''))
            for n2,b2 in bs[j+1:]:
                if (n1,n2) in ignore or n1.startswith('badge:') or n2.startswith('badge:'): continue
                ix=max(0,min(b1[2],b2[2])-max(b1[0],b2[0])); iy=max(0,min(b1[3],b2[3])-max(b1[1],b2[1]))
                if ix*iy>0.04*min((b1[2]-b1[0])*(b1[3]-b1[1]),(b2[2]-b2[0])*(b2[3]-b2[1])):
                    s1,s2=_el_span(n1),_el_span(n2)
                    if s1 and s2 and None not in s1+s2:
                        ov=min(s1[1],s2[1])-max(s1[0],s2[0])
                        if ov<0.22: continue  # designed label handoff (one exits as the other enters)
                    bad.append((round(t,2),'OVERLAP',n1,n2))
    # STATIC (MOTION.md / t899u): OF-aligned. Camera still >3.5 s, or no-graphic still >3.5 s = blocking.
    _GL=AN.cam_segments(View,G['TOTAL'])[0]; GFX_LIM_=float(_TH.get('hold_no_entrance_max_s') or _TH.get('gfx_still_max_s') or 3.0)
    pops=sorted([e['a'] for e in EL if e['a']>0]+AN.real_starts()); last_cam=0.0; last_gfx=0.0; prev=cam_at(0)
    for i in range(1,int(G['TOTAL']*4)):
        t=i/4; c=cam_at(t); mv=_of_moving(prev,(c[0],c[1],c[2]),0.25); prev=c
        hit=any(t-0.25<p<=t for p in pops)
        if mv: last_cam=t
        if hit or any(_ga<=t<=_gb for _ga,_gb in _GL): last_gfx=t   # unified spec: a hold resets only on an entrance or a GLIDE (like the ref hold_no_entrance_s)
        # round 2 (t899u reconciled with lesson ah): a still camera during a hold is allowed; STATIC gfx + LIVING + BEAT_SYNC carry the motion
        if t-last_gfx>GFX_LIM_: bad.append((round(last_gfx,2),'HOLD_EMPTY',f'hold with no entrance {t-last_gfx:.1f}s > {GFX_LIM_:.2f}s from {last_gfx:.2f}s','')); last_gfx=t
    res=[]
    for b in bad:
        if b[1:] not in seen: seen.add(b[1:]); res.append(b)
    dc,dw=AN.declutter_check(EL,G['TL'],G['TOTAL'],FPS,words=G['LINES'])   # declutter rules (t875u)
    for i in range(0,G['NF'],5):   # layout rules (t880u): spacing between people / props / badges, edge margin
        for x in AN.layout_check(bboxes(i/FPS)):
            if x not in seen: seen.add(x); res.append((round(i/FPS,2),)+x)
    res+=AN.size_check(EL)+AN.rot_check()+AN.anchor_check(EL)
    res+=AN.text_rules_check(EL,G['TL'],G['TOTAL'],View)   # t892u LEADER/LDOT/LDIST, t893u DWELL/CHURN
    res+=AN.region_mark_check(EL,G['TL'],G['LINES'],G['WORDS'],G.get('EP') or {})   # t899u REGION_MARK
    res+=AN.beat_sync_check(EL,word_times(),G['TOTAL'])   # t900u BEAT_SYNC
    res+=AN.icon_quality_check(EL)   # t911u ICON_QUALITY
    res+=AN.icon_motion_meaning_check(EL)  # t932u ICON_MOTION_MEANING
    res+=AN.ref4_kit_check(EL)  # t938u REF4_KIT
    res+=AN.glide_speed_check(View,G['TOTAL'],_TH)   # unified spec SPEED: glides only
    json.dump(dict(speed=AN.SPEED_STATS,grammar=getattr(AN,'GRAM_STATS',None),follow_n=getattr(AN,'FOLLOW_N',None)),open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])),'speed_sim.json'),'w'),indent=1)
    res+=AN.camera_grammar_check(View,G['TOTAL'],EL)   # ported lessons ah/ai/ak: HOLD_ZOOM, WIDE_CLIP, GLIDE
    res+=AN.living_motion_check(View,EL,draw_el,G['TOTAL'])   # ported lesson al: LIVING
    rb,rbad=AN.rubric(EL,G['TL'],_cam_moves,_prop_family); res+=rbad; print('RUBRIC '+json.dumps(rb))
    for w in dw: print('WARN',w)
    res+=[tuple(x) for x in G.get('SOLVER',[])]   # t916u: SOLVER (unresolved) / HAND_CAM are blocking
    return res+dc
def sfx_events(named=None):
    ev=[]
    for a,b in zip(CAM,CAM[1:]):
        if math.hypot(b[1]-a[1],b[2]-a[2])>0.3*min(a[3],b[3]) or abs(math.log(b[3]/a[3]))>0.5:
            if b[0]-a[0]<4: ev.append([round(a[0],3),'whooshL',-7])
    for e in EL:
        if e['a']>0.2 and e['kind']=='spr': ev.append([round(e['a'],3),'popb',-30])
    for e in EL:
        if (named or {}).get(e.get('txt')) and e['a']>0.2: ev.append([round(e['a'],3),*named[e['txt']]])
    ev+=AN.sfx(); ev.sort(); out=[]
    for x in ev:
        if out and x[1] in ('popb','tick') and abs(x[0]-out[-1][0])<0.12: continue
        out.append(x)
    return out
def render_chunk(i0,i1,out):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-threads','2',out],stdin=subprocess.PIPE)
    for i in range(i0,i1): p.stdin.write(frame(i/FPS).tobytes())
    p.stdin.close(); p.wait()
def render_all(nw=3,named=None,music="/workspace/next6/bgm/loop75-a.wav",seed=41):
    WK=G['WK']; NF=G['NF']; os.makedirs(f'{WK}/parts',exist_ok=True); cuts=[round(NF*j/nw) for j in range(nw+1)]; procs=[]
    for j in range(nw):
        pid=os.fork()
        if pid==0: os.nice(10); render_chunk(cuts[j],cuts[j+1],f'{WK}/parts/p{j}.mp4'); os._exit(0)
        procs.append(pid)
    for pid in procs: os.waitpid(pid,0)
    open(f'{WK}/parts/list.txt','w').write(''.join(f"file 'p{j}.mp4'\n" for j in range(nw)))
    subprocess.run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',f'{WK}/parts/list.txt','-c','copy',f'{WK}/video.mp4'],check=True)
    json.dump(dict(ep=G['HERE'],total=G['TOTAL'],lines={k:[a,b] for k,(a,b) in G['TL'].items()}),open(f'{WK}/timeline.json','w'))
    json.dump(sfx_events(named),open(f'{WK}/sfx.json','w'))
    json.dump({"file":music,"start":0.0,"tempo":1.0,"db":-16,"duck":-4,"mixer":"v2","seed":seed,"beat_snap":False},open(f'{WK}/music.json','w'))
def mux(out_mp4,thumb):
    WK=G['WK']; subprocess.run(['ffmpeg','-v','error','-y','-i',f'{WK}/video.mp4','-i',f'{WK}/mix.wav','-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','256k','-ar','48000','-t',str(G['TOTAL']),'-movflags','+faststart',out_mp4],check=True)
    subprocess.run(['ffmpeg','-v','error','-y','-i',out_mp4,'-frames:v','1','-q:v','1',thumb],check=True)
def sheet(out,ts,src=None):
    ims=[]
    for t in ts:
        if src:
            p=f'/tmp/ggtf_{t:.2f}.jpg'; subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',src,'-frames:v','1','-q:v','2',p],check=True); ims.append(Image.open(p))
        else: ims.append(frame(t))
    cols=6; w,h=360,640; rows=(len(ims)+cols-1)//cols; S=Image.new('RGB',(cols*w,rows*(h+30)),(20,20,20)); d=ImageDraw.Draw(S)
    for i,(t,im) in enumerate(zip(ts,ims)):
        x,y=(i%cols)*w,(i//cols)*(h+30); S.paste(im.resize((w,h),Image.LANCZOS),(x,y+30)); d.text((x+8,y+6),f't={t:.2f}s',fill='white',font=_font(20))
    S.save(out,quality=88)
def word_times():
    out=[]
    for k in G['LINES']:
        n=len(G['LINES'][k].split())
        for i in range(n): out.append(wt(k,i))
    return out
def schedule_beats():
    """beat scheduler: something new every ~1.5-2 s, snapped to word onsets (anim.CFG['beats'] s; 0 disables)"""
    if not AN.CFG.get('beats'): return
    ev=[e['a'] for e in EL]+[e['a'] for e in AN.A]+[c[0] for a,c in zip(CAM,CAM[1:]) if round(a[0],4) not in HOLD and (abs(a[1]-c[1])+abs(a[2]-c[2])>1e-6 or abs(math.log(c[3]/a[3]))>0.02)]
    AN.auto_beats(ev,word_times(),G['TOTAL'])
def main(named=None,check_ignore=()):
    AN.snap_to_words(EL,word_times(),lead=0.04)   # t900u/t901u: snap first so dwell/declutter see final times
    AN.snap_to_words(AN.A,word_times(),lead=0.04)
    _snapEL=list(EL); _snapA=list(AN.A); _snapT=[(e,e['a'],e.get('b')) for e in EL+AN.A]   # t916u: declutter re-runs with the solved camera
    G['DECLUTTER']=AN.auto_declutter(EL,G['TL'],G['TOTAL'])   # t875u: <=3 labels, <=1 big number, no stale/duplicate labels or badges
    # t916u: the camera is derived by ggt_template/director.py (framing per line from the scene's anchors, hook fly-in, auto mid-glides
    # in long holds, resolver loop over check()); scenes declare beats + anchors only (HAND_CAM blocks hand-placed keys)
    def _finalize():
        EL[:]=_snapEL; AN.A[:]=_snapA
        for e,a_,b_ in _snapT: e['a']=a_; e['b']=b_
        CAM.sort(key=lambda k:k[0]); G['DECLUTTER']=AN.auto_declutter(EL,G['TL'],G['TOTAL'])   # dwell guard now sees the real frame
        CAM.sort(key=lambda k:k[0]); AN.FOLLOW_N=AN.follow_heads(CAM,HOLD,cam_at,EL,AN.A,G['TOTAL'],View)   # round 2 follow-pan on route/arrow heads
        apply_drift(); schedule_beats()   # lesson ah / GGT hold grammar: steady holds, calm 1 %/s breathing
    import director as DR
    _files=[os.path.join(G['HERE'],f) for f in ('scenes.py','lines.json','tts/words.json','episode.json')]+[os.path.join(os.path.dirname(os.path.abspath(__file__)),f) for f in ('engine.py','anim.py','refs_metrics.json')]
    G['CAMSOLVE']=DR.run(CAM,HOLD,View,G['TL'],[(wt(k,i),tok) for k in G['LINES'] for i,tok in enumerate(G['LINES'][k].split())],G['TOTAL'],EL,AN.A,
        lambda: check(check_ignore),_finalize,ignore=check_ignore,bar=GFX_STILL_LIM,here=G['HERE'],G=G,files=_files,beats=AN.BEATS,bboxes=bboxes)
    cmd=sys.argv[1] if len(sys.argv)>1 else 'info'
    if cmd=='info': print('TOTAL',G['TOTAL'],'NF',G['NF']); print(json.dumps({k:[round(a,2),round(b,2)] for k,(a,b) in G['TL'].items()}))
    elif cmd=='check':
        for b in check(check_ignore): print(b)
        print('checked')
    elif cmd=='cam':   # debug: camera state + View box at the given times
        for x in sys.argv[2:]:
            v=View(float(x)); print(x,[round(q,3) for q in cam_at(float(x))],'k=%.4f'%v.k,'valley->',[round(q) for q in v(31.0,28.2)])
    elif cmd=='starts':   # debug: entrances after snap/declutter in [t0,t1]
        t0,t1=float(sys.argv[2]),float(sys.argv[3])
        for e in sorted(EL+AN.A,key=lambda e:e['a']):
            if t0<=e['a']<=t1: print(round(e['a'],2),round(e.get('b',0),2),e['kind'],str(e.get('txt',''))[:30])
    elif cmd=='pre': sheet(f"{G['WK']}/{sys.argv[2]}",[float(x) for x in sys.argv[3:]])
    elif cmd=='render': render_all(int(sys.argv[2]) if len(sys.argv)>2 else 3,named)
    elif cmd=='summary': json.dump(dict(type=G.get('TYPE'),beats=len(AN.BEATS),anim_elements=len(AN.A),total=G['TOTAL'],nf=G['NF'],fps=FPS,lines={k:[round(a,3),round(b,3)] for k,(a,b) in G['TL'].items()},cover_t=G.get('COVER_T',0.0)),open(f"{G['WK']}/scene_info.json",'w'),indent=1)
    elif cmd=='layout': write_layout(f"{G['WK']}/layout.json")
    elif cmd=='declutter': print('\n'.join(map(str,AN.DLOG)))

def bm_mosaic(name,lon0,lat0,lon1,lat1):
    """Blue Marble (bm12000, PD) land + Natural Earth bathymetry (PD) ocean, resampled to Web Mercator at ZW -> maps3/<name>.jpg/.json (src='bm')."""
    if os.path.exists(f"{M3}/{name}.jpg"): return
    BMi=Image.open('/workspace/research/basemap/bm12000.jpg'); P=BMi.width/360; BA=Image.open('/workspace/research/basemap/ne_bathy_8192.png').convert('RGB'); PB=BA.width/360
    x0,x1=int(wx(lon0)),int(wx(lon1)); y0,y1=int(wy(lat1)),int(wy(lat0)); w,h=x1-x0,y1-y0
    lats=np.array([lat_of(y0+j+0.5) for j in range(h)]); lons=lon0+(np.arange(w)+0.5)/w*(lon1-lon0)
    def samp(img,ppd):
        cx0,cx1=int((lon0+180)*ppd),int((lon1+180)*ppd)+2; cy0,cy1=int((90-lat1)*ppd),int((90-lat0)*ppd)+2
        A=np.array(img.crop((cx0,cy0,cx1,cy1)).convert('RGB')).astype(np.float32)
        u=(lons+180)*ppd-cx0; v=(90-lats)*ppd-cy0
        from scipy.ndimage import map_coordinates
        V,U=np.meshgrid(v,u,indexing='ij'); return np.stack([map_coordinates(A[...,c],[V,U],order=1) for c in range(3)],-1).clip(0,255).astype('uint8')
    land=Image.fromarray(samp(BMi,P)); oc=Image.fromarray(samp(BA,PB))
    a=np.array(land).astype(int); r,g,b=a[...,0],a[...,1],a[...,2]
    om=Image.fromarray(((b>r+18)&(b>g+12)&(r<70)).astype('uint8')*255).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.5))
    land=land.filter(ImageFilter.UnsharpMask(2,160,2)); bg=land.copy(); bg.paste(oc,(0,0),om)
    bg=ImageEnhance.Contrast(ImageEnhance.Brightness(ImageEnhance.Color(bg).enhance(1.1)).enhance(0.95)).enhance(1.1)
    bg.save(f"{M3}/{name}.jpg",quality=93)
    json.dump(dict(x0=(x0/WPX*2-1)*math.pi,x1=(x1/WPX*2-1)*math.pi,ytop=(1-y0/WPX*2)*math.pi,ybot=(1-y1/WPX*2)*math.pi,w=w,h=h,z=ZW,src='bm',
       src_detail='NASA Blue Marble (Wikimedia, public domain) + Natural Earth bathymetry (public domain)',commercial_ok=True),open(f"{M3}/{name}.json","w"),indent=1)

def write_layout(path,step=0.5):
    """bbox of every visible label / prop / badge / subtitle every `step` s (+ each camera keyframe), and narration line times"""
    ts=sorted(set([round(i*step,2) for i in range(int(G['TOTAL']/step)+1)]+[round(k[0],2) for k in CAM if 0<=k[0]<=G['TOTAL']]))
    fr=[dict(t=t,camera=dict(zip(('lon','lat','hdeg'),[round(x,4) for x in cam_at(t)])),items=[dict(name=n,kind=('subtitle' if n.startswith('CAP:') else 'badge' if n.startswith('badge:') else 'prop' if n.endswith(('.jpg','.png')) else 'label'),bbox=[int(q) for q in b]) for n,b in bboxes(t)]) for t in ts]
    json.dump(dict(frame_size=[W,H],fps=FPS,caption_y=CAP_Y,lines={k:[round(a,3),round(b,3)] for k,(a,b) in G['TL'].items()},frames=fr),open(path,'w'))
