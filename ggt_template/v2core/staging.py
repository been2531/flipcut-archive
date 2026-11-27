"""Battlefield staging shared by every v2 story.

The factory already knew how to ride a route, light stations in order, and
wipe a fill. v2 had the pieces as static overlays: a prop popped at a point,
a route was one mesh, a fill was full alpha on the frame it started, and the
same prop popped again after a cut. This module is the generic port.

  * `ride_pose`        flow.py ship-on-path (`point_along`, `_ship_on`)
  * `chevron_phase`    network.py travellers (a mark that moves along the line)
  * `stations_lit`     sequential light-up (a station wakes when the pen passes)
  * `fill_cover`       anim.FillWipe (ease-out, not a one-frame flood)
  * `count_value`      a numeral eases from its start to its end
  * `entrance_scale`   ICON_MOTION: pop on first entrance, hold when it persists
  * `snap_to_sea`      a maritime prop is moved off land before it is drawn
  * `paint_order`      line-work under props and type, so nothing hides a word
  * `separate_box`     a prop box that sits on type is nudged clear

Nothing here knows about an episode. `qc_v2` calls `checks()` on fixed
fixtures, so deleting the easing or the rider fails a gate on every story.
"""
from __future__ import annotations

import math

# Yaw bins the props3d bakes actually ship (0 / 45 / 90).
YAW_BINS = (0, 45, 90)


def ease_out(u):
    """Cubic ease-out on 0..1. Early samples stay well below the final value."""
    u = min(1.0, max(0.0, u))
    return 1.0 - (1.0 - u) ** 3


def _arc(pts):
    """[(cumulative, ax, ay, bx, by)] in a local metre-ish frame (lon scaled)."""
    if len(pts) < 2:
        return [], 0.0
    lat0 = float(pts[0][1])
    c = math.cos(math.radians(lat0))
    spans = []
    acc = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx = (float(x1) - float(x0)) * c
        dy = float(y1) - float(y0)
        L = math.hypot(dx, dy)
        spans.append((acc, float(x0), float(y0), float(x1), float(y1), dx, dy, L))
        acc += L
    return spans, acc


def point_along(pts, frac):
    """(lon, lat, heading_deg) at arc fraction 0..1. Heading is degrees east of north? 
    No: degrees clockwise from east, screen-style atan2(dy, dx) in the lon/lat frame
    (east = 0, south = 90). Matches flow.py's atan2(dy, dx)."""
    spans, total = _arc(pts)
    if not spans or total <= 1e-9:
        x, y = float(pts[0][0]), float(pts[0][1])
        return x, y, 0.0
    frac = min(1.0, max(0.0, frac))
    dist = frac * total
    for acc, x0, y0, x1, y1, dx, dy, L in spans:
        if acc + L + 1e-12 >= dist or acc + L >= total - 1e-9:
            u = 0.0 if L <= 1e-12 else min(1.0, (dist - acc) / L)
            lon = x0 + (x1 - x0) * u
            lat = y0 + (y1 - y0) * u
            heading = math.degrees(math.atan2(y1 - y0, x1 - x0))
            return lon, lat, heading
    x1, y1 = float(pts[-1][0]), float(pts[-1][1])
    return x1, y1, 0.0


def track_frac(t, a, spec):
    """0..1 along a track at absolute time t. `dur` is the ride; after it the
    rider holds at the end unless `loop` is set (a patrol, not a one-shot march)."""
    dur = max(0.05, float(spec.get("dur", 1.6)))
    u = (float(t) - float(a)) / dur
    if spec.get("loop"):
        u = u % 1.0
    else:
        u = min(1.0, max(0.0, u))
    if spec.get("ease", "out") == "linear":
        return u
    return ease_out(u)


def ride_pose(pts, t, a, spec=None):
    """(lon, lat, heading_deg) of a vehicle on `pts` at time t.

    `a` is the absolute second the ride starts (the overlay's on-screen start).
    """
    spec = spec or {}
    return point_along(pts, track_frac(t, a, spec))


def asset_yaw(heading_deg):
    """Nearest baked yaw. Side-on (east-west) uses 90, diagonal 45, else 0."""
    a = abs(heading_deg) % 180.0
    if a < 25 or a > 155:
        return 0
    if 25 <= a <= 65 or 115 <= a <= 155:
        return 45
    return 90


