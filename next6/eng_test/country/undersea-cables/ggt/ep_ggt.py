"""undersea-cables — GGT Clean 85%-Open-Map, Steady Hold & Living Choreography Build v12.2 (2026-10-27 KST), ~58.5 s, Track 1: Global Bottleneck + Map.
Upgraded with Curved Bathymetric Channel Routing (Catmull-Rom Splines) for Bab el-Mandeb & Strait of Hormuz:
1. ZERO cables crossing dry land:
   - Bab el-Mandeb (`L05-L08`): 17 color-coded subsea fiber cables follow the real curved deep-water shipping channel between Yemen (Perim Island / Ras Menheli) and Djibouti, with coastal jaw boundary highlights and a high-contrast 29 km laser caliper!
   - Cargo Ship Anchor Cut (`L07-L08`): M/V Rubymar cargo vessel drags a glowing orange-red seabed furrow across the curved cable bundle, snapping 4 cables (`Seacom · AAE-1 · EIG · TGN`) with electric fault sparks, shockwave rings, and dark blinking downstream segments!
   - Strait of Hormuz (`L09`): Subsea cables (`FALCON · GBI · EPEG · POI`) and LNG/oil tanker lanes curve naturally around Oman's Musandam Peninsula through the deep-water channel with a 39 km laser caliper between Iran and Musandam!
   - Wide Dual-Strait Payoff (`L10`): Twin pulsing danger reticles + curved Europe-to-Asia subsea trunk lines + clean callout badges (`Bab el-Mandeb · 29 km` & `Strait of Hormuz · 39 km`)."""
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
for n in ("HeroFocus","DistLine","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","SatelliteVsFiberFX","RedSeaFunnelFX","BabCableBundleFX","AnchorCutFX","HormuzBundleFX","DualStraitPayoffFX"):
    K.ROLL_SHAPES.add(n)

TRACK="geo"
COUNTRY="YEM"
DIRECT_OPEN=True
LENGTH_WHY="58s @GeoGlobeTales unhurried narrative pacing: camera holds each destination steadily until explanation finishes before gliding on"
OPENING_STYLE=dict(
    flag="opens on the Red Sea and Arabian Peninsula (3,600 km) with Yemen highlighted and glowing subsea trunk lines snaking from the Mediterranean through the Red Sea to Bab el-Mandeb",
    focus="pulsing crimson target reticle on the 29 km Bab el-Mandeb Strait between Yemen and Djibouti",
    camera="opens over the Red Sea / Arabian Peninsula (3,600 km frame, 44.5E 20.5N) and widens to the Europe-Asia subsea corridor"
)
TLK=dict(gaps={"L01":0.45,"L02":0.45,"L03":0.65,"L04":0.75,"L05":0.65,"L06":0.65,"L07":0.35,"L08":1.05,"L09":0.85},default_gap=0.40,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & curved bathymetric geometry
BABEL=(43.33,12.61)                # Bab el-Mandeb deep channel center
BABEL_W=(43.245,12.535)            # Djibouti Ras Siyyan shore
BABEL_E=(43.475,12.670)            # Yemen Ras Menheli shore (hav = 29.1 km -> 29 km!)
PERIM_PT=(43.415,12.655)           # Perim (Mayyun) Island in the strait
YEMEN_PT=(43.465,12.710)           # Yemen coastal jaw anchor
SUEZ=(32.55,29.97)                 # Suez / Egypt cable entry
RED_SEA_MID=(38.50,20.50)          # Red Sea center
HORMUZ=(56.35,26.58)               # Strait of Hormuz deep water channel center
HORMUZ_N=(56.340,26.765)           # Iranian Larak/Qeshm shore
HORMUZ_S=(56.365,26.415)           # Oman Musandam Quoin tip (hav = 39.0 km -> 39 km!)

# Coastal pinch-jaw polygons on both sides of Bab el-Mandeb & Strait of Hormuz (keeps water channel 100% open!)
BABEL_JAW_W=[(43.19,12.60),(43.26,12.55),(43.32,12.43),(43.21,12.40),(43.19,12.60)]
BABEL_JAW_E=[(43.40,12.78),(43.51,12.75),(43.52,12.60),(43.45,12.63),(43.40,12.78)]
BABEL_RINGS=[BABEL_JAW_W, BABEL_JAW_E]
HORMUZ_JAW_N=[(56.18,26.83),(56.46,26.83),(56.43,26.72),(56.22,26.71),(56.18,26.83)]
HORMUZ_JAW_S=[(56.26,26.38),(56.38,26.41),(56.47,26.32),(56.45,26.18),(56.25,26.18),(56.26,26.38)]
HORMUZ_RINGS=[HORMUZ_JAW_N, HORMUZ_JAW_S]

# Smooth Catmull-Rom spline builder for curved subsea cables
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

# Bab el-Mandeb curved deep-water channel spine (strictly in sea between Djibouti and Perim/Yemen!)
BABEL_CHANNEL_SPINE=[
    (43.16, 12.92),
    (43.22, 12.79),
    (43.28, 12.67),
    (43.33, 12.57),
    (43.40, 12.46),
    (43.51, 12.36),
]

# Strait of Hormuz curved deep-water horseshoe spine around Musandam Peninsula (zero land crossing!)
HORMUZ_CHANNEL_SPINE=[
    (56.01, 26.31),
    (56.11, 26.47),
    (56.24, 26.59),
    (56.39, 26.62),
    (56.53, 26.53),
    (56.64, 26.36),
    (56.71, 26.18),
]

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))

