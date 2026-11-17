"""seamfix.py name lat1[,lat2..] -> name_sf.jpg/json : tone-match imagery north of each map-sheet seam latitude
to the imagery just south of it (per-channel mean/std, locally per 384-px column block, smoothed), feathered."""
import sys,json,math,numpy as np
from PIL import Image,ImageFilter; Image.MAX_IMAGE_PIXELS=None
name=sys.argv[1]; lats=sorted(map(float,sys.argv[2].split(",")))
j=json.load(open(f"{name}.json")); a=np.asarray(Image.open(f"{name}.jpg").convert("RGB")).astype(np.float32)
H,W=a.shape[:2]
def row(lat):
    my=math.log(math.tan(math.pi/4+math.radians(lat)/2)); return int(round((j["ytop"]-my)/(j["ytop"]-j["ybot"])*H))
for lat in lats:
    r=row(lat)
    if r<20 or r>H-20: continue
    band=min(600,r,H-r); B=384; nb=max(1,W//B)
    gain=np.zeros((nb,3)); off=np.zeros((nb,3))
    for b in range(nb):
        x0=b*B; x1=W if b==nb-1 else (b+1)*B
        n=a[r-band:r,x0:x1].reshape(-1,3); s=a[r:r+band,x0:x1].reshape(-1,3)
        g=s.std(0)/np.maximum(n.std(0),1); g=np.clip(g,0.75,1.35); gain[b]=g; off[b]=s.mean(0)-n.mean(0)*g
    # smooth across blocks and expand to columns
    xs=(np.arange(nb)+0.5)*B; cols=np.arange(W)
    G=np.stack([np.interp(cols,xs,gain[:,c]) for c in range(3)],1); O=np.stack([np.interp(cols,xs,off[:,c]) for c in range(3)],1)
    w=np.clip((r-np.arange(H))/40.0+0.5,0,1)[:,None,None]     # 1 north of seam, feather 40 px
    corr=a*G[None]+O[None]
    a=a*(1-w)+corr*w
    print(name,"seam",lat,"row",r,"gain",gain.mean(0).round(2),"off",off.mean(0).round(1))
Image.fromarray(a.clip(0,255).astype(np.uint8)).save(f"{name}_sf.jpg",quality=93); json.dump(j,open(f"{name}_sf.json","w"))
