"""kansai-airport — GGT map build t1 (2026-10-22 KST), ~43 s, ONE render after preflight --release.
Hook: whole Japan under a waving Hinomaru seen from the north-east; the flag peels away south-west toward Osaka Bay (wipe), ring on the
airport island; dive. Kansai International Airport sits on a man-made island in Osaka Bay; Osaka's old airport Itami sits inside the city
and must close every night (noise, 7:00-21:00 operation); so Japan built an island ~5 km off the Senshu coast that can run 24 h; but the
seabed is soft clay - island 1 has sunk 13.72 m since construction began; 2018 Typhoon Jebi's waves overtopped the seawall and flooded
it, a tanker hit the access bridge; seawalls were raised by up to 2.7 m; loop back to frame 0.
Facts (official): MLIT infra-tourism page (KIX ~5 km off Senshu, opened 1994-09-04, 24 h operation); MLIT 1994 white paper (5 km off
Senshu, built to solve Itami's environmental problems, first round-the-clock airport); Kansai Airports / Inter-noise paper (Itami
7:00-21:00 because of noise); Kansai Airports subsidence page (Dec 2025: island 1 average cumulative settlement 13.72 m since
construction began); MLIT/Kansai Airports disaster-response summary (Jebi 2018-09-04; seawall raised 1.5-2.7 m over ~6 km of island 1).
Geometry: island outlines / Sky Gate Bridge traced on the EOX Sentinel-2 cloudless 2016 mosaic (island 1 4.24 x 1.29 km, bridge 3.70 km,
both match the official 4.37 x 1.25 km / 3.75 km within 5 %); 5 km = island-1 centre -> bridge landfall on the Senshu shore, 4.9 km.
Jebi track: schematic from the JMA best-track description (S of Shikoku -> Tokushima -> across Osaka Bay -> Kobe)."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM, jflag
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("CityGlow","NightDim","NoiseRings","PlaneFX","IslandBuild","ClayPatch","SinkFX","TyphoonFX","WaveFX","ShipFX","BridgeCut","SeawallRise","DistLine"): K.ROLL_SHAPES.add(n)
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)
COUNTRY="JPN"
OPENING_STYLE=dict(flag="full at frame 0, peels off by a NE->SW wipe with a glowing front (returns by the reverse wipe)",
                   focus="Osaka Bay airport ring",label="JAPAN on the Pacific side, arrow onto Kansai",camera="NE-centred whole Japan, SW drift then dive")
# ---------------------------------------------------------------- data
G=json.load(open(f"{EPD}/data/geom_kix.json"))
I1=[tuple(p) for p in G["isl1"]]; I2=[tuple(p) for p in G["isl2"]]
I1C=I1+[I1[0]]; I2C=I2+[I2[0]]
BRI=tuple(G["bridge_island"]); BRL=tuple(G["bridge"][1])               # bridge: island end / Senshu landfall (Rinku)
CEN=(float(np.mean([p[0] for p in I1])),float(np.mean([p[1] for p in I1])))
ITAMI=(135.4386,34.7855); OSAKA=(135.50,34.69)
R_E=6371.0
def dest(p,brg,d):
    la1,lo1,bb=math.radians(p[1]),math.radians(p[0]),math.radians(brg); dd=d/R_E
    la2=math.asin(math.sin(la1)*math.cos(dd)+math.cos(la1)*math.sin(dd)*math.cos(bb))
    lo2=lo1+math.atan2(math.sin(bb)*math.sin(dd)*math.cos(la1),math.cos(dd)-math.sin(la1)*math.sin(la2)); return (math.degrees(lo2),math.degrees(la2))
def hav(a,b):
    la1,la2=math.radians(a[1]),math.radians(b[1]); dl=math.radians(b[0]-a[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))
def lerp(p,q,u): return (p[0]+(q[0]-p[0])*u,p[1]+(q[1]-p[1])*u)
RWY0=lerp(I1[1],I1[4],0.06)                                             # runway (06R/24L) NE end on island 1
TAKEOFF=[dest(RWY0,236,d) for d in np.linspace(0,26,40)]               # departure to the south-west over the open bay (runway 24)
LANDING=[dest(RWY0,236,d) for d in np.linspace(12,0.8,40)]           # arrival from the south-west onto runway 06 (illustrative)
JEBI=[(133.55,32.10),(134.15,33.10),(134.62,33.72),(135.05,34.30),(135.22,34.68),(135.70,35.55)]
BMID=lerp(BRI,BRL,0.42); SHIP0=dest(BMID,215,3.2)                      # the tanker drifts in from the south-west onto the bridge
JPN=[r for r in M.BYISO["JPN"]["rings"] if len(r)>40]
def km(k,lat=34.4): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))
# ---------------------------------------------------------------- camera (one continuous EaseCam, loop = frame 0)
J0=V(138.5,38.7,2250)                                                   # whole Japan, centred north-east (Tokyo ep: centred on Honshu)
SEGS=[(0.0,0.9,V(137.8,37.8,1980),"drift"),                             # SW drift while the flag peels away toward Osaka Bay
      (0.9,2.95,V(135.30,34.47,70),"move"),                             # dive to Osaka Bay
      (2.95,a("L02",0.0),V(135.28,34.455,60),"drift"),
      (a("L02",0.0),a("L02",1.0),V(135.243,34.432,15.5),"move"),          # Kansai Airport island
      (a("L02",1.0),a("L03",0.0),V(135.247,34.430,13.0),"drift"),
      (a("L03",0.0),a("L03",1.1),V(135.37,34.62,64),"move"),              # Itami + Osaka city
      (a("L03",1.1),a("L04",0.0),V(135.43,34.72,46),"drift"),             # Itami in the city
      (a("L04",0.0),a("L05",0.0),V(135.44,34.735,35),"drift"),            # noise / closes at night
      (a("L05",0.0),a("L05",1.0),V(135.262,34.428,21),"move"),            # island + Senshu coast (5 km)
      (a("L05",1.0),a("L06",0.2),V(135.268,34.424,15.0),"drift"),
      (a("L06",0.2),a("L06",1.4),V(135.215,34.405,26),"move"),              # widen for the departure over the bay
      (a("L06",1.4),a("L07",0.0),V(135.200,34.398,30),"drift"),         # 24 h: plane departs over the bay
      (a("L07",0.0),a("L07",0.9),V(135.240,34.428,11.5),"move"),          # soft clay
      (a("L07",0.9),a("L08",0.4),V(135.241,34.429,10.2),"drift"),
      (a("L08",0.4),b("L08",-0.25),V(135.244,34.431,6.8),"drift"),          # sinking
      (b("L08",-0.25),a("L09",1.1),V(134.95,34.15,275),"move"),             # Typhoon Jebi crosses Osaka Bay
      (a("L09",1.1),w("L09",5,-0.3),V(135.15,34.28,240),"drift"),
      (w("L09",5,-0.3),w("L09",6,0.25),V(135.247,34.428,12.5),"move"),    # waves over the seawall
      (w("L09",6,0.25),a("L10",0.0),V(135.250,34.428,11.0),"drift"),
      (a("L10",0.0),a("L10",0.6),V(135.272,34.424,7.0),"move"),           # tanker hits the bridge
      (a("L10",0.6),a("L11",0.0),V(135.276,34.4235,6.2),"drift"),
      (a("L11",0.0),a("L11",0.9),V(135.243,34.429,11.0),"move"),          # seawalls raised
      (a("L11",0.9),w("L12",1,-0.15),V(135.246,34.430,15.0),"drift"),
      (w("L12",1,-0.15),w("L12",4,0.0),V(135.2545,34.4325,16.0),"drift"),   # payoff settled on 'island'
      (w("L12",4,0.0),TOT,J0,"move")]                                       # pull back to frame 0
cam=GM.EaseCam(J0,SEGS,loop=True)
# ---------------------------------------------------------------- local graphics
def _sc(view,p): return gt.scr(view,*p)
def _path(view,pts,close=False):
    P=[_sc(view,p) for p in pts]; pa=skia.Path(); pa.moveTo(*P[0])
    for q in P[1:]: pa.lineTo(*q)
    if close: pa.close()
    return pa,P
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
def _kmpx(view,p,d): x0,y0=_sc(view,p); x1,y1=_sc(view,dest(p,90,d)); return abs(x1-x0)
class FadeCut(Cutout):
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0
class WipeCut(FadeCut):
    """flag cut-out removed (or restored) by a straight wipe travelling along screen direction `d` (NE->SW toward Osaka) with a glowing
    front clipped to the country; keys [(t,u)] u = fraction wiped away."""
    def __init__(s,t0,t1,shape,keys,d=(-0.62,0.78),**kw):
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
            cv.drawLine(*a0,*a1,_st((255,255,255),0.55,26,12)); cv.drawLine(*a0,*a1,_st((255,250,235),0.95,5))
            cv.restore()
class NoiseRings(gt.Actor):
    """jet noise: orange sound rings expanding from the airport over the surrounding city (map-anchored, radius in km)."""
    z=12; qc_kind="region"; phenomenon=True
    def __init__(s,t0,t1,at,rmax=9.0,n=4,period=1.1,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.at=at; s.rm=rmax; s.n=n; s.per=period; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); rp=_kmpx(view,s.at,s.rm)
        for i in range(s.n):
            k=((t-s.t0)/s.per+i/s.n)%1.0; r=rp*(0.12+0.88*k); aa=al*(1-k)**1.2
            cv.drawCircle(x,y,r,_st((255,150,50),0.45*aa,14,8)); cv.drawCircle(x,y,r,_st((255,215,120),0.95*aa,4.5))
        cv.drawCircle(x,y,12,PR.P((255,170,60),al)); cv.drawCircle(x,y,12,_st((255,255,255),al,3))
class PlaneFX(gt.Actor):
    """a departing jet drawn as a white silhouette flying the departure track with a fading contrail; grows slightly as it climbs."""
    z=24; qc_kind="region"; vehicle=True; wake=True
    def __init__(s,t0,t1,path,dur=2.6,fo=0.35,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.path=path; s.dur=dur; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=gt.clamp((t-s.t0)/s.dur); u=u*u*(1.6-0.6*u); pa,P=_poly(view,s.path,max(0.03,u))
        cv.drawPath(pa,_st((255,255,255),0.25*al,16,8)); cv.drawPath(pa,_st((255,255,255),0.85*al,4))
        x,y=P[-1]; x0,y0=P[-2]; an=math.degrees(math.atan2(y-y0,x-x0)); sc=1.0+0.5*u
        cv.save(); cv.translate(x,y); cv.rotate(an); cv.scale(sc,sc)
        pl=skia.Path(); pts=[(40,0),(30,-5),(4,-6),(-10,-40),(-20,-40),(-12,-6),(-30,-5),(-38,-18),(-46,-18),(-42,0)]
        pl.moveTo(*pts[0])
        for q in pts[1:]: pl.lineTo(*q)
        for q in [(q[0],-q[1]) for q in pts[::-1][1:]]: pl.lineTo(*q)
        pl.close(); cv.save(); cv.translate(4,7); cv.drawPath(pl,PR.P((0,0,0),0.4*al,blur=5)); cv.restore()
        cv.drawPath(pl,PR.P((250,250,252),al)); cv.drawPath(pl,PR.P((60,70,90),0.7*al,stroke=1.5)); cv.restore()
class IslandBuild(gt.Actor):
    """reclamation: the island fills in with sand colour from its south-west end to the north-east, outline drawn on with it."""
    z=9; qc_kind="region"
    def __init__(s,t0,t1,poly,dur=1.0,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.poly=poly; s.dur=dur; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.05,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur)); pa,P=_path(view,s.poly,True)
        xs=[p[0] for p in P]; ys=[p[1] for p in P]; a0=_sc(view,lerp(s.poly[3],s.poly[4],0.5)); a1=_sc(view,lerp(s.poly[0],s.poly[2],0.5))
        fx,fy=a0[0]+(a1[0]-a0[0])*u,a0[1]+(a1[1]-a0[1])*u; dx,dy=a1[0]-a0[0],a1[1]-a0[1]; n=math.hypot(dx,dy)+1e-6; dx,dy=dx/n,dy/n; R=3000
        clip=skia.Path(); clip.moveTo(fx-dy*R,fy+dx*R); clip.lineTo(fx+dy*R,fy-dx*R); clip.lineTo(fx+dy*R-dx*R,fy-dx*R-dy*R); clip.lineTo(fx-dy*R-dx*R,fy+dx*R-dy*R); clip.close()
        cv.save(); cv.clipPath(clip,doAntiAlias=True)
        cv.drawPath(pa,PR.P((236,206,140),0.55*al*(1-0.6*gt.clamp((t-s.t0-s.dur)/0.8)))); cv.drawPath(pa,_st((255,236,170),0.6*al,14,8)); cv.drawPath(pa,_st((255,255,255),al,4.5))
        cv.restore()
class DistLine(gt.Actor):
    """measured gap: marching dashed white line with end ticks + its measured km label (computed from the drawn geometry)."""
    z=14; qc_kind="line"; wake=True            # marching dashes = motion cue over open water (lesson p)
    def __init__(s,t0,t1,p,q,fo=0.3,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.font=skia.Font(K._tf("Fredoka",700),54); s.txt=f"{s.km} km"
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.5)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q); x1=x0+(x1-x0)*u; y1=y0+(y1-y0)*u
        d=_st((255,255,255),0.95*al,5.0); d.setPathEffect(skia.DashPathEffect.Make([14,9],(-t*46)%23)); cv.drawLine(x0,y0,x1,y1,_st((0,0,0),0.35*al,9,4)); cv.drawLine(x0,y0,x1,y1,d)
        an=math.atan2(y1-y0,x1-x0)+math.pi/2
        for (x,y) in ((x0,y0),(x1,y1)): cv.drawLine(x-11*math.cos(an),y-11*math.sin(an),x+11*math.cos(an),y+11*math.sin(an),_st((255,255,255),0.92*al,3.6))
        if u>0.6:
            k=gt.clamp((u-0.6)/0.4); mx,my=(x0+x1)/2,(y0+y1)/2; tw=s.font.measureText(s.txt); oy=44*s.side
            for dx,dy,c,aa in ((2,3,(0,0,0),0.5),(0,0,(255,255,255),1.0)):
                cv.drawString(s.txt,mx-tw/2+dx,my+oy+18+dy,s.font,PR.P(c,aa*al*k))
class ClayPatch(gt.Actor):
    """soft clay seabed: a muddy brown halo spreading under the sea around the island (island itself left clear), slow ripples."""
    z=6; qc_kind="region"; phenomenon=True; wake=True        # moving ripples = motion cue over open water (lesson p)
    def __init__(s,t0,t1,at,r_km,holes,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.at=at; s.r=r_km; s.holes=holes; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.5,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.9)); x,y=_sc(view,s.at); r=_kmpx(view,s.at,s.r)*(0.35+0.65*u)
        hole=skia.Path()
        for hp in s.holes:
            pa,_=_path(view,hp,True); hole.addPath(pa)
        cv.save(); cv.clipPath(hole,skia.ClipOp.kDifference,True)
        g=skia.GradientShader.MakeRadial((x,y),r,[skia.Color4f(0.55,0.38,0.2,0.62*al),skia.Color4f(0.5,0.34,0.18,0.45*al),skia.Color4f(0.45,0.3,0.15,0.0)],[0,0.6,1])
        cv.drawCircle(x,y,r,PR.P(shader=g,a=1.0))
        for i in range(3):
            k=((t-s.t0)/1.6+i/3)%1.0; cv.drawCircle(x,y,r*(0.3+0.6*k),_st((200,150,90),0.35*al*(1-k),3))
        cv.restore()
class SinkFX(gt.Actor):
    """subsidence: a dashed 'original level' ghost of the island slides up while the real outline glows amber; down arrows between."""
    z=15; qc_kind="region"; phenomenon=True; wake=True       # sliding ghost outline = motion cue (lesson p)
    def __init__(s,t0,t1,poly,dpx=120,dur=1.4,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.poly=poly; s.dpx=dpx; s.dur=dur; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur)); pa,P=_path(view,s.poly,True); off=-s.dpx*u
        g=skia.Path(pa); g.offset(0,off)
        d=_st((255,255,255),0.9*al,4); d.setPathEffect(skia.DashPathEffect.Make([14,10],0)); cv.drawPath(g,d)
        cv.drawPath(pa,PR.P((255,170,60),0.18*al)); cv.drawPath(pa,_st((255,170,60),0.55*al,16,9)); cv.drawPath(pa,_st((255,225,150),al,5))
        cx=sum(p[0] for p in P)/len(P); cy=sum(p[1] for p in P)/len(P)
        for j,dx in enumerate((-150,0,150)):
            y0=cy+off-10; y1=cy-14; xx=cx+dx
            if y1-y0<20: continue
            q=_st((255,255,255),0.95*al,6); cv.drawLine(xx,y0,xx,y1,q)
            hd=skia.Path(); hd.moveTo(xx,y1+12); hd.lineTo(xx-14,y1-8); hd.lineTo(xx+14,y1-8); hd.close(); cv.drawPath(hd,PR.P((255,255,255),0.95*al))
class TyphoonFX(gt.Actor):
    """Typhoon Jebi drawn as a rotating cloud spiral (white arms, clear eye) moving along its track with a dashed track line behind."""
    z=20; qc_kind="region"; vehicle=True; wake=True
    def __init__(s,t0,t1,track,keys,r_km=85,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.tr=track; s.path=track; s.keys=keys; s.r=r_km; s.fo=fo
    def pos(s,t):
        k=s.keys; f=k[-1][1]
        if t<=k[0][0]: f=k[0][1]
        else:
            for (ta,fa),(tb,fb) in zip(k,k[1:]):
                if t<=tb: v=(t-ta)/max(1e-6,tb-ta); v=v*v*(3-2*v); f=fa+(fb-fa)*v; break
        L=len(s.tr)-1; m=f*L; i=min(L-1,int(m)); return lerp(s.tr[i],s.tr[i+1],m-i),f
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.3,s.fo)
        if al<=0.01: return
        p,f=s.pos(t); pa,_=_poly(view,s.tr,max(0.02,f)); d=_st((255,255,255),0.8*al,4); d.setPathEffect(skia.DashPathEffect.Make([14,10],(-t*40)%24)); cv.drawPath(pa,d)
        x,y=_sc(view,p); r=_kmpx(view,p,s.r); rot=-t*140
        cv.save(); cv.translate(x,y); cv.rotate(rot)
        cv.drawCircle(0,0,r*1.05,PR.P((235,240,248),0.18*al,blur=r*0.25))
        for i in range(4):
            arm=skia.Path(); first=True
            for k in np.linspace(0,1,28):
                th=math.radians(i*90)+k*2.6; rr=r*(0.18+0.95*k)
                q=(math.cos(th)*rr,math.sin(th)*rr); (arm.moveTo(*q) if first else arm.lineTo(*q)); first=False
            cv.drawPath(arm,_st((245,248,252),0.55*al,r*0.28,r*0.1)); cv.drawPath(arm,_st((255,255,255),0.75*al,r*0.08,r*0.03))
        cv.drawCircle(0,0,r*0.3,PR.P((245,248,252),0.7*al,blur=r*0.06)); cv.drawCircle(0,0,r*0.1,PR.P((40,60,90),0.7*al,blur=3))
        cv.restore()
class WaveFX(gt.Actor):
    """storm waves: white surf arcs roll in from the south-east onto island 1's seawall, then sea water floods the island (blue fill)."""
    z=16; qc_kind="region"; phenomenon=True; wake=True
    def __init__(s,t0,t1,poly,t_flood,brg=135.0,amp=1.0,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.poly=poly; s.tf=t_flood; s.brg=brg; s.amp=amp; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        pa,P=_path(view,s.poly,True); c=CEN
        for i in range(5):
            k=((t-s.t0)/0.9+i/5)%1.0; dk=3.2*(1-k)+0.4
            mid=dest(c,s.brg,dk); l0=dest(mid,s.brg-90,2.6); l1=dest(mid,s.brg+90,2.6)
            ar,_=_path(view,[l0,lerp(l0,mid,0.5),dest(mid,s.brg,-0.25),lerp(mid,l1,0.5),l1])
            aa=al*s.amp*math.sin(math.pi*k)
            cv.drawPath(ar,_st((255,255,255),0.35*aa,14,7)); cv.drawPath(ar,_st((250,252,255),0.95*aa,4.5))
        if t>=s.tf:
            k=FX._ee(gt.clamp((t-s.tf)/0.8)); cv.drawPath(pa,PR.P((60,150,240),0.55*al*k)); cv.drawPath(pa,_st((140,210,255),al*k,5))
class ShipFX(gt.Actor):
    """the tanker: drawn hull (dark red) + white superstructure drifting onto the bridge, impact flash at t_hit."""
    z=24; qc_kind="region"; vehicle=True; wake=True
    def __init__(s,t0,t1,p0,p1,t_hit,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p0=p0; s.p1=p1; s.path=[p0,p1]; s.th=t_hit; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        u=gt.clamp((t-s.t0)/max(0.1,s.th-s.t0)); u=1-(1-u)**1.6; p=lerp(s.p0,s.p1,u)
        x,y=_sc(view,p); x0,y0=_sc(view,s.p0); x1,y1=_sc(view,s.p1); an=math.degrees(math.atan2(y1-y0,x1-x0))+(25 if u>=1 else 0)*FX._ee(gt.clamp((t-s.th)/0.4))
        wk=_st((255,255,255),0.5*al,6); cv.drawLine(x0+(x-x0)*0.4,y0+(y-y0)*0.4,x,y,wk)
        cv.save(); cv.translate(x,y); cv.rotate(an+90); L,B=120,30
        cv.save(); cv.translate(5,8); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-B/2,-L/2,B/2,L/2),12,12),PR.P((0,0,0),0.4*al,blur=6)); cv.restore()
        hull=skia.Path(); hull.moveTo(0,-L/2-14); hull.quadTo(B/2,-L/2,B/2,-L/2+18); hull.lineTo(B/2,L/2); hull.lineTo(-B/2,L/2); hull.lineTo(-B/2,-L/2+18); hull.quadTo(-B/2,-L/2,0,-L/2-14); hull.close()
        cv.drawPath(hull,PR.P((170,40,35),al)); cv.drawPath(hull,PR.P((255,255,255),0.8*al,stroke=2))
        cv.drawRect(skia.Rect(-B/2+5,-L/2+10,B/2-5,L/2-26),PR.P((95,110,95),al))
        cv.drawRect(skia.Rect(-B/2+3,L/2-22,B/2-3,L/2-4),PR.P((250,250,250),al)); cv.restore()
        if t>=s.th:
            k=gt.clamp((t-s.th)/0.6); cv.drawCircle(x1,y1,20+90*k,PR.P((255,220,120),0.8*(1-k)*al,blur=10)); cv.drawCircle(x1,y1,14+60*k,_st((255,255,255),0.9*(1-k)*al,5))
