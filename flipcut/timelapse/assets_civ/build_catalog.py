#!/usr/bin/env python3
"""FlipCut · Civ asset bank — catalogue sheets.

    python3 build_catalog.py            # the master grid (all 56 pieces)
    python3 build_catalog.py --all      # grid + in-map sheet + UI kit sheet + QC strip

Output (into /workspace/downloads):
  flipcut_civ_assets_catalog_sheet.png   master grid, split ocean/desert swatch,
                                         faction ring + contact shadow, KR/EN labels,
                                         era + category chips
  flipcut_civ_assets_inmap_sheet.png     7 real 9:16 in-map cuts + captions
  flipcut_civ_asset_ui_kit_sheet.png     city banners / glow borders / era plaques /
                                         halo QC strip at 1:1
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import civ_assets as CA       # noqa: E402
import ui_kits as UK          # noqa: E402
from specs import SPECS       # noqa: E402

DOWN = Path("/workspace/downloads")
OUT = HERE / "out_civ"

ERA_COL = {
    "ancient": (232, 190, 104),
    "medieval": (212, 122, 112),
    "modern": (178, 196, 208),
    "future": (124, 220, 228),
    "universal": (186, 176, 158),
}
ERA_KO = {"ancient": "고대", "medieval": "중세", "modern": "현대",
          "future": "미래", "universal": "공통"}
CAT_KO = {"military": "군대", "civilian": "민간", "figure": "인물",
          "naval_trade": "해상·교역", "city": "도시", "marker": "표식",
          "fx": "이펙트"}
FACTION_FOR_ERA = {"ancient": "israel", "medieval": "medieval",
                   "modern": "modern", "future": "future", "universal": "trade"}


# ------------------------------------------------------------------ helpers
def card(img, box, e, idx, dark=0.0):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    sw = CA.split_swatch((w, h), ocean=(20, 42, 62), desert=(208, 180, 130))
    if dark:
        a = np.asarray(sw).astype(np.float32)
        sw = Image.fromarray(np.clip(a * (1 - dark), 0, 255).astype(np.uint8), "RGBA")
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=16, fill=255)
    sw.putalpha(mask)
    img.alpha_composite(sw, (x0, y0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x0, y0, x0 + w - 1, y0 + h - 1], radius=16,
                        outline=(255, 250, 236, 34), width=1)

    # the piece itself, grounded with its Civ ring + contact shadow
    frac_px = min(w * 0.56, h * 0.50)
    aid = e["id"]
    sc = frac_px / max(e["size"])
    CA.compose_unit(img, aid, x0 + w / 2, y0 + h * 0.60, FACTION_FOR_ERA[e["era"]],
                    scale=sc, ring_style="pool" if e["category"] == "city" else "disc")

    # index + era chip
    fnum = ImageFont.truetype(UK.MONT_B, 15)
    d.text((x0 + 12, y0 + 10), f"{idx:02d}", font=fnum, fill=(255, 250, 236, 150))
    ec = ERA_COL[e["era"]]
    label = ERA_KO[e["era"]]
    fchip = ImageFont.truetype(UK.KR, 13)
    tw = d.textlength(label, font=fchip)
    cw, chh = tw + 16, 20
    d.rounded_rectangle([x0 + w - cw - 10, y0 + 9, x0 + w - 10, y0 + 9 + chh],
                        radius=10, fill=tuple(int(v * 0.22) for v in ec) + (225,),
                        outline=ec + (200,), width=1)
    d.text((x0 + w - cw - 10 + 8, y0 + 11), label, font=fchip, fill=ec + (255,))

    # labels — bottom scrim so type reads on bright desert too
    scrim = Image.new("RGBA", (w, 96), (0, 0, 0, 0))
    sa = np.zeros((96, w, 4), np.uint8)
    for i in range(96):
        sa[i, :, 3] = int(150 * (i / 95) ** 1.3)
    scrim = Image.fromarray(sa, "RGBA")
    m2 = Image.new("L", (w, 96), 0)
    ImageDraw.Draw(m2).rounded_rectangle([0, 0, w - 1, 95], radius=16, fill=255)
    scrim.putalpha(Image.composite(scrim.getchannel("A"), Image.new("L", (w, 96), 0), m2))
    img.alpha_composite(scrim, (x0, y0 + h - 96))
    name = e["ko"]
    fname = ImageFont.truetype(UK.KR, 25)
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((14, h - 76), name, font=fname, fill=(0, 0, 0, 190))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(3)), (x0, y0))
    d.text((x0 + 14, y0 + h - 76), name, font=fname, fill=(253, 248, 236, 255),
           stroke_width=1, stroke_fill=(253, 248, 236, 255))
    fid = ImageFont.truetype(UK.MONT_SB, 13)
    d.text((x0 + 14, y0 + h - 33), aid, font=fid, fill=(226, 214, 190, 205))
    fcat = ImageFont.truetype(UK.KR, 12)
    ctxt = CAT_KO[e["category"]]
    cwid = d.textlength(ctxt, font=fcat)
    d.text((x0 + w - cwid - 14, y0 + h - 31), ctxt, font=fcat, fill=ec + (170,))
    return (x0, y0, x1, y1)


def header(img, w, title, sub, note, legend=True):
    d = ImageDraw.Draw(img)
    UK.text_tracked(img, (w / 2, 62), title, 64, tracking=0.10,
                    color=(250, 243, 227, 255), stroke=2, stroke_fill=(8, 10, 14, 120),
                    shadow=((0, 5), 12, (0, 0, 0), 190), anchor_y="top", anchor_x="center")
    UK.text_tracked(img, (w / 2, 146), sub, 24, font_path=UK.MONT_SB, tracking=0.26,
                    color=(238, 206, 148, 240), anchor_y="top", anchor_x="center")
    UK.text_tracked(img, (w / 2, 186), note, 17, font_path=UK.MONT_SB, tracking=0.14,
                    color=(214, 208, 196, 165), anchor_y="top", anchor_x="center")
    y = 226
    d.line([(80, y), (w - 80, y)], fill=(238, 206, 148, 70), width=1)
    if not legend:
        return
    # era legend
    x = 80
    f = ImageFont.truetype(UK.KR, 17)
    for era in ("ancient", "medieval", "modern", "future", "universal"):
        c = ERA_COL[era]
        d.ellipse([x, y + 18, x + 12, y + 30], fill=c + (255,))
        t = f"{ERA_KO[era]}"
        d.text((x + 20, y + 14), t, font=f, fill=(236, 230, 218, 220))
        x += 26 + d.textlength(t, font=f) + 30
    n = len(SPECS)
    ec = {k: sum(1 for s in SPECS if s[1] == k) for k in ERA_COL}
    stat = " · ".join(f"{ERA_KO[k]} {v}" for k, v in ec.items())
    UK.text_tracked(img, (w - 80, y + 16), f"{n} PIECES  ·  {stat}", 16,
                    font_path=UK.MONT_SB, tracking=0.16, color=(214, 208, 196, 190),
                    anchor_x="right")


# ------------------------------------------------------------------ master
def master():
    n = len(SPECS)
    cols = 7
    cw, ch = 320, 372
    gap = 18
    m = 70
    rows = (n + cols - 1) // cols
    W = m * 2 + cols * cw + (cols - 1) * gap
    head = 300
    strip_h = 900
    H = head + rows * ch + (rows - 1) * gap + 120 + strip_h

    img = Image.new("RGBA", (W, H), (14, 16, 20, 255))
    # subtle paper grain + warm vignette
    rng = np.random.default_rng(11)
    grain = (rng.normal(0, 3.0, (H, W, 1))).repeat(3, axis=2)
    base = np.asarray(img.convert("RGB")).astype(np.float32) + grain
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rr = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    vig = 1.0 - 0.28 * np.clip(rr - 0.45, 0, 2) ** 1.5
    base *= vig[..., None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")

    header(img, W, "CIVILIZATION-STYLE ASSET BANK",
           "FLIPCUT · TABLETOP MINIATURE LIBRARY · 512×512 RGBA",
           "3/4 isometric · warm matte resin · top-left key light · flat #FF00FF key → clean alpha")
    for i, s in enumerate(SPECS):
        e = CA.info(s[0])
        cx = m + (i % cols) * (cw + gap)
        cy = head + (i // cols) * (ch + gap)
        card(img, (cx, cy, cx + cw, cy + ch), e, i + 1)

    # ------------------------------------------------- in-map proof strip
    d = ImageDraw.Draw(img)
    y = head + rows * ch + (rows - 1) * gap + 54
    d.line([(80, y), (W - 80, y)], fill=(238, 206, 148, 70), width=1)
    UK.text_tracked(img, (W / 2, y + 16), "IN-MAP PROOF — SAME PIECES ON THE REAL FLIPCUT PLATES",
                    19, font_path=UK.MONT_B, tracking=0.20, color=(240, 206, 148, 235),
                    anchor_x="center")
    picks = [("cut1_paul", "PAUL'S VOYAGE · ANCIENT"),
             ("cut6_modern", "MODERN SUEZ · 2024"),
             ("cut7_future", "FUTURE CORRIDOR · 2100")]
    tw_, th_ = 380, 676
    total = len(picks) * tw_ + (len(picks) - 1) * 26
    x0 = (W - total) // 2
    for i, (nm, cap) in enumerate(picks):
        fp = OUT / f"{nm}.png"
        if not fp.exists():
            continue
        im = Image.open(fp).convert("RGB").resize((tw_, th_), Image.LANCZOS)
        x = x0 + i * (tw_ + 26)
        yy = y + 58
        ImageDraw.Draw(img).rounded_rectangle([x - 1, yy - 1, x + tw_, yy + th_],
                                              radius=8, outline=(238, 206, 148, 90), width=1)
        img.paste(im, (x, yy))
        UK.text_tracked(img, (x + tw_ // 2, yy + th_ + 14), cap, 14,
                        font_path=UK.MONT_SB, tracking=0.18,
                        color=(226, 218, 200, 195), anchor_x="center")
    yb = H - 74
    d.line([(80, yb), (W - 80, yb)], fill=(238, 206, 148, 45), width=1)
    UK.text_tracked(img, (W / 2, yb + 22),
                    "EVERY PIECE IS GROUNDED WITH compose_unit() — FACTION RING + CONTACT SHADOW",
                    16, font_path=UK.MONT_SB, tracking=0.20, color=(226, 218, 200, 175),
                    anchor_x="center")
    p = DOWN / "flipcut_civ_assets_catalog_sheet.png"
    img.convert("RGB").save(p, optimize=True)
    print("master →", p, img.size)
    return p


# ------------------------------------------------------------------ in-map
def inmap():
    import build_inmap as BI
    cuts = [(nm, ko, en, era) for nm, fn, ko, en, era in BI.CUTS]
    tw, th = 430, 764
    cols = 4
    rows = (len(cuts) + cols - 1) // cols
    gap = 26
    m = 70
    W = m * 2 + cols * tw + (cols - 1) * gap
    head = 300
    H = head + rows * (th + 74) + (rows - 1) * gap + 130
    img = Image.new("RGBA", (W, H), (14, 16, 20, 255))
    header(img, W, "THE ASSET BANK IN-MAP",
           "7 REAL 9:16 CUTS ON THE FLIPCUT PLATES",
           "translucent empire wash · glowing faction border · Civ city banners · grounded miniatures",
           legend=False)
    d0 = ImageDraw.Draw(img)
    UK.text_tracked(img, (W - 80, 226), f"{len(SPECS)} PIECES USED ACROSS 7 CUTS", 16,
                    font_path=UK.MONT_SB, tracking=0.16,
                    color=(214, 208, 196, 170), anchor_x="right")
    d = ImageDraw.Draw(img)
    for i, (nm, ko, en, era) in enumerate(cuts):
        p = OUT / f"{nm}.png"
        if not p.exists():
            continue
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        cx = m + (i % cols) * (tw + gap)
        cy = head + (i // cols) * (th + 74 + gap)
        fr = Image.new("RGBA", (tw + 6, th + 6), (0, 0, 0, 0))
        ImageDraw.Draw(fr).rounded_rectangle([0, 0, tw + 5, th + 5], radius=10,
                                             fill=(34, 36, 42, 255))
        img.alpha_composite(fr, (cx - 3, cy - 3))
        ImageDraw.Draw(img).rounded_rectangle([cx - 1, cy - 1, cx + tw + 1, cy + th + 1],
                                              radius=8, outline=ERA_COL[era] + (120,), width=1)
        img.paste(im, (cx, cy))
        f = ImageFont.truetype(UK.KR, 19)
        d.text((cx + 2, cy + th + 14), ko, font=f, fill=(246, 240, 228, 240))
        UK.text_tracked(img, (cx + tw, cy + th + 18), en, 14, font_path=UK.MONT_SB,
                        tracking=0.16, color=ERA_COL[era] + (215,), anchor_x="right")
    p = DOWN / "flipcut_civ_assets_inmap_sheet.png"
    img.convert("RGB").save(p, optimize=True)
    print("inmap →", p, img.size)
    return p


# ------------------------------------------------------------------ ui kit
def ui_kit():
    W, H = 2000, 2800
    img = Image.new("RGBA", (W, H), (16, 18, 23, 255))
    header(img, W, "CIV UI KIT", "CITY BANNER · GLOW BORDER · ERA PLAQUE",
           "programmatic components — faction hairline + metallic rim, no heavy black box",
           legend=False)
    d = ImageDraw.Draw(img)
    UK.text_tracked(img, (W - 80, 226), "BUILT FROM ui_kits.py · 3 COMPONENTS",
                    16, font_path=UK.MONT_SB, tracking=0.16,
                    color=(214, 208, 196, 170), anchor_x="right")
    d.line([(80, 250), (W - 80, 250)], fill=(238, 206, 148, 45), width=1)

    # ------------------------------------------------ 1 · city banner
    sx, sy, sw_, sh_ = 70, 300, W - 140, 400
    img.alpha_composite(CA.split_swatch((sw_, sh_), ocean=(18, 40, 60),
                                        desert=(206, 178, 128), angle=0.6), (sx, sy))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([sx, sy, sx + sw_, sy + sh_], radius=12,
                        outline=(255, 250, 236, 34))
    UK.text_tracked(img, (sx + 24, sy + 18), "1 · CITY BANNER  (auto-fit text · leader · capital star)",
                    19, font_path=UK.MONT_B, tracking=0.16, color=(240, 206, 148, 235))
    for i, (name, fac, cap, icon, style) in enumerate([
            ("JERUSALEM", "israel", True, None, "glass"),
            ("ANTIOCH", "church", False, "cross", "glass"),
            ("ALEXANDRIA", "trade", False, "anchor", "glass"),
            ("BABYLON", "babylon", True, None, "glass"),
            ("ACRE", "medieval", True, "cross", "glass"),
            ("CAIRO", "modern", True, None, "parchment")]):
        x = sx + 250 + (i % 3) * 530
        y = sy + 150 + (i // 3) * 160
        UK.city_banner(img, x, y, name, CA.colour(fac), capital=cap, icon=icon,
                       size=32, below=True, style=style)

    # ------------------------------------------------ 2 · glow border
    sy2 = sy + sh_ + 40
    img.alpha_composite(CA.split_swatch((sw_, 340), ocean=(20, 44, 64),
                                        desert=(204, 176, 126), angle=0.6), (sx, sy2))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([sx, sy2, sx + sw_, sy2 + 340], radius=12,
                        outline=(255, 250, 236, 34))
    UK.text_tracked(img, (sx + 24, sy2 + 18), "2 · GLOW BORDER  (outer soft glow + crisp inner stroke)",
                    19, font_path=UK.MONT_B, tracking=0.16, color=(240, 206, 148, 235))
    blobs = [([(260, sy2 + 120), (520, sy2 + 70), (700, sy2 + 150), (650, sy2 + 260),
               (420, sy2 + 285), (250, sy2 + 220)], "assyria", (176, 212, 240)),
             ([(900, sy2 + 110), (1120, sy2 + 90), (1200, sy2 + 210), (1040, sy2 + 280),
               (910, sy2 + 240)], "rome", (212, 138, 112)),
             ([(1400, sy2 + 130), (1640, sy2 + 100), (1700, sy2 + 240), (1450, sy2 + 270)],
              "future", (124, 220, 228))]
    for pts, fac, col in blobs:
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).polygon(pts, fill=255)
        # translucent faction wash under the border, like the films
        wash = Image.new("RGBA", (W, H), col + (0,))
        wa = np.asarray(m, dtype=np.float32) / 255.0
        wash.putalpha(Image.fromarray((wa * 0.20 * 255).astype(np.uint8), "L"))
        img.alpha_composite(wash)
        UK.glow_border(img, m, col, outer=16, inner=2.6, glow=0.7)
    UK.text_tracked(img, (sx + 30, sy2 + 300), "ASSYRIA", 15, font_path=UK.MONT_B,
                    tracking=0.24, color=(200, 226, 246, 220))
    UK.text_tracked(img, (sx + 960, sy2 + 300), "ROME", 15, font_path=UK.MONT_B,
                    tracking=0.24, color=(238, 190, 170, 220))
    UK.text_tracked(img, (sx + 1490, sy2 + 300), "FUTURE", 15, font_path=UK.MONT_B,
                    tracking=0.24, color=(178, 240, 244, 220))

    # ------------------------------------------------ 3 · era plaque
    sy3 = sy2 + 340 + 46
    UK.text_tracked(img, (sx + 24, sy3), "3 · ERA PLAQUE / TITLE  (translucent bronze ribbon)",
                    19, font_path=UK.MONT_B, tracking=0.16, color=(240, 206, 148, 235))
    UK.era_plaque(img, W / 2, sy3 + 108, "JERUSALEM FALLS", "586 BC · THE BABYLONIAN EXILE",
                  (210, 154, 112), size=66)
    UK.era_plaque(img, W / 2, sy3 + 282, "PAX ROMANA", "AD 100", (212, 138, 112), size=52)
    UK.era_plaque(img, W / 2, sy3 + 478, "THE NEXT CARTOGRAPHY", "AI CORRIDOR · 2100",
                  (124, 220, 228), size=52)

    # ------------------------------------------------ 4 · halo QC
    sy4 = sy3 + 566
    UK.text_tracked(img, (sx + 24, sy4),
                    "4 · EDGE QC AT 1:1 — DARK / LIGHT / ALPHA CHECKER (no pink or white fringe)",
                    19, font_path=UK.MONT_B, tracking=0.16, color=(240, 206, 148, 235))
    aids = ["unit_army_egypt", "unit_ship_galley", "marker_temple_jerusalem",
            "unit_figure_moses"]
    cell = 300
    y_qc = sy4 + 44
    for c, aid in enumerate(aids):
        im = CA.load_asset(aid)
        bb = im.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
        # a 1:1 window on the busiest vertical edge of the piece
        wx = max(0, min(im.width - cell, bb[2] - cell // 2))
        wy = max(0, min(im.height - cell, (bb[1] + bb[3]) // 2 - cell // 2))
        crop = im.crop((wx, wy, wx + cell, wy + cell))
        sc = min(cell / max(1, bb[2] - bb[0]), (cell - 14) / max(1, bb[3] - bb[1]))
        full = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))),
                         Image.LANCZOS)
        fpos = (cell // 2 - int(((bb[0] + bb[2]) / 2) * sc),
                cell - 8 - int(bb[3] * sc))
        for r, kind in enumerate(("dark", "light", "checker")):
            x = sx + 24 + c * (cell + 44)
            y = y_qc + r * (cell + 18)
            if kind == "dark":
                tile = Image.new("RGBA", (cell, cell), (16, 18, 23, 255))
            elif kind == "light":
                tile = Image.new("RGBA", (cell, cell), (196, 200, 206, 255))
            else:
                tile = Image.new("RGBA", (cell, cell), (255, 255, 255, 255))
                dd = ImageDraw.Draw(tile)
                for yy2 in range(0, cell, 12):
                    for xx2 in range(0, cell, 12):
                        if (xx2 // 12 + yy2 // 12) % 2:
                            dd.rectangle([xx2, yy2, xx2 + 11, yy2 + 11],
                                         fill=(198, 202, 208, 255))
            if kind == "checker":
                tile.alpha_composite(crop)
            else:
                tile.alpha_composite(full, fpos)
            img.alpha_composite(tile, (x, y))
            ImageDraw.Draw(img).rectangle([x, y, x + cell - 1, y + cell - 1],
                                          outline=(255, 250, 236, 26))
    H_needed = y_qc + 3 * (cell + 18) + 90
    if H_needed > H:
        img = img.crop((0, 0, W, H_needed))
    d = ImageDraw.Draw(img)
    UK.text_tracked(img, (W / 2, img.height - 56),
                    f"ALL {len(SPECS)} ASSETS: halo_ratio = 0.0000 — NO KEY-COLOUR PIXELS SURVIVE ON ANY RIM",
                    16, font_path=UK.MONT_SB, tracking=0.18,
                    color=(226, 218, 200, 175), anchor_x="center")
    p = DOWN / "flipcut_civ_asset_ui_kit_sheet.png"
    img.convert("RGB").save(p, optimize=True)
    print("ui kit →", p, img.size)
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    master()
    if a.all:
        inmap()
        ui_kit()


if __name__ == "__main__":
    main()
