"""korea-shelters — FlipCut Clean v2 ('개선해'): clean spec kept, plus ONE bold hero per beat and varied framing.
Styles: (1) graded satellite + extruded colour slab of Korea + one-colour real-data dots, (2) clean vector street map (OSM) for the search beat,
(3) fixed title slot / badges / captions overlay.  ep_clean.py (clean1) and ep_gt.py (p3) are kept unchanged."""
import sys,math; sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
from gt import *
from clean import *
M.set_grade("clean2"); M.CAP_STYLE="clean"
EP="/workspace/next6/eng_test/country/korea-shelters"
SEOUL=(126.978,37.566)
# REAL DATA: every civil-defense shelter in the official safekorea dataset (2017-10 snapshot, mirrored at github.com/vuski/civilDefenseShelter)
SH=np.load(f"{EP}/data/shelters_2017.npy"); SHLL=SH[:,:2]; CAT=SH[:,2].astype(int)     # 0 apartment, 1 building basement, 2 subway, 3 other
USER=(126.983,37.5546)                                                                    # a street point in central Seoul
_d=np.hypot((SHLL[:,0]-USER[0])*111320*math.cos(math.radians(USER[1])),(SHLL[:,1]-USER[1])*111320); NEAR=tuple(SHLL[_d.argmin()]); NEAR_M=int(round(_d.min()/10)*10)
STR=Streets(None,None,f"{EP}/data/osm_user.osm")                                         # OpenStreetMap extract (ODbL) around USER
RPTS,RLEN=STR.route(USER,NEAR); WALK=max(1,round(RLEN/80))                               # shortest walkable path, 80 m/min
NAVY=(19,40,74); FLAGW=(246,246,242); GREY=(128,136,144); TBLUE=(0,71,160)
NAT=(127.72,35.62,7000); NAT2=(127.95,36.0,8200)
CITY=(126.99,37.545,40000)
CAT_V=[(126.99,37.545,44000),(126.985,37.55,72000),(126.985,37.555,118000)]
APP=(127.02,37.53,24000)
_rx=[p[0] for p in RPTS]; _ry=[p[1] for p in RPTS]
_cx,_cy=(min(_rx)+max(_rx))/2,(min(_ry)+max(_ry))/2
_wm=(max(_rx)-min(_rx))*88000; _hm=(max(_ry)-min(_ry))*111000
_s=min(W*0.62/_wm, H*0.36/_hm)*5051000                                                     # fit the route between title and caption
STREET=(_cx,_cy+0.0006,_s*0.85)
A=[EdgeLift(-1,tot(1),amount=0.13)]
# ---- hook / loop seam: frame 0 = wide map + white outline; flag slab seed-fills from Seoul, taegeuk pops, siren ring
SLAB=Slab(-0.5,tot(0.5),"KOR",seed=SEOUL,thick=16,
          col=[(0,FLAGW),(word("L02",5,-0.05),FLAGW),(word("L02",5,0.30),NAVY),(at("L04",-0.4),NAVY),(at("L07",-0.3),NAVY),(at("L07",0.2),GREY),(word("L08",2,0.6),GREY),(word("L08",2,0.7),TBLUE),(at("L12",0.0),TBLUE)],
          col2=TBLUE,flip=[(word("L08",2,-0.05),0.0),(word("L08",2,0.55),1.0),(word("L08",2,0.71),0.0)],flip_seed=SEOUL,
          fill=[(0.30,0.0),(0.95,1.0)],
          fill_a=[(0,1.0),(at("L04",-0.45),1.0),(at("L04",-0.15),0.0),(at("L07",0.15),0.0),(at("L07",0.5),1.0),(at("L09",-0.3),1.0),(at("L09",0.0),0.0),(at("L12",0.25),0.0),(at("L12",0.6),1.0),(tot(-1.1),1.0),(tot(-0.5),0.0)],
          lift=[(0,0),(1.0,0),(1.25,14),(word("L02",5,0.0),14),(word("L02",5,0.35),6)],
          emblem_t=1.0,emblem_out=word("L02",5,-0.05),emblem_r=0.20,center=(127.92,36.32),z=5)
A+=[SLAB,Ring(1.25,end("L01",0.25),SEOUL,col=RED,maxr=230,period=0.9,n=2),
    TitleSlot(1.30,end("L02",-0.1),"SOUTH KOREA",l2="UNDER YOUR FEET",l2_t=word("L02",5),s1=96,s2=84)]
# ---- L02 under your feet (slab turns navy, every real shelter lights up) -> L03 big count-up
def cnt(t,a):
    u=eoc((t-a)/1.0); return "~"+f"{int(round(17000*u/100)*100):,}"
A+=[Dots(word("L02",5,0.05),at("L04",-0.3),SHLL,col=LIME,r=2.2,reveal=0.9,order="radial",origin=SEOUL,z=7),
    TitleSlot(at("L03",-0.05),at("L04",-0.4),lambda t:cnt(t,T(at("L03",0.0),EPI_TL[0])),l2="SHELTERS",l2_t=word("L03",3),s1=190,s2=84,sound=None,sound2="tick")]
