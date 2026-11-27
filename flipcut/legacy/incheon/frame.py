"""incheon/frame.py
Camera + plate warping + territory composition.

Everything is drawn at 1080x1920, north-up, in plate pixel space so every
element can be placed by lon/lat.
"""
from __future__ import annotations

import math

import cv2
import numpy as np

import mapdata

W, H = 1080, 1920
CRIMSON = np.array([224, 36, 56], np.float32)
GOLD = np.array([255, 210, 77], np.float32)

MAX_LAYERS = 2
_layers: dict = {}
_lru: list = []


def layer(name: str) -> mapdata.Layer:
    """Only two plates stay resident: each one is 15-30 MB of pixels."""
    if name in _layers:
        if name in _lru:
            _lru.remove(name)
        _lru.append(name)
        return _layers[name]
    while len(_layers) >= MAX_LAYERS and _lru:
        old = _lru.pop(0)
        _layers.pop(old, None)
    _layers[name] = mapdata.Layer(name).load()
    _lru.append(name)
    return _layers[name]


class Shot:
    """A north-up framing: centre lon/lat and the width of the frame in km."""

    def __init__(self, layer_name, lon, lat, view_km, rot=0.0):
        self.layer_name = layer_name
        self.lon = lon
        self.lat = lat
        self.view_km = view_km
        self.rot = rot

    @property
    def layer(self):
        return layer(self.layer_name)

    @property
    def scale(self):
        """screen px per plate px"""
        return self.layer.mpp / (self.view_km * 1000.0 / W)

    def matrix(self):
        lay = self.layer
        cx, cy = lay.px(self.lon, self.lat)
        s = self.scale
        th = math.radians(self.rot)
        c, sn = math.cos(th), math.sin(th)
        M = np.array([[s * c, -s * sn, W * 0.5 - (s * c * cx - s * sn * cy)],
                      [s * sn, s * c, H * 0.5 - (s * sn * cx + s * c * cy)]], np.float32)
        return M

    def project(self, lon, lat):
        lay = self.layer
        px, py = lay.px(lon, lat)
        cx, cy = lay.px(self.lon, self.lat)
        s = self.scale
        th = math.radians(self.rot)
        c, sn = math.cos(th), math.sin(th)
        dx, dy = px - cx, py - cy
        return W * 0.5 + s * (c * dx - sn * dy), H * 0.5 + s * (sn * dx + c * dy)

    def km_to_px(self, km):
        return km * 1000.0 / self.view_km * W


def warp_level(lay: mapdata.Layer, M, w=W, h=H):
    """Plate -> screen. Outside the plate the pixels become open ocean, never a
    smeared edge column (the plates carry a 15-20% margin on every side)."""
    rgb = cv2.warpAffine(lay.style, M, (w, h), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(8, 18, 32))
    msk = cv2.warpAffine(lay.masks, M, (w, h), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
    return rgb, msk


def base(shot: Shot):
    lay = shot.layer
    M = shot.matrix()
    rgb, msk = warp_level(lay, M)
    land = msk[..., 0].astype(np.float32) / 255.0
    nk = msk[..., 1].astype(np.float32) / 255.0
    sk = msk[..., 2].astype(np.float32) / 255.0
    return rgb, land, nk, sk


def apply_crimson(frame: np.ndarray, mask: np.ndarray, amount: float):
    """Refined crimson territory: a relief-preserving 50% veil, not a flat block."""
    if amount <= 0.005:
        return frame
    k = np.clip(mask * amount, 0, 1)[..., None]
    lum = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY).astype(np.float32) * (1.0 / 255.0)
    relief = (0.28 + 1.45 * lum)[..., None]
    red = CRIMSON.reshape(1, 1, 3) * relief
    out = frame.astype(np.float32) * (1 - k) + red * k
    return np.clip(out, 0, 255).astype(np.uint8)


def apply_gray(frame: np.ndarray, mask: np.ndarray, amount: float):
    if amount <= 0.005:
        return frame
    g = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
    g = np.clip((g.astype(np.float32) - 24.0) * 1.14 + 12.0, 0, 255).astype(np.uint8)
    gray3 = cv2.cvtColor(g, cv2.COLOR_GRAY2RGB)
    k = np.clip(mask * amount, 0, 1)[..., None]
    return np.clip(frame.astype(np.float32) * (1 - k) + gray3.astype(np.float32) * k, 0, 255).astype(np.uint8)


def apply_cool_steel(frame: np.ndarray, mask: np.ndarray, amount: float):
    if amount <= 0.005:
        return frame
    k = np.clip(mask * amount, 0, 1)[..., None]
    g = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY).astype(np.float32)
    cool = np.dstack([g * 0.94 + 6, g * 0.99 + 8, g * 1.06 + 14])
    return np.clip(frame.astype(np.float32) * (1 - k) + cool * k, 0, 255).astype(np.uint8)


def shade(frame: np.ndarray, k: float):
    if k >= 0.999:
        return frame
    return np.clip(frame.astype(np.float32) * k, 0, 255).astype(np.uint8)


def bottom_scrim(frame: np.ndarray, top: int = 1240, strength: float = 0.46):
    """Soft vertical scrim under the caption band (a gradient, never a box)."""
    yy = np.arange(H, dtype=np.float32)
    f = np.clip((yy - top) / (H - top), 0, 1) ** 1.35 * strength
    return (frame.astype(np.float32) * (1 - f[:, None, None])).astype(np.uint8)


def vignette(frame: np.ndarray, strength: float = 0.42, power: float = 1.6):
    yy = np.linspace(-1, 1, H, dtype=np.float32)[:, None]
    xx = np.linspace(-0.56, 0.56, W, dtype=np.float32)[None, :]
    r = np.sqrt(xx * xx + yy * yy) / 1.14
    v = np.clip(1.0 - strength * np.clip(r, 0, 1) ** power, 0, 1)
    return (frame.astype(np.float32) * v[..., None]).astype(np.uint8)


_grain = None


def grain(frame: np.ndarray, amount: float = 3.0):
    global _grain
    if _grain is None:
        rng = np.random.default_rng(11)
        g = rng.normal(0, 1, (H, W, 1)).astype(np.float32)
        _grain = cv2.GaussianBlur(g, (0, 0), 0.8)[..., None]
    return np.clip(frame.astype(np.float32) + _grain * amount, 0, 255).astype(np.uint8)
