"""kflag.py: Taegukgi texture laid out for the South Korea land mass (GGT-style readable flag fill).
make_tex(bounds_merc, centre_merc, mainland_w_merc, mainland_h_merc, px=900) -> RGBA numpy texture covering the Cutout bbox:
white field, taegeuk circle (diameter 0.46 x mainland width) centred on the mainland centroid, the four trigrams (cropped from the
official flag image, public domain) placed on the mainland diagonals, inside the coast."""
import numpy as np
from PIL import Image
FLAG="/workspace/next6/eng_test/maps3/flags/Flag_of_South_Korea.png"
def _parts():
    f=Image.open(FLAG).convert("RGBA"); a=np.asarray(f).astype(np.float32); H,W=a.shape[:2]
    cx,cy,R=W/2,H/2,H/4
    yy,xx=np.mgrid[0:H,0:W]; circ=((xx-cx)**2+(yy-cy)**2)<=R*R*1.0
    c=a.copy(); c[...,3]=np.where(circ,255,0)
    circle=Image.fromarray(c.astype(np.uint8)).crop((int(cx-R)-1,int(cy-R)-1,int(cx+R)+2,int(cy+R)+2))
    dark=(a[...,:3].max(-1)<90)&~(((xx-cx)**2+(yy-cy)**2)<=(R*1.15)**2)
    tri=[]
    for qx,qy in ((-1,-1),(1,-1),(-1,1),(1,1)):
        m=dark&((xx-cx)*qx>0)&((yy-cy)*qy>0); ys,xs=np.where(m)
        x0,x1,y0,y1=xs.min(),xs.max()+1,ys.min(),ys.max()+1
        t=np.zeros((y1-y0,x1-x0,4),np.uint8); t[...,:3]=0; t[...,3]=(m[y0:y1,x0:x1]*255).astype(np.uint8)
        tri.append(((qx,qy),Image.fromarray(t),((xs.mean()-cx)/R,(ys.mean()-cy)/R)))
    return circle,tri,R
def make_tex(b,c,mw,mh,px=900,dscale=0.46,tri_scale=1.0,field=(248,248,246)):
    """b=(left,top,right,bottom) merc bounds as returned by skia (top=min y), c=(x,y) merc centroid of the mainland"""
    bw,bh=b[2]-b[0],b[3]-b[1]; W=px; H=int(round(px*bh/bw))
    u=lambda x:(x-b[0])/bw*W; v=lambda y:(b[3]-y)/bh*H
    img=Image.new("RGBA",(W,H),field+(255,))
    circle,tri,R=_parts()
    D=dscale*mw/bw*W; k=D/(2*R)
    cxp,cyp=u(c[0]),v(c[1])
    ci=circle.resize((int(D),int(D)),Image.LANCZOS); img.alpha_composite(ci,(int(cxp-D/2),int(cyp-D/2)))
    sx=0.30*mw/bw*W; sy=0.30*mh/bh*H                      # trigram centres on the mainland's own diagonals (tall land)
    for (qx,qy),t,_ in tri:
        tw,th=int(t.width*k*tri_scale),int(t.height*k*tri_scale); ti=t.resize((tw,th),Image.LANCZOS)
        img.alpha_composite(ti,(int(cxp+qx*sx-tw/2),int(cyp+qy*sy-th/2)))
    return np.asarray(img)
def area_centroid(x,y):
    a=x*np.roll(y,-1)-np.roll(x,-1)*y; A=a.sum()/2; return float(((x+np.roll(x,-1))*a).sum()/(6*A)),float(((y+np.roll(y,-1))*a).sum()/(6*A))
def for_cutout(cut,rings,merc,**kw):
    big=max(rings,key=len); x,y=merc(np.asarray(big)[:,0],np.asarray(big)[:,1]); x=np.asarray(x,float); y=np.asarray(y,float)
    return make_tex(cut.mb,area_centroid(x,y),float(x.max()-x.min()),float(y.max()-y.min()),**kw)