def project_frac(pts, geo):
    """Arc fraction of the point on `pts` closest to geo (lon, lat)."""
    spans, total = _arc(pts)
    if not spans or total <= 1e-9:
        return 0.0
    lat0 = float(pts[0][1])
    c = math.cos(math.radians(lat0))
    gx, gy = float(geo[0]), float(geo[1])
    best, best_d = 0.0, 1e18
    for acc, x0, y0, x1, y1, dx, dy, L in spans:
        if L <= 1e-12:
            u = 0.0
        else:
            vx, vy = (gx - x0) * c, gy - y0
            u = min(1.0, max(0.0, (vx * dx + vy * dy) / (L * L)))
        lon = x0 + (x1 - x0) * u
        lat = y0 + (y1 - y0) * u
        d = (lon - gx) ** 2 * c * c + (lat - gy) ** 2
        if d < best_d:
            best_d = d
            best = (acc + u * L) / total
    return best


def stations_lit(pts, stations, head_frac):
    """True once the drawn head has passed that station (sequential light-up)."""
    out = []
    for s in stations or []:
        geo = s.get("geo") or s.get("lonlat") or s
        if isinstance(geo, dict):
            geo = geo.get("geo")
        out.append(project_frac(pts, geo) <= float(head_frac) + 0.02)
    return out


def chevron_phase(t, speed=0.55, spacing=1.0):
    """0..spacing phase of a mark travelling along a line. Changes with t."""
    return (float(t) * float(speed)) % float(spacing)


