"""tokyo-gcans — GGT playbook build t5 (user review of t4: GGT caption size, thin white edge + soft shadow, whole-Japan opening, vivid grade, apt icons).
t1 (2026-10-22 KST). Framework = korea-shelters ggt3 + the user's next-video notes:
GGT-MEASURED motion (geo_template/ggt_motion.py: entrance/exit envelopes, idle, lead/lag), every icon word-anchored (lead -0.08 s,
GGT median -0.1 s), max 2 props + 1 number on screen, props map-anchored (screen-locked: flag badge + count-ups only),
one continuous EaseCam (asymmetric minimum-jerk zoom-throughs over a never-zero drift, reversals eased through zero),
motion blur on fast zooms, close zoom 2.15-3.0 km on darkened seam-fixed GSI aerial + white OSM roads.
Data: MLIT Edogawa River Office (G-Cans facts), GSI aerial (Poisson seam fix), OSM roads/rivers, Natural Earth coast."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX, gt, ggt_kit as K, props as PR, skia, jflag, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json")
gt.M.set_grade("ggt2")
_pc=dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0)
gt.M.set_preclean(_pc)
from gt import M,Cutout,Pulse,run,W,H
from clean import Ring
from epkit import Timeline
icons_hf.enable(); HW=set(icons_hf.enable_web()); icons_hf.enable_lib()
K.set_captions("ggt")      # t5: shared GGT-measured default (Roboto Medium 50 px, 0.713H, off-white)
for n in ("Ring","NeonTerr","StreetLines","GlowRoute","SatDim","Highlight","Arrow"): K.ROLL_SHAPES.add(n)
class SatDim(gt.Actor):
    z=1
    def __init__(s,t0,t1,amount,**kw): super().__init__(t0,t1,**kw); s.amount=amount
    def draw(s,cv,view,t):
        a=K._keys(s.amount,t,s.tl,0.0)
        if a>0.003: cv.drawColor(PR.C((8,10,16),a))
TLK=dict(gaps={},default_gap=0.0,head=0.0,tail=2.3)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08                                                             # GGT median lead (pop time - key word onset) ~ -0.1 s
def on(L,i,d=LEAD): return w(L,i,d)
# ---------------------------------------------------------------- data (MLIT / ja.wikipedia shaft positions, tank axis read off GSI aerial)
FIELD=(139.811051,35.996293); PUMPB=(139.811695,35.997552)
S=[(139.81006,35.99544),(139.79711,35.99033),(139.77606,35.99194),(139.76067,35.99347),(139.74717,35.99300)]   # shafts 1..5
TOKYO=(139.75,35.69)
JLBL_AT=(133.6,40.2); JLBL_TO=(136.62,37.28)   # t6 JAPAN label anchor (Sea of Japan) / arrow tip (just off the Noto coast, Honshu)
def ll(c,dx,dy): return (c[0]+dx/(111320*math.cos(math.radians(c[1]))),c[1]+dy/110540)
BR=math.radians(35); UX,UY=math.sin(BR),math.cos(BR); VX,VY=math.cos(BR),-math.sin(BR)
def tankpt(u,v,c=FIELD): return ll(c,UX*u+VX*v,UY*u+VY*v)
TANK=[np.array([tankpt(u,v) for u,v in ((-88.5,-39),(88.5,-39),(88.5,39),(-88.5,39),(-88.5,-39))])]
RIV=json.load(open(f"{HERE}/data/rivers.json"))
EDO_OUT=(139.8147,35.9976); EDO_LBL=(139.8172,35.9905)
TUN=[S[4],S[3],S[2],S[1],S[0],FIELD]                                   # tunnel: shaft 5 (west) -> shaft 1 -> tank
JPN=M.BYISO["JPN"]["rings"]
def km(k,lat=36.0): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k))
# ---------------------------------------------------------------- ONE continuous camera (EaseCam): 0 cuts, never static, loop = frame 0
J0=V(137.75,37.65,1850)                                                 # t5 opening: all main islands (Kyushu-Hokkaido) inside safe margins, flag fill
VF0=J0
SEGS=[(0.0,0.95,V(137.9,37.35,1560),"drift"),                         # slow push on the flag-filled archipelago
      (0.95,2.45,V(139.62,35.86,95),"move"),                          # one continuous dive to Kanto (2.7 e-folds, blurred)
      (2.45,3.75,V(139.73,35.915,66),"drift"),                         # Tokyo tower + Kasukabe area fill
      (3.75,5.3,V(*ll(FIELD,0,-40),2.8),"move"),                       # dive onto the tank
      (5.3,8.55,V(*ll(FIELD,15,-10),1.35),"drift"),                     # slow push (closest 1.45 km: pillar grid readable)
      (8.55,12.35,V(*ll(FIELD,-110,-140),2.3),"drift"),
      (12.35,14.35,V(139.772,35.996,12.5),"move"),                         # pull out to the whole tunnel
      (14.35,19.3,V(139.7795,35.9985,7.6),"drift"),                        # pan along the tunnel
      (19.3,20.95,V(139.8125,35.9963,3.0),"move"),                      # push in on 'lands here'
      (20.95,23.45,V(139.8133,35.9968,3.8),"drift"),
      (23.45,24.95,V(139.8125,35.9950,5.8),"move"),
      (24.95,27.2,V(139.8122,35.9955,4.6),"drift"),
      (27.2,29.0,V(*ll(FIELD,-120,-90),1.9),"move"),                    # back to the field
      (29.0,31.25,V(*ll(FIELD,-30,-20),2.4),"drift"),
      (31.25,TOT,J0,"move")]                                          # payoff pull-out to the whole of Japan = frame 0 (loop)
cam=GM.EaseCam(VF0,SEGS,loop=True)
# ---------------------------------------------------------------- actors
A=[]; CYAN=(80,225,255); YEL=(255,214,40); RED=(225,30,50); BLUE=(40,140,255); WATER=(90,200,255); GRN=(60,220,120)
def P(t0,t1,name,pos,px,word,**kw):
    kw.setdefault("off",(0,-250)); return GM.Prop(t0,t1,"lib:"+name if not name.startswith(("hw:","hf:","lib:")) else name,pos,px,word=word,**kw)
class Highlight(gt.Actor):
    """glowing river polylines (map-anchored region)"""
    z=7
    def __init__(s,t0,t1,lines,col=WATER,wd=7,glow=26,**kw):
        super().__init__(t0,t1,**kw); s.col=col; s.wd=wd; s.glow=glow; s.p=skia.Path()
        for ln in lines:
            x,y=M.merc(np.array([q[0] for q in ln]),np.array([q[1] for q in ln])); s.p.moveTo(float(x[0]),float(y[0]))
            for u,v in zip(x[1:],y[1:]): s.p.lineTo(float(u),float(v))
    def draw(s,cv,view,t):
        al=K2._al(s,t,0.35,0.35)
        if al<=0.003: return
        p=skia.Path(s.p); p.transform(gt.view_matrix(view))
        def st(c,a_,wd,bl=0):
            q=PR.P(c,a_,stroke=wd,blur=bl) if bl else PR.P(c,a_,stroke=wd); q.setStrokeCap(skia.Paint.kRound_Cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q
        cv.drawPath(p,st(s.col,0.5*al,s.glow,s.glow*0.5)); cv.drawPath(p,st(s.col,0.95*al,s.wd)); cv.drawPath(p,st((235,250,255),0.8*al,s.wd*0.35))
class Arrow(gt.Actor):
    """white measure line with end ticks along the tank's long axis, grows from the centre (0.5 s ease-out)"""
    z=22
    def __init__(s,t0,t1,p0,p1,**kw): super().__init__(t0,t1,**kw); s.p0=p0; s.p1=p1
    def draw(s,cv,view,t):
        al=K2._al(s,t,0.1,0.3)
        if al<=0: return
        u=GM._eoc((t-s.t0)/0.5); x0,y0=gt.scr(view,*s.p0); x1,y1=gt.scr(view,*s.p1); cx,cy=(x0+x1)/2,(y0+y1)/2
        a0=(cx+(x0-cx)*u,cy+(y0-cy)*u); a1=(cx+(x1-cx)*u,cy+(y1-cy)*u); dx,dy=x1-x0,y1-y0; L=math.hypot(dx,dy)+1e-6; nx,ny=-dy/L*18,dx/L*18
        for c,wd,bl in (((0,0,0),11,6),((255,255,255),6,0)):
            pp=PR.P(c,(0.5 if bl else 1.0)*al,stroke=wd,blur=bl) if bl else PR.P(c,al,stroke=wd); pp.setStrokeCap(skia.Paint.kRound_Cap)
            cv.drawLine(*a0,*a1,pp)
            for q in (a0,a1): cv.drawLine(q[0]-nx,q[1]-ny,q[0]+nx,q[1]+ny,pp)
