"""Flag cloth textures mapped onto country territories.

The flag is baked once with fabric wrinkles, lighting and a sheen (so it reads as a printed
cloth lying over the map), then warped per frame with the map camera and clipped by the
country polygon.
"""
from __future__ import annotations

import os
from typing import List, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image

from . import cam, geo


def _value_noise(h: int, w: int, rng: np.random.Generator, octaves=(16, 32, 64, 128)) -> np.ndarray:
    """Smooth multi-octave noise in [-1,1]."""
    out = np.zeros((h, w), np.float32)
    amp = 1.0
    for o in octaves:
        small = rng.normal(0, 1, (max(2, h // o), max(2, w // o))).astype(np.float32)
        up = cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)
        up = cv2.GaussianBlur(up, (0, 0), max(1.0, o * 0.25))
        out += up * amp
        amp *= 0.55
    out -= out.mean()
    s = out.std()
    return out / (s + 1e-6)


def _drape(h: int, w: int, rng: np.random.Generator) -> np.ndarray:
    """Soft fabric folds: a few directional waves plus a broad bow."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / w
    yn = yy / h
    field = np.zeros((h, w), np.float32)
    for _ in range(5):
        ang = rng.uniform(0, np.pi)
        freq = rng.uniform(1.2, 3.4)
        phase = rng.uniform(0, 2 * np.pi)
        amp = rng.uniform(0.4, 1.0)
        field += amp * np.sin(2 * np.pi * (freq * (np.cos(ang) * xn + np.sin(ang) * yn)) + phase)
    # broad diagonal bow, like cloth pulled over a ridge
    field += 1.4 * np.sin(np.pi * (xn * 0.8 + yn * 0.6)) * 0.6
    field += 0.8 * (xn - 0.5)
    return field


def bake_flag(path: str, size: Tuple[int, int], seed: int = 7, wrinkle: float = 0.0045,
              sheen: float = 0.10) -> np.ndarray:
    """Flag RGB with baked cloth shading, as float32 0..1."""
    im = Image.open(path).convert("RGB").resize(size, Image.LANCZOS)
    rgb = np.asarray(im, np.float32) / 255.0
    h, w = rgb.shape[:2]
    rng = np.random.default_rng(seed)

    height = _drape(h, w, rng) * 0.55
    height += _value_noise(h, w, rng) * 0.30
    height *= wrinkle
    gy, gx = np.gradient(height)
    nx = -gx
    ny = -gy
    nz = np.ones_like(gx) * 0.02
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / norm, ny / norm, nz / norm

    L = np.array([-0.42, -0.55, 0.72], np.float32)
    L /= np.linalg.norm(L)
    diff = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0.0, 1.0)
    shade = 0.74 + 0.60 * diff                     # 0.74 .. 1.34
    # specular sheen along the folds
    hx, hy, hz = L[0], L[1], L[2] + 1.0
    hn = np.sqrt(hx * hx + hy * hy + hz * hz)
    spec = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0.0, 1.0) ** 28
    shade = shade + spec * sheen
    # keep whites white, let shadows fall
    out = rgb * shade[..., None]
    out = out + spec[..., None] * 0.12 * (1 - rgb)
    # gentle top-left key light so the whole flag reads as lit from above
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    keylight = 1.0 + 0.10 * (0.5 - xx / w) + 0.06 * (0.5 - yy / h)
    out *= keylight[..., None]
    # sit the cloth in the scene's cool grade
    out = out * 0.98
    out = out * (1 - 0.20) + out * np.array([0.90, 0.94, 1.02], np.float32) * 0.20
    # micro fabric grain
    grain = rng.normal(0, 0.006, (h, w, 1)).astype(np.float32)
    out = out + grain
    return np.clip(out * 255.0, 0, 255).astype(np.uint8)


class FlagLayer:
    """One country's flag mapped onto its territory."""

    def __init__(self, a3: str, flag_path: str, seed: int = 7,
                 lon_min: float | None = None, flag_px: int = 1700, cache_dir: str | None = None):
        self.a3 = a3
        cache = f"{cache_dir}/rings_{a3}.npz" if cache_dir else None
        if cache and os.path.exists(cache):
            d = np.load(cache)
            counts = d["counts"]
            pts = d["pts"]
            self.rings = []
            i = 0
            for c in counts:
                self.rings.append(pts[i:i + c].astype(np.float64))
                i += c
            main = max(self.rings, key=lambda r: (r[:, 0].max() - r[:, 0].min()) *
                       (r[:, 1].max() - r[:, 1].min()) * 0.5)
            a = main
        else:
            geom = geo.load_country(a3)
            polys = geo.polygons(geom)
            if lon_min is not None:
                keep = []
                for p in polys:
                    c = p.representative_point()
                    if c.x >= lon_min:
                        keep.append(p)
                polys = keep
            self.rings: List[np.ndarray] = [np.asarray(p.exterior.coords) for p in polys]
            main = max(polys, key=lambda p: p.area)
            a = np.asarray(main.exterior.coords)
        self.bbox = (float(a[:, 0].min()), float(a[:, 1].min()),
                     float(a[:, 0].max()), float(a[:, 1].max()))
        # flag texture: keep the flag's aspect, cover the bbox
        bw = (self.bbox[2] - self.bbox[0]) * cam.KX
        bh = (self.bbox[3] - self.bbox[1])
        src_im = Image.open(flag_path)
        aspect = src_im.width / src_im.height
        if flag_px:
            if aspect >= bw / bh:
                size = (int(flag_px), int(flag_px / aspect))
            else:
                size = (int(flag_px * aspect), int(flag_px))
        else:
            size = src_im.size
        self.tex = bake_flag(flag_path, size, seed=seed)
        self.h, self.w = self.tex.shape[:2]
        # map flag pixels onto the country bbox plane coords (cover)
        u0, v0, u1, v1 = self.bbox[0] * cam.KX, self.bbox[1], self.bbox[2] * cam.KX, self.bbox[3]
        self.flag_affine = np.array([[(u1 - u0) / self.w, 0.0, u0],
                                    [0.0, -(v1 - v0) / self.h, v1],
                                    [0.0, 0.0, 1.0]])

    # ------------------------------------------------------------------ drawing
    def _affine_scaled(self, scale: float, cx: float = 0.5, cy: float = 0.5) -> np.ndarray:
        if abs(scale - 1.0) < 1e-5:
            return self.flag_affine
        S = np.array([[scale, 0, (1 - scale) * cx * self.w],
                      [0, scale, (1 - scale) * cy * self.h],
                      [0, 0, 1]], float)
        return self.flag_affine @ S

    def polygon_mask(self, H: np.ndarray, size, lux=None) -> np.ndarray:
        """Crisp interior mask of the territory in screen space."""
        w, h = size
        m = np.zeros((h, w), np.uint8)
        polys = []
        for r in self.rings:
            x, y, den = cam.apply_H(H, r[:, 0], r[:, 1])
            ok = den > 0
            if ok.sum() < 3:
                continue
            pts = np.stack([x[ok], y[ok]], axis=1)
            if not np.isfinite(pts).all():
                continue
            if pts[:, 0].max() < -50 or pts[:, 0].min() > w + 50:
                continue
            if pts[:, 1].max() < -50 or pts[:, 1].min() > h + 50:
                continue
            polys.append(np.round(pts).astype(np.int32))
        if polys:
            cv2.fillPoly(m, polys, 255)
        return m

    def warp_texture(self, H: np.ndarray, size, scale: float = 1.0) -> np.ndarray:
        M = H @ self._affine_scaled(scale)
        M = M / M[2, 2]
        return cv2.warpPerspective(self.tex, M, size, flags=cv2.INTER_LINEAR,
                                   borderMode=cv2.BORDER_REPLICATE)


def lon_reveal(lon_map: np.ndarray, lon0: float, lon1: float, soft: float = 1.4) -> np.ndarray:
    """0..1 ramp along longitude for the wipe-in."""
    return np.clip((lon_map - lon0) / max(1e-6, (lon1 - lon0)), 0.0, 1.0)


def lonlat_maps(H: np.ndarray, size, downscale: int = 8):
    """Low-res lon/lat images for a frame, from the camera homography."""
    w, h = size
    sw, sh = max(2, w // downscale), max(2, h // downscale)
    xs = (np.arange(sw, dtype=np.float32) + 0.5) * downscale
    ys = (np.arange(sh, dtype=np.float32) + 0.5) * downscale
    X, Y = np.meshgrid(xs, ys)
    Hi = np.linalg.inv(H)
    den = Hi[2, 0] * X + Hi[2, 1] * Y + Hi[2, 2]
    u = (Hi[0, 0] * X + Hi[0, 1] * Y + Hi[0, 2]) / den
    v = (Hi[1, 0] * X + Hi[1, 1] * Y + Hi[1, 2]) / den
    lon = u / cam.KX
    lat = v
    ok = den > 1e-6
    return lon.astype(np.float32), lat.astype(np.float32), ok, (sw, sh)
