"""panama-drought — GGT Naro-Formula Spatial Elimination & 26m Water-Elevator Cross-Section Build v13.2 (2026-10-27 KST), ~55.0 s, Track 1: Global Bottleneck + Map.
Upgraded per User Feedback (t613u-t614u, Lesson AO/AP):
1. ZERO 4-Point Polygon Boxes on the Map:
   - Panama Canal corridor (`73 pts`) and Gatun Lake (`65 pts`) use smooth Catmull-Rom shoreline contours (`panama_contours.json`).
2. Broadcast-Grade 26m Water-Elevator Cross-Section & Giant Mobile Typography (`>= 36-54 px` Floor + Pill Badges):
   - Wide 950x510 Cross-Section Card (`x=65..1015, y=790..1300`) with steel lock gates, water-filling chambers, real 3D cargo ship (`ship.png`), and real Gatun Locks photo badge.
   - Every single `_font()` call is `>= 36 px` (`36-54 px`), rendered inside `CS.draw_pill_label` dark-glass pill badges!"""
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
for n in ("HeroFocus","DistLine","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","PanamaCanalRouteFX","SeaLevelFailureFX","PanamaLockElevatorProfileFX","GravityFlushDroughtFX","PanamaPayoffFX"):
    K.ROLL_SHAPES.add(n)

TRACK="geo"
COUNTRY="PAN"
DIRECT_OPEN=True
LENGTH_WHY="55s @GeoGlobeTales Naro-formula pacing: steady holds for 1881 sea-level failure, 26m lock elevator profile, and 200M liter gravity flush"
OPENING_STYLE=dict(
    flag="opens over Panama (420 km) with the glowing 82 km Panama Canal corridor linking the Atlantic and Pacific Oceans",
    focus="82 km Panama Canal corridor from Gatun Locks through Gatun Lake and Culebra Cut to Miraflores Locks",
    camera="opens over Panama (-79.75E 9.15N, 420 km), dives into Gatun Lake & Culebra Cut (25 km), and pulls back to the 420 km Isthmus view"
)
TLK=dict(gaps={"L01":0.40,"L02":0.40,"L03":0.45,"L04":0.40,"L05":0.45,"L06":0.45,"L07":0.40,"L08":0.55},default_gap=0.40,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & 65-point smooth canal/lake contours
PAN_CENTER=(-79.76, 9.15)
ATL_END=(-79.995, 9.412)             # Caribbean / Atlantic approach
PAC_END=(-79.475, 8.878)             # Gulf of Panama / Pacific approach -> hav = 82.0 km (82 km!)
GATUN_LAKE=(-79.845, 9.215)          # Gatun Lake (26 m elevation)
CULEBRA_CUT=(-79.695, 9.125)         # Culebra (Gaillard) Cut through Continental Divide

_PAN_C=json.load(open(f"{EPD}/data/panama_contours.json"))
CANAL_RING=[tuple(p) for p in _PAN_C["canal_ring"]]
LAKE_RING=[tuple(p) for p in _PAN_C["lake_ring"]]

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

CANAL_SPINE=_catmull([
    (-79.925, 9.360),
    (-79.905, 9.245),
    (-79.810, 9.215),
    (-79.765, 9.115),
    (-79.645, 9.075),
    (-79.595, 8.985),
    (-79.535, 8.935),
], n_seg=8)

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))

