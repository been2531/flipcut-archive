"""gsifix2.py name ref out [thr] : GSI aerial sheet-seam removal by REGION barriers.
Detect axis-aligned step SEGMENTS (per 128-px chunk, line must recur in >=3 chunks), draw them as barriers,
label the connected regions they enclose (a block of another flight becomes its own region, partial seams too),
solve per-region log-colour offsets so the median step across every barrier between two regions is zero
(+ weak anchor to the seamless GSI z12/13 reference), feather, apply."""
import sys,json,numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import lsqr
Image.MAX_IMAGE_PIXELS=None
name,ref,out=sys.argv[1:4]; thr=float(sys.argv[4]) if len(sys.argv)>4 else 0.04
j=json.load(open(name+".json")); a=np.asarray(Image.open(name+".jpg").convert("RGB")).astype(np.float32); H,W=a.shape[:2]
jr=json.load(open(ref+".json")); r=Image.open(ref+".jpg").convert("RGB")
sx=(j["x1"]-j["x0"])/W*jr["w"]/(jr["x1"]-jr["x0"]); ox=(j["x0"]-jr["x0"])/(jr["x1"]-jr["x0"])*jr["w"]
sy=(j["ytop"]-j["ybot"])/H*jr["h"]/(jr["ytop"]-jr["ybot"]); oy=(jr["ytop"]-j["ytop"])/(jr["ytop"]-jr["ybot"])*jr["h"]
R=np.asarray(r.transform((W,H),Image.AFFINE,(sx,0,ox,0,sy,oy),resample=Image.BILINEAR)).astype(np.float32)
L=np.log(a+8.0); LR=np.log(R+8.0); Y=L.mean(-1)
def blur(x,s): return nd.gaussian_filter(x,[s,s]+[0]*(x.ndim-2))
CH=128; band=6; NC=int(sys.argv[5]) if len(sys.argv)>5 else 4
def segs(Z):
    h,w=Z.shape; m=nd.uniform_filter1d(Z,band,axis=1)
    st=np.zeros((h,w),np.float32); st[:,band:w-band]=m[:,2*band:]-m[:,:w-2*band]
    hits={}
    for c0 in range(0,h,CH//2):
        mm=st[c0:c0+CH].mean(0); am=np.abs(mm); pk=am>=nd.maximum_filter1d(am,7)
        for x in np.where((am>thr)&pk)[0]:
            if 2*band<x<w-2*band: hits.setdefault(int(x),[]).append((c0,min(h,c0+CH),float(mm[x])))
    # strongest columns first, absorb hits within +-3 px (no chaining)
    score={x:sum(abs(h_[2]) for h_ in v) for x,v in hits.items()}; used=set(); out=[]
    for xb in sorted(score,key=lambda x:-score[x]):
        if xb in used: continue
        g=[x for x in range(xb-3,xb+4) if x in hits and x not in used]; used.update(g)
        hs=[h_ for x in g for h_ in hits[x]]
        if len({h_[0] for h_ in hs})<3: continue
        for sg in (1,-1):
            cs=sorted({h_[0] for h_ in hs if h_[2]*sg>0})
            runs=[]
            for c in cs:
                if runs and c-runs[-1][1]<=CH//2: runs[-1][1]=c+CH//2; runs[-1][2]+=1
                else: runs.append([c,c+CH//2,1])
            for r0,r1,nc in runs:
                if nc>=NC: out.append((xb,max(0,r0-CH//4),min(h,r1+CH//2+CH//4)))
    return out
vs=segs(Y); hs=segs(Y.T)
print(name,"segments v",len(vs),"h",len(hs))
bar=np.zeros((H,W),bool)
for x,y0,y1 in vs: bar[y0:y1,x]=True
for y,x0,x1 in hs: bar[y,x0:x1]=True
lab,n=nd.label(~bar); print("regions",n)
# assign barrier px to nearest region
_,(iy,ix)=nd.distance_transform_edt(lab==0,return_indices=True); lab=lab[iy,ix]-1
lo=blur(L,1.5); G=4; B=10
pairs={}
def add(la,lb,va,vb):
    for p,q,u,v in zip(la,lb,va,vb):
        if p!=q: pairs.setdefault((min(p,q),max(p,q)),[]).append((v-u) if p<q else (u-v))
for x,y0,y1 in vs:
    if x-G-B<0 or x+G+B>=W: continue
    ys=np.arange(y0,y1,2); la=lab[ys,x-G-B//2]; lb=lab[ys,x+G+B//2]
    va=lo[ys,x-G-B:x-G].mean(1); vb=lo[ys,x+G:x+G+B].mean(1); add(la,lb,va,vb)
for y,x0,x1 in hs:
    if y-G-B<0 or y+G+B>=H: continue
    xs_=np.arange(x0,x1,2); la=lab[y-G-B//2,xs_]; lb=lab[y+G+B//2,xs_]
    va=lo[y-G-B:y-G,xs_].mean(0); vb=lo[y+G:y+G+B,xs_].mean(0); add(la,lb,va,vb)
rows=[];cols=[];vals=[];rhs=[];k=0
for (p,q),v in pairs.items():
    if len(v)<20: continue
    w=np.sqrt(len(v)); s=np.median(np.array(v),0)  # o_p - o_q = step  (q side minus p side) -> o_p+lo_p = o_q+lo_q
    rows+= [k,k]; cols+=[p,q]; vals+=[w,-w]; rhs.append(w*s); k+=1
l8=blur(L,8.0); lr=blur(LR,8.0); D=(lr-l8).reshape(-1,3); fl=lab.reshape(-1)
cnt=np.bincount(fl,minlength=n)
lam=0.02
anc=np.stack([nd.median(D[:,c],fl,np.arange(n)) for c in range(3)],1) if n<4000 else np.stack([np.bincount(fl,D[:,c],n)/np.maximum(cnt,1) for c in range(3)],1)
for i in range(n):
    w=lam*np.sqrt(max(cnt[i],1)/1e4); rows.append(k); cols.append(i); vals.append(w); rhs.append(w*anc[i]); k+=1
A=coo_matrix((vals,(rows,cols)),shape=(k,n)).tocsr(); rhs=np.array(rhs)
sol=np.stack([lsqr(A,rhs[:,c],atol=1e-8,btol=1e-8,iter_lim=20000)[0] for c in range(3)],1)
print("pairs",len(pairs),"offset range",sol.min(0).round(3),sol.max(0).round(3))
off=sol[lab]; off=blur(off,4.0)
o=np.exp(L+off)-8.0; img=Image.fromarray(np.clip(o+0.5,0,255).astype(np.uint8))
img.save(out+".jpg",quality=93); json.dump(j,open(out+".json","w"))
json.dump(dict(v=vs,h=hs,thr=thr,regions=int(n)),open(out+"_seams.json","w"))
img.resize((1024,int(1024*H/W))).save(f"/tmp/{out}_prev.jpg")