def cnt(fmt,v0,v1,t0,d=0.7):
    def f(t): u=GM._eoc((t-t0)/d); return fmt.format(int(round(v0+(v1-v0)*u)))
    return f
NUM=("scr",0.5,0.185)
class FadeCut(Cutout):
    """GGT flag cut-out with soft fades (no pop): used across the loop point (opening + payoff)"""
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0
class Dots(gt.Actor):
    """59 G-Cans pillars as a schematic grid inside the tank footprint (rows 12/12/11/12/12), popping in with the count-up (map-anchored)"""
    z=8
    def __init__(s,t0,t1,dur=0.6,**kw):
        super().__init__(t0,t1,**kw); s.dur=dur; s.pts=[]
        for r_,n in enumerate((12,12,11,12,12)):
            v=-30+15*r_
            for j in range(n): s.pts.append(tankpt(-80+160*(j+(0.5 if n==11 else 0))/11,v))
        s.pts.sort(key=lambda p:p[0])
    def draw(s,cv,view,t):
        al=K2._al(s,t,0.05,0.3)
        if al<=0: return
        n=len(s.pts); r=max(2.6,min(6,view[2]*0.0000012))
        for i,p in enumerate(s.pts):
            u=(t-s.t0)/s.dur*n-i
            if u<=0: continue
            k=GM._eoc(min(1,u/2.0)) if hasattr(GM,"_eoc") else 1.0
            x,y=gt.scr(view,*p); rr=3.6*k
            cv.drawCircle(x+0.8,y+1.4,rr,PR.P((0,0,0),0.45*al,blur=1.2)); cv.drawCircle(x,y,rr,PR.P((245,245,240),al))
