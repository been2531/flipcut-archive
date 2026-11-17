from PIL import Image, ImageDraw, ImageFont
BH='/usr/share/fonts/truetype/sand-box/google/Black Han Sans/BlackHanSans-Regular.ttf'
NK='/home/box/.fonts/NotoSansKR[wght].ttf'
def f(sz): return ImageFont.truetype(NK,sz)
avs=[('A_red_smugwave','A 빨강 · 능글 손인사'),('B_cream_wink','B 크림 · 윙크'),('C_navy_faceclose','C 네이비 · 얼굴 클로즈업')]
bns=[('A_red_pattern','A 빨강 + 반창고 패턴'),('B_night_livingroom','B 밤 거실 블러'),('C_cream_duo','C 크림 + 곰 두 마리')]
def circ(im,d):
    im=im.resize((d*4,d*4),Image.LANCZOS); m=Image.new('L',(d*4,d*4),0); ImageDraw.Draw(m).ellipse((0,0,d*4-1,d*4-1),fill=255)
    o=Image.new('RGBA',(d*4,d*4),(0,0,0,0)); o.paste(im,(0,0),m); return o.resize((d,d),Image.LANCZOS)
W=1900; sheet=Image.new('RGB',(W,3200),(245,245,245)); d=ImageDraw.Draw(sheet)
d.text((40,30),'FlipCut 채널 아이덴티티 시안 (DRAFT · 미적용)',font=f(44),fill=(20,20,20))
y=110
for i,(n,lab) in enumerate(avs):
    x=40+i*620; im=Image.open(f'avatar_{n}.png').convert('RGB')
    d.text((x,y),lab,font=f(28),fill=(40,40,40))
    sheet.paste(circ(im,240),(x,y+50),circ(im,240))
    for bgc,yy in [((255,255,255),y+50),((15,15,15),y+180)]:
        d.rounded_rectangle((x+270,yy,x+590,yy+120),radius=12,fill=bgc)
        c98=circ(im,98); sheet.paste(c98,(x+285,yy+11),c98); c48=circ(im,48); sheet.paste(c48,(x+410,yy+36),c48)
        c24=circ(im,24); sheet.paste(c24,(x+490,yy+48),c24)
    d.text((x+280,y+310),'240 / 98 / 48 / 24px',font=f(20),fill=(110,110,110))
y=480
SX,SY,SW,SH=507,508,1546,423
for n,lab in bns:
    im=Image.open(f'banner_{n}.png').convert('RGB')
    d.text((40,y),lab,font=f(30),fill=(30,30,30))
    tv=im.resize((640,360),Image.LANCZOS); tvd=ImageDraw.Draw(tv)
    tvd.rectangle((SX/4,SY/4,(SX+SW)/4,(SY+SH)/4),outline=(0,200,255),width=2)
    sheet.paste(tv,(40,y+50)); d.text((40,y+415),'TV (2560×1440, 파란 선=안전영역)',font=f(20),fill=(100,100,100))
    desk=im.crop((0,SY,2560,SY+SH)).resize((1160,int(SH*1160/2560)),Image.LANCZOS)
    sheet.paste(desk,(710,y+50)); d.text((710,y+50+desk.height+5),'데스크톱 (2560×423)',font=f(20),fill=(100,100,100))
    mob=im.crop((SX,SY,SX+SW,SY+SH)).resize((700,int(SH*700/SW)),Image.LANCZOS)
    sheet.paste(mob,(710,y+50+desk.height+40)); d.text((710+710,y+50+desk.height+40),'모바일\n(1546×423)',font=f(20),fill=(100,100,100))
    y+=470+300-180
sheet=sheet.crop((0,0,W,y+20)); sheet.save('preview.jpg',quality=90); print(sheet.size)
