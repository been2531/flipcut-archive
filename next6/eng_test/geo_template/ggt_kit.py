"""ggt_kit — opt-in GeoGlobeTales replication kit for gt.py (research1021/replica).
Nothing here changes existing episodes: import it and use the new pieces explicitly.
  KeyCam      dense camera keys per shot (t,lon,lat,scale) with hard CUTS between shots, PCHIP-smooth inside a shot
  style "ggt" GGT history-map base: grey-teal sea + flat tan land + paper grain + faint scratches (gt.BASE.styles)
  set_captions(style)  GGT caption: Roboto Medium, white, small, x-centre 0.713H; '*' prefix = italic (character speech)
  Terr        flat-coloured territory with thin black outline, colour keyframes, optional flag texture, instant/fade/wipe in
  SerifText   black old-style serif map label (IM Fell), rotation, optional leader line, letter-pop
  FlagChar    flag rectangle 'character' (white rim, shadow, wave) with optional googly eyes/mouth, string arms, pole, path keys
  Face        googly eyes + open mouth placed on the map
  YearText    big dark serif year that scales/moves by keyframes
  GStamp      grunge red rectangle stamp that slams from huge to final size
  DashMeasure dashed white line between two geo points with rotated distance label (mi + km)
  OpenRing    yellow open ring drawing on around a point
  BigTag      big white bold label with a curved thin leader arrow (e.g. 'Region of France')
  Icon        vector props: columbus, galleon, temple_x, gold_x, jungle, mosquito, hand, passport, euro, baguette,
              dust, reserved, caravel
"""
import math,numpy as np,skia
import gt, props as R
from gt import M,W,H,Actor,_pos,T,clamp,spring,eo,eio,merc_path,rings_of,view_matrix,SAMP,scr
FONTS="/usr/share/fonts/truetype/sand-box/google"
_TF_CACHE={}
def _tf(fam,wt=400,italic=False):
    k=(fam,wt,italic)
    if k not in _TF_CACHE: _TF_CACHE[k]=_tf_load(fam,wt,italic)
    return _TF_CACHE[k]
def _tf_load(fam,wt=400,italic=False):
    return skia.FontMgr().matchFamilyStyle(fam,skia.FontStyle(wt,5,skia.FontStyle.kItalic_Slant if italic else skia.FontStyle.kUpright_Slant)) or M.TF_CAP
TF_LABEL=None
TF_FELL=skia.Typeface.MakeFromFile(f"{FONTS}/IM Fell English SC/IMFellEnglishSC-Regular.ttf") or gt.TF_SERIF
TF_FELLC=skia.Typeface.MakeFromFile(f"{FONTS}/IM Fell French Canon/IMFeFCrm28P.ttf") or TF_FELL
import os
if not os.path.exists(f"{FONTS}/IM Fell French Canon/IMFeFCrm28P.ttf"):
    import glob as _g; _c=_g.glob(f"{FONTS}/IM Fell French Canon/*Regular*.ttf")+_g.glob(f"{FONTS}/IM Fell French Canon/*.ttf")
    if _c: TF_FELLC=skia.Typeface.MakeFromFile(_c[0])
# ================================================================ camera
def _pchip(x,y,xq):
    x=np.asarray(x,float); y=np.asarray(y,float)
    if len(x)==1: return np.full_like(np.asarray(xq,float),y[0])
    h=np.diff(x); d=np.diff(y)/h; m=np.zeros_like(y)
    m[0]=d[0]; m[-1]=d[-1]
    for i in range(1,len(x)-1):
        if d[i-1]*d[i]<=0: m[i]=0
        else: w1=2*h[i]+h[i-1]; w2=h[i]+2*h[i-1]; m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    xq=np.clip(xq,x[0],x[-1]); i=np.clip(np.searchsorted(x,xq)-1,0,len(x)-2); t=(xq-x[i])/h[i]
    h00=2*t**3-3*t**2+1; h10=t**3-2*t**2+t; h01=-2*t**3+3*t**2; h11=t**3-t**2
    return h00*y[i]+h10*h[i]*m[i]+h01*y[i+1]+h11*h[i]*m[i+1]
class KeyCam:
    """shots=[dict(t0=, style='sat'|'ggt'|..., keys=[(t,lon,lat,scale),...], drift=0.0)] ; a new shot = hard cut.
    Inside a shot the view follows a monotone cubic through the keys (log-scale zoom); 'ease' keys [(t0,t1)] can be
    given per shot to force ease-in-out holds. Works with gt.Episode (bind/view/style)."""
    def __init__(s,shots): s.shots=sorted(shots,key=lambda q:q["t0"])
    def bind(s,tl):
        s.TOT=tl.total
        for sh in s.shots:
            ks=sorted(sh["keys"]); sh["_t"]=np.array([k[0] for k in ks])
            v=[M.mview(k[1],k[2],k[3]) for k in ks]
            sh["_x"]=np.array([a[0] for a in v]); sh["_y"]=np.array([a[1] for a in v]); sh["_s"]=np.log([a[2] for a in v])
    def shot(s,t):
        cur=s.shots[0]
        for sh in s.shots:
            if t>=sh["t0"]-1e-6: cur=sh
        return cur
    def view(s,t):
        sh=s.shot(t); tt=np.array([t])
        x=float(_pchip(sh["_t"],sh["_x"],tt)[0]); y=float(_pchip(sh["_t"],sh["_y"],tt)[0]); ls=float(_pchip(sh["_t"],sh["_s"],tt)[0])
        dr=sh.get("drift",0.0)*(t-sh["t0"]); return (x,y,math.exp(ls+dr))
    def style(s,t): return [(s.shot(t)["style"],1.0)]
    def cuts(s): return [sh["t0"] for sh in s.shots[1:]]