class BridgeCut(gt.Actor):
    """the access bridge glows, turns red where the tanker hit and a gap + red X marks the airport cut off."""
    z=18; qc_kind="line"
    def __init__(s,t0,t1,p,q,hit,t_red,t_x,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.hit=hit; s.tr=t_red; s.tx=t_x; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        r=FX._ee(gt.clamp((t-s.tr)/0.35)); col=(int(255),int(255-185*r),int(255-195*r))
        x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q); hx,hy=_sc(view,s.hit); g=18*r
        dx,dy=x1-x0,y1-y0; n=math.hypot(dx,dy)+1e-6; ux,uy=dx/n,dy/n
        for (a0,a1) in (((x0,y0),(hx-ux*g,hy-uy*g)),((hx+ux*g,hy+uy*g),(x1,y1))):
            cv.drawLine(*a0,*a1,_st(col,0.45*al,18,9)); cv.drawLine(*a0,*a1,_st(col,al,6))
        if t>=s.tx:
            k=FX._ee(gt.clamp((t-s.tx)/0.25)); sc=1.25-0.25*k; R=34*sc; X,Y=hx+60,hy-60
            for c_,wd in (((255,255,255),17),((230,40,35),10)):
                q=_st(c_,al*k,wd); cv.drawLine(X-R,Y-R,X+R,Y+R,q); cv.drawLine(X-R,Y+R,X+R,Y-R,q)
