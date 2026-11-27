"""Per-ref basemap styles from Natural Earth vectors (+ optional BM grain).

Parchment (Brazil flow refs): measured land/ocean fills, a thin coast stroke,
and optional Blue Marble luminance grain. Land comes from NE 50m or 110m
(plus lakes punched out). The same rasters feed coastline edge-IoU.

Sources are public domain (Natural Earth; NASA Blue Marble grain).
"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .core import W, H, MERC_W, wx, wy, build_mercator

try:  # host-resolved NE vectors and scratch dir
    from ..paths import NE_DIR as _NE_DIR, CACHE_DIR as _CACHE_DIR
except Exception:
    try:  # imported as `modules.basemap_style` (make_episode.py sys.path)
        from paths import NE_DIR as _NE_DIR, CACHE_DIR as _CACHE_DIR
    except Exception:
        _NE_DIR, _CACHE_DIR = None, None
NE_DIR = Path(_NE_DIR) if _NE_DIR else Path('/tmp/ne')
# A missing scratch dir used to raise on import and made every plate preset
# unreachable from make_episode.py (only the parchment path was ever wired).
CACHE_DIR = Path(_CACHE_DIR) if _CACHE_DIR else Path(__file__).resolve().parents[1] / 'data' / 'basemap_cache'
CACHE_DIR.mkdir(parents=True, exist_ok=True)
# Pinned 4096-px merc rasters so parchment survives /tmp wipes and
# matches the approved flow stills without a local NE download.
PIN_DIR = Path(__file__).resolve().parents[1] / 'data' / 'basemap_cache'

# Identified Brazil parchment source (see HARVEST_SPEC): Natural Earth II
# (Tom Patterson / NACIS), public domain. Prefer the no-drainage variant;
# the _DR file draws rivers that the Brazil refs do not show.
NE2_NODR = Path('/tmp/ne_rasters/NE2_LR_LC_SR_W.tif')
NE2_DR = Path('/tmp/ne_rasters/NE2_LR_LC_SR_W_DR.tif')
NE2_HR_DR = Path('/workspace/research/basemap/NE2_HR_LC_SR_W_DR.tif')

# Resolutions we ship. 10m is too detailed vs the illustrated Brazil refs.
LAND_SHP = {
    '110m': NE_DIR / 'ne_110m_land.shp',
    '50m': NE_DIR / 'ne_50m_land.shp',
}
LAKE_SHP = {
    '110m': NE_DIR / 'ne_110m_lakes.shp',
    '50m': NE_DIR / 'ne_50m_lakes.shp',
}


# Selectable basemap presets. Parchment is situational — never the implicit default.
# Clouds (CloudVignette) and ColorGrade stay independent toggles.
# 2026-11-15: the recent reference Shorts swap the plate itself mid-video —
# flat sand (dingo t≈0:22), sepia archive map (New Orleans t≈0:28) and a
# blueprint grid (Congress t≈0:21). Those three are plate presets now.
BASEMAP_STYLES = ('parchment', 'satellite', 'clean_vector', 'mute',
                  'sand', 'sepia', 'blueprint', 'dark')

# Playlist / story-type → default style. Episodes may override per beat.
STORY_BASEMAP = {
    'history': 'parchment',
    'exploration': 'parchment',
    'age_of_discovery': 'parchment',
    'old_empires': 'parchment',
    'infrastructure': 'satellite',
    'military': 'satellite',
    'terrain': 'satellite',
    'data': 'mute',
    'borders': 'clean_vector',
    'people': 'mute',
}


def default_basemap_for(story_type, fallback='satellite'):
    """Return the preset for a playlist/story type. Unknown types → satellite."""
    key = str(story_type or '').strip().lower().replace(' ', '_').replace('-', '_')
    aliases = {
        'clean': 'clean_vector',
        'vector': 'clean_vector',
        'sat': 'satellite',
        'discovery': 'parchment',
        'empire': 'parchment',
        'empires': 'parchment',
        'old_empire': 'parchment',
        'modern_infrastructure': 'satellite',
        'border': 'clean_vector',
    }
    if key in BASEMAP_STYLES:
        return key
    if key in aliases:
        mapped = aliases[key]
        return mapped if mapped in STORY_BASEMAP.values() or mapped in BASEMAP_STYLES else fallback
    return STORY_BASEMAP.get(key, aliases.get(key, fallback))


def _read_rings(shp: Path):
    import shapefile
    if not Path(shp).is_file():
        return []
    reader = shapefile.Reader(str(shp))
    rings = []
    for s in reader.iterShapes():
        pts = s.points
        parts = list(s.parts) + [len(pts)]
        for a, b in zip(parts, parts[1:]):
            ring = pts[a:b]
            if len(ring) >= 4:
                rings.append(ring)
    return rings


def _draw_rings(draw: ImageDraw.ImageDraw, rings, fill, mw: int, simplify_deg: float = 0.0):
    if simplify_deg > 0:
        try:
            from shapely.geometry import Polygon
            from shapely.validation import make_valid
        except Exception:
            Polygon = None
        if Polygon is not None:
            simplified = []
            for ring in rings:
                try:
                    poly = make_valid(Polygon(ring))
                    poly = poly.simplify(simplify_deg, preserve_topology=True)
                    if poly.is_empty:
                        continue
                    geoms = [poly] if poly.geom_type == 'Polygon' else list(getattr(poly, 'geoms', []))
                    for g in geoms:
                        if g.is_empty or g.geom_type != 'Polygon':
                            continue
                        coords = list(g.exterior.coords)
                        if len(coords) >= 4:
                            simplified.append(coords)
                except Exception:
                    simplified.append(ring)
            rings = simplified
    for ring in rings:
        for dlon in (-360.0, 0.0, 360.0):
            xs, ys = [], []
            ok = False
            for lon, lat in ring:
                x = wx(lon + dlon, mw)
                y = wy(lat, mw)
                xs.append(x)
                ys.append(y)
                if -80 <= x <= mw + 80 and -80 <= y <= mw + 80:
                    ok = True
            if not ok or max(xs) < 0 or min(xs) > mw:
                continue
            draw.polygon(list(zip(xs, ys)), fill=fill)


@lru_cache(maxsize=8)
def land_mercator(res: str = '50m', simplify_deg: float = 0.0, mw: int = MERC_W):
    """4096 mercator uint8 land mask (255 = land). Cached on disk."""
    key = f'land_{res}_s{simplify_deg:.3f}_{mw}'
    for cache in (PIN_DIR / f'{key}.png', CACHE_DIR / f'{key}.png'):
        if cache.is_file():
            return np.asarray(Image.open(cache).convert('L'))
    shp = LAND_SHP.get(res)
    if shp is None or not shp.is_file():
        raise FileNotFoundError(f'Natural Earth land shapefile missing for {res}: {shp}')
    im = Image.new('L', (mw, mw), 0)
    d = ImageDraw.Draw(im)
    _draw_rings(d, _read_rings(shp), 255, mw, simplify_deg=simplify_deg)
    lake = LAKE_SHP.get(res)
    if lake is not None and lake.is_file():
        _draw_rings(d, _read_rings(lake), 0, mw, simplify_deg=simplify_deg)
    im.save(cache)
    return np.asarray(im)


def smooth_land_mask(mask, method: str = 'offset', d: float = 0.0):
    """Soften a boolean land mask without warping camera or geography.

    This is a style property (illustrated coasts are smoother than NE 50m),
    not a registration warp. Methods:

    - ``offset``: signed buffer in mask pixels (d > 0 dilates, d < 0 erodes).
    - ``gauss``: Gaussian blur with sigma=|d|, re-threshold at 0.5.
    - ``close``: buffer(+d).buffer(-d) (morphological close).
    - ``open``: buffer(-d).buffer(+d).
    - ``openclose``: open then close.

    ``d`` is in mask pixels (screen pixels when the mask is a frame crop).
    Pick ``d`` by minimising chamfer to the paired ref and record it.
    """
    import numpy as _np
    from PIL import Image as _Im, ImageFilter as _IF
    out = _np.asarray(mask, dtype=bool)
    d = float(d)
    method = (method or 'offset').lower()
    if method in ('none', '') or (method != 'offset' and abs(d) < 1e-6) or (
            method == 'offset' and int(round(abs(d))) <= 0):
        return out
    if method == 'offset':
        from scipy.ndimage import binary_dilation, binary_erosion
        k = int(round(abs(d)))
        return binary_dilation(out, iterations=k) if d > 0 else binary_erosion(out, iterations=k)
    if method == 'gauss':
        from scipy.ndimage import gaussian_filter
        return gaussian_filter(out.astype(_np.float32), sigma=abs(d)) >= 0.5
    k = max(3, int(round(abs(d))) * 2 + 1)
    im = _Im.fromarray(out.astype(_np.uint8) * 255, 'L')
    if method == 'close':
        im = im.filter(_IF.MaxFilter(k)).filter(_IF.MinFilter(k))
    elif method == 'open':
        im = im.filter(_IF.MinFilter(k)).filter(_IF.MaxFilter(k))
    elif method == 'openclose':
        im = (im.filter(_IF.MinFilter(k)).filter(_IF.MaxFilter(k))
                .filter(_IF.MaxFilter(k)).filter(_IF.MinFilter(k)))
    else:
        raise ValueError(f'unknown land-smooth method: {method}')
    return _np.asarray(im) > 127


def crop_land_mask(cam, scale: float = 0.5, res: str = '50m', simplify_deg: float = 0.0):
    """Boolean land mask at (H*scale) x (W*scale), sampled like screen_ocean_mask."""
    merc = land_mercator(res, simplify_deg)
    hw, hh = int(W * scale), int(H * scale)
    xs = (np.arange(hw) + 0.5) / scale
    ys = (np.arange(hh) + 0.5) / scale
    XX, YY = np.meshgrid(xs, ys)
    if abs(getattr(cam, 'rot', 0) or 0) > 1e-4:
        cx, cy = W / 2.0, H / 2.0
        a = -np.radians(cam.rot)
        dx, dy = XX - cx, YY - cy
        XX = cx + dx * np.cos(a) - dy * np.sin(a)
        YY = cy + dx * np.sin(a) + dy * np.cos(a)
    from .core import CROP_MODE, axis_k
    if CROP_MODE.get() == 'legacy_a':
        # Isotropic k, but wrap X so the dateline column is not repeated
        # as a smeared land stripe (flow t4 Kamchatka edge).
        X = cam.Xc + (XX - W / 2.0) * cam.k
        Y = cam.Yc + (YY - H / 2.0) * cam.k
        ix = np.mod(np.round(X).astype(np.int64), merc.shape[1]).astype(np.int32)
    else:
        kx, ky = axis_k(cam)
        X = cam.Xc + (XX - W / 2.0) * kx
        Y = cam.Yc + (YY - H / 2.0) * ky
        # Periodic in X so Pacific-centred cameras wrap the dateline.
        ix = np.mod(np.round(X).astype(np.int64), merc.shape[1]).astype(np.int32)
    iy = np.clip(np.round(Y).astype(np.int32), 0, merc.shape[0] - 1)
    return merc[iy, ix] > 127


@lru_cache(maxsize=6)
def _land_field_blurred(res: str = '50m', simplify_deg: float = 0.0,
                        radius_px: float = 1.0):
    """Land raster as a blurred 0–1 field (cached): smooths plate coastlines."""
    m = land_mercator(res, simplify_deg).astype(np.uint8)
    im = Image.fromarray(m, 'L').filter(ImageFilter.GaussianBlur(float(radius_px)))
    return np.asarray(im, np.float32) / 255.0


# --------------------------------------------------------------------------- #
# High-resolution land field (Natural Earth 10m vectors, rasterised per frame)
# --------------------------------------------------------------------------- #
# The plates sample a fixed 4096-px world mask. At a 2-4° camera one mask pixel
# covers 30-80 screen pixels, so an island is a blob and a strait closes up: on
# the Diomede blueprint plate the two islands the story is *about* disappeared
# entirely, and the sand/dark/sepia coasts read as puffy rubber shapes. Above a
# small zoom threshold the mask is therefore rasterised from the 10m admin-0
# polygons directly at frame resolution (2× supersampled, LANCZOS-reduced for an
# anti-aliased coast). The world-scale path keeps the cached raster, which is
# both faster and already finer than the frame.
RING_10M: dict = {}
LAND_ZOOM_K = 0.42      # merc px per screen px below which the vector path wins


def _ne10_land_rings():
    """Mercator rings of the 10m land polygons (+ bounding boxes), cached."""
    if 'r' in RING_10M:
        return RING_10M['r']
    shp = None
    for cand in (NE_DIR / 'ne_10m_land.shp',
                 NE_DIR / 'ne_10m_admin_0_countries.shp'):
        if Path(cand).is_file():
            shp = Path(cand)
            break
    if shp is None:
        RING_10M['r'] = None
        return None
    mw = float(MERC_W)
    out = []
    for ring in _read_rings(shp):
        lon = np.array([p[0] for p in ring], np.float64)
        lat = np.array([p[1] for p in ring], np.float64)
        if float(lon.max() - lon.min()) > 180.0:
            # a ring that straddles ±180 (Russia, Fiji, Antarctica) is unwrapped
            # so it rasterises as one polygon instead of a band across the world
            lon = np.degrees(np.unwrap(np.radians(lon)))
        xs = (lon + 180.0) / 360.0 * mw
        r = np.radians(np.clip(lat, -85.0, 85.0))
        ys = (1.0 - np.log(np.tan(r) + 1.0 / np.cos(r)) / np.pi) / 2.0 * mw
        out.append((xs, ys, float(xs.min()), float(xs.max()),
                    float(ys.min()), float(ys.max())))
    RING_10M['r'] = out
    return out


def _merc_to_screen(cam, xs, ys):
    """Inverse of the mask sampler: mercator px → screen px (rotation included)."""
    from .core import CROP_MODE, axis_k
    if CROP_MODE.get() == 'legacy_a':
        sx = (xs - cam.Xc) / cam.k + W / 2.0
        sy = (ys - cam.Yc) / cam.k + H / 2.0
    else:
        kx, ky = axis_k(cam)
        sx = (xs - cam.Xc) / kx + W / 2.0
        sy = (ys - cam.Yc) / ky + H / 2.0
    rot = float(getattr(cam, 'rot', 0.0) or 0.0)
    if abs(rot) > 1e-4:
        a = math.radians(rot)
        cx, cy = W / 2.0, H / 2.0
        ddx, ddy = sx - cx, sy - cy
        sx = cx + ddx * math.cos(a) - ddy * math.sin(a)
        sy = cy + ddx * math.sin(a) + ddy * math.cos(a)
    return sx, sy


def land_field_vector(cam, scale: float = 1.0, ss: int = 2, pad: float = 8.0):
    """Anti-aliased 0–1 land field at frame resolution from 10m polygons.

    ``scale`` matches `crop_land_mask_smooth` (0.5 = half frame). Returns None
    when the 10m vectors are unavailable so callers can fall back to the raster.
    """
    rings = _ne10_land_rings()
    if not rings:
        return None
    hw, hh = int(round(W * scale)), int(round(H * scale))
    s2 = int(ss)
    im = Image.new('L', (hw * s2, hh * s2), 0)
    d = ImageDraw.Draw(im)
    kx, ky = (float(getattr(cam, 'k', 1.0) or 1.0),) * 2
    try:
        from .core import axis_k
        kx, ky = axis_k(cam)
    except Exception:
        pass
    period = float(MERC_W)
    drawn = 0
    for xs, ys, x0, x1, y0, y1 in rings:
        for shift in (0.0, -period, period):
            cx0 = (x0 + shift - cam.Xc) / kx + W / 2.0
            cx1 = (x1 + shift - cam.Xc) / kx + W / 2.0
            cy0 = (y0 - cam.Yc) / ky + H / 2.0
            cy1 = (y1 - cam.Yc) / ky + H / 2.0
            lo_x, hi_x = min(cx0, cx1), max(cx0, cx1)
            lo_y, hi_y = min(cy0, cy1), max(cy0, cy1)
            if hi_x < -pad or lo_x > W + pad or hi_y < -pad or lo_y > H + pad:
                continue
            sx, sy = _merc_to_screen(cam, xs + shift, ys)
            pts = list(zip((sx * scale * s2).tolist(), (sy * scale * s2).tolist()))
            if len(pts) >= 3:
                d.polygon(pts, fill=255)
                drawn += 1
    if not drawn:
        return np.zeros((hh, hw), np.float32)
    im = im.resize((hw, hh), Image.LANCZOS) if s2 != 1 else im
    return np.asarray(im, np.float32) / 255.0


def land_field_for(cam, scale: float = 1.0, res: str = '50m',
                   simplify_deg: float = 0.0, blur: float = None):
    """Land as an anti-aliased 0–1 field: 10m vectors when zoomed, raster else."""
    k = abs(float(getattr(cam, 'k', 1.0) or 1.0))
    if k < LAND_ZOOM_K:
        f = land_field_vector(cam, scale=scale)
        if f is not None:
            return f
    m = crop_land_mask_smooth(cam, scale=scale, res=res,
                              simplify_deg=simplify_deg, blur=blur)
    return m.astype(np.float32)


def shelf_field(field, radius_px: float = 26.0):
    """Distance-falloff glow inside the sea next to the coast (0–1).

    The reference plate is not a flat fill: water lightens for ~1–3 % of the
    frame width along every coast (the shallow shelf), which is what gives the
    sea its depth and separates land from water at a glance.
    """
    land = (np.asarray(field, np.float32) > 0.5)
    if not land.any():
        return np.zeros(np.asarray(field).shape, np.float32)
    try:
        from scipy.ndimage import distance_transform_edt
        dist = distance_transform_edt(~land)
    except Exception:
        return np.zeros(np.asarray(field).shape, np.float32)
    r = max(1.0, float(radius_px))
    return np.clip(1.0 - dist / r, 0.0, 1.0) ** 1.6


def coast_field(field, px: float = 2.0):
    """1 on the coastline band (half-width `px`), 0 elsewhere — anti-aliased ink.

    Uses the distance to the land/sea boundary rather than a threshold on the
    anti-aliased field: the rasterised field is only 1–2 px wide at its edge, so
    a threshold band peaked at 0.46 and the ink line was invisible on the photo
    plate. A distance band gives a full-strength, correctly-wide line at any
    zoom.
    """
    f = np.asarray(field, np.float32)
    land = f > 0.5
    if not land.any() or land.all():
        return np.zeros(f.shape, np.float32)
    try:
        from scipy.ndimage import distance_transform_edt
        d_land = distance_transform_edt(land)       # >0 inside land, 0 outside
        d_sea = distance_transform_edt(~land)       # >0 in the sea, 0 on land
        d = np.where(land, d_land, d_sea)
        u = np.clip(d / max(0.6, float(px)), 0.0, 1.0)
        return (1.0 - u * u) ** 0.5
    except Exception:
        inner = np.clip((f - 0.18) / 0.32, 0, 1)
        outer = np.clip((0.62 - f) / 0.32, 0, 1)
        return np.clip(inner * outer, 0, 1)


def crop_land_mask_smooth(cam, scale: float = 1.0, res: str = '50m',
                          simplify_deg: float = 0.0, blur: float = None):
    """Bilinear land mask at (H*scale) × (W*scale) — smooth coast for plates.

    `crop_land_mask` point-samples the 4096-px mercator raster, which is right
    for the photo plates (they carry their own detail) but on a *flat* plate the
    same sample shows 16-px stair steps at a 6° camera (the first sand-plate
    render). Sampling the raster bilinearly as a 0–1 field and thresholding it
    only chamfers one cell, so the field itself is blurred first: the radius
    follows the camera (a quarter of one merc cell in screen pixels), which is
    what makes the 15-px steps read as a diagonal instead of a staircase.
    """
    if blur is None:
        k = float(getattr(cam, 'k', 1.0) or 1.0)      # merc px per screen px
        blur = max(0.8, min(3.0, 0.25 / max(1e-6, k)))
    blur = round(float(blur) * 2.0) / 2.0
    merc = _land_field_blurred(res, simplify_deg, float(blur or 0.0))
    hw, hh = int(W * scale), int(H * scale)
    xs = (np.arange(hw) + 0.5) / scale
    ys = (np.arange(hh) + 0.5) / scale
    XX, YY = np.meshgrid(xs, ys)
    if abs(getattr(cam, 'rot', 0) or 0) > 1e-4:
        cx, cy = W / 2.0, H / 2.0
        a = -np.radians(cam.rot)
        dx, dy = XX - cx, YY - cy
        XX = cx + dx * np.cos(a) - dy * np.sin(a)
        YY = cy + dx * np.sin(a) + dy * np.cos(a)
    from .core import CROP_MODE, axis_k
    mh, mw = merc.shape
    if CROP_MODE.get() == 'legacy_a':
        X = cam.Xc + (XX - W / 2.0) * cam.k
        Y = cam.Yc + (YY - H / 2.0) * cam.k
    else:
        kx, ky = axis_k(cam)
        X = cam.Xc + (XX - W / 2.0) * kx
        Y = cam.Yc + (YY - H / 2.0) * ky
    x0 = np.floor(X)
    y0 = np.floor(Y)
    fx = (X - x0).astype(np.float32)
    fy = (Y - y0).astype(np.float32)
    ix0 = np.mod(x0.astype(np.int64), mw)
    ix1 = np.mod(ix0 + 1, mw)
    iy0 = np.clip(y0.astype(np.int64), 0, mh - 1)
    iy1 = np.clip(iy0 + 1, 0, mh - 1)
    v = (merc[iy0, ix0] * (1 - fx) * (1 - fy) + merc[iy0, ix1] * fx * (1 - fy)
         + merc[iy1, ix0] * (1 - fx) * fy + merc[iy1, ix1] * fx * fy)
    if scale != 1.0:
        v = np.asarray(Image.fromarray((v * 255).astype(np.uint8), 'L')
                       .filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255.0
    mask = v > 0.5
    if scale != 1.0 or mask.shape != (H, W):
        mask = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255, 'L')
                          .resize((W, H), Image.BILINEAR)) > 127
    return mask


def measure_coast(ref_rgb, land_mask):
    """Mean RGB of the land/sea rim and a 1–4 px stroke guess."""
    arr = np.asarray(ref_rgb.convert('RGB') if hasattr(ref_rgb, 'convert') else ref_rgb)
    if land_mask.shape[0] != arr.shape[0] or land_mask.shape[1] != arr.shape[1]:
        land_mask = np.asarray(
            Image.fromarray(land_mask.astype(np.uint8) * 255, 'L').resize(
                (arr.shape[1], arr.shape[0]), Image.NEAREST)
        ) > 127
    im = Image.fromarray(land_mask.astype(np.uint8) * 255, 'L')
    dil = np.asarray(im.filter(ImageFilter.MaxFilter(5))) > 127
    ero = np.asarray(im.filter(ImageFilter.MinFilter(5))) > 127
    edge = dil & ~ero
    if not edge.any():
        return (112, 108, 82), 2
    col = arr[edge].mean(axis=0)
    # width: how many pixels the mixed rim spans (typical 1–3 on these refs)
    gy, gx = np.gradient(land_mask.astype(np.float32))
    band = (np.hypot(gx, gy) > 0.15)
    width = 2
    if band.any():
        # thicker rims have more mixed pixels; Brazil parchment is a clean 1–2 px join
        width = 2 if float(band.mean()) < 0.045 else 3
    return (int(round(col[0])), int(round(col[1])), int(round(col[2]))), int(width)


def ne2_path(variant='nodr'):
    if variant == 'dr':
        for pth in (NE2_DR, NE2_HR_DR, NE2_NODR):
            if pth.is_file():
                return pth
    for pth in (NE2_NODR, NE2_DR, NE2_HR_DR):
        if pth.is_file():
            return pth
    raise FileNotFoundError('Natural Earth II raster not found')


def ne2_mercator(variant='nodr'):
    """Load the 4096 mercator NE2 raster, preferring a repo-pinned JPEG."""
    preferred = {
        'nodr': 'merc_NE2_LR_LC_SR_W_4096.jpg',
        'dr': 'merc_NE2_LR_LC_SR_W_DR_4096.jpg',
    }
    pin_name = preferred.get(variant, preferred['nodr'])
    for cache in (PIN_DIR / pin_name, CACHE_DIR / pin_name):
        if cache.is_file():
            Image.MAX_IMAGE_PIXELS = None
            return Image.open(cache).convert('RGB')
    src = ne2_path(variant)
    name = f'merc_{src.stem}_4096.jpg'
    for cache in (PIN_DIR / name, CACHE_DIR / name):
        if cache.is_file():
            Image.MAX_IMAGE_PIXELS = None
            return Image.open(cache).convert('RGB')
    from .core import build_mercator
    return build_mercator(src=str(src), cache=str(CACHE_DIR / name), size=MERC_W)


def paint_parchment(fr, cam, *, land_rgb=(157, 149, 115), sea_rgb=(93, 125, 127),
                    coast_rgb=(112, 108, 82), coast_w=0, res='50m',
                    simplify_deg=0.0, relief=0.38, variant='nodr',
                    sat=0.22, contrast=0.97, brightness=1.03,
                    land_mix=0.62, sea_mix=0.80,
                    coast_smooth_px=0.0, coast_smooth_method='offset'):
    """Grade a Natural Earth II crop to measured parchment land/ocean colours.

    This is not a flat vector fill: NE2 keeps Patterson's painted land-cover
    and shaded relief; we only crush saturation and mix toward the ref tints.
    """
    from .core import crop_basemap
    raw = crop_basemap(ne2_mercator(variant), cam)
    arr = np.asarray(raw).astype(np.float32)
    lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    # NE2 ocean is painted blue; ice is near-white. Chroma is the fallback
    # split; the painted land/sea edge prefers the smoothed NE polygon mask.
    chroma_ocean = ((b > r + 10) & (g > r + 2)) | ((lum < 78) & (b + 8 >= r))
    ice = (lum > 205) & (np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) < 18)
    # Refs paint land a uniform beige to the poles — no white Arctic ice.
    # Recolour glacier/ice-sheet pixels to the land tone (keep a little relief).
    if ice.any():
        bare = ~chroma_ocean & ~ice
        land_lum = float(lum[bare].mean()) if bare.any() else 140.0
        lum = lum.copy()
        lum[ice] = np.clip(lum[ice] * 0.18 + land_lum * 0.82, land_lum - 12, land_lum + 18)
        arr = arr.copy()
        arr[ice] = arr[ice] * 0.15 + np.array(land_rgb, np.float32) * 0.85
    # Land/sea split follows the (optionally smoothed) NE land polygons,
    # not NE2's photographic chroma coasts (lakes, fjords). Texture still
    # comes from the graded NE2 raster. Fallback to chroma if the shapefile
    # is missing.
    ocean = chroma_ocean
    try:
        vec = crop_land_mask(cam, scale=1.0, res=res, simplify_deg=simplify_deg)
        if vec.shape != arr.shape[:2]:
            vec = np.asarray(
                Image.fromarray(vec.astype(np.uint8) * 255, 'L').resize(
                    (arr.shape[1], arr.shape[0]), Image.NEAREST)
            ) > 127
        vec = smooth_land_mask(vec, method=coast_smooth_method or 'offset',
                               d=float(coast_smooth_px or 0.0))
        ocean = ~vec
    except Exception:
        pass
    land = ~ocean
    rgb = lum[:, :, None] + (arr - lum[:, :, None]) * float(sat)
    lt = np.array(land_rgb, np.float32)
    st = np.array(sea_rgb, np.float32)
    if land.any() and land_mix > 0:
        # keep a slice of NE2 luminance so mountains stay visible
        gain = (1.0 - float(relief)) + float(relief) * (lum / (float(lum[land].mean()) or 128.0))
        tinted = lt[None, None, :] * gain[:, :, None]
        rgb[land] = rgb[land] * (1.0 - float(land_mix)) + tinted[land] * float(land_mix)
    if ocean.any() and sea_mix > 0:
        rgb[ocean] = rgb[ocean] * (1.0 - float(sea_mix)) + st * float(sea_mix)
    rgb = (rgb - 127.5) * float(contrast) + 127.5
    rgb = np.clip(rgb * float(brightness), 0, 255)
    cw = max(0, int(coast_w))
    if cw > 0 and land.any():
        im = Image.fromarray(land.astype(np.uint8) * 255, 'L')
        k = cw * 2 + 1
        dil = np.asarray(im.filter(ImageFilter.MaxFilter(k))) > 127
        edge = dil & ~land
        rgb[edge] = np.array(coast_rgb, np.float32)
    out = np.asarray(fr).copy()
    out[:, :, :3] = rgb.astype(np.uint8)
    fr.paste(Image.fromarray(out))


def pick_generalization(ref_land, clear, cam, edge_iou_fn, candidates=None):
    """Pick NE resolution + simplify that maximises dilated coastline edge-IoU."""
    from PIL import Image as _Im
    candidates = candidates or (
        ('110m', 0.0),
        ('110m', 0.25),
        ('50m', 0.0),
        ('50m', 0.15),
        ('50m', 0.40),
    )
    sh, sw = 960, 540  # scale=0.5
    def _rs(mask):
        return np.asarray(
            _Im.fromarray(mask.astype(np.uint8) * 255, 'L').resize((sw, sh), _Im.NEAREST)
        ) > 127
    land_h = _rs(ref_land)
    clear_h = _rs(clear) if clear is not None else np.ones((sh, sw), bool)
    best = ('50m', 0.0, -1.0)
    scored = []
    for res, simp in candidates:
        try:
            our = crop_land_mask(cam, scale=0.5, res=res, simplify_deg=simp)
        except FileNotFoundError:
            continue
        if our.shape != (sh, sw):
            our = _rs(our)
        e = float(edge_iou_fn(land_h & clear_h, our & clear_h, scale=0.5))
        scored.append((e, res, simp))
        if e > best[2]:
            best = (res, simp, e)
    return {'res': best[0], 'simplify_deg': best[1], 'edge_iou': round(best[2], 4),
            'tried': [(round(e, 4), r, s) for e, r, s in scored]}



def paint_clean_vector(fr, cam, *, land_rgb=(214, 210, 200), sea_rgb=(48, 74, 88),
                       coast_rgb=(90, 96, 102), coast_w=1, res='50m',
                       simplify_deg=0.0):
    """Flat Natural Earth land/ocean fill — no raster relief. For data/borders."""
    mask = crop_land_mask(cam, scale=1.0, res=res, simplify_deg=simplify_deg)
    if mask.shape != (H, W):
        mask = np.asarray(
            Image.fromarray(mask.astype(np.uint8) * 255, 'L').resize((W, H), Image.NEAREST)
        ) > 127
    rgb = np.empty((H, W, 3), np.uint8)
    rgb[:, :] = np.array(sea_rgb, np.uint8)
    rgb[mask] = np.array(land_rgb, np.uint8)
    cw = max(0, int(coast_w))
    if cw > 0:
        im = Image.fromarray(mask.astype(np.uint8) * 255, 'L')
        k = cw * 2 + 1
        dil = np.asarray(im.filter(ImageFilter.MaxFilter(k))) > 127
        edge = dil & ~mask
        rgb[edge] = np.array(coast_rgb, np.uint8)
    out = np.asarray(fr).copy()
    out[:, :, :3] = rgb
    fr.paste(Image.fromarray(out))


def paint_mute(fr, cam, *, land_rgb=(46, 48, 50), sea_rgb=(26, 32, 38),
               sat=0.16, contrast=1.04, brightness=0.62,
               land_mix=0.42, sea_mix=0.48, variant='nodr'):
    """Dark desaturated raster so people, data and labels read clearly.

    Recrops the factory satellite mercator (not parchment) and grades it.
    ColorGrade may still be layered independently on top.
    """
    from .core import crop_basemap, build_mercator, BM_EQ, MERC_CACHE
    try:
        raw = crop_basemap(build_mercator(src=BM_EQ, cache=MERC_CACHE), cam)
    except Exception:
        raw = crop_basemap(ne2_mercator(variant), cam)
    arr = np.asarray(raw).astype(np.float32)
    lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    ocean = ((b > r + 10) & (g > r + 2)) | ((lum < 78) & (b + 8 >= r))
    rgb = lum[:, :, None] + (arr - lum[:, :, None]) * float(sat)
    land = ~ocean
    if land.any() and land_mix > 0:
        rgb[land] = rgb[land] * (1.0 - float(land_mix)) + np.array(land_rgb, np.float32) * float(land_mix)
    if ocean.any() and sea_mix > 0:
        rgb[ocean] = rgb[ocean] * (1.0 - float(sea_mix)) + np.array(sea_rgb, np.float32) * float(sea_mix)
    rgb = (rgb - 127.5) * float(contrast) + 127.5
    rgb = np.clip(rgb * float(brightness), 0, 255)
    out = np.asarray(fr).copy()
    out[:, :, :3] = rgb.astype(np.uint8)
    fr.paste(Image.fromarray(out))


def paint_sand(fr, cam, *, land_rgb=(211, 189, 143), sea_rgb=(58, 108, 152),
               coast_rgb=(104, 88, 62), coast_w=2, res='50m',
               simplify_deg=0.0, grain=0.075, vignette=0.22, relief=0.30,
               hillshade=0.55, dune=0.14, tooth=0.028, shelf=0.30):
    """Illustrated sand plate: sand land, blue sea, printed coast — with ground.

    Reference: dingo fence t≈0:22 (``iZS0b9U9UPs``), New Orleans
    ``iaeYlPNeZio`` — no photographic texture, so icons and props sit on it like
    stickers. The *fill* is flat by design; the land is not.

    Measured defect (fundy_tide hooks, 2026-11-15): the first version was two
    flat fills with a grain and a 6-px-blurred NE2 wash, so at a 1–3° camera the
    land read as a single khaki sheet with a cloudy patch in it — no ground for
    the coast to sit on, and no paper in the plate. What the reference sand
    plate actually carries, and this now paints:

    1. **inland relief** from NE2 luminance (broad, no photographic colour) as a
       hillshade with a fixed upper-left light, not a symmetric darkening — a
       shaded slope has a lit side and a shadow side;
    2. **a 10 m coast lip**: the 10m-land distance field gives every shore a
       raised bright edge and a narrow inner shadow, so the coast is a bank;
    3. **paper tooth**: fine 1–4 px fibre grain (plus a very low mottle) so a
       1080 frame does not read as vector fill.

    `relief` scales the hillshade, `dune` the coastal lip, `tooth` the fibre
    grain; all three are story-overridable.
    """
    fld = land_field_for(cam, scale=1.0, res=res, simplify_deg=simplify_deg)
    mask = fld > 0.5
    rng = np.random.default_rng(11)
    rgb = np.empty((H, W, 3), np.float32)
    rgb[:, :] = np.array(sea_rgb, np.float32)
    rgb[mask] = np.array(land_rgb, np.float32)
    # illustrated plate still needs depth: a shallow-shelf band inside the sea,
    # and a soft land-side shadow so the coast is a lip, not a cut-out edge
    shelf_f = shelf_field(fld, radius_px=max(12.0, W * 0.030))
    if shelf_f.any():
        sea = np.array(sea_rgb, np.float32)
        k = min(0.62, max(0.0, float(shelf)))
        rgb = rgb * (1.0 - shelf_f[:, :, None] * k) + \
            (sea * 1.10 + 10.0) * (shelf_f[:, :, None] * k)
    # 1. inland ground: the regional/world photo plate is read for *terrain
    #    only* (blurred luminance), then lit from the upper left. NE2 was the
    #    first source here and at a 1–3° camera it is a 4096-px world raster
    #    upsampled ~40×, i.e. a cloudy wash, not a landform; the regional plate
    #    (`fundy_bm8`) carries real relief.
    if relief and mask.any():
        try:
            from .core import crop_basemap, build_mercator
            src = crop_basemap(build_mercator(), cam).convert('L')
            # blur grows as the camera closes. A hillshade of a *photo* is not
            # a hillshade of terrain: on `fundy_bm8` (8 m/px) the forest mosaic
            # has edges in every direction, and at hd 2.4 a 8-px blur printed
            # them as veins across the land — crumpled paper, not sand. Only
            # ground-scale relief may survive, so the blur is tied to the zoom.
            hd_cam = abs(float(getattr(cam, 'hd', 4.0) or 4.0))
            blur = min(30.0, max(5.0, 5.0 + (5.0 - hd_cam) * 6.0))
            soft = np.asarray(src.filter(ImageFilter.GaussianBlur(blur)), np.float32)
            if soft.shape == (H, W):
                base = float(soft[mask].mean())
                rel = (soft - base) / max(1.0, base)
                gy, gx = np.gradient(rel)
                # light from the upper left: a slope facing NW is lit, the
                # opposite flank falls into shade. The scale is measured:
                # Blue-Marble luminance gradients here are ~0.006–0.02 px, so
                # this is a ±4–8 % modulation — ground, not clouds.
                shade = 1.0 + (0.7 * gx - 0.7 * gy) * 5.5 * float(hillshade)
                shade = shade + rel * 0.18 * float(relief)
                shade = np.clip(shade, 1.0 - float(relief), 1.0 + float(relief))
                rgb[mask] = rgb[mask] * shade[mask][:, None]
        except Exception:
            pass
    # 2. the coast is a bank: a 1–3 px lighter rim on the land side then a
    #    narrow drop just inside it (a cliff top, which is what Fundy is). The
    #    first pass used a wide gaussian shadow that read as grey smudge.
    if dune and mask.any():
        try:
            from scipy.ndimage import distance_transform_edt
            d_in = distance_transform_edt(mask).astype(np.float32)
            rim = np.clip(1.0 - d_in / 2.5, 0.0, 1.0) ** 0.7
            drop = np.exp(-((d_in - 7.0) / 3.2) ** 2)
            k = float(dune)
            rgb = rgb * (1.0 + rim * 0.55 * k - drop * 0.85 * k)[:, :, None]
        except Exception:
            pass
    if grain:
        n = rng.normal(0.0, 1.0, (H, W)).astype(np.float32)
        n = np.asarray(Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8), 'L')
                       .filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255.0 - 0.5
        rgb += (n * 255.0 * float(grain))[:, :, None]
    # 3. paper tooth: a fine fibre grain at 1–4 px, the texture that keeps the
    #    fill from reading as vector. The mottle is deliberately weak — at a
    #    close camera a strong 2–7 px octave is camouflage, not paper.
    if tooth:
        # the paper tooth is a screen-space field, identical on every frame (the
        # seed is fixed), so it is cached: generating 2×2 octaves of noise per
        # frame cost ~0.25 s of a ~1.3 s plate
        fine = _paper_field(H, W, 61, (1.3, 2.9), (0.72, 0.42))
        mott = _paper_field(H, W, 67, (9.0, 24.0), (6.0, 9.0))
        tex = (fine * 2.6 + mott * 0.05) * float(tooth) * 255.0
        rgb = rgb + tex[:, :, None]
    cw = max(0, int(coast_w))
    if cw > 0:
        lin = coast_field(fld, px=cw)
        if lin.any():
            rgb = rgb * (1.0 - lin[:, :, None]) + np.array(coast_rgb, np.float32)[None, None, :] * lin[:, :, None]
    if vignette:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        rgb *= (1.0 - float(vignette) * np.clip(r - 0.55, 0, 1.6) ** 1.4)[:, :, None]
    out = np.asarray(fr).copy()
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    fr.paste(Image.fromarray(out))


def _paper_fbm(h, w, seed=23, octaves=(1.6, 7.0, 26.0, 90.0), weights=(0.55, 0.28, 0.12, 0.05)):
    """Value-noise field for paper: soft mottling + a fine tooth, -1..1."""
    rng = np.random.default_rng(seed)
    field = np.zeros((h, w), np.float32)
    for oct_i, (scale, wt) in enumerate(zip(octaves, weights)):
        gh, gw = max(2, int(round(h / scale)) + 2), max(2, int(round(w / scale)) + 2)
        grid = rng.normal(0.0, 1.0, (gh, gw)).astype(np.float32)
        up = np.asarray(Image.fromarray(((grid * 0.25 + 0.5) * 255).astype(np.uint8), 'L')
                        .resize((w, h), Image.BICUBIC), np.float32) / 255.0
        field += (up - 0.5) * 2.0 * wt
    return field


@lru_cache(maxsize=8)
def _paper_field(h, w, seed, octaves, weights):
    """Cached `_paper_fbm` (the tooth is a fixed screen-space field).

    The seeds are constant, so the field is byte-identical on every frame of a
    shot; regenerating five octaves of noise per frame cost ~0.25 s of a 1.3 s
    sand plate.
    """
    return _paper_fbm(int(h), int(w), seed=int(seed),
                      octaves=tuple(octaves), weights=tuple(weights))


def _sepia_ramp(lum):
    """Duotone table: ink shadow → warm mid → aged paper highlight."""
    stops = np.array([0.0, 0.28, 0.58, 0.82, 1.0], np.float32)
    cols = np.array([[48, 34, 22], [96, 72, 44], [158, 124, 80],
                     [211, 186, 141], [240, 228, 197]], np.float32)
    out = np.empty(lum.shape + (3,), np.float32)
    for c in range(3):
        out[:, :, c] = np.interp(lum, stops, cols[:, c])
    return out


def paint_sepia(fr, cam, *, land_rgb=(198, 178, 142), sea_rgb=(150, 158, 148),
                coast_rgb=(58, 40, 24), coast_w=3, res='50m',
                simplify_deg=0.0, relief=0.50, grain=0.085, vignette=0.30,
                sat=0.06, contrast=1.22, brightness=1.00, variant='nodr',
                land_mix=0.88, sea_mix=0.92, paper=1.0, fibers=0.55):
    """Sepia archive plate: parchment land, ink-wash sea, real paper tooth.

    Measured defect this replaces: the first version mixed the land tone into a
    barely desaturated satellite raster (`land_mix` 0.74, `sat` 0.08) and then
    added grain, so on a 1080 frame the plate read as a *fog* over the satellite —
    the coast was still photographic green/blue, the paper had no tooth, and
    contrast sat in a narrow mid band (p05–p95 ≈ 90 of 255).

    That is a painting problem, not a tint problem: a period map is a
    **duotone** (one ink, one paper) with a printed coast line and the paper's
    own texture. So this painter:

    1. takes NE2 only as *relief* (local luminance, stretched around the land
       mean) — no photographic colour survives;
    2. maps that luminance through a fixed sepia ramp (ink shadow → warm mid →
       aged paper), so the darkest land is ink and the lightest is paper;
    3. paints the sea as a darker, cooler ink wash with a thin shelf line, so
       land and sea separate by *tone*, as on the reference plate;
    4. multiplies a band-limited paper field (mottling + fine tooth) and adds
       horizontal fibres — this is the texture the fog version lacked;
    5. ages the edges toward warm brown instead of darkening to black.

    `paper` scales the whole texture, `fibers` the fibre streaks; both are the
    knobs a story overrides per beat.
    """
    from .core import crop_basemap, build_mercator
    # Relief source: the regional photo plate when one covers the camera, NE2
    # otherwise. At `hd ≤ 3` the 4096-px world raster is upsampled ~40×, so the
    # "printed hill shading" it produced was a soft cloud — the camouflage the
    # paper was supposed to replace. The regional plate carries real terrain and
    # the duotone ramp still throws its colour away.
    raw = None
    try:
        raw = crop_basemap(build_mercator(), cam)
    except Exception:
        raw = None
    if raw is None:
        raw = crop_basemap(ne2_mercator(variant), cam)
    arr = np.asarray(raw).astype(np.float32)
    lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
    fld = land_field_for(cam, scale=1.0, res=res, simplify_deg=simplify_deg)
    mask = fld > 0.5
    if mask.shape != lum.shape:
        fld = np.asarray(Image.fromarray((fld * 255).astype(np.uint8), 'L')
                         .resize((lum.shape[1], lum.shape[0]), Image.BILINEAR), np.float32) / 255.0
        mask = fld > 0.5
    land, ocean = mask, ~mask
    # 1. relief is *printed hill shading*, not the satellite photograph: the
    #    luminance is smoothed first (the unblurred texture is 1–2 px crop
    #    detail, which a duotone ramp turns into camouflage), then a small
    #    amplitude rides the paper tone.
    soft = np.asarray(Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8), 'L')
                      .filter(ImageFilter.GaussianBlur(5)), np.float32)
    ref = float(soft[land].mean()) if land.any() else 128.0
    rel = (soft - ref) / max(1.0, ref)                      # about ±0.25 typical
    rel = rel * float(relief) * 0.90 + 0.62                 # centre on the ramp mid
    rel = np.clip(rel, 0.40, 0.84)                          # no ink-black peaks / paper blowouts
    # 2. duotone ramp (land = paper with ink relief)
    lum_t = np.clip(rel, 0.0, 1.0)
    rgb = _sepia_ramp(lum_t)
    if land.any() and land_mix > 0:
        lt = np.array(land_rgb, np.float32)
        warm = np.clip(rgb * 0.86 + lt[None, None, :] * 0.14, 0, 255)
        rgb[land] = rgb[land] * (1.0 - float(land_mix)) + warm[land] * float(land_mix)
    if ocean.any() and sea_mix > 0:
        # 3. ink-wash sea: same ink, half strength, cooled a step, with the
        #    bathy/terrain relief kept as a very soft wash (no photo blue)
        st = np.array(sea_rgb, np.float32)
        # the first pass printed the sea at ramp 0.10–0.48, which at a 6° camera
        # is a near-black field beside pale land: the reference keeps the water
        # a mid warm wash so the ink coast and the land still separate
        ocean_l = np.clip(0.38 + (rel - 0.55) * 0.22, 0.24, 0.56)
        sea = _sepia_ramp(ocean_l) * 0.78 + st[None, None, :] * 0.22
        sea = np.clip(sea * 0.98, 0, 255)
        rgb[ocean] = rgb[ocean] * (1.0 - float(sea_mix)) + sea[ocean] * float(sea_mix)
        # the printed sea is not flat: a shallow-shelf band of paler wash hugs
        # every shore (New Orleans plate), which also stops the coast ink from
        # sitting on a uniform dark field
        shelf = shelf_field(fld, radius_px=max(14.0, W * 0.035))
        if shelf.any():
            pale = np.array([196, 186, 158], np.float32)
            rgb = rgb * (1.0 - shelf[:, :, None] * 0.16) + pale[None, None, :] * (shelf[:, :, None] * 0.16)
    # 4. paper: mottling + tooth + fibres, then the print's own contrast
    #    At a wide camera (hd ≥ 4.8) the same per-pixel tooth covers far more
    #    ground and the plate turned into camouflage blotches (measured on the
    #    Diomede close); the texture is therefore scaled by how much ground one
    #    screen pixel spans, down to 40 % at a continental shot.
    hd = abs(float(getattr(cam, 'hd', 3.0) or 3.0))
    tex_gain = 1.0 if hd <= 4.6 else max(0.30, 1.0 - (hd - 4.6) * 0.22)
    if paper:
        field = _paper_fbm(rgb.shape[0], rgb.shape[1], seed=23,
                           octaves=(1.6, 7.0), weights=(0.55, 0.28))
        fine = _paper_fbm(rgb.shape[0], rgb.shape[1], seed=23,
                          octaves=(26.0, 90.0), weights=(0.12, 0.05))
        tooth = _paper_fbm(rgb.shape[0], rgb.shape[1], seed=77,
                           octaves=(1.1, 2.4, 5.0), weights=(0.0, 0.75, 0.35))
        # the blotching (1.6–7 px octaves) is what reads as camouflage on a wide
        # shot; the fine grain stays at full amplitude (the PLATE_STYLE tooth
        # gate measures a high-pass, so this raises perceived cleanliness
        # without hollowing the paper out).
        fine_gain = 1.0 + 1.10 * (1.0 - float(tex_gain))
        tex = ((field * float(tex_gain) + fine * fine_gain) * 0.55
               + tooth * 0.45 * (0.55 + 0.75 * fine_gain)) * float(paper)
        if fibers:
            rng = np.random.default_rng(31)
            f = rng.normal(0.0, 1.0, (rgb.shape[0] // 6 + 2, rgb.shape[1] // 28 + 2)).astype(np.float32)
            f = np.asarray(Image.fromarray(((f * 0.25 + 0.5) * 255).astype(np.uint8), 'L')
                           .resize((rgb.shape[1], rgb.shape[0]), Image.BICUBIC), np.float32) / 255.0
            tex = tex + (f - 0.5) * float(fibers) * 1.1
        rgb = rgb * (1.0 + tex[:, :, None] * 0.095)
        # the paper's own warm blotches (aged foxing) at very low amplitude
        fox = _paper_fbm(rgb.shape[0], rgb.shape[1], seed=101,
                         octaves=(40.0, 120.0), weights=(0.7, 0.3))
        rgb[:, :, 0] += np.clip(fox, 0, 1) * 5.0 * (0.6 + 0.4 * float(tex_gain))
        rgb[:, :, 1] += np.clip(fox, 0, 1) * 2.5 * (0.6 + 0.4 * float(tex_gain))
    # 5. ink coast line, then the print curve
    cw = max(0, int(coast_w))
    if cw > 0:
        halo = shelf_field(fld, radius_px=max(5.0, cw * 2.2))
        halo = halo * np.clip(1.0 - fld * 2.0, 0.0, 1.0)      # sea side only
        if halo.any():
            paper_c = np.array([226, 208, 172], np.float32)
            rgb = rgb * (1.0 - halo[:, :, None] * 0.24) + paper_c[None, None, :] * (halo[:, :, None] * 0.24)
        lin = coast_field(fld, px=cw)
        if lin.any():
            # ink last, so the halo cannot wash the line out
            rgb = rgb * (1.0 - lin[:, :, None]) + np.array(coast_rgb, np.float32)[None, None, :] * lin[:, :, None]
        inner = shelf_field(1.0 - fld, radius_px=max(4.0, cw * 1.4))
        if inner.any():
            rgb = rgb * (1.0 - inner[:, :, None] * 0.12)
    rgb = (rgb - 127.5) * float(contrast) + 127.5
    rgb = np.clip(rgb * float(brightness), 0, 255)
    if vignette:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        v = np.clip(r - 0.42, 0, 1.7) ** 1.5 * float(vignette)
        aged = np.array([96, 70, 42], np.float32)
        rgb = rgb * (1.0 - v)[:, :, None] + aged[None, None, :] * v[:, :, None] * 0.55
    out = np.asarray(fr).copy()
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    fr.paste(Image.fromarray(out))


def paint_blueprint(fr, cam, *, land_rgb=(42, 70, 118), sea_rgb=(14, 30, 58),
                    coast_rgb=(190, 219, 248), coast_w=2, res='50m',
                    simplify_deg=0.0, grid_px=96, grid_col=(86, 126, 178),
                    grain=0.03, vignette=0.22):
    """Blueprint grid plate: navy field, lighter land, thin white-blue coast.

    Depth pass (2026-11-15): the flat two-tone fill read as a diagram, not a
    chart. The coast now carries an anti-aliased 10m shoreline, a shallow-shelf
    glow in the water, and a darker tab on the land side so the shore stands up.
    """
    fld = land_field_for(cam, scale=1.0, res=res, simplify_deg=simplify_deg)
    mask = fld > 0.5
    rgb = np.empty((H, W, 3), np.float32)
    rgb[:, :] = np.array(sea_rgb, np.float32)
    rgb[mask] = np.array(land_rgb, np.float32)
    shelf = shelf_field(fld, radius_px=max(10.0, W * 0.022))
    if shelf.any():
        sea = np.array(sea_rgb, np.float32)
        light = np.clip(sea * 1.55 + 26.0, 0, 255)
        rgb = rgb * (1.0 - shelf[:, :, None] * 0.55) + \
            (sea[None, None, :] * 0.35 + light[None, None, :] * 0.65) * (shelf[:, :, None] * 0.55)
    shade = shelf_field(1.0 - fld, radius_px=max(6.0, W * 0.008))
    if shade.any():
        rgb = rgb * (1.0 - shade[:, :, None] * 0.16)
    gp = max(8, int(grid_px or 96))
    g = np.array(grid_col, np.float32)
    for x in range(0, W, gp):
        rgb[:, x:x + 1] = np.maximum(rgb[:, x:x + 1], g * 0.62)
    for y in range(0, H, gp):
        rgb[y:y + 1, :] = np.maximum(rgb[y:y + 1, :], g * 0.62)
    cw = max(0, int(coast_w))
    if cw > 0:
        # anti-aliased ink line from the 0–1 field (crisp at any zoom)
        lin = coast_field(fld, px=cw)
        if lin.any():
            rgb = rgb * (1.0 - lin[:, :, None]) + np.array(coast_rgb, np.float32)[None, None, :] * lin[:, :, None]
    if grain:
        rng = np.random.default_rng(31)
        n = rng.normal(0.0, 1.0, (H, W)).astype(np.float32)
        rgb += (n * 255.0 * float(grain))[:, :, None]
    if vignette:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        rgb = rgb * (1.0 - float(vignette) * np.clip(r - 0.40, 0, 1.7) ** 1.4)[:, :, None]
    out = np.asarray(fr).copy()
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    fr.paste(Image.fromarray(out))


def paint_satellite(fr, cam):
    """No replacement — the factory already composited the satellite mercator crop."""
    return


def satellite_finish(fr, cam, *, ink=(240, 247, 243), ink_alpha=0.44,
                     shelf=0.18, despeckle=True, vignette=0.10,
                     ink_w=1.7, echo_a=0.15, ink_mix=0.66, ink_soft=0.6):
    """Reference finish on the photo plate (10m coast, shelf glow, clean land).

    Measured defects on the Diomede hook and the Incheon city frames:

    * at hd 2–3° the Blue Marble crop is upsampled 2–20×, so the coast is a
      20–40 px soft band and the NE overlay lines no longer agree with it;
    * the bathy layer's cyan speckles survive on land as blue confetti;
    * the sea meets the land with no shallow-water glow, which is the single
      strongest depth cue in every reference frame.

    So above the same zoom threshold as the flat plates, the 10m coastline is
    printed *on top of the photo* as a thin ink line with a darker outer echo,
    the sea gets its shelf band, and blue outliers inside the land are pulled
    back to the local land tone.

    Second pass (2026-11-15, later): the printed line and the photo's own coast
    are 1–3 px apart, and a hard 1.25-px 42 %-white stroke beside that edge read
    as a *double* coastline at a 4× crop. The line is now wider, softer at the
    alpha edge, and mixed with the plate's local tone (`ink_mix`) so it merges
    with the coast instead of drawing a second one.
    """
    arr = np.asarray(fr.convert('RGB'), np.float32)
    h, w = arr.shape[:2]
    fld = land_field_for(cam, scale=1.0)
    if fld.shape != (h, w):
        fld = np.asarray(Image.fromarray((fld * 255).astype(np.uint8), 'L')
                         .resize((w, h), Image.BILINEAR), np.float32) / 255.0
    land = fld > 0.5
    rgb = arr.copy()
    # reference grade: Landsat/Blue-Marble land is brighter and more saturated
    # than every reference frame (measured on the Incheon ships beat, land
    # mean V 0.55 vs the ref's 0.33), so pull land down a step and let the sea
    # keep its depth. Small numbers on purpose — this is a finish, not a look.
    if land.any():
        lum = rgb[:, :, 0] * 0.299 + rgb[:, :, 1] * 0.587 + rgb[:, :, 2] * 0.114
        lit = lum[:, :, None] + (rgb - lum[:, :, None]) * 0.86
        lit = lit * 0.90
        rgb[land] = lit[land]
    if despeckle and land.any():
        r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
        bluish = land & (b > r + 14) & (b > g + 6)
        if bluish.any():
            ref = float(np.median(rgb[land][:, 0])), float(np.median(rgb[land][:, 1])), \
                float(np.median(rgb[land][:, 2]))
            rgb[bluish] = rgb[bluish] * 0.25 + np.array(ref, np.float32) * 0.75
    sh = shelf_field(fld, radius_px=max(9.0, W * 0.018))
    sh = sh * np.clip(1.0 - fld * 2.0, 0.0, 1.0)
    if sh.any():
        sea = np.array([26, 92, 112], np.float32)
        rgb = rgb * (1.0 - sh[:, :, None] * float(shelf)) + sea * (sh[:, :, None] * float(shelf))
    # 10 m coast ink over the photo — soft, tone-lifted, not a hard white stroke
    # (2026-11-15 second pass). Measured defect: the vector coast and the raster
    # coast on a Blue Marble crop disagree by 1–3 px, so a 1.25-px 42 %-white
    # stroke printed a *second* coastline beside the photographic one (Incheon
    # ships, 4× crop). The registration of the two was tried and dropped: a
    # ridge-correlation over ±5 px is degenerate on a thin edge (it peaks at the
    # search boundary), and the offset is not constant across the frame anyway.
    # What actually removes the double line is width/alpha/blending: the stroke
    # is wider and softer, and its colour is the plate's own light lifted toward
    # the ink, so it reads as the coast's highlight instead of a line drawn
    # beside it.
    fld_ink = fld
    # printed double coast: a soft dark echo in the water first, then the ink
    # line on top of it, so the line is never painted over by its own shadow
    echo = shelf_field(fld_ink, radius_px=6.0) * np.clip(1.0 - fld_ink * 2.0, 0.0, 1.0)
    if echo.any():
        rgb = rgb * (1.0 - echo[:, :, None] * float(echo_a)) + np.array([8, 22, 30], np.float32) * (echo[:, :, None] * float(echo_a))
    lin = coast_field(fld_ink, px=float(ink_w))
    if lin.any():
        # thin/small features must not be swallowed by their own outline: the
        # 10m ink is wider than a 20-px island (Diomede), so the line weight
        # follows the local land thickness (measured with an inside distance
        # transform, smoothed).
        try:
            from scipy.ndimage import distance_transform_edt, gaussian_filter
            d_in = gaussian_filter(distance_transform_edt(land).astype(np.float32), 3.0)
            w_scale = np.clip(d_in / 6.0, 0.22, 1.0)
        except Exception:
            w_scale = 1.0
        a_map = lin * float(ink_alpha) * w_scale
        # Blend, do not paste: a fixed white stroke beside a photographic coast
        # is what printed the "second coastline". The line keeps the plate's own
        # light (a 2-px local tone) lifted toward the ink, and its alpha edge is
        # softened, so it reads as the coast's own highlight at 1–3 px.
        try:
            local = np.asarray(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
                               .filter(ImageFilter.GaussianBlur(2.0)), np.float32)
            ink_col = np.clip(local * (1.0 - float(ink_mix))
                              + np.array(ink, np.float32)[None, None, :] * float(ink_mix),
                              0, 255)
        except Exception:
            ink_col = np.array(ink, np.float32)[None, None, :]
        try:
            from PIL import ImageFilter as _IF
            a_map = np.asarray(Image.fromarray((np.clip(a_map, 0, 1) * 255).astype(np.uint8), 'L')
                               .filter(_IF.GaussianBlur(float(ink_soft))), np.float32) / 255.0
        except Exception:
            pass
        rgb = rgb * (1.0 - a_map[:, :, None]) + ink_col * a_map[:, :, None]
    if vignette:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        r_ = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
        rgb = rgb * (1.0 - float(vignette) * np.clip(r_ - 0.55, 0, 1.6) ** 1.5)[:, :, None]
    out = np.asarray(fr).copy()
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    fr.paste(Image.fromarray(out))



def paint_dark(fr, cam, *, land_rgb=(20, 23, 28), sea_rgb=(6, 9, 14),
               coast_rgb=(96, 104, 116), coast_w=2, res='50m',
               simplify_deg=0.0, relief=0.10, grain=0.03, vignette=0.42,
               sat=0.06, variant='nodr', land_mix=0.94, sea_mix=0.96):
    """Dark/night plate (Spain `f3DnZlduEoE` 10.0 s).

    Land goes near-black, the sea a shade darker, the coast a thin grey so that
    hatched country fills and white outlines still read against it. Only a
    little Natural Earth relief survives — enough that the map is not a flat
    silhouette, not enough to compete with the overlays.
    """
    from .core import crop_basemap
    raw = crop_basemap(ne2_mercator(variant), cam)
    arr = np.asarray(raw).astype(np.float32)
    lum = arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114
    rgb = lum[:, :, None] + (arr - lum[:, :, None]) * float(sat)
    fld = land_field_for(cam, scale=1.0, res=res, simplify_deg=simplify_deg)
    mask = fld > 0.5
    land, ocean = mask, ~mask
    lt = np.array(land_rgb, np.float32)
    st = np.array(sea_rgb, np.float32)
    if land.any() and land_mix > 0:
        gain = (1.0 - float(relief)) + float(relief) * (lum / (float(lum[land].mean()) or 128.0))
        tinted = lt[None, None, :] * gain[:, :, None]
        rgb[land] = rgb[land] * (1.0 - float(land_mix)) + tinted[land] * float(land_mix)
    if ocean.any() and sea_mix > 0:
        rgb[ocean] = rgb[ocean] * (1.0 - float(sea_mix)) + st * float(sea_mix)
    cw = max(0, int(coast_w))
    if cw > 0:
        lin = coast_field(fld, px=cw)
        if lin.any():
            rgb = rgb * (1.0 - lin[:, :, None]) + np.array(coast_rgb, np.float32)[None, None, :] * lin[:, :, None]
    # night water still carries a faint shelf: without it the dark plate is a
    # black field and a prop or label has nothing to sit on
    shelf = shelf_field(fld, radius_px=max(12.0, W * 0.030))
    if shelf.any():
        rgb = rgb * (1.0 - shelf[:, :, None] * 0.18) + np.array([26, 34, 44], np.float32)[None, None, :] * (shelf[:, :, None] * 0.18)
    if grain:
        rng = np.random.default_rng(41)
        n = rng.normal(0.0, 1.0, (H, W)).astype(np.float32)
        n = np.asarray(Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8), 'L')
                       .filter(ImageFilter.GaussianBlur(1.4)), np.float32) / 255.0 - 0.5
        rgb = rgb + (n * 255.0 * float(grain))[:, :, None]
    if vignette:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
        rgb = rgb * (1.0 - float(vignette) * np.clip(r - 0.35, 0, 1.8) ** 1.4)[:, :, None]
    out = np.asarray(fr).copy()
    out[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    fr.paste(Image.fromarray(out))


def paint_basemap(fr, cam, style='satellite', **kwargs):
    """Dispatch a selectable basemap preset. Default is satellite, not parchment."""
    style = default_basemap_for(style, fallback='satellite')
    if style == 'parchment':
        paint_parchment(fr, cam, **{k: v for k, v in kwargs.items()
                                    if k in ('land_rgb', 'sea_rgb', 'coast_rgb', 'coast_w',
                                             'res', 'simplify_deg', 'relief', 'variant',
                                             'sat', 'contrast', 'brightness', 'land_mix',
                                             'sea_mix', 'coast_smooth_px',
                                             'coast_smooth_method')})
    elif style == 'clean_vector':
        paint_clean_vector(fr, cam, **{k: v for k, v in kwargs.items()
                                       if k in ('land_rgb', 'sea_rgb', 'coast_rgb', 'coast_w',
                                                'res', 'simplify_deg')})
    elif style == 'mute':
        paint_mute(fr, cam, **{k: v for k, v in kwargs.items()
                               if k in ('land_rgb', 'sea_rgb', 'sat', 'contrast',
                                        'brightness', 'land_mix', 'sea_mix', 'variant')})
    elif style == 'sand':
        paint_sand(fr, cam, **{k: v for k, v in kwargs.items()
                               if k in ('land_rgb', 'sea_rgb', 'coast_rgb', 'coast_w',
                                        'res', 'simplify_deg', 'grain', 'vignette',
                                        'relief', 'hillshade', 'dune', 'tooth',
                                        'shelf')})
    elif style == 'sepia':
        # 2026-11-15: the sepia overrides were dropped here, so a story could not
        # tune the paper (`sat`, mixes, contrast, paper, fibres) — the plate
        # always rendered with the defaults the gate then had to bless.
        paint_sepia(fr, cam, **{k: v for k, v in kwargs.items()
                                if k in ('land_rgb', 'sea_rgb', 'coast_rgb', 'coast_w',
                                         'res', 'simplify_deg', 'relief', 'grain',
                                         'vignette', 'sat', 'contrast', 'brightness',
                                         'land_mix', 'sea_mix', 'paper', 'fibers')})
    elif style == 'blueprint':
        paint_blueprint(fr, cam, **{k: v for k, v in kwargs.items()
                                    if k in ('land_rgb', 'sea_rgb', 'coast_rgb', 'coast_w',
                                             'res', 'simplify_deg', 'grid_px', 'grid_col',
                                             'grain')})
    elif style in ('dark', 'night'):
        paint_dark(fr, cam, **{k: v for k, v in kwargs.items()
                               if k in ('land_rgb', 'sea_rgb', 'coast_rgb', 'coast_w',
                                        'res', 'simplify_deg', 'relief', 'grain',
                                        'vignette', 'sat', 'variant', 'land_mix',
                                        'sea_mix')})
    else:
        paint_satellite(fr, cam)
