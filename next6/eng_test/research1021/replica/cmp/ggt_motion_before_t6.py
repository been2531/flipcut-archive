"""ggt_motion.py — GGT-measured icon motion + smooth camera (opt-in; research1021/GGT_PLAYBOOK.md 'Motion (measured)').
Entrance / exit envelopes measured on GGT top Shorts at 30 fps (research1021/motion2: grids, words_*.json, camstats.json):
  pop    badge / prop pop: scale 0 -> 1.12 by 0.13 s (ease-out), settle 1.0 by 0.28 s; alpha in 0.07 s        (GGT badges 0.13-0.17 s to full, small overshoot)
  pop2   warning / prohibition pop: 0 -> 1.28 by 0.10 s, settle by 0.30 s                                      (GGT warn triangle 1.15-1.4 overshoot)
  slam   hero badge from big: 1.7 -> 1.0 over 0.5 s ease-out, alpha in 0.1 s                                 (GGT gov badge: >1.2W -> 345 px over ~0.7 s)
  grow   3D weather prop grows in place 0 -> 1 over 0.5 s ease-out                                            (GGT clouds ~0.5 s)
  slide  enters sliding along its path (dx,dy px) over 0.5 s ease-out                                         (GGT plane ~0.5 s)
exits: shrink 1 -> 0 over 0.35 s ease-in (GGT NoSign ~0.4 s) | fly to camera: scale 1 -> 1.9 + fade over 0.35 s (GGT 0.3-0.5 s)
       | fade: alpha 1 -> 0, scale 1 -> 0.92 over 0.3 s (GGT labels ~0.37 s) | into: flies (dx,dy) toward the next element and shrinks.
idle: GGT props are near-static (NoSign holds ~1.2 s with no motion) -> bob 2 px / 2.6 s period, +-1 deg, faded in after the entrance.
Every actor here carries .word=(line,word index) and .word_t (the key-word onset) for the word-timing QC, .beat_end for the linger QC.
Actor.t0 = entrance start, Actor.t1 = exit start (exit runs t1 .. t1+exit duration)."""
import math,numpy as np,skia
import gt, props as R, ggt_kit as K, ggt_kit2 as K2
from gt import M,W,H,Actor,_pos,clamp,SAMP
def _eoc(u): u=clamp(u); return 1-(1-u)**3
def _eic(u): u=clamp(u); return u**3
def _eios(u): u=clamp(u); return 0.5-0.5*math.cos(math.pi*u)
ENTER=dict(pop=0.28,pop2=0.30,slam=0.5,grow=0.5,slide=0.5,none=0.0)
EXIT=dict(shrink=0.35,fly=0.35,fade=0.30,into=0.40,none=0.0)
def enter_env(kind,u,peak=None):
    """u = seconds since t0 -> (scale, alpha, frac_offset)"""
    if kind=="none": return 1.0,1.0,0.0
    if kind in("pop","pop2"):
        pk,tp,ts=(peak or 1.12,0.13,0.28) if kind=="pop" else (peak or 1.28,0.10,0.30)
        s=pk*_eoc(u/tp) if u<tp else pk+(1-pk)*_eios((u-tp)/(ts-tp))
        return s,clamp(u/0.07),0.0
    if kind=="slam": return 1.7-0.7*_eoc(u/0.5),clamp(u/0.10),0.0
    if kind=="grow": return _eoc(u/0.5),clamp(u/0.15),0.0
    if kind=="slide": return 0.9+0.1*_eoc(u/0.5),clamp(u/0.15),1-_eoc(u/0.5)
    raise ValueError(kind)
def exit_env(kind,u):
    """u = seconds since t1 -> (scale, alpha, frac_into)"""
    if u<=0: return 1.0,1.0,0.0
    d=EXIT[kind]; v=clamp(u/d) if d>0 else 1.0
    if kind=="shrink": return 1-_eic(v),1.0-clamp((v-0.6)/0.4),0.0
    if kind=="fly": return 1+0.9*v*v,1-v*v,0.0
    if kind=="fade": return 1-0.08*v,1-_eios(v),0.0
    if kind=="into": return 1-0.75*_eic(v),1-clamp((v-0.5)/0.5),_eios(v)
    return 1.0,(0.0 if v>=1 else 1.0),0.0
