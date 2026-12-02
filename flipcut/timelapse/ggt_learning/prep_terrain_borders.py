#!/usr/bin/env python3
"""Preprocess regional base-map plates + smoothed polygon borders (no GDAL/rasterio).

Default look (``--basemap satellite``), one recipe at every zoom so z3/z6/z7/z8 do not jump:

  1) Land is Esri World Imagery (public, keyless XYZ tiles), cached on disk, then a single
     editorial grade: slight desaturation, a shadow lift, a highlight shoulder, and a
     luminance pull toward one mid tone. The grade does not depend on zoom.
  2) Ocean is a calm editorial slate. Terrarium elevation plus the coastline polygons
     separate land from sea. Depth is a wide geographic blur — a shelf-to-basin gradient
     at most — and is never multiplied by seabed hillshade.
  3) If imagery cannot be fetched, land falls back to a gentle hypsometric tint (low
     relief, not the old clay hillshade). The ocean stays the calm slate either way.
     ``--basemap dem`` keeps the legacy hillshade + zoom-dependent seabed relief.

Borders stay topology-preserving simplification + spline smoothing + 2x supersampled strokes.

Uses only stdlib + numpy + PIL + cv2 + shapely + pyshp (shapefile), modest CPU & cached tiles.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import shapefile
from PIL import Image, ImageDraw
from shapely.geometry import Polygon, MultiPolygon, shape, mapping
from shapely.ops import transform as shp_transform

import spline_polygon as SP

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "flipcut" / "timelapse" / "data"
CACHE_DEM = DATA_DIR / "cache_dem"
DEFAULT_SHP = DATA_DIR / "ne_admin0" / "ne_10m_admin_0_countries.shp"

TERRARIUM_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
# Public, keyless World Imagery. Path order is {z}/{y}/{x} (row, then column), not {z}/{x}/{y}.
ESRI_WORLD_IMAGERY_URL = (
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
)
# Folded into the plate-name hash by region_plates. Bump when the baked look changes so a
# directory of old DEM hillshade plates is not reused under the same filename.
BASEMAP_VERSION = "sat-editorial-v2"
CACHE_SAT = DATA_DIR / "cache_sat"
# Below this fraction of fetched imagery tiles the plate is a fallback, not a cache hit.
SAT_COVERAGE_MIN = 0.90
# Geographic gaussian on bathymetry. Wide enough that ETOPO1 block edges and seabed ridges
# disappear at z3..z8; only the broad shelf-to-basin gradient remains.
OCEAN_DEPTH_SMOOTH_M = 80_000.0
OCEAN_DEPTH_SIGMA_PX_CAP = 192.0
# How far a fully shallow pixel may travel from sea_deep toward sea_shallow.
OCEAN_SHELF_MIX = 0.22
# One editorial curve at every zoom. Highlight cap stays under white/gold label ink.
GRADE_SATURATION = 0.84
GRADE_SHADOW_LIFT = 0.07
GRADE_CONTRAST = 1.06
GRADE_PIVOT = 0.45
GRADE_HIGHLIGHT_KNEE = 0.72
GRADE_HIGHLIGHT_CAP = 0.80
# Luminance pull so a bright z8 composite and a darker z3 composite land on the same tone.
# Hue is left alone: desert stays tan, forest stays green. The target sits low enough that a
# country fill blended over the land (alpha ~0.86, ink #E2762C) keeps white labels above the
# WCAG 3:1 contrast gate. A brighter target put EGYPT / $10B at 2.8:1 on the sunlit fill.
LAND_TONE_LUMA = 96.0
LAND_TONE_MIX = 0.78
# Rings smaller than this (px^2 at plate resolution) are drawn with the simplified outline
# instead of a spline: their perimeter dominates their area, so smoothing them loses 2-3% of
# the area - and at <=1500 px^2 the shape does not change on screen.
SMALL_ISLET_PX2 = 1500.0

PALETTES = {
    "modern_geo": {
        # shallow sea kept under S=140 at V>=100 so the frame's sat_hi_frac stays inside
        # the measured GGT cap 0.3316 (measured: (42,108,130) -> 0.45 high-sat pixels on the
        # Baltic/South China plates).
        "sea_deep": np.array([20, 62, 80], dtype=np.float32),
        "sea_shallow": np.array([62, 104, 118], dtype=np.float32),
        "land_low": np.array([76, 92, 54], dtype=np.float32),
        "land_mid": np.array([104, 100, 62], dtype=np.float32),
        "land_high": np.array([138, 122, 86], dtype=np.float32),
        "land_peak": np.array([186, 178, 160], dtype=np.float32),
        "border_outer": (10, 12, 14, 230),
        "border_inner": (250, 245, 224, 185),
    },
    "historical_war": {
        "sea_deep": np.array([44, 80, 100], dtype=np.float32),
        "sea_shallow": np.array([96, 128, 142], dtype=np.float32),
        "land_low": np.array([148, 132, 98], dtype=np.float32),
        "land_mid": np.array([168, 146, 106], dtype=np.float32),
        "land_high": np.array([142, 114, 78], dtype=np.float32),
        "land_peak": np.array([196, 184, 162], dtype=np.float32),
        "border_outer": (26, 20, 16, 230),
        "border_inner": (255, 248, 230, 175),
    },
    "biblical": {
        "sea_deep": np.array([58, 94, 112], dtype=np.float32),
        "sea_shallow": np.array([108, 138, 150], dtype=np.float32),
        "land_low": np.array([164, 148, 112], dtype=np.float32),
        "land_mid": np.array([178, 156, 114], dtype=np.float32),
        "land_high": np.array([150, 120, 82], dtype=np.float32),
        "land_peak": np.array([205, 194, 170], dtype=np.float32),
        "border_outer": (34, 24, 18, 225),
        "border_inner": (252, 242, 218, 170),
    },
}


def _strip_jump(arr: np.ndarray, axis: int, pos: int, strips: int = 8) -> tuple[float, float, float]:
    """Jump at row/col boundary `pos`, measured per strip.

    Returns (median jump in metres, robust spread, agreement fraction). A tile seam steps
    every strip by the same amount; a hillside or a coastline does not, so the agreement
    fraction separates them without any tuning of the terrain.
    """
    n = arr.shape[1] if axis == 0 else arr.shape[0]
    cuts = np.linspace(0, n, strips + 1).astype(int)
    jumps = []
    for i in range(strips):
        block = arr[:, cuts[i]:cuts[i + 1]] if axis == 0 else arr[cuts[i]:cuts[i + 1], :]
        prof = block.mean(axis=1 if axis == 0 else 0)
        d = np.diff(prof)
        if pos - 4 < 0 or pos + 4 > len(d):
            continue
        slope = float(np.median(np.r_[d[pos - 4:pos - 1], d[pos:pos + 2]]))
        jumps.append(float(d[pos - 1] - slope))
    if not jumps:
        return 0.0, 0.0, 0.0
    j = np.array(jumps, dtype=np.float32)
    med = float(np.median(j))
    spread = float(np.median(np.abs(j - med)) * 1.4826)
    agree = float((np.abs(j - med) <= 1.5).mean())
    return med, spread, agree


def stitch_tiles(elev_canvas: np.ndarray, cols: int, rows: int, feather_px: int = 8,
                 min_step_m: float = 2.0, max_spread_frac: float = 0.4) -> tuple[np.ndarray, dict]:
    """Flatten a DC step at internal 256px tile boundaries (stitching), if any.

    Terrarium tiles abut exactly, so a seam only appears when neighbouring tiles carry a
    small elevation offset (datum / resampling phase). Measured on the Red Sea z8 plate the
    step is <1 m, i.e. already continuous - the pass is kept so a tile set that *does*
    mismatch cannot print a horizontal band. A jump is only removed when it repeats in at
    least `min_agree` of the 8 x-strips and is >= `min_step_m` (a seam, not terrain), and it
    is removed as a linear ramp of +/-feather_px, i.e. a constant-offset removal, not a blur.
    """
    zero = {"feather_px": 0, "seams": 0, "max_step_m": 0.0, "changed_seams": 0, "steps_m": []}
    if feather_px <= 0:
        return elev_canvas, zero
    out = elev_canvas.astype(np.float32).copy()
    H, W = out.shape
    band = max(2, feather_px // 2)
    stats = {"feather_px": feather_px, "seams": 0, "max_step_m": 0.0, "changed_seams": 0, "steps_m": []}

    def flatten(axis: int, count: int):
        for k in range(1, count):
            pos = k * 256
            if pos - band < 0 or pos + band > (H if axis == 0 else W):
                continue
            delta, spread, agree = _strip_jump(out, axis, pos)
            stats["seams"] += 1
            # a seam repeats in every strip (small spread); terrain and coastlines do not
            if abs(delta) < min_step_m or spread > max_spread_frac * abs(delta):
                continue
            ramp_up = np.linspace(0.0, delta * 0.5, band, dtype=np.float32)
            ramp_dn = np.linspace(delta * 0.5, 0.0, band, dtype=np.float32)
            if axis == 0:
                out[pos - band:pos] += ramp_up[:, None]
                out[pos:pos + band] -= ramp_dn[:, None]
            else:
                out[:, pos - band:pos] += ramp_up[None, :]
                out[:, pos:pos + band] -= ramp_dn[None, :]
            stats["changed_seams"] += 1
            stats["max_step_m"] = max(stats["max_step_m"], abs(delta))
            stats["steps_m"].append(round(delta, 3))

    flatten(0, rows)
    flatten(1, cols)
    stats["max_step_m"] = round(stats["max_step_m"], 3)
    return out, stats


def smooth_dem_for_shade(elev_m: np.ndarray, land_sigma: float = 0.6, sea_sigma: float = 2.0) -> np.ndarray:
    """Remove 1 m quantisation terraces (land) and ETOPO1 block steps (sea) before shading.

    Terrarium carries integer metres: flat desert holds the same value for tens of rows and
    then steps 1 m, which shades into thin horizontal contour lines (the faint "banding" a
    viewer reads as stripes). A sub-pixel gaussian (sigma 0.6) keeps every real slope while
    turning those steps into a ramp. The sea is smoothed harder (sigma 2.0) because ETOPO1's
    1-arcminute grid prints diagonal block edges across open water.
    """
    sea = elev_m < 0.0
    land_s = cv2.GaussianBlur(elev_m, (0, 0), land_sigma) if land_sigma > 0 else elev_m
    out = land_s.astype(np.float32).copy()
    if sea_sigma > 0 and sea.any():
        sea_elev = np.where(sea, elev_m, 0.0).astype(np.float32)
        w = sea.astype(np.float32)
        num = cv2.GaussianBlur(sea_elev, (0, 0), sea_sigma)
        den = cv2.GaussianBlur(w, (0, 0), sea_sigma)
        sea_sm = num / np.maximum(den, 1e-6)
        out[sea] = sea_sm[sea]
    return out


def lat_to_merc_y(lat: float) -> float:
    r = math.radians(max(-85.0511, min(85.0511, lat)))
    return (1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0


def fetch_terrarium_tile(z: int, x: int, y: int, cache_dir: Path, tries: int = 4) -> np.ndarray:
    p = cache_dir / f"terrarium_{z}_{x}_{y}.png"
    if p.is_file() and p.stat().st_size > 200:
        im = Image.open(p).convert("RGB")
        return np.asarray(im, dtype=np.float32)
    url = TERRARIUM_URL.format(z=z, x=x, y=y)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "FlipCut-DEM-Prep/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                b = resp.read()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b)
            im = Image.open(io.BytesIO(b)).convert("RGB")
            return np.asarray(im, dtype=np.float32)
        except Exception as exc:
            last = exc
            time.sleep(0.5 * (i + 1))
    raise RuntimeError(f"Failed Terrarium tile {z}/{x}/{y}: {last}")


def decode_terrarium_m(rgb: np.ndarray) -> np.ndarray:
    return (rgb[:, :, 0] * 256.0 + rgb[:, :, 1] + rgb[:, :, 2] / 256.0) - 32768.0


def multi_hillshade(elev_m: np.ndarray, pixel_res_m: float, z_exag: float = 2.6) -> np.ndarray:
    """4-azimuth weighted hillshade -> [0, 1] float32.

    Slope/aspect come from a centred-difference gradient (np.gradient), not a Horn/Sobel
    kernel - the earlier "Horn" label over-claimed, corrected 2026-11-26.
    """
    dz_dy, dz_dx = np.gradient(elev_m * z_exag, pixel_res_m)
    slope = np.arctan(np.hypot(dz_dx, dz_dy))
    aspect = np.arctan2(dz_dy, -dz_dx)
    alt = math.radians(42.0)
    azimuths_deg = [(315.0, 0.45), (270.0, 0.25), (360.0, 0.15), (45.0, 0.15)]
    hs = np.zeros_like(elev_m, dtype=np.float32)
    for az_d, w in azimuths_deg:
        az = math.radians(az_d)
        val = (
            math.sin(alt) * np.cos(slope)
            + math.cos(alt) * np.sin(slope) * np.cos(az - aspect)
        )
        hs += w * np.clip(val, 0.0, 1.0)
    return np.clip(hs, 0.0, 1.0)


def sea_relief_for_zoom(z: int) -> float:
    """Seabed hillshade strength by plate zoom.

    Bathymetry comes from ETOPO1's 1-arcminute grid. At z8 one pixel is ~0.6 km, so the grid
    is a soft gradient; at z4-z6 one pixel is 2.3-4.7 km, i.e. smaller than the source cell,
    and shading it turns each source cell edge into a bright/dark ripple - at a 5x view
    upscale that is the ~100px horizontal banding seen on wide ocean shots. So the seabed
    relief is faded out with zoom instead of being aliased.
    """
    if z <= 5:
        return 0.0
    if z == 6:
        return 0.06
    if z == 7:
        return 0.15
    return 0.25


def basemap_sea_relief(z: int = 0) -> float:
    """Seabed hillshade of the satellite basemap. Always zero, at every zoom.

    ``sea_relief_for_zoom`` is the legacy DEM-only curve. It grows from z6 to z8, which is
    the LOD jump (flat wide ocean, bumpy tight ocean). The editorial ocean does not use it.
    ``z`` is accepted so a caller can pass the plate zoom and still get no relief.
    """
    del z
    return 0.0


def satellite_tile_url(z: int, x: int, y: int) -> str:
    """Esri World Imagery tile URL. Path order is ``{z}/{y}/{x}``."""
    return ESRI_WORLD_IMAGERY_URL.format(z=int(z), y=int(y), x=int(x))


def _read_cached_rgb(path: Path) -> np.ndarray:
    im = Image.open(path).convert("RGB")
    arr = np.asarray(im, dtype=np.float32)
    if arr.ndim != 3 or arr.shape[2] != 3 or min(arr.shape[:2]) < 2:
        raise ValueError(f"short imagery tile {path.name}")
    return arr


def fetch_satellite_tile(z: int, x: int, y: int, cache_dir: Path,
                         tries: int = 3, timeout: float = 20.0) -> np.ndarray | None:
    """RGB imagery tile, or None when the cache is empty and the download fails.

    A failed download must not raise: offline tests and a blip in CI fall back to the
    gentle hypsometric land instead of aborting the plate.
    """
    cache_dir = Path(cache_dir)
    p = cache_dir / f"esri_wi_{int(z)}_{int(x)}_{int(y)}.jpg"
    if p.is_file() and p.stat().st_size > 200:
        try:
            return _read_cached_rgb(p)
        except (OSError, ValueError):
            try:
                p.unlink()
            except OSError:
                pass
    url = satellite_tile_url(z, x, y)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "FlipCut-Sat-Prep/1.0"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                blob = resp.read()
            if len(blob) < 200:
                raise IOError(f"short imagery response {len(blob)}B")
            cache_dir.mkdir(parents=True, exist_ok=True)
            p.write_bytes(blob)
            return _read_cached_rgb(p)
        except Exception:  # noqa: BLE001 - one tile must not abort the plate
            time.sleep(0.4 * (i + 1))
    return None


def assemble_satellite_block(z: int, c0: int, r0: int, c1: int, r1: int,
                             cache_dir: Path, workers: int = 8
                             ) -> tuple[np.ndarray, np.ndarray, dict]:
    """Stitch imagery tiles covering Terrarium columns ``c0..c1`` and rows ``r0..r1``.

    Returns ``(rgb float32, valid bool, stats)``. A missing tile stays invalid so the
    compositor can inpaint a small hole or fall back when too many tiles are missing.
    """
    cols = int(c1) - int(c0) + 1
    rows = int(r1) - int(r0) + 1
    rgb = np.zeros((rows * 256, cols * 256, 3), np.float32)
    valid = np.zeros((rows * 256, cols * 256), dtype=bool)
    coords = [(row, col) for row in range(int(r0), int(r1) + 1) for col in range(int(c0), int(c1) + 1)]
    stats = {"ok": 0, "failed": 0, "tiles": len(coords)}
    if not coords:
        return rgb, valid, stats

    def one(rc: tuple[int, int]):
        row, col = rc
        return row, col, fetch_satellite_tile(z, col, row, cache_dir)

    pool = max(1, min(int(workers), len(coords)))
    with ThreadPoolExecutor(max_workers=pool) as ex:
        for row, col, tile in ex.map(one, coords):
            if tile is None:
                stats["failed"] += 1
                continue
            py = (row - int(r0)) * 256
            px = (col - int(c0)) * 256
            th = min(256, int(tile.shape[0]))
            tw = min(256, int(tile.shape[1]))
            rgb[py:py + th, px:px + tw] = tile[:th, :tw]
            valid[py:py + th, px:px + tw] = True
            stats["ok"] += 1
    return rgb, valid, stats


def feather_rgb_seams(rgb: np.ndarray, valid: np.ndarray, cols: int, rows: int,
                      feather_px: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """Spread a step at each internal 256px imagery boundary over ``feather_px`` pixels.

    Esri tiles usually abut, but a hard 1px step every 256px is exactly what the banding
    gate calls a stitch. A linear blend of the columns just outside the band removes that
    spike without blurring the plate. Seams where either side is missing are left alone.
    """
    out = np.array(rgb, dtype=np.float32, copy=True)
    ok = np.array(valid, dtype=bool, copy=True)
    band = int(feather_px)
    if band <= 0:
        return out, ok
    height, width = out.shape[:2]

    def blend_along(pos: int, axis: int) -> None:
        limit = height if axis == 0 else width
        if pos - band - 1 < 0 or pos + band >= limit:
            return
        if axis == 0:
            if float(ok[pos - band - 1].mean()) < 0.8 or float(ok[pos + band].mean()) < 0.8:
                return
            left = out[pos - band - 1].copy()
            right = out[pos + band].copy()
            for i in range(-band, band + 1):
                t = (i + band) / float(2 * band)
                out[pos + i] = left * (1.0 - t) + right * t
            ok[pos - band:pos + band + 1] = True
        else:
            if float(ok[:, pos - band - 1].mean()) < 0.8 or float(ok[:, pos + band].mean()) < 0.8:
                return
            left = out[:, pos - band - 1].copy()
            right = out[:, pos + band].copy()
            for i in range(-band, band + 1):
                t = (i + band) / float(2 * band)
                out[:, pos + i] = left * (1.0 - t) + right * t
            ok[:, pos - band:pos + band + 1] = True

    for k in range(1, int(rows)):
        blend_along(k * 256, 0)
    for k in range(1, int(cols)):
        blend_along(k * 256, 1)
    return out, ok


def grade_editorial_rgb(rgb: np.ndarray) -> np.ndarray:
    """Muted editorial grade. Zoom is not an input: the same RGB maps to the same RGB.

    Desaturate slightly, lift crushed shadows, and shoulder the highlights so a bright
    desert cannot climb into the white and gold used by labels and routes.
    """
    f = np.clip(np.asarray(rgb, dtype=np.float32), 0.0, 255.0)
    luma = 0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]
    f = luma[..., None] + (f - luma[..., None]) * GRADE_SATURATION
    x = f / 255.0
    x = x + GRADE_SHADOW_LIFT * (1.0 - x) ** 2
    x = (x - GRADE_PIVOT) * GRADE_CONTRAST + GRADE_PIVOT
    over = np.maximum(x - GRADE_HIGHLIGHT_KNEE, 0.0)
    span = max(1e-4, GRADE_HIGHLIGHT_CAP - GRADE_HIGHLIGHT_KNEE)
    shoulder = GRADE_HIGHLIGHT_KNEE + span * (1.0 - np.exp(-over / span))
    x = np.where(x > GRADE_HIGHLIGHT_KNEE, shoulder, x)
    return np.clip(x * 255.0, 0.0, 255.0).astype(np.float32)


def lock_land_tone(rgb: np.ndarray, land: np.ndarray, target_luma: float = LAND_TONE_LUMA,
                   mix: float = LAND_TONE_MIX) -> np.ndarray:
    """Scale land luminance toward ``target_luma``, keeping hue.

    Esri's low zooms and high zooms are different composites. A scale (not a per-channel
    recolor, and not a constant subtract) brings z3 and z8 together without painting the
    land olive or driving saturation up as the desert gets darker.
    """
    out = np.array(rgb, dtype=np.float32, copy=True)
    sel = np.asarray(land) > 0.5
    if int(sel.sum()) < 16:
        return out
    luma = 0.299 * out[..., 0] + 0.587 * out[..., 1] + 0.114 * out[..., 2]
    cur = float(luma[sel].mean())
    if cur < 1.0:
        return out
    scale = 1.0 + (float(target_luma) / cur - 1.0) * float(mix)
    scale = float(np.clip(scale, 0.55, 1.45))
    out[sel] = np.clip(out[sel] * scale, 0.0, 255.0)
    return out


def calm_ocean_rgb(elev_m: np.ndarray, pal_name: str, pixel_res_m: float) -> np.ndarray:
    """Editorial sea from a smooth depth gradient. No hillshade, at any zoom.

    The blur is a ground distance (``OCEAN_DEPTH_SMOOTH_M``), so a z8 plate does not reveal
    seabed texture that a z6 plate hid. A flat depth field is the same colour at every zoom.
    """
    pal = PALETTES[pal_name]
    depth = np.clip(-np.minimum(np.asarray(elev_m, dtype=np.float32), 0.0) / 4000.0, 0.0, 1.0)
    sigma = min(OCEAN_DEPTH_SIGMA_PX_CAP, OCEAN_DEPTH_SMOOTH_M / max(float(pixel_res_m), 1.0))
    if sigma > 0.4:
        depth = cv2.GaussianBlur(depth, (0, 0), float(sigma))
    t = (1.0 - depth) * OCEAN_SHELF_MIX
    deep = pal["sea_deep"]
    shallow = pal["sea_shallow"]
    return deep * (1.0 - t[..., None]) + shallow * t[..., None]


def gentle_land_rgb(elev_m: np.ndarray, hs: np.ndarray | None, pal_name: str) -> np.ndarray:
    """Hypsometric land used only when imagery is missing. Relief is a narrow shade, not clay.

    The legacy hillshade spans 0.35..1.25 (``0.56 + 0.84 * hs``). This span is 0.80..1.06,
    enough to read a ridge in an offline plate and not enough to turn mountains into plastic.
    """
    pal = PALETTES[pal_name]
    e = np.clip(np.asarray(elev_m, dtype=np.float32), 0.0, 4500.0)
    t1 = np.clip(e / 450.0, 0.0, 1.0)[..., None]
    t2 = np.clip((e - 450.0) / 1100.0, 0.0, 1.0)[..., None]
    t3 = np.clip((e - 1550.0) / 2200.0, 0.0, 1.0)[..., None]
    land = pal["land_low"] * (1.0 - t1) + pal["land_mid"] * t1
    land = land * (1.0 - t2) + pal["land_high"] * t2
    land = land * (1.0 - t3) + pal["land_peak"] * t3
    if hs is not None:
        shade = np.clip(0.90 + 0.14 * np.asarray(hs, dtype=np.float32), 0.80, 1.06)[..., None]
        land = land * shade
    return land


def coast_land_mask(elev_m: np.ndarray, poly_mask: np.ndarray | None = None,
                    coast_sigma: float = 0.75) -> np.ndarray:
    """Land coverage 0..1. DEM says what is above sea level; polygons close inland holes.

    A country polygon is land even where the DEM has a 1 m void, so the editorial ocean cannot
    punch a pond through a desert. DEM land outside the polygons stays land (islets the
    coastline clip does not cover). The edge is a sub-pixel blur, not a stair.
    """
    land = (np.asarray(elev_m) >= 0.0).astype(np.float32)
    if poly_mask is not None:
        poly = np.asarray(poly_mask, dtype=np.float32)
        if poly.shape == land.shape:
            land = np.maximum(land, np.clip(poly, 0.0, 1.0))
    if coast_sigma and coast_sigma > 0:
        land = cv2.GaussianBlur(land, (0, 0), float(coast_sigma))
    return np.clip(land, 0.0, 1.0)


def rasterize_land_polygons(geoms_px, height: int, width: int) -> np.ndarray:
    """Plate-pixel land mask from projected admin polygons (exteriors filled, holes cut)."""
    mask = np.zeros((int(height), int(width)), np.uint8)
    for _name, geom in geoms_px:
        polys = geom.geoms if isinstance(geom, MultiPolygon) else ([geom] if isinstance(geom, Polygon) else [])
        for pg in polys:
            if pg.is_empty or pg.exterior is None:
                continue
            ext = np.asarray(pg.exterior.coords, dtype=np.float32)
            if len(ext) >= 3:
                cv2.fillPoly(mask, [np.round(ext).astype(np.int32)], 255)
            for ir in pg.interiors:
                hole = np.asarray(ir.coords, dtype=np.float32)
                if len(hole) >= 3:
                    cv2.fillPoly(mask, [np.round(hole).astype(np.int32)], 0)
    return mask.astype(np.float32) / 255.0


def fill_imagery_holes(rgb: np.ndarray, valid: np.ndarray, radius: int = 3) -> np.ndarray:
    """Inpaint imagery pixels that failed to download. A full miss is the caller's fallback."""
    img = np.clip(np.asarray(rgb, dtype=np.float32), 0.0, 255.0).astype(np.uint8)
    ok = np.asarray(valid, dtype=bool)
    if ok.shape[:2] != img.shape[:2] or bool(ok.all()):
        return img
    holes = np.where(ok, np.uint8(0), np.uint8(255))
    if int(holes.max()) == 0:
        return img
    return cv2.inpaint(img, holes, int(radius), cv2.INPAINT_TELEA)


