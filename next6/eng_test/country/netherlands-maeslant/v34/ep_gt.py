"""netherlands-maeslant on the geo_template (GeoGlobeTales style).
Gate geometry = measured on the PDOK 25 cm aerial (build/assets/gates.json): wall = arc of radius R about the ball joint P,
closing = rotation about P by rot_close (the two wall circles meet mid-channel), drawn as extruded white pieces on a gate-free (inpainted) aerial."""
import sys,math,json; sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
from gt import *
EP="/workspace/next6/eng_test/country/netherlands-maeslant"
GJ=json.load(open(f"{EP}/build/assets/gates.json")); LON0,LAT0=GJ["origin"]
REARTH=6378137.0; K0=REARTH*math.cos(math.radians(LAT0)); MX0,MY0=M.merc(LON0,LAT0); MX0=float(MX0); MY0=float(MY0)
def loc2scr(view,x,y):       # local metres (east,north; mercator-scaled frame like geo3d.Frame) -> screen px
    mx=MX0+x/K0; my=MY0+y/K0; return (W/2+(mx-view[0])*view[2], CY-(my-view[1])*view[2])
def loc2ll(x,y):
    lon=LON0+math.degrees(x/K0); lat=math.degrees(2*math.atan(math.exp(MY0+y/K0))-math.pi/2); return (lon,lat)
NL=fx.flag_nl()
ROTT=(4.4777,51.9244); BAR=loc2ll(0,0)
WATER=(60,150,240); WHITE=(246,247,244)
def arc_range(g):
    a0,a1,ac=g["aA"],g["aB"],g["aC"]
    lo,hi=sorted((a0,a1))
    if not (lo<=ac<=hi):          # arc passes through +-pi
        if a1<a0: a1+=2*math.pi
        else: a0+=2*math.pi
    return a0,a1
GATES=[]
for k in ("N","S"):
    g=GJ["gates"][k]; a0,a1=arc_range(g); GATES.append(dict(P=np.array(g["P"]),R=g["R"],a0=a0,a1=a1,rot=g["rot_close"],lead=g["lead"]))
