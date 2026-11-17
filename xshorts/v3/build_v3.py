import json,math,subprocess,sys,os,numpy as np,soundfile as sf
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H,FPS,SR=1080,1920,30,48000
WK="/workspace/xshorts/work/ep02"; O="/workspace/xshorts/v3/ep02"; os.makedirs(O,exist_ok=True)
OUT="/workspace/xshorts/out/v3/ep02.mp4"
F="/workspace/wt-pair1/video/channel/cta/fonts/Pretendard-Bold.otf"
BH="/workspace/wt-pair1/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf"
_fc={}
def fo(p,s):
    k=(p,int(s))
    if k not in _fc:_fc[k]=ImageFont.truetype(p,int(s))
    return _fc[k]
def safe(t,p): return F if (p==BH and any(c in "−↓↑→≠·%" for c in t)) else p
G,R,Wc,C,Y=(53,208,127),(255,90,90),(245,245,248),(79,209,255),(255,209,102)
import soundfile as _sf
_s0=json.load(open(f"{WK}/subs.json")); subs=[]; _t=0.0
for _i,_x in enumerate(_s0):
    _d=len(_sf.read(f"{O}/a/v{_i:02d}.wav")[0])/SR; _sl=max(_d+0.12,1.25) if _i<len(_s0)-1 else max(2.0,_d+0.3)
    subs.append(dict(start=round(_t,3),end=round(_t+_sl,3),text=_x["text"])); _t+=_sl
