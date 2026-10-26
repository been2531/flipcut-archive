"""ai-story — GGT Clean 85%-Open-Map, Steady Hold & Living Choreography Build v12 (2026-10-27 KST), ~57.5 s, Track 2: AI Story + Map.
Modeled 1:1 on `PPe8yNfztYc` and `oGrW_SVy-UI` (@GeoGlobeTales Cleanliness, Steady Holds & Living Motion):
1. Steady Hold & Wide Framing Discipline:
   - Destination holds stay rock-steady (`< 12%` gentle breathing drift, ZERO 2x-3x zoom-ins during explanations!).
   - Wide North America academic network (`L04`) holds steady at `5,450 -> 5,150 km` so `MIT`, `Toronto`, and `Stanford` stay 100% inside safe 9:16 margins!
2. Staged Word-Synced Choreography & Continuous Living Motion (`t590u`):
   - Beat 1 (L02-L03 1956 Dartmouth): L02 traces Dartmouth Green perimeter + `"Dartmouth College"` arrow; L03 pops `"1956"` + **IBM 704** Polaroid -> **John McCarthy** medallion -> progressive `"Artificial Intelligence"` highlighter with continuous floating motion & radar pulse!
   - Beat 2 (L04 North America Network): Sequential node-by-node draw (`MIT -> Toronto -> Stanford`) with continuous glowing neural data packets travelling along both arcs!
   - Beat 3 (L05 2016 London DeepMind): **Google DeepMind** logo medallion fires continuous travelling golden/cyan synapse pulses across the 3-layer neural network!
   - Beat 4 (L06 2016 Seoul AlphaGo Match): **3D Kaya Go Board (`Move 37`)** vs **Lee Sedol** portrait medallion + sequential 5-game scoreboard pips (`W-W-W-L-W`) lighting up one by one!
   - Beat 5 (L07-L08 2022 San Francisco OpenAI & Time to Reach 100M Users):
     - L07: **OpenAI** logo badge springs in over Mission District with expanding global adoption wave rings.
     - L08: Bold **`"Time to Reach 100M Users"`** header + 3 sequential time-proportional bars (`Netflix · 10 Years` `540px` long red bar -> `Instagram · 2.5 Years` `345px` medium magenta bar -> `ChatGPT` `95px` ultra-short glowing emerald sprint bar + `"ChatGPT · 2 Months! ⚡ (50x Faster)"` callout) with ZERO text clipping!
   - Beat 6 (L09 Abilene, Texas 1.2 GW Stargate): 3D AI Supercluster Rack + progressive golden power beam + continuous travelling gigawatt energy pulses feeding `1.2 GW = 1,000,000 HOMES`!"""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, ggt_sprites as GS, svg_art as SA, cinema_fx as CFX, ggt_cinema_skills as CS, usflag
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H,clamp
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("HeroFocus","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","DartmouthWorkshopFX","LabNetworkFX","DeepMindNeuralTreeFX","GoBoardFX","FlightArcFX","ChatPromptFX","DataCenterFX"):
    K.ROLL_SHAPES.add(n)

TRACK="ai"
COUNTRY="USA"
DIRECT_OPEN=True
LENGTH_WHY="57s @GeoGlobeTales unhurried narrative pacing: camera holds each destination steadily until explanation finishes before flying on"
OPENING_STYLE=dict(
    flag="opens at regional New England view (420 km) highlighting the New Hampshire state polygon, then dives smoothly into Dartmouth College",
    focus="progressive gold state border on New Hampshire -> progressive cyan perimeter on Dartmouth Hall in Hanover, NH",
    camera="opens over New Hampshire / New England (420 km frame, -71.6W 43.8N) and glides smoothly down into Dartmouth Hall (6.2 km)"
)
TLK=dict(gaps={"L01":0.35,"L02":0.30,"L03":1.05,"L04":0.75,"L05":2.10,"L06":1.55,"L07":0.30,"L08":1.65,"L09":0.75},default_gap=0.35,head=0.0,tail=2.2)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & outlines
NH_CENTER=(-71.58,43.85)           # New Hampshire state center for opening regional context
DART=(-72.2887,43.7044)           # Dartmouth Hall / Dartmouth Green, Hanover, NH
MIT=(-71.0942,42.3601)            # MIT, Cambridge, MA
TOR=(-79.3957,43.6629)            # U of Toronto, ON
STAN=(-122.1697,37.4275)          # Stanford University, Palo Alto, CA
DEEPMIND=(-0.1260,51.5342)        # Google DeepMind, Pancras Square, King's Cross, London
SEOUL_GO=(126.9756,37.5707)       # Four Seasons Hotel Gwanghwamun, Seoul (2016 AlphaGo match)
OPENAI=(-122.4148,37.7623)        # OpenAI Pioneer Building, 3180 18th St, Mission District, SF
ABILENE=(-99.7450,32.4550)        # Stargate AI Data Center Campus, Abilene, TX

DART_RING=[(-72.2904,43.7056),(-72.2870,43.7056),(-72.2870,43.7031),(-72.2904,43.7031),(-72.2904,43.7056)]
DM_RING=[(-0.1282,51.5356),(-0.1238,51.5356),(-0.1238,51.5327),(-0.1282,51.5327),(-0.1282,51.5356)]
SEOUL_RING=[(126.9733,37.5721),(126.9777,37.5721),(126.9777,37.5691),(126.9733,37.5691),(126.9733,37.5721)]
OAI_RING=[(-122.4170,37.7637),(-122.4126,37.7637),(-122.4126,37.7609),(-122.4170,37.7609),(-122.4170,37.7637)]
ABI_RING=[(-99.761,32.4665),(-99.729,32.4665),(-99.729,32.4435),(-99.761,32.4435),(-99.761,32.4665)]

