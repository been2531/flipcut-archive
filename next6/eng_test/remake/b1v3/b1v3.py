"""B1v3 — Korea 110V→220V, satellite map-zoom remake. Usage: b1v3.py <f0> <f1> <out.mp4> | still <t> <png>"""
import sys, math, json, re, subprocess, numpy as np, skia
sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake/b1v3")
from mapr3 import *
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union
from shapely.prepared import prep
SP=1.058; TOT=36.57/SP; NF=int(round(TOT*FPS))
SUBS=chunk_captions(json.load(open("/workspace/lean_main/next6/eng_test/remake/b1loop/subs.json")),SP,4)
# ---------------- voltage classes (US DOC "Electric Current Abroad" 2002; US DOE)
volt=json.load(open(f"{D}/data/eca_volt.json"))
ALIAS={"China, Peoples Republic of":"China","Congo, Republic of":"Republic of the Congo","Czech Republic a.c.":"Czechia","Djibouti, Republic of":"Djibouti",
 "Germany, Federal Republic of":"Germany","Korea, Republic of":"South Korea","Kazakstan":"Kazakhstan","Macedonia":"North Macedonia","Mali, Republic of":"Mali",
 "Serbia-Montenegro":"Serbia","Slovak Republic":"Slovakia","Swaziland":"eSwatini","Tanzania":"United Republic of Tanzania","Yemen, Republic of":"Yemen",
 "Burma":"Myanmar","Cape Verde":"Cabo Verde","Guinea-Bissau a.c.":"Guinea-Bissau","Western Samoa a.c.":"Samoa","Bahamas":"The Bahamas","Hong Kong":"Hong Kong S.A.R."}
norm=lambda s:re.sub(r"[^a-z]","",s.lower()); cls={}
for k,v in volt.items():
    if v and min(v)>=200: cls[norm(ALIAS.get(k,k))]="hi"
for n in ("unitedstatesofamerica","japan","canada","mexico","taiwan"): cls[n]="lo"
cls["serbia"]="hi"; cls["montenegro"]="hi"; cls["southkorea"]="hi"
HI=[c for c in COUNTRIES if cls.get(norm(c["name"] or ""))=="hi"]
for c in HI: c["lon"]=float(np.mean(np.concatenate(c["rings"])[:,0]))
KOR=BYISO["KOR"]; USA=BYISO["USA"]; JPN=BYISO["JPN"]
KLEN=path_len(KOR["path"])
FL_KR=load_flag("Flag_of_South_Korea"); FL_US=load_flag("Flag_of_the_United_States"); FL_JP=japan_flag()
US_B=main_ring_bounds(USA); JP_B=(lambda r:(float(merc(r[:,0],r[:,1])[0].min()),float(merc(r[:,0],r[:,1])[1].min()),float(merc(r[:,0],r[:,1])[0].max()),float(merc(r[:,0],r[:,1])[1].max())))(np.concatenate(JPN["rings"]))
KR_B=(lambda r:(float(merc(r[:,0],r[:,1])[0].min()),float(merc(r[:,0],r[:,1])[1].min()),float(merc(r[:,0],r[:,1])[0].max()),float(merc(r[:,0],r[:,1])[1].max())))(np.array([[124.7,35.1],[130.1,37.4]]))
# ---------------- dots
kp=prep(unary_union([p for p in (Polygon(r) for r in KOR["rings"] if len(r)>30) if p.area>0.002]))
dots=[]; step=0.15
for j,lat in enumerate(np.arange(33.0,38.7,step*0.866)):
    for lon in np.arange(124.5,131.0,step):
        lo=lon+(step/2 if j%2 else 0)
        if kp.contains(Point(lo,lat)): dots.append((lo,lat))
dots=np.array(dots); rng=np.random.default_rng(7); dots=dots+rng.uniform(-0.045,0.045,dots.shape); rank=np.empty(len(dots)); rank[rng.permutation(len(dots))]=np.arange(len(dots))/len(dots)
SAM=(129.165,37.449)
REFI=int(np.argmin((dots[:,0]-126.95)**2+(dots[:,1]-35.05)**2)); REF=dots[REFI]
fine=[]; rgf=np.random.default_rng(21)
while len(fine)<420:
    lo,la=SAM[0]+rgf.normal(0,0.16),SAM[1]+rgf.normal(0,0.14)
    if math.hypot((lo-SAM[0])*0.8,la-SAM[1])<0.36 and kp.contains(Point(lo,la)): fine.append((lo,la))
