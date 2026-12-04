"""Base imagery for the true-size format: one plate per projection, one grade.

The archive already ships a 4096 px Mercator Natural Earth II plate
(`data/basemap_cache/merc_NE2_LR_LC_SR_W_4096.jpg`, public domain) — that is the
"phone map" every viewer knows, so it is also the honest thing to show in the
first two beats, before the correction. For the equal-area beats the same plate
is re-projected once into Equal Earth space (`build_ee`), pixel by pixel through
`projection.equal_earth_inv`; the result is cached as
`data/basemap_cache/truesize/ee_ne2_<width>.jpg` together with the km extent, so
a render only ever crops and resizes (C speed) and never re-projects.

`grade()` is the house look: deep navy ocean with the bathymetry still readable,
warm relief on land, a soft S-curve. It is applied once, at bake time, to both
plates — that matters: the whole point of the format is that the *only* thing
that changes between the two beats is the projection.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from .projection import R_KM, equal_earth_inv, mercator, mercator_inv

ROOT = Path(__file__).resolve().parents[1]                       # ggt_template/
MERC = ROOT / 'data' / 'basemap_cache' / 'merc_NE2_LR_LC_SR_W_4096.jpg'
CACHE = ROOT / 'data' / 'basemap_cache' / 'truesize'
EE_WIDTH = 6000

OCEAN_DEEP = (9, 24, 44)
OCEAN_SHELF = (26, 62, 96)
_BG = OCEAN_DEEP          # Plate.crop fill: must equal the pad's outer row
LAND_WARM = (232, 214, 180)
LAND_OLIVE = (150, 158, 112)


def _srgb(x):
    return np.clip(x, 0, 255).astype(np.uint8)


def grade(rgb: np.ndarray, band: int = 384) -> np.ndarray:
    """House grade: navy sea, warm land, gentle contrast. Input/output uint8.

    Runs in row bands — the box is small (2 vCPU / 4 GB) and a 4096² plate as
    float32 plus its temporaries does not fit in one go.
    """
    h = rgb.shape[0]
    out = np.empty_like(rgb)
    for r0 in range(0, h, band):
        out[r0:r0 + band] = _grade_band(rgb[r0:r0 + band])
    return out


def _grade_band(rgb: np.ndarray) -> np.ndarray:
    a = rgb.astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    ocean = ((b > r + 10) & (g > r + 2)) | ((lum < 78) & (b + 8 >= r))
    out = a.copy()

    # --- sea: map luminance onto a navy ramp so trenches/shelves still read
    t = np.clip((lum - 60.0) / 120.0, 0, 1)[..., None]
    ramp = np.asarray(OCEAN_DEEP, np.float32) * (1 - t) + np.asarray(OCEAN_SHELF, np.float32) * t
    sea = 0.18 * a + 0.82 * ramp
    out[ocean] = sea[ocean]

    # --- land: pull the pastel toward warm relief, keep the hillshade
    ol = lum[..., None]
    warm = np.asarray(LAND_OLIVE, np.float32) * (1 - np.clip((ol - 150) / 90.0, 0, 1))
    warm = warm + np.asarray(LAND_WARM, np.float32) * np.clip((ol - 150) / 90.0, 0, 1)
    land = 0.55 * a + 0.45 * warm + (ol - 190.0) * 0.35
    out[~ocean] = land[~ocean]

    # --- S-curve + a touch of saturation on land only
    x = np.clip(out / 255.0, 0, 1)
    x = x * x * (3 - 2 * x) * 0.35 + x * 0.65
    return _srgb(x * 255.0)


def merc_plate():
    """Raw Mercator NE2 plate (ungraded)."""
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(MERC).convert('RGB')
    im.load()
    return im


def build_merc(force: bool = False) -> dict:
    """Grade the Mercator plate once and cache it."""
    CACHE.mkdir(parents=True, exist_ok=True)
    out_path = CACHE / 'merc_ne2_graded.jpg'
    meta_path = CACHE / 'merc_ne2_graded.json'
    src = merc_plate()
    meta = dict(file=str(out_path.relative_to(ROOT)), w=src.size[0], h=src.size[1] + 4,
                x0=-np.pi * R_KM, x1=np.pi * R_KM,
                y0=-np.pi * R_KM * (src.size[1] + 4) / src.size[1],
                y1=np.pi * R_KM * (src.size[1] + 4) / src.size[1],
                km_per_px=2 * np.pi * R_KM / src.size[0])
    if out_path.is_file() and not force:
        return meta
    graded = Image.fromarray(grade(np.asarray(src, dtype=np.uint8)))
    # the NE2 mercator plate carries a faint tile seam every 30°; a 0.7 px
    # blur before the sharpen removes it without touching the coastline
    graded = graded.filter(ImageFilter.GaussianBlur(0.7))\
                   .filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=1))
    graded = Image.fromarray(np.concatenate([
        np.asarray(graded, np.uint8)[:2][::-1],
        np.asarray(graded, np.uint8),
        np.asarray(graded, np.uint8)[-2:][::-1]], axis=0)).filter(ImageFilter.GaussianBlur(0.4))
    graded.save(out_path, quality=90, subsampling=1)
    meta_path.write_text(json.dumps(meta, indent=1))
    return meta


def build_ee(width: int = EE_WIDTH, force: bool = False) -> dict:
    """Re-project the Mercator plate into Equal Earth and cache it.

    Returns `{'file', 'w', 'h', 'x0', 'x1', 'y0', 'y1', 'km_per_px'}` where the
    extents are in projection km. Sampling is nearest-neighbour on the source
    plate plus a small unsharp pass — the source is 4096 px wide, so any
    interpolation that invents detail here is wasted work.
    """
    src = merc_plate()
    sw, sh = src.size
    s = np.asarray(src, dtype=np.uint8)

    # Equal Earth extent (lon ±180, lat ±90).
    from .projection import equal_earth
    x_edge, _ = equal_earth(180.0, 0.0)
    _, y_edge = equal_earth(0.0, 90.0)
    x1, y1 = float(np.max(np.abs(x_edge))), float(np.max(np.abs(y_edge)))
    h = int(round(width * (2 * y1) / (2 * x1) / 2.0)) * 2

    CACHE.mkdir(parents=True, exist_ok=True)
    out_path = CACHE / f'ee_ne2_{width}.jpg'
    meta_path = CACHE / f'ee_ne2_{width}.json'
    meta = dict(file=str(out_path.relative_to(ROOT)), w=width, h=h,
                x0=-x1, x1=x1, y0=-y1, y1=y1, km_per_px=2 * x1 / width,
                source=str(MERC.relative_to(ROOT)))
    if out_path.is_file() and meta_path.is_file() and not force:
        try:
            old = json.loads(meta_path.read_text())
            if old.get('w') == width and old.get('source') == str(MERC.relative_to(ROOT)):
                return old
        except Exception:                                            # noqa: BLE001
            pass

    xs = np.linspace(-x1, x1, width, dtype=np.float64)
    ys = np.linspace(y1, -y1, h, dtype=np.float64)
    out = np.zeros((h, width, 3), np.uint8)
    for r0 in range(0, h, 128):
        yy = ys[r0:r0 + 128]
        XX, YY = np.meshgrid(xs, yy)
        lon, lat = equal_earth_inv(XX, YY)
        mx, my = mercator(lon, lat, radius=R_KM)
        px = np.clip(((mx / R_KM + np.pi) / (2 * np.pi) * sw).astype(np.int32), 0, sw - 1)
        py = np.clip(((np.pi - my / R_KM) / (2 * np.pi) * sh).astype(np.int32), 0, sh - 1)
        out[r0:r0 + len(yy)] = s[py, px]
    # The Mercator source stops at ±85.05°, so every row above that samples the
    # same clamped row and would end as a flat band with a hard seam. Turn the
    # cap into a gentle gradient instead.
    lats = equal_earth_inv(np.zeros_like(ys), ys)[1]
    for sign in (1, -1):
        idx = np.where(sign * lats > 85.0)[0]
        if len(idx) == 0:
            continue
        if sign > 0:
            edge = int(idx.max()) + 1
            for i in idx:
                src = min(h - 1, 2 * edge - 1 - i)
                out[i] = (out[src] * 0.94).astype(np.uint8)
        else:
            edge = int(idx.min()) - 1
            for i in idx:
                src = max(0, 2 * edge + 1 - i)
                out[i] = (out[src] * 0.94).astype(np.uint8)
    # Near the poles a Mercator source has almost no longitude resolution, so
    # the sampled rows come out as hard horizontal streaks (and JPEG noise is
    # stretched into lines). Smooth them along the row: it is ice and open water
    # up there, nothing the format ever measures.
    dark = np.abs(lats) > 60.0
    if dark.any():
        from scipy.ndimage import gaussian_filter
        base = gaussian_filter(out.astype(np.float32), sigma=(7.0, 1.2, 0), mode='nearest')
        w = np.clip((np.abs(lats) - 60.0) / 8.0, 0, 1)[:, None, None]
        out = (out.astype(np.float32) * (1 - w) + base * w).astype(np.uint8)
    # Above 81.5° the Mercator source has nothing but a smeared ice edge; fade it
    # to deep water so the top of the plate is polar night, not a white bar.
    w = np.clip((np.abs(lats) - 80.0) / 7.0, 0, 1)[:, None, None].astype(np.float32)
    out = (out.astype(np.float32) * (1 - w) + np.asarray(OCEAN_DEEP, np.float32) * w).astype(np.uint8)
    # Held-back polar ice: the NE2 Arctic/Antarctic ice is near-white, and a
    # white flag drape (Russia's top band, Greenland's field) disappears into
    # it. Take ~20 % off the ice above 68° so the drape always reads brighter
    # than the ground - the ice is not something this format measures.
    ice = 1.0 - 0.20 * np.clip((np.abs(lats) - 68.0) / 12.0, 0, 1)[:, None, None]
    out = (out.astype(np.float32) * ice).astype(np.uint8)
    im = Image.fromarray(grade(out)).filter(ImageFilter.UnsharpMask(radius=2.2, percent=70, threshold=2))

    # A 9:16 frame is 1.78× taller than it is wide, so a legible Africa-scale
    # window runs past the poles. Pad with the ocean colour and feather the seam
    # instead of letting the plate end as a straight line mid-frame.
    pad = int(round(h * 0.42))
    body = np.asarray(im, dtype=np.uint8)
    # A 9:16 frame showing mid-latitudes is taller than the world, so the plate
    # has to be tall too. Continue the edge row into open ocean: the row is
    # blurred across the width and then carried into deep water over the whole
    # pad, so there is no straight seam where the map ends (the old 260-row
    # feather showed up as a hard horizontal line at wide cameras).
    from scipy.ndimage import gaussian_filter
    deep = np.asarray(OCEAN_DEEP, np.float32)
    top_src = np.repeat(body[:1].astype(np.float32), pad, axis=0)
    bot_src = np.repeat(body[-1:].astype(np.float32), pad, axis=0)
    top = gaussian_filter(top_src, sigma=(0.0, width * 0.006, 0), mode='nearest')
    bot = gaussian_filter(bot_src, sigma=(0.0, width * 0.006, 0), mode='nearest')
    wtop = np.linspace(1.0, 0.0, pad, dtype=np.float32)[:, None, None] ** 2.0
    wbot = np.linspace(0.0, 1.0, pad, dtype=np.float32)[:, None, None] ** 2.0
    top = top * (1 - wtop) + deep * wtop
    bot = bot * (1 - wbot) + deep * wbot
    side = int(round(width * 0.02))
    body = np.concatenate([body[:, :1].repeat(side, 1), body, body[:, -1:].repeat(side, 1)], axis=1)
    top = np.concatenate([top[:, :1].repeat(side, 1), top, top[:, -1:].repeat(side, 1)], axis=1)
    bot = np.concatenate([bot[:, :1].repeat(side, 1), bot, bot[:, -1:].repeat(side, 1)], axis=1)
    canvas = Image.fromarray(np.clip(np.concatenate([top, body.astype(np.float32), bot]), 0, 255).astype(np.uint8))
    meta['x0'] -= side * meta['km_per_px']
    meta['x1'] += side * meta['km_per_px']
    canvas.save(out_path, quality=88, subsampling=1)
    meta.update(h=h + 2 * pad, y0=meta['y0'] - pad * meta['km_per_px'],
                y1=meta['y1'] + pad * meta['km_per_px'])
    meta_path.write_text(json.dumps(meta, indent=1))
    return meta


class Plate:
    """A graded plate with a km extent, cropped by camera."""

    def __init__(self, path: Path, x0, y0, x1, y1, proj):
        Image.MAX_IMAGE_PIXELS = None
        self.img = Image.open(path).convert('RGB')
        self.img.load()
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.proj = proj

    @classmethod
    def equal_area(cls, width: int = EE_WIDTH):
        meta = build_ee(width)
        p = cls(ROOT / meta['file'], meta['x0'], meta['y0'], meta['x1'], meta['y1'], 'ee')
        p.meta = meta
        return p

    @classmethod
    def mercator(cls):
        meta = build_merc()
        return cls(ROOT / meta['file'], meta['x0'], meta['y0'], meta['x1'], meta['y1'], 'merc')

    def px_per_km(self):
        return self.img.size[0] / (self.x1 - self.x0)

    def crop(self, cx_km, cy_km, km_per_px, size, supersample=1):
        """Crop a `size` (w,h) window centred on (cx_km, cy_km).

        The requested box may run past the plate at a world-scale camera, so the
        plate is only sampled where it exists and the rest is filled with the
        ocean colour — no full-resolution intermediate is ever allocated (a
        13,000 km wide frame would otherwise ask for a 14k × 25k image).
        """
        w, h = size
        p = self.px_per_km()
        want_w = w * km_per_px * p * supersample      # in plate px
        want_h = h * km_per_px * p * supersample
        left = self.img.size[0] / 2 + cx_km * p - want_w / 2
        top = self.img.size[1] / 2 - cy_km * p - want_h / 2
        out = Image.new('RGB', (w * supersample, h * supersample), _BG)
        ix0 = max(0.0, left)
        iy0 = max(0.0, top)
        ix1 = min(float(self.img.size[0]), left + want_w)
        iy1 = min(float(self.img.size[1]), top + want_h)
        if ix1 > ix0 and iy1 > iy0:
            fx = (w * supersample) / max(1e-9, want_w)
            fy = (h * supersample) / max(1e-9, want_h)
            dx0 = int(round((ix0 - left) * fx))
            dy0 = int(round((iy0 - top) * fy))
            dx1 = int(round((ix1 - left) * fx))
            dy1 = int(round((iy1 - top) * fy))
            box = (int(round(ix0)), int(round(iy0)), int(round(ix1)), int(round(iy1)))
            piece = self.img.crop(box)
            if dx1 > dx0 and dy1 > dy0:
                piece = piece.resize((dx1 - dx0, dy1 - dy0), Image.BICUBIC)
                # Feather any side that stops inside the output: at wide cameras
                # the plate ends mid-frame, and a hard cut there reads as a
                # straight horizon line across the shot.
                arr = np.asarray(piece, dtype=np.float32)
                ph, pw = arr.shape[:2]
                bg = np.asarray(_BG, np.float32)
                band = 170

                def _ramp(n, up):
                    t = np.linspace(0, 1, n) if up else np.linspace(1, 0, n)
                    return t ** 1.3

                oy = w * supersample, h * supersample
                if dy0 > 0 and ph:
                    n = min(band, ph)
                    r = _ramp(n, True)[:, None, None]
                    arr[:n] = arr[:n] * r + bg * (1 - r)
                if dy1 < oy[1] and ph:
                    n = min(band, ph)
                    r = _ramp(n, False)[:, None, None]
                    arr[ph - n:] = arr[ph - n:] * r + bg * (1 - r)
                if dx0 > 0 and pw:
                    n = min(band, pw)
                    r = _ramp(n, True)[None, :, None]
                    arr[:, :n] = arr[:, :n] * r + bg * (1 - r)
                if dx1 < oy[0] and pw:
                    n = min(band, pw)
                    r = _ramp(n, False)[None, :, None]
                    arr[:, pw - n:] = arr[:, pw - n:] * r + bg * (1 - r)
                piece = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
                out.paste(piece, (dx0, dy0))
        if supersample > 1:
            out = out.resize((w, h), Image.LANCZOS)
        return out


def bake_all(width: int = EE_WIDTH):
    """Build both plates in one process, one at a time (the box has 4 GB)."""
    import gc
    meta = build_merc()
    gc.collect()
    meta_ee = build_ee(width)
    gc.collect()
    return {'merc': meta, 'ee': meta_ee}


if __name__ == '__main__':
    print(json.dumps(bake_all(), indent=1))
