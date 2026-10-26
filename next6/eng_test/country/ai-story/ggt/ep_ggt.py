"""ai-story — GGT map build t4 (2026-10-26 KST), ~42.04 s, Track 2: AI Trend / AI Story + Map.
Upgraded with cinema_fx.py Documentary Archival & Tech HUD Visuals (Johnny Harris / Vox / ColdFusion style):
- Firefly-Cartography dark spotlight grading (CinemaSpotlightFX) so glowing buildings, flight arcs, and 800-820px HUD cards pop with
  dramatic contrast while the spotlit satellite building roofs remain crystal clear.
- Beat 1 (L02-L03 1956 Dartmouth Workshop): 10 glowing scientist nodes around Dartmouth Hall + 800px Tactile 1956 Archival Typewritten
  Proposal Dossier Card (aged paper grain, yellow highlighter over '"ARTIFICIAL INTELLIGENCE"', red 'COINED 1956' stamp, McCarthy/Minsky/Shannon).
- Beat 2 (L04-L05 Wide North Atlantic Arc): Wide North Atlantic view (w=3,400 km) with university lab nodes and multi-strand cyan/gold
  transatlantic neural arc ('DARTMOUTH -> LONDON').
- Beat 3 (L05 2016 London DeepMind): 800px 5-Layer Deep RL & Monte Carlo Tree Search HUD Card below DeepMind King's Cross with glowing
  gold winning trajectory and 'WIN PROBABILITY: 99.8%' badge.
- Beat 4 (L06 2016 Seoul AlphaGo Match): 800px Championship Match Broadcast HUD below Four Seasons Seoul with a 3D-shaded kaya-wood
  19x19 Go board, glowing cyan Move 37 stone, and 'SEOUL 2016 · ALPHAGO [4] - [1] LEE SEDOL' scoreboard.
- Beat 5 (L07-L08 2022 San Francisco OpenAI): 820px Dark-Mode ChatGPT UI Window & Viral Adoption Chart Card ('TIME TO 100M USERS:
  NETFLIX 10Y · INSTAGRAM 2.5Y · CHATGPT 2 MOS').
- Beat 6 (L09 Abilene, Texas): 820px Hyperscale 1.2 GW Stargate AI Data Center & Power Grid HUD ('1.2 GIGAWATTS = 1,000,000 HOMES')."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, cinema_fx as CFX, usflag
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H,clamp
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("FadeCut","RadialCut","HeroFocus","NeonTerr","GlowRoute","CinemaSpotlightFX","DartmouthWorkshopFX","LabNetworkFX","DeepMindNeuralTreeFX","GoBoardFX","FlightArcFX","ChatPromptFX","DataCenterFX"):
    K.ROLL_SHAPES.add(n)

TRACK="ai"
COUNTRY="USA"
OPENING_STYLE=dict(
    flag="spreads out of Dartmouth (New Hampshire) as a circular cyan neural wavefront across the United States (recedes back at loop)",
    focus="pulsing cyan neural rings on Dartmouth College in New England (north-east)",
    camera="opens on the eastern/central United States (3,500 km frame, centred at -86W 40.5N) and pushes north-east into New Hampshire"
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
def lerp_short(p,q,u):
    dlon=((q[0]-p[0]+180.0)%360.0)-180.0
    lon=((p[0]+dlon*u+180.0)%360.0)-180.0
    lat=p[1]+(q[1]-p[1])*u+4.5*math.sin(math.pi*u)
    return (lon,lat)
def km(k,lat=40.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera
U0=V(-86.0,40.5,3500)
SEGS=[
    (0.0,0.95,V(-77.5,42.5,2200),"move"),                         # push NE toward New Hampshire
    (0.95,a("L02",0.65),V(-72.2887,43.7044,14.0),"move"),         # dive into Dartmouth College, Hanover, NH
    (a("L02",0.65),a("L03",0.0),V(-72.2887,43.7044,8.5),"drift"),
    (a("L03",0.0),a("L04",0.0),V(-72.2887,43.7044,5.5),"drift"),  # L03 1956 workshop (10 scientists + archival proposal dossier)
    (a("L04",0.0),a("L04",1.6),V(-75.5,42.5,1100),"move"),        # L04 widen across university labs (MIT, CMU, Toronto)
    # True Ballistic Transatlantic Transition: North America -> North Atlantic (w=3,400 km) -> London DeepMind
    (a("L04",1.6),a("L05",0.05),V(-36.0,47.5,3400),"move"),       # Stage 1: wide North Atlantic view showing flight arc
    (a("L05",0.05),w("L05",7,-0.15),V(-0.1260,51.5342,24.0),"move"),# Stage 2: dive into Google DeepMind in London BEFORE label
    (w("L05",7,-0.15),w("L05",9,0.0),V(-0.1260,51.5342,18.0),"drift"),
    # True Ballistic London -> Seoul: zoom out over Eurasia (w=2,750 km) -> dive into Seoul
    (w("L05",9,0.0),b("L05",-0.25),V(58.0,46.0,2750),"move"),     # Stage 1: zoom out to wide Eurasian view (w=2,750 km)
    (b("L05",-0.25),w("L06",8,0.0),V(126.9756,37.5707,28.0),"move"),# Stage 2: dive into Seoul
    (w("L06",8,0.0),w("L06",10,0.0),V(126.9756,37.5707,22.0),"drift"),
    # True Ballistic Seoul -> San Francisco across the Pacific (w=2,750 km at 180 deg)
    (w("L06",10,0.0),a("L07",0.35),V(175.0,38.0,2750),"move"),    # Stage 1: zoom out over North Pacific (w=2,750 km)
    (a("L07",0.35),w("L07",8,0.0),V(-122.4148,37.7623,24.0),"move"),# Stage 2: dive into SF Mission District
    (w("L07",8,0.0),a("L08",0.0),V(-122.4148,37.7623,12.5),"drift"),
    (a("L08",0.0),w("L08",6,0.0),V(-122.4148,37.7623,18.0),"drift"),# L08 100M users ripple
    # True Ballistic SF -> Abilene, Texas: zoom out over American Southwest (w=1,050 km) -> dive into Abilene
    (w("L08",6,0.0),a("L09",0.0),V(-111.0,35.2,1050),"move"),     # Stage 1: wide American Southwest arc (w=1,050 km)
    (a("L09",0.0),w("L09",4,0.0),V(-99.7450,32.4550,24.0),"move"),# Stage 2: dive into Abilene
    (w("L09",4,0.0),b("L09",0.0),V(-99.7450,32.4550,12.5),"drift"),
    (b("L09",0.0),w("L10",9,-0.15),V(-95.0,36.5,1400),"move"),    # L10 pull out to continental AI network before 'planet'
    (w("L10",9,-0.15),w("L10",12,0.05),V(-94.2,36.8,1480),"drift"), # settled payoff on 'planet wired for AI'
    (w("L10",12,0.05),TOT,U0,"move"),                             # loop back to U0
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Bespoke Documentary Graphics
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

class DartmouthWorkshopFX(gt.Actor):
    """Beat 1 (L03): 10 glowing scientist nodes around Dartmouth Hall + 800px Tactile 1956 Archival Typewritten Proposal Dossier below."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 235)
    def __init__(s,t0,t1,at,n=10,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","neural"); s.at=at; s.n=n; s.fo=fo
        s.f_hdr=CFX._font("Fredoka",700,22)
        s.f_hl=CFX._font("Fredoka",700,26)
        s.f_sub=CFX._font("Fredoka",600,18)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.55)); R=108*u
        pts=[(x+R*math.cos(2*math.pi*i/s.n+(t-s.t0)*0.32),y+R*math.sin(2*math.pi*i/s.n+(t-s.t0)*0.32)) for i in range(s.n)]
        for i in range(s.n):
            for j in range(i+1,s.n):
                if (i+j)%3==0:
                    cv.drawLine(*pts[i],*pts[j],_st((80,225,255),0.38*al,2.5))
        for px,py in pts:
            cv.drawCircle(px,py,13,PR.P((80,225,255),0.88*al,blur=5))
            cv.drawCircle(px,py,8,PR.P((255,255,255),al))
        # 800px Tactile 1956 Archival Typewritten Proposal Dossier Card below Dartmouth Hall
        cx,cy=W/2,y+s.callout_offset[1]+15
        cv.drawLine(x,y+R,cx,cy-110*u,_st((80,225,255),0.55*al,8,4))
        cv.drawLine(x,y+R,cx,cy-110*u,_st((255,255,255),0.95*al,3.5))
        W_c,H_c=800*u,220*u
        cv.save(); cv.translate(cx,cy); cv.rotate(-1.2)
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,H_c),12,12)
        cv.drawRRect(rc,PR.P((0,0,0),0.62*al,blur=14))
        cv.save(); cv.clipRRect(rc,doAntiAlias=True)
        cv.drawImageRect(CFX.paper_tex("manila"),skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,H_c),skia.SamplingOptions(),PR.P((255,255,255),0.98*al))
        cv.drawRect(skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,48*u),PR.P((22,30,44),0.95*al))
        cv.restore()
        cv.drawRRect(rc,_st((90,76,55),0.95*al,3.5))
        if u>0.6:
            CFX._cstr(cv,"DARTMOUTH COLLEGE ARCHIVE · HANOVER, NH · SUMMER 1956",0,-H_c/2+32,s.f_hdr,(255,214,60),al)
            CFX._lstr(cv,"PROPOSAL: A 2-MONTH, 10-MAN STUDY OF:",-W_c/2+32,-H_c/2+82,s.f_sub,(45,50,60),al)
            # Sweeping bright yellow highlighter over '"ARTIFICIAL INTELLIGENCE"'
            hw=510*FX._ee(gt.clamp((t-s.t0-0.2)/0.45))
            cv.drawRect(skia.Rect.MakeXYWH(-W_c/2+28,-H_c/2+96,hw,52),PR.P((255,226,36),0.95*al))
            CFX._lstr(cv,'"ARTIFICIAL INTELLIGENCE"',-W_c/2+42,-H_c/2+132,s.f_hl,(15,18,24),al)
            CFX._lstr(cv,"J. McCARTHY · M. MINSKY · N. ROCHESTER · C. SHANNON",-W_c/2+32,-H_c/2+182,s.f_sub,(65,70,82),al)
            CFX.draw_stamp(cv,W_c/2-135,18,"TERM COINED",col=(195,30,30),al=al,tilt=-8.0,w=215,h=50,sz=24)
        cv.restore()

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

