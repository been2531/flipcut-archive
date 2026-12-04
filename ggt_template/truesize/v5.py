"""True Size **v5** — the overlay frame.

v4 put the two countries side by side in their own places and coloured them.
That is a comparison, not the thing this format is famous for.  v5 does what the
top channels do: it takes the smaller country, keeps it at the *same* Equal Earth
scale as the larger one, and physically carries it onto the larger country, so
the size gap is read off one silhouette instead of two.

Four rules, taken from the measured reference sheet
(`downloads/truesize_vertical_refs_sheet.png`, six channels, 6 – 22 M views):

1. **Overlay at true area.**  Both shapes are projected with one camera, so one
   screen pixel is the same km² for both.  The small country is only *moved*
   (offset in km), never scaled — Greenland covers ~1/14 of Africa's area on
   screen because it does on the ground.
2. **No ratio sticker, no km rule.**  The `14.0×` / `REAL AREA RATIO` block and
   the vertical `2,000 km` dotted measure are gone.  The number lives in the
   caption sentence, where the references keep it.
3. **Full-bleed map, minimum text.**  No kicker, no title row, no amber rule, no
   area table, not even a source line.  The map runs to every edge; the frame
   carries two clean labels (letterspaced caps, soft halo, no boxes) and one
   white caption line.
4. **House tone.**  BrandMap's deep navy/teal sea and desaturated land stay; the
   ground country is a quiet cyan wash with a crisp rim, the country carried onto
   it is solid amber with a white rim — the only saturated thing on screen.

Usage
-----
    python3 -m ggt_template.truesize.v5 --cut v5_ep01 --out /workspace/downloads/x.png
    python3 -m ggt_template.truesize.v5 --all --dest /workspace/downloads
    python3 -m ggt_template.truesize.v5 --sheets --dest /workspace/downloads
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageOps

from .basemap import Plate
from .geodata import composite, published
from .render import (FONT_BLACK, FONT_BOLD, FONT_MED, FONT_SEMI, FONTS, H, W,
                     Cam, Shape, clamp)

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
SPEC = HERE / 'specs' / 'v5_compositions.json'

AMBER = (255, 201, 78)          # #FFC94E — the country carried onto the other
WHITE = (255, 255, 255)
CYAN_RIM = (214, 246, 254)
CYAN_LO, CYAN_HI = (18, 80, 100), (120, 214, 228)
INK = (8, 12, 18)
GRAIN_SEED = 7

LABEL_SIZE, LABEL_TRACK = 26, 7
CAPTION_Y, CAPTION_SIZE = 1742, 39


# ------------------------------------------------------------------ text utils
def tracked(d, text, font, xy, fill, tracking=0):
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + tracking


def tracked_width(d, text, font, tracking=0):
    return sum(d.textlength(ch, font=font) for ch in text) + tracking * max(0, len(text) - 1)


def width_of(text, font, tracking=0):
    d = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    return tracked_width(d, text, font, tracking)


# ------------------------------------------------------------------ plate look
def grade_v5(img: Image.Image) -> Image.Image:
    """BrandMap house tone: quiet, cool navy water; land legible but never loud."""
    out = ImageEnhance.Color(img).enhance(0.47)
    out = ImageEnhance.Brightness(out).enhance(0.66)
    out = ImageEnhance.Contrast(out).enhance(1.10)
    arr = np.asarray(out, np.float32)
    lum = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
    # NE2's land comes in warm cream; the house land is a quiet green-grey.
    lw = np.clip((lum - 48.0) / 60.0, 0, 1)[..., None]
    arr = arr * (1.0 - lw) + arr * np.asarray((0.82, 1.00, 0.90), np.float32) * lw
    w = (np.clip((62.0 - lum) / 62.0, 0, 1) ** 1.2 * 0.66)[..., None]
    tint = np.asarray((7, 28, 44), np.float32)
    arr = arr * (1.0 - w) + tint * w
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=1.4, percent=44, threshold=2))


def polar_fade(img: Image.Image, cam: Cam, lat0=74.0, lat1=88.0, depth=0.88) -> Image.Image:
    """Carry the very top of a frame into polar night — only where it is needed.

    The baked plate thins out above ~78°N; fading lower than that turns real
    Scandinavia into a dark band, which is what the first v5 draft did.
    """
    from .projection import equal_earth_inv
    ys = np.arange(H, dtype=np.float64)
    y_km = cam.cy + (H / 2.0 - ys) * cam.k
    _, lat = equal_earth_inv(np.full_like(y_km, cam.cx), y_km)
    if float(lat.max()) < lat0 + 2:
        return img
    w = (np.clip((lat - lat0) / (lat1 - lat0), 0, 1) ** 1.2) * depth
    arr = np.asarray(img, dtype=np.float32)
    bg = np.asarray((8, 22, 36), np.float32)
    arr = arr * (1 - w[:, None, None]) + bg * w[:, None, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# ------------------------------------------------------------------ geometry
def ring_area(arr):
    x, y = arr[:, 0], arr[:, 1]
    return abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2.0


def clean_rings(shape: Shape, min_area_km2=5000.0, min_fill=0.07, slender_km=260.0,
                ring_tol_km=0.0):
    """Drop specks, far duplicates and the sliver polygons 10m coastlines leave.

    Three things get in the way at 1:1:
    * `Shape` repeats every ring at ±34,488 km (its dateline guard fires on any
      country wider than 300 *km*, not 300°, so all of them are tripled);
    * islands the frame never needs, drawn one by one as gravel;
    * long empty polygons — Alaska's Aleutian chain arrives as one thin tail and
      stroked it drew a whisker across the Pacific (v4 shipped that).
    """
    b = shape.core_bbox
    ccx, ccy = (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0
    keep = []
    for kind, arr in shape.rings:
        if len(arr) < 3:
            continue
        rx = (float(arr[:, 0].min()) + float(arr[:, 0].max())) / 2.0
        ry = (float(arr[:, 1].min()) + float(arr[:, 1].max())) / 2.0
        if abs(rx - ccx) > 18000 or abs(ry - ccy) > 9000:
            continue                      # the ±34,488 km copy of this ring
        a = ring_area(arr)
        if kind != 'ext':
            # Interior rings at frame scale are lakes: dark specks that read as
            # dirt on the country's wash. Fill them (nothing this format shows
            # is a lake).
            continue
        w = float(arr[:, 0].max() - arr[:, 0].min())
        h = float(arr[:, 1].max() - arr[:, 1].min())
        if a < min_area_km2:
            continue
        if w * h > 0 and a / (w * h) < min_fill and max(w, h) > slender_km:
            continue
        keep.append((kind, arr))
    if ring_tol_km > 0:
        # Douglas–Peucker in *projected* km: the 10m north coast is a comb of
        # 600 km fjords that Equal Earth's polar compression flattens into
        # needles, and no lon/lat tolerance removes them.
        from shapely.geometry import LineString
        keep = [(k, np.asarray(LineString(a).simplify(ring_tol_km, preserve_topology=False).coords))
                for k, a in keep]
    shape.rings = keep
    return shape


def build_side(spec: dict) -> Shape:
    """One country of the pair: optional lon/lat clip + generalisation, then ring cleaning."""
    from .geodata import clip_box
    g = composite(spec['name'])
    clip = spec.get('clip')
    if clip:
        g = clip_box(g, *[float(v) for v in clip])
    tol = float(spec.get('simplify_deg', 0.0))
    if tol > 0:
        # A still is not a survey: at 1:1 the 10m coastline turns every fjord
        # into a comb of white fingers. Generalise to what the frame can show.
        g = g.simplify(tol, preserve_topology=True)
    d = float(spec.get('smooth_km', 0.0))
    if d > 0:
        # Opening/closing in geometry space (degrees in, km out): rounds the
        # outline and deletes the hairline zig-zags the 10m north coast leaves
        # (Greenland's top edge is a 600 km stair-step, which drew as a needle).
        dg = d / 111.0
        g = g.buffer(-dg, join_style=1).buffer(dg, join_style=1)
    s = clean_rings(Shape(g, 'ee'), min_area_km2=float(spec.get('min_ring_km2', 5000)),
                    ring_tol_km=float(spec.get('ring_tol_km', 0.0)))
    c = s.geom_km.centroid
    s.centroid_km = (float(c.x), float(c.y))
    return s


@dataclass
class Cut:
    raw: dict
    base: Shape = None
    over: Shape = None
    offset: tuple = (0.0, 0.0)
    area_base: float = 0.0
    area_over: float = 0.0

    def __post_init__(self):
        r = self.raw
        self.base = build_side(r['base'])
        self.over = build_side(r['over'])
        self.area_base = published(r['base']['name'])['area']
        self.area_over = published(r['over']['name'])['area']
        # Anchor on the area centroid, not the bbox centre: Alaska's bbox centre
        # sits south-east of its mass (the panhandle), which dropped the overlay
        # into the Gulf of Mexico instead of onto the Lower 48.
        bc = self.base.centroid_km
        target = (bc[0] + float(r['over_anchor'].get('dx_km', 0.0)),
                  bc[1] + float(r['over_anchor'].get('dy_km', 0.0)))
        oc = self.over.centroid_km
        self.offset = (target[0] - oc[0], target[1] - oc[1])

    @property
    def id(self):
        return self.raw['id']

    @property
    def base_label(self):
        return self.raw['base']['label']

    @property
    def over_label(self):
        return self.raw['over']['label']

    def ratio(self):
        return max(self.area_base, self.area_over) / min(self.area_base, self.area_over)

    def cam(self) -> Cam:
        c = self.raw['cam']
        b = self.base.view_bbox
        return Cam((b[0] + b[2]) / 2.0 + float(c.get('dx_km', 0.0)),
                   (b[1] + b[3]) / 2.0 + float(c.get('dy_km', 0.0)),
                   float(c['k']))

    def screen(self, x_km, y_km, cam):
        return W / 2.0 + (x_km - cam.cx) / cam.k, H / 2.0 - (y_km - cam.cy) / cam.k

    def cover(self, cam):
        b = self.base.view_bbox
        return (b[3] - b[1]) / (H * cam.k), (b[2] - b[0]) / (W * cam.k)


def load_cuts() -> dict:
    doc = json.loads(SPEC.read_text(encoding='utf-8'))
    return {c['id']: Cut(c) for c in doc['cuts']}


# ------------------------------------------------------------------ masks
def shape_mask(shape, cam, offset=(0, 0), near_km=None, smooth_px=0.0, blur=0.8,
               level=104, close_px=0, open_px=0):
    """Silhouette for a country, rounded off for the scale it is drawn at.

    The 10m coastline is fjord-dense; drawn at 1:1 and stroked it turned into
    white gravel (the first v5 draft).  A blur + level pass gives the smooth,
    vector-like edge the references have; an optional closing pass seals the
    hairline fjords that read as a comb at frame scale.
    """
    if not smooth_px:
        smooth_px = float(np.clip(0.34 * cam.k, 2.0, 4.2))
    m = shape.mask(cam, offset=offset, blur=0, near_km=near_km)
    m = m.filter(ImageFilter.GaussianBlur(smooth_px)).point(lambda v: 255 if v > level else 0)
    if open_px >= 1:
        # Opening first drops the needles (a 350 km fjord is a 2 px whisker at
        # frame scale, and it reads as a scratch); closing then seals the bays.
        r = int(open_px)
        m = m.filter(ImageFilter.MinFilter(2 * r + 1)).filter(ImageFilter.MaxFilter(2 * r + 1))
    if close_px >= 1:
        r = int(close_px)
        m = m.filter(ImageFilter.MaxFilter(2 * r + 1)).filter(ImageFilter.MinFilter(2 * r + 1))
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    return m


def ring_band(m, width=3, blur=0.9):
    """A uniform band straddling the silhouette edge — a drawn coastline, not a
    stroked polyline.  Stroking every simplified ring turned fjords and islets
    into white gravel in the first draft; the band is smooth at any zoom."""
    d = max(1, width // 2)
    e = max(0, width - d)
    outer = m.filter(ImageFilter.MaxFilter(2 * d + 1)).filter(ImageFilter.GaussianBlur(1.1))
    inner = (m.filter(ImageFilter.MinFilter(2 * e + 1)).filter(ImageFilter.GaussianBlur(1.1))
             if e else m)
    return ImageChops.subtract(outer, inner).filter(ImageFilter.GaussianBlur(blur))


# ------------------------------------------------------------------ fills
def tint_shape(img, base, shape, m, color_lo, color_hi, alpha):
    lum = ImageOps.autocontrast(ImageOps.grayscale(base), cutoff=2)
    t = (0.46 + 0.54 * np.asarray(lum, np.float32)[..., None] / 255.0)
    lo, hi = np.asarray(color_lo, np.float32), np.asarray(color_hi, np.float32)
    tile = Image.fromarray(np.clip(lo * (1 - t) + hi * t, 0, 255).astype(np.uint8))
    img.paste(tile, (0, 0), m.point(lambda v: int(v * alpha)))


def amber_shape(img, base, m, alpha=0.97):
    """Solid amber that keeps the relief under it, so it reads as a country
    printed on the map rather than a cut-out pasted over it."""
    lum = ImageOps.autocontrast(ImageOps.grayscale(base), cutoff=2)
    shade = lum.point(lambda v: int(255 * (0.94 + 0.06 * (v / 255.0))))
    tile = ImageChops.multiply(Image.new('RGB', (W, H), AMBER),
                               Image.merge('RGB', (shade, shade, shade)))
    img.paste(tile, (0, 0), m.point(lambda v: int(v * alpha)))


def contact_shadow(img, m, drop_px=7, blur=18, alpha=0.40):
    sh = m.filter(ImageFilter.GaussianBlur(blur))
    a = np.asarray(sh, np.float32)
    a = np.clip(np.roll(a, drop_px, axis=0) * alpha, 0, 255).astype(np.uint8)
    img.paste(Image.new('RGB', (W, H), (2, 5, 9)), (0, 0), Image.fromarray(a))


def apply_rim(img, m, color, width=3):
    band = ring_band(m, width=width)
    dark = band.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: int(v * 0.55))
    img.paste(Image.new('RGB', (W, H), (4, 8, 13)), (0, 0), dark)
    img.paste(Image.new('RGB', (W, H), tuple(color)), (0, 0), band.point(lambda v: int(v * 0.96)))
    return img


def context_dim(img, masks, strength=0.20):
    """Let the pair outweigh the world around it without a spotlight."""
    union = masks[0]
    for m in masks[1:]:
        union = ImageChops.lighter(union, m)
    a = ImageOps.invert(union).point(lambda v: int(v * strength * 255 / 255.0))
    img.paste(Image.new('RGB', (W, H), (4, 10, 18)), (0, 0), a)


# ------------------------------------------------------------------ labels
def halo_text(img, runs, xy, size=LABEL_SIZE, tracking=LABEL_TRACK, weight=FONT_SEMI,
              anchor='mm', shadow_alpha=0.78, shadow_blur=3.4, shadow_dy=2):
    """Letterspaced caps in one or more colour runs, over a tight studio shadow.

    The references label their countries with plain type; boxes, pills and glows
    are what make a frame read as a template instead of a still.  The shadow is
    short and soft — just enough to hold the type on bright land.
    """
    f = FONTS.get(weight, size)
    x, y = xy
    total = sum(width_of(t, f, tracking) for t, _ in runs)
    if anchor[0] == 'm':
        x -= total / 2.0
    elif anchor[0] == 'r':
        x -= total
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ys = y - size * 0.66 if anchor[1] == 'm' else y
    cx = x
    for text, col in runs:
        tracked(d, text, f, (cx, ys), tuple(col) + (255,), tracking=tracking)
        cx += width_of(text, f, tracking) + tracking
    a = layer.split()[3].filter(ImageFilter.GaussianBlur(shadow_blur)).point(
        lambda v: int(v * shadow_alpha))
    shadow = Image.new('RGBA', (W, H), (4, 8, 13, 255))
    shadow.putalpha(a)
    if shadow_dy:
        shadow = ImageChops.offset(shadow, 0, shadow_dy)
    out = Image.alpha_composite(img.convert('RGBA'), shadow)
    return Image.alpha_composite(out, layer).convert('RGB')


def draw_leader(img, xy, to_xy):
    d = ImageDraw.Draw(img, 'RGBA')
    (x0, y0), (x1, y1) = xy, to_xy
    d.line([x0, y0, x1, y1], fill=(3, 7, 12, 130), width=4)
    d.line([x0, y0, x1, y1], fill=(255, 255, 255, 175), width=2)
    d.ellipse([x1 - 4, y1 - 4, x1 + 4, y1 + 4], fill=(255, 255, 255, 240))
    d.ellipse([x1 - 1.8, y1 - 1.8, x1 + 1.8, y1 + 1.8], fill=(3, 7, 12, 210))


def auto_spot(mask, avoid=None, y_min=300, y_max=1500, avoid_level=40):
    """The deepest point inside a country, clear of the country sitting on it.

    Hand-placed labels drift onto the wrong silhouette the moment a camera or an
    anchor moves.  This puts the label where the type has the most room, which
    is also where the eye expects it: the middle of the mass, not its edge.
    """
    from scipy import ndimage
    zone = np.asarray(mask) > 128
    if avoid is not None:
        zone &= ~(np.asarray(avoid) > avoid_level)
    zone[:y_min] = False
    zone[y_max:] = False
    if not zone.any():
        return None
    d = ndimage.distance_transform_edt(zone)
    y, x = np.unravel_index(int(np.argmax(d)), d.shape)
    return int(x), int(y), float(d[y, x])


def label_fit(mask, text_w, text_h, pad=20, y_min=300, y_max=1500, avoid=None,
              need=0.93):
    """Deepest point inside a country that also holds the whole label.

    `auto_spot` only asks for a deep point, which is why GREENLAND's label ended
    up against the amber's left edge: the type was wider than the room the
    measure checked.  Here the label's own box is tested against the silhouette
    (box sums over an integral image), so every placement keeps an inner margin.
    """
    from scipy import ndimage
    zone = np.asarray(mask) > 128
    if avoid is not None:
        zone = zone & ~(np.asarray(avoid) > 40)
    if not zone.any():
        return None
    edt = ndimage.distance_transform_edt(zone)
    h = max(8, int(text_h + 2 * pad))
    w = max(8, int(text_w + 2 * pad))
    if h >= H or w >= W:
        return None
    ii = np.zeros((H + 1, W + 1), np.float32)
    ii[1:, 1:] = np.cumsum(np.cumsum(zone.astype(np.float32), axis=0), axis=1)
    ys = np.arange(H - h + 1)
    xs = np.arange(W - w + 1)
    box = (ii[np.ix_(ys + h, xs + w)] - ii[np.ix_(ys, xs + w)]
           - ii[np.ix_(ys + h, xs)] + ii[np.ix_(ys, xs)]) / float(w * h)
    ok = box >= need
    ok[:max(0, y_min - h // 2)] = False
    ok[max(0, y_max - h // 2):] = False
    if not ok.any():
        return None
    score = np.where(ok, edt[h // 2:h // 2 + ok.shape[0], w // 2:w // 2 + ok.shape[1]], -1.0)
    j, i = np.unravel_index(int(np.argmax(score)), score.shape)
    return float(i + w / 2.0), float(j + h / 2.0)


def draw_labels(img, cut, cam, m_base=None, m_over=None):
    r = cut.raw
    for key, shape in (('over', cut.over), ('base', cut.base)):
        spec = (r.get('labels') or {}).get(key)
        if not spec:
            continue
        text = r[key]['label']
        f = FONTS.get(FONT_SEMI, int(spec.get('size', LABEL_SIZE)))
        half_w = width_of(text, f, float(spec.get('track', LABEL_TRACK))) / 2.0
        if spec.get('auto'):
            own = m_over if key == 'over' else m_base
            other = m_base if key == 'over' else m_over
            avoid_other = bool(spec.get('avoid_other', key == 'base'))
            ymin, ymax = int(spec.get('y_min', 300)), int(spec.get('y_max', 1500))
            # the label has to fit with a real inner margin, not just sit on a
            # deep pixel: `auto_spot` alone put GREENLAND on the amber's edge
            spot = label_fit(own, width_of(text, f, float(spec.get('track', LABEL_TRACK))) + 26,
                             int(spec.get('size', LABEL_SIZE)) * 1.02, pad=10,
                             y_min=ymin, y_max=ymax,
                             avoid=other if avoid_other else None)
            if spot is None:
                spot = auto_spot(own, avoid=other if avoid_other else None,
                                 y_min=ymin, y_max=ymax)
            if spot is None:
                continue
            x, y = float(spot[0]), float(spot[1])
            x += float(spec.get('dx_px', 0))
            y += float(spec.get('dy_px', 0))
        else:
            o = cut.offset if key == 'over' else (0.0, 0.0)
            b = shape.core_bbox
            cx_km = (b[0] + b[2]) / 2.0 + o[0] + float(spec.get('dx_km', 0.0))
            cy_km = (b[1] + b[3]) / 2.0 + o[1] + float(spec.get('dy_km', 0.0))
            x, y = cut.screen(cx_km, cy_km, cam)
        x = float(np.clip(x, 74 + half_w, W - 74 - half_w))
        y = float(np.clip(y, 240, 1560))
        col = {'ink': INK, 'white': WHITE, 'amber': AMBER}.get(spec.get('color', 'white'), WHITE)
        img = halo_text(img, [(text, col)], (x, y), size=int(spec.get('size', LABEL_SIZE)),
                        tracking=float(spec.get('track', LABEL_TRACK)),
                        anchor=spec.get('anchor', 'mm'))
        lead = float(spec.get('leader_km', 0.0))
        if abs(lead) > 0:
            y_ref = y + (LABEL_SIZE * 0.62 if lead > 0 else -LABEL_SIZE * 0.62)
            draw_leader(img, (x, y_ref), (x, y_ref + lead / cam.k))
    return img


# ------------------------------------------------------------------ caption
def bottom_scrim(img, top=1300, strength=170):
    d = ImageDraw.Draw(img, 'RGBA')
    for i in range(H - top):
        a = int(strength * (i / (H - top)) ** 1.8)
        d.line([0, top + i, W, top + i], fill=(3, 6, 10, a))


def draw_caption(img, cut):
    text = cut.raw.get('caption', '')
    hi = cut.raw.get('caption_hi', '')
    if hi and hi in text:
        head, tail = text.split(hi, 1)
        runs = []
        if head:
            runs.append((head, WHITE))
        runs.append((hi, AMBER))
        if tail:
            runs.append((tail, WHITE))
    else:
        runs = [(text, WHITE)]
    return halo_text(img, runs, (W / 2, CAPTION_Y), size=CAPTION_SIZE, tracking=0.4,
                     weight=FONT_SEMI, anchor='mm', shadow_alpha=0.85, shadow_blur=4.5)


# ------------------------------------------------------------------ grain
def grain_and_vignette(img):
    rng = np.random.default_rng(GRAIN_SEED)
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
    # Sample at half the pixel size and downsample here: `Plate.crop(supersample=)`
    # doubles the ground window as well as the output, which slides the imagery
    # under the shapes by a frame's worth of km.
    base = plate.crop(cam.cx, cam.cy, cam.k / 2.0, (2 * W, 2 * H))
    base = grade_v5(base.resize((W, H), Image.LANCZOS))
    base = polar_fade(base, cam)
    img = base.convert('RGB')

    m_base = shape_mask(cut.base, cam, close_px=2)
    m_over = shape_mask(cut.over, cam, offset=cut.offset, open_px=2, close_px=4)

    tint_shape(img, base, cut.base, m_base, CYAN_LO, CYAN_HI,
               float(cut.raw.get('ground_tint', 0.6)))
    img = apply_rim(img, m_base, CYAN_RIM, width=2)

    contact_shadow(img, m_over)
    amber_shape(img, base, m_over)
    img = apply_rim(img, m_over, WHITE, width=2)

    context_dim(img, [m_base, m_over], float(cut.raw.get('dim', 0.26)))

    img = draw_labels(img, cut, cam, m_base=m_base, m_over=m_over)
    bottom_scrim(img)
    img = draw_caption(img, cut)
    return grain_and_vignette(img)


# ------------------------------------------------------------------ sheets
def _panel(img, w):
    th = int(w * H / W)
    return img.resize((w, th), Image.LANCZOS), th


def sheet(cuts, frames, dest: Path, title, sub):
    pad, tw = 26, 470
    th = int(tw * H / W)
    head, foot = 108, 214
    cols = 3
    sheet_w = cols * tw + (cols + 1) * pad
    sheet_h = head + th + 96 + foot
    sh = Image.new('RGB', (sheet_w, sheet_h), (10, 11, 13))
    d = ImageDraw.Draw(sh)
    d.text((pad, 30), title, font=FONTS.get(FONT_BLACK, 34), fill=WHITE)
    d.text((pad, 74), sub, font=FONTS.get(FONT_MED, 20), fill=(190, 194, 200))
    for i, (cut, fr) in enumerate(zip(cuts, frames)):
        x = pad + i * (tw + pad)
        im, _ = _panel(fr, tw)
        sh.paste(im, (x, head))
        d.rectangle([x, head, x + tw - 1, head + th - 1], outline=(52, 56, 62))
        cw, ch = cut.cover(cut.cam())
        f_cap = FONTS.get(FONT_BOLD, 17)
        cap = f'{cut.id[3:]}  {cut.raw["caption"]}'
        while d.textlength(cap, font=f_cap) > tw - 6 and f_cap.size > 13:
            f_cap = FONTS.get(FONT_BOLD, f_cap.size - 1)
        d.text((x + 2, head + th + 10), cap, font=f_cap, fill=(235, 235, 238))
        d.text((x + 2, head + th + 40),
               f'{cut.base_label} fills {ch * 100:.0f} % W · {cw * 100:.0f} % H · 1080×1920',
               font=FONTS.get(FONT_MED, 15), fill=(140, 145, 152))
    y = head + th + 96
    rules = [
        ('1  overlay', 'one Equal Earth scale for both shapes — the small country is moved, never resized'),
        ('2  no sticker', 'no 14.0× block, no REAL AREA RATIO, no vertical km dotted measure'),
        ('3  full bleed', 'no header / rule / area table / source; two labels + one caption line'),
        ('4  house tone', 'navy sea, desaturated land · cyan ground rim, amber + white rim on top'),
    ]
    for i, (k, v) in enumerate(rules):
        yy = y + i * 46
        d.text((pad, yy), k, font=FONTS.get(FONT_BOLD, 18), fill=AMBER)
        d.text((pad + 210, yy), v, font=FONTS.get(FONT_MED, 18), fill=(205, 208, 214))
    sh.save(dest, quality=94)
    return dest


def compare(cuts, v5_frames, dest: Path):
    pad, tw = 26, 470
    th = int(tw * H / W)
    head = 108
    row_h = th + 104
    sheet_w = 2 * tw + 3 * pad
    sheet_h = head + len(cuts) * row_h + 26
    sh = Image.new('RGB', (sheet_w, sheet_h), (10, 11, 13))
    d = ImageDraw.Draw(sh)
    d.text((pad, 28), 'TRUE SIZE — v4 vs v5 (direct overlay)', font=FONTS.get(FONT_BLACK, 34), fill=WHITE)
    d.text((pad, 72), 'same beats, same geography — v5 carries the smaller country onto the larger one',
           font=FONTS.get(FONT_MED, 19), fill=(190, 194, 200))
    notes = {'v4': 'in place · 14.0× sticker · km rule · header',
             'v5': 'direct overlay · no sticker · full bleed · 2 labels'}
    for i, (cut, fr5) in enumerate(zip(cuts, v5_frames)):
        y = head + i * row_h
        fr4 = render_v4_from(cut)
        for j, (fr, tag, col) in enumerate(((fr4, 'v4', (150, 150, 156)), (fr5, 'v5', AMBER))):
            x = pad + j * (tw + pad)
            im, _ = _panel(fr, tw)
            sh.paste(im, (x, y))
            d.rectangle([x, y, x + tw - 1, y + th - 1], outline=(52, 56, 62))
            bw = 56 if tag == 'v4' else 60
            d.rounded_rectangle([x + tw - bw - 12, y + 12, x + tw - 12, y + 44],
                                radius=6, fill=(0, 0, 0, 205))
            d.text((x + tw - bw + 7, y + 17), tag, font=FONTS.get(FONT_BOLD, 19), fill=col)
            d.text((x, y + th + 12), notes[tag], font=FONTS.get(FONT_MED, 16), fill=(140, 145, 152))
            d.text((x, y + th + 38), f'{cut.raw["episode"][:4].upper()}  {cut.raw["caption"]}',
                   font=FONTS.get(FONT_BOLD, 16), fill=(225, 226, 230))
    sh.save(dest, quality=94)
    return dest


def render_v4_from(cut):
    from .v4 import render_cut as render_v4, load_cuts as load_v4
    v4cuts, _grade = load_v4()
    for c in v4cuts.values():
        if c.raw['episode'] == cut.raw['episode']:
            return render_v4(c)
    raise KeyError(cut.raw['episode'])


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser(description='Render True Size v5 overlay stills.')
    ap.add_argument('--cut', default='')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--sheets', action='store_true')
    ap.add_argument('--compare', action='store_true')
    ap.add_argument('--dest', default=str(OUT))
    args = ap.parse_args(argv)

    cuts = load_cuts()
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
            print(compare(list(cuts.values()), frames, dest / 'truesize_v5_compare.png'))
        if args.sheets:
            print(sheet(list(cuts.values()), frames, dest / 'truesize_v5_sheet.png',
                        'TRUE SIZE v5 · direct overlay · 3 cuts',
                        'ep01 Greenland on Africa · ep02 China on Russia · ep03 Alaska on the Lower 48 — stills only'))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
