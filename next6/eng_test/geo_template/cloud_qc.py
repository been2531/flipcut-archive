"""cloud_qc.py — lesson r: cloud patches over land in map layers.
cloud_frac(layer) -> fraction of the layer covered by bright, low-saturation blobs (S2 cloud remnants / haze) that are not water.
CLI: python cloud_qc.py layer [layer...]  (names under maps3/, without .jpg); writes nothing."""
import sys,numpy as np
from PIL import Image
from scipy import ndimage as nd
MAPS="/workspace/next6/eng_test/maps3"
def mask(name,maxdim=1024):
    im=Image.open(f"{MAPS}/{name}.jpg").convert("RGB"); k=maxdim/max(im.size)
    a=np.asarray(im.resize((max(8,int(im.size[0]*k)),max(8,int(im.size[1]*k))),Image.BILINEAR)).astype(float)/255
    mx=a.max(2); mn=a.min(2); s=(mx-mn)/np.maximum(mx,1e-6)
    m=(mx>0.74)&(s<0.17)
    m=nd.binary_opening(m,iterations=1); lb,n=nd.label(m)
    if n:
        sz=nd.sum(m,lb,range(1,n+1)); keep=np.isin(lb,1+np.where(np.asarray(sz)>=max(25,m.size*4e-5))[0]); m=m&keep
    return m
def cloud_frac(name): return float(mask(name).mean())
if __name__=="__main__":
    for n in sys.argv[1:]: print(n,round(cloud_frac(n)*100,2),"%")
