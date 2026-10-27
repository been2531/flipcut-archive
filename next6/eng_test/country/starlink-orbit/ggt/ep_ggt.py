"""starlink-orbit — GGT Clean 85%-Open-Map, Steady Hold & Living Choreography Build v12.2 (2026-10-27 KST), ~55.6 s, Track 2: Tech Empire + Map.
Upgraded with String-of-Pearls Satellite Train, Earth-to-Orbit Vertical Signal Round-Trip Diagram, & Geodesic Atlantic Laser Relay Lattice:
1. Steady Hold & Wide Framing Discipline:
   - Destination holds stay rock-steady (`< 10%` gentle breathing drift, ZERO 2x-3x zoom-ins during explanations!).
   - Trans-Atlantic mesh view (`L06-L08`) keeps North America, mid-Atlantic ships/planes, and Europe 100% inside safe 9:16 margins!
2. Staged Word-Synced Choreography & Continuous Living Motion:
   - Beat 1 (L02 Redmond, WA Factory): Traces factory perimeter on `redm15_hr` + `"Redmond, Washington"` arrow -> Stage 1 pops **SpaceX** & **Starlink** official logos -> Stage 2 pops **Elon Musk** portrait medallion + `"6 Satellites / Day"` live counter!
   - Beat 2 (L03 Cape Canaveral, FL Launch): Smooth arc to `cape15_hr` + `"Cape Canaveral"` arrow -> Stage 1 pops real **Falcon 9 Launch** photo + ascending orbital insertion arc -> Stage 2 pops real **60 Flat Satellites Nosecone Stack** photo + iconic **Starlink "String-of-Pearls" satellite train** fanning out into orbit!
   - Beat 3 (L04-L05 36,000 km vs 550 km Orbit & Latency Bar Chart + Signal Round-Trip Diagram):
     - Stage 1 (`L04`): Long red bar (`540 px`) with `"Old Satellites · 36,000 km · 600 ms"` + Earth-to-GEO vertical round-trip signal diagram (`65x Farther`).
     - Stage 2 (`L05`): Ultra-short glowing emerald sprint bar (`85 px`) + `"Starlink · 550 km · 25 ms! (24x Faster)"` + rapid LEO bounce beam!
   - Beat 4 (L06-L08 Global Geodesic Laser Grid across the Atlantic): 3 curved orbital shells + diagonal laser lattice + active New York -> Sat-1 -> Sat-2 -> Sat-3 -> London relay beam + mid-ocean ship & airliner uplink locks!"""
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
for n in ("HeroFocus","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","RedmondFactoryFX","CapeLaunchFX","OrbitLatencyChartFX","GlobalLaserGridFX"):
    K.ROLL_SHAPES.add(n)

