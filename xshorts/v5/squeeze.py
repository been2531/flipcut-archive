# remove empty vertical bands (no text ink) wider than gap px; ignores full-width horizontal rules. usage: squeeze.py img [gap]
import sys,numpy as np
from PIL import Image
p=sys.argv[1]; gap=int(sys.argv[2]) if len(sys.argv)>2 else 36
im=Image.open(p).convert("RGB"); a=np.asarray(im).astype(int)
ink=a.sum(2)<330
rule=ink.mean(1)>0.25           # horizontal rule rows
ink[rule]=False
# also drop short horizontal underline segments: ink runs with height<=4 px
col=ink.any(0); keep=[];run=[]
for x,c in enumerate(col):
    if c:
        keep+=run[:gap//2]+run[-gap//2:] if len(run)>gap else run; run=[]; keep.append(x)
    else: run.append(x)
keep+=run[:gap//2]
keep=sorted(set(keep))
b=np.asarray(im)[:,keep]; ys=np.where(ink.any(1))[0]; y0=max(0,ys[0]-12); b=b[y0:]
Image.fromarray(b).save(p); print(p,im.width,'->',len(keep))
