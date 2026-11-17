"""ggt_kit2.py — GGT playbook actors (opt-in; research1021/GGT_PLAYBOOK.md R8 R10 R11 R12 R16 R17, ZOOM.md close-zoom recipe).
NeonTerr   : dims the rest of the map 25-45 % and draws the territory with a neon edge (core 4-6 px, glow 25-40 px), optional fill/pulse.
Badge      : white disc marker (110-160 px) with a coloured vector glyph, short pin tail, drop shadow, spring pop (stagger via t0).
NoSign     : red prohibited circle-slash (250-400 px) with white rim + glow, spring slam.
FlagBadge  : round flag badge (white rim, shadow) with pulsing concentric glow rings.
StreetLines: crisp OSM road lines (white 1.5-3.5 px) for the darkened close-zoom (roads only, ODbL).
GlowRoute  : thick glowing route drawn progressively, rounded caps, an avatar disc riding the head, label pill when done.
Pill       : rounded label pill with soft shadow (Roboto bold)."""
import math,numpy as np,skia,xml.etree.ElementTree as _ET
import gt, props as R
from gt import M,W,H,Actor,_pos,clamp,spring,eo,eio,merc_path,rings_of,view_matrix,SAMP
from ggt_kit import _tf,_keys
def _al(s,t,fi=0.12,fo=0.18): return s.life(t,fi)*s.kout(t,fo)
def _shadow(cv,path,al,dx=4,dy=8,blur=10,a=0.45): cv.save(); cv.translate(dx,dy); cv.drawPath(path,R.P((0,0,0),a*al,blur=blur)); cv.restore()
# GGT measured 2026-10-22 (ulmK 8.0 s green area, user ref Sweden/Finland): translucent fill ~0.42 of a bright tint, thin light outline
# (~2.5-3 px @1080), soft INNER glow, almost no outer glow, surroundings NOT dimmed. style="ggt" is the default; style="neon" = old thick neon.
GGT_AREA=dict(fill_a=0.42,dim=0.0,core=2.6,glow=10.0,inner=34.0,pulse=0.0)
GGT_CUTOUT=dict(thick=0,lift=0,edge_w=2.3,edge_a=1.0,shadow=(0,8,8,0.45),tex_fit="stretch",cloth=dict(amp=0.010,lam=0.5,freq=0.33,shade=0.28))
class NeonTerr(Actor):
    z=6
    def __init__(s,t0,t1,shape,col=(80,255,140),dim=None,fill_a=None,core=None,glow=None,pulse=None,minarea=0.05,style="ggt",inner=None,**kw):
        super().__init__(t0,t1,**kw); s.path=merc_path(rings_of(shape),minarea=minarea); s.col=col; s.style=style
        d=GGT_AREA if style=="ggt" else dict(fill_a=0.0,dim=0.35,core=5.0,glow=32.0,inner=0.0,pulse=0.15)
        s.dim=d["dim"] if dim is None else dim; s.fill_a=d["fill_a"] if fill_a is None else fill_a; s.core=d["core"] if core is None else core
        s.glow=d["glow"] if glow is None else glow; s.pulse=d["pulse"] if pulse is None else pulse; s.inner=d["inner"] if inner is None else inner
    def draw(s,cv,view,t):
        al=_al(s,t,0.3,0.3)
        if al<=0.003: return
        p=skia.Path(s.path); p.transform(view_matrix(view))
        dim=_keys(s.dim,t,s.tl,0.35) if isinstance(s.dim,list) else s.dim
        if dim>0:
            q=skia.Path(p); q.setFillType(skia.PathFillType.kInverseWinding); cv.drawPath(q,R.P((0,0,0),dim*al))
        if s.style=="ggt":
            if s.fill_a>0: cv.drawPath(p,R.P(s.col,s.fill_a*al))
            if s.inner>0: cv.save(); cv.clipPath(p,doAntiAlias=True); cv.drawPath(p,R.P(s.col,0.45*al,stroke=s.inner,blur=s.inner*0.4)); cv.restore()
            cv.drawPath(p,R.P(s.col,0.30*al,stroke=s.glow,blur=s.glow*0.5))
            lc=tuple(int(255-(255-c)*0.25) for c in s.col)
            cv.drawPath(p,R.P(lc,0.95*al,stroke=s.core)); return
        if s.fill_a>0: cv.drawPath(p,R.P(s.col,s.fill_a*al))
        pu=1.0+s.pulse*math.sin((t-s.t0)*2*math.pi*0.8)
        cv.drawPath(p,R.P(s.col,0.55*al,stroke=s.glow*0.55*pu,blur=s.glow*0.45))
        cv.drawPath(p,R.P(s.col,0.9*al,stroke=s.core*1.8,blur=3))
        cv.drawPath(p,R.P((255,255,255),0.95*al,stroke=s.core*0.55))
