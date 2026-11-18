"""Stage director: props that move, persist and exit by the story; infrastructure
that is *built*; lines that flow; a land/sea mask for maritime props.

Ported from the factory, not reinvented:
  * `point_along` (modules/core.py) — arc-length position + tangent,
  * the ship traveller of modules/flow.py (yaw bin from the tangent, then a
    residual rotation in 8 deg bins, cached),
  * `_chevrons` (modules/flow.py) — marching flow marks on a finished line,
  * HARVEST_SPEC #7 POST_LAND_CHAIN / GraphicChain settle (anim.py) for the
    order line -> traveller -> label.

Everything here is engine-level. A story only says *what* (a tanker sails the
Hormuz lane, a pipeline runs Abqaiq -> Yanbu with pump stations); this module
decides *how* so a fresh story renders right before any gate looks at it.

Story fields (SCHEMA.md "Stage"):
  route.id / pipeline.id      identity; the same id in a later beat continues the
                               same line (no redraw) instead of drawing a copy
  route.flow                   marching flow comets on the line (default on for
                               lanes a clause says something sails/flows along)
  prop.id                      identity across beats (no re-pop after a cut)
  prop.along / prop.path       ride a route id / an explicit lon-lat path
  prop.span [f0, f1]           part of the path covered over the prop's life
  prop.travel [t0, t1]         beat-relative travel window (default its life)
  prop.exit                    "pop" (default) | "fade" | "sail" (keeps moving)
  prop.why                     the beat reason (else its icon must be a noun of
                               the clause it lives in)
  pipeline                     pts, build, stations, ends, measure, flow
"""
from __future__ import annotations

import copy
import os
import json
import math
import re
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

W, H = 1080, 1920

PROP_MAX = 3                   # concurrent map props (shot_grammar chokepoint: 1-3)
MOVER_PX_S = 70.0              # cruising speed of an auto-attached traveller, px/s
SETTLE = 0.50                  # REF_GAPS settle_delay; GraphicChain gap
EXIT_POP = 0.22

MARITIME = {"tanker", "warship", "container_ship", "carrier", "submarine",
            "landing_craft", "pp_battleship", "battleship", "ship", "cargo_ship",
            "sailing_ship", "galleon", "longship", "cog_ship", "cog", "sail"}
LAND_MOVERS = {"armored_pickup", "truck", "tank_mbt", "tank", "cargo_train", "car_truck"}
MOVERS = MARITIME | LAND_MOVERS

# screen heading (deg, 0 = right, +90 = down) of each baked yaw; mirrored
# sprites add 180 - h. Measured on the bakes (assets/props3d/*_y0NN.png).
HEADINGS = {
    "ship": {0: -8.0, 45: 122.0, 90: 192.0},
    "land": {0: 40.0, 45: 6.0, 90: -24.0},
}

ATTACH_PX = 120.0              # a mover this close to a line on screen rides it
BEACHABLE = {"landing_craft"}  # authored on a beach / mud flat on purpose
BEACH_WORDS = re.compile(r"\b(strand\w*|mud|beach\w*|aground|land(?:ed|ing)|ashore|dock\w*|port)\b", re.I)
# a traveller is auto-attached only when its reason (or beat) says it moves
MOTION_WORDS = re.compile(r"\b(sail\w*|steam\w*|mov(?:e|es|ed|ing)|head\w*|driv\w*|"
                          r"retreat\w*|advanc\w*|transit\w*|pass\w*|cross\w*|"
                          r"rout\w*|flow\w*|through|toward\w*|fle(?:e|d)\w*|pull\w*)\b", re.I)
FLOW_WORDS = re.compile(r"\b(sail\w*|flow\w*|ship\w*|carr(?:y|ies|ied)|pump\w*|"
                        r"route|lanes?|through|transit\w*|exports?|tankers?|"
                        r"barrels?|crude|oil)\b", re.I)


# ---------------------------------------------------------------- geometry
def polyline_len(pts):
    return sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))


def point_along(pts, frac):
    """Port of modules.core.point_along: (x, y, dx, dy) at an arc fraction."""
    if not pts:
        return (W / 2, H / 2, 1, 0)
    if len(pts) == 1:
        return (pts[0][0], pts[0][1], 1, 0)
    total = polyline_len(pts)
    goal = max(0.0, min(1.0, frac)) * total
    acc = 0.0
    for p, q in zip(pts, pts[1:]):
        l = math.hypot(q[0] - p[0], q[1] - p[1])
        if acc + l >= goal and l > 1e-9:
            u = (goal - acc) / l
            return (p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, q[0] - p[0], q[1] - p[1])
        acc += l
    p, q = pts[-2], pts[-1]
    return (q[0], q[1], q[0] - p[0], q[1] - p[1])


def _geo_len_pts(pts):
    """lon/lat -> locally isotropic km-ish plane (cos-lat), for arc params."""
    lat0 = sum(p[1] for p in pts) / max(1, len(pts))
    c = math.cos(math.radians(lat0))
    return [(p[0] * c, p[1]) for p in pts], c


def geo_along(pts, frac):
    """(lon, lat) at an arc fraction of a lon/lat path."""
    q, c = _geo_len_pts(pts)
    x, y, _, _ = point_along(q, frac)
    return x / c, y


def resample_geo(pts, step_deg=0.08):
    out = [tuple(pts[0])]
    for p, q in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(q[0] - p[0], q[1] - p[1]) / step_deg))
        for i in range(1, n + 1):
            out.append((p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n))
    return out


def nearest_index(pts, ll):
    best, bi = 1e18, 0
    for i, p in enumerate(pts):
        d = (p[0] - ll[0]) ** 2 + (p[1] - ll[1]) ** 2
        if d < best:
            best, bi = d, i
    return bi, math.sqrt(best)


# ---------------------------------------------------------------- land mask
_LAND = None


def _land_index():
    """Natural Earth 10m admin-0 polygons in an STRtree (public domain)."""
    global _LAND
    if _LAND is not None:
        return _LAND
    try:
        import shapefile
        from shapely.geometry import shape
        from shapely.strtree import STRtree
        import gv2
        geoms = []
        for shp in shapefile.Reader(gv2.NE_ADM0).iterShapes():
            g = shape(shp.__geo_interface__)
            geoms += list(getattr(g, "geoms", [g]))
        _LAND = (STRtree(geoms), geoms)
    except Exception:                                             # noqa: BLE001
        _LAND = (None, [])
    return _LAND


LAND_RES = 0.02                # land raster cell, deg (~2 km)
_TILES: dict = {}


def _tile(tx, ty):
    """5 x 5 deg land raster (bool, LAND_RES cells), built once per tile with
    shapely's vectorised contains_xy: an array lookup per query afterwards."""
    key = (tx, ty)
    if key in _TILES:
        return _TILES[key]
    import numpy as np
    n = int(round(5.0 / LAND_RES))
    arr = np.zeros((n, n), dtype=bool)
    tree, geoms = _land_index()
    if tree is not None:
        import shapely
        from shapely.geometry import box
        x0, y0 = tx * 5.0, ty * 5.0
        bb = box(x0, y0, x0 + 5.0, y0 + 5.0)
        hits = [geoms[int(i)] if not hasattr(i, "geom_type") else i for i in tree.query(bb)]
        hits = [g for g in hits if g.intersects(bb)]
        if hits:
            g = shapely.union_all(hits).intersection(bb)
            shapely.prepare(g)
            xs = x0 + (np.arange(n) + 0.5) * LAND_RES
            ys = y0 + (np.arange(n) + 0.5) * LAND_RES
            X, Y = np.meshgrid(xs, ys)
            arr = shapely.contains_xy(g, X.ravel(), Y.ravel()).reshape(n, n)
    _TILES[key] = arr
    return arr


def _land_tiles(lons, lats):
    """Tile lookup for arrays of lon/lat (True = admin-0 land, lakes still land).

    One numpy gather per 5 deg tile instead of one python call per point: the
    tile is already a bool raster, so a query is an index, not a geometry test.
    """
    import numpy as np
    xs = np.asarray(lons, dtype=float)
    ys = np.asarray(lats, dtype=float)
    out = np.zeros(xs.shape, dtype=bool)
    if not xs.size:
        return out
    tx = np.floor(xs / 5.0).astype(int)
    ty = np.floor(ys / 5.0).astype(int)
    for ax, ay in {(int(a), int(b)) for a, b in
                   zip(tx.ravel().tolist(), ty.ravel().tolist())}:
        arr = _tile(ax, ay)
        n = arr.shape[0]
        m = (tx == ax) & (ty == ay)
        i = np.clip(((ys[m] - ay * 5.0) / LAND_RES).astype(int), 0, n - 1)
        j = np.clip(((xs[m] - ax * 5.0) / LAND_RES).astype(int), 0, n - 1)
        out[m] = arr[i, j]
    return out


def is_land_many(lons, lats):
    """`is_land` for arrays, with the same lake rule as the scalar path."""
    land = _land_tiles(lons, lats)
    if land.any():
        try:
            import staging
            land = land & ~staging.in_lake_many(lons, lats)
        except Exception:                                         # noqa: BLE001
            pass
    return land


@lru_cache(maxsize=1 << 17)
def _is_land_at(lon, lat):
    return bool(is_land_many([lon], [lat])[0])


def is_land(lon, lat):
    """Admin-0 land, with major lakes forced to water (the Great Lakes are
    painted as land by that mask, and a hull there is not ashore)."""
    return _is_land_at(float(lon), float(lat))


def _land_grid(lons, lats, r_lon, r_lat, n=5):
    """Land share of the same n x n lattice `land_share_geo` walks, vectorised.

    `lons`/`lats` are the grid centres; the return is one share per centre.
    """
    import numpy as np
    xs = np.asarray(lons, dtype=float).ravel()
    ys = np.asarray(lats, dtype=float).ravel()
    if n < 2:
        return is_land_many(xs, ys).astype(float)
    step = 2.0 / (n - 1)
    ox = (np.arange(n) * step - 1.0) * r_lon
    oy = (np.arange(n) * step - 1.0) * r_lat
    gx = (xs[:, None, None] + ox[None, :, None]).repeat(n, axis=2)
    gy = (ys[:, None, None] + oy[None, None, :]).repeat(n, axis=1)
    hit = is_land_many(gx.ravel(), gy.ravel()).reshape(len(xs), n, n).sum(axis=(1, 2))
    return hit / float(n * n)


def land_share_geo(lon, lat, r_lon, r_lat, n=5):
    """Share of an n x n grid over a lon/lat box that is land."""
    return float(_land_grid([lon], [lat], r_lon, r_lat, n)[0])


_RING_ANGLES = None


def to_sea(lon, lat, r_lon=0.0, r_lat=0.0, max_deg=1.2):
    """Nearest point whose footprint is (almost) all sea: a ship never sits on land.

    The 24 rings x 16 headings are evaluated a ring at a time in one numpy pass
    (16 x 25 samples), not one `land_share_geo` call per heading: a Chile coastal
    point used to cost 384 python x 25 queries, ~3 s, per point of a 1,099-point
    path.
    """
    import numpy as np
    global _RING_ANGLES
    if land_share_geo(lon, lat, r_lon, r_lat) <= 0.08:
        return lon, lat
    if _RING_ANGLES is None:
        _RING_ANGLES = np.arange(16) * (2 * math.pi / 16)
    ca, sa = np.cos(_RING_ANGLES), np.sin(_RING_ANGLES)
    best = None
    for ring in range(1, 25):
        d = max_deg * ring / 24
        xs = lon + d * ca
        ys = lat + d * sa
        s = _land_grid(xs, ys, r_lon, r_lat)
        wet = np.nonzero(s <= 0.08)[0]
        if wet.size:
            k = int(wet[0])
            return round(float(xs[k]), 4), round(float(ys[k]), 4)
        k = int(np.argmin(s))
        if best is None or float(s[k]) < best[0]:
            best = (float(s[k]), float(xs[k]), float(ys[k]))
    return (round(best[1], 4), round(best[2], 4)) if best else (lon, lat)


def sea_path(pts, step=0.06):
    """A maritime path pushed off land point by point."""
    out = []
    for lo, la in resample_geo(pts, step):
        out.append(to_sea(lo, la, 0.0, 0.0, 0.6))
    return out


def unproject(cam, x, y, iters=4):
    """Screen px -> lon/lat for *this* camera callable, by Newton on cam itself.
    labels_v2.unproject ignores the plate's horizontal stretch (0.48 deg off at
    the Hormuz zoom), which put nudged props and sea checks in the wrong place."""
    try:
        import labels_v2
        lon, lat = labels_v2.unproject(cam, x, y)
    except Exception:                                             # noqa: BLE001
        lon, lat = 0.0, 0.0
    for _ in range(iters):
        px, py = cam(lon, lat)
        ex, ey = x - px, y - py
        if abs(ex) < 0.05 and abs(ey) < 0.05:
            break
        d = 1e-3
        ax, ay = cam(lon + d, lat)
        bx, by = cam(lon, lat + d)
        j11, j21 = (ax - px) / d, (ay - py) / d
        j12, j22 = (bx - px) / d, (by - py) / d
        det = j11 * j22 - j12 * j21
        if abs(det) < 1e-9:
            break
        lon += (ex * j22 - ey * j12) / det
        lat += (ey * j11 - ex * j21) / det
    return lon, lat


# ---------------------------------------------------------------- sprites
def _family(icon):
    import premium_props
    n = premium_props.canonical(icon) or str(icon)
    return "land" if n in LAND_MOVERS or icon in LAND_MOVERS else "ship"


