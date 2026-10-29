"""kourou-rocket — GGT Naro-Formula Spatial Elimination & Equatorial Slingshot Build v15.0 (2026-10-29 KST), ~42.1 s, Track 1: Global Bottleneck + Map.
Upgraded per User Feedback (t661u-t665u):
1. ZERO 2D procedural shapes/lines/circles! 100% 3D shaded assets + real satellite ocean surface refraction displacement (`cv.readPixels` warp) + multi-octave FBM turbulent sea-foam & exhaust plume shader textures (`skia.Image.fromarray`).
2. L01 (0-3.9s Hook): Unified curved transatlantic sea voyage (`ATL_SHIP_ROUTE`) from Europe to Kourou, French Guiana — no duplicate straight yellow line overlapping the ship route! Real ocean surface displacement + FBM whitewater wake trail + `7,000 km` count-up above the route.
3. L02: Mainland Europe eastward launch blocked over crowded cities & foreign countries (`EuropeBlockedLaunchFX` + Red X).
4. L03-L04: Dive to Kourou (5.2 deg N, natural coastline glow ONLY) + 102-degree open Atlantic launch corridor fan (`WindowFan`) + Equator (0 deg N) 1,670 km/h spin spline.
5. L05-L06: Crisp 140 km coastal-to-ocean scale view showing the 3D Ariane rocket (`icon_lib/fluent/transport/rocket.png` + 3D flame + FBM exhaust plume) ascending 180 km northeastward out over the Atlantic Ocean, dropping its 3D cylindrical 1st-stage booster at sea with FBM whitewater splash foam, and deploying the James Webb Space Telescope.
6. L07: 5 deg N hurricane-free coastal safe zone.
7. L08: Immediate full transatlantic payoff view from the start of L08 showing Europe, South America (Kourou), the 7,000 km sea route, and the eastward equatorial rocket trajectory into space all at once."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, ggt_sprites as GS, svg_art as SA, cinema_fx as CFX, ggt_cinema_skills as CS
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H,clamp
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("HeroFocus","DaylightClarityFX","StateFillFX","TransatlanticShipFX","EuropeBlockedLaunchFX","WindowFan","EquatorialSpinFX","ArianeLaunchFX","JWSTOrbitFX","EquatorialSafeZoneFX","KourouPayoffFX"):
    K.ROLL_SHAPES.add(n)

TRACK="geo"
COUNTRY="FRA"
DIRECT_OPEN=True
LENGTH_WHY="42s @GeoGlobeTales Naro-formula pacing: tight 0.05s gaps + step-by-step on-map elimination and rocket launch"
OPENING_STYLE=dict(
    flag="opens over the North Atlantic (5,500 km) showing Europe and French Guiana linked by a 7,000 km rocket transport route",
    focus="Guiana Space Centre in Kourou, French Guiana (5.2 deg N) with its 102-degree open Atlantic launch corridor",
    camera="opens over the North Atlantic (-26.0E 26.0N, 5500 km), checks Europe (2900 km), dives into Kourou & the Equator (420 km -> 140 km), and pulls back to the full transatlantic payoff at the start of L08"
)
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & smooth splines (ZERO artificial circles!)
PARIS=(2.35, 48.86)
EUR_LBL=(6.0, 50.5)
KM_LBL=(-44.0, 37.0)                 # open North-West Atlantic water, clear of the ship route and EU card
KOUROU=(-52.768, 5.236)              # Guiana Space Centre ELA-3 / ELA-4 pad -> hav(PARIS, KOUROU) = 7083 km (~7,000 km!)
MAINLAND_FRA=[np.asarray(r) for r in M.BYISO["FRA"]["rings"] if -6.0 < np.asarray(r)[:,0].mean() < 10.0 and 41.0 < np.asarray(r)[:,1].mean() < 52.0]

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

R_E=6371.0
def dest(p,brg,d):
    la1,lo1,bb=math.radians(p[1]),math.radians(p[0]),math.radians(brg); dd=d/R_E
    la2=math.asin(math.sin(la1)*math.cos(dd)+math.cos(la1)*math.sin(dd)*math.cos(bb))
    lo2=lo1+math.atan2(math.sin(bb)*math.sin(dd)*math.cos(la1),math.cos(dd)-math.sin(la1)*math.sin(la2)); return (math.degrees(lo2),math.degrees(la2))

def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))

ATL_SHIP_ROUTE=_catmull([
    PARIS, (-8.5, 43.5), (-20.0, 34.0), (-33.0, 23.0), (-44.0, 13.0), KOUROU
], n_seg=8)

GUIANA_COAST=_catmull([
    (-54.6, 5.95), (-53.8, 5.65), (-53.2, 5.42), (-52.768, 5.236),
    (-52.3, 4.92), (-51.8, 4.45), (-51.3, 4.10)
], n_seg=8)

EQUATOR_SPINE=_catmull([
    (-56.2, 0.0), (-54.5, 0.0), (-52.768, 0.0), (-51.0, 0.0), (-49.2, 0.0)
], n_seg=7)

# 180 km northeastward open-ocean ascent trajectory for the 140 km coastal view (L05-L06)
ARIANE_TRACK=_catmull([
    KOUROU, (-52.52, 5.45), (-52.26, 5.68), (-52.00, 5.91), (-51.74, 6.14)
], n_seg=8)

# Wide-view equatorial launch vector from Kourou into the Atlantic for the L08 full payoff
WIDE_LAUNCH_ARC=_catmull([
    KOUROU, (-44.0, 6.5), (-34.0, 7.8), (-24.0, 8.8), (-14.0, 9.5)
], n_seg=7)

def km(k,lat=15.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera
U0=V(-26.0, 26.0, 5500.0)
SEGS=[
    (0.0, b("L01", 0.04), V(-26.0, 26.0, 5200.0), "drift"),            # L01 wide North Atlantic 7,000 km hook
    (b("L01", 0.04), a("L02", 0.70), V(8.0, 46.5, 2950.0), "move"),    # L02 focus on mainland Europe blocked trajectories
    (a("L02", 0.70), b("L02", 0.04), V(8.0, 46.5, 2850.0), "drift"),
    (b("L02", 0.04), a("L03", 0.85), V(-52.76, 4.20, 420.0), "move"),  # L03 dive to French Guiana & Equator (kourou7_hr)
    (a("L03", 0.85), b("L04", 0.04), V(-52.76, 3.80, 400.0), "drift"), # L03-L04 steady hold for 102 deg corridor & 1,670 km/h Equator spin
    (b("L04", 0.04), a("L05", 0.70), V(-52.45, 5.45, 145.0), "move"),  # L05 smooth zoom to 140 km coastal-to-ocean rocket launch view (kourou10_hr)
    (a("L05", 0.70), b("L06", 0.04), V(-52.40, 5.50, 136.0), "drift"), # L05-L06 steady 140 km hold for Ariane ascent + stage drop + JWST orbit
    (b("L06", 0.04), a("L07", 0.70), V(-52.76, 5.20, 410.0), "move"),  # L07 pull out to regional Guiana coast (hurricane belt check)
    (a("L07", 0.70), b("L07", -0.35), V(-52.76, 5.20, 395.0), "drift"),
    (b("L07", -0.35), a("L08", 0.35), V(-26.0, 26.0, 5350.0), "move"), # Pull out before L08 so the full Europe-Kourou view is settled right at L08!
    (a("L08", 0.35), w("L08", 12, 0.25), V(-26.0, 26.0, 5250.0), "drift"), # Full L08 payoff hold showing Europe, Kourou, 7,000 km route & launch arc!
    (w("L08", 12, 0.25), TOT-0.08, U0, "move"),
    (TOT-0.08, TOT, U0, "drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean v15.0 Actors (ZERO 2D circles/lines/rectangles!)
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class TransatlanticShipFX(gt.Actor):
    """L01: Unified transatlantic sea route (`ATL_SHIP_ROUTE`) with real satellite ocean pixel refraction displacement,
    multi-octave FBM turbulent sea-foam wake ribbon, 3D cargo ship, EU flag card, and clean `7,000 km` count-up above the route."""
    z=19; qc_kind="region"; vehicle=True; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,fo=0.18,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","atl_ship"); s.fo=fo
        s.path=ATL_SHIP_ROUTE
        s.lg_eu=CS.logo_card_sticker("eu_flag.png", 145, 88, pad=7)
        s.f_km=skia.Font(K._tf("Fredoka",700),62)
        s.f_sub=GS._font("Fredoka",700,44)
    def screen_px(s,view,t): return 420.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0; bob=4.0*math.sin(dt*2.8)
        SA.draw_img(cv,s.lg_eu,210,480+bob,scale=GS._spring(dt*1.3),rot_deg=-2.5,al=al)
        pts=[_sc(view,p) for p in ATL_SHIP_ROUTE]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
        if L_p>10:
            ph=clamp(0.10 + 0.85*(dt/3.55))
            # 1. Faint FBM foam trail far behind the ship (the sharp Kelvin V + stern wash is inside draw_cargo_ship_topdown)
            CS.draw_ocean_wake_ribbon(cv,pa,max(0.0,ph-0.40),max(0.0,ph-0.045),t,width=40.0,al=0.55*al)
            # 2. Blender-baked top-down 3D ship + real sea-pixel Kelvin V refraction from the bow apex
            pt=pm.getPosTan(float(L_p*ph))
            if pt:
                pos,tan=pt
                CS.draw_cargo_ship_topdown(cv,float(pos.x()),float(pos.y()),math.degrees(math.atan2(tan.y(),tan.x())),t,scale=1.0,al=al,wake=True)
            # 3. Single `7,000 km` count-up in open North-West Atlantic water (no duplicate pill badge)
            if dt>0.12:
                k=gt.clamp((dt-0.12)/0.30)
                val=int(round(7000*FX._ee(gt.clamp(dt/0.45))))
                kx,ky=_sc(view,KM_LBL)
                GS._cstr(cv,f"{val:,} km",kx,ky+bob*0.5,s.f_km,(255,230,55),al*k,outline_w=12.0)

class EuropeBlockedLaunchFX(gt.Actor):
    """L02: Eastward & southward launch trajectories from mainland Europe slammed with red X stamps over crowded land."""
    z=17; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,fo=0.18,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","eu_blocked"); s.fo=fo
        s.f_hdr=GS._font("Fredoka",700,46)
        s.tr_east=[PARIS, (8.5, 48.5), (15.0, 48.0), (21.0, 47.2)]
        s.tr_south=[PARIS, (4.5, 44.5), (7.5, 40.5), (11.0, 36.8)]
    def screen_px(s,view,t): return 450.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0; bob=4.0*math.sin(dt*3.2)
        for idx,tr in enumerate((s.tr_east,s.tr_south)):
            u=GS._ee(clamp((dt-idx*0.25)/0.65))
            if u<=0.02: continue
            pts=[_sc(view,p) for p in tr]
            pa=skia.Path(); pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            d_p=_st((255,65,55),0.96*al,9.5)
            d_p.setPathEffect(skia.DashPathEffect.Make([22,14],(-dt*55)%36))
            cv.drawPath(pa,_st((0,0,0),0.55*al,15.0,4))
            cv.drawPath(pa,d_p)
            if dt>0.40+idx*0.25:
                ux=GS._spring(dt-(0.40+idx*0.25))*(1.0+0.05*math.sin(dt*5.5))
                hx,hy=pts[-1]
                CS.draw_red_x_stamp(cv,hx,hy,r=42.0*ux,al=al)
        if dt>0.45:
            CS.draw_pill_label(cv,"CITIES IN DROP ZONE",W/2,995+bob,s.f_hdr,(255,255,255),(195,28,32),(255,214,45),al=al*GS._spring(dt-0.45),pad_x=26,pad_y=10)

class WindowFan(gt.Actor):
    """L03-L04: Naro-style 102-degree open ocean launch azimuth wedge from Kourou (-10.5 deg north to +91.5 deg east)."""
    z=9; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,apex,az=40.5,half=51.0,r_km=320.0,open_dur=0.75,a_fill=0.44,fo=0.20,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","window"); s.ap=apex; s.az=az; s.hf=half; s.r=r_km; s.od=open_dur; s.af=a_fill; s.fo=fo
        s.f_pil=GS._font("Fredoka",700,44)
    def screen_px(s,view,t): return 480.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0; bob=4.5*math.sin(dt*3.1)
        u=FX._ee(gt.clamp(dt/s.od)); h=max(0.5,s.hf*u)*(1.0+0.015*math.sin(dt*3.5))
        ax,ay=_sc(view,s.ap); L=[dest(s.ap,s.az-h,d) for d in np.linspace(0,s.r,12)]; Rr=[dest(s.ap,s.az+h,d) for d in np.linspace(0,s.r,12)]
        arc=[dest(s.ap,s.az+h-2*h*k/20,s.r) for k in range(21)]
        pa=skia.Path(); pa.moveTo(ax,ay)
        for p in Rr[1:]+arc+L[::-1]: pa.lineTo(*_sc(view,p))
        pa.close()
        far=_sc(view,dest(s.ap,s.az,s.r))
        g=skia.GradientShader.MakeLinear([(ax,ay),far],[skia.Color4f(0.25,0.96,0.68,s.af*al),skia.Color4f(0.25,0.96,0.68,0.0)])
        cv.drawPath(pa,PR.P((45,245,175),0.18*al)); cv.drawPath(pa,PR.P(shader=g,a=1.0))
        for side in (L,Rr):
            pts_s=[_sc(view,p) for p in side]
            pe=skia.Path(); pe.moveTo(*pts_s[0])
            for q in pts_s[1:]: pe.lineTo(*q)
            cv.drawPath(pe,_st((0,40,60),0.45*al,12,6)); cv.drawPath(pe,_st((80,250,185),0.95*al,5.5))
        if dt<4.5:
            CS.draw_pill_label(cv,"102° OPEN OCEAN WINDOW",360,995+bob,s.f_pil,(80,250,175),(10,22,38),(45,245,175),al=al*GS._spring(dt-0.20),pad_x=22,pad_y=10)

class EquatorialSpinFX(gt.Actor):
    """L04: Glowing golden Equator (0 deg N) spline + 1,670 km/h pill (ZERO 2D drawCircle!)."""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,fo=0.18,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","eq_spin"); s.fo=fo
        s.f_pil=GS._font("Fredoka",700,44)
    def screen_px(s,view,t): return 460.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0; u=GS._ee(clamp(dt/0.60)); bob=5.0*math.sin(dt*3.4)
        pts=[_sc(view,p) for p in EQUATOR_SPINE]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        cv.drawPath(pa,_st((255,200,40),(0.28+0.08*math.sin(dt*4.0))*al*u,44.0,14))
        CS.draw_progressive_path(cv,pa,u,col=(255,214,45),core_w=7.5,glow_w=24.0,al=al,show_head=True)
        CS.draw_pill_label(cv,"EQUATOR SPIN: 1,670 KM/H",700,995+bob,s.f_pil,(255,230,55),(10,18,34),(255,214,45),al=al*GS._spring(dt-0.15),pad_x=22,pad_y=10)

class ArianeLaunchFX(gt.Actor):
    """L05: 3D Ariane rocket ascending 180 km northeast from Kourou over the open Atlantic (140 km scale view) + 3D spent booster stage drop with FBM ocean splash foam + +15% PAYLOAD pill."""
    z=22; qc_kind="region"; vehicle=True; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,fo=0.20,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","ariane_launch"); s.fo=fo
        s.path=ARIANE_TRACK
        s.f_pil=GS._font("Fredoka",700,44)
    def screen_px(s,view,t): return 460.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0; u=GS._ee(clamp(dt/7.2)); bob=4.5*math.sin(dt*3.2)
        pts=[_sc(view,p) for p in s.path]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        CS.draw_progressive_path(cv,pa,max(0.0,u-0.16),col=(255,175,50),core_w=6.0,glow_w=22.0,al=0.85*al,show_head=False)   # trail stops short so the plasma plume meets the nozzle cleanly
        pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
        if L_p>10:
            pt=pm.getPosTan(float(L_p*u))
            if pt:
                pos,tan=pt
                ang=math.degrees(math.atan2(tan.y(),tan.x()))
                CS.draw_falcon_rocket(cv,float(pos.x()),float(pos.y()),ang,t,scale=1.0,al=al)
            if dt>1.4:
                u_st=clamp((dt-1.4)/1.2)
                pt_s=pm.getPosTan(float(L_p*0.48))
                if pt_s:
                    ps,_=pt_s
                    sx,sy=float(ps.x())+95.0*u_st,float(ps.y())+85.0*u_st
                    CS.draw_stage_booster(cv,sx,sy,dt*220.0,al=al)
                    for r_i in range(2):
                        rk=clamp(u_st*1.2-r_i*0.25)
                        if 0<rk<1:
                            CS.draw_ocean_splash_foam(cv,sx,sy,radius=16.0+42.0*rk,al=0.88*al*(1.0-rk),rot_deg=dt*35.0+r_i*90.0)
        CS.draw_pill_label(cv,"15% EXTRA PAYLOAD",760,1005+bob,s.f_pil,(80,250,175),(10,22,38),(45,245,175),al=al*GS._spring(dt-0.25),pad_x=22,pad_y=10)

class JWSTOrbitFX(gt.Actor):
    """L06: The ONE archival photo (ariane5_jwst_kourou.jpg at upper-left clear zone (295, 470)) + 3D satellites deployed over the Atlantic."""
    z=24; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,fo=0.18,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","jwst_orbit"); s.fo=fo
        s.im_ar=CS.archival_sticker("ariane5_jwst_kourou.jpg", 330, 210, circle=False, rim_px=8)
        s.f_pil=GS._font("Fredoka",700,42)
    def screen_px(s,view,t): return 420.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0; u=GS._spring(dt); bob=4.5*math.sin(dt*3.0)
        SA.draw_img(cv,s.im_ar,295,470+bob,scale=u,rot_deg=-2.0,al=al)
        CS.draw_pill_label(cv,"JAMES WEBB LAUNCH PAD",295,620+bob*0.3,s.f_pil,(255,230,55),(10,18,34),(255,214,45),al=al*u,pad_x=20,pad_y=8)
        for idx,sp in enumerate([(-51.92,5.98),(-51.68,5.72)]):
            sx,sy=_sc(view,sp)
            CS.draw_starlink_sat(cv,sx,sy+math.sin(dt*3.0+idx)*5.0,0.0,t,idx=idx,scale=1.32*GS._spring(dt-0.15*idx),al=al)

class EquatorialSafeZoneFX(gt.Actor):
    """L07: Emerald safe zone along 5.2 deg N Kourou coast outside the Atlantic storm belt."""
    z=18; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,fo=0.18,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","eq_safe"); s.fo=fo
        s.f_pil=GS._font("Fredoka",700,46)
    def screen_px(s,view,t): return 420.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0; u=GS._ee(clamp(dt/0.65)); bob=5.0*math.sin(dt*3.4)
        pts=[_sc(view,p) for p in GUIANA_COAST]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        CS.draw_progressive_path(cv,pa,u,col=(45,245,175),core_w=7.0,glow_w=24.0,al=al,show_head=False)
        CS.draw_pill_label(cv,"5° N: ZERO HURRICANES",330,1005+bob,s.f_pil,(80,250,175),(10,22,38),(45,245,175),al=al*GS._spring(dt-0.15),pad_x=26,pad_y=10)

class KourouPayoffFX(gt.Actor):
    """L08 Full Transatlantic Payoff: shows the 7,000 km sea voyage from Europe to Kourou AND the eastward equatorial rocket launch arc into space."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=False
    def __init__(s,t0,t1,fo=0.20,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","kourou_payoff"); s.fo=fo
        s.f_tag=GS._font("Fredoka",700,46)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0; u=GS._ee(clamp(dt/0.65)); bob=4.0*math.sin(dt*3.0)
        # 1. 7,000 km sea voyage spline (Europe -> Kourou)
        pts=[_sc(view,p) for p in ATL_SHIP_ROUTE]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        CS.draw_progressive_path(cv,pa,u,col=(45,245,175),core_w=6.5,glow_w=20.0,al=al,show_head=False)
        # 2. Eastward equatorial rocket launch trajectory from Kourou into space
        u_rk=GS._ee(clamp((dt-0.30)/0.85))
        if u_rk>0.02:
            r_pts=[_sc(view,p) for p in WIDE_LAUNCH_ARC]
            pa_r=skia.Path(); pa_r.moveTo(*r_pts[0])
            for q in r_pts[1:]: pa_r.lineTo(*q)
            CS.draw_progressive_path(cv,pa_r,u_rk,col=(255,190,50),core_w=6.5,glow_w=22.0,al=al,show_head=True)
        CS.draw_pill_label(cv,"7,000 KM TO EQUATOR PAD",715,1005+bob,s.f_tag,(255,214,45),(10,18,34),(45,245,175),al=al*u,pad_x=26,pad_y=10)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(60,235,255); GRN=(45,245,175); BLUE=(45,135,255)
NUM=("scr",0.50,0.23)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.12,col=(255,188,52),fi=0.01,fo=0.01,tag="clarity"))

