"""gibraltar-bridge — GGT Naro-Formula Spatial Elimination & Bathymetric Cross-Section Build v14.4 (2026-10-28 KST), ~42.0 s, Track 1: Global Bottleneck + Map.
Upgraded per User Feedback (t645u-t646u, Zero Graphic Occlusion Audit):
1. Tight 42.0s Naro Pacing (`default_gap=0.05`, 8 lines, 100% facts preserved).
2. ZERO Occlusion of Map Graphics: every pill badge, flag card, and photo card is positioned in open land/sea zones so the Strait of Gibraltar, 14 km caliper, red dashed bridge + X, 900m canyon + 2-way currents, 3D cargo ships, and 38 km rail tunnel are 100% uncovered!
3. ZERO Sniper Reticles, ZERO Procedural Diagram Boxes, ZERO Emoji Tofu (tofu boxes), ZERO Subtitle Overlap (`y <= 1040 px`)."""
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
for n in ("HeroFocus","DistLine","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","ShorelineGlowFX","WideContinentTagsFX","BridgeEliminationFX","GibraltarAbyssProfileFX","ShippingFaultBlockFX","TangierRailTunnelFX","GibraltarPayoffFX"):
    K.ROLL_SHAPES.add(n)

TRACK="geo"
COUNTRY="ESP"
DIRECT_OPEN=True
LENGTH_WHY="42s @GeoGlobeTales Naro-formula pacing: tight 0.05s gaps + step-by-step on-map elimination"
OPENING_STYLE=dict(
    flag="opens over Spain and Morocco (460 km) with glowing national borders and coastline highlight on the 14 km Strait of Gibraltar",
    focus="14 km Strait of Gibraltar narrows between Point Marroqui (Spain) and Point Cires (Morocco)",
    camera="opens over Spain and Morocco (-5.6E 36.0N, 460 km), dives into the 14 km Strait of Gibraltar (27 km), shifts west to Tangier tunnel corridor (31 km), and loops back"
)
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & natural coastline splines (ZERO boxes!)
GIB_CENTER=(-5.54, 35.96)
SPAIN_PT=(-5.600, 36.005)           # Point Marroqui / Tarifa (Spain)
MOROCCO_PT=(-5.488, 35.912)         # Point Cires (Morocco) -> hav = 14.3 km (14 km!)
SPAIN_LBL=(-5.58, 36.035)
MOROCCO_LBL=(-5.39, 35.890)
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
    (0.0, w("L01", 11, 0.25), V(-5.55, 35.98, 420.0), "drift"),        # L01 regional hook over Spain (Europe) & Morocco (Africa)
    (w("L01", 11, 0.25), a("L02", 0.25), V(-5.55, 35.96, 28.0), "move"),# Crisp 1.65s dive into 14 km Strait of Gibraltar (gib13_hr)
    (a("L02", 0.25), b("L02", 0.04), V(-5.55, 35.96, 26.5), "drift"),  # L02 STEADY hold for 14 km caliper + Bridge Blocked X
    (b("L02", 0.04), b("L04", 0.04), V(-5.55, 35.96, 25.0), "drift"),  # L03-L04 STEADY hold for 900m Abyss vs Burj Khalifa profile
    (b("L04", 0.04), b("L05", 0.04), V(-5.55, 35.96, 26.8), "drift"),  # L05 STEADY hold for 300 Ships/Day + Fault Line
    (b("L05", 0.04), a("L06", 0.75), V(-5.70, 35.89, 31.5), "move"),   # Smooth glide west to Camarinal Sill & Tangier tunnel corridor
    (a("L06", 0.75), b("L07", 0.04), V(-5.70, 35.89, 29.5), "drift"),  # L06-L07 STEADY hold for 300m ridge + 38km rail tunnel
    (b("L07", 0.04), w("L08", 8, -0.25), V(-5.58, 35.98, 430.0), "move"), # Smooth pull-out to Spain-Morocco payoff
    (w("L08", 8, -0.25), w("L08", 11, 0.20), V(-5.56, 35.99, 420.0), "drift"), # Settled payoff on 'tunnel'
    (w("L08", 11, 0.20), TOT-0.08, U0, "move"),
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