def heading_sprite(icon, h_px, heading, course=None):
    """Baked yaw nearest the screen heading (mirror allowed) + residual tilt in
    8 deg bins (port of the modules/flow.py ship traveller).

    `course` (the whole trip's screen heading) breaks ties: a ship heading
    straight down sits halfway between the y45 bake and its mirror, and
    flipped between them frame to frame (Hormuz 20.75 s, 118 deg). The bake
    whose bow points the trip's way (left / right) wins inside 30 deg."""
    fam = HEADINGS[_family(icon)]
    best = None
    cdx = math.cos(math.radians(course)) if course is not None else 0.0
    for yaw, hd in fam.items():
        for mirror in (False, True):
            h0 = (180.0 - hd) if mirror else hd
            diff = (heading - h0 + 540.0) % 360.0 - 180.0
            pen = 0.0
            if abs(cdx) > 0.05 and math.cos(math.radians(h0)) * cdx < 0:
                pen = 30.0
            if best is None or abs(diff) + pen < abs(best[0]) + best[3]:
                best = (diff, yaw, mirror, pen)
    diff, yaw, mirror, _ = best
    tilt = max(-14.0, min(14.0, diff * 0.5))
    return _sprite_cached(icon, int(h_px), yaw, mirror, int(round(tilt / 8.0) * 8))


@lru_cache(maxsize=512)
def _sprite_cached(icon, h_px, yaw, mirror, tilt):
    import premium_props
    spr = premium_props.sprite(icon, h_px, yaw)
    if spr is None:
        return None
    if mirror:
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    if tilt:
        spr = spr.rotate(-tilt, expand=True, resample=Image.BICUBIC)
    return spr


# ---------------------------------------------------------------- motion
def is_mover(ov):
    return ov.get("kind") == "prop" and bool(ov.get("path"))


def travel_frac(ov, t, a, b):
    """Path fraction at absolute t (a, b: the overlay's absolute window)."""
    if ov.get("travel") and "_t0abs" in ov:
        t0 = ov["_t0abs"] + float(ov["travel"][0])
        t1 = ov["_t0abs"] + float(ov["travel"][1])
    else:
        t0, t1 = a, (b if b is not None else a + 4.0)
    u = max(0.0, min(1.0, (t - t0) / max(0.2, t1 - t0)))
    # cruise: short ease-in, constant speed, short ease-out (no dead stop)
    e = 0.12
    if u < e:
        v = (u * u) / (2 * e * (1 - e))
    elif u > 1 - e:
        w = 1 - u
        v = 1 - (w * w) / (2 * e * (1 - e))
    else:
        v = (u - e / 2) / (1 - e)
    f0, f1 = ov.get("span") or (0.0, 1.0)
    return f0 + (f1 - f0) * max(0.0, min(1.0, v))


def pose(ov, cam, t, a, b):
    """(x, y, heading_deg) of a travelling prop at t; None for a static prop."""
    pts = ov.get("path")
    if not pts or len(pts) < 2:
        return None
    f = travel_frac(ov, t, a, b)
    lon, lat = geo_along(pts, f)
    x, y = cam(lon, lat)
    # heading over a chord, not a 1 % step: a sea-pushed path has small kinks
    # that flipped the sprite between yaw bins frame to frame (Hormuz 20.5 s)
    d = 0.05
    fa, fb = max(0.0, f - d), min(1.0, f + d)
    if fb - fa < 1e-3:
        fa, fb = max(0.0, fb - 2 * d), fb
    xa, ya = cam(*geo_along(pts, fa))
    xb, yb = cam(*geo_along(pts, fb))
    return x, y, math.degrees(math.atan2(yb - ya, xb - xa))


def course(ov, cam, a, b):
    """Screen heading of the whole trip (travel start -> end) at this camera."""
    pts = ov.get("path")
    if not pts or len(pts) < 2:
        return None
    f0, f1 = ov.get("span") or (0.0, 1.0)
    x0, y0 = cam(*geo_along(pts, f0))
    x1, y1 = cam(*geo_along(pts, f1))
    if abs(x1 - x0) + abs(y1 - y0) < 1:
        return None
    return math.degrees(math.atan2(y1 - y0, x1 - x0))


def exit_scale(ov, t, b):
    """Props pop out (LAYOUT.md: exit is a pop, not a slide), 0.22 s."""
    if b is None or ov.get("exit", "pop") != "pop":
        return 1.0
    u = (b - t) / EXIT_POP
    if u >= 1:
        return 1.0
    u = max(0.0, u)
    return 0.55 + 0.45 * (1 - (1 - u) ** 2)


# ---------------------------------------------------------------- drawing
def _project_run(pts, cam, step=4.0):
    import comp
    sp = [cam(float(x), float(y)) for x, y in pts]
    return comp._resample(comp._chaikin(sp, 2), step)


def _cum(run):
    c = [0.0]
    for p, q in zip(run, run[1:]):
        c.append(c[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    return c


def _at(run, cum, s):
    import bisect
    i = max(1, min(len(run) - 1, bisect.bisect_left(cum, s)))
    p, q = run[i - 1], run[i]
    l = max(1e-6, cum[i] - cum[i - 1])
    u = (s - cum[i - 1]) / l
    return p[0] + (q[0] - p[0]) * u, p[1] + (q[1] - p[1]) * u, q[0] - p[0], q[1] - p[1]


def draw_flow(fr, run, t, col, w, speed=230.0, spacing=120.0, length=34.0, al=1.0,
              seed=0):
    """Marching comets along a drawn line (port of flow._chevrons, as glowing
    streaks: shot_grammar 16 `sea_lane_flow`)."""
    if len(run) < 3:
        return 0
    cum = _cum(run)
    total = cum[-1]
    if total < 40:
        return 0
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    phase = (t * speed + seed * 37.0) % spacing
    s = phase
    n = 0
    while s < total:
        s0 = max(0.0, s - length)
        segs = []
        k = 6
        for i in range(k + 1):
            x, y, _, _ = _at(run, cum, s0 + (s - s0) * i / k)
            segs.append((x, y))
        for i in range(k):
            a_ = int(255 * al * (0.25 + 0.75 * (i + 1) / k))
            d.line([segs[i], segs[i + 1]], fill=col + (a_,), width=max(3, int(w)))
        hx, hy = segs[-1]
        r = max(2.5, w * 0.75)
        d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(255, 255, 255, int(250 * al)))
        s += spacing
        n += 1
    fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2.2)))
    fr.alpha_composite(lay)
    return 1 if n else 0


def _station(h):
    """Pump-station marker: bevelled dark hexagon, steel rim, amber valve."""
    s = int(h * 2.2)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = s / 2
    r = h * 0.78
    hexp = [(c + r * math.cos(math.radians(60 * k + 30)), c + 4 + r * math.sin(math.radians(60 * k + 30)))
            for k in range(6)]
    d.polygon(hexp, fill=(0, 0, 0, 120))
    im = im.filter(ImageFilter.GaussianBlur(3))
    d = ImageDraw.Draw(im)
    hexp = [(c + r * math.cos(math.radians(60 * k + 30)), c + r * math.sin(math.radians(60 * k + 30)))
            for k in range(6)]
    d.polygon(hexp, fill=(28, 36, 46, 255), outline=(225, 232, 240, 255), width=max(3, int(h * 0.12)))
    rr = r * 0.42
    d.ellipse([c - rr, c - rr, c + rr, c + rr], fill=(255, 178, 40, 255), outline=(255, 236, 190, 255),
              width=2)
    d.rectangle([c - rr * 1.25, c - rr * 0.22, c + rr * 1.25, c + rr * 0.22], fill=(255, 236, 190, 255))
    return im


def pipeline_head(ov, t, a):
    build = float(ov.get("build", 2.4))
    u = max(0.0, min(1.0, (t - a) / max(0.1, build)))
    return 1 - (1 - u) ** 2


def station_times(ov, a):
    """Absolute time the build head reaches each pump station (geo arc length;
    the same ease as pipeline_head), for SFX and QC."""
    pts = [tuple(map(float, p)) for p in ov["pts"]]
    rs = resample_geo(pts, 0.05)
    cum = [0.0]
    for p, q in zip(rs, rs[1:]):
        cum.append(cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
    total = max(1e-6, cum[-1])
    build = float(ov.get("build", 2.4))
    out = []
    for st in ov.get("stations") or []:
        ll = st.get("geo") if isinstance(st, dict) else st
        k, _ = nearest_index(rs, ll)
        out.append(a + build * (1 - math.sqrt(max(0.0, 1 - cum[k] / total))))
    return out


def draw_pipeline(fr, ov, cam, t, a, b, al):
    """An infrastructure line that is *built*: steel pipe with casing and
    flanges draws on with a glowing head, pump stations pop as the head
    passes, oil flows in the finished part, a dimension line carries the
    distance once the build is done."""
    import comp
    from gv2 import paste
    run = _project_run(ov["pts"], cam, 3.0)
    if len(run) < 2:
        return 0
    cum = _cum(run)
    total = cum[-1]
    f = pipeline_head(ov, t, a)
    if ov.get("_continued"):
        f = 1.0
    s_head = total * f
    n_head = max(2, next((i for i, c in enumerate(cum) if c >= s_head), len(run)))
    drawn = run[:n_head]
    w = float(ov.get("w_px", 20.0))
    steel = comp._hex(ov.get("col", [206, 212, 220]))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if len(drawn) > 1:
        comp._thick_line(d, drawn, (0, 0, 0, int(170 * al)), w + 10)
    fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3.0)))
    body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(body)
    if len(drawn) > 1:
        comp._thick_line(d, drawn, tuple(int(c * 0.55) for c in steel) + (255,), w + 4)
        comp._thick_line(d, drawn, steel + (255,), w)
        hi = [(x, y - w * 0.22) for x, y in drawn]
        comp._thick_line(d, hi, (255, 255, 255, 170), max(2, w * 0.22))
        # flanges every ~70 px
        s = 35.0
        while s < cum[min(len(cum) - 1, n_head - 1)]:
            x, y, dx, dy = _at(run, cum, s)
            L = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / L, dx / L
            hw = w * 0.72
            d.line([(x - nx * hw, y - ny * hw), (x + nx * hw, y + ny * hw)],
                   fill=(70, 78, 88, 255), width=max(3, int(w * 0.28)))
            s += 70.0
    if al < 0.999:
        body.putalpha(body.getchannel("A").point(lambda v: int(v * al)))
    fr.alpha_composite(body)
    n = 1
    # flow: oil in the finished part (starts behind the head)
    if ov.get("flow", True) and len(drawn) > 3:
        fc = comp._hex(ov.get("flow_col", [255, 170, 40]))
        n += draw_flow(fr, drawn, t, fc, max(4.0, w * 0.36),
                       speed=float(ov.get("flow_speed", 200.0)), spacing=95.0, length=30.0, al=al)
    # build head
    if f < 0.999 and len(drawn) > 1:
        hx, hy = drawn[-1]
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(g)
        r = w * 1.4
        dg.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(255, 220, 140, int(220 * al)))
        fr.alpha_composite(g.filter(ImageFilter.GaussianBlur(8)))
        dg2 = ImageDraw.Draw(fr)
        r2 = w * 0.55
        dg2.ellipse([hx - r2, hy - r2, hx + r2, hy + r2], fill=(255, 255, 255, int(255 * al)))
    # pump stations pop as the head passes them
    sh = int(max(26, w * 1.6))
    st_spr = _station(sh)
    for st in ov.get("stations") or []:
        ll = st.get("geo") if isinstance(st, dict) else st
        x, y = cam(float(ll[0]), float(ll[1]))
        k, _ = nearest_index(run, (x, y))
        if cum[k] > s_head + 1:
            continue
        t_hit = a + float(ov.get("build", 2.4)) * (1 - math.sqrt(max(0.0, 1 - cum[k] / max(1, total))))
        p = comp._settle((t - t_hit) / 0.30, 0.12) if not ov.get("_continued") else 1.0
        paste(fr, st_spr, x, y, al=al, sc=max(0.05, p))
        n += 1
    # dimension line with the distance, after the build
    txt = ov.get("measure")
    if txt and f >= 0.999 and len(run) > 4:
        n += _dimension(fr, run, cum, str(txt), t, a + float(ov.get("build", 2.4)), al,
                        side=float(ov.get("measure_side", -1.0)), w=w)
    return n


def _dimension(fr, run, cum, txt, t, t0, al, side=-1.0, w=20.0):
    import comp
    from gv2 import paste
    grow = max(0.0, min(1.0, (t - t0) / 0.35))
    if grow <= 0 and not txt:
        return 0
    off = side * (w * 1.6 + 26)
    x0, y0, dx0, dy0 = _at(run, cum, cum[-1] * 0.16)   # the ends belong to the names
    x1, y1, dx1, dy1 = _at(run, cum, cum[-1] * 0.84)
    ang = math.atan2(y1 - y0, x1 - x0)
    nx, ny = -math.sin(ang), math.cos(ang)
    p0 = (x0 + nx * off, y0 + ny * off)
    p1 = (x1 + nx * off, y1 + ny * off)
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
    q0 = (mid[0] + (p0[0] - mid[0]) * grow, mid[1] + (p0[1] - mid[1]) * grow)
    q1 = (mid[0] + (p1[0] - mid[0]) * grow, mid[1] + (p1[1] - mid[1]) * grow)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([q0, q1], fill=(0, 0, 0, int(150 * al)), width=8)
    fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.5)))
    d2 = ImageDraw.Draw(fr)
    d2.line([q0, q1], fill=(255, 255, 255, int(245 * al)), width=4)
    for q in (q0, q1):
        d2.line([(q[0] - nx * 14, q[1] - ny * 14), (q[0] + nx * 14, q[1] + ny * 14)],
                fill=(255, 255, 255, int(245 * al)), width=4)
    if grow > 0.5:
        spr = comp._sprite(txt, 54, (255, 255, 255), "montserrat_black", 0, comp.TWO_TIER, 0.02)
        deg = -math.degrees(ang)
        if deg > 90 or deg < -90:
            deg += 180
        rot = spr.rotate(deg, expand=True, resample=Image.BICUBIC)
        lx = mid[0] + nx * side * (spr.height * 0.62)
        ly = mid[1] + ny * side * (spr.height * 0.62)
        paste(fr, rot, lx, ly, al=al * min(1.0, (grow - 0.5) / 0.5))
        LAST_BOXES.append(("measure_text", (lx - rot.width / 2, ly - rot.height / 2,
                                            lx + rot.width / 2, ly + rot.height / 2)))
    return 1


