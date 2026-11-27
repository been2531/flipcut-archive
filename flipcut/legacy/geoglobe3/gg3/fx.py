"""Frame effects: multi-scale glow, bloom, vignette, grain, grid, flashes, shake."""
from __future__ import annotations

import math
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


# --------------------------------------------------------------------------- v3 additions
def radial_blur(frame: np.ndarray, amount: float = 0.0, cx: float = 0.5, cy: float = 0.5,
                steps: int = 5) -> np.ndarray:
    """Zoom ('whip') blur: blend scaled copies towards/away from a focus point.

    amount > 0 smears outward (accelerating in), amount < 0 pulls inward.
    """
    if abs(amount) < 0.003:
        return frame
    h, w = frame.shape[:2]
    px, py = cx * w, cy * h
    acc = np.zeros_like(frame)
    wsum = 0.0
    for i in range(steps):
        k = 1.0 + amount * (i / max(1, steps - 1))
        M = np.array([[k, 0, px * (1 - k)], [0, k, py * (1 - k)]], np.float32)
        wt = 1.0 - 0.6 * (i / max(1, steps - 1))
        acc += cv2.warpAffine(frame, M, (w, h), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REPLICATE) * wt
        wsum += wt
    return acc / wsum


def blueprint_grid(H: np.ndarray, size, minor: float = 5.0, major: float = 15.0,
                   extent=(-170, 5, -30, 78), alpha_minor: float = 0.045,
                   alpha_major: float = 0.10) -> np.ndarray:
    """Two-scale lat/lon drafting grid in world space (moves with the map camera)."""
    w, h = size
    lon0, lat0, lon1, lat1 = extent
    layer = np.zeros((h, w), np.float32)
    samp = np.linspace(0, 1, 260)
    for step, th, a in ((minor, 1, alpha_minor), (major, 2, alpha_major)):
        m = np.zeros((h, w), np.uint8)
        lats = np.arange(np.ceil(lat0 / step) * step, lat1 + 1e-6, step)
        lons = np.arange(np.ceil(lon0 / step) * step, lon1 + 1e-6, step)
        for la in lats:
            lon = lon0 + samp * (lon1 - lon0)
            x, y, den = cam.apply_H(H, lon, np.full_like(lon, la))
            pts = np.stack([x, y], 1)
            pts = pts[(den > 0) & np.isfinite(pts).all(1)]
            if len(pts) > 1:
                cv2.polylines(m, [np.round(pts).astype(np.int32)], False, 255, th, cv2.LINE_AA)
        for lo in lons:
            lat = lat0 + samp * (lat1 - lat0)
            x, y, den = cam.apply_H(H, np.full_like(lat, lo), lat)
            pts = np.stack([x, y], 1)
            pts = pts[(den > 0) & np.isfinite(pts).all(1)]
            if len(pts) > 1:
                cv2.polylines(m, [np.round(pts).astype(np.int32)], False, 255, th, cv2.LINE_AA)
        m = cv2.GaussianBlur(m, (0, 0), 0.6)
        layer += (m.astype(np.float32) / 255.0) * a
    return layer


def paper_grain(size, amount: float = 0.03, seed: int = 4) -> np.ndarray:
    """Static drafting-paper tooth, low frequency + speckle."""
    w, h = size
    rng = np.random.default_rng(seed)
    base = rng.normal(0, 1, (h // 3 + 1, w // 3 + 1)).astype(np.float32)
    base = cv2.resize(base, (w, h), interpolation=cv2.INTER_CUBIC)
    base = cv2.GaussianBlur(base, (0, 0), 2.0)
    base /= (np.std(base) + 1e-6)
    return (base * amount).astype(np.float32)


def crossfade(a: np.ndarray, b: np.ndarray, k: float) -> np.ndarray:
    k = float(np.clip(k, 0, 1))
    return a * (1 - k) + b * k


def blueprint_hud(frame: np.ndarray, t: float, dive: float, lat: float, lon: float) -> np.ndarray:
    """Drafting-table HUD over the space shot: reticle, corner brackets, live coordinates."""
    h, w = frame.shape[:2]
    a = np.clip((t - 0.15) / 0.8, 0, 1) * (1 - np.clip((dive - 0.80) / 0.18, 0, 1))
    if a <= 0.01:
        return frame
    col = np.array([0.32, 0.78, 1.0], np.float32)
    layer = np.zeros((h, w), np.float32)
    cx, cy = w * 0.5, h * 0.46
    r = 250
    for ang in (0, 90, 180, 270):
        a0 = math.radians(ang + 12)
        a1 = math.radians(ang + 68)
        cv2.ellipse(layer, (int(cx), int(cy)), (r, r), 0, ang + 8, ang + 72, 0.85, 2, cv2.LINE_AA)
    # crosshair ticks
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        cv2.line(layer, (int(cx + dx * (r + 18)), int(cy + dy * (r + 18))),
                 (int(cx + dx * (r + 46)), int(cy + dy * (r + 46))), 0.75, 2, cv2.LINE_AA)
    # corner brackets
    m = 46
    for (x0, y0, sx, sy) in ((m, m, 1, 1), (w - m, m, -1, 1), (m, h - m, 1, -1), (w - m, h - m, -1, -1)):
        cv2.line(layer, (x0, y0), (x0 + sx * 46, y0), 0.6, 2, cv2.LINE_AA)
        cv2.line(layer, (x0, y0), (x0, y0 + sy * 46), 0.6, 2, cv2.LINE_AA)
    layer = cv2.GaussianBlur(layer, (0, 0), 0.8) * a
    frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(layer[..., None] * col, 0, 1))
    return frame