class _Motion(Actor):
    """mixin: enter/exit envelopes, screen offset from a geo anchor (moves with the camera), idle bob."""
    def _mset(s,enter="pop",exit="shrink",off=(0,0),bob=2.0,rot=1.0,slide=(0,60),into=(0,0),peak=None,word=None,beat_end=None,role="prop"):
        s.enter=enter; s.exit=exit; s.off=off; s.bob=bob; s.rot=rot; s.slide=slide; s.into=into; s.peak=peak
        s.word=word; s.beat_end_r=beat_end; s.role=role
    def bind(s,tl):
        super().bind(tl); s.beat_end=gt.T(s.beat_end_r,tl) if s.beat_end_r is not None else s.t1
        s.word_t=tl.w(*s.word) if s.word else None
    def life(s,t,*a,**k): return 1.0 if s.t0<=t<=s.t1+EXIT[s.exit] else 0.0
    def env(s,view,t):
        """-> None (invisible) or (x,y,scale,alpha,rot_deg)"""
        if t<s.t0 or t>s.t1+EXIT[s.exit]: return None
        u=t-s.t0; sc,al,fo=enter_env(s.enter,u,s.peak); xs,xa,fi=exit_env(s.exit,t-s.t1)
        x,y=_pos(s.pos,view,t); x+=s.off[0]; y+=s.off[1]
        if s.enter=="slide": x+=s.slide[0]*fo; y+=s.slide[1]*fo
        if s.exit=="into": x+=s.into[0]*fi; y+=s.into[1]*fi
        idle=clamp((u-ENTER[s.enter])/0.6)
        y+=math.sin(u*2*math.pi/2.6)*s.bob*idle; r=math.sin(u*2*math.pi/3.1+0.7)*s.rot*idle
        a=al*xa
        if a<=0.004 or sc*xs<=0.01: return None
        return x,y,sc*xs,a,r
class Prop(_Motion):
    """3D PNG prop (K.ICONS name: 'hw:' Higgsfield web set, 'lib:' Fluent/3dicons), size = longest side px"""
    z=18
    def __init__(s,t0,t1,name,pos,size=300,shadow_a=0.42,**kw):
        mk={k:kw.pop(k) for k in list(kw) if k in("enter","exit","off","bob","rot","slide","into","peak","word","beat_end","role")}
        super().__init__(t0,t1,**kw); s.name=name; s.pos=pos; s.size=size; s.shadow_a=shadow_a; s._mset(**mk)
    def draw(s,cv,view,t):
        e=s.env(view,t)
        if e is None: return
        x,y,k,al,r=e; cv.save(); cv.translate(x,y); cv.rotate(r); cv.scale(k,k); K.ICONS[s.name](cv,s.size/2,t-s.t0,al,shadow_a=s.shadow_a); cv.restore()
class Badge(_Motion):
    """white-disc badge (110-160 px) with a glyph, optional pin tail; GGT pop"""
    z=24
    def __init__(s,t0,t1,pos,glyph="N",col=(30,170,90),size=130,tail=True,disc=(255,255,255),sound="popb",img=None,**kw):
        mk={k:kw.pop(k) for k in list(kw) if k in("enter","exit","off","bob","rot","slide","into","peak","word","beat_end","role")}
        mk.setdefault("bob",0.0); mk.setdefault("rot",0.0); mk.setdefault("role","badge")
        super().__init__(t0,t1,**kw); s.pos=pos; s.glyph=glyph; s.col=col; s.size=size; s.tail=tail; s.disc=disc; s.sound=sound; s.img=img; s._mset(**mk)
    def draw(s,cv,view,t):
        e=s.env(view,t)
        if e is None: return
        x,y,k,al,_=e; r=s.size/2
        cv.save(); cv.translate(x,y-(r*1.35 if s.tail else 0)); cv.scale(k,k)      # tail tip sits on the geo point
        p=skia.Path(); p.addCircle(0,0,r)
        if s.tail: p.addPath(R.poly([(-r*0.32,r*0.82),(r*0.32,r*0.82),(0,r*1.35)],True))
        p.setFillType(skia.PathFillType.kWinding); K2._shadow(cv,p,al,3,6,9,0.5)
        cv.drawPath(p,R.P(s.disc,al)); cv.drawCircle(0,0,r*0.94,R.P((0,0,0),0.08*al,stroke=2))
        if s.img is not None:
            iw,ih=s.img.width(),s.img.height(); sc=(r*1.25)/max(iw,ih)
            cv.drawImageRect(s.img,skia.Rect.MakeXYWH(-iw*sc/2,-ih*sc/2,iw*sc,ih*sc),SAMP,skia.Paint(Alphaf=al,AntiAlias=True))
        elif s.glyph in K2.GLYPH: K2.GLYPH[s.glyph](cv,r,s.col,al)
        else: K2._g_letter(cv,r,s.col,al,s.glyph)
        cv.drawCircle(-r*0.25,-r*0.35,r*0.5,R.P((255,255,255),0.14*al,blur=r*0.3))
        cv.restore()
    def sfx(s): return [(s.t0,s.sound,-27)] if s.sound else []
