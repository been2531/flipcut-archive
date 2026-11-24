#!/usr/bin/env python3
"""Contact sheet for unit_sprites.py — large 1:1 showcase + 4 in-map 9:16 cuts.

    python3 unit_sheet.py            # → downloads/flipcut_unit_silhouettes_sheet.png

Every cut is drawn on the real FlipCut Bible basemaps
(work/timelapse/out_bible plates: bible_s1_z8 / bible_s2_z7 / bible_med_z8,
NASA GIBS Blue Marble Shaded Relief + Bathymetry, public domain). Route arrows
and city labels come from bible_empires so the cuts match the film language.

Automated QC per cut:
  * sprite × sprite overlap (a marching column must not melt into one blob)
  * sprite × label / pin overlap
  * sprite inside the frame (with margin)
  * cream-keyline and ink contrast against the terrain actually under the sprite
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import bible_empires as BE
import unit_sprites as U

HERE = Path(__file__).resolve().parent
DATA = BE.HERE / "data"
DOWNLOADS = Path("/workspace/downloads")
SHEET = DOWNLOADS / "flipcut_unit_silhouettes_sheet.png"

S = BE.S
CW, CH = BE.CW, BE.CH
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"
MONT_B, MONT_SB, MONT_BLACK = BE.MONT_B, BE.MONT_SB, BE.MONT_BLACK

CREAM = U.CREAM
INK = U.INK
GOLD = (240, 191, 100)
DARK = (27, 42, 56)          # brief: dark ocean / mountain patch
DESERT = (140, 123, 91)      # brief: bright desert patch
BG = (11, 14, 19)
PANEL = (19, 24, 31)
LINE = (44, 52, 63)
MUTED = (148, 156, 168)

MED_CAM = BE.Cam(20.0, 38.6, 45.25)
EXO_CAM = BE.Cam(30.6, 36.6, 33.6)      # Egypt → Canaan
LEV_CAM = BE.Cam(33.5, 39.5, 35.5)      # Levant corridor
SYR_CAM = BE.Cam(35.6, 41.1, 37.5)      # Fertile Crescent caravan
CAMS = {"S1": BE.CAMS["S1"], "S2": BE.CAMS["S2"], "MED": MED_CAM,
        "EXO": EXO_CAM, "LEV": LEV_CAM, "SYR": SYR_CAM}

KIND_KR = {
    "army": ("ARMY", "군대 · 행군 종대"), "people": ("PEOPLE", "백성 · 이주민 · 포로"),
    "apostle_land": ("APOSTLE · LAND", "인물 · 사도 (보행)"),
    "apostle_sea": ("APOSTLE · SEA", "인물 · 사도 (항해)"),
    "merchant_land": ("MERCHANT · LAND", "상인 · 육상 대상"),
    "merchant_sea": ("MERCHANT · SEA", "상인 · 해상 화물"),
    "clash": ("EVENT · CLASH", "도착 핀 · 함락 / 전투"),
    "church": ("EVENT · CHURCH", "도착 핀 · 교회 개척"),
    "kingdom": ("EVENT · KINGDOM", "도착 핀 · 왕국 / 통치"),
}
KIND_NOTE = {
    "army": "투구 깃 + 원형 방패 + 세운 창 + 제국색 군기",
    "people": "지팡이 든 노인 · 등짐 · 머리짐 · 아이 (4+1)",
    "apostle_land": "긴 옷자락 + 목동 지팡이 + 두루마리 + 금 후광",
    "apostle_sea": "외돛 사각돛 갤리 · 5노 · 뱃머리 눈",
    "merchant_land": "짐 실은 낙타 2두 + 낙타지기",
    "merchant_sea": "넓은 선체 · 갑판 화물 · 작은 돛",
    "clash": "교차한 검 + 충격 버스트",
    "church": "성당 + 십자가 + 따뜻한 빛살",
    "kingdom": "세 봉 왕관 + 보석",
}

_FONTS: dict = {}


def font(path: str, size: int):
    key = (path, size)
    if key not in _FONTS:
        _FONTS[key] = ImageFont.truetype(path, size)
    return _FONTS[key]


# ------------------------------------------------------------------ basemap
_PLATES: dict = {}


def plate_base(name: str, cam):
    key = (name, round(cam.lon0, 3), round(cam.top_lat, 3), cam.w, cam.h)
    if key in _PLATES:
        return _PLATES[key]
    meta = json.loads((DATA / f"{name}.json").read_text())
    raw = BE.plate_crop(meta, cam)
    lm = BE.land_mask(cam)
    img = BE.grade(raw, lm).convert("RGBA")
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _name, g in BE.countries():
        for gg in getattr(g, "geoms", [g]):
            if gg.geom_type != "Polygon":
                continue
            pts = cam.ring(gg.exterior.coords)
            if len(pts) < 2:
                continue
            BE._dashed(d, [(p[0] + 1.1 * S, p[1] + 1.1 * S) for p in pts], (0, 0, 0, 46),
                       int(2.0 * S), (9, 7))
            BE._dashed(d, pts, (236, 243, 250, 62), int(1.5 * S), (9, 7))
    img.alpha_composite(lay)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for g in getattr(BE.land(), "geoms", [BE.land()]):
        if g.geom_type != "Polygon":
            continue
        pts = cam.ring(g.exterior.coords)
        if len(pts) > 1:
            d.line(pts, fill=BE.SEA_LINE + (110,), width=int(2.2 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter_blur(0.6 * S)))
    _PLATES[key] = img
    return img


def ImageFilter_blur(r):
    from PIL import ImageFilter
    return ImageFilter.GaussianBlur(r)


# ------------------------------------------------------------------ placement + QC
def _masks(tile):
    a = np.asarray(tile.getchannel("A"))
    rgb = np.asarray(tile.convert("RGB")).astype(np.int16)
    cream = (np.abs(rgb - np.array(CREAM)).max(-1) <= 16) & (a > 235)
    ink = (np.abs(rgb - np.array(INK)).max(-1) <= 16) & (a > 235)
    return a, cream, ink


def place(img, cam, kind, lon, lat, scale, phase, color, stats, tag=""):
    x, y = cam.px(lon, lat)
    tile, (ax, ay) = U.render(kind, scale, phase, color)
    px, py = int(round(x - ax)), int(round(y - ay))
    rect = (px, py, px + tile.width, py + tile.height)
    # contrast under this sprite, measured against the untouched map
    bg = np.asarray(img.crop(rect).convert("L")).astype(np.int16)
    _a, cream, ink = _masks(tile)
    dl_c = dl_i = None
    if cream.any():
        dl_c = float(240 - np.median(bg[cream]))
    if ink.any():
        dl_i = float(np.median(bg[ink]) - 22)
    img.alpha_composite(tile, (max(0, px), max(0, py)), (max(0, -px), max(0, -py)))
    bb = tile.getchannel("A").getbbox() or (0, 0, tile.width, tile.height)
    ink = (px + bb[0], py + bb[1], px + bb[2], py + bb[3])
    stats.append(dict(tag=tag or kind, kind=kind, rect=rect, ink=ink,
                      dL_cream=dl_c, dL_ink=dl_i))
    return rect


def _label_rect(cam, lon, lat, text, size, dx, dy, side):
    x, y = cam.px(lon, lat)
    tw, th, _ = BE.measure(text, size, MONT_SB, 0.14)
    if side == "right":
        x0 = (x + dx * S) / S
    elif side == "left":
        x0 = (x - dx * S) / S - tw
    else:
        x0 = x / S - tw / 2 + dx
    y0 = (y - th / 2 + dy) / S
    return (x0, y0, x0 + tw, y0 + th), x0, y0


def label(img, cam, lon, lat, text, size=21, dx=26, dy=0, side="right", stats=None, tag=""):
    """Place a city label; auto-finds a slot that stays in frame and clear of sprites."""
    alt = "left" if side == "right" else "right"
    cands = []
    for dist in (26, 92, 150):
        for ddy in (0, 46, -46, 104, -104):
            cands.append((side, dist, ddy))
            cands.append((alt, dist, ddy))
            cands.append(("center", 0, ddy if ddy else (dist + 30)))
    cands.sort(key=lambda c: abs(c[1]) + abs(c[2]))
    W, H = cam.w, cam.h
    best = None
    for k, (sd, ddx, ddy) in enumerate(cands):
        r, x0, y0 = _label_rect(cam, lon, lat, text, size, ddx, ddy, sd)
        rp = tuple(v * S for v in r)
        if rp[0] < 14 or rp[1] < 14 or rp[2] > W - 14 or rp[3] > H - 14:
            continue
        clash = False
        for st in (stats or []):
            a = rp
            b = st.get("ink") or st["rect"]
            if min(a[2], b[2]) - max(a[0], b[0]) > 2 and min(a[3], b[3]) - max(a[1], b[1]) > 2:
                clash = True
                break
        if not clash:
            best = (r, x0, y0)
            break
        if best is None:
            best = (r, x0, y0)
    if best is None:
            best = (r, x0, y0)
    if best is None:
        return None
    r, x0, y0 = best
    rect = BE.paste_text_left(img, text, x0, y0, size, MONT_SB, tracking=0.14,
                              fill=(248, 242, 228), stroke=0.9)
    rp = tuple(int(round(v * S)) for v in rect)
    if stats is not None:
        stats.append(dict(tag=tag or f"label:{text}", kind="label", rect=rp))
    return rp


def qc_cut(stats, size, name, margin=10):
    W, H = size
    probs = []
    sprites = [s for s in stats if s.get("kind") != "label"]
    labels = [s for s in stats if s.get("kind") == "label"]
    for s in stats:
        x0, y0, x1, y1 = s.get("ink") or s["rect"]
        if x0 < margin or y0 < margin or x1 > W - margin or y1 > H - margin:
            probs.append(f"{s['tag']} 프레임 밖")
    for i, a in enumerate(sprites):
        for b in sprites[i + 1:]:
            ax0, ay0, ax1, ay1 = a["ink"]
            bx0, by0, bx1, by1 = b["ink"]
            iw = min(ax1, bx1) - max(ax0, bx0)
            ih = min(ay1, by1) - max(ay0, by0)
            if iw > 4 and ih > 4:
                ov = iw * ih / min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
                if ov > 0.06:
                    probs.append(f"{a['tag']}×{b['tag']} 겹침 {ov * 100:.0f}%")
        for b in labels:
            ax0, ay0, ax1, ay1 = a["ink"]
            bx0, by0, bx1, by1 = b["rect"]
            iw = min(ax1, bx1) - max(ax0, bx0)
            ih = min(ay1, by1) - max(ay0, by0)
            if iw > 2 and ih > 2:
                probs.append(f"{a['tag']}×{b['tag']} 겹침")
    dls = [min(v for v in (s.get("dL_cream"), s.get("dL_ink")) if v is not None)
           for s in sprites if s.get("dL_cream") is not None or s.get("dL_ink") is not None]
    return dict(name=name, problems=probs, n=len(sprites),
                dL_min=round(min(dls), 1) if dls else None,
                dL_cream=round(min(s["dL_cream"] for s in sprites if s.get("dL_cream") is not None), 1)
                if any(s.get("dL_cream") is not None for s in sprites) else None,
                dL_ink=round(min(s["dL_ink"] for s in sprites if s.get("dL_ink") is not None), 1)
                if any(s.get("dL_ink") is not None for s in sprites) else None)


# ------------------------------------------------------------------ cuts
def cut_a(img, cam, st):
    """Paul's missionary voyage — the sea leg, the land missions, the arrival pins."""
    sea = [(36.16, 36.20), (35.5, 35.4), (34.4, 35.0), (33.2, 34.7), (31.7, 34.4),
           (30.2, 34.7), (28.5, 35.4), (26.5, 36.3), (24.6, 37.3), (22.93, 37.94)]
    BE.campaign(img, cam, sea, (255, 226, 168), width=7, head=26, dashed=True)
    BE.campaign(img, cam, [(22.93, 37.94), (22.0, 38.6), (21.2, 39.1), (20.6, 39.5)],
                (255, 226, 168), width=6, head=22, dashed=True)
    BE.campaign(img, cam, [(36.16, 36.20), (34.6, 36.6), (32.8, 37.3), (30.6, 37.9),
                           (28.6, 38.1), (27.34, 37.94)], (255, 226, 168), width=5, head=18,
                dashed=True)
    place(img, cam, "apostle_sea", 30.4, 34.5, 1.42, 0.55, (150, 118, 78), st, "apostle_sea")
    place(img, cam, "merchant_sea", 26.0, 33.4, 1.36, 0.4, (150, 118, 78), st, "merchant_sea")
    place(img, cam, "apostle_land", 29.0, 38.9, 1.2, 0.15, (150, 118, 78), st, "apostle_land")
    place(img, cam, "church", 36.16, 36.20, 1.2, 0.0, (150, 118, 78), st, "church@antioch")
    place(img, cam, "church", 22.93, 37.94, 1.2, 0.0, (150, 118, 78), st, "church@corinth")
    label(img, cam, 36.16, 36.20, "ANTIOCH", 21, 30, 0, stats=st)
    label(img, cam, 22.93, 37.94, "CORINTH", 21, 30, 0, stats=st)
    label(img, cam, 33.2, 34.7, "CYPRUS", 18, 20, 40, stats=st)
    # Rome leaves the frame: destination flag on the exit leg
    ex, ey = cam.px(21.15, 39.05)
    d = ImageDraw.Draw(img)
    d.line([(ex, ey), (ex, ey - 46 * S)], fill=(28, 24, 20, 255), width=int(4.4 * S))
    d.line([(ex, ey), (ex, ey - 46 * S)], fill=CREAM + (255,), width=int(2.4 * S))
    d.polygon([(ex, ey - 46 * S), (ex + 44 * S, ey - 37 * S), (ex, ey - 27 * S)],
              fill=(140, 74, 62, 255), outline=CREAM + (255,))
    r = BE.paste_text(img, "ROME", ex / S, (ey - 98 * S) / S, 20, MONT_SB,
                      tracking=0.16, fill=(255, 226, 168), stroke=0.9)
    st.append(dict(tag="label:ROME", kind="label",
                   rect=tuple(int(round(v * S)) for v in r)))


