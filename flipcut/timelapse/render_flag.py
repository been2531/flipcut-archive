#!/usr/bin/env python3
"""FlipCut — full-bleed satellite/relief base + era flag-fill, 4-cut concept sheet.

Benchmark grammar (@histomex, @SnapdragonEdits, @GeographyandSpace):
  1. full-frame satellite / terrain-relief basemap, no caption band
  2. each era's territory filled with that state's flag, crisp edge + soft shadow
  3. country name centred on the territory (inscribed-circle pole), inside one
     band of its own flag so the letters never straddle a colour edge
  4. title POLAND + huge year at top centre

Geometry, camera and plates come from the existing work/timelapse stack
(geo.py, render.py, data/poland_z8 from prep_base.py). Nothing is written
back into flipcut-archive.

  python3 render_flag.py all      # 4 cells + sheet
  python3 render_flag.py 2        # one cell
  python3 render_flag.py sheet    # sheet from the cells on disk (+ qc_flag.json)
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import LineString, Polygon, box
from shapely.ops import polylabel, unary_union

import geo
import render as R
from render import Cam, text_box

S = 1.5
W, H = 1080, 1920
CW, CH = int(W * S), int(H * S)
# Top of the frame sits over the Baltic / southern Scandinavia: the title block
# then reads on dark water instead of on the white band of a flag, and the
# territory sits nearer the frame's middle. Camera is still one for all 4 cuts.
TOP_LAT = 60.50
CAM = Cam(geo.LON0, geo.LON1, TOP_LAT, CW, CH)
LAT_BOT = CAM.lat_bottom()
FRAME = box(geo.LON0, LAT_BOT, geo.LON1, TOP_LAT)

FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
MONT_BLACK = str(FONT / "Montserrat-Black.ttf")
MONT_B = str(FONT / "Montserrat-Bold.ttf")
MONT_SB = str(FONT / "Montserrat-SemiBold.ttf")
MONT_M = str(FONT / "Montserrat-Medium.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"

FLAGS = Path(__file__).resolve().parent / "data" / "flags"
CREAM = (250, 246, 238)
GHOST = (206, 214, 222)
TRACK_EM = 0.09
MARGIN = 30 * S          # nothing readable is allowed closer than this to the frame

CUTS = [
    dict(year=1795, src=1800, kicker="THIRD PARTITION",
         note="1795 · 제3차 분할 — 프로이센·러시아·오스트리아 깃발이 폴란드-리투아니아를 덮는다",
         credit="BORDERS: HISTORICAL-BASEMAPS 1800 · CShapes 2.0 · BASEMAP: NASA BLUE MARBLE SHADED RELIEF"),
    dict(year=1918, src=1938, kicker="INDEPENDENCE",
         note="1918 · 재독립 — 백/적 국기가 영토에 돌아온다 (동부 국경은 1921 리가 조약선)",
         credit="BORDERS: CShapes 2.0 (1921–1939) · BASEMAP: NASA BLUE MARBLE SHADED RELIEF"),
    dict(year=1939, src=1938, kicker="INVADED AND DIVIDED",
         note="1939 · 분할 — 독일 제국기 흑/백/적 vs 소련 적기 (9월 28일 조약선, 48.4 / 51.6%)",
         credit="BORDERS: CShapes 2.0 · 28 SEP 1939 TREATY MAP · BASEMAP: NASA BLUE MARBLE SHADED RELIEF"),
    dict(year=1945, src=1945, kicker="NEW BORDERS",
         note="1945 · 국경 서진 — 오데르–나이세 / 커즌선, 386,418 → 312,679 km² (19% 감소)",
         credit="BORDERS: CShapes 2.0 (1945) · POTSDAM / YALTA · BASEMAP: NASA BLUE MARBLE SHADED RELIEF"),
]


# ---------------------------------------------------------------- basemap
def _f(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def raw_basemap():
    """Camera rect cut out of data/poland_z8.jpg, at frame resolution."""
    meta = json.loads((geo.DATA / "poland_z8.json").read_text())
    wp, ox, oy = meta["wp"], meta["ox"], meta["oy"]
    plate = Image.open(meta["file"]).convert("RGB")
    x0 = (geo.LON0 + 180) / 360 * wp
    x1 = (geo.LON1 + 180) / 360 * wp
    y0 = _f(TOP_LAT) * wp
    y1 = y0 + (x1 - x0) * CH / CW
    box_ = (int(round(x0 - ox)), int(round(y0 - oy)), int(round(x1 - ox)), int(round(y1 - oy)))
    assert box_[2] <= plate.width and box_[3] <= plate.height, (box_, plate.size)
    return plate.crop(box_).resize((CW, CH), Image.LANCZOS), meta


def land_mask(w):
    m = Image.new("L", (CW, CH), 0)
    for g in getattr(w.land, "geoms", [w.land]):
        if g.geom_type != "Polygon":
            continue
        ImageDraw.Draw(m).polygon(CAM.ring(g.exterior.coords), fill=255)
        for r in g.interiors:
            ImageDraw.Draw(m).polygon(CAM.ring(r.coords), fill=0)
    return m


def grade(raw, land):
    """Cinematic but readable grade: deep sea, warm grey relief, gentle vignette.

    The NASA plate is very dark (median luminance 0.195), so the relief is
    lifted with a 0.72 gamma and a warm land tone; the sea is pushed to a cool
    navy. Done in 384-row bands: a full-frame float stack does not fit here.
    """
    a = np.asarray(raw)
    la = np.asarray(land)
    out = np.empty_like(a)
    yy = np.arange(CH, dtype=np.float32)[:, None]
    xx = np.arange(CW, dtype=np.float32)[None, :]
    nx = (xx - CW / 2) / (CW / 2)
    ny = (yy - CH / 2) / (CH / 2)
    rr = np.sqrt(nx * nx * 0.85 + ny * ny)
    vig = np.clip(1.0 - 0.30 * np.power(np.clip(rr, 0, 1.6), 2.2), 0.55, 1.0)
    rng = np.random.default_rng(7)
    for y0 in range(0, CH, 384):
        y1 = min(CH, y0 + 384)
        b = a[y0:y1].astype(np.float32) / 255.0
        lum = b[..., 0] * 0.299 + b[..., 1] * 0.587 + b[..., 2] * 0.114
        lum = np.power(lum, 0.72)
        land_tone = np.stack([lum * 1.14 + 0.030, lum * 1.05 + 0.028, lum * 0.94 + 0.024], -1)
        sea_tone = np.stack([lum * 0.55 + 0.010, lum * 0.88 + 0.020, lum * 1.22 + 0.034], -1)
        lm = (la[y0:y1].astype(np.float32) / 255.0)[..., None]
        lm = lm * lm * (3 - 2 * lm)                      # soften the coast step
        band = land_tone * lm + sea_tone * (1 - lm)
        band *= vig[y0:y1][..., None]
        band += rng.normal(0, 0.006, (y1 - y0, CW, 1)).astype(np.float32)
        out[y0:y1] = np.clip(band * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def coast_layer(w):
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    for coords in w.coast:
        pts = CAM.ring(coords)
        if len(pts) > 1:
            ImageDraw.Draw(lay).line(pts, fill=(158, 186, 200, 130), width=3, joint="curve")
    return lay.filter(ImageFilter.GaussianBlur(0.6))


def neighbour_borders(w, key):
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for coords in w.borders[key]:
        ln = LineString(coords).intersection(w.land_in)
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type != "LineString" or part.length < 0.04:
                continue
            pts = list(part.coords)
            for a, b in zip(pts, pts[1:]):
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1.2:
                    continue
                d.line([CAM.px(*a), CAM.px(*b)], fill=(226, 232, 238, 54), width=3)
    return lay


# ---------------------------------------------------------------- polygons
def px_poly(g):
    return Polygon(CAM.ring(g.exterior.coords),
                   [CAM.ring(r.coords) for r in g.interiors])


def geom_px(geom):
    """lon/lat geometry -> frame-pixel polygons (y down), tiny slivers dropped."""
    polys = []
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type != "Polygon" or g.is_empty:
            continue
        p = px_poly(g)
        if not p.is_valid:
            p = p.buffer(0)
        for q in getattr(p, "geoms", [p]):
            if q.geom_type == "Polygon" and q.area > 400:
                polys.append(q)
    return unary_union(polys) if polys else Polygon()


def draw_mask(mask_img, geom, clip=None):
    d = ImageDraw.Draw(mask_img)
    if clip is not None:
        geom = geom.intersection(clip)
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type != "Polygon":
            continue
        d.polygon(CAM.ring(g.exterior.coords), fill=255)
        for r in g.interiors:
            d.polygon(CAM.ring(r.coords), fill=0)


def flag_plate(name, box_, strip=None, core=None):
    """The state's flag filling the territory.

    strip=(a, b) takes a vertical slice of the flag instead of the whole sheet:
    Prussia's state flag carries a big eagle in the middle (unreadable once a
    whole province is filled with it), the USSR flag carries its emblem in the
    canton. The slice keeps the flag's own bands; we place the emblem separately.

    core=(y0, y1): the rows where the territory is actually thick. The flag is
    laid across those rows and its first/last band is extended beyond them, so
    a thin northern spur cannot push the black band off the visible body.
    """
    im = Image.open(FLAGS / f"{name}.png").convert("RGB")
    if strip:
        w0, h0 = im.size
        im = im.crop((int(w0 * strip[0]), 0, max(int(w0 * strip[0]) + 2, int(w0 * strip[1])), h0))
    x0, y0, x1, y1 = box_
    tw, th = max(2, int(round(x1 - x0))), max(2, int(round(y1 - y0)))
    if not core:
        return im.resize((tw, th), Image.LANCZOS), (y0, y1)
    cy0, cy1 = max(y0, core[0]), min(y1, core[1])
    ch = max(4, int(round(cy1 - cy0)))
    scaled = im.resize((tw, ch), Image.LANCZOS)
    plate = Image.new("RGB", (tw, th), scaled.getpixel((tw // 2, ch // 2)))
    plate.paste(scaled, (0, int(round(cy0 - y0))))
    if cy0 > y0:
        ImageDraw.Draw(plate).rectangle([0, 0, tw, int(cy0 - y0) + 1],
                                        fill=scaled.getpixel((tw // 2, 0)))
    if cy1 < y1:
        ImageDraw.Draw(plate).rectangle([0, int(cy1 - y0) - 1, tw, th],
                                        fill=scaled.getpixel((tw // 2, ch - 1)))
    return plate, (cy0, cy1)


def core_rows(mask):
    """Rows of a filled mask that hold its visual mass (not the thin spurs)."""
    a = np.asarray(mask) > 0
    cov = a.sum(axis=1)
    if not cov.any():
        return None
    rows = np.nonzero(cov >= 0.30 * cov.max())[0]
    return int(rows.min()), int(rows.max()) + 1


_emblem = None


def ussr_emblem():
    """Gold hammer-and-sickle + star, cut out of the flag's canton by its green channel."""
    global _emblem
    if _emblem is not None:
        return _emblem
    im = Image.open(FLAGS / "ussr.png").convert("RGB")
    a = np.asarray(im).astype(np.int16)
    gold = (a[..., 0] > 120) & (a[..., 1] > 60) & (a[..., 2] < 120)
    ys, xs = np.nonzero(gold)
    crop = im.crop((xs.min() - 3, ys.min() - 3, xs.max() + 4, ys.max() + 4))
    ca = np.asarray(crop).astype(np.float32)
    alpha = np.clip(ca[..., 1] * 3.4, 0, 255).astype(np.uint8)
    emb = crop.convert("RGBA")
    emb.putalpha(Image.fromarray(alpha))
    _emblem = emb
    return emb


