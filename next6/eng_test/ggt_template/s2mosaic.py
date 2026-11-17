# Fetch EOX Sentinel-2 cloudless 2016 (layer s2cloudless_3857, CC BY 4.0) tiles and stitch a Web-Mercator mosaic.
# usage: s2mosaic.py name lon0 lat0 lon1 lat1 z   -> /workspace/next6/eng_test/maps3/<name>.jpg + .json (same meta format as mosaic_hr)
import math,os,sys,json,subprocess,concurrent.futures as cf
from PIL import Image
ALLOWED_LAYERS=("s2cloudless_3857",)   # 2016 = CC BY 4.0 (EOX WMTSCapabilities, checked 2026-11-04). 2018+ layers are CC BY-NC-SA -> never.
M3="/workspace/next6/eng_test/maps3"; URL="https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"
assert URL.split("/wmts/1.0.0/")[1].split("/")[0] in ALLOWED_LAYERS, "only the 2016 CC BY layer is commercial-safe"
def tx(lon,z): return int((lon+180)/360*2**z)
def ty(lat,z): r=math.radians(lat); return int((1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*2**z)
def job(a):
    z,x,y=a; p=f"{M3}/tiles/s2y16/{z}/{x}_{y}.jpg"; os.makedirs(os.path.dirname(p),exist_ok=True)
    if os.path.exists(p) and os.path.getsize(p)>300: return 0
    return subprocess.run(["curl","-s","-f","--retry","2","--max-time","30","-A","FlipCut-map-render/1.0","-o",p,URL.format(z=z,x=x,y=y)]).returncode
name=sys.argv[1]; lon0,lat0,lon1,lat1=map(float,sys.argv[2:6]); z=int(sys.argv[6])
xs=range(tx(lon0,z),tx(lon1,z)+1); ys=range(ty(lat1,z),ty(lat0,z)+1)
with cf.ThreadPoolExecutor(6) as ex: rc=list(ex.map(job,[(z,x,y) for x in xs for y in ys]))
print(name,len(rc),"tiles, fail",sum(1 for r in rc if r))
im=Image.new("RGB",(256*len(xs),256*len(ys)))
for i,x in enumerate(xs):
    for j,y in enumerate(ys):
        p=f"{M3}/tiles/s2y16/{z}/{x}_{y}.jpg"
        try: im.paste(Image.open(p).convert("RGB"),(256*i,256*j))
        except Exception: pass
im.save(f"{M3}/{name}.jpg",quality=93)
n=2**z; X=lambda t:(t/n*2-1)*math.pi; Y=lambda t:(1-t/n*2)*math.pi
json.dump(dict(x0=X(xs[0]),x1=X(xs[-1]+1),ytop=Y(ys[0]),ybot=Y(ys[-1]+1),w=im.width,h=im.height,z=z,z_fetch=z,src="s2y16",
  src_detail="EOX s2cloudless 2016 layer s2cloudless_3857, CC BY 4.0, credit 'Sentinel-2 cloudless 2016 by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)'",commercial_ok=True),open(f"{M3}/{name}.json","w"),indent=1)