class SeawallRise(gt.Actor):
    """raised seawall: island 1's north, east and south edges extrude upward as a concrete wall (stacked strokes) with a cyan cap line."""
    z=17; qc_kind="line"
    def __init__(s,t0,t1,pts,t_rise,hmax=26,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.pts=pts; s.trs=t_rise; s.hm=hmax; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        d=FX._ee(gt.clamp((t-s.t0)/0.7)); pa,P=_poly(view,s.pts,max(0.02,d)); h=s.hm*FX._ee(gt.clamp((t-s.trs)/0.8))
        cv.drawPath(pa,_st((0,0,0),0.35*al,16,8))
        n=max(1,int(h/2))
        for i in range(n+1):
            q=skia.Path(pa); q.offset(0,-h*i/max(1,n)); cv.drawPath(q,_st((150,155,165),al,9))
        q=skia.Path(pa); q.offset(0,-h); cv.drawPath(q,_st((90,225,255),0.6*al,16,8)); cv.drawPath(q,_st((220,250,255),al,4.5))
class CityGlow(gt.Actor):
    """the built-up city around the old airport: warm amber glow with a dashed edge, spreading out from the airport."""
    z=7; qc_kind="region"
    def __init__(s,t0,t1,at,r_km,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.at=at; s.r=r_km; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.3,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.7)); x,y=_sc(view,s.at); r=_kmpx(view,s.at,s.r)*(0.4+0.6*u)
        g=skia.GradientShader.MakeRadial((x,y),r,[skia.Color4f(1.0,0.75,0.35,0.42*al),skia.Color4f(1.0,0.7,0.3,0.25*al),skia.Color4f(1,0.65,0.3,0.0)],[0,0.7,1])
        cv.drawCircle(x,y,r,PR.P(shader=g,a=1.0)); d=_st((255,220,150),0.85*al,4); d.setPathEffect(skia.DashPathEffect.Make([16,10],(-t*25)%26)); cv.drawCircle(x,y,r*0.92,d)