def composite_satellite_basemap(elev_m: np.ndarray, sat_rgb: np.ndarray | None,
                                sat_valid: np.ndarray | None, pal_name: str,
                                pixel_res_m: float, hs: np.ndarray | None = None,
                                poly_mask: np.ndarray | None = None) -> tuple[np.ndarray, dict]:
    """Satellite land (or the gentle fallback) over a calm editorial ocean.

    Returns ``(uint8 RGB, stats)``. ``sea_relief`` in the stats is always 0: the ocean is
    the smooth depth colour, never a hillshade of the seabed.
    """
    elev = np.asarray(elev_m, dtype=np.float32)
    ocean = calm_ocean_rgb(elev, pal_name, pixel_res_m)
    valid = None if sat_valid is None else np.asarray(sat_valid, dtype=bool)
    coverage = 0.0 if sat_rgb is None or valid is None else float(valid.mean())
    stats = {
        "basemap_mode": "dem_fallback",
        "ocean_mode": "calm_editorial",
        "sea_relief": basemap_sea_relief(),
        "sat_coverage": round(coverage, 4),
    }
    use_sat = sat_rgb is not None and valid is not None and coverage >= SAT_COVERAGE_MIN
    if use_sat:
        filled = fill_imagery_holes(np.asarray(sat_rgb, dtype=np.float32), valid)
        graded = grade_editorial_rgb(filled.astype(np.float32))
        land_rgb = lock_land_tone(graded, (elev >= 0.0).astype(np.float32))
        stats["basemap_mode"] = "satellite"
    else:
        if hs is None:
            hs = multi_hillshade(
                smooth_dem_for_shade(elev, land_sigma=0.6, sea_sigma=0.0),
                pixel_res_m=max(float(pixel_res_m), 1.0), z_exag=0.7)
        land_rgb = gentle_land_rgb(elev, hs, pal_name)
    mask = coast_land_mask(elev, poly_mask)
    out = land_rgb * mask[..., None] + ocean * (1.0 - mask[..., None])
    return np.clip(out, 0, 255).astype(np.uint8), stats


