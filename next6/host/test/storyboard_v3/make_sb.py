# Storyboard v3 composite: existing assets only (no new AI images).
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
import math
H="/workspace/wt-pair1/packages/kinetic/public/host/"
PW,PH,CAP=360,640,200
BHS="/usr/share/fonts/truetype/sand-box/google/Black Han Sans/BlackHanSans-Regular.ttf"
NB="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"; NR="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
def F(p,s,i=1): return ImageFont.truetype(p,s,index=i) if p.endswith('ttc') else ImageFont.truetype(p,s)
RED=(232,50,60)
def bg(name,zoom=1.0,fx=0.5,fy=0.62,dark=1.0):
    im=Image.open(H+f"bgs/{name}.jpg").convert("RGB")
    w,h=im.size; cw,ch=w/zoom,h/zoom
    x0=min(max(fx*w-cw/2,0),w-cw); y0=min(max(fy*h-ch/2,0),h-ch)
    im=im.crop((int(x0),int(y0),int(x0+cw),int(y0+ch))).resize((PW,PH),Image.LANCZOS)
    return ImageEnhance.Brightness(im).enhance(dark).convert("RGBA")
def paste(c,src,cx,bottom,h=None,w=None,rot=0,bright=1.0,flip=False):
    im=Image.open(H+src).convert("RGBA") if isinstance(src,str) else src
    bb=im.getbbox(); im=im.crop(bb)
    if flip: im=im.transpose(Image.FLIP_LEFT_RIGHT)
    if bright!=1.0:
        a=im.getchannel("A"); im=ImageEnhance.Brightness(im.convert("RGB")).enhance(bright).convert("RGBA"); im.putalpha(a)
    s=(h/im.height) if h else (w/im.width)
    im=im.resize((max(1,int(im.width*s)),max(1,int(im.height*s))),Image.LANCZOS)
    if rot: im=im.rotate(rot,expand=True,resample=Image.BICUBIC)
    c.alpha_composite(im,(int(cx-im.width/2),int(bottom-im.height)))
def glow(c,x,y,r,col=(255,90,30),a=170):
    g=Image.new("RGBA",c.size,(0,0,0,0)); d=ImageDraw.Draw(g)
    d.ellipse((x-r,y-r,x+r,y+r),fill=col+(a,)); g=g.filter(ImageFilter.GaussianBlur(r*0.45)); c.alpha_composite(g)
def tag(c,text,y=14,col=(255,214,0)):
    d=ImageDraw.Draw(c); f=F(NB,19); w=d.textlength(text,font=f)
    d.rounded_rectangle((PW-w-26,y,PW-8,y+32),8,fill=col+(235,)); d.text((PW-w-17,y+3),text,font=f,fill=(20,20,20))
def cap_in(c,text,kw):
    # in-picture caption mock (bottom), red keyword
    d=ImageDraw.Draw(c); f=F(BHS,27); y=PH-78
    parts=text.split("[[");segs=[]
    for i,p in enumerate(parts):
        if i==0: segs.append((p,(255,255,255)))
        else: k,r=p.split("]]"); segs+= [(k,RED),(r,(255,255,255))]
    tw=sum(d.textlength(s,font=f) for s,_ in segs); x=(PW-tw)/2
    for s,col in segs:
        d.text((x,y),s,font=f,fill=col,stroke_width=3,stroke_fill=(0,0,0)); x+=d.textlength(s,font=f)
def titlebar(c,show=True):
    if not show: return
    d=ImageDraw.Draw(c); f=F(BHS,25); t="히터 꽂은 멀티탭, 괜찮곰?"
    d.text(((PW-d.textlength(t,font=f))/2,22),t,font=f,fill=(255,255,255),stroke_width=3,stroke_fill=(0,0,0))
