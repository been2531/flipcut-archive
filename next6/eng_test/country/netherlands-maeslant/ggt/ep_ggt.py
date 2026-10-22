"""netherlands-maeslant — GGT template t6b build (2026-10-22 KST), 60 s, ONE render after preflight.
Opening: whole Netherlands under the waving tricolour + NETHERLANDS label/arrow; continuous EaseCam dives to the Maeslant Barrier,
pulls out to the 1953 delta, back to the gates (dock, swing, fill, sink), out to all six storm barriers and back to frame 0 (loop).
Facts: Rijkswaterstaat (Maeslantkering, Watersnoodramp 1953, Deltawerken, storm Pia 21-12-2023). Gate geometry measured on PDOK 25 cm
aerial (../build/assets/gates.json); gates drawn on the gate-free (inpainted) aerial. X marks, coastlines = schematic."""
import sys,os,json,math,numpy as np
sys.path.insert(0,"/workspace/next6/eng_test/geo_template")
import ggt_fx as FX
import gt, ggt_kit as K, props as PR, skia, icons_hf, ggt_kit2 as K2, ggt_motion as GM
HERE=os.path.dirname(os.path.abspath(__file__)); EPD=os.path.dirname(HERE)
K.make_lut_grade("ggt2","ggt","/workspace/next6/eng_test/research1021/replica/fit/lut_ggt2.json"); gt.M.set_grade("ggt2")
gt.M.set_preclean(dict(chroma=4.0,sea=0.008,sea_px=40,dither=0.5,land_destripe=0.85,land_src="bmng",land_match=1.0,land_detail=1.0))
from gt import M,Cutout,run,W,H
from epkit import Timeline
icons_hf.enable(); icons_hf.enable_lib()
K.set_captions("ggt")
for n in ("Ring","NeonTerr","GlowRoute","SatDim","Gates","Arrow"): K.ROLL_SHAPES.add(n)
class SatDim(gt.Actor):
    z=1
    def __init__(s,t0,t1,amount,**kw): super().__init__(t0,t1,**kw); s.amount=amount
    def draw(s,cv,view,t):
        a=K._keys(s.amount,t,s.tl,0.0)
        if a>0.003: cv.drawColor(PR.C((8,10,16),a))
TLK=dict(gaps={},default_gap=0.05,head=0.0,tail=2.0)
TL=Timeline(HERE,**TLK)
a=lambda L,d=0.0:TL.a(L)+d; b=lambda L,d=0.0:TL.b(L)+d; w=lambda L,i,d=0.0:TL.w(L,i)+d; TOT=TL.total
LEAD=-0.08
def on(L,i,d=LEAD): return w(L,i,d)
# ---------------------------------------------------------------- data
GJ=json.load(open(f"{EPD}/build/assets/gates.json")); LON0,LAT0=GJ["origin"]
RE=6378137.0; K0=RE*math.cos(math.radians(LAT0)); MX0,MY0=[float(v) for v in M.merc(LON0,LAT0)]
def loc2ll(x,y): return (LON0+math.degrees(x/K0), math.degrees(2*math.atan(math.exp(MY0+y/K0))-math.pi/2))
BAR=(LON0,LAT0); ROTT=(4.4777,51.9244)
OOST=(3.7039,51.63); HARV=(4.05,51.8333); HART=(4.3094,51.8661); HIJS=(4.5795,51.9174); BROUW=(3.86,51.765); RAMS=(5.857,52.617)
def arc_range(g):
    a0,a1,ac=g["aA"],g["aB"],g["aC"]; lo,hi=sorted((a0,a1))
    if not lo<=ac<=hi:
        if a1<a0: a1+=2*math.pi
        else: a0+=2*math.pi
    return a0,a1
GATES=[]
for k_ in ("N","S"):
    g=GJ["gates"][k_]; a0_,a1_=arc_range(g); GATES.append(dict(P=np.array(g["P"]),R=g["R"],a0=a0_,a1=a1_,rot=g["rot_close"]))