# ================================================================ GGT history base style
GGT_SEA=(109,130,128); GGT_LAND=(173,150,130)
class _GGTBase:
    def __init__(s): s._land=None; s._tex=None
    def land(s):
        if s._land is None:
            p=skia.Path(); p.setFillType(skia.PathFillType.kWinding)
            for c in M.COUNTRIES:
                if c["iso"]=="ATA": continue
                p.addPath(gt.merc_path(c["rings"],minarea=0.0005))
            s._land=p
        return s._land
    def tex(s):
        if s._tex is None:
            from PIL import Image,ImageFilter
            rg=np.random.default_rng(11); w,h=W//2,H//2
            fine=np.asarray(Image.fromarray((rg.random((h,w))*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))).astype(np.float32)/255
            mid=np.asarray(Image.fromarray((rg.random((h//6,w//6))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)/255
            low=np.asarray(Image.fromarray((rg.random((h//40,w//40))*255).astype(np.uint8)).resize((w,h),Image.BICUBIC)).astype(np.float32)/255
            v=0.5+0.30*(fine-0.5)+0.16*(mid-0.5)+0.12*(low-0.5)
            img=np.dstack([(np.clip(v,0,1)*255).astype(np.uint8)]*3+[np.full((h,w),255,np.uint8)])
            s._tex=skia.Image.fromarray(img,colorType=skia.kRGBA_8888_ColorType)
            rg=np.random.default_rng(4); s._scr=[(rg.random()*W,rg.random()*H,rg.uniform(-0.5,0.5)+(math.pi/2 if rg.random()<0.5 else 0.35),rg.uniform(300,1200),rg.uniform(0.05,0.12)) for _ in range(9)]
        return s._tex
    def draw(s,cv,view,t,sea=GGT_SEA,land=GGT_LAND):
        cv.drawColor(R.C(sea)); p=skia.Path(s.land()); p.transform(view_matrix(view))
        cv.drawPath(p,R.P(R.shade(land,0.80),0.55,stroke=2.0)); cv.drawPath(p,R.P(land))
        pp=skia.Paint(BlendMode=skia.BlendMode.kOverlay); pp.setAlphaf(0.30); cv.drawImageRect(s.tex(),skia.Rect(0,0,W,H),SAMP,pp)
        for x,y,a,L,al in s._scr:
            cv.drawLine(x,y,x+math.cos(a)*L,y+math.sin(a)*L,R.P((230,236,232),al*0.6,stroke=1.6))
GGTB=_GGTBase()
if not hasattr(gt.Base,"styles"): gt.Base.styles={}
gt.Base.styles["ggt"]=lambda cv,view,t: GGTB.draw(cv,view,t)
# ================================================================ captions
CAP=dict(size=50,yc=0.713,wt=500,shadow=0.30,col=(236,236,236))   # 2026-10-22 measured on 5 GGT top Shorts (research1021/captions): Roboto Medium ~50 px @1080 (cap 1.85%H, x-height 1.37%H), centre 0.713H, off-white, no stroke, shadow barely visible
def ggt_caption(cv,txt,alpha=1.0,k=1.0):
    if not txt or alpha<=0.01: return
    it=txt.startswith("*"); txt=txt.lstrip("*")
    f=skia.Font(_tf("Roboto",CAP["wt"],it),CAP["size"]); f.setSubpixel(True); w=f.measureText(txt)
    y=H*CAP["yc"]+CAP["size"]*0.36; a=min(1.0,alpha*2)
    bl=skia.TextBlob.MakeFromString(txt,f)
    cv.drawTextBlob(bl,W/2-w/2+1,y+2,R.P((0,0,0),CAP["shadow"]*a,blur=3))
    cv.drawTextBlob(bl,W/2-w/2,y,R.P(CAP.get("col",(255,255,255)),a))
def set_captions(style="ggt",**kw):
    """kw override CAP (size, yc, wt, shadow) — e.g. set_captions('ggt', size=46)"""
    CAP.update(kw)
    if style=="ggt": M.caption=ggt_caption
# ================================================================ actors
def _keys(v,t,tl,default):
    if v is None: return default
    if callable(v): return v(t)
    if isinstance(v,list):
        ks=[(T(a,tl),b) for a,b in v]
        if t<=ks[0][0]: return ks[0][1]
        if t>=ks[-1][0]: return ks[-1][1]
        for (a,va),(b,vb) in zip(ks,ks[1:]):
            if t<b:
                u=eio((t-a)/max(1e-6,b-a))
                if isinstance(va,tuple): return tuple(x+(y-x)*u for x,y in zip(va,vb))
                return va+(vb-va)*u
    return v
class Terr(Actor):
    """flat territory fill + thin dark outline (GGT history map). col may be colour keyframes [(t,(r,g,b))].
    appear: 'cut' (instant) | 'fade' | 'wipe' (radial from fill_from (0..1,0..1) of bbox over dur). tex: skia image (flag)."""
    z=3
    def __init__(s,t0,t1,shape,col=(40,110,10),outline=(22,20,18),ow=2.6,appear="cut",dur=0.35,tex=None,fill_from=None,minarea=0.002,**kw):
        super().__init__(t0,t1,**kw); s.path=merc_path(rings_of(shape),minarea=minarea); s.col=col; s.outline=outline; s.ow=ow; s.appear=appear; s.dur=dur; s.tex=tex; s.ff=fill_from
    def draw(s,cv,view,t):
        if t<s.t0 or t>s.t1+0.12: return
        al=1.0 if s.appear!="fade" else clamp((t-s.t0)/s.dur)
        al*=clamp((s.t1+0.12-t)/0.12) if t>s.t1 else 1.0
        p=skia.Path(s.path); p.transform(view_matrix(view)); b=p.computeTightBounds()
        if b.right()<-50 or b.left()>W+50 or b.bottom()<-50 or b.top()>H+50: return
        col=_keys(s.col,t,s.tl,s.col) if isinstance(s.col,list) else s.col
        cv.save()
        if s.appear=="wipe" and t<s.t0+s.dur:
            ff=s.ff or (0.5,0.5); cx,cy=b.left()+ff[0]*b.width(),b.top()+ff[1]*b.height(); rr=math.hypot(b.width(),b.height())*eo((t-s.t0)/s.dur)
            c=skia.Path(); c.addCircle(cx,cy,max(1,rr)); cv.clipPath(c,doAntiAlias=True)
        if s.tex is not None:
            cv.save(); cv.clipPath(p,doAntiAlias=True); fw,fh=s.tex.width(),s.tex.height(); pp=skia.Paint(); pp.setAlphaf(al); cv.drawImageRect(s.tex,skia.Rect(0,0,fw,fh),b,SAMP,pp); cv.restore()
        else: cv.drawPath(p,R.P(col,al))
        if s.ow: cv.drawPath(p,R.P(s.outline,0.9*al,stroke=s.ow))
        cv.restore()
SERIF=dict(tf=None,sx=1.0,year_tf=None,year_sx=1.0)
def set_serif(path=None,sx=1.0,year_path=None,year_sx=1.0):
    """opt-in: map-lettering face + horizontal condense (fontfit.py picks them by ink-IoU vs the reference)"""
    SERIF.update(tf=skia.Typeface.MakeFromFile(path) if path else None,sx=sx,year_tf=skia.Typeface.MakeFromFile(year_path) if year_path else None,year_sx=year_sx)
class SerifText(Actor):
    """GGT parchment label: black old-style serif caps; size px, rot deg, lines split by '\\n';
    leader=(lon,lat) draws a thin line from the text to that point. pop: letters scale in."""
    z=14
    def __init__(s,t0,t1,txt,pos,size=60,rot=0,col=(18,16,14),leader=None,tf=None,pop=True,track=0.02,scale_ref=None,scale_pow=0.8,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.size0=size; s.rot=rot; s.col=col; s.leader=leader; s.tf=tf or SERIF["tf"] or TF_FELL; s.sx=kw.get("sx",SERIF["sx"] if not tf else 1.0); s.pop=pop; s.track=track; s.sref=scale_ref; s.spow=scale_pow
    def draw(s,cv,view,t):
        al=s.life(t,0.08)*s.kout(t,0.15)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=16,z=0.5),0,1.2) if s.pop else 1.0
        ox,oy=s.kw.get("off",(0,0)); x+=ox; y+=oy                         # opt-in screen-px offset (auto placement)
        s.size=s.size0*((view[2]/s.sref)**s.spow if s.sref else 1.0)      # scale_ref: label is printed on the map and zooms with it
        if s.leader:
            lx,ly=_pos(s.leader,view,t); cv.drawLine(x,y+s.size*0.25,lx,ly,R.P(s.col,0.85*al,stroke=2))
        f=skia.Font(s.tf,s.size); f.setSubpixel(True); f.setScaleX(s.sx); ls=s.txt.split("\n")
        cv.save(); cv.translate(x,y); cv.rotate(s.rot); cv.scale(k,k)
        for j,l in enumerate(ls):
            w=f.measureText(l); yy=(j-(len(ls)-1)/2)*s.size*0.95+s.size*0.35
            cv.drawString(l,-w/2,yy,f,R.P(s.col,al))
        cv.restore()
_FLAGS={}
def flag(name):
    if name not in _FLAGS: _FLAGS[name]=M.load_flag(name)
    return _FLAGS[name]
def _flag_rect(cv,img,w,h,t,al,rim=True,wave=0.10):
    """waving flag rectangle centred at 0,0"""
    n=10; pp=skia.Paint(); pp.setAlphaf(al); fw,fh=img.width(),img.height()
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2+4,-h/2+7,w/2+4,h/2+7),3,3),R.P((0,0,0),0.35*al,blur=5))
    if rim: cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2-4,-h/2-4,w/2+4,h/2+4),4,4),R.P((255,255,255),al))
    for i in range(n):           # vertical strips, each shifted by a sine -> cloth wave
        u0=i/n; u1=(i+1)/n; dy=math.sin(t*5.0+u0*5.5)*h*wave*0.25*u0
        src=skia.Rect(u0*fw,0,u1*fw+1,fh); dst=skia.Rect(-w/2+u0*w,-h/2+dy,-w/2+u1*w+0.6,h/2+dy)
        cv.drawImageRect(img,src,dst,SAMP,pp)
        sh=0.10*math.sin(t*5.0+u0*5.5+1.2); cv.drawRect(dst,R.P((255,255,255) if sh>0 else (0,0,0),abs(sh)*al))
def googly(cv,x,y,r,al,look=(0.15,0.1)):
    for sx in(-1,1):
        cx=x+sx*r*1.05
        cv.drawOval(skia.Rect(cx-r,y-r*1.25,cx+r,y+r*1.25),R.P((255,255,255),al)); cv.drawOval(skia.Rect(cx-r,y-r*1.25,cx+r,y+r*1.25),R.P((10,10,10),al,stroke=max(2,r*0.16)))
        cv.drawCircle(cx+look[0]*r,y+look[1]*r,r*0.48,R.P((12,12,12),al)); cv.drawCircle(cx+look[0]*r-r*0.15,y+look[1]*r-r*0.18,r*0.14,R.P((255,255,255),al))
class FlagChar(Actor):
    """flag 'character': waving flag with white rim + shadow. face None|'eyes'|'sad'|'shout'; arms=True string arms;
    pole=True small pole (flag pin). pos geo/screen/keys. bob=px vertical bob. size = flag width px."""
    z=16
    def __init__(s,t0,t1,flagname,pos,size=120,face=None,arms=False,pole=False,bob=4,rot=0,sound="popb",**kw):
        super().__init__(t0,t1,**kw); s.img=flag(flagname); s.flagname=flagname.replace('Flag_of_','').replace('the_',''); s.pos=pos; s.size=size; s.face=face; s.arms=arms; s.pole=pole; s.bob=bob; s.rot=rot; s.sound=sound
    def draw(s,cv,view,t):
        al=s.life(t,0.06)*s.kout(t,0.15)
        if al<=0: return
        pos=s.pos
        if isinstance(pos,list): pos=[(T(a,s.tl),*b) for a,*b in pos]
        x,y=_pos(pos,view,t); k=clamp(spring(t-s.t0,k=15,z=0.45),0,1.25); tt=t-s.t0
        w=s.size; h=w*s.img.height()/s.img.width(); y+=math.sin(tt*3.1)*s.bob
        cv.save(); cv.translate(x,y); cv.rotate(_keys(s.rot,t,s.tl,0) if isinstance(s.rot,list) else s.rot+math.sin(tt*2.3)*2); cv.scale(k,k)
        if s.pole:
            cv.drawLine(-w/2,-h/2-4,-w/2,h*1.6,R.P((60,45,30),al,stroke=max(3,w*0.05))); cv.translate(w*0.0,0)
        if s.arms:
            for sg in(-1,1):
                p=skia.Path(); p.moveTo(sg*w/2,h*0.05); p.cubicTo(sg*w*0.75,h*0.1,sg*w*0.72,h*0.5+math.sin(tt*6+sg)*h*0.1,sg*w*0.62,h*0.55)
                cv.drawPath(p,R.P((15,15,15),al,stroke=max(2.5,w*0.025)))
        _flag_rect(cv,s.img,w,h,tt,al)
        if s.face:
            r=h*0.17; googly(cv,0,-h*0.04,r,al,look=(0.2*math.sin(tt*1.7),0.15))
            if s.kw.get("brows") or s.face=="angry":             # opt-in: angry brows (GGT 'reserved' / battle flags)
                for sg in(-1,1):
                    cx=sg*r*1.05; cv.drawLine(cx-sg*r*0.95,-h*0.04-r*1.55,cx+sg*r*0.75,-h*0.04-r*1.15,R.P((12,12,12),al,stroke=max(2.5,r*0.32)))
            if s.face=="sad":
                p=skia.Path(); p.moveTo(-r*0.8,h*0.30); p.quadTo(0,h*0.18,r*0.8,h*0.30); cv.drawPath(p,R.P((15,15,15),al,stroke=max(2,r*0.25)))
            elif s.face=="shout": cv.drawOval(skia.Rect(-r*0.5,h*0.17,r*0.5,h*0.38),R.P((20,10,10),al))
            elif s.face=="talk":
                m=0.5+0.5*abs(math.sin(tt*9)); cv.drawOval(skia.Rect(-r*0.45,h*0.16,r*0.45,h*(0.18+0.16*m)),R.P((25,12,12),al)); cv.drawOval(skia.Rect(-r*0.45,h*0.16,r*0.45,h*(0.18+0.16*m)),R.P((255,255,255),al,stroke=2))
        if s.kw.get("hat")=="party": party_hat(cv,w*0.02,-h/2-2,w*0.30,al,tt)
        cv.restore()
    def sfx(s): return [(s.t0,s.sound,-28)] if s.sound else []
def party_hat(cv,x,y,w,al,t=0):
    """striped cone party hat sitting at (x,y) (base centre), width w"""
    h=w*1.35; cv.save(); cv.translate(x,y); cv.rotate(8+3*math.sin(t*3))
    p=R.poly([(-w/2,0),(w/2,0),(0,-h)]); cv.drawPath(p,R.P((70,140,220),al))
    cv.save(); cv.clipPath(p,doAntiAlias=True)
    for i in range(-3,6): cv.drawLine(-w,-i*h*0.22,w,-i*h*0.22-h*0.35,R.P((250,214,60),al,stroke=w*0.13))
    cv.restore(); cv.drawPath(p,R.P((25,40,80),al,stroke=2)); cv.drawCircle(0,-h,w*0.13,R.P((250,214,60),al)); cv.drawCircle(0,-h,w*0.13,R.P((25,40,80),al,stroke=1.5)); cv.restore()
class Face(Actor):
    """googly eyes + open pink mouth on the map (e.g. Europe shouting)"""
    z=17
    def __init__(s,t0,t1,pos,size=70,mouth=True,**kw): super().__init__(t0,t1,**kw); s.pos=pos; s.size=size; s.mouth=mouth
    def draw(s,cv,view,t):
        al=s.life(t,0.05)*s.kout(t,0.12)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=clamp(spring(t-s.t0,k=16,z=0.4),0,1.25); r=s.size*0.5; tt=t-s.t0
        cv.save(); cv.translate(x,y); cv.scale(k,k); googly(cv,0,0,r,al,look=(0.25*math.sin(tt*2),0.2))
        if s.mouth:
            m=0.7+0.3*abs(math.sin(tt*7)); cv.drawOval(skia.Rect(-r*0.55,r*1.45,r*0.55,r*(1.45+1.5*m)),R.P((30,10,30),al))
            cv.drawOval(skia.Rect(-r*0.45,r*(1.45+0.5*m),r*0.45,r*(1.45+1.45*m)),R.P((232,40,150),al))
        cv.restore()
    def sfx(s): return [(s.t0,"boop",-27)]
class YearText(Actor):
    """big dark serif text with keyframed pos [('scr',t,x,y)...] / size [(t,px)] / alpha [(t,a)]"""
    z=40; layer="screen"
    def __init__(s,t0,t1,txt,pos,size,alpha=None,col=(28,26,24),tf=None,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.size=size; s.alpha=alpha; s.col=col; s.tf=tf or SERIF["year_tf"] or TF_FELLC; s.sx=SERIF["year_sx"] if not tf else 1.0
    def draw(s,cv,view,t):
        if t<s.t0 or t>s.t1: return
        pos=s.pos
        if isinstance(pos,list): pos=[(T(a,s.tl),*b) for a,*b in pos]
        x,y=_pos(pos,view,t); sz=_keys(s.size,t,s.tl,120); al=_keys(s.alpha,t,s.tl,1.0) if s.alpha else 1.0
        txt=s.txt(t) if callable(s.txt) else s.txt     # opt-in: callable txt (count-up)
        f=skia.Font(s.tf,sz); f.setSubpixel(True); f.setScaleX(s.sx); w=f.measureText(txt)
        if s.kw.get("shadow"):                          # opt-in: soft dark drop shadow (white numbers on the map)
            sh=s.kw["shadow"]; cv.drawString(txt,x-w/2+sz*0.03,y+sz*0.35+sz*0.04,f,R.P((0,0,0),al*sh,blur=sz*0.05))
        if s.kw.get("bold",0): cv.drawString(txt,x-w/2,y+sz*0.35,f,R.P(s.col,al,stroke=sz*s.kw["bold"]))
        cv.drawString(txt,x-w/2,y+sz*0.35,f,R.P(s.col,al))
    def sfx(s): return [(s.t0,"thud",-27)]
class GStamp(Actor):
    """grunge red rectangle stamp: slams from huge (scale big0) to 1 over dur, rotated, distressed"""
    z=46; layer="screen"
    def __init__(s,t0,t1,txt,pos=("scr",0.5,0.47),size=88,col=(205,28,40),rot=-11,big0=4.0,dur=0.28,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.size=size; s.col=col; s.rot=rot; s.big0=big0; s.dur=dur
        rg=np.random.default_rng(3); s.specks=[(rg.uniform(-1,1),rg.uniform(-1,1),rg.uniform(1.5,6)) for _ in range(260)]
    def draw(s,cv,view,t):
        if t<s.t0: return
        al=s.kout(t,0.15)
        if al<=0: return
        u=clamp((t-s.t0)/s.dur); sc=1+(s.big0-1)*(1-eo(u)); x,y=_pos(s.pos,view,t)
        f=skia.Font(_tf("Roboto",900),s.size); f.setSubpixel(True); w=f.measureText(s.txt); hh=s.size*0.80; pad=s.size*0.32
        cv.save(); cv.translate(x,y); cv.rotate(s.rot); cv.scale(sc,sc)
        cv.saveLayer(None,None)
        rr=skia.RRect.MakeRectXY(skia.Rect(-w/2-pad,-hh/2-pad*0.8,w/2+pad,hh/2+pad*0.8),8,8)
        cv.drawRRect(rr,R.P(s.col,al,stroke=s.size*0.10))
        cv.drawString(s.txt,-w/2,hh*0.43,f,R.P(s.col,al))
        er=skia.Paint(BlendMode=skia.BlendMode.kDstOut,AntiAlias=True)
        for a,b,r in s.specks: cv.drawCircle(a*(w/2+pad),b*(hh/2+pad),r,er)
        cv.restore(); cv.restore()
    def sfx(s): return [(s.t0+s.dur*0.8,"stamp",-22)]
class DashMeasure(Actor):
    """dashed white line p0->p1 (draws on over 'grow'), label txt/sub rotated along it near the end"""
    z=21
    def __init__(s,t0,t1,p0,p1,txt="",sub="",grow=0.5,size=40,col=(255,255,255),lab_u=0.7,**kw):
        super().__init__(t0,t1,**kw); s.p0=p0; s.p1=p1; s.txt=txt; s.sub=sub; s.grow=grow; s.size=size; s.col=col; s.lu=lab_u
    def draw(s,cv,view,t):
        al=s.life(t,0.05)*s.kout(t,0.2)
        if al<=0: return
        (x0,y0),(x1,y1)=_pos(s.p0,view,t),_pos(s.p1,view,t); k=eo((t-s.t0)/s.grow); xe,ye=x0+(x1-x0)*k,y0+(y1-y0)*k
        p=R.P(s.col,0.95*al,stroke=3.2); p.setPathEffect(skia.DashPathEffect.Make([16,10],0)); cv.drawLine(x0,y0,xe,ye,p)
        if s.txt and k>0.6:
            a=math.degrees(math.atan2(y1-y0,x1-x0)); a=a-180 if a>90 else (a+180 if a<-90 else a); la=al*clamp((k-0.6)/0.3)
            mx,my=x0+(x1-x0)*s.lu,y0+(y1-y0)*s.lu
            cv.save(); cv.translate(mx,my); cv.rotate(a)
            from fc_constants import lean_map_labels
            if lean_map_labels():
                import fc_lean_label as LL
                f1 = skia.Font(_tf("Roboto", 700), s.size); f1.setSubpixel(True)
                LL.draw_stroked_baseline(cv, s.txt, -f1.measureText(s.txt) / 2, -s.size * 0.55, f1, (255, 255, 255), al=la)
                if s.sub:
                    f2 = skia.Font(_tf("Roboto", 600), s.size * 0.62); f2.setSubpixel(True)
                    LL.draw_stroked_baseline(cv, s.sub, -f2.measureText(s.sub) / 2, s.size * 0.55, f2, (255, 214, 45), al=la)
            else:
                M.label(cv,s.txt,0,-s.size*0.55,s.size,la,1.0,tf=_tf("Roboto",700),track=0.0)
                if s.sub: M.label(cv,s.sub,0,s.size*0.55,s.size*0.62,la,1.0,tf=_tf("Roboto",600),track=0.0)
            cv.restore()
    def sfx(s): return [(s.t0,"whoosh",-30)]
class OpenRing(Actor):
    """thick yellow ring around a point, drawn on clockwise (leaves a small gap), slight pulse"""
    z=22
    def __init__(s,t0,t1,pos,r=150,col=(255,232,40),w=9,dur=0.35,gap=40,**kw):
        super().__init__(t0,t1,**kw); s.pos=pos; s.r=r; s.col=col; s.w=w; s.dur=dur; s.gap=gap
    def draw(s,cv,view,t):
        al=s.life(t,0.04)*s.kout(t,0.15)
        if al<=0: return
        x,y=_pos(s.pos,view,t); k=eo((t-s.t0)/s.dur); r=s.r*(1+0.02*math.sin((t-s.t0)*6))
        sweep=(360-s.gap)*k; rc=skia.Rect(x-r,y-r,x+r,y+r)
        cv.drawArc(rc,120,sweep,False,R.P((0,0,0),0.35*al,stroke=s.w+4,blur=4)); cv.drawArc(rc,120,sweep,False,R.P(s.col,al,stroke=s.w))
    def sfx(s): return [(s.t0,"sweep",-31)]
class BigTag(Actor):
    """big white bold label (rotated) + thin curved white arrow to a geo point"""
    z=30
    def __init__(s,t0,t1,txt,pos,target,size=64,rot=-4,grow=None,**kw):
        super().__init__(t0,t1,**kw); s.txt=txt; s.pos=pos; s.target=target; s.size=size; s.rot=rot; s.grow=grow
    def draw(s,cv,view,t):
        al=s.life(t,0.08)*s.kout(t,0.15)
        if al<=0: return
        x,y=_pos(s.pos,view,t); tx,ty=_pos(s.target,view,t); k=clamp(spring(t-s.t0,k=14,z=0.5),0,1.2)
        g=_keys(s.grow,t,s.tl,1.0) if s.grow else 1.0
        sz=s.size*g; ar=eo((t-s.t0-0.1)/0.4)
        if ar>0:
            sx,sy=x+sz*0.4,y+sz*0.55; cx_,cy_=sx-30,(sy+ty)/2
            pts=[((1-u)**2*sx+2*(1-u)*u*cx_+u*u*tx,(1-u)**2*sy+2*(1-u)*u*cy_+u*u*(ty-12)) for u in np.linspace(0,ar,30)]
            cv.drawPath(R.poly(pts,False),R.P((255,255,255),0.95*al,stroke=3))
            if ar>0.95:
                (ax,ay),(bx,by)=pts[-2],pts[-1]; an=math.atan2(by-ay,bx-ax); gt._arrowhead(cv,bx,by,an,16,R.P((255,255,255),al))
        cv.save(); cv.translate(x,y); cv.rotate(s.rot); cv.scale(k,k)
        f=skia.Font(_tf("Roboto Condensed",800),sz); f.setSubpixel(True); w=f.measureText(s.txt)
        cv.drawString(s.txt,-w/2+2,sz*0.35+4,f,R.P((0,0,0),0.55*al,blur=6)); cv.drawString(s.txt,-w/2,sz*0.35,f,R.P((255,255,255),al))
        cv.restore()
    def sfx(s): return [(s.t0,"popb",-26)]
# ---------------------------------------------------------------- vector icons
def _crossed(cv,r,al):
    cv.drawCircle(r*0.05,r*0.09,r*1.02,R.P((0,0,0),0.30*al,blur=r*0.08)); cv.drawCircle(0,0,r,R.P((255,255,255),al)); cv.drawCircle(0,0,r*0.93,R.P((215,30,50),al,stroke=r*0.14))
    a=math.radians(45); cv.drawLine(-math.cos(a)*r*0.85,-math.sin(a)*r*0.85,math.cos(a)*r*0.85,math.sin(a)*r*0.85,R.P((215,30,50),al,stroke=r*0.14))
def ic_temple_x(cv,r,t,al):
    _crossed(cv,r,al); c=(215,30,50); p=R.P(c,al)
    cv.drawRect(skia.Rect(-r*0.45,-r*0.05,r*0.45,r*0.55),p); cv.drawRect(skia.Rect(-r*0.3,-r*0.35,r*0.3,-r*0.05),p); cv.drawRect(skia.Rect(-r*0.15,-r*0.6,r*0.15,-r*0.35),p)
    cv.drawRect(skia.Rect(-r*0.12,r*0.25,r*0.12,r*0.55),R.P((255,255,255),al)); _crossed_line(cv,r,al)
def _crossed_line(cv,r,al):
    a=math.radians(45); cv.drawLine(-math.cos(a)*r*0.85,-math.sin(a)*r*0.85,math.cos(a)*r*0.85,math.sin(a)*r*0.85,R.P((255,255,255),al,stroke=r*0.24))
    cv.drawLine(-math.cos(a)*r*0.85,-math.sin(a)*r*0.85,math.cos(a)*r*0.85,math.sin(a)*r*0.85,R.P((215,30,50),al,stroke=r*0.13))
def ic_gold_x(cv,r,t,al):
    _crossed(cv,r,al); c=(215,30,50)
    for (dx,dy) in((-0.28,0.2),(0.28,0.2),(0.0,-0.18)):
        p=R.poly([(r*(dx-0.26),r*(dy+0.16)),(r*(dx+0.26),r*(dy+0.16)),(r*(dx+0.17),r*(dy-0.14)),(r*(dx-0.17),r*(dy-0.14))]); cv.drawPath(p,R.P(c,al))
    _crossed_line(cv,r,al)
def ic_columbus(cv,r,t,al):
    sk=(232,196,160); cv.drawOval(skia.Rect(-r*0.9,r*0.1,r*0.9,r*1.2),R.P((60,40,30),al))          # coat
    cv.drawRect(skia.Rect(-r*0.18,r*0.15,r*0.18,r*1.1),R.P((235,230,220),al))
    cv.drawOval(skia.Rect(-r*0.45,-r*0.75,r*0.45,r*0.25),R.P(sk,al))                                  # face
    cv.drawPath(R.poly([(-r*0.62,-r*0.2),(-r*0.5,-r*0.85),(0,-r*1.05),(r*0.5,-r*0.85),(r*0.62,-r*0.2),(r*0.4,-r*0.55),(-r*0.4,-r*0.55)]),R.P((70,50,40),al))   # hair
    cv.drawPath(R.poly([(-r*0.6,-r*0.7),(r*0.6,-r*0.7),(r*0.3,-r*1.15),(-r*0.3,-r*1.15)]),R.P((25,20,20),al))      # cap
    for sx in(-1,1): cv.drawCircle(sx*r*0.17,-r*0.3,r*0.06,R.P((20,20,20),al))
def ic_galleon(cv,r,t,al):
    hull=R.poly([(-r*1.1,0),(r*1.1,-r*0.05),(r*0.85,r*0.45),(-r*0.8,r*0.45)]); cv.drawPath(hull,R.P((110,62,30),al)); cv.drawPath(hull,R.P((50,28,12),al,stroke=2))
    cv.drawRect(skia.Rect(-r*1.0,r*0.05,r*1.0,r*0.12),R.P((230,190,90),al))
    for mx,hh in((-0.5,1.3),(0.1,1.6),(0.65,1.2)):
        x=mx*r; cv.drawLine(x,0,x,-hh*r,R.P((60,40,20),al,stroke=max(2,r*0.05)))
        for j,(a,b) in enumerate(((0.15,0.55),(0.62,1.0))):
            y0=-hh*r*b; y1=-hh*r*a; ww=r*(0.42-0.08*j)
            p=skia.Path(); p.moveTo(x-ww,y0); p.lineTo(x+ww,y0); p.quadTo(x+ww*1.15,(y0+y1)/2,x+ww,y1); p.lineTo(x-ww,y1); p.quadTo(x-ww*0.85,(y0+y1)/2,x-ww,y0)
            cv.drawPath(p,R.P((246,238,220),al)); cv.drawPath(p,R.P((150,130,110),al,stroke=1.5))
def ic_caravel(cv,r,t,al,flagname=None):
    ic_galleon(cv,r,t,al)
    if flagname: cv.save(); cv.translate(r*0.1,-r*1.85); _flag_rect(cv,flag(flagname),r*0.9,r*0.6,t,al,rim=True,wave=0.05); cv.restore()
def ic_jungle(cv,r,t,al):
    rg=np.random.default_rng(7)
    for i in range(26):
        x=rg.uniform(-1.1,1.1)*r; y=rg.uniform(-0.55,0.5)*r; rr=r*rg.uniform(0.22,0.38); g=rg.uniform(0.65,1.15)
        cv.drawLine(x,y,x,y+r*0.45,R.P((70,45,25),al,stroke=r*0.05))
        cv.drawCircle(x,y,rr,R.P(R.shade((52,96,30),g),al)); cv.drawCircle(x-rr*0.3,y-rr*0.3,rr*0.55,R.P(R.shade((90,140,50),g),al*0.8))
def ic_mosquito(cv,r,t,al):
    fl=math.sin(t*60)*0.5+0.5
    for sx in(-1,1): cv.drawOval(skia.Rect(sx*r*0.1-r*0.35,-r*0.6-fl*r*0.1,sx*r*0.1+r*0.35,-r*0.05),R.P((200,215,225),0.7*al))
    cv.drawOval(skia.Rect(-r*0.7,-r*0.12,r*0.3,r*0.12),R.P((40,40,40),al)); cv.drawCircle(r*0.4,0,r*0.14,R.P((30,30,30),al)); cv.drawLine(r*0.5,0,r*0.95,r*0.12,R.P((30,30,30),al,stroke=2))
    for i in range(3): cv.drawLine(-r*0.2+i*r*0.2,r*0.08,-r*0.45+i*r*0.25,r*0.6,R.P((30,30,30),al,stroke=1.8))
def ic_hand(cv,r,t,al):
    sk=(244,196,170); cv.drawRect(skia.Rect(-r*0.32,r*0.2,r*0.32,r*1.1),R.P((40,60,120),al))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-r*0.5,-r*0.4,r*0.5,r*0.35),r*0.2,r*0.2),R.P(sk,al))
    for i in range(4):
        x=-r*0.38+i*r*0.25; cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x,-r*0.95+abs(i-1.5)*r*0.1,x+r*0.2,-r*0.3),r*0.1,r*0.1),R.P(sk,al))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-r*0.72,-r*0.3,-r*0.4,-r*0.0),r*0.12,r*0.12),R.P(sk,al))