# ---- L04 not bunkers: city, huge struck word
A+=[Dots(at("L04",-0.3),end("L05",0.1),SHLL,col=LIME,r=2.4,reveal=0.01,order=None,
         hl=[(at("L05",-0.05),word("L05",2,-0.1),CAT==0),(word("L05",2,-0.1),word("L05",4,-0.1),CAT==2),(word("L05",4,-0.1),end("L05",0.1),CAT==1)],base_dim=0.22,z=7),
    TitleSlot(at("L04",0.1),at("L05",-0.15),"BUNKERS?",strike=word("L04",1,0.05),s1=150)]
# ---- L05 categories: one colour + one icon each, camera steps closer each time
CC=[(LIME,"apartment","APARTMENT","BASEMENTS",at("L05",0.0),word("L05",2,-0.2)),(BLUE,"subway","SUBWAY","STATIONS",word("L05",2,-0.05),word("L05",4,-0.2)),(RED,"mall","UNDERGROUND","MALLS",word("L05",4,-0.05),end("L05",0.0))]
for i,(c,ic,l1,l2,a,b) in enumerate(CC):
    A+=[TitleSlot(a,b,l1,l2=l2,s1=92,s2=92,sound=None,sound2=None),Badge(a+0.05,b,ic,c,pos=("scr",0.5,0.315),r=70,fg=NAVY if c==LIME else WHITE)]
    A+=[Dots(a-0.05,b+0.05,SHLL[CAT==[0,2,1][i]],col=c,r=3.6,reveal=0.01,order=None,z=8)]
# ---- L07 then (grey slab, grey dots, year ticker) -> L08 now (blue seed flip, lime dots)
def yr(t): u=eoc((t-T(word("L07",1,0.1),EPI_TL[0]))/0.9); return str(2017+int(round(5*u)))
A+=[Dots(at("L07",0.2),at("L09",-0.3),SHLL,col=[(word("L08",2,0.0),(170,176,182)),(word("L08",2,0.5),LIME)],alpha=[(at("L07",0),0.7),(word("L08",2,-0.1),0.7),(word("L08",2,0.4),1.0)],r=2.2,reveal=0.01,order=None,z=7),
    TitleSlot(word("L07",1,0.0),at("L08",-0.15),lambda t:yr(t),l2="GOV SITES ONLY",l2_t=word("L07",9),s1=170,s2=76,sound=None),
    TitleSlot(at("L08",0.0),at("L09",-0.2),"2023",l2="JUNE 30",l2_t=word("L08",2),s1=170,s2=96,sound="ding",sound2="tick")]
# ---- L09 three map apps: app-tile badges (letters only, no logos), one per name
A+=[TitleSlot(at("L09",0.05),at("L10",-0.1),"NOW LIVE ON",s1=84,sound=None),
    Dots(at("L09",-0.3),at("L10",0.0),SHLL,col=LIME,r=3.0,reveal=0.01,order=None,z=7)]
for wi,(x,c,fg,L) in zip((4,5,8),((0.27,(3,199,90),WHITE,"N"),(0.5,(254,229,0),(40,30,20),"K"),(0.73,(60,90,250),WHITE,"T"))):
    A+=[Badge(word("L09",wi,-0.05),at("L10",-0.1),"letter",c,pos=("scr",x,0.30),r=78,letter=L,tile=True,fg=fg)]
A+=[TitleSlot(word("L09",4,-0.05),word("L09",5,-0.2),None,l2="NAVER",s2=96,y=0.36,sound=None,sound2=None),
    TitleSlot(word("L09",5,-0.05),word("L09",8,-0.2),None,l2="KAKAO MAP",s2=96,y=0.36,sound=None,sound2=None),
    TitleSlot(word("L09",8,-0.05),at("L10",-0.1),None,l2="T MAP",s2=96,y=0.36,sound=None,sound2=None)]
# ---- L10/L11 street level (vector OSM, sharp): you -> route -> nearest REAL shelter
STR.t0r,STR.t1r=at("L10",-0.35),end("L11",-0.05); STR.kw["alpha"]=None; STR.alpha=[(at("L10",-0.35),0.0),(at("L10",0.05),1.0)]
A+=[STR,
    Dots(at("L10",0.1),end("L11",-0.05),SHLL,col=(150,156,166),alpha=0.9,r=7.0,reveal=0.01,order=None,z=7),
    Marker(at("L10",0.35),end("L11",-0.05),USER,col=BLUE,r=20),
    Ring(word("L10",3,0.0),word("L11",2,0.0),USER,col=BLUE,maxr=260,period=1.0,n=2,width=5),
    Route(word("L11",1,0.0),end("L11",-0.05),RPTS,dur=0.7,col=BLUE,w=14,label=f"{int(round(RLEN/10)*10)} m",label_t=word("L11",4,0.1)),
    Marker(word("L11",4,0.0),end("L11",-0.05),NEAR,col=(60,200,90),r=24,sound="ding"),
    TitleSlot(at("L10",0.4),at("L11",-0.2),"JUST SEARCH",s1=96,c1=NAVY),
    TitleSlot(at("L11",0.0),end("L11",-0.05),"NEAREST SHELTER",l2=f"{WALK} MIN WALK",l2_t=word("L11",4,0.05),s1=84,s2=104,sound=None,c1=NAVY,c2=(30,150,70))]
