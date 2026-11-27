# -*- coding: utf-8 -*-
import json, numpy as np, os
from PIL import Image, ImageDraw, ImageFont

KO = '/workspace/.local/share/fonts/NotoSansKR.ttf'
def F(sz, bold=False):
    return ImageFont.truetype(KO, sz)
def fk(sz):  # korean
    return ImageFont.truetype(KO, sz)

W = 2300
BG = (16,17,20); PANEL=(26,28,33); TXT=(226,230,236); DIM=(150,158,168); YEL=(255,209,102); CYAN=(96,208,225); RED=(240,96,84); GRN=(120,210,140)

still = lambda t: Image.open(f'frames/uk720/t{t:06.2f}.jpg').convert('RGB')

# clause text at time
w = json.load(open('raw/uk_whisper2.json'))
words = [x for s in w['segments'] for x in s['w']]
clauses = []
cur = []
for i, wd in enumerate(words):
    if cur and wd[1] - cur[-1][2] > 0.28:
        clauses.append(cur); cur = []
    cur.append(wd)
if cur: clauses.append(cur)
def clause_at(t):
    best = None
    for c in clauses:
        if c[0][1] - 0.6 <= t <= c[-1][2] + 0.6:
            best = c
    if best is None:
        after = [c for c in clauses if c[0][1] > t]
        best = after[0] if after else clauses[-1]
    return " ".join(x[0] for x in best)

CELLS = [
 (0.15, "세리프 워드마크 다이브 · 붉은 판 100%", "flush"),
 (0.60, "와이드 풀백 완료 · 'United Kingdom' 라벨+리더선", "pull"),
 (1.20, "라벨 유지 · 카메라 정지(드리프트만)", "hold"),
 (1.80, "왕관 배지 등장(스케일 인)", "pop"),
 (2.40, "왕관 배지 최대 · 푸시인 71%/s", "push"),
 (3.00, "여권 배지 추가(2개)", "pop"),
 (3.80, "경비병 배지 추가(3색)", "pop"),
 (4.60, "배지 3개 유지 · 살짝 풀백", "pull"),
 (5.40, "배지+라벨 겹침 없이 정렬", "hold"),
 (6.20, "4개 지역 색 채움 등장 · 라벨 4개", "pop"),
 (7.00, "'England' 강조", "push"),
 (8.00, "수도 라벨 4개(에든버러·벨파스트·카디프·런던)", "pop"),
 (9.00, "라벨 6개 동시 · 풀백 -47%/s", "pull"),
 (10.00, "정지 · 자막 'has its own capital'", "hold"),
 (11.00, "정지 유지", "hold"),
 (12.00, "11.9s 흰 프레임 플래시(0.3s) 후 복귀", "flash"),
 (13.00, "흰 역상 판 + '1' 숫자 2개(1 vs 4)", "invert"),
 (14.20, "역상 해제(붉은 판) · '1' 유지", "invert"),
 (15.00, "14.4s 하드 점프(-967%/s) → 본토+국기 배지", "cut"),
]
tagcolor = {"flush":YEL,"pull":CYAN,"hold":DIM,"pop":GRN,"push":GRN,"flash":YEL,"invert":YEL,"cut":RED}

H = 120 + 2*(356+78+16) + 380 + 250 + 90
sheet = Image.new('RGB', (W, H), BG)
d = ImageDraw.Draw(sheet)

d.text((28, 18), "GeoGlobeTales 실측 해부 — Is the UK a Country? (X4xOSvcREyI · 83.3s · 720p 원본 프레임)", font=fk(30), fill=TXT)
d.text((28, 58), "0~15초 연속 프레임 타임라인 · 카메라 배속/컷/레이어를 초 단위로 실측 (프레임은 YouTube 720p 디코드 원본 1080×1920 상당, 캡션 밴드는 실측치)", font=fk(17), fill=DIM)
d.text((28, 84), "측정 환경: 워크스페이스 Chromium 2코어 · 브라우저 내 requestVideoFrameCallback + canvas drawImage · 오디오는 WebAudio PCM 캡처(48kHz) → Whisper 단어 타임스탬프", font=fk(15), fill=(120,128,138))

cw, ch = 206, 366
per = 10
for i,(t, tag, kind) in enumerate(CELLS):
    r, c = divmod(i, per)
    x = 24 + c*(cw+16)
    y = 118 + r*(ch+78+14)
    im = still(t).resize((cw, ch))
    sheet.paste(im, (x,y))
    d.rectangle([x-1,y-1,x+cw,y+ch], outline=(70,74,82))
    lab = f"{t:0.2f}s"
    d.rectangle([x, y, x+64, y+22], fill=(0,0,0))
    d.text((x+5, y+3), lab, font=fk(16), fill=YEL)
    # speech clause
    txt = clause_at(t)
    col = TXT
    d.text((x, y+ch+6), txt[:34], font=fk(14), fill=col)
    if len(txt) > 34: d.text((x, y+ch+22), txt[34:68], font=fk(14), fill=col)
    d.text((x, y+ch+42), "· "+tag[:26], font=fk(13), fill=tagcolor[kind])
    if len(tag) > 26: d.text((x, y+ch+56), "  "+tag[26:52], font=fk(13), fill=tagcolor[kind])