fine=np.array(fine); fd=np.hypot((fine[:,0]-SAM[0])*math.cos(math.radians(37.4)),fine[:,1]-SAM[1]); frk=rng.random(len(fine))
CITIES=dict(Seoul=(126.98,37.57),Busan=(129.08,35.18),Daegu=(128.60,35.87),Gwangju=(126.85,35.16),Daejeon=(127.38,36.35),Gangneung=(128.90,37.75),Chuncheon=(127.73,37.88),Jeonju=(127.15,35.82))
# spark path S6 (Samcheok → whole country)
PATH=np.array([SAM,CITIES["Gangneung"],CITIES["Chuncheon"],CITIES["Seoul"],(126.7,36.8),CITIES["Daejeon"],CITIES["Jeonju"],CITIES["Gwangju"],(126.6,34.8),(127.7,34.9),CITIES["Busan"],CITIES["Daegu"],(128.7,36.6),(129.3,36.1)])
def dens(P,n=400):
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]; u=np.linspace(0,d[-1],n)
    return np.c_[np.interp(u,d,P[:,0]),np.interp(u,d,P[:,1])]
PD=dens(PATH,600)
du=np.array([np.argmin(np.hypot(PD[:,0]-x,PD[:,1]-y))/599 for x,y in dots])
WIRE=dens(np.array([CITIES["Seoul"],(127.15,36.95),CITIES["Daejeon"],(127.95,36.15),CITIES["Daegu"],(128.85,35.55),CITIES["Busan"]]),300)
BADGE=skia.Image.open("/workspace/wt-pair1/packages/kinetic/public/host/ep/loop/badge1.png")
# ---------------- camera
T=lambda x:x/SP
G0=(100.0,22.0,0.40*W); G1=(127.8,36.2,3.4*W)
S_MATCH=G1[2]*math.cos(math.radians(G1[1]))
def gl_interp(u):
    return (G0[0]+(G1[0]-G0[0])*u, G0[1]+(G1[1]-G0[1])*u, math.exp(math.log(G0[2])+(math.log(G1[2])-math.log(G0[2]))*u))
