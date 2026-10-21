# crop a phrase screenshot to the highlighted lines +/- pad lines (usage: tight.py img [padpx])
import sys,numpy as np
from PIL import Image
p=sys.argv[1]; pad=int(sys.argv[2]) if len(sys.argv)>2 else 70
im=Image.open(p).convert("RGB"); a=np.asarray(im).astype(int)
org=(a[:,:,0]>230)&(a[:,:,1]>150)&(a[:,:,1]<215)&(a[:,:,2]<190)
ys=np.where(org.any(1))[0]; y0=max(0,ys[0]-pad); y1=min(im.height,ys[-1]+pad)
blank=(a.min(2)>235).all(1)
while y0>0 and not blank[y0]: y0-=1
while y1<im.height-1 and not blank[y1]: y1+=1
im.crop((0,y0,im.width,y1)).save(p); print(p,im.width,y1-y0)