def ic_passport(cv,r,t,al):
    w,h=r*1.3,r*1.8; cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2+6,-h/2+8,w/2+6,h/2+8),8,8),R.P((0,0,0),0.4*al,blur=6))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2,-h/2,w/2,h/2),8,8),R.P((24,60,140),al))
    for i in range(12):
        a=2*math.pi*i/12; cv.drawCircle(math.cos(a)*r*0.38,-r*0.05+math.sin(a)*r*0.38,r*0.06,R.P((255,214,0),al))
    M.label(cv,"PASSPORT",0,-h*0.36,r*0.17,al,1,tf=_tf("Roboto",700),shadow=False,col=R.C((255,214,0)))
    cv.drawRect(skia.Rect(-r*0.15,h*0.30,r*0.15,h*0.40),R.P((255,214,0),al,stroke=2))
def ic_euro(cv,r,t,al):
    sx=abs(math.cos(t*3.0))*0.85+0.15
    cv.save(); cv.scale(sx,1); cv.drawCircle(0,0,r,R.P((196,140,20),al)); cv.drawCircle(0,0,r*0.86,R.P((240,196,60),al)); cv.drawCircle(0,0,r*0.86,R.P((170,120,10),al,stroke=3))
    if sx>0.4: M.label(cv,"€",0,r*0.32,r*0.9,al,1,tf=_tf("Roboto",800),shadow=False,col=R.C((170,118,10)))
    cv.restore()
