#!/usr/bin/env python3
"""FlipCut flag timelapse — motion prototype (25–30 s).

Extends the 4-cut flag-fill concept (`render_flag.py`) into one fixed-camera
timelapse with three additions asked for by the owner:

  1. the satellite relief is burnt into the flag fill (multiply + dark-band
     wash, 22 % strength) so mountains and shading survive under the colour;
  2. territory names sit on the visual centre of the territory (pole of
     inaccessibility) with a heavy ink outline and drop shadow, free to cross
     the flag's colour bands; the tiny bottom credit is gone;
  3. smooth motion: one camera (zero pan), odometer year roll, directional
     dissolve between eras, the 28 Sep 1939 line drawing on, and the 1939
     border kept as a dashed ghost in 1945.

    python3 anim_flag.py build                    # plates + label layout + masks
    python3 anim_flag.py still 4.0 out.png        # one 1080x1920 frame
    python3 anim_flag.py mp4 0 9.4 seg.mp4        # segment (raw -> x264)
    python3 anim_flag.py frames 0 9.4 dir/        # qc stills every 0.5 s
"""
from __future__ import annotations

import gc
import json
import math
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import LineString, Point, box
from shapely.ops import polylabel

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo  # noqa: E402
import render as R  # noqa: E402
import render_flag as F  # noqa: E402

S = F.S
CW, CH = F.CW, F.CH
W, H = F.W, F.H
FPS = 30
DUR = 28.0
FFMPEG = "/workspace/bin/ffmpeg"

WORK = HERE / "anim_flag"
PLATES = WORK / "plates"
FRAMES = WORK / "frames"
for p in (WORK, PLATES, FRAMES):
    p.mkdir(parents=True, exist_ok=True)

FONT = F.FONT
MONT_BLACK, MONT_B, MONT_SB, MONT_M = F.MONT_BLACK, F.MONT_B, F.MONT_SB, F.MONT_M
CREAM = (252, 247, 238)
INK = (14, 11, 9)

# ------------------------------------------------------------------ timeline
ACTS = [
    dict(year=1795, t0=0.00, t1=6.00, kicker="THIRD PARTITION",
         sub="Poland is erased from the map"),
    dict(year=1918, t0=9.40, t1=13.20, kicker="INDEPENDENCE",
         sub="123 years later, it returns"),
    dict(year=1939, t0=16.80, t1=20.80, kicker="INVADED AND DIVIDED",
         sub="Germany and the USSR divide it"),
    dict(year=1945, t0=24.20, t1=DUR, kicker="NEW BORDERS",
         sub="The border moves west"),
]
TRANS = [
    dict(t0=6.00, t1=9.40, a=1795, b=1918, kind="radial", band=0.18, pmax=1.30),
    dict(t0=13.20, t1=16.80, a=1918, b=1939, kind="twofront", band=0.16, pmax=1.26),
    dict(t0=20.80, t1=24.20, a=1939, b=1945, kind="west", band=0.18, pmax=1.30),
]
LABELS = {
    1795: dict(names=["PRUSSIA", "RUSSIA", "AUSTRIA"],
               t_in={"PRUSSIA": 1.30, "RUSSIA": 1.55, "AUSTRIA": 1.80},
               t_out={"PRUSSIA": 5.72, "RUSSIA": 5.72, "AUSTRIA": 5.72}),
    1918: dict(names=["POLAND"], t_in={"POLAND": 9.95}, t_out={"POLAND": 13.05}),
    1939: dict(names=["GERMANY", "USSR"], t_in={"GERMANY": 17.30, "USSR": 17.52},
               t_out={"GERMANY": 20.62, "USSR": 20.62}),
    1945: dict(names=["POLAND"], t_in={"POLAND": 24.78}, t_out={"POLAND": 99.0}),
}
FADE = 0.40
TREATY_DRAW = (17.45, 18.70)          # 28 Sep 1939 line draws north -> south
SUBS = [(0.78, 5.80, 0), (9.45, 13.28, 1), (17.02, 21.58, 2), (24.32, 27.58, 3)]
YEAR_INK_TOP = 209.0 * S              # measured off the 4-cut stills
BRAND_INK_TOP = 104.0 * S
KICK_GAP = 26.0 * S
SUB_Y = 1538.0 * S
SCALE_Y = 1800.0 * S
RELIEF_K, RELIEF_DARK, RELIEF_BLUR = 0.20, 0.10, 6.0


# ------------------------------------------------------------------ helpers
def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def smoothstep(a, b, x):
    if a == b:
        return 1.0 if x >= b else 0.0
    return ease((x - a) / (b - a))