def chevron_polylines(px_pts, t, spacing=86.0, speed=70.0, size=11.0):
    """3-point chevrons in screen pixels, marching along `px_pts`."""
    if len(px_pts) < 2:
        return []
    spans = []
    acc = 0.0
    for p, q in zip(px_pts, px_pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        spans.append((acc, p, q, L))
        acc += L
    if acc < 12:
        return []
    phase = (t * speed) % spacing
    marks = []
    pos = phase
    while pos < acc:
        for a0, p, q, L in spans:
            if L > 0 and a0 + L >= pos:
                u = (pos - a0) / L
                x = p[0] + (q[0] - p[0]) * u
                y = p[1] + (q[1] - p[1]) * u
                dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
                px, py = -dy, dx
                marks.append([
                    (x - size * dx + size * 0.55 * px, y - size * dy + size * 0.55 * py),
                    (x, y),
                    (x - size * dx - size * 0.55 * px, y - size * dy - size * 0.55 * py),
                ])
                break
        pos += spacing
    return marks


def front_ticks(px_pts, spacing=42.0, length=16.0):
    """Perpendicular ticks of a military front, in screen pixels."""
    if len(px_pts) < 2:
        return []
    spans = []
    acc = 0.0
    for p, q in zip(px_pts, px_pts[1:]):
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        spans.append((acc, p, q, L))
        acc += L
    if acc < 8:
        return []
    ticks = []
    pos = spacing * 0.5
    while pos < acc:
        for a0, p, q, L in spans:
            if L > 0 and a0 + L >= pos:
                u = (pos - a0) / L
                x = p[0] + (q[0] - p[0]) * u
                y = p[1] + (q[1] - p[1]) * u
                dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
                px, py = -dy * length, dx * length
                ticks.append([(x - px, y - py), (x + px, y + py)])
                break
        pos += spacing
    return ticks


def fill_cover(t, a, wipe):
    """Share of a region fill that has wiped in by time t. `wipe` is seconds.

    A zero wipe is an explicit pop (the author opted out). A positive wipe is
    the ease-out the eye needs: at 9% of the wipe the cover is still under 0.3.
    """
    wipe = float(wipe)
    if wipe <= 0:
        return 1.0
    return ease_out((float(t) - float(a)) / wipe)


def count_value(t, a, span, dur):
    """Eased numeral. `span` is [from, to]. Holds at `to` once `dur` has passed."""
    v0, v1 = float(span[0]), float(span[1])
    dur = max(0.05, float(dur))
    u = ease_out((float(t) - float(a)) / dur)
    return v0 + (v1 - v0) * u


def count_text(ov, t, a):
    """The string a counting number should show at time t. Years are not counted."""
    span = ov.get("count")
    if not span or len(span) != 2:
        return str(ov.get("text") or "")
    v = count_value(t, a, span, ov.get("dur", 0.8))
    end = float(span[1])
    if abs(end - round(end)) < 1e-6:
        return str(int(round(v)))
    return f"{v:.1f}"


def is_year(n):
    return 1000 <= float(n) <= 2099 and abs(float(n) - round(float(n))) < 1e-6


def parse_count(text):
    """A bare magnitude (`116`, `$30`) that should count up. A 4-digit year does not."""
    import re
    s = str(text or "").strip().replace(",", "")
    m = re.fullmatch(r"[$€£]?\s*(\d+(?:\.\d+)?)\s*[A-Za-z%]{0,8}", s)
    if not m:
        return None
    n = float(m.group(1))
    if is_year(n) and not any(c in s for c in "$€£%"):
        return None
    return n


def entrance_scale(t, a, mode="pop"):
    """(scale, bob_px). `hold` is already on screen: no second pop after a cut.
    `ride` settles once in 0.28 s and then stays at 1 while the vehicle moves.
    `pop` is the overshoot used the first time a prop enters."""
    dt = float(t) - float(a)
    mode = mode or "pop"
    if mode == "hold":
        return 1.0, 0.0
    if mode == "ride":
        u = min(1.0, max(0.0, dt / 0.28))
        return 0.86 + 0.14 * ease_out(u), 0.0
    # pop: overshoot that settles, then a small idle. Same shape as
    # premium_props.entrance, kept here so the gate does not need the sprite cache.
    u = min(1.0, max(0.0, dt / 0.40))
    bounce = 1 + 1.55 * (u - 1) ** 3 + 0.55 * (u - 1) ** 2
    sc = 0.70 + 0.30 * bounce
    bob = math.sin(max(0.0, dt - 0.4) * 2.0) * 2.5 * min(1.0, max(0.0, (dt - 0.4) / 0.5))
    return sc, bob


def snap_to_sea(lon, lat, heading=0.0, is_land=None, step=0.08, rings=10):
    """Move (lon, lat) onto water. A point already at sea is returned unchanged.

    Search order is deterministic: along the heading first (a ship heading
    toward a coast stops short of it), then the two beams, then a ring. `is_land`
    is injected in tests; the default reads the world plate's land mask.
    """
    is_land = is_land or world_is_land
    lon, lat = float(lon), float(lat)
    try:
        landed = bool(is_land(lon, lat))
    except Exception:                                             # noqa: BLE001
        return lon, lat
    if not landed:
        return lon, lat
    # heading is atan2(dlat, dlon): 0 = east
    dirs = [heading, heading + 180, heading + 90, heading - 90]
    for k in range(8):
        dirs.append(heading + k * 45)
    for ring in range(1, int(rings) + 1):
        dist = step * ring
        for deg in dirs:
            rad = math.radians(deg)
            x = lon + math.cos(rad) * dist / max(0.2, math.cos(math.radians(lat)))
            y = lat + math.sin(rad) * dist
            y = min(80.0, max(-80.0, y))
            try:
                if not is_land(x, y):
                    return x, y
            except Exception:                                     # noqa: BLE001
                return lon, lat
    return lon, lat


_WORLD_LAND = None


_LAKES = None


def _lake_rings():
    """Major-lake rings (Natural Earth 10m, simplified). Empty if the file is absent."""
    global _LAKES
    if _LAKES is None:
        from pathlib import Path
        p = Path(__file__).resolve().parents[1] / "data" / "lakes_major.json"
        try:
            import json
            _LAKES = json.loads(p.read_text()).get("rings") or []
        except Exception:                                         # noqa: BLE001
            _LAKES = []
    return _LAKES


def _in_ring(lon, lat, ring):
    inside = False
    j = len(ring) - 1
    x, y = float(lon), float(lat)
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


_LAKE_BOXES = None


def _lake_boxes():
    """Per-ring bounding box, so a point is only ray-cast against the rings it
    can possibly be inside. The Chile remake asks the mask ~10k times per beat
    and the rings are 176 polygons spread over five continents: without this
    every query walked all 5,898 vertices."""
    global _LAKE_BOXES
    rings = _lake_rings()
    if _LAKE_BOXES is None or len(_LAKE_BOXES) != len(rings):
        boxes = []
        for ring in rings:
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            boxes.append((min(xs), min(ys), max(xs), max(ys)))
        _LAKE_BOXES = boxes
    return _LAKE_BOXES


def in_lake(lon, lat):
    """True when the point sits in a major lake. Those polygons are water even
    though admin-0 paints them as land."""
    x, y = float(lon), float(lat)
    for ring, (x0, y0, x1, y1) in zip(_lake_rings(), _lake_boxes()):
        if x < x0 or x > x1 or y < y0 or y > y1:
            continue
        if _in_ring(x, y, ring):
            return True
    return False


def in_lake_many(lons, lats):
    """`in_lake` over arrays (the vectorised land mask of `stage.is_land_many`).

    Same even-odd rule and the same bbox prefilter as the scalar path, so both
    answer identically; only the loop order changes (ring outer, points inner).
    """
    import numpy as np
    xs = np.asarray(lons, dtype=float).ravel()
    ys = np.asarray(lats, dtype=float).ravel()
    out = np.zeros(xs.shape, dtype=bool)
    if not len(xs):
        return out
    for ring, (x0, y0, x1, y1) in zip(_lake_rings(), _lake_boxes()):
        sel = (xs >= x0) & (xs <= x1) & (ys >= y0) & (ys <= y1) & ~out
        k = int(sel.sum())
        if not k:
            continue
        px, py = xs[sel], ys[sel]
        inside = np.zeros(k, dtype=bool)
        j = len(ring) - 1
        for i in range(len(ring)):
            xi, yi = ring[i]
            xj, yj = ring[j]
            if yi != yj:
                cross = (yi > py) != (yj > py)
                inside ^= cross & (px < (xj - xi) * (py - yi) / (yj - yi) + xi)
            j = i
        out[sel] |= inside
    return out


def world_is_land(lon, lat):
    """True when the world plate's land mask says this lon/lat is land.

    Major lakes are forced to water first: the admin-0 mask fills the Great
    Lakes, and a ship snapped off that mask was walked out of Erie.
    """
    if in_lake(lon, lat):
        return False
    global _WORLD_LAND
    if _WORLD_LAND is None:
        import numpy as np
        import plate
        spec = next(p for p in plate.plates() if p.get("name") == "world_z4")
        mask = plate._mask(spec)
        _WORLD_LAND = (spec, np.asarray(mask))
    spec, arr = _WORLD_LAND
    import plate
    x = (float(lon) + 180.0) / 360.0 * spec["wp"] - spec["ox"]
    y = plate._f(float(lat)) * spec["wp"] - spec["oy"]
    xi, yi = int(round(x)), int(round(y))
    h, w = arr.shape[:2]
    if xi < 0 or yi < 0 or xi >= w or yi >= h:
        return False
    return int(arr[yi, xi]) > 110


def paint_order(kinds):
    """Draw list: routes first, then crowds, then tokens and type, then a game UI.

    collect() sorts high priority first, and that put a route (priority 18)
    on top of a label (34). Line-work is the subject under the words, so the
    painter's order is fixed here rather than by that number. A game_ui frame
    is a window over the map, so it paints last and leaves the centre clear.
    """
    under = {"route", "measure"}
    early = {"eyes", "crowd"}
    late = {"game_ui"}
    return ([k for k in kinds if k in under]
            + [k for k in kinds if k in early]
            + [k for k in kinds if k not in under and k not in early and k not in late]
            + [k for k in kinds if k in late])


def _cam_k(lat, hd):
    """Mercator pixels per screen pixel. Matches modules.core.Cam at merc 8192."""
    return float(hd) * (8192.0 / 360.0) / max(0.08, math.cos(math.radians(lat))) / 1920.0


def _merc_lat(y, wp=8192.0):
    return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / wp))))