def ic_baguette(cv,r,t,al):
    cv.save(); cv.rotate(-6)
    rr=skia.RRect.MakeRectXY(skia.Rect(-r*1.6,-r*0.26,r*1.6,r*0.26),r*0.26,r*0.26)
    cv.drawRRect(rr.makeOffset(5,8) if hasattr(rr,"makeOffset") else rr,R.P((0,0,0),0.35*al,blur=6))
    cv.drawRRect(rr,R.P(a=al,shader=R.vgrad(-r*0.26,r*0.26,(240,180,90),(176,100,30))))
    for i in range(6):
        x=-r*1.2+i*r*0.48; p=skia.Path(); p.moveTo(x-r*0.15,r*0.08); p.quadTo(x,-r*0.12,x+r*0.2,-r*0.1); cv.drawPath(p,R.P((252,232,180),al,stroke=r*0.07))
    cv.restore()
def ic_dust(cv,r,t,al):
    rg=np.random.default_rng(5)
    for i in range(14):
        a=rg.uniform(0,2*math.pi); d=rg.uniform(0.1,0.8)*r; rr=r*rg.uniform(0.22,0.4)*(1+0.12*math.sin(t*9+i))
        x,y=math.cos(a)*d,math.sin(a)*d*0.6; cv.drawCircle(x,y,rr,R.P((210,205,200),al)); cv.drawCircle(x,y,rr,R.P((120,115,110),al*0.8,stroke=2.5))
    for i in range(5):
        a=t*7+i*1.3; cv.drawLine(math.cos(a)*r*0.9,math.sin(a)*r*0.6,math.cos(a)*r*1.15,math.sin(a)*r*0.75,R.P((255,255,255),al,stroke=3))
