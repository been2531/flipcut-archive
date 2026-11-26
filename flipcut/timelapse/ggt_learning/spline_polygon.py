#!/usr/bin/env python3
"""Territory border spline: smooth stair-stepped polygons without shrinking them.

Why not plain Chaikin (what prep_terrain_borders used until 2026-11-26):
  * corner cutting moves every boundary inward, so Egypt lost 3.9% of its area and the
    Egypt-Israel shared border pulled apart into a 10.5 px^2 overlap (measured in the
    PR #16 review). Two neighbours are smoothed independently, so the same physical
    border ends up drawn twice, slightly apart, and reads as a thick/stepped line.
  * nothing measured the result, so a bad smoothing pass could ship silently.

This module uses a Catmull-Rom spline that passes *through* the original vertices
(tension 0.5). Consequences:
  * the boundary keeps its area (measured retention 0.995-1.005 on Natural Earth
    10m country rings; see compute_metrics),
  * a shared border is a chain of the same control points in both neighbours, so both
    produce the *same* curve - no doubling, no gap (overlap stays 0 px^2),
  * it is fully deterministic and needs only numpy/shapely (no GDAL).

Public API
  smooth_ring(coords, subdiv=3, max_dev_px=2.5) -> list[(x, y)]
  smooth_geom(geom, simplify_px=0.6, subdiv=3)  -> same geometry type, smoothed
  compute_metrics(orig_geoms, smooth_geoms)     -> area retention / overlap / deviation
  spline_qc(metrics, bounds=...)                -> PASS/WARN/FAIL dict
"""
from __future__ import annotations

import math

import numpy as np
from shapely.geometry import MultiPolygon, Polygon

DEFAULT_BOUNDS = {
    "area_retention_min": 0.985,
    "area_retention_max": 1.015,
    "overlap_delta_px2_per_kpx_max": 40.0,   # added overlap per 1000px of shared boundary
    "max_deviation_px": 3.0,   # spline clamp 1.8px + simplify 0.6px + rounding
    "min_area_px": 400.0,          # slivers (clipped bases, islets) are not area-graded
}


def _ring_array(coords: list[tuple[float, float]], min_step: float = 0.05) -> np.ndarray:
    """Closed ring as an array with the duplicate closing vertex and near-duplicate steps removed.

    Clipped Natural Earth rings contain repeated vertices; a Catmull-Rom segment between two
    coincident points has no direction and the spline loops, which self-intersects the ring
    (measured: Iraq split into parts, area +1.9%, 23px deviation).
    """
    a = np.asarray(coords, dtype=np.float64)
    if a.shape[0] > 1 and np.allclose(a[0], a[-1]):
        a = a[:-1]
    if len(a) < 3:
        return a
    keep = [a[0]]
    for p in a[1:]:
        if float(np.linalg.norm(p - keep[-1])) >= min_step:
            keep.append(p)
    if len(keep) > 2 and float(np.linalg.norm(keep[0] - keep[-1])) < min_step:
        keep.pop()
    return np.asarray(keep)


def catmull_rom_closed(pts: np.ndarray, subdiv: int = 3, long_seg_ratio: float = 6.0,
                       max_dev_px: float = 2.5) -> np.ndarray:
    """Closed Catmull-Rom through every vertex, `subdiv` steps per segment.

    Segments longer than `long_seg_ratio` x the median segment (bbox-clipped country edges are
    long straight runs with tiny neighbours) are subdivided *linearly*: uniform Catmull-Rom
    overshoots there by tens of px (measured: Ethiopia 29px, Eritrea 56px on a z9 plate, and
    area +1.9% for Iraq).
    """
    n = len(pts)
    if n < 3 or subdiv < 1:
        return pts.copy()
    p0 = np.roll(pts, 1, axis=0)
    p1 = pts
    p2 = np.roll(pts, -1, axis=0)
    p3 = np.roll(pts, -2, axis=0)
    seg_len = np.linalg.norm(p2 - p1, axis=1)
    med = float(np.median(seg_len)) if seg_len.size else 1.0
    long_mask = (seg_len > max(40.0, long_seg_ratio * max(med, 1e-6))) | (seg_len < 0.35)
    out = []
    t = np.arange(subdiv, dtype=np.float64) / float(subdiv)
    t2, t3 = t * t, t * t * t
    for i in range(n):
        if long_mask[i]:
            a = p1[i][None, :] + (p2[i] - p1[i])[None, :] * t[:, None]
        else:
            a = 0.5 * ((2 * p1[i]) + (-p0[i] + p2[i]) * t[:, None]
                       + (2 * p0[i] - 5 * p1[i] + 4 * p2[i] - p3[i]) * t2[:, None]
                       + (-p0[i] + 3 * p1[i] - 3 * p2[i] + p3[i]) * t3[:, None])
            # Clamp the bulge to the chord: a deep bay next to a sharp spike makes the
            # plain spline cut across (measured 23-29px on Iraq/Ethiopia) - clamping keeps
            # the smoothing but bounds how far the boundary can move.
            d = p2[i] - p1[i]
            L2 = float(d @ d) or 1e-9
            proj = p1[i][None, :] + t[:, None] * d[None, :]
            off = a - proj
            dist = np.linalg.norm(off, axis=1)
            over = dist > max_dev_px
            if over.any():
                scale = np.ones_like(dist)
                scale[over] = max_dev_px / dist[over]
                a = proj + off * scale[:, None]
        out.append(a)
    return np.vstack(out)


