"""A1-style infographic plates for full-bleed 1080x1920 (drawn at 2x). Safe zones: nothing above y=0.13H; keep text out of caption band 0.55-0.73H."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import math, os, json
S=2; W,H=1080*S,1920*S
PB="/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-Black.ttf"
PBo="/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-Bold.ttf"
def F(s,b=True): return ImageFont.truetype(PB if b else PBo,int(s*S))
RED=(232,50,60); YEL=(255,214,0); GRN=(43,212,107); WHT=(255,255,255); NAVY=(18,26,61); INK=(24,28,40); BLU=(110,150,255); ORG=(255,140,40)
def X(f): return f*W
def Y(f): return f*H
def bg(top=(20,30,70),bot=(8,12,30),glow=(80,100,180)):
    im=Image.new("RGB",(W,H)); d=ImageDraw.Draw(im)
    for y in range(0,H,2):
        t=y/H; d.rectangle([0,y,W,y+2],fill=tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3)))
    for x in range(0,W,60*S): d.line([(x,0),(x,H)],fill=tuple(min(255,c+10) for c in top),width=S)
    for y in range(0,H,60*S): d.line([(0,y),(W,y)],fill=tuple(min(255,c+10) for c in top),width=S)
    g=Image.new("L",(W,H),0); ImageDraw.Draw(g).ellipse([W*0.0,H*0.12,W*1.0,H*0.62],fill=90); g=g.filter(ImageFilter.GaussianBlur(150*S))
    return Image.composite(Image.new("RGB",(W,H),glow),im,g)
def shadow(im,box,r=40,off=24,alpha=120):
    sh=Image.new("L",im.size,0); x0,y0,x1,y1=box
    ImageDraw.Draw(sh).rounded_rectangle([x0,y0+off*S,x1,y1+off*S],radius=r*S,fill=alpha); sh=sh.filter(ImageFilter.GaussianBlur(26*S))
    im.paste((0,0,0),(0,0),sh)
def card(im,box,fill=WHT,outline=None,r=36,sh=True,width=6):
    if sh: shadow(im,box,r)
    d=ImageDraw.Draw(im); d.rounded_rectangle(box,radius=r*S,fill=fill,outline=outline,width=width*S if outline else 0); return d
def text(d,xy,t,size,fill=WHT,anchor="mm",bold=True,stroke=0,sc=INK,maxw=None):
    f=F(size,bold)
    if maxw:
        while d.textlength(t,font=f)>maxw*S and size>14: size-=2; f=F(size,bold)
    d.text(xy,t,font=f,fill=fill,anchor=anchor,stroke_width=stroke*S,stroke_fill=sc)
def chip(d,xy,t,size=34,fill=WHT,bgc=RED,outline=None,dot=None):
    f=F(size); x,y=xy; b=d.textbbox((x,y),t,font=f,anchor="mm"); px,py=26*S,12*S
    extra=(size*0.9*S) if dot else 0
    d.rounded_rectangle([b[0]-px-extra/2,b[1]-py,b[2]+px+extra/2,b[3]+py],radius=(b[3]-b[1]+2*py)//2,fill=bgc,outline=outline,width=4*S if outline else 0)
    if dot: r=size*0.25*S; cx=b[0]-extra/2+r; d.ellipse([cx-r,y-r,cx+r,y+r],fill=dot)
    d.text((x+extra/2,y),t,font=f,fill=fill,anchor="mm")
def arrow(d,p0,p1,col=WHT,w=14,head=40):
    d.line([p0,p1],fill=col,width=w*S); a=math.atan2(p1[1]-p0[1],p1[0]-p0[0]); h=head*S
    d.polygon([p1,(p1[0]-h*math.cos(a-0.45),p1[1]-h*math.sin(a-0.45)),(p1[0]-h*math.cos(a+0.45),p1[1]-h*math.sin(a+0.45))],fill=col)
# ---------------- icons (cx,cy,size in px@1x)
def ic_strip(d,cx,cy,s,col=(240,240,240),n=3,glow=False):
    s*=S; w,h=s,s*0.34; x0,y0=cx-w/2,cy-h/2
    d.rounded_rectangle([x0,y0,x0+w,y0+h],radius=h*0.3,fill=col,outline=(120,120,130),width=3*S)
    for i in range(n):
        ox=x0+w*(0.22+0.56*i/max(1,n-1)) if n>1 else cx; r=h*0.3
        d.ellipse([ox-r,cy-r,ox+r,cy+r],fill=(255,140,60) if glow else (200,200,205),outline=(110,110,120),width=2*S)
        d.ellipse([ox-r*0.45-r*0.15,cy-r*0.15,ox-r*0.45+r*0.15,cy+r*0.15],fill=INK); d.ellipse([ox+r*0.45-r*0.15,cy-r*0.15,ox+r*0.45+r*0.15,cy+r*0.15],fill=INK)
    d.rounded_rectangle([x0+w*0.03,y0+h*0.3,x0+w*0.1,y0+h*0.7],radius=4*S,fill=RED)
def ic_socket(d,cx,cy,s):
    s*=S; d.rounded_rectangle([cx-s/2,cy-s/2,cx+s/2,cy+s/2],radius=s*0.18,fill=(245,245,240),outline=(150,150,150),width=3*S)
    r=s*0.32; d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(225,225,220),outline=(150,150,150),width=2*S)
    for dx in (-0.35,0.35): d.ellipse([cx+dx*r-r*0.14,cy-r*0.14,cx+dx*r+r*0.14,cy+r*0.14],fill=INK)
def ic_heater(d,cx,cy,s,hot=True):
    s*=S; w,h=s*0.8,s; x0,y0=cx-w/2,cy-h/2
    d.rounded_rectangle([x0,y0,x0+w,y0+h],radius=s*0.1,fill=(70,74,86),outline=(40,40,50),width=3*S)
    for i in range(5):
        yy=y0+h*(0.18+0.15*i); d.rounded_rectangle([x0+w*0.15,yy,x0+w*0.85,yy+h*0.07],radius=6*S,fill=(255,120,40) if hot else (120,120,130))
    d.rectangle([x0+w*0.1,y0+h,x0+w*0.25,y0+h*1.06],fill=(40,40,50)); d.rectangle([x0+w*0.75,y0+h,x0+w*0.9,y0+h*1.06],fill=(40,40,50))
def ic_plug(d,cx,cy,s,col=(250,250,250)):
    s*=S; d.rounded_rectangle([cx-s*0.3,cy-s*0.35,cx+s*0.3,cy+s*0.25],radius=s*0.12,fill=col,outline=(120,120,130),width=3*S)
    for dx in (-0.12,0.12): d.rectangle([cx+dx*s-s*0.04,cy-s*0.6,cx+dx*s+s*0.04,cy-s*0.35],fill=(190,190,195))
    d.line([(cx,cy+s*0.25),(cx,cy+s*0.55)],fill=(230,230,230),width=int(s*0.08))
def ic_drop(d,cx,cy,s,col=(90,180,255)):
    s*=S; d.ellipse([cx-s*0.35,cy-s*0.05,cx+s*0.35,cy+s*0.6],fill=col); d.polygon([(cx,cy-s*0.5),(cx-s*0.3,cy+s*0.1),(cx+s*0.3,cy+s*0.1)],fill=col)
def ic_virus(d,cx,cy,s,col=(120,220,90)):
    s*=S; r=s*0.32
    for k in range(10):
        a=k*math.pi/5; x1,y1=cx+math.cos(a)*r*1.5,cy+math.sin(a)*r*1.5
        d.line([(cx,cy),(x1,y1)],fill=col,width=int(s*0.06)); d.ellipse([x1-s*0.07,y1-s*0.07,x1+s*0.07,y1+s*0.07],fill=col)
    d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=col,outline=(60,140,50),width=3*S)
    for dx,dy in ((-0.3,-0.2),(0.25,0.1),(-0.05,0.35)): d.ellipse([cx+dx*r-r*0.15,cy+dy*r-r*0.15,cx+dx*r+r*0.15,cy+dy*r+r*0.15],fill=(70,160,60))
def ic_person(d,cx,cy,s,col=WHT):
    s*=S; d.ellipse([cx-s*0.18,cy-s*0.5,cx+s*0.18,cy-s*0.14],fill=col); d.rounded_rectangle([cx-s*0.3,cy-s*0.08,cx+s*0.3,cy+s*0.5],radius=s*0.2,fill=col)
def ic_therm(d,cx,cy,s,fill=0.8,col=RED):
    s*=S; d.rounded_rectangle([cx-s*0.1,cy-s*0.5,cx+s*0.1,cy+s*0.3],radius=s*0.1,fill=WHT,outline=(150,150,160),width=3*S)
    d.ellipse([cx-s*0.18,cy+s*0.2,cx+s*0.18,cy+s*0.56],fill=col); d.rectangle([cx-s*0.05,cy+s*0.3-s*0.75*fill,cx+s*0.05,cy+s*0.3],fill=col)
def ic_cal(d,cx,cy,s,top="SEP",num="11",col=RED):
    s*=S; d.rounded_rectangle([cx-s/2,cy-s/2,cx+s/2,cy+s/2],radius=s*0.12,fill=WHT,outline=(160,160,170),width=3*S)
    d.rounded_rectangle([cx-s/2,cy-s/2,cx+s/2,cy-s*0.18],radius=s*0.12,fill=col); d.rectangle([cx-s/2,cy-s*0.3,cx+s/2,cy-s*0.18],fill=col)
    d.text((cx,cy-s*0.34),top,font=F(s/S*0.16),fill=WHT,anchor="mm"); d.text((cx,cy+s*0.15),num,font=F(s/S*0.42),fill=INK,anchor="mm")
def ic_pill(d,cx,cy,s):
    s*=S; d.rounded_rectangle([cx-s*0.45,cy-s*0.18,cx+s*0.45,cy+s*0.18],radius=s*0.18,fill=WHT,outline=(150,150,160),width=3*S)
    d.rounded_rectangle([cx,cy-s*0.18,cx+s*0.45,cy+s*0.18],radius=s*0.18,fill=(80,170,255)); d.rectangle([cx,cy-s*0.18,cx+s*0.1,cy+s*0.18],fill=(80,170,255))
def ic_shield(d,cx,cy,s,col=GRN):
    s*=S; d.polygon([(cx,cy-s*0.5),(cx+s*0.42,cy-s*0.32),(cx+s*0.36,cy+s*0.15),(cx,cy+s*0.5),(cx-s*0.36,cy+s*0.15),(cx-s*0.42,cy-s*0.32)],fill=col)
    d.line([(cx-s*0.18,cy),(cx-s*0.03,cy+s*0.16),(cx+s*0.22,cy-s*0.16)],fill=WHT,width=int(s*0.08))
def ic_bottle(d,cx,cy,s,col=(120,200,255),lab="?"):
    s*=S; d.rounded_rectangle([cx-s*0.25,cy-s*0.25,cx+s*0.25,cy+s*0.5],radius=s*0.1,fill=col,outline=(60,90,130),width=3*S)
    d.rectangle([cx-s*0.1,cy-s*0.45,cx+s*0.1,cy-s*0.25],fill=(230,230,235)); d.rounded_rectangle([cx-s*0.18,cy,cx+s*0.18,cy+s*0.3],radius=8*S,fill=WHT)
    d.text((cx,cy+s*0.15),lab,font=F(s/S*0.16),fill=INK,anchor="mm")
def ic_clock(d,cx,cy,s,col=WHT):
    s*=S; d.ellipse([cx-s/2,cy-s/2,cx+s/2,cy+s/2],fill=col,outline=(150,150,160),width=4*S)
    d.line([(cx,cy),(cx,cy-s*0.32)],fill=INK,width=int(s*0.06)); d.line([(cx,cy),(cx+s*0.22,cy+s*0.08)],fill=INK,width=int(s*0.06))
def ic_house(d,cx,cy,s,col=WHT):
    s*=S; d.polygon([(cx,cy-s*0.5),(cx+s*0.5,cy-s*0.05),(cx-s*0.5,cy-s*0.05)],fill=col); d.rectangle([cx-s*0.38,cy-s*0.05,cx+s*0.38,cy+s*0.45],fill=col)
    d.rectangle([cx-s*0.1,cy+s*0.15,cx+s*0.1,cy+s*0.45],fill=INK)
def ic_flame(d,cx,cy,s):
    s*=S; d.polygon([(cx,cy-s*0.5),(cx+s*0.32,cy),(cx+s*0.25,cy+s*0.35),(cx,cy+s*0.45),(cx-s*0.25,cy+s*0.35),(cx-s*0.32,cy)],fill=ORG)
    d.polygon([(cx,cy-s*0.1),(cx+s*0.15,cy+s*0.2),(cx,cy+s*0.38),(cx-s*0.15,cy+s*0.2)],fill=YEL)
def ic_oyster(d,cx,cy,s):
    s*=S; d.ellipse([cx-s*0.5,cy-s*0.3,cx+s*0.5,cy+s*0.35],fill=(150,150,140),outline=(90,90,85),width=4*S)
    d.ellipse([cx-s*0.36,cy-s*0.18,cx+s*0.36,cy+s*0.22],fill=(235,228,210)); d.ellipse([cx-s*0.2,cy-s*0.08,cx+s*0.2,cy+s*0.14],fill=(215,205,180))
def ic_pot(d,cx,cy,s):
    s*=S; d.rounded_rectangle([cx-s*0.45,cy-s*0.15,cx+s*0.45,cy+s*0.4],radius=s*0.08,fill=(170,175,190),outline=(90,95,110),width=3*S)
    d.rectangle([cx-s*0.5,cy-s*0.2,cx+s*0.5,cy-s*0.12],fill=(120,125,140))
    for dx in (-0.2,0,0.2): d.arc([cx+dx*s-s*0.06,cy-s*0.5,cx+dx*s+s*0.06,cy-s*0.25],200,340,fill=WHT,width=3*S)
    for k in range(5): d.polygon([(cx-s*0.4+k*s*0.2,cy+s*0.6),(cx-s*0.33+k*s*0.2,cy+s*0.45),(cx-s*0.26+k*s*0.2,cy+s*0.6)],fill=ORG)
def ic_hand(d,cx,cy,s,col=(255,210,170)):
    s*=S; d.rounded_rectangle([cx-s*0.28,cy-s*0.1,cx+s*0.28,cy+s*0.45],radius=s*0.14,fill=col)
    for i,dx in enumerate((-0.21,-0.07,0.07,0.21)): d.rounded_rectangle([cx+dx*s-s*0.06,cy-s*0.45+abs(dx)*s*0.3,cx+dx*s+s*0.06,cy],radius=s*0.06,fill=col)
    d.rounded_rectangle([cx-s*0.48,cy-s*0.02,cx-s*0.24,cy+s*0.12],radius=s*0.06,fill=col)
def ic_sponge(d,cx,cy,s):
    s*=S; d.rounded_rectangle([cx-s*0.45,cy-s*0.22,cx+s*0.45,cy+s*0.22],radius=s*0.1,fill=(255,215,80)); d.rounded_rectangle([cx-s*0.45,cy+s*0.05,cx+s*0.45,cy+s*0.22],radius=s*0.06,fill=(70,170,90))
    for k in range(8): d.ellipse([cx-s*0.35+k*s*0.1,cy-s*0.12,cx-s*0.31+k*s*0.1,cy-s*0.08],fill=(220,170,40))
def ic_humid(d,cx,cy,s):
    s*=S; d.rounded_rectangle([cx-s*0.3,cy-s*0.3,cx+s*0.3,cy+s*0.5],radius=s*0.2,fill=(235,240,250),outline=(140,150,170),width=3*S)
    d.rounded_rectangle([cx-s*0.22,cy-s*0.05,cx+s*0.22,cy+s*0.3],radius=s*0.08,fill=(120,190,255))
    for k in range(3): d.arc([cx-s*0.15+k*s*0.08,cy-s*0.75,cx+s*0.05+k*s*0.08,cy-s*0.3],200,320,fill=(220,235,255),width=4*S)
def ic_lungs(d,cx,cy,s,col=(255,120,130)):
    s*=S; d.line([(cx,cy-s*0.5),(cx,cy-s*0.1)],fill=col,width=int(s*0.06))
    d.ellipse([cx-s*0.46,cy-s*0.3,cx-s*0.06,cy+s*0.45],fill=col); d.ellipse([cx+s*0.06,cy-s*0.3,cx+s*0.46,cy+s*0.45],fill=col)
ICON=dict(strip=ic_strip,socket=ic_socket,heater=ic_heater,plug=ic_plug,drop=ic_drop,virus=ic_virus,person=ic_person,therm=ic_therm,cal=ic_cal,pill=ic_pill,
          shield=ic_shield,bottle=ic_bottle,clock=ic_clock,house=ic_house,flame=ic_flame,oyster=ic_oyster,pot=ic_pot,hand=ic_hand,sponge=ic_sponge,humid=ic_humid,lungs=ic_lungs)
def icon(d,name,cx,cy,s,**k): ICON[name](d,cx,cy,s,**k)
def save(im,path): im.resize((1080,1920),Image.LANCZOS).convert("RGB").save(path,quality=93); return path
# ---------------- transparent cut-outs (callout chips for art shots)
def chip_png(path,t,size=40,fill=WHT,bgc=RED,dot=None,outline=None):
    im=Image.new("RGBA",(1400*S,200*S),(0,0,0,0)); d=ImageDraw.Draw(im); chip(d,(700*S,100*S),t,size,fill,bgc,outline,dot)
    im=im.crop(im.getbbox()); im=im.resize((im.width//S,im.height//S),Image.LANCZOS); im.save(path); return im.width/1080
def label_png(path,lines,size=38,bgc=(255,255,255),fg=INK,accent=RED,w=560):
    """white rounded callout card with 1-3 lines; first line bold accent"""
    im=Image.new("RGBA",((w+60)*S,(len(lines)*size*1.5+70)*S.__int__() if False else int((len(lines)*size*1.45+60)*S)),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,im.width-1,im.height-1],radius=30*S,fill=bgc)
    d.rounded_rectangle([0,0,14*S,im.height-1],radius=7*S,fill=accent)
    y=30*S
    for i,l in enumerate(lines):
        f=F(size if i==0 else size*0.75, i==0); d.text((40*S,y),l,font=f,fill=accent if (i==0 and accent!=bgc) else fg,anchor="lt"); y+=int((size if i==0 else size*0.75)*1.45*S)
    im=im.resize((im.width//S,im.height//S),Image.LANCZOS); im.save(path); return im.width/1080
def bga(path,dim=0.45,blur=6,fx=0.5,fy=0.62,z=1.0):
    """full-bleed art background, darkened (more at top) so cards read; character stays visible in the lower half"""
    a=Image.open(path).convert("RGB"); r=max(W/a.width,H/a.height)*z; a=a.resize((int(a.width*r),int(a.height*r)),Image.LANCZOS)
    l=int(min(max(a.width*fx-W/2,0),a.width-W)); t=int(min(max(a.height*fy-H/2,0),a.height-H)); a=a.crop((l,t,l+W,t+H))
    if blur: a=a.filter(ImageFilter.GaussianBlur(blur*S))
    g=Image.new("L",(W,H)); gd=ImageDraw.Draw(g)
    for y in range(0,H,4): gd.rectangle([0,y,W,y+4],fill=int(255*(dim+(1-dim)*max(0,0.62-y/H)/0.62*0.6)))
    return Image.composite(Image.new("RGB",(W,H),(10,14,34)),a,g)
def bga(path,srcy=0.55,top=0.50,feather=0.10,dim=0.12):
    """navy infographic bg on top; the episode's cartoon art fills the lower part (from y=top), feathered in, character visible"""
    base=bg(); a=Image.open(path).convert("RGB"); r=W/a.width; a=a.resize((W,int(a.height*r)),Image.LANCZOS)
    h=int(H*(1-top)+H*feather); t=int(min(max(a.height*srcy-h/2,0),a.height-h)); a=a.crop((0,t,W,t+h))
    if dim: a=Image.blend(a,Image.new("RGB",a.size,(10,14,34)),dim)
    m=Image.new("L",a.size,255); md=ImageDraw.Draw(m); fh=int(H*feather)
    for y in range(fh): md.line([(0,y),(W,y)],fill=int(255*y/fh))
    base.paste(a,(0,H-h),m); return base