PN=loc2ll(*GATES[0]["P"]); PS=loc2ll(*GATES[1]["P"])
UCH=np.array([0.764,-0.646])                                            # channel axis (perpendicular to the joint-joint line), NW->SE
NLD=[r for r in M.BYISO["NLD"]["rings"] if np.asarray(r)[:,0].min()>2.0 and np.asarray(r)[:,1].min()>50.0]
def km(k,lat): return W*6371.0*math.cos(math.radians(lat))/k
V=lambda lon,lat,k: M.mview(lon,lat,km(k,lat))
# ---------------------------------------------------------------- camera (one continuous EaseCam, loop = frame 0)
J0=V(5.55,52.55,360)
SEGS=[(0.0,1.7,V(5.45,52.5,330),"drift"),                              # whole NL, flag fill + label
      (1.7,a("L02",0.55),V(4.25,51.93,22),"move"),                      # dive to the Nieuwe Waterweg
      (a("L02",0.55),a("L03",0.0),V(4.31,51.905,34),"drift"),            # barrier + Rotterdam labels
      (a("L03",0.0),a("L03",1.3),V(*loc2ll(0,40),1.45),"move"),          # onto the gates
      (a("L03",1.3),a("L05",0.0),V(*loc2ll(120,-50),1.08),"drift"),
      (a("L05",0.0),a("L06",0.0),V(3.95,51.68,150),"move"),             # pull out to the 1953 delta
      (a("L06",0.0),a("L07",0.0),V(3.92,51.64,120),"drift"),
      (a("L07",0.0),a("L08",0.0),V(3.95,51.60,100),"drift"),
      (a("L08",0.0),a("L09",0.0),V(4.02,51.70,116),"drift"),
      (a("L09",0.0),a("L10",0.0),V(4.24,51.87,138),"drift"),             # Delta Works pins
      (a("L10",0.0),a("L11",0.0),V(3.98,51.66,132),"drift"),             # 700 km -> 80 km
      (a("L11",0.0),a("L11",2.0),V(*loc2ll(0,0),2.6),"move"),            # back to the barrier
      (a("L11",2.0),a("L13",0.0),V(*loc2ll(-40,30),1.6),"drift"),
      (a("L13",0.0),a("L14",0.0),V(*loc2ll(150,-60),1.9),"drift"),        # docks + ship
      (a("L14",0.0),a("L16",0.0),V(*loc2ll(-420,330),1.75),"drift"),       # sea side: the surge comes in
      (a("L16",0.0),a("L17",0.0),V(*loc2ll(-230,190),1.4),"drift"),          # swing / fill / sink
      (a("L17",0.0),a("L18",0.0),V(*loc2ll(0,0),1.5),"drift"),
      (a("L18",0.0),a("L19",0.0),V(*loc2ll(*(GATES[0]["P"]*0.55)),1.12),"move"),   # ball joints
      (a("L19",0.0),a("L20",0.0),V(*loc2ll(0,0),1.8),"drift"),
      (a("L20",0.0),a("L21",0.0),V(4.20,51.94,12),"drift"),               # pull back
      (a("L21",0.0),a("L22",0.0),V(4.75,51.98,235),"move"),               # all six storm barriers
      (a("L22",0.0),a("L22",1.6),V(4.55,52.0,205),"drift"),               # South Holland
      (a("L22",1.6),TOT,J0,"move")]                                       # back to frame 0
cam=GM.EaseCam(J0,SEGS,loop=True)
# ---------------------------------------------------------------- actors
A=[]; CYAN=(80,225,255); YEL=(255,214,40); RED=(225,30,50); BLUE=(40,140,255); WATER=(90,200,255); GRN=(60,220,120); ORG=(255,140,40)
NUM=("scr",0.5,0.185)
def P(t0,t1,name,pos,px,word,**kw):
    kw.setdefault("off",(0,-250)); return GM.Prop(t0,t1,"lib:"+name,pos,px,word=word,**kw)
def cnt(fmt,v0,v1,t0,d=0.7):
    def f(t): u=GM._eoc((t-t0)/d); return fmt.format(int(round(v0+(v1-v0)*u)))
    return f
class FadeCut(Cutout):
    def __init__(s,t0,t1,shape,fi=0.4,fo=0.5,**kw): super().__init__(t0,t1,shape,popin=False,**kw); s.fi_=fi; s.fo_=fo
    def life(s,t,fi=None,fo=None): return gt.Actor.life(s,t,s.fi_,s.fo_)
    def kout(s,t,fo=0.2): return 1.0