class Pill(_Motion):
    z=30
    def __init__(s,t0,t1,txt,pos,bg=(255,214,40),fg=(20,22,28),size=42,**kw):
        mk={k:kw.pop(k) for k in list(kw) if k in("enter","exit","off","bob","rot","slide","into","peak","word","beat_end","role")}
        mk.setdefault("bob",0.0); mk.setdefault("rot",0.0); mk.setdefault("role","label"); mk.setdefault("exit","fade")
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.bg=bg; s.fg=fg; s.size=size; s._mset(**mk)
    def draw(s,cv,view,t):
        e=s.env(view,t)
        if e is None: return
        x,y,k,al,_=e
        f=skia.Font(K._tf("Roboto",800),s.size); f.setSubpixel(True); w=f.measureText(s.txt); h=s.size*1.45; pw=w+s.size*1.1
        cv.save(); cv.translate(x,y); cv.scale(k,k)
        rr=skia.RRect.MakeRectXY(skia.Rect(-pw/2,-h/2,pw/2,h/2),h/2,h/2); p=skia.Path(); p.addRRect(rr); K2._shadow(cv,p,al,3,6,10,0.45)
        cv.drawRRect(rr,R.P(s.bg,al)); cv.drawRRect(rr,R.P((255,255,255),0.9*al,stroke=3))
        cv.drawString(s.txt,-w/2,s.size*0.36,f,R.P(s.fg,al)); cv.restore()
    def sfx(s): return [(s.t0,"popb",-28)]
class BigNum(_Motion):
    """heavy white sans count-up (120-200 px), txt = str or fn(t)"""
    z=31
    def __init__(s,t0,t1,txt,pos,size=180,col=(255,255,255),sub=None,**kw):
        mk={k:kw.pop(k) for k in list(kw) if k in("enter","exit","off","bob","rot","slide","into","peak","word","beat_end","role")}
        mk.setdefault("bob",0.0); mk.setdefault("rot",0.0); mk.setdefault("role","number"); mk.setdefault("enter","slam"); mk.setdefault("exit","fade")
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.size=size; s.col=col; s._mset(**mk)
    def draw(s,cv,view,t):
        e=s.env(view,t)
        if e is None: return
        x,y,k,al,_=e; txt=s.txt(t) if callable(s.txt) else s.txt
        f=skia.Font(K._tf("Roboto",900),s.size); f.setSubpixel(True); w=f.measureText(txt)
        cv.save(); cv.translate(x,y); cv.scale(k,k)
        cv.drawString(txt,-w/2+3,s.size*0.36+6,f,R.P((0,0,0),0.55*al,blur=10))
        pp=R.P((10,12,18),0.9*al,stroke=s.size*0.06); pp.setStrokeJoin(skia.Paint.kRound_Join); cv.drawString(txt,-w/2,s.size*0.36,f,pp)
        cv.drawString(txt,-w/2,s.size*0.36,f,R.P(s.col,al)); cv.restore()
