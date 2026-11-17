"""clean — "FlipCut Clean v1" actors (CLEANLINESS.md spec). Opt-in; nothing in gt.py depends on this.
TitleSlot  fixed upper-centre title/number slot: white bold sans line 1, lime #F4FF38 line 2, soft shadow, no stroke, no tracking
Emblem     flat-colour country (seed-circle fill) + emblem drawn at the centre, 5 px white outline, soft drop shadow
Dots       real point data, ONE colour, 2.2 px dots + 5 px halo at 35 %, colour/alpha keyframes, category highlight
Ring       single clean expanding ring (siren / search);  Marker  flat round marker (user dot / found shelter)"""
import math,numpy as np,skia
from gt import Actor,T,_pos,merc_path,rings_of,view_matrix,M,R,W,H,CY,clamp,spring,seg
LIME=(244,255,56); RED=(232,50,60); BLUE=(47,125,246); WHITE=(255,255,255)
def tf(wt): return M.inter(wt)
def eoc(u): u=clamp(u); return 1-(1-u)**3
def kf(v,t,tl):
    """value or [(time,value)] keyframes (linear-eased, cubic out)"""
    if not isinstance(v,list): return v
    ks=[(T(a,tl),b) for a,b in v]
    if t<=ks[0][0]: return ks[0][1]
    if t>=ks[-1][0]: return ks[-1][1]
    for (a,va),(b,vb) in zip(ks,ks[1:]):
        if t<b:
            u=eoc((t-a)/max(1e-6,b-a))
            if isinstance(va,tuple): return tuple(x+(y-x)*u for x,y in zip(va,vb))
            return va+(vb-va)*u
def _txt(cv,s,x,y,size,col,al,wt=800,maxw=W*0.88):
    f=skia.Font(tf(wt),size); f.setSubpixel(True); w=f.measureText(s)
    while w>maxw and size>30: size-=3; f=skia.Font(tf(wt),size); f.setSubpixel(True); w=f.measureText(s)
    b=skia.TextBlob.MakeFromString(s,f)
    cv.drawTextBlob(b,x-w/2,y+5,R.P((0,0,0),0.42*al,blur=10)); cv.drawTextBlob(b,x-w/2,y,R.P(col,al)); return w,size
class TitleSlot(Actor):
    """l1/l2: str or callable(t)->str. l2_t: line-2 entry time (default t0). strike: time a red bar strikes line 1."""
    z=60; layer="screen"
    def __init__(s,t0,t1,l1,l2=None,s1=92,s2=None,y=0.150,l2_t=None,strike=None,sound="tick",sound2="popb",c1=WHITE,c2=LIME,**kw):
        super().__init__(t0,t1,**kw); s.c1=c1; s.c2=c2; s.l1=l1; s.l2=l2; s.s1=s1; s.s2=s2 or s1; s.y=y; s.l2r=l2_t; s.strr=strike; s.sound=sound; s.sound2=sound2
    def bind(s,tl):
        super().bind(tl); s.l2t=T(s.l2r,tl) if s.l2r is not None else s.t0; s.st=T(s.strr,tl) if s.strr is not None else None
    def draw(s,cv,view,t):
        if t<s.t0 or t>s.t1+0.10: return
        out=clamp(1-(t-s.t1)/0.10) if t>s.t1 else 1.0
        y1=s.y*H+s.s1*0.36
        if s.l1:
            u=eoc((t-s.t0)/0.25); txt=s.l1(t) if callable(s.l1) else s.l1
            w,sz=_txt(cv,txt,W/2,y1+(1-u)*26,s.s1,s.c1,u*out)
            if s.st is not None and t>=s.st:
                k=eoc((t-s.st)/0.22); yy=y1-sz*0.34; cv.drawLine(W/2-w/2-14,yy,W/2-w/2-14+(w+28)*k,yy,R.P(RED,out,stroke=max(8,sz*0.11)))
        if s.l2 and t>=s.l2t:
            u=eoc((t-s.l2t)/0.25); txt=s.l2(t) if callable(s.l2) else s.l2
            _txt(cv,txt,W/2,y1+s.s2*1.08+(1-u)*26,s.s2,s.c2,u*out)
    def sfx(s):
        ev=[(s.t0,s.sound,0)] if (s.sound and s.l1) else []
        if s.l2 and s.sound2 and (s.l2r is not None or not s.l1): ev.append((s.l2t,s.sound2,0))
        if s.st is not None: ev.append((s.st,"tock",0))
        return ev
