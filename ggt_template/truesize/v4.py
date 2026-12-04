"""True Size **v4** — the BrandMap-grade frame.

Four rules, taken from `@flipcut` BrandMap (「The Brands That Keep Japan Alive」)
and the top-6 vertical true-size channels, and applied here as one fixed layout
so every cut of the format is recognisably the same show:

A. **One fixed header line.**  Small amber kicker (`TRUE SIZE`) over a bold white
   title, left-aligned in the top 12 % of the frame, closed by a 1 px amber rule.
   Position, size and line count never change between cuts — the map moves, the
   header does not.
B. **No zoom-out.**  The camera is fitted to the pair's bounding box so it fills
   ≥55 % of the frame height, and the map is full-bleed: a wide country (Russia,
   the Lower 48) runs past the frame edge and is cropped on purpose instead of
   shrinking the whole picture into a stamp with empty sea above it.  Scale is
   carried by a white dotted measure, not by the old scale bar.
C. **Two colours, house tone.**  The measured country is amber `#FFC94E`, the
   country it is measured against is translucent cyan; where they overlap the
   cyan reads through.  Labels are black pills.  No flag drape — the ground is
   BrandMap's deep navy sea over a desaturated, legible land, so the only
   saturated thing on screen is the subject.
D. **The number lives on the map.**  No bottom result card.  One oversized ratio
   (`14.0×`) is set directly on clean water, and the bottom of the frame keeps a
   single caption line plus the source line.

Usage
-----
    python3 -m ggt_template.truesize.v4 --cut v4_ep01 --out /workspace/downloads/x.png
    python3 -m ggt_template.truesize.v4 --all --dest /workspace/downloads
    python3 -m ggt_template.truesize.v4 --sheets --dest /workspace/downloads
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from .basemap import Plate
from .geodata import composite, published
from .projection import project
from .render import (FONT_BLACK, FONT_BOLD, FONT_MED, FONT_SEMI, FONTS, H, W,
                     Cam, Shape, clamp)

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
SPEC = HERE / 'specs' / 'v4_compositions.json'

AMBER = (255, 201, 78)          # #FFC94E — the measured subject
AMBER_RIM = (255, 232, 186)
CYAN = (86, 214, 226)           # the country it is measured against
CYAN_LO, CYAN_HI = (12, 54, 70), (132, 214, 226)
CYAN_TINT = (122, 224, 244)     # multiply tint for the second subject
CYAN_RIM = (176, 244, 252)
INK = (6, 8, 12)
WHITE = (255, 255, 255)

MARGIN = 64
ANCHOR_TOP = 264
KICKER_Y, KICKER_SIZE, KICKER_TRACK = 82, 27, 10
TITLE_Y, TITLE_SIZE = 126, 62
RULE_Y = 222
NUM_SIZE = 196
NUM_LABEL_SIZE = 21
CAPTION_Y, CAPTION_SIZE = 1804, 33
SOURCE_Y = 1872
BRACKET_Y = 1668


# ------------------------------------------------------------------ text utils
def tracked(d, text, font, xy, fill, tracking=0, anchor_left=True):
    """Draw text with letter-spacing; returns the drawn width."""
    x, y = xy
    x0 = x
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + tracking
    return x - tracking - x0


def tracked_width(d, text, font, tracking=0):
    return sum(d.textlength(ch, font=font) for ch in text) + tracking * max(0, len(text) - 1)


# ------------------------------------------------------------------ plate look
def grade_v4(img: Image.Image) -> Image.Image:
    """BrandMap house tone: quiet, cool navy water; land legible but never loud."""
    out = ImageEnhance.Color(img).enhance(0.58)
    out = ImageEnhance.Brightness(out).enhance(0.82)
    out = ImageEnhance.Contrast(out).enhance(1.06)
    arr = np.asarray(out, np.float32)
    lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
    # NE2's land comes in warm cream; BrandMap's is green-grey. Pull the land
    # channels toward green before the shadow tint, so the sea stays blue.
    lw = np.clip((lum - 60.0) / 70.0, 0, 1)[..., None]
    arr = arr * (1.0 - lw) + arr * np.asarray((0.84, 1.00, 0.86), np.float32) * lw
    w = (np.clip((74.0 - lum) / 74.0, 0, 1) ** 1.2 * 0.55)[..., None]
    tint = np.asarray((10, 36, 52), np.float32)
    arr = arr * (1.0 - w) + tint * w
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=1.4, percent=42, threshold=2))


def polar_fade(img: Image.Image, cam: Cam, lat0=64.0, lat1=82.0, depth=0.90) -> Image.Image:
    """Carry the top of a 9:16 frame into polar night.

    The baked plate fades above ~81°N, which left a straight, darker band where
    the fade met live imagery — the same seam the v3 episodes fought. Doing it
    by latitude, lower and over a longer ramp, turns that edge into a gradient.
    """
    ys = np.arange(H, dtype=np.float64)
    y_km = cam.cy + (H / 2.0 - ys) * cam.k
    xs = np.full_like(y_km, cam.cx)
    _, lat = equal_earth_inv(xs, y_km)
    w = (np.clip((lat - lat0) / (lat1 - lat0), 0, 1) ** 1.35) * depth
    if float(w.max()) < 0.02:
        return img
    arr = np.asarray(img, dtype=np.float32)
    bg = np.asarray((9, 25, 40), np.float32)
    arr = arr * (1 - w[:, None, None]) + bg * w[:, None, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ composition
@dataclass
class Cut:
    raw: dict
    shape_a: Shape = None
    shape_b: Shape = None
    area_a: float = 0.0
    area_b: float = 0.0

    def __post_init__(self):
        r = self.raw
        self.shape_a = Shape(composite(r['a']['name']), 'ee')
        self.shape_b = Shape(composite(r['b']['name']), 'ee')
        self.area_a = published(r['a']['name'])['area']
        self.area_b = published(r['b']['name'])['area']

    @property
    def id(self):
        return self.raw['id']

    def ratio(self):
        return max(self.area_a, self.area_b) / min(self.area_a, self.area_b)

    def union(self):
        boxes = [s.view_bbox for s in (self.shape_a, self.shape_b)]
        return (min(b[0] for b in boxes), min(b[1] for b in boxes),
                max(b[2] for b in boxes), max(b[3] for b in boxes))

    def fill_frac(self):
        u = self.union()
        return (u[3] - u[1]) / (H * self.cam().k)

    def cam(self) -> Cam:
        """Camera that hangs the pair from a fixed line under the header.

        Rule B in practice: the pair's bounding box starts just under the header
        rule and is scaled to fill `h` of the frame height, so no cut opens with
        a band of empty sea at the top — the vertical placement is the same in
        every cut and only the zoom follows the pair.
        """
        c = self.raw['cam']
        u = self.union()
        h_km = u[3] - u[1]
        k = h_km / (float(c['h']) * H)
        cx = (u[0] + u[2]) / 2.0 + float(c.get('dx_km', 0.0))
        top = float(c.get('top', ANCHOR_TOP))
        cy = u[3] - (H / 2.0 - top) * k
        return Cam(float(cx), float(cy), k)


def load_cuts() -> dict:
    doc = json.loads(SPEC.read_text(encoding='utf-8'))
    return {c['id']: Cut(c) for c in doc['cuts']}, doc.get('grade', {})


# ------------------------------------------------------------------ drawing bits
def draw_header(img, title):
    """Rule A — identical in every cut: kicker, one bold line, 1 px amber rule."""
    d = ImageDraw.Draw(img, 'RGBA')
    f_k = FONTS.get(FONT_BOLD, KICKER_SIZE)
    f_t = FONTS.get(FONT_BLACK, TITLE_SIZE)
    tracked(d, 'TRUE SIZE', f_k, (MARGIN, KICKER_Y), AMBER + (245,), tracking=KICKER_TRACK)
    d.text((MARGIN + 1, TITLE_Y + 3), title, font=f_t, fill=(0, 0, 0, 120))
    d.text((MARGIN, TITLE_Y), title, font=f_t, fill=WHITE + (252,))
    d.line([MARGIN, RULE_Y, W - MARGIN, RULE_Y], fill=AMBER + (165,), width=1)


def draw_scrims(img):
    d = ImageDraw.Draw(img, 'RGBA')
    for i in range(330):
        a = int(135 * (1 - i / 330.0) ** 2.8)
        d.line([0, i, W, i], fill=(3, 7, 12, a))
    for i in range(320):
        y = H - 320 + i
        a = int(140 * (i / 320.0) ** 1.5)
        d.line([0, y, W, y], fill=(3, 7, 12, a))


def draw_fill(img, base, shape, cam, color, alpha, near_km=None):
    m = shape.mask(cam, blur=1.2, near_km=near_km)
    img.paste(Image.new('RGB', (W, H), color), (0, 0), m.point(lambda v: int(v * alpha)))


def draw_fill_terrain(img, base, shape, cam, color, alpha, near_km=None):
    """Fill that keeps the terrain relief under it — a colour, not a sticker."""
    m = shape.mask(cam, blur=1.2, near_km=near_km)
    lum = ImageOps.autocontrast(ImageOps.grayscale(base), cutoff=2)
    shade = lum.point(lambda v: int(255 * (0.94 + 0.07 * (v / 255.0))))
    tile = ImageChops.multiply(Image.new('RGB', (W, H), color),
                               Image.merge('RGB', (shade, shade, shade)))
    img.paste(tile, (0, 0), m.point(lambda v: int(v * alpha)))


def draw_fill_tint(img, base, shape, cam, lo, hi, alpha, near_km=None):
    """Second subject: the ground's relief re-lit in cyan.

    A plain translucent cyan over warm land came out as pale mint and read like
    fog on the map. Mapping the terrain's luminance onto a cyan ramp keeps the
    relief and makes the mass unmistakably the second country.
    """
    m = shape.mask(cam, blur=1.2, near_km=near_km)
    lum = ImageOps.autocontrast(ImageOps.grayscale(base), cutoff=2)
    arr = np.asarray(lum, np.float32)[..., None] / 255.0
    arr = 0.46 + 0.54 * arr
    ramp = np.asarray(lo, np.float32) * (1 - arr) + np.asarray(hi, np.float32) * arr
    tile = Image.fromarray(np.clip(ramp, 0, 255).astype(np.uint8))
    img.paste(tile, (0, 0), m.point(lambda v: int(v * alpha)))


def draw_rims(img, shape, cam, rim_color, width=3, near_km=None):
    img.paste((8, 12, 18), (0, 0),
              shape.stroke(cam, width=width + 4, color=(8, 12, 18, 150), near_km=near_km)
              .split()[3].point(lambda v: int(v * 0.85)))
    img = Image.alpha_composite(img.convert('RGBA'),
                                shape.stroke(cam, width=width, color=rim_color, near_km=near_km))
    return img.convert('RGB')


def pill(img, text, xy, dot_color, leader=None):
    """Black pill label, house grammar from BrandMap's region tags."""
    d = ImageDraw.Draw(img, 'RGBA')
    f = FONTS.get(FONT_BOLD, 25)
    tw = d.textlength(text, font=f)
    w = tw + 56
    h = 44
    x, y = xy
    x0, y0 = x - w / 2, y - h / 2
    x0 = clamp(x0, 24, W - 24 - w)
    y0 = clamp(y0, 252, 1640 - h)
    if leader is not None:
        lx, ly = leader
        cx, cy = x0 + w / 2, y0 + h / 2
        ex = x0 + w if lx > cx else x0
        d.line([ex, cy, lx, ly], fill=(255, 255, 255, 120), width=2)
        d.ellipse([lx - 3.5, ly - 3.5, lx + 3.5, ly + 3.5], fill=WHITE + (215,))
    d.rounded_rectangle([x0 + 2, y0 + 3, x0 + w + 2, y0 + h + 3], radius=9, fill=(0, 0, 0, 90))
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=9, fill=INK + (215,),
                        outline=(255, 255, 255, 46), width=1)
    d.ellipse([x0 + 15, y0 + h / 2 - 5, x0 + 25, y0 + h / 2 + 5], fill=dot_color + (255,))
    d.text((x0 + 34, y0 + 9), text, font=f, fill=WHITE + (250,))
    return (x0, y0, x0 + w, y0 + h)


