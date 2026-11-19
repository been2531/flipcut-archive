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

# ---------------------------------------------------------------- land lock
# 2026-11-19 (france_brazil_border strip): a region name was planned once, at the
# middle of its window, and then moved by a *pixel* offset to dodge another
# device. `France` ended up 237 px left and 134 px down of its seat — out over
# the Atlantic — and every later camera move dragged that pixel offset further
# from the coast. These three constants are the rule the engine now holds for
# the whole life of a region name:
#
#   LOCK      at least this share of the text box is its own region, at *every*
#             sample of its window (not just the middle one),
#   MIN_SCALE no region name is set below this share of its authored size — a
#             country too small for that size keeps the size and overhangs its
#             own coast instead of shrinking to a smudge,
#   SEA_MAX   and whatever the case, no more than this share of the box may sit
#             on open water: a name is never let out to sea.
LOCK = 0.70
MIN_SCALE = 0.78
SEA_MAX = 0.30

# Names the atlas stores under another key (`France|Guyane française` is the
# Guyane ring of France, which is what the label must be held inside).
ALIAS = {
    "guyane francaise": "France|Guyane française",
    "guyane française": "France|Guyane française",
    "french guiana": "France|Guyane française",
    "amapa": "Brazil|Amapá",
    "amapá": "Brazil|Amapá",
    "french guiana (france)": "France|Guyane française",
}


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


def _sites_of(g, n=44):
    """Candidate anchors of one polygon, best (deepest interior) first."""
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


@lru_cache(maxsize=128)
def sites(name, n=44):
    """Candidate label anchors, best (deepest interior) first."""
    return _sites_of(main_mass(name), n)


_VISIBLE = {}


def frame_lonlat(cam):
    """(lon0, lat0, lon1, lat1) of the frame this camera draws."""
    lon0, lat1 = unproject(cam, 0, 0)
    lon1, lat0 = unproject(cam, 1080, 1920)
    return lon0, lat0, lon1, lat1


def visible_sites(name, cam, n=20):
    """Seats inside the part of a region the camera is *looking at*.

    2026-11-19 (france_brazil 67-70 s): the closing cut is a close-up of the
    Guiana shield and the only part of Brazil on the frame is Amapá. `Brazil`
    was seated at the country's pole of inaccessibility — central Brazil, eleven
    degrees west and two frames off the map — so the name vanished while the
    line said "It is with Brazil". The seat has to come from the visible part of
    the polygon, not from the middle of the whole country.
    """
    g = polygon(name)
    if g is None or g.is_empty:
        return []
    key = (name, round(float(cam.lon), 3), round(float(cam.lat), 3),
           round(float(cam.hd), 4))
    hit = _VISIBLE.get(key)
    if hit is not None:
        return hit
    lon0, lat0, lon1, lat1 = frame_lonlat(cam)
    try:
        clip = g.intersection(sbox(lon0 - 0.1, lat0 - 0.1, lon1 + 0.1, lat1 + 0.1))
    except Exception:                                             # noqa: BLE001
        clip = None
    parts = []
    if clip is not None and not clip.is_empty:
        parts = [p for p in getattr(clip, "geoms", [clip]) if p.geom_type == "Polygon"
                 and p.area > 1e-6]
    parts.sort(key=lambda p: -p.area)
    out = []
    for p in parts[:2]:
        out.extend(_sites_of(p, 8))
    # a seat that is not even on the frame is not a seat
    out = [(x, y) for x, y in out if lon0 <= x <= lon1 and lat0 <= y <= lat1]
    if len(_VISIBLE) > 512:
        _VISIBLE.clear()
    _VISIBLE[key] = out
    return out


def band_span(name, lat, cam, hh_deg, rows=5):
    """Widest span the region offers across every row a name will cover.

    A country name is set to the width of the country, not to the width of the
    frame: `FRANCE` was drawn 356 px wide over a France that was 380 px wide at
    the 1.2 s framing, so the open Cinzel tracking pushed the leading `F` out
    into the Bay of Biscay. This is the measurement that fixes it.

    For each row of the text block the polygon's own rings give a longitude
    interval; the *intersection* of those intervals is the stretch that is
    inside the country on every row (Brittany bulges west at 48 N, the Alps
    reach east at 45 N, and a word has to live in both). Returns
    `(width_px, centre_lon)` — the width the word may take, and the middle of
    that stretch, which is where it must be centred — or None when the region
    is not in the atlas.
    """
    g = main_mass(name)
    if g is None or g.is_empty:
        return None
    kx = max(1e-6, float(getattr(cam, "kx", None) or cam.k))
    px_per_deg = MERC_DEG / kx
    lo, hi = None, None
    for i in range(max(1, int(rows))):
        f = i / float(max(1, int(rows) - 1))
        la = float(lat) - hh_deg + 2.0 * hh_deg * f
        try:
            cut = g.intersection(sbox(-180.0, la - 0.015, 180.0, la + 0.015))
        except Exception:                                         # noqa: BLE001
            continue
        if cut.is_empty:
            return None
        lo = cut.bounds[0] if lo is None else max(lo, cut.bounds[0])
        hi = cut.bounds[2] if hi is None else min(hi, cut.bounds[2])
    if lo is None or hi is None or hi <= lo:
        return None
    return (hi - lo) * px_per_deg, 0.5 * (lo + hi)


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


