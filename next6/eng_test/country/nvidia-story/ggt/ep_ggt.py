"""nvidia-story — GGT Clean 85%-Open-Map, Steady Hold & Living Choreography Build v12 (2026-10-27 KST), ~58.1 s, Track 1: Company Story + Map.
100% faithful to `@GeoGlobeTales` visual cleanliness, steady camera holds, real archival/logo cutouts, & continuous living motion:
1. Steady Hold & Smooth Glide Discipline:
   - Destination holds stay rock-steady (`< 12%` gentle breathing drift, ZERO 2x-3x zoom-ins or yo-yo zoom-outs during explanations!).
   - Camera NEVER departs early while a beat's explanation is still speaking! Every destination holds until `b(L) + 0.12s`.
2. Staged Word-Synced Choreography & Continuous Living Motion (`t590u`):
   - Beat 1 (L02-L03 1993 San Jose Denny's): L02 traces progressive emerald perimeter + `"San Jose"` arrow + **Denny's** logo (floating & neon pulse); L03 pops `"1993"` + **NVIDIA** logo + **Jensen Huang** portrait medallion -> progressive circuit line + real **1993 NV1 Chip** die with active glowing circuit traces!
   - Beat 2 (L04-L05 Santa Clara CPU vs GPU): L04 draws `8 km` corridor (`dur=1.4s` with travelling signal pulse) + `"Santa Clara"` arrow; L05 springs in **NVIDIA** logo + `CPU · 1x Serial` vs `NVIDIA GPU · 1,000x Parallel!` laser lanes firing continuously.
   - Beat 3 (L06 10,000 km Pacific Bridge): Unbroken trans-Pacific arc + 3D jet linking pulsing emerald California & cyan Taiwan.
   - Beat 4 (L07-L08 Hsinchu TSMC Fab 12): L07 traces cyan perimeter + `"Hsinchu, Taiwan"` arrow + **TSMC** logo; L08 reveals real **300mm Silicon Wafer** with live scanning EUV laser beam, rotating cleanroom ring, and live transistor counter (`0B -> 80B Transistors`).
   - Beat 5 (L09 Return to Santa Clara HQ `w=3.2->2.9 km`): Twin Triangular `Endeavor HQ` & `Voyager HQ` roofs trace progressively with rotating energy rings & staged callouts.
   - Beat 6 (L10-L11 $4 Trillion Silicon Valley Wave): Progressive corridor with travelling AI data pulses + 4 3D Valuation Pillars (`1993 $40K -> 1999 $1B -> 2023 $1T -> NOW $4T`) growing sequentially (`stagger=0.65s`) across L10-L11!"""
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
for n in ("FadeCut","WipeCut","HeroFocus","NeonTerr","GlowRoute","DistLine","DaylightClarityFX","StateFillFX","ProgressivePerimeterFX","DinerBoothFX","CPUvsGPUFX","TransPacificFlightFX","WaferFabFX","HQCampusFX","AINetworkFX"):
    K.ROLL_SHAPES.add(n)

TRACK="company"
COUNTRY="USA"
LENGTH_WHY="58s @GeoGlobeTales unhurried narrative pacing: camera holds each destination steadily until explanation finishes before flying on"
OPENING_STYLE=dict(
    flag="full US flag at frame 0, peels off from east to west toward California with a glowing green/white front (returns at loop)",
    focus="San Jose / Silicon Valley ring on the California coast",
    camera="opens on the contiguous United States (4,400 km frame), drifts west-southwest toward California, then dives into San Jose"
)
TLK=dict(gaps={"L01":0.45,"L02":0.34,"L03":0.85,"L04":0.38,"L05":0.95,"L06":0.45,"L07":0.38,"L08":1.10,"L09":0.75,"L10":0.55},default_gap=0.35,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)

# ---------------------------------------------------------------- coordinates & geometry
DENNYS=(-121.8756,37.3873)        # 2655 Berryessa Rd, San Jose, CA
NV_HQ=(-121.9675,37.3708)         # 2788 San Tomas Expy, Santa Clara, CA (Endeavor & Voyager)
HSINCHU=(121.0114,24.7736)        # TSMC Fab 12, Hsinchu Science Park, Taiwan
R_E=6371.0
def hav(p,q):
    la1,la2=math.radians(p[1]),math.radians(q[1]); dl=math.radians(q[0]-p[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))
def lerp_pac(p,q,u):
    dlon=((q[0]-p[0]+180.0)%360.0)-180.0
    lon=((p[0]+dlon*u+180.0)%360.0)-180.0
    lat=p[1]+(q[1]-p[1])*u+6.5*math.sin(math.pi*u)
    return (lon,lat)

DENNYS_RING=[(-121.8764,37.3879),(-121.8748,37.3879),(-121.8748,37.3867),(-121.8764,37.3867),(-121.8764,37.3879)]
HQ_TRI1=[(-121.9695,37.3722),(-121.9662,37.3724),(-121.9676,37.3695),(-121.9695,37.3722)]
HQ_TRI2=[(-121.9658,37.3719),(-121.9628,37.3714),(-121.9646,37.3690),(-121.9658,37.3719)]
TSMC_RING=[(121.0085,24.7760),(121.0145,24.7760),(121.0145,24.7712),(121.0085,24.7712),(121.0085,24.7760)]

USA_RINGS=[r for r in M.BYISO["USA"]["rings"] if len(r)>400 and np.asarray(r)[:,0].min()>-130]