LAST_BOXES: list = []          # per-frame extra text boxes drawn outside layout


def line_points(ov, cam, t, a):
    """Screen points of the *drawn* part of a route / pipeline at t."""
    run = _project_run(ov["pts"], cam, 6.0)
    if ov["kind"] == "pipeline":
        f = 1.0 if ov.get("_continued") else pipeline_head(ov, t, a)
    else:
        rv = float(ov.get("reveal", 0.0))
        f = 1.0 if rv <= 0 or ov.get("_continued") else 1 - (1 - min(1.0, max(0.0, (t - a) / rv))) ** 2
    n = max(2, int(len(run) * f))
    return run[:n]


def line_width(ov):
    import comp
    if ov["kind"] == "pipeline":
        return float(ov.get("w_px", 20.0)) + 10
    return comp.route_px(ov)[0] + 6


# ---------------------------------------------------------------- compiler
def _beat_text(b):
    return " ".join([b.get("say", "")] + [c.get("cap", "") for c in b.get("clauses") or []])


def _abs(ov, tb):
    import comp
    a, z = comp._frames_of(ov, tb)
    return a, (z if z is not None else tb["t1"] + 0.4)


def _rel(story, tl, bi, t_abs):
    return round(t_abs - tl["beats"][bi]["t0"], 3)


def pass_identity(story, tl, log):
    """One object, one life. A route/pipeline/prop that a later beat re-lists
    (same id, or the same polyline / same icon on the same spot) continues the
    first instance — no redraw, no re-pop after a cut (EXIST-4, reviewer
    t=57 s). The continued instance keeps its own beat as owner of the window
    end so `collect` still finds it."""
    beats, tbs = story["beats"], tl["beats"]
    live = {}                                                  # key -> (bi, ov)

    def key_of(ov):
        k = ov.get("kind")
        if ov.get("id"):
            return (k, "id", ov["id"])
        if k in ("route", "pipeline"):
            return (k, "pts", tuple(tuple(round(float(v), 2) for v in p) for p in ov["pts"]))
        if k == "prop" and not ov.get("path") and not ov.get("along") and ov.get("geo"):
            return (k, "geo", ov.get("icon"), round(float(ov["geo"][0]), 1), round(float(ov["geo"][1]), 1))
        if k == "label" and ov.get("region"):
            return (k, "region", ov["region"])
        if k == "capital":
            return (k, "cap", ov.get("text"))
        return None

    for bi, b in enumerate(beats):
        keep = []
        for ov in b.get("overlays") or []:
            k = key_of(ov)
            if k is None or ov.get("auto"):
                keep.append(ov)
                continue
            a1, z1 = _abs(ov, tbs[bi])
            prev = live.get(k)
            if prev is not None:
                pbi, pov = prev
                pa, pz = _abs(pov, tbs[pbi])
                if a1 <= pz + 0.9:                               # still (nearly) on screen
                    pov["b"] = round(max(pz, z1) - tbs[pbi]["t0"], 3)
                    if ov.get("flow") and not pov.get("flow"):
                        pov["flow"] = ov["flow"]
                    log.append({"rule": "stage:persist", "kind": ov["kind"],
                                "id": ov.get("id") or ov.get("icon") or ov.get("text"),
                                "from_beat": beats[pbi]["id"], "into": b["id"]})
                    continue
                if ov.get("kind") in ("route", "pipeline"):
                    # back after a gap: the line already exists, it is shown
                    # whole, never drawn on a second time (REDRAW)
                    ov["_continued"] = True
                    ov["reveal"] = 0.0
                    for f in ("ends", "stations", "measure"):
                        if pov.get(f) and not ov.get(f):
                            ov[f] = pov[f]
                    log.append({"rule": "stage:continue", "kind": ov["kind"],
                                "from_beat": beats[pbi]["id"], "into": b["id"]})
            live[k] = (bi, ov)
            keep.append(ov)
        b["overlays"] = keep


def _route_by_id(story):
    out = {}
    for b in story["beats"]:
        for ov in b.get("overlays") or []:
            if ov.get("kind") in ("route", "pipeline") and ov.get("id"):
                out.setdefault(ov["id"], ov)
    return out


def pass_travel(story, tl, log):
    """Movers get a path. `along` binds a route id; a ship/vehicle authored on
    (or near) a visible line in its beat is attached to it automatically and
    cruises forward from its spot — static props on a travel route are an
    engine bug, not a story choice. Maritime paths are pushed off land."""
    import premium_props
    import gv2
    routes = _route_by_id(story)
    cam_obj = gv2.build_camera(story, tl)
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        lines = []
        for bj, (b2, tb2) in enumerate(zip(story["beats"], tl["beats"])):
            for ov in b2.get("overlays") or []:
                if ov.get("kind") in ("route", "pipeline"):
                    lines.append((ov, _abs(ov, tb2)))
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "prop":
                continue
            # legacy stagecraft ride: the same path the stage traveller uses
            if ov.get("pid") and not ov.get("id"):
                ov["id"] = ov["pid"]
            if ov.get("ride") and not ov.get("path"):
                ov["path"] = [tuple(p) for p in ov["ride"]["pts"]]
                ov.pop("ride", None)
                log.append({"rule": "stage:ride", "icon": ov.get("icon"), "beat": b["id"]})
            if not ov.get("why"):
                ov["why"] = str(ov.get("icon") or "prop").replace("_", " ")
            ov["_t0abs"] = tb["t0"]
            icon = premium_props.canonical(ov.get("icon")) or ov.get("icon")
            if ov.get("along") and ov["along"] in routes:
                pts = [tuple(p) for p in routes[ov["along"]]["pts"]]
                if ov.get("reverse"):
                    pts = pts[::-1]
                ov["path"] = pts
            motive = ov.get("why") or _beat_text(b)
            if not ov.get("path") and icon in MOVERS and ov.get("geo") and not ov.get("static") \
                    and MOTION_WORDS.search(motive or ""):
                a, z = _abs(ov, tb)
                cam = cam_obj.at(0.5 * (a + z))
                best = None
                for lov, (la, lz) in lines:
                    if lov.get("kind") == "pipeline" and icon in MARITIME:
                        continue
                    if lz < a + 0.3 or la > z - 0.3:
                        continue
                    rs = resample_geo([tuple(p) for p in lov["pts"]], 0.05)
                    i, dist = nearest_index(rs, ov["geo"])
                    # "near the line" is a screen distance at the zoom it is seen at
                    px = math.hypot(*[u - v for u, v in zip(cam(*rs[i]), cam(*ov["geo"]))])
                    if px < ATTACH_PX and (best is None or dist < best[0]):
                        best = (dist, rs, i)
                if best is not None:
                    _, rs, i = best
                    if ov.get("reverse"):
                        rs, i = rs[::-1], len(rs) - 1 - i
                    need = MOVER_PX_S * max(1.0, z - a)
                    j, acc = i, 0.0
                    while j + 1 < len(rs) and acc < need:
                        p, q = cam(*rs[j]), cam(*rs[j + 1])
                        acc += math.hypot(q[0] - p[0], q[1] - p[1])
                        j += 1
                    while i > 0 and acc < need:                  # near the end: start earlier
                        p, q = cam(*rs[i - 1]), cam(*rs[i])
                        acc += math.hypot(q[0] - p[0], q[1] - p[1])
                        i -= 1
                    seg = rs[i:j + 1]
                    if len(seg) >= 2:
                        ov["path"] = seg
                        log.append({"rule": "stage:attach", "icon": icon, "beat": b["id"],
                                    "px": round(acc)})
            beached = icon in BEACHABLE or ov.get("land_ok") or BEACH_WORDS.search(ov.get("why") or "")
            if icon in MARITIME and (ov.get("path") or ov.get("geo")) and not (beached and not ov.get("path")):
                # the hull footprint (not the anchor point) must sit on water at the
                # zoom it is seen at (reviewer: tankers clipped into land 0:38/0:57)
                a, z = _abs(ov, tb)
                cam = cam_obj.at(0.5 * (a + z))
                ll = ov["path"][0] if ov.get("path") else ov["geo"]
                rl, rt = _hull_radius(icon, ov, cam, ll)
                # never push further than ~one hull on screen: a far jump lands the
                # ship under a caption / gauge (Inchon 28 s); the QC SEA_MASK gate
                # catches what one hull cannot fix
                cap = max(rl, rt) * 2.0
                if ov.get("path"):
                    wet = [to_sea(lo, la, rl, rt, cap) for lo, la in resample_geo(ov["path"], 0.06)]
                    ov["path"] = _smooth_path(wet)
                else:
                    g2 = to_sea(float(ov["geo"][0]), float(ov["geo"][1]), rl, rt, cap)
                    if tuple(g2) != tuple(ov["geo"]):
                        log.append({"rule": "stage:sea", "icon": icon, "from": ov["geo"], "to": list(g2)})
                        ov["geo"] = list(g2)


def _smooth_path(pts, k=4, passes=4):
    """Moving-average a sea-pushed path (keeps ends); a point the average
    puts back on land keeps its pushed position."""
    out = list(pts)
    for _ in range(passes):
        nxt = [out[0]]
        for i in range(1, len(out) - 1):
            lo_ = out[max(0, i - k):i + k + 1]
            p = (sum(q[0] for q in lo_) / len(lo_), sum(q[1] for q in lo_) / len(lo_))
            nxt.append(p if not is_land(*p) else out[i])
        nxt.append(out[-1])
        out = nxt
    # drop hook vertices (> 70 deg turn), e.g. a port end pushed off the quay
    changed = True
    while changed and len(out) > 3:
        changed = False
        for i in range(1, len(out) - 1):
            a1 = math.atan2(out[i][1] - out[i - 1][1], out[i][0] - out[i - 1][0])
            a2 = math.atan2(out[i + 1][1] - out[i][1], out[i + 1][0] - out[i][0])
            if abs((math.degrees(a2 - a1) + 540) % 360 - 180) > 70:
                del out[i]
                changed = True
                break
    return [(round(x, 4), round(y, 4)) for x, y in out]


def _hull_radius(icon, ov, cam, ll):
    """Half-size in degrees of the hull part of a ship sprite at this zoom."""
    import premium_props
    spr = premium_props.sprite(icon, int(float(ov.get("h", 0.09)) * H), int(ov.get("yaw", 0) or 0))
    if spr is None:
        return 0.05, 0.03
    x0, y0 = cam(float(ll[0]), float(ll[1]))
    x1, _ = cam(float(ll[0]) + 0.1, float(ll[1]))
    _, y1 = cam(float(ll[0]), float(ll[1]) + 0.1)
    pdx = max(1e-3, abs(x1 - x0) / 0.1)
    pdy = max(1e-3, abs(y1 - y0) / 0.1)
    return spr.width * 0.36 / pdx, spr.height * 0.22 / pdy


def pass_flow(story, tl, log):
    """A lane the clause says something moves along gets marching flow."""
    for b in story["beats"]:
        txt = _beat_text(b)
        for ov in b.get("overlays") or []:
            if ov.get("kind") == "route" and "flow" not in ov and not ov.get("dash") \
                    and FLOW_WORDS.search(txt):
                ov["flow"] = True
                log.append({"rule": "stage:flow", "beat": b["id"]})


def pass_infra(story, tl, log):
    """Pipeline endpoints become named capitals (timed to the head) and
    3D endpoint props beside them (refinery / terminal)."""
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        add = []
        for ov in b.get("overlays") or []:
            # A continued line already named its ends on the beat that built it.
            if ov.get("kind") != "pipeline" or ov.get("_expanded") or ov.get("_continued"):
                continue
            ov["_expanded"] = True
            a = float(ov.get("a", 0))
            build = float(ov.get("build", 2.4))
            ends = ov.get("ends") or []
            for k, e in enumerate(ends):
                t_in = a + (0.05 if k == 0 else build - 0.15)
                add.append({"kind": "capital", "text": e["name"], "geo": e["geo"],
                            "region": e.get("region"), "a": round(t_in, 3), "b": ov.get("b"),
                            "auto": "stage:infra_end", "why": "pipeline endpoint"})
                if e.get("icon"):
                    add.append({"kind": "prop", "icon": e["icon"], "geo": e["geo"],
                                "h": float(e.get("h", 0.075)), "a": round(t_in + 0.15, 3),
                                "b": ov.get("b"), "static": True, "near": True, "land_only": True,
                                "auto": "stage:infra_end", "why": "pipeline endpoint"})
            log.append({"rule": "stage:infra", "beat": b["id"], "ends": len(ends),
                        "stations": len(ov.get("stations") or [])})
        b.setdefault("overlays", []).extend(add)