def cut_b(img, cam, st):
    """Exodus out of Egypt and the return from Babylon — two civilian columns."""
    exo = [(31.25, 29.85), (32.5, 30.4), (33.6, 30.9), (34.6, 31.3), (35.21, 31.78)]
    BE.campaign(img, cam, exo, (255, 226, 168), width=8, head=26, dashed=True)
    place(img, cam, "people", 32.6, 30.35, 1.24, 0.2, (150, 118, 78), st, "people@exodus")
    place(img, cam, "people", 34.6, 30.9, 1.14, 2.4, (150, 118, 78), st, "people@sinai")
    label(img, cam, 31.3, 29.9, "EGYPT", 20, 26, 46, stats=st)
    label(img, cam, 35.21, 31.78, "CANAAN", 20, 26, -34, stats=st)


def cut_c(img, cam, st):
    """Imperial conquest: the army column closes on Jerusalem."""
    route = [(39.2, 35.4), (38.0, 35.0), (36.9, 34.2), (36.3, 33.5), (35.9, 32.6),
             (35.21, 31.78)]
    BE.campaign(img, cam, route, (214, 158, 132), width=8, head=26)
    place(img, cam, "army", 36.75, 34.2, 1.26, 0.0, (122, 72, 62), st, "army")
    place(img, cam, "clash", 35.21, 31.78, 1.3, 0.0, (150, 118, 78), st, "clash")
    label(img, cam, 36.30, 33.51, "DAMASCUS", 19, 24, -34, stats=st)
    label(img, cam, 35.21, 31.78, "JERUSALEM", 20, 30, 46, stats=st)


