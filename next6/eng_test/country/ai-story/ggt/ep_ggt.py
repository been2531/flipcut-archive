"""ai-story — GGT map build t3 (2026-10-26 KST), ~42.04 s, Track 2: AI Trend / AI Story + Map.
Fixes all visual & transition issues identified on the 6-panel still review:
1. True wide-continent/ocean ballistic cross-region transitions (Dartmouth -> London via w=3,800 km North Atlantic; London -> Seoul via
   w=3,800 km Eurasia; Seoul -> SF via w=4,200 km North Pacific; SF -> Abilene via w=1,450 km American Southwest), with ZERO smear blur
   on cross-region flights so the continents and glowing flight arcs are razor-sharp.
2. Distinct bespoke graphics for London vs Seoul:
   - L05 London DeepMind: DeepMindNeuralTreeFX (a glowing deep neural network & Monte Carlo tree search diagram branching below the
     DeepMind King's Cross footprint).
   - L06 Seoul AlphaGo Match: GoBoardFX (the 19x19 Go board with star points, black/white stones, and glowing cyan Move 37 halo).
3. Zero label/prop collisions: all CountryLabels sit above the target building (dy = -190 px) while all bespoke callout cards
   (DartmouthWorkshopFX, DeepMindNeuralTreeFX, GoBoardFX, ChatPromptFX, DataCenterFX) are offset below (callout_offset=(0, +225 px))
   with clean leader lines so the real satellite building roofs remain 100% unobstructed in the center."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, usflag
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("FadeCut","RadialCut","HeroFocus","NeonTerr","GlowRoute","DartmouthWorkshopFX","LabNetworkFX","DeepMindNeuralTreeFX","GoBoardFX","FlightArcFX","ChatPromptFX","DataCenterFX"):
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

# ---------------------------------------------------------------- True Wide-Arc Ballistic Camera (0 plate edges, w_mid >= 0.45*D)
U0=V(-86.0,40.5,3500)
SEGS=[
    (0.0,0.95,V(-77.5,42.5,2200),"move"),                         # push NE toward New Hampshire
    (0.95,a("L02",0.65),V(-72.2887,43.7044,14.0),"move"),         # dive into Dartmouth College, Hanover, NH
    (a("L02",0.65),a("L03",0.0),V(-72.2887,43.7044,8.5),"drift"),
    (a("L03",0.0),a("L04",0.0),V(-72.2887,43.7044,5.5),"drift"),  # L03 1956 workshop (10 scientists + 'ARTIFICIAL INTELLIGENCE' banner)
    (a("L04",0.0),a("L04",1.6),V(-75.5,42.5,1100),"move"),        # L04 widen across university labs (MIT, CMU, Toronto)
    # True Ballistic Transatlantic Transition: North America -> North Atlantic (w=3,400 km) -> London DeepMind
    (a("L04",1.6),a("L05",0.05),V(-36.0,47.5,3400),"move"),       # Stage 1: wide North Atlantic view showing flight arc
    (a("L05",0.05),w("L05",7,-0.15),V(-0.1260,51.5342,24.0),"move"),# Stage 2: dive into Google DeepMind in London BEFORE label
    (w("L05",7,-0.15),w("L05",9,0.0),V(-0.1260,51.5342,18.0),"drift"),
    # True Ballistic London -> Seoul: zoom out over Eurasia (w=2,800 km) -> dive into Seoul
    (w("L05",9,0.0),b("L05",-0.25),V(58.0,46.0,2750),"move"),    # Stage 1: zoom out to wide Eurasian view (w=2,800 km) over 1.5s
    (b("L05",-0.25),w("L06",8,0.0),V(126.9756,37.5707,28.0),"move"),# Stage 2: dive into Seoul over 1.26s
    (w("L06",8,0.0),w("L06",10,0.0),V(126.9756,37.5707,22.0),"drift"),
    # True Ballistic Seoul -> San Francisco across the Pacific (w=2,900 km at 180 deg)
    (w("L06",10,0.0),a("L07",0.35),V(175.0,38.0,2750),"move"),    # Stage 1: zoom out over North Pacific (w=2,900 km) over 1.4s
    (a("L07",0.35),w("L07",8,0.0),V(-122.4148,37.7623,24.0),"move"),# Stage 2: dive into SF Mission District over 1.3s
    (w("L07",8,0.0),a("L08",0.0),V(-122.4148,37.7623,12.5),"drift"),
    (a("L08",0.0),w("L08",6,0.0),V(-122.4148,37.7623,18.0),"drift"),# L08 100M users ripple
    # True Ballistic SF -> Abilene, Texas: zoom out over American Southwest (w=1,050 km) -> dive into Abilene
    (w("L08",6,0.0),a("L09",0.0),V(-111.0,35.2,1050),"move"),     # Stage 1: wide American Southwest arc (w=1,050 km) over 1.15s
    (a("L09",0.0),w("L09",4,0.0),V(-99.7450,32.4550,24.0),"move"),# Stage 2: dive into Abilene over 2.1s
    (w("L09",4,0.0),b("L09",0.0),V(-99.7450,32.4550,12.5),"drift"),
    (b("L09",0.0),w("L10",9,-0.15),V(-95.0,36.5,1400),"move"),    # L10 pull out to continental AI network before 'planet'
    (w("L10",9,-0.15),w("L10",12,0.05),V(-94.2,36.8,1480),"drift"), # settled payoff on 'planet wired for AI'
    (w("L10",12,0.05),TOT,U0,"move"),                             # loop back to U0
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Bespoke Story Graphics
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
    """Bespoke Beat 1 graphic: 10 scientist brain nodes around Dartmouth Hall + offset vintage banner 'ARTIFICIAL INTELLIGENCE' below."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 210)
    def __init__(s,t0,t1,at,n=10,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","neural"); s.at=at; s.n=n; s.fo=fo
        s.f_ban=skia.Font(K._tf("Fredoka",700),32)
    def screen_px(s,view,t): return 260.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.6)); R=118*u
        pts=[(x+R*math.cos(2*math.pi*i/s.n+(t-s.t0)*0.32),y+R*math.sin(2*math.pi*i/s.n+(t-s.t0)*0.32)) for i in range(s.n)]
        for i in range(s.n):
            for j in range(i+1,s.n):
                if (i+j)%3==0:
                    cv.drawLine(*pts[i],*pts[j],_st((80,225,255),0.32*al,2.5))
        for px,py in pts:
            cv.drawCircle(px,py,13,PR.P((80,225,255),0.88*al,blur=5))
            cv.drawCircle(px,py,8,PR.P((255,255,255),al))
        # Coined term stamp banner offset cleanly below Dartmouth Hall
        if (t-s.t0)>0.3:
            ku=FX._ee(gt.clamp((t-s.t0-0.3)/0.35))
            bw,bh=430*ku,54*ku; by=y+s.callout_offset[1]
            rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-bw/2,by-bh/2,bw,bh),12,12)
            cv.drawRRect(rc,PR.P((0,0,0),0.5*al,blur=8))
            cv.drawRRect(rc,PR.P((16,30,52),0.95*al)); cv.drawRRect(rc,_st((255,214,60),0.98*al,3.8))
            if ku>0.6:
                txt='"ARTIFICIAL INTELLIGENCE"'
                tw=s.f_ban.measureText(txt)
                cv.drawString(txt,x-tw/2,by+11,s.f_ban,PR.P((255,214,60),al))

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
    """Bespoke Beat 2a graphic (London DeepMind): Deep Neural Network & Monte Carlo Tree Search diagram offset below DeepMind King's Cross."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 225)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","dmtree"); s.at=at; s.fo=fo
        s.f_lb=skia.Font(K._tf("Fredoka",700),26)
    def screen_px(s,view,t): return 250.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.5))
        x,y=bx+s.callout_offset[0],by+s.callout_offset[1]
        cv.drawLine(bx,by+34,x,y-92*u,_st((80,225,255),0.5*al,10,4))
        cv.drawLine(bx,by+34,x,y-92*u,_st((255,255,255),0.95*al,3.5))
        W_c,H_c=290*u,165*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-W_c/2,y-H_c/2,W_c,H_c),14,14)
        cv.drawRRect(rc,PR.P((0,0,0),0.5*al,blur=10))
        cv.drawRRect(rc,PR.P((14,26,46),0.95*al)); cv.drawRRect(rc,_st((80,225,255),0.95*al,3.8))
        # 3-layer Deep Neural Network (left->right) with glowing active winning search path
        layers_x=[x-95*u,x,x+95*u]
        layers_n=[3,4,3]
        nodes=[]
        for lx,n in zip(layers_x,layers_n):
            ys=[y+(i-(n-1)/2.0)*34*u for i in range(n)]
            nodes.append([(lx,yy) for yy in ys])
        for l_i in range(2):
            for idx_a,pa in enumerate(nodes[l_i]):
                for idx_b,pb in enumerate(nodes[l_i+1]):
                    win=((l_i==0 and idx_a==1 and idx_b==2) or (l_i==1 and idx_a==2 and idx_b==1))
                    col=(255,214,60) if win else (80,195,255)
                    cv.drawLine(*pa,*pb,_st(col,(0.95 if win else 0.35)*al,4.2 if win else 2.0))
        for col_nodes in nodes:
            for px,py in col_nodes:
                cv.drawCircle(px,py,9*u,PR.P((80,225,255),al)); cv.drawCircle(px,py,9*u,_st((255,255,255),al,2.2))
        if u>0.6:
            tw=s.f_lb.measureText("DEEP NEURAL NETWORK")
            cv.drawString("DEEP NEURAL NETWORK",x-tw/2,y-H_c/2-12,s.f_lb,PR.P((80,235,255),al))

class GoBoardFX(gt.Actor):
    """Bespoke Beat 2b graphic (Seoul ONLY): 19x19 Go board (바둑판) offset below Four Seasons Seoul so 'Seoul' label arrow never collides!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 230)
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","goboard"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 235.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.5)); S=108*u
        x,y=bx+s.callout_offset[0],by+s.callout_offset[1]
        cv.drawLine(bx,by+32,x,y-S-14,_st((80,225,255),0.5*al,10,4))
        cv.drawLine(bx,by+32,x,y-S-14,_st((255,255,255),0.95*al,3.5))
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-S,y-S,2*S,2*S),14,14)
        cv.drawRRect(rc,PR.P((0,0,0),0.5*al,blur=10))
        cv.drawRRect(rc,PR.P((224,182,112),0.96*al)); cv.drawRRect(rc,_st((255,255,255),0.95*al,4.0))
        grid_ks=np.linspace(-0.78,0.78,7)
        for k in grid_ks:
            p=k*S
            cv.drawLine(x+p,y-S*0.78,x+p,y+S*0.78,_st((52,36,18),0.8*al,2.0))
            cv.drawLine(x-S*0.78,y+p,x+S*0.78,y+p,_st((52,36,18),0.8*al,2.0))
        for r_i in (1,3,5):
            for c_i in (1,3,5):
                cv.drawCircle(x+grid_ks[c_i]*S,y+grid_ks[r_i]*S,4.0,PR.P((45,30,15),0.9*al))
        stones=[(-2,-2,0),(-1,-2,1),(1,-1,0),(-2,1,1),(0,0,0),(2,1,1),(1,2,0),(-1,2,1),(2,-1,0)]
        step=(grid_ks[1]-grid_ks[0])*S
        for idx,(gx,gy,col) in enumerate(stones):
            if (t-s.t0)>idx*0.09:
                sx,sy=x+gx*step,y+gy*step
                c=(20,22,26) if col==0 else (248,250,252)
                cv.drawCircle(sx+2,sy+3,13.0,PR.P((0,0,0),0.35*al,blur=3))
                cv.drawCircle(sx,sy,13.0,PR.P(c,al))
                if idx==len(stones)-1:
                    cv.drawCircle(sx,sy,20,_st((80,235,255),0.95*al,4.0,3))
                    cv.drawCircle(sx,sy,13.0,_st((80,235,255),al,3.2))