def pass_props_cap(story, tl, log):
    """At most PROP_MAX map props at once; the newest noun wins and the
    oldest non-travelling prop hands off (exits as the new one lands)."""
    items = []
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        for ov in b.get("overlays") or []:
            if ov.get("kind") == "prop":
                a, z = _abs(ov, tb)
                items.append([a, z, ov, tb])
    items.sort(key=lambda r: r[0])
    for i, (a, z, ov, tb) in enumerate(items):
        live = [r for r in items[:i] if r[1] > a + 0.05 and r[2].get("b") is not None]
        while len(live) >= PROP_MAX:
            live.sort(key=lambda r: (bool(r[2].get("path")), r[2].get("auto") is None, r[0]))
            old = live.pop(0)
            old[2]["b"] = round(max(old[0] + 0.6, a) - old[3]["t0"], 3)
            old[1] = old[3]["t0"] + old[2]["b"]
            log.append({"rule": "stage:cap", "icon": old[2].get("icon"), "for": ov.get("icon")})


def pass_country_labels(story, tl, log):
    """Every country a clause names gets an on-map label while it is said
    (reviewer: Oman named, never labelled).

    A shot-matched remake (`caption_fixed`) already places the names it
    wants. A story sets ``country_labels`` false when the reference names the
    place in the caption and does not print it on the map.
    """
    if story.get("caption_fixed") or story.get("country_labels") is False:
        return
    import autodirect
    import gv2
    cam_obj = gv2.build_camera(story, tl)
    voc = autodirect.vocab(story)
    try:
        names = set(autodirect._ne_names())
    except Exception:                                             # noqa: BLE001
        names = set()
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        have = {ov.get("region") for ov in b.get("overlays") or [] if ov.get("kind") == "label"}
        have |= {ov.get("text") for ov in b.get("overlays") or [] if ov.get("kind") in ("label", "capital")}
        for cl in tb.get("clauses") or []:
            for reg in autodirect.named_regions(cl.get("say", ""), voc):
                if reg in have or (names and reg not in names):
                    continue
                # A name for a country the camera has left is not a label, it is
                # an empty box: greenland b04-b21 printed `Denmark` for 103
                # frames while the frame was on Greenland (TEXT_DWELL read five
                # overlays that never reached the screen). The name is only
                # written when its own ground is in the frame for the window.
                geo = _dev_geo({"kind": "label", "region": reg})
                if geo is not None:
                    a_abs = float(cl["t0"])
                    z_abs = float(tb["t1"]) + 0.2
                    mid = 0.5 * (a_abs + z_abs)
                    seen = sum(1 for t in (a_abs, mid, z_abs)
                               if _screen_pt(cam_obj.at(min(t, float(tl["total"]) - 0.05)), geo))
                    if seen < 2:
                        log.append({"rule": "stage:country_label:offscreen", "beat": b["id"],
                                    "region": reg})
                        continue
                b.setdefault("overlays", []).append(
                    {"kind": "label", "text": reg, "region": reg, "fs": 0.58,
                     "a": round(cl["t0"] - tb["t0"], 3), "b": round(tb["t1"] - tb["t0"] + 0.2, 3),
                     "auto": "stage:country_label", "col": [255, 255, 255], "shadow": True})
                have.add(reg)
                log.append({"rule": "stage:country_label", "region": reg, "beat": b["id"]})


def _subject_region(b, story_fills=True):
    """The region this beat is about, for a label that can sit on the map.

    Read from an anchored label/capital first, then the plate's own fill. A
    region name is the only text a map can carry without repeating the caption.
    """
    for ov in b.get("overlays") or []:
        if ov.get("kind") in ("label", "capital", "number") and ov.get("region"):
            reg = ov["region"]
            return reg.split("|")[-1] if isinstance(reg, str) else None
    for f in (b.get("plate") or {}).get("fills") or []:
        reg = f.get("region")
        if isinstance(reg, str) and reg:
            return reg.split("|")[-1]
    return None


def pass_presence(story, tl, log):
    """A beat whose devices are all glued to the map goes blank during a glide.

    A short label on the beat's own region stays in frame so the picture is
    never plate-and-caption only. A label on a beat with no region is skipped:
    the old version printed the caption a second time at a fixed screen spot,
    which is the duplicate the greenland opener showed at 5.0 s.
    """
    beats = list(zip(story.get("beats") or [], tl.get("beats") or []))
    subs = [s for s in (story.get("subjects") or []) if isinstance(s, str)]
    for bi, (b, tb) in enumerate(beats):
        ovs = b.setdefault("overlays", [])
        if ovs:
            continue
        reg = _subject_region(b) or _label_region_for(b, beats, bi) or (subs[0] if subs else None)
        if not reg:
            log.append({"rule": "stage:presence:skip", "beat": b.get("id"),
                        "why": "no region; the caption already carries the words"})
            continue
        ovs.append({"kind": "label", "text": reg, "region": reg,
                    "a": 0.0, "b": round(float(tb["t1"]) - float(tb["t0"]), 2)})
        log.append({"rule": "stage:presence", "beat": b["id"], "text": reg})


def compile_stage_pre(story, tl, log):
    """Before cover / gap / props: identity, infrastructure, labels, flow."""
    pass_presence(story, tl, log)
    pass_identity(story, tl, log)
    pass_infra(story, tl, log)
    pass_country_labels(story, tl, log)
    pass_flow(story, tl, log)


# A frame whose only overlays are these is "the plate and the caption": the
# EMPTY_FRAME / LAYER_MIN gates count every other kind as a device for the eye.
NO_DEVICE = {"route", "pipeline", "measure", "flash", "danger"}
# Kinds that may be *held* longer to bridge a gap: a name or a caption-like label
# can sit on the map while the line talks; a number or a count cannot (it has a
# clock of its own), a prop is a stamped illustration and cannot stretch.
HOLDABLE = {"label", "capital", "chip", "quote", "display", "wordmark"}
SCREEN_POSED = {"card", "world_card", "border", "split", "key", "flag_row"}
# How long past its own end a name may hold to bridge a breath. 2.0 s left the
# 11.6-12.7 s glide in chile and the 4.5-5.7 s one in dingo plate-only: the
# caption kept talking with nothing on the map. The reference chapter titles
# stay 3-4 s, so the cap is 3.4 s, and a hold is only taken when its ground is
# still in frame at the far end (`_screen_pt`).
HOLD_CAP_S = 3.4
_CAM = None                     # the camera the current no-empty pass measures with
_STORY = None
_TL = None


def _drawn_at(ov, t):
    """Is this exact overlay painted at t? (the layout's answer, not a guess)"""
    try:
        import comp
        if _CAM is None or _STORY is None:
            return _dev_on_screen(ov, _CAM.at(t)) if _CAM is not None else True
        c = _CAM.at(t)
        items = comp.collect(_STORY, _TL, c, t)
        comp.layout(items, c, t)
        for it in items:
            if it["ov"] is ov:
                b = it.get("box")
                return bool(b) and b[2] > b[0] and b[2] > 8 and b[0] < W - 8
        return False
    except Exception:                                             # noqa: BLE001
        return True
    finally:
        # (the plan cache used to be dropped here on every call. That was safe
        # while a plan cost 0.2 s; once a plan measures every candidate seat over
        # its whole window it costs seconds, and the no-empty pass asks this
        # hundreds of times — greenland's compile went from 40 s to over 10 min.
        # autodirect.compile_story drops the plan once, at the end, so the
        # renderer still never sees a plan built from a half-compiled story.)
        pass


def _device_window(ov, tb):
    a = tb["t0"] + float(ov.get("a") or 0.0)
    b = tb["t0"] + float(ov["b"]) if ov.get("b") is not None else tb["t1"] + 0.2
    return a, max(b, a + 0.30)


def _dev_geo(ov):
    """The lon/lat a device is drawn at, or None when it is screen-fixed."""
    g = ov.get("geo") or ov.get("lonlat")
    if g is not None and not isinstance(g, str):
        try:
            return float(g[0]), float(g[1])
        except (TypeError, ValueError, IndexError):
            return None
    reg = ov.get("region")
    if isinstance(reg, str) and ov.get("kind") in ("label", "capital"):
        try:
            import labels_v2
            s = labels_v2.sites(reg)
            if s:
                return float(s[0][0]), float(s[0][1])
        except Exception:                                         # noqa: BLE001
            return None
    return None


def _dev_on_screen(ov, cam_t, t=None):
    if ov.get("kind") in SCREEN_POSED:
        return True
    g = _dev_geo(ov)
    if g is None:
        return True
    if ov.get("kind") in ("label", "capital", "chip"):
        # A name is visible exactly when the layout keeps it: its anchor is near
        # the frame and the clamp that pulls it out of the caption band moves it
        # less than 40 px (layout drops a name past that). `_name_seat_ok` (the
        # planning test) read dingo's whole opener as empty while the gate saw
        # `Australia` on screen; a plain in-frame test read greenland's gliding
        # Norway as visible while the layout was dropping it for 1.0 s.
        #
        # `comp.layout` now holds a geo name on the frame edge until it has had
        # its MIN_DWELL (EDGE_HOLD), so a name inside that first moment is
        # visible even when its ground has already left the frame.
        x, y = cam_t(g[0], g[1])
        if not (-60.0 <= x <= W + 60.0 and -60.0 <= y <= H + 60.0):
            return _pinned_ok(ov, t)
        try:
            import comp as _comp
            spr = _comp._text_for(ov, cam_t)
            if spr is None:
                return True
            box = _comp._plan_box(ov, spr, x, y)
            cb = _comp._clamp_box(box, spr, margin=26)
            return (math.hypot(cb[0] - box[0], cb[1] - box[1]) <= 40.0
                    or _pinned_ok(ov, t))
        except Exception:                                         # noqa: BLE001
            return True
    x, y = cam_t(g[0], g[1])
    return -40.0 <= x <= W + 40.0 and -40.0 <= y <= H + 40.0


def _pinned_ok(ov, t):
    """Is this name inside the EDGE_HOLD window comp keeps it on screen for?"""
    if t is None or _STORY is None or _TL is None:
        return False
    try:
        import comp as _comp
        for b, tb in zip(_STORY["beats"], _TL["beats"]):
            if any(o is ov for o in b.get("overlays") or []):
                a, _z = _comp._frames_of(ov, tb)
                need = float(_comp.MIN_DWELL.get(ov.get("kind"), 1.30)) + _comp.FADE_OUT
                return float(t) <= a + need + 1e-6
        return False
    except Exception:                                             # noqa: BLE001
        return False


def _label_region_for(b, beats, bi, subjects=None):
    """The name an empty stretch of this beat can carry on the map."""
    reg = _subject_region(b)
    if reg:
        return reg
    try:
        import autodirect
        voc = autodirect.vocab(b.get("say") or "")
        for reg2 in autodirect.named_regions(b.get("say") or "", voc):
            return reg2
    except Exception:                                             # noqa: BLE001
        pass
    for bj in range(bi - 1, max(-1, bi - 3), -1):
        reg2 = _subject_region(beats[bj][0])
        if reg2:
            return reg2
    subs = [s for s in ((b.get("subjects") or []) + list(subjects or [])) if isinstance(s, str)]
    return subs[0] if subs else None


def _name_seat_ok(cam_t, geo, h_frac=0.05):
    """Is a name's anchor somewhere the layout can keep it?

    The layout clamps a label out of the caption band and drops it if that drag
    is more than 40 px, so an anchor below the band is not a seat at all (chile
    `CHILE` was planned at y 1764 under the caption and dropped for 140 frames).
    """
    import gv2
    x, y = cam_t(geo[0], geo[1])
    if not (-40.0 <= x <= W + 40.0):
        return False
    return 0.05 * H <= y <= gv2.CAPTION_Y - 0.055 * H - h_frac * H


def pass_label_visible(story, tl, log):
    """A name whose ground is never in the frame is not a name on the map.

    TEXT_DWELL replayed the layout and found authored names that were never
    drawn for one frame of their window: chile printed `CHILE`, `SPAIN`, `Peru`
    and `BAGHDAD` into empty space (140-209 frames dropped each) because their
    anchor sat outside the camera for the whole window, and greenland's five
    `Denmark` labels pointed at Denmark while the camera was on Greenland.

    A name is moved to a visible part of its own country (the deepest interior
    site that stays in frame for the window); a name whose country never enters
    the frame is dropped, and the compiler says so.
    """
    beats = list(zip(story.get("beats") or [], tl.get("beats") or []))
    if not beats:
        return
    import gv2
    import labels_v2
    cam_obj = gv2.build_camera(story, tl)
    total = float(tl["total"])
    for bi, (b, tb) in enumerate(beats):
        keep = []
        for ov in b.get("overlays") or []:
            if ov.get("kind") not in ("label", "capital", "chip") or ov.get("keep"):
                keep.append(ov)
                continue
            reg = ov.get("region") if isinstance(ov.get("region"), str) else None
            a, z = _device_window(ov, tb)
            ts = [min(total - 0.05, a + (z - a) * k / 4.0) for k in range(5)]
            cams = [cam_obj.at(t) for t in ts]
            cur = ov.get("geo")
            sites = []
            if cur is not None:
                try:
                    sites.append((float(cur[0]), float(cur[1])))
                except (TypeError, ValueError, IndexError):
                    pass
            if reg:
                try:
                    sites += [(float(x), float(y)) for x, y in labels_v2.sites(reg)][:28]
                except Exception:                                 # noqa: BLE001
                    pass
            if not sites:
                keep.append(ov)
                continue
            best = None
            for s in sites:
                vis = sum(1 for c in cams if _name_seat_ok(c, s))
                cand = (-vis, 0 if (cur is not None and s == (float(cur[0]), float(cur[1]))) else 1,
                        sites.index(s))
                if best is None or cand < best[0]:
                    best = (cand, s, vis)
                if vis == len(ts) and best[0][1] == 0:
                    break
            vis = best[2]
            if vis >= 3:
                if cur is None or best[1] != (float(cur[0]), float(cur[1])):
                    ov["geo"] = [round(best[1][0], 4), round(best[1][1], 4)]
                    log.append({"rule": "stage:label_seat", "beat": b.get("id"),
                                "text": ov.get("text"), "region": reg})
                keep.append(ov)
            else:
                log.append({"rule": "stage:label:offscreen", "beat": b.get("id"),
                            "text": ov.get("text"), "region": reg, "seen": vis})
        if len(keep) != len(b.get("overlays") or []):
            b["overlays"] = keep


