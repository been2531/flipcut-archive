"""fc_searoute — realistic maritime routes via searoute-py (Apache-2.0, optional dependency).

Spec helper (episode.json):
  "sea_routes": {
    "ATL_NY_PAR": {"from": [-74.0, 40.7], "to": [2.35, 48.85], "as": "atl_route"}
  }
  then splines / actors reference @atl_route

Library entry recorded in assets/MAP_SOURCES.json under key searoute_py."""
from __future__ import annotations

import json
import os

TPL = os.path.dirname(os.path.abspath(__file__))
LIB_NOTE = dict(
    name="searoute-py",
    source_url="https://github.com/genthalili/geojson-ant-path",
    license="Apache-2.0",
    license_url="https://www.apache.org/licenses/LICENSE-2.0",
    commercial_ok=True,
    credit_line=None,
)


def _import_searoute():
    try:
        import searoute
    except ImportError as e:
        raise ImportError(
            "searoute package not installed (pip install searoute). Required for sea_routes in episode.json."
        ) from e
    return searoute


def route_lonlat(origin, dest, units="naut"):
    """Return list of (lon, lat) from origin/dest as [lon, lat] or (lon, lat)."""
    searoute = _import_searoute()
    o = [float(origin[0]), float(origin[1])]
    d = [float(dest[0]), float(dest[1])]
    feat = searoute.searoute(o, d, units=units)
    coords = feat["geometry"]["coordinates"]
    return [(float(c[0]), float(c[1])) for c in coords]


def register_named(named, spec):
    """Populate named{} from spec['sea_routes'] -> spline lists."""
    for key, cfg in (spec.get("sea_routes") or {}).items():
        if "from" not in cfg or "to" not in cfg:
            raise ValueError(f"sea_routes.{key} needs from + to")
        pts = route_lonlat(cfg["from"], cfg["to"], units=cfg.get("units", "naut"))
        alias = cfg.get("as", key)
        named[alias] = pts
    return named


def simplify(pts, max_pts=120):
    if len(pts) <= max_pts:
        return pts
    step = max(1, len(pts) // max_pts)
    out = pts[::step]
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out