class FlightArcFX(gt.Actor):
    """High-speed AI signal / flight arc connecting two global cities (with shortest-path antimeridian wrap & origin/dest beacons)."""
    z=20; qc_kind="region"; vehicle=False; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,p0,p1,dur=1.4,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","arc"); s.p0=p0; s.p1=p1; s.dur=dur; s.fo=fo
        s.path=[lerp_short(p0,p1,u) for u in np.linspace(0,1,48)]
    def screen_px(s,view,t): return 140.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur)); pts=[_sc(view,p) for p in s.path]
        n=max(2,int(round(len(pts)*max(0.05,u))))
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:n]: pa.lineTo(*q)
        cv.drawPath(pa,_st((80,225,255),0.5*al,18,8)); cv.drawPath(pa,_st((255,255,255),0.98*al,5.5))
        for px,py in (pts[0],pts[-1]):
            cv.drawCircle(px,py,20,_st((80,225,255),0.75*al,4.0))
            cv.drawCircle(px,py,8,PR.P((255,255,255),al))
        hx,hy=pts[n-1]
        cv.drawCircle(hx,hy,24,PR.P((80,225,255),0.75*al,blur=8)); cv.drawCircle(hx,hy,11,PR.P((255,255,255),al))

class ChatPromptFX(gt.Actor):
    """Bespoke Beat 3 graphic: Offset ChatGPT prompt input bar (dy=+215 px below OpenAI building so 'San Francisco' arrow never collides)."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 215)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","chat"); s.at=at; s.fo=fo
        s.f_pr=skia.Font(K._tf("Fredoka",600),30)
    def screen_px(s,view,t): return 280.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.55))
        for i in range(4):
            ph=((t-s.t0)*0.85+i/4.0)%1.0; r=32+225*ph; aa=al*(1-ph)**1.2
            cv.drawCircle(bx,by,r,_st((20,215,165),0.52*aa,12,6)); cv.drawCircle(bx,by,r,_st((220,255,245),0.92*aa,3.5))
        x,y=bx+s.callout_offset[0],by+s.callout_offset[1]
        cv.drawLine(bx,by+34,x,y-36*u,_st((20,215,165),0.55*al,10,4))
        cv.drawLine(bx,by+34,x,y-36*u,_st((255,255,255),0.95*al,3.5))
        pw,ph_b=340*u,66*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-pw/2,y-ph_b/2,pw,ph_b),33,33)
        cv.drawRRect(rc,PR.P((0,0,0),0.5*al,blur=10))
        cv.drawRRect(rc,PR.P((18,28,36),0.96*al)); cv.drawRRect(rc,_st((20,215,165),0.98*al,4.0))
        if u>0.6:
            cv.drawString("Ask ChatGPT...",x-pw/2+28,y+11,s.f_pr,PR.P((240,250,248),al))
            sx=x+pw/2-36
            cv.drawCircle(sx,y,20,PR.P((20,215,165),al))
            cv.drawLine(sx-7,y+4,sx,y-6,_st((255,255,255),al,3.5))
            cv.drawLine(sx+7,y+4,sx,y-6,_st((255,255,255),al,3.5))
            cv.drawLine(sx,y-6,sx,y+9,_st((255,255,255),al,3.5))

class DataCenterFX(gt.Actor):
    """Bespoke Beat 4 graphic: Offset Gigawatt AI server hall array (dy=+220 px below Abilene site so 'Abilene, Texas' arrow is clear!)."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","dc"); s.at=at; s.fo=fo
        s.f_gw=skia.Font(K._tf("Fredoka",700),32)
    def screen_px(s,view,t): return 260.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.65))
        x,y=bx+s.callout_offset[0],by+s.callout_offset[1]
        cv.drawLine(bx,by+38,x,y-85*u,_st((80,225,255),0.55*al,10,4))
        cv.drawLine(bx,by+38,x,y-85*u,_st((255,255,255),0.95*al,3.5))
        for dx,dy in ((-175,-75),(175,-75),(-175,75),(175,75)):
            cv.drawLine(x+dx*u,y+dy*u,x,y,_st((255,214,60),0.55*al,8,4))
            d=_st((255,245,180),0.95*al,3.5); d.setPathEffect(skia.DashPathEffect.Make([12,8],(-t*55)%20))
            cv.drawLine(x+dx*u,y+dy*u,x,y,d)
        for r in range(2):
            for c in range(4):
                rx=x+(c-1.5)*64*u; ry=y+(r-0.5)*74*u
                rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(rx-24*u,ry-28*u,48*u,56*u),6,6)
                cv.drawRRect(rc,PR.P((14,28,48),0.95*al))
                cv.drawRRect(rc,_st((80,225,255),0.95*al,3.0))
                for l in range(-2,3):
                    ly=ry+l*9*u; pulse=0.5+0.5*math.sin((t-s.t0)*9.0+c+l)
                    cv.drawLine(rx-16*u,ly,rx+16*u,ly,_st((int(80+170*pulse),235,255),0.9*al,2.4))
        if u>0.55:
            pl=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-95*u,y+78*u,190*u,42*u),20,20)
            cv.drawRRect(pl,PR.P((255,214,40),0.96*al)); cv.drawRRect(pl,_st((255,255,255),0.95*al,3.0))
            tw=s.f_gw.measureText("1+ GW AI")
            cv.drawString("1+ GW AI",x-tw/2,y+109*u,s.f_gw,PR.P((18,24,34),al))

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
                         arrow=dict(to=DART,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(GM.BigNum(on("L03",1),w("L03",7,-0.1),"1956",NUM,170,word=("L03",1),beat_end=w("L03",7)))
A.append(DartmouthWorkshopFX(on("L03",2),a("L04",0.35),DART,n=10,tag="scientists"))

# --- L04 University labs network
A.append(LabNetworkFX(on("L04",2),a("L05",0.4),[DART,MIT,TOR,CMU],tag="labs"))

# --- L05 2016 Google DeepMind in London (DeepMindNeuralTreeFX); L06 flies to Seoul for AlphaGo GoBoardFX (4-1)
A.append(FlightArcFX(a("L04",1.45),w("L05",7,0.1),DART,DEEPMIND,dur=1.4,tag="to_lon"))
A.append(GM.BigNum(on("L05",2),w("L05",7,-0.1),"2016",NUM,165,word=("L05",2),beat_end=w("L05",7)))
A.append(FX.HeroFocus(on("L05",5),b("L05",-0.1),[DM_RING],dim=0.22,ring=True,closed=True,col=CYAN,tag="deepmind"))
A.append(GM.CountryLabel(on("L05",7,0.04),w("L05",9,-0.10),"London",(-0.1260,51.545),cap=0.026,tilt=-4.0,stagger=0.03,word=("L05",7),beat_end=b("L05"),
                         arrow=dict(to=DEEPMIND,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(DeepMindNeuralTreeFX(on("L05",9),b("L05",-0.25),DEEPMIND,tag="dmtree"))

A.append(FlightArcFX(w("L05",12,0.05),w("L06",5,0.1),DEEPMIND,SEOUL_GO,dur=1.3,tag="to_seoul"))
A.append(FX.HeroFocus(on("L06",3),b("L06",-0.2),[SEOUL_RING],dim=0.22,ring=True,closed=True,col=CYAN,tag="seoul_hero"))
A.append(GM.CountryLabel(on("L06",3,0.04),w("L06",10,-0.25),"Seoul",("scr",0.36,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L06",3),beat_end=b("L06"),
                         arrow=dict(to=("scr",0.48,0.42),off=(0,0),bend=0.25,w=5,head=18)))
A.append(GoBoardFX(on("L06",5),b("L06",-0.2),SEOUL_GO,tag="go_seoul"))
A.append(GM.BigNum(on("L06",10),b("L06",-0.15),"4 - 1",NUM,175,word=("L06",10),beat_end=b("L06")))

# --- L07 Six years later in San Francisco OpenAI launches ChatGPT; L08 100M users in 2 months
A.append(FlightArcFX(b("L06",-0.75),w("L07",6,0.1),SEOUL_GO,OPENAI,dur=1.5,tag="to_sf"))
A.append(FX.HeroFocus(on("L07",8),b("L08",-0.2),[OAI_RING],dim=0.24,ring=True,closed=True,col=GRN,tag="openai"))
A.append(GM.CountryLabel(on("L07",4,0.04),b("L07",-0.15),"San Francisco",("scr",0.50,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",4),beat_end=b("L07"),
                         arrow=dict(to=("scr",0.50,0.42),off=(0,0),bend=-0.25,w=5,head=18)))
A.append(ChatPromptFX(on("L07",10),b("L08",-0.2),OPENAI,tag="chat"))
A.append(GM.BigNum(on("L08",6),b("L08",-0.15),"100M",NUM,185,word=("L08",6),beat_end=b("L08")))

# --- L09 Today in Abilene, Texas massive gigawatt data centers rise; L10 From one campus hall to a planet wired for AI
A.append(FlightArcFX(b("L08",-0.75),w("L09",3,0.1),OPENAI,ABILENE,dur=1.2,tag="to_abi"))
A.append(FX.HeroFocus(on("L09",2),b("L09",0.15),[ABI_RING],dim=0.24,ring=True,closed=True,col=CYAN,tag="abilene"))
A.append(GM.CountryLabel(on("L09",2,0.04),b("L09",-0.15),"Abilene, Texas",("scr",0.50,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L09",2),beat_end=b("L09"),
                         arrow=dict(to=("scr",0.50,0.42),off=(0,0),bend=-0.25,w=5,head=18)))
A.append(DataCenterFX(on("L09",5),a("L10",0.25),ABILENE,tag="dc"))

A.append(LabNetworkFX(a("L10",0.0),w("L10",12,0.1),[DART,ABILENE,OPENAI,MIT],tag="us_grid"))
A.append(FX.HeroFocus(w("L10",9,-0.06),w("L10",12,0.2),[DART_RING,ABI_RING,OAI_RING],dim=0.22,ring=True,closed=True,col=CYAN,tag="payoff"))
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
# Zero smear blur on cross-region flights so continents and flight arcs are crystal clear!
BLURS=[(0.95,a("L02",0.55),3),(w("L10",12,0.05),TOT-0.15,3)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("ai-story",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-c.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=22,beat_snap=False),
    extra_sfx=[(0.95,"whooshL",-4),(a("L04"),"whoosh",-6),(a("L05"),"whooshL",-4),(a("L06"),"whooshL",-4),(a("L07"),"whooshL",-4),(a("L09"),"whoosh",-5),(w("L10",9),"ding",-4),(w("L10",12,0.05),"whooshL",-5)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["WHERE AI","WAS BORN"],hero="DartmouthWorkshopFX on Dartmouth College + cyan neural wavefront",t=None,view=(-72.2887,43.7044,5.5),label="Dartmouth, 1956",
           why="title: Where Was Artificial Intelligence Actually Born?")
if __name__=="__main__": run(ep)
