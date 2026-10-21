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
    def __init__(s,t0,t1,l1,l2=None,s1=92,s2=None,y=0.150,l2_t=None,strike=None,sound="tick",sound2="popb",**kw):
        super().__init__(t0,t1,**kw); s.l1=l1; s.l2=l2; s.s1=s1; s.s2=s2 or s1; s.y=y; s.l2r=l2_t; s.strr=strike; s.sound=sound; s.sound2=sound2
    def bind(s,tl):
        super().bind(tl); s.l2t=T(s.l2r,tl) if s.l2r is not None else s.t0; s.st=T(s.strr,tl) if s.strr is not None else None
    def draw(s,cv,view,t):
        if t<s.t0 or t>s.t1+0.15: return
        out=clamp(1-(t-s.t1)/0.15) if t>s.t1 else 1.0
        y1=s.y*H+s.s1*0.36
        if s.l1:
            u=eoc((t-s.t0)/0.25); txt=s.l1(t) if callable(s.l1) else s.l1
            w,sz=_txt(cv,txt,W/2,y1+(1-u)*26,s.s1,WHITE,u*out)
            if s.st is not None and t>=s.st:
                k=eoc((t-s.st)/0.22); yy=y1-sz*0.34; cv.drawLine(W/2-w/2-14,yy,W/2-w/2-14+(w+28)*k,yy,R.P(RED,out,stroke=max(8,sz*0.11)))
        if s.l2 and t>=s.l2t:
            u=eoc((t-s.l2t)/0.25); txt=s.l2(t) if callable(s.l2) else s.l2
            _txt(cv,txt,W/2,y1+s.s2*1.08+(1-u)*26,s.s2,LIME,u*out)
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
    # four trigrams (geon, gon, gam, ri) on the diagonals
    pat={45+180:(1,1,1),45:(0,0,0),-45+180:(1,0,1),-45:(0,1,0)}
    for ang,bars in pat.items():
        a=math.radians(ang-90+rot-33.7); cx_,cy_=x+math.cos(a)*r*1.75,y+math.sin(a)*r*1.75
        cv.save(); cv.translate(cx_,cy_); cv.rotate(ang+rot-33.7); bw=r*0.5; bh=r*0.085; gap=r*0.13
        for i,full in enumerate(bars):
            yy=(i-1)*gap
            if full: cv.drawRect(skia.Rect(-bw/2,yy-bh/2,bw/2,yy+bh/2),R.P((20,20,20),al))
            else:
                for sg in(-1,1): cv.drawRect(skia.Rect(sg*bw*0.06 if sg>0 else -bw/2,yy-bh/2,bw/2 if sg>0 else -bw*0.06,yy+bh/2),R.P((20,20,20),al))
        cv.restore()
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
