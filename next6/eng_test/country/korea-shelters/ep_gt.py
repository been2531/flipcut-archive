"""korea-shelters on the geo_template (GeoGlobeTales style)."""
import sys,math; sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
from gt import *
import props_premium as PP
EP="/workspace/next6/eng_test/country/korea-shelters"; GK="/workspace/next6/eng_test/country/grok"
KR=M.load_flag("Flag_of_South_Korea")
SEOUL=(126.978,37.566); BUSAN=(129.075,35.18); DAEGU=(128.60,35.87); BUK=(126.99,37.66)
V0=(127.85,36.15,9200)
GREEN=(40,175,95)
# REAL DATA: every civil-defense shelter in the official safekorea dataset (2017-10 snapshot, mirrored at github.com/vuski/civilDefenseShelter)
SH=np.load(f"{EP}/data/shelters_2017.npy"); SHLL=SH[:,:2]; CAT=SH[:,2].astype(int)     # 0 apartment, 1 building basement, 2 subway, 3 other
_rg=np.random.default_rng(11); PIN_PTS=SHLL[_rg.choice(len(SHLL),46,replace=False)]       # pins dropped on REAL shelter positions
USER=(126.983,37.5546)                                                                    # a street point in central Seoul
_d=np.hypot((SHLL[:,0]-USER[0])*111320*math.cos(math.radians(USER[1])),(SHLL[:,1]-USER[1])*111320); NEAR=tuple(SHLL[_d.argmin()]); NEAR_M=int(round(_d.min()/10)*10)
def ui_map(pin_col,route=0.0,search=None,found=0.0,t=0.0):
    def f(cv,w,h):
        cv.drawRect(skia.Rect(0,0,w,h),R.P((236,233,222)))
        for i in range(7): cv.drawLine(0,h*(0.1+0.14*i),w,h*(0.16+0.12*i),R.P((255,255,255),1,stroke=w*0.035))
        for i in range(4): cv.drawLine(w*(0.15+0.25*i),0,w*(0.05+0.27*i),h,R.P((255,255,255),1,stroke=w*0.03))
        cv.drawRect(skia.Rect(w*0.55,h*0.2,w*0.9,h*0.34),R.P((190,225,170))); cv.drawRect(skia.Rect(w*0.08,h*0.62,w*0.3,h*0.8),R.P((170,210,240)))
        if search is not None:
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(w*0.06,h*0.05,w*0.94,h*0.12),h*0.035,h*0.035),R.P((255,255,255))); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(w*0.06,h*0.05,w*0.94,h*0.12),h*0.035,h*0.035),R.P((180,184,196),1,stroke=2))
            n=int(search*6)
            for i in range(n): cv.drawCircle(w*(0.2+i*0.09),h*0.085,w*0.022,R.P((70,76,90)))
            cv.drawCircle(w*0.12,h*0.082,w*0.03,R.P((70,76,90),1,stroke=w*0.012))
        ux,uy=w*0.3,h*0.7; sx,sy=w*0.68,h*0.36
        if route>0:
            pts=[(ux,uy),(ux,h*0.5),(sx,h*0.5),(sx,sy)]; L=route*3; pp=[pts[0]]
            for i in range(3):
                u=clamp(L-i)
                if u<=0: break
                a,b=pts[i],pts[i+1]; pp.append((a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u))
            cv.drawPath(R.poly(pp,False),R.P((60,140,255),1,stroke=w*0.035))
        cv.drawCircle(ux,uy,w*0.045,R.P((255,255,255))); cv.drawCircle(ux,uy,w*0.03,R.P((60,140,255)))
        if found>0:
            k=clamp(spring(found),0,1.2); cv.save(); cv.translate(sx,sy); cv.scale(k,k); R.mappin(cv,0,0,w*0.075,0,1,col=pin_col,icon="shelter"); cv.restore()
        elif pin_col and search is None:
            for i,(px,py) in enumerate(((0.35,0.4),(0.66,0.55),(0.5,0.75))): R.mappin(cv,w*px,h*py,w*0.07,0,1,col=pin_col,icon="shelter")
    return f