KCUT=dict(K2.GGT_CUTOUT); KCUT["cloth"]=dict(KCUT["cloth"])
# --- B0/B1 hook L01: the whole of Japan under a waving Hinomaru (thin white edge, soft drop shadow), continuous dive to Kanto;
#     ball pops on 'football' over Kasukabe while diving, '?' badge on 'field?'
JCUT=FadeCut(-1.0,1.15,JPN,minarea=0.05,tex_tint=(0.8,0.8,0.82),fi=0.3,fo=0.45,**KCUT)
JTEX=skia.Image.fromarray(jflag.for_cutout(JCUT,JPN,M.merc,dscale=0.36),colorType=skia.kRGBA_8888_ColorType)
JCUT.tex=JTEX; A.append(JCUT)
JCUT2=FadeCut(32.35,TOT+1.0,JPN,minarea=0.05,tex_tint=(0.8,0.8,0.82),fi=0.45,fo=0.3,**KCUT); JCUT2.tex=JTEX; A.append(JCUT2)
# --- t6 GGT big country label (playbook K): JAPAN over the Sea of Japan with a curved hand-drawn arrow onto Honshu, on the
#     establishing whole-Japan flag shot at the open AND the payoff (identical at t=0 and TOT -> seamless loop); exits before the dive
JLBL=dict(cap=0.040,tilt=-7.0,arc=0.0,arrow=dict(to=JLBL_TO,off=(-8,-10),bend=0.22,w=6,head=24))
A.append(GM.CountryLabel(-1.0,0.80,"JAPAN",JLBL_AT,**JLBL))
A.append(GM.CountryLabel(32.85,TOT+1.0,"JAPAN",JLBL_AT,**JLBL))
A.append(SatDim(-1.0,TOT+1.0,[(0.0,0.0),(1.6,0.0),(2.2,0.06),(4.4,0.06),(5.0,0.10),(12.6,0.10),(13.6,0.06),(19.6,0.06),(20.6,0.12),(23.6,0.12),(24.6,0.08),(27.4,0.08),(28.4,0.10),(31.3,0.10),(32.0,0.0),(TOT,0.0)]))
A.append(K2.StreetLines(-1.0,TOT+1.0,f"{HERE}/data/osm_roads.osm",alpha=[(0.0,0.0),(4.6,0.0),(5.15,0.85),(12.55,0.85),(13.3,0.0),(20.3,0.0),(20.9,0.85),(23.6,0.85),(24.3,0.0),(28.2,0.0),(28.9,0.85),(31.2,0.85),(31.6,0.0),(TOT,0.0)]))
A.append(P(on("L01",4),b("L01",-0.2),"soccer_ball",FIELD,232,("L01",4),beat_end=b("L01"),exit="shrink"))
A.append(GM.Badge(on("L01",5),b("L01",-0.2),FIELD,glyph="?",col=RED,size=120,off=(190,-410),tail=False,word=("L01",5),beat_end=b("L01"),sound="popb"))
# --- B2 L02: Kanto; flag badge + rings (country), Tokyo Tower on 'Tokyo', Kasukabe city area fill (GGT green fill) + pill on 'Kasukabe'
FLAG=skia.Image.MakeFromEncoded(skia.Data.MakeFromFileName(f"{HERE}/data/jp_badge.png"))   # Hinomaru disc (3/5 of the height, official proportion) on a round badge
A.append(GM.FlagBadge(on("L02",0),b("L02",-0.1),("scr",0.24,0.205),FLAG,size=140,crop=(0.5,0.5,1.0),word=("L02",0),beat_end=b("L02"),exit="fly"))
A.append(P(on("L02",3),w("L02",5,-0.25),"tokyo_tower",TOKYO,245,("L02",3),off=(0,-215),beat_end=w("L02",5),exit="shrink"))
A.append(GM.CountryLabel(on("L02",3,0.04),w("L02",5,-0.25),"Tokyo",TOKYO,cap=0.028,tilt=-4.0,stagger=0.03,off=(0,-385),word=("L02",3),beat_end=w("L02",5)))   # t6: GGT city label (was a pill)
KASU=json.load(open(f"{HERE}/data/kasukabe_rings.json"))
A.append(K2.NeonTerr(on("L02",5),on("L03",2,-0.15),[KASU[0]],col=GRN,minarea=0))
A.append(GM.CountryLabel(on("L02",5,0.04),on("L03",2,-0.25),"Kasukabe",(139.775,36.0),cap=0.028,tilt=-4.0,stagger=0.025,off=(0,-120),word=("L02",5),beat_end=b("L02",0.1)))   # t6: GGT city label (was a pill)
# --- B3 L03: dive onto the tank; tank area fill on 'tank', -22 m count-up on 'twenty-two' (no generic bunker prop)
A.append(K2.NeonTerr(on("L03",3),b("L05",0.0),TANK,col=CYAN,minarea=0))
A.append(FX.HeroFocus(on("L03",3),b("L03",0.1),[TANK[0].tolist()],dim=0.25,ring=False,closed=True,tag="tank"))   # t7 hero: the tank
A.append(GM.BigNum(on("L03",4),b("L03",-0.15),cnt("−{} m",0,22,on("L03",4)),NUM,170,word=("L03",4),beat_end=b("L03")))
# --- B4 L04: measure line along the long axis + 177 m count-up
A.append(Arrow(on("L04",1),b("L04",-0.15),tankpt(-88.5,-58),tankpt(88.5,-58)))
A.append(GM.BigNum(on("L04",1),b("L04",-0.15),cnt("{} m",0,177,on("L04",1),0.8),NUM,180,word=("L04",1),beat_end=b("L04")))
# --- B5 L05: 59 pillars (classical building prop), 500 t each, up-arrow + prohibition on 'floating up'
A.append(GM.BigNum(on("L05",0),w("L05",2,-0.1),cnt("{}",0,59,on("L05",0),0.6),NUM,190,word=("L05",0),beat_end=w("L05",2)))
A.append(Dots(on("L05",0),b("L05",-0.05),dur=0.6))                     # 59 pillars appear with the 0->59 count-up (literal, schematic grid)
A.append(GM.BigNum(on("L05",3),w("L05",7,-0.1),cnt("{} t",0,500,on("L05",3),0.6),NUM,170,word=("L05",3),beat_end=w("L05",7)))
A.append(P(on("L05",10),b("L05",-0.05),"up_arrow",FIELD,245,("L05",10),bob=4.0,beat_end=b("L05"),exit="shrink"))
A.append(GM.NoSign(on("L05",11),b("L05",-0.05),FIELD,size=330,off=(0,-265),word=("L05",11),beat_end=b("L05"),exit="shrink"))
# --- B6 L07: pull out; the flood tunnel draws to the tank on 'flood tunnel'; -50 m
A.append(K2.GlowRoute(on("L07",5),b("L08",0.0),TUN,dur=1.0,col=BLUE,w=12,glow=34))
A.append(GM.BigNum(on("L07",7),b("L07",-0.15),cnt("−{} m",0,50,on("L07",7),0.6),NUM,170,word=("L07",7),beat_end=b("L07")))
for i,sp in enumerate(S): A.append(Ring(on("L07",6,0.1)+0.1*i,b("L07",-0.1),sp,col=BLUE,maxr=60,period=1.2,n=1,width=4))
# --- B7 L08: rivers glow on 'rivers', rain cloud grows on 'overflow', shaft badges drop on 'drops' (stagger 0.15 s)
A.append(Highlight(on("L08",1),b("L08",-0.1),[l for n in ("Naka","Kuramatsu","Ootoshifurutone") for l in RIV[n]],col=WATER))
A.append(FX.StormFX(on("L08",2),w("L08",6,-0.1),cover=0.30,rain=0.65,tag="rain"))   # t7 graphic: storm deck + rain (was cloud icon)
DROP=icons_hf.img(icons_hf.lib_path("droplet"))
for i,sp in enumerate(S): A.append(GM.Badge(on("L08",4,-0.28)+0.12*i,b("L08",-0.45)+0.05*i,sp,glyph="",img=DROP,col=BLUE,size=118,word=("L08",4),beat_end=b("L08",0.25),sound="popb" if i==0 else None))
# --- B8 L09: water races through the tunnel (droplet avatar), lands at the tank on 'here'
DROP=icons_hf.img(icons_hf.lib_path("droplet"))
A.append(K2.GlowRoute(on("L09",0),b("L09",0.0),TUN,dur=1.35,col=WATER,w=14,glow=40,avatar=DROP,avatar_size=84))
A.append(K2.NeonTerr(on("L09",6),b("L10",0.0),TANK,col=WATER,minarea=0))
A.append(K.OpenRing(on("L09",6),a("L10",0.6),FIELD,r=95,col=WATER,w=8))
# --- B9 L10: four pump badges on 'Four pumps' (stagger 0.12), arrow into the Edogawa on 'push', EDOGAWA pill
for i in range(4): A.append(GM.Badge(on("L10",0,-0.2)+0.12*i,w("L10",6,-0.25),PUMPB,glyph="pump",col=BLUE,size=116,tail=False,off=(-225+150*i,-240),word=("L10",0),beat_end=w("L10",6),sound="popb" if i==0 else None))
A.append(K2.GlowRoute(on("L10",2),b("L11",0.0),[PUMPB,(139.8135,35.9977),EDO_OUT,(139.8156,35.9968)],dur=0.6,col=WATER,w=13,glow=36))
A.append(Highlight(on("L10",6),b("L12",-0.1),RIV["Edogawa"],col=WATER,wd=6,glow=22))
A.append(GM.Pill(on("L10",6),b("L10",-0.05),"EDOGAWA",EDO_LBL,bg=WATER,fg=(10,20,40),size=40,word=("L10",6),beat_end=b("L10")))
# --- B10 L11: 200 m3/s count-up, water wave prop at the outlet on 'cubic'
A.append(GM.BigNum(on("L11",0),b("L11",-0.1),cnt("{} m³/s",0,200,on("L11",0),0.7),NUM,150,word=("L11",0),beat_end=b("L11")))
EW=json.load(open(f"{HERE}/data/edogawa_water.json"))   # OSM Edogawa centreline buffered 70 m, 2.6 km around the outlet
A.append(FX.WaterSurge(on("L11",0),b("L11",0.0),EW["polys"],front=(tuple(EW["flow"][0]),tuple(EW["flow"][1]),[(on("L11",0),0.05),(on("L11",0)+1.4,1.0)]),col=(40,150,255),a=0.42,chevrons=3,tag="edogawa"))   # t7 graphic (was water_wave icon)
# --- B11 L12: a school pool (swimmer) every second (stopwatch), pulses on the outlet each second
A.append(GM.BigNum(on("L12",2),b("L12",-0.1),"1 pool",NUM,170,word=("L12",2),beat_end=b("L12")))   # t7: number, not a swimmer icon
A.append(P(on("L12",4),b("L12",-0.1),"stopwatch",EDO_OUT,245,("L12",4),off=(0,-120),beat_end=b("L12"),exit="fly"))
A.append(Pulse(on("L12",4),b("L12",-0.1),EDO_OUT,col=WATER,maxr=150,speed=1.0))
# --- B12 L13: back to the field (loop): neon outline on 'roof', people badge on 'People', ball on 'football'
A.append(K2.NeonTerr(on("L13",4),31.4,TANK,col=GRN,minarea=0))
A.append(P(on("L13",7),b("L13",-0.1),"goal_net",FIELD,240,("L13",7),off=(-150,-230),beat_end=b("L13"),exit="shrink"))
A.append(P(on("L13",8),b("L13",-0.1),"soccer_ball",FIELD,232,("L13",8),off=(150,-250),beat_end=b("L13"),exit="shrink"))
# ---------------------------------------------------------------- captions (2-4 words, 0.70H)
# ---- plan semantics for preflight (playbook L)
DECL=[("soccer_ball","prop","literal football field / 'play football'"),("Badge&@L01","badge","'?' question badge on 'field?'"),
      ("FlagBadge","badge","Hinomaru = Japan"),("tokyo_tower","prop","Tokyo Tower = the word 'Tokyo' (landmark)"),
      ("up_arrow","prop","'floating up' direction, negated by the no-sign"),("NoSign","badge","'keep it from floating up' negation"),
      ("Badge&@L08","badge","water-droplet badges on the real shaft positions ('water drops down giant shafts')"),
      ("Badge&@L10","badge","pump-glyph badges: 'four pumps'"),("stopwatch","prop","'every single second'"),("goal_net","prop","'play football' on the roof"),
      ("BigNum","number","numbers as big text"),("CountryLabel","label","country / city labels on their word"),("Pill","label","river name on its word")]
