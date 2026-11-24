"""Geography helpers: Natural Earth loading, border stitching, equirect rasterisation."""
from __future__ import annotations

import json
import math
from typing import List, Sequence, Tuple

import numpy as np
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Polygon, shape

EARTH_R_KM = 6371.0088


# ----------------------------------------------------------------------------- loading
class Countries:
    """Lazy index over a Natural Earth admin-0 GeoJSON file."""

    def __init__(self, path: str):
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        self._by_a3: dict[str, object] = {}
        self._by_name: dict[str, object] = {}
        for feat in data["features"]:
            props = feat.get("properties", {})
            geom = shape(feat["geometry"])
            a3 = props.get("ADM0_A3") or props.get("ISO_A3")
            name = props.get("NAME") or props.get("NAME_EN")
            if a3:
                self._by_a3[a3] = geom
            if name:
                self._by_name[str(name).lower()] = geom

    def get(self, key: str):
        geom = self._by_a3.get(key) or self._by_name.get(key.lower())
        if geom is None:
            raise KeyError(f"country not found: {key}")
        return geom


def load_border_lines(path: str, a3_a: str, a3_b: str) -> List[np.ndarray]:
    """Pull every border-line feature between two countries out of Natural Earth."""
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    wanted = {a3_a, a3_b}
    out: List[np.ndarray] = []
    for feat in data["features"]:
        props = feat.get("properties", {})
        if {props.get("ADM0_A3_L"), props.get("ADM0_A3_R")} != wanted:
            continue
        geom = shape(feat["geometry"])
        lines = [geom] if isinstance(geom, LineString) else [
            g for g in getattr(geom, "geoms", []) if isinstance(g, LineString)
        ]
        for ln in lines:
            arr = np.asarray(ln.coords, dtype=np.float64)
            if len(arr) >= 2:
                out.append(arr)
    return out


# ----------------------------------------------------------------------------- stitching
def _piece_key(p: np.ndarray):
    return p[0], p[-1]


def chain_polylines(pieces: Sequence[np.ndarray], tol_deg: float = 0.08) -> List[np.ndarray]:
    """Stitch unordered polylines into as few continuous paths as possible."""
    remaining = [p.copy() for p in pieces if len(p) >= 2]
    paths: List[np.ndarray] = []
    while remaining:
        remaining.sort(key=lambda a: -_segment_len(a))
        path = remaining.pop(0)
        extended = True
        while extended:
            extended = False
            for i, p in enumerate(remaining):
                d_head = min(np.hypot(*(p[0] - path[-1])), np.hypot(*(p[-1] - path[-1])))
                d_tail = min(np.hypot(*(p[0] - path[0])), np.hypot(*(p[-1] - path[0])))
                if d_head <= tol_deg or d_tail <= tol_deg:
                    if d_head <= d_tail:
                        if np.hypot(*(p[-1] - path[-1])) <= tol_deg:
                            p = p[::-1]
                        path = np.vstack([path, p])
                    else:
                        if np.hypot(*(p[-1] - path[0])) <= tol_deg:
                            p = p[::-1]
                        path = np.vstack([p[:-1], path])
                    remaining.pop(i)
                    extended = True
                    break
        paths.append(path)
    return paths


def _segment_len(a: np.ndarray) -> float:
    if len(a) < 2:
        return 0.0
    return float(np.hypot(*np.diff(a, axis=0).T).sum())


def densify(path: np.ndarray, step_deg: float = 0.05) -> np.ndarray:
    if len(path) < 2:
        return path
    out = [path[0]]
    for a, b in zip(path[:-1], path[1:]):
        d = float(np.hypot(*(b - a)))
        n = max(1, int(math.ceil(d / step_deg)))
        for i in range(1, n + 1):
            out.append(a + (b - a) * (i / n))
    return np.asarray(out, dtype=np.float64)


def simplify(path: np.ndarray, step_deg: float = 0.03) -> np.ndarray:
    """Douglas-Peucker on lon/lat."""
    if len(path) < 3:
        return densify(path, step_deg)
    keep = [True] + [False] * (len(path) - 2) + [True]

    def rec(i: int, j: int):
        if j <= i + 1:
            return
        a, b = path[i], path[j]
        ab = b - a
        n = np.hypot(*ab)
        seg = path[i + 1:j] - a
        if n < 1e-12:
            d = np.hypot(*seg.T)
        else:
            d = np.abs(seg[:, 0] * ab[1] - seg[:, 1] * ab[0]) / n
        k = int(np.argmax(d))
        if d[k] > step_deg:
            keep[i + 1 + k] = True
            rec(i, i + 1 + k)
            rec(i + 1 + k, j)

    rec(0, len(path) - 1)
    return path[np.asarray(keep)]


# ----------------------------------------------------------------------------- measures
def path_length_km(path: np.ndarray) -> float:
    if len(path) < 2:
        return 0.0
    return float(cumulative_km(path)[-1])


def cumulative_km(path: np.ndarray) -> np.ndarray:
    lon = np.radians(path[:, 0])
    lat = np.radians(path[:, 1])
    dlon = np.diff(lon)
    dlat = np.diff(lat)
    a = np.sin(dlat / 2) ** 2 + np.cos(lat[:-1]) * np.cos(lat[1:]) * np.sin(dlon / 2) ** 2
    seg = 2 * EARTH_R_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
    return np.concatenate([[0.0], np.cumsum(seg)])


# ----------------------------------------------------------------------------- raster
def rasterize(geom, width: int, height: int) -> np.ndarray:
    """Rasterise a (multi)polygon on an equirectangular grid -> uint8 mask."""
    import cv2

    mask = np.zeros((height, width), dtype=np.uint8)
    polys = [geom] if isinstance(geom, Polygon) else [
        g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)
    ]
    for poly in polys:
        for part in _split_antimeridian(list(poly.exterior.coords)):
            pts = np.asarray([((lo + 180.0) / 360.0 * width, (90.0 - la) / 180.0 * height) for lo, la in part])
            cv2.fillPoly(mask, [np.round(pts).astype(np.int32)], 255)
    return mask


def outline_mask(geom, width: int, height: int, thickness: int = 2) -> np.ndarray:
    import cv2

    mask = np.zeros((height, width), dtype=np.uint8)
    polys = [geom] if isinstance(geom, Polygon) else [
        g for g in getattr(geom, "geoms", []) if isinstance(g, Polygon)
    ]
    for poly in polys:
        for part in _split_antimeridian(list(poly.exterior.coords)):
            pts = np.asarray([((lo + 180.0) / 360.0 * width, (90.0 - la) / 180.0 * height) for lo, la in part])
            cv2.polylines(mask, [np.round(pts).astype(np.int32)], False, 255, thickness, cv2.LINE_AA)
    return mask


def _split_antimeridian(coords: Sequence[Tuple[float, float]]) -> List[List[Tuple[float, float]]]:
    parts: List[List[Tuple[float, float]]] = []
    cur: List[Tuple[float, float]] = []
    for lon, lat in coords:
        if cur and abs(lon - cur[-1][0]) > 180.0:
            parts.append(cur)
            cur = []
        cur.append((lon, lat))
    if cur:
        parts.append(cur)
    return parts