NUM_BANDS = {"poland": [(0, .5), (.5, 1)],
            "germany": [(0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1)],
            "russia": [(0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1)],
            "austria": [(0, .5), (.5, 1)],
            "prussia": [(0, .152), (.152, .848), (.848, 1)],   # measured off prussia.png
            "ussr": [(0, 1)]}
FLAG_SPEC = {
    "prussia": dict(strip=(0.0, 0.06)),             # black-white-black, eagle left out
    "russia": dict(),
    "austria": dict(),
    "poland": dict(),
    "germany": dict(),
    "ussr": dict(strip=(0.94, 1.0), emblem=True),   # red field, emblem placed separately
}


def flag_fill(img, geom, w, name, edge=(8, 6, 5)):
    """Masked flag + drop shadow + crisp rim, so it floats over the relief."""
    from PIL import ImageChops

    mask = Image.new("L", (CW, CH), 0)
    draw_mask(mask, geom, clip=w.land)
    if not mask.getbbox():
        return None
    x0, y0, x1, y1 = mask.getbbox()
    core = core_rows(mask)
    spec = FLAG_SPEC.get(name, {})
    plate, core = flag_plate(name, (x0, y0, x1, y1), strip=spec.get("strip"), core=core)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    lay.paste(plate, (x0, y0))
    lay.putalpha(mask)

    sh = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    sh.paste((6, 6, 8, 165), (0, 0), mask.filter(ImageFilter.GaussianBlur(10 * S))
             .point(lambda v: int(v * 0.66)))
    sh = sh.transform(sh.size, Image.AFFINE, (1, 0, 0, 0, 1, -8 * S), resample=Image.BICUBIC)
    img.alpha_composite(sh)

    img.alpha_composite(lay)

    # a hair of inner shade at the rim reads as a raised card edge. Only the rim:
    # painting the eroded mask itself would dim the whole fill by 18%.
    er = mask.filter(ImageFilter.MinFilter(9))
    rim = ImageChops.subtract(mask, er)
    dark = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    dark.paste((0, 0, 0, 255), (0, 0), rim.point(lambda v: int(v * 0.30)))
    img.alpha_composite(dark)

    # sticker edge: heavy dark contour + a hairline of light inside it, so a
    # black band (Germany 1939, Prussia 1795) still separates from dark terrain
    ol = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(ol)
    clipped = geom.intersection(w.land)
    for g in getattr(clipped, "geoms", [clipped]):
        if g.geom_type != "Polygon":
            continue
        ring = CAM.ring(g.exterior.coords)
        d.line(ring + [ring[0]], fill=edge + (255,), width=int(4.0 * S), joint="curve")
        d.line(ring + [ring[0]], fill=(255, 253, 244, 165), width=max(1, int(1.6 * S)), joint="curve")
        for r in g.interiors:
            ri = CAM.ring(r.coords)
            d.line(ri + [ri[0]], fill=edge + (255,), width=int(2.4 * S), joint="curve")
    img.alpha_composite(ol)
    return mask, core