# ---------------- chart ----------------
cy = 118 + 2*(ch+78+14) + 6
d.text((24, cy-2), "0~15초 카메라·화면 변화율 실측 (프레임 간 특징점 아핀 변환으로 계산)", font=fk(19), fill=TXT)
cy += 26
X0, X1 = 90, W-40
def tx(t): return X0 + (t/15.0)*(X1-X0)
# zoom panel
zh = 120; zy = cy
d.rectangle([X0, zy, X1, zy+zh], fill=(22,24,28))
d.line([X0, zy+zh*0.45, X1, zy+zh*0.45], fill=(60,64,72))
d.text((X0-84, zy+2), "줌 배속", font=fk(14), fill=CYAN)
d.text((X0-84, zy+18), "(%/s)", font=fk(12), fill=DIM)
r = json.load(open('raw/motion_uk.json'))
pts=[]
for e in r:
    t_, dt_, sc = e[0], e[1], e[2]
    if t_ > 16.0: break
    if dt_ < 0.12: continue
    rate = np.log(sc)/dt_*100
    pts.append((t_, rate))
def zv(v):
    v = max(-250, min(250, v))
    return zy+zh*0.45 - (v/250.0)*(zh*0.42)
for i in range(len(pts)-1):
    d.line([tx(pts[i][0]), zv(pts[i][1]), tx(pts[i+1][0]), zv(pts[i+1][1])], fill=CYAN, width=3)
d.text((X1-190, zy+4), "최대 -506%/s (0.43s, 홱 풀백)", font=fk(12), fill=DIM)
# diff panel
dh = 96; dy = zy+zh+30
d.rectangle([X0, dy, X1, dy+dh], fill=(22,24,28))
d.text((X0-84, dy+2), "화면 변화량", font=fk(14), fill=GRN)
d.text((X0-84, dy+18), "Δ(0~60)", font=fk(12), fill=DIM)
cap = json.load(open('../../downloads/ggt_uk_capture.json'))
dd = [(x[0], x[1]) for x in cap['diffs'] if x[0] <= 15.1]
for t_, v_ in dd:
    h = min(1.0, v_/50.0)*dh*0.92
    d.line([tx(t_), dy+dh-h, tx(t_), dy+dh], fill=GRN if v_ < 30 else RED)
# audio panel
ah = 80; ay = dy+dh+30
pcm = np.fromfile('raw/uk16k_v2.pcm', dtype=np.int16).astype(np.float32)/32768.
step = 1600
env = [float(np.sqrt((pcm[i:i+step]**2).mean())) for i in range(0, int(15*16000), step)]
d.rectangle([X0, ay, X1, ay+ah], fill=(22,24,28))
d.text((X0-84, ay+2), "오디오 RMS", font=fk(14), fill=YEL)
d.text((X0-84, ay+18), "(0~0.35)", font=fk(12), fill=DIM)
for i, e in enumerate(env):
    t_ = i*0.1
    h = min(1.0, e/0.35)*ah*0.9
    d.line([tx(t_), ay+ah-h, tx(t_), ay+ah], fill=(255,196,110))
# event markers
EVENTS = [(0.43,"워드마크→와이드\n-506%/s"),(1.90,"왕관 배지"),(3.00,"여권"),(3.80,"경비병"),(6.13,"지역 채움 4색"),(7.90,"수도 라벨"),(11.90,"흰 플래시"),(13.13,"역상+숫자"),(14.40,"하드 점프")]
for t_, name in EVENTS:
    x = tx(t_)
    d.line([x, zy, x, ay+ah], fill=(90,96,108))
    d.text((x+3, ay+ah+4), f"{t_:0.2f}", font=fk(12), fill=YEL)
    for j, line in enumerate(name.split("\n")):
        d.text((x+3, ay+ah+20+j*13), line, font=fk(11), fill=DIM)
# x axis ticks
for s in range(0,16):
    d.text((tx(s)-6, zy-16), str(s), font=fk(11), fill=(90,96,108))

# ---------------- typography band ----------------
ty = ay+ah+86
d.text((24, ty), "타이포·요소 실측 (720×1280 프레임 픽셀 측정 · 1080×1920 환산)", font=fk(19), fill=TXT)
ty += 30
items = [
 ('frames/uk720/t000.15.jpg', (0,180,720,760), "훅 워드마크: 세리프, 프레임 폭 100% 관통", "글자 높이 ≈ 400px/1280 (31%H)"),
 ('frames/uk720/t002.40.jpg', (150,880,570,950), "캡션: 볼드 산세리프, 흰색+소프트 그림자", "cap 31px(2.4%H) · 중심 y=71.4% · 1080환산 약 62px"),
 ('frames/uk720/t040.00.jpg', (180,520,520,620), "중앙 디스플레이: 세리프 이탤릭 노랑", "cap 53px(4.1%H) · 1080환산 약 80px"),
 ('frames/uk720/t002.40.jpg', (270,470,560,730), "아이콘 배지: 육각형+글로우", "203×260px = 28%W × 20%H"),
]
x = 24
for f, box, t1, t2 in items:
    im = Image.open(f).convert('RGB').crop(box)
    scale = 250/im.width
    im = im.resize((250, int(im.height*scale)))
    if im.height > 190:
        im = im.crop((0, 0, 250, 190))
    sheet.paste(im, (x, ty)); d.rectangle([x,ty,x+250,ty+im.height], outline=(70,74,82))
    d.text((x, ty+im.height+4), t1[:40], font=fk(13), fill=TXT)
    d.text((x, ty+im.height+20), t2[:46], font=fk(12), fill=CYAN)
    x += 268

sheet.save('/workspace/downloads/ggt_precision_timeline_sheet.png')
print("saved", sheet.size)
