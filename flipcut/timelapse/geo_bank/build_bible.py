#!/usr/bin/env python3
"""Build the `biblical` geo bank from OpenBible.info Bible Geocoding Data.

Source : https://github.com/openbibleinfo/Bible-Geocoding-Data (data/*.jsonl)
Licence: CC BY 4.0 — attribution "Bible geocoding data: OpenBible.info (CC BY 4.0)"
         (dataset page https://www.openbible.info/geo/ ; license.txt in raw/)

What this writes (all under geo_bank/bible/):
  SOURCE.json         provenance, licence, retrieval date, file hashes
  all_places.json     every ancient place (1,342) resolved to a coordinate/ring
  places.json         the curated key places used by the playlist (name, ko, coords,
                      confidence score, alternatives, verses, rough boundary)
  routes.json         exodus / paul_1..3 / paul_rome / rev7 polylines through stations
  tribes.json         12 tribes (+ Levi) as schematic convex hulls of principal towns

Coordinate convention: every coord is [lon, lat] (GeoJSON order), matching
`cam.px(lon, lat)` in the existing renderers.

Confidence: OpenBible scores each identification (`best_path_score`, 1000 = the
place's own page is the primary identification; lower = weaker/multiple candidates).
We keep the best-scoring identification that has a coordinate and also store the
runners-up, so a renderer can show only `score >= 500` places if it wants.

    python3 geo_bank/build_bible.py            # build all four files
    python3 geo_bank/build_bible.py --fetch    # (re)download the raw jsonl first
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # work/timelapse
RAW = HERE / "bible" / "raw"
OUT = HERE / "bible"

BASE = "https://raw.githubusercontent.com/openbibleinfo/Bible-Geocoding-Data/main"
FILES = {
    "ancient.jsonl": f"{BASE}/data/ancient.jsonl",
    "modern.jsonl": f"{BASE}/data/modern.jsonl",
    "geometry.jsonl": f"{BASE}/data/geometry.jsonl",
    "license.txt": f"{BASE}/license.txt",
    "readme.md": f"{BASE}/readme.md",
}
RETRIEVED = "2026-11-23"
LICENCE = "CC BY 4.0"
ATTRIBUTION = "Bible geocoding data: OpenBible.info (CC BY 4.0)"


# ------------------------------------------------------------------ fetch
def sha1(path: Path) -> str:
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(force: bool = False) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for name, url in FILES.items():
        dst = RAW / name
        if dst.exists() and not force:
            continue
        print(f"  get {name} <- {url}")
        with urllib.request.urlopen(url, timeout=300) as r, open(dst, "wb") as f:
            f.write(r.read())


def load_raw():
    def jsonl(name):
        with open(RAW / name, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]
    ancient = jsonl("ancient.jsonl")
    modern = {r["id"]: r for r in jsonl("modern.jsonl")}
    geom = {r["id"]: r for r in jsonl("geometry.jsonl")}
    return ancient, modern, geom


# ------------------------------------------------------------------ resolve
def _score(res: dict) -> int:
    return int(res.get("best_path_score") or 0)


def resolve(rec: dict, modern: dict, geom: dict) -> dict:
    """ancient record -> one chosen identification + the alternatives."""
    alts = []
    for ident in rec.get("identifications", []):
        resolutions = ident.get("resolutions") or [{}]
        res = max(resolutions, key=_score)
        ll = res.get("lonlat") or (modern.get(ident.get("id", ""), {}) or {}).get("lonlat")
        if not ll:
            continue
        lon, lat = (float(x) for x in ll.split(","))
        mid = ident.get("id")
        mrec = modern.get(mid, {}) if mid else {}
        alt = {
            "modern_id": mid,
            "modern_name": mrec.get("friendly_id") or res.get("modern_basis_id"),
            "coords": [round(lon, 5), round(lat, 5)],
            "score": _score(res),
            "type": res.get("type") or ident.get("class"),
            "geometry_id": ident.get("geometry_id"),
        }
        if ident.get("description"):
            alt["description"] = ident["description"]
        alts.append(alt)
    alts.sort(key=lambda a: (-a["score"], a["modern_name"] or ""))
    best = alts[0] if alts else None
    rough = None
    if best and best.get("geometry_id") and best["geometry_id"] in geom:
        rough = geom[best["geometry_id"]].get("suggested", {}).get("rough_boundary")
    return {
        "friendly_id": rec["friendly_id"],
        "url_slug": rec.get("url_slug"),
        "openbible_id": rec["id"],
        "types": rec.get("types", []),
        "coords": best["coords"] if best else None,
        "best": best,
        "alternatives": alts[1:6],
        "rough_boundary": [[float(p.split(",")[0]), float(p.split(",")[1])] for p in rough] if rough else None,
        "verses": len(rec.get("verses", [])),
        "first_verse": sorted({v["osis"] for v in rec.get("verses", [])})[:1][0]
        if rec.get("verses") else None,
    }


# ------------------------------------------------------------------ curated places
# key, friendly_id, ko, category, note
PLACES = [
    # ---- empires / regions -------------------------------------------------
    ("egypt", "Egypt", "이집트", "region", "성경의 '애굽'. 나일 하곡 전체"),
    ("canaan", "Canaan", "가나안", "region", ""),
    ("philistia", "Philistia", "블레셋", "region", "가자~아스돗 해안 5도시 지역"),
    ("moab", "Moab 1", "모압", "region", "사해 동편 고원"),
    ("ammon", "Ammon", "암몬", "region", "요단 동편, 수도 랍바(현 암만)"),
    ("edom", "Edom", "에돔", "region", "아라바 남부·세일 산지"),
    ("aram", "Aram", "아람", "region", "다메섹 중심 시리아"),
    ("chaldea", "Chaldea", "갈대아", "region", "바빌로니아 남부"),
    ("assyria", "Assyria", "아시리아", "region", "니네베·아수르 중심 북메소포타미아"),
    ("babylonia", "Babylonia", "바빌로니아", "region", ""),
    ("persia", "Persia", "페르시아", "region", "아케메네스 제국 발원지"),
    ("greece", "Greece", "그리스", "region", ""),
    ("macedonia", "Macedonia", "마케도니아", "region", "알렉산드로스의 본토"),
    ("rome", "Rome", "로마", "region", "제국 수도(도시 좌표)"),

    # ---- rivers / mountains ------------------------------------------------
    ("nile", "Nile", "나일강", "river", ""),
    ("euphrates", "Euphrates", "유프라테스강", "river", "제국의 동쪽 경계"),
    ("tigris", "Tigris", "티그리스강", "river", ""),
    ("jordan", "Jordan", "요단강", "river", "여리고 인근 대표 좌표"),
    ("arnon", "Arnon", "아르논강", "river", "현 와디 무집, 모압 북경"),
    ("zered", "Zered", "세렛강", "river", "현 와디 알하사, 모압-에돔 경계"),
    ("kishon", "Kishon", "기손강", "river", "드보라·바락 전투"),
    ("jabbok", "Jabbok", "억봇강", "river", "현 자르카강, 야곱의 씨름"),
    ("mount_sinai", "Mount Sinai", "시내산", "mountain", "전승지(Jebel Musa)가 최고 점수"),
    ("mount_horeb", "Mount Horeb", "호렙산", "mountain", "시내산과 동일시되는 전승"),
    ("mount_nebo", "Mount Nebo", "느보산", "mountain", "모세가 가나안을 바라본 곳"),
    ("mount_gerizim", "Mount Gerizim", "그리심산", "mountain", "사마리아 예배 중심"),

    # ---- Egypt / Sinai stations (exodus) ----------------------------------
    ("rameses", "Rameses", "라암셋", "city", "출애굽 출발지(현 칸티르)"),
    ("succoth_2", "Succoth 2", "숙곳(애굽)", "city", "출애굽 제1야영지(현 텔 엘마슈쿠타)"),
    ("etham", "Etham", "에담", "city", "광야 끝 첫 진"),
    ("pi_hahiroth", "Pi-hahiroth", "비하히롯", "city", "홍해 도하 지점 인근"),
    ("baal_zephon", "Baal-zephon", "바알스본", "city", "비하히롯 맞은편"),
    ("migdol_2", "Migdol 2", "믹돌", "city", "동부 삼각주 요새"),
    ("marah", "Marah", "마라", "place", "쓴 물이 단 물이 된 샘"),
    ("elim", "Elim", "엘림", "place", "12샘과 70종려나무"),
    ("rephidim", "Rephidim", "르비딤", "place", "아말렉과의 전투"),
    ("shur", "Shur", "술 광야", "region", ""),
    ("paran", "Paran", "바란 광야", "region", ""),
    ("kadesh_barnea", "Kadesh-barnea", "가데스 바네아", "city", "12정탐꾼 파견지(현 아인 쿠데이라트)"),
    ("hormah", "Hormah", "호르마", "city", "가나안 남부 진입 실패 지점"),
    ("ezion_geber", "Ezion-geber", "에시온 게벨", "city", "솔로몬의 홍해 항구"),
    ("punon", "Punon", "부논", "place", "민수기 33장 노정(구리 광산)"),
    ("oboth", "Oboth", "오봇", "place", "민수기 33장 노정"),
    ("shittim", "Shittim", "싯딤", "place", "요단 동편 마지막 야영지"),
    ("beth_jeshimoth", "Beth-jeshimoth", "벧여시못", "place", "모압 평지"),
    ("jericho_1", "Jericho 1", "여리고", "city", "텔 에스술탄"),
    ("ai_1", "Ai 1", "아이", "city", "여호수아의 두 번째 공략지(에텔)"),

    # ---- Levant cities -----------------------------------------------------
    ("jerusalem", "Jerusalem", "예루살렘", "city", "성경 955구절 — 시리즈 고정 앵커"),
    ("bethlehem", "Bethlehem 1", "베들레헴", "city", "다윗·예수의 고향"),
    ("bethlehem_zeb", "Bethlehem 2", "베들레헴(스불론)", "city", "스불론 지파 성읍(Josh.19.15)"),
    ("mount_tabor", "Mount Tabor", "다볼산", "mountain", "드보라·바락, 잇사갈/스불론 경계"),
    ("nazareth", "Nazareth", "나사렛", "city", ""),
    ("capernaum", "Capernaum", "가버나움", "city", "갈릴리 사역 중심"),
    ("chorazin", "Chorazin", "고라신", "city", ""),
    ("bethsaida", "Bethsaida 1", "벳새다", "city", "빌립·안드레의 고향"),
    ("tiberias", "Tiberias", "디베랴", "city", ""),
    ("magdala", "Magdala", "막달라", "city", "막달라 마리아"),
    ("gennesaret", "Gennesaret", "겐네사렛", "place", "갈릴리 호서안 평야"),
    ("chinnereth", "Chinnereth", "긴네렛", "city", "갈릴리 호 북서안"),
    ("sychar", "Sychar", "수가", "city", "사마리아 여인 우물"),
    ("shechem", "Shechem", "세겜", "city", "텔 발라타, 북왕국 첫 수도"),
    ("shiloh", "Shiloh", "실로", "city", "성막이 있던 곳"),
    ("bethel_1", "Bethel 1", "벧엘", "city", "야곱의 사다리, 여로보암의 금송아지"),
    ("gibeon", "Gibeon", "기브온", "city", "여호수아의 기브온 조약"),
    ("mizpah_3", "Mizpah 3", "미스바", "city", "텔 엔나스베, 사사·사울 시대 집회지"),
    ("hebron", "Hebron", "헤브론", "city", "족장 매장지, 다윗의 첫 수도"),
    ("adullam", "Adullam", "아둘람", "place", "다윗의 피난 동굴"),
    ("debir_1", "Debir 1", "드빌", "city", ""),
    ("lachish", "Lachish", "라기스", "city", "산헤립의 공성(701 BC)"),
    ("beersheba_1", "Beersheba 1", "브엘세바", "city", "남방 경계의 기준점"),
    ("ziklag", "Ziklag", "시글락", "city", "다윗의 블레셋 봉신 시절 근거지"),
    ("arad_1", "Arad 1", "아랏", "city", "남방 유다 성읍"),
    ("gaza", "Gaza", "가자", "city", "블레셋 5도시 남단"),
    ("ashkelon", "Ashkelon", "아스글론", "city", "블레셋 5도시"),
    ("ekron", "Ekron", "에그론", "city", "블레셋 5도시(텔 미크네)"),
    ("gath_1", "Gath 1", "가드", "city", "골리앗의 고향(텔 에스사피)"),
    ("ashdod", "Ashdod", "아스돗", "city", "블레셋 5도시"),
    ("joppa", "Joppa", "욥바", "city", "솔로몬 성전 목재 하역, 베드로의 환상"),
    ("zorah", "Zorah", "소라", "city", "삼손의 고향(단 지파)"),
    ("aijalon_1", "Aijalon 1", "아얄론", "city", "여호수아의 태양 정지"),
    ("timnah_1", "Timnah 1", "딤나", "city", "삼손의 신부"),
    ("gezer", "Gezer", "게셀", "city", "레위 성읍, 솔로몬의 성벽"),
    ("dan", "Dan", "단", "city", "텔 단 — 북방 경계, 여로보암의 금송아지"),
    ("hazor_1", "Hazor 1", "하솔", "city", "가나안 북부 최대 성읍"),
    ("kedesh_1", "Kedesh 1", "게데스", "city", "납달리 도피성"),
    ("megiddo", "Megiddo", "므깃도", "city", "아마겟돈의 어원, 전략 요충"),
    ("taanach", "Taanach", "다아낙", "city", ""),
    ("dor", "Dor", "돌", "city", "해안 항구 도시"),
    ("en_dor", "En-dor", "엔돌", "city", "사울이 부른 무당"),
    ("jezreel_2", "Jezreel 2", "이스르엘", "city", "아합의 왕궁, 이스르엘 평야"),
    ("shunem", "Shunem", "수넴", "city", "엘리사·아비삭"),
    ("jokneam", "Jokneam", "욕느암", "city", "갈멜 산맥 요충"),
    ("achshaph", "Achshaph", "악삽", "city", "아셀 지파 성읍"),
    ("achzib_2", "Achzib 2", "악십", "city", "지중해 연안 항구"),
    ("ptolemais", "Ptolemais", "돌레마이(아코)", "city", "바울의 3차 여행 경유지"),
    ("engedi", "Engedi", "엔게디", "place", "사해 서안 오아시스"),
    ("gadara", "Gadara", "가다라", "city", "거라사인 축귀 사건 인근"),
    ("gerasa", "Gerasa", "게라사", "city", "현 제라시"),
    ("caesarea_philippi", "Caesarea Philippi", "가이사랴 빌립보", "city", "베드로의 신앙 고백"),
    ("caesarea", "Caesarea", "가이사랴", "city", "헤롯 항구, 바울의 로마 호송 출발지"),
    ("samaria_1", "Samaria 1", "사마리아", "city", "오므리 왕조 수도"),
    ("bethany_1", "Bethany 1", "베다니", "city", "마르다·마리아·나사로"),
    ("emmaus", "Emmaus", "엠마오", "city", "부활 후 두 제자"),
    ("arimathea", "Arimathea", "아리마대", "city", "요셉의 고향"),

    # ---- Jordan east -------------------------------------------------------
    ("succoth_1", "Succoth 1", "숙곳(요단)", "city", "야곱이 장막을 친 곳"),
    ("penuel", "Penuel", "브니엘", "city", "야곱의 씨름"),
    ("mahanaim", "Mahanaim", "마하나임", "city", "사울 사후 다윗의 왕권 거점"),
    ("jabesh_gilead", "Jabesh-gilead", "야베스 길르앗", "city", ""),
    ("ramoth_gilead", "Ramoth-gilead", "라못 길르앗", "city", "아합의 전사, 도피성"),
    ("ashtaroth", "Ashtaroth", "아스다롯", "city", "바산 왕 옥의 성읍"),
    ("edrei_1", "Edrei 1", "에드레이", "city", "바산 왕 옥의 전장(현 다라)"),
    ("golan", "Golan", "골란", "city", "도피성, 골란고원의 어원"),
    ("bezer", "Bezer", "베셀", "city", "르우벤 도피성"),
    ("dibon_1", "Dibon 1", "디본", "city", "모압 왕 메사의 도시"),
    ("aroer_1", "Aroer 1", "아로엘", "city", "아르논강 북안"),
    ("aroer_3", "Aroer 3", "아로엘(네게브)", "city", "시므온 지파 네게브 성읍(1Sam.30.28)"),
    ("heshbon", "Heshbon", "헤스본", "city", "시혼 왕의 수도"),
    ("medeba", "Medeba", "메드바", "city", "모압 평지 성읍"),
    ("bozrah_1", "Bozrah 1", "보스라", "city", "에돔 수도"),
    ("rabbah_1", "Rabbah 1", "랍바", "city", "암몬 수도(현 암만)"),

    # ---- Mesopotamia / Iran ------------------------------------------------
    ("ur", "Ur 2", "우르", "city", "텔 엘무카이야르 — 아브라함의 고향"),
    ("haran", "Haran", "하란", "city", "아브라함이 잠시 머문 곳"),
    ("nineveh", "Nineveh", "니네베", "city", "요나·앗수르 수도"),
    ("babylon_1", "Babylon 1", "바빌론", "city", "남유다 멸망, 느부갓네살"),
    ("susa", "Susa", "수산", "city", "에스더·다니엘, 아케메네스 궁정"),
    ("ecbatana", "Ecbatana", "엑바타나", "city", "메대·페르시아 여름 수도"),
    ("memphis", "Memphis", "멤피스", "city", "애굽 하이집트 수도"),
    ("thebes", "Thebes", "테베(노)", "city", "애굽 상이집트 수도"),
    ("damascus", "Damascus", "다메섹", "city", "아람 수도, 사울의 회심지"),
    ("hamath_1", "Hamath 1", "하맛", "city", "시리아 중부 오론테스"),
    ("arpad", "Arpad", "아르밧", "city", "아시리아 포위 대상"),
    ("carchemish", "Carchemish", "갈그미스", "city", "느부갓네살의 애굽 격파"),
    ("tadmor", "Tadmor", "다드몰", "city", "솔로몬의 광야 성읍(팔미라)"),
    ("tarsus", "Tarsus", "다소", "city", "바울의 고향"),

    # ---- Asia Minor / Aegean (Paul) ---------------------------------------
    ("antioch_1", "Antioch 1", "안디옥(시리아)", "city", "이방 선교의 본부"),
    ("antioch_2", "Antioch 2", "안디옥(비시디아)", "city", "바울의 1차 여행 설교"),
    ("seleucia", "Seleucia", "셀류기아", "city", "안디옥 외항"),
    ("salamis", "Salamis", "살라미", "city", "구브로섬 첫 설교"),
    ("paphos", "Paphos", "바보", "city", "총독 서기오 바울"),
    ("perga", "Perga", "버가", "city", "밤빌리아 항구"),
    ("attalia", "Attalia", "앗달리아", "city", "현 안탈리아"),
    ("iconium", "Iconium", "이고니온", "city", "현 콘야"),
    ("lystra", "Lystra", "루스드라", "city", "디모데의 고향"),
    ("derbe", "Derbe", "더베", "city", "1차 여행 회항지"),
    ("troas", "Troas", "드로아", "city", "마게도냐 환상, 유라굴로 항해"),
    ("assos", "Assos", "앗소", "city", ""),
    ("philippi", "Philippi", "빌립보", "city", "유럽 첫 교회, 빌립보서"),
    ("thessalonica", "Thessalonica", "데살로니가", "city", ""),
    ("berea", "Berea", "베레아", "city", "베뢰아 사람의 간절함"),
    ("athens", "Athens", "아테네", "city", "아레오바고 설교"),
    ("corinth", "Corinth", "고린도", "city", "1년 6개월 체류"),
    ("ephesus", "Ephesus", "에베소", "city", "아르테미스 신전, 3년 사역"),
    ("smyrna", "Smyrna", "서머나", "city", "계시록 2교회(현 이즈미르)"),
    ("pergamum", "Pergamum", "버가모", "city", "계시록 3교회(사탄의 왕좌)"),
    ("thyatira", "Thyatira", "두아디라", "city", "계시록 4교회(루디아)"),
    ("sardis", "Sardis", "사데", "city", "계시록 5교회(죽은 교회)"),
    ("philadelphia", "Philadelphia", "빌라델비아", "city", "계시록 6교회(현 알라셰히르)"),
    ("laodicea", "Laodicea", "라오디게아", "city", "계시록 7교회(미지근한 교회)"),
    ("colossae", "Colossae", "골로새", "city", "골로새서 수신지"),
    ("hierapolis", "Hierapolis", "히에라폴리스", "city", "골로새·라오디게아 삼각"),
    ("miletus", "Miletus", "밀레도", "city", "에베소 장로들에게 고별 설교"),
    ("patmos", "Patmos", "밧모섬", "island", "요한의 계시"),
    ("rhodes", "Rhodes 1", "로도섬", "island", ""),
    ("cos", "Cos", "고스섬", "island", ""),
    ("samos", "Samos", "사모섬", "island", ""),
    ("chios", "Chios", "기오섬", "island", ""),
    ("myra", "Myra", "무라", "city", "로마 호송선 환승"),
    ("patara", "Patara", "바다라", "city", "3차 여행 마지막 항구"),
    ("fair_havens", "Fair Havens", "아름다운 항구", "place", "크레타 남안, 유라굴로 전"),
    ("malta", "Malta", "멜리데섬", "island", "바울의 겨울"),
    ("syracuse", "Syracuse", "수라쿠사", "city", "시칠리아 3일 정박"),
    ("rhegium", "Rhegium", "레기온", "city", ""),
    ("puteoli", "Puteoli", "보디올", "city", "이탈리아 상륙지"),
    ("forum_of_appius", "Forum of Appius", "아비오 광장", "place", "로마 가도 43마일 지점"),
    ("rome", "Rome", "로마", "city", "사도행전 결말 — 제국 수도"),
    ("tyre", "Tyre", "두로", "city", "페니키아 해상 강국"),
    ("sidon", "Sidon", "시돈", "city", "페니키아 최고(最古) 도시"),
]


GEOM_DIR = RAW / "geometry"
GEOM_URL = BASE + "/geometry/"


def fetch_geometry(fname: str):
    """Download (once) and parse a place's geometry file: labels need the real line/polygon."""
    if not fname:
        return None
    dst = GEOM_DIR / fname
    if not dst.exists():
        GEOM_DIR.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(GEOM_URL + fname, timeout=120) as r, open(dst, "wb") as f:
                f.write(r.read())
        except Exception:
            return None
    try:
        return json.loads(dst.read_text(encoding="utf-8"))
    except Exception:
        return None