V_BAR=(*BAR,4000000)
SW=lambda tl:(T(at("L07",0.35),tl),T(word("L08",3,0.45),tl))
def st(t,tl,a,b): return eio(seg(t,T(a,tl),T(b,tl)))
class Gates(Actor):
    """the two Maeslant gates: truss arms + curved wall, extruded; swing (rotate about the joint), fill (blue), sink (lower + water tint)"""
    z=9
    def draw(s,cv,view,t):
        tl=s.tl
        reset=t>T(end("L12",0.0),tl)     # gates are back in the docks (reopened off-screen) for the loop
        sw=0 if reset else st(t,tl,at("L07",0.35),word("L08",3,0.45))
        fl=0 if reset else st(t,tl,word("L08",4),word("L08",6,0.35))
        sk=0 if reset else st(t,tl,word("L08",8),end("L08",0.25))
        pop=s.kw.get("pop")
        lift_pop=0
        if pop:
            for p in pop:
                tp=T(p,tl); lift_pop=max(lift_pop,28*math.sin(math.pi*clamp((t-tp)/0.5)) if tp<=t<=tp+0.5 else 0)
        ppm=view[2]/K0                 # px per metre
        lift=(14+lift_pop)*(1-0.85*sk)
        for g in GATES:
            th=g["rot"]*sw; P=g["P"]
            aa=np.linspace(g["a0"],g["a1"],40)+th
            def pt(r,a): return loc2scr(view,P[0]+r*math.cos(a),P[1]+r*math.sin(a))
            wall=[pt(g["R"]+10,a) for a in aa]+[pt(g["R"]-10,a) for a in aa[::-1]]
            Ae=g["a0"]+th; Be=g["a1"]+th; J=loc2scr(view,*P)
            arms=[]
            for e in (Ae,Be):
                e2=e+(0.035 if e==Ae else -0.035)
                arms.append([J,pt(g["R"]-6,e),pt(g["R"]-6,e2)])
            braces=[]
            for u in np.linspace(0.25,0.92,6):
                pa=pt((g["R"]-6)*u,Ae); pb=pt((g["R"]-6)*u,Be); braces.append((pa,pb))
            wp=R.poly(wall)
            # shadow
            for path in [wp]+[R.poly(a) for a in arms]:
                sh=skia.Path(path); sh.offset(lift*0.4+4,lift*0.8+6); cv.drawPath(sh,R.P((0,0,0),0.35*(1-0.7*sk),blur=5+lift*0.3))
            for (pa,pb) in braces:
                cv.drawLine(pa[0]+lift*0.4+4,pa[1]+lift*0.8+6,pb[0]+lift*0.4+4,pb[1]+lift*0.8+6,R.P((0,0,0),0.25*(1-0.7*sk),stroke=max(2,4*ppm),blur=3))
            col=tuple(int(WHITE[i]*(1-0.55*sk)+WATER[i]*0.55*sk) for i in range(3))
            def ext(path,th_px):
                top=skia.Path(path); top.offset(0,-lift)
                for i in range(int(th_px),0,-2):
                    q=skia.Path(top); q.offset(0,i); cv.drawPath(q,R.P(R.shade(col,0.62+0.2*i/max(1,th_px))))
                return top
            # arms (truss) first, then wall on top
            for a in arms:
                top=ext(R.poly(a),max(3,10*ppm)); cv.drawPath(top,R.P(col)); cv.drawPath(top,R.P(R.INK,0.8,stroke=2))
            for (pa,pb) in braces:
                cv.drawLine(pa[0],pa[1]-lift,pb[0],pb[1]-lift,R.P(R.INK,0.8,stroke=max(3,5*ppm)+2)); cv.drawLine(pa[0],pa[1]-lift,pb[0],pb[1]-lift,R.P(col,1,stroke=max(3,5*ppm)))
            top=ext(wp,max(6,22*ppm))
            cv.drawPath(top,R.P(col))
            if fl>0:            # water fills the hollow wall from the leading end
                n=int(len(aa)*fl); lead_first=g["lead"]=="A"
                idx=range(0,n) if lead_first else range(len(aa)-n,len(aa))
                if n>1:
                    sel=[aa[i] for i in idx]
                    fp=R.poly([pt(g["R"]+5,a) for a in sel]+[pt(g["R"]-5,a) for a in sel[::-1]]); fp.offset(0,-lift)
                    cv.drawPath(fp,R.P(WATER,0.92*(1-0.5*sk)))
            cv.drawPath(top,R.P(R.INK,0.85,stroke=2.5))
            # ball joint
            cv.drawCircle(J[0],J[1]-lift*0.5,max(6,9*ppm),R.P((120,124,130))); cv.drawCircle(J[0],J[1]-lift*0.5,max(6,9*ppm),R.P(R.INK,1,stroke=2.5))
            if sk>0.02:        # water closing over the sinking wall
                wq=skia.Path(top); cv.drawPath(wq,R.P((40,90,130),0.45*sk))
                cv.drawPath(wq,R.P((220,240,255),0.6*sk*(0.5+0.5*math.sin(t*9)),stroke=3))