def view_lonlat_grid(lon, lat, hd, xs=1.0, gw=36, gh=64):
    """Lon/lat at the centre of each cell of a gw×gh view of this camera."""
    k = _cam_k(lat, hd)
    kx = k * float(xs)
    Xc = (float(lon) + 180.0) / 360.0 * 8192.0
    r = math.radians(max(-85.0, min(85.0, float(lat))))
    Yc = (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 8192.0
    xs_ = [0.5 + 1080.0 * (i + 0.5) / gw for i in range(gw)]
    ys_ = [0.5 + 1920.0 * (i + 0.5) / gh for i in range(gh)]
    lons = [(Xc + (x - 540.0) * kx) / 8192.0 * 360.0 - 180.0 for x in xs_]
    lats = [_merc_lat(Yc + (y - 960.0) * k) for y in ys_]
    return lons, lats


def land_bbox(lon, lat, hd, xs=1.0, is_land=None):
    """(west, south, east, north) of the land actually inside this view.

    The camera rectangle is not the subject: a frame of open ocean has no land
    bbox. Returns None when fewer than a handful of samples hit land.
    """
    is_land = is_land or world_is_land
    lons, lats = view_lonlat_grid(lon, lat, hd, xs)
    hits = []
    for la in lats:
        for lo in lons:
            try:
                if is_land(lo, la):
                    hits.append((lo, la))
            except Exception:                                     # noqa: BLE001
                continue
    if len(hits) < 6:
        return None
    return (min(p[0] for p in hits), min(p[1] for p in hits),
            max(p[0] for p in hits), max(p[1] for p in hits))


def bbox_iou(a, b):
    """IoU of two (west, south, east, north) boxes, longitude scaled by cos(lat)."""
    if not a or not b:
        return 0.0
    mid = (a[1] + a[3] + b[1] + b[3]) / 4.0
    c = math.cos(math.radians(mid))

    def xy(box):
        return box[0] * c, box[1], box[2] * c, box[3]

    ax0, ay0, ax1, ay1 = xy(a)
    bx0, by0, bx1, by1 = xy(b)
    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
    inter = ix * iy
    aa = max(1e-9, (ax1 - ax0) * (ay1 - ay0))
    bb = max(1e-9, (bx1 - bx0) * (by1 - by0))
    return inter / (aa + bb - inter)


def _overlap(a, boxes):
    ax0, ay0, ax1, ay1 = a
    aa = max(1.0, (ax1 - ax0) * (ay1 - ay0))
    worst = 0.0
    for bx0, by0, bx1, by1 in boxes:
        ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
        iy = max(0.0, min(ay1, by1) - max(ay0, by0))
        if ix <= 0 or iy <= 0:
            continue
        inter = ix * iy
        bb = max(1.0, (bx1 - bx0) * (by1 - by0))
        worst = max(worst, inter / min(aa, bb))
    return worst


def separate_box(box, blockers, limit=0.12):
    """(dx, dy) that brings `box` under `limit` overlap with `blockers`.

    Steps are fractions of the box. (0, 0) when it is already clear. The nudge
    is bounded (about two box-widths) so a battle marker is not walked off
    its field just to clear a caption.
    """
    if _overlap(box, blockers) <= limit:
        return 0.0, 0.0
    w = max(8.0, box[2] - box[0])
    h = max(8.0, box[3] - box[1])
    best = None
    steps = [(0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1), (-1, 1), (1, 1),
             (0, -1.8), (0, 1.8), (-1.8, 0), (1.8, 0), (0, -2.4), (2.2, -1.2)]
    for sx, sy in steps:
        dx, dy = sx * w * 0.7, sy * h * 0.7
        moved = (box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy)
        ov = _overlap(moved, blockers)
        if best is None or ov < best[0]:
            best = (ov, dx, dy)
        if ov <= limit:
            return dx, dy
    return (best[1], best[2]) if best else (0.0, 0.0)


def checks():
    """Fixed fixtures. Each key is empty when that capability still behaves.

    qc_v2 turns a non-empty list into a failing gate. The fixtures do not read
    the episode, so a regression fails on darien_gap the same way it fails here.
    """
    out = {}

    p0 = ride_pose([(0, 50), (2, 50), (2, 52)], 0.05, 0.0, {"dur": 2.0})
    p1 = ride_pose([(0, 50), (2, 50), (2, 52)], 1.7, 0.0, {"dur": 2.0})
    ride_bad = []
    if abs(p1[0] - p0[0]) + abs(p1[1] - p0[1]) < 0.5:
        ride_bad.append("rider did not move along the path")
    if abs(p1[2] - p0[2]) < 15:
        ride_bad.append("heading did not follow the corner")
    if asset_yaw(0) != 0 or asset_yaw(90) != 90:
        ride_bad.append("yaw bin did not match heading")
    out["path_ride"] = ride_bad

    early = fill_cover(0.05, 0.0, 0.55)
    late = fill_cover(0.55, 0.0, 0.55)
    fill_bad = []
    if early >= 0.35:
        fill_bad.append(f"fill cover at 0.05s is {early:.2f}, a pop")
    if late < 0.98:
        fill_bad.append(f"fill cover at the end of the wipe is {late:.2f}")
    if fill_cover(0.0, 0.0, 0) != 1.0:
        fill_bad.append("wipe 0 must stay an explicit pop")
    out["fill_ease"] = fill_bad

    mid = count_value(0.2, 0.0, [0, 100], 0.8)
    count_bad = []
    if not 8 < mid < 60:
        count_bad.append(f"count at 0.2s is {mid:.1f}, not eased")
    if abs(count_value(1.2, 0.0, [0, 100], 0.8) - 100) > 0.01:
        count_bad.append("count did not finish on the target")
    if parse_count("1415") is not None:
        count_bad.append("a year was treated as a counter")
    if parse_count("116") != 116:
        count_bad.append("a magnitude was not parsed")
    out["count_ease"] = count_bad

    def land(lon, lat):
        return lon < 1.0

    sea_bad = []
    sx, sy = snap_to_sea(0.2, 50.0, heading=0, is_land=land, step=0.15, rings=8)
    if land(sx, sy):
        sea_bad.append("inland point was not moved to water")
    if snap_to_sea(2.0, 50.0, is_land=land) != (2.0, 50.0):
        sea_bad.append("a point already at sea was moved")
    if not _lake_rings():
        sea_bad.append("major lake rings did not load")
    elif world_is_land(-81.2, 42.2):
        sea_bad.append("Lake Erie still counts as land")
    elif not world_is_land(2.35, 48.86):
        sea_bad.append("Paris was treated as water")
    out["sea_clear"] = sea_bad

    hold_sc, _ = entrance_scale(0.05, 0.0, "hold")
    pop_sc, _ = entrance_scale(0.05, 0.0, "pop")
    persist_bad = []
    if abs(hold_sc - 1.0) > 1e-6:
        persist_bad.append("a persisted prop re-scaled on the next beat")
    if pop_sc >= 0.95:
        persist_bad.append("a first entrance did not scale in")
    out["prop_persist"] = persist_bad

    pts = [(0, 0), (10, 0), (10, 10)]
    lit = stations_lit(pts, [{"geo": [10, 0]}, {"geo": [10, 10]}], 0.55)
    front_bad = []
    if lit != [True, False]:
        front_bad.append(f"stations lit out of order: {lit}")
    if chevron_phase(0.0) == chevron_phase(0.5):
        front_bad.append("flow phase does not move")
    ticks = front_ticks([(0, 0), (200, 0), (200, 80)], spacing=40, length=12)
    if len(ticks) < 3:
        front_bad.append("front produced no ticks")
    out["front_flow"] = front_bad

    order = paint_order(["label", "route", "prop", "wordmark", "measure", "game_ui"])
    layer_bad = []
    if not (order.index("route") < order.index("label") < order.index("prop")
            or (order.index("route") < order.index("label") and order.index("route") < order.index("prop"))):
        layer_bad.append(f"line-work is not under type and props: {order}")
    if order.index("game_ui") < order.index("prop"):
        layer_bad.append("game ui paints under the map tokens")
    if order.index("measure") > order.index("wordmark"):
        layer_bad.append("measure draws over a wordmark")
    dx, dy = separate_box((0, 0, 40, 40), [(10, 10, 50, 50)])
    moved = (dx, dy, 40 + dx, 40 + dy)
    if _overlap(moved, [(10, 10, 50, 50)]) > 0.12:
        layer_bad.append("prop was left on top of type")
    if separate_box((0, 0, 10, 10), [(100, 100, 120, 120)]) != (0.0, 0.0):
        layer_bad.append("a clear prop was nudged")
    out["stage_layer"] = layer_bad
    wide = (-8.0, 42.0, 10.0, 59.0)
    tight = (-5.0, 50.0, 1.0, 56.0)
    framing_bad = []
    if bbox_iou(wide, wide) < 0.99:
        framing_bad.append("identical land boxes do not overlap")
    if bbox_iou(wide, tight) > 0.5:
        framing_bad.append("an England-only box passed as both kingdoms")
    out["framing"] = framing_bad
    return out
