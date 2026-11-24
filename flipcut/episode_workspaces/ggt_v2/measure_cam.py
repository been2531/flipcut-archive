"""Measure the reference camera (lon0, lat0, hd) from a region fill's bbox."""
import math
import sys

import cv2
import numpy as np
from PIL import Image

W, H = 720, 1280

GEO = {
    "England": (-5.72, 1.77, 49.86, 55.81),
    "Scotland": (-8.65, -0.72, 54.63, 60.86),
    "Wales": (-5.30, -2.65, 51.37, 53.43),
    "Northern Ireland": (-8.16, -5.43, 54.02, 55.32),
    "Ireland": (-10.48, -5.99, 51.42, 55.39),
    "United Kingdom": (-8.65, 1.77, 49.86, 60.86),
}

COL = {
    "red": lambda r, g, b: (r > 110) & (g < 95) & (b < 95) & (r - g > 60) & (r - b > 60),
    "blue": lambda r, g, b: (b > 110) & (b - r > 50) & (b - g > 30),
    "green": lambda r, g, b: (g > 90) & (g - r > 30) & (g - b > 30),
    "orange": lambda r, g, b: (r > 140) & (g > 85) & (g < 180) & (b < 95) & (r - b > 80) & (g - b > 40),
    "pink": lambda r, g, b: (r > 200) & (r < 250) & (b > 160) & (b < 220) & (g > 160) & (g < 215) & (r - b > 15) & (r - b < 60),
}


def mercy(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def solve(name, x0, y0, x1, y1):
    lon_a, lon_b, lat_a, lat_b = GEO[name]
    d_wy = mercy(lat_a) - mercy(lat_b)          # top minus bottom (>0)
    k = d_wy / max(1e-6, (y1 - y0))
    wy_c = (mercy(lat_a) + mercy(lat_b)) / 2
    yc = (y0 + y1) / 2
    wy0 = wy_c - (yc - H / 2) * k
    lat0 = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * wy0))))
    lon_c = (lon_a + lon_b) / 2
    xc = (x0 + x1) / 2
    lon0 = lon_c - 360.0 * (xc - W / 2) * k
    ppdl = 1 / max(0.08, math.cos(math.radians(lat0)))
    hd = 360.0 * k * H / ppdl
    return lon0, lat0, hd


def bbox(path, col, minpix=1200, pick=0, union=False):
    a = np.asarray(Image.open(path).convert("RGB")).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = COL[col](r, g, b)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    comps = sorted([(stats[i][4], *stats[i][:4]) for i in range(1, n) if stats[i][4] >= minpix], reverse=True)
    if not comps:
        return None
    if union:
        xs = [c[1] for c in comps]; ys = [c[2] for c in comps]
        xe = [c[1] + c[3] for c in comps]; ye = [c[2] + c[4] for c in comps]
        return min(xs), min(ys), max(xe), max(ye)
    area, x, y, w, h = comps[pick]
    return x, y, x + w, y + h


if __name__ == "__main__":
    t = sys.argv[1]
    name = sys.argv[2]
    col = sys.argv[3]
    bb = bbox(f"/workspace/work/ggt_v2/ref_stills/t{t}.jpg", col, union=(len(sys.argv) > 4))
    if not bb:
        print(t, "no", col, "fill")
    else:
        lon, lat, hd = solve(name, *bb)
        print(f"{t} {name:16s} {col:6s} bbox={bb} -> lon {lon:6.2f} lat {lat:6.2f} hd {hd:5.2f}")
