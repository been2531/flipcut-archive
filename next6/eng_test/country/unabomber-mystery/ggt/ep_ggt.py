"""unabomber-mystery — GGT Clean 85%-Open-Map, Steady Hold & Living Choreography Build v12 (2026-10-27 KST), ~62.5 s, Track 3: Mystery Cases + Map.
100% faithful to `@GeoGlobeTales` visual cleanliness, steady camera holds, wide multi-state/hub framing, & continuous living motion:
1. Steady Hold & Wide Framing Discipline:
   - Destination holds stay rock-steady (`< 10%` gentle breathing drift, NEVER zooming 2x-3x while explaining!).
   - Multi-state / multi-hub beats (`L03` 8 states, `L04` Utah+California hubs, `L05-L06` 3-spoke FBI triangulation) stay wide enough that 100% of target states and spoke cities remain clearly inside the 9:16 frame across the entire beat!
2. Staged Word-Synced Choreography & Continuous Living Motion (`t590u`):
   - Every beat stages its visual reveals across spoken words AND keeps icons, paths, vehicles, reticles, and radar rings actively moving throughout the whole explanation!"""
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
for n in ("FadeCut","WipeCut","HeroFocus","NeonTerr","GlowRoute","DistLine","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","PoliceCarConvoyFX","ParcelIncidentFX","Nationwide16WebFX","MailHubEnvelopesFX","FBITriangulationFX","ManifestoPairFX","MontanaRaidFX"):
    K.ROLL_SHAPES.add(n)

TRACK="mystery"
COUNTRY="USA"
LENGTH_WHY="62s @GeoGlobeTales unhurried narrative pacing: camera holds each destination steadily until explanation finishes before gliding on"
OPENING_STYLE=dict(
    flag="US flag wipes from north-west (Montana Rockies) to south-east (Great Lakes / Chicago) with an amber forensic scan line",
    focus="amber forensic radar ring on Lincoln, Montana cabin in the northern Rockies",
    camera="opens high over the northern Rockies (-110W 45.5N, 2,600 km frame) and sweeps east-southeast toward Chicago"
)
TLK=dict(gaps={"L01":0.45,"L02":1.15,"L03":0.75,"L04":0.65,"L05":0.40,"L06":0.75,"L07":0.40,"L08":0.65,"L09":0.55,"L10":0.55},default_gap=0.38,head=0.0,tail=1.95)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & 16 historical incidents
CHICAGO=(-87.6753,42.0565)         # #1-#2 Northwestern University, Evanston, IL (May 1978)
SLC=(-111.8910,40.7608)            # Salt Lake City, UT postmark hub
SF_BAY=(-122.2730,37.8715)         # Berkeley / Oakland / SF Bay Area postmark hub
DENVER=(-104.9903,39.7392)         # Denver FBI Regional Forensics Lab
LINCOLN=(-112.6817,46.9056)        # Remote cabin site south of Lincoln, Montana

CASES_16=[
    (-87.68,42.06),  # #1 Evanston, IL (1978)
    (-89.20,40.50),  # #2 Illinois (1979)
    (-84.50,38.80),  # #3 Midwest flight corridor (1979)
    (-90.50,43.20),  # #4 Upper Midwest (1980)
    (-111.89,40.76), # #5 Salt Lake City, UT (1981)
    (-86.78,36.16),  # #6 Nashville, TN (1982)
    (-122.26,37.87), # #7 UC Berkeley, CA (1982)
    (-116.80,45.20), # #8 Pacific Northwest (1985)
    (-118.20,35.20), # #9 California (1985)
    (-83.74,42.28),  # #10 Ann Arbor, MI (1985)
    (-115.50,38.58), # #11 Western corridor (1985)
    (-109.50,37.80), # #12 Utah (1987)
    (-117.80,41.20), # #13 Western US (1993)
    (-72.92,41.31),  # #14 Yale Univ., CT (1993)
    (-74.17,40.80),  # #15 New Jersey (1994)
    (-121.49,38.58), # #16 Sacramento, CA (1995)
]

CHI_RING=[(-87.6805,42.0605),(-87.6705,42.0605),(-87.6705,42.0525),(-87.6805,42.0525),(-87.6805,42.0605)]
CABIN_RING=[(-112.6835,46.9068),(-112.6798,46.9068),(-112.6798,46.9044),(-112.6835,46.9044),(-112.6835,46.9068)]

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))