class NightDim(gt.Actor):
    """night falls: the map darkens to a deep blue (screen-wide) while the old airport closes."""
    z=1; qc_kind="region"
    def __init__(s,t0,t1,fo=0.4,**kw): super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.35,s.fo)
        if al>0.01: cv.drawColor(PR.C((10,20,60),0.42*al))
# ---------------------------------------------------------------- actors
A=[]; CYAN=(80,225,255); YEL=(255,214,40); ORG=(255,140,40); RED=(255,70,60)
NUM=("scr",0.5,0.185)
def P(t0,t1,name,pos,px,word,**kw):
    kw.setdefault("off",(0,-210)); return GM.Prop(t0,t1,"lib:"+name,pos,px,word=word,**kw)
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(GCUT["cloth"])
# --- L01 hook: whole Japan under the Hinomaru seen from the NE; the flag wipes away toward Osaka Bay; ring on the airport island
JCUT=WipeCut(-1.0,2.2,JPN,[(0.62,0.0),(1.55,1.0)],minarea=0.05,tex_tint=(0.8,0.8,0.82),fi=0.3,fo=0.1,**GCUT)
JTEX=skia.Image.fromarray(jflag.for_cutout(JCUT,JPN,M.merc,dscale=0.36),colorType=skia.kRGBA_8888_ColorType); JCUT.tex=JTEX; A.append(JCUT)
JCUT2=WipeCut(TOT-1.75,TOT+1.0,JPN,[(TOT-1.75,1.0),(TOT-0.35,0.0)],d=(-0.62,0.78),minarea=0.05,tex_tint=(0.8,0.8,0.82),fi=0.05,fo=0.3,**GCUT); JCUT2.tex=JTEX; A.append(JCUT2)
JL=dict(cap=0.038,tilt=5.0,arrow=dict(to=(136.2,35.2),off=(0,0),bend=0.3,w=6,head=24))
A.append(GM.CountryLabel(-1.0,0.62,"JAPAN",("scr",0.63,0.37),**JL))
A.append(GM.CountryLabel(TOT-0.6,TOT+1.0,"JAPAN",("scr",0.63,0.37),**JL))
A.append(K.OpenRing(on("L01",2),b("L01",0.1),CEN,r=70,col=YEL,w=8))                                   # first focus: Osaka Bay
A.append(FX.HeroFocus(on("L01",6),a("L02",0.3),[I1C,I2C],dim=0.0,ring=False,closed=True,core=3.0,glow=12,tag="hook"))
# --- L02 naming beat: island outline + callout + plane prop
A.append(FX.HeroFocus(on("L02",2),b("L02",0.1),[I1C,I2C],dim=0.25,ring=True,closed=True,tag="name"))
A.append(GM.CountryLabel(on("L02",2,0.04),b("L02",-0.2),"Kansai Airport",(135.236,34.478),cap=0.026,tilt=-5.0,stagger=0.03,word=("L02",2),beat_end=b("L02"),
                         arrow=dict(to=(135.236,34.449),off=(0,0),bend=-0.3,w=5,head=20)))
