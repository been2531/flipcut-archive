import json,math,subprocess,sys,os,numpy as np,soundfile as sf
from PIL import Image,ImageDraw,ImageFont
W,H,FPS,SR=1080,1920,30,48000
B="/workspace/xshorts/v4"; O="/workspace/xshorts/v5/ep02"; OUT="/workspace/xshorts/out/v5/ep02.mp4"; os.makedirs(os.path.dirname(OUT),exist_ok=True)
PB=f"{B}/fonts/public/static/Pretendard-Black.otf"; PX=f"{B}/fonts/public/static/Pretendard-ExtraBold.otf"
PD="/usr/share/fonts/truetype/sand-box/custom/Pretendard/Pretendard-Bold.otf"; PM="/usr/share/fonts/truetype/sand-box/custom/Pretendard/Pretendard-Medium.otf"
_f={}
def fo(p,s):
    k=(p,int(s)); _f.setdefault(k,ImageFont.truetype(p,int(s))); return _f[k]
OR=(255,106,26); WH=(255,255,255); GR=(160,160,160); BK=(0,0,0)
ease=lambda x:1-(1-min(max(x,0),1))**3
# ---- timing
src=json.load(open("/workspace/xshorts/work/ep02/subs.json"))[:11]; src[9]=dict(text="주식 수, 꼭 같이 보세요"); src[10]=dict(text="10년 뒤에도 [[CUDA]]가 지켜 줄까요?"); subs=[]; t=0.25
for i,s in enumerate(src):
    d=len(sf.read(f"{O}/a/v{i:02d}.wav")[0])/SR; sl=d+0.2
    subs.append(dict(start=round(t,3),end=round(t+sl,3),text=s["text"],d=d)); t+=sl
T=round(t+1.3,2); subs[-1]["end"]=T; N=int(T*FPS)
json.dump(subs,open(f"{O}/subs.json","w"),ensure_ascii=False,indent=1)
# ---- beats: (first_line,last_line,kind,arg)
BEATS=[(0,0,"chart",0),(1,1,"table","yoy"),(2,2,"card",("성장주는 보통","새 주식 발행",3)),(3,3,"card",("새 주식 ↑","기존 주주 몫 ↓",4)),
       (4,5,"table","buy"),(6,6,"card",("핵심은 칩이 아니라","CUDA",7)),(7,7,"card",("개발자가 그 위에서","AI를 만든다",8)),
       (8,8,"card",("바꾸기 어려운 것","플랫폼",9)),(9,9,"chart",1),(10,10,"card",("10년 뒤에도","CUDA가 지켜 줄까요?",10))]
def beat_span(b): a=subs[b[0]]["start"] if b[0] else 0.0; e=subs[b[1]]["end"]; return a,e
SRC={"chart":"출처: NVIDIA 10-Q·10-K, 분기말 발행주식 수","table":"출처: NVIDIA 10-Q (2026.7.26 분기) 자본변동표","card":""}
# ---- real data (millions of shares, quarter-end, from 10-Q/10-K shareholders' equity statements)
DATA=[("24.7",24562),("24.10",24508),("25.1",24477),("25.4",24388),("25.7",24347),("25.10",24305),("26.1",24304),("26.4",24221),("26.7",24147)]
assert round((24147/24347-1)*100,1)==-0.8
# ---- table crop
meta=json.load(open(f"{B}/sec/tbl_meta.json"))["cur"]; bb=meta["bb"]; TB=Image.open(f"{B}/sec/tbl_cur.png").convert("RGB")
cw=int((644.2-bb["x"])*2); TBc=TB.crop((0,0,cw,TB.height))
def cell(lbl):
    for c in meta["cells"]:
        if c[0]==lbl: return ((c[1]-bb["x"])*2,(c[2]-bb["y"])*2,c[3]*2,c[4]*2)
    raise KeyError(lbl)
rows={k:cell(k) for k in ["Balances as of Jul 27, 2025","Balances as of Jul 26, 2026"]}
rep=[c for c in meta["cells"] if c[0]=="Shares repurchased"][0]; rows["rep"]=((rep[1]-bb["x"])*2,(rep[2]-bb["y"])*2,rep[3]*2,rep[4]*2)
WX,WY,WW,WHh=0,470,1080,1080   # media window
def slot(n):
    p=f"/workspace/xshorts/v2_bg/scene{n}.png"
    if os.path.exists(p):
        im=Image.open(p).convert("RGB"); s=max(WW*1.06/im.width,WHh*1.06/im.height); im=im.resize((int(im.width*s),int(im.height*s)),Image.LANCZOS)
        return Image.blend(im,Image.new("RGB",im.size,BK),0.68 if n in (7,9) else 0.5)
    return None
