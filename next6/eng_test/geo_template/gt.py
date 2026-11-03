"""gt — GeoGlobeTales-style map episode template (data-driven).
An episode = lines.json (+TTS via takes_nolock.py) + an episode script that builds:
  CAM   : camera keyframes  [(time, lon, lat, scale[, style])]   style in {"sat","flat","parch"}
  ACTORS: list of actors (Cutout, Prop, Label, Tag, Stamp, Counter, Arrow, Pulse, Inset, Border, Custom)
and calls run(Episode(...)).  Times can be numbers or anchors made with at("L03",+0.2) / word("L03",2).
See README.md for the full spec."""
import os,sys,math,json,pickle,numpy as np,skia
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fc_paths import REMAKE_GEO3D
sys.path.insert(0, REMAKE_GEO3D)
from epkit import Scene,Timeline,fade,seg,pop,M,W,H,FPS,clamp,ease,eio,eo,spring,SAMP
import fx, props as R
CY=M.CY
ADM1=pickle.load(open(f"{HERE}/data/adm1.pkl","rb"))
TF_SERIF=skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/sand-box/google/IM Fell English SC/IMFellEnglishSC-Regular.ttf") or M.TF_LAB
# ================================================================ geometry
def rings_of(spec):
    """'KOR' (Natural Earth country) | ('KOR','Seoul') admin-1 | list of (N,2) lon/lat arrays"""
    if isinstance(spec,str): return M.BYISO[spec]["rings"]
    if isinstance(spec,tuple): return ADM1[spec[0]][spec[1]]
    return spec
def ring_area(r):
    r=np.asarray(r,float); x,y=r[:,0],r[:,1]; return abs(np.dot(x,np.roll(y,1))-np.dot(y,np.roll(x,1)))/2
def merc_path(rings,minpts=4,minarea=0.0):
    p=skia.Path()
    for r in rings:
        r=np.asarray(r,float)
        if len(r)<minpts or (minarea>0 and ring_area(r)<minarea): continue
        x,y=M.merc(r[:,0],r[:,1]); p.moveTo(float(x[0]),float(y[0]))
        for a,b in zip(x[1:],y[1:]): p.lineTo(float(a),float(b))
        p.close()
    p.setFillType(skia.PathFillType.kWinding); return p
def view_matrix(view):
    cx,cy,s=view[:3]; m=skia.Matrix(); m.setAll(s,0,W/2-cx*s, 0,-s,CY+cy*s, 0,0,1); return m
def scr(view,lon,lat): x,y=M.to_screen(view,lon,lat); return float(x),float(y)
# ================================================================ time anchors
class _A:
    def __init__(s,f): s.f=f
    def __add__(s,d): return _A(lambda tl,f=s.f:f(tl)+d)
    __radd__=__add__
    def __sub__(s,d): return _A(lambda tl,f=s.f:f(tl)-d)
def at(line,d=0.0): return _A(lambda tl:tl.a(line)+d)
def end(line,d=0.0): return _A(lambda tl:tl.b(line)+d)
def word(line,i,d=0.0): return _A(lambda tl:tl.w(line,i)+d)
def tot(d=0.0): return _A(lambda tl:tl.total+d)
class Dyn:
    """time-varying actor kwarg: Dyn(lambda t,tl: value)"""
    def __init__(s,f): s.f=f
