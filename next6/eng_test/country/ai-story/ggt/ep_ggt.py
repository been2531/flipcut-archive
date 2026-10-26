"""ai-story — GGT map build t1 (2026-10-26 KST), ~42.04 s, Track 2: AI Trend / AI Story + Map.
Hook: contiguous United States with a circular neural wavefront spreading out of Dartmouth College (Hanover, New Hampshire), camera
drifts northeast toward New England and dives into Dartmouth Green; 1956 workshop (10 scientists coin 'Artificial Intelligence');
university lab arcs across North America; 2016 Google DeepMind in London (King's Cross) masters Go -> flies to Seoul (Four Seasons
Hotel) to defeat Lee Sedol 4-1; 2022 OpenAI in San Francisco's Mission District launches ChatGPT (100M users in 2 months); Abilene,
Texas gigawatt Stargate data centers rise; payoff on 'planet wired for AI'; loop back to frame 0."""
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
for n in ("FadeCut","RadialCut","HeroFocus","NeonTerr","GlowRoute","NeuralNodeFX","LabNetworkFX","GoBoardFX","FlightArcFX","ChatRippleFX","DataCenterFX","GlobalAIGridFX"):
    K.ROLL_SHAPES.add(n)

TRACK="ai"
COUNTRY="USA"
OPENING_STYLE=dict(
    flag="spreads out of Dartmouth (New Hampshire) as a circular cyan neural wavefront across the United States (recedes back at loop)",
    focus="pulsing cyan neural rings on Dartmouth College in New England (north-east)",
    camera="opens on the eastern/central United States (3,600 km frame, centred at -86W 40N) and pushes north-east into New Hampshire"
)
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & outlines
DART=(-72.2887,43.7044)           # Dartmouth Hall / Dartmouth Green, Hanover, NH
MIT=(-71.0942,42.3601)            # MIT, Cambridge, MA
CMU=(-79.9428,40.4432)            # CMU, Pittsburgh, PA
STAN=(-122.1697,37.4275)          # Stanford, CA
TOR=(-79.3957,43.6629)            # U of Toronto, ON
DEEPMIND=(-0.1260,51.5342)        # Google DeepMind, Pancras Square, King's Cross, London
SEOUL_GO=(126.9756,37.5707)       # Four Seasons Hotel Gwanghwamun, Seoul (2016 AlphaGo match)
OPENAI=(-122.4148,37.7623)        # OpenAI Pioneer Building, 3180 18th St, Mission District, SF
ABILENE=(-99.7450,32.4550)        # Stargate AI Data Center Campus, Abilene, TX

DART_RING=[(-72.2902,43.7055),(-72.2872,43.7055),(-72.2872,43.7032),(-72.2902,43.7032),(-72.2902,43.7055)]
DM_RING=[(-0.1280,51.5355),(-0.1240,51.5355),(-0.1240,51.5328),(-0.1280,51.5328),(-0.1280,51.5355)]
SEOUL_RING=[(126.9735,37.5720),(126.9775,37.5720),(126.9775,37.5692),(126.9735,37.5692),(126.9735,37.5720)]
OAI_RING=[(-122.4168,37.7636),(-122.4128,37.7636),(-122.4128,37.7610),(-122.4168,37.7610),(-122.4168,37.7636)]
ABI_RING=[(-99.760,32.466),(-99.730,32.466),(-99.730,32.444),(-99.760,32.444),(-99.760,32.466)]

