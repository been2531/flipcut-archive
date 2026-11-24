#!/usr/bin/env python3
"""Build the viral expression-styles reference sheet (v2: 4 style families + counter-example column)."""
import json, os, glob
from PIL import Image, ImageDraw, ImageFont

W_OUT = 1660
MARGIN = 34
COLS = 5
GAP = 15
CARD_W = (W_OUT - 2 * MARGIN - GAP * (COLS - 1)) // COLS
FRAME_W = CARD_W - 22
FRAME_H = int(FRAME_W * 16 / 9)
TEXT_H = 176
CARD_H = FRAME_H + TEXT_H
HEAD_H = 172
TITLE_H = 116
FOOT_H = 92

FONT = '/workspace/.local/share/fonts/NotoSansKR.ttf'


def f(size, weight=None):
    ft = ImageFont.truetype(FONT, size)
    if weight:
        try:
            ft.set_variation_by_name(weight)
        except Exception:
            pass
    return ft


INK = (24, 24, 24)
GREY = (112, 110, 106)
LINE = (219, 217, 211)
PAPER = (251, 250, 247)

FAMILIES = [
    ("F1  미니멀 캐릭터 · 스틱맨", "흰 바탕 + 선 1종 + 캐릭터 1명\n색 1~2개, 정보는 자막이 나른다", (236, 234, 227)),
    ("F2  손그림 종이 · 노트 · 칠판", "크라프트·모눈·줄노트 질감 + 잉크/볼펜\n색 2~4개, 손글씨 숫자와 라벨", (234, 233, 226)),
    ("F3  플랫 벡터 캐릭터 애니", "면 채색 + 굵은 외곽선 + 장면 전체\n캐릭터 연기가 정보를 대신한다", (233, 235, 229)),
    ("F4  한 캔버스 · 3D · 데이터 · 퀴즈", "화면 1장 고정 + 요소 1개 이동\n숫자·라벨·질문이 주인공", (232, 234, 236)),
    ("반례  브랜드가 커도 쇼츠는 죽는다", "구독 800만~2,300만인데 최근30 중앙값\n수만 회. 클립 재활용은 통하지 않았다", (240, 232, 230)),
]

