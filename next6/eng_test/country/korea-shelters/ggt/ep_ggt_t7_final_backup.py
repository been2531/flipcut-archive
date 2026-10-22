"""korea-shelters — GGT playbook build ggt3 (2026-10-21 KST), research1021/GGT_PLAYBOOK.md + ref_T2muEW1Jn3M/ZOOM.md:
ONE continuous camera on one bright satellite map (0 cuts: zoom-throughs and pans only), a new element every 2-4 s, neon territory edge with the
rest dimmed, two icon families only (3D props from geo_template/assets/icons_hf, made with the built-in image generator, + white-disc badges / red
prohibited slash), round flag badge with pulse rings, thick glowing route with a walking avatar on the close zoom (~2.4-2.8 km frame, darkened
Sentinel-2 + white OSM road lines, camera always moving), white bold labels / pills, 2-4-word captions at 0.70H, sans count-ups.
Kept from ggt2: waving coastline-fitted Taegukgi cut-out, BMNG + S2 seam-free land (preclean v5), loop to the opening view.
Data: safekorea civil-defence shelters 2017 snapshot (17,103); real OSM walk to the nearest shelter (610 m). Voice: Supertonic M1 (L01 lead trimmed 0.30 s)."""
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
from gt import M,Cutout,Label,Pulse,run,W,H
from clean import Dots,Ring,Streets
from epkit import Timeline
icons_hf.enable(); HW=set(icons_hf.enable_web())          # prefer the Higgsfield Seedream 4.5 set where it exists
K.set_captions("ggt")                        # R18: small white sans, 2-4 words, 0.70H
for n in ("Dots","Ring","NeonTerr","StreetLines","GlowRoute","SatDim"): K.ROLL_SHAPES.add(n)
class SatDim(gt.Actor):
    """darkens the satellite only (map layer, under every overlay) for the close zoom (ZOOM.md: 30-45 %)"""
    z=1
    def __init__(s,t0,t1,amount,**kw): super().__init__(t0,t1,**kw); s.amount=amount
    def draw(s,cv,view,t):
        a=K._keys(s.amount,t,s.tl,0.0)
        if a>0.003: cv.drawColor(PR.C((8,10,16),a))
# ---------------------------------------------------------------- timing: continuous take; tail 2.3 s so the VO ends ~2.3 s before the loop point (R5)
TLK=dict(gaps={},default_gap=0.0,head=0.0,tail=2.3)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
# ---------------------------------------------------------------- data
SH=np.load(f"{EPD}/data/shelters_2017.npy"); SHLL=SH[:,:2]; CAT=SH[:,2].astype(int); NSH=len(SHLL)
USER=(126.983,37.5546); SEOUL=(126.978,37.566)
_d=np.hypot((SHLL[:,0]-USER[0])*111320*math.cos(math.radians(USER[1])),(SHLL[:,1]-USER[1])*111320); NEAR=tuple(SHLL[_d.argmin()])
STR=Streets(0,0,f"{EPD}/data/osm_user.osm"); RPTS,RLEN=STR.route(USER,NEAR); WALK=max(1,round(RLEN/80)); RLEN_R=int(round(RLEN/10)*10)
KOR=M.BYISO["KOR"]["rings"]
def km(k,lat=37.55): return W*6371.0*math.cos(math.radians(lat))/k      # frame width km -> view scale (px/rad)
def pick(mask,r0=4.0,r1=11.0,angs=(0,120,240)):
    """n real shelters of one category around Seoul, spread by angle (for badge markers)"""
    P=SHLL[mask]; dx=(P[:,0]-SEOUL[0])*88.2; dy=(P[:,1]-SEOUL[1])*111.0; r=np.hypot(dx,dy); an=np.degrees(np.arctan2(dy,dx))
    out=[]
    for tgt in angs:
        sc=np.abs(((an-tgt)+180)%360-180)+np.where((r>r0)&(r<r1),0,999)+np.abs(r-(r0+r1)/2)*2
        out.append(tuple(P[sc.argmin()]))
    return out
