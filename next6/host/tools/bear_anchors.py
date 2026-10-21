#!/workspace/venv-rembg/bin/python
"""Estimate per-pose anchors for the 반창곰 cut-outs (poses/cut/Pxx.png) -> anchors JSON (normalised 0..1 to each image).
usage: bear_anchors.py CUT_DIR OUT.json [--overrides overrides.json]
Detects the beige band-aid X (top beige blob) and the cream muzzle (largest beige blob below it) from colour + alpha:
  head {x,y,rot,w}: centre of the band-aid X, head tilt (muzzle->X direction, deg, + = clockwise), X width (fraction of image W)
  face [x,y,w,h]  : eyes+muzzle box;  muzzle {cx,cy,w}
  foot [x,y]      : bottom contact (centre of lowest 2% alpha rows)
  hand {x,y,rot}  : prop slot; pose-specific rules (P04 fingertip, P11 finger top, P07 right palm), else right side mid
  heightFrac      : on-screen height so the bear keeps ONE pixel scale across poses (normalised by X+muzzle size)
Overrides JSON (same shape, partial) is merged last for hand-fixed values."""
import json, sys, math, argparse, numpy as np
from PIL import Image
from scipy import ndimage
ap=argparse.ArgumentParser(); ap.add_argument("cut"); ap.add_argument("out"); ap.add_argument("--overrides"); ap.add_argument("--base",type=float,default=0.55)
a=ap.parse_args()
res={}; scale={}
for i in range(1,13):
    n=f"P{i:02d}"; im=np.array(Image.open(f"{a.cut}/{n}.png")).astype(int); H,W=im.shape[:2]; A=im[...,3]
    r,g,b=im[...,0],im[...,1],im[...,2]
    beige=(A>200)&(r>190)&(r-b>20)&(r-b<80)&(r>g)&(g>b)
    beige=ndimage.binary_closing(beige,iterations=6)
    lab,nl=ndimage.label(beige); idx=range(1,nl+1)
    sz=np.array(ndimage.sum(beige,lab,idx)); cm=ndimage.center_of_mass(beige,lab,idx)
    big=[k for k in np.argsort(-sz)[:3] if sz[k]>3000]
    big.sort(key=lambda k:cm[k][0])           # top -> bottom
    xk,mk=big[0],max(big[1:],key=lambda k:sz[k])
    if n=="P08": xk,mk=sorted(big[:2],key=lambda k:-cm[k][1])[0],[k for k in big if k!=sorted(big[:2],key=lambda k:-cm[k][1])[0]][0]
    X=lab==xk+1; M=lab==mk+1
    xy,xx=np.nonzero(X); my,mx=np.nonzero(M)
    hx,hy=xx.mean(),xy.mean(); mcx,mcy=mx.mean(),my.mean()
    rot=math.degrees(math.atan2(hx-mcx,mcy-hy))          # 0 = upright; + = head leans right (clockwise)
    # X width measured along the head axis (rotate points)
    t=math.radians(rot); u=(xx-hx)*math.cos(t)+(xy-hy)*math.sin(t)
    xw=(np.percentile(u,99)-np.percentile(u,1))
    mw=mx.max()-mx.min()
    # face box: from below band-aid to muzzle bottom (axis-aligned; fine for upright poses)
    fx0=min(mx.min(),mcx-mw*0.75); fx1=max(mx.max(),mcx+mw*0.75); fy0=hy+(mcy-hy)*0.35; fy1=my.max()
    ys,xs=np.nonzero(A>128); bot=ys.max(); low=xs[ys>=bot-0.02*H]
    foot=[float(np.median(low))/W, float(bot)/H]
    if n=="P08": foot=[0.5,float(bot)/H]       # lying: whole body is the contact; centre it
    hand={"x":0.80,"y":0.50,"rot":-10}
    if n=="P04":                                  # pointing finger up-right: extreme of (x - y)
        k=np.argmax(xs-ys); hand={"x":xs[k]/W,"y":ys[k]/H,"rot":-35}
    elif n=="P11":                                # raised index finger on frame-right: topmost alpha with x>0.7W
        sel=(xs>0.8*W)&(ys>0.12*H)&(ys<0.6*H); k=np.argmin(np.where(sel,ys,1e9)); hand={"x":xs[k]/W,"y":ys[k]/H,"rot":0}
    elif n=="P07":                                # palms up: rightmost alpha point in the middle band
        sel=(ys>0.45*H)&(ys<0.8*H); k=np.argmax(np.where(sel,xs,-1)); hand={"x":(xs[k]-0.06*W)/W,"y":(ys[k]-0.02*H)/H,"rot":0}
    scale[n]=math.sqrt(X.sum()+M.sum())/H                # character size unit per image height
    res[n]={"head":{"x":hx/W,"y":hy/H,"rot":round(rot,1),"w":xw/W},
            "face":[fx0/W,fy0/H,(fx1-fx0)/W,(fy1-fy0)/H],
            "muzzle":{"cx":mcx/W,"cy":mcy/H,"w":mw/W},
            "foot":foot,"hand":hand,"_px":[W,H]}
stand=[scale[k] for k in scale if k!="P08"]; ref=float(np.median(stand))
for n,v in res.items():
    v["heightFrac"]=a.base*ref/scale[n]
# band-aid unit: same ON-SCREEN size in every pose (per-pose X detection is noisy, e.g. P10 merges the X with an ear)
ons={n:v["head"]["w"]*v["_px"][0]*v["heightFrac"]/v["_px"][1] for n,v in res.items()}   # X width / frame height
r_med=float(np.median([ons[n] for n in ons if n!="P08"]))
for n,v in res.items():
    v["head"]["wMeas"]=v["head"]["w"]; v["head"]["w"]=r_med*v["_px"][1]/v["heightFrac"]/v["_px"][0]
    v["eyes"]=[]          # real poses: no lid-patch blinks (eyes differ per pose); see README
    v["mouth"]={"cx":v["muzzle"]["cx"],"cy":v["muzzle"]["cy"]+0.02,"w":v["muzzle"]["w"]*0.4}
    v["bodyColor"]="#9ED9C3"
if a.overrides:
    for n,o in json.load(open(a.overrides)).items():
        for k,val in o.items():
            if isinstance(val,dict) and isinstance(res[n].get(k),dict): res[n][k].update(val)
            else: res[n][k]=val
def rnd(o):
    if isinstance(o,float): return round(o,4)
    if isinstance(o,dict): return {k:rnd(v) for k,v in o.items()}
    if isinstance(o,list): return [rnd(v) for v in o]
    return o
res=rnd(res); json.dump(res,open(a.out,"w"),indent=1)
for n,v in res.items(): print(n,"head",v["head"],"hf",v["heightFrac"],"hand",v["hand"])
