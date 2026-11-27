"""incheon/mapdata.py
Web-Mercator mosaic loading, lon/lat projection, and the finished map grade:

  ocean : deep cinematic navy (#081220) -> teal shelf, elegant cyan bathymetry
  land  : natural satellite relief, hillshade-lifted, crimson territory applied
          per frame (not baked) so the surge can be animated

Baked artefacts per layer (PNG, uint8):
  <name>_style.png  graded natural map (ocean graded, land natural relief)
  <name>_masks.png  R = land, G = North Korea, B = South Korea
"""
from __future__ import annotations

import json
import math
import os

import cv2
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
SRC = os.path.join(ASSETS, "src")
CACHE = os.path.join(ASSETS, "layers")

DEEP = np.array([8, 18, 32], np.float32)        # #081220
SHELF = np.array([30, 82, 104], np.float32)     # muted teal shelf
CONTOUR = np.array([104, 208, 224], np.float32)  # #68d0e0
COAST = np.array([150, 205, 220], np.float32)

TILE = 256


# --------------------------------------------------------------------------- geo
def lonlat_to_global_px(lon, lat, z):
    n = 2 ** z
    x = (np.asarray(lon, np.float64) + 180.0) / 360.0 * n * TILE
    s = np.sin(np.radians(np.asarray(lat, np.float64)))
    y = (0.5 - np.log((1 + s) / (1 - s)) / (4 * math.pi)) * n * TILE
    return x, y


class Layer:
    """A north-up Web-Mercator plate with a known zoom and pixel origin."""

    def __init__(self, name: str, use_baked: bool = True):
        baked = os.path.join(CACHE, f"{name}_meta.json")
        if use_baked and os.path.exists(baked):
            meta = json.load(open(baked))
            meta.setdefault("lon0", 0)
        else:
            meta = json.load(open(os.path.join(SRC, f"{name}.json")))
        self.meta = meta
        self.name = name
        self.z = meta.get("z_effective", meta.get("zoom"))
        self.px0 = meta["px_x0"]
        self.py0 = meta["px_y0"]
        self.w = meta["w"]
        self.h = meta["h"]
        self.mpp = 0.0
        self.lon0 = meta.get("lon0", 0.0)
        self.lat0 = meta.get("lat0", 0.0)
        self.lon1 = meta.get("lon1", 0.0)
        self.lat1 = meta.get("lat1", 0.0)
        # metres per plate pixel at the plate's middle latitude
        self.mpp = meta.get("mpp") or (156543.03392804097 * math.cos(math.radians(0.5 * (self.lat0 + self.lat1)))
                                       / (2 ** self.z))
        self.style = None
        self.masks = None

    # lon/lat -> plate pixel
    def px(self, lon, lat):
        x, y = lonlat_to_global_px(lon, lat, self.z)
        if np.ndim(x) == 0:
            return float(x - self.px0), float(y - self.py0)
        return x - self.px0, y - self.py0

    def load(self, styled=True):
        if styled and self.style is None:
            self.style = np.asarray(Image.open(os.path.join(CACHE, f"{self.name}_style.png")).convert("RGB"))
        if self.masks is None:
            self.masks = np.asarray(Image.open(os.path.join(CACHE, f"{self.name}_masks.png")).convert("RGB"))
        return self

    def source(self):
        return np.asarray(Image.open(os.path.join(SRC, f"{self.name}.png")).convert("RGB"))