def taegeuk(cv,x,y,r,al=1.0,rot=33.7):
    cv.save(); cv.translate(x,y); cv.rotate(rot)
    red=R.P((205,46,58),al); blue=R.P((0,71,160),al)
    cv.drawCircle(0,0,r,blue); cv.save(); cv.clipRect(skia.Rect(-r-1,-r-1,r+1,0)); cv.drawCircle(0,0,r,red); cv.restore()
    cv.drawCircle(-r/2,0,r/2,red); cv.drawCircle(r/2,0,r/2,blue); cv.restore()
class Emblem(Actor):
    """fill: [(t,0..1)] seed-circle radius (fraction of the shape diagonal) from 'seed' (lon,lat); fill_a: [(t,alpha)] fill opacity;
    emblem_t/emblem_out: taegeuk pop in/out; outline: [(t,alpha)] for the 5 px white edge (default 1)"""
    z=5
    def __init__(s,t0,t1,shape,col=(246,246,242),seed=None,fill=1.0,fill_a=1.0,outline=1.0,emblem_t=None,emblem_out=None,emblem_r=0.15,center=None,minarea=0.004,**kw):
        super().__init__(t0,t1,**kw); s.rings=rings_of(shape); s.path=merc_path(s.rings,minarea=minarea); s.col=col; s.seed=seed
        s.fill=fill; s.fa=fill_a; s.ol=outline; s.etr=emblem_t; s.eor=emblem_out; s.er=emblem_r
        big=max(s.rings,key=len); s.center=center or (float(np.mean(np.asarray(big)[:,0])),float(np.mean(np.asarray(big)[:,1])))
    def bind(s,tl):
        super().bind(tl); s.et=T(s.etr,tl) if s.etr is not None else None; s.eo=T(s.eor,tl) if s.eor is not None else 1e9
    def draw(s,cv,view,t):
        al=s.life(t,0.15)*s.kout(t,0.2)
        if al<=0: return
        p=skia.Path(s.path); p.transform(view_matrix(view)); b=p.computeTightBounds()
        if b.right()<-300 or b.left()>W+300 or b.bottom()<-300 or b.top()>H+300: return
        fl=kf(s.fill,t,s.tl); fa=kf(s.fa,t,s.tl)*al; ol=kf(s.ol,t,s.tl)*al
        if fl>0 and fa>0:
            sx,sy=_pos(s.seed,view,t) if s.seed else (b.centerX(),b.centerY()); rr=math.hypot(b.width(),b.height())*fl*1.05
            fillp=p if fl>=1 else skia.Op(p,skia.Path.Circle(sx,sy,rr),skia.PathOp.kIntersect_PathOp)
            if fillp is not None:
                sh=skia.Path(fillp); sh.offset(0,12); cv.drawPath(sh,R.P((0,0,0),0.45*fa,blur=14/2.0))
                cv.drawPath(fillp,R.P(s.col,fa))
        if s.et is not None and t>=s.et and t<s.eo+0.2:
            k=clamp(spring(t-s.et,k=18,z=0.45),0,1.25)*(clamp(1-(t-s.eo)/0.2) if t>s.eo else 1)
            x,y=_pos(s.center,view,t); r=s.er*min(b.width(),b.height())*k
            if r>1: taegeuk(cv,x,y,r,min(1,fa*1.2))
        if ol>0: cv.drawPath(p,R.P((255,255,255),ol,stroke=5))
    def sfx(s): return [(s.et,"thud",0)] if s.et is not None else []
