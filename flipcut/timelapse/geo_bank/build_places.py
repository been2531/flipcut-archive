#!/usr/bin/env python3
"""Build the two scenario place tables: historical_war/places.json, modern_geo/places.json.

Only coordinates the scenario queue needs but the existing geo_bank does not hold:
battle sites, capitals, ports. Chokepoint/route coords stay in chokepoints.json and
shipping_routes.json — nothing is duplicated from there.

Sources, in order of preference
  1  fact_bank/{historical_wars,modern_geo}_facts.json `geo` entries — reused verbatim
     (they carry their own coord_source, e.g. a Wikipedia infobox). Those entries are
     not re-geocoded here.
  2  OpenStreetMap Nominatim, one request per place at <=1 req/s, with the osm_type
     and osm_id recorded so the lookup can be audited. Coordinates are facts; the
     lookup result is ODbL 1.0 data and is attributed as such.

    python3 geo_bank/build_places.py            # build both tables
    python3 geo_bank/build_places.py --audit    # print what each row resolved to
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # work/timelapse
UA = "flipcut-geobank/1.0 (work/timelapse scenario queue; +https://example.invalid/contact)"

# key, name_en, name_ko, nominatim query, expected country/region substring, note
HIST_QUERIES = [
    ("rome", "Rome", "로마", "Rome, Lazio, Italy", "it", "포에니 전쟁의 승전국 수도"),
    ("carthage", "Carthage", "카르타고", "Carthage, Tunisia", "tn", "BC 146년 파괴된 도시"),
    ("messina", "Messina", "메시나", "Messina, Sicily, Italy", "it", "시칠리아 해협 — 1차 포에니 전쟁의 발화점"),
    ("syracuse", "Syracuse", "시라쿠사", "Siracusa, Sicily, Italy", "it", "BC 212년 로마군이 함락"),
    ("saguntum", "Saguntum", "사군툼", "Sagunto, Valencia, Spain", "es", "BC 219년 한니발의 공격 — 2차 전쟁 명분"),
    ("montgenevre", "Montgenèvre Pass", "몽주네브르 고개", "Col de Montgenèvre, France", "fr", "알프스 횡단 경로 후보 중 하나 — 경로 미확정, 대표점"),
    ("capua", "Capua", "카푸아", "Capua, Campania, Italy", "it", "칸나이 이후 로마 동맹 이탈의 상징"),
    ("paris", "Paris", "파리", "Paris, France", "fr", "나폴레옹 대관식(1804)과 백일천하의 종점"),
    ("boulogne", "Boulogne-sur-Mer", "부울로뉴", "Boulogne-sur-Mer, France", "fr", "1805년 영국 침공군 집결지"),
    ("ulm", "Ulm", "울름", "Ulm, Baden-Württemberg, Germany", "de", "1805년 10월 마크 장군 항복"),
    ("jena", "Jena", "예나", "Jena, Thuringia, Germany", "de", "1806년 10월 프로이센군 격파"),
    ("sovetsk", "Tilsit (Sovetsk)", "틸지트(소베츠크)", "Sovetsk, Kaliningrad Oblast, Russia", "ru", "1807년 틸지트 조약"),
    ("borodino", "Borodino", "보로디노", "Borodino, Moscow Oblast, Russia", "ru", "1812년 9월 7일 회전"),
    ("moscow", "Moscow", "모스크바", "Moscow, Russia", "ru", "1812년 9월 14일 입성, 10월 퇴각"),
    ("leipzig", "Leipzig", "라이프치히", "Leipzig, Saxony, Germany", "de", "1813년 10월 민족전쟁 — 나폴레옹 독일 지배 붕괴"),
    ("bratislava", "Bratislava (Pressburg)", "브라티슬라바(프레스부르크)", "Bratislava, Slovakia", "sk", "1805년 12월 26일 프레스부르크 조약"),
    ("ypres", "Ypres", "이프르", "Ieper, West Flanders, Belgium", "be", "서부전선 최장기 교착 — 1914·1915·1917"),
    ("canakkale", "Çanakkale", "차나칼레", "Çanakkale, Turkey", "tr", "다르다넬스 입구 — 갈리폴리 상륙의 배후"),
    ("compiegne", "Compiègne", "콩피에뉴", "Compiègne, France", "fr", "1918년 11월 11일 정전 협정 서명지"),
    ("chateau_thierry", "Château-Thierry", "샤토티에리", "Château-Thierry, France", "fr", "1918년 2차 마른 — 미군 첫 대규모 전투"),
    ("warsaw", "Warsaw", "바르샤바", "Warsaw, Poland", "pl", "1939년 9월 항복, 1944년 봉기"),
    ("gdansk", "Danzig (Gdańsk)", "단치히(그단스크)", "Gdańsk, Poland", "pl", "1939년 9월 1일 베스테르플라테 — 개전 지점"),
    ("dunkirk", "Dunkirk", "됭케르크", "Dunkerque, France", "fr", "1940년 5~6월 철수 작전"),
    ("berlin", "Berlin", "베를린", "Berlin, Germany", "de", "1945년 5월 2일 함락"),
    ("caen", "Caen", "캉", "Caen, France", "fr", "노르망디 상륙 후 6주 교착"),
    ("singapore", "sg", "싱가포르", "sg", "sg", "1942년 2월 15일 영국군 항복"),
    ("guadalcanal", "Guadalcanal", "과달카날", "Guadalcanal, Solomon Islands", "sb", "1942년 8월~1943년 2월 태평양 반격의 시작"),
    ("saipan", "Saipan", "사이판", "Saipan, Northern Mariana Islands", None, "1944년 6월 마리아나 — 일본 본토 폭격권"),
    ("leyte", "Leyte", "레이테", "Leyte, Philippines", "ph", "1944년 10월 레이테만 해전 — 세계 최대 해전"),
    ("okinawa", "Okinawa", "오키나와", "Naha, Okinawa, Japan", "jp", "1945년 4~6월 최후의 지상전"),
    ("tokyo", "Tokyo", "도쿄", "Tokyo, Japan", "jp", "1945년 9월 2일 미주리함 항복 문서 조인"),
    ("seoul", "Seoul", "서울", "Seoul, South Korea", "kr", "1950년 6월 28일 함락, 9월 28일 탈환"),
    ("busan", "Busan", "부산", "Busan, South Korea", "kr", "낙동강 방어선의 종점 — 유일한 항구 거점"),
    ("pyongyang", "Pyongyang", "평양", "Pyongyang, North Korea", "kp", "1950년 10월 19일 유엔군 점령"),
    ("chosin", "Chosin Reservoir", "장진호", "Changjin, South Hamgyong, North Korea", "kp", "1950년 11~12월 장진호 전투"),
    ("kaesong", "Kaesong", "개성", "Kaesong, North Korea", "kp", "1951년 7월 정전회담 개최지"),
    ("panmunjom", "Panmunjom", "판문점", "Panmunjom, North Korea", None, "1953년 7월 27일 정전협정 조인"),
]

MODERN_QUERIES = [
    ("odesa", "Odesa", "오데사", "Odesa, Ukraine", "ua", "2023년 8월 이후 흑해 회랑의 출발 항만"),
    ("novorossiysk", "Novorossiysk", "노보로시스크", "Novorossiysk, Krasnodar Krai, Russia", "ru", "흑해함대 기지·러시아 곡물 수출항 대체지"),
    ("sevastopol", "Sevastopol", "세바스토폴", "Sevastopol", None, "흑해함대 주기지"),
    ("mariupol", "Mariupol", "마리우폴", "Mariupol, Donetsk Oblast, Ukraine", "ua", "2022년 5월 함락 — 아조프해 항만 상실"),
    ("taipei", "Taipei", "타이베이", "Taipei, Taiwan", "tw", "대만 행정 중심"),
    ("hsinchu", "Hsinchu", "신주", "Hsinchu, Taiwan", "tw", "TSMC 본사·주요 팹 밀집지"),
    ("kaohsiung", "Kaohsiung", "가오슝", "Kaohsiung, Taiwan", "tw", "대만 최대 컨테이너 항만"),
    ("ras_tanura", "Ras Tanura", "라스타누라", "Ras Tanura, Saudi Arabia", "sa", "걸프 최대 원유 수출 터미널 — 희망봉 우회 거리 계산의 출발점"),
    ("yanbu", "Yanbu", "얀부", "Yanbu, Saudi Arabia", "sa", "홍해 측 원유 터미널 — 동서 송유관 종점"),
]

FACT_GEO = {
    "historical_war": ROOT / "fact_bank" / "historical_wars_facts.json",
    "modern_geo": ROOT / "fact_bank" / "modern_geo_facts.json",
}


def reuse_fact_geo(bank: str) -> dict:
    """fact_bank `geo` rows keyed by their Korean name, kept exactly as the bank has them."""
    doc = json.loads(FACT_GEO[bank].read_text(encoding="utf-8"))
    out = {}
    for ep in doc["episodes"]:
        for g in ep.get("geo", []):
            out.setdefault((ep["id"], g["name_ko"]), g)
    return out


def geocode(query: str, cc: str | None = None) -> dict:
    params = {"q": query, "format": "jsonv2", "limit": 1, "addressdetails": 1}
    if cc:
        params["countrycodes"] = cc
    url = "https://nominatim.openstreetmap.org/search?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        rows = json.loads(r.read().decode("utf-8"))
    if not rows:
        return {}
    row = rows[0]
    return {
        "coords": [round(float(row["lon"]), 5), round(float(row["lat"]), 5)],
        "osm_type": row.get("osm_type"),
        "osm_id": row.get("osm_id"),
        "display_name": row.get("display_name"),
        "country_code": (row.get("address") or {}).get("country_code"),
        "class": row.get("class"),
        "type": row.get("type"),
        "importance": row.get("importance"),
    }


# battle sites the fact bank already fixed; the key -> (episode id, Korean geo name)
FACT_PLACES = {
    "historical_war": [
        ("cannae", "punic_wars", "칸나이", "BC 216년 8월 2일 전투지"),
        ("zama", "punic_wars", "자마", "BC 202년 결정전 — 위치 미확정(±20km)"),
        ("austerlitz", "napoleonic", "아우스테를리츠", "1805년 12월 2일 — 현 체코 슬라브코프 서쪽"),
        ("waterloo", "napoleonic", "워털러", "1815년 6월 18일"),
        ("brussels", "napoleonic", "브뤽셀", "워털루 북쪽 15km — 후송·보급 거점"),
        ("verdun", "ww1", "베르됭", "1916년 2월~12월"),
        ("thiepval_somme", "ww1", "솜 전장", "1916년 7월 1일 공격 개시점(티에프발)"),
        ("gallipoli", "ww1", "갈리폴리", "1915년 4월 25일 상륙 — 반도 중앙"),
        ("istanbul", "ww1", "이스탄불", "오스만 수도 — 해협 통제의 상징"),
        ("stalingrad", "ww2", "스탈린그라드", "1942년 8월~1943년 2월"),
        ("omaha_beach", "ww2", "오마하 해변", "1944년 6월 6일 — 5개 해변 중 최악의 사상자"),
        ("midway", "ww2", "미드웨이 환초", "1942년 6월 4~7일"),
        ("pearl_harbor", "ww2", "펄 하버", "1941년 12월 7일"),
        ("nakdong", "korean_war", "낙동강 방어선", "1950년 8월 4일 형성 — 방어진지 중앙"),
        ("incheon", "korean_war", "인천", "1950년 9월 15일 상륙"),
        ("parallel_38", "korean_war", "38선", "1950년 6월 25일 개전선"),
    ],
    "modern_geo": [],
}


def build(bank: str, queries) -> dict:
    fact = reuse_fact_geo(bank)
    places = []

    for key, ep_id, ko, note in FACT_PLACES.get(bank, []):
        g = fact.get((ep_id, ko))
        if g is None:
            raise SystemExit(f"fact_bank row missing: {ep_id}/{ko}")
        places.append({
            "key": key, "name_en": None, "name_ko": ko,
            "coords": [g["lon"], g["lat"]],
            "coord_source": f"fact_bank/{FACT_GEO[bank].name} geo — {g['coord_source']}",
            "osm": None, "note_ko": note or g.get("note_ko", ""),
        })

    for key, name_en, ko, query, expect, note in queries:
        row = geocode(query, expect)
        time.sleep(1.1)
        if not row:
            raise SystemExit(f"no geocode result for {query}")
        if expect and row["country_code"] != expect:
            raise SystemExit(f"geocode mismatch for {key}: expected {expect}, "
                             f"got {row['country_code']} ({row['display_name']})")
        places.append({
            "key": key, "name_en": name_en, "name_ko": ko,
            "coords": row["coords"],
            "coord_source": ("OpenStreetMap Nominatim lookup (ODbL 1.0) — "
                             f"osm_type={row['osm_type']}, osm_id={row['osm_id']}"),
            "osm": {"type": row["osm_type"], "id": row["osm_id"],
                    "class": row["class"], "type_name": row["type"],
                    "query": query, "display_name": row["display_name"]},
            "note_ko": note,
        })

    keys = [p["key"] for p in places]
    assert len(keys) == len(set(keys)), f"duplicate keys: {keys}"
    return {
        "schema": "pickle-geoplaces/1.0",
        "playlist": bank,
        "purpose": "시나리오 큐가 pins/카메라에 쓰는 지명 좌표. 해협·항로 좌표는 여기 넣지 않는다"
                   "(geo_bank/modern_geo/chokepoints.json·shipping_routes.json이 원본).",
        "coordinate_order": "lon,lat",
        "licence": "Mixed: rows marked OpenStreetMap are ODbL 1.0 data; rows marked fact_bank reuse that "
                   "bank's coord_source. Coordinates are facts; attribution is kept per row.",
        "attribution": "© OpenStreetMap contributors (ODbL 1.0) · fact_bank geo entries",
        "count": len(places),
        "places": places,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--audit", action="store_true")
    args = ap.parse_args(argv)

    for bank, queries in (("historical_war", HIST_QUERIES), ("modern_geo", MODERN_QUERIES)):
        doc = build(bank, queries)
        if args.audit:
            for p in doc["places"]:
                print(f"{p['key']:<16} {p['coords']!s:<22} {p['coord_source'][:78]}")
            continue
        out = HERE / bank / "places.json"
        out.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"wrote {out.relative_to(ROOT)} — {doc['count']} places")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