KM=mview(127.8,36.2,S_MATCH); K1=mview(127.8,36.15,9600); K1b=mview(127.85,36.1,10400)
WA=mview(85,28,370); WB=mview(112,28,395); WC=mview(-170+360,40,330); WD=mview(-166+360,41,345)
K3=mview(127.8,36.0,9200); K3b=mview(127.8,36.05,10000); K4=mview(127.55,36.35,10600)
K5=mview(127.7,36.2,10200); SV=mview(SAM[0]-0.03,SAM[1]-0.03,38000); SVb=mview(SAM[0]-0.08,SAM[1]-0.02,46000)
K6=mview(127.8,36.0,9400); K6b=mview(127.85,36.0,10200); K7=mview(128.4,36.2,9800)
K8a=mview(127.5,36.75,9800); K8b=mview(128.45,35.75,10600)
K9=mview(127.8,36.0,9600); RV=mview(REF[0],REF[1],26000); RVb=mview(REF[0]+0.01,REF[1],31000)
K10=mview(127.8,36.05,10000); K10b=mview(127.8,36.15,9000)
def seg(t,a,b,va,vb,fn=eio): return lerpview(va,vb,fn((t-a)/(b-a)))
def camera(t):
    """returns ('globe',lon,lat,R) or ('map',cx,cy,s) — never still"""
    if t<2.0:
        u=0.12*(t/2.0)+0.88*eio(t/2.0); return ("globe",)+gl_interp(u)
    if t<3.0: return ("map",)+lerpview(KM,K1,eo((t-2.0)/1.0))
    if t<T(4.03): return ("map",)+seg(t,3.0,T(4.03),K1,K1b,lambda x:x)
    if t<4.75: return ("map",)+seg(t,T(4.03),4.75,K1b,WA)
    if t<6.3: return ("map",)+seg(t,4.75,6.3,WA,WB,ease)
    if t<7.3: return ("map",)+seg(t,6.3,7.3,WB,WC)
    if t<T(8.76): return ("map",)+seg(t,7.3,T(8.76),WC,WD,lambda x:x)
    if t<9.5: return ("map",)+seg(t,T(8.76),9.5,WD,K3)
    if t<T(11.72): return ("map",)+seg(t,9.5,T(11.72),K3,K3b,lambda x:x)
    if t<T(15.02): return ("map",)+seg(t,T(11.72),T(15.02),K3b,K4,ease)
    if t<14.65: return ("map",)+seg(t,T(15.02),14.65,K4,K5,lambda x:x)
    if t<15.8: return ("map",)+seg(t,14.65,15.8,K5,SV)
    if t<T(20.27): return ("map",)+seg(t,15.8,T(20.27),SV,SVb,lambda x:x)
    if t<19.95: return ("map",)+seg(t,T(20.27),19.95,SVb,K6)
    if t<T(22.70): return ("map",)+seg(t,19.95,T(22.70),K6,K6b,lambda x:x)
    if t<T(24.48): return ("map",)+seg(t,T(22.70),T(24.48),K6b,K7,ease)
    if t<23.75: return ("map",)+seg(t,T(24.48),23.75,K7,K8a)
    if t<T(30.07): return ("map",)+seg(t,23.75,T(30.07),K8a,K8b,lambda x:x)
    if t<29.9: return ("map",)+seg(t,T(30.07),29.9,K8b,K9)
    if t<30.85: return ("map",)+seg(t,29.9,30.85,K9,RV)
    if t<T(33.40): return ("map",)+seg(t,30.85,T(33.40),RV,RVb,lambda x:x)
    if t<32.5: return ("map",)+seg(t,T(33.40),32.5,RVb,K10)
    if t<33.3: return ("map",)+seg(t,32.5,33.3,K10,K10b,lambda x:x)
    if t<33.75: return ("map",)+lerpview(K10b,KM,(lambda u:u*u)((t-33.3)/0.45))
    u=1-(t-33.75)/(TOT-33.75); u=0.12*u+0.88*eio(u)
    return ("globe",)+gl_interp(max(0,u))
# ---------------- helpers
def cap_at(t):
    for c in SUBS:
        if c["start"]-0.02<=t<c["end"]+0.06: 
            a=clamp((t-c["start"]+0.02)/0.08)
            return c["text"],a,0.94+0.06*eo((t-c["start"])/0.15)
    return None,0,1
