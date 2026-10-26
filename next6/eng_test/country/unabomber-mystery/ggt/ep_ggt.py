"""unabomber-mystery — GGT map build t1 (2026-10-26 KST), ~43.76 s, Track 3: Mystery Cases + Map.
Hook: north-western United States / Rocky Mountains wide view under the US flag, which wipes south-east from Montana toward Lake
Michigan (Chicago), while the camera pans east toward Chicago; May 1978 package at Northwestern University near Chicago; 17 years /
16 mail targets across America; postmark hub rings in Salt Lake City and San Francisco Bay Area; investigators map postmarks, flight
paths, and timber clues; realistic multi-layer mountain storm system (TyphoonSpiralFX) sweeps the Rockies; 1995 35,000-word manifesto
+ brother's linguistic phrase match; >2,000 km west to a remote forest outside Lincoln, Montana (3x4 m plywood cabin with no power/water);
payoff on 'one dot in the woods'; loop back to frame 0."""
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
for n in ("FadeCut","WipeCut","HeroFocus","NeonTerr","GlowRoute","DistLine","CaseMarkerFX","PostmarkHubFX","ForensicWebFX","TyphoonSpiralFX","ManifestoMatchFX","CabinBlueprintFX"):
    K.ROLL_SHAPES.add(n)

TRACK="mystery"
COUNTRY="USA"
OPENING_STYLE=dict(
    flag="US flag wipes from north-west (Montana Rockies) to south-east (Great Lakes / Chicago) with an amber forensic scan line",
    focus="amber forensic radar ring on Lincoln, Montana cabin in the northern Rockies",
    camera="opens high over the northern Rockies (-110W 45.5N, 2,600 km frame) and sweeps east-southeast toward Chicago"
)
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & outlines
CHICAGO=(-87.6753,42.0565)         # Northwestern University, Evanston / Chicago, IL (May 1978 first incident)
SLC=(-111.8910,40.7608)            # Salt Lake City, UT postmark hub
SF_BAY=(-122.2730,37.8715)         # Berkeley / San Francisco Bay Area postmark hub
DENVER=(-104.9903,39.7392)         # Denver, CO
ANN_ARBOR=(-83.7430,42.2808)       # Ann Arbor, MI
NEW_HAVEN=(-72.9223,41.3163)       # New Haven, CT
SACRAMENTO=(-121.4944,38.5816)     # Sacramento, CA
LINCOLN=(-112.6817,46.9056)        # Remote cabin site south of Lincoln, Montana

CHI_RING=[(-87.6780,42.0585),(-87.6725,42.0585),(-87.6725,42.0545),(-87.6780,42.0545),(-87.6780,42.0585)]
SLC_RING=[(-111.905,40.770),(-111.875,40.770),(-111.875,40.750),(-111.905,40.750),(-111.905,40.770)]
SF_RING=[(-122.285,37.880),(-122.260,37.880),(-122.260,37.862),(-122.285,37.862),(-122.285,37.880)]
CABIN_RING=[(-112.6835,46.9068),(-112.6798,46.9068),(-112.6798,46.9044),(-112.6835,46.9044),(-112.6835,46.9068)]

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))
def lerp(p,q,u): return (p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u)