class NoSign(_Motion):
    z=27
    def __init__(s,t0,t1,pos,size=300,col=(232,30,40),sound="stamp",**kw):
        mk={k:kw.pop(k) for k in list(kw) if k in("enter","exit","off","bob","rot","slide","into","peak","word","beat_end","role")}
        mk.setdefault("enter","pop2"); mk.setdefault("bob",0.0); mk.setdefault("rot",0.0); mk.setdefault("role","badge")
        super().__init__(t0,t1,**kw); s.pos=pos; s.size=size; s.col=col; s.sound=sound; s._mset(**mk)
    def draw(s,cv,view,t):
        e=s.env(view,t)
        if e is None: return
        x,y,k,al,_=e; r=s.size/2; wd=r*0.17
        cv.save(); cv.translate(x,y); cv.scale(k,k)
        ring=skia.Path(); ring.addCircle(0,0,r-wd/2)
        cv.drawPath(ring,R.P(s.col,0.5*al,stroke=wd*2.0,blur=r*0.15))
        cv.drawPath(ring,R.P((255,255,255),al,stroke=wd+8)); cv.drawPath(ring,R.P(s.col,al,stroke=wd))
        a=math.radians(45); dx,dy=math.cos(a)*(r-wd),math.sin(a)*(r-wd)
        sl=skia.Path(); sl.moveTo(-dx,-dy); sl.lineTo(dx,dy)
        cv.drawPath(sl,R.P((255,255,255),al,stroke=wd+8)); cv.drawPath(sl,R.P(s.col,al,stroke=wd)); cv.restore()
    def sfx(s): return [(s.t0,s.sound,-25)] if s.sound else []
class FlagBadge(_Motion):
    z=25
    def __init__(s,t0,t1,pos,flagimg,size=140,ring_col=(255,255,255),rings=3,maxr=2.0,period=1.3,crop=None,sound="popb",**kw):
        mk={k:kw.pop(k) for k in list(kw) if k in("enter","exit","off","bob","rot","slide","into","peak","word","beat_end","role")}
        mk.setdefault("bob",0.0); mk.setdefault("rot",0.0); mk.setdefault("role","badge")
        super().__init__(t0,t1,**kw); s.pos=pos; s.img=flagimg; s.size=size; s.rc=ring_col; s.n=rings; s.maxr=maxr; s.per=period; s.crop=crop; s.sound=sound; s._mset(**mk)
    def draw(s,cv,view,t):
        e=s.env(view,t)
        if e is None: return
        x,y,k,al,_=e; r=s.size/2
        cv.save(); cv.translate(x,y)
        ra=al*clamp((t-s.t0-0.15)/0.3)
        for i in range(s.n):
            u=((t-s.t0)/s.per+i/s.n)%1.0; rr=r*k*(1+(s.maxr-1)*gt.eo(u)); a=(1-u)**1.6*ra
            cv.drawCircle(0,0,rr,R.P(s.rc,0.5*a,stroke=9,blur=8)); cv.drawCircle(0,0,rr,R.P(s.rc,0.85*a,stroke=3))
        cv.scale(k,k)
        c=skia.Path(); c.addCircle(0,0,r); K2._shadow(cv,c,al,3,7,10,0.5)
        cv.save(); cv.clipPath(c,doAntiAlias=True)
        iw,ih=s.img.width(),s.img.height(); cr=s.crop or (0.5,0.5,0.62); side=ih*cr[2]
        cv.drawImageRect(s.img,skia.Rect.MakeXYWH(iw*cr[0]-side/2,ih*cr[1]-side/2,side,side),skia.Rect(-r,-r,r,r),SAMP,skia.Paint(Alphaf=al))
        cv.drawCircle(-r*0.3,-r*0.4,r*0.6,R.P((255,255,255),0.16*al,blur=r*0.35)); cv.restore()
        cv.drawCircle(0,0,r,R.P((255,255,255),al,stroke=max(5,r*0.09))); cv.restore()
    def sfx(s): return [(s.t0,s.sound,-27)] if s.sound else []