# ---------------------------------------------------------------- text
def tracked_stroked(d, xy, text, font, fill, tracking=0.0, stroke=0, stroke_fill=None,
                    anchor="ma"):
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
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


def poster_text(img, xy, text, font, fill, tracking=0.0, stroke=0, stroke_fill=None,
                glow=(0, 0, 0, 130), glow_blur=9, glow_off=(0, 3), anchor="ma"):
    """Stroke outline + soft dark glow: legible on any flag colour."""
    if glow:
        gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        tracked_stroked(ImageDraw.Draw(gl), (xy[0] + glow_off[0] * S, xy[1] + glow_off[1] * S),
                        text, font, glow, tracking, 0, None, anchor)
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(glow_blur * S)))
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    tracked_stroked(ImageDraw.Draw(lay), xy, text, font, fill, tracking, stroke, stroke_fill, anchor)
    img.alpha_composite(lay)
    d = ImageDraw.Draw(img)
    return text_box(d, xy, text, font, tracking, anchor)


_PROBE = ImageDraw.Draw(Image.new("L", (8, 8)))


def metrics(text, font, tracking):
    widths = [_PROBE.textlength(ch, font=font) for ch in text]
    tw = sum(widths) + tracking * (len(text) - 1)
    bb = font.getbbox(text)
    return tw, (bb[1], bb[3])          # ink width, ink top/bottom offsets


