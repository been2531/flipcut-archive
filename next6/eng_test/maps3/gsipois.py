"""gsipois.py name ref out [thr] [NC] : gradient-domain GSI sheet-seam removal.
Seam segments (gsifix2 detector) -> zero the image gradient across them (+-4 px) -> screened-Poisson
reintegration (DCT, Neumann) anchored at very low frequency (mu) to the seamless GSI z12/13 reference.
Blocks of another flight are levelled into their surroundings; texture is untouched elsewhere."""
import sys,json,numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.fft import dctn,idctn
Image.MAX_IMAGE_PIXELS=None
src=open(__file__.replace("gsipois.py","gsifix2.py")).read()
seg_src=src[src.index("def blur"):src.index("vs=segs(Y)")]
name,ref,out=sys.argv[1:4]; thr=float(sys.argv[4]) if len(sys.argv)>4 else 0.05
sys.argv=sys.argv[:6]; exec(seg_src)
j=json.load(open(name+".json")); a=np.asarray(Image.open(name+".jpg").convert("RGB")).astype(np.float32); H,W=a.shape[:2]
jr=json.load(open(ref+".json")); r=Image.open(ref+".jpg").convert("RGB")
sx=(j["x1"]-j["x0"])/W*jr["w"]/(jr["x1"]-jr["x0"]); ox=(j["x0"]-jr["x0"])/(jr["x1"]-jr["x0"])*jr["w"]
sy=(j["ytop"]-j["ybot"])/H*jr["h"]/(jr["ytop"]-jr["ybot"]); oy=(jr["ytop"]-j["ytop"])/(jr["ytop"]-jr["ybot"])*jr["h"]
R=np.asarray(r.transform((W,H),Image.AFFINE,(sx,0,ox,0,sy,oy),resample=Image.BILINEAR)).astype(np.float32); del r
L=np.log(a+8.0); del a
Y=nd.gaussian_filter(L.mean(-1),1.0)
vs=segs(Y); hs=segs(Y.T); print(name,"segments v",len(vs),"h",len(hs),flush=True)
mx=np.ones((H,W),np.float32); my=np.ones((H,W),np.float32); P=4
for x,y0,y1 in vs: mx[y0:y1,max(0,x-P):x+P]=0
for y,x0,x1 in hs: my[max(0,y-P):y+P,x0:x1]=0
mx=nd.uniform_filter(mx,3); my=nd.uniform_filter(my,3)   # soft mask
S=float(sys.argv[6]) if len(sys.argv)>6 else 1500.0; mu=1.0/S**2
iy=np.arange(H,dtype=np.float32)[:,None]; ix=np.arange(W,dtype=np.float32)[None,:]
lam=(2*np.cos(np.pi*iy/H)-2)+(2*np.cos(np.pi*ix/W)-2)
den=(mu-lam).astype(np.float32); del lam
o=np.zeros((H,W,3),np.float32)
for c in range(3):
    u=L[...,c]; gx=np.zeros_like(u); gy=np.zeros_like(u)
    gx[:,:-1]=(u[:,1:]-u[:,:-1])*mx[:,:-1]; gy[:-1]=(u[1:]-u[:-1])*my[:-1]
    div=gx.copy(); div[:,1:]-=gx[:,:-1]; d2=gy.copy(); d2[1:]-=gy[:-1]; div+=d2
    T=nd.gaussian_filter(np.log(R[...,c]+8.0),S/6)   # seamless reference, very low-pass
    rhs=mu*T-div
    o[...,c]=idctn(dctn(rhs,norm="ortho",workers=4)/den,norm="ortho",workers=4)
    print("ch",c,flush=True)
img=Image.fromarray(np.clip(np.exp(o)-8.0+0.5,0,255).astype(np.uint8))
img.save(out+".jpg",quality=93); json.dump(j,open(out+".json","w"))
json.dump(dict(v=vs,h=hs,thr=thr),open(out+"_seams.json","w"))
img.resize((1024,int(1024*H/W))).save(f"/tmp/{out}_prev.jpg")