# ---- L12 back to the whole country, tighter framing; L13 dim-hold, THINK FAST, pull-back
A+=[Dots(at("L12",0.3),tot(-0.9),SHLL,col=LIME,r=2.4,reveal=0.7,order="radial",origin=SEOUL,z=7),
    Ring(word("L12",3,0.0),word("L12",3,1.0),SEOUL,col=RED,maxr=230,period=0.9,n=1),
    TitleSlot(word("L12",6,-0.1),at("L13",-0.15),"YOU'LL KNOW",l2="WHERE TO GO",l2_t=word("L12",8),s1=92,s2=92),
    TitleSlot(word("L13",1,-0.05),tot(-0.7),None,l2="THINK FAST.",s2=130,sound=None,sound2=None),
    Ring(word("L13",1,0.0),word("L13",1,0.9),SEOUL,col=RED,maxr=230,period=0.9,n=1)]
def moves(v0,mv):
    """mv: [(arrive, view, dur)] -> hold keys + eased moves, with a directed slow push-in through each hold (no float/drift)"""
    ks=[(0,*v0)]; prev=v0
    for arr,v,d in mv:
        ks+=[(arr-d,prev[0],prev[1],prev[2]*PUSH),(arr,*v)]; prev=v
    return ks
PUSH=1.07
CAM=Cam(moves(NAT,[(at("L03",0.1),NAT2,0.5),(at("L04",0.2),CITY,0.6),(at("L05",0.15),CAT_V[0],0.35),(word("L05",2,0.15),CAT_V[1],0.35),(word("L05",4,0.15),CAT_V[2],0.35),
                   (at("L07",0.2),NAT,0.6),(at("L09",0.15),APP,0.5),(at("L10",0.3),STREET,0.8),(at("L12",0.3),NAT2,0.65)]),
    drift=0.0,float_px=0,hook=dict(ll=(125.5,36.6),s=2000,land=1.15,back=1.15,ease="io"))
EPI_TL=[None]
EPI=Episode("korea-shelters",EP,
    layers=[("world4",0,0,0),("asia6",260,600,0.04),("kor9",2100,4700,0.05),("seoul_s2_12",17000,38000,0.05),("seoul14",60000,150000,0.04)],
    cam=CAM,actors=A,
    caps={"L01":["Where would you run","if a siren went off","right now?"],"L02":["South Korea has an answer","under your feet:"],
          "L03":["about 17,000","civil-defense shelters."],"L05":["Apartment basements,","subway stations,","underground shopping malls."],
          "L07":["For years, you could only","look them up","on government sites and apps."],"L08":["Then, on June 30, 2023,"],
          "L09":["they went live on Naver,","Kakao Map and T map."],"L10":["Now you just search","for a shelter,"],"L11":["and the nearest one","pops up."],"L12":["So if a siren","ever sounds,","you'll know where to go."]},
    music=dict(file="/workspace/next6/lib3/vyen-wonder.mp3",start=114.0,db=-15,duck=-4,mixer="v2",seed=7,beat_snap=True),
    gaps={"L12":0.15},default_gap=0.0,head=0.0,tail=0.75,
    extra_sfx=[(0.02,"whooshL",0),(0.32,"whoosh",-2),(1.25,"siren",0),(word("L02",5,0.0),"whooshL",-1),(at("L03",-0.3),"whoosh",-2),(at("L04",-0.35),"whoosh",0),
               (word("L04",1,0.05),"thud",0),(at("L07",-0.4),"whooshL",-1),(word("L08",2,0.0),"whooshL",-1),(word("L08",2,0.55),"spk",0),
               (at("L09",-0.35),"whoosh",0),(at("L10",-0.5),"whooshL",0),(at("L12",-0.35),"whooshL",-1),(word("L12",3,0.0),"siren",-3),(word("L13",1,0.0),"siren",-2),(tot(-1.15),"whooshL",-1)]
              +[(at("L03",0.0)+0.1+0.25*i,"tick",-3) for i in range(4)]+[(at("L03",1.0),"ding",0)]
              +[(word("L07",1,0.1+0.9*(1-(1-i/5)**(1/3))),"tick",-2) for i in range(1,6)],
    dims=[(at("L13",-0.1),word("L13",1,-0.05),0.45)],vign=0.0,auto_flash=False,build_dir="build_clean2")
EPI_TL[0]=EPI.tl
if __name__=="__main__": run(EPI)