def km(k,lat=37.4): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera (Steady @GeoGlobeTales Holds + Smooth Inter-Region Glides!)
U0=V(-97.5,38.0,4400)
SEGS=[
    (0.0,1.25,V(-105.5,37.6,3300),"drift"),                        # L01 opening: contiguous USA -> drift west toward California
    (1.25,a("L02",0.10),V(-121.8756,37.3873,6.6),"move"),          # Dive into San Jose Berryessa Denny's, landing right as L02 begins!
    (a("L02",0.10),a("L03",0.0),V(-121.8756,37.3873,6.1),"drift"), # L02 STEADY hold on Denny's (6.6 -> 6.1 km, ratio=1.08)!
    (a("L03",0.0),b("L03",0.12),V(-121.8756,37.3873,5.5),"drift"), # L03 STEADY hold on Denny's (6.1 -> 5.5 km, ratio=1.11)!
    (b("L03",0.12),a("L04",0.55),V(-121.925,37.379,11.6),"move"),  # Smooth glide to 8 km Silicon Valley corridor!
    (a("L04",0.55),a("L05",0.0),V(-121.960,37.372,10.6),"drift"),  # L04 STEADY hold on corridor -> Santa Clara label & arrow (11.6 -> 10.6 km)!
    (a("L05",0.0),b("L05",0.12),V(-121.9675,37.3708,9.6),"drift"), # L05 STEADY hold on Santa Clara (10.6 -> 9.6 km, ratio=1.10)!
    (b("L05",0.12),a("L07",0.10),V(121.0114,24.7736,10.4),("arc",4200)), # Single unbroken trans-Pacific arc during L06, landing at Hsinchu!
    (a("L07",0.10),a("L08",0.0),V(121.0114,24.7736,9.5),"drift"),  # L07 STEADY hold on Hsinchu, Taiwan (10.4 -> 9.5 km, ratio=1.09)!
    (a("L08",0.0),b("L08",0.12),V(121.0114,24.7736,8.5),"drift"),  # L08 STEADY hold on TSMC Fab 12 (9.5 -> 8.5 km, ratio=1.12)!
    (b("L08",0.12),w("L09",6,0.20),V(-121.9662,37.3710,3.2),("arc",2850)), # Return across Pacific during 'Finished chips fly back to Santa Clara,'!
    (w("L09",6,0.20),b("L09",0.12),V(-121.9662,37.3710,2.9),"drift"),      # L09 STEADY hold on Santa Clara HQ (3.2 -> 2.9 km, ratio=1.10)!
    (b("L09",0.12),a("L10",0.55),V(-121.924,37.379,19.5),"move"),  # Widen smoothly across Silicon Valley AI corridor!
    (a("L10",0.55),b("L10",0.10),V(-121.921,37.378,18.2),"drift"), # L10 STEADY hold on Silicon Valley (19.5 -> 18.2 km, ratio=1.07)!
    (b("L10",0.10),w("L11",8,-0.15),V(-121.918,37.377,17.2),"drift"),      # L11 STEADY hold (18.2 -> 17.2 km, ratio=1.06)!
    (w("L11",8,-0.15),w("L11",10,0.05),V(-121.916,37.3765,16.8),"drift"),  # settled payoff on '$4 trillion giant'
    (w("L11",10,0.05),TOT,U0,"move"),                              # pull back to contiguous USA frame 0
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Clean GGT 1:1 Actors with Continuous Living Motion
def _sc(view,p): return gt.scr(view,*p)
def _path(view,pts,close=False):
    P=[_sc(view,p) for p in pts]; pa=skia.Path(); pa.moveTo(*P[0])
    for q in P[1:]: pa.lineTo(*q)
    if close: pa.close()
    return pa,P
def _st(c,a_,wd,bl=0,cap=skia.Paint.kRound_Cap):
    q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q

class FadeCut(Cutout):
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0

class WipeCut(FadeCut):
    def __init__(s,t0,t1,shape,keys,d=(-0.92,0.38),**kw):
        super().__init__(t0,t1,shape,**kw); s.keys=keys; n=math.hypot(*d); s.d=(d[0]/n,d[1]/n); s.rings=shape
    def u(s,t):
        k=s.keys
        if t<=k[0][0]: return k[0][1]
        for (ta,ua),(tb,ub) in zip(k,k[1:]):
            if t<=tb: v=(t-ta)/max(1e-6,tb-ta); v=v*v*(3-2*v); return ua+(ub-ua)*v
        return k[-1][1]
    def draw(s,cv,view,t):
        u=s.u(t)
        if u>=0.999: return
        dx,dy=s.d; px,py=-dy,dx; cs=[x*dx+y*dy for x in (0,W) for y in (0,H)]; s0,s1=min(cs)-40,max(cs)+40; sf=s0+(s1-s0)*u
        R=3*(W+H); cx,cy=dx*sf,dy*sf
        clip=skia.Path(); clip.moveTo(cx+px*R,cy+py*R); clip.lineTo(cx-px*R,cy-py*R); clip.lineTo(cx-px*R+dx*R,cy-py*R+dy*R); clip.lineTo(cx+px*R+dx*R,cy+py*R+dy*R); clip.close()
        cv.save(); cv.clipPath(clip,doAntiAlias=True); super().draw(cv,view,t); cv.restore()
        if 0.002<u<0.998:
            shp=skia.Path()
            for r in s.rings:
                pa,_=_path(view,r,True); shp.addPath(pa)
            cv.save(); cv.clipPath(shp,doAntiAlias=True)
            a0,a1=(cx+px*R,cy+py*R),(cx-px*R,cy-py*R)
            cv.drawLine(*a0,*a1,_st((118,185,0),0.55,28,12)); cv.drawLine(*a0,*a1,_st((255,255,255),0.95,5))
            cv.restore()

class DistLine(gt.Actor):
    z=14; qc_kind="line"; wake=True
    def __init__(s,t0,t1,p,q,fo=0.25,side=1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.font=skia.Font(K._tf("Fredoka",700),52); s.txt=f"{s.km:,} km"
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u=FX._ee(gt.clamp(dt/1.25)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q)
        pa=skia.Path(); pa.moveTo(float(x0),float(y0)); pa.lineTo(float(x1),float(y1))
        CS.draw_progressive_path(cv,pa,u,col=(118,245,65),core_w=5.5,glow_w=18.0,al=al,show_head=(u<0.98))
        ph=(dt*0.75)%1.0
        if ph<=u:
            px,py=x0+(x1-x0)*ph,y0+(y1-y0)*ph
            cv.drawCircle(px,py,15,PR.P((118,245,65),0.80*al,blur=6))
            cv.drawCircle(px,py,7.5,PR.P((255,255,255),al))
        if u>0.45:
            k=gt.clamp((u-0.45)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; oy=56*s.side
            GS._cstr(cv,s.txt,mx,my+oy+16,s.font,(255,255,255),al*k,outline_w=10.0)

class DinerBoothFX(gt.Actor):
    """Beat 1 (L02-L03 1993 San Jose Denny's): Staged word-synced reveal + continuous living motion!
    - Stage 1 (`on('L02',4)`: `'Berryessa Denny's'`): Official **Denny's** logo card pops in on the left with floating motion & neon diner pulse.
    - Stage 2 (`on('L03',2)`: `'three engineers sketched'`): Real **Jensen Huang** circular portrait medallion pops in below with active emerald halo ring.
    - Stage 3 (`on('L03',5)`: `'NVIDIA here over bottomless coffee'`): Official **NVIDIA** logo card + real **1993 NV1 Chip** die pop in with travelling circuit pulses!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,t_jh,t_nv,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","diner"); s.at=at; s.fo=fo
        s.t_jh=t_jh; s.t_nv=t_nv
        s.im_jh=CS.archival_sticker("jensen_huang.jpg", 180, 180, circle=True, rim_px=7)
        s.im_die=CS.archival_sticker("gpu_die.jpg", 205, 165, circle=False, rim_px=7)
        s.im_nv=CS.logo_card_sticker("nvidia_logo.png", w=205, h=74, pad=10, rim_px=5)
        s.im_den=CS.logo_card_sticker("dennys_logo.png", w=175, h=74, pad=10, rim_px=5)
        s.f_nm=GS._font("Fredoka",700,26)
    def screen_px(s,view,t): return 340.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at)
        cx,cy=W/2,by+s.callout_offset[1]
        # Continuous emerald pulse ring at Berryessa Denny's
        ph_r=(dt*1.1)%1.0
        cv.drawCircle(bx,by,22+110*ph_r,_st((118,245,70),0.75*al*(1-ph_r),4.0))

        # Stage 1 (L02): Official Denny's logo card with continuous float
        u_den=GS._spring(dt)
        if u_den>0.02:
            bob0=math.sin(dt*3.0)*6.5
            SA.draw_img(cv,s.im_den,bx-185,by-38+bob0,scale=0.92*u_den*(1.0+0.025*math.sin(dt*3.6)),rot_deg=math.cos(dt*2.2)*2.0,al=al)

        # Stage 2 (L03 'three engineers'): Leader line + Jensen Huang portrait medallion
        dt_jh=t-s.t_jh
        if dt_jh>0:
            u_ln=GS._ee(clamp(dt_jh/0.45))
            pa=skia.Path(); pa.moveTo(float(bx),float(by+22)); pa.lineTo(float(cx-150),float(cy-90))
            CS.draw_progressive_path(cv,pa,u_ln,col=(118,245,70),core_w=4.5,glow_w=14.0,al=al,show_head=(u_ln<0.95))
            u1=GS._spring(dt_jh)
            bob1=math.cos(dt*2.9)*7.0
            SA.draw_img(cv,s.im_jh,cx-150,cy-6+bob1,scale=1.02*u1*(1.0+0.025*math.cos(dt*3.4)),rot_deg=math.sin(dt*2.1)*1.8,al=al)
            GS._cstr(cv,"Jensen Huang",cx-150,cy+114*u1+bob1*0.5,s.f_nm,(255,255,255),al*u1,outline_w=8.0)

        # Stage 3 (L03 'NVIDIA'): Official NVIDIA logo + 1993 NV1 Chip die + travelling circuit link
        dt_nv=t-s.t_nv
        if dt_nv>0:
            u2=GS._spring(dt_nv)
            bob2=math.sin(dt*3.2+1.2)*6.5
            SA.draw_img(cv,s.im_nv,bx+185,by-38-bob2*0.7,scale=0.92*u2*(1.0+0.025*math.sin(dt*3.8)),rot_deg=math.sin(dt*2.4)*2.0,al=al)
            # Progressive circuit bridge between Jensen Huang and 1993 NV1 Chip
            u_br=GS._ee(clamp(dt_nv/0.50))
            pa_b=skia.Path(); pa_b.moveTo(float(cx-45),float(cy-6)); pa_b.lineTo(float(cx+45),float(cy-6))
            CS.draw_progressive_path(cv,pa_b,u_br,col=(118,255,75),core_w=5.0,glow_w=16.0,al=al,show_head=False)
            ph_c=(dt*1.8)%1.0
            cv.drawCircle(cx-45+90*ph_c,cy-6,9,PR.P((255,255,255),0.95*al))
            SA.draw_img(cv,s.im_die,cx+155,cy-6+bob2,scale=1.02*u2*(1.0+0.03*math.sin(dt*4.0)),rot_deg=3.0+math.cos(dt*2.5)*2.2,al=al)
            GS._cstr(cv,"1993 NV1 Chip",cx+155,cy+114*u2+bob2*0.5,s.f_nm,(118,255,75),al*u2,outline_w=8.0)

class CPUvsGPUFX(gt.Actor):
    """Beat 2 (L05 Santa Clara): Enters AFTER camera has settled on Santa Clara!
    Clean progressive comparison separating `CPU · 1x Serial` vs `NVIDIA GPU · 1,000x Parallel!` with continuous high-speed parallel laser bursts!"""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 215)
    def __init__(s,t0,t1,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","gpu"); s.at=at; s.fo=fo
        s.f_hd=GS._font("Fredoka",700,32)
        s.im_nv=CS.logo_card_sticker("nvidia_logo.png", w=195, h=70, pad=10, rim_px=5)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at); u=GS._spring(dt)
        bob=math.sin(dt*3.1)*5.5
        SA.draw_img(cv,s.im_nv,bx,by-92+bob,scale=0.92*u*(1.0+0.025*math.sin(dt*3.6)),al=al)
        x,y=W/2,by+s.callout_offset[1]
        cv.save(); cv.translate(x,y); cv.scale(u,u)
        x0,x1=-330.0,330.0
        u_draw=GS._ee(clamp(dt/0.55))
        x_end=x0+(x1-x0)*u_draw
        y_cpu=-92.0
        GS._lstr(cv,"CPU · 1x Serial",x0,y_cpu-22,s.f_hd,(255,105,95),al,outline_w=8.0)
        cv.drawLine(x0,y_cpu,x_end,y_cpu,_st((0,0,0),0.55*al,14,5))
        cv.drawLine(x0,y_cpu,x_end,y_cpu,_st((255,255,255),0.92*al,6.0))
        u_cpu=((dt)*0.36)%1.0
        px_c=x0+(x1-x0)*u_cpu
        cv.drawCircle(px_c,y_cpu,18,PR.P((255,55,45),0.88*al,blur=6))
        cv.drawCircle(px_c,y_cpu,11,PR.P((255,255,255),al))
        cv.drawLine(x0-25,-52,x0-25+(x1-x0+50)*u_draw,-52,_st((255,214,60),0.65*al,14,6))
        cv.drawLine(x0-25,-52,x0-25+(x1-x0+50)*u_draw,-52,_st((255,255,255),0.96*al,4.5))
        GS._lstr(cv,"NVIDIA GPU · 1,000x Parallel!",x0,-12.0,s.f_hd,(118,255,75),al,outline_w=8.0)
        for l_i in range(10):
            ly=14.0+l_i*16.0
            cv.drawLine(x0,ly,x_end,ly,_st((0,0,0),0.45*al,9,3))
            cv.drawLine(x0,ly,x_end,ly,_st((118,235,60),0.55*al,4.5))
            ph=((dt)*3.4+l_i*0.11)%1.0
            sx=x0+(x1-x0)*ph
            ex=min(x1,sx+135.0)
            cv.drawLine(sx,ly,ex,ly,_st((118,255,80),0.95*al,9.0,3))
            cv.drawLine(sx,ly,ex,ly,_st((255,255,255),0.98*al,3.5))
        cv.restore()

class TransPacificFlightFX(gt.Actor):
    """Beat 3 (L06): Progressive North Pacific Supply-Chain Bridge (`10,000 km`) linking emerald California & cyan Taiwan
    using `CS.draw_progressive_path` + 3D studio plane + bold standalone labels (zero rectangular boxes!)."""
    z=22; qc_kind="region"; vehicle=True; wake=True; key=True
    def __init__(s,t0,t1,p0,p1,dur=2.4,fo=0.20,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","flight"); s.p0=p0; s.p1=p1; s.dur=dur; s.fo=fo
        s.path=[lerp_pac(p0,p1,u) for u in np.linspace(0,1,56)]
        s.im_pl=CS.hf_img("plane")
        s.f_lb=GS._font("Fredoka",700,38)
    def screen_px(s,view,t): return 220.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01 or t<s.t0: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur))
        pts=[_sc(view,p) for p in s.path]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        head=CS.draw_progressive_path(cv,pa,u,col=(118,245,65),core_w=6.5,glow_w=22.0,al=al,show_head=True)
        for (px,py),t_m,col_l in ((pts[0],"California",(118,255,75)),(pts[-1],"Taiwan",(80,235,255))):
            if 90<px<W-90 and 220<py<1260:
                GS._cstr(cv,t_m,px,py+58,s.f_lb,col_l,al,outline_w=10.0)
        if head and s.im_pl is not None:
            hx,hy,ang=head
            SA.draw_img(cv,s.im_pl,hx,hy,scale=0.19,rot_deg=ang+45.0,al=al)

class WaferFabFX(gt.Actor):
    """Beat 4 (L07-L08 Hsinchu TSMC): Staged word-synced reveal + continuous living motion!
    - Stage 1 (`on('L07',5)`: `'TSMC's giant silicon foundries'`): Official **TSMC** logo card pops in on the right with floating motion.
    - Stage 2 (`on('L08',3)`: `'extreme ultraviolet lasers etch billions of transistors onto each wafer'`): Real **300mm Silicon Wafer** photo springs in with live scanning EUV laser beam, rotating cleanroom ring, and live climbing transistor counter (`0B -> 80B Transistors`)!"""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 220)
    def __init__(s,t0,t1,t_waf,at,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","wafer"); s.at=at; s.fo=fo
        s.t_waf=t_waf
        s.im_waf=CS.archival_sticker("silicon_wafer.jpg", 225, 225, circle=True, rim_px=8)
        s.im_tsmc=CS.logo_card_sticker("tsmc_logo.png", w=185, h=84, pad=10, rim_px=5)
        s.f_sub=GS._font("Fredoka",700,30)
    def screen_px(s,view,t): return 330.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        bx,by=_sc(view,s.at); u_ts=GS._spring(dt)
        bob_t=math.sin(dt*3.0)*6.0
        SA.draw_img(cv,s.im_tsmc,bx+185,by-32+bob_t,scale=0.92*u_ts*(1.0+0.025*math.sin(dt*3.5)),rot_deg=math.cos(dt*2.2)*2.0,al=al)

        dt_w=t-s.t_waf
        if dt_w>0:
            u=GS._spring(dt_w)
            x,y=W/2,by+s.callout_offset[1]+math.cos(dt*2.7)*5.0
            u_ln=GS._ee(clamp(dt_w/0.40))
            pa=skia.Path(); pa.moveTo(float(bx),float(by+20)); pa.lineTo(float(x),float(y-115))
            CS.draw_progressive_path(cv,pa,u_ln,col=(80,235,255),core_w=4.5,glow_w=14.0,al=al,show_head=(u_ln<0.95))
            # Rotating cleanroom EUV ring around wafer
            d_ring=_st((80,235,255),0.85*al,5.0); d_ring.setPathEffect(skia.DashPathEffect.Make([18,12],(-t*70)%30))
            cv.drawCircle(x,y,126*u,d_ring)
            SA.draw_img(cv,s.im_waf,x,y,scale=1.02*u,rot_deg=dt_w*14.0,al=al)
            ly=y+math.sin(dt_w*4.5)*85.0*u
            cv.drawLine(x-110*u,ly,x+110*u,ly,_st((80,245,255),0.9*al,12,5))
            cv.drawLine(x-110*u,ly,x+110*u,ly,_st((255,255,255),0.98*al,3.8))
            n_tr=int(round(80*clamp(dt_w/3.2)))
            GS._cstr(cv,f"300mm EUV Wafer · {max(1,n_tr)}B Transistors",x,y+144*u,s.f_sub,(80,235,255),al*u,outline_w=9.0)

class HQCampusFX(gt.Actor):
    """Beat 5 (L09 Santa Clara w=3.2->2.9 km): Enters AFTER camera has landed back in Santa Clara on razor-sharp `sc16_hr`!
    Twin Triangular Endeavor & Voyager HQ buildings tracing progressively in emerald green with rotating energy pulses & sequential callouts."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,tri1,tri2,fo=0.25,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","hq"); s.t1_=tri1; s.t2_=tri2; s.fo=fo
    def screen_px(s,view,t): return 260.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.18,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        u_tr=GS._ee(clamp(dt/0.75))
        centers=[]
        for idx,tri in enumerate((s.t1_,s.t2_)):
            pa,P=_path(view,tri,True)
            pulse_a=0.34+0.12*math.sin(dt*4.0+idx)
            cv.drawPath(pa,PR.P((118,235,60),pulse_a*al*u_tr))
            CS.draw_progressive_path(cv,pa,u_tr,col=(118,245,65),core_w=6.0,glow_w=20.0,al=al,show_head=True)
            cx=sum(p[0] for p in P[:-1])/3.0; cy=sum(p[1] for p in P[:-1])/3.0
            centers.append((cx,cy))
        if len(centers)==2:
            CS.draw_progressive_callout(cv,centers[0][0],centers[0][1],centers[0][0]-95,centers[0][1]-135+math.sin(dt*3.0)*5.0,"Endeavor HQ",dt-0.08,
                                        col=(255,255,255),dot_col=(118,245,70),sz=44,bend=-0.24,al=al)
            CS.draw_progressive_callout(cv,centers[1][0],centers[1][1],centers[1][0]+95,centers[1][1]+135+math.cos(dt*3.0)*5.0,"Voyager HQ",dt-0.55,
                                        col=(255,255,255),dot_col=(255,214,40),sz=44,bend=0.24,al=al)

class AINetworkFX(gt.Actor):
    """Beat 6 (L10-L11): Progressive Silicon Valley AI corridor with travelling AI data pulses + 4 crisp 3D Isometric Extruded Pillars
    (`1993 $40K`, `1999 $1B`, `2023 $1T`, `NOW $4T`) rising sequentially (`stagger=0.65s`) across L10-L11!"""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,hubs,fo=0.30,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","ainet"); s.hubs=hubs; s.fo=fo
        s.f_vl=GS._font("Fredoka",700,32)
        s.f_yr=GS._font("Fredoka",700,24)
    def screen_px(s,view,t): return 380.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.20,s.fo)
        if al<=0.01 or t<s.t0: return
        dt=t-s.t0
        pts=[_sc(view,h) for h in s.hubs]
        u_net=GS._ee(clamp(dt/0.85))
        pa_n=skia.Path(); pa_n.moveTo(*pts[0]); pa_n.lineTo(*pts[1])
        CS.draw_progressive_path(cv,pa_n,u_net,col=(118,245,65),core_w=5.5,glow_w=18.0,al=al,show_head=(u_net<0.98))
        # Continuous travelling AI data packet between NVIDIA HQ and 1993 Diner
        ph_d=(dt*0.85)%1.0
        if ph_d<=u_net:
            qx=pts[0][0]+(pts[1][0]-pts[0][0])*ph_d; qy=pts[0][1]+(pts[1][1]-pts[0][1])*ph_d
            cv.drawCircle(qx,qy,15,PR.P((118,255,75),0.85*al,blur=5))
            cv.drawCircle(qx,qy,7.5,PR.P((255,255,255),al))
        CS.draw_progressive_callout(cv,pts[0][0],pts[0][1],pts[0][0]-90,pts[0][1]-110,"NVIDIA HQ",dt,
                                    col=(255,255,255),dot_col=(118,245,70),sz=42,bend=-0.22,al=al)
        CS.draw_progressive_callout(cv,pts[1][0],pts[1][1],pts[1][0]+90,pts[1][1]-110,"1993 Diner",dt-0.35,
                                    col=(255,255,255),dot_col=(255,214,40),sz=42,bend=0.22,al=al)
        u=GS._spring(dt)
        cx,by_base=W/2,1150.0
        bars=[
            (-255,  54, "$40K", "1993", (80,215,255), (35,125,175)),
            ( -85, 102, "$1B",  "1999", (95,235,135), (42,145,75)),
            (  85, 172, "$1T",  "2023", (118,245,65), (55,155,24)),
            ( 255, 255, "$4T",  "NOW",  (255,218,45), (195,135,12)),
        ]
        pts_top=[]
        for idx,(ox,bh_b,v_txt,y_txt,c_front,c_side) in enumerate(bars):
            grow=GS._ee(clamp((dt-0.15-idx*0.65)/0.75))*u
            if grow<=0.02: continue
            bob_b=math.sin(dt*3.2+idx)*4.0 if grow>=0.98 else 0.0
            bx_p=cx+ox; h_cur=bh_b*grow+bob_b; w_p=86.0
            front=skia.Rect.MakeXYWH(bx_p-w_p/2,by_base-h_cur,w_p,h_cur)
            side=skia.Path()
            side.moveTo(bx_p+w_p/2,by_base-h_cur); side.lineTo(bx_p+w_p/2+22,by_base-h_cur-16)
            side.lineTo(bx_p+w_p/2+22,by_base-16); side.lineTo(bx_p+w_p/2,by_base); side.close()
            top=skia.Path()
            top.moveTo(bx_p-w_p/2,by_base-h_cur); top.lineTo(bx_p-w_p/2+22,by_base-h_cur-16)
            top.lineTo(bx_p+w_p/2+22,by_base-h_cur-16); top.lineTo(bx_p+w_p/2,by_base-h_cur); top.close()
            cv.drawRect(front,_st((0,0,0),0.55*al,14,6))
            cv.drawRect(front,PR.P(c_front,al))
            cv.drawPath(side,PR.P(c_side,al))
            cv.drawPath(top,PR.P((255,255,255),0.92*al))
            cv.drawRect(front,_st((255,255,255),0.96*al,4.0))
            cv.drawPath(side,_st((255,255,255),0.92*al,3.5))
            pts_top.append((bx_p+8,by_base-h_cur-22))
            GS._cstr(cv,v_txt,bx_p+6,by_base-h_cur-32,s.f_vl,c_front,al)
            GS._cstr(cv,y_txt,bx_p,by_base+36,s.f_yr,(255,255,255),al)
        if len(pts_top)>=2:
            pa=skia.Path(); pa.moveTo(*pts_top[0])
            for q in pts_top[1:]: pa.lineTo(*q)
            CS.draw_progressive_path(cv,pa,clamp((dt-0.45)/2.20),col=(255,214,40),core_w=5.5,glow_w=16.0,al=al,show_head=True)

# ---------------------------------------------------------------- actors
A=[]; GRN=(118,225,50); CYAN=(80,225,255); YEL=(255,214,40)
NUM=("scr",0.5,0.255)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)