USA_RINGS=[r for r in M.BYISO["USA"]["rings"] if len(r)>400 and np.asarray(r)[:,0].min()>-130]
def lerp(p,q,u): return (p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u)
def km(k,lat=40.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- camera (0 hard cuts, max zoom <= 8.0/s, longest still <= 1.2 s)
U0=V(-86.0,40.5,3500)                                           # distinct NE-biased opening view of USA
SEGS=[
    (0.0,0.95,V(-77.5,42.5,2200),"move"),                       # push NE toward New Hampshire
    (0.95,a("L02",0.65),V(-72.2887,43.7044,14.0),"move"),       # dive into Dartmouth College, Hanover, NH
    (a("L02",0.65),a("L03",0.0),V(-72.2887,43.7044,7.5),"drift"),
    (a("L03",0.0),a("L04",0.0),V(-72.2887,43.7044,3.8),"drift"),# L03 1956 workshop (10 scientists)
    (a("L04",0.0),a("L04",1.6),V(-84.0,41.0,1500),"move"),      # L04 widen across university labs (MIT, CMU, Toronto)
    (a("L04",1.6),a("L05",0.0),V(-72.0,43.0,1850),"drift"),
    (a("L05",0.0),w("L05",7,-0.25),V(-0.1260,51.5342,24.0),"move"), # L05 cross Atlantic to Google DeepMind in London
    (w("L05",7,-0.25),b("L05",-0.35),V(-0.1260,51.5342,11.5),"drift"),
    (b("L05",-0.35),w("L06",3,-0.15),V(126.9756,37.5707,28.0),"move"),# L06 fly to Seoul BEFORE 'Seoul' label
    (w("L06",3,-0.15),a("L07",0.0),V(126.9756,37.5707,18.0),"drift"),
    (a("L07",0.0),w("L07",4,-0.15),V(-122.4148,37.7623,22.0),"move"),# L07 fly to San Francisco BEFORE 'San Francisco' label
    (w("L07",4,-0.15),a("L08",0.0),V(-122.4148,37.7623,8.5),"drift"),
    (a("L08",0.0),b("L08",-0.35),V(-122.4148,37.7623,14.5),"drift"),# L08 100M users ripple
    (b("L08",-0.35),w("L09",2,-0.15),V(-99.7450,32.4550,24.0),"move"),# L09 move to Abilene BEFORE 'Abilene' label
    (w("L09",2,-0.15),b("L09",0.0),V(-99.7450,32.4550,11.5),"drift"),
    (b("L09",0.0),w("L10",9,-0.15),V(-95.0,36.5,1400),"move"),  # L10 pull out to continental AI network before 'planet'
    (w("L10",9,-0.15),w("L10",12,0.05),V(-94.2,36.8,1480),"drift"), # settled payoff on 'planet wired for AI'
    (w("L10",12,0.05),TOT,U0,"move"),                           # loop back to U0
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

class RadialCut(FadeCut):
    qc_kind="region"
    def __init__(s,t0,t1,shape,keys,origin,**kw):
        super().__init__(t0,t1,shape,**kw); s.keys=keys; s.origin=origin; s.rings_s=shape
    def u(s,t):
        k=s.keys
        if t<=k[0][0]: return k[0][1]
        for (ta,ua),(tb,ub) in zip(k,k[1:]):
            if t<=tb: v=(t-ta)/max(1e-6,tb-ta); v=1-(1-v)**2; return ua+(ub-ua)*v
        return k[-1][1]
    def draw(s,cv,view,t):
        u=s.u(t)
        if u<=0.001: return
        sh=skia.Path()
        for r in s.rings_s:
            P=[gt.scr(view,*p) for p in r]; pa=skia.Path(); pa.moveTo(*P[0])
            for q in P[1:]: pa.lineTo(*q)
            pa.close(); sh.addPath(pa)
        ox,oy=gt.scr(view,*s.origin); bb=sh.computeTightBounds()
        md=max(math.hypot(x-ox,y-oy) for x in (bb.left(),bb.right()) for y in (bb.top(),bb.bottom()))+12
        if u>=0.999: super().draw(cv,view,t); return
        rr=u*md; c=skia.Path(); c.addCircle(ox,oy,rr)
        cv.save(); cv.clipPath(c,doAntiAlias=True); super().draw(cv,view,t); cv.restore()
        al=s.life(t)
        cv.save(); cv.clipPath(sh,doAntiAlias=True)
        cv.drawCircle(ox,oy,rr,PR.P((80,225,255),0.5*al,stroke=18,blur=10)); cv.drawCircle(ox,oy,rr,PR.P((255,255,255),0.95*al,stroke=3.0))
        cv.restore()

class NeuralNodeFX(gt.Actor):
    """10 glowing scientist nodes arranged in a neural ring around Dartmouth Hall with synaptic connections firing."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,n=10,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","neural"); s.at=at; s.n=n; s.fo=fo
    def screen_px(s,view,t): return 220.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.65)); R=105*u
        pts=[(x+R*math.cos(2*math.pi*i/s.n+(t-s.t0)*0.35),y+R*math.sin(2*math.pi*i/s.n+(t-s.t0)*0.35)) for i in range(s.n)]
        for i in range(s.n):
            for j in range(i+1,s.n):
                if (i+j)%2==0:
                    cv.drawLine(*pts[i],*pts[j],_st((80,225,255),0.38*al,3.5,2))
        for px,py in pts:
            cv.drawCircle(px,py,11,PR.P((80,225,255),0.85*al,blur=5))
            cv.drawCircle(px,py,7,PR.P((255,255,255),al))

class LabNetworkFX(gt.Actor):
    """University lab network connecting Dartmouth, MIT, Toronto, and CMU."""
    z=14; qc_kind="region"; phenomenon=False; wake=True
    def __init__(s,t0,t1,nodes,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","labs"); s.nodes=nodes; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        pts=[_sc(view,p) for p in s.nodes]
        for i in range(len(pts)-1):
            d=_st((120,230,255),0.9*al,4.5); d.setPathEffect(skia.DashPathEffect.Make([14,10],(-t*45)%24))
            cv.drawLine(*pts[i],*pts[i+1],_st((0,0,0),0.35*al,9,4)); cv.drawLine(*pts[i],*pts[i+1],d)
        for x,y in pts:
            cv.drawCircle(x,y,14,PR.P((80,225,255),0.9*al)); cv.drawCircle(x,y,14,_st((255,255,255),al,3.0))

class GoBoardFX(gt.Actor):
    """Map-anchored Go board grid with black & white stones + glowing AlphaGo move highlight."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","goboard"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 210.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.55)); S=98*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-S,y-S,2*S,2*S),14,14)
        cv.drawRRect(rc,PR.P((0,0,0),0.45*al,blur=10))
        cv.drawRRect(rc,PR.P((218,176,108),0.94*al)); cv.drawRRect(rc,_st((255,255,255),0.9*al,3.5))
        for k in np.linspace(-0.72,0.72,5):
            p=k*S
            cv.drawLine(x+p,y-S*0.72,x+p,y+S*0.72,_st((50,35,18),0.75*al,2.0))
            cv.drawLine(x-S*0.72,y+p,x+S*0.72,y+p,_st((50,35,18),0.75*al,2.0))
        stones=[(-1,-1,0),(0,-1,1),(1,0,0),(-1,1,1),(0,0,0),(1,1,1),(0,1,0)]
        step=S*0.36
        for idx,(gx,gy,col) in enumerate(stones):
            if (t-s.t0)>idx*0.14:
                sx,sy=x+gx*step,y+gy*step
                c=(24,26,30) if col==0 else (245,247,250)
                cv.drawCircle(sx,sy,13,PR.P(c,al)); cv.drawCircle(sx,sy,13,_st((80,225,255) if idx==len(stones)-1 else (120,120,120),al,2.5))

