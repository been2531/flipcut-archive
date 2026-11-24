#!/usr/bin/env python3
"""Weekly batch feasibility check: can each candidate episode be drawn from
the data actually on disk (CShapes 2.0, historical-basemaps, Natural Earth)?

For every episode it draws every cut with the same fixed camera, reports the
polygon count / vertex count / spherical area of each focus shape, and writes
a contact sheet. Nothing here feeds the production renderer; it is evidence.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from matplotlib.collections import PatchCollection

import shapefile
from shapely.geometry import Polygon, MultiPolygon, shape, box as sbox, LineString
from shapely.ops import unary_union, split

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
OUT = HERE / "out"
OUT.mkdir(parents=True, exist_ok=True)

R = 6371.0088

# ---------------------------------------------------------------- projection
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

    def region(self, pad=6.0):
        return sbox(self.lon0 - pad, self.lat_bottom() - pad,
                    self.lon1 + pad, self.lat_top + pad)


# ---------------------------------------------------------------- area
def sph_area(geom):
    """Spherical polygon area in km^2 (Chamberlain & Duquette)."""
    total = 0.0
    for p in getattr(geom, "geoms", [geom]):
        if p.geom_type != "Polygon":
            continue
        rings = [p.exterior] + list(p.interiors)
        naive = 0.0
        for ring in rings:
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


# ---------------------------------------------------------------- loaders
_hb_cache: dict[int, list] = {}


def hb(year, region, pad=10.0):
    """historical-basemaps features that touch the padded region."""
    if year not in _hb_cache:
        d = json.loads((DATA / f"world_{year}.geojson").read_text())
        feats = []
        for ft in d["features"]:
            g = shape(ft["geometry"])
            feats.append(((ft["properties"].get("NAME") or "").strip(), g))
        _hb_cache[year] = feats
    box_ = sbox(region.bounds[0] - pad, region.bounds[1] - pad,
                region.bounds[2] + pad, region.bounds[3] + pad)
    out = []
    for name, g in _hb_cache[year]:
        if not g.intersects(box_):
            continue
        out.append((name, clean(g.intersection(box_))))
    return out


_cs_rows = None


def cs_rows(region, pad=10.0):
    global _cs_rows
    if _cs_rows is None:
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
                geom=shape(shp.__geo_interface__),
            ))
        _cs_rows = rows
    box_ = sbox(region.bounds[0] - pad, region.bounds[1] - pad,
                region.bounds[2] + pad, region.bounds[3] + pad)
    out = []
    for row in _cs_rows:
        b = row["geom"].bounds
        if b[2] < box_.bounds[0] or b[0] > box_.bounds[2] or b[3] < box_.bounds[1] or b[1] > box_.bounds[3]:
            continue
        out.append(row)
    return out


def cs(date, names, region):
    y, m, d = (int(x) for x in date.split("-"))
    t = dt.date(y, m, d)
    best = {}
    for row in cs_rows(region):
        if not (row["start"] <= t <= row["end"]):
            continue
        if row["name"] not in names:
            continue
        cur = best.get(row["name"])
        if cur is None or (row["end"] - row["start"]) < (cur["end"] - cur["start"]):
            best[row["name"]] = row
    return {n: clean(r["geom"].intersection(region)) for n, r in best.items()}


# ---------------------------------------------------------------- draw
PAPER = "#f7f2e7"
SEA = "#c9d3d6"
LAND = "#e9e1d2"
NEIGH = "#ddd2bd"
ACCENT = "#b4501e"
ACCENT2 = "#2c4c5e"
GHOST = "#8a7a60"
INK = "#241d15"


def patches_of(geom, cam):
    out = []
    for p in getattr(geom, "geoms", [geom]):
        if p.geom_type != "Polygon":
            continue
        ext = [cam.px(*c[:2]) for c in p.exterior.coords]
        if len(ext) >= 3:
            out.append(ext)
    return out


def draw_cut(ax, cam, bg, cut):
    ax.set_xlim(0, cam.w)
    ax.set_ylim(cam.h, 0)
    ax.set_facecolor(SEA)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    # background countries
    for name, g in bg:
        pcs = [MPoly(p, closed=True) for p in patches_of(g, cam)]
        if pcs:
            ax.add_collection(PatchCollection(pcs, facecolor=NEIGH, edgecolor="#c9bda6", linewidth=0.3))
    # ghost (previous state)
    for name, g in cut.get("ghost", []):
        pcs = [MPoly(p, closed=True) for p in patches_of(g, cam)]
        if pcs:
            ax.add_collection(PatchCollection(pcs, facecolor="none", edgecolor=GHOST,
                                              linewidth=1.1, linestyle=(0, (3, 2))))
    # focus
    for i, (name, g) in enumerate(cut["focus"]):
        col = ACCENT if i == 0 or not cut.get("two_tone") else ACCENT2
        if cut.get("two_tone"):
            col = ACCENT if i == 0 else ACCENT2
        pcs = [MPoly(p, closed=True) for p in patches_of(g, cam)]
        if pcs:
            ax.add_collection(PatchCollection(pcs, facecolor=col, edgecolor=INK, linewidth=0.6, alpha=0.88))
    for txt, lon, lat in cut.get("labels", []):
        x, y = cam.px(lon, lat)
        ax.text(x, y, txt, fontsize=6.2, color=INK, ha="center", va="center",
                fontweight="bold", path_effects=None)
    ax.text(14, 34, cut["year_label"], fontsize=15, color=INK, fontweight="bold", va="top")
    ax.text(14, cam.h - 14, cut.get("note", ""), fontsize=5.2, color="#4a4030", va="bottom")


# ---------------------------------------------------------------- episodes
EPISODES = [
    dict(
        key="de", title="Germany 1871-1990", cam=(5.0, 19.0, 54.9, 1080, 1640),
        cuts=[
            dict(year_label="1880", src="hb1880", names=["Germany"],
                 labels=[("BERLIN", 13.4, 52.52), ("VIENNA", 16.37, 48.21)]),
            dict(year_label="1914", src="cs:1914-06-01", names=["Germany (Prussia)"],
                 labels=[("BERLIN", 13.4, 52.52), ("POSEN", 16.93, 52.41)]),
            dict(year_label="1920", src="cs:1920-06-01", names=["Germany (Prussia)"],
                 labels=[("DANZIG", 18.65, 54.35), ("KÖNIGSBERG", 20.51, 54.71)]),
            dict(year_label="1938", src="hb1938", names=["Germany"],
                 labels=[("BERLIN", 13.4, 52.52), ("VIENNA", 16.37, 48.21)]),
            dict(year_label="1945", src="hb1945",
                 names=["Germany (Soviet)", "Germany (UK)", "Germany (USA)", "Germany (France)"],
                 two_tone=True, labels=[("BERLIN", 13.4, 52.52)]),
            dict(year_label="1949", src="cs:1955-06-01",
                 names=["German Federal Republic", "German Democratic Republic"], two_tone=True,
                 labels=[("BONN", 7.10, 50.73), ("EAST BERLIN", 13.4, 52.52)]),
            dict(year_label="1990", src="cs:1995-06-01", names=["German Federal Republic"],
                 labels=[("BERLIN", 13.4, 52.52), ("BONN", 7.10, 50.73)]),
        ]),
    dict(
        key="ah", title="Austria-Hungary 1914-1920", cam=(9.0, 27.0, 51.6, 1080, 1640),
        cuts=[
            dict(year_label="1914", src="hb1914", names=["Austro-Hungarian Empire"],
                 labels=[("VIENNA", 16.37, 48.21), ("BUDAPEST", 19.04, 47.50), ("PRAGUE", 14.42, 50.09)]),
            dict(year_label="1918", src="cs:1918-11-20", names=["Hungary", "Austria"], two_tone=True,
                 labels=[("VIENNA", 16.37, 48.21), ("BUDAPEST", 19.04, 47.50)]),
            dict(year_label="1919", src="cs:1919-10-01", names=["Hungary", "Austria"], two_tone=True,
                 labels=[("BUDAPEST", 19.04, 47.50), ("KASSA", 21.26, 48.72)]),
            dict(year_label="1920", src="cs:1921-06-01", names=["Hungary"],
                 labels=[("BUDAPEST", 19.04, 47.50), ("KASSA", 21.26, 48.72)]),
            dict(year_label="1939", src="cs:1939-06-01", names=["Hungary"],
                 labels=[("BUDAPEST", 19.04, 47.50), ("KASSA", 21.26, 48.72)]),
            dict(year_label="1947", src="cs:1950-01-01", names=["Hungary"],
                 labels=[("BUDAPEST", 19.04, 47.50)]),
        ]),
    dict(
        key="ot", title="Ottoman Empire 1700-1923", cam=(14.0, 52.0, 50.0, 1080, 1640),
        cuts=[
            dict(year_label="1700", src="hb1700", names=["Ottoman Empire"],
                 labels=[("ISTANBUL", 28.98, 41.01), ("CAIRO", 31.24, 30.04), ("BAGHDAD", 44.36, 33.31)]),
            dict(year_label="1800", src="hb1800", names=["Ottoman Empire"],
                 labels=[("ISTANBUL", 28.98, 41.01), ("CAIRO", 31.24, 30.04)]),
            dict(year_label="1886", src="cs:1900-01-01", names=["Turkey (Ottoman Empire)"],
                 labels=[("ISTANBUL", 28.98, 41.01), ("JERUSALEM", 35.21, 31.77)]),
            dict(year_label="1913", src="cs:1913-06-01", names=["Turkey (Ottoman Empire)"],
                 labels=[("ISTANBUL", 28.98, 41.01), ("SALONICA", 22.94, 40.64)]),
            dict(year_label="1914", src="cs:1914-06-01", names=["Turkey (Ottoman Empire)"],
                 labels=[("ISTANBUL", 28.98, 41.01), ("BASRA", 47.78, 30.51)]),
            dict(year_label="1920", src="cs:1920-06-01", names=["Turkey (Ottoman Empire)"],
                 labels=[("ANKARA", 32.85, 39.93), ("SMYRNA", 27.14, 38.42)]),
            dict(year_label="1923", src="cs:1925-01-01", names=["Turkey (Ottoman Empire)"],
                 labels=[("ANKARA", 32.85, 39.93), ("MOSUL", 43.13, 36.34)]),
        ]),
    dict(
        key="mx", title="Mexico 1821-1853", cam=(-120.0, -88.0, 38.0, 1080, 1640),
        cuts=[
            dict(year_label="1821", src="hb1800", names=["Viceroyalty of New Spain"],
                 labels=[("MEXICO CITY", -99.13, 19.43), ("MONTERREY", -100.32, 25.67)]),
            dict(year_label="1848", src="hb1880", names=["Mexico"],
                 labels=[("MEXICO CITY", -99.13, 19.43), ("SAN FRANCISCO", -122.42, 37.77)]),
        ]),
    dict(
        key="bo", title="Bolivia-Paraguay 1900-1938", cam=(-74.0, -54.0, 0.0, 1080, 1640),
        cuts=[
            dict(year_label="1900", src="cs:1900-01-01", names=["Bolivia", "Paraguay"], two_tone=True,
                 labels=[("LA PAZ", -68.15, -16.5), ("ASUNCIÓN", -57.63, -25.26)]),
            dict(year_label="1903", src="cs:1904-06-01", names=["Bolivia", "Paraguay"], two_tone=True,
                 labels=[("LA PAZ", -68.15, -16.5), ("ACRE", -70.0, -9.0)]),
            dict(year_label="1932", src="cs:1932-06-01", names=["Bolivia", "Paraguay"], two_tone=True,
                 labels=[("LA PAZ", -68.15, -16.5), ("ASUNCIÓN", -57.63, -25.26)]),
            dict(year_label="1938", src="cs:1940-06-01", names=["Bolivia", "Paraguay"], two_tone=True,
                 labels=[("LA PAZ", -68.15, -16.5), ("ASUNCIÓN", -57.63, -25.26)]),
            dict(year_label="2020", src="cs:2015-06-01", names=["Bolivia", "Paraguay"], two_tone=True,
                 labels=[("LA PAZ", -68.15, -16.5), ("ASUNCIÓN", -57.63, -25.26)]),
        ]),
    dict(
        key="cn", title="China 1800-1994 (wide plate)", cam=(73.0, 135.0, 53.0, 1080, 760),
        cuts=[
            dict(year_label="1800", src="hb1800", names=["Qing Empire"],
                 labels=[("BEIJING", 116.4, 39.9), ("LHASA", 91.14, 29.65)]),
            dict(year_label="1880", src="hb1880", names=["Manchu Empire"],
                 labels=[("BEIJING", 116.4, 39.9), ("URGA", 106.9, 47.9)]),
            dict(year_label="1914", src="hb1914", names=["Manchu Empire"],
                 labels=[("BEIJING", 116.4, 39.9)]),
            dict(year_label="1920", src="cs:1921-06-01", names=["China"],
                 labels=[("BEIJING", 116.4, 39.9)]),
            dict(year_label="1945", src="hb1945", names=["China"],
                 labels=[("BEIJING", 116.4, 39.9), ("URGA", 106.9, 47.9)]),
            dict(year_label="1960", src="hb1960", names=["China"],
                 labels=[("BEIJING", 116.4, 39.9), ("LHASA", 91.14, 29.65)]),
            dict(year_label="1994", src="cs:2015-06-01", names=["China"],
                 labels=[("BEIJING", 116.4, 39.9)]),
        ]),
    dict(
        key="yu", title="Yugoslavia 1918-2008", cam=(12.5, 24.5, 47.6, 1080, 1640),
        cuts=[
            dict(year_label="1920", src="hb1920", names=["Yugoslavia"],
                 labels=[("BELGRADE", 20.46, 44.79), ("SARAJEVO", 18.41, 43.86)]),
            dict(year_label="1938", src="hb1938", names=["Yugoslavia"],
                 labels=[("BELGRADE", 20.46, 44.79)]),
            dict(year_label="1945", src="hb1945", names=["Yugoslavia"],
                 labels=[("BELGRADE", 20.46, 44.79)]),
            dict(year_label="1991", src="cs:1991-09-15", names=["Yugoslavia"],
                 labels=[("BELGRADE", 20.46, 44.79), ("LJUBLJANA", 14.51, 46.06)]),
            dict(year_label="1992", src="cs:1992-06-01", names=["Yugoslavia"],
                 labels=[("BELGRADE", 20.46, 44.79)]),
            dict(year_label="2006", src="cs:2010-01-01", names=["Serbia", "Montenegro"],
                 two_tone=True, labels=[("BELGRADE", 20.46, 44.79), ("PODGORICA", 19.26, 42.44)]),
        ]),
    dict(
        key="su", title="USSR 1922-1991 (wide plate)", cam=(19.0, 180.0, 62.0, 1080, 900),
        cuts=[
            dict(year_label="1922", src="cs:1925-06-01", names=["Russia (Soviet Union)"],
                 labels=[("MOSCOW", 37.62, 55.75)]),
            dict(year_label="1940", src="cs:1940-08-01", names=["Russia (Soviet Union)"],
                 labels=[("MOSCOW", 37.62, 55.75), ("RIGA", 24.11, 56.95)]),
            dict(year_label="1945", src="cs:1946-06-01", names=["Russia (Soviet Union)"],
                 labels=[("MOSCOW", 37.62, 55.75)]),
            dict(year_label="1991", src="cs:1992-06-01", names=["Russia (Soviet Union)"],
                 labels=[("MOSCOW", 37.62, 55.75)]),
            dict(year_label="1992", src="cs:1992-06-01", names=["Russia (Soviet Union)"],
                 labels=[("MOSCOW", 37.62, 55.75)]),
        ]),
    dict(
        key="fr", title="France 1783-1815", cam=(-6.0, 12.0, 52.0, 1080, 1640),
        cuts=[
            dict(year_label="1783", src="hb1783", names=["France"],
                 labels=[("PARIS", 2.35, 48.86), ("STRASBOURG", 7.75, 48.58)]),
            dict(year_label="1800", src="hb1800", names=["France"],
                 labels=[("PARIS", 2.35, 48.86), ("BRUSSELS", 4.35, 50.85)]),
            dict(year_label="1815", src="hb1815", names=["France"],
                 labels=[("PARIS", 2.35, 48.86), ("STRASBOURG", 7.75, 48.58)]),
        ]),
]


def build_cut(cam, cut):
    region = cam.region()
    bg = []
    if cut["src"].startswith("hb"):
        year = int(cut["src"][2:])
        bg = hb(year, region)
        named = {n: g for n, g in bg}
        focus = [(n, named[n]) for n in cut["names"] if n in named]
        missing = [n for n in cut["names"] if n not in named]
    else:
        date = cut["src"].split(":")[1]
        rows = cs(date, set(cut["names"]), region)
        # background = all countries in the region on that date
        allrows = {}
        y, m, d = (int(x) for x in date.split("-"))
        t = dt.date(y, m, d)
        for row in cs_rows(region):
            if row["start"] <= t <= row["end"]:
                cur = allrows.get(row["name"])
                if cur is None or (row["end"] - row["start"]) < (cur["end"] - cur["start"]):
                    allrows[row["name"]] = row
        bg = [(n, clean(r["geom"].intersection(region))) for n, r in allrows.items()]
        focus = [(n, g) for n, g in rows.items()]
        missing = [n for n in cut["names"] if n not in rows]
    return bg, focus, missing


def main():
    report = {}
    for ep in EPISODES:
        lon0, lon1, lat_top, w, h = ep["cam"]
        cam = Cam(lon0, lon1, lat_top, w, h)
        info = dict(title=ep["title"], cam=dict(lon0=lon0, lon1=lon1, lat_top=lat_top,
                                                lat_bottom=round(cam.lat_bottom(), 2),
                                                w=w, h=h), cuts=[])
        n = len(ep["cuts"])
        fig, axes = plt.subplots(1, n, figsize=(2.4 * n, 3.9 if h > w else 3.0), dpi=110)
        if n == 1:
            axes = [axes]
        for ax, cut in zip(axes, ep["cuts"]):
            bg, focus, missing = build_cut(cam, cut)
            cut2 = dict(cut)
            cut2["focus"] = focus
            if missing:
                cut2["note"] = "MISSING: " + ",".join(missing)
            draw_cut(ax, cam, bg, cut2)
            area = sum(sph_area(g) for n_, g in focus)
            vv = sum(verts(g) for n_, g in focus)
            info["cuts"].append(dict(
                year=cut["year_label"], src=cut["src"], names=cut["names"],
                found=[n_ for n_, g in focus], missing=missing,
                km2=round(area), vertices=vv,
                db_area=(round(sum(1 for _ in focus)) if False else None),
            ))
        fig.suptitle(f"{ep['key'].upper()}  {ep['title']}   cam lon {lon0}..{lon1} lat {lat_top}..{cam.lat_bottom():.1f}  plate {w}x{h}",
                     fontsize=9)
        fig.patch.set_facecolor(PAPER)
        fig.tight_layout(rect=(0, 0, 1, 0.94))
        p = OUT / f"ep_{ep['key']}_contact.png"
        fig.savefig(p, facecolor=PAPER)
        plt.close(fig)
        info["contact"] = str(p)
        report[ep["key"]] = info
        print(ep["key"], [(c["year"], c["km2"], c["vertices"], c["missing"]) for c in info["cuts"]])
    (OUT / "report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