def fit_font(text, max_size, max_h, max_w):
    size = max_size
    while size > 15 * S:
        f = ImageFont.truetype(MONT_BLACK, int(size))
        tw, (t, b) = metrics(text, f, TRACK_EM * size)
        if (b - t) <= max_h and tw <= max_w:
            return size
        size *= 0.94
    return 15 * S


def box_ok(arr, x0, y0, x1, y1, pad):
    """True when every pixel of the padded box sits inside the flag fill."""
    x0, y0 = int(math.floor(x0 - pad)), int(math.floor(y0 - pad))
    x1, y1 = int(math.ceil(x1 + pad)), int(math.ceil(y1 + pad))
    if x0 < MARGIN or y0 < MARGIN or x1 > CW - MARGIN or y1 > CH - MARGIN:
        return False, (x0, y0, x1, y1)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return False, (x0, y0, x1, y1)
    sub = arr[y0:y1, x0:x1]
    return bool(sub.size and sub.min() == 255), (x0, y0, x1, y1)


def place_label(img, geom, w, mask, core, name, flag, taken, max_size=118 * S):
    """Put the name on the territory's inscribed-circle pole, inside one flag band.

    Returns a record (frame-pixel box + evidence) or None.
    """
    gpx = geom_px(geom.intersection(FRAME).intersection(w.land))
    if gpx.is_empty:
        return None
    arr = np.asarray(mask)
    fx0, fy0, fx1, fy1 = mask.getbbox()
    cy0, cy1 = core
    bands = NUM_BANDS.get(flag, [(0, 1)])
    rgb = np.asarray(img.convert("RGB")).astype(np.int16)

    cands = []
    for k, (f0, f1) in enumerate(bands):
        by0, by1 = cy0 + f0 * (cy1 - cy0), cy0 + f1 * (cy1 - cy0)
        bh = by1 - by0
        region = gpx.intersection(box(0, by0, CW, by1))
        parts = [p for p in getattr(region, "geoms", [region])
                 if p.geom_type == "Polygon" and p.area > 900]
        if not parts:
            continue
        p = max(parts, key=lambda q: q.area)
        pt = polylabel(p, tolerance=1.0)
        rad = pt.distance(p.exterior)
        strip = p.intersection(box(0, pt.y - 3, CW, pt.y + 3))
        chord = (strip.bounds[2] - strip.bounds[0]) if not strip.is_empty else 1.0
        max_h = min(1.8 * rad, 0.62 * bh)
        max_w = 0.84 * chord
        size = fit_font(name, max_size, max_h, max_w)
        cy = int(max(by0 + 4, min(by1 - 4, pt.y)))
        cx = int(pt.x)
        patch = rgb[max(0, cy - 12):cy + 12, max(0, cx - 12):cx + 12]
        bg = float(patch.mean()) if patch.size else 0.0
        cands.append(dict(k=k, region=p, pt=pt, rad=rad, chord=chord, size=size,
                          area=sum(q.area for q in parts), bg=bg, by0=by0, by1=by1, bh=bh))
    if not cands:
        return None

    # Host band: cream letters on the darkest band that still lets the name sit
    # big; when no dark band is large enough (Prussia's 15% black stripes, the
    # thin black half of Austria) the label goes on the roomiest band and the
    # ink flips to dark, which reads on white/yellow just as well.
    gpt = polylabel(max(_parts(gpx), key=lambda q: q.area), tolerance=2.0)
    best = max(c["size"] for c in cands)
    dark = [c for c in cands if c["bg"] <= 120 and c["size"] >= 0.75 * best]
    if dark:
        ch = max(dark, key=lambda c: (round(c["size"] / 8), -abs(c["pt"].y - gpt.y)))
        mode = "cream"
    else:
        ch = max(cands, key=lambda c: (round(c["size"] / 8), -abs(c["pt"].y - gpt.y)))
        mode = "ink" if ch["bg"] > 130 else "cream"
    if os.environ.get("FLAGDEBUG"):
        print("   ", name, [(c["k"], round(c["size"]), round(c["bg"]), round(c["area"] / 1e3))
                            for c in cands], "-> band", ch["k"], mode, flush=True)

    for scale in (1.0, 0.94, 0.88, 0.82, 0.76, 0.70, 0.64, 0.58):
        size = ch["size"] * scale
        f = ImageFont.truetype(MONT_BLACK, int(size))
        tr = TRACK_EM * size
        stroke = max(2, int(round(size * 0.055)))
        if mode == "cream":
            fill_t, stroke_t, glow_t = CREAM + (255,), (14, 11, 9, 235), (6, 8, 10, 165)
        else:
            stroke = max(1, int(round(size * 0.02)))
            fill_t, stroke_t, glow_t = (24, 20, 16, 255), (252, 248, 238, 130), None
        tw, (t, b) = metrics(name, f, tr)
        ih = b - t
        gap = max(5 * S, 0.05 * ch["bh"])
        for frac in (0.0, -0.16, 0.16, -0.3, 0.3, -0.44, 0.44):
            cy = ch["pt"].y + frac * ch["bh"]
            for fdx in (0.0, -0.12, 0.12, -0.24, 0.24):
                cx = ch["pt"].x + fdx * ch["chord"]
                x0 = cx - tw / 2
                y_top = cy - ih / 2 - t          # y so the ink is centred on cy
                ink = (x0, y_top + t, x0 + tw, y_top + b)
                if ink[1] - ch["by0"] < gap or ch["by1"] - ink[3] < gap:
                    continue
                if any(_hit(ink, o) for o in taken):
                    continue
                ok, pad_box = box_ok(arr, *ink,
                                     pad=stroke + max(4 * S, min(13 * S, 0.05 * ch["bh"])))
                if not ok:
                    continue
                tbox = poster_text(img, (cx, y_top), name, f, fill_t, tracking=tr,
                                   stroke=stroke, stroke_fill=stroke_t,
                                   glow=glow_t, glow_blur=7, glow_off=(0, 3))
                return dict(name=name, flag=flag, band=ch["k"], size=size / S, mode=mode,
                            box=tuple(v / S for v in tbox), ink=tuple(v / S for v in pad_box),
                            pt=(ch["pt"].x / S, ch["pt"].y / S), rad=ch["rad"] / S,
                            chord=ch["chord"] / S, bg=round(ch["bg"], 1),
                            region=(ch["by0"] / S, ch["by1"] / S))
    return None