LAYR=dict(s2=(140000,170000),z14=(295000,430000))   # ramps chosen so each detail layer only shows when it covers the whole 9:16 frame (layer_cover.py)
# ---------------------------------------------------------------- ONE continuous camera (R7): zoom-throughs between beats, never static
WIDE=(127.9,36.5,1500)                                        # loop view (frame 0 == last frame)
NAT=(127.75,36.1)
SEOUL40=(126.99,37.55,km(30)); D10=(126.983,37.556,km(10))
_rc=[((RPTS[0][0]+RPTS[-1][0])/2,(RPTS[0][1]+RPTS[-1][1])/2)][0]
CLOSE0=(USER[0]+0.0002,USER[1]+0.0006,km(2.7)); CLOSE1=(_rc[0],_rc[1]+0.0004,km(1.5)); CLOSE2=(_rc[0]-0.0002,_rc[1]+0.0006,km(1.15))   # 610 m route: closest frame ~1.15 km (>1 km, always moving)
KEYS=[(0.0,*WIDE),(1.0,127.85,36.3,3400),(b("L01"),127.85,36.3,4300),(a("L02",0.6),*NAT,5600),(b("L02"),127.8,36.2,7600),
      (b("L03"),127.6,36.3,10500),(b("L04",-0.6),127.4,36.7,8200),
      (a("L05",1.0),127.0,37.545,km(33)),(w("L05",5),126.99,37.555,km(26)),(b("L05",-0.35),126.985,37.56,km(20)),
      (a("L07",1.4),127.7,36.25,7400),(b("L07"),127.55,36.0,6200),(w("L08",5),127.95,36.35,7300),(w("L08",10),127.75,36.2,8600),(b("L08",-0.5),127.6,36.05,10200),
      (w("L09",3),*SEOUL40),(w("L09",8,-0.1),*D10),(b("L09",0.25),*CLOSE0),
      (a("L10",2.5),*CLOSE1),(b("L10"),*CLOSE2),
      (a("L11",1.4),*D10),(w("L11",6,0.2),*SEOUL40),(b("L11"),*NAT,7800),
      (b("L12"),127.85,36.3,4300),(TOT-0.25,*WIDE),(TOT,*WIDE)]
cam=K.KeyCam([dict(t0=0.0,style="sat",keys=KEYS)])
CUTS=[]
ROLL=[(0.0,-10.0),(a("L02",0.6),-4.0),(a("L05",0.5),-1.5),(a("L09",0.6),0.0),(b("L10"),0.0),(b("L11"),-3.0),(b("L12"),-5.0),(TOT-0.25,-10.0),(TOT,-10.0)]
# ---------------------------------------------------------------- actors
A=[]; LBL=dict(tf=K._tf("Roboto",800),track=0.0); SANS=K._tf("Roboto",900)
CYAN=(80,225,255); YEL=(255,214,40); RED=(235,45,50); GRN=(30,170,90); BLUE=(30,110,240)
def cutkw(**kw):
    kw.setdefault("thick",4); kw.setdefault("tex_tint",None); kw.setdefault("edge_w",3.0); kw.setdefault("edge_a",0.95)
    kw.setdefault("tex_fit","stretch"); kw.setdefault("label_tf",K._tf("Roboto",800)); kw.setdefault("label_track",0.0); return kw
def big(t0,t1,txt,pos,sz,col=(255,255,255)):        # R20 heavy white sans number, scale slam
    return GM.BigNum(t0,t1,txt,pos,sz)   # t7: GGT premium number (was YearText)