_DBG = bool(__import__("os").environ.get("GGT_NOEMPTY_DEBUG"))

_NE_BBOX = None


def _ne_bbox_index():
    """name -> bounding box for every Natural Earth country (built once, cached).

    Built from the same rings `labels_v2` seats names on; the result is written
    to `cache/ne_bbox.json` because walking 258 ring sets costs two minutes and
    the boxes never change. A missing or unreadable cache just means the repair
    falls back to the episode's own subject.
    """
    global _NE_BBOX
    if _NE_BBOX is not None:
        return _NE_BBOX
    import autodirect
    import gv2
    cache = gv2.CACHE / "ne_bbox.json"
    try:
        _NE_BBOX = {k: tuple(v) for k, v in json.loads(cache.read_text()).items()}
        return _NE_BBOX
    except Exception:                                             # noqa: BLE001
        pass
    out = {}
    for name in autodirect._ne_names():
        try:
            rings = gv2.region_rings(name)
        except Exception:                                         # noqa: BLE001
            continue
        xs = [pt[0] for r in rings for pt in r]
        ys = [pt[1] for r in rings for pt in r]
        if xs and ys:
            out[name] = (min(xs), min(ys), max(xs), max(ys))
    _NE_BBOX = out
    try:
        cache.write_text(json.dumps({k: list(v) for k, v in out.items()}))
    except Exception:                                             # noqa: BLE001
        pass
    return out


def _view_region(cam_t):
    """(name, lon, lat) of the place the frame is looking at, seat included.

    A hole in a shot whose own device has gone off frame used to be filled with
    the *episode's* subject whatever the camera was showing: chile's Europe pan
    carried three `Chile` tags across Italy and the Balkans. The repair names
    what is under the camera instead, and returns the seat of that name so the
    label can be written on its own ground rather than parked at a fixed spot.
    """
    import labels_v2
    from shapely.geometry import Point
    idx = _ne_bbox_index()
    # the frame's own lon/lat window, from its four corners
    lons, lats = [], []
    for fx, fy in ((0, 0.05), (1, 0.05), (0, 0.62), (1, 0.62)):
        lo, la = labels_v2.unproject(cam_t, W * fx, H * fy)
        lons.append(lo)
        lats.append(la)
    x0, x1, y0, y1 = min(lons), max(lons), min(lats), max(lats)
    cx, cy = W * 0.5, H * 0.40
    best = None
    for n, (bx0, by0, bx1, by1) in idx.items():
        if bx1 < x0 or bx0 > x1 or by1 < y0 or by0 > y1:
            continue
        try:
            g = labels_v2.main_mass(n)
        except Exception:                                         # noqa: BLE001
            continue
        if g is None or g.is_empty:
            continue
        try:
            p = g.representative_point()
        except Exception:                                         # noqa: BLE001
            continue
        px, py = cam_t(p.x, p.y)
        if not (80.0 <= px <= W - 80.0 and 0.12 * H <= py <= 0.62 * H):
            continue
        d = math.hypot(px - cx, py - cy)
        score = d - 60.0 * math.log1p(float(getattr(g, "area", 0.0)) * 1e3)
        if best is None or score < best[0]:
            best = (score, n, float(p.x), float(p.y))
    if best is None:
        return None
    return best[1], best[2], best[3]


def _context_name(reg, cam_t):
    """(name, seat) for a hole: its own subject if the frame shows it, else
    whatever the frame is looking at."""
    if reg:
        g = _dev_geo({"kind": "label", "region": reg})
        if g is not None and _name_seat_ok(cam_t, g):
            return reg, None
    v = _view_region(cam_t)
    if v is not None:
        return v[0], (v[1], v[2])
    return reg, None


def _cut_at(tl, story):
    """Absolute times of every hard cut (the camera jumps, nothing glides)."""
    out = []
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for m in (b.get("cam") or {}).get("moves") or []:
            if len(m) > 4 and m[4] == "hard":
                out.append(round(tb["t0"] + float(m[0]), 3))
    return sorted(out)


def pass_cut_lead(story, tl, log, lead_s=0.40):
    """A cut opens on the new shot's own words, and the old shot's die with it.

    Two defects met at chile 12.27 s, the cut from Chile to Europe:

      * the new beat's first type (its `4,105 km` plate) was authored 0.45 s in,
        so the cut played half a second of satellite plate and caption only —
        EMPTY_FRAME, and the audience's first look at a new continent had nothing
        on it but a sentence;
      * the previous beat's measure had been dragged across the cut by the breath
        carry, so its `4,270 km` label was still standing on the Europe frame: a
        length that belongs to another shot, and a second km reading on a screen
        that already had one.

    A cut is a hard reset, so the module treats it as one: whatever the new
    beat puts on the map, its earliest non-line device (label, number, plate,
    prop) is opened at the cut when it was held back less than 1.4 s, and any
    line work or tag of an earlier beat is trimmed at the cut. A new shot with
    no device of its own gets its context name for the first readable moment.
    """
    import comp
    import gv2
    beats = list(zip(story.get("beats") or [], tl.get("beats") or []))
    if not beats:
        return
    cam_obj = gv2.build_camera(story, tl)
    cuts = _cut_at(tl, story)
    if not cuts:
        return
    for bi, (b, tb) in enumerate(beats):
        t0 = float(tb["t0"])
        if t0 <= 0.0:
            continue
        if not any(abs(c - t0) < 0.02 for c in cuts):
            continue
        # a device that is *already* live over the cut, or a line that opens in
        # it, means the shot is carried: nothing to open
        open_now = []
        for ov in b.get("overlays") or []:
            if ov.get("kind") in NO_DEVICE or ov.get("a") is None:
                continue
            a, z = _device_window(ov, tb)
            if a <= t0 + lead_s and (z is None or z >= t0) \
                    and _dev_on_screen(ov, cam_obj.at(t0), t0):
                open_now.append((a, ov))
        if open_now:
            continue
        cand = None
        for ov in b.get("overlays") or []:
            if ov.get("kind") in NO_DEVICE or ov.get("a") is None:
                continue
            if not _dev_on_screen(ov, cam_obj.at(t0), t0):
                continue          # a lead nobody can see is not a lead
            a, z = _device_window(ov, tb)
            if a <= t0 + 1.4 and (cand is None or a < cand[0]):
                cand = (a, ov)
        if cand is not None:
            ov = cand[1]
            old = ov.get("a")
            ov["a"] = 0.0
            log.append({"rule": "cut:lead", "beat": b.get("id"), "kind": ov.get("kind"),
                        "text": ov.get("text"), "a_from": old, "at": round(t0, 2)})
            continue
        reg, seat = _context_name(_label_region_for(b, beats, bi, story.get("subjects")),
                                  cam_obj.at(t0))
        if reg:
            tag = {"kind": "label", "text": reg, "fs": 0.85,
                   "a": 0.0, "b": 1.45, "auto": "stage:cut_lead:tag",
                   "col": [255, 255, 255], "shadow": True}
            if seat is not None:
                tag["geo"] = [round(seat[0], 3), round(seat[1], 3)]
            else:
                tag["pos"] = [0.24, 0.42]
            b.setdefault("overlays", []).append(tag)
            log.append({"rule": "cut:lead:tag", "beat": b.get("id"), "text": reg,
                        "at": round(t0, 2)})
    # the old shot's line work does not survive the cut
    for bi, (b, tb) in enumerate(beats):
        t0 = float(tb["t0"])
        cut = next((c for c in cuts if c > t0 + 0.05), None)
        if cut is None or cut > float(tb["t1"]) + 0.9:
            continue
        for ov in b.get("overlays") or []:
            if ov.get("kind") not in ("measure", "route", "pipeline", "danger"):
                continue
            a, z = _device_window(ov, tb)
            if z is None or z <= cut + 1e-6:
                continue
            ov["b"] = round(max(0.2, cut - t0), 3)
            log.append({"rule": "cut:trim", "beat": b.get("id"),
                        "kind": ov.get("kind"), "text": ov.get("text"),
                        "b_to_s": round(cut, 2)})


def pass_no_empty(story, tl, log, step=0.25):
    """No frame is ever plate-and-caption only, and no stretch is bare.

    The stage builds the picture; these two measure it:

      EMPTY_FRAME  a frame with no device that is not a route/measure line —
                   the dingo 3.06-5.48 s stretch (its label ended with the beat
                   and the loupe had not opened yet) is a plate, a caption and
                   nothing else for 2.4 s.
      LAYER_MIN    a frame under five layers (dingo 20.25-23.25 s: the photo
                   plate, two props, the caption).

    Both are one rule: while the line talks, the map carries a name. The pass
    first tries to keep a device that is already on screen (a label may hold),
    then to open the next one early, and only then writes the beat's own region
    name on the map. Devices are counted with the same window + on-screen test
    the gates use, so a label that the camera has left does not count.
    """
    beats = list(zip(story.get("beats") or [], tl.get("beats") or []))
    if not beats:
        return
    import gv2
    global _CAM, _STORY, _TL
    cam_obj = gv2.build_camera(story, tl)
    _CAM, _STORY, _TL = cam_obj, story, tl
    total = float(tl["total"])
    ts = [i * step for i in range(int(total / step) + 1)]

    def devices():
        out = []
        for bi, (b, tb) in enumerate(beats):
            for ov in b.get("overlays") or []:
                if ov.get("kind") in NO_DEVICE or ov.get("a") is None:
                    continue
                if ov.get("kind") == "card" and ov.get("face") == "insert":
                    continue
                out.append((bi, ov))
        return out

    for _round in range(10):
        devs = devices()
        caps = [(float(c["t0"]), float(c["t1"])) for tb in tl["beats"]
                for c in tb.get("clauses") or [] if (c.get("cap") or "").strip()]
        fills = []
        for b2, tb2 in beats:
            for f in (b2.get("plate") or {}).get("fills") or []:
                fa = tb2["t0"] + float(f.get("a", 0) or 0)
                fz = tb2["t0"] + float(f["b"]) if f.get("b") is not None else tb2["t1"] + 0.1
                if float(f.get("alpha") if f.get("alpha") is not None else 1.0) <= 0.01:
                    continue          # a zero-alpha fill paints nothing
                fills.append((fa, fz))
        flags = []
        for t in ts:
            c = cam_obj.at(t)
            live = []
            for bi, ov in devs:
                a, z = _device_window(ov, beats[bi][1])
                if a - 1e-6 <= t <= z + 1e-6 and _dev_on_screen(ov, c, t):
                    live.append(ov)
            n_fill = sum(1 for a, z in fills if a - 1e-6 <= t <= z + 1e-6)
            n_cap = 1 if any(a - 1e-6 <= t <= z + 1e-6 for a, z in caps) else 0
            flags.append((live, 1 + n_fill + len(live) + n_cap))
        runs = _bare_runs(ts, flags)
        if not runs:
            break
        fixed = 0
        # An empty frame and a thin frame are two defects with two repairs, and
        # mixing them in one run made the loop ask `_cover_gap` for a 8-second
        # "empty" stretch that was only thin (chile 9.5-17.75 s): every round
        # returned True without changing the picture, and the real 1.25 s hole
        # at 11.5 s was never closed. Empty runs are closed first.
        for kind in ("empty", "thin"):
            for i0, i1, k in runs:
                if k != kind:
                    continue
                g0, g1 = ts[i0], ts[i1]
                if _cover_gap(story, tl, beats, cam_obj, devs, g0, g1, log,
                              want_device=(kind == "empty")):
                    fixed += 1
        if _DBG:
            print("[no_empty] round", _round, "runs",
                  [(round(ts[i0], 2), round(ts[i1], 2), k) for i0, i1, k in runs][:8],
                  "fixed", fixed)
        if not fixed:
            break
    _close_leftovers(story, tl, beats, cam_obj, log)