# ================================================================ smooth camera
def _bump(u,rise=0.4):
    """asymmetric polynomial velocity bump on [0,1], unit area: 280 u^3 (1-u)^4 (peak at u=3/7=0.43, GGT rise median 0.37-0.44);
    zero value, slope and curvature at both ends -> no acceleration step, no jerk spike at the move boundaries"""
    u=np.clip(u,0,1); return 280*u**3*(1-u)**4
class EaseCam:
    """one continuous camera through views (mview tuples). segs=[(ta,tb,view_b,kind)] contiguous in time, kind 'move' | 'drift'.
    Path inside a segment = M.lerpview (zoom about the fixed point). Progress along the segment follows a cubic Hermite in the
    path metric (|d ln s| + pan in frame widths) with continuous boundary speeds: at a boundary the speed is the adjacent drift
    speed when the direction continues, 0 when it reverses (the camera eases to a turn, never jumps); 'move' segments add an
    asymmetric minimum-jerk bump (peak at rise=0.42 of the move, GGT median 0.37-0.44). Loops (last boundary = first)."""
    def __init__(s,v0,segs,loop=True,rise=0.42):
        s.v0=v0; s.segs=segs; s.loop=loop; s.rise=rise
    def bind(s,tl):
        V=[s.v0]; s.S=[]
        for ta,tb,vb,kind in s.segs:
            ta=gt.T(ta,tl); tb=gt.T(tb,tl); va=V[-1]; V.append(vb)
            dz=math.log(vb[2]/va[2]); dp=math.hypot(vb[0]-va[0],vb[1]-va[1])*min(va[2],vb[2])/W
            d=abs(dz)+dp; dirv=np.array([dz,(vb[0]-va[0])*min(va[2],vb[2])/W,(vb[1]-va[1])*min(va[2],vb[2])/W]); dirv=dirv/(np.linalg.norm(dirv)+1e-12)
            s.S.append(dict(ta=ta,tb=tb,va=va,vb=vb,d=max(d,1e-6),kind=kind,dir=dirv))
        for a,b in zip(s.S,s.S[1:]): assert abs(a["tb"]-b["ta"])<1e-6,(a["tb"],b["ta"])
        n=len(s.S); s.TOT=s.S[-1]["tb"]
        sp=lambda g:g["d"]/(g["tb"]-g["ta"])
        def bspeed(a,b):
            if float(a["dir"]@b["dir"])<0.2: return 0.0                     # reversal / sharp turn: ease through zero
            cand=[sp(g) for g in (a,b) if g["kind"]=="drift"]
            return min(cand) if cand else 0.6*min(sp(a),sp(b))
        for i,g in enumerate(s.S):
            pa=s.S[i-1] if (i>0 or s.loop) else None; nx=s.S[(i+1)%n] if (i<n-1 or s.loop) else None
            g["v0"]=bspeed(pa,g) if pa is not None else 0.0; g["v1"]=bspeed(g,nx) if nx is not None else 0.0
            dur=g["tb"]-g["ta"]
            if g["kind"]=="move":
                base=min(g["d"],(g["v0"]+g["v1"])/2*dur); g["hb"]=base; g["amp"]=g["d"]-base
            else: g["hb"]=g["d"]; g["amp"]=0.0
    def _D(s,g,u):
        dur=g["tb"]-g["ta"]; a0=g["v0"]*dur; a1=g["v1"]*dur; hb=g["hb"]
        h=(-2*u**3+3*u**2)*hb+(u**3-2*u**2+u)*a0+(u**3-u**2)*a1
        if g["amp"]>0 and u>0:
            h+=g["amp"]*(70*u**4-224*u**5+280*u**6-160*u**7+35*u**8)
        return h
    def prog(s,t):
        t=clamp(t,0,s.TOT)
        for g in s.S:
            if t<=g["tb"]+1e-9:
                u=clamp((t-g["ta"])/(g["tb"]-g["ta"])); return g,clamp(s._D(g,u)/g["d"])
        return s.S[-1],1.0
    def view(s,t):
        g,p=s.prog(t); return M.lerpview(g["va"],g["vb"],p)
    def style(s,t): return [("sat",1.0)]
    def cuts(s): return []
