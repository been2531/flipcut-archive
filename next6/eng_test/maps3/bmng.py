"""bmng.py name [name...] -> maps3/<name>_bmng.jpg: NASA Blue Marble Next Generation (public domain, NASA Earth Observatory / GIBS)
resampled onto the exact pixel grid of mosaic <name> (Web Mercator extent from <name>.json). Used by mapr3.preclean(land_src='bmng')
as a seam-free land base (one global, colour-consistent composite: no Sentinel-2 swath bands)."""
import sys,os,json,math,subprocess,concurrent.futures as cf,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
D=os.path.dirname(os.path.abspath(__file__))
URL="https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/BlueMarble_NextGeneration/default/GoogleMapsCompatible_Level8/{z}/{y}/{x}.jpeg"
def get(z,x,y):
    p=f"{D}/tiles/bmng/{z}/{x}_{y}.jpg"; os.makedirs(os.path.dirname(p),exist_ok=True)
    if os.path.exists(p) and os.path.getsize(p)>300: return p
    for _ in range(3):
        r=subprocess.run(["curl","-s","-f","--max-time","30","-A","FlipCut-map-render/1.0","-o",p,URL.format(z=z,x=x,y=y)])
        if r.returncode==0: return p
    return None
def build(name):
    j=json.load(open(f"{D}/{name}.json")); w,h=j["w"],j["h"]; zb=min(8,int(j.get("z",8)))
    n=2**zb; T=lambda X:(X+math.pi)/(2*math.pi)*n; U=lambda Y:(math.pi-Y)/(2*math.pi)*n
    tx0,tx1=int(math.floor(T(j["x0"]))),int(math.ceil(T(j["x1"])))-1; ty0,ty1=int(math.floor(U(j["ytop"]))),int(math.ceil(U(j["ybot"])))-1
    tx0,ty0=max(0,tx0),max(0,ty0); tx1,ty1=min(n-1,tx1),min(n-1,ty1)
    J=[(zb,x,y) for x in range(tx0,tx1+1) for y in range(ty0,ty1+1)]
    with cf.ThreadPoolExecutor(8) as ex: P=list(ex.map(lambda a:get(*a),J))
    big=Image.new("RGB",((tx1-tx0+1)*256,(ty1-ty0+1)*256))
    miss=0
    for (z,x,y),p in zip(J,P):
        if p is None: miss+=1; continue
        big.paste(Image.open(p).convert("RGB").resize((256,256)),((x-tx0)*256,(y-ty0)*256))
    # affine: output pixel -> big pixel
    sx=(T(j["x1"])-T(j["x0"]))*256/w; sy=(U(j["ybot"])-U(j["ytop"]))*256/h
    ox=(T(j["x0"])-tx0)*256; oy=(U(j["ytop"])-ty0)*256
    out=big.transform((w,h),Image.AFFINE,(sx,0,ox,0,sy,oy),resample=Image.BICUBIC)
    out.save(f"{D}/{name}_bmng.jpg",quality=95); print(name,"z",zb,"tiles",len(J),"missing",miss,out.size)
if __name__=="__main__":
    for nm in sys.argv[1:]: build(nm)
