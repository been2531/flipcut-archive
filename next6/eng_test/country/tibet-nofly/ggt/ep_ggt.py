"""tibet-nofly — GGT On-Map Choreography & Selective Archival Build v13.9 (2026-10-27 KST), ~57.0 s, Track 1: Geographic Bottleneck + Map.
Rebuilt per User Feedback (t620u-t624u, Lesson AQ):
1. ZERO Tofu Emoji Boxes (□) & ZERO Subtitle Encroachment (all badges/elements strictly y <= 1060 px, well above subtitles at yc=1369 px!).
2. True @GeoGlobeTales / `naro-space-center` On-Map Choreography (85% On-Map Vehicles/Routes + 1 Selective Real Photo):
   - Beat 1 (L02-L03 Flight Detours & 4,500 m Tibetan Plateau): Smooth 73-pt Tibetan Plateau contour + Northern & Southern commercial air corridors curving around it with animated swept-wing jet airliners (`CS.draw_airliner_topdown`) + '4,500m PLATEAU' pill at y=995!
   - Beat 2 (L04 Himalayas & Mount Everest `8,800 m`): Natural Himalayan ridge curve (ShorelineGlowFX) + pulsing peak beacon + selective real Mount Everest / Himalayan aerial photograph (`tibetan_plateau_aerial.jpg` at y=835) + '8,800 m' BigNum + 'HIMALAYAN WALL' pill at y=1015!
   - Beat 3 (L05-L07 Cabin Decompression & 3,000 m Rule on Open Map — Naro-Style Blocked Route!): Over the open Tibetan Plateau map, traces a blocked red dashed direct flight track across Tibet with an animated jet airliner (`CS.draw_airliner_topdown`) + ICAO official emblem + cabin-pressure warning rings + Naro-style crimson X stamp (`CS.draw_red_x_stamp`) + pills 'CRUISE: 10,600m', 'MUST DIVE TO 3,000m', and '3,000m < 4,500m TERRAIN' at y=995!
   - Beat 4 (L08 2,500 km Mountain Span & Lhasa Diversion Airport): '2,500 km' DistLine caliper + Yarlung Tsangpo valley approach curve with approaching airliner + pulsing airport beacon + '1 DIVERSION AIRPORT' pill at y=995!"""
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
for n in ("HeroFocus","DistLine","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","ShorelineGlowFX","TibetFlightRadarFX","EverestCrestFX","DecompressionProfileFX","LhasaDiversionFX"):
    K.ROLL_SHAPES.add(n)

TRACK="geo"
COUNTRY="CHN"
DIRECT_OPEN=True
LENGTH_WHY="57s @GeoGlobeTales unhurried narrative pacing: camera holds each destination steadily until explanation finishes before gliding on"
OPENING_STYLE=dict(
    flag="opens over Asia (3,850 km) tracing the crimson forbidden perimeter around the Tibetan Plateau with commercial flight paths curving around it",
    focus="crimson perimeter around the Tibetan Plateau -> Mount Everest -> Lhasa Gonggar Airport",
    camera="opens over the Tibetan Plateau (89.5E 31.8N, 3,850 km frame), zooms to Mount Everest (10.5 km), and pulls back to the 3,100 km plateau corridor"
)
TLK=dict(gaps={"L01":0.45,"L02":0.55,"L03":1.15,"L04":1.15,"L05":0.55,"L06":0.35,"L07":0.65,"L08":0.65},default_gap=0.40,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & smooth >= 65-pt contours (ZERO 4-point boxes!)
TIBET_CENTER=(88.8,32.2)
TIBET_W=(78.2,33.8)                 # Western Kunlun/Karakoram edge of Tibetan Plateau
TIBET_E=(104.8,31.5)                # Eastern Sichuan edge (hav = 2,498 km -> matches '2,500 kilometers' in L08!)
EVEREST=(86.925,27.988)             # Mount Everest summit
HIMALAYA_MID=(84.5,28.4)            # Himalayan arc label anchor
LHASA=(90.912,29.298)               # Lhasa Gonggar Airport

def _catmull(pts, n_seg=7):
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

# 73-point smooth natural perimeter of the Tibetan Plateau
TIBET_RING=_catmull_closed([
    (78.5,34.5),(84.0,36.2),(92.0,36.5),(99.5,35.2),(102.5,31.5),
    (98.0,28.5),(91.0,27.8),(85.5,28.2),(80.0,30.8)
], n_seg=8)

# Open natural Mount Everest / Khumbu Himalayan crest curve (65 pts, ZERO yellow rectangle!)
EVER_CREST_CURVE=_catmull([
    (86.865,28.015),(86.888,28.002),(86.908,27.994),(86.925,27.988),
    (86.945,27.982),(86.965,27.972),(86.985,27.958)
], n_seg=10)

R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))