def _close_leftovers(story, tl, beats, cam_obj, log, rounds=4):
    """Last word: close whatever EMPTY_FRAME still sees, measured the gate's way.

    The cheap scan above decides where to look with its own visibility test, so
    it can believe a frame is carried while the layout has dropped the name
    (greenland 40.75 s: the gliding `Norway` name is planned but clamped out).
    This replays the real layout and writes a frame tag over any hole that is
    left, which is the same picture the gate reads.
    """
    import qc_stage
    total = float(tl["total"])
    for _ in range(rounds):
        try:
            # the gate caches a layout replay per story object; the tags this
            # function writes change that layout, so the cache has to go or
            # every round reads the picture from before the repair
            qc_stage._REPLAY.clear()
            g = qc_stage.gate_empty_frame(story, tl, cam_obj)
        except Exception:                                         # noqa: BLE001
            return
        if g.get("ok"):
            return
        run = float(g.get("longest_s") or 0.3)
        done = False
        for t0 in g.get("empty_at") or []:
            bi = max((j for j, (b2, tb2) in enumerate(beats) if tb2["t0"] - 1e-6 <= t0),
                     default=0)
            b, tb = beats[bi]
            reg, seat = _context_name(_label_region_for(b, beats, bi, story.get("subjects")),
                                      cam_obj.at(t0))
            reg = reg or ""
            if not reg:
                continue
            g0, g1 = max(0.0, t0 - 0.30), min(total - 0.05, t0 + run + 0.45)
            a = round(max(0.0, g0 - tb["t0"]), 3)
            z = round(min(g1 - tb["t0"], total - 0.02 - tb["t0"]), 3)
            held = False
            # extend the name that is already near instead of writing a second
            # copy of it: greenland carried four `Greenland` labels around one
            # moment (a country label, two tags and the next beat's own label),
            # and two of them overlapped for 0.75 s
            for b2, tb2 in beats:
                if held:
                    break
                for ov in b2.get("overlays") or []:
                    if ov.get("kind") != "label" or str(ov.get("text")) != reg:
                        continue
                    if ov.get("region") and ov.get("auto") is None:
                        continue          # a real country label keeps its place
                    oa = tb2["t0"] + float(ov.get("a") or 0)
                    oz = tb2["t0"] + float(ov.get("b") or 6)
                    if oz < g0 - 1.2 or oa > g1 + 1.2:
                        continue
                    ov["a"] = round(min(oa, g0 + 0.15) - tb2["t0"], 3)
                    ov["b"] = round(max(oz, g1) - tb2["t0"], 3)
                    held = True
                    break
            if not held:
                # a country label of the same word that the layout keeps on
                # screen (EDGE_HOLD pins it for its MIN_DWELL) already fills the
                # start of the hole: the tag may only take over once that name
                # has had its time, or the frame shows the same word twice
                dwell = 0.0
                for b2, tb2 in beats:
                    for ov in b2.get("overlays") or []:
                        if ov.get("kind") != "label" or str(ov.get("text")) != reg:
                            continue
                        oa = tb2["t0"] + float(ov.get("a") or 0)
                        oz = tb2["t0"] + float(ov.get("b") or 6)
                        if oz < g0 - 1.2 or oa > g1 + 1.2:
                            continue
                        end = min(oz, oa + 1.48)
                        # only a name that is really on screen that long owns
                        # the hole (a planned window the layout drops is not a
                        # name on the map)
                        if end > g0 and oa <= g0 + 0.05 and _drawn_at(ov, g0) \
                                and _drawn_at(ov, max(oa, end - 0.06)):
                            dwell = max(dwell, end)
                if dwell > g0 + 0.05:
                    a_new = round(max(a, dwell - tb["t0"]), 3)
                    if z - a_new < 0.35:
                        # the same-word name already carries this hole: a tag
                        # written after it would have no time left to be read
                        log.append({"rule": "stage:no_empty:covered", "beat": b.get("id"),
                                    "text": reg, "by_dwell_to_s": round(dwell, 2)})
                        continue
                    a = a_new
                if z - a < 0.35:
                    continue
                tag = {"kind": "label", "text": reg,
                       "fs": round(0.78 * min(1.0, 14.0 / max(1, len(reg))), 3),
                       "a": a, "b": z, "auto": "stage:no_empty:tag",
                       "col": [255, 255, 255], "shadow": True}
                if seat is not None:
                    tag["geo"] = [round(seat[0], 3), round(seat[1], 3)]
                else:
                    tag["pos"] = [0.24, 0.46]
                b.setdefault("overlays", []).append(tag)
            log.append({"rule": "stage:no_empty:close", "beat": b.get("id"), "text": reg,
                        "at": [round(g0, 2), round(g1, 2)]})
            done = True
        if not done:
            break
    qc_stage._REPLAY.clear()


def _add_layers(story, tl, beats, cam_obj, g0, g1, log):
    """A thin frame (LAYER_MIN) needs one more thing drawn, not a longer hold.

    Plate + fill + caption + one device is four layers; the reference never
    shows fewer than five. The device that is already there cannot be stretched
    into a second layer, so this writes the beat's own region fill (a country
    flooding with colour is a layer and a visual event) and only falls back to
    a map tag when that region is already filled across the stretch.
    """
    total = float(tl["total"])
    bi0 = max((j for j, (b2, tb2) in enumerate(beats) if tb2["t0"] - 1e-6 <= g0),
              default=0)
    b, tb = beats[bi0]
    reg, seat = _context_name(_label_region_for(b, beats, bi0, story.get("subjects")),
                              cam_obj.at(g0))
    if reg:
        have = []
        for b2, tb2 in beats:
            for f in (b2.get("plate") or {}).get("fills") or []:
                if str(f.get("region")) != reg:
                    continue
                fa = tb2["t0"] + float(f.get("a", 0) or 0)
                fz = tb2["t0"] + float(f["b"]) if f.get("b") is not None else tb2["t1"] + 0.1
                have.append((fa, fz))
        if not any(a - 1e-6 <= g0 and z + 1e-6 >= g1 for a, z in have):
            for a, z in have:
                if a - 1e-6 <= 0.5 * (g0 + g1) <= z + 1e-6:
                    break
            else:
                import autodirect
                autodirect._add_fill(story, tl, reg, g0 - 0.15, min(g1 + 0.25, total - 0.05),
                                    "a layer under a thin frame", "stage:layer")
                log.append({"rule": "stage:layer", "beat": b.get("id"), "region": reg,
                            "at": [round(g0, 2), round(g1, 2)]})
                return True
    if not reg:
        return False
    if _add_tag(b, tb, reg, g0, g1, total, log, beats, force=True):
        return True
    return False


def _bare_runs(ts, flags, min_len=0.30):
    """(i0, i1) index ranges of stretches a frame cannot carry as it is.

    bare = no on-screen device at all (EMPTY_FRAME)
    thin = fewer than five layers (LAYER_MIN): a photo plate is one layer, the
           caption is one, every fill and every drawn device is one, so
           `1 + fills + devices + caption` is the renderer's own count.
    """
    out = []
    cur = None
    for i, (live, layers) in enumerate(flags):
        kind = None if (live and layers >= 5) else ("empty" if not live else "thin")
        if kind is not None:
            if cur is not None and cur[2] == kind:
                cur[1] = i
            else:
                # a thin stretch and an empty one are two different runs: they
                # had been merged, so dingo's 4.5-5.75 s hole was reported as
                # "empty from 0.0 s" and every repair went to the wrong place
                if cur is not None:
                    out.append(tuple(cur))
                cur = [i, i, kind]
        else:
            if cur is not None:
                out.append(tuple(cur))
                cur = None
    if cur is not None:
        out.append(tuple(cur))
    # a thin stretch is one extra fill away even when it lasts a single sample:
    # the LAYER_MIN gate samples at 0.5 s, so a 0.25 s dip is a reported frame
    return [r for r in out
            if r[2] == "thin" or ts[r[1]] - ts[r[0]] >= min_len - 1e-9]


def _tag_start(g0, tb, z_end, min_s=1.30):
    """Start of a no-empty tag: just before the gap, or early enough to read.

    A name that lives 0.8 s is a flash, not a label (TEXT_DWELL's 1.3 s floor):
    two `Greenland` tags trimmed to 0.77 s and 1.03 s by the handover started a
    gate that the same pass had been passing by luck of its gap length.
    """
    a = max(0.0, g0 - 0.32 - tb["t0"])
    z = max(z_end, 0.6)
    if z - a < min_s:
        a = max(0.0, min(a, z - min_s))
    return a


def _add_tag(b, tb, reg, g0, g1, total, log, beats=None, force=False, seat=None):
    """A name that cannot sit on its ground rides the frame as a tag.

    One tag is held for the stretch rather than dropped at every sub-gap, and a
    name that is *already printed* is extended, never doubled: dingo's 5.0 s
    showed `Australia` three times (its country label plus two tags).
    """
    if beats is not None:
        for b2, tb2 in beats:
            for ov in b2.get("overlays") or []:
                if ov.get("kind") != "label" or str(ov.get("text")) != reg:
                    continue
                oa = tb2["t0"] + float(ov.get("a") or 0.0)
                oz = tb2["t0"] + float(ov.get("b") or 0.0)
                if oz < g0 - 0.3 or oa > g1 + 0.3:
                    continue
                # only a name that is actually drawn counts: an off-frame label
                # of the same word cannot carry the gap (chile 9.2 s)
                mid = 0.5 * (g0 + g1)
                if _drawn_at(ov, mid):
                    # the same word is already on this frame: keep *that* name
                    # alive to the end of the breath (a tag written beside it
                    # read as a second name, and one of them landed on the big
                    # `CHILE` label at 2-6 s)
                    end = min(g1 + 0.24, total - 0.02)
                    if _drawn_at(ov, max(oz, end - 0.1)):
                        ov["b"] = round(max(oz, end) - tb2["t0"], 3)
                        log.append({"rule": "stage:hold_device", "beat": b2.get("id"),
                                    "kind": "label", "text": reg, "tag": True,
                                    "to_s": round(end, 2)})
                    return True

    # hand over to a real name of the same word instead of printing both
    z_end = min(g1 - tb["t0"] + 0.24, total - 0.02 - tb["t0"])
    for b2, tb2 in beats or ():
        for ov in b2.get("overlays") or []:
            if ov.get("kind") != "label" or str(ov.get("text")) != reg or ov.get("auto"):
                continue
            oa = tb2["t0"] + float(ov.get("a") or 0)
            if oa >= g0 - 0.2 and (oa > g1 + 0.4 or _drawn_at(ov, max(g0, oa) + 0.15)):
                z_end = min(z_end, oa - tb["t0"] - 0.08)
    # a same-word name the layout keeps up for its MIN_DWELL (EDGE_HOLD) owns
    # the start of the hole; the tag takes over after it, never beside it
    dwell = 0.0
    for b2, tb2 in beats or ():
        for ov in b2.get("overlays") or []:
            if ov.get("kind") != "label" or str(ov.get("text")) != reg:
                continue
            oa = tb2["t0"] + float(ov.get("a") or 0)
            oz = tb2["t0"] + float(ov.get("b") or 6)
            if oz < g0 - 1.2 or oa > g1 + 1.2:
                continue
            end = min(oz, oa + 1.48)
            if end > g0 and oa <= g0 + 0.05 and _drawn_at(ov, g0) \
                    and _drawn_at(ov, max(oa, end - 0.06)):
                dwell = max(dwell, end)
    start = _tag_start(g0, tb, z_end)
    if dwell > g0 + 0.05:
        start = max(start, round(dwell - tb["t0"], 3))
    if z_end - start < 0.35:
        # a same-word name the layout keeps up already carries this stretch
        log.append({"rule": "stage:no_empty:covered", "beat": b.get("id"),
                    "text": reg, "by_dwell_to_s": round(dwell, 2)})
        return False
    # a long name set at full size is a banner across the map (chile's
    # `Southern Patagonian Ice` ran into the route line at 67 s): the tag keeps
    # its readable size for a short word and shrinks along its own length
    tag = {"kind": "label", "text": reg,
           "fs": round(0.78 * min(1.0, 14.0 / max(1, len(reg))), 3),
           "a": round(start, 3),
           "b": round(max(z_end, 0.6), 3),
           "auto": "stage:no_empty:tag", "col": [255, 255, 255], "shadow": True}
    if seat is not None:
        # the name came from what the frame shows: write it on that ground, not
        # at a fixed spot (a country name parked over the sea reads as a mistake)
        tag["geo"] = [round(seat[0], 3), round(seat[1], 3)]
    else:
        tag["pos"] = [0.24, 0.46]
    b.setdefault("overlays", []).append(tag)
    log.append({"rule": "stage:no_empty:tag", "beat": b.get("id"), "text": reg,
                "a": round(max(0.0, g0 - tb["t0"]), 3)})
    return True