class Dots(Actor):
    """col/alpha: value or [(t,v)]; hl=[(t0,t1,mask)] highlight subset in hl_col while the rest drop to base_dim alpha"""
    z=7
    def __init__(s,t0,t1,pts,col=LIME,alpha=1.0,r=2.2,reveal=0.8,order="ns",origin=None,hl=(),hl_col=LIME,base_dim=0.30,r_scale=None,seed=2,**kw):
        super().__init__(t0,t1,**kw); P_=np.asarray(pts,float); x,y=M.merc(P_[:,0],P_[:,1]); s.x=np.asarray(x); s.y=np.asarray(y)
        s.col=col; s.alpha=alpha; s.r=r; s.reveal=reveal; s.hl=hl; s.hlc=hl_col; s.bd=base_dim; s.rs=r_scale
        rg=np.random.default_rng(seed)
        o=-P_[:,1] if order=="ns" else (np.hypot(P_[:,0]-origin[0],P_[:,1]-origin[1]) if order=="radial" else rg.random(len(P_)))
        rk=np.argsort(np.argsort(o)); s.d=rk/max(1,len(rk)-1)*reveal
    def bind(s,tl): super().bind(tl); s.hlb=[(T(a,tl),T(b,tl),m) for a,b,m in s.hl]
    def _pts(s,X,Y,m,col,a,r,cv):
        if a<=0 or not m.any(): return
        pts=[skia.Point(float(u),float(v)) for u,v in zip(X[m],Y[m])]
        h=R.P(col,0.35*a,stroke=2*(r+2.5)); h.setStrokeCap(skia.Paint.kRound_Cap); cv.drawPoints(skia.Canvas.kPoints_PointMode,pts,h)
        p=R.P(col,a,stroke=2*r); p.setStrokeCap(skia.Paint.kRound_Cap); cv.drawPoints(skia.Canvas.kPoints_PointMode,pts,p)
    def draw(s,cv,view,t):
        al=s.life(t,0.15)*s.kout(t,0.25)*kf(s.alpha,t,s.tl)
        if al<=0: return
        cx,cy,sc=view[:3]; X=W/2+(s.x-cx)*sc; Y=CY-(s.y-cy)*sc
        on=((t-s.t0)>=s.d)&(X>-20)&(X<W+20)&(Y>-20)&(Y<H+20)
        r=s.r if s.rs is None else s.r*clamp((sc/s.rs[0])**0.5,1,s.rs[1])
        col=kf(s.col,t,s.tl); hm=None; hk=0
        for a,b,m in s.hlb:
            if a-0.2<=t<=b+0.2: hm=m; hk=clamp((t-a+0.2)/0.2)*clamp((b+0.2-t)/0.2)
        if hm is None: s._pts(X,Y,on,col,al,r,cv)
        else:
            s._pts(X,Y,on&~hm,(255,255,255),al*(1-hk*(1-s.bd)),r,cv); s._pts(X,Y,on&hm,tuple(int(c0+(c1-c0)*hk) for c0,c1 in zip(col,s.hlc)),al,r*(1+0.35*hk),cv)
class Ring(Actor):
    """n expanding rings, one at a time (period), stroke 6, colour col"""
    z=9
    def __init__(s,t0,t1,pos,col=RED,maxr=240,period=0.9,n=2,width=6,**kw):
        super().__init__(t0,t1,**kw); s.pos=pos; s.col=col; s.maxr=maxr; s.per=period; s.n=n; s.wd=width
    def draw(s,cv,view,t):
        if t<s.t0 or t>s.t1: return
        x,y=_pos(s.pos,view,t); i=int((t-s.t0)//s.per)
        if i>=s.n: return
        u=((t-s.t0)%s.per)/s.per; cv.drawCircle(x,y,s.maxr*eoc(u),R.P(s.col,(1-u)**1.3,stroke=s.wd))
class Marker(Actor):
    """flat round marker with white border; ring=True adds a halo ring"""
    z=11
    def __init__(s,t0,t1,pos,col=BLUE,r=20,sound="popb",halo=True,**kw):
        super().__init__(t0,t1,**kw); s.pos=pos; s.col=col; s.r=r; s.sound=sound; s.halo=halo
    def draw(s,cv,view,t):
        al=s.kout(t,0.2)
        if t<s.t0 or al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=18,z=0.5),0,1.2)
        if s.halo: cv.drawCircle(x,y,s.r*2.1*k,R.P(s.col,0.25*al))
        cv.drawCircle(x,y+4,s.r*1.25*k,R.P((0,0,0),0.35*al,blur=5)); cv.drawCircle(x,y,s.r*1.25*k,R.P(WHITE,al)); cv.drawCircle(x,y,s.r*k,R.P(s.col,al))
    def sfx(s): return [(s.t0,s.sound,0)] if s.sound else []
