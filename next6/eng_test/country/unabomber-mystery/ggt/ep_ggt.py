"""unabomber-mystery — GGT map build t4 (2026-10-26 KST), ~45.0 s, Track 3: Mystery Cases + Map.
Upgraded with cinema_fx.py True-Crime / OSINT Documentary Visuals (Johnny Harris / Lemmino / Gone Girls / Velements Evidence Board style):
- Dark Noir Spotlight map grading (CinemaSpotlightFX mode='noir') during investigative beats so evidence boards, red strings, and
  spotlit buildings pop with dramatic contrast.
- Beat 1 (L02 Chicago 1978): 3D red pushpin on Northwestern Univ roof + 760px tactile manila FBI Case File Dossier card with
  yellow-and-black 'CRIME SCENE · DO NOT CROSS' hazard tape, wooden parcel schematic, and 'EVIDENCE #01' rubber stamp.
- Beat 2 (L03 Nationwide 16 Incidents): 16 3D red pushpins + manila evidence tags (#01..#16) connected by sagging catenary red yarn
  detective strings + crimson heatmap clusters + 820px documentary Timeline Year Scrub Bar (1978 -> 1995, '16 TARGETS · 17 YEARS').
- Beat 3 (L04 Western Postmark Hubs): Twin spotlights on SF Bay Area & Salt Lake City + two 395px tactile parchment envelope cards
  with authentic double-ring U.S.P.S. cancellation stamps, wavy killer bars, and postage marks.
- Beat 4 (L05-L06 Forensic Triangulation): 3 overlapping probability sector cones (Venn triangulation fans) converging on the
  Northern Rockies + 760px OSINT Geographic Profiling HUD & pulsing '?' radar scope.
- Beat 5 (L07-L08 1995 Linguistic Match): 850px tactile split document comparison — tilted Washington Post newsprint page vs
  paperclipped family archive letter with paper grain, yellow highlighter strips reading '"eat your cake and have it too"',
  red yarn link, and 'LINGUISTIC MATCH · 99.9%' forensic stamp.
- Beat 6 (L09-L10 Lincoln, Montana Cabin): Tactical OSINT reticle + semi-transparent 4m x 3m clearing footprint + 780px Architectural
  Blueprint card with a 3D isometric wireframe cutaway of the pitched-roof cabin and '[NO ELECTRICITY] · [NO RUNNING WATER]' badges."""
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
for n in ("FadeCut","WipeCut","HeroFocus","NeonTerr","GlowRoute","DistLine","CinemaSpotlightFX","ChicagoDossierFX","CaseBoard16FX","PostmarkHubFX","ForensicWebFX","ManifestoMatchFX","CabinBlueprintFX"):
    K.ROLL_SHAPES.add(n)

TRACK="mystery"
COUNTRY="USA"
OPENING_STYLE=dict(
    flag="US flag wipes from north-west (Montana Rockies) to south-east (Great Lakes / Chicago) with an amber forensic scan line",
    focus="amber forensic radar ring on Lincoln, Montana cabin in the northern Rockies",
    camera="opens high over the northern Rockies (-110W 45.5N, 2,600 km frame) and sweeps east-southeast toward Chicago"
)
TLK=dict(gaps={},default_gap=0.02,head=0.0,tail=1.85)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & 16 historical incidents
CHICAGO=(-87.6753,42.0565)         # #1-#2 Northwestern University, Evanston, IL (May 1978, May 1979)
SLC=(-111.8910,40.7608)            # Salt Lake City, UT postmark hub
SF_BAY=(-122.2730,37.8715)         # Berkeley / Oakland / SF Bay Area postmark hub
LINCOLN=(-112.6817,46.9056)        # Remote cabin site south of Lincoln, Montana

CASES_16=[
    (-87.68,42.06),  # #1 Evanston, IL (1978)
    (-89.20,40.50),  # #2 Illinois (1979)
    (-84.50,38.80),  # #3 Midwest flight corridor (1979)
    (-90.50,43.20),  # #4 Upper Midwest (1980)
    (-111.89,40.76), # #5 Salt Lake City, UT (1981)
    (-86.78,36.16),  # #6 Nashville, TN (1982)
    (-119.50,37.87), # #7 Northern California (1982)
    (-116.80,45.20), # #8 Pacific Northwest (1985)
    (-118.20,35.20), # #9 California (1985)
    (-83.74,42.28),  # #10 Ann Arbor, MI (1985)
    (-115.50,38.58), # #11 Western corridor (1985)
    (-109.50,37.80), # #12 Utah (1987)
    (-117.80,41.20), # #13 Western US (1993)
    (-82.50,40.20),  # #14 Eastern corridor (1993)
    (-85.20,34.20),  # #15 Southeast corridor (1994)
    (-114.20,39.80), # #16 Western US (1995)
]

CHI_RING=[(-87.6780,42.0585),(-87.6725,42.0585),(-87.6725,42.0545),(-87.6780,42.0545),(-87.6780,42.0585)]
CABIN_RING=[(-112.6835,46.9068),(-112.6798,46.9068),(-112.6798,46.9044),(-112.6835,46.9044),(-112.6835,46.9068)]

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))