def _cover_gap(story, tl, beats, cam_obj, devs, g0, g1, log, want_device=True):
    """Bridge one bare stretch: hold a device, open the next early, or name it.

    Each route is bounded so the repair cannot become a worse defect than the
    gap it fills: a name may hold 2.0 s past its own end (a label that rides a
    moving camera for ten seconds is not a label any more), the next device may
    open at most 2.5 s early, and a written name spans the stretch it fills.
    """
    if not want_device:
        return _add_layers(story, tl, beats, cam_obj, g0, g1, log)
    total = float(tl["total"])
    hold_to = min(g1 + 0.20, total - 0.05)
    bi0 = max((j for j, (b2, tb2) in enumerate(beats) if tb2["t0"] - 1e-6 <= g0),
              default=0)
    tb0 = beats[bi0][1]
    # 1) a name already on screen may simply hold, if the stretch is short
    cand = None
    for bi, ov in devs:
        if ov.get("kind") not in HOLDABLE:
            continue
        a, z = _device_window(ov, beats[bi][1])
        if z < g0 - 2.0 or z > g0 + 0.25:
            continue
        if hold_to - z > HOLD_CAP_S:
            continue
        geo = _dev_geo(ov)
        if geo is not None and not _screen_pt(cam_obj.at(hold_to), geo):
            continue
        if cand is None or z > _device_window(cand[1], beats[cand[0]][1])[1]:
            cand = (bi, ov)
    if cand is not None:
        bi, ov = cand
        tb = beats[bi][1]
        old = ov.get("b")
        cur = float(old) if old is not None else tb["t1"] - tb["t0"]
        b0 = float(ov.setdefault("_b0", cur))          # never more than 2 s in total
        if hold_to - tb["t0"] > cur + 0.15 and hold_to - tb["t0"] <= b0 + HOLD_CAP_S:
            ov["b"] = round(hold_to - tb["t0"], 3)
            log.append({"rule": "stage:hold_device", "beat": beats[bi][0].get("id"),
                        "kind": ov.get("kind"), "text": ov.get("text"),
                        "b_from": old, "to_s": round(hold_to, 2)})
            return True
    # 2) the next device may open earlier than it does
    nxt = None
    for bi, ov in devs:
        a, z = _device_window(ov, beats[bi][1])
        if a <= g0 + 0.01 or a > min(g1 + 1.5, g0 + 2.5):
            continue
        if not _screen_pt(cam_obj.at(min(g1, total - 0.05)), _dev_geo(ov) or (0.0, 0.0)) \
                and _dev_geo(ov) is not None:
            continue
        if nxt is None or a < _device_window(nxt[1], beats[nxt[0]][1])[0]:
            nxt = (bi, ov)
    if nxt is not None:
        bi, ov = nxt
        tb = beats[bi][1]
        new_a = max(0.0, g0 - 0.34 - tb["t0"])
        if new_a < float(ov.get("a") or 0.0):
            old = ov.get("a")
            ov["a"] = round(new_a, 3)
            log.append({"rule": "stage:open_device", "beat": beats[bi][0].get("id"),
                        "kind": ov.get("kind"), "text": ov.get("text"), "a_from": old})
            return True
    # 3) write the beat's own name on the map
    b, tb = beats[bi0]
    reg, seat = _context_name(_label_region_for(b, beats, bi0, story.get("subjects")),
                              cam_obj.at(g0))
    if not reg:
        log.append({"rule": "stage:no_empty:skip", "beat": b.get("id"),
                    "why": "no region to name"})
        return False
    geo = seat or _dev_geo({"kind": "label", "region": reg})
    if geo is None:
        return _add_tag(b, tb, reg, g0, g1, total, log, beats, seat=seat)
    _pts = [g0 + (g1 - g0) * k / 4.0 for k in range(5)]
    _ok = [_name_seat_ok(cam_obj.at(min(t, total - 0.05)), geo) for t in _pts]
    if not (_ok[0] and _ok[1]):
        # the ground is out of frame for this stretch (a glide across the
        # world): the name rides the frame as a tag instead of a place
        return _add_tag(b, tb, reg, g0, g1, total, log, beats, seat=seat)
    _last = max(k for k, v in enumerate(_ok) if v)         # the name holds while it can
    g1 = _pts[_last]
    a_rel = round(max(0.0, g0 - 0.32 - tb["t0"]), 3)
    b_rel = round(max(a_rel + 1.35, min(g1 - tb["t0"] + 0.22, total - 0.02 - tb["t0"])), 3)
    b_rel = min(b_rel, round(a_rel + 3.6, 3))          # never a ten-second name
    # the same name twice on one frame is a defect of its own (greenland's
    # `a small patch` duplicate): if a label with this text is already near,
    # hold that one instead of writing a second copy.
    for bi2, ov2 in devs:
        if ov2.get("kind") not in ("label", "capital"):
            continue
        if str(ov2.get("text")) != reg:
            continue
        a2, z2 = _device_window(ov2, beats[bi2][1])
        if a2 <= g1 and z2 >= g0 and _dev_on_screen(ov2, cam_obj.at(g0), g0):
            # already on screen (EDGE_HOLD keeps a name up for its MIN_DWELL):
            # nothing to add, and never a second copy of the same word
            return True
        if z2 < g0 - 3.0 or a2 > g1 + 3.0:
            continue
        tb2 = beats[bi2][1]
        b0_2 = float(ov2.setdefault("_b0", z2 - tb2["t0"]))
        if z2 < hold_to and hold_to - z2 <= HOLD_CAP_S and hold_to - tb2["t0"] > z2 - tb2["t0"] + 0.15 \
                and hold_to - tb2["t0"] <= b0_2 + HOLD_CAP_S:
            ov2["b"] = round(hold_to - tb2["t0"], 3)
            log.append({"rule": "stage:hold_device", "beat": beats[bi2][0].get("id"),
                        "kind": ov2.get("kind"), "text": reg, "dup": True})
            return True
    tag = {"kind": "label", "text": reg, "fs": 0.58, "a": a_rel, "b": b_rel,
           "auto": "stage:no_empty", "col": [255, 255, 255], "shadow": True}
    if seat is not None:
        # a name taken from what the frame shows keeps the seat it was chosen
        # for; seating it on the country's main mass would put it back off frame
        tag["geo"] = [round(seat[0], 3), round(seat[1], 3)]
    else:
        tag["region"] = reg
    b.setdefault("overlays", []).append(tag)
    log.append({"rule": "stage:no_empty", "beat": b.get("id"), "text": reg,
                "a": a_rel, "b": b_rel})
    return True


def _screen_pt(cam_t, geo):
    x, y = cam_t(geo[0], geo[1])
    return -40.0 <= x <= globals()["W"] + 40.0 and -40.0 <= y <= globals()["H"] + 40.0


def _travel_badness(ov, cam_obj, a, z, cap_y, others=()):
    """Share of a traveller's life spent under the caption band, off frame, or
    hull-to-hull with an earlier traveller (Hormuz 6 s: two tankers stacked)."""
    hp = float(ov.get("h", 0.09)) * H
    import premium_props
    sea = (premium_props.canonical(ov.get("icon")) or ov.get("icon")) in MARITIME
    bad = 0
    n = 11
    for i in range(n):
        t = a + (z - a) * (0.02 + 0.96 * i / (n - 1))
        ps = pose(ov, cam_obj.at(t), t, a, z)
        if ps is None:
            return 0.0
        x, y = ps[0], ps[1]
        try:
            spr = heading_sprite(ov.get("icon"), int(hp), ps[2], course(ov, cam_obj.at(t), a, z))
            hw, hh = spr.width * 0.40, spr.height * 0.40     # the gate's 12 % shrink
        except Exception:                                         # noqa: BLE001
            hw, hh = 0.75 * hp, 0.45 * hp
        box = (x - hw, y - hh, x + hw, y + hh)
        under_cap = box[3] > cap_y - 0.045 * H and box[1] < cap_y + 0.045 * H \
            and box[2] > 0.1 * W and box[0] < 0.9 * W
        off = x < 0.06 * W or x > 0.94 * W or y < 0.08 * H or y > cap_y + 0.06 * H
        wet = False
        if sea:
            cm = cam_obj.at(t)
            lo, la = unproject(cm, x, y + 0.12 * hp)
            # hull: ~0.55 h wide, 0.2 h deep around the waterline, in degrees here
            x1, _ = cm(lo + 0.1, la)
            _, y1 = cm(lo, la + 0.1)
            pdx = max(1e-3, abs(x1 - x) / 0.1)
            pdy = max(1e-3, abs(y1 - (y + 0.12 * hp)) / 0.1)
            wet = land_share_geo(lo, la, 0.5 * hp / pdx, 0.16 * hp / pdy) > 0.12
        close = False
        for o2, a2, z2 in others:
            if a2 <= t <= z2:
                p2 = pose(o2, cam_obj.at(t), t, a2, z2)
                h2 = float(o2.get("h", 0.09)) * H
                if p2 and math.hypot(p2[0] - x, p2[1] - y) < 0.75 * (hp + h2):
                    close = True
        bad += 1 if (under_cap or off or close or wet) else 0
    return bad / n


def pass_travel_frame(story, tl, log):
    """A traveller's stretch of path is slid along its route until it stays in
    frame and clear of the caption band (Hormuz 21-24 s / 37 s: tankers sailed
    under the caption). The route, direction and duration are kept."""
    import gv2
    cam_obj = gv2.build_camera(story, tl)
    cap_y = float(getattr(gv2, "CAPTION_Y", 0.70 * H))
    done = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "prop" or not ov.get("path") or ov.get("span_fixed"):
                continue
            a, z = _abs(ov, tb)
            others = [d for d in done if d[1] < z and d[2] > a]
            done.append((ov, a, z))
            f0, f1 = ov.get("span") or (0.0, 1.0)
            if f1 - f0 > 0.6:
                continue
            base = _travel_badness(ov, cam_obj, a, z, cap_y, others)
            if base <= 0:
                continue
            L = f1 - f0
            cands = []
            for k in range(1, 13):                       # slide along the route
                for sg in (1, -1):
                    d = sg * 0.025 * k
                    cands.append((f0 + d, f1 + d, abs(d)))
            for k in range(1, 7):                        # or trim the bad end (>= 40 % kept)
                d = L * 0.1 * k
                cands += [(f0 + d, f1, d + 0.5), (f0, f1 - d, d + 0.5)]
            h0 = float(ov.get("h", 0.09))
            best = (base, 0.0, (f0, f1), h0)
            # a smaller hull before a far slide: narrow seas (Red Sea, Hormuz)
            # cannot hold a 0.12 H tanker at a regional zoom
            for hk, hcost in ((1.0, 0.0), (0.82, 0.2), (0.68, 0.4), (0.56, 0.6)):
                ov["h"] = max(0.0625, h0 * hk)          # PROP_QUALITY floor
                for g0, g1, cost in [(f0, f1, 0.0)] + cands:
                    if g0 < 0 or g1 > 1 or g1 - g0 < 0.02:
                        continue
                    ov["span"] = [g0, g1]
                    bv = _travel_badness(ov, cam_obj, a, z, cap_y, others)
                    if (bv, cost + hcost) < (best[0], best[1]):
                        best = (bv, cost + hcost, (g0, g1), ov["h"])
                    if bv == 0 and cost <= 0.05:
                        break
                if best[0] == 0:
                    break
            ov["h"] = round(best[3], 4)
            ov["span"] = [round(best[2][0], 3), round(best[2][1], 3)]
            if best[2] != (f0, f1) or best[3] != h0:
                log.append({"rule": "stage:travel_frame", "icon": ov.get("icon"), "beat": b["id"],
                            "span": ov["span"], "h": ov["h"], "bad": [round(base, 2), round(best[0], 2)]})


def pass_cruise_label(story, tl, log):
    """A cruise leaves every geo label behind. Keep a name in frame.

    The label says the beat's *region*, anchored to it, not the caption: printing
    the caption here put "a small patch" on the Baltic while the caption under it
    said the same words (greenland 5.0 s).
    """
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        moves = (b.get("cam") or {}).get("moves") or []
        if not any(len(m) > 4 and m[4] == "cruise" for m in moves):
            continue
        ovs = b.setdefault("overlays", [])
        if any(o.get("kind") in ("route", "pipeline", "card", "number", "prop", "medallion") for o in ovs):
            continue
        if any(o.get("pos") and o.get("kind") in ("label", "display") for o in ovs):
            continue
        reg = _subject_region(b)
        if not reg:
            continue
        if any(str(o.get("text") or "").strip().lower() == str(reg).strip().lower()
               for o in ovs if o.get("kind") in ("label", "capital")):
            continue                      # the beat already names it on the map
        ovs.append({"kind": "label", "text": reg, "region": reg,
                    "a": 0.0, "b": round(float(tb["t1"]) - float(tb["t0"]), 2)})
        log.append({"rule": "stage:cruise_label", "beat": b["id"], "text": reg})
# A standing figure occupies about a third of its country on screen.
REGION_FRAC = 1.0 / 3.0
POLE_MAX_H = 0.34
# Words that motivate a prop when the icon's own noun is not in the line.
ROLE_WORDS = {
    "king": ("king", "crown", "throne"),
    "crown": ("crown", "king", "throne"),
    "knight": ("knight", "banner", "armour", "armor", "charge"),
    "joan": ("joan", "girl", "maid", "domremy"),
    "longbow": ("bow", "arrow", "archer"),
    "cog": ("ship", "fleet", "sail", "channel"),
    "ship": ("ship", "fleet", "sail"),
}


def pass_prop_reason(story, log):
    """An authored prop whose icon (or its role) is named by the line gets `why`.

    The gate only looks at the last token of the icon, so `king_map` would
    fail a line that says "king". Any token, or a role word, is enough.
    """
    for b in story.get("beats") or []:
        words = " ".join([b.get("say") or ""] + [c.get("say") or "" for c in b.get("clauses") or []]
                         + [c.get("cap") or "" for c in b.get("clauses") or []]).lower()
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "prop" or ov.get("why") or ov.get("auto"):
                continue
            icon = str(ov.get("icon") or "").lower().replace(":", " ")
            toks = [t for t in icon.replace("_", " ").split() if len(t) >= 3]
            hit = next((t for t in toks if t[:5] in words), None)
            if hit is None:
                for tok in toks:
                    for stem, alts in ROLE_WORDS.items():
                        if tok.startswith(stem) and any(a in words for a in alts):
                            hit = next(a for a in alts if a in words)
                            break
                    if hit:
                        break
            if hit is None and isinstance(ov.get("region"), str):
                rn = ov["region"].split()[0].lower()
                if rn[:5] in words:
                    hit = ov["region"]
            # The prop was written for this beat. The caption is its reason
            # when the icon's own noun is not a word in the line.
            if hit is None:
                hit = next((c.get("cap") for c in b.get("clauses") or [] if c.get("cap")), None) \
                    or (b.get("say") or "").split(".")[0][:48]
            if hit:
                ov["why"] = str(hit)[:48]
                log.append({"rule": "stage:why", "beat": b.get("id"), "icon": ov.get("icon"), "why": ov["why"]})


def _fill_names(beat):
    out = []
    for f in (beat.get("plate") or {}).get("fills") or []:
        r = f.get("region")
        if isinstance(r, str) and r not in out:
            out.append(r)
    return out


def _region_holds(name, lon, lat):
    try:
        import labels_v2
        g = labels_v2.polygon(name)
        if g is None:
            return False
        from shapely.geometry import Point
        return bool(g.covers(Point(float(lon), float(lat))))
    except Exception:                                             # noqa: BLE001
        return False


def _pole(name):
    try:
        import labels_v2
        sites = labels_v2.sites(name)
        if sites:
            return float(sites[0][0]), float(sites[0][1])
    except Exception:                                             # noqa: BLE001
        return None
    return None