USA_RINGS=[r for r in M.BYISO["USA"]["rings"] if len(r)>400 and np.asarray(r)[:,0].min()>-130]
def km(k,lat=42.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Inter-Region Glides!)
U0=V(-110.0,45.5,2600)
SEGS=[
    (0.0,1.25,V(-98.0,43.5,2100),"move"),                          # L01 sweep ESE from Rockies toward Great Lakes
    (1.25,a("L02",0.20),V(-87.6753,42.0565,12.5),"move"),          # Dive into Chicago / Northwestern campus, landing at a("L02",0.20)!
    (a("L02",0.20),b("L02",0.05),V(-87.6753,42.0565,11.6),"drift"), # L02 STEADY hold on Chicago (10.2 -> 9.4 km, ratio=1.09)!
    (b("L02",0.05),a("L03",0.68),V(-96.2,40.5,5750),"move"),       # Smooth pull-out to 5,850 km so all 8 states fit inside [95..985]!
    (a("L03",0.68),b("L03",0.10),V(-96.2,40.7,5500),"drift"),      # L03 STEADY wide hold (5,850 -> 5,550 km, ratio=1.05)!
    (b("L03",0.10),a("L04",0.55),V(-117.0,39.2,1880),"move"),      # Smooth glide to Western US mail hubs (CA & UT)!
    (a("L04",0.55),b("L04",0.10),V(-117.0,39.4,1760),"drift"),     # L04 STEADY hold on Utah + California (1,880 -> 1,760 km, ratio=1.07)!
    (b("L04",0.10),a("L05",0.45),V(-113.5,42.6,2280),"move"),      # Smooth glide to wide Mountain/Western triangulation frame!
    (a("L05",0.45),a("L06",0.0),V(-113.4,42.8,2160),"drift"),      # L05 STEADY hold while 3 FBI spoke hubs map clues (2,280 -> 2,160 km)!
    (a("L06",0.0),b("L06",0.10),V(-113.3,43.0,2040),"drift"),      # L06 STEADY hold while 3 radar spheres triangulate Montana (2,160 -> 2,040 km)!
    (b("L06",0.10),a("L07",0.55),V(-98.5,41.5,3550),"move"),       # Smooth widen across national US network for 1995 Manifesto!
    (a("L07",0.55),a("L08",0.0),V(-99.5,41.8,3400),"drift"),       # L07 STEADY hold while Washington Post Manifesto appears (3,550 -> 3,400 km)!
    (a("L08",0.0),b("L08",0.10),V(-100.5,42.2,3250),"drift"),      # L08 STEADY hold while Brother David letter & phrase match animate (3,400 -> 3,250 km)!
    (b("L08",0.10),w("L09",9,0.0),V(-112.6817,46.9056,6.4),"move"),# L09 smooth 2,000 km glide west to Lincoln, Montana forest!
    (w("L09",9,0.0),b("L09",0.10),V(-112.6817,46.9056,5.9),"drift"),# L09 STEADY hold on Lincoln forest (6.4 -> 5.9 km)!
    (b("L09",0.10),b("L10",0.10),V(-112.6817,46.9056,5.3),"drift"), # L10 STEADY hold on 3x4m cabin clearing (5.9 -> 5.3 km)!
    (b("L10",0.10),w("L11",11,-0.15),V(-112.6817,46.9056,5.8),"drift"),
    (w("L11",11,-0.15),w("L11",13,-0.05),V(-112.6817,46.9056,6.0),"drift"), # settled payoff on 'dot in the woods'
    (w("L11",13,-0.05),TOT,U0,"move"),                              # loop back to U0
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 Actors with Continuous Living Motion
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
    def __init__(s,t0,t1,p,q,fo=0.25,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.font=skia.Font(K._tf("Fredoka",700),50); s.txt=f"{s.km:,} km"
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=FX._ee(gt.clamp(dt/1.55)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q)
        pa=skia.Path(); pa.moveTo(float(x0),float(y0)); pa.lineTo(float(x1),float(y1))
        CS.draw_progressive_path(cv,pa,u,col=(255,214,60),core_w=5.5,glow_w=18.0,al=al,show_head=(u<0.98))
        # Travelling forensic pulse along the line
        ph=(dt*0.65)%1.0
        if ph<=u:
            px,py=x0+(x1-x0)*ph,y0+(y1-y0)*ph
            cv.drawCircle(px,py,16,PR.P((255,214,60),0.75*al,blur=6))
            cv.drawCircle(px,py,8,PR.P((255,255,255),al))
        if u>0.45:
            k=gt.clamp((u-0.45)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; oy=52*s.side
            GS._cstr(cv,s.txt,mx,my+oy+16,s.font,(255,255,255),al*k,outline_w=10.0)

class ParcelIncidentFX(gt.Actor):
    """Beat 1 (L02 Chicago): Staged reveal & continuous living motion!
    - Stage 1 (`dt=0.0s`): Progressive leader line + real **FBI Bomb Evidence Photo** springs in with continuous ticking crimson warning pulse rings.
    - Stage 2 (`dt=0.65s`): Official **FBI Seal** stamps in with rotating forensic crosshair ring and continuous gentle floating motion."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","case1"); s.at=at; s.fo=fo
        s.im_ev=CS.archival_sticker("fbi_bomb_evidence.jpg", 240, 180, circle=False, rim_px=8)
        s.im_fbi=CS.logo_card_sticker("fbi_seal.png", w=135, h=135, pad=6, rim_px=5, circle=True)
        s.f_sub=GS._font("Fredoka",700,28)
    def screen_px(s,view,t): return 310.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        x,y=W/2,by+s.callout_offset[1]
        # Continuous ticking red warning pulse at campus origin
        for i in range(2):
            ph=(dt*1.1+i*0.5)%1.0
            cv.drawCircle(bx,by,24+125*ph,_st((255,48,42),0.80*al*(1-ph),4.5))
        u_ln=GS._ee(clamp(dt/0.45))
        pa=skia.Path(); pa.moveTo(float(bx),float(by+20)); pa.lineTo(float(x),float(y-90))
        CS.draw_progressive_path(cv,pa,u_ln,col=(255,214,40),core_w=4.5,glow_w=14.0,al=al,show_head=(u_ln<0.95))
        # Travelling signal dot along leader line
        ph_l=(dt*1.4)%1.0
        cv.drawCircle(bx+(x-bx)*ph_l,(by+20)+(y-90-by-20)*ph_l,9,PR.P((255,255,255),0.9*al))
        # Stage 1: Bomb parcel evidence photo with continuous living float & tilt
        u1=GS._spring(dt)
        bob1=math.sin(dt*3.1)*7.0; tilt1=-3.0+math.sin(dt*2.4)*2.2
        SA.draw_img(cv,s.im_ev,x-75*u1,y+bob1,scale=u1*(1.0+0.025*math.sin(dt*3.8)),rot_deg=tilt1,al=al)
        # Stage 2: Official FBI Seal stamps in at dt=0.65s with rotating radar ring
        u2=GS._spring(dt-0.65)
        if u2>0.02:
            bob2=math.cos(dt*2.9)*6.0; fx_s,fy_s=x+125*u2,y+10*u2+bob2
            CS.draw_sniper_reticle(cv,fx_s,fy_s,r=82*u2,al=0.75*al,col=(255,214,40),rot_deg=dt*48.0)
            SA.draw_img(cv,s.im_fbi,fx_s,fy_s,scale=0.96*u2*(1.0+0.03*math.cos(dt*3.4)),rot_deg=math.sin(dt*2.0)*2.5,al=al)
        GS._cstr(cv,"Northwestern Univ. · 1st Bomb",x,y+124*u1+bob1*0.4,s.f_sub,(255,214,40),al*u1,outline_w=9.0)

class Nationwide16WebFX(gt.Actor):
    """Beat 2 (L03): Wide unclipped 8-state campaign (`w = 5,850 -> 5,550 km`)!
    - Trajectory snakes progressively across all 7 regional hubs over `3.2s` (matching `'Over 17 years, 16 mail bombs struck targets from Illinois to California'`)!
    - Travelling bomb-parcel energy pulses race continuously along the web, and red sniper reticles rotate (`dt * 55 deg/s`)!"""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,pts,suspect_ll,stagger=0.055,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cases16"); s.pts=pts; s.s_ll=suspect_ll; s.stg=stagger; s.fo=fo
        s.im_susp=CS.archival_sticker("unabomber_sketch.jpg", 165, 185, circle=False, rim_px=4)
        s.f_ct=GS._font("Fredoka",700,30)
        s.chain=[
            (-87.68, 42.06), # 1. Chicago, IL
            (-86.78, 36.16), # 2. Nashville, TN
            (-83.74, 42.28), # 3. Ann Arbor, MI
            (-72.92, 41.31), # 4. Yale / New Haven, CT & NJ
            (-111.89,40.76), # 5. Salt Lake City, UT
            (-122.26,37.87), # 6. UC Berkeley / SF, CA
            (-117.42,47.65), # 7. Washington State
        ]
        s.wide_pts=list(s.chain)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        pts_c=[_sc(view,p) for p in s.chain]
        pa=skia.Path(); pa.moveTo(*pts_c[0])
        for q in pts_c[1:]: pa.lineTo(*q)
        u_path=GS._ee(clamp((dt-0.08)/3.10))
        CS.draw_progressive_path(cv,pa,u_path,col=(255,214,45),core_w=5.5,glow_w=18.0,al=al,show_head=True)

        for idx,p in enumerate(s.chain):
            u_r=GS._spring(dt-0.08-idx*0.42)
            if u_r<=0.02: continue
            x,y=_sc(view,p)
            CS.draw_sniper_reticle(cv,x,y,r=28.0*u_r*(1.0+0.08*math.sin(dt*5.0+idx)),al=al,col=(255,42,42),rot_deg=dt*55.0+idx*25.0)

        key_labels=[
            (0, (-87.68, 42.06), "Chicago",     -48),
            (3, (-72.92, 41.31), "Yale Univ.",  -48),
            (4, (-111.89,40.76), "Salt Lake",    56),
            (5, (-122.26,37.87), "UC Berkeley",  56),
        ]
        for req_i,ll,t_m,dy_l in key_labels:
            u_l=GS._spring(dt-0.12-req_i*0.42)
            if u_l>0.02:
                px,py=_sc(view,ll)
                GS._cstr(cv,t_m,clamp(px,155,W-155),py+dy_l,s.f_ct,(255,255,255),al*u_l,outline_w=9.0)

        CS.draw_stacked_glass_pills(cv, 64.0, 420.0, [
            ("16 BOMBS",  (215, 36, 42)),
            ("8 STATES",  (235, 125, 28)),
            ("17 YEARS",  (28, 52, 92)),
        ], dt-0.25, al=al)

        sx,sy=_sc(view,s.s_ll)
        us=GS._spring(dt-0.55)
        if us>0.02:
            bob=math.sin(dt*3.0)*6.5; tilt=-4.5+math.cos(dt*2.3)*2.5
            def _pol_in(c):
                c.drawColor(PR.C((34,42,56),al))
                SA.draw_img(c,s.im_susp,0,0,scale=0.95,al=al)
            CS.draw_tactile_polaroid(cv,sx+35,sy-95+bob,165*us,160*us,_pol_in,caption_txt="1987 FBI SKETCH",tilt=tilt,al=al)

class MailHubEnvelopesFX(gt.Actor):
    """Beat 3 (L04 Western Mail Hubs): Staged word-synced reveal + continuous living motion!
    - Stage 1 (`dt=0.0s`, on `'Salt Lake City'`): Salt Lake City leader line draws & `SALT LAKE, UT` envelope flies out with rotating postmark ring.
    - Stage 2 (`dt=1.45s`, on `'San Francisco Bay Area'`): SF Bay leader line draws & `OAKLAND, CA` envelope flies out with travelling parcel pulses."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    callout_offset=(0, 195)
    def __init__(s,t0,t1,hubs,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","hubs"); s.hubs=hubs; s.fo=fo
        s.im_slc=SA.postmark_envelope_svg("SALT LAKE, UT","U.S. MAIL · 84101")
        s.im_oak=SA.postmark_envelope_svg("OAKLAND, CA","U.S. MAIL · 94612")
        s.wide_pts=list(hubs)
    def screen_px(s,view,t): return 300.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        specs=[
            (s.hubs[0], -95, 205, s.im_slc, 0.0,  -4.0),
            (s.hubs[1], 115, 205, s.im_oak, 1.35,  4.5),
        ]
        for idx,(p,ox,oy,im_env,d_st,base_rot) in enumerate(specs):
            loc_dt=dt-d_st
            if loc_dt<=0: continue
            u_i=GS._spring(loc_dt)
            bx,by=_sc(view,p)
            x,y=clamp(bx+ox,230,W-230),by+oy
            # Expanding postmark radar ring at city hub
            ph=(loc_dt*1.2)%1.0
            cv.drawCircle(bx,by,18+95*ph,_st((255,214,40),0.75*al*(1-ph),4.0))
            u_ln=clamp(loc_dt/0.55)
            pa=skia.Path(); pa.moveTo(float(bx),float(by+16)); pa.lineTo(float(x),float(y-68*u_i))
            CS.draw_progressive_path(cv,pa,u_ln,col=(255,214,40),core_w=4.5,glow_w=14.0,al=al,show_head=(u_ln<0.95))
            # Travelling mail signal pulse
            ph_m=(loc_dt*1.5)%1.0
            cv.drawCircle(bx+(x-bx)*ph_m,(by+16)+(y-68*u_i-by-16)*ph_m,8,PR.P((255,255,255),0.9*al))
            cv.drawCircle(bx,by,12*u_i,PR.P((255,214,40),al))
            cv.drawCircle(bx,by,12*u_i,_st((255,255,255),al,3.5))
            # Envelope flies out along path and bobs continuously
            slide_u=GS._ee(clamp(loc_dt/0.50))
            ex=bx+(x-bx)*slide_u
            ey=by+(y-by)*slide_u+math.sin(loc_dt*3.2+idx)*7.5
            rot=base_rot+math.cos(loc_dt*2.6+idx)*2.8
            SA.draw_img(cv,im_env,ex,ey,scale=0.98*u_i*(1.0+0.025*math.sin(loc_dt*3.6)),rot_deg=rot,al=al)

class FBITriangulationFX(gt.Actor):
    """Beat 4 (L05-L06): Two-stage forensic triangulation across the wide Western/Mountain US (`w = 2,280 -> 2,040 km`)!
    - Stage 1 (`L05`: `'Investigators mapped every postmark, flight path, and timber clue'`):
      The 3 FBI spoke hubs (`Salt Lake FBI`, `SF Bay Forensics`, `Denver FBI Lab`) pop sequentially (`stagger=0.65s`) and fire progressive scan rays + continuous travelling forensic pulses toward Montana!
    - Stage 2 (`L06`: `'For years, forensic teams triangulated every postmark, yet the suspect vanished'`):
      The 3 intersecting radar spheres expand & pulse, the crimson `Montana Search Zone` ring tightens, and the **1987 FBI Sketch + FBI Seal** pops in and pulses with a vanishing `?` shockwave on `'vanished'`!"""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_l06,center,spokes,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","web"); s.c=center; s.sp=spokes; s.t_l06=t_l06; s.fo=fo
        s.im_sk=CS.archival_sticker("unabomber_sketch.jpg", 160, 190, circle=False, rim_px=7)
        s.im_fbi=CS.logo_card_sticker("fbi_seal.png", w=125, h=125, pad=6, rim_px=5, circle=True)
        s.f_lb=GS._font("Fredoka",700,28)
        s.f_hd=GS._font("Fredoka",700,34)
        s.f_q=GS._font("Fredoka",700,64)
        s.wide_pts=[spokes[1],spokes[2],spokes[4],center]
    def screen_px(s,view,t): return 340.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        cx,cy=_sc(view,s.c)
        sph_specs=[
            (s.sp[1], (45, 210, 255), "Salt Lake FBI",    52, 0.0),
            (s.sp[2], (75, 235, 130), "SF Bay Forensics", 52, 0.65),
            (s.sp[4], (255, 85, 175), "Denver FBI Lab",   52, 1.30),
        ]
        # Stage 1 (L05): Progressive spoke rays + travelling forensic scan pulses from all 3 visible cities
        for idx,(p_hub,col_s,t_m,dy_h,d_st) in enumerate(sph_specs):
            loc_dt=dt-d_st
            if loc_dt<=0: continue
            u_h=GS._ee(clamp(loc_dt/0.95))
            px,py=_sc(view,p_hub)
            pa=skia.Path(); pa.moveTo(float(px),float(py)); pa.lineTo(float(cx),float(cy))
            CS.draw_progressive_path(cv,pa,u_h,col=col_s,core_w=5.0,glow_w=16.0,al=al,show_head=(u_h<0.96))
            # Continuous travelling forensic data packet along ray
            ph_p=(loc_dt*0.85)%1.0
            if ph_p<=u_h:
                qx,qy=px+(cx-px)*ph_p,py+(cy-py)*ph_p
                cv.drawCircle(qx,qy,14,PR.P(col_s,0.80*al,blur=5))
                cv.drawCircle(qx,qy,7,PR.P((255,255,255),al))
            cv.drawCircle(px,py,12*GS._spring(loc_dt),PR.P(col_s,al))
            cv.drawCircle(px,py,12*GS._spring(loc_dt),_st((255,255,255),al,3.5))
            if 75<px<W-75 and 180<py<1340:
                GS._cstr(cv,t_m,clamp(px,155,W-155),py+dy_h,s.f_lb,col_s,al*GS._spring(loc_dt),outline_w=8.0)

        # Stage 2 (L06): Intersecting Triangulation Radar Spheres + Shrinking Montana Search Ring + Sketch & Vanish Pulse!
        dt6=t-s.t_l06
        if dt6>-0.4:
            u6=GS._ee(clamp((dt6+0.4)/1.35))
            for idx,(p_hub,col_s,_,_,_) in enumerate(sph_specs):
                px,py=_sc(view,p_hub)
                R_sph=math.hypot(cx-px,cy-py)*u6*(1.0+0.025*math.sin(dt*3.2+idx))
                if R_sph>20:
                    cv.drawCircle(px,py,R_sph,PR.P(col_s,0.10*al))
                    cv.drawCircle(px,py,R_sph,_st(col_s,0.72*al,4.0))
            prog=GS._ee(clamp((dt6+0.2)/4.2))
            R_per=290.0*(1.0-0.46*prog)+8.0*math.sin(dt*4.0)
            cv.drawCircle(cx,cy,R_per,_st((255,255,255),0.45*al,20,8))
            cv.drawCircle(cx,cy,R_per,_st((255,255,255),0.96*al,7.0))
            d_per=_st((255,55,45),0.95*al,5.5); d_per.setPathEffect(skia.DashPathEffect.Make([20,12],(-t*75)%32))
            cv.drawCircle(cx,cy,R_per,d_per)
            us=GS._spring(dt6-0.15)
            if us>0.02:
                bob=math.sin(dt*3.1)*6.5
                # Ghost/vanish pulse when narrator says 'yet the suspect vanished' (dt6 >= 3.2s)
                van_pulse=1.0-0.30*math.sin(max(0.0,dt6-3.2)*6.0)*clamp((dt6-3.2)/0.5)
                SA.draw_img(cv,s.im_sk,cx-55*us,cy+5+bob,scale=0.94*us,rot_deg=-3.0+math.sin(dt*2.4)*2.0,al=al*van_pulse)
                SA.draw_img(cv,s.im_fbi,cx+85*us,cy+15-bob*0.7,scale=0.92*us,rot_deg=math.cos(dt*2.2)*2.0,al=al)
                GS._cstr(cv,"Montana Search Zone",cx,cy-155*us,s.f_hd,(255,214,40),al*us,outline_w=10.0)
                if dt6>3.2:
                    uq=GS._spring(dt6-3.2)
                    GS._cstr(cv,"?",cx-55,cy-15+bob,s.f_q,(255,65,55),al*uq,outline_w=10.0)

class ManifestoPairFX(gt.Actor):
    """Beat 5 (L07-L08): Two-stage word-synced document comparison with continuous living animation!
    - Stage 1 (`L07`: `'In 1995, a 35,000-word manifesto was sent to national newspapers'`):
      Left card (**The Washington Post** official masthead) springs in at `on('L07',3)` as lines of newsprint actively type across the page!
    - Stage 2 (`L08`: `'A social worker recognized its rare phrases as his estranged brother's writing'`):
      Right card (**Brother David's Letter**) springs in at `on('L08',1)`, red string connects the pushpins, yellow highlighter progressively sweeps across `'eat your cake and have it too'` (`on('L08',5)`), and `'100% PHRASE MATCH'` slams down on `'brother's writing'` (`on('L08',9)`)!"""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l08,t_phr,t_stamp,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","match"); s.at=at; s.fo=fo
        s.t_l08=t_l08; s.t_phr=t_phr; s.t_stamp=t_stamp
        s.f_hd=GS._font("Fredoka",700,22)
        s.f_ph=GS._font("Fredoka",700,36)
        s.tex_np=CFX.paper_tex("newsprint",512,320)
        s.tex_mn=CFX.paper_tex("manila",512,320)
        s.im_wp=CS.logo_card_sticker("washington_post_logo.png", w=310, h=54, pad=6, rim_px=3)
    def screen_px(s,view,t): return 440.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        cx,cy=W/2,865.0
        u_left=GS._spring(dt)
        u_right=GS._spring(t-s.t_l08)
        u_hl=GS._ee(clamp((t-s.t_phr)/1.10))
        cards=[
            (-1, -3.5, "THE WASHINGTON POST",    (32,38,48),  s.tex_np, u_left,  dt),
            ( 1,  3.5, "BROTHER DAVID'S LETTER", (24,68,135), s.tex_mn, u_right, t-s.t_l08),
        ]
        if u_right>0.05:
            cv.drawLine(cx,cy-205*u_right,cx,cy+175*u_right,_st((255,214,60),0.55*al,12,6))
            cv.drawLine(cx,cy-205*u_right,cx,cy+175*u_right,_st((255,255,255),0.92*al,3.5))
        for sgn,base_tilt,title,hdr_col,tex,u_c,loc_dt in cards:
            if u_c<=0.02: continue
            bob=math.sin(dt*2.8+sgn)*6.0
            tilt=base_tilt+math.cos(dt*2.2+sgn)*1.8
            px=cx+sgn*220*u_c if u_right>0.02 else cx-60*(1-u_right)
            W_p,H_p=385*u_c,290*u_c
            cv.save(); cv.translate(px,cy-25*u_c+bob); cv.rotate(tilt)
            rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-W_p/2,-H_p/2,W_p,H_p),12,12)
            cv.save(); cv.translate(5,10); cv.drawRRect(rc,PR.P((0,0,0),0.58*al,blur=14)); cv.restore()
            cv.drawRRect(rc,_st((255,255,255),al,10.0))
            cv.save(); cv.clipRRect(rc,doAntiAlias=True)
            p_im=skia.Paint(AntiAlias=True); p_im.setAlphaf(float(al))
            cv.drawImageRect(tex,skia.Rect.MakeXYWH(-W_p/2,-H_p/2,W_p,H_p),skia.SamplingOptions(),p_im)
            hb=skia.Rect.MakeXYWH(-W_p/2,-H_p/2,W_p,56*u_c)
            cv.drawRect(hb,PR.P(hdr_col,al))
            if u_c>0.5:
                if sgn<0:
                    SA.draw_img(cv,s.im_wp,0,-H_p/2+28*u_c,scale=0.92*u_c,al=al)
                else:
                    GS._cstr(cv,title,0,-H_p/2+37*u_c,s.f_hd,(255,255,255),al,shadow=False,outline_w=0)
                for r_idx,ry in enumerate((-50,-26,62,86)):
                    u_ty=clamp((loc_dt-0.15-r_idx*0.22)/0.45)
                    if u_ty>0.02:
                        cv.drawLine(-W_p*0.40,ry*u_c,-W_p*0.40+W_p*0.80*u_ty,ry*u_c,_st((135,140,152),0.85*al,5.0))
                if u_hl>0.02:
                    cv.drawRect(skia.Rect.MakeXYWH(-W_p*0.42,-8*u_c,W_p*0.84*u_hl,48*u_c),PR.P((255,224,36),0.96*al))
                    cv.drawLine(-W_p*0.36,16*u_c,-W_p*0.36+W_p*0.72*u_hl,16*u_c,_st((24,28,36),0.95*al,6.0))
            cv.restore()
            CFX.draw_pushpin(cv,0,-H_p/2+10,al=al,col=(230,38,38),scale=1.02*u_c)
            cv.restore()
        if u_right>0.25:
            CFX.draw_catenary_string(cv,(cx-220*u_left,cy-160),(cx+220*u_right,cy-160),al=al*clamp((t-s.t_l08)/0.45),sag=34.0+4.0*math.sin(dt*3.5),col=(235,38,38),w=4.5)
        if u_hl>0.05:
            bw,bh=780*u_hl,80; by=cy+132+math.sin(dt*3.0)*4.0
            b_rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-390,by-bh/2,bw,bh),18,18)
            cv.drawRRect(b_rc,PR.P((0,0,0),0.58*al,blur=12))
            cv.drawRRect(b_rc,PR.P((255,224,36),0.98*al))
            cv.drawRRect(b_rc,_st((255,255,255),al,5.5))
            if u_hl>0.35:
                GS._cstr(cv,'"eat your cake and have it too"',cx,by+13,s.f_ph,(16,18,24),al,shadow=False,outline_w=0)
        u_st=GS._spring(t-s.t_stamp)
        if u_st>0.02:
            CFX.draw_stamp(cv,cx,cy-228,"100% PHRASE MATCH",col=(55,245,130),al=al*u_st,tilt=-3.0+math.sin(dt*3.2)*1.5,w=340*u_st,h=56*u_st,sz=28)