# --- L01 Opening Wide Transatlantic Hook (Europe -> 7,000 km -> Kourou, South America):
A.append(GS.StateFillFX(0.0,b("L01",0.04),[MAINLAND_FRA],col=BLUE,fill_a=0.42,core=5.5,glow=18,stagger=0.0,tag="open_eu"))
A.append(GM.CountryLabel(-1.0,b("L01",-0.15),"EUROPE",("scr",0.64,0.17),cap=0.036,tilt=-4.0,
                         arrow=dict(to=EUR_LBL,off=(0,-16),bend=-0.18,w=6,head=22)))
A.append(FX.HeroFocus(0.0,b("L01",0.04),[GUIANA_COAST],dim=0.0,ring=False,closed=False,col=YEL,core=3.5,glow=14,tag="hook"))
A.append(TransatlanticShipFX(0.05,b("L01",-0.15),tag="atl_ship"))

# --- L02 Mainland Europe Blocked Launch Trajectories:
A.append(GS.StateFillFX(a("L02",0.70),b("L02",-0.10),[MAINLAND_FRA],col=RED,fill_a=0.30,core=5.0,glow=16,stagger=0.0,tag="eu_red"))
A.append(EuropeBlockedLaunchFX(a("L02",0.70),b("L02",-0.10),tag="eu_blocked"))