A=[]
# ---- hook / loop (frame 0 = this): flag cut-out of South Korea floating on the satellite map, sirens wailing
UNDER=DotField(word("L02",5,0.2),end("L02",0.0),SHLL,col=(70,255,150),r=3.0,reveal=0.9,order="radial",origin=SEOUL,glow=0.8,core=(220,255,230),embedded=True)
A+=[UNDER,Cutout(-0.3,end("L02",0.0),"KOR",tex=KR,lift=[(0,26),(at("L02"),26),(word("L02",5),26)],lid=[(word("L02",4),0),(word("L02",5,0.35),230),(end("L02",-0.25),230),(end("L02",0.05),0)],popin=False,label=None,z=5,
           lid_fn=lambda cv,view,t,u: UNDER.draw_dots(cv,view,t,u)),
    Prop(1.05,end("L02",-0.2),"siren",SEOUL,size=84),Pulse(1.05,end("L01",0.3),SEOUL,maxr=260),
    Prop(at("L01",1.25),end("L02",-0.2),"siren",BUSAN,size=66),Pulse(at("L01",1.25),end("L01",0.3),BUSAN,maxr=180),
    Prop(at("L01",1.6),end("L02",-0.2),"siren",DAEGU,size=58),Stamp(at("L01",1.9),end("L01",0.2),"?",pos=("scr",0.74,0.2),size=120,rot=10,box=False)]
A+=[CurveLabel(at("L02",0.0),word("L02",4,-0.1),"SOUTH KOREA",[(126.55,35.05),(127.75,36.25),(129.0,37.35)],size=66),
    KeyWord(word("L02",5,0.05),end("L02",-0.1),"UNDER YOUR FEET",pos=("scr",0.5,0.20),size=62)]
# ---- L02 under your feet: the lid lifts, the underground glows, shelter signs inside
A+=[Arrow(word("L02",5),end("L02",-0.2),("scr",0.5,0.26),("scr",0.47,0.44),dur=0.4,col=GREEN,w=16,bend=0.1)]
# ---- L03 ~17,000: night-map slab, EVERY real shelter lights up north->south, pins rain onto real positions
A+=[Cutout(end("L02",-0.05),end("L03",0.15),"KOR",col=(20,30,52),lift=[(end("L02",0.0),26),(at("L03",0.35),10)],thick=10,edge=(255,255,255),wave=False,popin=False,z=6),
    DotField(at("L03",0.0),end("L03",0.15),SHLL,col=(255,200,60),r=1.5,reveal=1.4,order="ns",glow=0.35,core=None,z=8),
    Swarm(at("L03",0.45),end("L03",0.1),"mappin",len(PIN_PTS),("pts",PIN_PTS),size=40,mode="rain",dur=1.5,seed=7,z=9,prop_kw=dict(col=(232,50,60),icon="shelter")),
    BigNum(word("L03",1,-0.05),end("L03",0.1),"~17,000",(127.75,38.35),size=150,glow=(255,170,40),sub="CIVIL-DEFENSE SHELTERS",z=20),
    KeyWord(word("L03",3),end("L03",0.1),"EACH DOT = 1 REAL SHELTER",pos=("scr",0.5,0.80),size=40,col=(30,36,56),rot=0)]
# ---- L04 not bunkers in the woods: layered forest + concrete bunker, crossed out
A+=[Prop(at("L04",-0.12+0.04*i),end("L04",0.1),"pine",("scr",x,y),size=sz,seed=i,layer="screen",z=29 if y<0.45 else 32,sound=None if i else "popb")
    for i,(x,y,sz) in enumerate(((0.20,0.41,125),(0.37,0.38,112),(0.63,0.38,118),(0.80,0.42,130),(0.14,0.56,160),(0.30,0.585,140),(0.72,0.585,148)))]
A+=[Prop(at("L04",0.1),end("L04",0.1),"bunker2",("scr",0.5,0.53),size=215,layer="screen",z=31),
    Prop(word("L04",1),end("L04",0.1),"xmark",("scr",0.74,0.27),size=120,sound=None,layer="screen",z=34),Stamp(word("L04",1,0.05),end("L04",0.05),"NOPE",pos=("scr",0.42,0.22),size=135,rot=-6)]