USA_RINGS=[r for r in M.BYISO["USA"]["rings"] if len(r)>400 and np.asarray(r)[:,0].min()>-130]
def km(k,lat=42.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- camera (0 hard cuts, max zoom <= 8.0/s, longest still <= 1.2 s)
U0=V(-110.0,45.5,2600)                                           # distinct NW Rockies opening view of USA
SEGS=[
    (0.0,1.0,V(-98.0,43.5,2100),"move"),                         # sweep ESE from Rockies toward Great Lakes
    (1.0,a("L02",0.7),V(-87.6753,42.0565,16.0),"move"),          # dive into Chicago / Evanston university campus
    (a("L02",0.7),a("L03",0.25),V(-87.6753,42.0565,8.0),"drift"),# L02 May 1978 Chicago
    (a("L03",0.25),a("L03",1.85),V(-102.0,39.5,2200),"move"),    # L03 widen across Illinois to California (16 incidents)
    (a("L03",1.85),a("L04",0.0),V(-106.0,39.5,1750),"drift"),
    (a("L04",0.0),w("L04",7,-0.15),V(-111.8910,40.7608,32.0),"move"), # L04 zoom to Salt Lake City BEFORE label
    (w("L04",7,-0.15),w("L04",11,-0.15),V(-111.8910,40.7608,21.0),"drift"),
    (w("L04",11,-0.15),a("L05",0.0),V(-117.5,39.5,1350),"move"), # widen across Salt Lake City + San Francisco Bay Area
    (a("L05",0.0),a("L06",0.0),V(-113.0,42.5,1750),"drift"),     # L05 forensic map web across Western/Mountain US
    (a("L06",0.0),a("L07",0.0),V(-112.2,44.8,980),"drift"),      # L06 mountain storms sweep the Rockies
    (a("L07",0.0),a("L08",0.0),V(-100.0,42.0,2200),"move"),      # L07 1995 35,000-word manifesto across national network
    (a("L08",0.0),a("L09",0.0),V(-94.0,43.5,1300),"move"),       # L08 brother recognizes rare phrases (active zoom)
    (a("L09",0.0),w("L09",11,-0.20),V(-112.6817,46.9056,18.0),"move"), # L09 fly >2,000 km west to Lincoln, Montana BEFORE label
    (w("L09",11,-0.20),a("L10",0.0),V(-112.6817,46.9056,9.5),"drift"),
    (a("L10",0.0),a("L11",0.0),V(-112.6817,46.9056,4.2),"drift"),# L10 3x4m plywood cabin in the woods
    (a("L11",0.0),w("L11",11,-0.15),V(-112.6817,46.9056,7.5),"drift"),
    (w("L11",11,-0.15),w("L11",14,0.05),V(-112.6817,46.9056,8.0),"drift"), # settled payoff on 'dot in the woods'
    (w("L11",14,0.05),TOT,U0,"move"),                            # loop back to U0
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
    def __init__(s,t0,t1,shape,keys,d=(0.82,0.57),**kw):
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
            cv.drawLine(*a0,*a1,_st((255,180,50),0.55,28,12)); cv.drawLine(*a0,*a1,_st((255,255,255),0.95,5))
            cv.restore()

class DistLine(gt.Actor):
    z=14; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,fo=0.3,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.font=skia.Font(K._tf("Fredoka",700),50); s.txt=f"{s.km:,} km"
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.65)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q); x1=x0+(x1-x0)*u; y1=y0+(y1-y0)*u
        d=_st((255,214,60),0.95*al,5.5); d.setPathEffect(skia.DashPathEffect.Make([16,10],(-t*48)%26))
        cv.drawLine(x0,y0,x1,y1,_st((0,0,0),0.45*al,10,4)); cv.drawLine(x0,y0,x1,y1,d)
        an=math.atan2(y1-y0,x1-x0)+math.pi/2
        for (x,y) in ((x0,y0),(x1,y1)): cv.drawLine(x-12*math.cos(an),y-12*math.sin(an),x+12*math.cos(an),y+12*math.sin(an),_st((255,255,255),0.95*al,4.0))
        if u>0.55:
            k=gt.clamp((u-0.55)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; tw=s.font.measureText(s.txt); oy=52*s.side
            for dx,dy,c,aa in ((2,3,(0,0,0),0.55),(0,0,(255,255,255),1.0)):
                cv.drawString(s.txt,mx-tw/2+dx,my+oy+16+dy,s.font,PR.P(c,aa*al*k))

class CaseMarkerFX(gt.Actor):
    """Investigative forensic evidence markers pulsing at incident locations across the US."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,pts,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cases"); s.pts=pts; s.fo=fo
    def screen_px(s,view,t): return 180.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        for idx,p in enumerate(s.pts):
            dt=t-s.t0-idx*0.12
            if dt<=0: continue
            u=FX._ee(gt.clamp(dt/0.35)); x,y=_sc(view,p)
            ph=(dt*0.9)%1.0
            cv.drawCircle(x,y,18+65*ph,_st((255,170,40),0.55*al*(1-ph),4.5))
            cv.drawCircle(x,y,14*u,PR.P((235,65,50),0.92*al))
            cv.drawCircle(x,y,14*u,_st((255,255,255),al,3.0))

class PostmarkHubFX(gt.Actor):
    """Forensic postmark stamp rings & trajectory arcs at Salt Lake City and San Francisco Bay Area."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,hubs,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","hubs"); s.hubs=hubs; s.fo=fo
    def screen_px(s,view,t): return 200.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        for p in s.hubs:
            x,y=_sc(view,p)
            for r in (42,64):
                cv.drawCircle(x,y,r,_st((255,214,60),0.85*al,3.5))
            for k in range(-2,3):
                cv.drawLine(x+50,y+k*10,x+115,y+k*10,_st((255,214,60),0.75*al,2.5))