def number_block(img, cut, cam, box=None):
    """Rule D — the ratio set directly on the map, no card under it."""
    d = ImageDraw.Draw(img, 'RGBA')
    txt = f'{cut.ratio():.1f}×'
    f_n = FONTS.get(FONT_BLACK, NUM_SIZE)
    if box is not None:
        cx, cy = box
    else:
        lon, lat = cut.raw['num_at']
        x, y = project('ee', lon, lat)
        cx = W / 2 + (x - cam.cx) / cam.k
        cy = H / 2 - (y - cam.cy) / cam.k
    tw = d.textlength(txt, font=f_n)
    asc, desc = f_n.getmetrics()
    left = cx - tw / 2
    top = cy - (asc + desc) / 2
    d.text((left + 1, top + 7), txt, font=f_n, fill=(0, 0, 0, 120))
    d.text((left, top), txt, font=f_n, fill=AMBER + (250,))
    f_l = FONTS.get(FONT_BOLD, NUM_LABEL_SIZE)
    lab = 'REAL AREA RATIO'
    lw = tracked_width(d, lab, f_l, tracking=6)
    ly = top + asc + desc + 6
    tracked(d, lab, f_l, (cx - lw / 2, ly), (255, 255, 255, 185), tracking=6)
    return (left, top, left + tw, ly + NUM_LABEL_SIZE + 6)