def placeholder(c,box,label):
    d=ImageDraw.Draw(c); x0,y0,x1,y1=box
    for i in range(x0,x1,12): d.line((i,y0,i,y0+2),fill=(255,214,0),width=2); d.line((i,y1-2,i,y1),fill=(255,214,0),width=2)
    for j in range(y0,y1,12): d.line((x0,j,x0+2,j),fill=(255,214,0),width=2); d.line((x1-2,j,x1,j),fill=(255,214,0),width=2)
    f=F(NB,17); d.text((x0+6,y0+5),label,font=f,fill=(255,214,0),stroke_width=2,stroke_fill=(0,0,0))
def chain(c,cx,by,w,bright=1.6,heat=True):
    paste(c,"ep/bear-demo-v2/strip.png",cx+w*0.18,by-w*0.18,w=w,rot=-6,bright=bright)
    paste(c,"ep/bear-demo-v2/strip.png",cx-w*0.12,by,w=w,rot=8,bright=bright)
    if heat: glow(c,int(cx+w*0.3),int(by-w*0.42),int(w*0.32))
panels=[]
# 1 hook insert CU
c=bg("B04",2.4,0.80,0.66,0.8); chain(c,175,470,250)
d=ImageDraw.Draw(c)
for k in range(3): d.arc((210+k*8,150-k*30,260+k*8,200-k*30),200,340,fill=(200,200,200,170),width=4)
placeholder(c,(20,300,345,520),"N1 신규: 3단 멀티탭+히터 플러그")
tag(c,"글자 0 · 타이틀바 숨김",y=14,col=(120,220,255))
panels.append((c,"#1  0.0–1.0s  클로즈업 인서트","멀티탭에 멀티탭, 히터 플러그가 벌겋게. 연기 한 줄","X","VO 반창곰, 잠깐! · SFX 지지직"))
# 2 bear wake
c=bg("B04",1.25,0.45,0.70); chain(c,250,560,150,heat=True); paste(c,"poses/P02.png",130,600,h=330)
d=ImageDraw.Draw(c); d.text((180,230),"!",font=F(BHS,70),fill=RED,stroke_width=4,stroke_fill=(255,255,255))
titlebar(c); cap_in(c,"반창곰, [[잠깐]]!","")
panels.append((c,"#2  1.0–2.2s  미디엄 (곰 ①)","자다가 펄쩍: P08→P02, 펀치인+! 이모트","O P02","SFX 스크래치 · 타이틀바 페이드인"))
# 3 wide cord trace
c=bg("B04",1.0,0.5,0.62); chain(c,200,1060*PH/1792+70,110)
d=ImageDraw.Draw(c); pts=[(258,345),(240,395),(210,440),(170,470),(120,470)]
for a,b in zip(pts,pts[1:]): d.line((a,b),fill=RED,width=5)
d.ellipse((248,335,268,355),outline=RED,width=4)
titlebar(c); cap_in(c,"멀티탭에 멀티탭, [[히터]]까지?","")
panels.append((c,"#3  2.2–4.2s  와이드 부감","전선 따라 빨간 선이 그려짐: 히터→멀티탭→멀티탭→벽","X","SFX 휙+틱틱 · 카메라 위→아래 팬"))
# 4 ECU overheat
c=bg("B04",3.2,0.62,0.72,0.55); chain(c,190,470,330); glow(c,230,330,90,a=200)
d=ImageDraw.Draw(c); d.rounded_rectangle((40,110,320,150),18,outline=(255,255,255),width=3); d.rounded_rectangle((44,114,316,146),15,fill=RED)
d.text((52,152),"정격 용량  ▶  초과",font=F(NB,20),fill=(255,255,255),stroke_width=2,stroke_fill=(0,0,0))
placeholder(c,(20,240,345,520),"N1 크롭: 플러그 접점 ECU")
titlebar(c); cap_in(c,"용량 넘으면 [[과열]]돼","")
panels.append((c,"#4  4.2–6.3s  익스트림 클로즈업","플러그 접점 열기·아지랑이 + 용량 게이지가 빨강으로 넘침","X","SFX 웅~ 상승 험 · 느린 줌인"))
# 5 full card 387
c=Image.new("RGBA",(PW,PH),(18,22,38,255)); d=ImageDraw.Draw(c)
d.text((PW/2,250),"387건",font=F(BHS,110),fill=RED,anchor="mm",stroke_width=4,stroke_fill=(255,255,255))
d.text((PW/2,330),"멀티탭·콘센트·플러그 안전사고",font=F(NB,20),fill=(235,235,235),anchor="mm")
yrs=[("20",79),("21",52),("22",62),("23",93),("24",101)]
for i,(y,v) in enumerate(yrs):
    x=60+i*55; h=v*1.3; d.rectangle((x,520-h,x+34,520),fill=(232,50,60) if i==4 else (120,130,160))
    d.text((x+17,530),f"'{y}",font=F(NB,16),fill=(200,200,200),anchor="mt"); d.text((x+17,515-h),str(v),font=F(NB,15),fill=(255,255,255),anchor="mb")