class FlightArcFX(gt.Actor):
    """High-speed AI signal / flight arc connecting two global cities."""
    z=20; qc_kind="region"; vehicle=False; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,p0,p1,dur=1.4,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","arc"); s.p0=p0; s.p1=p1; s.dur=dur; s.fo=fo
        s.path=[lerp(p0,p1,u) for u in np.linspace(0,1,36)]
    def screen_px(s,view,t): return 120.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur)); pts=[_sc(view,p) for p in s.path]
        n=max(2,int(round(len(pts)*max(0.05,u))))
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:n]: pa.lineTo(*q)
        cv.drawPath(pa,_st((80,225,255),0.45*al,16,8)); cv.drawPath(pa,_st((255,255,255),0.95*al,5.0))
        hx,hy=pts[n-1]
        cv.drawCircle(hx,hy,22,PR.P((80,225,255),0.65*al,blur=8)); cv.drawCircle(hx,hy,10,PR.P((255,255,255),al))

class ChatRippleFX(gt.Actor):
    """Expanding emerald/cyan adoption waves from OpenAI in San Francisco."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","chat"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 260.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at)
        for i in range(4):
            ph=((t-s.t0)*0.85+i/4.0)%1.0; r=28+220*ph; aa=al*(1-ph)**1.2
            cv.drawCircle(x,y,r,_st((20,215,165),0.5*aa,12,6)); cv.drawCircle(x,y,r,_st((220,255,245),0.92*aa,3.5))
        cv.drawCircle(x,y,16,PR.P((20,215,165),al)); cv.drawCircle(x,y,16,_st((255,255,255),al,3.5))

class DataCenterFX(gt.Actor):
    """Illuminated gigawatt AI server hall array anchored at Abilene, Texas."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","dc"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 240.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.65))
        for r in range(2):
            for c in range(4):
                bx=x+(c-1.5)*64*u; by=y+(r-0.5)*76*u
                rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx-24*u,by-30*u,48*u,60*u),6,6)
                cv.drawRRect(rc,PR.P((14,28,48),0.92*al))
                cv.drawRRect(rc,_st((80,225,255),0.95*al,3.0))
                for l in range(-2,3):
                    ly=by+l*10*u; pulse=0.5+0.5*math.sin((t-s.t0)*9.0+c+l)
                    cv.drawLine(bx-16*u,ly,bx+16*u,ly,_st((int(80+170*pulse),235,255),0.9*al,2.4))