class ForensicWebFX(gt.Actor):
    """Triangulation lines connecting postmarks, flight paths, and the northern Rockies."""
    z=14; qc_kind="region"; phenomenon=False; wake=True
    def __init__(s,t0,t1,center,spokes,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","web"); s.c=center; s.sp=spokes; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        cx,cy=_sc(view,s.c); u=FX._ee(gt.clamp((t-s.t0)/0.8))
        for p in s.sp:
            px,py=_sc(view,p); ex,ey=px+(cx-px)*u,py+(cy-py)*u
            d=_st((255,190,60),0.85*al,4.0); d.setPathEffect(skia.DashPathEffect.Make([14,10],(-t*45)%24))
            cv.drawLine(px,py,ex,ey,_st((0,0,0),0.35*al,8,4)); cv.drawLine(px,py,ex,ey,d)
        cv.drawCircle(cx,cy,55*u,_st((255,90,60),0.8*al,4.0))

class ManifestoMatchFX(gt.Actor):
    """On-map forensic linguistics comparison card: two document columns with matching highlighted phrase bars."""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","match"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 240.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.6))
        for sgn in (-1,1):
            dx=sgn*78*u; rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x+dx-56*u,y-74*u,112*u,148*u),10,10)
            cv.drawRRect(rc,PR.P((0,0,0),0.45*al,blur=8))
            cv.drawRRect(rc,PR.P((242,238,226),0.95*al)); cv.drawRRect(rc,_st((60,70,85),0.9*al,2.5))
            for r in range(-4,5):
                ly=y+r*13*u; hl=(r in (-1,2))
                col=(255,185,40) if hl else (130,138,150)
                if hl:
                    cv.drawRect(skia.Rect.MakeXYWH(x+dx-44*u,ly-5*u,88*u,10*u),PR.P((255,214,60),0.85*al))
                cv.drawLine(x+dx-40*u,ly,x+dx+40*u,ly,_st((40,45,55) if hl else col,0.9*al,3.0 if hl else 2.2))
        cv.drawLine(x-30*u,y-13*u,x+30*u,y-13*u,_st((80,235,120),0.95*al,4.5))
        cv.drawLine(x-30*u,y+26*u,x+30*u,y+26*u,_st((80,235,120),0.95*al,4.5))

class CabinBlueprintFX(gt.Actor):
    """3x4 meter plywood cabin footprint diagram + dimension ticks anchored at Lincoln, Montana."""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cabin"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 210.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.6)); Wc,Hc=120*u,90*u
        rc=skia.Rect.MakeXYWH(x-Wc/2,y-Hc/2,Wc,Hc)
        cv.drawRect(rc,PR.P((0,0,0),0.5*al,blur=10))
        cv.drawRect(rc,PR.P((138,94,52),0.88*al))
        cv.drawRect(rc,_st((255,214,60),0.98*al,4.5))
        cv.drawLine(x-Wc/2,y,x+Wc/2,y,_st((255,255,255),0.55*al,2.0))

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(80,225,255)
NUM=("scr",0.5,0.265)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)

