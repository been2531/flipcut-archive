"""Sea-routing: keep Flow paths over water instead of raw great-circles over land.

Ocean mask is sampled from the Natural Earth + GEBCO basemap already used
by the factory (no new dataset). Short hops (< ~300 km) and painted canals
(Suez, Panama) are allowed so lock-to-lock segments stay on the map.
"""
from __future__ import annotations
import heapq, math, os
import numpy as np
from PIL import Image
from .core import (MERC_CACHE, MERC_W, BM_EQ, build_mercator, wx, wy, lat_of,
                   great_circle, polyline_len)

STEP = 0.25  # degrees — coast-following routes (was 1.5, jagged)
LAT_MIN, LAT_MAX = -70.0, 75.0
CACHE = '/tmp/ggt_factory_ocean_0p25deg.npy'
_GRID = None
_PATH_MEMO = {}
_MERC_ARR = None
_MASK_CACHE = {}

# Thin canals that a 1.5° ocean mask would miss
WATERWAYS = [
    # Suez Canal ~32.35E, 29.9N → 31.3N
    *[(32.35, 29.7 + i * 0.25) for i in range(9)],
    # Panama
    *[(-79.7 + i * 0.15, 9.1) for i in range(6)],
]


def _ocean_from_rgb(r, g, b):
    return (b > r + 8) & (b > g - 8) & (b > 35)


def _grid():
    global _GRID
    if _GRID is not None:
        return _GRID
    lons = np.arange(-180.0, 180.0, STEP)
    lats = np.arange(LAT_MIN, LAT_MAX + STEP * 0.5, STEP)
    path = CACHE
    if os.path.exists(path):
        ocean = np.load(path)
        if ocean.shape == (len(lats), len(lons)):
            _GRID = dict(lons=lons, lats=lats, ocean=ocean)
            return _GRID
    merc = build_mercator()
    arr = np.asarray(merc)
    # sample grid centres
    xx = np.clip(((lons + 180.0) / 360.0 * MERC_W).astype(np.int32), 0, MERC_W - 1)
    yy = []
    for la in lats:
        yy.append(int(np.clip(wy(la), 0, MERC_W - 1)))
    yy = np.array(yy, np.int32)
    pix = arr[yy[:, None], xx[None, :]]
    r = pix[:, :, 0].astype(np.int16)
    g = pix[:, :, 1].astype(np.int16)
    b = pix[:, :, 2].astype(np.int16)
    ocean = _ocean_from_rgb(r, g, b)
    for lo, la in WATERWAYS:
        i, j = _idx(lo, la, lons, lats)
        if i is not None:
            ocean[j, i] = True
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < ocean.shape[0] and 0 <= ii < ocean.shape[1]:
                        ocean[jj, ii] = True
    np.save(path, ocean)
    _GRID = dict(lons=lons, lats=lats, ocean=ocean)
    return _GRID


def _idx(lon, lat, lons=None, lats=None):
    g = _GRID or {}
    lons = lons if lons is not None else g.get('lons')
    lats = lats if lats is not None else g.get('lats')
    if lons is None:
        return None, None
    i = int(round((lon + 180.0) / STEP))
    j = int(round((lat - LAT_MIN) / STEP))
    if not (0 <= i < len(lons) and 0 <= j < len(lats)):
        return None, None
    return i, j


def is_ocean(lon, lat):
    g = _grid()
    i, j = _idx(lon, lat, g['lons'], g['lats'])
    if i is None:
        return False
    return bool(g['ocean'][j, i])


