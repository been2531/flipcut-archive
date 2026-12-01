#!/usr/bin/env python3
"""Pixel measurements for typography gates (G-TXT-INK-VISIBLE / G-TXT-CONTRAST).

The old G-TXT-CONTRAST compared a *declared* fill colour with the median background of a
28 px box centre on the first ten records (request §7.3). That cannot see a label that was never
painted, an outline that dissolved into the plate, or a dark fill on a dark sea. These helpers
measure the frame itself:

  bg      median luminance of a ring around the ink box (the plate the letters sit on)
  ink     median luminance of the 5 % of box pixels furthest from that background (the glyph)
  ratio   WCAG contrast between the two

The definition is the one the PR #25 review used (`text_contrast.py`), so its numbers and these
are comparable.
"""
from __future__ import annotations

import numpy as np

W, H = 1080, 1920


def _lum(rgb: np.ndarray) -> np.ndarray:
    """WCAG relative luminance (sRGB linearised), per pixel."""
    a = rgb.astype(np.float32) / 255.0
    lin = np.where(a <= 0.03928, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]


def wcag(l1: float, l2: float) -> float:
    a, b = float(l1), float(l2)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def pixel_text_contrast(rgb: np.ndarray, box, ring: int = 14, q: float = 0.05):
    """(ratio, ink_luma, bg_luma) of a text box on a rendered frame, or None if unusable.

    ``box`` is the glyph box (x0, y0, x1, y1). The ring is measured *outside* the box, so the
    letters themselves never light up their own background.
    """
    if rgb is None or box is None or len(box) != 4:
        return None
    x0, y0, x1, y1 = [int(round(float(v))) for v in box]
    x0, x1 = max(0, min(x0, x1)), min(int(rgb.shape[1]), max(x0, x1))
    y0, y1 = max(0, min(y0, y1)), min(int(rgb.shape[0]), max(y0, y1))
    if x1 - x0 < 3 or y1 - y0 < 3:
        return None
    luma = _lum(rgb)
    inner = luma[y0:y1, x0:x1]
    ry0, ry1 = max(0, y0 - ring), min(luma.shape[0], y1 + ring)
    rx0, rx1 = max(0, x0 - ring), min(luma.shape[1], x1 + ring)
    outer = luma[ry0:ry1, rx0:rx1]
    mask = np.ones(outer.shape, bool)
    mask[y0 - ry0:y1 - ry0, x0 - rx0:x1 - rx0] = False
    if mask.sum() < 40:
        return None
    bg = float(np.median(outer[mask]))
    flat = inner.reshape(-1)
    if flat.size < 12:
        return None
    k = max(3, int(round(q * flat.size)))
    dist = np.abs(flat - bg)
    idx = np.argpartition(dist, -k)[-k:]
    ink = float(np.median(flat[idx]))
    return (wcag(ink, bg), ink, bg)


def text_present(rgb: np.ndarray, box, ring: int = 14, q: float = 0.05,
                 min_ratio: float = 1.5):
    """True when the box actually carries ink distinct from its background."""
    out = pixel_text_contrast(rgb, box, ring=ring, q=q)
    if out is None:
        return None
    return bool(out[0] >= float(min_ratio))


def button_box_overlap(a, b) -> int:
    """Intersection area of two boxes (helper for tests)."""
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix * iy