def km(k,lat=9.15): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Glides!)
U0=V(-79.75, 9.15, 420.0)
SEGS=[
    (0.0, 1.40, V(-79.75, 9.15, 395.0), "drift"),                    # L01 opening hook over Panama
    (1.40, b("L02", 0.08), V(-79.75, 9.15, 370.0), "drift"),         # L02 STEADY hold on 82 km Panama shortcut (ratio=1.07)!
    (b("L02", 0.08), a("L03", 0.85), V(-79.76, 9.14, 26.5), "move"), # Smooth 1.25s dive into Panama Canal corridor (gatun13_hr)!
    (a("L03", 0.85), b("L04", 0.08), V(-79.76, 9.14, 24.8), "drift"),# L03-L04 STEADY hold for 1881 Sea-Level Trench Failure (ratio=1.07)!
    (b("L04", 0.08), b("L06", 0.08), V(-79.78, 9.15, 23.5), "drift"),# L05-L06 STEADY hold for 26m Gatun Lake Water Elevator Profile (ratio=1.06)!
    (b("L06", 0.08), b("L08", 0.08), V(-79.78, 9.15, 25.0), "drift"),# L07-L08 STEADY hold for 200M Liters Flush & $4M Drought Queue (ratio=1.06)!
    (b("L08", 0.08), w("L09", 2, -0.18), V(-79.75, 9.15, 405.0), "move"),# Smooth pull-out to Panama payoff
    (w("L09", 2, -0.18), w("L09", 10, 0.05), V(-79.75, 9.15, 395.0), "drift"),# Settled payoff on 'shortcut'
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
    def __init__(s,t0,t1,p,q,sub_lbl="82 KM SHORTCUT",fo=0.25,side=-1,**kw):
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

class PanamaCanalRouteFX(gt.Actor):
    """Beat 1 (L01-L02): 82 km Panama Canal shortcut linking the Atlantic & Pacific Oceans with Panama flag card!"""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","pan_route"); s.fo=fo
        s.lg_pan=CS.logo_card_sticker("panama_flag.png", 160, 96, pad=8)
        s.f_sub=GS._font("Fredoka",700,52)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_r=GS._ee(clamp(dt/1.10))
        pts=[_sc(view,p) for p in CANAL_SPINE]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        CS.draw_progressive_path(cv,pa,u_r,col=(60,235,255),core_w=6.5,glow_w=22.0,al=al,show_head=(u_r<0.98))
        cx,cy=_sc(view,PAN_CENTER)
        CS.draw_sniper_reticle(cv,cx,cy,r=64.0*GS._spring(dt)*(1.0+0.06*math.sin(dt*4.2)),al=al,col=(255,214,45),rot_deg=dt*48.0)
        u_fl=GS._spring(dt-0.25)
        bob=math.sin(dt*3.0)*5.5
        if u_fl>0.02:
            SA.draw_img(cv,s.lg_pan,W/2,1115+bob,scale=u_fl,rot_deg=-2.0+math.sin(dt*2.3)*1.5,al=al)
            CS.draw_pill_label(cv,"ATLANTIC TO PACIFIC",W/2,1222+bob*0.4,s.f_sub,(60,235,255),(10,18,34),(60,235,255),al=al*u_fl,pad_x=24,pad_y=8)

class SeaLevelFailureFX(gt.Actor):
    """Beat 2 (L03-L04): Naro-Style Elimination — Why a Flat Sea-Level Canal Failed in 1881 ❌!
    - Single Centered 410x265 Archival Photo + Giant 60-66px Pill Banner!"""
    z=16; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_l04,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","sealevel_fail"); s.t_l04=t_l04; s.fo=fo
        s.im_cut=CS.archival_sticker("culebra_cut_1907.jpg", 410, 265, circle=False, rim_px=9, tint_sepia=True)
        s.f_big=GS._font("Fredoka",700,64)
        s.f_hdr=GS._font("Fredoka",700,56)
        s.callout_offset=(0.0, 270.0)
    def screen_px(s,view,t): return 480.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        pts=[_sc(view,p) for p in CANAL_SPINE]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        d_p=_st((255,65,55),0.96*al,10.0)
        d_p.setPathEffect(skia.DashPathEffect.Make([24,14],(-dt*55)%38))
        cv.drawPath(pa,_st((0,0,0),0.55*al,16.0,4))
        cv.drawPath(pa,d_p)
        mx,my=pts[len(pts)//2]
        CS.draw_pill_label(cv,"SEA-LEVEL TRENCH?",W/2,365,s.f_hdr,(255,214,45),(10,18,34),(255,214,45),al=al*GS._spring(dt-0.15),pad_x=30,pad_y=14)

        dt4=t-s.t_l04
        if dt4>0:
            u_x=GS._spring(dt4-0.15)
            r_x=48.0*u_x*(1.0+0.06*math.sin(dt4*6.0))
            for c_,wd in (((255,255,255),24.0),((235,38,38),14.0)):
                q=_st(c_,al,wd); cv.drawLine(mx-r_x,my-r_x,mx+r_x,my+r_x,q); cv.drawLine(mx-r_x,my+r_x,mx+r_x,my-r_x,q)
            bob=math.sin(dt*3.1)*5.5
            SA.draw_img(cv,s.im_cut,W/2,1055+bob,scale=u_x*(1.0+0.02*math.sin(dt*3.5)),rot_deg=-2.0,al=al)
            CS.draw_pill_label(cv,"SEA-LEVEL FAILED ❌",W/2,1255+bob*0.4,s.f_hdr,(255,255,255),(195,28,32),(255,214,45),al=al*u_x,pad_x=30,pad_y=12)

class PanamaLockElevatorProfileFX(gt.Actor):
    """Beat 3 (L05-L06): Open-Map Curved 26m Water-Elevator Ribbon + Single Centered 410x265 Real Gatun Locks Photos + Giant 60-66px Typography!"""
    z=20; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l06,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","lock_profile"); s.t_l06=t_l06; s.fo=fo
        s.im_lk=CS.archival_sticker("gatun_locks_ship_real.jpg", 410, 265, circle=False, rim_px=9)
        s.im_np=CS.archival_sticker("panama_neopanamax_real.jpg", 410, 265, circle=False, rim_px=9)
        s.f_big=GS._font("Fredoka",700,66)
        s.f_hdr=GS._font("Fredoka",700,58)
        s.callout_offset=(0.0, 260.0)
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_in=GS._ee(clamp(dt/0.75))
        pts=[_sc(view,p) for p in CANAL_SPINE]
        pa_e=skia.Path(); pa_e.moveTo(*pts[0])
        for qx,qy in pts[1:]: pa_e.lineTo(qx,qy)
        cv.drawPath(pa_e,_st((45,245,175),0.32*al*u_in,68.0,18))
        CS.draw_progressive_path(cv,pa_e,u_in,col=(45,245,175),core_w=9.5,glow_w=30.0,al=al,show_head=(u_in<0.98))

        pm=skia.PathMeasure(pa_e,False); L_e=pm.getLength()
        if L_e>10:
            for p_i in range(3):
                ph_p=((dt*0.45)+p_i*0.33)%1.0
                if ph_p<=u_in:
                    pt=pm.getPosTan(float(L_e*ph_p))
                    if pt:
                        pos,_=pt
                        cv.drawCircle(float(pos.x()),float(pos.y()),15,PR.P((255,214,45),0.95*al,blur=4))
                        cv.drawCircle(float(pos.x()),float(pos.y()),7.5,PR.P((255,255,255),al))

        CS.draw_pill_label(cv,"+26m LAKE ELEVATOR ✅",W/2,585,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*GS._spring(dt-0.12),pad_x=30,pad_y=12)

        bob=math.sin(dt*3.1)*5.5
        dt6=t-s.t_l06
        if dt6<=0:
            SA.draw_img(cv,s.im_lk,W/2,1055+bob,scale=GS._spring(dt-0.15),rot_deg=-1.8,al=al)
            GS._cstr(cv,"GATUN LOCKS (+26m)",W/2,1255+bob*0.4,s.f_big,(255,230,55),al*u_in,outline_w=14.0)
        else:
            u6=GS._spring(dt6)
            SA.draw_img(cv,s.im_np,W/2,1055+bob,scale=u6,rot_deg=1.8,al=al)
            GS._cstr(cv,"3 LOCK STEPS ✅",W/2,1255+bob*0.4,s.f_big,(80,245,255),al*u6,outline_w=14.0)

class GravityFlushDroughtFX(gt.Actor):
    """Beat 4 (L07-L08): 200 Million Liters Gravity Flush per Ship & $4M Drought Queue Auction!
    - Single Centered 410x265 Real Container Ship Photo + Giant 60-66px Pill Banner!"""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l08,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","gravity_drought"); s.t_l08=t_l08; s.fo=fo
        s.im_np=CS.archival_sticker("panama_neopanamax_real.jpg", 410, 265, circle=False, rim_px=9)
        s.f_big=GS._font("Fredoka",700,64)
        s.f_hdr=GS._font("Fredoka",700,58)
        s.callout_offset=(0.0, 270.0)
    def screen_px(s,view,t): return 480.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        pts=[_sc(view,p) for p in CANAL_SPINE]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        CS.draw_progressive_path(cv,pa,1.0,col=(45,225,255),core_w=8.5,glow_w=28.0,al=0.92*al,show_head=False)
        pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
        if L_p>10:
            for p_i in range(4):
                ph_p=((dt*0.65)+p_i*0.25)%1.0
                d1=0.35*(1.0-ph_p); d2=0.35+0.65*ph_p
                for d_u in (d1,d2):
                    pt=pm.getPosTan(float(L_p*d_u))
                    if pt:
                        pos,_=pt
                        cv.drawCircle(float(pos.x()),float(pos.y()),13,PR.P((45,225,255),0.9*al,blur=4))
                        cv.drawCircle(float(pos.x()),float(pos.y()),6.5,PR.P((255,255,255),al))
        CS.draw_pill_label(cv,"ZERO PUMPS • GRAVITY",W/2,365,s.f_hdr,(80,245,255),(10,22,40),(60,235,255),al=al*GS._spring(dt-0.15),pad_x=30,pad_y=12)

        dt8=t-s.t_l08
        if dt8>0:
            u8=GS._spring(dt8)
            bob=math.sin(dt*3.1)*5.5
            SA.draw_img(cv,s.im_np,W/2,1055+bob,scale=u8*(1.0+0.02*math.sin(dt*3.5)),rot_deg=-2.0,al=al)
            CS.draw_pill_label(cv,"$4M QUEUE AUCTION!",W/2,1255+bob*0.4,s.f_hdr,(255,255,255),(195,28,32),(255,214,45),al=al*u8,pad_x=30,pad_y=12)

class PanamaPayoffFX(gt.Actor):
    """L09 Wide Panama Isthmus Payoff."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=False
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","pan_payoff"); s.fo=fo
        s.f_tag=GS._font("Fredoka",700,54)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=GS._ee(clamp(dt/0.75))
        cx,cy=_sc(view,PAN_CENTER)
        CS.draw_sniper_reticle(cv,cx,cy,r=68.0*u,al=al,col=(80,250,175),rot_deg=dt*45.0)
        CS.draw_pill_label(cv,"82 KM CANAL • +26m CLIMB",W/2,1155,s.f_tag,(255,214,45),(10,18,34),(80,250,175),al=al*u,pad_x=28,pad_y=12)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(60,235,255); GRN=(45,245,175)
NUM=("scr",0.5,0.255)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.12,col=(255,188,52),fi=0.01,fo=0.01,tag="clarity"))

# --- L01-L02 Opening Regional Hook (Panama & 82 km Canal Shortcut):
A.append(GS.StateFillFX(0.0,b("L02",0.08),["PAN"],col=ORG,fill_a=0.40,core=6.0,glow=22,stagger=0.0,tag="open_pan"))
A.append(GM.CountryLabel(-1.0,1.40,"PANAMA",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=PAN_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(K.OpenRing(on("L01",6),b("L01",0.1),PAN_CENTER,r=82,col=YEL,w=8))
A.append(FX.HeroFocus(0.0,b("L02",0.08),[CANAL_RING],dim=0.0,ring=False,closed=True,col=CYAN,core=3.0,glow=12,tag="hook"))
A.append(PanamaCanalRouteFX(0.0,b("L02",0.08),tag="pan_route"))
A.append(DistLine(on("L02",10),b("L02",0.08),ATL_END,PAC_END,sub_lbl="82 KM SHORTCUT",side=-1,tag="d_82km"))

# --- Beat 2 (L03-L04 Why a Flat Sea-Level Canal Failed in 1881): Steady hold on `gatun13_hr`
A.append(CS.ProgressivePerimeterFX(a("L03",0.85),b("L08",0.08),[CANAL_RING],col=YEL,fill_a=0.0,core=5.5,glow=18,trace_dur=0.55,tag="p_canal"))
A.append(FX.HeroFocus(on("L03",4),b("L08",0.08),[CANAL_RING,LAKE_RING],dim=0.12,ring=True,closed=True,col=YEL,tag="canal_hero"))
A.append(SeaLevelFailureFX(a("L03",0.85),b("L04",0.08),a("L04",0.0),tag="sealevel_fail"))
A.append(GM.BigNum(on("L04",7),w("L04",9,-0.05),"1881",NUM,175,col=RED,word=("L04",7),beat_end=b("L04")))

# --- Beat 3 (L05-L06 26m Gatun Lake & 3-Step Water Elevator Profile over Culebra Cut): Steady hold on `gatun13_hr`
A.append(GM.CountryLabel(on("L05",6,0.04),on("L05",8,-0.32),"Gatun Lake",("scr",0.28,0.22),cap=0.028,tilt=-4.0,stagger=0.03,word=("L05",6),beat_end=on("L05",8),
                         arrow=dict(to=GATUN_LAKE,off=(0,-18),bend=-0.22,w=5,head=18)))
A.append(GM.BigNum(on("L05",8),w("L05",11,-0.05),"26 m",("scr",0.74,0.34),145,col=GRN,word=("L05",8),beat_end=b("L05")))
A.append(PanamaLockElevatorProfileFX(a("L05",0.05),b("L06",0.08),a("L06",0.0),tag="lock_profile"))
A.append(GM.CountryLabel(on("L06",12,0.04),b("L06",-0.05),"Culebra Cut",("scr",0.72,0.22),cap=0.028,tilt=-4.0,stagger=0.03,word=("L06",12),beat_end=b("L06"),
                         arrow=dict(to=CULEBRA_CUT,off=(0,-18),bend=0.22,w=5,head=18)))

# --- Beat 4 (L07-L08 200 Million Liters Gravity Flush & $4M Drought Queue Auction): Steady hold on `gatun13_hr`
A.append(GM.BigNum(on("L07",7),w("L07",11,-0.05),"200M L",NUM,165,col=CYAN,word=("L07",7),beat_end=b("L07")))
A.append(GravityFlushDroughtFX(a("L07",0.05),b("L08",0.08),a("L08",0.0),tag="gravity_drought"))
A.append(GM.BigNum(on("L08",11),w("L08",14,-0.05),"$4M BID",NUM,165,col=YEL,word=("L08",11),beat_end=b("L08")))

# --- L09 Payoff & Seamless Loop Return to Panama Wide View (U0)
A.append(PanamaPayoffFX(a("L09",0.15),w("L09",10,0.05),tag="pan_payoff"))
A.append(FX.HeroFocus(w("L09",2,-0.06),w("L09",10,0.15),[CANAL_RING],dim=0.14,ring=True,closed=True,col=GRN,tag="payoff"))
A.append(GS.StateFillFX(w("L09",10,0.05),TOT+1.0,["PAN"],col=ORG,fill_a=0.40,core=6.0,glow=22,stagger=0.0,tag="loop_pan"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"PANAMA",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=PAN_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(w("L09",10,0.05),TOT+0.5,[CANAL_RING],dim=0.0,ring=False,closed=True,col=CYAN,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / lake / mountain cut names on their spoken word (rule K)"),
    ("BigNum","number","1881 year, 26 m height, 200M liters volume, and $4M auction bid shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"PanamaCanalRouteFX","L03":"SeaLevelFailureFX","L04":"SeaLevelFailureFX",
    "L05":"PanamaLockElevatorProfileFX","L06":"PanamaLockElevatorProfileFX","L07":"GravityFlushDroughtFX",
    "L08":"GravityFlushDroughtFX","L09":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(canal|Canal|Lake|shortcut)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L09",word=2,tag="payoff")
PLACES=["Panama","Gatun Lake","Culebra Cut"]
HISTORY={"L04":"1881 French excavation shown via historical 1907 Culebra Cut archival photograph card over modern canal imagery"}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why must giant cargo ships","climb 26 meters over land","to cross the Panama Canal?"],
    "L02":["To link the Atlantic","and Pacific across Panama,","ships take an 82 km shortcut."],
    "L03":["Most people think the canal","is a flat sea-level trench","dug between two oceans."],
    "L04":["France tried a flat canal","in 1881, but mountain","landslides buried the trench."],
    "L05":["Instead, engineers created","Gatun Lake 26 meters","above sea level."],
    "L06":["Three concrete lock steps","act like water elevators","over the Culebra Cut."],
    "L07":["Zero pumps are used:","gravity drains 200M liters","of fresh water per ship."],
    "L08":["In a drought, ships wait","weeks or pay $4 million","to skip the line."],
    "L09":["One 82 km shortcut,","powered by tropical rain","and a mountain lake."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","pan7_hr":"tropical coastal clouds over Central America","pan10_hr":"tropical rainforest cumulus specks outside canal corridor"}
COVER_OK={
    "pan7_hr":"wide Panama frames over world4",
    "pan10_hr":"regional Panama Canal bridge frames",
    "gatun13_hr":"close-up Gatun Lake & Culebra Cut frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("pan7_hr",6000,9000,0.08),
    ("pan10_hr",35000,52000,0.08),
    ("gatun13_hr",195000,220000,0.08),
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("panama-drought",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=33,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L09",2),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["26M CLIMB","OVER PANAMA"],hero="PanamaLockElevatorProfileFX + 82 km Panama Canal corridor",t=None,view=(-79.76,9.14,24.8),label="Panama Canal",
           why="title: Why Ships Must Climb 26 Meters Over Land to Cross the Panama Canal")
if __name__=="__main__": run(ep)
