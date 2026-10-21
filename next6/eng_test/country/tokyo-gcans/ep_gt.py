"""tokyo-gcans on the geo_template (GeoGlobeTales style).  Real positions: shafts 1-5 from MLIT / ja.wikipedia coordinates,
field + tank axis read off the GSI aerial (tank rectangle 177x78 m drawn at the field = approximate footprint)."""
import sys,math; sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
from gt import *
EP="/workspace/next6/eng_test/country/tokyo-gcans"; GK="/workspace/next6/eng_test/country/grok"
JP=M.japan_flag()
FIELD=(139.811051,35.996293); PUMPB=(139.811695,35.997552); RIVER=(139.8152,35.9985)
S=[(139.81006,35.99544),(139.79711,35.99033),(139.77606,35.99194),(139.76067,35.99347),(139.74717,35.99300)]   # shaft 1..5
TOKYO_C=(139.75,35.69); KASU=(139.752,35.975)
BLUE=(60,150,240); WATER=(70,160,255); CONC=(176,176,170)
def ll(c,dx,dy):   # local metres -> lon/lat
    return (c[0]+dx/(111320*math.cos(math.radians(c[1]))),c[1]+dy/110540)
BR=math.radians(35); UX,UY=math.sin(BR),math.cos(BR); VX,VY=math.cos(BR),-math.sin(BR)     # long axis bearing 35 deg
def tankpt(u,v,c=FIELD): return ll(c,UX*u+VX*v,UY*u+VY*v)
TANK=[np.array([tankpt(u,v) for u,v in ((-88.5,-39),(88.5,-39),(88.5,39),(-88.5,39))])]
CEN=(139.8110,35.9954)      # camera centre kept south of the 36.000N map-sheet seam in the GSI mosaic
VF=(*CEN,8600000); VT=(*CEN,9600000)
TUN_C=(139.7785,36.0010); VTUN=(*TUN_C,700000)
VPUMP=(139.8128,35.9952,7000000)
A=[]
def pitchlines(cv,view,t,a,cut):
    """white pitch markings on the lifted field cut-out"""
    if t<cut.t0 or t>cut.t1+0.2: return
    al=cut.life(t)*cut.kout(t); lift=cut.anim("lift",t,cut.lift0)
    def P_(u,v): x,y=scr(view,*tankpt(u,v)); return (x,y-lift)
    pw=R.P((255,255,255),0.85*al,stroke=max(2,view[2]/5e6*3))
    cv.drawPath(R.poly([P_(-52,-34),P_(52,-34),P_(52,34),P_(-52,34)]),pw); cv.drawLine(*P_(0,-34),*P_(0,34),pw)
    c=P_(0,0); cv.drawCircle(*c,view[2]/5.16e6*9.15,pw)
    for sg in (-1,1): cv.drawPath(R.poly([P_(sg*52,-20),P_(sg*36,-20),P_(sg*36,20),P_(sg*52,20)],False),pw)
# ---- hook / loop: the football field pops up off the aerial, ball bouncing
TANKF=Cutout(0.6,end("L02",-0.6),TANK,col=(96,196,82),side=(52,112,44),thick=12,lift=[(0,12),(word("L01",4),12),(word("L01",5),26),(end("L01"),14)],popin=False,wave=False,minarea=0,edge=(255,255,255),z=5)
A+=[TANKF,
    Prop(0.95,end("L01",0.2),"football",(FIELD[0],FIELD[1]+0.0002),size=70,z=30),
    Pulse(word("L01",4),end("L01",0.1),FIELD,col=(255,211,77),maxr=230),
    Custom(0.6,end("L02",-0.6),lambda cv,view,t,a:pitchlines(cv,view,t,a,TANKF),z=6),
    Counter(word("L01",5),end("L01",0.15),"?",pos=("scr",0.76,0.24),size=170,glow=(255,211,77))]
