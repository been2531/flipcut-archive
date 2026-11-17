"""In-scene infographic renderer: Grok art + drawn elements in IMAGE space (they move with the camera).
Each Scene renders to a 1080x1920 30fps mp4 used as a Remotion video plate."""
import math, subprocess, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FPS=30; SW,SH=1080,1920; BW,BH=1512,2688; K=BW/SW   # base canvas (image space), K = base px per screen px at z=1
FB="/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-Black.ttf"
FS="/usr/share/fonts/truetype/sand-box/google/Poppins/Poppins-Bold.ttf"
def font(px,bold=True): return ImageFont.truetype(FB if bold else FS,int(px))
RED=(232,50,60); YEL=(255,214,0); GRN=(43,190,100); WHT=(255,255,255); INK=(28,32,48); BLU=(70,140,240); NAVY=(18,26,61)
def clamp(v,a,b): return max(a,min(b,v))
def eio(t): t=clamp(t,0,1); return 4*t**3 if t<.5 else 1-(-2*t+2)**3/2
def eo(t): t=clamp(t,0,1); return 1-(1-t)**3
def back(t): t=clamp(t,0,1); c=1.9; return 1+(c+1)*(t-1)**3+c*(t-1)**2
# ------------------------------------------------------------------ sprites (RGBA, sizes in screen px * K)
def _shadow(im,r=18,off=10,a=90):
    m=im.split()[3].point(lambda v:int(v*a/255)); sh=Image.new("RGBA",(im.width+4*r,im.height+4*r+off),(0,0,0,0))
    blk=Image.new("RGBA",im.size,(0,0,0,255)); blk.putalpha(m); sh.paste(blk,(2*r,2*r+off),blk); sh=sh.filter(ImageFilter.GaussianBlur(r))
    sh.alpha_composite(im,(2*r,2*r)); return sh
def chip(text,size=40,bg=WHT,fg=INK,mark=None,outline=None,pad=(30,14)):
    s=size*K; f=font(s); px,py=pad[0]*K,pad[1]*K
    tw=f.getlength(text); th=s*1.0; mk=s*1.15 if mark else 0
    w=int(tw+2*px+(mk+px*0.5 if mark else 0)); h=int(th+2*py)
    im=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,w-1,h-1],radius=h//2,fill=bg,outline=outline,width=int(5*K) if outline else 0)
    x=px
    if mark:
        cy=h/2; r=mk/2; col=GRN if mark=="ok" else RED
        d.ellipse([x,cy-r,x+2*r,cy+r],fill=col); lw=int(s*0.14)
        if mark=="ok": d.line([(x+r*0.5,cy),(x+r*0.9,cy+r*0.4),(x+r*1.55,cy-r*0.45)],fill=WHT,width=lw,joint="curve")
        else: d.line([(x+r*0.6,cy-r*0.6),(x+r*1.4,cy+r*0.6)],fill=WHT,width=lw); d.line([(x+r*1.4,cy-r*0.6),(x+r*0.6,cy+r*0.6)],fill=WHT,width=lw)
        x+=mk+px*0.5
    d.text((x,h/2),text,font=f,fill=fg,anchor="lm"); return _shadow(im)
def note(lines,paper=(255,236,140),w=300,size=44,fg=INK,sub=None,rot_tape=True):
    W=int(w*K); s=size*K; f=font(s); fs=font(s*0.62,False)
    hh=int(s*1.25*len(lines)+(s*0.9 if sub else 0)+60*K)
    im=Image.new("RGBA",(W,hh+int(30*K)),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,int(18*K),W-1,hh+int(18*K)],radius=int(14*K),fill=paper)
    y=int(18*K)+30*K+s*0.55
    for ln in lines: d.text((W/2,y),ln,font=f,fill=fg,anchor="mm"); y+=s*1.25
    if sub: d.text((W/2,y-s*0.2),sub,font=fs,fill=(90,90,100),anchor="mm")
    d.rectangle([W/2-60*K,0,W/2+60*K,int(40*K)],fill=(255,255,255,170))
    return _shadow(im)
