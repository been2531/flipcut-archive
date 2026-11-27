# -*- coding: utf-8 -*-
import json, numpy as np
from PIL import Image, ImageDraw, ImageFont
KO='/workspace/.local/share/fonts/NotoSansKR.ttf'
def fk(s): return ImageFont.truetype(KO, s)
W=2300; BG=(16,17,20); TXT=(228,232,238); DIM=(150,158,168); YEL=(255,209,102); CYAN=(96,208,225); RED=(240,96,84); GRN=(126,214,146)
still=lambda t: Image.open(f'frames/uk720/t{t:06.2f}.jpg').convert('RGB')
w=json.load(open('raw/uk_whisper2.json'))
words=[x for s in w['segments'] for x in s['w']]
clauses=[]; cur=[]
for wd in words:
    if cur and wd[1]-cur[-1][2]>0.28: clauses.append(cur); cur=[]
    cur.append(wd)
if cur: clauses.append(cur)
def clause_at(t):
    best=None
    for c in clauses:
        if c[0][1]-0.6<=t<=c[-1][2]+0.6: best=c
    if best is None:
        nx=[c for c in clauses if c[0][1]>t]; best=nx[0] if nx else clauses[-1]
    return " ".join(x[0] for x in best)
def draw_clip(sheet, xy, txt, font, fill, maxw):
    layer=Image.new('RGBA',(int(maxw), font.size*2), (0,0,0,0))
    ld=ImageDraw.Draw(layer); ld.text((0,0), txt, font=font, fill=fill+(255,))
    sheet.paste(layer, (int(xy[0]), int(xy[1])), layer)
def fit(dr, txt, font, maxw):
    if dr.textlength(txt, font=font)<=maxw: return txt
    out=txt
    while out and dr.textlength(out+"…", font=font)>maxw: out=out[:-1]
    return out+"…"
CELLS=[
 (0.15,"세리프 워드마크 다이브 · 붉은 판","flush"),
 (0.60,"와이드 풀백 완료 · UK 라벨+리더선","pull"),
 (1.20,"라벨 유지 · 정지(드리프트)","hold"),
 (1.80,"왕관 배지 등장(스케일 인)","pop"),
 (2.40,"왕관 최대 · 푸시인 71%/s","push"),
 (3.00,"여권 배지 추가(2개)","pop"),
 (3.80,"경비병 배지 추가(3색)","pop"),
 (4.60,"배지 3개 · 살짝 풀백","pull"),
 (5.40,"배지 정렬 · 라벨 유지","hold"),
 (6.20,"지역 4색 채움 + 라벨 4개","pop"),
 (7.00,"'England' 라벨 강조","push"),
 (8.00,"수도 라벨 4개 등장","pop"),
 (9.00,"라벨 6개 · 풀백 -47%/s","pull"),
 (10.00,"정지 · 자막 유지","hold"),
 (11.00,"정지 유지","hold"),
 (12.00,"11.9s 흰 플래시(0.3s) 후 복귀","flash"),
 (13.00,"흰 역상 판 + '1' 숫자 2개","invert"),
 (14.20,"역상 해제(붉은 판) · '1' 유지","invert"),
 (15.00,"14.4s 하드 점프 → 본토+성조지 십자","cut"),
]
tc={"flush":YEL,"pull":CYAN,"hold":DIM,"pop":GRN,"push":GRN,"flash":YEL,"invert":YEL,"cut":RED}
cw,chh=198,352; per=10
cellblock=chh+96
H=124+2*cellblock+300+300+40+390
sheet=Image.new('RGB',(W,H),BG); d=ImageDraw.Draw(sheet)
d.text((26,16),"GeoGlobeTales 실측 해부 — Is the UK a Country? (X4xOSvcREyI · 83.3s · 최신작 80초 포맷)",font=fk(31),fill=TXT)
d.text((26,58),"0~15초 연속 프레임 타임라인. 프레임=YouTube 720p(1080×1920 상당) 디코드 원본 / 각 칸 아래 발화(Whisper 단어 타임스탬프)와 그 시점의 화면 장치",font=fk(17),fill=DIM)
d.text((26,84),"측정: Chromium(2코어) requestVideoFrameCallback+canvas drawImage, 오디오 WebAudio PCM 48kHz 캡처. 카메라는 프레임 간 ORB 특징점 아핀변환으로 배율/이동 산출",font=fk(15),fill=(122,130,140))
for i,(t,tag,kind) in enumerate(CELLS):
    r,c=divmod(i,per); x=22+c*(cw+18); y=120+r*cellblock
    sheet.paste(still(t).resize((cw,chh)),(x,y)); d.rectangle([x-1,y-1,x+cw,y+chh],outline=(72,76,84))
    d.rectangle([x,y,x+62,y+21],fill=(0,0,0)); d.text((x+4,y+2),f"{t:0.2f}s",font=fk(15),fill=YEL)
    sp="“"+clause_at(t)+"”"
    draw_clip(sheet,(x,y+chh+7),sp,fk(13),TXT,cw)
    draw_clip(sheet,(x,y+chh+26),"· "+tag,fk(13),tc[kind],cw)