# ------------------------------------------------------------ land-lock API
_ADMIN: dict | None = None


def admin_names() -> dict:
    """{lowercased Natural Earth admin-0 name: name} for text -> region lookup."""
    global _ADMIN
    if _ADMIN is not None:
        return _ADMIN
    out = {}
    try:
        import shapefile
        r = shapefile.Reader(gv2.NE_ADM0)
        fields = [f[0] for f in r.fields[1:]]
        if "ADMIN" in fields:
            for rec in r.iterRecords():
                nm = str(dict(zip(fields, rec)).get("ADMIN") or "").strip()
                if nm:
                    out[nm.lower()] = nm
    except Exception:                                             # noqa: BLE001
        pass
    _ADMIN = out
    return out


def resolve(text) -> str | None:
    """The atlas region a written name means, or None.

    A label may name a country without carrying `region` (the compiler's own
    context tags do). Those are held to the same land rule, so the name has to
    be resolved back to its polygon: exact country name first, then the alias
    table (overseas departments), then a case-insensitive match.
    """
    s = str(text or "").strip()
    if not s:
        return None
    if "|" in s:
        return s
    low = s.lower()
    if low in ALIAS:
        return ALIAS[low]
    names = admin_names()
    if low in names:
        return names[low]
    # `the United States` / `U.S.` style noise is not worth a fuzzy match: only
    # an exact (case-folded) admin name is a country here.
    return None


@lru_cache(maxsize=1)
def world_land():
    """Every land polygon on the atlas, in a spatial index — the sea test.

    A union of the whole 10m set costs several hundred MB (the box this runs on
    has 2 GB); an index of the simplified polygons answers the same question
    ("is this point on land?") in microseconds and stays small.
    """
    try:
        import shapefile
        from shapely.geometry import shape
        from shapely.strtree import STRtree
        r = shapefile.Reader(gv2.NE_ADM0)
        geoms = []
        for sh in r.iterShapes():
            g = shape(sh.__geo_interface__)
            if not g.is_valid:
                g = g.buffer(0)
            geoms.append(g.simplify(0.02, preserve_topology=True))
        return STRtree(geoms)
    except Exception:                                             # noqa: BLE001
        return None


def on_land(p, tree=None, cache=None):
    """True when the lon/lat point falls on any land polygon."""
    tree = world_land() if tree is None else tree
    if tree is None:
        return True
    from shapely.geometry import Point
    pt = Point(p)
    for i in tree.query(pt):
        g = tree.geometries[int(i)] if not hasattr(i, "contains") else i
        try:
            if g.contains(pt):
                return True
        except Exception:                                         # noqa: BLE001
            continue
    return False


def lonlat_box(b, cam):
    lon0, lat1 = unproject(cam, b[0], b[1])
    lon1, lat0 = unproject(cam, b[2], b[3])
    return lon0, lat0, lon1, lat1


_CAM_LAND = {}
_CAM_GRID = (24, 42)      # cells across the frame for the sea test