def prop(t0,t1,name,pos,px,**kw): return K.Icon(t0,t1,("hw:" if name in HW else "hf:")+name,pos,size=px/2,bob=kw.pop("bob",2),**kw)
# B1 hook L01-L02 (R1 R2): moving wide map -> waving Taegukgi cut-out, flag badge with pulse rings, siren prop, neon edge with the rest dimmed
class FadeCut(Cutout):
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0
GCUT=dict(K2.GGT_CUTOUT); GCUT["cloth"]=dict(GCUT["cloth"])
KCUT=FadeCut(-1.0,a("L03",-0.15),KOR,minarea=0.05,tex_tint=(0.86,0.86,0.88),fi=0.3,fo=0.45,**GCUT)
KTEX=skia.Image.fromarray(kflag.for_cutout(KCUT,KOR,M.merc),colorType=skia.kRGBA_8888_ColorType)
KCUT.tex=KTEX; A.append(KCUT)
KCUT2=FadeCut(b("L11",0.1),TOT+1.0,KOR,minarea=0.05,tex_tint=(0.86,0.86,0.88),fi=0.45,fo=0.3,**GCUT); KCUT2.tex=KTEX; A.append(KCUT2)
KL=dict(cap=0.034,tilt=-4.0,arrow=dict(to=(128.1,36.8),off=(0,-6),bend=0.25,w=6,head=24))
A.append(GM.CountryLabel(-1.0,w("L01",3,0.05),"SOUTH KOREA",("scr",0.5,0.2),**KL))
A.append(GM.CountryLabel(TOT-0.62,TOT+1.0,"SOUTH KOREA",("scr",0.5,0.2),**KL))
A.append(Label(0.6,w("L01",8,0.0),"Japan",(133.9,34.9),size=44,**LBL)); A.append(Label(0.75,w("L01",8,0.0),"China",(121.6,37.1),size=46,**LBL))
FLAG=K.flag("Flag_of_South_Korea")
# t7: opening flag badge dropped (the Taegukgi cut-out already says Korea; icon share)
A.append(prop(w("L01",6,-0.1),b("L01",-0.25),"siren",("scr",0.70,0.32),330,sound="popb"))
A.append(Pulse(w("L01",6),a("L02",0.3),SEOUL,col=(255,70,60),maxr=170,speed=1.3))
A.append(prop(w("L02",7,0.1),a("L03",-0.1),"shelter_sign",("scr",0.27,0.225),300,sound="popb"))
# B2 data L03: every real shelter lights up + sans count-up + badge cluster on 4 cities
def cnt(t,t0=a("L03",0.0),d=1.15): u=gt.eo(gt.clamp((t-t0)/d)); return f"{int(round(NSH*u)):,}"
A.append(Dots(a("L03",-0.1),a("L05",0.0),SHLL,col=YEL,r=2.3,reveal=1.0,order="radial",origin=SEOUL,
              alpha=[(a("L04",0.0),1.0),(a("L04",0.3),0.45),(b("L04",-0.2),0.45),(b("L04",0.0),1.0)]))
A.append(big(a("L03",0.1),b("L03",0.1),cnt,("scr",0.5,0.205),200))
# t7: city badge cluster dropped (the lit dots + count-up carry L03)
# B3 negation L04 (R11): bunker + tree props, red prohibited slash over the bunker, rest dimmed
A.append(prop(w("L04",4,-0.2),b("L04"),"bunker",("scr",0.36,0.27),340,bob=0))
A.append(prop(w("L04",6,-0.25),b("L04"),"tree",("scr",0.69,0.255),300,bob=0))
A.append(K2.NoSign(w("L04",4,0.12),b("L04"),("scr",0.36,0.27),size=360))
# B4 Seoul L05: zoom-through to Seoul; per category a 3D prop + white-disc badges on real shelters of that category
CATS=[(a("L05",0.0),w("L05",3,-0.1),CAT==0,"apartment",(255,140,40),(-5,95,185)),(w("L05",3,-0.1),w("L05",6,-0.1),CAT==2,"subway_entrance",(40,130,240),(20,130,175)),
      (w("L05",6,-0.1),b("L05",0.0),CAT==1,"underground_parking",(225,60,150),(-15,60,160))]
A.append(Dots(a("L05",0.0),a("L07",0.3),SHLL,col=YEL,r=2.2,reveal=0.01,order=None,hl=[(x0,x1,m) for x0,x1,m,*_ in CATS],hl_col=YEL,base_dim=0.25))
for x0,x1,m,ic,col,ang in CATS:
    A.append(prop(x0+0.02,x1,ic,("scr",0.5,0.205),320 if ic!="apartment" else 300,sound="popb"))