# ---- L05 where they really are (illustration insets) + props on the map
A+=[Inset(at("L05",-0.05),word("L05",2,-0.1),f"{GK}/K1_b.jpg",crop=(0.0,0.30,1.0,0.92),box=(0.5,0.32,0.86),aspect=0.88,rot=-2,pan=((0,-0.05,1.0),(0,0.05,1.1)),tag="APARTMENT BASEMENTS"),
    Inset(word("L05",2,-0.1),word("L05",4,-0.1),f"{GK}/K2_a.jpg",crop=(0.0,0.62,1.0,0.95),box=(0.5,0.32,0.86),aspect=0.62,rot=2,pan=((-0.08,0,1.05),(0.08,0,1.12)),tag="SUBWAY STATIONS"),
    Inset(word("L05",4,-0.1),end("L05",0.1),f"{GK}/K2_a.jpg",crop=(0.0,0.08,1.0,0.60),box=(0.5,0.32,0.86),aspect=0.88,rot=-1.5,pan=((0,0.08,1.02),(0,-0.04,1.1)),tag="UNDERGROUND MALLS"),
    Prop(at("L05",0.2),word("L05",2),"tower",("scr",0.2,0.92),size=105),Prop(at("L05",0.35),word("L05",2),"tower",("scr",0.36,0.92),size=90),
    Prop(at("L05",0.6),end("L05",0.05),"shelter",("scr",0.66,0.9),size=80),
    Prop(word("L05",2),end("L05",0.05),"train",[(word("L05",2),"scr",1.25,0.9),(word("L05",4),"scr",0.42,0.9)],size=70),
    Prop(word("L05",5),end("L05",0.05),"shelter",("scr",0.16,0.9),size=72)]
for a in A[-4:]: a.layer="screen"; a.z=35
A+=[DotField(at("L05",-0.05),end("L05",0.1),SHLL[CAT==0],col=(255,205,60),r=4.0,reveal=0.6,order="radial",origin=SEOUL,glow=0.7,z=7),
    DotField(word("L05",2,-0.1),end("L05",0.1),SHLL[CAT==2],col=(255,80,200),r=6.0,reveal=0.4,order="radial",origin=SEOUL,glow=1.0,z=7),
    DotField(word("L05",4,-0.1),end("L05",0.1),SHLL[CAT==1],col=(80,220,255),r=4.0,reveal=0.5,order="radial",origin=SEOUL,glow=0.7,z=7)]
# ---- L07 for years (history mode): sepia national map, muted vintage province colours, big serif title, paper documents slide in
VINT=[(186,118,96),(146,158,108),(206,170,98),(118,140,152),(168,126,146),(204,146,92),(132,120,94),(160,176,140)]
pro=sorted(ADM1["KOR"],key=lambda n:-np.mean(np.asarray(max(ADM1["KOR"][n],key=len))[:,1]))
for i,n in enumerate(pro):
    A.append(Cutout(at("L07",-0.05+0.03*i),end("L07",0.1),("KOR",n),col=VINT[(i*3)%len(VINT)],lift=3,thick=4,edge=(92,62,34),wave=False,popin=True,quiet=(i%4!=0),z=6))
A+=[PaperFX(at("L07",-0.2),end("L07",0.05)),
    HistTitle(at("L07",0.15),end("L07",0.05),"BEFORE 2023",kicker="CIVIL DEFENSE",pos=(0.5,0.235),size=150),
    Label(at("L07",0.3),end("L07",0.1),"SEOUL",(126.98,37.72),size=46,serif=True,z=21),Label(at("L07",0.45),end("L07",0.1),"BUSAN",(129.05,35.32),size=40,serif=True,z=21),
    Prop(word("L07",5,-0.15),end("L07",0.05),"document",[(word("L07",5,-0.15),"scr",-0.3,0.47),(word("L07",5,0.25),"scr",0.31,0.45)],size=150,seed=1,rot=-7,layer="screen",z=33,sound="whoosh"),
    Prop(word("L07",9,-0.15),end("L07",0.05),"document",[(word("L07",9,-0.15),"scr",1.3,0.49),(word("L07",9,0.25),"scr",0.67,0.47)],size=150,seed=2,rot=6,head=(40,70,110),layer="screen",z=34,sound="whoosh"),
    Prop(word("L07",6),end("L07",0.05),"magnifier",[(word("L07",6),"scr",0.22,0.52),(word("L07",9),"scr",0.42,0.40),(end("L07",0),"scr",0.36,0.43)],size=80,layer="screen",z=36),
    Prop(word("L07",11),end("L07",0.05),"lock",("scr",0.67,0.40),size=78,layer="screen",z=37),
    Stamp(word("L07",10),end("L07",0.05),"GOV SITES ONLY",pos=("scr",0.5,0.585),size=58,rot=-5,col=(150,40,30))]
