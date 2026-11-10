"""Street-level basemap: Japan GSI seamlessphoto (z17–18) for Nagasaki.

Esri tiles are forbidden. The primary plate is 国土地理院 地理院タイル
全国最新写真（シームレス） (`seamlessphoto`), category 2 — 出典のみ, 申請不要,
PDL 1.0 commercial-OK. Quotes live in assets/gsi/LICENSES.md.
EOX Sentinel-2 + OSM remain as a fallback if the GSI mosaic is missing.
Used when the camera visible span is neighborhood scale (hd below STREET_HD_MAX).
"""
from __future__ import annotations

import gzip
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .core import W, H, MERC_W, wx, wy, ppd_lat, lat_of

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'data' / 'street'
STREET_HD_MAX = 0.20  # degrees of visible latitude (~22 km); city zooms only
S2_Z = 14
GSI_Z = 18
ATTR = "出典：国土地理院（地理院タイル 全国最新写真（シームレス）を加工して作成）"
ATTR_FALLBACK = "© OpenStreetMap contributors  ·  Sentinel-2 cloudless 2016 by EOX"
OVERPASS = 'https://overpass.openstreetmap.fr/api/interpreter'

_S2 = None
_S2_META = None
_GSI = None
_GSI_META = None
_REF_STATS = None
_OSM = None
_REF_STATS = None


def street_needed(cam):
    try:
        return float(getattr(cam, 'hd', 99)) <= STREET_HD_MAX
    except Exception:
        return False


def maybe_street_crop(cam):
    """Return a W×H RGB plate, or None if this camera is not street-scale."""
    if not street_needed(cam):
        return None
    return render_street(cam)


def render_street(cam):
    mosa, meta = _load_gsi()
    if mosa is not None:
        plate = _crop_mosaic(cam, mosa, meta)
        _grade_to_ref(plate)
        _attribute(plate, ATTR)
        return plate.convert('RGB')
    plate = _crop_mosaic(cam, *_load_s2())
    osm = _load_osm()
    if osm:
        _draw_osm(plate, cam, osm)
    _grade(plate)
    _attribute(plate, ATTR_FALLBACK)
    return plate.convert('RGB')


# ---------------------------------------------------------------------------
# Sentinel-2 mosaic (cached)
# ---------------------------------------------------------------------------

def _s2_paths():
    return CACHE / 's2_urakami_z14.jpg', CACHE / 's2_urakami_z14.json'


def _load_s2():
    global _S2, _S2_META
    if _S2 is not None:
        return _S2, _S2_META
    jpg, js = _s2_paths()
    if not jpg.exists() or not js.exists():
        raise FileNotFoundError('street S2 mosaic missing under data/street/')
    Image.MAX_IMAGE_PIXELS = None
    _S2 = Image.open(jpg).convert('RGB')
    _S2_META = json.loads(js.read_text())
    return _S2, _S2_META


def _gsi_paths():
    return CACHE / 'gsi_urakami_z18.jpg', CACHE / 'gsi_urakami_z18.json'


def _load_gsi():
    global _GSI, _GSI_META
    if _GSI is not None:
        return _GSI, _GSI_META
    jpg, js = _gsi_paths()
    if not jpg.exists() or not js.exists():
        return None, None
    Image.MAX_IMAGE_PIXELS = None
    _GSI = Image.open(jpg).convert('RGB')
    _GSI_META = json.loads(js.read_text())
    return _GSI, _GSI_META


def _crop_s2(cam):
    return _crop_mosaic(cam, *_load_s2())


