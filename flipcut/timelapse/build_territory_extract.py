#!/usr/bin/env python3
"""Cliopatria v0.21 → 기원전 근동 소형 추출본 (한 번만 돌린다).

`render_hybrid.py` 의 영토 채색 레이어가 읽는 파일은 173 MB 원본이 아니라 이 추출본이다.
원본을 그대로 json.load 하면 파이썬 객체로 2 GB 급이 되어 1.5 GB 컨테이너에서 판 캐시와
충돌한다. 추출 규칙은 결정적이다:

  · 시간: FromYear ≤ -400 그리고 ToYear ≥ -1600  (앗수르·바빌론·유다·이스라엘·이집트…)
  · 공간: bbox 가 경도 20~60 · 위도 20~48 (레반트·메소포타미아·아나톨리아·이집트)와 겹침

원본: work/timelapse/data/cliopatria/cliopatria_polities_only_v021.geojson
      Cliopatria (Seshat Global History Databank) v0.21 · CC BY 4.0 · 상업 이용 가능
출력: work/timelapse/data/cliopatria/levant_bc.geojson  (~0.9 MB, 163 features)

    python3 build_territory_extract.py
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "data" / "cliopatria" / "cliopatria_polities_only_v021.geojson"
DST = HERE / "data" / "cliopatria" / "levant_bc.geojson"

YEAR_LO, YEAR_HI = -1600, -400          # 이 창과 겹치는 정치체만
LON0, LON1, LAT0, LAT1 = 20.0, 60.0, 20.0, 48.0


def bbox(geom):
    xs, ys = [], []
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    for poly in polys:
        for ring in poly:
            for c in ring:
                xs.append(c[0])
                ys.append(c[1])
    return min(xs), min(ys), max(xs), max(ys) if ys else 0.0


def main():
    d = json.loads(SRC.read_text(encoding="utf-8"))
    out = []
    for f in d["features"]:
        p = f["properties"]
        if not (p["FromYear"] <= YEAR_HI and p["ToYear"] >= YEAR_LO):
            continue
        try:
            b = bbox(f["geometry"])
        except (ValueError, KeyError, TypeError):
            continue
        if b[2] < LON0 or b[0] > LON1 or b[3] < LAT0 or b[1] > LAT1:
            continue
        out.append(dict(type="Feature",
                        properties={k: p[k] for k in
                                    ("Name", "FromYear", "ToYear", "Area", "Type", "Wikipedia")},
                        geometry=f["geometry"]))
    DST.write_text(json.dumps(dict(
        type="FeatureCollection",
        name="cliopatria_levant_bc1600_400 (subset of v0.21, build_territory_extract.py)",
        licence="Cliopatria v0.21 — Seshat Global History Databank, CC BY 4.0",
        features=out), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(out)} features → {DST}  ({DST.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