FOCUS={"L01":"soccer_ball&@L01","L02":"Kasukabe","L03":"HeroFocus&#tank","L04":"BigNum&@L04","L05":"BigNum&@L05","L07":"BigNum&@L07",
       "L08":"StormFX&#rain","L09":"GlowRoute","L10":"Pill:EDOGAWA","L11":"WaterSurge&#edogawa","L12":"BigNum&@L12","L13":"goal_net"}
HERO=dict(words=r"\btank\b",actor="HeroFocus",exempt=())
CAPS={"L01":["What's hiding","under this","football field?"],"L02":["Just north","of Tokyo","in Kasukabe"],
      "L03":["There's a","concrete tank","22 metres","underground"],"L04":["177 metres","long"],
      "L05":["59 pillars","about 500 tons","each","keep it from","floating up"],"L07":["It's the end","of a flood tunnel","50 metres","below the ground"],
      "L08":["When rivers","overflow","water drops down","giant shafts"],"L09":["races through","the tunnel","and lands here"],
      "L10":["Four pumps","push it into","the Edogawa River"],"L11":["200 cubic metres","a second"],
      "L12":["That's a","school pool","every single","second"],"L13":["And up","on the roof?","People just","play football"]}
gt.cap_chunks=lambda caps,maxw=5: caps
def _blurs():
    out=[]; ts=np.arange(0,TOT,1/30.0)
    return out