class Link(Actor):
    """straight line that draws from p0 to p1 over dur (search route)"""
    z=10
    def __init__(s,t0,t1,p0,p1,dur=0.3,col=WHITE,w=6,**kw):
        super().__init__(t0,t1,**kw); s.p0=p0; s.p1=p1; s.dur=dur; s.col=col; s.w=w
    def draw(s,cv,view,t):
        al=s.kout(t,0.2)
        if t<s.t0 or al<=0: return
        a=_pos(s.p0,view,t); b=_pos(s.p1,view,t); k=eoc((t-s.t0)/s.dur); p=R.P(s.col,al,stroke=s.w); p.setStrokeCap(skia.Paint.kRound_Cap)
        cv.drawLine(a[0],a[1],a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,p)
# ================================================================ v2 heroes (2026-10-21 "개선해" pass)
import xml.etree.ElementTree as _ET,heapq as _hq
def colkf(v,t,tl):
    """colour or [(t,colour)] keyframes"""
    return tuple(int(c) for c in kf(v,t,tl)) if isinstance(v,list) else v
class Slab(Emblem):
    """Emblem with an extruded side (thick px, side = col*0.6), colour keyframes col=[(t,rgb)] and a seed-circle colour flip:
    flip=[(t,0..1)] radius fraction of col2 growing from flip_seed over the current colour"""
    def __init__(s,t0,t1,shape,thick=16,col2=None,flip=None,flip_seed=None,lift=0,**kw):
        super().__init__(t0,t1,shape,**kw); s.thick=thick; s.col2=col2; s.flip=flip; s.fseed=flip_seed; s.lift=lift
    def draw(s,cv,view,t):
        al=s.life(t,0.15)*s.kout(t,0.2)
        if al<=0: return
        p=skia.Path(s.path); p.transform(view_matrix(view)); b=p.computeTightBounds()
        if b.right()<-300 or b.left()>W+300 or b.bottom()<-300 or b.top()>H+300: return
        fl=kf(s.fill,t,s.tl); fa=kf(s.fa,t,s.tl)*al; ol=kf(s.ol,t,s.tl)*al; col=colkf(s.col,t,s.tl); lift=kf(s.lift,t,s.tl)
        th=min(s.thick,max(3,max(b.width(),b.height())*0.03))
        if fl>0 and fa>0:
            sx,sy=_pos(s.seed,view,t) if s.seed else (b.centerX(),b.centerY()); rr=math.hypot(b.width(),b.height())*fl*1.05
            fp=p if fl>=1 else skia.Op(p,skia.Path.Circle(sx,sy,rr),skia.PathOp.kIntersect_PathOp)
            if fp is not None:
                sh=skia.Path(fp); sh.offset(0,12+lift*0.6); cv.drawPath(sh,R.P((0,0,0),0.45*fa,blur=7+lift*0.2))
                top=skia.Path(fp); top.offset(0,-lift)
                side=tuple(int(c*0.58) for c in col)
                for i in range(int(th),0,-2):
                    q=skia.Path(top); q.offset(0,i); cv.drawPath(q,R.P(side,fa))
                cv.drawPath(top,R.P(col,fa))
                if s.col2 is not None and s.flip is not None:
                    u=kf(s.flip,t,s.tl)
                    if u>0:
                        fx_,fy_=_pos(s.fseed,view,t) if s.fseed else (b.centerX(),b.centerY())
                        cv.save(); cv.clipPath(top,doAntiAlias=True)
                        cv.drawCircle(fx_,fy_,math.hypot(b.width(),b.height())*u*1.05,R.P(s.col2,fa)); cv.restore()
                p=top
        if s.et is not None and t>=s.et and t<s.eo+0.2:
            k=clamp(spring(t-s.et,k=18,z=0.45),0,1.25)*(clamp(1-(t-s.eo)/0.2) if t>s.eo else 1)
            x,y=_pos(s.center,view,t); r=s.er*min(b.width(),b.height())*k
            if r>1: taegeuk(cv,x,y-lift,r,min(1,fa*1.2))
        if ol>0: cv.drawPath(p,R.P((255,255,255),ol,stroke=5))
