"""globe_flip/core/camera.py
Three-state camera engine: Glide (travel S-curve), Hold (5% breathing drift), Cut (instant hardcut).
Mathematical foundation: Minimum-jerk quintic easing + Great-circle arc interpolation.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Tuple, List, Optional
import numpy as np

W, H = 1080, 1920

@dataclass
class CamState:
    lon: float
    lat: float
    zoom: float        # View width or altitude scale (km)
    tilt: float = 45.0 # Degrees from nadir (0 = top-down, 45 = oblique)
    bearing: float = 0.0 # North rotation in degrees
    roll: float = 0.0

def quintic_ease_in_out(t: float) -> float:
    """Minimum-jerk polynomial: 6t^5 - 15t^4 + 10t^3. Zero velocity and acceleration at ends."""
    t = max(0.0, min(1.0, float(t)))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)

def smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)

def slerp_geo(lon0: float, lat0: float, lon1: float, lat1: float, t: float) -> Tuple[float, float]:
    """Spherical linear interpolation between two lat/lon coordinates."""
    r = math.radians
    p0 = (math.cos(r(lat0)) * math.cos(r(lon0)),
          math.cos(r(lat0)) * math.sin(r(lon0)),
          math.sin(r(lat0)))
    p1 = (math.cos(r(lat1)) * math.cos(r(lon1)),
          math.cos(r(lat1)) * math.sin(r(lon1)),
          math.sin(r(lat1)))
    dot = max(-1.0, min(1.0, sum(a * b for a, b in zip(p0, p1))))
    omega = math.acos(dot)
    if omega < 1e-5:
        return lon0 + t * (lon1 - lon0), lat0 + t * (lat1 - lat0)
    so = math.sin(omega)
    k0 = math.sin((1.0 - t) * omega) / so
    k1 = math.sin(t * omega) / so
    px = k0 * p0[0] + k1 * p1[0]
    py = k0 * p0[1] + k1 * p1[1]
    pz = k0 * p0[2] + k1 * p1[2]
    lat = math.degrees(math.asin(max(-1.0, min(1.0, pz))))
    lon = math.degrees(math.atan2(py, px))
    return lon, lat

def make_projection_matrix(cam: CamState, width: int = W, height: int = H) -> np.ndarray:
    """Computes affine-homography projection matrix from (lon, lat) to screen (x, y)."""
    rad = math.radians
    clat = max(1e-3, math.cos(rad(cam.lat)))
    scale = width / max(1e-3, cam.zoom)
    # Rotation
    theta = rad(cam.bearing)
    cos_t, sin_t = math.cos(theta), math.sin(theta)
    
    # 3x3 homography matrix
    H_mat = np.zeros((3, 3), dtype=np.float64)
    H_mat[0, 0] = scale * clat * cos_t
    H_mat[0, 1] = -scale * sin_t
    H_mat[0, 2] = width * 0.5 - scale * (cam.lon * clat * cos_t - cam.lat * sin_t)
    
    # Tilt compresses vertical axis
    tilt_factor = math.cos(rad(cam.tilt))
    H_mat[1, 0] = scale * clat * sin_t * tilt_factor
    H_mat[1, 1] = scale * cos_t * tilt_factor
    H_mat[1, 2] = height * 0.55 - scale * (cam.lon * clat * sin_t + cam.lat * cos_t) * tilt_factor
    
    H_mat[2, 2] = 1.0
    return H_mat

def project_lonlat(H_mat: np.ndarray, lon: float | np.ndarray, lat: float | np.ndarray):
    """Project lon, lat to screen x, y using H matrix."""
    lon = np.asarray(lon, dtype=np.float64)
    lat = np.asarray(lat, dtype=np.float64)
    den = H_mat[2, 0] * lon + H_mat[2, 1] * lat + H_mat[2, 2]
    x = (H_mat[0, 0] * lon + H_mat[0, 1] * lat + H_mat[0, 2]) / den
    y = (H_mat[1, 0] * lon + H_mat[1, 1] * lat + H_mat[1, 2]) / den
    return x, y

class CameraTrack:
    """Manages scene timeline camera states: Glide, Hold, and Cut."""
    def __init__(self):
        self.segments = [] # List of (t_start, t_end, kind, state_start, state_end)

    def add_glide(self, t0: float, t1: float, c0: CamState, c1: CamState, arc_gain: float = 0.35):
        """Glide segment: minimum-jerk travel with an altitude parabolic arc."""
        self.segments.append((t0, t1, "glide", c0, c1, arc_gain))

    def add_hold(self, t0: float, t1: float, c: CamState, drift_pct: float = 0.05):
        """Hold segment: steady explanation hold with max 5% gentle breathing drift."""
        c_end = CamState(
            lon=c.lon + 0.15,
            lat=c.lat + 0.05,
            zoom=c.zoom * (1.0 - drift_pct), # subtle zoom-in breathing
            tilt=c.tilt + 0.5,
            bearing=c.bearing + 0.3,
            roll=c.roll
        )
        self.segments.append((t0, t1, "hold", c, c_end, 0.0))

    def add_cut(self, t0: float, c: CamState):
        """Hardcut anchor."""
        self.segments.append((t0, t0, "cut", c, c, 0.0))

    def get_state(self, t: float) -> CamState:
        if not self.segments:
            return CamState(0.0, 0.0, 50.0)
        
        # Before first segment
        if t <= self.segments[0][0]:
            return self.segments[0][3]
        
        # After last segment
        if t >= self.segments[-1][1]:
            return self.segments[-1][4]
            
        for seg in self.segments:
            t0, t1, kind, c0, c1, arc = seg
            if t0 <= t <= t1:
                dt = max(1e-5, t1 - t0)
                u = (t - t0) / dt
                if kind == "glide":
                    ease = quintic_ease_in_out(u)
                    lon, lat = slerp_geo(c0.lon, c0.lat, c1.lon, c1.lat, ease)
                    # Parabolic altitude arc
                    arc_lift = math.sin(ease * math.pi) * arc * max(c0.zoom, c1.zoom)
                    zoom = (c0.zoom + ease * (c1.zoom - c0.zoom)) + arc_lift
                    tilt = c0.tilt + ease * (c1.tilt - c0.tilt)
                    bearing = c0.bearing + ease * (c1.bearing - c0.bearing)
                    return CamState(lon=lon, lat=lat, zoom=zoom, tilt=tilt, bearing=bearing)
                elif kind == "hold":
                    # Gentle sine breathing
                    ease = math.sin(u * math.pi * 0.5)
                    lon = c0.lon + ease * (c1.lon - c0.lon)
                    lat = c0.lat + ease * (c1.lat - c0.lat)
                    zoom = c0.zoom + ease * (c1.zoom - c0.zoom)
                    tilt = c0.tilt + ease * (c1.tilt - c0.tilt)
                    bearing = c0.bearing + ease * (c1.bearing - c0.bearing)
                    return CamState(lon=lon, lat=lat, zoom=zoom, tilt=tilt, bearing=bearing)
                else: # cut / instant
                    return c1
        return self.segments[-1][4]
