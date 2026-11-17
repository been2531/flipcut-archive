"""jflag.py: Hinomaru texture laid out for the Japan cut-out (GGT-style readable flag fill).
White field, red disc (official proportion: crimson #BC002D) centred on Honshu's area centroid, diameter = 0.42 x Honshu bbox height
(a disc that reads as the flag at country scale and stays inside central Honshu's land mass with the rest of the islands white)."""
import numpy as np
from PIL import Image, ImageDraw
RED=(188,0,45)
def area_centroid(x,y):
    a=x*np.roll(y,-1)-np.roll(x,-1)*y; A=a.sum()/2; return float(((x+np.roll(x,-1))*a).sum()/(6*A)),float(((y+np.roll(y,-1))*a).sum()/(6*A))
def make_tex(b,c,dia,px=1100,field=(248,248,246),ss=3):
    bw,bh=b[2]-b[0],b[3]-b[1]; W=px*ss; H=int(round(px*bh/bw))*ss
    u=lambda x:(x-b[0])/bw*W; v=lambda y:(b[3]-y)/bh*H
    img=Image.new("RGBA",(W,H),field+(255,)); d=ImageDraw.Draw(img)
    r=dia/bw*W/2; cx,cy=u(c[0]),v(c[1]); d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=RED+(255,))
    return np.asarray(img.resize((W//ss,H//ss),Image.LANCZOS))
def for_cutout(cut,rings,merc,dscale=0.42,shift=(0.0,0.0),**kw):
    big=max(rings,key=len); x,y=merc(np.asarray(big)[:,0],np.asarray(big)[:,1]); x=np.asarray(x,float); y=np.asarray(y,float)
    cx,cy=area_centroid(x,y); h=float(y.max()-y.min())
    return make_tex(cut.mb,(cx+shift[0]*h,cy+shift[1]*h),dscale*h,**kw)