def gauge(cv,view,t,a):
    """storm-surge gauge: water column rises to the 3 m mark"""
    al=a.life(t)*a.kout(t)
    if al<=0: return
    x,y0,h,w=W*0.62,H*0.47,H*0.26,120
    k=clamp(spring(t-a.t0),0,1.15); cv.save(); cv.translate(x,y0); cv.scale(k,k)
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2-10,-h-10,w/2+10,10),24,24),R.P((0,0,0),0.35*al,blur=10))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2,-h,w/2,0),18,18),R.P((245,246,248),0.95*al))
    lv=eio(seg(t,T(a.kw["rise"][0],a.tl),T(a.kw["rise"][1],a.tl)))*0.86+0.04*math.sin(t*5)
    cv.save(); cv.clipRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2,-h,w/2,0),18,18),True)
    cv.drawRect(skia.Rect(-w/2,-h*lv,w/2,0),R.P(a=al,shader=R.vgrad(-h*lv,0,(90,175,250),(30,90,190)))); cv.restore()
    for i in range(1,4):
        yy=-h*0.86*i/3; cv.drawLine(-w/2,yy,-w/2+34,yy,R.P(R.INK,al,stroke=5))
        M.label(cv,f"{i} m",w/2+70,yy+14,40,al,1)
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2,-h,w/2,0),18,18),R.P(R.INK,al,stroke=5)); cv.restore()
def joint(cv,view,t,a):
    """big shaded ball joint at the north gate's pivot (stylised, enlarged)"""
    al=a.life(t)*a.kout(t)
    if al<=0: return
    P=GATES[0]["P"]; x,y=loc2scr(view,*P); r=70*clamp(spring(t-a.t0),0,1.2)
    cv.drawCircle(x+10,y+16,r,R.P((0,0,0),0.4*al,blur=10))
    cv.drawCircle(x,y,r*1.25,R.P((90,94,100),al)); cv.drawCircle(x,y,r*1.25,R.P(R.INK,al,stroke=4))
    sh=skia.GradientShader.MakeRadial((x-r*0.35,y-r*0.35),r*1.3,[R.C((250,250,252)),R.C((160,166,176)),R.C((70,74,84))],[0,0.55,1])
    cv.drawCircle(x,y,r,R.P(a=al,shader=sh)); cv.drawCircle(x,y,r,R.P(R.INK,al,stroke=4))
A=[]
# ---- hook (frame 0 = loop end): the barrier from above, two white gates in their docks, ships, '?'
A+=[Gates(-1,None,pop=[word("L01",7),word("L03",1)]),
    Prop(-1,end("L01",0.2),"ship",[(0,*loc2ll(-480,330)),(end("L01",0.2),*loc2ll(-120,30))],size=60,sound=None,z=12),
    Prop(at("L01",0.9),end("L01",0.2),"ship",[(at("L01",0.9),*loc2ll(380,-330)),(end("L01",0.2),*loc2ll(150,-120))],size=52,flip=True,z=12),
    Prop(-1,end("L01",0.2),"wave",("scr",0.16,0.30),size=70,sound=None,layer="screen",z=30),
    Prop(at("L01",0.5),end("L01",0.2),"wave",("scr",0.30,0.20),size=56,layer="screen",z=30),
    Pulse(word("L01",7),end("L01",0.1),loc2ll(*GATES[0]["P"]),col=(255,211,77),maxr=200),
    Pulse(word("L01",7,0.1),end("L01",0.1),loc2ll(*GATES[1]["P"]),col=(255,211,77),maxr=200),
    Counter(word("L01",11,-0.1),end("L01",0.15),"?",pos=("scr",0.76,0.24),size=170,glow=(255,211,77))]
# ---- L02 Maeslant Barrier near Rotterdam: NL flag cut-out pops, pins
A+=[Cutout(at("L02",0.1),word("L02",4,0.05),"NLD",tex=NL,lift=22,minarea=0.02,z=6),
    Prop(word("L02",3),end("L02",0.15),"mappin",BAR,size=56,col=(255,211,77),z=20),
    Tag(word("L02",3,0.1),end("L02",0.15),"MAESLANT BARRIER",BAR,off=(-40,-150),size=38),
    Prop(word("L02",6,-0.1),end("L02",0.15),"mappin",ROTT,size=56,col=(232,50,60),z=20),
    Label(word("L02",6),end("L02",0.15),"ROTTERDAM",(ROTT[0]+0.02,ROTT[1]-0.07),size=46,z=21)]