def ic_reserved(cv,r,t,al):
    cv.drawLine(0,0,0,r*1.6,R.P((90,60,30),al,stroke=r*0.09))
    cv.save(); cv.rotate(-12); w,h=r*1.6,r*0.62
    cv.drawRect(skia.Rect(-w/2+4,-h/2+6,w/2+4,h/2+6),R.P((0,0,0),0.35*al,blur=5)); cv.drawRect(skia.Rect(-w/2,-h/2,w/2,h/2),R.P((250,248,240),al)); cv.drawRect(skia.Rect(-w/2+5,-h/2+5,w/2-5,h/2-5),R.P((200,30,40),al,stroke=3))
    f=skia.Font(TF_FELL,h*0.55); tw=f.measureText("RESERVED"); cv.drawString("RESERVED",-tw/2,h*0.2,f,R.P((200,30,40),al)); cv.restore()
ICONS=dict(galleon2=None,fists=None,dust2=None,mosquito2=None,euro2=None,passport2=None,columbus2=None,temple_x=ic_temple_x,gold_x=ic_gold_x,columbus=ic_columbus,galleon=ic_galleon,caravel=ic_caravel,jungle=ic_jungle,mosquito=ic_mosquito,
           hand=ic_hand,passport=ic_passport,euro=ic_euro,baguette=ic_baguette,dust=ic_dust,reserved=ic_reserved)
class Icon(Actor):
    """vector icon from ICONS at pos (geo/screen/keys); size r px; pop spring; flip; bob px; extra kw to the icon fn"""
    z=18
    def __init__(s,t0,t1,name,pos,size=60,flip=False,bob=3,sound="popb",pop=True,ikw=None,**kw):
        super().__init__(t0,t1,**kw); s.name=name; s.pos=pos; s.size=size; s.flip=flip; s.bob=bob; s.sound=sound; s.pop=pop; s.ikw=ikw or {}
    def draw(s,cv,view,t):
        al=s.life(t,0.05)*s.kout(t,0.15)
        if al<=0: return
        pos=s.pos
        if isinstance(pos,list): pos=[(T(a,s.tl),*b) for a,*b in pos]
        x,y=_pos(pos,view,t); k=clamp(spring(t-s.t0,k=15,z=0.45),0,1.25) if s.pop else 1.0; tt=t-s.t0
        sz=_keys(s.size,t,s.tl,60) if isinstance(s.size,list) else s.size
        cv.save(); cv.translate(x,y+math.sin(tt*3)*s.bob)
        if s.kw.get("rot"): cv.rotate(_keys(s.kw["rot"],t,s.tl,0) if isinstance(s.kw["rot"],list) else s.kw["rot"])
        cv.scale(k*(-1 if s.flip else 1),k); ICONS[s.name](cv,sz,tt,al,**s.ikw); cv.restore()
    def sfx(s): return [(s.t0,s.sound,-28)] if s.sound else []
# ================================================================ satellite grade fitted to GGT (research1021/replica/fit/grade.json notes)
def grade_ggt(a):
    """ours (s2cloudless) -> GGT satellite look: teal shallow seas, brighter yellow-green land"""
    f=a.astype(np.float32); r,g,b=f[...,0],f[...,1],f[...,2]
    ws=np.clip((b-r-15)/25,0,1)*np.clip((b-g+5)/20,0,1)
    sr=r+0.35*np.clip(g-30,0,None); sg=1.45*g+14; sb=0.6*b+42
    lr=0.95*r+25; lg=0.75*g+40; lb=1.3*b-28
    ly=0.3*lr+0.59*lg+0.11*lb; lr=lr*0.72+ly*0.28; lg=lg*0.72+ly*0.28; lb=lb*0.72+ly*0.28     # GGT land is less saturated (deserts)
    out=np.stack([sr*ws+lr*(1-ws),sg*ws+lg*(1-ws),sb*ws+lb*(1-ws)],-1)
    return np.clip(out,0,255).astype(np.uint8)
