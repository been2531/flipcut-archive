from PIL import Image, ImageDraw, ImageFont
NK='/home/box/.fonts/NotoSansKR[wght].ttf'
def f(sz): return ImageFont.truetype(NK,sz)
SX,SY,SW,SH=507,508,1546,423
bns=[('A_red_pattern','현재 적용 중 (KR): 뒤집어 보는 생활 상식'),
     ('A_EN1_everyday_facts_flipped','EN1: Everyday facts, flipped'),
     ('A_EN2_flip_it_know_it','EN2: Flip it. Know it.'),
     ('A_EN3_facts_you_think_you_know','EN3: Facts you think you know')]
W=1900; rows=[]
sheet=Image.new('RGB',(W,120+len(bns)*620),(245,245,245)); d=ImageDraw.Draw(sheet)
d.text((40,30),'FlipCut 배너 A 영어 태그라인 시안 (DRAFT · 미적용)',font=f(44),fill=(20,20,20))
y=120
for n,lab in bns:
    im=Image.open(f'banner_{n}.png').convert('RGB')
    d.text((40,y),lab,font=f(32),fill=(30,30,30))
    tv=im.resize((640,360),Image.LANCZOS); tvd=ImageDraw.Draw(tv)
    tvd.rectangle((SX/4,SY/4,(SX+SW)/4,(SY+SH)/4),outline=(0,200,255),width=2)
    sheet.paste(tv,(40,y+55)); d.text((40,y+420),'TV 전체 2560×1440 (파란 선=안전영역)',font=f(20),fill=(100,100,100))
    desk=im.crop((0,SY,2560,SY+SH)).resize((1160,int(SH*1160/2560)),Image.LANCZOS)
    sheet.paste(desk,(710,y+55)); d.text((710,y+55+desk.height+5),'데스크톱 (2560×423)',font=f(20),fill=(100,100,100))
    mob=im.crop((SX,SY,SX+SW,SY+SH)).resize((700,int(SH*700/SW)),Image.LANCZOS)
    my=y+55+desk.height+40; sheet.paste(mob,(710,my)); d.text((1430,my),'모바일·안전영역\n(1546×423)',font=f(20),fill=(100,100,100))
    y+=620
sheet.crop((0,0,W,y)).save('banner_en_preview.jpg',quality=90); print(sheet.size)
