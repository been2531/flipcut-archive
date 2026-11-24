#!/usr/bin/env python3
"""Final data-feasibility check for the 7 episod batch (@globeflipx).

Every cut is drawn from the data actually on disk:
  historical-basemaps (aourednik) world_<year>.geojson
  CShapes 2.0 (CShapes-2.0.shp, 1886-2019, dated rows)
  Natural Earth 10m admin-0 (for the modern land plate)
and reports per-shape polygon/vertex counts + spherical km^2, so the numbers
can be compared with the published figures in the plan.

    python3 verify3.py            # writes out/ep_*.png and out/report3.json
"""
from __future__ import annotations

import datetime as dt
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon as MPoly
import shapefile
from shapely.geometry import Polygon, shape, box as sbox
from shapely.ops import unary_union, transform

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
OUT = HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)
R = 6371.0088


def merc(lat):
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def unmerc(y):
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


class Cam:
    def __init__(self, lon0, lon1, lat_top, w=1080, h=1640):
        self.lon0, self.lon1, self.lat_top = lon0, lon1, lat_top
        self.w, self.h = w, h
        self.xs = lon1 - lon0
        self.ytop = merc(lat_top)
        self.ys = self.xs * h / w

    def lat_bottom(self):
        return unmerc(self.ytop - self.ys)

    def px(self, lon, lat):
        return ((lon - self.lon0) / self.xs * self.w,
                (self.ytop - merc(lat)) / self.ys * self.h)

    def region(self, pad=8.0):
        return sbox(self.lon0 - pad, self.lat_bottom() - pad,
                    self.lon1 + pad, self.lat_top + pad)


def sph_area(geom):
    total = 0.0
    for p in getattr(geom, "geoms", [geom]):
        if p.geom_type != "Polygon":
            continue
        naive = 0.0
        for ring in [p.exterior] + list(p.interiors):
            xs = list(ring.coords)
            if len(xs) < 3:
                continue
            s = 0.0
            for i in range(len(xs) - 1):
                l0, p0 = math.radians(xs[i][0]), math.radians(xs[i][1])
                l1, p1 = math.radians(xs[i + 1][0]), math.radians(xs[i + 1][1])
                s += (l1 - l0) * (2 + math.sin(p0) + math.sin(p1))
            naive += s * R * R / 2.0
        total += abs(naive)
    return abs(total)


def clean(g):
    if g is None:
        return Polygon()
    if not g.is_valid:
        g = g.buffer(0)
    if g.geom_type == "GeometryCollection":
        polys = [x for x in g.geoms if x.geom_type in ("Polygon", "MultiPolygon")]
        g = unary_union(polys) if polys else Polygon()
    return g


def verts(g):
    n = 0
    for p in getattr(g, "geoms", [g]):
        if p.geom_type == "Polygon":
            n += len(p.exterior.coords) + sum(len(r.coords) for r in p.interiors)
    return n


def shift_am(g):
    """Fold -180..0 longitudes to +180..360 (USSR crosses the antimeridian)."""
    return transform(lambda x, y, z=None: (x + 360 if x < 0 else x, y), g)


_hb: dict[int, list] = {}


def hb(year, region):
    """All historical-basemaps features touching the region, names unioned."""
    if year not in _hb:
        d = json.loads((DATA / f"world_{year}.geojson").read_text())
        _hb[year] = [((ft["properties"].get("NAME") or "").strip(), shape(ft["geometry"]))
                     for ft in d["features"]]
    acc: dict[str, list] = {}
    for name, g in _hb[year]:
        if not g.intersects(region):
            continue
        acc.setdefault(name, []).append(g)
    return {n: clean(clean(unary_union(gs)).intersection(region)) for n, gs in acc.items()}


_cs = None


def cs_all(region):
    global _cs
    if _cs is None:
        r = shapefile.Reader(str(DATA / "cshapes/CShapes-2.0.shp"), encoding="latin-1")
        fields = [f[0] for f in r.fields[1:]]
        rows = []
        for rec, shp in zip(r.iterRecords(), r.iterShapes()):
            d = dict(zip(fields, rec))
            rows.append(dict(
                name=str(d["cntry_name"]).strip(),
                start=dt.date(int(d["gwsyear"]), int(d["gwsmonth"]) or 1, int(d["gwsday"]) or 1),
                end=dt.date(int(d["gweyear"]), int(d["gwemonth"]) or 12, int(d["gweday"]) or 28),
                area_db=float(d["area"]),
                geom=shape(shp.__geo_interface__)))
        _cs = rows
    out = []
    b = region.bounds
    for row in _cs:
        rb = row["geom"].bounds
        if rb[2] < b[0] or rb[0] > b[2] or rb[3] < b[1] or rb[1] > b[3]:
            continue
        out.append(row)
    return out


