#!/usr/bin/env python3
"""Build the FlipCut map-unit reference contact sheet from real captured YouTube frames."""
from PIL import Image, ImageDraw, ImageFont
import os, textwrap

SRC = "browser"
OUT = "downloads/flipcut_ref_map_units_sheet_v2.png"
FONT_R = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"
FONT_B = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"

f_title = ImageFont.truetype(FONT_B, 30)
f_head = ImageFont.truetype(FONT_B, 17)
f_body = ImageFont.truetype(FONT_R, 14)
f_small = ImageFont.truetype(FONT_R, 12)
f_tag = ImageFont.truetype(FONT_B, 13)
f_foot = ImageFont.truetype(FONT_B, 14)

CELL_W, IMG_H = 620, 328
PAD, GAP, LABEL_H = 20, 16, 132

cells = [
    dict(
        file="kg_1050-2026-11-22-141605.png", kind="16:9",
        tag="A 군대",
        channel="Kings and Generals · 507,182회",
        title="Battle of Hydaspes 326 BC (10:50)",
        tech="지형도 위 '보드게임 카운터'. 납작한 카드형 유닛(기병·코끼리·창병 흰 실루엣 + 수치), 진영색은 자주/적갈, 카드는 진형 방향대로 살짝 돌려 배치. 연한 테두리 + 오른쪽아래 접지 그림자. 지휘관은 은테 초상 메달 + 두루마리 이름표.",
        box=(330, 280, 860, 640),
    ),
    dict(
        file="hc_1522-2026-11-22-141705.png", kind="16:9",
        tag="B 함대",
        channel="Historia Civilis · 1,320,957회",
        title="The Battle of Actium (15:22)",
        tech="그림자 없는 '순수 도형 토큰'. 함선은 검은 외곽선 타원, 육군은 X 사각형. 지도 자체의 선 굵기·팔레트와 같은 규칙이라 완전 평면인데 한 장면으로 읽힘. 수량은 토큰을 줄줄이 배열해 표현.",
        box=(470, 220, 1060, 690),
    ),
    dict(
        file="gh_0922-2026-11-22-142121.png", kind="16:9",
        tag="C 상인",
        channel="Geo History · 1,995,291회",
        title="History of the Major Trade Routes (9:22)",
        tech="동전형 픽토그램 메달. 두꺼운 링 + 소프트 그림자 + 단색 아이콘(은괴·낙타). 지도는 2색 평면, 라벨은 회색, 연도 플라크·범례까지 같은 재료. '링+그림자'가 얹힘을 만드는 핵심.",
        box=(940, 190, 1300, 545),
    ),
    dict(
        file="e2h_0715-2026-11-22-141823.png", kind="16:9",
        tag="D 사도",
        channel="Ear to Hear · 2,023,663회",
        title="The Entire Life of the Apostle Paul (7:15)",
        tech="초상 메달 유닛. 실제 인물 사진을 원형으로 자르고 링(현재 인물=빨강, 동행=검정) + 이름 리본. 이동은 두꺼운 보랏빛 리본 경로가 따라 자라남. 위성 지형 위에서도 안 떠 보이는 건 링·그림자·라벨 3종 세트.",
        box=(430, 200, 930, 560),
    ),
    dict(
        file="bp_0121-2026-11-22-141905.png", kind="16:9",
        tag="E 성경지도",
        channel="BibleProject · 1,339,935회",
        title="Paul's Missionary Journeys: Acts 13-20 (1:21)",
        tech="종이 재질 지도 + 손글씨 지명. 유닛 없이 점·라벨·점선만 움직임. 국경선은 크레용 질감, 바다엔 섬유 결, 글자도 손으로 쓴 서체라 경로와 지도가 같은 재료로 보임. 133만뷰 채널도 유닛 스프라이트는 안 씀.",
        box=(600, 300, 1120, 640),
    ),
    dict(
        file="short_bible_1-2026-11-22-141927.png", kind="9:16",
        tag="F 쇼츠",
        channel="Bible Map Store · 약 1.4만회",
        title="Paul's First Missionary Journey – in 1min (0:34)",
        tech="9:16 세로 지도. 고전 지도책풍 손그림 지도, 빨간 점선 경로 + 번호 정류장(1) + 굵은 자막. 세로용으로 지도를 다시 그려 크롭 손실 0. 조회수는 낮음(성경 지도 쇼츠는 고조회 사례를 못 찾음).",
        box=(120, 520, 470, 845),
        crop_right=36,
    ),
]


