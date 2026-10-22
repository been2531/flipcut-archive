"""t8 title-fit thumbnail: 'Where Would You Run If a Siren Went Off?' -> siren alert rings over Seoul + the glowing shelter dots around."""
import sys; sys.path.insert(0,"/workspace/next6/eng_test/geo_template/thumbs")
from compose import *
CX,CY=518,962                                         # the user's corner in Seoul (126.983, 37.5546) on this view
im=base('thumb_bg_t8.png',focus=(CX,CY,330),dim=0.22,sat=1.1)
im=glow_mask(im,lambda a:(a[...,0]>200)&(a[...,1]>170)&(a[...,2]<120),blur=7,gain=0.45,col=(255,214,60))
# siren alert: three expanding red rings with soft glow + white core, glowing centre
lay=Image.new('RGBA',(W,H),(0,0,0,0)); g=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(lay); dg=ImageDraw.Draw(g)
for r,a in ((110,1.0),(205,0.8),(300,0.55)):
    dg.ellipse((CX-r,CY-r,CX+r,CY+r),outline=(255,50,40,int(255*a)),width=26)
    d.ellipse((CX-r,CY-r,CX+r,CY+r),outline=(255,236,230,int(255*a)),width=6)
dg.ellipse((CX-60,CY-60,CX+60,CY+60),fill=(255,40,30,200))
g=g.filter(ImageFilter.GaussianBlur(14))
d.ellipse((CX-20,CY-20,CX+20,CY+20),fill=(255,255,255,255)); d.ellipse((CX-20,CY-20,CX+20,CY+20),outline=(230,40,40,255),width=6)
out=Image.alpha_composite(im.convert('RGBA'),g); out=Image.alpha_composite(out,lay); im=out.convert('RGB')
im,y=text(im,[("WHERE WOULD",150,(255,255,255)),("YOU RUN?",215,(255,214,40))],150)
im=label(im,"Seoul",(330,1440),92,target=(470,1200),tilt=-4,bend=-0.3)
im.save('thumb_korea-shelters.png'); im.save('thumb_korea-shelters.jpg',quality=90); im.resize((540,960)).save('/tmp/ks/thumb_prev.jpg',quality=90)
print(im.size)
