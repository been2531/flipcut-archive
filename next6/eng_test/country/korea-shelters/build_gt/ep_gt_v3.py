"""korea-shelters on the geo_template (GeoGlobeTales style)."""
import sys,math; sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
from gt import *
EP="/workspace/next6/eng_test/country/korea-shelters"; GK="/workspace/next6/eng_test/country/grok"
KR=M.load_flag("Flag_of_South_Korea")
SEOUL=(126.978,37.566); BUSAN=(129.075,35.18); DAEGU=(128.60,35.87); BUK=(126.99,37.66)
V0=(127.85,36.15,9200)
GREEN=(40,175,95)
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
A+=[Cutout(0.5,end("L02",0.0),"KOR",tex=KR,lift=[(0,26),(at("L02"),26),(word("L02",5),26)],lid=[(word("L02",4),0),(word("L02",5,0.35),230),(end("L02",-0.25),230),(end("L02",0.05),0)],popin=True,label=None,z=5),
    Prop(1.05,end("L02",-0.2),"siren",SEOUL,size=84),Pulse(1.05,end("L01",0.3),SEOUL,maxr=260),
    Prop(at("L01",1.25),end("L02",-0.2),"siren",BUSAN,size=66),Pulse(at("L01",1.25),end("L01",0.3),BUSAN,maxr=180),
    Prop(at("L01",1.6),end("L02",-0.2),"siren",DAEGU,size=58),Stamp(at("L01",1.9),end("L01",0.2),"?",pos=("scr",0.74,0.2),size=120,rot=10,box=False)]
A+=[CurveLabel(at("L02",0.0),word("L02",4,-0.1),"SOUTH KOREA",[(126.55,35.05),(127.75,36.25),(129.0,37.35)],size=66),
    KeyWord(word("L02",5,0.05),end("L02",-0.1),"UNDER YOUR FEET",pos=("scr",0.5,0.20),size=62)]
# ---- L02 under your feet: the lid lifts, the underground glows, shelter signs inside
A+=[Arrow(word("L02",5),end("L02",-0.2),("scr",0.5,0.26),("scr",0.47,0.44),dur=0.4,col=GREEN,w=16,bend=0.1),
    Prop(word("L02",6),end("L02",-0.25),"shelter",(127.1,35.6),size=70),Prop(word("L02",6,0.15),end("L02",-0.25),"shelter",(128.5,35.9),size=64),
    Prop(word("L02",6,0.3),end("L02",-0.25),"shelter",(127.8,35.2),size=60)]
# ---- L03 ~17,000: provinces pop one after another (every region), single-value counter
pro=sorted(ADM1["KOR"],key=lambda n:-np.mean(np.asarray(max(ADM1["KOR"][n],key=len))[:,1]))
for i,n in enumerate(pro):
    A.append(Cutout(at("L03",0.05+0.055*i),end("L03",0.15),("KOR",n),col=R.shade(GREEN,0.85+0.3*((i*7)%5)/4),lift=10,thick=8,edge=(255,255,255),wave=False,hatch=True,z=6))
A+=[Swarm(at("L03",0.35),end("L03",0.1),"mappin",140,"KOR",size=26,mode="rain",dur=1.5,seed=7,z=9,prop_kw=dict(col=(255,196,40),icon="shelter")),
    BigNum(word("L03",1,-0.05),end("L03",0.1),"~17,000",(127.9,36.75),size=150,glow=(40,190,100),sub="CIVIL-DEFENSE SHELTERS",z=20),
    Prop(word("L03",3),end("L03",0.1),"shelter",("scr",0.70,0.86),size=60,layer="screen",z=35)]
# ---- L04 not bunkers in the woods
A+=[Prop(at("L04",-0.12),end("L04",0.1),"tree",("scr",0.24,0.48),size=150,layer="screen",z=30),Prop(at("L04",-0.05),end("L04",0.1),"tree",("scr",0.77,0.47),size=140,layer="screen",z=30),
    Prop(at("L04",0.0),end("L04",0.1),"tree",("scr",0.34,0.37),size=120,layer="screen",z=29),Prop(at("L04",0.05),end("L04",0.1),"tree",("scr",0.62,0.36),size=115,layer="screen",z=29),
    Prop(at("L04",0.12),end("L04",0.1),"bunker",("scr",0.5,0.47),size=190,layer="screen",z=31),
    Prop(word("L04",1),end("L04",0.1),"xmark",("scr",0.70,0.33),size=120,sound=None,layer="screen",z=32),Stamp(word("L04",1,0.05),end("L04",0.05),"NOPE",pos=("scr",0.42,0.22),size=135,rot=-6)]