class MontanaRaidFX(gt.Actor):
    """Beat 6 (L10-L11 Lincoln, Montana): Staged word-synced reveal + continuous living motion!
    - Stage 1 (`on('L10',3)`: `'3-by-4-meter cabin'`): Real **FBI Cabin Photo** springs in on the left.
    - Stage 2 (`on('L10',8)`: `'with no electricity or running water'`): 3 prohibition discs (`No Power ⚡`, `No Water 💧`, `No Phone ☎️`) pop in sequentially (`stagger=0.55s`)!
    - Stage 3 (`on('L11',4)`: `'solved by one letter and one dot in the woods'`): Real **1996 FBI Ted Kaczynski Mugshot** + **`ARRESTED`** stamp slam down on the right!"""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 225)
    def __init__(s,t0,t1,t_no,t_arr,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cabin"); s.at=at; s.fo=fo
        s.t_no=t_no; s.t_arr=t_arr
        s.im_cab=CS.archival_sticker("kaczynski_cabin.jpg", 235, 180, circle=False, rim_px=7)
        s.im_mug=CS.archival_sticker("kaczynski_mugshot.jpg", 175, 205, circle=False, rim_px=7)
    def screen_px(s,view,t): return 360.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        x,y=_sc(view,s.at); u=GS._spring(dt); Wc,Hc=136*u,102*u
        # Sequential prohibition discs synced to 'with no electricity or running water'
        if t>=s.t_no:
            CS.draw_prohibition_row(cv, W/2, y - Hc/2 - 115 + math.sin(dt*2.8)*4.5, (t - s.t_no)*0.45, al=al)
        cx,cy=W/2,y+s.callout_offset[1]
        u_ln=GS._ee(clamp(dt/0.35))
        pa=skia.Path(); pa.moveTo(float(x),float(y+Hc/2+8)); pa.lineTo(float(cx),float(cy-82*u))
        CS.draw_progressive_path(cv,pa,u_ln,col=(255,214,40),core_w=4.5,glow_w=14.0,al=al,show_head=(u_ln<0.95))
        bob1=math.sin(dt*3.0)*6.5
        SA.draw_img(cv,s.im_cab,cx-155*u,cy+bob1,scale=1.02*u*(1.0+0.025*math.sin(dt*3.5)),rot_deg=-3.0+math.cos(dt*2.3)*2.0,al=al)
        # Mugshot + ARRESTED stamp slam in on L11!
        u_arr=GS._spring(t-s.t_arr)
        if u_arr>0.02:
            bob2=math.cos(dt*2.8)*6.0
            SA.draw_img(cv,s.im_mug,cx+155*u_arr,cy+bob2,scale=1.02*u_arr*(1.0+0.025*math.cos(dt*3.5)),rot_deg=3.0+math.sin(dt*2.1)*2.0,al=al)
            u_st=GS._spring(t-s.t_arr-0.35)
            if u_st>0.02:
                CFX.draw_stamp(cv,cx+155*u_arr,cy+72*u_arr+bob2,"ARRESTED",col=(235,38,38),al=al*u_st,tilt=-6.0+math.sin(dt*3.4)*2.0,w=175*u_st,h=44*u_st,sz=22)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(80,225,255)
NUM=("scr",0.5,0.255)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)

