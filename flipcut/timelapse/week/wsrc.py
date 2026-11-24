#!/usr/bin/env python3
"""Shared geometry/plate builder for the seven-episode week batch.

The visual language is not re-implemented here: palettes, `draw_polygon`,
`draw_dash`, `smooth_geom`, `chaikin`, `Cam` all come from `../render.py`, so a
week episode is drawn by the same code as the reviewed Poland prototype. What
this module adds is the part the batch needs and the prototype hard-coded:

  * the camera is per episode (lon0, lon1, lat_top, plate height), not global;
  * every state is described by a *spec* in `episodes.py` — a list of fills,
    border years and overlays — so no year, place or polygon is copied per cut;
  * the data source of each fill is explicit: CShapes 2.0 (dated rows) or
    historical-basemaps (a year file), or a polygon of treaty coordinates.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString, MultiPolygon, Polygon, box as sbox, shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
TL = HERE.parent
sys.path.insert(0, str(TL))
import render as R  # noqa: E402

DATA = TL / "data"
NE_SHP = "/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp"
S = R.S                      # 2x supersample, as in the prototype
W = 1080                     # plate width in output px
MAP_H_FULL = 1640            # height of the map area inside the 1080x1920 frame
BAND = 280
R_EARTH = 6371.0088

ACCENT = R.GOLD              # main territory (warm gold, as the prototype)
ACCENT2 = R.SOVIET           # second party / second colour
CONTEST = (120, 96, 58)      # contested ground in a hatch
PALETTE = {"c1": ACCENT, "c2": ACCENT2, "c3": R.GERMAN, "c4": (74, 82, 86)}


# ------------------------------------------------------------------ camera
def camera(lon0, lon1, lat_top, map_h):
    """Conformal Mercator camera: same class the prototype uses, per episode."""
    return R.Cam(lon0, lon1, lat_top, W * S, int(round(map_h * S)))


def merc_span(lon0, lon1, map_h):
    return (lon1 - lon0) * map_h / W


def lat_bottom_lon_span(cam_lon0, cam_lon1, lat_top, map_h):
    ytop = R.geo.merc(cam_lon0, lat_top)[1]
    ybot = ytop - merc_span(cam_lon0, cam_lon1, map_h)
    return math.degrees(2 * math.atan(math.exp(math.radians(ybot))) - math.pi / 2)


# ------------------------------------------------------------------ data
_land_cache = {}


def ne_land(region):
    """Natural Earth 10m land clipped to the camera region (the sea/land plate)."""
    key = tuple(round(v, 2) for v in region.bounds)
    if key in _land_cache:
        return _land_cache[key]
    import shapefile

    r = shapefile.Reader(NE_SHP)
    geoms = []
    for shp in r.iterShapes():
        b = shp.bbox
        if b[2] < region.bounds[0] or b[0] > region.bounds[2]:
            continue
        if b[3] < region.bounds[1] or b[1] > region.bounds[3]:
            continue
        g = shape(shp.__geo_interface__)
        if not g.is_valid:
            g = g.buffer(0)
        geoms.append(g.intersection(region))
    land = unary_union([g for g in geoms if not g.is_empty])
    if land.geom_type == "Polygon":
        land = MultiPolygon([land])
    coast = R.geo.linework(land)
    # rivers only where they help: inside the region, short segments
    r2 = shapefile.Reader(str(DATA / "ne_rivers/ne_10m_rivers_lake_centerlines.shp"))
    fields = [f[0] for f in r2.fields[1:]]
    rivers = []
    for rec, shp in zip(r2.iterRecords(), r2.iterShapes()):
        d = dict(zip(fields, rec))
        if d.get("featurecla") not in ("River", "Lake Centerline"):
            continue
        b = shp.bbox
        if b[2] < region.bounds[0] or b[0] > region.bounds[2]:
            continue
        if b[3] < region.bounds[1] or b[1] > region.bounds[3]:
            continue
        pts = [(x, y) for x, y in shp.points]
        if len(pts) > 1:
            rivers.append(pts)
    out = dict(land=land, land_in=land.buffer(-0.03), coast=coast, rivers=rivers)
    _land_cache[key] = out
    return out


_cs_rows = None


def cs_all(region):
    """CShapes 2.0 rows touching the region, with dates and the db area field."""
    global _cs_rows
    if _cs_rows is None:
        import shapefile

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
        _cs_rows = rows
    b = region.bounds
    out = []
    for row in _cs_rows:
        gb = row["geom"].bounds
        if gb[2] < b[0] or gb[0] > b[2] or gb[3] < b[1] or gb[1] > b[3]:
            continue
        out.append(row)
    return out


def _clean(g):
    g = shape(g) if isinstance(g, dict) else g
    if not g.is_valid:
        g = g.buffer(0)
    if g.geom_type == "GeometryCollection":
        polys = [p for p in g.geoms if p.geom_type in ("Polygon", "MultiPolygon")]
        g = unary_union(polys) if polys else Polygon()
    return g


def shift_am(g):
    """Fold -180..0 longitudes into +180..360 for the one shape that straddles 180."""
    b = g.bounds
    if b[0] < -100 and b[2] > 100:
        from shapely.ops import transform
        return transform(lambda x, y, z=None: (x + 360 if x < 0 else x, y), g)
    return g


class Src:
    """The data on disk for one episode's camera: NE plate + CShapes + hb years."""

    def __init__(self, ep):
        self.ep = ep
        c = ep["cam"]
        pad = 6.0
        self.region = sbox(c["lon0"] - pad, c["lat_bot"] - pad, c["lon1"] + pad, c["lat_top"] + pad)
        self.plate = ne_land(self.region)
        self.rows = cs_all(self.region)
        self._cs_cache = {}
        self._names_cache = {}
        self._hb_cache = {}

    # ---- CShapes
    def cs(self, date, name):
        key = (date, name)
        if key in self._cs_cache:
            return self._cs_cache[key]
        y, m, d = (int(x) for x in date.split("-"))
        t = dt.date(y, m, d)
        best = None
        for row in self.rows:
            if row["name"] != name or not (row["start"] <= t <= row["end"]):
                continue
            if best is None or (row["end"] - row["start"]) < (best["end"] - best["start"]):
                best = row
        if best is None:
            raise KeyError(f"CShapes {name} @ {date} not in region")
        g = _clean(shift_am(best["geom"]))
        clamped = min(max(best["start"], t), best["end"])
        g = g.intersection(self.region)
        self._cs_cache[key] = (g, best["area_db"], clamped)
        return self._cs_cache[key]

    def cs_names(self, date):
        if date in self._names_cache:
            return self._names_cache[date]
        y, m, d = (int(x) for x in date.split("-"))
        t = dt.date(y, m, d)
        best = {}
        for row in self.rows:
            if not (row["start"] <= t <= row["end"]):
                continue
            cur = best.get(row["name"])
            if cur is None or (row["end"] - row["start"]) < (cur["end"] - cur["start"]):
                best[row["name"]] = row
        out = {n: _clean(shift_am(r["geom"])).intersection(self.region) for n, r in best.items()}
        self._names_cache[date] = out
        return out

    # ---- historical-basemaps
    def hb(self, year):
        if year in self._hb_cache:
            return self._hb_cache[year]
        d = json.loads((DATA / f"world_{year}.geojson").read_text())
        acc = {}
        for ft in d["features"]:
            name = (ft["properties"].get("NAME") or "").strip()
            g = shape(ft["geometry"])
            if not g.is_valid:
                g = g.buffer(0)
            g = shift_am(g)
            if not g.intersects(self.region):
                continue
            acc.setdefault(name, []).append(g)
        out = {}
        for n, gs in acc.items():
            g = unary_union(gs)
            g = _clean(g).intersection(self.region)
            # digitised at low resolution: round it off, then clip to the NE coast
            if not g.is_empty:
                g = R.smooth_geom(g, 2).intersection(self.plate["land"].buffer(0.04))
            out[n] = g
        self._hb_cache[year] = out
        return out

    # ---- spec resolution
    def geom(self, spec):
        kind = spec[0]
        if kind == "cs":
            return self.cs(spec[1], spec[2])[0]
        if kind == "hb":
            return self.hb(int(spec[1]))[spec[2]]
        if kind == "u":
            return unary_union([self.geom(s) for s in spec[1]])
        if kind == "m":
            g = self.geom(spec[1])
            for s in spec[2]:
                g = g.difference(self.geom(s))
            return g
        if kind == "pts":
            g = Polygon(spec[1]).buffer(0)
            return _clean(g)
        if kind == "ne":
            import shapefile
            r = shapefile.Reader(NE_SHP)
            for rec, shp in zip(r.iterRecords(), r.iterShapes()):
                if str(dict(zip([f[0] for f in r.fields[1:]], rec))["NAME"]) == spec[1]:
                    return _clean(shape(shp.__geo_interface__)).intersection(self.region)
            raise KeyError(spec[1])
        raise ValueError(spec)


