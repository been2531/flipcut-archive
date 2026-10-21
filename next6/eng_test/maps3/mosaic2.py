import glob,re,numpy as np,sys,json
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS=None
z=int(sys.argv[1]); name=sys.argv[2]
def load(src,ext):
    fs=glob.glob(f"tiles/{src}/{z}/*.{ext}"); xy=[tuple(map(int,re.findall(r"(\d+)_(\d+)",f)[0])) for f in fs]
    x0=min(a for a,b in xy); y0=min(b for a,b in xy); x1=max(a for a,b in xy); y1=max(b for a,b in xy)
    out=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256,3),np.uint8)
    for f,(x,y) in zip(fs,xy): out[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=np.asarray(Image.open(f).convert("RGB"))
    return out,(x0,y0,x1,y1)
s2,b=load("s2","jpg"); dem,_=load("dem","png")
H,Wd=dem.shape[:2]; n=256*2**z
e=dem[...,0].astype(np.float32)*256+dem[...,1]+dem[...,2]/256-32768
# lon/lat of every mosaic pixel
px=(np.arange(Wd)+0.5+b[0]*256)/n*360-180
py=(np.arange(H)+0.5+b[1]*256)/n
lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*py))))
BM=np.asarray(Image.open("/workspace/next6/eng_test/b1/data/bm_asia_120ppd.jpg").convert("RGB")).astype(np.float32)  # lon100-150, lat55-15
U=(px[None,:]-100)*120; V=(55-lat[:,None])*120
U=np.broadcast_to(U,(H,Wd)); V=np.broadcast_to(V,(H,Wd))
def samp(img,u,v):
    h,w,_=img.shape; u=np.clip(u,0,w-1.001); v=np.clip(v,0,h-1.001); x0=u.astype(int); y0=v.astype(int); fx=(u-x0)[...,None]; fy=(v-y0)[...,None]
    return img[y0,x0]*(1-fx)*(1-fy)+img[y0,x0+1]*fx*(1-fy)+img[y0+1,x0]*(1-fx)*fy+img[y0+1,x0+1]*fx*fy
col=samp(BM,U,V)/255
land=e>0.5
# s2 detail (high-pass luminance) only where s2 looks valid
s=s2.astype(np.float32)/255; L=s.mean(2)
blur=np.asarray(Image.fromarray((L*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)/255
hp=L-blur
sat=s.max(2)-s.min(2)
valid=(L<0.62)&(sat>0.03)
valid=np.asarray(Image.fromarray((valid*255).astype(np.uint8)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(5))).astype(np.float32)/255
detail=np.clip(hp*1.6,-0.15,0.15)*valid*land
# hillshade
lat_c=lat.mean(); pxm=40075016*np.cos(np.radians(lat_c))/n
gy,gx=np.gradient(np.maximum(e,0),pxm); slope=np.arctan(2.0*np.hypot(gx,gy)); asp=np.arctan2(-gx,gy)
az,alt=np.radians(315),np.radians(40); hs=np.clip(np.sin(alt)*np.cos(slope)+np.cos(alt)*np.sin(slope)*np.cos(az-asp),0,1)
g=col.mean(2,keepdims=True); col=np.clip(g+(col-g)*1.35,0,1)          # saturation
col=col*np.array([1.02,1.04,0.97])
lc=np.clip(col*(0.50+0.72*hs[...,None])+detail[...,None],0,1)
# ocean: deepen + teal, shallow near coast lighter
oc=np.clip(col*np.array([0.78,1.02,1.12])+np.array([0,0.02,0.05]),0,1)
out=np.where(land[...,None],lc,oc)
Image.fromarray((out*255).astype(np.uint8)).save(f"{name}.jpg",quality=93)
x0=b[0]*256/n*2*np.pi-np.pi; x1=(b[2]+1)*256/n*2*np.pi-np.pi; y0=np.pi-b[1]*256/n*2*np.pi; y1=np.pi-(b[3]+1)*256/n*2*np.pi
json.dump(dict(x0=x0,x1=x1,ytop=y0,ybot=y1,w=Wd,h=H,z=z),open(f"{name}.json","w")); print(name,out.shape)