def land_fraction(lls, samples=24):
    if len(lls) < 2:
        return 0.0
    # resample along path
    pts = []
    for a, b in zip(lls, lls[1:]):
        pts.extend(great_circle(a[0], a[1], b[0], b[1], n=max(2, samples // max(1, len(lls) - 1)))[:-1])
    pts.append(lls[-1])
    n = max(1, len(pts))
    wet = sum(1 for lo, la in pts if is_ocean(lo, la))
    return 1.0 - wet / n


def _snap_ocean(lon, lat, max_r=8):
    g = _grid()
    i0, j0 = _idx(lon, lat, g['lons'], g['lats'])
    if i0 is None:
        return lon, lat
    ocean = g['ocean']
    if ocean[j0, i0]:
        return float(g['lons'][i0]), float(g['lats'][j0])
    H, W = ocean.shape
    best = None
    for r in range(1, int(max_r / STEP) + 3):
        for dj in range(-r, r + 1):
            for di in range(-r, r + 1):
                if abs(di) != r and abs(dj) != r:
                    continue
                jj, ii = j0 + dj, (i0 + di) % W
                if not (0 <= jj < H):
                    continue
                if ocean[jj, ii]:
                    d = dj * dj + di * di
                    if best is None or d < best[0]:
                        best = (d, float(g['lons'][ii]), float(g['lats'][jj]))
        if best:
            return best[1], best[2]
    return lon, lat


def _haversine(a, b):
    lo1, la1 = math.radians(a[0]), math.radians(a[1])
    lo2, la2 = math.radians(b[0]), math.radians(b[1])
    dlo, dla = lo2 - lo1, la2 - la1
    s = math.sin(dla / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlo / 2) ** 2
    return 2 * 6371.0 * math.asin(min(1.0, math.sqrt(s)))


def sea_path(lon1, lat1, lon2, lat2, n_seg=20):
    """Great-circle if it stays over water (or is a short canal hop); otherwise A* on the ocean grid."""
    key = (round(lon1, 2), round(lat1, 2), round(lon2, 2), round(lat2, 2))
    if key in _PATH_MEMO:
        return list(_PATH_MEMO[key])
    gc = great_circle(lon1, lat1, lon2, lat2, n=n_seg)
    dist = _haversine((lon1, lat1), (lon2, lat2))
    frac = land_fraction(gc, samples=28)
    if frac <= 0.10 or dist < 320:
        _PATH_MEMO[key] = gc
        return gc
    g = _grid()
    ocean, lons, lats = g['ocean'], g['lons'], g['lats']
    H, W = ocean.shape
    s = _snap_ocean(lon1, lat1)
    e = _snap_ocean(lon2, lat2)
    si, sj = _idx(s[0], s[1], lons, lats)
    ei, ej = _idx(e[0], e[1], lons, lats)
    if si is None or ei is None:
        _PATH_MEMO[key] = gc
        return gc
    # A*
    start, goal = (si, sj), (ei, ej)
    def heur(i, j):
        return _haversine((lons[i], lats[j]), (lons[ei], lats[ej]))
    frontier = [(heur(*start), 0.0, start, None)]
    came = {}
    cost = {start: 0.0}
    found = False
    neigh = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    guard = 0
    while frontier and guard < 40000:
        guard += 1
        _f, gcost, node, parent = heapq.heappop(frontier)
        if node in came:
            continue
        came[node] = parent
        if node == goal:
            found = True
            break
        i, j = node
        for di, dj in neigh:
            ni, nj = (i + di) % W, j + dj
            if not (0 <= nj < H) or not ocean[nj, ni]:
                continue
            step = _haversine((lons[i], lats[j]), (lons[ni], lats[nj]))
            # diagonal slightly longer already via haversine
            ng = gcost + step
            nxt = (ni, nj)
            if ng < cost.get(nxt, 1e18):
                cost[nxt] = ng
                heapq.heappush(frontier, (ng + heur(ni, nj), ng, nxt, node))
    if not found:
        _PATH_MEMO[key] = gc
        return gc
    chain = []
    n = goal
    while n is not None:
        i, j = n
        chain.append((float(lons[i]), float(lats[j])))
        n = came.get(n)
    chain.reverse()
    # include true endpoints; only GC-fill hops that stay wet (avoid cape-cutting)
    path = [(lon1, lat1)]
    if chain:
        path.append(chain[0])
        for a, b in zip(chain, chain[1:]):
            hop = great_circle(a[0], a[1], b[0], b[1], n=4)
            if land_fraction(hop, samples=6) <= 0.20:
                path.extend(hop[1:])
            else:
                path.append(b)
    path.append((lon2, lat2))
    _PATH_MEMO[key] = path
    return path


def _bearing(a, b):
    lo1, la1 = math.radians(a[0]), math.radians(a[1])
    lo2, la2 = math.radians(b[0]), math.radians(b[1])
    dlo = lo2 - lo1
    x = math.sin(dlo) * math.cos(la2)
    y = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dlo)
    return math.atan2(x, y)


def _turn_deg(a, b, c):
    d = abs(math.degrees(_bearing(b, c) - _bearing(a, b)))
    return min(d, 360.0 - d)


def path_max_turn_per_km(path):
    """Worst vertex turn (degrees) / mean adjacent segment length (km)."""
    worst = 0.0
    for i in range(1, len(path) - 1):
        turn = _turn_deg(path[i - 1], path[i], path[i + 1])
        km = 0.5 * (_haversine(path[i - 1], path[i]) + _haversine(path[i], path[i + 1]))
        worst = max(worst, turn / max(km, 1.0))
    return worst


def smooth_sea_path(path, iterations=3):
    """Chaikin corner-cutting that refuses to cut inland (coast-buffer check)."""
    if not path or len(path) < 3:
        return list(path or [])
    orig = [(float(a), float(b)) for a, b in path]
    orig_land = land_fraction(orig, samples=min(80, max(20, len(orig))))
    pts = orig
    for _ in range(max(1, int(iterations))):
        nxt = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            nxt.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            nxt.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        nxt.append(pts[-1])
        pts = nxt
    cleaned = [pts[0]]
    for lo, la in pts[1:-1]:
        if not is_ocean(lo, la):
            slo, sla = _snap_ocean(lo, la, max_r=1.2)
            if _haversine((lo, la), (slo, sla)) > 80:
                continue
            lo, la = slo, sla
            if not is_ocean(lo, la):
                continue
        cleaned.append((float(lo), float(la)))
    cleaned.append(pts[-1])
    # min spacing ~10 km so residual stairs do not register as hairpins
    spaced = [cleaned[0]]
    for p in cleaned[1:]:
        if _haversine(spaced[-1], p) < 10.0:
            continue
        spaced.append(p)
    if _haversine(spaced[-1], cleaned[-1]) > 0.5:
        spaced.append(cleaned[-1])
    # despike: drop a vertex whose turn is sharp and whose legs are short,
    # when the shortcut stays over water (coast-buffer preserving)
    pts = spaced
    changed = True
    guard = 0
    while changed and guard < 8:
        changed = False
        guard += 1
        nxt = [pts[0]]
        i = 1
        while i < len(pts) - 1:
            turn = _turn_deg(pts[i - 1], pts[i], pts[i + 1])
            d_in = _haversine(pts[i - 1], pts[i])
            d_out = _haversine(pts[i], pts[i + 1])
            if turn > 40.0 and d_in < 40.0 and d_out < 40.0:
                hop = [pts[i - 1], pts[i + 1]]
                if land_fraction(hop, samples=5) <= 0.20:
                    # skip this vertex
                    i += 1
                    changed = True
                    continue
            nxt.append(pts[i])
            i += 1
        nxt.append(pts[-1])
        pts = nxt
    out = pts
    if len(out) < 3:
        return orig
    new_land = land_fraction(out, samples=min(80, max(20, len(out))))
    if new_land > orig_land + 0.02:
        return orig
    return out


def sea_chain(lls, n_seg=20):
    path = []
    for a, b in zip(lls, lls[1:]):
        seg = sea_path(a[0], a[1], b[0], b[1], n_seg=n_seg)
        if path:
            path.extend(seg[1:])
        else:
            path.extend(seg)
    raw = path or list(lls)
    return smooth_sea_path(raw)


def is_ocean_arr(lons, lats):
    """Vectorized ocean test. lons/lats are numpy arrays of the same shape."""
    g = _grid()
    i = np.round((np.asarray(lons) + 180.0) / STEP).astype(np.int32)
    j = np.round((np.asarray(lats) - LAT_MIN) / STEP).astype(np.int32)
    ii = np.clip(i, 0, len(g['lons']) - 1)
    jj = np.clip(j, 0, len(g['lats']) - 1)
    valid = (i >= 0) & (i < len(g['lons'])) & (j >= 0) & (j < len(g['lats']))
    out = np.zeros(np.shape(lons), dtype=bool)
    out[valid] = g['ocean'][jj[valid], ii[valid]]
    return out


def is_ocean_fine(lon, lat):
    """Ocean test at live merc resolution (matches the rendered plate).

    The 0.25° A* grid is too coarse for the Red Sea (~20–30 km wide) and
    would flag a valid centreline as land. Sample the bound merc in *its*
    native width so a leftover 4096 plate cannot be indexed with 21248
    wx() coordinates (that scramble made sea look like land). If nothing
    is bound, fall back to the coarse geographic grid.
    """
    if _MERC_ARR is None:
        return is_ocean(lon, lat)
    from .core import wx, wy
    merc = _MERC_ARR
    h, w = merc.shape[:2]
    x = int(round(wx(float(lon), wp=w))) % w
    y = int(np.clip(round(wy(float(lat), wp=w)), 0, h - 1))
    pix = merc[y, x]
    return bool(_ocean_from_rgb(int(pix[0]), int(pix[1]), int(pix[2])))


def set_ocean_merc(merc):
    """Bind the live episode merc so screen_ocean_mask indexes the same space as Cam."""
    global _MERC_ARR, _MASK_CACHE
    _MERC_ARR = np.asarray(merc)
    _MASK_CACHE.clear()


def screen_ocean_mask(cam, scale=0.5):
    """Boolean ocean mask at (H*scale) x (W*scale), sampled from the basemap
    (not the 1.5° A* grid — that painted square clip edges on close-ups)."""
    from .core import W, H, MERC_W, MERC_SIZE, build_mercator
    global _MERC_ARR, _MASK_CACHE
    from .core import axis_k as _axis_k
    _kx, _ky = _axis_k(cam)
    size = int(MERC_SIZE.get())
    key = (round(getattr(cam, 'Xc', 0), 1), round(getattr(cam, 'Yc', 0), 1),
           round(getattr(cam, 'k', 0), 5), round(_kx, 5), round(_ky, 5),
           round(getattr(cam, 'rot', 0), 2), float(scale), size)
    hit = _MASK_CACHE.get(key)
    if hit is not None:
        return hit
    hw, hh = int(W * scale), int(H * scale)
    # A regional plate carries the real coastline (NE 10m) at this scale; the
    # 4096 px world plate classified Wolmido as open sea. Prefer the plate.
    try:
        from .basemap_region import maybe_region_crop
        _plat = maybe_region_crop(cam)
    except Exception:                                            # noqa: BLE001
        _plat = None
    if _plat is not None:
        small = _plat if _plat.size == (hw, hh) else _plat.resize((hw, hh), Image.BILINEAR)
        px = np.asarray(small).astype(np.int16)
        mask = _ocean_from_rgb(px[:, :, 0], px[:, :, 1], px[:, :, 2])
        if len(_MASK_CACHE) > 12:
            _MASK_CACHE.clear()
        _MASK_CACHE[key] = mask
        return mask
    if _MERC_ARR is None or int(_MERC_ARR.shape[1]) != size:
        # Must match live merc width: cam.Xc / axis_k live in MERC_SIZE space.
        # Using the harvest 4096 merc here tiles false ocean columns onto land
        # (pale vertical bands once ColorGrade applies sea_tint).
        cache = f'/tmp/ggt_factory_merc_{size}_oceanmask.jpg'
        _MERC_ARR = np.asarray(build_mercator(size=size, cache=cache))
        _MASK_CACHE.clear()
    merc = _MERC_ARR
    xs = (np.arange(hw) + 0.5) / scale
    ys = (np.arange(hh) + 0.5) / scale
    XX, YY = np.meshgrid(xs, ys)
    if abs(cam.rot) > 1e-4:
        cx, cy = W / 2.0, H / 2.0
        a = -np.radians(cam.rot)
        dx, dy = XX - cx, YY - cy
        XX = cx + dx * np.cos(a) - dy * np.sin(a)
        YY = cy + dx * np.sin(a) + dy * np.cos(a)
    X = cam.Xc + (XX - W / 2.0) * _kx
    Y = cam.Yc + (YY - H / 2.0) * _ky
    ix = np.mod(np.round(X).astype(np.int64), merc.shape[1]).astype(np.int32)
    iy = np.clip(np.round(Y).astype(np.int32), 0, merc.shape[0] - 1)
    pix = merc[iy, ix]
    r = pix[:, :, 0].astype(np.int16)
    g = pix[:, :, 1].astype(np.int16)
    b = pix[:, :, 2].astype(np.int16)
    mask = _ocean_from_rgb(r, g, b)
    if len(_MASK_CACHE) > 12:
        _MASK_CACHE.clear()
    _MASK_CACHE[key] = mask
    return mask


# ---------------------------------------------------------------------------
# Offshore clearance: a thick (12 px + glow) cable drawn on a coast-hugging
# centreline reads as "on land" at continental zoom (1536 t=29.7 Cape detour).
# Push interior vertices out to a clearance, ramped down near the landings.
# ---------------------------------------------------------------------------

_EDT = None


def _edt():
    """Nearest-land index for every 0.25° ocean cell (same basemap mask as A*)."""
    global _EDT
    if _EDT is None:
        from scipy.ndimage import distance_transform_edt
        g = _grid()
        _, idx = distance_transform_edt(g['ocean'], return_indices=True)
        _EDT = idx
    return _EDT


def land_dist_km(lon, lat):
    """(km to nearest basemap land, nearest land (lon, lat)). 0 on land."""
    g = _grid()
    i, j = _idx(float(lon), float(lat), g['lons'], g['lats'])
    if i is None:
        return float('inf'), None
    if not g['ocean'][j, i]:
        return 0.0, (float(lon), float(lat))
    idx = _edt()
    jj, ii = int(idx[0, j, i]), int(idx[1, j, i])
    q = (float(g['lons'][ii]), float(g['lats'][jj]))
    # cell centre → coast is ~half a cell closer than the land cell centre
    return max(0.0, _haversine((float(lon), float(lat)), q) - 0.5 * STEP * 111.0), q


def push_offshore(path, clear_km=110.0, ramp=0.5):
    """Move interior vertices away from the nearest coast until clear_km.

    Clearance ramps to 0 at the landings (lim = ramp × distance to the nearer
    endpoint) so cables still come ashore at their cities. A vertex only moves
    if the move strictly increases its coast distance, so narrow seas (Red Sea,
    Bab-el-Mandeb) centre instead of jumping onto the opposite shore.
    """
    if not path or len(path) < 3:
        return list(path or [])
    a, b = tuple(path[0]), tuple(path[-1])
    out = [a]
    for p in path[1:-1]:
        p = (float(p[0]), float(p[1]))
        lim = min(float(clear_km), ramp * min(_haversine(p, a), _haversine(p, b)))
        if lim < 8.0:
            out.append(p)
            continue
        d, q = land_dist_km(*p)
        if d >= lim or q is None:
            out.append(p)
            continue
        kx = 111.32 * max(0.2, math.cos(math.radians(p[1])))
        vx, vy = (p[0] - q[0]) * kx, (p[1] - q[1]) * 111.32
        n = math.hypot(vx, vy)
        if n < 1e-6:
            out.append(p)
            continue
        ux, uy = vx / n, vy / n
        best, bestd = p, d
        need = lim - d
        for k in range(1, 13):
            s = need * k / 8.0
            c = (p[0] + ux * s / kx, p[1] + uy * s / 111.32)
            dc, _ = land_dist_km(*c)
            if dc > bestd + 1e-6:
                best, bestd = c, dc
            if dc >= lim:
                break
        out.append(best)
    out.append(b)
    # resample to ~15 km spacing, then low-pass so pushed vertices on the
    # 0.25° grid do not zig-zag or hook (Gulf of Suez mouth); never onto land
    dense = [out[0]]
    for p, q in zip(out, out[1:]):
        n = max(1, int(_haversine(p, q) / 15.0))
        for k in range(1, n + 1):
            dense.append((p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n))
    for _ in range(6):
        nxt = [dense[0]]
        for i in range(1, len(dense) - 1):
            c = (0.25 * dense[i - 1][0] + 0.5 * dense[i][0] + 0.25 * dense[i + 1][0],
                 0.25 * dense[i - 1][1] + 0.5 * dense[i][1] + 0.25 * dense[i + 1][1])
            nxt.append(c if is_ocean(*c) or not is_ocean(*dense[i]) else dense[i])
        nxt.append(dense[-1])
        dense = nxt
    out = dense
    # light Chaikin pass so the pushed vertices do not zig-zag; keep endpoints
    sm = [out[0]]
    for p, q in zip(out, out[1:]):
        sm.append((0.75 * p[0] + 0.25 * q[0], 0.75 * p[1] + 0.25 * q[1]))
        sm.append((0.25 * p[0] + 0.75 * q[0], 0.25 * p[1] + 0.75 * q[1]))
    sm.append(out[-1])
    keep = [sm[0]]
    for p in sm[1:-1]:
        if land_dist_km(*p)[0] <= 0.0:
            continue
        if _haversine(keep[-1], p) < 10.0:
            continue
        keep.append(p)
    keep.append(sm[-1])
    return keep


_DIST_KM = None


def _dist_km_grid():
    """Approx km from each ocean cell to the nearest basemap land cell."""
    global _DIST_KM
    if _DIST_KM is None:
        from scipy.ndimage import distance_transform_edt
        g = _grid()
        coslat = np.cos(np.radians(g['lats']))[:, None]
        # anisotropic cells: lon step shrinks with latitude; use the mean row scale
        d = distance_transform_edt(g['ocean'], sampling=(1.0, float(np.mean(coslat))))
        _DIST_KM = d * STEP * 111.0
    return _DIST_KM


def sea_path_clear(lon1, lat1, lon2, lat2, clear_km=110.0):
    """A* over the 0.25° ocean grid with a coast-clearance cost.

    Each step costs km × (1 + 4·max(0, 1 − d/clear)), so the route keeps
    ≥ clear_km offshore where the sea allows and centres in narrow seas
    (Red Sea, Gibraltar) instead of hugging one coast. Smoothed afterwards
    with the land-safe Chaikin pass.
    """
    key = ('clear', round(lon1, 2), round(lat1, 2), round(lon2, 2), round(lat2, 2), round(clear_km))
    if key in _PATH_MEMO:
        return list(_PATH_MEMO[key])
    g = _grid()
    ocean, lons, lats = g['ocean'], g['lons'], g['lats']
    dist = _dist_km_grid()
    Hh, Ww = ocean.shape
    s = _snap_ocean(lon1, lat1)
    e = _snap_ocean(lon2, lat2)
    si, sj = _idx(s[0], s[1], lons, lats)
    ei, ej = _idx(e[0], e[1], lons, lats)
    if si is None or ei is None:
        return sea_path(lon1, lat1, lon2, lat2)
    start, goal = (si, sj), (ei, ej)

    def heur(i, j):
        return _haversine((lons[i], lats[j]), (lons[ei], lats[ej]))

    frontier = [(heur(*start), 0.0, start, None)]
    came, cost = {}, {start: 0.0}
    neigh = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]
    found, guard = False, 0
    cl = max(1.0, float(clear_km))
    while frontier and guard < 600000:
        guard += 1
        _f, gc_, node, parent = heapq.heappop(frontier)
        if node in came:
            continue
        came[node] = parent
        if node == goal:
            found = True
            break
        i, j = node
        for di, dj in neigh:
            ni, nj = (i + di) % Ww, j + dj
            if not (0 <= nj < Hh) or not ocean[nj, ni]:
                continue
            step = _haversine((lons[i], lats[j]), (lons[ni], lats[nj]))
            pen = 1.0 + 4.0 * max(0.0, 1.0 - float(dist[nj, ni]) / cl)
            ng = gc_ + step * pen
            nxt = (ni, nj)
            if ng < cost.get(nxt, 1e18):
                cost[nxt] = ng
                heapq.heappush(frontier, (ng + heur(ni, nj), ng, nxt, node))
    if not found:
        return sea_path(lon1, lat1, lon2, lat2)
    chain, n = [], goal
    while n is not None:
        chain.append((float(lons[n[0]]), float(lats[n[1]])))
        n = came.get(n)
    chain.reverse()
    # thin the staircase: keep every 3rd cell, then land-safe smoothing
    thin = chain[::3]
    if thin[-1] != chain[-1]:
        thin.append(chain[-1])
    path = [(float(lon1), float(lat1))] + thin + [(float(lon2), float(lat2))]
    path = smooth_sea_path(path, iterations=3)
    _PATH_MEMO[key] = path
    return path


def sea_chain_clear(lls, clear_km=110.0):
    path = []
    for a, b in zip(lls, lls[1:]):
        seg = sea_path_clear(a[0], a[1], b[0], b[1], clear_km=clear_km)
        path.extend(seg[1:] if path else seg)
    return path or list(lls)
