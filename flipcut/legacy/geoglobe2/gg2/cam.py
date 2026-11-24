"""Plane camera: a map table seen through a pinhole camera (homography based).

World plane coordinates: u = lon * KX, v = lat  (degrees-lat units), KX = cos(REF_LAT)
so the map keeps true proportions at mid latitudes.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, List, Sequence, Tuple

import numpy as np

REF_LAT = 47.5
KX = math.cos(math.radians(REF_LAT))
FOCAL = 2900.0  # px; vertical FOV ~ 2*atan(960/2900) = 36.6 deg

# ------------------------------------------------------------------ easing
def _clamp01(x):
    return np.clip(x, 0.0, 1.0)


def lin(t):
    return t


def in_out_cubic(t):
    t = _clamp01(t)
    return np.where(t < 0.5, 4 * t ** 3, 1 - (-2 * t + 2) ** 3 / 2)


def out_cubic(t):
    t = _clamp01(t)
    return 1 - (1 - t) ** 3


def in_cubic(t):
    return _clamp01(t) ** 3


def out_quint(t):
    t = _clamp01(t)
    return 1 - (1 - t) ** 5


def in_quint(t):
    return _clamp01(t) ** 5


def in_out_quint(t):
    t = _clamp01(t)
    return np.where(t < 0.5, 16 * t ** 5, 1 - (-2 * t + 2) ** 5 / 2)


def in_out_sine(t):
    t = _clamp01(t)
    return -(np.cos(np.pi * t) - 1) / 2


def out_expo(t):
    t = _clamp01(t)
    return np.where(t >= 1.0, 1.0, 1 - 2 ** (-10 * t))


def in_expo(t):
    t = _clamp01(t)
    return np.where(t <= 0.0, 0.0, 2 ** (10 * t - 10))


def out_back(t, s=1.70158):
    t = _clamp01(t) - 1
    return 1 + (s + 1) * t ** 3 + s * t ** 2


def in_out_back(t, s=1.4):
    t = _clamp01(t)
    t2 = np.where(t < 0.5, 2 * t, 2 - 2 * t)
    v = np.where(t < 0.5,
                 ((t2 ** 2) * ((s + 1) * t2 - s)) / 2,
                 1 - (((t2 ** 2) * ((s + 1) * t2 - s)) / 2))
    return v


def smooth(t):
    t = _clamp01(t)
    return t * t * (3 - 2 * t)


EASINGS = {
    "lin": lin, "smooth": smooth, "in_out_cubic": in_out_cubic, "out_cubic": out_cubic,
    "in_cubic": in_cubic, "out_quint": out_quint, "in_quint": in_quint,
    "in_out_quint": in_out_quint, "in_out_sine": in_out_sine, "out_expo": out_expo,
    "in_expo": in_expo, "out_back": out_back, "in_out_back": in_out_back,
}


# ------------------------------------------------------------------ camera
@dataclass
class CamState:
    lon: float
    lat: float
    zoom: float          # screen px per plane unit at the camera target
    tilt: float          # degrees, 0 = top down
    bearing: float = 0.0  # degrees, rotation of the map in its own plane
    anchor: Tuple[float, float] = (0.5, 0.5)  # where the target lands in the frame
    love: float = 0.0     # log-zoom, filled by interpolation helpers


def make_H(cam: CamState, w: int, h: int) -> np.ndarray:
    t = math.radians(cam.tilt)
    b = math.radians(-cam.bearing)
    s = cam.zoom
    f = FOCAL
    d = f / s                     # camera distance above the target plane point
    ax = cam.anchor[0] * w
    ay = cam.anchor[1] * h
    u0 = cam.lon * KX
    v0 = cam.lat

    Mr = np.array([[math.cos(b), -math.sin(b), 0.0],
                   [math.sin(b), math.cos(b), 0.0],
                   [0.0, 0.0, 1.0]])
    # translate target to origin, rotate in plane, then tilt + perspective divide
    Mt = np.array([[1.0, 0.0, -u0],
                   [0.0, 1.0, -v0],
                   [0.0, 0.0, 1.0]])
    Mp = np.array([[1.0, 0.0, 0.0],
                   [0.0, math.cos(t), 0.0],
                   [0.0, math.sin(t), d]])
    Ms = np.array([[f, 0.0, ax],
                   [0.0, -f, ay],
                   [0.0, 0.0, 1.0]])
    return Ms @ Mp @ Mr @ Mt


def apply_H(H: np.ndarray, lon: np.ndarray, lat: np.ndarray):
    u = np.asarray(lon, dtype=np.float64) * KX
    v = np.asarray(lat, dtype=np.float64)
    den = H[2, 0] * u + H[2, 1] * v + H[2, 2]
    x = (H[0, 0] * u + H[0, 1] * v + H[0, 2]) / den
    y = (H[1, 0] * u + H[1, 1] * v + H[1, 2]) / den
    return x, y, den


def tex_to_plane(lon0: float, lat0: float, lon1: float, lat1: float,
                 w: int, h: int) -> np.ndarray:
    """Affine mapping texture pixel (px, py) -> plane coords (u, v)."""
    sx = (lon1 - lon0) * KX / w
    sy = (lat1 - lat0) / h
    return np.array([[sx, 0.0, lon0 * KX],
                     [0.0, -sy, lat1],
                     [0.0, 0.0, 1.0]])


def px_per_deg(zoom: float, lat: float = REF_LAT) -> float:
    """Effective screen pixels per degree of latitude at the target."""
    return zoom


# ------------------------------------------------------------------ keyframe tracks
class Track:
    """Scalar keyframes with per-segment easing; zoom is interpolated in log space."""

    def __init__(self, keys: Sequence[Tuple[float, float]], ease: str = "in_out_cubic",
                 log: bool = False):
        self.keys = sorted(keys, key=lambda k: k[0])
        self.ease = ease
        self.log = log

    def at(self, t: float) -> float:
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        if t >= ks[-1][0]:
            return ks[-1][1]
        for (t0, v0), (t1, v1) in zip(ks[:-1], ks[1:]):
            if t0 <= t <= t1:
                u = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
                e = EASINGS[self.ease](np.array([u]))[0]
                if self.log:
                    return float(math.exp(math.log(v0) + (math.log(v1) - math.log(v0)) * e))
                return float(v0 + (v1 - v0) * e)
        return ks[-1][1]


class CamTrack:
    """Camera keyframes: (t, lon, lat, zoom, tilt, bearing, ax, ay) with easing per segment."""

    FIELDS = ("lon", "lat", "zoom", "tilt", "bearing", "ax", "ay")

    def __init__(self, keys: Sequence[Sequence[float]], ease: str | Sequence[str] = "in_out_cubic"):
        self.keys = sorted([tuple(float(v) for v in k) for k in keys], key=lambda k: k[0])
        self.ease = ease

    def at(self, t: float) -> CamState:
        ks = self.keys
        if t <= ks[0][0]:
            k = ks[0]
            return CamState(k[1], k[2], k[3], k[4], k[5], (k[6], k[7]))
        if t >= ks[-1][0]:
            k = ks[-1]
            return CamState(k[1], k[2], k[3], k[4], k[5], (k[6], k[7]))
        for i, (k0, k1) in enumerate(zip(ks[:-1], ks[1:])):
            if k0[0] <= t <= k1[0]:
                u = 0.0 if k1[0] == k0[0] else (t - k0[0]) / (k1[0] - k0[0])
                ease = self.ease[i] if isinstance(self.ease, (list, tuple)) else self.ease
                e = float(EASINGS[ease](np.array([u]))[0])
                vals = []
                for f in range(1, 8):
                    if self.FIELDS[f - 1] == "zoom":
                        vals.append(math.exp(math.log(k0[f]) + (math.log(k1[f]) - math.log(k0[f])) * e))
                    else:
                        vals.append(k0[f] + (k1[f] - k0[f]) * e)
                return CamState(vals[0], vals[1], vals[2], vals[3], vals[4], (vals[5], vals[6]))
        k = ks[-1]
        return CamState(k[1], k[2], k[3], k[4], k[5], (k[6], k[7]))
