"""stitch.py src z name [lon0 lat0 lon1 lat1] -> name.jpg/json (web-mercator mosaic). DEM src gives name.npy (metres)."""
import glob,re,sys,json,numpy as np,math
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
src,z,name=sys.argv[1],int(sys.argv[2]),sys.argv[3]
bb=list(map(float,sys.argv[4:8])) if len(sys.argv)>=8 else None
def tx(lon,z): return int((lon+180)/360*2**z)
def ty(lat,z): r=math.radians(lat); return int((1-math.log(math.tan(r)+1/math.cos(r))/math.pi)/2*2**z)
fs=glob.glob(f"tiles/{src}/{z}/*.*"); xy=[tuple(map(int,re.findall(r"(\d+)_(\d+)",f)[0])) for f in fs]
if bb:
    X0,X1,Y0,Y1=tx(bb[0],z),tx(bb[2],z),ty(bb[3],z),ty(bb[1],z)
    keep=[(f,p) for f,p in zip(fs,xy) if X0<=p[0]<=X1 and Y0<=p[1]<=Y1]; fs=[k[0] for k in keep]; xy=[k[1] for k in keep]
x0=min(a for a,b in xy); y0=min(b for a,b in xy); x1=max(a for a,b in xy); y1=max(b for a,b in xy)
dem=src=="dem"
out=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256,3),np.uint8)
for f,(x,y) in zip(fs,xy):
    try: out[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=np.asarray(Image.open(f).convert("RGB").resize((256,256)))
    except Exception as e: print("bad",f,e)
n=2**z
j=dict(x0=x0/n*2*np.pi-np.pi,x1=(x1+1)/n*2*np.pi-np.pi,ytop=np.pi-y0/n*2*np.pi,ybot=np.pi-(y1+1)/n*2*np.pi,w=out.shape[1],h=out.shape[0],z=z)
if dem:
    e=out[...,0].astype(np.float32)*256+out[...,1]+out[...,2]/256-32768; np.save(f"{name}.npy",e.astype(np.float32)); print(name,e.shape,e.min(),e.max())
else:
    Image.fromarray(out).save(f"{name}.jpg",quality=92); Image.fromarray(out).resize((out.shape[1]//max(1,out.shape[1]//1000),out.shape[0]//max(1,out.shape[1]//1000))).save(f"/tmp/{name}_prev.jpg"); print(name,out.shape)
json.dump(j,open(f"{name}.json","w"))