# ---- L05 where they really are (illustration insets) + props on the map
A+=[Inset(at("L05",-0.05),word("L05",2,-0.1),f"{GK}/K1_b.jpg",crop=(0.0,0.30,1.0,0.92),box=(0.5,0.32,0.86),aspect=0.88,rot=-2,pan=((0,-0.05,1.0),(0,0.05,1.1)),tag="APARTMENT BASEMENTS"),
    Inset(word("L05",2,-0.1),word("L05",4,-0.1),f"{GK}/K2_a.jpg",crop=(0.0,0.62,1.0,0.95),box=(0.5,0.32,0.86),aspect=0.62,rot=2,pan=((-0.08,0,1.05),(0.08,0,1.12)),tag="SUBWAY STATIONS"),
    Inset(word("L05",4,-0.1),end("L05",0.1),f"{GK}/K2_a.jpg",crop=(0.0,0.08,1.0,0.60),box=(0.5,0.32,0.86),aspect=0.88,rot=-1.5,pan=((0,0.08,1.02),(0,-0.04,1.1)),tag="UNDERGROUND MALLS"),
    Prop(at("L05",0.2),word("L05",2),"tower",("scr",0.2,0.92),size=105),Prop(at("L05",0.35),word("L05",2),"tower",("scr",0.36,0.92),size=90),
    Prop(at("L05",0.6),end("L05",0.05),"shelter",("scr",0.66,0.9),size=80),
    Prop(word("L05",2),end("L05",0.05),"train",[(word("L05",2),"scr",1.25,0.9),(word("L05",4),"scr",0.42,0.9)],size=70),
    Prop(word("L05",5),end("L05",0.05),"shelter",("scr",0.16,0.9),size=72)]
for a in A[-4:]: a.layer="screen"; a.z=35
# ---- L07 for years: parchment Seoul, browser windows, lock, magnifier
A+=[Label(at("L07",0.1),end("L07",0.1),"SEOUL",SEOUL,size=64,serif=True),
    Prop(word("L07",1),end("L07",0.05),"window",("scr",0.33,0.25),size=150,seed=1,layer="screen",z=33),
    Prop(word("L07",3),end("L07",0.05),"window",("scr",0.64,0.37),size=150,seed=2,layer="screen",z=34),
    Prop(word("L07",5),end("L07",0.05),"magnifier",[(word("L07",5),"scr",0.25,0.45),(end("L07",0),"scr",0.75,0.2)],size=95,layer="screen",z=36),
    Prop(word("L07",9),end("L07",0.05),"lock",("scr",0.5,0.33),size=120,layer="screen",z=37),
    Stamp(word("L07",10),end("L07",0.05),"GOV SITES ONLY",pos=("scr",0.5,0.53),size=60,rot=-5,col=(150,40,30))]
# ---- L08 June 30, 2023: Korea jumps, calendar
A+=[Cutout(at("L08",-0.1),end("L08",0.15),"KOR",tex=KR,lift=[(at("L08",0.0),20),(word("L08",2),70),(word("L08",3,0.3),24)],z=5),
    Prop(word("L08",2,-0.05),end("L08",0.1),"calendar",("scr",0.5,0.25),size=130,month="JUN",day="30",year="2023",layer="screen",z=33),
    Stamp(word("L08",4,0.1),end("L08",0.1),"LIVE",pos=("scr",0.72,0.36),size=70,rot=12,col=GREEN)]
# ---- L09 three map apps (generic phones, no logos)
for i,(wi,col) in enumerate(((4,(3,199,90)),(5,(255,205,0)),(8,(60,110,255)))):
    x=0.19+0.31*i
    A.append(Prop((at("L09",-0.05) if i==0 else word("L09",wi,-0.1)),end("L09",0.1),"phone",[((at("L09",-0.05) if i==0 else word("L09",wi,-0.1)),"scr",x,1.2),((at("L09",0.3) if i==0 else word("L09",wi,0.25)),"scr",x,0.34)],size=200,screen=ui_map(col),rot=(i-1)*6,layer="screen",z=33+i,sound="whoosh"))