SL={n:slot(n) for n in range(1,13)}
def win_bg(n,u):
    im=SL.get(n)
    if im is None:
        g=Image.new("RGB",(WW,WHh),(18,18,20)); d=ImageDraw.Draw(g)
        for y in range(WHh): v=int(18+10*(1-y/WHh)); d.line([(0,y),(WW,y)],fill=(v,v,v+2))
        return g
    z=1+0.03*u; w,h=int(WW*1.06/z*im.width/(WW*1.06)) ,0
    cw_,ch_=im.width/z/1.0,im.height/z/1.0; cx,cy=im.width/2,im.height/2
    c=im.crop((int(cx-WW/2/z*1.0),int(cy-WHh/2/z),int(cx+WW/2/z),int(cy+WHh/2/z))).resize((WW,WHh))
    return c
def draw_card(top,main,n,lt,D):
    im=win_bg(n,lt/D).convert("RGBA"); g=Image.new("RGBA",(WW,WHh),(0,0,0,0)); gd=ImageDraw.Draw(g)
    for y in range(WHh):
        a=int(170*max(0,1-abs(y-WHh*0.40)/330)); gd.line([(0,y),(WW,y)],fill=(0,0,0,a))
    im=Image.alpha_composite(im,g).convert("RGB"); d=ImageDraw.Draw(im)
    s=min(150,int(1000/max(1,len(main))*1.6)) if main.isascii() else 140
    while d.textlength(main,font=fo(PB,s))>980: s-=6
    d.text((WW/2,WHh*0.40-90),top,font=fo(PX,64),fill=WH,anchor="mm")
    d.text((WW/2,WHh*0.40+40),main,font=fo(PB,s),fill=OR,anchor="mm")
    return im
def draw_chart(lt,D,final):
    im=Image.new("RGB",(WW,WHh),(14,14,16)); d=ImageDraw.Draw(im)
    x0,x1,y0,y1=150,1000,180,760; lo,hi=20000,25000
    d.text((60,90),"엔비디아 발행주식 수 (분기말, 백만 주)",font=fo(PD,44),fill=WH,anchor="lm")
    for v in (20000,22500,25000):
        y=y1-(v-lo)/(hi-lo)*(y1-y0); d.line([(x0,y),(x1,y)],fill=(50,50,54),width=2); d.text((x0-16,y),f"{v:,}",font=fo(PM,32),fill=GR,anchor="rm")
    pts=[(x0+i*(x1-x0)/(len(DATA)-1),y1-(v-lo)/(hi-lo)*(y1-y0)) for i,(_,v) in enumerate(DATA)]
    for i,(lab,_) in enumerate(DATA):
        if i%2==0: d.text((pts[i][0],y1+40),lab,font=fo(PM,32),fill=GR,anchor="mm")
    k=1.0 if final else ease(lt/1.4); n=k*(len(pts)-1); m=int(n)
    seg=pts[:m+1]+([(pts[m][0]+(pts[m+1][0]-pts[m][0])*(n-m),pts[m][1]+(pts[m+1][1]-pts[m][1])*(n-m))] if m<len(pts)-1 else [])
    if len(seg)>1: d.line(seg,fill=OR,width=7,joint="curve")
    d.ellipse([pts[0][0]-9,pts[0][1]-9,pts[0][0]+9,pts[0][1]+9],fill=WH); d.text((pts[0][0]+20,pts[0][1]-40),"24,562",font=fo(PD,40),fill=WH,anchor="lm")
    if k>=0.999:
        p=pts[-1]; d.ellipse([p[0]-11,p[1]-11,p[0]+11,p[1]+11],fill=OR); d.text((p[0],p[1]+48),"24,147",font=fo(PB,44),fill=OR,anchor="mm")
        q=pts[4]; d.ellipse([q[0]-8,q[1]-8,q[0]+8,q[1]+8],fill=WH); d.text((q[0],q[1]-40),"24,347",font=fo(PD,36),fill=WH,anchor="mm")
    d.text((x1,y1+95),"※ 세로축 20,000부터",font=fo(PM,32),fill=GR,anchor="rm")
    return im
LX1=int((300-bb["x"])*2); RX0=int((572-bb["x"])*2)
TBS=Image.new("RGB",(LX1+(cw-RX0),TBc.height),WH); TBS.paste(TBc.crop((0,0,LX1,TBc.height)),(0,0)); TBS.paste(TBc.crop((RX0,0,cw,TBc.height)),(LX1,0))
TB4=Image.open(f"{B}/sec/tbl4_cur.png").convert("RGB")
def rowstrip(r,lab_w=200):
    x,y,w,h=[v*2 for v in r]; L=TB4.crop((0,int(y),int((lab_w-bb["x"])*4),int(y+h))); R=TB4.crop((int((585-bb["x"])*4),int(y),int((654-bb["x"])*4),int(y+h)))
    im=Image.new("RGB",(L.width+R.width+60,L.height),WH); im.paste(L,(0,0)); im.paste(R,(L.width+60,0)); return im
