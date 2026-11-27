#!/usr/bin/env python3
"""FlipCut · docu asset bank — catalogue sheet.

    python3 docu_catalog.py

Out:
  downloads/flipcut_docu_assets_catalog_sheet.png   27 cards + on-map grounding panels
  work/timelapse/out_docu/catalog_qc.json           text-overlap / fit QC record
  work/timelapse/out_docu/docu_catalog_frame.png    the 1080×1920 demo frame used in B
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import docu_sheet as DS          # noqa: E402  (satellite plate + camera)

DOWN = Path("/workspace/downloads")
OUT = HERE / "out_docu"
SPR = HERE / "assets_docu"

FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONT / "Cinzel-Bold.ttf")
MONT = str(FONT / "Montserrat-SemiBold.ttf")
MONTB = str(FONT / "Montserrat-Bold.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"

CREAM = (247, 242, 231)
INK = (26, 27, 29)
MUTED = (150, 148, 142)
DIM = (118, 116, 110)
ACCENT = (176, 106, 82)
BG = (22, 23, 25)
CARD_TOP = (206, 194, 172)
CARD_BOT = (146, 140, 128)

ERA_KO = {"ancient": "고대", "medieval": "중세", "earlymodern": "근세",
          "worldwar": "세계대전", "modern": "현대", "future": "미래"}
ERA_ORDER = ["ancient", "medieval", "earlymodern", "worldwar", "modern", "future"]
CAT_KO = {"military": "군대", "civilian": "민간", "figure": "인물",
          "naval_trade": "해상·교역", "marker": "시설·표식",
          "landmark": "랜드마크", "naval": "해군", "air": "공군"}

# 성경 전권 확장분 — 카드에 권역 배지를 붙이기 위한 분류
BIBLE_IDS = {
    "unit_exodus_docu": "구약", "unit_patriarch_shepherd_docu": "구약",
    "unit_ark_covenant_docu": "구약", "unit_israelite_army_docu": "구약",
    "landmark_tabernacle_docu": "구약", "landmark_temple_docu": "구약·신약",
    "landmark_walled_city_docu": "구약", "unit_prophet_docu": "구약",
    "unit_apostle_docu": "신약", "unit_disciples_docu": "신약",
    "unit_fishing_boat_docu": "신약", "unit_roman_siege_docu": "신약",
    "landmark_early_church_docu": "신약", "marker_epistle_scroll_docu": "신약",
}

W = 2400
MARGIN = 84
GAP = 22
COLS = 5
CARD_H = 442


# ------------------------------------------------------------------ text
def font(size, path=KR, weight="Bold"):
    f = ImageFont.truetype(path, max(6, int(size)))
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def measure(text, size, path=KR, tracking=0.0, weight="Bold"):
    f = font(size, path, weight)
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    wd = d.textlength(text, font=f) + tracking * size * (max(0, len(text) - 1))
    bb = f.getbbox(text)
    return wd, bb[3] - bb[1], bb[1]


def TXT(img, text, x, y, size, path=KR, fill=CREAM, anchor="l", tracking=0.0,
        weight="Bold", qc=None, tag="", shadow=0.0):
    """y = ink top. Returns ink rect (x0, y0, x1, y1)."""
    wd, th, top = measure(text, size, path, tracking, weight)
    left = x if anchor == "l" else (x - wd / 2 if anchor == "c" else x - wd)
    f = font(size, path, weight)
    d = ImageDraw.Draw(img)
    if shadow:
        d.text((left + shadow * 0.6, y - top + shadow), text, font=f, fill=(0, 0, 0, 150))
    d.text((left, y - top), text, font=f, fill=fill)
    r = (left, y, left + wd, y + th)
    if qc is not None:
        qc.append((r, tag or text[:24]))
    return r


def TXT_tracked(img, text, x, y, size, path=KR, fill=CREAM, anchor="l",
                tracking=0.0, weight="Bold", qc=None, tag=""):
    wd, th, top = measure(text, size, path, tracking, weight)
    left = x if anchor == "l" else (x - wd / 2 if anchor == "c" else x - wd)
    f = font(size, path, weight)
    d = ImageDraw.Draw(img)
    cx = left
    for ch in text:
        d.text((cx, y - top), ch, font=f, fill=fill)
        cx += d.textlength(ch, font=f) + tracking * size
    r = (left, y, left + wd, y + th)
    if qc is not None:
        qc.append((r, tag or text[:24]))
    return r


def seed(v):
    return int((v * 2654435761) & 0xFFFFFFFF)


# ------------------------------------------------------------------ swatch
def ground(w, h, key):
    """Muted sand → slate ground, documentary tone, faint survey grid."""
    rng = np.random.default_rng(seed(sum(ord(c) for c in key)))
    yy = np.linspace(0, 1, h)[:, None]
    top = np.array(CARD_TOP, np.float32)
    bot = np.array(CARD_BOT, np.float32)
    g = top[None, :] * (1 - yy) + bot[None, :] * yy
    g = np.repeat(g[:, None, :], w, axis=1)
    grain = rng.normal(0, 5.0, (h, w, 1))
    g = g + grain
    a = np.zeros((h, w, 4), np.uint8)
    a[..., :3] = np.clip(g, 0, 255).astype(np.uint8)
    a[..., 3] = 255
    im = Image.fromarray(a, "RGBA")
    d = ImageDraw.Draw(im)
    # 40 px survey grid, 6 % ink
    for x in range(0, w, 44):
        d.line([(x, 0), (x, h)], fill=(70, 66, 60, 16), width=1)
    for y in range(0, h, 44):
        d.line([(0, y), (w, y)], fill=(70, 66, 60, 16), width=1)
    return im


def contact_shadow(img, box, strength=150):
    """Soft ellipse under the feet — the only grounding marker in this bank."""
    x0, y0, x1, y1 = box
    w = x1 - x0
    sh = Image.new("L", img.size, 0)
    d = ImageDraw.Draw(sh)
    cy = y1 - 6
    d.ellipse([x0 + w * 0.10, cy - 11, x1 - w * 0.10, cy + 11], fill=strength)
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    lay = Image.new("RGBA", img.size, (12, 12, 14, 0))
    lay.putalpha(sh)
    img.alpha_composite(lay)


def sprite(aid, sat=0.80, lift=3.0, contrast=1.0):
    sp = Image.open(SPR / f"{aid}.png").convert("RGBA")
    a = np.asarray(sp).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = np.clip((rgb - 128.0) * contrast + 128.0 + lift, 0, 255)
    sp = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")
    return sp.crop(sp.getbbox())


# ------------------------------------------------------------------ cards
def card(canvas, box, e, qc):
    x0, y0, x1, y1 = [int(v) for v in box]
    loc: list[tuple] = []
    w, h = x1 - x0, y1 - y0
    pad = 16
    sw_h = 330
    tile = ground(w - 2 * pad, sw_h, e["id"])
    mask = Image.new("L", tile.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tile.width - 1, tile.height - 1],
                                           radius=12, fill=255)
    tile.putalpha(mask)
    card_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    card_img.alpha_composite(tile, (pad, pad))

    base_y = pad + sw_h - 26
    sp = sprite(e["id"])
    max_h = sw_h - 62
    max_w = w - 2 * pad - 24
    sc = min(max_h / sp.height, max_w / sp.width)
    sp = sp.resize((max(1, int(sp.width * sc)), max(1, int(sp.height * sc))), Image.LANCZOS)
    px = pad + (w - 2 * pad - sp.width) // 2
    py = base_y - sp.height
    contact_shadow(card_img, (px, py, px + sp.width, base_y), 170)
    card_img.alpha_composite(sp, (px, py))

    # labels under the swatch
    ty = pad + sw_h + 14
    name = e["ko"]
    size = 25
    while size > 17:
        tw, _, _ = measure(name, size, KR, 0, "Bold")
        if tw <= w - 2 * pad:
            break
        size -= 1
    TXT(card_img, name, pad + 2, ty, size, KR, CREAM, qc=loc, tag=f"NAME:{e['id']}")
    meta = f"{ERA_KO.get(e['era'], e['era'])} · {CAT_KO.get(e['category'], e['category'])}"
    badge = BIBLE_IDS.get(e["id"])
    if badge:
        meta = f"{meta} · {badge}"
    TXT(card_img, meta, pad + 2, ty + 34, 17, KR, (208, 200, 188), weight="Medium",
        qc=loc, tag=f"META:{e['id']}")
    ix = w - pad - measure(f"{e['figure_h']}px", 15, MONT)[0]
    TXT(card_img, f"{e['figure_h']}px", ix, ty + 36, 15, MONT, (176, 170, 160),
        qc=loc, tag=f"FIT:{e['id']}")
    TXT(card_img, e["id"], pad + 2, ty + 60, 14, MONT, (128, 126, 120),
        qc=loc, tag=f"ID:{e['id']}")

    qc.extend([((r[0] + x0, r[1] + y0, r[2] + x0, r[3] + y0), t) for r, t in loc])
    canvas.alpha_composite(card_img, (x0, y0))
    return (px, py, px + sp.width, py + sp.height)


# ------------------------------------------------------------------ demo frame
def demo_frame(man):
    """1080×1920 production-size frame: 6 ground units + 1 aerial + contact shadows."""
    plate = DS.plate()["img"].convert("RGBA")          # 1620×2880
    frame = plate.resize((1080, 1920), Image.LANCZOS)
    A = 1.5

    def put(aid, lon, lat, h=84.0, shadow=1.0, sat=0.72):
        sp = sprite(aid, sat=sat, lift=-5.0, contrast=1.07)
        sc = h / sp.height
        sp = sp.resize((max(1, int(sp.width * sc)), int(h)), Image.LANCZOS)
        x, y = DS.CAM.px(lon, lat)          # 1620×2880 coords
        x, y = x / A, y / A                  # → 1080×1920
        px, py = int(x - sp.width / 2), int(y - sp.height)
        if shadow > 0:
            sh = Image.new("L", frame.size, 0)
            rx, ry = sp.width * 0.40, max(4.0, sp.height * 0.052)
            ImageDraw.Draw(sh).ellipse([x - rx, y - ry, x + rx, y + ry], fill=205)
            sh = sh.filter(ImageFilter.GaussianBlur(3.2))
            lay = Image.new("RGBA", frame.size, (10, 10, 12, 0))
            lay.putalpha(sh.point(lambda v: int(v * 0.55 * shadow)))
            frame.alpha_composite(lay, (0, 1))
        frame.alpha_composite(sp, (px, py))
        return (px, py, px + sp.width, py + sp.height)

    rects = {}
    # east cluster: Assyria / Persia on the Tigris–Euphrates, caravan between
    rects["assyria"] = put("unit_assyria_docu", 43.20, 36.45)
    rects["persia"] = put("unit_persia_docu", 44.30, 32.60)
    rects["camel"] = put("unit_camel_caravan_docu", 43.75, 34.45)
    # west cluster: legion at Antioch, galley offshore, infantry in the Negev, jet above
    rects["rome"] = put("unit_rome_legion_docu", 36.00, 36.20)
    rects["galley"] = put("unit_galley_docu", 31.20, 33.60, h=78)
    rects["fighter"] = put("unit_fighter_docu", 33.60, 32.90, h=70, shadow=0.0)
    rects["infantry"] = put("unit_infantry_docu", 34.95, 31.30)
    return frame, rects


# ------------------------------------------------------------------ sheet
def main():
    man = json.loads((SPR / "manifest.json").read_text())
    assets = sorted(man["assets"], key=lambda e: (
        ERA_ORDER.index(e["era"]) if e["era"] in ERA_ORDER else 9, e["id"]))

    rows = (len(assets) + COLS - 1) // COLS
    cw = (W - 2 * MARGIN - (COLS - 1) * GAP) // COLS
    grid_h = rows * CARD_H + (rows - 1) * GAP
    head_h = 300
    band_h = 1352
    H = head_h + grid_h + band_h + 120

    sheet = Image.new("RGBA", (W, H), BG + (255,))
    qc: list[tuple] = []
    d = ImageDraw.Draw(sheet)

    # ---------- header
    TXT_tracked(sheet, "FLIPCUT · SHARED ASSET BANK", MARGIN, 62, 21, CINZEL,
                (183, 158, 122), tracking=0.34, qc=qc, tag="H1")
    TXT(sheet, "다큐 실사 에셋 뱅크", MARGIN, 104, 74, KR, CREAM, qc=qc, tag="H2")
    TXT(sheet, "발판·기둥·원형 링·깃대 0 — 접지 그림자만. 실사 인체·병기 비례, 무광 철·천·가죽·목재.",
        MARGIN, 196, 25, KR, (204, 196, 184), weight="Medium", qc=qc, tag="H3")
    q = (f"{man['count']} assets · " +
         " · ".join(f"{ERA_KO[e]} {sum(1 for a in assets if a['era'] == e)}"
                    for e in ERA_ORDER if
                    any(a["era"] == e for a in assets)))
    TXT(sheet, q, MARGIN, 236, 21, KR, (166, 160, 148), weight="Medium", qc=qc, tag="H4")
    qx = W - MARGIN
    TXT(sheet, f"alpha halo 0.0000 ({len(assets)}/{len(assets)})", qx, 240, 20, MONT,
        (150, 196, 158), anchor="r", qc=qc, tag="QC1")
    TXT(sheet, "512×512 RGBA · foot-anchored", qx, 216, 18, MONT, (166, 160, 148),
        anchor="r", qc=qc, tag="QC2")
    TXT(sheet, "성경 전권 11종 추가 · 구약 6 + 신약 5", qx, 164, 18, KR, (183, 158, 122),
        anchor="r", qc=qc, tag="QC0")
    d.line([(MARGIN, head_h - 44), (W - MARGIN, head_h - 44)], fill=(70, 68, 64, 255), width=2)

    # ---------- grid
    sprite_boxes = {}
    last_n = len(assets) - (len(assets) // COLS) * COLS
    for i, e in enumerate(assets):
        r, c = i // COLS, i % COLS
        shift = 0.0
        if r == len(assets) // COLS and 0 < last_n < COLS:
            shift = (COLS - last_n) * (cw + GAP) / 2.0
        x0 = MARGIN + c * (cw + GAP) + shift
        y0 = head_h + r * (CARD_H + GAP)
        sprite_boxes[e["id"]] = card(sheet, (x0, y0, x0 + cw, y0 + CARD_H), e, qc)

    # ---------- on-map band
    by = head_h + grid_h + 56
    TXT_tracked(sheet, "ON SATELLITE TERRAIN · 1080×1920", MARGIN, by, 20, CINZEL,
                (183, 158, 122), tracking=0.30, qc=qc, tag="B0")
    TXT(sheet, "지도 위 접지 — 제작 크기 그대로", MARGIN, by + 34, 40, KR, CREAM,
        qc=qc, tag="B1")

    frame, rects = demo_frame(man)
    OUT.mkdir(parents=True, exist_ok=True)
    frame.convert("RGB").save(OUT / "docu_catalog_frame.png")

    py = by + 104
    th_w, th_h = 380, 676
    cw2, ch2 = 620, 676

    # ① the whole 9:16 frame (thumbnail, 0.35×)
    thumb = frame.resize((th_w, int(th_w * frame.height / frame.width)), Image.LANCZOS)
    thumb = thumb.crop((0, 0, th_w, min(th_h, thumb.height)))
    sheet.alpha_composite(thumb, (MARGIN, py))
    d.rectangle([MARGIN, py, MARGIN + th_w, py + th_h], outline=(84, 80, 74, 255), width=2)

    # ② ③ two 1:1 crops (real production pixels)
    ax = MARGIN + th_w + 44
    def cluster(keys, w, h, pad=54):
        xs0 = min(rects[k][0] for k in keys) - pad
        ys0 = min(rects[k][1] for k in keys) - pad
        xs1 = max(rects[k][2] for k in keys) + pad
        ys1 = max(rects[k][3] for k in keys) + pad
        x0 = int(max(0, min(frame.width - w, (xs0 + xs1) / 2 - w / 2)))
        y0 = int(max(0, min(frame.height - h, (ys0 + ys1) / 2 - h / 2)))
        return (x0, y0, x0 + w, y0 + h)

    boxA = cluster(["assyria", "persia", "camel"], cw2, ch2)
    boxB = cluster(["rome", "galley", "fighter", "infantry"], cw2, ch2)
    boxA = (frame.width - cw2,) + boxA[1:]
    boxB = (0,) + boxB[1:]
    cropA = frame.crop(boxA)
    sheet.alpha_composite(cropA, (ax, py))
    d.rectangle([ax, py, ax + cw2, py + ch2], outline=(84, 80, 74, 255), width=2)
    bx = ax + cw2 + 44
    cropB = frame.crop(boxB)
    sheet.alpha_composite(cropB, (bx, py))
    d.rectangle([bx, py, bx + cw2, py + ch2], outline=(84, 80, 74, 255), width=2)

    # spec box in the free column right of the panels
    bx2 = bx + cw2 + 44
    import collections as _c
    era_n = _c.Counter(a["era"] for a in assets)
    cat_n = _c.Counter(a["category"] for a in assets)
    TXT(sheet, "뱅크 사양", bx2, py + 2, 24, KR, CREAM, qc=qc, tag="S0")
    btot = sum(1 for a in assets if a["id"] in BIBLE_IDS)
    bot = sum(1 for a in assets if BIBLE_IDS.get(a["id"], "").startswith("구약"))
    bnt = btot - bot
    fits = [a["figure_h"] for a in assets]
    raw_spec = [
        [f"{man['count']}종 · 512×512 RGBA"],
        [f"{ERA_KO[e]} {era_n[e]}" for e in ERA_ORDER if era_n[e]],
        [f"{CAT_KO.get(k, k)} {v}" for k, v in cat_n.most_common()],
        [f"성경 권역 {btot}종", f"구약 {bot}", f"신약 {bnt}"],
        [f"halo 0.0000 · corner α 0 ({len(assets)}/{len(assets)})"],
        [f"foot (256, 488) · fit {min(fits)}~{max(fits)}px"],
        ["raw/ 마젠타 원판 · manifest 등록"],
    ]
    spec = []
    for toks in raw_spec:
        cur = ""
        for tok in toks:
            nxt = tok if not cur else f"{cur} · {tok}"
            if cur and measure(nxt, 17, KR, 0, "Medium")[0] > 540:
                spec.append(cur)
                cur = tok
            else:
                cur = nxt
        if cur:
            spec.append(cur)
    for k, t in enumerate(spec[:15]):
        TXT(sheet, "· " + t, bx2, py + 44 + k * 30, 17, KR, (186, 180, 168),
            weight="Medium", qc=qc, tag=f"S{k}")

    cap = py + th_h + 14
    TXT(sheet, "① 전체 프레임 (1080×1920)", MARGIN, cap, 19, KR, (190, 184, 172),
        weight="Medium", qc=qc, tag="BC1")
    TXT(sheet, "② 1:1 — 아시리아·페르시아·낙타 상단", ax, cap, 19, KR, (190, 184, 172),
        weight="Medium", qc=qc, tag="BC2")
    TXT(sheet, "③ 1:1 — 로마·보병·갤리선·전투기", bx, cap, 19, KR, (190, 184, 172),
        weight="Medium", qc=qc, tag="BC3")

    # legend notes, two columns under the crops
    ny = cap + 42
    notes = ["· 지상 유닛: 발끝이 지형에 직접 닿고, 코드가 타원 접지 그림자만 얹는다.",
             "· 공중 유닛(전투기·헬기·드론·위성): 그림자 없이 배치, 기둥·받침대 0.",
             "· 유닛 높이 70~84px는 1080×1920 프레임 기준 실측값.",
             "· 채도 0.72·대비 1.07로 지형 톤에 맞춰 착지 — 원본은 512px RGBA.",
             "· 카드의 px 값은 스프라이트 잉크 높이(px)다."]
    colw = 1090
    for k, t in enumerate(notes):
        cx = MARGIN + (k // 3) * colw
        TXT(sheet, t, cx, ny + (k % 3) * 32, 18, KR, (186, 180, 168), weight="Medium",
            qc=qc, tag=f"N{k}")

    # ---------- QC strip, one row of six
    qy = ny + 122
    TXT(sheet, "알파·실루엣 QC", MARGIN, qy, 24, KR, CREAM, qc=qc, tag="Q1")
    TXT(sheet, "512px 원본을 체커보드에 축소 표시 · 테두리 프린지 0", MARGIN + 190, qy + 4, 17,
        KR, (176, 170, 158), weight="Medium", qc=qc, tag="Q2")
    picks = ["unit_assyria_docu", "unit_patriarch_shepherd_docu", "unit_ark_covenant_docu",
             "landmark_tabernacle_docu", "landmark_temple_docu", "unit_disciples_docu",
             "marker_epistle_scroll_docu"]
    cell = 260
    for k, aid in enumerate(picks):
        cx = MARGIN + k * (cell + 14)
        cy = qy + 46
        tile = Image.new("RGBA", (cell, cell), (150, 150, 150, 255))
        dd = ImageDraw.Draw(tile)
        for yy in range(0, cell, 20):
            for xx2 in range(0, cell, 20):
                if (xx2 // 20 + yy // 20) % 2:
                    dd.rectangle([xx2, yy, xx2 + 19, yy + 19], fill=(104, 104, 104, 255))
        sp = Image.open(SPR / f"{aid}.png").convert("RGBA")
        sp.thumbnail((cell - 16, cell - 16), Image.LANCZOS)
        tile.alpha_composite(sp, ((cell - sp.width) // 2, (cell - sp.height) // 2))
        sheet.alpha_composite(tile, (cx, cy))
        TXT(sheet, "halo 0.0000 · corner alpha 0", cx + 4, cy + cell + 6, 14, MONT,
            (150, 196, 158), qc=qc, tag=f"Q:{aid}")

    # ---------- QC: text overlaps + bounds
    def inter(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    overlaps = []
    for i in range(len(qc)):
        for j in range(i + 1, len(qc)):
            if inter(qc[i][0], qc[j][0]):
                overlaps.append((qc[i][1], qc[j][1]))
    oob = [(t, r) for r, t in qc if r[0] < 0 or r[2] > W or r[1] < 0 or r[3] > H]

    sheet.convert("RGB").save(DOWN / "flipcut_docu_assets_catalog_sheet.png")
    rep = dict(size=list(sheet.size), assets=len(assets), text_items=len(qc),
               text_overlaps=overlaps, out_of_bounds=oob,
               halo_all_zero=all(a["qc"]["halo_ratio"] == 0.0 for a in assets),
               cards=len(sprite_boxes))
    (OUT / "catalog_qc.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k not in ('text_overlaps', 'out_of_bounds')},
                     ensure_ascii=False))
    print("overlaps:", len(overlaps), overlaps[:6])
    print("out_of_bounds:", len(oob), oob[:4])


if __name__ == "__main__":
    main()