d.text((PW/2,360),"2020~2024 · 한국소비자원 CISS",font=F(NR,16),fill=(170,170,190),anchor="mm")
titlebar(c); cap_in(c,"5년간 사고 [[387건]]","")
panels.append((c,"#5  6.3–8.4s  풀스크린 숫자 카드","387 카운트업 → 연도별 막대 5개가 차오름(마지막 막대 빨강)","X","SFX 틱틱틱+쿵 · 카드 스냅"))
# 6 mishap + joke
c=bg("B04",1.2,0.45,0.70); paste(c,"poses/P10.png",120,600,h=320)
paste(c,"overlay/bandaid.png",95,215,w=70,rot=40)
d=ImageDraw.Draw(c); d.ellipse((60,150,130,220),outline=(255,255,255),width=3)
d.rounded_rectangle((200,140,345,240),14,fill=(255,255,255,240),outline=(30,30,30),width=3)
d.text((272,180),"48.3%",font=F(BHS,40),fill=RED,anchor="mm"); d.text((272,222),"다친 사람 중 화상",font=F(NB,14),fill=(40,40,40),anchor="mm")
placeholder(c,(190,470,345,580),"N2 그을린 멀티탭")
d.rounded_rectangle((190,300,340,345),20,fill=(255,255,255),outline=(20,20,20),width=3); d.text((265,322),"괜찮곰~",font=F(BHS,26),fill=(20,20,20),anchor="mm")
titlebar(c); cap_in(c,"다친 사람 거의 절반이 [[화상]]","")
panels.append((c,"#6  8.4–12.0s  미디엄→MCU (곰 ②)","펑! 그을림→반창고+1(9.0s)→48.3% 카드→10.5 펀치인 '괜찮곰~'→아차(P09)","O P10→P01→P09","SFX 펑·찰싹·부저 · 플래시+흔들"))
# 7 rule1 unplug
c=bg("B04",3.0,0.55,0.74,0.75); paste(c,"ep/bear-demo-v2/strip.png",170,520,w=300,rot=4,bright=1.6)
paste(c,"ep/bear-demo-v2/strip.png",250,300,w=200,rot=-25,bright=1.6)
d=ImageDraw.Draw(c); d.line((60,140,300,380),fill=RED,width=14); d.line((300,140,60,380),fill=RED,width=14)
d.text((230,395),"↑ 뽑힘",font=F(NB,20),fill=(255,255,255),stroke_width=2,stroke_fill=(0,0,0))
placeholder(c,(20,420,345,560),"N1 재사용(2단 분리 상태)")
titlebar(c); cap_in(c,"멀티탭에 멀티탭 [[연결 금지]]","")
panels.append((c,"#7  12.0–14.7s  클로즈업 (곰 X)","위 멀티탭이 쑥 뽑혀 날아감 → 빨간 X 도장","X","SFX 뽁+도장 쾅 · 위로 튕김"))
# 8 rule2 right way
c=bg("B06",1.35,0.55,0.62); d=ImageDraw.Draw(c)
d.rounded_rectangle((250,300,310,370),10,fill=(240,240,235),outline=(120,120,120),width=2)
d.ellipse((262,318,276,332),fill=(60,60,60)); d.ellipse((284,318,298,332),fill=(60,60,60))
paste(c,"ep/bear-demo-v2/heater.png",205,560,w=150); d.line((240,470,262,350),fill=(40,40,40),width=5)
d.ellipse((290,250,340,300),fill=(40,180,90)); d.text((315,275),"✓",font=F(NB,32),fill=(255,255,255),anchor="mm")
titlebar(c); cap_in(c,"히터는 [[벽 콘센트]]에 혼자","")
panels.append((c,"#8  14.7–16.8s  정답 시연 (곰 X)","히터 플러그가 벽 콘센트에 혼자 딸깍 → 초록 체크","X","SFX 딸깍+반짝 · 좌→우 슬라이드"))
# 9 rule3 switch off -> pull back to safe nap
c=bg("B04",1.15,0.45,0.70); paste(c,"poses/P08.png",120,555,w=200)
d=ImageDraw.Draw(c); d.text((175,420),"z z",font=F(BHS,30),fill=(255,255,255),stroke_width=2,stroke_fill=(0,0,0))
ins=bg("B04",3.4,0.5,0.76,0.5); paste(ins,"ep/bear-demo-v2/strip.png",180,470,w=330,bright=1.7)
di=ImageDraw.Draw(ins); di.rounded_rectangle((60,250,130,320),10,fill=(60,60,60),outline=(255,255,255),width=3)
di.text((95,285),"OFF",font=F(BHS,22),fill=(255,255,255),anchor="mm")
arm=Image.open(H+"poses/P04.png").convert("RGBA"); arm=arm.crop((int(arm.width*0.55),int(arm.height*0.05),arm.width,int(arm.height*0.45))); paste(ins,arm,110,250,w=150,rot=-35)
ins=ins.resize((200,356)); c.alpha_composite(ins,(150,70)); d.rectangle((150,70,350,426),outline=(255,255,255),width=3)
d.text((155,430),"16.8 앞발 OFF 인서트",font=F(NB,15),fill=(255,214,0),stroke_width=2,stroke_fill=(0,0,0))
d.text((20,470),"17.8 줌아웃 →\n안심 낮잠",font=F(NB,15),fill=(255,214,0),stroke_width=2,stroke_fill=(0,0,0))
titlebar(c); cap_in(c,"자리 비우면 [[전원]] 꺼","")
panels.append((c,"#9  16.8–19.0s  인서트→미디엄 (곰 ③)","앞발이 스위치 OFF(1.0s, 앞발만) → 줌아웃: 정리된 거실에서 안심 낮잠(반창고 유지)","O 앞발→P08","SFX 딸깍(전원 다운) · 줌아웃"))
# 10 fixed branded end-card (identical every episode)
c=Image.new("RGBA",(PW,PH),(0,0,0,255)); g=Image.new("RGBA",(PW,PH)); gd=ImageDraw.Draw(g)
for y in range(PH): gd.line((0,y,PW,y),fill=(int(150+60*y/PH),int(225-30*y/PH),int(205-40*y/PH),255))
c.alpha_composite(g); d=ImageDraw.Draw(c)
for bx,by,lab,col in [(40,120,"구독",(196,20,28)),(40,200,"♥ 좋아요",(255,255,255)),(40,280,"🔔 알림",(255,255,255))]:
    d.rounded_rectangle((bx,by,bx+190,by+60),30,fill=col,outline=(30,30,30),width=3)
    d.text((bx+95,by+30),lab.replace("🔔 ","").replace("♥ ",""),font=F(NB,24),fill=(255,255,255) if col!=(255,255,255) else (30,30,30),anchor="mm")