def land_mask(cut, cam, scale=4):
    """Low-res land raster for this camera — where there is nothing to sit on."""
    from PIL import ImageDraw as _ID
    from .geodata import _simplified, rings as _rings
    mw, mh = W // scale, H // scale
    m = Image.new('L', (mw, mh), 0)
    d = _ID.Draw(m)
    for name in _simplified():
        try:
            g = composite(name)
        except Exception:                                    # noqa: BLE001
            continue
        for kind, lonlat in _rings(g, min_area_km2=9000):
            if kind != 'ext':
                continue
            x, y = project('ee', lonlat[:, 0], lonlat[:, 1])
            sx = (W / 2.0 + (x - cam.cx) / cam.k) / scale
            sy = (H / 2.0 - (y - cam.cy) / cam.k) / scale
            if sx.max() < 0 or sx.min() > mw or sy.max() < 0 or sy.min() > mh:
                continue
            if sx.max() - sx.min() > 3 * mw:
                continue          # dateline ring: not a shape, a band across the map
            d.polygon(list(zip(sx.tolist(), sy.tolist())), fill=255)
    return m


def best_number_spot(cut, cam, blocked=()):
    """Pick clean water for the number: the topmost all-sea box that fits."""
    from PIL import ImageDraw as _ID
    d0 = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    f_n = FONTS.get(FONT_BLACK, NUM_SIZE)
    tw = d0.textlength(f'{cut.ratio():.1f}×', font=f_n)
    asc, desc = f_n.getmetrics()
    bw, bh = int(tw) + 30, int(asc + desc) + 70
    land = land_mask(cut, cam)
    mw, mh = land.size
    scale = W / mw
    best = None
    for cy in range(int(ANCHOR_TOP + bh / 2), int(CAPTION_Y - 60 - bh / 2), 10):
        for cx in range(int(bw / 2) + 26, W - int(bw / 2) - 26, 10):
            b = (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)
            if any(b[0] < q[2] + 10 and q[0] - 10 < b[2] and
                   b[1] < q[3] + 10 and q[1] - 10 < b[3] for q in blocked):
                continue
            sub = land.crop((int(b[0] / scale), int(b[1] / scale),
                             int(b[2] / scale) + 1, int(b[3] / scale) + 1))
            area = sub.size[0] * sub.size[1]
            if not area:
                continue
            frac = sum(sub.histogram()[180:]) / area
            if frac > 0.10:
                continue
            # clean water first, then high in the frame, then near the centre
            score = frac * 2600.0 + cy * 0.55 + abs(cx - W / 2) * 0.25
            if best is None or score < best[0]:
                best = (score, cx, cy, frac)
    if best is None:
        return None
    return (best[1], best[2])


