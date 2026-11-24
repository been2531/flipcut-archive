"""Neon border drawing: dual trim-path reveal (both ends -> centre) with deep glow."""
from __future__ import annotations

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

    def slice(self, f0: float, f1: float) -> np.ndarray:
        n = len(self.path)
        i0 = int(np.clip(round(f0 * (n - 1)), 0, n - 1))
        i1 = int(np.clip(round(f1 * (n - 1)), 0, n - 1))
        if i1 <= i0:
            i1 = min(n - 1, i0 + 1)
        return self.path[i0:i1 + 1]

    def point_at(self, frac: float) -> np.ndarray:
        frac = float(np.clip(frac, 0, 1))
        idx = frac * (len(self.path) - 1)
        i = min(int(np.floor(idx)), len(self.path) - 2)
        a, b = self.path[i], self.path[i + 1]
        return a + (b - a) * (idx - i)


def project(H: np.ndarray, pts: np.ndarray) -> List[np.ndarray]:
    x, y, den = cam.apply_H(H, pts[:, 0], pts[:, 1])
    ok = (den > 1e-6) & np.isfinite(x) & np.isfinite(y)
    out, cur = [], []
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


def _project_point(H: np.ndarray, p: np.ndarray) -> Tuple[float, float, bool]:
    x, y, den = cam.apply_H(H, np.array([p[0]]), np.array([p[1]]))
    if float(den[0]) <= 1e-6:
        return -1.0, -1.0, False
    return float(x[0]), float(y[0]), True


