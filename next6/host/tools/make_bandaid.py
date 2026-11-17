#!/workspace/venv-rembg/bin/python
"""Draw the 반창곰 extra band-aid overlay (single beige perforated strip, RGBA, horizontal) -> overlay/bandaid.png.
Colour sampled from the pose art band-aid X (~#F4E2CB). Remotion rotates/scales it per slot (anchors.json head)."""
from PIL import Image, ImageDraw, ImageFilter
import numpy as np, os
OUT=os.path.join(os.path.dirname(__file__),"../overlay"); os.makedirs(OUT,exist_ok=True)
S=4; W,H=560,176; w,h=W*S,H*S; pad=10*S
m=Image.new("L",(w,h),0); d=ImageDraw.Draw(m); r=int(0.40*(h-2*pad)); d.rounded_rectangle([pad,pad,w-pad,h-pad],radius=r,fill=255)
yy=np.linspace(0,1,h)[:,None]*np.ones((1,w)); base=np.array([238,216,188],float)
edge=np.array(m.filter(ImageFilter.GaussianBlur(14*S))).astype(float)/255
rgb=base[None,None,:]*((1.02-0.12*yy)*(0.82+0.18*np.clip(edge*1.6,0,1)))[...,None]
rgb*=1+(np.exp(-((yy-0.22)/0.07)**2)*np.clip(edge*1.4,0,1)*0.08)[...,None]
img=Image.fromarray(np.clip(rgb,0,255).astype(np.uint8),"RGB").convert("RGBA"); dd=ImageDraw.Draw(img); nx=11
for row,yv in enumerate([0.33,0.5,0.67]):
    for k in range(nx):
        xv=0.13+0.74*k/(nx-1)+(0.37/(nx-1) if row==1 else 0)
        if xv>0.875: continue
        cx,cy,rr=xv*w,yv*h,5.4*S
        dd.ellipse([cx-rr,cy-rr,cx+rr,cy+rr],fill=(200,175,145,255)); dd.ellipse([cx-rr*0.6,cy-rr*0.2,cx+rr*0.6,cy+rr*0.9],fill=(234,214,189,255))
dd.rounded_rectangle([pad,pad,w-pad,h-pad],radius=r,outline=(216,193,164,255),width=3*S)
img.putalpha(m.filter(ImageFilter.GaussianBlur(1.0*S))); img=img.resize((W,H),Image.LANCZOS); img.save(f"{OUT}/bandaid.png"); print(f"{OUT}/bandaid.png",img.size)