def cs(date, region):
    y, m, d = (int(x) for x in date.split("-"))
    t = dt.date(y, m, d)
    best = {}
    for row in cs_all(region):
        if not (row["start"] <= t <= row["end"]):
            continue
        cur = best.get(row["name"])
        if cur is None or (row["end"] - row["start"]) < (cur["end"] - cur["start"]):
            best[row["name"]] = row
    return {n: clean(shift_am(r["geom"]).intersection(region) if r["geom"].bounds[0] < -100 and
                     r["geom"].bounds[2] > 100 else clean(r["geom"]).intersection(region))
            for n, r in best.items()}, {n: r["area_db"] for n, r in best.items()}


# ---------------------------------------------------------------- Mexico
NE = "/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp"
_ne = None


def ne_country(name):
    global _ne
    if _ne is None:
        r = shapefile.Reader(NE)
        fields = [f[0] for f in r.fields[1:]]
        d = {}
        for rec, shp in zip(r.iterRecords(), r.iterShapes()):
            row = dict(zip(fields, rec))
            d[str(row["NAME"])] = clean(shape(shp.__geo_interface__))
        _ne = d
    return _ne[name]


RIO = [(-97.15, 25.96), (-97.55, 26.05), (-99.10, 26.40), (-99.50, 27.50), (-99.85, 27.95),
       (-100.35, 28.45), (-100.65, 29.10), (-101.35, 29.75), (-102.30, 29.85), (-102.75, 29.40),
       (-103.15, 29.00), (-103.75, 29.20), (-104.45, 29.65), (-104.90, 30.35), (-105.60, 30.90),
       (-106.20, 31.45), (-106.53, 31.78)]
LINE_1848 = RIO + [(-107.30, 31.60), (-108.20, 31.42), (-108.20, 32.10), (-108.25, 32.80),
                   (-108.20, 33.20), (-109.50, 33.05), (-110.55, 32.95), (-111.60, 33.00),
                   (-112.60, 32.90), (-113.80, 32.75), (-114.55, 32.72), (-117.12, 32.53),
                   (-124.20, 42.00), (-120.00, 42.00), (-114.00, 42.00), (-109.05, 42.00),
                   (-108.60, 40.50), (-108.30, 38.50), (-108.20, 36.00), (-108.20, 34.20),
                   (-108.20, 33.20)]
GADSDEN = [(-106.53, 31.78), (-108.20, 31.33), (-111.05, 31.33), (-114.81, 32.49),
           (-114.55, 32.72), (-113.80, 32.75), (-112.60, 32.90), (-111.60, 33.00),
           (-110.55, 32.95), (-109.50, 33.05), (-108.20, 33.20), (-108.20, 32.10),
           (-108.20, 31.42)]
TEXAS = [(-106.53, 31.78), (-105.00, 30.60), (-104.50, 29.60), (-103.10, 29.00), (-102.40, 29.80),
         (-101.40, 29.75), (-100.90, 29.30), (-100.00, 28.60), (-99.50, 27.60), (-99.10, 26.40),
         (-97.55, 26.05), (-97.15, 25.96), (-96.90, 26.10), (-97.20, 27.80), (-96.80, 28.60),
         (-95.30, 29.10), (-94.70, 29.60), (-93.85, 29.70), (-93.85, 31.00), (-93.50, 31.50),
         (-93.80, 32.50), (-94.05, 33.55), (-95.20, 33.90), (-96.00, 33.60), (-97.20, 33.90),
         (-98.10, 34.10), (-99.00, 34.55), (-100.00, 34.55), (-100.00, 36.50), (-103.00, 36.50),
         (-103.00, 32.00), (-106.60, 32.00)]


def mexico_shapes():
    mx = ne_country("Mexico")
    us = ne_country("United States of America")
    cess = clean(Polygon(LINE_1848).buffer(0).intersection(us))
    gad = clean(Polygon(GADSDEN).buffer(0).intersection(us))
    tex = clean(Polygon(TEXAS).buffer(0).intersection(us))
    return mx, cess, gad, tex