def nl_tex(cut,px=1100):
    from PIL import Image
    b=cut.mb; bw,bh=b[2]-b[0],b[3]-b[1]; Wt=px; Ht=max(8,int(round(px*bh/bw)))
    img=np.zeros((Ht,Wt,4),np.uint8); img[...,3]=255
    for i,c in enumerate([(174,28,40),(248,248,246),(33,70,139)]): img[i*Ht//3:(i+1)*Ht//3,:,:3]=c
    return img
def gate_lines(sw):
    """lon/lat polylines of both gates (wall arc + 3 arms) at swing fraction sw (0 = in dock, 1 = closed)"""
    out=[]
    for g in GATES:
        ph=sw*g["rot"]; c,sn=math.cos(ph),math.sin(ph); Pp=g["P"]
        def pt(th,r): v=np.array([math.cos(th),math.sin(th)])*r; v=np.array([c*v[0]-sn*v[1],sn*v[0]+c*v[1]]); return Pp+v
        out.append([loc2ll(*pt(th,g["R"])) for th in np.linspace(g["a0"],g["a1"],28)])
        out.append([loc2ll(*Pp),loc2ll(*pt(g["a0"],g["R"]))]); out.append([loc2ll(*Pp),loc2ll(*pt(g["a1"],g["R"]))])
    return out
def wall_local(sw=1.0):
    pts=[]
    for g in GATES:
        ph=sw*g["rot"]; c,sn=math.cos(ph),math.sin(ph)
        for th in np.linspace(g["a0"],g["a1"],40): v=np.array([math.cos(th),math.sin(th)])*g["R"]; pts.append(g["P"]+np.array([c*v[0]-sn*v[1],sn*v[0]+c*v[1]]))
    return np.array(pts)
class Gates(gt.Actor):
    """the two Maeslant gates (GGT flat style: white wall + truss arms, thin dark edge, soft drop shadow); swing about the ball joint,
    fill (blue), sink (fade into the water); pulse = white glow bumps at given times; fades out on wide views"""
    z=9; qc_kind="region"
    def __init__(s,t0,t1,swing,fill,sink,reset,pulse=(),**kw): super().__init__(t0,t1,**kw); s.sw=swing; s.fl=fill; s.sk=sink; s.reset=reset; s.pulse=pulse
    def draw(s,cv,view,t):
        kmw=km(view[2],LAT0); za=gt.clamp((40-kmw)/15)
        if za<=0.01: return
        rs=t>=s.reset; u=lambda ab:0.0 if rs else GM._eios((t-ab[0])/(ab[1]-ab[0]))
        sw,fl,sk=u(s.sw),u(s.fl),u(s.sk); s._sw=sw
        mpp=1.0/max(1e-9,(gt.scr(view,*loc2ll(100,0))[0]-gt.scr(view,*loc2ll(0,0))[0])/100)     # metres per px
        ww=max(3.0,16/mpp); aw=max(1.6,6/mpp); al=za*(1-0.45*sk)
        pb=max([0.0]+[math.exp(-((t-p)/0.25)**2) for p in s.pulse])
        col=tuple(int(c0+(c1-c0)*fl) for c0,c1 in zip((246,247,244),(110,190,255)))
        if 0.02<sw<0.98 and not rs:
            for kk in (1,2,3):
                for pl in gate_lines(max(0.0,sw-0.07*kk))[0::3]:
                    gp=skia.Path(); [gp.moveTo(*gt.scr(view,*q)) if j==0 else gp.lineTo(*gt.scr(view,*q)) for j,q in enumerate(pl)]
                    cv.drawPath(gp,PR.P((200,235,255),0.28*al/kk,stroke=max(3.0,16/max(0.3,1.0/max(1e-9,(gt.scr(view,*loc2ll(100,0))[0]-gt.scr(view,*loc2ll(0,0))[0])/100))),blur=3))
        for g in GATES:
            ph=sw*g["rot"]; c,sn=math.cos(ph),math.sin(ph); Pp=g["P"]
            def pt(th,r): v=np.array([math.cos(th),math.sin(th)])*r; v=np.array([c*v[0]-sn*v[1],sn*v[0]+c*v[1]]); return gt.scr(view,*loc2ll(*(Pp+v)))
            ths=np.linspace(g["a0"],g["a1"],28); wall=skia.Path(); q=pt(ths[0],g["R"]); wall.moveTo(*q)
            for th in ths[1:]: wall.lineTo(*pt(th,g["R"]))
            arms=skia.Path(); p0=gt.scr(view,*loc2ll(*Pp))
            for th in (g["a0"],(g["a0"]+g["a1"])/2,g["a1"]): arms.moveTo(*p0); arms.lineTo(*pt(th,g["R"]))
            for th in np.linspace(g["a0"],g["a1"],6)[1:-1]: arms.moveTo(*pt(th,g["R"]*0.55)); arms.lineTo(*pt(th,g["R"]))
            def st(cc,a_,wd,bl=0):
                q=PR.P(cc,a_,stroke=wd,blur=bl) if bl else PR.P(cc,a_,stroke=wd); q.setStrokeCap(skia.Paint.kRound_Cap); q.setStrokeJoin(skia.Paint.kRound_Join); return q
            sa=0.45*al*(1-sk)
            if sa>0.01:
                cv.save(); cv.translate(0,6); cv.drawPath(wall,st((0,0,0),sa,ww+2,6)); cv.drawPath(arms,st((0,0,0),sa*0.8,aw+1,4)); cv.restore()
            if pb>0.02: cv.drawPath(wall,st((255,255,255),0.55*pb*al,ww*3.5,ww*1.2))
            cv.drawPath(arms,st((60,64,70),0.6*al,aw+1.4)); cv.drawPath(arms,st((225,228,232),al,aw))
            cv.drawPath(wall,st((40,44,52),0.7*al,ww+2.2)); cv.drawPath(wall,st(col,al,ww))
            cv.drawCircle(*p0,max(2.5,5/mpp)+1.2,PR.P((40,44,52),0.7*al)); cv.drawCircle(*p0,max(2.5,5/mpp),PR.P((250,250,250),al))
class Arrow(gt.Actor):
    """white measure line with end ticks, grows from the centre (0.5 s ease-out)"""
    z=22; qc_kind="line"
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
KCUT=dict(K2.GGT_CUTOUT); KCUT["cloth"]=dict(KCUT["cloth"])
# --- L01 hook: whole NL under the waving tricolour, NETHERLANDS label + arrow; two doors pop on the coast; dive to the barrier
NCUT=FadeCut(-1.0,2.2,NLD,minarea=0.002,tex_tint=(0.86,0.86,0.88),fi=0.3,fo=0.45,**KCUT)
NTEX=skia.Image.fromarray(nl_tex(NCUT),colorType=skia.kRGBA_8888_ColorType); NCUT.tex=NTEX; A.append(NCUT)
NCUT2=FadeCut(a("L22",1.9),TOT+1.0,NLD,minarea=0.002,tex_tint=(0.86,0.86,0.88),fi=0.45,fo=0.3,**KCUT); NCUT2.tex=NTEX; A.append(NCUT2)
LBL_AT=(5.55,54.0); LBL_TO=(5.35,52.75)
NL_L=dict(cap=0.036,tilt=-5.0,arrow=dict(to=LBL_TO,off=(0,-6),bend=-0.25,w=6,head=24))
A.append(GM.CountryLabel(-1.0,1.55,"NETHERLANDS",LBL_AT,**NL_L))
A.append(GM.CountryLabel(TOT-0.62,TOT+1.0,"NETHERLANDS",LBL_AT,**NL_L))
A.append(SatDim(-1.0,TOT+1.0,[(0.0,0.0),(2.0,0.0),(2.8,0.05),(a("L05"),0.05),(a("L06"),0.10),(a("L11"),0.10),(a("L11",1.5),0.05),(a("L21"),0.05),(a("L21",1.0),0.0),(TOT,0.0)]))
A.append(Gates(-1.0,TOT+1.0,swing=(on("L16",2),w("L16",3,0.9)),fill=(on("L16",4),w("L16",6,0.4)),sink=(on("L16",8),b("L16",0.2)),reset=a("L21",1.2),
               pulse=(w("L02",4,0.1),w("L11",6,0.1))))
#A.append(P(on("L01",5),b("L01",-0.25),"door",("scr",0.36,0.40),230,("L01",5),off=(0,0),beat_end=b("L01"),exit="shrink"))
#A.append(P(on("L01",7),b("L01",-0.2),"door",("scr",0.64,0.40),230,("L01",7),off=(0,0),beat_end=b("L01"),exit="shrink"))
# --- L02 Maeslant Barrier + Rotterdam (place labels on their words)
A.append(GM.CountryLabel(on("L02",3,0.04),a("L03",0.1),"Maeslant Barrier",BAR,cap=0.028,tilt=-4.0,stagger=0.03,off=(150,-95),word=("L02",3),beat_end=b("L02")))
A.append(GM.CountryLabel(on("L02",6,0.04),a("L03",-0.15),"Rotterdam",ROTT,cap=0.028,tilt=-4.0,stagger=0.03,off=(-240,-100),word=("L02",6),beat_end=b("L02")))
# --- L03 210 m: measure along the north gate + count-up; L04 medal on 'bigger'
g0=GATES[0]; GA=loc2ll(*(g0["P"]+g0["R"]*np.array([math.cos(g0["a0"]),math.sin(g0["a0"])]))); GB=loc2ll(*(g0["P"]+g0["R"]*np.array([math.cos(g0["a1"]),math.sin(g0["a1"])])))
A.append(Arrow(on("L03",3),b("L03",-0.1),GA,GB))
A.append(GM.BigNum(on("L03",3),b("L03",-0.15),cnt("{} m",0,210,on("L03",3),0.8),NUM,180,word=("L03",3),beat_end=b("L03")))
A.append(P(on("L04",4),b("L04",-0.15),"trophy",("scr",0.5,0.30),215,("L04",4),off=(0,0),beat_end=b("L04"),exit="shrink"))
# --- L05 1953; L06 storm + spring tide; Zeeland (hit hardest) red area
A.append(GM.BigNum(on("L05",6),b("L05",-0.1),"1953",NUM,190,word=("L05",6),beat_end=b("L05"),enter="slam"))
A.append(FX.StormFX(on("L06",4),b("L06",-0.1),cover=0.40,rain=0.7,tag="storm1953",flashes=(w("L06",9,0.05),)))   # graphic: storm deck + rain (was cloud icon)
A.append(GM.BigNum(on("L06",1),b("L06",-0.1),"Feb 1, 1953",NUM,150,word=("L06",1),beat_end=b("L06")))   # date as big text (was moon orb)
# 1953 flood: water spreads over the (real) Zeeland islands from the sea side on 'struck' / 'Dikes broke in' (graphic, not icon)
ZEE=[np.asarray(r_) for r_ in gt.rings_of(("NLD","Zeeland")) if len(r_)>20]
A.append(FX.WaterSurge(on("L06",9),b("L08",0.0),[r_.tolist() for r_ in ZEE],front=((3.30,51.62),(4.35,51.58),[(on("L06",9),0.0),(b("L07",0.0),1.0)]),
                       flow=((3.30,51.62),(4.35,51.58)),col=(60,135,215),a=0.52,n_streaks=40,tag="flood1953"))
# --- L07 dike breaches (illustrative X marks) + 150+; L08 1,836 people
XM=[(3.55,51.53),(3.82,51.46),(4.08,51.55),(3.92,51.68),(4.20,51.72),(4.42,51.80)]
for i,p in enumerate(XM): A.append(GM.Badge(on("L07",1)+0.05*i,b("L07",-0.3)+0.04*i,p,glyph="X",col=RED,size=104,tail=False,word=("L07",1),beat_end=b("L07",0.2),sound="popb" if i==0 else None))
A.append(GM.BigNum(on("L07",5),b("L07",-0.4),cnt("{}+",0,150,on("L07",5),0.6),NUM,180,word=("L07",5),beat_end=b("L07")))
A.append(GM.BigNum(on("L08",0),b("L08",-0.1),cnt("{:,}",0,1836,on("L08",0),0.9),NUM,190,word=("L08",0),beat_end=b("L08")))
#A.append(P(on("L08",2),b("L08",-0.1),"busts_in_silhouette",("scr",0.5,0.40),250,("L08",2),off=(0,0),beat_end=b("L08"),exit="shrink"))
# --- L09 Delta Works pins (brick = built works) on 'Delta Works' / 'dams, locks, storm barriers'
BRICK=icons_hf.img(icons_hf.lib_path("brick"))
DAMS=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"data","dams.json")))["dams"]
for i,nm_ in enumerate(["Oosterscheldekering","Brouwersdam","Grevelingendam","Philipsdam","Oesterdam","Haringvlietdam","Hartelkering"]):
    A.append(FX.HeroFocus(on("L09",5,-0.1)+0.12*i,b("L09",0.0),DAMS[nm_],dim=0.0,ring=False,col=(255,200,60),core=5.0,glow=18,draw_on=0.5,tag="dams"))