USA_RINGS=[r for r in M.BYISO["USA"]["rings"] if len(r)>400 and np.asarray(r)[:,0].min()>-130]
def km(k,lat=42.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera
U0=V(-110.0,45.5,2600)
SEGS=[
    (0.0,1.0,V(-98.0,43.5,2100),"move"),                         # sweep ESE from Rockies toward Great Lakes
    (1.0,a("L02",0.7),V(-87.6753,42.0565,16.0),"move"),          # dive into Chicago / Evanston university campus
    (a("L02",0.7),a("L03",0.0),V(-87.6753,42.0565,9.2),"drift"), # L02 May 1978 Chicago
    (a("L03",0.0),a("L03",2.15),V(-100.0,39.5,3400),"move"),     # L03 pull out to full contiguous US (all 16 tags visible coast-to-coast!)
    (a("L03",2.15),a("L04",0.0),V(-104.0,39.5,2700),"drift"),
    (a("L04",0.0),w("L04",7,-0.15),V(-116.5,39.5,1750),"move"),  # L04 zoom to Western US hub view showing BOTH Salt Lake City & SF Bay Area!
    (w("L04",7,-0.15),a("L05",0.0),V(-117.2,39.8,1320),"drift"),
    (a("L05",0.0),a("L06",0.0),V(-114.0,41.8,1550),"drift"),     # L05 forensic map web across Western/Mountain US
    (a("L06",0.0),a("L07",0.0),V(-111.5,43.8,1150),"drift"),     # L06 forensic triangulation narrowing on the northern Rockies
    (a("L07",0.0),a("L08",0.0),V(-98.0,41.0,2400),"drift"),      # L07 1995 35,000-word manifesto across national network
    (a("L08",0.0),a("L09",0.0),V(-104.0,44.0,1150),"drift"),     # L08 brother recognizes rare phrases
    (a("L09",0.0),w("L09",11,-0.20),V(-112.6817,46.9056,18.0),"move"), # L09 fly >2,000 km west to Lincoln, Montana BEFORE label
    (w("L09",11,-0.20),a("L10",0.0),V(-112.6817,46.9056,9.5),"drift"),
    (a("L10",0.0),a("L11",0.0),V(-112.6817,46.9056,5.2),"drift"),# L10 3x4m plywood cabin in the woods
    (a("L11",0.0),w("L11",11,-0.15),V(-112.6817,46.9056,7.5),"drift"),
    (w("L11",11,-0.15),w("L11",14,0.05),V(-112.6817,46.9056,8.0),"drift"), # settled payoff on 'dot in the woods'
    (w("L11",14,0.05),TOT,U0,"move"),                            # loop back to U0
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

class ChicagoDossierFX(gt.Actor):
    """Beat 1 (L02): 3D red pushpin on Northwestern Univ roof + 740px tactile manila FBI Case File Dossier card with Crime-Scene tape."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 225)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","case1"); s.at=at; s.fo=fo
        s.f_tab=CFX._font("Fredoka",700,20)
        s.f_ttl=CFX._font("Fredoka",700,26)
        s.f_sub=CFX._font("Fredoka",600,21)
    def screen_px(s,view,t): return 320.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.45))
        # Pulsing amber crime-scene perimeter ring around the university building
        for k in range(2):
            ph=((t-s.t0)*0.85+k*0.5)%1.0; r=38+95*ph
            cv.drawCircle(bx,by,r,_st((255,190,40),0.6*al*(1-ph),4.5))
        CFX.draw_pushpin(cv,bx,by,al=al,scale=1.15)
        cx,cy=W/2,by+s.callout_offset[1]
        CFX.draw_catenary_string(cv,(bx,by),(cx,cy-105*u),al=al,sag=18.0,w=4.0)
        # 740px tactile manila FBI Case File folder card
        W_c,H_c=740*u,210*u
        cv.save(); cv.translate(cx,cy); cv.rotate(-1.5)
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,H_c),14,14)
        cv.drawRRect(rc,PR.P((0,0,0),0.6*al,blur=14))
        # Folder top tab
        tab=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W_c/2+18,-H_c/2-30*u,250*u,38*u),8,8)
        cv.drawRRect(tab,PR.P((222,206,172),0.96*al)); cv.drawRRect(tab,_st((90,75,52),0.9*al,2.5))
        cv.save(); cv.clipRRect(rc,doAntiAlias=True)
        cv.drawImageRect(CFX.paper_tex("manila"),skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,H_c),skia.SamplingOptions(),PR.P((255,255,255),0.97*al))
        cv.restore()
        cv.drawRRect(rc,_st((95,78,55),0.95*al,3.5))
        if u>0.65:
            CFX._lstr(cv,"FBI CASE FILE #UNABOM",-W_c/2+32,-H_c/2-6,s.f_tab,(40,32,22),al)
            # Polaroid evidence photo frame on left of folder
            px0,py0=-W_c/2+26,-H_c/2+22; pw,ph_p=150,158
            cv.drawRect(skia.Rect.MakeXYWH(px0,py0,pw,ph_p),PR.P((252,250,245),al))
            cv.drawRect(skia.Rect.MakeXYWH(px0+10,py0+10,pw-20,ph_p-42),PR.P((28,36,48),al))
            # Wooden parcel box isometric drawing inside polaroid
            bx_p,by_p=px0+pw/2,py0+66
            cv.drawRect(skia.Rect.MakeXYWH(bx_p-38,by_p-22,76,44),PR.P((168,118,68),al))
            cv.drawRect(skia.Rect.MakeXYWH(bx_p-38,by_p-22,76,44),_st((255,220,160),al,2.5))
            cv.drawLine(bx_p-38,by_p,bx_p+38,by_p,_st((220,40,40),al,2.5))
            cv.drawLine(bx_p,by_p-22,bx_p,by_p+22,_st((220,40,40),al,2.5))
            CFX._cstr(cv,"EXHIBIT A · PARCEL",px0+pw/2,py0+ph_p-10,CFX._font("Fredoka",700,15),(30,30,35),al)
            # Case details text on right of polaroid
            tx0=px0+pw+24
            CFX._lstr(cv,"INCIDENT #01 · EVANSTON, IL",tx0,-H_c/2+54,s.f_ttl,(25,28,34),al)
            CFX._lstr(cv,"LOC: NORTHWESTERN UNIV. ENGINEERING",tx0,-H_c/2+92,s.f_sub,(55,60,70),al)
            CFX._lstr(cv,"CLUE: HAND-CARVED WOODEN DEVICE",tx0,-H_c/2+124,s.f_sub,(55,60,70),al)
            CFX.draw_stamp(cv,W_c/2-125,H_c/2-46,"EVIDENCE #01",col=(205,28,28),al=al,tilt=-7.0,w=205,h=46,sz=23)
        cv.restore()
        # Crime-Scene yellow-and-black hazard tape banner across top of dossier
        if u>0.5:
            CFX.draw_crime_tape(cv,cx,cy-H_c/2-22,680*u,"CRIME SCENE · DO NOT CROSS · MAY 1978",al=al,tilt=1.2)

class CaseBoard16FX(gt.Actor):
    """Beat 2 (L03): Full US detective board with 16 3D pushpins, sagging red yarn strings, crimson heatmaps & Timeline Scrub Bar."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,pts,stagger=0.055,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cases16"); s.pts=pts; s.stg=stagger; s.fo=fo
        s.f_num=CFX._font("Fredoka",700,21)
    def screen_px(s,view,t): return 360.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        # 1. Warm crimson/amber heatmap glow around the 3 main cluster hubs (Chicago, SLC, SF)
        for hub_ll,r_hm in (((-87.68,41.8),150),((-111.89,40.76),130),((-120.5,38.2),165)):
            hx,hy=_sc(view,hub_ll)
            sh=skia.GradientShader.MakeRadial((hx,hy),r_hm,[skia.Color4f(0.95,0.22,0.18,0.38*al),skia.Color4f(0.95,0.55,0.15,0.16*al),skia.Color4f(0.95,0.22,0.18,0.0)],[0.0,0.55,1.0])
            cv.drawCircle(hx,hy,r_hm,PR.P(shader=sh,a=1.0))
        vis=[]
        for idx,p in enumerate(s.pts):
            dt=t-s.t0-idx*s.stg
            if dt<=0: continue
            u=FX._ee(gt.clamp(dt/0.25)); x,y=_sc(view,p)
            dy_off=-36 if idx%2==0 else 24
            vis.append((x,y,u,idx+1,dy_off))
        # 2. Sagging catenary red detective yarn strings connecting the 16 pins
        if len(vis)>=2:
            for (x0,y0,_,_,_),(x1,y1,u1,_,_) in zip(vis,vis[1:]):
                ex,ey=x0+(x1-x0)*u1,y0+(y1-y0)*u1
                CFX.draw_catenary_string(cv,(x0,y0),(ex,ey),al=0.9*al,sag=22.0,w=3.8)
        # 3. Tilted manila evidence tags (#1..#16) + 3D red pushpins
        for x,y,u,num,dy_off in vis:
            w_c,h_c=48*u,36*u
            rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-w_c/2,y+dy_off-h_c/2,w_c,h_c),6,6)
            cv.drawRRect(rc,PR.P((0,0,0),0.5*al,blur=5))
            cv.drawRRect(rc,PR.P((255,214,40),0.96*al)); cv.drawRRect(rc,_st((20,22,28),0.95*al,2.4))
            CFX.draw_pushpin(cv,x,y,al=al,scale=0.72*u)
            if u>0.6:
                CFX._cstr(cv,f"#{num}",x,y+dy_off+8,s.f_num,(18,20,25),al)
        # 4. Documentary Timeline Year Scrub Bar at bottom of safe zone (y=1140)
        prog=clamp((t-s.t0)/max(0.5,s.t1-s.t0-0.4))
        cur_yr=1978.0+17.0*prog
        n_act=max(1,len(vis))
        CFX.draw_timeline_ruler(cv,1115,[1978,1982,1985,1990,1995],cur_yr,badge_txt=f"UNABOM TASK FORCE · {n_act} / 16 TARGETS",al=al)