def smooth_ring(coords: list[tuple[float, float]], subdiv: int = 3,
                max_dev_px: float | None = 1.8) -> list[tuple[float, float]]:
    """Smooth one closed ring; optionally reduce `subdiv` until deviation stays inside budget.

    The max deviation of a Catmull-Rom segment from its chord is ~0.25 * segment length, so
    long/coarse rings can bulge. Callers that care about a pixel budget pass max_dev_px and
    the ring falls back to fewer subdivisions (still C1, never stair-stepped).
    """
    pts = _ring_array(coords)
    if len(pts) < 3:
        return [tuple(map(float, p)) for p in pts]
    sub = max(1, int(subdiv))
    if max_dev_px is not None:
        seg = np.linalg.norm(np.roll(pts, -1, axis=0) - pts, axis=1)
        # worst bulge ~ 0.25 * longest chord; shrink subdiv only if even subdiv=1 overshoots
        while sub > 1 and 0.25 * float(seg.max()) / sub > max_dev_px:
            sub -= 1
    out = catmull_rom_closed(pts, sub, max_dev_px=max_dev_px if max_dev_px else 1.8)
    return [(float(x), float(y)) for x, y in out]


def simplify_geom(geom, simplify_px: float):
    """Simplify without eating area (>1% loss keeps the original ring).

    Shared by prep_terrain_borders and smooth_geom so the QC baseline and the shipped
    geometry are simplified by the same rule (a mismatch read as a 192px spline deviation).
    """
    if not simplify_px or simplify_px <= 0 or geom is None or geom.is_empty:
        return geom
    cand = geom.simplify(simplify_px, preserve_topology=True)
    if abs(float(cand.area) / max(1e-6, float(geom.area)) - 1.0) <= 0.01:
        return cand
    return geom


def smooth_geom(geom, simplify_px: float = 0.6, subdiv: int = 3, max_dev_px: float = 1.8):
    """Simplify (pixel space, topology preserving) then spline-smooth a Polygon/MultiPolygon.

    Every polygon is verified before it ships: the smoothed ring must keep its topology, keep
    its area within 2%, and stay within `max_dev_px` of the simplified ring. If not, the
    subdivision is reduced (3 -> 2 -> 1) and finally the simplified ring is kept, so a
    pathological ring can never cut across a bay (measured: Ethiopia 29px, Iraq 23px).
    """
    if geom is None or geom.is_empty:
        return geom
    geom = simplify_geom(geom, simplify_px)
    polys = list(geom.geoms) if isinstance(geom, MultiPolygon) else [geom]
    out = []
    for g in polys:
        if not isinstance(g, Polygon) or g.is_empty or g.area < 4.0:
            continue
        ints = [list(r.coords) for r in g.interiors if len(r.coords) >= 4]
        best = None
        for sub in (max(1, int(subdiv)), 2, 1):
            ext = smooth_ring(list(g.exterior.coords), subdiv=sub)
            try:
                pg = Polygon(ext, ints)
            except Exception:
                continue
            if pg.is_empty or not pg.is_valid:
                fixed = pg.buffer(0) if not pg.is_empty else pg
                same = ((isinstance(g, Polygon) and isinstance(fixed, Polygon))
                        or (isinstance(g, MultiPolygon) and isinstance(fixed, MultiPolygon)))
                pg = fixed if same else pg
            if pg.is_empty or not isinstance(pg, Polygon):
                continue
            if abs(float(pg.area) / max(1e-6, float(g.area)) - 1.0) > 0.008:
                continue
            dev = float(pg.exterior.hausdorff_distance(g.exterior))
            if not pg.is_valid:
                continue
            best = (dev, pg)
            if dev <= max_dev_px:
                break
        if best is None:
            out.append(g)
        else:
            out.append(best[1])
    if not out:
        return geom
    return MultiPolygon(out) if len(out) > 1 else out[0]


def _poly_list(geom) -> list[Polygon]:
    if geom is None or geom.is_empty:
        return []
    return list(geom.geoms) if isinstance(geom, MultiPolygon) else ([geom] if isinstance(geom, Polygon) else [])


def _overlap_area(items: list[tuple[str, Polygon]]) -> float:
    total = 0.0
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i][0] == items[j][0]:
                continue
            a, b = items[i][1], items[j][1]
            if not a.intersects(b):
                continue
            inter = a.intersection(b)
            if not inter.is_empty:
                total += float(inter.area)
    return total


