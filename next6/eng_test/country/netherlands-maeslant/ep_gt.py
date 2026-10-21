"""netherlands-maeslant, 60 s version (GeoGlobeTales technique set, research1021/ggt/EFFECTS.md).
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
def st(t,tl,a,b): return eio(seg(t,T(a,tl),T(b,tl)))
class Gates(Actor):
    """the two Maeslant gates: truss arms + curved wall, extruded; swing (rotate about the joint), fill (blue), sink (lower + water tint)"""
    z=9
    def draw(s,cv,view,t):
        tl=s.tl
        reset=t>T(end("L18",0.1),tl)     # gates are back in their docks (reopened off-screen) after the closing sequence
        sw=0 if reset else st(t,tl,at("L15",0.35),word("L16",3,0.45))
        fl=0 if reset else st(t,tl,word("L16",4),word("L16",6,0.35))
        sk=0 if reset else st(t,tl,word("L16",8),end("L16",0.25))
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

# Delta Works positions (Wikipedia/Wikidata coordinates) - used for the pins in L09 and L21
OOST=(3.7039,51.63); HARV=(4.05,51.8333); HART=(4.3094,51.8661); HIJS=(4.5795,51.9174); BROUW=(3.86,51.765)
HVH=(4.12,51.98)     # Hoek van Holland (coast)
DELTA_V=(3.98,51.74)
A=[]
# ---- L01 hook: world view dives onto the barrier (Cam hook); gates pop, ships, '?'
A+=[Gates(-1,None,pop=[word("L01",7),word("L03",1),word("L12",5)]),
    Prop(0.9,end("L01",0.2),"ship",[(0.9,*loc2ll(-480,330)),(end("L01",0.2),*loc2ll(-120,30))],size=60,z=12),
    Prop(at("L01",1.4),end("L01",0.2),"ship",[(at("L01",1.4),*loc2ll(380,-330)),(end("L01",0.2),*loc2ll(150,-120))],size=52,flip=True,z=12),
    Prop(1.0,end("L01",0.2),"wave",("scr",0.16,0.30),size=70,layer="screen",z=30),
    Prop(at("L01",1.2),end("L01",0.2),"wave",("scr",0.30,0.20),size=56,layer="screen",z=30),
    Pulse(word("L01",7),end("L01",0.1),loc2ll(*GATES[0]["P"]),col=(255,211,77),maxr=200),
    Pulse(word("L01",7,0.1),end("L01",0.1),loc2ll(*GATES[1]["P"]),col=(255,211,77),maxr=200),
    Counter(word("L01",11,-0.1),end("L01",0.1),"?",pos=("scr",0.76,0.24),size=170,glow=(255,211,77))]
# ---- L02 Maeslant Barrier near Rotterdam
A+=[Cutout(at("L02",0.1),word("L02",4,0.05),"NLD",tex=NL,lift=22,minarea=0.02,z=6),
    Prop(word("L02",3),end("L02",0.1),"mappin",BAR,size=56,col=(255,211,77),z=20),
    Tag(word("L02",3,0.1),end("L02",0.1),"MAESLANT BARRIER",BAR,off=(-40,-150),size=38),
    Prop(word("L02",6,-0.1),end("L02",0.1),"mappin",ROTT,size=56,col=(232,50,60),z=20),
    Label(word("L02",6),end("L02",0.1),"ROTTERDAM",(ROTT[0]+0.02,ROTT[1]-0.07),size=46,z=21)]
# ---- L03 each gate 210 m: GGT double arrow along the north wall chord, both units
g0=GATES[0]; P0=g0["P"]; rr=g0["R"]+60
A+=[Measure(word("L03",1),end("L03",0.1),loc2ll(P0[0]+rr*math.cos(g0["a0"]),P0[1]+rr*math.sin(g0["a0"])),loc2ll(P0[0]+rr*math.cos(g0["a1"]),P0[1]+rr*math.sin(g0["a1"])),"210 m",sub="(689 ft)",size=70,side=1)]
# ---- L04 no flood barrier has bigger moving parts: globe + orbit tag #1
A+=[Globe(at("L04",0.0),end("L04",0.05),pos=("scr",0.5,0.36),r=240,lon0=-30,lat0=28,spin=14,pin=BAR,
           orbits=[dict(rx=330,ry=92,rot=-14,speed=2.4,tag="#1",tag_t=1.0,col=(255,211,77))]),
    Prop(at("L04",0.0),end("L04",0.05),"ship",[(at("L04",0.0),"scr",-0.25,0.88),(end("L04",0.05),"scr",0.40,0.88)],size=80,layer="screen",z=33,sound="whoosh"),
    KeyWord(word("L04",4),end("L04",0.05),"BIGGEST MOVING PARTS",pos=("scr",0.5,0.59),size=50)]
# ---- L05-L08 history mode (parchment): 1953
A+=[Label(at("L05",0.15),end("L08",0.1),"NORTH SEA",(3.15,52.05),size=44,serif=True),
    Label(word("L05",3),end("L05",0.15),"1953",("scr",0.5,0.30),size=190,serif=True,col=R.C((70,40,20)),layer="screen",z=33),
    Label(at("L05",0.4),end("L08",0.1),"ZEELAND",(3.80,51.50),size=40,serif=True),
    Prop(at("L06",0.0),end("L06",0.1),"cloud",(3.0,52.15),size=120,rain=1.0,dark=0.8,z=14),
    Prop(word("L06",1),end("L06",0.1),"cloud",(3.4,51.95),size=100,rain=1.0,dark=0.8,z=14,sound=None),
    Arrow(word("L06",3),end("L06",0.1),(2.95,52.2),(3.75,51.8),dur=0.45,col=(120,60,40),w=16,bend=0.15),
    Prop(word("L06",6),end("L06",0.1),"calendar",("scr",0.75,0.24),size=110,month="FEB",day="1",year="1953",col=(150,40,30),layer="screen",z=33),
    Swarm(word("L06",6),end("L06",0.1),"wave",36,("box",2.75,51.35,3.55,52.15),size=34,mode="pop",dur=0.9,seed=9,sound="whoosh",z=13),
    KeyWord(word("L06",9),end("L06",0.1),"STORM + SPRING TIDE",pos=("scr",0.5,0.58),size=50,col=(150,40,30))]
A+=[Glow(at("L07",0.05),end("L08",0.1),shape=("NLD","Zeeland"),col=(255,90,40),rim=(255,220,120),fill=0.25,minarea=0.01,z=7),
    Swarm(word("L07",1),end("L07",0.05),"xmark",60,("box",3.4,51.3,4.6,51.95),size=34,mode="pop",dur=1.3,seed=21,sound="tick",z=12),
    BigNum(word("L07",5),end("L07",0.05),"150+",(4.35,51.58),size=150,glow=(255,80,40),sub="DIKE BREACHES",z=22)]
A+=[BigNum(word("L08",1,-0.1),end("L08",0.1),"1,836",(3.95,51.62),size=170,glow=(220,30,40),sub="LIVES LOST",z=22),
    Glow(at("L08",0.0),end("L08",0.1),line=[(3.4,51.4),(3.4,51.4)],col=(0,0,0),width=1,vignette=0.55,z=1)]
# ---- L09 Delta Works (satellite again): pins pop on the real structures, one per spoken word
for i,(p,wi,ic) in enumerate(((OOST,6,"gate"),(BROUW,6,"gate"),(HARV,7,"lock"),(HIJS,9,"gate"),(HART,10,"gate"))):
    A.append(Prop(word("L09",wi,0.08*i-0.05),end("L09",0.1),"mappin",p,size=58,col=(255,211,77),z=20))
A+=[CurveLabel(word("L09",4),end("L09",0.1),"DELTA WORKS",[(3.50,51.97),(3.98,52.08),(4.46,51.99)],size=62,z=24),
    Label(word("L09",6),end("L09",0.1),"DAMS",(3.62,51.80),size=40,z=21),Label(word("L09",7),end("L09",0.1),"LOCKS",(4.20,51.76),size=40,z=21),
    Label(word("L09",9),end("L09",0.1),"STORM BARRIERS",(4.55,51.86),size=40,z=21)]
# ---- L10 700 km of coastline -> 80 km: schematic old coast (red dashes) vs new straight coast (yellow, self-drawing)
OLD=[HVH,(4.40,51.90),(4.16,51.84),(4.55,51.74),(3.98,51.77),(4.38,51.63),(3.76,51.70),(4.25,51.47),(3.62,51.56),(4.22,51.37),(3.45,51.50)]
NEW=[HVH,HARV,BROUW,OOST,(3.62,51.57),(3.45,51.50)]
A+=[Glow(at("L10",0.0),end("L10",0.05),shape=("NLD","Zeeland"),col=(235,60,60),rim=(255,200,190),fill=0.0,minarea=0.002,z=11),
    Counter(word("L10",1),word("L10",4),"~700 km",pos=("scr",0.5,0.22),size=130,sub="OF COASTLINE",glow=(235,60,60)),
    Route(word("L10",4,-0.1),end("L10",0.1),NEW,dur=0.7,col=(255,214,0),width=18,head="dot",z=12),
    Counter(word("L10",5,-0.05),end("L10",0.1),"80 km",pos=("scr",0.5,0.22),size=150,sub="(50 mi)",glow=(255,214,0))]
# ---- L11 the last piece, 1997: dive back onto the barrier
A+=[Counter(word("L11",4),end("L11",0.1),"1997",pos=("scr",0.5,0.22),size=160,sub="LAST DELTA WORK",glow=(255,211,77)),
    Pulse(word("L11",6),end("L11",0.2),BAR,col=(255,211,77),maxr=220)]
# ---- L12 twist #1: the doors usually aren't in the water
A+=[KeyWord(word("L12",3),end("L12",0.1),"TWIST",pos=("scr",0.5,0.22),size=84),
    Prop(word("L12",9),end("L12",0.1),"xmark",("scr",0.74,0.38),size=90,layer="screen",z=33)]
# ---- L13 each gate rests in a dock on the bank; ships pass freely (yellow 'look here' glow on the docked walls, ships along the channel)
for gi,g in enumerate(GATES):
    P=g["P"]; arc=[loc2ll(P[0]+g["R"]*math.cos(a),P[1]+g["R"]*math.sin(a)) for a in np.linspace(g["a0"],g["a1"],12)]
    A.append(Glow(word("L13",4,0.15*gi),end("L13",0.1),line=arc,col=(255,214,0),rim=(255,250,210),width=14,draw=0.45,z=10))
A+=[Label(word("L13",5),end("L13",0.1),"DOCK",loc2ll(GATES[0]["P"][0]-40,GATES[0]["P"][1]+200),size=44,z=21),
    Label(word("L13",5,0.15),end("L13",0.1),"DOCK",loc2ll(GATES[1]["P"][0]+40,GATES[1]["P"][1]-200),size=44,z=21),
    Prop(word("L13",9),end("L13",0.2),"ship",[(word("L13",9),*loc2ll(-700,560)),(end("L13",0.2),*loc2ll(380,-300))],size=70,z=12,sound="whoosh"),
    Prop(word("L13",10),end("L13",0.2),"ship",[(word("L13",10),*loc2ll(600,-520)),(end("L13",0.2),*loc2ll(-200,150))],size=58,flip=True,z=12),
    Prop(word("L13",11),end("L13",0.1),"check",("scr",0.76,0.30),size=80,layer="screen",z=33)]
# ---- L14 forecast over 3 m: flat North Sea, storm, wave swarm, gauge
A+=[Label(at("L14",0.1),end("L14",0.1),"NORTH SEA",(2.55,53.25),size=50,z=21),
    Prop(at("L14",0.15),end("L14",0.1),"cloud",(2.6,53.5),size=120,rain=1.0,dark=0.7,z=14),
    Prop(at("L14",0.4),end("L14",0.1),"cloud",(3.8,52.4),size=100,rain=1.0,dark=0.7,z=14,sound=None),
    Swarm(word("L14",1),end("L14",0.1),"wave",40,("box",1.2,51.6,4.0,54.6),size=34,mode="pop",dur=0.9,seed=5,sound="whoosh",z=13),
    Arrow(word("L14",2),end("L14",0.1),(2.5,53.2),(3.9,52.2),dur=0.45,col=(255,255,255),w=14,bend=0.15),
    Custom(word("L14",4,-0.2),end("L14",0.1),gauge,rise=(word("L14",4),word("L14",7)),sounds=[(word("L14",4,-0.2),"popb",-28),(word("L14",6),"ding",-28)],layer="screen",z=34)]
# ---- L15 they close automatically
A+=[KeyWord(word("L15",1),end("L15",0.2),"AUTOMATIC",pos=("scr",0.5,0.26),size=70,col=(40,110,220)),
    Prop(at("L15",0.0),end("L15",0.2),"lock",("scr",0.80,0.36),size=70,layer="screen",z=33,open_=0.0)]
# ---- L16 swing out, fill, sink
for g in GATES:
    P=g["P"]; th=g["rot"]; am=(g["a0"]+g["a1"])/2
    p0=loc2ll(P[0]+(g["R"]+60)*math.cos(am),P[1]+(g["R"]+60)*math.sin(am)); p1=loc2ll(P[0]+(g["R"]+60)*math.cos(am+th*0.8),P[1]+(g["R"]+60)*math.sin(am+th*0.8))
    A.append(Arrow(word("L16",2),word("L16",4),p0,p1,dur=0.45,col=(255,211,77),w=14,bend=0.35*np.sign(th),z=12))
mid=loc2ll(*GJ["meet"])
A+=[Prop(word("L16",4),word("L16",7),"drop",[(word("L16",4),"scr",0.42,0.24),(word("L16",5,0.1),"scr",0.42,0.40)],size=40,layer="screen",z=33),
    Prop(word("L16",4,0.15),word("L16",7),"drop",[(word("L16",4,0.15),"scr",0.58,0.24),(word("L16",5,0.25),"scr",0.58,0.40)],size=40,layer="screen",z=33,sound=None),
    Pulse(word("L16",8),end("L16",0.3),mid,col=(200,235,255),maxr=260),
    Stamp(word("L16",9,0.05),end("L16",0.1),"SUNK",pos=("scr",0.66,0.30),size=70,rot=8,col=(40,110,220))]
# ---- L17 within two hours
A+=[Prop(at("L17",-0.05),end("L17",0.1),"clock",("scr",0.32,0.26),size=80,turns=Dyn(lambda t,tl:2*seg(t,T(at("L17"),tl),T(end("L17"),tl))),layer="screen",z=34),
    Counter(word("L17",1,-0.05),end("L17",0.1),"< 2 h",pos=("scr",0.64,0.26),size=140,glow=(255,211,77))]
# ---- L18 ball joints 10 m: stylised enlarged joint + double arrow across it
def jmeas(view):
    P=GATES[0]["P"]; x,y=loc2scr(view,*P); return x,y
A+=[Custom(at("L18",0.05),end("L18",0.1),joint,sounds=[(at("L18",0.05),"clank",-27)],z=14),
    Tag(word("L18",3),end("L18",0.1),"BALL JOINT",loc2ll(*GATES[0]["P"]),off=(-60,-190),size=40),
    Measure(word("L18",5,-0.05),end("L18",0.1),loc2ll(GATES[0]["P"][0]-66,GATES[0]["P"][1]-78),loc2ll(GATES[0]["P"][0]+66,GATES[0]["P"][1]-78),"10 m",sub="(33 ft)",size=60,side=1,z=21)]
# ---- L19 every September: test closure
A+=[Prop(at("L19",0.0),end("L19",0.1),"calendar",("scr",0.32,0.26),size=120,month="SEP",day="TEST",year="EVERY YEAR",layer="screen",z=33),
    KeyWord(word("L19",4),end("L19",0.1),"TEST CLOSURE",pos=("scr",0.62,0.40),size=54,col=(40,110,220))]
# ---- L20 twist #2: first full storm-level closure, 21 Dec 2023 (dark 'flat' isolation map)
A+=[Prop(word("L20",8,-0.1),end("L20",0.1),"calendar",("scr",0.5,0.24),size=130,month="DEC",day="21",year="2023",col=(150,40,30),layer="screen",z=33),
    KeyWord(word("L20",3),end("L20",0.1),"FIRST TIME",pos=("scr",0.5,0.42),size=60),
    Prop(at("L20",0.2),end("L20",0.1),"cloud",(3.5,52.15),size=110,rain=1.0,dark=0.75,z=14),
    Prop(word("L20",6),end("L20",0.1),"wave",(3.65,51.85),size=80,z=15)]
# ---- L21 alongside every storm barrier: locks pop on the barriers (the four Delta storm barriers shown)
for i,p in enumerate((BAR,HART,HIJS,OOST)):
    A.append(Prop(word("L21",1,0.12*i),end("L21",0.1),"lock",p,size=72,z=20,open_=0.0))
    A.append(Pulse(word("L21",1,0.12*i),end("L21",0.1),p,col=(255,211,77),maxr=120,z=7))
A+=[CurveLabel(word("L21",2),end("L21",0.1),"ALL CLOSED",[(3.40,52.12),(4.0,52.24),(4.62,52.13)],size=56,glow=(255,200,60),z=24)]
# ---- L22 guarding 2 million people in South Holland, then pull back to the world view (loop)
A+=[Cutout(at("L22",0.0),tot(-0.6),("NLD","South Holland"),col=(232,131,58),lift=[(at("L22",0.0),14),(word("L22",3),30),(word("L22",5,0.3),16)],thick=12,hatch=True,z=6),
    BigNum(word("L22",1,-0.05),tot(-0.7),"2 MILLION",(4.45,52.13),size=120,glow=(255,140,40),sub="PEOPLE",z=22)]
V_DOCK=(*BAR,4300000)
V_J=(*loc2ll(*(GATES[0]["P"]+np.array([-60,-120]))),5200000)
CAM=Cam([(0,*V_BAR),(end("L01",0.0),BAR[0],BAR[1],4400000),
    (at("L02",0.3),5.3,52.2,4300),(word("L02",4,-0.1),5.1,52.15,4700),(word("L02",5,0.1),4.36,51.95,30000),(end("L02",0.0),4.36,51.95,32000),
    (at("L03",0.2),*V_BAR),(end("L03"),BAR[0],BAR[1],4300000),
    (at("L04",0.1),BAR[0],BAR[1],3700000),(end("L04"),BAR[0],BAR[1],3900000),
    (at("L05",0.05),3.70,51.80,13000,"parch"),(end("L05"),3.55,51.88,18500),
    (at("L06",0.1),3.35,51.95,15500),(end("L06"),3.70,51.75,21000),
    (at("L07",0.1),3.95,51.62,17500),(end("L07"),3.80,51.58,24000),(at("L08",0.1),4.05,51.66,20000),(end("L08"),3.90,51.60,28000),
    (at("L09",0.05),*DELTA_V,29000,"sat"),(end("L09"),*DELTA_V,31500),
    (at("L10",0.1),3.92,51.72,30000),(end("L10"),3.90,51.72,32000),
    (word("L11",5),BAR[0],BAR[1],60000),(end("L11",0.0),*V_BAR),
    (at("L12",0.1),BAR[0],BAR[1],4200000),(end("L12"),BAR[0],BAR[1],4500000),
    (at("L13",0.15),*V_DOCK),(end("L13"),V_DOCK[0],V_DOCK[1],5200000),
    (at("L14",0.0),3.4,52.6,5200,"flat"),(end("L14",0.0),3.5,52.55,5800),
    (at("L15",0.2),BAR[0],BAR[1],3900000,"sat"),(end("L17",0.0),BAR[0],BAR[1],4300000),
    (at("L18",0.25),*V_J),(end("L18",0.0),V_J[0],V_J[1],5600000),
    (at("L19",0.2),BAR[0],BAR[1],3700000),(end("L19"),BAR[0],BAR[1],3900000),
    (at("L20",0.05),4.30,52.05,26000,"sat"),(word("L20",6),3.95,51.90,30000),(end("L20"),4.15,51.95,35000),
    (at("L21",0.1),3.98,51.80,27000),(end("L21"),4.22,51.86,33000),
    (at("L22",0.0),4.45,52.02,28500,"sat"),(end("L22",0.1),4.45,52.02,30500)],drift=0.025,
    hook=dict(ll=(4.5,50.0),s=450,land=1.15,back=1.25))
EPI=Episode("netherlands-maeslant",EP,
    layers=[("world4",0,0,0),("europe6",260,600,0.04),("nl9",2100,4700,0.05),("delta_s2_11",14000,27000,0.05),("ms_s2_13",22000,50000,0.04),("ms14_ng",60000,150000,0.04),("ms16_ng",700000,1000000,0.03),("ms17_ng",3100000,3600000,0.03)],
    cam=CAM,actors=A,
    caps={"L01":["Why does this country","keep two giant doors","next to the sea?"],"L02":["This is the Maeslant Barrier,","near Rotterdam."],"L03":["Each gate is","210 meters wide."],
          "L04":["No flood barrier","has bigger moving parts."],"L05":["To see why,","go back to 1953."],"L06":["One winter night,","a storm and a spring tide","struck together."],
          "L07":["Dikes broke in","over 150 places."],"L08":["1,836 people died."],"L09":["So they built the Delta Works:","dams, locks","and storm barriers."],
          "L10":["A 700-kilometer coastline","became 80."],"L11":["The last piece,","in 1997,","was this barrier."],"L12":["But here's the twist:","its doors usually","aren't in the water."],
          "L13":["Each gate rests","in a dock on the bank,","so ships pass freely."],"L14":["If the water is forecast","over 3 meters,"],
          "L16":["The gates swing out,","fill with water,","and sink to the bottom,"],"L18":["They swing on ball joints","10 meters wide."],
          "L19":["Every September,","it's closed as a test."],"L20":["But it first closed","at full storm level","in December 2023,"],
          "L21":["alongside every storm barrier","in the country,"],"L22":["guarding 2 million people","in South Holland."]},
    music=dict(file="/workspace/next6/lib3/sneaky-business.mp3",start=40.0,db=-18,duck=-3),
    badge=at("L22",0.2),gaps={"L04":0.25,"L08":0.2,"L13":0.15,"L19":0.15},default_gap=0.08,head=0.0,tail=0.45,
    extra_sfx=[(0.02,"whooshL",-28),(at("L02",0.0),"whooshL",-29),(word("L02",4,-0.1),"zoom",-31),(end("L02",0.0),"whooshL",-30),(at("L06",0.2),"rumble",-30),
               (at("L09",0.0),"whooshL",-30),(word("L11",5),"whooshL",-29),(at("L14",-0.1),"whooshL",-30),(at("L14",0.3),"rumble",-30),
               (at("L15",0.2),"whoosh",-31),(word("L16",2),"rumble",-29),(word("L16",8),"splash",-27),(at("L20",0.0),"whooshL",-31),(at("L20",0.3),"rumble",-31),(tot(-1.25),"whooshL",-29)],
    tilt=[(0,0,0,1.0),(end("L09",0.0),0,0,1.0),(at("L10",0.15),30,-12,1.14),(end("L10",0.0),32,-6,1.14),(word("L11",5),0,0,1.0),(end("L15",0.0),0,0,1.0),
          (word("L16",1),34,10,1.18),(end("L16",0.0),38,6,1.18),(at("L17",0.2),0,0,1.0),(end("L21",0.0),0,0,1.0),
          (at("L22",0.15),34,-8,1.16),(tot(-1.3),34,-6,1.16),(tot(-0.3),0,0,1.0),(tot(0),0,0,1.0)],
    transitions=[(at("L05",-0.15),"flip",0.45)],
    blurs=[(0.15,1.05,4),(end("L01",0.0),at("L02",0.3),4),(word("L02",4,-0.05),word("L02",5,0.0),3),(end("L02",0.0),at("L03",0.2),4),(end("L08",0.0),at("L09",0.1),3),
           (word("L11",5),end("L11",0.0),4),(end("L13",0.0),at("L14",0.0),4),(end("L14",0.0),at("L15",0.2),4),(end("L19",0.0),at("L20",0.05),4),(tot(-1.2),tot(-0.15),4)])
if __name__=="__main__": run(EPI)