# ---- L10/L11 search → nearest pops up
A+=[Prop(at("L10",-0.1),end("L11",0.15),"phone",[(at("L10",-0.1),"scr",0.5,1.25),(at("L10",0.3),"scr",0.5,0.33)],size=290,layer="screen",z=33,sound="whoosh",
         screen=Dyn(lambda t,tl:ui_map((40,175,95),route=seg(t,T(word("L11",1),tl),T(word("L11",3),tl)),search=seg(t,T(word("L10",3),tl),T(end("L10"),tl)),found=t-T(word("L11",4),tl),t=t))),
    Prop(word("L10",3),end("L11",0.1),"magnifier",[(word("L10",3),"scr",0.80,0.40),(end("L10"),"scr",0.74,0.36)],size=60,layer="screen",z=36),
    Pulse(word("L11",4),end("L11",0.2),("scr",0.5,0.33),col=GREEN,maxr=320),
    Stamp(word("L11",4,0.05),end("L11",0.05),"FOUND",pos=("scr",0.76,0.54),size=58,rot=8,col=GREEN)]
# ---- L12/L13 back to the hook
A+=[Prop(word("L12",3,-0.1),tot(-0.6),"siren",SEOUL,size=84),Pulse(word("L12",3),end("L12",0.3),SEOUL,maxr=260),
    Prop(word("L12",7),end("L12",0.2),"shelter",(128.05,36.95),size=72),Route(word("L12",6,0.1),end("L12",0.2),[SEOUL,(127.35,37.35),(127.65,37.05),(128.0,36.98)],dur=0.7,head="dot"),
    Glow(at("L12",0.15),end("L12",0.25),shape="KOR",col=(60,255,120),fill=0.10,minarea=0.02),
    Prop(word("L12",10),end("L12",0.25),"check",("scr",0.8,0.2),size=70,layer="screen",z=33),
    Cutout(end("L12",-0.05),tot(-0.55),"KOR",tex=KR,lift=26,popin=False,z=5),
    Prop(at("L13",0.2),tot(-0.6),"siren",BUSAN,size=66),Prop(at("L13",0.5),tot(-0.6),"siren",DAEGU,size=58),Pulse(at("L13",0.0),tot(-0.6),SEOUL,maxr=260)]
CAM=Cam([(0,*V0[:2],V0[2],"sat"),(end("L01",0.1),127.75,36.05,7000*1.05),(at("L02",0.3),127.7,36.1,9000),(end("L02",-0.1),127.7,36.1,9400),
    (at("L03",0.0),127.8,36.0,8600),(end("L03",0.05),127.8,36.0,9100),
    (at("L04",-0.1),BUK[0],BUK[1]+0.01,70000),(end("L04",0.1),BUK[0],BUK[1]+0.01,76000),
    (at("L05",0.0),*SEOUL,42000),(end("L05",0.0),*SEOUL,50000),
    (at("L07",-0.15),*SEOUL,26000,"parch"),(end("L07",0.0),SEOUL[0]+0.03,SEOUL[1],30000),
    (at("L08",-0.2),127.8,36.1,8800,"sat"),(end("L08",0.0),127.8,36.1,9400),
    (at("L09",-0.1),*SEOUL,30000),(end("L09"),*SEOUL,34000),(at("L10",0.0),*SEOUL,52000),(end("L11",0.0),*SEOUL,62000),
    (at("L12",0.25),*V0[:2],V0[2]*0.93),(end("L12",0.3),*V0[:2],V0[2])],drift=0.025,hook=dict(ll=(127.8,36.6),s=450,land=1.15,back=1.25))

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
    tilt=[(0,22,-4,1.04),(end("L02",0.0),22,-4,1.04),(at("L03",0.1),34,-9,1.08),(end("L03",-0.05),36,-6,1.08),(at("L04",-0.3),0,0,1.0),
          (end("L07",0.0),0,0,1.0),(at("L08",0.1),30,7,1.06),(end("L08",0.0),32,5,1.06),(at("L09",-0.1),0,0,1.0),(end("L11",0.0),0,0,1.0),(at("L12",0.3),22,-4,1.04),(tot(0),22,-4,1.04)],
    transitions=[(at("L07",-0.2),"flip",0.45)],
    blurs=[(0.15,1.0,4),(tot(-1.2),tot(-0.15),4),(at("L04",-0.45),at("L04",-0.05),4),(at("L05",-0.35),at("L05",0.0),3),(at("L08",-0.55),at("L08",-0.1),4),(at("L12",-0.2),at("L12",0.25),4)])
if __name__=="__main__": run(EPI)
