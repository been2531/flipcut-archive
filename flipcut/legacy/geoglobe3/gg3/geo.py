"""Geography helpers for the v2 renderer: Natural Earth loading, border extraction,
polygon rings in lon/lat and geodetic lengths."""
from __future__ import annotations

import json
import math
from typing import Dict, List, Sequence, Tuple

import numpy as np
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Polygon, shape
from shapely.ops import unary_union

EARTH_R_KM = 6371.0088
HERE = "/workspace/work/geoglobe/assets"


# --------------------------------------------------------------------------- loading
def load_country(a3: str, path: str | None = None):
    path = path or f"{HERE}/ne_10m_countries.geojson"
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    for feat in data["features"]:
        if feat["properties"].get("ADM0_A3") == a3:
            return shape(feat["geometry"])
    raise KeyError(a3)


def polygons(geom) -> List[Polygon]:
    if isinstance(geom, Polygon):
        return [geom]
    out = []
    for g in getattr(geom, "geoms", []):
        if isinstance(g, Polygon):
            out.append(g)
        elif isinstance(g, MultiPolygon):
            out.extend(list(g.geoms))
    return out


def rings_of(geom) -> List[np.ndarray]:
    """Outer rings (and holes) as float arrays [lon, lat], biggest first."""
    polys = sorted(polygons(geom), key=lambda p: -p.area)
    out: List[np.ndarray] = []
    for poly in polys:
        out.append(np.asarray(poly.exterior.coords, dtype=np.float64))
    return out


def largest_polygon(geom) -> Polygon:
    return sorted(polygons(geom), key=lambda p: -p.area)[0]


def bbox_rings(geom, min_area_deg2: float = 0.0) -> Tuple[float, float, float, float]:
    """lon0, lat0, lon1, lat1 of the polygon set (optionally ignoring tiny islands)."""
    polys = [p for p in polygons(geom) if p.area >= min_area_deg2]
    xs: List[float] = []
    ys: List[float] = []
    for p in polys:
        a = np.asarray(p.exterior.coords)
        xs.extend([a[:, 0].min(), a[:, 0].max()])
        ys.extend([a[:, 1].min(), a[:, 1].max()])
    return min(xs), min(ys), max(xs), max(ys)


# --------------------------------------------------------------------------- borders
def border_lines(a3_a: str, a3_b: str) -> List[np.ndarray]:
    """Shared-boundary polylines between two countries from Natural Earth country polygons."""
    ga = load_country(a3_a)
    gb = load_country(a3_b)
    inter = ga.intersection(gb)
    lines: List[np.ndarray] = []
    geoms = [inter] if isinstance(inter, LineString) else list(getattr(inter, "geoms", []))
    for g in geoms:
        if isinstance(g, LineString) and g.length > 0.05:
            lines.append(np.asarray(g.coords, dtype=np.float64))
        elif isinstance(g, MultiLineString):
            for sub in g.geoms:
                if sub.length > 0.05:
                    lines.append(np.asarray(sub.coords, dtype=np.float64))
    return lines


def chain(pieces: Sequence[np.ndarray], tol_deg: float = 0.12) -> List[np.ndarray]:
    """Stitch unordered polylines into continuous paths."""
    remaining = [p.copy() for p in pieces if len(p) >= 2]
    paths: List[np.ndarray] = []
    while remaining:
        remaining.sort(key=lambda a: -_len(a))
        path = remaining.pop(0)
        grown = True
        while grown:
            grown = False
            for i, p in enumerate(remaining):
                d_end = min(np.hypot(*(p[0] - path[-1])), np.hypot(*(p[-1] - path[-1])))
                d_start = min(np.hypot(*(p[0] - path[0])), np.hypot(*(p[-1] - path[0])))
                if min(d_end, d_start) <= tol_deg:
                    if d_end <= d_start:
                        if np.hypot(*(p[-1] - path[-1])) <= tol_deg:
                            p = p[::-1]
                        path = np.vstack([path, p])
                    else:
                        if np.hypot(*(p[-1] - path[0])) <= tol_deg:
                            p = p[::-1]
                        path = np.vstack([p[:-1], path])
                    remaining.pop(i)
                    grown = True
                    break
        paths.append(path)
    return paths


def _len(a: np.ndarray) -> float:
    if len(a) < 2:
        return 0.0
    return float(np.hypot(*np.diff(a, axis=0).T).sum())


def resample(path: np.ndarray, step_deg: float = 0.02) -> np.ndarray:
    """Uniform arc-length resampling (lon/lat degrees)."""
    d = np.hypot(*np.diff(path, axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(d)])
    total = s[-1]
    n = max(2, int(total / step_deg) + 1)
    si = np.linspace(0, total, n)
    x = np.interp(si, s, path[:, 0])
    y = np.interp(si, s, path[:, 1])
    return np.stack([x, y], axis=1)


def cumulative_km(path: np.ndarray) -> np.ndarray:
    lon = np.radians(path[:, 0])
    lat = np.radians(path[:, 1])
    dlon = np.diff(lon)
    dlat = np.diff(lat)
    a = np.sin(dlat / 2) ** 2 + np.cos(lat[:-1]) * np.cos(lat[1:]) * np.sin(dlon / 2) ** 2
    seg = 2 * EARTH_R_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    return np.concatenate([[0.0], np.cumsum(seg)])


def main_border(a3_a: str = "USA", a3_b: str = "CAN", west_limit: float = -125.5,
                step_deg: float = 0.02) -> np.ndarray:
    """The contiguous mainland border between the two countries, ordered west -> east."""
    lines = chain(border_lines(a3_a, a3_b))
    lines.sort(key=_len, reverse=True)
    main = lines[0]
    # order west -> east over the contiguous stretch (Pacific coast to Atlantic)
    if main[0, 0] > main[-1, 0]:
        main = main[::-1]
    main = resample(main, step_deg)
    return main


def equirect_mask(geoms, w: int, h: int, thickness: int = 1) -> np.ndarray:
    """Rasterise polygon rings (outline) or filled polygons on an equirect grid."""
    import cv2

    mask = np.zeros((h, w), dtype=np.uint8)
    for geom in geoms if isinstance(geoms, (list, tuple)) else [geoms]:
        for poly in polygons(geom):
            for ring in [poly.exterior] + list(poly.interiors):
                a = np.asarray(ring.coords, dtype=np.float64)
                pts = np.stack([(a[:, 0] + 180.0) / 360.0 * w, (90.0 - a[:, 1]) / 180.0 * h], axis=1)
                pts = np.round(pts).astype(np.int32)
                if thickness > 1:
                    cv2.polylines(mask, [pts], False, 255, thickness, cv2.LINE_AA)
                else:
                    cv2.polylines(mask, [pts], False, 255, 1, cv2.LINE_AA)
    return mask


def equirect_lines(lines: Sequence[np.ndarray], w: int, h: int, thickness: int = 1) -> np.ndarray:
    import cv2

    mask = np.zeros((h, w), dtype=np.uint8)
    for a in lines:
        pts = np.stack([(a[:, 0] + 180.0) / 360.0 * w, (90.0 - a[:, 1]) / 180.0 * h], axis=1)
        cv2.polylines(mask, [np.round(pts).astype(np.int32)], False, 255, thickness, cv2.LINE_AA)
    return mask
