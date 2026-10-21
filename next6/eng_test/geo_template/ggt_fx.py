"""ggt_fx.py — on-map GRAPHICS/effects that replace phenomenon icons (playbook L).
WaterSurge  tinted spreading fill on real water geometry + flow streaks + bright front (flood / surge / tide)
StormFX     screen storm overlay: dark cloud swirl from the top + diagonal rain + optional flashes (storm / wind)
HeroFocus   hero treatment: subtle feathered surround darkening (only while on), thin glow trace of the real feature
            outline (draw-on), pulsing ring at the feature centre. Callout = GM.CountryLabel(Mixed Case, arrow=...).
All take lon/lat geometry (or a function of t returning it, for moving features) and set qc_kind for qc_kit."""
import math, numpy as np, skia, gt, props as PR
from gt import W, H
clamp=gt.clamp
def _ee(u): u=clamp(u); return u*u*(3-2*u)
def _env(t,t0,t1,fi,fo): return clamp((t-t0)/fi)*clamp((t1-t)/fo) if t0<=t<=t1 else 0.0
def _path(view,pts,close=True):
    p=skia.Path()
    for i,(lo,la) in enumerate(pts):
        x,y=gt.scr(view,lo,la); p.moveTo(x,y) if i==0 else p.lineTo(x,y)
    if close: p.close()
    return p
def _keys(keys,t):
    if t<=keys[0][0]: return keys[0][1]
    for (a,va),(b,vb) in zip(keys,keys[1:]):
        if t<=b: return va+(vb-va)*_ee((t-a)/max(1e-6,b-a))
    return keys[-1][1]