# ---- L03 each gate is 210 m wide: dimension along the north wall
def dim(cv,view,t,a):
    k=eo(seg(t,a.t0,a.t0+0.45)); al=clamp(1-(t-a.t1)/0.2) if t>a.t1 else 1
    if k<=0 or al<=0: return
    g=GATES[0]; P=g["P"]; r=g["R"]+38
    p0=loc2scr(view,P[0]+r*math.cos(g["a0"]),P[1]+r*math.sin(g["a0"])); p1=loc2scr(view,P[0]+r*math.cos(g["a1"]),P[1]+r*math.sin(g["a1"]))
    m=((p0[0]+p1[0])/2,(p0[1]+p1[1])/2); q0=(m[0]+(p0[0]-m[0])*k,m[1]+(p0[1]-m[1])*k); q1=(m[0]+(p1[0]-m[0])*k,m[1]+(p1[1]-m[1])*k)
    cv.drawLine(*q0,*q1,R.P((0,0,0),0.4*al,stroke=13,blur=3)); cv.drawLine(*q0,*q1,R.P((255,211,77),al,stroke=9))
    for q in (q0,q1): cv.drawCircle(*q,12,R.P((255,211,77),al)); cv.drawCircle(*q,12,R.P(R.INK,al,stroke=3))
A+=[Custom(word("L03",1),end("L03",0.1),dim,sounds=[(word("L03",1),"zap",-31)],z=12),
    Counter(word("L03",3,-0.05),end("L03",0.1),"210 m",pos=("scr",0.5,0.2),size=150,sub="EACH GATE",glow=(255,211,77))]
# ---- L04 one of the biggest moving structures on Earth: scale props + stamp
A+=[Globe(at("L04",0.0),end("L04",0.1),pos=("scr",0.5,0.36),r=240,lon0=-30,lat0=28,spin=14,pin=BAR,
           orbits=[dict(rx=330,ry=92,rot=-14,speed=2.4,tag="TOP",tag_t=1.1,col=(255,211,77))]),
    Prop(at("L04",0.0),end("L04",0.1),"ship",[(at("L04",0.0),"scr",-0.25,0.88),(end("L04",0.1),"scr",0.40,0.88)],size=80,layer="screen",z=33,sound="whoosh"),
    Stamp(word("L04",3),end("L04",0.1),"ONE OF THE BIGGEST",pos=("scr",0.5,0.585),size=58,rot=-4,col=(214,40,52))]
# ---- L06 forecast over 3 m: flat North Sea map, storm clouds, waves, gauge
A+=[Label(at("L06",0.1),end("L06",0.15),"NORTH SEA",(2.55,53.25),size=50,z=21),
    Prop(at("L06",0.2),end("L06",0.15),"cloud",(2.6,53.5),size=120,rain=1.0,dark=0.7,z=14),
    Prop(at("L06",0.45),end("L06",0.15),"cloud",(3.8,52.4),size=100,rain=1.0,dark=0.7,z=14,sound=None),
    Prop(word("L06",2),end("L06",0.15),"wave",(2.9,52.7),size=90,z=15),Prop(word("L06",3),end("L06",0.15),"wave",(3.6,53.3),size=80,z=15,sound=None),
    Swarm(word("L06",1),end("L06",0.15),"wave",45,("box",1.2,51.6,4.0,54.6),size=34,mode="pop",dur=1.0,seed=5,sound="whoosh",z=13),
    Arrow(word("L06",2),end("L06",0.15),(2.5,53.2),(3.9,52.2),dur=0.5,col=(255,255,255),w=14,bend=0.15),
    Custom(word("L06",4,-0.2),end("L06",0.15),gauge,rise=(word("L06",4),word("L06",7)),sounds=[(word("L06",4,-0.2),"popb",-28),(word("L06",6),"ding",-28)],layer="screen",z=34)]
A[-1].layer="screen"
# ---- L07 they close automatically
A+=[Stamp(word("L07",1),end("L07",0.25),"AUTOMATIC",pos=("scr",0.5,0.2),size=70,rot=-6,col=(40,110,220)),
    Prop(at("L07",0.0),end("L07",0.25),"lock",("scr",0.78,0.33),size=70,layer="screen",z=33,open_=0.0)]
