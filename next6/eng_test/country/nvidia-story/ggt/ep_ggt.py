"""nvidia-story — GGT map build t1 (2026-10-26 KST), ~43.35 s, Track 1: Company Story + Map.
Hook: contiguous United States under the waving US flag; radial green wavefront peels toward California; dive to Berryessa Denny's in
San Jose (where Jensen Huang, Chris Malachowsky, and Curtis Priem sketched NVIDIA in 1993 over coffee); ~10 km west to Santa Clara
(parallel GPU chip with thousands of cores); 10,400 km across the Pacific to Hsinchu Science Park, Taiwan (TSMC silicon foundries);
realistic multi-layer Pacific typhoon spirals past Taiwan while cleanrooms etch billions of transistors onto wafers; finished chips
fly back to NVIDIA's Santa Clara campus rings (Endeavor & Voyager); AI boom payoff ($4T giant); loop back to frame 0."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, weather_fx as WFX, usflag
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("FadeCut","WipeCut","HeroFocus","NeonTerr","GlowRoute","DistLine","DinerBoothFX","ChipDieFX","TransPacificFlightFX","WaferFabFX","TyphoonSpiralFX","HQCampusFX","AINetworkFX"):
    K.ROLL_SHAPES.add(n)

TRACK="company"
COUNTRY="USA"
OPENING_STYLE=dict(
    flag="full US flag at frame 0, peels off from east to west toward California with a glowing green/white front (returns at loop)",
    focus="San Jose / Silicon Valley ring on the California coast",
    camera="opens on the contiguous United States (4,400 km frame), drifts west-southwest toward California, then dives into San Jose"
)
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & geometry
DENNYS=(-121.8756,37.3873)        # 2655 Berryessa Rd, San Jose, CA
NV_HQ=(-121.9675,37.3708)         # 2788 San Tomas Expy, Santa Clara, CA (Endeavor & Voyager)
HSINCHU=(121.0114,24.7736)        # TSMC Fab 12, Hsinchu Science Park, Taiwan
R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))
def lerp(p,q,u): return (p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u)

DENNYS_RING=[(-121.8761,37.3876),(-121.8751,37.3876),(-121.8751,37.3870),(-121.8761,37.3870),(-121.8761,37.3876)]
HQ_RING1=[(-121.9692,37.3721),(-121.9665,37.3721),(-121.9658,37.3705),(-121.9685,37.3698),(-121.9692,37.3721)]
HQ_RING2=[(-121.9662,37.3718),(-121.9642,37.3714),(-121.9645,37.3696),(-121.9665,37.3700),(-121.9662,37.3718)]
TSMC_RING=[(121.0085,24.7760),(121.0145,24.7760),(121.0145,24.7712),(121.0085,24.7712),(121.0085,24.7760)]

USA_RINGS=[r for r in M.BYISO["USA"]["rings"] if len(r)>400 and np.asarray(r)[:,0].min()>-130]
TWN_RINGS=[r for r in M.BYISO["TWN"]["rings"] if len(r)>20]

def km(k,lat=37.4): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- camera (0 hard cuts, max zoom <= 8.0/s, longest still <= 1.2 s)
U0=V(-97.5,38.0,4400)
SEGS=[
    (0.0,0.9,V(-105.5,37.6,3300),"drift"),                        # L01 opening: contiguous USA -> drift west toward California
    (0.9,a("L02",0.7),V(-121.8756,37.3873,16.0),"move"),          # dive into San Jose Berryessa Denny's (smooth zoom < 7/s)
    (a("L02",0.7),a("L03",0.0),V(-121.8756,37.3873,8.5),"drift"), # L02 zoom-drift on Denny's
    (a("L03",0.0),a("L04",0.0),V(-121.877,37.3868,4.2),"drift"),  # L03 1993 sketch over coffee
    (a("L04",0.0),a("L04",1.1),V(-121.922,37.379,19.0),"move"),   # L04 widen across 8 km corridor to Santa Clara
    (a("L04",1.1),a("L05",0.0),V(-121.955,37.373,11.0),"drift"),
    (a("L05",0.0),a("L06",0.0),V(-121.9675,37.3708,5.2),"drift"), # L05 GPU processor cores at Santa Clara
    (a("L06",0.0),a("L06",1.6),V(135.0,29.0,1600),"move"),        # L06 cross the Pacific toward Taiwan
    (a("L06",1.6),a("L07",-0.15),V(121.015,24.776,34.0),"move"),  # arrive at Hsinchu before L07 label
    (a("L07",-0.15),a("L08",0.0),V(121.0114,24.7736,14.5),"drift"),
    (a("L08",0.0),a("L08",1.1),V(121.5,24.2,360),"move"),         # L08 widen to Taiwan Strait for realistic Pacific Typhoon + wafer etch
    (a("L08",1.1),a("L09",0.0),V(121.1,24.6,195),"drift"),
    (a("L09",0.0),a("L09",1.6),V(-121.9675,37.3708,14.0),"move"), # L09 fly back to Santa Clara HQ glass rings
    (a("L09",1.6),a("L10",0.0),V(-121.9675,37.3708,6.5),"drift"),
    (a("L10",0.0),a("L10",1.2),V(-121.938,37.382,28.0),"move"),   # L10 widen across Silicon Valley AI boom network
    (a("L10",1.2),b("L10",0.0),V(-121.926,37.379,19.5),"drift"),
    (b("L10",0.0),w("L11",8,-0.15),V(-121.918,37.377,26.0),"drift"), # continuous drift (>0.08/s) until payoff word
    (w("L11",8,-0.15),w("L11",10,0.0),V(-121.916,37.3765,24.5),"drift"), # settled payoff on '$4 trillion'
    (w("L11",10,0.0),TOT,U0,"move"),                             # pull back to contiguous USA frame 0
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- local graphics
def _sc(view,p): return gt.scr(view,*p)
def _path(view,pts,close=False):
    P=[_sc(view,p) for p in pts]; pa=skia.Path(); pa.moveTo(*P[0])
    for q in P[1:]: pa.lineTo(*q)
    if close: pa.close()
    return pa,P
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class FadeCut(Cutout):
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0

class WipeCut(FadeCut):
    def __init__(s,t0,t1,shape,keys,d=(-0.92,0.38),**kw):
        super().__init__(t0,t1,shape,**kw); s.keys=keys; n=math.hypot(*d); s.d=(d[0]/n,d[1]/n); s.rings=shape
    def u(s,t):
        k=s.keys
        if t<=k[0][0]: return k[0][1]
        for (ta,ua),(tb,ub) in zip(k,k[1:]):
            if t<=tb: v=(t-ta)/max(1e-6,tb-ta); v=v*v*(3-2*v); return ua+(ub-ua)*v
        return k[-1][1]
    def draw(s,cv,view,t):
        u=s.u(t)
        if u>=0.999: return
        dx,dy=s.d; px,py=-dy,dx; cs=[x*dx+y*dy for x in (0,W) for y in (0,H)]; s0,s1=min(cs)-40,max(cs)+40; sf=s0+(s1-s0)*u
        R=3*(W+H); cx,cy=dx*sf,dy*sf
        clip=skia.Path(); clip.moveTo(cx+px*R,cy+py*R); clip.lineTo(cx-px*R,cy-py*R); clip.lineTo(cx-px*R+dx*R,cy-py*R+dy*R); clip.lineTo(cx+px*R+dx*R,cy+py*R+dy*R); clip.close()
        cv.save(); cv.clipPath(clip,doAntiAlias=True); super().draw(cv,view,t); cv.restore()
        if 0.002<u<0.998:
            shp=skia.Path()
            for r in s.rings:
                pa,_=_path(view,r,True); shp.addPath(pa)
            cv.save(); cv.clipPath(shp,doAntiAlias=True)
            a0,a1=(cx+px*R,cy+py*R),(cx-px*R,cy-py*R)
            cv.drawLine(*a0,*a1,_st((118,185,0),0.55,28,12)); cv.drawLine(*a0,*a1,_st((255,255,255),0.95,5))
            cv.restore()

class DistLine(gt.Actor):
    z=14; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,fo=0.3,side=1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.font=skia.Font(K._tf("Fredoka",700),50); s.txt=f"{s.km:,} km"
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.55)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q); x1=x0+(x1-x0)*u; y1=y0+(y1-y0)*u
        d=_st((255,255,255),0.95*al,5.5); d.setPathEffect(skia.DashPathEffect.Make([16,10],(-t*48)%26))
        cv.drawLine(x0,y0,x1,y1,_st((0,0,0),0.4*al,10,4)); cv.drawLine(x0,y0,x1,y1,d)
        an=math.atan2(y1-y0,x1-x0)+math.pi/2
        for (x,y) in ((x0,y0),(x1,y1)): cv.drawLine(x-12*math.cos(an),y-12*math.sin(an),x+12*math.cos(an),y+12*math.sin(an),_st((118,225,60),0.95*al,4.0))
        if u>0.55:
            k=gt.clamp((u-0.55)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; tw=s.font.measureText(s.txt); oy=54*s.side
            for dx,dy,c,aa in ((2,3,(0,0,0),0.55),(0,0,(255,255,255),1.0)):
                cv.drawString(s.txt,mx-tw/2+dx,my+oy+16+dy,s.font,PR.P(c,aa*al*k))

class DinerBoothFX(gt.Actor):
    """Map-anchored glowing blueprint & diner neon outline at Berryessa Denny's in San Jose."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","diner"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 190.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.6))
        for k in range(3):
            ph=((t-s.t0)*0.85+k/3.0)%1.0; r=30+115*ph
            cv.drawCircle(x,y,r,_st((255,200,50),0.45*al*(1-ph),8,4))
        w0,h0=160*u,110*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-w0/2,y-h0/2,w0,h0),14,14)
        cv.drawRRect(rc,PR.P((12,24,44),0.88*al)); cv.drawRRect(rc,_st((118,225,60),0.95*al,4.0))
        if u>0.5:
            for j in range(-2,3):
                cv.drawLine(x-w0*0.36,y+j*16,x+w0*0.36,y+j*16,_st((118,225,60),0.55*al,2.2))