M.GRADES["ggt"]=grade_ggt

# ================================================================ illustrated props v2 (opt-in names *2 / fists): gradients, outlines, highlights
INK2=(38,26,18)
def _lg(y0,y1,c0,c1): return R.vgrad(y0,y1,c0,c1)
def _sail(cv,x0,y0,x1,y1,bulge,al):
    p=skia.Path(); p.moveTo(x0,y0); p.quadTo((x0+x1)/2,y0-abs(y1-y0)*0.10,x1,y0); p.quadTo(x1+bulge,(y0+y1)/2,x1,y1)
    p.quadTo((x0+x1)/2,y1+abs(y1-y0)*0.14,x0,y1); p.quadTo(x0+bulge,(y0+y1)/2,x0,y0); p.close()
    cv.drawPath(p,R.P(a=al,shader=R.vgrad(y0,y1,(252,247,232),(214,198,166)))); cv.drawPath(p,R.P((120,98,70),0.9*al,stroke=1.6))
    cv.drawLine(x0+(x1-x0)*0.25,y0+2,x0+(x1-x0)*0.3,y1-2,R.P((190,172,140),0.6*al,stroke=1.2))
def ic_galleon2(cv,r,t,al):
    """illustrated sailing ship (cream billowing sails, wood hull with gradient, trim, gunports, rigging), facing right"""
    rock=math.sin(t*2.2)*2.0; cv.save(); cv.rotate(rock)
    cv.drawOval(skia.Rect(-r*1.15,r*0.38,r*1.15,r*0.62),R.P((255,255,255),0.28*al,blur=5))                 # wake
    hull=skia.Path(); hull.moveTo(-r*1.05,-r*0.02); hull.lineTo(r*1.2,-r*0.10); hull.quadTo(r*1.0,r*0.30,r*0.75,r*0.46); hull.lineTo(-r*0.72,r*0.46); hull.quadTo(-r*1.0,r*0.25,-r*1.05,-r*0.02); hull.close()
    cv.drawPath(hull,R.P(a=al,shader=_lg(-r*0.1,r*0.46,(150,92,48),(70,40,20)))); cv.drawPath(hull,R.P(INK2,al,stroke=max(1.8,r*0.03)))
    cv.drawLine(-r*1.0,r*0.06,r*1.12,r*0.0,R.P((222,180,90),al,stroke=max(1.5,r*0.035)))
    for i in range(6): cv.drawCircle(-r*0.62+i*r*0.28,r*0.2,max(1.2,r*0.035),R.P((30,18,10),al))
    cv.drawPath(R.poly([(-r*1.05,-r*0.02),(-r*0.85,-r*0.22),(-r*0.55,-r*0.2),(-r*0.6,0)]),R.P(a=al,shader=_lg(-r*0.22,0,(140,86,44),(90,54,26))))
    for mx,hh,sw in((-0.55,1.25,0.36),(0.05,1.6,0.44),(0.62,1.2,0.34)):
        x=mx*r; cv.drawLine(x,0,x,-hh*r,R.P((70,44,22),al,stroke=max(2,r*0.045)))
        _sail(cv,x-sw*r,-hh*r*0.92,x+sw*r,-hh*r*0.56,r*0.10,al); _sail(cv,x-sw*r*0.88,-hh*r*0.50,x+sw*r*0.88,-hh*r*0.10,r*0.12,al)
        cv.drawLine(x,-hh*r,x+r*0.08,-hh*r*1.08,R.P((200,40,40),al,stroke=max(1.5,r*0.04)))
    cv.drawLine(r*1.18,-r*0.1,r*1.55,-r*0.55,R.P((70,44,22),al,stroke=max(1.5,r*0.03)))                      # bowsprit
    for a,b in(((-0.55,-1.25),(-1.0,-0.02)),((0.05,-1.6),(1.5,-0.52)),((0.62,-1.2),(1.2,-0.1))): cv.drawLine(a[0]*r,a[1]*r,b[0]*r,b[1]*r,R.P((60,40,25),0.7*al,stroke=1))
    cv.restore()
def ic_fists(cv,r,t,al):
    """raised fists cluster (independence): 4 forearms + fists, skin gradient, ink outline"""
    for i,(dx,dy,rot,sc) in enumerate(((-0.42,0.05,-16,0.9),(0.42,0.0,14,0.9),(-0.15,-0.12,-5,1.0),(0.18,-0.18,6,1.05))):
        cv.save(); cv.translate(dx*r,dy*r+math.sin(t*5+i)*r*0.04); cv.rotate(rot); u=r*0.34*sc
        arm=skia.RRect.MakeRectXY(skia.Rect(-u*0.55,0,u*0.55,u*2.6),u*0.3,u*0.3); cv.drawRRect(arm,R.P(a=al,shader=_lg(0,u*2.6,(246,206,182),(214,160,136)))); cv.drawRRect(arm,R.P((120,70,56),al,stroke=2))
        fist=skia.RRect.MakeRectXY(skia.Rect(-u*0.8,-u*1.15,u*0.8,u*0.2),u*0.38,u*0.38); cv.drawRRect(fist,R.P(a=al,shader=_lg(-u*1.15,u*0.2,(252,220,200),(226,172,150)))); cv.drawRRect(fist,R.P((120,70,56),al,stroke=2))
        for j in range(1,4): x=-u*0.8+j*u*0.4; cv.drawLine(x,-u*1.1,x,-u*0.55,R.P((150,92,72),al,stroke=1.6))
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-u*0.75,-u*0.45,u*0.15,u*0.05),u*0.2,u*0.2),R.P((236,186,164),al)); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-u*0.75,-u*0.45,u*0.15,u*0.05),u*0.2,u*0.2),R.P((150,92,72),al,stroke=1.5))
        cv.restore()
def ic_dust2(cv,r,t,al):
    """comic fight cloud: tan/grey puffs with ink rim, speed lines"""
    rg=np.random.default_rng(5)
    for i in range(16):
        a=rg.uniform(0,2*math.pi); d=rg.uniform(0.05,0.75)*r; rr=r*rg.uniform(0.24,0.42)*(1+0.12*math.sin(t*9+i))
        x,y=math.cos(a)*d,math.sin(a)*d*0.62; cv.drawCircle(x,y,rr+1.5,R.P((112,98,84),0.9*al))
    rg=np.random.default_rng(5)
    for i in range(16):
        a=rg.uniform(0,2*math.pi); d=rg.uniform(0.05,0.75)*r; rr=r*rg.uniform(0.24,0.42)*(1+0.12*math.sin(t*9+i))
        x,y=math.cos(a)*d,math.sin(a)*d*0.62; cv.drawCircle(x,y,rr-1.5,R.P(a=al,shader=_lg(y-rr,y+rr,(222,212,198),(176,160,142))))
    for i in range(6):
        a=t*6+i*1.05; cv.drawLine(math.cos(a)*r*0.95,math.sin(a)*r*0.62,math.cos(a)*r*1.25,math.sin(a)*r*0.82,R.P((255,255,255),al,stroke=3.5))
def ic_mosquito2(cv,r,t,al):
    """mosquito: striped abdomen, long legs, translucent veined wings (buzzing)"""
    fl=math.sin(t*70)*0.5+0.5
    for sx in(-1,1):
        w=skia.Rect(-r*0.15+sx*r*0.05-r*0.32,-r*0.75-fl*r*0.12,-r*0.15+sx*r*0.05+r*0.32,-r*0.08); cv.save(); cv.rotate(sx*14)
        cv.drawOval(w,R.P((200,225,240),0.55*al)); cv.drawOval(w,R.P((70,90,110),0.8*al,stroke=1.4)); cv.restore()
    for i in range(3):
        for sg in(-1,1):
            p=skia.Path(); x0=-r*0.05+i*r*0.12; p.moveTo(x0,r*0.06); p.lineTo(x0+sg*r*0.25-r*0.1,r*0.4); p.lineTo(x0+sg*r*0.38-r*0.15,r*0.95); cv.drawPath(p,R.P((30,26,24),al,stroke=1.6))
    ab=skia.Rect(-r*0.95,-r*0.10,-r*0.05,r*0.14); cv.save(); cv.rotate(-10); cv.drawOval(ab,R.P((60,48,40),al))
    cv.save(); cv.clipRRect(skia.RRect.MakeOval(ab),doAntiAlias=True)
    for i in range(6): cv.drawRect(skia.Rect(-r*0.95+i*r*0.15,-r*0.2,-r*0.95+i*r*0.15+r*0.05,r*0.2),R.P((235,230,220),al))
    cv.restore(); cv.drawOval(ab,R.P((20,16,14),al,stroke=1.4)); cv.restore()
    cv.drawOval(skia.Rect(-r*0.08,-r*0.13,r*0.28,r*0.13),R.P((70,56,46),al)); cv.drawCircle(r*0.36,0,r*0.12,R.P((40,32,28),al)); cv.drawCircle(r*0.4,-r*0.03,r*0.05,R.P((200,40,30),al))
    cv.drawLine(r*0.45,r*0.03,r*0.95,r*0.2,R.P((25,20,18),al,stroke=1.6))