# ---- L08 swing out, fill, sink: arrows on the swing, drops, splash pulses
for g in GATES:
    P=g["P"]; th=g["rot"]
    am=(g["a0"]+g["a1"])/2
    p0=loc2ll(P[0]+(g["R"]+60)*math.cos(am),P[1]+(g["R"]+60)*math.sin(am)); p1=loc2ll(P[0]+(g["R"]+60)*math.cos(am+th*0.8),P[1]+(g["R"]+60)*math.sin(am+th*0.8))
    A.append(Arrow(word("L08",2),word("L08",4),p0,p1,dur=0.45,col=(255,211,77),w=14,bend=0.35*np.sign(th),z=12))
mid=loc2ll(*GJ["meet"])
A+=[Prop(word("L08",4,0.0),word("L08",7),"drop",[(word("L08",4),"scr",0.42,0.18),(word("L08",5,0.1),"scr",0.42,0.36)],size=40,layer="screen",z=33),
    Prop(word("L08",4,0.15),word("L08",7),"drop",[(word("L08",4,0.15),"scr",0.58,0.18),(word("L08",5,0.25),"scr",0.58,0.36)],size=40,layer="screen",z=33,sound=None),
    Pulse(word("L08",8),end("L08",0.3),mid,col=(200,235,255),maxr=260),
    Stamp(word("L08",9,0.05),end("L08",0.1),"SUNK",pos=("scr",0.74,0.20),size=70,rot=8,col=(40,110,220))]
# ---- L09 within two hours
A+=[Prop(at("L09",-0.05),end("L09",0.15),"clock",("scr",0.32,0.24),size=80,turns=Dyn(lambda t,tl:2*seg(t,T(at("L09"),tl),T(end("L09"),tl))),layer="screen",z=34),
    Counter(word("L09",1,-0.05),end("L09",0.15),"< 2 h",pos=("scr",0.64,0.25),size=140,glow=(255,211,77))]
# ---- L10 ball joints 10 m wide
A+=[Custom(at("L10",0.1),end("L10",0.15),joint,sounds=[(at("L10",0.1),"clank",-27)],z=14),
    Tag(word("L10",3),end("L10",0.15),"BALL JOINT",loc2ll(*GATES[0]["P"]),off=(-60,-190),size=40),
    Counter(word("L10",5,-0.05),end("L10",0.15),"10 m",pos=("scr",0.5,0.2),size=150,sub="WIDE",glow=(255,211,77))]
# ---- L12 first closed at full storm level, December 2023: parchment history beat
A+=[Label(at("L12",0.2),end("L12",0.15),"ROTTERDAM",(ROTT[0],ROTT[1]-0.04),size=46,serif=True),
    Label(at("L12",0.35),end("L12",0.15),"NORTH SEA",(3.75,52.18),size=46,serif=True),
    Prop(at("L12",0.2),end("L12",0.15),"mappin",BAR,size=56,col=(150,40,30),z=20),
    Prop(word("L12",4),end("L12",0.15),"cloud",(3.7,52.42),size=110,rain=1.0,dark=0.75,z=14),
    Prop(word("L12",5),end("L12",0.15),"wave",(3.9,51.80),size=80,z=15),
    Prop(word("L12",8,-0.1),end("L12",0.15),"calendar",("scr",0.5,0.22),size=130,month="DEC",day="21",year="2023",col=(150,40,30),layer="screen",z=33),
    Stamp(word("L12",1),end("L12",0.15),"FIRST TIME",pos=("scr",0.66,0.40),size=58,rot=10,col=(150,40,30))]
# ---- L13 guarding 2 million people in South Holland, then back to the barrier (loop)
A+=[Cutout(at("L13",0.05),end("L13",-0.85),("NLD","South Holland"),col=(255,150,40),lift=[(at("L13",0.05),14),(word("L13",5),34),(word("L13",6,0.3),16)],thick=12,z=6),
    BigNum(word("L13",1,-0.05),end("L13",-0.9),"2 MILLION",(4.45,52.13),size=120,glow=(255,140,40),sub="PEOPLE",z=22)]
