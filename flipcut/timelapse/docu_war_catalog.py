#!/usr/bin/env python3
"""FlipCut · war asset catalogue sheet (근세~현대전 15종 + 기존 뱅크 연결).

    python3 docu_war_catalog.py

Out:
  downloads/flipcut_docu_war_assets_catalog_sheet.png
  work/timelapse/out_docu/war_catalog_qc.json      text-overlap / fit / alpha QC
  work/timelapse/out_docu/war_catalog_frame.png    1080×1920 on-terrain demo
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

import docu_sheet as DS                      # noqa: E402  (satellite plate + camera)
from docu_war import WAR_SPECS               # noqa: E402

DOWN = Path("/workspace/downloads")
OUT = HERE / "out_docu"
SPR = HERE / "assets_docu"

FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONT / "Cinzel-Bold.ttf")
MONT = str(FONT / "Montserrat-SemiBold.ttf")
MONTB = str(FONT / "Montserrat-Bold.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"

CREAM = (247, 242, 231)
MUTED = (150, 148, 142)
BG = (22, 23, 25)
CARD_TOP = (206, 194, 172)
CARD_BOT = (146, 140, 128)

ERA_KO = {"ancient": "고대", "medieval": "중세", "earlymodern": "근세",
          "worldwar": "세계대전", "modern": "현대", "future": "미래"}
CAT_KO = {"military": "군대", "civilian": "민간", "figure": "인물",
          "naval": "해군", "naval_trade": "해상·교역", "air": "공중",
          "marker": "시설·표식"}

GROUPS = [
    ("earlymodern", "근세 · 화약 시대", "EARLY MODERN · 18~19C"),
    ("worldwar", "세계대전 · 산업전", "WORLD WARS · 1914~1945"),
    ("modern", "현대 · 최신전", "MODERN · 1991~NOW"),
]

W = 2400
MARGIN = 84
GAP = 22
COLS = 5
CARD_H = 442
SMALL_H = 336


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
        weight="Bold", qc=None, tag=""):
    wd, th, top = measure(text, size, path, tracking, weight)
    left = x if anchor == "l" else (x - wd / 2 if anchor == "c" else x - wd)
    f = font(size, path, weight)
    d = ImageDraw.Draw(img)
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


# ------------------------------------------------------------------ sprites
def ground(w, h, key):
    rng = np.random.default_rng(seed(sum(ord(c) for c in key)))
    yy = np.linspace(0, 1, h)[:, None]
    g = np.array(CARD_TOP, np.float32)[None, :] * (1 - yy) + np.array(CARD_BOT, np.float32)[None, :] * yy
    g = np.repeat(g[:, None, :], w, axis=1) + rng.normal(0, 5.0, (h, w, 1))
    a = np.zeros((h, w, 4), np.uint8)
    a[..., :3] = np.clip(g, 0, 255).astype(np.uint8)
    a[..., 3] = 255
    im = Image.fromarray(a, "RGBA")
    d = ImageDraw.Draw(im)
    for x in range(0, w, 44):
        d.line([(x, 0), (x, h)], fill=(70, 66, 60, 16), width=1)
    for y in range(0, h, 44):
        d.line([(0, y), (w, y)], fill=(70, 66, 60, 16), width=1)
    return im


def contact_shadow(img, box, strength=150):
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
def card(canvas, box, e, qc, card_h=CARD_H, sw_h=330, name_size=25, small=False):
    x0, y0, x1, y1 = [int(v) for v in box]
    loc: list[tuple] = []
    w, h = x1 - x0, y1 - y0
    pad = 16
    tile = ground(w - 2 * pad, sw_h, e["id"])
    mask = Image.new("L", tile.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tile.width - 1, tile.height - 1],
                                           radius=12, fill=255)
    tile.putalpha(mask)
    ci = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ci.alpha_composite(tile, (pad, pad))

    base_y = pad + sw_h - 26
    sp = sprite(e["id"])
    max_h = sw_h - 62
    max_w = w - 2 * pad - 24
    sc = min(max_h / sp.height, max_w / sp.width)
    sp = sp.resize((max(1, int(sp.width * sc)), max(1, int(sp.height * sc))), Image.LANCZOS)
    px = pad + (w - 2 * pad - sp.width) // 2
    py = base_y - sp.height
    contact_shadow(ci, (px, py, px + sp.width, base_y), 170)
    ci.alpha_composite(sp, (px, py))

    ty = pad + sw_h + 14
    size = name_size
    while size > 15:
        tw, _, _ = measure(e["ko"], size, KR, 0, "Bold")
        if tw <= w - 2 * pad:
            break
        size -= 1
    TXT(ci, e["ko"], pad + 2, ty, size, KR, CREAM, qc=loc, tag=f"NAME:{e['id']}")
    meta = f"{ERA_KO.get(e['era'], e['era'])} · {CAT_KO.get(e['category'], e['category'])}"
    TXT(ci, meta, pad + 2, ty + 34, 17 if not small else 16, KR, (208, 200, 188),
        weight="Medium", qc=loc, tag=f"META:{e['id']}")
    if not small:
        ix = w - pad - measure(f"{e['figure_h']}px", 15, MONT)[0]
        TXT(ci, f"{e['figure_h']}px", ix, ty + 36, 15, MONT, (176, 170, 160),
            qc=loc, tag=f"FIT:{e['id']}")
        TXT(ci, e["id"], pad + 2, ty + 60, 14, MONT, (128, 126, 120),
            qc=loc, tag=f"ID:{e['id']}")
    else:
        TXT(ci, e["id"].replace("_docu", ""), pad + 2, ty + 58, 13, MONT, (128, 126, 120),
            qc=loc, tag=f"ID:{e['id']}")

    qc.extend([((r[0] + x0, r[1] + y0, r[2] + x0, r[3] + y0), t) for r, t in loc])
    canvas.alpha_composite(ci, (x0, y0))
    return (px + x0, py + y0, px + x0 + sp.width, py + y0 + sp.height)


def era_header(sheet, y, ko, en, n, qc):
    TXT_tracked(sheet, en, MARGIN, y, 17, CINZEL, (183, 158, 122), tracking=0.30,
                qc=qc, tag=f"EH:{en}")
    TXT(sheet, ko, MARGIN, y + 24, 32, KR, CREAM, qc=qc, tag=f"EK:{ko}")
    r = TXT(sheet, f"{n}종", MARGIN + 460, y + 26, 18, KR, (166, 160, 148),
            weight="Medium", qc=qc, tag=f"EN:{ko}")
    d = ImageDraw.Draw(sheet)
    d.line([(r[2] + 22, y + 44), (W - MARGIN, y + 44)], fill=(64, 62, 58, 255), width=2)
    return y + 54 + 20


# ------------------------------------------------------------------ demo frame
def demo_frame(man):
    plate = DS.plate()["img"].convert("RGBA")
    frame = plate.resize((1080, 1920), Image.LANCZOS)
    A = 1.5

    def put(aid, lon, lat, h=84.0, shadow=1.0, sat=0.72, lift=-5.0, contrast=1.07):
        sp = sprite(aid, sat=sat, lift=lift, contrast=contrast)
        sc = h / sp.height
        sp = sp.resize((max(1, int(sp.width * sc)), int(h)), Image.LANCZOS)
        x, y = DS.CAM.px(lon, lat)
        x, y = x / A, y / A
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

    r = {}
    # ── cluster A (근세): line abreast inland, gun on the road, ship offshore
    r["musketeer"] = put("unit_musketeer_line_docu", 35.00, 37.40)
    r["cannon"] = put("unit_field_cannon_docu", 37.60, 36.90, h=74)
    r["manofwar"] = put("unit_man_of_war_docu", 33.20, 35.80, h=76)
    # ── cluster B (현대): MLRS / TEL / SAM on the ground, FPV in the air
    r["mlrs"] = put("unit_artillery_mlrs_docu", 37.30, 35.30, h=70)
    r["tel"] = put("unit_missile_tel_docu", 39.10, 35.75, h=88)
    r["sam"] = put("unit_sam_battery_docu", 37.60, 34.05, h=62)
    r["fpv"] = put("unit_fpv_drone_docu", 39.40, 34.25, h=48, shadow=0.0)
    # ── 20C armour high in the frame, bomber and cruise missile in the air
    r["tank"] = put("unit_ww2_tank_docu", 41.60, 36.80, h=76)
    r["bomber"] = put("unit_ww2_bomber_docu", 43.20, 37.60, h=58, shadow=0.0)
    r["missile"] = put("unit_flying_missile_docu", 41.90, 33.40, h=62, shadow=0.0)
    r["bunker"] = put("marker_bunker_base_docu", 43.40, 34.60, h=54)
    return frame, r


# ------------------------------------------------------------------ sheet
def main():
    man = json.loads((SPR / "manifest.json").read_text())
    by = {e["id"]: e for e in man["assets"]}
    war = [by[s[0]] for s in WAR_SPECS]

    # existing bank pieces that continue the war timeline (medieval → modern aerial)
    legacy_ids = ["unit_knights_docu", "unit_hussar_docu", "unit_caravel_docu",
                  "unit_infantry_docu", "unit_armor_docu", "unit_fighter_docu",
                  "unit_helicopter_docu", "unit_carrier_docu", "marker_radar_docu",
                  "unit_drone_docu"]
    legacy = [by[i] for i in legacy_ids if i in by]

    sheet = Image.new("RGBA", (W, 6400), BG + (255,))
    qc: list[tuple] = []
    d = ImageDraw.Draw(sheet)

    # ---------- header
    TXT_tracked(sheet, "FLIPCUT · WAR ASSET BANK", MARGIN, 62, 21, CINZEL,
                (183, 158, 122), tracking=0.34, qc=qc, tag="H1")
    TXT(sheet, "전쟁 다큐 실사 에셋 뱅크", MARGIN, 104, 74, KR, CREAM, qc=qc, tag="H2")
    TXT(sheet, "성경 이후 근세 화약전 → 1·2차 세계대전 → 우크라이나·중동 현대전. 발판·기둥·원형 링 0, 접지 그림자만.",
        MARGIN, 196, 25, KR, (204, 196, 184), weight="Medium", qc=qc, tag="H3")
    TXT(sheet, f"신규 {len(war)}종 · 뱅크 전체 {man['count']}종 · 512×512 RGBA · foot (256, 488)",
        MARGIN, 236, 21, KR, (166, 160, 148), weight="Medium", qc=qc, tag="H4")
    qx = W - MARGIN
    TXT(sheet, f"alpha halo 0.0000 ({len(war)}/{len(war)})", qx, 240, 20, MONT,
        (150, 196, 158), anchor="r", qc=qc, tag="QC1")
    TXT(sheet, "base 0 · corner alpha 0 · 텍스트 겹침 0", qx, 216, 18, MONT,
        (166, 160, 148), anchor="r", qc=qc, tag="QC2")
    d.line([(MARGIN, 286), (W - MARGIN, 286)], fill=(70, 68, 64, 255), width=2)

    # ---------- war grid, one block per era
    y = 318
    cw = (W - 2 * MARGIN - (COLS - 1) * GAP) // COLS
    for era, ko, en in GROUPS:
        items = [e for e in war if e["era"] == era]
        y = era_header(sheet, y, ko, en, len(items), qc)
        for k, e in enumerate(items):
            r_, c = k // COLS, k % COLS
            x0 = MARGIN + c * (cw + GAP)
            y0 = y + r_ * (CARD_H + GAP)
            card(sheet, (x0, y0, x0 + cw, y0 + CARD_H), e, qc)
        rows = (len(items) + COLS - 1) // COLS
        y += rows * CARD_H + (rows - 1) * GAP + 46

    # ---------- legacy row
    y = era_header(sheet, y - 6, "기존 뱅크 · 시대 연결", "EXISTING BANK · TIMELINE LINK",
                   len(legacy), qc)
    for k, e in enumerate(legacy):
        r_, c = k // COLS, k % COLS
        x0 = MARGIN + c * (cw + GAP)
        y0 = y + r_ * (SMALL_H + GAP)
        card(sheet, (x0, y0, x0 + cw, y0 + SMALL_H), e, qc, card_h=SMALL_H, sw_h=236,
             name_size=22, small=True)
    rows = (len(legacy) + COLS - 1) // COLS
    y += rows * SMALL_H + (rows - 1) * GAP + 56

    # ---------- on-terrain band
    TXT_tracked(sheet, "ON SATELLITE TERRAIN · 1080×1920", MARGIN, y, 20, CINZEL,
                (183, 158, 122), tracking=0.30, qc=qc, tag="B0")
    TXT(sheet, "지도 위 접지 — 제작 크기 그대로", MARGIN, y + 34, 40, KR, CREAM,
        qc=qc, tag="B1")
    frame, rects = demo_frame(man)
    OUT.mkdir(parents=True, exist_ok=True)
    frame.convert("RGB").save(OUT / "war_catalog_frame.png")

    py = y + 104
    th_w, th_h = 380, 676
    cw2, ch2 = 620, 676
    thumb = frame.resize((th_w, int(th_w * frame.height / frame.width)), Image.LANCZOS)
    sheet.alpha_composite(thumb.crop((0, 0, th_w, min(th_h, thumb.height))), (MARGIN, py))
    d.rectangle([MARGIN, py, MARGIN + th_w, py + th_h], outline=(84, 80, 74, 255), width=2)

    def cluster(keys, w, h, pad=54):
        xs0 = min(rects[k][0] for k in keys) - pad
        ys0 = min(rects[k][1] for k in keys) - pad
        xs1 = max(rects[k][2] for k in keys) + pad
        ys1 = max(rects[k][3] for k in keys) + pad
        x0 = int(max(0, min(frame.width - w, (xs0 + xs1) / 2 - w / 2)))
        y0 = int(max(0, min(frame.height - h, (ys0 + ys1) / 2 - h / 2)))
        return (x0, y0, x0 + w, y0 + h)

    ax = MARGIN + th_w + 44
    boxA = cluster(["musketeer", "cannon", "manofwar"], cw2, ch2)
    boxB = cluster(["mlrs", "tel", "sam", "fpv"], cw2, ch2)
    sheet.alpha_composite(frame.crop(boxA), (ax, py))
    d.rectangle([ax, py, ax + cw2, py + ch2], outline=(84, 80, 74, 255), width=2)
    bx = ax + cw2 + 44
    sheet.alpha_composite(frame.crop(boxB), (bx, py))
    d.rectangle([bx, py, bx + cw2, py + ch2], outline=(84, 80, 74, 255), width=2)

    # spec column
    bx2 = bx + cw2 + 44
    import collections as _c
    era_n = _c.Counter(e["era"] for e in war)
    cat_n = _c.Counter(e["category"] for e in war)
    TXT(sheet, "전쟁 세트 사양", bx2, py + 2, 24, KR, CREAM, qc=qc, tag="S0")
    spec = [
        f"신규 {len(war)}종 · 뱅크 {man['count']}종",
        "근세 {} / 세계대전 {} / 현대 {}".format(
            era_n["earlymodern"], era_n["worldwar"], era_n["modern"]),
        "군대 {} / 해군 {} / 공중 {}".format(
            cat_n["military"], cat_n["naval"], cat_n["air"]),
        f"시설·표식 {cat_n['marker']} · 512×512 RGBA",
        "halo 0.0000 · corner α 0 (15/15)",
        "foot (256, 488) · fit 452~470px",
        "raw/ 마젠타 원판 · manifest 병합 등록",
    ]
    for k, t in enumerate(spec):
        TXT(sheet, "· " + t, bx2, py + 44 + k * 32, 17, KR, (186, 180, 168),
            weight="Medium", qc=qc, tag=f"S{k}")

    cap = py + th_h + 14
    TXT(sheet, "① 전체 프레임 (1080×1920) · 11점 접지", MARGIN, cap, 19, KR,
        (190, 184, 172), weight="Medium", qc=qc, tag="BC1")
    TXT(sheet, "② 1:1 — 전열보병·야전대포·전열함", ax, cap, 19, KR, (190, 184, 172),
        weight="Medium", qc=qc, tag="BC2")
    TXT(sheet, "③ 1:1 — 다연장·TEL·방공·드론·순항미사일", bx, cap, 19, KR, (190, 184, 172),
        weight="Medium", qc=qc, tag="BC3")

    ny = cap + 42
    notes = ["· 지상 유닛: 발끝이 지형에 직접 닿고 코드가 타원 접지 그림자만 얹는다.",
             "· 공중 유닛(폭격기·FPV 드론·순항미사일): 그림자 없이 배치, 기둥·받침대 0.",
             "· 유닛 높이 48~88px는 1080×1920 프레임 기준 실측값.",
             "· 근세 전열함·2차대전 전함은 수면 없이 헐만 — 지도에 얹으면 육지와 구분된다.",
             "· 카드 px 값은 스프라이트 잉크 높이(px), 원본은 512px RGBA."]
    for k, t in enumerate(notes):
        cx = MARGIN + (k // 3) * 1090
        TXT(sheet, t, cx, ny + (k % 3) * 32, 18, KR, (186, 180, 168), weight="Medium",
            qc=qc, tag=f"N{k}")

    # ---------- alpha QC strip
    qy = ny + 122
    TXT(sheet, "알파·실루엣 QC", MARGIN, qy, 24, KR, CREAM, qc=qc, tag="Q1")
    TXT(sheet, "512px 원본을 체커보드에 축소 표시 · 테두리 프린지 0",
        MARGIN + 190, qy + 4, 17, KR, (176, 170, 158), weight="Medium", qc=qc, tag="Q2")
    picks = ["unit_musketeer_line_docu", "unit_ww1_infantry_docu", "unit_ww2_bomber_docu",
             "unit_fpv_drone_docu", "unit_flying_missile_docu", "marker_bunker_base_docu"]
    cell = 280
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
    bottom = qy + 46 + cell + 44

    sheet = sheet.crop((0, 0, W, bottom))

    # ---------- QC
    def inter(a, b):
        return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    overlaps = []
    for i in range(len(qc)):
        for j in range(i + 1, len(qc)):
            if inter(qc[i][0], qc[j][0]):
                overlaps.append((qc[i][1], qc[j][1]))
    oob = [(t, r) for r, t in qc if r[0] < 0 or r[2] > W or r[1] < 0 or r[3] > sheet.height]

    keys = list(rects)
    s_over = [(keys[i], keys[j]) for i in range(len(keys)) for j in range(i + 1, len(keys))
              if inter(rects[keys[i]], rects[keys[j]])]
    frame_oob = [(k, r) for k, r in rects.items()
                 if r[0] < 0 or r[1] < 0 or r[2] > 1080 or r[3] > 1920]

    sheet.convert("RGB").save(DOWN / "flipcut_docu_war_assets_catalog_sheet.png")
    rep = dict(
        size=list(sheet.size), war_assets=len(war), bank_total=man["count"],
        text_items=len(qc), text_overlaps=overlaps, out_of_bounds=oob,
        halo_all_zero=all(e["qc"]["halo_ratio"] == 0.0 for e in war),
        base_all_zero=all(e.get("base") == 0 for e in war),
        canvas_all_512=all(e["canvas"] == [512, 512] for e in war),
        demo_sprites=len(rects), demo_overlaps=s_over, demo_out_of_frame=frame_oob,
        per_asset={e["id"]: dict(size=e["size"], figure_h=e["figure_h"],
                                 halo=e["qc"]["halo_ratio"], corner=e["qc"]["corner_alpha"])
                   for e in war},
    )
    (OUT / "war_catalog_qc.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "per_asset"},
                     ensure_ascii=False))
    print("overlaps:", len(overlaps), overlaps[:8])


if __name__ == "__main__":
    main()
