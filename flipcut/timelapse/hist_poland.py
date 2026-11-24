#!/usr/bin/env python3
"""@histomex-spec Poland timeline — stills, then a contact sheet for approval.

Grammar taken from the measured reference (work/ref_territory/measurements.md):
  * no narration, no kicker, no source line, no bottom bar;
  * top label = era name 1 line (2 only when the name cannot fit) + year 1 line,
    centred, block inside 12.5-21.5 % of frame height, white bold + shadow;
  * territory filled with the era's flag over the terrain-relief basemap
    (22 % relief strength, same fill code as anim_flag.py);
  * one locked camera for the whole chronology.

Borders: OpenHistoricalMap admin_level=2 relations with explicit start/end dates
(CC0) for everything historical-basemaps does not draw (Duchy of Warsaw,
Congress Poland, the 1945 and PRL shapes), historical-basemaps for the early
Piast / Jagiellonian frames, and the existing CShapes 2.0 + 28 Sep 1939 treaty
line split for 1939 / 1945 (already verified to 0.3 %p).

  python3 hist_poland.py still 1795            # one 1080x1920 frame
  python3 hist_poland.py sheet                 # all first-wave beats + contact sheet
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo                    # noqa: E402
import render as R            # noqa: E402
import render_flag as F       # noqa: E402
import anim_flag as A         # noqa: E402
import ohm_hist               # noqa: E402

S = F.S
CW, CH = F.CW, F.CH
W, H = F.W, F.H
FRAME = F.FRAME
CAM = F.CAM
FONT = F.FONT
MONT_BLACK, MONT_SB, MONT_B = F.MONT_BLACK, F.MONT_SB, F.MONT_B
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"

OUT = HERE / "out_hist"
GEODIR = HERE / "data" / "hist"
OUT.mkdir(exist_ok=True)
GEODIR.mkdir(exist_ok=True)

A.RELIEF_K = 0.22            # 22 % terrain relief, as measured off the reference


def _relief_soft(base_rgb, y0, y1, x0, x1, mask_crop):
    """Terrain shading for the flag fill, as broad landform only.

    The prototype's 6 px window let the Blue Marble mosaic's own texture show up
    as cloud/dirt patches on the white band. A 9 px median and a 40 px blur leave
    one smooth light-to-shade field (Carpathians, Sudetes, the Pomeranian ridge),
    which the 22 % multiply then reads as relief rather than noise.
    """
    bl = A.lum(base_rgb[y0:y1, x0:x1].astype(np.float32))
    im = Image.fromarray(np.clip(bl, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.MedianFilter(9))
    bl = np.asarray(im.filter(ImageFilter.GaussianBlur(40.0 * S))).astype(np.float32)
    inside = np.asarray(mask_crop)[: bl.shape[0], : bl.shape[1]] > 128
    vals = bl[inside] if inside.any() else bl.ravel()
    lo, hi = float(np.percentile(vals, 4)), float(np.percentile(vals, 96))
    if hi - lo < 1e-6:
        return np.ones_like(bl)
    return np.clip((bl - lo) / (hi - lo), 0.0, 1.0)


A.relief_shade = _relief_soft
CREAM = (252, 247, 238)
WHITE = (255, 255, 255)

# top-label band, share of frame height
BAND_TOP, BAND_BOT = 0.120, 0.222
# ------------------------------------------------------------------ eras
# name / year as they appear in the label; geom = how the territory is built.
ERAS = [
    dict(key="1025", name="KINGDOM OF POLAND", year="1025", src=("ohm", 2836145)),
    dict(key="1138", name="FRAGMENTATION", year="1138", src=("hb", 1200, "Poland")),
    dict(key="1320", name="REUNITED KINGDOM", year="1320", src=("hb", 1300, "Poland")),
    dict(key="1385", name="POLAND–LITHUANIA", year="1385", src=("hb", 1400, "Poland-Lithuania")),
    dict(key="1569", name="COMMONWEALTH", year="1569", src=("ohm", 2692495)),
    dict(key="1655", name="THE DELUGE", year="1655", src=("ohm", 2692526)),
    dict(key="1772", name="FIRST PARTITION", year="1772", src=("hb", 1783, "Poland")),
    dict(key="1795", name="THIRD PARTITION", year="1795", src=("zones1795",)),
    dict(key="1807", name="DUCHY OF WARSAW", year="1807", src=("ohm", 2696464)),
    dict(key="1809", name="DUCHY EXPANDED", year="1809", src=("ohm", 2692577)),
    dict(key="1815", name="CONGRESS POLAND", year="1815", src=("ohm", 2692576)),
    dict(key="1918", name="SECOND REPUBLIC", year="1918", src=("ohm", 2692205)),
    dict(key="1939", name="WORLD WAR II", year="1939", src=("split1939",)),
    dict(key="1945", name="NEW BORDERS", year="1945", src=("ohm", 2692206)),
    dict(key="1952", name="PEOPLE'S REPUBLIC", year="1952", src=("ohm", 2878198)),
    dict(key="1989", name="THIRD REPUBLIC", year="1989", src=("ohm", 2870169)),
    dict(key="2025", name="POLAND", year="2025", src=("ohm", 2870169)),
]
BY_KEY = {e["key"]: e for e in ERAS}


# ------------------------------------------------------------------ geometry
_w = None


def world():
    global _w
    if _w is None:
        _w = R.world()
    return _w


def smooth(g, it=1, simp=0.004):
    if g.is_empty:
        return g
    g = g.simplify(simp, preserve_topology=True)
    return R.smooth_geom(g, it)


def era_targets(era):
    """[(name, geom, flag)] for one era, clipped to the region we draw."""
    src = era["src"]
    w = world()
    reg = box(4.0, 40.0, 38.0, 62.0)
    if src[0] == "ohm":
        g = smooth(ohm_hist.load(src[1]).intersection(reg))
        return [("POLAND", g, "poland")]
    if src[0] == "hb":
        feats = dict(geo.load_year(src[1]))
        g = feats[src[2]]
        if not g.is_valid:
            g = g.buffer(0)
        return [("POLAND", smooth(g.intersection(reg)), "poland")]
    if src[0] == "zones1795":
        pz = F.partition_zones(w)
        return [("PRUSSIA", pz["Prussia"], "prussia"),
                ("RUSSIA", pz["Russian Empire"], "russia"),
                ("AUSTRIA", pz["Austrian Empire"], "austria")]
    if src[0] == "split1939":
        de, su = F.zone_split(w)
        return [("GERMANY", de, "germany"), ("USSR", su, "ussr")]
    raise ValueError(src)


# ------------------------------------------------------------------ basemap
def _mercf(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def plate_crop(meta, cam):
    """Camera rect out of a GIBS plate, resampled to the frame."""
    wp, ox, oy = meta["wp"], meta["ox"], meta["oy"]
    plate = Image.open(meta["file"]).convert("RGB")
    x0 = (cam.lon0 + 180) / 360 * wp
    x1 = (cam.lon1 + 180) / 360 * wp
    y0 = _mercf(cam.top_lat) * wp
    y1 = y0 + (x1 - x0) * cam.h / cam.w
    b = tuple(int(round(v)) for v in (x0 - ox, y0 - oy, x1 - ox, y1 - oy))
    empty = Image.new("RGB", (cam.w, cam.h), (10, 46, 66))
    # clamp to the plate, then place the available part at its true position
    cx0, cy0 = max(0, b[0]), max(0, b[1])
    cx1, cy1 = min(plate.width, b[2]), min(plate.height, b[3])
    if cx1 <= cx0 or cy1 <= cy0:
        return empty
    part = plate.crop((cx0, cy0, cx1, cy1))
    px = int(round((cx0 - b[0]) / (b[2] - b[0]) * cam.w))
    py = int(round((cy0 - b[1]) / (b[3] - b[1]) * cam.h))
    pw = int(round((cx1 - cx0) / (b[2] - b[0]) * cam.w))
    ph = int(round((cy1 - cy0) / (b[3] - b[1]) * cam.h))
    empty.paste(part.resize((max(1, pw), max(1, ph)), Image.LANCZOS), (px, py))
    return empty


class Cam:
    def __init__(self, lon0, lon1, lat_top, w, h):
        self.lon0, self.lon1, self.top_lat = lon0, lon1, lat_top
        self.w, self.h = w, h
        self.x_span = lon1 - lon0
        self.y_top = geo.merc(lon0, lat_top)[1]
        self.y_span = self.x_span * h / w

    def px(self, lon, lat):
        x, y = geo.merc(lon, lat)
        return ((x - self.lon0) / self.x_span * self.w,
                (self.y_top - y) / self.y_span * self.h)

    def ring(self, coords):
        return [self.px(*c[:2]) for c in coords]

    def lat_bottom(self):
        return math.degrees(2 * math.atan(math.exp(math.radians(self.y_top - self.y_span))) - math.pi / 2)


_lw = None


def land_wide():
    """NE 10m land for the wide intro frame: geo._ne_land() is pre-clipped to
    11-30 E / 41-61 N, and outside that box the grade painted the sea tint over
    real land (a visible rectangle in the first wide still)."""
    global _lw
    if _lw is None:
        import shapefile
        from shapely.geometry import shape
        from shapely.ops import unary_union
        reg = box(-14.0, 26.0, 48.0, 74.0)
        gs = []
        r = shapefile.Reader(str(geo.NE))
        for shp in r.iterShapes():
            b = shp.bbox
            if b[2] < reg.bounds[0] or b[0] > reg.bounds[2]:
                continue
            if b[3] < reg.bounds[1] or b[1] > reg.bounds[3]:
                continue
            g = shape(shp.__geo_interface__)
            if not g.is_valid:
                g = g.buffer(0)
            gs.append(g.intersection(reg))
        _lw = unary_union(gs)
    return _lw


def coast_layer(cam, land):
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for coords in geo.linework(land):
        pts = cam.ring(coords)
        if len(pts) > 1:
            d.line(pts, fill=(158, 186, 200, 130), width=3, joint="curve")
    return lay.filter(ImageFilter.GaussianBlur(0.6))


def land_mask_for(cam, land):
    m = Image.new("L", (cam.w, cam.h), 0)
    for g in getattr(land, "geoms", [land]):
        if g.geom_type != "Polygon":
            continue
        ImageDraw.Draw(m).polygon(cam.ring(g.exterior.coords), fill=255)
        for r in g.interiors:
            ImageDraw.Draw(m).polygon(cam.ring(r.coords), fill=0)
    return m


def grade(raw, land):
    """Brighter, bluer grade than the proto: the reference reads as daylight
    satellite (teal-navy sea, olive-green relief), not a sepia night map."""
    a = np.asarray(raw)
    la = np.asarray(land)
    out = np.empty_like(a)
    yy = np.arange(CH, dtype=np.float32)[:, None]
    xx = np.arange(CW, dtype=np.float32)[None, :]
    nx = (xx - CW / 2) / (CW / 2)
    ny = (yy - CH / 2) / (CH / 2)
    rr = np.sqrt(nx * nx * 0.85 + ny * ny)
    vig = np.clip(1.0 - 0.16 * np.power(np.clip(rr, 0, 1.6), 2.2), 0.72, 1.0)
    rng = np.random.default_rng(11)
    for y0 in range(0, CH, 384):
        y1 = min(CH, y0 + 384)
        b = a[y0:y1].astype(np.float32) / 255.0
        lum = b[..., 0] * 0.299 + b[..., 1] * 0.587 + b[..., 2] * 0.114
        lum = np.power(lum, 0.66)
        lum = np.clip((lum - 0.5) * 1.16 + 0.5, 0, 1)          # keep the ridges separated
        land_tone = np.stack([lum * 1.06 + 0.016, lum * 1.13 + 0.026, lum * 0.88 + 0.012], -1)
        sea_tone = np.stack([lum * 0.32 + 0.010, lum * 0.64 + 0.036, lum * 1.00 + 0.070], -1)
        lm = (la[y0:y1].astype(np.float32) / 255.0)[..., None]
        lm = lm * lm * (3 - 2 * lm)
        band = land_tone * lm + sea_tone * (1 - lm)
        band *= vig[y0:y1][..., None]
        band += rng.normal(0, 0.004, (y1 - y0, CW, 1)).astype(np.float32)
        out[y0:y1] = np.clip(band * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


_base_lock = {}


def locked_base(w):
    if "img" not in _base_lock:
        raw, meta = F.raw_basemap()
        _base_lock["img"] = grade(raw, F.land_mask(w)).convert("RGBA")
        _base_lock["rgb"] = np.asarray(_base_lock["img"].convert("RGB"))
    return _base_lock["img"], _base_lock["rgb"]


def wide_base(w, cam):
    meta = json.loads((Path("/workspace/flipcut-archive/ggt_template/assets/basemaps/index.json")).read_text())
    ent = [p for p in meta["plates"] if p["name"] == "europe_north_z6"][0]
    ent = dict(ent, file=ent["file"].replace("/agent/repos/flipcut-archive",
                                             "/workspace/flipcut-archive"))
    raw = plate_crop(ent, cam)
    return grade(raw, land_mask_for(cam, land_wide())).convert("RGBA")


# ------------------------------------------------------------------ plate
def build_plate(era, base_rgba, base_rgb, w, cam=None, deco=None):
    """One era on its basemap: coast line + flag fills (+ inner territory names).

    deco(img, masks) is called after the fills and before the inner names, so
    arrows / seam lines land over the flags but under the labels.
    """
    if cam is None:
        F.CAM = CAM
        A.F.CAM = CAM
    img = base_rgba.copy()
    if cam is None:
        img.alpha_composite(F.coast_layer(w))
    else:
        img.alpha_composite(coast_layer(cam, land_wide()))
    if era["src"][0] == "zones1795":                      # the erased Commonwealth
        und = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        um = Image.new("L", (CW, CH), 0)
        F.draw_mask(um, w.commonwealth, clip=w.land)
        und.paste((10, 9, 8, 255), (0, 0), um)
        img.alpha_composite(und)

    masks, recs = {}, []
    targets = era_targets(era)
    for name, geom, flag in targets:
        got = A.flag_fill_relief(img, geom, w, flag, base_rgb)
        if got is None:
            print("  ! no fill", era["key"], name)
            continue
        mask, core = got
        masks[name] = mask
    if deco is not None:
        deco(img, masks)
    # inner territory names only where more than one state holds the land
    if len(targets) > 1:
        taken = []
        for name, geom, flag in targets:
            if name not in masks:
                continue
            rec = A.place_center(img, geom, w, masks[name], name, taken=taken, max_size=76 * S,
                                 bias=LABEL_BIAS.get((era["key"], name)))
            if rec is None:
                print("  ! label failed", era["key"], name)
                continue
            lay = A.text_layer(name, ImageFont.truetype(MONT_BLACK, rec["font"]), rec["track"],
                               (250, 246, 238, 255) if rec["mode"] == "cream" else (22, 18, 14, 255),
                               stroke=rec["stroke"],
                               stroke_fill=(10, 8, 6, 255) if rec["mode"] == "cream" else (252, 248, 238, 235),
                               shadow=((0, int(4 * S)), 7 * S, (0, 0, 0), 155))
            x = rec["ink"][0] * S - lay["ox"]
            y = rec["ink"][1] * S - lay["oy"]
            A.paste_layer(img, lay, x, y, 1.0)
            recs.append(rec)
            taken.append(rec["ink"])
    return img, recs, masks


# ------------------------------------------------------------------ top label
def _fit_lines(text, font_path, size, max_w):
    f = ImageFont.truetype(font_path, int(size))
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    if d.textlength(text, font=f) <= max_w:
        return [text], f
    words = text.split(" ")
    if len(words) == 1:
        return [text], f
    best = None
    for cut in range(1, len(words)):
        a, b = " ".join(words[:cut]), " ".join(words[cut:])
        wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
        if max(wa, wb) <= max_w:
            bal = abs(wa - wb)
            if best is None or bal < best[0]:
                best = (bal, [a, b], f)
    if best:
        return best[1], f
    return [text], f


def top_block(img, name, year, accent=None, size=96, max_w=1000, band=(BAND_TOP, BAND_BOT),
              alpha=1.0, anchor="center"):
    """Era name + year, centred in the measured 12.5-21.5 % band.

    size is in 1080-frame pixels (cap height ~0.74 em). Long names wrap to two
    lines exactly as the reference does for 'DIVISION OF ROMAN EMPIRE'.
    """
    y0, y1 = band[0] * H, band[1] * H
    s = size
    for _ in range(26):
        lines, f_name = _fit_lines(name, MONT_BLACK, s * S, max_w * S)
        f_year = ImageFont.truetype(MONT_BLACK, int(s * 0.94 * S))
        cap = f_name.getbbox("H")[3] - f_name.getbbox("H")[1]
        capy = f_year.getbbox("0")[3] - f_year.getbbox("0")[1]
        gap = 0.24 * cap
        total = len(lines) * cap + (len(lines) - 1) * 0.18 * cap + gap + capy
        if total <= (y1 - y0) * S:
            break
        s *= 0.96
    total /= S
    # anchor="top" keeps the block inside the same measured band but leaves room
    # for the drama line under the year on the turning-point cuts
    top = max(y0 + 2.0, 0.125 * H) if anchor == "top" else (y0 + y1) / 2 - total / 2
    d0 = ImageDraw.Draw(Image.new("L", (8, 8)))

    # name lines
    y = top
    rects = []
    stroke = max(1, int(round(0.010 * s * S)))
    for ln in lines:
        lay = A.text_layer(ln, f_name, 0.0, WHITE + (255,), stroke=stroke,
                           stroke_fill=(6, 8, 10, 120),
                           shadow=((0, int(3 * S)), 9 * S, (0, 0, 0), 205))
        A.paste_layer(img, lay, CW / 2 - lay["w"] / 2 - lay["ox"], y * S - lay["oy"], alpha)
        rects.append((CW / 2 - lay["w"] / 2, y, CW / 2 + lay["w"] / 2, y + cap / S))
        y += (cap / S) * 1.22
    # year
    lay = A.text_layer(year, f_year, 0.0, (WHITE if accent is None else accent) + (255,),
                       stroke=stroke, stroke_fill=(6, 8, 10, 120),
                       shadow=((0, int(3 * S)), 9 * S, (0, 0, 0), 205))
    A.paste_layer(img, lay, CW / 2 - lay["w"] / 2 - lay["ox"],
                  y * S - lay["oy"] + 0.06 * cap, alpha)
    rects.append((CW / 2 - lay["w"] / 2, y, CW / 2 + lay["w"] / 2,
                  y + capy / S + 0.06 * cap / S))
    rx0 = min(r[0] for r in rects) / S
    rx1 = max(r[2] for r in rects) / S
    return dict(lines=lines, size=s, top=top, bottom=y + capy / S,
                rect=(round(rx0, 1), round(top, 1), round(rx1, 1), round(y + capy / S, 1)))


def title_card(img, lines, size=150, band=(0.125, 0.250), max_w=960):
    y0, y1 = band[0] * H, band[1] * H
    s = size
    f = ImageFont.truetype(MONT_BLACK, int(s * S))
    d0 = ImageDraw.Draw(Image.new("L", (8, 8)))
    while s > 20 and max(d0.textlength(ln, font=f) for ln in lines) > max_w * S:
        s *= 0.95
        f = ImageFont.truetype(MONT_BLACK, int(s * S))
    cap = (f.getbbox("H")[3] - f.getbbox("H")[1]) / S
    gap = 0.24 * cap
    total = len(lines) * cap + (len(lines) - 1) * gap
    while total > (y1 - y0):
        s *= 0.96
        f = ImageFont.truetype(MONT_BLACK, int(s * S))
        cap = (f.getbbox("H")[3] - f.getbbox("H")[1]) / S
        gap = 0.24 * cap
        total = len(lines) * cap + (len(lines) - 1) * gap
    y = (y0 + y1) / 2 - total / 2
    for ln in lines:
        lay = A.text_layer(ln, f, 0.02 * s * S, WHITE + (255,),
                           stroke=max(1, int(round(0.010 * s * S))),
                           stroke_fill=(6, 8, 10, 120),
                           shadow=((0, int(4 * S)), 12 * S, (0, 0, 0), 215))
        A.paste_layer(img, lay, CW / 2 - lay["w"] / 2 - lay["ox"], y * S - lay["oy"], 1.0)
        y += cap + gap
    return dict(lines=lines, size=s)


# ------------------------------------------------------------------ frames
def era_still(key, cam=None, base=None, size=96):
    w = world()
    era = BY_KEY[key]
    if cam is None:
        base_rgba, base_rgb = locked_base(w)
    else:
        base_rgba = wide_base(w, cam)
        base_rgb = np.asarray(base_rgba.convert("RGB"))
    img, recs, masks = build_plate(era, base_rgba, base_rgb, w, cam=cam)
    info = top_block(img, era["name"], str(era["year"]), size=size)
    img = img.convert("RGB")
    return img, info, recs


def clip_at(img, t=0.0):
    """No post-scrim: the reference has no vignette band under the title."""
    return img


def intro_still(zoom=0.0, label=("POLAND", "2025")):
    """zoom 0 = wide opener (32 deg), 1 = locked chronology camera (16 deg)."""
    w = world()
    lon0, lon1 = 9.0, 33.0
    lat_top = 63.5
    span = (lon1 - lon0) * (1 - zoom) + (CAM.lon1 - CAM.lon0) * zoom
    cx = CAM.px(21.0, 52.0)[0] / CW                    # keep Poland centred
    centre_lon = (lon0 + lon1) / 2 * (1 - zoom) + 21.0 * zoom
    c = Cam(centre_lon - span / 2, centre_lon + span / 2,
            lat_top * (1 - zoom) + F.TOP_LAT * zoom, CW, CH)
    F.CAM = c
    A.F.CAM = c
    base = wide_base(w, c)
    rgb = np.asarray(base.convert("RGB"))
    era = BY_KEY["2025"]
    img, _, _ = build_plate(era, base, rgb, w, cam=c)
    info = top_block(img, label[0], label[1], size=100)
    F.CAM = CAM
    A.F.CAM = CAM
    return img.convert("RGB"), info


# ------------------------------------------------------------------ sheet
def cell_image(era_key=None, kind="era", tag=None, note=None, key=None, **kw):
    era_key = era_key or key
    if kind == "era":
        img, info, recs = era_still(era_key, **kw)
        info["inner"] = [r["ink"] for r in recs]
    elif kind in ("intro", "outro"):
        img, info = intro_still(**dict(kw, zoom=kw.get("zoom", 0.0)))
    else:
        w = world()
        base_rgba, base_rgb = locked_base(w)
        img, _, _ = build_plate(BY_KEY["2025"], base_rgba, base_rgb, w)
        info = title_card(img, kw.get("lines", ["EVOLUTION OF", "POLAND"]))
        img = img.convert("RGB")
    return img, info


# ------------------------------------------------------------------ contact sheet
CELLS = [
    dict(kind="intro", zoom=0.00, tag="01", note="인트로 0–4.5s · 광역 24°→16° 줌인 · POLAND 2025"),
    dict(kind="title", tag="02", note="타이틀 카드 4.5–7.5s · EVOLUTION OF POLAND"),
    dict(kind="era", key="1025", tag="03", note="1025 피아스트 왕국 · 247,000 km²"),
    dict(kind="era", key="1138", tag="04", note="1138 왕조 분열 (볼레스와프 3세 유언)"),
    dict(kind="era", key="1320", tag="05", note="1320 재통일 왕국 · 브와디스와프 1세"),
    dict(kind="era", key="1385", tag="06", note="1385 폴란드–리투아니아 (크레보)"),
    dict(kind="era", key="1569", tag="07", note="1569 루블린 연합 · 공화국 성립"),
    dict(kind="era", key="1655", tag="08", note="1655 대홍수 · 스웨덴 침공 (OHM 1657–1667 경계)"),
    dict(kind="era", key="1772", tag="09", note="1772 1차 분할 후 · 522,000 km²"),
    dict(kind="era", key="1795", tag="10", note="1795 3차 분할 · 프로이센·러시아·오스트리아"),
    dict(kind="era", key="1807", tag="11", note="1807 바르샤바 공국 · 틸지트 조약 · 106,000 km²"),
    dict(kind="era", key="1809", tag="12", note="1809 공국 확장 · 신 갈리치아 합병 · 163,000 km²"),
    dict(kind="era", key="1815", tag="13", note="1815 폴란드 입헌왕국 · 빈 회의 · 127,000 km²"),
    dict(kind="era", key="1918", tag="14", note="1918 제2공화국 · 123년 만의 독립 · 390,000 km²"),
    dict(kind="era", key="1939", tag="15", note="1939 독일–소련 분할 · 9/28 조약선"),
    dict(kind="era", key="1945", tag="16", note="1945 새 국경 · 오데르–나이세 / 커즌선"),
    dict(kind="era", key="1952", tag="17", note="1952 폴란드 인민공화국"),
    dict(kind="era", key="1989", tag="18", note="1989 제3공화국 · 1991 현재 국경"),
    dict(kind="era", key="2025", tag="19", note="2025 폴란드 · 연대기 마지막 컷"),
    dict(kind="outro", tag="20", note="아웃트로 23.5–25.0s · 광역 뷰 복귀"),
]
CELL_W = 470
GUT, PAD = 18, 40


def build_sheet():
    rows = (len(CELLS) + 3) // 4
    ch = int(CELL_W * H / W)
    cap_h = 58
    sw = PAD * 2 + 4 * CELL_W + 3 * GUT
    head = 250
    # render first, then write the measured numbers into the header
    shots, qc = [], []
    for c in CELLS:
        img, info = cell_image(**c)
        shots.append(img)
        if info and "top" in info:
            ov = 0
            if info.get("rect"):
                for b in info.get("inner", []):
                    a_ = info["rect"]
                    if not (a_[2] <= b[0] or a_[0] >= b[2] or a_[3] <= b[1] or a_[1] >= b[3]):
                        ov += 1
            qc.append(dict(tag=c["tag"], lines=info["lines"], size=round(info["size"], 1),
                           top_pct=round(info["top"] / H * 100, 2),
                           bottom_pct=round(info["bottom"] / H * 100, 2), overlaps=ov))
    band = (min(q["top_pct"] for q in qc), max(q["bottom_pct"] for q in qc))
    ovl = sum(q["overlaps"] for q in qc)
    sh = head + rows * (ch + cap_h) + (rows - 1) * GUT + PAD
    sheet = Image.new("RGB", (sw, sh), (13, 12, 11))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(KR, 40)
    f_s = ImageFont.truetype(KR, 20)
    f_c = ImageFont.truetype(KR, 19)
    f_tag = ImageFont.truetype(MONT_B, 17)

    d.text((PAD, 36), "FlipCut · 폴란드 영토 변화 — @histomex 실측 규격 시안 (정지 시트)",
           font=f_t, fill=(248, 244, 235))
    d.text((PAD, 96), "상단 라벨: 시대명 1줄 + 연도 1줄 · 흰색 볼드 + 그림자 · 킥커/출처문구/하단 바 없음",
           font=f_s, fill=(176, 166, 150))
    d.text((PAD, 126), f"실측: 라벨 블록 세로 {band[0]:.1f}–{band[1]:.1f}% (규격 12.5–21.5%) · "
                       f"텍스트 겹침 {ovl}건 · 카메라 연대기 구간 완전 고정 (13–29°E, 60.5–43.2°N)",
           font=f_s, fill=(198, 158, 96))
    d.text((PAD, 156), "지도: 국기 채움 + 지형 릴리프 22% (anim_flag.py) · 1080×1920 · 30fps · "
                       "베이스맵 NASA Blue Marble Shaded Relief", font=f_s, fill=(176, 166, 150))
    d.text((PAD, 186), "국경: OpenHistoricalMap CC0 (start/end date 명시) · historical-basemaps · CShapes 2.0 · "
                       "1939-09-28 조약선", font=f_s, fill=(128, 120, 108))
    d.text((PAD, 212), "※ 1793 2차 분할은 OHM 릴레이션이 306,000 km²(사료 215,000)로 어긋나 제외 — 1772 → 1795로 바로 넘어간다",
           font=f_s, fill=(198, 158, 96))

    for i, img in enumerate(shots):
        col, row = i % 4, i // 4
        x = PAD + col * (CELL_W + GUT)
        y = head + row * (ch + cap_h + GUT)
        sheet.paste(img.resize((CELL_W, ch), Image.LANCZOS), (x, y))
        d = ImageDraw.Draw(sheet)
        d.text((x, y + ch + 8), CELLS[i]["tag"], font=f_tag, fill=(198, 158, 96))
        d.text((x + 30, y + ch + 6), CELLS[i]["note"], font=f_c, fill=(186, 176, 160))
    out = Path("/workspace/downloads/flipcut_poland_histomex_sheet.png")
    sheet.save(out, optimize=True)
    (OUT / "sheet_qc.json").write_text(json.dumps(dict(
        band_pct=band, overlaps=ovl, cells=qc), indent=1, ensure_ascii=False))
    print(out, sheet.size, round(out.stat().st_size / 1e6, 2), "MB")
    print("band", band, "overlaps", ovl)
    return out


# ======================================================== v2 — engagement layer
#
# Three additions approved 2026-11-22. All deterministic: no per-frame assets,
# no new data source, same locked camera and same 20-era geometry as v1.
#   A. drama sub-caption directly under the year, on the turning-point cuts only
#   B. invasion arrows + glowing partition seam on 1795 and 1939
#   C. live territory-area gauge on the bottom safe line
GOLD = (255, 209, 102)

DRAMA = {
    "1569": "EUROPE'S LARGEST STATE",
    "1795": "ERASED FOR 123 YEARS",
    "1807": "NAPOLEON'S BUFFER STATE",
    "1918": "POLAND IS BACK",
    "1939": "SPLIT IN 27 DAYS",
    "1945": "SHIFTED 200 KM WEST",
}

# pull a name off a partition seam (dx, dy in 1080-frame px)
LABEL_BIAS = {
    ("1795", "AUSTRIA"): (-56.0, 0.0),
    ("1939", "GERMANY"): (-92.0, -8.0),
    ("1939", "USSR"): (100.0, -12.0),
}

# thousands of km², display figures (published areas, not the simplified
# polygon sums: OHM/hb measure 1772 as 516k and 2025 as 322k, the sheet's own
# approved captions say 522k and 312k). 1795 and 1939 are the two eras with no
# Polish state at all — the bar collapses to zero, which is the story beat.
AREA_KM2 = {
    "1025": 247, "1138": 313, "1320": 136, "1385": 629, "1569": 1068,
    "1655": 918, "1772": 522, "1795": 0, "1807": 106, "1809": 163,
    "1815": 127, "1918": 390, "1939": 0, "1945": 315, "1952": 315,
    "1989": 312, "2025": 312,
}
PEAK_KM2 = 1068.0
TRACK_MAX = 1200.0           # headroom above the peak so the peak tick sits inside

D_GAP, D_SIZE = 10.0, 32.0   # year bottom -> drama cap top, drama cap size (1080 px)
G_X0, G_X1, G_CY = 132.0, 948.0, 1662.0

# arrows: (tail lon/lat) -> (tip lon/lat), the tail outside the victim's land
ARROWS = {
    "1795": [((14.2, 53.70), (21.20, 53.55)),     # Prussia, from Pomerania (west)
             ((28.10, 52.35), (24.50, 52.35)),    # Russia, from the east
             ((19.40, 47.90), (20.70, 49.60))],   # Austria, from Hungary (south)
    "1939": [((14.60, 53.55), (22.00, 53.15)),    # Germany, from the west
             ((28.30, 53.55), (23.60, 53.15))],   # USSR, from the east
}


def _px(rect):
    return tuple(int(round(v * S)) for v in rect)


def _ovl(a, b, pad=0.0):
    return not (a[2] + pad <= b[0] or a[0] - pad >= b[2]
                or a[3] + pad <= b[1] or a[1] - pad >= b[3])


def _lum_bg(img, rect, pad=6):
    x0, y0, x1, y1 = _px(rect)
    a = np.asarray(img.convert("RGB"))[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad]
    return float(A.lum(a.astype(np.float32)).mean()) if a.size else 0.0


def _cr(l1, l2):
    a, b = sorted((max(0.0, l1), max(0.0, l2)))
    return round((b + 0.05) / (a + 0.05), 2)


def _soft_shadow(img, rect, blur=20.0, alpha=88, pad=12.0):
    """Feathered dark shadow under a caption: a shadow, not a HUD box."""
    m = Image.new("L", (CW, CH), 0)
    x0, y0, x1, y1 = _px(rect)
    p = pad * S
    ImageDraw.Draw(m).rounded_rectangle([x0 - p, y0 - p * 0.55, x1 + p, y1 + p * 0.75],
                                        radius=p, fill=alpha)
    m = m.filter(ImageFilter.GaussianBlur(blur * S))
    lay = Image.new("RGBA", (CW, CH), (6, 5, 4, 0))
    lay.putalpha(m)
    img.alpha_composite(lay)


# ------------------------------------------------------------------ A. drama line
def drama_sub(img, info, text, size=D_SIZE, gap=D_GAP, color=GOLD, shadow=True):
    """One compact hook line, locked directly under the year."""
    f = ImageFont.truetype(MONT_B, int(round(size * S)))
    tr = 0.070 * size * S
    stroke = max(2, int(round(0.060 * size * S)))
    y = info["bottom"] + gap
    lay = A.text_layer(text, f, tr, color + (255,), stroke=stroke,
                       stroke_fill=(13, 9, 6, 235),
                       shadow=((0, int(2.4 * S)), 8 * S, (0, 0, 0), 215))
    x0 = CW / 2 - lay["w"] / 2
    rect = (x0 / S, y, (CW / 2 + lay["w"] / 2) / S, y + lay["h"] / S)
    bg = _lum_bg(img, rect, pad=4) / 255.0
    if shadow:
        _soft_shadow(img, rect, blur=18.0, alpha=92, pad=11.0)
    A.paste_layer(img, lay, x0 - lay["ox"], y * S - lay["oy"], 1.0)
    return dict(text=text, rect=tuple(round(v, 1) for v in rect), size=size,
                bg_lum=round(bg * 255, 1), cr_stroke=_cr(bg, 0.016), cr_fill=_cr(bg, 0.70))


# ------------------------------------------------------------------ C. gauge
def area_gauge(img, km2, peak=PEAK_KM2, x0=G_X0, x1=G_X1, cy=G_CY, h=9.0):
    """Territory area bar: fill = current, tick = all-time peak, 0 = red empty."""
    zero = km2 <= 0
    X0, X1, Y, HH = x0 * S, x1 * S, cy * S, h * S
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # soft drop shadow under the whole cluster + track
    d.rounded_rectangle([X0 - 4 * S, Y - HH / 2 - 4 * S, X1 + 4 * S, Y + HH / 2 + 4 * S],
                        radius=(HH + 8 * S) / 2, fill=(0, 0, 0, 110))
    d.rounded_rectangle([X0, Y - HH / 2, X1, Y + HH / 2], radius=HH / 2,
                        fill=(122, 26, 22, 130) if zero else (0, 0, 0, 85),
                        outline=(255, 255, 255, 44), width=max(1, int(1.2 * S)))
    wf = (x1 - x0) * min(km2, TRACK_MAX) / TRACK_MAX
    if zero:
        d.rounded_rectangle([X0, Y - HH / 2, X0 + 11 * S, Y + HH / 2], radius=HH / 2,
                            fill=(255, 96, 88, 240))
    elif wf > 0:
        n = max(2, int(wf * S))
        for i in range(n):
            t = i / (n - 1)
            d.line([(X0 + i, Y - HH / 2), (X0 + i, Y + HH / 2)],
                   fill=(int(247 - 14 * t), int(184 + 26 * t), int(66 + 38 * t), 246))
        d.ellipse([X0, Y - HH / 2, X0 + HH, Y + HH / 2], fill=(247, 184, 66, 246))
        d.ellipse([X0 + wf * S - HH, Y - HH / 2, X0 + wf * S, Y + HH / 2],
                  fill=(233, 210, 104, 246))
    xt = X0 + (X1 - X0) * peak / TRACK_MAX
    d.line([(xt, Y - 10 * S), (xt, Y + 10 * S)], fill=(255, 252, 240, 230),
           width=max(2, int(2.0 * S)))
    img.alpha_composite(lay)

    f_v = ImageFont.truetype(MONT_B, int(36 * S))
    f_u = ImageFont.truetype(MONT_SB, int(21 * S))
    sh = ((0, int(2.2 * S)), 7 * S, (0, 0, 0), 215)
    vcol = (255, 116, 108) if zero else (252, 249, 242)
    value = f"{int(round(km2 * 1000)):,}"
    lay_u = A.text_layer(" km\u00b2", f_u, 0.9 * S, (238, 231, 216, 225), shadow=sh)
    lay_v = A.text_layer(value, f_v, 0.6 * S, vcol + (255,), stroke=max(1, int(0.7 * S)),
                         stroke_fill=(10, 8, 6, 160), shadow=sh)
    xu = X1 - lay_u["w"]
    xv = xu - 4 * S - lay_v["w"]
    yv = Y - 51 * S
    A.paste_layer(img, lay_v, xv - lay_v["ox"], yv - lay_v["oy"], 1.0)
    A.paste_layer(img, lay_u, xu - lay_u["ox"], yv + lay_v["h"] - lay_u["h"] - lay_u["oy"], 1.0)
    lay_l = A.text_layer("TERRITORY", f_u, 4.4 * S, (240, 234, 220, 210), shadow=sh)
    A.paste_layer(img, lay_l, X0 - lay_l["ox"], yv + lay_v["h"] - lay_l["h"] - lay_l["oy"], 1.0)
    lrect = (x0 - 4, yv / S - 4, x1 + 4, (Y + HH / 2 + 14 * S) / S)
    bg = _lum_bg(img, (X0 / S, yv / S, X1 / S, yv / S + lay_v["h"] / S), pad=4) / 255.0
    return dict(km2=km2, rect=tuple(round(v, 1) for v in lrect),
                frac=round(min(km2, TRACK_MAX) / TRACK_MAX, 3),
                peak_x=round(xt / S, 1), bg_lum=round(bg * 255, 1), cr=_cr(bg, 0.85))


# ------------------------------------------------------------------ B. arrows
def _arrow(img, p0, p1, color=GOLD, k=1.0):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy)
    if L < 40 * k:
        return None
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    w_tail, w_neck, w_head = 13.0 * k, 33.0 * k, 80.0 * k
    hl = min(82.0 * k, 0.40 * L)
    bx, by = p1[0] - ux * hl, p1[1] - uy * hl

    def q(px, py, w, s):
        return ((px + nx * s * w / 2) * S, (py + ny * s * w / 2) * S)

    poly = [q(p0[0], p0[1], w_tail, 1), q(bx, by, w_neck, 1), q(bx, by, w_head, 1),
            (p1[0] * S, p1[1] * S),
            q(bx, by, w_head, -1), q(bx, by, w_neck, -1), q(p0[0], p0[1], w_tail, -1)]
    gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(gl).polygon(poly, fill=color + (105,))
    gl = gl.filter(ImageFilter.GaussianBlur(8 * S))
    img.alpha_composite(gl)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line(poly + [poly[0]], fill=(24, 16, 9, 235), width=int(5.0 * S), joint="curve")
    d.polygon(poly, fill=color + (250,))
    img.alpha_composite(lay)
    xs = [p[0] for p in poly]
    ys = [p[1] for p in poly]
    return (min(xs) / S, min(ys) / S, max(xs) / S, max(ys) / S)


def _seam_geom(key, w):
    """The treaty line itself: zone boundaries shared by two takers."""
    if key == "1795":
        pz = F.partition_zones(w)
        # only the seams that run inside the erased Commonwealth: the zones'
        # outer edges sit on its own border and would read as a dashed outline
        clip = w.commonwealth.buffer(-0.22)
        out = []
        for a, b in (("Prussia", "Russian Empire"), ("Prussia", "Austrian Empire"),
                     ("Russian Empire", "Austrian Empire")):
            s = pz[a].boundary.intersection(pz[b].boundary.buffer(0.05)).intersection(clip)
            if not s.is_empty:
                out.append(s)
        return unary_union(out) if out else None
    if key == "1939":
        return w.line39.intersection(w.pol38.buffer(0.02))
    return None


def _draw_seam(img, geom):
    if geom is None:
        return []
    boxes = []
    for part in getattr(geom, "geoms", [geom]):
        if part.geom_type != "LineString" or part.length < 0.06:
            continue
        coords = list(part.coords)
        gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        F.draw_dash_local(gl, coords, (255, 214, 120, 90), width=int(17 * S), dash=(24, 16))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(7 * S)))
        core = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        F.draw_dash_local(core, coords, (24, 15, 9, 215), width=int(9 * S), dash=(26, 15))
        F.draw_dash_local(core, coords, (255, 232, 168, 245), width=int(5 * S), dash=(26, 15))
        img.alpha_composite(core)
        xs = [c[0] for c in F.CAM.ring(coords)]
        ys = [c[1] for c in F.CAM.ring(coords)]
        boxes.append((min(xs) / S, min(ys) / S, max(xs) / S, max(ys) / S))
    return boxes


# ------------------------------------------------------------------ v2 stills
def era_still_v2(key, cam=None, size=96, drama=None, gauge=True):
    w = world()
    era = BY_KEY[key]
    if cam is None:
        base_rgba, base_rgb = locked_base(w)
    else:
        base_rgba = wide_base(w, cam)
        base_rgb = np.asarray(base_rgba.convert("RGB"))
    F.CAM = CAM if cam is None else cam
    A.F.CAM = F.CAM
    arrows = []
    seam = []

    def deco(img, masks):
        seam.extend(_draw_seam(img, _seam_geom(key, w)) if key in ("1795", "1939") else [])
        for p0, p1 in ARROWS.get(key, []):
            a = F.CAM.px(*p0)
            b = F.CAM.px(*p1)
            got = _arrow(img, (a[0] / S, a[1] / S), (b[0] / S, b[1] / S))
            if got:
                arrows.append(got)

    img, recs, masks = build_plate(era, base_rgba, base_rgb, w, cam=cam, deco=deco)
    info = top_block(img, era["name"], str(era["year"]), size=size,
                     anchor="top" if drama else "center")
    masks_img = Image.new("L", (CW, CH), 0)
    for m in masks.values():
        masks_img = ImageChops.lighter(masks_img, m)
    tops = [m.getbbox()[1] / S for m in masks.values() if m.getbbox()]
    meta = dict(top=info, inner=[r["ink"] for r in recs], arrows=arrows, seam=seam,
                terr_top=round(min(tops), 1) if tops else None)
    if drama:
        meta["drama"] = drama_sub(img, info, drama)
        dr = meta["drama"]["rect"]
        meta["terr_top_span"] = mask_top(masks_img, dr[0], dr[2])
        meta["fill_under"] = fill_under(masks_img, dr)
    if gauge:
        meta["gauge"] = area_gauge(img, AREA_KM2[key])
    return img.convert("RGB"), meta


def intro_v2(zoom=0.0, label=("POLAND", "2025")):
    img, info = intro_still(zoom=zoom, label=label)
    img = img.convert("RGBA")
    meta = dict(top=info, inner=[], arrows=[], seam=[], terr_top=None)
    meta["gauge"] = area_gauge(img, AREA_KM2["2025"])
    return img.convert("RGB"), meta


def fill_under(mask_img, rect):
    """Share of a caption's width that has territory under its lower edge (%)."""
    a = np.asarray(mask_img)[:, max(0, int(rect[0] * S)):min(CW, int(rect[2] * S))]
    if not a.size:
        return None
    ys = np.where(a > 128, np.arange(a.shape[0])[:, None], a.shape[0]).min(axis=0)
    return round(float((ys < rect[3] * S).mean()) * 100, 1)


