"""panama-drought — GGT Naro-Formula Spatial Elimination & 26m Water-Elevator Build v14.4 (2026-10-28 KST), ~42.5 s, Track 1: Global Bottleneck + Map.
Upgraded per User Feedback (t645u-t646u, Zero Graphic Occlusion Audit):
1. Tight 42.5s Naro Pacing (`default_gap=0.05`, 7 lines, 100% facts preserved).
2. ZERO Occlusion of Map Graphics: every pill badge, flag card, and photo card is anchored in open land/water margins (`x=745..770, y=510..655` or `y=1015`) so the Panama Canal spine, Gatun Lake, the 82 km caliper, the 1881 red X, the climbing 3D ship, and the 5 stalled drought ships have 0% overlap!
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
for n in ("HeroFocus","DistLine","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","PanamaCanalRouteFX","SeaLevelFailureFX","PanamaLockElevatorProfileFX","GravityFlushDroughtFX","PanamaPayoffFX"):
    K.ROLL_SHAPES.add(n)

TRACK="geo"
COUNTRY="PAN"
DIRECT_OPEN=True
LENGTH_WHY="42s @GeoGlobeTales Naro-formula pacing: tight 0.05s gaps + steady holds for 1881 sea-level failure, 26m Gatun Lake elevator, and 200M liter gravity flush"
OPENING_STYLE=dict(
    flag="opens over Panama (420 km) with the glowing 82 km Panama Canal corridor linking the Atlantic and Pacific Oceans",
    focus="82 km Panama Canal corridor from Gatun Locks through Gatun Lake and Culebra Cut to Miraflores Locks",
    camera="opens over Panama (-79.75E 9.15N, 420 km), dives into Gatun Lake & Culebra Cut (25 km), and pulls back to the 420 km Isthmus view"
)
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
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
    (1.40, w("L02", 11, 0.0), V(-79.75, 9.15, 370.0), "drift"),      # L01-L02(part 1) STEADY hold on 82 km Panama shortcut
    (w("L02", 11, 0.0), w("L02", 13, 0.0), V(-79.76, 9.14, 25.5), "move"), # Crisp 1.06s dive into Panama Canal corridor (gatun13_hr)
    (w("L02", 13, 0.0), b("L02", 0.04), V(-79.76, 9.14, 24.8), "drift"),   # L02(part 2) STEADY hold for 1881 Sea-Level Trench Failure
    (b("L02", 0.04), b("L04", 0.04), V(-79.78, 9.15, 23.5), "drift"),# L03-L04 STEADY hold for 26m Gatun Lake & 3 Lock Elevators
    (b("L04", 0.04), b("L06", 0.04), V(-79.78, 9.15, 25.0), "drift"),# L05-L06 STEADY hold for 200M Liters Flush & $4M Drought Queue
    (b("L06", 0.04), w("L07", 8, -0.25), V(-79.75, 9.15, 405.0), "move"),# Smooth pull-out to Panama payoff
    (w("L07", 8, -0.25), w("L07", 11, 0.20), V(-79.75, 9.15, 395.0), "drift"),# Settled payoff on 'mountain lake'
    (w("L07", 11, 0.20), TOT-0.08, U0, "move"),
    (TOT-0.08, TOT, U0, "drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 Actors (Strict >= 36px Mobile Typography!)
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class DistLine(gt.Actor):
    """Giant-typography laser caliper (54 px distance + 46 px pill sub-label) offset into open water so the 82 km caliper is 100% uncovered."""
    z=18; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,sub_lbl="82 KM SHORTCUT",fo=0.25,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.sub_lbl=sub_lbl
        s.font=skia.Font(K._tf("Fredoka",700),54); s.txt=f"{s.km:,} km"
        s.f_sub=GS._font("Fredoka",700,46)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=FX._ee(gt.clamp(dt/0.35)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q)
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
        if u>0.25:
            k=gt.clamp((u-0.25)/0.30); mx,my=(x0+x1)/2,(y0+y1)/2
            GS._cstr(cv,s.txt,mx+145,my-95,s.font,(255,230,55),al*k,outline_w=12.0)
            if s.sub_lbl:
                CS.draw_pill_label(cv,s.sub_lbl,W/2,1015,s.f_sub,(255,255,255),(10,18,34),(255,214,45),al=al*k,pad_x=22,pad_y=8)

class PanamaCanalRouteFX(gt.Actor):
    """Beat 1 (L01): 82 km Panama Canal shortcut linking the Atlantic & Pacific Oceans with Panama flag card at (250, 740) and pill at (W/2, 1015) so the canal & ring are 100% uncovered!"""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","pan_route"); s.fo=fo
        s.lg_pan=CS.logo_card_sticker("panama_flag.png", 155, 92, pad=8)
        s.f_sub=GS._font("Fredoka",700,46)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_r=GS._ee(clamp(dt/1.00))
        pts=[_sc(view,p) for p in CANAL_SPINE]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        CS.draw_progressive_path(cv,pa,u_r,col=(60,235,255),core_w=6.5,glow_w=22.0,al=al,show_head=(u_r<0.98))
        u_fl=GS._spring(dt-0.25)
        bob=math.sin(dt*3.0)*5.0
        if u_fl>0.02:
            SA.draw_img(cv,s.lg_pan,250,740+bob,scale=u_fl,rot_deg=-2.0+math.sin(dt*2.3)*1.5,al=al)
            CS.draw_pill_label(cv,"ATLANTIC TO PACIFIC",W/2,1015+bob*0.3,s.f_sub,(60,235,255),(10,18,34),(60,235,255),al=al*u_fl,pad_x=24,pad_y=8)

class SeaLevelFailureFX(gt.Actor):
    """Beat 2 (L02 second half): Naro-Style Elimination — Why a Flat Sea-Level Canal Failed in 1881 (pill in upper-right clear zone (745, 595) so CANAL_SPINE is 100% uncovered!)."""
    z=16; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_x,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","sealevel_fail"); s.t_x=t_x; s.fo=fo
        s.f_hdr=GS._font("Fredoka",700,46)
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
        dt_x=t-s.t_x
        if dt_x>0:
            u_x=GS._spring(dt_x)
            r_x=48.0*u_x*(1.0+0.06*math.sin(dt_x*6.0))
            CS.draw_red_x_stamp(cv,mx,my,r=r_x,al=al)
            CS.draw_pill_label(cv,"SEA-LEVEL FAILED",745,595,s.f_hdr,(255,255,255),(195,28,32),(255,214,45),al=al*u_x,pad_x=24,pad_y=10)

class PanamaLockElevatorProfileFX(gt.Actor):
    """Beat 3 (L03-L04):
    - Stage 1 (L03): Emerald Gatun Lake elevation glow + '+26m GATUN LAKE' pill in upper-right clear zone at (755, 595)
    - Stage 2 (L04): The ONE real photo (`gatun_locks_ship_real.jpg` at (765, 505)) + '3 LOCK ELEVATORS' pill at (755, 650) + 3D `ship.png` climbing along `CANAL_SPINE` (100% uncovered)!"""
    z=20; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l04,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","lock_profile"); s.t_l04=t_l04; s.fo=fo
        s.im_lk=CS.archival_sticker("gatun_locks_ship_real.jpg", 340, 214, circle=False, rim_px=8)
        s.f_hdr=GS._font("Fredoka",700,46)
        s.callout_offset=(0.0, 260.0)
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_in=GS._ee(clamp(dt/0.70))
        pts=[_sc(view,p) for p in CANAL_SPINE]
        pa_e=skia.Path(); pa_e.moveTo(*pts[0])
        for qx,qy in pts[1:]: pa_e.lineTo(qx,qy)
        cv.drawPath(pa_e,_st((45,245,175),0.32*al*u_in,68.0,18))
        CS.draw_progressive_path(cv,pa_e,u_in,col=(45,245,175),core_w=9.5,glow_w=30.0,al=al,show_head=(u_in<0.98))

        pm=skia.PathMeasure(pa_e,False); L_e=pm.getLength()
        if L_e>10:
            ph_s=((dt*0.28)%1.0)*u_in
            pt_s=pm.getPosTan(float(L_e*ph_s))
            if pt_s:
                pos,tan=pt_s
                CS.draw_cargo_ship_topdown(cv,float(pos.x()),float(pos.y()),math.degrees(math.atan2(tan.y(),tan.x())),t,scale=1.18,al=al,wake=True)

        bob=math.sin(dt*3.1)*5.0
        dt4=t-s.t_l04
        if dt4<=0:
            CS.draw_pill_label(cv,"+26m GATUN LAKE",755,645,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*GS._spring(dt-0.12),pad_x=24,pad_y=10)
        else:
            u4=GS._spring(dt4)
            SA.draw_img(cv,s.im_lk,765,505+bob,scale=u4*(1.0+0.02*math.sin(dt*3.4)),rot_deg=-1.8,al=al)
            CS.draw_pill_label(cv,"3 LOCK ELEVATORS",755,650+bob*0.3,s.f_hdr,(80,245,255),(10,22,38),(60,235,255),al=al*u4,pad_x=24,pad_y=10)

class GravityFlushDroughtFX(gt.Actor):
    """Beat 4 (L05-L06):
    - Stage 1 (L05): Pure on-map 200M Liters Gravity Flush pulses draining from Gatun Lake toward both oceans + 'ZERO PUMPS - GRAVITY' pill in upper-right clear zone at (745, 595)
    - Stage 2 (L06): Pure on-map Drought Queue of 5 large 1.22x 3D `ship.png` vessels queued right inside the 25 km viewport + '$4M DROUGHT AUCTION' crimson pill in upper-right clear zone at (740, 595)!"""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l06,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","gravity_drought"); s.t_l06=t_l06; s.fo=fo
        s.f_hdr=GS._font("Fredoka",700,44)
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

        dt6=t-s.t_l06
        if dt6<=0:
            CS.draw_pill_label(cv,"ZERO PUMPS - GRAVITY",740,595,s.f_hdr,(80,245,255),(10,22,40),(60,235,255),al=al*GS._spring(dt-0.12),pad_x=22,pad_y=10)
        else:
            u6=GS._spring(dt6)
            q_pts=[(-79.855,9.235),(-79.820,9.198),(-79.785,9.158),(-79.748,9.120),(-79.712,9.086)]
            for idx,qp in enumerate(q_pts):
                qx,qy=_sc(view,qp)
                ui=GS._spring(dt6-idx*0.07)
                if ui>0.02:
                    ph_w=(dt6*1.4+idx*0.22)%1.0
                    cv.drawCircle(qx,qy,18.0+32.0*ph_w,_st((255,95,45),0.75*al*(1.0-ph_w)*ui,3.5))
                    CS.draw_cargo_ship_topdown(cv,qx+math.sin(dt*2.4+idx)*4.0,qy,42.0,t,scale=1.22*ui,al=al,wake=False)
            CS.draw_pill_label(cv,"$4M DROUGHT AUCTION",740,595,s.f_hdr,(255,255,255),(195,28,32),(255,214,45),al=al*u6,pad_x=22,pad_y=10)

class PanamaPayoffFX(gt.Actor):
    """L07 Wide Panama Isthmus Payoff (pill at y=1015 below CANAL_SPINE!)."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=False
    def __init__(s,t0,t1,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","pan_payoff"); s.fo=fo
        s.f_tag=GS._font("Fredoka",700,46)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=GS._ee(clamp(dt/0.65))
        CS.draw_pill_label(cv,"82 KM CANAL - +26m CLIMB",W/2,1015,s.f_tag,(255,214,45),(10,18,34),(80,250,175),al=al*u,pad_x=28,pad_y=10)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); ORG=(255,165,45); RED=(235,65,50); CYAN=(60,235,255); GRN=(45,245,175)
