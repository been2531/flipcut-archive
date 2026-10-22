"""korea-shelters — t8 rework (2026-10-22 KST) to the CURRENT standard (MAP_FORMAT.md, PRERENDER_CHECKLIST.md incl. LESSONS a-s).
What changed vs t7 (user phone screenshot of the opening):
 - opening: own signature (lesson q) - Seoul-first: the Taegukgi spreads out of Seoul as a siren wavefront (circular front, thin white line
   + soft red glow), camera opens on the WHOLE country (900 km frame) and drifts NW toward Seoul; first focus = siren rings on Seoul.
 - flag fill: clean/premium - smoothed coastline (no ragged islets), Jeju in the same cut-out with the same edge/shadow, calm cloth
   (amp 0.004, fold shade 0.10) instead of the crumpled strips; thin 2.3 px white edge + soft (0,8) shadow.
 - no mid-video flag fill (the 22.6 s pale flash is gone), no phone prop: L08 = drawn map pins dropping on real shelters + app name pills.
 - every prop anchored to a real place (lon/lat + offset); numbers = narration ('17,000', '600 m', '8 MIN', 'June 30, 2023').
 - key graphics kept out of the YouTube chips row (y < 0.19 H) and the right action column.
 - TTS: L02 re-take (t7 take had a stutter), L10 'Seoul' respelled 'Soul' (Whisper heard 'Sewell' before; 'Seoul' after).
Data: safekorea civil-defence shelters 2017 snapshot (17,103); real OSM walk to the nearest shelter (610 m ~ 'about 600 m')."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import gt, ggt_kit as K, props as PR, skia, kflag, icons_hf, ggt_kit2 as K2, ggt_motion as GM, ggt_fx as FX
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json")
gt.M.set_grade("ggt2")
if os.environ.get("KPRECLEAN","1")!="0":
    _pc=dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85)
    if os.environ.get("KLAND","bmng")=="bmng": _pc.update(land_src="bmng",land_match=float(os.environ.get("KLMATCH","1.0")),land_detail=float(os.environ.get("KLDETAIL","1.0")))
    if os.environ.get("KLLAYERS","all")!="all": _pc.update(land_layers=os.environ["KLLAYERS"])
    gt.M.set_preclean(_pc)
from gt import M,Cutout,Label,run,W,H
from clean import Dots,Ring,Streets
from epkit import Timeline
icons_hf.enable(); HW=set(icons_hf.enable_web())
K.set_captions("ggt")
for n in ("Dots","Ring","NeonTerr","StreetLines","GlowRoute","SatDim"): K.ROLL_SHAPES.add(n)
COUNTRY="KOR"
OPENING_STYLE=dict(flag="spreads out of Seoul as a circular siren wavefront (white front line + red glow); recedes back into Seoul at the loop",
                   focus="red siren rings pulsing on Seoul (north-west), not the country centre",
                   camera="opens on the whole country (900 km frame) and drifts north-west toward Seoul while zooming in")
class SatDim(gt.Actor):
    z=1
    def __init__(s,t0,t1,amount,**kw): super().__init__(t0,t1,**kw); s.amount=amount
    def draw(s,cv,view,t):
        a=K._keys(s.amount,t,s.tl,0.0)
        if a>0.003: cv.drawColor(PR.C((8,10,16),a))
TLK=dict(gaps={},default_gap=0.0,head=0.0,tail=2.3)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)
# ---------------------------------------------------------------- data
SH=np.load(f"{EPD}/data/shelters_2017.npy"); SHLL=SH[:,:2]; CAT=SH[:,2].astype(int); NSH=len(SHLL)
USER=(126.983,37.5546); SEOUL=(126.978,37.566)
_d=np.hypot((SHLL[:,0]-USER[0])*111320*math.cos(math.radians(USER[1])),(SHLL[:,1]-USER[1])*111320); NEAR=tuple(SHLL[_d.argmin()])
STR=Streets(0,0,f"{EPD}/data/osm_user.osm"); RPTS,RLEN=STR.route(USER,NEAR); WALK=max(1,round(RLEN/80)); RLEN_R=int(round(RLEN/10)*10)
NARR_M=600                                         # narration: "about six hundred metres" (route measures RLEN_R = 610 m)
KOR_RAW=M.BYISO["KOR"]["rings"]
def smooth_rings(rings,keep=0.05,close=0.03,simp=0.004):
    """premium flag cut-out outline: mainland + Jeju only, narrow inlets closed (buffer +close/-close deg), lightly simplified"""
    from shapely.geometry import Polygon
    out=[]
    for r in rings:
        if gt.ring_area(np.asarray(r))<keep: continue
        p=Polygon(r).buffer(0); p=p.buffer(close,join_style=1).buffer(-close,join_style=1).simplify(simp)
        if p.geom_type=="MultiPolygon": p=max(p.geoms,key=lambda g:g.area)
        out.append([tuple(c) for c in p.exterior.coords])
    return out
KOR=smooth_rings(KOR_RAW)
def km(k,lat=37.55): return W*6371.0*math.cos(math.radians(lat))/k
def pick_near(mask,tgt):
    P=SHLL[mask]; d=np.hypot((P[:,0]-tgt[0])*88.2,(P[:,1]-tgt[1])*111.0); return tuple(P[d.argmin()])
LAYR=dict(s2=(140000,170000),z14=(295000,430000))
# ---------------------------------------------------------------- ONE continuous camera (0 cuts), Seoul-first opening
WIDE=(127.5,35.3,km(960,35.3))
_rc=((RPTS[0][0]+RPTS[-1][0])/2,(RPTS[0][1]+RPTS[-1][1])/2)
CLOSE0=(USER[0]+0.0002,USER[1]+0.0006,km(2.7)); CLOSE1=(_rc[0],_rc[1]+0.0004,km(1.5)); CLOSE2=(_rc[0]-0.0002,_rc[1]+0.0006,km(1.15))
KEYS=[(0.0,*WIDE),(1.3,127.4,35.55,km(850,35.55)),(a("L02"),127.3,35.85,km(760,35.85)),(a("L02",0.95),127.2,36.2,km(670,36.2)),(w("L02",7),127.1,36.85,km(560,36.9)),
      (b("L03"),127.75,36.2,km(470,36.2)),(b("L04",-0.1),128.0,36.75,km(410,36.75)),
      (a("L05",0.5),126.995,37.552,km(30)),(w("L05",6),126.99,37.556,km(24)),(b("L05",-0.2),126.988,37.558,km(19)),
      (w("L07",5),126.99,37.56,km(26)),(b("L07"),126.99,37.56,km(31.5)),
      (w("L08",4),126.987,37.557,km(27)),(w("L08",9),126.985,37.556,km(19)),(b("L08"),126.983,37.556,km(11)),
      (w("L09",3),126.983,37.5555,km(7.5)),(w("L09",8),126.983,37.5552,km(4.4)),(b("L09",0.25),*CLOSE0),
      (a("L10",2.5),*CLOSE1),(b("L10"),*CLOSE2),
      (w("L11",3),NEAR[0],NEAR[1]+0.002,km(3.4)),(w("L11",7),NEAR[0],NEAR[1]+0.004,km(6.2)),(b("L11",0.1),NEAR[0]+0.0005,NEAR[1]+0.0045,km(7.0)),
      (w("L12",1),127.02,37.48,km(60)),(b("L12",0.4),127.3,36.9,km(420,36.9)),(TOT-0.1,*WIDE),(TOT,*WIDE)]
cam=K.KeyCam([dict(t0=0.0,style="sat",keys=KEYS)])
CUTS=[]
ROLL=[(0.0,0.0),(TOT,0.0)]
# ---------------------------------------------------------------- graphics
A=[]; CYAN=(80,225,255); YEL=(255,214,40); RED=(235,45,50); GRN=(30,170,90); BLUE=(30,110,240)
NUM=("scr",0.5,0.265)                           # big numbers below the YouTube chips row (0.13-0.19 H)
def prop(t0,t1,name,pos,px,word,**kw):
    kw.setdefault("off",(0,-150)); return GM.Prop(t0,t1,("hw:" if name in HW else "hf:")+name,pos,px,word=word,**kw)
class FadeCut(Cutout):
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0
class RadialCut(FadeCut):
    """flag cut-out revealed by a circular front centred on a city (siren wavefront). keys [(t,u)], u = front radius as a fraction of the
    farthest country point from the origin (1 = whole flag). Front = thin white line + soft red glow, clipped to the country."""
    qc_kind="region"
    def __init__(s,t0,t1,shape,keys,origin,**kw):
        super().__init__(t0,t1,shape,**kw); s.keys=keys; s.origin=origin; s.rings_s=shape
    def u(s,t):
        k=s.keys
        if t<=k[0][0]: return k[0][1]
        for (ta,ua),(tb,ub) in zip(k,k[1:]):
            if t<=tb: v=(t-ta)/max(1e-6,tb-ta); v=1-(1-v)**2; return ua+(ub-ua)*v
        return k[-1][1]
    def draw(s,cv,view,t):
        u=s.u(t)
        if u<=0.001: return
        sh=skia.Path()
        for r in s.rings_s:
            P=[gt.scr(view,*p) for p in r]; pa=skia.Path(); pa.moveTo(*P[0])
            for q in P[1:]: pa.lineTo(*q)
            pa.close(); sh.addPath(pa)
        ox,oy=gt.scr(view,*s.origin); bb=sh.computeTightBounds()
        md=max(math.hypot(x-ox,y-oy) for x in (bb.left(),bb.right()) for y in (bb.top(),bb.bottom()))+12
        if u>=0.999: super().draw(cv,view,t); return
        rr=u*md; c=skia.Path(); c.addCircle(ox,oy,rr)
        cv.save(); cv.clipPath(c,doAntiAlias=True); super().draw(cv,view,t); cv.restore()
        al=s.life(t)
        cv.save(); cv.clipPath(sh,doAntiAlias=True)
        cv.drawCircle(ox,oy,rr,PR.P((255,70,60),0.45*al,stroke=16,blur=10)); cv.drawCircle(ox,oy,rr,PR.P((255,255,255),0.9*al,stroke=2.6))
        cv.restore()
class SirenRings(gt.Actor):
    """drawn on-map siren alert: red rings expanding from a real place (screen-space radius), glowing core. Graphic, not an icon."""
    z=9; qc_kind="region"; phenomenon=True
    def __init__(s,t0,t1,at,maxr=230,period=0.85,n=3,fi=0.15,fo=0.35,col=(255,60,50),**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.at=at; s.maxr=maxr; s.period=period; s.n=n; s.fi=fi; s.fo=fo; s.col=col
    def draw(s,cv,view,t):
        al=FX._env(t,s.t0,s.t1,s.fi,s.fo)
        if al<=0.01: return
        x,y=gt.scr(view,*s.at); u=t-s.t0
        for j in range(s.n):
            ph=(u/s.period-j/s.n)
            if ph<0: continue
            ph%=1.0; r=18+s.maxr*(1-(1-ph)**2); aa=al*(1-ph)**1.3
            cv.drawCircle(x,y,r,PR.P(s.col,0.55*aa,stroke=10,blur=8)); cv.drawCircle(x,y,r,PR.P((255,235,230),0.85*aa,stroke=2.4))
        pu=0.75+0.25*math.sin(u*2*math.pi/s.period)
        cv.drawCircle(x,y,30*pu,PR.P(s.col,0.55*al,blur=14)); cv.drawCircle(x,y,9,PR.P((255,255,255),0.95*al)); cv.drawCircle(x,y,9,PR.P(s.col,0.9*al,stroke=3))
class PinDrop(gt.Actor):
    """drawn glossy map-app pins dropping onto REAL shelters (staggered, ease-out bounce, contact shadow) - 'went live on map apps'."""
    z=12; qc_kind="region"
    def __init__(s,t0,t1,pts,size=50,stagger=0.07,col=(232,52,48),fo=0.3,**kw):
        super().__init__(t0,t1,**kw); s.tag=kw.get("tag",""); s.pts=pts; s.size=size; s.stg=stagger; s.col=col; s.fo=fo
    def draw(s,cv,view,t):
        if t<s.t0 or t>s.t1+s.fo: return
        out=1.0-gt.clamp((t-s.t1)/s.fo)
        for i,p in enumerate(s.pts):
            u=t-s.t0-i*s.stg
            if u<=0: continue
            x,y=gt.scr(view,*p)
            if not(-60<x<W+60 and -60<y<H+60): continue
            v=gt.clamp(u/0.32); drop=(1-v)**2*-140; sq=1.0+0.18*math.exp(-((u-0.32)/0.06)**2)
            a_=min(1.0,u/0.08)*out; r=s.size*0.36
            cv.drawOval(skia.Rect(x-r*0.9,y-r*0.28,x+r*0.9,y+r*0.28),PR.P((0,0,0),0.35*a_*v,blur=5))
            cv.save(); cv.translate(x,y+drop); cv.scale(1/sq**0.5,sq**0.5)
            pth=skia.Path(); cy_=-s.size*0.78; pth.addCircle(0,cy_,r)
            pth.moveTo(-r*0.82,cy_+r*0.58); pth.quadTo(-r*0.35,cy_+r*1.4,0,0); pth.quadTo(r*0.35,cy_+r*1.4,r*0.82,cy_+r*0.58); pth.close()
            pth.setFillType(skia.PathFillType.kWinding)
            g=skia.GradientShader.MakeRadial((-r*0.35,cy_-r*0.4),r*2.2,[skia.Color4f(1,0.55,0.5,a_),skia.Color4f(s.col[0]/255,s.col[1]/255,s.col[2]/255,a_),skia.Color4f(0.45,0.06,0.06,a_)],[0,0.45,1])
            cv.drawPath(pth,PR.P(shader=g,a=1.0)); cv.drawPath(pth,PR.P((90,10,10),0.5*a_,stroke=1.4))
            cv.drawCircle(0,cy_,r*0.40,PR.P((255,255,255),0.97*a_)); cv.drawCircle(-r*0.38,cy_-r*0.45,r*0.22,PR.P((255,255,255),0.45*a_,blur=2))
            cv.restore()
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(amp=0.004,lam=0.6,freq=0.3,shade=0.10,strips=60)
# ---- B1 hook L01: whole country, Taegukgi spreading out of Seoul as a siren wave, SOUTH KOREA label + arrow, siren rings on Seoul
KCUT=RadialCut(-1.0,a("L02",0.4),KOR,[(0.0,0.55),(0.95,1.0)],SEOUL,minarea=0.0,tex_tint=(0.90,0.90,0.92),fi=0.01,fo=0.45,**GCUT)
KTEX=skia.Image.fromarray(kflag.for_cutout(KCUT,KOR,M.merc),colorType=skia.kRGBA_8888_ColorType); KCUT.tex=KTEX; A.append(KCUT)
KCUT2=RadialCut(TOT-1.75,TOT+1.0,KOR,[(TOT-1.55,0.0),(TOT,0.55)],SEOUL,minarea=0.0,tex_tint=(0.90,0.90,0.92),fi=0.01,fo=0.3,**GCUT); KCUT2.tex=KTEX; A.append(KCUT2)
KL=dict(cap=0.034,tilt=-4.0,arrow=dict(to=(129.25,36.6),off=(0,-4),bend=-0.30,w=6,head=24))
A.append(GM.CountryLabel(-1.0,w("L01",9,-0.1),"SOUTH KOREA",("scr",0.63,0.205),**KL))
A.append(GM.CountryLabel(TOT-0.62,TOT+1.0,"SOUTH KOREA",("scr",0.63,0.205),**KL))
A.append(SirenRings(on("L01",6),on("L02",4,0.15),SEOUL,maxr=210,tag="siren1"))
# ---- L02 'right under your feet': Seoul gets the official shelter sign (anchored on Seoul)
A.append(K.OpenRing(on("L02",4),a("L03",0.2),SEOUL,r=46,col=YEL,w=5))
A.append(prop(on("L02",7),on("L03",1,-0.4),"shelter_sign",SEOUL,280,("L02",7),off=(0,-150),beat_end=b("L02",0.3)))
# ---- L03 every real shelter lights up out of Seoul + count-up to the narrated 17,000
def cnt(t,t0=on("L03",1),d=1.1): u=gt.eo(gt.clamp((t-t0)/d)); return f"{int(round(17000*u)):,}"
A.append(Dots(a("L03",-0.1),a("L05",0.0),SHLL,col=YEL,r=2.0,reveal=1.0,order="radial",origin=SEOUL,
              alpha=[(a("L04",0.0),1.0),(a("L04",0.3),0.4),(b("L04",-0.2),0.4),(b("L04",0.0),1.0)]))
A.append(GM.BigNum(on("L03",1),b("L03",0.05),cnt,NUM,190,word=("L03",1),beat_end=b("L03",0.1)))
# ---- L04 'not bunkers in the woods': bunker on Bukhansan (forest above Seoul) with the no-sign, tree on the Taebaek ridge
BUNK=(126.99,37.66); TREE=(129.05,37.05)
A.append(prop(on("L04",4),b("L04",-0.25),"bunker",BUNK,300,("L04",4),off=(0,-120),bob=0))
A.append(GM.NoSign(on("L04",4,0.2),b("L04",-0.25),BUNK,size=300,off=(0,-120),word=("L04",4),beat_end=b("L04")))
A.append(prop(on("L04",7),b("L04",-0.2),"tree",TREE,280,("L04",7),off=(0,-140),bob=0))
# ---- L05 Seoul dive: per category a 3D prop anchored on a REAL shelter of that category, those shelters highlighted
CATS=[(on("L05",2),on("L05",3,-0.05),CAT==0,"apartment_warm",(126.935,37.595),("L05",2)),(on("L05",3),on("L05",6,-0.05),CAT==2,"subway_entrance",(127.045,37.575),("L05",3)),
      (on("L05",6),b("L05",0.0),CAT==1,"underground_parking",(126.95,37.53),("L05",6))]
A.append(Dots(a("L05",0.0),a("L07",0.3),SHLL,col=YEL,r=2.2,reveal=0.01,order=None,hl=[(x0,x1,m) for x0,x1,m,*_ in CATS],hl_col=YEL,base_dim=0.25))
for x0,x1,m,ic,tgt,wd in CATS:
    A.append(prop(x0,x1,ic,pick_near(m,tgt),300 if ic=="apartment_warm" else 320,wd,off=(0,-160),beat_end=x1))
# ---- L07 'only on government sites': the same dots go grey, label pill
A.append(Dots(a("L07",0.0),on("L08",8,0.3),SHLL,col=(72,82,104),r=2.5,reveal=0.01,order=None,alpha=0.85))
A.append(GM.Pill(on("L07",8),b("L07",0.1),"Government sites only",("scr",0.5,0.30),bg=(236,236,240),size=46,word=("L07",8),beat_end=b("L07",0.1)))
# ---- L08 date, then the shelters go live on map apps: drawn pins drop onto real shelters + app name pills (no phone prop)
A.append(GM.BigNum(on("L08",2),on("L08",6),"June 30, 2023",NUM,120,word=("L08",2),beat_end=on("L08",6)))
_vc=(126.984,37.556); _dd=np.hypot((SHLL[:,0]-_vc[0])*88.2,(SHLL[:,1]-_vc[1])*111.0); _cand=np.argsort(_dd)
PINS=[]; 
for j in _cand:
    p=SHLL[j]
    if _dd[j]>7.5: break
    if p[1]>_vc[1]+0.035: continue
    if all(math.hypot((p[0]-q[0])*88.2,(p[1]-q[1])*111.0)>1.7 for q in PINS): PINS.append(tuple(p))
    if len(PINS)>=14: break
A.append(PinDrop(on("L08",8),a("L09",0.5),PINS,size=64,stagger=0.06,tag="pins"))
for txt,bg,fg,i,x in (("NAVER",(3,199,90),(255,255,255),10,0.21),("Kakao Map",(254,229,0),(40,30,20),11,0.5),("T map",(70,90,250),(255,255,255),14,0.79)):
    A.append(GM.Pill(on("L08",i),b("L08",0.1),txt,("scr",x,0.255),bg=bg,fg=fg,size=42,word=("L08",i),beat_end=b("L08",0.1)))
# ---- L09 search: You label, magnifier on the user, nearest shelter pops + hero focus
A.append(Dots(a("L09",0.0),a("L11",1.0),SHLL,col=YEL,r=2.4,reveal=0.01,order=None,alpha=[(a("L09",0.0),0.9),(b("L09",-0.3),0.9),(b("L09",0.4),0.35),(b("L10"),0.35),(a("L11",0.8),0.9)]))
A.append(GM.CountryLabel(on("L09",1,0.08),on("L09",6,-0.4),"You",USER,cap=0.024,tilt=-3.0,stagger=0.03,off=(0,-90),word=("L09",1),beat_end=b("L09")))
A.append(Ring(on("L09",3),w("L09",8,0.0),USER,col=BLUE,maxr=200,period=0.9,n=2,width=5))
A.append(prop(on("L09",3),w("L09",8,-0.1),"magnifier",USER,280,("L09",3),off=(190,-200),beat_end=w("L09",8)))
A.append(GM.Badge(on("L09",6),a("L10",0.4),NEAR,glyph="shelter",col=GRN,size=116,word=("L09",6),beat_end=a("L10",0.4)))
A.append(K.OpenRing(w("L09",8,0.1),a("L10",0.3),NEAR,r=80,col=YEL,w=7))
_circ=[[(NEAR[0]+0.00028*math.cos(q_),NEAR[1]+0.00022*math.sin(q_)) for q_ in np.linspace(0,2*math.pi,40)]]
A.append(FX.HeroFocus(on("L09",6),a("L10",0.6),_circ,dim=0.25,ring=True,closed=True,tag="near"))
# ---- L10 close zoom: darkened satellite + white OSM roads, glowing route with a walking avatar, 600 m / 8 MIN as narrated
A.append(SatDim(b("L09",-0.7),a("L11",1.0),[(b("L09",-0.7),0.0),(b("L09",0.3),0.12),(b("L10"),0.12),(a("L11",0.9),0.0)]))
A.append(K2.StreetLines(b("L09",-0.6),a("L11",0.9),f"{EPD}/data/osm_wide.osm",alpha=[(b("L09",-0.6),0.0),(b("L09",0.3),0.9),(b("L10"),0.9),(a("L11",0.8),0.0)]))
A.append(K2.GlowRoute(a("L10",0.3),a("L11",0.7),RPTS,dur=3.8,col=YEL,w=12,glow=36,avatar=icons_hf.img(icons_hf.web_path("person_walking")),avatar_size=78))
def mcount(t,t0=on("L10",7),d=0.8): u=gt.eo(gt.clamp((t-t0)/d)); return f"{int(round(NARR_M*u))} m"
A.append(GM.BigNum(on("L10",7),on("L10",10,-0.05),mcount,NUM,180,word=("L10",7),beat_end=on("L10",10)))
A.append(GM.BigNum(on("L10",11),b("L10",0.1),f"{WALK} MIN",NUM,160,word=("L10",11),beat_end=b("L10",0.1)))
# ---- L11 'if a siren ever sounds, you'll know where to go': siren rings on you, then the payoff - your shelter lights up
A.append(SirenRings(on("L11",3),w("L11",8,-0.15),USER,maxr=190,tag="siren2"))
A.append(Dots(a("L11",1.0),b("L12",0.15),SHLL,col=YEL,r=1.8,reveal=0.6,order="radial",origin=USER,alpha=0.7))
A.append(GM.Badge(w("L11",8,-0.1),b("L12",-0.3),NEAR,glyph="shelter",col=GRN,size=116,word=("L11",8),beat_end=b("L12",-0.3)))
A.append(SirenRings(w("L11",8,-0.1),b("L12",-0.4),NEAR,maxr=160,period=1.1,n=2,col=(60,220,120),tag="payoff"))
# ---- L12 'think fast' + pull back to the opening view (flag re-spreads out of Seoul = frame 0)
A.append(SirenRings(on("L12",1),TOT-0.75,SEOUL,maxr=210,tag="siren3"))
for x in A:
    if type(x).__name__=="Prop" and x.name[:3] in ("hf:","hw:"):
        x.ref_min=dict(dim="w",px=int(x.size*0.8))
DECL=[("Prop:hw:shelter_sign","prop","official civil-defence shelter sign = 'the answer under your feet', anchored on Seoul"),
      ("Prop:hw:bunker","prop","literal 'bunkers', negated by the no-sign, anchored on the forest of Bukhansan"),("Prop:hf:tree","prop","literal 'in the woods' on the Taebaek ridge"),
      ("NoSign","badge","'not bunkers' negation over the bunker"),
      ("Prop:hw:apartment_warm","prop","shelter category: apartment basements (anchored on a real apartment shelter)"),
      ("Prop:hw:subway_entrance","prop","shelter category: subway stations (anchored on a real station shelter)"),
      ("Prop:hf:underground_parking","prop","shelter category: underground malls/parking (anchored on a real one)"),
      ("Prop:hf:magnifier","prop","'you just search' action, next to the user"),
      ("Badge","badge","the nearest real shelter: white disc with the shelter glyph"),("BigNum","number","numbers and the date as big text, equal to the narration"),
      ("Pill","label","'government sites' and the three app names on their words"),("CountryLabel","label","country / 'You' labels on their word")]
FOCUS={"L01":"SirenRings&#siren1","L02":"Prop:hw:shelter_sign","L03":"BigNum&@L03","L04":"Prop:hw:bunker","L05":"Prop:hw:apartment_warm",
       "L07":"Pill:Government","L08":"PinDrop&#pins","L09":"HeroFocus&#near","L10":"GlowRoute","L11":"SirenRings&#payoff","L12":"SirenRings&#siren3"}
HERO=dict(words=r"\bnearest\b",actor="HeroFocus",exempt=())
PAYOFF=dict(line="L11",word=8,tag="payoff")
PLACES=["Seoul","Naver","Kakao"]
HISTORY={}
IMAGERY_YEAR=2016
CAPS={"L01":["Where would you run","if a siren","went off","right now?"],"L02":["In South Korea","the answer is","right under your feet"],
      "L03":["About 17,000","civil-defense","shelters"],"L04":["And no","they're not bunkers","in the woods"],
      "L05":["They're apartment","basements","subway stations","and underground malls"],"L07":["For years","you could only","find them","on government sites"],
      "L08":["Then","on June 30","2023","they went live","on Naver","Kakao Map","and T map"],"L09":["Now","you just search","and the nearest shelter","pops up"],
      "L10":["From this corner","in Seoul","it's about","600 metres","An 8-minute walk"],"L11":["So","if a siren","ever sounds","you'll know","where to go"],
      "L12":["Now...","think fast"]}
gt.cap_chunks=lambda caps,maxw=5: caps
LAYERS=[("world4",0,0,0),("asia6",500,1100,0.04),("kor9",2100,4700,0.05),("seoul_s2_12",LAYR["s2"][0],LAYR["s2"][1],0.05),("seoul14",LAYR["z14"][0],LAYR["z14"][1],0.04)]
CLOUD_OK={"world4":"NASA Blue Marble NG is a cloud-free composite: the bright patches are polar ice, Himalayan snow and salt flats, none of them inside our frames (widest frame 900 km over Korea; world4 only under asia6/kor9 edges)"}
COVER_OK={"asia6":"wide frames: edges over BMNG world4 with the same preclean grade (feathered 0.04), checked on stills",
          "kor9":"national frames: edges fall on asia6 (same BMNG source, feathered 0.05); edges are sea / far land, checked on stills",
          "seoul_s2_12":"<=10 frames, bottom edge only, during the zoom-through; feathered 0.05 onto kor9",
          "seoul14":"<=5 frames, bottom edge only, during the zoom-through; feathered 0.04 onto S2"}
ep=K.GlobeEpisode("korea-shelters",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=11,beat_snap=False),
    extra_sfx=[(0.05,"whooshL",-2),(on("L01",6),"siren",-4),(on("L02",7),"thud",-2)]
              +[(on("L03",1)+0.12*i,"tick",-6) for i in range(9)]+[(on("L03",1)+1.1,"ding",-3),(on("L04",4,0.2),"stamp",-3)]
              +[(t,"whoosh",-4) for t in (a("L05",0.0),a("L07",0.2),a("L09",0.2),b("L09",-0.5),a("L11",0.2))]
              +[(on("L08",8)+0.06*i,"click",-8) for i in range(0,14,3)]+[(on("L11",3),"siren",-6),(on("L12",1),"siren",-5),(TOT-1.2,"whooshL",-4)],
    flashes=[],transitions=[],vign=0.25,auto_flash=False,build_dir="build_ggt",roll=ROLL,**TLK)
THUMB=dict(text=["WHERE WOULD","YOU RUN?"],hero="SirenRings on Seoul over the glowing shelter dots (the siren alert the title asks about)",t=None,view=(127.0,37.5,60),label="Seoul")
if __name__=="__main__": run(ep)
