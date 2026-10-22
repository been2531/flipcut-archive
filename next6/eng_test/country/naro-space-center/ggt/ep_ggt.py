"""naro-space-center — GGT map build t1 (2026-10-22 KST), ~41 s, ONE render after preflight --release.
Hook: whole South Korea under the waving Taegukgi; the tiny island glows -> dive to the Naro Space Center (Oenaro Island, Goheung);
pull out: an east-coast launch would cross Japan, a west-coast launch China; only the south is open (15-degree window);
Nuri threads it past Jeju and Fukue Island, drops stage 1 (~400 km) and stage 2 (~2,800 km, east of the Philippines), satellites reach orbit;
back to frame 0 (loop).
Facts (official): KARI Naro Space Center page (opened 2009-06-12; 11 candidate sites compared on launch azimuth, flight-path safety and
no passage over foreign airspace; Oenaro Island chosen); KARI president 2001 via Kyunghyang (launch azimuth window 15 deg vs Namhae 2 deg);
KARI/MSIT Nuri flight sequence (korea.kr 2021-10: stage 1 drop 413 km, fairing 1,514 km, stage 2 drop 2,800 km; KARI briefing 2022:
path ~100 km from Jeju and Fukue Island; stage 2 falls east of the Philippines); KASA/KARI 5th launch 2026-10-07 (396 / 1,587 / 2,667 km).
Geometry: spaceport / pad 2 / Oenaro coastline = OSM (ODbL); path = great circle from pad 2 at azimuth 170 deg (schematic, matches the
published distances and passes between Jeju and Fukue)."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
sys.path.insert(0,HERE); import kflag
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("FadeCut","WipeCut","HeroFocus","Sparkle","NeonTerr","GlowRoute","BlockedRoute","WindowFan","RocketFX","StageDrop","SatRelease","DistLine"): K.ROLL_SHAPES.add(n)
COUNTRY="KOR"
OPENING_STYLE=dict(flag="fills from the southern tip northward as a straight front (recedes back to the tip at the loop)",focus="sparkle on tiny Oenaro Island (Goheung)",
                   camera="high from space over the sea south of Korea, rolled 180 deg (south coast at the top), descends north onto the south coast, unrolls into the dive")
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)
# ---------------------------------------------------------------- data
G=json.load(open(f"{EPD}/data/naro_geom.json"))
SPORT=[tuple(p) for p in G["spaceport"]]; OEN=[tuple(p) for p in G["oenaro"]][::4]; PAD=tuple(np.mean(G["pad2"][:-1],axis=0))
R_E=6371.0
def dest(p,brg,d):
    la1,lo1,bb=math.radians(p[1]),math.radians(p[0]),math.radians(brg); dd=d/R_E
    la2=math.asin(math.sin(la1)*math.cos(dd)+math.cos(la1)*math.sin(dd)*math.cos(bb))
    lo2=lo1+math.atan2(math.sin(bb)*math.sin(dd)*math.cos(la1),math.cos(dd)-math.sin(la1)*math.sin(la2)); return (math.degrees(lo2),math.degrees(la2))
AZ=170.0      # official launch azimuth 170 deg (Korea.net / MSIT, Nuri 4th launch 2025-11-27)
PLEN=3600.0
PATH=[dest(PAD,AZ,d) for d in np.linspace(0,PLEN,181)]                 # ground track along the official azimuth (great circle) 0..3,600 km
def hav(a,b):
    la1,la2=math.radians(a[1]),math.radians(b[1]); dl=math.radians(b[0]-a[0])
    return 2*R_E*math.asin(math.sqrt(math.sin((la2-la1)/2)**2+math.cos(la1)*math.cos(la2)*math.sin(dl/2)**2))
# closest approach of that track to the real coastlines (Natural Earth 10m rings, measured 2026-10-22): Jeju 72 km (track km 96), Fukue 63 km (track km 217)
JTR,JCO=dest(PAD,AZ,96),(126.9536,33.4650); FTR,FCO=dest(PAD,AZ,217),(128.6004,32.6142)
D1=dest(PAD,AZ,413); D2=dest(PAD,AZ,2800); SEP1=dest(PAD,AZ,150); SEP2=dest(PAD,AZ,620)
SATK=2950.0; SATP=dest(PAD,AZ,SATK)
ORBIT=[dest(PAD,AZ,d) for d in np.linspace(SATK,3500,30)]               # ground track continues after separation (illustrative)
JEJU=(126.55,33.38); FUKUE=(128.80,32.70)
POHANG=(129.40,36.03); TAEAN=(126.20,36.75)
EAST=[POHANG]+[dest(POHANG,105,d) for d in np.linspace(60,1250,30)]       # hypothetical east-coast launch: crosses Honshu
WEST=[TAEAN]+[dest(TAEAN,285,d) for d in np.linspace(60,900,30)]          # hypothetical west-coast launch: crosses Shandong
EHIT=dest(POHANG,105,700); WHIT=dest(TAEAN,285,560)
KOR=M.BYISO["KOR"]["rings"]; JPN=[r for r in M.BYISO["JPN"]["rings"] if len(r)>40]; CHN=[max(M.BYISO["CHN"]["rings"],key=len)]
def km(k,lat=34.4): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))
# ---------------------------------------------------------------- camera (one continuous EaseCam, loop = frame 0)
J0=V(127.5,32.6,1500)                                                          # t3 opening: high over the sea south of Korea (rolled 180, south up)
SEGS=[(0.0,1.0,V(127.55,33.9,1050),"move"),                                    # descend north: whole Korea, flag fills from the south tip
      (1.0,1.6,V(127.55,34.15,980),"drift"),                                   # sparkle on Oenaro Island
      (1.6,a("L02",0.55),V(127.522,34.452,20),"move"),                          # dive to Oenaro Island
      (a("L02",0.55),a("L03",0.0),V(127.527,34.449,15.5),"drift"),             # Naro Space Center callout (in)
      (a("L03",0.0),a("L03",1.4),V(127.9,36.1,760),"move"),                     # 11 candidate sites: whole Korea
      (a("L03",1.4),a("L04",0.0),V(128.0,36.0,680),"drift"),
      (a("L04",0.0),a("L04",1.1),V(131.4,34.6,1400),"move"),                    # east coast -> over Japan
      (a("L04",1.1),a("L05",0.0),V(132.0,34.4,1700),"drift"),
      (a("L05",0.0),a("L05",0.9),V(123.6,35.7,1450),"move"),                    # west coast -> over China
      (a("L05",0.9),a("L06",0.0),V(123.3,35.6,1560),"drift"),
      (a("L06",0.0),a("L06",1.1),V(127.8,31.6,1500),"move"),                    # the south is open
      (a("L06",1.1),a("L07",0.0),V(128.0,31.0,1760),"drift"),
      (a("L07",0.0),a("L08",0.0),V(128.1,30.0,2200),"drift"),                   # 15-degree window (out)
      (a("L08",0.0),a("L08",1.2),V(128.0,33.45,500),"move"),                    # Nuri past Jeju / Fukue
      (a("L08",1.2),w("L08",13,0.15),V(128.15,32.9,790),"drift"),
      (w("L08",13,0.15),a("L09",0.7),V(128.4,31.9,900),"move"),                  # follow the rocket south
      (a("L09",0.7),a("L10",0.0),V(128.6,31.5,1300),"drift"),                    # stage 1 (~400 km)
      (a("L10",0.0),a("L10",1.4),V(127.8,22.6,1650),"move"),                    # stage 2 (~2,800 km, east of the Philippines)
      (a("L10",1.4),a("L11",0.0),V(128.4,22.0,2200),"drift"),
      (a("L11",0.0),a("L11",1.0),V(131.6,11.2,1200),"move"),                    # satellites separate at ~2,950 km
      (a("L11",1.0),w("L11",5,0.1),V(131.75,10.8,960),"drift"),
      (w("L11",5,0.1),w("L12",2,-0.12),V(127.512,34.462,46),"move"),           # back to the island, settled on 'island'
      (w("L12",2,-0.12),w("L12",4,0.0),V(127.515,34.458,40),"drift"),
      (w("L12",4,0.0),TOT,J0,"move")]                                              # pull back to frame 0
cam=GM.EaseCam(J0,SEGS,loop=True)
# ---------------------------------------------------------------- local graphics (phenomena / vehicles = on-map graphics)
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
class BlockedRoute(gt.Actor):
    """hypothetical launch track (red, dashed) drawn out from a coast; a red X pops where it would cross a foreign country."""
    z=16; qc_kind="line"
    def __init__(s,t0,t1,pts,hit,dur=1.0,t_hit=None,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.pts=pts; s.hit=hit; s.dur=dur; s.th=t_hit if t_hit is not None else t0+dur*0.7; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.15,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.dur)); pa,P=_poly(view,s.pts,max(0.02,u))
        cv.drawPath(pa,_st((0,0,0),0.35*al,11,6)); d=_st((255,70,60),0.95*al,6.5); d.setPathEffect(skia.DashPathEffect.Make([22,12],(-t*40)%34)); cv.drawPath(pa,d)
        x,y=P[-1]; x0,y0=P[-2]; an=math.atan2(y-y0,x-x0); L=26
        hd=skia.Path(); hd.moveTo(x+math.cos(an)*6,y+math.sin(an)*6); hd.lineTo(x-L*math.cos(an-0.5),y-L*math.sin(an-0.5)); hd.lineTo(x-L*math.cos(an+0.5),y-L*math.sin(an+0.5)); hd.close()
        cv.drawPath(hd,PR.P((255,70,60),al))
        if t>=s.th:
            k=FX._ee(gt.clamp((t-s.th)/0.25)); sc=1.25-0.25*k; hx,hy=_sc(view,s.hit); r=30*sc
            for c_,wd in (((255,255,255),17),((230,40,35),10)):
                q=_st(c_,al*k,wd); cv.drawLine(hx-r,hy-r,hx+r,hy+r,q); cv.drawLine(hx-r,hy+r,hx+r,hy-r,q)
class WindowFan(gt.Actor):
    """the open launch window: a 15-degree wedge from the pad toward the south, sweeping open from its centre line; soft cyan fill,
    bright edges, angle arc."""
    z=9; qc_kind="region"
    def __init__(s,t0,t1,apex,az,half,r_km,open_dur=0.9,a_fill=0.5,fo=0.4,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.ap=apex; s.az=az; s.hf=half; s.r=r_km; s.od=open_dur; s.af=a_fill; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/s.od)); h=max(0.3,s.hf*u)
        ax,ay=_sc(view,s.ap); L=[dest(s.ap,s.az-h,d) for d in np.linspace(0,s.r,12)]; Rr=[dest(s.ap,s.az+h,d) for d in np.linspace(0,s.r,12)]
        arc=[dest(s.ap,s.az+h-2*h*k/16,s.r) for k in range(17)]
        pa=skia.Path(); pa.moveTo(ax,ay)
        for p in Rr[1:]+arc+L[::-1]: pa.lineTo(*_sc(view,p))
        pa.close()
        far=_sc(view,dest(s.ap,s.az,s.r))
        g=skia.GradientShader.MakeLinear([(ax,ay),far],[skia.Color4f(0.45,0.95,1.0,s.af*al),skia.Color4f(0.45,0.95,1.0,0.0)])
        cv.drawPath(pa,PR.P((90,225,255),0.22*al)); cv.drawPath(pa,PR.P(shader=g,a=1.0))
        for side in (L,Rr):
            pe,_=_poly(view,side); cv.drawPath(pe,_st((0,40,60),0.4*al,13,7)); cv.drawPath(pe,_st((120,240,255),0.5*al,14,8)); cv.drawPath(pe,_st((200,250,255),al,6.0))
        ar=[_sc(view,dest(s.ap,s.az+h-2*h*k/16,s.r*0.33)) for k in range(17)]
        pr=skia.Path(); pr.moveTo(*ar[0])
        for q in ar[1:]: pr.lineTo(*q)
        cv.drawPath(pr,_st((255,255,255),0.95*al,5.0))
class DistLine(gt.Actor):
    """measured gap: dashed white line from the track to an island with end ticks."""
    z=14; qc_kind="line"
    def __init__(s,t0,t1,p,q,fo=0.3,side=-1,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.p=p; s.q=q; s.fo=fo; s.side=side; s.geo=(p,q); s.km=int(round(hav(p,q)))
        s.font=skia.Font(K._tf("Fredoka",700),44); s.txt=f"{s.km} km"
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.25,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/0.4)); x0,y0=_sc(view,s.p); x1,y1=_sc(view,s.q); x1=x0+(x1-x0)*u; y1=y0+(y1-y0)*u
        d=_st((255,255,255),0.95*al,4.5); d.setPathEffect(skia.DashPathEffect.Make([12,8],0)); cv.drawLine(x0,y0,x1,y1,_st((0,0,0),0.35*al,8,4)); cv.drawLine(x0,y0,x1,y1,d)
        an=math.atan2(y1-y0,x1-x0)+math.pi/2
        for (x,y) in ((x0,y0),(x1,y1)): cv.drawLine(x-9*math.cos(an),y-9*math.sin(an),x+9*math.cos(an),y+9*math.sin(an),_st((255,255,255),0.92*al,3.2))
        if u>0.6:                                  # measured distance label (computed from the drawn geometry)
            k=gt.clamp((u-0.6)/0.4); mx,my=(x0+x1)/2,(y0+y1)/2; tw=s.font.measureText(s.txt); oy=34*s.side
            for dx,dy,c,aa in ((2,3,(0,0,0),0.5),(0,0,(255,255,255),1.0)):
                cv.drawString(s.txt,mx-tw/2+dx,my+oy+14+dy,s.font,PR.P(c,aa*al*k))
class RocketFX(gt.Actor):
    """Nuri as a drawn launch vehicle (white body, dark fins, flickering plume) flying the schematic ground track with eased
    speed keys [(t, km)], glowing trail behind; illustrative size."""
    z=22; qc_kind="region"; vehicle=True; wake=True
    def __init__(s,t0,t1,path,keys,fo=0.35,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.path=path; s.keys=keys; s.fo=fo
        s.cum=np.linspace(0,PLEN,len(path))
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
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        d=s.dist(t); n=40; tr=skia.Path()
        for k in range(n+1):
            x,y=_sc(view,s._at(d*k/n)); tr.moveTo(x,y) if k==0 else tr.lineTo(x,y)
        cv.drawPath(tr,_st((255,170,60),0.5*al,22,11)); cv.drawPath(tr,_st((255,240,200),0.95*al,6.0))
        p=_sc(view,s._at(d)); q=_sc(view,s._at(d+15)); an=math.degrees(math.atan2(q[1]-p[1],q[0]-p[0]))
        cv.save(); cv.translate(*p); cv.rotate(an); Lr,Br=96,21
        fl=0.85+0.15*math.sin(t*47)+0.08*math.sin(t*83)
        pl=skia.Path(); pl.moveTo(-Lr*0.45,-Br*0.42); pl.quadTo(-Lr*(0.45+0.9*fl),0,-Lr*0.45,Br*0.42); pl.close()
        cv.drawPath(pl,PR.P((255,150,40),0.75*al,blur=6)); cv.drawPath(pl,PR.P((255,235,150),0.9*al,blur=2))
        cv.save(); cv.translate(3,6); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-Lr/2,-Br/2,Lr/2,Br/2),6,6),PR.P((0,0,0),0.4*al,blur=5)); cv.restore()
        for sgn in (-1,1):
            fn=skia.Path(); fn.moveTo(-Lr*0.42,sgn*Br*0.45); fn.lineTo(-Lr*0.56,sgn*Br*1.05); fn.lineTo(-Lr*0.26,sgn*Br*0.45); fn.close(); cv.drawPath(fn,PR.P((45,52,64),al))
        body=skia.Path(); body.moveTo(-Lr*0.48,-Br/2); body.lineTo(Lr*0.30,-Br/2); body.quadTo(Lr*0.55,0,Lr*0.30,Br/2); body.lineTo(-Lr*0.48,Br/2); body.close()
        g=skia.GradientShader.MakeLinear([(0,-Br/2),(0,Br/2)],[skia.Color4f(1,1,1,al),skia.Color4f(0.82,0.85,0.9,al),skia.Color4f(0.55,0.6,0.68,al)],[0,0.55,1])
        cv.drawPath(body,PR.P(shader=g,a=1.0)); cv.drawPath(body,PR.P((60,70,85),0.8*al,stroke=1.2))
        cv.drawRect(skia.Rect(-Lr*0.10,-Br/2,-Lr*0.04,Br/2),PR.P((40,46,58),0.85*al)); cv.drawRect(skia.Rect(Lr*0.12,-Br/2,Lr*0.16,Br/2),PR.P((40,46,58),0.85*al))
        cv.restore()
class StageDrop(gt.Actor):
    """a spent stage: separates from the rocket at `sep`, a small grey stage tumbles along a dashed fall arc to the published drop
    distance and hits the sea with a splash ring."""
    z=21; qc_kind="region"
    def __init__(s,t0,t1,sep,drop,fall=1.1,fo=0.4,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.sep=sep; s.drop=drop; s.fall=fall; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.1,s.fo)
        if al<=0.01: return
        u=gt.clamp((t-s.t0)/s.fall); e=u*u*(3-2*u)
        x0,y0=_sc(view,s.sep); x1,y1=_sc(view,s.drop); mx,my=(x0+x1)/2,(y0+y1)/2; nx,ny=-(y1-y0),(x1-x0); L=math.hypot(nx,ny)+1e-6; cx,cy=mx+nx/L*40,my+ny/L*40
        pts=[((1-v)**2*x0+2*(1-v)*v*cx+v*v*x1,(1-v)**2*y0+2*(1-v)*v*cy+v*v*y1) for v in np.linspace(0,e,24)]
        pa=skia.Path(); pa.moveTo(*pts[0])
        for q in pts[1:]: pa.lineTo(*q)
        d=_st((255,255,255),0.9*al,4.0); d.setPathEffect(skia.DashPathEffect.Make([11,8],0)); cv.drawPath(pa,d)
        if u<1:
            x,y=pts[-1]; cv.save(); cv.translate(x,y); cv.rotate(t*260)
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-15,-6,15,6),3,3),PR.P((0,0,0),0.4*al,blur=4))
            g=skia.GradientShader.MakeLinear([(0,-6),(0,6)],[skia.Color4f(0.95,0.95,0.97,al),skia.Color4f(0.55,0.58,0.64,al)])
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-15,-6,15,6),3,3),PR.P(shader=g,a=1.0)); cv.restore()
        else:
            k=gt.clamp((t-s.t0-s.fall)/0.9)
            for j in range(3):
                kk=gt.clamp(k*1.3-j*0.18)
                if 0<kk<1: cv.drawCircle(x1,y1,10+44*kk,_st((235,248,255),0.85*(1-kk)*al,3.0))
            cv.drawCircle(x1,y1,7,PR.P((255,255,255),0.9*al)); cv.drawCircle(x1,y1,7,_st((40,120,200),0.9*al,2.5))
class SatRelease(gt.Actor):
    """the upper stage releases satellites at the end of the track: drawn satellites (gold bus, blue panels) drift apart with a glint;
    the ground track continues as a dashed orbit line."""
    z=23; qc_kind="region"
    def __init__(s,t0,t1,at,track,n=3,fo=0.4,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.at=at; s.tr=track; s.n=n; s.fo=fo
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1+s.fo,0.2,s.fo)
        if al<=0.01: return
        u=FX._ee(gt.clamp((t-s.t0)/1.2)); pa,P=_poly(view,s.tr,max(0.05,u))
        d=_st((210,240,255),0.9*al,5.0); d.setPathEffect(skia.DashPathEffect.Make([16,11],(-t*30)%27)); cv.drawPath(pa,d)
        x,y=_sc(view,s.at)
        for i in range(s.n):
            k=FX._ee(gt.clamp((t-s.t0-0.15*i)/0.9)); an=-0.9+0.9*i; ox,oy=math.cos(an)*70*k,math.sin(an)*70*k-30*k
            cv.save(); cv.translate(x+ox*2.0,y+oy*2.0); cv.rotate(18*i+10*math.sin(t*1.5+i)); cv.scale(2.3,2.3); aa=al*k
            cv.drawRect(skia.Rect(-26,-7,-9,7),PR.P((0,0,0),0.35*aa,blur=4))
            for sx in (-1,1):
                pr=skia.Rect(sx*9 if sx>0 else -27,-7,sx*27 if sx>0 else -9,7)
                g=skia.GradientShader.MakeLinear([(0,-7),(0,7)],[skia.Color4f(0.35,0.55,0.95,aa),skia.Color4f(0.12,0.22,0.55,aa)])
                cv.drawRect(pr,PR.P(shader=g,a=1.0)); cv.drawRect(pr,PR.P((210,225,255),0.7*aa,stroke=1.0))
                for gx in range(1,3): xx=pr.left()+pr.width()*gx/3; cv.drawLine(xx,-7,xx,7,PR.P((200,215,250),0.5*aa,stroke=0.8))
            bus=skia.Rect(-8,-8,8,8); g=skia.GradientShader.MakeLinear([(-8,-8),(8,8)],[skia.Color4f(1,0.88,0.45,aa),skia.Color4f(0.75,0.55,0.15,aa)])
            cv.drawRect(bus,PR.P(shader=g,a=1.0)); cv.drawRect(bus,PR.P((90,60,10),0.8*aa,stroke=1.0))
            if 0<t-s.t0-0.15*i<0.6:
                gk=(t-s.t0-0.15*i)/0.6; cv.drawCircle(0,0,18+20*gk,PR.P((255,255,255),0.6*(1-gk)*aa,blur=6))
            cv.restore()
# ---------------------------------------------------------------- actors
A=[]; CYAN=(80,225,255); YEL=(255,214,40); ORG=(255,140,40); RED=(255,70,60)
NUM=("scr",0.5,0.185)
def P(t0,t1,name,pos,px,word,**kw):
    kw.setdefault("off",(0,-210)); return GM.Prop(t0,t1,"lib:"+name,pos,px,word=word,**kw)
class FadeCut(Cutout):
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0
class WipeCut(FadeCut):
    """flag cut-out revealed/removed by a straight front moving along map direction d (canvas = north-up map; drawn on the rolled card).
    keys [(t,u)], u = fraction hidden (1 = no flag). Front = white foam line + cyan wash clipped to the country (a wave)."""
    def __init__(s,t0,t1,shape,keys,d=(1.0,0.0),**kw):
        super().__init__(t0,t1,shape,**kw); s.keys=keys; n=math.hypot(*d); s.d=(d[0]/n,d[1]/n); s.rings=shape
    def u(s,t):
        k=s.keys
        if t<=k[0][0]: return k[0][1]
        for (ta,ua),(tb,ub) in zip(k,k[1:]):
            if t<=tb:
                v=(t-ta)/max(1e-6,tb-ta)
                if getattr(s,"ease",True): v=v*v*(3-2*v)
                return ua+(ub-ua)*v
        return k[-1][1]
    def draw(s,cv,view,t):
        u=s.u(t)
        if u>=0.999: return
        sh=skia.Path()
        for r in s.rings:
            P=[gt.scr(view,*p) for p in r]; pa=skia.Path(); pa.moveTo(*P[0])
            for q in P[1:]: pa.lineTo(*q)
            pa.close(); sh.addPath(pa)
        b=sh.computeTightBounds(); dx,dy=s.d; px,py=-dy,dx
        cs=[x*dx+y*dy for x in (b.left(),b.right()) for y in (b.top(),b.bottom())]; s0,s1=min(cs)-30,max(cs)+30
        sf=s1-(s1-s0)*(1-u)                       # visible: dot >= sf ... grows from the far (+d) side? no: from the -d side (sea side)
        sf=s0+(s1-s0)*(1-u)                       # visible part = dot <= sf : the flag spreads along +d
        R_=8000; cx,cy=dx*sf,dy*sf
        clip=skia.Path(); clip.moveTo(cx+px*R_,cy+py*R_); clip.lineTo(cx-px*R_,cy-py*R_); clip.lineTo(cx-px*R_-dx*R_,cy-py*R_-dy*R_); clip.lineTo(cx+px*R_-dx*R_,cy+py*R_-dy*R_); clip.close()
        cv.save(); cv.clipPath(clip,doAntiAlias=True); super().draw(cv,view,t); cv.restore()
        if 0.002<u<0.998:
            cv.save(); cv.clipPath(sh,doAntiAlias=True)
            a0,a1=(cx+px*R_,cy+py*R_),(cx-px*R_,cy-py*R_)
            g=skia.GradientShader.MakeLinear([(cx,cy),(cx-dx*90,cy-dy*90)],[skia.Color4f(0.75,0.95,1.0,0.55),skia.Color4f(0.45,0.85,1.0,0.0)])
            band=skia.Path(); band.moveTo(*a0); band.lineTo(*a1); band.lineTo(a1[0]-dx*90,a1[1]-dy*90); band.lineTo(a0[0]-dx*90,a0[1]-dy*90); band.close()
            cv.drawPath(band,PR.P(shader=g,a=1.0))
            q=PR.P((255,255,255),0.55,stroke=26,blur=12); cv.drawLine(*a0,*a1,q); cv.drawLine(*a0,*a1,PR.P((255,255,255),0.95,stroke=5))
            cv.restore()
class Sparkle(gt.Actor):
    """first focus: a twinkling four-point star + soft glow on the tiny island (screen-space, size independent of zoom)."""
    z=40; qc_kind="phenomenon"
    def __init__(s,t0,t1,at,fi=0.2,fo=0.35,size=46,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.at=at; s.fi=fi; s.fo=fo; s.size=size
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1,s.fi,s.fo)
        if al<=0.01: return
        x,y=_sc(view,s.at); ph=(t-s.t0)*2*math.pi*1.6; R=s.size*(0.85+0.25*math.sin(ph)); r=R*0.16
        cv.drawCircle(x,y,R*0.75,PR.P((255,240,170),0.45*al,blur=18)); cv.drawCircle(x,y,R*0.22,PR.P((255,255,255),0.9*al,blur=4))
        for rot,k in ((ph*0.15,1.0),(ph*0.15+math.pi/4,0.55)):
            st=skia.Path()
            for q in range(8):
                a_=rot+q*math.pi/4; rr=R*k if q%2==0 else r*k
                px,py=x+rr*math.cos(a_),y+rr*math.sin(a_)
                (st.moveTo if q==0 else st.lineTo)(px,py)
            st.close(); cv.drawPath(st,PR.P((255,214,90),0.55*al,blur=6)); cv.drawPath(st,PR.P((255,255,240),0.95*al))
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(GCUT["cloth"])
# --- L01 hook: whole South Korea under the waving Taegukgi, SOUTH KOREA label + arrow; the tiny island glows + ring; dive
KCUT=WipeCut(-1.0,2.0,KOR,[(0.0,0.74),(0.9,0.0)],d=(0.0,-1.0),minarea=0.05,tex_tint=(0.86,0.86,0.88),fi=0.01,fo=0.45,**GCUT)   # t3: fills south tip -> north
KTEX=skia.Image.fromarray(kflag.for_cutout(KCUT,KOR,M.merc),colorType=skia.kRGBA_8888_ColorType); KCUT.tex=KTEX; KCUT.ease=False; A.append(KCUT)
KCUT2=WipeCut(TOT-1.6,TOT+1.0,KOR,[(TOT-0.8,0.0),(TOT,0.74)],d=(0.0,-1.0),minarea=0.05,tex_tint=(0.86,0.86,0.88),fi=0.45,fo=0.3,**GCUT); KCUT2.tex=KTEX; A.append(KCUT2)   # recedes to the south tip = frame 0
KL=dict(cap=0.036,tilt=-5.0,arrow=dict(to=(128.3,35.7),off=(0,-6),bend=0.25,w=6,head=24))
A.append(GM.CountryLabel(-1.0,1.45,"SOUTH KOREA",("scr",0.5,0.17),**KL))
A.append(GM.CountryLabel(TOT-0.7,TOT+1.0,"SOUTH KOREA",("scr",0.5,0.17),**KL))
A.append(FX.HeroFocus(-1.0,b("L01",0.1),[OEN],dim=0.0,ring=False,core=3.0,glow=12,tag="hook"))
OENC=tuple(np.mean(OEN,axis=0))
A.append(Sparkle(0.05,1.9,OENC,size=62,tag="sparkle"))                                  # t3 first focus
A.append(FX.HeroFocus(on("L01",10),b("L01",0.1),[OEN],dim=0.0,ring=True,trace=False,tag="hookring"))
# --- L02 naming beat: spaceport outline + ring + callout; 3D rocket on the real launch pad
A.append(FX.HeroFocus(on("L02",3),a("L03",0.65),[SPORT],dim=0.25,ring=True,tag="name"))
A.append(GM.CountryLabel(on("L02",3,0.04),b("L02",-0.2),"Naro Space Center",(127.508,34.478),cap=0.026,tilt=-5.0,stagger=0.03,word=("L02",3),beat_end=b("L02"),
                         arrow=dict(to=(127.521,34.443),off=(0,0),bend=-0.25,w=5,head=20)))
A.append(P(on("L02",4),b("L02",-0.1),"rocket",PAD,240,("L02",4),off=(170,-40),beat_end=b("L02"),exit="shrink"))
# --- L03 eleven candidate sites -> BigNum; the whole coastline glows
A.append(FX.HeroFocus(a("L03",0.6),b("L03",0.1),[max(KOR,key=len)],dim=0.0,ring=False,core=2.6,glow=10,draw_on=0.9,col=(255,230,120),tag="coast"))
A.append(GM.BigNum(on("L03",5),b("L03",-0.05),"11 sites",NUM,170,word=("L03",5),beat_end=b("L03")))
# --- L04 east coast -> would fly over Japan (red dashed track, X on Honshu, Japan tinted, flag badge); L05 west -> China
A.append(BlockedRoute(on("L04",2),b("L04",0.1),EAST,EHIT,dur=1.3,t_hit=on("L04",9),tag="east"))
A.append(K2.NeonTerr(on("L04",9),b("L04",0.1),[np.array(r) for r in JPN],col=RED,minarea=0,fill_a=0.32,dim=0.12))
A.append(GM.CountryLabel(on("L04",9,0.04),b("L04",-0.05),"Japan",(137.6,37.6),cap=0.03,tilt=-4.0,stagger=0.03,word=("L04",9),beat_end=b("L04")))
A.append(GM.FlagBadge(on("L04",8),b("L04",-0.05),EHIT,K.flag("Flag_of_Japan"),size=120,off=(0,115),crop=(0.5,0.5,0.95),word=("L04",8),beat_end=b("L04")))
A.append(BlockedRoute(on("L05",1),b("L05",0.1),WEST,WHIT,dur=1.0,t_hit=on("L05",5),tag="west"))
A.append(K2.NeonTerr(on("L05",5),b("L05",0.1),[np.array(r) for r in CHN],col=RED,minarea=0,fill_a=0.22,dim=0.12))
A.append(GM.CountryLabel(on("L05",5,0.04),b("L05",-0.05),"China",(117.2,39.3),cap=0.03,tilt=-4.0,stagger=0.03,word=("L05",5),beat_end=b("L05")))
A.append(GM.FlagBadge(on("L05",4),b("L05",-0.05),WHIT,K.flag("Flag_of_China"),size=120,off=(0,115),crop=(0.17,0.25,0.42),word=("L05",4),beat_end=b("L05")))
# --- L06 the south is open (ring on the pad + window begins); L07 15-degree window
A.append(K.OpenRing(on("L06",2),b("L06",0.1),PAD,r=58,col=CYAN,w=7))
A.append(WindowFan(on("L06",7),a("L08",0.6),PAD,AZ,7.5,1500,open_dur=1.6,tag="window"))
A.append(GM.BigNum(on("L07",4),b("L07",-0.05),"15°",NUM,190,word=("L07",4),beat_end=b("L07")))
# --- L08 Nuri threads the window past Jeju and Fukue Island (~100 km each side); L09 stage 1 ~400 km; L10 stage 2 ~2,800 km; L11 orbit
TK=[(on("L08",0),0),(w("L08",9),96),(w("L08",12),217),(b("L08"),300),(w("L09",3),520),(b("L09"),700),(w("L10",6),2300),(b("L10",-0.3),2800),(a("L11",0.75),SATK)]
A.append(RocketFX(on("L08",0),a("L11",0.7),PATH,TK,tag="nuri"))   # the rocket is at the measured closest points exactly on 'Jeju' / 'Fukue' 
A.append(GM.CountryLabel(on("L08",9,0.04),b("L08",-0.05),"Jeju",(126.15,33.62),cap=0.026,tilt=-4.0,stagger=0.03,word=("L08",9),beat_end=b("L08")))
A.append(GM.CountryLabel(on("L08",12,0.04),b("L08",-0.05),"Fukue Island",(129.5,33.62),cap=0.024,tilt=-4.0,stagger=0.03,word=("L08",12),beat_end=b("L08"),
                         arrow=dict(to=(128.9,32.78),off=(0,0),bend=0.3,w=5,head=18)))
A.append(DistLine(on("L08",9),b("L08",-0.05),JTR,JCO,tag="d_jeju"))
A.append(DistLine(on("L08",12),b("L08",-0.05),FTR,FCO,side=-1,tag="d_fukue"))
A.append(GM.BigNum(on("L08",6),b("L08",-0.05),"< 100 km",NUM,165,word=("L08",6),beat_end=b("L08")))
A.append(StageDrop(on("L09",1),b("L09",0.2),SEP1,D1,fall=1.3,tag="stage1")); A[-1].geo=(PAD,D1)
A.append(GM.BigNum(on("L09",8),b("L09",-0.05),"~400 km",NUM,165,word=("L09",8),beat_end=b("L09")))
A.append(StageDrop(on("L10",1),b("L10",0.2),SEP2,D2,fall=1.8,tag="stage2")); A[-1].geo=(PAD,D2)
A.append(GM.CountryLabel(on("L10",6,0.04),b("L10",-0.05),"Philippines",(125.6,17.6),cap=0.025,tilt=-4.0,stagger=0.03,word=("L10",6),beat_end=b("L10")))
#A.append(GM.FlagBadge(on("L10",6),b("L10",-0.05),(121.0,16.2),K.flag("Flag_of_the_Philippines"),size=110,off=(0,-60),crop=(0.36,0.5,0.95),word=("L10",6),beat_end=b("L10")))
A.append(GM.BigNum(on("L10",7),b("L10",-0.05),"~2,800 km",NUM,160,word=("L10",7),beat_end=b("L10")))
A.append(SatRelease(a("L11",0.5),w("L11",5,0.3),SATP,ORBIT,tag="sats"))
A.append(GM.BigNum(on("L11",5),b("L11",-0.05),"ORBIT",NUM,165,word=("L11",5),beat_end=b("L11")))
# --- L12 payoff: one tiny island (hero trace) + its window -> pull back to frame 0 (flag fill, label)
A.append(FX.HeroFocus(w("L12",2,-0.05),w("L12",5,0.2),[OEN],dim=0.25,ring=True,tag="payoff"))          # lands on 'island', camera settled
A.append(FX.HeroFocus(w("L12",5,0.0),TOT+1.0,[OEN],dim=0.0,ring=False,core=3.0,glow=12,tag="payoff2"))     # = frame-0 hook trace (loop)
A.append(WindowFan(on("L12",5),TOT-1.0,PAD,AZ,7.5,900,open_dur=0.6,a_fill=0.35,fo=0.5,tag="window2"))
# ---- plan semantics for preflight (playbook L): (match, kind, why[, allow])
DECL=[("CountryLabel","label","country / place names on their word (rule K)"),
      ("BigNum","number","numbers shown as big text (rule L3); ORBIT is the payoff word"),
      ("rocket","prop","'Space Center' = Korea's launch site -> 3D rocket standing on the real launch pad 2"),
      ("FlagBadge","badge","flag disc marks the foreign country a track would cross / where stage 2 falls")]
FOCUS={"L01":"HeroFocus&#hook","L02":"Naro Space Center","L03":"BigNum&@L03","L04":"BlockedRoute&#east","L05":"BlockedRoute&#west","L06":"OpenRing",
       "L07":"WindowFan&#window","L08":"RocketFX","L09":"StageDrop&#stage1","L10":"StageDrop&#stage2","L11":"SatRelease","L12":"HeroFocus&#payoff"}
HERO=dict(words=r"\b(island|Center)\b",actor="HeroFocus",exempt=("L08",))
PAYOFF=dict(line="L12",word=2,tag="payoff")      # payoff highlight must land on 'island' with the camera settled
PLACES=["Goheung","Naro","Nuri","Jeju","Fukue"]
HISTORY={}                     # nothing before the imagery year is narrated
IMAGERY_YEAR=2016
CAPS={"L01":["Why does Korea's space rocket","always launch","from this one tiny island?"],"L02":["This is","the Naro Space Center,","at the tip of Goheung."],
      "L03":["To build it,","Korea compared","11 possible sites."],"L04":["From the east coast,","a rocket would fly","over Japan."],
      "L05":["From the west coast,","over China."],"L06":["But from here,","the sea to the south","is open:"],"L07":["a launch window","just 15 degrees wide."],
      "L08":["Nuri threads it,","passing less than 100 km","from Jeju and","Japan's Fukue Island."],"L09":["Its first stage","drops into the sea","about 400 km out."],
      "L10":["The second falls","east of the Philippines,","2,800 km away."],"L11":["Minutes later,","its satellites reach orbit."],"L12":["One tiny island,","one narrow window","to space."]}
COVER_OK={"kor9":"t3 opening 2.13-2.30 s (south-up unroll during the dive): bottom-right corner over open sea falls on wpac7, no visible seam on the frames 62-71; L04 move start + L08/L09 follow-the-rocket frames: bottom edge (south of 28.9N, open East China Sea only) falls on wpac7 (same BMNG source and preclean, feathered 0.05), checked on stills",
          "nr11_v":"<=5 frames at ~36.5 s while the camera flies back to the island (zoom-through), edge only; feathered onto kor9",
          "nr13_v":"<=10 frames at ~3.9-4.1 s during the dive, top edge only; feathered 0.04 onto nr11_v (same S2 2016 grade)"}
LAYERS=[("world4",0,0,0),("wpac7",1,2,0.03),("kor9",7000,8600,0.05),("nr11_v",52000,75000,0.04),("nr13_v",250000,282000,0.04)]
BLURS=[(1.7,a("L02",0.4),4),(a("L03",0.05),a("L03",1.3),3),(a("L04",0.05),a("L04",1.0),3),(a("L05",0.05),a("L05",0.8),3),(a("L06",0.05),a("L06",1.0),3),
       (a("L08",0.05),a("L08",1.1),3),(a("L10",0.05),a("L10",1.3),3),(w("L11",5,0.12),w("L12",2,-0.2),4),(w("L12",4,0.1),TOT-0.15,3)]
gt.cap_chunks=lambda caps,maxw=5: caps
ROLL=[(0.0,180.0),(0.7,180.0),(2.4,0.0),(w("L12",4,0.2),0.0),(TOT-0.15,180.0),(TOT,180.0)]   # south-up opening, unrolls during the dive; loop rolls back
ep=K.GlobeEpisode("naro-space-center",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=12,beat_snap=False),
    extra_sfx=[(1.65,"whooshL",-4),(a("L03"),"whooshL",-5),(a("L04"),"whoosh",-6),(a("L05"),"whoosh",-6),(a("L06"),"whoosh",-6),(on("L08",0),"whooshL",-4),
               (on("L09",1)+1.3,"thud",-7),(a("L10"),"whooshL",-5),(w("L11",5,0.1),"whooshL",-4),(w("L12",4),"whoosh",-6)],
    flashes=[],transitions=[],vign=0.25,auto_flash=False,build_dir="build_ggt",blurs=BLURS,roll=ROLL,**TLK)
THUMB=dict(text=["ONE ISLAND","TO SPACE"],hero="WindowFan#window + RocketFX (the narrow 15-degree window from the tiny island)",t=None,view=(128.0,31.5,1500),label="Naro",
           why="title: why Korea launches every rocket from one tiny island")
if __name__=="__main__": run(ep)
