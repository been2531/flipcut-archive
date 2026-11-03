"""Google-Earth-style tilted satellite terrain samples (real imagery on DEM, overlays only; no procedural objects)."""
import sys,math,json,numpy as np,skia
sys.path.insert(0,"/workspace/lean_main/next6/eng_test/remake/geo3d")
from epkit import *
import fx
OUT="/workspace/lean_main/next6/eng_test/country/samples"
def shoot(e,cam,over,name):
    cam=cam[1] if isinstance(cam,tuple) else cam
    eye,up=cam_eye(cam); a=e.render(eye,cam["tgt"],fov=cam["fov"],up=up)
    surf=skia.Surface(W,H); cv=surf.getCanvas(); cv.drawImage(skia.Image.fromarray(a,colorType=skia.kRGBA_8888_ColorType),0,0)
    over(cv,e); M.post(surf,0,0.45,0.0,1.0,0.0); arr=M.to_np(surf)
    from PIL import Image; Image.fromarray(arr[...,:3]).save(f"{OUT}/{name}.jpg",quality=90); print("wrote",name)
def haze_day(e,fogd):
    e.sky_top=(0.32,0.52,0.86); e.sky_hor=(0.80,0.86,0.94); e.fogc=(0.78,0.84,0.92); e.fogd=fogd; e.night=0.0; e.bright=1.02
    e.sun=np.array([0.45,-0.55,0.70]); e.sun/=np.linalg.norm(e.sun)
# ---------------- Netherlands: real PDOK aerial (gates visible) on DEM
A="/workspace/lean_main/next6/eng_test/country/netherlands-maeslant/build/assets"
GJ=json.load(open(f"{A}/gates.json")); FR=G.Frame(*GJ["origin"])
e=G.Engine(W,H,samples=4,shadow_res=2048)
e.add_terrain(FR,"ms_s2_13",demname="ms_dem12",grid=257,relief=0.5,priority=0)
t14=e.add_terrain(FR,"ms14",demname="ms_dem12",grid=321,relief=0.6,priority=1,feather=0.04); e.punch(e.terrains[0],t14,0.06)
t17=e.add_terrain(FR,"ms17",demname="ms_dem12",grid=257,relief=0.6,priority=2,feather=0.06,zoff=0.1); e.punch(t14,t17,0.08)
haze_day(e,9000); e.time=0
GN,GS=GJ["gates"]["N"],GJ["gates"]["S"]
BC=np.array([(GN["P"][0]+GS["P"][0])/2-60,(GN["P"][1]+GS["P"][1])/2+40,3.0])
cam=orbit(BC,2300,30,226,40)
def nl_over(cv,e):
    def pr(lon,lat,z=4): x,y=FR.xy(lon,lat); return e.project(np.array([float(x),float(y),z]))
    for g,nm in ((GN,"N"),(GS,"S")):
        qa=pr(*g["ll"]["A"]); qb=pr(*g["ll"]["B"]); qp=pr(*g["ll"]["P"])
        if qa and qb: fx.dim_line(cv,(qa[0],qa[1]),(qb[0],qb[1]),"210 m",1.0,size=46,off=-50 if nm=="N" else 50)
        if qp: fx.stamp_ring(cv,qp[0],qp[1],60,0.6)
    q=pr(*GN["ll"]["P"]); 
    if q: fx.pill(cv,q[0]-40,q[1]-150,"MAESLANT BARRIER",1.0,size=42)
    q=e.project(np.array([BC[0]-2500,BC[1]-900,3]))
    if q: M.label(cv,"NORTH SEA",q[0],q[1],40,0.9,1)
    q=e.project(np.array([BC[0]+1500,BC[1]+900,3]))
    if q: M.label(cv,"ROTTERDAM →",q[0],q[1],40,0.9,1)
shoot(e,cam,nl_over,"nl_tilt_sample")
# ---------------- Tokyo: GSI aerial on DEM, tank footprint drawn on the satellite
j17=json.load(open(f"{M.M3}/gc17.json"))
def px2ll(j,px,py):
    mx=j["x0"]+(px+0.5)/j["w"]*(j["x1"]-j["x0"]); my=j["ytop"]-(py+0.5)/j["h"]*(j["ytop"]-j["ybot"])
    return math.degrees(mx), math.degrees(2*math.atan(math.exp(my))-math.pi/2)
LON0,LAT0=px2ll(j17,1190,965); FR2=G.Frame(LON0,LAT0)
e2=G.Engine(W,H,samples=4,shadow_res=2048)
e2.add_terrain(FR2,"gc_s2_12",demname="gc_dem12c",grid=257,relief=0.4,priority=0)
u14=e2.add_terrain(FR2,"gc14",demname="gc_dem12c",grid=321,relief=0.3,priority=1,feather=0.03); e2.punch(e2.terrains[0],u14,0.06)
u17=e2.add_terrain(FR2,"gc17",demname="gc_dem12c",grid=257,relief=0.3,priority=2,feather=0.06,zoff=0.15); e2.punch(u14,u17,0.08)
haze_day(e2,6000); e2.time=0
ZG=e2.height(0,0)
TH=math.radians(57.0); U=np.array([math.cos(TH),math.sin(TH)]); V=np.array([math.sin(TH),-math.cos(TH)])
def P_(px,py): x,y=FR2.xy(*px2ll(j17,px,py)); return np.array([float(x),float(y)])
PUMPB=P_(1250,820); RIVER=P_(1560,800)
cam2=orbit((60,40,ZG),1500,32,205,40)
def tk_over(cv,e):
    cs=[U*u+V*v for u,v in ((-88.5,-39),(88.5,-39),(88.5,39),(-88.5,39))]
    pts=[e.project(np.array([c[0],c[1],ZG+1])) for c in cs]
    if all(pts):
        pp=[(p[0],p[1]) for p in pts]; fx.glowline(cv,pp,1.0,fx.GOLD,6,1.0,glow=16,closed=True)
        fx.dim_line(cv,pp[0],pp[1],"177 m",1.0,size=44,off=60)
        cx=sum(p[0] for p in pp)/4; cy=sum(p[1] for p in pp)/4; fx.pill(cv,cx,cy-150,"TANK · 22 m BELOW",1.0,size=40)
    q=e.project(np.array([*PUMPB,ZG+2])); r=e.project(np.array([*RIVER,ZG+2]))
    if q and r:
        fx.glowline(cv,[(q[0],q[1]),(r[0],r[1])],1.0,fx.BLUE,10,1.0,glow=18)
        fx.pill(cv,max(r[0],230),r[1]-70,"EDOGAWA RIVER",1.0,size=38,accent=fx.BLUE)
shoot(e2,cam2,tk_over,"tokyo_tilt_sample")
