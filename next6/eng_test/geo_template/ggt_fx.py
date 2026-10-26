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
        if not s.front: p=skia.Path(); p.addRect(skia.Rect.MakeXYWH(-4*W,-4*H,9*W,9*H)); return p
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
        r=np.random.default_rng(seed); n=768; base=np.zeros((257,257))
        for k in range(1,7):
            m=2**k; z=r.random((m+1,m+1)); xs=np.linspace(0,m,257); i=xs.astype(int).clip(0,m-1); f=xs-i; f=f*f*(3-2*f)
            base+=(z[np.ix_(i,i)]*(1-f)[:,None]*(1-f)[None]+z[np.ix_(i+1,i)]*f[:,None]*(1-f)[None]+z[np.ix_(i,i+1)]*(1-f)[:,None]*f[None]+z[np.ix_(i+1,i+1)]*f[:,None]*f[None])/k**0.9
        base=(base-base.min())/(base.max()-base.min())
        yy,xx=np.mgrid[-1:1:n*1j,-1:1:n*1j]; rr=np.hypot(xx,yy); th=np.arctan2(yy,xx)+3.2*rr          # spiral (cyclone) warp
        u=((np.cos(th)*rr*0.5+0.5)*256).clip(0,256).astype(int); v=((np.sin(th)*rr*0.5+0.5)*256).clip(0,256).astype(int)
        g=base[v,u]; arms=0.5+0.5*np.cos(2*(np.arctan2(yy,xx)+3.2*rr*2.2)); g=0.65*g+0.35*arms*np.exp(-rr*1.2)
        g=(g-g.min())/(g.max()-g.min()); fall=np.clip((1.0-rr)/0.35,0,1)
        al=np.clip((g-0.38)/0.22,0,1)**0.8*fall
        sh=(55+190*np.clip((g-0.3)/0.6,0,1)**1.3)
        rgba=np.zeros((n,n,4),np.uint8); rgba[...,0]=(sh*0.9).astype(np.uint8); rgba[...,1]=(sh*0.93).astype(np.uint8); rgba[...,2]=sh.clip(0,255).astype(np.uint8); rgba[...,3]=(al*240).astype(np.uint8)
        s.img=skia.Image.fromarray(rgba,colorType=skia.kRGBA_8888_ColorType); s.rx=r.random(160); s.ry=r.random(160); s.rl=0.6+r.random(160)
    def draw(s,cv,view,t):
        al=_env(t,s.t0,s.t1+s.fo,s.fi,s.fo)
        if al<=0.01: return
        top=-0.15*H+_ee((t-s.t0)/0.9)*0.15*H
        sh=skia.GradientShader.MakeLinear([(0,0),(0,s.cover*H)],[skia.Color4f(0.05,0.07,0.12,0.55*al),skia.Color4f(0.05,0.07,0.12,0)])
        cv.drawRect(skia.Rect.MakeWH(W,s.cover*H),PR.P(shader=sh,a=1.0))
        cv.save(); cv.clipRect(skia.Rect.MakeWH(W,s.cover*H*1.35))
        for k,(sc,sp) in enumerate(((1.55,-7.0),)):
            cv.save(); cv.translate(W*0.52,top+0.10*H); cv.rotate(sp*(t-s.t0)+k*40); sz=sc*W*(0.92+0.08*_ee((t-s.t0)/1.2))
            p=skia.Paint(AntiAlias=True); p.setAlphaf(al*0.95)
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
    def __init__(s,t0,t1,shape,dim=0.32,trace=True,ring=True,col=(120,220,255),closed=False,pad=1.6,fi=0.35,fo=0.45,core=2.6,glow=9,draw_on=0.6,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.shape=shape; s.dim=dim; s.trace=trace; s.ring=ring; s.col=col; s.closed=closed; s.pad=pad; s.fi=fi; s.fo=fo; s.core=core; s.glow=glow; s.don=draw_on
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
            u=_ee((t-s.t0)/s.don)
            for pl in shp:
                p=_path(view,pl,close=s.closed)
                if u<1:
                    m=skia.PathMeasure(p,False); L=m.getLength(); q=skia.Path(); m.getSegment(0,L*u,q,True); p=q
                cv.drawPath(p,PR.P(s.col,0.75*al,stroke=s.glow,blur=s.glow*0.66)); cv.drawPath(p,PR.P((255,255,255),0.95*al,stroke=s.core))
        if s.ring:
            ph=((t-s.t0)%1.1)/1.1; rr=r*(1.05+0.45*ph)
            cv.drawCircle(cx,cy,rr,PR.P((255,255,255),0.8*al*(1-ph),stroke=3.0))
            cv.drawCircle(cx,cy,r*1.05,PR.P((255,255,255),0.5*al,stroke=2.0))

class ShipFX(gt.Actor):
    """procedural top-down container ship (satellite-view style) moving along a REAL path (lon/lat polyline) at true scale:
    contact shadow, hull + container bays + white bridge block, white wake trailing along the path. length_m/beam_m in metres.
    Movement: eased start/stop between t0+fi and t1 (smooth, no sticker)."""
    z=11; qc_kind="region"; vehicle=True
    COLS=[(178,64,48),(40,92,158),(214,214,206),(46,128,90),(196,150,52),(120,60,110),(150,70,40),(60,120,170)]
    def __init__(s,t0,t1,path,length_m=300,beam_m=46,wake=True,seed=2,fi=0.35,fo=0.4,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.path=np.array(path,float); s.Lm=length_m; s.Bm=beam_m; s.wake=wake; s.fi=fi; s.fo=fo
        r=np.random.default_rng(seed); s.bays=r.integers(0,len(s.COLS),(18,6))
        d=np.diff(s.path,axis=0); lat=math.radians(s.path[:,1].mean()); seg=np.hypot(d[:,0]*111320*math.cos(lat),d[:,1]*110574); s.cum=np.r_[0,np.cumsum(seg)]
    def _at(s,m):
        m=float(np.clip(m,0,s.cum[-1])); i=min(len(s.cum)-2,int(np.searchsorted(s.cum,m,side="right")-1)); u=(m-s.cum[i])/max(1e-9,s.cum[i+1]-s.cum[i])
        return s.path[i]+(s.path[i+1]-s.path[i])*u
    def draw(s,cv,view,t):
        al=_env(t,s.t0,s.t1+s.fo,s.fi,s.fo)
        if al<=0.01: return
        u=0.5-0.5*math.cos(math.pi*clamp((t-s.t0)/max(1e-6,s.t1-s.t0))); m=u*s.cum[-1]
        p=gt.scr(view,*s._at(m)); q=gt.scr(view,*s._at(m+30)); hx,hy=q[0]-p[0],q[1]-p[1]; ppm=math.hypot(hx,hy)/30.0
        if ppm<=0: return
        ang=math.degrees(math.atan2(hy,hx)); L=s.Lm*ppm; B=s.Bm*ppm
        if s.wake:   # wake: soft white trail along the real path behind the stern, widening + fading
            n=26; wl=min(m,5.0*s.Lm)
            for k in range(n,0,-1):
                f=k/n; mm=m-s.Lm*0.5-wl*f
                if mm<0: continue
                x,y=gt.scr(view,*s._at(mm)); rad=B*(0.45+1.4*f)
                cv.drawCircle(x,y,rad,PR.P((255,255,255),0.16*al*(1-f)**1.2,blur=max(2,rad*0.5)))
            sx,sy=gt.scr(view,*s._at(max(0,m-s.Lm*0.5)))
            for sg in (-1,1):   # kelvin-wake arms
                pth=skia.Path(); pth.moveTo(*gt.scr(view,*s._at(m+s.Lm*0.45)))
                bx,by=gt.scr(view,*s._at(max(0,m-1.8*s.Lm))); nx,ny=-hy/ (math.hypot(hx,hy)+1e-6),hx/(math.hypot(hx,hy)+1e-6)
                pth.lineTo(bx+nx*sg*B*2.2,by+ny*sg*B*2.2); cv.drawPath(pth,PR.P((255,255,255),0.22*al,stroke=max(1.2,B*0.12),blur=2))
        cv.save(); cv.translate(*p); cv.rotate(ang)
        hull=skia.Path(); hull.moveTo(L/2,0); hull.cubicTo(L*0.40,-B*0.52,L*0.30,-B/2,L*0.22,-B/2); hull.lineTo(-L/2+B*0.15,-B/2)
        hull.quadTo(-L/2,-B/2,-L/2,-B*0.3); hull.lineTo(-L/2,B*0.3); hull.quadTo(-L/2,B/2,-L/2+B*0.15,B/2); hull.lineTo(L*0.22,B/2); hull.cubicTo(L*0.30,B/2,L*0.40,B*0.52,L/2,0); hull.close()
        cv.save(); cv.translate(B*0.18,B*0.28); cv.drawPath(hull,PR.P((0,0,0),0.45*al,blur=max(2,B*0.25))); cv.restore()   # contact shadow (sun from NW)
        cv.drawPath(hull,PR.P((52,58,66),al)); cv.drawPath(hull,PR.P((20,22,26),0.8*al,stroke=max(1,B*0.05)))
        bay=(L*0.60)/18; x0=-L*0.30; rw=(B*0.82)/6
        for i in range(18):
            for j in range(6):
                c=s.COLS[s.bays[i,j]]; rx=x0+i*bay-L*0.0; ry=-B*0.41+j*rw
                cv.drawRect(skia.Rect.MakeXYWH(rx+bay*0.06,ry+rw*0.06,bay*0.88,rw*0.88),PR.P(c,al))
        g=skia.GradientShader.MakeLinear([(0,-B/2),(0,B/2)],[skia.Color4f(1,1,1,0.22*al),skia.Color4f(0,0,0,0.18*al)])
        cv.drawRect(skia.Rect.MakeXYWH(x0,-B*0.41,L*0.60,B*0.82),PR.P(shader=g,a=1.0))
        bw=L*0.06; cv.drawRect(skia.Rect.MakeXYWH(-L*0.43+bw*0.25,-B*0.48+B*0.12,bw,B*0.96),PR.P((0,0,0),0.35*al,blur=max(1,B*0.08)))
        cv.drawRect(skia.Rect.MakeXYWH(-L*0.43,-B*0.48,bw,B*0.96),PR.P((240,240,236),al))   # bridge
        cv.drawRect(skia.Rect.MakeXYWH(-L*0.47,-B*0.12,bw*0.5,B*0.24),PR.P((200,70,50),al))  # funnel
        cv.restore()

# Realistic multi-layered weather/typhoon helpers (2026-10-26 upgrade)
from weather_fx import TyphoonSpiralFX, StormDeckFX
StormFX = StormDeckFX