# ---------------------------------------------------------------- vector glyphs for badges (unit: r = disc radius)
def _g_letter(cv,r,col,al,txt="N",wt=900):
    f=skia.Font(_tf("Roboto",wt),r*1.15); f.setSubpixel(True); w=f.measureText(txt); cv.drawString(txt,-w/2,r*0.40,f,R.P(col,al))
def _g_bag(cv,r,col,al):
    s=r*0.55; cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-s*0.85,-s*0.45,s*0.85,s*0.95),s*0.16,s*0.16),R.P(col,al))
    h=skia.Path(); h.moveTo(-s*0.42,-s*0.42); h.cubicTo(-s*0.42,-s*1.15,s*0.42,-s*1.15,s*0.42,-s*0.42); cv.drawPath(h,R.P(col,al,stroke=s*0.2))
def _g_gov(cv,r,col,al):
    s=r*0.6; p=skia.Path(); p.moveTo(-s,-s*0.35); p.lineTo(0,-s*0.95); p.lineTo(s,-s*0.35); p.close(); cv.drawPath(p,R.P(col,al))
    for x in (-0.65,-0.22,0.22,0.65): cv.drawRect(skia.Rect(s*x-s*0.12,-s*0.25,s*x+s*0.12,s*0.55),R.P(col,al))
    cv.drawRect(skia.Rect(-s*1.0,s*0.62,s*1.0,s*0.82),R.P(col,al))
def _g_person(cv,r,col,al):
    s=r*0.6; cv.drawCircle(0,-s*0.55,s*0.3,R.P(col,al)); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-s*0.45,-s*0.18,s*0.45,s*0.85),s*0.3,s*0.3),R.P(col,al))
def _g_shelter(cv,r,col,al):
    s=r*0.62; p=skia.Path(); p.moveTo(-s,s*0.75); p.lineTo(-s,-s*0.05); p.lineTo(0,-s*0.85); p.lineTo(s,-s*0.05); p.lineTo(s,s*0.75); p.close(); cv.drawPath(p,R.P(col,al))
    cv.drawPath(R.poly([(-s*0.3,s*0.75),(-s*0.3,s*0.1),(s*0.3,s*0.1),(s*0.3,s*0.75)],True),R.P((255,255,255),al))
def _g_down(cv,r,col,al):
    s=r*0.6; cv.drawRect(skia.Rect(-s*0.18,-s*0.85,s*0.18,s*0.2),R.P(col,al)); p=R.poly([(-s*0.6,s*0.05),(s*0.6,s*0.05),(0,s*0.85)],True); cv.drawPath(p,R.P(col,al))
def _g_pump(cv,r,col,al):
    """centrifugal water pump (volute + outlet + impeller): the literal pump symbol (library has no 3D pump, see MISSING_ICONS)"""
    s=r*0.62; cv.drawCircle(-s*0.12,s*0.12,s*0.62,R.P(col,al))
    cv.drawRect(skia.Rect(-s*0.12,-s*0.86,s*0.42,s*0.0),R.P(col,al)); cv.drawRect(skia.Rect(-s*0.26,-s*0.98,s*0.56,-s*0.74),R.P(col,al))
    cv.drawCircle(-s*0.12,s*0.12,s*0.30,R.P((255,255,255),al))
    for k_ in range(4):
        a_=math.radians(45+90*k_); cv.drawLine(-s*0.12,s*0.12,-s*0.12+math.cos(a_)*s*0.28,s*0.12+math.sin(a_)*s*0.28,R.P(col,al,stroke=s*0.09))