for i,p in enumerate([]):
    A.append(GM.Badge(on("L09",5,-0.1)+0.07*i,b("L09",-0.4)+0.05*i,p,glyph="",img=BRICK,col=BLUE,size=104,word=("L09",5),beat_end=b("L09",0.2),sound="popb" if i==0 else None))
# --- L10 700 km ragged coast (orange) -> 80 km schematic dam line (yellow)
def coast_seg():
    big=max(NLD,key=len); r=np.asarray(big); m=(r[:,0]>3.3)&(r[:,0]<4.65)&(r[:,1]>51.25)&(r[:,1]<52.05); best=[];cur=[]
    for i in range(len(r)):
        if m[i]: cur.append(tuple(r[i]))
        else:
            if len(cur)>len(best): best=cur
            cur=[]
    return best if len(best)>=len(cur) else cur
OLD=coast_seg(); NEW=[(3.42,51.40),(3.45,51.54),(3.67,51.585),(3.70,51.65),(3.86,51.765),(4.05,51.835),(4.12,51.98)]
A.append(K2.GlowRoute(on("L10",1),b("L10",0.0),OLD,dur=1.0,col=ORG,w=8,glow=22))
A.append(K2.GlowRoute(on("L10",4),b("L10",0.1),NEW,dur=0.8,col=YEL,w=13,glow=34))
A.append(GM.BigNum(on("L10",1),w("L10",4,-0.15),cnt("{} km",0,700,on("L10",1),0.8),NUM,170,word=("L10",1),beat_end=w("L10",4)))
A.append(GM.BigNum(on("L10",5),b("L10",-0.05),cnt("{} km",700,80,on("L10",5),0.5),NUM,170,word=("L10",5),beat_end=b("L10")))
# --- L11 1997, pulse on 'this barrier'; L12 doors not in the water
A.append(GM.BigNum(on("L11",4),b("L11",-0.1),"1997",NUM,190,word=("L11",4),beat_end=b("L11"),enter="slam"))
A.append(FX.HeroFocus(on("L12",4),b("L13",-0.1),lambda t: gate_lines(0.0),dim=0.0,ring=False,tag="docks"))   # gates in their docks: thin glow trace
# --- L13 docks (cyan) + a ship sailing through the open gap
def dock(g):
    ths=np.linspace(g["a0"],g["a1"],24); o=[g["P"]+np.array([math.cos(t),math.sin(t)])*(g["R"]+35) for t in ths]; i_=[g["P"]+np.array([math.cos(t),math.sin(t)])*(g["R"]-35) for t in ths[::-1]]
    pts=[loc2ll(*q) for q in o+i_]; pts.append(pts[0]); return np.array(pts)