def cut_d(img, cam, st):
    """Caravan trade across the Fertile Crescent."""
    route = [(35.9, 33.3), (36.30, 33.51), (37.3, 34.1), (38.27, 34.55), (39.6, 34.85),
             (40.73, 34.75), (41.6, 34.2)]
    BE.campaign(img, cam, route, (198, 148, 84), width=8, head=26)
    place(img, cam, "merchant_land", 38.9, 34.65, 1.26, 0.0, (150, 118, 78), st, "merchant_land")
    place(img, cam, "merchant_land", 40.5, 34.78, 1.02, 2.6, (150, 118, 78), st, "merchant_land@tail")
    label(img, cam, 36.30, 33.51, "DAMASCUS", 19, 26, 40, stats=st)
    label(img, cam, 38.27, 34.55, "PALMYRA", 19, 26, -34, stats=st)


CUTS = [
    ("A", "바울의 항해 — 지중해", "WIDE · MED", "apostle_sea + apostle_land + 교회 핀",
     "bible_med_z8", "MED", cut_a,
     "로마(12.5°E)는 프레임 밖 — 좌측 끝 도착 플래그. 상선은 배경 검증용"),
    ("B", "출애굽 — 백성 행렬", "S1/S2 CLOSE", "people ×2 열 (애굽 → 시내 → 가나안)",
     "bible_med_z8", "EXO", cut_b, "한 열은 시내 광야, 한 열은 가나안 진입"),
    ("C", "제국 정복 — 예루살렘 함락", "S1 CLOSE", "army 열 + clash 핀",
     "bible_s1_z8", "LEV", cut_c, "군기 색은 제국색(로마) 하나만"),
    ("D", "대상 무역로 — 비옥한 초승달", "S2 WIDE", "merchant_land 대상 행렬",
     "bible_mid_z8", "SYR", cut_d, "짐 실은 낙타 2두 + 낙타지기"),
]


