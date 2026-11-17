"""decloud.py layer [out] — lesson r: paint out S2 cloud remnants in a map layer (cloud_qc mask, dilated) by normalized-convolution
fill from the surrounding clear land at several scales + a little of the original luminance texture. Writes maps3/<out or layer>.jpg."""
import sys,numpy as np
from PIL import Image
from scipy import ndimage as nd
import cloud_qc as C
n=sys.argv[1]; out=sys.argv[2] if len(sys.argv)>2 else n
im=np.asarray(Image.open(f"{C.MAPS}/{n}.jpg").convert("RGB")).astype(np.float32)/255
m=C.mask(n); m=np.asarray(Image.fromarray((m*255).astype(np.uint8)).resize((im.shape[1],im.shape[0]),Image.BILINEAR))>60
m=nd.binary_dilation(m,iterations=max(2,im.shape[1]//400)); ok=(~m).astype(np.float32)
fill=np.zeros_like(im); got=np.zeros(m.shape,np.float32)
for sg in (4,12,36,100):
    w=nd.gaussian_filter(ok,sg); 
    for c in range(3):
        v=nd.gaussian_filter(im[...,c]*ok,sg)/np.maximum(w,1e-4); fill[...,c]=np.where(got>0,fill[...,c],v)
    got=np.maximum(got,(w>0.15).astype(np.float32))
lum=im.mean(2,keepdims=True); tex=lum-nd.gaussian_filter(lum,(3,3,0)); fill=np.clip(fill+0.25*np.clip(tex,-0.05,0.05),0,1)
a=nd.gaussian_filter(m.astype(np.float32),2)[...,None]; res=im*(1-a)+fill*a
Image.fromarray((res*255).astype(np.uint8)).save(f"{C.MAPS}/{out}.jpg",quality=92); print(n,"->",out,"cloud before",round(float(m.mean())*100,2),"% after",round(C.cloud_frac(out)*100,2),"%")