A.append(K2.NeonTerr(on("L13",5),b("L13",0.0),[dock(g) for g in GATES],col=CYAN,minarea=0))
SHIP=[(on("L13",10),*loc2ll(*(UCH*-520))),(b("L13",0.2),*loc2ll(*(UCH*420)))]
#A.append(P(on("L13",10),b("L13",-0.05),"ship",SHIP,230,("L13",10),off=(0,-60),beat_end=b("L13"),exit="shrink"))  # replaced by ShipFX
# --- L14 water over 3 m; L15 automatically (computer-controlled)
# --- L14-L17 storm surge (graphic on the real channel water) pushing up the Nieuwe Waterweg against the closing gates
WJ=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"data","water.json")))
AX0=np.array([-109.0,92.0]); UA=np.array(UCH,float); NA=np.array([-UA[1],UA[0]])
def to_loc(al,cr): return AX0+UA*al+NA*cr
_wl=wall_local(1.0); _aw=(_wl-AX0)@UA; _cw=(_wl-AX0)@NA; _o=np.argsort(_cw); _aw,_cw=_aw[_o],_cw[_o]
SW0,SW1=on("L16",2),w("L16",3,0.9)
FKEYS=[(on("L14",1),-1700.0),(b("L14"),-900.0),(a("L16"),-560.0),(SW1,60.0)]
def surge_clip(t):
    f=FX._keys(FKEYS,t); crs=np.linspace(-900,900,61); fr=[min(f,float(np.interp(c,_cw,_aw))-10.0) if t>SW0 else f for c in crs]
    pts=[to_loc(-5000,crs[0])]+[to_loc(a_,c) for a_,c in zip(fr,crs)]+[to_loc(-5000,crs[-1])]
    return [loc2ll(*q) for q in pts]
