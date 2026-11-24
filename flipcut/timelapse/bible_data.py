#!/usr/bin/env python3
"""Extract the five-empire polities for the Bible-Geography pilot.

Source: Cliopatria / Seshat Global History Databank (CC BY 4.0), a peer-reviewed
year-by-year polity dataset (FromYear..ToYear rows, EPSG:4326, Area in km²).
historical-basemaps was checked first and rejected for this period: its
world_bc1500 / bc1000 / bc700 files carry *identical* geometry for Egypt,
Assyria, Babylonia and "Kingdom of David and Solomon" (verified .equals() == True),
so they cannot show 1400 / 900 / 722 BC as different states.

  python3 bible_data.py        # writes data/bible/<key>.geojson + index
"""
from __future__ import annotations

import json
from pathlib import Path

from shapely.geometry import mapping, shape

HERE = Path(__file__).resolve().parent
CLIO = HERE / "data" / "cliopatria" / "cliopatria_polities_only_v021.geojson"
OUT = HERE / "data" / "bible"
OUT.mkdir(parents=True, exist_ok=True)

# key -> (Cliopatria Name, query year, role)
TARGETS = {
    "egypt_1400": ("New Kingdom of Egypt", -1400),
    "israel_900": ("Kingdom of Israel", -900),
    "judah_900": ("Kingdom of Judah", -900),
    "israel_950": ("Kingdom of Israel", -950),
    "assyria_722": ("Neo-Assyrian Empire", -722),
    "babylon_586": ("Neo-Babylonian Empire", -586),
    "persia_539": ("Achaemenid Empire", -539),
    "rome_100": ("Roman Empire", 100),
    "egypt_600": ("Twenty-sixth Dynasty of Egypt", -600),
}


def extract():
    d = json.loads(CLIO.read_text())
    index = {}
    for key, (name, year) in TARGETS.items():
        hit = None
        for ft in d["features"]:
            p = ft["properties"]
            if p["Name"] == name and p["FromYear"] <= year <= p["ToYear"]:
                hit = (p, shape(ft["geometry"]))
                break
        if hit is None:
            print("MISS", key, name, year)
            continue
        p, g = hit
        ring = dict(type="FeatureCollection",
                    properties=dict(query=name, year=year, row_from=p["FromYear"],
                                    row_to=p["ToYear"], area_km2=round(p["Area"]),
                                    wikidata=p.get("Wikidata"), source="Cliopatria v0.21",
                                    licence="CC BY 4.0"),
                    features=[dict(type="Feature", properties={}, geometry=mapping(g))])
        (OUT / f"{key}.geojson").write_text(json.dumps(ring))
        index[key] = ring["properties"]
        print(f"{key:12s} {name:26s} {year:6d}  row {p['FromYear']}..{p['ToYear']}  "
              f"{p['Area']:,.0f} km²  parts={len(getattr(g, 'geoms', [g]))}")
    (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False))


def load(key):
    d = json.loads((OUT / f"{key}.geojson").read_text())
    return d["properties"], shape(d["features"][0]["geometry"])


if __name__ == "__main__":
    extract()