# ---- L02 just north of Tokyo, in Kasukabe: Japan flag cut-out, then Tokyo + Saitama prefectures, pin
A+=[Cutout(at("L02",0.05),word("L02",2,0.05),"JPN",tex=JP,lift=20,z=6,minarea=0.05),
    Cutout(word("L02",2,-0.05),end("L02",0.15),[r for r in rings_of(("JPN","Tokyo")) if np.asarray(r)[:,1].min()>35.3],col=(222,50,60),lift=14,thick=10,hatch=True,z=7),
    Cutout(word("L02",3,0.05),end("L02",0.15),("JPN","Saitama Prefecture"),col=(245,205,90),lift=8,thick=8,z=6,wave=False,hatch=True),
    Arrow(word("L02",1,0.2),end("L02",0.1),TOKYO_C,(KASU[0],KASU[1]-0.02),dur=0.4,col=(255,255,255),w=12,bend=0.2),
    Prop(word("L02",5,-0.1),end("L02",0.15),"mappin",KASU,size=60,col=(232,50,60),z=20),
    Label(word("L02",5),end("L02",0.15),"KASUKABE",(KASU[0]+0.30,KASU[1]+0.05),size=46,z=21),
    Label(word("L02",3,0.1),end("L02",0.15),"TOKYO",(139.45,35.55),size=50,z=21),
    CurveLabel(word("L02",3,0.15),end("L02",0.15),"SAITAMA",[(138.72,35.99),(139.08,36.07),(139.44,36.02)],size=50,z=22)]
# ---- L03 concrete tank, 22 m underground: the footprint pops out as an extruded concrete block, lid lifts, inset of the interior
TANKC=Cutout(at("L03",0.1),end("L09",0.4),TANK,col=CONC,side=(120,118,112),thick=24,edge=(250,250,245),
           lift=[(at("L03",0.1),10),(word("L03",2),30),(at("L05",0),30),(word("L05",9),48),(word("L05",10,0.4),30)],
           lid=[(word("L03",4),0),(word("L03",5),90),(end("L03",0.1),90),(at("L04",0.3),0)],lid_glow=WATER,
           fill=[(word("L09",4),0.0),(word("L09",6,0.3),1.05)],fill_col=WATER,fill_from=(0.95,0.95),wave=False,minarea=0,z=6)
A+=[TANKC,
    Inset(word("L03",4,-0.1),end("L03",0.15),f"{GK}/T1_a.jpg",crop=(0.0,0.05,1.0,0.62),box=(0.5,0.27,0.84),aspect=0.74,rot=-2,pan=((0,0.04,1.02),(0,-0.04,1.12)),tag="UNDER THE FIELD"),
    Stamp(word("L03",5),end("L03",0.1),"-22 m",pos=("scr",0.74,0.50),size=80,rot=-7,col=(40,110,220))]
# ---- L04 177 m long: dimension bar along the long axis + single value
def dim(cv,view,t,a):
    k=eo(seg(t,a.t0,a.t0+0.45)); al=clamp(1-(t-a.t1)/0.2) if t>a.t1 else 1
    if k<=0 or al<=0: return
    p0=scr(view,*tankpt(-88.5,-62)); p1=scr(view,*tankpt(88.5,-62)); m=((p0[0]+p1[0])/2,(p0[1]+p1[1])/2)
    q0=(m[0]+(p0[0]-m[0])*k,m[1]+(p0[1]-m[1])*k); q1=(m[0]+(p1[0]-m[0])*k,m[1]+(p1[1]-m[1])*k)
    pw=R.P((255,211,77),al,stroke=9); cv.drawLine(*q0,*q1,R.P((0,0,0),0.4*al,stroke=13,blur=3)); cv.drawLine(*q0,*q1,pw)
    for q in (q0,q1): cv.drawCircle(*q,12,R.P((255,211,77),al)); cv.drawCircle(*q,12,R.P(R.INK,al,stroke=3))
A+=[Measure(at("L04",-0.05),end("L04",0.1),tankpt(-88.5,-58),tankpt(88.5,-58),"177 m",sub="(581 ft)",size=74,side=-1),
    Measure(word("L04",3,-0.1),end("L04",0.1),tankpt(102,-39),tankpt(102,39),"78 m",sub="(256 ft)",size=50,side=1,z=19),
    Prop(word("L04",2),end("L04",0.1),"train",[(word("L04",2),"scr",-0.3,0.88),(end("L04",0.1),"scr",0.45,0.88)],size=62,cars=3,layer="screen",z=34,sound="whoosh")]
# ---- L05 59 pillars, ~500 t each, keep it from floating up
PIL=[(u,v) for v in (-24,-8,8,24) for u in np.linspace(-76,76,15)][:59]
def pillars(cv,view,t,a):
    al=clamp(1-(t-a.t1)/0.25) if t>a.t1 else 1
    if al<=0: return
    lift=TANKC.anim("lift",t,30)
    for i,(u,v) in enumerate(PIL):
        tk=a.t0+0.012*i; k=clamp(spring(t-tk),0,1.2) if t>=tk else 0
        if k<=0: continue
        x,y=scr(view,*tankpt(u,v)); y-=lift; r=max(3.5,view[2]/5.6e6*7)*k
        cv.drawCircle(x+2,y+3,r,R.P((0,0,0),0.35*al)); cv.drawCircle(x,y,r,R.P((235,232,222),al)); cv.drawCircle(x,y,r,R.P(R.INK,0.7*al,stroke=1.6))
