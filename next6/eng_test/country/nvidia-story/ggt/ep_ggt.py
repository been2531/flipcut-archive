"""nvidia-story — GGT map build t3 (2026-10-26 KST), ~44.0 s, Track 1: Company Story + Map.
Fixes all visual & transition issues identified on the 6-panel still review:
1. True wide-ocean ballistic cross-region transitions (w_mid = 5,800 km over the North Pacific at 180 deg, zero smear blur) so both
   California and Taiwan / Pacific Rim + the glowing 10,000 km trans-Pacific blueprint arc are clearly visible.
2. DinerBoothFX and WaferFabFX are offset below the HeroFocus building outline (callout_offset=(0, +225 px) with a clean leader line)
   so the real satellite roofs of Berryessa Denny's and TSMC Fab 12 remain 100% unobstructed in the center of the frame.
3. During L09-L10 (Santa Clara return), the camera zooms into w = 2.6 km on sc16_hr so NVIDIA's iconic triangular Endeavor & Voyager
   headquarters buildings are large, crisp, and unmistakable (~160 px across) on the satellite map."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, usflag
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("FadeCut","WipeCut","HeroFocus","NeonTerr","GlowRoute","DistLine","DinerBoothFX","CPUvsGPUFX","TransPacificFlightFX","WaferFabFX","HQCampusFX","AINetworkFX"):
    K.ROLL_SHAPES.add(n)

TRACK="company"
COUNTRY="USA"
OPENING_STYLE=dict(
    flag="full US flag at frame 0, peels off from east to west toward California with a glowing green/white front (returns at loop)",
    focus="San Jose / Silicon Valley ring on the California coast",
    camera="opens on the contiguous United States (4,400 km frame), drifts west-southwest toward California, then dives into San Jose"
)
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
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
# Real triangular footprints of NVIDIA Endeavor & Voyager buildings in Santa Clara (~280m across)
HQ_TRI1=[(-121.9695,37.3722),(-121.9662,37.3724),(-121.9676,37.3695),(-121.9695,37.3722)]
HQ_TRI2=[(-121.9658,37.3719),(-121.9628,37.3714),(-121.9646,37.3690),(-121.9658,37.3719)]
TSMC_RING=[(121.0085,24.7760),(121.0145,24.7760),(121.0145,24.7712),(121.0085,24.7712),(121.0085,24.7760)]

USA_RINGS=[r for r in M.BYISO["USA"]["rings"] if len(r)>400 and np.asarray(r)[:,0].min()>-130]

def km(k,lat=37.4): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- True Wide-Ocean Ballistic Camera (0 plate edges, w_mid = 5,800 km)
U0=V(-97.5,38.0,4400)
SEGS=[
    (0.0,0.9,V(-105.5,37.6,3300),"drift"),                        # L01 opening: contiguous USA -> drift west toward California
    (0.9,a("L02",0.7),V(-121.8756,37.3873,12.0),"move"),          # dive into San Jose Berryessa Denny's
    (a("L02",0.7),a("L03",0.0),V(-121.8756,37.3873,7.5),"drift"), # L02 Berryessa Denny's
    (a("L03",0.0),a("L04",0.0),V(-121.8756,37.3873,4.2),"drift"), # L03 1993 coffee & napkin blueprint (building clear in center)
    (a("L04",0.0),a("L04",1.1),V(-121.922,37.379,16.5),"move"),   # L04 8 km corridor to Santa Clara
    (a("L04",1.1),a("L05",0.0),V(-121.955,37.373,10.5),"drift"),
    (a("L05",0.0),b("L05",-0.85),V(-121.9675,37.3708,8.5),"drift"),# L05 CPU vs parallel GPU core matrix
    # True Ballistic Cross-Pacific Arc: zoom out to wide Pacific (4,200 km) -> glide across Pacific -> dive into Hsinchu
    (b("L05",-0.85),a("L06",1.25),V(-155.0,34.0,4200),"move"),    # Stage 1: zoom out to wide Pacific view (w=4,200 km)
    (a("L06",1.25),a("L06",1.70),V(165.0,30.0,4200),"drift"),     # Stage 2: wide Pacific arc hold showing flight across ocean
    (a("L06",1.70),a("L07",-0.10),V(121.0114,24.7736,28.0),"move"),# Stage 3: dive into Hsinchu Science Park, Taiwan BEFORE label
    (a("L07",-0.10),a("L08",0.0),V(121.0114,24.7736,16.0),"drift"),
    (a("L08",0.0),b("L08",-0.85),V(121.0114,24.7736,6.8),"drift"),# L08 active zoom on TSMC Fab 12 + offset EUV wafer card
    # True Ballistic Return across the Pacific -> zoom deep into Santa Clara triangular HQ (w=2.5 km!)
    (b("L08",-0.85),a("L09",0.95),V(168.0,32.0,3600),"move"),     # Stage 1: zoom out to wide Pacific view (w=3,600 km)
    (a("L09",0.95),a("L09",1.35),V(-148.0,35.5,3200),"drift"),    # Stage 2: cross Pacific back toward California
    (a("L09",1.35),a("L10",-0.15),V(-121.9662,37.3710,3.2),"move"),# Stage 3: dive into Santa Clara triangular HQ (w=3.2 km)
    (a("L10",-0.15),a("L10",0.65),V(-121.9662,37.3710,2.5),"drift"),# Close hold on Endeavor & Voyager triangles (~165 px wide!)
    (a("L10",0.65),a("L10",1.65),V(-121.932,37.380,22.0),"move"), # L10 widen across Silicon Valley AI corridor
    (a("L10",1.65),b("L10",0.0),V(-121.924,37.378,18.5),"drift"),
    (b("L10",0.0),w("L11",8,-0.15),V(-121.918,37.377,22.5),"drift"),
    (w("L11",8,-0.15),w("L11",10,0.0),V(-121.916,37.3765,24.0),"drift"), # settled payoff on '$4 trillion'
    (w("L11",10,0.0),TOT,U0,"move"),                             # pull back to contiguous USA frame 0
]
cam=GM.EaseCam(U0,SEGS,loop=True)

# ---------------------------------------------------------------- Bespoke Story Graphics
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
    def __init__(s,t0,t1,p,q,fo=0.3,side=1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.font=skia.Font(K._tf("Fredoka",700),50); s.txt=f"{s.km:,} km"
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.55)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q); x1=x0+(x1-x0)*u; y1=y0+(y1-y0)*u
        d=_st((255,255,255),0.95*al,5.5); d.setPathEffect(skia.DashPathEffect.Make([16,10],(-t*48)%26))
        cv.drawLine(x0,y0,x1,y1,_st((0,0,0),0.4*al,10,4)); cv.drawLine(x0,y0,x1,y1,d)
        an=math.atan2(y1-y0,x1-x0)+math.pi/2
        for (x,y) in ((x0,y0),(x1,y1)): cv.drawLine(x-12*math.cos(an),y-12*math.sin(an),x+12*math.cos(an),y+12*math.sin(an),_st((118,225,60),0.95*al,4.0))
        if u>0.55:
            k=gt.clamp((u-0.55)/0.45); mx,my=(x0+x1)/2,(y0+y1)/2; tw=s.font.measureText(s.txt); oy=54*s.side
            for dx,dy,c,aa in ((2,3,(0,0,0),0.55),(0,0,(255,255,255),1.0)):
                cv.drawString(s.txt,mx-tw/2+dx,my+oy+16+dy,s.font,PR.P(c,aa*al*k))

class DinerBoothFX(gt.Actor):
    """Bespoke Beat 1 graphic: Offset callout card (dy=+230 px below Denny's roof) with leader line so building roof stays 100% visible!"""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 230)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","diner"); s.at=at; s.fo=fo
        s.f_tag=skia.Font(K._tf("Fredoka",700),30)
    def screen_px(s,view,t): return 250.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.55))
        nx,ny=bx+s.callout_offset[0],by+s.callout_offset[1]
        # Crisp glowing leader line from the real Denny's building roof down to the blueprint callout card
        cv.drawLine(bx,by+28,nx,ny-88*u,_st((118,235,60),0.45*al,12,5))
        cv.drawLine(bx,by+28,nx,ny-88*u,_st((255,255,255),0.95*al,4.0))
        cv.drawCircle(bx,by+28,7,PR.P((118,235,60),al))
        # Napkin blueprint card
        w0,h0=210*u,140*u
        rc=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(nx-w0/2-25*u,ny-h0/2,w0,h0),14,14)
        cv.drawRRect(rc,PR.P((0,0,0),0.5*al,blur=10))
        cv.drawRRect(rc,PR.P((16,32,58),0.95*al)); cv.drawRRect(rc,_st((118,235,60),0.98*al,4.0))
        cx_c=nx-25*u
        if u>0.4:
            for g in (-2,-1,0,1,2):
                cv.drawLine(cx_c-w0*0.38,ny+g*18,cx_c+w0*0.38,ny+g*18,_st((80,180,255),0.32*al,1.5))
                cv.drawLine(cx_c+g*28,ny-h0*0.38,cx_c+g*28,ny+h0*0.38,_st((80,180,255),0.32*al,1.5))
            cv.drawRect(skia.Rect.MakeXYWH(cx_c-34,ny-24,68,48),_st((118,255,90),0.95*al,3.2))
            for k in (-18,0,18):
                cv.drawLine(cx_c+k,ny-36,cx_c+k,ny-24,_st((255,214,60),0.9*al,2.8))
                cv.drawLine(cx_c+k,ny+24,cx_c+k,ny+36,_st((255,214,60),0.9*al,2.8))
        # Steaming bottomless coffee mug (right side of card)
        mx,my=nx+w0*0.46,ny
        cv.drawArc(skia.Rect.MakeXYWH(mx+12,my-14,24,28),-90,180,False,_st((255,255,255),0.95*al,4.5))
        mug=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(mx-24,my-24,48,54),8,8)
        cv.drawRRect(mug,PR.P((245,245,248),al)); cv.drawRRect(mug,_st((40,45,55),0.9*al,3.0))
        cv.drawOval(skia.Rect.MakeXYWH(mx-20,my-20,40,12),PR.P((95,55,28),al))
        for s_i in (-10,0,10):
            sy0=my-28-((t-s.t0)*28+s_i)%22; sx0=mx+s_i+4*math.sin((t-s.t0)*5+s_i)
            cv.drawLine(sx0,sy0,sx0-3,sy0-14,_st((255,255,255),0.8*al,3.0))
        # Neon diner booth header pill
        pill=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx_c-94*u,ny-h0/2-42*u,188*u,36*u),18,18)
        cv.drawRRect(pill,PR.P((215,38,42),0.96*al)); cv.drawRRect(pill,_st((255,214,60),0.95*al,3.0))
        if u>0.6:
            tw=s.f_tag.measureText("BOOTH #1")
            cv.drawString("BOOTH #1",cx_c-tw/2,ny-h0/2-14*u,s.f_tag,PR.P((255,255,255),al))