def cam_grid(cam):
    """Land/water grid for this camera (cached), so a box test is a mean().

    Every plan-time question about a name is "how much of this box is water?",
    asked for dozens of candidate seats at the same camera. The whole grid is one
    vectorised STRtree query (Shapely 2), so a camera costs ~2 ms and every box
    on that frame is answered with a slice.
    """
    key = (round(float(cam.lon), 3), round(float(cam.lat), 3), round(float(cam.hd), 4),
           round(float(getattr(cam, "kx", cam.k) or cam.k), 6))
    hit = _CAM_LAND.get(key)
    if hit is not None:
        return hit
    cols, rows = _CAM_GRID
    inx = __import__("numpy")
    tree = world_land()
    g = inx.ones((rows, cols), bool)
    if tree is not None:
        xs = (inx.arange(cols) + 0.5) * 1080.0 / cols
        ys = (inx.arange(rows) + 0.5) * 1920.0 / rows
        lon = inx.zeros((rows, cols))
        lat = inx.zeros((rows, cols))
        for j in range(rows):
            for i in range(cols):
                lo, la = unproject(cam, xs[i], ys[j])
                lon[j, i], lat[j, i] = lo, la
        import shapely as sh
        pts = sh.points(lon.ravel(), lat.ravel())
        try:
            ii, _jj = tree.query(pts, predicate="intersects")
            flat = inx.zeros(len(pts), bool)
            flat[inx.unique(ii)] = True
            g = flat.reshape(rows, cols)
        except Exception:                                         # noqa: BLE001
            pass
    if len(_CAM_LAND) > 512:
        _CAM_LAND.clear()
    _CAM_LAND[key] = g
    return g


def sea_share(b, cam, n=None, m=None) -> float:
    """Share of a screen box that sits on open water."""
    g = cam_grid(cam)
    rows, cols = g.shape
    x0, y0, x1, y1 = b
    i0 = max(0, int(math.floor(x0 / 1080.0 * cols)))
    i1 = min(cols - 1, int(math.floor(x1 / 1080.0 * cols)))
    j0 = max(0, int(math.floor(y0 / 1920.0 * rows)))
    j1 = min(rows - 1, int(math.floor(y1 / 1920.0 * rows)))
    if i1 < i0 or j1 < j0:
        return 0.0
    sub = g[j0:j1 + 1, i0:i1 + 1]
    return float(1.0 - sub.mean())


_LAND_CACHE = {}

_PREP = {}


def prep(name):
    """Prepared geometry for a region (point tests in microseconds)."""
    g = polygon(name)
    if g is None:
        return None
    hit = _PREP.get(name)
    if hit is None or hit[0] is not g:
        from shapely.prepared import prep as _p
        hit = (g, _p(g))
        if len(_PREP) > 64:
            _PREP.clear()
        _PREP[name] = hit
    return hit[1]


def own_share(name, b, cam, n=5, m=3) -> float:
    """Share of a screen box on its own region, sampled on a 5x3 grid.

    The exact version (`share_box` -> polygon.intersection) costs 1-5 ms on a
    country the size of Greenland, and the planner asks it for every candidate
    seat of every name; fifteen prepared point tests answer the same question to
    1/15 and made a plan seconds instead of minutes.
    """
    p = prep(name)
    if p is None:
        return 0.0
    from shapely.geometry import Point
    hit = 0
    for i in range(n):
        for j in range(m):
            x = b[0] + (b[2] - b[0]) * (i + 0.5) / n
            y = b[1] + (b[3] - b[1]) * (j + 0.5) / m
            lon, lat = unproject(cam, x, y)
            if p.contains(Point(lon, lat)):
                hit += 1
    return hit / float(n * m)


