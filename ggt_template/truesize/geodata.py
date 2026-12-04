"""Country geometry for the true-size format: polygons, composites, areas.

Source of truth is the archive's Natural Earth 10m admin-0 file
(`flipcut/legacy/geoglobe/assets/ne_10m_countries.geojson`, public domain). It is
13 MB of JSON, so it is simplified once (Douglas–Peucker in lon/lat, 0.02°) into
`truesize/cache/countries_ne10.json`; every render reads the cache and nothing
touches the network.

Three things live here:

* `country()` / `composite()` — geometry, as shapely objects for measurement and
  as flat ring arrays for drawing.
* `area_km2()` — area measured *through the Equal Earth projection*, i.e. the
  area the video actually draws. `PUBLISHED` carries the citable figure for each
  subject (CIA World Factbook / US Census / UN), which is what goes on screen;
  `qc.area_audit` keeps the two honest about each other.
* `DATELINE` helpers — Alaska and Russia cross 180°, so a naive bbox clip cuts
  them in half. `clip_box` unwraps a geometry to a continuous longitude frame
  before clipping.

Why two area numbers: the polygons are land outlines (no territorial water, no
ice-shelf fringe) so they measure 1–2 % under the published totals. Labels quote
the published total — the number a viewer can check — while every animation uses
one uniform pixel scale, so the drawn comparison is exact regardless.
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from shapely.geometry import MultiPolygon, Polygon, box, shape
from shapely.ops import unary_union

from .projection import equal_earth

ROOT = Path(__file__).resolve().parents[1]          # ggt_template/
REPO = ROOT.parent
GEOJSON = REPO / 'flipcut' / 'legacy' / 'geoglobe' / 'assets' / 'ne_10m_countries.geojson'
CACHE = Path(__file__).resolve().parent / 'cache' / 'countries_ne10.json'
SIMPLIFY_DEG = 0.02

# Published land/total areas, km². `src` is what the on-screen source card cites.
PUBLISHED = {
    'Greenland': dict(area=2166086, basis='total', src='CIA World Factbook 2025'),
    'Africa': dict(area=30370000, basis='total', src='UN Statistics Division'),
    'Russia': dict(area=17098246, basis='total', src='CIA World Factbook 2025'),
    'China': dict(area=9596960, basis='total', src='CIA World Factbook 2025'),
    'United States': dict(area=9833517, basis='total', src='US Census 2010'),
    'Alaska': dict(area=1477953, basis='land', src='US Census 2010 (land)'),
    'Hawaii': dict(area=6423, basis='land', src='US Census 2010 (land)'),
    'Lower 48': dict(area=7653005, basis='land', src='US Census 2010 (land: US − Alaska − Hawaii)'),
    'Indonesia': dict(area=1904569, basis='total', src='CIA World Factbook 2025'),
    'India': dict(area=3287263, basis='total', src='CIA World Factbook 2025'),
    'Brazil': dict(area=8515767, basis='total', src='CIA World Factbook 2025'),
    'Australia': dict(area=7692024, basis='total', src='CIA World Factbook 2025'),
    'Europe': dict(area=10180000, basis='total', src='UN Statistics Division'),
}


def published(name):
    rec = PUBLISHED.get(name)
    if not rec:
        raise KeyError(f'no published area for {name!r}; add it to PUBLISHED with its source')
    return rec


# --------------------------------------------------------------------------- raw
@lru_cache(maxsize=1)
def _raw_features():
    doc = json.loads(GEOJSON.read_text(encoding='utf-8'))
    out = {}
    for f in doc['features']:
        p = f['properties']
        name = p.get('NAME') or p.get('ADMIN')
        if not name:
            continue
        out[name] = dict(geom=f['geometry'], continent=p.get('CONTINENT'),
                         iso=p.get('ISO_A3'), name_long=p.get('NAME_LONG') or name)
    return out


@lru_cache(maxsize=1)
def _simplified():
    """{name: geojson geometry simplified to SIMPLIFY_DEG} — cached on disk."""
    if CACHE.is_file():
        try:
            doc = json.loads(CACHE.read_text(encoding='utf-8'))
            return {k: dict(geom=v['geom'], continent=v['continent'], iso=v['iso'])
                    for k, v in doc['countries'].items()}
        except Exception:                                            # noqa: BLE001
            pass
    out = {}
    for name, rec in _raw_features().items():
        g = shape(rec['geom']).simplify(SIMPLIFY_DEG, preserve_topology=True)
        if g.is_empty:
            continue
        out[name] = dict(geom=json.loads(json.dumps(g.__geo_interface__)),
                         continent=rec['continent'], iso=rec['iso'])
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps({'source': str(GEOJSON.relative_to(REPO)),
                                 'simplify_deg': SIMPLIFY_DEG,
                                 'countries': out}, separators=(',', ':')))
    return out


def country(name: str):
    """One admin-0 country as a shapely (Multi)Polygon."""
    rec = _simplified().get(name)
    if rec is None:
        near = [k for k in _simplified() if name.lower() in k.lower()]
        raise KeyError(f'{name!r} not in NE 10m admin-0' + (f'; did you mean {near}?' if near else ''))
    return shape(rec['geom'])


def continent(name: str):
    names = [k for k, v in _simplified().items() if v['continent'] == name]
    if not names:
        raise KeyError(f'no countries with CONTINENT={name!r}')
    return unary_union([country(n) for n in names])


def _shift_lon(g, dx):
    from shapely.affinity import translate
    return translate(g, xoff=dx)


def clip_box(g, lon0, lat0, lon1, lat1, dateline=False):
    """Clip to a lon/lat box, optionally unwrapping across 180° first.

    With `dateline=True` every piece east of 180° is pulled west by 360° so the
    box can be given as a continuous range (Alaska: -170…; Russia: …180).
    """
    if dateline:
        g = unary_union([g, _shift_lon(g, -360.0)])
        g = unary_union([g, _shift_lon(g, +360.0)])
    return g.intersection(box(lon0, lat0, lon1, lat1))


# --------------------------------------------------------------- composites
def _lower48():
    us = country('United States of America')
    return clip_box(us, -125.5, 24.0, -66.5, 49.6)


def _alaska():
    us = country('United States of America')
    main = clip_box(us, -170.0, 50.0, -129.0, 72.0)
    aleut = clip_box(us, 172.0, 50.0, 180.0, 56.0)
    return unary_union([main, aleut])


def _europe():
    """Europe as a continent: European countries clipped to the continent box.

    Overseas parts (French Guiana, Caribbean, Atlantic islands) fall outside the
    box; Russia is included only west of 60°E (the Ural line), which is the
    usual definition of European Russia.
    """
    parts = []
    for name, rec in _simplified().items():
        if rec['continent'] != 'Europe':
            continue
        g = country(name).intersection(box(-25.0, 34.0, 61.0, 72.0))
        if not g.is_empty:
            parts.append(g)
    return unary_union(parts)


COMPOSITES = {
    'United States': lambda: country('United States of America'),
    'Africa': lambda: continent('Africa'),
    'Europe': _europe,
    'Lower 48': _lower48,
    'Alaska': _alaska,
    'Contiguous US': _lower48,
}


@lru_cache(maxsize=32)
def composite(name: str):
    """Named geometry: a composite if one exists, otherwise an admin-0 country."""
    if name in COMPOSITES:
        return COMPOSITES[name]()
    return country(name)


# --------------------------------------------------------------- measurement
def area_km2(g) -> float:
    """Area in km² through the Equal Earth projection (what the video draws)."""
    polys = g.geoms if g.geom_type == 'MultiPolygon' else [g]
    total = 0.0
    for p in polys:
        if p.is_empty or p.geom_type != 'Polygon':
            continue
        for i, ring in enumerate([p.exterior] + list(p.interiors)):
            c = np.asarray(ring.coords, dtype=np.float64)
            if len(c) < 4:
                continue
            lon = _unwrap(c[:, 0])
            x, y = equal_earth(lon, c[:, 1])
            a = abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))) / 2.0
            total += a if i == 0 else -a
    return total


def _unwrap(lon):
    """Make a ring's longitudes continuous (removes ±360 steps at the date line)."""
    lon = np.asarray(lon, dtype=np.float64).copy()
    if len(lon) < 2:
        return lon
    d = np.diff(lon)
    d = (d + 180.0) % 360.0 - 180.0
    return np.concatenate([[lon[0]], lon[0] + np.cumsum(d)])


