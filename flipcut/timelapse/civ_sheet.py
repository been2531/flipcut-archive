#!/usr/bin/env python3
"""FlipCut · Civilization-style 4-cut in-map concept sheet.

One strategy-tabletop language on the real FlipCut Bible plates:
  · translucent empire wash + relief, crisp glowing faction border ribbon
  · dark-slate city banners with faction stripe and capital star
  · wide-tracked serif empire names inside the territory
  · grounded miniature units (3D-shaded engraving sprites) on tilted
    faction-coloured base rings with contact shadows

Static sheet only — no MP4, no GitHub.

  python3 civ_sheet.py cut 1        # out_bible/civ_cut1.png
  python3 civ_sheet.py sheet        # downloads/flipcut_civ_style_sheet.png
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import Point
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import bible_data as BD          # noqa: E402
import bible_empires as BE       # noqa: E402
import unit_styles as ST         # noqa: E402

S = 1.5
W, H = 1080, 1920
CW, CH = int(W * S), int(H * S)
OUT = HERE / "out_bible"
DOWNLOADS = Path("/workspace/downloads")

FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONT / "Cinzel-Bold.ttf")
NOTO_SERIF = str(FONT / "NotoSerif-Bold.ttf")
PLAY_IT = str(FONT / "PlayfairDisplay-Italic-Black.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"

CREAM = (250, 243, 227)
GOLD = (234, 196, 132)
INK = (18, 21, 28)
SEA_INK = (242, 233, 214)

# empire palette: wash colour, luminous border colour, deep shade
COL = {
    "assyria": dict(wa=(86, 104, 124), br=(152, 194, 232), dk=(46, 60, 76)),
    "babylon": dict(wa=(54, 74, 140), br=(126, 170, 248), dk=(30, 42, 88)),
    "persia": dict(wa=(104, 46, 80), br=(128, 46, 78), dk=(54, 24, 44)),
    "rome": dict(wa=(112, 66, 58), br=(172, 94, 78), dk=(64, 34, 28)),
}

MED = BE.Cam(21.6, 37.4, 44.3, w=CW, h=CH)
CAMS = {"W": BE.CAMS["S2"], "M": MED}
# 카메라 이름 → 베이스 플레이트 메타 (S1 등 추가 카메라는 호출측에서 등록)
META = {"W": "bible_s2_z7.json", "M": "bible_med_z8.json"}


# ------------------------------------------------------------------ base plate
_plate: dict = {}


def base_plate(name: str):
    """Real FlipCut plate + grade + faint modern borders + coastline."""
    if name in _plate:
        return _plate[name]
    cam = CAMS[name]
    meta_file = META.get(name, "bible_s2_z7.json" if name == "W" else "bible_med_z8.json")
    meta = json.loads((HERE / "data" / meta_file).read_text())
    raw = BE.plate_crop(meta, cam)
    lm = BE.land_mask(cam)
    img = BE.grade(raw, lm).convert("RGBA")
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _nm, g in BE.countries():
        for gg in getattr(g, "geoms", [g]):
            if gg.geom_type != "Polygon":
                continue
            pts = cam.ring(gg.exterior.coords)
            if len(pts) < 2:
                continue
            BE._dashed(d, [(p[0] + 1.1 * S, p[1] + 1.1 * S) for p in pts],
                       (0, 0, 0, 26), int(2.0 * S), (9, 7))
            BE._dashed(d, pts, (236, 243, 250, 34), int(1.5 * S), (9, 7))
    img.alpha_composite(lay)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for g in getattr(BE.land(), "geoms", [BE.land()]):
        if g.geom_type != "Polygon":
            continue
        pts = cam.ring(g.exterior.coords)
        if len(pts) > 1:
            d.line(pts, fill=BE.SEA_LINE + (100,), width=int(2.1 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6 * S)))
    _plate[name] = dict(img=img, rgb=np.asarray(img.convert("RGB")), land=lm)
    return _plate[name]


# ------------------------------------------------------------------ territory
def territory(img, base, cam, geom, key, alpha=118, border=True):
    """Civ VI-ish: translucent wash keeps the relief, glowing ribbon border."""
    c = COL[key]
    mask = BE._raster(cam, geom, BE.land())
    if not mask.getbbox():
        return None
    x0, y0, x1, y1 = mask.getbbox()
    shade = BE.relief_of(base["rgb"], y0, y1, x0, x1, mask.crop((x0, y0, x1, y1)))[..., None]
    yy = np.linspace(0, 1, max(1, y1 - y0))[:, None, None]
    col = np.array(c["wa"], np.float32)[None, None, :]
    plate = col * (1.01 - 0.04 * yy)
    out = plate * (0.92 + 0.18 * shade)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    lay.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))
    lay.putalpha(mask.point(lambda v: int(v * alpha / 255)))
    img.alpha_composite(lay)

    # inside edge: colour glow + a thin dark grounding line
    er = mask.filter(ImageFilter.MinFilter(21))
    band = ImageChops.subtract(mask, er).filter(ImageFilter.GaussianBlur(5 * S))
    glow = Image.new("RGBA", (cam.w, cam.h), c["br"] + (0,))
    glow.putalpha(band.point(lambda v: int(v * 0.30)))
    img.alpha_composite(glow)
    er2 = mask.filter(ImageFilter.MinFilter(9))
    rim = ImageChops.subtract(mask, er2)
    dk = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    dk.paste((4, 6, 10, 255), (0, 0), rim.point(lambda v: int(v * 0.16)))
    img.alpha_composite(dk)

    if not border:
        return mask
    clip = geom.intersection(BE.land())
    rings = []
    for g in getattr(clip, "geoms", [clip]):
        if g.geom_type != "Polygon":
            continue
        rings.append(cam.ring(g.exterior.coords))
        for r in g.interiors:
            rings.append(cam.ring(r.coords))
    if not rings:
        return mask
    # soft outer glow
    gl = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(gl)
    for ring in rings:
        d.line(ring + [ring[0]], fill=c["br"] + (120,), width=int(15 * S), joint="curve")
    gl = gl.filter(ImageFilter.GaussianBlur(9 * S))
    gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.40)))
    img.alpha_composite(gl)
    # dark under-edge then luminous ribbon then cream hairline
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line([(p[0], p[1] + 2.4 * S) for p in ring + [ring[0]]],
               fill=c["dk"] + (140,), width=int(12 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2 * S)))
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line(ring + [ring[0]], fill=c["br"] + (238,), width=int(7.4 * S), joint="curve")
    img.alpha_composite(lay)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line(ring + [ring[0]], fill=(255, 249, 233, 205), width=max(2, int(1.2 * S)),
               joint="curve")
    img.alpha_composite(lay)
    return mask


# ------------------------------------------------------------------ route
def route(img, cam, pts, color=(247, 226, 172), width=6.0, dashed=False, head=27,
          glow=True, chevrons=3):
    wl = BE.catmull(pts, 170)
    pl = [cam.px(*p) for p in wl]
    if glow:
        gl = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(gl)
        d.line(pl, fill=color + (120,), width=int((width + 9) * S), joint="curve")
        gl = gl.filter(ImageFilter.GaussianBlur(5 * S))
        img.alpha_composite(gl)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if dashed:
        acc, seg = 0.0, [pl[0]]
        for a, b in zip(pl, pl[1:]):
            seg.append(b)
            acc += math.dist(a, b)
            if acc >= 19 * S:
                d.line(seg, fill=(12, 10, 8, 120), width=int((width + 2.6) * S), joint="curve")
                d.line(seg, fill=color + (240,), width=int(width * S), joint="curve")
                seg, acc = [b], 0.0
        if len(seg) > 1:
            d.line(seg, fill=(12, 10, 8, 120), width=int((width + 2.6) * S), joint="curve")
            d.line(seg, fill=color + (240,), width=int(width * S), joint="curve")
    else:
        d.line(pl, fill=(12, 10, 8, 130), width=int((width + 2.8) * S), joint="curve")
        d.line(pl, fill=color + (242,), width=int(width * S), joint="curve")
    # movement chevrons along the path
    L = sum(math.dist(a, b) for a, b in zip(pl, pl[1:]))
    for k in range(chevrons):
        target = L * (0.30 + 0.18 * k)
        acc = 0.0
        for a, b in zip(pl, pl[1:]):
            seg_l = math.dist(a, b)
            if acc + seg_l >= target:
                f = (target - acc) / max(seg_l, 1e-6)
                p = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                ang = math.atan2(b[1] - a[1], b[0] - a[0])
                for sgn in (-1, 1):
                    a1 = ang + sgn * 0.55
                    d.line([p, (p[0] - math.cos(a1) * 11 * S, p[1] - math.sin(a1) * 11 * S)],
                           fill=color + (230,), width=int(2.6 * S))
                break
            acc += seg_l
    tip = pl[-1]
    back = pl[-3] if len(pl) > 3 else pl[0]
    ang = math.atan2(tip[1] - back[1], tip[0] - back[0])
    hw = head * S * 0.58
    hpts = [tip,
            (tip[0] - math.cos(ang) * head * S + math.sin(ang) * hw,
             tip[1] - math.sin(ang) * head * S - math.cos(ang) * hw),
            (tip[0] - math.cos(ang) * head * S - math.sin(ang) * hw,
             tip[1] - math.sin(ang) * head * S + math.cos(ang) * hw)]
    d.polygon([(p[0] + 2.6 * S, p[1] + 3.2 * S) for p in hpts], fill=(10, 8, 6, 130))
    d.polygon(hpts, fill=color + (250,), outline=(24, 18, 10, 200))
    img.alpha_composite(lay)


# ------------------------------------------------------------------ header
def header(img, name, year, hook, accent, overline=None, name_max=980.0, scrim=124.0,
           bot_scrim=42.0):
    """Civ-style documentary header: serif caps over a soft top vignette, no pill.

    bot_scrim=0 leaves the bottom 20 % (y>1690) untouched — the v3.1 film keeps that
    band empty for the Shorts app UI, so the header must not tint it.
    """
    yy = np.arange(CH, dtype=np.float32)[:, None] / S
    scr = np.zeros((CH, 1, 4), np.float32)
    a_top = np.clip((560 - yy) / 560, 0, 1) ** 1.45 * scrim
    a_bot = np.clip((yy - 1690) / 230, 0, 1) * bot_scrim
    scr[:, 0, 3] = np.clip(a_top + a_bot, 0, 255)[:, 0]
    scr[:, 0, :3] = 5
    img.alpha_composite(Image.fromarray(scr.astype(np.uint8)).resize((CW, CH)))

    rects = []
    y = 128.0
    if overline:
        sz = BE._fit(overline, 23, CINZEL, 0.34, 880.0)
        r = BE.paste_text(img, overline, W / 2, y, sz, CINZEL, tracking=0.34,
                          fill=(228, 192, 138), stroke=0.8, shadow=True, alpha=0.98)
        rects.append(r)
        y = r[3] + 18
    # ornament: hairline / diamond / hairline
    oy = y + 4
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for sgn in (-1, 1):
        d.line([((W / 2 + sgn * 26) * S, oy * S), ((W / 2 + sgn * 128) * S, oy * S)],
               fill=GOLD + (170,), width=max(1, int(1.2 * S)))
    d.polygon([(W / 2 * S, (oy - 7) * S), ((W / 2 + 7) * S, oy * S),
               (W / 2 * S, (oy + 7) * S), ((W / 2 - 7) * S, oy * S)],
              fill=GOLD + (240,), outline=(30, 22, 12, 180))
    img.alpha_composite(lay)
    y = oy + 30

    ns = BE._fit(name, 106 if name_max > 940 else 96, CINZEL, 0.10, name_max)
    r = BE.paste_text(img, name, W / 2, y, ns, CINZEL, tracking=0.10,
                      fill=CREAM, stroke=1.15, shadow=True)
    rects.append(r)
    ys = BE._fit(year, 58, CINZEL, 0.20, 900.0)
    r2 = BE.paste_text(img, year, W / 2, r[3] + 10, ys, CINZEL, tracking=0.20,
                       fill=(244, 214, 158), stroke=1.0, shadow=True)
    rects.append(r2)
    hs = BE._fit(hook, 30, CINZEL, 0.28, 900.0)
    r3 = BE.paste_text(img, hook, W / 2, r2[3] + 18, hs, CINZEL, tracking=0.28,
                       fill=(226, 184, 122), stroke=0.9, shadow=True, alpha=0.95)
    rects.append(r3)
    return rects


def header_fog(img, alpha=168.0, y0=470.0, y_flat=300.0):
    """Fog the map into a clean documentary band under the serif title."""
    yy = np.arange(CH, dtype=np.float32)[:, None] / S
    a = np.clip((y0 - yy) / max(1.0, y0 - y_flat), 0, 1) ** 1.05 * alpha
    scr = np.zeros((CH, 1, 4), np.float32)
    scr[:, 0, 3] = a[:, 0]
    scr[:, 0, :3] = 6
    img.alpha_composite(Image.fromarray(scr.astype(np.uint8)).resize((CW, CH)))


# ------------------------------------------------------------------ timeline
def timeline(img, year, y=1712.0, x0=132.0, x1=948.0):
    """One slim Civ chronology rail: 1500 BC --◆-- AD 100."""
    sz = 18.0
    rects = []
    for txt, xx, anchor in (("1500 BC", x0, "left"), ("AD 100", x1, "right")):
        tw, th, _ = BE.measure(txt, sz, CINZEL, 0.16)
        left = xx if anchor == "left" else xx - tw
        r = BE.paste_text_left(img, txt, left, y - th / 2, sz, CINZEL, tracking=0.16,
                               fill=(236, 224, 202), stroke=0.8, shadow=True, alpha=0.92)
        rects.append(r)
    twl = BE.measure("1500 BC", sz, CINZEL, 0.16)[0]
    twr = BE.measure("AD 100", sz, CINZEL, 0.16)[0]
    b0, b1 = x0 + twl + 20, x1 - twr - 20
    frac = min(1.0, max(0.0, (year + 1500) / 1600.0))
    xe = b0 + (b1 - b0) * frac
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([b0 * S, (y - 2.0 + 2) * S, b1 * S, (y + 2.0 + 2) * S],
                        radius=2 * S, fill=(0, 0, 0, 90))
    d.rounded_rectangle([b0 * S, (y - 2.0) * S, b1 * S, (y + 2.0) * S],
                        radius=2 * S, fill=(242, 226, 194, 96))
    d.rounded_rectangle([b0 * S, (y - 2.0) * S, xe * S, (y + 2.0) * S],
                        radius=2 * S, fill=(234, 190, 118, 220))
    for k in range(9):
        tx = b0 + (b1 - b0) * k / 8
        d.line([(tx * S, (y - 5) * S), (tx * S, (y + 5) * S)], fill=(238, 222, 190, 90),
               width=max(1, int(0.9 * S)))
    s = 7.0
    d.polygon([(xe * S, (y - s) * S), ((xe + s) * S, y * S), (xe * S, (y + s) * S),
               ((xe - s) * S, y * S)], fill=(255, 246, 226, 255), outline=(26, 18, 10, 235))
    img.alpha_composite(lay)
    txt = f"{abs(year)} BC" if year < 0 else f"AD {year}"
    tw, th, _ = BE.measure(txt, 15, CINZEL, 0.18)
    tx = xe - tw - 12 if frac > 0.82 else xe + 12
    r = BE.paste_text_left(img, txt, tx, y - th - 13, 15, CINZEL, tracking=0.18,
                           fill=(246, 214, 160), stroke=0.7, shadow=True, alpha=0.95)
    rects.append(r)
    return rects


# ------------------------------------------------------------------ city banner
def star_poly(cx, cy, r, rot=-math.pi / 2):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.42
        a = rot + i * math.pi / 5
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    return pts


def banner(img, cam, lon, lat, text, accent, capital=False, below=False,
           size=24, dx=0.0, icon=None, tag="", qc=None):
    x, y = cam.px(lon, lat)
    x, y = x / S, y / S
    tw, th, _ = BE.measure(text, size, CINZEL, 0.12)
    stripe = 5.0
    icon_w = 17.0 if (capital or icon) else 0.0
    pad = 11.0
    bw = tw + icon_w + pad * 2 + stripe
    bh = th + 13.0
    bx = x + dx - bw / 2
    by = (y + 26) if below else (y - 26 - bh)
    # pointer from the dot to the bar (leader when the banner is offset)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    px = max(bx + 14, min(bx + bw - 14, x))
    if abs(px - x) > 20:
        y_bar = (by + 2) if below else (by + bh - 2)
        d.line([(x, y - (7 if below else -7)), (px, y_bar)], fill=(12, 12, 14, 150),
               width=int(3.0 * S))
        d.line([(x, y - (7 if below else -7)), (px, y_bar)], fill=accent + (235,),
               width=max(1, int(1.4 * S)))
    if below:
        tri = [(px, by + 1), (px - 6, by - 8), (px + 6, by - 8)]
    else:
        tri = [(px, by + bh - 1), (px - 6, by + bh + 9), (px + 6, by + bh + 9)]
    d.polygon(tri, fill=(22, 26, 34, 240), outline=accent + (190,))
    d.polygon([(x, y - 6), (x + 5, y), (x, y + 6), (x - 5, y)], fill=accent + (245,),
              outline=(12, 14, 18, 220))
    d.ellipse([(x - 3.2) * S, (y - 3.2) * S, (x + 3.2) * S, (y + 3.2) * S],
              fill=(252, 246, 232, 255))
    # shadow
    sh = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(sh).rounded_rectangle([(bx + 1) * S, (by + 4) * S, (bx + bw + 1) * S,
                                          (by + bh + 5) * S], radius=4 * S, fill=165)
    sh = sh.filter(ImageFilter.GaussianBlur(5 * S))
    shadow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    shadow.putalpha(sh)
    img.alpha_composite(shadow)
    lay2 = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(lay2)
    d2.rounded_rectangle([bx * S, by * S, (bx + bw) * S, (by + bh) * S], radius=4 * S,
                         fill=(21, 25, 33, 236), outline=accent + (185,),
                         width=max(1, int(1.1 * S)))
    d2.rectangle([(bx + 1.2) * S, (by + 1.2) * S, (bx + stripe) * S, (by + bh - 1.2) * S],
                 fill=accent + (255,))
    d2.line([(bx + 1.2) * S, (by + 1.0) * S, (bx + bw - 1.2) * S, (by + 1.0) * S],
            fill=accent + (120,), width=max(1, int(1.0 * S)))
    img.alpha_composite(lay2)
    ix = bx + stripe + 7
    if capital:
        cy = by + bh / 2
        lay3 = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        d3 = ImageDraw.Draw(lay3)
        d3.polygon([(p[0] * S, p[1] * S) for p in star_poly(ix + 5.5, cy, 6.4)],
                   fill=(246, 205, 128, 255), outline=(26, 20, 10, 220))
        img.alpha_composite(lay3)
    elif icon == "cross":
        cy = by + bh / 2
        lay3 = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        d3 = ImageDraw.Draw(lay3)
        d3.rectangle([(ix + 3.2) * S, (cy - 7.5) * S, (ix + 6.2) * S, (cy + 7.5) * S],
                     fill=(248, 208, 132, 255), outline=(26, 18, 10, 220))
        d3.rectangle([(ix - 0.5) * S, (cy - 3.5) * S, (ix + 9.9) * S, (cy - 0.5) * S],
                     fill=(248, 208, 132, 255), outline=(26, 18, 10, 220))
        img.alpha_composite(lay3)
    tx = bx + stripe + 7 + icon_w
    f = ImageFont.truetype(CINZEL, max(6, int(size * S)))
    lay4 = BE.A.text_layer(text, f, 0.12 * size * S, (250, 244, 230, 255),
                           stroke=max(1, int(0.7 * S)), stroke_fill=(8, 10, 14, 160),
                           shadow=((0, int(1.6 * S)), 3 * S, (0, 0, 0), 170))
    BE.A.paste_layer(img, lay4, tx * S - lay4["ox"], (by + (bh - th) / 2) * S - lay4["oy"] - th * 0.06 * S)
    rect = (bx - 2, by - 2, bx + bw + 2, by + bh + 2)
    if qc is not None:
        qc.append((rect, tag or text))
    return rect


# ------------------------------------------------------------------ units
def _ring(img, cx, cy, rx, ry, accent, deep, wash):
    """Tilted Civ base ring: faction disc, bright rim, contact shadow.

    cx/cy/rx/ry arrive in canvas pixels (1620x2880).
    """
    sh = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(sh).ellipse([cx - rx * 1.02, cy - ry * 0.2 + ry * 0.9,
                                cx + rx * 1.02, cy + ry * 2.0], fill=110)
    sh = sh.filter(ImageFilter.GaussianBlur(5 * S))
    shadow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    shadow.putalpha(sh)
    img.alpha_composite(shadow)
    # outer glow
    gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse([cx - rx - 7, cy - ry - 5, cx + rx + 7, cy + ry + 5],
                               fill=accent + (80,))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(5 * S)))
    # gradient disc: top-lit faction colour
    top = tuple(int(wash[k] * 0.92 + accent[k] * 0.14 + 12) for k in range(3))
    bot = tuple(int(wash[k] * 0.40 + deep[k] * 0.52) for k in range(3))
    disc = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dd = ImageDraw.Draw(disc)
    n = 18
    for i in range(n):
        t0 = i / n
        t1 = (i + 1) / n
        y0 = cy - ry + 2 * ry * t0
        y1 = cy - ry + 2 * ry * t1
        tm = (t0 + t1) / 2
        c = tuple(int(top[k] * (1 - tm) + bot[k] * tm) for k in range(3))
        f = math.sqrt(max(0.0, 1 - (2 * tm - 1) ** 2))
        dd.rectangle([cx - rx * f, y0, cx + rx * f, y1 + 1], fill=c + (214,))
    img.alpha_composite(disc)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
              outline=(14, 13, 12, 240), width=int(4.0 * S))
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
              outline=accent + (255,), width=max(1, int(2.4 * S)))
    d.ellipse([cx - rx * 0.82, cy - ry * 0.82, cx + rx * 0.82, cy + ry * 0.82],
              outline=(255, 249, 232, 80), width=max(1, int(1.0 * S)))
    d.arc([cx - rx * 0.97, cy - ry * 0.97, cx + rx * 0.97, cy + ry * 0.97],
          200, 340, fill=(255, 250, 236, 210), width=max(1, int(1.6 * S)))
    img.alpha_composite(lay)


def unit(img, cam, kind, lon, lat, accent, scale=0.9, phase=0.0, ring=True,
         ring_scale=1.0, ahead=0.0, pennant=False, deep=None, wash=None,
         tag="", qc=None):
    x, y = cam.px(lon, lat)
    tile, (ax, ay) = ST.render(kind, "engraving", scale * S, phase, accent)
    feet_y = y
    if ring:
        rx = min(tile.width * 0.40, 96 * scale * S) * ring_scale
        ry = rx * 0.31
        _ring(img, x, feet_y, rx, ry, accent,
              deep or tuple(int(v * 0.45) for v in accent),
              wash or tuple(int(v * 0.8) for v in accent))
    if pennant:
        px_ = x - tile.width * 0.40
        top = feet_y - tile.height * 0.82
        fw, fh = 46 * scale * S, 26 * scale * S
        lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.line([(px_, feet_y - 2), (px_, top)], fill=(28, 24, 18, 245), width=int(3.4 * S))
        d.line([(px_, feet_y - 2), (px_, top)], fill=(204, 174, 120, 255), width=max(1, int(1.3 * S)))
        pen = [(px_ + 1, top), (px_ + fw, top + fh * 0.42), (px_ + 1, top + fh)]
        d.polygon([(p[0] + 2 * S, p[1] + 2.4 * S) for p in pen], fill=(0, 0, 0, 120))
        d.polygon(pen, fill=accent + (255,), outline=(20, 16, 12, 240))
        d.line([(px_ + 5, top + fh * 0.16), (px_ + fw * 0.72, top + fh * 0.40)],
               fill=(255, 250, 236, 200), width=max(1, int(1.1 * S)))
        d.ellipse([(px_ - 4) * S, (top - 4.6) * S, (px_ + 4) * S, (top + 3.4) * S],
                  fill=(246, 214, 150, 255), outline=(24, 18, 10, 230))
        img.alpha_composite(lay)
    px_, py_ = int(round(x - ax)), int(round(feet_y - ay))
    img.alpha_composite(tile, (max(0, px_), max(0, py_)), (max(0, -px_), max(0, -py_)))
    rect = ((x - tile.width / 2) / S, (feet_y - tile.height) / S,
            (x + tile.width / 2) / S, feet_y / S)
    if qc is not None:
        qc.append((rect, tag or kind))
    return rect


def wake(img, cam, lon, lat, length=170, width=16, color=(224, 240, 238)):
    x, y = cam.px(lon, lat)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i, t in enumerate((0.0, 0.30, 0.60)):
        x0 = x + (width * 0.4) * S
        y0 = y - (width * 0.18) * S + i * 4 * S
        ln = length * (1 - 0.22 * i) * S
        al = int(170 - 38 * i)
        d.line([(x0, y0), (x0 + ln * 0.5, y0 - 12 * i * S + 5 * S), (x0 + ln, y0 - 3 * S)],
               fill=color + (al,), width=max(1, int((6.4 - 1.4 * i) * S)), joint="curve")
    for i in range(7):
        rx = x + (24 + i * 26) * S
        ry = y + (10 + (i % 2) * 12) * S
        d.ellipse([rx - 4.0 * S, ry - 2.0 * S, rx + 4.0 * S, ry + 2.0 * S],
                  fill=color + (150,))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.7 * S)))


def beacon(img, cam, lon, lat, accent, label, below=True, size=24, dx=0.0, qc=None, tag=""):
    """Church beacon: gold halo rings under a Civ banner with a cross."""
    x, y = cam.px(lon, lat)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dg = ImageDraw.Draw(gl)
    for rr, al in ((44, 55), (30, 85), (20, 120)):
        dg.ellipse([x - rr * S, y - rr * S, x + rr * S, y + rr * S],
                   fill=(250, 206, 128, al))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(7 * S)))
    for rr, w in ((26, 2.0), (17, 2.4)):
        d.ellipse([x - rr * S, y - rr * S, x + rr * S, y + rr * S],
                  outline=(248, 212, 142, 210), width=max(1, int(w * S)))
    d.ellipse([x - 10 * S, y - 10 * S, x + 10 * S, y + 10 * S],
              fill=(28, 24, 18, 240), outline=(250, 216, 148, 255), width=max(1, int(2.0 * S)))
    d.rectangle([x - 1.6 * S, y - 7.4 * S, x + 1.6 * S, y + 7.4 * S], fill=(252, 220, 152, 255))
    d.rectangle([x - 5.4 * S, y - 2.4 * S, x + 5.4 * S, y + 0.6 * S], fill=(252, 220, 152, 255))
    img.alpha_composite(lay)
    return banner(img, cam, lon, lat, label, (236, 196, 128), below=below, size=size,
                  dx=dx, icon="cross", qc=qc, tag=tag)


def region_label(img, cam, geom, text, lon=None, lat=None, size=54, tracking=0.42,
                 color=CREAM, alpha=0.86, tag="", qc=None):
    if lon is None:
        p = geom.representative_point()
        lon, lat = p.x, p.y
    x, y = cam.px(lon, lat)
    r = BE.paste_text(img, text, x / S, (y - size * 0.62) / S, size, CINZEL,
                      tracking=tracking, fill=color, stroke=0.9, shadow=True, alpha=alpha)
    if qc is not None:
        qc.append((r, tag or text))
    return r


def sea_label(img, text, lon, lat, cam, size=26, alpha=0.6, tracking=0.10,
              tag="", qc=None):
    x, y = cam.px(lon, lat)
    r = BE.paste_text(img, text, x / S, (y - size * 0.6) / S, size, PLAY_IT,
                      tracking=tracking, fill=(244, 234, 214), stroke=0.8, shadow=True,
                      alpha=alpha)
    if qc is not None:
        qc.append((r, tag or text))
    return r


def clash(img, cam, lon, lat, accent=(240, 200, 132), scale=1.0, tag="CLASH", qc=None):
    """Civ battle marker: small gold-rimmed disc with crossed swords + burst."""
    x, y = cam.px(lon, lat)
    r = 19 * S
    gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse([x - r * 2.4, y - r * 2.4, x + r * 2.4, y + r * 2.4],
                               fill=(255, 198, 116, 82))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(9 * S)))
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([x - r * 1.35, y - r * 1.35 + 2 * S, x + r * 1.35, y + r * 1.35 + 2 * S],
              fill=(0, 0, 0, 120))
    d.ellipse([x - r, y - r, x + r, y + r], fill=(26, 22, 18, 238),
              outline=(250, 214, 148, 255), width=max(1, int(2.0 * S)))
    # burst ticks
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        d.line([(x + math.cos(a) * r * 1.22, y + math.sin(a) * r * 1.22),
                (x + math.cos(a) * r * 1.55, y + math.sin(a) * r * 1.55)],
               fill=(250, 208, 138, 190), width=max(1, int(1.4 * S)))
    # crossed swords
    for sgn in (-1, 1):
        d.line([(x - sgn * r * 0.52, y + r * 0.60), (x + sgn * r * 0.40, y - r * 0.56)],
               fill=(255, 246, 224, 255), width=max(2, int(2.7 * S)))
        d.line([(x - sgn * r * 0.52, y + r * 0.60), (x + sgn * r * 0.40, y - r * 0.56)],
               fill=(250, 206, 136, 255), width=max(1, int(1.0 * S)))
        d.line([(x - sgn * r * 0.56, y + r * 0.34), (x - sgn * r * 0.26, y + r * 0.66)],
               fill=(240, 196, 132, 255), width=max(1, int(2.0 * S)))
    d.ellipse([x - 2.6 * S, y - 2.6 * S, x + 2.6 * S, y + 2.6 * S], fill=(252, 226, 168, 255))
    img.alpha_composite(lay)
    rr = 30 * S / S
    if qc is not None:
        qc.append(((x / S - rr, y / S - rr, x / S + rr, y / S + rr), tag))
    return (x / S - rr, y / S - rr, x / S + rr, y / S + rr)


# ------------------------------------------------------------------ cuts
CUTS = [
    dict(tag="1", stage="W", key="assyria", name="ASSYRIA", year="722 BC", year_num=-722,
         hook="NORTHERN ISRAEL FALLS", overline="THE NEO-ASSYRIAN EMPIRE",
         note="S2 광역 · 슬레이트 청색 발광 국경 · 사마리아로 진군하는 아시리아 군단"),
    dict(tag="2", stage="W", key="babylon", name="BABYLON", year="586 BC", year_num=-586,
         hook="JERUSALEM DESTROYED", overline="THE NEO-BABYLONIAN EMPIRE",
         note="S2 광역 · 라피스 국경(유다 포함) · 예루살렘 공성과 전투 표식"),
    dict(tag="3", stage="W", key="persia", name="PERSIA", year="539 BC", year_num=-539,
         hook="CYRUS SENDS THE EXILES HOME", overline="THE ACHAEMENID EMPIRE",
         note="S2 광역 · 티리안 퍼플 국경 · 바빌론에서 예루살렘으로 돌아오는 귀환민"),
    dict(tag="4", stage="M", key="rome", name="PAUL'S MISSION", year="AD 49", year_num=49,
         hook="FROM ANTIOCH TO CORINTH", overline="THE ROMAN WORLD IN AD 49", name_max=820.0,
         scrim=30.0, fog=212.0,
         note="지중해(MED) · 로마 와인색 국경 · 갤리선 항적 + 사도 + 교회 비컨"),
]


def cut(c):
    stage = c["stage"]
    cam = CAMS[stage]
    base = base_plate(stage)
    img = base["img"].copy()
    qc: list = []
    accent = COL[c["key"]]["br"]
    key = c["key"]

    if key == "assyria":
        _, g = BD.load("assyria_722")
        territory(img, base, cam, g, key, alpha=105)
        BE.rivers_on_top(img, cam, alpha=150)
        camp = [(43.15, 36.36), (41.6, 35.7), (39.4, 34.9), (37.3, 33.9),
                (36.2, 33.2), (35.35, 32.42)]
        route(img, cam, camp, chevrons=3)
        unit(img, cam, "army", 39.55, 34.86, accent, 0.86, 0.2, pennant=True,
             deep=COL[key]["dk"], wash=COL[key]["wa"], tag="ARMY-A", qc=qc)
        banner(img, cam, 35.19, 32.28, "SAMARIA", accent, size=24, dx=150, qc=qc)
        banner(img, cam, 35.2137, 31.7683, "JERUSALEM", accent, capital=True,
               below=True, size=24, dx=-56, qc=qc)
        banner(img, cam, 43.15, 36.36, "NINEVEH", accent, size=22, below=True, dx=34, qc=qc)
        region_label(img, cam, g, "ASSYRIA", 41.6, 32.15, size=44, qc=qc)
        sea_label(img, "Arabian Desert", 40.6, 27.4, cam, size=26, alpha=0.36, tag="ARABIA", qc=qc)
    elif key == "babylon":
        _, g = BD.load("babylon_586")
        territory(img, base, cam, g, key, alpha=102)
        BE.rivers_on_top(img, cam, alpha=150)
        camp = [(44.42, 32.54), (42.2, 32.9), (39.6, 32.6), (37.2, 32.0),
                (35.9, 31.75), (35.34, 31.79)]
        route(img, cam, camp, chevrons=3)
        unit(img, cam, "army", 42.60, 32.75, accent, 0.86, 0.15, pennant=True,
             deep=COL[key]["dk"], wash=COL[key]["wa"], tag="ARMY-A", qc=qc)
        clash(img, cam, 35.40, 32.50, scale=0.26, qc=qc)
        banner(img, cam, 44.42, 32.54, "BABYLON", accent, size=23, dx=104, qc=qc)
        banner(img, cam, 35.2137, 31.7683, "JERUSALEM", accent, capital=True,
               below=True, size=24, qc=qc)
        region_label(img, cam, g, "BABYLONIA", 41.5, 36.0, size=46, qc=qc)
        sea_label(img, "Arabian Desert", 40.6, 27.4, cam, size=26, alpha=0.36, tag="ARABIA", qc=qc)
    elif key == "persia":
        _, gp = BD.load("persia_539")
        _, gb = BD.load("babylon_586")
        g = unary_union([gp, gb])
        territory(img, base, cam, g, key, alpha=84)
        BE.rivers_on_top(img, cam, alpha=150)
        # the road home (bright)
        route(img, cam, [(44.42, 32.54), (42.2, 32.95), (39.4, 32.7), (37.0, 32.1),
                         (35.35, 31.82)], dashed=True, head=26, chevrons=0)
        unit(img, cam, "people", 42.20, 33.15, (222, 168, 96), 0.92, 0.3, ring_scale=1.05,
             wash=(158, 112, 62), deep=(86, 54, 26), tag="PEOPLE-A", qc=qc)
        unit(img, cam, "people", 38.10, 33.00, (222, 168, 96), 0.80, 0.65, ring_scale=0.95,
             wash=(158, 112, 62), deep=(86, 54, 26), tag="PEOPLE-B", qc=qc)
        banner(img, cam, 35.2137, 31.7683, "JERUSALEM", accent, capital=True,
               below=True, size=24, qc=qc)
        banner(img, cam, 44.42, 32.54, "BABYLON", accent, size=23, dx=104, qc=qc)
        region_label(img, cam, g, "PERSIA", 43.3, 37.15, size=54, qc=qc)
        sea_label(img, "Arabian Desert", 40.6, 27.4, cam, size=26, alpha=0.36, tag="ARABIA", qc=qc)
    elif key == "rome":
        _, g = BD.load("rome_100")
        territory(img, base, cam, g, key, alpha=84)
        BE.rivers_on_top(img, cam, alpha=140)
        route(img, cam, [(36.16, 36.2), (35.5, 35.3), (33.6, 34.75), (31.9, 34.6),
                         (29.6, 34.75), (27.0, 35.5), (24.6, 36.6), (23.1, 37.72)],
              dashed=True, head=26, chevrons=0)
        wake(img, cam, 31.05, 34.93, length=104, width=13)
        unit(img, cam, "apostle_sea", 29.55, 34.92, (232, 194, 126), 0.98, 0.1,
             ring=False, wash=(150, 116, 66), deep=(74, 54, 28), tag="GALLEY", qc=qc)
        unit(img, cam, "apostle_land", 33.52, 35.16, (232, 194, 126), 0.86, 0.4,
             wash=(150, 116, 66), deep=(74, 54, 28), tag="APOSTLE", qc=qc)
        beacon(img, cam, 36.16, 36.2, (236, 196, 128), "ANTIOCH", dx=-26, qc=qc)
        beacon(img, cam, 22.93, 37.94, (236, 196, 128), "CORINTH", dx=14, qc=qc)
        sea_label(img, "Mare Nostrum", 26.4, 31.4, cam, size=30, alpha=0.55, qc=qc)

    header_fog(img, alpha=c.get("fog", 150.0), y0=560.0)
    hrects = header(img, c["name"], c["year"], c["hook"], accent,
                    overline=c["overline"], name_max=c.get("name_max", 980.0),
                    scrim=c.get("scrim", 52.0))
    trects = timeline(img, c["year_num"])
    top_rects = [(r, f"HEADER{i + 1}") for i, r in enumerate(hrects)]
    top_rects += [(r, f"TIMELINE{i + 1}") for i, r in enumerate(trects)]
    rest = list(qc)
    bad = []
    for i in range(len(rest)):
        for j in range(i + 1, len(rest)):
            a, b = rest[i][0], rest[j][0]
            if not (a[2] <= b[0] + 2 or a[0] >= b[2] - 2 or a[3] <= b[1] + 2 or a[1] >= b[3] - 2):
                bad.append((rest[i][1], rest[j][1]))
    for a, ta in rest:
        for b, tb in top_rects:
            if not (a[2] <= b[0] + 2 or a[0] >= b[2] - 2 or a[3] <= b[1] + 2 or a[1] >= b[3] - 2):
                bad.append((ta, tb))
    allr = top_rects + rest
    info = dict(tag=c["tag"], overlaps=bad,
                rects=[(t, [round(v, 1) for v in r]) for r, t in allr])
    return img.convert("RGB"), info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="sheet", choices=["cut", "sheet", "all"])
    ap.add_argument("n", nargs="?", type=int, default=0)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    if a.what in ("cut", "all"):
        idx = [a.n - 1] if a.what == "cut" else range(len(CUTS))
        for i in idx:
            img, info = cut(CUTS[i])
            p = OUT / f"civ_cut{CUTS[i]['tag']}.png"
            img.save(p)
            print(p, img.size, "overlaps:", info["overlaps"])
            (OUT / f"civ_cut{CUTS[i]['tag']}.json").write_text(json.dumps(info, indent=1))
    if a.what in ("sheet", "all"):
        import civ_sheet_build as B
        B.build()


if __name__ == "__main__":
    main()


def banner_ggt(img, cam, lon, lat, text, accent, size=27.0, dx=0.0, below=False,
               tracking=0.14, stroke=3.4, qc=None, tag=""):
    """GeoGlobeTales·Histomex 식 **박스 없는 지명** — 지도 위에 글자만 얹는다.

    2026-11-24 사용자 지시: "JERUSALEM 같은 지역명도 검은 박스 빼고, 지도 위에 대문자
    디스플레이/세리프 볼드 + 두꺼운 다크 스트로크(3~4px) + 드롭 섀도우로".

      · 대문자 Cinzel Bold(세리프 디스플레이) + 자간 0.14
      · 크림 잉크 + 3.4px 먹 스트로크 + 4px 아래 드롭 섀도우 → 어떤 지형 위에서도 읽힌다
      · 앵커에는 작은 다이아몬드 점 하나 (배너·박스 없음)
      · 라벨이 앵커에서 옆으로 밀렸을 때만 가는 지시선

    반환: 잉크 사각형(스트로크 포함, 1080 그리드) — 대비 실측·겹침 검사가 이 사각형을 쓴다.
    """
    x, y = cam.px(lon, lat)
    x, y = x / S, y / S
    txt = (text or "").upper()
    tw, th, _ = BE.measure(txt, size, CINZEL, tracking)
    cx = x + dx
    ink_top = (y + 30.0) if below else (y - 30.0 - th)
    x0, x1 = cx - tw / 2.0, cx + tw / 2.0
    # --- 지시선 (밀린 경우에만) — 박스 대신 얇은 선 하나
    if abs(dx) > 18.0:
        px = max(x0 + 10, min(x1 - 10, x))
        y_bar = ink_top + 2 if below else ink_top + th - 1
        lay0 = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        d0 = ImageDraw.Draw(lay0)
        d0.line([(x, y - (10 if below else -10)), (px, y_bar)], fill=(10, 12, 16, 150),
                width=max(1, int(3.0 * S)))
        d0.line([(x, y - (10 if below else -10)), (px, y_bar)], fill=accent + (170,),
                width=max(1, int(1.4 * S)))
        img.alpha_composite(lay0)
    # --- 앵커 점 (다이아몬드)
    lay1 = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(lay1)
    dd = 4.6
    d1.polygon([((x) * S, (y - dd) * S), ((x + dd) * S, y * S),
                (x * S, (y + dd) * S), ((x - dd) * S, y * S)],
               fill=accent + (245,), outline=(10, 12, 16, 225))
    d1.ellipse([(x - 1.5) * S, (y - 1.5) * S, (x + 1.5) * S, (y + 1.5) * S],
               fill=(252, 248, 238, 235))
    img.alpha_composite(lay1)
    # --- 지명 (박스 없음 · 스트로크 + 드롭 섀도우)
    f = ImageFont.truetype(CINZEL, max(6, int(size * S)))
    lay = BE.A.text_layer(txt, f, tracking * size * S, (250, 246, 236, 255),
                          stroke=max(2, int(round(stroke * S))),
                          stroke_fill=(8, 10, 14, 240),
                          shadow=((0, int(round(3.6 * S))), int(round(9.0 * S)),
                                  (0, 0, 0), 205))
    bb1 = f.getbbox(txt)[1]
    BE.A.paste_layer(img, lay, cx * S - lay["ox"] - tw * S / 2,
                     ink_top * S - lay["oy"])
    rect = (x0 - 3.0, ink_top - 3.0, x1 + 3.0, ink_top + th + 3.0)
    if qc is not None:
        qc.append((rect, tag or txt))
    return rect