def load_cell(c):
    p = os.path.join(SRC, c["file"])
    im = Image.open(p).convert("RGB")
    if c.get("crop_right"):
        im = im.crop((0, 0, im.width - c["crop_right"], im.height))
    if c["kind"] == "16:9":
        im = im.crop((0, 0, im.width, im.height - 45))
        im = im.resize((CELL_W, IMG_H), Image.LANCZOS)
    else:
        h = IMG_H
        w = int(im.width * h / im.height)
        im = im.resize((w, h), Image.LANCZOS)
    return im


def load_zoom(c):
    p = os.path.join(SRC, c["file"])
    im = Image.open(p).convert("RGB")
    return im.crop(c["box"])


W = PAD * 2 + CELL_W * 3 + GAP * 2
HEADER = 96
FOOTER = 74
ROWS = 2
H = HEADER + ROWS * (IMG_H + LABEL_H) + GAP + FOOTER + PAD

sheet = Image.new("RGB", (W, H), (18, 18, 20))
d = ImageDraw.Draw(sheet)

d.text((PAD, 20), "지도 위 유닛(군대·함대·상인·사도) 표현 실사 레퍼런스", font=f_title, fill=(255, 255, 255))
d.text((PAD, 60), "실제 유튜브 영상 재생·정지 후 캡처 · 2026-11-22 · 조회수는 캡처 시점 · 각 칸 우하단 흰 테두리 = 유닛 확대",
       font=f_body, fill=(160, 162, 170))

for i, c in enumerate(cells):
    r, col = divmod(i, 3)
    x = PAD + col * (CELL_W + GAP)
    y = HEADER + r * (IMG_H + LABEL_H + GAP)

    d.rectangle([x, y, x + CELL_W, y + IMG_H], fill=(34, 34, 38))
    im = load_cell(c)
    if c["kind"] == "16:9":
        sheet.paste(im, (x, y))
    else:
        sheet.paste(im, (x + (CELL_W - im.width) // 2, y))
        d.text((x + 8, y + 8), "9:16", font=f_tag, fill=(255, 210, 80))

    z = load_zoom(c)
    zw = 240
    zh = int(z.height * zw / z.width)
    if zh > 168:
        zh = 168
        zw = int(z.width * zh / z.height)
    z = z.resize((zw, zh), Image.LANCZOS)
    zx, zy = x + CELL_W - zw - 10, y + IMG_H - zh - 10
    d.rectangle([zx - 3, zy - 3, zx + zw + 2, zy + zh + 2], fill=(255, 255, 255))
    sheet.paste(z, (zx, zy))

    ly = y + IMG_H + 8
    d.text((x, ly), c["tag"], font=f_tag, fill=(255, 210, 80))
    d.text((x + 74, ly), c["channel"], font=f_head, fill=(255, 255, 255))
    d.text((x, ly + 24), c["title"], font=f_body, fill=(190, 192, 200))
    body = textwrap.fill(c["tech"], width=47)
    d.multiline_text((x, ly + 46), body, font=f_small, fill=(224, 226, 232), spacing=3)

fy = HEADER + ROWS * (IMG_H + LABEL_H) + GAP + 12
d.line([PAD, fy - 8, W - PAD, fy - 8], fill=(70, 70, 78), width=1)
d.text((PAD, fy), "안 붙어 보이게 하는 공통 규칙 4개", font=f_foot, fill=(255, 210, 80))
d.text((PAD, fy + 22),
       "① 유닛과 지도가 같은 선 굵기·같은 팔레트  ② 링 또는 접지 그림자로 '얹힘'을 만들고 바닥색을 배경에 반사  "
       "③ 지도와 같은 투시(평면이면 끝까지 평면)  ④ 라벨은 지도 타이포와 같은 계열로 붙임",
       font=f_body, fill=(224, 226, 232))

sheet.save(OUT)
print(OUT, sheet.size)

for i, c in enumerate(cells, 1):
    Image.open(os.path.join(SRC, c["file"])).convert("RGB").save(f"downloads/ref_map_units_{i}.png")
print("frames copied")
