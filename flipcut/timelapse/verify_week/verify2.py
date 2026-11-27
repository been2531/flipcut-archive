#!/usr/bin/env python3
"""Second feasibility pass: treaty-line episodes (Mexico) and the
antimeridian case (USSR). Prints areas that can be checked against
published figures."""
from __future__ import annotations
import sys, json
sys.path.insert(0, ".")
from verify import (DATA, OUT, Cam, sph_area, clean, hb, cs, cs_rows, verts,
                    patches_of, draw_cut, PAPER, sbox)
from shapely.geometry import Polygon, MultiPolygon, LineString, box as sbox2
from shapely.ops import unary_union, split, transform

# ---------------------------------------------------------------- Mexico 1848
# Treaty of Guadalupe Hidalgo, Art. V (Avalon Project text), anchors only.
RIO_GRANDE = [
    (-97.15, 25.96), (-97.55, 26.05), (-99.10, 26.40), (-99.50, 27.50),
    (-99.85, 27.95), (-100.35, 28.45), (-100.65, 29.10), (-101.35, 29.75),
    (-102.30, 29.85), (-102.75, 29.40), (-103.15, 29.00), (-103.75, 29.20),
    (-104.45, 29.65), (-104.90, 30.35), (-105.60, 30.90), (-106.20, 31.45),
    (-106.53, 31.78),
]
SOUTH_NM = [(-106.53, 31.78), (-107.30, 31.60), (-108.20, 31.42)]   # "runs north of the town called Paso"
WEST_NM = [(-108.20, 31.42), (-108.20, 32.10), (-108.25, 32.80), (-108.20, 33.20)]
GILA = [(-108.20, 33.20), (-109.50, 33.05), (-110.55, 32.95), (-111.60, 33.00),
        (-112.60, 32.90), (-113.80, 32.75), (-114.55, 32.72)]
SAN_DIEGO = [(-114.55, 32.72), (-117.12, 32.53)]
# northern edge: 42N to the continental divide, down the divide to the Gila head
NORTH_EDGE = [(-124.20, 42.00), (-120.00, 42.00), (-114.00, 42.00), (-109.05, 42.00),
              (-108.60, 40.50), (-108.30, 38.50), (-108.20, 36.00), (-108.20, 34.20),
              (-108.20, 33.20)]


def mexico_line():
    pts = RIO_GRANDE + SOUTH_NM[1:] + WEST_NM[1:] + GILA[1:] + SAN_DIEGO[1:] + NORTH_EDGE
    return LineString(pts)


def mexico_test():
    region = sbox2(-130, 10, -80, 50)
    ns = dict(hb(1800, region))["Viceroyalty of New Spain"]
    mx1880 = dict(hb(1880, region))["Mexico"]
    line = mexico_line()
    cession_poly = Polygon(line.coords).buffer(0)
    print("New Spain 1800 km2      ", round(sph_area(ns)))
    print("Mexico 1880 km2         ", round(sph_area(mx1880)))
    print("ns - mx1880 km2         ", round(sph_area(ns) - sph_area(mx1880)))
    print("1848 polygon km2        ", round(sph_area(cession_poly)))
    # northern part of New Spain (what the treaty took)
    north = clean(ns.intersection(cession_poly))
    print("New Spain north of line ", round(sph_area(north)))
    rest = clean(ns.difference(cession_poly))
    print("New Spain south of line ", round(sph_area(rest)))
    return ns, mx1880, line


# ---------------------------------------------------------------- USSR shift
def shift_am(g):
    return transform(lambda x, y, z=None: (x + 360 if x < 0 else x, y), g)


def ussr_test():
    cam = Cam(19.0, 200.0, 62.0, 1080, 900)
    region = cam.region(2.0)
    rows = {}
    import datetime as dt
    t = dt.date(1985, 1, 1)
    for row in cs_rows(region):
        if row["start"] <= t <= row["end"]:
            cur = rows.get(row["name"])
            if cur is None or (row["end"] - row["start"]) < (cur["end"] - cur["start"]):
                rows[row["name"]] = row
    names = [n for n in rows if "Soviet" in n or n in ("Russia (Soviet Union)",)]
    for n in sorted(rows)[:0]:
        pass
    print("USSR rows:", [(n, round(rows[n]["area_db"])) for n in names][:3])
    g = shift_am(clean(rows["Russia (Soviet Union)"]["geom"]))
    cl = clean(g.intersection(sbox2(region.bounds[0], 30, region.bounds[2], 78)))
    print("USSR shifted+clipped km2", round(sph_area(cl)), "db", round(rows["Russia (Soviet Union)"]["area_db"]))
    return cam, cl


if __name__ == "__main__":
    mexico_test()
    ussr_test()