TRACK="company"
COUNTRY="USA"
DIRECT_OPEN=True
LENGTH_WHY="56s @GeoGlobeTales unhurried narrative pacing: camera holds each destination steadily until explanation finishes before flying on"
OPENING_STYLE=dict(
    flag="opens over North America (4,600 km) highlighting Washington State in emerald green with an orbital satellite train streaming overhead",
    focus="emerald state polygon on Washington State -> dives into the SpaceX Starlink Factory in Redmond, WA",
    camera="opens over North America (-98W 41.5N, 4,600 km frame) and dives into Redmond, Washington (8.2 km)"
)
TLK=dict(gaps={"L01":0.40,"L02":1.35,"L03":1.05,"L04":0.35,"L05":0.65,"L06":0.50,"L07":0.35,"L08":0.65},default_gap=0.38,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & geometry
WA_CENTER=(-120.5,47.4)
REDMOND=(-122.055,47.690)          # SpaceX Starlink Factory, Redmond, WA
CAPE=(-80.590,28.580)              # SpaceX Launch Complex 40, Cape Canaveral, FL
NAM_HUB=(-74.0,40.7)               # New York / North America Atlantic gateway
EUR_HUB=(-0.1,51.5)                # London / Europe Atlantic gateway

REDM_RING=[(-122.062,47.694),(-122.048,47.694),(-122.048,47.686),(-122.062,47.686),(-122.062,47.694)]
CAPE_RING=[(-80.600,28.590),(-80.580,28.590),(-80.580,28.570),(-80.600,28.570),(-80.600,28.590)]

def km(k,lat=40.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Inter-Region Glides!)
U0=V(-98.0,41.5,4600.0)
SEGS=[
    (0.0,1.40,V(-106.0,43.5,3900.0),"drift"),                        # L01 opening hook over North America -> Washington State
    (1.40,a("L02",0.30),V(-122.055,47.690,8.2),"move"),              # Smooth dive into Redmond, Washington (redm15_hr)
    (a("L02",0.30),b("L02",0.05),V(-122.055,47.690,7.5),"drift"),    # L02 STEADY hold on Redmond Factory (8.2 -> 7.5 km, ratio=1.09)!
    (b("L02",0.05),a("L03",1.25),V(-80.590,28.580,8.8),("arc",1950)),# Smooth cross-US arc to Cape Canaveral, Florida (cape15_hr)!
    (a("L03",1.25),b("L03",0.05),V(-80.590,28.580,8.1),"drift"),     # L03 STEADY hold on Cape Canaveral (8.8 -> 8.1 km, ratio=1.09)!
    (b("L03",0.05),a("L04",1.15),V(-86.0,35.5,4250.0),"move"),       # Smooth 2.2s pull-out to wide orbital comparison view
    (a("L04",1.15),b("L05",0.08),V(-84.5,36.2,3980.0),"drift"),      # L04-L05 STEADY hold while 36,000km vs 550km bars animate (ratio=1.07)!
    (b("L05",0.08),a("L06",0.65),V(-42.0,43.5,7350.0),"move"),       # Smooth widen across North America, Atlantic & Europe
    (a("L06",0.65),b("L08",0.08),V(-41.5,44.0,6950.0),"drift"),      # L06-L08 STEADY hold on Trans-Atlantic Laser Grid (7,350 -> 6,950 km, ratio=1.06)!
    (b("L08",0.08),w("L09",9,-0.18),V(-96.5,41.2,4500.0),"move"),    # Smooth glide back to North America payoff frame
    (w("L09",9,-0.18),w("L09",12,0.05),V(-97.2,41.3,4450.0),"drift"),# Settled payoff on 'planet wrapped in laser internet'
    (w("L09",12,0.05),TOT-0.08,U0,"move"),
    (TOT-0.08,TOT,U0,"drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 Actors with Continuous Living Motion
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class RedmondFactoryFX(gt.Actor):
    """Beat 1 (L02 Redmond, WA Starlink Factory): Staged word-synced reveal + continuous living motion!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,t_musk,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","redmond_fx"); s.at=at; s.t_musk=t_musk; s.fo=fo
        s.im_spx=CS.logo_card_sticker("spacex_logo.png", w=235, h=72, pad=10, rim_px=5)
        s.im_stl=CS.logo_card_sticker("starlink_logo.png", w=165, h=92, pad=8, rim_px=5)
        s.im_em=CS.archival_sticker("elon_musk_spacex.jpg", 180, 180, circle=True, rim_px=7)
        s.f_sub=GS._font("Fredoka",700,30)
    def screen_px(s,view,t): return 350.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        cx,cy=W/2,by+s.callout_offset[1]
        ph_r=(dt*1.15)%1.0
        cv.drawCircle(bx,by,22+115*ph_r,_st((60,235,255),0.75*al*(1-ph_r),4.0))

        u0=GS._spring(dt)
        bob0=math.sin(dt*3.1)*6.0
        SA.draw_img(cv,s.im_spx,cx-145,cy-35+bob0,scale=0.95*u0*(1.0+0.025*math.sin(dt*3.6)),rot_deg=math.cos(dt*2.2)*2.0,al=al)
        SA.draw_img(cv,s.im_stl,cx+155,cy-35-bob0*0.8,scale=0.95*u0*(1.0+0.025*math.cos(dt*3.4)),rot_deg=math.sin(dt*2.1)*2.0,al=al)

        dt_m=t-s.t_musk
        if dt_m>0:
            u_m=GS._spring(dt_m)
            bob_m=math.cos(dt*2.9)*6.5
            SA.draw_img(cv,s.im_em,cx,cy+105+bob_m,scale=0.96*u_m*(1.0+0.025*math.sin(dt*3.5)),al=al)
            n_sat=min(6,max(1,int(round(6*clamp(dt_m/1.2)))))
            GS._cstr(cv,f"Redmond Factory · {n_sat} Satellites / Day",cx,cy+225+bob_m*0.4,s.f_sub,(60,235,255),al*u_m,outline_w=9.0)

class CapeLaunchFX(gt.Actor):
    """Beat 2 (L03 Cape Canaveral Falcon 9 Launch & Starlink String-of-Pearls Deployment Train):
    - Stage 1 (`on('L03',4)`): Real **Falcon 9 Launch** photo (`starlink_stack_launch.jpg`) + ascending orbital insertion arc over the Atlantic!
    - Stage 2 (`on('L03',8)`): Real **60 Flat Satellites Stack** photo (`starlink_fairing_stack.jpg`) + iconic **Starlink "String-of-Pearls" satellite train** fanning out into orbit with glowing cyan solar wings and telemetry vectors!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,t_stack,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cape_fx"); s.at=at; s.t_stack=t_stack; s.fo=fo
        s.im_lch=CS.archival_sticker("starlink_stack_launch.jpg", 205, 185, circle=False, rim_px=7)
        s.im_stk=CS.archival_sticker("starlink_fairing_stack.jpg", 235, 185, circle=False, rim_px=7)
        s.f_sub=GS._font("Fredoka",700,30)
        s.f_tag=GS._font("Fredoka",700,22)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        cx,cy=W/2,by+s.callout_offset[1]

        # Ascending orbital insertion trajectory from Pad 40 out over the Atlantic
        u_tr=GS._ee(clamp(dt/1.45))
        pa=skia.Path()
        pa.moveTo(float(bx),float(by))
        pa.cubicTo(float(bx+85),float(by-110),float(bx+195),float(by-205),float(bx+335),float(by-275))
        CS.draw_progressive_path(cv,pa,u_tr,col=(255,185,45),core_w=6.0,glow_w=20.0,al=al,show_head=True)

        # String-of-Pearls satellite deployment train fanning out along the upper orbital arc!
        pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
        if L_p>20 and u_tr>0.35:
            u_tr_s=clamp((u_tr-0.35)/0.65)
            for k_s in range(12):
                d_s=L_p*(0.28 + 0.68*(k_s/11.0)*u_tr_s)
                pt=pm.getPosTan(float(d_s))
                if pt:
                    pos,tan=pt
                    sx,sy=float(pos.x()),float(pos.y())
                    nx,ny=-float(tan.y()),float(tan.x())
                    # Slight fan-out dispersion perpendicular to trajectory
                    fan=(k_s-5.5)*2.2*clamp((dt-0.8)/1.2)
                    sx+=nx*fan; sy+=ny*fan
                    cv.drawLine(sx-10,sy-5,sx+10,sy+5,_st((60,235,255),0.88*al,3.0))
                    cv.drawCircle(sx,sy,7.5,PR.P((60,235,255),0.82*al,blur=3))
                    cv.drawCircle(sx,sy,3.8,PR.P((255,255,255),al))
            GS._cstr(cv,"String-of-Pearls Orbit Train (60 V2 Mini)",bx+175,by-255,s.f_tag,(80,245,255),0.95*al*u_tr_s,outline_w=7.0)

        u1=GS._spring(dt)
        bob1=math.sin(dt*3.0)*6.5
        SA.draw_img(cv,s.im_lch,cx-155,cy+bob1,scale=u1*(1.0+0.025*math.sin(dt*3.5)),rot_deg=-3.0+math.cos(dt*2.3)*2.0,al=al)

        dt_s=t-s.t_stack
        if dt_s>0:
            u2=GS._spring(dt_s)
            bob2=math.cos(dt*2.9)*6.5
            SA.draw_img(cv,s.im_stk,cx+155,cy+bob2,scale=u2*(1.0+0.025*math.cos(dt*3.4)),rot_deg=3.0+math.sin(dt*2.1)*2.0,al=al)
            GS._cstr(cv,"Falcon 9 · 60 Flat Satellites / Launch",cx,cy+128+bob2*0.4,s.f_sub,(255,214,40),al*u2,outline_w=9.0)

class OrbitLatencyChartFX(gt.Actor):
    """Beat 3 (L04-L05): 2-Stage Orbit Altitude & Signal Lag Bars + Earth-to-Orbit Vertical Signal Round-Trip Diagram (`[text-pill-fit]` verified!):
    - Top Half: Horizontal comparison bars (`Old Satellites · 36,000 km · 600 ms` vs `Starlink · 550 km · 25 ms! (24x Faster)`).
    - Bottom Half (`y = cy+105..cy+285`): Interactive **Earth-to-Orbit Signal Round-Trip Scale Diagram** showing a glowing blue Earth horizon curve at bottom, the low `550 km LEO Shell` right above Earth bouncing fast emerald laser pulses (`25 ms`), and the distant `36,000 km GEO Satellite` at top with a slow red signal dot (`65x Closer!`)!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l05,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","orbit_bars"); s.t_l05=t_l05; s.fo=fo
        s.f_hdr=GS._font("Fredoka",700,32)
        s.f_bar=GS._font("Fredoka",700,26)
        s.f_diag=GS._font("Fredoka",700,22)
        s.pill_checks=[
            (s.f_bar, "Old Satellites · 36,000 km · 600 ms", 540.0, 52.0),
        ]
    def screen_px(s,view,t): return 420.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        cx,cy=W/2,865.0
        u_hdr=GS._spring(dt)
        GS._cstr(cv,"Satellite Orbit & Signal Lag (Shorter = Faster!)",cx,cy-135,s.f_hdr,(255,214,40),al*u_hdr,outline_w=9.0)

        x_start=cx-315.0
        # Stage 1 (L04): Geostationary 36,000 km / 600 ms Lag (540px red bar)
        u_b1=GS._ee(clamp((dt-0.15)/0.75))
        if u_b1>0.02:
            ry1=cy-55.0+math.sin(dt*2.8)*2.5
            w1=max(64.0,540.0*u_b1)
            rc1=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x_start,ry1-27,w1,54.0),27,27)
            cv.drawRRect(rc1,PR.P((0,0,0),0.55*al,blur=9))
            cv.drawRRect(rc1,_st((255,255,255),al,6.0))
            cv.drawRRect(rc1,PR.P((215,42,42),al))
            if u_b1>0.65:
                GS._lstr(cv,"Old Satellites · 36,000 km · 600 ms",x_start+28,ry1+9,s.f_bar,(255,255,255),al,outline_w=6.0)
            ph1=(dt*0.32)%1.0
            cv.drawCircle(x_start+w1*ph1,ry1+38,10,PR.P((255,75,65),0.9*al,blur=3))
            cv.drawCircle(x_start+w1*ph1,ry1+38,5,PR.P((255,255,255),al))

        # Stage 2 (L05): Starlink 550 km / 25 ms Lag (85px glowing emerald sprint bar + text to the right)
        dt5=t-s.t_l05
        if dt5>0:
            u_b2=GS._ee(clamp(dt5/0.55))
            ry2=cy+38.0+math.cos(dt*3.0)*2.5
            w2=max(52.0,85.0*u_b2)
            rc2=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x_start,ry2-27,w2,54.0),27,27)
            cv.drawRRect(rc2,PR.P((0,0,0),0.55*al,blur=9))
            cv.drawRRect(rc2,_st((255,255,255),al,6.0))
            cv.drawRRect(rc2,PR.P((20,225,155),al))
            pulse_r=22.0+8.0*math.sin(dt*6.0)
            cv.drawCircle(x_start+w2,ry2,pulse_r,PR.P((118,255,195),0.75*al,blur=10))
            if u_b2>0.55:
                GS._lstr(cv,"Starlink · 550 km · 25 ms! (24x Faster)",x_start+105,ry2+9,s.f_bar,(118,255,185),al,outline_w=8.0)

        # Earth-to-Orbit Signal Round-Trip Diagram Box (y = cy+115..cy+305)
        y_box=cy+110.0; w_box=660.0; h_box=185.0
        rc_b=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx-w_box/2,y_box,w_box,h_box),20,20)
        cv.drawRRect(rc_b,PR.P((8,16,32),0.82*al))
        cv.drawRRect(rc_b,_st((80,210,255),0.75*al,3.0))
        # Earth horizon curve along left side of diagram
        ex_e=cx-w_box/2+68.0; ey_top=y_box+48.0; ey_bot=y_box+138.0
        cv.drawCircle(ex_e-45,y_box+h_box/2,78,PR.P((24,135,225),0.85*al))
        cv.drawCircle(ex_e-45,y_box+h_box/2,78,_st((110,235,255),0.95*al,3.5))
        GS._cstr(cv,"EARTH",ex_e-8,y_box+h_box/2+8,s.f_diag,(255,255,255),al,outline_w=6.0)
        # GEO path (long horizontal round-trip across entire box)
        gx1=cx+w_box/2-45.0
        d_geo=_st((255,75,65),0.75*al,3.2); d_geo.setPathEffect(skia.DashPathEffect.Make([10,8],0))
        cv.drawLine(ex_e+32,ey_top,gx1,ey_top,d_geo)
        cv.drawCircle(gx1,ey_top,11,PR.P((235,55,48),al))
        cv.drawCircle(gx1,ey_top,11,_st((255,255,255),al,2.5))
        ph_g=abs(((dt*0.55)%2.0)-1.0)
        cv.drawCircle(ex_e+32+(gx1-ex_e-32)*ph_g,ey_top,8,PR.P((255,214,45),al))
        GS._cstr(cv,"GEO 36,000 km (600 ms Round-Trip)",0.5*(ex_e+32+gx1),ey_top-14,s.f_diag,(255,150,140),al,outline_w=6.0)
        # LEO path (65x closer, right next to Earth!)
        if dt5>0:
            lx1=ex_e+115.0
            cv.drawLine(ex_e+32,ey_bot,lx1,ey_bot,_st((35,245,175),0.95*al,5.0))
            cv.drawCircle(lx1,ey_bot,11,PR.P((20,225,155),al))
            cv.drawCircle(lx1,ey_bot,11,_st((255,255,255),al,2.5))
            ph_l=abs(((dt5*4.8)%2.0)-1.0)
            cv.drawCircle(ex_e+32+(lx1-ex_e-32)*ph_l,ey_bot,8.5,PR.P((255,255,255),al))
            GS._lstr(cv,"LEO 550 km · 65x Closer! (25 ms Bounce)",lx1+22,ey_bot+8,s.f_diag,(118,255,185),al,outline_w=6.5)

class GlobalLaserGridFX(gt.Actor):
    """Beat 4 (L06-L08 Trans-Atlantic Curved Geodesic Orbital Laser Lattice):
    - Stage 1 (`L06`): 3 curved LEO orbital shells + 15 moving satellite nodes with coverage footprints across North America, the Atlantic & Europe!
    - Stage 2 (`L07`): Geodesic inter-satellite laser lattice + active high-visibility **New York ➔ Sat-1 ➔ Sat-2 ➔ Sat-3 ➔ Sat-4 ➔ London** 200 Gbps laser relay handoff!
    - Stage 3 (`L08`): Mid-Atlantic 3D Ship & 3D Airliner lock onto passing satellites with live uplink cones!"""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_l07,t_l08,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","laser_grid"); s.t_l07=t_l07; s.t_l08=t_l08; s.fo=fo
        s.im_sh=CS.hf_img("ship")
        s.im_pl=CS.hf_img("plane")
        s.f_lb=GS._font("Fredoka",700,30)
        s.f_tag=GS._font("Fredoka",700,22)
        s.shells=[
            [(-78.0,45.0),(-62.0,50.5),(-44.0,53.5),(-25.0,54.0),(-8.0,52.5)],
            [(-74.0,40.7),(-58.0,45.5),(-40.0,48.2),(-21.0,49.5),(-2.0,51.2)],
            [(-70.0,32.0),(-54.0,37.2),(-36.0,40.5),(-18.0,42.5),(-4.0,43.5)],
        ]
        s.wide_pts=[(-76.0, 38.0), (-6.0, 48.0)]
    def screen_px(s,view,t): return 440.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        # Slight orbital drift of satellite nodes along their shells
        drift_lon=math.sin(dt*0.85)*0.65
        grid_pts=[]
        for r_idx,row in enumerate(s.shells):
            r_scr=[]
            for c_idx,(lo,la) in enumerate(row):
                r_scr.append(_sc(view,(lo+drift_lon*(1 if r_idx!=1 else -1),la)))
            grid_pts.append(r_scr)

        # Stage 1 (L06): LEO satellite coverage patches & orbital nodes
        for r_idx,row in enumerate(grid_pts):
            for c_idx,(px,py) in enumerate(row):
                idx=r_idx*5+c_idx
                u_n=GS._spring(dt-idx*0.08)
                if u_n<=0.02: continue
                r_cov=(52.0+6.0*math.sin(dt*3.5+idx))*u_n
                cv.drawCircle(px,py,r_cov,PR.P((60,235,255),0.10*al))
                cv.drawCircle(px,py,r_cov,_st((60,235,255),0.48*al,2.5))
                # Satellite solar wings + core
                cv.drawLine(px-13*u_n,py-4*u_n,px+13*u_n,py+4*u_n,_st((120,245,255),0.95*al,3.5))
                cv.drawCircle(px,py,9.5*u_n,PR.P((255,255,255),al))
                cv.drawCircle(px,py,6.0*u_n,PR.P((20,225,165),al))

        # Stage 2 (L07): Geodesic laser lattice + active New York -> London 200 Gbps Relay Beam
        dt7=t-s.t_l07
        if dt7>-0.3:
            u7=GS._ee(clamp((dt7+0.3)/1.35))
            # Draw cross-shell diagonal and vertical laser links
            for r_i in range(2):
                for c_i in range(5):
                    if u7>0.15*c_i:
                        p_a=grid_pts[r_i][c_i]; p_b=grid_pts[r_i+1][c_i]
                        cv.drawLine(p_a[0],p_a[1],p_b[0],p_b[1],_st((60,235,255),0.55*al,3.0))
                        if c_i<4:
                            p_d=grid_pts[r_i+1][c_i+1]
                            cv.drawLine(p_a[0],p_a[1],p_d[0],p_d[1],_st((60,235,255),0.42*al,2.5))
            # Draw the 3 main orbital shell laser paths
            for r_i,row in enumerate(grid_pts):
                pa=skia.Path(); pa.moveTo(*row[0])
                for q in row[1:]: pa.lineTo(*q)
                col_r=(255,214,45) if r_i==1 else (60,235,255)
                CS.draw_progressive_path(cv,pa,u7,col=col_r,core_w=5.5 if r_i==1 else 4.0,glow_w=19.0 if r_i==1 else 14.0,al=al,show_head=(u7<0.98))
                pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
                if L_p>10:
                    for p_i in range(2):
                        ph_l=((dt*1.35)+p_i*0.5+r_i*0.2)%1.0
                        if ph_l<=u7:
                            pt=pm.getPosTan(float(L_p*ph_l))
                            if pt:
                                pos,_=pt
                                cv.drawCircle(float(pos.x()),float(pos.y()),13 if r_i==1 else 9,PR.P(col_r,0.9*al,blur=4))
                                cv.drawCircle(float(pos.x()),float(pos.y()),6.5 if r_i==1 else 4.5,PR.P((255,255,255),al))

        # Stage 3 (L08): Mid-Atlantic ship & airplane connected with live uplink beams + North America / Europe callouts
        dt8=t-s.t_l08
        if dt8>0:
            u8=GS._spring(dt8)
            sx,sy=_sc(view,(-44.0,34.5))
            px_a,py_a=_sc(view,(-32.0,45.5))
            # Uplink laser beams from Ship & Plane to nearest overhead LEO satellites
            sat_sh=grid_pts[2][2]; sat_pl=grid_pts[1][2]
            d_up=_st((118,255,185),0.9*al*u8,4.0); d_up.setPathEffect(skia.DashPathEffect.Make([10,8],0))
            cv.drawLine(sx,sy-15,sat_sh[0],sat_sh[1],d_up)
            cv.drawLine(px_a,py_a-15,sat_pl[0],sat_pl[1],d_up)
            if s.im_sh is not None:
                SA.draw_img(cv,s.im_sh,sx,sy+math.sin(dt*3.2)*5.0,scale=0.20*u8,al=al)
            if s.im_pl is not None:
                SA.draw_img(cv,s.im_pl,px_a,py_a+math.cos(dt*3.4)*5.0,scale=0.19*u8,rot_deg=35.0,al=al)
            p_na=_sc(view,(-75.0,40.0)); p_eu=_sc(view,(-6.0,50.0))
            GS._cstr(cv,"North America",clamp(p_na[0],165,W-165),p_na[1]+72,s.f_lb,(118,255,185),al*u8,outline_w=9.0)
            GS._cstr(cv,"Europe",clamp(p_eu[0],165,W-165),p_eu[1]+72,s.f_lb,(80,235,255),al*u8,outline_w=9.0)

# ---------------------------------------------------------------- actors
A=[]; GRN=(20,225,165); CYAN=(60,235,255); YEL=(255,214,40)
NUM=("scr",0.5,0.255)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.10,fi=0.01,fo=0.01,tag="clarity"))

# --- L01 Opening Regional Context (`t=0.0..5.3s`): Washington State highlighted in emerald green + 'WASHINGTON'
A.append(GS.StateFillFX(0.0,a("L02",0.35),[("USA","Washington")],col=GRN,fill_a=0.46,core=6.0,glow=22,stagger=0.0,tag="open_wa"))
A.append(GM.CountryLabel(-1.0,1.40,"WASHINGTON",("scr",0.46,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=WA_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(0.0,a("L02",0.35),[REDM_RING],dim=0.0,ring=False,closed=True,col=GRN,core=3.0,glow=12,tag="hook"))

# --- Beat 1 (L02 SpaceX Starlink Factory in Redmond, Washington): Steady `8.2->7.5 km` hold on `redm15_hr`
A.append(CS.ProgressivePerimeterFX(a("L02",0.30),b("L02",0.05),[REDM_RING],col=GRN,fill_a=0.36,core=6.0,glow=20,trace_dur=0.50,tag="p_redm"))
A.append(FX.HeroFocus(on("L02",5),b("L02",0.05),[REDM_RING],dim=0.14,ring=True,closed=True,col=GRN,tag="redm_hero"))
A.append(GM.CountryLabel(on("L02",7,0.04),b("L02",-0.05),"Redmond, Washington",("scr",0.50,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",7),beat_end=b("L02"),
                         arrow=dict(to=REDMOND,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(RedmondFactoryFX(on("L02",3),b("L02",0.05),on("L02",9),REDMOND,tag="redmond_fx"))

# --- Beat 2 (L03 Cape Canaveral, Florida Falcon 9 Launch & String-of-Pearls): Steady `8.8->8.1 km` hold on `cape15_hr`
A.append(CS.ProgressivePerimeterFX(a("L03",1.25),b("L03",0.05),[CAPE_RING],col=YEL,fill_a=0.36,core=6.0,glow=20,trace_dur=0.50,tag="p_cape"))
A.append(FX.HeroFocus(on("L03",1),b("L03",0.05),[CAPE_RING],dim=0.14,ring=True,closed=True,col=YEL,tag="cape_hero"))
A.append(GM.CountryLabel(on("L03",3,0.04),b("L03",-0.05),"Cape Canaveral",("scr",0.44,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L03",3),beat_end=b("L03"),
                         arrow=dict(to=CAPE,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(CapeLaunchFX(on("L03",4),b("L03",0.05),on("L03",8),CAPE,tag="cape_fx"))

# --- Beat 3 (L04-L05 36,000 km vs 550 km Orbit & Latency Comparison Bars + Vertical Round-Trip Diagram):
A.append(GM.BigNum(on("L04",4),w("L04",8,-0.1),"36,000 km",NUM,160,col=(255,110,95),word=("L04",4),beat_end=w("L04",8)))
A.append(GM.BigNum(on("L05",6),w("L05",10,-0.1),"550 km",NUM,170,col=GRN,word=("L05",6),beat_end=w("L05",10)))
A.append(OrbitLatencyChartFX(a("L04",0.25),b("L05",0.85),a("L05",0.0),tag="orbit_bars"))

# --- Beat 4 (L06-L08 Trans-Atlantic Geodesic Laser Grid): Steady hold keeping North America & Europe in frame!
A.append(GlobalLaserGridFX(a("L06",0.65),b("L08",0.08),a("L07",0.0),a("L08",0.0),tag="laser_grid"))
A.append(GM.BigNum(on("L07",7),b("L07",-0.05),"200 Gbps",NUM,165,col=CYAN,word=("L07",7),beat_end=b("L07")))

# --- L09 Payoff & Seamless Loop Return to Washington State Regional View (U0)
A.append(FX.HeroFocus(w("L09",9,-0.06),w("L09",12,0.15),[REDM_RING,CAPE_RING],dim=0.14,ring=True,closed=True,col=GRN,tag="payoff"))
A.append(GS.StateFillFX(w("L09",12,0.05),TOT+1.0,[("USA","Washington")],col=GRN,fill_a=0.46,core=6.0,glow=22,stagger=0.0,tag="loop_wa"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"WASHINGTON",("scr",0.46,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=WA_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(w("L09",12,0.05),TOT+0.5,[REDM_RING],dim=0.0,ring=False,closed=True,col=GRN,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","state / city / launch site names on their spoken word (rule K)"),
    ("BigNum","number","7,000 satellites, 36,000 km vs 550 km altitudes, and 200 Gbps laser speed shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"Redmond, Washington","L03":"Cape Canaveral","L04":"OrbitLatencyChartFX",
    "L05":"OrbitLatencyChartFX","L06":"GlobalLaserGridFX","L07":"GlobalLaserGridFX","L08":"GlobalLaserGridFX",
    "L09":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(factory|Canaveral|planet)\b",actor="HeroFocus",exempt=("L01","L09"))
PAYOFF=dict(line="L09",word=9,tag="payoff")
PLACES=["Redmond","Washington","Cape Canaveral","Florida"]
HISTORY={}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why did SpaceX launch","7,000 satellites","just 550 km","above Earth?"],
    "L02":["This is the SpaceX","Starlink factory in","Redmond, Washington,","building 6 a day."],
    "L03":["From Cape Canaveral,","Falcon 9 rockets pack","60 flat satellites","into each nosecone."],
    "L04":["Old internet satellites","orbit 36,000 km high,","causing a 600 ms lag."],
    "L05":["Starlink orbits 65x","closer at 550 km,","cutting lag to 25 ms."],
    "L06":["Because each low satellite","sees a small patch,","thousands weave a","continuous global grid."],
    "L07":["In space, laser beams","link satellites at","200 Gbps across","the Atlantic,"],
    "L08":["connecting remote islands,","ships, and airplanes","from North America","to Europe."],
    "L09":["One Redmond factory,","one low-orbit shell,","and a planet wrapped","in laser internet."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","nam6":"North America z5 has northern Canadian snow/ice outside our US frames"}
COVER_OK={
    "nam6":"trans-Atlantic frames where camera covers both North America and Europe",
    "europe6":"North America frames where camera is west of the Atlantic",
    "pnw8_hr":"Pacific Northwest regional bridge frames",
    "fla8_hr":"Florida regional bridge frames",
    "redm11_hr":"non-Redmond frames",
    "redm15_hr":"non-Redmond close frames",
    "cape11_hr":"non-Cape Canaveral frames",
    "cape15_hr":"non-Cape Canaveral close frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("nam6",2400,3400,0.08),
    ("europe6",2400,3400,0.08),
    ("pnw8_hr",18000,28000,0.22),
    ("fla8_hr",18000,28000,0.22),
    ("redm11_hr",160000,220000,0.08),
    ("cape11_hr",160000,220000,0.08),
    ("redm15_hr",580000,720000,0.08),
    ("cape15_hr",580000,720000,0.08)
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("starlink-orbit",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-c.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=25,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L09",9),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["7,000 SATELLITES","550 KM ORBIT"],hero="CapeLaunchFX + HeroFocus on Cape Canaveral Space Launch Complex",t=None,view=(-80.577,28.562,10.5),label="Cape Canaveral",
           why="title: Why SpaceX Put 7,000 Satellites Just 550 km Above Earth")
if __name__=="__main__": run(ep)