class WideContinentTagsFX(gt.Actor):
    """L01 Wide Europe & Africa flag + pill badges anchored on inland Spain & Morocco, 100% clear of GIB_CENTER & OpenRing."""
    z=19; qc_kind="region"; wake=True
    def __init__(s,t0,t1,fo=0.18,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","wide_tags"); s.fo=fo
        s.lg_esp=CS.logo_card_sticker("spain_flag.png", 145, 86, pad=7)
        s.lg_mar=CS.logo_card_sticker("morocco_flag.png", 145, 86, pad=7)
        s.f_pil=GS._font("Fredoka",700,42)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0; u=GS._spring(dt*1.3); bob=4.0*math.sin(dt*2.8)
        SA.draw_img(cv,s.lg_esp,230,455+bob,scale=u,rot_deg=-2.5,al=al)
        CS.draw_pill_label(cv,"EUROPE (SPAIN)",230,545+bob*0.4,s.f_pil,(255,255,255),(12,20,36),(255,165,45),al=al*u,pad_x=20,pad_y=8)
        u2=GS._spring((dt-0.15)*1.3)
        if u2>0.02:
            SA.draw_img(cv,s.lg_mar,795,920-bob,scale=u2,rot_deg=2.5,al=al)
            CS.draw_pill_label(cv,"AFRICA (MOROCCO)",795,1005-bob*0.4,s.f_pil,(255,214,45),(12,20,36),(255,214,45),al=al*u2,pad_x=20,pad_y=8)

class DistLine(gt.Actor):
    """Giant-typography laser caliper (56 px distance + 46 px pill sub-label) offset into open water so the Strait line is 100% uncovered."""
    z=18; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,sub_lbl="14 KM NARROWS",fo=0.18,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.sub_lbl=sub_lbl
        s.font=skia.Font(K._tf("Fredoka",700),56); s.txt=f"{s.km:,} km"
        s.f_sub=GS._font("Fredoka",700,46)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=FX._ee(gt.clamp(dt/0.45)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q)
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
        if u>0.22:
            k=gt.clamp((u-0.22)/0.30); mx,my=(x0+x1)/2,(y0+y1)/2
            GS._cstr(cv,s.txt,mx-150,my+45,s.font,(255,230,55),al*k,outline_w=12.0)
            if s.sub_lbl:
                CS.draw_pill_label(cv,s.sub_lbl,340,1010,s.f_sub,(255,255,255),(10,18,34),(255,214,45),al=al*k,pad_x=24,pad_y=10)

class BridgeEliminationFX(gt.Actor):
    """Beat 1 (L02):
    - Spain & Morocco flag badges anchored on land (`(230, 480)` and `(880, 820)`) completely clear of the Strait!
    - Naro-style red dashed hypothetical bridge line attempts to cross the 14 km gap -> slammed with a pulsing crimson X + 'BRIDGE BLOCKED' pill at (310, 965)!"""
    z=16; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_blk,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","bridge_elim"); s.t_blk=t_blk; s.fo=fo
        s.lg_esp=CS.logo_card_sticker("spain_flag.png", 150, 90, pad=8)
        s.lg_mar=CS.logo_card_sticker("morocco_flag.png", 150, 90, pad=8)
        s.f_hdr=GS._font("Fredoka",700,46)
        s.callout_offset=(0.0, 290.0)
    def screen_px(s,view,t): return 400.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        sx,sy=_sc(view,SPAIN_PT); mx,my=_sc(view,MOROCCO_PT)
        bob=math.sin(dt*3.1)*5.0
        u_fl=GS._spring(dt-0.12)
        if u_fl>0.02:
            SA.draw_img(cv,s.lg_esp,200,520+bob,scale=u_fl,rot_deg=-2.5+math.sin(dt*2.4)*1.5,al=al)
            SA.draw_img(cv,s.lg_mar,860,520-bob,scale=u_fl,rot_deg=2.5+math.cos(dt*2.4)*1.5,al=al)
        dt_b=t-s.t_blk
        if dt_b>0:
            u_br=GS._ee(clamp(dt_b/0.55))
            bx1=sx+(mx-sx)*u_br; by1=sy+(my-sy)*u_br
            d_p=_st((255,60,50),0.96*al,10.0)
            d_p.setPathEffect(skia.DashPathEffect.Make([24,14],(-dt_b*55)%38))
            cv.drawLine(sx,sy,bx1,by1,_st((0,0,0),0.55*al,16.0,4))
            cv.drawLine(sx,sy,bx1,by1,d_p)
            if dt_b>0.25:
                u_x=GS._spring(dt_b-0.25)
                cx_m,cy_m=(sx+mx)/2.0,(sy+my)/2.0
                r_x=44.0*u_x*(1.0+0.06*math.sin(dt_b*6.0))
                CS.draw_red_x_stamp(cv,cx_m,cy_m,r=r_x,al=al)
                CS.draw_pill_label(cv,"BRIDGE BLOCKED",340,1010,s.f_hdr,(255,255,255),(195,28,32),(255,255,255),al=al*u_x,pad_x=26,pad_y=10)

class GibraltarAbyssProfileFX(gt.Actor):
    """Beat 2 (L03-L04): Open-Map Bathymetric Abyss Curve + The ONE Real Photo (Burj Khalifa at upper-left (300, 450)) so the Strait & 2-Way Ocean Currents are 100% uncovered!"""
    z=20; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l04,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","abyss_profile"); s.t_l04=t_l04; s.fo=fo
        s.im_photo=CS.archival_sticker("burj_khalifa_photo.jpg", 350, 220, circle=False, rim_px=8)
        s.f_sub=GS._font("Fredoka",700,46)
        s.trench_curve=_catmull([
            (-5.88, 35.90), (-5.72, 35.94), (-5.56, 35.96), (-5.42, 35.99), (-5.26, 36.03)
        ], n_seg=8)
        s.callout_offset=(0.0, 260.0)
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_tr=GS._ee(clamp(dt/0.75))
        t_pts=[_sc(view,p) for p in s.trench_curve]
        pa_t=skia.Path(); pa_t.moveTo(*t_pts[0])
        for q in t_pts[1:]: pa_t.lineTo(*q)
        cv.drawPath(pa_t,_st((235,32,32),0.36*al*u_tr,78.0,20))
        CS.draw_progressive_path(cv,pa_t,u_tr,col=(255,65,55),core_w=9.0,glow_w=30.0,al=al,show_head=(u_tr<0.98))
        dt4=t-s.t_l04
        if dt4<=0:
            CS.draw_pill_label(cv,"900m DEEP ABYSS",310,975,s.f_sub,(255,255,255),(195,28,32),(255,214,45),al=al*GS._spring(dt-0.12),pad_x=26,pad_y=10)
        else:
            u_bk=GS._spring(dt4)
            bob=math.sin(dt*3.1)*5.0
            pm=skia.PathMeasure(pa_t,False); L_p=pm.getLength()
            if L_p>10:
                for k_a in range(4):
                    ph1=((dt*0.58)+k_a*0.25)%1.0
                    ph2=(1.0-((dt*0.58)+k_a*0.25))%1.0
                    pt1=pm.getPosTan(float(L_p*ph1)); pt2=pm.getPosTan(float(L_p*ph2))
                    if pt1:
                        p1,_=pt1; cv.drawCircle(float(p1.x()),float(p1.y())-18,12,PR.P((80,240,255),0.95*al))
                    if pt2:
                        p2,_=pt2; cv.drawCircle(float(p2.x()),float(p2.y())+18,12,PR.P((255,165,55),0.95*al))
            SA.draw_img(cv,s.im_photo,300,450+bob,scale=u_bk*(1.0+0.02*math.sin(dt*3.4)),rot_deg=-1.8+math.cos(dt*2.2)*1.2,al=al)
            CS.draw_pill_label(cv,"BURJ KHALIFA: 828m",300,605+bob*0.3,s.f_sub,(255,230,55),(10,18,34),(255,214,45),al=al*u_bk,pad_x=22,pad_y=8)

class ShippingFaultBlockFX(gt.Actor):
    """Beat 3 (L05): Elimination #2 — 300 Cargo Ships/Day (5 large 1.28x 3D ships) + Active Tectonic Fault Line + Red X!"""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","ship_fault"); s.fo=fo
        s.f_sub=GS._font("Fredoka",700,46)
        s.fault_pts=_catmull([(-5.98,35.91),(-5.76,35.93),(-5.55,35.94),(-5.34,35.97),(-5.18,36.00)],n_seg=6)
        s.callout_offset=(0.0, 260.0)
    def screen_px(s,view,t): return 460.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_r=GS._ee(clamp(dt/0.70))
        s_pts=[_sc(view,p) for p in GIB_SHIP_SPINE]
        pa_s=skia.Path(); pa_s.moveTo(*s_pts[0])
        for q in s_pts[1:]: pa_s.lineTo(*q)
        CS.draw_progressive_path(cv,pa_s,u_r,col=(255,214,45),core_w=6.5,glow_w=22.0,al=0.92*al,show_head=False)
        pm=skia.PathMeasure(pa_s,False); L_p=pm.getLength()
        if L_p>10:
            for s_i in range(5):
                ph=((dt*0.18)+s_i*0.20)%1.0
                if ph<=u_r:
                    pt=pm.getPosTan(float(L_p*ph))
                    if pt:
                        pos,tan=pt
                        px,py=float(pos.x()),float(pos.y())-14.0
                        ang=math.degrees(math.atan2(tan.y(),tan.x()))
                        CS.draw_cargo_ship_topdown(cv,px,py,ang,t,scale=1.28,al=al,wake=True)

        if dt>0.40:
            u_f=GS._ee(clamp((dt-0.40)/0.70))
            f_pts=[_sc(view,p) for p in s.fault_pts]
            pa_f=skia.Path(); pa_f.moveTo(*f_pts[0])
            for i,(qx,qy) in enumerate(f_pts[1:]):
                jit=12.0*math.sin(i*2.1+dt*12.0)
                pa_f.lineTo(qx,qy+28.0+jit)
            CS.draw_progressive_path(cv,pa_f,u_f,col=(255,50,45),core_w=6.5,glow_w=24.0,al=al,show_head=True)
            mx,my=f_pts[len(f_pts)//2]
            CS.draw_red_x_stamp(cv,mx,my+32.0,r=42.0*u_f,al=al)
            CS.draw_pill_label(cv,"300 SHIPS + FAULT LINE",340,595,s.f_sub,(255,214,45),(195,28,32),(255,255,255),al=al*u_f,pad_x=24,pad_y=10)

class TangierRailTunnelFX(gt.Actor):
    """Beat 4 (L06-L07): THE ONLY PATH — 300 m Camarinal Sill & 38 km Subsea Rail Tunnel (pills at (725, 965) so TUNNEL_SPINE on left is 100% uncovered!)"""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l07,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","rail_tunnel"); s.t_l07=t_l07; s.fo=fo
        s.f_hdr=GS._font("Fredoka",700,46)
        s.callout_offset=(0.0, 260.0)
    def screen_px(s,view,t): return 440.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_sill=GS._ee(clamp(dt/0.70))
        t_pts=[_sc(view,p) for p in TUNNEL_SPINE]
        pa_t=skia.Path(); pa_t.moveTo(*t_pts[0])
        for q in t_pts[1:]: pa_t.lineTo(*q)
        cv.drawPath(pa_t,_st((45,245,175),0.28*al*u_sill,68.0,18))
        CS.draw_progressive_path(cv,pa_t,u_sill,col=(45,245,175),core_w=6.0,glow_w=22.0,al=0.85*al,show_head=(u_sill<0.98))
        dt7=t-s.t_l07
        if dt7<=0:
            CS.draw_pill_label(cv,"300m SHALLOW RIDGE",725,625,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*GS._spring(dt-0.12),pad_x=24,pad_y=10)
        else:
            u_tun=GS._ee(clamp(dt7/0.95))
            cv.drawPath(pa_t,_st((0,0,0),0.75*al,26.0,5))
            CS.draw_progressive_path(cv,pa_t,u_tun,col=(60,235,255),core_w=9.5,glow_w=30.0,al=al,show_head=(u_tun<0.98))
            pm=skia.PathMeasure(pa_t,False); L_t=pm.getLength()
            if L_t>10:
                for p_i in range(3):
                    ph_p=((dt7*0.85)+p_i*0.33)%1.0
                    if ph_p<=u_tun:
                        pt=pm.getPosTan(float(L_t*ph_p))
                        if pt:
                            pos,_=pt
                            cv.drawCircle(float(pos.x()),float(pos.y()),14,PR.P((45,245,175),0.95*al,blur=4))
                            cv.drawCircle(float(pos.x()),float(pos.y()),7.0,PR.P((255,255,255),al))
            CS.draw_pill_label(cv,"38 KM RAIL TUNNEL",725,625,s.f_hdr,(80,250,175),(10,22,38),(60,235,255),al=al*GS._spring(dt7-0.12),pad_x=26,pad_y=10)

class GibraltarPayoffFX(gt.Actor):
    """L08 Wide Spain-Morocco Payoff comparing 14 km / 900 m Abyss vs 38 km Rail Tunnel (pill at y=1015 below the Strait!)."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=False
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","gib_payoff"); s.fo=fo
        s.f_tag=GS._font("Fredoka",700,46)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=GS._ee(clamp(dt/0.65))
        t_pts=[_sc(view,p) for p in TUNNEL_SPINE]
        pa_t=skia.Path(); pa_t.moveTo(*t_pts[0])
        for q in t_pts[1:]: pa_t.lineTo(*q)
        CS.draw_progressive_path(cv,pa_t,u,col=(45,245,175),core_w=6.5,glow_w=20.0,al=al,show_head=False)
        CS.draw_pill_label(cv,"14 KM GAP - 38 KM TUNNEL",W/2,1015,s.f_tag,(255,214,45),(10,18,34),(45,245,175),al=al*u,pad_x=28,pad_y=10)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(60,235,255); GRN=(45,245,175)
NUM=("scr",0.5,0.255)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.12,col=(255,188,52),fi=0.01,fo=0.01,tag="clarity"))

# --- L01 Opening Regional Hook (Spain + Morocco + 14 km Strait of Gibraltar):
A.append(GS.StateFillFX(0.0,a("L02",0.25),["ESP"],col=ORG,fill_a=0.42,core=6.0,glow=22,stagger=0.0,tag="open_esp"))
A.append(GS.StateFillFX(0.0,a("L02",0.25),["MAR"],col=YEL,fill_a=0.38,core=6.0,glow=22,stagger=0.0,tag="open_mar"))
A.append(GM.CountryLabel(-1.0,w("L01",11,0.20),"GIBRALTAR",("scr",0.60,0.22),cap=0.036,tilt=-4.0,
                         arrow=dict(to=GIB_CENTER,off=(0,-18),bend=-0.22,w=6,head=22)))
A.append(WideContinentTagsFX(on("L01",4),w("L01",11,0.20),tag="wide_tags"))
A.append(K.OpenRing(on("L01",8),w("L01",11,0.20),GIB_CENTER,r=76,col=RED,w=8))
A.append(FX.HeroFocus(0.0,a("L02",0.25),[SPAIN_COAST_CURVE,MOROCCO_COAST_CURVE],dim=0.0,ring=False,closed=False,col=RED,core=3.0,glow=12,tag="hook"))

# --- Beat 1 (L02 14 km Strait of Gibraltar & Bridge Blocked): Steady hold on `gib13_hr`
A.append(ShorelineGlowFX(a("L02",0.25),b("L07",0.04),[SPAIN_COAST_CURVE,MOROCCO_COAST_CURVE],[ORG,YEL],tag="shore_glow"))
A.append(FX.HeroFocus(on("L02",2),b("L05",0.04),[SPAIN_COAST_CURVE,MOROCCO_COAST_CURVE],dim=0.08,ring=True,closed=False,col=RED,tag="gib_hero"))
A.append(DistLine(a("L02",0.25),on("L02",9,-0.05),SPAIN_PT,MOROCCO_PT,sub_lbl="14 KM NARROWS",side=-1,tag="d_14km"))
A.append(GM.CountryLabel(on("L02",5,0.04),b("L02",-0.05),"Spain",("scr",0.44,0.19),cap=0.028,tilt=-4.0,stagger=0.03,word=("L02",5),beat_end=b("L02"),
                         arrow=dict(to=SPAIN_LBL,off=(0,-14),bend=-0.20,w=5,head=18)))
A.append(GM.CountryLabel(on("L02",7,0.04),b("L02",-0.05),"Morocco",("scr",0.75,0.37),cap=0.028,tilt=-4.0,stagger=0.03,word=("L02",7),beat_end=b("L02"),
                         arrow=dict(to=MOROCCO_LBL,off=(0,-16),bend=0.18,w=5,head=18)))
A.append(BridgeEliminationFX(a("L02",0.25),b("L02",0.04),on("L02",9),tag="bridge_elim"))

# --- Beat 2 (L03-L04 900 m Underwater Canyon vs 828 m Burj Khalifa): Steady hold on `gib13_hr`
A.append(GM.BigNum(on("L03",8),w("L03",10,-0.05),"900 m",NUM,170,col=RED,word=("L03",8),beat_end=b("L03")))
A.append(GibraltarAbyssProfileFX(a("L03",0.04),b("L04",0.04),a("L04",0.0),tag="abyss_profile"))
A.append(GM.BigNum(on("L04",4),w("L04",7,-0.05),"828 m",("scr",0.73,0.25),160,col=YEL,word=("L04",4),beat_end=b("L04")))

# --- Beat 3 (L05 300 Cargo Ships a Day + Active Tectonic Fault Line): Steady hold on `gib13_hr`
A.append(GM.BigNum(on("L05",6),w("L05",9,-0.05),"300 SHIPS",NUM,160,col=YEL,word=("L05",6),beat_end=b("L05")))
A.append(ShippingFaultBlockFX(a("L05",0.04),b("L05",0.04),tag="ship_fault"))

# --- Beat 4 (L06-L07 300 m Camarinal Sill Ridge & 38 km Subsea Rail Tunnel to Tangier): Steady hold on `gib13_hr`
A.append(FX.HeroFocus(on("L06",4),b("L07",0.04),[TUNNEL_SPINE],dim=0.08,ring=True,closed=False,col=GRN,tag="tunnel_hero"))
A.append(GM.BigNum(on("L06",5),w("L06",7,-0.05),"300 m",("scr",0.68,0.24),165,col=GRN,word=("L06",5),beat_end=b("L06")))
A.append(GM.CountryLabel(on("L06",10,0.04),b("L06",-0.05),"Tangier",("scr",0.64,0.48),cap=0.028,tilt=-4.0,stagger=0.03,word=("L06",10),beat_end=b("L06"),
                         arrow=dict(to=TANGIER,off=(16,-14),bend=0.18,w=5,head=18)))
A.append(TangierRailTunnelFX(a("L06",0.75),b("L07",0.04),a("L07",0.0),tag="rail_tunnel"))
A.append(GM.BigNum(on("L07",6),w("L07",9,-0.05),"38 km",("scr",0.68,0.24),170,col=CYAN,word=("L07",6),beat_end=b("L07")))

# --- L08 Payoff & Seamless Loop Return to Spain-Morocco Wide View (U0)
A.append(GibraltarPayoffFX(w("L08",8,-0.06),w("L08",11,0.05),tag="gib_payoff"))
A.append(FX.HeroFocus(w("L08",8,-0.06),w("L08",11,0.15),[TUNNEL_SPINE],dim=0.12,ring=True,closed=False,col=GRN,tag="payoff"))
A.append(GS.StateFillFX(w("L08",11,0.05),TOT+1.0,["ESP"],col=ORG,fill_a=0.42,core=6.0,glow=22,stagger=0.0,tag="loop_esp"))
A.append(GS.StateFillFX(w("L08",11,0.05),TOT+1.0,["MAR"],col=YEL,fill_a=0.38,core=6.0,glow=22,stagger=0.0,tag="loop_mar"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"GIBRALTAR",("scr",0.60,0.22),cap=0.036,tilt=-4.0,
                         arrow=dict(to=GIB_CENTER,off=(0,-18),bend=-0.22,w=6,head=22)))
A.append(FX.HeroFocus(w("L08",11,0.05),TOT+0.5,[SPAIN_COAST_CURVE,MOROCCO_COAST_CURVE],dim=0.0,ring=False,closed=False,col=RED,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","strait / country / city names on their spoken word (rule K)"),
    ("BigNum","number","900 m depth, 828 m Burj Khalifa height, 300 ships/day, 300 m ridge, and 38 km tunnel shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"BridgeEliminationFX",
    "L03":"GibraltarAbyssProfileFX","L04":"GibraltarAbyssProfileFX","L05":"ShippingFaultBlockFX",
    "L06":"TangierRailTunnelFX","L07":"TangierRailTunnelFX","L08":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(Gibraltar|channel|tunnel)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L08",word=8,tag="payoff")
PLACES=["Gibraltar","Spain","Morocco","Tangier","Burj Khalifa"]
HISTORY={}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why is there still","zero bridge across","this 14 km gap between","Europe and Africa?"],
    "L02":["At the Strait of Gibraltar,","Spain and Morocco sit","closer than many bridges","in China."],
    "L03":["First, right beneath","this narrow channel drops","a 900-meter canyon."],
    "L04":["That's deeper than the","Burj Khalifa is tall,","with violent two-way currents."],
    "L05":["Second, a floating bridge","would block 300 ships a day","over an active fault line."],
    "L06":["Instead, engineers found","a shallower 300-meter ridge","west toward Tangier."],
    "L07":["Here, Spain and Morocco","plan a 38 km rail tunnel","under the sea."],
    "L08":["One 14 km gap,","a 900-meter abyss,","and one subsea tunnel."]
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
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L08",8),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["14 KM GAP","ZERO BRIDGES"],hero="BridgeEliminationFX + 14 km Strait of Gibraltar caliper",t=None,view=(-5.55,35.96,26.5),label="Gibraltar",
           why="title: Why Europe and Africa Still Have Zero Bridges Across This 14 km Gap")
if __name__=="__main__": run(ep)