DATA = [
    # ---- F1
    (0, 'CasuallyExplained', 'Casually Explained', '구독 422만 · 최근30 중앙값 22.4만', '30초 · 주 7편 몰아 올림',
     '데포르메 반신 1명, 얇은 갈색 잉크 1색.\n배경 94%가 흰색 한 색, 세리프 제목.'),
    (0, 'ProductivePeter', 'Productive Peter', '구독 53만 · 최근30 중앙값 1.5천', '65초 · 주 0.4편',
     '손글씨 제목 + 빨간 밑줄 한 단어, 납작한 교실.\n스타일은 좋은데 쇼츠는 안 뜬다(롱폼 채널).'),
    (0, 'Domics', 'Domics', '구독 715만 · 최근30 중앙값 18.6만', '64초 · 주 0.16편',
     '흰 배경 + 굵은 외곽선 캐릭터 + 흰 테두리 자막.\n표정 연기가 전부, 소품 최소.'),
    (0, 'ReversHub', 'Revers Hub', '구독 12.2만 · 최근30 중앙값 3.7만 (최고 490만)', '60초 · 주 0.6편',
     '잉크 라인 + 하프톤 점묘 + 크림 종이.\n액센트는 빨강 1색(구독 유도선까지 같은 색).'),
    # ---- F2
    (1, 'minutephysics', 'MinutePhysics', '구독 599만 · 최근30 중앙값 20.9만', '46초 · 주 0.23편',
     '줄 노트 + 볼펜 드로잉 + 손글씨 온도 숫자.\n정교함 대신 "사람이 그린" 신호를 판다.'),
    (1, 'MinuteEarth', 'MinuteEarth', '구독 334만 · 최근30 중앙값 10.9만', '75초 · 주 1.3편',
     '크라프트 종이 위 플랫 지형 3색(모래·바위·물).\n같은 거북이를 복제·변주, 캐릭터는 손톱만 하게.'),
    (1, 'Tapakapa', 'Tapakapa', '구독 26.5만 · 최근30 중앙값 12.2만', '50초 · 2025-12 이후 휴면',
     '순백 위에 동일 인물 도트를 가로로 배열.\n텍스트 0자, 색 2색 — 편집 디자인에 가깝다.'),
    (1, 'sprouts', 'Sprouts', '구독 195만 · 최근30 중앙값 1.15만', '56초 · 2025-08 이후 휴면',
     '흰 바탕 + 검정 라인 아이콘 + 굵은 제목 + 빨간 단어 1개.\n가장 값싸게 흉내낼 수 있는 계열.'),
    # ---- F3
    (2, 'theodd1sout', 'TheOdd1sOut', '구독 2,090만 · 최근30 중앙값 410만', '56초 · 주 0.3편',
     '굵은 외곽선 + 장면 전체 채색, 풀 애니메이션.\n코드로는 불가능 — 인력 애니메이션.'),
    (2, 'yellowdudeshorts', 'Yellow Dude Shorts', '구독 6.5만 · 최근30 중앙값 5.4천', '12초 · 주 3.5편',
     '노란 캐릭터 1개를 고정하고 동작만 교체.\n본채널(169만) 캐릭터를 쇼츠에 이식 중.'),
    (2, 'IceCreamSandwich', 'Ice Cream Sandwich', '구독 384만 · 최근30 중앙값 190만 (3편뿐)', '28초 · 2025-11 이후 없음',
     '흰 낙서 + 손글씨 대사, 컷마다 다른 장면.\n편수가 극히 적어도 한 편이 크게 터진다.'),
    (2, 'kurzgesagt', 'Kurzgesagt', '구독 2,580만 · 최근30 중앙값 140만', '72초 · 주 0.7편',
     '파스텔 그라디언트 + 3D 셰이딩 구체 + pill 라벨.\n색 8종·채도 0.39로 이 시트 최고.'),
    # ---- F4
    (3, 'ZackDFilms', 'Zack D. Films', '구독 2,970만 · 최근30 중앙값 615만', '36초 · 주 49편',
     '초근접 실사풍 3D + 흰 캡션 한 줄.\n화면당 정보 1개, 전편이 같은 조명·렌즈.'),
    (3, 'metaballstudios', 'MetaBall Studios', '구독 198만 · 최근30 중앙값 4.2만', '32초 · 사실상 휴면',
     '다크 스페이스 3D + 촘촘한 데이터 라벨.\n"비교"를 라벨 밀도로 밀어붙이는 방식.'),
    (3, 'PracticalEngineering_quiz', 'Practical Engineering', '구독 485만 · 최근30 중앙값 56만', '59초 · 2022 시리즈 종료',
     '실사 사진(위) + 진행자(아래) + 질문 자막.\nEp.1~16 번호 시리즈로 반복.'),
    (3, 'GeoGlobeTales', 'GeoGlobeTales', '구독 209만 · 최근30 중앙값 345만', '81.5초 · 3~4일 간격',
     '위성 지도 1장 고정 + 경로 1개 + 단어 라벨.\n사용자 @globeflipx의 기존 벤치마크.'),
    # ---- 반례
    (4, 'Vox', 'Vox', '구독 1,270만 · 최근30 중앙값 1.35만', '90초 · 주 12편',
     '실사 영상 + 초대형 키네틱 자막(노란 하이라이트).\n클립 양산(주 12편)이 쇼츠에선 실패.'),
    (4, 'TEDEd', 'TED-Ed', '구독 2,300만 · 최근30 중앙값 12.9만', '48초 · 2026-04 이후 없음',
     '쇼츠는 크리에이터 실사 클립.\n브랜드의 모션그래픽은 롱폼에만 남아 있다.'),
    (4, 'johnnyharris', 'Johnny Harris', '구독 802만 · 최근30 중앙값 20.2만', '99초 · 주 0.46편',
     '쇼츠는 팟캐스트 클립 — 시그니처 지도 편집은 롱폼.\n브랜드 쇼츠 ≠ 그 브랜드의 스타일.'),
    (4, 'HalfAsInteresting', 'Half as Interesting', '구독 295만 · 최근30 중앙값 99.9만 (3편)', '53초 · 2021년 이후 없음',
     '지도 + 데드팬 자막, 3편뿐.\n높은 중앙값은 옛 표본 — 현재 활성 채널 아님.'),
]


CHROME = {'Vox': (62, 26), 'johnnyharris': (62, 26), 'TEDEd': (120, 30),
          'kurzgesagt': (62, 26), 'CleoAbram': (62, 26)}


def to_916(im):
    w, h = im.size
    tw, th = (w, int(w * 16 / 9)) if w / h >= 9 / 16 else (int(h * 9 / 16), h)
    x0, y0 = (w - tw) // 2, (h - th) // 2
    return im.crop((x0, y0, x0 + tw, y0 + th))


USE_THUMB = {'TEDEd'}