def render_hypsometric_hillshade(elev_m: np.ndarray, hs: np.ndarray, pal_name: str,
                                 sea_relief: float = 0.25) -> Image.Image:
    pal = PALETTES[pal_name]
    H, W = elev_m.shape
    out = np.zeros((H, W, 3), dtype=np.float32)

    is_sea = elev_m < 0.0
    # Bathymetry
    depth = np.clip(-elev_m / 4500.0, 0.0, 1.0)
    sea_t = (1.0 - depth)[..., None]
    sea_rgb = pal["sea_deep"] * (1.0 - sea_t) + pal["sea_shallow"] * sea_t
    # Subtle seabed relief
    sea_shade = (1.0 - 0.5 * sea_relief) + sea_relief * (hs[..., None] - 0.5)
    out[is_sea] = (sea_rgb * sea_shade)[is_sea]

    # Land hypsometric ramp (0m -> 400m -> 1400m -> 3200m+)
    e = np.clip(elev_m, 0.0, 4500.0)
    land_rgb = np.zeros((H, W, 3), dtype=np.float32)
    t1 = np.clip(e / 450.0, 0.0, 1.0)[..., None]
    t2 = np.clip((e - 450.0) / 1100.0, 0.0, 1.0)[..., None]
    t3 = np.clip((e - 1550.0) / 2200.0, 0.0, 1.0)[..., None]
    land_rgb = pal["land_low"] * (1.0 - t1) + pal["land_mid"] * t1
    land_rgb = land_rgb * (1.0 - t2) + pal["land_high"] * t2
    land_rgb = land_rgb * (1.0 - t3) + pal["land_peak"] * t3

    # Crisp slope contrast + gentle ambient occlusion feel
    shade = np.clip(0.56 + 0.84 * hs, 0.35, 1.25)[..., None]
    out[~is_sea] = (land_rgb * shade)[~is_sea]

    # Subtle coastal shoreline highlight (0m..+18m)
    coast = (elev_m >= 0.0) & (elev_m <= 18.0)
    out[coast] = out[coast] * 0.88 + np.array([210.0, 200.0, 170.0], dtype=np.float32) * 0.12

    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")