def T(v,tl): return v.f(tl) if isinstance(v,_A) else (v if v is not None else None)
# ================================================================ base map styles
class Base:
    """sat = mosaic layers (mapr3); flat = GeoGlobeTales vintage colours over the sat relief; parch = parchment/ink (history beats)"""
    def __init__(s):
        s._land=None; s._paper=None
    def land(s):
        if s._land is None:
            s._land=[]
            for c in M.COUNTRIES:
                b=c["path"].getBounds(); s._land.append((c["path"],b))
        return s._land
    def paper(s):
        if s._paper is None:
            rg=np.random.default_rng(5); n=rg.random((H//2,W//2)).astype(np.float32)
            from PIL import Image,ImageFilter
            a=np.asarray(Image.fromarray((n*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)/255
            b=np.asarray(Image.fromarray((rg.random((H//16,W//16))*255).astype(np.uint8)).resize((W//2,H//2),Image.BICUBIC)).astype(np.float32)/255
            v=(0.55*a+0.45*b); img=np.dstack([(v*255).astype(np.uint8)]*3+[np.full(v.shape,255,np.uint8)])
            s._paper=skia.Image.fromarray(img,colorType=skia.kRGBA_8888_ColorType)
        return s._paper
    styles={}      # opt-in extra base styles: name -> fn(cv,view,t)  (e.g. ggt_kit registers "ggt")
    def draw(s,cv,view,style,t=0.0):
        if style in s.styles: s.styles[style](cv,view,t); return
        if style=="sat": M.draw_base(cv,view); return
        cx,cy,sc=view[:3]; half_w=W/2/sc; half_h=H/sc
        vr=skia.Rect(cx-half_w,cy-half_h,cx+half_w,cy+half_h)
        if style=="flat": sea,land,coast,relief=(78,128,140),(214,182,128),(120,92,60),0.30
        else: sea,land,coast,relief=(196,174,132),(232,212,168),(92,62,34),0.18
        M.draw_base(cv,view)
        cv.drawColor(R.C(sea,1-relief))
        with M.MapCanvas(cv,view) as c:
            pl=R.P(land,1-relief*0.6); pc=R.P(coast,0.85,stroke=(2.2 if style=="flat" else 2.8)/sc)
            for p,b in s.land():
                if b.right()<vr.left() or b.left()>vr.right() or b.top()>vr.bottom() or b.bottom()<vr.top(): continue
                c.drawPath(p,pl)
            for p,b in s.land():
                if b.right()<vr.left() or b.left()>vr.right() or b.top()>vr.bottom() or b.bottom()<vr.top(): continue
                c.drawPath(p,pc)
        # graticule
        step=10 if sc<3000 else (2 if sc<20000 else 0.5)
        g=R.P((255,255,255) if style=="flat" else (110,80,45),0.10 if style=="flat" else 0.22,stroke=1.4)
        lon0,_=M.merc(0,0)
        for lon in np.arange(-180,180,step):
            x,_=M.merc(lon,0); X=W/2+(x-cx)*sc
            if 0<=X<=W: cv.drawLine(float(X),0,float(X),H,g)
        for lat in np.arange(-80,81,step):
            _,y=M.merc(0,lat); Y=CY-(y-cy)*sc
            if 0<=Y<=H: cv.drawLine(0,float(Y),W,float(Y),g)
        pp=skia.Paint(BlendMode=skia.BlendMode.kOverlay); pp.setAlphaf(0.55 if style=="parch" else 0.18)
        cv.drawImageRect(s.paper(),skia.Rect(0,0,W,H),SAMP,pp)
        if style=="parch":
            v=skia.Paint(Shader=skia.GradientShader.MakeRadial((W/2,H*0.48),H*0.68,[0x00000000,R.C((70,40,10),0.0),R.C((70,40,10),0.55)],[0,0.6,1])); cv.drawRect(skia.Rect(0,0,W,H),v)
BASE=Base()
# ================================================================ camera
class Cam:
    """keys: [(t, lon, lat, scale, style)]; eased (eio) between keys, log-scale zoom, + slow drift so nothing is static.
    hold keys: a key's motion continues with 'drift' (scale *= 1+drift*dt).  style switches crossfade over xf seconds."""
    def __init__(s,keys,drift=0.018,xf=0.35,float_px=55,float_cycles=4,hook=None):
        """hook=dict(ll=(lon,lat), s=scale, land=1.2, back=1.3): frame 0 is this wide (world/continent) view, the camera dives
        to the first script key by t=land (easeOutExpo), and from tot-back it pulls back out to the SAME wide view (loop seam)."""
        s.raw=keys; s.drift=drift; s.xf=xf; s.k=None; s.fpx=float_px; s.fcyc=float_cycles; s.hook=hook; s.expo=set()
    def view(s,t):
        cx,cy,sc=s._view(t)[:3]
        if s.fpx:        # slow circular 'float' (constant speed, never static; whole cycles over the episode so the loop seam matches)
            ph=2*math.pi*s.fcyc*t/s.TOT; cx+=s.fpx*math.sin(ph)/sc; cy+=s.fpx*0.8*(math.cos(ph)-1)/sc
        return (cx,cy,sc)
    def bind(s,tl):
        s.TOT=tl.total; s.k=[]
        for k in s.raw:
            t,lon,lat,sc=k[:4]; st=k[4] if len(k)>4 else None
            s.k.append((T(t,tl),M.mview(lon,lat,sc),st))
        s.k.sort(key=lambda q:q[0])
        if s.hook:
            h=s.hook; wv=M.mview(h["ll"][0],h["ll"][1],h.get("s",450)); land=h.get("land",1.2); back=h.get("back",1.3)
            k0=s.k[0]; s.k=[(max(q[0],land),q[1],q[2]) for q in s.k]
            if s.k[0][2] is None: s.k[0]=(s.k[0][0],s.k[0][1],"sat")
            s.k=[(0.0,wv,"sat")]+s.k
            if h.get("ease","expo")=="expo": s.expo.add(0)
            tb=tl.total-back; s.k=[q for q in s.k if q[0]<tb-1e-3]; vb=s._view(tb)
            s.k+=[(tb,vb,None),(tl.total,wv,"sat")]
        last="sat"
        for i,(t,v,st) in enumerate(s.k):
            if st is None: s.k[i]=(t,v,last)
            else: last=st
    def _view(s,t):
        K=s.k
        if t<=K[0][0]: return K[0][1]
        for i in range(len(K)-1):
            t0,v0,_=K[i]; t1,v1,_=K[i+1]
            if t<t1:
                if np.allclose(v0,v1): v=v0; d=t-t0
                else:
                    u=(t-t0)/(t1-t0); e=(1-2**(-10*u))/(1-2**-10) if i in s.expo else eio(u)
                    return M.lerpview(v0,v1,e)
                return (v[0],v[1],v[2]*(1+s.drift*d))
        v=K[-1][1]; return (v[0],v[1],v[2]*(1+s.drift*(t-K[-1][0])))
    def style(s,t):
        """[(style, weight)]"""
        K=s.k; cur=K[0][2]
        for i in range(1,len(K)):
            if K[i][2]!=K[i-1][2]:
                tc=K[i][0]
                if t<tc-s.xf/2: break
                if t<tc+s.xf/2:
                    w=ease((t-(tc-s.xf/2))/s.xf); return [(K[i-1][2],1-w),(K[i][2],w)]
            cur=K[i][2] if t>=K[i][0] else cur
        for i in range(len(K)):
            if t>=K[i][0]-s.xf/2: cur=K[i][2]
        return [(cur,1.0)]
# ================================================================ actors
class Actor:
    z=0; layer="map"          # "map" (drawn with the map, geo-anchored) | "screen" (overlay, above map actors)
    def __init__(s,t0,t1,**kw):
        s.t0r,s.t1r=t0,t1; s.kw=kw; s.z=kw.get("z",s.z); s.layer=kw.get("layer",s.layer)
    def bind(s,tl): s.t0=T(s.t0r,tl); s.t1=T(s.t1r,tl) if s.t1r is not None else 1e9; s.tl=tl
    def life(s,t,fi=0.12,fo=0.2):
        if t<s.t0 or t>s.t1+fo: return 0.0
        return clamp((t-s.t0)/fi)*clamp((s.t1+fo-t)/fo)
    def k(s,t): return clamp(spring(t-s.t0),0,1.25) if t>=s.t0 else 0.0
    def kout(s,t,fo=0.2): return 1.0 if t<=s.t1 else clamp(1-(t-s.t1)/fo)
    def sfx(s): return []
    def draw(s,cv,view,t): pass
def _pos(p,view,t):
    """p: (lon,lat) | ('scr',xf,yf) | callable(t)->either | list of (t,lon,lat) keyframes"""
    if callable(p): p=p(t)
    if isinstance(p,list):
        ks=p; sc_=ks[0][1]=="scr"; o=2 if sc_ else 1
        if t<=ks[0][0]: q=ks[0][o:]
        elif t>=ks[-1][0]: q=ks[-1][o:]
        else:
            for a,b in zip(ks,ks[1:]):
                if t<b[0]: u=eio((t-a[0])/(b[0]-a[0])); q=(a[o]+(b[o]-a[o])*u,a[o+1]+(b[o+1]-a[o+1])*u); break
        p=("scr",*q) if sc_ else tuple(q)
    if isinstance(p,tuple) and len(p)==3 and p[0]=="scr": return p[1]*W,p[2]*H
    return scr(view,*p)
LATE=None   # list while an episode frame collects late labels (Cutout label_late=True)
class Cutout(Actor):
    """territory cut-out: flag/colour-textured top, extruded side (thickness), drop shadow, white edge.
    anims (all optional, functions of time via keyframe lists [(t,value)] or callables):
      lift   px the piece floats above the map (shadow grows)       slide  (dx,dy) screen px
      scale  extra scale about the piece centroid (pop uses spring) rot    degrees
      split  dict(angle=deg, gap=px)  -> two halves pushed apart     fill   0..1 radial colour wipe (fill_col)
      lid    px the top lifts revealing a dark 'underground' copy (with glow col) below"""
    z=5
    def __init__(s,t0,t1,shape,tex=None,col=(220,60,60),side=None,thick=14,edge=(255,255,255),lift=18,popin=True,label=None,**kw):
        super().__init__(t0,t1,**kw); s.rings=rings_of(shape); s.path=merc_path(s.rings,minarea=kw.get("minarea",0.004)); s.tex=tex; s.col=col
        s.side=side; s.thick=thick; s.edge=edge; s.popin=popin; s.label=label
        if isinstance(lift,(int,float)): s.lift0=lift
        else: s.lift0=18; s.kw["lift"]=lift
        b=s.path.computeTightBounds(); s.mb=(b.left(),b.top(),b.right(),b.bottom())
        big=max(s.rings,key=len); x,y=M.merc(np.asarray(big)[:,0],np.asarray(big)[:,1]); s.mc=(float(x.mean()),float(y.mean()))
        if s.side is None:
            if tex is not None:
                a=tex.toarray(colorType=skia.kRGBA_8888_ColorType)[...,:3].reshape(-1,3).mean(0); s.side=tuple(int(v*0.5) for v in a)
            else: s.side=R.shade(col,0.55)
    def anim(s,name,t,default):
        v=s.kw.get(name)
        if v is None: return default
        if callable(v): return v(t)
        if isinstance(v,list):
            ks=[(T(a,s.tl),b) for a,b in v]
            if t<=ks[0][0]: return ks[0][1]
            if t>=ks[-1][0]: return ks[-1][1]
            for (a,va),(b,vb) in zip(ks,ks[1:]):
                if t<b:
                    u=eio((t-a)/(b-a))
                    if isinstance(va,tuple): return tuple(x+(y-x)*u for x,y in zip(va,vb))
                    return va+(vb-va)*u
        return v
    def draw(s,cv,view,t):
        al=s.life(t)*s.kout(t)
        if al<=0: return
        k=s.k(t) if s.popin else 1.0
        sp=skia.Path(s.path); sp.transform(view_matrix(view))
        cx=W/2+(s.mc[0]-view[0])*view[2]; cy=CY-(s.mc[1]-view[1])*view[2]
        lift=s.anim("lift",t,s.lift0)*min(1,k); dx,dy=s.anim("slide",t,(0,0)); sc=s.anim("scale",t,1.0)*(0.2+0.8*k); rot=s.anim("rot",t,0.0)
        m=skia.Matrix(); m.setTranslate(-cx,-cy); m.postScale(sc,sc); m.postRotate(rot); m.postTranslate(cx+dx,cy+dy); sp.transform(m)
        sb=sp.computeTightBounds()
        if sb.right()<-200 or sb.left()>W+200 or sb.bottom()<-200 or sb.top()>H+200: return
        span=max(sb.width(),sb.height()); th=min(s.thick,max(4,span*0.05)) if s.thick>0 else 0     # thick=0: flat piece (GGT flag fill), no extruded side
        split=s.anim("split",t,None)
        pieces=[(sp,0,0)]
        if split and split.get("gap",0)>0.5:
            an=math.radians(split.get("angle",0)); nx,ny=-math.sin(an),math.cos(an); g=split["gap"]/2; B=4000
            ccx,ccy=sb.centerX(),sb.centerY(); ux,uy=math.cos(an),math.sin(an)
            def half(sg):
                h=R.poly([(ccx-ux*B,ccy-uy*B),(ccx+ux*B,ccy+uy*B),(ccx+ux*B+sg*nx*B,ccy+uy*B+sg*ny*B),(ccx-ux*B+sg*nx*B,ccy-uy*B+sg*ny*B)])
                return skia.Op(sp,h,skia.PathOp.kIntersect_PathOp)
            pieces=[(half(1),nx*g,ny*g),(half(-1),-nx*g,-ny*g)]
        lid=s.anim("lid",t,0.0)
        for p,ox,oy in pieces:
            if p is None: continue
            p=skia.Path(p); p.offset(ox,oy)
            # shadow
            shd=s.kw.get("shadow")        # opt-in (dx,dy,blur,alpha) screen px; GGT flag cut-out (user ref 2026-10-22): (0,8,8,0.45)
            if shd: sh=skia.Path(p); sh.offset(shd[0],shd[1]); cv.drawPath(sh,R.P((0,0,0),shd[3]*al,blur=shd[2]))
            else: sh=skia.Path(p); sh.offset(lift*0.35+5,lift*0.8+8); cv.drawPath(sh,R.P((0,0,0),0.38*al,blur=6+lift*0.35))
            if lid>0.5:     # underground revealed below the lifted lid
                cv.drawPath(p,R.P((14,18,26),al)); cv.drawPath(p,R.P(s.kw.get("lid_glow",(60,230,140)),0.55*al,stroke=6,blur=6))
                if s.kw.get("lid_fn"): cv.save(); cv.clipPath(p,doAntiAlias=True); s.kw["lid_fn"](cv,view,t,clamp(lid/max(1,s.kw.get("lid_max",230)))); cv.restore()
            top=skia.Path(p); top.offset(0,-lift-lid)
            for i in range(int(th),0,-2):
                q=skia.Path(top); q.offset(0,i); cv.drawPath(q,R.P(R.shade(s.side,0.85+0.15*i/th),al))
            if th>0: q=skia.Path(top); q.offset(0,th); cv.drawPath(q,R.P(R.INK,0.35*al,stroke=2))
            cv.save(); cv.clipPath(top,doAntiAlias=True)
            tb=top.computeTightBounds()
            if s.tex is not None:
                fw,fh=s.tex.width(),s.tex.height(); kk=max(tb.width()/fw,tb.height()/fh)*1.06
                pp=skia.Paint(); pp.setAlphaf(al)
                if s.kw.get("tex_tint"):                 # opt-in: per-channel multiply (+ desaturate) of the flag texture, e.g. GGT's warm muted flags
                    tr,tg,tb_=s.kw["tex_tint"][:3]; ds=s.kw["tex_tint"][3] if len(s.kw["tex_tint"])>3 else 0.0
                    lr,lg,lb=0.299*ds,0.587*ds,0.114*ds
                    pp.setColorFilter(skia.ColorFilters.Matrix([tr*(1-ds+lr),tr*lg,tr*lb,0,0, tg*lr,tg*(1-ds+lg),tg*lb,0,0, tb_*lr,tb_*lg,tb_*(1-ds+lb),0,0, 0,0,0,1,0]))
                if s.kw.get("tex_fit")=="stretch" and s.kw.get("cloth"):   # opt-in waving cloth: texture drawn in vertical strips displaced by a travelling sine (clipped to the exact coastline)
                    cl=s.kw["cloth"]; ob=tb.makeOutset(2,2); N=int(cl.get("strips",36)); amp=cl.get("amp",0.012)*ob.height(); lam=cl.get("lam",0.5)*ob.height(); om=2*math.pi*cl.get("freq",0.33)
                    for i in range(N):
                        x0_=ob.left()+ob.width()*i/N; x1_=ob.left()+ob.width()*(i+1)/N; dy_=amp*math.sin(2*math.pi*(x0_-ob.left())/lam-om*t)
                        cv.drawImageRect(s.tex,skia.Rect(fw*i/N,0,fw*(i+1)/N,fh),skia.Rect(x0_-0.6,ob.top()+dy_-amp,x1_+0.6,ob.bottom()+dy_+amp),SAMP,pp)
                elif s.kw.get("tex_fit")=="stretch":      # opt-in (GGT): flag stretched to the territory bbox -> every band visible
                    cv.drawImageRect(s.tex,skia.Rect(0,0,fw,fh),tb.makeOutset(2,2),SAMP,pp)
                else:
                    cv.save(); cv.translate(tb.centerX(),tb.centerY()); cv.scale(kk,kk); cv.translate(-fw/2,-fh/2); cv.drawImage(s.tex,0,0,SAMP,pp); cv.restore()
            else:
                cv.drawRect(tb,R.P(a=al,shader=R.vgrad(tb.top(),tb.bottom(),R.shade(s.col,1.12),R.shade(s.col,0.88))))
            if s.kw.get("hatch"):    # GGT slab texture: 45deg fine white hatch
                hp=s.kw.get("hatch_pitch",22); hp_=R.P((255,255,255),0.25*al,stroke=3)
                x=tb.left()-tb.height()
                while x<tb.right():
                    cv.drawLine(x,tb.bottom(),x+tb.height(),tb.top(),hp_); x+=hp
            fl=s.anim("fill",t,0.0)
            if fl>0:
                rr=math.hypot(tb.width(),tb.height())*fl; fc=s.kw.get("fill_col",(60,150,240))
                fp=s.kw.get("fill_from",None); fxp,fyp=(tb.centerX(),tb.centerY()) if fp is None else (tb.left()+fp[0]*tb.width(),tb.top()+fp[1]*tb.height())
                cv.drawCircle(fxp,fyp,rr,R.P(fc,0.92*al))
            # fabric / light shading
            g=skia.GradientShader.MakeLinear([(tb.left(),tb.top()),(tb.right(),tb.bottom())],[R.C((255,255,255),0.22),R.C((255,255,255),0.0),R.C((0,0,0),0.0),R.C((0,0,0),0.22)],[0,0.4,0.6,1])
            cv.drawRect(tb,R.P(a=al,shader=g))
            if s.kw.get("cloth"):     # measured on the original France fill: fold shading std/mean ~0.15, fold wavelength ~0.5 band height, ~0.33 Hz, diagonal folds
                cl=s.kw["cloth"]; lam=cl.get("lam",0.5)*tb.height(); sh_=cl.get("shade",0.15); ph=(cl.get("freq",0.33)*t)%1.0
                dx_,dy_=lam*0.8,lam*0.6; ox,oy=tb.left()+ph*dx_,tb.top()+ph*dy_
                g3=skia.GradientShader.MakeLinear([(ox,oy),(ox+dx_,oy+dy_)],[R.C((0,0,0),1.6*sh_),R.C((0,0,0),0.0),R.C((255,255,255),0.8*sh_),R.C((0,0,0),0.0),R.C((0,0,0),1.6*sh_)],[0,0.25,0.5,0.75,1],skia.TileMode.kRepeat)
                cv.drawRect(tb.makeOutset(4,4),R.P(a=al,shader=g3))
            elif s.kw.get("wave",True):
                ph=t*1.6; g2=skia.GradientShader.MakeLinear([(tb.left(),0),(tb.right(),0)],[R.C((0,0,0),0.0),R.C((0,0,0),0.12),R.C((255,255,255),0.10),R.C((0,0,0),0.0)],[0,0.3+0.08*math.sin(ph),0.62+0.08*math.sin(ph),1],skia.TileMode.kMirror)
                cv.drawRect(tb,R.P(a=al,shader=g2))
            cv.restore()
            ew=s.kw.get("edge_w"); cv.drawPath(top,R.P(s.edge,s.kw.get("edge_a",0.95)*al,stroke=ew if ew is not None else max(2.5,min(5,span*0.012))))   # opt-in edge width/alpha
        if s.label:
            txt,size=(s.label if isinstance(s.label,tuple) else (s.label,48))[:2]
            lkw={k[6:]:v for k,v in s.kw.items() if k in("label_tf","label_track")}      # opt-in label font/tracking (GGT replica)
            ldx,ldy=s.kw.get("label_dxy",(0,0))            # opt-in screen-px label offset (+ thin leader line to the piece)
            lx,ly=cx+dx+ldx,sb.top()-lift-18-size*0.2+ldy; la=al*clamp((t-s.t0-0.15)/0.2)
            if s.kw.get("label_leader") and la>0.01:
                tx,ty=s.kw["label_leader"] if isinstance(s.kw["label_leader"],tuple) else (0.5,0.45)
                ex,ey=sb.left()+tx*sb.width()+dx,sb.top()+ty*sb.height()-lift+dy
                cv.drawLine(lx,ly+size*0.12,ex,ey,R.P((255,255,255),0.9*la,stroke=2.2)); cv.drawCircle(ex,ey,3.2,R.P((255,255,255),la))
            if s.kw.get("label_late") and LATE is not None:      # opt-in: label drawn after all map actors (never covered by a later cut-out)
                _m=cv.getTotalMatrix(); _lab=M.label
                def _late(c,_m=_m,_a=(txt,lx,ly,size,la,clamp(spring(t-s.t0-0.1),0,1.2)),_k=lkw,_lab=_lab):
                    c.save(); c.setMatrix(_m); _lab(c,*_a,**_k); c.restore()
                LATE.append(_late)
            else: M.label(cv,txt,lx,ly,size,la,clamp(spring(t-s.t0-0.1),0,1.2),**lkw)
    def sfx(s): return [(s.t0,"popb",-27)] if s.popin and not s.kw.get("quiet") else []
class Prop(Actor):
    """prop icon from props.PROPS at pos (geo / screen / keyframed path). size px. bounce-in, bob, optional trail."""
    z=8
    def __init__(s,t0,t1,name,pos,size=60,sound="popb",flip=False,**kw):
        super().__init__(t0,t1,**kw); s.name=name; s.pos=pos; s.size=size; s.sound=sound; s.flip=flip
    def draw(s,cv,view,t):
        al=s.life(t)*s.kout(t)
        if al<=0: return
        pos=s.pos
        if isinstance(pos,list): pos=[(T(a,s.tl),*b) for a,*b in pos]
        x,y=_pos(pos,view,t); k=s.k(t)
        cv.save(); cv.translate(x,y); cv.scale(k*(-1 if s.flip else 1),k)
        kw={kk:(v.f(t,s.tl) if isinstance(v,Dyn) else v) for kk,v in s.kw.items() if kk not in("z","layer","dt")}
        R.PROPS[s.name](cv,0,0,s.size,t-s.t0+s.kw.get("dt",0),al,**kw); cv.restore()
    def sfx(s): return [(s.t0,s.sound,-29)] if s.sound else []
class Label(Actor):
    """map label (bold caps, shadow) at a geo/screen point; serif=True for parchment beats"""
    z=12
    def __init__(s,t0,t1,txt,pos,size=48,serif=False,col=0xFFFFFFFF,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.size=size; s.serif=serif; s.col=col
    def draw(s,cv,view,t):
        al=s.life(t,0.15)*s.kout(t)
        if al<=0: return
        x,y=_pos(s.pos,view,t); ox,oy=s.kw.get("off",(0,0)); x+=ox; y+=oy      # opt-in screen-px offset
        if s.kw.get("leader") and al>0.01:
            lx,ly=_pos(s.kw["leader"],view,t); cv.drawLine(x,y+s.size*0.12,lx,ly,R.P((255,255,255),0.9*al,stroke=2.2))
        k=clamp(spring(t-s.t0),0,1.2)
        from fc_constants import lean_map_labels
        if lean_map_labels() and not s.serif and not s.kw.get("tf"):
            import ggt_sprites as GS
            import fc_lean_label as LL
            f=skia.Font(M.TF_LAB if hasattr(M,"TF_LAB") else skia.Typeface(None), s.size); f.setSubpixel(True)
            tw=f.measureText(s.txt); GS._lstr(cv, s.txt, x-tw/2, y, f, R.C(s.col) if isinstance(s.col,int) else s.col, al=al*k, shadow=True, outline_w=LL.stroke_width(s.size))
        elif s.kw.get("tf"): M.label(cv,s.txt,x,y,s.size,al,k,col=s.col,tf=s.kw["tf"],track=s.kw.get("track",0.06))
        elif s.serif: M.label(cv,s.txt,x,y,s.size,al,k,col=R.C((60,36,16)),tf=TF_SERIF,shadow=False,track=0.08)
        else: M.label(cv,s.txt,x,y,s.size,al,k,col=s.col)
class Tag(Actor):
    """rounded pill tag with leader line to a point (callout)"""
    z=13
    def __init__(s,t0,t1,txt,pos,off=(0,-110),size=42,accent=(255,211,77),**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.off=off; s.size=size; s.acc=accent
    def draw(s,cv,view,t):
        al=s.life(t)*s.kout(t)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=s.k(t)
        tx,ty=x+s.off[0]*min(1,k),y+s.off[1]*min(1,k)
        cv.drawLine(x,y,tx,ty,R.P((255,255,255),0.9*al,stroke=4)); cv.drawCircle(x,y,9,R.P((255,255,255),al)); cv.drawCircle(x,y,9,R.P(R.INK,al,stroke=3))
        fx.pill(cv,tx,ty,s.txt,min(k,1.1)*al,size=s.size,accent=s.acc)
class Stamp(Actor):
    """bold rubber stamp that slams in (screen position), with flash/shake hints"""
    z=30; layer="screen"
    def __init__(s,t0,t1,txt,pos=("scr",0.5,0.3),size=84,col=(214,40,52),rot=-8,box=True,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.size=size; s.col=col; s.rot=rot; s.box=box
    def draw(s,cv,view,t):
        if t<s.t0: return
        al=s.kout(t,0.18)
        if al<=0: return
        x,y=_pos(s.pos,view,t); R.stamp(cv,x,y,s.txt,clamp((t-s.t0)/0.22),al,s.col,s.size,s.rot,box=s.box)
    def sfx(s): return [(s.t0+0.08,"stamp",-25)]
class Counter(Actor):
    """single-value pop (never counts through odd numbers): big glowing number + optional small unit line"""
    z=31; layer="screen"
    def __init__(s,t0,t1,txt,pos=("scr",0.5,0.3),size=150,sub=None,glow=(255,211,77),**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.size=size; s.sub=sub; s.glow=glow
    def draw(s,cv,view,t):
        al=s.life(t,0.08)*s.kout(t)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=18,z=0.38),0,1.3)
        fx.stamp_ring(cv,x,y-s.size*0.3,s.size*1.6,seg(t,s.t0,s.t0+0.5),col=s.glow)
        fx.num_label(cv,s.txt,x,y,s.size,k,glow=s.glow,a=al)
        if s.sub: M.label(cv,s.sub,x,y+s.size*0.55,s.size*0.3,al*seg(t,s.t0+0.15,s.t0+0.35),1)
    def sfx(s): return [(s.t0,"popb",-25),(s.t0+0.05,"spk",-30)]
class Arrow(Actor):
    """curved arrow between two positions, draws on over 'dur'"""
    z=10
    def __init__(s,t0,t1,p0,p1,dur=0.5,col=(255,211,77),w=12,bend=0.25,dash=False,**kw):
        super().__init__(t0,t1,**kw); s.p0=p0; s.p1=p1; s.dur=dur; s.col=col; s.w=w; s.bend=bend; s.dash=dash
    def draw(s,cv,view,t):
        al=s.kout(t)
        if t<s.t0 or al<=0: return
        R.arrow(cv,_pos(s.p0,view,t),_pos(s.p1,view,t),eo((t-s.t0)/s.dur),al,s.col,s.w,s.bend,dash=s.dash)
    def sfx(s): return [(s.t0,"whoosh",-32)]
class Pulse(Actor):
    """expanding rings (alert / attention)"""
    z=4
    def __init__(s,t0,t1,pos,col=(255,70,60),maxr=200,speed=1.2,**kw):
        super().__init__(t0,t1,**kw); s.pos=pos; s.col=col; s.maxr=maxr; s.speed=speed
    def draw(s,cv,view,t):
        al=s.life(t)*s.kout(t)
        if al<=0: return
        x,y=_pos(s.pos,view,t)
        for j in range(3):
            u=((t-s.t0)*s.speed*0.5+j/3)%1
            cv.drawCircle(x,y,20+s.maxr*u,R.P(s.col,0.9*al*(1-u),stroke=8*(1-u)+2))
class Border(Actor):
    """glowing outline draw-on of a territory"""
    z=3
    def __init__(s,t0,t1,shape,dur=0.7,col=(255,214,90),**kw):
        super().__init__(t0,t1,**kw); s.path=merc_path(rings_of(shape)); s.L=M.path_len(s.path); s.dur=dur; s.col=col
    def draw(s,cv,view,t):
        al=s.life(t)*s.kout(t)
        if al>0: M.glow_border(cv,view,s.path,seg(t,s.t0,s.t0+s.dur),col=s.col,alpha=al,plen=s.L)
class Inset(Actor):
    """framed picture inset (e.g. an illustration still) that pops in tilted, with slow Ken-Burns inside.
    crop=(x0,y0,x1,y1) fractions of the source; box=(cx,cy,w) screen fractions; aspect h/w of the frame."""
    z=40; layer="screen"
    def __init__(s,t0,t1,img,crop=(0,0,1,1),box=(0.5,0.33,0.80),aspect=0.75,rot=-2.5,pan=((0,0,1.0),(0,0,1.08)),tag=None,**kw):
        super().__init__(t0,t1,**kw)
        from PIL import Image
        im=Image.open(img).convert("RGB"); w,h=im.size; s.img=skia.Image.fromarray(np.dstack([np.asarray(im),np.full((h,w),255,np.uint8)]),colorType=skia.kRGBA_8888_ColorType).withDefaultMipmaps()
        s.crop=crop; s.box=box; s.aspect=aspect; s.rot=rot; s.pan=pan; s.tag=tag; s.iw,s.ih=w,h
    def draw(s,cv,view,t):
        al=s.life(t,0.1)*s.kout(t,0.25)
        if al<=0: return
        k=clamp(spring(t-s.t0,k=14,z=0.5),0,1.2); u=clamp((t-s.t0)/max(0.1,s.t1-s.t0))
        cx,cy,bw=s.box[0]*W,s.box[1]*H,s.box[2]*W; bh=bw*s.aspect
        cv.save(); cv.translate(cx,cy+(1-min(k,1))*80); cv.rotate(s.rot*(1-0.3*u)); cv.scale(0.6+0.4*k,0.6+0.4*k)
        fr=skia.Rect(-bw/2,-bh/2,bw/2,bh/2)
        cv.drawRRect(skia.RRect.MakeRectXY(fr.makeOffset(10,18),26,26),R.P((0,0,0),0.45*al,blur=22))
        cv.drawRRect(skia.RRect.MakeRectXY(fr.makeOutset(12,12),30,30),R.P((250,250,248),al))
        cv.save(); cv.clipRRect(skia.RRect.MakeRectXY(fr,20,20),doAntiAlias=True)
        (px0,py0,z0),(px1,py1,z1)=s.pan; px=px0+(px1-px0)*eio(u); py=py0+(py1-py0)*eio(u); zz=z0+(z1-z0)*u
        x0,y0,x1,y1=s.crop; cw=(x1-x0)*s.iw; ch=(y1-y0)*s.ih
        sc=max(bw/cw,bh/ch)*zz; sx=(x0*s.iw+cw/2)+px*cw; sy=(y0*s.ih+ch/2)+py*ch
        pp=skia.Paint(); pp.setAlphaf(al)
        cv.save(); cv.scale(sc,sc); cv.translate(-sx,-sy); cv.drawImage(s.img,0,0,skia.SamplingOptions(skia.CubicResampler.Mitchell()),pp); cv.restore()
        cv.restore()
        if s.tag: fx.pill(cv,-bw/2+40+len(s.tag)*12,-bh/2-6,s.tag,min(1,k)*al,size=38)
        cv.restore()
    def sfx(s): return [(s.t0-0.05,"whoosh",-31),(s.t0+0.05,"popb",-28)]
class Custom(Actor):
    """escape hatch: fn(cv, view, t, actor)"""
    def __init__(s,t0,t1,fn,sounds=(),**kw): super().__init__(t0,t1,**kw); s.fn=fn; s.sounds=sounds
    def draw(s,cv,view,t):
        if s.t0<=t<=s.t1+0.3: s.fn(cv,view,t,s)
    def sfx(s): return [(T(a,s.tl),n,d) for a,n,d in s.sounds]

# ================================================================ v2 additions (benchmark 2: "This Happens Every Second on Earth")
def _sprite(name,size,kw):
    """render a prop once into a cached sprite image (for swarms)"""
    key=(name,size,tuple(sorted((k,str(v)) for k,v in kw.items())))
    if key in _SPR: return _SPR[key]
    n=int(size*4); sf=skia.Surface(n,n); c=sf.getCanvas(); c.clear(0)
    R.PROPS[name](c,n/2,n*0.62,size,0.0,1.0,**kw); _SPR[key]=sf.makeImageSnapshot().withDefaultMipmaps(); return _SPR[key]
_SPR={}
class Swarm(Actor):
    """dozens-hundreds of copies of one prop rain onto / pop across an area to embody a number.
    area: shape spec (country / admin-1 / rings) | ('box',lon0,lat0,lon1,lat1) | ('scrbox',x0,y0,x1,y1)
    mode 'rain' (drop from above + bounce) | 'pop' (spring scale).  dur = time to spawn all.  copies are cached sprites."""
    z=11
    def __init__(s,t0,t1,name,n,area,size=26,mode="rain",dur=1.2,seed=3,jitter=0.25,sound="tick",prop_kw=None,**kw):
        kw.pop("minarea",None) if False else None; super().__init__(t0,t1,**kw); s.name=name; s.n=n; s.size=size; s.mode=mode; s.dur=dur; s.sound=sound; s.pk=prop_kw or {}
        rg=np.random.default_rng(seed); pts=[]
        if isinstance(area,tuple) and area and area[0]=="pts":       # explicit real positions (lon,lat)
            pts=[(float(a),float(b)) for a,b in np.asarray(area[1])[:n,:2]]; s.scr_area=False
        elif isinstance(area,tuple) and area and area[0] in("box","scrbox"):
            _,a0,b0,a1,b1=area
            for i in range(n): pts.append((a0+(a1-a0)*rg.random(),b0+(b1-b0)*rg.random()))
            s.scr_area=area[0]=="scrbox"
        else:
            rings=[np.asarray(r) for r in rings_of(area) if len(r)>3 and ring_area(r)>kw.get("minarea",0.05)]
            path=skia.Path()
            for r in rings:
                path.moveTo(*map(float,r[0]))
                for q in r[1:]: path.lineTo(*map(float,q))
                path.close()
            b=path.computeTightBounds(); tries=0
            while len(pts)<n and tries<n*400:
                x=b.left()+b.width()*rg.random(); y=b.top()+b.height()*rg.random(); tries+=1
                if path.contains(x,y): pts.append((x,y))
            s.scr_area=False
        s.pts=pts; order=np.argsort([-p[1] for p in pts]) if not s.scr_area else np.arange(len(pts))   # north -> south
        s.delay=np.empty(len(pts)); s.delay[order]=np.linspace(0,1,len(pts))*dur+rg.random(len(pts))*jitter*dur/ max(1,len(pts))**0.3
        s.sc=0.8+0.4*rg.random(len(pts))
    def draw(s,cv,view,t):
        al=s.life(t,0.05)*s.kout(t,0.25)
        if al<=0: return
        img=_sprite(s.name,s.size,s.pk); n=img.width(); pp=skia.Paint(); pp.setAlphaf(al)
        items=[]
        for (x,y),d,sc in zip(s.pts,s.delay,s.sc):
            tt=t-s.t0-d
            if tt<0: continue
            X,Y=(x*W,y*H) if s.scr_area else scr(view,x,y)
            if s.mode=="rain":
                u=clamp(tt/0.28); dy=-320*(1-u)**2; k=1.0+0.18*math.sin(math.pi*clamp((tt-0.28)/0.18))*(tt>0.28)
            else: dy=0; k=clamp(spring(tt),0,1.25)
            items.append((Y,X,Y+dy,k*sc))
        for _,X,Y,k in sorted(items):
            if k<=0: continue
            cv.save(); cv.translate(X,Y); cv.scale(k,k); cv.drawImage(img,-n/2,-n*0.62,SAMP,pp); cv.restore()
    def sfx(s):
        if not s.sound: return []
        ts=sorted(s.delay)[::max(1,len(s.delay)//8)]
        return [(s.t0+d+(0.28 if s.mode=="rain" else 0),s.sound,-31) for d in ts]
class BigNum(Actor):
    """big extruded number planted on the map plane (layer 'map' -> it tilts in perspective with the map), red/gold glow"""
    z=20
    def __init__(s,t0,t1,txt,pos,size=150,col=(255,255,255),glow=(255,60,60),depth=14,sub=None,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.size=size; s.col=col; s.glow=glow; s.depth=depth; s.sub=sub
    def draw(s,cv,view,t):
        al=s.life(t,0.06)*s.kout(t)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=16,z=0.42),0,1.3)
        f=skia.Font(M.TF_NUM,s.size); w=f.measureText(s.txt)
        cv.save(); cv.translate(x,y); cv.scale(k,k)
        cv.drawCircle(0,-s.size*0.35,w*0.62,R.P(s.glow,0.45*al,blur=s.size*0.5))
        for i in range(s.depth,0,-1): cv.drawString(s.txt,-w/2,i*0.9,f,R.P(R.shade(s.glow,0.45+0.25*(1-i/s.depth)),al))
        cv.drawString(s.txt,-w/2,0,f,R.P((0,0,0),0.35*al,stroke=s.size*0.06))
        cv.drawString(s.txt,-w/2,0,f,R.P(a=al,shader=R.vgrad(-s.size*0.8,0,(255,255,255),R.shade(s.col,0.9))))
        if s.sub: M.label(cv,s.sub,0,s.size*0.42,s.size*0.28,al*seg(t,s.t0+0.15,s.t0+0.35),1)
        cv.restore()
    def sfx(s): return [(s.t0,"popb",-26),(s.t0+0.04,"thud",-30)]
_GLOBE=None
def _globe_tex():
    global _GLOBE
    if _GLOBE is None:
        from PIL import Image
        _GLOBE=np.asarray(Image.open(f"{M.M3}/world4.jpg").convert("RGB").resize((2048,2048),Image.LANCZOS))
    return _GLOBE
class Globe(Actor):
    """shaded spinning globe (orthographic, world mosaic) with an orbit arc, a moving dot and a multiplier tag ('x5').
    pos screen pos of the centre; r radius px; spin deg/s; orbits=[dict(rx,ry,rot,speed,tag,col)]; pin=(lon,lat)"""
    z=45; layer="screen"
    def __init__(s,t0,t1,pos=("scr",0.5,0.38),r=250,lon0=0.0,lat0=20.0,spin=25.0,orbits=(),pin=None,**kw):
        super().__init__(t0,t1,**kw); s.pos=pos; s.r=r; s.lon0=lon0; s.lat0=lat0; s.spin=spin; s.orbits=orbits; s.pin=pin
        n=2*r; yy,xx=np.mgrid[0:n,0:n]; s.X=(xx+0.5-r)/r; s.Y=(r-yy-0.5)/r; s.D=s.X**2+s.Y**2; s.msk=s.D<=1; s.Z=np.sqrt(np.clip(1-s.D,0,1))
    def render(s,lonc):
        tex=_globe_tex(); n=2*s.r; la=math.radians(s.lat0)
        y2=s.Y*math.cos(la)+s.Z*math.sin(la); z2=-s.Y*math.sin(la)+s.Z*math.cos(la)
        lat=np.degrees(np.arcsin(np.clip(y2,-1,1))); lon=(np.degrees(np.arctan2(s.X,z2))+lonc+180)%360-180
        my=np.log(np.tan(np.pi/4+np.radians(np.clip(lat,-84.9,84.9))/2))
        u=((lon+180)/360*tex.shape[1]).astype(int).clip(0,tex.shape[1]-1); v=((np.pi-my)/(2*np.pi)*tex.shape[0]).astype(int).clip(0,tex.shape[0]-1)
        c=tex[v,u].astype(np.float32)
        L=np.clip(0.25+0.85*(-0.45*s.X+0.55*s.Y+0.70*s.Z),0.12,1.15)[...,None]
        rim=(np.clip((s.D-0.75)/0.25,0,1)**2)[...,None]
        c=c*L*(1-0.35*rim)+np.array([120,180,255])*0.55*rim
        a=np.where(s.msk,255,0).astype(np.uint8)
        img=np.dstack([c.clip(0,255).astype(np.uint8),a]); return skia.Image.fromarray(img,colorType=skia.kRGBA_8888_ColorType)
    def draw(s,cv,view,t):
        al=s.life(t,0.15)*s.kout(t)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=12,z=0.5),0,1.15); tt=t-s.t0; lonc=s.lon0+s.spin*tt
        cv.save(); cv.translate(x,y); cv.scale(k,k)
        cv.drawCircle(0,0,s.r*1.12,R.P((90,160,255),0.35*al,blur=s.r*0.18))
        def orbit_pts(o,a0,a1,nn=60):
            out=[]
            for a in np.linspace(a0,a1,nn):
                px,py=o["rx"]*math.cos(a),o["ry"]*math.sin(a); rr=math.radians(o.get("rot",-12))
                out.append((px*math.cos(rr)-py*math.sin(rr),px*math.sin(rr)+py*math.cos(rr)))
            return out
        for o in s.orbits:   # back half (behind the globe)
            cv.drawPath(R.poly(orbit_pts(o,math.pi,2*math.pi),False),R.P(o.get("col",(255,230,90)),0.45*al,stroke=5))
        pp=skia.Paint(); pp.setAlphaf(al); cv.drawImage(s.render(lonc),-s.r,-s.r,SAMP,pp)
        if s.pin:
            lo,la_=s.pin; la=math.radians(s.lat0); dl=math.radians((lo-lonc+180)%360-180); ph=math.radians(la_)
            X=math.cos(ph)*math.sin(dl); Yw=math.sin(ph); Zw=math.cos(ph)*math.cos(dl)
            Y=Yw*math.cos(la)-Zw*math.sin(la); Z=Yw*math.sin(la)+Zw*math.cos(la)
            if Z>0.05: R.mappin(cv,X*s.r,-Y*s.r,s.r*0.16,0,al,col=(232,50,60))
        for o in s.orbits:   # front half + moving dot + tag
            cv.drawPath(R.poly(orbit_pts(o,0,math.pi),False),R.P(o.get("col",(255,230,90)),0.9*al,stroke=6))
            ang=(tt*o.get("speed",2.2))%(2*math.pi); q=orbit_pts(o,ang,ang,1)[0]
            tr=orbit_pts(o,ang-0.9,ang,20); cv.drawPath(R.poly(tr,False),R.P((255,255,255),0.7*al,stroke=9,blur=2))
            cv.drawCircle(*q,14,R.P((255,255,255),al)); cv.drawCircle(*q,14,R.P(R.INK,al,stroke=3))
            if o.get("tag"):
                kk=clamp(spring(tt-o.get("tag_t",0.4)),0,1.2)
                if kk>0: M.label(cv,o["tag"],o["rx"]*0.95,-o["ry"]*1.25-30,70,al,kk,tf=M.TF_NUM,glowcol=skia.Color(*o.get("col",(255,230,90))))
        cv.restore()
    def sfx(s): return [(s.t0,"whooshL",-29)]+[(s.t0+o.get("tag_t",0.4),"spk",-29) for o in s.orbits if o.get("tag")]
def _quad_matrix(src_w,src_h,quad):
    m=skia.Matrix(); ok=m.setPolyToPoly([skia.Point(0,0),skia.Point(src_w,0),skia.Point(src_w,src_h),skia.Point(0,src_h)],[skia.Point(*q) for q in quad]); return m
def _project(pts,pitch,yaw,zoom=1.0,cx=None,cy=None,f=1700.0):
    """map-card corners -> screen: yaw = in-plane rotation (deg), pitch = tilt back (deg, top recedes)"""
    cx=W/2 if cx is None else cx; cy=H*0.55 if cy is None else cy
    p=math.radians(pitch); yw=math.radians(yaw); out=[]
    for X,Y in pts:
        X-=cx; Y-=cy; X,Y=(X*math.cos(yw)-Y*math.sin(yw))*zoom,(X*math.sin(yw)+Y*math.cos(yw))*zoom
        y3=Y*math.cos(p); z3=-Y*math.sin(p); d=f/(f+z3); out.append((cx+X*d,cy+y3*d))
    return out
BACKDROP=None
def _backdrop():
    global BACKDROP
    if BACKDROP is None:
        sf=skia.Surface(W,H); c=sf.getCanvas()
        c.drawRect(skia.Rect(0,0,W,H),R.P(shader=R.vgrad(0,H,(28,64,132),(12,30,74))))
        for i in range(0,W+1,90): c.drawLine(i,0,i,H,R.P((255,255,255),0.05,stroke=2))
        for j in range(0,H+1,90): c.drawLine(0,j,W,j,R.P((255,255,255),0.05,stroke=2))
        BACKDROP=sf.makeImageSnapshot()
    return BACKDROP
def tilt_compose(surf,pitch,yaw,zoom):
    """draw the flat map card in 3D perspective on the GeoGlobeTales blue backdrop, with card thickness + shadow"""
    if abs(pitch)<0.3 and abs(yaw)<0.1 and abs(zoom-1)<0.002: return surf
    img=surf.makeImageSnapshot(); out=skia.Surface(W,H); c=out.getCanvas(); c.drawImage(_backdrop(),0,0)
    quad=_project([(0,0),(W,0),(W,H),(0,H)],pitch,yaw,zoom)
    qp=R.poly(quad); sh=skia.Path(qp); sh.offset(18,34); c.drawPath(sh,R.P((0,0,0),0.45,blur=26))
    th=skia.Path(qp); th.offset(0,14); c.drawPath(th,R.P((214,220,228)))
    c.save(); c.concat(_quad_matrix(W,H,quad)); c.drawImage(img,0,0,skia.SamplingOptions(skia.CubicResampler.Mitchell())); c.restore()
    c.drawPath(qp,R.P((255,255,255),0.85,stroke=3))
    return out
def page_transition(cur,old,u,kind):
    """composite: old scene leaves by a page flip (turns about the left edge) or a fold (halves fold toward the viewer), cur underneath"""
    img_old=old; c=cur.getCanvas(); f=1500.0; e=eio(u)
    if kind=="flip":
        a=math.radians(92*e)
        def P3(X,Y): x=X*math.cos(a); z=-X*math.sin(a); d=f/(f+z); return (x*d, H/2+(Y-H/2)*d)
        quad=[P3(0,0),P3(W,0),P3(W,H),P3(0,H)]
        sh=R.poly([quad[0],(quad[1][0]+60*e,quad[1][1]),(quad[2][0]+60*e,quad[2][1]),quad[3]]); c.drawPath(sh,R.P((0,0,0),0.45*(1-e*0.6),blur=30))
        c.save(); c.concat(_quad_matrix(W,H,quad)); c.drawImage(img_old,0,0,SAMP)
        c.drawRect(skia.Rect(0,0,W,H),R.P(shader=skia.GradientShader.MakeLinear([(0,0),(W,0)],[R.C((255,255,255),0.0),R.C((0,0,0),0.55*e)]))); c.restore()
    else:   # fold: top half folds down & bottom half folds up about the middle, toward the viewer, then gone
        a=math.radians(90*e); m=H/2
        for top in (True,False):
            def P3(X,Y):
                dy=(Y-m); y=dy*math.cos(a); z=-abs(dy)*math.sin(a); d=f/(f+z); return (W/2+(X-W/2)*d, m+y*d)
            ys=(0,m) if top else (m,H)
            quad=[P3(0,ys[0]),P3(W,ys[0]),P3(W,ys[1]),P3(0,ys[1])]
            c.save(); src=skia.Rect(0,ys[0],W,ys[1])
            mm=skia.Matrix(); mm.setPolyToPoly([skia.Point(0,ys[0]),skia.Point(W,ys[0]),skia.Point(W,ys[1]),skia.Point(0,ys[1])],[skia.Point(*q) for q in quad])
            c.concat(mm); c.clipRect(src); c.drawImage(img_old,0,0,SAMP); c.drawRect(src,R.P((0,0,0),0.5*e)); c.restore()
    return cur

# ================================================================ v3: GeoGlobeTales technique set (research1021/ggt/EFFECTS.md)
def cap_chunks(caps,maxw=5):
    """EFFECTS #21: every caption chunk is 2-5 words, one line -> split longer display chunks evenly"""
    out={}
    for k,ch in caps.items():
        o=[]
        for c in ch:
            w=c.split(); n=len(w)
            if n<=maxw: o.append(c); continue
            kk=math.ceil(n/maxw); sz=[n//kk+(1 if i<n%kk else 0) for i in range(kk)]; i=0
            for z in sz: o.append(" ".join(w[i:i+z])); i+=z
        out[k]=o
    return out
CAP_SIZE=62; CAP_YC=0.70
def ggt_caption(cv,txt,alpha=1.0,k=1.0):
    """EFFECTS #21: small plain white sans, no box, no outline, faint soft shadow, centred at 70% H, hard switch (no pop)"""
    if not txt or alpha<=0.01: return
    size=CAP_SIZE; f=skia.Font(M.TF_CAP,size); f.setSubpixel(True); w=f.measureText(txt)
    while w>W*0.78 and size>40: size-=2; f=skia.Font(M.TF_CAP,size); f.setSubpixel(True); w=f.measureText(txt)
    blob=skia.TextBlob.MakeFromString(txt,f); y=H*CAP_YC+size*0.36      # baseline so the x-height centre sits at 70% H
    a=min(1.0,alpha*1.6)
    cv.drawTextBlob(blob,W/2-w/2+1,y+3,R.P((0,0,0),0.42*a,blur=4))
    cv.drawTextBlob(blob,W/2-w/2,y+2,R.P((0,0,0),0.22*a,blur=14))
    cv.drawTextBlob(blob,W/2-w/2,y,R.P((255,255,255),a))
M.caption=ggt_caption
def _geo_pts(view,pts): return [_pos(p,view,0) for p in pts]
def _polyline(xy):
    p=skia.Path(); p.moveTo(*xy[0])
    for q in xy[1:]: p.lineTo(*q)
    return p
def _glow_draw(cv,path,col,al,width=0,fill=False,scale=1.0):
    """EFFECTS #5: 3 additive blurred copies (sigma 4/12/28) + crisp core"""
    for sg,a in ((28,0.35),(12,0.6),(4,0.9)):
        p=R.P(col,a*al,stroke=(width+sg*0.6) if not fill else 0,blur=sg*scale); p.setBlendMode(skia.BlendMode.kPlus); cv.drawPath(path,p)
class Glow(Actor):
    """neon glow area or line. shape=admin spec (area) or line=[pts] (lon/lat or ('scr',x,y)).
    col glow colour, rim colour of the crisp edge, fill alpha of the area core, draw=seconds for a line to draw on, vignette darkens the frame edges"""
    z=7; layer="map"
    def __init__(s,t0,t1,shape=None,line=None,col=(60,255,120),rim=(255,240,120),fill=0.35,width=10,draw=0.6,vignette=0.0,minarea=0.004,**kw):
        super().__init__(t0,t1,**kw); s.col=col; s.rim=rim; s.fill=fill; s.width=width; s.drawd=draw; s.vig=vignette; s.line=line
        s.path=merc_path(rings_of(shape),minarea=minarea) if shape is not None else None
    def draw(s,cv,view,t):
        al=s.life(t,fi=0.3)*s.kout(t,0.3)
        if al<=0: return
        pul=0.9+0.1*math.sin(2*math.pi*(t-s.t0))
        if s.vig>0:
            g=skia.GradientShader.MakeRadial((W/2,H*0.45),H*0.75,[R.C((0,0,0),0),R.C((0,0,0),0),R.C((0,0,0),s.vig*al)],[0,0.45,1]); cv.drawRect(skia.Rect(0,0,W,H),R.P(a=1,shader=g))
        if s.path is not None:
            p=skia.Path(s.path); p.transform(view_matrix(view))
            cv.drawPath(p,R.P(s.col,s.fill*al))
            _glow_draw(cv,p,s.col,0.75*al*pul,width=8)            # neon rim: additive glow on the outline only (fill stays a tint)
            cv.drawPath(p,R.P(s.col,al,stroke=7)); cv.drawPath(p,R.P(s.rim,0.95*al,stroke=3))
        else:
            xy=_geo_pts(view,s.line); full=_polyline(xy); pm=skia.PathMeasure(full,False); L=pm.getLength()
            k=clamp((t-s.t0)/s.drawd) if s.drawd else 1.0; seg_=skia.Path(); pm.getSegment(0,L*eo(k),seg_,True)
            _glow_draw(cv,seg_,s.col,al*pul,width=s.width)
            cv.drawPath(seg_,R.P(s.col,al,stroke=s.width)); cv.drawPath(seg_,R.P(s.rim,0.9*al,stroke=max(2,s.width*0.35)))
    def sfx(s): return [(s.t0,"spk",-30)]
class Route(Actor):
    """EFFECTS #11: thick bright yellow line drawing itself along pts (lon/lat), round caps, soft glow, head marker.
    head='dot' | prop name (sprite) | None; dash=True -> marching dashes; dur = draw-on seconds (or list of (t,progress) keys)"""
    z=12; layer="map"
    def __init__(s,t0,t1,pts,dur=1.5,col=(255,214,0),width=18,head="dot",head_size=34,dash=False,glow=True,prop_kw=None,**kw):
        super().__init__(t0,t1,**kw); s.pts=pts; s.dur=dur; s.col=col; s.width=width; s.head=head; s.hs=head_size; s.dash=dash; s.glow=glow; s.pkw=prop_kw or {}
    def prog(s,t):
        if isinstance(s.dur,list):
            ks=[(T(a,s.tl),b) for a,b in s.dur]
            if t<=ks[0][0]: return ks[0][1]
            for (a,va),(b,vb) in zip(ks,ks[1:]):
                if t<b: return va+(vb-va)*eio((t-a)/(b-a))
            return ks[-1][1]
        return eio((t-s.t0)/s.dur)
    def draw(s,cv,view,t):
        al=s.life(t,fi=0.1)*s.kout(t,0.25)
        if al<=0: return
        xy=_geo_pts(view,s.pts); full=_polyline(xy); pm=skia.PathMeasure(full,False); L=pm.getLength(); k=s.prog(t)
        sg=skia.Path(); pm.getSegment(0,L*k,sg,True)
        cv.drawPath(sg,R.P((0,0,0),0.35*al,stroke=s.width+6,blur=6))
        if s.glow: _glow_draw(cv,sg,s.col,0.45*al,width=s.width*0.5)
        p=R.P(s.col,al,stroke=s.width)
        if s.dash: p.setPathEffect(skia.DashPathEffect.Make([s.width*1.6,s.width*1.1],-(t*60)%(s.width*2.7)))
        cv.drawPath(sg,p)
        cv.drawPath(sg,R.P((255,255,255),0.35*al,stroke=max(2,s.width*0.25)))
        if s.head and k>0.001:
            pos,tan=pm.getPosTan(max(0.01,L*k)); x,y=pos.x(),pos.y()
            if s.head=="dot":
                cv.drawCircle(x,y+4,s.hs*0.62,R.P((0,0,0),0.4*al,blur=6)); cv.drawCircle(x,y,s.hs*0.62,R.P((255,255,255),al)); cv.drawCircle(x,y,s.hs*0.42,R.P(s.col,al))
            else:
                sp=_sprite(s.head,s.hs,s.pkw); pp=skia.Paint(); pp.setAlphaf(al)
                cv.drawImage(sp,x-sp.width()/2,y-sp.height()/2,SAMP,pp)
    def sfx(s): return [(s.t0,"whoosh",-31)]
def _arrowhead(cv,x,y,ang,sz,paint):
    p=skia.Path(); p.moveTo(x+math.cos(ang)*sz,y+math.sin(ang)*sz)
    p.lineTo(x+math.cos(ang+2.5)*sz*0.8,y+math.sin(ang+2.5)*sz*0.8); p.lineTo(x+math.cos(ang-2.5)*sz*0.8,y+math.sin(ang-2.5)*sz*0.8); p.close(); cv.drawPath(p,paint)
class Measure(Actor):
    """EFFECTS #10: white double-headed arrow p0<->p1 growing from the midpoint (0.4 s), label parallel to it:
    txt big (e.g. '690 ft') + sub smaller (e.g. '(210 m)') -> always both units. side=+1/-1 which side the label sits."""
    z=20; layer="map"
    def __init__(s,t0,t1,p0,p1,txt,sub=None,col=(255,255,255),size=58,side=-1,grow=0.4,**kw):
        super().__init__(t0,t1,**kw); s.p0=p0; s.p1=p1; s.txt=txt; s.sub=sub; s.col=col; s.size=size; s.side=side; s.grow=grow
    def draw(s,cv,view,t):
        al=s.life(t,fi=0.05)*s.kout(t)
        if al<=0: return
        (x0,y0),(x1,y1)=_pos(s.p0,view,t),_pos(s.p1,view,t); mx,my=(x0+x1)/2,(y0+y1)/2; k=eo((t-s.t0)/s.grow)
        ax,ay=mx+(x0-mx)*k,my+(y0-my)*k; bx,by=mx+(x1-mx)*k,my+(y1-my)*k; ang=math.atan2(by-ay,bx-ax); hs=34
        sh=R.P((0,0,0),0.45*al,stroke=14,blur=5); cv.drawLine(ax,ay+3,bx,by+3,sh)
        lp=R.P(s.col,al,stroke=9); ih=hs*0.7
        cv.drawLine(ax+math.cos(ang)*ih,ay+math.sin(ang)*ih,bx-math.cos(ang)*ih,by-math.sin(ang)*ih,lp)
        for (hx,hy,a_) in ((bx,by,ang),(ax,ay,ang+math.pi)):
            _arrowhead(cv,hx,hy+3,a_,hs,R.P((0,0,0),0.4*al,blur=4)); _arrowhead(cv,hx,hy,a_,hs,R.P(s.col,al))
        la=clamp((k-0.7)/0.3)
        if la>0:
            ra=ang
            if ra>math.pi/2: ra-=math.pi
            if ra<-math.pi/2: ra+=math.pi
            nx,ny=-math.sin(ra),math.cos(ra); off=s.side*(0.03*W+s.size*0.45)
            cv.save(); cv.translate(mx+nx*off,my+ny*off); cv.rotate(math.degrees(ra))
            if s.sub and s.side<0: cv.translate(0,-s.size*0.85)     # keep the sub line on the far side, clear of the arrow
            M.label(cv,s.txt,0,s.size*0.36,s.size,al*la,0.85+0.15*la)
            if s.sub: M.label(cv,s.sub,0,s.size*0.36+s.size*0.85,s.size*0.6,al*la,0.85+0.15*la)
            cv.restore()
    def sfx(s): return [(s.t0,"whoosh",-33),(s.t0+s.grow*0.8,"popb",-30)]
class CurveLabel(Actor):
    """EFFECTS #9: white bold place name laid along a curve (pts lon/lat or ('scr',x,y)), per-glyph tangent rotation,
    letters scale in left->right; glow=(r,g,b) for a coloured glow (e.g. cyan strait)"""
    z=24; layer="map"
    def __init__(s,t0,t1,txt,pts,size=60,col=(255,255,255),glow=None,track=0.10,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pts=pts; s.size=size; s.col=col; s.glow=glow; s.track=track
    def draw(s,cv,view,t):
        al=s.life(t,fi=0.15)*s.kout(t)
        if al<=0: return
        xy=_geo_pts(view,s.pts); path=_polyline(xy)
        if len(xy)>=3:      # smooth through the points
            path=skia.Path(); path.moveTo(*xy[0])
            for i in range(1,len(xy)-1): path.quadTo(xy[i][0],xy[i][1],(xy[i][0]+xy[i+1][0])/2,(xy[i][1]+xy[i+1][1])/2)
            path.lineTo(*xy[-1])
        pm=skia.PathMeasure(path,False); L=pm.getLength()
        f=skia.Font(M.TF_LAB,s.size); f.setSubpixel(True); gw=[f.measureText(c) for c in s.txt]; sp=s.size*s.track
        tw=sum(gw)+sp*(len(s.txt)-1); d=(L-tw)/2; n=len(s.txt)
        for i,(c,g) in enumerate(zip(s.txt,gw)):
            kk=clamp(spring(t-s.t0-0.035*i),0,1.2)
            if kk<=0.01: d+=g+sp; continue
            dd=d+g/2                       # beyond the ends: continue straight along the end tangent (text longer than the curve)
            if dd<0: p0_,t0_=pm.getPosTan(0); pos=skia.Point(p0_.x()+t0_.x()*dd,p0_.y()+t0_.y()*dd); tan=t0_
            elif dd>L: p1_,t1_=pm.getPosTan(L); pos=skia.Point(p1_.x()+t1_.x()*(dd-L),p1_.y()+t1_.y()*(dd-L)); tan=t1_
            else: pos,tan=pm.getPosTan(dd)
            a=math.degrees(math.atan2(tan.y(),tan.x()))
            if a>90 or a<-90: a+=180
            cv.save(); cv.translate(pos.x(),pos.y()); cv.rotate(a); cv.scale(kk,kk)
            bl=skia.TextBlob.MakeFromString(c,f)
            cv.drawTextBlob(bl,-g/2+s.size*0.04,s.size*0.36+s.size*0.07,R.P((0,0,0),0.55*al,blur=s.size*0.1))
            if s.glow: gp=R.P(s.glow,0.9*al,blur=s.size*0.2); gp.setBlendMode(skia.BlendMode.kPlus); cv.drawTextBlob(bl,-g/2,s.size*0.36,gp)
            cv.drawTextBlob(bl,-g/2,s.size*0.36,R.P((10,14,24),0.5*al,stroke=s.size*0.06))
            cv.drawTextBlob(bl,-g/2,s.size*0.36,R.P(s.col,al))
            cv.restore(); d+=g+sp
    def sfx(s): return [(s.t0,"tick",-31)]
class KeyWord(Actor):
    """EFFECTS #9 punch label: emotional keyword, white on a red pill with a red outer glow (pill=False: glowing red text only).
    Screen layer, pops with overshoot, gentle glow pulse."""
    z=34; layer="screen"
    def __init__(s,t0,t1,txt,pos=("scr",0.5,0.30),size=72,col=(225,30,50),pill=True,rot=-3,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.size=size; s.col=col; s.pill=pill; s.rot=rot
    def draw(s,cv,view,t):
        al=s.life(t,fi=0.06)*s.kout(t,0.15)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0),0,1.25); pul=0.85+0.15*math.sin(2*math.pi*(t-s.t0))
        f=skia.Font(M.TF_LAB,s.size); f.setSubpixel(True); tw=f.measureText(s.txt); bl=skia.TextBlob.MakeFromString(s.txt,f)
        cv.save(); cv.translate(x,y); cv.rotate(s.rot); cv.scale(k,k)
        if s.pill:
            r=skia.RRect.MakeRectXY(skia.Rect(-tw/2-s.size*0.45,-s.size*0.72,tw/2+s.size*0.45,s.size*0.62),s.size*0.3,s.size*0.3)
            g=R.P(s.col,0.85*al*pul,blur=s.size*0.45); g.setBlendMode(skia.BlendMode.kPlus); cv.drawRRect(r,g)
            cv.drawRRect(r.makeOffset(0,6) if hasattr(r,"makeOffset") else r,R.P((0,0,0),0.35*al,blur=8))
            cv.drawRRect(r,R.P(s.col,al)); cv.drawRRect(r,R.P((255,255,255),0.9*al,stroke=4))
            cv.drawTextBlob(bl,-tw/2,s.size*0.30,R.P((255,255,255),al))
        else:
            for sg,a in ((s.size*0.5,0.5),(s.size*0.2,0.8)):
                g=R.P(s.col,a*al*pul,blur=sg); g.setBlendMode(skia.BlendMode.kPlus); cv.drawTextBlob(bl,-tw/2,s.size*0.36,g)
            cv.drawTextBlob(bl,-tw/2,s.size*0.36,R.P(R.shade(s.col,0.4),0.8*al,stroke=s.size*0.06))
            cv.drawTextBlob(bl,-tw/2,s.size*0.36,R.P((255,235,235),al))
        cv.restore()
    def sfx(s): return [(s.t0,"popb",-26),(s.t0+0.03,"thud",-31)]

# ================================================================ episode
# ================================================================ v4 additions (completeness pass: real data + history mode)
class DotField(Actor):
    """real point data (e.g. every shelter in an official dataset) as glowing dots, geo-anchored.
    pts (N,2) lon/lat; reveal: seconds over which dots switch on, ordered by 'order' ('ns' north->south | 'radial' from origin | None random);
    r dot radius px (scaled softly with zoom via r_ref); glow additive halo; flash=(t, gain) extra brightness pulses"""
    z=7
    def __init__(s,t0,t1,pts,col=(120,255,150),r=3.2,reveal=1.2,order="ns",origin=None,glow=0.8,core=(255,255,255),r_ref=None,flash=None,seed=2,**kw):
        super().__init__(t0,t1,**kw); P_=np.asarray(pts,float); x,y=M.merc(P_[:,0],P_[:,1]); s.x=np.asarray(x,float); s.y=np.asarray(y,float)
        s.col=col; s.r=r; s.reveal=reveal; s.glow=glow; s.core=core; s.r_ref=r_ref; s.flash=flash or []
        rg=np.random.default_rng(seed)
        if order=="ns": o=-P_[:,1]
        elif order=="radial":
            ox,oy=origin; o=np.hypot(P_[:,0]-ox,P_[:,1]-oy)
        else: o=rg.random(len(P_))
        rk=np.argsort(np.argsort(o)); s.d=rk/max(1,len(rk)-1)*reveal+rg.random(len(rk))*0.06
    def draw_dots(s,cv,view,t,al=1.0):
        if al<=0: return
        cx,cy,sc=view[:3]; X=W/2+(s.x-cx)*sc; Y=CY-(s.y-cy)*sc
        on=(t-s.t0)>=s.d; m=on&(X>-20)&(X<W+20)&(Y>-20)&(Y<H+20)
        if not m.any(): return
        r=s.r*((sc/s.r_ref)**0.35 if s.r_ref else 1.0)
        g=1.0
        for (ft,gain) in s.flash:
            ft=T(ft,s.tl); g+=gain*math.exp(-((t-ft)/0.25)**2) if t>=ft-0.5 else 0
        pts=[skia.Point(float(a),float(b)) for a,b in zip(X[m],Y[m])]
        def pp(col,a,w,blur=0,add=False):
            p=R.P(col,min(1,a),stroke=w,blur=blur); p.setStrokeCap(skia.Paint.kRound_Cap)
            if add: p.setBlendMode(skia.BlendMode.kPlus)
            return p
        if s.glow>0: cv.drawPoints(skia.Canvas.kPoints_PointMode,pts,pp(s.col,0.35*s.glow*al*g,r*4.5,blur=r*2.2,add=True))
        cv.drawPoints(skia.Canvas.kPoints_PointMode,pts,pp(s.col,al,r*2.0))
        if s.core: cv.drawPoints(skia.Canvas.kPoints_PointMode,pts,pp(s.core,0.85*al*min(1,g),r*0.9))
    def draw(s,cv,view,t):
        if s.kw.get("embedded"): return
        s.draw_dots(cv,view,t,s.life(t,0.15)*s.kout(t,0.3))
TF_HIST=skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/sand-box/google/Playfair Display/PlayfairDisplay-VariableFont_wght.ttf") or TF_SERIF
class HistTitle(Actor):
    """GGT history-mode title: small serif kicker + huge cream serif word, dark soft shadow, slides up + un-blurs"""
    z=45; layer="screen"
    def __init__(s,t0,t1,big,kicker=None,pos=(0.5,0.215),size=150,col=(246,232,200),**kw):
        super().__init__(t0,t1,**kw); s.big=big; s.kick=kicker; s.pos=pos; s.size=size; s.col=col
    def draw(s,cv,view,t):
        al=s.life(t,0.25)*s.kout(t,0.25)
        if al<=0: return
        u=clamp((t-s.t0)/0.45); e=1-(1-u)**3; x,y=s.pos[0]*W,s.pos[1]*H+(1-e)*60
        f=skia.Font(TF_HIST,s.size); f.setEmbolden(False); f.setSubpixel(True)
        tw=f.measureText(s.big)
        while tw>W*0.86: s.size-=4; f=skia.Font(TF_HIST,s.size); tw=f.measureText(s.big)
        b=skia.TextBlob.MakeFromString(s.big,f)
        cv.drawTextBlob(b,x-tw/2+4,y+8,R.P((30,15,0),0.65*al,blur=10)); cv.drawTextBlob(b,x-tw/2,y,R.P((60,30,8),0.9*al,stroke=6))
        cv.drawTextBlob(b,x-tw/2,y,R.P(s.col,al,blur=(1-e)*8))
        if s.kick:
            M.label(cv,s.kick,x,y-s.size*0.95,s.size*0.32,al*clamp((t-s.t0-0.15)/0.3),1.0,col=R.C(s.col),tf=TF_HIST,track=0.25)
            for sg in(-1,1):
                kw_=skia.Font(TF_HIST,s.size*0.32).measureText(s.kick)*1.25/2+40
                ly=y-s.size*0.95-s.size*0.32*0.36; cv.drawLine(x+sg*kw_,ly,x+sg*(kw_+90*e),ly,R.P(s.col,0.8*al,stroke=3))
    def sfx(s): return [(s.t0,"sweep",-32)]
class PaperFX(Actor):
    """history-mode finish over the map + map actors: paper grain (multiply), burnt sepia vignette, faint film flicker"""
    z=19
    def draw(s,cv,view,t):
        al=s.life(t,0.2)*s.kout(t,0.25)
        if al<=0: return
        pp=skia.Paint(BlendMode=skia.BlendMode.kMultiply); pp.setAlphaf(0.16*al); cv.drawImageRect(BASE.paper(),skia.Rect(0,0,W,H),SAMP,pp)
        v=skia.Paint(Shader=skia.GradientShader.MakeRadial((W/2,H*0.47),H*0.62,[R.C((60,30,5),0.0),R.C((60,30,5),0.0),R.C((45,22,4),0.75*al)],[0,0.55,1])); cv.drawRect(skia.Rect(0,0,W,H),v)
        fl=0.04*(0.5+0.5*math.sin(t*37.0)*math.sin(t*13.0)); cv.drawColor(R.C((255,240,200),fl*al))
class Episode(Scene):
    """slug, ep dir, layers (mapr3 spec), cam (Cam), actors, caps (display chunks), music, badge (time), extra_sfx, flashes [(t,amount)], shakes [(t,amount)]"""
    def __init__(s,slug,ep,layers,cam,actors,caps=None,music=None,badge=None,extra_sfx=(),gaps=None,default_gap=0.25,head=0.0,tail=0.4,flashes=(),shakes=(),blurs=(),tilt=(),transitions=(),vign=0.42,dims=(),auto_flash=True,build_dir="build_gt"):
        """vign: vignette strength; dims [(t0,t1,amount)] dim-hold (frame brightness 1-amount, 0.2 s ramps); auto_flash: Stamp flash+shake"""
        super().__init__(); s.slug=slug; s.ep=ep; s.build_dir=build_dir; M.set_layers(layers); s.vign=vign
        s.tl=Timeline(ep,gaps=gaps or {},default_gap=default_gap,head=head,tail=tail); s.TOT=s.tl.total
        s.camk=cam; cam.bind(s.tl); s.actors=actors
        for a in actors: a.bind(s.tl)
        s.caps=s.tl.caps(cap_chunks(caps or {})); s.music=music; s.badge_t=T(badge,s.tl) if badge is not None else None
        s.extra=[(T(a,s.tl),n,d) for a,n,d in extra_sfx]; s.flashes=[(T(a,s.tl),v) for a,v in flashes]; s.shakes=[(T(a,s.tl),v) for a,v in shakes]
        s.blurs=[(T(a,s.tl),T(b,s.tl),n) for a,b,n in blurs]
        s.auto_flash=[a.t0 for a in actors if isinstance(a,Stamp)] if auto_flash else []
        s.dims=[(T(a,s.tl),T(b,s.tl),v) for a,b,v in dims]
        s.tiltk=sorted([(T(a,s.tl),p,y,(z[0] if z else 1.0)) for a,p,y,*z in tilt],key=lambda k:k[0]) or [(0,0,0,1.0)]   # stable: equal times keep list order
        s.trans=[(T(a,s.tl),k,d) for a,k,d in transitions]; s._old={}
    def cam(s,t): return ("2d",s.camk.view(t))
    def _img(s,c,t):
        surf=skia.Surface(W,H); cv=surf.getCanvas(); cv.clear(skia.Color(12,30,60)); view=c[1]
        sty=s.camk.style(t)
        if len(sty)==1: BASE.draw(cv,view,sty[0][0],t)
        else:
            BASE.draw(cv,view,sty[0][0],t); cv.saveLayerAlpha(None,int(255*sty[1][1])); BASE.draw(cv,view,sty[1][0],t); cv.restore()
        import fc_keepout as _KO   # t721u: text keep-out is the shared default (graphics knocked out under every text element)
        _KO.draw_map_actors(s,cv,view,t,[a for a in s.actors if a.layer=="map"],lambda a,c,v,tt:a.draw(c,v,tt),W,H)
        s._view=view
        p,y,z=s.tilt_at(t)
        return tilt_compose(surf,p,y,z)
    def tilt_at(s,t):
        """tilt keys [(t,pitch,yaw[,zoom])], eased; held between equal keys"""
        K=s.tiltk
        if t<=K[0][0]: return K[0][1:]
        for a,b in zip(K,K[1:]):
            if t<b[0]:
                u=eio((t-a[0])/max(1e-6,b[0]-a[0])); return tuple(a[i]+(b[i]-a[i])*u for i in (1,2,3))
        return K[-1][1:]
    def base(s,t):
        surf=super().base(t)
        for t0,kind,d in s.trans:
            if t0<=t<t0+d:
                if t0 not in s._old:
                    v=s._view; s._old[t0]=super().base(t0-1.0/FPS).makeImageSnapshot(); s._view=v
                    surf=super().base(t)
                return page_transition(surf,s._old[t0],(t-t0)/d,kind)
        return surf
    def screen(s,cv,t):
        for a in sorted([a for a in s.actors if a.layer=="screen"],key=lambda a:a.z): a.draw(cv,s._view,t)
    def postfx(s,t):
        fl=0.0
        for t0 in s.auto_flash: fl+=0.28*clamp(1-(t-t0-0.12)/0.15) if t>t0+0.12 else 0
        for t0,v in s.flashes: fl+=v*clamp(1-(t-t0)/0.18) if t>t0 else 0
        dm=0.0
        for a,b,v in s.dims: dm=max(dm,v*clamp((t-a)/0.2)*clamp((b-t)/0.2))
        return dict(vign=s.vign,flash=min(fl,0.6),bright=1.0-dm)
    def shake(s,t):
        amp=0
        for t0 in s.auto_flash:
            if t0+0.12<t<t0+0.4: amp=max(amp,9*(1-(t-t0-0.12)/0.28))
        for t0,v in s.shakes:
            if t0<t<t0+0.3: amp=max(amp,v*(1-(t-t0)/0.3))
        return (amp*math.sin(t*90),amp*0.7*math.cos(t*77)) if amp>0 else (0,0)
    def blur(s,t):
        for a,b,n in s.blurs:
            if a<=t<=b: return n
        return 1
    def sfx(s):
        ev=[]
        for a in s.actors: ev+=list(a.sfx())
        ev+=s.extra
        ev+=[(t0,"sweep",-29) for t0,k,d in s.trans]
        if s.badge_t: ev+=[(s.badge_t,"popb",-27),(s.badge_t+0.05,"spk",-31)]
        ev+=_auto_entry_sfx(s,ev)
        ev=sorted([e for e in ev if 0<=e[0]<s.TOT-0.05])
        out=[]; last={}
        for t0,n,d in ev:          # thin out: same sound within 0.16 s, any sound within 0.07 s
            if t0-last.get(n,-9)<0.16 or (out and t0-out[-1][0]<0.07): continue
            out.append([round(t0,3),n,d]); last[n]=t0
        return out
_SFX_SKIP=("Sea","Clarity","Cloud","Fleet","Ship","Traffic","Rain","Haze","Grade")
def _auto_entry_sfx(ep,ev,win=0.25):
    """(t721u shared default, reference bar: every element lands with a sound) every text / number / icon / pill / graphic entry that
    has no SFX within win s gets one: popb for text, numbers, icons and pills, a soft whoosh for glows / fills / routes.
    Opt out per actor with kw quiet=True or class attr sfx_auto=False."""
    import fc_keepout as KO
    have=sorted(e[0] for e in ev); add=[]
    def near(t): return any(abs(t-h)<win for h in have+[x[0] for x in add])
    for a in ep.actors:
        nm=type(a).__name__
        if KO.kind(a)=="base" or any(k in nm for k in _SFX_SKIP) or getattr(a,"sfx_auto",True) is False or (getattr(a,"kw",{}) or {}).get("quiet"): continue
        if not hasattr(a,"t0") or a.t0<0.15: continue
        ents=[(a.t0,"popb" if KO.kind(a)=="text" or "Icon" in nm or "Prop" in nm else "whoosh")]
        lb=getattr(a,"label",None)
        if isinstance(lb,dict) and lb.get("text"): ents.append((a.t0+float(lb.get("delay",0.0)),"popb"))
        for t0,n in ents:
            if not near(t0): add.append((t0,n,-29 if n=="popb" else -33))
    return add
def run(ep): ep.main(sys.argv)