A.append(FX.ShipFX(a("L13",0.3),b("L13",0.15),[loc2ll(*to_loc(al_,-70)) for al_ in np.linspace(-1100,900,11)],length_m=300,beam_m=46,tag="ship"))
A.append(FX.WaterSurge(on("L14",1),b("L17",0.0),WJ["polys"],clip=surge_clip,flow=(loc2ll(*to_loc(-1500,0)),loc2ll(*to_loc(0,0))),col=(40,150,255),a=0.40,chevrons=3))
A.append(GM.BigNum(on("L14",6),b("L14",-0.05),cnt("+{} m",0,3,on("L14",6),0.4),NUM,180,word=("L14",6),beat_end=b("L14")))
#A.append(P(on("L15",2),b("L15",-0.05),"desktop_computer",("scr",0.5,0.33),240,("L15",2),off=(0,0),beat_end=b("L15"),exit="shrink"))
# --- L16 swing / fill / sink (Gates) + droplet badge on 'fill'; L17 two hours
# --- L15 hero focus on the gates: trace that follows the swing, pulsing ring, subtle surround darkening, callout
def sw_of(t): return GM._eios(gt.clamp((t-SW0)/(SW1-SW0)))
A.append(FX.HeroFocus(on("L15",0),b("L16",-0.2),lambda t: gate_lines(sw_of(t)),dim=0.32,ring=True,tag="gates"))
A.append(GM.CountryLabel(on("L15",0,0.04),b("L15",0.3),"Maeslant gates",loc2ll(-40,760),cap=0.026,tilt=-4.0,stagger=0.03,word=("L15",0),beat_end=b("L15"),
                         arrow=dict(to=loc2ll(-60,260),off=(0,-6),bend=0.2,w=5,head=20)))