def mask_top(mask_img, x0, x1):
    """Northernmost filled row inside an x-span: what the caption actually sits over."""
    a = np.asarray(mask_img)[:, max(0, int(x0 * S)):min(CW, int(x1 * S))]
    rows = np.where((a > 128).any(axis=1))[0]
    return round(float(rows[0]) / S, 1) if rows.size else None


def qc_cell(tag, meta):
    top = meta.get("top") or {}
    trect = top.get("rect")
    inner = meta.get("inner") or []
    dr = (meta.get("drama") or {}).get("rect")
    gr = (meta.get("gauge") or {}).get("rect")
    ov = {"top_inner": 0, "top_drama": 0, "drama_inner": 0, "gauge_any": 0,
          "arrow_inner": 0, "arrow_top": 0, "arrow_drama": 0}
    if trect:
        ov["top_inner"] = sum(1 for b in inner if _ovl(trect, b))
        if dr:
            ov["top_drama"] = int(_ovl(trect, dr))
        if gr:
            ov["gauge_any"] += int(_ovl(trect, gr))
    if dr:
        ov["drama_inner"] = sum(1 for b in inner if _ovl(dr, b))
        if gr:
            ov["gauge_any"] += int(_ovl(dr, gr))
    if gr:
        ov["gauge_any"] += sum(1 for b in inner if _ovl(gr, b, pad=4))
    for a in meta.get("arrows") or []:
        ov["arrow_inner"] += sum(1 for b in inner if _ovl(a, b, pad=4))
        if dr:
            ov["arrow_drama"] += int(_ovl(a, dr, pad=4))
        if trect:
            ov["arrow_top"] += int(_ovl(a, trect, pad=4))
        if gr:
            ov["gauge_any"] += int(_ovl(a, gr, pad=4))
    gap = None
    tt = meta.get("terr_top_span", meta.get("terr_top"))
    if dr and tt:
        gap = round(tt - dr[3], 1)
    return dict(tag=tag,
                top_pct=[round(top.get("top", 0) / H * 100, 2),
                         round(top.get("bottom", 0) / H * 100, 2)] if top.get("top") else None,
                drama_pct=[round(dr[1] / H * 100, 2), round(dr[3] / H * 100, 2)] if dr else None,
                gauge_pct=[round(gr[1] / H * 100, 2), round(gr[3] / H * 100, 2)] if gr else None,
                terr_top=tt, drama_to_map=gap, fill_under=meta.get("fill_under"),
                overlaps=ov, total_overlaps=sum(ov.values()))