def _lines(g):
    if not g:
        return []
    t = g.get("type")
    c = g.get("coordinates")
    if t == "LineString":
        return [c]
    if t == "MultiLineString":
        return list(c)
    return []


def _polyrings(g):
    if not g:
        return []
    t = g.get("type")
    c = g.get("coordinates")
    if t == "Polygon":
        return [c]
    if t == "MultiPolygon":
        return list(c)
    return []


def river_points(gj: dict):
    """Points at 25 / 45 / 70 % along the longest line of a river geometry."""
    if not gj or not gj.get("features"):
        return {}
    best, best_len = None, 0.0
    for f in gj["features"]:
        for ring in _lines(f.get("geometry")):
            ln = 0.0
            for i in range(1, len(ring)):
                dx = (ring[i][0] - ring[i - 1][0]) * 111.32 * math.cos(math.radians(ring[i][1]))
                dy = (ring[i][1] - ring[i - 1][1]) * 111.32
                ln += math.hypot(dx, dy)
            if ln > best_len:
                best, best_len = ring, ln
    if not best:
        return {}
    seg = []
    for i in range(1, len(best)):
        dx = (best[i][0] - best[i - 1][0]) * 111.32 * math.cos(math.radians(best[i][1]))
        dy = (best[i][1] - best[i - 1][1]) * 111.32
        seg.append(math.hypot(dx, dy))
    total = sum(seg)
    out = {}
    for t in (0.25, 0.45, 0.70):
        need = total * t
        acc = 0.0
        pick = len(best) - 1
        for i, step in enumerate(seg):
            if acc + step >= need:
                pick = i + 1
                break
            acc += step
        out[t] = [round(best[pick][0], 5), round(best[pick][1], 5)]
    return out