class DeepMindNeuralTreeFX(gt.Actor):
    """Beat 3 (L05 London DeepMind): 800px 5-Layer Deep RL & Monte Carlo Search HUD Card below DeepMind King's Cross."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 230)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","dmtree"); s.at=at; s.fo=fo
        s.f_hdr=CFX._font("Fredoka",700,23)
        s.f_sub=CFX._font("Fredoka",700,18)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.45))
        cx,cy=W/2,by+s.callout_offset[1]+15
        cv.drawLine(bx,by+34,cx,cy-118*u,_st((80,225,255),0.55*al,10,4))
        cv.drawLine(bx,by+34,cx,cy-118*u,_st((255,255,255),0.95*al,3.5))
        W_c,H_c=800*u,235*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-W_c/2,cy-H_c/2,W_c,H_c),16,16)
        cv.drawRRect(rc,PR.P((0,0,0),0.65*al,blur=14))
        cv.drawRRect(rc,PR.P((12,24,42),0.96*al)); cv.drawRRect(rc,_st((80,225,255),0.96*al,4.0))
        if u>0.6:
            CFX._cstr(cv,"GOOGLE DEEPMIND · LONDON · ALPHAGO NEURAL ENGINE",cx,cy-H_c/2+36,s.f_hdr,(80,235,255),al)
            # 5-Layer Deep Neural Network on left/center of card
            layers_x=[cx-W_c/2+75+i*108 for i in range(5)]
            layers_n=[3,4,5,4,2]
            win_idx=[1,2,2,1,0]
            nodes=[]
            for lx,n in zip(layers_x,layers_n):
                ys=[cy+12+(i-(n-1)/2.0)*28 for i in range(n)]
                nodes.append([(lx,yy) for yy in ys])
            for l_i in range(4):
                for ia,pa in enumerate(nodes[l_i]):
                    for ib,pb in enumerate(nodes[l_i+1]):
                        win=(ia==win_idx[l_i] and ib==win_idx[l_i+1])
                        col=(255,214,60) if win else (70,175,245)
                        cv.drawLine(*pa,*pb,_st(col,(0.98 if win else 0.28)*al,4.5 if win else 1.8))
            for l_i,col_nodes in enumerate(nodes):
                for idx_n,(px,py) in enumerate(col_nodes):
                    win=(idx_n==win_idx[l_i])
                    cv.drawCircle(px,py,9.5 if win else 7.5,PR.P((255,214,60) if win else (80,225,255),al))
                    cv.drawCircle(px,py,9.5 if win else 7.5,_st((255,255,255),al,2.0))
            # Right side: Policy / Value Network Win Probability Gauge
            rx=cx+W_c/2-135
            pl1=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(rx-110,cy-36,220,44),22,22)
            cv.drawRRect(pl1,PR.P((20,185,120),0.95*al)); cv.drawRRect(pl1,_st((255,255,255),0.9*al,2.5))
            CFX._cstr(cv,"WIN PROB: 99.8%",rx,cy-7,s.f_sub,(255,255,255),al)
            pl2=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(rx-110,cy+22,220,42),21,21)
            cv.drawRRect(pl2,PR.P((25,40,68),0.95*al)); cv.drawRRect(pl2,_st((255,214,60),0.9*al,2.5))
            CFX._cstr(cv,"30M MOVES LEARNED",rx,cy+50,CFX._font("Fredoka",700,16),(255,214,60),al)

class GoBoardFX(gt.Actor):
    """Beat 4 (L06 Seoul ONLY): 800px Championship Match Broadcast HUD (3D Kaya-Wood 19x19 Go Board + Move 37 + Scoreboard)."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 230)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","goboard"); s.at=at; s.fo=fo
        s.f_hdr=CFX._font("Fredoka",700,24)
        s.f_sc=CFX._font("Fredoka",700,28)
        s.f_sub=CFX._font("Fredoka",700,18)
    def screen_px(s,view,t): return 390.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.45))
        cx,cy=W/2,by+s.callout_offset[1]+15
        cv.drawLine(bx,by+32,cx,cy-122*u,_st((80,225,255),0.55*al,10,4))
        cv.drawLine(bx,by+32,cx,cy-122*u,_st((255,255,255),0.95*al,3.5))
        W_c,H_c=800*u,245*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-W_c/2,cy-H_c/2,W_c,H_c),16,16)
        cv.drawRRect(rc,PR.P((0,0,0),0.65*al,blur=14))
        cv.drawRRect(rc,PR.P((14,22,36),0.96*al)); cv.drawRRect(rc,_st((255,214,60),0.96*al,4.0))
        # Left: Rich Kaya-Wood 19x19 Go Board (205x205 px) with 3D Specular Stones & Glowing Move 37
        gx,gy=cx-W_c/2+130*u,cy; S=98*u
        b_rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(gx-S,gy-S,2*S,2*S),10,10)
        cv.drawRRect(b_rc,PR.P((222,178,104),0.98*al)); cv.drawRRect(b_rc,_st((125,85,38),0.95*al,3.5))
        grid_ks=np.linspace(-0.78,0.78,7)
        for k in grid_ks:
            p=k*S
            cv.drawLine(gx+p,gy-S*0.78,gx+p,gy+S*0.78,_st((48,32,14),0.82*al,2.0))
            cv.drawLine(gx-S*0.78,gy+p,gx+S*0.78,gy+p,_st((48,32,14),0.82*al,2.0))
        stones=[(-2,-2,0),(-1,-2,1),(1,-1,0),(-2,1,1),(0,0,0),(2,1,1),(1,2,0),(-1,2,1),(2,-1,0)]
        step=(grid_ks[1]-grid_ks[0])*S
        for idx,(ix,iy,col) in enumerate(stones):
            sx,sy=gx+ix*step,gy+iy*step
            c=(22,25,30) if col==0 else (246,248,252)
            cv.drawCircle(sx+2,sy+3,12.5,PR.P((0,0,0),0.4*al,blur=3))
            cv.drawCircle(sx,sy,12.5,PR.P(c,al))
            cv.drawCircle(sx-4,sy-4,3.5,PR.P((255,255,255),(0.35 if col==0 else 0.85)*al))
            if idx==len(stones)-1:
                cv.drawCircle(sx,sy,19,_st((80,235,255),0.95*al,4.0,3))
                cv.drawCircle(sx,sy,12.5,_st((80,235,255),al,3.2))
        # Right: Seoul 2016 Championship Scoreboard
        if u>0.6:
            tx0=cx-W_c/2+255
            CFX._lstr(cv,"SEOUL 2016 · WORLD CHAMPIONSHIP MATCH",tx0,cy-H_c/2+44,s.f_hdr,(255,214,60),al)
            # Scoreboard rows
            r1=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(tx0,cy-42,510,48),10,10)
            cv.drawRRect(r1,PR.P((22,44,68),0.95*al)); cv.drawRRect(r1,_st((80,225,255),0.9*al,2.5))
            CFX._lstr(cv,"ALPHAGO (DEEPMIND AI)",tx0+18,cy-10,s.f_sub,(80,235,255),al)
            CFX._lstr(cv,"4 WINS",tx0+395,cy-8,s.f_sc,(255,214,60),al)
            r2=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(tx0,cy+14,510,44),10,10)
            cv.drawRRect(r2,PR.P((24,30,42),0.92*al))
            CFX._lstr(cv,"LEE SEDOL (9-DAN WORLD CHAMP)",tx0+18,cy+43,s.f_sub,(215,225,238),al)
            CFX._lstr(cv,"1 WIN",tx0+405,cy+44,CFX._font("Fredoka",700,22),(215,225,238),al)
            CFX._lstr(cv,"MOVE 37: 1-IN-10,000 CREATIVE AI LEAP",tx0,cy+92,s.f_sub,(120,245,165),al)

