# Generic v5-style builder. usage: build_ep.py NN [--still t ...]
import json,math,subprocess,sys,os,re,importlib.util,numpy as np,soundfile as sf
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,SR=1080,1920,30,48000
n=int(sys.argv[1]); BI="--bi" in sys.argv; EN=("--en" in sys.argv) or BI; SUF="_en" if EN else ""; OSUF="_bi" if BI else SUF; X="/workspace/xshorts"; O=f"{X}/v5/eps/ep{n:02d}{SUF}"; os.makedirs(f"{O}/a",exist_ok=True)
spec=importlib.util.spec_from_file_location("cfg",f"{X}/v5/cfg/ep{n:02d}{SUF}.py"); C=importlib.util.module_from_spec(spec); spec.loader.exec_module(C)
PB=f"{X}/v4/fonts/public/static/Pretendard-Black.otf"; PX=f"{X}/v4/fonts/public/static/Pretendard-ExtraBold.otf"
FD="/usr/share/fonts/truetype/sand-box/custom/Pretendard/"; PD=FD+"Pretendard-Bold.otf"; PM=FD+"Pretendard-Medium.otf"
_f={}
def fo(p,s): k=(p,int(s)); _f.setdefault(k,ImageFont.truetype(p,int(s))); return _f[k]
OR=(255,106,26); WH=(255,255,255); GR=(160,160,160); BK=(0,0,0)
ease=lambda x:1-(1-min(max(x,0),1))**3
LINES=C.LINES
# ---- TTS (YouTube setting: Supertonic M1, steps 10, speed 1.0)
def tts():
    sys.path.insert(0,X); import say as SAY
    need=[i for i in range(len(LINES)) if not os.path.exists(f"{O}/a/v{i:02d}.wav") or json.load(open(f"{O}/a/text.json")).get(str(i))!=LINES[i]] if os.path.exists(f"{O}/a/text.json") else list(range(len(LINES)))
    if need:
        subprocess.run(["/workspace/venv-supertonic/bin/python","-c",f"""
import sys,json,subprocess; sys.path.insert(0,'{X}'); import say as S, supertonic
L=json.loads(sys.argv[1]); tts=supertonic.TTS(model='supertonic-3'); st=tts.get_voice_style('M1')
for i,t in L:
    w,_=tts.synthesize((S.say_en(t) if {EN} else S.say(t)),voice_style=st,total_steps=10,speed=1.0,lang=('en' if {EN} else 'ko'),silence_duration=0.0); r='{O}/a/raw%02d.wav'%i; tts.save_audio(w,r)
    subprocess.run(['ffmpeg','-v','error','-y','-i',r,'-ar','48000','-ac','1','-af','silenceremove=start_periods=1:start_threshold={'-62dB' if EN else '-45dB'},areverse,silenceremove=start_periods=1:start_threshold={'-62dB' if EN else '-45dB'},areverse','{O}/a/v%02d.wav'%i],check=True)
""",json.dumps([(i,LINES[i]) for i in need],ensure_ascii=False)],check=True)
        json.dump({str(i):t for i,t in enumerate(LINES)},open(f"{O}/a/text.json","w"),ensure_ascii=False)
if "--still" not in sys.argv: tts()
GAP=getattr(C,'GAP',0.2); subs=[]; t=0.15
for i,s in enumerate(LINES):
    d=len(sf.read(f"{O}/a/v{i:02d}.wav")[0])/SR; sl=d+GAP; subs.append(dict(start=round(t,3),end=round(t+sl,3),text=s,d=d)); t+=sl
T=round(t+getattr(C,'HOLD',1.3),2); subs[-1]["end"]=T; N=int(T*FPS); json.dump(subs,open(f"{O}/subs.json","w"),ensure_ascii=False,indent=1)
BEATS=C.BEATS  # list of dict(lines=(a,b), kind, ...)
def span(b):
    a,e=b["lines"]; A=(subs[a]["start"] if a else 0.0); E=subs[e]["end"]
    if "frac" in b: f0,f1=b["frac"]; return A+(E-A)*f0, A+(E-A)*f1
    return A,E