def calendar(top,big,w=300,col=RED):
    W=int(w*K); H=int(W*1.05); im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,int(20*K),W-1,H-1],radius=int(18*K),fill=WHT)
    d.rounded_rectangle([0,int(20*K),W-1,int(20*K+W*0.3)],radius=int(18*K),fill=col); d.rectangle([0,int(20*K+W*0.15),W-1,int(20*K+W*0.3)],fill=col)
    for x in (W*0.28,W*0.72): d.rounded_rectangle([x-9*K,0,x+9*K,int(46*K)],radius=int(8*K),fill=(70,70,80))
    d.text((W/2,20*K+W*0.15),top,font=font(W*0.17),fill=WHT,anchor="mm")
    d.text((W/2,20*K+W*0.3+(H-20*K-W*0.3)/2),big,font=font(W*0.30),fill=INK,anchor="mm"); return _shadow(im)
def schedule(active,labels=("EVERY DAY","EVERY 2 DAYS","EVERY WEEK"),w=900):
    W=int(w*K); cw=W/3; H=int(150*K); im=Image.new("RGBA",(W,H+int(20*K)),(0,0,0,0)); d=ImageDraw.Draw(im)
    for i,lab in enumerate(labels):
        x0=i*cw+6*K; x1=(i+1)*cw-6*K; on=i==active; done=i<active
        fill=(255,255,255) if on else ((235,248,238) if done else (255,255,255,170))
        d.rounded_rectangle([x0,10*K,x1,H],radius=int(22*K),fill=fill,outline=YEL if on else None,width=int(8*K) if on else 0)
        d.text(((x0+x1)/2,10*K+(H-10*K)*0.36),f"{i+1}",font=font(46*K),fill=RED if on else ((GRN) if done else (150,150,160)),anchor="mm")
        d.text(((x0+x1)/2,10*K+(H-10*K)*0.76),lab,font=font(27*K),fill=INK if (on or done) else (150,150,160),anchor="mm")
        if done:
            cx,cy,r=x1-26*K,10*K+24*K,18*K; d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=GRN); d.line([(cx-r*.5,cy),(cx-r*.1,cy+r*.4),(cx+r*.55,cy-r*.45)],fill=WHT,width=int(6*K))
    return _shadow(im)