class PostmarkHubFX(gt.Actor):
    """Beat 3 (L04): Twin tactile parchment envelope dossier cards with authentic double-ring U.S.P.S. postmark stamps & wavy killer bars."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    callout_offset=(0, 210)
    def __init__(s,t0,t1,hubs,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","hubs"); s.hubs=hubs; s.fo=fo
        s.f_hdr=CFX._font("Fredoka",700,22)
        s.f_pm=CFX._font("Fredoka",700,18)
        s.f_sub=CFX._font("Fredoka",600,18)
    def screen_px(s,view,t): return 340.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.45))
        # Hubs: [SLC, SF_BAY]; place SF card on left (cx=285) and SLC card on right (cx=795) at y=980
        specs=[
            (s.hubs[1], 285.0, 995.0, -2.2, "OAKLAND · SF BAY", "OAKLAND, CA", "PM · 1985 · 94612", "4 DEVICES MAILED"),
            (s.hubs[0], 795.0, 995.0,  2.2, "SALT LAKE CITY",   "SALT LAKE, UT", "PM · 1987 · 84101", "FORENSIC HUB CLUE"),
        ]
        for hub_ll,cx,cy,tilt,title,city_st,pm_dt,sub_txt in specs:
            bx,by=_sc(view,hub_ll)
            # Pulsing radar ring + 3D red pushpin on city hub
            cv.drawCircle(bx,by,38,_st((255,214,60),0.85*al,4.0))
            CFX.draw_pushpin(cv,bx,by,al=al,scale=1.05)
            CFX.draw_catenary_string(cv,(bx,by),(cx,cy-110*u),al=al,sag=20.0,w=4.0)
            W_c,H_c=430*u,225*u
            cv.save(); cv.translate(cx,cy); cv.rotate(tilt)
            rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,H_c),12,12)
            cv.drawRRect(rc,PR.P((0,0,0),0.58*al,blur=12))
            cv.save(); cv.clipRRect(rc,doAntiAlias=True)
            cv.drawImageRect(CFX.paper_tex("manila"),skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,H_c),skia.SamplingOptions(),PR.P((255,255,255),0.97*al))
            # Red/blue airmail border ticks along top edge of envelope card
            for sx in np.arange(-W_c/2,W_c/2,36):
                c_am=(210,38,38) if int((sx+W_c)/36)%2==0 else (28,68,145)
                cv.drawRect(skia.Rect.MakeXYWH(float(sx),-H_c/2,22,8),PR.P(c_am,0.9*al))
            cv.restore()
            cv.drawRRect(rc,_st((90,74,50),0.95*al,3.2))
            if u>0.6:
                # Postage stamp box in top-right corner of envelope
                cv.drawRect(skia.Rect.MakeXYWH(W_c/2-68,-H_c/2+18,50,58),PR.P((185,42,42),0.9*al))
                cv.drawRect(skia.Rect.MakeXYWH(W_c/2-68,-H_c/2+18,50,58),_st((255,255,255),0.9*al,2.5))
                CFX._cstr(cv,"US",W_c/2-43,-H_c/2+54,s.f_pm,(255,255,255),al)
                # Double-ring circular U.S.P.S. postmark stamp on left of card
                sx0,sy0=-W_c/2+92,6
                cv.drawCircle(sx0,sy0,64,PR.P((25,30,38),0.12*al))
                cv.drawCircle(sx0,sy0,64,_st((185,28,28),0.95*al,4.0))
                cv.drawCircle(sx0,sy0,50,_st((185,28,28),0.8*al,2.0))
                CFX._cstr(cv,"U.S. POSTAL",sx0,sy0-18,s.f_pm,(185,28,28),al)
                CFX._cstr(cv,city_st,sx0,sy0+4,s.f_pm,(22,25,30),al)
                CFX._cstr(cv,pm_dt,sx0,sy0+24,CFX._font("Fredoka",700,14),(185,28,28),al)
                # Wavy postal cancellation killer bars extending across right side of envelope
                for ky in (-32,-16,0,16,32):
                    wv=skia.Path(); wv.moveTo(sx0+68,sy0+ky)
                    for stp in range(1,9):
                        wv.lineTo(sx0+68+stp*22,sy0+ky+(5 if stp%2==1 else -5))
                    cv.drawPath(wv,_st((30,34,42),0.88*al,3.0))
                CFX._lstr(cv,title,-W_c/2+20,-H_c/2+38,s.f_hdr,(22,25,32),al)
                # Red forensic tag pill at bottom of card
                pl=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(4,-H_c/2+165,198,38),19,19)
                cv.drawRRect(pl,PR.P((205,34,34),0.95*al))
                CFX._cstr(cv,sub_txt,103,-H_c/2+191,s.f_sub,(255,255,255),al)
            cv.restore()

class ForensicWebFX(gt.Actor):
    """Beat 4 (L05-L06): Overlapping OSINT Probability Sector Cones (Venn triangulation fans) + 760px Geographic Profiling HUD."""
    z=14; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,center,spokes,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","web"); s.c=center; s.sp=spokes; s.fo=fo
        s.f_q=CFX._font("Fredoka",700,64)
        s.f_hd=CFX._font("Fredoka",700,25)
        s.f_sb=CFX._font("Fredoka",600,20)
    def screen_px(s,view,t): return 350.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        cx,cy=_sc(view,s.c); u=FX._ee(gt.clamp((t-s.t0)/0.75))
        # 1. Translucent amber/crimson probability sector cones projecting from each hub toward the Northern Rockies
        for p in s.sp:
            px,py=_sc(view,p)
            dx,dy=cx-px,cy-py; L=math.hypot(dx,dy)+1e-6; an=math.atan2(dy,dx)
            cone=skia.Path(); cone.moveTo(px,py)
            cone.lineTo(px+math.cos(an-0.14)*L*u,py+math.sin(an-0.14)*L*u)
            cone.lineTo(px+math.cos(an+0.14)*L*u,py+math.sin(an+0.14)*L*u); cone.close()
            sh=skia.GradientShader.MakeLinear([(px,py),(cx,cy)],[skia.Color4f(1.0,0.65,0.15,0.04*al),skia.Color4f(0.95,0.22,0.18,0.26*al)])
            cv.drawPath(cone,PR.P(shader=sh,a=1.0))
            ex,ey=px+dx*u,py+dy*u
            d=_st((255,195,55),0.92*al,4.5); d.setPathEffect(skia.DashPathEffect.Make([16,10],(-t*52)%26))
            cv.drawLine(px,py,ex,ey,_st((0,0,0),0.45*al,9,4)); cv.drawLine(px,py,ex,ey,d)
            CFX.draw_pushpin(cv,px,py,al=al,scale=0.85)
        # 2. Glowing red/amber Venn intersection hotspot & pulsing '?' radar reticle over Montana
        sh_hot=skia.GradientShader.MakeRadial((cx,cy),145*u,[skia.Color4f(0.98,0.20,0.16,0.52*al),skia.Color4f(1.0,0.72,0.18,0.22*al),skia.Color4f(1.0,0.2,0.1,0.0)],[0.0,0.55,1.0])
        cv.drawCircle(cx,cy,145*u,PR.P(shader=sh_hot,a=1.0))
        for k in range(3):
            ph=((t-s.t0)*0.8+k/3.0)%1.0; r=48+135*ph
            cv.drawCircle(cx,cy,r,_st((255,90,60),0.6*al*(1-ph),4.5))
        cv.drawCircle(cx,cy,48*u,PR.P((18,24,36),0.95*al))
        cv.drawCircle(cx,cy,48*u,_st((255,214,60),0.98*al,4.5))
        if u>0.6:
            CFX._cstr(cv,"?",cx,cy+22,s.f_q,(255,214,60),al)
        # 3. 760px OSINT Geographic Profiling Dossier HUD at bottom of safe zone (y=1080)
        hy=1080.0; W_h,H_h=760*u,155*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(W/2-W_h/2,hy-H_h/2,W_h,H_h),14,14)
        cv.drawRRect(rc,PR.P((0,0,0),0.58*al,blur=12))
        cv.drawRRect(rc,PR.P((14,22,34),0.94*al)); cv.drawRRect(rc,_st((255,195,55),0.92*al,3.5))
        if u>0.65:
            CFX._cstr(cv,"FBI FORENSIC TRIANGULATION · AOI LOCK",W/2,hy-32,s.f_hd,(255,214,60),al)
            CFX._cstr(cv,"POSTMARK ROUTES  +  WOOD SPECIES  +  FLIGHT TIMETABLES",W/2,hy+8,s.f_sb,(225,235,248),al)
            CFX._cstr(cv,"SUSPECT STATUS: UNIDENTIFIED FOR 17 YEARS",W/2,hy+44,s.f_sb,(255,105,95),al)

class ManifestoMatchFX(gt.Actor):
    """Beat 5 (L07-L08): 850px Tactile Split Document Comparison — Washington Post newsprint vs Paperclipped Family Letter + Loupe."""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","match"); s.at=at; s.fo=fo
        s.f_mast=CFX._font("Fredoka",700,24)
        s.f_sub=CFX._font("Fredoka",600,16)
        s.f_ph=CFX._font("Fredoka",700,22)
        s.f_mt=CFX._font("Fredoka",700,28)
    def screen_px(s,view,t): return 420.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=W/2,830.0; u=FX._ee(gt.clamp((t-s.t0)/0.5))
        cards=[
            (-1, -2.5, "newsprint", "THE WASHINGTON POST", "SEPT 19, 1995 · 35,000-WORD ESSAY", "EXHIBIT A · MANIFESTO"),
            ( 1,  2.5, "manila",    "FAMILY ARCHIVE LETTER", "PRIVATE LETTERS · DAVID KACZYNSKI", "EXHIBIT B · BROTHER'S TIP"),
        ]
        for sgn,tilt,tex_k,mast,sub,ex_tag in cards:
            dx=sgn*215*u; W_c,H_c=395*u,360*u
            cv.save(); cv.translate(x+dx,y); cv.rotate(tilt)
            rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,H_c),12,12)
            cv.drawRRect(rc,PR.P((0,0,0),0.62*al,blur=14))
            cv.save(); cv.clipRRect(rc,doAntiAlias=True)
            cv.drawImageRect(CFX.paper_tex(tex_k),skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,H_c),skia.SamplingOptions(),PR.P((255,255,255),0.98*al))
            # Top dark masthead banner
            cv.drawRect(skia.Rect.MakeXYWH(-W_c/2,-H_c/2,W_c,54*u),PR.P((24,28,36),0.95*al))
            cv.restore()
            cv.drawRRect(rc,_st((75,68,58),0.95*al,3.2))
            if u>0.6:
                CFX._cstr(cv,mast,0,-H_c/2+35,s.f_mast,(255,255,255),al)
                CFX._cstr(cv,sub,0,-H_c/2+78,s.f_sub,(60,65,75),al)
                cv.drawLine(-W_c*0.42,-H_c/2+90,W_c*0.42,-H_c/2+90,_st((110,115,125),0.8*al,2.0))
                # Simulated 2-column newspaper / letter body lines above & below callout
                for r_y in (-55,-38,78,96,114):
                    cv.drawLine(-W_c*0.42,r_y,-12,r_y,_st((140,145,155),0.75*al,3.0))
                    cv.drawLine(12,r_y,W_c*0.42,r_y,_st((140,145,155),0.75*al,3.0))
                # Zoomed forensic callout box with sweeping bright yellow highlighter
                bx_w,bx_h=356*u,92*u
                b_rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-bx_w/2,-20*u,bx_w,bx_h),8,8)
                cv.drawRRect(b_rc,PR.P((255,253,245),0.98*al)); cv.drawRRect(b_rc,_st((35,40,50),0.95*al,2.8))
                hw=(bx_w-20)*FX._ee(gt.clamp((t-s.t0-0.18)/0.45))
                cv.drawRect(skia.Rect.MakeXYWH(-bx_w/2+10,-12*u,hw,76*u),PR.P((255,226,36),0.94*al))
                CFX._cstr(cv,'"eat your cake',0,18*u,s.f_ph,(15,18,24),al)
                CFX._cstr(cv,'and have it too"',0,48*u,s.f_ph,(15,18,24),al)
                # Exhibit label at bottom of page
                CFX._cstr(cv,ex_tag,0,H_c/2-18,s.f_sub,(185,32,32),al)
            cv.restore()
            CFX.draw_pushpin(cv,x+dx,y-H_c/2+10,al=al,scale=0.95)
        # Sagging red yarn string connecting the two highlighted phrases + green forensic stamp
        CFX.draw_catenary_string(cv,(x-195*u,y+22*u),(x+195*u,y+22*u),al=al,sag=26.0,col=(40,220,95),w=5.5)
        if u>0.65:
            pl=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x-280*u,y+210*u,560*u,62*u),31,31)
            cv.drawRRect(pl,PR.P((0,0,0),0.55*al,blur=10))
            cv.drawRRect(pl,PR.P((22,168,72),0.97*al)); cv.drawRRect(pl,_st((255,255,255),0.98*al,3.5))
            CFX._cstr(cv,"FORENSIC LINGUISTIC MATCH · 100%",x,y+250*u,s.f_mt,(255,255,255),al,shadow=True)

class CabinBlueprintFX(gt.Actor):
    """Beat 6 (L10): Tactical OSINT Reticle over real forest clearing + 780px Architectural 3D Wireframe Cabin Blueprint Card below."""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 240)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cabin"); s.at=at; s.fo=fo
        s.f_dim=CFX._font("Fredoka",700,26)
        s.f_hdr=CFX._font("Fredoka",700,25)
        s.f_sub=CFX._font("Fredoka",700,19)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.5)); Wc,Hc=136*u,102*u
        # 1. Tactical OSINT lock-on corner brackets + semi-transparent cabin clearing footprint
        R_b=122*u
        for sx in (-1,1):
            for sy in (-1,1):
                bx,by=x+sx*R_b,y+sy*R_b
                cv.drawLine(bx,by,bx-sx*32*u,by,_st((255,214,60),0.96*al,4.5))
                cv.drawLine(bx,by,bx,by-sy*32*u,_st((255,214,60),0.96*al,4.5))
        rc=skia.Rect.MakeXYWH(x-Wc/2,y-Hc/2,Wc,Hc)
        cv.drawRect(rc,PR.P((142,96,54),0.20*al))
        cv.drawRect(rc,_st((255,214,60),0.98*al,4.5))
        cv.drawLine(x-Wc/2,y,x+Wc/2,y,_st((255,245,210),0.75*al,3.0))
        cv.drawLine(x-Wc/2,y-Hc/2-22,x+Wc/2,y-Hc/2-22,_st((255,255,255),0.95*al,3.2))
        cv.drawLine(x+Wc/2+22,y-Hc/2,x+Wc/2+22,y+Hc/2,_st((255,255,255),0.95*al,3.2))
        if u>0.6:
            CFX._cstr(cv,"4.0 m",x,y-Hc/2-32,s.f_dim,(255,214,60),al,shadow=True)
            CFX._lstr(cv,"3.0 m",x+Wc/2+32,y+9,s.f_dim,(255,214,60),al,shadow=True)
        # 2. Offset 780px Architectural Blueprint & FBI Recon Dossier Card below clearing
        cx,cy=W/2,y+s.callout_offset[1]+35
        cv.drawLine(x,y+R_b,cx,cy-115*u,_st((255,214,60),0.85*al,3.8))
        W_c,H_c=780*u,225*u
        rc_b=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-W_c/2,cy-H_c/2,W_c,H_c),14,14)
        cv.drawRRect(rc_b,PR.P((0,0,0),0.62*al,blur=14))
        cv.save(); cv.clipRRect(rc_b,doAntiAlias=True)
        cv.drawImageRect(CFX.paper_tex("blueprint"),skia.Rect.MakeXYWH(cx-W_c/2,cy-H_c/2,W_c,H_c),skia.SamplingOptions(),PR.P((255,255,255),0.96*al))
        for gx in np.arange(cx-W_c/2,cx+W_c/2,32):
            cv.drawLine(float(gx),cy-H_c/2,float(gx),cy+H_c/2,_st((80,165,255),0.18*al,1.2))
        for gy in np.arange(cy-H_c/2,cy+H_c/2,32):
            cv.drawLine(cx-W_c/2,float(gy),cx+W_c/2,float(gy),_st((80,165,255),0.18*al,1.2))
        cv.restore()
        cv.drawRRect(rc_b,_st((90,210,255),0.95*al,3.5))
        if u>0.65:
            # 3D Isometric Pitched-Roof Cabin Wireframe on left of blueprint card
            ix,iy=cx-W_c/2+135,cy+22
            # Base rectangle in isometric projection
            pts_b=[(ix-75,iy+10),(ix-10,iy+42),(ix+75,iy+5),(ix+10,iy-27)]
            pts_w=[(px,py-52) for px,py in pts_b]
            roof_f=(ix-42,iy-72); roof_b=(ix+42,iy-108)
            for i in range(4):
                p0,p1=pts_b[i],pts_b[(i+1)%4]
                w0,w1=pts_w[i],pts_w[(i+1)%4]
                cv.drawLine(*p0,*p1,_st((110,225,255),0.95*al,3.0))
                cv.drawLine(*w0,*w1,_st((110,225,255),0.85*al,2.5))
                cv.drawLine(*p0,*w0,_st((110,225,255),0.9*al,2.8))
            # Pitched roof gables & ridge beam
            for p_w in (pts_w[0],pts_w[1]): cv.drawLine(*p_w,*roof_f,_st((255,214,60),0.98*al,3.2))
            for p_w in (pts_w[2],pts_w[3]): cv.drawLine(*p_w,*roof_b,_st((255,214,60),0.98*al,3.2))
            cv.drawLine(*roof_f,*roof_b,_st((255,255,255),0.98*al,3.5))
            # Specs & forensic red badges on right of blueprint card
            tx0=cx-W_c/2+265
            CFX._lstr(cv,"FBI EVIDENCE RECON · LINCOLN, MONTANA",tx0,cy-H_c/2+42,s.f_hdr,(255,214,60),al)
            CFX._lstr(cv,"STRUCTURE: 10 x 12 FT (3 x 4 M) PLYWOOD CABIN",tx0,cy-H_c/2+80,s.f_sub,(230,245,255),al)
            CFX._lstr(cv,"LOCATION: 46.9056°N, 112.6817°W · BLACKFOOT VALLEY",tx0,cy-H_c/2+112,s.f_sub,(165,215,250),al)
            for b_idx,(btxt,bcol) in enumerate((("NO ELECTRICITY",(215,38,38)),("NO RUNNING WATER",(215,38,38)),("17-YR HIDEUP",(230,135,25)))):
                bx_p=tx0+b_idx*168
                pl=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(bx_p,cy+30,158,40),20,20)
                cv.drawRRect(pl,PR.P(bcol,0.95*al)); cv.drawRRect(pl,_st((255,255,255),0.9*al,2.2))
                CFX._cstr(cv,btxt,bx_p+79,cy+57,CFX._font("Fredoka",700,15),(255,255,255),al)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(80,225,255)
NUM=("scr",0.5,0.265)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)

# Dark Noir Documentary Map Spotlight across investigative beats (fades out before loop end!)
A.append(CFX.CinemaSpotlightFX(a("L02",-0.1),a("L03",0.1),CHICAGO,mode="noir",dim=0.58,r_px=280,tag="sp_chi"))
A.append(CFX.CinemaSpotlightFX(a("L03",0.1),a("L04",0.0),[CHICAGO,SLC,SF_BAY],mode="noir",dim=0.52,r_px=260,tag="sp_us"))
A.append(CFX.CinemaSpotlightFX(a("L04",0.0),a("L05",0.0),[SLC,SF_BAY],mode="noir",dim=0.55,r_px=260,tag="sp_hubs"))
A.append(CFX.CinemaSpotlightFX(a("L05",0.0),a("L09",0.0),LINCOLN,mode="noir",dim=0.56,r_px=310,tag="sp_web"))
A.append(CFX.CinemaSpotlightFX(a("L09",0.0),TOT-1.3,LINCOLN,mode="noir",dim=0.58,r_px=260,tag="sp_linc"))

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
A.append(FX.HeroFocus(on("L02",5),b("L02",0.15),[CHI_RING],dim=0.0,ring=True,closed=True,col=ORG,tag="chi"))
A.append(GM.BigNum(on("L02",2),w("L02",9,-0.1),"May 1978",NUM,155,word=("L02",2),beat_end=w("L02",9)))
A.append(GM.CountryLabel(on("L02",12,-0.18),b("L02",0.15),"Chicago",(-87.6753,42.069),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",12),beat_end=b("L02"),
                         arrow=dict(to=CHICAGO,off=(0,-16),bend=-0.25,w=5,head=18)))
A.append(ChicagoDossierFX(on("L02",5),a("L03",0.25),CHICAGO,tag="case1"))

# --- L03 Over 17 years, 16 mail bombs struck targets from Illinois to California
A.append(GM.BigNum(on("L03",1),w("L03",6,-0.1),"17 YEARS",NUM,165,word=("L03",1),beat_end=w("L03",6)))
A.append(CaseBoard16FX(on("L03",3),a("L04",0.25),CASES_16,stagger=0.055,tag="cases16"))

# --- L04 Hub cities Salt Lake City and San Francisco Bay Area
A.append(PostmarkHubFX(on("L04",2),a("L05",0.35),[SLC,SF_BAY],tag="hubs"))
A.append(GM.CountryLabel(on("L04",7,0.04),b("L04",-0.25),"Salt Lake City",("scr",0.66,0.22),cap=0.025,tilt=-4.0,stagger=0.03,word=("L04",7),beat_end=b("L04"),
                         arrow=dict(to=SLC,off=(0,-28),bend=-0.25,w=5,head=18)))
A.append(GM.CountryLabel(on("L04",12,0.04),b("L04",-0.25),"SF Bay Area",("scr",0.30,0.34),cap=0.025,tilt=-4.0,stagger=0.03,word=("L04",12),beat_end=b("L04"),
                         arrow=dict(to=SF_BAY,off=(0,-28),bend=0.25,w=5,head=18)))

# --- L05 Investigators mapped every postmark, flight path, and timber clue; L06 forensic triangulation & unsolved '?'
A.append(ForensicWebFX(on("L05",1),a("L07",0.35),LINCOLN,[CHICAGO,SLC,SF_BAY,(-121.49,38.58),(-104.99,39.74)],tag="web"))

# --- L07 In 1995, a 35,000-word manifesto sent to national newspapers; L08 brother recognized rare phrases
A.append(GM.BigNum(on("L07",1),w("L07",6,-0.1),"1995",NUM,170,word=("L07",1),beat_end=w("L07",6)))
A.append(ManifestoMatchFX(on("L07",6),a("L09",0.35),(-98.0,42.0),tag="match"))

# --- L09 Leading agents >2,000 km west to Lincoln, Montana; L10 3x4m plywood cabin; L11 payoff dot in the woods
A.append(DistLine(on("L09",2),b("L09",0.1),CHICAGO,LINCOLN,side=-1,tag="d_linc"))
A.append(GM.CountryLabel(on("L09",11,0.04),b("L09",-0.15),"Lincoln, Montana",(-112.6817,46.924),cap=0.026,tilt=-4.0,stagger=0.03,word=("L09",11),beat_end=b("L09"),
                         arrow=dict(to=LINCOLN,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(FX.HeroFocus(on("L09",9),b("L10",0.15),[CABIN_RING],dim=0.0,ring=True,closed=True,col=YEL,tag="cabin_hero"))
A.append(CabinBlueprintFX(on("L10",3),w("L11",11,0.1),LINCOLN,tag="cabin_bp"))
A.append(GM.BigNum(on("L10",3),b("L10",-0.05),"3 x 4 m",NUM,170,word=("L10",3),beat_end=b("L10")))

A.append(FX.HeroFocus(w("L11",11,-0.06),w("L11",14,0.2),[CABIN_RING],dim=0.0,ring=True,closed=True,col=YEL,tag="payoff"))
A.append(FX.HeroFocus(w("L11",14,0.05),TOT-0.5,[CABIN_RING],dim=0.0,ring=False,closed=True,col=YEL,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / city / town names on their spoken word (rule K)"),
    ("BigNum","number","dates May 1978 / 1995, span 17 YEARS, and 3x4 m cabin size shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"ChicagoDossierFX","L03":"CaseBoard16FX","L04":"PostmarkHubFX&#hubs",
    "L05":"ForensicWebFX","L06":"ForensicWebFX","L07":"ManifestoMatchFX","L08":"ManifestoMatchFX",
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
    "L06":["Forensic teams triangulated","every postmark, yet","the suspect vanished."],
    "L07":["In 1995,","a 35,000-word essay","was sent to","national newspapers."],
    "L08":["A man recognized","its rare phrases","as his estranged","brother's writing,"],
    "L09":["leading agents","over 2,000 km west","to a forest near","Lincoln, Montana."],
    "L10":["There stood a","3-by-4-meter cabin","with no electricity","or running water."],
    "L11":["17 years of clues,","solved by one letter","and one dot","in the woods."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","nam6":"North America z5 has northern Canadian snow/ice outside our US frames"}
COVER_OK={
    "nam6":"continental US frames over world4",
    "chi11_hr":"non-Chicago frames",
    "chi15_hr":"non-Chicago close frames",
    "slc12_hr":"non-Salt Lake City frames",
    "sv11_hr":"non-Bay Area frames",
    "mt11_hr":"non-Montana frames",
    "linc15_hr":"non-Lincoln close frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("nam6",1850,2600,0.08),
    ("chi11_hr",145000,200000,0.08),
    ("mt11_hr",145000,200000,0.08),
    ("sv11_hr",145000,200000,0.08),
    ("slc12_hr",160000,220000,0.08),
    ("chi15_hr",550000,750000,0.08),
    ("linc15_hr",550000,750000,0.08)
]
BLURS=[(1.0,a("L02",0.6),3),(w("L11",14,0.05),TOT-0.15,3)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("unabomber-mystery",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=23,beat_snap=False),
    extra_sfx=[(1.0,"whooshL",-4),(a("L03"),"whoosh",-6),(a("L04"),"whoosh",-5),(a("L06"),"whoosh",-6),(a("L09"),"whooshL",-4),(w("L11",11),"ding",-4),(w("L11",14,0.05),"whooshL",-5)],
    flashes=[],transitions=[],vign=0.26,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["18-YEAR MYSTERY","ONE TINY CABIN"],hero="CabinBlueprintFX + HeroFocus on the remote forest cabin in Lincoln, Montana",t=None,view=(-112.6817,46.9056,4.5),label="Lincoln, Montana",
           why="title: How One Tiny Cabin Solved an 18-Year FBI Mystery")
if __name__=="__main__": run(ep)