# ---------------------------------------------------------------- actors
A=[]; CYAN=(80,225,255); YEL=(255,214,40); GRN=(20,215,165)
NUM=("scr",0.5,0.265)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)

# --- L01 hook: circular cyan wavefront spreading from Dartmouth across USA
UCUT=RadialCut(-1.0,2.15,USA_RINGS,[(0.0,0.45),(0.95,1.0)],DART,minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.05,fo=0.4,**GCUT)
UTEX=skia.Image.fromarray(usflag.for_cutout(UCUT,USA_RINGS,M.merc),colorType=skia.kRGBA_8888_ColorType); UCUT.tex=UTEX; A.append(UCUT)
UCUT2=RadialCut(TOT-1.7,TOT+1.0,USA_RINGS,[(TOT-1.5,0.0),(TOT,0.45)],DART,minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.05,fo=0.3,**GCUT); UCUT2.tex=UTEX; A.append(UCUT2)
UL=dict(cap=0.036,tilt=-4.0,arrow=dict(to=(-72.3,43.7),off=(0,0),bend=0.28,w=6,head=24))
A.append(GM.CountryLabel(-1.0,0.8,"UNITED STATES",("scr",0.46,0.23),**UL))
A.append(GM.CountryLabel(TOT-1.15,TOT+1.0,"UNITED STATES",("scr",0.46,0.23),**UL))
A.append(K.OpenRing(on("L01",4),b("L01",0.1),DART,r=76,col=CYAN,w=8))
A.append(FX.HeroFocus(on("L01",8),a("L02",0.35),[DART_RING],dim=0.0,ring=False,closed=True,col=CYAN,core=3.0,glow=12,tag="hook"))

# --- L02 Dartmouth College in New Hampshire; L03 1956 ten scientists coin AI
A.append(FX.HeroFocus(on("L02",2),b("L03",0.15),[DART_RING],dim=0.24,ring=True,closed=True,col=CYAN,tag="dart"))
A.append(GM.CountryLabel(on("L02",2,0.04),b("L02",-0.1),"Dartmouth College",(-72.2887,43.7115),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",2),beat_end=b("L02"),
                         arrow=dict(to=DART,off=(0,0),bend=-0.25,w=5,head=18)))
A.append(GM.BigNum(on("L03",1),w("L03",7,-0.1),"1956",NUM,170,word=("L03",1),beat_end=w("L03",7)))
A.append(NeuralNodeFX(on("L03",2),a("L04",0.35),DART,n=10,tag="scientists"))

# --- L04 University labs network
A.append(LabNetworkFX(on("L04",2),a("L05",0.4),[DART,MIT,TOR,CMU],tag="labs"))