# B5 'government sites only' L07: pull back, Korea goes grey (neon edge grey), government badge + magnifier prop
A.append(K2.NeonTerr(a("L07",0.0),w("L08",5,0.05),KOR,col=(200,200,206)))
A.append(Dots(a("L07",0.0),w("L08",5,0.05),SHLL,col=(170,170,176),r=2.2,reveal=0.01,order=None,alpha=0.7))
# t7: L07 magnifier dropped (search icon kept for L09 only; icon share)
A.append(K2.Pill(w("L07",7,-0.15),b("L07",0.1),"Government sites",("scr",0.5,0.40),bg=(235,235,240),size=40))   # t7: ambiguous gov glyph -> label
# B6 date + apps L08: 'JUNE 30' pill, '2023' count-up, flag wipe + neon edge, phone hero prop with N / K / T badges
A.append(GM.BigNum(w("L08",2,-0.05),w("L08",6,-0.1),"June 30",("scr",0.5,0.145),120))
def yr(t,t0=w("L08",4,-0.1),d=0.6): u=gt.eo(gt.clamp((t-t0)/d)); return str(2013+int(round(10*u)))
A.append(big(w("L08",4,-0.1),w("L08",6,-0.1),yr,("scr",0.5,0.245),210))
A.append(K.Terr(w("L08",5,0.0),b("L08",0.2),KOR,tex=KTEX,ow=2.4,appear="wipe",dur=0.45,fill_from=(0.25,0.15),minarea=0.05))
A.append(K2.NeonTerr(w("L08",5,0.0),a("L09",0.6),KOR,col=CYAN))
A.append(prop(w("L08",6,0.15),b("L08",0.1),"phone_pin",("scr",0.37,0.27),500,sound="popb"))
for L,(col,fg,ti) in zip("NKT",(((3,199,90),(255,255,255),10),((254,229,0),(40,30,20),11),((60,90,250),(255,255,255),14))):
    A.append(K2.Badge(w("L08",ti,-0.08),b("L08",0.1),("scr",0.70,{"N":0.165,"K":0.255,"T":0.345}[L]),glyph=L,col=fg,disc=col,size=130,tail=False,sound="popb"))
