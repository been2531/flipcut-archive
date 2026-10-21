# Avatar A2: HD (Real-ESRGAN x4 anime upscale of poses/cut/P01.png), full waving paw inside YouTube circle.
from PIL import Image, ImageFilter, ImageChops
import numpy as np, math, os
H='/workspace/next6/host/'
RED_D=(170,30,36); C_IN=(236,72,64)
S=2048
SRC=H+'poses/cut_hd/P01_x4_esrgan_raw.png'
# circle-fit params (computed by minimax over face/ears/band-aid/paw pixels in 4x space)
CX,CY,R=1940,1180,1550
SAFE=0.94*S/2           # 6% margin inside YouTube circle crop
OL=26                    # white sticker outline px at 2048 (old: 10px @800)
def radial(size,c_in,c_out,cx=.5,cy=.45,rad=.75):
    W,Hh=size; yy,xx=np.mgrid[0:Hh,0:W]
    d=np.clip(np.hypot((xx/(W-1)-cx)*W/max(W,Hh),(yy/(Hh-1)-cy)*Hh/max(W,Hh))/rad,0,1)[...,None]
    arr=np.array(c_in)*(1-d)+np.array(c_out)*d
    return Image.fromarray(arr.astype(np.uint8)).convert('RGBA')
def clean_alpha(im):
    a=np.array(im.split()[-1]).astype(np.float32)/255
    # re-cut edges: smoothstep between .2-.8 -> crisp but anti-aliased, kill faint ghost pixels
    t=np.clip((a-.2)/.6,0,1); t=t*t*(3-2*t)
    al=Image.fromarray((t*255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.6))
    # decontaminate edge colour: replace RGB in fringe with colour from 6px inside
    rgb=im.convert('RGB')
    solid=Image.fromarray(((a>.95)*255).astype(np.uint8))
    blur_rgb=Image.composite(rgb,Image.new('RGB',rgb.size),solid).filter(ImageFilter.GaussianBlur(6))
    blur_m=solid.filter(ImageFilter.GaussianBlur(6))
    bm=np.array(blur_m).astype(np.float32)[...,None]/255+1e-4
    fill=np.clip(np.array(blur_rgb).astype(np.float32)/bm,0,255)
    edge=((a>0.02)&(a<0.95))[...,None]
    out=np.where(edge,fill,np.array(rgb).astype(np.float32)).astype(np.uint8)
    o=Image.fromarray(out).convert('RGBA'); o.putalpha(al); return o
def outline(im,r,col):
    a=im.split()[-1]
    # round dilation via blur+threshold (fast on big images)
    small=a.resize((a.width//2,a.height//2),Image.BILINEAR).filter(ImageFilter.GaussianBlur(r/2/1.6))
    big=small.point(lambda v:255 if v>8 else int(v*255/8)).resize(a.size,Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.5))
    o=Image.new('RGBA',im.size,col+(0,)); o.putalpha(big); o.alpha_composite(im); return o
def build():
    src=clean_alpha(Image.open(SRC).convert('RGBA'))
    sc=(SAFE-OL)/R
    w,h=round(src.width*sc),round(src.height*sc)
    b=src.resize((w,h),Image.LANCZOS)
    # tiny unsharp after downscale for crispness at small sizes
    rgb=b.convert('RGB').filter(ImageFilter.UnsharpMask(radius=1.4,percent=40,threshold=2)); a=b.split()[-1]
    b=rgb.convert('RGBA'); b.putalpha(a)
    pad=OL+40; c=Image.new('RGBA',(w+2*pad,h+2*pad),(0,0,0,0)); c.paste(b,(pad,pad))
    c=outline(c,OL,(255,255,255))
    x0=round(S/2-CX*sc)-pad; y0=round(S/2-CY*sc)-pad
    can=radial((S,S),C_IN,RED_D)
    sa=c.split()[-1].point(lambda v:int(v*.35)); sh=Image.new('RGBA',c.size,(0,0,0,0)); sh.putalpha(sa)
    sh=sh.filter(ImageFilter.GaussianBlur(46)); can.alpha_composite(sh,(x0,y0+36))
    can.alpha_composite(c,(x0,y0))
    return can.convert('RGB')
if __name__=='__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    im=build(); im.save('avatar_A2_red_smugwave.png',optimize=True)
    im.save('avatar_A2_red_smugwave.jpg',quality=95,subsampling=0)
    im.resize((800,800),Image.LANCZOS).save('avatar_A2_red_smugwave_800.png')
    print(os.path.getsize('avatar_A2_red_smugwave.png'),os.path.getsize('avatar_A2_red_smugwave.jpg'))
