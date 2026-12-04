"""Equal Earth and Mercator projection maths (km units, numpy vectorised).

Equal Earth (Šavrič, Patterson & Jenny 2018) is the equal-area projection this
format is built on: one km² on screen is one km² on the ground everywhere, so a
transplant that keeps its pixel size is telling the truth. Mercator is here for
the opposite reason — it is the projection every phone map uses, and the account
of *why* Greenland looks like a continent.

Both directions are needed: `equal_earth` for drawing the polygons, and
`equal_earth_inv` for baking the satellite plate into Equal Earth space (each
output pixel is un-projected to lon/lat and sampled out of the Mercator plate).

Sphere radius is the archive's 6371 km (`modules.globe_proj.R_EARTH_KM`), so
areas here and in the rest of the repo are comparable.
"""
from __future__ import annotations

import numpy as np

R_KM = 6371.0

# Šavrič et al. 2018 polynomial constants.
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
SQRT3 = np.sqrt(3.0)


def _ee_theta(lat_deg):
    return np.arcsin(np.clip(SQRT3 / 2.0 * np.sin(np.deg2rad(lat_deg)), -1.0, 1.0))


def equal_earth(lon_deg, lat_deg, radius=R_KM):
    """lon/lat degrees → Equal Earth x/y in km (x east, y north)."""
    lon = np.deg2rad(np.asarray(lon_deg, dtype=np.float64))
    t = _ee_theta(lat_deg)
    t2 = t * t
    denom = 3.0 * (9.0 * A4 * t2**4 + 7.0 * A3 * t2**3 + 3.0 * A2 * t2 + A1)
    x = 2.0 * SQRT3 * lon * np.cos(t) / denom
    y = t * (A1 + A2 * t2 + A3 * t2**3 + A4 * t2**4)
    return x * radius, y * radius


def equal_earth_inv(x_km, y_km, radius=R_KM):
    """Equal Earth x/y km → lon/lat degrees (Newton on the y polynomial)."""
    y = np.asarray(y_km, dtype=np.float64) / radius
    t = y.copy()
    for _ in range(8):
        t2 = t * t
        f = t * (A1 + A2 * t2 + A3 * t2**3 + A4 * t2**4) - y
        fp = A1 + 3 * A2 * t2 + 7 * A3 * t2**3 + 9 * A4 * t2**4
        t = t - f / fp
    t2 = t * t
    denom = 3.0 * (9.0 * A4 * t2**4 + 7.0 * A3 * t2**3 + 3.0 * A2 * t2 + A1)
    lat = np.rad2deg(np.arcsin(np.clip(np.sin(t) * 2.0 / SQRT3, -1.0, 1.0)))
    lon = np.rad2deg(np.asarray(x_km, dtype=np.float64) / radius * denom /
                     (2.0 * SQRT3 * np.cos(t)))
    return lon, lat


def mercator(lon_deg, lat_deg, radius=R_KM):
    """lon/lat degrees → spherical Mercator x/y in km (equatorial scale)."""
    lon = np.deg2rad(np.asarray(lon_deg, dtype=np.float64))
    lat = np.deg2rad(np.clip(np.asarray(lat_deg, dtype=np.float64), -85.0, 85.0))
    x = radius * lon
    y = radius * np.log(np.tan(np.pi / 4.0 + lat / 2.0))
    return x, y


def mercator_inv(x_km, y_km, radius=R_KM):
    """Spherical Mercator x/y km → lon/lat degrees."""
    lon = np.rad2deg(np.asarray(x_km, dtype=np.float64) / radius)
    lat = np.rad2deg(2.0 * np.arctan(np.exp(np.asarray(y_km, dtype=np.float64) / radius)) - np.pi / 2.0)
    return lon, lat


def mercator_y(lat_deg, radius=R_KM):
    """Mercator northing of one latitude (km)."""
    lat = np.deg2rad(np.clip(float(lat_deg), -85.0, 85.0))
    return radius * np.log(np.tan(np.pi / 4.0 + lat / 2.0))


# Projection registry used by the renderer: name -> (forward, km per km of ground)
def project(name, lon_deg, lat_deg):
    name = str(name).lower()
    if name in ('ee', 'equal_earth', 'equal-area', 'equalarea'):
        return equal_earth(lon_deg, lat_deg)
    if name in ('merc', 'mercator'):
        return mercator(lon_deg, lat_deg)
    raise ValueError(f'unknown projection {name!r}')


def lat_stretch(lat_deg):
    """Linear Mercator stretch factor at a latitude (1.0 on the equator)."""
    return 1.0 / max(0.05, np.cos(np.deg2rad(float(lat_deg))))


def rotation(x, y, deg):
    """Rotate projected coords (positive = counter-clockwise on screen)."""
    if abs(float(deg)) < 1e-9:
        return x, y
    a = np.deg2rad(float(deg))
    c, s = np.cos(a), np.sin(a)
    return x * c - y * s, x * s + y * c
