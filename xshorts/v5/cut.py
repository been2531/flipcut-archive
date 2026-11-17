# keep the first k ink clusters (columns) of a table crop. usage: cut.py img k [gap]
import sys,numpy as np
from PIL import Image
p=sys.argv[1]; k=int(sys.argv[2]); g=int(sys.argv[3]) if len(sys.argv)>3 else 22
im=Image.open(p).convert("RGB"); a=np.asarray(im).astype(int); ink=a.sum(2)<330; ink[ink.mean(1)>0.25]=False
h=a.shape[0]; xs=np.where(ink[:int(h*0.85)].any(0))[0]; cl=[[xs[0],xs[0]]]
for x in xs[1:]:
    if x-cl[-1][1]>g: cl.append([x,x])
    else: cl[-1][1]=x
im.crop((0,0,min(im.width,cl[k-1][1]+14),h)).save(p); print(p,[c for c in cl][:k+1])
