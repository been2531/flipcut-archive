#!/usr/bin/env python3
"""2.5D terrain shading for the shared plate ladder (hillshade + cast shadow + light tint).

The engine's plates already carry a hillshade, but a flat one: no cast shadow, no warm-light /
cool-shade split, so a mountain range and a coastal plain read with the same contrast. This
module adds the 2.5D pass from the terrain study (`work_25d/terrain.py`) **to the plate**
instead of to a one-off render:

  * ``shade_plate``  - DEM -> hillshade (two radii) + cast shadow + warm/cool tint, applied as
    luminance on the plate's own colours;
  * ``baked_plate``  - bakes that once per plate into ``<plate>_25d.jpg`` + JSON of the same
    format, so the per-frame cost stays zero and every later render reuses it;
  * clouds are off. The study's cloud layer is not part of a plate: a moving cloud sheet over
    a map hides names and borders, and the brief is explicit ("구름은 최대한 없도록"). Only the
    optional low haze band at the horizon stays available, at alpha 0 by default.

Geometry (the perspective) is not baked here: the frame's shared homography
(``ggt_level.TiltProjection``) supplies it, so plate ink and annotation never drift apart.
"""
from __future__ import annotations

import functools
import json
import math
import os
import tempfile
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
CACHE = HERE / "plate_25d"
DEM_CACHE = HERE.parent / "data" / "cache_dem"

SUN_AZ = 318.0      # NW, the reference's light direction
SUN_ALT = 34.0
WP = 65536
# A satellite plate already has photographic shading. Full-strength 2.5D on top of it turns
# ridges into near-white crests with hard shadows: white labels on a country fill drop under
# the 3:1 contrast gate, and those crests pass the caption glyph mask as a second line.
SATELLITE_RELIEF_SCALE = 0.18
SATELLITE_SHADOW_SCALE = 0.35


def terrain_relief_for_plate(meta: dict | None, relief: float, shadow: float) -> tuple[float, float]:
    """Relief/shadow actually baked. Satellite plates keep a hint of form, not a second hillshade."""
    if str((meta or {}).get("basemap_mode") or "") == "satellite":
        return (float(relief) * SATELLITE_RELIEF_SCALE, float(shadow) * SATELLITE_SHADOW_SCALE)
    return (float(relief), float(shadow))


def _merc_y(lat: float) -> float:
    lat = max(-85.0, min(85.0, float(lat)))
    s = math.sin(math.radians(lat))
    return 0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)


def _lon_of(lon_deg: float) -> float:
    return (lon_deg + 180.0) / 360.0


# ---------------------------------------------------------------- DEM
def _terrarium_tile(z: int, x: int, y: int) -> np.ndarray | None:
    p = DEM_CACHE / f"terrarium_{z}_{x}_{y}.png"
    if not p.is_file():
        try:
            import urllib.request
            DEM_CACHE.mkdir(parents=True, exist_ok=True)
            url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
            with urllib.request.urlopen(url, timeout=20) as r:  # noqa: S310 - fixed host
                p.write_bytes(r.read())
        except Exception:  # noqa: BLE001 - no DEM means no 2.5D pass, not a failed render
            return None
    img = cv2.imread(str(p), cv2.IMREAD_UNCHANGED)
    if img is None:
        return None
    b, g, r = img[..., 0].astype(np.float32), img[..., 1].astype(np.float32), img[..., 2].astype(np.float32)
    return r * 256.0 + g + b / 256.0 - 32768.0