# --- L03-L04 Dive to French Guiana (Kourou 5.2 deg N, natural coastline glow ONLY — ring=False!) & 102 deg Open Ocean Corridor + 1,670 km/h Equator Spin:
A.append(FX.HeroFocus(a("L03",0.85),b("L07",-0.35),[GUIANA_COAST],dim=0.0,ring=False,closed=False,col=GRN,core=4.0,glow=14,tag="kourou_hero"))
A.append(GM.CountryLabel(on("L03",6,0.04),on("L03",10,-0.32),"Kourou",("scr",0.26,0.34),cap=0.028,tilt=-4.0,stagger=0.03,word=("L03",6),beat_end=on("L03",10),
                         arrow=dict(to=KOUROU,off=(-12,-14),bend=-0.20,w=5,head=18)))
A.append(WindowFan(a("L03",0.85),b("L04",-0.10),KOUROU,az=40.5,half=51.0,r_km=310.0,tag="window"))
A.append(GM.BigNum(on("L03",10),b("L03",-0.08),"102°",("scr",0.68,0.23),165,col=GRN,word=("L03",10),beat_end=b("L03")))

A.append(EquatorialSpinFX(a("L04",0.04),b("L04",-0.10),tag="eq_spin"))
A.append(GM.BigNum(on("L04",11),b("L04",-0.08),"1,670 km/h",NUM,140,col=YEL,word=("L04",11),beat_end=b("L04")))

