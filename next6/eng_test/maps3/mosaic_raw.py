"""mosaic_raw.py z name lon0 lat0 lon1 lat1 [src] -> <name>.jpg/json: plain EOX s2cloudless 2016 tile mosaic (no DEM land mask / ocean
replacement). Used for Saemangeum (2026-10-22): the SRTM-era DEM marks the seawall and reclaimed land as sea, which mosaic3 would erase."""
import glob,re,sys,json,math,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
z=int(sys.argv[1]); name=sys.argv[2]; b=list(map(float,sys.argv[3:7])); src=sys.argv[7] if len(sys.argv)>7 else "s2"
tx=lambda lo:int((lo+180)/360*2**z); ty=lambda la:int((1-math.log(math.tan(math.radians(la))+1/math.cos(math.radians(la)))/math.pi)/2*2**z)
X0,X1,Y0,Y1=tx(b[0]),tx(b[2]),ty(b[3]),ty(b[1])
out=np.zeros(((Y1-Y0+1)*256,(X1-X0+1)*256,3),np.uint8); miss=0
for x in range(X0,X1+1):
    for y in range(Y0,Y1+1):
        f=f"tiles/{src}/{z}/{x}_{y}.jpg"
        try: out[(y-Y0)*256:(y-Y0+1)*256,(x-X0)*256:(x-X0+1)*256]=np.asarray(Image.open(f).convert("RGB"))
        except Exception: miss+=1
n=256*2**z; x0=X0*256/n*2*math.pi-math.pi; x1=(X1+1)*256/n*2*math.pi-math.pi; yt=math.pi-Y0*256/n*2*math.pi; yb=math.pi-(Y1+1)*256/n*2*math.pi
Image.fromarray(out).save(f"{name}.jpg",quality=93); json.dump(dict(x0=x0,x1=x1,ytop=yt,ybot=yb,w=out.shape[1],h=out.shape[0],z=z),open(f"{name}.json","w"))
print(name,out.shape,"missing",miss)
