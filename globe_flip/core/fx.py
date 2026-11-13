"""globe_flip/core/fx.py
Core visual effects: 5-stage deep glow, kinetic neon vectors, travelling light pulses,
radial whip blur, and dark-tech vignetting.
"""
from __future__ import annotations
import math
import cv2
import numpy as np

def screen_blend(base: np.ndarray, layer: np.ndarray, color=(0.3, 0.85, 1.0), gain: float = 1.0) -> np.ndarray:
    """Screen blend mode: 1 - (1 - base) * (1 - layer * color * gain)."""
    col = np.asarray(color, dtype=np.float32).reshape(1, 1, 3)
    tint = np.clip(layer[..., None] * col * gain, 0.0, 1.0)
    return 1.0 - (1.0 - base) * (1.0 - tint)

def deep_glow(mask: np.ndarray, intensity: float = 1.0, color=(0.3, 0.85, 1.0)) -> np.ndarray:
    """5-stage multi-scale Gaussian blur simulating true optical neon diffusion."""
    m = mask.astype(np.float32)
    if m.max() > 1.0:
        m /= 255.0
        
    g1 = cv2.GaussianBlur(m, (0, 0), 2.5) * 0.40
    g2 = cv2.GaussianBlur(m, (0, 0), 8.0) * 0.35
    g3 = cv2.GaussianBlur(m, (0, 0), 22.0) * 0.25
    g4 = cv2.GaussianBlur(m, (0, 0), 55.0) * 0.18
    g5 = cv2.GaussianBlur(m, (0, 0), 120.0) * 0.12
    
    acc = (g1 + g2 + g3 + g4 + g5) * intensity
    return np.clip(acc, 0.0, 1.0)

def draw_neon_path(frame: np.ndarray, pts: np.ndarray, progress: float, 
                   color=(0.2, 0.9, 1.0), width: int = 12, glow_gain: float = 1.4):
    """Draws a progressive neon path with deep glow and core brightness."""
    if len(pts) < 2 or progress <= 0.0:
        return frame
    
    h, w = frame.shape[:2]
    progress = float(np.clip(progress, 0.0, 1.0))
    n_pts = max(2, int(round(len(pts) * progress)))
    sub_pts = pts[:n_pts]
    
    # 1. Base core raster mask
    mask = np.zeros((h, w), dtype=np.float32)
    poly = np.round(sub_pts).astype(np.int32)
    cv2.polylines(mask, [poly], False, 1.0, width, cv2.LINE_AA)
    
    # 2. 5-stage optical glow
    glow = deep_glow(mask, intensity=glow_gain, color=color)
    frame[:] = screen_blend(frame, glow, color=color)
    
    # 3. Hot white core line
    thin_mask = np.zeros((h, w), dtype=np.float32)
    cv2.polylines(thin_mask, [poly], False, 1.0, max(2, width // 3), cv2.LINE_AA)
    frame[:] = screen_blend(frame, thin_mask, color=(1.0, 1.0, 1.0), gain=1.2)
    return frame

def draw_travelling_pulses(frame: np.ndarray, pts: np.ndarray, t: float, 
                           speed: float = 1.8, count: int = 4, radius: int = 14, color=(1.0, 1.0, 0.4)):
    """Draws light packets / pulses travelling continuously along a path."""
    if len(pts) < 2:
        return frame
    h, w = frame.shape[:2]
    # Compute cumulative path distance
    diffs = np.diff(pts, axis=0)
    dists = np.hypot(diffs[:, 0], diffs[:, 1])
    cum_dist = np.insert(np.cumsum(dists), 0, 0.0)
    total_dist = cum_dist[-1]
    if total_dist < 1e-3:
        return frame
        
    for i in range(count):
        phase = ((t * speed + i / count) % 1.0)
        target_d = phase * total_dist
        idx = np.searchsorted(cum_dist, target_d)
        idx = min(len(pts) - 1, max(1, idx))
        seg_d = cum_dist[idx] - cum_dist[idx - 1]
        u = 0.0 if seg_d < 1e-4 else (target_d - cum_dist[idx - 1]) / seg_d
        pos = pts[idx - 1] + u * (pts[idx] - pts[idx - 1])
        px, py = int(round(pos[0])), int(round(pos[1]))
        if 0 <= px < w and 0 <= py < h:
            cv2.circle(frame, (px, py), radius, color, -1, cv2.LINE_AA)
            # Pulse halo
            cv2.circle(frame, (px, py), radius * 2, color, 2, cv2.LINE_AA)
    return frame

def vignette(frame: np.ndarray, strength: float = 0.65, falloff: float = 1.8) -> np.ndarray:
    """Dark-tech vignette to focus attention on center and submerge boundaries."""
    h, w = frame.shape[:2]
    y = np.linspace(-1, 1, h)[:, None]
    x = np.linspace(-1, 1, w)[None, :]
    r = np.sqrt(x * x + y * y)
    mask = np.clip(1.0 - (r / 1.414) ** falloff * strength, 0.0, 1.0)
    return frame * mask[..., None]

def radial_whip_blur(frame: np.ndarray, amount: float = 0.0, cx: float = 0.5, cy: float = 0.5, steps: int = 5) -> np.ndarray:
    """Zoom/whip blur during high-speed camera dives."""
    if abs(amount) < 0.003:
        return frame
    h, w = frame.shape[:2]
    px, py = cx * w, cy * h
    acc = np.zeros_like(frame, dtype=np.float32)
    wsum = 0.0
    for i in range(steps):
        k = 1.0 + amount * (i / max(1, steps - 1))
        M = np.array([[k, 0, px * (1 - k)], [0, k, py * (1 - k)]], np.float32)
        wt = 1.0 - 0.5 * (i / max(1, steps - 1))
        acc += cv2.warpAffine(frame, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * wt
        wsum += wt
    return acc / wsum