# chart
cy=120+2*cellblock+2
d.text((26,cy),"0~15초 카메라 배속 · 화면 변화량 · 오디오 레벨(정렬된 시간축)",font=fk(20),fill=TXT)
X0,X1=104,W-36; tx=lambda t:X0+(t/15.)*(X1-X0)
top=cy+32; zh=110; zh0=top
d.rectangle([X0,zh0,X1,zh0+zh],fill=(21,23,27))
for z in (250,0,-250):
    yy=zh0+zh*0.5-(z/250.)*zh*0.44; d.line([X0,yy,X1,yy],fill=(52,56,64))
    d.text((X0-52,yy-7),f"{z:+d}%",font=fk(12),fill=DIM)
d.text((X0-96,zh0+2),"줌 배속",font=fk(14),fill=CYAN); d.text((X0-96,zh0+20),"(로그 %/s)",font=fk(11),fill=DIM)
mo=json.load(open('raw/motion_uk.json')); pts=[]
for e in mo:
    if e[0]>16.0: break
    if e[1]<0.12: continue
    pts.append((e[0],np.log(e[2])/e[1]*100))
zv=lambda v: zh0+zh*0.5-(max(-250,min(250,v))/250.)*zh*0.44
for i in range(len(pts)-1):
    d.line([tx(pts[i][0]),zv(pts[i][1]),tx(pts[i+1][0]),zv(pts[i+1][1])],fill=CYAN,width=3)
d.text((X1-250,zh0+6),"0.43s -506%/s(클립) · 14.4s -967%/s",font=fk(12),fill=DIM)
dh=86; dy=zh0+zh+34
d.rectangle([X0,dy,X1,dy+dh],fill=(21,23,27))
d.text((X0-96,dy+2),"화면 변화",font=fk(14),fill=GRN); d.text((X0-96,dy+20),"프레임 Δ",font=fk(11),fill=DIM)
cap=json.load(open('../../downloads/ggt_uk_capture.json'))
for t_,v_ in [(a,b) for a,b in cap['diffs'] if a<=15.1]:
    h=min(1.,v_/50.)*dh*0.9
    d.line([tx(t_),dy+dh-h,tx(t_),dy+dh],fill=(GRN if v_<30 else RED))
ah=70; ay=dy+dh+30
pcm=np.fromfile('raw/uk16k_v2.pcm',dtype=np.int16).astype(np.float32)/32768.
env=[float(np.sqrt((pcm[i:i+1600]**2).mean())) for i in range(0,int(15*16000),1600)]
d.rectangle([X0,ay,X1,ay+ah],fill=(21,23,27))
d.text((X0-96,ay+2),"오디오 RMS",font=fk(14),fill=YEL); d.text((X0-96,ay+20),"0~0.35",font=fk(11),fill=DIM)
for i,e in enumerate(env):
    h=min(1.,e/0.35)*ah*0.9; d.line([tx(i*0.1),ay+ah-h,tx(i*0.1),ay+ah],fill=(255,198,112))