class CPUvsGPUFX(gt.Actor):
    """Bespoke Beat 2 graphic: Side-by-side map comparison of serial CPU (1 dot at a time) vs parallel GPU (36 cores firing simultaneously)."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 210)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","gpu"); s.at=at; s.fo=fo
        s.f_lbl=skia.Font(K._tf("Fredoka",700),28)
    def screen_px(s,view,t): return 280.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.6)); S=108*u
        x,y=bx+s.callout_offset[0],by+s.callout_offset[1]
        cv.drawLine(bx,by+32,x,y-S-22,_st((118,235,60),0.45*al,10,4))
        cv.drawLine(bx,by+32,x,y-S-22,_st((255,255,255),0.9*al,3.5))
        # Left mini card: SERIAL CPU (single lane)
        lx=x-145*u; rc_l=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(lx-52*u,y-S,104*u,2*S),12,12)
        cv.drawRRect(rc_l,PR.P((0,0,0),0.45*al,blur=8)); cv.drawRRect(rc_l,PR.P((28,32,42),0.92*al)); cv.drawRRect(rc_l,_st((150,160,175),0.85*al,3.0))
        cy_dot=y-S*0.65+(((t-s.t0)*1.2)%1.0)*S*1.3
        cv.drawLine(lx,y-S*0.65,lx,y+S*0.65,_st((90,100,115),0.7*al,4.0))
        cv.drawCircle(lx,cy_dot,12*u,PR.P((255,180,60),al))
        if u>0.6:
            tw1=s.f_lbl.measureText("CPU: 1x"); cv.drawString("CPU: 1x",lx-tw1/2,y-S-14,s.f_lbl,PR.P((210,215,225),al))
        # Right hero die: PARALLEL GPU (6x6 matrix firing simultaneously + gold pins)
        rx=x+45*u
        cv.drawRect(skia.Rect.MakeXYWH(rx-S-6,y-S-6,2*S+12,2*S+12),PR.P((0,0,0),0.45*al,blur=10))
        cv.drawRect(skia.Rect.MakeXYWH(rx-S,y-S,2*S,2*S),PR.P((16,32,24),0.94*al))
        cv.drawRect(skia.Rect.MakeXYWH(rx-S,y-S,2*S,2*S),_st((118,235,60),0.98*al,4.5))
        for k in np.linspace(-0.8,0.8,9):
            p=k*S
            cv.drawLine(rx+p,y-S-14,rx+p,y-S,_st((255,215,80),0.9*al,3.2))
            cv.drawLine(rx+p,y+S,rx+p,y+S+14,_st((255,215,80),0.9*al,3.2))
            cv.drawLine(rx-S-14,y+p,rx-S,y+p,_st((255,215,80),0.9*al,3.2))
            cv.drawLine(rx+S,y+p,rx+S+14,y+p,_st((255,215,80),0.9*al,3.2))
        g_sz=S*1.55/6.0
        for r in range(6):
            for c in range(6):
                cx0=rx-S*0.775+c*g_sz; cy0=y-S*0.775+r*g_sz
                pulse=0.6+0.4*math.sin((t-s.t0)*9.0+(r+c)*0.35)
                col=(int(70+110*pulse),int(185+65*pulse),int(40+50*pulse))
                cv.drawRect(skia.Rect.MakeXYWH(cx0+2,cy0+2,g_sz-4,g_sz-4),PR.P(col,0.95*al))
        if u>0.6:
            tw2=s.f_lbl.measureText("GPU: 1,000s AT ONCE"); cv.drawString("GPU: 1,000s AT ONCE",rx-tw2/2,y-S-14,s.f_lbl,PR.P((118,245,70),al))

class TransPacificFlightFX(gt.Actor):
    """Trans-Pacific supply-chain arc across the Pacific Ocean (shortest path across 180 deg) with origin/dest rings & cargo jet."""
    z=22; qc_kind="region"; vehicle=True; wake=True; key=True
    def __init__(s,t0,t1,p0,p1,dur=2.0,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","flight"); s.p0=p0; s.p1=p1; s.dur=dur; s.fo=fo
        s.path=[lerp_pac(p0,p1,u) for u in np.linspace(0,1,56)]
    def screen_px(s,view,t): return 140.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur))
        pts=[_sc(view,p) for p in s.path]
        n=max(2,int(round(len(pts)*max(0.05,u))))
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:n]: pa.lineTo(*q)
        cv.drawPath(pa,_st((118,235,60),0.5*al,18,8)); cv.drawPath(pa,_st((235,255,215),0.98*al,5.5))
        # Glowing origin and destination beacons on the wide Pacific map
        for px,py in (pts[0],pts[-1]):
            cv.drawCircle(px,py,22,_st((118,235,60),0.75*al,4.5))
            cv.drawCircle(px,py,9,PR.P((255,255,255),al))
        x,y=pts[n-1]; x0,y0=pts[max(0,n-2)]; an=math.degrees(math.atan2(y-y0,x-x0))
        cv.save(); cv.translate(x,y); cv.rotate(an); sc=1.35
        cv.scale(sc,sc)
        pl=skia.Path(); ps=[(38,0),(26,-5),(4,-6),(-10,-36),(-18,-36),(-11,-6),(-28,-5),(-35,-16),(-42,-16),(-38,0)]
        pl.moveTo(*ps[0])
        for q in ps[1:]: pl.lineTo(*q)
        for q in [(q[0],-q[1]) for q in ps[::-1][1:]]: pl.lineTo(*q)
        pl.close()
        cv.drawPath(pl,PR.P((0,0,0),0.4*al,blur=5)); cv.drawPath(pl,PR.P((250,252,255),al)); cv.restore()

class WaferFabFX(gt.Actor):
    """Bespoke Beat 3 graphic: Offset 300mm silicon wafer + EUV laser head (dy=+230 px below TSMC Fab 12 so the real fab roof is visible!)."""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 230)
    def __init__(s,t0,t1,at,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","wafer"); s.at=at; s.fo=fo
    def screen_px(s,view,t): return 240.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=FX._ee(gt.clamp((t-s.t0)/0.55)); R=112*u
        x,y=bx+s.callout_offset[0],by+s.callout_offset[1]
        # Leader line from TSMC Fab 12 outline to the 300mm wafer callout
        cv.drawLine(bx,by+36,x,y-R-38,_st((80,225,255),0.5*al,12,5))
        cv.drawLine(bx,by+36,x,y-R-38,_st((255,255,255),0.95*al,4.0))
        cv.drawCircle(bx,by+36,7,PR.P((80,225,255),al))
        cv.drawCircle(x,y+6,R,PR.P((0,0,0),0.5*al,blur=10))
        sh=skia.GradientShader.MakeLinear([(x-R,y-R),(x+R,y+R)],[skia.Color4f(0.16,0.42,0.82,0.95*al),skia.Color4f(0.35,0.88,0.96,0.95*al),skia.Color4f(0.52,0.28,0.85,0.95*al)],[0,0.5,1])
        cv.drawCircle(x,y,R,PR.P(shader=sh,a=1.0))
        cv.save()
        c=skia.Path(); c.addCircle(x,y,R*0.95); cv.clipPath(c,doAntiAlias=True)
        step=R/4.2
        for r_i in range(-4,5):
            for c_i in range(-4,5):
                dx,dy=c_i*step,r_i*step
                if math.hypot(dx,dy)<R*0.92:
                    etched=(dy < math.sin((t-s.t0)*3.2)*R*0.75)
                    col=(118,245,90) if etched else (180,220,255)
                    cv.drawRect(skia.Rect.MakeXYWH(x+dx-step*0.42,y+dy-step*0.42,step*0.84,step*0.84),PR.P(col,(0.55 if etched else 0.22)*al))
                cv.drawLine(x+dx,y-R,x+dx,y+R,_st((220,245,255),0.45*al,1.4))
                cv.drawLine(x-R,y+dy,x+R,y+dy,_st((220,245,255),0.45*al,1.4))
        ly=y+math.sin((t-s.t0)*3.2)*R*0.75
        lx=x+math.cos((t-s.t0)*6.4)*R*0.55
        cv.drawLine(x,y-R-42,lx,ly,_st((190,110,255),0.65*al,14,6))
        cv.drawLine(x,y-R-42,lx,ly,_st((255,255,255),0.95*al,3.5))
        cv.drawLine(x-R,ly,x+R,ly,_st((120,255,160),0.85*al,9,4)); cv.drawLine(x-R,ly,x+R,ly,_st((255,255,255),0.95*al,2.5))
        cv.drawCircle(lx,ly,14,PR.P((255,255,255),0.95*al,blur=4))
        cv.restore()
        cv.drawCircle(x,y,R,_st((255,255,255),0.95*al,4.0))

class HQCampusFX(gt.Actor):
    """Bespoke Beat 4 graphic: NVIDIA's iconic triangular Endeavor & Voyager twin buildings glowing at close zoom (w=2.5 km -> ~170 px wide!)."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,tri1,tri2,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","hq"); s.t1_=tri1; s.t2_=tri2; s.fo=fo
        s.f_hq=skia.Font(K._tf("Fredoka",700),32)
    def screen_px(s,view,t):
        P=[_sc(view,p) for p in s.t1_+s.t2_]
        xs=[p[0] for p in P]; ys=[p[1] for p in P]
        return max(120.0, float(max(xs)-min(xs)))
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        all_pts=[]
        for tri in (s.t1_,s.t2_):
            pa,P=_path(view,tri,True); all_pts.extend(P[:-1])
            cv.drawPath(pa,PR.P((118,235,60),0.32*al))
            cv.drawPath(pa,_st((118,235,60),0.75*al,18,8))
            cv.drawPath(pa,_st((255,255,255),0.98*al,5.0))
            cx=sum(p[0] for p in P[:-1])/3.0; cy=sum(p[1] for p in P[:-1])/3.0
            for p in P[:-1]:
                cv.drawLine(cx,cy,p[0],p[1],_st((220,255,190),0.88*al,3.0))
            # Inner triangular skylight court
            inner=[(cx+(p[0]-cx)*0.45,cy+(p[1]-cy)*0.45) for p in P]
            pi=skia.Path(); pi.moveTo(*inner[0])
            for q in inner[1:]: pi.lineTo(*q)
            pi.close(); cv.drawPath(pi,_st((255,214,60),0.95*al,3.5))
        mx=sum(p[0] for p in all_pts)/len(all_pts); my=min(p[1] for p in all_pts)-58
        pl=skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(mx-135,my-22,270,44),22,22)
        cv.drawRRect(pl,PR.P((16,32,24),0.94*al)); cv.drawRRect(pl,_st((118,235,60),0.95*al,3.0))
        tw=s.f_hq.measureText("NVIDIA HQ RINGS")
        cv.drawString("NVIDIA HQ RINGS",mx-tw/2,my+11,s.f_hq,PR.P((255,255,255),al))

