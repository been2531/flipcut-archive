#!/usr/bin/env python3
"""Build the regional base-map plates used by `modules.basemap_region`.

The factory shipped a single 4096 px *world* mercator (``bm_land_ne_bathy_4096``).
A 1080×1920 frame at hd=1.25° upsamples that plate ~135×, so the Inchon coast
became 30 px stair blocks and the sea/land boundary stopped matching the Natural
Earth coastline the overlays draw. This tool bakes **regional plates** from
100 % public-domain NASA imagery (GIBS WMTS, EPSG:3857) at the resolution each
camera needs, and grades them with the factory look (photographic land, deep-teal
sea) so a region switch is a sharpness step, not a tone jump.

Sources (all public domain, no credit required — NASA/GIBS terms):
  * BlueMarble_NextGeneration (NASA, 500 m global, cloud-free composite, z8) for
    the wide Korean-peninsula plate. Landsat z10 was tried first for the wide
    plate and rejected: the WELD annual mosaic leaves dark rectangular scene
    rims over open water (measured on the built plate), which read as a glass
    grid at hd 4–8°.
  * Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual 1999-12-01 z12
    (NASA/USGS WELD, 30 m) for the Inchon/Seoul city-scale plate. Do not use
    the 2000-12-01 composite (7.95 % scan-gap dashes over Korea); 2002+ has no
    tiles at all (the annual Time range ends 2000-12-01).

The coastline is not taken from the photograph: the sea/land split comes from the
Natural Earth 10m admin-0 polygons (public domain) that the rest of the factory
already projects, so the plate's coast agrees with the overlays to the pixel.

Usage
-----
    python3 tools/prep_region_plates.py --check        # what would be built
    python3 tools/prep_region_plates.py korea_bm8      # one plate
    python3 tools/prep_region_plates.py                # every plate
    python3 tools/prep_region_plates.py --tiles DIR    # tile cache (default
                                                       # research/gibs/tiles)
Output: ``data/basemap_cache/regions/<name>.jpg`` + ``index.json`` (bbox,
pixels, zoom, source, licence, sha256) for `modules.basemap_region`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT_DIR = ROOT / 'data' / 'basemap_cache' / 'regions'
DEFAULT_TILES = Path('/workspace/research/gibs/tiles')

GIBS = ('https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{layer}/default/'
        '{time}/{tms}/{z}/{row}/{col}.jpeg')

# The factory grade (same constants as tools/prep_basemap.py so a region plate
# and the world plate read as one map).
SEA_BASE = (8, 48, 66)
SEA_DETAIL = 0.85
LAND_SAT = 1.02
LAND_CONTRAST = 1.03
LAND_BRIGHT = 1.02
SEA_PHOTO = 0.12          # photographed water kept under the teal (coasts read real)
SEA_MOD = (0.80, 1.22)    # clamped detail modulation (no crushed/glowing ocean)

# Plate specs. `ppd_lat` is the plate's pixels per degree of latitude at the
# box centre — the number the BASEMAP_RES gate divides the frame's needs by.
SPECS = [
    dict(
        name='korea_bm8',
        layer='BlueMarble_NextGeneration', time='default',
        tms='GoogleMapsCompatible_Level8', z=8,
        bbox=(123.0, 30.5, 131.6, 46.2), ppd_lat=228.0,
        licence='Public domain (NASA Blue Marble Next Generation, via NASA GIBS)',
        credit=False, repair=False, smooth=1.2, calibrate_to='incheon_ls12',
        note='wide Korean peninsula (hook / 38th parallel / front / Pusan) '
             '— Landsat z10 was tried first and rejected: the WELD scenes leave '
             'dark rectangular rims over open water at this scale',
    ),
    dict(
        name='incheon_ls12',
        layer='Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual',
        time='1999-12-01', tms='GoogleMapsCompatible_Level12', z=12,
        bbox=(125.30, 36.02, 128.10, 38.98), ppd_lat=1536.0,
        licence=('Public domain (NASA/USGS Landsat WELD annual true-colour '
                 'composite 1999, via NASA GIBS)'),
        credit=False, repair=True,
        note='Inchon / Wolmido / Seoul city scale (ships, tide, landing, supply)',
    ),
    dict(
        name='bering_bm8',
        # the bbox is given in CONTINUOUS longitude: 171°E .. 189°E, i.e. it
        # crosses the 180° meridian. The Diomedes straddle the date line, so a
        # plate that stopped at ±180 could never cover a camera centred on it
        # and the strait fell back to the 4096 px world plate.
        layer='BlueMarble_NextGeneration', time='default',
        tms='GoogleMapsCompatible_Level8', z=8,
        bbox=(166.0, 60.0, 196.0, 70.0), ppd_lat=423.0,
        licence='Public domain (NASA Blue Marble Next Generation, via NASA GIBS)',
        credit=False, repair=False, smooth=2.0, calibrate_to='korea_bm8',
        sea_detail=0.30,
        note='Bering Strait / Diomede Islands (date line, 3.8 km gap) — a plate '
             'that wraps the dateline (continuous lon 166..196). The sea is '
             'open water at 500 m, so the detail modulation is halved and the '
             'plate is blurred 1.6 px: at 8-bit JPEG block size the band-pass '
             'was printing the tile grid as squares',
    ),
    dict(
        name='fundy_bm8',
        layer='BlueMarble_NextGeneration', time='default',
        tms='GoogleMapsCompatible_Level8', z=8,
        bbox=(-67.40, 43.60, -62.80, 46.60), ppd_lat=423.0,
        licence='Public domain (NASA Blue Marble Next Generation, via NASA GIBS)',
        credit=False, repair=False, smooth=1.4, calibrate_to='korea_bm8',
        sea_detail=0.45,
        note='Bay of Fundy / Minas Basin / Petitcodiac (the 16 m tide, the bore, '
             'Hopewell Rocks) — the third 80 s test episode needs a coast at '
             'hd 2–4 that the 4096 world plate cannot hold',
    ),
    dict(
        name='japan_bm8',
        # BrandMap template: one country read at 1080×1920 with its admin-1
        # (prefecture) mesh visible — the 4096 px world plate upsamples ~7× at
        # hd 6-8° and the prefecture borders land on stair blocks.
        layer='BlueMarble_NextGeneration', time='default',
        tms='GoogleMapsCompatible_Level8', z=8,
        bbox=(125.0, 26.5, 149.0, 47.5), ppd_lat=231.0,
        licence='Public domain (NASA Blue Marble Next Generation, via NASA GIBS)',
        credit=False, repair=False, smooth=0.8, calibrate_to='korea_bm8',
        note='Japan (Kyushu..Hokkaido) for the BrandMap template — prefecture-scale '
             'beats at hd 3-8° and the wide hook at hd 20°',
    ),
    dict(
        name='germany_bm8',
        # BrandMap ep 2. The box must cover every BEAT's camera rect, not just the
        # country: BMW's Bavaria beat at hd 9.2 reaches 43.7 N, and a plate that
        # stopped at 44.6 N silently fell back to the 4096 px world plate for the
        # whole frame (blurred land, and the world plate's bright blue sea next to
        # the regional teal). 280 px/deg is BMNG z8's own resolution at this
        # latitude, so the plate is downsampled from the source, never above it.
        layer='BlueMarble_NextGeneration', time='default',
        tms='GoogleMapsCompatible_Level8', z=8,
        bbox=(3.9, 42.4, 16.9, 57.8), ppd_lat=280.0,
        licence='Public domain (NASA Blue Marble Next Generation, via NASA GIBS)',
        credit=False, repair=False, smooth=0.8, calibrate_to='japan_bm8',
        note='Germany (16 Länder) for the BrandMap template — state-scale beats at '
             'hd 3-5° and the wide hook at hd 12°',
    ),
    dict(
        name='usa_bm8',
        # BrandMap ep 3. Continental US at 150 px/deg: large enough for the
        # state beats (hd 7-9) and small enough to stay a sane JPEG (~3 MB).
        # The hook (hd ~78) is deliberately NOT covered — at that scale the
        # 4096 px world plate is a 1.7x upsample, which is fine for a wide
        # establishing frame, and a plate big enough to cover it would be
        # ~200 MP.
        layer='BlueMarble_NextGeneration', time='default',
        tms='GoogleMapsCompatible_Level8', z=8,
        bbox=(-125.5, 24.0, -66.5, 49.5), ppd_lat=150.0, lakes=True,
        licence='Public domain (NASA Blue Marble Next Generation, via NASA GIBS)',
        credit=False, repair=False, smooth=0.8, calibrate_to='japan_bm8',
        note='contiguous United States for the BrandMap template — state beats at '
             'hd 7-9°',
    ),
    dict(
        name='usa_wide_bm8',
        # The hook frame for ep 3. `usa_bm8` covers the beats but not a 56°-wide
        # opening frame (the 4096 px world plate would serve it at a 1.7x
        # upsample); this coarse plate covers the whole continent so the picker
        # still lands on public-domain GIBS imagery at hd 78.
        layer='BlueMarble_NextGeneration', time='default',
        tms='GoogleMapsCompatible_Level8', z=8,
        bbox=(-130.0, 18.0, -58.0, 53.0), ppd_lat=45.0, lakes=True,
        licence='Public domain (NASA Blue Marble Next Generation, via NASA GIBS)',
        credit=False, repair=False, smooth=0.8, calibrate_to='japan_bm8',
        note='North America wide plate for the BrandMap US hook (hd ~78°)',
    ),
]

NE_SHP = Path('/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp')
NE_WANT = ('South Korea', 'North Korea', 'China', 'Japan', 'Russia', 'United States of America',
           'Canada', 'Germany', 'France', 'Poland', 'Czechia', 'Austria', 'Switzerland',
           'Netherlands', 'Belgium', 'Denmark', 'Luxembourg', 'Mexico',
           # everything else the Germany plate's box sees: without these the
           # Adriatic stayed photographic bright blue (unmasked = "land") and
           # read as a lake of neon next to the factory teal.
           'Italy', 'Slovenia', 'Croatia', 'Bosnia and Herzegovina', 'Hungary',
           'Slovakia', 'Serbia', 'Montenegro', 'Albania', 'Sweden', 'Norway',
           'United Kingdom', 'Ireland', 'Lithuania', 'Belarus')


# --------------------------------------------------------------------------- #
# mercator helpers (fractions of the world square, EPSG:3857)
# --------------------------------------------------------------------------- #
def yfrac(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1.0 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2.0


def lat_of_yfrac(f):
    return math.degrees(math.atan(math.sinh(math.pi * (1.0 - 2.0 * f))))


def xfrac(lon):
    return (lon + 180.0) / 360.0


def plate_geometry(spec):
    """Plate pixel size and its mercator fractions (pixel-edge bounds)."""
    lon0, lat0, lon1, lat1 = spec['bbox']
    x0, x1 = xfrac(lon0), xfrac(lon1)
    y0, y1 = yfrac(lat1), yfrac(lat0)          # top edge, bottom edge
    mid = 0.5 * (lat0 + lat1)
    world = spec['ppd_lat'] * 360.0 * math.cos(math.radians(mid))
    w = int(round((x1 - x0) * world))
    h = int(round((y1 - y0) * world))
    return dict(x0=x0, x1=x1, y0=y0, y1=y1, w=w, h=h, world=world,
                ppd_lat=world / 360.0 / max(0.08, math.cos(math.radians(mid))),
                ppd_lon=world / 360.0, mid_lat=mid)


# --------------------------------------------------------------------------- #
# tiles
# --------------------------------------------------------------------------- #
def tile_path(tiles, spec, z, col, row):
    n = 2 ** int(z)
    return Path(tiles) / f"{spec['layer']}@{spec['time']}" / str(z) / f'{int(col) % n}_{int(row)}.jpg'


def fetch_tile(tiles, spec, z, col, row, retries=3):
    p = tile_path(tiles, spec, z, col, row)
    if p.is_file() and p.stat().st_size > 400:
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    n = 2 ** int(z)
    # a plate that straddles the dateline asks for col > n; the tiles wrap
    url = GIBS.format(layer=spec['layer'], time=spec['time'], tms=spec['tms'],
                      z=z, row=row, col=int(col) % n)
    err = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'flipcut-ggt/1.0'})
            data = urllib.request.urlopen(req, timeout=45).read()
            if len(data) < 400:
                raise IOError(f'short tile {len(data)}B')
            p.write_bytes(data)
            return p
        except Exception as e:                                   # noqa: BLE001
            err = e
            time.sleep(1.0 + i)
    raise IOError(f'tile {z}/{col}/{row}: {err}')


def _prefetch(spec, tiles, z, tx0, tx1, ty0, ty1, workers=8, log=print, limit=None):
    """Download the tile block with a small thread pool (cache hit = no-op)."""
    import concurrent.futures as cf
    have = 0
    jobs = []
    for col in range(tx0, tx1):
        for row in range(ty0, ty1):
            p = tile_path(tiles, spec, z, col, row)
            if p.is_file() and p.stat().st_size > 400:
                have += 1
            else:
                jobs.append((col, row))
    if not jobs:
        log(f'  {have} tiles cached')
        return 0
    total_missing = len(jobs)
    if limit:
        jobs = jobs[:limit]
    log(f'  fetching {len(jobs)} of {total_missing} missing tiles ({have} cached)')
    errors = 0

    def one(job):
        nonlocal errors
        try:
            fetch_tile(tiles, spec, z, job[0], job[1])
        except Exception:                                        # noqa: BLE001
            errors += 1

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(one, jobs))
    if errors:
        log(f'  {errors} tile(s) failed')
    return max(0, total_missing - (len(jobs) - errors))


def build_photo(spec, geo, tiles, log=print):
    """Stitch the plate photo band by band (bounded memory)."""
    z = spec['z']
    n = 2 ** z
    src = 256.0 * n
    scale = geo['world'] / src                     # plate px per source px
    tx0 = int(math.floor(geo['x0'] * n))
    tx1 = int(math.ceil(geo['x1'] * n))
    ty0 = int(math.floor(geo['y0'] * n))
    ty1 = int(math.ceil(geo['y1'] * n))
    ncol, nrow = tx1 - tx0, ty1 - ty0
    log(f'  tiles {ncol}×{nrow} = {ncol * nrow} at z{z}')
    _prefetch(spec, tiles, z, tx0, tx1, ty0, ty1, log=log)
    full_w = int(round(ncol * 256 * scale))
    full_h = int(round(nrow * 256 * scale))
    canvas = Image.new('RGB', (full_w, full_h), (0, 0, 0))
    band = max(1, int(math.ceil(3.0e6 / max(1, ncol * 256))))   # ~3 Mpx per band
    for r0 in range(0, nrow, band):
        r1 = min(nrow, r0 + band)
        strip = Image.new('RGB', (ncol * 256, (r1 - r0) * 256), (0, 0, 0))
        miss = 0
        for i in range(ncol):
            for j in range(r0, r1):
                try:
                    t = Image.open(fetch_tile(tiles, spec, z, tx0 + i, ty0 + j))
                    strip.paste(t.convert('RGB'), (i * 256, (j - r0) * 256))
                except Exception:                                # noqa: BLE001
                    miss += 1
        if miss:
            log(f'  band {r0}: {miss} tile(s) missing')
        py0 = int(round(r0 * 256 * scale))
        py1 = int(round(r1 * 256 * scale))
        strip = strip.resize((full_w, max(1, py1 - py0)), Image.LANCZOS)
        canvas.paste(strip, (0, py0))
        log(f'  band {r0}-{r1}/{nrow}')
    # crop to the requested box
    cx = int(round(geo['x0'] * geo['world'] - tx0 / n * geo['world']))
    cy = int(round(geo['y0'] * geo['world'] - ty0 / n * geo['world']))
    plate = canvas.crop((cx, cy, cx + geo['w'], cy + geo['h']))
    if geo['x0'] < 1.0 < geo['x1']:
        plate = _seam_fix(plate, geo, log=log)
    return plate


def _seam_fix(im, geo, band=5, log=print):
    """Blend across the 180° seam of a dateline plate.

    The 256 px source tiles meet at the antimeridian with a 3–4 px dark seam
    (the mosaic's own edge), and because the plate now carries that seam in its
    *middle* it reads as a drawn border down the whole frame. The band is
    replaced by a linear blend of the columns just outside it, which is exact
    for the open water and invisible over land at this scale.
    """
    arr = np.asarray(im.convert('RGB')).astype(np.float32)
    h, w = arr.shape[:2]
    sx = int(round((1.0 - float(geo['x0'])) * float(geo['world'])))
    if not (band + 1 <= sx < w - band - 1):
        return im
    left = arr[:, sx - band - 1, :].copy()
    right = arr[:, sx + band + 1, :].copy()
    for i in range(-band, band + 1):
        t = (i + band) / float(2 * band)
        arr[:, sx + i, :] = left * (1.0 - t) + right * t
    log(f'  dateline seam blended at x={sx} (±{band} px)')
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


# --------------------------------------------------------------------------- #
# artifact repair (Landsat WELD scan gaps / no-data speckle)
# --------------------------------------------------------------------------- #
def repair_artifacts(im, log=print):
    """Median-replace no-data pixels (black speckle, red scan-gap stripes).

    WELD's annual composite leaves black speckle over water and a red/black
    diagonal band at some path/row edges. Left in, they read as damage at city
    zoom. Two median passes fill them with the surrounding scene; the second
    pass reaches the 5–7 px bands.
    """
    arr = np.asarray(im.convert('RGB'))
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    dark = (r < 9) & (g < 9) & (b < 9)
    red = (r > 95) & (r > g + 55) & (r > b + 55)
    bad = dark | red
    frac = float(bad.mean())
    log(f'  artifacts: {frac * 100:.2f}% pixels ({dark.sum()} dark, {red.sum()} red)')
    if frac == 0:
        return im, frac
    out = im.convert('RGB')
    for k in (5, 7):
        if bad.mean() < 0.0005:
            break
        med = out.filter(ImageFilter.MedianFilter(k))
        a = np.asarray(out).copy()
        m = np.asarray(med)
        a[bad] = m[bad]
        out = Image.fromarray(a)
        bad = np.asarray(out)
        # re-evaluate the same predicates on the filled image
        rr = bad[:, :, 0].astype(np.int16)
        gg = bad[:, :, 1].astype(np.int16)
        bb = bad[:, :, 2].astype(np.int16)
        bad = ((rr < 9) & (gg < 9) & (bb < 9)) | ((rr > 95) & (rr > gg + 55) & (rr > bb + 55))
        log(f'  after median {k}: {float(bad.mean()) * 100:.3f}% still flagged')
    return out, frac


# --------------------------------------------------------------------------- #
# Natural Earth sea/land mask
# --------------------------------------------------------------------------- #
_NE_RINGS = None


def ne_rings(want=NE_WANT):
    """Interior/exterior rings of the named admin-0 countries (10m, PD)."""
    global _NE_RINGS
    if _NE_RINGS is None:
        import shapefile
        from shapely.geometry import shape
        r = shapefile.Reader(str(NE_SHP))
        fields = [f[0] for f in r.fields[1:]]
        out = {}
        for rec, shp in zip(r.iterRecords(), r.iterShapes()):
            d = dict(zip(fields, rec))
            name = str(d.get('ADMIN') or '').strip()
            if name not in want:
                continue
            geom = shape(shp.__geo_interface__)
            polys = []
            for gg in (getattr(geom, 'geoms', None) or [geom]):
                try:
                    polys.append([list(gg.exterior.coords)]
                                 + [list(i.coords) for i in gg.interiors])
                except Exception:                                # noqa: BLE001
                    continue
            out[name] = polys
        _NE_RINGS = out
    return _NE_RINGS


def lake_rings(spec):
    """Outer rings of NE 10m lakes inside the plate box (public domain)."""
    import shapefile

    p = Path('/workspace/research/lakes/ne_10m_lakes.shp')
    if not p.is_file():
        return []
    bbox = spec['bbox']
    r = shapefile.Reader(str(p))
    out = []
    for shp in r.iterShapes():
        xs, ys, xe, ye = shp.bbox
        if xe < bbox[0] or xs > bbox[2] or ye < bbox[1] or ys > bbox[3]:
            continue
        pts = shp.points
        parts = list(shp.parts) + [len(pts)]
        for i in range(len(parts) - 1):
            ring = pts[parts[i]:parts[i + 1]]
            if len(ring) >= 3:
                out.append(ring)
    return out


def land_mask(geo, want=NE_WANT, lake_spec=None):
    """255 = land, 0 = sea, rasterised from NE 10m admin-0 polygons.

    `lake_spec` also punches out the NE 10m lakes layer: without it the Great
    Lakes are graded as LAND (BMNG's deep-navy water crushed to near-black by the
    land curve), so the Michigan beat reads as a state floating on a void.
    """
    m = Image.new('L', (geo['w'], geo['h']), 0)
    d = ImageDraw.Draw(m)
    world = geo['world']
    for name, polys in ne_rings(want).items():
        for poly in polys:
            for k, ring in enumerate(poly):
                xs = [xfrac(lo) for lo, _la in ring]
                shift = 0.0
                if xs and max(xs) < geo['x0']:
                    # the ring sits on the far side of the dateline (Natural
                    # Earth splits there): lift it one turn into the plate
                    shift = 1.0
                pts = [((xfrac(lo) + shift - geo['x0']) * world,
                        (yfrac(la) - geo['y0']) * world) for lo, la in ring]
                if len(pts) >= 3:
                    d.polygon(pts, fill=0 if k else 255)
    if lake_spec:
        for ring in lake_rings(lake_spec):
            pts = [((xfrac(lo) - geo['x0']) * world, (yfrac(la) - geo['y0']) * world)
                   for lo, la in ring]
            if len(pts) >= 3:
                d.polygon(pts, fill=0)
    return m


# --------------------------------------------------------------------------- #
# grade (photographic land, factory sea)
# --------------------------------------------------------------------------- #
def grade(photo, mask, strip=384, log=print, sea_detail=None, sea_photo=None):
    """Composite the factory look: graded photo on land, teal sea from the mask.

    The sea's luminance detail is a *band-pass against a 40 px baseline*, not
    against the plate mean: centring on the plate mean made the whole ocean sit
    at mod≈0.6 (measured sea 5,29,41 vs the factory 8,48,66) because water is
    much darker than land. Against a local baseline the ocean keeps its
    turbidity/mudflat structure while sitting on SEA_BASE.
    """
    w, h = photo.size
    src = np.asarray(photo.convert('RGB'))
    m = np.asarray(mask.filter(ImageFilter.GaussianBlur(1.0)), dtype=np.float32) / 255.0
    out = np.empty((h, w, 3), dtype=np.uint8)
    lum_img = photo.convert('L').filter(ImageFilter.MedianFilter(5))
    lo = np.asarray(lum_img.filter(ImageFilter.GaussianBlur(2)), dtype=np.float32)
    base = np.asarray(lum_img.filter(ImageFilter.GaussianBlur(40)), dtype=np.float32)
    det = lo - base
    sea_px = m < 0.5
    scale = float(np.percentile(np.abs(det[sea_px]), 95)) if sea_px.any() else 1.0
    scale = max(scale, 1e-6)
    for y0 in range(0, h, strip):
        y1 = min(h, y0 + strip)
        sl = slice(y0, y1)
        a = src[sl].astype(np.float32)
        af = a / 255.0
        lum = af.mean(2, keepdims=True)
        land = np.clip((af - lum) * LAND_SAT + lum, 0, 1)
        land = np.clip((land - 0.5) * LAND_CONTRAST + 0.5, 0, 1) * LAND_BRIGHT
        land = np.clip(land * 255.0, 0, 255)
        d = np.clip(det[sl] / scale, -1.0, 1.0)
        sd = SEA_DETAIL if sea_detail is None else float(sea_detail)
        mod = np.clip(1.0 + sd * d, SEA_MOD[0], SEA_MOD[1])
        sea = np.array(SEA_BASE, np.float32)[None, None, :] * mod[:, :, None]
        sp = SEA_PHOTO if sea_photo is None else float(sea_photo)
        sea = sea * (1.0 - sp) + a * sp
        wmask = m[sl][:, :, None]
        out[sl] = np.clip(land * wmask + sea * (1.0 - wmask), 0, 255).astype(np.uint8)
    return Image.fromarray(out)


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def calibrate(plate, mask, target, log=print):
    """Tone-match a plate's land/sea means to another plate (per channel).

    Blue Marble Next Generation and Landsat come from different compositing
    pipelines: BMNG land is dark and saturated, Landsat carries atmosphere.
    Without this, a glide that crosses from the wide plate to the city plate
    (Pusan → Inchon) flashed. Gains are per channel and per region (land, sea),
    clipped to 0.5–4× so a single dark region cannot blow the plate out.
    """
    if not target:
        return plate, None
    # Strip-wise: a 27 MP plate is 331 MB as float32 and a second copy is what
    # the US bake died on (OOM kill) once the lakes mask pushed the peak higher.
    src = np.asarray(plate)
    h, w = src.shape[:2]
    m = np.asarray(mask) == 0
    info = {}
    gains = {}
    for key, sel in (('sea', m), ('land', ~m)):
        tgt = target.get(key)
        if not tgt or not sel.any():
            continue
        tot = np.zeros(3, np.float64)
        n = 0
        for y0 in range(0, h, 512):
            sl = slice(y0, min(h, y0 + 512))
            sub = src[sl].astype(np.float32)
            s2 = sel[sl]
            tot += sub[s2].sum(0, dtype=np.float64)
            n += int(s2.sum())
        cur = tot / max(1, n)
        gains[key] = np.clip(np.asarray(tgt, np.float32) / np.maximum(cur, 1e-3), 0.5, 4.0)
        info[key] = dict(before=[round(float(v), 1) for v in cur],
                         target=[float(v) for v in tgt],
                         gain=[round(float(v), 3) for v in gains[key]])
        log(f'  calibrate {key}: {info[key]["before"]} -> {tgt} gain {info[key]["gain"]}')
    out = np.empty((h, w, 3), np.uint8)
    for y0 in range(0, h, 512):
        sl = slice(y0, min(h, y0 + 512))
        sub = src[sl].astype(np.float32)
        s2, l2 = m[sl], ~m[sl]
        if 'sea' in gains:
            sub[s2] = np.clip(sub[s2] * gains['sea'][None, :], 0, 255)
        if 'land' in gains:
            sub[l2] = np.clip(sub[l2] * gains['land'][None, :], 0, 255)
        out[sl] = sub.astype(np.uint8)
    return Image.fromarray(out), info


def _target_means(name):
    """Land/sea means recorded for an already-built plate (index.json)."""
    p = OUT_DIR / 'index.json'
    if not p.is_file():
        return None
    try:
        doc = json.loads(p.read_text())
    except Exception:                                            # noqa: BLE001
        return None
    for e in doc.get('plates') or []:
        if e.get('name') == name:
            return {'land': e.get('land_rgb_mean'), 'sea': e.get('sea_rgb_mean')}
    return None


def build(spec, tiles, log=print):
    geo = plate_geometry(spec)
    log(f'[{spec["name"]}] {geo["w"]}×{geo["h"]} px, '
        f'{geo["ppd_lat"]:.0f} px/deg lat, bbox {spec["bbox"]}')
    photo = build_photo(spec, geo, tiles, log=log)
    if spec.get('smooth'):
        # a 500 m source upsampled ~3× and gain-matched shows its grain; the
        # wide beats are read at hd 4–8° where the reference is smooth anyway
        photo = photo.filter(ImageFilter.GaussianBlur(float(spec['smooth'])))
        log(f'  smoothed r={spec["smooth"]}')
    frac = 0.0
    if spec.get('repair'):
        photo, frac = repair_artifacts(photo, log=log)
    mask = land_mask(geo, lake_spec=(spec if spec.get('lakes') else None))
    sea_frac = 1.0 - float(np.asarray(mask).mean()) / 255.0
    log(f'  sea fraction {sea_frac * 100:.1f}%')
    plate = grade(photo, mask, log=log, sea_detail=spec.get('sea_detail'),
                  sea_photo=spec.get('sea_photo'))
    photo = None
    calib = None
    if spec.get('calibrate_to'):
        plate, calib = calibrate(plate, mask, _target_means(spec['calibrate_to']), log=log)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f'{spec["name"]}.jpg'
    plate.save(out, quality=90, subsampling=0)
    arr = np.asarray(plate).astype(np.float32)
    sea_m = np.asarray(mask) == 0
    entry = dict(
        name=spec['name'], file=str(out.relative_to(ROOT)),
        x0=round(geo['x0'], 8), x1=round(geo['x1'], 8),
        y0=round(geo['y0'], 8), y1=round(geo['y1'], 8),
        w=geo['w'], h=geo['h'],
        lon0=spec['bbox'][0], lat0=spec['bbox'][1],
        lon1=spec['bbox'][2], lat1=spec['bbox'][3],
        ppd_lat=round(geo['ppd_lat'], 1), ppd_lon=round(geo['ppd_lon'], 1),
        src=dict(layer=spec['layer'], time=spec['time'], tms=spec['tms'],
                 z=spec['z'], epsg=3857,
                 endpoint='https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/'),
        licence=spec['licence'], credit_required=spec['credit'],
        note=spec['note'],
        repaired_pct=round(frac * 100, 3),
        calibration=calib,
        sea_fraction=round(sea_frac, 4),
        sea_rgb_mean=[round(float(v), 1) for v in arr[sea_m].mean(0)] if sea_m.any() else None,
        land_rgb_mean=[round(float(v), 1) for v in arr[~sea_m].mean(0)],
        sha256_16=hashlib.sha256(out.read_bytes()).hexdigest()[:16],
        bytes=out.stat().st_size,
    )
    log(f'  -> {out.relative_to(ROOT)}  {entry["bytes"] / 1e6:.1f} MB  '
        f'sha {entry["sha256_16"]}')
    return entry


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('names', nargs='*', help='plate names (default: all)')
    ap.add_argument('--tiles', default=str(DEFAULT_TILES))
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--fetch-only', action='store_true',
                    help='download the tile block only (bounded-time prep)')
    ap.add_argument('--max-tiles', type=int, default=None,
                    help='with --fetch-only: download at most N tiles per call')
    a = ap.parse_args(argv)
    todo = [s for s in SPECS if not a.names or s['name'] in a.names]
    index_p = OUT_DIR / 'index.json'
    index = json.loads(index_p.read_text()) if index_p.is_file() else {'plates': []}
    keep = {p['name']: p for p in index.get('plates', [])}
    if a.check:
        for s in todo:
            geo = plate_geometry(s)
            print(f'{s["name"]}: {geo["w"]}×{geo["h"]} px '
                  f'({geo["w"] * geo["h"] / 1e6:.1f} MP), {geo["ppd_lat"]:.0f} px/deg, '
                  f'{s["layer"]} z{s["z"]}, out {OUT_DIR.name}/{s["name"]}.jpg')
        return 0
    for s in todo:
        if a.fetch_only:
            geo = plate_geometry(s)
            z = s['z']
            n = 2 ** z
            tx0 = int(math.floor(geo['x0'] * n))
            tx1 = int(math.ceil(geo['x1'] * n))
            ty0 = int(math.floor(geo['y0'] * n))
            ty1 = int(math.ceil(geo['y1'] * n))
            left = _prefetch(s, Path(a.tiles), z, tx0, tx1, ty0, ty1,
                             workers=int(os.environ.get('GGT_TILE_WORKERS', '10')),
                             limit=a.max_tiles)
            print(f'{s["name"]}: {tx1 - tx0}×{ty1 - ty0} tiles, {left} still missing')
            continue
        keep[s['name']] = build(s, Path(a.tiles))
        # a spec that was renamed/removed must not leave a stale plate entry
        for k in [k for k in keep if not (OUT_DIR / f'{k}.jpg').is_file()]:
            keep.pop(k)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        index_p.write_text(json.dumps(
            dict(version=1, source_endpoint='NASA GIBS WMTS EPSG:3857',
                 licence='Public domain — NASA/USGS imagery; coastline Natural Earth (PD)',
                 plates=[keep[k] for k in sorted(keep)]),
            indent=2, ensure_ascii=False) + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
