from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
import math
H='/workspace/next6/host/'
BH='/usr/share/fonts/truetype/sand-box/google/Black Han Sans/BlackHanSans-Regular.ttf'
RED=(214,48,49); RED_D=(170,30,36); CREAM=(255,244,222); NAVY=(24,30,58); INK=(30,42,40); MINT=(158,217,195); GREEN_D=(46,110,92)
def pose(p): return Image.open(H+f'poses/cut/{p}.png').convert('RGBA')
def outline(im,r,col):
    a=im.split()[-1]; big=a.filter(ImageFilter.MaxFilter(r*2+1)).filter(ImageFilter.GaussianBlur(1.2))
    o=Image.new('RGBA',im.size,col+(0,)); o.putalpha(big); o.alpha_composite(im); return o
def pad(im,n):
    c=Image.new('RGBA',(im.width+2*n,im.height+2*n),(0,0,0,0)); c.paste(im,(n,n)); return c
def shadow(im,blur,op,off=(0,14)):
    a=im.split()[-1].point(lambda v:int(v*op)); s=Image.new('RGBA',im.size,(0,0,0,0)); s.putalpha(a)
    return s.filter(ImageFilter.GaussianBlur(blur)),off
def radial(size,c_in,c_out,cx=.5,cy=.45,rad=.75):
    W,Hh=size; g=Image.new('L',(256,256)); px=g.load()
    for y in range(256):
        for x in range(256):
            d=math.hypot((x/255-cx)*W/max(W,Hh),(y/255-cy)*Hh/max(W,Hh))/rad; px[x,y]=int(min(1,d)*255)
    g=g.resize(size,Image.BICUBIC)
    return Image.composite(Image.new('RGB',size,c_out),Image.new('RGB',size,c_in),g).convert('RGBA')
def place(canvas,im,scale,xy,sh=True,ol=None):
    im=pad(im,24); im=im.resize((int(im.width*scale),int(im.height*scale)),Image.LANCZOS)
    if ol: im=outline(im,ol[0],ol[1])
    if sh:
        s,off=shadow(im,18,.35); canvas.alpha_composite(s,(xy[0]+off[0],xy[1]+off[1]))
    canvas.alpha_composite(im,xy); return im.size
def bandaid(scale,rot,op):
    b=Image.open(H+'overlay/bandaid.png').convert('RGBA'); b=b.resize((int(b.width*scale),int(b.height*scale)),Image.LANCZOS)
    b=b.rotate(rot,expand=True,resample=Image.BICUBIC)
    a=b.split()[-1].point(lambda v:int(v*op)); b.putalpha(a); return b