DROP=icons_hf.img(icons_hf.lib_path("droplet"))
#A.append(GM.Badge(on("L16",4),w("L16",8,-0.1),("scr",0.5,0.30),glyph="",img=DROP,col=BLUE,size=130,tail=False,word=("L16",4),beat_end=w("L16",8)))
A.append(GM.BigNum(on("L17",1),b("L17",-0.05),"2 hours",NUM,170,word=("L17",1),beat_end=b("L17")))
#A.append(P(on("L17",1),b("L17",-0.05),"hourglass_not_done",("scr",0.5,0.30),250,("L17",1),off=(0,0),beat_end=b("L17"),exit="shrink"))
# --- L18 ball joints: rings on both joints + 10 m
for i,p in enumerate((PN,PS)): A.append(K.OpenRing(on("L18",3)+0.12*i,b("L18",-0.05),p,r=60,col=YEL,w=8))
A.append(GM.BigNum(on("L18",5),b("L18",-0.1),cnt("{} m",0,10,on("L18",5),0.4),NUM,180,word=("L18",5),beat_end=b("L18")))
# --- L19 every September a test closure
A.append(GM.BigNum(on("L19",1),w("L19",6,-0.2),"September",NUM,130,word=("L19",1),beat_end=w("L19",6)))   # was calendar icon
A.append(P(on("L19",6),b("L19",-0.05),"check_mark_button",("scr",0.68,0.30),200,("L19",6),off=(0,0),beat_end=b("L19"),exit="shrink"))
# --- L20 first real closure: storm + Dec 2023
A.append(FX.StormFX(on("L20",6),w("L20",9,-0.45),cover=0.36,rain=0.6,tag="pia",flashes=(w("L20",6,0.15),)))  # was cloud_with_lightning icon
#A.append(P(on("L20",6),b("L20",-0.1),"cloud_with_lightning",("scr",0.5,0.36),260,("L20",6),off=(0,0),beat_end=b("L20"),exit="shrink"))
A.append(GM.BigNum(on("L20",9),b("L20",-0.05),"Dec 2023",NUM,160,word=("L20",9),beat_end=b("L20"),enter="slam"))
# --- L21 all six storm surge barriers (rings) + shield; L22 South Holland + 2 million
for i,p in enumerate([RAMS,HIJS,HART,BAR,HARV,OOST]): A.append(K.OpenRing(on("L21",1)+0.13*i,b("L21",-0.1),p,r=44,col=YEL,w=7))
A.append(P(on("L21",3),b("L21",-0.1),"shield",("scr",0.5,0.24),230,("L21",3),off=(0,0),beat_end=b("L21"),exit="shrink"))
A.append(K2.NeonTerr(on("L22",5),a("L22",2.0),("NLD","South Holland"),col=GRN,minarea=0.0005))
A.append(GM.BigNum(on("L22",1),b("L22",-0.3),cnt("{} million",0,2,on("L22",1),0.4),NUM,170,word=("L22",1),beat_end=b("L22")))
#A.append(P(on("L22",3),b("L22",-0.1),"busts_in_silhouette",("scr",0.5,0.36),230,("L22",3),off=(0,0),beat_end=b("L22"),exit="shrink"))
# ---------------------------------------------------------------- captions
A.append(FX.HeroFocus(on("L01",5),b("L01",0.1),lambda t: gate_lines(0.0),dim=0.25,ring=True,tag="doors"))
# hero focus whenever the barrier is narrated (L02 name, L03 width, L11 'this barrier')
A.append(FX.HeroFocus(on("L02",3),b("L02",0.0),lambda t: gate_lines(0.0),dim=0.25,ring=True,tag="name"))
A.append(FX.HeroFocus(a("L04",0.0),b("L04",0.0),lambda t: gate_lines(0.0),dim=0.0,ring=False,tag="record"))
A.append(FX.HeroFocus(on("L03",1),b("L03",0.0),lambda t: gate_lines(0.0),dim=0.0,ring=False,tag="width"))
A.append(FX.HeroFocus(on("L11",6),b("L11",0.1),lambda t: gate_lines(0.0),dim=0.25,ring=True,tag="this"))
# ---- plan semantics for preflight (playbook L): (match, kind, why[, allow])
DECL=[("CountryLabel","label","place names on their word (rule K)"),
      ("BigNum","number","numbers shown as big text (rule L3)"),("trophy","prop","'bigger moving parts than any other' = a world record -> trophy"),
      
      ("Badge&@L07","badge","dike-breach sites on the map (schematic X marks)"),
      
      ("check_mark_button","prop","'closed as a test' passed: status concept"),
      ("shield","prop","protection concept; rings mark the six real barrier sites")]