WX,WY,WW,WHh=0,470,1080,1080
# ---- backgrounds: Seedream slot or darkened code gradient
def codebg(k):
    r=np.random.default_rng(100*n+k); yy,xx=np.mgrid[0:WHh,0:WW].astype(np.float32); img=np.zeros((WHh,WW,3),np.float32)+10
    hue=np.array([[30,50,70],[60,30,20],[25,45,40],[45,35,60],[55,45,20]][k%5],np.float32)
    cx,cy=r.uniform(.2,.8)*WW,r.uniform(.2,.6)*WHh; img+=np.exp(-((xx-cx)**2+(yy-cy)**2)/(2*380**2))[...,None]*hue
    return Image.fromarray(np.clip(img,0,255).astype(np.uint8)).resize((int(WW*1.06),int(WHh*1.06)))
def slot(k,dark=0.5):
    p=k if isinstance(k,str) else f"{X}/v5_bg/ep{n:02d}/scene{k}.png"
    if os.path.exists(p):
        im=Image.open(p).convert("RGB"); s=max(WW*1.06/im.width,WHh*1.06/im.height); im=im.resize((int(im.width*s),int(im.height*s)),Image.LANCZOS)
        return Image.blend(im,Image.new("RGB",im.size,BK),dark)
    return codebg(k)
_sl={}
def win_bg(k,u,dark):
    if k not in _sl: _sl[k]=slot(k,dark)
    im=_sl[k]; z=1+0.03*u if u>=0 else 1.0-0.0*u; cx,cy=im.width/2,im.height/2
    return im.crop((int(cx-WW/2/z),int(cy-WHh/2/z),int(cx+WW/2/z),int(cy+WHh/2/z))).resize((WW,WHh))
def grad(im):
    g=Image.new("RGBA",(WW,WHh),(0,0,0,0)); gd=ImageDraw.Draw(g)
    for y in range(WHh): gd.line([(0,y),(WW,y)],fill=(0,0,0,int(170*max(0,1-abs(y-WHh*0.40)/330))))
    return Image.alpha_composite(im.convert("RGBA"),g).convert("RGB")
def fitsize(d,t,p,mx,mw):
    s=mx
    while s>30 and d.textlength(t,font=fo(p,s))>mw: s-=4
    return s
def card(b,lt,D):
    e=lambda x:1-(1-min(max(x,0),1))**3
    im=grad(win_bg(b["slot"],min(1,lt/D)+e(lt/1.5),b.get("dark",0.5))); d=ImageDraw.Draw(im)
    s=fitsize(d,b["main"],PB,150,980); sz=int(s*(0.84+0.16*e(lt/0.35)))
    a=e(lt/0.3); c=tuple(int(v*a) for v in WH)
    d.text((WW/2,WHh*0.40-90),b["top"],font=fo(PX,fitsize(d,b["top"],PX,64,980)),fill=c,anchor="mm")
    d.text((WW/2,WHh*0.40+40),b["main"],font=fo(PB,sz),fill=OR,anchor="mm")
    w=d.textlength(b["main"],font=fo(PB,s)); sw=e((lt-0.4)/0.6)*w
    if sw>2: d.rectangle([WW/2-w/2,WHh*0.40+40+s*0.62,WW/2-w/2+sw,WHh*0.40+40+s*0.62+8],fill=OR)
    return im