def pop(t,t0,d=0.45): return spring(t-t0) if t>=t0 else 0.0
def fade(t,a,b,fi=0.25,fo=0.25): return clamp((t-a)/fi)*clamp((b-t)/fo) if a<=t<=b else 0.0
def ylabel(view,lon,lat): x,y=to_screen(view,lon,lat); return float(x),float(y)
def draw_frame(t,shake=(0,0)):
    surf=skia.Surface(W,H); cv=surf.getCanvas(); cv.clear(skia.Color(4,10,28)); f=int(t*FPS)
    cam=camera(t); cv.save(); cv.translate(*shake)
    sep=0.0
    if cam[0]=="globe":
        _,lon0,lat0,R=cam; globe(cv,lon0,lat0,R,f)
        # Korea glow on globe (opening + closing)
        a=1.0 if t>30 else clamp((t-0.2)/0.3)
        draw_t=1.0 if t>30 else eo((t-0.25)/0.9)
        p=skia.Path()
        for r in KOR["rings"]:
            if len(r)<8: continue
            x,y,vis=globe_proj(lon0,lat0,R,r[:,0],r[:,1])
            if not vis.all(): continue
            p.moveTo(x[0],y[0]); [p.lineTo(a_,b_) for a_,b_ in zip(x[1:],y[1:])]; p.close()
        if t<30:
            fp=P(); fp.setColor(skia.Color(255,150,58)); fp.setAlphaf(0.55*a*clamp((t-0.6)/0.4)); cv.drawPath(p,fp)
        glow_border(cv,(W/2,CY,1.0),p,draw_t,alpha=a,width=3,glow=18) if False else None
        # glow on globe in screen space
        for wd,bl,al in ((16,10,0.9),(6,3,0.9)):
            g=P(); g.setStyle(skia.Paint.kStroke_Style); g.setStrokeWidth(wd); g.setColor(skia.Color(255,214,90)); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,bl)); g.setAlphaf(al*a)
            if draw_t<1: g.setPathEffect(skia.DashPathEffect.Make([path_len(p)*draw_t,1e5],0))
            cv.drawPath(p,g)
        wl=P(); wl.setStyle(skia.Paint.kStroke_Style); wl.setStrokeWidth(2.5); wl.setColor(0xFFFFFFFF); wl.setAlphaf(a)
        if draw_t<1: wl.setPathEffect(skia.DashPathEffect.Make([path_len(p)*draw_t,1e5],0))
        cv.drawPath(p,wl)
        if t>1.0 and t<30:   # home lights start on the globe
            x,y,vis=globe_proj(lon0,lat0,R,dots[:,0],dots[:,1])
            for i in np.where(vis)[0]:
                k=pop(t,1.0+rank[i]*1.3)
                if k>0.05: disc_glow(cv,x[i],y[i],max(1.2,R/1300)*clamp(k,0,1.4),(255,226,150),0.9*clamp(k))
        view=None
    else:
        view=cam[1:]; draw_base(cv,view)
        if 8.9<t<16.6: sep=clamp((t-8.9)/0.6)*clamp((16.6-t)/0.7)
        overlays(cv,view,t,f)
        draw_clouds(cv,view,t)
    cv.restore()
    return surf,view,sep
def offs_for(view):
    cx,cy,s=view; half=(W/2)/s
    return [o for o in (-2*math.pi,0,2*math.pi) if cx+half>-math.pi+o-0.4 and cx-half<math.pi+o+0.4]