LAYERS=[("world4",0,0,0),("asia6",500,1100,0.04),("jp9",8700,9940,0.05),("kanto11_v2",38500,50000,0.05),("gsi12k_v3",126000,150000,0.05),
        ("gsi13k_v3",262000,330000,0.04),("gc16_lo_v3",650000,740000,0.04),("gc16_c_v3",1200000,1400000,0.02)]
BLURS=[(1.05,2.35,4),(3.9,5.15,4),(12.6,14.1,3),(19.45,20.8,3),(23.6,24.8,3),(27.35,28.85,3),(31.45,33.15,5)]
ep=K.GlobeEpisode("tokyo-gcans",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-c.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=11,beat_snap=False),
    extra_sfx=[(1.0,"whooshL",-4),(3.8,"whooshL",-4),(on("L03",4),"thud",-4),(on("L04",1),"sweep",-5),(on("L05",11),"stamp",-3),
               (12.55,"whoosh",-5),(on("L07",5),"sweep",-4),(on("L09",0),"whoosh",-4),(on("L09",6),"ding",-4),(23.5,"whoosh",-6),(27.25,"whooshL",-5),(31.3,"whooshL",-4)],
    flashes=[],transitions=[],vign=0.25,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
# thumbnail plan (preflight "thumb"; built by geo_template/thumbs, no video re-render)
THUMB=dict(text=["WHAT'S UNDER","THIS FIELD?"],hero="HeroFocus#tank + pillar grid",t=10.5,view=(139.8116,35.9958,0.72),label="near Tokyo")
if __name__=="__main__": run(ep)