def sph_area(geom):
    """Spherical km^2 of a lon/lat polygon (band integration, as in verify3)."""
    total = 0.0
    for p in getattr(geom, "geoms", [geom]):
        if p.geom_type != "Polygon":
            continue
        s = 0.0
        for ring in [p.exterior] + list(p.interiors):
            xs = list(ring.coords)
            if len(xs) < 3:
                continue
            a = 0.0
            for i in range(len(xs) - 1):
                l0, p0 = math.radians(xs[i][0]), math.radians(xs[i][1])
                l1, p1 = math.radians(xs[i + 1][0]), math.radians(xs[i + 1][1])
                a += (l1 - l0) * (2 + math.sin(p0) + math.sin(p1))
            s += a * R_EARTH * R_EARTH / 2.0
        total += abs(s)
    return abs(total)


# ------------------------------------------------------------------ drawing
def layer(size):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def plate(cam, src):
    """Sea, land, rivers, coast — built once per episode and reused for every cut."""
    w, h = cam.w, cam.h
    img = Image.new("RGBA", (w, h), R.SEA + (255,))
    lay = layer((w, h))
    R.draw_polygon(lay, src.plate["land"], fill=R.LAND + (255,))
    img = Image.alpha_composite(img, lay)
    rl = layer((w, h))
    rd = ImageDraw.Draw(rl)
    for coords in src.plate["rivers"]:
        for a, b in zip(coords, coords[1:]):
            if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 0.35:
                continue
            rd.line([cam.px(*a), cam.px(*b)], fill=R.RIVER + (150,), width=3)
    img = Image.alpha_composite(img, rl)
    cl = layer((w, h))
    for coords in src.plate["coast"]:
        pts = cam.ring(coords)
        if len(pts) > 1:
            ImageDraw.Draw(cl).line(pts, fill=R.COAST + (255,), width=3, joint="curve")
    return Image.alpha_composite(img, cl)


