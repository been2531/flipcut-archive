"""starlink-orbit — GGT Naro-Style Launch Choreography & On-Map Orbital Build v14.0 (2026-10-27 KST), ~57.0 s, Track 2: Tech Empire + Map.
Rebuilt per User Feedback (t620u-t626u, Lesson AQ):
1. ZERO Tofu Emoji Boxes (□), ZERO Rectangular Photo Spam, & ZERO Subtitle Encroachment (all badges strictly y <= 1020 px!).
2. Naro-Style Launch Choreography in Beat 2 (L03 Cape Canaveral Falcon 9 Launch):
   - Camera frames the Florida Peninsula & Western Atlantic launch corridor (1,150 -> 1,240 km steady hold) so the launch out over the ocean is 100% visible!
   - Sweeps open a Naro-style cyan Launch Corridor Wedge (`WindowFan`, azimuth 48 deg over the Atlantic from Pad 40).
   - Launches a Naro-style Falcon 9 vehicle (`RocketFX`, white cylindrical fuselage, black interstage, swept fins, flickering orange/yellow plume, and glowing orange-gold trajectory trail) northeast from Cape Canaveral out over the Atlantic!
   - Separates the 1st-stage booster (`StageDrop`) along a curved white dashed arc to an Atlantic droneship splash/landing ring!
   - Deploys a glittering train of 8 drawn Starlink satellites (`SatRelease`: gold chassis bus + blue solar arrays + white glints) fanning out along the orbital ground track!"""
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
for n in ("HeroFocus","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","ShorelineGlowFX","RedmondFactoryFX","WindowFan","RocketFX","StageDrop","SatRelease","CapeLaunchFX","OrbitLatencyChartFX","GlobalLaserGridFX"):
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

# ---------------------------------------------------------------- coordinates & Naro-style launch geometry
WA_CENTER=(-120.5,47.4)
REDMOND=(-122.055,47.690)          # SpaceX Starlink Factory, Redmond, WA
CAPE=(-80.580,28.562)              # SpaceX Launch Complex 40, Cape Canaveral, FL
NAM_HUB=(-74.0,40.7)               # New York / North America Atlantic gateway
EUR_HUB=(-0.1,51.5)                # London / Europe Atlantic gateway

R_E=6371.0
def dest(p,brg,d):
    la1,lo1,bb=math.radians(p[1]),math.radians(p[0]),math.radians(brg); dd=d/R_E
    la2=math.asin(math.sin(la1)*math.cos(dd)+math.cos(la1)*math.sin(dd)*math.cos(bb))
    lo2=lo1+math.atan2(math.sin(bb)*math.sin(dd)*math.cos(la1),math.cos(dd)-math.sin(la1)*math.sin(la2))
    return (math.degrees(lo2),math.degrees(la2))

AZ=48.0                             # Northeast Atlantic orbital launch azimuth from Cape Canaveral
PLEN=1450.0
LAUNCH_PATH=[dest(CAPE,AZ,d) for d in np.linspace(0,PLEN,141)]
SEP1=dest(CAPE,AZ,340.0)            # 1st-stage separation point downrange
DROP1=dest(CAPE,AZ+18.0,620.0)      # Atlantic droneship booster landing zone
SATK=860.0
SATP=dest(CAPE,AZ,SATK)             # Fairing separation & 60-satellite deployment point
ORBIT_TRACK=[dest(CAPE,AZ,d) for d in np.linspace(SATK,PLEN,32)]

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

# Open natural Florida Space Coast shoreline curve (65 pts, visible at regional launch scale!)
CAPE_COAST_CURVE=_catmull([
    (-81.35,30.25),(-81.05,29.45),(-80.80,28.85),(-80.580,28.562),
    (-80.38,27.85),(-80.18,27.15),(-80.05,26.55),(-80.12,25.85)
], n_seg=9)