GLYPH=dict(bag=_g_bag,gov=_g_gov,person=_g_person,shelter=_g_shelter,down=_g_down,pump=_g_pump)
class Badge(Actor):
    z=24
    def __init__(s,t0,t1,pos,glyph="N",col=(30,170,90),size=130,tail=True,disc=(255,255,255),sound="popb",**kw):
        super().__init__(t0,t1,**kw); s.pos=pos; s.glyph=glyph; s.col=col; s.size=size; s.tail=tail; s.disc=disc; s.sound=sound
    def draw(s,cv,view,t):
        al=_al(s,t,0.05,0.2)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=16,z=0.42),0,1.25); r=s.size/2
        cv.save(); cv.translate(x,y-(r*0.45 if s.tail else 0)); cv.scale(k,k)
        p=skia.Path(); p.addCircle(0,0,r)
        if s.tail: p.addPath(R.poly([(-r*0.32,r*0.82),(r*0.32,r*0.82),(0,r*1.35)],True))
        p.setFillType(skia.PathFillType.kWinding); _shadow(cv,p,al,3,6,9,0.5)
        cv.drawPath(p,R.P(s.disc,al)); cv.drawCircle(0,0,r*0.94,R.P((0,0,0),0.08*al,stroke=2))
        cv.drawCircle(-r*0.25,-r*0.35,r*0.5,R.P((255,255,255),0.18*al,blur=r*0.3))
        (GLYPH[s.glyph](cv,r,s.col,al) if s.glyph in GLYPH else _g_letter(cv,r,s.col,al,s.glyph))
        cv.restore()
    def sfx(s): return [(s.t0,s.sound,-27)] if s.sound else []
class NoSign(Actor):
    z=27
    def __init__(s,t0,t1,pos,size=320,col=(232,30,40),sound="stamp",**kw):
        super().__init__(t0,t1,**kw); s.pos=pos; s.size=size; s.col=col; s.sound=sound
    def draw(s,cv,view,t):
        al=_al(s,t,0.04,0.2)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(1.6-0.6*eo((t-s.t0)/0.22),1.0,1.6) if t-s.t0<0.22 else 1.0+0.04*math.sin((t-s.t0)*5)*math.exp(-(t-s.t0)*2)
        r=s.size/2; wd=r*0.17
        cv.save(); cv.translate(x,y); cv.scale(k,k)
        ring=skia.Path(); ring.addCircle(0,0,r-wd/2)
        cv.drawPath(ring,R.P(s.col,0.55*al,stroke=wd*2.2,blur=r*0.18))
        cv.drawPath(ring,R.P((255,255,255),al,stroke=wd+8)); cv.drawPath(ring,R.P(s.col,al,stroke=wd))
        a=math.radians(45); dx,dy=math.cos(a)*(r-wd),math.sin(a)*(r-wd)
        sl=skia.Path(); sl.moveTo(-dx,-dy); sl.lineTo(dx,dy)
        cv.drawPath(sl,R.P((255,255,255),al,stroke=wd+8)); cv.drawPath(sl,R.P(s.col,al,stroke=wd))
        cv.restore()
    def sfx(s): return [(s.t0,s.sound,-24)] if s.sound else []
