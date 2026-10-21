"""Tokyo — G-Cans surge tank (Kasukabe). GSI aerial + DEM terrain in geo3d, cutaway pit, x-ray tunnel."""
import sys,math,json,pickle,numpy as np,skia
sys.path.insert(0,"/workspace/next6/eng_test/remake/geo3d")
from epkit import *
import fx
EP="/workspace/next6/eng_test/country/tokyo-gcans"
j17=json.load(open(f"{M.M3}/gc17.json"))
def px2ll(j,px,py):
    mx=j["x0"]+(px+0.5)/j["w"]*(j["x1"]-j["x0"]); my=j["ytop"]-(py+0.5)/j["h"]*(j["ytop"]-j["ybot"])
    return math.degrees(mx), math.degrees(2*math.atan(math.exp(my))-math.pi/2)
LON0,LAT0=px2ll(j17,1190,965); FR=G.Frame(LON0,LAT0)          # football ground on the tank roof (GSI aerial)
def P_(px,py): x,y=FR.xy(*px2ll(j17,px,py)); return np.array([float(x),float(y)])
S1=P_(1080,1062); PUMPB=P_(1250,820); RIVER=P_(1560,800)          # shaft No.1 top ring, pump-station building, Edogawa bank
TH=math.radians(57.0); U=np.array([math.cos(TH),math.sin(TH)]); V=np.array([math.sin(TH),-math.cos(TH)])   # tank long axis (bearing 33 deg)
def uv(u,v): return U*u+V*v
M.set_layers([("world4",0,0,0),("asia6",260,600,0.04),("kanto9",2100,4700,0.05),("gc_s2_12",17000,38000,0.05),("gc14",60000,150000,0.04)])
TL=Timeline(EP,gaps={},default_gap=0.15,head=0.20,tail=0.35)
a,b=TL.a,TL.b; TOT=TL.total
MPP_SW=15.0; V_SW=M.mview(LON0,LAT0,FR.k/MPP_SW)
V_JP=M.mview(138.6,36.4,2500); V_KT=M.mview(139.72,35.82,26000)
F=S1+np.array([-1500.0,-420.0])     # far shaft (schematic: real shafts are farther west along Route 16)
def c0(t): return orbit((0,0,ZG),560*(1-0.018*t),43+0.25*t,205-2.4*t,40)
def _zg():
    dj=json.load(open(f"{M.M3}/gc_dem12c.json")); D=np.load(f"{M.M3}/gc_dem12c.npy")
    u=(math.radians(LON0)-dj["x0"])/(dj["x1"]-dj["x0"])*D.shape[1]; v=(dj["ytop"]-FR.my0)/(dj["ytop"]-dj["ybot"])*D.shape[0]
    return float(max(D[int(v),int(u)],0))
