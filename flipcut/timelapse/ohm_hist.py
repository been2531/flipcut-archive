#!/usr/bin/env python3
"""OpenHistoricalMap (CC0) dated administrative boundaries -> shapely geojson.

The historical-basemaps sheets stop at 1700 and never draw Congress Poland,
the Duchy of Warsaw or the interwar republic's border steps. OHM carries those
as dated admin_level=2 relations, so each era of the Poland timeline can be
taken from a source that actually states its start/end date.

  python3 ohm_hist.py fetch 2836145 [2836145 ...]   # -> data/ohm/rel_<id>.json
  python3 ohm_hist.py show
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from shapely.geometry import LineString, MultiPolygon, Polygon, mapping, shape
from shapely.ops import polygonize, unary_union

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "ohm"
API = "https://overpass-api.openhistoricalmap.org/api/interpreter"


def _query(q: str, tries=3):
    data = urllib.parse.urlencode({"data": q}).encode()
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(API, data=data,
                                         headers={"User-Agent": "flipcut-research/1.0"})
            with urllib.request.urlopen(req, timeout=180) as r:
                return json.loads(r.read().decode())
        except Exception as e:                       # noqa: BLE001
            last = e
            time.sleep(2 + 3 * i)
    raise RuntimeError(f"overpass failed: {last}")


def _rings(ways):
    """Chain way coordinate lists into closed rings (reversing where needed)."""
    segs = [list(w) for w in ways if len(w) > 1]
    rings = []
    while segs:
        cur = segs.pop(0)
        changed = True
        while changed and (cur[0] != cur[-1]):
            changed = False
            for i, s in enumerate(segs):
                if s[0] == cur[-1]:
                    cur += s[1:]
                elif s[-1] == cur[-1]:
                    cur += list(reversed(s))[1:]
                elif s[-1] == cur[0]:
                    cur = s[:-1] + cur
                elif s[0] == cur[0]:
                    cur = list(reversed(s))[:-1] + cur
                else:
                    continue
                segs.pop(i)
                changed = True
                break
        if cur[0] != cur[-1]:
            cur.append(cur[0])
        rings.append(cur)
    return rings


def fetch(rid: int):
    doc = _query(f"[out:json][timeout:170];rel({rid});out geom;")
    els = [e for e in doc["elements"] if e["type"] == "relation"]
    if not els:
        raise RuntimeError(f"relation {rid} not found")
    rel = els[0]
    outer, inner = [], []
    for m in rel.get("members", []):
        g = m.get("geometry")
        if m["type"] != "way" or not g:
            continue
        coords = [(p["lon"], p["lat"]) for p in g]
        (inner if m.get("role") == "inner" else outer).append(coords)
    # polygonize the outer ring set; islands fall out as separate polygons
    lines = [LineString(r + [r[0]]) for r in _rings(outer)]
    polys = [p for p in polygonize(unary_union(lines)) if p.area > 1e-7]
    if not polys:
        raise RuntimeError(f"relation {rid}: no polygons ({len(outer)} outer ways)")
    holes = []
    for r in _rings(inner):
        hp = Polygon(r)
        if hp.is_valid and hp.area > 1e-7:
            holes.append(hp)
    out = []
    for p in polys:
        mine = [h for h in holes if p.contains(h.representative_point())]
        q = Polygon(p.exterior, [h.exterior for h in mine]) if mine else p
        out.append(q if q.is_valid else q.buffer(0))
    geom = unary_union(out)
    if geom.geom_type == "Polygon":
        geom = MultiPolygon([geom])
    rec = dict(type="FeatureCollection",
               properties={k: v for k, v in rel["tags"].items()
                           if k in ("name", "name:en", "start_date", "end_date",
                                    "admin_level", "border_type", "wikidata")},
               features=[dict(type="Feature", properties={"id": rid},
                              geometry=mapping(geom))])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"rel_{rid}.json").write_text(json.dumps(rec))
    print(f"{rid}: {rel['tags'].get('name:en') or rel['tags'].get('name')} "
          f"{rel['tags'].get('start_date')}..{rel['tags'].get('end_date')} "
          f"parts={len(getattr(geom, 'geoms', [geom]))} bounds={tuple(round(v, 2) for v in geom.bounds)}")
    return geom


def load(rid: int):
    p = OUT / f"rel_{rid}.json"
    if not p.is_file():
        return fetch(rid)
    return shape(json.loads(p.read_text())["features"][0]["geometry"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    if cmd == "fetch":
        for a in sys.argv[2:]:
            fetch(int(a))
    else:
        for p in sorted(OUT.glob("rel_*.json")):
            f = json.loads(p.read_text())
            print(p.name, f["properties"].get("name:en"), f["properties"].get("start_date"),
                  f["properties"].get("end_date"))
