#!/usr/bin/env python3
"""Compose the Civilization-style 4-cut concept sheet.

  python3 civ_sheet_build.py      # → downloads/flipcut_civ_style_sheet.png
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import civ_sheet as C            # noqa: E402
import unit_styles as ST         # noqa: E402

S = C.S
OUT = C.OUT
DOWN = C.DOWNLOADS
SHEET = DOWN / "flipcut_civ_style_sheet.png"

FONT = C.FONT
CINZEL = C.CINZEL
MONT_B = str(FONT / "Montserrat-Bold.ttf")
MONT_SB = str(FONT / "Montserrat-SemiBold.ttf")
KR = Path("/workspace/.local/share/fonts/NotoSansKR.ttf")

BG = (11, 14, 19)
PANEL = (17, 21, 28)
LINE = (44, 52, 64)
CREAM = (246, 239, 224)
GOLD = (232, 190, 124)
MUTED = (150, 158, 170)
WHITE = (250, 250, 250)

_F = {}


def font(path, size):
    k = (str(path), int(size))
    if k not in _F:
        _F[k] = ImageFont.truetype(str(path), int(size))
    return _F[k]


def text(d, xy, s, f, fill, anchor="la", tracking=0.0):
    """Letter-spaced text helper (PIL has no tracking)."""
    if tracking <= 0:
        d.text(xy, s, font=f, fill=fill, anchor=anchor)
        return
    sp = tracking * f.size
    w = sum(d.textlength(ch, font=f) for ch in s) + sp * max(0, len(s) - 1)
    x, y = xy
    if anchor[0] == "m":
        x -= w / 2
    elif anchor[0] == "r":
        x -= w
    for ch in s:
        d.text((x, y), ch, font=f, fill=fill, anchor="l" + anchor[1])
        x += d.textlength(ch, font=f) + sp


def dims(s, f, tracking=0.0):
    d = ImageDraw.Draw(Image.new("L", (4, 4)))
    w = sum(d.textlength(ch, font=f) for ch in s) + tracking * f.size * max(0, len(s) - 1)
    bb = f.getbbox(s)
    return w, bb[3] - bb[1]


# ------------------------------------------------------------------ crops
def crop(img, x0, y0, w, h):
    return img.crop((x0, y0, x0 + w, y0 + h))


def detail_border():
    """1:1 crop of the JERUSALEM banner, the battle marker and the lapis border."""
    im = Image.open(OUT / "civ_cut2.png").convert("RGB")
    return crop(im, 170, 1330, 680, 680)


def detail_army():
    im = Image.open(OUT / "civ_cut1.png").convert("RGB")
    return crop(im, 740, 700, 680, 680)


def detail_people():
    im = Image.open(OUT / "civ_cut3.png").convert("RGB")
    return crop(im, 980, 1040, 680, 680)


def kit_panel():
    """Unit kit: five grounded miniatures on the real plate, with Civ labels."""
    W0 = 1620
    base = C.base_plate("W")["img"].convert("RGB")
    bg = base.crop((0, 1100, W0, 1100 + W0)).copy()
    ov = Image.new("RGBA", (W0, W0), (6, 8, 12, 78))
    bg = Image.alpha_composite(bg.convert("RGBA"), ov)
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 0, W0 - 1, W0 - 1], outline=(196, 160, 104, 210), width=6)
    d.rectangle([10, 10, W0 - 11, W0 - 11], outline=(196, 160, 104, 80), width=2)
    slots = [
        ("apostle_sea", 330, 470, 0.50, (232, 194, 126), (150, 116, 66), (74, 54, 28), "GALLEY"),
        ("army", 810, 470, 0.46, (176, 212, 240), (86, 104, 124), (46, 60, 76), "ARMY"),
        ("people", 1265, 470, 0.46, (222, 168, 96), (158, 112, 62), (86, 54, 26), "PEOPLE"),
        ("apostle_land", 480, 1195, 0.54, (232, 194, 126), (150, 116, 66), (74, 54, 28), "APOSTLE"),
        ("merchant_land", 1120, 1195, 0.46, (226, 172, 98), (152, 108, 60), (82, 52, 26), "MERCHANT"),
    ]
    for kind, x, y, sc, accent, wash, deep, label in slots:
        tile, (ax, ay) = ST.render(kind, "engraving", sc * S * 2, 0.0, accent)
        if kind == "apostle_sea":
            sh = Image.new("L", (W0, W0), 0)
            ImageDraw.Draw(sh).ellipse([x - 190, y - 30, x + 190, y + 60], fill=90)
            sh = sh.filter(ImageFilter.GaussianBlur(14))
            bg.alpha_composite(Image.merge("RGBA", (
                Image.new("L", (W0, W0), 8), Image.new("L", (W0, W0), 12),
                Image.new("L", (W0, W0), 18), sh)))
            foam = Image.new("RGBA", (W0, W0), (0, 0, 0, 0))
            ImageDraw.Draw(foam).ellipse([x - 150, y - 2, x + 210, y + 34],
                                         fill=(228, 242, 242, 70))
            bg.alpha_composite(foam.filter(ImageFilter.GaussianBlur(9)))
        else:
            rx = max(70, min(120, tile.width * 0.30))
            C._ring(bg, x, y, rx, rx * 0.31, accent, deep, wash)
        bg.alpha_composite(tile, (int(x - ax), int(y - ay)))
        f = font(CINZEL, 40)
        text(d, (x, y + 56), label, f, (248, 239, 219), anchor="ma", tracking=0.24)
    return bg.convert("RGB").resize((680, 680), Image.LANCZOS)


# ------------------------------------------------------------------ sheet
def build():
    cuts = []
    for c in C.CUTS:
        img, info = C.cut(c)
        (OUT / f"civ_cut{c['tag']}.json").write_text(json.dumps(info, indent=1))
        cuts.append(crop(img.convert("RGB").resize((680, 1209), Image.LANCZOS), 0, 0, 680, 1209))

    details = [detail_border(), detail_army(), detail_people(), kit_panel()]

    MW, MH = 2960, 2530
    MARGIN = 72
    CW_, CH_ = 680, 1209
    GAP = 32
    sheet = Image.new("RGB", (MW, MH), BG)
    d = ImageDraw.Draw(sheet)
    sheet.paste(PANEL, (0, 0, MW, 176))
    d.line([(0, 176), (MW, 176)], fill=LINE, width=2)

    # header
    text(d, (MARGIN, 38), "FLIPCUT · 문명(Civ) 스타일 4컷 인맵 시안", font(KR, 46), CREAM)
    text(d, (MARGIN, 102),
         "영토 워시 · 발광 국경 리본 · 시티 배너 · 팩션 링 미니어처 — 하나의 전략 테이블톱 언어",
         font(KR, 25), MUTED)
    # faction chips
    chips = [("SLATE", (152, 194, 232), "ASSYRIA"), ("LAPIS", (126, 170, 248), "BABYLON"),
             ("TYRIAN", (152, 74, 120), "PERSIA"), ("WINE", (206, 132, 108), "ROME")]
    x = MW - MARGIN - 700
    for nm, col, emp in chips:
        d.rounded_rectangle([x, 52, x + 26, 78], radius=5, fill=col)
        text(d, (x + 36, 50), nm, font(CINZEL, 20), CREAM, tracking=0.12)
        text(d, (x + 36, 74), emp, font(CINZEL, 15), MUTED, tracking=0.14)
        x += 172

    # cuts
    for i, (c, im) in enumerate(zip(C.CUTS, cuts)):
        x = MARGIN + i * (CW_ + GAP)
        y = 210
        text(d, (x, y), f"CUT {c['tag']}", font(CINZEL, 26), GOLD, tracking=0.16)
        text(d, (x + 110, y), c["name"], font(CINZEL, 26), CREAM, tracking=0.10)
        tw, _ = dims(c["year"], font(CINZEL, 26), 0.14)
        text(d, (x + CW_ - tw, y), c["year"], font(CINZEL, 26), GOLD, tracking=0.14)
        frame = [x - 1, y + 40, x + CW_ + 1, y + 40 + CH_ + 1]
        d.rectangle(frame, outline=LINE, width=2)
        sheet.paste(im, (x, y + 41))
        ny = y + 41 + CH_ + 14
        # wrap note (Korean) at ~ 44 chars per line
        fk = font(KR, 22)
        words = c["note"].split(" ")
        line, lines = "", []
        for w in words:
            test = (line + " " + w).strip()
            if d.textlength(test, font=fk) > CW_ - 4:
                lines.append(line)
                line = w
            else:
                line = test
        lines.append(line)
        for k, ln in enumerate(lines[:3]):
            text(d, (x, ny + k * 30), ln, fk, MUTED)

    # detail row
    dy = 1655
    text(d, (MARGIN, dy), "1:1 DETAIL — 배너 · 국경 리본 · 팩션 링 미니어처", font(KR, 32), CREAM)
    text(d, (MW - MARGIN - 470, dy + 6), "1620×2880 렌더 원본 크롭", font(KR, 22), MUTED)
    dy += 52
    labels = [
        ("① 시티 배너 + 발광 국경", "★ JERUSALEM — 사암 위에서도 즉시 읽히는 배너 · 전투 표식 · 라피스 국경"),
        ("② 팩션 링 위의 미니어처", "아시리아 군단 — 경사 팩션 링 · 접지 그림자 · 제국 깃발, 지도에 '세워진' 유닛"),
        ("③ 귀환민 (PEOPLE)", "바빌론 → 예루살렘 — 오커 링 위 지팡이·보따리 행렬, 황금 이동 경로"),
        ("④ UNIT KIT — 5종", "ARMY · PEOPLE · APOSTLE · GALLEY · MERCHANT — 같은 조명·같은 링 문법"),
    ]
    for i, (dl, im) in enumerate(zip(labels, details)):
        x = MARGIN + i * (CW_ + GAP)
        d.rectangle([x - 1, dy, x + CW_ + 1, dy + 681], outline=LINE, width=2)
        sheet.paste(im, (x, dy + 1))
        text(d, (x, dy + 694), dl[0], font(KR, 24), GOLD)
        fcap = font(KR, 19)
        line, lines = "", []
        for w in dl[1].split(" "):
            test = (line + " " + w).strip()
            if d.textlength(test, font=fcap) > CW_ - 4:
                lines.append(line)
                line = w
            else:
                line = test
        lines.append(line)
        for k, ln in enumerate(lines[:2]):
            text(d, (x, dy + 727 + k * 25), ln, fcap, MUTED)

    # footer
    fy = 2472
    d.line([(MARGIN, fy), (MW - MARGIN, fy)], fill=LINE, width=2)
    text(d, (MARGIN, fy + 14),
         "BASEMAP NASA Blue Marble Shaded Relief + Bathymetry (PD) · BORDERS Cliopatria / Seshat Global History Databank v0.21 (CC BY 4.0) · COAST/RIVERS Natural Earth 10m (PD)",
         font(KR, 17), MUTED)
    txt = "FLIPCUT · CIV STYLE STUDY · 2026-11-22"
    tw_, _ = dims(txt, font(CINZEL, 17), 0.12)
    text(d, (MW - MARGIN - tw_, fy + 14), txt, font(CINZEL, 17), GOLD, tracking=0.12)

    sheet.save(SHEET)
    print(SHEET, sheet.size)
    return SHEET


if __name__ == "__main__":
    build()