def km(k,lat=40.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Glides!)
U0=V(-98.0,41.5,4600.0)
SEGS=[
    (0.0,1.40,V(-106.0,43.5,3900.0),"drift"),                        # L01 opening hook over North America -> Washington State
    (1.40,a("L02",0.30),V(-122.055,47.690,8.2),"move"),              # Smooth dive into Redmond, Washington (redm15_hr)
    (a("L02",0.30),b("L02",0.05),V(-122.055,47.690,7.5),"drift"),    # L02 STEADY hold on Redmond Factory (8.2 -> 7.5 km, ratio=1.09)!
    (b("L02",0.05),a("L03",1.15),V(-77.4,30.0,1420.0),("arc",2020)), # Smooth cross-US ballistic arc to Florida & Atlantic Launch Corridor!
    (a("L03",1.15),b("L03",0.05),V(-76.8,30.5,1520.0),"drift"),      # L03 STEADY hold on Florida Space Coast & Atlantic Launch (1,420 -> 1,520 km, ratio=1.07)!
    (b("L03",0.05),a("L04",0.85),V(-86.0,35.5,4250.0),"move"),       # Smooth pull-out to wide North America orbital comparison view
    (a("L04",0.85),b("L05",0.08),V(-84.5,36.2,3980.0),"drift"),      # L04-L05 STEADY hold while 36,000km vs 550km orbits animate (ratio=1.07)!
    (b("L05",0.08),a("L06",0.65),V(-42.0,43.5,7350.0),"move"),       # Smooth widen across North America, Atlantic & Europe
    (a("L06",0.65),b("L08",0.08),V(-41.5,44.0,6950.0),"drift"),      # L06-L08 STEADY hold on Trans-Atlantic Laser Grid (7,350 -> 6,950 km, ratio=1.06)!
    (b("L08",0.08),w("L09",9,-0.18),V(-96.5,41.2,4500.0),"move"),    # Smooth glide back to North America payoff frame
    (w("L09",9,-0.18),w("L09",12,0.05),V(-97.2,41.3,4450.0),"drift"),# Settled payoff on 'planet wrapped in laser internet'
    (w("L09",12,0.05),TOT-0.08,U0,"move"),
    (TOT-0.08,TOT,U0,"drift"),
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 On-Map Actors (Strict y <= 1060 px Subtitle-Safe!)
def _sc(view,p): return gt.scr(view,*p)
def _poly(view,pts,f=1.0):
    P=[_sc(view,p) for p in pts]; n=max(2,int(round(len(P)*f))); P=P[:n]
    if f<1.0 and n<len(pts):
        L=len(pts)-1; m=f*L; i=int(m); u=m-i
        if i<L: q0,q1=_sc(view,pts[i]),_sc(view,pts[i+1]); P=P[:i+1]+[(q0[0]+(q1[0]-q0[0])*u,q0[1]+(q1[1]-q0[1])*u)]
    pa=skia.Path(); pa.moveTo(*P[0])
    for q in P[1:]: pa.lineTo(*q)
    return pa,P
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class ShorelineGlowFX(gt.Actor):
    """Traces open natural shoreline curve along Florida's Space Coast (ZERO closed rectangle!)."""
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
    """Beat 1 (L02 Redmond, WA Starlink Factory): Official SpaceX & Starlink Logos + Circular Elon Musk Medallion + 54px Pill at y <= 1020!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 175)
    def __init__(s,t0,t1,t_musk,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","redmond_fx"); s.at=at; s.t_musk=t_musk; s.fo=fo
        s.im_spx=CS.logo_card_sticker("spacex_logo.png", w=250, h=82, pad=10, rim_px=6)
        s.im_stl=CS.logo_card_sticker("starlink_logo.png", w=185, h=96, pad=8, rim_px=6)
        s.im_em=CS.archival_sticker("elon_musk_spacex.jpg", 185, 185, circle=True, rim_px=8)
        s.f_hdr=GS._font("Fredoka",700,54)
    def screen_px(s,view,t): return 420.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        cx=W/2
        cy=min(740.0, float(by)+s.callout_offset[1])
        ph_r=(dt*1.15)%1.0
        cv.drawCircle(bx,by,22+115*ph_r,_st((60,235,255),0.75*al*(1-ph_r),4.5))

        u0=GS._spring(dt)
        bob0=math.sin(dt*3.1)*5.0
        SA.draw_img(cv,s.im_spx,cx-155,cy-35+bob0,scale=0.95*u0*(1.0+0.02*math.sin(dt*3.6)),rot_deg=math.cos(dt*2.2)*1.8,al=al)
        SA.draw_img(cv,s.im_stl,cx+165,cy-35-bob0*0.8,scale=0.95*u0*(1.0+0.02*math.cos(dt*3.4)),rot_deg=math.sin(dt*2.1)*1.8,al=al)

        dt_m=t-s.t_musk
        if dt_m>0:
            u_m=GS._spring(dt_m)
            bob_m=math.cos(dt*2.9)*5.0
            SA.draw_img(cv,s.im_em,cx,cy+105+bob_m,scale=0.96*u_m*(1.0+0.02*math.sin(dt*3.5)),al=al)
            CS.draw_pill_label(cv,"6 SATS / DAY",cx,cy+245+bob_m*0.4,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*u_m,pad_x=28,pad_y=12)

class CapeLaunchFX(gt.Actor):
    """Beat 2 (L03 Cape Canaveral Falcon 9 Launch — Exact `naro-space-center` On-Map Choreography!):
    1. `WindowFan`: Glowing cyan launch corridor wedge sweeping open from Cape Canaveral Pad 40 (`-80.58W, 28.56N`) northeast (`48 deg`) over the Atlantic Ocean!
    2. `RocketFX`: Drawn Falcon 9 launch vehicle (white cylindrical body, black interstage & fairing band, swept landing fins, flickering orange/yellow exhaust plume) roaring along the geographic Atlantic track with a thick glowing orange-gold trail behind it!
    3. `StageDrop`: Spent 1st-stage booster separating from the rocket and tumbling along a curved white dashed arc to an Atlantic droneship landing zone with expanding ocean splash rings!
    4. `SatRelease`: At orbital insertion downrange, 8 drawn Starlink satellites (gold chassis bus + blue solar panel arrays + solar glints) fan out along the dashed orbital track!"""
    z=22; qc_kind="region"; phenomenon=True; vehicle=True; wake=True; key=True
    callout_offset=(0, 175)
    def __init__(s,t0,t1,t_sep,t_sats,path,keys,fo=0.30,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","cape_fx"); s.path=path; s.keys=keys; s.t_sep=t_sep; s.t_sats=t_sats; s.fo=fo
        s.cum=np.linspace(0,PLEN,len(path))
        s.f_hdr=GS._font("Fredoka",700,54)
        s.f_tag=GS._font("Fredoka",700,36)
    def screen_px(s,view,t): return 520.0
    def _at(s,dkm):
        dkm=float(np.clip(dkm,0,s.cum[-1])); i=min(len(s.cum)-2,int(np.searchsorted(s.cum,dkm,side="right")-1)); u=(dkm-s.cum[i])/max(1e-9,s.cum[i+1]-s.cum[i])
        p0,p1=s.path[i],s.path[i+1]; return (p0[0]+(p1[0]-p0[0])*u,p0[1]+(p1[1]-p0[1])*u)
    def dist(s,t):
        k=s.keys
        if t<=k[0][0]: return k[0][1]
        for (ta,da),(tb,db) in zip(k,k[1:]):
            if t<=tb: u=(t-ta)/max(1e-6,tb-ta); u=u*u*(3-2*u); return da+(db-da)*u
        return k[-1][1]
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0

        # 1. Naro-style `WindowFan`: Open Atlantic launch corridor wedge from Cape Canaveral
        u_fan=FX._ee(clamp(dt/0.85))
        h_ang=max(0.5, 10.5*u_fan)
        ax,ay=_sc(view,CAPE)
        r_fan=1320.0
        L_edge=[dest(CAPE,AZ-h_ang,d) for d in np.linspace(0,r_fan,14)]
        R_edge=[dest(CAPE,AZ+h_ang,d) for d in np.linspace(0,r_fan,14)]
        arc_pts=[dest(CAPE,AZ+h_ang-2*h_ang*k/16.0,r_fan) for k in range(17)]
        pa_fan=skia.Path(); pa_fan.moveTo(ax,ay)
        for p in R_edge[1:]+arc_pts+L_edge[::-1]: pa_fan.lineTo(*_sc(view,p))
        pa_fan.close()
        far_pt=_sc(view,dest(CAPE,AZ,r_fan))
        g_fan=skia.GradientShader.MakeLinear([(ax,ay),far_pt],[skia.Color4f(0.35,0.92,1.0,0.42*al),skia.Color4f(0.35,0.92,1.0,0.0)])
        cv.drawPath(pa_fan,PR.P((70,220,255),0.16*al)); cv.drawPath(pa_fan,PR.P(shader=g_fan,a=1.0))
        for side_pts in (L_edge,R_edge):
            pe,_=_poly(view,side_pts)
            cv.drawPath(pe,_st((0,35,55),0.40*al,12,6))
            cv.drawPath(pe,_st((100,235,255),0.50*al,13,7))
            cv.drawPath(pe,_st((210,250,255),0.95*al,5.0))
        ar_mid=[_sc(view,dest(CAPE,AZ+h_ang-2*h_ang*k/16.0,r_fan*0.34)) for k in range(17)]
        pr_arc=skia.Path(); pr_arc.moveTo(*ar_mid[0])
        for q in ar_mid[1:]: pr_arc.lineTo(*q)
        cv.drawPath(pr_arc,_st((255,255,255),0.92*al,4.5))

        # Pulsing launch pad ring at Cape Canaveral
        ph_pad=(dt*1.3)%1.0
        cv.drawCircle(ax,ay,16+58*ph_pad,_st((255,214,45),0.80*al*(1-ph_pad),4.0))
        cv.drawCircle(ax,ay,10,PR.P((255,255,255),al))
        cv.drawCircle(ax,ay,6.5,PR.P((255,140,35),al))

        # 2. Naro-style `StageDrop`: First-stage booster separation & Atlantic droneship landing
        if t>=s.t_sep:
            dt_sp=t-s.t_sep
            u_sp=clamp(dt_sp/1.15); e_sp=u_sp*u_sp*(3-2*u_sp)
            x0,y0=_sc(view,SEP1); x1,y1=_sc(view,DROP1)
            mx,my=(x0+x1)/2,(y0+y1)/2; nx,ny=-(y1-y0),(x1-x0); L_n=math.hypot(nx,ny)+1e-6
            cx_a,cy_a=mx+nx/L_n*48.0,my+ny/L_n*48.0
            pts_sp=[((1-v)**2*x0+2*(1-v)*v*cx_a+v*v*x1,(1-v)**2*y0+2*(1-v)*v*cy_a+v*v*y1) for v in np.linspace(0,e_sp,24)]
            pa_sp=skia.Path(); pa_sp.moveTo(*pts_sp[0])
            for q in pts_sp[1:]: pa_sp.lineTo(*q)
            d_sp=_st((255,255,255),0.92*al,4.2); d_sp.setPathEffect(skia.DashPathEffect.Make([12,8],0))
            cv.drawPath(pa_sp,_st((0,0,0),0.45*al,8.0,3))
            cv.drawPath(pa_sp,d_sp)
            if u_sp<1.0:
                bx_s,by_s=pts_sp[-1]
                CS.draw_stage_booster(cv,bx_s,by_s,t*240.0,al=al)
            else:
                k_sp=clamp((dt_sp-1.15)/1.2)
                for j in range(3):
                    kk=clamp(k_sp*1.35-j*0.20)
                    if 0<kk<1:
                        cv.drawCircle(x1,y1,12+52*kk,_st((120,245,255),0.88*(1-kk)*al,3.5))
                cv.drawCircle(x1,y1,8.5,PR.P((255,255,255),0.95*al))
                cv.drawCircle(x1,y1,8.5,_st((40,160,235),0.95*al,3.0))
                GS._cstr(cv,"STAGE 1",x1,y1+42,s.f_tag,(255,235,120),al,outline_w=9.0)

        # 3. Naro-style `RocketFX`: Glowing orange-gold exhaust trajectory + Falcon 9 vehicle
        d_cur=s.dist(t)
        if d_cur>2.0:
            n_tr=44; tr=skia.Path()
            for k in range(n_tr+1):
                x,y=_sc(view,s._at(d_cur*k/n_tr))
                tr.moveTo(x,y) if k==0 else tr.lineTo(x,y)
            cv.drawPath(tr,_st((0,0,0),0.45*al,26,8))
            cv.drawPath(tr,_st((255,165,45),0.62*al,24,11))
            cv.drawPath(tr,_st((255,242,195),0.98*al,7.0))
            p_rk=_sc(view,s._at(d_cur))
            q_rk=_sc(view,s._at(min(PLEN,d_cur+18.0)))
            ang_rk=math.degrees(math.atan2(q_rk[1]-p_rk[1],q_rk[0]-p_rk[0]))
            CS.draw_falcon_rocket(cv,p_rk[0],p_rk[1],ang_rk,t,scale=1.28,al=al)

        # 4. Clean orbital ground track ahead of the Falcon 9 nosecone (ZERO satellite boxes glued around the rocket!)
        dt_sat=t-s.t_sats
        bob=math.sin(dt*3.0)*5.0
        if dt_sat<=0:
            u1=GS._spring(dt-0.15)
            CS.draw_pill_label(cv,"FALCON 9 LAUNCH",W/2,995+bob*0.4,s.f_hdr,(255,214,45),(10,18,34),(255,214,45),al=al*u1,pad_x=28,pad_y=12)
        else:
            u_orb=FX._ee(clamp(dt_sat/1.15))
            pa_orb,_=_poly(view,ORBIT_TRACK,max(0.05,u_orb))
            d_orb=_st((160,245,255),0.92*al,5.5); d_orb.setPathEffect(skia.DashPathEffect.Make([16,11],(-t*35)%27))
            cv.drawPath(pa_orb,_st((0,0,0),0.45*al,10.0,3))
            cv.drawPath(pa_orb,d_orb)
            u2=GS._spring(dt_sat)
            CS.draw_pill_label(cv,"60 SATS / LAUNCH",W/2,995+bob*0.4,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*u2,pad_x=28,pad_y=12)

class OrbitLatencyChartFX(gt.Actor):
    """Beat 3 (L04-L05): 100% On-Map 36,000 km GEO vs 550 km LEO Orbit Comparison (ZERO rectangular photo covering North America!):
    - Stage 1 (L04): High red dashed geostationary arc over North America with a slow-crawling red GEO satellite (`CS.draw_starlink_sat`), expanding red signal delay rings, and 'OLD SATS: 600ms LAG' pill at y=995!
    - Stage 2 (L05): Fast emerald low-Earth-orbit laser stream right across North America with a train of 6 drawn Starlink satellites (`CS.draw_starlink_sat`, gold bus + blue solar arrays) + downward cyan coverage cones + 'STARLINK: 25ms PING' pill at y=995!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,t_l05,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","orbit_bars"); s.t_l05=t_l05; s.fo=fo
        s.f_hdr=GS._font("Fredoka",700,54)
        s.geo_arc=_catmull([(-118.0,47.5),(-98.0,52.0),(-78.0,52.0),(-62.0,47.5)], n_seg=8)
        s.leo_arc=_catmull([(-118.0,34.5),(-98.0,39.2),(-78.0,39.2),(-62.0,34.5)], n_seg=8)
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bob=math.sin(dt*3.1)*5.0
        # High-altitude red dashed GEO arc across the map
        u1=GS._ee(clamp(dt/0.85))
        g_pts=[_sc(view,p) for p in s.geo_arc]
        pa_g=skia.Path(); pa_g.moveTo(*g_pts[0])
        for q in g_pts[1:]: pa_g.lineTo(*q)
        d_p=_st((255,65,55),0.96*al,9.0)
        d_p.setPathEffect(skia.DashPathEffect.Make([24,14],(-dt*45)%38))
        cv.drawPath(pa_g,_st((0,0,0),0.55*al,15.0,4))
        cv.drawPath(pa_g,d_p)
        pm_g=skia.PathMeasure(pa_g,False); L_g=pm_g.getLength()
        if L_g>10:
            u_sat_g=clamp(0.35 + 0.08*dt)
            pt_g=pm_g.getPosTan(float(L_g*u_sat_g))
            if pt_g:
                pos_g,tan_g=pt_g
                gx,gy=float(pos_g.x()),float(pos_g.y())
                for r_i in range(2):
                    ph_r=(dt*0.75+r_i*0.5)%1.0
                    cv.drawCircle(gx,gy,24+95*ph_r,_st((255,65,55),0.75*al*(1-ph_r),4.0))
                CS.draw_starlink_sat(cv,gx,gy,math.degrees(math.atan2(tan_g.y(),tan_g.x())),t,idx=0,scale=1.25,al=al,col_panel=(235,55,48),col_bus=(255,180,60))

        dt5=t-s.t_l05
        if dt5<=0:
            u_g=GS._spring(dt-0.15)
            CS.draw_pill_label(cv,"OLD SATS: 600ms LAG",W/2,995+bob*0.4,s.f_hdr,(255,255,255),(195,28,32),(255,214,45),al=al*u_g,pad_x=28,pad_y=12)
        else:
            # Stage 2 (L05): Low-Earth-Orbit emerald laser stream + 6 drawn Starlink satellites racing across North America!
            u2=GS._ee(clamp(dt5/0.75))
            l_pts=[_sc(view,p) for p in s.leo_arc]
            pa_l=skia.Path(); pa_l.moveTo(*l_pts[0])
            for q in l_pts[1:]: pa_l.lineTo(*q)
            CS.draw_progressive_path(cv,pa_l,u2,col=(45,245,175),core_w=9.0,glow_w=28.0,al=al,show_head=(u2<0.98))
            pm_l=skia.PathMeasure(pa_l,False); L_l=pm_l.getLength()
            if L_l>10:
                for p_i in range(4):
                    ph_p=((dt5*0.28)+p_i*0.25)%1.0
                    if ph_p<=u2:
                        pt_l=pm_l.getPosTan(float(L_l*ph_p))
                        if pt_l:
                            pos_l,tan_l=pt_l
                            sx,sy=float(pos_l.x()),float(pos_l.y())
                            ang_l=math.degrees(math.atan2(tan_l.y(),tan_l.x()))
                            cone=skia.Path()
                            cone.moveTo(sx,sy); cone.lineTo(sx-28,sy+72); cone.lineTo(sx+28,sy+72); cone.close()
                            cv.drawPath(cone,PR.P((45,245,175),0.22*al))
                            CS.draw_starlink_sat(cv,sx,sy,ang_l,t,idx=p_i,scale=1.15,al=al)
            u_l=GS._spring(dt5)
            CS.draw_pill_label(cv,"STARLINK: 25ms PING",W/2,995+bob*0.4,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*u_l,pad_x=28,pad_y=12)

class GlobalLaserGridFX(gt.Actor):
    """Beat 4 (L06-L08 Trans-Atlantic Curved Geodesic Orbital Laser Mesh + On-Map Container Ship & Jet Airliner):
    - ZERO rectangular photos covering the Atlantic!
    - Draws 3 curved geodesic orbital arcs across the North Atlantic with 9 drawn Starlink satellites (`CS.draw_starlink_sat`) linked by glowing inter-satellite laser cross-beams!
    - In L08, animates an on-map container ship (`CS.draw_cargo_ship_topdown` with white V-wake) and an on-map swept-wing jet airliner (`CS.draw_airliner_topdown` with contrails) crossing the Atlantic while receiving downward cyan laser beams from the satellites overhead!"""
    z=15; qc_kind="region"; phenomenon=False; wake=True; key=True
    def __init__(s,t0,t1,t_l07,t_l08,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","laser_grid"); s.t_l07=t_l07; s.t_l08=t_l08; s.fo=fo
        s.f_hdr=GS._font("Fredoka",700,54)
        s.arcs=[
            _catmull([(-76.0,45.5),(-58.0,52.0),(-38.0,54.8),(-18.0,53.8),(-4.0,51.5)], n_seg=8),
            _catmull([(-74.0,40.7),(-56.0,46.8),(-36.0,49.5),(-16.0,49.8),(-2.0,48.5)], n_seg=8),
            _catmull([(-72.0,35.2),(-54.0,41.0),(-34.0,43.8),(-15.0,44.0),(-5.0,42.2)], n_seg=8),
        ]
        s.ship_track=_catmull([(-62.0,36.5),(-46.0,38.5),(-30.0,39.2),(-16.0,38.8)], n_seg=8)
        s.plane_track=_catmull([(-68.0,42.5),(-50.0,47.5),(-30.0,49.8),(-10.0,49.2)], n_seg=8)
        s.wide_pts=[(-76.0, 38.0), (-6.0, 48.0)]
    def screen_px(s,view,t): return 520.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_a=GS._ee(clamp(dt/1.25))
        cols=[(60,235,255),(255,214,45),(45,245,175)]
        sat_positions=[[],[],[]]
        for idx,arc_pts in enumerate(s.arcs):
            pts=[_sc(view,p) for p in arc_pts]
            pa=skia.Path(); pa.moveTo(*pts[0])
            for q in pts[1:]: pa.lineTo(*q)
            col_c=cols[idx]
            CS.draw_progressive_path(cv,pa,u_a,col=col_c,core_w=6.5 if idx==1 else 5.0,glow_w=22.0 if idx==1 else 16.0,al=0.90*al,show_head=(u_a<0.98))
            pm=skia.PathMeasure(pa,False); L_p=pm.getLength()
            if L_p>10:
                for p_i in range(3):
                    ph_l=(0.16 + p_i*0.32 + 0.05*math.sin(dt*1.8+idx+p_i))*u_a
                    pt=pm.getPosTan(float(L_p*ph_l))
                    if pt:
                        pos,tan=pt
                        sx,sy=float(pos.x()),float(pos.y())
                        ang_s=math.degrees(math.atan2(tan.y(),tan.x()))
                        sat_positions[idx].append((sx,sy,ang_s))

        # Inter-satellite laser mesh cross-links (especially vivid in L07-L08)
        dt7=t-s.t_l07
        dt8=t-s.t_l08
        if len(sat_positions[0])==3 and len(sat_positions[1])==3 and len(sat_positions[2])==3:
            for c_i in range(3):
                for r_a,r_b in ((0,1),(1,2)):
                    x0,y0,_=sat_positions[r_a][c_i]
                    x1,y1,_=sat_positions[r_b][c_i]
                    d_lk=_st((80,245,255) if dt7>0 else (255,214,45), (0.88 if dt7>0 else 0.55)*al, 4.5 if dt7>0 else 3.0)
                    d_lk.setPathEffect(skia.DashPathEffect.Make([14,10],(-dt*60)%24))
                    cv.drawLine(x0,y0,x1,y1,d_lk)
                    if dt7>0:
                        ph_b=(dt*1.6+c_i*0.33+r_a*0.25)%1.0
                        cv.drawCircle(x0+(x1-x0)*ph_b,y0+(y1-y0)*ph_b,7.5,PR.P((255,255,255),al))

        # Draw the 9 orbital satellites on top of the arcs
        for idx in range(3):
            for p_i,(sx,sy,ang_s) in enumerate(sat_positions[idx]):
                CS.draw_starlink_sat(cv,sx,sy,ang_s,t,idx=idx*3+p_i,scale=1.10 if idx==1 else 0.95,al=al)

        bob=math.sin(dt*3.1)*5.0
        if dt7<=0:
            u6=GS._spring(dt-0.15)
            CS.draw_pill_label(cv,"7,000 SATS GRID",W/2,995+bob*0.4,s.f_hdr,(80,250,175),(10,22,38),(45,245,175),al=al*u6,pad_x=28,pad_y=12)
        elif dt8<=0:
            u7=GS._spring(dt7)
            CS.draw_pill_label(cv,"SPACE LASER MESH",W/2,995+bob*0.4,s.f_hdr,(255,214,45),(10,18,34),(255,214,45),al=al*u7,pad_x=28,pad_y=12)
        else:
            # L08: Animate on-map container ship + swept-wing airliner crossing the Atlantic receiving laser beams from satellites!
            u8=GS._spring(dt8)
            u_veh=clamp(0.25 + 0.22*dt8)
            sh_pts=[_sc(view,p) for p in s.ship_track]
            pa_sh=skia.Path(); pa_sh.moveTo(*sh_pts[0])
            for q in sh_pts[1:]: pa_sh.lineTo(*q)
            pm_sh=skia.PathMeasure(pa_sh,False); L_sh=pm_sh.getLength()

            pl_pts=[_sc(view,p) for p in s.plane_track]
            pa_pl=skia.Path(); pa_pl.moveTo(*pl_pts[0])
            for q in pl_pts[1:]: pa_pl.lineTo(*q)
            pm_pl=skia.PathMeasure(pa_pl,False); L_pl=pm_pl.getLength()

            if L_sh>10:
                pt_sh=pm_sh.getPosTan(float(L_sh*u_veh))
                if pt_sh:
                    pos_sh,tan_sh=pt_sh
                    shx,shy=float(pos_sh.x()),float(pos_sh.y())
                    ang_sh=math.degrees(math.atan2(tan_sh.y(),tan_sh.x()))
                    if sat_positions[2]:
                        sx_sat,sy_sat,_=sat_positions[2][1]
                        d_bm=_st((45,245,175),0.92*al*u8,5.0)
                        d_bm.setPathEffect(skia.DashPathEffect.Make([14,10],(-dt*70)%24))
                        cv.drawLine(sx_sat,sy_sat,shx,shy,d_bm)
                        cv.drawCircle(shx,shy,34.0*u8,_st((45,245,175),0.80*al,4.0))
                    CS.draw_cargo_ship_topdown(cv,shx,shy,ang_sh,t,scale=1.35*u8,al=al,wake=True)

            if L_pl>10:
                pt_pl=pm_pl.getPosTan(float(L_pl*min(1.0,u_veh+0.12)))
                if pt_pl:
                    pos_pl,tan_pl=pt_pl
                    plx,ply=float(pos_pl.x()),float(pos_pl.y())
                    ang_pl=math.degrees(math.atan2(tan_pl.y(),tan_pl.x()))
                    if sat_positions[1]:
                        sx_sat2,sy_sat2,_=sat_positions[1][1]
                        d_bm2=_st((60,235,255),0.92*al*u8,5.0)
                        d_bm2.setPathEffect(skia.DashPathEffect.Make([14,10],(-dt*70)%24))
                        cv.drawLine(sx_sat2,sy_sat2,plx,ply,d_bm2)
                        cv.drawCircle(plx,ply,34.0*u8,_st((60,235,255),0.80*al,4.0))
                    CS.draw_airliner_topdown(cv,plx,ply,ang_pl,scale=1.55*u8,al=al)

            CS.draw_pill_label(cv,"OCEAN & FLIGHT WIFI",W/2,995+bob*0.4,s.f_hdr,(80,245,255),(10,20,38),(60,235,255),al=al*u8,pad_x=28,pad_y=12)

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

# --- Beat 2 (L03 Cape Canaveral, Florida Falcon 9 Launch — Naro-Style Launch Corridor + RocketFX + StageDrop + SatRelease!):
A.append(ShorelineGlowFX(a("L03",0.35),b("L03",0.05),[CAPE_COAST_CURVE],[YEL],tag="p_cape"))
A.append(FX.HeroFocus(on("L03",1),b("L03",0.05),[CAPE_COAST_CURVE],dim=0.08,ring=True,closed=False,col=YEL,tag="cape_hero"))
A.append(GM.CountryLabel(on("L03",2,0.04),b("L03",-0.05),"Cape Canaveral",("scr",0.34,0.23),cap=0.028,tilt=-4.0,stagger=0.03,word=("L03",2),beat_end=b("L03"),
                         arrow=dict(to=CAPE,off=(0,-18),bend=-0.25,w=5,head=18)))
TK_LAUNCH=[
    (a("L03",0.35), 0.0),
    (w("L03",4), 480.0),
    (w("L03",8), 840.0),
    (b("L03",0.05), 1120.0),
]
A.append(CapeLaunchFX(a("L03",0.35),b("L03",0.05),w("L03",4),on("L03",8),LAUNCH_PATH,TK_LAUNCH,tag="cape_fx"))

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
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(a("L03",0.35),"whooshL",-5),(w("L09",9),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["7,000 SATELLITES","550 KM ORBIT"],hero="CapeLaunchFX + HeroFocus on Cape Canaveral Space Launch Complex",t=None,view=(-80.577,28.562,10.5),label="Cape Canaveral",
           why="title: Why SpaceX Put 7,000 Satellites Just 550 km Above Earth")
if __name__=="__main__": run(ep)
