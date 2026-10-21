"""Netherlands — Maeslant Barrier (FlipCut country series). 2D satellite map + geo3d 3D gates."""
import sys,math,json,numpy as np,skia
sys.path.insert(0,"/workspace/next6/eng_test/remake/geo3d")
from epkit import *
import fx
EP="/workspace/next6/eng_test/country/netherlands-maeslant"; A=f"{EP}/build/assets"
GJ=json.load(open(f"{A}/gates.json")); LON0,LAT0=GJ["origin"]; FR=G.Frame(LON0,LAT0)
M.set_layers([("world4",0,0,0),("europe6",260,600,0.04),("nl9",2100,4700,0.05),("ms_s2_13",22000,50000,0.04),("ms14_ng",60000,150000,0.04)])
TL=Timeline(EP,gaps={},default_gap=0.38,head=0.22,tail=0.40)
a,b=TL.a,TL.b; TOT=TL.total
GN,GS=GJ["gates"]["N"],GJ["gates"]["S"]
BC=np.array([(GN["P"][0]+GS["P"][0])/2-60,(GN["P"][1]+GS["P"][1])/2+40,4.0])   # barrier centre (between docks, slightly seaward)
def orb(t,dist,pitch,head,fov=40,tg=None): return orbit(BC if tg is None else tg,dist,pitch,head,fov)
def c0(t):  # hook / loop camera (t may be negative near the end)
    return orb(t,1500*(1-0.02*t),36+0.3*t,226-2.0*t)