json.dump(subs,open(f"{O}/subs.json","w"),ensure_ascii=False); T=subs[-1]["end"]; N=int(round(T*FPS))
TITLE=("이 NVIDIA,","주식을 찍어낸 걸까?"); CREDIT="출처 NVIDIA 10-Q 2026 (발행주식 수)"
# ---------- backgrounds (abstract, code-generated) ----------
BW,BHh=1240,2200
def mkbg(seed,hue):
    r=np.random.default_rng(seed); yy,xx=np.mgrid[0:BHh,0:BW].astype(np.float32)
    img=np.zeros((BHh,BW,3),np.float32)+np.array([8,9,14],np.float32)
    for _ in range(3):
        cx,cy=r.uniform(0,BW),r.uniform(0,BHh); s=r.uniform(350,700)
        g=np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*s*s))
        img+=g[...,None]*np.array(hue,np.float32)*r.uniform(.5,1)
    grid=((xx%90<1.5)|(yy%90<1.5)).astype(np.float32)*7; img+=grid[...,None]
    for _ in range(70):
        cx,cy=r.uniform(0,BW),r.uniform(0,BHh); s=r.uniform(2,9); a=r.uniform(10,45)
        x0,x1=int(max(0,cx-4*s)),int(min(BW,cx+4*s)); y0,y1=int(max(0,cy-4*s)),int(min(BHh,cy+4*s))
        g=np.exp(-((xx[y0:y1,x0:x1]-cx)**2+(yy[y0:y1,x0:x1]-cy)**2)/(2*s*s)); img[y0:y1,x0:x1]+=g[...,None]*a
    kind=seed%4
    if kind==1:
        for _ in range(3):
            a=r.uniform(-.6,.6); o=r.uniform(0,BW); dd=np.abs((xx-o)*np.cos(a)+(yy-BHh/2)*np.sin(a)); img+=np.exp(-(dd/r.uniform(40,120))**2)[...,None]*np.array(hue,np.float32)*0.9
    elif kind==2:
        cx,cy=r.uniform(.3,.7)*BW,r.uniform(.3,.6)*BHh; rr=np.hypot(xx-cx,yy-cy); img+=(np.sin(rr/38)>0.97)[...,None]*np.array(hue,np.float32)/4
    elif kind==3:
        hz=r.uniform(.55,.7)*BHh; img+=np.exp(-((yy-hz)/90)**2)[...,None]*np.array(hue,np.float32)*1.3
        fl=(yy>hz)&(np.abs(((xx-BW/2)/np.maximum(yy-hz,1))*60)%30<1.2); img+=fl[...,None]*9.0
    v=1-0.55*(((xx-BW/2)/BW)**2+((yy-BHh/2)/BHh)**2)*2.2; img*=np.clip(v,0.3,1)[...,None]
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8))
HUES=[(20,60,95),(85,22,28),(15,75,55),(60,40,100),(90,65,15),(10,80,90),(95,35,70),(40,60,25),(30,45,110)]
BGS=[mkbg(i,HUES[i%9]) for i in range(16)]
import os as _o
def scene_bg(li,j):
    p=f"/workspace/xshorts/v2_bg/scene{li+1}.png"
    if _o.path.exists(p):
        im=Image.open(p).convert("RGB"); sc=max(BW/im.width,BHh/im.height); im=im.resize((int(im.width*sc)+1,int(im.height*sc)+1))
        im=im.crop(((im.width-BW)//2,(im.height-BHh)//2,(im.width-BW)//2+BW,(im.height-BHh)//2+BHh))
        return Image.blend(im,Image.new("RGB",im.size,(0,0,0)),0.45)
    return BGS[j%len(BGS)]
_bgc={}
def kb(bg,p,zin=True):
    z=1.0+0.07*(p if zin else 1-p); w,h=W/z*1.0,H/z*1.0
    sc=BW/W*0.98; w*=sc;h*=sc; cx,cy=BW/2+30*(p-.5),BHh/2-20*(p-.5)
    return bg.crop((int(cx-w/2),int(cy-h/2),int(cx+w/2),int(cy+h/2))).resize((W,H),Image.BILINEAR)
# ---------- helpers ----------
ease=lambda x:1-(1-min(max(x,0),1))**3
def back(x): x=min(max(x,0),1); c=1.7; return 1+(c+1)*(x-1)**3+c*(x-1)**2
def ctext(d,x,y,t,p,s,col,a="mm",stroke=0):
    p=safe(t,p); d.text((x,y),t,font=fo(p,s),fill=col,anchor=a,stroke_width=stroke,stroke_fill=(0,0,0))
def fit(d,t,p,mx,mw):
    p=safe(t,p); s=mx
    while s>24 and d.textlength(t,font=fo(p,s))>mw: s-=4
    return s
def pop_text(base,t,p,s,col,x,y,k):  # scale-in text via separate layer
    p=safe(t,p); sc=max(0.05,back(k)); lay=Image.new("RGBA",(W,500),(0,0,0,0)); d=ImageDraw.Draw(lay)
    d.text((W/2,250),t,font=fo(p,s),fill=col,anchor="mm",stroke_width=6,stroke_fill=(0,0,0,200))
    if sc!=1: lay=lay.resize((max(1,int(W*sc)),max(1,int(500*sc))),Image.BICUBIC)
    base.alpha_composite(lay,(int(x-lay.width/2),int(y-lay.height/2)))
def panel(d,box,alpha=150): d.rounded_rectangle(box,radius=36,fill=(10,12,18,alpha),outline=(255,255,255,40),width=2)
CY=860
# ---------- scene visuals: f(img,d,t_local,dur) ----------
def sparkline(d,k,down=True,col=R,box=(140,1020,940,1230)):
    x0,y0,x1,y1=box; n=40; pts=[]
    for i in range(int(n*ease(k))+1):
        u=i/n; v=(0.35+0.5*u if down else 0.85-0.5*u)+0.04*math.sin(u*17)
        pts.append((x0+u*(x1-x0),y0+v*(y1-y0)))
    ctext(d,x1,y0-40,"개념도",F,40,(150,154,166),a="rm")
    if len(pts)>1: d.line(pts,fill=col,width=10,joint="curve"); d.ellipse([pts[-1][0]-14,pts[-1][1]-14,pts[-1][0]+14,pts[-1][1]+14],fill=col)
def s0(im,d,t,D):
    ctext(d,W/2,CY-230,"AI 1등인데",F,80,Wc,stroke=5)
    L="주식 수 −0.8%"; sz=fit(d,L,F,200,1000); ctext(d,W/2,CY-50,L,F,sz,R,stroke=7)
    sparkline(d,0.35+t/D*0.65)
def s1(im,d,t,D):
    v=-0.8*ease(t/0.45); ctext(d,W/2,CY-40,f"−{abs(v):.1f}%",F,250,R,stroke=4); ctext(d,W/2,CY-240,"주식 수 · 1년",F,64,(200,203,212))
    sparkline(d,t/D,col=R)
def dotgrid(d,n,on_col,removed=0,y0=980,cols=12):
    s=94; x0=(W-cols*s)/2+s/2
    for i in range(n):
        r,c=divmod(i,cols); x,y=x0+c*s,y0+r*s
        if i<removed: d.ellipse([x-34,y-34,x+34,y+34],outline=(90,95,110),width=4)
        else: d.ellipse([x-34,y-34,x+34,y+34],fill=on_col)
def chipv(im,d,t,txt,k):
    s=fit(d,txt,F,96,860); w=d.textlength(txt,font=fo(F,s)); yo=60*(1-ease(k/0.3))
    d.rounded_rectangle([(W-w)/2-50,CY-200-s*.9+yo,(W+w)/2+50,CY-200+s*.9+yo],radius=44,fill=(20,22,30,220),outline=(120,126,145),width=4)
    ctext(d,W/2,CY-200+yo,txt,F,s,Wc)
def s2(im,d,t,D):
    chipv(im,d,t,"성장주 = 주식 발행",t)
    dotgrid(d,int(24+ease(t/D)*24),(150,155,170),y0=CY-40,cols=10); ctext(d,W/2,CY+470,"개념도",F,40,(150,154,166))
def pie(d,frac,col,cx=W/2,cy=CY+80,r=320):
    d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(70,74,88)); d.pieslice([cx-r,cy-r,cx+r,cy+r],-90,-90+360*frac,fill=col)
def s3(im,d,t,D):
    ctext(d,W/2,CY-340,"희석",BH,150,Y,stroke=4); f=0.30-0.15*ease((t-0.3)/1.2)
    pie(d,f,Y); ctext(d,W/2,CY+445,"기존 주주 몫 ↓ · 개념도",F,46,(200,203,212))
def s4(im,d,t,D):
    chipv(im,d,t,"NVIDIA → 반대로",t); a=ease((t-0.3)/0.8)*180
    cx,cy=W/2,CY+170; L=200; ang=math.radians(90-a)  # arrow rotates from down to up
    ex,ey=cx+L*math.cos(ang)*0, cy+L*math.cos(math.radians(a)) 
    col=tuple(int(R[i]+(G[i]-R[i])*a/180) for i in range(3))
    ty=cy+ (L if a<90 else -L)*abs(math.cos(math.radians(a)))
    d.line([(cx,cy-L*math.cos(math.radians(a))),(cx,cy+L*math.cos(math.radians(a)))],fill=col,width=26)
    tip=cy+L*math.cos(math.radians(a)); dirn=1 if a<90 else -1
    d.polygon([(cx-70,tip-dirn*10),(cx+70,tip-dirn*10),(cx,tip+dirn*80)],fill=col)
def s5(im,d,t,D):
    ctext(d,W/2,CY-260,"자사주 매입",BH,150,G,stroke=4); ctext(d,W/2,CY-130,"번 돈으로",F,60,(200,203,212))
    dotgrid(d,48,G,removed=int(ease((t-0.2)/1.0)*10),y0=CY-20,cols=10); ctext(d,W/2,CY+490,"개념도",F,40,(150,154,166))
def layers(d,k,names,hi=0,y=1250):
    for i,nm in enumerate(names):
        kk=ease(k*len(names)-i); 
        if kk<=0: continue
        yy=y-i*150-40*(1-kk); c=C if i==hi else (70+20*i,74+20*i,92+20*i)
        d.rounded_rectangle([210,yy-125,870,yy],radius=20,fill=c+(int(255*kk),))
        ctext(d,540,yy-62,nm,F,62,(10,12,18) if i==hi else Wc)
def s6(im,d,t,D):
    pop_text(im,"CUDA",BH,240,C,W/2,CY-180,t/0.3); ctext(d,W/2,CY-360,"칩이 아니라",F,64,(200,203,212))
    r=170+30*math.sin(t*4); d.ellipse([W/2-r*2,CY+250-r*.4,W/2+r*2,CY+250+r*.4],outline=C+(120,),width=5)
def s7(im,d,t,D):
    ctext(d,W/2,CY-330,"개발자 → CUDA 위에서",F,72,Wc); layers(d,t/(D*0.8),["CUDA","라이브러리","개발자 코드","AI 서비스"],y=1300)
def s8(im,d,t,D):
    pop_text(im,"플랫폼",BH,220,C,W/2,CY-150,t/0.3); ctext(d,W/2,CY+20,"바꾸기 어렵다",F,70,(200,203,212))
    k=ease((t-0.3)/1.0); cx,cy=W/2,CY+260
    d.rounded_rectangle([cx-176,cy-32,cx+176,cy+240],radius=36,fill=C)
    d.arc([cx-120,cy-192-48*(1-k),cx+120,cy+64-48*(1-k)],180,360,fill=C,width=40)
def s9(im,d,t,D):
    ctext(d,W/2,CY-330,"우리 판정 · NVDA",F,64,(200,203,212)); k=ease(t/1.0)
    cx,cy,r=W/2,CY+120,300; d.arc([cx-r,cy-r,cx+r,cy+r],180,360,fill=(60,64,78),width=40)
    d.arc([cx-r,cy-r,cx+r,cy+r],180,180+180*k*0.92,fill=G,width=40)
    if t>0.9: pop_text(im,"MONOPOLY",BH,160,G,W/2,CY-120,(t-0.9)/0.25)
def s10(im,d,t,D):
    chipv(im,d,t,"주식 수 체크",t); k=ease((t-0.3)/0.6); cx,cy=W/2,CY+150
    d.ellipse([cx-150,cy-150,cx+150,cy+150],outline=G,width=14)
    p=[(cx-80,cy),(cx-20,cy+60),(cx+90,cy-60)]
    if k>0:
        if k<0.4: q=p[0][0]+(p[1][0]-p[0][0])*k/0.4,p[0][1]+(p[1][1]-p[0][1])*k/0.4; d.line([p[0],q],fill=G,width=22)
        else:
            u=(k-0.4)/0.6; q=p[1][0]+(p[2][0]-p[1][0])*u,p[1][1]+(p[2][1]-p[1][1])*u; d.line([p[0],p[1],q],fill=G,width=22,joint="curve")
def s11(im,d,t,D):
    k=back(t/0.35); pulse=1+0.05*math.sin(t*7)*(t>0.5); s=max(0.05,k*pulse)
    bw,bh=600*s,170*s; cx,cy=W/2,CY-80
    if t>0.9:
        rr=(t-0.9)%1.0*260; a=int(160*(1-(t-0.9)%1.0)); d.rounded_rectangle([cx-bw/2-rr/2,cy-bh/2-rr/4,cx+bw/2+rr/2,cy+bh/2+rr/4],radius=int(85*s+rr/4),outline=(255,80,90,a),width=6)
    d.rounded_rectangle([cx-bw/2,cy-bh/2,cx+bw/2,cy+bh/2],radius=int(85*s),fill=(225,40,50))
    if s>0.3: ctext(d,cx,cy,"+ 팔로우",F,int(96*s),Wc)
    ctext(d,W/2,cy+170,"@shib2_inu · 매일 하나씩",F,54,(210,212,220))
    # tap cursor
    if t>0.5:
        u=ease((t-0.5)/0.4); px,py=cx+260-130*u,cy+260-170*u; d.ellipse([px-30,py-30,px+30,py+30],fill=(255,255,255,200))
    ctext(d,W/2,1775,"Not financial advice · 투자 권유 아님",F,40,(175,178,190)); ctext(d,W/2,1835,"Not affiliated with Peter Thiel",F,40,(175,178,190))
SC=[s0,s1,s2,s3,s4,s5,s6,s7,s8,s9,s10,s11]
# ---------- captions ----------
import re
def caption(d,txt,k):
    parts=re.split(r"(\[\[.*?\]\])",txt); segs=[(p[2:-2],True) if p.startswith("[[") else (p,False) for p in parts if p]
    full="".join(s for s,_ in segs); size=fit(d,full,F,84,960); f_=fo(F,size); w=d.textlength(full,font=f_)
    x=(W-w)/2; y=1440+20*(1-ease(k/0.15))
    for s,hl in segs:
        col=(255,214,10) if hl else Wc
        d.text((x,y),s,font=f_,fill=col,anchor="lm",stroke_width=7,stroke_fill=(0,0,0)); x+=d.textlength(s,font=f_)
def title(d,t):
    k=ease((t-1.9)/0.35)
    if k<1:
        s=78*(1-k)+30*k; ctext(d,W/2,150-90*k,TITLE[0],BH,s,Wc+(int(255*(1-k)),),stroke=3); ctext(d,W/2,250-150*k,TITLE[1],BH,s,(255,214,10,int(255*(1-k))),stroke=3)
    if k>0:
        tag="NVIDIA · 주식을 찍어낸 걸까?"; s=34; w=d.textlength(tag,font=fo(F,s))
        d.rounded_rectangle([(W-w)/2-24,72,(W+w)/2+24,128],radius=28,fill=(0,0,0,int(140*k))); ctext(d,W/2,100,tag,F,s,(235,235,240,int(255*k)))
# shots: split lines >2.0s into two shots (bg switch)
shots=[]
for i,s in enumerate(subs):
    a,b=s["start"],s["end"]
    if b-a>1.6 and i<len(subs)-1: m=(a+b)/2; shots+= [(a,m,i),(m,b,i)]
    else: shots.append((a,b,i))
json.dump(shots,open(f"{O}/shots.json","w"))
# particles
pr=np.random.default_rng(9); P=pr.uniform(0,1,(60,4))
def frame(fi):
    t=fi/FPS; j=max(k for k,(a,b,i) in enumerate(shots) if a<=t+1e-6); a,b,li=shots[j]
    u=(t-a)/(b-a); u=1-(1-u)**1.8
    if (li,j) not in _bgc: _bgc[(li,j)]=scene_bg(li,j)
    bg=kb(_bgc[(li,j)],u,zin=j%2==0).convert("RGBA")
    d0=ImageDraw.Draw(bg)
    for px,py,sp,sz in P:
        y=(py-t*0.02*(0.5+sp))%1; d0.ellipse([px*W-2-sz*3,y*H-2-sz*3,px*W+2+sz*3,y*H+2+sz*3],fill=(255,255,255,int(30+40*sz)))
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    s=subs[li]; tl=t-s["start"]
    SC[li](ov,d,tl,s["end"]-s["start"])
    title(d,t)
    if li>0: caption(d,s["text"],tl)
    if li<len(subs)-1: ctext(d,1030,1840,CREDIT,F,40,(150,154,166),a="rm")
    # progress bar
    d.rectangle([0,H-8,W*t/T,H],fill=(255,214,10))
    im=Image.alpha_composite(bg,ov).convert("RGB")
    dt=t-a
    if j>0 and dt<0.22:
        z=1+0.10*(1-ease(dt/0.22)); w,h=int(W/z),int(H/z); im=im.crop(((W-w)//2,(H-h)//2,(W-w)//2+w,(H-h)//2+h)).resize((W,H),Image.BILINEAR)
    rem=b-t
    if j<len(shots)-1 and rem<0.09 and shots[j+1][2]!=li:
        k=1-rem/0.09; off=int(90*k)*(1 if j%2 else -1); a_=np.asarray(im).astype(np.float32); acc=np.zeros_like(a_)
        for q in range(6): acc+=np.roll(a_,int(off*q/5),axis=1)
        im=Image.fromarray((acc/6).astype(np.uint8))
    return im
if __name__=="__main__":
    if "--still" in sys.argv:
        for x in sys.argv[2:]: frame(int(float(x)*FPS)).save(f"{O}/still_{x}.png")
        sys.exit()
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","18","-preset","medium","-pix_fmt","yuv420p",f"{O}/video.mp4"],stdin=subprocess.PIPE)
    for fi in range(N): p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait(); print("video ok",N)