A+=[Custom(at("L05",0.0),end("L05",0.15),pillars,sounds=[(at("L05",0.0),"tick",-29),(at("L05",0.3),"tick",-30),(at("L05",0.6),"tick",-31)],z=9),
    Counter(word("L05",0,0.02),word("L05",3,-0.1),"59",pos=("scr",0.5,0.2),size=160,sub="PILLARS",glow=(255,211,77)),
    Counter(word("L05",3),word("L05",6),"~500 t",pos=("scr",0.5,0.2),size=150,sub="EACH",glow=(255,140,90))]
for i,x in enumerate((0.3,0.5,0.7)):
    A.append(Prop(word("L05",3,0.08*i),end("L05",0.1),"weight",[(word("L05",3,0.08*i),"scr",x,0.28),(word("L05",4,0.08*i),"scr",x,0.44)],size=100,txt="500 t",layer="screen",z=33,sound="thud" if i==0 else None))
for i,x in enumerate((0.25,0.42,0.58,0.75)):
    A.append(Arrow(word("L05",8,0.06*i),end("L05",0.1),("scr",x,0.80),("scr",x,0.62),dur=0.3,col=WATER,w=16,bend=0.0,layer="screen",z=32))
A+=[Label(word("L05",8),end("L05",0.1),"GROUNDWATER",("scr",0.5,0.86),size=40,col=R.C((200,230,255)),layer="screen",z=33),
    Stamp(word("L05",10),end("L05",0.1),"HELD DOWN",pos=("scr",0.5,0.50),size=66,rot=-6,col=(214,40,52))]
# ---- L07 end of a flood tunnel, 50 m down: real shaft points, tunnel draws on westward
def tunnel(cv,view,t,a):
    k=eio(seg(t,a.t0,a.t0+1.3)); al=clamp(1-(t-a.t1)/0.25) if t>a.t1 else 1
    if al<=0: return
    pts=[scr(view,*p) for p in S]; L=[math.dist(pts[i],pts[i+1]) for i in range(4)]; tot=sum(L); d=k*tot
    path=[pts[0]]
    for i in range(4):
        if d<=0: break
        u=min(1,d/L[i]); path.append((pts[i][0]+(pts[i+1][0]-pts[i][0])*u,pts[i][1]+(pts[i+1][1]-pts[i][1])*u)); d-=L[i]
    w=26
    cv.drawPath(R.poly(path,False),R.P((0,0,0),0.45*al,stroke=w+12,blur=6)); cv.drawPath(R.poly(path,False),R.P((30,40,60),al,stroke=w+6))
    cv.drawPath(R.poly(path,False),R.P((50,70,100),al,stroke=w))
    fl=a.kw.get("flow")
    if fl:      # water racing west->east
        f=eio(seg(t,T(fl[0],a.tl),T(fl[1],a.tl)))
        if f>0:
            rev=pts[::-1]; Lr=L[::-1]; d=f*tot; pp=[rev[0]]
            for i in range(4):
                if d<=0: break
                u=min(1,d/Lr[i]); pp.append((rev[i][0]+(rev[i+1][0]-rev[i][0])*u,rev[i][1]+(rev[i+1][1]-rev[i][1])*u)); d-=Lr[i]
            cv.drawPath(R.poly(pp,False),R.P(WATER,al,stroke=w-6)); cv.drawPath(R.poly(pp,False),R.P((190,230,255),0.6*al,stroke=6))
    for i,p in enumerate(pts):
        tk=a.t0+0.25*i*1.3/1.0*0.8; kk=clamp(spring(t-tk),0,1.2) if t>=tk else 0
        if kk>0:
            cv.drawCircle(*p,22*kk,R.P((235,240,248),al)); cv.drawCircle(*p,22*kk,R.P(R.INK,al,stroke=4)); cv.drawCircle(*p,10*kk,R.P((40,60,90),al))