def label_from_geometry(gj: dict, category: str):
    """A label anchor from the dataset's own geometry, not from the river-mouth point.

    river  -> point at 45 % of the longest line (Euphrates and Tigris both resolve to
              the same Shatt al-Arab representative point, which collides); the 25/45/70 %
              options are stored separately so a camera can pick the one in frame.
    region -> shapely representative_point() of the largest polygon (inside the area)
    """
    if not gj or not gj.get("features"):
        return None, None
    geoms = [f.get("geometry") for f in gj["features"]]
    if category == "river":
        pts = river_points(gj)
        if not pts:
            return None, None
        return pts.get(0.45), "path @45% of longest line"
    if category in ("region", "mountain", "place"):
        try:
            from shapely.geometry import Polygon
            polys = []
            for g in geoms:
                for ring in _polyrings(g):
                    if len(ring) >= 1 and len(ring[0]) >= 4:
                        polys.append(Polygon(ring[0], holes=ring[1:]))
            if polys:
                polys.sort(key=lambda p: p.area, reverse=True)
                p = polys[0]
                if not p.is_valid:
                    p = p.buffer(0)
                pt = p.representative_point()
                return [round(pt.x, 5), round(pt.y, 5)], "polygon representative point"
        except Exception:
            return None, None
    return None, None