def lerp_short(p,q,u,arch_deg=4.8):
    dlon=((q[0]-p[0]+180.0)%360.0)-180.0
    lon=((p[0]+dlon*u+180.0)%360.0)-180.0
    lat=p[1]+(q[1]-p[1])*u+arch_deg*math.sin(math.pi*u)
    return (lon,lat)
def km(k,lat=40.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Inter-Region Glides!)
U0=V(-71.65,43.82,420.0)
SEGS=[
    (0.0,1.40,V(-71.85,43.78,340.0),"drift"),                        # L01 regional hold on New Hampshire state polygon
    (1.40,a("L02",0.05),V(-72.2887,43.7044,7.4),"move"),             # L01->L02 smooth dive into Dartmouth College BEFORE 'Dartmouth' is spoken
    (a("L02",0.05),a("L03",0.0),V(-72.2887,43.7044,6.8),"drift"),    # L02 STEADY hold on Dartmouth Hall (7.4 -> 6.8 km, ratio=1.09)!
    (a("L03",0.0),b("L03",0.05),V(-72.2887,43.7044,6.2),"drift"),    # L03 STEADY hold on Dartmouth (6.8 -> 6.2 km, ratio=1.10)!
    (b("L03",0.05),a("L04",0.95),V(-96.6,40.8,5650),"move"),         # Smooth pull-out to 5,450 km after L03 finishes!
    (a("L04",0.95),b("L04",0.10),V(-96.6,41.0,5450),"drift"),        # L04 STEADY hold on wide North America (5,450 -> 5,150 km, ratio=1.06)!
    (b("L04",0.10),w("L05",6,-0.08),V(-0.1260,51.5342,10.5),"move"), # Fly across Atlantic to London after L04 finishes, landing BEFORE 'London'!
    (w("L05",6,-0.08),b("L05",0.12),V(-0.1260,51.5342,9.5),"drift"), # L05 STEADY hold on sharp London map (10.5 -> 9.5 km, ratio=1.11)!
    (b("L05",0.12),w("L06",3,-0.06),V(126.9756,37.5707,13.5),("arc",2850)), # Fly to Seoul AFTER L05 finishes, landing at 'Seoul'!
    (w("L06",3,-0.06),b("L06",0.12),V(126.9756,37.5707,12.2),"drift"),      # L06 STEADY hold on razor-sharp Seoul (13.5 -> 12.2 km, ratio=1.11)!
    (b("L06",0.12),w("L07",4,-0.08),V(-122.4148,37.7623,11.2),("arc",2850)),# Fly to SF AFTER L06 finishes, landing BEFORE 'San Francisco'!
    (w("L07",4,-0.08),a("L08",0.0),V(-122.4148,37.7623,10.2),"drift"),      # L07 STEADY hold on sharp SF (11.2 -> 10.2 km, ratio=1.10)!
    (a("L08",0.0),b("L08",0.12),V(-122.4148,37.7623,9.3),"drift"),          # L08 STEADY hold on SF while 100M bars animate (10.2 -> 9.3 km, ratio=1.10)!
    (b("L08",0.12),w("L09",2,-0.08),V(-99.7450,32.4550,11.5),("arc",980)),  # Fly to Abilene AFTER L08 finishes, landing BEFORE 'Abilene, Texas'!
    (w("L09",2,-0.08),b("L09",0.12),V(-99.7450,32.4550,10.4),"drift"),      # L09 STEADY hold on sharp Abilene (11.5 -> 10.4 km, ratio=1.11)!
    (b("L09",0.12),w("L10",9,-0.18),V(-74.5,42.8,1350),"move"),             # Pull out to 1,350 km before 'planet'
    (w("L10",9,-0.18),w("L10",12,0.05),V(-74.4,42.85,1310),"drift"),        # Settled payoff on 'planet wired for AI'
    (w("L10",12,0.05),TOT-0.08,U0,"move"),
    (TOT-0.08,TOT,U0,"drift"),                                       # Smooth return to New Hampshire regional view (U0) for exact loop seam!
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean 80%-Open-Map Actors with Continuous Living Motion
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class DartmouthWorkshopFX(gt.Actor):
    """Beat 1 (L03 1956 Dartmouth): Staged word-synced reveal + continuous living motion!
    - Stage 1 (`dt=0.0s`, on `'ten scientists met here'`): Tilted white-bordered Polaroid of the real **1956 IBM 704 Mainframe** (`ibm704_1956.jpg`) springs in with floating motion.
    - Stage 2 (`dt=0.65s`, on `'and coined'`): Circular gold-rimmed archival portrait medallion of **John McCarthy** (`john_mccarthy.jpg`) springs in with active gold halo pulse.
    - Stage 3 (`dt=1.35s`, on `'the term artificial intelligence'`): Progressive yellow highlight banner **`"Artificial Intelligence"`** sweeps left-to-right!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 225)
    def __init__(s,t0,t1,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","scientists"); s.at=at; s.fo=fo
        s.im_ibm=CS.archival_sticker("ibm704_1956.jpg", 275, 185, circle=False, rim_px=8, tint_sepia=True)
        s.im_mcc=CS.archival_sticker("john_mccarthy.jpg", 175, 175, circle=True, rim_px=7, tint_sepia=True)
        s.f_ai=GS._font("Fredoka",700,34)
        s.f_nm=GS._font("Fredoka",700,25)
    def screen_px(s,view,t): return 340.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        cx,cy=W/2,by+s.callout_offset[1]
        # Continuous golden pulse ring at Dartmouth Hall
        ph_r=(dt*1.1)%1.0
        cv.drawCircle(bx,by,22+110*ph_r,_st((255,214,40),0.75*al*(1-ph_r),4.0))

        u_ln=GS._ee(clamp(dt/0.35))
        if u_ln>0.02:
            pa=skia.Path(); pa.moveTo(float(bx),float(by+22)); pa.lineTo(float(cx),float(cy-95))
            CS.draw_progressive_path(cv,pa,u_ln,col=(255,214,40),core_w=4.5,glow_w=14.0,al=al,show_head=(u_ln<0.95))
            ph_l=(dt*1.5)%1.0
            cv.drawCircle(bx+(cx-bx)*ph_l,(by+22)+(cy-95-by-22)*ph_l,8,PR.P((255,255,255),0.9*al))
        # Stage 1: Real 1956 IBM 704 Polaroid Card with continuous float
        u_card=GS._spring(dt-0.05)
        if u_card>0.02:
            bob1=math.sin(dt*3.0)*6.5
            SA.draw_img(cv,s.im_ibm,cx-135,cy-12+bob1,scale=u_card*(1.0+0.025*math.sin(dt*3.5)),rot_deg=-3.0+math.cos(dt*2.2)*2.0,al=al)
        # Stage 2: John McCarthy Circular Archival Portrait Medallion
        u_m=GS._spring(dt-0.65)
        if u_m>0.02:
            bob2=math.cos(dt*2.9)*6.5
            SA.draw_img(cv,s.im_mcc,cx+165,cy-12+bob2,scale=u_m*(1.0+0.025*math.cos(dt*3.4)),rot_deg=math.sin(dt*2.0)*1.8,al=al)
            GS._cstr(cv,"John McCarthy",cx+165,cy+98*u_m+bob2*0.5,s.f_nm,(255,255,255),al*u_m,outline_w=8.0)
        # Stage 3: Progressive Yellow Highlighter Banner ('"Artificial Intelligence"') synced to 'coined the term artificial intelligence'
        u_hl=GS._ee(clamp((dt-1.30)/1.10))
        if u_hl>0.02:
            hw_full=510.0; hh=58.0; hy=cy+134.0+math.sin(dt*3.2)*3.5
            rc_h=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-hw_full/2,hy-hh/2,hw_full*u_hl,hh),15,15)
            cv.drawRRect(rc_h,PR.P((0,0,0),0.52*al,blur=8))
            cv.drawRRect(rc_h,PR.P((255,222,36),0.98*al))
            cv.drawRRect(rc_h,_st((255,255,255),0.96*al,4.0))
            if u_hl>0.20:
                txt='"Artificial Intelligence"'
                n_ch=max(4,int(round(len(txt)*clamp((u_hl-0.10)/0.80))))
                GS._cstr(cv,txt[:n_ch],cx,hy+12,s.f_ai,(14,18,26),al,shadow=False,outline_w=0)

class LabNetworkFX(gt.Actor):
    """Beat 2 (L04 Wide North America `w = 5,450 -> 5,150 km`): Sequential progressive route (`MIT -> Toronto -> Stanford`)
    with university shields, bold standalone names, and continuous travelling neural data packets!"""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","labs"); s.fo=fo
        s.arc1=[lerp_short(MIT,TOR,u,arch_deg=1.8) for u in np.linspace(0,1,32)]
        s.arc2=[lerp_short(TOR,STAN,u,arch_deg=5.5) for u in np.linspace(0,1,48)]
        s.wide_pts=[MIT,TOR,STAN]
    def screen_px(s,view,t): return 400.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        p_mit=_sc(view,MIT); p_tor=_sc(view,TOR); p_stn=_sc(view,STAN)
        frz=(dt>=2.10)

        u_a1=GS._ee(clamp((dt-0.22)/0.65))
        if u_a1>0.01:
            pa1=skia.Path(); pts1=[_sc(view,p) for p in s.arc1]; pa1.moveTo(*pts1[0])
            for q in pts1[1:]: pa1.lineTo(*q)
            CS.draw_progressive_path(cv,pa1,u_a1,col=(80,235,255),core_w=6.0,glow_w=20.0,al=al,show_head=(u_a1<0.98))
            ph1=(dt*0.95)%1.0
            if ph1<=u_a1:
                idx1=min(len(pts1)-1,int(ph1*(len(pts1)-1)))
                cv.drawCircle(pts1[idx1][0],pts1[idx1][1],14,PR.P((80,235,255),0.85*al,blur=5))
                cv.drawCircle(pts1[idx1][0],pts1[idx1][1],7,PR.P((255,255,255),al))

        u_a2=GS._ee(clamp((dt-0.90)/1.10))
        if u_a2>0.01:
            pa2=skia.Path(); pts2=[_sc(view,p) for p in s.arc2]; pa2.moveTo(*pts2[0])
            for q in pts2[1:]: pa2.lineTo(*q)
            CS.draw_progressive_path(cv,pa2,u_a2,col=(80,235,255),core_w=6.0,glow_w=20.0,al=al,show_head=(u_a2<0.98))
            ph2=(dt*0.80)%1.0
            if ph2<=u_a2:
                idx2=min(len(pts2)-1,int(ph2*(len(pts2)-1)))
                cv.drawCircle(pts2[idx2][0],pts2[idx2][1],14,PR.P((255,214,40),0.85*al,blur=5))
                cv.drawCircle(pts2[idx2][0],pts2[idx2][1],7,PR.P((255,255,255),al))

        bob0=math.sin(dt*3.1)*5.0
        CS.draw_progressive_callout(cv,p_mit[0],p_mit[1],p_mit[0]-135,p_mit[1]+135,"MIT",dt,
                                    col=(255,255,255),dot_col=(235,65,75),sz=50,bend=0.24,al=al)
        SA.draw_img(cv,SA.univ_crest_svg("MIT",frozen=frz),p_mit[0],p_mit[1]+bob0,scale=0.80*GS._spring(dt)*(1.0+0.025*math.sin(dt*3.6)),al=al)

        if dt>=0.65:
            bob1=math.cos(dt*3.0)*5.0
            CS.draw_progressive_callout(cv,p_tor[0],p_tor[1],p_tor[0]-140,p_tor[1]-140,"Toronto",dt-0.65,
                                        col=(255,255,255),dot_col=(80,215,255),sz=50,bend=-0.24,al=al)
            SA.draw_img(cv,SA.univ_crest_svg("TORONTO",frozen=frz),p_tor[0],p_tor[1]+bob1,scale=0.80*GS._spring(dt-0.65)*(1.0+0.025*math.cos(dt*3.4)),al=al)

        if dt>=1.50:
            bob2=math.sin(dt*3.2+1.0)*5.0
            CS.draw_progressive_callout(cv,p_stn[0],p_stn[1],p_stn[0]+150,p_stn[1]-140,"Stanford",dt-1.50,
                                        col=(255,255,255),dot_col=(255,214,40),sz=50,bend=0.24,al=al)
            SA.draw_img(cv,SA.univ_crest_svg("STANFORD",frozen=frz),p_stn[0],p_stn[1]+bob2,scale=0.80*GS._spring(dt-1.50)*(1.0+0.025*math.sin(dt*3.8)),al=al)

class DeepMindNeuralTreeFX(gt.Actor):
    """Beat 3 (L05 2016 London DeepMind): Enters AFTER camera has landed on sharp London (`lon15_hr`) and `London` arrow+label has drawn!
    - Left (`cx - 195`): **Google DeepMind Official Geometric Logo Medallion** rotating & floating continuously.
    - Right: 3-layer glowing neural wave firing continuous travelling golden/cyan synapse pulses into the Go stone nodes!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","dmtree"); s.at=at; s.fo=fo
        s.im_dm=SA.deepmind_logo_svg()
        s.f_sub=GS._font("Fredoka",700,30)
    def screen_px(s,view,t): return 350.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        cx,cy=W/2,by+s.callout_offset[1]
        u_ln=GS._ee(clamp(dt/0.35))
        pa_l=skia.Path(); pa_l.moveTo(float(bx),float(by+22)); pa_l.lineTo(float(cx-195),float(cy-85))
        CS.draw_progressive_path(cv,pa_l,u_ln,col=(80,235,255),core_w=4.5,glow_w=14.0,al=al,show_head=(u_ln<0.95))

        layers=[3, 4, 2]
        xs=[-35.0, 105.0, 235.0]
        layer_pts=[]
        for li,nc in enumerate(layers):
            ys=np.linspace(-68.0,68.0,nc)
            layer_pts.append([(float(cx+xs[li]),float(cy+yv)) for yv in ys])

        p_logo=[(float(cx-195.0),float(cy))]
        all_layers=[p_logo]+layer_pts
        for li in range(len(all_layers)-1):
            u_seg=GS._ee(clamp((dt-0.08-li*0.25)/0.38))
            if u_seg<=0.01: continue
            pA,pB=all_layers[li],all_layers[li+1]
            for i_a,(xa,ya) in enumerate(pA):
                for i_b,(xb,yb) in enumerate(pB):
                    is_gold=((i_a+i_b)%2==0 or li==len(all_layers)-2)
                    col_e=(255,214,45) if is_gold else (80,235,255)
                    wd_e=5.0 if is_gold else 3.2
                    ex,ey=xa+(xb-xa)*u_seg,ya+(yb-ya)*u_seg
                    cv.drawLine(xa,ya,ex,ey,_st((0,0,0),0.55*al,wd_e+5.0,4))
                    cv.drawLine(xa,ya,ex,ey,_st(col_e,0.95*al,wd_e))
                    # Continuous travelling synapse pulse along each active connection
                    if is_gold and u_seg>=0.95:
                        ph_s=(dt*1.85+li*0.28+i_a*0.19+i_b*0.31)%1.0
                        sx,sy=xa+(xb-xa)*ph_s,ya+(yb-ya)*ph_s
                        cv.drawCircle(sx,sy,9.5,PR.P((255,214,45),0.85*al,blur=4))
                        cv.drawCircle(sx,sy,4.5,PR.P((255,255,255),al))

        for li,pts_l in enumerate(layer_pts):
            u_nd=GS._spring(dt-0.12-li*0.22)
            if u_nd<=0.01: continue
            for ni,(nx,ny) in enumerate(pts_l):
                is_hot=(li==len(layer_pts)-1 and ni==0) or (li==1 and ni in (1,2))
                nc_col=(255,214,40) if is_hot else (35,195,255)
                pulse_r=1.0+0.12*math.sin(dt*5.0+li+ni)
                r_n=(19.0 if is_hot else 14.0)*u_nd*pulse_r
                cv.drawCircle(nx,ny+3,r_n+4,PR.P((0,0,0),0.58*al,blur=5))
                cv.drawCircle(nx,ny,r_n,PR.P((255,255,255),al))
                cv.drawCircle(nx,ny,r_n*0.72,PR.P(nc_col,al))

        u_dm=GS._spring(dt)
        if u_dm>0.02:
            bob=math.sin(dt*3.0)*6.0
            SA.draw_img(cv,s.im_dm,cx-195,cy+bob,scale=1.02*u_dm*(1.0+0.025*math.sin(dt*3.5)),rot_deg=math.sin(dt*2.2)*3.0,al=al)
            GS._cstr(cv,"Google DeepMind",cx,cy+118*u_dm+bob*0.4,s.f_sub,(80,235,255),al*u_dm,outline_w=9.0)

class GoBoardFX(gt.Actor):
    """Beat 4 (L06 2016 Seoul AlphaGo Match): Enters AFTER camera has landed on razor-sharp `seoul15_hr` and `Seoul` arrow+label has drawn!
    - Left (`cx - 140`): **3D Kaya-Wood Go Board** with pulsing golden shockwaves on `Move 37` + sequential 5-game scoreboard pips (`W-W-W-L-W`)!
    - Right (`cx + 165`): Real circular archival portrait medallion of **World Champion Lee Sedol** with continuous floating motion."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","goboard"); s.at=at; s.fo=fo
        s.im_go=SA.go_board_3d_svg()
        s.im_lee=CS.archival_sticker("lee_sedol_2016.jpg", 180, 180, circle=True, rim_px=8, tint_sepia=False)
        s.f_nm=GS._font("Fredoka",700,28)
    def screen_px(s,view,t): return 350.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        cx,cy=W/2,by+s.callout_offset[1]
        u_ln=GS._ee(clamp(dt/0.35))
        pa_l=skia.Path(); pa_l.moveTo(float(bx),float(by+22)); pa_l.lineTo(float(cx-135),float(cy-88))
        CS.draw_progressive_path(cv,pa_l,u_ln,col=(255,214,40),core_w=4.5,glow_w=14.0,al=al,show_head=(u_ln<0.95))

        u_go=GS._spring(dt-0.06)
        if u_go>0.02:
            bob1=math.sin(dt*3.1)*6.0
            SA.draw_img(cv,s.im_go,cx-140,cy+bob1,scale=1.08*u_go*(1.0+0.02*math.sin(dt*3.6)),rot_deg=math.cos(dt*2.2)*1.8,al=al)
            mx37,my37=cx-140+31*u_go,cy-38*u_go+bob1
            ph=((dt)*1.6)%1.0
            cv.drawCircle(mx37,my37,(16+52*ph)*u_go,_st((255,214,40),0.95*al*(1-ph),5.0))
            GS._cstr(cv,"AlphaGo · Move 37",cx-140,cy+124*u_go+bob1*0.4,s.f_nm,(255,214,40),al*u_go,outline_w=8.0)

        u_lee=GS._spring(dt-0.38)
        if u_lee>0.02:
            bob2=math.cos(dt*2.9)*6.5
            SA.draw_img(cv,s.im_lee,cx+165,cy-6+bob2,scale=0.95*u_lee*(1.0+0.025*math.cos(dt*3.4)),rot_deg=math.sin(dt*2.1)*2.0,al=al)
            GS._cstr(cv,"Lee Sedol",cx+165,cy+124*u_lee+bob2*0.4,s.f_nm,(255,255,255),al*u_lee,outline_w=8.0)

        # Sequential 5-game match scoreboard pips (4 wins gold, 1 loss white) lighting up across the beat
        for g_i,is_win in enumerate((True,True,True,False,True)):
            u_p=GS._spring(dt-0.45-g_i*0.36)
            if u_p<=0.02: continue
            px_g=cx-96+g_i*48; py_g=cy-122
            col_g=(255,214,40) if is_win else (235,240,248)
            cv.drawCircle(px_g,py_g,14*u_p,PR.P((14,18,26),0.9*al))
            cv.drawCircle(px_g,py_g,14*u_p,_st((255,255,255),al,3.0))
            cv.drawCircle(px_g,py_g,9*u_p,PR.P(col_g,al))

class FlightArcFX(gt.Actor):
    """Progressively draws the glowing intercontinental flight trajectory (`0% -> 100%`) synchronized with the camera flight,
    with a 3D studio plane (`plane.png`) riding the growing tip, and fades out cleanly on arrival so the landing beat is 100% clean!"""
    z=20; qc_kind="region"; vehicle=False; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,p0,p1,dur=1.4,fo=0.20,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","arc"); s.p0=p0; s.p1=p1; s.dur=dur; s.fo=fo
        s.path=[lerp_short(p0,p1,u) for u in np.linspace(0,1,56)]
        s.im_pl=CS.hf_img("plane")
    def screen_px(s,view,t): return 220.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.12,s.fo)
        if al<=0.01 or t<s.t0: return
        u=GS._ee(clamp((t-s.t0)/s.dur))
        pts=[_sc(view,p) for p in s.path]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        head=CS.draw_progressive_path(cv,pa,u,col=(80,235,255),core_w=6.5,glow_w=22.0,al=al,show_head=True)
        if head and s.im_pl is not None:
            hx,hy,ang=head
            SA.draw_img(cv,s.im_pl,hx,hy,scale=0.19,rot_deg=ang+45.0,al=al)

class ChatPromptFX(gt.Actor):
    """Beat 5 (L07-L08 2022 San Francisco OpenAI): Two-stage word-synced reveal + 100% crystal-clear, zero-clipping bar chart (`t586u-t589u`)!
    - Stage 1 (`L07`: `'OpenAI launched ChatGPT to the world'`): Expanding emerald global wave rings + official **OpenAI** badge at Pioneer Building.
    - Stage 2 (`L08`: `'In just two months, it reached 100 million users'`):
      - Bold header **`"Time to Reach 100M Users"`** centered above the chart.
      - Bar lengths proportional to time taken (Shorter Bar = Faster!):
        1. `[Netflix]` — **Long red bar (`540 px`)** with `"Netflix · 10 Years"` (`237 px`) fitting 100% inside with `240 px` to spare!
        2. `[Instagram]` — **Medium magenta bar (`345 px`)** with `"Instagram · 2.5 Years"` (`277 px`) fitting 100% inside with `20 px` to spare!
        3. `[ChatGPT]` — **Ultra-short glowing emerald sprint bar (`95 px`)** + bold glowing callout right beside it: **`"ChatGPT · 2 Months! ⚡ (50x Faster)"`**!"""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,t_bars,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","chat"); s.at=at; s.fo=fo; s.t_bars=t_bars
        s.im_nf=SA.brand_app_logo_svg("NETFLIX")
        s.im_ig=SA.brand_app_logo_svg("INSTAGRAM")
        s.im_oa=SA.brand_app_logo_svg("OPENAI")
        s.f_hdr=GS._font("Fredoka",700,32)
        s.f_bar=GS._font("Fredoka",700,28)
        # Automated preflight pill-fit audit declarations: (font, text, container_width_px, required_padding_px)
        s.pill_checks=[
            (s.f_bar, "Netflix · 10 Years",    540.0, 64.0),
            (s.f_bar, "Instagram · 2.5 Years", 345.0, 58.0),
        ]
    def screen_px(s,view,t): return 370.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        # Stage 1 (L07): Expanding emerald adoption wave rings + floating OpenAI badge at Pioneer Building
        for i in range(2):
            ph=((dt)*0.85+i/2.0)%1.0; r=32+185*ph; aa=al*(1-ph)**1.2
            cv.drawCircle(bx,by,r,_st((20,225,165),0.52*aa,9,4)); cv.drawCircle(bx,by,r,_st((220,255,245),0.90*aa,2.8))
        u_oa=GS._spring(dt)
        bob_oa=math.sin(dt*3.1)*5.5
        SA.draw_img(cv,s.im_oa,bx,by-58+bob_oa,scale=0.92*u_oa*(1.0+0.025*math.sin(dt*3.6)),rot_deg=dt*18.0,al=al)

        # Stage 2 (L08): "Time to Reach 100M Users" sequential comparison bars
        dt_b=t-s.t_bars
        if dt_b<=0: return
        cx,cy=W/2,by+s.callout_offset[1]
        u_hdr=GS._spring(dt_b)
        GS._cstr(cv,"Time to Reach 100M Users (Shorter = Faster!)",cx,cy-132,s.f_hdr,(255,214,40),al*u_hdr,outline_w=9.0)

        bars=[
            (-68.0, 540.0, "Netflix · 10 Years",    (215, 36, 42),  s.im_nf, 0.08, True),
            ( 14.0, 345.0, "Instagram · 2.5 Years", (195, 55, 165), s.im_ig, 0.55, True),
            ( 96.0,  95.0, "ChatGPT · 2 Months! (50x Faster)", (20, 225, 155), s.im_oa, 1.05, False),
        ]
        x_start=cx-315.0
        for idx,(oy,w_full,lbl,b_col,im_logo,d_st,inside) in enumerate(bars):
            loc_b=dt_b-d_st
            if loc_b<=0: continue
            u_b=GS._ee(clamp(loc_b/0.55))
            ry=cy+oy+math.sin(dt*3.0+idx)*2.5
            h_b=52.0; w_cur=max(56.0,w_full*u_b)
            rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x_start,ry-h_b/2,w_cur,h_b),26,26)
            cv.drawRRect(rc,PR.P((0,0,0),0.55*al,blur=9))
            cv.drawRRect(rc,_st((255,255,255),al,6.0))
            cv.drawRRect(rc,PR.P(b_col,al))
            if not inside:
                # Pulsing emerald sprint glow on the ultra-short ChatGPT bar!
                pulse_r=22.0+8.0*math.sin(dt*6.0)
                cv.drawCircle(x_start+w_cur,ry,pulse_r,PR.P((118,255,195),0.75*al,blur=10))
            SA.draw_img(cv,im_logo,x_start-6,ry,scale=0.84*GS._spring(loc_b),al=al)
            if u_b>0.65:
                al_t=al*clamp((u_b-0.65)/0.30)
                if inside:
                    GS._lstr(cv,lbl,x_start+48,ry+10,s.f_bar,(255,255,255),al_t,shadow=True,outline_w=6.0)
                else:
                    # Drawn cleanly to the RIGHT of the short 95px sprint bar so zero characters ever touch a bar edge!
                    GS._lstr(cv,lbl,x_start+w_full+20,ry+10,s.f_bar,(118,255,185),al_t,shadow=True,outline_w=8.0)

class DataCenterFX(gt.Actor):
    """Beat 6 (L09 Abilene, Texas 1.2 GW Stargate): Enters AFTER camera has landed on sharp `abi14_hr` and `Abilene, Texas` arrow+label has drawn!
    - Left (`cx - 135`): **OpenAI Logo Badge** + **Isometric 3D AI Supercluster Server Rack** with continuous floating motion.
    - Right (`cx + 165`): Progressive golden power beam + continuous travelling gigawatt energy pulses feeding the **3D Residential Homes Cutout** + **`1.2 GW = 1,000,000 HOMES`**!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","dc"); s.at=at; s.fo=fo
        s.im_oa=SA.brand_app_logo_svg("OPENAI")
        s.im_srv=SA.server_tower_isometric_svg()
        s.im_apt=CS.hf_img("apartment")
        s.f_gw=GS._font("Fredoka",700,36)
    def screen_px(s,view,t): return 350.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        u_grid=GS._ee(clamp(dt/0.55))
        for idx_g,(dx,dy) in enumerate(((-185,-80),(185,-80),(-185,80),(185,80))):
            pa_g=skia.Path(); pa_g.moveTo(float(bx+dx),float(by+dy)); pa_g.lineTo(float(bx),float(by))
            CS.draw_progressive_path(cv,pa_g,u_grid,col=(255,214,45),core_w=4.5,glow_w=14.0,al=al,show_head=(u_grid<0.96))
            ph_g=(dt*1.4+idx_g*0.25)%1.0
            if ph_g<=u_grid:
                cv.drawCircle(bx+dx*(1-ph_g),by+dy*(1-ph_g),7,PR.P((255,255,255),0.9*al))

        cx,cy=W/2,by+s.callout_offset[1]
        u_sv=GS._spring(dt-0.08)
        if u_sv>0.02:
            bob1=math.sin(dt*3.0)*6.0
            SA.draw_img(cv,s.im_srv,cx-135,cy-10+bob1,scale=1.12*u_sv*(1.0+0.02*math.sin(dt*3.5)),al=al)
            SA.draw_img(cv,s.im_oa,cx-225,cy-55+bob1,scale=0.82*u_sv,rot_deg=dt*18.0,al=al)

        u_pw=GS._ee(clamp((dt-0.45)/0.55))
        if u_pw>0.02:
            pa_p=skia.Path(); pa_p.moveTo(float(cx-55),float(cy-10)); pa_p.lineTo(float(cx+95),float(cy-10))
            CS.draw_progressive_path(cv,pa_p,u_pw,col=(255,214,40),core_w=6.5,glow_w=20.0,al=al,show_head=(u_pw<0.95))
            ph_p=(dt*1.8)%1.0
            if ph_p<=u_pw:
                px_e=cx-55+150*ph_p
                cv.drawCircle(px_e,cy-10,14,PR.P((255,214,40),0.85*al,blur=5))
                cv.drawCircle(px_e,cy-10,7,PR.P((255,255,255),al))

        u_hm=GS._spring(dt-0.75)
        if u_hm>0.02 and s.im_apt is not None:
            bob2=math.cos(dt*2.9)*5.5
            SA.draw_img(cv,s.im_apt,cx+165,cy-10+bob2,scale=0.25*u_hm*(1.0+0.025*math.cos(dt*3.4)),al=al)
        if dt>0.85:
            n_hm=int(round(1000000*clamp((dt-0.85)/1.8)))
            GS._cstr(cv,f"1.2 GW = {max(100000,n_hm):,} HOMES",cx,cy+128,s.f_gw,(255,214,40),al*clamp((dt-0.85)/0.25),outline_w=10.0)

# ---------------------------------------------------------------- actors
A=[]; CYAN=(80,225,255); YEL=(255,214,40); GRN=(20,215,165)
NUM=("scr",0.5,0.255)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.12,fi=0.01,fo=0.01,tag="clarity"))

