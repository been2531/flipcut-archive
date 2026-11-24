#!/usr/bin/env python3
"""FlipCut Lite (concept 2) — 3 x 2 concept sheet at native 1080 x 1920."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

STILLS = Path("/workspace/work/fb_lite/stills")
OUT = Path("/workspace/downloads/flipcut_lite_concept_sheet.png")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"
EN = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-SemiBold.ttf"
ENB = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-Bold.ttf"

CUTS = [
    ("01", "오프닝 · 유럽 전체 고정", "FRANCE fill + GERMANY · SPAIN", "20% → 100% 한 번에 그려짐 · 상단 칩 없음"),
    ("02", "스페인 국경 · 피레네 고정", "SPAIN fill + 623 km 측정선", "측정선이 펜으로 그려지며 스페인 색이 찬다"),
    ("03", "대서양 항로 · 대서양 고정", "FRANCE → FRENCH GUIANA", "빨간/크림 점선이 선을 따라 날아간다"),
    ("04", "기아나 730 km · 기아나 고정", "GUYANE FRANÇAISE · BRAZIL", "국경선 1획 + 730 km, 지명 2개만"),
    ("05", "427 vs 303 · 같은 화면", "427 km 파랑 · 303 km 골드", "같은 프레임에 두 구간이 순서대로 얹힘"),
    ("06", "엔딩 · 기아나/브라질", "FRANCE · BRAZIL · 730 km", "한 줄 완결 · 흰 번짐 0건"),
]
W, H = 1080, 1920
PAD, GUT = 40, 26
BAR = 104
TOP = 196
cols, rows = 3, 2
SHEET_W = PAD * 2 + cols * W + (cols - 1) * GUT
SHEET_H = TOP + rows * (BAR + H) + (rows - 1) * GUT + PAD

sheet = Image.new("RGB", (SHEET_W, SHEET_H), (13, 16, 20))
d = ImageDraw.Draw(sheet)
f_title = ImageFont.truetype(KR, 62)
f_sub = ImageFont.truetype(KR, 30)
f_num = ImageFont.truetype(ENB, 44)
f_name = ImageFont.truetype(KR, 40)
f_spec = ImageFont.truetype(EN, 28)
f_right = ImageFont.truetype(KR, 27)

d.text((PAD, 46), "FlipCut Lite", font=f_num, fill=(242, 230, 200))
d.text((PAD + 300, 44), "2번 컨셉 · 카메라 고정 + 지도 위 순차 드로잉", font=f_title, fill=(255, 255, 255))
d.text((PAD, 126),
       "france_brazil_border · 6컷 · 각 1080×1920 · 지명 Cinzel Bold 1종 · 자막 y 0.714H 고정 · 측정선 단일 규격(7px 코어)",
       font=f_sub, fill=(150, 158, 168))

for i, (num, title, names, note) in enumerate(CUTS):
    col, row = i % cols, i // cols
    x = PAD + col * (W + GUT)
    y = TOP + row * (BAR + H + GUT)
    d.rectangle([x, y, x + W, y + BAR - 10], fill=(20, 24, 30))
    d.text((x + 22, y + 10), num, font=f_num, fill=(226, 189, 120))
    d.text((x + 92, y + 12), title, font=f_name, fill=(250, 246, 238))
    d.text((x + 92, y + 60), note, font=f_right, fill=(150, 160, 172))
    tw = d.textlength(names, font=f_spec)
    d.text((x + W - 22 - tw, y + 16), names, font=f_spec, fill=(198, 214, 226))
    im = Image.open(STILLS / f"cut{i + 1}.png").convert("RGB")
    sheet.paste(im, (x, y + BAR))

OUT.parent.mkdir(parents=True, exist_ok=True)
sheet.save(OUT, optimize=True)
print(OUT, sheet.size, round(OUT.stat().st_size / 1e6, 2), "MB")
