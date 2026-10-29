import sys,glob,os,numpy as np
from PIL import Image
a,b=sys.argv[1],sys.argv[2]; worst=0
for f in sorted(glob.glob(a+"/*.png")):
    g=os.path.join(b,os.path.basename(f))
    A=np.asarray(Image.open(f)).astype(int); B=np.asarray(Image.open(g)).astype(int); d=np.abs(A-B)
    worst=max(worst,d.max()); 
    if d.max()>0: print(os.path.basename(f),"max",d.max(),"mean %.4f"%d.mean(),"px>2:",int((d.max(-1)>2).sum()))
print("FILES",len(glob.glob(a+"/*.png")),"WORST",worst)
