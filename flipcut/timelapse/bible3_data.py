#!/usr/bin/env python3
"""v3 확장 영토 추출 — `bible_data.py` 와 같은 Cliopatria 스키마로 2종만 추가한다.

  macedon_332  "Macedonian Empire"  -332   (알렉산더의 레반트·이집트 정복기)
  rome_70      "Roman Empire"         70   (예루살렘 성전 파괴)

`bible_data.TARGETS` 는 v2에서 이미 쓰인 키만 담고 있어 손대지 않고,
같은 소스·같은 properties 규약으로 파일만 늘린다(172 MB 원본은 라인 스트리밍).

  python3 bible3_data.py
"""
from __future__ import annotations

import json
from pathlib import Path

from shapely.geometry import mapping, shape

HERE = Path(__file__).resolve().parent
CLIO = HERE / "data" / "cliopatria" / "cliopatria_polities_only_v021.geojson"
OUT = HERE / "data" / "bible"

EXTRA = {
    "macedon_332": ("Macedonian Empire", -332),
    "rome_70": ("Roman Empire", 70),
}


def extract():
    want = dict(EXTRA)
    index = json.loads((OUT / "index.json").read_text())
    with CLIO.open() as f:
        for line in f:
            if '"Name"' not in line:
                continue
            s = line.strip().rstrip(",")
            if not s.startswith("{"):
                continue
            try:
                ft = json.loads(s)
            except Exception:
                continue
            p = ft.get("properties", {})
            name = p.get("Name")
            for key, (wname, year) in list(want.items()):
                if name != wname or not (p["FromYear"] <= year <= p["ToYear"]):
                    continue
                g = shape(ft["geometry"])
                ring = dict(
                    type="FeatureCollection",
                    properties=dict(query=wname, year=year, row_from=p["FromYear"],
                                    row_to=p["ToYear"], area_km2=round(p["Area"]),
                                    wikidata=p.get("Wikidata"), source="Cliopatria v0.21",
                                    licence="CC BY 4.0"),
                    features=[dict(type="Feature", properties={}, geometry=mapping(g))],
                )
                (OUT / f"{key}.geojson").write_text(json.dumps(ring))
                index[key] = ring["properties"]
                print(f"{key:12s} {wname:20s} {year:6d}  row {p['FromYear']}..{p['ToYear']}  "
                      f"{p['Area']:,.0f} km²  parts={len(getattr(g, 'geoms', [g]))}")
                del want[key]
            if not want:
                break
    (OUT / "index.json").write_text(json.dumps(index, indent=1, ensure_ascii=False))
    for key in want:
        print("MISS", key, want[key])


if __name__ == "__main__":
    extract()