CAM=Cam([(0,*V_BAR),(end("L01",0.0),BAR[0],BAR[1],4400000),
    (at("L02",0.35),5.3,52.2,4300),(word("L02",4,-0.1),5.1,52.15,4700),(word("L02",5,0.1),4.36,51.95,30000),(end("L02",0.0),4.36,51.95,32000),
    (at("L03",0.25),*V_BAR),(end("L03"),BAR[0],BAR[1],4300000),
    (at("L04",0.1),BAR[0],BAR[1],3700000),(end("L04"),BAR[0],BAR[1],3900000),
    (at("L06",0.0),3.4,52.6,5200,"flat"),(end("L06",0.0),3.5,52.55,5800),
    (at("L07",0.2),BAR[0],BAR[1],3900000,"sat"),(end("L09",0.0),BAR[0],BAR[1],4300000),
    (at("L10",0.3),*loc2ll(*(GATES[0]["P"]+np.array([-60,-120]))),5200000),(end("L10",0.0),*loc2ll(*(GATES[0]["P"]+np.array([-60,-120]))),5600000),
    (at("L12",0.0),4.2,52.0,26000,"parch"),(end("L12",0.0),4.25,52.0,30000),
    (at("L13",0.0),4.45,52.02,20000,"sat"),(end("L13",-0.85),4.45,52.02,22000),(tot(-0.05),*V_BAR)],drift=0.025)
EPI=Episode("netherlands-maeslant",EP,
    layers=[("world4",0,0,0),("europe6",260,600,0.04),("nl9",2100,4700,0.05),("ms_s2_13",22000,50000,0.04),("ms14_ng",60000,150000,0.04),("ms16_ng",700000,1000000,0.03),("ms17_ng",3100000,3600000,0.03)],
    cam=CAM,actors=A,
    caps={"L02":["This is the Maeslant Barrier,","near Rotterdam."],"L03":["Each gate is 210 m wide."],
          "L06":["If the water is forecast","over 3 meters,"],"L08":["The gates swing out,","fill with water,","and sink to the bottom,"],
          "L10":["They swing on ball joints","10 meters wide."],"L12":["It first closed at full storm level","in December 2023,"],
          "L13":["guarding 2 million people","in South Holland."]},
    music=dict(file="/workspace/next6/lib3/sneaky-business.mp3",start=55.0,db=-18,duck=-3),
    badge=at("L13",0.2),gaps={},default_gap=0.38,head=0.22,tail=0.40,
    extra_sfx=[(at("L02",0.0),"whooshL",-29),(word("L02",4,-0.1),"zoom",-31),(end("L02",0.0),"whooshL",-30),(at("L06",-0.1),"whooshL",-30),(at("L06",0.3),"rumble",-30),
               (at("L07",0.2),"whoosh",-31),(word("L08",2),"rumble",-29),(word("L08",8),"splash",-27),(at("L12",-0.1),"sweep",-33),(end("L13",-0.85),"whooshL",-29)],
    tilt=[(0,0,0,1.0),(end("L07",0.0),0,0,1.0),(word("L08",1),34,10,1.18),(end("L08",0.0),38,6,1.18),(at("L09",0.2),0,0,1.0),(end("L12",0.0),0,0,1.0),
          (at("L13",0.2),34,-8,1.16),(end("L13",-0.9),34,-6,1.16),(tot(-0.05),0,0,1.0),(tot(0),0,0,1.0)],
    transitions=[(at("L06",-0.2),"flip",0.45),(at("L12",-0.2),"fold",0.42)],
    blurs=[(end("L01",0.0),at("L02",0.3),4),(word("L02",4,-0.05),word("L02",5,0.0),3),(end("L02",0.0),at("L03",0.2),4),(end("L04",0.05),at("L06",0.0),4),(end("L06",0.0),at("L07",0.15),4),
           (end("L12",0.0),at("L13",0.0),3),(end("L13",-0.8),tot(-0.2),4)])
if __name__=="__main__": run(EPI)