d.text((240,150-20),"①",font=F(NB,22),fill=(30,30,30)); d.text((240,230-20),"②",font=F(NB,22),fill=(30,30,30)); d.text((240,310-20),"③",font=F(NB,22),fill=(30,30,30))
paste(c,"poses/P04.png",250,640,h=300,flip=True)
d.rounded_rectangle((12,560,140,600),12,fill=(255,255,255,230)); paste(c,"overlay/bandaid.png",36,594,w=36,rot=30)
d.text((90,580),"× N",font=F(BHS,24),fill=RED,anchor="mm")
d.text((76,540),"회차마다 이것만 변경",font=F(NB,13),fill=(30,30,30),anchor="mm")
d.text((300,30),"타이틀바·자막 X",font=F(NB,15),fill=(30,30,30),anchor="mm")
d.text((90,420),"20.7 휙(휩팬)\n→ #1 컷",font=F(NB,16),fill=(30,30,30),anchor="mm")
panels.append((c,"#10  19.0–21.0s  고정 엔드카드 (곰 ④)","매회 동일: 구독(19.2)→좋아요(19.7)→알림(20.2) 꾹꾹 · 반창고 개수만 변경 · 끝 휩팬으로 #1과 이음","O P04","무음 + 시그니처 징글 ~1s(딩-딩-띠링) · VO 없음"))
# assemble
G=16; cols=5; W=cols*PW+(cols+1)*G; HDR=110
Hh=HDR+2*(PH+CAP)+3*G
sheet=Image.new("RGB",(W,Hh),(14,14,18)); d=ImageDraw.Draw(sheet)
d.text((G,18),"반창곰 STORYBOARD v3 · 히터 꽂은 멀티탭, 괜찮곰? (21s, 10컷)",font=F(BHS,40),fill=(255,255,255))
d.text((G,70),"곰 4비트(훅·사고·안심·고정 엔드카드) 8.0s + 앞발 인서트 1.0s = 9.0s / 21s ≈ 43%  ·  노란 점선 = 신규 Grok 이미지(N1 3단 멀티탭+히터 플러그, N2 그을린 멀티탭)로 교체할 자리  ·  기존 에셋 합성 목업",font=F(NR,20),fill=(200,200,210))
for i,(c,t1,t2,bear,t3) in enumerate(panels):
    r,k=divmod(i,cols); x=G+k*(PW+G); y=HDR+r*(PH+CAP+G)
    sheet.paste(c.convert("RGB"),(x,y))
    d.rectangle((x,y+PH,x+PW,y+PH+CAP),fill=(30,30,38))
    on=bear.startswith("O"); col=(232,50,60) if on else ((255,170,40) if bear=="발만" else (90,100,120))
    lab="곰 "+("O "+bear[2:] if on else ("앞발만" if bear=="발만" else "X"))
    d.rounded_rectangle((x+8,y+PH+10,x+8+d.textlength(lab,font=F(NB,18))+18,y+PH+40),8,fill=col)
    d.text((x+17,y+PH+12),lab,font=F(NB,18),fill=(255,255,255))
    d.text((x+10,y+PH+48),t1,font=F(NB,21),fill=(255,255,255))
    # wrap t2
    f=F(NR,17); line="";yy=y+PH+80
    for ch in t2:
        if d.textlength(line+ch,font=f)>PW-20: d.text((x+10,yy),line,font=f,fill=(215,215,225)); yy+=22; line=ch
        else: line+=ch
    d.text((x+10,yy),line,font=f,fill=(215,215,225)); yy+=24
    d.text((x+10,min(yy,y+PH+CAP-26)),t3,font=F(NR,15),fill=(150,200,255))
sheet.save("/workspace/next6/host/test/storyboard_v3.jpg",quality=90)
print(sheet.size)