NUM=("scr",0.56,0.23)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.15,col=(255,210,120),fi=0.01,fo=0.01,tag="clarity"))

# --- L01-L02(part 1) Opening Regional Hook (Panama & 82 km Canal Shortcut):
A.append(GS.StateFillFX(0.0,w("L02",11,0.0),["PAN"],col=ORG,fill_a=0.40,core=6.0,glow=22,stagger=0.0,tag="open_pan"))
A.append(GM.CountryLabel(-1.0,1.40,"PANAMA",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=PAN_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(K.OpenRing(on("L01",6),b("L01",0.05),PAN_CENTER,r=82,col=YEL,w=8))
A.append(FX.HeroFocus(0.0,w("L02",11,0.0),[CANAL_RING],dim=0.0,ring=False,closed=True,col=CYAN,core=3.0,glow=12,tag="hook"))
A.append(PanamaCanalRouteFX(0.0,b("L01",0.05),tag="pan_route"))
A.append(DistLine(a("L02",0.08),w("L02",11,0.0),ATL_END,PAC_END,sub_lbl="82 KM SHORTCUT",side=-1,tag="d_82km"))

# --- Beat 2 (L02 second half: Why a Flat Sea-Level Canal Failed in 1881): Steady hold on `gatun13_hr`
A.append(CS.ProgressivePerimeterFX(w("L02",13,0.0),b("L06",0.04),[CANAL_RING],col=YEL,fill_a=0.0,core=5.5,glow=18,trace_dur=0.55,tag="p_canal"))
A.append(CS.ProgressivePerimeterFX(a("L03",0.04),b("L06",0.04),[LAKE_RING],col=GRN,fill_a=0.10,core=5.5,glow=18,trace_dur=0.55,tag="p_lake"))
A.append(FX.HeroFocus(w("L02",13,0.0),w("L07",8,-0.06),[CANAL_RING,LAKE_RING],dim=0.10,ring=True,closed=True,col=YEL,tag="canal_hero"))
A.append(SeaLevelFailureFX(w("L02",13,0.0),b("L02",0.04),on("L02",15),tag="sealevel_fail"))
A.append(GM.BigNum(on("L02",14),b("L02",-0.05),"1881",NUM,170,col=RED,word=("L02",14),beat_end=b("L02")))

# --- Beat 3 (L03-L04 26m Gatun Lake & 3-Step Water Elevator Profile over Culebra Cut): Steady hold on `gatun13_hr`
A.append(GM.CountryLabel(on("L03",7,0.04),on("L03",9,-0.38),"Gatun Lake",("scr",0.28,0.22),cap=0.028,tilt=-4.0,stagger=0.03,word=("L03",7),beat_end=on("L03",9),
                         arrow=dict(to=GATUN_LAKE,off=(0,-18),bend=-0.22,w=5,head=18)))
A.append(GM.BigNum(on("L03",9),b("L03",-0.05),"26 m",("scr",0.72,0.28),145,col=GRN,word=("L03",9),beat_end=b("L03")))
A.append(PanamaLockElevatorProfileFX(a("L03",0.04),b("L04",0.04),a("L04",0.0),tag="lock_profile"))
A.append(GM.CountryLabel(on("L04",11,0.04),b("L04",-0.05),"Culebra Cut",("scr",0.63,0.43),cap=0.028,tilt=-4.0,stagger=0.03,word=("L04",11),beat_end=b("L04"),
                         arrow=dict(to=CULEBRA_CUT,off=(0,-18),bend=0.18,w=5,head=18)))

# --- Beat 4 (L05-L06 200 Million Liters Gravity Flush & $4M Drought Queue Auction): Steady hold on `gatun13_hr`
A.append(GM.BigNum(on("L05",6),w("L05",9,-0.05),"200M L",NUM,160,col=CYAN,word=("L05",6),beat_end=b("L05")))
A.append(GravityFlushDroughtFX(a("L05",0.04),b("L06",0.04),a("L06",0.0),tag="gravity_drought"))
A.append(GM.BigNum(on("L06",10),w("L06",13,-0.05),"$4M BID",NUM,155,col=YEL,word=("L06",10),beat_end=b("L06")))

# --- L07 Payoff & Seamless Loop Return to Panama Wide View (U0)
A.append(PanamaPayoffFX(w("L07",8,-0.06),w("L07",11,0.05),tag="pan_payoff"))
A.append(FX.HeroFocus(w("L07",8,-0.06),w("L07",11,0.15),[CANAL_RING],dim=0.12,ring=True,closed=True,col=GRN,tag="payoff"))
A.append(GS.StateFillFX(w("L07",11,0.05),TOT+1.0,["PAN"],col=ORG,fill_a=0.40,core=6.0,glow=22,stagger=0.0,tag="loop_pan"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"PANAMA",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=PAN_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(w("L07",11,0.05),TOT+0.5,[CANAL_RING],dim=0.0,ring=False,closed=True,col=CYAN,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / lake / mountain cut names on their spoken word (rule K)"),
    ("BigNum","number","1881 year, 26 m height, 200M liters volume, and $4M auction bid shown as big text (rule L3)"),
]
FOCUS={
    "L01":"PanamaCanalRouteFX","L02":"SeaLevelFailureFX",
    "L03":"PanamaLockElevatorProfileFX","L04":"PanamaLockElevatorProfileFX","L05":"GravityFlushDroughtFX",
    "L06":"GravityFlushDroughtFX","L07":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(Canal|Lake|shortcut)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L07",word=8,tag="payoff")
PLACES=["Panama","Gatun Lake","Culebra Cut"]
HISTORY={"L02":"1881 French sea-level excavation failure shown via red dashed BlockedRoute X over the modern canal corridor"}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why must giant cargo ships","climb 26 meters over land","to cross the Panama Canal?"],
    "L02":["France tried digging a flat","sea-level trench across this","82 km gap in 1881,","until landslides buried it."],
    "L03":["Instead, engineers dammed","a river to create","Gatun Lake 26 meters high."],
    "L04":["Three lock steps work","like water elevators, lifting","ships over the Culebra Cut."],
    "L05":["Zero pumps are used:","gravity flushes 200M liters","of fresh water per ship."],
    "L06":["So when drought hits,","ships wait weeks outside","or pay $4 million to pass."],
    "L07":["One 82 km shortcut,","powered entirely by rain","and a mountain lake."]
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
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L07",8),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["26M CLIMB","OVER PANAMA"],hero="PanamaLockElevatorProfileFX + 82 km Panama Canal corridor",t=None,view=(-79.76,9.14,24.8),label="Panama Canal",
           why="title: Why Ships Must Climb 26 Meters Over Land to Cross the Panama Canal")
if __name__=="__main__": run(ep)