# B7 search L09: zoom-through Seoul 40 km -> 10 km (held S2) -> push to the close zoom; user badge, magnifier, nearest shelter pops
A.append(Dots(a("L09",0.0),a("L11",1.0),SHLL,col=YEL,r=2.4,reveal=0.01,order=None,alpha=[(a("L09",0.0),0.9),(b("L09",-0.3),0.9),(b("L09",0.4),0.35),(b("L10"),0.35),(a("L11",0.8),0.9)]))
A.append(GM.CountryLabel(w("L09",1,0.0),w("L09",8,-0.2),"You",USER,cap=0.024,tilt=-3.0,stagger=0.03,off=(0,-90),word=("L09",1),beat_end=b("L09")))
A.append(Ring(w("L09",3,0.0),w("L09",8,0.0),USER,col=BLUE,maxr=200,period=0.9,n=2,width=5))
A.append(prop(w("L09",3,-0.15),w("L09",8,-0.1),"magnifier",("scr",0.5,0.215),280,sound="whoosh"))
A.append(K2.Badge(w("L09",8,-0.05),a("L10",0.4),NEAR,glyph="shelter",col=GRN,size=116,sound="ding"))
A.append(K.OpenRing(w("L09",8,0.1),a("L10",0.3),NEAR,r=80,col=YEL,w=7))
_circ=[[(NEAR[0]+0.00028*math.cos(q_),NEAR[1]+0.00022*math.sin(q_)) for q_ in np.linspace(0,2*math.pi,40)]]
A.append(FX.HeroFocus(w("L09",6,-0.1),a("L10",0.6),_circ,dim=0.25,ring=True,closed=True,tag="near"))
# B8 close zoom L10 (R9 R12, ZOOM.md): satellite darkened 42 %, white OSM roads, thick glowing route with a walking avatar, measures
A.append(SatDim(b("L09",-0.7),a("L11",1.0),[(b("L09",-0.7),0.0),(b("L09",0.3),0.12),(b("L10"),0.12),(a("L11",0.9),0.0)]))
A.append(K2.StreetLines(b("L09",-0.6),a("L11",0.9),f"{EPD}/data/osm_wide.osm",alpha=[(b("L09",-0.6),0.0),(b("L09",0.3),0.9),(b("L10"),0.9),(a("L11",0.8),0.0)]))
A.append(K2.GlowRoute(a("L10",0.3),a("L11",0.7),RPTS,dur=3.8,col=YEL,w=12,glow=36,avatar=icons_hf.img(icons_hf.web_path("person_walking") if "person_walking" in HW else "person_walking"),avatar_size=78))
def mcount(t,t0=w("L10",5,-0.1),d=0.8): u=gt.eo(gt.clamp((t-t0)/d)); return f"{int(round(RLEN_R*u))} m"
A.append(big(w("L10",5,-0.1),w("L10",10,0.0),mcount,("scr",0.5,0.205),180))
A.append(big(w("L10",11,-0.1),b("L10",0.1),f"{WALK} MIN",("scr",0.5,0.215),150))
_mid=RPTS[len(RPTS)//2]
A.append(K2.Pill(w("L10",7,0.0),a("L11",0.6),f"{RLEN_R} m · {WALK} min",("scr",0.5,0.60),bg=YEL,size=40))
# B9 pull-back L11: every shelter glows again, siren prop; neon Korea edge returns for the payoff
A.append(prop(w("L11",3,-0.1),b("L11",0.1),"siren",("scr",0.5,0.205),320))
A.append(Dots(a("L11",1.0),TOT-0.55,SHLL,col=YEL,r=2.6,reveal=0.6,order="radial",origin=USER))
A.append(Pulse(a("L11",1.0),b("L11"),SEOUL,col=YEL,maxr=200,speed=1.0))
A.append(K2.NeonTerr(w("L11",5,0.0),b("L11",0.2),KOR,col=YEL))
# B10 'think fast' L12 + slow drift back to the opening view (loop)
A+=[K2.FlagBadge(w("L12",1,-0.1),TOT-0.6,("scr",0.5,0.205),FLAG,size=140,crop=(0.5,0.5,0.95),ring_col=(255,90,80),maxr=1.9,period=0.9),
    Pulse(w("L12",1,0.0),TOT-0.6,SEOUL,col=(255,70,60),maxr=170,speed=1.3)]
# ---------------------------------------------------------------- QC size refs (R16: props 250-350 px, hero 450-600 px; visible bbox ~0.9x the PNG box)
for x in A:
    if type(x).__name__=="Icon" and x.name[:3] in ("hf:","hw:"):
        im=icons_hf.img(icons_hf.web_path(x.name[3:]) if x.name[:3]=="hw:" else x.name[3:]); tall=im.height()>=im.width()
        x.ref_min=dict(dim="h" if tall else "w",px=int(x.size*2*0.80))   # longest visible side >= 80 % of the requested prop size
# ---- plan semantics for preflight (playbook L)
DECL=[("Icon:hw:siren","prop","the siren itself is the literal hook ('if a siren went off')"),("Icon:hw:shelter_sign","prop","official civil-defence shelter sign = 'the answer under your feet'"),
      ("Icon:hw:bunker","prop","literal 'bunkers', negated by the no-sign"),("Icon:hf:tree","prop","literal 'in the woods'"),("NoSign","badge","'not bunkers' negation over the bunker"),
      ("Icon:hw:apartment","prop","shelter category: apartment basements"),("Icon:hw:subway_entrance","prop","shelter category: subway stations"),
      ("Icon:hf:underground_parking","prop","shelter category: underground malls/parking"),("Icon:hf:magnifier","prop","'find them / search' action"),
      ("Icon:hf:phone_pin","prop","map apps on a phone (Naver, Kakao Map, T map)","rule L3: app = phone object; the pin is part of the app screen"),
      ("Icon:hw:timer","prop","'an eight-minute walk' duration"),("FlagBadge","badge","Korean flag = country identity"),
      ("Badge","badge","real shelters / app markers: white discs with a glyph or app letter"),("BigNum","number","numbers and dates as big text"),
      ("CountryLabel","label","country / city / 'You' labels on their word")]
FOCUS={"L01":"Icon:hw:siren","L02":"Icon:hw:shelter_sign","L03":"BigNum:<function cnt","L04":"Icon:hw:bunker","L05":"Icon:hw:apartment",
       "L07":"Pill:Government","L08":"Icon:hf:phone_pin","L09":"HeroFocus&#near","L10":"GlowRoute","L11":"Icon:hw:siren","L12":"FlagBadge"}
HERO=dict(words=r"\bnearest\b",actor="HeroFocus",exempt=())
CAPS={"L01":["Where would you run","if a siren","went off","right now?"],"L02":["In South Korea","the answer is","right under your feet"],
      "L03":["About 17,000","civil-defense","shelters"],"L04":["And no","they're not bunkers","in the woods"],
      "L05":["They're apartment","basements","subway stations","and underground malls"],"L07":["For years","you could only","find them","on government sites"],
      "L08":["Then","on June 30","2023","they went live","on Naver","Kakao Map","and T map"],"L09":["Now","you just search","and the nearest shelter","pops up"],
      "L10":["From this corner","in Seoul","it's about","600 metres","An 8-minute walk"],"L11":["So","if a siren","ever sounds","you'll know","where to go"],
      "L12":["Now...","think fast"]}
gt.cap_chunks=lambda caps,maxw=5: caps
LAYERS=[("world4",0,0,0),("asia6",500,1100,0.04),("kor9",2100,4700,0.05),("seoul_s2_12",LAYR["s2"][0],LAYR["s2"][1],0.05),("seoul14",LAYR["z14"][0],LAYR["z14"][1],0.04)]
COVER_OK={"asia6":"opening/loop wide view: frame top/bottom over BMNG world4 with the same preclean grade (feathered 0.04), checked on stills",
          "kor9":"national zoom: frame edges fall on asia6 (same BMNG source, feathered 0.05); edges are sea / far land, checked on stills",
          "seoul_s2_12":"<=10 frames, bottom edge only, during the zoom-through; feathered 0.05 onto kor9",
          "seoul14":"<=5 frames, bottom edge only, during the zoom-through; feathered 0.04 onto S2"}
ep=K.GlobeEpisode("korea-shelters",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-b.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=11,beat_snap=False),
    extra_sfx=[(0.05,"whooshL",-2),(w("L01",6,0.0),"siren",-4),(w("L02",7,0.1),"thud",-2)]
              +[(a("L03",0.05)+0.12*i,"tick",-6) for i in range(9)]+[(a("L03",1.2),"ding",-3),(w("L04",4,0.12),"stamp",-3)]
              +[(t,"whoosh",-4) for t in (a("L05",0.0),a("L07",0.2),a("L09",0.2),b("L09",-0.5),a("L11",0.2))]
              +[(w("L08",5,0.0),"sweep",-4)]+[(w("L08",i),"click",-4) for i in (10,11,14)]+[(w("L12",1,0.0),"siren",-5),(TOT-1.2,"whooshL",-4)],
    flashes=[],transitions=[],vign=0.25,auto_flash=False,build_dir="build_ggt",roll=ROLL,**TLK)
# thumbnail plan (preflight "thumb"; built by geo_template/thumbs, no video re-render)
THUMB=dict(text=["17,000","SHELTERS"],hero="Dots (all shelters) + white KOR outline",t=7.5,view=(127.85,37.25,600),label="South Korea")
if __name__=="__main__": run(ep)
