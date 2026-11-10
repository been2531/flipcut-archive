"""Globe / satellite cameras: orthographic, nsper, and tpers (Snyder / PROJ).

Used to test whether the Brazil 'GeoGlobe' refs are a 3D-globe render
(Google Earth Studio / Mapbox globe / Cesium / Blender sphere) rather than
web mercator. Formulas follow Snyder §23 and PROJ PJ_nsper.c (sphere).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from .core import W, H

NE2_NODR = Path('/tmp/ne_rasters/NE2_LR_LC_SR_W.tif')
NE2_HR_DR = Path('/workspace/research/basemap/NE2_HR_LC_SR_W_DR.tif')
CACHE = Path('/tmp/ggt_basemap')
CACHE.mkdir(parents=True, exist_ok=True)

R_EARTH_KM = 6371.0


@lru_cache(maxsize=2)
def ne2_eq(max_w=4096):
    """RGB equirectangular NE2, downsampled for inverse sampling."""
    src = NE2_NODR if NE2_NODR.is_file() else NE2_HR_DR
    cache = CACHE / f'ne2_eq_{max_w}.jpg'
    if cache.is_file():
        return np.asarray(Image.open(cache).convert('RGB'))
    Image.MAX_IMAGE_PIXELS = None
    im = Image.open(src).convert('RGB')
    if im.size[0] > max_w:
        h = int(round(im.size[1] * max_w / im.size[0]))
        im = im.resize((max_w, h), Image.BILINEAR)
    im.save(cache, quality=90)
    return np.asarray(im)


@lru_cache(maxsize=2)
def ne2_land_eq(max_w=4096):
    rgb = ne2_eq(max_w)
    r = rgb[:, :, 0].astype(np.int16)
    g = rgb[:, :, 1].astype(np.int16)
    b = rgb[:, :, 2].astype(np.int16)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    ocean = ((b > r + 10) & (g > r + 2)) | ((lum < 78) & (b + 8 >= r))
    ice = (lum > 205) & (np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b) < 18)
    return (~ocean & ~ice)


def _heading_rotate(x, y, heading_deg):
    if abs(heading_deg) < 1e-6:
        return x, y
    a = np.deg2rad(heading_deg)
    c, s = np.cos(a), np.sin(a)
    return x * c - y * s, x * s + y * c


def _screen_to_plane(h, w, scale, cx, cy, heading=0.0, full_w=W, full_h=H):
    """Map a (h,w) grid of screen pixels to Snyder plane coords (R=1 units)."""
    # pixel centres in full-res coordinates
    sx = (np.arange(w) + 0.5) * (full_w / w)
    sy = (np.arange(h) + 0.5) * (full_h / h)
    XX, YY = np.meshgrid(sx, sy)
    x = (XX - cx) / scale
    y = (cy - YY) / scale
    return _heading_rotate(x, y, heading)


def _lonlat_from_c(x, y, rh, sin_c, cos_c, lon0, lat0):
    lon0r, lat0r = np.deg2rad(lon0), np.deg2rad(lat0)
    s0, c0 = np.sin(lat0r), np.cos(lat0r)
    lat = np.arcsin(np.clip(cos_c * s0 + np.where(rh > 1e-12, y * sin_c * c0 / rh, 0.0), -1, 1))
    # PROJ-style lon
    yy = (cos_c - s0 * np.sin(lat)) * rh
    xx = x * sin_c * c0
    lon = lon0 + np.rad2deg(np.arctan2(xx, yy))
    lon = ((lon + 180.0) % 360.0) - 180.0
    return lon, np.rad2deg(lat)


def invert_ortho(h, w, lon0, lat0, scale, heading=0.0, cx=None, cy=None):
    cx = W / 2.0 if cx is None else cx
    cy = H / 2.0 if cy is None else cy
    x, y = _screen_to_plane(h, w, scale, cx, cy, heading)
    rh = np.hypot(x, y)
    valid = rh <= 1.0
    # c = arcsin(rho) for orthographic (rho = sin c)
    rh_c = np.clip(rh, 0, 1)
    c = np.arcsin(rh_c)
    sin_c, cos_c = np.sin(c), np.cos(c)
    lon, lat = _lonlat_from_c(x, y, np.maximum(rh, 1e-12), sin_c, cos_c, lon0, lat0)
    return lon, lat, valid


def invert_nsper(h, w, lon0, lat0, scale, h_km, heading=0.0, cx=None, cy=None,
                 tilt=0.0, azi=0.0):
    """Vertical (tilt=0) or tilted (tpers) near-side perspective. h_km = height above surface."""
    cx = W / 2.0 if cx is None else cx
    cy = H / 2.0 if cy is None else cy
    x, y = _screen_to_plane(h, w, scale, cx, cy, heading)
    pn1 = max(float(h_km), 50.0) / R_EARTH_KM  # height / R
    p = 1.0 + pn1
    pfact = (p + 1.0) / pn1

    if abs(tilt) > 1e-6:
        omega = np.deg2rad(tilt)
        gamma = np.deg2rad(azi)
        sw, cw = np.sin(omega), np.cos(omega)
        cg, sg = np.cos(gamma), np.sin(gamma)
        denom = pn1 - y * sw
        ok_den = np.abs(denom) > 1e-8
        yt = np.where(ok_den, 1.0 / denom, 0.0)
        bm = pn1 * x * yt
        bq = pn1 * y * cw * yt
        x = bm * cg + bq * sg
        y = bq * cg - bm * sg

    rh = np.hypot(x, y)
    inner = 1.0 - rh * rh * pfact
    valid = inner >= 0.0
    inner = np.clip(inner, 0.0, None)
    sinz = (p - np.sqrt(inner)) / (pn1 / np.maximum(rh, 1e-12) + np.maximum(rh, 1e-12) / pn1)
    sinz = np.clip(sinz, -1.0, 1.0)
    cosz = np.sqrt(np.clip(1.0 - sinz * sinz, 0.0, 1.0))
    # horizon: cos_c >= 1/P = 1/p
    valid = valid & (cosz >= (1.0 / p) - 1e-6) & (rh > 0)
    # centre pixel
    center = rh <= 1e-12
    lon, lat = _lonlat_from_c(x, y, np.maximum(rh, 1e-12), sinz, cosz, lon0, lat0)
    lon = np.where(center, lon0, lon)
    lat = np.where(center, lat0, lat)
    valid = valid | center
    return lon, lat, valid


def sample_eq(eq, lon, lat, valid=None):
    h, w = eq.shape[:2]
    xi = np.round((lon + 180.0) / 360.0 * w).astype(np.int32) % w
    yi = np.clip(np.round((90.0 - lat) / 180.0 * (h - 1)).astype(np.int32), 0, h - 1)
    out = eq[yi, xi]
    if valid is not None:
        if out.dtype == np.bool_ or out.dtype == bool:
            out = out & valid
        else:
            out = out.copy()
            out[~valid] = 0
    return out


def render_land(kind, params, out_hw, eq_w=2048):
    """Boolean land at (H_s, W_s). kind: 'ortho' | 'nsper' | 'tpers'."""
    hs, ws = out_hw
    lon0, lat0 = float(params['lon']), float(params['lat'])
    scale = float(params['scale'])
    heading = float(params.get('heading') or 0.0)
    cx = params.get('cx')
    cy = params.get('cy')
    if kind == 'ortho':
        lon, lat, valid = invert_ortho(hs, ws, lon0, lat0, scale, heading, cx, cy)
    else:
        lon, lat, valid = invert_nsper(
            hs, ws, lon0, lat0, scale, float(params.get('h_km') or 12000.0),
            heading, cx, cy,
            tilt=float(params.get('tilt') or 0.0),
            azi=float(params.get('azi') or 0.0),
        )
    land = sample_eq(ne2_land_eq(eq_w), lon, lat, valid)
    return land, valid


def render_rgb(kind, params, out_hw=None, eq_w=4096):
    out_hw = out_hw or (H, W)
    hs, ws = out_hw
    lon0, lat0 = float(params['lon']), float(params['lat'])
    scale = float(params['scale'])
    heading = float(params.get('heading') or 0.0)
    cx = params.get('cx')
    cy = params.get('cy')
    if kind == 'ortho':
        lon, lat, valid = invert_ortho(hs, ws, lon0, lat0, scale, heading, cx, cy)
    else:
        lon, lat, valid = invert_nsper(
            hs, ws, lon0, lat0, scale, float(params.get('h_km') or 12000.0),
            heading, cx, cy,
            tilt=float(params.get('tilt') or 0.0),
            azi=float(params.get('azi') or 0.0),
        )
    rgb = sample_eq(ne2_eq(eq_w), lon, lat)
    rgb = rgb.copy()
    rgb[~valid] = (18, 28, 36)
    return rgb, valid


def forward_ortho(lon, lat, lon0, lat0):
    """Unit-sphere orthographic forward. Returns x, y, visible."""
    dlon = np.deg2rad(np.asarray(lon) - lon0)
    latr = np.deg2rad(np.asarray(lat))
    lat0r = np.deg2rad(lat0)
    sl, cl = np.sin(latr), np.cos(latr)
    s0, c0 = np.sin(lat0r), np.cos(lat0r)
    cos_c = s0 * sl + c0 * cl * np.cos(dlon)
    x = cl * np.sin(dlon)
    y = c0 * sl - s0 * cl * np.cos(dlon)
    return x, y, cos_c >= 0.0


def forward_nsper(lon, lat, lon0, lat0, h_km):
    dlon = np.deg2rad(np.asarray(lon) - lon0)
    latr = np.deg2rad(np.asarray(lat))
    lat0r = np.deg2rad(lat0)
    sl, cl = np.sin(latr), np.cos(latr)
    s0, c0 = np.sin(lat0r), np.cos(lat0r)
    cos_c = s0 * sl + c0 * cl * np.cos(dlon)
    pn1 = max(float(h_km), 50.0) / R_EARTH_KM
    p = 1.0 + pn1
    k = pn1 / np.maximum(p - cos_c, 1e-8)
    x = k * cl * np.sin(dlon)
    y = k * (c0 * sl - s0 * cl * np.cos(dlon))
    return x, y, cos_c >= (1.0 / p)