def shifted(view,o): return (view[0]-o,view[1],view[2])
def overlays(cv,view,t,f):
    s=view[2]
    # ---------- S1/S2: Korea glow + homes
    if t<T(8.76) or t>T(33.40):
        glow_border(cv,view,KOR["path"],1.0,alpha=1.0 if t<4.2 or t>T(33.40) else 0.8,width=3,glow=16)
    if t<4.1 or t>T(33.40):
        xs,ys=to_screen(view,dots[:,0],dots[:,1]); r=max(2.0,min(5.0,s/2300))
        for i,(x,y) in enumerate(zip(xs,ys)):
            if -20<x<W+20 and -20<y<H+20:
                k=1.0 if t>30 else pop(t,1.0+rank[i]*1.3)
                if k>0.05: disc_glow(cv,x,y,r*clamp(k,0,1.4),(255,226,150),0.95*clamp(k))
    if 1.05<t<T(4.03)+0.1:
        x,y=W/2,ylabel(view,127.8,38.95)[1]
        a=fade(t,1.05,T(4.03)+0.1,0.15,0.2)
        if t<2.55:
            n=int(17530000*eo((t-1.1)/1.2)); k=pop(t,1.05)
            label(cv,f"{n:,}",x,y,92,a,k,tf=TF_NUM,track=0.02,glowcol=skia.Color(255,200,90)); label(cv,"HOMES",x,y+62,44,a,k,track=0.25)
        else:
            k=pop(t,2.55); label(cv,"32 YEARS",x,y,92,a,k,tf=TF_NUM,track=0.04,glowcol=skia.Color(255,200,90)); label(cv,"1973 – 2005",x,y+62,44,a,k,track=0.18)
    # ---------- S2 world: ≥220V sweep, US/JP low
    if T(4.03)<t<9.4:
        a_all=clamp((9.4-t)/0.5)
        for o in offs_for(view):
            v2=shifted(view,o)
            for c in HI:
                d=abs(((c["lon"]-127.8+180)%360)-180)/180
                k=clamp((t-(4.15+d*1.1))/0.35)*a_all
                if k>0.01:
                    fill_country(cv,v2,c["path"],(255,140,40),0.42*k)
                    with MapCanvas(cv,v2) as c2:
                        p=P(); p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(1.6/s); p.setColor(skia.Color(255,200,120)); p.setAlphaf(0.8*k); c2.drawPath(c["path"],p)
            kl=clamp((t-6.55)/0.3)*a_all
            if kl>0.01:
                flag_fill(cv,v2,USA["path"],FL_US,US_B,0.82*kl,1.0,t); flag_fill(cv,v2,JPN["path"],FL_JP,JP_B,0.9*kl,1.0,t)
                glow_border(cv,v2,USA["path"],eo((t-6.55)/0.6),col=(90,160,255),alpha=kl,width=2,glow=12)
                glow_border(cv,v2,JPN["path"],eo((t-6.55)/0.6),col=(90,160,255),alpha=kl,width=2,glow=12)
            # animated bolt along an arc Japan → US
            if 6.8<t<8.6:
                a0=np.array(merc(139.5,36.0)); a1=np.array(merc(-118.0+360,37.0)); mid=(a0+a1)/2+np.array([0,0.35])
                u=eio((t-6.85)/1.3); q=lambda u_:(1-u_)**2*a0+2*(1-u_)*u_*mid+u_**2*a1
                pts=[q(x) for x in np.linspace(0,u,40)]
                sp=[(W/2+(px-v2[0])*s, CY-(py-v2[1])*s) for px,py in pts]
                pa=skia.Path(); pa.moveTo(*sp[0]); [pa.lineTo(*p_) for p_ in sp[1:]]
                ln=P(); ln.setStyle(skia.Paint.kStroke_Style); ln.setStrokeWidth(4); ln.setColor(skia.Color(140,200,255)); ln.setPathEffect(skia.DashPathEffect.Make([14,12],-t*60)); ln.setAlphaf(0.9*a_all); cv.drawPath(pa,ln)
                bolt(cv,sp[-1][0],sp[-1][1],34,a_all*clamp((t-6.8)/0.15),(140,210,255))
        if 4.9<t:
            x,y=ylabel(view,62,52); label(cv,"220–240 V",x,y,74,fade(t,4.95,6.45,0.1,0.3),pop(t,4.95),glowcol=skia.Color(255,150,50))
        if 6.75<t:
            x,y=ylabel(view,-178+360,52); x=min(max(x,300),W-300)
            label(cv,"100–127 V",x,y,74,fade(t,6.75,8.6,0.1,0.3),pop(t,6.75),glowcol=skia.Color(90,160,255))
    # ---------- S3: Korea 110V, flag, flat plug
    if 9.0<t<T(15.02)+0.3:
        kf=clamp((t-9.05)/0.35); kfo=1-0.6*clamp((t-10.1)/0.5)
        fa=0.9*kf*kfo*clamp((T(15.02)+0.3-t)/0.3)
        fill_country(cv,view,KOR["path"],(250,250,250),fa)
        flag_fill(cv,view,KOR["path"],FL_KR,KR_B,fa,1.0,t)
        glow_border(cv,view,KOR["path"],eo((t-9.0)/0.7),col=(90,160,255),alpha=clamp((T(15.02)+0.3-t)/0.3),width=3,glow=16,plen=KLEN)
    if 9.25<t<T(11.72)+0.1:
        x,y=ylabel(view,127.8,38.95); label(cv,"110 V",x,y,104,fade(t,9.25,T(11.72)+0.1,0.1,0.2),pop(t,9.25),tf=TF_NUM,glowcol=skia.Color(90,160,255))
    if 10.1<t<T(11.72)+0.2:
        x,y=ylabel(view,130.35,36.55); k=pop(t,10.12); plug(cv,x,y,150*k,0,fade(t,10.1,T(11.72)+0.2,0.08,0.2),rot=-8+4*math.sin(t*3))
    # ---------- S4: appliances, flicker, blow
    if T(11.72)-0.05<t<T(15.02)+0.2:
        kinds=[("tv","Seoul"),("fridge","Busan"),("fan","Daegu"),("bulb","Gwangju"),("tv","Daejeon")]
        blown=t>13.15
        for i,(kd,cn) in enumerate(kinds):
            x,y=ylabel(view,*CITIES[cn]); k=pop(t,11.15+i*0.2)
            on=1.0 if t<12.05 else (0.0 if blown else (0.35+0.65*(math.sin(t*47+i*2)>0)))
            disc_glow(cv,x,y,7,(255,226,150),1.0*clamp(k))
            appliance(cv,kd,x,y-70*clamp(k),110*clamp(k,0,1.3),fade(t,11.15+i*0.2,T(15.02)+0.2,0.05,0.25),on)
            if blown and t<13.9:
                u=(t-13.15)/0.75
                for j in range(9):
                    ang=j*40+i*13; rr=20+120*eo(u)
                    bolt(cv,x+rr*math.cos(math.radians(ang)),y-70+rr*math.sin(math.radians(ang)),22*(1-u),(1-u),(255,230,120),False)
    # ---------- S5: 1973, Samcheok
    if T(15.07)-0.05<t<15.4:
        x,y=ylabel(view,127.8,38.95); label(cv,"1973",x,y,120,fade(t,T(15.07)-0.05,15.4,0.08,0.25),pop(t,T(15.07)-0.05),tf=TF_NUM,glowcol=skia.Color(255,200,90))
    if 15.0<t<19.6:
        xs,ys=to_screen(view,fine[:,0],fine[:,1]); r=max(2.0,min(6,s/9000))
        front=(t-16.55)*0.11
        for i,(x,y) in enumerate(zip(xs,ys)):
            if -10<x<W+10 and -10<y<H+10:
                sw=fd[i]<front-0.03*frk[i]
                col=(255,150,58) if sw else (190,215,255)
                disc_glow(cv,x,y,r*(1.25 if sw else 1),col,0.95*clamp((t-15.0)/0.4)*clamp((19.6-t)/0.3))
    if 15.6<t<19.7:
        x,y=ylabel(view,*SAM); a=clamp((19.7-t)/0.3)
        if t>16.55: ring(cv,x,y,((t-16.55)/1.1)%1.0,maxr=300)
        pin(cv,x,y,1.25*clamp(pop(t,15.7),0,1.3)*a)
        label(cv,"SAMCHEOK",x,y+76,58,a*clamp((t-15.85)/0.2),pop(t,15.85),track=0.14)
        for j,ang in enumerate((200,250,300)):
            u=((t-16.7-j*0.25)/0.9)%1.0 if t>16.7+j*0.25 else None
            if u is not None:
                rr=60+420*u; bolt(cv,x+rr*math.cos(math.radians(ang)),y-rr*math.sin(math.radians(ang))*-1,30,(1-u)*a,(255,220,90))
    if T(18.77)<t<19.7:
        label(cv,"220 V",W/2,ylabel(view,SAM[0]-0.05,SAM[1]+0.24)[1],104,fade(t,T(18.77),19.7,0.1,0.3),pop(t,T(18.77)),tf=TF_NUM,glowcol=skia.Color(255,150,50))
    # ---------- S6: house by house → 2005
    if 19.3<t<T(33.40):
        u=eio((t-19.45)/1.85)
        xs,ys=to_screen(view,dots[:,0],dots[:,1]); r=max(2.0,min(5.0,s/2300))
        for i,(x,y) in enumerate(zip(xs,ys)):
            if -20<x<W+20 and -20<y<H+20:
                sw=du[i]<=u or t>21.4
                if t>28.5: sw=True
                if t>T(30.07)-1.6 and i==REFI: sw=False
                k=1.0
                if sw and t<21.6: k=1+0.6*clamp(1-(u-du[i])*8)
                disc_glow(cv,x,y,r*k,(255,150,58) if sw else (190,215,255),0.95*clamp((t-19.3)/0.3))
        if t<21.5:
            ip=min(599,int(u*599)); trail=PD[max(0,ip-80):ip+1]
            tx,ty=to_screen(view,trail[:,0],trail[:,1])
            pa=skia.Path(); pa.moveTo(tx[0],ty[0]); [pa.lineTo(a_,b_) for a_,b_ in zip(tx[1:],ty[1:])]
            g=P(); g.setStyle(skia.Paint.kStroke_Style); g.setStrokeWidth(10); g.setStrokeCap(skia.Paint.kRound_Cap); g.setColor(skia.Color(255,200,80)); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,6)); cv.drawPath(pa,g)
            bolt(cv,tx[-1],ty[-1],40,clamp((21.5-t)/0.2),(255,226,90))
        if t<T(22.70)+0.1:
            yr=1973+int(32*eio((t-19.45)/1.85)); x,y=ylabel(view,127.8,38.95)
            label(cv,str(yr),x,y,120,fade(t,19.3,T(22.70)+0.1,0.1,0.2),pop(t,19.3),tf=TF_NUM,glowcol=skia.Color(255,200,90) if yr<2005 else skia.Color(255,140,40))
    # ---------- S7: plug morph
    if T(22.70)<t<T(24.48)+0.15:
        fill_country(cv,view,KOR["path"],(255,140,40),0.25*fade(t,T(22.70),T(24.48)+0.15,0.2,0.2))
        x,y=ylabel(view,130.25,36.35); k=pop(t,T(22.75)); m=eio((t-22.25)/0.35)
        plug(cv,x,y,190*k,m,fade(t,T(22.70),T(24.48)+0.15,0.05,0.15),rot=-10+20*m+3*math.sin(t*4))
        if 22.25<t<22.9: ring(cv,x,y-40,(t-22.25)/0.65,maxr=180)
    # ---------- S8: same wires, 2x power, 75% less loss
    if 23.25<t<T(30.07)+0.2:
        a=clamp((T(30.07)+0.2-t)/0.3); dr=eo((t-23.3)/0.6)
        heat=clamp((t-T(26.05))/0.4)*(1-clamp((t-T(27.17))/0.6)); cool=clamp((t-T(27.17))/0.6)
        col=(255,int(200-120*heat),int(80-40*heat)) if cool<0.5 else (int(255-150*cool),int(200+30*cool),int(80+175*cool))
        n=int(299*dr); wx,wy=to_screen(view,WIRE[:n+1,0],WIRE[:n+1,1])
        if n>1:
            pa=skia.Path(); pa.moveTo(wx[0],wy[0]); [pa.lineTo(a_,b_) for a_,b_ in zip(wx[1:],wy[1:])]
            for wd,bl,al in ((30+30*heat,16+12*heat,0.75),(10,4,0.9)):
                g=P(); g.setStyle(skia.Paint.kStroke_Style); g.setStrokeWidth(wd); g.setStrokeCap(skia.Paint.kRound_Cap); g.setStrokeJoin(skia.Paint.kRound_Join); g.setColor(skia.Color(*col)); g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle,bl)); g.setAlphaf(al*a); cv.drawPath(pa,g)
            w=P(); w.setStyle(skia.Paint.kStroke_Style); w.setStrokeWidth(4); w.setColor(0xFFFFFFFF); w.setAlphaf(a); cv.drawPath(pa,w)
            for c_ in ("Seoul","Busan"):
                x,y=ylabel(view,*CITIES[c_]); disc_glow(cv,x,y,12,col,a)
        if t>23.9:
            for j in range(6):
                u=((t-23.9)*0.9-j/6)%1.0
                ip=int(u*299); x,y=to_screen(view,WIRE[ip,0],WIRE[ip,1])
                disc_glow(cv,float(x),float(y),9,(255,255,230),a*0.95)
        if T(25.33)<t<T(27.17):
            x,y=ylabel(view,129.55,37.15); x=min(x,W-260)
            label(cv,"2× POWER",x,y,80,fade(t,T(25.33),T(27.17),0.1,0.25),pop(t,T(25.33)),glowcol=skia.Color(255,200,80))
        if T(27.17)<t<T(30.07)+0.2:
            x,y=ylabel(view,129.55,37.15); x=min(x,W-260); n=int(75*eo((t-T(27.17))/1.0))
            label(cv,f"−{n}%",x,y,110,a*clamp((t-T(27.17))/0.1),pop(t,T(27.17)),tf=TF_NUM,glowcol=skia.Color(120,220,255)); label(cv,"LOSS",x,y+58,46,a*clamp((t-T(27.17))/0.1),pop(t,T(27.17)),track=0.3)
    # ---------- S9/S10: refuser + your wall
    if T(30.07)-0.4<t<T(33.40)+0.3:
        x,y=ylabel(view,*REF); a=fade(t,T(30.07)-0.4,T(33.40)+0.3,0.3,0.3)
        if t>T(32.0)-0.1: ring(cv,x,y,((t-T(32.0)+0.1)/1.0)%1.0,col=(200,210,225),maxr=110,width=5)
        disc_glow(cv,x,y,10+6*clamp(pop(t,T(32.0))),(200,212,230),a)
        if t>T(32.0)+0.15: label(cv,"110 V",x,y-60,52,a*clamp((t-T(32.0)-0.15)/0.15),pop(t,T(32.0)+0.15),col=skia.Color(210,220,235),track=0.12)
    if 31.75<t<T(35.0)+0.1:
        x,y=ylabel(view,130.3,36.5); k=pop(t,31.8); socket(cv,min(x,W-150),y,150*clamp(k,0,1.3),fade(t,31.75,T(35.0)+0.1,0.05,0.2))
