"""Interior label placement for the v2 map (LAYER contract: label/region).

The first pass placed every region label at a hand-typed lon/lat, so "Edinburgh"
and "London" sat out over the North Sea (13.41 s) and "Scotland"/"England" ran
into each other (10.34 s). This module answers the actual question — where does
this text go so that it is *inside its polygon*, clear of every other box, and
not spilling into the sea — with three rules:

  interior   candidates come from the polygon's pole of inaccessibility
             (shapely `polylabel`), then a clearance-ordered grid, so the first
             candidate that works is the deepest point that works
  collision  a candidate is rejected when its text box overlaps a box already
             placed this frame (labels, badges, captions, fleet of overlays)
  overflow   a box is accepted when >= FIT of it lies inside the polygon; a
             narrow region (Wales, Northern Ireland) gets a smaller face or,
             failing that, an outside placement with a leader line back to the
             interior point — never a silent spill

All of it is geometry on the same Natural Earth 10m rings the fills draw, so the
label follows the coast the viewer sees rather than a typed guess.
"""
from __future__ import annotations

import math
from functools import lru_cache

from shapely.geometry import MultiPolygon, Polygon, box as sbox
from shapely.ops import polylabel, unary_union

import gv2

FIT = 0.80          # share of the text box that must be inside the polygon
MERC_DEG = 8192 / 360.0


@lru_cache(maxsize=64)
def polygon(name):
    rings = gv2.region_rings(name)
    polys = []
    for r in rings:
        if len(r) < 4:
            continue
        p = Polygon(r)
        if not p.is_valid:
            p = p.buffer(0)
        if p.is_empty:
            continue
        polys.append(p)
    if not polys:
        return None
    g = unary_union(polys)
    if g.geom_type == "Polygon":
        return g
    # the label lives on the biggest landmass but the box test may use all
    parts = sorted([p for p in getattr(g, "geoms", []) if p.area > 0.004],
                   key=lambda p: -p.area)
    return MultiPolygon(parts) if len(parts) > 1 else parts[0]


@lru_cache(maxsize=64)
def main_mass(name):
    g = polygon(name)
    if g is None:
        return None
    if g.geom_type == "Polygon":
        return g
    return max(g.geoms, key=lambda p: p.area)


@lru_cache(maxsize=128)
def sites(name, n=44):
    """Candidate label anchors, best (deepest interior) first."""
    g = main_mass(name)
    if g is None or g.is_empty:
        return []
    try:
        best = polylabel(g, tolerance=max(1e-4, g.area ** 0.5 / 400))
    except Exception:                                             # noqa: BLE001
        best = g.representative_point()
    out = [(best.x, best.y)]
    minx, miny, maxx, maxy = g.bounds
    step = max((maxx - minx), (maxy - miny)) / 26.0
    cand = []
    y = miny
    while y <= maxy:
        x = minx
        while x <= maxx:
            pt = Polygon([(x, y), (x + 1e-6, y), (x + 1e-6, y + 1e-6)])
            if g.contains(pt):
                cand.append((g.exterior.distance(pt), x, y))
            x += step
        y += step
    cand.sort(reverse=True)
    for _, x, y in cand[:n]:
        out.append((x, y))
    return out


def box_geo(spr, cam):
    """Label box half-size in degrees for this camera.

    cam.k is mercator units per screen pixel and MERC_DEG is mercator units per
    degree of longitude, so pixels-per-degree is MERC_DEG / k. (The first version
    multiplied the two, making every label box ~20x too big: nothing fitted
    inside its polygon and every region label got a leader line.)
    """
    kx = max(1e-6, float(getattr(cam, "kx", None) or cam.k))
    ky = max(1e-6, float(getattr(cam, "ky", None) or cam.k))
    pad = int(getattr(spr, "_pad", 0) or 0)
    hw = (spr.width * 0.5 - pad) * kx / MERC_DEG
    hh = (spr.height * 0.5 - pad) * ky * max(0.08, math.cos(math.radians(cam.lat))) / MERC_DEG
    return hw, hh


def inside_share(name, lon, lat, hw, hh):
    g = polygon(name)
    if g is None:
        return 0.0
    b = sbox(lon - hw, lat - hh, lon + hw, lat + hh)
    try:
        return g.intersection(b).area / max(1e-9, b.area)
    except Exception:                                             # noqa: BLE001
        return 0.0


MERC_W = 8192.0


def unproject(cam, x, y):
    """Screen px -> (lon, lat) for the same mercator the camera projects with."""
    kx = float(getattr(cam, "kx", None) or cam.k)
    ky = float(getattr(cam, "ky", None) or cam.k)
    xx = cam.Xc + (x - 540) * kx
    yy = cam.Yc + (y - 960) * ky
    lon = xx / MERC_W * 360.0 - 180.0
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * yy / MERC_W))))
    return lon, lat


def share_box(name, b, cam):
    """Share of a screen box that falls inside region `name`."""
    lon0, lat1 = unproject(cam, b[0], b[1])
    lon1, lat0 = unproject(cam, b[2], b[3])
    return inside_share(name, (lon0 + lon1) / 2, (lat0 + lat1) / 2,
                        (lon1 - lon0) / 2, (lat1 - lat0) / 2)


def place(name, spr, cam, avoid):
    """Pick an anchor for `spr` inside region `name`, clear of `avoid` boxes.

    avoid: list of (x0, y0, x1, y1) screen boxes already claimed this frame.
    Returns (lon, lat, need_leader, fit) — need_leader is True only when the
    chosen box spills out of the polygon.
    """
    if spr is None:
        return None
    hw, hh = box_geo(spr, cam)
    best_out = None
    for lon, lat in sites(name):
        x, y = cam(lon, lat)
        bx = (x - spr.width / 2, y - spr.height / 2, x + spr.width / 2, y + spr.height / 2)
        if overlap(bx, avoid) > 0.02:
            continue
        # a label half off the frame ("nd" of Ireland at 60.0 s) is not placed
        if bx[0] < -0.06 * spr.width or bx[2] > 1080 + 0.06 * spr.width or \
                bx[1] < -0.06 * spr.height or bx[3] > 1920 + 0.06 * spr.height:
            continue
        share = inside_share(name, lon, lat, hw, hh)
        if share >= FIT:
            return lon, lat, False, share
        if best_out is None or share > best_out[3]:
            best_out = (lon, lat, True, share)
    if best_out is not None and best_out[3] >= 0.35:
        return best_out
    g = main_mass(name)
    if g is None:
        return None
    p = g.representative_point()
    return p.x, p.y, True, 0.0


def overlap(a, b_boxes):
    """Largest overlap share (against the smaller box) between box a and a list."""
    ax0, ay0, ax1, ay1 = a
    aa = max(1.0, (ax1 - ax0) * (ay1 - ay0))
    worst = 0.0
    for bx0, by0, bx1, by1 in b_boxes:
        ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
        iy = max(0.0, min(ay1, by1) - max(ay0, by0))
        if ix <= 0 or iy <= 0:
            continue
        inter = ix * iy
        bb = max(1.0, (bx1 - bx0) * (by1 - by0))
        worst = max(worst, inter / min(aa, bb))
    return worst