class ChipDieFX(gt.Actor):
    """On-map GPU processor die graphic anchored at Santa Clara with parallel core grid lighting up simultaneously."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","gpu"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 230.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.65)); S=115*u
        cv.drawRect(skia.Rect.MakeXYWH(x-S-6,y-S-6,2*S+12,2*S+12),PR.P((0,0,0),0.45*al,blur=10))
        cv.drawRect(skia.Rect.MakeXYWH(x-S,y-S,2*S,2*S),PR.P((18,32,28),0.92*al))
        cv.drawRect(skia.Rect.MakeXYWH(x-S,y-S,2*S,2*S),_st((118,235,60),0.95*al,4.5))
        for k in np.linspace(-0.8,0.8,9):
            p=k*S
            cv.drawLine(x+p,y-S-14,x+p,y-S,_st((255,215,80),0.9*al,3.2))
            cv.drawLine(x+p,y+S,x+p,y+S+14,_st((255,215,80),0.9*al,3.2))
            cv.drawLine(x-S-14,y+p,x-S,y+p,_st((255,215,80),0.9*al,3.2))
            cv.drawLine(x+S,y+p,x+S+14,y+p,_st((255,215,80),0.9*al,3.2))
        g_sz=S*1.55/6.0
        for r in range(6):
            for c in range(6):
                cx0=x-S*0.775+c*g_sz; cy0=y-S*0.775+r*g_sz
                pulse=0.55+0.45*math.sin((t-s.t0)*8.0+(r+c)*0.45)
                col=(int(60+120*pulse),int(175+75*pulse),int(40+60*pulse))
                cv.drawRect(skia.Rect.MakeXYWH(cx0+2,cy0+2,g_sz-4,g_sz-4),PR.P(col,0.92*al))

class TransPacificFlightFX(gt.Actor):
    """Cargo jet + glowing supply-chain arc between Santa Clara and Hsinchu, Taiwan."""
    z=22; qc_kind="region"; vehicle=True; wake=True; key=True
    def __init__(s,t0,t1,p0,p1,dur=2.2,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","flight"); s.p0=p0; s.p1=p1; s.dur=dur; s.fo=fo
        s.path=[lerp(p0,p1,u) for u in np.linspace(0,1,40)]
    def screen_px(s,view,t): return 110.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur))
        pts=[_sc(view,p) for p in s.path]
        n=max(2,int(round(len(pts)*max(0.05,u))))
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:n]: pa.lineTo(*q)
        cv.drawPath(pa,_st((118,235,60),0.45*al,16,8)); cv.drawPath(pa,_st((230,255,210),0.95*al,5.0))
        x,y=pts[n-1]; x0,y0=pts[max(0,n-2)]; an=math.degrees(math.atan2(y-y0,x-x0))
        cv.save(); cv.translate(x,y); cv.rotate(an); sc=1.25
        cv.scale(sc,sc)
        pl=skia.Path(); ps=[(38,0),(26,-5),(4,-6),(-10,-36),(-18,-36),(-11,-6),(-28,-5),(-35,-16),(-42,-16),(-38,0)]
        pl.moveTo(*ps[0])
        for q in ps[1:]: pl.lineTo(*q)
        for q in [(q[0],-q[1]) for q in ps[::-1][1:]]: pl.lineTo(*q)
        pl.close()
        cv.drawPath(pl,PR.P((0,0,0),0.4*al,blur=5)); cv.drawPath(pl,PR.P((250,252,255),al)); cv.restore()

class WaferFabFX(gt.Actor):
    """300mm silicon wafer graphic anchored at TSMC Hsinchu with laser lithography sweep."""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","wafer"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 210.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.6)); R=102*u
        cv.drawCircle(x,y+6,R,PR.P((0,0,0),0.45*al,blur=8))
        sh=skia.GradientShader.MakeLinear([(x-R,y-R),(x+R,y+R)],[skia.Color4f(0.18,0.45,0.78,0.92*al),skia.Color4f(0.45,0.85,0.98,0.92*al),skia.Color4f(0.15,0.32,0.62,0.92*al)],[0,0.5,1])
        cv.drawCircle(x,y,R,PR.P(shader=sh,a=1.0))
        cv.save()
        c=skia.Path(); c.addCircle(x,y,R*0.94); cv.clipPath(c,doAntiAlias=True)
        for g in np.linspace(-R,R,9):
            cv.drawLine(x+g,y-R,x+g,y+R,_st((220,245,255),0.45*al,1.6))
            cv.drawLine(x-R,y+g,x+R,y+g,_st((220,245,255),0.45*al,1.6))
        ly=y+math.sin((t-s.t0)*5.5)*R*0.75
        cv.drawLine(x-R,ly,x+R,ly,_st((120,255,140),0.85*al,8,4)); cv.drawLine(x-R,ly,x+R,ly,_st((255,255,255),0.95*al,2.5))
        cv.restore()
        cv.drawCircle(x,y,R,_st((255,255,255),0.95*al,3.5))

class AINetworkFX(gt.Actor):
    """Glowing green/cyan compute waves radiating between San Jose, Santa Clara, and Silicon Valley."""
    z=14; qc_kind="region"; phenomenon=True; wake=True
    def __init__(s,t0,t1,hubs,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","ainet"); s.hubs=hubs; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        pts=[_sc(view,h) for h in s.hubs]
        for i in range(len(pts)):
            for j in range(i+1,len(pts)):
                cv.drawLine(*pts[i],*pts[j],_st((118,235,60),0.38*al,10,5))
                d=_st((230,255,200),0.9*al,3.5); d.setPathEffect(skia.DashPathEffect.Make([14,10],(-t*60)%24))
                cv.drawLine(*pts[i],*pts[j],d)
        for x,y in pts:
            ph=((t-s.t0)*1.1)%1.0
            cv.drawCircle(x,y,24+95*ph,_st((118,235,60),0.65*al*(1-ph),5.0))
            cv.drawCircle(x,y,11,PR.P((118,235,60),al)); cv.drawCircle(x,y,11,_st((255,255,255),al,2.8))

# ---------------------------------------------------------------- actors
A=[]; GRN=(118,225,50); CYAN=(80,225,255); YEL=(255,214,40)
NUM=("scr",0.5,0.265)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)

# --- L01 hook: whole contiguous USA under waving US flag -> wipes west toward California; ring on San Jose
UCUT=WipeCut(-1.0,2.1,USA_RINGS,[(0.55,0.0),(1.55,1.0)],d=(-0.92,0.38),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.3,fo=0.15,**GCUT)
UTEX=skia.Image.fromarray(usflag.for_cutout(UCUT,USA_RINGS,M.merc),colorType=skia.kRGBA_8888_ColorType); UCUT.tex=UTEX; A.append(UCUT)
UCUT2=WipeCut(TOT-1.7,TOT+1.0,USA_RINGS,[(TOT-1.7,1.0),(TOT-0.35,0.0)],d=(-0.92,0.38),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.05,fo=0.3,**GCUT); UCUT2.tex=UTEX; A.append(UCUT2)
UL=dict(cap=0.036,tilt=-4.0,arrow=dict(to=(-119.5,36.8),off=(0,0),bend=-0.28,w=6,head=24))
A.append(GM.CountryLabel(-1.0,0.75,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(GM.CountryLabel(TOT-1.15,TOT+1.0,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(K.OpenRing(on("L01",3),b("L01",0.1),DENNYS,r=72,col=GRN,w=8))
A.append(FX.HeroFocus(on("L01",5),a("L02",0.35),[DENNYS_RING],dim=0.0,ring=False,closed=True,col=GRN,core=3.0,glow=12,tag="hook"))

# --- L02 Berryessa Denny's in San Jose; L03 1993 three engineers sketched NVIDIA over coffee
A.append(FX.HeroFocus(on("L02",3),b("L03",0.1),[DENNYS_RING],dim=0.24,ring=True,closed=True,col=GRN,tag="dennys"))
A.append(GM.CountryLabel(on("L02",6,0.04),b("L02",-0.15),"San Jose",(-121.8756,37.3925),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",6),beat_end=b("L02"),
                         arrow=dict(to=DENNYS,off=(0,0),bend=-0.25,w=5,head=18)))
A.append(GM.BigNum(on("L03",1),w("L03",5,-0.1),"1993",NUM,165,word=("L03",1),beat_end=w("L03",5)))
A.append(DinerBoothFX(on("L03",4),b("L03",0.15),DENNYS,tag="sketch"))

# --- L04 ~10 km west in Santa Clara; L05 graphics chip running thousands of calculations at once
A.append(DistLine(on("L04",1),b("L04",0.1),DENNYS,NV_HQ,side=1,tag="d_sc"))
A.append(GM.CountryLabel(on("L04",5,0.04),b("L04",-0.1),"Santa Clara",(-121.9675,37.402),cap=0.026,tilt=-4.0,stagger=0.03,word=("L04",5),beat_end=b("L04"),
                         arrow=dict(to=NV_HQ,off=(0,0),bend=0.25,w=5,head=18)))
A.append(FX.HeroFocus(on("L04",12),a("L06",0.4),[HQ_RING1,HQ_RING2],dim=0.22,ring=True,closed=True,col=GRN,tag="sc_hq"))
A.append(ChipDieFX(on("L05",1),a("L06",0.4),NV_HQ,tag="gpu"))

# --- L06 10,000 km across the Pacific; L07 Hsinchu, Taiwan (TSMC foundries)
A.append(TransPacificFlightFX(on("L06",3),a("L07",0.4),NV_HQ,HSINCHU,dur=2.2,tag="pac_out"))
A.append(GM.BigNum(on("L06",5),b("L06",-0.05),"10,000 km",NUM,165,word=("L06",5),beat_end=b("L06")))
A.append(FX.HeroFocus(on("L07",1),a("L08",0.4),[TSMC_RING],dim=0.24,ring=True,closed=True,col=CYAN,tag="tsmc"))
A.append(GM.CountryLabel(on("L07",1,0.04),b("L07",-0.15),"Hsinchu, Taiwan",(121.0114,24.786),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",1),beat_end=b("L07"),
                         arrow=dict(to=HSINCHU,off=(0,0),bend=-0.25,w=5,head=18)))

# --- L08 Even through Pacific typhoons, cleanrooms etch billions of transistors onto each wafer
TY_TRACK=[(123.2,22.4),(122.5,23.4),(122.0,24.5),(122.2,25.6)]
A.append(WFX.TyphoonSpiralFX(on("L08",2),a("L09",0.35),TY_TRACK,[(on("L08",2),0.0),(b("L08"),1.0)],r_km=85.0,tag="typhoon"))
A.append(WaferFabFX(on("L08",7),a("L09",0.35),HSINCHU,tag="wafer"))

# --- L09 Finished chips fly back to Santa Clara glass rings; L10 AI boom engine; L11 $4T payoff
A.append(TransPacificFlightFX(on("L09",1),w("L09",8,0.15),HSINCHU,NV_HQ,dur=1.5,tag="pac_back"))
A.append(FX.HeroFocus(on("L09",8),b("L10",0.15),[HQ_RING1,HQ_RING2],dim=0.24,ring=True,closed=True,col=GRN,tag="rings"))
A.append(AINetworkFX(on("L10",2),w("L11",8,0.1),[NV_HQ,DENNYS,(-121.945,37.382),(-121.905,37.372)],tag="ainet"))
A.append(GM.BigNum(on("L11",8),w("L11",10,0.25),"$4T",NUM,185,word=("L11",8),beat_end=b("L11")))
A.append(FX.HeroFocus(w("L11",8,-0.06),w("L11",10,0.25),[HQ_RING1,HQ_RING2,DENNYS_RING],dim=0.25,ring=True,closed=True,col=GRN,tag="payoff"))
A.append(FX.HeroFocus(w("L11",10,0.1),TOT-0.5,[DENNYS_RING],dim=0.0,ring=False,closed=True,col=GRN,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / city names on their spoken word (rule K)"),
    ("BigNum","number","year 1993, distance 10,000 km, and $4T valuation shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"San Jose","L03":"DinerBoothFX","L04":"Santa Clara",
    "L05":"ChipDieFX","L06":"TransPacificFlightFX&#pac_out","L07":"Hsinchu, Taiwan","L08":"TyphoonSpiralFX",
    "L09":"HeroFocus&#rings","L10":"AINetworkFX","L11":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(diner|Denny's|foundries|rings|giant)\b",actor="HeroFocus",exempt=("L01","L11"))
PAYOFF=dict(line="L11",word=8,tag="payoff")
PLACES=["Nvidia","San Jose","Santa Clara","Taiwan","Hsinchu"]
HISTORY={"L03":"1993 founding beat at Berryessa Denny's: the same roadside diner building still stands at 2655 Berryessa Rd in current imagery"}
IMAGERY_YEAR=2020

CAPS={
    "L01":["How did one","San Jose diner booth","build the world's","top chip company?"],
    "L02":["This is the","Berryessa Denny's","in San Jose, California."],
    "L03":["In 1993,","three engineers sketched","NVIDIA here over coffee."],
    "L04":["less than 10 km west","in Santa Clara,","they designed a","new processor:"],
    "L05":["a graphics chip","running thousands of","calculations at once."],
    "L06":["To build it,","NVIDIA looked ~10,000 km","across the Pacific,"],
    "L07":["to Hsinchu, Taiwan,","home of TSMC's","silicon foundries."],
    "L08":["Through Pacific typhoons,","cleanrooms etch billions","of transistors on wafers."],
    "L09":["Finished chips fly","back to Santa Clara's","glass headquarters."],
    "L10":["When the AI boom hit,","those chips became","the engine of AI."],
    "L11":["One roadside diner,","one ocean bridge,","a $4 trillion giant."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base"}
COVER_OK={
    "nam6":"trans-Pacific flight frames cross the open ocean over world4 (BMNG matched)",
    "sv11_hr":"dive/pull-back frames transition smoothly over nam6",
    "sv14_hr":"zoom-through edge frames feathered over sv11_hr",
    "sc16_hr":"close hold frames feathered over sv14_hr",
    "tw9_hr":"regional Taiwan frames feathered over world4/asia6",
    "hsin13_hr":"zoom-through frames feathered over tw9_hr",
    "hsin15_hr":"close Hsinchu fab frames feathered over hsin13_hr"
}
LAYERS=[
    ("world4",0,0,0),
    ("nam6",600,1400,0.04),
    ("tw9_hr",4000,9000,0.05),
    ("sv11_hr",18000,45000,0.05),
    ("hsin13_hr",80000,180000,0.05),
    ("sv14_hr",150000,320000,0.05),
    ("hsin15_hr",350000,650000,0.05),
    ("sc16_hr",550000,1100000,0.05)
]
BLURS=[(0.9,a("L02",0.6),4),(a("L04",0.05),a("L04",1.0),3),(a("L06",0.05),a("L06",1.5),4),(a("L07",0.05),a("L07",1.0),3),(a("L09",0.05),a("L09",1.5),4),(w("L11",10,0.15),TOT-0.15,4)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("nvidia-story",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=21,beat_snap=False),
    extra_sfx=[(0.95,"whooshL",-4),(a("L04"),"whoosh",-6),(a("L06"),"whooshL",-4),(a("L07"),"whoosh",-6),(a("L08"),"whoosh",-6),(a("L09"),"whooshL",-4),(w("L11",8),"ding",-4),(w("L11",10,0.15),"whooshL",-5)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["DINER TO","$4T CHIP GIANT"],hero="ChipDieFX + DistLine (San Jose Denny's to Santa Clara NVIDIA HQ)",t=None,view=(-121.922,37.379,16),label="Silicon Valley",
           why="title: How a Roadside Diner Built a $4 Trillion Chip Giant")
if __name__=="__main__": run(ep)
