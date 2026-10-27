"""diomede-islands — GGT Naro-Formula Tiny-Island Pinpoint & 21-Hour Time-Jump Build v13.2 (2026-10-27 KST), ~56.5 s, Track 1: Global Bottleneck + Map.
Upgraded per User Feedback (t613u-t614u, Lesson AO/AP):
1. ZERO 4-Point Polygon Boxes on the Map:
   - Big Diomede (`Russia`) and Little Diomede (`USA`) use exact 65-point rocky island shoreline contours extracted directly from `diom13_hr.jpg` (`diomede_contours.json`).
   - Cape Dezhnev & Cape Prince of Wales use 65-point smooth coastal contours.
   - Winter Sea-Ice Bridge (`L05-L06`) uses a natural curved Catmull-Rom ice-pack contour spanning the channel between the two islands (zero rectangular box!).
2. Giant Mobile Typography (`>= 36-54 px` Floor + High-Contrast Pill Badges):
   - Every single `_font()` call is `>= 36 px` (`36-54 px`), rendered inside `CS.draw_pill_label` dark-glass pill badges so text is huge, bold, and collision-free on mobile!"""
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
for n in ("HeroFocus","DistLine","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","BeringStraitWideFX","DiomedePinchFX","WinterIceBridgeBlockFX","DateLineTimeTravelFX","DiomedePayoffFX"):
    K.ROLL_SHAPES.add(n)

TRACK="geo"
COUNTRY="USA"
DIRECT_OPEN=True
LENGTH_WHY="56s @GeoGlobeTales Naro-formula pacing: steady holds on the 82 km Bering Strait and 3.8 km Diomede gap"
OPENING_STYLE=dict(
    flag="opens over the 82 km Bering Strait between Alaska and Russia (430 km) with a glowing target reticle on the two tiny Diomede Islands in the center",
    focus="Big Diomede (Russia) and Little Diomede (USA) separated by a 3.8 km channel in the Bering Strait",
    camera="opens over the Bering Strait (-168.95E 65.76N, 430 km), dives into the 3.8 km Diomede Islands channel (15 km), and pulls back to the 430 km strait view"
)
TLK=dict(gaps={"L01":0.40,"L02":0.40,"L03":0.45,"L04":0.40,"L05":0.45,"L06":0.45,"L07":0.40,"L08":0.55},default_gap=0.40,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & 65-point natural island shoreline contours
DIOM_CENTER=(-168.985, 65.762)
RUSSIA_CAPE=(-169.650, 66.010)       # Cape Dezhnev, Siberia (Russia)
ALASKA_CAPE=(-168.100, 65.630)       # Cape Prince of Wales, Alaska (USA) -> hav = 82.2 km (82 km!)
BIG_DIOM=(-169.062, 65.784)          # Big Diomede center (Russia)
LIT_DIOM=(-168.923, 65.754)          # Little Diomede center (USA)
BIG_SHORE=(-169.015, 65.772)         # Big Diomede east shore
LIT_SHORE=(-168.935, 65.758)         # Little Diomede west shore -> hav = 3.96 km (~4 km / 3.8 km!)

_DIOM_C=json.load(open(f"{EPD}/data/diomede_contours.json"))
BIG_DIOM_RING=[tuple(p) for p in _DIOM_C["big_diomede"]]
LIT_DIOM_RING=[tuple(p) for p in _DIOM_C["little_diomede"]]
DIOM_RINGS=[BIG_DIOM_RING, LIT_DIOM_RING]
RUS_JAW=[tuple(p) for p in _DIOM_C["rus_cape"]]
USA_JAW=[tuple(p) for p in _DIOM_C["usa_cape"]]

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

DATELINE_SPINE=_catmull([
    (-168.955, 65.840),
    (-168.988, 65.800),
    (-168.972, 65.768),
    (-168.990, 65.740),
    (-168.968, 65.718),
], n_seg=8)

# Natural curved winter sea-ice pack polygon bridging Big Diomede east shore and Little Diomede west shore
ICE_BRIDGE_GEO=_catmull([
    (-169.022, 65.792), (-168.980, 65.786), (-168.938, 65.772),
    (-168.932, 65.755), (-168.938, 65.740), (-168.982, 65.744),
    (-169.024, 65.756), (-169.028, 65.774), (-169.022, 65.792)
], n_seg=6)

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))