def frame(t):
    """motion-blurred frame: sub-sample when the camera moves fast"""
    a=camera(t); b=camera(t+1/FPS)
    if a[0]=="globe" and b[0]=="globe": d=abs(math.log(b[3]/a[3]))*700+abs(b[1]-a[1])*a[3]*0.0175
    elif a[0]==b[0]=="map": d=math.hypot(b[1]-a[1],b[2]-a[2])*a[3]+abs(math.log(b[3]/a[3]))*700
    else: d=60
    n=int(min(8,1+d//10))
    shake=(0,0)
    if 13.15<t<13.5: k=(13.5-t)/0.35; shake=(18*k*math.sin(t*170),14*k*math.cos(t*130))
    if n==1:
        surf,view,sep=draw_frame(t,shake); acc=None
    else:
        acc=None
        for i in range(n):
            ts=t+((i+0.5)/n-0.5)*0.85/FPS
            s_,view,sep=draw_frame(ts,shake); arr=to_np(s_).astype(np.float32)
            acc=arr if acc is None else acc+arr
        arr=(acc/n).astype(np.uint8); arr[...,3]=255
        surf=skia.Surface(W,H); surf.getCanvas().drawImage(skia.Image.fromarray(arr,colorType=skia.kRGBA_8888_ColorType),0,0)
    # post / grade
    flick=1.0
    if 12.05<t<13.15: flick=0.82+0.18*(math.sin(t*61)>-0.2)*(0.9+0.1*math.sin(t*23))
    if 13.15<t<13.8: flick=0.55+0.45*clamp((t-13.4)/0.4)
    flash=0.75*clamp(1-(t-13.15)/0.18) if t>13.15 else 0
    post(surf,int(t*FPS),0.5,sep if False else (0.75*clamp((t-8.9)/0.6)*clamp((16.6-t)/0.7) if 8.9<t<16.6 else 0)*0+(0.7*clamp((t-10.15)/0.5)*clamp((16.6-t)/0.7) if 10.15<t<16.6 else 0),flick,flash)
    cv=surf.getCanvas()
    # badge (last scene)
    if t>T(35.0)-0.25:
        k=pop(t,T(35.0)-0.25); bw=0.24*W*clamp(k,0,1.25); bh=bw*BADGE.height()/BADGE.width()
        cx_,cy_=0.155*W,0.165*H
        cv.drawImageRect(BADGE,skia.Rect.MakeXYWH(cx_-bw/2,cy_-bh/2,bw,bh),SAMP,skia.Paint())
    txt,a,k=cap_at(t); caption(cv,txt,a,k)
    return surf
if __name__=="__main__":
    if sys.argv[1]=="still":
        for tt in sys.argv[2].split(","):
            Image.fromarray(to_np(frame(float(tt)))[...,:3]).save(sys.argv[3].replace("%",tt))
        sys.exit()
    f0,f1,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgba","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","medium","-crf","15","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
    for fi in range(f0,f1):
        p.stdin.write(to_np(frame(fi/FPS)).tobytes())
    p.stdin.close(); p.wait(); print("done",f0,f1,file=sys.stderr)