def _glyph(cv,kind,r,col):
    w=R.P(col,1)
    if kind=="apartment":
        for dx,hh in ((-0.42,0.95),(0.08,1.25)):
            x0=dx*r; cv.drawRect(skia.Rect(x0,r*0.62-hh*r,x0+r*0.42,r*0.62),w)
        for dx,hh in ((-0.42,0.95),(0.08,1.25)):
            x0=dx*r
            for yy in np.arange(r*0.62-hh*r+r*0.13,r*0.5,r*0.22):
                for xx in (x0+r*0.08,x0+r*0.24): cv.drawRect(skia.Rect(xx,yy,xx+r*0.1,yy+r*0.1),R.P((0,0,0),0.0))
        bg=R.P((0,0,0),1); bg.setBlendMode(skia.BlendMode.kClear)
    elif kind=="subway":
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-r*0.5,-r*0.62,r*0.5,r*0.42),r*0.18,r*0.18),w)
        k=R.P((0,0,0),0.35); cv.drawRect(skia.Rect(-r*0.36,-r*0.45,r*0.36,-r*0.08),k)
        cv.drawCircle(-r*0.24,r*0.18,r*0.08,k); cv.drawCircle(r*0.24,r*0.18,r*0.08,k)
        cv.drawLine(-r*0.3,r*0.45,-r*0.5,r*0.68,R.P(col,1,stroke=r*0.1)); cv.drawLine(r*0.3,r*0.45,r*0.5,r*0.68,R.P(col,1,stroke=r*0.1))
    elif kind=="mall":
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-r*0.48,-r*0.3,r*0.48,r*0.62),r*0.08,r*0.08),w)
        h=skia.Path(); h.addArc(skia.Rect(-r*0.26,-r*0.62,r*0.26,-r*0.02),180,180); cv.drawPath(h,R.P(col,1,stroke=r*0.1))
class Badge(Actor):
    """round (or app-tile) badge with a simple white glyph or letter; pops in with a spring. kind in apartment|subway|mall|letter"""
    z=58; layer="screen"
    def __init__(s,t0,t1,kind,col,pos=("scr",0.5,0.30),r=62,letter=None,tile=False,fg=(255,255,255),sound="popb",**kw):
        super().__init__(t0,t1,**kw); s.kind=kind; s.col=col; s.pos=pos; s.r=r; s.letter=letter; s.tile=tile; s.fg=fg; s.sound=sound
    def draw(s,cv,view,t):
        if t<s.t0 or t>s.t1+0.12: return
        out=clamp(1-(t-s.t1)/0.12) if t>s.t1 else 1.0
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=20,z=0.5),0,1.15)
        cv.save(); cv.translate(x,y); cv.scale(k,k); r=s.r
        sl=cv.saveLayerAlpha(None,int(255*out))
        if s.tile:
            rr=skia.RRect.MakeRectXY(skia.Rect(-r,-r,r,r),r*0.45,r*0.45); sh=skia.RRect.MakeRectXY(skia.Rect(-r,-r+8,r,r+8),r*0.45,r*0.45)
            cv.drawRRect(sh,R.P((0,0,0),0.35,blur=8)); cv.drawRRect(rr,R.P(s.col,1)); cv.drawRRect(rr,R.P((255,255,255),0.9,stroke=4))
        else:
            cv.drawCircle(0,8,r,R.P((0,0,0),0.35,blur=8)); cv.drawCircle(0,0,r,R.P(s.col,1)); cv.drawCircle(0,0,r,R.P((255,255,255),0.95,stroke=5))
        if s.kind=="letter":
            f=skia.Font(tf(900),r*1.15); f.setSubpixel(True); w=f.measureText(s.letter); cv.drawString(s.letter,-w/2,r*0.40,f,R.P(s.fg,1))
        elif s.kind=="apartment":
            for x0,hh,wd in ((-0.50,0.95,0.42),(0.02,1.25,0.48)):
                X0=x0*r; top=r*0.58-hh*r; cv.drawRect(skia.Rect(X0,top,X0+wd*r,r*0.58),R.P(s.fg,1))
                yy=top+r*0.14
                while yy<r*0.42:
                    for xx in (X0+r*0.08,X0+wd*r-r*0.18): cv.drawRect(skia.Rect(xx,yy,xx+r*0.1,yy+r*0.1),R.P(s.col,1))
                    yy+=r*0.22
        else: _glyph(cv,s.kind,r,s.fg)
        cv.restore(); cv.restore()
    def sfx(s): return [(s.t0,s.sound,0)] if s.sound else []