class WaterSurge(gt.Actor):
    """polys: water polygons [[(lon,lat)..]..] (real geometry: OSM water / imagery mask).
    clip(t)-> lon/lat polygon of the flooded part (moving front) — or use front=(p_from,p_to,keys) for a straight front
    advancing from p_from to p_to with keys [(t,frac)]. flow=(p_from,p_to) streak direction. col tint; a tint alpha."""
    z=8; qc_kind="region"
    def __init__(s,t0,t1,polys,clip=None,front=None,flow=None,col=(40,150,255),a=0.42,n_streaks=90,chevrons=0,seed=3,fi=0.4,fo=0.5,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.polys=polys; s.clip=clip; s.front=front; s.flow=flow or (front[:2] if front else None)
        s.col=col; s.a=a; s.chev=chevrons; s.fi=fi; s.fo=fo; r=np.random.default_rng(seed); s.sx=r.random(n_streaks); s.sy=r.random(n_streaks)*2-1; s.sl=0.5+r.random(n_streaks)
    def _clip(s,view,t):
        if s.clip: return _path(view,s.clip(t))
        (a0,b0),(a1,b1),keys=s.front; f=_keys(keys,t)
        x0,y0=gt.scr(view,a0,b0); x1,y1=gt.scr(view,a1,b1); dx,dy=x1-x0,y1-y0; L=math.hypot(dx,dy)+1e-6; nx,ny=-dy/L*4*H,dx/L*4*H
        fx,fy=x0+dx*f,y0+dy*f; bx,by=x0-dx/L*4*H,y0-dy/L*4*H
        p=skia.Path(); p.moveTo(bx+nx,by+ny); p.lineTo(fx+nx,fy+ny); p.lineTo(fx-nx,fy-ny); p.lineTo(bx-nx,by-ny); p.close(); return p
    def draw(s,cv,view,t):
        al=_env(t,s.t0,s.t1+s.fo,s.fi,s.fo)
        if al<=0.01: return
        wp=skia.Path()
        for pg in s.polys: wp.addPath(_path(view,pg))
        cp=s._clip(view,t)
        try: area=skia.Op(wp,cp,skia.PathOp.kIntersect_PathOp)
        except Exception: area=wp
        cv.save(); cv.clipPath(area,doAntiAlias=True)
        cv.drawPaint(PR.P(s.col,s.a*al))
        # flow streaks along the flow direction (screen), only inside the flooded part
        if s.flow:
            (a0,b0),(a1,b1)=s.flow; x0,y0=gt.scr(view,a0,b0); x1,y1=gt.scr(view,a1,b1); dx,dy=x1-x0,y1-y0; L=math.hypot(dx,dy)+1e-6; ux,uy=dx/L,dy/L
            span=max(L,0.9*H); cx,cy=(x0+x1)/2,(y0+y1)/2; st=PR.P((235,250,255),0.7*al,stroke=4.0)
            for i in range(len(s.sx)):
                u=((s.sx[i]+t*0.32*s.sl[i])%1.0-0.5)*span*1.6; v=s.sy[i]*0.8*H; px,py=cx+ux*u-uy*v,cy+uy*u+ux*v; ln=40+40*s.sl[i]
                cv.drawLine(px-ux*ln,py-uy*ln,px,py,st)
            # big translucent chevrons travelling toward the front (GGT flow band style)
            for k in range(s.chev):
                u=(((t*0.45)+k/s.chev)%1.0-0.5)*span*1.2; px,py=cx+ux*u,cy+uy*u; sz=0.045*W
                ch=skia.Path(); ch.moveTo(px-ux*sz-uy*sz*1.3,py-uy*sz+ux*sz*1.3); ch.lineTo(px,py); ch.lineTo(px-ux*sz+uy*sz*1.3,py-uy*sz-ux*sz*1.3)
                cv.drawPath(ch,PR.P((255,255,255),0.42*al,stroke=11))
        cv.restore()
        # bright foam front edge
        cv.save(); cv.clipPath(wp,doAntiAlias=True)
        cv.drawPath(cp,PR.P((255,255,255),0.65*al,stroke=7,blur=5)); cv.drawPath(cp,PR.P((210,240,255),0.9*al,stroke=2.4))
        cv.restore()

class StormFX(gt.Actor):
    """screen overlay: dark swirling cloud deck descending from the top (procedural noise, slow rotation), diagonal rain,
    optional lightning flashes at times `flashes`. Replaces cloud/lightning icons. cover = fraction of H the deck reaches."""
    z=40; layer="screen"; qc_kind="region"
    def __init__(s,t0,t1,cover=0.42,rain=0.6,flashes=(),seed=5,fi=0.5,fo=0.6,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.cover=cover; s.rain=rain; s.flashes=flashes; s.fi=fi; s.fo=fo
        r=np.random.default_rng(seed); n=512; g=np.zeros((n,n))
        for k in range(1,6):
            m=2**k; z=r.random((m+1,m+1)); xs=np.linspace(0,m,n); i=xs.astype(int).clip(0,m-1); f=xs-i
            a=z[np.ix_(i,i)]*(1-f)[:,None]*(1-f)[None]+z[np.ix_(i+1,i)]*f[:,None]*(1-f)[None]+z[np.ix_(i,i+1)]*(1-f)[:,None]*f[None]+z[np.ix_(i+1,i+1)]*f[:,None]*f[None]
            g+=a/k
        g=(g-g.min())/(g.max()-g.min()); al=np.clip((g-0.35)/0.45,0,1)
        rgba=np.zeros((n,n,4),np.uint8); sh=(70+90*g).astype(np.uint8); rgba[...,0]=sh*0.82; rgba[...,1]=sh*0.86; rgba[...,2]=sh; rgba[...,3]=(al*235).astype(np.uint8)
        s.img=skia.Image.fromarray(rgba,colorType=skia.kRGBA_8888_ColorType); s.rx=r.random(160); s.ry=r.random(160); s.rl=0.6+r.random(160)
    def draw(s,cv,view,t):
        al=_env(t,s.t0,s.t1+s.fo,s.fi,s.fo)
        if al<=0.01: return
        top=-0.15*H+_ee((t-s.t0)/0.9)*0.15*H
        sh=skia.GradientShader.MakeLinear([(0,0),(0,s.cover*H)],[skia.Color4f(0.05,0.07,0.12,0.55*al),skia.Color4f(0.05,0.07,0.12,0)])
        cv.drawRect(skia.Rect.MakeWH(W,s.cover*H),PR.P(shader=sh,a=1.0))
        cv.save(); cv.clipRect(skia.Rect.MakeWH(W,s.cover*H*1.15))
        for k,(sc,sp) in enumerate(((2.6,4.0),(1.9,-6.0))):
            cv.save(); cv.translate(W/2,top+0.05*H); cv.rotate(sp*(t-s.t0)+k*40); sz=sc*W
            p=skia.Paint(AntiAlias=True); p.setAlphaf(al*(0.85 if k==0 else 0.6))
            cv.drawImageRect(s.img,skia.Rect.MakeXYWH(-sz/2,-sz/2,sz,sz),skia.SamplingOptions(skia.FilterMode.kLinear),p); cv.restore()
        cv.restore()
        msk=skia.GradientShader.MakeLinear([(0,s.cover*H*0.6),(0,s.cover*H*1.25)],[skia.Color4f(0,0,0,0),skia.Color4f(0.05,0.07,0.12,0.0)])
        if s.rain>0:
            rp=PR.P((200,215,235),0.42*al*s.rain,stroke=2.2)
            for i in range(len(s.rx)):
                y=((s.ry[i]+(t-s.t0)*1.4*s.rl[i])%1.0)*H*0.95; x=(s.rx[i]*1.3-0.15)*W+y*0.18; ln=30*s.rl[i]
                cv.drawLine(x,y,x-ln*0.18,y-ln,rp)
        fl=max([0.0]+[math.exp(-((t-f)/0.06)**2)+0.5*math.exp(-((t-f-0.16)/0.05)**2) for f in s.flashes])
        if fl>0.02: cv.drawPaint(PR.P((235,240,255),0.35*fl*al))

class HeroFocus(gt.Actor):
    """hero object treatment while narrated. shape: list of lon/lat polylines (or fn(t)->list) of the REAL feature outline.
    dim: surround darkening (feathered radial hole on the hero bbox), only within [t0,t1]. Trace: draw-on (0.6 s) thin white
    line + soft cyan glow. ring: pulsing ring at the hero centre (period 1.1 s). closed: polylines are rings."""
    z=8.5; qc_kind="region"
    def __init__(s,t0,t1,shape,dim=0.32,trace=True,ring=True,col=(120,220,255),closed=False,pad=1.6,fi=0.35,fo=0.45,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.shape=shape; s.dim=dim; s.trace=trace; s.ring=ring; s.col=col; s.closed=closed; s.pad=pad; s.fi=fi; s.fo=fo
    def draw(s,cv,view,t):
        al=_env(t,s.t0,s.t1+s.fo,s.fi,s.fo)
        if al<=0.01: return
        shp=s.shape(t) if callable(s.shape) else s.shape
        pts=np.array([gt.scr(view,lo,la) for pl in shp for lo,la in pl]); x0,y0=pts.min(0); x1,y1=pts.max(0); cx,cy=(x0+x1)/2,(y0+y1)/2
        r=max(60.0,0.5*math.hypot(x1-x0,y1-y0))
        if s.dim>0:
            sh=skia.GradientShader.MakeRadial((cx,cy),r*s.pad*1.9,[skia.Color4f(0,0,0,0),skia.Color4f(0,0,0,0),skia.Color4f(0.02,0.03,0.05,s.dim*al)],[0.0,0.48,1.0])
            cv.drawPaint(PR.P(shader=sh,a=1.0))
        if s.trace:
            u=_ee((t-s.t0)/0.6)
            for pl in shp:
                p=_path(view,pl,close=s.closed)
                if u<1:
                    m=skia.PathMeasure(p,False); L=m.getLength(); q=skia.Path(); m.getSegment(0,L*u,q,True); p=q
                cv.drawPath(p,PR.P(s.col,0.75*al,stroke=9,blur=6)); cv.drawPath(p,PR.P((255,255,255),0.95*al,stroke=2.6))
        if s.ring:
            ph=((t-s.t0)%1.1)/1.1; rr=r*(1.05+0.45*ph)
            cv.drawCircle(cx,cy,rr,PR.P((255,255,255),0.8*al*(1-ph),stroke=3.0))
            cv.drawCircle(cx,cy,r*1.05,PR.P((255,255,255),0.5*al,stroke=2.0))
