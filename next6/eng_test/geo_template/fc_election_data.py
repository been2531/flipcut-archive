"""fc_election_data — CSV / GeoJSON loaders + cross-check (no skia / gt import)."""
import csv
import json
import os

TPL = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(TPL, "assets", "election")


def _path(p):
    return p if os.path.isabs(p) else os.path.join(ASSETS, p)


def load_states(geojson="us_states_simplified.geojson"):
    gj = json.load(open(_path(geojson)))
    out = {}
    for f in gj.get("features", []):
        st = (f.get("properties") or {}).get("stusps") or (f.get("properties") or {}).get("id")
        rings = []
        geom = f.get("geometry") or {}
        if geom.get("type") == "Polygon":
            rings.append(geom["coordinates"][0])
        elif geom.get("type") == "MultiPolygon":
            for poly in geom["coordinates"]:
                rings.append(poly[0])
        out[st] = rings
    return out


def load_results_csv(path):
    rows = {}
    with open(_path(path), newline="") as fh:
        for row in csv.DictReader(fh):
            st = row["state"].strip().upper()
            rows[st] = dict(
                state=st,
                called=(row.get("called", "").strip().lower() in ("1", "yes", "true", "called")),
                party=(row.get("party", "U") or "U").strip().upper()[:1],
                house=int(row.get("house_seats", row.get("house", 0)) or 0),
                senate=int(row.get("senate_seats", row.get("senate", 0)) or 0),
                governor=row.get("governor", "").strip().upper()[:1] if row.get("governor") else "",
            )
    return rows


def cross_check_csv(path_a, path_b):
    a = load_results_csv(path_a)
    b = load_results_csv(path_b)
    msgs = []
    keys = sorted(set(a) | set(b))
    for st in keys:
        if st not in a or st not in b:
            msgs.append(f"missing state {st} in one source")
            continue
        for fld in ("called", "party", "house", "senate", "governor"):
            if a[st].get(fld) != b[st].get(fld):
                msgs.append(f"{st}.{fld}: {a[st].get(fld)!r} vs {b[st].get(fld)!r}")
    return (not msgs, msgs)


def gate_cross_check(spec, release=False):
    ec = spec.get("election") or {}
    pair = ec.get("cross_check")
    if not pair or len(pair) != 2:
        return True, []
    ok, msgs = cross_check_csv(pair[0], pair[1])
    return ok, msgs