class EdgeLift(Actor):
    """lifts the frame corners (screen blend), the opposite of a vignette; amount 0..0.3"""
    z=1; layer="screen"
    def __init__(s,t0,t1,amount=0.14,**kw): super().__init__(t0,t1,**kw); s.am=amount
    def draw(s,cv,view,t):
        p=skia.Paint(Shader=skia.GradientShader.MakeRadial((W/2,H*0.46),H*0.62,[R.C((255,255,255),0.0),R.C((255,255,255),0.0),R.C((225,240,245),s.am)],[0,0.45,1]),BlendMode=skia.BlendMode.kScreen)
        cv.drawRect(skia.Rect(0,0,W,H),p)
class Streets(Actor):
    """vector street map from an OSM XML extract, drawn in mercator so it is sharp at any zoom (third style: clean light basemap).
    alpha: value or [(t,a)]; colours tuned to the clean palette. route(): shortest walkable path between two lon/lat points."""
    z=3
    STY=dict(land=(238,236,230),bldg=(221,216,206),park=(205,228,190),water=(150,205,222),road=(255,255,255),casing=(206,203,196))
    def __init__(s,t0,t1,osm,alpha=1.0,**kw):
        super().__init__(t0,t1,**kw); s.alpha=alpha; r=_ET.parse(osm).getroot()
        N={n.get("id"):(float(n.get("lon")),float(n.get("lat"))) for n in r.iter("node")}; s.N=N
        b=r.find("bounds"); s.bb=(float(b.get("minlon")),float(b.get("minlat")),float(b.get("maxlon")),float(b.get("maxlat")))
        s.layers={"bldg":skia.Path(),"park":skia.Path(),"water":skia.Path()}; s.roads={}; s.G={}
        RW={"motorway":16,"trunk":16,"primary":14,"secondary":12,"tertiary":10,"residential":7,"unclassified":7,"service":4.5,"living_street":6,"pedestrian":6,"footway":3,"path":3,"steps":3}
        for w in r.iter("way"):
            tg={t.get("k"):t.get("v") for t in w.iter("tag")}; nd=[N[n.get("ref")] for n in w.iter("nd") if n.get("ref") in N]
            if len(nd)<2: continue
            x,y=M.merc(np.array([p[0] for p in nd]),np.array([p[1] for p in nd]))
            def pth(close):
                p=skia.Path(); p.moveTo(float(x[0]),float(y[0]))
                for a,c in zip(x[1:],y[1:]): p.lineTo(float(a),float(c))
                if close: p.close()
                return p
            if "building" in tg: s.layers["bldg"].addPath(pth(True))
            elif tg.get("leisure") in ("park","garden") or tg.get("landuse") in ("grass","forest","park") or tg.get("natural")=="wood": s.layers["park"].addPath(pth(True))
            elif tg.get("natural")=="water" or tg.get("waterway"): s.layers["water"].addPath(pth(True))
            elif tg.get("highway") in RW:
                s.roads.setdefault(RW[tg["highway"]],skia.Path()).addPath(pth(False))
                ids=[n.get("ref") for n in w.iter("nd") if n.get("ref") in N]
                for a,c in zip(ids,ids[1:]):
                    d=math.hypot((N[a][0]-N[c][0])*88000,(N[a][1]-N[c][1])*111000); s.G.setdefault(a,[]).append((c,d)); s.G.setdefault(c,[]).append((a,d))
        bx,by=M.merc(np.array([s.bb[0],s.bb[2]]),np.array([s.bb[1],s.bb[3]])); s.mb=skia.Rect(float(bx[0]),float(by[0]),float(bx[1]),float(by[1]))
    def route(s,a,b):
        near=lambda p:min(s.G,key=lambda n:(s.N[n][0]-p[0])**2*0.62+(s.N[n][1]-p[1])**2)
        A,B=near(a),near(b); D={A:0}; P={}; q=[(0,A)]
        while q:
            d,u=_hq.heappop(q)
            if u==B: break
            if d>D.get(u,1e18): continue
            for v,w in s.G[u]:
                if d+w<D.get(v,1e18): D[v]=d+w; P[v]=u; _hq.heappush(q,(d+w,v))
        path=[B]
        while path[-1]!=A: path.append(P[path[-1]])
        pts=[a]+[s.N[n] for n in path[::-1]]+[b]; L=sum(math.hypot((p[0]-q_[0])*88000,(p[1]-q_[1])*111000) for p,q_ in zip(pts,pts[1:]))
        return pts,L
    def draw(s,cv,view,t):
        al=s.life(t,0.15)*s.kout(t,0.25)*kf(s.alpha,t,s.tl)
        if al<=0: return
        sc=view[2]; cv.save(); cv.saveLayerAlpha(None,int(255*al)); cv.drawColor(R.C(s.STY["land"]))
        cv.concat(view_matrix(view))
        cv.drawPath(s.layers["park"],R.P(s.STY["park"])); cv.drawPath(s.layers["water"],R.P(s.STY["water"]))
        cv.drawPath(s.layers["bldg"],R.P(s.STY["bldg"]))
        mpp=1/(sc/5051000.0)      # metres per px at this latitude (~37.5N)
        k=clamp(2.8/ max(mpp,1e-6)/2.8,0.3,1.6)/sc     # stroke widths in px -> mercator units, scaled with zoom
        for wdt,p in sorted(s.roads.items()):
            pc=R.P(s.STY["casing"],1,stroke=(wdt+3)*k); pc.setStrokeCap(skia.Paint.kRound_Cap); pc.setStrokeJoin(skia.Paint.kRound_Join); cv.drawPath(p,pc)
        for wdt,p in sorted(s.roads.items()):
            pr=R.P(s.STY["road"],1,stroke=wdt*k); pr.setStrokeCap(skia.Paint.kRound_Cap); pr.setStrokeJoin(skia.Paint.kRound_Join); cv.drawPath(p,pr)
        cv.restore()
        if s.kw.get("cap_band",True):     # soft dark band behind the caption line so white captions stay readable on the light basemap
            g=skia.GradientShader.MakeLinear([(0,H*0.62),(0,H*0.78)],[R.C((10,20,35),0.0),R.C((10,20,35),0.30),R.C((10,20,35),0.0)],[0,0.5,1])
            cv.drawRect(skia.Rect(0,H*0.62,W,H*0.78),R.P(a=1,shader=g))
        cv.restore()