# explicit identification picks where the top-scored candidate is wrong for the route
PREFER = {
    # Pi-hahiroth: the top pick (255) sits on the Mediterranean coast; this exodus route
    # follows the traditional Gulf-of-Suez crossing, so the plain near Jabal Jinayfah
    # (32.4695, 30.2252) is the coherent station. The other candidate stays in `alternatives`.
    "pi_hahiroth": "me3cdde",
}


def build_places(ancient, modern, geom):
    by_fid = {}
    for rec in ancient:
        by_fid.setdefault(rec["friendly_id"].lower(), rec)
    out, missing = [], []
    for key, fid, ko, cat, note in PLACES:
        rec = by_fid.get(fid.lower())
        if rec is None:
            missing.append((key, fid, "no ancient record"))
            continue
        r = resolve(rec, modern, geom)
        if not r["coords"]:
            missing.append((key, fid, "no coordinate in any identification"))
            continue
        note_extra = ""
        if key in PREFER:
            want = PREFER[key]
            all_ids = ([r["best"]] if r["best"] else []) + r["alternatives"]
            pick = next((a for a in all_ids if a.get("modern_id") == want), None)
            if pick:
                r["coords"] = pick["coords"]
                r["best"] = pick
                note_extra = " (전승 남로 기준 후보를 선택)"
        gj = fetch_geometry(rec.get("geojson_file"))
        label_point, label_method = label_from_geometry(gj, cat)
        label_points = {f"p{int(k*100)}": v for k, v in river_points(gj).items()} if cat == "river" else None
        out.append({
            "key": key,
            "name": fid,
            "ko": ko,
            "category": cat,
            "coords": r["coords"],
            "label_point": label_point or r["coords"],
            "label_point_method": label_method or "identification point",
            "label_points": label_points,
            "lonlat_text": f"{r['coords'][1]:.4f}N {r['coords'][0]:.4f}E",
            "confidence": r["best"]["score"],
            "modern_name": r["best"].get("modern_name"),
            "modern_id": r["best"].get("modern_id"),
            "openbible_id": r["openbible_id"],
            "friendly_id": fid,
            "types": r["types"],
            "verses": r["verses"],
            "first_verse": r["first_verse"],
            "alternatives": r["alternatives"],
            "rough_boundary": r["rough_boundary"],
            "note": note + note_extra,
        })
    return out, missing