class FlightArcFX(gt.Actor):
    """High-speed AI signal / flight arc connecting two global cities (with shortest-path antimeridian wrap & origin/dest beacons)."""
    z=20; qc_kind="region"; vehicle=False; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,p0,p1,dur=1.4,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","arc"); s.p0=p0; s.p1=p1; s.dur=dur; s.fo=fo
        s.path=[lerp_short(p0,p1,u) for u in np.linspace(0,1,48)]
    def screen_px(s,view,t): return 180.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur)); pts=[_sc(view,p) for p in s.path]
        n=max(2,int(round(len(pts)*max(0.05,u))))
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:n]: pa.lineTo(*q)
        cv.drawPath(pa,_st((80,225,255),0.5*al,18,8)); cv.drawPath(pa,_st((255,255,255),0.98*al,5.5))
        for px,py in (pts[0],pts[-1]):
            cv.drawCircle(px,py,22,_st((80,225,255),0.8*al,4.5))
            cv.drawCircle(px,py,9,PR.P((255,255,255),al))
        hx,hy=pts[n-1]
        cv.drawCircle(hx,hy,24,PR.P((80,225,255),0.75*al,blur=8)); cv.drawCircle(hx,hy,11,PR.P((255,255,255),al))

class ChatPromptFX(gt.Actor):
    """Beat 5 (L07-L08 SF OpenAI): 820px Dark-Mode ChatGPT UI Window + Viral 100M Adoption Bar Chart below OpenAI Mission District."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 225)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","chat"); s.at=at; s.fo=fo
        s.f_hdr=CFX._font("Fredoka",700,22)
        s.f_pr=CFX._font("Fredoka",600,19)
        s.f_b=CFX._font("Fredoka",700,17)
    def screen_px(s,view,t): return 400.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.5))
        for i in range(4):
            ph=((t-s.t0)*0.85+i/4.0)%1.0; r=32+225*ph; aa=al*(1-ph)**1.2
            cv.drawCircle(bx,by,r,_st((20,215,165),0.52*aa,12,6)); cv.drawCircle(bx,by,r,_st((220,255,245),0.92*aa,3.5))
        cx,cy=W/2,by+s.callout_offset[1]+20
        cv.drawLine(bx,by+34,cx,cy-122*u,_st((20,215,165),0.55*al,10,4))
        cv.drawLine(bx,by+34,cx,cy-122*u,_st((255,255,255),0.95*al,3.5))
        W_c,H_c=820*u,240*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-W_c/2,cy-H_c/2,W_c,H_c),16,16)
        cv.drawRRect(rc,PR.P((0,0,0),0.65*al,blur=14))
        cv.drawRRect(rc,PR.P((16,24,32),0.97*al)); cv.drawRRect(rc,_st((20,215,165),0.98*al,4.0))
        if u>0.6:
            # Top: ChatGPT Prompt Input Bar + Send Button
            pb=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-W_c/2+24,cy-H_c/2+20,W_c-48,58),29,29)
            cv.drawRRect(pb,PR.P((28,38,48),al)); cv.drawRRect(pb,_st((20,215,165),0.9*al,2.5))
            CFX._lstr(cv,'Ask ChatGPT: "Write code, explain science, draft essays..."',cx-W_c/2+52,cy-H_c/2+56,s.f_pr,(235,248,245),al)
            sx=cx+W_c/2-58; sy=cy-H_c/2+49
            cv.drawCircle(sx,sy,20,PR.P((20,215,165),al))
            cv.drawLine(sx-7,sy+4,sx,sy-6,_st((255,255,255),al,3.5))
            cv.drawLine(sx+7,sy+4,sx,sy-6,_st((255,255,255),al,3.5))
            cv.drawLine(sx,sy-6,sx,sy+9,_st((255,255,255),al,3.5))
            # Bottom: Time to Reach 100 Million Users Comparison Bars
            CFX._lstr(cv,"TIME TO REACH 100 MILLION USERS (FASTEST IN HISTORY):",cx-W_c/2+28,cy-8,s.f_hdr,(255,214,60),al)
            bars=[("NETFLIX","10 YRS",210,(90,105,125)),("INSTAGRAM","2.5 YRS",140,(80,195,255)),("CHATGPT (2022)","2 MONTHS!",380,(20,225,165))]
            for idx,(nm,tm,bw_b,bcol) in enumerate(bars):
                by_b=cy+10+idx*34
                CFX._lstr(cv,nm,cx-W_c/2+32,by_b+20,s.f_b,(225,235,245),al)
                cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-120,by_b+3,bw_b,24),12,12),PR.P(bcol,0.96*al))
                CFX._lstr(cv,tm,cx-120+bw_b+14,by_b+21,s.f_b,(255,214,60) if idx==2 else (200,215,230),al)

class DataCenterFX(gt.Actor):
    """Beat 6 (L09 Abilene, Texas): 820px Hyperscale 1.2 GW Stargate AI Data Center & Power Grid HUD below Abilene campus."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 225)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","dc"); s.at=at; s.fo=fo
        s.f_hdr=CFX._font("Fredoka",700,23)
        s.f_sub=CFX._font("Fredoka",600,19)
        s.f_gw=CFX._font("Fredoka",700,21)
    def screen_px(s,view,t): return 400.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.55))
        # High-voltage power transmission lines feeding the campus on the map
        for dx,dy in ((-180,-80),(180,-80),(-180,80),(180,80)):
            cv.drawLine(bx+dx*u,by+dy*u,bx,by,_st((255,214,60),0.55*al,8,4))
            d=_st((255,245,180),0.95*al,3.5); d.setPathEffect(skia.DashPathEffect.Make([12,8],(-t*55)%20))
            cv.drawLine(bx+dx*u,by+dy*u,bx,by,d)
        cx,cy=W/2,by+s.callout_offset[1]+20
        cv.drawLine(bx,by+38,cx,cy-122*u,_st((80,225,255),0.55*al,10,4))
        cv.drawLine(bx,by+38,cx,cy-122*u,_st((255,255,255),0.95*al,3.5))
        W_c,H_c=820*u,240*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-W_c/2,cy-H_c/2,W_c,H_c),16,16)
        cv.drawRRect(rc,PR.P((0,0,0),0.65*al,blur=14))
        cv.drawRRect(rc,PR.P((12,22,38),0.96*al)); cv.drawRRect(rc,_st((80,225,255),0.96*al,4.0))
        if u>0.6:
            # Left: 2x4 Illuminated Liquid-Cooled AI Server Rack Array
            sx0=cx-W_c/2+155
            for r in range(2):
                for c in range(4):
                    rx=sx0+(c-1.5)*62; ry=cy+(r-0.5)*82
                    r_rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(rx-24,ry-34,48,68),6,6)
                    cv.drawRRect(r_rc,PR.P((18,34,58),al)); cv.drawRRect(r_rc,_st((80,225,255),0.95*al,2.8))
                    for l in range(-2,3):
                        ly=ry+l*10; pulse=0.5+0.5*math.sin((t-s.t0)*9.0+c+l)
                        cv.drawLine(rx-16,ly,rx+16,ly,_st((int(80+170*pulse),235,255),0.92*al,2.4))
            # Right: Stargate Gigawatt Telemetry Readout
            tx0=cx-W_c/2+310
            CFX._lstr(cv,"STARGATE AI CAMPUS · ABILENE, TEXAS",tx0,cy-H_c/2+46,s.f_hdr,(255,214,60),al)
            CFX._lstr(cv,"SCALE: 500,000+ LIQUID-COOLED AI GPUS",tx0,cy-H_c/2+86,s.f_sub,(235,245,255),al)
            CFX._lstr(cv,"GRID LOAD: 1.2 GIGAWATTS (= 1 MILLION HOMES)",tx0,cy-H_c/2+118,s.f_sub,(80,235,255),al)
            pl=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(tx0,cy+26,445,46),23,23)
            cv.drawRRect(pl,PR.P((255,214,40),0.96*al)); cv.drawRRect(pl,_st((255,255,255),0.95*al,2.8))
            CFX._cstr(cv,"1.2 GW AI SUPERCLUSTER · TEXAS PLAINS",tx0+222,cy+56,s.f_gw,(14,20,28),al)