def ic_euro2(cv,r,t,al):
    """spinning gold euro coin: radial gradient face, milled rim, embossed sign, highlight"""
    sx=abs(math.cos(t*2.6))*0.85+0.15
    cv.save(); cv.scale(sx,1)
    cv.drawCircle(r*0.08,r*0.1,r,R.P((0,0,0),0.3*al,blur=r*0.08))
    cv.drawCircle(0,0,r,R.P(a=al,shader=_lg(-r,r,(224,170,40),(150,100,10)))); cv.drawCircle(0,0,r*0.84,R.P(a=al,shader=skia.GradientShader.MakeRadial((-r*0.3,-r*0.35),r*1.3,[R.C((255,236,140)),R.C((236,184,52)),R.C((180,124,18))],[0,0.5,1])))
    for i in range(36): a=2*math.pi*i/36; cv.drawLine(math.cos(a)*r*0.88,math.sin(a)*r*0.88,math.cos(a)*r*0.98,math.sin(a)*r*0.98,R.P((150,100,12),0.7*al,stroke=1.4))
    cv.drawCircle(0,0,r*0.84,R.P((140,94,10),al,stroke=2))
    if sx>0.35:
        f=skia.Font(_tf("Roboto",900),r*1.05); w=f.measureText("€"); cv.drawString("€",-w/2+2,r*0.38+2,f,R.P((255,240,170),0.7*al)); cv.drawString("€",-w/2,r*0.38,f,R.P((160,108,14),al))
    cv.drawArc(skia.Rect(-r*0.7,-r*0.7,r*0.7,r*0.7),200,70,False,R.P((255,250,220),0.7*al,stroke=r*0.06))
    cv.restore()
def ic_passport2(cv,r,t,al):
    """EU passport: navy cover with gradient, gold star ring + title + chip, page edge, shadow"""
    w,h=r*1.3,r*1.8
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2+8,-h/2+10,w/2+8,h/2+10),10,10),R.P((0,0,0),0.4*al,blur=8))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2+5,-h/2+4,w/2+5,h/2+4),10,10),R.P((235,230,215),al))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2,-h/2,w/2,h/2),10,10),R.P(a=al,shader=_lg(-h/2,h/2,(44,82,168),(20,46,112))))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2,-h/2,w/2,h/2),10,10),R.P((12,28,70),al,stroke=2))
    for i in range(12):
        a=2*math.pi*i/12; x,y=math.cos(a)*r*0.36,-r*0.02+math.sin(a)*r*0.36; R.star(cv,x,y,r*0.075,R.P((255,214,0),al)) if hasattr(R,"star") else cv.drawCircle(x,y,r*0.055,R.P((255,214,0),al))
    f=skia.Font(_tf("Roboto",800),r*0.17); tw=f.measureText("PASSPORT"); cv.drawString("PASSPORT",-tw/2,-h*0.31,f,R.P((255,214,0),al))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-r*0.16,h*0.27,r*0.16,h*0.38),3,3),R.P((255,214,0),al,stroke=2.2))
    cv.drawLine(-w/2+w*0.08,-h/2+6,-w/2+w*0.08,h/2-6,R.P((255,255,255),0.10*al,stroke=3))
def ic_columbus2(cv,r,t,al):
    ic_columbus(cv,r,t,al)
    cv.drawOval(skia.Rect(-r*0.9,r*0.1,r*0.9,r*1.2),R.P(INK2,al,stroke=2)); cv.drawOval(skia.Rect(-r*0.45,-r*0.75,r*0.45,r*0.25),R.P(INK2,al,stroke=1.8))
ICONS.update(galleon2=ic_galleon2,fists=ic_fists,dust2=ic_dust2,mosquito2=ic_mosquito2,euro2=ic_euro2,passport2=ic_passport2,columbus2=ic_columbus2)
def ic_caravel2(cv,r,t,al,flagname=None):
    ic_galleon2(cv,r,t,al)
    if flagname: cv.save(); cv.translate(r*0.12,-r*1.95); _flag_rect(cv,flag(flagname),r*0.8,r*0.53,t,al,rim=True,wave=0.05); cv.restore()
ICONS["caravel2"]=ic_caravel2
# ================================================================ shot hygiene + screen dim (opt-in)
class Dim(Actor):
    """screen-layer darkening between t0 and t1 (0.2 s ramps) drawn UNDER later screen actors (e.g. a stamp stays bright)"""
    z=44; layer="screen"
    def __init__(s,t0,t1,amount=0.6,**kw): super().__init__(t0,t1,**kw); s.amount=amount
    def draw(s,cv,view,t):
        a=s.amount*clamp((t-s.t0)/0.2)*clamp((s.t1-t)/0.2)
        if a>0.003: cv.drawColor(R.C((0,0,0),a))
def clip_to_shots(actors,cam):
    """hard cuts: an actor never survives (fade-out tail included) past the first KeyCam cut after its t0"""
    cuts=cam.cuts()
    for a in actors:
        nxt=[c for c in cuts if c>a.t0+1e-3]
        if not nxt: continue
        cut=nxt[0]
        if a.t1<cut+0.5:
            d0=a.draw
            def d(cv,view,t,_d=d0,_c=cut):
                if t>=_c-1e-4: return
                return _d(cv,view,t)
            a.draw=d
    return actors
# ================================================================ LUT grades fitted to a reference (opt-in): research1021/replica/gradefit2.py
def make_lut_grade(name,base,lut_path):
    """register grade `name` = per-class (sea/land) per-channel LUT (from histogram matching) applied after grade `base`"""
    import json as _j
    L=_j.load(open(lut_path)); Ls=np.array(L["sea"],np.float32); Ll=np.array(L["land"],np.float32)
    def g(a):
        b=M.GRADES[base](a) if base in M.GRADES else a
        out=np.empty(b.shape,np.uint8)
        for y0 in range(0,b.shape[0],512):
            x=b[y0:y0+512]; f=x.astype(np.float32)
            w=np.clip((f[...,2]-f[...,0]-8)/18,0,1)*np.clip((f[...,2]-f[...,1]+25)/18,0,1)          # soft sea weight
            sea=np.stack([Ls[c][x[...,c]] for c in range(3)],-1); land=np.stack([Ll[c][x[...,c]] for c in range(3)],-1)
            out[y0:y0+512]=np.clip(sea*w[...,None]+land*(1-w[...,None])+0.5,0,255).astype(np.uint8)
        return out
    M.GRADES[name]=g; return g
# ================================================================ globe camera mode (opt-in): curved earth with limb + atmosphere glow
# GlobeEpisode(..., globe=[(t,g),...]) : g = curvature 0..1 (0 = flat mercator map, 1 = orthographic globe whose local scale at the
# screen centre equals the flat view's).  In between, the sphere radius is R/g at the same local scale, so zooming the curvature out
# "unrolls" the globe into the flat map continuously (globe -> flat zoom transition).  The flat frame (base + map actors) is re-sampled
# where it covers the source point; outside it the graded world texture is used (feathered seam).  Screen actors/captions stay flat.
_GLB={}
def _globe_tex():
    if "w" not in _GLB:
        from PIL import Image
        w4=np.asarray(Image.open(f"{M.M3}/world4.jpg").convert("RGB"))
        g=M.GRADES.get(M.GRADE) if getattr(M,"GRADE",None) else None
        if g is not None: w4=g(w4)
        _GLB["w"]=w4.astype(np.float32); _GLB["stars"]=np.random.default_rng(3).random((260,3))
        yy,xx=np.mgrid[0:H,0:W].astype(np.float32); _GLB["xx"]=xx; _GLB["yy"]=yy
    return _GLB
def _bil(img,u,v):
    h,w=img.shape[:2]; u=np.clip(u,0,w-1.001); v=np.clip(v,0,h-1.001); x0=u.astype(np.int32); y0=v.astype(np.int32); fx=(u-x0)[...,None]; fy=(v-y0)[...,None]
    return img[y0,x0]*(1-fx)*(1-fy)+img[y0,x0+1]*fx*(1-fy)+img[y0+1,x0]*(1-fx)*fy+img[y0+1,x0+1]*fx*fy
def globe_inverse(view,g,xx,yy,cys=None):
    """screen px -> (lon rad, merc y, inside-disc mask, Z (limb term), r = dist/Rs) for curvature g"""
    cx,cy,s=view[:3]; cys=M.CY if cys is None else cys
    lat0=math.atan(math.sinh(cy)); Rl=s/max(0.2,math.cos(lat0)); Rs=Rl/max(g,1e-3)
    X=(xx-W/2)/Rs; Y=(cys-yy)/Rs; r=np.sqrt(X*X+Y*Y); ins=r<1
    th=np.arcsin(np.clip(r,0,1)); d=np.minimum(th/max(g,1e-3),math.pi*0.999); al=np.arctan2(X,Y)
    sp,cp=math.sin(lat0),math.cos(lat0)
    lat=np.arcsin(np.clip(sp*np.cos(d)+cp*np.sin(d)*np.cos(al),-1,1))
    lon=cx+np.arctan2(np.sin(al)*np.sin(d)*cp,np.cos(d)-sp*np.sin(lat)); lon=(lon+np.pi)%(2*np.pi)-np.pi
    my=np.log(np.tan(np.pi/4+np.clip(lat,-1.45,1.45)/2))
    return lon,my,ins,np.sqrt(np.maximum(0,1-r*r)),r,Rs
