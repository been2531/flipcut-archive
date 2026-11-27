#!/usr/bin/env python3
"""fact_bank builder / validator.

Reads the three fact-bank JSON files, validates them against the schema
documented in README.md, resolves biblical place keys against the OpenBible
gazetteer already in this repo (work/timelapse/geo_bank/bible/places.json),
writes a flat source index, and renders the human-readable .md sheets.

    python3 build.py            # validate + render (fails on error)
    python3 build.py --check    # validate only

Design rule: JSON is the single source of truth. The .md files are generated
from it, so a figure can never drift between the two.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TL = HERE.parent
PLACES = TL / "geo_bank" / "bible" / "places.json"

BANKS = [
    ("biblical_facts.json", "biblical"),
    ("historical_wars_facts.json", "historical"),
    ("modern_geo_facts.json", "modern"),
]

STATUS = {
    "attested": "1차 사료·공식 통계에서 직접 확인됨",
    "consensus": "학계·기관 다수 견해",
    "debated": "견해가 갈림 — 값은 범위로 제시",
    "reconstructed": "복원·추정값 (계산 근거 있음)",
    "primary_text": "원전 텍스트 자체가 근거 (성경 구절 등)",
}

SUBTITLE_MAX = 60


def load_places():
    if not PLACES.exists():
        return {}
    d = json.loads(PLACES.read_text())
    return {p["key"]: p for p in d["places"]}


def validate(bank, path, errors, warnings):
    need_top = ["schema", "bank", "title_ko", "built", "status_vocab", "sources", "episodes"]
    for k in need_top:
        if k not in bank:
            errors.append(f"{path}: missing top-level '{k}'")
    if bank.get("bank") != path.replace("_facts.json", "").split("_")[0] and False:
        pass

    sources = bank.get("sources", {})
    used = set()
    seen_ep, seen_fact = set(), set()

    for si, s in sources.items():
        for k in ("publisher", "title", "url", "accessed"):
            if not s.get(k):
                errors.append(f"{path}: source {si} missing '{k}'")
        if not str(s.get("url", "")).startswith("http"):
            errors.append(f"{path}: source {si} url is not http(s)")

    for ep in bank.get("episodes", []):
        eid = ep.get("id")
        if not eid:
            errors.append(f"{path}: episode without id")
            continue
        if eid in seen_ep:
            errors.append(f"{path}: duplicate episode id {eid}")
        seen_ep.add(eid)

        for k in ("title_ko", "period_ko", "hook_ko", "facts"):
            if k not in ep:
                errors.append(f"{path}/{eid}: missing '{k}'")

        per = ep.get("period", {})
        if "start" in per and "end" in per and per["start"] is not None and per["end"] is not None:
            if per["start"] > per["end"]:
                errors.append(f"{path}/{eid}: period.start > period.end")

        if not ep.get("facts"):
            errors.append(f"{path}/{eid}: no facts")
        for f in ep.get("facts", []):
            fid = f.get("id")
            if not fid:
                errors.append(f"{path}/{eid}: fact without id")
                continue
            if fid in seen_fact:
                errors.append(f"{path}: duplicate fact id {fid}")
            seen_fact.add(fid)
            for k in ("claim_ko", "status", "sources", "subtitle_ko"):
                if not f.get(k):
                    errors.append(f"{path}/{fid}: missing '{k}'")
            if f.get("status") not in STATUS:
                errors.append(f"{path}/{fid}: bad status '{f.get('status')}'")
            if not f.get("sources"):
                errors.append(f"{path}/{fid}: no sources")
            for sid in f.get("sources", []):
                if sid not in sources:
                    errors.append(f"{path}/{fid}: unknown source id {sid}")
                used.add(sid)
            if len(f.get("subtitle_ko", "")) > SUBTITLE_MAX:
                errors.append(
                    f"{path}/{fid}: subtitle_ko {len(f['subtitle_ko'])} chars > {SUBTITLE_MAX}")
            if f.get("status") in ("debated", "reconstructed") and not f.get("caution_ko"):
                warnings.append(f"{path}/{fid}: {f['status']} without caution_ko")
            if "sort_year" in f and f["sort_year"] is not None and not isinstance(f["sort_year"], int):
                errors.append(f"{path}/{fid}: sort_year must be int (BC = negative)")

        for g in ep.get("geo", []):
            if "place_key" in g:
                if g["place_key"] not in PLACES_CACHE:
                    errors.append(f"{path}/{eid}: unknown place_key {g['place_key']}")
            else:
                lat, lon = g.get("lat"), g.get("lon")
                if not isinstance(lat, (int, float)) or not -90 <= lat <= 90:
                    errors.append(f"{path}/{eid}: bad lat in geo {g.get('name_ko')}")
                if not isinstance(lon, (int, float)) or not -180 <= lon <= 180:
                    errors.append(f"{path}/{eid}: bad lon in geo {g.get('name_ko')}")
                if not g.get("coord_source"):
                    errors.append(f"{path}/{eid}: geo {g.get('name_ko')} needs coord_source")

    for sid in sources:
        if sid not in used:
            warnings.append(f"{path}: source {sid} defined but never referenced")


def resolve_geo(ep):
    out = []
    for g in ep.get("geo", []):
        if "place_key" in g:
            p = PLACES_CACHE[g["place_key"]]
            lon, lat = p["coords"]          # OpenBible stores lon,lat
            name = g.get("name_ko") or p["ko"]
            out.append({
                "name_ko": name, "lat": lat, "lon": lon,
                "confidence": p.get("confidence"),
                "coord_source": "OpenBible.info (CC BY 4.0) via geo_bank/bible/places.json",
                "note_ko": g.get("note_ko", ""),
            })
        else:
            out.append(g)
    return out


def fmt_period(ep):
    per = ep.get("period", {})
    s, e = per.get("start"), per.get("end")

    def y(v):
        if v is None:
            return None
        return f"BC {abs(v)}" if v < 0 else f"AD {v}"

    if s is None and e is None:
        return ep.get("period_ko", "")
    if s == e or e is None:
        return y(s)
    return f"{y(s)} ~ {y(e)}"


def render(bank, md_path):
    L = []
    add = L.append
    add(f"# {bank['title_ko']}")
    add("")
    add(f"- 재생목록: **{bank.get('playlist', {}).get('label_ko', bank['bank'])}**")
    add(f"- 생성일: {bank['built']} · 스키마 `{bank['schema']}` · 에피소드 {len(bank['episodes'])}개 · "
        f"팩트 {sum(len(e['facts']) for e in bank['episodes'])}개 · 출처 {len(bank['sources'])}건")
    add(f"- 원본: `{md_path.with_suffix('.json').name}` (이 문서는 JSON에서 자동 생성 — 직접 고치지 말 것)")
    add("")
    if bank.get("editor_note_ko"):
        add(f"> {bank['editor_note_ko']}")
        add("")

    add("## 상태 표기")
    add("")
    add("| 코드 | 의미 |")
    add("|---|---|")
    for k, v in bank["status_vocab"].items():
        add(f"| `{k}` | {v} |")
    add("")

    add("## 에피소드 인덱스")
    add("")
    add("| # | 에피소드 | 시대 | 팩트 수 |")
    add("|---|---|---|---|")
    for ep in bank["episodes"]:
        add(f"| {ep.get('order', '')} | [{ep['title_ko']}](#{ep['id']}) | {fmt_period(ep)} | {len(ep['facts'])} |")
    add("")

    for ep in bank["episodes"]:
        add(f"<a id=\"{ep['id']}\"></a>")
        add(f"## {ep.get('order', '')}. {ep['title_ko']}")
        add("")
        add(f"**시대** {ep.get('period_ko', fmt_period(ep))}")
        add("")
        add(f"**훅** {ep['hook_ko']}")
        add("")
        if ep.get("logline_ko"):
            add(f"**한 줄 줄거리** {ep['logline_ko']}")
            add("")
        if ep.get("turning_point_ko"):
            add(f"**전략적 전환점** {ep['turning_point_ko']}")
            add("")

        add("### 검증 팩트")
        add("")
        add("| # | 팩트 | 값 / 연대 | 상태 | 출처 |")
        add("|---|---|---|---|---|")
        for i, f in enumerate(ep["facts"], 1):
            claim = f["claim_ko"].replace("|", "\\|")
            val = (f.get("value_ko") or "").replace("|", "\\|")
            add(f"| {i} | {claim} | {val} | `{f['status']}` | {', '.join(f['sources'])} |")
        add("")

        add("### 자막 후보 (1줄 고정)")
        add("")
        for f in ep["facts"]:
            add(f"- `{f['id']}` — {f['subtitle_ko']}")
        add("")

        if ep.get("guide_ko"):
            add("### 서술 가이드")
            add("")
            for gline in ep["guide_ko"]:
                add(f"- {gline}")
            add("")

        if ep.get("beats_ko"):
            add("### 나레이션 비트")
            add("")
            for i, b in enumerate(ep["beats_ko"], 1):
                add(f"{i}. {b}")
            add("")

        geo = resolve_geo(ep)
        if geo:
            add("### 지도 좌표")
            add("")
            add("| 지명 | 위도 | 경도 | 신뢰도 | 비고 |")
            add("|---|---|---|---|---|")
            for g in geo:
                conf = g.get("confidence")
                add(f"| {g['name_ko']} | {g['lat']:.4f} | {g['lon']:.4f} | "
                    f"{conf if conf is not None else '-'} | {g.get('note_ko', '')} |")
            add("")
            if any(g.get("confidence") is not None for g in geo):
                add("*좌표: OpenBible.info Bible Geocoding (CC BY 4.0) — confidence 1000=1차 비정, 500 이상 권장*")
            else:
                add("*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*")
            add("")

        if ep.get("avoid_ko"):
            add("### 쓰면 안 되는 말 (과장·오류)")
            add("")
            for a in ep["avoid_ko"]:
                add(f"- {a}")
            add("")

        if ep.get("open_questions_ko"):
            add("### 미확인 / 논쟁 중")
            add("")
            for a in ep["open_questions_ko"]:
                add(f"- {a}")
            add("")

        add("---")
        add("")

    add("## 출처 목록")
    add("")
    add("| ID | 발행처 | 제목 | 발행일 | 접속일 | URL |")
    add("|---|---|---|---|---|---|")
    for sid, s in bank["sources"].items():
        add(f"| {sid} | {s['publisher']} | {s['title']} | {s.get('date', '-')} | {s['accessed']} | <{s['url']}> |")
    add("")
    add("*모든 수치는 위 출처를 실제로 열람해 확인한 값만 실었다. 값이 출처마다 다르면 범위로 적고 "
        "어느 출처가 어떤 값을 주는지 팩트별 `caution_ko`에 남겼다.*")
    md_path.write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    check_only = "--check" in sys.argv
    errors, warnings = [], []
    index = {}

    for fname, key in BANKS:
        p = HERE / fname
        if not p.exists():
            errors.append(f"{fname}: missing")
            continue
        bank = json.loads(p.read_text(encoding="utf-8"))
        validate(bank, fname, errors, warnings)
        for sid, s in bank["sources"].items():
            index[f"{key}:{sid}"] = {k: s.get(k) for k in
                                     ("publisher", "title", "url", "date", "accessed", "kind", "licence")}

    print(f"validated {len(BANKS)} banks, {len(index)} sources")
    for w in warnings:
        print("WARN ", w)
    if errors:
        for e in errors:
            print("ERROR", e)
        print(f"{len(errors)} error(s)")
        return 1

    if not check_only:
        for fname, key in BANKS:
            p = HERE / fname
            if not p.exists():
                continue
            bank = json.loads(p.read_text(encoding="utf-8"))
            render(bank, p.with_suffix(".md"))
            print("rendered", p.with_suffix(".md").name)
        (HERE / "sources_index.json").write_text(
            json.dumps({"built": "2026-11-23", "count": len(index), "sources": index},
                       ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("wrote sources_index.json")
    return 0


PLACES_CACHE = load_places()

if __name__ == "__main__":
    sys.exit(main())