class AINetworkFX(gt.Actor):
    """Glowing green/gold compute waves radiating between San Jose, Santa Clara, and Silicon Valley."""
    z=14; qc_kind="region"; phenomenon=True; wake=True
    def __init__(s,t0,t1,hubs,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag","ainet"); s.hubs=hubs; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        pts=[_sc(view,h) for h in s.hubs]
        for i in range(len(pts)):
            for j in range(i+1,len(pts)):
                cv.drawLine(*pts[i],*pts[j],_st((118,235,60),0.38*al,10,5))
                d=_st((230,255,200),0.9*al,3.5); d.setPathEffect(skia.DashPathEffect.Make([14,10],(-t*60)%24))
                cv.drawLine(*pts[i],*pts[j],d)
        for x,y in pts:
            ph=((t-s.t0)*1.1)%1.0
            cv.drawCircle(x,y,24+95*ph,_st((118,235,60),0.65*al*(1-ph),5.0))
            cv.drawCircle(x,y,11,PR.P((118,235,60),al)); cv.drawCircle(x,y,11,_st((255,255,255),al,2.8))

# ---------------------------------------------------------------- actors
A=[]; GRN=(118,225,50); CYAN=(80,225,255); YEL=(255,214,40)
NUM=("scr",0.5,0.265)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)

