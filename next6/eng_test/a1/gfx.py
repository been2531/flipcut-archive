from PIL import Image, ImageDraw, ImageFont, ImageFilter
import random, math, json
OUT="/workspace/wt-pair1/packages/kinetic/public/host/ep/a1-wall"
S=2; W,H=1080*S,1200*S
PB="/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-Black.ttf"
PBo="/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-Bold.ttf"
KR="/home/box/.fonts/NotoSansKR[wght].ttf"
def F(p,s): return ImageFont.truetype(p,s*S)
def FKR(s):
    f=ImageFont.truetype(KR,s*S)
    try: f.set_variation_by_axes([900])
    except Exception as e: print(e)
    return f
def bg(top=(18,28,58),bot=(40,30,52)):
    im=Image.new("RGB",(W,H)); d=ImageDraw.Draw(im)
    for y in range(H):
        t=y/H; d.line([(0,y),(W,y)],fill=tuple(int(top[i]+(bot[i]-top[i])*t) for i in range(3)))
    # soft vignette glow
    g=Image.new("L",(W,H),0); gd=ImageDraw.Draw(g); gd.ellipse([W*0.1,H*0.05,W*0.9,H*0.75],fill=70); g=g.filter(ImageFilter.GaussianBlur(160*S))
    im=Image.composite(Image.new("RGB",(W,H),(90,110,170)),im,g)
    return im
