from PIL import Image, ImageDraw, ImageFilter, ImageFont
W,H=1080,1500; F="/usr/share/fonts/truetype/sand-box/custom/Pretendard/Pretendard-"
f=lambda s,w="SemiBold": ImageFont.truetype(F+w+".otf",s)
def base():
    im=Image.new("RGB",(W,H),(18,18,20)); d=ImageDraw.Draw(im)
    for r in range(380,0,-20): d.ellipse((W/2-r*1.6,H/2-r,W/2+r*1.6,H/2+r),fill=(18+(380-r)//22,18+(380-r)//22,22+(380-r)//20))
    im=im.filter(ImageFilter.GaussianBlur(40)); d=ImageDraw.Draw(im)
    px,pw,ph=W/2-180,360,740; py=(H-ph)/2
    sh=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle((px+8,py+16,px+pw+8,py+ph+16),52,fill=(0,0,0,150)); im.paste(sh.filter(ImageFilter.GaussianBlur(18)),(0,0),sh.filter(ImageFilter.GaussianBlur(18)))
    d.rounded_rectangle((px-10,py-10,px+pw+10,py+ph+10),60,fill=(40,40,44)); d.rounded_rectangle((px,py,px+pw,py+ph),50,fill=(10,10,12))
    d.rounded_rectangle((W/2-50,py+14,W/2+50,py+42),14,fill=(0,0,0))
    d.text((px+34,py+22),"9:41",font=f(20),fill=(235,235,240))
    return im,d,px,py,pw,ph
def cx(d,t,y,fo,fill): b=d.textbbox((0,0),t,font=fo); d.text((W/2-(b[2]-b[0])/2,y),t,font=fo,fill=fill)
def call(name,sub,red=False,out="call.png"):
    im,d,px,py,pw,ph=base()
    cx(d,name,py+140,f(64,"Bold"),(255,255,255))
    cx(d,sub,py+222,f(22,"Regular"),(230,60,66) if red else (170,170,176))
    labels=["소리 끔","키패드","스피커","통화 추가","녹음","연락처"]
    for i,l in enumerate(labels):
        x=px+70+(i%3)*110; y=py+340+(i//3)*120
        d.ellipse((x-34,y-34,x+34,y+34),fill=(52,52,58)); cx2=x
        b=d.textbbox((0,0),l,font=f(16,"Regular")); d.text((x-(b[2]-b[0])/2,y+44),l,font=f(16,"Regular"),fill=(200,200,206))
    d.ellipse((W/2-40,py+ph-130,W/2+40,py+ph-50),fill=(232,52,58))
    d.line((W/2-18,py+ph-90,W/2+18,py+ph-90),fill=(255,255,255),width=6)
    im.save(out)
def sms(out="sms.png"):
    im,d,px,py,pw,ph=base()
    d.rectangle((px,py+60,px+pw,py+130),fill=(22,22,26))
    cx(d,"010-XXXX-XXXX",py+80,f(22,"SemiBold"),(240,240,244))
    cx(d,"오늘 오후 2:14",py+170,f(16,"Regular"),(130,130,136))
    bx,by=px+24,py+210
    d.rounded_rectangle((bx,by,bx+280,by+190),24,fill=(44,44,50))
    y=by+20
    for t,c in [("[알림] 고객님 확인이",(235,235,240)),("필요한 내역이 있습니다.",(235,235,240)),("아래 링크에서 확인하세요.",(235,235,240)),("http://xx.xx/a1b2",(90,160,255))]:
        d.text((bx+20,y),t,font=f(20,"Regular"),fill=c); y+=40
    d.rounded_rectangle((px+20,py+ph-80,px+pw-20,py+ph-34),22,outline=(70,70,76),width=2)
    d.text((px+40,py+ph-70),"메시지 입력",font=f(18,"Regular"),fill=(110,110,116))
    im.save(out)
call("112","통화 중 00:03",out="call1.png")
call("112","연결된 상대: 사기범",red=True,out="call2.png")
sms()

call("1332","연결된 상대: 사기범",red=True,out="call1332.png")
call("1332","다른 전화 · 통화 중 00:05",out="callsafe.png")
def airplane(out="air.png"):
    im,d,px,py,pw,ph=base()
    # control-centre tile: one big orange airplane-mode toggle, no words
    tx,ty,ts=W/2-110,py+200,220
    d.rounded_rectangle((tx,ty,tx+ts,ty+ts),56,fill=(255,149,0))
    cx_,cy_=W/2,ty+ts/2; s_=1.0
    body=[(cx_-8,cy_-80),(cx_+8,cy_-80),(cx_+10,cy_-20),(cx_+75,cy_+15),(cx_+75,cy_+32),(cx_+10,cy_+12),(cx_+8,cy_+55),(cx_+30,cy_+72),(cx_+30,cy_+84),(cx_,cy_+75),(cx_-30,cy_+84),(cx_-30,cy_+72),(cx_-8,cy_+55),(cx_-10,cy_+12),(cx_-75,cy_+32),(cx_-75,cy_+15),(cx_-10,cy_-20)]
    d.polygon(body,fill=(255,255,255))
    for i in range(4):
        x=px+50+i*72; d.rounded_rectangle((x,py+470,x+52,py+522),16,fill=(52,52,58))
    im.save(out)
airplane()
