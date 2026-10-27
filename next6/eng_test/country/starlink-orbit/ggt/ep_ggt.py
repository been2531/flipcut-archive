"""starlink-orbit — GGT Open-Map, Real Archival Photography & Giant Pill-Badge Build v13.8 (2026-10-27 KST), ~55.6 s, Track 2: Tech Empire + Map.
Rebuilt per User Feedback (t616u, Lesson AO/AP):
1. ZERO Procedural Boxes, Bar Charts, or Clip-Art Doodles:
   - Deleted the yellow rectangle at Cape Canaveral, deleted the cramped bar chart + blue-circle 'EARTH' bounce box in L04-L05, and deleted the flat circle grid + 2D clip-art ship/plane in L06-L08!
2. 100% @GeoGlobeTales Open-Map + Real Photography (410x265) + Giant Pill Badges (52-68 px):
   - Beat 1 (L02 Redmond, WA Factory): Smooth 65-pt campus contour + SpaceX & Starlink official logos + real Elon Musk portrait + '6 SATS / DAY' pill badge!
   - Beat 2 (L03 Cape Canaveral, FL Launch): Open natural Florida Atlantic shoreline curve (ShorelineGlowFX) + curved Falcon 9 orbital trajectory spline + single centered 410x265 real Falcon 9 launch / 60-satellite stack photo + '60 SATS / LAUNCH' pill badge!
   - Beat 3 (L04-L05 36,000 km vs 550 km Orbit): Over the crisp North America satellite map, shows a high-altitude red dashed geostationary arc with '36,000 km' BigNum + 'OLD SATS: 600ms LAG ❌' pill badge, then transitions to a low-Earth-orbit emerald laser stream with '550 km' BigNum + real Starlink satellite train photo (410x265) + 'STARLINK: 25ms (24x FASTER) ✅' pill badge!
   - Beat 4 (L06-L08 Trans-Atlantic Geodesic Laser Mesh): Smooth curved Catmull-Rom geodesic orbital arcs across the North Atlantic with racing laser packets + '200 Gbps' BigNum + real Maritime Ship & Boeing 787 Airliner photos (410x265) + 'SPACE LASER MESH ✅' and 'OCEAN & FLIGHT WIFI ✅' pill badges!"""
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
for n in ("HeroFocus","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","ShorelineGlowFX","RedmondFactoryFX","CapeLaunchFX","OrbitLatencyChartFX","GlobalLaserGridFX"):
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

# ---------------------------------------------------------------- coordinates & smooth >= 65-pt contours (ZERO 4-point boxes!)
WA_CENTER=(-120.5,47.4)
REDMOND=(-122.055,47.690)          # SpaceX Starlink Factory, Redmond, WA
CAPE=(-80.580,28.562)              # SpaceX Launch Complex 40, Cape Canaveral, FL
NAM_HUB=(-74.0,40.7)               # New York / North America Atlantic gateway
EUR_HUB=(-0.1,51.5)                # London / Europe Atlantic gateway

def _catmull(pts, n_seg=8):
    out=[]
    P=[pts[0]]+list(pts)+[pts[-1]]
    for i in range(len(P)-3):
        p0,p1,p2,p3=[np.array(x,dtype=float) for x in P[i:i+4]]
        for k in range(n_seg):
            t=k/float(n_seg); t2,t3=t*t,t*t*t
            q=0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3)
            out.append((float(q[0]),float(q[1])))
    out.append((float(pts[-1][0]),float(pts[-1][1])))
    return out

def _catmull_closed(ctrl, n_seg=8):
    pts=list(ctrl); N=len(pts); out=[]
    for i in range(N):
        p0,p1,p2,p3=[np.array(pts[(i+k-1)%N],float) for k in range(4)]
        for s in range(n_seg):
            t=s/float(n_seg); t2,t3=t*t,t*t*t
            q=0.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t2+(-p0+3*p1-3*p2+p3)*t3)
            out.append((float(q[0]),float(q[1])))
    out.append(out[0])
    return out