# --- L03 Itami inside the city; L04 noise rings, closes every night
A.append(PlaneFX(on("L02",4),b("L02",0.1),LANDING,dur=2.0,tag="landing"))     # an airliner lands on the island on 'Airport'
A.append(K.OpenRing(on("L03",3),b("L04",0.1),ITAMI,r=56,col=YEL,w=7))
A.append(GM.CountryLabel(on("L03",3,0.04),b("L03",-0.05),"Itami Airport",(135.34,34.865),cap=0.026,tilt=-4.0,stagger=0.03,word=("L03",3),beat_end=b("L03"),
                         arrow=dict(to=(135.425,34.79),off=(0,0),bend=0.25,w=5,head=18)))
A.append(CityGlow(on("L03",0),b("L04",0.1),lerp(ITAMI,OSAKA,0.4),14.0,tag="city"))
A.append(NoiseRings(on("L04",3),b("L04",0.1),ITAMI,rmax=11.0,tag="noise"))
A.append(GM.BigNum(on("L04",6),b("L04",-0.05),"CLOSED",NUM,150,word=("L04",6),beat_end=b("L04")))
A.append(NightDim(on("L04",8),a("L05",0.4),tag="night"))
# --- L05 a brand-new island, 5 km offshore; L06 no homes nearby -> 24 h, plane departs over the bay
A.append(IslandBuild(on("L05",2),b("L05",0.1),I1,dur=0.75,tag="build"))
A.append(DistLine(on("L05",6),b("L05",0.1),CEN,BRL,side=-1,tag="d_shore"))
A.append(K.OpenRing(on("L06",2),w("L06",6,-0.1),CEN,r=230,col=CYAN,w=7))
A.append(PlaneFX(on("L06",6),b("L06",0.1),TAKEOFF,dur=1.9,tag="plane"))
A.append(GM.BigNum(on("L06",7),b("L06",-0.05),"24 h",NUM,170,word=("L06",7),beat_end=b("L06")))
# --- L07 soft clay seabed; L08 sunk almost 14 m
A.append(ClayPatch(on("L07",2),b("L08",0.1),CEN,5.0,[I1C,I2C],tag="clay"))
A.append(GM.CountryLabel(on("L07",5,0.04),b("L07",-0.05),"soft clay",(135.205,34.405),cap=0.026,tilt=-4.0,stagger=0.03,word=("L07",5),beat_end=b("L07")))
A.append(SinkFX(on("L08",3),b("L08",0.1),I1C,dpx=130,dur=1.4,tag="sink"))
A.append(GM.BigNum(on("L08",5),b("L08",-0.35),"13.7 m",NUM,170,word=("L08",5),beat_end=b("L08",-0.3)))
# --- L09 Typhoon Jebi crosses Osaka Bay, waves over the seawall (flood); L10 tanker hits the bridge
A.append(TyphoonFX(a("L09",0.05),w("L09",5,-0.1),JEBI,[(a("L09",0.05),0.0),(w("L09",4,0.1),0.62),(w("L09",5,0.2),0.7)],tag="jebi"))
A.append(GM.BigNum(on("L09",1),w("L09",3,-0.1),"2018",NUM,165,word=("L09",1),beat_end=w("L09",3)))
A.append(GM.CountryLabel(on("L09",3,0.04),w("L09",5,-0.45),"Typhoon Jebi",(134.75,35.25),cap=0.03,tilt=-4.0,stagger=0.03,word=("L09",3),beat_end=w("L09",5)))
A.append(WaveFX(on("L09",5),a("L10",0.5),I1C,t_flood=on("L09",9),tag="waves"))
A.append(ShipFX(a("L10",0.0),b("L10",0.1),SHIP0,BMID,t_hit=w("L10",2,0.02),tag="tanker"))
A.append(BridgeCut(a("L10",0.0),b("L10",0.1),BRI,BRL,BMID,t_red=w("L10",2),t_x=on("L10",5),tag="bridge"))
# --- L11 seawalls raised up to 2.7 m
A.append(SeawallRise(on("L11",2),b("L11",0.2),[I1[0],I1[1],I1[2],I1[3],I1[4]],t_rise=on("L11",4),tag="wall"))
A.append(WaveFX(on("L11",4),w("L12",2,0.1),I1C,t_flood=1e9,amp=0.55,tag="waves2")); A[-1].phenomenon=False   # motion cue only (lesson p)      # waves now break on the raised wall
A.append(GM.BigNum(on("L11",8),b("L11",-0.05),"+2.7 m",NUM,170,word=("L11",8),beat_end=b("L11")))
# --- L12 payoff: one island (settled) -> pull back to frame 0 (flag wipes back, label)
A.append(FX.HeroFocus(w("L12",1,-0.05),w("L12",4,0.2),[I1C],dim=0.25,ring=True,closed=True,tag="payoff"))
A.append(FX.HeroFocus(w("L12",4,0.0),TOT-0.6,[I1C,I2C],dim=0.0,ring=False,closed=True,core=3.0,glow=12,tag="payoff2"))
# ---- plan semantics for preflight (playbook L)
DECL=[("CountryLabel","label","country / place names on their word (rule K); 'soft clay' names the seabed"),
      ("BigNum","number","numbers shown as big text (rule L3); CLOSED is the payoff word of L04")]