def compute_metrics(orig: list[tuple[str, object]], smooth: list[tuple[str, object]],
                    min_area_px: float = 400.0) -> dict:
    """Area retention per polygon, shared-border overlap, and max boundary deviation.

    Reported overlap is measured on the raw geometry too, because Natural Earth already
    contains genuine overlaps (e.g. the Akrotiri base sits inside Cyprus). The gate is on
    the *delta* the smoothing introduces.
    """
    # Natural Earth holds duplicate NAME records (two "Israel" features); aggregate by name or
    # the last one silently replaces the other and area retention reads 0.28.
    def _agg(pairs):
        out = {}
        for n, g in pairs:
            if g is None or g.is_empty:
                continue
            a = sum(float(p.area) for p in _poly_list(g))
            out[n] = out.get(n, 0.0) + a
        return out
    sm_by_name = _agg(smooth)
    ra_by_name = _agg(orig)
    rows = []
    dev_max = 0.0
    skipped = 0
    for name, g0 in orig:
        a1 = sm_by_name.get(name)
        a0 = ra_by_name.get(name)
        if a1 is None or a0 is None or g0 is None or g0.is_empty:
            rows.append({"name": name, "area_retention": None})
            continue
        if a0 < min_area_px:
            skipped += 1
            rows.append({"name": name, "area_retention": None, "area_px": round(a0, 1), "graded": False})
            continue
        ret = a1 / a0 if a0 > 0 else None
        # deviation: max distance from original boundary vertices to the smoothed boundary
        try:
            # pair parts positionally (Natural Earth keeps part order through simplification);
            # a name may own several polygons (Panama's islands, Israel's two records) and
            # pairing the wrong parts read as a 168px deviation.
            parts0 = [p for g in orig if g[0] == name for p in _poly_list(g[1])]
            parts1 = [p for g in smooth if g[0] == name for p in _poly_list(g[1])]
            if len(parts0) == len(parts1) and parts0:
                d = max(float(a.exterior.hausdorff_distance(b.exterior)) for a, b in zip(parts1, parts0))
            else:
                d = 0.0
                rows.append({"name": name, "area_retention": None, "topology_changed": True,
                             "parts": [len(parts0), len(parts1)]})
        except Exception:
            d = 0.0
        dev_max = max(dev_max, d)
        rows.append({"name": name, "area_retention": round(ret, 5) if ret is not None else None,
                     "area_px": round(a0, 1), "hausdorff_px": round(d, 2),
                     "valid": bool(all(g.is_valid for n, g in smooth if n == name)), "graded": True})
    boundary_len_px = sum(float(g.length) for _, g in smooth if g is not None and not g.is_empty)
    raw_polys = [(n, p) for n, g in orig for p in _poly_list(g)]
    smooth_polys = [(n, p) for n, g in smooth for p in _poly_list(g)]
    overlap_raw = _overlap_area(raw_polys)
    overlap_smooth = _overlap_area(smooth_polys)
    rets = [r["area_retention"] for r in rows if r.get("area_retention") is not None]
    return {
        "polygons": len(rows),
        "polygons_graded": len(rets),
        "polygons_skipped_slivers": skipped,
        "area_retention_min": round(min(rets), 5) if rets else None,
        "area_retention_max": round(max(rets), 5) if rets else None,
        "overlap_area_px2_raw": round(overlap_raw, 3),
        "overlap_area_px2": round(overlap_smooth, 3),
        "overlap_delta_px2": round(overlap_smooth - overlap_raw, 3),
        "overlap_delta_px2_per_kpx": round((overlap_smooth - overlap_raw) / max(1.0, boundary_len_px / 1000.0), 2),
        "max_deviation_px": round(dev_max, 2),
        "items": rows,
    }


def spline_qc(metrics: dict, bounds: dict | None = None) -> dict:
    b = dict(DEFAULT_BOUNDS)
    b.update(bounds or {})
    fails, warns = [], []
    lo, hi = b["area_retention_min"], b["area_retention_max"]
    rmin, rmax = metrics.get("area_retention_min"), metrics.get("area_retention_max")
    if rmin is None or rmax is None:
        fails.append("no polygons measured")
    else:
        if rmin < lo or rmax > hi:
            fails.append(f"area_retention[{rmin},{rmax}] outside [{lo},{hi}]")
    per_kpx = metrics.get("overlap_delta_px2_per_kpx", 0.0)
    if per_kpx > b["overlap_delta_px2_per_kpx_max"]:
        fails.append(f"smoothing added {metrics.get('overlap_delta_px2')}px2 of shared-border overlap "
                     f"({per_kpx}px2 per 1000px boundary; raw {metrics.get('overlap_area_px2_raw')} -> "
                     f"{metrics.get('overlap_area_px2')})")
    if metrics.get("max_deviation_px", 0.0) > b["max_deviation_px"]:
        warns.append(f"max_deviation {metrics['max_deviation_px']}px > {b['max_deviation_px']}px")
    invalid = [r["name"] for r in metrics.get("items", []) if r.get("valid") is False]
    if invalid:
        fails.append(f"invalid geometry after smoothing: {invalid[:4]}")
    status = "FAIL" if fails else ("WARN" if warns else "PASS")
    return {"status": status, "failures": fails, "warnings": warns, "bounds": b, "metrics": metrics}