def bandaidX(scale,op,tint=None):
    b1=bandaid(scale,35,op); b2=bandaid(scale,-35,op)
    W=max(b1.width,b2.width);Hh=max(b1.height,b2.height); c=Image.new('RGBA',(W,Hh),(0,0,0,0))
    c.alpha_composite(b1,((W-b1.width)//2,(Hh-b1.height)//2)); c.alpha_composite(b2,((W-b2.width)//2,(Hh-b2.height)//2))
    if tint:
        a=c.split()[-1]; c=Image.new('RGBA',c.size,tint+(0,)); c.putalpha(a)
    return c
# ---------- avatars ----------
S=800
def avatar(name,bg,p,scale,xy,ol,motif=None):
    c=bg.copy()
    if motif: motif(c)
    place(c,pose(p),scale,xy,sh=True,ol=ol)
    c.convert('RGB').save(f'avatar_{name}.png'); return c
# A: brand red radial, smug wave, white sticker outline
avatar('A_red_smugwave',radial((S,S),(236,72,64),RED_D),'P01',1.05,(-20,40),(10,(255,255,255)))
# B: cream, wink wave, big faint red band-aid X motif behind
def motB(c):
    x=bandaidX(1.5,0.22,RED); c.alpha_composite(x,((S-x.width)//2,(S-x.height)//2-40))
avatar('B_cream_wink',radial((S,S),(255,250,238),(247,228,196)),'P12',1.05,(-25,45),(8,GREEN_D),motB)
# C: night navy (matches episode backgrounds), tight face close-up of smug grin, red ring
def bgC():
    c=radial((S,S),(52,62,108),NAVY,cy=.4)
    d=ImageDraw.Draw(c); d.ellipse((14,14,S-14,S-14),outline=RED+(255,),width=26); return c
avatar('C_navy_faceclose',bgC(),'P01',1.3,(-165,-30),(8,(255,255,255)))
# ---------- banners ----------
BW,BHt=2560,1440; SX,SY,SW,SHh=507,508,1546,423
def font(sz): return ImageFont.truetype(BH,sz)
def wordmark(c,x,y,sz,flip_col,cut_col,tag,tag_col,tag_sz,stroke=None):
    d=ImageDraw.Draw(c); f=font(sz)
    kw=dict(stroke_width=stroke[0],stroke_fill=stroke[1]) if stroke else {}
    d.text((x,y),'Flip',font=f,fill=flip_col,**kw); w=d.textlength('Flip',font=f)
    d.text((x+w+6,y),'Cut',font=f,fill=cut_col,**kw)
    tw=w+6+d.textlength('Cut',font=f)
    d.text((x+4,y+sz+18),tag,font=font(tag_sz),fill=tag_col,**kw)
    return tw
TAG='뒤집어 보는 생활 상식'
# A: red with band-aid pattern, bear left, text right
def bannerA():
    c=radial((BW,BHt),(232,66,60),RED_D,cy=.5,rad=.9)
    pat=Image.new('RGBA',(BW,BHt),(0,0,0,0)); x0=bandaidX(.55,.10,(255,255,255))
    for j,y in enumerate(range(-60,BHt,230)):
        for x in range(-60+(j%2)*190,BW,380): pat.alpha_composite(x0,(x,y))
    c.alpha_composite(pat)
    # bear full body fits safe height
    p=pose('P01'); sc=(SHh-10)/ (p.height+48)
    place(c,p,sc,(SX+120,SY+4),ol=(7,(255,255,255)))
    tw=wordmark(c,SX+560,SY+70,190,(255,255,255),(58,16,20),'',CREAM,1)
    d=ImageDraw.Draw(c); d.rounded_rectangle((SX+566,SY+290,SX+566+640,SY+380),radius=45,fill=CREAM)
    d.text((SX+566+320,SY+335),TAG,font=font(60),fill=RED_D,anchor='mm')
    return c
# B: blurred night living room, bear right waving+wink, text left
def bannerB():
    bg=Image.open(H+'bgs/B04.jpg').convert('RGB'); sc=BW/bg.width; bg=bg.resize((BW,int(bg.height*sc)),Image.LANCZOS)
    top=int(bg.height*0.18); bg=bg.crop((0,top,BW,top+BHt)).filter(ImageFilter.GaussianBlur(14)).convert('RGBA')
    shade=Image.new('RGBA',(BW,BHt),(0,0,0,0)); g=Image.linear_gradient('L').rotate(90).resize((BW,BHt))
    shade=Image.new('RGBA',(BW,BHt),(14,18,36,0)); shade.putalpha(g.point(lambda v:int(60+v*0.55)))
    bg.alpha_composite(shade)
    p=pose('P12'); sc=(SHh+30)/(p.height+48)
    place(bg,p,sc,(SX+SW-560,SY-10),ol=(6,(255,255,255)))
    wordmark(bg,SX+40,SY+60,200,CREAM,(239,83,80),TAG,(255,255,255),70,stroke=(3,(14,18,36)))
    return bg
# C: cream, mint pill, two bears flanking centered wordmark
def bannerC():
    c=radial((BW,BHt),(255,250,238),(244,224,190),cy=.5,rad=.95)
    d=ImageDraw.Draw(c); d.rounded_rectangle((0,SY+70,BW,SY+SHh-50),radius=0,fill=MINT+(255,))
    d.rectangle((0,SY+SHh-58,BW,SY+SHh-42),fill=RED+(255,))
    pl=pose('P03'); sc=(SHh-6)/(pl.height+48); place(c,pl,sc,(SX+20,SY+2),ol=(6,(255,255,255)))
    pr=pose('P11'); sc2=(SHh-6)/(pr.height+48); w=int((pr.width+48)*sc2); place(c,pr,sc2,(SX+SW-20-w,SY+2),ol=(6,(255,255,255)))
    f=font(190); tw=d.textlength('Flip',font=f)+6+d.textlength('Cut',font=f)
    x=(BW-tw)//2; wordmark(c,x,SY+95,190,INK,RED,'',INK,1)
    d=ImageDraw.Draw(c); d.text((BW//2,SY+335),TAG,font=font(64),fill=GREEN_D,anchor='mm')
    return c
for n,fn in [('A_red_pattern',bannerA),('B_night_livingroom',bannerB),('C_cream_duo',bannerC)]:
    fn().convert('RGB').save(f'banner_{n}.png')