FOCUS={"L01":"HeroFocus&#hook","L02":"Kansai Airport","L03":"Itami Airport","L04":"NoiseRings","L05":"IslandBuild","L06":"PlaneFX",
       "L07":"ClayPatch","L08":"SinkFX","L09":"TyphoonFX","L10":"ShipFX","L11":"SeawallRise","L12":"HeroFocus&#payoff"}
HERO=dict(words=r"\b(island|Airport|airport)\b",actor="HeroFocus",exempt=("L01","L03","L05","L08","L10"))
PAYOFF=dict(line="L12",word=1,tag="payoff")
PLACES=["Kansai","Itami","Osaka","Jebi"]
HISTORY={}                     # the 2018 typhoon is after the 2016 imagery; the 1994 island is in it
IMAGERY_YEAR=2016
CAPS={"L01":["Why did Japan build","a major airport","5 km out at sea?"],"L02":["This is","Kansai International Airport,","in Osaka Bay."],
      "L03":["Osaka's old airport,","Itami,","sits right inside the city."],"L04":["Because of the noise,","it must close","every night."],
      "L05":["So Japan built","a brand-new island,","5 km offshore."],"L06":["With no homes nearby,","it can fly","24 hours a day."],
      "L07":["But the seabed","is soft clay."],"L08":["The island has sunk","almost 14 meters","since construction began."],
      "L09":["In 2018,","Typhoon Jebi's waves","poured over the seawall."],"L10":["A tanker hit the bridge,","cutting the airport off."],
      "L11":["So its seawalls","were raised","by up to 2.7 meters."],"L12":["One island,","built at sea","to escape the noise."]}
