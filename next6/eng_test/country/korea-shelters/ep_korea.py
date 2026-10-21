"""Korea — civil-defense shelters. 3D night Seoul (S2 + DEM), 3D Bukhansan forest, procedural cross-section diorama,
2D national map. No shelter positions are drawn (official coordinate file not reachable from the box)."""
import sys,math,json,numpy as np,skia
sys.path.insert(0,"/workspace/next6/eng_test/remake/geo3d")
from epkit import *
import fx
from PIL import Image
EP="/workspace/next6/eng_test/country/korea-shelters"
LON0,LAT0=126.978,37.566                      # central Seoul (City Hall area)
FR=G.Frame(LON0,LAT0)
M.set_layers([("world4",0,0,0),("asia6",260,600,0.04),("kor9",2100,4700,0.05),("seoul_s2_12",17000,38000,0.05),("seoul14",60000,150000,0.04)])
TL=Timeline(EP,gaps={"L03":0.3,"L04":0.3},default_gap=0.25,head=0.22,tail=0.40)
a,b=TL.a,TL.b; TOT=TL.total
def _dem(lon,lat):
    dj=json.load(open(f"{M.M3}/seoul_dem12c.json")); D=np.load(f"{M.M3}/seoul_dem12c.npy")
    x,y=M.merc(lon,lat); u=(x-dj["x0"])/(dj["x1"]-dj["x0"])*D.shape[1]; v=(dj["ytop"]-y)/(dj["ytop"]-dj["ybot"])*D.shape[0]
    return float(D[int(v),int(u)])