def unwrap_ring(lonlat):
    """[[lon,lat],…] → same, with continuous longitude (drawing-safe)."""
    c = np.asarray(lonlat, dtype=np.float64)
    if len(c) < 2:
        return c
    lon = _unwrap(c[:, 0])
    return np.stack([lon, c[:, 1]], axis=1)


def rings(g, min_area_km2=1200.0):
    """Flatten a (Multi)Polygon into rings [[lon,lat],…] for drawing.

    Holes are returned as rings too; the renderer paints them back out. Tiny
    islands (< `min_area_km2`) are dropped so a 9:16 frame does not spend time
    drawing specks that read as noise at 1080 px.
    """
    out = []
    polys = g.geoms if g.geom_type == 'MultiPolygon' else [g]
    for p in polys:
        if p.geom_type != 'Polygon' or p.is_empty:
            continue
        if p.area * 12364.0 < min_area_km2:      # deg² → km² at the equator (rough gate)
            continue
        out.append(('ext', unwrap_ring(p.exterior.coords)))
        for h in p.interiors:
            out.append(('hole', unwrap_ring(h.coords)))
    return out


def bbox_proj(g, proj='ee'):
    """Projected bbox (x0, y0, x1, y1) in km."""
    c = np.asarray(g.bounds)                       # lon0, lat0, lon1, lat1
    xs, ys = [], []
    for lon in np.linspace(c[0], c[2], 9):
        for lat in np.linspace(c[1], c[3], 9):
            x, y = equal_earth(lon + (180.0 if proj == 'ee_shift' else 0.0), lat)
            xs.append(float(x)); ys.append(float(y))
    return min(xs), min(ys), max(xs), max(ys)


def sample_points(g, lon_offset=0.0):
    """A few interior-ish lon/lat samples (for label anchoring / camera fits)."""
    pts = []
    polys = g.geoms if g.geom_type == 'MultiPolygon' else [g]
    for p in polys:
        if p.area < 4.0:
            continue
        rp = p.representative_point()
        pts.append((rp.x + lon_offset, rp.y))
    return pts


def km2_text(v):
    """2,166,086 → '2.17M' style is handled in the renderer; this is the raw string."""
    return f'{v:,.0f}'