def _crop_mosaic(cam, mosa, meta):
    """Crop a mercator mosaic with the same camera math as crop_basemap.

    When the camera is rotated, crop a larger plate first so a subsequent
    rotate+center-crop still has real imagery in the corners.
    """
    z = int(meta.get('z') or S2_Z)
    tx0 = int(meta['tx0'])
    ty0 = int(meta['ty0'])
    sw = 256 * (2 ** z)
    scale = sw / float(MERC_W)
    k = float(cam.k) * scale
    Xc = float(cam.Xc) * scale
    Yc = float(cam.Yc) * scale
    ox, oy = tx0 * 256.0, ty0 * 256.0
    x0 = Xc - W / 2.0 * k
    y0 = Yc - H / 2.0 * k
    x1 = Xc + W / 2.0 * k
    y1 = Yc + H / 2.0 * k
    mx0, my0 = x0 - ox, y0 - oy
    mx1, my1 = x1 - ox, y1 - oy
    ocean = (18, 42, 58)
    mw, mh = mosa.size
    rot = float(getattr(cam, 'rot', 0) or 0)
    # When the camera is rotated, crop a larger plate so a subsequent
    # rotate+center-crop still has real imagery in the corners.
    if abs(rot) > 0.05:
        rad = math.radians(abs(rot))
        cth, sth = math.cos(rad), math.sin(rad)
        Wp = int(math.ceil(W * cth + H * sth)) + 8
        Hp = int(math.ceil(H * cth + W * sth)) + 8
    else:
        Wp, Hp = W, H
    # Recompute the mercator window for the padded pixel canvas (same k).
    x0 = Xc - Wp / 2.0 * k
    y0 = Yc - Hp / 2.0 * k
    x1 = Xc + Wp / 2.0 * k
    y1 = Yc + Hp / 2.0 * k
    mx0, my0 = x0 - ox, y0 - oy
    mx1, my1 = x1 - ox, y1 - oy
    canvas = Image.new('RGB', (Wp, Hp), ocean)
    ix0, iy0 = int(math.floor(mx0)), int(math.floor(my0))
    ix1, iy1 = int(math.ceil(mx1)), int(math.ceil(my1))
    sx0, sy0 = max(0, ix0), max(0, iy0)
    sx1, sy1 = min(mw, ix1), min(mh, iy1)
    if sx1 - sx0 < 2 or sy1 - sy0 < 2:
        return canvas.resize((W, H), Image.BILINEAR) if (Wp, Hp) != (W, H) else canvas
    piece = mosa.crop((sx0, sy0, sx1, sy1))
    dx0 = (sx0 - mx0) / k
    dy0 = (sy0 - my0) / k
    dx1 = (sx1 - mx0) / k
    dy1 = (sy1 - my0) / k
    tw, th = max(1, int(round(dx1 - dx0))), max(1, int(round(dy1 - dy0)))
    piece = piece.resize((tw, th), Image.BILINEAR)
    canvas.paste(piece, (int(round(dx0)), int(round(dy0))))
    if abs(rot) > 0.05:
        canvas = canvas.rotate(-rot, resample=Image.BILINEAR, expand=False, fillcolor=ocean)
        cx, cy = canvas.size[0] // 2, canvas.size[1] // 2
        canvas = canvas.crop((cx - W // 2, cy - H // 2, cx - W // 2 + W, cy - H // 2 + H))
    return canvas


# ---------------------------------------------------------------------------
# OSM cache
# ---------------------------------------------------------------------------

def _osm_cache_path():
    return CACHE / 'osm_urakami.json.gz'


def _load_osm():
    global _OSM
    if _OSM is not None:
        return _OSM
    slim = CACHE / 'osm_urakami_layers.json.gz'
    if slim.exists():
        with gzip.open(slim, 'rt') as f:
            _OSM = json.load(f)
        return _OSM
    raw_path = _osm_cache_path()
    if not raw_path.exists():
        return None
    with gzip.open(raw_path, 'rt') as f:
        raw = json.load(f)
    _OSM = _slim_osm(raw)
    try:
        with gzip.open(slim, 'wt') as f:
            json.dump(_OSM, f)
    except Exception:
        pass
    return _OSM


def _slim_osm(raw):
    buildings, roads, water, leisure = [], [], [], []
    for e in raw.get('elements') or []:
        tags = e.get('tags') or {}
        geom = e.get('geometry') or []
        if len(geom) < 2:
            continue
        xy = [(float(p['lon']), float(p['lat'])) for p in geom]
        if 'building' in tags:
            buildings.append(xy)
        elif tags.get('natural') == 'water' or tags.get('waterway') in (
                'river', 'riverbank', 'stream', 'canal', 'drain') or tags.get('water'):
            water.append(xy)
        elif 'leisure' in tags:
            leisure.append({'xy': xy, 'kind': tags.get('leisure') or ''})
        elif 'highway' in tags:
            roads.append({'xy': xy, 'cls': tags.get('highway') or 'road'})
    return {'buildings': buildings, 'roads': roads, 'water': water, 'leisure': leisure}


# ---------------------------------------------------------------------------
# Draw OSM as satellite-styled overlays
# ---------------------------------------------------------------------------

def _project_ring(cam, xy):
    pts = []
    for lon, lat in xy:
        pts.append(cam(lon, lat))
    return pts


def _visible(xy, cam, pad=80):
    # cheap reject using first/mid/last vertices
    if not xy:
        return False
    sample = xy[0], xy[len(xy) // 2], xy[-1]
    hit = 0
    for lon, lat in sample:
        x, y = cam(lon, lat)
        if -pad <= x <= W + pad and -pad <= y <= H + pad:
            hit += 1
    return hit > 0


def _sample(arr, cam, xy):
    lon = sum(p[0] for p in xy) / len(xy)
    lat = sum(p[1] for p in xy) / len(xy)
    x, y = cam(lon, lat)
    ix, iy = int(round(x)), int(round(y))
    if 0 <= iy < arr.shape[0] and 0 <= ix < arr.shape[1]:
        return tuple(int(v) for v in arr[iy, ix])
    return (150, 140, 128)


def _draw_osm(im, cam, osm):
    arr = np.asarray(im)
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    # Water: a light darken so the S2 river keeps its tone (no cartoon blue).
    for xy in osm.get('water') or []:
        if not _visible(xy, cam):
            continue
        pts = _project_ring(cam, xy)
        closed = len(pts) >= 3 and (xy[0][0] - xy[-1][0]) ** 2 + (xy[0][1] - xy[-1][1]) ** 2 < 1e-8
        if closed:
            d.polygon(pts, fill=(20, 40, 52, 70))
        elif len(pts) >= 2:
            d.line(pts, fill=(24, 48, 60, 90), width=10, joint='curve')

    # Only real pitches/stadiums, lightly, so S2 grass still reads.
    for item in osm.get('leisure') or []:
        xy = item['xy']
        if not _visible(xy, cam) or len(xy) < 3:
            continue
        kind = item.get('kind') or ''
        if kind not in ('pitch', 'stadium'):
            continue
        pts = _project_ring(cam, xy)
        d.polygon(pts, fill=(52, 102, 56, 55))

    # building drop-shadow then fill
    shadow = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    bld = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bld)
    n = 0
    for xy in osm.get('buildings') or []:
        if not _visible(xy, cam) or len(xy) < 3:
            continue
        pts = _project_ring(cam, xy)
        col = _sample(arr, cam, xy)
        # pull toward a rooftop (warmer, slightly brighter) so footprints read
        roof = (
            int(0.55 * col[0] + 0.45 * 168),
            int(0.55 * col[1] + 0.45 * 156),
            int(0.55 * col[2] + 0.45 * 142),
        )
        sd.polygon([(p[0] + 1.4, p[1] + 1.8) for p in pts], fill=(20, 18, 14, 70))
        bd.polygon(pts, fill=roof + (130,), outline=(
            max(0, roof[0] - 22), max(0, roof[1] - 22), max(0, roof[2] - 22), 160))
        n += 1
        if n > 14000:
            break
    ov = Image.alpha_composite(ov, shadow)
    ov = Image.alpha_composite(ov, bld)

    road = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(road)
    width = {
        'motorway': 9, 'trunk': 8, 'primary': 7, 'secondary': 5,
        'tertiary': 4, 'residential': 3, 'unclassified': 3, 'service': 2,
        'footway': 1, 'path': 1, 'cycleway': 2,
    }
    for item in osm.get('roads') or []:
        xy = item['xy']
        if not _visible(xy, cam) or len(xy) < 2:
            continue
        pts = _project_ring(cam, xy)
        w = width.get(item.get('cls') or '', 3)
        rd.line(pts, fill=(200, 194, 182, 70), width=max(1, w), joint='curve')
    ov = Image.alpha_composite(ov, road)

    out = Image.alpha_composite(im.convert('RGBA'), ov)
    im.paste(out.convert('RGB'))


def _grade(im):
    """Warm, slightly contrasty grade + fine grain so S2 reads closer to the ref."""
    arr = np.asarray(im).astype(np.float32)
    # warmth
    arr[:, :, 0] = arr[:, :, 0] * 1.04 + 2
    arr[:, :, 1] = arr[:, :, 1] * 1.00
    arr[:, :, 2] = arr[:, :, 2] * 0.97
    arr = (arr - 128.0) * 1.10 + 128.0
    rng = np.random.default_rng(9)
    grain = rng.normal(0.0, 5.5, arr.shape).astype(np.float32)
    arr = np.clip(arr + grain, 0, 255).astype(np.uint8)
    im.paste(Image.fromarray(arr, 'RGB'))


def _grade_to_ref(im):
    """Match GSI plate colour to the Nagasaki dive/rings ref (drop captions / rings)."""
    global _REF_STATS
    if _REF_STATS is None:
        candidates = [
            ROOT / 'QA' / 'refs' / 'ref4_dive_t8.50.jpg',
            Path('/tmp/ref4_full/rings_9.0.jpg'),
        ]
        ref_path = next((c for c in candidates if c.is_file()), None)
        if ref_path is None:
            _REF_STATS = False
        else:
            ref = np.asarray(Image.open(ref_path).convert('RGB'), np.float32)
            rr, gg, bb = ref[:, :, 0], ref[:, :, 1], ref[:, :, 2]
            lum = rr * 0.299 + gg * 0.587 + bb * 0.114
            sat = ref.max(2) - ref.min(2)
            keep = (lum < 210) & ~((sat > 70) & (rr > gg + 10) & (rr > 140))
            keep[0:90, :] = False
            keep[-90:, :] = False
            pix = ref[keep]
            _REF_STATS = dict(mean=pix.mean(0), std=np.maximum(pix.std(0), 1.0))
    if not _REF_STATS:
        _grade(im)
        return
    arr = np.asarray(im).astype(np.float32)
    mean, std = arr.reshape(-1, 3).mean(0), np.maximum(arr.reshape(-1, 3).std(0), 1.0)
    tgt = _REF_STATS
    arr = (arr - mean) / std * tgt['std'] + tgt['mean']
    im.paste(Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB'))


def _attribute(im, text=None):
    """GSI (or fallback) credit. Small, bottom-left — not a copied Esri/Coggnize mark."""
    d = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype(
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
    except Exception:
        font = ImageFont.load_default()
    text = text or ATTR
    x, y = 10, H - 22
    d.text((x + 1, y + 1), text, font=font, fill=(0, 0, 0, 180))
    d.text((x, y), text, font=font, fill=(230, 228, 220, 210))
