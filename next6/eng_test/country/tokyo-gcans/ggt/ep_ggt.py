"""tokyo-gcans — GGT playbook build t1 (2026-10-22 KST). Framework = korea-shelters ggt3 + the user's next-video notes:
GGT-MEASURED motion (geo_template/ggt_motion.py: entrance/exit envelopes, idle, lead/lag), every icon word-anchored (lead -0.08 s,
GGT median -0.1 s), max 2 props + 1 number on screen, props map-anchored (screen-locked: flag badge + count-ups only),
one continuous EaseCam (asymmetric minimum-jerk zoom-throughs over a never-zero drift, reversals eased through zero),
motion blur on fast zooms, close zoom 2.15-3.0 km on darkened seam-fixed GSI aerial + white OSM roads.
Data: MLIT Edogawa River Office (G-Cans facts), GSI aerial (Poisson seam fix), OSM roads/rivers, Natural Earth coast."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import gt, ggt_kit as K, props as PR, skia, jflag, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json")
gt.M.set_grade("ggt2")
_pc=dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0)
gt.M.set_preclean(_pc)
from gt import M,Cutout,Pulse,run,W,H
from clean import Ring
from epkit import Timeline
icons_hf.enable(); HW=set(icons_hf.enable_web()); icons_hf.enable_lib()
K.set_captions("ggt",size=38,yc=0.70)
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
VF0=V(*FIELD,2.35)
SEGS=[(0.0,1.2,V(*FIELD,2.7),"drift"),
      (1.2,3.25,V(138.4,36.2,480),"move"),                           # zoom-out to Japan (5.2 e-folds, peak ~5/s, blurred)
      (3.25,5.3,V(*ll(FIELD,0,-40),2.8),"move"),                       # dive back onto the tank
      (5.3,8.55,V(*ll(FIELD,40,-20),2.25),"drift"),                     # slow push (closest 2.4 km in the body)
      (8.55,12.5,V(*ll(FIELD,-30,-60),3.4),"drift"),
      (12.5,14.2,V(139.772,35.996,9.9),"move"),                         # pull out to the whole tunnel
      (14.2,19.3,V(139.7795,35.9985,7.4),"drift"),                        # pan along the tunnel
      (19.3,20.95,V(139.8125,35.9963,3.0),"move"),                      # push in on 'lands here'
      (20.95,23.45,V(139.8133,35.9968,3.8),"drift"),
      (23.45,24.95,V(139.8125,35.9950,5.8),"move"),
      (24.95,27.2,V(139.8122,35.9955,4.6),"drift"),
      (27.2,29.0,V(*ll(FIELD,-230,-170),1.85),"move"),                    # back to the field (closest 2.15 km)
      (29.0,TOT,VF0,"drift")]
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
# --- B1 hook L01: field on the darkened aerial; neon outline on 'hiding', ball on 'football', question badge on 'field?'
A.append(SatDim(-1.0,TOT+1.0,[(0.0,0.22),(1.45,0.22),(2.25,0.0),(4.5,0.0),(5.0,0.22),(12.6,0.22),(13.6,0.15),(19.6,0.15),(20.6,0.24),(23.6,0.24),(24.6,0.18),(27.4,0.18),(28.4,0.22),(TOT,0.22)]))
A.append(K2.StreetLines(-1.0,TOT+1.0,f"{HERE}/data/osm_roads.osm",alpha=[(0.0,0.85),(1.5,0.85),(2.0,0.0),(4.7,0.0),(5.15,0.85),(12.55,0.85),(13.3,0.0),(20.3,0.0),(20.9,0.85),(23.6,0.85),(24.3,0.0),(28.2,0.0),(28.9,0.85),(TOT,0.85)]))
A.append(K2.NeonTerr(on("L01",1,-0.05),b("L01",-0.2),TANK,col=GRN,dim=0.25,core=4,glow=26,minarea=0))
A.append(P(on("L01",4),b("L01",-0.2),"soccer_ball",FIELD,250,("L01",4),beat_end=b("L01"),exit="shrink"))
A.append(GM.Badge(on("L01",5),b("L01",-0.2),FIELD,glyph="?",col=RED,size=120,off=(190,-410),tail=False,word=("L01",5),beat_end=b("L01"),sound="popb"))
# --- B2 L02: zoom-out to Japan; waving coastline-fitted Hinomaru cut-out, neon coast, flag badge + rings, TOKYO pill, Kasukabe pin
JCUT=Cutout(on("L02",0,-0.05),b("L02",0.05),JPN,minarea=0.05,thick=6,tex_tint=None,edge_w=3.0,edge_a=0.95,tex_fit="stretch",
            cloth=dict(amp=0.010,lam=0.5,freq=0.33,shade=0.20))
JTEX=skia.Image.fromarray(jflag.for_cutout(JCUT,JPN,M.merc,dscale=0.36),colorType=skia.kRGBA_8888_ColorType)
JCUT.tex=JTEX; JCUT.side=(150,150,156); A.append(JCUT)
A.append(K2.NeonTerr(on("L02",0,-0.05),b("L02",0.05),"JPN",col=CYAN,dim=0.36,core=4,glow=26,minarea=0.05))
FLAG=skia.Image.MakeFromEncoded(skia.Data.MakeFromFileName(f"{HERE}/data/jp_badge.png"))   # Hinomaru disc (3/5 of the height, official proportion) on a round badge
A.append(GM.FlagBadge(on("L02",0),b("L02",-0.1),("scr",0.24,0.205),FLAG,size=140,crop=(0.5,0.5,1.0),word=("L02",0),beat_end=b("L02"),exit="fly"))
A.append(GM.Pill(on("L02",3),w("L02",4,-0.3),"TOKYO",TOKYO,bg=(255,255,255),size=40,off=(0,-140),word=("L02",3),beat_end=w("L02",5),exit="fade"))
A.append(Pulse(on("L02",3),w("L02",4,-0.3),TOKYO,col=(255,70,60),maxr=85,speed=1.4))
A.append(P(on("L02",5),on("L03",2,-0.4),"hw:map_pin",FIELD,170,("L02",5),off=(0,-80),beat_end=b("L02",0.1),exit="shrink",role="badge"))
A.append(GM.Pill(on("L02",5,0.04),on("L03",2,-0.4),"KASUKABE",FIELD,bg=YEL,size=40,off=(0,-215),word=("L02",5),beat_end=b("L02",0.1),exit="fade"))
# --- B3 L03: dive onto the tank; bunker prop on 'concrete', tank neon on 'tank', -22 m count-up on 'twenty-two'
A.append(P(on("L03",2),b("L03",-0.2),"hw:bunker",FIELD,300,("L03",2),beat_end=b("L03"),exit="shrink"))
A.append(K2.NeonTerr(on("L03",3),b("L05",0.0),TANK,col=CYAN,dim=0.25,core=4,glow=26,minarea=0))
A.append(GM.BigNum(on("L03",4),b("L03",-0.15),cnt("−{} m",0,22,on("L03",4)),NUM,170,word=("L03",4),beat_end=b("L03")))
# --- B4 L04: measure line along the long axis + 177 m count-up
A.append(Arrow(on("L04",1),b("L04",-0.15),tankpt(-88.5,-58),tankpt(88.5,-58)))
A.append(GM.BigNum(on("L04",1),b("L04",-0.15),cnt("{} m",0,177,on("L04",1),0.8),NUM,180,word=("L04",1),beat_end=b("L04")))
# --- B5 L05: 59 pillars (classical building prop), 500 t each, up-arrow + prohibition on 'floating up'
A.append(GM.BigNum(on("L05",0),w("L05",2,-0.1),cnt("{}",0,59,on("L05",0),0.6),NUM,190,word=("L05",0),beat_end=w("L05",2)))
A.append(P(on("L05",1),w("L05",2,-0.05),"classical_building",FIELD,290,("L05",1),beat_end=w("L05",2),exit="shrink"))
A.append(GM.BigNum(on("L05",3),w("L05",7,-0.1),cnt("{} t",0,500,on("L05",3),0.6),NUM,170,word=("L05",3),beat_end=w("L05",7)))
A.append(P(on("L05",10),b("L05",-0.05),"up_arrow",FIELD,260,("L05",10),bob=4.0,beat_end=b("L05"),exit="shrink"))
A.append(GM.NoSign(on("L05",11),b("L05",-0.05),FIELD,size=330,off=(0,-265),word=("L05",11),beat_end=b("L05"),exit="shrink"))
# --- B6 L07: pull out; the flood tunnel draws to the tank on 'flood tunnel'; -50 m
A.append(K2.GlowRoute(on("L07",5),b("L08",0.0),TUN,dur=1.0,col=BLUE,w=12,glow=34))
A.append(GM.BigNum(on("L07",7),b("L07",-0.15),cnt("−{} m",0,50,on("L07",7),0.6),NUM,170,word=("L07",7),beat_end=b("L07")))
for i,sp in enumerate(S): A.append(Ring(on("L07",6,0.1)+0.1*i,b("L07",-0.1),sp,col=BLUE,maxr=60,period=1.2,n=1,width=4))
# --- B7 L08: rivers glow on 'rivers', rain cloud grows on 'overflow', shaft badges drop on 'drops' (stagger 0.15 s)
A.append(Highlight(on("L08",1),b("L08",-0.1),[l for n in ("Naka","Kuramatsu","Ootoshifurutone") for l in RIV[n]],col=WATER))
A.append(P(on("L08",2),w("L08",6,-0.1),"cloud_with_rain",(139.786,36.019),300,("L08",2),off=(0,0),enter="grow",beat_end=w("L08",6)))
for i,sp in enumerate(S): A.append(GM.Badge(on("L08",4,-0.28)+0.12*i,b("L08",-0.45)+0.05*i,sp,glyph="down",col=BLUE,size=118,word=("L08",4),beat_end=b("L08",0.25),sound="popb" if i==0 else None))
# --- B8 L09: water races through the tunnel (droplet avatar), lands at the tank on 'here'
DROP=icons_hf.img(icons_hf.lib_path("droplet"))
A.append(K2.GlowRoute(on("L09",0),b("L09",0.0),TUN,dur=1.35,col=WATER,w=14,glow=40,avatar=DROP,avatar_size=84))
A.append(K2.NeonTerr(on("L09",6),b("L10",0.0),TANK,col=WATER,dim=0.25,core=4,glow=30,minarea=0))
A.append(K.OpenRing(on("L09",6),a("L10",0.6),FIELD,r=95,col=WATER,w=8))
# --- B9 L10: four pump badges on 'Four pumps' (stagger 0.12), arrow into the Edogawa on 'push', EDOGAWA pill
GEAR=icons_hf.img(icons_hf.lib_path("gear"))
for i in range(4): A.append(GM.Badge(on("L10",0,-0.2)+0.12*i,b("L10",-0.15),PUMPB,glyph="",img=GEAR,size=116,tail=False,disc=(40,140,255),off=(-225+150*i,-240),word=("L10",0),beat_end=b("L10"),sound="popb" if i==0 else None))
A.append(K2.GlowRoute(on("L10",2),b("L11",0.0),[PUMPB,(139.8135,35.9977),EDO_OUT,(139.8156,35.9968)],dur=0.6,col=WATER,w=13,glow=36))
A.append(Highlight(on("L10",6),b("L12",-0.1),RIV["Edogawa"],col=WATER,wd=6,glow=22))
A.append(GM.Pill(on("L10",6),b("L10",-0.05),"EDOGAWA",EDO_LBL,bg=WATER,fg=(10,20,40),size=40,word=("L10",6),beat_end=b("L10")))
# --- B10 L11: 200 m3/s count-up, water wave prop at the outlet on 'cubic'
A.append(GM.BigNum(on("L11",0),b("L11",-0.1),cnt("{} m³/s",0,200,on("L11",0),0.7),NUM,150,word=("L11",0),beat_end=b("L11")))
A.append(P(on("L11",2),b("L11",-0.25),"water_wave",EDO_OUT,280,("L11",2),off=(0,-205),beat_end=b("L11"),exit="shrink"))
# --- B11 L12: a school pool (swimmer) every second (stopwatch), pulses on the outlet each second
A.append(P(on("L12",2),b("L12",-0.1),"person_swimming",EDO_OUT,290,("L12",2),off=(-165,-265),beat_end=b("L12"),exit="fly"))
A.append(P(on("L12",4),b("L12",-0.1),"stopwatch",EDO_OUT,250,("L12",4),off=(170,-265),beat_end=b("L12"),exit="fly"))
A.append(Pulse(on("L12",4),b("L12",-0.1),EDO_OUT,col=WATER,maxr=150,speed=1.0))
# --- B12 L13: back to the field (loop): neon outline on 'roof', people badge on 'People', ball on 'football'
A.append(K2.NeonTerr(on("L13",4),TOT-0.75,TANK,col=GRN,dim=[(on("L13",4),0.25),(TOT-1.6,0.25),(TOT-0.75,0.0)],core=4,glow=26,minarea=0))
A.append(GM.Badge(on("L13",5),b("L13",-0.2),FIELD,glyph="person",col=(40,110,240),size=120,off=(-150,-20),word=("L13",5),beat_end=b("L13"),sound="popb"))
A.append(P(on("L13",8),b("L13",0.45),"soccer_ball",FIELD,250,("L13",8),beat_end=b("L13",0.6),exit="shrink"))
# ---------------------------------------------------------------- captions (2-4 words, 0.70H)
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
LAYERS=[("world4",0,0,0),("asia6",500,1100,0.04),("jp9",8700,9940,0.05),("kanto11",36000,48000,0.05),("gsi12k",99400,132500,0.05),
        ("gsi13k",232000,309000,0.04),("gc16_lo",590000,690000,0.04),("gc16_c",1200000,1400000,0.02)]
BLURS=[(1.35,3.0,5),(3.5,5.15,5),(12.7,14.0,3),(19.45,20.8,3),(23.6,24.8,3),(27.35,28.85,3)]
ep=K.GlobeEpisode("tokyo-gcans",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/lib3/curious-kitten.mp3",start=54.0,tempo=0.9665,db=-15,duck=-4,mixer="v2",seed=11,beat_snap=False),
    extra_sfx=[(1.4,"whooshL",-3),(3.5,"whooshL",-4),(on("L03",4),"thud",-4),(on("L04",1),"sweep",-5),(on("L05",11),"stamp",-3),
               (12.55,"whoosh",-5),(on("L07",5),"sweep",-4),(on("L09",0),"whoosh",-4),(on("L09",6),"ding",-4),(23.5,"whoosh",-6),(27.25,"whooshL",-5)],
    flashes=[],transitions=[],vign=0.25,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
if __name__=="__main__": run(ep)