def _hit(a, b):
    return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])


def place_emblem(img, mask, label):
    """Soviet emblem above its label, inside the red field."""
    arr = np.asarray(mask)
    emb = ussr_emblem()
    w0, h0 = emb.size
    size = int(min(label["rad"] * S * 1.2, (label["ink"][3] - label["ink"][1]) * S * 2.6))
    if size < 12:
        return None
    nw = int(round(w0 * size / h0))
    e = emb.resize((nw, size), Image.LANCZOS)
    cx = (label["ink"][0] + label["ink"][2]) / 2 * S
    top = label["ink"][1] * S
    for gap in (20, 15, 26, 34, 10):
        cy = top - gap * S - size / 2
        box_ = (cx - nw / 2, cy - size / 2, cx + nw / 2, cy + size / 2)
        ok, _ = box_ok(arr, *box_, pad=2)
        if ok:
            layer = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            layer.paste(e, (int(box_[0]), int(box_[1])), e)
            img.alpha_composite(layer)
            return tuple(v / S for v in box_)
    return None


# ---------------------------------------------------------------- cut data
def _parts(g):
    return list(g.geoms) if getattr(g, "geoms", None) is not None else [g]


def partition_zones(w):
    """1795: the three empires' shares, closed up so no terrain shows through.

    world_1800's three polygons leave 12.6% of the 1700 Commonwealth unclaimed
    (the 1800 sheet draws the post-partition borders, which moved again in
    1807/1809). Each leftover piece goes to the zone whose border it touches.
    """
    zones = {n: w.partition_zones[n] for n in ("Prussia", "Russian Empire", "Austrian Empire")}
    left = w.commonwealth.difference(unary_union(list(zones.values())))
    for part in _parts(left):
        if part.geom_type != "Polygon" or part.area < 1e-7:
            continue
        rep = part.representative_point()
        best_ = min(zones, key=lambda n: zones[n].boundary.distance(rep))
        zones[best_] = unary_union([zones[best_], part])
    return zones