# --- L01 hook: NW Rockies opening under US flag -> wipes SE toward Chicago; radar ring on Lincoln, MT
UCUT=WipeCut(-1.0,2.15,USA_RINGS,[(0.55,0.0),(1.55,1.0)],d=(0.82,0.57),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.3,fo=0.15,**GCUT)
UTEX=skia.Image.fromarray(usflag.for_cutout(UCUT,USA_RINGS,M.merc),colorType=skia.kRGBA_8888_ColorType); UCUT.tex=UTEX; A.append(UCUT)
UCUT2=WipeCut(TOT-1.7,TOT+1.0,USA_RINGS,[(TOT-1.7,1.0),(TOT-0.35,0.0)],d=(0.82,0.57),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.05,fo=0.3,**GCUT); UCUT2.tex=UTEX; A.append(UCUT2)
UL=dict(cap=0.036,tilt=-4.0,arrow=dict(to=(-112.68,46.9),off=(0,0),bend=-0.28,w=6,head=24))
A.append(GM.CountryLabel(-1.0,0.75,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(GM.CountryLabel(TOT-1.15,TOT+1.0,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(K.OpenRing(on("L01",3),b("L01",0.1),LINCOLN,r=76,col=ORG,w=8))
A.append(FX.HeroFocus(on("L01",12),a("L02",0.35),[CABIN_RING],dim=0.0,ring=False,closed=True,col=YEL,core=3.0,glow=12,tag="hook"))

# --- L02 May 1978 package at university near Chicago
A.append(FX.HeroFocus(on("L02",5),b("L02",0.15),[CHI_RING],dim=0.22,ring=True,closed=True,col=ORG,tag="chi"))
A.append(GM.BigNum(on("L02",2),w("L02",9,-0.1),"May 1978",NUM,155,word=("L02",2),beat_end=w("L02",9)))
A.append(GM.CountryLabel(on("L02",12,-0.18),b("L02",0.15),"Chicago",(-87.6753,42.069),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",12),beat_end=b("L02"),
                         arrow=dict(to=CHICAGO,off=(0,0),bend=-0.25,w=5,head=18)))
A.append(CaseMarkerFX(on("L02",5),a("L03",0.35),[CHICAGO],tag="case1"))

# --- L03 Over 17 years, 16 mail bombs struck targets from Illinois to California
A.append(GM.BigNum(on("L03",1),w("L03",6,-0.1),"17 YEARS",NUM,165,word=("L03",1),beat_end=w("L03",6)))
A.append(CaseMarkerFX(on("L03",3),a("L04",0.35),[CHICAGO,ANN_ARBOR,NEW_HAVEN,DENVER,SLC,SF_BAY,SACRAMENTO],tag="cases16"))

# --- L04 Hub cities Salt Lake City and San Francisco Bay Area
A.append(PostmarkHubFX(on("L04",2),a("L05",0.35),[SLC,SF_BAY],tag="hubs"))
A.append(GM.CountryLabel(on("L04",7,0.04),w("L04",11,-0.35),"Salt Lake City",(-111.8910,40.805),cap=0.026,tilt=-4.0,stagger=0.03,word=("L04",7),beat_end=b("L04"),
                         arrow=dict(to=SLC,off=(0,0),bend=-0.25,w=5,head=18)))

# --- L05 Investigators mapped every postmark, flight path, and timber clue; L06 mountain storms swept the Rockies
A.append(ForensicWebFX(on("L05",1),a("L07",0.35),LINCOLN,[CHICAGO,SLC,SF_BAY,SACRAMENTO,DENVER],tag="web"))
ROCKY_STORM=[(-114.5,44.0),(-113.5,45.2),(-112.5,46.5),(-111.5,47.5)]
A.append(WFX.TyphoonSpiralFX(on("L06",2),a("L07",0.35),ROCKY_STORM,[(on("L06",2),0.0),(b("L06"),1.0)],r_km=115.0,tag="storm"))

# --- L07 In 1995, a 35,000-word manifesto sent to national newspapers; L08 brother recognized rare phrases
A.append(GM.BigNum(on("L07",1),w("L07",6,-0.1),"1995",NUM,170,word=("L07",1),beat_end=w("L07",6)))
A.append(ManifestoMatchFX(on("L07",6),a("L09",0.35),(-98.0,42.0),tag="match"))

# --- L09 Leading agents >2,000 km west to Lincoln, Montana; L10 3x4m plywood cabin; L11 payoff dot in the woods
A.append(DistLine(on("L09",2),b("L09",0.1),CHICAGO,LINCOLN,side=-1,tag="d_linc"))
A.append(GM.CountryLabel(on("L09",11,0.04),b("L09",-0.15),"Lincoln, Montana",(-112.6817,46.924),cap=0.026,tilt=-4.0,stagger=0.03,word=("L09",11),beat_end=b("L09"),
                         arrow=dict(to=LINCOLN,off=(0,0),bend=-0.25,w=5,head=18)))
A.append(FX.HeroFocus(on("L09",9),b("L10",0.15),[CABIN_RING],dim=0.25,ring=True,closed=True,col=YEL,tag="cabin_hero"))
A.append(CabinBlueprintFX(on("L10",3),w("L11",11,0.1),LINCOLN,tag="cabin_bp"))
A.append(GM.BigNum(on("L10",3),b("L10",-0.05),"3 x 4 m",NUM,170,word=("L10",3),beat_end=b("L10")))

A.append(FX.HeroFocus(w("L11",11,-0.06),w("L11",14,0.2),[CABIN_RING],dim=0.26,ring=True,closed=True,col=YEL,tag="payoff"))
A.append(FX.HeroFocus(w("L11",14,0.05),TOT-0.5,[CABIN_RING],dim=0.0,ring=False,closed=True,col=YEL,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / city / town names on their spoken word (rule K)"),
    ("BigNum","number","dates May 1978 / 1995, span 17 YEARS, and 3x4 m cabin size shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"Chicago","L03":"CaseMarkerFX&#cases16","L04":"Salt Lake City",
    "L05":"ForensicWebFX","L06":"TyphoonSpiralFX","L07":"ManifestoMatchFX","L08":"ManifestoMatchFX",
    "L09":"Lincoln, Montana","L10":"CabinBlueprintFX","L11":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(cabin|forest|woods)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L11",word=11,tag="payoff")
PLACES=["Chicago","Salt Lake City","San Francisco","Lincoln","Montana"]
HISTORY={
    "L02":"1978 Northwestern campus incident near Chicago: university campus layout remains in the same location",
    "L07":"1995 manifesto publication beat shown over continental map"
}
IMAGERY_YEAR=2020

CAPS={
    "L01":["How did the FBI","track an unseen suspect","to one tiny","mountain cabin?"],
    "L02":["In May 1978,","a mysterious package","appeared at a university","near Chicago."],
    "L03":["Over 17 years,","16 mail devices","struck from Illinois","to California."],
    "L04":["Several were mailed","from hubs like","Salt Lake City and","the SF Bay Area."],
    "L05":["Investigators mapped","every postmark,","flight path, and clue."],
    "L06":["Even as mountain storms","swept the Rockies,","one clue stood out."],
    "L07":["In 1995,","a 35,000-word essay","was sent to","national newspapers."],
    "L08":["A man recognized","its rare phrases","as his estranged","brother's writing,"],
    "L09":["leading agents","over 2,000 km west","to a forest near","Lincoln, Montana."],
    "L10":["There stood a","3-by-4-meter cabin","with no electricity","or running water."],
    "L11":["17 years of clues,","solved by one letter","and one dot","in the woods."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base"}
COVER_OK={
    "nam6":"continental US frames over world4",
    "chi11_hr":"Chicago zoom-in frames feathered over nam6",
    "chi15_hr":"Evanston/Chicago campus hold frames feathered over chi11_hr",
    "slc12_hr":"Salt Lake City frames feathered over nam6",
    "sv11_hr":"Bay Area frames feathered over nam6",
    "mt11_hr":"Montana Rockies frames feathered over nam6",
    "linc15_hr":"Lincoln Montana forest cabin frames feathered over mt11_hr"
}
LAYERS=[
    ("world4",0,0,0),
    ("nam6",600,1400,0.04),
    ("chi11_hr",18000,45000,0.05),
    ("mt11_hr",18000,45000,0.05),
    ("sv11_hr",18000,45000,0.05),
    ("slc12_hr",55000,130000,0.05),
    ("chi15_hr",220000,500000,0.05),
    ("linc15_hr",220000,500000,0.05)
]
BLURS=[(1.0,a("L02",0.6),4),(a("L03",0.05),a("L03",1.3),3),(a("L04",0.05),w("L04",7,-0.2),4),(a("L07",0.05),a("L07",1.0),3),(a("L09",0.05),w("L09",11,-0.25),4),(w("L11",14,0.05),TOT-0.15,4)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("unabomber-mystery",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=23,beat_snap=False),
    extra_sfx=[(1.0,"whooshL",-4),(a("L03"),"whoosh",-6),(a("L04"),"whoosh",-5),(a("L06"),"whoosh",-6),(a("L09"),"whooshL",-4),(w("L11",11),"ding",-4),(w("L11",14,0.05),"whooshL",-5)],
    flashes=[],transitions=[],vign=0.26,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["18-YEAR MYSTERY","ONE TINY CABIN"],hero="CabinBlueprintFX + HeroFocus on the remote forest cabin in Lincoln, Montana",t=None,view=(-112.6817,46.9056,4.5),label="Lincoln, Montana",
           why="title: How One Tiny Cabin Solved an 18-Year FBI Mystery")
if __name__=="__main__": run(ep)
