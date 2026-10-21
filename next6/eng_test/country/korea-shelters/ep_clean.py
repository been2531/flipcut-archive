"""korea-shelters — FlipCut Clean v1 pass (CLEANLINESS.md + AUDIO.md). ep_gt.py (p3) is kept unchanged as the 'before'.
Styles: (1) graded satellite map + flat emblem country + one-colour real-data dots, (2) fixed title slot + plain captions."""
import sys,math; sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
from gt import *
from clean import *
M.set_grade("clean1"); M.CAP_STYLE="clean"
EP="/workspace/next6/eng_test/country/korea-shelters"
SEOUL=(126.978,37.566)
# REAL DATA: every civil-defense shelter in the official safekorea dataset (2017-10 snapshot, mirrored at github.com/vuski/civilDefenseShelter)
SH=np.load(f"{EP}/data/shelters_2017.npy"); SHLL=SH[:,:2]; CAT=SH[:,2].astype(int)     # 0 apartment, 1 building basement, 2 subway, 3 other
USER=(126.983,37.5546)                                                                    # a street point in central Seoul
_d=np.hypot((SHLL[:,0]-USER[0])*111320*math.cos(math.radians(USER[1])),(SHLL[:,1]-USER[1])*111320); NEAR=tuple(SHLL[_d.argmin()]); NEAR_M=int(round(_d.min()/10)*10)
NAT=(127.72,35.62,7000)        # national view: title slot clear above the DMZ, Jeju clear above the caption line
CITY=(126.99,37.545,52000); APP=(126.99,37.54,30000); STREET=((USER[0]+NEAR[0])/2,(USER[1]+NEAR[1])/2+0.0004,820000)
A=[]
# ---- hook / loop seam: frame 0 = wide map, white outline of South Korea; seed-circle fill from Seoul, taegeuk emblem pops, siren ring
A+=[Emblem(-0.5,tot(0.5),"KOR",seed=SEOUL,
           fill=[(0.30,0.0),(0.95,1.0)],
           fill_a=[(0,1.0),(word("L02",5,-0.05),1.0),(word("L02",5,0.30),0.0)],
           emblem_t=1.0,emblem_out=word("L02",5,-0.05),emblem_r=0.20,center=(127.92,36.32),z=5),
    Ring(1.25,end("L01",0.25),SEOUL,col=RED,maxr=230,period=0.9,n=2),
    TitleSlot(1.30,end("L02",-0.1),"SOUTH KOREA",l2="UNDER YOUR FEET",l2_t=word("L02",5),s1=96,s2=84)]
# ---- L02 'under your feet' -> L03 ~17,000: the fill clears, every real shelter lights up (one colour), hold
A+=[Dots(word("L02",5,0.05),at("L04",0.0),SHLL,col=LIME,r=2.2,reveal=0.9,order="radial",origin=SEOUL,z=7),
    TitleSlot(at("L03",0.0),end("L03",0.1),"~17,000",l2="SHELTERS",l2_t=word("L03",3),s1=150,s2=84,sound="popb",sound2="tick")]
# ---- L04 'not bunkers in the woods': dive into Seoul, the dots are in the city; title struck out
CITYDOTS=Dots(at("L04",-0.15),end("L05",0.1),SHLL,col=LIME,r=2.4,reveal=0.01,order=None,
              hl=[(at("L05",-0.05),word("L05",2,-0.1),CAT==0),(word("L05",2,-0.1),word("L05",4,-0.1),CAT==2),(word("L05",4,-0.1),end("L05",0.1),CAT==1)],base_dim=0.28,z=7)
A+=[CITYDOTS,TitleSlot(at("L04",0.1),at("L05",-0.15),"BUNKERS?",strike=word("L04",1,0.05),s1=110)]
# ---- L05 categories, one at a time (real category split of the dataset)
A+=[TitleSlot(at("L05",0.0),word("L05",2,-0.2),"APARTMENT",l2="BASEMENTS",s1=92,s2=92),
    TitleSlot(word("L05",2,-0.05),word("L05",4,-0.2),"SUBWAY",l2="STATIONS",s1=92,s2=92),
    TitleSlot(word("L05",4,-0.05),end("L05",0.0),"UNDERGROUND",l2="MALLS",s1=92,s2=92)]
# ---- L07 'for years' (then): national view, dots dimmed grey, year counter rolls 2017 -> 2022 then holds; L08 'then, June 30, 2023' (now)
def yr(t,tl):
    u=eoc((t-T(word("L07",1,0.1),tl))/0.9); return str(2017+int(round(5*u)))
A+=[Dots(at("L07",-0.2),end("L09",0.0),SHLL,col=[(at("L08",0.0),(150,156,160)),(word("L08",2,0.0),LIME)],alpha=[(at("L07",0),0.55),(word("L08",2,-0.1),0.55),(word("L08",2,0.1),1.0)],r=2.2,reveal=0.01,order=None,z=7),
    TitleSlot(word("L07",1,0.0),at("L08",-0.15),lambda t:yr(t,EPI_TL[0]),l2="GOV SITES ONLY",l2_t=word("L07",9),s1=150,s2=76,sound=None),
    TitleSlot(at("L08",0.0),at("L09",-0.2),"2023",l2="JUNE 30",l2_t=word("L08",2),s1=150,s2=96,sound="ding",sound2="tick")]
# ---- L09 live on three map apps (names only, no logos)
A+=[TitleSlot(at("L09",0.05),at("L10",0.1),"NOW LIVE ON",s1=80,sound=None),
    TitleSlot(word("L09",4,-0.05),word("L09",5,-0.2),None,l2="NAVER",s2=104,sound=None),
    TitleSlot(word("L09",5,-0.05),word("L09",8,-0.2),None,l2="KAKAO MAP",s2=104,sound=None),
    TitleSlot(word("L09",8,-0.05),at("L10",0.1),None,l2="T MAP",s2=104,sound=None),
    Dots(at("L09",-0.2),at("L10",0.0),SHLL,col=LIME,r=3.4,reveal=0.01,order=None,z=7)]