# --- L05 2016 Google DeepMind in London masters Go; L06 flies to Seoul to defeat Lee Sedol 4-1
A.append(FlightArcFX(a("L05",0.0),w("L05",7,0.1),DART,DEEPMIND,dur=1.2,tag="to_lon"))
A.append(GM.BigNum(on("L05",2),w("L05",7,-0.1),"2016",NUM,165,word=("L05",2),beat_end=w("L05",7)))
A.append(FX.HeroFocus(on("L05",5),b("L05",0.15),[DM_RING],dim=0.22,ring=True,closed=True,col=CYAN,tag="deepmind"))
A.append(GM.CountryLabel(on("L05",7,0.04),b("L05",-0.40),"London",(-0.1260,51.543),cap=0.026,tilt=-4.0,stagger=0.03,word=("L05",7),beat_end=b("L05"),
                         arrow=dict(to=DEEPMIND,off=(0,0),bend=-0.25,w=5,head=18)))
A.append(GoBoardFX(on("L05",10),a("L06",0.35),DEEPMIND,tag="go_lon"))

A.append(FlightArcFX(on("L06",1),w("L06",5,0.1),DEEPMIND,SEOUL_GO,dur=1.1,tag="to_seoul"))
A.append(GM.CountryLabel(on("L06",3,0.04),b("L06",-0.15),"Seoul",(126.955,37.585),cap=0.026,tilt=-4.0,stagger=0.03,word=("L06",3),beat_end=b("L06"),
                         arrow=dict(to=SEOUL_GO,off=(0,0),bend=0.25,w=5,head=18)))
A.append(GoBoardFX(on("L06",5),a("L07",0.4),SEOUL_GO,tag="go_seoul"))
A.append(GM.BigNum(on("L06",10),b("L06",-0.05),"4 - 1",NUM,175,word=("L06",10),beat_end=b("L06")))

# --- L07 Six years later in San Francisco OpenAI launches ChatGPT; L08 100M users in 2 months
A.append(FlightArcFX(a("L07",0.0),w("L07",6,0.1),SEOUL_GO,OPENAI,dur=1.3,tag="to_sf"))
A.append(FX.HeroFocus(on("L07",8),b("L08",0.15),[OAI_RING],dim=0.24,ring=True,closed=True,col=GRN,tag="openai"))
A.append(GM.CountryLabel(on("L07",4,0.04),b("L07",-0.15),"San Francisco",(-122.4148,37.772),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",4),beat_end=b("L07"),
                         arrow=dict(to=OPENAI,off=(0,0),bend=-0.25,w=5,head=18)))
A.append(ChatRippleFX(on("L07",10),a("L09",0.35),OPENAI,tag="chat"))
A.append(GM.BigNum(on("L08",6),b("L08",-0.05),"100M",NUM,185,word=("L08",6),beat_end=b("L08")))

# --- L09 Today in Abilene, Texas massive gigawatt data centers rise; L10 From one campus hall to a planet wired for AI
A.append(FX.HeroFocus(on("L09",2),b("L09",0.15),[ABI_RING],dim=0.24,ring=True,closed=True,col=CYAN,tag="abilene"))
A.append(GM.CountryLabel(on("L09",2,0.04),b("L09",-0.15),"Abilene, Texas",(-99.7450,32.472),cap=0.026,tilt=-4.0,stagger=0.03,word=("L09",2),beat_end=b("L09"),
                         arrow=dict(to=ABILENE,off=(0,0),bend=-0.25,w=5,head=18)))
A.append(DataCenterFX(on("L09",5),a("L10",0.35),ABILENE,tag="dc"))