def km(k,lat=20.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Inter-Region Glides!)
U0=V(44.5,20.5,3600.0)
SEGS=[
    (0.0,1.40,V(43.8,18.5,3100.0),"drift"),                         # L01 regional hook over Red Sea & Bab el-Mandeb
    (1.40,a("L02",0.20),V(42.0,21.0,4750.0),"move"),                # Smooth widen to Europe-Middle East-Indian Ocean view
    (a("L02",0.20),b("L03",0.10),V(42.5,20.5,4450.0),"drift"),      # L02-L03 STEADY hold (4,750 -> 4,450 km, ratio=1.07)!
    (b("L03",0.10),a("L04",0.45),V(39.6,21.5,3950.0),"move"),       # Smooth glide to Egypt + Red Sea + Yemen corridor
    (a("L04",0.45),b("L04",0.05),V(39.6,21.2,3820.0),"drift"),      # L04 STEADY hold on Egypt & Red Sea (ratio=1.03)!
    (b("L04",0.05),a("L05",0.95),V(43.35,12.63,36.0),"move"),       # Smooth 1.70s dive into Bab el-Mandeb Strait (babel13_hr)
    (a("L05",0.95),b("L05",0.10),V(43.35,12.63,33.5),"drift"),      # L05 STEADY hold on Bab el-Mandeb (36.0 -> 33.5 km, ratio=1.07)!
    (b("L05",0.10),b("L06",0.10),V(43.35,12.63,31.2),"drift"),      # L06 STEADY hold for 17 curved cables + Google/Meta/AWS (ratio=1.07)!
    (b("L06",0.10),b("L08",0.05),V(43.35,12.63,29.0),"drift"),      # L07-L08 STEADY hold for 2024 ship anchor cable cut (ratio=1.08)!
    (b("L08",0.05),a("L09",0.85),V(56.35,26.55,39.0),("arc",1250)), # Smooth arc across Arabia to Strait of Hormuz (hormuz13_hr full strait view)!
    (a("L09",0.85),b("L09",0.05),V(56.35,26.55,36.2),"drift"),      # L09 STEADY hold on Strait of Hormuz (54.0 -> 50.5 km, ratio=1.07)!
    (b("L09",0.05),w("L10",8,-0.18),V(45.5,20.2,3200.0),"move"),    # Smooth pull-out to wide Middle East dual-strait payoff
    (w("L10",8,-0.18),w("L10",11,0.05),V(45.2,20.3,3100.0),"drift"),# Settled payoff on 'shake the entire global internet'
    (w("L10",11,0.05),TOT-0.08,U0,"move"),
    (TOT-0.08,TOT,U0,"drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 Actors with Continuous Living Motion
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

def _build_offset_curve(view, spine, offset_deg_lon, offset_deg_lat, Pinch_mid=0.55):
    pts=[]
    N=len(spine)
    for i,(lo,la) in enumerate(spine):
        u_mid=1.0 - (1.0-Pinch_mid)*math.sin(math.pi*i/max(1,N-1))
        pts.append((lo+offset_deg_lon*u_mid, la+offset_deg_lat*u_mid))
    fine=_catmull(pts, n_seg=7)
    s_pts=[_sc(view,p) for p in fine]
    pa=skia.Path(); pa.moveTo(float(s_pts[0][0]),float(s_pts[0][1]))
    for qx,qy in s_pts[1:]: pa.lineTo(float(qx),float(qy))
    return pa, s_pts

class DistLine(gt.Actor):
    """High-contrast animated laser caliper with end-brackets, pulsing shore beacons, and distance readout!"""
    z=18; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,sub_lbl="NARROW NECK",fo=0.25,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.sub_lbl=sub_lbl
        s.font=skia.Font(K._tf("Fredoka",700),52); s.txt=f"{s.km:,} km"
        s.f_sub=GS._font("Fredoka",700,24)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=FX._ee(gt.clamp(dt/0.85)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q)
        dx,dy=x1-x0,y1-y0; L=max(1.0,math.hypot(dx,dy)); nx,ny=-dy/L,dx/L
        # Pulsing coastal pinch-point brackets at both shores
        for sx,sy in ((x0,y0),(x1,y1)):
            ph_r=(dt*1.35)%1.0
            cv.drawCircle(sx,sy,14+38*ph_r,_st((255,214,45),0.75*al*(1-ph_r),3.5))
            cv.drawLine(sx-nx*24,sy-ny*24,sx+nx*24,sy+ny*24,_st((0,0,0),0.65*al,11.0,3))
            cv.drawLine(sx-nx*24,sy-ny*24,sx+nx*24,sy+ny*24,_st((255,255,255),0.98*al,6.0))
            cv.drawCircle(sx,sy,8,PR.P((255,65,50),al))
        pa=skia.Path(); pa.moveTo(float(x0),float(y0)); pa.lineTo(float(x1),float(y1))
        CS.draw_progressive_path(cv,pa,u,col=(255,214,45),core_w=6.5,glow_w=22.0,al=al,show_head=(u<0.98))
        for p_i in range(2):
            ph=(dt*1.15+p_i*0.5)%1.0
            if ph<=u:
                cv.drawCircle(x0+dx*ph,y0+dy*ph,9,PR.P((255,255,255),0.95*al))
        if u>0.40:
            k=gt.clamp((u-0.40)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; oy=58*s.side
            GS._cstr(cv,s.txt,mx,my+oy+14,s.font,(255,230,55),al*k,outline_w=11.0)
            if s.sub_lbl:
                GS._cstr(cv,s.sub_lbl,mx,my+oy+46,s.f_sub,(255,255,255),al*k,outline_w=8.0)

class SatelliteVsFiberFX(gt.Actor):
    """Beat 1 (L01-L03):
    - During L01 (`t < t_l02`): Draws glowing subsea trunk lines snaking from Mediterranean -> Suez -> Red Sea -> Bab el-Mandeb -> Indian Ocean so the opening hook is immediately rich!
    - Stage 1 (`L02`): High-contrast `"Global Internet Data Traffic"` comparison bars (`Satellites in Space · < 1%` vs `Subsea Fiber Cables · 99%!`) + live data packets racing down the Red Sea!
    - Stage 2 (`L03`): Real **Armored Subsea Fiber Cable Cross-Section** medallion (`subsea_cable_cross_section.jpg`) + multi-strand glowing trunk lines & repeater nodes pulsing in sequence!"""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l02,t_l03,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","sat_vs_fib"); s.t_l02=t_l02; s.t_l03=t_l03; s.fo=fo
        s.im_cab=CS.archival_sticker("subsea_cable_cross_section.jpg", 195, 195, circle=True, rim_px=8)
        s.f_hdr=GS._font("Fredoka",700,34)
        s.f_bar=GS._font("Fredoka",700,28)
        s.f_sub=GS._font("Fredoka",700,28)
        s.pill_checks=[
            (s.f_bar, "Subsea Fiber Cables · 99%!", 540.0, 56.0),
        ]
        s.trunk=_catmull([
            (29.8, 32.8), (32.55, 29.97), (35.4, 26.3), (38.5, 20.5),
            (41.3, 15.6), (43.33, 12.61), (47.5, 12.4), (54.5, 14.2)
        ], n_seg=6)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        # Always draw glowing subsea trunk corridor along Red Sea
        u_tr=GS._ee(clamp(dt/1.35))
        for lane,col_l,w_c in ((-1,(40,210,255),3.5),(0,(255,214,45),5.5),(1,(80,245,255),3.5)):
            pts=[_sc(view,(lo+lane*0.28,la+lane*0.12)) for lo,la in s.trunk]
            pa=skia.Path(); pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            CS.draw_progressive_path(cv,pa,u_tr,col=col_l,core_w=w_c,glow_w=w_c*3.2,al=0.88*al,show_head=(lane==0 and u_tr<0.98))
            pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
            if L_p>10:
                for p_i in range(3):
                    ph_p=((dt*0.55)+p_i*0.33+abs(lane)*0.15)%1.0
                    if ph_p<=u_tr:
                        pt=pm.getPosTan(float(L_p*ph_p))
                        if pt:
                            pos,_=pt
                            cv.drawCircle(float(pos.x()),float(pos.y()),11,PR.P(col_l,0.85*al,blur=4))
                            cv.drawCircle(float(pos.x()),float(pos.y()),5.5,PR.P((255,255,255),al))

        dt2=t-s.t_l02
        if dt2<=0: return
        cx,cy=W/2,920.0
        u_hdr=GS._spring(dt2)
        GS._cstr(cv,"Global Internet Data Traffic",cx,cy-125,s.f_hdr,(255,214,40),al*u_hdr,outline_w=9.0)

        x_start=cx-310.0
        # Bar 1: Satellites < 1%
        u_b1=GS._ee(clamp((dt2-0.12)/0.48))
        if u_b1>0.02:
            ry1=cy-58.0+math.sin(dt*3.0)*2.5
            rc1=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x_start,ry1-25,68.0*u_b1,50.0),25,25)
            cv.drawRRect(rc1,PR.P((0,0,0),0.60*al,blur=8))
            cv.drawRRect(rc1,_st((255,255,255),al,5.5))
            cv.drawRRect(rc1,PR.P((225,45,42),al))
            if u_b1>0.5:
                GS._lstr(cv,"Satellites in Space · < 1%",x_start+88,ry1+10,s.f_bar,(255,145,135),al,outline_w=8.0)

        # Bar 2: Subsea Fiber 99%
        u_b2=GS._ee(clamp((dt2-0.58)/0.62))
        if u_b2>0.02:
            ry2=cy+18.0+math.cos(dt*3.0)*2.5
            w2=max(60.0,540.0*u_b2)
            rc2=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x_start,ry2-26,w2,52.0),26,26)
            cv.drawRRect(rc2,PR.P((0,0,0),0.60*al,blur=9))
            cv.drawRRect(rc2,_st((255,255,255),al,6.0))
            cv.drawRRect(rc2,PR.P((18,185,238),al))
            if u_b2>0.65:
                GS._lstr(cv,"Subsea Fiber Cables · 99%!",x_start+32,ry2+10,s.f_bar,(255,255,255),al,outline_w=6.0)

        # Stage 2 (L03): Real Armored Subsea Fiber Cross-Section Medallion
        dt3=t-s.t_l03
        if dt3>0:
            u_med=GS._spring(dt3-0.18)
            if u_med>0.02:
                bob=math.sin(dt*3.1)*6.5
                SA.draw_img(cv,s.im_cab,cx,cy+175+bob,scale=u_med*(1.0+0.025*math.sin(dt*3.6)),rot_deg=math.cos(dt*2.2)*2.5,al=al)
                GS._cstr(cv,"Garden-Hose-Thin Armored Fiber",cx,cy+305+bob*0.4,s.f_sub,(80,235,255),al*u_med,outline_w=9.0)

