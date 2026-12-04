"""True Size Comparison — episode renderer.

One 9:16 frame is: graded base plate → country fills → labels → fixed top
keyword → caption → chips/HUD → grain. The camera is a plain centre + scale in
projection km, so between the Mercator beats and the Equal Earth beats nothing
about the framing code changes — only the projection does, which is exactly the
story the format tells.

Beats (`kind` in the episode spec)
----------------------------------
merc_open   familiar Mercator frame, both countries filled and labelled
merc_hold   same projection, pushing in — the "lie" beat
ee_compare  Equal Earth, entered through a wipe: the shapes correct in place
transplant  country A keeps its pixel size and slides onto B (equal area)
tiles       N copies of A fill B, counted up — the ratio made countable
overflow    the part of B that does not fit inside A, drawn hot
verdict     full-frame card: the ratio, the two published areas, the sources

A projection change is a moving wipe between the outgoing state and the incoming
one, so the correction reads as one continuous move rather than a cut.

Usage
-----
    python3 -m ggt_template.truesize.render --episode ep01_greenland_africa
    python3 -m ggt_template.truesize.render --episode ep03_alaska_lower48 --stills 1,7,12
    python3 -m ggt_template.truesize.render --episode ep01_greenland_africa --no-audio --dry-run

Everything lands in `ggt_template/truesize/out/<episode>/`.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
from shapely.affinity import translate as shp_translate
from shapely.geometry import Point
from shapely.ops import transform as shp_transform

W, H = 1080, 1920
FPS = 30
ROOT = Path(__file__).resolve().parents[1]          # ggt_template/
HERE = Path(__file__).resolve().parent
FONT_DIR = ROOT / 'assets' / 'fonts'
OUT = HERE / 'out'

WHITE = (255, 255, 255)
YELLOW = (255, 198, 26)
OLIVE = (122, 138, 62)
HOT = (255, 96, 44)

FLAG_DIR = HERE / 'assets' / 'flags'

FONT_BLACK = FONT_DIR / 'Montserrat-Black.ttf'
FONT_BOLD = FONT_DIR / 'Montserrat-Bold.ttf'
FONT_SEMI = FONT_DIR / 'Montserrat-SemiBold.ttf'
FONT_MED = FONT_DIR / 'Montserrat-Medium.ttf'

SAFE_TOP = 300
SAFE_BOTTOM = H - 430
CARD_Y0, CARD_Y1 = 1556, 1696      # slim result bar on the verdict beat


# --------------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def ease_io(x):
    x = clamp(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


def ramp(p, a, b):
    if b <= a:
        return 1.0 if p >= b else 0.0
    return smooth((p - a) / (b - a))


@dataclass
class Fonts:
    cache: dict = field(default_factory=dict)

    def get(self, path: Path, size: int):
        key = (str(path), size)
        if key not in self.cache:
            self.cache[key] = ImageFont.truetype(str(path), size)
        return self.cache[key]


FONTS = Fonts()


# --------------------------------------------------------------------- camera
@dataclass
class Cam:
    cx: float
    cy: float
    k: float          # projection km per screen px

    def screen(self, xy: np.ndarray):
        sx = W / 2.0 + (xy[:, 0] - self.cx) / self.k
        sy = H / 2.0 - (xy[:, 1] - self.cy) / self.k
        return sx, sy


@lru_cache(maxsize=16)
def load_flag(code):
    """National flag, dropped into the country's own outline (flag drape).