ZG=_zg()
def td(t): return view_to_orbit(FR,V_SW,zg=ZG,fov=40)
def tank_c(t,dist,pitch,head,du=0,dz=-12): return orbit((*uv(du,0),ZG+dz),dist,pitch,head,40)
class Ep(Scene):
    slug="tokyo-gcans"; ep=EP; tl=TL
    music=dict(file="/workspace/next6/eng_test/b1/build/bgm.wav",start=0,db=-18,duck=-3)
    def __init__(s):
        super().__init__(); s.badge_t=b("L13")-1.2
        s.caps=TL.caps({"L02":["Just north of Tokyo,","in Kasukabe,"],
            "L03":["there's a concrete tank,","22 m underground."],"L04":["177 meters long."],
            "L05":["59 pillars,","about 500 tons each,","keep it from floating up."],
            "L07":["It's the end of a flood tunnel,","50 m below the ground."],
            "L08":["When rivers overflow,","water drops down giant shafts,"],
            "L09":["races through the tunnel,","and lands here."],"L10":["Four pumps push it","into the Edogawa River:"],
            "L11":["200 m³ a second."],"L12":["That's a school pool,","every single second."],
            "L13":["And up on the roof?","People just play football."]})
        adm=pickle.load(open(f"{M.M3}/adm1_sel.pkl","rb")); s.tokyo=fx.rings_path([r for r in adm["Tokyo"] if r[:,1].min()>35.3]); s.tkL=M.path_len(s.tokyo)
        s.jp=M.BYISO["JPN"]; s.jpb=M.main_ring_bounds(s.jp); s.jflag=M.japan_flag()
    # -------------------------------------------------------- phases
    def cutk(s,t):   # pit open amount
        return ease(seg(t,a("L03")+0.55,a("L03")+1.25))*(1-ease(seg(t,a("L12")-0.25,a("L12")+0.35)))
    def xray(s,t):
        k1=ease(seg(t,a("L07")-0.05,a("L07")+0.6))*(1-ease(seg(t,a("L09")+1.0,a("L09")+1.5)))
        k2=ease(seg(t,a("L10")-0.1,a("L10")+0.4))*(1-ease(seg(t,a("L12")-0.2,a("L12")+0.3)))
        return max(k1,k2)
    def tankfill(s,t):
        f=eio(seg(t,a("L09")+1.1,b("L09")+0.4))
        return f*(1-0.75*eio(seg(t,a("L10")+1.0,b("L11")))) * (1-ease(seg(t,a("L13")-0.3,a("L13")+0.3)))
    # -------------------------------------------------------- cameras
    def cam(s,t):
        t1=1.95; t2=2.55
        if t<t1: return c0(t)
        if t<t2:
            c=lerp_orbit(c0(t1),td(t),eio(seg(t,t1,t2))); return ("mix",c,("2d",V_SW),clamp((t-(t2-0.1))/0.1))
        tA=2.95; tA2=3.3; tB=3.7; tC=4.0; tD=a("L03")+0.2
        if t<tA: return ("2d",M.lerpview(V_SW,V_JP,eio(seg(t,t2,tA))))
        if t<tA2: return ("2d",V_JP)
        if t<tB: return ("2d",M.lerpview(V_JP,V_KT,eio(seg(t,tA2,tB))))
        if t<tC: return ("2d",V_KT)
        if t<tD:
            v=M.lerpview(V_KT,V_SW,eio(seg(t,tC,tD))); return ("mix",("2d",v),td(t),clamp((t-(tD-0.12))/0.12))
        L3=a("L03")
        c3=lambda tt: tank_c(tt,420-12*(tt-L3),44,213+3*(tt-L3),dz=-8)
        if t<L3+1.0: return lerp_orbit(td(t),c3(t),eio(seg(t,tD,L3+1.0)))
        if t<a("L04"): return c3(t)
        L4=a("L04"); c4=lambda tt: tank_c(tt,380,40,236+9*(tt-L4),dz=-10)
        if t<L4+0.5: return lerp_orbit(c3(t),c4(t),eio(seg(t,L4,L4+0.5)))
        if t<a("L05")-0.1: return c4(t)
        L5=a("L05"); c5=lambda tt: tank_c(tt,215-6*(tt-L5),33,262+5*(tt-L5),du=-25,dz=-15)
        if t<L5+0.5: return lerp_orbit(c4(t),c5(t),eio(seg(t,L5-0.1,L5+0.5)))
        L7=a("L07"); mid=(F+S1)/2
        c7=lambda tt: orbit((mid[0]+80,mid[1]+60,ZG-40),1650-30*(tt-L7),30,345+2*(tt-L7),40)
        if t<L7-0.05: return c5(t)
        if t<L7+0.9: return lerp_orbit(c5(t),c7(t),eio(seg(t,L7-0.05,L7+0.9)))
        L8=a("L08"); c8=lambda tt: orbit((F[0],F[1],ZG-18),400-12*(tt-L8),20,20+4*(tt-L8),40)
        if t<L8-0.05: return c7(t)
        if t<L8+0.6: return lerp_orbit(c7(t),c8(t),eio(seg(t,L8-0.05,L8+0.6)))
        L9=a("L09")
        if t<L9: return c8(t)
        def c9(tt):
            k=eio(seg(tt,L9,L9+1.25)); p=F+(S1-F)*k
            return orbit((p[0],p[1],ZG-45),420-120*k,22+8*k,72+30*k,40)
        if t<L9+1.25: return c9(t)
        c9b=lambda tt: tank_c(tt,330-6*(tt-L9),36,250+4*(tt-L9),dz=-12)
        if t<L9+1.8: return lerp_orbit(c9(L9+1.25),c9b(t),eio(seg(t,L9+1.25,L9+1.8)))
        L10=a("L10"); pc=uv(143,-26); dv=RIVER-pc; hd=math.degrees(math.atan2(dv[0],dv[1]))
        c10=lambda tt: orbit((pc[0]+dv[0]*0.35,pc[1]+dv[1]*0.35,ZG-8),420-8*(tt-L10),30,hd+20+3*(tt-L10),40)
        if t<L10-0.1: return c9b(t)
        if t<L10+0.5: return lerp_orbit(c9b(t),c10(t),eio(seg(t,L10-0.1,L10+0.5)))
        if t<a("L12")-0.15: return c10(t)
        L12=a("L12"); pool=s.pool_c()
        c12=lambda tt: orbit((pool[0],pool[1],ZG+s.PZ),110-4*(tt-L12),30,30+5*(tt-L12),40)
        if t<L12+0.45: return lerp_orbit(c10(t),c12(t),eio(seg(t,L12-0.15,L12+0.45)))
        L13=a("L13")
        if t<L13: return c12(t)
        if t<L13+1.1: return lerp_orbit(c12(t),c0(t-TOT),eio(seg(t,L13,L13+1.1)))
        return c0(t-TOT)
    def pool_c(s): return uv(0,0)
    PZ=24.0                                         # pool hovers above the pitch as an infographic object
    # -------------------------------------------------------- 3D
    def setup3d(s,e):
        e.sun=np.array([0.45,-0.62,0.64]); e.sun/=np.linalg.norm(e.sun)
        e.sky_top=(0.30,0.52,0.86); e.sky_hor=(0.80,0.87,0.95); e.fogc=(0.78,0.84,0.92)
        e.add_terrain(FR,"kanto9",flat=0.0,zoff=-1.0,grid=129,relief=0.0,priority=0)
        t14=e.add_terrain(FR,"gc14",demname="gc_dem12c",grid=321,relief=0.15,priority=1,feather=0.03)
        t17=e.add_terrain(FR,"gc17",demname="gc_dem12c",grid=257,relief=0.25,priority=2,feather=0.06,zoff=0.15)
        e.punch(t14,t17,0.07)
        s.ROT=G.Rz(TH)
        def mk(P,N,**k): m=e.add(P,N,**k); m.base=s.ROT.copy(); m.model=s.ROT.copy(); return m
        z=ZG
        s.floor=mk(*G.box(-90.5,-41,z-24,90.5,41,z-22),color=(0.62,0.62,0.60,1))
        s.walls=mk(*G.merge(G.box(-90.5,-41,z-22,90.5,-39,z-4),G.box(-90.5,39,z-22,90.5,41,z-4),G.box(-90.5,-39,z-22,-88.5,39,z-4),G.box(88.5,-39,z-22,90.5,39,z-4)),color=(0.70,0.70,0.68,1),spec=0.1)
        s.wire=mk(*G.merge(*[G.tube(p,0.5,6) for p in self_edges(z)]),color=(1,1,1,1),emis=(0.6,0.9,1.0),unlit=True,shadow=False)
        # 59 pillars, 7 x 2 x 18 m: 5 rows x 12 (last row 11) — layout schematic
        s.rows=[]
        for r in range(5):
            vv=-31.2+r*15.6; ps=[]
            for c in range(12 if r<4 else 11):
                uu=-81+c*14.75+(7.4 if r==4 else 0)
                ps.append(G.box(uu-3.5,vv-1,0,uu+3.5,vv+1,18))
            m=mk(*G.merge(*ps),color=(0.80,0.80,0.78,1),spec=0.15); m.zrow=r; s.rows.append(m)
        s.water=mk(*G.box(-88.5,-39,0,88.5,39,1),color=(0.25,0.55,0.95,0.62),emis=(0.03,0.12,0.3),spec=0.9)
        s.roof=mk(*G.box(-90.5,-41,z-4,90.5,41,z-2.2),color=(0.6,0.6,0.58,1))
        # pit (soil walls) — scaled with the cut
        s.pit=mk(*G.box(-1,-1,z-32,1,1,z+0.3,faces="xXyYz"),color=(0.5,0.4,0.3,1),soil=1.0,shadow=False)
        # underground network (schematic) at -50 m
        s.tun_path=[np.array([F[0],F[1],z-50]),np.array([(F[0]+S1[0])/2,(F[1]+S1[1])/2-40,z-50]),np.array([S1[0],S1[1],z-50])]
        s.tunnel=[]
        pts=np.vstack([np.linspace(s.tun_path[i],s.tun_path[i+1],12,endpoint=False) for i in range(2)]+[s.tun_path[-1][None]])
        s.tun_pts=pts
        for i in range(len(pts)-1):
            m=e.add(*G.tube([pts[i],pts[i+1]],9.0,14),color=(0.55,0.75,1.0,1),emis=(0.05,0.25,0.6),spec=0.4); s.tunnel.append(m)
        s.shaft1=e.add(*G.cyl(S1[0],S1[1],z-56,z+0.4,15,32),color=(0.6,0.8,1,0.55),emis=(0.05,0.2,0.5),fresnel=0.6)
        s.shaftF=e.add(*G.cyl(F[0],F[1],z-56,z+0.4,15,32),color=(0.6,0.8,1,0.55),emis=(0.05,0.2,0.5),fresnel=0.6)
        A=np.array([S1[0],S1[1],z-16]); B=np.array([*uv(-88,0),z-16])
        s.passage=e.add(*G.tube([A,B],3.5,10),color=(0.55,0.75,1.0,1),emis=(0.05,0.25,0.6))
        # river glyph at the far shaft (schematic)
        rp=[np.array([F[0]-380+i*40,F[1]+200*math.sin(i*0.35)+90,z+0.8]) for i in range(20)]
        s.river=e.add(*G.tube(rp,9,10),color=(0.3,0.6,1,0.85),emis=(0.1,0.3,0.7),wave=0.6,shadow=False)
        # pumps (4) near the pump station, discharge pipe up to the Edogawa
        s.pumps=[]
        for i in range(4):
            q=uv(122+i*14,-26)
            s.pumps.append(e.add(*G.cyl(q[0],q[1],z-30,z-6,5.5,24),color=(0.85,0.85,0.88,1),spec=0.7))
        # school pool 25 m (glass) + water
        pc=s.pool_c()
        s.poolglass=e.add(*G.box(pc[0]-12.5,pc[1]-6.25,z+s.PZ,pc[0]+12.5,pc[1]+6.25,z+s.PZ+1.6,faces="xXyYz"),color=(0.9,0.95,1,0.28),fresnel=0.8,shadow=False)
        s.poolw=e.add(*G.box(pc[0]-12.4,pc[1]-6.15,0,pc[0]+12.4,pc[1]+6.15,1),color=(0.3,0.65,1,0.75),emis=(0.05,0.2,0.4),spec=0.9)
        s.rng=np.random.default_rng(5)
    def update3d(s,e,t):
        e.time=t; z=ZG; ck=s.cutk(t); xr=s.xray(t)
        c=s.cam(t)
        if c[0]=="mix": c=c[1] if c[1][0]=="3d" else c[2]
        dd=c[1]["dist"]; e.fogd=max(30000.0,dd*(3+6*clamp((dd-3000)/20000)))
        # cut + pit
        hu,hv=100*ck,50*ck
        e.cut2=(0.0,0.0,U[0],U[1],hu,hv) if ck>0.001 else None
        s.pit.visible=ck>0.001; s.pit.model=s.ROT@G.T(0,0,z)@G.S(max(hu,0.01),max(hv,0.01),1)@G.T(0,0,-z)
        # tank build (walls rise), wireframe flash
        bk=ease(seg(t,a("L03")+1.0,a("L03")+1.8))
        for m in (s.floor,s.walls): m.visible=bk>0.01 or xr>0.01
        s.walls.model=s.ROT@G.T(0,0,z-22)@G.S(1,1,max(bk,0.02) if xr<0.01 else 1)@G.T(0,0,-(z-22))
        s.wire.visible=0.01<seg(t,a("L03")+0.8,a("L03")+2.2)<0.99
        s.roof.visible=(ck<0.99 and xr<0.01 and (t<a("L03")+1.2 or t>a("L12")-0.3))
        # pillars rise row by row
        L5=a("L05"); bob=0.0
        if L5+3.0<t<L5+4.0: bob=0.9*math.sin((t-L5-3.0)*18)*(1-(t-L5-3.0))
        for r,m in enumerate(s.rows):
            k=eo(seg(t,L5+0.1+r*0.22,L5+0.5+r*0.22))
            m.visible=k>0.01; m.model=s.ROT@G.T(0,0,z-22+bob)@G.S(1,1,max(k,0.01))
            m.emis=(0.5,0.38,0.1) if (L5+3.95<t<L5+4.4) else (0,0,0)
        s.floor.model=s.ROT@G.T(0,0,bob); s.walls.model=G.T(0,0,bob)@s.walls.model
        # water in the tank
        f=s.tankfill(t); s.water.visible=f>0.01; s.water.model=s.ROT@G.T(0,0,z-22)@G.S(1,1,max(f*17.5,0.01))
        # x-ray
        for tt in e.terrains: tt["alpha"]=1-0.68*xr
        e.sky_hor=tuple(np.array([0.80,0.87,0.95])*(1-xr)+np.array([0.04,0.07,0.13])*xr); e.sky_top=tuple(np.array([0.30,0.52,0.86])*(1-xr*0.5)+np.array([0.04,0.07,0.13])*xr*0.5)
        e.fogc=tuple(np.array([0.78,0.84,0.92])*(1-xr)+np.array([0.05,0.08,0.15])*xr)
        tk=seg(t,a("L07")+0.35,a("L07")+1.6)
        n=len(s.tunnel)
        for i,m in enumerate(s.tunnel):
            m.visible=xr>0.02 and (i+1)/n<=tk+1e-6 or (xr>0.02 and t>a("L07")+1.6)
            gl=0.5+0.5*clamp(seg(t,a("L09"),a("L09")+1.3)*n-i)*(1-seg(t,a("L09")+1.3,a("L09")+2))
            m.emis=(0.1*gl+0.05,0.35*gl+0.2,0.6*gl+0.4)
        for m in (s.shaft1,s.shaftF,s.passage): m.visible=xr>0.02
        s.river.visible=xr>0.02 and a("L08")-0.3<t<a("L09")+1.5
        rv=seg(t,a("L08")+0.2,a("L08")+1.2); s.river.model=G.T(0,0,0); s.river.color=[0.3,0.6,1,0.85]; s.river.emis=(0.1+0.3*rv,0.3+0.3*rv,0.7+0.3*rv)
        for i,m in enumerate(s.pumps):
            m.visible=xr>0.02 or ck>0.5
            k=seg(t,a("L10")+0.2+i*0.25,a("L10")+0.45+i*0.25)
            m.emis=(1.2*k,0.9*k,0.25*k); m.model=G.T(0,0,0)
        pk=a("L12"); pv=t>pk-0.2 and t<a("L13")+0.6
        s.poolglass.visible=pv; s.poolw.visible=pv
        cyc=(t-(pk+0.35))%1.0 if t>pk+0.35 else 0
        s.poolw.model=G.T(0,0,z+s.PZ+0.05)@G.S(1,1,max(1.5*eo(cyc/0.8),0.01))
        # particles
        P=[];C=[]
        def add(p,col): P.append(p); C.append(np.tile(col,(len(p),1)))
        L8=a("L08")
        if L8-0.2<t<a("L09")+0.2:     # rain over the river + water falling into the far shaft
            rg=np.random.default_rng(int(t*30)%7); q=rg.random((700,3))
            add(np.c_[F[0]+(q[:,0]-0.5)*900,F[1]+(q[:,1]-0.5)*900,z+((q[:,2]*260-t*300)%260)],[0.8,0.85,0.95,0.35])
        if L8+1.2<t<a("L09")+1.3:
            k=np.arange(300); ph=(k/300+t*1.3)%1
            ang=k*2.4; r=11*np.sqrt((k%17)/17)
            add(np.c_[F[0]+r*np.cos(ang),F[1]+r*np.sin(ang),z+2-ph*54],[0.75,0.9,1,1.0])
        L9=a("L09")
        if L9-0.2<t<L9+1.9:
            k=np.arange(500); ph=((k/500)*0.35+(t-L9)*0.85)%1.0; ph=np.minimum(ph,1)
            path=s.tun_pts; idx=ph*(len(path)-1); i0=np.floor(idx).astype(int); fr_=idx-i0; i1=np.minimum(i0+1,len(path)-1)
            pp=path[i0]*(1-fr_[:,None])+path[i1]*fr_[:,None]; pp+=s.rng.normal(0,2.0,pp.shape)
            add(pp,[0.5,0.8,1,0.95])
        L10=a("L10")
        if L10+1.0<t<a("L12")+0.2:
            k=np.arange(420); ph=(k/420+(t-L10)*0.7)%1.0
            st=np.array([*uv(140,-26),z-10]); en=np.array([RIVER[0]+20,RIVER[1]+10,z+1])
            pp=st[None]*(1-ph[:,None])+en[None]*ph[:,None]; pp[:,2]+=np.sin(ph*math.pi)*45; pp+=s.rng.normal(0,2.5,pp.shape)
            add(pp,[0.5,0.85,1,0.9])
        # players (abstract dots) at loop ends
        pl=max(seg(t,a("L13")+1.0,a("L13")+1.4),1-seg(t,0.0,0.7))
        if pl>0.01:
            tt=t if t>5 else t+TOT
            k=np.arange(11); x=np.sin(k*1.7+tt*0.9*(1+k%3*0.3))*35+np.cos(k*0.7)*10; y=np.cos(k*2.3+tt*0.7)*20
            pp=np.c_[[uv(xx,yy) for xx,yy in zip(x,y)],np.full(11,z+1.2)]
            add(pp,[1,1,1,0.95*pl])
            bx,by=math.sin(tt*1.4)*30,math.cos(tt*1.1)*15; add(np.array([[*uv(bx,by),z+0.9]]),[1,0.85,0.3,pl])
        if P: e.set_points(np.vstack(P),np.vstack(C))
        else: e.set_points(np.zeros((1,3)),np.zeros((1,4)))
    def draw3d(s,cv,e,t):
        z=ZG
        def pr(p): return e.project(np.asarray(p,float))
        def W3(u,v,zz): return np.array([*uv(u,v),zz])
        # pitch outline (football ground on the roof)
        k=1.0 if t<a("L02") else 0.0
        if t>a("L13")+1.5: k=seg(t,a("L13")+1.5,TOT-0.1)
        al=1.0 if t<1.95 else (fade(t,a("L13")+1.4,TOT+1,0.2,0.1) if t>a("L13") else 0)
        if al>0 and k>0:
            corners=[W3(-52,-34,z+0.6),W3(52,-34,z+0.6),W3(52,34,z+0.6),W3(-52,34,z+0.6),W3(-52,-34,z+0.6)]
            q=[pr(c) for c in corners]
            if all(q): fx.glowline(cv,[(p[0],p[1]) for p in q],k,(255,255,255),5,al*(0.85+0.15*math.sin(t*5)),glow=14)
        # "?" under the pitch
        qa=max(fade(t,-1,1.95,0.1,0.25),seg(t,TOT-0.45,TOT-0.2))
        if qa>0:
            q=pr(W3(0,0,z-3))
            if q:
                u=(t*0.8)%1.0; M.ring(cv,q[0],q[1],u,maxr=200,width=8)
                fx.num_label(cv,"?",q[0],q[1]-20,170,1.0 if t<1.95 else seg(t,TOT-0.45,TOT-0.2),a=qa)
        # depth 22 m
        L3=a("L03")
        if L3+1.3<t<a("L04")+0.1:
            best=None
            for cu,cv_ in ((-100,0),(100,0),(0,-50),(0,50)):
                q0=pr(W3(cu,cv_,z))
                if q0 and (best is None or abs(q0[0]-W*0.4)<abs(best[0][0]-W*0.4)): best=(q0,pr(W3(cu,cv_,z-22)))
            p0,p1=best; al=clamp((a("L04")+0.1-t)/0.2); kk=seg(t,L3+1.4,L3+2.2)
            if p0 and p1:
                fx.glowline(cv,[(p0[0],p0[1]),(p0[0]+(p1[0]-p0[0])*ease(kk),p0[1]+(p1[1]-p0[1])*ease(kk))],1,fx.GOLD,6,al)
                fx.num_label(cv,"-22 m",p1[0]+(150 if p1[0]<W/2 else -150),p1[1]+20,60,seg(t,L3+1.9,L3+2.4),a=al)
        L4=a("L04")
        if L4-0.05<t<a("L05")+0.1:
            al=clamp((a("L05")+0.1-t)/0.2)
            fx.dim_line(cv,pr(W3(-90.5,45,z-2)),pr(W3(90.5,45,z-2)),"177 m",seg(t,L4+0.05,L4+0.8),a=al)
            fx.dim_line(cv,pr(W3(95,-41,z-2)),pr(W3(95,41,z-2)),"78 m",seg(t,L4+0.9,L4+1.5),size=50,a=al)
        L5=a("L05")
        if L5+1.7<t<a("L07"):
            al=clamp((a("L07")-t)/0.25); q=pr(W3(-81+14.75*2,-31.2+15.6,z-3))
            if q: fx.num_label(cv,"≈500 t",q[0],q[1]-50,64,seg(t,L5+1.75,L5+2.15),glow=fx.RED,a=al)
            # groundwater uplift arrows
            ka=seg(t,L5+2.6,L5+3.2)*(1-seg(t,L5+4.0,L5+4.6))
            if ka>0:
                for uu in (-60,-20,20,60):
                    for vv in (-20,20):
                        p0=pr(W3(uu,vv,z-48)); p1=pr(W3(uu,vv,z-27+3*math.sin(t*9)))
                        if p0 and p1:
                            fx.glowline(cv,[(p0[0],p0[1]),(p1[0],p1[1])],1,fx.BLUE,5,ka)
                            dx,dy=p1[0]-p0[0],p1[1]-p0[1]; L=math.hypot(dx,dy) or 1; ux,uy=dx/L,dy/L
                            fx.glowline(cv,[(p1[0]-ux*22-uy*14,p1[1]-uy*22+ux*14),(p1[0],p1[1]),(p1[0]-ux*22+uy*14,p1[1]-uy*22-ux*14)],1,fx.BLUE,5,ka)
        L7=a("L07")
        if L7+1.4<t<a("L08")+0.2:
            al=clamp((a("L08")+0.2-t)/0.25); p0=pr(np.array([S1[0],S1[1],z])); p1=pr(np.array([S1[0],S1[1],z-50]))
            if p0 and p1:
                kk=seg(t,L7+1.5,L7+2.1); fx.glowline(cv,[(p0[0]+70,p0[1]),(p0[0]+70+(p1[0]-p0[0])*ease(kk),p0[1]+(p1[1]-p0[1])*ease(kk))],1,fx.GOLD,6,al)
                fx.num_label(cv,"-50 m",p1[0]+200,p1[1]+20,62,seg(t,L7+1.9,L7+2.3),a=al)
        L10=a("L10")
        if L10+1.3<t<a("L12")-0.1:
            q=pr(np.array([RIVER[0]+150,RIVER[1]+60,z+2]))
            if q: fx.pill(cv,q[0],q[1],"EDOGAWA RIVER",seg(t,L10+1.4,L10+1.8)*clamp((a("L12")-0.1-t)/0.2),size=40,accent=fx.BLUE)
        L12=a("L12")
        if L12+0.2<t<a("L13")+0.5:
            pc=s.pool_c(); al=clamp((a("L13")+0.5-t)/0.25)
            fx.dim_line(cv,pr([pc[0]-12.5,pc[1]-8,z+s.PZ+2]),pr([pc[0]+12.5,pc[1]-8,z+s.PZ+2]),"25 m",seg(t,L12+0.3,L12+0.9),size=54,a=al)
    def draw2d(s,cv,view,t):
        if not hasattr(s,"jpL"): s.jpL=M.path_len(s.jp["path"])
        fa=fade(t,2.9,3.45,0.12,0.25)
        M.flag_fill(cv,view,s.jp["path"],s.jflag,s.jpb,0.62*fa,wave=1.0,t=t)
        M.glow_border(cv,view,s.jp["path"],seg(t,2.75,3.2),alpha=fade(t,2.75,3.55,0.1,0.25),plen=s.jpL)
        if 2.8<t<3.5:
            x,y=M.to_screen(view,137.2,38.9); M.label(cv,"JAPAN",float(x),float(y),58,fade(t,2.9,3.5,0.1,0.15),1)
        ta=fade(t,3.4,4.35,0.15,0.3); M.glow_border(cv,view,s.tokyo,seg(t,3.45,3.9),alpha=ta,plen=s.tkL)
        x,y=M.to_screen(view,139.45,35.68); M.label(cv,"TOKYO",float(x),float(y),54,ta*seg(t,3.5,3.75),1,glowcol=skia.Color(255,211,77))
        x,y=M.to_screen(view,LON0,LAT0); u=t-3.6
        if 3.6<t<4.45: M.pin(cv,float(x),float(y),clamp(spring(u),0,1.2)*fade(t,3.6,4.45,0.05,0.2)); M.label(cv,"KASUKABE",float(x),float(y)+70,46,fade(t,3.7,4.45,0.15,0.2),1)
    def screen(s,cv,t):
        L5=a("L05"); k=fade(t,L5+0.1,L5+1.75,0.1,0.25)
        if k>0:
            n=min(59,int(59*seg(t,L5+0.1,L5+1.25))); fx.num_label(cv,f"{n}",W/2,0.30*H,150,seg(t,L5+0.1,L5+0.4),a=k)
            M.label(cv,"PILLARS",W/2,0.30*H+80,46,k,1)
        # lock stamp after uplift
        fx.star(cv,W/2,0.30*H,0,0)
        L11=a("L11"); k=fade(t,L11-0.05,b("L11")+0.1,0.1,0.25)
        if k>0:
            n=int(200*eo(seg(t,L11,L11+0.9))); fx.num_label(cv,f"{n} m³/s",W/2,0.30*H,118,seg(t,L11,L11+0.3),glow=fx.BLUE,a=k)
            for i in range(4): fx.gear(cv,W/2-165+i*110,0.30*H+120,34,t*500*(1+i*0.1),k)
        L12=a("L12"); k=fade(t,L12+0.3,b("L12")+0.1,0.1,0.25)
        if k>0:
            sec=int(clamp((t-(L12+0.35)),0,9))+1; fx.pill(cv,W/2,0.30*H,f"{sec} SEC = {sec} POOL" if sec==1 else f"{sec} SEC = {sec} POOLS",k,size=44,accent=fx.BLUE)
        L7=a("L07")
        if L7+0.6<t<a("L08"):
            fx.pill(cv,W/2,0.27*H,"FLOOD TUNNEL",seg(t,L7+0.7,L7+1.0)*clamp((a("L08")-t)/0.2),size=44,accent=fx.BLUE)
    def postfx(s,t):
        fl=0.35*clamp(1-abs(t-(a("L05")+3.95))/0.12)
        return dict(vign=0.5,flash=fl)
    def blur(s,t):
        if 1.95<t<a("L03")+0.2: return 5 if t>2.5 else 3
        L9=a("L09")
        if L9<t<L9+1.3: return 3
        if a("L07")-0.05<t<a("L07")+0.9 or a("L13")<t<a("L13")+1.1: return 3
        return 1
    def shake(s,t):
        L5=a("L05"); k=clamp(1-(t-(L5+1.75))/0.25) if t>L5+1.75 else 0
        k2=clamp(1-(t-(L5+3.95))/0.2) if t>L5+3.95 else 0; k=max(k,k2)
        return (12*k*math.sin(t*90),9*k*math.cos(t*77)) if k>0 else (0,0)
    def sfx(s):
        E=[]; P_=lambda at,n,db: E.append([round(at,3),n,db])
        P_(0.0,"rumble",-31); P_(0.9,"tick",-33); P_(1.5,"popb",-30)
        P_(1.95,"whooshL",-29); P_(2.9,"popb",-28); P_(2.95,"sweep",-36); P_(3.3,"whoosh",-31); P_(3.6,"thud",-26); P_(3.7,"popb",-30); P_(4.0,"zoom",-30)
        L3=a("L03"); P_(L3+0.5,"rumble",-26); P_(L3+0.6,"thud",-27); P_(L3+1.0,"sweep",-36); P_(L3+1.4,"tick",-33); P_(L3+1.9,"popb",-27)
        L4=a("L04"); P_(L4+0.05,"sweep",-36); P_(L4+0.7,"popb",-27); P_(L4+1.4,"popb",-29)
        L5=a("L05")
        for r in range(5): P_(L5+0.1+r*0.22,"thud",-31)
        for tt in np.linspace(L5+0.1,L5+1.25,14): P_(tt,"tick",-36)
        P_(L5+1.75,"thud",-24); P_(L5+1.8,"clank",-31); P_(L5+2.6,"rumble",-27); P_(L5+3.95,"stamp",-26)
        L7=a("L07"); P_(L7-0.05,"whooshL",-29); P_(L7+0.4,"sweep",-36); P_(L7+0.75,"popb",-29); P_(L7+1.9,"popb",-28)
        L8=a("L08"); P_(L8-0.05,"whoosh",-31); P_(L8+0.1,"rumble",-28); P_(L8+1.2,"splash",-28); P_(L8+2.2,"splash",-31)
        L9=a("L09"); P_(L9,"whooshL",-27); P_(L9+0.6,"rumble",-27); P_(L9+1.3,"splash",-26); P_(L9+1.35,"thud",-26)
        L10=a("L10"); P_(L10-0.1,"whoosh",-31)
        for i in range(4): P_(L10+0.2+i*0.25,"clank",-31)
        P_(L10+1.0,"sweep",-35); P_(L10+1.4,"popb",-28)
        L11=a("L11")
        for tt in np.linspace(L11,L11+0.9,10): P_(tt,"tick",-35)
        P_(L11+0.95,"popb",-27)
        L12=a("L12"); P_(L12-0.15,"whoosh",-31)
        for k in range(3): P_(L12+0.35+k,"splash",-29); P_(L12+0.35+k,"tick",-33)
        L13=a("L13"); P_(L13,"whooshL",-30); P_(L13+0.3,"thud",-28); P_(s.badge_t,"popb",-27); P_(s.badge_t+0.05,"spk",-31); P_(TOT-0.45,"popb",-30)
        return E
def self_edges(z):
    c=[(-90.5,-41),(90.5,-41),(90.5,41),(-90.5,41)]; E=[]
    for zz in (z-24,z-4):
        for i in range(4): E.append([np.array([*c[i],zz]),np.array([*c[(i+1)%4],zz])])
    for p in c: E.append([np.array([*p,z-24]),np.array([*p,z-4])])
    return E
if __name__=="__main__":
    Ep().main(sys.argv)
