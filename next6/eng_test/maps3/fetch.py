import math,os,sys,subprocess,concurrent.futures as cf
def tx(lon,z): return int((lon+180)/360*2**z)
def ty(lat,z): r=math.radians(lat); return int((1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*2**z)
def job(a):
    src,z,x,y=a
    if src=="s2": u=f"https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"; ext="jpg"
    else: u=f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"; ext="png"
    p=f"tiles/{src}/{z}/{x}_{y}.{ext}"; os.makedirs(os.path.dirname(p),exist_ok=True)
    if os.path.exists(p) and os.path.getsize(p)>500: return 0
    r=subprocess.run(["curl","-s","-f","--max-time","30","-A","FlipCut-map-render/1.0","-o",p,u]); return r.returncode
lon0,lat0,lon1,lat1,z=map(float,sys.argv[1:6]); z=int(z); srcs=sys.argv[6].split(",")
J=[(s,z,x,y) for s in srcs for x in range(tx(lon0,z),tx(lon1,z)+1) for y in range(ty(lat1,z),ty(lat0,z)+1)]
print(len(J),"tiles")
with cf.ThreadPoolExecutor(4) as ex: rc=list(ex.map(job,J))
print("fail",sum(1 for r in rc if r))