class Route(Actor):
    """route polyline (lon/lat points) that draws on over dur, with white casing; label pill at the midpoint"""
    z=10
    def __init__(s,t0,t1,pts,dur=0.6,col=BLUE,w=14,label=None,label_t=None,**kw):
        super().__init__(t0,t1,**kw); s.pts=pts; s.dur=dur; s.col=col; s.w=w; s.label=label; s.lr=label_t
    def bind(s,tl): super().bind(tl); s.lt=T(s.lr,tl) if s.lr is not None else None
    def draw(s,cv,view,t):
        al=s.kout(t,0.2)
        if t<s.t0 or al<=0: return
        P=[_pos(p,view,t) for p in s.pts]; seg_=[math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(P,P[1:])]; L=sum(seg_); u=eoc((t-s.t0)/s.dur)*L
        path=skia.Path(); path.moveTo(*P[0]); acc=0
        for (a,b),d in zip(zip(P,P[1:]),seg_):
            if acc+d>=u: f=(u-acc)/max(d,1e-6); path.lineTo(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f); break
            path.lineTo(*b); acc+=d
        for col,wd,a_ in (((0,0,0),s.w+10,0.25),((255,255,255),s.w+8,1.0),(s.col,s.w,1.0)):
            p=R.P(col,a_*al,stroke=wd,blur=4 if a_<1 else 0); p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join); cv.drawPath(path,p)
        if s.label and s.lt is not None and t>=s.lt:
            k=clamp(spring(t-s.lt,k=20,z=0.5),0,1.15); acc=0; mid=P[len(P)//2]
            for (a,b),d in zip(zip(P,P[1:]),seg_):
                if acc+d>=L/2: f=(L/2-acc)/max(d,1e-6); mid=(a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f); break
                acc+=d
            f=skia.Font(tf(800),44); tw=f.measureText(s.label); x,y=mid[0]+120,mid[1]
            cv.save(); cv.translate(x,y); cv.scale(k,k)
            rr=skia.RRect.MakeRectXY(skia.Rect(-tw/2-24,-40,tw/2+24,26),33,33); sh=skia.RRect.MakeRectXY(skia.Rect(-tw/2-24,-34,tw/2+24,32),33,33)
            cv.drawRRect(sh,R.P((0,0,0),0.3*al,blur=6)); cv.drawRRect(rr,R.P((20,24,32),al)); cv.drawString(s.label,-tw/2,0,f,R.P(WHITE,al)); cv.restore()
    def sfx(s): return [(s.t0,"whoosh",-2)]+([(s.lt,"popb",0)] if s.lt is not None else [])
