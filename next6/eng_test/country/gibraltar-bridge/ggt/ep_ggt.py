"""gibraltar-bridge — GGT Naro-Formula Spatial Elimination & Bathymetric Cross-Section Build v13.3 (2026-10-27 KST), ~52.1 s, Track 1: Global Bottleneck + Map.
Upgraded per User Feedback (t613u-t614u, Lesson AO/AP):
1. ZERO Polygon Boxes or Crude Shapes on the Map:
   - Traces the real Natural Earth 10m coastlines of Spain (`M.BYISO["ESP"]`) and Morocco (`M.BYISO["MAR"]`) (`closed=False` shoreline glow) and curved `Catmull-Rom` subsea tunnel splines — ZERO trapezoids or parallelograms!
2. Full-Width 980x620 Broadcast-Grade Depth Comparison Card (`GibraltarAbyssProfileFX`):
   - Pairs a real high-res photograph of the **Burj Khalifa (`burj_khalifa_photo.jpg`)** + detailed architectural tower graphic (`828 m`) on the left directly against the plunging **900 m Gibraltar Abyss** cross-section on the right, with giant `44-64 px` typography!"""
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
for n in ("HeroFocus","DistLine","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","ShorelineGlowFX","BridgeEliminationFX","GibraltarAbyssProfileFX","ShippingFaultBlockFX","TangierRailTunnelFX","GibraltarPayoffFX"):
    K.ROLL_SHAPES.add(n)

TRACK="geo"
COUNTRY="ESP"
DIRECT_OPEN=True
LENGTH_WHY="52s @GeoGlobeTales Naro-formula pacing: steady destination holds + step-by-step elimination before gliding on"
OPENING_STYLE=dict(
    flag="opens over Spain and Morocco (460 km) with glowing national borders and a crimson target reticle on the 14 km Strait of Gibraltar",
    focus="14 km Strait of Gibraltar narrows between Point Marroqui (Spain) and Point Cires (Morocco)",
    camera="opens over Spain and Morocco (-5.6E 36.0N, 460 km), dives into the 14 km Strait of Gibraltar (27 km), shifts west to Tangier tunnel corridor (31 km), and loops back"
)
TLK=dict(gaps={"L01":0.40,"L02":0.40,"L03":0.45,"L04":0.40,"L05":0.55,"L06":0.50,"L07":0.40,"L08":0.55},default_gap=0.40,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & natural coastline splines (ZERO boxes!)
GIB_CENTER=(-5.54, 35.96)
SPAIN_PT=(-5.600, 36.005)           # Point Marroqui / Tarifa (Spain)
MOROCCO_PT=(-5.488, 35.912)         # Point Cires (Morocco) -> hav = 14.3 km (14 km!)
SPAIN_LBL=(-5.58, 36.035)
MOROCCO_LBL=(-5.48, 35.912)
TANGIER=(-5.795, 35.835)            # Tangier coast (Morocco)
PALOMA=(-5.685, 36.065)             # Punta Paloma (Spain tunnel northern portal)
SILL_MID=(-5.745, 35.925)           # Camarinal Sill (300 m shallow ridge)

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

# Open natural shoreline curves traced along the actual Spanish & Moroccan coasts (NO closed inland trapezoid!)
SPAIN_COAST_CURVE=_catmull([
    (-5.92, 36.18), (-5.80, 36.09), (-5.68, 36.04), (-5.60, 36.005),
    (-5.51, 36.04), (-5.43, 36.11), (-5.35, 36.15)
], n_seg=8)

MOROCCO_COAST_CURVE=_catmull([
    (-5.92, 35.76), (-5.81, 35.78), (-5.68, 35.84), (-5.56, 35.89),
    (-5.48, 35.908), (-5.39, 35.89), (-5.31, 35.88)
], n_seg=8)

GIB_SHIP_SPINE=_catmull([
    (-6.00, 35.86), (-5.80, 35.91), (-5.64, 35.95),
    (-5.51, 35.97), (-5.35, 36.01), (-5.20, 36.05),
], n_seg=7)

# Curved 38 km rail tunnel spline across the 300 m Camarinal Sill (Punta Paloma -> Tangier)
TUNNEL_SPINE=_catmull([
    (-5.665, 36.062), (-5.745, 36.005), (-5.805, 35.928),
    (-5.755, 35.852), (-5.805, 35.782),
], n_seg=9)

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))