def drop_num(n,size=110,col=(80,160,250)):
    s=int(size*K); im=Image.new("RGBA",(s,int(s*1.3)),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.ellipse([0,s*0.3,s,s*1.3-1],fill=col); d.polygon([(s*0.5,0),(s*0.08,s*0.62),(s*0.92,s*0.62)],fill=col)
    d.ellipse([s*0.22,s*0.55,s*0.38,s*0.75],fill=(255,255,255,140))
    d.text((s/2,s*0.84),str(n),font=font(s*0.5),fill=WHT,anchor="mm"); return _shadow(im,12,6,70)
def puff(r=120):
    R=int(r*K); im=Image.new("RGBA",(R*4,R*4),(0,0,0,0)); ImageDraw.Draw(im).ellipse([R,R,3*R,3*R],fill=(255,255,255,150)); return im.filter(ImageFilter.GaussianBlur(R*0.45))
def lungs(size=230,col=(255,120,130)):
    s=int(size*K); im=Image.new("RGBA",(s,s),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([s*0.46,s*0.06,s*0.54,s*0.42],radius=int(s*0.04),fill=(230,230,236))
    d.line([(s*0.5,s*0.38),(s*0.36,s*0.48)],fill=(230,230,236),width=int(s*0.06)); d.line([(s*0.5,s*0.38),(s*0.64,s*0.48)],fill=(230,230,236),width=int(s*0.06))
    d.ellipse([s*0.06,s*0.26,s*0.46,s*0.96],fill=col); d.ellipse([s*0.54,s*0.26,s*0.94,s*0.96],fill=col)
    d.ellipse([s*0.14,s*0.40,s*0.26,s*0.56],fill=(255,255,255,90)); return _shadow(im,14,8,80)
def bubble(w=520,h=330):
    W,H=int(w*K),int(h*K); im=Image.new("RGBA",(W,int(H*1.35)),(0,0,0,0)); d=ImageDraw.Draw(im)
    for (cx,cy,r) in [(0.25,0.42,0.30),(0.5,0.33,0.36),(0.75,0.42,0.30),(0.38,0.62,0.28),(0.64,0.62,0.28)]:
        d.ellipse([W*cx-H*r*1.15,H*cy-H*r,W*cx+H*r*1.15,H*cy+H*r],fill=WHT)
    for (cx,cy,r) in [(0.30,1.02,0.07),(0.22,1.20,0.045)]: d.ellipse([W*cx-H*r,H*cy-H*r,W*cx+H*r,H*cy+H*r],fill=WHT)
    return _shadow(im,16,8,70)
def jug(label,body=(245,245,250),cap=(80,140,240),w=150):
    s=int(w*K); im=Image.new("RGBA",(s,int(s*1.5)),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([s*0.1,s*0.35,s*0.9,s*1.45],radius=int(s*0.16),fill=body,outline=(170,175,190),width=int(3*K))
    d.rounded_rectangle([s*0.3,s*0.12,s*0.62,s*0.4],radius=int(s*0.05),fill=body,outline=(170,175,190),width=int(3*K))
    d.rounded_rectangle([s*0.27,0,s*0.65,s*0.16],radius=int(s*0.04),fill=cap)
    d.arc([s*0.55,s*0.38,s*1.02,s*0.85],-80,80,fill=(170,175,190),width=int(10*K))
    d.rounded_rectangle([s*0.18,s*0.75,s*0.82,s*1.08],radius=int(8*K),fill=(255,255,255))
    f=font(s*0.17); d.text((s*0.5,s*0.915),label,font=f,fill=INK,anchor="mm"); return im
def soapbar(w=170):
    s=int(w*K); im=Image.new("RGBA",(s,int(s*0.9)),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,s*0.35,s-1,s*0.85],radius=int(s*0.16),fill=(255,180,205),outline=(220,140,170),width=int(3*K))
    for (x,y,r) in [(0.25,0.2,0.1),(0.45,0.1,0.07),(0.62,0.22,0.09),(0.8,0.12,0.06)]: d.ellipse([s*(x-r),s*(y-r)+s*0.1,s*(x+r),s*(y+r)+s*0.1],outline=(160,190,230),width=int(3*K),fill=(255,255,255,120))
    d.text((s/2,s*0.6),"SOAP",font=font(s*0.22),fill=(150,60,95),anchor="mm"); return im

# ---- e5 sprites
def sticker_text(lines,w=520,col=RED,sub=None):
    W=int(w*K); fs=W*0.17
    while font(fs).getlength(lines)>W*0.92: fs*=0.95
    f=font(fs); im=Image.new("RGBA",(W,int(W*0.42)),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.text((W/2,W*0.15),lines,font=f,fill=col,anchor="mm")
    if sub: d.text((W/2,W*0.32),sub,font=font(min(W*0.075,W*0.9/max(1,len(sub))*1.6)),fill=INK,anchor="mm")
    return im
def thermo(val,h=420,goal=85,lab=None,top_v=100):
    H=int(h*K); W=int(H*0.62); im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    cx=W*0.20; tw=W*0.15; br=W*0.14
    d.rounded_rectangle([cx-tw/2-6*K,H*0.02,cx+tw/2+6*K,H-br*1.6],radius=int(tw/2+6*K),fill=WHT)
    d.ellipse([cx-br-6*K,H-br*2-12*K,cx+br+6*K,H-1],fill=WHT)
    top=H*0.06; bot=H-br*1.8; lvl=bot-(bot-top)*clamp(val/top_v,0,1)
    col=RED if val>=goal else (255,150,60)
    d.rounded_rectangle([cx-tw/2+5*K,lvl,cx+tw/2-5*K,bot+10*K],radius=int(tw/3),fill=col)
    d.ellipse([cx-br,H-br*2-6*K,cx+br,H-6*K],fill=col)
    gy=bot-(bot-top)*goal/top_v; d.line([(cx+tw/2+10*K,gy),(W*0.62,gy)],fill=INK,width=int(5*K))
    d.text((W*0.64,gy),lab or f"{goal}°C",font=font(W*0.115),fill=RED if val>=goal else INK,anchor="lm")
    return _shadow(im,14,8,80)
def donut(pct="49%",size=360,hl=(11,0,1),sub="DEC–FEB",frac=None,col=(80,150,240)):
    S_=int(size*K); im=Image.new("RGBA",(S_,S_),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.ellipse([0,0,S_-1,S_-1],fill=WHT); m=S_*0.07; r=S_*0.16
    if frac is not None:
        d.arc([m,m,S_-m,S_-m],0,360,fill=(220,226,236),width=int(r)); d.arc([m,m,S_-m,S_-m],-90,-90+360*frac,fill=col,width=int(r))
        d.text((S_/2,S_*0.47),pct,font=font(S_*0.18),fill=INK,anchor="mm"); d.text((S_/2,S_*0.63),sub,font=font(S_*0.09),fill=col,anchor="mm"); return _shadow(im,14,8,80)
    for i in range(12):
        a0=-90+i*30+2; a1=a0+26
        d.arc([m,m,S_-m,S_-m],a0,a1,fill=col if i in hl else (220,226,236),width=int(r))
    d.text((S_/2,S_*0.47),pct,font=font(S_*0.2),fill=INK,anchor="mm")
    d.text((S_/2,S_*0.62),sub,font=font(S_*0.075),fill=col,anchor="mm")
    return _shadow(im,14,8,80)
def timer_ring(frac,label,size=260,col=GRN):
    S_=int(size*K); im=Image.new("RGBA",(S_,S_),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.ellipse([0,0,S_-1,S_-1],fill=WHT); m=S_*0.08
    d.arc([m,m,S_-m,S_-m],0,360,fill=(225,230,238),width=int(S_*0.1))
    if frac>0: d.arc([m,m,S_-m,S_-m],-90,-90+360*clamp(frac,0,1),fill=col,width=int(S_*0.1))
    d.text((S_/2,S_/2),label,font=font(S_*0.26),fill=INK,anchor="mm"); return _shadow(im,14,8,80)
def snowflake(size=60,col=(255,255,255,230)):
    s=int(size*K); im=Image.new("RGBA",(s,s),(0,0,0,0)); d=ImageDraw.Draw(im); c=s/2; w=max(2,int(s*0.08))
    for a in range(0,180,60):
        dx=math.cos(math.radians(a))*s*0.46; dy=math.sin(math.radians(a))*s*0.46
        d.line([(c-dx,c-dy),(c+dx,c+dy)],fill=col,width=w)
    return im
# ------------------------------------------------------------------ elements (image-fraction coords)
class El:
    def __init__(s,t0,t1=None,fade=0.2): s.t0=t0; s.t1=t1; s.fade=fade
    def alpha(s,t):
        if t<s.t0: return 0
        if s.t1 is not None and t>s.t1: return clamp(1-(t-s.t1)/s.fade,0,1)
        return 1
class Sprite(El):
    def __init__(s,img,pos,t0,t1=None,anim="pop",rot=0,scale=1.0,sfx="pop",drift=(0,0)):
        super().__init__(t0,t1); s.img=img; s.pos=pos; s.anim=anim; s.rot=rot; s.scale=scale; s.sfx=sfx; s.drift=drift
    def draw(s,base,d,t):
        a=s.alpha(t)
        if a<=0: return
        u=t-s.t0; sc=s.scale; rot=s.rot; dx,dy=s.drift[0]*u,s.drift[1]*u
        if s.anim=="pop": sc*= 0.3+0.7*back(u/0.28) if u<0.28 else 1
        elif s.anim=="swing": sc*= 0.3+0.7*back(u/0.3) if u<0.3 else 1; rot+= 9*math.exp(-u*3.5)*math.sin(u*11)
        elif s.anim=="drop": dy-= 0.05*(1-eo(u/0.35))
        elif s.anim=="fade": a*=clamp(u/0.3,0,1)
        im=s.img
        if sc!=1 or rot: im=im.resize((max(1,int(im.width*sc)),max(1,int(im.height*sc))),Image.BICUBIC).rotate(rot,Image.BICUBIC,expand=True)
        if a<1: al=im.split()[3].point(lambda v:int(v*a)); im=im.copy(); im.putalpha(al)
        x=int((s.pos[0]+dx)*BW-im.width/2); y=int((s.pos[1]+dy)*BH-im.height/2); base.alpha_composite(im,(x,y)) if base.mode=="RGBA" else base.paste(im,(x,y),im)
def _poly(pts,n=24):
    if len(pts)==2: return [(pts[0][0]+(pts[1][0]-pts[0][0])*i/n,pts[0][1]+(pts[1][1]-pts[0][1])*i/n) for i in range(n+1)]
    out=[]; P=[pts[0]]+pts+[pts[-1]]
    for i in range(1,len(P)-2):
        p0,p1,p2,p3=P[i-1],P[i],P[i+1],P[i+2]
        for k in range(n):
            t=k/n; t2,t3=t*t,t*t*t
            out.append(tuple(0.5*((2*p1[j])+(-p0[j]+p2[j])*t+(2*p0[j]-5*p1[j]+4*p2[j]-p3[j])*t2+(-p0[j]+3*p1[j]-3*p2[j]+p3[j])*t3) for j in range(2)))
    out.append(pts[-1]); return out
class Line(El):
    """progressive polyline/curve; dashed optional; arrow head; anchor dot"""
    def __init__(s,pts,t0,dur=0.4,t1=None,col=WHT,w=10,dash=0,head=0,dot=0,outline=INK,sfx="path"):
        super().__init__(t0,t1); s.P=_poly(pts); s.dur=dur; s.col=col; s.w=w; s.dash=dash; s.head=head; s.dot=dot; s.ol=outline; s.sfx=sfx
        L=[0]
        for a,b in zip(s.P,s.P[1:]): L.append(L[-1]+math.hypot((b[0]-a[0])*BW,(b[1]-a[1])*BH))
        s.L=L
    def draw(s,base,d,t):
        a=s.alpha(t)
        if a<=0: return
        p=eio((t-s.t0)/s.dur); head=s.L[-1]*p; pts=[]
        for i,q in enumerate(s.P):
            if s.L[i]<=head: pts.append((q[0]*BW,q[1]*BH))
            else:
                a0=s.P[i-1]; f=(head-s.L[i-1])/max(1e-6,s.L[i]-s.L[i-1]); pts.append(((a0[0]+(q[0]-a0[0])*f)*BW,(a0[1]+(q[1]-a0[1])*f)*BH)); break
        w=int(s.w*K); col=s.col+(int(255*a),)
        segs=[pts]
        if s.dash:
            segs=[]; acc=0; on=True; cur=[pts[0]]; D=s.dash*K
            for q0,q1 in zip(pts,pts[1:]):
                seg=math.hypot(q1[0]-q0[0],q1[1]-q0[1]); pos=0
                while pos<seg:
                    step=min(D-acc,seg-pos); pos+=step; acc+=step; q=(q0[0]+(q1[0]-q0[0])*pos/max(seg,1e-6),q0[1]+(q1[1]-q0[1])*pos/max(seg,1e-6))
                    if on: cur.append(q)
                    if acc>=D:
                        if on and len(cur)>1: segs.append(cur)
                        on=not on; acc=0; cur=[q]
            if on and len(cur)>1: segs.append(cur)
        for sg in segs:
            if s.ol: d.line(sg,fill=s.ol+(int(200*a),),width=w+int(6*K),joint="curve")
        for sg in segs: d.line(sg,fill=col,width=w,joint="curve")
        if s.dot:
            r=s.dot*K; x,y=pts[0]; d.ellipse([x-r-3*K,y-r-3*K,x+r+3*K,y+r+3*K],fill=(s.ol or INK)+(int(220*a),)); d.ellipse([x-r,y-r,x+r,y+r],fill=col)
        if s.head and len(pts)>1 and p>0.15:
            (x0,y0),(x1,y1)=pts[-2],pts[-1]; ang=math.atan2(y1-y0,x1-x0); h=s.head*K
            tri=[(x1+h*0.35*math.cos(ang),y1+h*0.35*math.sin(ang)),(x1-h*math.cos(ang-0.5),y1-h*math.sin(ang-0.5)),(x1-h*math.cos(ang+0.5),y1-h*math.sin(ang+0.5))]
            if s.ol: d.polygon(tri,fill=s.ol+(int(200*a),),outline=s.ol+(int(200*a),),width=int(4*K))
            d.polygon(tri,fill=col)
class Ring(El):
    """prohibition ring (+slash) drawn around a point"""
    def __init__(s,c,r,t0,dur=0.35,t1=None,col=RED,w=22,slash=True,sfx="stampbig"):
        super().__init__(t0,t1); s.c=c; s.r=r; s.dur=dur; s.col=col; s.w=w; s.slash=slash; s.sfx=sfx
    def draw(s,base,d,t):
        a=s.alpha(t)
        if a<=0: return
        p=eio((t-s.t0)/s.dur); cx,cy=s.c[0]*BW,s.c[1]*BW*0+s.c[1]*BH; R=s.r*BW; w=int(s.w*K); col=s.col+(int(235*a),)
        d.arc([cx-R,cy-R,cx+R,cy+R],-90,-90+360*min(1,p*1.4),fill=col,width=w)
        if s.slash and p>0.6:
            q=(p-0.6)/0.4; ang=math.radians(-45); x0,y0=cx-R*math.cos(ang)*0.92,cy-R*math.sin(ang)*0.92
            d.line([(x0,y0),(x0+(2*R*math.cos(ang)*0.92)*q,y0+(2*R*math.sin(ang)*0.92)*q)],fill=col,width=w)
class Pulse(El):
    def __init__(s,c,r,t0,t1=None,col=RED,period=0.9,n=2,w=8):
        super().__init__(t0,t1); s.c=c; s.r=r; s.col=col; s.per=period; s.n=n; s.w=w; s.sfx=None
    def draw(s,base,d,t):
        a=s.alpha(t)
        if a<=0: return
        for k in range(s.n):
            ph=((t-s.t0)/s.per+k/s.n)%1; R=s.r*BW*(0.5+0.9*ph); al=int(220*a*(1-ph))
            cx,cy=s.c[0]*BW,s.c[1]*BH; d.ellipse([cx-R,cy-R,cx+R,cy+R],outline=s.col+(al,),width=int(s.w*K))
class Tint(El):
    """soft ellipse tint (e.g. old water) that can cross-fade colour"""
    def __init__(s,c,rx,ry,t0,t1=None,col=(190,160,60),alpha=0.45,to=None,tswap=None):
        super().__init__(t0,t1,0.3); s.c=c; s.rx=rx; s.ry=ry; s.col=col; s.al=alpha; s.to=to; s.tsw=tswap; s.sfx=None
        m=Image.new("L",(int(rx*BW*2.4),int(ry*BH*2.4)),0); ImageDraw.Draw(m).ellipse([rx*BW*0.2,ry*BH*0.2,rx*BW*2.2,ry*BH*2.2],fill=255); s.mask=m.filter(ImageFilter.GaussianBlur(ry*BH*0.15))
    def draw(s,base,d,t):
        a=s.alpha(t)*clamp((t-s.t0)/0.3,0,1)
        if a<=0: return
        col=s.col
        if s.to and s.tsw is not None and t>s.tsw:
            k=clamp((t-s.tsw)/0.4,0,1); col=tuple(int(s.col[i]+(s.to[i]-s.col[i])*k) for i in range(3))
        lay=Image.new("RGBA",s.mask.size,col+(255,)); lay.putalpha(s.mask.point(lambda v:int(v*a*s.al)))
        base.alpha_composite(lay,(int(s.c[0]*BW-s.mask.width/2),int(s.c[1]*BH-s.mask.height/2)))
class Particles(El):
    def __init__(s,img,emit,t0,t1=None,rate=4,life=1.6,vel=(0,-0.08),spread=0.05,seed=1,grow=1.6):
        super().__init__(t0,t1,0.5); s.img=img; s.e=emit; s.rate=rate; s.life=life; s.v=vel; s.sp=spread; s.seed=seed; s.grow=grow; s.sfx=None
    def draw(s,base,d,t):
        if t<s.t0: return
        n=int((t-s.t0)*s.rate)+1
        for i in range(max(0,n-int(s.rate*s.life)-1),n):
            born=s.t0+i/s.rate; u=(t-born)/s.life
            if u<0 or u>1: continue
            if s.t1 is not None and born>s.t1: continue
            h=math.sin(i*12.9898+s.seed)*43758.5453%1; h2=math.sin(i*78.233+s.seed)*12345.678%1
            x=s.e[0]+(h-0.5)*s.sp+s.v[0]*u*s.life+math.sin(u*5+i)*0.01; y=s.e[1]+s.v[1]*u*s.life
            sc=0.5+s.grow*u*(0.7+0.6*h2); al=math.sin(math.pi*u)*0.9
            im=s.img.resize((max(1,int(s.img.width*sc)),max(1,int(s.img.height*sc))),Image.BILINEAR)
            im.putalpha(im.split()[3].point(lambda v:int(v*al)))
            base.alpha_composite(im,(int(x*BW-im.width/2),int(y*BH-im.height/2)))
# ------------------------------------------------------------------ scene
class Scene:
    def __init__(s,art,dur,cam0,cam1=None,ease="io"):
        s.art=art; s.dur=dur; s.c0=cam0; s.c1=cam1 or cam0; s.ease=ease; s.els=[]
    def add(s,*els): s.els+=els; return s
    def cam(s,t):
        k=eio(t/s.dur) if s.ease=="io" else clamp(t/s.dur,0,1)
        return tuple(s.c0[i]+(s.c1[i]-s.c0[i])*k for i in range(3))
    def to_screen(s,t,ix,iy):
        z,x,y=s.cam(t); iw,ih=SW*z,SH*z
        left=clamp(SW/2-x*iw,SW-iw,0); top=clamp(SH/2-y*ih,SH-ih,0)
        return round((left+ix*iw)/SW,4),round((top+iy*ih)/SH,4)
    def sfx(s):
        return [(e.sfx,e.t0) for e in s.els if getattr(e,"sfx",None)]
    def render(s,out):
        a=Image.open(s.art).convert("RGB")
        r=BW/a.width; a=a.resize((BW,int(a.height*r)),Image.LANCZOS)
        if a.height!=BH: a=a.resize((BW,BH),Image.LANCZOS)
        N=int(round(s.dur*FPS)); a=a.convert("RGBA")
        p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{SW}x{SH}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","medium","-crf","15","-pix_fmt","yuv420p",out],stdin=subprocess.PIPE)
        for f in range(N):
            t=f/FPS; fr=a.copy(); d=ImageDraw.Draw(fr,"RGBA")
            for e in s.els: e.draw(fr,d,t)
            z,x,y=s.cam(t); iw,ih=SW*z,SH*z
            left=clamp(SW/2-x*iw,SW-iw,0); top=clamp(SH/2-y*ih,SH-ih,0)
            u0,v0=-left/iw,-top/ih; box=(u0*BW,v0*BH,(u0+1/z)*BW,(v0+1/z)*BH)
            p.stdin.write(fr.convert("RGB").transform((SW,SH),Image.EXTENT,box,Image.BICUBIC).tobytes())
        p.stdin.close(); p.wait(); return out

def switch(on,size=200):
    s_=int(size*K); im=Image.new("RGBA",(s_,int(s_*1.4)),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,s_-1,int(s_*1.4)-1],radius=int(s_*0.14),fill=WHT,outline=(200,205,215),width=int(4*K))
    x0,x1=s_*0.28,s_*0.72; y0,y1=s_*0.22,s_*1.18
    d.rounded_rectangle([x0,y0,x1,y1],radius=int(s_*0.08),fill=(225,230,238))
    if on: d.rounded_rectangle([x0+6*K,y0+6*K,x1-6*K,(y0+y1)/2],radius=int(s_*0.06),fill=GRN)
    else: d.rounded_rectangle([x0+6*K,(y0+y1)/2,x1-6*K,y1-6*K],radius=int(s_*0.06),fill=(150,155,170))
    d.text((s_/2,s_*0.11),"ON",font=font(s_*0.13),fill=GRN if on else (160,165,175),anchor="mm")
    return _shadow(im,14,8,80)

def meter(frac,label="LOAD",w=420):
    W=int(w*K); H=int(W*0.30); im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,W-1,H-1],radius=H//2,fill=WHT)
    f=font(H*0.36); lw=f.getlength(label)+H*0.5; d.text((H*0.35,H/2),label,font=f,fill=INK,anchor="lm")
    x0,x1,y0,y1=lw,W-H*0.3,H*0.3,H*0.7; d.rounded_rectangle([x0,y0,x1,y1],radius=int((y1-y0)/2),fill=(225,230,238))
    col=GRN if frac<0.5 else ((255,170,0) if frac<0.8 else RED)
    if frac>0: d.rounded_rectangle([x0,y0,x0+(x1-x0)*clamp(frac,0.06,1),y1],radius=int((y1-y0)/2),fill=col)
    return _shadow(im,14,8,80)
def bignum(txt,size=150,col=INK,stroke=WHT):
    f=font(size*K); w=int(f.getlength(txt)+size*K*0.4); h=int(size*K*1.3); im=Image.new("RGBA",(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.text((w/2,h/2),txt,font=f,fill=col,anchor="mm",stroke_width=int(size*K*0.07),stroke_fill=stroke); return _shadow(im,12,6,70)

def months(hl=(11,0),w=420,vals=None,col=RED):
    W=int(w*K); H=int(W*0.62); im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,W-1,H-1],radius=int(W*0.06),fill=WHT)
    vals=vals or [0.55 if i in hl else 0.18+0.05*((i*7)%3) for i in range(12)]
    lab="JFMAMJJASOND"; bw=W*0.86/12; x0=W*0.07; base=H*0.80
    for i in range(12):
        h=H*0.62*vals[i]/max(vals); x=x0+i*bw
        d.rounded_rectangle([x+bw*0.15,base-h,x+bw*0.85,base],radius=int(bw*0.2),fill=col if i in hl else (205,212,225))
        d.text((x+bw/2,base+H*0.09),lab[i],font=font(H*0.09),fill=INK if i in hl else (150,155,170),anchor="mm")
    return _shadow(im,14,8,80)
def causebars(hl=0,w=520,rows=(("CARELESSNESS",45),("ELECTRICAL",31),("MECHANICAL",19))):
    W=int(w*K); rh=W*0.13; H=int(rh*len(rows)+W*0.06); im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,W-1,H-1],radius=int(W*0.05),fill=WHT)
    f=font(rh*0.34); lx=W*0.05; bx=W*0.47; bmax=W*0.36
    for i,(n,v) in enumerate(rows):
        y=W*0.03+rh*i+rh/2; on=(i==hl)
        d.text((lx,y),n,font=f,fill=INK if on else (140,145,160),anchor="lm")
        d.rounded_rectangle([bx,y-rh*0.22,bx+bmax*v/45,y+rh*0.22],radius=int(rh*0.2),fill=RED if on else (205,212,225))
        d.text((bx+bmax*v/45+W*0.015,y),f"{v}%",font=f,fill=INK if on else (140,145,160),anchor="lm")
    return _shadow(im,14,8,80)
def stackbar(a,b,la,lb,w=560,ca=(255,140,60),cb=(120,170,240)):
    W=int(w*K); H=int(W*0.16); im=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,W-1,H-1],radius=H//2,fill=WHT); p=H*0.18; x0,x1=p,W-p; xm=x0+(x1-x0)*a/(a+b)
    d.rounded_rectangle([x0,p,x1,H-p],radius=int((H-2*p)/2),fill=cb); d.rounded_rectangle([x0,p,xm,H-p],radius=int((H-2*p)/2),fill=ca); d.rectangle([xm-H*0.2,p,xm,H-p],fill=ca)
    f=font(H*0.34); d.text(((x0+xm)/2,H/2),la,font=f,fill=WHT,anchor="mm"); d.text(((xm+x1)/2,H/2),lb,font=f,fill=WHT,anchor="mm")
    return _shadow(im,14,8,80)