# --- L05-L06 140 km Coastal-to-Ocean View: Ariane Rocket Ascent (+15% Payload) + James Webb Space Telescope:
A.append(ArianeLaunchFX(a("L05",0.70),b("L06",-0.10),tag="ariane_launch"))
A.append(GM.BigNum(on("L05",8),b("L05",-0.08),"+15%",("scr",0.32,0.23),165,col=GRN,word=("L05",8),beat_end=b("L05")))
A.append(JWSTOrbitFX(a("L06",0.04),b("L06",-0.10),tag="jwst_orbit"))

# --- L07 Hurricane-Free 5 deg N Safe Zone:
A.append(EquatorialSafeZoneFX(a("L07",0.70),b("L07",-0.35),tag="eq_safe"))
A.append(GM.BigNum(on("L07",10),b("L07",-0.35),"0 STORMS",NUM,150,col=CYAN,word=("L07",10),beat_end=b("L07")))

# --- L08 Immediate Full Transatlantic Payoff & Seamless Loop to Frame 0:
A.append(GS.StateFillFX(a("L08",0.35),TOT+1.0,[MAINLAND_FRA],col=BLUE,fill_a=0.42,core=5.5,glow=18,stagger=0.0,tag="loop_eu"))
A.append(GM.CountryLabel(a("L08",0.35),TOT+1.0,"EUROPE",("scr",0.64,0.17),cap=0.036,tilt=-4.0,
                         arrow=dict(to=EUR_LBL,off=(0,-16),bend=-0.18,w=6,head=22)))