ZC=_dem(LON0,LAT0)
BKx,BKy=[float(q) for q in FR.xy(126.992,37.648)]; ZB=_dem(126.992,37.648)        # Bukhansan forest slope
STU=np.array([150000.0,0.0,0.0])                                                  # studio (diorama) far outside the terrain
MPP_SW=18.0; V_SW=M.mview(LON0,LAT0,FR.k/MPP_SW)
V_KR=M.mview(127.8,36.3,7600); V_SJ=M.mview(127.29,36.48,60000)
SJ=(127.289,36.480)
def c0(t): return orbit((0,600,ZC+20),4300*(1-0.02*t),31+0.3*t,8-1.6*t,40)
def td(t): return view_to_orbit(FR,V_SW,zg=ZC,fov=40)
def st(p): return STU+np.asarray(p,float)
class Ep(Scene):
    slug="korea-shelters"; ep=EP; tl=TL
    music=dict(file="/workspace/next6/lib3/vyen-wonder.mp3",start=114.0,db=-18,duck=-3)
    def __init__(s):
        super().__init__(); s.badge_t=a("L13")+0.15
        s.caps=TL.caps({"L01":["Where would you run","if a siren went off","right now?"],
            "L02":["South Korea has an answer","under your feet:"],"L03":["about 17,000","civil-defense shelters."],
            "L05":["Apartment basements,","subway stations,","underground shopping malls."],
            "L07":["For years, you could only","look them up on","government sites and apps."],
            "L08":["Then, on June 30, 2023,"],"L09":["they went live on Naver,","Kakao Map and T map."],
            "L12":["So if a siren ever sounds,","you'll know where to go."]})
        s.kr=M.BYISO["KOR"]; s.krL=M.path_len(s.kr["path"]); s.krb=M.main_ring_bounds(s.kr); s.flag=M.load_flag("Flag_of_South_Korea")
    # ------------------------------------------------ cameras
    def cam(s,t):
        t1=2.62; t2=3.3
        if t<t1: return c0(t)
        if t<t2:
            c=lerp_orbit(c0(t1),td(t),eio(seg(t,t1,t2))); return ("mix",c,("2d",V_SW),clamp((t-(t2-0.1))/0.1))
        L3=a("L03"); L4=a("L04")
        if t<4.2: return ("2d",M.lerpview(V_SW,V_KR,eio(seg(t,t2,4.2))))
        if t<L4-0.05: return ("2d",M.lerpview(V_KR,M.mview(127.9,36.6,8600),seg(t,4.2,L4)))
        # bunker in the woods (3D terrain)
        cb=lambda tt: orbit((BKx,BKy,ZB+10),620-60*(tt-L4),22,200+12*(tt-L4),40)
        if t<a("L05")-0.05: return cb(t)
        # diorama (studio)
        L5=a("L05")
        def cd(tt):
            k1=eio(seg(tt,L5+1.2,L5+1.9)); k2=eio(seg(tt,L5+2.6,L5+3.3))
            tg=st((-35,-40,-4))*(1-k1)+st((22,-40,-17))*k1; tg=tg*(1-k2)+st((28,-40,-6))*k2
            return orbit(tg+np.array([1.0*(tt-L5),0,0]),118-7*(tt-L5),11+3*math.sin(tt*0.6),-22+9*(tt-L5),40)
        if t<L5+0.5: return lerp_orbit(orbit(st((-35,-40,-4)),380,40,-40,40),cd(t),eo(seg(t,L5-0.05,L5+0.5)))
        if t<a("L07")-0.1: return cd(t)
        L7=a("L07"); cm=lambda tt: orbit((900,-400,ZC),5200-260*(tt-L7),34+1.2*(tt-L7),-25+6*(tt-L7),40)
        if t<L7+0.35: return ("mix",cd(t),cm(t),eio(seg(t,L7-0.1,L7+0.35)))
        if t<a("L08")-0.1: return cm(t)
        L8=a("L08")
        if t<L8+0.9: return ("2d",M.lerpview(M.mview(127.8,36.2,9000),V_SJ,eio(seg(t,L8-0.1,L8+0.9))))
        if t<a("L09"): return ("2d",M.lerpview(V_SJ,M.mview(127.29,36.48,70000),seg(t,L8+0.9,a("L09"))))
        L9=a("L09")
        V_S2=M.mview(127.1,37.1,16000)
        if t<L9+0.6: return ("2d",M.lerpview(M.mview(127.29,36.48,70000),V_S2,eio(seg(t,L9,L9+0.6))))
        if t<a("L10")-0.1: return ("2d",M.lerpview(V_S2,M.mview(127.0,37.5,22000),seg(t,L9+0.6,a("L10"))))
        L10=a("L10"); cs=lambda tt: orbit(st((4,-36,1)),112-6*(tt-L10),24,8+5*(tt-L10),40)
        if t<L10+0.3: return ("mix",("2d",M.mview(127.0,37.5,23000)),cs(t),eo(seg(t,L10-0.1,L10+0.3)))
        if t<a("L12")-0.1: return cs(t)
        L12=a("L12"); c12=lambda tt: c0(tt-TOT)
        if t<L12+0.3: return ("mix",cs(t),c12(t),eo(seg(t,L12-0.1,L12+0.3)))
        return c12(t)
    # ------------------------------------------------ 3D
    def setup3d(s,e):
        e.add_terrain(FR,"seoul_s2_12",demname="seoul_dem12c",grid=257,relief=0.55,priority=0)
        t14=e.add_terrain(FR,"seoul14",demname="seoul_dem12c",grid=385,relief=0.85,priority=1,feather=0.04)
        e.punch(e.terrains[0],t14,0.06)
        # city lights: bright low-saturation (built-up) pixels of the Sentinel-2 mosaic
        im=Image.open(f"{M.M3}/seoul14.jpg").convert("RGB"); sm=np.asarray(im.resize((1280,1216))).astype(np.float32)/255
        mx=sm.max(2); mn=sm.min(2); sat=(mx-mn)/(mx+1e-3); val=mx
        w=np.clip((val-0.35)*3,0,1)*np.clip((0.28-sat)*5,0,1); w=w.ravel(); w/=w.sum()
        rg=np.random.default_rng(4); idx=rg.choice(len(w),70000,p=w); iy,ix=np.divmod(idx,1280)
        j=json.load(open(f"{M.M3}/seoul14.json"))
        mxr=j["x0"]+(ix+rg.random(len(ix)))/1280*(j["x1"]-j["x0"]); myr=j["ytop"]-(iy+rg.random(len(iy)))/1216*(j["ytop"]-j["ybot"])
        lx=(mxr-math.radians(FR.lon0))*FR.k; ly=(myr-FR.my0)*FR.k
        dj=json.load(open(f"{M.M3}/seoul_dem12c.json")); D=np.load(f"{M.M3}/seoul_dem12c.npy")
        uu=np.clip(((mxr-dj["x0"])/(dj["x1"]-dj["x0"])*D.shape[1]).astype(int),0,D.shape[1]-1); vv=np.clip(((dj["ytop"]-myr)/(dj["ytop"]-dj["ybot"])*D.shape[0]).astype(int),0,D.shape[0]-1)
        lz=D[vv,uu]+18
        s.lights=np.c_[lx,ly,lz]; hue=rg.random(len(lx))
        s.lcol=np.c_[1.0+0*hue,0.66+0.22*hue,0.30+0.45*(hue>0.85),0.22+0.3*rg.random(len(lx))]
        # bunker on the forest slope
        zb=e.height(BKx,BKy)
        s.bunker=e.add(*G.merge(G.box(BKx-16,BKy-9,zb-2,BKx+16,BKy+9,zb+10),G.box(BKx-18,BKy-11,zb+10,BKx+18,BKy+11,zb+12.5)),color=(0.52,0.54,0.5,1))
        s.slit=e.add(*G.merge(G.box(BKx-11,BKy-9.4,zb+5,BKx+11,BKy-8.9,zb+7),G.box(BKx-16.4,BKy-6,zb+5,BKx-15.9,BKy+6,zb+7)),color=(0.03,0.03,0.04,1))
        # ---------------- diorama (studio): cross-section block, front cut plane y=-40
        X0,X1,Y0,Y1,ZB0=-60,60,-40,40,-30
        SO=tuple(map(float,STU))
        rooms={"park":(-55,-14,-8.5,-1.2),"sub":(-6,52,-22,-13.5),"mall":(4,52,-9.5,-2.5)}
        voids=dict(rooms,stA=(-14,-7,-8.5,0.0),stB=(-6,4,-9.5,0.0))
        s.rooms=rooms; BK={"park":-2.0,"sub":0.0,"mall":-2.0}
        occ=np.zeros((-ZB0,X1-X0),bool)
        for (x0,x1,z0,z1) in voids.values(): occ[int(math.floor(-z1)):int(math.ceil(-z0)),int(x0-X0):int(x1-X0)]=True
        Pp=[];Nn=[]
        for r in range(occ.shape[0]):
            z1=-r; z0=-r-1; c=0
            while c<occ.shape[1]:
                if occ[r,c]: c+=1; continue
                c0_=c
                while c<occ.shape[1] and not occ[r,c]: c+=1
                xa,xb=X0+c0_,X0+c
                Pp+= [(xa,Y0,z0),(xb,Y0,z0),(xb,Y0,z1),(xa,Y0,z0),(xb,Y0,z1),(xa,Y0,z1)]; Nn+=[(0,-1,0)]*6
        front=(np.array(Pp,np.float32)+STU.astype(np.float32),np.array(Nn,np.float32))
        S=[]   # studio meshes
        def A(P_N,**kw): m=e.add(*P_N,**kw); S.append(m); return m
        def B(*xyz): return G.box(*st(xyz[:3]),*st(xyz[3:]))
        s.front=A(front,color=(0.5,0.4,0.3,1),soil=1.0)
        s.block=A(G.box(*st((X0,Y0,ZB0)),*st((X1,Y1,0)),faces="xXYz"),color=(0.45,0.36,0.27,1),soil=1.0)
        # ground with stair openings in the front sidewalk strip
        A(G.merge(B(X0,-34,-0.6,X1,Y1,0)),color=(0.30,0.42,0.26,1))
        A(G.merge(B(X0,Y0,-0.6,-14,-34,0.05),B(-7,Y0,-0.6,-6,-34,0.05),B(4,Y0,-0.6,X1,-34,0.05),B(X0,-22,0,X1,-19,0.08)),color=(0.62,0.60,0.56,1),pat=1,porg=SO)
        A(B(X0,-34,0.0,X1,-22,0.08),color=(0.16,0.17,0.19,1))
        A(G.merge(*[B(x,-28.2,0.08,x+3,-27.8,0.12) for x in range(-58,60,7)]),color=(0.95,0.9,0.6,1),emis=(0.2,0.2,0.1))
        A(G.merge(*[B(-20+i*1.6,-33.5,0.08,-19.2+i*1.6,-22.5,0.12) for i in range(5)]),color=(0.95,0.95,0.95,1),emis=(0.15,0.15,0.15))  # crosswalk
        # rooms
        s.rm={}
        for k,(x0,x1,z0,z1) in rooms.items():
            yb=BK[k]
            A(B(x0,Y0,z0-0.5,x1,yb,z0),color=(0.62,0.62,0.6,1) if k=="park" else (0.80,0.78,0.74,1),pat=3 if k!="park" else 1,porg=SO,spec=0.5 if k=="mall" else 0.15)
            A(B(x0,Y0,z1,x1,yb,z1+0.5),color=(0.55,0.55,0.55,1),pat=1,porg=SO)
            s.rm[k]=A(G.merge(B(x0,yb,z0,x1,yb+0.5,z1),B(x0-0.5,Y0,z0,x0,yb,z1),B(x1,Y0,z0,x1+0.5,yb,z1)),color=(0.66,0.66,0.63,1) if k!="sub" else (0.80,0.82,0.80,1),pat=1 if k!="sub" else 3,porg=SO)
        lamp_pts=[]; lamp_cols=[]
        def strips(x0,x1,z1,ys,step,warm):
            bx=[]
            for y in ys:
                for x in np.arange(x0+2,x1-2,step):
                    bx.append(B(x,y-0.25,z1-0.18,x+2.4,y+0.25,z1)); lamp_pts.append(st((x+1.2,y,z1-0.5))); lamp_cols.append(warm)
            return bx
        wc=(1.0,0.86,0.62,0.30); cc=(0.75,0.88,1.0,0.30)
        x0,x1,z0,z1=rooms["park"]
        A(G.merge(*strips(x0,x1,z1,(-36,-27,-18,-9),6,cc)),color=(1,1,1,1),emis=(0.9,0.95,1.0),unlit=True,shadow=False)
        A(G.merge(*[B(x,-38,z0+0.01,x+0.15,-31,z0+0.03) for x in np.arange(x0+1,x1,3)]+[B(x,-25,z0+0.01,x+0.15,-18,z0+0.03) for x in np.arange(x0+1,x1,3)]),color=(0.95,0.95,0.9,1),emis=(0.2,0.2,0.2))
        rg=np.random.default_rng(7); cars={}
        for x in np.arange(x0+1.6,x1-3,3):
            for y0c in (-37.5,-24.5):
                if rg.random()<0.25: continue
                ci=int(rg.integers(0,4)); cars.setdefault(ci,[]).append(G.merge(B(x,y0c,z0,x+2.0,y0c+4.6,z0+0.9),B(x+0.15,y0c+1.1,z0+0.9,x+1.85,y0c+3.4,z0+1.5)))
        for ci,lst in cars.items(): A(G.merge(*lst),color=[(0.8,0.82,0.85,1),(0.12,0.13,0.15,1),(0.55,0.15,0.15,1),(0.25,0.35,0.55,1)][ci],spec=0.8)
        A(G.merge(*[B(x,y,z0,x+0.9,y+0.9,z1) for x in np.arange(x0+4,x1,8) for y in (-29,-15,-6)]),color=(0.72,0.72,0.70,1),pat=1,porg=SO)
        A(G.merge(*[B(x,y,z0+1.2,x+0.95,y+0.95,z0+1.7) for x in np.arange(x0+4,x1,8) for y in (-29,-15,-6)]),color=(0.95,0.8,0.15,1))   # column bands
        x0,x1,z0,z1=rooms["sub"]
        A(G.merge(*strips(x0,x1,z1,(-36,-24,-8),5,cc)),color=(1,1,1,1),emis=(0.9,0.95,1.0),unlit=True,shadow=False)
        s.platform=A(B(x0,-40,z0,x1,-31,z0+1.1),color=(0.74,0.74,0.72,1),pat=3,porg=SO,spec=0.4)
        A(B(x0,-31.6,z0+1.1,x1,-31,z0+1.13),color=(1.0,0.82,0.1,1),emis=(0.35,0.28,0.02))
        A(B(x0,-31,z0,x1,-19,z0+0.3),color=(0.22,0.21,0.2,1))
        A(G.merge(B(x0,-28.6,z0+0.3,x1,-28.3,z0+0.55),B(x0,-26.0,z0+0.3,x1,-25.7,z0+0.55)),color=(0.7,0.72,0.76,1),spec=1.0)
        s.train=A(G.merge(B(x0+3,-29.4,z0+0.6,x1-3,-24.8,z0+4.2)),color=(0.86,0.88,0.92,1),spec=0.8)
        A(B(x0+3,-29.45,z0+1.2,x1-3,-29.4,z0+1.6),color=(0.1,0.6,0.35,1),emis=(0.05,0.35,0.18))
        A(G.merge(*[B(x,-29.47,z0+2.0,x+2.4,-29.42,z0+3.4) for x in np.arange(x0+5,x1-5,3.6)]),color=(0.2,0.3,0.45,1),emis=(0.45,0.6,0.75))
        A(G.merge(*[B(x,-36,z0+1.1,x+0.8,-35.2,z1) for x in np.arange(x0+6,x1,10)]),color=(0.85,0.85,0.83,1),pat=1,porg=SO)
        st_sub=[B(x1-6+i*0.5,-39.5,z0+1.1,x1-5.5+i*0.5,-34.5,z0+1.1+0.6*(i+1)) for i in range(12)]
        A(G.merge(*st_sub),color=(0.6,0.6,0.58,1),pat=1,porg=SO)
        x0,x1,z0,z1=rooms["mall"]
        A(G.merge(*strips(x0,x1,z1,(-34,-22,-10),4,wc)),color=(1,1,1,1),emis=(1.0,0.9,0.7),unlit=True,shadow=False)
        shops=[];glass=[];signs={}
        for i,x in enumerate(np.arange(x0+2,x1-6,8)):
            shops.append(B(x,-26,z0,x+6.5,-12,z0+5.2)); glass.append(B(x+0.3,-26.08,z0+0.2,x+6.2,-26.0,z0+3.6))
            signs.setdefault(i%4,[]).append(B(x+0.6,-26.15,z0+4.0,x+5.9,-26.05,z0+4.9))
        A(G.merge(*shops),color=(0.55,0.52,0.5,1),pat=1,porg=SO)
        A(G.merge(*glass),color=(0.9,0.8,0.6,1),emis=(0.55,0.42,0.22))
        for ci,lst in signs.items(): c_=[(0.95,0.35,0.3),(0.3,0.7,1.0),(1.0,0.8,0.2),(0.4,0.9,0.5)][ci]; A(G.merge(*lst),color=(*c_,1),emis=tuple(0.6*v for v in c_),unlit=True)
        # stair A (street -> basement) and escalator B (street -> mall)
        A(G.merge(*[B(-7-(i+1)*7/12,-39.5,-8.5,-7-i*7/12,-35.5,-(i+1)*8.5/12) for i in range(12)]),color=(0.66,0.66,0.64,1),pat=1,porg=SO)
        A(G.merge(*[B(-6+i*10/14,-39.5,-9.5,-6+(i+1)*10/14,-35.5,-i*9.5/14) for i in range(14)]),color=(0.5,0.52,0.56,1),spec=0.6)
        A(G.merge(B(-14,-35.5,-8.5,-7,-35,0),B(-6,-35.5,-9.5,4,-35,0)),color=(0.7,0.7,0.68,1),pat=1,porg=SO)
        A(G.merge(*[G.tube(np.array([st((-6,y,1.0)),st((4,y,-8.5))]),0.12,8) for y in (-39.3,-35.7)]),color=(0.85,0.87,0.9,1),spec=1.0)
        A(G.merge(B(-14.5,-40.2,2.6,-6.5,-34.5,3.0),B(-6.5,-40.2,2.6,4.5,-34.5,3.0)),color=(0.25,0.6,0.42,1),spec=0.5)
        A(G.merge(B(-14.3,-40.3,1.2,-13.9,-39.9,2.6),B(-6.9,-40.3,1.2,-6.5,-39.9,2.6),B(4.1,-40.3,1.2,4.5,-39.9,2.6)),color=(0.3,0.3,0.32,1))
        # green shelter signs (plates; the icon itself is drawn in 2D)
        sg=[B(-37,-2.1,-5.6,-33,-2.0,-3.2),B(20,-0.1,-17.6,24,0.0,-15.2),B(26,-2.1,-6.8,30,-2.0,-4.4),B(-12.5,-40.35,2.0,-8.5,-40.25,2.55),B(-3,-40.35,2.0,1,-40.25,2.55)]
        A(G.merge(*sg),color=(0.1,0.7,0.35,1),emis=(0.05,0.55,0.25),unlit=True)
        # above ground: towers (lit windows), office glass, trees, lamps
        s.towers=A(G.merge(*[B(x,-12,0,x+13,2,h) for x,h in ((-56,58),(-40,66),(-24,52))]),color=(0.88,0.88,0.84,1),pat=2,porg=SO,spec=0.2)
        A(G.merge(*[B(x+3,-8,h,x+7,-3,h+2.5) for x,h in ((-56,58),(-40,66),(-24,52))]),color=(0.6,0.6,0.6,1))
        s.office=A(G.merge(*[B(x,-8,0,x+16,10,h) for x,h in ((10,34),(32,46))]),color=(0.7,0.75,0.8,1),pat=4,porg=SO,spec=0.9)
        A(G.merge(*[G.cyl(*st((x,-20.5,0))[:2],STU[2]+0.0,STU[2]+2.6,0.3,8) for x in range(-10,58,9)]),color=(0.35,0.25,0.18,1))
        A(G.merge(*[G.merge(G.sphere(*st((x,-20.5,4.4)),2.6,12),G.sphere(*st((x+0.8,-20.0,5.8)),1.8,10)) for x in range(-10,58,9)]),color=(0.22,0.46,0.24,1))
        lp=[x for x in range(-50,60,16)]
        A(G.merge(*[G.cyl(*st((x,-35,0))[:2],STU[2]+0.0,STU[2]+6.5,0.15,8) for x in lp]+[B(x-0.2,-35,6.3,x+0.2,-33.4,6.6) for x in lp]),color=(0.3,0.3,0.32,1))
        A(G.merge(*[B(x-0.3,-33.8,6.0,x+0.3,-33.0,6.3) for x in lp]),color=(1,0.9,0.7,1),emis=(1,0.85,0.55),unlit=True)
        for x in lp: lamp_pts.append(st((x,-33.4,5.8))); lamp_cols.append((1.0,0.82,0.5,0.5))
        s.lamp_pts=np.array(lamp_pts,np.float32); s.lamp_cols=np.array(lamp_cols,np.float32)
        s.studio=S; s.dev=[]
    def _img(s,c,t):
        s._cc=c; r=super()._img(c,t); s._cc=None; return r
    def where(s,t):
        c=getattr(s,"_cc",None) or s.cam(t)
        if c[0]=="mix": c=c[2] if c[2][0]=="3d" else c[1]
        if c[0]!="3d": return "none",c
        return ("studio" if c[1]["tgt"][0]>100000 else "seoul"),c
    def update3d(s,e,t):
        e.time=t; w,c=s.where(t)
        if w=="studio":
            e.sky_top=(0.04,0.07,0.17); e.sky_hor=(0.30,0.30,0.42); e.fogc=(0.12,0.15,0.26); e.fogd=420.0; e.night=0.0; e.bright=1.0
            e.sun=np.array([-0.55,-0.62,0.42]); e.sun/=np.linalg.norm(e.sun); e.shadow_box=260
            for t_ in e.terrains: t_["visible"]=False
        else:
            day=(a("L04")-0.3<t<a("L05")) or (a("L07")-0.3<t<a("L08"))
            e.sky_top=(0.02,0.04,0.10) if not day else (0.30,0.50,0.85); e.sky_hor=(0.10,0.12,0.22) if not day else (0.80,0.86,0.94)
            e.fogc=e.sky_hor; dd=c[1]["dist"] if c[0]=="3d" else 5000; e.fogd=max(30000,dd*4)
            e.night=0.0 if day else 0.72; e.bright=1.0 if day else 0.95; e.shadow_box=None
            e.sun=np.array([0.4,-0.6,0.7]); e.sun/=np.linalg.norm(e.sun)
            for t_ in e.terrains: t_["visible"]=True
        for m in s.studio: m.visible=(w=="studio")
        for m in s.dev: m.visible=(w=="studio")
        s.bunker.visible=s.slit.visible=(w=="seoul")
        # highlights in the diorama
        L5=a("L05")
        hp=fade(t,L5+0.1,a("L07"),0.25,0.3); hs=fade(t,L5+1.35,a("L07"),0.25,0.3); hm=fade(t,L5+2.75,a("L07"),0.25,0.3)
        rt=fade(t,a("L11")-0.1,a("L12")+0.3,0.2,0.2)
        for k,h in (("park",max(hp,rt)),("sub",hs),("mall",hm)):
            pulse=0.75+0.25*math.sin(t*6)
            s.rm[k].emis=(0.05*h,0.55*h*pulse,0.25*h*pulse)
        # devices
        # points: city lights + siren glow
        if w=="seoul":
            day=(a("L04")-0.3<t<a("L05")) or (a("L07")-0.3<t<a("L08"))
            if not day:
                fl=0.85+0.15*np.sin(t*3+np.arange(len(s.lights))*1.7)
                col=s.lcol.copy(); col[:,3]*=fl; e.set_points(s.lights,col)
            else: e.set_points(np.zeros((1,3)),np.zeros((1,4)))
        elif w=="studio":
            fl=0.9+0.1*np.sin(t*5+np.arange(len(s.lamp_pts)))
            col=s.lamp_cols.copy(); col[:,3]*=fl; e.set_points(s.lamp_pts,col)
        else: e.set_points(np.zeros((1,3)),np.zeros((1,4)))
    def psize(s,t):
        w,c=s.where(t); return 2.2 if w=="studio" else 60.0
    def siren(s,t): return max(fade(t,-1,2.62,0.1,0.3),fade(t,a("L12")+0.1,TOT+1,0.3,0.1))
    def draw3d(s,cv,e,t):
        w,c=s.where(t)
        if w=="seoul":
            sa=s.siren(t)
            if sa>0:
                cen=np.array([0,600,ZC+5])
                for j in range(3):
                    u=((t*0.55)+j/3)%1.0; R=300+3200*u
                    pts=[e.project(cen+np.array([R*math.cos(q),R*math.sin(q),0])) for q in np.linspace(0,2*math.pi,72)]
                    pts=[(p[0],p[1]) for p in pts if p]
                    if len(pts)>10: fx.glowline(cv,pts,1,(255,60,60),5*(1-u)+1,sa*(1-u)*0.95,glow=22,closed=True)
                q=e.project(cen)
                if q:
                    k=1.0 if t<2.62 else seg(t,a("L12")+0.4,a("L12")+0.8)
                    if k>0:
                        cv.drawCircle(q[0],q[1],26,fx.P((255,255,255),0.5*sa,blur=14)); cv.drawCircle(q[0],q[1],13,fx.P((255,255,255),sa)); cv.drawCircle(q[0],q[1],13,fx.P((60,140,255),sa,stroke=5))
            L4=a("L04")
            if L4-0.2<t<a("L05"):
                q=e.project(np.array([BKx,BKy,ZB+8]))
                if q:
                    k=seg(t,L4+0.55,L4+0.8); al=fade(t,L4+0.1,a("L05"),0.15,0.15)
                    if k>0:
                        for sg in (1,-1): fx.glowline(cv,[(q[0]-110*k,q[1]-110*k*sg),(q[0]+110*k,q[1]+110*k*sg)],1,fx.RED,16,al,glow=20)
        if w=="studio":
            L5=a("L05")
            def lab(p,txt,t0,t1,acc=(80,220,140)):
                q=e.project(st(p))
                if q: fx.pill(cv,min(max(q[0],170),W-170),min(q[1],0.56*H),txt,seg(t,t0,t0+0.3)*clamp((t1-t)/0.2),size=40,accent=acc)
            Le=a("L07")-0.1
            lab((-35,-42,-12),"BASEMENT",L5+0.2,L5+2.6); lab((22,-42,-11.8),"SUBWAY",L5+1.45,L5+3.0); lab((28,-42,1.2),"MALL",L5+2.85,Le)
            # shelter glyphs
            for k,p,t0,t1 in (("park",(-35,-41,-4.8),L5+0.15,L5+2.6),("sub",(22,-41,-17.5),L5+1.4,L5+3.0),("mall",(28,-41,-6),L5+2.8,Le)):
                q=e.project(st(p)); kk=seg(t,t0,t0+0.3)*clamp((t1-t)/0.2)
                if q and kk>0: shelter_icon(cv,min(max(q[0],110),W-110),min(q[1],0.55*H),60,kk)
            # route on the street to the basement shelter
            L11=a("L11")
            if a("L10")<t<a("L12")+0.3:
                al=clamp((a("L12")+0.3-t)/0.25)
                you=e.project(st((30,-30,0.3)))
                if you: cv.drawCircle(you[0],you[1],16,fx.P((255,255,255),al)); cv.drawCircle(you[0],you[1],16,fx.P((60,140,255),al,stroke=6))
                path=[st((30,-30,0.4)),st((5,-30,0.4)),st((-10.5,-30,0.4)),st((-10.5,-37.5,0.4))]
                pp=[e.project(p) for p in path]
                if all(pp): fx.glowline(cv,[(p[0],p[1]) for p in pp],seg(t,L11+0.05,L11+0.8),(80,220,140),7,al)
                q=e.project(st((-10.5,-37.5,6)))
                if q:
                    kk=seg(t,L11+0.75,L11+1.05)
                    if kk>0: shelter_icon(cv,q[0],q[1],70,kk*al); M.ring(cv,q[0],q[1],((t-L11-0.75)*1.2)%1,col=(80,220,140),maxr=120)
            L10=a("L10")
            if L10<t<a("L11")+0.4:
                al=clamp((a("L11")+0.4-t)/0.2); search_bar(cv,W/2,0.28*H,0.74*W,seg(t,L10+0.05,L10+0.35)*al,typed=seg(t,L10+0.35,b("L10")))
    def draw2d(s,cv,view,t):
        if t<a("L05"):
            M.flag_fill(cv,view,s.kr["path"],s.flag,s.krb,0.65*fade(t,3.55,4.45,0.15,0.35),wave=1.0,t=t)
            M.fill_country(cv,view,s.kr["path"],(80,220,140),0.22*fade(t,a("L03")-0.2,a("L04"),0.3,0.2))
            M.glow_border(cv,view,s.kr["path"],seg(t,3.25,4.0),alpha=fade(t,3.25,a("L04"),0.1,0.2),plen=s.krL)
            x,y=M.to_screen(view,LON0,LAT0)
            k=seg(t,a("L02")+1.45,a("L02")+1.8)*fade(t,a("L02")+1.4,a("L03")+0.2,0.1,0.25)
            if k>0:   # "under your feet": downward arrow into the ground at Seoul
                yy=float(y)-120+40*math.sin(t*8)
                fx.glowline(cv,[(float(x),yy-90),(float(x),yy)],1,(80,220,140),9,k); fx.glowline(cv,[(float(x)-34,yy-34),(float(x),yy),(float(x)+34,yy-34)],1,(80,220,140),9,k)
        L8=a("L08")
        if L8-0.2<t<a("L10"):
            x,y=M.to_screen(view,*SJ); al=fade(t,L8+0.5,a("L09")+0.6,0.1,0.3)
            M.pin(cv,float(x),float(y),clamp(spring(t-L8-0.5),0,1.2)*al); M.label(cv,"SEJONG",float(x),float(y)+70,44,al*seg(t,L8+0.6,L8+0.9),1)
        L9=a("L09")
        if L9-0.1<t<a("L10"):
            sx,sy=M.to_screen(view,LON0,LAT0); al=clamp((a("L10")-t)/0.2)
            for i,(col,t0) in enumerate((((255,255,255),L9+0.6),((255,211,77),L9+1.3),((90,170,255),L9+1.95))):
                k=eio(seg(t,t0-0.45,t0)); x0,y0=float(sx)+(i-1)*260,float(sy)+420
                x=x0+(float(sx)-x0)*k; y=y0+(float(sy)-y0)*k-math.sin(math.pi*k)*260
                if k>0: gpin(cv,x,y,1.1*al if k<1 else (1.1-0.3*seg(t,t0,t0+0.3))*al,col)
            if t>L9+2.05: M.ring(cv,float(sx),float(sy),((t-L9-2.05)*1.5)%1,col=(255,255,255),maxr=200)
    def screen(s,cv,t):
        L3=a("L03"); k=fade(t,L3-0.05,a("L04")-0.05,0.1,0.2)
        if k>0:
            fx.num_label(cv,"~17,000",W/2,0.30*H,140,seg(t,L3+0.05,L3+0.35),glow=(80,220,140),a=k)
            fx.stamp_ring(cv,W/2,0.30*H,260,seg(t,L3+0.1,L3+0.7),col=(80,220,140))
            shelter_icon(cv,W/2,0.30*H+150,70,seg(t,L3+1.1,L3+1.4)*k)
        L8=a("L08"); k=seg(t,L8+0.75,L8+1.1)*fade(t,L8+0.7,a("L09")+0.4,0.05,0.25)
        fx.card(cv,W/2,0.30*H,"JUN","30","2023",k,col=(30,140,90))
        fx.stamp_ring(cv,W/2,0.30*H,200,seg(t,L8+0.95,L8+1.5),col=(80,220,140))
        L7=a("L07")
        if L7<t<a("L08"):
            al=clamp((a("L08")-t)/0.2); grey=seg(t,L7+2.0,L7+2.5)
            for i,(dx,dy,rot) in enumerate(((-70,-60,-4),(40,30,3),(-20,120,-1.5))):
                k=seg(t,L7+0.3+0.6*i,L7+0.75+0.6*i)
                if k>0:
                    x=W/2+dx+(1-eo(k))*900*(1 if i%2 else -1); y=0.26*H+dy
                    web_window(cv,x,y,0.66*W,420,clamp(k*3)*al,i,rot+3*math.sin(t*1.3+i),grey)
            k=seg(t,L7+2.0,L7+2.3); jig=math.sin(t*40)*10*fade(t,L7+2.3,L7+2.9,0.05,0.2)
            if k>0: lock_icon(cv,W/2+jig,0.30*H,110,k*al)
            kk=seg(t,L7+3.2,L7+3.5)
            if kk>0: spinner(cv,W/2,0.30*H+190,44,t,kk*al)
    def postfx(s,t):
        L4=a("L04"); fl=0.5*clamp(1-(t-(L4-0.05))/0.18) if t>L4-0.05 else 0
        L5=a("L05"); fl+=0.35*clamp(1-(t-(L5-0.05))/0.15) if t>L5-0.05 else 0
        L12=a("L12"); fl+=0.3*clamp(1-(t-(L12-0.1))/0.15) if t>L12-0.1 else 0
        red=0
        return dict(vign=0.55,flash=fl)
    def blur(s,t):
        if 2.6<t<4.3: return 5 if t>3.2 else 3
        if a("L08")-0.1<t<a("L08")+0.9 or a("L09")<t<a("L09")+0.6: return 5
        if a("L05")-0.05<t<a("L05")+0.5 or a("L07")-0.1<t<a("L07")+0.4: return 3
        return 1
    def shake(s,t):
        L4=a("L04"); k=clamp(1-(t-(L4+0.55))/0.25) if t>L4+0.55 else 0
        return (12*k*math.sin(t*90),9*k*math.cos(t*77)) if k>0 else (0,0)
    def sfx(s):
        E=[]; P_=lambda at,n,db: E.append([round(at,3),n,db])
        P_(0.0,"siren",-27); P_(1.2,"tick",-33); P_(2.62,"whooshL",-29); P_(3.25,"zap",-33); P_(3.6,"popb",-28); P_(3.9,"sweep",-36)
        L2=a("L02"); P_(L2+1.45,"thud",-27)
        L3=a("L03")
        P_(L3+0.08,"stamp",-27)
        P_(L3+1.25,"popb",-26); P_(L3+1.4,"spk",-31)
        L4=a("L04"); P_(L4-0.05,"whoosh",-28); P_(L4+0.55,"stamp",-25); P_(L4+0.62,"boop",-29)
        L5=a("L05"); P_(L5-0.05,"whooshL",-29); P_(L5+0.15,"popb",-27); P_(L5+1.2,"whoosh",-33); P_(L5+1.4,"popb",-27); P_(L5+2.6,"whoosh",-33); P_(L5+2.8,"popb",-27)
        L7=a("L07"); P_(L7-0.1,"whoosh",-31); P_(L7,"thud",-29); P_(L7+0.5,"click",-28); P_(L7+1.1,"whoosh",-34); P_(L7+2.0,"click",-27); P_(L7+2.35,"boop",-28); P_(L7+3.2,"tick",-34)
        L8=a("L08"); P_(L8-0.1,"zoom",-29); P_(L8+0.5,"thud",-27); P_(L8+0.95,"stamp",-26)
        L9=a("L09"); P_(L9,"whoosh",-31)
        for t0 in (L9+0.6,L9+1.3,L9+1.95): P_(t0,"popb",-26)
        P_(L9+2.05,"sweep",-35)
        L10=a("L10"); P_(L10-0.1,"whoosh",-31); P_(L10+0.4,"click",-28)
        for tt in np.linspace(L10+0.45,b("L10"),6): P_(tt,"tick",-35)
        L11=a("L11"); P_(L11+0.05,"sweep",-36); P_(L11+0.8,"popb",-26); P_(L11+0.85,"ding",-30)
        L12=a("L12"); P_(L12-0.1,"whooshL",-30); P_(L12+0.2,"siren",-28)
        P_(s.badge_t,"popb",-27); P_(s.badge_t+0.05,"spk",-31)
        return E