class FlagBadge(Actor):
    z=25
    def __init__(s,t0,t1,pos,flagimg,size=140,ring_col=(255,255,255),rings=3,maxr=2.2,period=1.4,crop=None,sound="popb",**kw):
        super().__init__(t0,t1,**kw); s.pos=pos; s.img=flagimg; s.size=size; s.rc=ring_col; s.n=rings; s.maxr=maxr; s.per=period; s.crop=crop; s.sound=sound
    def draw(s,cv,view,t):
        al=_al(s,t,0.05,0.2)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=16,z=0.42),0,1.25); r=s.size/2
        cv.save(); cv.translate(x,y)
        for i in range(s.n):
            u=((t-s.t0)/s.per+i/s.n)%1.0; rr=r*(1+(s.maxr-1)*eo(u)); a=(1-u)**1.6*al
            cv.drawCircle(0,0,rr,R.P(s.rc,0.55*a,stroke=10,blur=8)); cv.drawCircle(0,0,rr,R.P(s.rc,0.9*a,stroke=3))
        cv.scale(k,k)
        c=skia.Path(); c.addCircle(0,0,r); _shadow(cv,c,al,3,7,10,0.5)
        cv.save(); cv.clipPath(c,doAntiAlias=True)
        iw,ih=s.img.width(),s.img.height(); cr=s.crop or (0.5,0.5,0.62)   # centre (u,v) and square side as fraction of height
        side=ih*cr[2]; src=skia.Rect.MakeXYWH(iw*cr[0]-side/2,ih*cr[1]-side/2,side,side)
        cv.drawImageRect(s.img,src,skia.Rect(-r,-r,r,r),SAMP,skia.Paint(Alphaf=al))
        cv.drawCircle(-r*0.3,-r*0.4,r*0.6,R.P((255,255,255),0.18*al,blur=r*0.35)); cv.restore()
        cv.drawCircle(0,0,r,R.P((255,255,255),al,stroke=max(5,r*0.09)))
        cv.restore()
    def sfx(s): return [(s.t0,s.sound,-27)] if s.sound else []
class StreetLines(Actor):
    z=4
    W_={"motorway":3.6,"trunk":3.6,"primary":3.2,"secondary":2.7,"tertiary":2.3,"residential":1.6,"unclassified":1.6,"living_street":1.4,"pedestrian":1.4,"service":1.1}
    def __init__(s,t0,t1,osm,alpha=0.9,col=(255,255,255),**kw):
        super().__init__(t0,t1,**kw); s.alpha=alpha; s.col=col; r=_ET.parse(osm).getroot()
        N={n.get("id"):(float(n.get("lon")),float(n.get("lat"))) for n in r.iter("node")}; s.P={}
        for w in r.iter("way"):
            tg={t.get("k"):t.get("v") for t in w.iter("tag")}; hw=tg.get("highway")
            if hw not in s.W_: continue
            nd=[N[n.get("ref")] for n in w.iter("nd") if n.get("ref") in N]
            if len(nd)<2: continue
            x,y=M.merc(np.array([p[0] for p in nd]),np.array([p[1] for p in nd])); p=s.P.setdefault(s.W_[hw],skia.Path()); p.moveTo(float(x[0]),float(y[0]))
            for a,c in zip(x[1:],y[1:]): p.lineTo(float(a),float(c))
    def draw(s,cv,view,t):
        al=(_keys(s.alpha,t,s.tl,0.9) if isinstance(s.alpha,list) else s.alpha)*_al(s,t,0.35,0.35)
        if al<=0.01: return
        m=view_matrix(view); zf=clamp(view[2]/2.2e6,0.55,1.4)             # line width scales gently with zoom
        for wdt,p in sorted(s.P.items()):
            q=skia.Path(p); q.transform(m); cv.drawPath(q,R.P(s.col,al*(0.55 if wdt<1.3 else 0.75 if wdt<2 else 0.95),stroke=wdt*zf))