# ------------------------------------------------------------------ routes
ROUTES = [
    dict(
        id="exodus",
        name="The Exodus (traditional Sinai route)",
        ko="출애굽 노정",
        year_bc=1250,
        stops=[
            ("rameses", "Exod.12.37", "고센 출발"),
            ("succoth_2", "Exod.12.37", "제1 야영지"),
            ("etham", "Exod.13.20", "광야 끝"),
            ("pi_hahiroth", "Exod.14.2", "바알스본 앞, 홍해 도하"),
            ("marah", "Exod.15.23", "쓴 물 → 단 물"),
            ("elim", "Exod.15.27", "12샘"),
            ("rephidim", "Exod.17.1", "아말렉 전투"),
            ("mount_sinai", "Exod.19.1", "십계명"),
            ("kadesh_barnea", "Num.13.26", "12정탐꾼, 40년 유랑의 거점"),
            ("punon", "Num.33.42", "에돔 우회 노정"),
            ("oboth", "Num.33.43", "모압 국경 접근"),
            ("shittim", "Num.25.1", "요단 동편 마지막 야영"),
            ("jericho_1", "Josh.4.19", "요단 도하 후 첫 성"),
        ],
        note="전승적 시내산 경로. 출애굽 경로는 학술적으로 북로(지중해 연안)·중로·남로 설이 "
             "갈리며, 이 폴리라인은 OpenBible.info가 전승지로 채점한 지명들을 순서대로 이은 것이다. "
             "측량된 도로·항로가 아니다.",
    ),
    dict(
        id="paul_1",
        name="Paul's first missionary journey (Acts 13-14)",
        ko="바울 1차 전도여행",
        year_ad=47,
        stops=[
            ("antioch_1", "Acts.13.1", "파견 교회"),
            ("seleucia", "Acts.13.4", "외항"),
            ("salamis", "Acts.13.5", "구브로 첫 설교"),
            ("paphos", "Acts.13.6", "총독 회심"),
            ("perga", "Acts.13.13", "요한 마가 이탈"),
            ("antioch_2", "Acts.13.14", "이방인 선교 전환"),
            ("iconium", "Acts.13.51", ""),
            ("lystra", "Acts.14.8", "루스드라 치유"),
            ("derbe", "Acts.14.20", "회항점"),
            ("lystra", "Acts.14.21", "귀환하며 교회 세움"),
            ("iconium", "Acts.14.21", ""),
            ("antioch_2", "Acts.14.21", ""),
            ("perga", "Acts.14.25", ""),
            ("attalia", "Acts.14.25", "출항"),
            ("antioch_1", "Acts.14.26", "보고"),
        ],
        note="역순 구간(더베→루스드라→이고니온→비시디아 안디옥→버가)을 포함한 실제 왕복 순서.",
    ),
    dict(
        id="paul_2",
        name="Paul's second missionary journey (Acts 15:36-18:22)",
        ko="바울 2차 전도여행",
        year_ad=49,
        stops=[
            ("antioch_1", "Acts.15.36", ""),
            ("tarsus", "Acts.15.41", "길리기아 경유"),
            ("derbe", "Acts.16.1", "디모데 합류"),
            ("lystra", "Acts.16.1", ""),
            ("iconium", "Acts.16.2", ""),
            ("troas", "Acts.16.8", "마게도냐 환상"),
            ("philippi", "Acts.16.12", "유럽 첫 교회"),
            ("thessalonica", "Acts.17.1", ""),
            ("berea", "Acts.17.10", ""),
            ("athens", "Acts.17.16", "아레오바고"),
            ("corinth", "Acts.18.1", "1년 6개월"),
            ("ephesus", "Acts.18.19", "짧은 방문"),
            ("caesarea", "Acts.18.22", "상륙"),
            ("antioch_1", "Acts.18.22", "귀환"),
        ],
        note="",
    ),
    dict(
        id="paul_3",
        name="Paul's third missionary journey (Acts 18:23-21:17)",
        ko="바울 3차 전도여행",
        year_ad=53,
        stops=[
            ("antioch_1", "Acts.18.23", ""),
            ("iconium", "Acts.18.23", "갈라디아·브루기아 경유"),
            ("ephesus", "Acts.19.1", "3년 사역"),
            ("troas", "Acts.20.6", "무교절 후"),
            ("assos", "Acts.20.13", "육로 재회"),
            ("miletus", "Acts.20.17", "장로 고별"),
            ("cos", "Acts.21.1", ""),
            ("rhodes", "Acts.21.1", ""),
            ("patara", "Acts.21.1", "환승"),
            ("tyre", "Acts.21.3", "7일 체류"),
            ("ptolemais", "Acts.21.7", "1일"),
            ("caesarea", "Acts.21.8", "빌립의 집"),
            ("jerusalem", "Acts.21.17", "체포"),
        ],
        note="",
    ),
    dict(
        id="paul_rome",
        name="The voyage to Rome (Acts 27-28)",
        ko="바울의 로마 호송 항해",
        year_ad=59,
        stops=[
            ("caesarea", "Acts.27.1", "출항"),
            ("sidon", "Acts.27.3", ""),
            ("myra", "Acts.27.5", "알렉산드리아선 환승"),
            ("fair_havens", "Acts.27.8", "크레타 남안"),
            ("malta", "Acts.28.1", "난파 후 3개월"),
            ("syracuse", "Acts.28.12", "3일"),
            ("rhegium", "Acts.28.13", ""),
            ("puteoli", "Acts.28.13", "이탈리아 상륙"),
            ("forum_of_appius", "Acts.28.15", "로마 형제들과 조우"),
            ("rome", "Acts.28.16", "가택 연금 2년"),
        ],
        note="유라굴로(북동풍) 표류 구간은 실제 항로가 아니라 지명 간 직선 구간이다.",
    ),
    dict(
        id="rev7",
        name="The seven churches of Revelation",
        ko="계시록 7교회",
        year_ad=95,
        stops=[
            ("ephesus", "Rev.2.1", "첫 사랑을 버린 교회"),
            ("smyrna", "Rev.2.8", "환난과 궁핍, 그러나 부요"),
            ("pergamum", "Rev.2.12", "사탄의 왕좌가 있는 곳"),
            ("thyatira", "Rev.2.18", "이세벨을 용납한 교회"),
            ("sardis", "Rev.3.1", "살았다 하나 죽은 교회"),
            ("philadelphia", "Rev.3.7", "열린 문"),
            ("laodicea", "Rev.3.14", "미지근한 교회"),
        ],
        note="요한이 밧모섬에서 편지한 순서(Rev.1:11)를 따른 북상 경로.",
    ),
]