def globe_point(view,g,lon,lat,cys=None):
    """geo (deg) -> screen px under the globe mode (for placing screen-space overlays on a curved shot)"""
    cx,cy,s=view[:3]; cys=M.CY if cys is None else cys; lat0=math.atan(math.sinh(cy)); Rl=s/max(0.2,math.cos(lat0)); Rs=Rl/max(g,1e-3)
    p,l=math.radians(lat),math.radians(lon)-cx; sp,cp=math.sin(lat0),math.cos(lat0)
    cosd=sp*math.sin(p)+cp*math.cos(p)*math.cos(l); d=math.acos(max(-1,min(1,cosd))); al=math.atan2(math.sin(l)*math.cos(p),cp*math.sin(p)-sp*math.cos(p)*math.cos(l))
    rr=math.sin(min(math.pi/2,d*g))*Rs; return W/2+rr*math.sin(al),cys-rr*math.cos(al)
def globe_compose(flat_rgba,view,g,t=0.0,limb=1.0,atmo=1.0,space=(4,10,28),cys=None):
    """flat frame (H,W,4 uint8) -> curved frame (H,W,3 uint8)"""
    G=_globe_tex(); xx,yy=G["xx"],G["yy"]; cx,cy,s=view[:3]
    lon,my,ins,Z,r,Rs=globe_inverse(view,g,xx,yy,cys)
    if g<0.25:                                   # blend source coords toward pure mercator so g->0 is exactly the flat frame
        w=g/0.25; fx=cx+(xx-W/2)/s; fy=cy-(yy-M.CY)/s
        dl=(lon-fx+np.pi)%(2*np.pi)-np.pi; lon=fx+w*dl; my=fy+w*(my-fy)
    u=W/2+((lon-cx+np.pi)%(2*np.pi)-np.pi)*s; v=M.CY-(my-cy)*s
    fl=flat_rgba[...,:3].astype(np.float32); col=_bil(fl,u,v)
    inside=np.clip(np.minimum.reduce([u,W-1-u,v,H-1-v])/40.0,0,1)[...,None]      # feather the flat-frame seam
    if inside.min()<1:
        n=G["w"].shape[0]; wt=_bil(G["w"],(lon+np.pi)/(2*np.pi)*n,(np.pi-my)/(2*np.pi)*n)
        latd=np.degrees(2*np.arctan(np.exp(my))-np.pi/2); pol=np.clip((np.abs(latd)-78)/5,0,1)[...,None]    # texture ends ~83°: no pole streaks
        wt=wt*(1-pol)+np.where((latd>0)[...,None],np.array([200,214,226],np.float32),np.array([222,230,238],np.float32))*pol
        col=col*inside+wt*(1-inside)
    k=min(1.0,g*1.4)
    shade=(1-k*limb*0.55*(1-np.clip(Z*1.25,0,1))**1.6)[...,None]                  # limb darkening
    col=col*shade+k*atmo*np.array([70,140,230],np.float32)*((1-Z)**3*0.55)[...,None] # atmosphere scattering at the edge
    bg=np.clip(1-np.hypot(xx-W/2,yy-H*0.45)/(H*0.85),0,1)[...,None]
    out=np.array(space,np.float32)*(0.5+0.9*bg)*np.ones((H,W,1),np.float32)
    rim=np.clip(1-np.abs(r-1.0)/0.035,0,1)**1.5*(r>0.97); halo=np.clip(1-(r-1)/0.10,0,1)**2*(r>1)
    out=np.where(ins[...,None],col,out)+atmo*(rim[...,None]*0.8+halo[...,None]*0.45)*np.array([90,170,255],np.float32)
    img=np.clip(out,0,255).astype(np.uint8)
    if not ins.all():                                                             # stars outside the disc
        for sx,sy,sz in G["stars"]:
            x,y=int(sx*(W-1)),int(sy*(H-1))
            if not ins[y,x] and r[y,x]>1.08: a=0.35+0.6*abs(math.sin(t*3+sz*9)); img[y,x]=np.maximum(img[y,x],int(200*a))
    return img
def _gkeys(keys,t):
    if not keys: return 0.0
    if t<=keys[0][0]: return keys[0][1]
    for a,b in zip(keys,keys[1:]):
        if t<b[0]: return a[1]+(b[1]-a[1])*eio((t-a[0])/max(1e-6,b[0]-a[0]))
    return keys[-1][1]
# ---------------------------------------------------------------- camera roll (opt-in): the map card rotates, text/icons stay upright
ROLL_SHAPES={"Cutout","Terr","Glow","Pulse","OpenRing","DashMeasure","Region","Route","Arrow","Ring","Highlight","Line","Border"}
def draw_actor(a,cv,view,t,roll=0.0):
    """draw one map actor under a camera roll (deg, skia sense: + = clockwise).  Geo shapes are drawn on the rotated card;
    everything else (labels, icons, characters) is drawn upright at its rotated screen position (M.to_screen remapped).
    Cutout labels are counter-rotated about their anchor so they stay upright too."""
    if abs(roll)<1e-3: a.draw(cv,view,t); return
    n=type(a).__name__
    if n in ROLL_SHAPES:
        cv.save(); cv.rotate(roll,W/2,M.CY); lab=M.label
        if n=="Cutout":
            def up(c,txt,x,y,*aa,**kw):
                c.save(); c.rotate(-roll,x,y)
                try: return lab(c,txt,x,y,*aa,**kw)
                finally: c.restore()
            M.label=up
        try: a.draw(cv,view,t)
        finally: M.label=lab; cv.restore()
    else:
        ts=M.to_screen; ca,sa=math.cos(math.radians(roll)),math.sin(math.radians(roll))
        def rs(v,lon,lat):
            x,y=ts(v,lon,lat); dx=x-W/2; dy=y-M.CY; return W/2+dx*ca-dy*sa, M.CY+dx*sa+dy*ca
        M.to_screen=rs
        try: a.draw(cv,view,t)
        finally: M.to_screen=ts
class GlobeEpisode(gt.Episode):
    """gt.Episode + globe=[(t,g),...] curvature keys (eased) + roll=[(t,deg),...] camera roll keys (eased).
    Hard cuts: give keys at the cut times.  globe_style kw: limb, atmo."""
    def __init__(s,*a,globe=(),globe_style=None,roll=(),**kw):
        super().__init__(*a,**kw); s.gk=sorted([(T(t,s.tl),g) for t,g in globe]); s.gst=globe_style or {}
        s.rk=sorted([(T(t,s.tl),r) for t,r in roll])
    def main(s,argv):
        """`all`/`video` -> fc_render (fork-shared workers, 4 s chunks, unchanged chunks skipped); FC_LEGACY_RENDER=1 = old epkit path"""
        cmd=argv[1] if len(argv)>1 else "all"
        if cmd in ("all","video") and os.environ.get("FC_LEGACY_RENDER")!="1":
            import fc_render; B=f"{s.ep}/"+getattr(s,"build_dir","build"); os.makedirs(B,exist_ok=True)
            fc_render.render_video(s,B)
            if cmd=="all": return gt.Episode.main(s,[argv[0],"audio"])
            return
        return gt.Episode.main(s,argv)
    def globe_at(s,t): return _gkeys(s.gk,t)
    def roll_at(s,t): return _gkeys(s.rk,t)
    def _flat(s,c,t):
        rl=s.roll_at(t)
        if abs(rl)<1e-3 and not any(a.kw.get("label_late") for a in s.actors if hasattr(a,"kw")): return gt.Episode._img(s,c,t)   # unchanged path for episodes without roll/late labels
        surf=skia.Surface(W,H); cv=surf.getCanvas(); cv.clear(skia.Color(12,30,60)); view=c[1]; sty=s.camk.style(t)
        cv.save(); cv.rotate(rl,W/2,M.CY); sc_=1/max(0.3,math.cos(math.radians(rl))-0.0)   # base drawn rotated (layers cover the world)
        if len(sty)==1: gt.BASE.draw(cv,view,sty[0][0],t)
        else:
            gt.BASE.draw(cv,view,sty[0][0],t); cv.saveLayerAlpha(None,int(255*sty[1][1])); gt.BASE.draw(cv,view,sty[1][0],t); cv.restore()
        cv.restore()
        gt.LATE=[]
        try:
            import fc_keepout as _KO   # t721u text keep-out (shared default)
            _KO.draw_map_actors(s,cv,view,t,[a for a in s.actors if a.layer=="map"],lambda a,c,v,tt:draw_actor(a,c,v,tt,rl),W,H)
            for f in gt.LATE: f(cv)
        finally: gt.LATE=None
        s._view=view; p,y,z=s.tilt_at(t)
        return gt.tilt_compose(surf,p,y,z)
    def _img(s,c,t):
        surf=s._flat(c,t); g=s.globe_at(t)
        if g<0.01: return surf
        a=surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)
        img=globe_compose(a,c[1],g,t,**s.gst)
        out=skia.Surface(W,H); out.getCanvas().drawImage(skia.Image.fromarray(np.dstack([img,np.full((H,W),255,np.uint8)]),colorType=skia.kRGBA_8888_ColorType),0,0)
        return out