def zone_split(w):
    """1939: German / Soviet halves of interwar Poland, assigned by side of the line.

    Splitting by "which part holds a German anchor city" left the Hel spit and
    other detached pieces on the Soviet side; every split piece is now assigned
    by sitting west or east of the demarcation line itself.
    """
    from shapely.ops import split

    line = w.line39
    coords = list(line.coords)

    def far(p, q, lat):
        dx, dy = p[0] - q[0], p[1] - q[1]
        t = (lat - p[1]) / dy if dy else 0
        return (p[0] + dx * t, lat)

    cut = LineString([far(coords[0], coords[1], 65.0)] + coords +
                     [far(coords[-1], coords[-2], 35.0)])
    big = box(5, 40, 40, 60)
    sides = split(big, cut)
    west_side = min(_parts(sides), key=lambda p: p.representative_point().x)
    de, su = [], []
    for part in _parts(split(w.pol38, line)):
        if part.geom_type != "Polygon" or part.area < 1e-6:
            continue
        (de if west_side.contains(part.representative_point()) else su).append(part)
    return unary_union(de), unary_union(su)


def targets_for(year, w):
    if year == 1795:
        pz = partition_zones(w)
        return [("PRUSSIA", pz["Prussia"], "prussia"),
                ("RUSSIA", pz["Russian Empire"], "russia"),
                ("AUSTRIA", pz["Austrian Empire"], "austria")]
    if year == 1918:
        return [("POLAND", w.pol38, "poland")]
    if year == 1939:
        de, su = zone_split(w)
        return [("GERMANY", de, "germany"), ("USSR", su, "ussr")]
    return [("POLAND", w.pol45, "poland")]


# ---------------------------------------------------------------- framing text
def top_scrim():
    y = np.arange(CH, dtype=np.float32)
    a = np.clip(1 - y / (640 * S), 0, 1) ** 1.15 * 190
    alpha = np.repeat(a.astype(np.uint8)[:, None], CW, axis=1)
    lay = Image.new("RGBA", (CW, CH), (4, 7, 11, 0))
    lay.putalpha(Image.fromarray(alpha))
    return lay


def scale_bar(img, font):
    km, lat = 200, 52.0
    px_len = km / (111.32 * math.cos(math.radians(lat))) / CAM.x_span * CW
    x0, y0 = 54 * S, 1800 * S
    x1 = x0 + px_len
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for xx in (x0, x1):
        d.line([(xx, y0 - 7 * S), (xx, y0 + 7 * S)], fill=(232, 238, 244, 155), width=int(1.6 * S))
    d.line([(x0, y0), (x1, y0)], fill=(232, 238, 244, 155), width=int(1.6 * S))
    img.alpha_composite(lay)
    b = poster_text(img, (x0, y0 - 34 * S), f"{km} KM", font, (232, 238, 244, 150),
                    tracking=1.4 * S, stroke=0, glow=(0, 0, 0, 120), glow_blur=4,
                    glow_off=(0, 1))
    return tuple(v / S for v in b)