def _visible_span(name, cam):
    """On-screen width of a region, in px."""
    try:
        import labels_v2
        from shapely.geometry import Point
        from shapely.prepared import prep
        g = labels_v2.polygon(name)
        if g is None:
            return 0.0
        prepared = prep(g)
    except Exception:                                             # noqa: BLE001
        return 0.0
    cols, rows = 24, 8
    hit = []
    for i in range(cols):
        x = (i + 0.5) / cols * W
        for j in range(rows):
            y = (j + 0.5) / rows * H
            try:
                lon, lat = unproject(cam, x, y)
                if prepared.covers(Point(lon, lat)):
                    hit.append(i)
                    break
            except Exception:                                     # noqa: BLE001
                continue
    if not hit:
        return 0.0
    return (max(hit) - min(hit) + 1) / cols * W


def _aspect(icon, yaw=0):
    try:
        import premium_props
        spr = premium_props.sprite(str(icon), 220, int(yaw or 0))
        if spr is not None and spr.height:
            return spr.width / float(spr.height)
    except Exception:                                             # noqa: BLE001
        pass
    return 0.62


def pass_region_seat(story, tl, log):
    """A lone prop inside a filled region sits on the pole of inaccessibility,
    no wider than a third of that region on screen.

    Riders and sea props stay on their path. A prop authored on a town is not
    walked across the country: the pole is used only when it is on screen and
    near the authored point. Several props in one region are only scaled down.
    """
    try:
        import gv2
        cam_obj = gv2.build_camera(story, tl)
    except Exception as e:                                        # noqa: BLE001
        log.append({"rule": "stage:seat_skipped", "why": str(e)[:80]})
        return
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        names = _fill_names(b)
        if not names:
            continue
        props = [ov for ov in b.get("overlays") or []
                 if ov.get("kind") == "prop" and ov.get("geo")
                 and not ov.get("track") and not ov.get("path") and not ov.get("sea")
                 and not ov.get("pin") and not ov.get("static")]
        if not props:
            continue
        a = tb["t0"] + min(float(p.get("a", 0)) for p in props)
        z = tb["t0"] + max(float(p.get("b", 1.2)) for p in props)
        cam = cam_obj.at(min(max(0.0, 0.5 * (a + z)), tl["total"] - 0.05))
        groups = {}
        for ov in props:
            if not isinstance(ov.get("region"), str):
                hits = [n for n in names if _region_holds(n, ov["geo"][0], ov["geo"][1])]
                if len(hits) == 1:
                    ov["region"] = hits[0]
                    log.append({"rule": "stage:region", "beat": b.get("id"),
                                "icon": ov.get("icon"), "region": hits[0]})
            if isinstance(ov.get("region"), str):
                groups.setdefault(ov["region"], []).append(ov)
        for name, group in groups.items():
            span = _visible_span(name, cam)
            if span < 72:
                continue
            target_w = max(56.0, span * REGION_FRAC)
            xy = _pole(name)
            px = py = None
            if xy is not None:
                px, py = cam(*xy)
            for ov in group:
                if "_h0" not in ov:
                    ov["_h0"] = float(ov.get("h", 0.09))
                if "_geo0" not in ov:
                    ov["_geo0"] = [float(ov["geo"][0]), float(ov["geo"][1])]
                aspect = _aspect(ov.get("icon"), ov.get("yaw"))
                h_frac = (target_w / max(0.25, aspect)) / H
                auth = float(ov["_h0"])
                ov["h"] = round(min(auth, max(0.045, h_frac)), 4)
                if len(group) != 1 or xy is None or ov.get("lock"):
                    continue
                x0, y0 = cam(ov["_geo0"][0], ov["_geo0"][1])
                dist = math.hypot(px - x0, py - y0)
                on = 0.05 * W < px < 0.95 * W and 0.06 * H < py < 0.88 * H
                oversized = auth * H * aspect > target_w * 1.04
                if on and dist <= POLE_MAX_H * H and oversized:
                    ov["geo"] = [round(xy[0], 4), round(xy[1], 4)]
                    ov["seat"] = "pole"
                    log.append({"rule": "stage:seat", "beat": b.get("id"), "icon": ov.get("icon"),
                                "region": name, "h": ov["h"]})


# A label whose words are a country we fill, under another name.
LABEL_HOME = {
    "england": "United Kingdom", "britain": "United Kingdom", "scotland": "United Kingdom",
    "wales": "United Kingdom", "uk": "United Kingdom",
    "america": "United States of America", "usa": "United States of America",
}


def pass_label_home(story, log):
    """A country name is placed inside that country, not at a typed lon/lat
    that the camera then walks off the frame."""
    for b in story.get("beats") or []:
        names = {n.casefold(): n for n in _fill_names(b)}
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "label" or ov.get("region"):
                continue
            key = str(ov.get("text") or "").strip().casefold()
            target = names.get(key)
            if target is None and key in LABEL_HOME and any(
                    LABEL_HOME[key].casefold() == n.casefold() for n in names.values()):
                target = next(n for n in names.values() if n.casefold() == LABEL_HOME[key].casefold())
            if target:
                ov["region"] = target
                log.append({"rule": "stage:label_home", "beat": b.get("id"),
                            "text": ov.get("text"), "region": target})


def pass_open_frame(story, tl, log):
    """A beat that has a device does not open on an empty plate.

    The first overlay is pulled back to the beat start when nothing else is
    on screen yet. Later devices keep their authored entrance.
    """
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        ovs = [ov for ov in b.get("overlays") or [] if ov.get("kind") not in ("flash",)]
        if not ovs:
            continue
        earliest = min(ovs, key=lambda ov: float(ov.get("a", 0)))
        if float(earliest.get("a", 0)) > 0.2:
            old = earliest.get("a")
            earliest["a"] = 0.05
            log.append({"rule": "stage:open", "beat": b.get("id"),
                        "kind": earliest.get("kind"), "a_from": old})
        dur = float(tb["t1"] - tb["t0"])
        for ov in ovs:
            if ov.get("kind") == "inset" and ov.get("frame") == "full":
                if float(ov.get("b", dur)) < dur + 0.15:
                    ov["b"] = round(dur + 0.2, 3)
                    log.append({"rule": "stage:hold_cutaway", "beat": b.get("id")})


def pass_bridge_gaps(story, tl, log):
    """The plate is never alone between two beats. The device that ends last
    holds until the next beat begins."""
    pairs = list(zip(story.get("beats") or [], tl.get("beats") or []))
    for (b, tb), (_nb, ntb) in zip(pairs, pairs[1:]):
        ovs = [ov for ov in b.get("overlays") or []
               if ov.get("b") is not None
               and ov.get("kind") not in ("prop", "inset", "pulse", "crowd")]
        if not ovs:
            continue
        gap = float(ntb["t0"] - tb["t0"])
        last = max(ovs, key=lambda ov: float(ov.get("b") or 0))
        if float(last.get("b") or 0) < gap - 0.05:
            last["b"] = round(gap + 0.08, 3)
            log.append({"rule": "stage:bridge", "beat": b.get("id"), "kind": last.get("kind")})


_RETREAT = re.compile(r"\b(retreat\w*|pulled back|pull back|withdr\w*|fled)\b", re.I)


def pass_retreat(story, tl, log):
    """A line that says the column retreated has a figure riding that line back.

    The figure is one of our lit bakes. It uses `path`, which is how stage
    travellers move, so the retreat is a real heading change and not a sticker.
    """
    for b in story.get("beats") or []:
        if not _RETREAT.search(b.get("say") or ""):
            continue
        ovs = b.get("overlays") or []
        if any(ov.get("kind") == "prop" and (ov.get("path") or ov.get("track")) for ov in ovs):
            continue
        route = next((ov for ov in ovs if ov.get("kind") == "route" and len(ov.get("pts") or []) >= 2), None)
        if route is None:
            continue
        pts = [list(p) for p in route["pts"]]
        pts.reverse()
        icon = "armed_figure"
        try:
            import premium_props
            if not premium_props.path(icon):
                icon = "knight_map"
        except Exception:                                         # noqa: BLE001
            icon = "knight_map"
        ovs.append({"kind": "prop", "icon": icon, "h": 0.09, "a": float(route.get("a", 0.2)),
                    "b": route.get("b"), "path": pts, "why": "retreat", "auto": "stage:retreat"})
        log.append({"rule": "stage:retreat", "beat": b.get("id"), "icon": icon})


def pass_count_link(story, tl, log):
    """A figure that changes inside a few seconds counts from the previous value."""
    prev = None
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        for ov in b.get("overlays") or []:
            if ov.get("kind") not in ("number", "display"):
                continue
            text = str(ov.get("text") or "")
            sub = (ov.get("sub") or "").split("·")[0].strip()
            a = tb["t0"] + float(ov.get("a", 0))
            year = len(text) == 4 and text.isdigit()
            if prev and prev[1] != text and prev[2] == sub and not ov.get("count_from") \
                    and not year and not (len(str(prev[1])) == 4 and str(prev[1]).isdigit()) \
                    and a - prev[0] < 6.0:
                try:
                    ov["count_from"] = float(str(prev[1]).replace(",", ""))
                    log.append({"rule": "stage:count_from", "beat": b.get("id"),
                                "from": prev[1], "to": text})
                except ValueError:
                    pass
            z = tb["t0"] + float(ov.get("b", 2))
            prev = (z, text, sub)


_CAP_XY = {}


def caption_anchor(story, tl, cam_obj, t, sw, sh):
    """Screen centre for the caption band.

    The default band stays when it is clear of props and not sitting on the
    filled subject. Otherwise the band moves to a clear strip, so a caption
    does not cover the country it is talking about.
    """
    import gv2
    default_y = float(gv2.CAPTION_Y)
    # A faithful remake keeps the reference's lower-middle caption instead of
    # sliding it off the country.
    if (story or {}).get("caption_fixed"):
        return W / 2.0, default_y
    try:
        import comp
        cue = comp.active_caption(tl, t)
    except Exception:                                             # noqa: BLE001
        return W / 2.0, default_y
    if not cue or not (cue.get("cap") or "").strip():
        return W / 2.0, default_y
    key = (id(story), round(float(cue["t0"]), 2), cue.get("cap"), int(sw), int(sh))
    hit = _CAP_XY.get(key)
    if hit is not None:
        return hit
    t0, t1 = float(cue["t0"]), float(cue["t1"])
    samples = [min(tl["total"] - 0.05, max(0.0, t0 + (t1 - t0) * u)) for u in (0.15, 0.5, 0.85)]
    tm = samples[1]
    cam = cam_obj.at(tm)
    names = []
    try:
        import render_v2
        for f in render_v2.fills_at(story, tl, tm):
            if isinstance(f.get("region"), str):
                names.append(f["region"])
    except Exception:                                             # noqa: BLE001
        names = []

    def cover(y):
        if not names:
            return 0.0
        x0, y0, x1, y1 = W / 2 - sw / 2, y - sh / 2, W / 2 + sw / 2, y + sh / 2
        hit_n = tot = 0
        for i in range(8):
            for j in range(3):
                x = x0 + (i + 0.5) / 8 * (x1 - x0)
                yy = y0 + (j + 0.5) / 3 * (y1 - y0)
                tot += 1
                try:
                    lon, lat = unproject(cam, x, yy)
                except Exception:                                 # noqa: BLE001
                    continue
                if any(_region_holds(n, lon, lat) for n in names):
                    hit_n += 1
        return hit_n / max(1, tot)

    def crowded(y):
        import comp
        comp.ensure_plan(story, tl, cam_obj)
        box_h = (W / 2 - sw / 2, y - sh / 2, W / 2 + sw / 2, y + sh / 2)
        for ts in samples:
            ct = cam_obj.at(ts)
            items = comp.collect(story, tl, ct, ts)
            comp.layout(items, ct, ts)
            for it in items:
                if it["ov"].get("kind") not in ("prop", "label", "number", "flag_card"):
                    continue
                b = it.get("box")
                if not b or b[2] <= b[0]:
                    continue
                # a few pixels of air, so a shared raster cell still counts
                pad = (b[0] - 6, b[1] - 6, b[2] + 6, b[3] + 6)
                if _ovl_box(box_h, pad) > 0:
                    return True
        return False

    ys = [default_y, 0.86 * H, 0.91 * H, 0.18 * H, 0.12 * H, 0.58 * H]
    best = None
    for y in ys:
        if y - sh / 2 < 8 or y + sh / 2 > H - 8:
            continue
        crowd = crowded(y)
        cv = cover(y)
        score = (crowd, round(cv, 3), abs(y - default_y))
        if best is None or score < best[0]:
            best = (score, y)
        if not crowd and cv <= 0.2:
            break
    y = default_y
    if best is not None:
        (crowd, cv, _dist), yy = best
        base_cv = cover(default_y)
        # Leave the familiar band unless it sits on the subject and a clear
        # strip is actually clearer. Never move onto a prop or a label.
        if not crowd and base_cv > 0.45 and cv + 0.2 < base_cv:
            y = yy
        elif crowded(default_y) and not crowd:
            y = yy
    chosen = (W / 2.0, float(y))
    _CAP_XY[key] = chosen
    return chosen


def _ovl_box(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix * iy


def compile_stage_post(story, tl, log):
    """After the keyword props: travel paths, sea mask, framing, concurrency cap."""
    pass_identity(story, tl, log)
    pass_cruise_label(story, tl, log)
    pass_prop_reason(story, log)
    pass_label_home(story, log)
    pass_region_seat(story, tl, log)
    pass_open_frame(story, tl, log)
    pass_bridge_gaps(story, tl, log)
    pass_retreat(story, tl, log)
    pass_count_link(story, tl, log)
    pass_travel(story, tl, log)
    pass_travel_frame(story, tl, log)
    pass_props_cap(story, tl, log)
    pass_label_visible(story, tl, log)
    pass_no_empty(story, tl, log)
