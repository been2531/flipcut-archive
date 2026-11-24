#!/usr/bin/env python3
"""FlipCut · Bible Geography pilot — "ONE CITY. 5 EMPIRES. 1,500 YEARS."

Static 7-cut contact sheet + camera-rule panel, 1080x1920 per cut at 1.5x.

Camera rule (2 steps, no per-cut panning):
  Stage 1 CLOSE  30.0-39.0 E, 37.2-24.2 N   local eras: Egypt in Canaan, Israel/Judah
  Stage 2 WIDE   25.0-49.0 E, 46.5-9.9 N    empires: Assyria, Babylon, Persia, Rome

Borders: Cliopatria (Seshat Global History Databank) v0.21, CC BY 4.0, row-dated
(FromYear..ToYear, Area in km²). Basemap: NASA GIBS Blue Marble Shaded Relief +
Bathymetry (public domain). Coast/rivers/modern borders: Natural Earth 10m (PD).

  python3 bible_empires.py still 04
  python3 bible_empires.py sheet
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import LineString, Polygon, box, shape
from shapely.ops import polylabel, unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import anim_flag as A          # noqa: E402
import bible_data as BD         # noqa: E402

S = 1.5
W, H = 1080, 1920
CW, CH = int(W * S), int(H * S)
OUT = HERE / "out_bible"
OUT.mkdir(exist_ok=True)
FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
MONT_BLACK = str(FONT / "Montserrat-Black.ttf")
MONT_B = str(FONT / "Montserrat-Bold.ttf")
MONT_SB = str(FONT / "Montserrat-SemiBold.ttf")
MONT_M = str(FONT / "Montserrat-Medium.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"

WHITE = (255, 255, 255)
CREAM = (250, 244, 232)
GOLD = (240, 196, 122)
SEA_LINE = (170, 198, 210)

STAGES = {
    "S1": dict(lon0=31.8, lon1=39.3, top_lat=36.6),
    "S2": dict(lon0=25.0, lon1=49.0, top_lat=48.0),
}


def _merc(lat):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(max(-85, min(85, lat))) / 2)))


def _lat(y):
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


class Cam:
    def __init__(self, lon0, lon1, top_lat, w=CW, h=CH):
        self.lon0, self.lon1, self.top_lat = lon0, lon1, top_lat
        self.w, self.h = w, h
        self.x_span = lon1 - lon0
        self.y_top = _merc(top_lat)
        self.y_span = self.x_span * h / w

    def px(self, lon, lat):
        return ((lon - self.lon0) / self.x_span * self.w,
                (self.y_top - _merc(lat)) / self.y_span * self.h)

    def ring(self, coords):
        return [self.px(*c[:2]) for c in coords]

    def lat_bottom(self):
        return _lat(self.y_top - self.y_span)

    def box(self):
        return box(self.lon0, self.lat_bottom(), self.lon1, self.top_lat)


CAMS = {k: Cam(**v) for k, v in STAGES.items()}


# ---------------------------------------------------------------- land / rivers / modern
_cache = {}


def land():
    if "land" not in _cache:
        import shapefile
        reg = box(18.0, -2.0, 58.0, 50.0)
        gs = []
        r = shapefile.Reader("/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp")
        for shp in r.iterShapes():
            b = shp.bbox
            if b[2] < reg.bounds[0] or b[0] > reg.bounds[2] or b[3] < reg.bounds[1] or b[1] > reg.bounds[3]:
                continue
            g = shape(shp.__geo_interface__)
            if not g.is_valid:
                g = g.buffer(0)
            gs.append(g.intersection(reg))
        _cache["land"] = unary_union(gs)
    return _cache["land"]


def countries():
    if "countries" not in _cache:
        import shapefile
        reg = box(18.0, -2.0, 58.0, 50.0)
        out = []
        r = shapefile.Reader("/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp")
        f = [x[0] for x in r.fields[1:]]
        for rec, shp in zip(r.iterRecords(), r.iterShapes()):
            b = shp.bbox
            if b[2] < reg.bounds[0] or b[0] > reg.bounds[2] or b[3] < reg.bounds[1] or b[1] > reg.bounds[3]:
                continue
            d = dict(zip(f, rec))
            g = shape(shp.__geo_interface__)
            if not g.is_valid:
                g = g.buffer(0)
            out.append((d.get("NAME_EN") or d.get("NAME"), g.intersection(reg)))
        _cache["countries"] = out
    return _cache["countries"]


RIVER_NAMES = ("Nile", "Tigris", "Euphrates", "Jordan", "Orontes")


def rivers():
    if "rivers" not in _cache:
        import shapefile
        r = shapefile.Reader(str(HERE / "data/ne_rivers/ne_10m_rivers_lake_centerlines.shp"))
        f = [x[0] for x in r.fields[1:]]
        out = []
        for rec, shp in zip(r.iterRecords(), r.iterShapes()):
            d = dict(zip(f, rec))
            if d.get("name_en") in RIVER_NAMES and shp.bbox[2] > 24 and shp.bbox[0] < 50:
                out.append(LineString([(round(x, 4), round(y, 4)) for x, y in shp.points]))
        _cache["rivers"] = out
    return _cache["rivers"]


def land_mask(cam):
    m = Image.new("L", (cam.w, cam.h), 0)
    d = ImageDraw.Draw(m)
    for g in getattr(land(), "geoms", [land()]):
        if g.geom_type != "Polygon":
            continue
        d.polygon(cam.ring(g.exterior.coords), fill=255)
        for r in g.interiors:
            d.polygon(cam.ring(r.coords), fill=0)
    return m


# ---------------------------------------------------------------- basemap
def _mercf(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def plate_crop(meta, cam):
    wp, ox, oy = meta["wp"], meta["ox"], meta["oy"]
    plate = Image.open(meta["file"]).convert("RGB")
    x0 = (cam.lon0 + 180) / 360 * wp
    x1 = (cam.lon1 + 180) / 360 * wp
    y0 = _mercf(cam.top_lat) * wp
    y1 = y0 + (x1 - x0) * cam.h / cam.w
    b = tuple(int(round(v)) for v in (x0 - ox, y0 - oy, x1 - ox, y1 - oy))
    assert b[0] >= 0 and b[1] >= 0 and b[2] <= plate.width and b[3] <= plate.height, (b, plate.size)
    return plate.crop(b).resize((cam.w, cam.h), Image.LANCZOS)


def grade(raw, lm):
    """Daylight satellite grade tuned for the Near East: warm sand land, deep teal sea."""
    a = np.asarray(raw).astype(np.float32) / 255.0
    out = np.empty_like(a)
    yy = np.arange(CH, dtype=np.float32)[:, None]
    xx = np.arange(CW, dtype=np.float32)[None, :]
    nx = (xx - CW / 2) / (CW / 2)
    ny = (yy - CH / 2) / (CH / 2)
    rr = np.sqrt(nx * nx * 0.82 + ny * ny)
    vig = np.clip(1.0 - 0.12 * np.power(np.clip(rr, 0, 1.6), 2.2), 0.78, 1.0)
    rng = np.random.default_rng(7)
    lmF = (np.asarray(lm).astype(np.float32) / 255.0)[..., None]
    lmF = lmF * lmF * (3 - 2 * lmF)
    for y0 in range(0, CH, 384):
        y1 = min(CH, y0 + 384)
        b = a[y0:y1]
        L = np.power(b[..., 0] * 0.299 + b[..., 1] * 0.587 + b[..., 2] * 0.114, 0.80)
        blur = np.asarray(Image.fromarray((L * 255).clip(0, 255).astype(np.uint8))
                          .filter(ImageFilter.GaussianBlur(9 * S))).astype(np.float32) / 255
        L = np.clip(L + 0.60 * (L - blur), 0, 1)
        land_t = np.stack([L * 0.85 + 0.140, L * 0.80 + 0.130, L * 0.68 + 0.100], -1)
        sea_t = np.stack([L * 0.35 + 0.090, L * 0.55 + 0.170, L * 0.75 + 0.250], -1)
        band = land_t * lmF[y0:y1] + sea_t * (1 - lmF[y0:y1])
        band *= vig[y0:y1][..., None]
        band += rng.normal(0, 0.004, (y1 - y0, CW, 1)).astype(np.float32)
        out[y0:y1] = np.clip(band * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out.astype(np.uint8))


_base = {}


def base_plate(stage):
    if stage not in _base:
        cam = CAMS[stage]
        meta = json.loads((HERE / "data" / f"{'bible_s1_z8' if stage == 'S1' else 'bible_s2_z7'}.json").read_text())
        raw = plate_crop(meta, cam)
        lm = land_mask(cam)
        img = grade(raw, lm).convert("RGBA")
        # faint modern borders (15 %), under everything else
        lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for name, g in countries():
            for gg in getattr(g, "geoms", [g]):
                if gg.geom_type != "Polygon":
                    continue
                pts = cam.ring(gg.exterior.coords)
                if len(pts) < 2:
                    continue
                _dashed(d, [(p[0] + 1.1 * S, p[1] + 1.1 * S) for p in pts], (0, 0, 0, 46), int(2.0 * S), (9, 7))
                _dashed(d, pts, (236, 243, 250, 62), int(1.5 * S), (9, 7))
        img.alpha_composite(lay)
        # coastline
        lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for g in getattr(land(), "geoms", [land()]):
            if g.geom_type != "Polygon":
                continue
            pts = cam.ring(g.exterior.coords)
            if len(pts) > 1:
                d.line(pts, fill=SEA_LINE + (110,), width=int(2.2 * S), joint="curve")
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6 * S)))
        # rivers are drawn on top of the fills (rivers_on_top)
        _base[stage] = dict(img=img, rgb=np.asarray(img.convert("RGB")), land=lm)
    return _base[stage]


def _dashed(d, pts, color, width, dash):
    acc, on, seg = 0.0, True, [pts[0]]
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b)
        if on:
            seg.append(b)
            acc += L
            if acc >= dash[1]:
                d.line(seg, fill=color, width=width, joint="curve")
                seg, acc, on = [b], 0.0, False
        else:
            acc += L
            if acc >= dash[0]:
                seg, acc, on = [b, b], 0.0, True
    if len(seg) > 1:
        d.line(seg, fill=color, width=width, joint="curve")


# ---------------------------------------------------------------- fill
def _raster(cam, geom, clip):
    m = Image.new("L", (cam.w, cam.h), 0)
    d = ImageDraw.Draw(m)
    g = geom.intersection(clip)
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.area <= 0:
            continue
        d.polygon(cam.ring(p.exterior.coords), fill=255)
        for r in p.interiors:
            d.polygon(cam.ring(r.coords), fill=0)
    return m


def relief_of(base_rgb, y0, y1, x0, x1, mask_crop):
    bl = A.lum(base_rgb[y0:y1, x0:x1].astype(np.float32))
    im = Image.fromarray(np.clip(bl, 0, 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(9))
    bl = np.asarray(im.filter(ImageFilter.GaussianBlur(40.0 * S))).astype(np.float32)
    inside = np.asarray(mask_crop)[: bl.shape[0], : bl.shape[1]] > 128
    vals = bl[inside] if inside.any() else bl.ravel()
    lo, hi = float(np.percentile(vals, 4)), float(np.percentile(vals, 96))
    if hi - lo < 1e-6:
        return np.ones_like(bl)
    return np.clip((bl - lo) / (hi - lo), 0.0, 1.0)


def fill_territory(img, base, cam, geom, color, opacity=1.0, contour=True):
    """Empire colour + 22 % terrain relief; crisp contour, cream hairline, shadow."""
    mask = _raster(cam, geom, land())
    if not mask.getbbox():
        return None
    x0, y0, x1, y1 = mask.getbbox()
    shade = relief_of(base["rgb"], y0, y1, x0, x1, mask.crop((x0, y0, x1, y1)))[..., None]
    yy = np.linspace(0, 1, max(1, y1 - y0))[:, None, None]
    col = np.array(color, np.float32)[None, None, :]
    plate = col * (1.05 - 0.09 * yy)                      # top-light
    out = plate * (1.0 - 0.22 * (1.0 - shade))            # 22 % relief
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    lay.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))
    lay.putalpha(mask.point(lambda v: int(v * opacity)))
    if opacity > 0.95:
        sh = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
        sh.paste((4, 5, 7, 170), (0, 0), mask.filter(ImageFilter.GaussianBlur(9 * S)).point(lambda v: int(v * 0.60)))
        sh = sh.transform(sh.size, Image.AFFINE, (1, 0, 0, 0, 1, -7 * S), resample=Image.BICUBIC)
        img.alpha_composite(sh)
    img.alpha_composite(lay)
    er = mask.filter(ImageFilter.MinFilter(9))
    rim = ImageChops.subtract(mask, er)
    dark = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    dark.paste((0, 0, 0, 255), (0, 0), rim.point(lambda v: int(v * 0.24 * opacity)))
    img.alpha_composite(dark)
    ol = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ol)
    clip = geom.intersection(land())
    for g in getattr(clip, "geoms", [clip]):
        if g.geom_type != "Polygon":
            continue
        ring = cam.ring(g.exterior.coords)
        if contour:
            d.line(ring + [ring[0]], fill=(8, 6, 5, 255), width=int(3.4 * S), joint="curve")
            d.line(ring + [ring[0]], fill=(255, 252, 242, 165), width=max(1, int(1.2 * S)), joint="curve")
        else:
            d.line(ring + [ring[0]], fill=(255, 246, 222, int(215 * opacity)), width=int(2.0 * S), joint="curve")
        for r in g.interiors:
            ri = cam.ring(r.coords)
            d.line(ri + [ri[0]], fill=(8, 6, 5, 255), width=int(2.0 * S), joint="curve")
    img.alpha_composite(ol)
    return mask


def outline_dashed(img, cam, geom, color=(255, 238, 200, 215), width=3.2, dash=(15, 12)):
    clip = geom.intersection(land())
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for g in getattr(clip, "geoms", [clip]):
        if g.geom_type != "Polygon":
            continue
        for coords in [g.exterior.coords] + [r.coords for r in g.interiors]:
            pts = cam.ring(list(coords))
            if len(pts) < 2:
                continue
            _dashed(d, pts + [pts[0]], (10, 8, 6, 150), int((width + 2.2) * S), (dash[0] * S, dash[1] * S))
            _dashed(d, pts + [pts[0]], color, int(width * S), (dash[0] * S, dash[1] * S))
    img.alpha_composite(lay)


def rivers_on_top(img, cam, alpha=185):
    """The Nile / Tigris / Euphrates / Jordan stay legible on top of an empire fill."""
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for rv in rivers():
        ln = rv.intersection(land())
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type != "LineString" or part.length < 0.05:
                continue
            pts = cam.ring(list(part.coords))
            if len(pts) < 2:
                continue
            d.line(pts, fill=(14, 26, 34, 95), width=int(2.8 * S), joint="curve")
            d.line(pts, fill=(176, 220, 236, alpha), width=int(1.7 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.4 * S)))


# ---------------------------------------------------------------- text
def measure(text, size, font_path=MONT_BLACK, tracking=0.0):
    f = ImageFont.truetype(font_path, max(6, int(size * S)))
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    wd = sum(d.textlength(c, font=f) for c in text) + tracking * size * S * max(0, len(text) - 1)
    bb = f.getbbox(text)
    return wd / S, (bb[3] - bb[1]) / S, f


def paste_text(img, text, cx, y_top, size, font_path=MONT_BLACK, tracking=0.0,
               fill=WHITE, stroke=1.1, shadow=True, alpha=1.0):
    f = ImageFont.truetype(font_path, max(6, int(size * S)))
    lay = A.text_layer(text, f, tracking * size * S, tuple(fill) + (255,),
                       stroke=max(1, int(round(stroke * S))), stroke_fill=(6, 8, 10, 135),
                       shadow=((0, int(3 * S)), 8 * S, (0, 0, 0), 200) if shadow else None)
    A.paste_layer(img, lay, cx * S - lay["w"] / 2 - lay["ox"], y_top * S - lay["oy"], alpha)
    return (cx - lay["w"] / 2 / S, y_top, cx + lay["w"] / 2 / S, y_top + lay["h"] / S)


def paste_text_left(img, text, x_left, y_top, size, font_path=MONT_B, tracking=0.12,
                    fill=CREAM, stroke=0.9, shadow=True, alpha=1.0):
    f = ImageFont.truetype(font_path, max(6, int(size * S)))
    lay = A.text_layer(text, f, tracking * size * S, tuple(fill) + (255,),
                       stroke=max(1, int(round(stroke * S))), stroke_fill=(8, 8, 8, 150),
                       shadow=((0, int(2 * S)), 5 * S, (0, 0, 0), 185) if shadow else None)
    A.paste_layer(img, lay, x_left * S - lay["ox"], y_top * S - lay["oy"], alpha)
    return (x_left, y_top, x_left + lay["w"] / S, y_top + lay["h"] / S)


# ---------------------------------------------------------------- top block
def top_block(img, name, year, hook, name_size=84, year_size=110, hook_size=32,
              band=(0.105, 0.238)):
    y0, y1 = band[0] * H, band[1] * H
    wn, hn, _ = measure(name, name_size)
    wy, hy, _ = measure(year, year_size)
    wh, hh, _ = measure(hook, hook_size, MONT_B, 0.15)
    while max(wn, wy, wh) > 1000 and name_size > 30:
        name_size *= 0.96
        year_size *= 0.96
        hook_size *= 0.97
        wn, hn, _ = measure(name, name_size)
        wy, hy, _ = measure(year, year_size)
        wh, hh, _ = measure(hook, hook_size, MONT_B, 0.15)
    total = hn + 8 + hy + 16 + hh
    y = (y0 + y1) / 2 - total / 2
    r1 = paste_text(img, name, W / 2, y, name_size, tracking=0.012)
    r2 = paste_text(img, year, W / 2, r1[3] + 8, year_size, tracking=0.018)
    r3 = paste_text(img, hook, W / 2, r2[3] + 16, hook_size, MONT_B, tracking=0.15,
                    fill=GOLD, stroke=1.0)
    return [r1, r2, r3]


def hook_card(img):
    """Opening card: 3 punchy lines + small subtitle."""
    lines = ["ONE CITY.", "5 EMPIRES.", "1,500 YEARS."]
    band = (0.100, 0.250)
    y0, y1 = band[0] * H, band[1] * H
    size = 106
    widest = max(measure(l, size)[0] for l in lines)
    while widest > 960 and size > 30:
        size *= 0.96
        widest = max(measure(l, size)[0] for l in lines)
    _, lh, _ = measure("H", size)
    gap = lh * 0.24
    sub_size = 30
    _, sh, _ = measure("X", sub_size, MONT_B, 0.2)
    total = 3 * lh + 2 * gap + 34 + sh
    y = (y0 + y1) / 2 - total / 2
    rects = []
    for ln in lines:
        r = paste_text(img, ln, W / 2, y, size, tracking=0.005)
        rects.append(r)
        y += lh + gap
    y += 34 - gap
    rects.append(paste_text(img, "BIBLICAL EMPIRES · 1500 BC – AD 100", W / 2, y, sub_size,
                            MONT_B, tracking=0.2, fill=GOLD, stroke=1.0))
    return rects


# ---------------------------------------------------------------- map furniture
def bright(color, t=0.45):
    return tuple(int(round(c + (255 - c) * t)) for c in color)


def pin(img, cam, accent=GOLD, label="JERUSALEM", side="right"):
    x, y = cam.px(35.2137, 31.7683)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    acc = bright(accent, 0.35)
    # soft dark halo so the rings read on sand and on fills
    d.ellipse([x - 58 * S, y - 58 * S, x + 58 * S, y + 58 * S], fill=(0, 0, 0, 46))
    for rr, wd, al in ((54, 1.3, 58), (40, 1.7, 104), (27, 2.4, 176)):
        d.ellipse([x - rr * S, y - rr * S, x + rr * S, y + rr * S],
                  outline=acc + (al,), width=max(1, int(wd * S)))
    # crosshair ticks
    for a in (0, 90, 180, 270):
        rad = math.radians(a)
        d.line([(x + math.cos(rad) * 16 * S, y + math.sin(rad) * 16 * S),
                (x + math.cos(rad) * 22 * S, y + math.sin(rad) * 22 * S)],
               fill=(255, 246, 226, 220), width=int(1.6 * S))
    d.ellipse([x - 9 * S, y - 9 * S, x + 9 * S, y + 9 * S],
              outline=(255, 248, 232, 250), width=int(3.0 * S))
    d.ellipse([x - 3.4 * S, y - 3.4 * S, x + 3.4 * S, y + 3.4 * S], fill=(255, 236, 192, 255))
    img.alpha_composite(lay)
    tw, th, _ = measure(label, 26, MONT_B, 0.18)
    gap = 31
    if side == "right":
        rect = paste_text_left(img, label, (x + gap * S) / S, (y - th / 2) / S, 26, MONT_B,
                               tracking=0.18, fill=(255, 240, 208), stroke=1.0)
    else:
        rect = paste_text_left(img, label, (x - gap * S) / S - tw, (y - th / 2) / S, 26, MONT_B,
                               tracking=0.18, fill=(255, 240, 208), stroke=1.0)
    return (x / S, y / S), rect


def city(img, cam, lon, lat, label=None, size=23, dx=12, dy=0, alpha=1.0, side="right"):
    x, y = cam.px(lon, lat)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([x - 4.4 * S, y - 4.4 * S, x + 4.4 * S, y + 4.4 * S], fill=(255, 250, 236, 240),
              outline=(10, 9, 8, 220), width=int(1.2 * S))
    img.alpha_composite(lay)
    if not label:
        return None
    tw, th, _ = measure(label, size, MONT_SB, 0.13)
    if side == "right":
        xl, yl = (x + dx * S) / S, (y - th / 2 + dy) / S
    else:
        xl, yl = (x - dx * S) / S - tw, (y - th / 2 + dy) / S
    return paste_text_left(img, label, xl, yl, size, MONT_SB, tracking=0.13,
                           fill=(246, 240, 228), stroke=0.9, alpha=alpha)


def paste_text_right(img, text, x_right, y_center, size, font_path=MONT_SB, tracking=0.12,
                     fill=CREAM, stroke=0.9):
    tw, th, _ = measure(text, size, font_path, tracking)
    return paste_text_left(img, text, x_right - tw, y_center - th / 2, size, font_path,
                           tracking=tracking, fill=fill, stroke=stroke)


def leader(img, cam, a, b, color=(255, 240, 208, 180)):
    d = ImageDraw.Draw(img)
    d.line([cam.px(*a), cam.px(*b)], fill=color, width=int(1.4 * S))


def _bez(p0, p1, p2, t):
    u = 1 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
            u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


def catmull(pts, n=140):
    """Smooth deterministic curve through lon/lat waypoints (centripetal-ish)."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        for k in range(n // (len(p) - 3)):
            t = k / max(1, (n // (len(p) - 3)))
            t2, t3 = t * t, t * t * t
            out.append((0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                               (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 +
                               (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3),
                        0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                               (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 +
                               (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)))
    out.append(pts[-1])
    return out


def campaign(img, cam, waypoints, color, width=13, head=30, dashed=False, alpha=255):
    """Tapered campaign vector through lon/lat waypoints + arrow head at the end."""
    wl = catmull(waypoints, 150)
    pts = [cam.px(*p) for p in wl]
    L = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
    # trim end for the head
    cut = head * S * 0.8
    acc, trimmed = 0.0, [pts[0]]
    for a, b in zip(pts, pts[1:]):
        seg = math.dist(a, b)
        if acc + seg >= L - cut:
            f = max(0.0, (L - cut - acc) / seg)
            trimmed.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            break
        trimmed.append(b)
        acc += seg
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if dashed:
        acc, segp = 0.0, [trimmed[0]]
        for a, b in zip(trimmed, trimmed[1:]):
            segp.append(b)
            acc += math.dist(a, b)
            if acc > 15 * S:
                d.line(segp, fill=(10, 8, 6, 120), width=int((width * 0.62 + 2.4) * S), joint="curve")
                d.line(segp, fill=color + (alpha,), width=int(width * 0.62 * S), joint="curve")
                segp, acc = [b], 0.0
        if len(segp) > 1:
            d.line(segp, fill=(10, 8, 6, 120), width=int((width * 0.62 + 2.4) * S), joint="curve")
            d.line(segp, fill=color + (alpha,), width=int(width * 0.62 * S), joint="curve")
    else:
        left, right = [], []
        n = len(trimmed)
        for i, pt in enumerate(trimmed):
            t = i / max(1, n - 1)
            w = (width * (1.0 - 0.5 * t)) * S / 2
            a, b = trimmed[max(0, i - 1)], trimmed[min(n - 1, i + 1)]
            tx, ty = b[0] - a[0], b[1] - a[1]
            tl = math.hypot(tx, ty) or 1
            ox, oy = -ty / tl * w, tx / tl * w
            left.append((pt[0] + ox, pt[1] + oy))
            right.append((pt[0] - ox, pt[1] - oy))
        poly = left + right[::-1]
        d.polygon([(p[0] + 3 * S, p[1] + 4 * S) for p in poly], fill=(0, 0, 0, 105))
        d.polygon(poly, fill=color + (alpha,))
    tip = pts[-1]
    back = trimmed[-2] if len(trimmed) > 1 else pts[0]
    ang = math.atan2(tip[1] - back[1], tip[0] - back[0])
    hw = head * S * 0.60
    hpts = [tip,
            (tip[0] - math.cos(ang) * head * S + math.sin(ang) * hw,
             tip[1] - math.sin(ang) * head * S - math.cos(ang) * hw),
            (tip[0] - math.cos(ang) * head * S - math.sin(ang) * hw,
             tip[1] - math.sin(ang) * head * S + math.cos(ang) * hw)]
    d.polygon([(p[0] + 3 * S, p[1] + 4 * S) for p in hpts], fill=(0, 0, 0, 115))
    d.polygon(hpts, fill=color + (alpha,))
    img.alpha_composite(lay)
    return wl


def standard(img, cam, lon, lat, color, angle_deg=-90, kind=0, scale=1.0):
    """Small army standard (pole + shield banner in the empire colour)."""
    x, y = cam.px(lon, lat)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    k = S * scale
    # shadow
    d.ellipse([x - 9 * k, y + 4 * k, x + 9 * k, y + 9 * k], fill=(0, 0, 0, 90))
    d.line([(x, y), (x, y - 46 * k)], fill=(14, 12, 10, 235), width=max(1, int(3.2 * k)))
    d.line([(x, y), (x, y - 46 * k)], fill=(238, 228, 208, 235), width=max(1, int(1.4 * k)))
    # shield banner
    bx, by = x + 1.5 * k, y - 48 * k
    w_, h_ = 27 * k, 33 * k
    shield = [(bx, by), (bx + w_, by), (bx + w_, by + h_ * 0.62),
              (bx + w_ / 2, by + h_), (bx, by + h_ * 0.62)]
    d.polygon([(p[0] + 2.5 * k, p[1] + 3.5 * k) for p in shield], fill=(0, 0, 0, 110))
    d.polygon(shield, fill=color + (255,), outline=(12, 10, 8, 255), width=max(1, int(1.6 * k)))
    if kind == 0:
        # cream chevron
        d.line([(bx + 5 * k, by + 13 * k), (bx + w_ / 2, by + 21 * k),
                (bx + w_ - 5 * k, by + 13 * k)], fill=(255, 246, 226, 245),
               width=max(1, int(3.0 * k)), joint="curve")
    else:
        # cream star
        cx, cy, r1, r2 = bx + w_ / 2, by + h_ * 0.40, 8.5 * k, 3.6 * k
        st = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            r = r1 if i % 2 == 0 else r2
            st.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        d.polygon(st, fill=(255, 246, 226, 245))
    img.alpha_composite(lay)


def clash(img, cam, lon, lat, accent=(255, 226, 168), r=26):
    x, y = cam.px(lon, lat)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([x - r * 1.5 * S, y - r * 1.5 * S, x + r * 1.5 * S, y + r * 1.5 * S], fill=(0, 0, 0, 55))
    for i in range(8):
        a = i * math.pi / 4
        r1 = r * (1.0 if i % 2 == 0 else 0.66)
        d.line([(x + math.cos(a) * r * 0.34 * S, y + math.sin(a) * r * 0.34 * S),
                (x + math.cos(a) * r1 * S, y + math.sin(a) * r1 * S)],
               fill=(20, 16, 12, 220), width=int(5.6 * S))
    for i in range(8):
        a = i * math.pi / 4
        r1 = r * (1.0 if i % 2 == 0 else 0.66)
        d.line([(x + math.cos(a) * r * 0.34 * S, y + math.sin(a) * r * 0.34 * S),
                (x + math.cos(a) * r1 * S, y + math.sin(a) * r1 * S)],
               fill=accent + (255,), width=int(3.0 * S))
    d.ellipse([x - r * 0.36 * S, y - r * 0.36 * S, x + r * 0.36 * S, y + r * 0.36 * S],
              fill=(255, 250, 236, 255), outline=(20, 16, 12, 230), width=int(1.4 * S))
    img.alpha_composite(lay)


def inside_label(img, cam, geom, text, size=44, color=CREAM, anchor=None, max_w=600):
    if anchor is None:
        g = geom.intersection(land()).intersection(cam.box())
        parts = [p for p in getattr(g, "geoms", [g]) if p.geom_type == "Polygon" and p.area > 0.2]
        if not parts:
            return None
        main = max(parts, key=lambda p: p.area)
        c = main.centroid
        pt = c if main.contains(c) else polylabel(main, tolerance=0.005)
        x, y = cam.px(pt.x, pt.y)
    else:
        x, y = cam.px(*anchor)
    tw, th, _ = measure(text, size, MONT_BLACK, 0.12)
    while tw > max_w and size > 12:
        size *= 0.94
        tw, th, _ = measure(text, size, MONT_BLACK, 0.12)
    return paste_text(img, text, x / S, (y - th / 2) / S, size, MONT_BLACK, tracking=0.12,
                      fill=color, stroke=1.4)


# ---------------------------------------------------------------- bottom bar
def bottom_bar(img, cam, stage, year, area=None):
    """Territory readout (left), scale bar (right), proportional timeline rail."""
    rects = []
    if area:
        rects.append(paste_text_left(img, f"TERRITORY {area:,} KM²", 104, 1656, 23, MONT_B,
                                     tracking=0.14, fill=(244, 238, 226), stroke=0.8, alpha=0.95))
    km = 200 if stage == "S1" else 500
    lat_c = (cam.top_lat + cam.lat_bottom()) / 2
    wpx = (km / 111.32 / math.cos(math.radians(lat_c))) / cam.y_span * cam.h
    x1, y = 976, 1662
    x0 = x1 - wpx / S
    d = ImageDraw.Draw(img)
    d.rectangle([x0 * S, y * S, x1 * S, (y + 4.6) * S], fill=(250, 244, 232, 110))
    d.rectangle([x0 * S, y * S, ((x0 + x1) / 2) * S, (y + 4.6) * S], fill=(255, 236, 190, 255))
    d.rectangle([((x0 + x1) / 2) * S, y * S, x1 * S, (y + 4.6) * S], fill=(22, 18, 14, 220))
    rects.append(paste_text_left(img, f"{km} KM", x0, y - 33, 21, MONT_B, tracking=0.16,
                                 fill=(242, 234, 220), stroke=0.8, alpha=0.92))

    xa, xb = 104, 976
    yy = 1778
    y_start, y_end = -1500, 100
    stops = [-1400, -900, -722, -586, -539, 100]

    def X(yr):
        return xa + (yr - y_start) / (y_end - y_start) * (xb - xa)

    d.line([(xa * S, yy * S), (xb * S, yy * S)], fill=(250, 244, 232, 95), width=int(2.0 * S))
    d.line([(xa * S, yy * S), (X(year) * S, yy * S)], fill=(240, 196, 122, 230), width=int(3.2 * S))
    for yr in stops:
        xx = X(yr)
        d.ellipse([xx * S - 3.0 * S, yy * S - 3.0 * S, xx * S + 3.0 * S, yy * S + 3.0 * S],
                  fill=(250, 244, 232, 150))
    xx = X(year)
    s = 6.8
    d.polygon([(xx * S, (yy - s) * S), ((xx + s) * S, yy * S), (xx * S, (yy + s) * S),
               ((xx - s) * S, yy * S)], fill=(255, 236, 190, 255), outline=(18, 14, 10, 225))
    if xa + 55 < xx < xb - 70:
        yr_txt = f"{abs(year)} BC" if year < 0 else f"AD {year}"
        _, th, _ = measure(yr_txt, 24, MONT_B, 0.12)
        rects.append(paste_text(img, yr_txt, xx, yy - 30 - th, 24, MONT_B, tracking=0.12,
                                fill=(255, 238, 196), stroke=1.0))
    rects.append(paste_text_left(img, "1500 BC", xa, yy + 15, 22, MONT_B, tracking=0.1,
                                 fill=(236, 230, 218), stroke=0.8, alpha=0.9))
    tw, _, _ = measure("AD 100", 22, MONT_B, 0.1)
    rects.append(paste_text_left(img, "AD 100", xb - tw, yy + 15, 22, MONT_B, tracking=0.1,
                                 fill=(236, 230, 218), stroke=0.8, alpha=0.9))
    return rects


def stage_badge(img, stage):
    label = "STAGE 1 · CLOSE" if stage == "S1" else "STAGE 2 · WIDE"
    d = ImageDraw.Draw(img)
    d.rectangle([44 * S, 54 * S, 48 * S, 88 * S], fill=(240, 196, 122, 255))
    return paste_text_left(img, label, 60, 58, 21, MONT_B, tracking=0.2,
                           fill=(252, 246, 234), stroke=0.8, alpha=0.95)


# ---------------------------------------------------------------- cuts
COLORS = dict(egypt=(52, 132, 122), israel=(108, 136, 58), judah=(190, 138, 56),
              assyria=(86, 98, 112), babylon=(56, 74, 136), persia=(104, 54, 88),
              rome=(122, 72, 62))

CUTS = [
    dict(tag="01", kind="intro", stage="S2", year=-1500,
         note="인트로 · 광역(S2) · ONE CITY 훅 + 예루살렘 핀"),
    dict(tag="02", kind="egypt", stage="S2", year=-1400, name="EGYPT", year_txt="1400 BC",
         hook="CANAAN UNDER THE PHARAOHS", note="이집트 신왕국 · 와이드(S2) · 나일→가나안"),
    dict(tag="03", kind="israel", stage="S1", year=-900, name="ISRAEL & JUDAH", year_txt="900 BC",
         hook="THE HOMELAND DIVIDES", note="분열 왕국 · 클로즈(S1) · 이스라엘/유다"),
    dict(tag="04", kind="assyria", stage="S2", year=-722, name="ASSYRIAN EMPIRE", year_txt="722 BC",
         hook="NORTHERN ISRAEL FALLS", note="신아시리아 · 와이드(S2) · 니네베→사마리아"),
    dict(tag="05", kind="babylon", stage="S2", year=-586, name="BABYLONIAN EMPIRE", year_txt="586 BC",
         hook="JERUSALEM DESTROYED", note="신바빌로니아 · 와이드(S2) · 바빌론↔예루살렘"),
    dict(tag="06", kind="persia", stage="S2", year=-539, name="PERSIAN EMPIRE", year_txt="539 BC",
         hook="CYRUS ALLOWS RETURN", note="아케메네스 · 와이드(S2) · 바빌론 함락→귀환"),
    dict(tag="07", kind="rome", stage="S2", year=100, name="ROMAN EMPIRE", year_txt="AD 100",
         hook="NEW TESTAMENT ERA", note="로마 · 와이드(S2) · 시리아→유대"),
]


def draw_cut(c):
    stage = c["stage"]
    cam = CAMS[stage]
    base = base_plate(stage)
    img = base["img"].copy()
    rects, tags = [], []

    def add(rect, tag):
        if rect:
            rects.append(rect)
            tags.append(tag)

    area = None
    if c["kind"] == "egypt":
        pr, g = BD.load("egypt_1400")
        fill_territory(img, base, cam, g, COLORS["egypt"])
        # Nile -> coastal road -> Megiddo
        route = [(31.25, 29.85), (31.62, 30.30), (32.3, 30.72), (33.3, 30.80), (34.3, 31.15), (34.9, 31.85), (35.19, 32.58)]
        campaign(img, cam, route, (255, 234, 190), width=12, head=27)
        standard(img, cam, 33.25, 30.98, COLORS["egypt"], scale=0.9)
        add(city(img, cam, 31.25, 29.85, "MEMPHIS", 23, dx=13), "MEMPHIS")
        add(city(img, cam, 35.19, 32.58, "MEGIDDO", 22, dx=14, dy=-20), "MEGIDDO")
        area = pr["area_km2"]
    elif c["kind"] == "israel":
        pi, gi = BD.load("israel_900")
        pj, gj = BD.load("judah_900")
        fill_territory(img, base, cam, gi, COLORS["israel"])
        fill_territory(img, base, cam, gj, COLORS["judah"])
        add(inside_label(img, cam, gi, "ISRAEL", size=33, anchor=(35.35, 32.95)), "ISRAEL")
        _jx, _jy = cam.px(34.86, 31.52)
        add(paste_text_right(img, "JUDAH", (_jx - 18 * S) / S, _jy / S, 24, MONT_SB, tracking=0.14,
                             fill=CREAM, stroke=0.9), "JUDAH")
        add(city(img, cam, 35.19, 32.28, None), None)
        area = pi["area_km2"] + pj["area_km2"]
    elif c["kind"] == "assyria":
        pa, g = BD.load("assyria_722")
        fill_territory(img, base, cam, g, COLORS["assyria"])
        outline_dashed(img, cam, BD.load("israel_900")[1])
        campaign(img, cam, [(43.15, 36.36), (41.6, 35.7), (39.4, 34.9), (37.3, 33.9),
                            (36.2, 33.2), (35.35, 32.5)], (255, 234, 190), width=13, head=28)
        standard(img, cam, 38.5, 34.6, COLORS["assyria"], scale=0.95)
        standard(img, cam, 36.35, 33.25, COLORS["assyria"], scale=0.95, kind=1)
        clash(img, cam, 35.19, 32.28, r=24)
        add(city(img, cam, 43.15, 36.36, "NINEVEH", 23, dx=14), "NINEVEH")
        leader(img, cam, (35.19, 32.28), (34.25, 32.62))
        add(city(img, cam, 35.19, 32.28, None), None)
        _sx, _sy = cam.px(34.25, 32.62)
        add(paste_text_left(img, "SAMARIA", (_sx - 104 * S) / S, (_sy - 12 * S) / S, 21, MONT_SB,
                            tracking=0.13, fill=(246, 240, 228), stroke=0.9), "SAMARIA")
        add(inside_label(img, cam, g, "ASSYRIA", size=42, anchor=(42.4, 34.9)), "ASSYRIA")
        area = pa["area_km2"]
    elif c["kind"] == "babylon":
        pb, g = BD.load("babylon_586")
        fill_territory(img, base, cam, g, COLORS["babylon"])
        campaign(img, cam, [(44.42, 32.54), (42.2, 32.9), (39.6, 32.6), (37.2, 32.0),
                            (35.9, 31.75), (35.3, 31.78)], (255, 234, 190), width=13, head=28)
        campaign(img, cam, [(35.5, 32.05), (36.8, 32.75), (39.2, 33.35), (41.8, 33.55),
                            (43.6, 33.4), (44.25, 33.0)], (240, 198, 142), width=7, head=21, dashed=True)
        _ex, _ey = cam.px(38.0, 33.02)
        add(paste_text(img, "EXILE", _ex / S, (_ey - 30 * S) / S, 19, MONT_B, tracking=0.22,
                       fill=(246, 214, 162), stroke=0.9), "EXILE")
        standard(img, cam, 41.1, 32.85, COLORS["babylon"], scale=0.95)
        standard(img, cam, 37.5, 32.0, COLORS["babylon"], scale=0.95, kind=1)
        clash(img, cam, 35.25, 31.8, r=24)
        add(city(img, cam, 44.42, 32.54, "BABYLON", 23, dx=14), "BABYLON")
        add(inside_label(img, cam, g, "BABYLONIA", size=40, anchor=(42.2, 33.9)), "BABYLONIA")
        area = pb["area_km2"]
    elif c["kind"] == "persia":
        pp, g = BD.load("persia_539")
        fill_territory(img, base, cam, BD.load("babylon_586")[1], COLORS["babylon"],
                       opacity=0.85, contour=False)
        fill_territory(img, base, cam, g, COLORS["persia"])
        campaign(img, cam, [(48.7, 34.1), (47.0, 33.3), (45.6, 32.9), (44.5, 32.6)],
                 (255, 234, 190), width=14, head=28)
        campaign(img, cam, [(44.1, 32.75), (41.6, 32.85), (39.0, 32.5), (37.0, 32.0),
                            (35.5, 31.82)], (240, 200, 146), width=7, head=21, dashed=True)
        _rx, _ry = cam.px(38.6, 32.2)
        add(paste_text(img, "RETURN", _rx / S, (_ry - 26 * S) / S, 19, MONT_B, tracking=0.2,
                       fill=(246, 214, 162), stroke=0.9), "RETURN")
        standard(img, cam, 46.2, 33.05, COLORS["persia"], scale=1.0)
        clash(img, cam, 44.42, 32.54, r=22)
        add(city(img, cam, 44.42, 32.54, "BABYLON", 22, dx=0, dy=-16, side="right"), "BABYLON")
        add(inside_label(img, cam, g, "PERSIA", size=44, anchor=(43.6, 37.5)), "PERSIA")

        area = pp["area_km2"]
    elif c["kind"] == "rome":
        pr_, g = BD.load("rome_100")
        fill_territory(img, base, cam, g, COLORS["rome"])
        campaign(img, cam, [(36.16, 36.2), (36.0, 34.6), (35.7, 33.4), (35.35, 32.3),
                            (35.25, 31.9)], (255, 234, 190), width=13, head=26)
        standard(img, cam, 35.85, 34.0, COLORS["rome"], scale=0.95)
        clash(img, cam, 35.25, 31.82, r=22)
        add(city(img, cam, 36.16, 36.2, "ANTIOCH", 22, dx=14, dy=-16), "ANTIOCH")
        add(city(img, cam, 29.92, 31.2, "ALEXANDRIA", 22, dx=12, dy=30), "ALEXANDRIA")
        area = pr_["area_km2"]

    rivers_on_top(img, cam)
    accent = COLORS[c["kind"]] if c["kind"] in COLORS else GOLD
    pin_side = "left" if c["kind"] in ("babylon", "persia", "rome") else "right"
    pinpos, pinrect = pin(img, cam, accent=accent, side=pin_side)
    add(pinrect, "JERUSALEM")

    if c["kind"] == "intro":
        pts = [(31.2, 30.2), (32.6, 31.2), (34.2, 32.4), (35.4, 33.5), (36.6, 34.5),
               (38.4, 35.5), (40.2, 36.0), (42.0, 36.2), (44.0, 35.6), (45.6, 34.4)]
        wl = catmull(pts, 160)
        pl = [cam.px(*p) for p in wl]
        lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        _dashed(d, pl, (255, 234, 190, 245), int(3.4 * S), (17 * S, 9 * S))
        img.alpha_composite(lay)
        _cx, _cy = cam.px(41.5, 35.35)
        add(paste_text(img, "THE FERTILE CRESCENT", _cx / S, (_cy + 18 * S) / S, 24, MONT_B,
                       tracking=0.18, fill=(255, 238, 200), stroke=1.0), "CRESCENT")
        # subtle modern country labels: today's map under the ancient one
        for nm, lo, la, sz in (("TURKEY", 33.0, 39.2, 20), ("IRAQ", 45.6, 31.6, 19),
                               ("EGYPT", 30.2, 27.2, 19), ("SAUDI ARABIA", 41.0, 25.2, 19)):
            x, y = cam.px(lo, la)
            paste_text(img, nm, x / S, (y - 10) / S, sz, MONT_SB, tracking=0.22,
                       fill=(248, 244, 236), stroke=0.7, shadow=True, alpha=0.62)
        add(stage_badge(img, stage), "BADGE")
        rects += hook_card(img)
    else:
        add(stage_badge(img, stage), "BADGE")
        rects += top_block(img, c["name"], c["year_txt"], c["hook"])

    scr = np.zeros((CH, 1, 4), np.float32)
    yy = np.arange(CH)[:, None]
    a = np.clip((yy - 1460) / (CH - 1460), 0, 1) ** 1.6 * 78
    scr[:, 0, 3] = a[:, 0]
    scr[:, 0, :3] = 4
    img.alpha_composite(Image.fromarray(scr.astype(np.uint8)).resize((CW, CH)))
    rects += bottom_bar(img, cam, stage, c["year"], area)
    return img.convert("RGB"), dict(tag=c["tag"], stage=stage, area=area,
                                    pin=pinpos, rects=rects, tags=tags)


def overlaps(rects, tags):
    bad = []
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            if not (a[2] <= b[0] + 1 or a[0] >= b[2] - 1 or a[3] <= b[1] + 1 or a[1] >= b[3] - 1):
                bad.append((tags[i], tags[j], [round(v) for v in a], [round(v) for v in b]))
    return bad


# ---------------------------------------------------------------- camera-rule panel
def stage_panel():
    cam = CAMS["S2"]
    img = base_plate("S2")["img"].copy()
    c1 = CAMS["S1"]
    x0, y0 = cam.px(c1.lon0, c1.top_lat)
    x1, y1 = cam.px(c1.lon1, c1.lat_bottom())
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x1, y1], outline=(255, 230, 180, 255), width=int(3.4 * S))
    d.rectangle([x0 - 2 * S, y0 - 2 * S, x1 + 2 * S, y1 + 2 * S],
                outline=(20, 16, 12, 170), width=int(1.2 * S))
    pin(img, cam, accent=GOLD, label="JERUSALEM")
    # labels
    paste_text(img, "STAGE 1", (x0 + x1) / 2 / S, (y0 - 58 * S) / S, 34, MONT_BLACK,
               tracking=0.12, fill=(255, 236, 196))
    paste_text(img, "CLOSE · 7.5°", (x0 + x1) / 2 / S, (y0 - 26 * S) / S, 22, MONT_B,
               tracking=0.16, fill=(255, 236, 196))
    paste_text(img, "STAGE 2 · WIDE · 24°", 540, 1680, 26, MONT_B, tracking=0.16,
               fill=(255, 238, 198))
    paste_text(img, "ONE FRAME, TWO STEPS", 540, 120, 40, MONT_BLACK, tracking=0.1)
    return img.convert("RGB")


def legend_panel():
    img = Image.new("RGBA", (CW, CH), (16, 15, 14, 255))
    d = ImageDraw.Draw(img)
    for i in range(0, CH, 6):
        pass
    # frame
    d.rectangle([34 * S, 34 * S, CW - 34 * S, CH - 34 * S], outline=(70, 64, 56, 255),
                width=int(1.6 * S))
    paste_text(img, "HOW TO READ THE MAP", W / 2, 120, 46, MONT_BLACK, tracking=0.06)
    paste_text(img, "표식 6종 — 제국의 이동과 함락", W / 2, 196, 25, KR, tracking=0.02,
               fill=GOLD)
    rows = [
        ("shield", "ARMY COLUMN", "침공 경로를 따라 이동하는 부대·기치"),
        ("clash", "CLASH", "함락 지점 (사마리아 · 예루살렘 · 바빌론)"),
        ("ring", "JERUSALEM PIN", "2단 줌에서도 고정되는 기준점 — 제국 색으로 맥동"),
        ("arrow", "INVASION", "제국의 침공 방향"),
        ("dash", "EXILE / RETURN", "강제 이주와 귀환 (점선 화살표)"),
        ("line", "MODERN BORDER", "오늘의 국경 — 15% 점선 배경"),
    ]
    y = 320
    for kind, name, note in rows:
        cy = y + 46
        acc = (120, 150, 170)
        if kind == "shield":
            col = COLORS["assyria"]
            bx, by = 190, cy - 44
            d.line([(bx, by + 88), (bx, by + 6)], fill=(238, 228, 208, 255), width=int(3 * S))
            sh = [(bx, by), (bx + 66, by), (bx + 66, by + 46), (bx + 33, by + 74), (bx, by + 46)]
            d.polygon(sh, fill=col + (255,), outline=(12, 10, 8, 255), width=int(2 * S))
            d.line([(bx + 10, by + 26), (bx + 33, by + 42), (bx + 56, by + 26)],
                   fill=(255, 246, 226, 255), width=int(4 * S))
        elif kind == "clash":
            cx, cy2, r = 224, cy, 40
            for i in range(8):
                a = i * math.pi / 4
                r1 = r * (1.0 if i % 2 == 0 else 0.66)
                d.line([(cx + math.cos(a) * r * 0.34 * S, cy2 + math.sin(a) * r * 0.34 * S),
                        (cx + math.cos(a) * r1 * S, cy2 + math.sin(a) * r1 * S)],
                       fill=(255, 226, 168, 255), width=int(5 * S))
            d.ellipse([cx - 12 * S, cy2 - 12 * S, cx + 12 * S, cy2 + 12 * S],
                      fill=(255, 250, 236, 255), outline=(20, 16, 12, 255), width=int(2 * S))
        elif kind == "ring":
            cx, cy2 = 224, cy
            d.ellipse([cx - 52 * S, cy2 - 52 * S, cx + 52 * S, cy2 + 52 * S],
                      fill=(30, 40, 46, 255))
            for rr, wd, al in ((40, 1.7, 104), (27, 2.4, 176)):
                d.ellipse([cx - rr * S, cy2 - rr * S, cx + rr * S, cy2 + rr * S],
                          outline=(255, 226, 168, al), width=int(wd * S))
            d.ellipse([cx - 9 * S, cy2 - 9 * S, cx + 9 * S, cy2 + 9 * S],
                      outline=(255, 248, 232, 250), width=int(3 * S))
            d.ellipse([cx - 3.4 * S, cy2 - 3.4 * S, cx + 3.4 * S, cy2 + 3.4 * S],
                      fill=(255, 236, 192, 255))
        elif kind == "arrow":
            d.line([(140 * S, cy * S), (300 * S, cy * S - 22 * S)], fill=(255, 234, 190, 255),
                   width=int(12 * S))
            d.polygon([(310 * S, (cy - 26) * S), (272 * S, (cy - 40) * S), (276 * S, (cy - 6) * S)],
                      fill=(255, 234, 190, 255))
        elif kind == "dash":
            for i in range(6):
                x0 = (140 + i * 30) * S
                d.line([(x0, cy * S), (x0 + 18 * S, (cy - 6) * S)], fill=(240, 200, 146, 255),
                       width=int(7 * S))
            d.polygon([(330 * S, (cy - 14) * S), (300 * S, (cy - 26) * S), (303 * S, (cy + 2) * S)],
                      fill=(240, 200, 146, 255))
        else:
            for i in range(9):
                x0 = (140 + i * 21) * S
                d.line([(x0, cy * S), (min(x0 + 12 * S, 320 * S), (cy - 10) * S)],
                       fill=(236, 243, 250, 105), width=int(2 * S))
        paste_text_left(img, name, 360, cy - 36, 29, MONT_BLACK, tracking=0.1,
                        fill=(250, 244, 232), stroke=1.0)
        paste_text_left(img, note, 360, cy + 6, 22, KR, tracking=0.0,
                        fill=(200, 190, 174), stroke=0.6)
        y += 210
    paste_text(img, "BORDERS: CLIOPATRIA (SESHAT) CC BY 4.0 · BASE: NASA BLUE MARBLE · "
                    "COAST/RIVERS: NATURAL EARTH 10m",
               W / 2, 1700, 17, MONT_M, tracking=0.08, fill=(150, 142, 128), stroke=0.5,
               shadow=False)
    return img.convert("RGB")


# ---------------------------------------------------------------- sheet
def build_sheet():
    shots, infos, bad_all = [], [], []
    for c in CUTS:
        img, info = draw_cut(c)
        img.save(OUT / f"{c['tag']}_{c['kind']}.png", optimize=True)
        shots.append(img)
        infos.append(info)
        bad = overlaps(info["rects"], info["tags"])
        bad_all += [(c["tag"],) + tuple(b) for b in bad]
        print(c["tag"], "overlaps", len(bad), bad if bad else "")
    panel = stage_panel()

    CELL_W = 640
    GUT, PAD = 22, 46
    ch = int(CELL_W * H / W)
    cap_h = 66
    cols, rows = 3, 3
    sw = PAD * 2 + cols * CELL_W + (cols - 1) * GUT
    head = 352
    sh = head + rows * (ch + cap_h) + (rows - 1) * GUT + PAD
    sheet = Image.new("RGB", (sw, sh), (14, 13, 12))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(KR, 44)
    f_s = ImageFont.truetype(KR, 21)
    f_c = ImageFont.truetype(KR, 19)
    f_tag = ImageFont.truetype(MONT_B, 18)
    d.text((PAD, 30), "FlipCut · 성경 속 5대 제국 — ONE CITY. 5 EMPIRES. 1,500 YEARS.", font=f_t,
           fill=(248, 244, 235))
    d.text((PAD, 92), "2단 카메라 규칙: S1 클로즈(레반트 7.5°) ↔ S2 와이드(성경 세계 24°) · 예루살렘 핀 고정 · 컷별 팬 없음",
           font=f_s, fill=(198, 158, 96))
    d.text((PAD, 118), "국경: Cliopatria(Seshat) CC BY 4.0 — 연도별 행(FromYear–ToYear) · historical-basemaps는 BC1500/1000/700 형상이 동일해 배제",
           font=f_s, fill=(176, 166, 150))
    d.text((PAD, 144), "베이스: NASA Blue Marble Shaded Relief(Bathymetry) · 해안·하천·현대 국경: Natural Earth 10m · 영토 지형 릴리프 22%",
           font=f_s, fill=(176, 166, 150))
    d.text((PAD, 170), f"실측: 7컷 텍스트 겹침 {len(bad_all)}건 · 컷 1080×1920 @1.5x · 30fps 상정 · 컷별 팬 0",
           font=f_s, fill=(198, 158, 96))

    for i, img in enumerate(shots + [panel, legend_panel()]):
        col, row = i % cols, i // cols
        x = PAD + col * (CELL_W + GUT)
        y = head + row * (ch + cap_h + GUT)
        sheet.paste(img.resize((CELL_W, ch), Image.LANCZOS), (x, y))
        d = ImageDraw.Draw(sheet)
        if i < len(CUTS):
            d.text((x, y + ch + 9), CUTS[i]["tag"], font=f_tag, fill=(198, 158, 96))
            d.text((x + 32, y + ch + 7), CUTS[i]["note"], font=f_c, fill=(186, 176, 160))
            st = CUTS[i]["stage"]
            d.text((x + CELL_W - 72, y + ch + 9), st, font=f_tag, fill=(198, 158, 96))
        elif i == len(CUTS):
            d.text((x, y + ch + 9), "CAM", font=f_tag, fill=(198, 158, 96))
            d.text((x + 40, y + ch + 7), "카메라 규칙 · S1 프레임이 S2 안에 중첩 · 컷 03 = S1, 나머지 = S2",
                   font=f_c, fill=(186, 176, 160))
        else:
            d.text((x, y + ch + 9), "KEY", font=f_tag, fill=(198, 158, 96))
            d.text((x + 40, y + ch + 7), "범례 · 부대 기치 · 함락 표식 · 핀 · 침공/귀환 화살표 · 현대 국경",
                   font=f_c, fill=(186, 176, 160))
    out = Path("/workspace/downloads/flipcut_bible_5empires_sheet.png")
    sheet.save(out, optimize=True)
    print(out, sheet.size, round(out.stat().st_size / 1e6, 2), "MB", "overlaps", len(bad_all))
    (OUT / "sheet_qc.json").write_text(json.dumps(dict(overlaps=bad_all,
                                                       cells=[dict(tag=i["tag"], stage=i["stage"],
                                                                   area=i["area"]) for i in infos]),
                                                  indent=1, ensure_ascii=False))
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "sheet"
    if cmd == "still":
        key = sys.argv[2]
        c = [x for x in CUTS if x["tag"] == key][0]
        img, info = draw_cut(c)
        p = OUT / f"still_{key}.png"
        img.save(p)
        print(p, img.size, "area", info["area"],
              "overlaps", overlaps(info["rects"], info["tags"]))
    else:
        build_sheet()