def chaikin_ring(coords: list[tuple[float, float]], iterations: int = 2) -> list[tuple[float, float]]:
    """Chaikin corner-cutting on a closed ring to remove stair-step right angles."""
    if len(coords) < 4:
        return coords
    pts = list(coords[:-1] if coords[0] == coords[-1] else coords)
    for _ in range(iterations):
        if len(pts) < 3:
            break
        nxt = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            nxt.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            nxt.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        pts = nxt
    pts.append(pts[0])
    return pts


def smooth_territory_px(geom_px, simplify_px: float = 0.6, subdiv: int = 3, max_dev_px: float = 2.5):
    """Stair-step removal that keeps area: Catmull-Rom through the vertices (spline_polygon).

    Chaikin corner cutting (until 2026-11-26) shrank each country inward ~3.9% and pulled
    shared borders apart; the spline keeps area (retention 0.985-1.015) and neighbours that
    share a border produce the identical curve, so the border is not drawn twice.
    """
    return SP.smooth_geom(geom_px, simplify_px=simplify_px, subdiv=max(1, int(subdiv)))


def clean_speckles(elev_m: np.ndarray, min_land_px: int = 48, min_sea_px: int = 48) -> tuple[np.ndarray, dict]:
    """Drop DEM-noise specks: tiny offshore islands and pin-prick sea holes.

    Terrarium tiles carry sub-pixel elevation noise that turned into 40px islands and 462
    speckle components on the Red Sea plate (PR #16 review, 0.024% of the plate). Anything
    smaller than `min_*_px` is folded into the sea / land respectively before shading.
    """
    elev = elev_m.copy()
    stats = {"islands_removed": 0, "sea_holes_filled": 0, "island_px_removed": 0, "sea_hole_px_filled": 0}
    land = (elev >= 0.0).astype(np.uint8)
    for want, min_px, log_key, px_key, set_to in (
        (land, min_land_px, "islands_removed", "island_px_removed", -1.0),
        (1 - land, min_sea_px, "sea_holes_filled", "sea_hole_px_filled", 1.0),
    ):
        n, lab, st, _ = cv2.connectedComponentsWithStats(want, connectivity=8)
        for i in range(1, n):
            area = int(st[i, cv2.CC_STAT_AREA])
            if area <= min_px:
                elev[lab == i] = set_to
                stats[log_key] += 1
                stats[px_key] += area
    return elev, stats