# ---- L10/L11 search -> the nearest REAL shelter (straight-line distance from the dataset), street level
A+=[Dots(at("L10",0.2),end("L11",-0.2),SHLL,col=(255,255,255),alpha=0.6,r=5.0,reveal=0.01,order=None,z=7),
    Marker(at("L10",0.45),end("L11",-0.2),USER,col=BLUE,r=12),
    Ring(word("L10",3,0.0),word("L11",4,0.0),USER,col=BLUE,maxr=240,period=1.1,n=2,width=5),
    Link(word("L11",2,0.0),end("L11",-0.2),USER,NEAR,dur=0.45,col=WHITE,w=5),
    Marker(word("L11",4,0.0),end("L11",-0.2),NEAR,col=LIME,r=14,sound="ding"),
    TitleSlot(at("L10",0.45),at("L11",-0.2),"JUST SEARCH",s1=96),
    TitleSlot(at("L11",0.0),end("L11",-0.05),"NEAREST SHELTER",l2=f"{NEAR_M} M AWAY",l2_t=word("L11",4,0.05),s1=84,s2=104,sound=None)]
# ---- L12 back to the country, every shelter lit; L13 dim-hold on 'Now...', then 'THINK FAST.' and the pull-back to the hook view
A+=[Dots(at("L12",-0.1),tot(-0.9),SHLL,col=LIME,r=2.2,reveal=0.7,order="radial",origin=SEOUL,z=7),
    Ring(word("L12",3,0.0),word("L12",3,1.0),SEOUL,col=RED,maxr=230,period=0.9,n=1),
    TitleSlot(word("L12",6,-0.1),at("L13",-0.15),"YOU'LL KNOW",l2="WHERE TO GO",l2_t=word("L12",8),s1=92,s2=92),
    TitleSlot(word("L13",1,-0.05),tot(-0.7),None,l2="THINK FAST.",s2=120,sound=None,sound2=None),
    Ring(word("L13",1,0.0),word("L13",1,0.9),SEOUL,col=RED,maxr=230,period=0.9,n=1)]
def moves(v0,mv):
    """mv: [(arrive, view, dur)] -> hold keys + eased moves; nothing moves between moves (no drift, no float)"""
    ks=[(0,*v0)]; prev=v0
    for i,(arr,v,d) in enumerate(mv):
        pv=(prev[0],prev[1],prev[2]*PUSH) if i>0 else prev        # directed slow push-in through each hold (eased, no float/drift)
        ks+=[(arr-d,*pv),(arr,*v)]; prev=v
    ks+=[(tot(-1.15),prev[0],prev[1],prev[2]*PUSH)]
    return ks
PUSH=1.05
CAM=Cam(moves(NAT,[(end("L01",0.0),NAT,0.1),(at("L04",0.25),CITY,0.55),(at("L07",0.2),NAT,0.6),(at("L09",0.15),APP,0.5),(at("L10",0.45),STREET,0.75),(at("L12",0.35),NAT,0.65)]),
    drift=0.0,float_px=0,hook=dict(ll=(125.5,36.6),s=2000,land=1.15,back=1.15,ease="io"))
EPI_TL=[None]
EPI=Episode("korea-shelters",EP,
    layers=[("world4",0,0,0),("asia6",260,600,0.04),("kor9",2100,4700,0.05),("seoul_s2_12",17000,38000,0.05),("seoul14",60000,150000,0.04)],
    cam=CAM,actors=A,
    caps={"L01":["Where would you run","if a siren went off","right now?"],"L02":["South Korea has an answer","under your feet:"],
          "L03":["about 17,000","civil-defense shelters."],"L05":["Apartment basements,","subway stations,","underground shopping malls."],
          "L07":["For years, you could only","look them up","on government sites and apps."],"L08":["Then, on June 30, 2023,"],
          "L09":["they went live on Naver,","Kakao Map and T map."],"L10":["Now you just search","for a shelter,"],"L11":["and the nearest one","pops up."],"L12":["So if a siren","ever sounds,","you'll know where to go."]},
    music=dict(file="/workspace/next6/lib3/vyen-wonder.mp3",start=114.0,db=-15,duck=-4,mixer="v2",seed=7),
    gaps={"L01":0.10,"L02":0.0,"L03":0.30,"L04":0.20,"L05":0.25,"L07":0.25,"L08":0.0,"L09":0.25,"L10":0.0,"L11":0.30,"L12":0.35},default_gap=0.0,head=0.0,tail=0.75,
    extra_sfx=[(0.02,"whooshL",0),(0.32,"whoosh",-2),(1.25,"siren",0),(word("L02",5,0.0),"whooshL",-1),(at("L04",-0.3),"whoosh",0),(at("L07",-0.4),"whooshL",-1),
               (at("L09",-0.35),"whoosh",0),               (at("L10",-0.3),"whooshL",0),(at("L12",-0.4),"whooshL",-1),(word("L12",3,0.0),"siren",-3),(word("L13",1,0.0),"siren",-2),(tot(-1.15),"whooshL",-1)]
              +[(word("L07",1,0.1+0.9*(1-(1-i/5)**(1/3))),"tick",-2) for i in range(1,6)],
    dims=[(at("L13",-0.1),word("L13",1,-0.05),0.45)],vign=0.16,auto_flash=False,build_dir="build_clean")
EPI_TL[0]=EPI.tl
if __name__=="__main__": run(EPI)