# ---------------------------------------------------------------- episodes
def ep_de():
    cam = Cam(5.0, 19.0, 54.9)
    cuts = [
        ("1871", "cs:1886-06-01", ["Germany (Prussia)"]),
        ("1919", "cs:1919-07-01", ["Germany (Prussia)"]),
        ("1938", "cs:1939-06-01", ["Germany (Prussia)", "Austria"]),
        ("1945", "hb:1945", ["Germany (Soviet)", "Germany (UK)", "Germany (USA)", "Germany (France)"]),
        ("1949", "cs:1955-06-01", ["German Federal Republic", "German Democratic Republic"]),
        ("1990", "cs:1995-06-01", ["German Federal Republic"]),
    ]
    labels = [("BERLIN", 13.40, 52.52), ("VIENNA", 16.37, 48.21)]
    return cam, cuts, labels


def ep_ah():
    cam = Cam(9.0, 27.0, 51.6)
    cuts = [
        ("1914", "cs:1914-06-01", ["Austria-Hungary"]),
        ("1918", "cs:1918-11-20", ["Austria", "Hungary"]),
        ("1919", "cs:1919-10-01", ["Austria", "Hungary"]),
        ("1920", "cs:1921-06-01", ["Hungary"]),
        ("1939", "cs:1939-06-01", ["Hungary"]),
        ("1947", "cs:1950-01-01", ["Hungary"]),
    ]
    labels = [("VIENNA", 16.37, 48.21), ("BUDAPEST", 19.04, 47.50), ("PRAGUE", 14.42, 50.09)]
    return cam, cuts, labels


def ep_ot():
    cam = Cam(14.0, 52.0, 50.0)
    cuts = [
        ("1700", "hb:1700", ["Ottoman Empire"]),
        ("1800", "hb:1800", ["Ottoman Empire"]),
        ("1886", "cs:1900-01-01", ["Turkey (Ottoman Empire)"]),
        ("1913", "cs:1913-06-01", ["Turkey (Ottoman Empire)"]),
        ("1920", "cs:1920-06-01", ["Turkey (Ottoman Empire)"]),
        ("2020", "cs:2015-06-01", ["Turkey (Ottoman Empire)"]),
    ]
    labels = [("ISTANBUL", 28.98, 41.01), ("CAIRO", 31.24, 30.04), ("BAGHDAD", 44.36, 33.31)]
    return cam, cuts, labels


def ep_bo():
    cam = Cam(-74.0, -54.0, 0.0)
    cuts = [
        ("1886", "cs:1900-01-01", ["Bolivia", "Paraguay"]),
        ("1903", "cs:1904-06-01", ["Bolivia", "Paraguay"]),
        ("1932", "cs:1932-06-01", ["Bolivia", "Paraguay"]),
        ("1938", "cs:1940-06-01", ["Bolivia", "Paraguay"]),
        ("2020", "cs:2015-06-01", ["Bolivia", "Paraguay"]),
    ]
    labels = [("LA PAZ", -68.15, -16.50), ("ASUNCIÓN", -57.63, -25.26), ("ACRE", -70.00, -9.00)]
    return cam, cuts, labels


def ep_cn():
    cam = Cam(73.0, 135.0, 53.0, 1080, 760)
    cuts = [
        ("1800", "hb:1800", ["Qing Empire"]),
        ("1886", "cs:1886-06-01", ["China"]),
        ("1913", "cs:1913-06-01", ["China"]),
        ("1921", "cs:1921-06-01", ["China"]),
        ("1945", "cs:1946-06-01", ["China"]),
        ("1950", "cs:1951-06-01", ["China"]),
    ]
    labels = [("BEIJING", 116.40, 39.90), ("LHASA", 91.14, 29.65), ("URGA", 106.90, 47.90)]
    return cam, cuts, labels


def ep_su():
    cam = Cam(19.0, 200.0, 62.0, 1080, 900)
    cuts = [
        ("1922", "cs:1925-06-01", ["Russia (Soviet Union)"]),
        ("1940", "cs:1940-08-01", ["Russia (Soviet Union)"]),
        ("1945", "cs:1946-06-01", ["Russia (Soviet Union)"]),
        ("1991", "cs:1991-06-01", ["Russia (Soviet Union)"]),
        ("1992", "cs:1992-06-01", ["Russia (Soviet Union)"]),
    ]
    labels = [("MOSCOW", 37.62, 55.75), ("RIGA", 24.11, 56.95), ("VLADIVOSTOK", 131.89, 43.12)]
    return cam, cuts, labels