def draw_table(lt,D,which):
    im=Image.new("RGB",(WW,WHh),(14,14,16)); d=ImageDraw.Draw(im)
    if which=="yoy": rr=[(rows["Balances as of Jul 27, 2025"],"2025.7.27"),(rows["Balances as of Jul 26, 2026"],"2026.7.26")]
    else: rr=[(rows["rep"],"최근 분기")]
    strips=[rowstrip(r,178 if which=="yoy" else 112) for r,_ in rr]
    sc=min(1010/max(s_.width for s_ in strips),2.0)
    y=230 if which=="yoy" else 300
    d.text((40,150),"NVIDIA 10-Q 자본변동표 · 발행주식 (백만 주)",font=fo(PD,40),fill=WH,anchor="lm")
    for j,(st,(r,tag)) in enumerate(zip(strips,rr)):
        s2=st.resize((int(st.width*sc),int(st.height*sc)),Image.LANCZOS).convert("RGBA")
        k=ease((lt+0.4-0.45*j)/0.35)
        ov=Image.new("RGBA",s2.size,(0,0,0,0)); ImageDraw.Draw(ov).rectangle([0,0,s2.width*k,s2.height],fill=OR+(105,))
        s2=Image.alpha_composite(s2,ov).convert("RGB"); x=(WW-s2.width)//2
        im.paste(s2,(x,y)); y+=s2.height+70
    msg="24,347 → 24,147  (−0.8%)" if which=="yoy" else "자사주 9,400만 주 · 197억 달러"
    d.text((WW/2,y+60),msg,font=fo(PB,64),fill=OR,anchor="mm")
    return im
def headline(d):
    d.text((W/2,200),"주식 수 −0.8%",font=fo(PB,112),fill=OR,anchor="mm")
    d.text((W/2,335),"AI 1등 엔비디아가 한 일",font=fo(PB,80),fill=WH,anchor="mm")
import re
def subtitle(d,txt):
    segs=[(p[2:-2],True) if p.startswith("[[") else (p,False) for p in re.split(r"(\[\[.*?\]\])",txt) if p]
    full="".join(s for s,_ in segs); s=62
    while d.textlength(full,font=fo(PD,s))>980: s-=4
    w=d.textlength(full,font=fo(PD,s)); x=(W-w)/2; y=WY+WHh-110
    d.rounded_rectangle([x-28,y-s*0.85,x+w+28,y+s*0.85],radius=10,fill=(0,0,0,175))
    for t_,hl in segs: d.text((x,y),t_,font=fo(PD,s),fill=OR if hl else WH,anchor="lm"); x+=d.textlength(t_,font=fo(PD,s))
def frame(fi):
    t=fi/FPS; im=Image.new("RGBA",(W,H),(0,0,0,255)); d=ImageDraw.Draw(im)
    bi=max(i for i,b in enumerate(BEATS) if beat_span(b)[0]<=t+1e-6); b=BEATS[bi]; a,e=beat_span(b); lt=t-a; D=e-a
    k=b[2]
    if k=="chart": w=draw_chart(lt,D,final=False if b[3]==0 else lt>0)
    elif k=="table": w=draw_table(lt,D,b[3])
    else: w=draw_card(b[3][0],b[3][1],b[3][2],lt,D)
    im.paste(w,(WX,WY)); headline(d)
    li=[i for i,s in enumerate(subs) if s["start"]<=t<s["end"]]
    if li and not (li[0]==len(subs)-1 and t>subs[-1]["start"]+subs[-1]["d"]+0.2): subtitle(d,subs[li[0]]["text"])
    if SRC[k]: d.text((W/2,WY+WHh+60),SRC[k],font=fo(PM,40),fill=GR,anchor="mm")
    if bi==len(BEATS)-1 or bi==len(BEATS)-2: d.text((W/2,WY+WHh+130),"투자 권유 아님 · 정보 제공 목적",font=fo(PM,40),fill=GR,anchor="mm")
    return im.convert("RGB")
if __name__=="__main__":
    if "--still" in sys.argv:
        for x in sys.argv[2:]: frame(int(float(x)*FPS)).save(f"{O}/still_{x}.png")
        sys.exit()
    p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",f"{O}/video.mp4"],stdin=subprocess.PIPE)
    for fi in range(N): p.stdin.write(frame(fi).tobytes())
    p.stdin.close(); p.wait(); print("video",N,T)
