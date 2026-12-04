"""True Size **v5 in motion** — the overlay frame, animated for shorts.

`v5.py` draws the still: the smaller country carried onto the larger one at one
Equal Earth scale, full bleed, two labels, one caption.  This module gives that
frame a 25–35 s cut in three beats, and nothing about the look moves: it imports
the still's grade, masks, fills, rims, labels, caption and grain so the last
frame of the video is the shipped still.

    beat 1  hook    the pair at one scale in their own places, slow push in
    beat 2  scale   the push continues, the two labels arrive
    beat 3  land    the small country lifts off its own ground and is carried
                    onto the larger one (a translation in km — never a resize),
                    lands with a contact shadow, and the v5 frame holds

Why no wide "world" opening: the plate only carries coastline, and a hook that
starts wider than the pair tells the eye nothing it can measure.  The push is
monotonic — the camera never pulls back — so the only thing that grows in frame
is the pair, which is the claim the format makes.

Audio is the archive's own line: `modules.narrate` (Supertonic M1), its synthetic
SFX bank, the CC0 docu bed, then a two-pass ffmpeg `loudnorm` to −14.5 LUFS with
True Peak ≤ −2.0 dBTP (the shorts delivery target).

Usage
-----
    python3 -m ggt_template.truesize.v5motion --episode v5m_ep01 --stills 2,9,20
    python3 -m ggt_template.truesize.v5motion --episode v5m_ep01 --jobs 2
    python3 -m ggt_template.truesize.v5motion --all --dest /workspace/downloads
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps
from scipy import ndimage as ndi

from .basemap import CACHE as PLATE_CACHE, EE_WIDTH, Plate, build_ee
from .render import (FONT_BOLD, FONT_MED, FONT_SEMI, FONTS, H, W, Cam, clamp, ease_io,
                     lerp, smooth)
from .v5 import (AMBER, CAPTION_SIZE, CAPTION_Y, CYAN_HI, CYAN_LO, CYAN_RIM, INK,
                 LABEL_SIZE, LABEL_TRACK, WHITE, Cut, amber_shape, apply_rim,
                 contact_shadow, context_dim, grade_v5, label_fit, load_cuts,
                 polar_fade, ring_band, tint_shape, tracked, width_of)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / 'out'
SPEC = HERE / 'specs' / 'v5_motion.json'
V5_SPEC = HERE / 'specs' / 'v5_compositions.json'

TARGET_LUFS = -14.5
TARGET_TP = -2.0

CAPTIONS = ('hook', 'scale', 'land')

# Top of the baked plate body = the pole.  A frame that reaches past it shows the
# straight cut where the map's land ends — the one line a full-bleed frame can
# never hide — so every camera is hung from here instead (below).
def _pole_km():
    from .projection import equal_earth
    _, y = equal_earth(0.0, 90.0)
    return float(y)


POLE_KM = _pole_km()
# The plate's Antarctic coast is a smeared white edge; a frame that reaches it
# shows it as a dirty band under the caption, so the south end is held above it.
SOUTH_KM = 6900.0


# ------------------------------------------------------------------ the plate
def build_v5_plate(src: Path, dst: Path, band: int = 480, overlap: int = 12):
    """Bake `grade_v5` into the equal-area plate once (per-frame grading costs
    ~0.2 s and would be spent 840 times).  Rows are graded in bands so the box's
    4 GB never holds two full float32 frames."""
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(src).convert('RGB')
    w, h = im.size
    out = Image.new('RGB', (w, h))
    for y0 in range(0, h, band):
        y1 = min(h, y0 + band)
        a = max(0, y0 - overlap)
        b = min(h, y1 + overlap)
        piece = grade_v5(im.crop((0, a, w, b)))
        out.paste(piece.crop((0, y0 - a, w, y1 - a)), (0, y0))
    out.save(dst, quality=95, subsampling=0, optimize=True)
    return dst


def graded_plate() -> Plate:
    meta = build_ee(EE_WIDTH)
    src = ROOT / meta['file']
    dst = PLATE_CACHE / f'ee_ne2_{EE_WIDTH}_v5.jpg'
    if not dst.is_file() or dst.stat().st_mtime < src.stat().st_mtime:
        t0 = time.time()
        build_v5_plate(src, dst)
        print(f'  plate: graded v5 cache built in {time.time() - t0:.1f}s -> {dst.name}')
    return Plate(dst, meta['x0'], meta['y0'], meta['x1'], meta['y1'], 'ee')


# ------------------------------------------------------------------ geometry
@dataclass
class MotionCut:
    """A v5 still cut plus the motion spec (lines, captions, beat lengths)."""
    still: Cut
    m: dict

    def __post_init__(self):
        self.base = self.still.base
        self.over = self.still.over
        self.offset = self.still.offset
        self._spots = {}

    # passthroughs used by the still's helpers
    @property
    def raw(self):
        return self.still.raw

    @property
    def id(self):
        return self.m['id']

    @property
    def episode(self):
        return self.m['episode']

    def cam(self) -> Cam:
        return self.still.cam()

    def screen(self, x_km, y_km, cam):
        return self.still.screen(x_km, y_km, cam)

    # ---------------------------------------------------------------- cameras
    def pair_cam(self) -> Cam:
        """Camera that holds both countries, each in its own place, at one scale."""
        if 'pair' in self._spots:
            return self._spots['pair']
        a, b = self.base.view_bbox, self.over.view_bbox
        x0, x1 = min(a[0], b[0]), max(a[2], b[2])
        y0, y1 = min(a[1], b[1]), max(a[3], b[3])
        k = max((x1 - x0) / (W * 0.86), (y1 - y0) / (H * 0.78), 5.9)
        self._spots['pair'] = Cam((x0 + x1) / 2.0, (y0 + y1) / 2.0, k)
        return self._spots['pair']

    def cam_keys(self):
        """(open, settle, press) — the three cameras the cut interpolates through.

        k only ever falls, so the frame only gains detail; the opening is the
        payoff framing widened a little and pushed towards the smaller country's
        own place, never a world shot (a 9:16 frame wide enough to hold Greenland
        and Africa also holds the polar cut, and that line is the one thing this
        format cannot hide).
        """
        if 'cams' in self._spots:
            return self._spots['cams']
        pair = self.pair_cam()
        final = self.cam()
        # The opening is the still's own framing, 10 % wider and nudged a little
        # towards the smaller country's own place; the push lands on the still.
        # A "world" opening was tried and dropped: a 9:16 frame wide enough to
        # hold Russia whole is taller than the map, so the pair shrank into a
        # strip at the top with open ocean under it — and the top channels crop
        # a wide country at the frame edge rather than shrink the picture.
        d = float(self.m.get('open_pad', 0.10))
        dx0 = float(self.m.get('open_dx_km', 0.0))
        open_ = hang(Cam(lerp(final.cx, pair.cx, d) + dx0, lerp(final.cy, pair.cy, d),
                         final.k * (1.0 + d)))
        # beats 1–2 hold the opening framing (the smaller country's own place has
        # to stay in shot until it lifts); the push and the pan happen with the
        # flight and land on the still's camera
        mid = hang(Cam(lerp(open_.cx, final.cx, 0.18), lerp(open_.cy, final.cy, 0.18),
                       lerp(open_.k, final.k, 0.45)))
        self._spots['cams'] = (open_, mid, hang(final))
        return self._spots['cams']


# ------------------------------------------------------------------ fast masks
def fast_mask(shape, cam, offset=(0.0, 0.0), open_r=0, close_r=0, smooth_px=None,
              level=104, blur=0.8, edge_pad=16):
    """`v5.shape_mask` with scipy morphology — the PIL Min/MaxFilter chain cost
    0.46 s of the 2.9 s a still frame takes, and it is per frame here.

    `edge_pad` replicates the silhouette over the frame border before smoothing.
    Without it `GaussianBlur` fades the last few pixels of a country that runs
    off the frame to black, the fill stops ~4 px short of the border and
    `fast_rim` draws its white band along that inner line — a vertical hairline
    on a shape entering the frame (2026-12-04, combo cut, t=8.1 s).  Blurring a
    padded copy keeps the interior bit-identical and makes the frame edge a cut,
    not a coastline.
    """
    if not smooth_px:
        smooth_px = float(np.clip(0.34 * cam.k, 2.0, 4.2))
    m = shape.mask(cam, offset=offset, blur=0)
    pad = max(0, int(edge_pad))
    if pad:
        m = Image.fromarray(np.pad(np.asarray(m, np.uint8), pad, mode='edge'))
    m = m.filter(ImageFilter.GaussianBlur(smooth_px)).point(lambda v: 255 if v > level else 0)
    if open_r or close_r:
        # Morphology on the half-resolution silhouette: a 5×5 opening at 540 px
        # is the same 2 px at 1080, and the edge is blurred afterwards anyway.
        # It runs on the padded canvas too — an opening erodes the border, which
        # would pull the silhouette back off the frame edge it is entering.
        ww, hh = m.size
        h = m.resize((ww // 2, hh // 2), Image.BOX)
        arr = np.asarray(h) > 127
        if open_r:
            arr = ndi.binary_opening(arr, np.ones((2 * open_r + 1,) * 2, bool))
        if close_r:
            arr = ndi.binary_closing(arr, np.ones((2 * close_r + 1,) * 2, bool))
        m = Image.fromarray(arr.astype(np.uint8) * 255).resize((ww, hh), Image.BILINEAR)
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    if pad:
        m = m.crop((pad, pad, pad + W, pad + H))
    return m


def fast_rim(img, m, color, width=2):
    """`v5.apply_rim` with a scipy-grey band instead of two PIL Min/MaxFilters.

    The band has to be built at full resolution: at half resolution a 2 px band
    turns into a dashed hairline, which read as a broken outline on the amber.
    `grey_dilation`/`grey_erosion` over a square footprint is separable, so the
    same band costs a third of what the filter chain did.
    """
    arr = np.asarray(m, dtype=np.uint8)
    d = max(1, width // 2)
    e = max(0, width - d)
    outer = ndi.grey_dilation(arr, size=(2 * d + 1, 2 * d + 1), mode='nearest')
    inner = ndi.grey_erosion(arr, size=(2 * e + 1, 2 * e + 1), mode='nearest') if e else arr
    band = np.clip(outer.astype(np.int16) - inner.astype(np.int16), 0, 255).astype(np.uint8)
    band = Image.fromarray(band).filter(ImageFilter.GaussianBlur(0.9))
    dark = band.filter(ImageFilter.GaussianBlur(1.6)).point(lambda v: int(v * 0.55))
    img.paste(Image.new('RGB', (W, H), (4, 8, 13)), (0, 0), dark)
    img.paste(Image.new('RGB', (W, H), tuple(color)), (0, 0), band.point(lambda v: int(v * 0.96)))
    return img


def km_of(cam, px, py):
    return cam.cx + (px - W / 2.0) * cam.k, cam.cy - (py - H / 2.0) * cam.k


# ------------------------------------------------------------------ text tiles
def text_tile(runs, size, tracking, weight=FONT_SEMI, shadow_alpha=0.80,
              shadow_blur=4.0, shadow_dy=2):
    """A letterspaced caps label baked into its own small RGBA tile.

    The still draws every label into a full 1080×1920 layer and blurs that; at
    30 fps × 3 cuts that is a second per frame spent on empty pixels.  Same look,
    one 400×60 tile.
    """
    f = FONTS.get(weight, size)
    d0 = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    widths = [d0.textlength(t, font=f) + tracking * len(t) for t, _ in runs]
    total = sum(widths) + tracking * max(0, len(runs) - 1)
    box = d0.textbbox((0, 0), 'H', font=f)
    pad = int(max(18, shadow_blur * 3))
    tw = int(math.ceil(total)) + pad * 2
    th = int(math.ceil(box[3] - box[1])) + pad * 2 + shadow_dy
    layer = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x = pad
    for (text, col), wdt in zip(runs, widths):
        tracked(d, text, f, (x, pad - box[1]), tuple(col) + (255,), tracking=tracking)
        x += wdt + tracking
    a = layer.split()[3].filter(ImageFilter.GaussianBlur(shadow_blur)).point(
        lambda v: int(v * shadow_alpha))
    sh = Image.new('RGBA', layer.size, (4, 8, 13, 255))
    sh.putalpha(a)
    if shadow_dy:
        sh = ImageChops.offset(sh, 0, shadow_dy)
    tile = Image.alpha_composite(sh, layer)
    anchor = (pad + total / 2.0, pad + (box[3] - box[1]) / 2.0)
    return tile, anchor


def paste_tile(img, tile, anchor, x, y, alpha=1.0):
    if alpha <= 0.01:
        return img
    if alpha < 0.999:
        tile = tile.copy()
        tile.putalpha(tile.split()[3].point(lambda v: int(v * alpha)))
    img.paste(tile, (int(round(x - anchor[0])), int(round(y - anchor[1]))), tile)
    return img


# ------------------------------------------------------------------ look cache
def make_grain():
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 6.0, (H, W)).astype(np.float32)
    g = np.clip(128 + noise / 6.0 * 58, 0, 255).astype(np.uint8)
    grain = Image.fromarray(np.dstack([g, g, g]))
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / (W * 0.60)) ** 2 + ((yy - H / 2) / (H * 0.60)) ** 2)
    vig = np.clip(1.0 - 0.30 * np.clip(r - 0.66, 0, 2) ** 1.3, 0.55, 1.0)
    a = np.clip((1.0 - vig) * 255 * 0.9, 0, 255).astype(np.uint8)
    vg = Image.fromarray(np.dstack([np.zeros((H, W), np.uint8)] * 3 + [a]), 'RGBA')
    return grain, vg


def make_scrim():
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    top, strength = 1300, 170
    for i in range(H - top):
        a = int(strength * (i / (H - top)) ** 1.8)
        d.line([0, top + i, W, top + i], fill=(3, 6, 10, a))
    return lay


# ------------------------------------------------------------------ story
@dataclass
class Beat:
    kind: str
    t0: float
    t1: float
    caption: str
    hi: str = ''
    text_at: float = 0.10

    @property
    def dur(self):
        return self.t1 - self.t0


class V5Renderer:
    """Same interface as `render.Renderer` (prepare / total / frame_at)."""

    def __init__(self, cut: MotionCut, spec: dict | None = None):
        self.cut = cut
        self.spec = spec or {}
        self.fps = int(self.spec.get('fps', 30))
        self.plate = graded_plate()
        self.grain, self.vignette = make_grain()
        self.scrim = make_scrim()
        self.scenes_t: list[Beat] = []
        self.cams = cut.cam_keys()
        self._tiles = {}
        self._spots = {}
        self._color_cache = {}

    # -------------------------------------------------------------- timeline
    def prepare(self, lines_meta=None):
        mins = list(self.spec.get('min_dur', [7.2, 6.4, 11.0]))
        offs = list(self.spec.get('text_at', [0.10, 0.10, 0.22]))
        caps = list(self.spec.get('captions', ['', '', '']))
        his = self.spec.get('caption_hi') or []
        out = []
        t = 0.0
        for i in range(3):
            if lines_meta and i < len(lines_meta) and lines_meta[i].get('dur'):
                dur = max(mins[i], lines_meta[i]['dur'] + offs[i] + (1.9 if i == 2 else 1.4))
            else:
                dur = mins[i]
            cap = caps[i] if i < len(caps) else ''
            hi = his[i] if i < len(his) else ''
            if not hi:
                m = re.search(r'[0-9][0-9.,]*\s?[×%]?', cap)
                hi = m.group(0).strip() if m else ''
            out.append(Beat(CAPTIONS[i], t, t + dur, cap, hi, offs[i] if i < len(offs) else 0.1))
            t += dur
        self.scenes_t = out
        return out

    def total(self):
        return self.scenes_t[-1].t1 if self.scenes_t else 0.0

    # ------------------------------------------------------------ label spots
    def _text_size(self, text, size, tracking):
        f = FONTS.get(FONT_SEMI, size)
        return width_of(text, f, tracking), size * 1.02

    def spot(self, key):
        """Label centre in km, computed once per state (own place / landed)."""
        if key in self._spots:
            return self._spots[key]
        c = self.cut
        lab = (c.raw.get('labels') or {})
        if key == 'over_own':
            spec = lab.get('over') or {}
            text = c.raw['over']['label']
            size = int(spec.get('size', LABEL_SIZE))
            tw, th = self._text_size(text, size, float(spec.get('track', LABEL_TRACK)))
            cam = self.cams[1]
            m = fast_mask(c.over, cam, open_r=2, close_r=4)
            p = label_fit(m, tw + 26, th, pad=10, y_min=300, y_max=1450)
            val = km_of(cam, *p) if p else None
        elif key == 'over_land':
            spec = lab.get('over') or {}
            text = c.raw['over']['label']
            size = int(spec.get('size', LABEL_SIZE))
            tw, th = self._text_size(text, size, float(spec.get('track', LABEL_TRACK)))
            cam = self.cams[2]
            m = fast_mask(c.over, cam, c.offset, open_r=2, close_r=4)
            p = label_fit(m, tw + 26, th, pad=10, y_min=300, y_max=1450)
            val = km_of(cam, *p) if p else None
        else:
            spec = lab.get('base') or {}
            text = c.raw['base']['label']
            size = int(spec.get('size', LABEL_SIZE))
            tw, th = self._text_size(text, size, float(spec.get('track', LABEL_TRACK)))
            cam = self.cams[2]
            m_base = fast_mask(c.base, cam, close_r=2)
            m_over = fast_mask(c.over, cam, c.offset, open_r=2, close_r=4)
            p = label_fit(m_base, tw + 26, th, pad=10, y_min=int(spec.get('y_min', 300)),
                          y_max=int(spec.get('y_max', 1500)), avoid=m_over)
            val = km_of(cam, *p) if p else None
        self._spots[key] = val
        return val

    def tile(self, text, color, size, tracking, hi=''):
        key = (text, color, size, tracking, hi)
        if key in self._tiles:
            return self._tiles[key]
        runs = []
        if hi and hi in text:
            head, tail = text.split(hi, 1)
            if head:
                runs.append((head, color))
            runs.append((hi, AMBER))
            if tail:
                runs.append((tail, color))
        else:
            runs = [(text, color)]
        self._tiles[key] = text_tile(runs, size, tracking)
        return self._tiles[key]

    # -------------------------------------------------------------- camera
    def camera(self, idx, p):
        open_, mid, final = self.cams
        if idx == 0:
            # one slow push and nothing else: the hook has to be readable before
            # anything moves
            return cam_mix(Cam(open_.cx, open_.cy, open_.k * 1.03), open_, smooth(p))
        if idx == 1:
            return cam_mix(open_, mid, ease_io(p))
        return cam_mix(mid, final, ease_out(p, 0.78))

    def over_offset(self, idx, p):
        """(dx, dy, air) for the carried country: translation only, plus an arc."""
        if idx < 2:
            return 0.0, 0.0, 0.0
        a, b = self.spec.get('travel', [0.06, 0.44])
        x = clamp((p - a) / max(1e-6, b - a))
        q = ease_io(x)
        arc = float(self.spec.get('arc_km', 700.0)) * math.sin(math.pi * x) ** 0.8
        return self.cut.offset[0] * q, self.cut.offset[1] * q + arc, math.sin(math.pi * x)

    # --------------------------------------------------------------- drawing
    def plate_crop(self, cam):
        img = self.plate.crop(cam.cx, cam.cy, cam.k, (W, H))
        # A wide frame carries a lot of polar cap; the still's deep fade (which
        # keeps the top of a 6,000 km frame quiet) turns that cap into a black
        # hole, so it eases off as the camera pulls out.
        depth = 0.88 if cam.k <= 7.0 else float(np.clip(0.88 - (cam.k - 7.0) * 0.09, 0.42, 0.88))
        return polar_fade(img, cam, depth=depth)

    def frame_at(self, t):
        st = self.scenes_t
        idx = 0
        for i, s in enumerate(st):
            if t >= s.t0 - 1e-6:
                idx = i
        b = st[idx]
        p = clamp((t - b.t0) / max(1e-6, b.dur))
        cam = self.camera(idx, p)
        ox, oy, air = self.over_offset(idx, p)
        base = self.plate_crop(cam)
        img = base.convert('RGB')

        c = self.cut
        m_base = fast_mask(c.base, cam, close_r=2)
        m_over = fast_mask(c.over, cam, (ox, oy), open_r=2, close_r=4)

        tint_shape(img, base, c.base, m_base, CYAN_LO, CYAN_HI,
                   float(c.raw.get('ground_tint', 0.6)))
        # the rim tightens for a moment as the carried country lands: a quiet
        # impact that adds no element to the frame
        land_t = b.t0 + b.dur * self.spec.get('travel', [0.06, 0.44])[1]
        flash = clamp(1.0 - (t - land_t) / 0.55) if idx == 2 and t >= land_t else 0.0
        img = fast_rim(img, m_base, mix_col(CYAN_RIM, WHITE, 0.65 * flash), width=2 + int(flash > 0.35))

        contact_shadow(img, m_over, drop_px=int(7 + 11 * air), blur=int(18 + 9 * air),
                       alpha=0.40 - 0.16 * air)
        amber_shape(img, base, m_over)
        img = fast_rim(img, m_over, WHITE, width=2)

        context_dim(img, [m_base, m_over], float(c.raw.get('dim', 0.26)))

        img = self.draw_labels(img, idx, p, cam)
        img = Image.alpha_composite(img.convert('RGBA'), self.scrim).convert('RGB')
        img = self.draw_caption(img, idx, b, p, t)
        img = Image.blend(img, self.grain, 0.05)
        img = Image.alpha_composite(img.convert('RGBA'), self.vignette).convert('RGB')
        return img

    def draw_labels(self, img, idx, p, cam):
        c = self.cut
        lab = (c.raw.get('labels') or {})
        # base label arrives with the first push and stays
        base_a = 0.0
        if idx >= 1:
            base_a = clamp((p - (0.0 if idx > 1 else 0.18)) / 0.45)
        bs = self.spot('base')
        if bs and base_a > 0:
            spec = lab.get('base') or {}
            size = int(spec.get('size', LABEL_SIZE))
            trk = float(spec.get('track', LABEL_TRACK))
            col = {'ink': INK, 'white': WHITE, 'amber': AMBER}.get(spec.get('color', 'white'), WHITE)
            tile, anc = self.tile(c.raw['base']['label'], col, size, trk)
            x, y = c.screen(bs[0], bs[1], cam)
            x = float(np.clip(x, anc[0] + 12, W - anc[0] - 12))
            y = float(np.clip(y, anc[1] + 12, 1560))
            paste_tile(img, tile, anc, x, y, base_a)

        spec = lab.get('over') or {}
        size = int(spec.get('size', LABEL_SIZE))
        trk = float(spec.get('track', LABEL_TRACK))
        col = {'ink': INK, 'white': WHITE, 'amber': AMBER}.get(spec.get('color', 'white'), WHITE)
        tile, anc = self.tile(c.raw['over']['label'], col, size, trk)
        a, bnd = self.spec.get('travel', [0.06, 0.44])
        if idx < 2:
            own_a = clamp((p - 0.55) / 0.40) if idx == 1 else 0.0
            s = self.spot('over_own')
            if s and own_a > 0:
                x, y = c.screen(s[0], s[1], cam)
                x = float(np.clip(x, anc[0] + 12, W - anc[0] - 12))
                y = float(np.clip(y, anc[1] + 120, 1500))
                paste_tile(img, tile, anc, x, y, own_a)
        else:
            # the type leaves with the country and is re-set on the new ground
            out_a = 1.0 - clamp((p - a) / 0.16)
            s = self.spot('over_own')
            if s and out_a > 0:
                x, y = c.screen(s[0], s[1], cam)
                x = float(np.clip(x, anc[0] + 12, W - anc[0] - 12))
                y = float(np.clip(y, anc[1] + 120, 1500))
                paste_tile(img, tile, anc, x, y, out_a)
            land_a = clamp((p - bnd - 0.10) / 0.35)
            s2 = self.spot('over_land')
            if s2 and land_a > 0:
                x, y = c.screen(s2[0], s2[1], cam)
                x = float(np.clip(x, anc[0] + 12, W - anc[0] - 12))
                y = float(np.clip(y, anc[1] + 12, 1560))
                paste_tile(img, tile, anc, x, y, land_a)
        return img

    def caption_schedule(self):
        """When each caption is on screen.

        The last caption is the answer, so it is held back until the country has
        actually landed: a line that promises `14 Greenlands fit inside Africa`
        while the shape is still in the air spends the reveal early.
        """
        if 'capsched' in self._spots:
            return self._spots['capsched']
        b0, b1, b2 = self.scenes_t
        land_t = b2.t0 + b2.dur * self.spec.get('travel', [0.06, 0.44])[1]
        sch = [(b0.t0, b1.t0, b0), (b1.t0, land_t, b1), (land_t, b2.t1 + 1.0, b2)]
        self._spots['capsched'] = sch
        return sch

    def draw_caption(self, img, idx, b: Beat, p, t):
        for t0, t1, beat in self.caption_schedule():
            if t0 - 1e-6 <= t < t1:
                a = min(clamp((t - t0) / 0.30), clamp((t1 - t) / 0.26))
                if a <= 0.01:
                    return img
                tile, anc = self.tile(beat.caption, WHITE, CAPTION_SIZE, 0.4, hi=beat.hi)
                return paste_tile(img, tile, anc, W / 2.0, CAPTION_Y, a)
        return img


# ------------------------------------------------------------------ tempo-first cut
class HookRenderer(V5Renderer):
    """v5 in motion, tempo-first: the flight *is* the first beat.

