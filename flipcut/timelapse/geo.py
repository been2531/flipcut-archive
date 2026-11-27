#!/usr/bin/env python3
"""Geometry for the Poland border-timelapse concept sheet.

Sources (all public domain / open):
  * Natural Earth 10m admin-0  -> modern coastline + land mass, clipped borders
  * historical-basemaps (aourednik) world_1800 / 1920 / 1938 / 1945
    -> historical country polygons (partitions, interwar Poland, 1945 Poland)
  * Natural Earth 10m rivers -> Bug centreline used for the 28 Sep 1939 line
  * 1939 German-Soviet demarcation line built from the IPN description
    (Pisa – Narew – Bug – San, 28 September 1939) + town anchors.
Nothing here is written back into flipcut-archive.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from shapely.geometry import LineString, MultiPolygon, Polygon, shape, box
from shapely.ops import unary_union, split

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
NE = Path("/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp")
REGION = box(11.0, 41.0, 30.0, 61.0)

# ---------------------------------------------------------------- projection
def merc(lon: float, lat: float):
    """Web Mercator, unit = degree of longitude."""
    return lon, math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


# camera: fixed for every cut -------------------------------------------------
LON0, LON1 = 13.00, 29.00
LAT_TOP = 59.00
W_PX, H_PX = 1080, 1920
X_SPAN = LON1 - LON0
Y_TOP = merc(LON0, LAT_TOP)[1]
Y_SPAN = X_SPAN * H_PX / W_PX
Y_BOT = Y_TOP - Y_SPAN


def px(lon, lat, w=W_PX, h=H_PX):
    x, y = merc(lon, lat)
    return ((x - LON0) / X_SPAN * w, (Y_TOP - y) / Y_SPAN * h)


def lat_bottom():
    return math.degrees(2 * math.atan(math.exp(math.radians(Y_BOT))) - math.pi / 2)


def project_ring(ring):
    return [px(*p[:2]) for p in ring]


# ---------------------------------------------------------------- loaders
def _ne_land():
    import shapefile

    r = shapefile.Reader(str(NE))
    geoms = []
    for shp in r.iterShapes():
        b = shp.bbox
        if b[2] < REGION.bounds[0] or b[0] > REGION.bounds[2]:
            continue
        if b[3] < REGION.bounds[1] or b[1] > REGION.bounds[3]:
            continue
        g = shape(shp.__geo_interface__)
        if not g.is_valid:
            g = g.buffer(0)
        geoms.append(g.intersection(REGION))
    land = unary_union(geoms)
    if land.geom_type == "Polygon":
        land = MultiPolygon([land])
    return land


def load_year(year):
    d = json.loads((DATA / f"world_{year}.geojson").read_text())
    out = []
    for ft in d["features"]:
        g = shape(ft["geometry"])
        if not g.is_valid:
            g = g.buffer(0)
        if not g.intersects(REGION):
            continue
        inter = g.intersection(REGION)
        if inter.is_empty or inter.area < 0.02:
            continue
        name = (ft["properties"].get("NAME") or ft["properties"].get("name") or "")
        out.append((name, inter))
    return out


def _bug_trace():
    import shapefile

    r = shapefile.Reader(str(DATA / "ne_rivers/ne_10m_rivers_lake_centerlines.shp"))
    fields = [f[0] for f in r.fields[1:]]
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        if d.get("name_en") == "Western Bug" and shp.bbox[0] < 21.0:
            pts = [(round(x, 4), round(y, 4)) for x, y in shp.points]
            return LineString(pts)
    raise RuntimeError("Bug not found")


def _bug_between(start, end):
    """Bug centreline between two lon/lat anchors, ordered start -> end."""
    bug = _bug_trace()
    coords = list(bug.coords)

    def nearest(pt):
        return min(range(len(coords)),
                   key=lambda i: (coords[i][0] - pt[0]) ** 2 + (coords[i][1] - pt[1]) ** 2)

    i0, i1 = nearest(start), nearest(end)
    lo, hi = min(i0, i1), max(i0, i1)
    seg = coords[lo:hi + 1]
    if i0 > i1:
        seg = list(reversed(seg))
    # thin to ~0.04 deg spacing so the drawn line stays light
    out = [seg[0]]
    for pt in seg[1:]:
        if abs(pt[0] - out[-1][0]) + abs(pt[1] - out[-1][1]) > 0.04:
            out.append(pt)
    out.append(seg[-1])
    return out


def demarcation_1939():
    """German-Soviet demarcation line of 28 Sep 1939 (Pisa-Narew-Bug-San).

    North -> south. Anchors: East Prussia/Lithuania tripoint, Pisz (Pisa),
    Nowogrod (Pisa mouth on the Narew), turn east of Ostroleka, Bug near
    Treblinka/Malkinia, Bug through Brest / Wlodawa / Hrubieszow to Sokal,
    then the overland stretch that left Rawa Ruska and Lubaczow on the Soviet
    side, to the San at Przemysl, up the San to its source (Uzhok Pass).
    """
    pts = [
        (22.72, 54.40),   # East Prussia - Lithuania corner (Suwalki region stays German)
        (23.25, 54.15),
        (23.50, 53.97),   # Suwalki / Augustow stay on the German side
        (23.32, 53.80),
        (22.90, 53.69),   # Augustow forest edge
        (22.45, 53.57),
        (22.25, 53.40),
        (21.95, 53.22),
        (21.72, 53.10),   # Narew, short of Ostroleka
        (21.88, 52.92),   # turn towards the Bug
        (22.02, 52.69),   # Bug at Malkinia / Treblinka
    ]
    # Bug reach: Malkinia - Drohiczyn - Mielnik - Brest - Wlodawa - Hrubieszow - Sokal
    bug = [
        (22.02, 52.69), (22.35, 52.55), (22.66, 52.40), (22.95, 52.33),
        (23.19, 52.34), (23.45, 52.25), (23.60, 52.10), (23.62, 51.95),
        (23.55, 51.70), (23.55, 51.55), (23.72, 51.35), (23.85, 50.95),
        (23.89, 50.81), (24.10, 50.55), (24.20, 50.45),
    ]
    for pt in bug:
        pts.append(pt)
    pts += [
        (23.90, 50.18),
        (23.40, 50.12),   # overland, Rawa Ruska left on the Soviet side
        (23.00, 50.08),   # Lubaczow left on the Soviet side
        (22.80, 49.95),
        (22.77, 49.80),   # San at Przemysl
        (22.20, 49.55),   # Sanok
        (22.35, 49.30),
        (22.60, 48.98),   # source of the San, Uzhok Pass
    ]
    # extend past the Polish border at both ends so shapely.ops.split cuts cleanly
    pts = [(22.95, 54.85)] + pts + [(22.62, 48.55)]
    return LineString(pts)


def clip(geom, mask):
    g = geom.intersection(mask)
    if g.is_empty:
        return g
    if g.geom_type == "GeometryCollection":
        polys = [p for p in g.geoms if p.geom_type in ("Polygon", "MultiPolygon")]
        if not polys:
            return Polygon()
        g = unary_union(polys)
    return g


def linework(geom):
    """Boundary linework of a polygon/multipolygon as a list of coord lists."""
    out = []
    if geom.is_empty:
        return out
    geoms = getattr(geom, "geoms", [geom])
    for g in geoms:
        if g.geom_type == "Polygon":
            out.append(list(g.exterior.coords))
            for ring in g.interiors:
                out.append(list(ring.coords))
        elif g.geom_type == "MultiPolygon":
            out.extend(linework(g))
    return out


# ---------------------------------------------------------------- CShapes 2.0
CS = DATA / "cshapes/CShapes-2.0.shp"
_cs_rows = None


def _cs_load():
    """CShapes 2.0 rows that touch the region, with date ranges."""
    global _cs_rows
    if _cs_rows is not None:
        return _cs_rows
    import datetime as dt
    import shapefile

    r = shapefile.Reader(str(CS), encoding="latin-1")
    fields = [f[0] for f in r.fields[1:]]
    rows = []
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        b = shp.bbox
        if b[2] < REGION.bounds[0] or b[0] > REGION.bounds[2]:
            continue
        if b[3] < REGION.bounds[1] or b[1] > REGION.bounds[3]:
            continue
        g = shape(shp.__geo_interface__)
        if not g.is_valid:
            g = g.buffer(0)
        g = g.intersection(REGION)
        if g.is_empty:
            continue
        rows.append(dict(
            name=str(d["cntry_name"]).strip(),
            start=dt.date(int(d["gwsyear"]), int(d["gwsmonth"] or 1), int(d["gwsday"] or 1)),
            end=dt.date(int(d["gweyear"]), int(d["gwemonth"] or 12), int(d["gweday"] or 28)),
            geom=g,
        ))
    _cs_rows = rows
    return rows


def cshapes_at(date: str, names=None):
    """One row per country in force on `date` (narrowest range wins)."""
    import datetime as dt

    y, m, d = (int(x) for x in date.split("-"))
    t = dt.date(y, m, d)
    best = {}
    for row in _cs_load():
        if not (row["start"] <= t <= row["end"]):
            continue
        if names is not None and row["name"] not in names:
            continue
        cur = best.get(row["name"])
        if cur is None or (row["end"] - row["start"]) < (cur["end"] - cur["start"]):
            best[row["name"]] = row
    return [(r["name"], r["geom"]) for r in best.values()]


def cshapes_country(name: str, date: str):
    for n, g in cshapes_at(date):
        if n == name:
            return g
    raise KeyError(name)


def poland_area(polys):
    """Rough km^2 of a lon/lat polygon (spherical band integration)."""
    total = 0.0
    for p in getattr(polys, "geoms", [polys]):
        total += p.area * (111.32 ** 2) * math.cos(math.radians(p.centroid.y))
    return total


if __name__ == "__main__":
    land = _ne_land()
    print("land parts", len(land.geoms), "area", round(poland_area(land) / 1e6, 2), "M km2")
    print("camera", LON0, LON1, LAT_TOP, round(lat_bottom(), 2))
    for y in (1800, 1920, 1938, 1945):
        feats = load_year(y)
        print(y, len(feats), [n for n, g in feats if n in ("Poland", "Prussia", "Russian Empire", "Austrian Empire")])
    d = demarcation_1939()
    print("demarcation points", len(d.coords), d.bounds)
    pol = dict(load_year(1938))["Poland"]
    parts = sorted(split(pol, d).geoms, key=lambda g: g.centroid.x)
    a, b = parts[0], parts[-1]
    print("parts", len(parts), "west/east centroids", round(a.centroid.x, 2), round(b.centroid.x, 2))
    print("1939 split km2", round(poland_area(a) / 1e3), round(poland_area(b) / 1e3),
          "west share", round(poland_area(a) / (poland_area(a) + poland_area(b)) * 100, 1))
    p45 = dict(load_year(1945))["Poland"]
    print("1938 Poland km2", round(poland_area(pol) / 1e3), "1945", round(poland_area(p45) / 1e3))
