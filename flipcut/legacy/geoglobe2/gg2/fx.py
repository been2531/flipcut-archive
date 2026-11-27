"""Frame effects: multi-scale glow, bloom, vignette, grain, grid, flashes, shake."""
from __future__ import annotations

from functools import lru_cache
from typing import Sequence, Tuple

import cv2
import numpy as np

from . import cam


def glow(mask: np.ndarray, radii: Sequence[float] = (4, 8, 16, 32, 64),
         weights: Sequence[float] = (1.0, 0.75, 0.5, 0.32, 0.2),
         half_res_from: float = 0.0) -> np.ndarray:
    """Deep glow: additive multi-scale gaussian (AE 'deep glow' style), computed at half res."""
    m = mask.astype(np.float32)
    if m.max() > 1.5:
        m *= 1.0 / 255.0
    h, w = m.shape
    hm = cv2.resize(m, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    acc = np.zeros((hm.shape[0], hm.shape[1]), np.float32)
    for r, wt in zip(radii, weights):
        acc += wt * cv2.GaussianBlur(hm, (0, 0), max(0.6, r * 0.5))
    return cv2.resize(acc, (w, h), interpolation=cv2.INTER_LINEAR)


def screen_add(frame: np.ndarray, layer: np.ndarray, color: Sequence[float], gain: float = 1.0):
    """frame, layer float32 0..1 (H,W,3) / (H,W); screen blend of a tinted glow."""
    if gain <= 0.001:
        return frame
    if layer.ndim == 2:
        c = np.asarray(color, np.float32).reshape(1, 1, 3)
        add = np.clip(layer * gain, 0, 1.6)[..., None] * c
    else:
        add = layer * gain
    return 1.0 - (1.0 - frame) * (1.0 - np.clip(add, 0, 1))


@lru_cache(maxsize=8)
def vignette_mask(h: int, w: int, strength: float = 0.55, power: float = 2.1,
                  cx: float = 0.5, cy: float = 0.46) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    x = (xx / w - cx) / 0.5
    y = (yy / h - cy) / 0.5
    r = np.sqrt(x * x * 0.62 + y * y * 0.9)
    v = np.clip(1.0 - strength * np.clip(r, 0, 2.2) ** power, 0.0, 1.0)
    return v


@lru_cache(maxsize=8)
def top_fade(h: int, w: int, power: float = 1.6, start: float = 0.0, end: float = 0.45) -> np.ndarray:
    yy = np.arange(h, dtype=np.float32) / h
    t = np.clip((end - yy) / max(1e-6, end - start), 0, 1) ** power
    return np.repeat(t[:, None], w, axis=1)


def apply_vignette(frame: np.ndarray, strength: float = 0.55, power: float = 2.1,
                   color: Sequence[float] = (0.004, 0.007, 0.014)) -> np.ndarray:
    h, w = frame.shape[:2]
    v = vignette_mask(h, w, strength, power)[..., None]
    c = np.asarray(color, np.float32).reshape(1, 1, 3)
    return frame * v + c * (1 - v)


def add_grain(frame: np.ndarray, amount: float = 0.020, seed: int = 0) -> np.ndarray:
    h, w = frame.shape[:2]
    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h // 2 + 1, w // 2 + 1)).astype(np.float32)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_LINEAR)
    lum = frame.mean(axis=2, keepdims=True)
    # more grain in the shadows, like film
    wgt = 0.35 + 0.9 * (1.0 - np.clip(lum * 3.0, 0, 1))
    return np.clip(frame + n[..., None] * amount * wgt, 0, 1)


def bloom(frame: np.ndarray, threshold: float = 0.72, strength: float = 0.35,
          radius: float = 22.0) -> np.ndarray:
    h, w = frame.shape[:2]
    small = cv2.resize(frame, (w // 2, h // 2), interpolation=cv2.INTER_AREA)
    lum = small.max(axis=2)
    mask = np.clip((lum - threshold) / (1 - threshold), 0, 1)[..., None]
    bright = small * mask
    b = cv2.GaussianBlur(bright, (0, 0), radius * 0.5)
    b = cv2.resize(b, (w, h), interpolation=cv2.INTER_LINEAR)
    return 1.0 - (1.0 - frame) * (1.0 - np.clip(b * strength, 0, 1))


def tech_grid(H: np.ndarray, size, step_deg: float = 10.0, alpha: float = 0.10,
              extent: Tuple[float, float, float, float] = (-170, 5, -30, 75)) -> np.ndarray:
    """Thin lat/lon coordinate lines, in world space so they move with the map."""
    w, h = size
    m = np.zeros((h, w), np.uint8)
    lon0, lat0, lon1, lat1 = extent
    lats = np.arange(np.ceil(lat0 / step_deg) * step_deg, lat1, step_deg)
    lons = np.arange(np.ceil(lon0 / step_deg) * step_deg, lon1, step_deg)
    samp = np.linspace(0, 1, 220)
    for la in lats:
        lon = lon0 + samp * (lon1 - lon0)
        x, y, den = cam.apply_H(H, lon, np.full_like(lon, la))
        pts = np.stack([x, y], 1)
        pts = pts[(den > 0) & np.isfinite(pts).all(1)]
        if len(pts) > 1:
            cv2.polylines(m, [np.round(pts).astype(np.int32)], False, 255, 1, cv2.LINE_AA)
    for lo in lons:
        lat = lat0 + samp * (lat1 - lat0)
        x, y, den = cam.apply_H(H, np.full_like(lat, lo), lat)
        pts = np.stack([x, y], 1)
        pts = pts[(den > 0) & np.isfinite(pts).all(1)]
        if len(pts) > 1:
            cv2.polylines(m, [np.round(pts).astype(np.int32)], False, 255, 1, cv2.LINE_AA)
    return (m.astype(np.float32) / 255.0) * alpha


def shake(H: np.ndarray, amount_px: float, seed: int) -> np.ndarray:
    if amount_px <= 0.01:
        return H
    rng = np.random.default_rng(seed)
    dx, dy = rng.normal(0, amount_px, 2)
    T = np.array([[1, 0, dx], [0, 1, dy], [0, 0, 1]], np.float64)
    return T @ H


def flash(frame: np.ndarray, amount: float, color: Sequence[float] = (0.72, 0.92, 1.0)):
    if amount <= 0.001:
        return frame
    c = np.asarray(color, np.float32).reshape(1, 1, 3)
    return frame + (1.0 - frame) * c * amount


def soft_radial(size, cx: float, cy: float, radius: float, soft: float = 2.0,
                falloff: float = 2.0) -> np.ndarray:
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((xx - cx * w) / (radius * w)) ** 2 + ((yy - cy * h) / (radius * w)) ** 2)
    return np.clip(1.0 - r ** falloff, 0, 1)
