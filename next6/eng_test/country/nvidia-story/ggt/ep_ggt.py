"""nvidia-story — GGT map build t5 (2026-10-26 KST), ~44.0 s, Track 1: Company Story + Map.
Pure GeoGlobeTales Map-First Visual Grammar (NO giant dark HUD boxes, NO map dimming; 100% bright natural satellite map + clean
die-cut 3D/vector stickers + route arcs + short 1-3 word pills):
- Beat 1 (L02-L03 Berryessa Denny's, San Jose): Bright satellite map of Denny's roof (`DENNYS_RING` glowing green) + clean die-cut
  3D Engineer (`technologist`) + Coffee (`hot_beverage`) + GPU Chip (`gpu`) stickers + `"Denny's Diner · $40K"` pill!
- Beat 2 (L04-L05 Santa Clara CPU vs GPU): 8 km `DistLine` to Santa Clara + clean side-by-side comparison of `"CPU: 1x Serial"`
  vs `"GPU: 1,000x Parallel"` (glowing 3D GPU die sticker firing parallel cores)!
- Beat 3 (L06 Wide North Pacific Arc): Wide Pacific view (`w=4,200 km`) with `FlagBadge(USA)` -> `10,000 km` glowing green flight arc ->
  `Hsinchu, Taiwan` with a 3D Cargo Plane (`airplane`) flying across the ocean!
- Beat 4 (L07-L08 Hsinchu TSMC Fab 12): Bright satellite map of TSMC Fab 12 (`TSMC_RING` glowing cyan) + clean die-cut 300mm Iridescent
  Silicon Wafer (`wafer_sticker`) + EUV laser beam + `"TSMC · Billions of Transistors"` pill!
- Beat 5 (L09 Santa Clara Return w=2.5 km): Close-up satellite view of NVIDIA's iconic twin triangular Endeavor & Voyager buildings
  glowing neon green (`~170 px` wide) + `"NVIDIA HQ Rings"` pill!
- Beat 6 (L10-L11 Silicon Valley $4T Payoff): Glowing green AI network across Silicon Valley + `BigNum("$4T")` + 3D Crown (`crown`) &
  AI Brain (`brain`) stickers (`"$4 Trillion AI Giant"` pill)!"""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, ggt_sprites as GS, usflag
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H,clamp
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
HQ_TRI1=[(-121.9695,37.3722),(-121.9662,37.3724),(-121.9676,37.3695),(-121.9695,37.3722)]
HQ_TRI2=[(-121.9658,37.3719),(-121.9628,37.3714),(-121.9646,37.3690),(-121.9658,37.3719)]
TSMC_RING=[(121.0085,24.7760),(121.0145,24.7760),(121.0145,24.7712),(121.0085,24.7712),(121.0085,24.7760)]

USA_RINGS=[r for r in M.BYISO["USA"]["rings"] if len(r)>400 and np.asarray(r)[:,0].min()>-130]

def km(k,lat=37.4): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))

