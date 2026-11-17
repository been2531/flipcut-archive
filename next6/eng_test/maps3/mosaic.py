import glob,re,numpy as np,sys,json
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
z=int(sys.argv[1]); name=sys.argv[2]
def load(src,ext):
    fs=glob.glob(f"tiles/{src}/{z}/*.{ext}"); xy=[tuple(map(int,re.findall(r"(\d+)_(\d+)",f)[0])) for f in fs]
    x0=min(a for a,b in xy); y0=min(b for a,b in xy); x1=max(a for a,b in xy); y1=max(b for a,b in xy)
    out=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256,3),np.uint8)
    for f,(x,y) in zip(fs,xy): out[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=np.asarray(Image.open(f).convert("RGB"))
    return out,(x0,y0,x1,y1)
s2,b=load("s2","jpg"); dem,b2=load("dem","png"); assert b==b2,(b,b2)
e=dem[...,0].astype(np.float32)*256+dem[...,1]+dem[...,2]/256-32768
e=np.maximum(e,0)
# hillshade (sun from NW, 45deg); pixel size in metres approx at mosaic centre
n=256*2**z; lat_c=np.degrees(np.arctan(np.sinh(np.pi*(1-2*((b[1]+b[3]+1)/2*256)/n))))
px=40075016*np.cos(np.radians(lat_c))/n
gy,gx=np.gradient(e,px); ex=2.2
slope=np.arctan(ex*np.hypot(gx,gy)); asp=np.arctan2(-gx,gy)
az,alt=np.radians(315),np.radians(42)
hs=np.sin(alt)*np.cos(slope)+np.cos(alt)*np.sin(slope)*np.cos(az-asp)
hs=np.clip(hs,0,1)
img=s2.astype(np.float32)/255
# grade: lift saturation slightly + warm land, multiply hillshade (soft)
g=img.mean(2,keepdims=True); img=np.clip(g+(img-g)*1.25,0,1)
land=(e>1)[...,None]
shade=(0.55+0.75*hs)[...,None]; img=np.where(land,np.clip(img*shade,0,1),img)
# ocean tint toward teal + depth gradient by distance to coast is skipped
img=np.where(land,img,np.clip(img*np.array([0.82,1.0,1.08])+np.array([0.0,0.03,0.06]),0,1))
Image.fromarray((img*255).astype(np.uint8)).save(f"{name}.jpg",quality=93)
np.save(f"{name}_land.npy",(e>1))
# bounds in merc radians: x=(px/n)*2pi-pi ; y=pi-(py/n)*2pi
x0=b[0]*256/n*2*np.pi-np.pi; x1=(b[2]+1)*256/n*2*np.pi-np.pi; y0=np.pi-b[1]*256/n*2*np.pi; y1=np.pi-(b[3]+1)*256/n*2*np.pi
json.dump(dict(x0=x0,x1=x1,ytop=y0,ybot=y1,w=img.shape[1],h=img.shape[0],z=z),open(f"{name}.json","w")); print(name,img.shape,lat_c,px)