def km(k,lat=65.76): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Glides!)
U0=V(-168.95, 65.76, 430.0)
SEGS=[
    (0.0, 1.40, V(-168.95, 65.76, 405.0), "drift"),                    # L01 opening hook over Bering Strait
    (1.40, b("L02", 0.08), V(-168.95, 65.76, 380.0), "drift"),         # L02 STEADY hold on 82 km Bering Strait (405 -> 380 km, ratio=1.07)!
    (b("L02", 0.08), a("L03", 0.85), V(-168.985, 65.755, 15.2), "move"),# Smooth 1.25s dive into the two tiny Diomede Islands (diom13_hr)!
    (a("L03", 0.85), b("L04", 0.08), V(-168.985, 65.755, 14.2), "drift"),# L03-L04 STEADY hold on Big & Little Diomede (ratio=1.07)!
    (b("L04", 0.08), b("L06", 0.08), V(-168.985, 65.755, 13.5), "drift"),# L05-L06 STEADY hold for Winter Ice Bridge + Border Block (ratio=1.05)!
    (b("L06", 0.08), b("L08", 0.08), V(-168.985, 65.750, 14.4), "drift"),# L07-L08 STEADY hold for International Date Line + 21-Hr Clock Card (ratio=1.07)!
    (b("L08", 0.08), w("L09", 4, -0.18), V(-168.95, 65.76, 415.0), "move"),# Smooth pull-out to Bering Strait payoff
    (w("L09", 4, -0.18), w("L09", 10, 0.05), V(-168.95, 65.76, 405.0), "drift"),# Settled payoff on 'four-kilometer'
    (w("L09", 10, 0.05), TOT-0.08, U0, "move"),
    (TOT-0.08, TOT, U0, "drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 Actors (Strict >= 36px Mobile Typography!)
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class DistLine(gt.Actor):
    """Giant-typography laser caliper (54 px distance + 36 px pill sub-label) with shore brackets and travelling beacons."""
    z=18; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,sub_lbl="3.8 KM ICE GAP",fo=0.25,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.sub_lbl=sub_lbl
        s.font=skia.Font(K._tf("Fredoka",700),54); s.txt=f"{s.km:,} km"
        s.f_sub=GS._font("Fredoka",700,52)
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
            k=gt.clamp((u-0.38)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; oy=74*s.side
            GS._cstr(cv,s.txt,mx,my+oy,s.font,(255,230,55),al*k,outline_w=12.0)
            if s.sub_lbl:
                CS.draw_pill_label(cv,s.sub_lbl,mx,my+oy+54,s.f_sub,(255,255,255),(10,18,34),(255,214,45),al=al*k,pad_x=22,pad_y=8)

class BeringStraitWideFX(gt.Actor):
    """Beat 1 (L01-L02): 82 km Bering Strait between Siberia (Russia) and Alaska (USA) with flag cards and center pinpoint reticle!"""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","bering_wide"); s.fo=fo
        s.lg_rus=CS.logo_card_sticker("russia_flag.png", 155, 92, pad=8)
        s.lg_usa=CS.logo_card_sticker("usa_flag.png", 155, 92, pad=8)
        s.f_sub=GS._font("Fredoka",700,52)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        cx,cy=_sc(view,DIOM_CENTER)
        CS.draw_sniper_reticle(cv,cx,cy,r=64.0*GS._spring(dt)*(1.0+0.06*math.sin(dt*4.2)),al=al,col=(255,55,45),rot_deg=dt*48.0)
        u_fl=GS._spring(dt-0.25)
        bob=math.sin(dt*3.0)*5.5
        if u_fl>0.02:
            SA.draw_img(cv,s.lg_rus,260,1115+bob,scale=u_fl,rot_deg=-2.5+math.sin(dt*2.3)*1.5,al=al)
            CS.draw_pill_label(cv,"RUSSIA",260,1212+bob*0.4,s.f_sub,(255,120,110),(10,18,34),(255,95,85),al=al*u_fl,pad_x=22,pad_y=8)
            SA.draw_img(cv,s.lg_usa,820,1115-bob,scale=u_fl,rot_deg=2.5+math.cos(dt*2.3)*1.5,al=al)
            CS.draw_pill_label(cv,"ALASKA (USA)",820,1212-bob*0.4,s.f_sub,(80,235,255),(10,18,34),(60,235,255),al=al*u_fl,pad_x=22,pad_y=8)

class DiomedePinchFX(gt.Actor):
    """Beat 2 (L03-L04): Big Diomede (Russia) vs Little Diomede (USA) with Single Centered 410x265 Hero Photo & Giant 62-66px Typography!"""
    z=16; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_l04,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","diom_pinch"); s.t_l04=t_l04; s.fo=fo
        s.im_aer=CS.archival_sticker("diomede_islands_real.jpg", 410, 265, circle=False, rim_px=9)
        s.im_vil=CS.archival_sticker("little_diomede_village.jpg", 410, 265, circle=False, rim_px=9)
        s.lg_rus=CS.logo_card_sticker("russia_flag.png", 165, 98, pad=8)
        s.lg_usa=CS.logo_card_sticker("usa_flag.png", 165, 98, pad=8)
        s.f_big=GS._font("Fredoka",700,64)
        s.f_hdr=GS._font("Fredoka",700,56)
        s.callout_offset=(0.0, 290.0)
    def screen_px(s,view,t): return 480.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bob=math.sin(dt*3.1)*5.5
        u1=GS._spring(dt-0.15)
        if u1>0.02:
            SA.draw_img(cv,s.lg_rus,275,305+bob,scale=u1,rot_deg=-2.0,al=al)
            CS.draw_pill_label(cv,"RUSSIA",275,415+bob*0.4,s.f_hdr,(255,115,105),(10,18,34),(255,95,85),al=al*u1,pad_x=24,pad_y=10)
            SA.draw_img(cv,s.lg_usa,805,305-bob,scale=u1,rot_deg=2.0,al=al)
            CS.draw_pill_label(cv,"ALASKA",805,415-bob*0.4,s.f_hdr,(80,235,255),(10,18,34),(60,235,255),al=al*u1,pad_x=24,pad_y=10)
        dt4=t-s.t_l04
        if dt4<=0:
            SA.draw_img(cv,s.im_aer,W/2,1065+bob,scale=u1*(1.0+0.02*math.sin(dt*3.5)),rot_deg=-1.8,al=al)
            GS._cstr(cv,"TWO TINY ISLANDS",W/2,1258+bob*0.4,s.f_big,(255,230,55),al*u1,outline_w=14.0)
        else:
            u2=GS._spring(dt4)
            SA.draw_img(cv,s.im_vil,W/2,1065+bob,scale=u2*(1.0+0.02*math.cos(dt*3.5)),rot_deg=1.8,al=al)
            GS._cstr(cv,"3.8 KM ICE GAP",W/2,1258+bob*0.4,s.f_big,(80,245,255),al*u2,outline_w=14.0)

class WinterIceBridgeBlockFX(gt.Actor):
    """Beat 3 (L05-L06): Curved Winter Sea-Ice Channel Splines + Giant 64px Pill Banners!"""
    z=17; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l06,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","ice_bridge"); s.t_l06=t_l06; s.fo=fo
        s.f_big=GS._font("Fredoka",700,64)
        s.f_hdr=GS._font("Fredoka",700,58)
        s.callout_offset=(0.0, 270.0)
    def screen_px(s,view,t): return 460.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        x0,y0=_sc(view,BIG_SHORE); x1,y1=_sc(view,LIT_SHORE)
        mx,my=(x0+x1)/2.0,(y0+y1)/2.0
        u_ice=GS._ee(clamp(dt/0.90))
        for lane in (-2,-1,0,1,2):
            ly_off=lane*36.0
            c_pts=_catmull([
                (x0-10, y0+ly_off*0.7),
                (x0+(x1-x0)*0.33, y0+ly_off+18.0*math.sin(lane+1)),
                (x0+(x1-x0)*0.67, y1+ly_off-18.0*math.cos(lane+1)),
                (x1+10, y1+ly_off*0.7)
            ], n_seg=6)
            pa_c=skia.Path(); pa_c.moveTo(*c_pts[0])
            for qx,qy in c_pts[1:]: pa_c.lineTo(qx,qy)
            CS.draw_progressive_path(cv,pa_c,u_ice,col=(175,242,255),core_w=6.5 if lane==0 else 4.5,glow_w=24.0 if lane==0 else 16.0,al=0.92*al,show_head=(lane==0 and u_ice<0.98))
        for k_i in range(5):
            ix=x0+(x1-x0)*((k_i+0.5)/5.0)
            iy=my+32.0*math.sin(k_i*1.9+dt*2.8)
            if ix<=x0+(x1-x0)*u_ice:
                cv.drawCircle(ix,iy,8+3*math.sin(dt*5.0+k_i),PR.P((255,255,255),0.95*al))
        CS.draw_pill_label(cv,"WINTER ICE BRIDGE",W/2,365,s.f_hdr,(195,248,255),(10,22,40),(120,235,255),al=al*GS._spring(dt-0.15),pad_x=32,pad_y=14)

        dt6=t-s.t_l06
        if dt6>0:
            u_bd=GS._ee(clamp(dt6/0.65))
            cv.drawLine(mx,my-240*u_bd,mx,my+240*u_bd,_st((0,0,0),0.70*al,18.0,4))
            cv.drawLine(mx,my-240*u_bd,mx,my+240*u_bd,_st((255,48,42),0.98*al,9.5))
            if dt6>0.35:
                u_x=GS._spring(dt6-0.35)
                r_x=50.0*u_x*(1.0+0.06*math.sin(dt6*6.0))
                for c_,wd in (((255,255,255),24.0),((235,38,38),14.0)):
                    q=_st(c_,al,wd); cv.drawLine(mx-r_x,my-r_x,mx+r_x,my+r_x,q); cv.drawLine(mx-r_x,my+r_x,mx+r_x,my-r_x,q)
                CS.draw_pill_label(cv,"ICE WALK BLOCKED ❌",W/2,1115,s.f_hdr,(255,255,255),(195,28,32),(255,255,255),al=al*u_x,pad_x=32,pad_y=14)
                GS._cstr(cv,"CLOSED BORDER",W/2,1255,s.f_big,(255,230,55),al*u_x,outline_w=14.0)

class DateLineTimeTravelFX(gt.Actor):
    """Beat 4 (L07-L08): Open-Map Curved International Date Line + Giant Centered 64-74px Time-Jump Callouts!"""
    z=20; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l08,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","dateline_fx"); s.t_l08=t_l08; s.fo=fo
        s.lg_rus=CS.logo_card_sticker("russia_flag.png", 175, 105, pad=8)
        s.lg_usa=CS.logo_card_sticker("usa_flag.png", 175, 105, pad=8)
        s.f_big=GS._font("Fredoka",700,68)
        s.f_hdr=GS._font("Fredoka",700,58)
        s.callout_offset=(0.0, 260.0)
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_dl=GS._ee(clamp(dt/0.95))
        d_pts=[_sc(view,p) for p in DATELINE_SPINE]
        pa_d=skia.Path(); pa_d.moveTo(*d_pts[0])
        for q in d_pts[1:]: pa_d.lineTo(*q)
        CS.draw_progressive_path(cv,pa_d,u_dl,col=(255,214,45),core_w=9.5,glow_w=32.0,al=al,show_head=(u_dl<0.98))
        CS.draw_pill_label(cv,"INT. DATE LINE",W/2,365,s.f_hdr,(255,230,55),(10,18,34),(255,214,45),al=al*GS._spring(dt-0.15),pad_x=32,pad_y=14)

        dt8=t-s.t_l08
        if dt8>0:
            u_c=GS._spring(dt8)
            bob=math.sin(dt*3.1)*5.5
            SA.draw_img(cv,s.lg_rus,285,935+bob,scale=u_c,rot_deg=-2.0,al=al)
            SA.draw_img(cv,s.lg_usa,795,935-bob,scale=u_c,rot_deg=2.0,al=al)
            CS.draw_pill_label(cv,"SUN 9AM vs SAT 12PM",W/2,1105,s.f_hdr,(255,255,255),(14,24,44),(255,214,45),al=al*u_c,pad_x=30,pad_y=14)
            CS.draw_pill_label(cv,"21 HOURS AHEAD!",W/2,1235,s.f_hdr,(255,230,55),(195,28,32),(255,214,45),al=al*u_c,pad_x=30,pad_y=12)

class DiomedePayoffFX(gt.Actor):
    """L09 Wide Bering Strait Payoff with pinpoint reticle on the 3.8 km Diomede gap."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=False
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","diom_payoff"); s.fo=fo
        s.f_tag=GS._font("Fredoka",700,54)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=GS._ee(clamp(dt/0.75))
        cx,cy=_sc(view,DIOM_CENTER)
        CS.draw_sniper_reticle(cv,cx,cy,r=68.0*u,al=al,col=(60,235,255),rot_deg=dt*45.0)
        CS.draw_pill_label(cv,"3.8 KM GAP • +21 HR JUMP",W/2,1155,s.f_tag,(255,214,45),(10,18,34),(60,235,255),al=al*u,pad_x=28,pad_y=12)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(60,235,255); GRN=(45,245,175)
NUM=("scr",0.5,0.255)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.12,col=(255,188,52),fi=0.01,fo=0.01,tag="clarity"))

# --- L01-L02 Opening Regional Hook (82 km Bering Strait between Alaska & Russia):
A.append(CS.ProgressivePerimeterFX(0.0,b("L02",0.08),[RUS_JAW],col=RED,fill_a=0.0,core=5.5,glow=18,trace_dur=0.55,tag="open_rus"))
A.append(CS.ProgressivePerimeterFX(0.0,b("L02",0.08),[USA_JAW],col=CYAN,fill_a=0.0,core=5.5,glow=18,trace_dur=0.55,tag="open_usa"))
A.append(GM.CountryLabel(-1.0,1.40,"BERING STRAIT",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=DIOM_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(K.OpenRing(on("L01",7),b("L01",0.1),DIOM_CENTER,r=82,col=RED,w=8))
A.append(FX.HeroFocus(0.0,b("L02",0.08),DIOM_RINGS,dim=0.0,ring=False,closed=True,col=RED,core=3.0,glow=12,tag="hook"))
A.append(BeringStraitWideFX(0.0,b("L02",0.08),tag="bering_wide"))
A.append(DistLine(on("L02",5),b("L02",0.08),RUSSIA_CAPE,ALASKA_CAPE,sub_lbl="82 KM BERING STRAIT",side=-1,tag="d_82km"))
A.append(GM.CountryLabel(on("L02",1,0.04),b("L02",-0.05),"Alaska",("scr",0.72,0.24),cap=0.028,tilt=-4.0,stagger=0.03,word=("L02",1),beat_end=b("L02"),
                         arrow=dict(to=ALASKA_CAPE,off=(0,-18),bend=0.22,w=5,head=18)))
A.append(GM.CountryLabel(on("L02",3,0.04),b("L02",-0.05),"Russia",("scr",0.28,0.24),cap=0.028,tilt=-4.0,stagger=0.03,word=("L02",3),beat_end=b("L02"),
                         arrow=dict(to=RUSSIA_CAPE,off=(0,-18),bend=-0.22,w=5,head=18)))

# --- Beat 2 (L03-L04 Zoom into Big Diomede & Little Diomede Separated by 3.8 km / ~4 km): Steady hold on `diom13_hr`
A.append(CS.ProgressivePerimeterFX(a("L03",0.85),b("L08",0.08),[BIG_DIOM_RING],col=RED,fill_a=0.08,core=5.5,glow=18,trace_dur=0.55,tag="p_big"))
A.append(CS.ProgressivePerimeterFX(a("L03",0.85),b("L08",0.08),[LIT_DIOM_RING],col=CYAN,fill_a=0.08,core=5.5,glow=18,trace_dur=0.55,tag="p_lit"))
A.append(FX.HeroFocus(on("L03",6),b("L08",0.08),DIOM_RINGS,dim=0.12,ring=True,closed=True,col=YEL,tag="diom_hero"))
A.append(DiomedePinchFX(a("L03",0.85),b("L04",0.08),a("L04",0.0),tag="diom_pinch"))
A.append(DistLine(on("L04",4),b("L04",0.08),BIG_SHORE,LIT_SHORE,sub_lbl="3.8 KM ICE GAP",side=-1,tag="d_4km"))

# --- Beat 3 (L05-L06 Winter Sea-Ice Bridge & Closed Military Border): Steady hold on `diom13_hr`
A.append(WinterIceBridgeBlockFX(a("L05",0.05),b("L06",0.08),a("L06",0.0),tag="ice_bridge"))

# --- Beat 4 (L07-L08 International Date Line & +21 Hours Time Jump): Steady hold on `diom13_hr`
A.append(DateLineTimeTravelFX(a("L07",0.05),b("L08",0.08),a("L08",0.0),tag="dateline_fx"))
A.append(GM.BigNum(on("L08",11),w("L08",14,-0.05),"+21 HRS",NUM,170,col=YEL,word=("L08",11),beat_end=b("L08")))

# --- L09 Payoff & Seamless Loop Return to Bering Strait Wide View (U0)
A.append(DiomedePayoffFX(a("L09",0.15),w("L09",10,0.05),tag="diom_payoff"))
A.append(FX.HeroFocus(w("L09",4,-0.06),w("L09",10,0.15),DIOM_RINGS,dim=0.14,ring=True,closed=True,col=CYAN,tag="payoff"))
A.append(CS.ProgressivePerimeterFX(w("L09",10,0.05),TOT+1.0,[RUS_JAW],col=RED,fill_a=0.0,core=5.5,glow=18,trace_dur=0.45,tag="loop_rus"))
A.append(CS.ProgressivePerimeterFX(w("L09",10,0.05),TOT+1.0,[USA_JAW],col=CYAN,fill_a=0.0,core=5.5,glow=18,trace_dur=0.45,tag="loop_usa"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"BERING STRAIT",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=DIOM_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(w("L09",10,0.05),TOT+0.5,DIOM_RINGS,dim=0.0,ring=False,closed=True,col=RED,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","strait / state / country names on their spoken word (rule K)"),
    ("BigNum","number","+21 hours time difference shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"BeringStraitWideFX","L03":"DiomedePinchFX","L04":"DiomedePinchFX",
    "L05":"WinterIceBridgeBlockFX","L06":"WinterIceBridgeBlockFX","L07":"DateLineTimeTravelFX",
    "L08":"DateLineTimeTravelFX","L09":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(islands|Diomede|bridge)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L09",word=4,tag="payoff")
PLACES=["Alaska","Russia","Bering Strait","Diomede"]
HISTORY={}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why are the US and Russia","only 4 km apart","at these two tiny islands?"],
    "L02":["Between Alaska and Russia","lies the 82 km","Bering Strait."],
    "L03":["Right in the middle sit","Big Diomede in Russia and","Little Diomede in America."],
    "L04":["Less than 4 km separates","a Russian military base","from an Alaskan village."],
    "L05":["Every winter, thick sea ice","freezes the channel into","a solid ice bridge."],
    "L06":["But crossing is forbidden,","with a military border","guarded through the ice."],
    "L07":["Even stranger, the","International Date Line","slices between the islands."],
    "L08":["Look from Little Diomede","on Saturday, and Russia is","21 hours ahead in Sunday."],
    "L09":["Two tiny islands,","a 4 km ice gap, and","21 hours of time travel."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","bering7_hr":"Arctic snow and sea-ice pack reflectance","bering10_hr":"Arctic tundra snow reflectance"}
SHARP_OK={"diom13_hr":"92% open Bering Strait water surrounding the two tiny Diomede islands; center island rock terrain has crisp std=26.9"}
COVER_OK={
    "bering7_hr":"wide Bering Strait frames over world4",
    "bering10_hr":"regional Bering Strait bridge frames",
    "diom13_hr":"close-up Diomede Islands frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("bering7_hr",4000,6000,0.08),
    ("bering10_hr",22000,32000,0.08),
    ("diom13_hr",125000,155000,0.08),
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("diomede-islands",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=32,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L09",4),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["US TO RUSSIA","3.8 KM APART"],hero="DiomedePinchFX + 3.8 km channel caliper + International Date Line",t=None,view=(-168.985,65.755,14.2),label="Diomede Islands",
           why="title: Why the US and Russia Are Only 3.8 km Apart at These Two Tiny Islands")
if __name__=="__main__": run(ep)