# ------------------------------------------------------------------ v2 sheet
ZOOM = [
    dict(rect=(60, 190, 1020, 500), of="10", note="1795 라벨+카피 (확대) — 연도 바로 밑 한 줄, 금색 + 다크 스트로크"),
    dict(rect=(60, 190, 1020, 500), of="15", note="1939 라벨+카피 (확대) — 연도 바로 밑 한 줄"),
    dict(rect=(40, 690, 1040, 1520), of="10", note="1795 화살표 3방향 + 분할 절단선 — 프로이센/러시아/오스트리아"),
    dict(rect=(40, 690, 1040, 1450), of="15", note="1939 화살표 2방향 + 9/28 조약선 — 독일/소련, 라벨 이격 확인"),
    dict(rect=(60, 190, 1020, 520), of="07", note="1569 전면 채움 컷 — 흰 밴드 위 카피 판독 확인"),
    dict(rect=(60, 1530, 1020, 1740), of="19", note="게이지 (확대) — 2025 312,000 km² · 피크 눈금 1,068k"),
]


def build_sheet_v2():
    shots, metas = [], []
    for c in CELLS:
        if c["kind"] == "era":
            img, meta = era_still_v2(c["key"], drama=DRAMA.get(c["key"]))
        elif c["kind"] in ("intro", "outro"):
            img, meta = intro_v2(zoom=c.get("zoom", 0.0))
        else:
            img, info = cell_image(**c)
            meta = dict(top=info, inner=[], arrows=[], seam=[], terr_top=None)
        shots.append(img)
        metas.append(meta)

    qc = [qc_cell(c["tag"], m) for c, m in zip(CELLS, metas)]
    ovl = sum(q["total_overlaps"] for q in qc)
    tops = [q["top_pct"] for q in qc if q["top_pct"]]
    dband = [min(q["drama_pct"][0] for q in qc if q["drama_pct"]),
             max(q["drama_pct"][1] for q in qc if q["drama_pct"])]
    gband = [min(q["gauge_pct"][0] for q in qc if q["gauge_pct"]),
             max(q["gauge_pct"][1] for q in qc if q["gauge_pct"])]
    band = [min(t[0] for t in tops), max(t[1] for t in tops)]
    gaps = {c["tag"]: q["drama_to_map"] for c, q in zip(CELLS, qc) if q["drama_to_map"] is not None}

    CELL_W = 470
    GUT, PAD = 18, 40
    rows = (len(CELLS) + 3) // 4
    ch = int(CELL_W * H / W)
    cap_h = 74
    zw = 940
    zrows = [ZOOM[i:i + 2] for i in range(0, len(ZOOM), 2)]
    zcap = 62

    def zh(z):
        return int(zw * (z["rect"][3] - z["rect"][1]) / (z["rect"][2] - z["rect"][0]))

    head = 300
    sheet_h = head + rows * (ch + cap_h) + (rows - 1) * GUT + 60
    for zr in zrows:
        sheet_h += max(zh(z) for z in zr) + zcap + GUT
    sw = PAD * 2 + 4 * CELL_W + 3 * GUT
    sh = sheet_h + PAD
    sheet = Image.new("RGB", (sw, sh), (13, 12, 11))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(KR, 40)
    f_s = ImageFont.truetype(KR, 20)
    f_c = ImageFont.truetype(KR, 19)
    f_tag = ImageFont.truetype(MONT_B, 17)

    d.text((PAD, 30), "FlipCut · 폴란드 영토 변화 v2 — @histomex 규격 + 재미요소 3종 (정지 시트)",
           font=f_t, fill=(248, 244, 235))
    d.text((PAD, 88), "기존 유지: 100% 고정 카메라 · 국기 채움 + 지형 릴리프 22% · 시대명+연도 라벨 · 불필요한 회색 문구 없음",
           font=f_s, fill=(176, 166, 150))
    d.text((PAD, 116), "① 연도 바로 밑 드라마 카피 6컷(금색) ② 1795·1939 침공 화살표 + 발광 분할 절단선 ③ 하단 실시간 영토 면적 게이지",
           font=f_s, fill=(226, 196, 120))
    d.text((PAD, 148), f"실측: 라벨 블록 {band[0]:.1f}–{band[1]:.1f}% (규격 12.5–21.5%) · "
                       f"드라마 라인 {dband[0]:.1f}–{dband[1]:.1f}% · 게이지 {gband[0]:.1f}–{gband[1]:.1f}% · "
                       f"요소 간 겹침 {ovl}건", font=f_s, fill=(198, 158, 96))
    fu = {c["tag"]: q["fill_under"] for c, q in zip(CELLS, qc) if q.get("fill_under") is not None}
    fs = " · ".join(f"{k} {v:.0f}%" for k, v in fu.items())
    d.text((PAD, 176), f"드라마 카피 아래에 영토가 걸친 폭: {fs}  (0% = 카피가 지도와 완전 분리 · "
                       f"07은 프레임 전면 채움, 10은 영토 끝단이 밴드까지 올라옴)",
           font=f_s, fill=(176, 166, 150))
    d.text((PAD, 204), "면적: 발행 면적 기준 · 피크 1,068,000 km² = 100% · 눈금 최대 1,200,000 · 1795·1939는 폴란드 국가 소멸로 0",
           font=f_s, fill=(176, 166, 150))
    d.text((PAD, 232), "미리보기 아님: 1080×1920 · 30fps · MP4 렌더 안 함 (정지 시트 검수용) · 국경 출처 OpenHistoricalMap CC0 / historical-basemaps / CShapes 2.0",
           font=f_s, fill=(128, 120, 108))

    y0 = head
    for i, img in enumerate(shots):
        col, row = i % 4, i // 4
        x = PAD + col * (CELL_W + GUT)
        y = y0 + row * (ch + cap_h + GUT)
        sheet.paste(img.resize((CELL_W, ch), Image.LANCZOS), (x, y))
        d.text((x, y + ch + 8), CELLS[i]["tag"], font=f_tag, fill=(198, 158, 96))
        d.text((x + 30, y + ch + 6), CELLS[i]["note"], font=f_c, fill=(186, 176, 160))
        dr = DRAMA.get(CELLS[i].get("key"))
        if dr:
            d.text((x + 30, y + ch + 30), f"↳ {dr}", font=f_c, fill=(226, 196, 120))
        if CELLS[i].get("key") in ("1795", "1939"):
            d.text((x + 30, y + ch + 52), "↳ 화살표 + 절단선", font=f_c, fill=(226, 196, 120))
    y = y0 + rows * (ch + cap_h) + (rows - 1) * GUT + 30
    d.text((PAD, y - 6), "확대 검수 (시트 셀 대비 2배) — 요소 겹침·대비·절단선 방향 육안 확인",
           font=f_s, fill=(226, 196, 120))
    y += 22
    for zr in zrows:
        for j, z in enumerate(zr):
            x = PAD + j * (zw + GUT)
            src = shots[int(z["of"]) - 1]
            r = z["rect"]
            crop = src.crop((int(r[0] * S), int(r[1] * S), int(r[2] * S), int(r[3] * S)))
            crop = crop.resize((zw, zh(z)), Image.LANCZOS)
            sheet.paste(crop, (x, y))
            d.text((x, y + zh(z) + 6), f"{z['of']} · {z['note']}", font=f_c, fill=(186, 176, 160))
        y += max(zh(z) for z in zr) + zcap + GUT

    out = Path("/workspace/downloads/flipcut_poland_v2_sheet.png")
    sheet.save(out, optimize=True)
    (OUT / "sheet_qc_v2.json").write_text(json.dumps(dict(
        band_pct=band, drama_pct=dband, gauge_pct=gband, overlaps=ovl,
        drama_to_map=gaps, fill_under={c["tag"]: q.get("fill_under") for c, q in zip(CELLS, qc)},
        cells=qc), indent=1, ensure_ascii=False))
    print(out, sheet.size, round(out.stat().st_size / 1e6, 2), "MB")
    print("band", [round(v, 2) for v in band], "drama", dband, "gauge", gband, "overlaps", ovl)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "sheet2"
    if cmd == "sheet2":
        build_sheet_v2()
    elif cmd in ("still2", "still"):
        key = sys.argv[2]
        img, meta = era_still_v2(key, drama=DRAMA.get(key)) if cmd == "still2" \
            else (lambda t: (t[0], dict(top=t[1])))(era_still(key))
        p = OUT / f"v2_{key}.png"
        img.save(p)
        print(p, img.size)
        print(json.dumps({k: v for k, v in meta.items() if k != "top"}, ensure_ascii=False))
        print(json.dumps(meta.get("top"), ensure_ascii=False))
    else:
        build_sheet()