FOCUS={"L01":"CountryLabel:NETHERLANDS","L02":"Maeslant Barrier","L03":"BigNum&@L03","L04":"trophy","L05":"BigNum:1953","L06":"StormFX&#storm1953",
       "L07":"WaterSurge&#flood1953","L08":"BigNum&@L08","L09":"HeroFocus&#dams","L10":"GlowRoute","L11":"BigNum:1997","L12":"HeroFocus&#docks","L13":"ShipFX",
       "L14":"WaterSurge","L15":"HeroFocus&#gates","L16":"HeroFocus&#gates","L17":"BigNum&@L17","L18":"OpenRing","L19":"BigNum&@L19","L20":"StormFX&#pia",
       "L21":"OpenRing","L22":"NeonTerr"}
HERO=dict(words=r"\b(barrier|gates?|doors)\b",actor="HeroFocus",exempt=("L18","L21"))
CAPS={"L01":["Why does this country","keep two giant doors","next to the sea?"],"L02":["This is the Maeslant Barrier,","near Rotterdam."],"L03":["Each gate is","210 meters wide."],
      "L04":["No flood barrier","has bigger moving parts."],"L05":["To see why,","go back to 1953."],"L06":["One winter night,","a storm and a spring tide","struck together."],
      "L07":["Dikes broke in","over 150 places."],"L08":["1,836 people died."],"L09":["So they built the Delta Works:","dams, locks","and storm barriers."],
      "L10":["A 700-kilometer coastline","became 80."],"L11":["The last piece,","in 1997,","was this barrier."],"L12":["But here's the twist:","its doors usually","aren't in the water."],
      "L13":["Each gate rests","in a dock on the bank,","so ships pass freely."],"L14":["If the water is forecast","over 3 meters,"],"L15":["they close automatically."],
      "L16":["The gates swing out,","fill with water,","and sink to the bottom,"],"L17":["within two hours."],"L18":["They swing on ball joints","10 meters wide."],
      "L19":["Every September,","it's closed as a test."],"L20":["But it first closed","at full storm level","in December 2023,"],
      "L21":["alongside every storm barrier","in the country,"],"L22":["guarding 2 million people","in South Holland."]}
LAYERS=[("world4",0,0,0),("europe6",500,1100,0.04),("nl8",2500,4000,0.04),("nl9",30000,40000,0.05),("delta_s2_11",45000,58000,0.05),
        ("ms14_ng_v2",480000,580000,0.04),("ms16c_ng_v2",1150000,1400000,0.03)]
BLURS=[(1.8,a("L02",0.4),4),(a("L03",0.05),a("L03",1.2),3),(a("L05",0.1),a("L06",-0.1),4),(a("L11",0.1),a("L11",1.9),4),(a("L21",0.1),a("L22",-0.1),3),(a("L22",1.7),TOT-0.15,4)]
gt.cap_chunks=lambda caps,maxw=5: caps
ep=K.GlobeEpisode("netherlands-maeslant",HERE,LAYERS,cam,A,caps=CAPS,
    music=dict(file="/workspace/next6/bgm/loop75-a.wav",start=0.0,tempo=1.0,db=-15,duck=-4,mixer="v2",seed=11,beat_snap=False),
    extra_sfx=[(1.75,"whooshL",-4),(a("L03"),"whoosh",-6),(a("L05"),"whooshL",-4),(a("L11"),"whooshL",-4),(on("L16",2),"sweep",-5),(on("L16",8),"thud",-5),
               (a("L21"),"whooshL",-5),(a("L22",1.6),"whooshL",-4)],
    flashes=[],transitions=[],vign=0.25,auto_flash=False,build_dir="build_ggt",blurs=BLURS,**TLK)
# thumbnail plan (preflight "thumb"; built by geo_template/thumbs, no video re-render)
THUMB=dict(text=["2 GIANT","SEA DOORS"],hero="HeroFocus#gates (gates closed, surge blocked)",t=43.6,view=([-190,160],0.95),label="Netherlands",why="title: two giant doors next to the sea")
if __name__=="__main__": run(ep)