MPP_SW=15.0                                       # 2D<->3D switch scale (m/px)
lonB,latB=FR.ll(BC[0],BC[1]); lonB=float(lonB); latB=float(latB)
V_SW=M.mview(lonB,latB,FR.k/MPP_SW)
V_EU=M.mview(5.0,52.15,3300)
V_ZH=M.mview(4.45,52.0,34000)
def td(t): return view_to_orbit(FR,V_SW,zg=2.0,fov=40)
class Ep(Scene):
    slug="netherlands-maeslant"; ep=EP; tl=TL
    music=dict(file="/workspace/next6/lib3/sneaky-business.mp3",start=55.0,db=-18,duck=-3)
    def __init__(s):
        super().__init__(); s.badge_t=b("L13")-0.55; s.TOT=TOT
        s.caps=TL.caps({"L02":["This is the Maeslant Barrier,","near Rotterdam."],"L03":["Each gate is 210 m wide."],
                        "L06":["If the water is forecast","over 3 meters,"],
                        "L08":["The gates swing out,","fill with water,","and sink to the bottom,"],
                        "L10":["They swing on ball joints","10 meters wide."],
                        "L12":["It first closed at full storm level","in December 2023,"],
                        "L13":["guarding 2 million people","in South Holland."]})
        s.flag=fx.flag_nl(); import pickle
        s.zh=fx.rings_path(pickle.load(open(f"{M.M3}/adm1_sel.pkl","rb"))["Zuid-Holland"]); s.zhL=M.path_len(s.zh)
        s.nl=M.BYISO["NLD"]; s.nlL=M.path_len(s.nl["path"]); s.nlb=M.main_ring_bounds(s.nl)
    # ------------------------------------------------------------ timing helpers
    def rs(s,t): return 0.0 if t>b("L12")+0.4 else 1.0                    # gates reset (reopened) off-screen during the 2D shot
    def swing(s,t): return eio(seg(t,a("L07")+0.25,a("L08")+1.9))*s.rs(t)     # 0 rest .. 1 closed
    def fill(s,t): return ease(seg(t,a("L08")+1.75,a("L08")+2.6))*s.rs(t)
    def sink(s,t): return eio(seg(t,a("L08")+2.55,b("L08")+0.1))*s.rs(t)
    def storm(s,t): return ease(seg(t,a("L06")-0.35,a("L06")+0.6))*(1-ease(seg(t,b("L12")-0.6,b("L12")+0.2)))
    def gates_on(s,t): return t<b("L12")+0.4 or t>b("L13")-1.0   # reset (reopened) during the 2D South-Holland shot
    # ------------------------------------------------------------ cameras
    def cam(s,t):
        t2a=3.35; t2b=4.35                                  # rise to top-down, switch to 2D
        if t<t2a: return c0(t)
        if t<t2b:
            k=eio(seg(t,t2a,t2b)); c=lerp_orbit(c0(t2a),td(t),k)
            return ("mix",c,("2d",V_SW),clamp((t-(t2b-0.12))/0.12))
        L3=a("L03")
        if t<L3+0.05:                                      # 2D: out to Europe, back in
            if t<5.25: return ("2d",M.lerpview(V_SW,V_EU,eio(seg(t,t2b,5.25))))
            if t<6.05: return ("2d",V_EU)
            k=eio(seg(t,6.05,L3-0.1)); v=M.lerpview(V_EU,V_SW,k)
            return ("mix",("2d",v),td(t),clamp((t-(L3-0.22))/0.14))
        # 3D from here
        cN=self_cN(t)
        if t<L3+0.85: return lerp_orbit(td(t),cN,eio(seg(t,L3,L3+0.85)))
        if t<a("L04"): return cN
        L4=a("L04")
        c4=lambda tt: orb(tt,760-14*(tt-L4),33,250+6*(tt-L4))
        if t<L4+0.45: return lerp_orbit(cN,c4(t),eio(seg(t,L4,L4+0.45)))
        L6=a("L06")
        c6=lambda tt: orb(tt,1250-20*(tt-L6),27,140+3*(tt-L6))
        if t<L6-0.4: return c4(t)
        if t<L6+0.5: return lerp_orbit(c4(t),c6(t),eio(seg(t,L6-0.4,L6+0.5)))
        L8=a("L08")
        c8=lambda tt: orb(tt,1050-10*(tt-L8),58,150+4*(tt-L8),tg=np.array([GJ["meet"][0]+60,GJ["meet"][1]+20,0]))
        if t<a("L07")+0.1: return c6(t)
        if t<L8: return lerp_orbit(c6(t),c8(t),eio(seg(t,a("L07")+0.1,L8)))
        L9=a("L09")
        if t<L9: return c8(t)
        if t<a("L10")-0.05: return orb(t,c8(t)[1]["dist"]*(1-0.12*eo(seg(t,L9,L9+1.2))),58,c8(t)[1]["head"],tg=c8(t)[1]["tgt"])
        L10=a("L10"); PJ=np.array([GN["P"][0],GN["P"][1],9.0])
        cj=lambda tt: orbit(PJ,85-6*(tt-L10),17,215+9*(tt-L10),fov=40)
        if t<a("L12")-0.1: return cj(t)
        L12=a("L12")
        c12=lambda tt: orb(tt,900-25*(tt-L12),19,112+4*(tt-L12),tg=np.array([GJ["meet"][0]+20,GJ["meet"][1],0]))
        if t<L12+0.5: return lerp_orbit(cj(t),c12(t),eio(seg(t,L12-0.1,L12+0.5)))
        t3a=b("L12")-1.05; t3b=b("L12")-0.05
        if t<t3a: return c12(t)
        if t<t3b:
            k=eio(seg(t,t3a,t3b)); c=lerp_orbit(c12(t3a),td(t),k)
            return ("mix",c,("2d",V_SW),clamp((t-(t3b-0.12))/0.12))
        t4=t3b+0.95; t5=TOT-0.95; t6=TOT-0.68
        if t<t4: return ("2d",M.lerpview(V_SW,V_ZH,eio(seg(t,t3b,t4))))
        if t<t5: return ("2d",V_ZH)
        if t<t6:
            v=M.lerpview(V_ZH,V_SW,eio(seg(t,t5-0.0,t6)))
            return ("mix",("2d",v),td(t),clamp((t-(t6-0.12))/0.12))
        return lerp_orbit(td(t),c0(t-TOT),eo(seg(t,t6,TOT+0.02)))
    # ------------------------------------------------------------ 3D scene
    def setup3d(s,e):
        e.sun=np.array([-0.80,-0.32,0.50]); e.sun/=np.linalg.norm(e.sun)
        e.fogd=28000.0; s.lowfar=e.add_terrain(FR,"nl9",flat=0.0,zoff=-1.5,grid=129,relief=0.0,priority=0)
        t14=e.add_terrain(FR,"ms14",demname="ms_dem12",grid=321,relief=0.12,priority=1,tex_img=np.load(f"{A}/ms14_ng.npy"),feather=0.03)
        t17=e.add_terrain(FR,"ms17",demname="ms_dem12",grid=257,relief=0.25,priority=2,tex_img=np.load(f"{A}/ms17_ng.npy"),feather=0.05)
        e.punch(t14,t17,0.06)
        wt=np.load(f"{A}/water17.npy"); s.water=e.add_terrain(FR,"ms17",flat=0.6,grid=129,relief=0.0,priority=3,tex_img=wt); s.water["shadow"]=False
        s.g={}
        for k,g in (("N",GN),("S",GS)):
            P=np.array(g["P"]); zb=max(0.5,e.height(*P)); R=g["R"]; a0,a1=sorted([g["aA"],g["aB"]])
            if a1-a0>math.pi: a0,a1=a1,a0+2*math.pi
            parts=[]; n=28
            # curved wall: arc about the joint, 22 m high, 15 m deep
            for i in range(n):
                t0=a0+(a1-a0)*i/n; t1=a0+(a1-a0)*(i+1)/n
                for (r_,sg) in ((R,1),(R-15,-1)):
                    q0=P+r_*np.array([math.cos(t0),math.sin(t0)]); q1=P+r_*np.array([math.cos(t1),math.sin(t1)])
                    nn=[sg*math.cos((t0+t1)/2),sg*math.sin((t0+t1)/2),0]
                    tri=[(q0[0],q0[1],zb),(q1[0],q1[1],zb),(q1[0],q1[1],zb+22),(q0[0],q0[1],zb),(q1[0],q1[1],zb+22),(q0[0],q0[1],zb+22)]
                    parts.append((np.array(tri,np.float32),np.array([nn]*6,np.float32)))
                o0=P+R*np.array([math.cos(t0),math.sin(t0)]); o1=P+R*np.array([math.cos(t1),math.sin(t1)])
                i0=P+(R-15)*np.array([math.cos(t0),math.sin(t0)]); i1=P+(R-15)*np.array([math.cos(t1),math.sin(t1)])
                top=[(o0[0],o0[1],zb+22),(o1[0],o1[1],zb+22),(i1[0],i1[1],zb+22),(o0[0],o0[1],zb+22),(i1[0],i1[1],zb+22),(i0[0],i0[1],zb+22)]
                parts.append((np.array(top,np.float32),np.array([[0,0,1]]*6,np.float32)))
            for an in (a0,a1):
                d=np.array([math.cos(an),math.sin(an)]); nd=np.array([-d[1],d[0]])
                parts.append(G.prism([tuple(P+(R-15)*d-nd*1),tuple(P+R*d-nd*1),tuple(P+R*d+nd*1),tuple(P+(R-15)*d+nd*1)],zb,zb+22))
            wall=G.merge(*parts)
            # truss arms (two chords each) + lattice
            J=np.array([P[0],P[1],zb+9]); tr=[]
            for an in (a0,a1):
                d=np.array([math.cos(an),math.sin(an)])
                for zz,rr in ((zb+4,2.6),(zb+19,2.0)):
                    E=np.array([*(P+(R-15)*d),zz]); tr.append(G.tube([J,E],rr,10))
                for f in np.linspace(0.12,0.92,7):
                    lo=J+(np.array([*(P+(R-15)*d),zb+4])-J)*f; hi=J+(np.array([*(P+(R-15)*d),zb+19])-J)*(f+0.06)
                    tr.append(G.tube([lo,hi],0.9,8))
            mids=[a0+(a1-a0)*q for q in (0.25,0.5,0.75)]
            for an in mids:
                d=np.array([math.cos(an),math.sin(an)]); tr.append(G.tube([J,np.array([*(P+(R-15)*d),zb+12])],1.4,8))
            for f in (0.35,0.6,0.85):
                pA=J+(np.array([*(P+(R-15)*np.array([math.cos(a0),math.sin(a0)])),zb+12])-J)*f
                pB=J+(np.array([*(P+(R-15)*np.array([math.cos(a1),math.sin(a1)])),zb+12])-J)*f
                tr.append(G.tube([pA,pB],1.0,8))
            truss=G.merge(*tr)
            mw=e.add(*wall,color=(0.86,0.87,0.86,1),spec=0.25); mt=e.add(*truss,color=(0.95,0.95,0.93,1),spec=0.5)
            mj=e.add(*G.sphere(J[0],J[1],J[2],5.0,20),color=(0.75,0.77,0.8,1),spec=0.8)
            base=e.add(*G.box(P[0]-9,P[1]-9,zb-2,P[0]+9,P[1]+9,zb+4),color=(0.55,0.55,0.53,1))
            s.g[k]=dict(P=P,zb=zb,R=R,a0=a0,a1=a1,wall=mw,truss=mt,joint=mj,J=J,rot=g["rot_close"])
        s.rng=np.random.default_rng(7)
    def gate_M(s,g,t):
        th=g["rot"]*s.swing(t); J=g["J"]; ac=(g["a0"]+g["a1"])/2
        phi=math.atan2(13.0*s.sink(t),g["R"]-8)          # sinking = tilt about the ball joint (wall end goes down ~13 m)
        u=np.array([-math.sin(ac),math.cos(ac),0.0]); K=np.array([[0,-u[2],u[1]],[u[2],0,-u[0]],[-u[1],u[0],0]])
        Rt=np.eye(4,dtype=np.float32); Rt[:3,:3]=np.eye(3)+math.sin(-phi)*K+(1-math.cos(-phi))*K@K
        return G.T(*J)@G.Rz(th)@Rt@G.T(*(-J))
    def update3d(s,e,t):
        e.time=t; st=s.storm(t)
        e.sky_top=tuple(np.array([0.30,0.47,0.80])*(1-st)+np.array([0.16,0.18,0.22])*st)
        e.sky_hor=tuple(np.array([0.96,0.82,0.64])*(1-st)+np.array([0.40,0.42,0.45])*st)
        e.fogc=tuple(np.array([0.90,0.80,0.68])*(1-st)+np.array([0.40,0.42,0.46])*st); e.fogd=28000*(1-st)+5500*st
        e.bright=1.0-0.38*st; e.grade=tuple(np.array([1.04,1.0,0.94])*(1-st)+np.array([0.86,0.93,1.02])*st)
        # water: rises + waves in the storm
        s.water["offset"]=2.2*st; s.water["wave"]=0.08+0.5*st;
        c=s.cam(t)
        if c[0]=="mix": c=c[1] if c[1][0]=="3d" else c[2]
        dd=c[1]["dist"] if c[0]=="3d" else 2000; e.fogd=max(e.fogd,dd*(2.6+5*clamp((dd-3000)/20000)))
        s.water["tint"]=tuple(np.array([1,1,1])*(1-st)+np.array([0.75,0.85,0.95])*st)
        lit=0.0
        if 0<t<3.3: lit=0.45*fade(t,1.0,3.3,0.3,0.5)*(0.6+0.4*math.sin(t*7))
        L4=a("L04"); sweep=seg(t,L4+1.1,L4+2.4)
        on=s.gates_on(t)
        for k,g in s.g.items():
            Mm=s.gate_M(g,t)
            for m in (g["wall"],g["truss"]): m.model=Mm; m.visible=on
            gl=lit+0.6*math.sin(math.pi*sweep)*(1 if sweep>0 else 0)
            g["truss"].emis=(0.9*gl,0.65*gl,0.15*gl)
            f=s.fill(t)
            g["wall"].color=[0.86-0.55*f,0.87-0.35*f,0.86+0.1*f,1]; g["wall"].emis=(0.0,0.12*f*(1-s.sink(t)),0.35*f*(1-s.sink(t)))
            jg=fade(t,a("L10")+0.3,b("L10")+0.5,0.3,0.4); g["joint"].emis=(0.30*jg,0.22*jg,0.05*jg) if k=="N" else (0,0,0)
        # particles: rain (storm), splash (sink), spray (2023 storm)
        pts=[];cols=[]
        if st>0.02:
            c=s.cam(t); tg=c[1]["tgt"] if c[0]=="3d" else BC
            n=int(1100*st); rg=np.random.default_rng(int(t*30)%5)
            p=rg.random((n,3)); P=np.c_[tg[0]+(p[:,0]-0.5)*1600,tg[1]+(p[:,1]-0.5)*1600,((p[:,2]*400-t*260)%400)]
            pts.append(P); cols.append(np.tile([0.75,0.8,0.9,0.22*st],(n,1)))
        sk=s.sink(t)
        if 0<sk<1 or seg(t,a("L08")+2.55,b("L08")+0.6)<1 and t>a("L08")+2.55:
            u=seg(t,a("L08")+2.55,b("L08")+0.6)
            for k,g in s.g.items():
                Mm=s.gate_M(g,t); ang=np.linspace(g["a0"],g["a1"],60)
                base=np.c_[g["P"][0]+g["R"]*np.cos(ang),g["P"][1]+g["R"]*np.sin(ang),np.zeros(60),np.ones(60)]@Mm.T
                rg=np.random.default_rng(3)
                for j in range(6):
                    ph=(u*2+j/6)%1; P=base[:,:3].copy(); P[:,0]+=rg.normal(0,6,60); P[:,1]+=rg.normal(0,6,60); P[:,2]=2+30*ph*(1-ph)*4*(1-u)
                    pts.append(P); cols.append(np.tile([0.92,0.96,1.0,0.7*(1-ph)*(1-u*0.6)],(60,1)))
        L12=a("L12")
        if L12<t<b("L12")-0.6:
            for k,g in s.g.items():
                Mm=s.gate_M(g,t); ang=np.linspace(g["a0"],g["a1"],40)
                base=np.c_[g["P"][0]+(g["R"]+3)*np.cos(ang),g["P"][1]+(g["R"]+3)*np.sin(ang),np.zeros(40),np.ones(40)]@Mm.T
                for j in range(5):
                    ph=((t-L12)*0.9+j/5+(0.5 if k=="S" else 0))%1; P=base[:,:3].copy(); P[:,2]=3+26*math.sin(math.pi*ph)
                    out=(np.c_[np.cos(ang),np.sin(ang)]@G.Rz(g["rot"])[:2,:2].T)*ph*25; P[:,:2]+=out
                    pts.append(P); cols.append(np.tile([0.95,0.97,1.0,0.8*(1-ph)],(40,1)))
        if pts: e.set_points(np.vstack(pts),np.vstack(cols))
        else: e.set_points(np.zeros((1,3)),np.zeros((1,4)))
    def draw3d(s,cv,e,t):
        # hook: question rings over both joints; NORTH SEA label
        for k,g in s.g.items():
            q=e.project(g["J"]+np.array([0,0,30]))
            if q and t<3.4: 
                u=seg(t,1.15,3.3)
                if u>0: M.ring(cv,q[0],q[1],(u*1.6)%1.0,maxr=170,width=8)
                fx.num_label(cv,"?",q[0],q[1]-40,150,seg(t,1.2,1.7)*fade(t,1.2,3.35,0.1,0.3))
            if t>TOT-0.3 and q: pass
        qs=e.project(np.array([BC[0]-2600,BC[1]+1500,0]))
        if qs: M.label(cv,"NORTH SEA",qs[0],qs[1],54,fade(t,2.15,3.45,0.2,0.3),0.9+0.1*spring(t-2.15),glowcol=skia.Color(120,190,255))
        # 210 m dimension along north wall outer chord (+22 m height bar)
        L3=a("L03")
        if L3+0.4<t<a("L04")+0.2:
            g=s.g["N"]; Mm=s.gate_M(g,t); P=g["P"]
            def W_(an,z): v=np.array([P[0]+(g["R"]+8)*math.cos(an),P[1]+(g["R"]+8)*math.sin(an),z,1.0])@Mm.T; return v[:3]
            p0=e.project(W_(g["a0"],g["zb"]+30)); p1=e.project(W_(g["a1"],g["zb"]+30))
            al=clamp((a("L04")+0.2-t)/0.25)
            fx.dim_line(cv,p0,p1,"210 m",seg(t,L3+0.45,L3+1.35),a=al)
            pb=e.project(W_(g["a1"],g["zb"])); pt_=e.project(W_(g["a1"],g["zb"]+22))
            if pb and pt_:
                k=seg(t,L3+1.45,L3+2.1)
                if k>0:
                    top=(pb[0]+(pt_[0]-pb[0])*ease(k),pb[1]+(pt_[1]-pb[1])*ease(k))
                    fx.glowline(cv,[(pb[0]+40,pb[1]),(top[0]+40,top[1])],1,fx.BLUE,6,al)
                    fx.num_label(cv,"22 m",top[0]+130,top[1]+10,52,seg(t,L3+1.8,L3+2.4),glow=fx.BLUE,a=al)
        # ball joint 10 m
        L10=a("L10")
        if L10+0.3<t<a("L12")-0.1:
            g=s.g["N"]; J=g["J"]; MV=e.last[0]
            c=s.cam(t); eye,_=cam_eye(c[1]); fwd=(c[1]["tgt"]-eye); rgt=np.cross(fwd,[0,0,1]); rgt/=np.linalg.norm(rgt)
            p0=e.project(J-rgt*5+np.array([0,0,7.5])); p1=e.project(J+rgt*5+np.array([0,0,7.5]))
            al=clamp((a("L12")-0.1-t)/0.2)
            fx.dim_line(cv,p0,p1,"10 m",seg(t,L10+0.9,L10+1.7),size=64,a=al)
            pc=e.project(J+np.array([0,0,-2]))
            if pc: fx.num_label(cv,"680 t",pc[0],pc[1]+160-60*eo(seg(t,b("L10")-0.55,b("L10")-0.25)),64,seg(t,b("L10")-0.55,b("L10")-0.2),glow=fx.RED,a=al)
    # ------------------------------------------------------------ 2D overlays
    def draw2d(s,cv,view,t):
        if t<a("L03"):
            k=seg(t,4.0,4.5)*fade(t,3.9,5.05,0.1,0.25)
            x,y=M.to_screen(view,lonB,latB); fx.pill(cv,float(x),float(y)-140,"MAESLANT BARRIER",k,size=44)
            # Netherlands outline + flag flash
            gk=seg(t,4.75,5.55); fa=fade(t,5.05,6.1,0.2,0.35)
            M.flag_fill(cv,view,s.nl["path"],s.flag,s.nlb,0.55*fade(t,5.15,5.95,0.15,0.35),wave=1.0,t=t)
            M.glow_border(cv,view,s.nl["path"],gk,alpha=fade(t,4.75,6.35,0.1,0.3),plen=s.nlL)
            x,y=M.to_screen(view,6.3,53.25); M.label(cv,"NETHERLANDS",float(x),float(y),50,fade(t,5.3,6.2,0.15,0.3),0.9+0.1*spring(t-5.3))
            x,y=M.to_screen(view,4.48,51.92); u=seg(t,5.55,5.95)
            if u>0: M.pin(cv,float(x),float(y),clamp(spring(t-5.55),0,1.2)*0.9*fade(t,5.55,6.6,0.05,0.3)); M.label(cv,"ROTTERDAM",float(x)-150,float(y)+60,44,fade(t,5.65,6.6,0.15,0.3),1)
        else:
            t3=b("L12")-0.05
            gk=seg(t,t3+0.7,t3+1.6); al=fade(t,t3+0.6,TOT-0.75,0.15,0.25)
            M.fill_country(cv,view,s.zh,(255,211,77),0.22*al); M.glow_border(cv,view,s.zh,gk,alpha=al,plen=s.zhL)
            x,y=M.to_screen(view,4.55,52.03)
            n=int(2_000_000*eo(seg(t,a("L13")+0.15,a("L13")+1.3)))
            if seg(t,a("L13"),a("L13")+0.2)>0: fx.num_label(cv,f"{n:,}",float(x),float(y),86,seg(t,a("L13")+0.05,a("L13")+0.4),a=al)
            x,y=M.to_screen(view,4.30,52.22); M.label(cv,"SOUTH HOLLAND",float(x),float(y),42,al*seg(t,t3+1.1,t3+1.5),1)
            x,y=M.to_screen(view,lonB,latB); M.pin(cv,float(x),float(y),0.7*al*clamp(spring(t-t3-0.9),0,1.2))
    # ------------------------------------------------------------ screen overlays
    def screen(s,cv,t):
        L4=a("L04")
        fx.star(cv,W/2,0.33*H,120,seg(t,L4+0.2,L4+0.65)*fade(t,L4+0.2,b("L04")+0.1,0.05,0.3),rot=10*math.sin(t*3))
        if L4+0.2<t<b("L04"): M.label(cv,"XXL",W/2,0.33*H+30,76,fade(t,L4+0.3,b("L04")+0.1,0.1,0.3),1,col=skia.Color(40,30,10),tf=M.TF_NUM,shadow=False)
        fx.stamp_ring(cv,W/2,0.33*H,170,seg(t,L4+0.22,L4+0.8))
        # gauge (storm)
        L6=a("L06"); ga=fade(t,L6+0.1,b("L07")+0.2,0.25,0.35)
        lvl=0.15+0.75*eio(seg(t,L6+0.3,b("L06")-0.1))
        fx.gauge(cv,0.14*W,0.22*H,0.50*H,lvl,0.75,"3 m",ga)
        if ga>0: M.label(cv,"NAP",0.14*W,0.53*H,36,ga,1)
        # automatic gear
        L7=a("L07"); k=seg(t,L7-0.05,L7+0.35)*fade(t,L7-0.05,a("L08")+0.4,0.05,0.35)
        fx.nohand_auto(cv,W/2,0.30*H,95,k,t*140)
        if k>0: fx.pill(cv,W/2,0.30*H+175,"AUTO",k,size=46,accent=fx.BLUE)
        # clock < 2 h
        L9=a("L09"); k=fade(t,L9-0.15,a("L10")+0.05,0.15,0.3)
        if k>0:
            s_=clamp(spring(t-L9+0.15),0,1.2); cv.save(); cv.translate(W/2,0.30*H); cv.scale(s_,s_); fx.clock(cv,0,0,120,2*eio(seg(t,L9,b("L09"))),k); cv.restore()
            fx.num_label(cv,"< 2 h",W/2,0.30*H+215,78,seg(t,L9+0.05,L9+0.4),glow=fx.BLUE,a=k)
        # calendar
        L12=a("L12"); k=seg(t,L12+1.55,L12+2.0)*fade(t,L12+1.5,b("L12")-0.45,0.05,0.3)
        fx.card(cv,W/2,0.30*H,"DEC","21","2023",k)
    def postfx(s,t):
        fl=0.0
        L4=a("L04"); fl+=0.55*clamp(1-(t-L4-0.15)/0.2) if t>L4+0.15 else 0
        L12=a("L12"); lt=L12+2.75
        if t>lt: fl+=0.8*clamp(1-(t-lt)/0.12)+0.4*clamp(1-abs(t-lt-0.22)/0.06)
        return dict(vign=0.5,bright=1.0,flash=fl)
    def blur(s,t):
        L4=a("L04")
        if L4-0.02<t<L4+0.5: return 5
        if 4.3<t<5.3 or 6.0<t<a("L03")-0.2: return 5
        if b("L12")<t<b("L12")+1.0 or TOT-0.95<t<TOT-0.7: return 5
        if a("L10")-0.15<t<a("L10")+0.1 or a("L12")-0.1<t<a("L12")+0.5: return 3
        return 1
    def shake(s,t):
        k=clamp(1-(t-(b("L10")-0.25))/0.25) if t>b("L10")-0.25 else 0
        return (14*k*math.sin(t*90),10*k*math.cos(t*77)) if k>0 else (0,0)
    def sfx(s):
        E=[]; P_=lambda at,n,db: E.append([round(at,3),n,db])
        P_(0.0,"rumble",-30); P_(1.15,"popb",-29); P_(1.6,"tick",-33); P_(2.15,"popb",-30)
        P_(3.35,"whooshL",-29); P_(4.05,"popb",-28); P_(4.4,"zoom",-29); P_(4.8,"sweep",-36); P_(5.2,"popb",-28); P_(5.6,"thud",-26); P_(5.7,"popb",-30)
        P_(6.05,"whoosh",-31); P_(a("L03")-0.1,"whooshL",-31)
        L3=a("L03"); P_(L3+0.45,"sweep",-35); P_(L3+1.3,"popb",-27); P_(L3+1.5,"tick",-33); P_(L3+2.0,"popb",-29)
        L4=a("L04"); P_(L4-0.02,"whoosh",-27); P_(L4+0.2,"stamp",-25); P_(L4+0.3,"spk",-30); P_(L4+1.1,"sweep",-36); P_(L4+2.2,"spk",-33)
        L6=a("L06"); P_(L6-0.35,"rumble",-26); P_(L6+0.3,"sweep",-37)
        for tt in np.linspace(L6+0.4,b("L06")-0.2,9): P_(tt,"tick",-36)
        P_(b("L06")-0.15,"boop",-25)
        L7=a("L07"); P_(L7,"clank",-27); P_(L7+0.35,"popb",-29)
        L8=a("L08"); P_(L8+0.05,"whooshL",-33); P_(L8+0.9,"rumble",-30); P_(L8+1.8,"splash",-30); P_(L8+2.6,"thud",-24); P_(L8+2.7,"splash",-27)
        L9=a("L09"); P_(L9-0.1,"popb",-28)
        for tt in np.linspace(L9,b("L09"),6): P_(tt,"tick",-33)
        L10=a("L10"); P_(L10-0.12,"whoosh",-29); P_(L10+0.9,"sweep",-36); P_(L10+1.6,"popb",-28); P_(b("L10")-0.3,"thud",-24); P_(b("L10")-0.25,"clank",-30)
        L12=a("L12"); P_(L12-0.1,"whooshL",-31); P_(L12+0.4,"splash",-30); P_(L12+1.55,"popb",-27); P_(L12+2.75,"zap",-30); P_(L12+2.8,"rumble",-25); P_(L12+3.4,"splash",-29)
        t3=b("L12")-0.05; P_(t3-0.9,"whooshL",-31); P_(t3+0.7,"sweep",-36)
        for tt in np.linspace(a("L13")+0.15,a("L13")+1.3,10): P_(tt,"tick",-35)
        P_(a("L13")+1.35,"popb",-27); P_(s.badge_t,"popb",-27); P_(s.badge_t+0.05,"spk",-31); P_(TOT-0.95,"zoom",-30)
        return E
def self_cN(t):
    g=GN; P=np.array(g["P"]); ac=g["aC"]; tg=np.array([P[0]+(g["R"]-30)*math.cos(ac),P[1]+(g["R"]-30)*math.sin(ac),12])
    hd=90-math.degrees(ac+math.pi)+18; L3=a("L03")
    return orbit(tg,430-18*(t-L3),17,hd+5*(t-L3),40)
if __name__=="__main__":
    Ep().main(sys.argv)