def plate_dem(meta: dict, z: int = 8) -> np.ndarray | None:
    """DEM resampled onto the plate's own pixel grid (metres). Cached per plate name."""
    key = f"{meta['name']}_dem_z{z}"
    p = CACHE / f"{key}.npz"
    if p.is_file():
        return np.load(p)["dem"]
    ox, oy = float(meta["ox"]), float(meta["oy"])
    w, h = int(meta["w"]), int(meta["h"])
    scale = 256.0 * (2 ** z) / WP                     # plate px -> DEM(z) px
    if scale < 1.0:                                   # finer plate than the DEM: clamp
        scale = 1.0
    xs = (ox + np.arange(w, dtype=np.float32)) * scale
    ys = (oy + np.arange(h, dtype=np.float32)) * scale
    c0, c1 = int(xs[0] // 256), int(xs[-1] // 256)
    r0, r1 = int(ys[0] // 256), int(ys[-1] // 256)
    dem = None
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            tile = _terrarium_tile(z, col, row)
            if tile is None:
                return None
            if dem is None:
                dem = np.zeros(((r1 - r0 + 1) * 256, (c1 - c0 + 1) * 256), np.float32)
            dem[(row - r0) * 256:(row - r0 + 1) * 256,
                (col - c0) * 256:(col - c0 + 1) * 256] = tile
    if dem is None:
        return None
    mx = (xs - c0 * 256).astype(np.float32)
    my = (ys - r0 * 256).astype(np.float32)
    gx, gy = np.meshgrid(mx, my)
    out = cv2.remap(dem, gx, gy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(p, dem=out.astype(np.float32))
    return out.astype(np.float32)


# ---------------------------------------------------------------- shading
@functools.lru_cache(maxsize=2)
def _light_vec(az: float = SUN_AZ, alt: float = SUN_ALT) -> np.ndarray:
    return np.array([math.sin(math.radians(az)) * math.cos(math.radians(alt)),
                     math.cos(math.radians(az)) * math.cos(math.radians(alt)),
                     math.sin(math.radians(alt))], np.float32)


def hillshade(dem: np.ndarray, dx_m: float, sigma: float = 1.0) -> np.ndarray:
    import scipy.ndimage as ndi
    d = ndi.gaussian_filter(dem, sigma, mode="nearest") if sigma else dem
    gx = ndi.sobel(d, axis=1, mode="nearest") / (8.0 * dx_m)
    gr = ndi.sobel(d, axis=0, mode="nearest") / (8.0 * dx_m)
    n = np.dstack([-gx, gr, np.ones_like(d)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return np.clip(np.einsum("ijk,k->ij", n, _light_vec()), 0.0, 1.0)


def cast_shadow(dem: np.ndarray, dx_m: float, steps: int = 32, step_px: float = 0.9,
                soft: float = 220.0) -> np.ndarray:
    """Ray-march the sun's direction: terrain that blocks the light is in shadow."""
    import scipy.ndimage as ndi
    h, w = dem.shape
    de = math.sin(math.radians(SUN_AZ))
    dn = math.cos(math.radians(SUN_AZ))
    tan_alt = math.tan(math.radians(SUN_ALT))
    bx, by = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    term = np.full((h, w), -1e9, np.float32)
    for k in range(1, steps + 1):
        s = cv2.remap(dem, bx + k * step_px * de, by - k * step_px * dn,
                      cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        np.maximum(term, s - (dem + (k * step_px * dx_m) * tan_alt), out=term)
    t = np.clip(term / max(1e-3, soft), 0.0, 1.0)
    t = t * t * (3 - 2 * t)
    return ndi.gaussian_filter(t, 0.8)


def shade_plate(img_bgr: np.ndarray, dem: np.ndarray, px_per_m: float,
                relief: float = 1.0, shadow: float = 1.0, tint: bool = True) -> np.ndarray:
    """Apply 2.5D light to a plate's own colours.

    Land gets the full relief (two-radius hillshade + cast shadow + warm/cool tint); water is
    left almost flat so coastlines and name plates stay readable, which is the whole point of
    the brief's "labels at 100 %".
    """
    dx = 1.0 / max(1e-6, px_per_m)
    # Scale the effect with the plate's ground resolution: at z8 one pixel is ~600 m of SRTM
    # and full-strength relief turns a mountain into crumpled paper; at z6 the same formula
    # has to carry the whole shape. This is the "relief that reads as 3D, not as noise" knob.
    k = min(1.0, max(0.30, 0.30 + 0.70 * (dx - 500.0) / 1500.0))
    sigma = min(5.0, max(1.0, dx / 420.0))
    hs = np.clip(0.52 * hillshade(dem, dx, sigma) + 0.48 * hillshade(dem, dx, sigma * 4.0), 0, 1)
    sh = cast_shadow(dem, dx) * float(shadow) * k
    land = dem > 0
    if land.sum() < 32:
        land = dem > -20.0
    lo, hi = np.percentile(hs[land], (5, 95)) if land.any() else (0.0, 1.0)
    s = np.clip((hs - lo) / max(1e-4, hi - lo) * 2 - 1, -1.4, 1.4) * float(relief)
    lum = np.clip(1.0 + 0.85 * k * s - 0.40 * sh, 0.35, 1.85)
    lum[~land] = 1.0 + 0.06 * s[~land] - 0.01 * sh[~land]
    out = img_bgr.astype(np.float32) * lum[..., None]
    if tint:
        # warm sunlit slopes, cool shaded ones (BGR)
        warm = np.array([0.004, 0.026, 0.050], np.float32)[None, None, :]
        cool = np.array([0.045, 0.016, 0.006], np.float32)[None, None, :]
        sp = (np.clip(s, 0, 1) * land)[..., None]
        sn = (np.clip(-s, 0, 1) * land)[..., None]
        out += (warm * sp - cool * sn) * 255.0 * k
        out -= cool * (sh[..., None] * 0.22) * 255.0 * k
    return np.clip(out, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- bake
def baked_plate(meta_path: Path, relief: float = 1.0, shadow: float = 1.0) -> Path:
    """A plate JSON whose image has the 2.5D pass baked in (cached; falls back to the input)."""
    meta = json.loads(Path(meta_path).read_text())
    name = str(meta.get("name"))
    # A world plate is not a terrain close-up: baking it would need the whole planet's DEM for
    # no visible gain, so wide plates keep their own shading.
    b = [float(v) for v in meta.get("bbox") or [0, 0, 0, 0]]
    if (b[2] - b[0]) > 120.0 or (b[3] - b[1]) > 120.0 or int(meta.get("w", 0)) * int(meta.get("h", 0)) > 14_000_000:
        return Path(meta_path)
    tag = f"{name}_25d"
    out_json = CACHE / f"{tag}.json"
    out_jpg = CACHE / f"{tag}.jpg"
    src = Path(meta["file"])
    if baked_cache_ok(out_json, out_jpg):
        return out_json
    dem = plate_dem(meta)
    img = cv2.imread(str(src))
    if dem is None or img is None:
        return Path(meta_path)
    relief, shadow = terrain_relief_for_plate(meta, relief, shadow)
    mid_lat = 0.5 * (float(meta["bbox"][1]) + float(meta["bbox"][3]))
    ppm = (float(meta["w"]) / max(1e-6, float(meta["bbox"][2]) - float(meta["bbox"][0]))) \
        / (111320.0 * math.cos(math.radians(mid_lat)))
    shaded = shade_plate(img, dem, ppm, relief=relief, shadow=shadow)
    CACHE.mkdir(parents=True, exist_ok=True)
    meta = dict(meta)
    meta["name"] = tag
    meta["file"] = str(out_jpg)
    meta["terrain_25d"] = {"hillshade": True, "cast_shadow": round(float(shadow), 2),
                           "relief": round(float(relief), 2), "clouds": 0.0,
                           "source": str(meta_path)}
    # Atomic publish, in the order a reader can trust: the image first, then the JSON that
    # points at it. A render killed between the two used to leave a 0-byte JSON (or a JSON
    # without its JPEG) that the next run accepted as a cache hit and died on.
    _atomic_write_bytes(out_jpg, cv2.imencode(".jpg", shaded,
                                              [int(cv2.IMWRITE_JPEG_QUALITY), 95])[1].tobytes())
    _atomic_write_text(out_json, json.dumps(meta, indent=1))
    return out_json


def _atomic_write_bytes(dest: Path, data: bytes) -> None:
    """Write ``dest`` through a temp file in the same directory + ``os.replace``."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(dest.parent), prefix=f".{dest.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, dest)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def _atomic_write_text(dest: Path, text: str) -> None:
    _atomic_write_bytes(Path(dest), text.encode("utf-8"))


def baked_cache_ok(out_json: Path, out_jpg: Path) -> bool:
    """True only for a bake that can actually be used: a JPEG with bytes and a JSON that parses.

    A file existing is not a cache hit: an interrupted bake (the CI runner is killed at the
    job timeout) leaves a 0-byte jpg or a half-written json, and the old check returned it as
    the plate - every later render then failed on a file that was never a plate.
    """
    try:
        out_json = Path(out_json)
        out_jpg = Path(out_jpg)
        if not out_json.is_file() or not out_jpg.is_file():
            return False
        if out_json.stat().st_size <= 0 or out_jpg.stat().st_size <= 0:
            return False
        doc = json.loads(out_json.read_text())
        if not isinstance(doc, dict) or not doc.get("file"):
            return False
        return True
    except (OSError, ValueError, UnicodeDecodeError):
        return False


def bake_cli(argv=None) -> int:
    import argparse
    import sys
    ap = argparse.ArgumentParser(description="Bake the 2.5D terrain pass into plate images.")
    ap.add_argument("plates", type=Path, nargs="+")
    ap.add_argument("--relief", type=float, default=1.0)
    ap.add_argument("--shadow", type=float, default=1.0)
    args = ap.parse_args(argv)
    for p in args.plates:
        out = baked_plate(p, relief=args.relief, shadow=args.shadow)
        print(("baked  " if str(out) != str(p) else "skipped") , p.name, "->", out.name, flush=True)
    return 0


def bake_stack(meta_paths: list[Path], relief: float = 1.0, shadow: float = 1.0) -> list[Path]:
    """Bake a whole plate ladder; a plate without a DEM keeps its original JSON."""
    out = []
    for p in meta_paths:
        try:
            out.append(baked_plate(p, relief=relief, shadow=shadow))
        except Exception:  # noqa: BLE001 - one plate failing must not break the render
            out.append(p)
    return out


if __name__ == "__main__":
    raise SystemExit(bake_cli())
