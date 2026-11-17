"""gsifix.py name ref [out] : remove GSI aerial map-sheet tone seams (axis-aligned blocks of different flights/years).
1. detect seam lines: per 256-px chunk, signed mean step across each column/row (texture averages out, a sheet edge persists);
2. grid cells from the union of seam lines; 3. per cell & channel, log-offset that matches the cell to the seam-free reference
(GSI z12/z13 Landsat-based seamless layer resampled to this grid, low-pass); 4. offsets feathered (sigma 6 px) -> no steps.
Writes <out>.jpg/json (same extent) + <out>_seams.json."""
import sys,json,math,numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
name,ref=sys.argv[1],sys.argv[2]; out=sys.argv[3] if len(sys.argv)>3 else name+"_fx"
j=json.load(open(name+".json")); a=np.asarray(Image.open(name+".jpg").convert("RGB")).astype(np.float32); H,W=a.shape[:2]
jr=json.load(open(ref+".json")); r=Image.open(ref+".jpg").convert("RGB")
# resample ref onto this grid (affine in mercator)
sx=(j["x1"]-j["x0"])/W*jr["w"]/(jr["x1"]-jr["x0"]); ox=(j["x0"]-jr["x0"])/(jr["x1"]-jr["x0"])*jr["w"]
sy=(j["ytop"]-j["ybot"])/H*jr["h"]/(jr["ytop"]-jr["ybot"]); oy=(jr["ytop"]-j["ytop"])/(jr["ytop"]-jr["ybot"])*jr["h"]
R=np.asarray(r.transform((W,H),Image.AFFINE,(sx,0,ox,0,sy,oy),resample=Image.BILINEAR)).astype(np.float32)
def box(x,k,ax):
    c=np.cumsum(np.pad(x,[(k+1,k) if i==ax else (0,0) for i in range(x.ndim)],mode="edge"),axis=ax,dtype=np.float64)
    n=x.shape[ax]; return ((np.take(c,np.arange(2*k+1,2*k+1+n),axis=ax)-np.take(c,np.arange(n),axis=ax))/(2*k+1)).astype(np.float32)
def blur(x,s):
    k=max(1,int(round(s*0.9)))
    for _ in range(3): x=box(box(x,k,0),k,1)
    return x
L=np.log(a+8.0); LR=np.log(R+8.0); Y=L.mean(-1)
def seams(Y,axis,thr,chunk=256,band=6):
    # axis=1: vertical seams (steps along x)
    Z=Y if axis==1 else Y.T; h,w=Z.shape; hits={}
    left=box(Z,band//2,1); 
    st=np.zeros((h,w),np.float32); st[:,band:w-band]=left[:,2*band:]-left[:,:w-2*band]   # step at column x: mean(right) - mean(left)
    for c0 in range(0,h-chunk//2,chunk//2):
        m=st[c0:c0+chunk].mean(0); am=np.abs(m)
        for x in np.where((am>thr)&(am>=np.maximum.reduce([np.roll(am,k) for k in range(-3,4)])))[0]:
            if band*2<x<w-band*2: hits.setdefault(int(x),[]).append(float(m[x]))
    # keep lines hit in >= 2 chunks (long straight steps), merge within 4 px
    xs=sorted(x for x,v in hits.items() if len(v)>=3); out=[]
    for x in xs:
        if out and x-out[-1]<=4: continue
        out.append(x)
    return out,{x:float(np.sum(np.abs(hits[x]))) for x in out}
thr=float(sys.argv[4]) if len(sys.argv)>4 else 0.035
vx,vn=seams(Y,1,thr); hy,hn=seams(Y,0,thr)
print(name,"vertical seams",len(vx),vx[:20],"horizontal",len(hy),hy[:20])
def thin(v,hits,n,mn=120):
    o=[]
    for x in sorted(v,key=lambda q:-hits[q]):
        if x<mn//2 or x>n-mn//2: continue
        if any(abs(x-q)<mn for q in o): continue
        o.append(x)
    return sorted(o)
vx=thin(vx,vn,W); hy=thin(hy,hn,H); print("thinned",vx,hy)
X=[0]+vx+[W]; Yb=[0]+hy+[H]; nx,ny=len(X)-1,len(Yb)-1; idx=lambda i,k:k*nx+i
lo=blur(L,1.5); lr=blur(LR,8.0); l8=blur(L,8.0); B=10
rows=[]; rhs=[]
def band(y0,y1,x0,x1): return np.median(lo[y0:y1,x0:x1].reshape(-1,3),0)
for k in range(ny):
    for i in range(nx):
        x0,x1,y0,y1=X[i],X[i+1],Yb[k],Yb[k+1]
        if i+1<nx:   # vertical boundary at x1 between cell (i,k) and (i+1,k): require lo_left+o_a == lo_right+o_b
            st=band(y0,y1,x1+2,x1+2+B)-band(y0,y1,x1-2-B,x1-2); rows.append((idx(i,k),idx(i+1,k),1.0)); rhs.append(st)
        if k+1<ny:
            st=band(y1+2,y1+2+B,x0,x1)-band(y1-2-B,y1-2,x0,x1); rows.append((idx(i,k),idx(i,k+1),1.0)); rhs.append(st)
nc=nx*ny; lam=0.02
A=np.zeros((len(rows)+nc,nc)); bb=np.zeros((len(rows)+nc,3))
for r_,(a_,b_,w_) in enumerate(rows): A[r_,a_]=1; A[r_,b_]=-1; bb[r_]=rhs[r_]       # o_a - o_b = step(b - a)
for k in range(ny):
    for i in range(nx):
        c=idx(i,k); x0,x1,y0,y1=X[i],X[i+1],Yb[k],Yb[k+1]
        A[len(rows)+c,c]=lam; bb[len(rows)+c]=lam*np.median((lr[y0:y1,x0:x1]-l8[y0:y1,x0:x1]).reshape(-1,3),0)
sol=np.linalg.lstsq(A,bb,rcond=None)[0]
off=np.zeros_like(L)
for k in range(ny):
    for i in range(nx): off[Yb[k]:Yb[k+1],X[i]:X[i+1]]=sol[idx(i,k)]
off=blur(off,5.0)
o=np.exp(L+off)-8.0
Image.fromarray(np.clip(o+0.5,0,255).astype(np.uint8)).save(out+".jpg",quality=93); json.dump(j,open(out+".json","w"))
json.dump(dict(vertical=vn,horizontal=hn,thr=thr),open(out+"_seams.json","w"))
Image.fromarray(np.clip(o+0.5,0,255).astype(np.uint8)).resize((1024,int(1024*H/W))).save(f"/tmp/{out}_prev.jpg")