def draw_equator(img, cam):
    """White dotted equator — the scale is geodetic, not decorative."""
    y = H / 2 - (0.0 - cam.cy) / cam.k
    if not (260 < y < 1660):
        return
    d = ImageDraw.Draw(img, 'RGBA')
    x = 18
    while x < W - 18:
        d.line([x, y, x + 13, y], fill=(255, 255, 255, 110), width=3)
        x += 27
    f = FONTS.get(FONT_BOLD, 18)
    tracked(d, 'EQUATOR', f, (MARGIN, y - 30), (255, 255, 255, 165), tracking=5)


def draw_measure(img, cam):
    """Vertical white dotted measure — true km in Equal Earth are vertical."""
    d = ImageDraw.Draw(img, 'RGBA')
    px = km = None
    for cand in (500, 1000, 2000, 3000):
        p = cand / cam.k
        if 130 <= p <= 300:
            px, km = p, cand
            break
    if px is None:
        km = 1000
        px = km / cam.k
    x = W - 46
    y1 = BRACKET_Y
    y0 = y1 - px
    for ax, col, wid in ((x, (0, 0, 0, 110), 6), (x, (255, 255, 255, 190), 3)):
        yy = y0
        while yy < y1:
            d.line([ax, yy, ax, min(y1, yy + 11)], fill=col, width=wid)
            yy += 25
    for yy in (y0, y1):
        d.line([x - 8, yy, x + 8, yy], fill=(0, 0, 0, 110), width=5)
        d.line([x - 7, yy, x + 7, yy], fill=(255, 255, 255, 205), width=2)
    f = FONTS.get(FONT_BOLD, 17)
    lab = f'{km:,} km'
    lw = tracked_width(d, lab, f, tracking=3)
    lx = x - lw - 26
    ly = y1 - 30
    d.rounded_rectangle([lx - 10, ly - 6, lx + lw + 10, ly + 26], radius=6,
                        fill=INK + (190,), outline=(255, 255, 255, 34), width=1)
    tracked(d, lab, f, (lx, ly), (255, 255, 255, 215), tracking=3)