The shipped cut (2026-12-04) held the opening framing for twelve seconds with
the carried country hanging half off the top-left corner before anything moved.
On a shorts feed that is the whole episode lost in the first second, so this
timeline turns the format inside out: the camera opens on both countries at one
scale with the carried country already in the air, it lands inside 1.5 s with its
label and the answer caption, and every beat after that is explanation — one
caption per beat, camera pushing in the whole way, not one dead second.

The look is the still's (`frame_at` draws the same masks, fills, rims, labels,
caption and grain); only the clock changes.  A `beats` list in the motion spec
switches the cut to this path; the legacy three-beat cut is untouched so the
other two episodes keep rendering exactly what they shipped.
"""

    def __init__(self, cut: MotionCut, spec: dict | None = None):
        super().__init__(cut, spec)
        fl = self.spec.get('flight') or [0.05, 1.45]
        self.flight = (float(fl[0]), float(fl[1]))
        self.press_k = float(self.spec.get('press', 0.965))

    # -------------------------------------------------------------- timeline
    def prepare(self, lines_meta=None):
        beats = self.spec['beats']
        out = []
        t = 0.0
        for i, bd in enumerate(beats):
            off = float(bd.get('text_at', 0.10))
            if lines_meta and i < len(lines_meta) and lines_meta[i].get('dur'):
                dur = max(float(bd['min_dur']),
                           float(lines_meta[i]['dur']) + off + float(bd.get('tail', 1.30)))
            else:
                dur = float(bd['min_dur'])
            cap = bd.get('caption', '')
            hi = bd.get('hi') or ''
            if not hi:
                m = re.search(r'[0-9][0-9.,]*\s?[×%]?', cap)
                hi = m.group(0).strip() if m else ''
            out.append(Beat(bd.get('kind', f'b{i}'), t, t + dur, cap, hi, off))
            t += dur
        self.scenes_t = out
        return out

    # ---------------------------------------------------------------- cameras
    def land_xy(self):
        """Where the carried country comes to rest (area centroid + anchor)."""
        bc = self.cut.base.centroid_km
        anc = self.cut.raw.get('over_anchor') or {}
        return (bc[0] + float(anc.get('dx_km', 0.0)), bc[1] + float(anc.get('dy_km', 0.0)))

    def hook_cams(self):
        """(open, final, press).

        `open` is the pair's own fit — wide enough that both countries are fully
        on screen at one scale, which is what makes the flight legible: the
        viewer sees the shape leave the corner it belongs in.  `final` is the
        still's camera and is reached exactly when the shape lands, so the
        landing frame is the shipped composition.  `press` is that frame a
        further 3.5 % in, drifted a hair towards the landing: the slow push that
        keeps the explanation beats alive.
        """
        if 'hcams' in self._spots:
            return self._spots['hcams']
        pair = hang(self.cut.pair_cam())
        final = hang(self.cut.cam())
        pad = float(self.spec.get('open_pad', 0.0))
        open_ = hang(Cam(pair.cx, pair.cy, pair.k * (1.0 + pad)))
        lx, ly = self.land_xy()
        press = hang(Cam(lerp(final.cx, lx, 0.05), lerp(final.cy, ly, 0.05),
                         final.k * self.press_k))
        self._spots['hcams'] = (open_, final, press)
        return self._spots['hcams']

    def camera(self, t):
        open_, final, press = self.hook_cams()
        tf = self.flight[1]
        if t <= tf:
            # the push in lives on the flight: the frame is still arriving when
            # the country is, so the landing is also the end of the move.  The
            # zoom is kept near-linear (0.8·t + 0.2·smooth) so its peak rate stays
            # inside the house 0.40 log-zoom/s cap even at a 1.4 s flight — an
            # eased push would front-load the same distance past 0.67/s.
            x = clamp(t / max(1e-6, tf))
            return cam_mix(open_, final, 0.8 * x + 0.2 * smooth(x))
        # explanation beats: the push continues, but each beat starts with a
        # quicker settle than the beat before — so every caption change arrives
        # with a movement under it instead of on a frozen frame
        tail = [b for b in self.scenes_t if b.t1 > tf + 1e-6]
        n = max(1, len(tail))
        prog = 1.0
        for i, b in enumerate(tail):
            if t < b.t1:
                x = clamp((t - max(b.t0, tf)) / max(1e-6, b.t1 - max(b.t0, tf)))
                prog = (i + 0.72 * ease_out(x, 0.45) + 0.28 * x) / n
                break
        return cam_mix(final, press, prog)

    def top_fade(self, cam):
        """Hide the polar cut at the top of a wide opening frame.

        The map body ends at the pole and the plate continues as open ocean; at
        the pair's own fit that seam sits ~200 px into frame.  A top gradient,
        strongest on the wide opening and gone by the payoff camera, keeps the
        first second clean without touching the composition the still ships.
        """
        return clamp((cam.k - 6.8) / 2.6) * 0.92

    def over_offset(self, t):
        """(dx, dy, air) for the carried country: translation only, plus an arc.

        `flight_q0` starts the cut with the country already in the air.  Its own
        place is the one spot in Equal Earth that touches the pole, and a frame
        wide enough to hold it also shows the straight cut where the map's land
        ends — the one line this format cannot hide.  Starting the flight a
        fifth of the way in keeps the whole frame inside the body and gives the
        first frame a country in motion instead of a country on a shelf.
        """
        a, b = self.flight
        q0 = clamp(float(self.spec.get('flight_q0', 0.0)), 0.0, 0.9)
        x = clamp((t - a) / max(1e-6, b - a))
        # front-loaded: the country is already moving on the first frame and
        # decelerates onto the ground, so the hook never opens on a still frame
        # and the landing still has a held beat to land in
        q = q0 + (1.0 - q0) * (1.0 - (1.0 - x) ** 2.2)
        arc = float(self.spec.get('arc_km', 700.0)) * math.sin(math.pi * min(q, 1.0)) ** 0.8
        air = math.sin(math.pi * min(q, 1.0))
        return self.cut.offset[0] * q, self.cut.offset[1] * q + arc, air

    # -------------------------------------------------------------- drawing
    def frame_at(self, t):
        cam = self.camera(t)
        ox, oy, air = self.over_offset(t)
        base = self.plate_crop(cam)
        img = base.convert('RGB')

        c = self.cut
        m_base = fast_mask(c.base, cam, close_r=2)
        m_over = fast_mask(c.over, cam, (ox, oy), open_r=2, close_r=4)

        tint_shape(img, base, c.base, m_base, CYAN_LO, CYAN_HI,
                   float(c.raw.get('ground_tint', 0.6)))
        land_t = self.flight[1]
        flash = clamp(1.0 - (t - land_t) / 0.55) if t >= land_t else 0.0
        img = fast_rim(img, m_base, mix_col(CYAN_RIM, WHITE, 0.65 * flash),
                       width=2 + int(flash > 0.35))

        contact_shadow(img, m_over, drop_px=int(7 + 11 * air), blur=int(18 + 9 * air),
                       alpha=0.40 - 0.16 * air)
        amber_shape(img, base, m_over)
        img = fast_rim(img, m_over, WHITE, width=2)

        context_dim(img, [m_base, m_over], float(c.raw.get('dim', 0.26)))

        img = self.draw_labels(img, t, cam)
        img = Image.alpha_composite(img.convert('RGBA'), self.scrim).convert('RGB')
        tfade = self.top_fade(cam)
        if tfade > 0.02:
            img = Image.alpha_composite(img.convert('RGBA'), self._top_scrim(tfade)).convert('RGB')
        img = self.draw_caption_at(img, t)
        img = Image.blend(img, self.grain, 0.05)
        img = Image.alpha_composite(img.convert('RGBA'), self.vignette).convert('RGB')
        return img

    def _top_scrim(self, strength=1.0):
        if 'topscrim' not in self._spots:
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            depth, top = 460, 210
            for i in range(depth):
                a = int(top * (1.0 - i / depth) ** 1.8)
                d.line([0, i, W, i], fill=(3, 6, 10, a))
            self._spots['topscrim'] = lay
        lay = self._spots['topscrim']
        if strength < 0.995:
            lay = lay.copy()
            lay.putalpha(lay.split()[3].point(lambda v: int(v * strength)))
        return lay

    def _label_spot(self, kind):
        key = f'hook_{kind}'
        if key in self._spots:
            return self._spots[key]
        c = self.cut
        spec = (c.raw.get('labels') or {}).get(kind) or {}
        name = c.raw[kind]['label']
        size = int(spec.get('size', LABEL_SIZE))
        trk = float(spec.get('track', LABEL_TRACK))
        tw, th = self._text_size(name, size, trk)
        if kind == 'base':
            cam = self.hook_cams()[1]
            m = fast_mask(c.base, cam, close_r=2)
            m_over = fast_mask(c.over, cam, c.offset, open_r=2, close_r=4)
            p = label_fit(m, tw + 26, th, pad=10, y_min=int(spec.get('y_min', 300)),
                          y_max=int(spec.get('y_max', 1500)), avoid=m_over)
        else:
            cam = self.hook_cams()[1]
            m = fast_mask(c.over, cam, c.offset, open_r=2, close_r=4)
            p = label_fit(m, tw + 26, th, pad=10, y_min=300, y_max=1450)
        val = km_of(cam, *p) if p else None
        self._spots[key] = val
        return val

    def draw_labels(self, img, t, cam):
        c = self.cut
        lab = c.raw.get('labels') or {}
        # the ground country is named as soon as the frame is readable
        base_a = clamp((t - 0.40) / 0.35)
        spec = lab.get('base') or {}
        size = int(spec.get('size', LABEL_SIZE))
        trk = float(spec.get('track', LABEL_TRACK))
        col = {'ink': INK, 'white': WHITE, 'amber': AMBER}.get(spec.get('color', 'white'), WHITE)
        bs = self._label_spot('base')
        if bs and base_a > 0:
            tile, anc = self.tile(c.raw['base']['label'], col, size, trk)
            x, y = c.screen(bs[0], bs[1], cam)
            x = float(np.clip(x, anc[0] + 12, W - anc[0] - 12))
            y = float(np.clip(y, anc[1] + 12, 1560))
            paste_tile(img, tile, anc, x, y, base_a)

        # the carried country is named when it arrives, not while it is in the air
        land_a = clamp((t - self.flight[1] - 0.10) / 0.30)
        spec = lab.get('over') or {}
        size = int(spec.get('size', LABEL_SIZE))
        trk = float(spec.get('track', LABEL_TRACK))
        col = {'ink': INK, 'white': WHITE, 'amber': AMBER}.get(spec.get('color', 'white'), WHITE)
        s = self._label_spot('over')
        if s and land_a > 0:
            tile, anc = self.tile(c.raw['over']['label'], col, size, trk)
            x, y = c.screen(s[0], s[1], cam)
            x = float(np.clip(x, anc[0] + 12, W - anc[0] - 12))
            y = float(np.clip(y, anc[1] + 12, 1560))
            paste_tile(img, tile, anc, x, y, land_a)
        return img

    def caption_schedule(self):
        return [(b.t0, b.t1, b) for b in self.scenes_t]

    def draw_caption_at(self, img, t):
        sch = self.caption_schedule()
        for i, (t0, t1, beat) in enumerate(sch):
            if t0 - 1e-6 <= t < t1:
                lead = 0.13 if t0 <= 1e-6 else 0.0
                out_a = 1.0 if i == len(sch) - 1 else clamp((t1 - t) / 0.14)
                a = min(clamp((t - t0 + lead) / 0.19), out_a)
                if a <= 0.01 or not beat.caption:
                    return img
                tile, anc = self.tile(beat.caption, WHITE, CAPTION_SIZE, 0.4, hi=beat.hi)
                rise = 13.0 * (1.0 - ease_io(a))
                return paste_tile(img, tile, anc, W / 2.0, CAPTION_Y + rise, a)
        return img


def renderer_for(cut, spec=None):
    """A `beats` list makes the cut tempo-first; without one it is the legacy
    three-beat hook/scale/land cut, unchanged."""
    spec = spec or {}
    return HookRenderer(cut, spec) if spec.get('beats') else V5Renderer(cut, spec)


# ------------------------------------------------------------------ helpers
def hang(cam: Cam) -> Cam:
    """Keep the frame inside the map body.

    Above the pole the plate's land stops in a straight cut; below the south pole
    the padding is a smeared Antarctic coast.  Both are visible the moment the
    camera is allowed past them, so the frame is slid back into the body whenever
    the body is tall enough to hold it (a 9:16 frame wider than ~8.5 km/px is
    taller than the map itself, and then the top is hung on the pole and the
    bottom simply runs into the plate's ocean padding).
    """
    half = (H / 2.0) * cam.k
    lo = -SOUTH_KM + half + 60.0        # keeps the Antarctic smear out of frame
    # Above the pole the plate continues as flat deep water; up to ~2,000 km of
    # it reads as polar night (the shipped v5 stills sit on it), so the top is
    # allowed that much instead of being pushed all the way down to the pole,
    # which would shove a high-latitude pair up out of the frame.
    hi = POLE_KM - half + 2000.0
    if lo <= hi:
        cy = min(max(cam.cy, lo), hi)
    else:
        cy = hi
    return Cam(cam.cx, cy, cam.k)


K_MAX = (POLE_KM + SOUTH_KM - 140.0) / float(H)


def cam_mix(a: Cam, b: Cam, t):
    t = clamp(t)
    k = math.exp(lerp(math.log(a.k), math.log(b.k), t))
    return Cam(lerp(a.cx, b.cx, t), lerp(a.cy, b.cy, t), k)


def ease_out(x, flat=0.8):
    """Fast in, long settle: the camera keeps its last third almost still so the
    landing has a held frame to land in."""
    x = clamp(x)
    if x <= flat:
        return ease_io(x / flat) * 0.985
    return 0.985 + 0.015 * ease_io((x - flat) / (1 - flat))


def mix_col(a, b, t):
    t = clamp(t)
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


# ------------------------------------------------------------------ audio
def _ffmpeg():
    bindir = '/workspace/bin'
    if Path(bindir, 'ffmpeg').is_file():
        os.environ['PATH'] = bindir + os.pathsep + os.environ.get('PATH', '')
    return os.environ.get('FFMPEG', 'ffmpeg')


def audio_plan(cut: MotionCut, beats):
    """Where each line lands, and the SFX the picture actually shows.

    Tempo-first cuts (`beats` in the spec) put the flight at the head of the
    clip, so their hits are read off absolute times instead of beat 3: the lift
    whoosh and the landing boom fire where the picture shows them, and each
    caption change gets a light transition so no cut arrives silently.
    """
    if cut.m.get('beats'):
        fl = cut.m.get('flight') or [0.05, 1.45]
        ev = [(float(fl[0]), 'whooshL', -16.0),
              (float(fl[0]) + 0.02, 'whoosh', -22.0),
              (float(fl[1]), 'boom', -15.5),
              (float(fl[1]) + 0.12, 'label', -26.0),
              (float(fl[1]) + 0.30, 'fill', -22.0)]
        for b in beats[2:]:
            ev.append((b.t0, 'whoosh', -26.0))
        starts = [b.t0 + b.text_at for b in beats]
        return starts, sorted(ev)
    ev = [(0.06, 'whoosh', -21.0)]
    b0, b1, b2 = beats
    ev.append((b1.t0, 'whoosh', -20.0))
    a, bnd = cut.m.get('travel', [0.06, 0.44])
    ev.append((b2.t0 + b2.dur * a, 'whooshL', -16.0))
    ev.append((b2.t0 + b2.dur * bnd, 'boom', -15.5))
    ev.append((b2.t0 + b2.dur * bnd + 0.55, 'fill', -22.0))
    ev.sort()
    starts = [b.t0 + b.text_at for b in beats]
    return starts, ev


def build_audio(cut: MotionCut, beats, out_dir: Path, total: float):
    from . import audio
    from ..modules import narrate
    import soundfile as sf

    ff = _ffmpeg()
    narrate = audio._narrate()
    adir = out_dir / 'audio'
    adir.mkdir(parents=True, exist_ok=True)
    starts, events = audio_plan(cut, beats)
    info = narrate.synthesize_lines(cut.m['lines'], adir, starts=starts, total=total,
                                    audio_first=False)
    print(f'  tts {info["speech_s"]:.2f}s of speech in {total:.2f}s '
          f'({info["speech_ratio"] * 100:.0f}%)')
    voice, _sr = sf.read(info['voice'])
    if voice.ndim > 1:
        voice = voice.mean(1)
    mix, mi = narrate.mix_voice(np.asarray(voice, np.float64), events)
    mix, ln = loudness(mix, adir / 'mix_norm.wav', TARGET_LUFS, TARGET_TP)
    wav = adir / 'mix.wav'
    sf.write(str(wav), np.stack([mix, mix], 1), narrate.SR)
    loud = measure(wav)
    mi.update(ln or {})
    mi.update({'events': len(events), 'total': round(total, 3),
               'speech_s': info['speech_s'], 'speech_ratio': info['speech_ratio'],
               'integrated_lufs': loud.get('I'), 'true_peak': loud.get('TP'),
               'target_lufs': TARGET_LUFS, 'target_tp': TARGET_TP})
    (adir / 'mix_info.json').write_text(json.dumps(mi, indent=1, ensure_ascii=False))
    print(f'  mix {loud.get("I")} LUFS / {loud.get("TP")} dBTP, bed {mi.get("bed_vs_voice_db")} dB')
    return str(wav), mi


def measure(path: Path):
    """Integrated loudness and true peak from ffmpeg's own ebur128 summary.

    `ebur128=peak=true` prints the summary as `I: … LUFS` and `Peak: … dBFS`
    (the true peak); there is no `True peak:` line in this build's summary.
    """
    r = subprocess.run([_ffmpeg(), '-nostats', '-i', str(path), '-af', 'ebur128=peak=true',
                        '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = re.findall(r'^\s+I:\s+(-?[\d.]+) LUFS', r, re.M)
    TP = re.findall(r'^\s+Peak:\s+(-?[\d.]+) dBFS', r, re.M)
    if not I:
        I = re.findall(r'I:\s+(-?[\d.]+) LUFS', r)
        TP = TP or re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r)
    return {'I': float(I[-1]) if I else None, 'TP': float(TP[-1]) if TP else None}


def peak_limit(x, sr, ceiling_db=-2.0, look_ms=4.0, hold_ms=35.0):
    """Peak limiter with lookahead and hold.

    The booms that land with the transplant are what stop the mix from reaching
    −14.5 LUFS at −2 dBTP (a voice + bed + SFX crest is ~15 dB, the target allows
    12.5).  Shaving those transients by two or three dB is inaudible on a hit and
    lets the whole mix sit at the delivery loudness instead of 2 dB under it.
    """
    from scipy import ndimage as _ndi
    c = 10 ** (ceiling_db / 20.0)
    a = np.abs(x)
    n = max(1, int(look_ms * sr / 1000.0))
    env = _ndi.maximum_filter1d(a, size=2 * n + 1)
    need = np.minimum(1.0, c / np.maximum(env, 1e-9))
    h = max(1, int(hold_ms * sr / 1000.0))
    g = _ndi.minimum_filter1d(need, size=h, mode='nearest')
    g = _ndi.gaussian_filter1d(g, 0.6)
    return x * np.minimum(g, 1.0)


def loudness(mix, dst: Path, i_lufs=-14.5, tp=-2.0, lra=11, iters=9):
    """Gain + peak limit until the mix sits on the delivery target.

    Linear `loudnorm` alone stops short here: the SFX transients hit the −2 dBTP
    ceiling about 2 dB before the integrated loudness reaches −14.5.  So the
    gain is solved against the measured loudness and the transients are shaved
    by `peak_limit`, which converges in two or three passes.
    """
    import soundfile as sf
    sr = 48000
    tmp = Path('/tmp/truesize_meas.wav')
    x = np.asarray(mix, np.float64)
    pk = np.max(np.abs(x)) + 1e-12
    x = x / pk * 0.98
    gain = i_lufs - (-23.0)
    best = None
    for _ in range(iters):
        # the limiter works on sample peaks; true peak sits a few tenths above,
        # so the ceiling is set under the delivery limit
        y = peak_limit(x * 10 ** (gain / 20.0), sr, ceiling_db=tp - 0.45)
        sf.write(str(tmp), np.stack([y, y], 1), sr)
        m = measure(tmp)
        if m['I'] is None:
            break
        d = i_lufs - m['I']
        if best is None or abs(d) < abs(i_lufs - best[1]['I']):
            best = (y, m, gain)
        if abs(d) < 0.04 and (m['TP'] is None or m['TP'] <= tp + 0.02):
            break
        gain += d * 0.9
    y, m, gain = best
    # the limiter makes the loudness response non-linear, so the last fraction of
    # a dB is taken with a plain trim, which can only help the true peak
    for _ in range(3):
        d = i_lufs - m['I']
        if abs(d) < 0.03:
            break
        y2 = y * 10 ** (d / 20.0)
        sf.write(str(tmp), np.stack([y2, y2], 1), sr)
        m2 = measure(tmp)
        if m2['I'] is None or (m['TP'] is not None and m2['TP'] is not None
                               and m2['TP'] > tp and m['TP'] <= tp):
            break
        if abs(i_lufs - m2['I']) >= abs(d):
            break
        y, m = y2, m2
    sf.write(str(dst), np.stack([y, y], 1), sr)
    return y, {'loudness_passes': iters, 'gain_db': round(float(gain), 2),
               'limited': True, 'pre_I': None, 'pre_TP': None,
               'I': m['I'], 'TP': m['TP']}


def _unused_norm_two_pass(mix, dst: Path, i_lufs=-14.5, tp=-2.0, lra=11):
    """ffmpeg loudnorm, two passes.  One pass drifts on a bed+voice mix; the
    measured pass pins both integrated loudness and true peak."""
    import soundfile as sf
    ff = _ffmpeg()
    sr = 48000
    src = Path('/tmp/truesize_ln_pre.wav')
    pk = np.max(np.abs(mix)) + 1e-12
    if pk > 0.97:
        mix = mix * (0.97 / pk)
    sf.write(str(src), np.stack([mix, mix], 1), sr)
    af = f'loudnorm=I={i_lufs}:TP={tp}:LRA={lra}:print_format=json'
    r = subprocess.run([ff, '-hide_banner', '-i', str(src), '-af', af, '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    try:
        meas = json.loads(r[r.rfind('{'):r.rfind('}') + 1])
    except Exception:
        meas = {}
    af2 = (f'loudnorm=I={i_lufs}:TP={tp}:LRA={lra}:'
           f'measured_I={meas.get("input_i", i_lufs)}:'
           f'measured_LRA={meas.get("input_lra", lra)}:'
           f'measured_TP={meas.get("input_tp", tp)}:'
           f'measured_thresh={meas.get("input_thresh", -24)}:'
           f'offset={meas.get("target_offset", 0)}:linear=true:print_format=json')
    subprocess.run([ff, '-hide_banner', '-y', '-i', str(src), '-af', af2,
                    '-ar', str(sr), '-ac', '1', str(dst)], check=True,
                   capture_output=True, text=True)
    out, _ = sf.read(str(dst))
    return np.asarray(out, np.float64), {'loudnorm': True, 'pre_I': meas.get('input_i'),
                                         'pre_TP': meas.get('input_tp')}


# ------------------------------------------------------------------ encode
def encode(dir_path: Path, cut: MotionCut, beats, fps, tag, f0, f1, out_mp4: Path,
           stills: list | None = None, spec: dict | None = None):
    r = renderer_for(cut, spec if spec is not None else cut.m)
    r.prepare([{'dur': b.dur} for b in beats])
    r.scenes_t = beats              # keep the exact timeline the segment expects
    ff = _ffmpeg()
    if stills:
        for t in stills:
            r.frame_at(t).save(dir_path / f'still_{t:05.2f}.png')
        return None
    cmd = [ff, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
           '-g', '60', '-threads', '1', '-x264-params', 'rc-lookahead=10:ref=1:bframes=2',
           '-movflags', '+faststart', str(out_mp4)]
    err = open(dir_path / f'ffmpeg_{tag}.log', 'wb')
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err)
    t_start = time.time()
    try:
        for i in range(f0, f1):
            img = r.frame_at(i / fps)
            proc.stdin.write(img.tobytes())
            if (i - f0) % 60 == 0:
                el = time.time() - t_start
                done = i - f0
                print(f'  [{tag}] frame {done}/{f1 - f0}  {el / max(1, done + 1):.2f}s/f', flush=True)
        proc.stdin.close()
    except BrokenPipeError:
        print(f'  [{tag}] ffmpeg closed the pipe early', flush=True)
    return proc.wait()


def prepare_episode(cut, spec, out_dir: Path, fps: int):
    """TTS → beat lengths → mix → timeline.json.  The picture is cut to the voice."""
    from . import audio as _a
    narrate = _a._narrate()
    import soundfile as sf

    out_dir.mkdir(parents=True, exist_ok=True)
    adir = out_dir / 'audio'
    adir.mkdir(parents=True, exist_ok=True)
    r = renderer_for(cut, spec)
    seed = r.prepare(None)
    starts, _ev = audio_plan(cut, seed)
    info = narrate.synthesize_lines(spec['lines'], adir, starts=starts,
                                    total=r.total(), audio_first=False)
    lines_meta = [{'text': s0['text'], 'dur': s0['b'] - s0['a']} for s0 in info['sentences']]
    beats = r.prepare(lines_meta)
    total = r.total()
    if spec.get('beats'):
        # the flight has to be over inside the first ~1.5 s; if a slow spoken
        # line or a long opening beat ever pushed the landing past that, say so
        # instead of shipping a hook that starts late
        land = float((spec.get('flight') or [0.0, 1.45])[1])
        if land > 1.6 or beats[0].dur < land:
            print(f'  warning: first beat {beats[0].dur:.2f}s does not hold the {land:.2f}s landing')
    print(f'[{cut.id}] {len(beats)} beats, {total:.2f}s  ('
          + ', '.join(f'{b.kind} {b.dur:.1f}s' for b in beats) + ')')
    mix_path, mix_info = build_audio(cut, beats, out_dir, total)
    (out_dir / 'timeline.json').write_text(json.dumps(
        {'cut': cut.id, 'episode': cut.episode, 'fps': fps, 'total': round(total, 3),
         'beats': [{'kind': b.kind, 't0': round(b.t0, 3), 't1': round(b.t1, 3),
                    'caption': b.caption, 'hi': b.hi} for b in beats],
         'lines': spec['lines'],
         'pair': {'base': cut.raw['base']['label'], 'over': cut.raw['over']['label'],
                  'ratio': round(cut.still.ratio(), 3),
                  'area_base': cut.still.area_base, 'area_over': cut.still.area_over},
         'audio': mix_info}, indent=1, ensure_ascii=False))
    print(f'  mix {mix_info.get("I")} LUFS / {mix_info.get("TP")} dBTP  '
          f'speech {mix_info.get("speech_s")}s ({float(mix_info.get("speech_ratio") or 0) * 100:.0f}%)')
    return beats, total, mix_info


def timeline_beats(out_dir: Path):
    tl = json.loads((out_dir / 'timeline.json').read_text())
    beats = [Beat(b['kind'], b['t0'], b['t1'], b['caption'], b.get('hi', ''), 0.1)
             for b in tl['beats']]
    return beats, tl


def render_segment(cut, spec, out_dir: Path, f0: int, f1: int, fps: int):
    beats, tl = timeline_beats(out_dir)
    out = out_dir / f'seg_{f0:04d}.mp4'
    rc = encode(out_dir, cut, beats, fps, f'{f0}-{f1}', f0, f1, out, spec=spec)
    return rc or 0


def finish_episode(cut, spec, out_dir: Path, dest: Path):
    beats, tl = timeline_beats(out_dir)
    fps = tl['fps']
    total = tl['total']
    n = int(round(total * fps))
    segs = sorted(out_dir.glob('seg_*.mp4'))
    if not segs:
        raise SystemExit('no segments to join')
    lst = out_dir / 'segments.txt'
    lst.write_text(''.join(f"file '{s0.name}'\n" for s0 in segs))
    mp4 = out_dir / f'{cut.id}.mp4'
    subprocess.run([_ffmpeg(), '-y', '-v', 'error', '-f', 'concat', '-safe', '0',
                    '-i', str(lst), '-c', 'copy', str(mp4)], check=True)
    mix = out_dir / 'audio' / 'mix.wav'
    final = out_dir / f'{cut.id}_av.mp4'
    subprocess.run([_ffmpeg(), '-y', '-v', 'error', '-i', str(mp4), '-i', str(mix),
                    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac',
                    '-b:a', '192k', '-ar', '48000', '-ac', '2', '-shortest',
                    '-movflags', '+faststart', str(final)], check=True)
    dur = probe_duration(final)
    ep_no = spec['episode'][:4]
    dest.mkdir(parents=True, exist_ok=True)
    shipped = dest / f'truesize_v5_{ep_no}.mp4'
    shipped.write_bytes(final.read_bytes())
    sheet = dest / f'truesize_v5_{ep_no}_sheet_0.4s.jpg'
    sheet_of(shipped, sheet)
    loud = measure(out_dir / 'audio' / 'mix.wav')
    out = {'cut': cut.id, 'mp4': str(shipped), 'sheet': str(sheet),
           'seconds': round(dur, 2), 'frames': n,
           'lufs': loud['I'], 'true_peak': loud['TP'],
           'streams': probe_streams(shipped)}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return out


def probe_duration(mp4: Path):
    """The box's `ffprobe` is a JSON-only build, so read its own shape."""
    r = subprocess.run(['ffprobe', str(mp4)], capture_output=True, text=True)
    try:
        return float(json.loads(r.stdout)['format']['duration'])
    except Exception:
        return 0.0


def probe_streams(mp4: Path):
    """`ffmpeg -i` is the check the delivery asks for: video + audio present."""
    r = subprocess.run([_ffmpeg(), '-hide_banner', '-i', str(mp4)], capture_output=True,
                       text=True)
    out = []
    for line in (r.stderr or '').splitlines():
        if 'Stream #' in line:
            out.append(line.split(']', 1)[-1].strip() if ']' in line else line.strip())
    return out


def sheet_of(mp4: Path, dest: Path, step=0.4, cols=6, tw=200):
    from . import qc
    frames, step = qc.extract_frames(mp4, mp4.parent / 'qc_frames', step)
    labels = [f'{i * step:.1f}s' for i in range(len(frames))]
    qc.contact_sheet(frames, dest, cols=cols, tw=tw, labels=labels)
    return dest, len(frames)


def cut_id_for(episode: str) -> str:
    """`render.py --style v5 --episode ep01_greenland_africa` → `v5m_ep01`."""
    for cid, cut in load_motion_cuts().items():
        if cut.episode == episode:
            return cid
    raise SystemExit(f'no v5 motion cut for episode {episode!r}')


def load_motion_cuts():
    stills = {c['id']: c for c in json.loads(V5_SPEC.read_text(encoding='utf-8'))['cuts']}
    doc = json.loads(SPEC.read_text(encoding='utf-8'))
    out = {}
    for m in doc['cuts']:
        raw = dict(stills[m['cut']])
        raw.update(m.get('override') or {})
        out[m['id']] = MotionCut(Cut(raw), dict(doc, **m))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description='Render True Size v5 motion cuts.')
    ap.add_argument('--episode', default='')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--stills', default='')
    ap.add_argument('--fps', type=int, default=0)
    ap.add_argument('--dest', default='/workspace/downloads')
    ap.add_argument('--prepare', action='store_true')
    ap.add_argument('--segment', default='')
    ap.add_argument('--finish', action='store_true')
    ap.add_argument('--from-frame', type=int, default=-1)
    ap.add_argument('--to-frame', type=int, default=-1)
    args = ap.parse_args(argv)

    _ffmpeg()
    cuts = load_motion_cuts()
    ids = list(cuts) if args.all else ([args.episode] if args.episode else [])
    if not ids:
        raise SystemExit('need --episode <cut id> or --all')
    dest = Path(args.dest)
    results = []
    for cid in ids:
        cut = cuts[cid]
        spec = cut.m
        fps = args.fps or int(spec.get('fps', 30))
        out_dir = OUT / cid
        if args.stills:
            r = renderer_for(cut, spec)
            r.prepare(None)
            out_dir.mkdir(parents=True, exist_ok=True)
            for t in [float(x) for x in args.stills.split(',') if x.strip()]:
                p = out_dir / f'still_{t:05.2f}.png'
                r.frame_at(t).save(p)
                print(p)
            continue
        if args.prepare:
            prepare_episode(cut, spec, out_dir, fps)
            continue
        if args.segment:
            f0, f1 = [int(v) for v in args.segment.split(':')]
            render_segment(cut, spec, out_dir, f0, f1, fps)
            print(f'  segment {f0}:{f1} done')
            continue
        if args.finish:
            results.append(finish_episode(cut, spec, out_dir, dest))
            continue
        # one-shot: everything, in order
        beats, total, _info = prepare_episode(cut, spec, out_dir, fps)
        n = int(round(total * fps))
        a = args.from_frame if args.from_frame >= 0 else 0
        b = args.to_frame if args.to_frame >= 0 else n
        render_segment(cut, spec, out_dir, a, b, fps)
        results.append(finish_episode(cut, spec, out_dir, dest))
    if results:
        print(json.dumps(results, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