def label(d,xy,text,font,fill=(255,255,255),pad=(26,12),bgc=(20,24,36),outline=None,anchor="mm"):
    x,y=xy; b=d.textbbox((x,y),text,font=font,anchor=anchor)
    px,py=pad[0]*S,pad[1]*S
    d.rounded_rectangle([b[0]-px,b[1]-py,b[2]+px,b[3]+py],radius=(b[3]-b[1]+2*py)//2,fill=bgc,outline=outline,width=4*S if outline else 0)
    d.text((x,y),text,font=font,fill=fill,anchor=anchor)
def shadow(im,box,r=40,off=(0,24),alpha=110):
    sh=Image.new("L",im.size,0); sd=ImageDraw.Draw(sh); x0,y0,x1,y1=box
    sd.rounded_rectangle([x0+off[0]*S,y0+off[1]*S,x1+off[0]*S,y1+off[1]*S],radius=r*S,fill=alpha); sh=sh.filter(ImageFilter.GaussianBlur(28*S))
    im.paste((0,0,0),(0,0),sh)
def save(im,name): im.resize((1080,1200),Image.LANCZOS).save(f"{OUT}/{name}"); print(name)

# ---------- 1. cross-section: concrete vs gypsum
im=bg(); d=ImageDraw.Draw(im); R=random.Random(3)
cx=[W*0.27,W*0.73]; top,bot=H*0.25,H*0.74
# concrete slab (thick)
cw=300*S; x0=cx[0]-cw/2
shadow(im,(x0,top,x0+cw,bot)); d=ImageDraw.Draw(im)
d.rounded_rectangle([x0,top,x0+cw,bot],radius=18*S,fill=(150,152,158),outline=(70,72,80),width=6*S)
for _ in range(260):
    rx=R.uniform(x0+14*S,x0+cw-14*S); ry=R.uniform(top+14*S,bot-14*S); rr=R.uniform(4,13)*S
    c=R.choice([(120,122,128),(175,176,180),(105,104,110),(190,186,178)]); d.ellipse([rx-rr,ry-rr*0.8,rx+rr,ry+rr*0.8],fill=c)
for k in range(5):
    for xx in (x0+cw*0.3,x0+cw*0.7):
        yy=top+(k+0.5)*(bot-top)/5; d.ellipse([xx-20*S,yy-20*S,xx+20*S,yy+20*S],fill=(150,80,45),outline=(90,45,25),width=5*S)
# gypsum: two boards + cavity + stud
gw=170*S; gx0=cx[1]-gw/2
shadow(im,(gx0,top,gx0+gw,bot)); d=ImageDraw.Draw(im)
d.rectangle([gx0,top,gx0+gw,bot],fill=(36,44,70))  # hollow cavity (dark)
bt=34*S
for xx in (gx0,gx0+gw-bt):
    d.rounded_rectangle([xx,top,xx+bt,bot],radius=8*S,fill=(246,244,238),outline=(185,180,170),width=4*S)
for k in range(3):  # metal studs
    yy=top+(k+0.5)*(bot-top)/3; d.rectangle([gx0+bt,yy-14*S,gx0+gw-bt,yy+14*S],fill=(160,170,185),outline=(110,118,132),width=3*S)
# cavity hint text
d.text((cx[1],top+(bot-top)*0.5),"hollow",font=F(PBo,30),fill=(150,165,200),anchor="mm")
# labels
label(d,(cx[0],top-70*S),"CONCRETE",F(PB,54),fill=(255,255,255),bgc=(60,64,78))
label(d,(cx[1],top-70*S),"GYPSUM BOARD",F(PB,50),fill=(30,30,36),bgc=(250,236,140))
d.text((cx[0],bot+60*S),"solid & heavy",font=F(PBo,34),fill=(200,206,220),anchor="mm")
d.text((cx[1],bot+60*S),"thin & light",font=F(PBo,34),fill=(250,236,140),anchor="mm")
save(im,"xsection.png")
xs=dict(concrete=(cx[0]/W,(top+bot)/2/H),gypsum=(cx[1]/W,(top+bot)/2/H))

# ---------- 2. floor plan (top-down)
im=bg((20,30,52),(26,34,58)); d=ImageDraw.Draw(im)
L,Rr=110*S,W-110*S; T=170*S; Bal=760*S; B=1000*S; mid=W/2; wall=26*S
# corridor strip on top
d.rectangle([L,T-110*S,Rr,T],fill=(52,60,86)); d.text((W/2,T-55*S),"HALLWAY  /  STAIRS",font=F(PBo,32),fill=(150,160,190),anchor="mm")
# floors
d.rectangle([L,T,Rr,Bal],fill=(214,190,150))  # rooms (wood)
d.rectangle([L,Bal,Rr,B],fill=(160,168,180))  # balconies (tile)
for yy in range(int(Bal),int(B),int(40*S)): d.line([(L,yy),(Rr,yy)],fill=(148,156,168),width=2*S)
# outer walls
C=(40,42,50)
d.rectangle([L-wall/2,T-wall/2,Rr+wall/2,T+wall/2],fill=C)
d.rectangle([L-wall/2,T,L+wall/2,B],fill=C); d.rectangle([Rr-wall/2,T,Rr+wall/2,B],fill=C)
d.rectangle([L,B-6*S,Rr,B+6*S],fill=(120,128,140))  # balcony railing
d.rectangle([L,Bal-wall/2,Rr,Bal+wall/2],fill=C)   # wall between room and balcony
# balcony doors (gaps)
for dx in (L+170*S, mid+170*S):
    d.rectangle([dx,Bal-wall/2-2*S,dx+190*S,Bal+wall/2+2*S],fill=(150,200,235))
# party wall between units (concrete) down to balcony
d.rectangle([mid-wall/2,T,mid+wall/2,Bal+wall/2],fill=C)
# light partition on balcony (dashed light)
for yy in range(int(Bal+wall/2),int(B),int(34*S)):
    d.rectangle([mid-9*S,yy,mid+9*S,min(yy+20*S,B)],fill=(250,236,140))
# front doors (gaps at top)
for dx in (L+120*S, mid+120*S):
    d.rectangle([dx,T-wall/2-2*S,dx+150*S,T+wall/2+2*S],fill=(170,110,70))
# fire at unit A door
fx,fy=L+195*S,T+70*S
for k,(r,c) in enumerate([(95,(255,90,30)),(66,(255,160,40)),(38,(255,230,120))]):
    rr=r*S; d.polygon([(fx,fy-rr*1.5),(fx+rr*0.9,fy+rr*0.2),(fx+rr*0.5,fy+rr*0.9),(fx-rr*0.5,fy+rr*0.9),(fx-rr*0.9,fy+rr*0.2)],fill=c)
# labels
label(d,(L+(mid-L)/2,T+380*S),"YOU",F(PB,56),fill=(255,255,255),bgc=(40,46,66))
label(d,(mid+(Rr-mid)/2,T+380*S),"NEIGHBOR",F(PB,50),fill=(255,255,255),bgc=(40,46,66))
label(d,(L+(mid-L)/2,(Bal+B)/2),"BALCONY",F(PB,36),fill=(255,255,255),bgc=(70,78,98))
label(d,(mid+(Rr-mid)/2,(Bal+B)/2),"BALCONY",F(PB,36),fill=(255,255,255),bgc=(70,78,98))
save(im,"floorplan.png")
fp=dict(door=(fx/W,(T)/H),path=[(fx/W,(T+150*S)/H),(L/W+0.12,(T+420*S)/H),((L+260*S)/W,(Bal+120*S)/H),((mid-60*S)/W,(Bal+120*S)/H),((mid+200*S)/W,(Bal+120*S)/H),((mid+260*S)/W,(T+520*S)/H)],
        partition=(mid/W,(Bal+B)/2/H))

# ---------- 3. law card
im=bg((16,26,56),(10,16,36)); d=ImageDraw.Draw(im)
label(d,(W/2,120*S),"SOUTH KOREA",F(PB,40),fill=(255,255,255),bgc=(205,46,58))
d.text((W/2,215*S),"Building Act Decree · Art. 46",font=F(PB,48),fill=(255,255,255),anchor="mm")
# apartment block
bx0,bx1,by0,by1=70*S,340*S,300*S,920*S; nf=10
shadow(im,(bx0,by0,bx1,by1)); d=ImageDraw.Draw(im)
d.rectangle([bx0,by0,bx1,by1],fill=(64,72,100),outline=(30,34,48),width=5*S)
fh=(by1-by0)/nf
for i in range(nf):
    fl=nf-i; y=by0+i*fh
    for j in range(3):
        wx=bx0+24*S+j*82*S; on=fl>=4
        d.rectangle([wx,y+14*S,wx+60*S,y+fh-14*S],fill=(255,214,110) if on else (44,50,72))
    d.line([(bx0,y),(bx1,y)],fill=(40,46,66),width=3*S)
# bracket 4F+
yb=by0+(nf-4+1)*fh
d.line([(bx1+24*S,by0+8*S),(bx1+24*S,yb-8*S)],fill=(255,214,110),width=8*S)
d.text((bx1+40*S,(by0+yb)/2),"4F+",font=F(PB,50),fill=(255,214,110),anchor="lm")
# options
ox=640*S
def box(y,t1,t2,col):
    shadow(im,(ox-170*S,y-100*S,ox+330*S,y+100*S)); dd=ImageDraw.Draw(im)
    dd.rounded_rectangle([ox-170*S,y-100*S,ox+330*S,y+100*S],radius=30*S,fill=col,outline=(255,255,255),width=5*S)
    dd.text((ox+80*S,y-28*S),t1,font=F(PB,44),fill=(255,255,255),anchor="mm"); dd.text((ox+80*S,y+32*S),t2,font=F(PBo,32),fill=(230,236,250),anchor="mm")
box(560*S,"Escape space","on the balcony",(52,66,110))
d=ImageDraw.Draw(im); d.text((ox+80*S,690*S),"OR",font=F(PB,44),fill=(255,214,110),anchor="mm")
box(820*S,"Breakable wall","to the neighbor",(36,120,80))
save(im,"lawcard.png")
lc=dict(check=((ox+330*S)/W,(820*S-100*S)/H))

# ---------- 4. Korean escape-wall sign (cutout)
sw,sh=520*S,300*S; im=Image.new("RGBA",(sw+40*S,sh+40*S),(0,0,0,0)); d=ImageDraw.Draw(im)
d.rounded_rectangle([20*S,20*S,20*S+sw,20*S+sh],radius=24*S,fill=(0,140,70),outline=(255,255,255),width=10*S)
d.text((20*S+sw/2,20*S+95*S),"경량칸막이",font=FKR(78),fill=(255,255,255),anchor="mm")
d.text((20*S+sw/2,20*S+190*S),"ESCAPE WALL",font=F(PB,52),fill=(255,255,255),anchor="mm")
d.text((20*S+sw/2,20*S+252*S),"break in an emergency",font=F(PBo,30),fill=(220,255,230),anchor="mm")
im.resize((im.width//S,im.height//S),Image.LANCZOS).save(f"{OUT}/sign.png"); print("sign.png")
json.dump(dict(xs=xs,fp=fp,lc=lc),open("gfx_anchors.json","w"),indent=1)