def border_layer(cam, src, date=None, hb_year=None):
    """Neighbour borders of one year, clipped to land so no ghost line floats at sea."""
    lay = layer((cam.w, cam.h))
    d = ImageDraw.Draw(lay)
    if hb_year is not None:
        feats = list(src.hb(int(hb_year)).values())
        coords = [c for g in feats for c in R.geo.linework(g)]
    elif date is not None:
        coords = [c for g in src.cs_names(date).values() for c in R.geo.linework(g)]
    else:
        return lay
    land_in = src.plate["land_in"]
    for c in coords:
        try:
            ln = LineString(c).intersection(land_in)
        except Exception:
            continue
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type != "LineString" or part.length < 0.04:
                continue
            pts = list(part.coords)
            for a, b in zip(pts, pts[1:]):
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1.2:
                    continue
                d.line([cam.px(*a), cam.px(*b)], fill=R.NEIGHBOUR + (235,), width=3)
    return lay


def hatch(layer_img, geom, color=CONTEST, spacing=26, width=2):
    """45-degree hatch inside a polygon: contested ground, drawn as texture not fill."""
    w, h = layer_img.size
    hatch_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(hatch_img)
    step = spacing * 1.42
    for i in range(-h, w + h, int(step)):
        d.line([(i, 0), (i + h, h)], fill=color + (255,), width=width)
    m = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(m)
    g = geom
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon":
            continue
        md.polygon(R.CAM.ring(p.exterior.coords), fill=255)
        for r in p.interiors:
            md.polygon(R.CAM.ring(r.coords), fill=0)
    a = hatch_img.getchannel("A").point(lambda v: v)
    hatch_img.putalpha(Image.composite(a, Image.new("L", (w, h), 0), m))
    return Image.alpha_composite(layer_img, hatch_img)


def dashed(layer_img, coords, color=R.GHOST, width=4, dash=(18, 13)):
    R.draw_dash(layer_img, list(coords), color + (225,), width=width, dash=dash)
    return layer_img


def map_image(cam, src, cut):
    """One state: plate + neighbour borders + fills + outlines + overlays."""
    R.CAM = cam                      # render.draw_polygon/draw_dash read this global
    img = plate(cam, src)
    bg = cut.get("bg")
    if isinstance(bg, tuple):
        img = Image.alpha_composite(img, border_layer(cam, src, hb_year=bg[1]))
    elif bg:
        kind, date = bg.split(":", 1)
        img = Image.alpha_composite(img, border_layer(cam, src, date=date))
    land = src.plate["land"]
    fill = layer((cam.w, cam.h))
    line = layer((cam.w, cam.h))
    for i, spec in enumerate(cut.get("focus", [])):
        g = src.geom(spec)
        slot = spec[3] if len(spec) > 3 else ("c1" if i % 2 == 0 else "c2")
        col = R.blend(R.LAND, PALETTE[slot], 0.52)
        R.draw_polygon(fill, g, fill=col + (255,), mask=land)
        R.draw_polygon(line, g, outline=(56, 41, 20, 255), width=5, mask=land)
    img = Image.alpha_composite(img, fill)
    ov = layer((cam.w, cam.h))
    for spec in cut.get("overlay", []):
        kind = spec[0]
        if kind == "ghost":
            g = src.geom(spec[1])
            for coords in [list(p.exterior.coords) for p in getattr(g, "geoms", [g])]:
                ln = LineString(coords).intersection(land)
                for part in getattr(ln, "geoms", [ln]):
                    if part.geom_type == "LineString" and part.length > 0.04:
                        dashed(ov, part.coords, R.GHOST, 4, (18, 13))
        elif kind == "dash":
            dashed(ov, spec[1], spec[2] if len(spec) > 2 else (25, 19, 13), 8 if len(spec) > 3 and spec[3] == "thick" else 4,
                   (27, 15) if len(spec) > 3 and spec[3] == "thick" else (18, 13))
        elif kind == "hatch":
            g = src.geom(spec[1])
            ov = hatch(ov, g)
        elif kind == "outline":
            g = src.geom(spec[1])
            R.draw_polygon(ov, g, outline=spec[2] + (240,), width=spec[3] if len(spec) > 3 else 4, mask=land)
    img = Image.alpha_composite(img, ov)
    img = Image.alpha_composite(img, line)
    return img
