"""fc_dot_density_io — load dot-density CSV / GeoJSON (no gt import)."""
import csv
import json
import os

TPL = os.path.dirname(os.path.abspath(__file__))


def load_points(path):
    p = path
    if not os.path.isabs(p):
        p = os.path.join(TPL, "assets", "direction", path)
    if p.endswith(".geojson") or p.endswith(".json"):
        gj = json.load(open(p))
        out = []
        for f in gj.get("features", []):
            geom = f.get("geometry") or {}
            if geom.get("type") != "Point":
                continue
            lon, lat = geom["coordinates"][:2]
            val = float((f.get("properties") or {}).get("value", 1.0))
            out.append(dict(lon=lon, lat=lat, value=val))
        return out
    out = []
    with open(p, newline="") as fh:
        for row in csv.DictReader(fh):
            out.append(dict(lon=float(row["lon"]), lat=float(row["lat"]), value=float(row.get("value", row.get("pop", 1.0)))))
    return out