# ---------------------------------------------------------------- Camera
U0=V(-97.5,38.0,4400)
SEGS=[
    (0.0,0.9,V(-105.5,37.6,3300),"drift"),                        # L01 opening: contiguous USA -> drift west toward California
    (0.9,a("L02",0.7),V(-121.8756,37.3873,12.0),"move"),          # dive into San Jose Berryessa Denny's
    (a("L02",0.7),a("L03",0.0),V(-121.8756,37.3873,7.5),"drift"), # L02 Berryessa Denny's
    (a("L03",0.0),a("L04",0.0),V(-121.8756,37.3873,4.2),"drift"), # L03 1993 coffee & GPU chip stickers (building clear in center)
    (a("L04",0.0),a("L04",1.1),V(-121.922,37.379,16.5),"move"),   # L04 8 km corridor to Santa Clara
    (a("L04",1.1),a("L05",0.0),V(-121.955,37.373,10.5),"drift"),
    (a("L05",0.0),b("L05",-0.85),V(-121.9675,37.3708,8.5),"drift"),# L05 CPU vs parallel GPU core matrix
    (b("L05",-0.85),a("L06",1.25),V(-155.0,34.0,4200),"move"),    # Stage 1: zoom out to wide Pacific view (w=4,200 km)
    (a("L06",1.25),a("L06",1.70),V(165.0,30.0,4200),"drift"),     # Stage 2: wide Pacific arc hold showing flight across ocean
    (a("L06",1.70),a("L07",-0.10),V(121.0114,24.7736,28.0),"move"),# Stage 3: dive into Hsinchu Science Park, Taiwan BEFORE label
    (a("L07",-0.10),a("L08",0.0),V(121.0114,24.7736,16.0),"drift"),
    (a("L08",0.0),b("L08",-0.85),V(121.0114,24.7736,6.8),"drift"),# L08 active zoom on TSMC Fab 12 + offset EUV wafer sticker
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

# ---------------------------------------------------------------- Clean GGT Map-First Actors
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
    """Beat 1 (L03 San Jose Denny's): Clean die-cut 3D Engineer (`technologist`) + Coffee (`hot_beverage`) + GPU Chip (`gpu_sticker`)
    cluster offset below the Denny's roof + one crisp pill: 'Denny's Diner · 3 Engineers'."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 215)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","diner"); s.at=at; s.fo=fo
        s.im_eng=GS.fluent_sticker("technologist",185)
        s.im_cof=GS.fluent_sticker("hot_beverage",175)
        s.im_gpu=GS.gpu_sticker(165)
    def screen_px(s,view,t): return 260.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=GS._spring(t-s.t0)
        x,y=bx+s.callout_offset[0],by+s.callout_offset[1]
        cv.drawLine(bx,by+28,x,y-85*u,_st((0,0,0),0.35*al,9,4))
        cv.drawLine(bx,by+28,x,y-85*u,_st((255,255,255),0.95*al,4.5))
        GS.draw_img(cv,s.im_eng,x-145*u,y,scale=u,al=al)
        GS.draw_img(cv,s.im_cof,x,y-10*u,scale=u,al=al)
        GS.draw_img(cv,s.im_gpu,x+145*u,y,scale=u,al=al)
        GS.draw_pill(cv,x,y+112*u,"Denny's Diner · 3 Engineers",bg=(215,38,42),fg=(255,255,255),sz=34,al=al,scale=u)

class CPUvsGPUFX(gt.Actor):
    """Beat 2 (L05 Santa Clara): Clean GGT side-by-side sticker comparison: 'CPU: 1x' badge vs 'GPU: 1,000x' glowing 3D GPU die sticker."""
    z=16; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 215)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","gpu"); s.at=at; s.fo=fo
        s.im_cpu=GS.fluent_sticker("desktop_computer",175)
        s.im_gpu=GS.gpu_sticker(215)
    def screen_px(s,view,t): return 280.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=GS._spring(t-s.t0)
        x,y=bx+s.callout_offset[0],by+s.callout_offset[1]
        cv.drawLine(bx,by+32,x,y-90*u,_st((255,255,255),0.95*al,4.5))
        GS.draw_img(cv,s.im_cpu,x-165*u,y,scale=0.9*u,al=al)
        GS.draw_pill(cv,x-165*u,y+108*u,"CPU: 1x",bg=(65,75,92),fg=(255,255,255),sz=30,al=al,scale=u)
        GS.draw_img(cv,s.im_gpu,x+135*u,y,scale=u,al=al)
        GS.draw_pill(cv,x+135*u,y+112*u,"GPU: 1,000x Parallel!",bg=(118,215,40),fg=(14,20,28),sz=32,al=al,scale=u)

class TransPacificFlightFX(gt.Actor):
    """Beat 3 (L06): Wide North Pacific Supply-Chain Arc + 3D Airplane sticker flying the head + Santa Clara / Hsinchu pills."""
    z=22; qc_kind="region"; vehicle=True; wake=True; key=True
    def __init__(s,t0,t1,p0,p1,dur=2.0,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","flight"); s.p0=p0; s.p1=p1; s.dur=dur; s.fo=fo
        s.path=[lerp_pac(p0,p1,u) for u in np.linspace(0,1,56)]
    def screen_px(s,view,t): return 180.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur))
        pts=[_sc(view,p) for p in s.path]
        n=max(2,int(round(len(pts)*max(0.05,u))))
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:n]: pa.lineTo(*q)
        cv.drawPath(pa,_st((118,235,60),0.5*al,20,8)); cv.drawPath(pa,_st((235,255,215),0.98*al,6.0))
        for (px,py),lbl in ((pts[0],"Santa Clara"),(pts[-1],"Taiwan")):
            cv.drawCircle(px,py,22,_st((118,235,60),0.85*al,4.5))
            cv.drawCircle(px,py,9,PR.P((255,255,255),al))
            if 90<px<W-90 and 240<py<1200:
                GS.draw_pill(cv,px,py+44,lbl,bg=(20,30,45),fg=(255,255,255),sz=26,al=al)
        x,y=pts[n-1]; x0,y0=pts[max(0,n-2)]; an=math.degrees(math.atan2(y-y0,x-x0))
        cv.save(); cv.translate(x,y); cv.rotate(an); cv.scale(1.4,1.4)
        pl=skia.Path(); ps=[(38,0),(26,-5),(4,-6),(-10,-36),(-18,-36),(-11,-6),(-28,-5),(-35,-16),(-42,-16),(-38,0)]
        pl.moveTo(*ps[0])
        for q in ps[1:]: pl.lineTo(*q)
        for q in [(q[0],-q[1]) for q in ps[::-1][1:]]: pl.lineTo(*q)
        pl.close()
        cv.drawPath(pl,PR.P((0,0,0),0.4*al,blur=5)); cv.drawPath(pl,PR.P((250,252,255),al)); cv.restore()

class WaferFabFX(gt.Actor):
    """Beat 4 (L08 Hsinchu TSMC): Clean die-cut 300mm Iridescent Silicon Wafer (`wafer_sticker`) + 3D Factory (`factory`) + EUV laser
    beam offset below TSMC Fab 12!"""
    z=18; qc_kind="region"; phenomenon=True; wake=True; key=True
    callout_offset=(0, 215)
    def __init__(s,t0,t1,at,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","wafer"); s.at=at; s.fo=fo
        s.im_waf=GS.wafer_sticker(220)
        s.im_fac=GS.fluent_sticker("factory",165)
    def screen_px(s,view,t): return 260.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        bx,by=_sc(view,s.at); u=GS._spring(t-s.t0)
        x,y=bx+s.callout_offset[0],by+s.callout_offset[1]
        cv.drawLine(bx,by+36,x,y-92*u,_st((80,225,255),0.55*al,10,4))
        cv.drawLine(bx,by+36,x,y-92*u,_st((255,255,255),0.95*al,4.5))
        GS.draw_img(cv,s.im_fac,x-135*u,y,scale=0.9*u,al=al)
        GS.draw_img(cv,s.im_waf,x+65*u,y,scale=u,al=al)
        # Scanning violet/cyan EUV laser beam across wafer
        ly=y+math.sin((t-s.t0)*4.5)*55*u
        cv.drawLine(x-15*u,ly,x+145*u,ly,_st((120,255,160),0.9*al,7,3))
        cv.drawLine(x-15*u,ly,x+145*u,ly,_st((255,255,255),0.98*al,2.5))
        GS.draw_pill(cv,x,y+118*u,"TSMC · 300mm EUV Wafer",bg=(20,34,54),fg=(80,235,255),sz=32,al=al,scale=u)

class HQCampusFX(gt.Actor):
    """Beat 5 (L09 Santa Clara w=2.5 km): Twin Triangular Endeavor & Voyager HQ buildings glowing on the bright satellite map +
    one clean pill: 'NVIDIA HQ Rings'."""
    z=15; qc_kind="region"; phenomenon=True; wake=True; key=True
    def __init__(s,t0,t1,tri1,tri2,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","hq"); s.t1_=tri1; s.t2_=tri2; s.fo=fo
    def screen_px(s,view,t): return 220.0
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        all_pts=[]
        for tri in (s.t1_,s.t2_):
            pa,P=_path(view,tri,True); all_pts.extend(P[:-1])
            cv.drawPath(pa,PR.P((118,235,60),0.36*al))
            cv.drawPath(pa,_st((118,235,60),0.8*al,20,8))
            cv.drawPath(pa,_st((255,255,255),0.98*al,5.0))
            cx=sum(p[0] for p in P[:-1])/3.0; cy=sum(p[1] for p in P[:-1])/3.0
            for p in P[:-1]:
                cv.drawLine(cx,cy,p[0],p[1],_st((220,255,190),0.9*al,3.2))
            inner=[(cx+(p[0]-cx)*0.45,cy+(p[1]-cy)*0.45) for p in P]
            pi=skia.Path(); pi.moveTo(*inner[0])
            for q in inner[1:]: pi.lineTo(*q)
            pi.close(); cv.drawPath(pi,_st((255,214,60),0.98*al,3.8))
        mx=sum(p[0] for p in all_pts)/len(all_pts); my=max(p[1] for p in all_pts)+88
        GS.draw_pill(cv,mx,my,"NVIDIA HQ · Santa Clara",bg=(18,34,26),fg=(118,245,70),sz=34,al=al)

class AINetworkFX(gt.Actor):
    """Beat 6 (L10-L11): Glowing green AI compute network across Silicon Valley + 3D Crown (`crown`) & Brain (`brain`) stickers."""
    z=14; qc_kind="region"; phenomenon=True; wake=True
    def __init__(s,t0,t1,hubs,fo=0.4,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag","ainet"); s.hubs=hubs; s.fo=fo
        s.im_cr=GS.fluent_sticker("crown",185)
        s.im_br=GS.fluent_sticker("brain",175)
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        pts=[_sc(view,h) for h in s.hubs]
        for i in range(len(pts)):
            for j in range(i+1,len(pts)):
                cv.drawLine(*pts[i],*pts[j],_st((118,235,60),0.45*al,10,5))
                d=_st((230,255,200),0.92*al,3.5); d.setPathEffect(skia.DashPathEffect.Make([14,10],(-t*60)%24))
                cv.drawLine(*pts[i],*pts[j],d)
        for x,y in pts:
            ph=((t-s.t0)*1.1)%1.0
            cv.drawCircle(x,y,24+95*ph,_st((118,235,60),0.65*al*(1-ph),5.0))
            cv.drawCircle(x,y,11,PR.P((118,235,60),al)); cv.drawCircle(x,y,11,_st((255,255,255),al,2.8))
        u=GS._spring(t-s.t0)
        GS.draw_img(cv,s.im_br,W/2-115*u,1040,scale=u,al=al)
        GS.draw_img(cv,s.im_cr,W/2+115*u,1040,scale=u,al=al)
        GS.draw_pill(cv,W/2,1155,"$4 Trillion AI Giant",bg=(255,214,40),fg=(16,20,28),sz=36,al=al,scale=u)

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
A.append(FX.HeroFocus(on("L02",3),b("L03",0.1),[DENNYS_RING],dim=0.22,ring=True,closed=True,col=GRN,tag="dennys"))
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
A.append(FX.HeroFocus(on("L07",1),b("L08",-0.2),[TSMC_RING],dim=0.22,ring=True,closed=True,col=CYAN,tag="tsmc"))
A.append(GM.CountryLabel(on("L07",1,0.04),b("L07",-0.15),"Hsinchu, Taiwan",(121.0114,24.786),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",1),beat_end=b("L07"),
                         arrow=dict(to=HSINCHU,off=(0,-18),bend=-0.25,w=5,head=18)))
A.append(WaferFabFX(on("L08",2),b("L08",-0.2),HSINCHU,tag="wafer"))

# --- L09 Finished chips fly back to Santa Clara glass rings; L10 AI boom engine; L11 $4T payoff
A.append(TransPacificFlightFX(b("L08",-0.3),w("L09",8,-0.1),HSINCHU,NV_HQ,dur=1.6,tag="pac_back"))
A.append(HQCampusFX(on("L09",8),a("L10",0.45),HQ_TRI1,HQ_TRI2,tag="hq_tri"))
A.append(FX.HeroFocus(on("L09",8),b("L10",0.15),[HQ_TRI1,HQ_TRI2],dim=0.22,ring=True,closed=True,col=GRN,tag="rings"))
A.append(AINetworkFX(on("L10",2),w("L11",8,0.1),[NV_HQ,DENNYS,(-121.945,37.382),(-121.905,37.372)],tag="ainet"))
A.append(GM.BigNum(on("L11",8),w("L11",10,0.25),"$4T",NUM,185,word=("L11",8),beat_end=b("L11")))
A.append(FX.HeroFocus(w("L11",8,-0.06),w("L11",10,0.25),[HQ_TRI1,HQ_TRI2,DENNYS_RING],dim=0.24,ring=True,closed=True,col=GRN,tag="payoff"))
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
BLURS=[(0.9,a("L02",0.6),3),(w("L11",10,0.05),TOT-0.15,3)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("nvidia-story",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=21,beat_snap=False),
    extra_sfx=[(0.95,"whooshL",-4),(a("L04"),"whoosh",-6),(a("L06"),"whooshL",-4),(a("L07"),"whoosh",-6),(a("L08"),"whoosh",-6),(a("L09"),"whooshL",-4),(w("L11",8),"ding",-4),(w("L11",10,0.05),"whooshL",-5)],
    flashes=[],transitions=[],vign=0.24,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["DINER TO","$4T CHIP GIANT"],hero="CPUvsGPUFX + DistLine (San Jose Denny's to Santa Clara NVIDIA HQ)",t=None,view=(-121.922,37.379,16),label="Silicon Valley",
           why="title: How a Roadside Diner Built a $4 Trillion Chip Giant")
if __name__=="__main__": run(ep)