def _raster(H: np.ndarray, chunks: Sequence[np.ndarray], size, core_w: int) -> Tuple[np.ndarray, np.ndarray]:
    h, w = size
    core = np.zeros((h, w), np.uint8)
    thin = np.zeros((h, w), np.uint8)
    for pts in chunks:
        for s in project(H, pts):
            arr = np.round(s).astype(np.int32)
            if len(arr) < 2:
                continue
            cv2.polylines(core, [arr], False, 255, core_w, cv2.LINE_AA)
            cv2.polylines(thin, [arr], False, 255, max(2, core_w // 3), cv2.LINE_AA)
    return core, thin


def _composite(frame: np.ndarray, core: np.ndarray, thin: np.ndarray, intensity: float,
               core_w: int, color=(0.24, 0.78, 1.0), warm=(1.0, 0.72, 0.38),
               glow_gain: float = 1.0) -> None:
    Hh, Ww = frame.shape[:2]
    cm = core.astype(np.float32) / 255.0
    # 1. dark casing so the neon separates from a bright flag behind it
    casing = cv2.GaussianBlur(cm, (0, 0), core_w * 0.9) * 0.85 * intensity
    frame *= (1.0 - np.clip(casing, 0, 0.88)[..., None])

    # 2. deep glow: five scales, computed at half resolution
    hm = cv2.resize(cm, (Ww // 2, Hh // 2), interpolation=cv2.INTER_AREA)
    acc = np.zeros_like(hm)
    for rr, wt in ((3, 1.0), (6, 0.85), (12, 0.62), (24, 0.42), (48, 0.26)):
        acc += wt * cv2.GaussianBlur(hm, (0, 0), rr * 0.5)
    g1 = cv2.resize(acc, (Ww, Hh), interpolation=cv2.INTER_LINEAR)
    g2 = cv2.resize(cv2.GaussianBlur(hm, (0, 0), 30.0), (Ww, Hh), interpolation=cv2.INTER_LINEAR) * 0.85
    g3 = cv2.resize(cv2.GaussianBlur(hm, (0, 0), 17.0), (Ww, Hh), interpolation=cv2.INTER_LINEAR) * 0.55
    c1 = np.asarray(color, np.float32)
    c2 = np.asarray(warm, np.float32)
    layer = (g1 * (1.75 * intensity * glow_gain))[..., None] * c1 + \
            (g2 * (1.45 * intensity))[..., None] * (c1 * 0.5) + \
            (g3 * (0.55 * intensity))[..., None] * c2
    frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(layer, 0, 1))

    # 3. hot white core
    hot = (thin.astype(np.float32) * (1.0 / 255.0) * (1.45 * intensity))[..., None] * 0.95
    frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(hot, 0, 1))


def _spark(frame: np.ndarray, cx: float, cy: float, r: float, intensity: float,
           color=(0.24, 0.78, 1.0), gain: float = 1.0) -> None:
    Hh, Ww = frame.shape[:2]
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


def draw_neon(frame: np.ndarray, H: np.ndarray, border: BorderPath, frac: float,
              intensity: float = 1.0, core_w: int = 9, head: bool = True,
              color=(0.24, 0.78, 1.0), warm=(1.0, 0.72, 0.38), glow_gain: float = 1.0,
              pulse_pos: float | None = None) -> Tuple[float, float]:
    """Single-head reveal (kept for simple shots). Returns the projected head."""
    if frac <= 0.001 or intensity <= 0.001:
        return (-1, -1)
    pts = border.upto(frac)
    core, thin = _raster(H, [pts], frame.shape[:2], core_w)
    _composite(frame, core, thin, intensity, core_w, color, warm, glow_gain)
    end = pts[-1]
    ex, ey, ok = _project_point(H, end)
    if ok and head and 0 < frac < 0.999:
        _spark(frame, ex, ey, 52, intensity, color)
    if pulse_pos is not None and 0 < pulse_pos < 1:
        px, py, ok2 = _project_point(H, border.point_at(pulse_pos))
        if ok2:
            _spark(frame, px, py, 40, intensity, color, gain=0.9)
    return ex, ey


def draw_dual(frame: np.ndarray, H: np.ndarray, border: BorderPath, pa: float, pb: float,
              intensity: float = 1.0, core_w: int = 8, meet_p: float = -1.0,
              color=(0.24, 0.78, 1.0), warm=(1.0, 0.72, 0.38),
              pulse_pos: float | None = None, travel_pulse: bool = True) -> None:
    """Two heads, one from each end of the border, meeting in the middle.

    pa / pb: progress from the west and east ends (both reach 1.0 at the meeting point).
    meet_p: seconds since the two heads met (-1 before), drives the impact flash + shockwave.
    """
    if pa <= 0.0005 and pb <= 0.0005:
        return
    chunks = []
    if pa > 0.0005:
        chunks.append(border.slice(0.0, min(pa, 1.0)))
    if pb > 0.0005:
        chunks.append(border.slice(max(0.0, 1.0 - pb), 1.0))
    core, thin = _raster(H, chunks, frame.shape[:2], core_w)
    boost = 1.0
    if meet_p >= 0:
        boost = 1.0 + 0.55 * np.exp(-meet_p * 5.0)
    _composite(frame, core, thin, intensity * boost, core_w, color, warm)

    # leading sparks
    if 0.02 < pa < 0.995:
        px, py, ok = _project_point(H, border.point_at(pa))
        if ok:
            _spark(frame, px, py, 46, intensity, color)
    if 0.02 < pb < 0.995:
        px, py, ok = _project_point(H, border.point_at(1.0 - pb))
        if ok:
            _spark(frame, px, py, 46, intensity, color)

    if pulse_pos is not None and 0 < pulse_pos < 1 and travel_pulse:
        px, py, ok = _project_point(H, border.point_at(pulse_pos))
        if ok:
            _spark(frame, px, py, 34, intensity, color, gain=0.8)

    # meeting flash + shockwave ring
    if meet_p >= 0:
        mx, my, ok = _project_point(H, border.point_at(0.5))
        if ok:
            k = float(np.clip(meet_p / 0.85, 0, 1))
            r = 40 + 340 * k
            ring = np.zeros(frame.shape[:2], np.float32)
            cv2.circle(ring, (int(mx), int(my)), int(r), 1.0, max(2, int(16 * (1 - k) + 2)), cv2.LINE_AA)
            ring = cv2.GaussianBlur(ring, (0, 0), 3.0 + 10 * k) * (1 - k) ** 1.6
            frame[:] = fx.screen_add(frame, ring * 0.75, (0.85, 0.97, 1.0), gain=1.0)
            if meet_p < 0.5:
                _spark(frame, mx, my, 62 * (1 - meet_p * 1.4) + 26, intensity,
                       color, gain=1.15 * (1 - meet_p * 2) + 0.35)
            # travelling hot pulse down the line
            for i, frac in enumerate((0.5, 0.42, 0.58)):
                pp = frac + (0.25 if frac > 0.5 else -0.25) * np.clip(meet_p / 1.2, 0, 1)
                px, py, ok2 = _project_point(H, border.point_at(np.clip(pp, 0.02, 0.98)))
                if ok2:
                    _spark(frame, px, py, 26, intensity, color, gain=0.5 * max(0.0, 1 - meet_p / 1.2))