PAPER, SEA, NEIGH, ACCENT, ACCENT2, GHOST, INK = (
    "#f7f2e7", "#c9d3d6", "#ddd2bd", "#b4501e", "#2c4c5e", "#8a7a60", "#241d15")


def patches(geom, cam):
    out = []
    for p in getattr(geom, "geoms", [geom]):
        if p.geom_type != "Polygon":
            continue
        ext = [cam.px(*c[:2]) for c in p.exterior.coords]
        if len(ext) >= 3:
            out.append(ext)
    return out


def draw(ax, cam, bg, focus, labels, year, note, two_tone=True):
    ax.set_xlim(0, cam.w)
    ax.set_ylim(cam.h, 0)
    ax.set_facecolor(SEA)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    for name, g in bg.items():
        pcs = [MPoly(p, closed=True) for p in patches(g, cam)]
        if pcs:
            ax.add_collection(PatchCollection(pcs, facecolor=NEIGH, edgecolor="#c9bda6", linewidth=0.35))
    for i, (name, g) in enumerate(focus):
        col = ACCENT if (i == 0 or not two_tone) else ACCENT2
        pcs = [MPoly(p, closed=True) for p in patches(g, cam)]
        if pcs:
            ax.add_collection(PatchCollection(pcs, facecolor=col, edgecolor=INK, linewidth=0.7, alpha=0.9))
    for txt, lon, lat in labels:
        x, y = cam.px(lon, lat)
        if 0 < x < cam.w and 0 < y < cam.h:
            ax.text(x, y, txt, fontsize=5.6, color=INK, ha="center", va="center", fontweight="bold")
    ax.text(12, 26, year, fontsize=13, color=INK, fontweight="bold", va="top")
    if note:
        ax.text(12, cam.h - 8, note, fontsize=4.6, color="#5a4c38", va="bottom")


def main():
    eps = [("de", "Germany 1871-1990", ep_de), ("ah", "Austria-Hungary 1914-1947", ep_ah),
           ("ot", "Ottoman 1700-2020", ep_ot), ("bo", "Bolivia-Paraguay 1886-2020", ep_bo),
           ("cn", "China 1800-1950", ep_cn), ("su", "USSR 1922-1992", ep_su)]
    report = {}
    for key, title, fn in eps:
        cam, cuts, labels = fn()
        region = cam.region()
        fig, axes = plt.subplots(1, len(cuts), figsize=(2.1 * len(cuts), 3.6 if cam.h > cam.w else 2.7), dpi=115)
        if len(cuts) == 1:
            axes = [axes]
        info = dict(title=title, cam=dict(lon0=cam.lon0, lon1=cam.lon1, lat_top=cam.lat_top,
                                          lat_bottom=round(cam.lat_bottom(), 2), w=cam.w, h=cam.h), cuts=[])
        for ax, (year, src, names) in zip(axes, cuts):
            if src.startswith("hb:"):
                bg = hb(int(src[3:]), region)
                db = {}
            else:
                bg, db = cs(src.split(":")[1], region)
            missing = [n for n in names if n not in bg]
            focus = [(n, bg[n]) for n in names if n in bg]
            note = ("MISSING " + ",".join(missing)) if missing else ""
            draw(ax, cam, bg, focus, labels, year, note, two_tone=len(names) > 1)
            per = [(n, round(sph_area(g))) for n, g in focus]
            info["cuts"].append(dict(year=year, src=src, per_name=per, missing=missing,
                                     total_km2=sum(a for _, a in per),
                                     db_km2=[round(db[n]) for n in names if n in db],
                                     vertices=sum(verts(g) for _, g in focus)))
        fig.suptitle(f"{key.upper()} {title} | cam lon {cam.lon0}..{cam.lon1} lat {cam.lat_top}..{cam.lat_bottom():.1f} | plate {cam.w}x{cam.h}", fontsize=8.5)
        fig.patch.set_facecolor(PAPER)
        fig.tight_layout(rect=(0, 0, 1, 0.93))
        fig.savefig(OUT / f"ep_{key}.png", facecolor=PAPER)
        plt.close(fig)
        report[key] = info
        print(key, [(c["year"], c["total_km2"], c["db_km2"], c["missing"]) for c in info["cuts"]])
    (OUT / "report3.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
