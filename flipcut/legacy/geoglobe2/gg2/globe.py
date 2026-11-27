"""Orthographic globe renderer used for the opening space shot."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Tuple

import cv2
import numpy as np

from . import geo, textures

W, H = 1080, 1920


def latlon_vec(lat, lon):
    lat = np.radians(lat)
    lon = np.radians(lon)
    return np.array([np.cos(lat) * np.cos(lon), np.sin(lat), np.cos(lat) * np.sin(lon)], np.float64)


def star_field(w: int, h: int, seed: int = 5, count: int = 900) -> np.ndarray:
    rng = np.random.default_rng(seed)
    img = np.zeros((h, w), np.float32)
    xs = rng.integers(0, w, count)
    ys = rng.integers(0, h, count)
    mags = rng.power(2.2, count) * 0.9 + 0.05
    for x, y, m in zip(xs, ys, mags):
        img[y, x] = max(img[y, x], m)
    img = cv2.GaussianBlur(img, (0, 0), 0.7)
    # faint galactic haze
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    haze = np.exp(-(((xx - w * 0.72) / (w * 0.5)) ** 2 + ((yy - h * 0.30) / (h * 0.42)) ** 2)) * 0.16
    img = img + haze
    return img


class Globe:
    def __init__(self, world=None, na=None):
        self.world = world or textures.Tier("/workspace/work/geoglobe2/assets/world_4k.jpg",
                                            (-180, -90, 180, 90), sharpen=0.30)
        self.na = na
        self.stars = star_field(W, H)
        self._borders = None
        self._feature = None

    # ---------------------------------------------------------------- masks
    def prepare_masks(self, feature_path=None):
        prep = "/workspace/work/geoglobe2/out/prep"
        d = np.load(f"{prep}/globe_borders.npz")
        self._borders = d["m"]
        f = np.load(f"{prep}/feature.npz")
        self._feature = f["m"]

    # ---------------------------------------------------------------- render
    def render(self, t: float, center_lat: float, center_lon: float, radius: float,
               sun_dir: Tuple[float, float, float] = (-0.55, 0.42, 0.72),
               roll: float = 0.0, atmosphere: float = 1.0, feature_on: float = 1.0) -> np.ndarray:
        cy, cx = H * 0.5, W * 0.5
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx = (xx - cx) / radius
        dy = (yy - cy) / radius
        r2 = dx * dx + dy * dy
        inside = r2 <= 1.0
        z = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))

        if roll:
            c, s = math.cos(math.radians(roll)), math.sin(math.radians(roll))
            dx, dy = dx * c - dy * s, dx * s + dy * c

        v0 = latlon_vec(center_lat, center_lon)
        east = np.cross(np.array([0.0, 1.0, 0.0]), v0)
        east /= np.linalg.norm(east) + 1e-9
        north = np.cross(v0, east)

        nx = v0[0] * z + east[0] * dx - north[0] * dy
        ny = v0[1] * z + east[1] * dx - north[1] * dy
        nz = v0[2] * z + east[2] * dx - north[2] * dy
        lat = np.degrees(np.arcsin(np.clip(ny, -1, 1)))
        lon = np.degrees(np.arctan2(nz, nx))

        # texture sampling (equirect -> equirect remap)
        def sample(tier: textures.Tier):
            u = (lon + 180.0) / 360.0 * tier.w
            v = (90.0 - lat) / 180.0 * tier.h
            return cv2.remap(tier.img, u.astype(np.float32), v.astype(np.float32),
                             interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

        base = sample(self.world).astype(np.float32) / 255.0

        # lighting
        L = np.asarray(sun_dir, np.float32)
        L = L / np.linalg.norm(L)
        d = np.clip(nx * L[0] + ny * L[1] + nz * L[2], -1, 1)
        lit = 0.15 + 0.92 * np.clip((d + 0.20) / 0.78, 0, 1) ** 0.9
        # equatorial / terminator warmth
        warm = np.clip(d, 0, 1) ** 2
        base = base * lit[..., None]
        base = base + np.array([0.20, 0.13, 0.06], np.float32) * (warm[..., None] * 0.10)
        # fresnel rim
        rim = np.clip((np.sqrt(r2) - 0.55) / 0.45, 0, 1) ** 2.6
        base = base + np.array([0.10, 0.30, 0.65], np.float32) * (rim[..., None] * 0.55)

        # frames: country lines + the featured border
        if self._borders is not None:
            def sample_mask(m):
                u = (lon + 180.0) / 360.0 * m.shape[1]
                v = (90.0 - lat) / 180.0 * m.shape[0]
                out = cv2.remap(m, u.astype(np.float32), v.astype(np.float32),
                                interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                return out.astype(np.float32) * (1.0 / 255.0)
            bl = sample_mask(self._borders) * 0.16
            base = 1 - (1 - base) * (1 - bl[..., None] * np.array([0.6, 0.85, 1.0], np.float32))
            if self._feature is not None and feature_on > 0:
                fl = sample_mask(self._feature) * feature_on
                g = cv2.GaussianBlur(fl, (0, 0), 6) * 0.9
                base = 1 - (1 - base) * (1 - np.clip(g[..., None] * np.array([0.15, 0.72, 1.0], np.float32), 0, 1))
                base = 1 - (1 - base) * (1 - np.clip(fl[..., None] * np.array([0.75, 0.97, 1.0], np.float32), 0, 1))

        # space background + atmosphere
        frame = np.zeros((H, W, 3), np.float32)
        frame[:] = np.array([0.006, 0.010, 0.020], np.float32)
        stars = self.stars * (1.0 - np.clip((radius - 600) / 2400.0, 0, 0.85))
        frame = frame + stars[..., None] * np.array([0.75, 0.85, 1.0], np.float32)
        halo = np.exp(-np.clip(np.sqrt(r2) - 1.0, 0, 2.0) * 5.5) * atmosphere
        frame = frame + halo[..., None] * np.array([0.02, 0.10, 0.22], np.float32)
        halo2 = np.exp(-np.clip(np.sqrt(r2) - 1.0, 0, 2.0) * 16.0) * atmosphere
        frame = frame + halo2[..., None] * np.array([0.10, 0.36, 0.70], np.float32) * 0.55

        a = inside[..., None].astype(np.float32)
        frame = frame * (1 - a) + base * a
        return np.clip(frame, 0, 1)