def draw_footer(img, cut):
    """One caption line, colour-keyed to the two fills, and the source under it."""
    d = ImageDraw.Draw(img, 'RGBA')
    f = FONTS.get(FONT_SEMI, CAPTION_SIZE)
    order = cut.raw.get('caption_order') or ['b', 'a']
    parts = []
    for key in order:
        area = cut.area_a if key == 'a' else cut.area_b
        label = cut.raw[key]['label']
        parts.append((key, f'{label} {area / 1e6:.2f}M km²'))
    sep = '  ·  '
    widths = [d.textlength(t, font=f) for _, t in parts]
    sep_w = d.textlength(sep, font=f)
    total = sum(widths) + sep_w * (len(parts) - 1)
    x = W / 2 - total / 2
    for i, ((key, txt), tw) in enumerate(zip(parts, widths)):
        if i:
            d.text((x, CAPTION_Y), sep, font=f, fill=(255, 255, 255, 130))
            x += sep_w
        col = AMBER if key == 'a' else CYAN
        d.ellipse([x - 20, CAPTION_Y + 13, x - 8, CAPTION_Y + 25], fill=col + (255,))
        d.text((x + 1, CAPTION_Y + 3), txt, font=f, fill=(0, 0, 0, 150))
        d.text((x, CAPTION_Y), txt, font=f, fill=WHITE + (250,))
        x += tw
    src = cut.raw.get('source', '')
    if src:
        d.text((W / 2, SOURCE_Y), src, font=FONTS.get(FONT_MED, 17),
               fill=(255, 255, 255, 108), anchor='ma')


def grain_and_vignette(img):
    """Same grain/vignette the v3 episodes carry, so the sheet compares looks."""
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 6.0, (H, W)).astype(np.float32)
    g = np.clip(128 + noise / 6.0 * 58, 0, 255).astype(np.uint8)
    grain = Image.fromarray(np.dstack([g, g, g]))
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.60)) ** 2 + ((yy - H / 2) / (H * 0.60)) ** 2)
    vig = np.clip(1.0 - 0.30 * np.clip(r - 0.66, 0, 2) ** 1.3, 0.55, 1.0)
    a = np.clip((1.0 - vig) * 255 * 0.9, 0, 255).astype(np.uint8)
    vg = Image.fromarray(np.dstack([np.zeros((H, W), np.uint8)] * 3 + [a]), 'RGBA')
    out = Image.blend(img.convert('RGB'), grain, 0.05)
    return Image.alpha_composite(out.convert('RGBA'), vg).convert('RGB')