def draw_dash_local(layer, coords, color, width=4, dash=(17, 12)):
    d = ImageDraw.Draw(layer)
    pts = CAM.ring(coords)
    on, off = dash
    drawing, acc = True, 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg == 0:
            continue
        t = 0.0
        while t < seg - 1e-9:
            step = min((on if drawing else off) - acc, seg - t)
            a = (x0 + (x1 - x0) * t / seg, y0 + (y1 - y0) * t / seg)
            b = (x0 + (x1 - x0) * (t + step) / seg, y0 + (y1 - y0) * (t + step) / seg)
            if drawing:
                d.line([a, b], fill=color, width=width)
            t += step
            acc += step
            if acc >= (on if drawing else off) - 1e-9:
                drawing = not drawing
                acc = 0.0


# ---------------------------------------------------------------- cell
RECORD = {}


def cell(cut, w, base, out=None):
    year = cut["year"]
    img = base.copy()
    img = Image.alpha_composite(img, coast_layer(w))
    img = Image.alpha_composite(img, neighbour_borders(w, cut["src"]))
    labels = []
    fills = {}

    if year == 1795:
        und = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        um = Image.new("L", (CW, CH), 0)
        draw_mask(um, w.commonwealth, clip=w.land)
        und.paste((12, 10, 8, 255), (0, 0), um)
        img.alpha_composite(und)

    targets = targets_for(year, w)
    for name, geom, flag in targets:
        got = flag_fill(img, geom, w, flag)
        if got is None:
            fills[name] = dict(area=0.0, cov=None)
            continue
        mask, core = got
        (out / "masks").mkdir(exist_ok=True)
        mask.save(out / "masks" / f"{year}_{name}.png")
        gpx = geom_px(geom.intersection(FRAME).intersection(w.land))
        cov = float(np.count_nonzero(np.asarray(mask))) / max(1.0, gpx.area)
        fills[name] = dict(area=round(gpx.area / (S * S)), cov=round(cov, 4))
        lab = place_label(img, geom, w, mask, core, name, flag,
                          taken=[l["ink"] for l in labels])
        if lab is None:
            RECORD.setdefault("fail", []).append((year, name))
            continue
        if FLAG_SPEC.get(flag, {}).get("emblem"):
            lab["emblem"] = place_emblem(img, mask, lab)
        labels.append(lab)

    if year == 1945:      # the 1939 border, dashed: what the shift cost and gained
        gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        for coords in [list(g.exterior.coords) for g in getattr(w.pol38, "geoms", [w.pol38])]:
            ln = LineString(coords).intersection(w.land)
            for part in getattr(ln, "geoms", [ln]):
                if part.geom_type == "LineString" and part.length > 0.04:
                    draw_dash_local(gl, list(part.coords), GHOST + (150,), width=3, dash=(20, 14))
        img.alpha_composite(gl)

    if os.environ.get('FLAGDEBUG'):
        print('   placed', year, [l['name'] for l in labels], flush=True)

    # ---- title block (top centre)
    img.alpha_composite(top_scrim())
    f_brand = ImageFont.truetype(MONT_SB, int(34 * S))
    f_year = ImageFont.truetype(MONT_BLACK, int(252 * S))
    f_kick = ImageFont.truetype(MONT_SB, int(23 * S))
    f_cred = ImageFont.truetype(MONT_M, int(13.5 * S))

    b_brand = poster_text(img, (CW / 2, 96 * S), "POLAND", f_brand, CREAM + (245,),
                          tracking=13 * S, stroke=0, glow=(4, 8, 12, 200), glow_blur=6,
                          glow_off=(0, 2))
    b_year = poster_text(img, (CW / 2, 146 * S), str(year), f_year, (255, 255, 255, 255),
                         tracking=2 * S, stroke=0, glow=(3, 7, 10, 235), glow_blur=12,
                         glow_off=(0, 5))
    ink_bottom = 146 * S + f_year.getbbox(str(year))[3]
    # the 1795 Russian fill climbs to 56N, right under the kicker: a thin dark
    # stroke keeps the line readable where it leaves the dark sea for white flag
    b_kick = poster_text(img, (CW / 2, ink_bottom + 26 * S), cut["kicker"],
                         f_kick, (238, 232, 220, 225), tracking=7.5 * S,
                         stroke=max(1, int(1.6 * S)), stroke_fill=(10, 12, 16, 170),
                         glow=(3, 6, 9, 215), glow_blur=6, glow_off=(0, 2))
    b_cred = poster_text(img, (54 * S, 1858 * S), cut["credit"], f_cred, (226, 232, 238, 105),
                         tracking=1.6 * S, stroke=0, glow=(0, 0, 0, 120), glow_blur=4,
                         glow_off=(0, 1), anchor="la")
    b_scale = scale_bar(img, f_cred)

    RECORD[year] = dict(
        brand=tuple(v / S for v in b_brand), year=tuple(v / S for v in b_year),
        kicker=tuple(v / S for v in b_kick), credit=tuple(v / S for v in b_cred),
        scale=tuple(b_scale), year_ink_bottom=ink_bottom / S,
        labels=labels, fills=fills,
        poly={n: round(g.area, 1) for n, g, _ in targets},
        frame=dict(lon=(geo.LON0, geo.LON1), lat=(round(LAT_BOT, 2), TOP_LAT), px=(W, H)),
    )
    return img.convert("RGB").resize((W, H), Image.LANCZOS)


