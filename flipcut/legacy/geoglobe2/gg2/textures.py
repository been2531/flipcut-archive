"""Earth texture tiers with a cinematic grade."""
from __future__ import annotations

import cv2
import numpy as np
from PIL import Image

from . import cam


def _grade(img: np.ndarray) -> np.ndarray:
    """Blue Marble -> cinematic dark-tech look (done once per texture)."""
    x = img.astype(np.float32) / 255.0
    # lift: the source is very dark (ocean ~6/255)
    x = x * 1.62
    x = x / (1.0 + np.maximum(x - 0.62, 0.0) * 0.55)
    lum = x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722
    x = np.clip((x - 0.30) * 1.10 + 0.30, 0, 1)
    lum = x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722
    x = lum[..., None] + (x - lum[..., None]) * 0.88
    # ocean -> deep teal navy with visible shelf
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    water = np.clip((b - r) * 3.4 - 0.18, 0.0, 1.0)
    soft = cv2.GaussianBlur(x, (0, 0), 2.2)          # calm the jpeg noise / ripples at sea
    x = x * (1.0 - water[..., None]) + soft * water[..., None]
    deep = np.array([0.024, 0.062, 0.112], np.float32)
    x = x * (1.0 - 0.62 * water[..., None]) + deep * 0.62 * water[..., None]
    # ice / snow does not blow out
    ll = np.clip(x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722, 0, 1)
    mx = x.max(axis=2); mn = x.min(axis=2)
    ice = np.clip((ll - 0.62) * 3.2, 0, 1) * np.clip(1.0 - (mx - mn) * 4.0, 0, 1)
    x = x * (1.0 - 0.18 * ice[..., None])
    # cool shadows
    lum = x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722
    x = x + np.array([-0.006, 0.006, 0.020], np.float32) * np.clip(1 - lum * 2.0, 0, 1)[..., None]
    return np.clip(x * 255.0, 0, 255).astype(np.uint8)


def _sharpen(img: np.ndarray, amount: float = 0.55, strip: int = 512) -> np.ndarray:
    out = np.empty_like(img)
    for y0 in range(0, img.shape[0], strip):
        blk = img[y0:y0 + strip]
        blur = cv2.GaussianBlur(blk, (0, 0), 1.4)
        out[y0:y0 + strip] = cv2.addWeighted(blk, 1 + amount, blur, -amount, 0)
    return out


def _grade_tiled(img: np.ndarray, strip: int = 384) -> np.ndarray:
    out = np.empty_like(img)
    for y0 in range(0, img.shape[0], strip):
        out[y0:y0 + strip] = _grade(img[y0:y0 + strip])
    return out


class Tier:
    """One equirectangular texture covering [lon0,lon1]x[lat0,lat1]."""

    def __init__(self, path: str, bbox, max_width: int | None = None, grade: bool = True,
                 sharpen: float = 0.5):
        im = Image.open(path).convert("RGB")
        if max_width and im.width > max_width:
            im = im.resize((max_width, int(im.height * max_width / im.width)), Image.LANCZOS)
        arr = np.asarray(im, dtype=np.uint8)
        arr = _grade_tiled(arr) if grade else arr
        if sharpen > 0:
            arr = _sharpen(arr, sharpen)
        self.img = np.ascontiguousarray(arr)
        self.bbox = tuple(float(v) for v in bbox)
        self.h, self.w = self.img.shape[:2]
        self.affine = cam.tex_to_plane(*self.bbox, self.w, self.h)

    def warp(self, H: np.ndarray, size, border=cv2.BORDER_REPLICATE, interp=cv2.INTER_LINEAR):
        M = H @ self.affine
        M = M / M[2, 2]                      # warpPerspective takes the forward map here
        return cv2.warpPerspective(self.img, M, size, flags=interp, borderMode=border)

    def coverage(self, H: np.ndarray, size, feather_px: float = 60.0):
        """Where this tier actually has data (1 inside, 0 outside), feathered."""
        m = np.zeros((self.h, self.w), np.uint8)
        m[:] = 255
        M = H @ self.affine
        M = M / M[2, 2]
        out = cv2.warpPerspective(m, M, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        # erode inward so the data edge fades instead of showing a hard seam
        if feather_px > 0:
            k = int(max(3, feather_px * 0.55)) | 1
            out = cv2.erode(out, np.ones((k, k), np.uint8))
            out = cv2.GaussianBlur(out, (0, 0), feather_px * 0.30)
        return out.astype(np.float32) / 255.0