def _drop_clip_edges(coords: list[tuple[float, float]], bbox: tuple[float, float, float, float],
                     eps: float = 1e-4) -> list[list[tuple[float, float]]]:
    """Split a ring where it runs along the clip box, dropping those straight cut segments.

    Clipping a country to the plate bbox leaves straight runs on the bbox edges; drawing them
    as borders paints a fake straight border across the frame (seen on the wide Red Sea still).
    """
    lon0, lat0, lon1, lat1 = bbox
    on = []
    for lon, lat in coords:
        on.append(abs(lon - lon0) < eps or abs(lon - lon1) < eps or abs(lat - lat0) < eps or abs(lat - lat1) < eps)
    if not any(on):
        return [coords]
    parts: list[list[tuple[float, float]]] = []
    cur: list[tuple[float, float]] = []
    n = len(coords)
    # rotate so we start on a non-clip vertex
    start = next((i for i in range(n) if not on[i]), None)
    if start is None:
        return []
    for k in range(n):
        i = (start + k) % n
        if on[i]:
            if len(cur) >= 2:
                parts.append(cur)
            cur = []
        else:
            cur.append(coords[i])
    if len(cur) >= 2:
        parts.append(cur)
    return [p for p in parts if len(p) >= 2]


def load_geoms_in_bbox(source_path: Path, bbox: tuple[float, float, float, float]) -> list[tuple[str, object]]:
    lon0, lat0, lon1, lat1 = bbox
    pad = 2.0
    from shapely.geometry import box as shp_box
    clip_box = shp_box(lon0 - pad, lat0 - pad, lon1 + pad, lat1 + pad)
    out = []
    if source_path.suffix.lower() == ".shp":
        sf = shapefile.Reader(str(source_path))
        fields = [f[0] for f in sf.fields[1:]]
        name_idx = next((i for i, f in enumerate(fields) if f.upper() in ("NAME", "ADMIN", "SOVEREIGNT")), 0)
        for sr in sf.iterShapeRecords():
            g = shape(sr.shape.__geo_interface__)
            if not g.intersects(clip_box):
                continue
            inter = g.intersection(clip_box)
            if not inter.is_empty:
                out.append((str(sr.record[name_idx]), inter))
    else:
        gj = json.loads(source_path.read_text(encoding="utf-8"))
        for feat in gj.get("features", []):
            geom = feat.get("geometry")
            if not geom:
                continue
            g = shape(geom)
            if not g.intersects(clip_box):
                continue
            props = feat.get("properties") or {}
            name = str(props.get("NAME") or props.get("name") or props.get("ADMIN") or "region")
            inter = g.intersection(clip_box)
            if not inter.is_empty:
                out.append((name, inter))
    return out