# ---- L08 June 30, 2023: Korea jumps, calendar
A+=[Cutout(at("L08",-0.1),end("L08",0.15),"KOR",tex=KR,lift=[(at("L08",0.0),20),(word("L08",2),70),(word("L08",3,0.3),24)],z=5),
    Prop(word("L08",2,-0.05),end("L08",0.1),"calendar",("scr",0.5,0.25),size=130,month="JUN",day="30",year="2023",layer="screen",z=33),
    Stamp(word("L08",4,0.1),end("L08",0.1),"LIVE",pos=("scr",0.72,0.36),size=70,rot=12,col=GREEN)]
# ---- L09 three map apps: premium phones, each showing REAL shelter positions on a real satellite crop (no logos)
SPOTS=[(126.978,37.566),(127.027,37.499),(127.100,37.513)]
for i,(wi,col) in enumerate(((4,(3,199,90)),(5,(250,200,0)),(8,(60,110,255)))):
    x=0.21+0.29*i; t_in=(at("L09",-0.35) if i==0 else word("L09",wi,-0.1)); t_up=(at("L09",0.3) if i==0 else word("L09",wi,0.25))
    A.append(Prop(t_in,end("L09",0.1),"phone2",[(t_in,"scr",x,1.3),(t_up,"scr",x,0.31+0.015*abs(i-1))],size=285,screen=PP.map_screen(SPOTS[i],SHLL,accent=col,span_m=1000,user=SPOTS[i],osm=f"{EP}/data/osm_s{i}"),
                  rot=(i-1)*6,layer="screen",z=33+i,sound="whoosh"))
A.append(DotField(at("L09",-0.3),end("L11",0.15),SHLL,col=(60,240,140),r=2.6,reveal=0.5,order="radial",origin=SEOUL,glow=0.5,core=None,z=7))
# ---- L10/L11 search -> nearest REAL shelter pops up (straight-line distance from the dataset)
A+=[Prop(at("L10",-0.1),end("L11",0.15),"phone2",[(at("L10",-0.1),"scr",0.5,1.35),(at("L10",0.3),"scr",0.5,0.37)],size=420,layer="screen",z=33,sound="whoosh",
         screen=Dyn(lambda t,tl:PP.map_screen(((USER[0]+NEAR[0])/2,(USER[1]+NEAR[1])/2-0.0006),SHLL,accent=(3,170,80),span_m=700,user=USER,nearest=NEAR,osm=f"{EP}/data/osm_user",
                    search=seg(t,T(word("L10",3),tl),T(end("L10"),tl)),route=seg(t,T(word("L11",1),tl),T(word("L11",3),tl)),
                    found=(t-T(word("L11",4),tl)) if t>=T(word("L11",4),tl) else -1,card=(t-T(word("L11",4,0.2),tl)) if t>=T(word("L11",4,0.2),tl) else -1,
                    dist_m=NEAR_M,t=t,dots=0.8))),
    Pulse(word("L11",4),end("L11",0.2),("scr",0.5,0.37),col=GREEN,maxr=420),
    Stamp(word("L11",4,0.05),end("L11",0.05),"FOUND",pos=("scr",0.79,0.17),size=58,rot=8,col=GREEN)]