class Pill(Actor):
    z=30
    def __init__(s,t0,t1,txt,pos,bg=(255,214,40),fg=(20,22,28),size=44,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.bg=bg; s.fg=fg; s.size=size
    def draw(s,cv,view,t):
        al=_al(s,t,0.05,0.2)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=16,z=0.45),0,1.2)
        f=skia.Font(_tf("Roboto",800),s.size); f.setSubpixel(True); w=f.measureText(s.txt); h=s.size*1.45; pw=w+s.size*1.1
        cv.save(); cv.translate(x,y); cv.scale(k,k)
        rr=skia.RRect.MakeRectXY(skia.Rect(-pw/2,-h/2,pw/2,h/2),h/2,h/2); p=skia.Path(); p.addRRect(rr); _shadow(cv,p,al,3,6,10,0.45)
        cv.drawRRect(rr,R.P(s.bg,al)); cv.drawRRect(rr,R.P((255,255,255),0.9*al,stroke=3))
        cv.drawString(s.txt,-w/2,s.size*0.36,f,R.P(s.fg,al)); cv.restore()
    def sfx(s): return [(s.t0,"popb",-27)]
class GlowRoute(Actor):
    z=20
    def __init__(s,t0,t1,pts,dur=2.0,col=(255,214,40),w=12,glow=34,avatar=None,avatar_size=84,**kw):
        super().__init__(t0,t1,**kw); s.pts=pts; s.dur=dur; s.col=col; s.w=w; s.glow=glow; s.av=avatar; s.avs=avatar_size
        x,y=M.merc(np.array([p[0] for p in pts]),np.array([p[1] for p in pts])); s.mx=np.asarray(x,float); s.my=np.asarray(y,float)
        d=np.r_[0,np.cumsum(np.hypot(np.diff(s.mx),np.diff(s.my)))]; s.cum=d/d[-1]
    def head(s,u):
        i=int(np.clip(np.searchsorted(s.cum,u),1,len(s.cum)-1)); a=(u-s.cum[i-1])/max(1e-9,s.cum[i]-s.cum[i-1])
        return s.mx[i-1]+(s.mx[i]-s.mx[i-1])*a,s.my[i-1]+(s.my[i]-s.my[i-1])*a,i
    def draw(s,cv,view,t):
        al=_al(s,t,0.05,0.25)
        if al<=0: return
        u=eio(clamp((t-s.t0)/s.dur)); m=view_matrix(view)
        hx,hy,i=s.head(max(u,1e-4)); p=skia.Path(); p.moveTo(float(s.mx[0]),float(s.my[0]))
        for k in range(1,i): p.lineTo(float(s.mx[k]),float(s.my[k]))
        p.lineTo(float(hx),float(hy)); p.transform(m)
        def st(col,a,wd,blur=0):
            pp=R.P(col,a,stroke=wd,blur=blur) if blur else R.P(col,a,stroke=wd); pp.setStrokeCap(skia.Paint.kRound_Cap); pp.setStrokeJoin(skia.Paint.kRound_Join); pp.setAntiAlias(True); return pp
        cv.drawPath(p,st((0,0,0),0.45*al,s.w+8,6))
        cv.drawPath(p,st(s.col,0.55*al,s.glow,s.glow*0.5))
        cv.drawPath(p,st(s.col,al,s.w))
        cv.drawPath(p,st((255,255,240),0.85*al,s.w*0.32))
        al=al*(1-clamp((t-s.t0-s.dur)/0.45))                       # avatar fades on arrival (the destination marker takes over)
        if al<=0.01: return
        pt=m.mapXY(float(hx),float(hy)); x,y=pt.x(),pt.y(); r=s.avs/2
        cv.drawCircle(x,y,r*1.5,R.P(s.col,0.45*al,blur=r*0.5))
        c=skia.Path(); c.addCircle(x,y,r); _shadow(cv,c,al,2,5,8,0.5); cv.drawCircle(x,y,r,R.P((255,255,255),al))
        if s.av is not None:
            cv.save(); cv.clipPath(c,doAntiAlias=True); iw,ih=s.av.width(),s.av.height(); sc=(r*1.75)/ih
            cv.drawImageRect(s.av,skia.Rect.MakeXYWH(x-iw*sc/2,y-ih*sc*0.5,iw*sc,ih*sc),SAMP,skia.Paint(Alphaf=al)); cv.restore()
        cv.drawCircle(x,y,r,R.P(s.col,al,stroke=5))
    def sfx(s): return [(s.t0,"whoosh",-28)]