def lum(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def tracked(d, xy, text, font, fill, tracking=0.0, stroke=0, stroke_fill=None, anchor="la"):
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * max(0, len(text) - 1)
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    for ch, wd in zip(text, widths):
        d.text((x, y), ch, font=font, fill=fill, anchor="la",
               stroke_width=stroke, stroke_fill=stroke_fill)
        x += wd + tracking
    return total


def text_layer(text, font, tracking, fill, stroke=0, stroke_fill=None, shadow=None,
               anchor="la", pad=26):
    """Cropped RGBA of a line; returns img + the ink box offset inside the crop."""
    probe = ImageDraw.Draw(Image.new("L", (8, 8)))
    widths = [probe.textlength(ch, font=font) for ch in text]
    tw = sum(widths) + tracking * max(0, len(text) - 1)
    bb = font.getbbox(text)
    ink_w, ink_h = tw, bb[3] - bb[1]
    M = int(pad + stroke + (math.hypot(*shadow[0]) + shadow[1] * 2 if shadow else 0)) + 4
    lw, lh = int(math.ceil(ink_w)) + 2 * M, int(ink_h) + 2 * M
    ox = M
    oy = M - bb[1]                       # ink top lands on M
    lay = Image.new("RGBA", (lw, lh), (0, 0, 0, 0))
    if shadow:
        (dx, dy), blur, col, alpha = shadow
        sh = Image.new("L", (lw, lh), 0)
        tracked(ImageDraw.Draw(sh), (ox + dx, oy + dy), text, font, 255, tracking, stroke, 255)
        sh = sh.filter(ImageFilter.GaussianBlur(blur))
        sh = sh.point(lambda v: int(v * alpha / 255))
        im = Image.new("RGBA", (lw, lh), col + (0,))
        im.putalpha(sh)
        lay = Image.alpha_composite(lay, im)
    d = ImageDraw.Draw(lay)
    tracked(d, (ox, oy), text, font, fill, tracking, stroke, stroke_fill)
    # ink box inside the crop: ink starts at ox-? the stroked text widens by `stroke`
    return dict(img=lay, ox=ox - stroke, oy=oy, w=int(round(ink_w)) + 2 * stroke,
                h=int(round(ink_h)))


def paste_layer(frame, lay, x, y, alpha=1.0):
    if alpha <= 0.004:
        return
    img = lay["img"]
    if alpha < 0.996:
        img = img.copy()
        img.putalpha(img.getchannel("A").point(lambda v: int(v * alpha)))
    frame.paste(img, (int(round(x)), int(round(y))), img)


# ------------------------------------------------------------------ plates
def relief_shade(base_rgb, y0, y1, x0, x1, mask_crop):
    """Relief shade normalised on the territory's own terrain, not on the crop.

    The crop includes sea and bright neighbours; normalising on all of it pushed
    the white band under the clip floor and flattened exactly the relief this
    feature is for. The median of the masked territory keeps the full ±range.
    """
    bl = lum(base_rgb[y0:y1, x0:x1].astype(np.float32))
    im = Image.fromarray(np.clip(bl, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.MedianFilter(5))          # kill tile speckle first
    blur = RELIEF_BLUR * S
    bl = np.asarray(im.filter(ImageFilter.GaussianBlur(blur))).astype(np.float32)
    inside = np.asarray(mask_crop)[: bl.shape[0], : bl.shape[1]] > 128
    vals = bl[inside] if inside.any() else bl.ravel()
    lo, hi = (float(np.percentile(vals, 2)), float(np.percentile(vals, 98)))
    if hi - lo < 1e-6:
        return np.ones_like(bl)
    # 0 = deepest valley, 1 = sunlit ridge. The flag is lit by that terrain:
    # full colour on ridges, up to RELIEF_K darker in shadow (multiply can only
    # darken a white band — a centred 1±k mapping clips half the relief away).
    return np.clip((bl - lo) / (hi - lo), 0.0, 1.0)


def flag_fill_relief(img, geom, w, name, base_rgb):
    """Masked flag + drop shadow + crisp rim, with the relief burnt into it."""
    mask = Image.new("L", (CW, CH), 0)
    F.draw_mask(mask, geom, clip=w.land)
    if not mask.getbbox():
        return None
    x0, y0, x1, y1 = mask.getbbox()
    core = F.core_rows(mask)
    spec = F.FLAG_SPEC.get(name, {})
    plate, core = F.flag_plate(name, (x0, y0, x1, y1), strip=spec.get("strip"), core=core)

    pa = np.asarray(plate).astype(np.float32)
    ba = base_rgb[y0:y1, x0:x1].astype(np.float32)
    shade = relief_shade(base_rgb, y0, y1, x0, x1,
                         mask.crop((x0, y0, x1, y1)))[..., None]
    out = pa * (1.0 - RELIEF_K * (1.0 - shade))
    fl = lum(pa)[..., None] / 255.0
    wd = RELIEF_DARK * (1.0 - fl) * 255.0        # multiply cannot shade black
    out = out * (1.0 - wd / 255.0) + ba * (wd / 255.0)
    out = np.clip(out, 0, 255).astype(np.uint8)

    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    lay.paste(Image.fromarray(out), (x0, y0))
    lay.putalpha(mask)

    sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sh.paste((6, 6, 8, 165), (0, 0), mask.filter(ImageFilter.GaussianBlur(10 * S))
             .point(lambda v: int(v * 0.66)))
    sh = sh.transform(sh.size, Image.AFFINE, (1, 0, 0, 0, 1, -8 * S), resample=Image.BICUBIC)
    img.alpha_composite(sh)
    img.alpha_composite(lay)

    er = mask.filter(ImageFilter.MinFilter(9))
    rim = ImageChops.subtract(mask, er)
    dark = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dark.paste((0, 0, 0, 255), (0, 0), rim.point(lambda v: int(v * 0.30)))
    img.alpha_composite(dark)

    ol = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ol)
    clipped = geom.intersection(w.land)
    for g in getattr(clipped, "geoms", [clipped]):
        if g.geom_type != "Polygon":
            continue
        ring = F.CAM.ring(g.exterior.coords)
        d.line(ring + [ring[0]], fill=(8, 6, 5, 255), width=int(4.0 * S), joint="curve")
        d.line(ring + [ring[0]], fill=(255, 253, 244, 165), width=max(1, int(1.6 * S)), joint="curve")
        for r in g.interiors:
            ri = F.CAM.ring(r.coords)
            d.line(ri + [ri[0]], fill=(8, 6, 5, 255), width=int(2.4 * S), joint="curve")
    img.alpha_composite(ol)
    return mask, core


def ghost_1939(img, w):
    gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    for coords in [list(g.exterior.coords) for g in getattr(w.pol38, "geoms", [w.pol38])]:
        ln = LineString(coords).intersection(w.land)
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type == "LineString" and part.length > 0.04:
                F.draw_dash_local(gl, list(part.coords), F.GHOST + (150,), width=3, dash=(20, 14))
    img.alpha_composite(gl)


def build_plate(year, w, base, base_rgb):
    img = base.copy()
    img.alpha_composite(F.coast_layer(w))
    src = {1795: 1800, 1918: 1938, 1939: 1938, 1945: 1945}[year]
    img.alpha_composite(F.neighbour_borders(w, src))

    if year == 1795:
        und = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        um = Image.new("L", (CW, CH), 0)
        F.draw_mask(um, w.commonwealth, clip=w.land)
        und.paste((12, 10, 8, 255), (0, 0), um)
        img.alpha_composite(und)

    masks = {}
    for name, geom, flag in F.targets_for(year, w):
        got = flag_fill_relief(img, geom, w, flag, base_rgb)
        if got is None:
            print("  ! no fill", year, name)
            continue
        mask, core = got
        mask.save(WORK / "plates" / f"mask_{year}_{name}.png")
        masks[name] = dict(mask=f"mask_{year}_{name}.png",
                           geom_px=(geom.intersection(F.FRAME).intersection(w.land)))
    if year == 1945:
        ghost_1939(img, w)
    img.alpha_composite(F.top_scrim())
    return img.convert("RGB"), masks


# ------------------------------------------------------------------ labels
def place_center(img, geom, w, mask, name, max_size=112 * S, taken=(), bias=None):
    """Name on the territory's visual centre, free to cross the flag's bands.

    bias = (dx, dy) in 1080-frame px: nudge the anchor off the visual centre so
    a name can be pulled clear of a border seam (1795 AUSTRIA, 1939 halves).
    """
    gpx = F.geom_px(geom.intersection(F.FRAME).intersection(w.land))
    if gpx.is_empty:
        return None
    parts = [p for p in F._parts(gpx) if p.geom_type == "Polygon" and p.area > 900]
    if not parts:
        return None
    main = max(parts, key=lambda q: q.area)
    # visual centre = area centroid of the visible territory; the pole of
    # inaccessibility only as a fallback when the centroid falls outside it
    c = main.centroid
    pt = c if main.contains(c) else polylabel(main, tolerance=1.0)
    if bias:
        cand = Point(pt.x + bias[0] * S, pt.y + bias[1] * S)
        if main.contains(cand):
            pt = cand
    rad = pt.distance(main.exterior)
    strip = main.intersection(box(0, pt.y - 3, CW, pt.y + 3))
    chord = (strip.bounds[2] - strip.bounds[0]) if not strip.is_empty else 1.0
    max_h = 1.95 * rad
    max_w = 0.94 * chord
    size = F.fit_font(name, max_size, max_h, max_w)
    arr = np.asarray(mask)
    rgb = np.asarray(img.convert("RGB")).astype(np.int16)
    patch = rgb[max(0, int(pt.y) - 16):int(pt.y) + 16, max(0, int(pt.x) - 16):int(pt.x) + 16]
    bg = float(lum(patch.astype(np.float32)).mean()) if patch.size else 0.0
    mode = "cream" if bg <= 135 else "ink"

    for scale in (1.0, 0.95, 0.90, 0.84, 0.78, 0.72, 0.66, 0.60, 0.54):
        sz = size * scale
        f = ImageFont.truetype(MONT_BLACK, int(sz))
        tr = F.TRACK_EM * sz
        if mode == "cream":
            stroke = max(3, int(round(sz * 0.075)))
            fill_t, stroke_t = CREAM + (255,), (10, 8, 6, 255)
        else:
            stroke = max(2, int(round(sz * 0.045)))
            fill_t, stroke_t = (22, 18, 14, 255), (252, 248, 238, 235)
        tw, (t, b) = F.metrics(name, f, tr)
        ih = b - t
        for frac in (0.0, -0.10, 0.10, -0.20, 0.20, -0.30, 0.30):
            for fdx in (0.0, -0.08, 0.08, -0.16, 0.16):
                cx = pt.x + fdx * chord
                cy = pt.y + frac * 2 * rad
                x0 = cx - tw / 2
                ink = (x0, cy - ih / 2, x0 + tw, cy + ih / 2)
                if ink[0] < F.MARGIN or ink[1] < 500 * S or ink[2] > CW - F.MARGIN:
                    continue
                if ink[3] > 1470 * S:
                    continue
                # ink must sit mostly on its own territory (terrain crossing is fine)
                mx0, my0 = int(max(0, ink[0])), int(max(0, ink[1]))
                mx1, my1 = int(min(CW, ink[2])), int(min(CH, ink[3]))
                sub = arr[my0:my1, mx0:mx1]
                inside = float((sub == 255).mean()) if sub.size else 0.0
                if inside < 0.86:
                    continue
                # fill colour from the band the letters actually sit on: cream
                # (ink-keyed) unless white/yellow takes more than 60 % of the ink
                lit = lum(rgb[my0:my1, mx0:mx1].astype(np.float32))
                bright = float((lit > 175).mean()) if lit.size else 0.0
                mode = "ink" if bright > 0.60 else "cream"
                if any(F._hit(ink, o) for o in taken):
                    continue
                return dict(name=name, mode=mode, size=sz / S, track=tr,
                            ink=(ink[0] / S, ink[1] / S, ink[2] / S, ink[3] / S),
                            center=(cx / S, cy / S), pole=(pt.x / S, pt.y / S),
                            inside=round(inside, 3), bg=round(bg, 1), stroke=stroke,
                            font=int(sz))
    return None


def build_labels(w, plates, masks_by_year):
    out = {}
    for act in ACTS:
        year = act["year"]
        img = plates[year].convert("RGBA")
        placed, taken = [], []
        geoms = {n: g for n, g, f in F.targets_for(year, w)}
        for name in LABELS[year]["names"]:
            geom = geoms[name]
            mask = masks_by_year[year][name]
            rec = place_center(img, geom, w, mask, name, taken=taken)
            if rec is None:
                print("  ! label placement failed", year, name)
                continue
            lay = text_layer(name, ImageFont.truetype(MONT_BLACK, rec["font"]), rec["track"],
                             (250, 246, 238, 255) if rec["mode"] == "cream" else (22, 18, 14, 255),
                             stroke=rec["stroke"],
                             stroke_fill=(10, 8, 6, 255) if rec["mode"] == "cream" else (252, 248, 238, 235),
                             shadow=((0, int(4 * S)), 7 * S, (0, 0, 0), 155))
            rec["layer"] = lay
            if name == "USSR":
                emb = place_emblem(img, mask, rec)
                if emb:
                    rec["emblem"] = emb
            placed.append(rec)
            taken.append(rec["ink"])
        out[year] = placed
    return out


def place_emblem(img, mask, rec):
    arr = np.asarray(mask)
    emb = F.ussr_emblem()
    w0, h0 = emb.size
    size = int(min((rec["ink"][2] - rec["ink"][0]) * S * 0.42, 120 * S))
    if size < 12:
        return None
    nw = int(round(w0 * size / h0))
    e = emb.resize((nw, size), Image.LANCZOS)
    cx = (rec["ink"][0] + rec["ink"][2]) / 2 * S
    top = rec["ink"][1] * S
    for gap in (16, 12, 22, 30, 8):
        cy = top - gap * S - size / 2
        b = (cx - nw / 2, cy - size / 2, cx + nw / 2, cy + size / 2)
        x0, y0, x1, y1 = [int(round(v)) for v in b]
        if x0 < 0 or y0 < 0 or x1 > CW or y1 > CH:
            continue
        if (arr[y0:y1, x0:x1] == 255).mean() > 0.98:
            return dict(layer=e, box=tuple(v / S for v in b))
    return None


# ------------------------------------------------------------------ year roll
_od = {}


def odometer():
    if _od:
        return _od
    font = ImageFont.truetype(MONT_BLACK, int(252 * S))
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    widths = {c: d.textlength(c, font=font) for c in "0123456789"}
    bb = font.getbbox("8")
    slot_h = bb[3] - bb[1]
    slot_w = int(round(sum(widths.values()) / 10 + 3 * S))
    digs = {}
    for c in "0123456789":
        im = Image.new("RGBA", (slot_w, slot_h), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        x = (slot_w - widths[c]) / 2
        dd.text((x, -bb[1]), c, font=font, fill=(255, 255, 255, 255), anchor="la")
        digs[c] = im
    _od.update(font=font, slot_w=slot_w, slot_h=slot_h, digs=digs,
               ink_off=bb[1], track=3 * S)
    return _od


def year_layer(value, prev_value, fade=1.0):
    """The year at its true value, with a vertical motion blur while it counts.

    A wheel that turns per digit garbles the number at 35+ years a second (the
    units roll is mid-turn on every frame); drawing the real digits and blurring
    the whole block by the frame's change reads as a smooth count and never
    shows a year that did not happen.
    """
    o = odometer()
    sw, sh = o["slot_w"], o["slot_h"]
    n = int(round(value))
    canvas = Image.new("RGBA", (sw * 4, sh), (0, 0, 0, 0))
    for i, p in enumerate((3, 2, 1, 0)):
        d = int((n // (10 ** p)) % 10)
        canvas.alpha_composite(o["digs"][str(d)], (i * sw, 0))
    blur = min(5 * S, abs(value - prev_value) * 2.4) * (1.0 if fade > 0 else 0.0)
    if blur > 0.4:
        canvas = canvas.filter(ImageFilter.GaussianBlur(blur))

    total = sw * 4
    out = Image.new("RGBA", (total + 140, sh + 140), (0, 0, 0, 0))
    a = canvas.getchannel("A")
    g0 = a.filter(ImageFilter.GaussianBlur(12 * S)).point(lambda v: int(v * 0.85))
    glow = Image.new("L", (total + 140, sh + 140), 0)
    glow.paste(g0, (70, 70))
    gl = Image.new("RGBA", (total + 140, sh + 140), (3, 6, 9, 255))
    gl.putalpha(glow)
    out.alpha_composite(gl)
    out.alpha_composite(canvas, (70, 70))
    return dict(img=out, ink=(70, 70, 70 + total, 70 + sh), width=total)


def draw_year(frame, value, prev, fade=0.0, alpha=1.0):
    lay = year_layer(value, prev, fade)
    x = (CW - lay["width"]) / 2 - 70
    y = YEAR_INK_TOP - 70
    paste_layer(frame, dict(img=lay["img"], ox=0, oy=0), x, y, alpha)
    return tuple(round(v / S, 1) for v in
                 (x + 70, y + 70, x + 70 + lay["width"], y + 70 + odometer()["slot_h"]))


# ------------------------------------------------------------------ frames
_cache = {}


def text(text, fontp, size, tracking, fill, stroke, stroke_fill, shadow=None):
    key = (text, fontp, size, tracking, fill, stroke, stroke_fill, shadow)
    if key not in _cache:
        if len(_cache) > 30:
            _cache.clear()
        _cache[key] = text_layer(text, ImageFont.truetype(fontp, int(size)), tracking,
                                 fill, stroke, stroke_fill, shadow)
    return _cache[key]


_plates = {}
_masks = {}
_bare = {}


def bare_plate():
    if "img" not in _bare:
        _bare["img"] = Image.open(PLATES / "bare.png").convert("RGB")
    return _bare["img"]


def plate_rgb(year):
    if year not in _plates:
        if len(_plates) >= 2:
            _plates.clear()
            gc.collect()
        _plates[year] = np.asarray(Image.open(PLATES / f"plate_{year}.png").convert("RGB"))
    return _plates[year]


def trans_at(t):
    for tr in TRANS:
        if tr["t0"] - 1e-9 <= t <= tr["t1"] + 1e-9:
            return tr
    return None


def act_at(t):
    cur = ACTS[0]
    for a in ACTS:
        if t >= a["t0"] - 1e-9:
            cur = a
    return cur


def year_at(t):
    tr = trans_at(t)
    if tr is None:
        return float(act_at(t)["year"]), float(act_at(t)["year"])
    u = (t - tr["t0"]) / (tr["t1"] - tr["t0"])
    v = ease(min(1.0, max(0.0, (u - 0.14) / 0.70)))
    step = 1.0 / FPS / (tr["t1"] - tr["t0"])
    v_prev = ease(min(1.0, max(0.0, (u - step - 0.14) / 0.70)))
    return (tr["a"] + (tr["b"] - tr["a"]) * v, tr["a"] + (tr["b"] - tr["a"]) * v_prev)


def mask_for(tr, p):
    """Directional dissolve mask, computed small and upscaled (smooth by design)."""
    gw, gh = CW // 4, CH // 4
    xs = (np.arange(gw, dtype=np.float32) + 0.5) / gw
    if tr["kind"] == "west":
        m = np.clip((p - xs[None, :]) / tr["band"], 0, 1)
        m = np.broadcast_to(m, (gh, gw))
    elif tr["kind"] == "twofront":
        v = np.abs(xs - 0.5)[None, :]
        m = np.broadcast_to(np.clip((p - v) / tr["band"], 0, 1), (gh, gw))
    else:  # radial from Warsaw: the country returns outward
        wx, wy = F.CAM.px(21.01, 52.23)
        ys = (np.arange(gh, dtype=np.float32) + 0.5) / gh
        d = np.sqrt(((xs[None, :] * CW - wx) / CW) ** 2 + ((ys[:, None] * CH - wy) / CH) ** 2)
        d = d / d.max()
        m = np.clip((p - d) / tr["band"], 0, 1)
    im = Image.fromarray((m * 255).astype(np.uint8)).resize((CW, CH), Image.BILINEAR)
    return np.asarray(im)


def map_frame(t):
    tr = trans_at(t)
    if tr is None:
        return plate_rgb(act_at(t)["year"]).copy()
    A, B = plate_rgb(tr["a"]), plate_rgb(tr["b"])
    u = ease((t - tr["t0"]) / (tr["t1"] - tr["t0"]))
    drain = smoothstep(0.0, 0.22, u) if tr["kind"] == "radial" else 0.0
    pos = u if tr["kind"] != "radial" else max(0.0, (u - 0.05) / 0.95)
    M = mask_for(tr, pos * tr["pmax"]).astype(np.int32)[..., None]
    out = np.empty_like(A)
    bare = np.asarray(bare_plate()) if drain > 0.001 else None
    dfade = int(round(drain * 255))
    for y0 in range(0, CH, 480):
        y1 = min(CH, y0 + 480)
        a = A[y0:y1].astype(np.int32)
        if bare is not None:
            z = bare[y0:y1].astype(np.int32)
            a = a + ((z - a) * dfade) // 255
        b = B[y0:y1].astype(np.int32)
        out[y0:y1] = (a + ((b - a) * M[y0:y1]) // 255).astype(np.uint8)
    return out


def label_alpha(year, name, t):
    spec = LABELS[year]
    tin, tout = spec["t_in"][name], spec["t_out"][name]
    return max(0.0, min(1.0, smoothstep(tin - FADE, tin, t) * (1 - smoothstep(tout - FADE, tout, t))))


def treaty_progress(t):
    a, b = TREATY_DRAW
    if t <= a:
        return 0.0
    if t >= b:
        return 1.0
    return ease((t - a) / (b - a))


def frame(t, boxes=None):
    arr = map_frame(t)
    img = Image.fromarray(arr).convert("RGB")
    del arr
    if boxes is None:
        boxes = {}

    # ---- opening: black -> bare map -> the flags soak into the terrain
    if t < 1.20:
        if t < 0.50:
            img = Image.blend(Image.new("RGB", (CW, CH), (0, 0, 0)), bare_plate(),
                              ease(t / 0.50))
        else:
            img = Image.blend(bare_plate(), img, ease((t - 0.50) / 0.65))

    # ---- odometer year
    title_a = smoothstep(0.22, 0.95, t)
    yv, yp = year_at(t)
    if trans_at(t) is None:
        yv = yp = float(act_at(t)["year"])
        fade = 0.0
    else:
        tr_ = trans_at(t)
        u_ = (t - tr_["t0"]) / (tr_["t1"] - tr_["t0"])
        fade = smoothstep(0.02, 0.16, u_) * (1 - smoothstep(0.80, 0.95, u_))
    boxes["year"] = draw_year(img, yv, yp, fade, title_a)

    # ---- brand + kicker
    act = act_at(t)
    tr = trans_at(t)
    kalpha = 1.0
    show_act = act
    if tr is not None:
        mid = (tr["t0"] + tr["t1"]) / 2
        kalpha = 1 - smoothstep(mid - 0.26, mid + 0.04, t) if t < mid else \
            smoothstep(mid - 0.04, mid + 0.26, t)
        show_act = [a for a in ACTS if a["year"] == (tr["a"] if t < mid else tr["b"])][0]
    bl = text("POLAND", MONT_SB, 34 * S, 13 * S, (252, 248, 238, 250), 0, None,
              ((0, 2 * S), 6 * S, (4, 8, 12), 200))
    paste_layer(img, bl, (CW - bl["w"]) / 2, BRAND_INK_TOP, title_a)
    kl = text(show_act["kicker"], MONT_SB, 23 * S, 7.5 * S, (238, 232, 220, 235),
              max(1, int(1.6 * S)), (10, 12, 16, 180), ((0, 2 * S), 6 * S, (3, 6, 9), 215))
    yb = boxes["year"]
    paste_layer(img, kl, (CW - kl["w"]) / 2, yb[3] * S + KICK_GAP, kalpha * title_a)

    # ---- territory labels
    for year, labs in LABEL_LAYOUT.items():
        for lab in labs:
            a = label_alpha(year, lab["name"], t)
            if a <= 0.01:
                continue
            rise = 7 * S * (1 - a)
            boxes["label:" + lab["name"]] = lab["ink"]
            x = lab["ink"][0] * S - lab["layer"]["ox"]
            y = lab["ink"][1] * S - lab["layer"]["oy"] + rise
            paste_layer(img, lab["layer"], x, y, a)
            if lab.get("emblem"):
                e = lab["emblem"]
                x0, y0, x1, y1 = [v * S for v in e["box"]]
                paste_layer(img, dict(img=e["layer"], ox=0, oy=0), x0, y0, a)

    # ---- 28 Sep 1939 line, drawn north -> south, gone once 1945 takes over
    ta = treaty_alpha(t)
    if ta > 0.01:
        draw_treaty(img, treaty_progress(t), ta)

    # ---- caption (one bold white line, fixed y)
    for t0, t1, i in SUBS:
        if t0 - 0.18 <= t <= t1 + 0.24:
            a = smoothstep(t0 - 0.18, t0, t) * (1 - smoothstep(t1, t1 + 0.24, t))
            sl = text(ACTS[i]["sub"], MONT_B, 42 * S, 0.6 * S, (255, 255, 255, 250),
                      max(2, int(2.4 * S)), (8, 6, 5, 235), ((0, 3 * S), 7 * S, (0, 0, 0), 190))
            paste_layer(img, sl, (CW - sl["w"]) / 2, SUB_Y, a)
            boxes["sub"] = (int(SUB_Y / S),)
            break

    # ---- scale bar (static, bottom left)
    d = ImageDraw.Draw(img)
    km, lat = 200, 52.0
    px_len = km / (111.32 * math.cos(math.radians(lat))) / (geo.LON1 - geo.LON0) * CW
    x0, y0 = 54 * S, SCALE_Y
    x1 = x0 + px_len
    for xx in (x0, x1):
        d.line([(xx, y0 - 7 * S), (xx, y0 + 7 * S)], fill=(232, 238, 244, 155), width=int(1.6 * S))
    d.line([(x0, y0), (x1, y0)], fill=(232, 238, 244, 155), width=int(1.6 * S))
    sc = text("200 KM", MONT_M, 13.5 * S, 1.4 * S, (232, 238, 244, 150), 0, None,
              ((0, 1 * S), 4 * S, (0, 0, 0), 140))
    paste_layer(img, sc, x0, y0 - 34 * S, 1.0)
    boxes["scale"] = (x0 / S, (y0 - 34 * S) / S, x1 / S, (y0 + 8 * S) / S)

    # ---- end fade
    if t > DUR - 0.60:
        a = 1.0 - ease((t - (DUR - 0.60)) / 0.60)
        img = Image.blend(Image.new("RGB", (CW, CH), (0, 0, 0)), img, a)
    return img, {k: (tuple(round(v, 1) for v in val) if isinstance(val, tuple) else val)
                 for k, val in boxes.items()}


_treaty_pts = None


def treaty_pts(w):
    global _treaty_pts
    if _treaty_pts is None:
        ln = w.line39.intersection(w.land)
        parts = [p for p in getattr(ln, "geoms", [ln]) if p.geom_type == "LineString" and p.length > 0.02]
        pts = []
        for p in parts:
            pts += [F.CAM.px(*c[:2]) for c in p.coords]
        _treaty_pts = pts
    return _treaty_pts


def treaty_alpha(t):
    if t < TREATY_DRAW[0]:
        return 0.0
    if t < ACTS[2]["t1"]:
        return smoothstep(TREATY_DRAW[0], TREATY_DRAW[0] + 0.25, t)
    # 1939 -> 1945: the partition line goes as the new border sweeps west
    return 1.0 - smoothstep(TRANS[2]["t0"], TRANS[2]["t0"] + 0.9, t)


def draw_treaty(img, prog, alpha=1.0):
    if prog <= 0 or alpha <= 0.01:
        return
    pts = treaty_pts(R.world())
    if len(pts) < 2:
        return
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    limit = prog * total
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    on, off = 22 * S, 14 * S
    dist, drawing, acc = 0.0, True, 0.0
    for (a, b), ln in zip(zip(pts, pts[1:]), seg):
        if dist > limit:
            break
        t0 = 0.0
        while t0 < ln and dist + t0 < limit:
            take = min((on if drawing else off) - acc, ln - t0, limit - (dist + t0))
            if take <= 0:
                break
            p0 = (a[0] + (b[0] - a[0]) * t0 / ln, a[1] + (b[1] - a[1]) * t0 / ln)
            p1 = (a[0] + (b[0] - a[0]) * (t0 + take) / ln, a[1] + (b[1] - a[1]) * (t0 + take) / ln)
            if drawing:
                d.line([p0, p1], fill=(8, 6, 5, int(215 * alpha)), width=int(10.0 * S))
            t0 += take
            acc += take
            if acc >= (on if drawing else off) - 1e-6:
                drawing = not drawing
                acc = 0.0
        dist += ln
    core = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dc = ImageDraw.Draw(core)
    dist, drawing, acc = 0.0, True, 0.0
    for (a, b), ln in zip(zip(pts, pts[1:]), seg):
        if dist > limit:
            break
        t0 = 0.0
        while t0 < ln and dist + t0 < limit:
            take = min((on if drawing else off) - acc, ln - t0, limit - (dist + t0))
            if take <= 0:
                break
            p0 = (a[0] + (b[0] - a[0]) * t0 / ln, a[1] + (b[1] - a[1]) * t0 / ln)
            p1 = (a[0] + (b[0] - a[0]) * (t0 + take) / ln, a[1] + (b[1] - a[1]) * (t0 + take) / ln)
            if drawing:
                dc.line([p0, p1], fill=(250, 244, 230, int(240 * alpha)), width=int(4.6 * S))
            t0 += take
            acc += take
            if acc >= (on if drawing else off) - 1e-6:
                drawing = not drawing
                acc = 0.0
        dist += ln
    img.paste(lay, (0, 0), lay)
    img.paste(core, (0, 0), core)


# ------------------------------------------------------------------ build
def build_bare(w, base):
    img = base.copy()
    img.alpha_composite(F.coast_layer(w))
    img.alpha_composite(F.neighbour_borders(w, 1800))
    img.alpha_composite(F.top_scrim())
    img.convert("RGB").save(PLATES / "bare.png")
    print("bare")


def build():
    w = R.world()
    raw, meta = F.raw_basemap()
    base = F.grade(raw, F.land_mask(w)).convert("RGBA")
    base_rgb = np.asarray(base.convert("RGB"))
    build_bare(w, base)

    plates, masks_by_year = {}, {}
    for act in ACTS:
        year = act["year"]
        plate, masks = build_plate(year, w, base, base_rgb)
        plate.save(PLATES / f"plate_{year}.png")
        plates[year] = plate.convert("RGBA")
        masks_by_year[year] = {n: Image.open(PLATES / m["mask"]) for n, m in masks.items()}
        print("plate", year, plate.size, flush=True)

    layout = build_labels(w, plates, masks_by_year)
    doc = {}
    for year, labs in layout.items():
        doc[str(year)] = []
        for lab in labs:
            rec = {k: v for k, v in lab.items() if k not in ("layer", "emblem")}
            if lab.get("emblem"):
                rec["emblem"] = [round(v, 1) for v in lab["emblem"]["box"]]
            doc[str(year)].append(rec)
    (WORK / "labels.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    (WORK / "timeline.json").write_text(json.dumps(dict(
        duration=DUR, fps=FPS, acts=ACTS, trans=TRANS,
        relief=dict(multiply=RELIEF_K, dark_wash=RELIEF_DARK, blur_px=RELIEF_BLUR * S),
        camera=dict(lon0=geo.LON0, lon1=geo.LON1, lat_top=F.TOP_LAT,
                    lat_bottom=round(F.LAT_BOT, 2), px=(CW, CH))), indent=1, ensure_ascii=False))
    print(json.dumps(doc, indent=1, ensure_ascii=False)[:1600])


# ------------------------------------------------------------------ render
LABEL_LAYOUT = {}


def load_layout():
    global LABEL_LAYOUT
    doc = json.loads((WORK / "labels.json").read_text())
    LABEL_LAYOUT = {}
    for year_s, labs in doc.items():
        year = int(year_s)
        out = []
        for lab in labs:
            f = ImageFont.truetype(MONT_BLACK, int(lab["font"]))
            mode = os.environ.get("FLAG_FORCE_MODE", lab["mode"])
            stroke = lab["stroke"] if mode == "cream" else max(lab["stroke"], int(round(lab["size"] * S * 0.06)))
            lay = text_layer(lab["name"], f, lab["track"],
                             (250, 246, 238, 255) if mode == "cream" else (22, 18, 14, 255),
                             stroke=stroke,
                             stroke_fill=(10, 8, 6, 255) if mode == "cream" else (252, 248, 238, 235),
                             shadow=((0, int(4 * S)), 7 * S, (0, 0, 0), 160))
            lab["layer"] = lay
            if lab.get("emblem"):
                emb = F.ussr_emblem()
                w0, h0 = emb.size
                x0, y0, x1, y1 = [v * S for v in lab["emblem"]]
                sz = int(round(y1 - y0))
                e = emb.resize((int(round(w0 * sz / h0)), sz), Image.LANCZOS)
                lab["emblem"] = dict(layer=e, box=lab["emblem"])
            out.append(lab)
        LABEL_LAYOUT[year] = out


def render_still(t, path):
    img, boxes = frame(t)
    out = img.resize((W, H), Image.LANCZOS)
    out.save(path)
    print(path, json.dumps(boxes, ensure_ascii=False))
    return out


def render_mp4(t0, t1, path, crf=18):
    n = int(round((t1 - t0) * FPS))
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-g", "60", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    rows = []
    for i in range(n):
        t = t0 + i / FPS
        img, boxes = frame(t)
        small = img.resize((W, H), Image.BILINEAR)
        p.stdin.write(small.tobytes())
        rows.append(dict(f=i, t=round(t, 3), boxes=boxes))
        if i % 45 == 0:
            print("frame", i, "/", n, flush=True)
    p.stdin.close()
    p.wait()
    (WORK / f"boxes_{t0:05.2f}.json").write_text(json.dumps(rows))
    print(path, "done", flush=True)
    return path


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "build"
    if cmd == "build":
        build()
    elif cmd == "labels":
        w = R.world()
        plates = {y: Image.open(PLATES / f"plate_{y}.png").convert("RGBA") for y in (1795, 1918, 1939, 1945)}
        masks_by_year = {}
        for y in (1795, 1918, 1939, 1945):
            masks_by_year[y] = {n: Image.open(p) for n, p in
                               [(p.stem.split("_", 2)[2], p) for p in PLATES.glob(f"mask_{y}_*.png")]}
        layout = build_labels(w, plates, masks_by_year)
        doc = {}
        for year, labs in layout.items():
            doc[str(year)] = []
            for lab in labs:
                rec = {k: v for k, v in lab.items() if k not in ("layer", "emblem")}
                if lab.get("emblem"):
                    rec["emblem"] = [round(v, 1) for v in lab["emblem"]["box"]]
                doc[str(year)].append(rec)
        (WORK / "labels.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
        for year, labs in doc.items():
            print(year, [(l["name"], round(l["size"]), l["inside"]) for l in labs])
    elif cmd in ("still", "mp4", "frames"):
        load_layout()
        if cmd == "still":
            t = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
            out = sys.argv[3] if len(sys.argv) > 3 else str(FRAMES / f"still_{t:05.2f}.png")
            render_still(t, out)
        elif cmd == "mp4":
            a, b, out = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
            render_mp4(a, b, out)
        else:
            a, b, out = float(sys.argv[2]), float(sys.argv[3]), Path(sys.argv[4])
            out.mkdir(parents=True, exist_ok=True)
            step = 0.5
            tt = a
            while tt < b - 1e-6:
                img, boxes = frame(tt)
                img.resize((W, H), Image.LANCZOS).save(out / f"f_{tt:05.2f}.png")
                (WORK / "frames_boxes.jsonl").open("a").write(
                    json.dumps(dict(t=round(tt, 3), boxes=boxes)) + "\n")
                tt = round(tt + step, 2)
            print("frames", out)