EV=[(0.43,"워드마크→와이드"),(1.90,"왕관 배지"),(3.00,"여권"),(3.80,"경비병"),(6.13,"지역 4색"),(7.90,"수도 라벨"),(11.90,"흰 플래시"),(13.13,"역상+숫자"),(14.40,"하드 점프")]
for t_,nm in EV:
    x=tx(t_); d.line([x,zh0,x,ay+ah],fill=(88,94,106))
    d.text((x+3,ay+ah+6),f"{t_:0.2f}",font=fk(12),fill=YEL); d.text((x+3,ay+ah+22),nm,font=fk(11),fill=DIM)
for s in range(0,16):
    d.text((tx(s)-5,zh0-16),str(s),font=fk(11),fill=(96,102,112))
d.text((X1-18,zh0-16),"초",font=fk(11),fill=(96,102,112))
# typography band
ty=ay+ah+64
d.text((26,ty),"타이포·요소 실측 (720×1280 프레임 픽셀 측정 → 1080×1920 환산)",font=fk(20),fill=TXT)
ty+=32
items=[('frames/uk720/t000.15.jpg',(0,600,720,1010),"훅 워드마크","세리프 400px/1280(31%H), 프레임 관통"),
       ('frames/uk720/t002.40.jpg',(200,878,520,948),"캡션 밴드","cap 31px(2.4%H) 중심 y=71.4%, 1080환산 ≈62px, 그림자만"),
       ('frames/uk720/t040.00.jpg',(210,530,480,615),"중앙 디스플레이","세리프 이탤릭 노랑, cap 53px(4.1%H)"),
       ('frames/uk720/t002.40.jpg',(280,480,545,715),"아이콘 배지","육각형 203×260px = 28%W × 20%H + 외곽 글로우")]
x=26
for f,box,t1,t2 in items:
    im=Image.open(f).convert('RGB').crop(box); sc=270/im.width
    im=im.resize((270,int(im.height*sc)))
    if im.height>160: im=im.crop((0,0,270,160))
    sheet.paste(im,(x,ty)); d.rectangle([x,ty,x+270,ty+im.height],outline=(72,76,84))
    d.text((x,ty+im.height+5),t1,font=fk(14),fill=TXT); d.text((x,ty+im.height+23),t2[:44],font=fk(12),fill=CYAN)
    x+=288

# ---------------- darien hit strip ----------------
dy2=H-330
d.text((26,dy2),"역대 히트작 대조 — The Darien Gap (ulmKClgP85g · 48,292,867회 · 60.0초) 0~14초 (240p 캡처, 참고용)",font=fk(18),fill=TXT)
d.text((26,dy2+26),"같은 문법이 2년 전 히트작에도 있다: 1.1s 워드마크→와이드, 6.0/9.9/12.1s 판 전환, 14.6s 하드 점프. 이벤트 밀도는 1.5초당 1회로 최신작(2.3초)보다 더 촘촘하다.",font=fk(13),fill=DIM)
import glob
dfs=sorted(glob.glob('frames/darien/*.jpg'), key=lambda p: float(p.split('/t')[-1][:-4]))
x=26
for i,fp in enumerate(dfs):
    t=float(fp.split('/t')[-1][:-4])
    im=Image.open(fp).convert('RGB').resize((150,266))
    sheet.paste(im,(x,dy2+50)); d.rectangle([x-1,dy2+49,x+150,dy2+316],outline=(72,76,84))
    d.rectangle([x,dy2+50,x+52,dy2+68],fill=(0,0,0)); d.text((x+3,dy2+52),f"{t:0.1f}s",font=fk(13),fill=YEL)
    x+=160

d.text((26,H-30),"출처: 실제 재생 프레임(비로그인 YouTube 720p) · 원자료 downloads/ggt_uk_capture.json(30Hz 프레임 차분 1,965샘플) · downloads/ggt_uk_stills_720p.json(45장) · downloads/ggt_uk_audiocap2.wav",font=fk(12),fill=(110,118,128))
sheet.save('/workspace/downloads/ggt_precision_timeline_sheet.png')
print("ok",sheet.size)