COVER_OK={"jp9":"4 frames mid-dive (1.67 s / 41.2 s pull-back): edge only, asia6 underneath (feathered 0.05)",
          "kx10_v":"dive/pull-back frames (1.9 s, 41 s) under motion blur: edge only, jp9 underneath",
          "kx11_v":"<=6 frames in the dive (2.2 s), bottom edge only, kx10 underneath","kx13_v":"<=5 frames at 14.6 s zoom-through, top edge only, kx12 underneath"}
LAYERS=[("world4",0,0,0),("asia6",500,1100,0.04),("jp9",8700,9940,0.05),("kx10_v",24500,29500,0.05),("kx11_v",45000,60000,0.05),
        ("kx12_v",130000,160000,0.05),("kx13_v",230000,270000,0.04),("kx14_v",560000,640000,0.04)]
BLURS=[(0.95,2.6,4),(a("L02",0.05),a("L02",0.95),3),(a("L03",0.05),a("L03",1.05),3),(a("L05",0.05),a("L05",0.95),3),(b("L08",-0.2),a("L09",1.0),3),
       (w("L09",5,-0.25),w("L09",6,0.2),4),(a("L11",0.05),a("L11",0.85),3),(w("L12",4,0.1),TOT-0.15,3)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("kansai-airport",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-c.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=13,beat_snap=False),
    extra_sfx=[(0.95,"whooshL",-4),(a("L02"),"whoosh",-6),(a("L03"),"whoosh",-6),(a("L05"),"whoosh",-6),(on("L06",6),"whooshL",-6),
               (a("L09"),"whooshL",-5),(w("L09",5,-0.25),"whoosh",-5),(w("L10",2),"thud",-6),(a("L11"),"whoosh",-6),(w("L12",4),"whoosh",-6)],
    flashes=[],transitions=[],vign=0.25,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
THUMB=dict(text=["AIRPORT","AT SEA"],hero="IslandBuild + DistLine (the island 5 km off the Osaka coast)",t=None,view=(135.27,34.44,24),label="Kansai",
           why="title: why Japan built an airport on an island at sea")
if __name__=="__main__": run(ep)