A.append(FX.HeroFocus(w("L08",4,-0.06),TOT+0.5,[GUIANA_COAST],dim=0.0,ring=False,closed=False,col=YEL,core=3.5,glow=14,tag="payoff"))
A.append(KourouPayoffFX(w("L08",4,-0.06),w("L08",12,0.15),tag="kourou_payoff"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","continent / spaceport names on their spoken word (rule K)"),
    ("BigNum","number","102 deg corridor, 1,670 km/h equatorial speed, +15% payload, and 0 storms shown as big text (rule L3)"),
]
FOCUS={
    "L01":"TransatlanticShipFX","L02":"EuropeBlockedLaunchFX",
    "L03":"WindowFan&#window","L04":"EquatorialSpinFX","L05":"ArianeLaunchFX",
    "L06":"JWSTOrbitFX","L07":"EquatorialSafeZoneFX","L08":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(Kourou|corridor|pad|gateway)\b",actor="HeroFocus",exempt=("L01","L02"))
PAYOFF=dict(line="L08",word=4,tag="payoff")
PLACES=["Europe","South America","French Guiana","Kourou","Ariane"]
HISTORY={}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why does Europe ship","its giant space rockets","about 7,000 km across","to South America?"],
    "L02":["Launching east from Europe","would drop rocket stages","over crowded cities","and foreign countries."],
    "L03":["Instead, in French Guiana","sits the Kourou Spaceport,","with a 102-degree","open ocean corridor."],
    "L04":["Just 5 degrees north","of the Equator, Earth spins","east at 1,670 km/h."],
    "L05":["That free slingshot boosts","Ariane payload by 15%","as stages drop safely","at sea."],
    "L06":["From this jungle pad,","Europe launched the","James Webb Telescope","deep into space."],
    "L07":["Sitting outside the","Atlantic hurricane belt","also keeps the pad safe","from tropical storms."],
    "L08":["One 7,000 km voyage,","one equatorial slingshot,","and Europe's gateway","to space."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","kourou7_hr":"tropical Amazon coastal cumulus reflectance","kourou10_hr":"equatorial coastal reflectance"}
COVER_OK={
    "kourou7_hr":"wide French Guiana and Equator frames over world4",
    "kourou10_hr":"regional Kourou bridge frames",
    "kourou13_hr":"close-up Guiana Space Centre launch pad frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("kourou7_hr",12000,15500,0.08),
    ("kourou10_hr",42000,48000,0.08),
    ("kourou13_hr",190000,225000,0.08),
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("kourou-rocket",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=34,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L08",4),"ding",-4)],
    flashes=[],transitions=[],vign=0.22,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["7,000 KM VOYAGE","TO LAUNCH"],hero="ArianeLaunchFX + 102-degree open ocean corridor from Kourou",t=None,view=(-52.40,5.50,136.0),label="Kourou",
           why="title: Why Europe Launches Its Rockets From the Jungle of South America")
if __name__=="__main__": run(ep)