# ------------------------------------------------------------------ one frame
def render_cut(cut: Cut) -> Image.Image:
    cam = cut.cam()
    plate = Plate.equal_area()
    base = grade_v4(plate.crop(cam.cx, cam.cy, cam.k, (W, H)))
    img = base.convert('RGB')

    # C — two colours: cyan ground first, amber subject over it (overlap = mix)
    draw_fill_tint(img, base, cut.shape_b, cam, CYAN_LO, CYAN_HI, 0.92)
    draw_fill_terrain(img, base, cut.shape_a, cam, AMBER, 0.90)
    img = draw_rims(img, cut.shape_b, cam, CYAN_RIM + (215,), width=3)
    img = draw_rims(img, cut.shape_a, cam, AMBER_RIM + (245,), width=3)

    draw_equator(img, cam)

    # labels — pills, anchored in the country, leader line when pushed outside
    boxes = []
    for key, shp, col in (('a', cut.shape_a, AMBER), ('b', cut.shape_b, CYAN)):
        spec = (cut.raw.get('labels') or {}).get(key)
        if not spec:
            continue
        x, y = project('ee', spec['lon'], spec['lat'])
        ax = W / 2 + (x - cam.cx) / cam.k
        ay = H / 2 - (y - cam.cy) / cam.k
        px = float(spec.get('dx_km', 0.0)) / cam.k
        py = float(spec.get('dy_km', 0.0)) / cam.k
        leader = (ax, ay) if spec.get('leader') else None
        boxes.append(pill(img, cut.raw[key]['label'], (ax + px, ay + py), col, leader=leader))

    draw_scrims(img)
    draw_header(img, cut.raw['title'])
    spot = best_number_spot(cut, cam, blocked=boxes)
    number_block(img, cut, cam, box=spot)
    draw_measure(img, cam)
    draw_footer(img, cut)
    return grain_and_vignette(img)


# ------------------------------------------------------------------ v3 compare
def render_v3(episode_id: str) -> Image.Image:
    """The verdict frame the current v3 code renders — the 'before' of the sheet."""
    from .render import Renderer, load_episode
    ep = load_episode(episode_id)
    r = Renderer(ep)
    tl = r.prepare(None)
    last = [s for s in tl if ep.scenes[s['idx']]['kind'] == 'verdict'][0]
    t = (last['t0'] + last['t1']) / 2
    return r.frame_at(t)


# ------------------------------------------------------------------ sheets
def _panel(img, w):
    th = int(w * H / W)
    return img.resize((w, th), Image.LANCZOS), th


def sheet(cuts, frames, dest: Path, title, sub):
    pad, tw = 26, 452
    th = int(tw * H / W)
    head, foot = 108, 210
    cols = 3
    sheet_w = cols * tw + (cols + 1) * pad
    sheet_h = head + th + 92 + foot
    sh = Image.new('RGB', (sheet_w, sheet_h), (10, 11, 13))
    d = ImageDraw.Draw(sh)
    d.text((pad, 30), title, font=FONTS.get(FONT_BLACK, 34), fill=WHITE)
    d.text((pad, 74), sub, font=FONTS.get(FONT_MED, 20), fill=(190, 194, 200))
    for i, (cut, fr) in enumerate(zip(cuts, frames)):
        x = pad + i * (tw + pad)
        im, _ = _panel(fr, tw)
        sh.paste(im, (x, head))
        d.rectangle([x, head, x + tw - 1, head + th - 1], outline=(52, 56, 62))
        d.text((x + 2, head + th + 10), f'{cut.id[3:]}  {cut.raw["title"]}  ·  {cut.ratio():.1f}×',
               font=FONTS.get(FONT_BOLD, 20), fill=(235, 235, 238))
        d.text((x + 2, head + th + 40), f'pair fills {cut.fill_frac() * 100:.0f} % of frame height · 1080×1920',
               font=FONTS.get(FONT_MED, 15), fill=(140, 145, 152))
    y = head + th + 92
    rules = [
        ('A  header', 'amber kicker + one bold line, top 12 %, 1 px amber rule — same position every cut'),
        ('B  no zoom-out', 'pair hung from y=264 (under the header) and fitted to 55–75 % of frame height; wide countries crop'),
        ('C  two colours', 'amber #FFC94E subject · cyan ground (terrain kept) · black pills · BrandMap navy sea'),
        ('D  number on map', '14.0× / 1.8× / 5.2× set on clean ground; no bottom card, one caption line + source'),
    ]
    for i, (k, v) in enumerate(rules):
        yy = y + i * 46
        d.text((pad, yy), k, font=FONTS.get(FONT_BOLD, 18), fill=AMBER)
        d.text((pad + 210, yy), v, font=FONTS.get(FONT_MED, 18), fill=(205, 208, 214))
    sh.save(dest, quality=94)
    return dest