def shelter_icon(cv,x,y,r,k):
    """generic shelter glyph: green rounded square, white house outline with a downward arrow (no text)"""
    if k<=0: return
    s_=clamp(spring(k),0,1.2); a_=clamp(k*4)
    cv.save(); cv.translate(x,y); cv.scale(s_*r/60,s_*r/60)
    rr=skia.RRect.MakeRectXY(skia.Rect(-60,-60,60,60),22,22)
    cv.drawRRect(rr,fx.P((0,0,0),0.45*a_,blur=12)); cv.drawRRect(rr,fx.P((22,150,80),a_)); cv.drawRRect(rr,fx.P((255,255,255),a_,stroke=5))
    p=skia.Path(); p.moveTo(-36,-4); p.lineTo(0,-36); p.lineTo(36,-4); cv.drawPath(p,fx.P((255,255,255),a_,stroke=9))
    cv.drawLine(0,-14,0,30,fx.P((255,255,255),a_,stroke=9)); p=skia.Path(); p.moveTo(-16,14); p.lineTo(0,32); p.lineTo(16,14); cv.drawPath(p,fx.P((255,255,255),a_,stroke=9))
    cv.drawLine(-40,44,40,44,fx.P((255,255,255),a_,stroke=7))
    cv.restore()
def web_window(cv,x,y,w,h,k,seed,rot,grey):
    """generic browser-like window (no logos, no text): title bar dots, header block, list rows with small shelter squares"""
    if k<=0: return
    cv.save(); cv.translate(x,y); cv.rotate(rot); a_=k
    rr=skia.RRect.MakeRectXY(skia.Rect(-w/2,-h/2,w/2,h/2),26,26)
    cv.drawRRect(rr,fx.P((0,0,0),0.45*a_,blur=22)); cv.drawRRect(rr,fx.P((246,247,250),0.96*a_))
    cv.save(); cv.clipRRect(rr); cv.drawRect(skia.Rect(-w/2,-h/2,w/2,-h/2+64),fx.P((222,225,232),a_)); cv.restore()
    for j,c in enumerate(((255,95,86),(255,189,46),(39,201,63))): cv.drawCircle(-w/2+40+j*34,-h/2+32,10,fx.P(c,a_*(1-0.7*grey)))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2+150,-h/2+18,w/2-40,-h/2+46),14,14),fx.P((250,250,252),a_))
    rg=np.random.default_rng(seed+3)
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2+36,-h/2+90,-w/2+36+w*0.45,-h/2+122),10,10),fx.P((150,156,170),a_))
    for r in range(4):
        yy=-h/2+160+r*62; g=grey
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2+36,yy,-w/2+80,yy+44),10,10),fx.P((int(22+150*g),int(150+20*g),int(80+100*g)),a_))
        L=w*(0.35+0.4*rg.random()); cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2+100,yy+4,-w/2+100+L,yy+20),8,8),fx.P((120,126,140),a_))
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-w/2+100,yy+28,-w/2+100+L*0.6,yy+40),6,6),fx.P((190,194,204),a_))
    if grey>0: cv.drawRRect(rr,fx.P((40,44,56),0.45*grey*a_))
    cv.restore()
