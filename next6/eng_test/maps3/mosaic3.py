import glob,re,numpy as np,sys,json
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS=None
z=int(sys.argv[1]); name=sys.argv[2]
def load(src,ext):
    fs=glob.glob(f"tiles/{src}/{z}/*.{ext}"); xy=[tuple(map(int,re.findall(r"(\d+)_(\d+)",f)[0])) for f in fs]
    if len(sys.argv)>=7:
        import math
        b_=list(map(float,sys.argv[3:7])); X0=int((b_[0]+180)/360*2**z); X1=int((b_[2]+180)/360*2**z)
        tyf=lambda la:int((1-math.log(math.tan(math.radians(la))+1/math.cos(math.radians(la)))/math.pi)/2*2**z); Y0=tyf(b_[3]); Y1=tyf(b_[1])
        k=[(f,p) for f,p in zip(fs,xy) if X0<=p[0]<=X1 and Y0<=p[1]<=Y1]; fs=[q[0] for q in k]; xy=[q[1] for q in k]
    x0=min(a for a,b in xy); y0=min(b for a,b in xy); x1=max(a for a,b in xy); y1=max(b for a,b in xy)
    out=np.zeros(((y1-y0+1)*256,(x1-x0+1)*256,3),np.uint8)
    for f,(x,y) in zip(fs,xy): out[(y-y0)*256:(y-y0+1)*256,(x-x0)*256:(x-x0+1)*256]=np.asarray(Image.open(f).convert("RGB"))
    return out,(x0,y0,x1,y1)
def box1(a,k,ax):
    k=max(1,int(k)); 
    if k<=1: return a
    pad=[(0,0)]*a.ndim; pad[ax]=(k//2+1,k-k//2); p=np.pad(a,pad,mode="edge"); c=np.cumsum(p,axis=ax,dtype=np.float64)
    n=a.shape[ax]; sl=lambda s,e:tuple(slice(s,e) if i==ax else slice(None) for i in range(a.ndim))
    return ((c[sl(k,k+n)]-c[sl(0,n)])/k).astype(np.float32)
def gblur(a,r):
    a=a.astype(np.float32); k=int(round(r*1.7))
    for _ in range(3): a=box1(box1(a,k,0),k,1)
    return a
s2,b=load("s2","jpg"); dem,_=load("dem","png")
H,Wd=dem.shape[:2]; n=256*2**z
e=dem[...,0].astype(np.float32)*256+dem[...,1]+dem[...,2]/256-32768
px=(np.arange(Wd)+0.5+b[0]*256)/n*360-180; py=(np.arange(H)+0.5+b[1]*256)/n
lat=np.degrees(np.arctan(np.sinh(np.pi*(1-2*py))))
BM=np.asarray(Image.open("/workspace/next6/eng_test/b1/data/bm_asia_120ppd.jpg").convert("RGB")).astype(np.float32)
INASIA=(px.min()>100 and px.max()<150 and lat.min()>15 and lat.max()<55)
U=np.broadcast_to((px[None,:]-100)*120,(H,Wd)); V=np.broadcast_to((55-lat[:,None])*120,(H,Wd))
def samp(img,u,v):
    h,w,_=img.shape; u=np.clip(u,0,w-1.001); v=np.clip(v,0,h-1.001); x0=u.astype(int); y0=v.astype(int); fx=(u-x0)[...,None]; fy=(v-y0)[...,None]
    return img[y0,x0]*(1-fx)*(1-fy)+img[y0,x0+1]*fx*(1-fy)+img[y0+1,x0]*(1-fx)*fy+img[y0+1,x0+1]*fx*fy
bm=samp(BM,U,V)/255
if z<9 or not INASIA:
    G=np.asarray(Image.open("/workspace/next6/eng_test/b1/data/bm_5400.jpg").convert("RGB")).astype(np.float32)
    bm=samp(G,np.broadcast_to((px[None,:]+180)*15,(H,Wd)),np.broadcast_to((90-lat[:,None])*15,(H,Wd)))/255
land=(e>0.5).astype(np.float32)
s=s2.astype(np.float32)/255; L=s.mean(2); sat=s.max(2)-s.min(2)
valid=np.ones_like(L) if z<=4 else ((((L<0.80)|(sat>0.06)) if z>=10 else ((L<0.58)&(sat>0.035))) if z>=9 else ~((L>0.6)&(sat<0.12))).astype(np.float32)*(L>0.03)   # z>=10: urban grey is valid land (only bright neutral cloud is filled)
valid=valid if z<=4 else np.asarray(Image.fromarray((valid*255).astype(np.uint8)).filter(ImageFilter.MinFilter(7))).astype(np.float32)/255
vl=valid*land
fill=s.copy()
for R in (int(12*2**(z-9)) or 2,int(40*2**(z-9)) or 4,int(120*2**(z-9)) or 8):
    num=gblur(s*vl[...,None],R); den=gblur(vl,R)[...,None]
    est=num/np.maximum(den,1e-4); ok=(den>0.02)
    if R==(int(12*2**(z-9)) or 2): fill=np.where(ok,est,np.nan)
    else: fill=np.where(np.isnan(fill)&ok,est,fill)
mean_land=(s*vl[...,None]).sum((0,1))/max(1,vl.sum())
fill=np.where(np.isnan(fill),mean_land,fill)
vf=gblur(valid,1.5)[...,None]
landc=np.clip(s*vf+fill*(1-vf),0,1)
lat_c=lat.mean(); pxm=40075016*np.cos(np.radians(lat_c))/n
gy,gx=np.gradient(np.maximum(e,0),pxm); slope=np.arctan(1.8*np.hypot(gx,gy)); asp=np.arctan2(-gx,gy)
az,alt=np.radians(315),np.radians(40); hs=np.clip(np.sin(alt)*np.cos(slope)+np.cos(alt)*np.sin(slope)*np.cos(az-asp),0,1)
g=landc.mean(2,keepdims=True); landc=np.clip(g+(landc-g)*1.15,0,1)
landc=np.clip(landc*(0.62+0.62*hs[...,None])*1.08,0,1)
# ocean from BM bathymetry, toned to deep teal-navy
g=bm.mean(2,keepdims=True); oc=g+(bm-g)*0.55
oc=np.clip(oc*np.array([0.55,0.85,1.0])+np.array([0.02,0.06,0.10]),0,1)
# shallow-water glow near coast
coast=gblur(land,6*2**(z-9) if z>=9 else 2)
oc=np.clip(oc+np.array([0.05,0.16,0.16])*np.clip(coast*2.5,0,1)[...,None]*(1-land[...,None]),0,1)
lm=gblur(land,0.8)[...,None]
out=landc*lm+oc*(1-lm)
Image.fromarray((out*255).astype(np.uint8)).save(f"{name}.jpg",quality=93)
x0=b[0]*256/n*2*np.pi-np.pi; x1=(b[2]+1)*256/n*2*np.pi-np.pi; y0=np.pi-b[1]*256/n*2*np.pi; y1=np.pi-(b[3]+1)*256/n*2*np.pi
json.dump(dict(x0=x0,x1=x1,ytop=y0,ybot=y1,w=Wd,h=H,z=z),open(f"{name}.json","w")); print(name,out.shape)
Image.fromarray((out*255).astype(np.uint8)).resize((Wd//4,H//4)).save(f"/tmp/{name}_p3.jpg")
