"""Remove Esri near-shore dark halos, dark tile blocks and the grey haze blob from diom13_hr -> diom13_fx (box-only fix, v14)."""
import json,shutil,numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi
S="/workspace/next6/eng_test/maps3/"
a=np.asarray(Image.open(S+"diom13_hr.jpg").convert("RGB")).astype(np.float32); Hh,Ww=a.shape[:2]
l=a.mean(2)
j=json.load(open(S+"diom13_hr.json"))
land=l>45
lab,n=ndi.label(land); sizes=ndi.sum(land,lab,range(1,n+1))
import math
def pix(lon,lat):
    x=math.radians(lon); y=math.log(math.tan(math.pi/4+math.radians(lat)/2))
    return int((x-j["x0"])/(j["x1"]-j["x0"])*Ww), int((j["ytop"]-y)/(j["ytop"]-j["ybot"])*Hh)
ids=set()
for c in ((-169.058,65.782),(-168.925,65.754)):
    px,py=pix(*c); win=lab[py-40:py+40,px-40:px+40]; v=np.bincount(win[win>0].ravel()); ids.add(int(np.argmax(v)))
print("island ids",ids,[sizes[i-1] for i in ids])
big=np.isin(lab,list(ids))
rock=(l>110)&~big                                    # Fairway Rock core (tiny real rock) - keep a few px
rock=ndi.binary_opening(rock,iterations=1)
keep=ndi.binary_dilation(big,iterations=2)|rock
normal=(l>20)&(l<34)&~ndi.binary_dilation(land,iterations=40)
sig=80
num=np.stack([ndi.gaussian_filter(a[...,c]*normal,sig) for c in range(3)],-1); den=ndi.gaussian_filter(normal.astype(np.float32),sig)[...,None]
med=np.median(a[normal],axis=0); eps=0.03
sea=(num+eps*med)/(den+eps)
rng=np.random.default_rng(3); tex=ndi.gaussian_filter(rng.normal(0,1,(Hh,Ww)),1.5)*1.6
sea=sea+tex[...,None]
m=ndi.gaussian_filter(keep.astype(np.float32),2.0)[...,None]
out=np.clip(a*m+sea*(1-m),0,255).astype(np.uint8)
Image.fromarray(out).save(S+"diom13_fx.jpg",quality=93)
j2=dict(j); json.dump(j2,open(S+"diom13_fx.json","w"))
print("ok",n,sorted(sizes)[-4:])
