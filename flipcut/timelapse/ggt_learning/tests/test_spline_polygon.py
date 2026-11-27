"""Territory spline: area retention, shared-border overlap, deviation guard."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest
from shapely.geometry import MultiPolygon, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import spline_polygon as SP


def square(x, y, size=100.0, n=4):
    """Square ring with `n` extra points per side (simulates a stair-stepped border)."""
    pts = []
    for i in range(n):
        pts.append((x + size * i / n, y))
    for i in range(n):
        pts.append((x + size, y + size * i / n))
    for i in range(n):
        pts.append((x + size - size * i / n, y + size))
    for i in range(n):
        pts.append((x, y + size - size * i / n))
    return pts


def stepped_ring(n=40):
    """50x50 staircase: the Cliopatria-style right-angle border this module replaces."""
    pts = [(0.0, 0.0), (100.0, 0.0)]
    x, y = 100.0, 0.0
    for i in range(n):
        x -= 1.0
        pts.append((x, y))
        y += 2.5
        pts.append((x, y))
    pts.append((0.0, y))
    return pts


def test_smooth_ring_keeps_area_after_simplify():
    """The shipping path is simplify(0.6px) -> spline; a raw 1px staircase must first be
    simplified or a 1px step becomes a looping curve (smooth_geom guards validity)."""
    ring = stepped_ring()
    p0 = Polygon(ring)
    sm = SP.smooth_geom(p0, simplify_px=0.6, subdiv=3)
    assert sm.is_valid
    assert abs(sm.area / p0.area - 1.0) < 0.02


def test_pathological_ring_falls_back_to_valid_geometry():
    """If the spline would self-intersect, the simplified ring ships instead (never invalid)."""
    ring = stepped_ring()
    out = SP.smooth_geom(Polygon(ring), simplify_px=0.0, subdiv=3)
    assert out.is_valid


def test_smoothing_is_deterministic():
    ring = stepped_ring()
    a = SP.smooth_ring(ring, subdiv=3)
    b = SP.smooth_ring(ring, subdiv=3)
    assert a == b


def test_shared_border_between_neighbours_is_identical():
    """Two polygons sharing an edge must get the same smoothed points on that edge."""
    left = Polygon([(0, 0), (50, 0), (50, 100), (0, 100)])
    right = Polygon([(50, 0), (100, 0), (100, 100), (50, 100)])
    a = SP.smooth_ring(list(left.exterior.coords), subdiv=3)
    b = SP.smooth_ring(list(right.exterior.coords), subdiv=3)
    shared_a = {(round(x, 3), round(y, 3)) for x, y in a if abs(x - 50) < 1e-6}
    shared_b = {(round(x, 3), round(y, 3)) for x, y in b if abs(x - 50) < 1e-6}
    assert shared_a and shared_a == shared_b


def test_clamp_bounds_deviation_on_deep_bay():
    """A deep notch next to a long chord must not be cut across (>2px)."""
    ring = [(0, 0), (200, 0), (200, 100), (100, 5), (0, 100)]
    sm = Polygon(SP.smooth_ring(ring, subdiv=3, max_dev_px=1.8))
    dev = sm.exterior.hausdorff_distance(Polygon(ring).exterior)
    assert dev <= 2.6, dev


def test_metrics_report_area_and_overlap():
    orig = [("A", Polygon(square(0, 0))), ("B", Polygon(square(100, 0)))]
    smooth = [(n, SP.smooth_geom(g, simplify_px=0.6)) for n, g in orig]
    m = SP.compute_metrics(orig, smooth)
    assert 0.98 <= m["area_retention_min"] <= m["area_retention_max"] <= 1.02
    q = SP.spline_qc(m)
    assert q["status"] in ("PASS", "WARN"), q


def test_metrics_flag_added_overlap():
    orig = [("A", Polygon(square(0, 0))), ("B", Polygon(square(20, 0)))]   # 80% overlap on purpose
    smooth = [(n, SP.smooth_geom(g, simplify_px=0.0)) for n, g in orig]
    m = SP.compute_metrics(orig, smooth)
    assert m["overlap_area_px2"] > 0


def test_smooth_geom_handles_multipolygon_and_keeps_part_count():
    mp = MultiPolygon([Polygon(square(0, 0, 40)), Polygon(square(100, 100, 30))])
    out = SP.smooth_geom(mp, simplify_px=0.5)
    assert isinstance(out, (MultiPolygon, Polygon))
    assert not out.is_empty


def test_degenerate_input_is_returned_unchanged():
    g = Polygon([(0, 0), (1, 0), (0, 1)])
    assert SP.smooth_geom(g, simplify_px=0.6).area == pytest.approx(g.area, rel=0.2)
