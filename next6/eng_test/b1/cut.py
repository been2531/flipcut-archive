import numpy as np
from PIL import Image
from rembg import remove, new_session
from scipy import ndimage
s=new_session("isnet-general-use")
for n in ["G1_a","G1_b","G2_a","G2_b"]:
    im=Image.open(f"grok/{n}.jpg").convert("RGB")
    o=remove(im,session=s,post_process_mask=True); o.save(f"cut/{n}_rgba.png")
    a=np.array(o)[...,3]>40
    lab,k=ndimage.label(ndimage.binary_dilation(a,iterations=6))
    objs=ndimage.find_objects(lab)
    for i,sl in enumerate(objs):
        h=sl[0].stop-sl[0].start; w=sl[1].stop-sl[1].start
        if h*w<20000: continue
        y0,y1,x0,x1=sl[0].start,sl[0].stop,sl[1].start,sl[1].stop
        crop=np.array(o)[y0:y1,x0:x1].copy(); m=(lab[y0:y1,x0:x1]==i+1); crop[...,3]=crop[...,3]*m
        Image.fromarray(crop).save(f"cut/{n}_obj{i}.png"); print(n,i,(x0,y0,w,h))
