"""Neon border drawing with trim-path reveal and deep glow."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Sequence, Tuple

import cv2
import numpy as np

from . import cam, fx, geo


class BorderPath:
    def __init__(self, path: np.ndarray, step_deg: float = 0.02):
        self.path = geo.resample(path, step_deg)
        self.km = geo.cumulative_km(self.path)
        self.length = float(self.km[-1])

    def upto(self, frac: float) -> np.ndarray:
        frac = float(np.clip(frac, 0.0, 1.0))
        n = max(2, int(round(frac * (len(self.path) - 1))) + 1)
        return self.path[:n]

    def point_at(self, frac: float) -> np.ndarray:
        frac = float(np.clip(frac, 0, 1))
        idx = frac * (len(self.path) - 1)
        i = int(np.floor(idx))
        i = min(i, len(self.path) - 2)
        a, b = self.path[i], self.path[i + 1]
        return a + (b - a) * (idx - i)


def project(H: np.ndarray, pts: np.ndarray) -> np.ndarray:
    x, y, den = cam.apply_H(H, pts[:, 0], pts[:, 1])
    ok = (den > 1e-6) & np.isfinite(x) & np.isfinite(y)
    out = []
    cur = []
    for k in range(len(pts)):
        if ok[k]:
            cur.append((x[k], y[k]))
        else:
            if len(cur) > 1:
                out.append(np.asarray(cur))
            cur = []
    if len(cur) > 1:
        out.append(np.asarray(cur))
    return out


def draw_neon(frame: np.ndarray, H: np.ndarray, border: BorderPath, frac: float,
              intensity: float = 1.0, core_w: int = 9, head: bool = True,
              color=(0.24, 0.78, 1.0), warm=(1.0, 0.72, 0.38), glow_gain: float = 1.0,
              pulse_pos: float | None = None) -> Tuple[float, float]:
    """Draw the lit portion of the border; returns the projected head position."""
    if frac <= 0.001 or intensity <= 0.001:
        return (-1, -1)
    Hh, Ww = frame.shape[:2]
    pts = border.upto(frac)
    segs = project(H, pts)
    if not segs:
        return (-1, -1)

    core = np.zeros((Hh, Ww), np.uint8)
    thin = np.zeros((Hh, Ww), np.uint8)
    for s in segs:
        arr = np.round(s).astype(np.int32)
        if len(arr) < 2:
            continue
        cv2.polylines(core, [arr], False, 255, core_w, cv2.LINE_AA)
        cv2.polylines(thin, [arr], False, 255, max(2, core_w // 3), cv2.LINE_AA)

    cm = core.astype(np.float32) / 255.0
    # 1. dark casing so the neon separates from a bright flag behind it
    casing = cv2.GaussianBlur(cm, (0, 0), core_w * 0.9) * 0.85 * intensity
    frame *= (1.0 - np.clip(casing, 0, 0.88)[..., None])

    # 2. deep glow (multi-scale) + broad atmospheric bloom + warm bloom in one layer
    hm = cv2.resize(cm, (Ww // 2, Hh // 2), interpolation=cv2.INTER_AREA)
    acc = np.zeros_like(hm)
    for rr, wt in ((3, 1.0), (6, 0.85), (12, 0.62), (24, 0.42), (48, 0.26)):
        acc += wt * cv2.GaussianBlur(hm, (0, 0), rr * 0.5)
    g1 = cv2.resize(acc, (Ww, Hh), interpolation=cv2.INTER_LINEAR)
    g2 = cv2.resize(cv2.GaussianBlur(hm, (0, 0), 30.0), (Ww, Hh), interpolation=cv2.INTER_LINEAR) * 0.85
    g3 = cv2.resize(cv2.GaussianBlur(hm, (0, 0), 17.0), (Ww, Hh), interpolation=cv2.INTER_LINEAR) * 0.55
    c1 = np.asarray(color, np.float32)
    c2 = np.asarray(warm, np.float32)
    layer = (g1 * (2.2 * intensity * glow_gain))[..., None] * c1 + \
            (g2 * (1.9 * intensity))[..., None] * (c1 * 0.5) + \
            (g3 * (0.55 * intensity))[..., None] * c2
    frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(layer, 0, 1))

    # 3. hot white core
    hot = (thin.astype(np.float32) * (1.0 / 255.0) * (1.5 * intensity))[..., None] * 0.99
    frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(hot, 0, 1))

    end_xy = (float(segs[-1][-1, 0]), float(segs[-1][-1, 1]))
    def spark(cx, cy, r, gain=1.0):
        x0, x1 = int(max(0, cx - r)), int(min(Ww, cx + r))
        y0, y1 = int(max(0, cy - r)), int(min(Hh, cy + r))
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        spr = np.clip(1 - d / r, 0, 1) ** 2.4
        frame[y0:y1, x0:x1] = fx.screen_add(frame[y0:y1, x0:x1], spr, (1.0, 0.99, 1.0),
                                            gain=1.6 * gain * intensity)
        spr2 = np.clip(1 - d / (r * 0.42), 0, 1) ** 1.5
        frame[y0:y1, x0:x1] = fx.screen_add(frame[y0:y1, x0:x1], spr2, color,
                                            gain=2.0 * gain * intensity)

    if head and 0 < frac < 0.999:
        spark(end_xy[0], end_xy[1], 52)
    if pulse_pos is not None and 0 < pulse_pos < 1:
        p = border.point_at(pulse_pos)
        x, y, den = cam.apply_H(H, np.array([p[0]]), np.array([p[1]]))
        if float(den[0]) > 0:
            spark(float(x[0]), float(y[0]), 40, gain=0.9)
    return end_xy