def build_routes(places):
    pmap = {p["key"]: p for p in places}
    out = []
    for spec in ROUTES:
        stations, missing = [], []
        for key, ref, note in spec["stops"]:
            p = pmap.get(key)
            if p is None:
                missing.append(key)
                continue
            stations.append({
                "key": key,
                "label": p["name"].upper(),
                "ko": p["ko"],
                "coords": p["coords"],
                "label_point": p.get("label_point", p["coords"]),
                "scripture": ref,
                "note": note,
                "confidence": p["confidence"],
            })
        lons = [s["coords"][0] for s in stations]
        lats = [s["coords"][1] for s in stations]
        out.append({
            "id": spec["id"],
            "name": spec["name"],
            "ko": spec["ko"],
            "year_bc": spec.get("year_bc"),
            "year_ad": spec.get("year_ad"),
            "stops": stations,
            "n_stops": len(stations),
            "bounds": [round(min(lons), 3), round(min(lats), 3),
                       round(max(lons), 3), round(max(lats), 3)] if stations else None,
            "missing": missing,
            "method": "polyline through OpenBible-identified stations (great-circle legs); "
                      "not a surveyed road or sea lane",
            "note": spec["note"],
        })
    return out


# ------------------------------------------------------------------ tribes
# tribe -> (ko, region, principal towns, note)
TRIBES = [
    ("Judah", "유다", "west", ["hebron", "bethlehem", "lachish", "adullam", "debir_1", "engedi"],
     "Josh.15 — 헤브론·베들레헴·라기스 축"),
    ("Simeon", "시므온", "west", ["beersheba_1", "hormah", "ziklag", "arad_1", "aroer_3"],
     "Josh.19.1-9 — 유다 남부 안에 둘러싸인 영역"),
    ("Benjamin", "베냐민", "west", ["jerusalem", "gibeon", "bethel_1", "mizpah_3", "jericho_1", "ai_1"],
     "Josh.18.11-28 — 예루살렘~여리고 축"),
    ("Dan", "단", "west", ["zorah", "aijalon_1", "timnah_1", "joppa"],
     "Josh.19.40-48 첫 분깃(해안). 이후 북방 라이스(단)로 이동 — tribes_notes 참조"),
    ("Ephraim", "에브라임", "west", ["shechem", "shiloh", "gezer"],
     "Josh.16 — 세겜·실로 중심 산지"),
    ("Manasseh (west)", "므낫세(서)", "west", ["megiddo", "taanach", "dor", "en_dor"],
     "Josh.17 — 이스르엘 평야 서쪽"),
    ("Issachar", "잇사갈", "west", ["jezreel_2", "shunem", "mount_tabor"],
     "Josh.19.17-23 — 이스르엘 평야 동쪽"),
    ("Zebulun", "스불론", "west", ["nazareth", "jokneam", "bethlehem_zeb"],
     "Josh.19.10-16 — 나사렛 산지"),
    ("Asher", "아셀", "west", ["achshaph", "achzib_2", "ptolemais", "dor"],
     "Josh.19.24-31 — 북부 해안"),
    ("Naphtali", "납달리", "west", ["hazor_1", "kedesh_1", "chinnereth", "capernaum", "chorazin"],
     "Josh.19.32-39 — 갈릴리 호 북안"),
    ("Reuben", "르우벤", "east", ["dibon_1", "aroer_1", "medeba", "heshbon"],
     "Josh.13.15-23 — 아르논 이북 모압 고원"),
    ("Gad", "갓", "east", ["succoth_1", "penuel", "mahanaim", "jabesh_gilead"],
     "Josh.13.24-28 — 얍복강 연안"),
    ("Manasseh (east)", "므낫세(동)", "east", ["ashtaroth", "edrei_1", "golan", "ramoth_gilead"],
     "Josh.13.29-31 — 바산·길르앗"),
    ("Levi (cities)", "레위(성읍)", "cities", ["kedesh_1", "shechem", "hebron", "bezer", "ramoth_gilead", "golan"],
     "Num.35 / Josh.20 — 영토 없이 6 도피성 + 48 성읍"),
]


