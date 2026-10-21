"""korea-shelters — GGT build (2026-10-21): the GeoGlobeTales look matched in research1021/replica (tilted flat satellite map with roll,
fitted ggt2 LUT grade + destreak preclean, floating flag cut-out, wipe-reveal flag fill, Playfair Display SC map lettering on the
parchment beat, illustrated props at replica sizes, big serif numbers, GGT captions) + FlipCut data: every civil-defence shelter in the
official safekorea 2017 snapshot (17,103), the real OSM walk to the nearest shelter, sharp vector street close-up.
Voice: Supertonic M1, ONE continuous read at 0.97x (tts_cont/take_0.97_1.wav), split at mid-pauses into tts/<L>_c.wav (gaps 0)."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import gt, ggt_kit as K, props as PR, skia, kflag
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json")
gt.M.set_grade("ggt2")
if os.environ.get("KPRECLEAN","1")!="0":   # destreak (replica pass 9) + pass 10 seam-free land (NASA Blue Marble NG, public domain) on layers z<=9
    _pc=dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85)
    if os.environ.get("KLAND","bmng")=="bmng": _pc.update(land_src="bmng",land_match=float(os.environ.get("KLMATCH","1.0")),land_detail=float(os.environ.get("KLDETAIL","1.0")))
    if os.environ.get("KLLAYERS","all")!="all": _pc.update(land_layers=os.environ["KLLAYERS"])
    gt.M.set_preclean(_pc)
from gt import M,Cutout,Label,Pulse,Glow,run,W,H
from clean import Dots,Ring,Marker,Streets,Route
from epkit import Timeline
K.set_captions("ggt",size=46)
_GF="/usr/share/fonts/truetype/sand-box/google/Playfair Display SC/"
K.set_serif(_GF+"PlayfairDisplaySC-Bold.ttf",0.66,_GF+"PlayfairDisplaySC-Regular.ttf",0.74)
for n in ("Dots","Marker","Ring","Streets","Route"): K.ROLL_SHAPES.add(n)          # geo-projected actors ride the rotated map card
# ---------------------------------------------------------------- timing (continuous take, no inserted gaps)
TLK=dict(gaps={},default_gap=0.0,head=0.0,tail=0.45)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
# ---------------------------------------------------------------- data (official): safekorea civil-defence shelters, 2017-10 snapshot
SH=np.load(f"{EPD}/data/shelters_2017.npy"); SHLL=SH[:,:2]; CAT=SH[:,2].astype(int)   # 0 apartment, 1 building basement, 2 subway, 3 other
NSH=len(SHLL)
USER=(126.983,37.5546); SEOUL=(126.978,37.566)
_d=np.hypot((SHLL[:,0]-USER[0])*111320*math.cos(math.radians(USER[1])),(SHLL[:,1]-USER[1])*111320); NEAR=tuple(SHLL[_d.argmin()])
STR=Streets(0,0,f"{EPD}/data/osm_user.osm"); RPTS,RLEN=STR.route(USER,NEAR); WALK=max(1,round(RLEN/80)); RLEN_R=int(round(RLEN/10)*10)
_rx=[p[0] for p in RPTS]; _ry=[p[1] for p in RPTS]; _cx,_cy=(min(_rx)+max(_rx))/2,(min(_ry)+max(_ry))/2
_wm=(max(_rx)-min(_rx))*88000; _hm=(max(_ry)-min(_ry))*111000; _s=min(W*0.62/_wm,H*0.30/_hm)*5051000
STREET=(_cx,_cy-0.0004,_s*0.85)
KOR=M.BYISO["KOR"]["rings"]
F=lambda n:K.flag(n)
# ---------------------------------------------------------------- props as GGT icons (size = on-screen width px; replica props 190-300 px)
def _prop(fn,yb=0.45,hk=0.5,**pk):
    def ic(cv,r,t,al,**kw): getattr(PR,fn)(cv,0,r*yb,r*hk,t,al,**{**pk,**kw})
    return ic
def ic_bag(cv,r,t,al):
    s=r*0.5; p=PR.rrect(-s*0.8,-s*0.55,s*0.8,s*0.95,s*0.12); PR.contact(cv,0,s*0.95,s*0.8,al); PR.body(cv,p,(232,70,90),al,r=s)
    h=skia.Path(); h.moveTo(-s*0.38,-s*0.5); h.cubicTo(-s*0.38,-s*1.15,s*0.38,-s*1.15,s*0.38,-s*0.5); cv.drawPath(h,PR.P(PR.INK,al,stroke=s*0.13))
def ic_phone(cv,r,t,al,t_tiles=(0.3,0.6,0.9)):
    def scr(c,sw,sh):
        c.drawRect(skia.Rect(0,0,sw,sh),PR.P((226,236,224),al))
        for i in range(6): c.drawLine(0,sh*(0.18+0.15*i),sw,sh*(0.1+0.17*i),PR.P((255,255,255),al,stroke=sw*0.05))
        for j,(tt,col,fg,L) in enumerate(zip(t_tiles,((3,199,90),(254,229,0),(60,90,250)),((255,255,255),(40,30,20),(255,255,255)),"NKT")):
            k=gt.clamp(gt.spring(t-tt,k=16,z=0.5),0,1.2) if t>=tt else 0
            if k<=0: continue
            x=sw*0.5; y=sh*(0.24+0.27*j); z=sw*0.30*k
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(x-z,y-z,x+z,y+z),z*0.28,z*0.28),PR.P(col,al))
            f=skia.Font(K._tf("Roboto",900),z*1.2); tw=f.measureText(L); c.drawString(L,x-tw/2,y+z*0.43,f,PR.P(fg,al))
    PR.phone(cv,0,0,r*0.5,t,al,screen=scr)
K.ICONS.update(siren=_prop("siren",0.42,0.36),shelter=_prop("shelter",0.6,0.42),bunker=_prop("bunker",0.15,0.42),tree=_prop("tree",0.6,0.35),
               tower=_prop("tower",1.0,0.55),train=_prop("train",0.15,0.30),window=_prop("window",0.0,0.45),calendar=_prop("calendar",0.0,0.45),
               clock=_prop("clockp",0.0,0.48),magnifier=_prop("magnifier",-0.1,0.40),pin=_prop("mappin",0.62,0.21,icon="shelter"),
               xmark=_prop("xmark",0.0,0.5),bag=ic_bag,phone=ic_phone)
# ---------------------------------------------------------------- camera: hard-cut shots (GGT) + roll on the wide satellite shots
WIDE=(127.9,36.5,1500)          # loop view: East Asia, Korea centred (frame 0 == last frame)
NAT=(127.75,36.05,6400)
CITY=(126.985,37.548,42000)
PARCH=(128.6,36.3,3900)
SHOTS=[dict(t0=0.0,style="sat",keys=[(0.0,*WIDE),(1.0,127.85,36.3,3500),(b("L01",0.0),127.85,36.3,3900),(a("L02",0.5),*NAT[:2],5600),(b("L02"),*NAT[:2],6000)]),
       dict(t0=a("L03",-0.03),style="sat",keys=[(a("L03",-0.03),*NAT),(b("L04"),NAT[0],NAT[1],7000)]),
       dict(t0=a("L05",-0.03),style="sat",keys=[(a("L05",-0.03),126.99,37.548,30000),(w("L05",3),*CITY),(b("L05"),CITY[0],CITY[1],52000)]),
       dict(t0=a("L07",-0.03),style="ggt",keys=[(a("L07",-0.03),*PARCH),(b("L08"),PARCH[0],PARCH[1],4300)]),
       dict(t0=a("L09",-0.03),style="sat",keys=[(a("L09",-0.03),STREET[0],STREET[1],STREET[2]*0.8),(a("L10"),*STREET),(b("L10"),STREET[0],STREET[1],STREET[2]*1.04)]),
       dict(t0=a("L11",-0.03),style="sat",keys=[(a("L11",-0.03),126.985,37.55,60000),(a("L11",1.2),*NAT[:2],7000),(b("L11"),*NAT[:2],6600)]),
       dict(t0=a("L12",-0.03),style="sat",keys=[(a("L12",-0.03),127.5,36.2,2600),(TOT-0.5,*WIDE),(TOT,*WIDE)])]
CUTS=[sh["t0"] for sh in SHOTS[1:]]
cam=K.KeyCam(SHOTS)
ROLL=[(0.0,-10.0),(a("L02",0.6),-4.0),(CUTS[0]-0.01,-4.0),(CUTS[0],0.0),(CUTS[-1]-0.01,0.0),(CUTS[-1],-4.0),(TOT-0.5,-10.0),(TOT,-10.0)]
# ---------------------------------------------------------------- actors
A=[]
LBL=dict(tf=K._tf("Roboto",800),track=0.0)
def cutkw(**kw):
    kw.setdefault("thick",4); kw.setdefault("tex_tint",(0.87,0.84,0.72,0.15)); kw.setdefault("edge_w",3.0); kw.setdefault("edge_a",0.8)
    kw.setdefault("tex_fit","stretch"); kw.setdefault("label_tf",K._tf("Roboto",800)); kw.setdefault("label_track",0.0); return kw
# S1 hook (L01-L02): floating flag of South Korea over the wide map, siren, then the flag drops onto the map: 'under your feet'
KLIFT=float(os.environ.get("KLIFT","0"))      # 0: the flag's top face sits exactly on the Natural Earth 10m coastline (verified in qc/align_*.json)
KCUT=Cutout(0.25,CUTS[0],KOR,label=("South Korea",44),label_late=True,label_dxy=(250,-15),label_leader=(0.72,0.18),minarea=0.05,
            **cutkw(lift=KLIFT,thick=7,tex_tint=None,edge_w=3.0,edge_a=0.95,cloth=dict(amp=0.012,lam=0.5,freq=0.33,shade=0.21),scale=[(0.25,1.0),(w("L02",7,-0.1),1.0),(w("L02",7,0.05),1.06),(w("L02",7,0.3),1.0)]))
KTEX=skia.Image.fromarray(kflag.for_cutout(KCUT,KOR,M.merc),colorType=skia.kRGBA_8888_ColorType)   # readable Taegukgi laid out on the land mass
KCUT.tex=KTEX if os.environ.get("KFLAGTEX","1")!="0" else F("Flag_of_South_Korea"); KCUT.side=(110,110,118)
A.append(KCUT)
A.append(Label(0.6,b("L01",-0.15),"Japan",(133.9,34.9),size=44,**LBL)); A.append(Label(0.75,b("L01",-0.15),"China",(121.6,37.1),size=46,**LBL))
A.append(K.Icon(w("L01",6,-0.1),b("L01",0.2),"siren",("scr",0.66,0.20),size=320,sound="popb",bob=0))
A.append(K.FlagChar(0.9,b("L01",0.2),"Flag_of_South_Korea",("scr",0.27,0.205),size=260,face="eyes",arms=True,sound="boop"))   # GGT flag character reacting to the siren
A.append(Pulse(w("L01",6),a("L02",0.3),SEOUL,col=(255,70,60),maxr=170,speed=1.3))
A.append(K.Icon(w("L02",7,0.15),CUTS[0],"shelter",("scr",0.25,0.36),size=240,sound="popb",bob=0))
# S2 data (L03-L04): every real shelter lights up from Seoul + big count-up
def cnt(t,t0=a("L03",0.0),d=1.15): u=gt.eo(gt.clamp((t-t0)/d)); return f"{int(round(NSH*u)):,}"
A.append(Dots(a("L03",-0.03),CUTS[1],SHLL,col=(255,214,60),r=2.3,reveal=1.0,order="radial",origin=SEOUL,
              alpha=[(a("L04",0.0),1.0),(a("L04",0.3),0.45),(b("L04",-0.2),0.45),(b("L04",0.0),1.0)]))
A.append(K.YearText(a("L03",0.0),b("L03",0.15),cnt,("scr",0.5,0.205),[(a("L03",0.0),250),(b("L03",0.15),268)],col=(255,255,255),shadow=0.6,bold=0.02))
A.append(K.Dim(a("L04",0.0),b("L04",0.0),0.45))
A.append(K.Icon(w("L04",4,-0.15),b("L04"),"bunker",("scr",0.36,0.25),size=250,sound="popb",bob=0))
A.append(K.Icon(w("L04",6,-0.25),b("L04"),"tree",("scr",0.66,0.235),size=300,sound="popb",bob=0))
A.append(K.Icon(w("L04",1,0.0),b("L04"),"xmark",("scr",0.5,0.235),size=240,sound=None,bob=0))
A.append(K.GStamp(w("L04",4,0.05),b("L04"),"NOPE",pos=("scr",0.5,0.43),size=150,rot=-9,big0=1.6,dur=0.22))
# S3 Seoul (L05): category highlight + one prop each
CATS=[(a("L05",0.0),w("L05",3,-0.1),CAT==0,"tower",(120,220,255)),(w("L05",3,-0.1),w("L05",6,-0.1),CAT==2,"train",(120,220,255)),(w("L05",6,-0.1),b("L05",0.0),CAT==1,"bag",(120,220,255))]
A.append(Dots(CUTS[1],CUTS[2],SHLL,col=(255,214,60),r=2.0,reveal=0.01,order=None,hl=[(x0,x1,m) for x0,x1,m,_,_ in CATS],hl_col=(255,214,60),base_dim=0.25))
for x0,x1,m,ic,_ in CATS: A.append(K.Icon(x0+0.02,x1,ic,("scr",0.5,0.215),size=230 if ic!="tower" else 200,sound="popb",bob=0))
# S4 parchment (L07-L08): grey 'government sites only' -> flag wipe on 30 June 2023, three map apps on a phone
A.append(K.Terr(CUTS[2],w("L08",5,0.1),KOR,col=(150,146,138),ow=2.4))
A.append(K.Terr(w("L08",5,0.0),CUTS[3],KOR,tex=KTEX,ow=2.4,appear="wipe",dur=0.45,fill_from=(0.25,0.15),minarea=0.05))
A.append(K.SerifText(CUTS[2]+0.15,CUTS[3],"SOUTH KOREA",(124.3,36.9),size=58,rot=-4))
A.append(K.SerifText(CUTS[2]+0.25,CUTS[3],"JAPAN",(133.6,34.9),size=54,rot=8))
A.append(K.Icon(w("L07",8,-0.25),w("L08",2,-0.2),"window",("scr",0.5,0.235),size=300,sound="popb",bob=0,ikw=dict(grey=0.6)))
A.append(K.Icon(w("L08",2,-0.1),w("L08",4,-0.3),"calendar",("scr",0.5,0.225),size=220,sound="popb",bob=0,ikw=dict(month="JUN",day="30",year="2023")))
A.append(K.YearText(w("L08",4,-0.05),w("L08",7,-0.05),"2023",[(w("L08",4,-0.05),"scr",0.5,0.22),(w("L08",7,-0.05),"scr",0.5,0.22)],[(w("L08",4,-0.05),330),(w("L08",7,-0.05),300)],bold=0.022))   # GGT big year reveal (replica '1493')
_pt0=w("L08",7,0.0); A.append(K.Icon(_pt0,CUTS[3],"phone",("scr",0.5,0.255),size=300,sound="popb",bob=0,ikw=dict(t_tiles=(w("L08",10)-_pt0,w("L08",11)-_pt0,w("L08",14)-_pt0))))
# S5 street (L09-L10): sharp OSM vector streets, search -> nearest real shelter, the walk
STR.t0r,STR.t1r=CUTS[3],CUTS[4]; STR.kw["alpha"]=None; STR.alpha=[(CUTS[3],1.0),(CUTS[4],1.0)]
A+=[STR,Dots(CUTS[3],CUTS[4],SHLL,col=(150,156,166),alpha=0.9,r=7.0,reveal=0.01,order=None),
    Marker(a("L09",0.15),CUTS[4],USER,col=(30,110,240),r=20),
    K.Icon(w("L09",3,-0.2),w("L09",8,0.1),"magnifier",("scr",0.5,0.215),size=210,sound="whoosh",bob=0),
    Ring(w("L09",3,0.0),w("L09",8,0.0),USER,col=(30,110,240),maxr=240,period=0.9,n=2,width=5),
    K.Icon(w("L09",8,-0.05),CUTS[4],"pin",NEAR,size=110,sound="ding",bob=0),
    K.OpenRing(w("L09",8,0.1),a("L10",0.6),NEAR,r=95,col=(255,232,40),w=8),
    Route(a("L10",0.1),CUTS[4],RPTS,dur=0.9,col=(30,110,240),w=14,label=f"{RLEN_R} m",label_t=w("L10",7,0.0)),
    K.Icon(w("L10",11,-0.2),CUTS[4],"clock",("scr",0.33,0.215),size=200,sound="tick",bob=0,ikw=dict(turns=0.0)),
    K.YearText(w("L10",11,-0.1),CUTS[4],f"{WALK} MIN",("scr",0.64,0.215),130,col=(24,30,44),bold=0.02)]
# S6 national pull-back (L11): every shelter glows, pulses
A+=[Dots(CUTS[4],CUTS[5],SHLL,col=(255,214,60),r=2.6,reveal=0.6,order="radial",origin=USER,alpha=[(CUTS[4],1.0),(b("L11",-0.2),1.0)]),
    Pulse(a("L11",0.9),CUTS[5],SEOUL,col=(255,214,60),maxr=200,speed=1.0)]
# S7 loop (L12): back to the opening view; siren flash for 'think fast', everything gone in the last 0.5 s
A+=[K.Icon(w("L12",1,-0.1),TOT-0.55,"siren",("scr",0.5,0.20),size=320,sound="popb",bob=0),
    Pulse(w("L12",1,0.0),TOT-0.55,SEOUL,col=(255,70,60),maxr=170,speed=1.3)]
# ---------------------------------------------------------------- QC size refs (replica-measured: labels 38-46 px tall, props 190-300 px wide, big numbers ~226 px)
REFS={"siren":("w",190),"shelter":("w",150),"bunker":("w",190),"tree":("w",120),"xmark":("w",150),"tower":("w",120),"train":("w",190),"bag":("w",150),
      "window":("w",190),"calendar":("w",150),"phone":("w",150),"magnifier":("w",120),"clock":("w",120)}
for x in A:
    n=type(x).__name__
    if n=="Icon" and x.name in REFS: x.ref_min=dict(dim=REFS[x.name][0],px=REFS[x.name][1])
# ---------------------------------------------------------------- captions (GGT: 2-4 word chunks)
CAPS={"L01":["Where would you run","if a siren","went off","right now?"],"L02":["In South Korea","the answer is","right under your feet"],
      "L03":["About 17,000","civil-defense","shelters"],"L04":["And no","they're not bunkers","in the woods"],
      "L05":["They're apartment","basements","subway stations","and underground malls"],"L07":["For years","you could only","find them","on government sites"],
      "L08":["Then","on June 30","2023","they went live","on Naver","Kakao Map","and T map"],"L09":["Now","you just search","and the nearest shelter","pops up"],
      "L10":["From this corner","in Seoul","it's about","600 metres","An 8-minute walk"],"L11":["So","if a siren","ever sounds","you'll know","where to go"],
      "L12":["Now...","think fast"]}
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("korea-shelters",HERE,[("world4",0,0,0),("asia6",500,1100,0.04),("kor9",2100,4700,0.05),("seoul_s2_12",17000,38000,0.05),("seoul14",60000,150000,0.04)],cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/lib3/curious-kitten.mp3",start=54.0,tempo=0.9665,db=-15,duck=-4,mixer="v2",seed=11,beat_snap=False),
    extra_sfx=[(0.05,"whooshL",-2),(w("L01",6,0.0),"siren",-4),(w("L02",7,0.15),"thud",-2)]+[(c,"whoosh",-3) for c in CUTS]
              +[(a("L03",0.05)+0.12*i,"tick",-6) for i in range(9)]+[(a("L03",1.2),"ding",-3)]+[(w("L08",5,0.0),"sweep",-4)]
              +[(w("L08",i),"click",-4) for i in (10,11,14)]+[(w("L12",1,0.0),"siren",-5),(TOT-0.6,"whooshL",-4)],
    flashes=[(c,0.12) for c in CUTS if c!=CUTS[2]],transitions=[(CUTS[2],"flip",0.45)],vign=0.25,auto_flash=False,build_dir="build_ggt",roll=ROLL,**TLK)
K.clip_to_shots(A,cam)
if __name__=="__main__": run(ep)