def km(k,lat=31.5): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Glides!)
U0=V(89.5,31.8,3850.0)
SEGS=[
    (0.0,1.40,V(89.5,31.6,3450.0),"drift"),                         # L01 opening hook over Tibetan Plateau
    (1.40,a("L02",0.25),V(89.5,31.5,4350.0),"move"),                # Smooth widen to Asia flight corridors
    (a("L02",0.25),b("L03",0.05),V(89.2,31.6,4050.0),"drift"),      # L02-L03 STEADY hold on Tibetan Plateau (4,350 -> 4,050 km, ratio=1.07)!
    (b("L03",0.05),a("L04",1.35),V(86.925,27.988,10.5),"move"),     # Smooth 2.5s dive into Mount Everest (everest13_hr)!
    (a("L04",1.35),b("L04",0.05),V(86.925,27.988,9.6),"drift"),     # L04 STEADY hold on Mount Everest (10.5 -> 9.6 km, ratio=1.09)!
    (b("L04",0.05),a("L05",1.35),V(89.5,31.5,3350.0),"move"),       # Smooth 2.5s pull-out to Tibetan Plateau emergency view!
    (a("L05",1.35),b("L07",0.08),V(89.8,31.4,3100.0),"drift"),      # L05-L07 STEADY hold while open-map Decompression sequence animates (ratio=1.08)!
    (b("L07",0.08),a("L08",0.45),V(91.2,31.2,3250.0),"move"),       # Smooth frame adjustment for 2,500 km DistLine + Lhasa Airport
    (a("L08",0.45),b("L08",0.08),V(91.0,31.3,3050.0),"drift"),      # L08 STEADY hold (3,250 -> 3,050 km, ratio=1.07)!
    (b("L08",0.08),w("L09",10,-0.18),V(89.5,31.6,3750.0),"move"),   # Smooth widen for North/South detour payoff
    (w("L09",10,-0.18),w("L09",13,0.05),V(89.5,31.7,3700.0),"drift"),# Settled payoff on 'roof of the world'
    (w("L09",13,0.05),TOT-0.08,U0,"move"),
    (TOT-0.08,TOT,U0,"drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 On-Map Actors (Strict y <= 1060 px Subtitle-Safe!)
def _sc(view,p): return gt.scr(view,*p)
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class ShorelineGlowFX(gt.Actor):
    """Traces open natural Himalayan ridge curve along Mount Everest (ZERO closed rectangle!)."""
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
            CS.draw_progressive_path(cv,pa,u,col=col,core_w=6.5,glow_w=22.0,al=0.92*al,show_head=(u<0.98))

class DistLine(gt.Actor):
    z=14; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,fo=0.25,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)/100.0)*100)
        s.font=skia.Font(K._tf("Fredoka",700),56); s.txt=f"{s.km:,} km"
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=FX._ee(gt.clamp(dt/1.25)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q)
        pa=skia.Path(); pa.moveTo(float(x0),float(y0)); pa.lineTo(float(x1),float(y1))
        CS.draw_progressive_path(cv,pa,u,col=(255,214,60),core_w=6.5,glow_w=22.0,al=al,show_head=(u<0.98))
        ph=(dt*0.85)%1.0
        if ph<=u:
            cv.drawCircle(x0+(x1-x0)*ph,y0+(y1-y0)*ph,10,PR.P((255,255,255),0.95*al))
        if u>0.45:
            k=gt.clamp((u-0.45)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; oy=58*s.side
            GS._cstr(cv,s.txt,mx,my+oy+16,s.font,(255,230,55),al*k,outline_w=12.0)

class TibetFlightRadarFX(gt.Actor):
    """Beat 1 (L02-L03):
    - Stage 1 (`L02`): Smooth Catmull-Rom Northern & Southern commercial air corridors curving around the Tibetan Plateau with animated swept-wing jet airliners (`CS.draw_airliner_topdown`) + sniper target reticle on the empty forbidden plateau!
    - Stage 2 (`L03`): Topographic elevation contour rings inside the Tibetan Plateau + clean '4,500m PLATEAU' pill at y=995 (no rectangular photo blocking Tibet!)."""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_l03,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","flight_radar"); s.t_l03=t_l03; s.fo=fo
        s.f_hdr=GS._font("Fredoka",700,54)
        s.north_route=_catmull([(71.5,35.8),(79.5,39.5),(89.5,40.4),(99.8,38.6),(108.2,34.2)], n_seg=6)
        s.south_route=_catmull([(71.5,29.0),(79.8,26.2),(88.5,25.4),(97.5,25.8),(106.8,29.0)], n_seg=6)
        s.wide_pts=[(78.5,34.5),(102.5,31.5)]
    def screen_px(s,view,t): return 480.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_r=GS._ee(clamp(dt/1.65))
        for r_idx,r_pts in enumerate((s.north_route, s.south_route)):
            pts=[_sc(view,p) for p in r_pts]
            pa=skia.Path(); pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            col_c=(255,214,45) if r_idx==0 else (60,235,255)
            CS.draw_progressive_path(cv,pa,u_r,col=col_c,core_w=6.5,glow_w=22.0,al=al,show_head=False)
            pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
            if L_p>10:
                for p_i in range(2):
                    ph=((dt*0.20)+p_i*0.48+r_idx*0.18)%1.0
                    if ph<=u_r:
                        pt=pm.getPosTan(float(L_p*ph))
                        if pt:
                            pos,tan=pt
                            px,py=float(pos.x()),float(pos.y())
                            ang=math.degrees(math.atan2(tan.y(),tan.x()))
                            CS.draw_airliner_topdown(cv,px,py,ang,scale=1.35,al=al,col_wing=col_c)

        cx_t,cy_t=_sc(view,TIBET_CENTER)
        CS.draw_sniper_reticle(cv,cx_t,cy_t,r=76.0*GS._spring(dt-0.25),al=0.88*al,col=(255,48,42),rot_deg=dt*42.0)

        dt3=t-s.t_l03
        if dt3>0:
            u3=GS._spring(dt3)
            bob=math.sin(dt*3.0)*5.0
            for r_k in (110.0, 175.0):
                d_el=_st((255,214,45),0.45*al*u3,3.5)
                d_el.setPathEffect(skia.DashPathEffect.Make([16,12],(-dt*35)%28))
                cv.drawCircle(cx_t,cy_t,r_k*u3,d_el)
            CS.draw_pill_label(cv,"4,500m PLATEAU",W/2,995+bob*0.4,s.f_hdr,(255,214,45),(10,18,34),(255,214,45),al=al*u3,pad_x=28,pad_y=12)

class EverestCrestFX(gt.Actor):
    """Beat 2 (L04 Mount Everest `8,800 m` on `everest13_hr`): Pulsing golden summit beacon + Selective Real Himalaya Aerial Photo (`tibetan_plateau_aerial.jpg` at y=835) + 'HIMALAYAN WALL' Pill at y=1015!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 175)
    def __init__(s,t0,t1,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","everest_fx"); s.at=at; s.fo=fo
        s.im_ev=CS.archival_sticker("tibetan_plateau_aerial.jpg", 350, 225, circle=False, rim_px=8)
        s.f_hdr=GS._font("Fredoka",700,54)
    def screen_px(s,view,t): return 480.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        for i in range(2):
            ph=(dt*1.1+i*0.5)%1.0
            cv.drawCircle(bx,by,20+115*ph,_st((255,214,40),0.80*al*(1-ph),5.0))
        u=GS._spring(dt-0.2)
        bob=math.sin(dt*3.1)*5.0
        SA.draw_img(cv,s.im_ev,W/2,835+bob,scale=u*(1.0+0.02*math.sin(dt*3.6)),rot_deg=1.8,al=al)
        CS.draw_pill_label(cv,"HIMALAYAN WALL",W/2,1015+bob*0.4,s.f_hdr,(255,214,45),(195,28,32),(255,214,45),al=al*u,pad_x=28,pad_y=12)

class DecompressionProfileFX(gt.Actor):
    """Beat 3 (L05-L07): 100% On-Map Emergency Decompression & 3,000 m Rule (Naro-Style `BlockedRoute` Choreography — ZERO rectangular photos blocking the map!):
    - Over the Tibetan Plateau satellite map, traces a blocked red dashed direct flight track across Tibet with an animated swept-wing jet airliner (`CS.draw_airliner_topdown`) + ICAO official logo in the upper-right:
      - Stage 1 (`L05`): Jet flies onto the plateau at `'CRUISE: 10,600m'` (pill at y=995) with pulsing cabin-pressure warning rings!
      - Stage 2 (`L06`): ICAO rule emblem pops + red emergency descent trajectory arrows + `'MUST DIVE TO 3,000m'` pill at y=995!
      - Stage 3 (`L07`): Naro-style crimson `X` stamp (`CS.draw_red_x_stamp`) slams onto the flight path on the `4,500 m` plateau + `'3,000m < 4,500m TERRAIN'` pill at y=995!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l06,t_l07,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","decomp"); s.t_l06=t_l06; s.t_l07=t_l07; s.fo=fo
        s.im_icao=CS.logo_card_sticker("icao_logo.png", w=160, h=120, pad=8, rim_px=6)
        s.f_hdr=GS._font("Fredoka",700,54)
        s.direct_track=_catmull([(76.5,32.5),(83.0,32.2),(89.5,31.8),(96.0,31.5),(102.5,31.2)], n_seg=7)
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bob=math.sin(dt*3.1)*5.0
        # Red dashed direct flight path attempting to cross straight over the Tibetan Plateau
        u_tr=GS._ee(clamp(dt/1.15))
        pts=[_sc(view,p) for p in s.direct_track]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        d_p=_st((255,65,55),0.96*al,9.5)
        d_p.setPathEffect(skia.DashPathEffect.Make([24,14],(-dt*55)%38))
        cv.drawPath(pa,_st((0,0,0),0.55*al,15.0,4))
        cv.drawPath(pa,d_p)
        pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
        mx,my=pts[len(pts)//2]

        dt6=t-s.t_l06
        dt7=t-s.t_l07
        # Animated jet airliner moving along the direct track until blocked at center in L07
        u_jet=clamp(0.18 + 0.32*(dt/max(0.1, s.t_l07-s.t0))) if dt7<=0 else 0.50
        if L_p>10:
            pt_j=pm.getPosTan(float(L_p*u_jet))
            if pt_j:
                pos_j,tan_j=pt_j
                jx,jy=float(pos_j.x()),float(pos_j.y())
                ang_j=math.degrees(math.atan2(tan_j.y(),tan_j.x()))
                # Pulsing red decompression / altitude warning rings around the airliner
                for r_i in range(2):
                    ph_w=(dt*1.35+r_i*0.5)%1.0
                    cv.drawCircle(jx,jy,26+95*ph_w,_st((255,65,55) if dt6>0 else (60,235,255),0.80*al*(1-ph_w),4.5))
                CS.draw_airliner_topdown(cv,jx,jy,ang_j,scale=1.75,al=al,col_wing=(255,85,65) if dt6>0 else (60,235,255))

        if dt6<=0:
            u1=GS._spring(dt-0.12)
            CS.draw_pill_label(cv,"CRUISE: 10,600m",W/2,995+bob*0.4,s.f_hdr,(80,245,255),(10,20,38),(60,235,255),al=al*u1,pad_x=28,pad_y=12)
        elif dt7<=0:
            u2=GS._spring(dt6)
            SA.draw_img(cv,s.im_icao,W/2,495+bob*0.5,scale=u2,rot_deg=0.0,al=al)
            CS.draw_pill_label(cv,"MUST DIVE TO 3,000m",W/2,995+bob*0.4,s.f_hdr,(255,214,45),(10,18,34),(255,214,45),al=al*u2,pad_x=28,pad_y=12)
        else:
            # Stage 3 (L07): Naro-style bold crimson X stamp on the plateau center + '3,000m < 4,500m TERRAIN'!
            u3=GS._spring(dt7)
            r_x=58.0*u3*(1.0+0.06*math.sin(dt7*6.0))
            CS.draw_red_x_stamp(cv,mx,my,r=r_x,al=al)
            CS.draw_pill_label(cv,"3,000m IS UNDERGROUND",W/2,455,s.f_hdr,(255,255,255),(195,28,32),(255,214,45),al=al*u3,pad_x=28,pad_y=12)
            CS.draw_pill_label(cv,"3,000m < 4,500m TERRAIN",W/2,995+bob*0.4,s.f_hdr,(255,255,255),(195,28,32),(255,214,45),al=al*u3,pad_x=28,pad_y=12)

class LhasaDiversionFX(gt.Actor):
    """Beat 4 (L08 Lhasa Gonggar Airport):
    - Draws Yarlung Tsangpo River Valley approach corridor + approaching swept-wing airliner (`CS.draw_airliner_topdown`) + pulsing airport beacon + '1 DIVERSION AIRPORT' Pill at y=995 (no rectangular photo covering Lhasa!)."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 175)
    def __init__(s,t0,t1,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","lhasa_fx"); s.at=at; s.fo=fo
        s.f_hdr=GS._font("Fredoka",700,54)
        s.valley=_catmull([(87.5,29.38),(89.2,29.32),(90.912,29.298),(92.4,29.22),(94.0,29.15)], n_seg=6)
    def screen_px(s,view,t): return 480.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        v_pts=[_sc(view,p) for p in s.valley]
        pa_v=skia.Path(); pa_v.moveTo(*v_pts[0])
        for q in v_pts[1:]: pa_v.lineTo(*q)
        u_v=GS._ee(clamp(dt/0.95))
        CS.draw_progressive_path(cv,pa_v,u_v,col=(60,235,255),core_w=6.5,glow_w=22.0,al=0.92*al,show_head=False)
        for i in range(2):
            ph=(dt*1.15+i*0.5)%1.0
            cv.drawCircle(bx,by,18+95*ph,_st((60,235,255),0.80*al*(1-ph),5.0))
        cv.drawCircle(bx,by,12,PR.P((255,255,255),al))
        cv.drawCircle(bx,by,8,PR.P((60,235,255),al))
        u=GS._spring(dt-0.18)
        if u>0.02:
            bob=math.sin(dt*3.0)*5.0
            CS.draw_pill_label(cv,"1 DIVERSION AIRPORT",W/2,995+bob*0.4,s.f_hdr,(80,245,255),(10,20,38),(60,235,255),al=al*u,pad_x=28,pad_y=12)

# ---------------------------------------------------------------- actors
A=[]; YEL=(255,214,40); RED=(235,55,45); CYAN=(60,235,255)
NUM=("scr",0.5,0.255)

A.append(GS.DaylightClarityFX(0.0,TOT,alpha=0.10,fi=0.01,fo=0.01,tag="clarity"))

# --- L01 Opening Regional Context (`t=0.0..4.5s`): Tibetan Plateau crimson 73-pt perimeter + 'TIBETAN PLATEAU'
A.append(CS.ProgressivePerimeterFX(0.0,b("L03",0.05),[TIBET_RING],col=RED,fill_a=0.18,core=6.5,glow=22,trace_dur=0.85,tag="open_tibet"))
A.append(GM.CountryLabel(-1.0,1.40,"TIBETAN PLATEAU",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=TIBET_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(0.0,a("L02",0.35),[TIBET_RING],dim=0.0,ring=False,closed=True,col=RED,core=3.0,glow=12,tag="hook"))

# --- Beat 1 (L02-L03 Flight Detours & 4,500 m Tibetan Plateau): Steady `4,350->4,050 km` hold
A.append(TibetFlightRadarFX(a("L02",0.25),b("L03",0.05),a("L03",0.0),tag="flight_radar"))
A.append(FX.HeroFocus(on("L02",12),b("L03",0.05),[TIBET_RING],dim=0.12,ring=True,closed=True,col=RED,tag="tibet_hero"))
A.append(GM.CountryLabel(on("L03",2,0.04),on("L03",9,-0.40),"Tibet",("scr",0.36,0.23),cap=0.028,tilt=-4.0,stagger=0.03,word=("L03",2),beat_end=b("L03"),
                         arrow=dict(to=TIBET_CENTER,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(GM.BigNum(on("L03",9),b("L03",-0.05),"4,500 m",NUM,165,col=YEL,word=("L03",9),beat_end=b("L03")))

# --- Beat 2 (L04 Himalayas & Mount Everest `8,800 m`): Steady `10.5->9.6 km` hold on `everest13_hr` (ZERO yellow rectangle!)
A.append(ShorelineGlowFX(a("L04",1.35),b("L04",0.05),[EVER_CREST_CURVE],[YEL],tag="p_ever"))
A.append(FX.HeroFocus(on("L04",6),b("L04",0.05),[EVER_CREST_CURVE],dim=0.10,ring=True,closed=False,col=YEL,tag="ever_hero"))
A.append(GM.CountryLabel(on("L04",6,0.04),on("L04",11,-0.40),"Himalayas",("scr",0.28,0.23),cap=0.026,tilt=-4.0,stagger=0.03,word=("L04",6),beat_end=b("L04"),
                         arrow=dict(to=(86.90,28.01),off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(GM.CountryLabel(on("L04",8,0.04),b("L04",-0.05),"Mount Everest",("scr",0.72,0.34),cap=0.026,tilt=-4.0,stagger=0.03,word=("L04",8),beat_end=b("L04"),
                         arrow=dict(to=EVEREST,off=(0,-18),bend=0.25,w=5,head=18)))
A.append(GM.BigNum(on("L04",11),b("L04",-0.05),"8,800 m",NUM,165,col=YEL,word=("L04",11),beat_end=b("L04")))
A.append(EverestCrestFX(a("L04",1.35),b("L04",0.05),EVEREST,tag="everest_fx"))

# --- Beat 3 (L05-L07 10,600 m Cruise vs 10-Min Oxygen Descent to 3,000 m on Open Map):
A.append(CS.ProgressivePerimeterFX(a("L05",1.35),b("L09",0.10),[TIBET_RING],col=RED,fill_a=0.16,core=6.0,glow=20,trace_dur=0.60,tag="p_tibet2"))
A.append(FX.HeroFocus(on("L07",1),b("L07",0.08),[TIBET_RING],dim=0.12,ring=True,closed=True,col=RED,tag="plateau_hero"))
A.append(GM.BigNum(on("L05",4),w("L05",8,-0.1),"10,600 m",NUM,160,col=CYAN,word=("L05",4),beat_end=w("L05",8)))
A.append(GM.BigNum(on("L06",8),w("L06",12,-0.1),"10 MIN",NUM,165,col=YEL,word=("L06",8),beat_end=w("L06",12)))
A.append(DecompressionProfileFX(a("L05",1.35),b("L07",0.08),a("L06",0.0),a("L07",0.0),tag="decomp"))

# --- Beat 4 (L08 2,500 km Mountain Span & Lhasa Diversion Airport):
A.append(DistLine(on("L08",1),on("L08",6,-0.08),TIBET_W,TIBET_E,fo=0.05,side=-1,tag="d_2500km"))
A.append(GM.CountryLabel(on("L08",6,0.04),b("L08",-0.05),"Lhasa",("scr",0.66,0.24),cap=0.028,tilt=-4.0,stagger=0.03,word=("L08",6),beat_end=b("L08"),
                         arrow=dict(to=LHASA,off=(0,-18),bend=0.25,w=5,head=18)))
A.append(LhasaDiversionFX(on("L08",6),b("L08",0.08),LHASA,tag="lhasa_fx"))

# --- L09 Payoff & Seamless Loop Return to Tibetan Plateau Regional View (U0)
A.append(TibetFlightRadarFX(a("L09",0.0),w("L09",13,0.05),TOT+5.0,tag="detour_end")); A[-1].phenomenon=False
A.append(FX.HeroFocus(w("L09",10,-0.06),w("L09",13,0.15),[TIBET_RING],dim=0.14,ring=True,closed=True,col=RED,tag="payoff"))
A.append(CS.ProgressivePerimeterFX(w("L09",13,0.05),TOT+1.0,[TIBET_RING],col=RED,fill_a=0.18,core=6.5,glow=22,trace_dur=0.40,tag="loop_tibet"))
A.append(GM.CountryLabel(TOT-1.25,TOT+1.0,"TIBETAN PLATEAU",("scr",0.48,0.23),cap=0.036,tilt=-4.0,
                         arrow=dict(to=TIBET_CENTER,off=(0,-18),bend=-0.26,w=6,head=22)))
A.append(FX.HeroFocus(w("L09",13,0.05),TOT+0.5,[TIBET_RING],dim=0.0,ring=False,closed=True,col=RED,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","plateau / mountain / city names on their spoken word (rule K)"),
    ("BigNum","number","4,500 m plateau, 8,800 m Everest, 10,600 m cruise, and 10 MIN oxygen limit shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"TibetFlightRadarFX&#flight_radar","L03":"Tibet","L04":"Mount Everest",
    "L05":"DecompressionProfileFX","L06":"DecompressionProfileFX","L07":"DecompressionProfileFX",
    "L08":"Lhasa","L09":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(zone|plateau|Everest|world)\b",actor="HeroFocus",exempt=("L01",))
PAYOFF=dict(line="L09",word=10,tag="payoff")
PLACES=["Tibet","Himalayas","Mount Everest","Lhasa"]
HISTORY={}
IMAGERY_YEAR=2020

CAPS={
    "L01":["Why do commercial planes","almost never fly","directly over the","Tibetan Plateau?"],
    "L02":["Open any flight map","over Asia, and planes","curve around one","giant empty zone."],
    "L03":["This is Tibet,","a vast roof of rock","averaging 4,500 m high."],
    "L04":["Along its southern edge","rise the Himalayas and","Mount Everest at 8,800 m."],
    "L05":["Airliners cruise higher","at 10,600 m, so why not","fly straight across?"],
    "L06":["If cabin pressure fails,","oxygen masks last 10 min","while pilots dive","to 3,000 m."],
    "L07":["Over Tibet, 3,000 m","is underground, so a","descending plane would","hit the plateau."],
    "L08":["Across 2,500 km","of mountains, Lhasa is","one of the only","diversion airports."],
    "L09":["So airlines detour","thousands of km","north or south around","the roof of the world."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","asia6":"real Himalayan/Tibetan snow and glacier cover","tibet7_hr":"real Himalayan snow cover along southern crest"}
COVER_OK={
    "asia6":"wide Asian continental frames over world4",
    "tibet7_hr":"Tibetan Plateau regional bridge frames",
    "lhasa11_hr":"non-Lhasa frames",
    "everest13_hr":"non-Mount Everest close frames",
    "lhasa14_hr":"non-Lhasa close frames"
}
LAYERS=[
    ("world4",0,0,0),
    ("asia6",2000,3000,0.08),
    ("tibet7_hr",12000,18000,0.20),
    ("everest13_hr",480000,620000,0.08)
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("tibet-nofly",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=26,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L09",10),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["NO PLANES","OVER TIBET"],hero="TibetFlightRadarFX + HeroFocus on the Tibetan Plateau",t=None,view=(89.5,31.6,3600.0),label="Tibetan Plateau",
           why="title: Why Airplanes Almost Never Fly Over Tibet")
if __name__=="__main__": run(ep)
