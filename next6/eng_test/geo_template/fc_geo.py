"""fc_geo — shared geo math for FlipCut episodes (replaces the per-episode copies of _catmull / dest / hav / km / V / _sc).
All functions are pure and deterministic, so results are bit-identical to the old inline versions."""
import math, numpy as np, skia
import gt
from gt import M, W

R_E = 6371.0

def catmull(pts, n_seg=8):
    """Catmull-Rom spline through pts (lon,lat); n_seg samples per span; endpoints duplicated (same as the old `_catmull`)."""
    out = []
    P = [pts[0]] + list(pts) + [pts[-1]]
    for i in range(len(P) - 3):
        p0, p1, p2, p3 = [np.array(x, dtype=float) for x in P[i:i + 4]]
        for k in range(n_seg):
            t = k / float(n_seg); t2, t3 = t * t, t * t * t
            q = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            out.append((float(q[0]), float(q[1])))
    out.append((float(pts[-1][0]), float(pts[-1][1])))
    return out

def dest(p, brg, d):
    """great-circle destination from p=(lon,lat), bearing deg, distance km."""
    la1, lo1, bb = math.radians(p[1]), math.radians(p[0]), math.radians(brg); dd = d / R_E
    la2 = math.asin(math.sin(la1) * math.cos(dd) + math.cos(la1) * math.sin(dd) * math.cos(bb))
    lo2 = lo1 + math.atan2(math.sin(bb) * math.sin(dd) * math.cos(la1), math.cos(dd) - math.sin(la1) * math.sin(la2))
    return (math.degrees(lo2), math.degrees(la2))

def hav(p, q):
    """haversine distance km between (lon,lat) points."""
    la1, la2 = math.radians(p[1]), math.radians(q[1]); dl = math.radians(q[0] - p[0])
    return 2 * R_E * math.asin(math.sqrt(math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dl / 2) ** 2))

def km(k, lat=15.0):
    """screen scale for a frame that is `k` km wide at latitude `lat`."""
    return W * 6371.0 * math.cos(math.radians(lat)) / k

def V(lon, lat, k):
    """camera view centred on (lon,lat), k km wide."""
    return M.mview(lon, lat, km(k, lat))

def sc(view, p):
    return gt.scr(view, *p)

def screen_path(view, pts):
    """open skia.Path through geo points (lon,lat) in screen space."""
    xy = [gt.scr(view, *p) for p in pts]
    pa = skia.Path(); pa.moveTo(*xy[0])
    for q in xy[1:]: pa.lineTo(*q)
    return pa

def iso_rings(iso, lon=None, lat=None):
    """country rings from Natural Earth (M.BYISO), optionally filtered by ring-centroid lon/lat window (open interval)."""
    out = []
    for r in M.BYISO[iso]["rings"]:
        a = np.asarray(r); mx, my = a[:, 0].mean(), a[:, 1].mean()
        if lon and not (lon[0] < mx < lon[1]): continue
        if lat and not (lat[0] < my < lat[1]): continue
        out.append(a)
    return out