# ---- L12/L13 back to the hook
A+=[Prop(word("L12",3,-0.1),tot(-0.6),"siren",SEOUL,size=84),Pulse(word("L12",3),end("L12",0.3),SEOUL,maxr=260),
    DotField(word("L12",6,-0.1),end("L12",0.2),SHLL,col=(70,255,150),r=1.6,reveal=0.6,order="radial",origin=SEOUL,glow=0.45,core=None,flash=[(word("L12",7),0.5)],z=7),
    Glow(at("L12",0.15),end("L12",0.25),shape="KOR",col=(60,255,120),fill=0.10,minarea=0.02),
    Prop(word("L12",10),end("L12",0.25),"check",("scr",0.8,0.2),size=70,layer="screen",z=33),
    Cutout(end("L12",-0.05),tot(0.5),"KOR",tex=KR,lift=26,popin=False,z=5),
    Prop(at("L13",0.2),tot(-0.6),"siren",BUSAN,size=66),Prop(at("L13",0.5),tot(-0.6),"siren",DAEGU,size=58),Pulse(at("L13",0.0),tot(-0.6),SEOUL,maxr=260)]
CAM=Cam([(0,*V0[:2],V0[2],"sat"),(end("L01",0.1),127.75,36.05,7000*1.05),(at("L02",0.3),127.7,36.1,9000),(end("L02",-0.1),127.7,36.1,9400),
    (at("L03",0.0),127.8,36.0,8600),(end("L03",0.05),127.8,36.0,9100),
    (at("L04",-0.1),BUK[0],BUK[1]+0.01,70000),(end("L04",0.1),BUK[0],BUK[1]+0.01,76000),
    (at("L05",0.0),*SEOUL,42000),(end("L05",0.0),*SEOUL,50000),
    (at("L07",-0.15),127.75,36.05,7400,"parch"),(end("L07",0.0),127.75,36.1,8300),
    (at("L08",-0.2),127.8,36.1,8800,"sat"),(end("L08",0.0),127.8,36.1,9400),
    (at("L09",-0.1),*SEOUL,30000),(end("L09"),*SEOUL,34000),(at("L10",0.0),*SEOUL,52000),(end("L11",0.0),*SEOUL,62000),
    (at("L12",0.25),*V0[:2],V0[2]*0.93),(end("L12",0.3),*V0[:2],V0[2])],drift=0.025,hook=dict(ll=(125.5,36.6),s=2000,land=1.3,back=1.25,ease="io"))

EPI=Episode("korea-shelters",EP,
    layers=[("world4",0,0,0),("asia6",260,600,0.04),("kor9",2100,4700,0.05),("seoul_s2_12",17000,38000,0.05),("seoul14",60000,150000,0.04)],
    cam=CAM,actors=A,
    caps={"L01":["Where would you run","if a siren went off","right now?"],"L02":["South Korea has an answer","under your feet:"],
          "L03":["about 17,000","civil-defense shelters."],"L05":["Apartment basements,","subway stations,","underground shopping malls."],
          "L07":["For years, you could only","look them up","on government sites and apps."],"L08":["Then, on June 30, 2023,"],
          "L09":["they went live on Naver,","Kakao Map and T map."],"L10":["Now you just search","for a shelter,"],"L11":["and the nearest one","pops up."],"L12":["So if a siren","ever sounds,","you'll know where to go."]},
    music=dict(file="/workspace/next6/lib3/vyen-wonder.mp3",start=114.0,db=-18,duck=-3),
    badge=at("L13",0.15),gaps={"L03":0.3,"L04":0.3},default_gap=0.25,head=0.0,tail=0.40,
    extra_sfx=[(0.02,"whooshL",-28),(1.05,"siren",-29),(at("L01",1.25),"siren",-33),(tot(-1.25),"whooshL",-30),(word("L02",5),"whooshL",-29),(at("L04",-0.1),"zoom",-30),(at("L07",-0.15),"sweep",-34),
               (at("L08",-0.2),"whooshL",-30),(word("L12",3),"siren",-29)],
    tilt=[(0,0,0,1.0),(tot(0),0,0,1.0)],
    transitions=[(at("L07",-0.2),"flip",0.45)],
    blurs=[(0.15,1.0,4),(tot(-1.2),tot(-0.15),4),(at("L04",-0.45),at("L04",-0.05),4),(at("L05",-0.35),at("L05",0.0),3),(at("L08",-0.55),at("L08",-0.1),4),(at("L12",-0.2),at("L12",0.25),4)])
if __name__=="__main__": run(EPI)