A.append(LabNetworkFX(a("L10",0.0),w("L10",12,0.1),[DART,ABILENE,OPENAI,MIT],tag="us_grid"))
A.append(FX.HeroFocus(w("L10",9,-0.06),w("L10",12,0.2),[DART_RING,ABI_RING,OAI_RING],dim=0.22,ring=True,closed=True,col=CYAN,tag="payoff"))
A.append(FX.HeroFocus(w("L10",12,0.05),TOT-0.5,[DART_RING],dim=0.0,ring=False,closed=True,col=CYAN,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / city / campus names on their spoken word (rule K)"),
    ("BigNum","number","years 1956 / 2016, score 4-1, and 100M users shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"Dartmouth College","L03":"NeuralNodeFX","L04":"LabNetworkFX&#labs",
    "L05":"London","L06":"Seoul","L07":"San Francisco","L08":"BigNum&@L08",
    "L09":"Abilene, Texas","L10":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(Dartmouth|DeepMind|OpenAI|centers|planet)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L10",word=9,tag="payoff")
PLACES=["Dartmouth","London","Seoul","San Francisco","Abilene"]
HISTORY={
    "L03":"1956 Dartmouth Workshop was held in Dartmouth Hall on the historic Hanover campus, which stands unchanged today",
    "L05":"2016 AlphaGo match & DeepMind London headquarters in King's Cross",
    "L10":"1956 reference summarizes the Dartmouth Hall starting point"
}
IMAGERY_YEAR=2020

CAPS={
    "L01":["How did one","college summer workshop","spark the global","AI boom?"],
    "L02":["This is","Dartmouth College","in New Hampshire."],
    "L03":["In 1956,","10 scientists met here","and coined","'Artificial Intelligence.'"],
    "L04":["For decades,","progress moved slowly","across university labs."],
    "L05":["In 2016,","at DeepMind in London,","an AI mastered","the game of Go,"],
    "L06":["and flew to Seoul","to beat champion","Lee Sedol 4 to 1."],
    "L07":["Six years later,","in San Francisco,","OpenAI launched","ChatGPT to the world."],
    "L08":["In just two months,","it reached","100 million users."],
    "L09":["Today, in Abilene, Texas,","gigawatt data centers","train the next frontier."],
    "L10":["From one hall in 1956","to a planet","wired for AI."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base"}
COVER_OK={
    "nam6":"continental frames and transatlantic transitions over world4",
    "europe6":"transatlantic/Eurasian transition frames over world4",
    "asia6":"Asian flight frames over world4",
    "kor9":"Seoul zoom-in frames over asia6",
    "seoul_s2_12":"Seoul hold frames feathered over kor9",
    "nh11_hr":"New Hampshire zoom-in frames feathered over nam6",
    "dart15_hr":"Dartmouth campus frames feathered over nh11_hr",
    "lon11_hr":"London zoom-in frames feathered over europe6",
    "lon15_hr":"DeepMind King's Cross frames feathered over lon11_hr",
    "sv11_hr":"Bay Area zoom-in frames feathered over nam6",
    "sf15_hr":"San Francisco Mission District frames feathered over sv11_hr",
    "abi14_hr":"Abilene data center frames feathered over nam6"
}
LAYERS=[
    ("world4",0,0,0),
    ("nam6",600,1400,0.04),
    ("europe6",600,1400,0.04),
    ("asia6",600,1400,0.04),
    ("kor9",2500,5500,0.05),
    ("nh11_hr",18000,45000,0.05),
    ("lon11_hr",18000,45000,0.05),
    ("sv11_hr",18000,45000,0.05),
    ("seoul_s2_12",90000,170000,0.05),
    ("abi14_hr",120000,280000,0.05),
    ("dart15_hr",250000,550000,0.05),
    ("lon15_hr",250000,550000,0.05),
    ("sf15_hr",250000,550000,0.05)
]
BLURS=[(0.95,a("L02",0.55),4),(a("L04",0.05),a("L04",1.2),3),(a("L05",0.05),a("L05",1.3),4),(a("L06",0.05),a("L06",1.2),4),(a("L07",0.05),a("L07",1.4),4),(a("L09",0.05),a("L09",1.1),4),(w("L10",12,0.05),TOT-0.15,4)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("ai-story",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-c.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=22,beat_snap=False),
    extra_sfx=[(0.95,"whooshL",-4),(a("L04"),"whoosh",-6),(a("L05"),"whooshL",-4),(a("L06"),"whooshL",-4),(a("L07"),"whooshL",-4),(a("L09"),"whoosh",-5),(w("L10",9),"ding",-4),(w("L10",12,0.05),"whooshL",-5)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["WHERE AI","WAS BORN"],hero="NeuralNodeFX on Dartmouth College + cyan neural wavefront",t=None,view=(-72.2887,43.7044,5.5),label="Dartmouth, 1956",
           why="title: Where Was Artificial Intelligence Actually Born?")
if __name__=="__main__": run(ep)