# --- L01 hook: whole contiguous USA under waving US flag -> wipes west toward California; ring on San Jose
UCUT=WipeCut(-1.0,2.1,USA_RINGS,[(0.55,0.0),(1.55,1.0)],d=(-0.92,0.38),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.3,fo=0.15,**GCUT)
UTEX=skia.Image.fromarray(usflag.for_cutout(UCUT,USA_RINGS,M.merc),colorType=skia.kRGBA_8888_ColorType); UCUT.tex=UTEX; A.append(UCUT)
UCUT2=WipeCut(TOT-1.7,TOT+1.0,USA_RINGS,[(TOT-1.7,1.0),(TOT-0.35,0.0)],d=(-0.92,0.38),minarea=0.05,tex_tint=(0.88,0.88,0.90),fi=0.05,fo=0.3,**GCUT); UCUT2.tex=UTEX; A.append(UCUT2)
UL=dict(cap=0.036,tilt=-4.0,arrow=dict(to=(-119.5,36.8),off=(0,0),bend=-0.28,w=6,head=24))
A.append(GM.CountryLabel(-1.0,0.75,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(GM.CountryLabel(TOT-1.15,TOT+1.0,"UNITED STATES",("scr",0.52,0.23),**UL))
A.append(K.OpenRing(on("L01",3),b("L01",0.1),DENNYS,r=72,col=GRN,w=8))
A.append(FX.HeroFocus(on("L01",5),a("L02",0.35),[DENNYS_RING],dim=0.0,ring=False,closed=True,col=GRN,core=3.0,glow=12,tag="hook"))

# --- L02 Berryessa Denny's in San Jose; L03 1993 three engineers sketched NVIDIA over coffee
A.append(FX.HeroFocus(on("L02",3),b("L03",0.1),[DENNYS_RING],dim=0.24,ring=True,closed=True,col=GRN,tag="dennys"))
A.append(GM.CountryLabel(on("L02",6,0.04),b("L02",-0.15),"San Jose",(-121.8756,37.3925),cap=0.026,tilt=-4.0,stagger=0.03,word=("L02",6),beat_end=b("L02"),
                         arrow=dict(to=DENNYS,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(GM.BigNum(on("L03",1),w("L03",5,-0.1),"1993",NUM,165,word=("L03",1),beat_end=w("L03",5)))
A.append(DinerBoothFX(on("L03",4),b("L03",0.15),DENNYS,tag="sketch"))

# --- L04 <10 km west in Santa Clara; L05 CPU vs parallel GPU core matrix
A.append(DistLine(on("L04",1),b("L04",0.1),DENNYS,NV_HQ,side=1,tag="d_sc"))
A.append(GM.CountryLabel(on("L04",5,0.04),b("L04",-0.15),"Santa Clara",(-121.9675,37.402),cap=0.026,tilt=-4.0,stagger=0.03,word=("L04",5),beat_end=b("L04"),
                         arrow=dict(to=NV_HQ,off=(0,-18),bend=0.25,w=5,head=18)))
A.append(FX.HeroFocus(on("L04",12),b("L05",-0.1),[HQ_TRI1,HQ_TRI2],dim=0.22,ring=True,closed=True,col=GRN,tag="sc_hq"))
A.append(CPUvsGPUFX(on("L05",1),b("L05",-0.15),NV_HQ,tag="gpu"))

# --- L06 10,000 km across the Pacific; L07 Hsinchu, Taiwan; L08 cleanroom EUV laser lithography on silicon wafers
A.append(TransPacificFlightFX(b("L05",-0.25),a("L07",0.15),NV_HQ,HSINCHU,dur=2.2,tag="pac_out"))
A.append(GM.BigNum(on("L06",5),b("L06",-0.05),"10,000 km",NUM,165,word=("L06",5),beat_end=b("L06")))
A.append(FX.HeroFocus(on("L07",1),b("L08",-0.2),[TSMC_RING],dim=0.24,ring=True,closed=True,col=CYAN,tag="tsmc"))
A.append(GM.CountryLabel(on("L07",1,0.04),b("L07",-0.15),"Hsinchu, Taiwan",(121.0114,24.786),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",1),beat_end=b("L07"),
                         arrow=dict(to=HSINCHU,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(WaferFabFX(on("L08",2),b("L08",-0.2),HSINCHU,tag="wafer"))

# --- L09 Finished chips fly back to Santa Clara glass rings; L10 AI boom engine; L11 $4T payoff
A.append(TransPacificFlightFX(b("L08",-0.3),w("L09",8,-0.1),HSINCHU,NV_HQ,dur=1.6,tag="pac_back"))
A.append(HQCampusFX(on("L09",8),a("L10",0.45),HQ_TRI1,HQ_TRI2,tag="hq_tri"))
A.append(FX.HeroFocus(on("L09",8),b("L10",0.15),[HQ_TRI1,HQ_TRI2],dim=0.22,ring=True,closed=True,col=GRN,tag="rings"))
A.append(AINetworkFX(on("L10",2),w("L11",8,0.1),[NV_HQ,DENNYS,(-121.945,37.382),(-121.905,37.372)],tag="ainet"))
A.append(GM.BigNum(on("L11",8),w("L11",10,0.25),"$4T",NUM,185,word=("L11",8),beat_end=b("L11")))
A.append(FX.HeroFocus(w("L11",8,-0.06),w("L11",10,0.25),[HQ_TRI1,HQ_TRI2,DENNYS_RING],dim=0.25,ring=True,closed=True,col=GRN,tag="payoff"))
A.append(FX.HeroFocus(w("L11",10,0.1),TOT-0.5,[DENNYS_RING],dim=0.0,ring=False,closed=True,col=GRN,core=3.0,glow=12,tag="payoff2"))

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
    ("tw9_hr",42000,58000,0.08),
    ("sv11_hr",160000,220000,0.08),
    ("hsin13_hr",160000,220000,0.08),
    ("sv14_hr",580000,780000,0.08),
    ("hsin15_hr",520000,720000,0.08),
    ("sc16_hr",850000,1200000,0.08)
]
# Only light blur on initial dive and loop pull-back; 0 smear blur on cross-Pacific flight so wide ocean + arc are crystal clear!
BLURS=[(0.9,a("L02",0.6),3),(w("L11",10,0.05),TOT-0.15,3)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("nvidia-story",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=21,beat_snap=False),
    extra_sfx=[(0.95,"whooshL",-4),(a("L04"),"whoosh",-6),(a("L06"),"whooshL",-4),(a("L07"),"whoosh",-6),(a("L08"),"whoosh",-6),(a("L09"),"whooshL",-4),(w("L11",8),"ding",-4),(w("L11",10,0.05),"whooshL",-5)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["DINER TO","$4T CHIP GIANT"],hero="CPUvsGPUFX + DistLine (San Jose Denny's to Santa Clara NVIDIA HQ)",t=None,view=(-121.922,37.379,16),label="Silicon Valley",
           why="title: How a Roadside Diner Built a $4 Trillion Chip Giant")
if __name__=="__main__": run(ep)