class RedSeaFunnelFX(gt.Actor):
    """Beat 2 (L04): 7 Europe-to-Asia curved subsea trunk lines (`AAE-1 · SMW-5 · EIG · Seacom`) funneling through Suez and down the Red Sea trench to Bab el-Mandeb!"""
    z=14; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","funnel"); s.fo=fo
        s.spine=[
            (28.5,33.8),(31.2,31.5),(32.55,29.97),(34.2,27.6),
            (36.8,23.8),(38.8,20.2),(41.2,16.0),(43.33,12.61),(46.2,12.1)
        ]
        s.wide_pts=[(32.55,29.97),(38.5,20.5),(43.33,12.61)]
        s.f_tag=GS._font("Fredoka",700,22)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=GS._ee(clamp(dt/2.25))
        cols=[(40,220,255),(80,245,255),(255,214,45),(35,235,175),(255,165,45),(80,245,255),(40,220,255)]
        for idx_l,lane in enumerate((-3,-2,-1,0,1,2,3)):
            pts=[]
            for idx,(lo,la) in enumerate(s.spine):
                spread=0.42 if idx in (0,8) else (0.06 if idx in (2,7) else 0.22)
                pts.append((lo+lane*spread,la+lane*spread*0.25))
            fine=_catmull(pts, n_seg=5)
            s_pts=[_sc(view,p) for p in fine]
            pa=skia.Path(); pa.moveTo(*s_pts[0])
            for q in s_pts[1:]: pa.lineTo(*q)
            col_l=cols[idx_l]
            CS.draw_progressive_path(cv,pa,u,col=col_l,core_w=4.2 if lane==0 else 3.0,glow_w=13.0,al=0.92*al,show_head=(lane==0 and u<0.98))
            pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
            if L_p>10:
                ph=(dt*0.78+idx_l*0.14)%1.0
                if ph<=u:
                    pt=pm.getPosTan(float(L_p*ph))
                    if pt:
                        pos,_=pt
                        cv.drawCircle(float(pos.x()),float(pos.y()),12,PR.P(col_l,0.9*al,blur=4))
                        cv.drawCircle(float(pos.x()),float(pos.y()),6,PR.P((255,255,255),al))