# 65-point smooth perimeter around Redmond Starlink campus
REDM_RING=_catmull_closed([
    (-122.063,47.694),(-122.055,47.695),(-122.047,47.694),(-122.045,47.690),
    (-122.047,47.686),(-122.055,47.685),(-122.063,47.686),(-122.065,47.690)
], n_seg=8)

# Open natural Cape Canaveral Atlantic shoreline curve (65 pts, NO closed rectangle!)
CAPE_COAST_CURVE=_catmull([
    (-80.615,28.635),(-80.595,28.605),(-80.577,28.580),(-80.562,28.555),
    (-80.558,28.525),(-80.568,28.495),(-80.585,28.465),(-80.602,28.435)
], n_seg=9)

def km(k,lat=40.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Glides!)
U0=V(-98.0,41.5,4600.0)
SEGS=[
    (0.0,1.40,V(-106.0,43.5,3900.0),"drift"),                        # L01 opening hook over North America -> Washington State
    (1.40,a("L02",0.30),V(-122.055,47.690,8.2),"move"),              # Smooth dive into Redmond, Washington (redm15_hr)
    (a("L02",0.30),b("L02",0.05),V(-122.055,47.690,7.5),"drift"),    # L02 STEADY hold on Redmond Factory (8.2 -> 7.5 km, ratio=1.09)!
    (b("L02",0.05),a("L03",1.25),V(-80.580,28.562,8.8),("arc",1950)),# Smooth cross-US arc to Cape Canaveral, Florida (cape15_hr)!
    (a("L03",1.25),b("L03",0.05),V(-80.580,28.562,8.1),"drift"),     # L03 STEADY hold on Cape Canaveral (8.8 -> 8.1 km, ratio=1.09)!
    (b("L03",0.05),a("L04",1.15),V(-86.0,35.5,4250.0),"move"),       # Smooth 2.2s pull-out to wide orbital comparison view
    (a("L04",1.15),b("L05",0.08),V(-84.5,36.2,3980.0),"drift"),      # L04-L05 STEADY hold while 36,000km vs 550km orbits animate (ratio=1.07)!
    (b("L05",0.08),a("L06",0.65),V(-42.0,43.5,7350.0),"move"),       # Smooth widen across North America, Atlantic & Europe
    (a("L06",0.65),b("L08",0.08),V(-41.5,44.0,6950.0),"drift"),      # L06-L08 STEADY hold on Trans-Atlantic Laser Grid (7,350 -> 6,950 km, ratio=1.06)!
    (b("L08",0.08),w("L09",9,-0.18),V(-96.5,41.2,4500.0),"move"),    # Smooth glide back to North America payoff frame
    (w("L09",9,-0.18),w("L09",12,0.05),V(-97.2,41.3,4450.0),"drift"),# Settled payoff on 'planet wrapped in laser internet'
    (w("L09",12,0.05),TOT-0.08,U0,"move"),
    (TOT-0.08,TOT,U0,"drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 Actors (Strict >= 48-68px Mobile Typography!)
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class ShorelineGlowFX(gt.Actor):
    """Traces open natural shoreline curve along Cape Canaveral coast (ZERO closed rectangle!)."""
    z=8; qc_kind="region"
    def __init__(s,t0,t1,curves,cols,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","shore_glow"); s.curves=curves; s.cols=cols; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        u=GS._ee(clamp((t-s.t0)/0.65))
        for crv,col in zip(s.curves,s.cols):
            pts=[_sc(view,p) for p in crv]
            pa=skia.Path(); pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            CS.draw_progressive_path(cv,pa,u,col=col,core_w=6.0,glow_w=20.0,al=0.92*al,show_head=(u<0.98))

class RedmondFactoryFX(gt.Actor):
    """Beat 1 (L02 Redmond, WA Starlink Factory): Official SpaceX & Starlink Logos + Real Elon Musk Photo + Giant 56px Pill Badge!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,t_musk,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","redmond_fx"); s.at=at; s.t_musk=t_musk; s.fo=fo
        s.im_spx=CS.logo_card_sticker("spacex_logo.png", w=265, h=86, pad=10, rim_px=6)
        s.im_stl=CS.logo_card_sticker("starlink_logo.png", w=195, h=102, pad=8, rim_px=6)
        s.im_em=CS.archival_sticker("elon_musk_spacex.jpg", 230, 230, circle=True, rim_px=8)
        s.f_hdr=GS._font("Fredoka",700,56)
    def screen_px(s,view,t): return 420.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        cx,cy=W/2,by+s.callout_offset[1]
        ph_r=(dt*1.15)%1.0
        cv.drawCircle(bx,by,22+115*ph_r,_st((60,235,255),0.75*al*(1-ph_r),4.5))

        u0=GS._spring(dt)
        bob0=math.sin(dt*3.1)*6.0
        SA.draw_img(cv,s.im_spx,cx-165,cy-45+bob0,scale=0.95*u0*(1.0+0.025*math.sin(dt*3.6)),rot_deg=math.cos(dt*2.2)*2.0,al=al)
        SA.draw_img(cv,s.im_stl,cx+175,cy-45-bob0*0.8,scale=0.95*u0*(1.0+0.025*math.cos(dt*3.4)),rot_deg=math.sin(dt*2.1)*2.0,al=al)

        dt_m=t-s.t_musk
        if dt_m>0:
            u_m=GS._spring(dt_m)
            bob_m=math.cos(dt*2.9)*6.0
            SA.draw_img(cv,s.im_em,cx,cy+115+bob_m,scale=0.96*u_m*(1.0+0.02*math.sin(dt*3.5)),al=al)
            CS.draw_pill_label(cv,"6 SATS / DAY",cx,cy+275+bob_m*0.4,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*u_m,pad_x=30,pad_y=12)

class CapeLaunchFX(gt.Actor):
    """Beat 2 (L03 Cape Canaveral Falcon 9 Launch & 60 Satellites Stack):
    - Curved Falcon 9 ascent trajectory out over the Atlantic + Single Centered 410x265 Real Photo + Giant 56px Pill Badge!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,t_stack,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cape_fx"); s.at=at; s.t_stack=t_stack; s.fo=fo
        s.im_lch=CS.archival_sticker("starlink_stack_launch.jpg", 410, 265, circle=False, rim_px=9)
        s.im_stk=CS.archival_sticker("starlink_fairing_stack.jpg", 410, 265, circle=False, rim_px=9)
        s.f_hdr=GS._font("Fredoka",700,56)
    def screen_px(s,view,t): return 480.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        # Ascending curved Falcon 9 orbital insertion trajectory from Pad 40 out over the Atlantic
        u_tr=GS._ee(clamp(dt/1.35))
        pa=skia.Path()
        pa.moveTo(float(bx),float(by))
        pa.cubicTo(float(bx+95),float(by-120),float(bx+215),float(by-215),float(bx+365),float(by-285))
        CS.draw_progressive_path(cv,pa,u_tr,col=(255,195,45),core_w=8.5,glow_w=28.0,al=al,show_head=True)

        pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
        if L_p>20 and u_tr>0.35:
            u_tr_s=clamp((u_tr-0.35)/0.65)
            for k_s in range(8):
                d_s=L_p*(0.28 + 0.68*(k_s/7.0)*u_tr_s)
                pt=pm.getPosTan(float(d_s))
                if pt:
                    pos,_=pt
                    sx,sy=float(pos.x()),float(pos.y())
                    cv.drawCircle(sx,sy,11.0,PR.P((60,235,255),0.88*al,blur=3))
                    cv.drawCircle(sx,sy,5.5,PR.P((255,255,255),al))

        bob=math.sin(dt*3.0)*5.5
        dt_s=t-s.t_stack
        if dt_s<=0:
            u1=GS._spring(dt)
            SA.draw_img(cv,s.im_lch,W/2,1055+bob,scale=u1*(1.0+0.02*math.sin(dt*3.5)),rot_deg=-2.0,al=al)
            CS.draw_pill_label(cv,"FALCON 9 LAUNCH",W/2,1255+bob*0.4,s.f_hdr,(255,214,45),(10,18,34),(255,214,45),al=al*u1,pad_x=30,pad_y=12)
        else:
            u2=GS._spring(dt_s)
            SA.draw_img(cv,s.im_stk,W/2,1055+bob,scale=u2*(1.0+0.02*math.cos(dt*3.4)),rot_deg=2.0,al=al)
            CS.draw_pill_label(cv,"60 SATS / LAUNCH ✅",W/2,1255+bob*0.4,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*u2,pad_x=30,pad_y=12)

class OrbitLatencyChartFX(gt.Actor):
    """Beat 3 (L04-L05): Open-Map 36,000 km vs 550 km Orbit Comparison (ZERO Bar Chart, ZERO Blue-Circle 'EARTH' Box!):
    - Stage 1 (L04): High red dashed geostationary arc over North America + Real Satellite Fairing Stack Photo + Giant 56px Red Pill Badge '600ms LAG ❌'!
    - Stage 2 (L05): Fast emerald low-Earth-orbit laser stream right across North America + Single Centered 410x265 Real Starlink Satellite Train Photo (`starlink_train_real.jpg`) + Giant 56px Emerald Pill Badge '25ms (24x FASTER) ✅'!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l05,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","orbit_bars"); s.t_l05=t_l05; s.fo=fo
        s.im_geo=CS.archival_sticker("starlink_fairing_stack.jpg", 410, 265, circle=False, rim_px=9)
        s.im_leo=CS.archival_sticker("starlink_train_real.jpg", 410, 265, circle=False, rim_px=9)
        s.f_hdr=GS._font("Fredoka",700,56)
        s.geo_arc=_catmull([(-115.0,46.0),(-98.0,50.5),(-82.0,50.5),(-65.0,46.0)], n_seg=8)
        s.leo_arc=_catmull([(-115.0,34.5),(-98.0,38.5),(-82.0,38.5),(-65.0,34.5)], n_seg=8)
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bob=math.sin(dt*3.1)*5.5
        # High-altitude red dashed GEO arc across the map
        u1=GS._ee(clamp(dt/0.85))
        g_pts=[_sc(view,p) for p in s.geo_arc]
        pa_g=skia.Path(); pa_g.moveTo(*g_pts[0])
        for q in g_pts[1:]: pa_g.lineTo(*q)
        d_p=_st((255,65,55),0.96*al,9.5)
        d_p.setPathEffect(skia.DashPathEffect.Make([24,14],(-dt*45)%38))
        cv.drawPath(pa_g,_st((0,0,0),0.55*al,15.0,4))
        cv.drawPath(pa_g,d_p)

        dt5=t-s.t_l05
        if dt5<=0:
            u_g=GS._spring(dt-0.15)
            SA.draw_img(cv,s.im_geo,W/2,1055+bob,scale=u_g*(1.0+0.02*math.sin(dt*3.5)),rot_deg=-1.8,al=al)
            CS.draw_pill_label(cv,"OLD SATS: 600ms LAG ❌",W/2,1255+bob*0.4,s.f_hdr,(255,255,255),(195,28,32),(255,214,45),al=al*u_g,pad_x=30,pad_y=12)
        else:
            # Stage 2 (L05): Low-Earth-Orbit emerald laser stream + Real Starlink Train in Night Sky Photo!
            u2=GS._ee(clamp(dt5/0.75))
            l_pts=[_sc(view,p) for p in s.leo_arc]
            pa_l=skia.Path(); pa_l.moveTo(*l_pts[0])
            for q in l_pts[1:]: pa_l.lineTo(*q)
            CS.draw_progressive_path(cv,pa_l,u2,col=(45,245,175),core_w=9.5,glow_w=30.0,al=al,show_head=(u2<0.98))
            pm=skia.PathMeasure(pa_l,False); L_l=pm.getLength()
            if L_l>10:
                for p_i in range(4):
                    ph_p=((dt*1.15)+p_i*0.25)%1.0
                    if ph_p<=u2:
                        pt=pm.getPosTan(float(L_l*ph_p))
                        if pt:
                            pos,_=pt
                            cv.drawCircle(float(pos.x()),float(pos.y()),14,PR.P((45,245,175),0.95*al,blur=4))
                            cv.drawCircle(float(pos.x()),float(pos.y()),7.0,PR.P((255,255,255),al))
            u_l=GS._spring(dt5)
            SA.draw_img(cv,s.im_leo,W/2,1055+bob,scale=u_l*(1.0+0.02*math.cos(dt*3.5)),rot_deg=1.8,al=al)
            CS.draw_pill_label(cv,"25ms (24x FASTER) ✅",W/2,1255+bob*0.4,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*u_l,pad_x=30,pad_y=12)

class GlobalLaserGridFX(gt.Actor):
    """Beat 4 (L06-L08 Trans-Atlantic Curved Geodesic Orbital Laser Arcs + Real Maritime Ship & Boeing 787 Photos):
    - ZERO flat blue circle grid and ZERO 2D clip-art ship/plane!
    - Draws 3 smooth Catmull-Rom geodesic orbital arcs across the North Atlantic with racing laser packets + Single Centered 410x265 Real Photos (`starlink_train_real.jpg`, `cargo_ship_real.jpg`, `boeing787_real.jpg`) + Giant 56px Pill Badges!"""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_l07,t_l08,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","laser_grid"); s.t_l07=t_l07; s.t_l08=t_l08; s.fo=fo
        s.im_tr=CS.archival_sticker("starlink_train_real.jpg", 410, 265, circle=False, rim_px=9)
        s.im_sh=CS.archival_sticker("cargo_ship_real.jpg", 410, 265, circle=False, rim_px=9)
        s.im_pl=CS.archival_sticker("boeing787_real.jpg", 410, 265, circle=False, rim_px=9)
        s.f_hdr=GS._font("Fredoka",700,56)
        s.arcs=[
            _catmull([(-76.0,44.5),(-58.0,51.5),(-38.0,54.5),(-18.0,53.5),(-4.0,51.5)], n_seg=8),
            _catmull([(-74.0,40.7),(-56.0,46.8),(-36.0,49.5),(-16.0,49.8),(-2.0,48.5)], n_seg=8),
            _catmull([(-72.0,35.5),(-54.0,41.2),(-34.0,44.0),(-15.0,44.2),(-5.0,42.5)], n_seg=8),
        ]
        s.wide_pts=[(-76.0, 38.0), (-6.0, 48.0)]
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_a=GS._ee(clamp(dt/1.25))
        cols=[(60,235,255),(255,214,45),(45,245,175)]
        for idx,arc_pts in enumerate(s.arcs):
            pts=[_sc(view,p) for p in arc_pts]
            pa=skia.Path(); pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            col_c=cols[idx]
            CS.draw_progressive_path(cv,pa,u_a,col=col_c,core_w=7.5 if idx==1 else 5.5,glow_w=26.0 if idx==1 else 18.0,al=0.92*al,show_head=(u_a<0.98))
            pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
            if L_p>10:
                for p_i in range(3):
                    ph_l=((dt*0.85)+p_i*0.33+idx*0.18)%1.0
                    if ph_l<=u_a:
                        pt=pm.getPosTan(float(L_p*ph_l))
                        if pt:
                            pos,_=pt
                            cv.drawCircle(float(pos.x()),float(pos.y()),13 if idx==1 else 10,PR.P(col_c,0.92*al,blur=4))
                            cv.drawCircle(float(pos.x()),float(pos.y()),6.5 if idx==1 else 5.0,PR.P((255,255,255),al))

        bob=math.sin(dt*3.1)*5.5
        dt7=t-s.t_l07
        dt8=t-s.t_l08
        if dt7<=0:
            u6=GS._spring(dt-0.15)
            SA.draw_img(cv,s.im_tr,W/2,1055+bob,scale=u6,rot_deg=-1.8,al=al)
            CS.draw_pill_label(cv,"7,000 SATS GRID ✅",W/2,1255+bob*0.4,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*u6,pad_x=30,pad_y=12)
        elif dt8<=0:
            u7=GS._spring(dt7)
            SA.draw_img(cv,s.im_sh,W/2,1055+bob,scale=u7,rot_deg=1.8,al=al)
            CS.draw_pill_label(cv,"SPACE LASER MESH ✅",W/2,1255+bob*0.4,s.f_hdr,(255,214,45),(10,18,34),(255,214,45),al=al*u7,pad_x=30,pad_y=12)
        else:
            u8=GS._spring(dt8)
            SA.draw_img(cv,s.im_pl,W/2,1055+bob,scale=u8,rot_deg=-1.8,al=al)
            CS.draw_pill_label(cv,"OCEAN & FLIGHT WIFI ✅",W/2,1255+bob*0.4,s.f_hdr,(80,245,255),(10,20,38),(60,235,255),al=al*u8,pad_x=30,pad_y=12)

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
A.append(CS.ProgressivePerimeterFX(a("L02",0.30),b("L02",0.05),[REDM_RING],col=GRN,fill_a=0.18,core=6.0,glow=20,trace_dur=0.50,tag="p_redm"))
A.append(FX.HeroFocus(on("L02",5),b("L02",0.05),[REDM_RING],dim=0.12,ring=True,closed=True,col=GRN,tag="redm_hero"))
A.append(GM.CountryLabel(on("L02",7,0.04),b("L02",-0.05),"Redmond, Washington",("scr",0.50,0.24),cap=0.028,tilt=-4.0,stagger=0.03,word=("L02",7),beat_end=b("L02"),
                         arrow=dict(to=REDMOND,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(RedmondFactoryFX(on("L02",3),b("L02",0.05),on("L02",9),REDMOND,tag="redmond_fx"))

# --- Beat 2 (L03 Cape Canaveral, Florida Falcon 9 Launch): Steady `8.8->8.1 km` hold on `cape15_hr` (ZERO yellow rectangle!)
A.append(ShorelineGlowFX(a("L03",1.25),b("L03",0.05),[CAPE_COAST_CURVE],[YEL],tag="p_cape"))
A.append(FX.HeroFocus(on("L03",1),b("L03",0.05),[CAPE_COAST_CURVE],dim=0.10,ring=True,closed=False,col=YEL,tag="cape_hero"))
A.append(GM.CountryLabel(on("L03",3,0.04),b("L03",-0.05),"Cape Canaveral",("scr",0.44,0.24),cap=0.028,tilt=-4.0,stagger=0.03,word=("L03",3),beat_end=b("L03"),
                         arrow=dict(to=CAPE,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(CapeLaunchFX(on("L03",4),b("L03",0.05),on("L03",8),CAPE,tag="cape_fx"))

# --- Beat 3 (L04-L05 36,000 km vs 550 km Orbit Comparison on Open Map):
A.append(GM.BigNum(on("L04",4),w("L04",8,-0.1),"36,000 km",NUM,160,col=(255,110,95),word=("L04",4),beat_end=w("L04",8)))
A.append(GM.BigNum(on("L05",6),w("L05",10,-0.1),"550 km",NUM,170,col=GRN,word=("L05",6),beat_end=w("L05",10)))
A.append(OrbitLatencyChartFX(a("L04",0.25),b("L05",0.85),a("L05",0.0),tag="orbit_bars"))

# --- Beat 4 (L06-L08 Trans-Atlantic Curved Geodesic Laser Grid): Steady hold keeping North America & Europe in frame!
A.append(GlobalLaserGridFX(a("L06",0.65),b("L08",0.08),a("L07",0.0),a("L08",0.0),tag="laser_grid"))
A.append(GM.BigNum(on("L07",7),b("L07",-0.05),"200 Gbps",NUM,165,col=CYAN,word=("L07",7),beat_end=b("L07")))

# --- L09 Payoff & Seamless Loop Return to Washington State Regional View (U0)
A.append(FX.HeroFocus(w("L09",9,-0.06),w("L09",12,0.15),[REDM_RING,CAPE_COAST_CURVE],dim=0.12,ring=True,closed=False,col=GRN,tag="payoff"))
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
    ("cape15_hr",660000,760000,0.08)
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