A.append(GS.DaylightClarityFX(0.6,TOT-0.6,alpha=0.16,tag="clarity"))

# --- L01 hook: NW Rockies opening under US flag -> wipes SE toward Chicago; radar ring on Lincoln, MT
UCUT=WipeCut(-1.0,2.15,USA_RINGS,[(0.55,0.0),(1.55,1.0)],d=(0.82,0.57),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.3,fo=0.15,**GCUT)
UTEX=skia.Image.fromarray(usflag.for_cutout(UCUT,USA_RINGS,M.merc),colorType=skia.kRGBA_8888_ColorType); UCUT.tex=UTEX; A.append(UCUT)
UCUT2=WipeCut(TOT-1.7,TOT+1.0,USA_RINGS,[(TOT-1.7,1.0),(TOT-0.35,0.0)],d=(0.82,0.57),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.05,fo=0.3,**GCUT); UCUT2.tex=UTEX; A.append(UCUT2)
UL=dict(cap=0.036,tilt=-4.0,arrow=dict(to=(-112.68,46.9),off=(0,0),bend=-0.28,w=6,head=24))
A.append(GM.CountryLabel(-1.0,0.95,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(GM.CountryLabel(TOT-1.15,TOT+1.0,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(K.OpenRing(on("L01",3),b("L01",0.1),LINCOLN,r=76,col=ORG,w=8))
A.append(FX.HeroFocus(on("L01",12),a("L02",0.35),[CABIN_RING],dim=0.0,ring=False,closed=True,col=YEL,core=3.0,glow=12,tag="hook"))

# --- Beat 1 (L02 May 1978 Chicago): Camera lands at `a("L02",0.20)` -> Progressive crimson perimeter + FBI Bomb Evidence & Seal + 4 Police Cruisers!
A.append(CS.ProgressivePerimeterFX(a("L02",0.22),b("L02",0.10),[CHI_RING],col=(235,42,42),fill_a=0.38,core=6.0,glow=20,trace_dur=0.55,tag="sf_chi"))
A.append(FX.HeroFocus(on("L02",4),b("L02",0.10),[CHI_RING],dim=0.16,ring=True,closed=True,col=ORG,tag="chi"))
A.append(GM.BigNum(on("L02",2),w("L02",9,-0.1),"May 1978",NUM,155,col=(255,218,45),word=("L02",2),beat_end=w("L02",9)))
A.append(ParcelIncidentFX(on("L02",4),b("L02",0.10),CHICAGO,tag="case1"))
A.append(GS.PoliceCarConvoyFX(on("L02",4),b("L02",0.10),CHICAGO,[(-87.710,42.056),(-87.640,42.056),(-87.675,42.082),(-87.675,42.032)],dur=2.40,scale=1.0,stop_px=125,tag="chi_police"))
A.append(GM.CountryLabel(on("L02",12,-0.18),b("L02",0.10),"Chicago",(-87.6753,42.069),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",12),beat_end=b("L02"),
                         arrow=dict(to=CHICAGO,off=(0,-16),bend=-0.25,w=5,head=18)))

# --- Beat 2 (L03 Nationwide Spread): Steady wide US (`w=5,850->5,550 km`) -> 8 Target US States glow sequentially + Reticles & Glass Pills!
TARGET_STATES=[("USA",s) for s in ("Illinois","Tennessee","Michigan","Connecticut","New Jersey","Utah","California","Washington")]
A.append(GS.StateFillFX(a("L03",0.65),b("L03",0.10),TARGET_STATES,col=(240,56,36),fill_a=0.44,core=5.8,glow=20,stagger=0.34,tag="sf_8states"))
A.append(GM.BigNum(on("L03",1),w("L03",6,-0.1),"17 YEARS",NUM,165,col=(255,218,45),word=("L03",1),beat_end=w("L03",6)))
A.append(Nationwide16WebFX(a("L03",0.65),b("L03",0.10),CASES_16,LINCOLN,stagger=0.055,tag="cases16"))

# --- Beat 3 (L04 Western Mail Hubs): Steady Western US (`w=1,880->1,760 km`) -> Utah & California amber-gold fills + Postmark Envelopes
A.append(GS.StateFillFX(a("L04",0.55),b("L04",0.10),[("USA","Utah"),("USA","California")],col=(255,175,28),fill_a=0.46,core=6.2,glow=22,stagger=1.10,tag="sf_hubs"))
A.append(MailHubEnvelopesFX(a("L04",0.60),b("L04",0.10),[SLC,SF_BAY],tag="hubs"))
A.append(GM.CountryLabel(on("L04",7,0.04),b("L04",-0.10),"Salt Lake City",("scr",0.68,0.22),cap=0.025,tilt=-4.0,stagger=0.03,word=("L04",7),beat_end=b("L04"),
                         arrow=dict(to=SLC,off=(0,-28),bend=-0.25,w=5,head=18)))
A.append(GM.CountryLabel(on("L04",12,0.04),b("L04",-0.10),"SF Bay Area",("scr",0.28,0.34),cap=0.025,tilt=-4.0,stagger=0.03,word=("L04",12),beat_end=b("L04"),
                         arrow=dict(to=SF_BAY,off=(0,-28),bend=0.25,w=5,head=18)))

# --- Beat 4 (L05-L06 FBI Task Force & Intersecting Triangulation Spheres): Steady wide frame (`2,280->2,040 km`) keeping all 3 FBI hubs visible!
A.append(GS.StateFillFX(a("L05",0.45),b("L06",0.10),[("USA","Montana")],col=(240,48,42),fill_a=0.46,core=6.2,glow=22,stagger=0.0,tag="sf_mt"))
A.append(FBITriangulationFX(a("L05",0.45),b("L06",0.10),a("L06",0.0),LINCOLN,[CHICAGO,SLC,SF_BAY,(-121.49,38.58),DENVER],tag="web"))

# --- Beat 5 (L07-L08 1995 Linguistic Match): Steady US frame (`3,550->3,250 km`) -> Staged Washington Post (L07) vs Brother's Letter (L08)!
A.append(GM.BigNum(on("L07",1),w("L07",6,-0.1),"1995",NUM,170,col=(255,218,45),word=("L07",1),beat_end=w("L07",6)))
A.append(ManifestoPairFX(on("L07",3),b("L08",0.10),on("L08",1),on("L08",5),on("L08",9),(-98.0,42.0),tag="match"))

# --- Beat 6 (L09-L11 Lincoln, Montana Cabin: Steady `6.4->5.3 km` on `linc15_hr` -> Staged Cabin Photo + Prohibition Discs + Raid & Mugshot!)
A.append(DistLine(on("L09",2),w("L09",9,-0.05),CHICAGO,LINCOLN,side=-1,tag="d_linc"))
A.append(CS.ProgressivePerimeterFX(w("L09",9,0.02),w("L11",14,0.05),[CABIN_RING],col=YEL,fill_a=0.36,core=6.0,glow=20,trace_dur=0.55,tag="p_cabin"))
A.append(FX.HeroFocus(on("L09",9),b("L10",0.10),[CABIN_RING],dim=0.16,ring=True,closed=True,col=YEL,tag="cabin_hero"))
A.append(GM.CountryLabel(on("L09",11,0.04),b("L09",-0.05),"Lincoln, Montana",(-112.6817,46.918),cap=0.026,tilt=-4.0,stagger=0.03,word=("L09",11),beat_end=b("L09"),
                         arrow=dict(to=LINCOLN,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(MontanaRaidFX(on("L10",3),w("L11",11,0.1),on("L10",8),on("L11",4),LINCOLN,tag="cabin_bp"))
RAID_6=[
    (-112.699,46.906), (-112.664,46.906),
    (-112.692,46.916), (-112.671,46.916),
    (-112.692,46.896), (-112.671,46.896),
]
A.append(GS.PoliceCarConvoyFX(on("L10",2),w("L11",12,0.1),LINCOLN,RAID_6,dur=2.6,scale=1.0,stop_px=135,tag="mt_police")); A[-1].phenomenon=False; A[-1].vehicle=False
A.append(GM.BigNum(on("L10",3),b("L10",-0.05),"3 x 4 m",NUM,170,col=(255,218,45),word=("L10",3),beat_end=b("L10")))

A.append(FX.HeroFocus(w("L11",11,-0.06),w("L11",14,0.2),[CABIN_RING],dim=0.20,ring=True,closed=True,col=YEL,tag="payoff"))
A.append(FX.HeroFocus(w("L11",14,0.05),TOT-0.5,[CABIN_RING],dim=0.0,ring=False,closed=True,col=YEL,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / city / town names on their spoken word (rule K)"),
    ("BigNum","number","dates May 1978 / 1995, span 17 YEARS, and 3x4 m cabin size shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"ParcelIncidentFX","L03":"Nationwide16WebFX","L04":"MailHubEnvelopesFX",
    "L05":"FBITriangulationFX","L06":"FBITriangulationFX","L07":"ManifestoPairFX","L08":"ManifestoPairFX",
    "L09":"Lincoln, Montana","L10":"MontanaRaidFX","L11":"HeroFocus&#payoff"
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
    "chi8_hr":"regional Midwest bridge frames",
    "west8_hr":"regional Western US bridge frames",
    "mt8_hr":"regional Montana Rockies bridge frames",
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
    ("chi8_hr",18000,28000,0.22),
    ("west8_hr",18000,28000,0.22),
    ("mt8_hr",18000,28000,0.22),
    ("chi11_hr",145000,200000,0.08),
    ("mt11_hr",145000,200000,0.08),
    ("sv11_hr",145000,200000,0.08),
    ("slc12_hr",160000,220000,0.08),
    ("chi15_hr",550000,750000,0.08),
    ("linc15_hr",550000,750000,0.08)
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("unabomber-mystery",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=23,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L11",11),"ding",-4)],
    flashes=[],transitions=[],vign=0.25,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["18-YEAR MYSTERY","ONE TINY CABIN"],hero="MontanaRaidFX + HeroFocus on the remote forest cabin in Lincoln, Montana",t=None,view=(-112.6817,46.9056,4.5),label="Lincoln, Montana",
           why="title: How One Tiny Cabin Solved an 18-Year FBI Mystery")
if __name__=="__main__": run(ep)