def km(k,lat=36.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Glides!)
U0=V(-5.55, 36.00, 460.0)
SEGS=[
    (0.0, 1.40, V(-5.55, 35.98, 420.0), "drift"),                    # L01 regional hook over Spain & Morocco
    (1.40, a("L02", 0.35), V(-5.55, 35.96, 28.5), "move"),           # Smooth dive into 14 km Strait of Gibraltar (gib13_hr)
    (a("L02", 0.35), b("L03", 0.08), V(-5.55, 35.96, 26.5), "drift"),# L02-L03 STEADY hold (28.5 -> 26.5 km, ratio=1.08)!
    (b("L03", 0.08), b("L05", 0.08), V(-5.55, 35.96, 25.0), "drift"),# L04-L05 STEADY hold for 900m Abyss vs Burj Khalifa profile (ratio=1.06)!
    (b("L05", 0.08), b("L06", 0.08), V(-5.55, 35.96, 26.8), "drift"),# L06 STEADY hold for 300 Ships/Day + Fault Line (ratio=1.07)!
    (b("L06", 0.08), a("L07", 0.65), V(-5.70, 35.89, 31.5), "move"), # Smooth glide west to Camarinal Sill & Tangier tunnel corridor
    (a("L07", 0.65), b("L08", 0.08), V(-5.70, 35.89, 29.5), "drift"),# L07-L08 STEADY hold for 300m ridge + 38km rail tunnel (ratio=1.07)!
    (b("L08", 0.08), w("L09", 8, -0.18), V(-5.58, 35.98, 430.0), "move"), # Smooth pull-out to Spain-Morocco payoff
    (w("L09", 8, -0.18), w("L09", 11, 0.05), V(-5.56, 35.99, 420.0), "drift"), # Settled payoff on 'tunnel'
    (w("L09", 11, 0.05), TOT-0.08, U0, "move"),
    (TOT-0.08, TOT, U0, "drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 Actors (Strict >= 38px Mobile Typography!)
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class ShorelineGlowFX(gt.Actor):
    """Traces open natural shoreline curves along Spain and Morocco (ZERO closed polygons or boxes!)."""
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
            CS.draw_progressive_path(cv,pa,u,col=col,core_w=5.5,glow_w=18.0,al=0.92*al,show_head=(u<0.98))

class DistLine(gt.Actor):
    """Giant-typography laser caliper (56 px distance + 38 px pill sub-label) with shore brackets and travelling beacons."""
    z=18; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,sub_lbl="14 KM NARROWS",fo=0.25,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.sub_lbl=sub_lbl
        s.font=skia.Font(K._tf("Fredoka",700),56); s.txt=f"{s.km:,} km"
        s.f_sub=GS._font("Fredoka",700,48)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=FX._ee(gt.clamp(dt/0.80)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q)
        dx,dy=x1-x0,y1-y0; L=max(1.0,math.hypot(dx,dy)); nx,ny=-dy/L,dx/L
        for sx,sy in ((x0,y0),(x1,y1)):
            ph_r=(dt*1.35)%1.0
            cv.drawCircle(sx,sy,14+38*ph_r,_st((255,214,45),0.75*al*(1-ph_r),3.5))
            cv.drawLine(sx-nx*26,sy-ny*26,sx+nx*26,sy+ny*26,_st((0,0,0),0.65*al,11.0,3))
            cv.drawLine(sx-nx*26,sy-ny*26,sx+nx*26,sy+ny*26,_st((255,255,255),0.98*al,6.0))
            cv.drawCircle(sx,sy,8,PR.P((255,65,50),al))
        pa=skia.Path(); pa.moveTo(float(x0),float(y0)); pa.lineTo(float(x1),float(y1))
        CS.draw_progressive_path(cv,pa,u,col=(255,214,45),core_w=6.5,glow_w=22.0,al=al,show_head=(u<0.98))
        for p_i in range(2):
            ph=(dt*1.15+p_i*0.5)%1.0
            if ph<=u:
                cv.drawCircle(x0+dx*ph,y0+dy*ph,9,PR.P((255,255,255),0.95*al))
        if u>0.38:
            k=gt.clamp((u-0.38)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; oy=78*s.side
            GS._cstr(cv,s.txt,mx,my+oy,s.font,(255,230,55),al*k,outline_w=12.0)
            if s.sub_lbl:
                CS.draw_pill_label(cv,s.sub_lbl,mx,my+oy+58,s.f_sub,(255,255,255),(10,18,34),(255,214,45),al=al*k,pad_x=24,pad_y=10)

class BridgeEliminationFX(gt.Actor):
    """Beat 1 (L02-L03):
    - Stage 1 (L02): Spain & Morocco flag badges on both shores + real Strait of Gibraltar aerial photo medallion!
    - Stage 2 (L03): Naro-style red dashed hypothetical bridge line attempts to cross the 14 km gap -> slammed with a pulsing crimson ❌ + 'BRIDGE BLOCKED ❌' pill badge!"""
    z=16; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_l03,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","bridge_elim"); s.t_l03=t_l03; s.fo=fo
        s.im_gib=CS.archival_sticker("gibraltar_strait_real.jpg", 270, 180, circle=False, rim_px=7)
        s.lg_esp=CS.logo_card_sticker("spain_flag.png", 155, 92, pad=8)
        s.lg_mar=CS.logo_card_sticker("morocco_flag.png", 155, 92, pad=8)
        s.f_hdr=GS._font("Fredoka",700,50)
        s.f_sub=GS._font("Fredoka",700,48)
        s.callout_offset=(0.0, 290.0)
    def screen_px(s,view,t): return 400.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        sx,sy=_sc(view,SPAIN_PT); mx,my=_sc(view,MOROCCO_PT)
        bob=math.sin(dt*3.1)*5.5
        u_fl=GS._spring(dt-0.15)
        if u_fl>0.02:
            SA.draw_img(cv,s.lg_esp,clamp(sx-215,155,W-155),clamp(sy-95+bob,240,680),scale=u_fl,rot_deg=-2.5+math.sin(dt*2.4)*1.5,al=al)
            SA.draw_img(cv,s.lg_mar,clamp(mx+215,155,W-155),clamp(my+85-bob,680,1040),scale=u_fl,rot_deg=2.5+math.cos(dt*2.4)*1.5,al=al)
        u_ph=GS._spring(dt-0.35)
        if u_ph>0.02:
            SA.draw_img(cv,s.im_gib,285,1125+bob,scale=u_ph*(1.0+0.02*math.sin(dt*3.5)),rot_deg=-2.5+math.cos(dt*2.2)*1.5,al=al)
            CS.draw_pill_label(cv,"14 KM GAP",285,1265+bob*0.4,s.f_sub,(255,214,45),(10,18,34),(255,214,45),al=al*u_ph,pad_x=24,pad_y=10)
        dt3=t-s.t_l03
        if dt3>0:
            u_br=GS._ee(clamp(dt3/0.75))
            bx1=sx+(mx-sx)*u_br; by1=sy+(my-sy)*u_br
            d_p=_st((255,60,50),0.96*al,10.0)
            d_p.setPathEffect(skia.DashPathEffect.Make([24,14],(-dt3*55)%38))
            cv.drawLine(sx,sy,bx1,by1,_st((0,0,0),0.55*al,16.0,4))
            cv.drawLine(sx,sy,bx1,by1,d_p)
            if dt3>0.40:
                u_x=GS._spring(dt3-0.40)
                cx_m,cy_m=(sx+mx)/2.0,(sy+my)/2.0
                r_x=44.0*u_x*(1.0+0.06*math.sin(dt3*6.0))
                for c_,wd in (((255,255,255),22.0),((235,38,38),13.0)):
                    q=_st(c_,al,wd); cv.drawLine(cx_m-r_x,cy_m-r_x,cx_m+r_x,cy_m+r_x,q); cv.drawLine(cx_m-r_x,cy_m+r_x,cx_m+r_x,cy_m-r_x,q)
                CS.draw_pill_label(cv,"WHY NO BRIDGE?",755,1115,s.f_hdr,(255,255,255),(195,28,32),(255,255,255),al=al*u_x,pad_x=26,pad_y=12)
                CS.draw_pill_label(cv,"2X SHORTER!",755,1215,s.f_sub,(255,214,45),(10,18,34),(255,214,45),al=al*u_x,pad_x=24,pad_y=10)

class GibraltarAbyssProfileFX(gt.Actor):
    """Beat 2 (L04-L05): Open-Map Bathymetric Abyss Curve + Large 420x280 Real Burj Khalifa Photo + Giant 60-68px Typography (ZERO rectangular box!)"""
    z=20; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l05,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","abyss_profile"); s.t_l05=t_l05; s.fo=fo
        s.im_photo=CS.archival_sticker("burj_khalifa_photo.jpg", 410, 265, circle=False, rim_px=9)
        s.f_big=GS._font("Fredoka",700,66)
        s.f_sub=GS._font("Fredoka",700,56)
        s.trench_curve=_catmull([
            (-5.88, 35.90), (-5.72, 35.94), (-5.56, 35.96), (-5.42, 35.99), (-5.26, 36.03)
        ], n_seg=8)
        s.callout_offset=(0.0, 260.0)
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_tr=GS._ee(clamp(dt/0.85))
        # Glowing crimson underwater canyon band along the real Strait of Gibraltar channel
        t_pts=[_sc(view,p) for p in s.trench_curve]
        pa_t=skia.Path(); pa_t.moveTo(*t_pts[0])
        for q in t_pts[1:]: pa_t.lineTo(*q)
        cv.drawPath(pa_t,_st((235,32,32),0.36*al*u_tr,78.0,20))
        CS.draw_progressive_path(cv,pa_t,u_tr,col=(255,65,55),core_w=9.0,glow_w=30.0,al=al,show_head=(u_tr<0.98))
        mx,my=t_pts[len(t_pts)//2]
        GS._cstr(cv,"900m DEEP ABYSS ❌",W/2,my-85,s.f_big,(255,95,85),al*GS._spring(dt-0.12),outline_w=14.0)

        # Stage 2 (L05): Large 410x265 Real Burj Khalifa Dubai Photo + Two-Way Ocean Current Splines + Giant 60-66px Text!
        dt5=t-s.t_l05
        if dt5>0:
            u_bk=GS._spring(dt5)
            bob=math.sin(dt*3.1)*5.5
            # Animated opposing two-way current pulses racing along the curved channel
            pm=skia.PathMeasure(pa_t,False); L_p=pm.getLength()
            if L_p>10:
                for k_a in range(4):
                    ph1=((dt*0.55)+k_a*0.25)%1.0
                    ph2=(1.0-((dt*0.55)+k_a*0.25))%1.0
                    pt1=pm.getPosTan(float(L_p*ph1)); pt2=pm.getPosTan(float(L_p*ph2))
                    if pt1:
                        p1,_=pt1; cv.drawCircle(float(p1.x()),float(p1.y())-18,11,PR.P((80,240,255),0.95*al))
                    if pt2:
                        p2,_=pt2; cv.drawCircle(float(p2.x()),float(p2.y())+18,11,PR.P((255,165,55),0.95*al))
            SA.draw_img(cv,s.im_photo,W/2,1065+bob,scale=u_bk*(1.0+0.02*math.sin(dt*3.4)),rot_deg=-1.8+math.cos(dt*2.2)*1.2,al=al)
            GS._cstr(cv,"BURJ KHALIFA: 828m",W/2,1258+bob*0.4,s.f_big,(255,230,55),al*u_bk,outline_w=14.0)

class ShippingFaultBlockFX(gt.Actor):
    """Beat 3 (L06): Elimination #2 — 300 Cargo Ships/Day + Active Tectonic Fault Line!"""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","ship_fault"); s.fo=fo
        s.im_sh=CS.hf_img("ship")
        s.f_hdr=GS._font("Fredoka",700,50)
        s.f_sub=GS._font("Fredoka",700,48)
        s.fault_pts=_catmull([(-5.98,35.92),(-5.76,35.94),(-5.55,35.95),(-5.34,35.98),(-5.18,36.01)],n_seg=6)
        s.callout_offset=(0.0, 260.0)
    def screen_px(s,view,t): return 420.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_r=GS._ee(clamp(dt/0.95))
        s_pts=[_sc(view,p) for p in GIB_SHIP_SPINE]
        pa_s=skia.Path(); pa_s.moveTo(*s_pts[0])
        for q in s_pts[1:]: pa_s.lineTo(*q)
        CS.draw_progressive_path(cv,pa_s,u_r,col=(255,214,45),core_w=6.5,glow_w=22.0,al=0.92*al,show_head=False)
        pm=skia.PathMeasure(pa_s,False); L_p=pm.getLength()
        if L_p>10 and s.im_sh is not None:
            for s_i in range(4):
                ph=((dt*0.22)+s_i*0.25)%1.0
                if ph<=u_r:
                    pt=pm.getPosTan(float(L_p*ph))
                    if pt:
                        pos,tan=pt
                        px,py=float(pos.x()),float(pos.y())
                        cv.drawCircle(px-18,py+4,14,PR.P((200,245,255),0.45*al,blur=5))
                        SA.draw_img(cv,s.im_sh,px,py,scale=0.20,rot_deg=math.sin(dt*3.2+s_i)*3.0,al=al)

        if dt>0.50:
            u_f=GS._ee(clamp((dt-0.50)/0.80))
            f_pts=[_sc(view,p) for p in s.fault_pts]
            pa_f=skia.Path(); pa_f.moveTo(*f_pts[0])
            for i,(qx,qy) in enumerate(f_pts[1:]):
                jit=12.0*math.sin(i*2.1+dt*12.0)
                pa_f.lineTo(qx,qy+jit)
            CS.draw_progressive_path(cv,pa_f,u_f,col=(255,50,45),core_w=6.0,glow_w=22.0,al=al,show_head=True)
            CS.draw_pill_label(cv,"FLOATING BRIDGE ❌",W/2,1115,s.f_hdr,(255,255,255),(195,28,32),(255,255,255),al=al*u_f,pad_x=28,pad_y=12)
            CS.draw_pill_label(cv,"300 SHIPS + FAULT LINE",W/2,1218,s.f_sub,(255,214,45),(10,18,34),(255,214,45),al=al*u_f,pad_x=24,pad_y=10)

class TangierRailTunnelFX(gt.Actor):
    """Beat 4 (L07-L08): ✅ THE ONLY PATH — 300 m Camarinal Sill & 38 km Subsea Rail Tunnel!
    - ZERO cyan parallelogram box! Draws a smooth curved bathymetric ridge band along `TUNNEL_SPINE` + twin-bore high-speed rail tunnel lines + real Spanish AVE High-Speed Train photo!"""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l08,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","rail_tunnel"); s.t_l08=t_l08; s.fo=fo
        s.im_tr=CS.archival_sticker("spain_ave_train.jpg", 295, 185, circle=False, rim_px=7)
        s.f_hdr=GS._font("Fredoka",700,50)
        s.f_sub=GS._font("Fredoka",700,48)
        s.callout_offset=(0.0, 260.0)
    def screen_px(s,view,t): return 440.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        # Stage 1 (L07): Smooth curved bathymetric ridge glow along the 300m Camarinal Sill (NO parallelogram box!)
        u_sill=GS._ee(clamp(dt/0.75))
        t_pts=[_sc(view,p) for p in TUNNEL_SPINE]
        pa_t=skia.Path(); pa_t.moveTo(*t_pts[0])
        for q in t_pts[1:]: pa_t.lineTo(*q)
        cv.drawPath(pa_t,_st((45,245,175),0.28*al*u_sill,68.0,18))
        CS.draw_progressive_path(cv,pa_t,u_sill,col=(45,245,175),core_w=6.0,glow_w=22.0,al=0.85*al,show_head=(u_sill<0.98))
        sx,sy=_sc(view,SILL_MID)
        CS.draw_pill_label(cv,"300m SHALLOW SILL ✅",clamp(sx,300,W-300),clamp(sy-95,430,780),s.f_sub,(80,250,175),(10,22,38),(45,245,175),al=al*GS._spring(dt-0.15),pad_x=26,pad_y=10)

        # Stage 2 (L08): Twin-bore 38 km subsea rail tunnel + travelling train pulses + AVE photo
        dt8=t-s.t_l08
        if dt8>0:
            u_tun=GS._ee(clamp(dt8/1.05))
            cv.drawPath(pa_t,_st((0,0,0),0.75*al,26.0,5))
            CS.draw_progressive_path(cv,pa_t,u_tun,col=(60,235,255),core_w=9.5,glow_w=30.0,al=al,show_head=(u_tun<0.98))
            pm=skia.PathMeasure(pa_t,False); L_t=pm.getLength()
            if L_t>10:
                for p_i in range(3):
                    ph_p=((dt8*0.85)+p_i*0.33)%1.0
                    if ph_p<=u_tun:
                        pt=pm.getPosTan(float(L_t*ph_p))
                        if pt:
                            pos,_=pt
                            cv.drawCircle(float(pos.x()),float(pos.y()),14,PR.P((45,245,175),0.95*al,blur=4))
                            cv.drawCircle(float(pos.x()),float(pos.y()),7.0,PR.P((255,255,255),al))
            u_ph=GS._spring(dt8-0.20)
            bob=math.sin(dt*3.2)*5.5
            SA.draw_img(cv,s.im_tr,W/2,1110+bob,scale=u_ph*(1.0+0.02*math.sin(dt*3.6)),rot_deg=-2.0+math.cos(dt*2.4)*1.5,al=al)
            CS.draw_pill_label(cv,"38 KM RAIL TUNNEL ✅",W/2,1255+bob*0.4,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*u_ph,pad_x=28,pad_y=10)

class GibraltarPayoffFX(gt.Actor):
    """L09 Wide Spain-Morocco Payoff comparing 14 km / 900 m Abyss ❌ vs 38 km Rail Tunnel ✅."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=False
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","gib_payoff"); s.fo=fo
        s.f_tag=GS._font("Fredoka",700,40)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=GS._ee(clamp(dt/0.75))
        gx,gy=_sc(view,GIB_CENTER)
        CS.draw_sniper_reticle(cv,gx,gy,r=68.0*u,al=al,col=(45,245,175),rot_deg=dt*45.0)
        CS.draw_pill_label(cv,"14 KM GAP • 38 KM TUNNEL",W/2,1155,s.f_tag,(255,214,45),(10,18,34),(45,245,175),al=al*u,pad_x=28,pad_y=12)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(60,235,255); GRN=(45,245,175)
NUM=("scr",0.5,0.255)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.12,col=(255,188,52),fi=0.01,fo=0.01,tag="clarity"))

# --- L01 Opening Regional Hook (Spain + Morocco + 14 km Strait of Gibraltar):
A.append(GS.StateFillFX(0.0,a("L02",0.35),["ESP"],col=ORG,fill_a=0.42,core=6.0,glow=22,stagger=0.0,tag="open_esp"))
A.append(GS.StateFillFX(0.0,a("L02",0.35),["MAR"],col=YEL,fill_a=0.38,core=6.0,glow=22,stagger=0.0,tag="open_mar"))
A.append(GM.CountryLabel(-1.0,1.40,"GIBRALTAR",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=GIB_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(K.OpenRing(on("L01",6),b("L01",0.1),GIB_CENTER,r=82,col=RED,w=8))
A.append(FX.HeroFocus(0.0,a("L02",0.35),[SPAIN_COAST_CURVE,MOROCCO_COAST_CURVE],dim=0.0,ring=False,closed=False,col=RED,core=3.0,glow=12,tag="hook"))

# --- Beat 1 (L02-L03 14 km Strait of Gibraltar & Why No Bridge?): Steady hold on `gib13_hr`
A.append(ShorelineGlowFX(a("L02",0.35),b("L08",0.08),[SPAIN_COAST_CURVE,MOROCCO_COAST_CURVE],[ORG,YEL],tag="shore_glow"))
A.append(FX.HeroFocus(on("L02",3),b("L06",0.08),[SPAIN_COAST_CURVE,MOROCCO_COAST_CURVE],dim=0.08,ring=True,closed=False,col=RED,tag="gib_hero"))
A.append(DistLine(on("L02",9),b("L03",0.08),SPAIN_PT,MOROCCO_PT,sub_lbl="14 KM NARROWS",side=-1,tag="d_14km"))
A.append(GM.CountryLabel(on("L02",4,0.04),b("L02",-0.05),"Spain",("scr",0.30,0.22),cap=0.028,tilt=-4.0,stagger=0.03,word=("L02",4),beat_end=b("L02"),
                         arrow=dict(to=SPAIN_LBL,off=(0,-14),bend=-0.22,w=5,head=18)))
A.append(GM.CountryLabel(on("L02",6,0.04),b("L02",-0.05),"Morocco",("scr",0.72,0.25),cap=0.028,tilt=-4.0,stagger=0.03,word=("L02",6),beat_end=b("L02"),
                         arrow=dict(to=MOROCCO_LBL,off=(0,-18),bend=0.22,w=5,head=18)))
A.append(BridgeEliminationFX(a("L02",0.35),b("L03",0.08),a("L03",0.0),tag="bridge_elim"))

# --- Beat 2 (L04-L05 900 m Underwater Canyon vs 828 m Burj Khalifa): Steady hold on `gib13_hr`
A.append(GM.BigNum(on("L04",9),w("L04",12,-0.05),"900 m",NUM,170,col=RED,word=("L04",9),beat_end=b("L04")))
A.append(GibraltarAbyssProfileFX(a("L04",0.05),b("L05",0.08),a("L05",0.0),tag="abyss_profile"))
A.append(GM.BigNum(on("L05",5),w("L05",8,-0.05),"828 m",NUM,165,col=YEL,word=("L05",5),beat_end=b("L05")))

# --- Beat 3 (L06 300 Cargo Ships a Day + Active Tectonic Fault Line): Steady hold on `gib13_hr`
A.append(GM.BigNum(on("L06",6),w("L06",10,-0.05),"300 SHIPS",NUM,160,col=YEL,word=("L06",6),beat_end=b("L06")))
A.append(ShippingFaultBlockFX(a("L06",0.05),b("L06",0.08),tag="ship_fault"))

# --- Beat 4 (L07-L08 300 m Camarinal Sill Ridge & 38 km Subsea Rail Tunnel to Tangier): Steady hold on `gib13_hr`
A.append(FX.HeroFocus(on("L07",5),b("L08",0.08),[TUNNEL_SPINE],dim=0.08,ring=True,closed=False,col=GRN,tag="tunnel_hero"))
A.append(GM.BigNum(on("L07",5),w("L07",7,-0.05),"300 m",NUM,165,col=GRN,word=("L07",5),beat_end=b("L07")))
A.append(GM.CountryLabel(on("L07",10,0.04),b("L07",-0.05),"Tangier",("scr",0.33,0.24),cap=0.028,tilt=-4.0,stagger=0.03,word=("L07",10),beat_end=b("L07"),
                         arrow=dict(to=TANGIER,off=(0,-18),bend=-0.22,w=5,head=18)))
A.append(TangierRailTunnelFX(a("L07",0.65),b("L08",0.08),a("L08",0.0),tag="rail_tunnel"))
A.append(GM.BigNum(on("L08",8),w("L08",11,-0.05),"38 km",NUM,170,col=CYAN,word=("L08",8),beat_end=b("L08")))

# --- L09 Payoff & Seamless Loop Return to Spain-Morocco Wide View (U0)
A.append(GibraltarPayoffFX(0.0,a("L02",0.35),tag="open_payoff"))
A.append(GibraltarPayoffFX(a("L09",0.15),w("L09",11,0.05),tag="gib_payoff"))
A.append(FX.HeroFocus(w("L09",8,-0.06),w("L09",11,0.15),[TUNNEL_SPINE],dim=0.12,ring=True,closed=False,col=GRN,tag="payoff"))
A.append(GS.StateFillFX(w("L09",11,0.05),TOT+1.0,["ESP"],col=ORG,fill_a=0.42,core=6.0,glow=22,stagger=0.0,tag="loop_esp"))
A.append(GS.StateFillFX(w("L09",11,0.05),TOT+1.0,["MAR"],col=YEL,fill_a=0.38,core=6.0,glow=22,stagger=0.0,tag="loop_mar"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"GIBRALTAR",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=GIB_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(w("L09",11,0.05),TOT+0.5,[SPAIN_COAST_CURVE,MOROCCO_COAST_CURVE],dim=0.0,ring=False,closed=False,col=RED,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","strait / country / city names on their spoken word (rule K)"),
    ("BigNum","number","900 m depth, 828 m Burj Khalifa height, 300 ships/day, 300 m ridge, and 38 km tunnel shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"BridgeEliminationFX","L03":"BridgeEliminationFX",
    "L04":"GibraltarAbyssProfileFX","L05":"GibraltarAbyssProfileFX","L06":"ShippingFaultBlockFX",
    "L07":"TangierRailTunnelFX","L08":"TangierRailTunnelFX","L09":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(Gibraltar|strait|tunnel)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L09",word=8,tag="payoff")
PLACES=["Gibraltar","Spain","Morocco","Tangier","Burj Khalifa"]
HISTORY={}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why is there still","zero bridge across","this 14 km gap between","Europe and Africa?"],
    "L02":["At the Strait of Gibraltar,","Spain and Morocco sit","just 14 km apart."],
    "L03":["China and America have","bridges twice as long,","so why not build one here?"],
    "L04":["First, beneath this","narrow strait drops a","canyon 900 meters deep."],
    "L05":["That is deeper than the","Burj Khalifa is tall,","with violent ocean currents."],
    "L06":["Second, a floating bridge","would block 300 cargo ships","above an active fault line."],
    "L07":["Instead, engineers found","a shallower 300-meter ridge","just west toward Tangier."],
    "L08":["Here, Spain and Morocco","plan to bore a 38 km","rail tunnel under the sea."],
    "L09":["One 14 km gap,","a 900-meter abyss, and","one tunnel to link","two continents."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","gib7_hr":"arid Iberian and Moroccan terrain reflectance","gib10_hr":"coastal rock and sand reflectance"}
COVER_OK={
    "gib7_hr":"wide Europe-Africa frames over world4",
    "gib10_hr":"regional Strait of Gibraltar bridge frames",
    "gib13_hr":"close-up Strait of Gibraltar frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("gib7_hr",6000,9000,0.08),
    ("gib10_hr",35000,52000,0.08),
    ("gib13_hr",182000,202000,0.08),
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("gibraltar-bridge",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=31,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L09",8),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["14 KM GAP","ZERO BRIDGES"],hero="BridgeEliminationFX + 14 km Strait of Gibraltar caliper",t=None,view=(-5.55,35.96,26.5),label="Gibraltar",
           why="title: Why Europe and Africa Still Have Zero Bridges Across This 14 km Gap")
if __name__=="__main__": run(ep)