A+=[Custom(at("L07",0.0),end("L09",0.2),tunnel,sounds=[(at("L07",0.0),"sweep",-30)],z=8),
    Glow(at("L07",0.05),end("L08",0.1),line=list(S),col=(60,200,255),rim=(220,250,255),width=12,draw=1.3,z=9),
    Tag(word("L07",6),end("L07",0.1),"FLOOD TUNNEL  6.3 km",(S[2][0],S[2][1]),off=(0,-150),size=40),
    BigNum(word("L07",7),end("L07",0.1),"-50 m",(S[2][0]+0.003,S[2][1]-0.0040),size=170,glow=(60,140,255),z=22),
    Label(at("L07",0.3),end("L07",0.1),"TANK",(S[0][0]+0.0015,S[0][1]+0.0045),size=40)]
# ---- L08 rivers overflow, water drops down giant shafts (rain clouds over the real shaft points) + shaft inset
for i,j in enumerate((4,2,1)):
    lon,lat=S[j]
    A+=[Prop(at("L08",0.1+0.15*i),end("L08",0.1),"cloud",(lon,lat+0.0105),size=95,rain=1.0,sound="whoosh" if i==0 else None,z=14),
        Prop(word("L08",3,0.12*i),end("L08",0.1),"drop",[(word("L08",3,0.12*i),lon,lat+0.006),(word("L08",5,0.12*i),lon,lat+0.0006)],size=34,z=15,sound="boop" if i<2 else None),
        Pulse(word("L08",5,0.12*i),end("L08",0.1),(lon,lat),col=WATER,maxr=110,z=7)]
A+=[Swarm(word("L08",3,-0.1),end("L08",0.05),"drop",110,("box",S[4][0]-0.006,S[4][1]-0.004,S[0][0]+0.004,S[0][1]+0.012),size=20,mode="rain",dur=1.4,seed=11,sound="boop",z=13),
    Prop(word("L08",1),end("L08",0.1),"wave",("scr",0.22,0.62),size=70,layer="screen",z=30),
    Inset(word("L08",6,-0.15),end("L08",0.15),f"{GK}/T3_b.jpg",crop=(0.0,0.12,1.0,0.70),box=(0.5,0.27,0.80),aspect=0.80,rot=2,pan=((0,-0.06,1.02),(0,0.05,1.12)),tag="GIANT SHAFTS")]
# ---- L09 races through the tunnel and lands here (drop rides the tunnel, tank fills)
A+=[Route(word("L09",0,-0.1),end("L09",0.2),S[::-1],dur=[(word("L09",0,-0.1),0.0),(word("L09",2),0.25),(word("L09",3),0.5),(word("L09",4),0.75),(word("L09",5,0.1),1.0)],head="drop",head_size=46,z=16),
    Stamp(word("L09",6),end("L09",0.15),"HERE",pos=("scr",0.72,0.30),size=78,rot=8,col=(40,110,220))]
# ---- L10 four pumps -> Edogawa
for i in range(4):
    A.append(Prop(word("L10",0,0.1*i),end("L11",0.15),"pump",("scr",0.20+0.17*i,0.30),size=84,on=1.0,layer="screen",z=33))
A+=[Label(word("L10",6,-0.1),end("L12",0.1),"EDOGAWA RIVER",(139.8150,35.99915),size=44,col=R.C((200,232,255)),z=20)]
for i in range(3):
    A.append(Arrow(word("L10",2,0.08*i),end("L12",0.0),(PUMPB[0]+0.0004*i-0.0004,PUMPB[1]-0.0004*i),(RIVER[0]+0.0008,RIVER[1]-0.0008*i),dur=0.4,col=WATER,w=15,bend=0.25,z=12))
A+=[Prop(word("L10",7),end("L12",0.1),"wave",(RIVER[0]+0.0012,RIVER[1]-0.0016),size=70,z=14)]
# ---- L11 200 m3/s single value + clock
A+=[Counter(at("L11",-0.02),end("L11",0.1),"200 m³/s",pos=("scr",0.5,0.2),size=136,sub="PUMPED OUT",glow=(110,190,255)),
    Prop(word("L11",3),end("L12",0.1),"clock",("scr",0.80,0.38),size=60,turns=Dyn(lambda t,tl:(t-T(word("L11",3),tl))),layer="screen",z=34)]
# ---- L12 a school pool every single second: pools pop one per second-tick
for i in range(5):
    A.append(Prop(word("L12",3,0.42*i-0.1),end("L12",0.1),"pool",[(word("L12",3,0.42*i-0.1),"scr",0.14+0.15*i,0.88),(word("L12",3,0.42*i+0.2),"scr",0.14+0.15*i,0.30)],size=92,layer="screen",z=35,sound="splash" if i%2==0 else "tick"))
