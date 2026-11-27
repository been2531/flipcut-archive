"""Per-ref basemap styles from Natural Earth vectors (+ optional BM grain).

Parchment (Brazil flow refs): measured land/ocean fills, a thin coast stroke,
and optional Blue Marble luminance grain. Land comes from NE 50m or 110m
(plus lakes punched out). The same rasters feed coastline edge-IoU.

Sources are public domain (Natural Earth; NASA Blue Marble grain).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .core import W, H, MERC_W, wx, wy, build_mercator

NE_DIR = Path('/tmp/ne')
CACHE_DIR = Path('/tmp/ggt_basemap')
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
BASEMAP_STYLES = ('parchment', 'satellite', 'clean_vector', 'mute')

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


def paint_satellite(fr, cam):
    """No replacement — the factory already composited the satellite mercator crop."""
    return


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
    else:
        paint_satellite(fr, cam)