def build_tribes(places):
    from shapely.geometry import MultiPoint, Polygon

    pmap = {p["key"]: p for p in places}
    out = []
    for name, ko, region, towns, note in TRIBES:
        pts, missing = [], []
        for k in towns:
            p = pmap.get(k)
            if p is None:
                missing.append(k)
                continue
            pts.append((p["coords"][0], p["coords"][1], k))
        if not pts:
            continue
        hull = MultiPoint([(x, y) for x, y, _ in pts]).convex_hull
        if not isinstance(hull, Polygon):
            # 2 towns (or collinear): a 6 km ribbon around the line, so the renderer
            # still gets a visible band instead of a zero-area sliver.
            hull = hull.buffer(0.055)
        ring = [[round(x, 4), round(y, 4)] for x, y in hull.exterior.coords]
        # shoelace in degrees -> km², cos(lat) scaled at the centroid
        s2 = 0.0
        for i in range(len(ring) - 1):
            x1, y1 = ring[i]
            x2, y2 = ring[i + 1]
            s2 += x1 * y2 - x2 * y1
        cx = sum(x for x, _, _ in pts) / len(pts)
        cy = sum(y for _, y, _ in pts) / len(pts)
        area_deg2 = abs(s2) / 2
        area_km2 = area_deg2 * 111.32 * (111.32 * math.cos(math.radians(cy)))
        out.append({
            "tribe": name,
            "ko": ko,
            "region": region,
            "anchor": [round(cx, 4), round(cy, 4)],
            "towns": [{"key": k, "coords": [round(x, 4), round(y, 4)],
                       "name": pmap[k]["name"]} for x, y, k in pts],
            "hull": ring,
            "hull_area_km2": round(area_km2),
            "missing_towns": missing,
            "method": "schematic convex hull of principal towns (OpenBible coords) — "
                      "NOT a boundary surveyed from Joshua 13-19",
            "note": note,
        })
    return out


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true", help="re-download the raw dataset")
    args = ap.parse_args(argv)

    fetch(force=args.fetch)
    ancient, modern, geom = load_raw()
    print(f"raw: ancient={len(ancient)} modern={len(modern)} geometry={len(geom)}")

    OUT.mkdir(parents=True, exist_ok=True)

    # 1. every place
    every = []
    for rec in ancient:
        r = resolve(rec, modern, geom)
        if not r["coords"]:
            continue
        every.append({
            "friendly_id": r["friendly_id"],
            "openbible_id": r["openbible_id"],
            "types": r["types"],
            "coords": r["coords"],
            "confidence": r["best"]["score"],
            "modern_name": r["best"].get("modern_name"),
            "modern_id": r["best"].get("modern_id"),
            "geometry_id": r["best"].get("geometry_id"),
            "verses": r["verses"],
            "first_verse": r["first_verse"],
            "n_alternatives": len(r["alternatives"]),
            "rough_boundary": r["rough_boundary"],
        })
    with open(OUT / "all_places.json", "w", encoding="utf-8") as f:
        json.dump({"licence": LICENCE, "attribution": ATTRIBUTION,
                   "count": len(every), "places": every}, f, ensure_ascii=False, indent=1)

    # 2. curated
    places, missing = build_places(ancient, modern, geom)
    with open(OUT / "places.json", "w", encoding="utf-8") as f:
        json.dump({"licence": LICENCE, "attribution": ATTRIBUTION,
                   "coordinate_order": "lon,lat",
                   "confidence_note": "OpenBible best_path_score; 1000 = primary identification",
                   "count": len(places), "missing": missing, "places": places},
                  f, ensure_ascii=False, indent=1)

    # 3. routes
    routes = build_routes(places)
    with open(OUT / "routes.json", "w", encoding="utf-8") as f:
        json.dump({"licence": LICENCE, "attribution": ATTRIBUTION,
                   "coordinate_order": "lon,lat",
                   "routes": routes}, f, ensure_ascii=False, indent=1)

    # 4. tribes
    tribes = build_tribes(places)
    with open(OUT / "tribes.json", "w", encoding="utf-8") as f:
        json.dump({"licence": LICENCE, "attribution": ATTRIBUTION,
                   "coordinate_order": "lon,lat",
                   "tribes": tribes,
                   "hull_warning": "Hulls are schematic. Simeon sits inside Judah; Dan's hull is "
                                   "the coastal first allotment (Josh 19:40-48), not the later "
                                   "northern home at Tel Dan. Levi has cities, not a territory."},
                  f, ensure_ascii=False, indent=1)

    # 5. source record
    src = {
        "dataset": "OpenBible.info Bible Geocoding Data (ancient / modern / geometry jsonl)",
        "project_page": "https://www.openbible.info/geo/",
        "repository": "https://github.com/openbibleinfo/Bible-Geocoding-Data",
        "retrieved": RETRIEVED,
        "licence": LICENCE,
        "licence_url": "https://creativecommons.org/licenses/by/4.0/",
        "attribution": ATTRIBUTION,
        "commercial_ok": True,
        "files": {n: {"sha1": sha1(RAW / n)} for n in FILES if (RAW / n).exists()},
        "counts": {"ancient": len(ancient), "modern": len(modern), "geometry": len(geom),
                   "all_places_with_coords": len(every), "curated": len(places),
                   "routes": len(routes), "tribes": len(tribes)},
        "notes": "Each ancient place keeps up to 5 alternative identifications with scores; "
                 "renders should prefer confidence >= 500. Region places carry a rough_boundary "
                 "ring from the dataset's geometry file (when present).",
    }
    with open(OUT / "SOURCE.json", "w", encoding="utf-8") as f:
        json.dump(src, f, ensure_ascii=False, indent=1)

    print(f"places {len(places)} (missing {len(missing)}), routes {len(routes)}, "
          f"tribes {len(tribes)}, all {len(every)}")
    if missing:
        print("MISSING:", missing)
    for r in routes:
        print(f"  {r['id']:<10} {r['n_stops']:>2} stops  bounds {r['bounds']}"
              + (f"  missing={r['missing']}" if r['missing'] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
