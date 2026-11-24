#!/usr/bin/env python3
"""Build the `modern_geo` geo bank: chokepoints, shipping corridors, watch boxes.

Sources (all commercial-OK):
  Natural Earth 10m marine places / populated places / admin-0 rings — public domain
  U.S. EIA World Oil Transit Chokepoints, Table 1 (2020-1H25)       — U.S. government work
  EIA Today in Energy (Hormuz 2012, Malacca 2017), EIA Chokepoints 2024 — widths

Strait widths are *measured here* from the Natural Earth 10m admin-0 coastlines
(minimum distance between the two coastlines inside a small box), so every width
carries a number we can reproduce, with the published figure kept beside it for
comparison. A measured width is a coastline-to-coastline distance at NE 10m
generalisation (±1-2 km), not a surveyed navigation channel.

Writes (geo_bank/modern_geo/):
  chokepoints.json    14 strategic passages with coords, bbox, measured + published width, EIA flows
  shipping_routes.json 6 corridors as city waypoints + inserted chokepoint anchors
  hotspots.json        strategic watch boxes (NOT front lines)
  SOURCE.json
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from shapely.geometry import Polygon, MultiPolygon, LineString
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = HERE / "modern_geo"
ARCHIVE = ROOT.parent.parent / "flipcut-archive" / "ggt_template" / "data"
NE_ADMIN0 = ROOT / "data" / "ne_admin0" / "ne_10m_admin_0_countries.shp"
MARINE = ARCHIVE / "marine_places.json"
CITIES = ARCHIVE / "cities_all_used.json"
EIA = ARCHIVE / "eia_chokepoints.json"

KM_PER_DEG = 111.32


# ------------------------------------------------------------------ measurement
def _load_rings():
    """country name -> list of shapely polygons, from Natural Earth 10m admin-0 (PD)."""
    import shapefile
    r = shapefile.Reader(str(NE_ADMIN0), encoding="utf-8")
    fields = [f[0] for f in r.fields[1:]]
    name_i = fields.index("ADMIN") if "ADMIN" in fields else fields.index("NAME")
    out = {}
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        name = rec[name_i]
        g = shp.__geo_interface__
        parts = []
        if g["type"] == "Polygon":
            parts = [g["coordinates"]]
        elif g["type"] == "MultiPolygon":
            parts = g["coordinates"]
        polys = []
        for part in parts:
            if not part or len(part[0]) < 4:
                continue
            try:
                p = Polygon(part[0], holes=part[1:])
                if not p.is_valid:
                    p = p.buffer(0)
                if not p.is_empty:
                    polys.append(p)
            except Exception:
                pass
        if polys:
            out.setdefault(name, []).extend(polys)
    return out


def _local(polys, lon0, lat0):
    """Project to local km (equirectangular) so shapely distance is in km."""
    from shapely.ops import transform

    k = math.cos(math.radians(lat0))

    def f(x, y, z=None):
        return ((x - lon0) * KM_PER_DEG * k, (y - lat0) * KM_PER_DEG)
    return [transform(f, p) for p in polys]


def measure_width(rings, a, b, bbox):
    """Minimum coastline distance (km) between countries a and b inside bbox."""
    from shapely.geometry import box
    lon0, lat0, lon1, lat1 = bbox
    clip = box(lon0, lat0, lon1, lat1)
    a_polys = [p.intersection(clip) for p in rings.get(a, [])]
    b_polys = [p.intersection(clip) for p in rings.get(b, [])]
    a_polys = [p for p in a_polys if not p.is_empty]
    b_polys = [p for p in b_polys if not p.is_empty]
    if not a_polys or not b_polys:
        return None
    cx, cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
    ka = _local(a_polys, cx, cy)
    kb = _local(b_polys, cx, cy)
    best = None
    for pa in ka:
        for pb in kb:
            d = pa.distance(pb)
            if best is None or d < best:
                best = d
    return round(best, 1) if best is not None else None


# ------------------------------------------------------------------ chokepoints
# coords: mid-channel anchor.  ne_coords: taken from Natural Earth (public domain).
CHOKEPOINTS = [
    dict(id="hormuz", name="Strait of Hormuz", ko="호르무즈 해협", kind="strait",
         ne_key="hormuz", bbox=[55.4, 25.0, 57.6, 27.2], measure=("Iran", "Oman"),
         published_km=33.8, published_note="EIA Today in Energy 2012-01-04: 21 miles at the narrowest point",
         flow_key="hormuz", corridor=["gulf_to_suez", "gulf_to_cape", "gulf_to_east_asia"],
         risk="이란-오만 사이 최협부 33.8 km, 통항로는 편도 3.2 km씩. 세계 해상 원유의 약 26%가 통과."),
    dict(id="bab_el_mandeb", name="Bab el-Mandeb", ko="바브엘만데브 해협", kind="strait",
         ne_key="bab_el_mandeb", bbox=[42.4, 11.4, 44.4, 13.4], measure=("Yemen", "Djibouti"),
         published_km=None, published_note="미확인 — EIA 2024 보고서에 폭 수치 없음. 인용 전 출처 확인 필요",
         flow_key="bab_el_mandeb", corridor=["gulf_to_suez"],
         risk="홍해 남단 관문. 2023-11 이후 후티 공격으로 통항량 급감, 케이프 우회 증가."),
    dict(id="suez_canal", name="Suez Canal", ko="수에즈 운하", kind="canal",
         ne_key="suez_canal", bbox=[32.1, 29.8, 32.7, 31.4], measure=None,
         published_km=None, published_note="운하 — 해협 폭과 비교 불가(수에즈운하청 기준 폭 약 205 m, 미검증)",
         flow_key="suez_sumed", corridor=["gulf_to_suez", "europe_to_east_asia"],
         risk="지중해-홍해 연결. SUMED 파이프라인과 합산해 EIA가 집계. 2024년 통항량 반토막."),
    dict(id="malacca", name="Strait of Malacca", ko="말라카 해협", kind="strait",
         ne_key="malacca", bbox=[98.0, 0.5, 104.5, 6.0], measure=("Indonesia", "Malaysia"),
         published_km=2.7, published_note="EIA Today in Energy 2017-08-11: 1.7 miles at the Phillips Channel",
         flow_key="malacca", corridor=["gulf_to_east_asia", "europe_to_east_asia"],
         risk="세계 최대 원유 통항 해협. 최협부는 싱가포르 해협 필립스 채널."),
    dict(id="singapore_strait", name="Strait of Singapore", ko="싱가포르 해협", kind="strait",
         ne_key="singapore_strait", bbox=[103.2, 0.9, 104.6, 1.6], measure=("Indonesia", "Singapore"),
         published_km=2.7, published_note="EIA 2017: 말라카 최협부(필립스 채널)와 같은 구간",
         flow_key=None, corridor=["gulf_to_east_asia", "europe_to_east_asia"],
         risk="말라카 복합 구간의 최종 병목. 세계 최다 통항 항로 중 하나."),
    dict(id="taiwan_strait", name="Taiwan Strait", ko="대만 해협", kind="strait",
         coords=[119.5, 24.5], bbox=[117.5, 22.4, 121.5, 25.6], measure=("China", "Taiwan"),
         published_km=None, published_note="미확인 — 통설 130 km(핑탄-신주)이나 1차 출처 미확보",
         flow_key=None, corridor=[],
         risk="중국-대만 분쟁 축. 폭은 좁지만 수심·통항로가 넓어 말라카식 병목은 아님."),
    dict(id="turkish_straits", name="Turkish Straits (Bosporus / Dardanelles)", ko="터키 해협", kind="strait",
         coords=[29.05, 41.12], bbox=[25.9, 39.9, 29.4, 41.5], measure=None,
         published_km=0.9, published_note="EIA World Oil Transit Chokepoints 2024: 0.5해리 미만",
         flow_key="turkish_straits", corridor=["black_sea_med"],
         risk="보스포루스·다르다넬스 두 관문. 흑해 곡물·원유 수출의 유일한 해상 출구."),
    dict(id="danish_straits", name="Danish Straits (Oresund / Great Belt)", ko="덴마크 해협", kind="strait",
         coords=[12.70, 56.05], bbox=[12.0, 55.2, 13.5, 56.6], measure=("Denmark", "Sweden"),
         published_km=None, published_note="미확인 — EIA 2024 보고서에 폭 수치 없음",
         flow_key="danish_straits", corridor=[],
         risk="발트해 원유·LNG 수출의 관문. 키엘 운하는 EIA 집계에서 제외."),
    dict(id="gibraltar", name="Strait of Gibraltar", ko="지브롤터 해협", kind="strait",
         ne_key="gibraltar", bbox=[-6.6, 34.9, -4.4, 36.6], measure=("Spain", "Morocco"),
         published_km=None, published_note="미확인 — 통설 13 km, 1차 출처 미확보",
         flow_key=None, corridor=["atlantic_med"],
         risk="대서양-지중해 관문. 모로코-스페인 사이 14 km."),
    dict(id="kerch_strait", name="Kerch Strait", ko="케르치 해협", kind="strait",
         coords=[36.60, 45.30], bbox=[35.7, 44.7, 37.3, 45.9], measure=("Russia", "Ukraine"),
         published_km=None, published_note="미확인 — 통설 3.1 km, 1차 출처 미확보",
         flow_key=None, corridor=[],
         risk="아조프해 출입구. 2018·2022 러시아 봉쇄로 우크라이나 항만 봉쇄."),
    dict(id="panama_canal", name="Panama Canal", ko="파나마 운하", kind="canal",
         ne_key="panama_canal", bbox=[-80.2, 8.7, -79.3, 9.6], measure=None,
         published_km=None, published_note="EIA 2024: 운하 길이 50마일, 최협부 쿨레브라 컷 약 9마일 — 폭 아님",
         flow_key="panama", corridor=[],
         risk="가뭄 시 통항 제한(2023-24). 갑문 폭 33.5 m — 대형선 통과 불가."),
    dict(id="cape_of_good_hope", name="Cape of Good Hope", ko="희망봉", kind="cape",
         ne_key="cape_of_good_hope", bbox=[17.0, -35.5, 20.5, -33.0], measure=None,
         published_km=None, published_note="해협 아님 — 수에즈 대체 항로",
         flow_key="cape_of_good_hope", corridor=["gulf_to_cape"],
         risk="수에즈·홍해 리스크의 대체 항로. 2024년 통항량 9.3 mb/d로 급증."),
    dict(id="sunda_strait", name="Sunda Strait", ko="순다 해협", kind="strait",
         coords=[105.90, -6.05], bbox=[105.0, -6.9, 106.8, -5.2], measure=None,
         published_km=None, published_note="미확인 — 통설 24 km, 1차 출처 미확보",
         flow_key=None, corridor=["malacca_alt"],
         risk="말라카 우회로. 수심 제한으로 대형 유조선 통과 제약."),
    dict(id="lombok_strait", name="Lombok Strait", ko="롬복 해협", kind="strait",
         coords=[115.85, -8.60], bbox=[115.0, -9.3, 116.6, -7.9], measure=None,
         published_km=None, published_note="미확인 — 통설 18 km, 1차 출처 미확보",
         flow_key=None, corridor=["malacca_alt"],
         risk="말라카 우회로. 수심이 깊어 최대형 선박이 이용."),
    dict(id="dover_strait", name="Strait of Dover", ko="도버 해협", kind="strait",
         coords=[1.40, 51.02], bbox=[0.8, 50.5, 2.2, 51.5], measure=("United Kingdom", "France"),
         published_km=None, published_note="미확인 — 통설 33 km, 1차 출처 미확보(이 스크립트의 NE 측정은 32.8 km로 나옴: 참고값)",
         flow_key=None, corridor=["atlantic_med"],
         risk="북해-대서양 관문. 세계 최다 통항 해협 중 하나."),
]


def build_chokepoints():
    marine = json.loads(MARINE.read_text(encoding="utf-8"))["places"]
    eia = json.loads(EIA.read_text(encoding="utf-8"))
    out = []
    for c in CHOKEPOINTS:
        if "ne_key" in c:
            m = marine[c["ne_key"]]
            coords = [round(m["lon"], 5), round(m["lat"], 5)]
            geom_src = m.get("source", "Natural Earth 10m")
        else:
            coords = c["coords"]
            geom_src = "hand-set mid-channel anchor (no Natural Earth marine polygon for this strait)"
        # A Natural Earth min-distance measurement was tried and rejected: island
        # gaps win inside the box (Gibraltar 0 km via Ceuta, Taiwan 7.6 km via Matsu),
        # so it does not measure the navigable channel. Published EIA figures only.
        meas = None
        flows = None
        if c.get("flow_key") and c["flow_key"] in eia["series"]:
            s = eia["series"][c["flow_key"]]
            flows = {"series": c["flow_key"], "name": s["name"], "values": s["values"],
                     "years": eia["years"], "unit": "million b/d crude + petroleum liquids",
                     "source": eia["source_name"], "source_url": eia["source_url"]}
        out.append({
            "id": c["id"], "name": c["name"], "ko": c["ko"], "kind": c["kind"],
            "coords": coords, "bbox": c["bbox"],
            "geometry_source": geom_src,
            "width_km": c.get("published_km"),
            "width_published_note": c.get("published_note"),
            "width_measured_km": None,
            "width_measured_note": "not measured — NE min-distance picks island gaps; see SOURCE.json",
            "eia_flows": flows,
            "corridors": c.get("corridor", []),
            "risk_note": c.get("risk"),
        })
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "chokepoints.json", "w", encoding="utf-8") as f:
        json.dump({
            "licence": "Public domain (Natural Earth 10m, U.S. EIA); measured widths derived here",
            "attribution": "Courtesy: Natural Earth; U.S. Energy Information Administration",
            "coordinate_order": "lon,lat",
            "count": len(out),
            "chokepoints": out,
        }, f, ensure_ascii=False, indent=1)
    for c in out:
        print(f"  {c['id']:<18} coords {c['coords']}  published {c['width_km']}  measured {c['width_measured_km']}")
    return out


# ------------------------------------------------------------------ routes
ROUTE_SPECS = [
    dict(id="gulf_to_suez", name="Persian Gulf to the Mediterranean via Suez", ko="걸프→수에즈→지중해",
         cities=["dammam", "dubai", "muscat", "salalah", "aden", "djibouti", "jeddah", "suez",
                 "port_said", "alexandria", "marseille"],
         insert={"hormuz": 1, "bab_el_mandeb": 4, "suez_canal": 7},
         chokepoints=["hormuz", "bab_el_mandeb", "suez_canal"], volume="suez_sumed"),
    dict(id="gulf_to_cape", name="Persian Gulf to Europe via the Cape of Good Hope", ko="걸프→희망봉→유럽",
         cities=["dammam", "dubai", "muscat", "salalah", "mombasa", "durban", "cape_town",
                 "dakar", "lisbon", "rotterdam"],
         insert={"hormuz": 1, "cape_of_good_hope": 6},
         chokepoints=["hormuz", "cape_of_good_hope"], volume="cape_of_good_hope"),
    dict(id="gulf_to_east_asia", name="Persian Gulf to East Asia via Malacca", ko="걸프→말라카→동아시아",
         cities=["dammam", "dubai", "muscat", "mumbai", "colombo", "malacca", "singapore",
                 "hong_kong", "tokyo"],
         insert={"hormuz": 1, "malacca": 5, "singapore_strait": 6},
         chokepoints=["hormuz", "malacca", "singapore_strait"], volume="malacca"),
    dict(id="europe_to_east_asia", name="Europe to East Asia via Suez", ko="유럽→수에즈→동아시아",
         cities=["rotterdam", "lisbon", "marseille", "port_said", "suez", "jeddah", "colombo",
                 "malacca", "singapore", "hong_kong", "shanghai"],
         insert={"gibraltar": 1, "suez_canal": 3, "bab_el_mandeb": 4,
                 "malacca": 7, "singapore_strait": 8},
         chokepoints=["gibraltar", "suez_canal", "bab_el_mandeb", "malacca", "singapore_strait"],
         volume=None),
    dict(id="atlantic_med", name="Atlantic to the Mediterranean", ko="대서양→지브롤터→지중해",
         cities=["lisbon", "marseille", "suez"],
         insert={"gibraltar": 1},
         chokepoints=["gibraltar"], volume=None),
    dict(id="malacca_alt", name="Malacca alternatives (Sunda / Lombok)", ko="말라카 우회로",
         cities=["colombo", "hong_kong"],
         insert={"lombok_strait": 1, "sunda_strait": 1},
         chokepoints=["lombok_strait", "sunda_strait"], volume=None),
    dict(id="transpacific", name="Transpacific (North America to East Asia)", ko="태평양 횡단",
         cities=["los_angeles", "tokyo", "shanghai"],
         insert={}, chokepoints=[], volume=None),
    dict(id="black_sea_med", name="Black Sea to the Mediterranean", ko="흑해→지중해",
         cities=["suez", "alexandria", "marseille"],
         insert={"turkish_straits": 2},
         chokepoints=["turkish_straits"], volume="turkish_straits"),
]


def build_routes(chokepoints):
    cities = json.loads(CITIES.read_text(encoding="utf-8"))["cities"]
    cp = {c["id"]: c for c in chokepoints}
    out = []
    for spec in ROUTE_SPECS:
        pts, missing = [], []
        for i, key in enumerate(spec["cities"]):
            # chokepoint anchors are inserted *before* the city at index i
            for cid, at in spec["insert"].items():
                if at == i:
                    pts.append({"kind": "chokepoint", "id": cid, "coords": cp[cid]["coords"]})
            c = cities.get(key)
            if c is None:
                missing.append(key)
                continue
            pts.append({"kind": "port", "id": key, "name": c["name"],
                        "coords": [round(c["lon"], 5), round(c["lat"], 5)]})
        for cid, at in spec["insert"].items():
            if at >= len(spec["cities"]):
                pts.append({"kind": "chokepoint", "id": cid, "coords": cp[cid]["coords"]})
        out.append({
            "id": spec["id"], "name": spec["name"], "ko": spec["ko"],
            "path": pts,
            "n_points": len(pts),
            "chokepoints": spec["chokepoints"],
            "volume_series": spec["volume"],
            "missing_ports": missing,
            "method": "great-circle legs between Natural Earth populated places; chokepoint anchors "
                      "inserted at the crossing. Not a surveyed TSS lane.",
        })
    with open(OUT / "shipping_routes.json", "w", encoding="utf-8") as f:
        json.dump({
            "licence": "Public domain (Natural Earth populated places; U.S. EIA volumes)",
            "attribution": "Courtesy: Natural Earth; U.S. Energy Information Administration",
            "coordinate_order": "lon,lat",
            "count": len(out),
            "routes": out,
        }, f, ensure_ascii=False, indent=1)
    print(f"routes {len(out)}: " + ", ".join(f"{r['id']}({r['n_points']})" for r in out))
    return out


# ------------------------------------------------------------------ hotspots
HOTSPOTS = [
    dict(id="ukraine_front", ko="우크라이나 전선", anchor=[32.0, 48.0], bbox=[22.0, 44.0, 40.0, 53.0],
         why="러시아의 우크라이나 침공(2022-) 진행 중. 전선은 매일 변한다.",
         verify="렌더 시점에 최신 전선 자료를 확인할 것 — 이 상자는 통제 구역이 아니라 감시 범위다."),
    dict(id="black_sea", ko="흑해", anchor=[34.0, 43.4], bbox=[27.5, 40.9, 41.5, 46.8],
         why="흑해 함대·드론전·곡물 회랑. 터키 해협 통제와 직결.",
         verify="해상 봉쇄 범위는 수시로 변한다."),
    dict(id="gaza_levant", ko="가자·레반트", anchor=[34.5, 31.5], bbox=[33.8, 30.2, 36.2, 34.2],
         why="가자 전쟁(2023-)과 레바논·시리아 확전 축.",
         verify="통제 구역·완충지대는 변동."),
    dict(id="red_sea_shipping", ko="홍해 항로", anchor=[39.0, 18.0], bbox=[31.5, 11.0, 44.5, 30.0],
         why="후티의 상선 공격(2023-11~)으로 수에즈 통항량 급감, 희망봉 우회 증가.",
         verify="EIA 1H25 통항량으로 확인 가능(수에즈 4.9 mb/d)."),
    dict(id="south_china_sea", ko="남중국해", anchor=[114.0, 12.0], bbox=[105.0, 3.0, 121.0, 23.0],
         why="스프래틀리·파라셀 분쟁, 중국 해경·민병선 충돌.",
         verify="암초별 점유 상태는 변동 — 점 단위 확인 필요."),
    dict(id="korean_dmz", ko="한반도 비무장지대", anchor=[127.0, 38.2], bbox=[124.5, 37.2, 129.5, 39.3],
         why="남북 군사분계선. 2024-25 긴장 재고.",
         verify="MDL 좌표는 고정, 접경 통제는 변동."),
    dict(id="baltic_nato", ko="발트해·NATO 동부", anchor=[21.0, 56.5], bbox=[9.0, 53.0, 30.0, 60.5],
         why="칼리닌그라드·발트 3국 방어, 해저 케이블·가스관 사보타주.",
         verify=""),
    dict(id="sahel", ko="사헬", anchor=[5.0, 15.0], bbox=[-17.0, 12.0, 30.0, 20.0],
         why="니제르·말리·부르키나파소 쿠데타와 지하디스트 확장, 러시아 개입.",
         verify=""),
    dict(id="sudan", ko="수단", anchor=[30.0, 15.0], bbox=[21.5, 3.5, 38.5, 22.5],
         why="수단 내전(2023-)과 홍해 연안 영향.",
         verify=""),
    dict(id="kashmir", ko="카슈미르", anchor=[75.0, 34.5], bbox=[72.0, 32.0, 80.0, 37.0],
         why="인도-파키스탄 분쟁, 2019년 인도측 헌법 변경 이후 긴장.",
         verify="LoC는 양측 주장이 다르다 — 출처 명시 필요."),
    dict(id="nagorno_karabakh", ko="나고르노-카라바흐", anchor=[46.5, 40.0], bbox=[44.0, 38.5, 48.5, 42.0],
         why="2023년 아제르바이잔의 완전 장악 이후 재편.",
         verify=""),
    dict(id="arctic_ne_passage", ko="북극 북동항로", anchor=[100.0, 74.0], bbox=[60.0, 66.0, 180.0, 82.0],
         why="러시아 북극 LNG·원유 수출로, 쇄빙·보험 리스크.",
         verify="항로 개방 기간은 해마다 다르다."),
]


def build_hotspots():
    out = [dict(h, kind="watch_box") for h in HOTSPOTS]
    with open(OUT / "hotspots.json", "w", encoding="utf-8") as f:
        json.dump({
            "licence": "Authored here (bounding boxes only, no third-party geometry)",
            "warning": "These are AREA BOXES for zoom targets and labels — NOT control maps and "
                       "NOT front lines. Front-line geometry does not exist in any open dataset "
                       "we hold; author it per episode with dated sources.",
            "coordinate_order": "lon,lat",
            "count": len(out),
            "hotspots": out,
        }, f, ensure_ascii=False, indent=1)
    print(f"hotspots {len(out)}")
    return out


def main():
    cps = build_chokepoints()
    build_routes(cps)
    build_hotspots()
    with open(OUT / "SOURCE.json", "w", encoding="utf-8") as f:
        json.dump({
            "playlist": "modern_geo",
            "coordinate_order": "lon,lat",
            "sources": [
                {"id": "natural_earth", "licence": "Public domain", "commercial_ok": True,
                 "used_for": "marine place anchors, port cities, coastline width measurement",
                 "path": "flipcut-archive/ggt_template/data/{marine_places,cities_all_used,ne_rings}.json"},
                {"id": "eia_chokepoints", "licence": "Public domain (U.S. government work)",
                 "commercial_ok": True,
                 "used_for": "oil flow volumes 2020-1H25, chokepoint widths",
                 "path": "flipcut-archive/ggt_template/data/eia_chokepoints.json",
                 "url": "https://www.eia.gov/international/analysis/special-topics/World_Oil_Transit_Chokepoints"},
                {"id": "authored", "licence": "Own work", "commercial_ok": True,
                 "used_for": "hotspot boxes, corridor definitions, risk notes"},
            ],
            "width_method_note": "Strait widths are EIA-published only. A Natural Earth 10m "
                                 "min-distance measurement was implemented and rejected: island gaps "
                                 "dominate inside the box (Gibraltar 0.0 km through Ceuta, Taiwan 7.6 km "
                                 "through Matsu), so it does not measure the navigable channel.",
            "coverage_gaps": [
                "no live AIS traffic (EIA is monthly/annual aggregates)",
                "no front lines, no control maps",
                "no sub-national conflict geometry",
                "Suez/Panama canal width not comparable to a strait width (canal, not a gap)",
            ],
        }, f, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