# ---------------------------------------------------------------- actors
A=[]; CYAN=(80,225,255); YEL=(255,214,40); GRN=(20,215,165)
NUM=("scr",0.5,0.265)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)

# Firefly-Cartography Dark Tech Spotlight across city beats (fades out before loop end!)
A.append(CFX.CinemaSpotlightFX(a("L02",-0.1),a("L04",0.2),DART,mode="tech",dim=0.68,r_px=270,tag="sp_dart"))
A.append(CFX.CinemaSpotlightFX(w("L05",5,0.0),b("L05",-0.2),DEEPMIND,mode="tech",dim=0.68,r_px=270,tag="sp_lon"))
A.append(CFX.CinemaSpotlightFX(w("L06",3,0.0),b("L06",-0.1),SEOUL_GO,mode="tech",dim=0.68,r_px=270,tag="sp_seoul"))
A.append(CFX.CinemaSpotlightFX(w("L07",4,0.0),b("L08",-0.1),OPENAI,mode="tech",dim=0.68,r_px=280,tag="sp_sf"))
A.append(CFX.CinemaSpotlightFX(w("L09",1,0.0),b("L09",0.1),ABILENE,mode="tech",dim=0.68,r_px=280,tag="sp_abi"))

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
A.append(FX.HeroFocus(on("L02",2),b("L03",0.15),[DART_RING],dim=0.0,ring=True,closed=True,col=CYAN,tag="dart"))
A.append(GM.CountryLabel(on("L02",2,0.04),b("L02",-0.1),"Dartmouth College",(-72.2887,43.7115),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",2),beat_end=b("L02"),
                         arrow=dict(to=DART,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(GM.BigNum(on("L03",1),w("L03",7,-0.1),"1956",NUM,170,word=("L03",1),beat_end=w("L03",7)))
A.append(DartmouthWorkshopFX(on("L03",2),a("L04",0.35),DART,n=10,tag="scientists"))

# --- L04 University labs network
A.append(LabNetworkFX(on("L04",2),a("L05",0.4),[DART,MIT,TOR,CMU],tag="labs"))

# --- L05 2016 Google DeepMind in London (DeepMindNeuralTreeFX); L06 flies to Seoul for AlphaGo GoBoardFX (4-1)
A.append(FlightArcFX(a("L04",1.45),w("L05",7,0.1),DART,DEEPMIND,dur=1.4,tag="to_lon"))
A.append(GM.BigNum(on("L05",2),w("L05",7,-0.1),"2016",NUM,165,word=("L05",2),beat_end=w("L05",7)))
A.append(FX.HeroFocus(on("L05",5),b("L05",-0.1),[DM_RING],dim=0.0,ring=True,closed=True,col=CYAN,tag="deepmind"))
A.append(GM.CountryLabel(on("L05",7,0.04),w("L05",9,-0.10),"London",(-0.1260,51.545),cap=0.026,tilt=-4.0,stagger=0.03,word=("L05",7),beat_end=b("L05"),
                         arrow=dict(to=DEEPMIND,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(DeepMindNeuralTreeFX(on("L05",5),b("L05",-0.25),DEEPMIND,tag="dmtree"))

A.append(FlightArcFX(w("L05",12,0.05),w("L06",5,0.1),DEEPMIND,SEOUL_GO,dur=1.3,tag="to_seoul"))
A.append(FX.HeroFocus(on("L06",3),b("L06",-0.2),[SEOUL_RING],dim=0.0,ring=True,closed=True,col=CYAN,tag="seoul_hero"))
A.append(GM.CountryLabel(on("L06",3,0.04),w("L06",10,-0.25),"Seoul",("scr",0.36,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L06",3),beat_end=b("L06"),
                         arrow=dict(to=("scr",0.48,0.42),off=(0,0),bend=0.25,w=5,head=18)))
A.append(GoBoardFX(on("L06",5),b("L06",-0.2),SEOUL_GO,tag="go_seoul"))
A.append(GM.BigNum(on("L06",10),b("L06",-0.15),"4 - 1",NUM,175,word=("L06",10),beat_end=b("L06")))

# --- L07 Six years later in San Francisco OpenAI launches ChatGPT; L08 100M users in 2 months
A.append(FlightArcFX(b("L06",-0.75),w("L07",6,0.1),SEOUL_GO,OPENAI,dur=1.5,tag="to_sf"))
A.append(FX.HeroFocus(on("L07",8),b("L08",-0.2),[OAI_RING],dim=0.0,ring=True,closed=True,col=GRN,tag="openai"))
A.append(GM.CountryLabel(on("L07",4,0.04),b("L07",-0.15),"San Francisco",("scr",0.50,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",4),beat_end=b("L07"),
                         arrow=dict(to=("scr",0.50,0.42),off=(0,0),bend=-0.25,w=5,head=18)))
A.append(ChatPromptFX(on("L07",10),b("L08",-0.2),OPENAI,tag="chat"))
A.append(GM.BigNum(on("L08",6),b("L08",-0.15),"100M",NUM,185,word=("L08",6),beat_end=b("L08")))

# --- L09 Today in Abilene, Texas massive gigawatt data centers rise; L10 From one campus hall to a planet wired for AI
A.append(FlightArcFX(b("L08",-0.75),w("L09",3,0.1),OPENAI,ABILENE,dur=1.2,tag="to_abi"))
A.append(FX.HeroFocus(on("L09",2),b("L09",0.15),[ABI_RING],dim=0.0,ring=True,closed=True,col=CYAN,tag="abilene"))
A.append(GM.CountryLabel(on("L09",2,0.04),b("L09",-0.15),"Abilene, Texas",("scr",0.50,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L09",2),beat_end=b("L09"),
                         arrow=dict(to=("scr",0.50,0.42),off=(0,0),bend=-0.25,w=5,head=18)))
A.append(DataCenterFX(on("L09",5),a("L10",0.25),ABILENE,tag="dc"))

A.append(LabNetworkFX(a("L10",0.0),w("L10",12,0.1),[DART,ABILENE,OPENAI,MIT],tag="us_grid"))
A.append(FX.HeroFocus(w("L10",9,-0.06),w("L10",12,0.2),[DART_RING,ABI_RING,OAI_RING],dim=0.0,ring=True,closed=True,col=CYAN,tag="payoff"))
A.append(FX.HeroFocus(w("L10",12,0.05),TOT-0.5,[DART_RING],dim=0.0,ring=False,closed=True,col=CYAN,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / city / campus names on their spoken word (rule K)"),
    ("BigNum","number","years 1956 / 2016, score 4-1, and 100M users shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"Dartmouth College","L03":"DartmouthWorkshopFX","L04":"LabNetworkFX&#labs",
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

CLOUD_OK={"world4":"NASA Blue Marble NG global base","nam6":"North America z5 has northern Canadian snow/ice outside our US frames"}
COVER_OK={
    "nam6":"Europe/Asia frames where camera is outside North America",
    "europe6":"Americas/Asia frames where camera is outside Europe",
    "asia6":"Americas/Europe frames where camera is outside Asia",
    "kor9":"non-Korea frames where camera is in Americas/Europe",
    "seoul_s2_12":"non-Seoul frames where camera is in Americas/Europe",
    "nh11_hr":"non-New Hampshire frames",
    "dart15_hr":"non-Dartmouth frames",
    "lon11_hr":"non-London frames",
    "lon15_hr":"non-London close frames",
    "sv11_hr":"non-Bay Area frames",
    "sf15_hr":"non-San Francisco close frames",
    "abi14_hr":"non-Abilene close frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("nam6",2400,3400,0.08),
    ("europe6",2400,3400,0.08),
    ("asia6",2400,3400,0.08),
    ("kor9",28000,42000,0.08),
    ("nh11_hr",145000,200000,0.08),
    ("lon11_hr",180000,240000,0.08),
    ("sv11_hr",220000,290000,0.08),
    ("seoul_s2_12",230000,310000,0.08),
    ("abi14_hr",320000,450000,0.08),
    ("dart15_hr",550000,750000,0.08),
    ("lon15_hr",550000,750000,0.08),
    ("sf15_hr",550000,750000,0.08)
]
BLURS=[(0.95,a("L02",0.55),3),(w("L10",12,0.05),TOT-0.15,3)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("ai-story",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-c.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=22,beat_snap=False),
    extra_sfx=[(0.95,"whooshL",-4),(a("L04"),"whoosh",-6),(a("L05"),"whooshL",-4),(a("L06"),"whooshL",-4),(a("L07"),"whooshL",-4),(a("L09"),"whoosh",-5),(w("L10",9),"ding",-4),(w("L10",12,0.05),"whooshL",-5)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["WHERE AI","WAS BORN"],hero="DartmouthWorkshopFX on Dartmouth College + cyan neural wavefront",t=None,view=(-72.2887,43.7044,5.5),label="Dartmouth, 1956",
           why="title: Where Was Artificial Intelligence Actually Born?")
if __name__=="__main__": run(ep)