A.append(GS.DaylightClarityFX(0.6,TOT-0.6,alpha=0.08,tag="clarity"))

# --- L01 hook: whole contiguous USA under waving US flag -> wipes west toward California; ring on San Jose
UCUT=WipeCut(-1.0,2.1,USA_RINGS,[(0.55,0.0),(1.55,1.0)],d=(-0.92,0.38),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.3,fo=0.15,**GCUT)
UTEX=skia.Image.fromarray(usflag.for_cutout(UCUT,USA_RINGS,M.merc),colorType=skia.kRGBA_8888_ColorType); UCUT.tex=UTEX; A.append(UCUT)
UCUT2=WipeCut(TOT-1.7,TOT+1.0,USA_RINGS,[(TOT-1.7,1.0),(TOT-0.35,0.0)],d=(-0.92,0.38),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.05,fo=0.3,**GCUT); UCUT2.tex=UTEX; A.append(UCUT2)
UL=dict(cap=0.036,tilt=-4.0,arrow=dict(to=(-119.5,36.8),off=(0,0),bend=-0.28,w=6,head=24))
A.append(GM.CountryLabel(-1.0,0.95,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(GM.CountryLabel(TOT-1.15,TOT+1.0,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(K.OpenRing(on("L01",3),b("L01",0.1),DENNYS,r=72,col=GRN,w=8))
A.append(FX.HeroFocus(on("L01",5),a("L02",0.35),[DENNYS_RING],dim=0.0,ring=False,closed=True,col=GRN,core=3.0,glow=12,tag="hook"))

# --- Beat 1 (L02-L03 Berryessa Denny's in San Jose): Steady `6.6->5.5 km` hold -> Staged Denny's (L02) -> Jensen & NV1 Chip (L03)!
A.append(CS.ProgressivePerimeterFX(a("L02",0.10),b("L03",0.12),[DENNYS_RING],col=GRN,fill_a=0.38,core=6.0,glow=20,trace_dur=0.55,tag="sf_dennys"))
A.append(FX.HeroFocus(on("L02",3),b("L03",0.12),[DENNYS_RING],dim=0.16,ring=True,closed=True,col=GRN,tag="dennys"))
A.append(GM.CountryLabel(on("L02",6,0.04),b("L02",-0.05),"San Jose",(-121.8756,37.3925),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",6),beat_end=b("L02"),
                         arrow=dict(to=DENNYS,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(GM.BigNum(on("L03",1),w("L03",5,-0.1),"1993",NUM,165,col=(255,218,45),word=("L03",1),beat_end=w("L03",5)))
A.append(DinerBoothFX(on("L03",2,0.10),b("L03",0.12),on("L03",2,0.10),on("L03",5),DENNYS,tag="sketch"))

# --- Beat 2 (L04-L05 Santa Clara CPU vs Parallel GPU): Steady `11.6->9.6 km` hold -> DistLine + 'Santa Clara' -> CPU vs GPU!
A.append(CS.ProgressivePerimeterFX(a("L04",0.55),b("L05",0.12),[HQ_TRI1,HQ_TRI2],col=GRN,fill_a=0.38,core=6.0,glow=20,trace_dur=0.55,tag="sf_hq1"))
A.append(DistLine(a("L04",0.55),b("L04",0.12),DENNYS,NV_HQ,side=1,tag="d_sc"))
A.append(GM.CountryLabel(on("L04",5,0.04),b("L04",-0.05),"Santa Clara",(-121.9675,37.402),cap=0.026,tilt=-4.0,stagger=0.03,word=("L04",5),beat_end=b("L04"),
                         arrow=dict(to=NV_HQ,off=(0,-18),bend=0.25,w=5,head=18)))
A.append(FX.HeroFocus(on("L04",8),b("L05",0.12),[HQ_TRI1,HQ_TRI2],dim=0.16,ring=True,closed=True,col=GRN,tag="sc_hq"))
A.append(CPUvsGPUFX(on("L05",1),b("L05",0.12),NV_HQ,tag="gpu"))

# --- Beat 3 (L06 10,000 km Pacific Bridge: Starts at `b("L05",0.12)` AFTER L05 finishes, lands at Hsinchu at `a("L07",0.10)`)
A.append(GS.StateFillFX(b("L05",0.12),a("L07",0.10),[("USA","California")],col=GRN,fill_a=0.45,core=6.0,glow=22,stagger=0.0,tag="sf_ca"))
A.append(GS.StateFillFX(on("L06",3),a("L07",0.35),["TWN"],col=CYAN,fill_a=0.45,core=6.0,glow=22,stagger=0.0,tag="sf_tw"))
A.append(TransPacificFlightFX(b("L05",0.12),a("L07",0.10),NV_HQ,HSINCHU,dur=2.4,tag="pac_out"))
A.append(GM.BigNum(on("L06",5),b("L06",-0.05),"10,000 km",NUM,165,col=(255,218,45),word=("L06",5),beat_end=b("L06")))

# --- Beat 4 (L07-L08 Hsinchu, Taiwan: Steady `10.4->8.5 km` hold -> Staged TSMC Logo (L07) -> 300mm EUV Wafer (L08)!)
A.append(CS.ProgressivePerimeterFX(a("L07",0.10),b("L08",0.12),[TSMC_RING],col=CYAN,fill_a=0.38,core=6.0,glow=20,trace_dur=0.55,tag="sf_tsmc"))
A.append(FX.HeroFocus(on("L07",1),b("L08",0.12),[TSMC_RING],dim=0.16,ring=True,closed=True,col=CYAN,tag="tsmc"))
A.append(GM.CountryLabel(on("L07",1,0.06),b("L07",-0.05),"Hsinchu, Taiwan",(121.0114,24.789),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",1),beat_end=b("L07"),
                         arrow=dict(to=HSINCHU,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(WaferFabFX(on("L08",1,0.10),b("L08",0.12),on("L08",3),HSINCHU,tag="wafer"))

# --- Beat 5 (L09 Return Across Pacific `b("L08",0.12)..w("L09",6,0.08)` -> Steady `3.2->2.9 km` on Santa Clara HQ for `HQCampusFX`)
A.append(TransPacificFlightFX(b("L08",0.12),w("L09",6,0.08),HSINCHU,NV_HQ,dur=2.0,tag="pac_back"))
A.append(HQCampusFX(w("L09",6,0.10),b("L09",0.12),HQ_TRI1,HQ_TRI2,tag="hq_tri"))
A.append(FX.HeroFocus(w("L09",6,0.10),b("L10",0.12),[HQ_TRI1,HQ_TRI2],dim=0.16,ring=True,closed=True,col=GRN,tag="rings"))

# --- Beat 6 (L10-L11 3D Extruded $4T Pillars on Silicon Valley Map): Steady `19.5->16.8 km` hold -> Pillars rise sequentially!
A.append(AINetworkFX(a("L10",0.55),w("L11",10,0.05),[NV_HQ,DENNYS],tag="ainet"))
A.append(GM.BigNum(on("L11",8),w("L11",10,0.20),"$4T",NUM,185,col=(255,218,45),word=("L11",8),beat_end=b("L11")))
A.append(FX.HeroFocus(w("L11",8,-0.06),w("L11",10,0.20),[HQ_TRI1,HQ_TRI2,DENNYS_RING],dim=0.18,ring=True,closed=True,col=GRN,tag="payoff"))
A.append(FX.HeroFocus(w("L11",10,0.08),TOT-0.5,[DENNYS_RING],dim=0.0,ring=False,closed=True,col=GRN,core=3.0,glow=12,tag="payoff2"))

# ---- semantics / focus / hero / payoff
DECL=[
    ("CountryLabel","label","country / city names on their spoken word (rule K)"),
    ("BigNum","number","year 1993, distance 10,000 km, and $4T valuation shown as big text (rule L3)"),
]
FOCUS={
    "L01":"HeroFocus&#hook","L02":"San Jose","L03":"DinerBoothFX","L04":"Santa Clara",
    "L05":"CPUvsGPUFX","L06":"TransPacificFlightFX&#pac_out","L07":"Hsinchu, Taiwan","L08":"WaferFabFX",
    "L09":"HQCampusFX","L10":"AINetworkFX","L11":"HeroFocus&#payoff"
}
HERO=dict(words=r"\b(diner|Denny's|foundries|rings|giant)\b",actor="HeroFocus",exempt=("L01","L11"))
PAYOFF=dict(line="L11",word=8,tag="payoff")
PLACES=["Nvidia","San Jose","Santa Clara","Taiwan","Hsinchu"]
HISTORY={"L03":"1993 founding beat at Berryessa Denny's: the same roadside diner building still stands at 2655 Berryessa Rd in current imagery"}
IMAGERY_YEAR=2020

CAPS={
    "L01":["How did one","San Jose diner booth","build the world's","top chip company?"],
    "L02":["This is the","Berryessa Denny's","in San Jose, California."],
    "L03":["In 1993,","three engineers sketched","NVIDIA here over coffee."],
    "L04":["less than 10 km west","in Santa Clara,","they designed a","new processor:"],
    "L05":["a graphics chip","running thousands of","calculations at once."],
    "L06":["To build it,","NVIDIA looked ~10,000 km","across the Pacific,"],
    "L07":["to Hsinchu, Taiwan,","home of TSMC's","silicon foundries."],
    "L08":["Inside cleanrooms,","EUV lasers etch billions","of transistors on wafers."],
    "L09":["Finished chips fly","back to Santa Clara's","glass headquarters."],
    "L10":["When the AI boom hit,","those chips became","the engine of AI."],
    "L11":["One roadside diner,","one ocean bridge,","a $4 trillion giant."]
}

CLOUD_OK={"world4":"NASA Blue Marble NG global base","nam6":"North America z5 has northern Canadian snow/ice outside our US/Pacific frames"}
COVER_OK={
    "nam6":"trans-Pacific frames where camera is over Western Pacific / Taiwan",
    "west8_hr":"California regional bridge frames",
    "tw9_hr":"Taiwan frames when camera is in California",
    "sv11_hr":"Silicon Valley regional frames when camera is in Taiwan or wide US",
    "hsin13_hr":"Hsinchu regional frames when camera is in California",
    "sv14_hr":"San Jose/Santa Clara high-res frames when camera is in Taiwan",
    "hsin15_hr":"TSMC Hsinchu high-res frames when camera is in California",
    "sc16_hr":"Santa Clara close frames when camera is in Taiwan"
}
LAYERS=[
    ("world4",0,0,0),
    ("nam6",2400,3400,0.08),
    ("west8_hr",18000,28000,0.22),
    ("tw9_hr",42000,58000,0.12),
    ("sv11_hr",160000,220000,0.08),
    ("hsin13_hr",160000,220000,0.08),
    ("sv14_hr",580000,780000,0.08),
    ("hsin15_hr",520000,720000,0.08),
    ("sc16_hr",850000,1200000,0.08)
]
BLURS=[]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("nvidia-story",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=21,beat_snap=False),
    extra_sfx=CS.build_ggt_sfx(TL,SEGS,A)+[(w("L11",8),"ding",-4)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["DINER TO","$4T CHIP GIANT"],hero="CPUvsGPUFX + DistLine (San Jose Denny's to Santa Clara NVIDIA HQ)",t=None,view=(-121.922,37.379,16),label="Silicon Valley",
           why="title: How a Roadside Diner Built a $4 Trillion Chip Giant")
if __name__=="__main__": run(ep)