class BabCableBundleFX(gt.Actor):
    """Beat 3 (L05-L06 Bab el-Mandeb 17 Curved Subsea Cables):
    - Routes 17 distinct color-coded glowing fiber trunk lines organically along the curved deep-water shipping channel of Bab el-Mandeb (ZERO land crossing!).
    - Highlights Perim Island & coastal pinch jaws, trunk callout pills (`AAE-1 · SMW-5 · Seacom · EIG`), and sequentially pops official **Google**, **Meta**, and **AWS** logo cards with leader lines to the cables!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 235)
    def __init__(s,t0,t1,t_l06,t_g,t_m,t_a,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","bundle17"); s.at=at; s.fo=fo
        s.t_l06=t_l06; s.t_g=t_g; s.t_m=t_m; s.t_a=t_a
        s.im_g=CS.logo_card_sticker("google_logo.png", w=205, h=74, pad=10, rim_px=5)
        s.im_m=CS.logo_card_sticker("meta_logo.png", w=205, h=74, pad=10, rim_px=5)
        s.im_a=CS.logo_card_sticker("aws_logo.png", w=185, h=74, pad=10, rim_px=5)
        s.f_sub=GS._font("Fredoka",700,30)
        s.f_tag=GS._font("Fredoka",700,21)
    def screen_px(s,view,t): return 410.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        # During L05, show 5 pilot trunk lines curving through the channel; at L06, fan out all 17 distinct fiber trunks!
        dt6=t-s.t_l06
        n_cables=17 if dt6>-0.15 else 5
        u_c=GS._ee(clamp((dt6+0.15)/1.05)) if dt6>-0.15 else GS._ee(clamp(dt/0.95))
        palette=[(45,225,255),(85,245,255),(255,214,45),(35,235,175),(255,155,45)]
        mid_anchors=[]
        for idx in range(n_cables):
            frac=(idx-(n_cables-1)/2.0)/max(1.0,(n_cables-1)/2.0)  # [-1.0 .. +1.0], stays within +-0.052 deg inside water channel!
            off_lon=frac*0.048
            off_lat=frac*0.018
            pa,s_pts=_build_offset_curve(view, BABEL_CHANNEL_SPINE, off_lon, off_lat, Pinch_mid=0.52)
            col_c=palette[idx%len(palette)]
            is_hero=(idx in (3,8,13))
            cw=4.2 if is_hero else 2.4
            gw=13.0 if is_hero else 7.0
            CS.draw_progressive_path(cv,pa,u_c,col=col_c,core_w=cw,glow_w=gw,al=(0.95 if is_hero else 0.78)*al,show_head=False)
            mid_anchors.append(s_pts[len(s_pts)//2])
            # Bi-directional high-speed optical data packets
            pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
            if L_p>10 and (idx%2==0 or is_hero):
                ph=((dt*1.35)+idx*0.09)%1.0
                if ph<=u_c:
                    pt=pm.getPosTan(float(L_p*ph))
                    if pt:
                        pos,_=pt
                        cv.drawCircle(float(pos.x()),float(pos.y()),8.5 if is_hero else 6.0,PR.P(col_c,0.9*al,blur=3))
                        cv.drawCircle(float(pos.x()),float(pos.y()),4.2 if is_hero else 3.0,PR.P((255,255,255),al))

        # Perim Island & Djibouti shore callout tags during L05-L06
        px_per,py_per=_sc(view,PERIM_PT)
        cv.drawCircle(px_per,py_per,7,PR.P((255,214,45),al))
        GS._lstr(cv,"Perim Is.",px_per+14,py_per+6,s.f_tag,(255,235,140),0.92*al,outline_w=6.0)

        if dt6>0:
            # Draw named cable trunk micro-badges along the curved channel
            for lbl_txt,pt_geo,col_b in (("AAE-1",(43.20,12.82),(45,225,255)),("SMW-5",(43.26,12.71),(255,214,45)),("Seacom",(43.39,12.48),(35,235,175))):
                tx,ty=_sc(view,pt_geo)
                GS._cstr(cv,lbl_txt,tx-48,ty,s.f_tag,col_b,0.92*al*GS._spring(dt6-0.2),outline_w=6.5)

            cx,cy=W/2,by+s.callout_offset[1]
            logos=[
                (s.t_g, s.im_g, cx-245, cy, mid_anchors[min(3,len(mid_anchors)-1)], (60,235,255)),
                (s.t_m, s.im_m, cx,     cy, mid_anchors[len(mid_anchors)//2],       (255,214,45)),
                (s.t_a, s.im_a, cx+245, cy, mid_anchors[max(0,len(mid_anchors)-4)], (35,235,175)),
            ]
            for idx,(t_on,im_l,lx,ly,anc_pt,l_col) in enumerate(logos):
                u_l=GS._spring(t-t_on)
                if u_l>0.02:
                    bob=math.sin(dt*3.1+idx)*5.5
                    # Leader line from logo card to its fiber trunk in the strait
                    cv.drawLine(lx,ly-34+bob,anc_pt[0],anc_pt[1],_st(l_col,0.68*al*u_l,3.2))
                    cv.drawCircle(anc_pt[0],anc_pt[1],7*u_l,PR.P(l_col,al))
                    SA.draw_img(cv,im_l,lx,ly+bob,scale=0.95*u_l*(1.0+0.025*math.sin(dt*3.6+idx)),rot_deg=math.cos(dt*2.2+idx)*2.0,al=al)
            GS._cstr(cv,"17 Europe–Asia Subsea Fiber Trunks",cx,cy+92,s.f_sub,(80,235,255),al*GS._spring(dt6-0.15),outline_w=9.0)

class AnchorCutFX(gt.Actor):
    """Beat 4 (L07-L08 2024 Red Sea Cargo Ship Dragging Anchor & 4 Cables Cut):
    - Stage 1 (`L07`): Stricken cargo ship (`ship.png`) + real **Heavy Steel Anchor Chain** medallion (`ship_anchor_real.jpg`) drags a glowing orange-red seabed scar across the curved 17-cable bundle!
    - Stage 2 (`L08`): As the anchor slices across the curved channel, **4 specific cables (`Seacom · AAE-1 · EIG · TGN`) violently snap** with crimson shockwave rings, electric fault sparks at each break point, dark/blinking downstream segments, and **`"4 CABLES CUT!"`** stamp!"""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 235)
    def __init__(s,t0,t1,t_cut,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","anchor_cut"); s.at=at; s.t_cut=t_cut; s.fo=fo
        s.im_sh=CS.hf_img("ship")
        s.im_an=CS.archival_sticker("ship_anchor_real.jpg", 185, 185, circle=True, rim_px=8)
        s.f_sub=GS._font("Fredoka",700,29)
        s.f_hud=GS._font("Fredoka",700,22)
    def screen_px(s,view,t): return 400.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        is_cut=(t>=s.t_cut)
        dt_c=max(0.0,t-s.t_cut)

        # Draw 11 representative curved cables in the strait; central 4 snap apart at t_cut!
        n_cab=11
        cut_pts=[]
        for idx in range(n_cab):
            frac=(idx-(n_cab-1)/2.0)/((n_cab-1)/2.0)
            pa,s_pts=_build_offset_curve(view, BABEL_CHANNEL_SPINE, frac*0.046, frac*0.017, Pinch_mid=0.52)
            pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
            severed=is_cut and (idx in (3,4,5,6))
            if not severed:
                col_c=(255,180,45) if (is_cut and idx in (2,7)) else ((255,214,45) if idx==5 else (55,230,255))
                cv.drawPath(pa,_st((0,0,0),0.5*al,6.5,3))
                cv.drawPath(pa,_st(col_c,0.85*al,3.2))
                ph=((dt*1.25)+idx*0.11)%1.0
                pt=pm.getPosTan(float(L_p*ph))
                if pt:
                    pos,_=pt
                    cv.drawCircle(float(pos.x()),float(pos.y()),5.5,PR.P((255,255,255),al))
            else:
                # Cable snapped at mid-channel! Upstream glows red, gap opens in middle, downstream blinks dark crimson
                gap_u=0.055*clamp(dt_c/0.45)
                seg1=skia.Path(); seg2=skia.Path()
                pm.getSegment(0.0, float(L_p*(0.48-gap_u)), seg1, True)
                pm.getSegment(float(L_p*(0.52+gap_u)), float(L_p), seg2, True)
                cv.drawPath(seg1,_st((255,55,45),0.95*al,4.2))
                blink=0.25+0.55*(0.5+0.5*math.sin(dt_c*14.0+idx))
                d_p=_st((255,45,42),blink*al,3.8)
                d_p.setPathEffect(skia.DashPathEffect.Make([10,10],0))
                cv.drawPath(seg2,d_p)
                pt_c=pm.getPosTan(float(L_p*0.50))
                if pt_c:
                    pos_c,_=pt_c
                    cut_pts.append((float(pos_c.x()),float(pos_c.y())))

        # Seabed dragging steel anchor furrow slicing across the channel
        u_drag=GS._ee(clamp(dt/1.95))
        drag_geo=[(43.22,12.56),(43.29,12.59),(43.36,12.63),(43.42,12.66)]
        d_pts=[_sc(view,p) for p in _catmull(drag_geo,n_seg=6)]
        pa_d=skia.Path(); pa_d.moveTo(*d_pts[0])
        for q in d_pts[1:]: pa_d.lineTo(*q)
        # Seabed trench shadow + orange-red scar
        CS.draw_progressive_path(cv,pa_d,u_drag,col=(255,85,35),core_w=7.0,glow_w=24.0,al=al,show_head=True)
        pm_d=skia.PathMeasure(pa_d,False); L_d=pm_d.getLength()
        pt_sh=pm_d.getPosTan(float(L_d*u_drag))
        if pt_sh and s.im_sh is not None:
            pos_s,_=pt_sh
            sh_x,sh_y=float(pos_s.x()),float(pos_s.y())+math.sin(dt*3.5)*5.0
            # Anchor chain line from ship bow to seabed scar
            cv.drawLine(sh_x-18,sh_y-10,sh_x-55,sh_y+18,_st((255,214,45),0.9*al,4.0))
            SA.draw_img(cv,s.im_sh,sh_x,sh_y-32,scale=0.23,rot_deg=14.0+math.sin(dt*2.8)*3.5,al=al)

        cx,cy=W/2,by+s.callout_offset[1]
        u_an=GS._spring(dt-0.25)
        if u_an>0.02:
            bob=math.sin(dt*3.1)*6.0
            SA.draw_img(cv,s.im_an,cx-150,cy+bob,scale=u_an*(1.0+0.025*math.sin(dt*3.6)),rot_deg=math.cos(dt*2.3)*2.5,al=al)
            GS._cstr(cv,"Dragging Steel Anchor",cx-150,cy+118+bob*0.4,s.f_sub,(255,214,40),al*u_an,outline_w=9.0)

        # Stage 2 (L08): Electric fault sparks on severed cables + expanding shockwaves + stamp
        if is_cut:
            for (fx,fy) in cut_pts:
                cv.drawCircle(fx,fy,16,PR.P((255,60,40),0.85*al,blur=6))
                cv.drawCircle(fx,fy,7,PR.P((255,255,200),al))
                for k_s in range(4):
                    ang=dt_c*9.0+k_s*1.57
                    cv.drawLine(fx,fy,fx+math.cos(ang)*22,fy+math.sin(ang)*22,_st((255,230,80),0.9*al,3.0))
            for i in range(2):
                ph=(dt_c*1.25+i*0.5)%1.0
                cv.drawCircle(bx,by,24+155*ph,_st((255,45,42),0.85*al*(1-ph),5.5))
            u_st=GS._spring(dt_c)
            CFX.draw_stamp(cv,cx+145,cy-10,"4 CABLES CUT!",col=(235,38,38),al=al*u_st,tilt=-5.0+math.sin(dt*3.2)*1.8,w=268*u_st,h=58*u_st,sz=26)
            GS._cstr(cv,"Seacom · AAE-1 · EIG · TGN",cx+145,cy+48,s.f_hud,(255,140,130),al*u_st,outline_w=7.5)

class HormuzBundleFX(gt.Actor):
    """Beat 5 (L09 Strait of Hormuz):
    - Routes 7 subsea fiber cables (`FALCON · GBI · EPEG · POI`) along the real curved inverted-V deep-water channel around Oman's Musandam Peninsula (ZERO lines crossing dry land!).
    - Shows rotating sniper target reticle + Iran & Oman coastal labels!"""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","hormuz_fx"); s.at=at; s.fo=fo
        s.f_tag=GS._font("Fredoka",700,24)
        s.f_sub=GS._font("Fredoka",700,28)
    def screen_px(s,view,t): return 390.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        u_c=GS._ee(clamp(dt/1.20))
        palette=[(45,225,255),(85,245,255),(255,214,45),(35,235,175),(255,214,45),(85,245,255),(45,225,255)]
        for idx,lane in enumerate((-3,-2,-1,0,1,2,3)):
            pa,_=_build_offset_curve(view, HORMUZ_CHANNEL_SPINE, lane*0.012, lane*0.022, Pinch_mid=0.60)
            col_c=palette[idx]
            is_mid=(lane==0)
            CS.draw_progressive_path(cv,pa,u_c,col=col_c,core_w=4.5 if is_mid else 3.0,glow_w=15.0 if is_mid else 9.0,al=0.92*al,show_head=(is_mid and u_c<0.98))
            pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
            if L_p>10:
                for p_i in range(2):
                    ph=((dt*1.15)+p_i*0.5+abs(lane)*0.12)%1.0
                    if ph<=u_c:
                        pt=pm.getPosTan(float(L_p*ph))
                        if pt:
                            pos,_=pt
                            cv.drawCircle(float(pos.x()),float(pos.y()),9 if is_mid else 6.5,PR.P(col_c,0.9*al,blur=4))
                            cv.drawCircle(float(pos.x()),float(pos.y()),4.5 if is_mid else 3.2,PR.P((255,255,255),al))

        # Shore callouts for Iran (North) and Oman Musandam (South)
        ix,iy=_sc(view,(56.25,26.86))
        ox,oy=_sc(view,(56.34,26.26))
        GS._cstr(cv,"IRAN",ix,iy,s.f_tag,(255,214,45),0.92*al*GS._spring(dt-0.2),outline_w=7.5)
        GS._cstr(cv,"OMAN (Musandam)",ox,oy,s.f_tag,(255,214,45),0.92*al*GS._spring(dt-0.3),outline_w=7.5)
        GS._cstr(cv,"Gulf Fiber Bundle · FALCON & GBI",W/2,1155+math.sin(dt*3.0)*4.0,s.f_sub,(80,235,255),al*GS._spring(dt-0.25),outline_w=9.0)
        CS.draw_sniper_reticle(cv,bx,by,r=88.0*GS._spring(dt)*(1.0+0.05*math.sin(dt*4.0)),al=al,col=(255,48,42),rot_deg=dt*48.0)

class DualStraitPayoffFX(gt.Actor):
    """L10 Wide Middle East Dual-Chokepoint Payoff:
    Connects both Red Sea (Bab el-Mandeb 29 km) and Persian Gulf (Strait of Hormuz 39 km) subsea corridors with synchronized twin sniper reticles and callout badges!"""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=False
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","dual_payoff"); s.fo=fo
        s.f_tag=GS._font("Fredoka",700,26)
        s.red_spine=_catmull([(32.55,29.97),(35.5,26.2),(38.5,20.5),(41.2,15.8),(43.33,12.61),(48.0,12.5),(56.0,14.5)],n_seg=5)
        s.gul_spine=_catmull([(48.5,29.0),(51.5,27.5),(54.2,26.3),(56.35,26.58),(58.5,24.5),(62.0,22.0)],n_seg=5)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=GS._ee(clamp(dt/0.95))
        for sp,col_s in ((s.red_spine,(60,235,255)),(s.gul_spine,(255,214,45))):
            pts=[_sc(view,p) for p in sp]
            pa=skia.Path(); pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            CS.draw_progressive_path(cv,pa,u,col=col_s,core_w=4.5,glow_w=16.0,al=0.9*al,show_head=False)
        bx1,by1=_sc(view,BABEL)
        bx2,by2=_sc(view,HORMUZ)
        CS.draw_sniper_reticle(cv,bx1,by1,r=56.0*u,al=al,col=(255,48,42),rot_deg=dt*45.0)
        CS.draw_sniper_reticle(cv,bx2,by2,r=56.0*u,al=al,col=(255,48,42),rot_deg=-dt*45.0)
        GS._cstr(cv,"Bab el-Mandeb · 29 km",clamp(bx1-40,190,W-190),by1+86,s.f_tag,(255,214,45),al*u,outline_w=8.0)
        GS._cstr(cv,"Strait of Hormuz · 39 km",clamp(bx2+20,190,W-190),by2-68,s.f_tag,(60,235,255),al*u,outline_w=8.0)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(60,235,255)
NUM=("scr",0.5,0.255)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.12,col=(255,188,52),fi=0.01,fo=0.01,tag="clarity"))

# --- L01 Opening Regional Context + Beat 1 (L02-L03 Space <1% vs 500,000 Miles Subsea Fiber):
A.append(GS.StateFillFX(0.0,a("L02",0.35),["YEM"],col=RED,fill_a=0.45,core=6.0,glow=22,stagger=0.0,tag="open_yem"))
A.append(GM.CountryLabel(-1.0,1.40,"RED SEA",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=RED_SEA_MID,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(K.OpenRing(on("L01",10),b("L01",0.1),BABEL,r=82,col=RED,w=8))
A.append(FX.HeroFocus(0.0,a("L02",0.35),BABEL_RINGS,dim=0.0,ring=False,closed=True,col=RED,core=3.0,glow=12,tag="hook"))
A.append(SatelliteVsFiberFX(a("L02",0.20),b("L03",0.10),a("L02",0.20),a("L03",0.0),tag="sat_vs_fib"))
A.append(GM.BigNum(on("L03",1),w("L03",6,-0.1),"500,000 mi",NUM,160,col=CYAN,word=("L03",1),beat_end=w("L03",6)))

# --- Beat 2 (L04 Europe-to-Asia Red Sea Funnel): Steady hold
A.append(GS.StateFillFX(a("L04",0.45),b("L04",0.10),["EGY","YEM"],col=ORG,fill_a=0.45,core=6.0,glow=22,stagger=0.20,tag="sf_redsea"))
A.append(RedSeaFunnelFX(a("L04",0.45),b("L04",0.10),tag="funnel"))
A.append(GM.CountryLabel(on("L04",8,0.04),b("L04",-0.05),"Egypt",("scr",0.32,0.24),cap=0.026,tilt=-4.0,stagger=0.03,word=("L04",8),beat_end=b("L04"),
                         arrow=dict(to=SUEZ,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(GM.CountryLabel(on("L04",11,0.04),b("L04",-0.05),"Red Sea",("scr",0.68,0.34),cap=0.026,tilt=-4.0,stagger=0.03,word=("L04",11),beat_end=b("L04"),
                         arrow=dict(to=RED_SEA_MID,off=(0,-18),bend=0.25,w=5,head=18)))

# --- Beat 3 (L05-L06 29 km Bab el-Mandeb Strait & 17 Curved Cables Owned by Google, Meta, Amazon): Steady hold on `babel13_hr`
A.append(CS.ProgressivePerimeterFX(a("L05",0.95),b("L08",0.05),BABEL_RINGS,col=YEL,fill_a=0.26,core=6.0,glow=20,trace_dur=0.55,tag="p_babel"))
A.append(FX.HeroFocus(on("L05",3),b("L08",0.10),BABEL_RINGS,dim=0.14,ring=True,closed=True,col=RED,tag="babel_hero"))
A.append(DistLine(on("L05",3),b("L05",0.10),BABEL_W,BABEL_E,sub_lbl="NARROW STRAIT NECK",side=-1,tag="d_29km"))
A.append(GM.CountryLabel(on("L05",5,0.04),b("L05",-0.05),"Bab el-Mandeb",("scr",0.34,0.23),cap=0.026,tilt=-4.0,stagger=0.03,word=("L05",5),beat_end=b("L05"),
                         arrow=dict(to=BABEL,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(GM.CountryLabel(on("L05",10,0.04),b("L05",-0.05),"Yemen",("scr",0.73,0.32),cap=0.026,tilt=-4.0,stagger=0.03,word=("L05",10),beat_end=b("L05"),
                         arrow=dict(to=YEMEN_PT,off=(0,-18),bend=0.22,w=5,head=18)))
A.append(GM.BigNum(on("L06",4),w("L06",8,-0.1),"17 CABLES",NUM,160,col=CYAN,word=("L06",4),beat_end=w("L06",8)))
A.append(BabCableBundleFX(a("L06",0.05),b("L06",0.10),a("L06",0.0),on("L06",8),on("L06",9),on("L06",11),BABEL,tag="bundle17"))

# --- Beat 4 (L07-L08 2024 Cargo Ship Anchor Severing 4 Curved Cables): Steady hold on `babel13_hr`
A.append(GM.BigNum(on("L07",1),w("L07",6,-0.1),"2024",NUM,175,col=YEL,word=("L07",1),beat_end=w("L07",6)))
A.append(AnchorCutFX(on("L07",2),b("L08",0.10),a("L08",0.0),BABEL,tag="anchor_cut"))

# --- Beat 5 (L09 39 km Strait of Hormuz Curved Channel): Steady hold on `hormuz13_hr`
A.append(CS.ProgressivePerimeterFX(a("L09",0.85),b("L09",0.05),HORMUZ_RINGS,col=YEL,fill_a=0.26,core=6.0,glow=20,trace_dur=0.55,tag="p_hormuz"))
A.append(FX.HeroFocus(on("L09",5),b("L09",0.10),HORMUZ_RINGS,dim=0.14,ring=True,closed=True,col=RED,tag="hormuz_hero"))
A.append(HormuzBundleFX(a("L09",0.85),b("L09",0.05),HORMUZ,tag="hormuz_fx"))
A.append(DistLine(a("L09",0.85),on("L09",5,-0.08),HORMUZ_N,HORMUZ_S,sub_lbl="39 KM CHOKELINE",fo=0.05,side=1,tag="d_39km"))
A.append(GM.CountryLabel(on("L09",5,0.04),b("L09",-0.05),"Strait of Hormuz",("scr",0.34,0.22),cap=0.026,tilt=-4.0,stagger=0.03,word=("L09",5),beat_end=b("L09"),
                         arrow=dict(to=(56.24,26.60),off=(0,-18),bend=-0.22,w=5,head=18)))

# --- L10 Payoff & Seamless Loop Return to Red Sea Regional View (U0)
A.append(DualStraitPayoffFX(0.0,a("L02",0.20),tag="open_corridor"))
A.append(DualStraitPayoffFX(a("L10",0.15),w("L10",11,0.05),tag="dual_payoff"))
A.append(FX.HeroFocus(w("L10",8,-0.06),w("L10",11,0.15),BABEL_RINGS+HORMUZ_RINGS,dim=0.16,ring=True,closed=True,col=RED,tag="payoff"))
A.append(GS.StateFillFX(w("L10",11,0.05),TOT+1.0,["YEM"],col=RED,fill_a=0.45,core=6.0,glow=22,stagger=0.0,tag="loop_yem"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"RED SEA",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=RED_SEA_MID,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(w("L10",11,0.05),TOT+0.5,BABEL_RINGS,dim=0.0,ring=False,closed=True,col=RED,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","region / strait / country names on their spoken word (rule K)"),
    ("BigNum","number","99% share, 500,000 mi length, 17 cables count, and 2024 year shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"SatelliteVsFiberFX","L03":"SatelliteVsFiberFX","L04":"RedSeaFunnelFX",
    "L05":"Bab el-Mandeb","L06":"BabCableBundleFX","L07":"AnchorCutFX","L08":"AnchorCutFX",
    "L09":"Strait of Hormuz","L10":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(strait|bottleneck|Hormuz)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L10",word=8,tag="payoff")
PLACES=["Red Sea","Bab el-Mandeb","Yemen","Strait of Hormuz","Egypt"]
HISTORY={}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why does 99% of","global internet traffic","squeeze through one","Middle East strait?"],
    "L02":["Most people think","internet lives in space,","but satellites carry","less than 1%."],
    "L03":["Instead, 500,000 miles","of thin fiber cables","cross the ocean floor."],
    "L04":["To link Europe and Asia,","cables thread through","Egypt and the Red Sea,"],
    "L05":["squeezing through the","29 km Bab el-Mandeb","Strait beside Yemen."],
    "L06":["Inside this bottleneck,","17 cables owned by","Google, Meta & Amazon","lie side by side."],
    "L07":["In 2024, one sinking","cargo ship dragged its","anchor on the seabed,"],
    "L08":["severing multiple cables","and slowing data","across two continents."],
    "L09":["Eastward in the 39 km","Strait of Hormuz,","another fiber bundle","faces the same risk."],
    "L10":["One dragging anchor","in one narrow strait","can shake the entire","global internet."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","mideast6":"arid desert brightness over Arabian Peninsula","redsea8_hr":"arid desert sand reflectance along Red Sea","hormuz8_hr":"arid desert reflectance around Persian Gulf"}
COVER_OK={
    "mideast6":"wide continental frames over world4",
    "redsea8_hr":"Red Sea regional bridge frames",
    "hormuz8_hr":"Persian Gulf regional bridge frames",
    "babel12_hr":"non-Bab el-Mandeb frames",
    "babel13_hr":"non-Bab el-Mandeb close frames",
    "hormuz11_hr":"non-Hormuz frames",
    "hormuz13_hr":"non-Hormuz close frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("mideast6",2000,3000,0.08),
    ("redsea8_hr",18000,26000,0.20),
    ("hormuz8_hr",18000,26000,0.20),
    ("babel12_hr",150000,175000,0.08),
    ("babel13_hr",178000,205000,0.08),
    ("hormuz11_hr",135000,152000,0.08),
    ("hormuz13_hr",155000,178000,0.08)
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("undersea-cables",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=24,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L10",8),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["99% INTERNET","1 TINY STRAIT"],hero="BabCableBundleFX + HeroFocus on the 29 km Bab el-Mandeb Strait",t=None,view=(43.35,12.63,32.0),label="Bab el-Mandeb",
           why="title: Why 99% of Global Internet Squeezes Through One Tiny Strait")
if __name__=="__main__": run(ep)
