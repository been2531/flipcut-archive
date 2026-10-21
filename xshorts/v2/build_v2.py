import json,math,subprocess,sys,os,numpy as np,soundfile as sf
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W,H,FPS,SR=1080,1920,30,48000
WK="/workspace/xshorts/work/ep02"; O="/workspace/xshorts/v2/ep02"; os.makedirs(O,exist_ok=True)
OUT="/workspace/xshorts/out/v2/ep02.mp4"
F="/workspace/wt-pair1/video/channel/cta/fonts/Pretendard-Bold.otf"
BH="/workspace/wt-pair1/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf"
_fc={}
def fo(p,s):
    k=(p,int(s))
    if k not in _fc:_fc[k]=ImageFont.truetype(p,int(s))
    return _fc[k]
def safe(t,p): return F if (p==BH and any(c in "−↓↑→≠·%" for c in t)) else p
G,R,Wc,C,Y=(53,208,127),(255,90,90),(245,245,248),(79,209,255),(255,209,102)
subs=json.load(open(f"{WK}/subs.json")); T=subs[-1]["end"]; N=int(round(T*FPS))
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
    v=1-0.55*(((xx-BW/2)/BW)**2+((yy-BHh/2)/BHh)**2)*2.2; img*=np.clip(v,0.3,1)[...,None]
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8))
HUES=[(20,60,90),(70,25,30),(15,70,55),(55,40,90),(80,60,15)]
BGS=[mkbg(i,HUES[i%5]) for i in range(8)]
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
    if len(pts)>1: d.line(pts,fill=col,width=10,joint="curve"); d.ellipse([pts[-1][0]-14,pts[-1][1]-14,pts[-1][0]+14,pts[-1][1]+14],fill=col)
def s0(im,d,t,D):  # hook
    pop_text(im,"주식 수 ↓",F,230,R,W/2,CY-40,t/0.25 if t>0 else 1)
    ctext(d,W/2,CY-230,"AI 1등 NVIDIA",F,70,(220,222,230)); sparkline(d,0.35+t/D*0.65)
def s1(im,d,t,D):
    v=-0.8*ease(t/1.2); ctext(d,W/2,CY-40,f"−{abs(v):.1f}%",F,250,R,stroke=4); ctext(d,W/2,CY-240,"주식 수 · 1년",F,64,(200,203,212))
    sparkline(d,t/D,col=R)
def dotgrid(d,n,on_col,removed=0,y0=980,cols=12):
    s=62; x0=(W-cols*s)/2+s/2
    for i in range(n):
        r,c=divmod(i,cols); x,y=x0+c*s,y0+r*s
        if i<removed: d.ellipse([x-22,y-22,x+22,y+22],outline=(90,95,110),width=3)
        else: d.ellipse([x-22,y-22,x+22,y+22],fill=on_col)
def chipv(im,d,t,txt,k):
    s=fit(d,txt,F,96,860); w=d.textlength(txt,font=fo(F,s)); yo=60*(1-ease(k/0.3))
    d.rounded_rectangle([(W-w)/2-50,CY-200-s*.9+yo,(W+w)/2+50,CY-200+s*.9+yo],radius=44,fill=(20,22,30,220),outline=(120,126,145),width=4)
    ctext(d,W/2,CY-200+yo,txt,F,s,Wc)
def s2(im,d,t,D):
    chipv(im,d,t,"성장주 = 주식 발행",t)
    dotgrid(d,int(24+ease(t/D)*24),(150,155,170),y0=CY-20)
def pie(d,frac,col,cx=W/2,cy=CY+120,r=230):
    d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(70,74,88)); d.pieslice([cx-r,cy-r,cx+r,cy+r],-90,-90+360*frac,fill=col)
def s3(im,d,t,D):
    ctext(d,W/2,CY-260,"희석",BH,170,Y,stroke=4); f=0.30-0.15*ease((t-0.3)/1.2)
    pie(d,f,Y); ctext(d,W/2,CY+420,"기존 주주 몫 ↓",F,52,(200,203,212))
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
    dotgrid(d,48,G,removed=int(ease((t-0.2)/1.4)*10),y0=CY)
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
    d.rounded_rectangle([cx-110,cy-20,cx+110,cy+150],radius=24,fill=C)
    d.arc([cx-75,cy-120-30*(1-k),cx+75,cy+40-30*(1-k)],180,360,fill=C,width=26)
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
    ctext(d,W/2,1835,"Not financial advice · Not affiliated with Peter Thiel · 투자 권유 아님",F,28,(170,174,186))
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
def title(d):
    ctext(d,W/2,150,TITLE[0],BH,78,Wc,stroke=3); ctext(d,W/2,250,TITLE[1],BH,78,(255,214,10),stroke=3)
# shots: split lines >2.0s into two shots (bg switch)
shots=[]
for i,s in enumerate(subs):
    a,b=s["start"],s["end"]
    if b-a>2.0 and i<len(subs)-1: m=(a+b)/2; shots+= [(a,m,i),(m,b,i)]
    else: shots.append((a,b,i))
json.dump(shots,open(f"{O}/shots.json","w"))
# particles
pr=np.random.default_rng(9); P=pr.uniform(0,1,(60,4))
def frame(fi):
    t=fi/FPS; j=max(k for k,(a,b,i) in enumerate(shots) if a<=t+1e-6); a,b,li=shots[j]
    bg=kb(BGS[j%len(BGS)],(t-a)/(b-a),zin=j%2==0).convert("RGBA")
    d0=ImageDraw.Draw(bg)
    for px,py,sp,sz in P:
        y=(py-t*0.02*(0.5+sp))%1; d0.ellipse([px*W-2-sz*3,y*H-2-sz*3,px*W+2+sz*3,y*H+2+sz*3],fill=(255,255,255,int(30+40*sz)))
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    s=subs[li]; tl=t-s["start"]
    panel(d,(70,430,1010,1340),110)
    SC[li](ov,d,tl,s["end"]-s["start"])
    title(d); caption(d,s["text"],tl if li==0 else tl)
    if li<len(subs)-1: ctext(d,1030,1850,CREDIT,F,28,(150,154,166),a="rm")
    # progress bar
    d.rectangle([0,H-8,W*t/T,H],fill=(255,214,10))
    im=Image.alpha_composite(bg,ov); return im.convert("RGB")
if __name__=="__main__":
    if "--still" in sys.argv:
        for x in sys.argv[2:]: frame(int(float(x)*FPS)).save(f"{O}/still_{x}.png")
        sys.exit()
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","18","-preset","medium","-pix_fmt","yuv420p",f"{O}/video.mp4"],stdin=subprocess.PIPE)
    for fi in range(N): p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait(); print("video ok",N)