# --- L01 Opening Regional Context (`t=0.0..2.4s`, `oGrW_SVy-UI` @0-8s style!):
A.append(GS.StateFillFX(0.0,a("L02",0.35),[("USA","New Hampshire")],col=YEL,fill_a=0.45,core=6.0,glow=22,stagger=0.0,tag="open_nh"))
A.append(GM.CountryLabel(-1.0,1.40,"NEW HAMPSHIRE",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=NH_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(0.0,a("L02",0.35),[DART_RING],dim=0.0,ring=False,closed=True,col=CYAN,core=3.0,glow=12,tag="hook"))

# --- Beat 1 (L02-L03 1956 Dartmouth College): Steady `7.4->6.2 km` hold -> Perimeter + 'Dartmouth College' -> Staged IBM 704 & McCarthy!
A.append(CS.ProgressivePerimeterFX(a("L02",0.05),b("L03",0.08),[DART_RING],col=YEL,fill_a=0.36,core=6.5,glow=22,trace_dur=0.55,tag="p_dart"))
A.append(FX.HeroFocus(on("L02",2),b("L03",0.08),[DART_RING],dim=0.14,ring=True,closed=True,col=CYAN,tag="dart"))
A.append(GM.CountryLabel(on("L02",2,0.04),b("L02",-0.05),"Dartmouth College",(-72.2887,43.7115),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",2),beat_end=b("L02"),
                         arrow=dict(to=DART,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(GM.BigNum(on("L03",1),w("L03",7,-0.1),"1956",NUM,170,col=(255,218,45),word=("L03",1),beat_end=w("L03",7)))
A.append(DartmouthWorkshopFX(on("L03",2,0.10),b("L03",0.08),DART,tag="scientists"))

# --- Beat 2 (L04 Wide North America `w = 5,450 -> 5,150 km`: Camera arrives at `a("L04",0.65)` -> Sequential `MIT -> Toronto -> Stanford`)
A.append(LabNetworkFX(a("L04",0.85),b("L04",0.10),tag="labs"))

# --- Beat 3 (L05 2016 Google DeepMind in London: Steady `10.5->9.5 km` hold -> Arrow + 'London' -> DeepMind Logo & Living Neural Wave)
A.append(FlightArcFX(b("L04",0.10),w("L05",6,-0.08),MIT,DEEPMIND,dur=2.1,tag="to_lon"))
A.append(CS.ProgressivePerimeterFX(w("L05",6,-0.06),b("L05",0.12),[DM_RING],col=CYAN,fill_a=0.36,core=6.5,glow=22,trace_dur=0.50,tag="p_dm"))
A.append(FX.HeroFocus(on("L05",5),b("L05",0.12),[DM_RING],dim=0.14,ring=True,closed=True,col=CYAN,tag="deepmind"))
A.append(GM.BigNum(on("L05",2),w("L05",7,-0.12),"2016",NUM,165,col=(255,218,45),word=("L05",2),beat_end=w("L05",7)))
A.append(GM.CountryLabel(on("L05",7,0.06),b("L05",-0.25),"London",(-0.1260,51.545),cap=0.026,tilt=-4.0,stagger=0.03,word=("L05",7),beat_end=b("L05"),
                         arrow=dict(to=DEEPMIND,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(DeepMindNeuralTreeFX(w("L05",7,0.40),b("L05",0.12),DEEPMIND,tag="dmtree"))

# --- Beat 4 (L06 2016 Seoul AlphaGo Match: Steady `13.5->12.2 km` hold on `seoul15_hr` -> Arrow + 'Seoul' -> Go Board vs Lee Sedol)
A.append(FlightArcFX(b("L05",0.12),w("L06",3,-0.06),DEEPMIND,SEOUL_GO,dur=1.15,tag="to_seoul"))
A.append(CS.ProgressivePerimeterFX(w("L06",3,-0.04),b("L06",0.12),[SEOUL_RING],col=CYAN,fill_a=0.36,core=6.5,glow=22,trace_dur=0.50,tag="p_seoul"))
A.append(FX.HeroFocus(on("L06",3),b("L06",0.12),[SEOUL_RING],dim=0.14,ring=True,closed=True,col=CYAN,tag="seoul_hero"))
A.append(GM.CountryLabel(on("L06",3,0.06),w("L06",10,-0.55),"Seoul",("scr",0.36,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L06",3),beat_end=b("L06"),
                         arrow=dict(to=("scr",0.48,0.42),off=(0,0),bend=0.25,w=5,head=18)))
A.append(GoBoardFX(w("L06",3,0.42),b("L06",0.12),SEOUL_GO,tag="go_seoul"))
A.append(GM.BigNum(on("L06",10),b("L06",0.12),"4 - 1",NUM,175,col=(255,218,45),word=("L06",10),beat_end=b("L06")))

# --- Beat 5 (L07-L08 2022 San Francisco OpenAI: Steady `11.2->9.3 km` hold on `sf15_hr` -> Staged OpenAI Wave (L07) -> 100M Bars (L08)!)
A.append(FlightArcFX(b("L06",0.12),w("L07",4,-0.08),SEOUL_GO,OPENAI,dur=2.1,tag="to_sf"))
A.append(CS.ProgressivePerimeterFX(w("L07",4,-0.06),b("L08",0.12),[OAI_RING],col=GRN,fill_a=0.36,core=6.5,glow=22,trace_dur=0.50,tag="p_sf"))
A.append(FX.HeroFocus(on("L07",8),b("L08",0.12),[OAI_RING],dim=0.14,ring=True,closed=True,col=GRN,tag="openai"))
A.append(GM.CountryLabel(on("L07",4,0.06),b("L07",-0.10),"San Francisco",("scr",0.50,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",4),beat_end=b("L07"),
                         arrow=dict(to=("scr",0.50,0.42),off=(0,0),bend=-0.25,w=5,head=18)))
A.append(ChatPromptFX(on("L07",10,0.20),b("L08",0.12),a("L08",0.0),OPENAI,tag="chat"))
A.append(GM.BigNum(on("L08",6),b("L08",0.12),"100M",NUM,185,col=(255,218,45),word=("L08",6),beat_end=b("L08")))

# --- Beat 6 (L09 Abilene, Texas 1.2 GW Stargate: Steady `11.5->10.4 km` hold on `abi14_hr` -> Arrow + 'Abilene, Texas' -> Living Supercluster)
A.append(FlightArcFX(b("L08",0.12),w("L09",2,-0.08),OPENAI,ABILENE,dur=1.4,tag="to_abi"))
A.append(CS.ProgressivePerimeterFX(w("L09",2,-0.06),b("L09",0.12),[ABI_RING],col=YEL,fill_a=0.36,core=6.5,glow=24,trace_dur=0.55,tag="p_abi"))
A.append(FX.HeroFocus(on("L09",2),b("L09",0.12),[ABI_RING],dim=0.14,ring=True,closed=True,col=CYAN,tag="abilene"))
A.append(GM.CountryLabel(on("L09",2,0.06),b("L09",0.05),"Abilene, Texas",("scr",0.50,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L09",2),beat_end=b("L09"),
                         arrow=dict(to=("scr",0.50,0.42),off=(0,0),bend=-0.25,w=5,head=18)))
A.append(DataCenterFX(w("L09",2,0.40),b("L09",0.12),ABILENE,tag="dc"))

# --- L10 Payoff & Seamless Loop Return to New Hampshire Regional View (U0)
A.append(FlightArcFX(b("L09",0.12),w("L10",9,0.0),ABILENE,DART,dur=1.35,tag="to_dart_end"))
A.append(FX.HeroFocus(w("L10",9,-0.06),w("L10",11,0.15),[DART_RING,ABI_RING,OAI_RING],dim=0.14,ring=True,closed=True,col=CYAN,tag="payoff"))
A.append(GS.StateFillFX(w("L10",11,-0.05),TOT+1.0,[("USA","New Hampshire")],col=YEL,fill_a=0.45,core=6.0,glow=22,stagger=0.0,tag="loop_nh"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"NEW HAMPSHIRE",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=NH_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(w("L10",11,-0.05),TOT+0.5,[DART_RING],dim=0.0,ring=False,closed=True,col=CYAN,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","state / city / campus names on their spoken word (rule K)"),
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
    "nh8_hr":"New England regional bridge frames",
    "uk8_hr":"UK regional bridge frames",
    "west8_hr":"California regional bridge frames",
    "tx8_hr":"Texas regional bridge frames",
    "kor9":"non-Korea frames where camera is in Americas/Europe",
    "seoul_s2_12":"non-Seoul frames where camera is in Americas/Europe",
    "seoul15_hr":"non-Seoul close frames",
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
    ("nh8_hr",18000,28000,0.22),
    ("uk8_hr",18000,28000,0.22),
    ("west8_hr",18000,28000,0.22),
    ("tx8_hr",18000,28000,0.22),
    ("kor9",28000,42000,0.12),
    ("nh11_hr",145000,200000,0.08),
    ("lon11_hr",180000,240000,0.08),
    ("sv11_hr",220000,290000,0.08),
    ("seoul_s2_12",180000,250000,0.08),
    ("abi14_hr",280000,380000,0.08),
    ("dart15_hr",420000,580000,0.08),
    ("lon15_hr",420000,580000,0.08),
    ("seoul15_hr",420000,580000,0.08),
    ("sf15_hr",420000,580000,0.08)
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("ai-story",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-c.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=22,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L10",9),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["WHERE AI","WAS BORN"],hero="DartmouthWorkshopFX on Dartmouth College + cyan neural wavefront",t=None,view=(-72.2887,43.7044,5.5),label="Dartmouth, 1956",
           why="title: Where Was Artificial Intelligence Actually Born?")
if __name__=="__main__": run(ep)