The archive keeps ISO-coded flags in `ggt_template/assets/flags/`; the three
pilots ship their own copy under `truesize/assets/flags/` so the module renders
without the rest of the tree. Python's `P`-mode PNGs stay palette images —
converting once here keeps the per-frame paste off the decode path.
    """
    if not code:
        return None
    name = str(code).upper()
    for p in (FLAG_DIR / f'{name}.png', ROOT / 'assets' / 'flags' / f'{name}.png'):
        if p.is_file():
            im = Image.open(p).convert('RGB')
            im.load()
            return im
    return None


def cam_from(lon, lat, span_km, proj):
    from .projection import project
    x, y = project(proj, lon, lat)
    return Cam(float(x), float(y), float(span_km) / W)


def cam_lerp(a: Cam, b: Cam, t):
    k = math.exp(lerp(math.log(a.k), math.log(b.k), t))
    return Cam(lerp(a.cx, b.cx, t), lerp(a.cy, b.cy, t), k)


def cam_keys(keys, p, proj):
    keys = sorted(keys, key=lambda r: r[0])
    if p <= keys[0][0]:
        return cam_from(keys[0][1], keys[0][2], keys[0][3], proj)
    for a, b in zip(keys, keys[1:]):
        if a[0] <= p <= b[0]:
            t = 0.0 if b[0] == a[0] else ease_io((p - a[0]) / (b[0] - a[0]))
            return cam_lerp(cam_from(a[1], a[2], a[3], proj),
                            cam_from(b[1], b[2], b[3], proj), t)
    return cam_from(keys[-1][1], keys[-1][2], keys[-1][3], proj)


# --------------------------------------------------------------------- shapes
class Shape:
    """Country geometry pre-projected in km, ready for per-frame affine."""

    def __init__(self, geom, proj, min_area_km2=900.0):
        from .geodata import rings
        from .projection import project
        self.rings = []
        xs, ys = [], []
        for kind, lonlat in rings(geom, min_area_km2=min_area_km2):
            x, y = project(proj, lonlat[:, 0], lonlat[:, 1])
            arr = np.column_stack([np.asarray(x, float), np.asarray(y, float)])
            self.rings.append((kind, arr))
            xs += [float(arr[:, 0].min()), float(arr[:, 0].max())]
            ys += [float(arr[:, 1].min()), float(arr[:, 1].max())]
        # A country that crosses the antimeridian (Russia's Chukotka) has parts
        # on both edges of the map. Draw the shape a second time shifted by a
        # full turn so whichever side the camera is on shows it complete - and
        # never scale or re-centre it, which would break the area comparison.
        self.span_km = 2 * math.pi * 6371.0 if proj in ('merc', 'mercator') else 34_487.879
        lons = [r[1][:, 0] for r in self.rings if len(r[1])]
        if lons:
            lo = min(float(a.min()) for a in lons)
            hi = max(float(a.max()) for a in lons)
            if hi - lo > 300:
                extra = []
                for kind, arr in self.rings:
                    for dx in (-self.span_km, self.span_km):
                        extra.append((kind, arr + np.array([dx, 0.0])))
                self.rings.extend(extra)
        self.bbox = (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 0, 0)
        # Russia's rings unwrap past 180°, so the full bbox covers half the world
        # and is useless as a framing target. The mainland ring (most vertices)
        # is what the eye reads as "where the country is".
        big = max(self.rings, key=lambda r: len(r[1]) if r[0] == 'ext' else 0, default=None)
        if big is not None and len(big[1]):
            arr = big[1]
            self.core_bbox = (float(arr[:, 0].min()), float(arr[:, 1].min()),
                              float(arr[:, 0].max()), float(arr[:, 1].max()))
        else:
            self.core_bbox = self.bbox
        # Framing extent: the mainland plus its near islands, i.e. every ring
        # whose centre is within 7,000 km of the mainland centre. The full bbox
        # of a dateline country (Russia) is half the world and useless here;
        # the core alone would clip Thule and the Aleutians.
        ccx = (self.core_bbox[0] + self.core_bbox[2]) / 2
        ccy = (self.core_bbox[1] + self.core_bbox[3]) / 2
        vx, vy = [], []
        for kind, arr in self.rings:
            if kind != 'ext' or len(arr) < 3:
                continue
            rx = (float(arr[:, 0].min()) + float(arr[:, 0].max())) / 2
            ry = (float(arr[:, 1].min()) + float(arr[:, 1].max())) / 2
            if abs(rx - ccx) > 7000 or abs(ry - ccy) > 7000:
                continue
            vx += [float(arr[:, 0].min()), float(arr[:, 0].max())]
            vy += [float(arr[:, 1].min()), float(arr[:, 1].max())]
        self.view_bbox = ((min(vx), min(vy), max(vx), max(vy)) if vx else self.core_bbox)
        self.geom_km = shp_transform(lambda x, y, z=None: project(proj, x, y), geom)

    @property
    def cx(self):
        return (self.bbox[0] + self.bbox[2]) / 2.0

    @property
    def cy(self):
        return (self.bbox[1] + self.bbox[3]) / 2.0

    def mask(self, cam: Cam, offset=(0.0, 0.0), blur=1.4, outline_only=False, near_km=None):
        m = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(m)
        ox, oy = offset
        ccx = (self.core_bbox[0] + self.core_bbox[2]) / 2
        ccy = (self.core_bbox[1] + self.core_bbox[3]) / 2
        for kind, arr in self.rings:
            if outline_only and kind != 'ext':
                continue
            if len(arr) > 1 and abs(float(arr[:, 0].max() - arr[:, 0].min())) > 120000:
                continue          # duplicated half of a dateline country
            if near_km is not None:
                rx = (float(arr[:, 0].min()) + float(arr[:, 0].max())) / 2 + ox
                ry = (float(arr[:, 1].min()) + float(arr[:, 1].max())) / 2 + oy
                if abs(rx - ccx) > near_km or abs(ry - ccy) > near_km:
                    continue      # far-flung islet: not part of the draped mass
            sx, sy = cam.screen(arr + np.array([ox, oy]))
            if len(sx) < 3:
                continue
            if len(sx) > 1 and (sy.max() - sy.min()) < 5 and (sx.max() - sx.min()) > 40:
                continue          # island chain thinner than a hairline
            if outline_only and (sx.max() - sx.min() < 7 and sy.max() - sy.min() < 7):
                continue                    # specks read as dirt at 1080 px
            d.polygon(list(zip(sx.tolist(), sy.tolist())), fill=255 if kind == 'ext' else 0)
        if blur:
            m = m.filter(ImageFilter.GaussianBlur(blur))
        return m

    def screen_box(self, cam: Cam, offset=(0.0, 0.0), core=True):
        """Projected bbox corners → screen box (x0, y0, x1, y1)."""
        x0, y0, x1, y1 = self.view_bbox if core else self.bbox
        sx, sy = cam.screen(np.array([[x0 + offset[0], y1 + offset[1]],
                                      [x1 + offset[0], y0 + offset[1]]], float))
        return float(sx[0]), float(sy[0]), float(sx[1]), float(sy[1])

    def stroke(self, cam: Cam, offset=(0.0, 0.0), width=2, color=(255, 250, 235, 95), near_km=None):
        """Outline layer for the drawn edge (a real stroke, not FIND_EDGES:
        the edge filter fattens into blobs on fjord-dense coastlines)."""
        layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        ox, oy = offset
        ccx = (self.core_bbox[0] + self.core_bbox[2]) / 2
        ccy = (self.core_bbox[1] + self.core_bbox[3]) / 2
        for kind, arr in self.rings:
            if kind != 'ext':
                continue
            if near_km is not None:
                rx = (float(arr[:, 0].min()) + float(arr[:, 0].max())) / 2 + ox
                ry = (float(arr[:, 1].min()) + float(arr[:, 1].max())) / 2 + oy
                if abs(rx - ccx) > near_km or abs(ry - ccy) > near_km:
                    continue
            sx, sy = cam.screen(arr + np.array([ox, oy]))
            if len(sx) < 4:
                continue
            if sx.max() < -50 or sx.min() > W + 50 or sy.max() < -50 or sy.min() > H + 50:
                continue
            if sx.max() - sx.min() > 3 * W:
                continue          # a dateline-crossing ring, not a coastline
            if (sy.max() - sy.min()) < 5 and (sx.max() - sx.min()) > 40:
                continue          # island chain thinner than a hairline
            d.line(list(zip(sx.tolist(), sy.tolist())), fill=color, width=width,
                   joint='curve')
        return layer


@dataclass
class State:
    proj: str
    cam: Cam
    fills: list = field(default_factory=list)      # dicts
    tiles: list = field(default_factory=list)      # dicts
    excess: list = field(default_factory=list)     # dicts
    labels: list = field(default_factory=list)     # dicts
    chip: str = ''
    counter: str = ''
    fill_prog: float = 0.0          # 0..1 progressive fill of B (the "pour")
    fill_color: tuple = YELLOW
    fill_flag = None                 # texture for the pour (flag drape) or None
    mute: float = 0.0                # 0..1 desaturation of the base plate
    dim: float = 0.0
    flash: float = 0.0


# ------------------------------------------------------------------- episodes
class Episode:
    def __init__(self, spec: dict):
        from .geodata import composite, published
        self.spec = spec
        self.id = spec['id']
        self.subjects = {k: dict(v) for k, v in spec['subjects'].items()}
        for key in ('a', 'b'):
            s = self.subjects[key]
            s['color'] = tuple(int(c) for c in s.get('color', (255, 198, 26)))
            s['geom'] = composite(s['name'])
            s['pub'] = published(s['name'])
            fill = s.get('fill') or {}
            # 'flag' drops the national flag into the territory; a continent has
            # no flag, so it stays a clean flat fill ('solid') - the house rule
            # from GeoGlobeTales / the @histriphy ranking map.
            s['fill_mode'] = fill.get('mode', 'solid')
            s['flag_img'] = load_flag(fill.get('flag')) if s['fill_mode'] == 'flag' else None
            if s['fill_mode'] == 'flag' and s['flag_img'] is None:
                raise SystemExit(f'subject {key} ({s["name"]}) wants a flag fill but '
                                 f'{fill.get("flag")!r} is not in assets/flags')
        self.mute = float(spec.get('mute', 0.40))
        # HUD default is off for this format: the reference channels put one big
        # title on the map and nothing else. A spec can turn any element back on.
        self.hud = {'chip': False, 'scale': False, 'kicker': False}
        self.hud.update(spec.get('hud') or {})
        self.scenes = spec['scenes']
        self.fps = spec.get('fps', FPS)
        self.shapes = {}
        self._scene_cache = {}

    def shape(self, key, proj):
        sk = (key, proj)
        if sk not in self.shapes:
            self.shapes[sk] = Shape(self.subjects[key]['geom'], proj)
        return self.shapes[sk]

    def ratio(self):
        a = self.subjects['a']['pub']['area']
        b = self.subjects['b']['pub']['area']
        return max(a, b) / min(a, b)


def load_episode(name: str) -> Episode:
    spec = json.loads((HERE / 'specs' / f'{name}.json').read_text(encoding='utf-8'))
    return Episode(spec)


# ------------------------------------------------------------------- overlays
def draw_top(img, ep):
    """One line, big, centred — no kicker, no chip: the map is the design."""
    d = ImageDraw.Draw(img, 'RGBA')
    title = ep.spec['top']['title']
    f_t = FONTS.get(FONT_BLACK, 52)
    d.text((W / 2, 96), title, font=f_t, fill=(255, 255, 255, 250), anchor='ma',
           stroke_width=2, stroke_fill=(0, 0, 0, 70))
    tw2 = d.textlength(title, font=f_t)
    d.rectangle([W / 2 - tw2 / 2, 170, W / 2 + tw2 / 2, 172], fill=(255, 198, 26, 190))


def draw_chip(img, text):
    if not text:
        return
    d = ImageDraw.Draw(img, 'RGBA')
    f = FONTS.get(FONT_BOLD, 22)
    tw = d.textlength(text, font=f)
    x0, y0 = 48, 206
    d.rounded_rectangle([x0, y0, x0 + tw + 46, y0 + 42], radius=21,
                        fill=(6, 8, 12, 165), outline=(255, 255, 255, 45))
    d.ellipse([x0 + 14, y0 + 17, x0 + 23, y0 + 26], fill=(255, 198, 26, 235))
    d.text((x0 + 32, y0 + 10), text, font=f, fill=(255, 255, 255, 238))


def wrap_lines(d, text, font, max_w):
    words = text.split()
    lines, cur = [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=font) > max_w and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def draw_caption(img, text, y_center=1520, size=44):
    if not text:
        return
    d = ImageDraw.Draw(img, 'RGBA')
    f = FONTS.get(FONT_SEMI, size)
    lines = wrap_lines(d, text, f, W - 190)[:2]
    total = len(lines) * (size + 16)
    y = y_center - total / 2 + 8
    for ln in lines:
        d.text((W / 2, y), ln, font=f, fill=(255, 255, 255, 252), anchor='ma',
               stroke_width=3, stroke_fill=(0, 0, 0, 150))
        y += size + 16


def draw_scrims(img):
    """Top and bottom gradients: the keyword bar and the caption must never
    fight a bright landmass for contrast.

    The top scrim runs 420 px because a wide Equal Earth frame puts the Arctic
    ice edge just under the keyword bar; at 220 px that ice read as a white
    letterbox stripe across the top of the shot.
    """
    d = ImageDraw.Draw(img, 'RGBA')
    for i in range(420):
        a = int(172 * (1 - i / 420.0) ** 1.7)
        d.line([0, i, W, i], fill=(0, 0, 0, a))
    for i in range(430):
        y = H - 430 + i
        a = int(165 * (i / 430.0) ** 1.5)
        d.line([0, y, W, y], fill=(0, 0, 0, a))


def draw_scalebar(img, cam):
    px, want = None, None
    for v in (300, 500, 1000, 2000, 5000, 10000):
        p = v / cam.k
        if 95 <= p <= 290:
            px, want = p, v
            break
    if px is None:
        want = max(100, int(round(180 * cam.k / 100.0) * 100))
        px = want / cam.k
    d = ImageDraw.Draw(img, 'RGBA')
    x0, y0 = 54, 1806
    d.rounded_rectangle([x0 - 14, y0 - 54, x0 + px + 14, y0 + 16], radius=8,
                        fill=(4, 6, 10, 110))
    d.line([x0, y0, x0 + px, y0], fill=(255, 255, 255, 195), width=3)
    for xx in (x0, x0 + px):
        d.line([xx, y0 - 9, xx, y0 + 9], fill=(255, 255, 255, 195), width=3)
    d.text((x0, y0 - 40), f'{want:,} km', font=FONTS.get(FONT_SEMI, 24),
           fill=(255, 255, 255, 210))


def draw_label(img, txt, sub, xy, color, swatch=None):
    d = ImageDraw.Draw(img, 'RGBA')
    f = FONTS.get(FONT_BOLD, 27)
    f2 = FONTS.get(FONT_SEMI, 20)
    tw = d.textlength(txt, font=f)
    sw = d.textlength(sub, font=f2) if sub else 0
    w = max(tw, sw) + 52
    h = 44 + (24 if sub else 0)
    x, y = xy
    x0, y0 = x - w / 2, y - h / 2
    d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=9,
                        fill=(8, 10, 14, 198), outline=(255, 255, 255, 55))
    if swatch is not None:
        s = swatch.resize((28, 18), Image.LANCZOS)
        img.paste(s, (int(x0 + 10), int(y0 + h / 2 - 9)))
        d.rounded_rectangle([x0 + 10, y0 + h / 2 - 9, x0 + 38, y0 + h / 2 + 9],
                            radius=2, outline=(255, 255, 255, 90))
    else:
        d.rounded_rectangle([x0 + 9, y0 + h / 2 - 5, x0 + 19, y0 + h / 2 + 5], radius=5,
                            fill=color + (255,))
    d.text((x + 6, y0 + 8), txt, font=f, fill=(255, 255, 255, 250), anchor='ma')
    if sub:
        d.text((x + 6, y0 + 39), sub, font=f2, fill=(255, 255, 255, 190), anchor='ma')
    return (x0, y0, x0 + w, y0 + h)


def draw_verdict(img, ep):
    """Slim result bar over a live map — no dimming, no heavy panel.

    The map is the deliverable; the number is a caption line on it. One bar,
    about 140 px tall, sits in the bottom margin: ratio on the left, the two
    measured areas in one line on the right.
    """
    s = ep.subjects
    a, b = s['a']['pub'], s['b']['pub']
    big = max(a['area'], b['area']) / min(a['area'], b['area'])
    d = ImageDraw.Draw(img, 'RGBA')
    x0, x1 = 56, W - 56
    y0, y1 = CARD_Y0, CARD_Y1
    d.rounded_rectangle([x0, y0 + 8, x1, y1 + 8], radius=24, fill=(0, 0, 0, 90))
    d.rounded_rectangle([x0, y0, x1, y1], radius=24, fill=(8, 12, 18, 196),
                        outline=(255, 255, 255, 40), width=2)
    d.line([x0 + 22, y0 + 2, x1 - 22, y0 + 2], fill=(255, 255, 255, 70), width=2)

    d.text((x0 + 34, y0 + 22), f'{big:.1f}×', font=FONTS.get(FONT_BLACK, 74),
           fill=YELLOW + (255,))
    d.text((x0 + 34, y1 - 34), 'REAL RATIO', font=FONTS.get(FONT_BOLD, 16),
           fill=(255, 255, 255, 140))
    mid = x0 + 300
    d.line([mid, y0 + 24, mid, y1 - 24], fill=(255, 255, 255, 36), width=2)

    f_l = FONTS.get(FONT_BOLD, 27)
    f_a = FONTS.get(FONT_MED, 24)
    line1 = f"{s['b']['label']}  {s['b']['pub']['area'] / 1e6:.2f}M km²"
    line2 = f"{s['a']['label']}  {s['a']['pub']['area'] / 1e6:.2f}M km²"
    d.rounded_rectangle([mid + 26, y0 + 34, mid + 38, y0 + 46], radius=3, fill=(255, 255, 255, 235))
    d.text((mid + 50, y0 + 22), line1, font=f_l, fill=(255, 255, 255, 240))
    d.rounded_rectangle([mid + 26, y0 + 82, mid + 38, y0 + 94], radius=3, fill=(255, 255, 255, 120))
    d.text((mid + 50, y0 + 70), line2, font=f_a, fill=(255, 255, 255, 185))


def draw_counter(img, text, unit=''):
    d = ImageDraw.Draw(img, 'RGBA')
    f = FONTS.get(FONT_BLACK, 104)
    d.text((W - 58, 232), text, font=f, fill=YELLOW + (248,), anchor='ra',
           stroke_width=5, stroke_fill=(0, 0, 0, 120))
    if unit:
        d.text((W - 60, 344), unit, font=FONTS.get(FONT_BOLD, 24),
               fill=(255, 255, 255, 210), anchor='ra',
               stroke_width=3, stroke_fill=(0, 0, 0, 110))


# ------------------------------------------------------------------ rendering
class Renderer:
    def __init__(self, ep: Episode):
        self.ep = ep
        self.plates = {}
        # Grain and vignette are baked once into two overlay images: doing them
        # as float32 numpy per frame churns ~75 MB a frame and this box has 4 GB.
        rng = np.random.default_rng(7)
        noise = rng.normal(0, 6.0, (H, W, 1)).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.sqrt(((xx - W / 2) / (W * 0.60)) ** 2 + ((yy - H / 2) / (H * 0.60)) ** 2)
        vig = np.clip(1.0 - 0.32 * np.clip(r - 0.62, 0, 2) ** 1.3, 0.52, 1.0)
        self.grain = Image.fromarray(np.clip(128 + noise[..., 0] / 6.0 * 58, 0, 255)
                                     .astype(np.uint8).repeat(3, 0).reshape(H, W, 3))
        a = np.clip((1.0 - vig) * 255 * 0.9, 0, 255).astype(np.uint8)
        self.vignette = Image.fromarray(
            np.dstack([np.zeros((H, W), np.uint8), np.zeros((H, W), np.uint8),
                       np.zeros((H, W), np.uint8), a]), 'RGBA')
        self.scenes_t = []

    # ---------------------------------------------------------------- plates
    def plate(self, proj):
        from .basemap import Plate
        if proj not in self.plates:
            self.plates[proj] = Plate.equal_area() if proj == 'ee' else Plate.mercator()
        return self.plates[proj]

    # -------------------------------------------------------------- timeline
    def prepare(self, lines_meta=None):
        """Scene windows: from narration lengths when given, else spec `dur`."""
        t = 0.0
        out = []
        for i, sc in enumerate(self.ep.scenes):
            if lines_meta:
                dur = max(sc.get('min', 1.6), lines_meta[i]['dur'] + sc.get('pad', 0.45))
                cap = lines_meta[i]['text']
            else:
                dur = sc.get('dur', 3.0)
                cap = sc.get('caption_src', '')
            out.append({'idx': i, 't0': t, 't1': t + dur, 'caption': cap})
            t += dur
        self.scenes_t = out
        return out

    def total(self):
        return self.scenes_t[-1]['t1'] if self.scenes_t else 0.0

    def frame_at(self, t):
        st = self.scenes_t
        idx = 0
        for i, s in enumerate(st):
            if t >= s['t0']:
                idx = i
        s = st[idx]
        p = clamp((t - s['t0']) / max(1e-6, s['t1'] - s['t0']))
        state = self.state(idx, p)
        img = self._draw_state(state, p, s['caption'],
                               verdict=self.ep.scenes[idx]['kind'] == 'verdict')

        wi = self.ep.scenes[idx].get('wipe_in')
        if wi and t < s['t0'] + wi and idx > 0:
            q = clamp((t - s['t0']) / wi)
            prev = self.state(idx - 1, 1.0)
            pimg = self._draw_state(prev, 1.0, st[idx - 1]['caption'])
            img = self._wipe(pimg, img, q)

        if self.ep.scenes[idx]['kind'] == 'verdict' and not getattr(self, 'no_card', False):
            draw_verdict(img, self.ep)
        return img

    def _wipe(self, a: Image.Image, b: Image.Image, q):
        edge = lerp(-60, W + 60, q)
        band = 190.0
        arr_a = np.asarray(a, dtype=np.float32)
        arr_b = np.asarray(b, dtype=np.float32)
        xs = np.arange(W, dtype=np.float32)[None, :]
        alpha = np.clip((edge - xs) / band, 0, 1)[..., None]
        out = arr_a * (1 - alpha) + arr_b * alpha
        # bright seam
        seam = np.abs(xs - edge) < 2.5
        if seam.any():
            rows = np.where(seam[0])[0]
            out[:, rows, :] = np.minimum(255.0, out[:, rows, :] * 0.55 + 110.0)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))

    # ------------------------------------------------------------ scene kinds
    def state(self, idx, p):
        sc = self.ep.scenes[idx]
        return getattr(self, '_s_' + sc['kind'])(sc, p, idx)

    def _base(self, sc, proj, p):
        st = State(proj=proj, cam=cam_keys(sc['cams'], p, proj), chip=sc.get('chip', ''))
        st.mute = float(sc.get('mute', self.ep.mute))
        return st

    def _simple_fills(self, st, sc, p, lift=None):
        a_c = self.ep.subjects['a']['color']
        b_c = self.ep.subjects['b']['color']
        fill_a = sc.get('fill_a', True)
        fill_b = sc.get('fill_b', True)
        if fill_b:
            st.fills.append(dict(key='b', color=b_c, alpha=sc.get('alpha_b', 0.90),
                                 offset=(0.0, 0.0), rim=2, rim_color=(255, 255, 255, 130)))
        if fill_a:
            off = lift if lift else (0.0, 0.0)
            st.fills.append(dict(key='a', color=a_c, alpha=sc.get('alpha_a', 0.94),
                                 offset=off, rim=3, rim_color=(255, 255, 255, 225)))
        for key in ('a', 'b'):
            spec = (sc.get('labels') or {}).get(key)
            if not spec or p < spec.get('at', 0.0):
                continue
            st.labels.append(dict(key=key, lon=spec['lon'], lat=spec['lat'],
                                  dx=spec.get('dx_km', 0.0), dy=spec.get('dy_km', 0.0),
                                  area=spec.get('area', False)))

    def _s_merc_open(self, sc, p, idx):
        st = self._base(sc, 'merc', p)
        self._simple_fills(st, sc, p)
        return st

    def _s_merc_hold(self, sc, p, idx):
        st = self._base(sc, 'merc', p)
        self._simple_fills(st, sc, p)
        return st

    def _s_ee_compare(self, sc, p, idx):
        st = self._base(sc, 'ee', p)
        self._simple_fills(st, sc, p)
        return st

    def _s_transplant(self, sc, p, idx):
        st = self._base(sc, 'ee', p)
        off = self.landing_offset(idx)
        q = ease_io(ramp(p, sc.get('move', (0.12, 0.62))[0], sc.get('move', (0.12, 0.62))[1]))
        # arc: lift the shape slightly mid-flight
        arc = math.sin(math.pi * q) * sc.get('arc_km', 0.0)
        cur = (off[0] * q, off[1] * q + arc)
        # the destination keeps a ghost of its flag so the eye still reads it
        # under the traveller; the traveller is fully draped with a bright rim
        st.fills.append(dict(key='b', color=self.ep.subjects['b']['color'], alpha=0.80,
                             offset=(0.0, 0.0), rim=3, rim_color=(255, 255, 255, 210)))
        st.fills.append(dict(key='a', color=self.ep.subjects['a']['color'], alpha=0.97,
                             offset=cur, rim=4, rim_color=(255, 255, 255, 240)))
        if q >= 0.995:
            st.flash = 0.25 * (1.0 - ramp(p, 0.62, 0.72))
        for key in ('a', 'b'):
            spec = (sc.get('labels') or {}).get(key)
            if not spec or p < spec.get('at', 0.0):
                continue
            st.labels.append(dict(key=key, lon=spec['lon'], lat=spec['lat'],
                                  dx=spec.get('dx_km', 0.0), dy=spec.get('dy_km', 0.0),
                                  area=spec.get('area', False), offset=cur if key == 'a' else (0.0, 0.0)))
        return st

    def _s_tiles(self, sc, p, idx):
        st = self._base(sc, 'ee', p)
        st.fills.append(dict(key='b', color=self.ep.subjects['b']['color'], alpha=0.24,
                             offset=(0.0, 0.0), rim=2, rim_color=(255, 255, 255, 120)))
        n = int(sc.get('count') or round(self.ep.ratio()))
        prog = ramp(p, 0.10, 0.86)
        st.fill_prog = prog
        st.fill_color = self.ep.subjects['a']['color']
        st.fill_flag = self.ep.subjects['a'].get('flag_img')
        k = int(round(lerp(1, n, prog))) if p > 0.04 else 0
        if k:
            st.counter = f'×{k}'
        return st

    def _s_overflow(self, sc, p, idx):
        st = self._base(sc, 'ee', p)
        off = self.landing_offset(idx)
        st.fills.append(dict(key='b', color=self.ep.subjects['b']['color'], alpha=0.34,
                             offset=(0.0, 0.0), rim=2, rim_color=(255, 255, 255, 130)))
        st.fills.append(dict(key='a', color=self.ep.subjects['a']['color'], alpha=0.26,
                             offset=off, rim=3, rim_color=(255, 255, 255, 200)))
        q = ramp(p, 0.10, 0.55)
        if q > 0:
            st.excess.append(dict(geom=self.excess_geom(idx), color=HOT, alpha=0.62 * q))
        for key in ('a', 'b'):
            spec = (sc.get('labels') or {}).get(key)
            if spec and p >= spec.get('at', 0.0):
                st.labels.append(dict(key=key, lon=spec['lon'], lat=spec['lat'],
                                      dx=spec.get('dx_km', 0.0), dy=spec.get('dy_km', 0.0),
                                      area=spec.get('area', False)))
        return st

    def _s_verdict(self, sc, p, idx):
        st = self._base(sc, 'ee', p)
        self._simple_fills(st, sc, p)
        if sc.get('keep') == 'pour':
            # the comparison stays finished under the card: B is already full of A
            st.fill_prog = 1.0
            st.fill_color = self.ep.subjects['a']['color']
            st.fill_flag = self.ep.subjects['a'].get('flag_img')
        st.dim = 0.0
        return st

    # ---------------------------------------------------------- scene caches
    def landing_offset(self, idx):
        """km offset that puts A's bbox centre on the spec's landing point."""
        sc = self.ep.scenes[idx]
        key = ('land', idx)
        if key in self.ep._scene_cache:
            return self.ep._scene_cache[key]
        from .projection import project
        shape = self.ep.shape('a', 'ee')
        tx, ty = project('ee', sc['land'][0], sc['land'][1])
        off = (float(tx) - shape.cx, float(ty) - shape.cy)
        self.ep._scene_cache[key] = off
        return off

    def tiles(self, idx):
        """Centres where copies of A are poured into B, as km offsets.

        The copies are *clipped to B* by the renderer, so the pour reads as one
        shape being emptied into the other: at the end B is full and the counter
        says how many copies it took. Overlap is fine — that is what a pour is —
        and no copy is ever scaled, so the pixel area of each is A's real area.
        """
        import math as _m
        eq = ('tiles', idx)
        if eq in self.ep._scene_cache:
            return self.ep._scene_cache[eq]
        sc = self.ep.scenes[idx]
        a = self.ep.shape('a', 'ee')
        b = self.ep.shape('b', 'ee')
        n = int(sc.get('count') or round(self.ep.ratio()))
        bw = b.bbox[2] - b.bbox[0]
        bh = b.bbox[3] - b.bbox[1]
        aw = a.bbox[2] - a.bbox[0]
        ah = a.bbox[3] - a.bbox[1]
        # cells hold a whole copy when possible; when A is wide (Greenland in
        # equal-area is 3.7:1) the copy straddles cells instead of being scaled
        cols = max(1, int(round(_m.sqrt(n * bw / max(1.0, bh)))))
        rows = int(_m.ceil(n / cols))
        cw, ch = bw / cols, bh / rows
        pts = []
        for r in range(rows):
            for c in range(cols):
                cx = b.bbox[0] + (c + 0.5) * cw
                cy = b.bbox[3] - (r + 0.5) * ch
                pts.append((cx, cy))
        # keep the copies whose centre is inside B first, then the rest
        inside = [p for p in pts if b.geom_km.contains(Point(p[0], p[1]))]
        outside = [p for p in pts if p not in inside]
        chosen = (inside + outside)[:n]
        out = [(float(cx - a.cx), float(cy - a.cy)) for cx, cy in chosen]
        self.ep._scene_cache[eq] = out
        return out

    def excess_geom(self, idx):
        key = ('excess', idx)
        if key in self.ep._scene_cache:
            return self.ep._scene_cache[key]
        off = self.landing_offset(idx)
        big = self.ep.shape('b', 'ee').geom_km
        small = self.ep.shape('a', 'ee').geom_km
        moved_big = shp_translate(big, xoff=0.0, yoff=0.0)
        # A is the smaller one in the spec; the overflow is B minus A moved onto B
        a_shape = self.ep.shape('a', 'ee')
        target = shp_translate(a_shape.geom_km, xoff=off[0], yoff=off[1])
        g = target.difference(self.ep.shape('b', 'ee').geom_km)
        self.ep._scene_cache[key] = g
        return g

    # -------------------------------------------------------------- drawing
    def _draw_state(self, state: State, p, caption='', verdict=False):
        base = self.plate(state.proj).crop(state.cam.cx, state.cam.cy, state.cam.k, (W, H))
        if state.mute > 0.01:
            base = self._mute(base, state.mute)
        base = self._polar_haze(base, state)
        img = base.convert('RGB')

        for f in state.fills:
            shape = self.ep.shape(f['key'], state.proj)
            off = f['offset']
            if off != (0.0, 0.0):
                sh = shape.mask(state.cam, offset=(off[0], off[1] - 16 * state.cam.k), blur=12)
                img.paste((0, 0, 0), (0, 0), sh.point(lambda v: int(v * 0.40)))
            m = shape.mask(state.cam, offset=off)
            subject = self.ep.subjects[f['key']]
            draped = (subject['fill_mode'] == 'flag' and subject['flag_img'] is not None
                      and f.get('mode', 'flag') == 'flag')
            if draped:
                # a chain of islets 2,000 km off the coast (the Aleutians) turns
                # into a long white smear once the flag is stretched over the
                # whole bbox; the drape covers the mass the eye reads
                m = shape.mask(state.cam, offset=off, near_km=2600)
                self._paste_flag(img, shape, state, off, subject['flag_img'],
                                 float(f.get('alpha', 0.96)), m, base)
            else:
                img.paste(Image.new('RGB', (W, H), f['color']), (0, 0),
                          m.point(lambda v: int(v * f['alpha'])))
        # coastline stroke on top of every fill: the drape needs a bright hairline
        # to stay readable, and two shapes overlapping need two different rims
        for f in state.fills:
            shape = self.ep.shape(f['key'], state.proj)
            subject = self.ep.subjects[f['key']]
            draped = subject['fill_mode'] == 'flag' and f.get('mode', 'flag') == 'flag'
            if draped:
                # a dark under-stroke keeps a white flag field from dissolving
                # into pale ice/desert under it
                img = Image.alpha_composite(img.convert('RGBA'),
                                            shape.stroke(state.cam, offset=f['offset'],
                                                         width=f.get('rim', 3) + 5,
                                                         color=(8, 12, 18, 135), near_km=2600)).convert('RGB')
            img = Image.alpha_composite(img.convert('RGBA'),
                                        shape.stroke(state.cam, offset=f['offset'],
                                                     width=f.get('rim', 2),
                                                     color=f.get('rim_color', (255, 250, 235, 95)),
                                                     near_km=2600 if draped else None)).convert('RGB')

        if state.fill_prog > 0.001:
            bshape = self.ep.shape('b', state.proj)
            bmask = bshape.mask(state.cam, blur=0.9)
            top = int(lerp(0, H, state.fill_prog))
            sweep = Image.new('L', (W, H), 0)
            ImageDraw.Draw(sweep).rectangle([0, 0, W, top], fill=255)
            if 0 < top < H:                     # soften the leading edge
                edge = Image.new('L', (W, H), 0)
                ImageDraw.Draw(edge).rectangle([0, max(0, top - 12), W, top + 12], fill=255)
                edge = edge.filter(ImageFilter.GaussianBlur(7))
                sweep = ImageChops.lighter(sweep, edge)
            m = ImageChops.multiply(bmask, sweep)
            if state.fill_flag is not None:
                self._paste_flag(img, bshape, state, (0.0, 0.0), state.fill_flag,
                                 0.90, m, base)
            else:
                img.paste(Image.new('RGB', (W, H), state.fill_color), (0, 0),
                          m.point(lambda v: int(v * 0.90)))

        for e in state.excess:
            m = self._geom_mask(e['geom'], state.cam)
            img.paste(Image.new('RGB', (W, H), e['color']), (0, 0),
                      m.point(lambda v: int(v * e['alpha'])))

        for lb in state.labels:
            self._draw_subject_label(img, state, lb)

        draw_scrims(img)
        draw_top(img, self.ep)
        if self.ep.hud.get('chip'):
            draw_chip(img, state.chip)
        if not verdict and self.ep.hud.get('scale'):
            draw_scalebar(img, state.cam)
        if state.counter:
            draw_counter(img, state.counter, self.ep.subjects['a']['label'])
        if verdict:
            pass                                  # the slim bar carries the numbers
        else:
            draw_caption(img, caption)
        if state.flash > 0.005:
            d = ImageDraw.Draw(img, 'RGBA')
            d.rectangle([0, 0, W, H], fill=(255, 255, 255, int(state.flash * 170)))
        return self._grain(img)

    def _draw_subject_label(self, img, state, lb):
        from .projection import project
        sub = self.ep.subjects[lb['key']]
        x, y = project(state.proj, lb['lon'], lb['lat'])
        off = lb.get('offset', (0.0, 0.0))
        sx = W / 2 + (x + lb['dx'] + off[0] - state.cam.cx) / state.cam.k
        sy = H / 2 - (y + lb['dy'] + off[1] - state.cam.cy) / state.cam.k
        sx = clamp(sx, 160, W - 160)
        sy = clamp(sy, SAFE_TOP + 40, SAFE_BOTTOM - 20)
        txt = sub['label']
        sub_txt = f"{sub['pub']['area']:,} km²" if lb.get('area') else ''
        draw_label(img, txt, sub_txt, (sx, sy), sub['color'], swatch=sub.get('flag_img'))

    def _polar_haze(self, img, state):
        """Fade the top of the frame into the plate's water colour above ~75°N.

        A 9:16 frame at these zooms runs past the baked plate, and where the
        bright Arctic ice met the flat pad the seam read as a white smear across
        the shot. The haze is computed from latitude, not pixels, so it lands in
        the same place whatever the camera does.
        """
        from .projection import equal_earth_inv, mercator_inv
        ys = np.arange(H, dtype=np.float64)
        y_km = state.cam.cy + (H / 2.0 - ys) * state.cam.k
        xs = np.full_like(y_km, state.cam.cx)
        f = equal_earth_inv if state.proj == 'ee' else mercator_inv
        _, lat = f(xs, y_km)
        w = np.clip((lat - 74.0) / 14.0, 0, 1) ** 1.5 * 0.88
        if float(w.max()) < 0.02:
            return img
        arr = np.asarray(img, dtype=np.float32)
        bg = np.asarray((9, 24, 44), np.float32)
        arr = arr * (1 - w[:, None, None]) + bg * w[:, None, None]
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

    def _mute(self, img, amount):
        """Push the base plate toward a neutral studio map.

        A flag drape and two overlapping fills only read clean when the ground
        under them is quiet; the reference channels all mute the imagery for the
        comparison beats and let the subject carry the only saturated colour.
        """
        a = clamp(amount)
        out = ImageEnhance.Color(img).enhance(1.0 - 0.82 * a)
        out = ImageEnhance.Brightness(out).enhance(1.0 + 0.06 * a)
        out = ImageEnhance.Contrast(out).enhance(1.0 + 0.04 * a)
        return out

    def _paste_flag(self, img, shape, state, off, flag, alpha, mask, base):
        """Stretch the flag across the country's bbox and clip it to the outline.

        Same grammar as `v2core.border.paint_flag_fill` and the @histriphy
        ranking map: the flag is the fill, its own colours carry the identity,
        the territory outline is the only cut. A light multiply against the
        plate's luminance keeps the terrain shading so the drape sits on the
        map instead of floating over it like a sticker.
        """
        if alpha <= 0.02:
            return
        x0, y0, x1, y1 = shape.screen_box(state.cam, off)
        x0, y0 = int(math.floor(x0)), int(math.floor(y0))
        x1, y1 = int(math.ceil(x1)), int(math.ceil(y1))
        bx0, by0 = max(0, x0), max(0, y0)
        bx1, by1 = min(W, x1), min(H, y1)
        w, h = bx1 - bx0, by1 - by0
        if w < 8 or h < 8:
            return
        tile = flag.resize((max(1, x1 - x0), max(1, y1 - y0)), Image.LANCZOS)
        tile = tile.crop((bx0 - x0, by0 - y0, bx0 - x0 + w, by0 - y0 + h))
        # terrain shading from the plate under the shape, held to a gentle range
        lum = ImageOps.grayscale(base.crop((bx0, by0, bx1, by1)))
        lum = ImageOps.autocontrast(lum, cutoff=3)
        shade = lum.point(lambda v: int(255 * (0.72 + 0.26 * (v / 255.0))))
        tile = ImageChops.multiply(tile, Image.merge('RGB', (shade, shade, shade)))
        a = mask.crop((bx0, by0, bx1, by1)).point(lambda v: int(v * alpha))
        img.paste(tile, (bx0, by0), a)
        # Inner edge: a 2 px dark ring just inside the outline. A white flag field
        # over white ice has no other way to show where the country ends.
        ring = ImageChops.subtract(mask, mask.filter(ImageFilter.MinFilter(5)))
        img.paste((10, 14, 20), (0, 0), ring.point(lambda v: int(v * 0.80)))

    def _geom_mask(self, geom, cam):
        m = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(m)
        geoms = geom.geoms if hasattr(geom, 'geoms') else [geom]
        for g in geoms:
            if g.geom_type != 'Polygon':
                continue
            for ring, fill in [(g.exterior, 255)] + [(h, 0) for h in g.interiors]:
                c = np.asarray(ring.coords, float)
                sx, sy = cam.screen(c)
                d.polygon(list(zip(sx.tolist(), sy.tolist())), fill=fill)
        return m.filter(ImageFilter.GaussianBlur(1.0))

    def _grain(self, img):
        img = Image.blend(img.convert('RGB'), self.grain, 0.055)
        return Image.alpha_composite(img.convert('RGBA'), self.vignette).convert('RGB')


# ------------------------------------------------------------------ stills QC
def contact_sheet(paths, cols, thumb_w, out_path, label_every=1, stamps=None):
    from PIL import Image as I
    ims = [I.open(p).convert('RGB') for p in paths]
    tw = thumb_w
    th = int(tw * H / W)
    rows = math.ceil(len(ims) / cols)
    sheet = I.new('RGB', (cols * tw, rows * (th + 22)), (12, 12, 14))
    d = ImageDraw.Draw(sheet)
    f = FONTS.get(FONT_SEMI, 15)
    for i, im in enumerate(ims):
        r, c = divmod(i, cols)
        sheet.paste(im.resize((tw, th), I.BILINEAR), (c * tw, r * (th + 22)))
        if stamps and i < len(stamps):
            d.text((c * tw + 4, r * (th + 22) + th + 3), stamps[i], font=f, fill=(230, 230, 230))
    sheet.save(out_path, quality=92)


# ---------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description='Render a True Size Comparison episode.')
    ap.add_argument('--episode', required=True)
    ap.add_argument('--style', default='v3', choices=['v3', 'v5'],
                    help='v3 = the beat grammar below; v5 = the overlay cut (v5motion)')
    ap.add_argument('--stills', default='', help='comma list of seconds → PNGs + sheet')
    ap.add_argument('--dry-run', action='store_true', help='no mp4, only timeline + stills')
    ap.add_argument('--no-audio', action='store_true')
    ap.add_argument('--fps', type=int, default=0)
    args = ap.parse_args(argv)

    if args.style == 'v5':
        # The v5 overlay cut is its own renderer (v5motion) with the same scene
        # pipeline contract — prepare(lines) / total() / frame_at(t) — but it
        # needs no Mercator plate, so it is delegated here and nowhere else.
        from . import v5motion
        extra = ['--stills', args.stills] if args.stills else []
        if args.fps:
            extra += ['--fps', str(args.fps)]
        return v5motion.main(['--episode', v5motion.cut_id_for(args.episode)] + extra)

    # Bake the base plates first, in their own process: building the equal-area
    # plate while a renderer already holds the Mercator plate is what pushes this
    # box over its 4 GB.
    from . import basemap as _bm
    if not (_bm.CACHE / 'merc_ne2_graded.jpg').is_file() or \
            not (_bm.CACHE / f'ee_ne2_{_bm.EE_WIDTH}.jpg').is_file():
        subprocess.run([sys.executable, '-m', 'ggt_template.truesize.basemap'], check=True)

    ep = load_episode(args.episode)
    out = OUT / ep.id
    out.mkdir(parents=True, exist_ok=True)

    lines_meta = None
    mix_path = None
    if not args.no_audio:
        from . import audio
        lines_meta = audio.synth(ep, out)

    r = Renderer(ep)
    tl = r.prepare(lines_meta)
    total = r.total()
    if not args.no_audio:
        from . import audio
        mix_path = audio.build_mix(ep, tl, lines_meta, out)
    fps = args.fps or ep.fps
    (out / 'timeline.json').write_text(json.dumps(
        {'episode': ep.id, 'fps': fps, 'total': round(total, 3),
         'ratio': round(ep.ratio(), 3),
         'scenes': [dict(idx=s['idx'], kind=ep.scenes[s['idx']]['kind'],
                         t0=round(s['t0'], 3), t1=round(s['t1'], 3),
                         caption=s['caption']) for s in tl],
         'subjects': {k: {'name': v['name'], 'label': v['label'],
                          'area': v['pub']['area'], 'src': v['pub']['src']}
                      for k, v in ep.subjects.items()}},
        indent=1, ensure_ascii=False))
    print(f'[{ep.id}] {len(tl)} scenes, {total:.2f}s, ratio {ep.ratio():.2f}')

    if args.stills:
        times = [float(x) for x in args.stills.split(',') if x.strip()]
        paths = []
        for t in times:
            t = min(max(0.02, t), total - 0.02)
            img = r.frame_at(t)
            p = out / f'still_{t:05.2f}.png'
            img.save(p)
            paths.append(p)
        if len(paths) > 1:
            contact_sheet(paths, min(4, len(paths)), 270, out / 'still_sheet.jpg',
                          stamps=[f'{t:.2f}s' for t in times])
        print('stills:', [str(p) for p in paths])
        if args.dry_run:
            return 0

    if args.dry_run:
        return 0

    mp4 = out / f'{ep.id}.mp4'
    n = int(round(total * fps))
    cmd = [os.environ.get('FFMPEG', 'ffmpeg'), '-y', '-v', 'error',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-']
    if mix_path and Path(mix_path).is_file():
        cmd += ['-i', str(mix_path)]
    cmd += ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
            '-threads', '1', '-x264-params', 'rc-lookahead=10:ref=1:bframes=2',
            '-movflags', '+faststart']
    if mix_path and Path(mix_path).is_file():
        cmd += ['-c:a', 'aac', '-b:a', '192k', '-shortest']
    cmd += [str(mp4)]
    errlog = out / 'ffmpeg.log'
    with open(errlog, 'wb') as err:
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err)
        try:
            for i in range(n):
                img = r.frame_at(i / fps)
                proc.stdin.write(img.tobytes())
                if i % 60 == 0:
                    print(f'  frame {i}/{n}', flush=True)
            proc.stdin.close()
        except BrokenPipeError:
            print('  ffmpeg closed the pipe early', flush=True)
        rc = proc.wait()
    print('mp4', mp4, 'rc', rc)
    return rc


if __name__ == '__main__':
    sys.exit(main())