def compare(cuts, v4_frames, dest: Path):
    pad, tw = 26, 470
    th = int(tw * H / W)
    head = 108
    row_h = th + 104
    sheet_w = 2 * tw + 3 * pad
    sheet_h = head + len(cuts) * row_h + 26
    sh = Image.new('RGB', (sheet_w, sheet_h), (10, 11, 13))
    d = ImageDraw.Draw(sh)
    d.text((pad, 28), 'TRUE SIZE — v3 vs v4 (BrandMap grammar)', font=FONTS.get(FONT_BLACK, 34), fill=WHITE)
    d.text((pad, 72), 'same beats, same data — v4 rebuilds the frame',
           font=FONTS.get(FONT_MED, 19), fill=(190, 194, 200))
    notes = {'v3': 'flag drape · dark top band · 140 px result card',
             'v4': 'amber / cyan · full-bleed fit · header line · ratio on the map'}
    for i, (cut, fr4) in enumerate(zip(cuts, v4_frames)):
        y = head + i * row_h
        fr3 = render_v3(cut.raw['episode'])
        for j, (fr, tag, col) in enumerate(((fr3, 'v3', (150, 150, 156)), (fr4, 'v4', AMBER))):
            x = pad + j * (tw + pad)
            im, _ = _panel(fr, tw)
            sh.paste(im, (x, y))
            d.rectangle([x, y, x + tw - 1, y + th - 1], outline=(52, 56, 62))
            bw = 56 if tag == 'v3' else 60
            d.rounded_rectangle([x + tw - bw - 12, y + 12, x + tw - 12, y + 44],
                                radius=6, fill=(0, 0, 0, 205))
            d.text((x + tw - bw + 7, y + 17), tag, font=FONTS.get(FONT_BOLD, 19), fill=col)
            d.text((x, y + th + 12), notes[tag], font=FONTS.get(FONT_MED, 16), fill=(140, 145, 152))
            if tag == 'v4':
                d.text((x, y + th + 38), f'{cut.raw["title"]}  ·  {cut.ratio():.1f}×  ·  pair fills '
                                         f'{cut.fill_frac() * 100:.0f} % of height',
                       font=FONTS.get(FONT_BOLD, 16), fill=(225, 226, 230))
            else:
                d.text((x, y + th + 38), f'{cut.raw["title"]}  ·  {cut.ratio():.1f}×',
                       font=FONTS.get(FONT_BOLD, 16), fill=(225, 226, 230))
    sh.save(dest, quality=94)
    return dest


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser(description='Render True Size v4 hero stills.')
    ap.add_argument('--cut', default='')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--sheets', action='store_true')
    ap.add_argument('--compare', action='store_true')
    ap.add_argument('--dest', default=str(OUT))
    args = ap.parse_args(argv)

    cuts, _grade = load_cuts()
    dest = Path(args.dest)
    dest.mkdir(parents=True, exist_ok=True)

    if args.cut:
        cut = cuts[args.cut]
        img = render_cut(cut)
        out = dest / f'{cut.id}.png'
        img.save(out)
        print(out)
        return 0

    if args.all or args.sheets or args.compare:
        frames = []
        for cid, cut in cuts.items():
            img = render_cut(cut)
            frames.append(img)
            p = dest / f'{cid}.png'
            img.save(p)
            print(p)
        if args.compare:
            print(compare(list(cuts.values()), frames, dest / 'truesize_v4_compare.png'))
        if args.sheets:
            print(sheet(list(cuts.values()), frames, dest / 'truesize_v4_sheet.png',
                        'TRUE SIZE v4 · BrandMap-grade hero frames · 3 cuts',
                        'ep01 Greenland vs Africa · ep02 Russia vs China · ep03 Alaska vs Lower 48 (5.2×) — stills only, no MP4'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