A+=[KeyWord(word("L12",6),end("L12",0.1),"EVERY SECOND",pos=("scr",0.5,0.47),size=66)]
# ---- L13 roof: back to the field (loop)
TANKE=Cutout(at("L13",0.2),tot(-0.55),TANK,col=(96,196,82),side=(52,112,44),thick=12,lift=[(at("L13",0.2),0),(word("L13",4),26),(word("L13",5,0.2),12)],popin=False,wave=False,minarea=0,edge=(255,255,255),z=5)
A+=[TANKE,Custom(at("L13",0.2),tot(-0.55),lambda cv,view,t,a:pitchlines(cv,view,t,a,TANKE),z=6),
    Prop(word("L13",7),tot(-0.6),"football",(FIELD[0],FIELD[1]+0.0002),size=70,z=30)]
CAM=Cam([(0,*VF),(end("L01",0.05),*CEN,9400000),
    (at("L02",0.25),137.8,36.3,2400),(word("L02",2,-0.15),137.9,36.2,2600),(word("L02",3,0.1),139.62,35.84,21000),(end("L02",0.05),139.62,35.84,23000),
    (at("L03",0.25),*CEN,8400000),(end("L03"),*CEN,9000000),(at("L04",0.3),*CEN,8600000),(end("L04"),*CEN,9000000),
    (at("L05",0.2),*VT),(end("L05",0.0),*CEN,10400000),
    (at("L07",0.2),*VTUN),(end("L08"),TUN_C[0],TUN_C[1],760000),
    (word("L09",4),S[1][0]+0.004,35.9945,1200000),(end("L09",0.0),*CEN,7600000),
    (at("L10",0.2),*VPUMP),(end("L12",0.0),VPUMP[0],VPUMP[1],7600000),
    (at("L13",0.45),CEN[0],CEN[1],VF[2]*0.95),(end("L13",-0.3),*VF)],drift=0.025,hook=dict(ll=(138.6,36.2),s=450,land=1.15,back=1.25))
EPI=Episode("tokyo-gcans",EP,
    layers=[("world4",0,0,0),("asia6",260,600,0.04),("kanto9",2100,4700,0.05),("gc_s2_12",60000,110000,0.05),("gc14",250000,420000,0.04),("gc16_sf",1100000,1600000,0.04),("gc17w_sf",3000000,3500000,0.04),("gc18_sf",6000000,7200000,0.03)],
    cam=CAM,actors=A,
    caps={"L02":["Just north of Tokyo,","in Kasukabe,"],"L03":["there's a concrete tank,","22 m underground."],"L04":["177 meters long."],
          "L05":["59 pillars,","about 500 tons each,","keep it from floating up."],"L07":["It's the end","of a flood tunnel,","50 m below the ground."],
          "L08":["When rivers overflow,","water drops down giant shafts,"],"L09":["races through the tunnel,","and lands here."],"L10":["Four pumps push it","into the Edogawa River:"],
          "L11":["200 m³ a second."],"L01":["What's hiding under","this football field?"],"L12":["That's a school pool,","every single second."],"L13":["And up on the roof?","People just play football."]},
    music=dict(file="/workspace/next6/eng_test/b1/build/bgm.wav",start=0,db=-18,duck=-3),
    badge=end("L13",-1.2),gaps={},default_gap=0.15,head=0.0,tail=0.45,
    extra_sfx=[(0.02,"whooshL",-28),(tot(-1.25),"whooshL",-30),(at("L02",0.0),"whooshL",-29),(word("L02",2,-0.15),"zoom",-31),(at("L03",0.0),"whooshL",-30),(at("L07",0.0),"whooshL",-30),(word("L09",4),"whoosh",-31),(at("L10",0.0),"whoosh",-31),(at("L13",0.2),"whooshL",-30),(word("L13",7),"boop",-30)],
    tilt=[(0,0,0,1.0),(end("L05",0.0),0,0,1.0),(at("L07",0.3),32,-9,1.22),(end("L08",0.0),34,-5,1.22),(word("L09",4),24,-3,1.12),(end("L09",0.0),0,0,1.0),(tot(0),0,0,1.0)],
    transitions=[(at("L07",-0.12),"flip",0.45)],
    blurs=[(0.15,1.05,4),(tot(-1.2),tot(-0.15),4),(end("L01",0.0),at("L02",0.2),4),(word("L02",2,-0.15),word("L02",3,0.05),3),(end("L02",0.0),at("L03",0.2),4),(end("L05",0.05),at("L07",0.15),4),(end("L12",0.05),at("L13",0.35),4)])
if __name__=="__main__": run(EPI)