def land_state(name, b, cam) -> dict:
    """(own-share, centroid inside, sea share) of a box against a region."""
    g = polygon(name)
    share = own_share(name, b, cam)
    inside = False
    if g is not None:
        from shapely.geometry import Point
        cx, cy = (b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0
        lon, lat = unproject(cam, cx, cy)
        try:
            inside = bool(g.contains(Point(lon, lat)))
        except Exception:                                         # noqa: BLE001
            inside = False
    return {"share": share, "inside": inside, "sea": sea_share(b, cam),
            "inset": inset_share(name, b, cam)}


# ---------------------------------------------------------------- inset
# A name whose box touches the border is a name that has left its country: the
# 2026-11-19 strip read `French Guiana` across the Oyapock and `Germany` over
# the Rhine. LOCK accepts 30 % of the box outside the polygon, which is enough
# for the word to sit on the line, so the seat is also measured against the
# polygon *eroded* by a sixth of the box — text inside that ring is text inside
# the country. A country narrower than its own name has no such ring, and the
# small-state rule (bounded / overhang allowed) stays as it was.
INSET = 0.70
_ERODE = {}
_ERODE_BUCKETS = (0.004, 0.010, 0.025, 0.050, 0.100, 0.200, 0.400)


def _eroded(name, margin):
    key = (name, margin)
    hit = _ERODE.get(key)
    if hit is not None:
        return hit
    g = polygon(name)
    if g is None:
        return None
    try:
        e = g.buffer(-margin)
    except Exception:                                             # noqa: BLE001
        e = None
    if e is not None and e.is_empty:
        e = None
    if len(_ERODE) > 128:
        _ERODE.clear()
    _ERODE[key] = e
    return e


def inset_share(name, b, cam, n=5, m=3):
    """Share of a screen box that sits inside the region *and* off its border.

    None when the region is smaller than the label (no ring exists): the caller
    treats that as "not applicable", never as a pass by default.
    """
    lon0, lat1 = unproject(cam, b[0], b[1])
    lon1, lat0 = unproject(cam, b[2], b[3])
    hh = abs(lat1 - lat0) / 2.0
    hw = abs(lon1 - lon0) / 2.0
    margin = min(hw, hh) * 0.16
    if margin <= 0:
        return None
    bucket = min(_ERODE_BUCKETS, key=lambda v: abs(v - margin))
    e = _eroded(name, bucket)
    if e is None:
        return None
    from shapely.geometry import Point
    from shapely.prepared import prep as _p
    pe = _p(e)
    hit = 0
    for i in range(n):
        for j in range(m):
            x = b[0] + (b[2] - b[0]) * (i + 0.5) / n
            y = b[1] + (b[3] - b[1]) * (j + 0.5) / m
            lon, lat = unproject(cam, x, y)
            if pe.contains(Point(lon, lat)):
                hit += 1
    return hit / float(n * m)


def land_state_fast(name, b, cam) -> dict:
    """land_state memoised on the rounded box + camera (the planner asks a lot)."""
    key = (name, int(b[0]), int(b[1]), int(b[2]), int(b[3]),
           round(float(cam.lon), 3), round(float(cam.lat), 3), round(float(cam.hd), 4))
    hit = _LAND_CACHE.get(key)
    if hit is not None:
        return hit
    val = land_state(name, b, cam)
    if len(_LAND_CACHE) > 4096:
        _LAND_CACHE.clear()
    _LAND_CACHE[key] = val
    return val


def _clamp_box(b, spr, margin=26.0):
    """The frame clamp the layout applies, so the box judged is the box drawn."""
    x0, y0, x1, y1 = b
    dx = (margin - x0) if x0 < margin else ((1080 - margin) - x1 if x1 > 1080 - margin else 0.0)
    top = 26.0
    bot = float(getattr(gv2, "CAPTION_Y", 0.72 * 1920)) - 0.055 * 1920
    dy = (top - y0) if y0 < top else (bot - y1 if y1 > bot else 0.0)
    return (x0 + dx, y0 + dy, x1 + dx, y1 + dy)


def window_state(name, spr, cam_at, win, lon, lat, n=9) -> dict:
    """Worst-case land state of a name at a seat over its whole window.

    The box is clamped exactly as `comp.layout` will clamp it: a seat near the
    frame edge is dragged in by up to a few dozen pixels, and a name measured
    without that drag reads as on its country while it is drawn half over the
    sea.
    """
    worst = {"share": 1.0, "inside": True, "sea": 0.0, "inset": 1.0}
    for t in _times(win, n):
        ct = cam_at(t)
        x, y = ct(lon, lat)
        b = _clamp_box((x - spr.width / 2.0, y - spr.height / 2.0,
                        x + spr.width / 2.0, y + spr.height / 2.0), spr)
        st = land_state(name, b, ct)
        worst["share"] = min(worst["share"], st["share"])
        worst["inside"] = worst["inside"] and st["inside"]
        worst["sea"] = max(worst["sea"], st["sea"])
        if st.get("inset") is not None:
            worst["inset"] = min(worst["inset"], st["inset"])
    return worst


def _times(win, n):
    a, z = float(win[0]), float(win[1])
    if z <= a + 1e-6:
        return [a]
    return [a + (z - a) * i / (n - 1) for i in range(n)]


def window_ok(st) -> bool:
    return bool(st["inside"] and st["sea"] <= SEA_MAX and st["share"] >= LOCK
                and st.get("inset", 1.0) >= INSET)


def window_live(st) -> bool:
    """A name too big for its country may overhang land, never water."""
    return bool(st["inside"] and st["sea"] <= SEA_MAX)


def two_lines(text):
    """Split a name into a two-line block (only where a break reads as words)."""
    s = str(text or "").strip()
    words = s.split()
    if len(words) < 2:
        return None
    if len(words) == 2:
        return words[0] + "\n" + words[1]
    best = None
    for i in range(1, len(words)):
        w = max(len(" ".join(words[:i])), len(" ".join(words[i:])))
        if best is None or w < best[0]:
            best = (w, "\n".join((" ".join(words[:i]), " ".join(words[i:]))))
    return best[1]