def draw_borders_supersampled(base_img: Image.Image, geoms_px: list[tuple[str, object]], pal: dict, supersample: int = 2,
                              border_scale: float = 1.0) -> Image.Image:
    """border_scale < 1 thins strokes for high-zoom (z7/z8/z9) plates so that, after the capped
    view upscale, the on-screen border stays near the measured GGT width (multi_plate.py)."""
    W, H = base_img.size
    sw, sh = W * supersample, H * supersample
    ov = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    def scaled_ring(coords):
        return [(x * supersample, y * supersample) for x, y in coords]

    for _, geom in geoms_px:
        polys = geom.geoms if isinstance(geom, MultiPolygon) else ([geom] if isinstance(geom, Polygon) else [])
        for pg in polys:
            ring = scaled_ring(pg.exterior.coords)
            if len(ring) >= 3:
                d.line(ring, fill=pal["border_outer"], width=max(2, int(round(3.6 * border_scale * supersample))), joint="curve")
                d.line(ring, fill=pal["border_inner"], width=max(1, int(round(1.5 * border_scale * supersample))), joint="curve")
            for ir in pg.interiors:
                iring = scaled_ring(ir.coords)
                if len(iring) >= 3:
                    d.line(iring, fill=pal["border_outer"], width=max(1, int(round(2.4 * border_scale * supersample))), joint="curve")

    ov_aa = ov.resize((W, H), resample=Image.Resampling.LANCZOS)
    return Image.alpha_composite(base_img.convert("RGBA"), ov_aa).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="levant_dem_z6")
    ap.add_argument("--bbox", nargs=4, type=float, default=[28.0, 27.0, 40.0, 38.0], help="lon0 lat0 lon1 lat1")
    ap.add_argument("--z", type=int, default=6)
    ap.add_argument("--palette", choices=sorted(PALETTES), default="modern_geo")
    ap.add_argument("--basemap", choices=("satellite", "dem"), default="satellite",
                    help="satellite: Esri World Imagery land + calm editorial ocean "
                         "(DEM and coastline polygons are the mask). "
                         "dem: legacy hypsometric hillshade with zoom-dependent seabed relief")
    ap.add_argument("--polygons", type=Path, default=DEFAULT_SHP)
    ap.add_argument("--simplify-px", type=float, default=0.6)
    ap.add_argument("--chaikin-iters", type=int, default=1)
    ap.add_argument("--out-dir", type=Path, default=DATA_DIR / "preprocessed_dem")
    ap.add_argument("--border-scale", type=float, default=1.0, help="outer border = 3.6px x scale at plate res")
    ap.add_argument("--save-comparison", action="store_true", help="Save raw-vs-smoothed side-by-side verification crop")
    ap.add_argument("--no-borders", action="store_true", help="Bake DEM hillshade only; render crisp vector borders in screen space")
    ap.add_argument("--seam-feather", type=int, default=8,
                    help="px ramp that flattens a DC step at internal 256px tile seams (0 = off)")
    ap.add_argument("--dem-smooth", type=float, default=0.6,
                    help="gaussian sigma on land elevation before shading (removes 1m terraces)")
    ap.add_argument("--sea-smooth", type=float, default=2.0,
                    help="gaussian sigma on sea elevation before shading (removes ETOPO1 block edges)")
    ap.add_argument("--sea-relief", type=float, default=None,
                    help="override seabed hillshade strength (default: sea_relief_for_zoom(z))")
    ap.add_argument("--jpeg-quality", type=int, default=98,
                    help="plate JPEG quality; 95+ keeps 4:4:4 chroma (4:2:0 blocks show at 4x upscale)")
    args = ap.parse_args()

    lon0, lat0, lon1, lat1 = args.bbox
    wp = 256 * (2 ** args.z)
    x0, x1 = (lon0 + 180.0) / 360.0 * wp, (lon1 + 180.0) / 360.0 * wp
    y0, y1 = lat_to_merc_y(lat1) * wp, lat_to_merc_y(lat0) * wp
    max_t = (2 ** args.z) - 1
    c0, c1 = max(0, int(x0 // 256)), min(max_t, int((x1 - 1e-6) // 256))
    r0, r1 = max(0, int(y0 // 256)), min(max_t, int((y1 - 1e-6) // 256))

    tiles_w, tiles_h = (c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256
    elev_canvas = np.zeros((tiles_h, tiles_w), dtype=np.float32)

    n_tiles = 0
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            rgb = fetch_terrarium_tile(args.z, col, row, CACHE_DEM)
            elev = decode_terrarium_m(rgb)
            px_x = (col - c0) * 256
            px_y = (row - r0) * 256
            elev_canvas[px_y:px_y + 256, px_x:px_x + 256] = elev
            n_tiles += 1

    bx0, by0 = int(round(x0 - c0 * 256)), int(round(y0 - r0 * 256))
    bx1, by1 = int(round(x1 - c0 * 256)), int(round(y1 - r0 * 256))
    elev_crop = elev_canvas[by0:by1, bx0:bx1]
    ox, oy = c0 * 256 + bx0, r0 * 256 + by0

    elev_crop, speck = clean_speckles(elev_crop)
    elev_crop, seam = stitch_tiles(elev_crop, cols=c1 - c0 + 1, rows=r1 - r0 + 1,
                                   feather_px=args.seam_feather)
    mid_lat = 0.5 * (lat0 + lat1)
    pixel_res_m = 156543.03392 * math.cos(math.radians(mid_lat)) / (2 ** args.z)
    sat_stats = {"ok": 0, "failed": 0, "tiles": 0}
    sat_crop = None
    valid_crop = None
    sea_relief = 0.0
    hillshade_base = None
    if args.basemap == "satellite":
        # Imagery is fetched before the polygon pass so a download failure still leaves the
        # DEM mask, and the coastline raster (built with the borders) can cut the coast.
        sat_canvas, sat_valid, sat_stats = assemble_satellite_block(
            args.z, c0, r0, c1, r1, CACHE_SAT)
        sat_canvas, sat_valid = feather_rgb_seams(
            sat_canvas, sat_valid, cols=c1 - c0 + 1, rows=r1 - r0 + 1)
        sat_crop = sat_canvas[by0:by1, bx0:bx1]
        valid_crop = sat_valid[by0:by1, bx0:bx1]
    else:
        elev_shade = smooth_dem_for_shade(elev_crop, land_sigma=args.dem_smooth, sea_sigma=args.sea_smooth)
        hs = multi_hillshade(elev_shade, pixel_res_m=pixel_res_m, z_exag=2.6)
        sea_relief = sea_relief_for_zoom(args.z) if args.sea_relief is None else float(args.sea_relief)
        hillshade_base = render_hypsometric_hillshade(elev_shade, hs, args.palette, sea_relief=sea_relief)

    # Load and project polygons into plate pixel coordinates
    raw_geoms = load_geoms_in_bbox(args.polygons, tuple(args.bbox))

    def to_px(lon, lat, z=None):
        px = (lon + 180.0) / 360.0 * wp - ox
        py = lat_to_merc_y(lat) * wp - oy
        return (px, py)

    raw_px = []
    simp_px = []
    smooth_px = []
    smooth_lonlat_features = []
    def to_lonlat(px, py, z=None):
        lon = (px + ox) / wp * 360.0 - 180.0
        n = math.pi - 2.0 * math.pi * ((py + oy) / wp)
        lat = math.degrees(math.atan(math.sinh(n)))
        return (lon, lat)

    for nm, g in raw_geoms:
        gp = shp_transform(to_px, g)
        if gp.is_empty:
            continue
        raw_px.append((nm, gp))
        simp = SP.simplify_geom(gp, args.simplify_px)
        simp_px.append((nm, simp))
        # A ring under SMALL_ISLET_PX2 has more perimeter than area, so a spline through its
        # vertices loses 2-3% of its area (panama side: a 744 px2 UK islet held at 0.974, below
        # the 0.985 bound). Those rings keep the simplified outline instead of being splined -
        # the shape is unchanged at that size and the area stays exact.
        if gp.area < SMALL_ISLET_PX2:
            gs = simp
        else:
            gs = smooth_territory_px(gp, simplify_px=args.simplify_px, subdiv=args.chaikin_iters)
        smooth_px.append((nm, gs))
        gs_ll = shp_transform(to_lonlat, gs)
        # emit border rings without the bbox cut lines (they are not real borders)
        feats = []
        polys_ll = gs_ll.geoms if isinstance(gs_ll, MultiPolygon) else [gs_ll]
        for pg in polys_ll:
            for part in _drop_clip_edges(list(pg.exterior.coords), tuple(args.bbox)):
                if len(part) >= 3:
                    feats.append(part)
        if feats:
            smooth_lonlat_features.append({
                "type": "Feature",
                "properties": {"name": nm},
                "geometry": {"type": "MultiLineString", "coordinates": feats},
            })

    if args.basemap == "satellite":
        poly_mask = (rasterize_land_polygons(smooth_px, elev_crop.shape[0], elev_crop.shape[1])
                     if smooth_px else None)
        baked_arr, basemap_stats = composite_satellite_basemap(
            elev_crop, sat_crop, valid_crop, args.palette, pixel_res_m, poly_mask=poly_mask)
        hillshade_base = Image.fromarray(baked_arr, mode="RGB")
        sea_relief = 0.0
    else:
        basemap_stats = {
            "basemap_mode": "dem",
            "ocean_mode": "bathymetry_relief",
            "sea_relief": round(float(sea_relief), 3),
            "sat_coverage": 0.0,
        }

    pal = PALETTES[args.palette]
    if args.no_borders:
        baked = hillshade_base
    else:
        baked = draw_borders_supersampled(hillshade_base, smooth_px, pal=pal, supersample=2, border_scale=args.border_scale)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    plate_path = args.out_dir / f"{args.name}.jpg"
    baked.save(plate_path, quality=args.jpeg_quality, subsampling=0 if args.jpeg_quality >= 95 else 2)

    geojson_path = args.out_dir / f"{args.name}_smoothed_borders.geojson"
    geojson_path.write_text(json.dumps({"type": "FeatureCollection", "features": smooth_lonlat_features}), encoding="utf-8")

    meta_path = args.out_dir / f"{args.name}.json"
    meta_doc = {
        "name": args.name,
        "z": args.z,
        "bbox": list(args.bbox),
        "palette": args.palette,
        "file": str(plate_path),
        "smoothed_borders_geojson": str(geojson_path),
        "wp": wp,
        "ox": ox,
        "oy": oy,
        "w": baked.width,
        "h": baked.height,
        "tiles_fetched": n_tiles,
        "polygons_processed": len(smooth_px),
        "simplify_px": args.simplify_px,
        "chaikin_iters": args.chaikin_iters,
        "borders_baked": not args.no_borders,
        "border_scale": 0.0 if args.no_borders else args.border_scale,
        "outer_border_px_at_plate": 0.0 if args.no_borders else round(3.6 * args.border_scale, 3),
        "basemap_version": BASEMAP_VERSION,
        "basemap_mode": basemap_stats["basemap_mode"],
        "ocean_mode": basemap_stats["ocean_mode"],
        "imagery_source": "Esri World Imagery" if basemap_stats["basemap_mode"] == "satellite" else None,
        "imagery_url": ESRI_WORLD_IMAGERY_URL if args.basemap == "satellite" else None,
        "sat_tiles": sat_stats,
        "sat_coverage": basemap_stats.get("sat_coverage", 0.0),
        "dem_source": "AWS Mapzen Terrarium (SRTM + ETOPO1 + ArcticDEM)",
        "speckles": speck,
        "seam_stitch": seam,
        "dem_smooth_sigma": {
            "land": 0.0 if args.basemap == "satellite" else args.dem_smooth,
            "sea": 0.0 if args.basemap == "satellite" else args.sea_smooth,
            "ocean_depth_m": OCEAN_DEPTH_SMOOTH_M if args.basemap == "satellite" else 0.0,
        },
        "sea_relief_at_plate": round(float(sea_relief), 3),
        "jpeg_quality": args.jpeg_quality,
        # graded against the simplified ring: the spline's own area/deviation, not simplify's
        "spline_qc": SP.spline_qc(SP.compute_metrics(simp_px, smooth_px)),
        "simplify_area_retention": round(
            sum(g.area for _, g in simp_px) / max(1e-6, sum(g.area for _, g in raw_px)), 4),
        "borders_source": str(args.polygons),
    }
    meta_path.write_text(json.dumps(meta_doc, indent=2), encoding="utf-8")

    if args.save_comparison:
        # Left: flat 2D land/sea + unsmoothed 1x jagged borders; right: the baked plate.
        flat = np.zeros((*elev_crop.shape, 3), dtype=np.uint8)
        flat[elev_crop < 0] = pal["sea_deep"].astype(np.uint8)
        flat[elev_crop >= 0] = pal["land_low"].astype(np.uint8)
        flat_im = Image.fromarray(flat, mode="RGB")
        # Draw raw unsmoothed 1x borders (demonstrating jagged stair-steps)
        raw_ov = flat_im.copy()
        d = ImageDraw.Draw(raw_ov)
        for _, gp in raw_px:
            polys = gp.geoms if isinstance(gp, MultiPolygon) else ([gp] if isinstance(gp, Polygon) else [])
            for pg in polys:
                d.line(list(pg.exterior.coords), fill=(250, 245, 224), width=2)
        W, H = baked.size
        sheet = Image.new("RGB", (W * 2 + 12, H + 44), (16, 16, 18))
        sheet.paste(raw_ov, (0, 44))
        sheet.paste(baked, (W + 12, 44))
        sd = ImageDraw.Draw(sheet)
        sd.text((12, 12), "BEFORE: Flat 2D + Unsmoothed 1x Borders", fill=(235, 220, 195))
        after = ("AFTER: Satellite land + calm ocean" if basemap_stats["basemap_mode"] == "satellite"
                 else "AFTER: Terrarium DEM Hillshade + Chaikin 2x AA Borders")
        sd.text((W + 24, 12), after, fill=(160, 240, 190))
        cmp_path = args.out_dir / f"{args.name}_before_after.png"
        sheet.save(cmp_path)
        print(f"Saved comparison sheet: {cmp_path}")

    print(f"Prepared {args.name}: {baked.size} ({n_tiles} Terrarium tiles, "
          f"sat {sat_stats.get('ok', 0)}/{sat_stats.get('tiles', 0)} {basemap_stats['basemap_mode']}, "
          f"{len(smooth_px)} polygons) -> {plate_path}")


if __name__ == "__main__":
    main()