# ------------------------------------------------------------------- geojson mask
def _poly_rings(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return geom["coordinates"]
    return []


def rasterize_countries(layer: Layer, geojson_path: str):
    """Returns (land, nk, sk) uint8 masks in plate pixel space."""
    d = json.load(open(geojson_path))
    out = {}
    for f in d["features"]:
        name = f["properties"].get("name", "")
        key = {"South Korea": "sk", "North Korea": "nk"}.get(name)
        if key is None:
            continue
        m = np.zeros((layer.h, layer.w), np.uint8)
        for poly in _poly_rings(f["geometry"]):
            for ring in poly:
                lon = np.array([p[0] for p in ring])
                lat = np.array([p[1] for p in ring])
                x, y = layer.px(lon, lat)
                pts = np.stack([x, y], 1)
                pts = np.round(pts).astype(np.int32).reshape(-1, 1, 2)
                if len(pts) >= 3:
                    cv2.fillPoly(m, [pts], 255, lineType=cv2.LINE_AA)
        out[key] = m
    land = cv2.bitwise_or(out.get("nk", np.zeros((layer.h, layer.w), np.uint8)),
                          out.get("sk", np.zeros((layer.h, layer.w), np.uint8)))
    # close anti-aliased seams and remove the 1px halo left by LINE_AA
    land = cv2.morphologyEx(land, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    land = cv2.GaussianBlur(land, (3, 3), 0.6)
    out["land"] = land
    return out["land"], out.get("nk", np.zeros_like(land)), out.get("sk", np.zeros_like(land))


# ------------------------------------------------------------------------ styling
def _contour_lines(field: np.ndarray, levels, color, alpha, thick=1):
    """Thin anti-aliased iso-lines of a 0..1 field."""
    acc = np.zeros(field.shape[:2], np.float32)
    f8 = np.clip(field * 255, 0, 255).astype(np.uint8)
    for lv in levels:
        lo = int(np.clip(lv * 255, 0, 254))
        band = ((np.abs(f8.astype(np.int16) - lo) <= 1).astype(np.uint8)) * 255
        edges = cv2.morphologyEx(band, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
        acc = np.maximum(acc, (edges > 0).astype(np.float32))
    acc = cv2.GaussianBlur(acc, (0, 0), 0.7) * alpha
    return acc[..., None] * color.reshape(1, 1, 3)


def coast_distance(land_u8: np.ndarray, mpp: float):
    """Distance from the coast, in km, on the water side (smoothed)."""
    ocean = (land_u8 < 128).astype(np.uint8)
    d = cv2.distanceTransform(ocean, cv2.DIST_L2, 5)
    return cv2.GaussianBlur(d * mpp / 1000.0, (0, 0), 2.2)


def style_rows(rgb: np.ndarray, land: np.ndarray, dist_km: np.ndarray, bathymetry: bool, grade: str = 'natural'):
    """Grades a horizontal band. All fields are already plate-sized slices."""
    f = rgb.astype(np.float32) * (1.0 / 255.0)
    lum = (0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2]).astype(np.float32)
    water = 1.0 - land

    # ---- ocean: depth proxy from the coast, clean shelf bands --------------
    shelf = np.clip(np.exp(-dist_km / 15.0) * 0.55 + np.exp(-dist_km / 48.0) * 0.25, 0, 1)
    ocean = DEEP.reshape(1, 1, 3) + (SHELF - DEEP).reshape(1, 1, 3) * (shelf * 0.46)[..., None]
    ocean *= (0.92 + 0.12 * np.exp(-dist_km / 6.0))[..., None]

    cf = np.clip(1.0 - dist_km / 120.0, 0, 1)
    con = _contour_lines(cf, [0.68, 0.84], CONTOUR, 0.13, 1)
    con *= (water * np.clip((dist_km - 4.0) / 6.0, 0, 1))[..., None]
    ocean = np.clip(ocean + con, 0, 255)

    # ---- land ---------------------------------------------------------------
    ln = np.clip((lum - 0.045) / 0.62, 0, 1) ** 0.80
    gx = cv2.Sobel(lum, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(lum, cv2.CV_32F, 0, 1, ksize=3)
    shade = np.clip(0.62 + (-gx * 0.42 - gy * 0.30) * 2.1, 0.35, 1.45)
    if grade == "aster":
        # ASTER's hypsometric colour reads as tan mud under a crimson tint.
        # Remap its own elevation shading onto a cool cartographic ramp instead,
        # so the theatre plates match the cool satellite plates they cut against.
        bl = (0.299 * f[..., 0] + 0.587 * f[..., 1] + 0.114 * f[..., 2])[..., None]
        lo = np.percentile(bl, 3)
        hi = np.percentile(bl, 97)
        t = np.clip((bl - lo) / max(1e-4, hi - lo), 0, 1)
        stops = np.array([0.00, 0.30, 0.55, 0.78, 1.00], np.float32)
        cols = np.array([[26, 36, 40], [44, 60, 58], [78, 86, 76], [126, 124, 112], [198, 198, 190]], np.float32)
        ramp = np.stack([np.interp(t[..., 0], stops, cols[:, c]) for c in range(3)], -1)
        f = (ramp / 255.0) * 0.88 + f * 0.12
    base = f * (1.28 + 0.95 * ln)[..., None]
    base *= shade[..., None]
    g_lum = (0.299 * base[..., 0] + 0.587 * base[..., 1] + 0.114 * base[..., 2])[..., None]
    base = np.clip((base * 0.84 + g_lum * 0.16) * 255.0, 0, 255)

    out = ocean * water[..., None] + base * land[..., None]

    edge = np.clip(land - cv2.erode((land * 255).astype(np.uint8), np.ones((3, 3), np.uint8)).astype(np.float32) / 255.0, 0, 1)
    edge = cv2.GaussianBlur(edge, (0, 0), 1.0)
    out = out * (1 - edge[..., None] * 0.25) + COAST.reshape(1, 1, 3) * edge[..., None] * 0.25
    return np.clip(out, 0, 255).astype(np.uint8)


def build(name: str, bathymetry: bool, geojson: str, max_w: int | None = None, grade: str = 'natural'):
    """Bakes one plate. Downscales *before* grading so peak memory stays small."""
    os.makedirs(CACHE, exist_ok=True)
    layer = Layer(name, use_baked=False)
    rgb = layer.source()
    land, nk, sk = rasterize_countries(layer, geojson)

    if max_w and rgb.shape[1] > max_w:
        s = max_w / rgb.shape[1]
        new = (int(round(rgb.shape[1] * s)), int(round(rgb.shape[0] * s)))
        rgb = cv2.resize(rgb, new, interpolation=cv2.INTER_AREA)
        land = cv2.resize(land, new, interpolation=cv2.INTER_AREA)
        nk = cv2.resize(nk, new, interpolation=cv2.INTER_AREA)
        sk = cv2.resize(sk, new, interpolation=cv2.INTER_AREA)
        # a plate resized by s behaves like zoom z+log2(s)
        layer.px0 *= s
        layer.py0 *= s
        layer.mpp /= s
        layer.z += math.log2(s)
        layer.w, layer.h = new

    land_f = np.clip((land.astype(np.float32) / 255.0 - 0.35) / 0.3, 0, 1).astype(np.float32)
    dist_km = coast_distance(land, layer.mpp)
    h, w = rgb.shape[:2]
    styled = np.zeros((h, w, 3), np.uint8)
    band = 320
    for y in range(0, h, band):
        y1 = min(h, y + band)
        styled[y:y1] = style_rows(rgb[y:y1], land_f[y:y1], dist_km[y:y1], bathymetry, grade)
    del rgb, land_f, dist_km

    masks = np.dstack([land, nk, sk])
    Image.fromarray(styled).save(os.path.join(CACHE, f"{name}_style.png"), optimize=True)
    Image.fromarray(masks).save(os.path.join(CACHE, f"{name}_masks.png"), optimize=True)
    meta = dict(name=name, w=int(styled.shape[1]), h=int(styled.shape[0]),
                z_effective=layer.z, mpp=layer.mpp,
                lon0=layer.meta["lon0"], lat0=layer.meta["lat0"],
                lon1=layer.meta["lon1"], lat1=layer.meta["lat1"],
                px_x0=layer.px0, px_y0=layer.py0)
    json.dump(meta, open(os.path.join(CACHE, f"{name}_meta.json"), "w"), indent=1)
    print(f"[bake] {name}: {styled.shape[1]}x{styled.shape[0]} mpp={layer.mpp:.1f} -> {CACHE}")
    return meta


if __name__ == "__main__":
    import sys
    GEO = "/workspace/globe_flip/assets/korea_borders.geojson"
    jobs = {
        "wmb_z8": dict(bathymetry=True, max_w=None),
        "wmb_z8_wide": dict(bathymetry=True, max_w=2100),
        "aster_z12_theatre": dict(bathymetry=False, max_w=1900, grade="aster"),
        "aster_z11_wide": dict(bathymetry=False, max_w=2100, grade="aster"),
        "aster_z10_pusan3": dict(bathymetry=False, max_w=1500, grade="aster"),
        "landsat_z12_wol2": dict(bathymetry=False, max_w=None),
        "landsat_z12": dict(bathymetry=False, max_w=None),
        "wmb_z7": dict(bathymetry=True, max_w=1800),
    }
    names = sys.argv[1:] or list(jobs)
    for n in names:
        build(n, geojson=GEO, **jobs[n])