def load_frame(handle):
    live = f'/workspace/downloads/ref_styles/{handle}/live_frame.png'
    if os.path.exists(live) and handle not in USE_THUMB:
        im = Image.open(live).convert('RGB')
        if handle in CHROME:
            t, b = CHROME[handle]
            im = im.crop((0, t, im.width, im.height - b))
        return to_916(im)
    for pat in ('*_maxresdefault.jpg', '*_hq2.jpg', '*.jpg'):
        fs = sorted(glob.glob(f'/workspace/downloads/ref_styles/{handle}/{pat}'))
        if fs:
            im = Image.open(fs[0]).convert('RGB')
            w, h = im.size
            cw = int(h * 9 / 16)
            x0 = (w - cw) // 2
            return to_916(im.crop((x0, 0, x0 + cw, h)))
    return Image.new('RGB', (9, 16), (228, 228, 224))


def fit(im, w, h):
    im = im.copy()
    im.thumbnail((w, h), Image.LANCZOS)
    canvas = Image.new('RGB', (w, h), (240, 239, 235))
    canvas.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return canvas


metrics = json.load(open('/workspace/work/format_research/style_metrics.json'))

H = TITLE_H + HEAD_H + 4 * (CARD_H + 22) + FOOT_H
sheet = Image.new('RGB', (W_OUT, H), PAPER)
d = ImageDraw.Draw(sheet)

d.text((MARGIN, 24), '최근 떡상 쇼츠 · 표현 방식(비주얼 스타일) 레퍼런스', font=f(39, 'Bold'), fill=INK)
d.text((MARGIN, 72), '2026-11-18 실측 · yt-dlp로 쇼츠 탭 전수 조회(최근 30편 중앙값) + 실제 재생 화면 프레임 · "색 N"은 프레임 픽셀 측정값',
       font=f(18), fill=GREY)

for ci, (name, rule, bg) in enumerate(FAMILIES):
    x = MARGIN + ci * (CARD_W + GAP)
    y = TITLE_H
    d.rectangle([x, y, x + CARD_W, y + HEAD_H - 16], fill=bg)
    d.text((x + 11, y + 12), name, font=f(19, 'Bold'), fill=INK)
    yy = y + 44
    for line in rule.split('\n'):
        d.text((x + 11, yy), line, font=f(15), fill=(64, 62, 58))
        yy += 21

col_count = [0] * COLS
for (ci, handle, name, stat1, stat2, note) in DATA:
    r = col_count[ci]
    col_count[ci] += 1
    x = MARGIN + ci * (CARD_W + GAP)
    y = TITLE_H + HEAD_H + r * (CARD_H + 22)
    d.rectangle([x, y, x + CARD_W, y + CARD_H], fill=(255, 255, 255), outline=LINE)
    fr = fit(load_frame(handle), FRAME_W, FRAME_H)
    sheet.paste(fr, (x + 11, y + 11))
    d.rectangle([x + 11, y + 11, x + 11 + FRAME_W, y + 11 + FRAME_H], outline=(226, 224, 218))
    ty = y + FRAME_H + 20
    d.text((x + 11, ty), name[:24], font=f(19, 'Bold'), fill=INK)
    d.text((x + 11, ty + 26), stat1, font=f(15), fill=(50, 50, 50))
    d.text((x + 11, ty + 46), stat2, font=f(14), fill=GREY)
    m = metrics.get(handle)
    yy = ty + 70
    if m:
        d.text((x + 11, yy), f"색 {m['n90']}", font=f(13), fill=GREY)
        for j, (hexv, share) in enumerate(m['top'][:6]):
            c = tuple(int(hexv[k:k + 2], 16) for k in (1, 3, 5))
            d.rectangle([x + 50 + j * 15, yy - 1, x + 50 + j * 15 + 12, yy + 12], fill=c, outline=(203, 203, 203))
    yy = ty + 94
    for line in note.split('\n'):
        d.text((x + 11, yy), line, font=f(14), fill=(90, 88, 84))
        yy += 19

fy = H - FOOT_H + 4
d.line([MARGIN, fy - 6, W_OUT - MARGIN, fy - 6], fill=LINE)
d.text((MARGIN, fy + 6), '"색 N" = 화면을 90% 덮는 색 개수(적을수록 단순) · 최근30 중앙값 = 쇼츠 탭 최신 30편 조회수 중앙값 · 구독·조회수는 yt-dlp 공개 카운트(2026-11-18 기준)',
       font=f(15), fill=GREY)
d.text((MARGIN, fy + 30), '프레임: youtube.com/shorts 실제 재생 화면 캡처(일부는 자동 생성 썸네일 프레임) · 원본: downloads/ref_styles/<채널>/ · 원자료: work/format_research/channels2.json',
       font=f(15), fill=GREY)

sheet.save('/workspace/downloads/viral_expression_styles_sheet.png')
print(sheet.size)