# ---------------------------------------------------------------- sheet
SHEET_PAD = 46
GUT = 26
NOTE_H = 78


def build_sheet(cells):
    sw = SHEET_PAD * 2 + 2 * W + GUT
    head = 268
    sh = head + 2 * (H + NOTE_H) + GUT + SHEET_PAD
    sheet = Image.new("RGB", (sw, sh), (14, 12, 10))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(KR, 46)
    f_s = ImageFont.truetype(KR, 23)
    f_note = ImageFont.truetype(KR, 22)
    f_num = ImageFont.truetype(MONT_B, 19)

    d.text((SHEET_PAD, 52), "FlipCut — 고정 카메라 · 폴란드 국경 타임랩스 (국기채움·위성 4컷 시안)",
           font=f_t, fill=(247, 242, 231))
    d.text((SHEET_PAD, 116),
           "풀프레임 NASA Blue Marble Shaded Relief(하단 띠 없음) · 영토 폴리곤 국기 마스킹 · "
           "국가명=최대 내접원 중심 · 1080×1920",
           font=f_s, fill=(168, 156, 138))
    d.text((SHEET_PAD, 158),
           "BORDERS: CShapes 2.0 (1921·1939·1945) · historical-basemaps (1800) · 28 Sep 1939 treaty map · "
           "FLAGS: Wikimedia Commons (public domain)",
           font=f_s, fill=(126, 116, 101))
    qc_path = Path("/workspace/work/timelapse/out_flag/qc_flag.json")
    if qc_path.is_file():
        q = json.loads(qc_path.read_text())
        d.text((SHEET_PAD, 200), q.get("summary_kr", ""), font=f_s, fill=(198, 158, 96))

    for i, (cut, im) in enumerate(cells):
        col, row = i % 2, i // 2
        x = SHEET_PAD + col * (W + GUT)
        y = head + row * (H + NOTE_H + GUT)
        sheet.paste(im, (x, y))
        d = ImageDraw.Draw(sheet)
        d.text((x, y + H + 22), f"{i + 1:02d}", font=f_num, fill=(198, 158, 96))
        d.text((x + 40, y + H + 20), cut["note"], font=f_note, fill=(190, 178, 159))
    out = Path("/workspace/downloads/flipcut_flag_timelapse_concepts.png")
    sheet.save(out, optimize=True)
    print(out, sheet.size, round(out.stat().st_size / 1e6, 2), "MB")
    return out


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    out = Path("/workspace/work/timelapse/out_flag")
    out.mkdir(exist_ok=True)
    w = R.world()
    raw, meta = raw_basemap()
    base = grade(raw, land_mask(w)).convert("RGBA")
    base.save(out / "_base.png")
    cells = []
    for i, cut in enumerate(CUTS):
        if which == "sheet":
            continue
        if which not in ("all", str(i)):
            continue
        im = cell(cut, w, base, out=out)
        p = out / f"cut_{i}_{cut['year']}.png"
        im.save(p)
        print(p, flush=True)
        cells.append((cut, im))
    if which == "sheet":
        cells = [(c, Image.open(out / f"cut_{i}_{c['year']}.png")) for i, c in enumerate(CUTS)]
    if cells and which in ("all", "sheet"):
        build_sheet(cells)
    if which != "sheet":
        rec = out / "record.json"
        old = json.loads(rec.read_text()) if rec.is_file() else {}
        old.update({str(k): v for k, v in RECORD.items()})
        rec.write_text(json.dumps(old, indent=1))


if __name__ == "__main__":
    main()