def lock_icon(cv,x,y,r,k):
    if k<=0: return
    s_=clamp(spring(k),0,1.2); a_=clamp(k*4); cv.save(); cv.translate(x,y); cv.scale(s_*r/60,s_*r/60)
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-44,-8,44,60),12,12),fx.P((0,0,0),0.4*a_,blur=10))
    p=skia.Path(); p.addArc(skia.Rect(-28,-58,28,0),180,180); cv.drawPath(p,fx.P((230,230,235),a_,stroke=12,cap=False))
    cv.drawLine(-28,-29,-28,-6,fx.P((230,230,235),a_,stroke=12,cap=False)); cv.drawLine(28,-29,28,-6,fx.P((230,230,235),a_,stroke=12,cap=False))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect(-42,-10,42,56),12,12),fx.P((240,190,60),a_)); cv.drawCircle(0,18,9,fx.P((60,50,20),a_)); cv.restore()
def search_bar(cv,x,y,w,k,typed=0.0):
    if k<=0: return
    s_=clamp(spring(k),0,1.15); a_=clamp(k*4); h=96
    cv.save(); cv.translate(x,y); cv.scale(s_,s_)
    rr=skia.RRect.MakeRectXY(skia.Rect(-w/2,-h/2,w/2,h/2),h/2,h/2)
    cv.drawRRect(rr,fx.P((0,0,0),0.4*a_,blur=14)); cv.drawRRect(rr,fx.P((250,250,252),a_))
    cv.drawCircle(-w/2+54,-6,18,fx.P((60,64,80),a_,stroke=7)); cv.drawLine(-w/2+67,7,-w/2+80,20,fx.P((60,64,80),a_,stroke=8))
    n=int(typed*7)
    for i in range(n): cv.drawCircle(-w/2+120+i*34,0,10,fx.P((60,64,80),a_))
    if typed<1 and (int(typed*30)%2==0): cv.drawLine(-w/2+112+n*34,-22,-w/2+112+n*34,22,fx.P((60,140,255),a_,stroke=4))
    cv.restore()
def spinner(cv,x,y,r,t,k):
    for i in range(8):
        an=2*math.pi*i/8+t*6; cv.drawCircle(x+r*math.cos(an),y+r*math.sin(an),7,fx.P((230,230,235),k*(0.25+0.75*i/8)))
def gpin(cv,x,y,k,col):
    """generic map pin (no logo)"""
    if k<=0: return
    cv.save(); cv.translate(x,y); cv.scale(k,k)
    p=skia.Path(); p.moveTo(0,0); p.cubicTo(-14,-30,-34,-46,-34,-70); p.arcTo(skia.Rect(-34,-104,34,-36),180,180,False); p.cubicTo(34,-46,14,-30,0,0); p.close()
    cv.drawPath(p,fx.P((0,0,0),0.4,blur=8)); cv.drawPath(p,fx.P(col)); cv.drawPath(p,fx.P((40,44,60),1,stroke=4)); cv.drawCircle(0,-70,13,fx.P((40,44,60)))
    cv.restore()
if __name__=="__main__":
    Ep().main(sys.argv)