_ev={}
def evid(b,lt,D):
    im=Image.new("RGB",(WW,WHh),(14,14,16)); d=ImageDraw.Draw(im)
    if b["img"] not in _ev: _ev[b["img"]]=Image.open(b["img"]).convert("RGB")
    e=_ev[b["img"]]; ez=1-(1-min(lt/1.2,1))**3; LB=b.get("labels"); mw=700 if LB else 1040
    sc=min(mw/e.width,(560 if LB else (420 if (b.get("url") and BI) else 460 if b.get("url") else 540 if BI else 600))/e.height)*(0.94+0.06*ez+0.015*lt/D); e2=e.resize((int(e.width*sc),int(e.height*sc)),Image.LANCZOS)
    d.text((40,150),b["title"],font=fo(PD,fitsize(d,b["title"],PD,40,1000)),fill=WH,anchor="lm")
    if LB:
        x0=WW-40-e2.width; im.paste(e2,(x0,220)); hd=b.get("hdr",0); n=len(LB)
        for i,l in enumerate(LB):
            yy=220+(hd+(i+0.5)*(1-hd)/n)*e2.height
            d.text((x0-24,yy),l,font=fo(PB,fitsize(d,l,PB,52,x0-70)),fill=WH,anchor="rm")
    else: im.paste(e2,((WW-e2.width)//2,220))
    y=220+e2.height
    if b.get("msg"):
        ms=fitsize(d,b["msg"],PB,64,1000); d.text((WW/2,y+90),b["msg"],font=fo(PB,ms),fill=OR,anchor="mm")
        mw=d.textlength(b["msg"],font=fo(PB,ms)); sw=mw*(1-(1-min(max((lt-0.3)/0.7,0),1))**3)
        if sw>2: d.rectangle([WW/2-mw/2,y+90+ms*0.72,WW/2-mw/2+sw,y+90+ms*0.72+6],fill=OR)
    if b.get("url"):
        F=fo(PM,30); L=[]
        for u in b["url"]:
            cur=""
            for tok in __import__("re").split(r"(?<=/)",u):
                if cur and d.textlength(cur+tok,font=F)>1000: L.append(cur); cur=tok
                else: cur+=tok
            L.append(cur)
        for i,u in enumerate(L): d.text((WW/2,y+172+i*40),u,font=F,fill=WH,anchor="mm")
    return im
def bars(b,lt,D):
    im=Image.new("RGB",(WW,WHh),(14,14,16)); d=ImageDraw.Draw(im)
    d.text((40,150),b["title"],font=fo(PD,40),fill=WH,anchor="lm")
    it=b["items"]; mx=max(v for _,_,v in it); base=800; top=300; bw=240; gap=(WW-len(it)*bw)/(len(it)+1)
    for i,(lab,txt,v) in enumerate(it):
        k=ease((lt-0.15*i)/0.8); x=gap+i*(bw+gap); h=max(4,(base-top)*v/mx*k)
        col=OR if i==b.get("hi",len(it)-1) else (90,90,96)
        d.rectangle([x,base-h,x+bw,base],fill=col)
        d.text((x+bw/2,base-h-40),txt,font=fo(PB,fitsize(d,txt,PB,52,bw+150)),fill=WH,anchor="mm")
        d.text((x+bw/2,base+45),lab,font=fo(PM,40),fill=GR,anchor="mm")
    d.line([(60,base),(WW-60,base)],fill=(70,70,74),width=3)
    if b.get("msg"): d.text((WW/2,base+150),b["msg"],font=fo(PB,fitsize(d,b["msg"],PB,60,1000)),fill=OR,anchor="mm")
    return im
def gauge(b,lt,D):
    im=Image.new("RGB",(WW,WHh),(14,14,16)); d=ImageDraw.Draw(im)
    d.text((40,150),b["title"],font=fo(PD,40),fill=WH,anchor="lm")
    x0,x1,y=90,990,520; d.rectangle([x0,y-26,x1,y+26],fill=(50,50,54))
    k=1 if b.get("full") else ease(lt/0.9); v=b["value"]*k; d.rectangle([x0,y-26,x0+(x1-x0)*v/100,y+26],fill=OR)
    for thv,lab in b["marks"]:
        x=x0+(x1-x0)*thv/100; d.line([(x,y-60),(x,y+60)],fill=WH,width=4); d.text((x,y+100),f"{lab} {thv:g}",font=fo(PD,40),fill=WH,anchor="mm")
    d.text((x0+(x1-x0)*v/100,y-110),f"{v:.1f}",font=fo(PB,96),fill=OR,anchor="mm")
    if b.get("msg"): d.text((WW/2,y+260),b["msg"],font=fo(PB,fitsize(d,b["msg"],PB,60,1000)),fill=OR,anchor="mm")
    return im
def countup(txt,k):
    def f(m):
        g=m.group(0); dec=len(g.split(".")[1]) if "." in g else 0; v=float(g.replace(",",""))*k
        r=f"{v:,.{dec}f}" if "," in g else f"{v:.{dec}f}"
        return r
    return re.sub(r"\d[\d,]*(?:\.\d+)?",f,txt)
def stat(b,lt,D):
    im=Image.new("RGB",(WW,WHh),(14,14,16)); d=ImageDraw.Draw(im)
    e=lambda x:1-(1-min(max(x,0),1))**3
    k=e(lt/0.9) if b.get("count",True) else 1; txt=countup(b["main"],k) if k<1 else b["main"]
    d.text((WW/2,260),b["top"],font=fo(PX,fitsize(d,b["top"],PX,60,1000)),fill=WH,anchor="mm")
    fs=fitsize(d,b["main"],PB,170,1000); sz=int(fs*(0.82+0.18*e(lt/0.35)))
    d.text((WW/2,440),txt,font=fo(PB,sz),fill=OR,anchor="mm")
    w=d.textlength(b["main"],font=fo(PB,fs)); sw=e((lt-0.6)/0.6)*w
    if sw>2: d.rectangle([WW/2-w/2,535,WW/2-w/2+sw,545],fill=OR)
    for j,l in enumerate(b.get("rows",[])):
        a=e((lt-0.9-0.25*j)/0.3)
        if a<=0: continue
        c=tuple(int(14+(v-14)*a) for v in WH[:3])
        d.text((WW/2,620+j*70+int(20*(1-a))),l,font=fo(PM,fitsize(d,l,PM,46,1000)),fill=c,anchor="mm")
    return im
KIND=dict(card=card,evid=evid,bars=bars,gauge=gauge,stat=stat)
def headline(d):
    d.text((W/2,200),C.HEAD[0],font=fo(PB,fitsize(d,C.HEAD[0],PB,112,1020)),fill=OR,anchor="mm")
    d.text((W/2,335),C.HEAD[1],font=fo(PB,fitsize(d,C.HEAD[1],PB,80,1020)),fill=WH,anchor="mm")
def subtitle(d,txt):
    segs=[(p[2:-2],True) if p.startswith("[[") else (p,False) for p in re.split(r"(\[\[.*?\]\])",txt) if p]
    full="".join(s for s,_ in segs); s=fitsize(d,full,PD,62,980); w=d.textlength(full,font=fo(PD,s)); x=(W-w)/2; y=WY+WHh-110
    d.rounded_rectangle([x-28,y-s*0.85,x+w+28,y+s*0.85],radius=10,fill=(0,0,0,175))
    for t_,hl in segs: d.text((x,y),t_,font=fo(PD,s),fill=OR if hl else WH,anchor="lm"); x+=d.textlength(t_,font=fo(PD,s))
def segs_of(txt): return [(p[2:-2],True) if p.startswith("[[") else (p,False) for p in re.split(r"(\[\[.*?\]\])",txt) if p]
def kosize(d,full):
    s=44
    while s>36 and d.textlength(full,font=fo(PM,s))>960: s-=2
    return s
def subtitle_bi(d,en,ko):
    se=segs_of(en); fe="".join(s for s,_ in se); s1=fitsize(d,fe,PD,58,960); w1=d.textlength(fe,font=fo(PD,s1))
    sk=segs_of(ko); fk="".join(s for s,_ in sk); s2=kosize(d,fk); w2=d.textlength(fk,font=fo(PM,s2))
    y1=WY+WHh-118; y2=y1+s1*0.62+s2*0.78; w=max(w1,w2)
    d.rounded_rectangle([(W-w)/2-28,y1-s1*0.85,(W+w)/2+28,y2+s2*0.8],radius=10,fill=(0,0,0,175))
    x=(W-w1)/2
    for t_,hl in se: d.text((x,y1),t_,font=fo(PD,s1),fill=OR if hl else WH,anchor="lm"); x+=d.textlength(t_,font=fo(PD,s1))
    x=(W-w2)/2
    for t_,hl in sk: d.text((x,y2),t_,font=fo(PM,s2),fill=(255,170,120) if hl else (225,225,225),anchor="lm"); x+=d.textlength(t_,font=fo(PM,s2))
def frame(fi):
    t=fi/FPS; im=Image.new("RGBA",(W,H),(0,0,0,255)); d=ImageDraw.Draw(im)
    bi=max(i for i,b in enumerate(BEATS) if span(b)[0]<=t+1e-6); b=BEATS[bi]; a,e=span(b)
    im.paste(KIND[b["kind"]](b,t-a,e-a),(WX,WY)); headline(d)
    li=[i for i,s in enumerate(subs) if s["start"]<=t<s["end"]]
    if li and not(li[0]==len(subs)-1 and t>subs[-1]["start"]+subs[-1]["d"]+0.2):
        subtitle_bi(d,subs[li[0]]["text"],C.LINES_KO[li[0]]) if BI else subtitle(d,subs[li[0]]["text"])
    if b.get("src"): d.text((W/2,WY+WHh+60),b["src"],font=fo(PM,fitsize(d,b["src"],PM,40,1040)),fill=GR,anchor="mm")
    if bi==len(BEATS)-1: d.text((W/2,WY+WHh+130),("Not investment advice · For information only" if EN else "투자 권유 아님 · 정보 제공 목적"),font=fo(PM,40),fill=GR,anchor="mm")
    return im.convert("RGB")
if "--still" in sys.argv:
    for x in sys.argv[3:]: frame(int(float(x)*FPS)).save(f"{O}/still_{x}.png")
    sys.exit()
p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",f"{O}/video{OSUF}.mp4"],stdin=subprocess.PIPE)
for fi in range(N): p.stdin.write(frame(fi).tobytes())
p.stdin.close(); p.wait()
# ---- audio: voice + Apprehensive bed at -25 dB, -16 LUFS
Nn=int(T*SR); v=np.zeros(Nn)
for i,s in enumerate(subs):
    a_,_=sf.read(f"{O}/a/v{i:02d}.wav"); st=int(s["start"]*SR); a_=a_[:Nn-st]; v[st:st+len(a_)]+=a_
subprocess.run(["ffmpeg","-v","error","-y","-ss","69","-t",str(T+1),"-i","/workspace/next6/lib2/9-apprehensive.mp3","-ar","48000","-ac","1",f"{O}/bed.wav"],check=True)
bd,_=sf.read(f"{O}/bed.wav"); bd=np.pad(bd,(0,Nn))[:Nn]; rms=lambda x:np.sqrt(np.mean(x**2))+1e-12
act=np.abs(v)>0.01*np.abs(v).max(); bd*=rms(v[act])*10**(-25/20)/rms(bd[act])
fd=np.ones(Nn); fd[:int(.3*SR)]=np.linspace(0,1,int(.3*SR)); fd[-SR:]=np.linspace(1,0,SR); bd*=fd
sf.write(f"{O}/pre.wav",np.stack([v+bd,v+bd],1),SR,subtype="FLOAT")
out=f"{X}/out/v5/ep{n:02d}{OSUF}.mp4"
subprocess.run(f"ffmpeg -v error -y -i {O}/pre.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 {O}/mix.wav && ffmpeg -v error -y -i {O}/video{OSUF}.mp4 -i {O}/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -shortest {out} && ffmpeg -v error -y -i {out} -vf fps=4,scale=150:-1,tile=12x11 -frames:v 1 {X}/out/v5/ep{n:02d}{OSUF}_4fps.png && ffmpeg -v error -y -i {out} -vf fps=1/2,scale=270:-1,tile=6x2 -frames:v 1 {X}/out/v5/ep{n:02d}{OSUF}_sheet.png",shell=True,check=True)
print("done",out,T)
