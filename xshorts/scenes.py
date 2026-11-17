from PIL import Image,ImageDraw,ImageFont
W,H=1080,1200; BG=(14,15,20)
F="/workspace/wt-pair1/video/channel/cta/fonts/Pretendard-Bold.otf"
BH="/workspace/wt-pair1/video/channel/letterbox-layout/fonts/BlackHanSans-Regular.ttf"
def f(p,s): return ImageFont.truetype(p,s)
def hexc(c):
    c=c.lstrip("#"); c="".join(x*2 for x in c) if len(c)==3 else c; return tuple(int(c[i:i+2],16) for i in (0,2,4))
def base():
    im=Image.new("RGB",(W,H),BG); d=ImageDraw.Draw(im)
    for y in range(H):  # subtle vertical gradient
        v=int(6*(1-y/H)); d.line([(0,y),(W,y)],fill=(14+v,15+v,22+v))
    return im,d
def ok(t,p): return p!=BH or not any(c in "−↓↑→≠·" for c in t)
def fit(d,t,p,mx,maxw):
    p=p if ok(t,p) else F
    s=mx
    while s>20 and d.textlength(t,font=f(p,s))>maxw: s-=4
    return f(p,s)
def ctext(d,y,t,fo,col,anchor="mm"): d.text((W//2,y),t,font=fo,fill=col,anchor=anchor)
CY=430  # visual centre (captions cover lower window)
def big(main,sub,col):
    im,d=base(); fo=fit(d,main,BH,260,940); ctext(d,CY,main,fo,hexc(col))
    if sub: ctext(d,CY-fo.size*0.5-70,sub,fit(d,sub,F,58,940),(185,188,198))
    return im
def chip(t):
    im,d=base(); fo=fit(d,t,F,92,900); w=d.textlength(t,font=fo)
    d.rounded_rectangle([(W-w)/2-50,CY-fo.size*0.9,(W+w)/2+50,CY+fo.size*0.9],radius=40,outline=(90,95,110),width=4,fill=(26,28,36))
    ctext(d,CY,t,fo,(240,240,245)); return im
def vs(lm,ls,rm,rs,lc,rc):
    im,d=base()
    for x,m,s,c in ((W*0.27,lm,ls,lc),(W*0.73,rm,rs,rc)):
        fo=fit(d,m,BH,170,370); d.text((x,CY),m,font=fo,fill=hexc(c),anchor="mm")
        if s: d.text((x,CY-fo.size*0.5-60),s,font=fit(d,s,F,52,370),fill=(185,188,198),anchor="mm")
    d.line([(W/2,CY-170),(W/2,CY+130)],fill=(70,74,86),width=4); return im
def bars(items,hi,cap):
    im,d=base(); n=len(items); mx=max(v for _,_,v in items) if n>1 else items[0][2]*3
    if n==1: mx=items[0][2]*2.9
    base_y=800; top=180; bw=260; gap=160; x0=(W-(2*bw+gap))/2
    for i,(lab,txt,v) in enumerate(items):
        x=x0+i*(bw+gap); h=(base_y-top-90)*v/mx
        col=hexc("#35d07f") if i==hi else (95,100,115)
        d.rounded_rectangle([x,base_y-h,x+bw,base_y],radius=14,fill=col)
        fo=fit(d,txt,F,56,bw+140); d.text((x+bw/2,base_y-h-44),txt,font=fo,fill=(245,245,248),anchor="mm")
        d.text((x+bw/2,base_y+48),lab,font=fit(d,lab,F,46,bw+120),fill=(185,188,198),anchor="mm")
    d.line([(80,base_y),(W-80,base_y)],fill=(80,84,96),width=3)
    if cap: ctext(d,110,cap,f(F,54),(185,188,198))
    return im
def verdict(tk,v,col,sub):
    im,d=base(); ctext(d,CY-190,sub,f(F,56),(185,188,198)); ctext(d,CY-90,tk,f(BH,110),(240,240,245))
    fo=fit(d,v,BH,200,960); ctext(d,CY+90,v,fo,hexc(col)); return im
def lst(items,on):
    im,d=base(); y=170
    for i,t in enumerate(items):
        ok=i<on; c=(53,208,127) if ok else (90,95,110)
        d.rounded_rectangle([200,y-38,276,y+38],radius=12,outline=c,width=6,fill=c if ok else None)
        if ok: d.line([(214,y),(232,y+20),(264,y-22)],fill=BG,width=9)
        d.text((320,y),t,font=f(F,72),fill=(245,245,248) if ok else (130,134,146),anchor="lm"); y+=150
    return im
def rank(rows,hi):
    im,d=base(); y=200
    sc=[float(s) for _,s in rows]; lab=all(a>b for a,b in zip(sc,sc[1:]))
    for i,(n,s) in enumerate(rows):
        c=(53,208,127) if i==hi else (240,240,245); dim=hi>=0 and i!=hi
        if dim: c=(120,124,136)
        d.rounded_rectangle([110,y-70,970,y+70],radius=24,fill=(32,35,46) if i==hi else (22,24,31))
        nx=330 if lab else 160
        if lab: d.text((160,y),f"{i+1}위",font=f(F,64),fill=c,anchor="lm")
        d.text((nx,y),n,font=fit(d,n,F,68,900-nx-d.textlength(s,font=f(BH,92))-40),fill=c,anchor="lm")
        d.text((930,y),s,font=f(BH,92),fill=c,anchor="rm"); y+=190
    return im
def rings(n,a=None,b=None):
    im,d=base(); cx,cy=W/2,CY+20
    if n>=2: d.ellipse([cx-400,cy-400,cx+400,cy+400],outline=(53,208,127),width=8); d.text((cx,cy-330),b or "",font=f(F,64),fill=(53,208,127),anchor="mm")
    d.ellipse([cx-190,cy-190,cx+190,cy+190],outline=(79,209,255),width=8,fill=(20,34,44))
    d.text((cx,cy),a or "독점",font=f(BH,96),fill=(79,209,255),anchor="mm")
    if not a: d.text((cx,cy-260),"작은 시장",font=f(F,60),fill=(185,188,198),anchor="mm")
    return im
def stack():
    im,d=base(); y=760
    for i,t in enumerate(["CUDA","라이브러리","개발자 코드","AI 서비스"]):
        c=(79,209,255) if i==0 else (60+20*i,64+20*i,80+20*i)
        d.rounded_rectangle([200,y-130,880,y],radius=18,fill=c); d.text((540,y-65),t,font=f(F,64),fill=BG if i==0 else (245,245,248),anchor="mm"); y-=150
    return im
def link(a,b,lab):
    im,d=base(); y=CY
    for x,t in ((260,a),(820,b)):
        d.rounded_rectangle([x-200,y-90,x+200,y+90],radius=24,fill=(30,33,44),outline=(110,114,128),width=4); d.text((x,y),t,font=f(F,64),fill=(245,245,248),anchor="mm")
    if lab:
        for x in range(470,620,34): d.line([(x,y),(x+18,y)],fill=(79,209,255),width=6)
        col=(255,90,90) if "X" in lab else (79,209,255)
        d.text((540,y-140),lab,font=f(F,58),fill=col,anchor="mm")
        if "X" in lab: d.line([(505,y-35),(575,y+35)],fill=col,width=10); d.line([(505,y+35),(575,y-35)],fill=col,width=10)
    return im
def dots(total,keep):
    im,d=base(); cols=11; s=74; x0=(W-cols*s)/2+s/2; y0=180
    for i in range(total):
        r,c=divmod(i,cols); on=i<keep; x=x0+c*s; y=y0+r*s
        d.ellipse([x-26,y-26,x+26,y+26],fill=(79,209,255) if on else None,outline=(79,209,255) if on else (90,95,110),width=4)
    d.text((540,y0+4*s+70),"44 → 35",font=f(F,130),fill=(245,245,248),anchor="mm"); return im
def legend(hi):
    im,d=base(); y=200
    for i,(t,c) in enumerate((("MONOPOLY","#35d07f"),("CONTENDER","#ffd166"),("COMPETITOR","#ff5a5a"))):
        col=hexc(c) if hi in (-1,i) else (90,95,110)
        d.text((540,y),t,font=f(BH,130),fill=col,anchor="mm"); y+=210
    return im
def follow():
    im,d=base(); d.rounded_rectangle([250,180,830,340],radius=80,fill=(225,40,50))
    d.text((540,260),"+ 팔로우",font=f(F,92),fill=(255,255,255),anchor="mm")
    d.text((540,410),"@shib2_inu",font=f(F,52),fill=(200,203,212),anchor="mm")
    d.text((540,530),"Not financial advice",font=f(F,64),fill=(255,255,255),anchor="mm")
    d.text((540,610),"Not affiliated with Peter Thiel",font=f(F,50),fill=(235,235,240),anchor="mm")
    d.text((540,675),"투자 권유 아님 · 정보 제공 목적",font=f(F,36),fill=(160,164,176),anchor="mm")
    return im
def render(sc):
    k,*a=sc
    return dict(big=big,chip=chip,vs=vs,bars=bars,verdict=verdict,list=lst,rank=rank,rings=rings,stack=stack,link=link,dots=dots,legend=legend,follow=follow)[k](*a)