# ------------------------------------------------------------------ sheet
def tw_(d, text, f):
    return d.textlength(text, font=f)


def wrap(d, text, f, maxw):
    """Greedy word wrap; Korean phrases break on spaces and · / , boundaries."""
    words, lines, cur = text.split(" "), [], ""
    for w in words:
        cand = (cur + " " + w).strip()
        if d.textlength(cand, font=f) <= maxw or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def build():
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    W = 1800
    margin = 30
    cell_w, cell_h, gap = 580, 682, 20
    grid_top = 232
    rows = 3
    cuts_top = grid_top + rows * cell_h + 2 * gap + 96
    cut_w, cut_h = 405, 720
    cut_gap = 45
    cap_top = cuts_top + cut_h + 22
    foot_top = cap_top + 136
    H = foot_top + 244

    sheet = Image.new("RGBA", (W, H), BG + (255,))
    d = ImageDraw.Draw(sheet)

    # ---- header
    f_title, f_kick, f_sub = font(KR, 54), font(KR, 32), font(KR, 24)
    d.text((margin, 40), "FlipCut · 직관 유닛 5종", font=f_title, fill=CREAM)
    x2 = margin + d.textlength("FlipCut · 직관 유닛 5종", font=f_title) + 26
    d.text((x2, 56), "실루엣 비교 시트", font=f_kick, fill=GOLD)
    d.text((margin, 116),
           "스프라이트 9종 · 100% 코드 벡터(PIL) · 크림 스티커 키라인 + 드롭섀도 · "
           "AI 이미지 생성 0 · 정지 시트 전용(MP4 렌더 없음)",
           font=f_sub, fill=MUTED)
    d.text((W - margin, 54), "work/timelapse/unit_sprites.py", font=font(MONT_SB, 21),
           fill=MUTED, anchor="ra")
    d.text((W - margin, 88), "sheet: work/timelapse/unit_sheet.py", font=font(MONT_SB, 21),
           fill=(104, 112, 124), anchor="ra")
    d.line([(margin, 172), (W - margin, 172)], fill=LINE, width=2)

    # ---- section 01
    d.text((margin, 192), "01", font=font(MONT_BLACK, 25), fill=GOLD)
    d.text((margin + 44, 190), "1:1 실루엣 쇼케이스 — 어두운 바다와 밝은 사막 위에서 동시에",
           font=font(KR, 25), fill=CREAM)
    d.text((W - margin, 194), "위 = 확대 · 아래 = 폰 1× 실크기", font=font(KR, 19),
           fill=MUTED, anchor="ra")

    for i, kind in enumerate(U.KINDS):
        cx = margin + (i % 3) * (cell_w + gap)
        cy = grid_top + (i // 3) * (cell_h + gap)
        cell = Image.new("RGBA", (cell_w, cell_h), PANEL + (255,))
        cd = ImageDraw.Draw(cell)
        cd.rectangle([0, 0, cell_w - 1, cell_h - 1], outline=LINE, width=1)
        key, kr = KIND_KR[kind]
        cd.text((16, 10), key, font=font(MONT_B, 21), fill=GOLD)
        cd.text((16, 36), kr, font=font(KR, 22), fill=CREAM)
        cd.text((cell_w - 16, 18), KIND_NOTE[kind], font=font(KR, 15), fill=MUTED, anchor="ra")
        px0, py0, pw, ph = 16, 74, cell_w - 32, 396
        cd.rectangle([px0, py0, px0 + pw // 2, py0 + ph], fill=DARK + (255,))
        cd.rectangle([px0 + pw // 2, py0, px0 + pw, py0 + ph], fill=DESERT + (255,))
        tw_, th_ = U.size(kind, 1.0)[0], U.size(kind, 1.0)[1]
        sc_big = min(2.4, (pw - 40) / tw_, (ph - 30) / th_)
        cup = Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
        U.draw(cup, kind, px0 + pw // 2, py0 + ph - 14, sc_big, 0.55, (150, 112, 74))
        cell.alpha_composite(cup)
        cd.text((px0 + 8, py0 + 8), "OCEAN #1B2A38", font=font(MONT_SB, 14), fill=(206, 218, 232))
        cd.text((px0 + pw - 8, py0 + 8), "DESERT #8C7B5B", font=font(MONT_SB, 14),
                fill=(250, 244, 231), anchor="ra")
        # phone-scale strip — the same sprite at true 1080-frame size
        cd.text((16, py0 + ph + 12), "폰 1×", font=font(KR, 16), fill=MUTED)
        cd.text((70, py0 + ph + 14), "실제 1080 프레임에서의 크기 그대로", font=font(KR, 14),
                fill=(112, 120, 132))
        sw = (pw - 8) // 2
        sy0 = py0 + ph + 40
        for j, col in enumerate((DARK, DESERT)):
            sx = px0 + j * (sw + 8)
            cd.rectangle([sx, sy0, sx + sw, sy0 + 152], fill=col + (255,))
            small = Image.new("RGBA", (cell_w, cell_h), (0, 0, 0, 0))
            U.draw(small, kind, sx + sw // 2, sy0 + 140, 1.0, 0.4, (150, 112, 74))
            cell.alpha_composite(small)
        sheet.alpha_composite(cell, (cx, cy))

    # ---- section 02
    d.text((margin, cuts_top - 74), "02", font=font(MONT_BLACK, 25), fill=GOLD)
    d.text((margin + 44, cuts_top - 76), "인-맵 9:16 프리뷰 컷 — 실제 바이블 베이스맵 위",
           font=font(KR, 25), fill=CREAM)
    d.text((W - margin, cuts_top - 70), "NASA GIBS Blue Marble 공개영역 플레이트",
           font=font(KR, 19), fill=MUTED, anchor="ra")

    qcs = []
    for i, (letter, title, stage, units, plate, cam_key, build_cut, note) in enumerate(CUTS):
        cam = CAMS[cam_key]
        base = plate_base(plate, cam)
        img = base.copy()
        st: list = []
        build_cut(img, cam, st)
        qc = qc_cut(st, (img.width, img.height), letter)
        qcs.append(qc)
        img.resize((cut_w, cut_h), Image.LANCZOS).convert("RGB").save(
            HERE / f"out_bible/cut_{letter}.png")
        small = img.resize((cut_w, cut_h), Image.LANCZOS)
        x = margin + i * (cut_w + cut_gap)
        sheet.alpha_composite(small, (x, cuts_top))
        d.rectangle([x, cuts_top, x + cut_w - 1, cuts_top + cut_h - 1], outline=(74, 84, 98), width=1)
        d.rectangle([x + 12, cuts_top + 12, x + 44, cuts_top + 44], fill=(12, 14, 18, 255))
        d.text((x + 28, cuts_top + 18), letter, font=font(MONT_BLACK, 23), fill=GOLD, anchor="ma")
        cy = cap_top
        d.text((x, cy), title, font=font(KR, 20), fill=CREAM)
        f_s = font(KR, 15)
        lines = wrap(d, f"{stage} · {units}", f_s, cut_w - 8)
        for j, ln in enumerate(lines[:2]):
            d.text((x, cy + 30 + j * 19), ln, font=f_s, fill=MUTED)
        yq = cy + 30 + 19 * min(2, len(lines)) + 4
        ok = "겹침 0 · 프레임 내 ✓" if not qc["problems"] else f"⚠ {len(qc['problems'])}건"
        d.text((x, yq), f"{ok} · 최소 ΔL {qc['dL_min']}", font=font(KR, 15),
               fill=(132, 200, 150) if not qc["problems"] else (226, 130, 110))
        f_n = font(KR, 14)
        for j, ln in enumerate(wrap(d, note, f_n, cut_w - 8)[:2]):
            d.text((x, yq + 21 + j * 17), ln, font=f_n, fill=(118, 126, 138))

    # ---- footer
    d.line([(margin, foot_top), (W - margin, foot_top)], fill=LINE, width=2)
    d.text((margin, foot_top + 16), "규칙", font=font(KR, 22), fill=GOLD)
    rules = [
        "실루엣 = 단일 잉크 #11141A · 키라인 = 크림 #FBF4E7 (높이의 5.2%) · 그림자 = 오프셋 5.5% / 블러 3%",
        "색은 계열당 하나 — 군대: 제국색 방패·군기 / 백성·상인: 오커 짐 / 사도: 금 후광 / 핀: 금·크림",
        "모션 훅은 해석식: phase → 보행 바운스, 선박 힐 ±2~3.5°. 프레임마다 다시 그려도 픽셀 동일",
        "좌표는 전부 코드에 고정(랜덤 없음) — 같은 입력이면 같은 결과. AI 이미지 생성 없음",
    ]
    for i, t in enumerate(rules):
        d.text((margin + 66, foot_top + 20 + i * 28), "· " + t, font=font(KR, 17), fill=(196, 202, 212))

    qx = W - margin - 520
    d.text((qx, foot_top + 16), "자동 QC (컷별)", font=font(KR, 22), fill=GOLD)
    for i, qc in enumerate(qcs):
        txt_ = (f"{qc['name']} · 스프라이트 {qc['n']} · 겹침 {len(qc['problems'])}건 · "
                f"ΔL 크림 {qc['dL_cream']} / 잉크 {qc['dL_ink']}")
        d.text((qx, foot_top + 52 + i * 28), txt_, font=font(KR, 16),
               fill=(132, 200, 150) if not qc["problems"] else (226, 130, 110))
    d.text((qx, foot_top + 172),
           "ΔL = 스프라이트 아래 지형 밝기 대비(0~255). 40 이상이면 폰 화면에서 분리된다.",
           font=font(KR, 14), fill=(118, 126, 138))

    out = sheet.convert("RGB")
    out.save(SHEET)
    print("sheet:", SHEET, out.size)
    for qc in qcs:
        print(" ", qc)
    return qcs


if __name__ == "__main__":
    build()
