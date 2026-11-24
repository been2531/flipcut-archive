#!/usr/bin/env python3
"""Emit the 12-episode scenario queue for playlists historical_war and modern_geo.

    python3 scenarios/build_war_geo_scenarios.py

Writes
  work/timelapse/scenarios/historical_war/01..06_*.json
  work/timelapse/scenarios/modern_geo/01..06_*.json

Nothing here renders or uploads. Asset ids are checked against
assets_docu/manifest.json, geo refs against geo_bank, fact ids against fact_bank, and
subtitle length against the 55-character rule at build time (the validator re-checks
all of it from the files).
"""
from __future__ import annotations

import json
from pathlib import Path

import scenario_core as C

OUT = C.SCEN
CHANNEL = "@globeflipx"
SUB_MAX = 55

MONTH_RE = (r"\b(?:January|February|March|April|May|June|July|August|September|October|"
            r"November|December)\b")
YEAR_RE = r"\b(?:1[5-9]\d\d|20\d\d)\b"
DAY_MONTH_RE = (r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|"
                r"September|October|November|December)\b")


def _loose_numbers(text: str) -> list:
    """Digits that are NOT part of a date (day-month or a four-digit year)."""
    import re
    t = re.sub(DAY_MONTH_RE, " ", text)
    t = re.sub(YEAR_RE, " ", t)
    return re.findall(r"\d+", t)


# --------------------------------------------------------------------- helpers
def _refs(pins):
    return [p[0] for p in pins]


def _kind_counts(refs):
    out = {"place": [], "chokepoint": [], "hotspot": [], "port": []}
    for r in refs:
        k = r.split(":", 1)[0]
        out.setdefault(k, []).append(r.split(":", 1)[1])
    return out


def _data_check(playlist, datas):
    """data_refs must name a value that really sits in the bank."""
    for d in datas:
        ref = d["ref"]
        kind, _, ident = ref.partition(":")
        if kind != "chokepoint":
            raise SystemExit(f"data_ref on non-chokepoint {ref}")
        c = C.chokepoints()[ident]
        if d["field"] == "width_km":
            if c["width_km"] is None or abs(c["width_km"] - d["value"]) > 1e-9:
                raise SystemExit(f"{ref} width_km {c['width_km']} != {d['value']}")
        elif d["field"].startswith("eia_flows."):
            year = d["field"].split(".", 1)[1]
            flows = c["eia_flows"]
            years = [str(y) for y in flows["years"]]
            if year not in years:
                raise SystemExit(f"{ref} has no EIA year {year}")
            val = flows["values"][years.index(year)]
            if abs(val - d["value"]) > 1e-9:
                raise SystemExit(f"{ref} EIA {year} {val} != {d['value']}")
        else:
            raise SystemExit(f"unsupported data field {d['field']}")


cut = C.cut


def build_episode(ep: dict) -> dict:
    playlist = ep["playlist"]
    cuts_out = []
    fact_pool = []
    cuts_src = ep["cuts"]
    if ep.get("sort_cuts", True):
        # stable: cuts that share a year keep the order they were written in
        cuts_src = sorted(cuts_src, key=lambda c: c["year_num"])
    for idx, c0 in enumerate(cuts_src, start=1):
        c = dict(c0)
        c["n"] = idx
        if len(c["sub"]) > SUB_MAX:
            raise SystemExit(f"{ep['episode_id']} cut {c['n']}: subtitle {len(c['sub'])} chars")
        if len(c["sub_ko"]) > 34:
            raise SystemExit(f"{ep['episode_id']} cut {c['n']}: ko subtitle too long")
        pins = []
        for p in c["pins"]:
            ref, label, role = p[0], p[1], p[2]
            side = p[3] if len(p) > 3 else "right"
            res = C.resolve(ref, playlist)
            pins.append({"ref": ref, "coords": res["coords"], "label_en": label,
                         "role": role, "label_side": side})
        if not pins:
            raise SystemExit(f"{ep['episode_id']} cut {c['n']}: no pins")
        units = []
        fill = FILL.get((ep["episode_id"], c["sub"]), [])
        for u in list(c["units"]) + [f for f in fill if f not in c["units"]]:
            asset_id, anchor, offset, h = u
            if asset_id not in C.assets():
                raise SystemExit(f"{ep['episode_id']} cut {c['n']}: unknown asset {asset_id}")
            res = C.resolve(anchor, playlist)
            units.append({"asset_id": asset_id, "anchor_ref": anchor,
                          "coords": res["coords"], "offset": list(offset), "h": h,
                          "era": C.assets()[asset_id]["era"],
                          "category": C.assets()[asset_id]["category"]})
        for fid in c["facts"]:
            if fid not in C.facts(playlist):
                raise SystemExit(f"{ep['episode_id']} cut {c['n']}: unknown fact {fid}")
            fact_pool.append(fid)
        _data_check(playlist, c["datas"])
        if not c["facts"] and c["datas"] is not None and not c["datas"]:
            # a cut with no fact and no data may only carry dates / no numbers at all
            digits = _loose_numbers(c["narr"])
            if digits:
                raise SystemExit(f"{ep['episode_id']} cut {c['n']}: numbers {digits} "
                                 f"without a fact or data ref")
            if not c["note"]:
                raise SystemExit(f"{ep['episode_id']} cut {c['n']}: unreferenced cut needs note_ko")
        window = C.window_for([p["coords"] for p in pins], c["zoom"])
        refs = _refs(c["pins"])
        kinds = _kind_counts(refs)
        routes_used = sorted(set(c["route_ids"]) | {r.split("/")[0] for r in kinds["port"]})
        for rid in routes_used:
            if rid not in C.routes():
                raise SystemExit(f"{ep['episode_id']} cut {c['n']}: unknown route {rid}")
        polities = c["polities"]
        for name in polities:
            if not any(p["name"] == name and p["from_year"] <= c["year_num"] <= p["to_year"]
                       for p in C.polities()):
                raise SystemExit(f"{ep['episode_id']} cut {c['n']}: polity {name!r} "
                                 f"does not cover {c['year_num']}")
        snapshot = c["year_num"] if c["year_num"] in C.snapshot_years() and polities else None
        cuts_out.append({
            "n": c["n"],
            "title": c["title"],
            "title_ko": c["title_ko"],
            "year_label": c["year_label"],
            "year_num": c["year_num"],
            "year_status": c["year_status"],
            "narration_1line": c["narr"],
            "narration_1line_ko": c["narr_ko"],
            "subtitle_1line": c["sub"],
            "subtitle_1line_ko": c["sub_ko"],
            "zoom": c["zoom"],
            "empire_or_route": {
                "kind": c["kind"],
                "id": (kinds["chokepoint"][0] if c["kind"] == "chokepoint" and kinds["chokepoint"]
                       else (routes_used[0] if c["kind"] == "place_chain" and routes_used else None)),
                "places": kinds["place"],
                "territory_keys": polities,
                "label_en": c["label_en"] or "",
                "label_ko": c["label_ko"] or "",
            },
            "pins": pins,
            "units": units,
            "camera_mode": {
                "base": "gibs_bluemarble", "zoom_level": 8 if c["zoom"] == "close" else 6,
                "window": window, "motion": c["motion"], "note_ko": c["note"],
            },
            "geo_refs": {
                "places": kinds["place"],
                "chokepoints": kinds["chokepoint"],
                "hotspots": kinds["hotspot"],
                "ports": kinds["port"],
                "shipping_routes": routes_used,
                "cliopatria": {"year": c["year_num"], "snapshot": snapshot,
                               "polities": polities},
            },
            "fact_refs": c["facts"],
            "data_refs": c["datas"],
            "year_rail": c["year_rail"],
            "seconds": c["seconds"],
        })

    total = round(sum(c["seconds"] for c in cuts_out), 2)
    if not 30 <= total <= 75:
        raise SystemExit(f"{ep['episode_id']}: {total}s outside 30–75s window")
    missing = [c["n"] for c in cuts_out if not c["fact_refs"] and not c["data_refs"]]
    unitless = []
    for c in cuts_out:
        if c["units"]:
            continue
        reason = GAPS.get((ep["episode_id"], c["subtitle_1line"]))
        if not reason:
            raise SystemExit(f"{ep['episode_id']} cut {c['n']}: no unit and no declared gap")
        unitless.append({"n": c["n"], "subtitle_1line": c["subtitle_1line"], "reason_ko": reason})
    extra_src = ep.get("extra_source_ids", [])
    doc = {
        "schema": "flipcut-scenario/1.0",
        "episode_id": ep["episode_id"],
        "order": ep["order"],
        "playlist": playlist,
        "channel": CHANNEL,
        "title_en": ep["title_en"],
        "title_ko": ep["title_ko"],
        "logline_ko": ep["logline_ko"],
        "hook_question_en": ep["hook_question_en"],
        "loop_bridge_en": ep["loop_bridge_en"],
        "era_span": ep["era_span"],
        "duration_target_s": total,
        "audio_bed": ep["audio_bed"],
        "sfx_palette": ep["sfx"],
        "preset": ep["preset"],
        "rail": ep["rail"],
        "fact_episodes": ep["fact_episodes"],
        "metadata": {
            "youtube_title": C.youtube_title(ep["title_en"], ep["hook_question_en"]),
            "hashtags": ep["hashtags"],
            "playlist": playlist,
            "pinned_sources_comment": C.pinned_sources_comment(
                playlist, fact_pool, extra_src,
                extra_lines=ep.get("source_lines", [])),
        },
        "cuts": cuts_out,
        "qc_notes_ko": ep["notes_ko"],
        "unreferenced_cuts": missing,
        "unitless_cuts": unitless,
        "attribution": C.presets()["playlists"][playlist]["attribution"],
    }
    return doc


# ===================================================================== 1. PUNIC
PUNIC = dict(
    episode_id="01_punic_hannibal_alps", order=1, playlist="historical_war",
    title_en="HANNIBAL — 24 DAYS OVER THE ALPS",
    title_ko="한니발 — 알프스 24일, 칸나이 하루",
    logline_ko="BC 264년 두 도시에서 시작해 BC 146년 카르타고 소멸까지. 알프스 횡단, 칸나이의 하루, 자마, 그리고 소금 신화.",
    hook_question_en="How does an army of 50,000 kill 48,000 in one afternoon?",
    loop_bridge_en="The city is gone and the salt is a myth, but Cannae is still the reason "
                   "this road matters. So — how does an army of 50,000 kill 48,000 in one afternoon?",
    era_span={"start_year": -264, "end_year": -146, "label_en": "264 – 146 BC",
              "label_ko": "BC 264~146", "status": "consensus",
              "basis_ko": "포에니 전쟁 세 차례의 시작·종료 연도(팩트 뱅크 pw.span)."},
    audio_bed="his_drum_78", sfx=["his_thud", "his_cannon", "his_metal_clash"],
    preset={"file": "playlist_presets.json", "key": "playlists.historical_war",
            "rail_preset": None, "map_plate": "cold_slate_tactical",
            "grading": "paint_mute(land 46/48/50, sea 26/32/38, sat 0.16)"},
    rail={"start_year": -264, "end_year": -146, "tick_step_years": 20, "label_format": "BC"},
    fact_episodes=["punic_wars"],
    hashtags=["#history", "#punicwars", "#hannibal", "#carthage", "#ancientrome",
              "#cannae", "#documentary", "#map"],
    notes_ko=("2026-11-23에 카르타고 보병·전투 코끼리 편성(unit_carthage_docu)을 만들어 "
              "알프스 횡단·칸나이·자마 컷에 로마 군단과 함께 배치했다(한쪽에만 유닛을 두면 "
              "그 전투의 양측이 아니라 한쪽만 보인다). 연도는 모두 사료 연대이며 BC 표기."),
    cuts=[
        cut(1, "TWO CITIES, ONE SEA", "두 도시, 하나의 바다", "264 BC", -264, "consensus",
            "In 264 BC two cities face each other across the western Mediterranean: Rome and Carthage.",
            "BC 264년, 서지중해를 사이에 두고 두 도시가 마주 봅니다. 로마와 카르타고입니다.",
            "TWO CITIES, ONE SEA — 264 BC", "두 도시, 하나의 바다", "wide",
            [("place:rome", "ROME", "marker", "right"),
             ("place:carthage", "CARTHAGE", "marker", "left")],
            facts=["pw.span"], polities=["Roman Republic", "Carthage"],
            units=[("unit_merchant_ship_docu", "place:carthage", [0.95, -0.15], 0.9)],
            motion="hold", seconds=5.5, label_en="ROME vs CARTHAGE", label_ko="로마 대 카르타고",
            note="서지중해 전체를 한 화면에. 두 도시가 화면 양 끝에 오도록."),
        cut(2, "SICILY, DECIDED AT SEA", "시칠리아, 바다에서 갈리다", "241 BC", -241, "consensus",
            "The first war is fought over Sicily and settled by sea power.",
            "첫 전쟁은 시칠리아를 두고 벌어지고, 바다의 패권으로 갈립니다.",
            "SICILY, DECIDED AT SEA", "시칠리아, 바다에서", (1) and "close",
            [("place:messina", "MESSINA", "marker", "right"),
             ("place:syracuse", "SYRACUSE", "marker", "left")],
            facts=["pw.span"], polities=["Roman Republic", "Carthage"],
            units=[("unit_galley_docu", "place:messina", [0.55, 0.15], 0.95)],
            motion="pan_west", seconds=5.0, label_en="SICILY", label_ko="시칠리아",
            note="시칠리아 해협과 동남 해안. 함선은 해협 위에."),
        cut(3, "24 DAYS OVER THE ALPS", "알프스 24일", "218 BC", -218, "attested",
            "In 218 Hannibal leaves Iberia with 37 elephants and crosses the Alps in 24 days. "
            "He arrives with 20,000 infantry and 6,000 cavalry.",
            "BC 218년, 한니발은 코끼리 37마리와 이베리아를 떠나 24일 만에 알프스를 넘습니다. "
            "도착했을 때 남은 병력은 보병 2만, 기병 6천입니다.",
            "24 DAYS, 37 ELEPHANTS", "알프스 24일, 코끼리 37", "wide",
            [("place:saguntum", "SAGUNTUM", "origin", "right"),
             ("place:montgenevre", "THE ALPS", "arrival", "left")],
            facts=["pw.alps"], polities=["Roman Republic", "Carthage"],
            motion="pan_east", seconds=6.0, kind="place_chain",
            label_en="IBERIA -> THE ALPS", label_ko="이베리아 → 알프스",
            note="지중해 북안 전체. 알프스 고개는 대표점이며 실제 경로는 미확정."),
        cut(4, "CANNAE — 80,000 AGAINST 50,000", "칸나이 — 8만 대 5만", "216 BC", -216, "debated",
            "At Cannae Rome fields 80,000 infantry and 6,000 cavalry. Hannibal has about 50,000, and he surrounds them.",
            "칸나이에서 로마는 보병 8만과 기병 6천을 끌어냅니다. 한니발의 병력은 그 절반쯤이고, "
            "그가 로마군을 둘러쌉니다.",
            "CANNAE — 80,000 AGAINST 50,000", "칸나이 — 8만 대 5만", "close",
            [("place:cannae", "CANNAE", "target", "right")],
            facts=["pw.cannae_forces"], polities=["Roman Republic", "Carthage"],
            units=[("unit_rome_legion_docu", "place:cannae", [-0.75, -0.45], 1.0)],
            motion="push_in", seconds=5.5, label_en="CANNAE", label_ko="칸나이",
            note="아풀리아 해안 평야. 로마군 규모는 사료에 따라 5만~8만6천으로 갈린다."),
        cut(5, "70,000 OR 48,200", "7만인가, 4만8천인가", "216 BC", -216, "debated",
            "Polybius says 70,000 died in that one afternoon. Livy says 48,200. Both are ancient; modern estimates go lower.",
            "폴리비오스는 그 하루에 7만 명이 죽었다고 적고, 리비우스는 4만 8,200이라고 적습니다. "
            "둘 다 고대 사료이고, 현대 연구는 더 낮게 봅니다.",
            "70,000 OR 48,200 — BOTH ANCIENT", "7만인가, 4만8천인가", "close",
            [("place:cannae", "CANNAE", "target", "right")],
            facts=["pw.cannae_losses"], polities=["Roman Republic", "Carthage"],
            motion="hold", seconds=5.5, label_en="CANNAE, 2 AUG 216 BC", label_ko="칸나이, BC 216.8.2",
            note="같은 지점 고정. 숫자 두 개를 나란히 띄우는 컷."),
        cut(6, "ZAMA — HANNIBAL LOSES AT LAST", "자마 — 한니발의 첫 완패", "202 BC", -202, "consensus",
            "Fourteen years later Scipio takes the war to Africa. At Zama Hannibal loses completely for the first time.",
            "14년 뒤 스키피오가 전쟁을 아프리카로 옮깁니다. 자마에서 한니발이 처음으로 완전히 집니다.",
            "ZAMA — THE FIRST DEFEAT", "자마 — 첫 완패", "close",
            [("place:zama", "ZAMA", "target", "right"),
             ("place:carthage", "CARTHAGE", "marker", "left")],
            facts=["pw.zama"], polities=["Roman Republic", "Carthage"],
            units=[("unit_rome_legion_docu", "place:zama", [0.7, -0.4], 1.0)],
            motion="push_in", seconds=5.0, label_en="ZAMA", label_ko="자마",
            note="카르타고 남서 내륙. 자마 위치는 확정되지 않아 ±20km 근사점."),
        cut(7, "201 BC — TERMS, NOT A PEACE", "BC 201 — 강화, 평화는 아니다", "201 BC", -201, "consensus",
            "The next year Carthage gives up its overseas territory, pays an indemnity and limits its navy.",
            "이듬해 카르타고는 해외 영토를 포기하고 배상금을 물고 함대를 제한합니다.",
            "201 BC — TERMS, NOT A PEACE", "BC 201 — 강화 조약", "close",
            [("place:carthage", "CARTHAGE", "target", "right")],
            facts=["pw.zama"], polities=["Roman Republic", "Carthage"],
            units=[("landmark_walled_city_docu", "place:carthage", [0.7, -0.3], 0.95)],
            motion="hold", seconds=4.5, label_en="CARTHAGE", label_ko="카르타고",
            note="도시 하나에 고정. 조약의 조건을 자막으로만."),
        cut(8, "146 BC — 50,000 SOLD", "BC 146 — 5만 명이 팔리다", "146 BC", -146, "attested",
            "The third war ends in 146 after six days of street fighting. Fifty thousand survivors are sold.",
            "3차 전쟁은 엿새의 시가전 끝에 BC 146년에 끝납니다. 살아남은 5만 명이 노예로 팔립니다.",
            "146 BC — SIX DAYS, 50,000 SOLD", "BC 146 — 5만 명이 팔리다", "close",
            [("place:carthage", "CARTHAGE", "target", "right")],
            facts=["pw.carthage_146"], polities=["Roman Republic", "Carthage", "Kingdom of Numidia"],
            units=[("landmark_walled_city_docu", "place:carthage", [-0.7, -0.3], 1.0)],
            motion="push_in", seconds=5.0, label_en="CARTHAGE, 146 BC", label_ko="카르타고, BC 146",
            note="성곽 도시 스프라이트로 항구 도시를 대신한다."),
        cut(9, "THE SALT IS A MYTH", "소금은 후대의 창작", "146 BC", -146, "attested",
            "The story that salt was ploughed into the ruins is a nineteenth-century invention. The destruction is not.",
            "폐허에 소금을 갈았다는 이야기는 19세기에 만들어진 것입니다. 도시가 사라진 것은 사실입니다.",
            "THE SALT STORY IS 19TH CENTURY", "소금 이야기는 19세기 창작", "wide",
            [("place:carthage", "CARTHAGE", "target", "right"),
             ("place:rome", "ROME", "marker", "left")],
            facts=["pw.carthage_146"], polities=["Roman Republic", "Carthage"],
            motion="pull_out", seconds=6.0, label_en="THE WESTERN MEDITERRANEAN", label_ko="서지중해",
            note="루프 착지 컷. 두 도시를 다시 한 화면에 두고 끝난다."),
    ])


# ================================================================== 2. NAPOLEON
NAPOLEON = dict(
    episode_id="02_napoleon_austerlitz_waterloo", order=2, playlist="historical_war",
    title_en="AUSTERLITZ TO WATERLOO — 10 YEARS",
    title_ko="아우스테를리츠에서 워털루까지 — 10년",
    logline_ko="같은 사령관이 10년 사이에 완승과 완패를 모두 만든다. 아우스테를리츠의 산수와 워털루의 산수를 나란히 놓는다.",
    hook_question_en="One commander, two battles, ten years apart. What did he have at Austerlitz that he lost at Waterloo?",
    loop_bridge_en="Fifteen thousand men short in 1805, forty-six thousand short in 1815. "
                   "So what did he have at Austerlitz that he lost at Waterloo?",
    era_span={"start_year": 1805, "end_year": 1815, "label_en": "1805 – 1815",
              "label_ko": "1805~1815", "status": "attested",
              "basis_ko": "아우스테를리츠(1805.12.2)와 워털루(1815.6.18) 사이 10년."},
    audio_bed="his_drum_113", sfx=["his_cannon", "his_fabric", "his_thud"],
    preset={"file": "playlist_presets.json", "key": "playlists.historical_war",
            "rail_preset": None, "map_plate": "cold_slate_tactical",
            "grading": "paint_mute(land 46/48/50, sea 26/32/38, sat 0.16)"},
    rail={"start_year": 1805, "end_year": 1815, "tick_step_years": 2, "label_format": "YYYY"},
    fact_episodes=["napoleonic"],
    hashtags=["#history", "#napoleon", "#austerlitz", "#waterloo", "#napoleonicwars",
              "#documentary", "#map", "#militaryhistory"],
    notes_ko=("근세 유닛 3종(unit_musketeer_line_docu·unit_field_cannon_docu·"
              "unit_man_of_war_docu)만 있으므로 기병·근위대 컷은 만들지 않았다. "
              "마지막 컷의 '15,000 / 46,000'은 팩트 뱅크 병력 범위의 중앙값 차이를 계산한 값이며 "
              "note에 계산 근거를 남겼다."),
    cuts=[
        cut(1, "THREE EMPERORS, ONE MORNING", "세 황제, 한 아침", "2 DEC 1805", 1805, "attested",
            "On 2 December 1805, the first anniversary of his coronation, Napoleon fights the third coalition near Austerlitz.",
            "1805년 12월 2일, 대관식 1주년 날에 나폴레옹이 아우스테를리츠에서 제3차 대불동맹과 싸웁니다.",
            "AUSTERLITZ — 2 DEC 1805", "아우스테를리츠, 1805.12.2", "close",
            [("place:austerlitz", "AUSTERLITZ", "target", "right")],
            facts=["np.austerlitz_date"], polities=["First French Empire", "Habsburg Monarchy",
                                                    "Russian Empire"],
            units=[("unit_musketeer_line_docu", "place:austerlitz", [-0.7, -0.4], 1.0)],
            motion="push_in", seconds=5.0, label_en="MORAVIA", label_ko="모라비아",
            note="모라비아 중부. 전장은 슬라브코프 서쪽 평야."),
        cut(2, "70,000 AGAINST 80,000", "7만 대 8만", "2 DEC 1805", 1805, "debated",
            "France fields 65,000 to 75,000 men. The coalition has 73,000 to 89,000. The smaller army wins.",
            "프랑스군은 6만 5천에서 7만 5천, 연합군은 7만 3천에서 8만 9천. 더 적은 쪽이 이깁니다.",
            "70,000 AGAINST 80,000 — AND HE WINS", "7만 대 8만, 이긴 쪽은 적은 쪽", "close",
            [("place:austerlitz", "AUSTERLITZ", "target", "right")],
            facts=["np.austerlitz_forces"], polities=["First French Empire", "Habsburg Monarchy",
                                                      "Russian Empire"],
            motion="hold", seconds=5.5, label_en="THE ALLIED ARMIES", label_ko="연합군",
            note="같은 지점. 병력 막대 두 개를 좌우로."),
        cut(3, "9,000 LOST, 30,000 LOST", "9천과 3만", "2 DEC 1805", 1805, "debated",
            "France loses about 9,000. The coalition loses 27,000 to 36,000 — a third of its army.",
            "프랑스는 약 9천을 잃고, 연합군은 2만 7천에서 3만 6천을 잃습니다. 연합군의 3분의 1입니다.",
            "9,000 LOST, 30,000 LOST", "9천과 3만", "close",
            [("place:austerlitz", "AUSTERLITZ", "target", "right")],
            facts=["np.austerlitz_losses"], polities=["First French Empire", "Habsburg Monarchy"],
            motion="hold", seconds=5.0, label_en="THE COST", label_ko="손실",
            note="사상자와 전사를 구분해 자막에 적는다."),
        cut(4, "PRESSBURG, THEN 1,000 YEARS END", "프레스부르크, 그리고 천 년의 종말", "26 DEC 1805",
            1805, "consensus",
            "Three weeks later the treaty of Pressburg. The Holy Roman Empire, a thousand years old, "
            "is dissolved the following year.",
            "3주 뒤 프레스부르크 조약이 맺어지고, 천 년을 이어온 신성로마제국이 이듬해 해체됩니다.",
            "PRESSBURG, THEN 1,000 YEARS END", "프레스부르크, 천 년의 종말", "close",
            [("place:austerlitz", "AUSTERLITZ", "marker", "right"),
             ("place:bratislava", "PRESSBURG", "target", "left")],
            facts=["np.austerlitz_result"], polities=["First French Empire", "Habsburg Monarchy"],
            motion="pan_east", seconds=5.0, label_en="MORAVIA -> PRESSBURG", label_ko="모라비아 → 프레스부르크",
            note="조약지로 이동. 제국 해체는 전투 당일이 아니라 이듬해."),
        cut(5, "TEN YEARS LATER", "10년 뒤", "18 JUN 1815", 1815, "attested",
            "Ten years later, at Waterloo, France has 72,000. Wellington has 68,000, and Blücher's 50,000 arrive in the afternoon.",
            "10년 뒤 워털루. 프랑스군은 7만 2천, 웰링턴은 6만 8천이고, 블뤼허의 5만은 오후에 도착합니다.",
            "WATERLOO — 72,000 vs 68,000 + 50,000", "워털루 — 7.2만 대 6.8만+5만", "close",
            [("place:waterloo", "WATERLOO", "target", "right"),
             ("place:brussels", "BRUSSELS", "marker", "left")],
            facts=["np.waterloo_forces"], polities=["Bourbon Kingdom of France", "Kingdom of Prussia",
                                                    "Kingdom of Great Britain"],
            units=[("unit_field_cannon_docu", "place:waterloo", [0.65, -0.35], 0.95)],
            motion="push_in", seconds=6.0, label_en="WATERLOO", label_ko="워털루",
            note="브뤼셀 남쪽 15km. 프로이센군은 전투 중 증원 — 처음부터 12만이 아니다."),
        cut(6, "NEARLY 50,000 IN ONE DAY", "하루에 5만", "18 JUN 1815", 1815, "consensus",
            "By nightfall 26,000 to 27,000 French and 24,000 allied soldiers are dead or wounded.",
            "해가 질 때까지 프랑스군 2만 6천~2만 7천, 연합군 2만 4천이 죽거나 다칩니다.",
            "NEARLY 50,000 IN ONE DAY", "하루에 5만", "close",
            [("place:waterloo", "WATERLOO", "target", "right")],
            facts=["np.waterloo_losses"], polities=["Bourbon Kingdom of France", "Kingdom of Prussia",
                                                    "Kingdom of Great Britain"],
            motion="hold", seconds=5.0, label_en="THE COST", label_ko="손실",
            note="프랑스 손실은 기관별 2만6천~4만. 범위로 말한다."),
        cut(7, "23 YEARS OF WAR END HERE", "23년 전쟁이 여기서 끝나다", "18 JUN 1815", 1815, "consensus",
            "18 June 1815 ends the Hundred Days and twenty-three years of war. He does not come back.",
            "1815년 6월 18일, 백일천하와 23년 전쟁이 함께 끝납니다. 그는 다시 돌아오지 못합니다.",
            "23 YEARS OF WAR END HERE", "23년 전쟁의 끝", "wide",
            [("place:waterloo", "WATERLOO", "target", "right"),
             ("place:brussels", "BRUSSELS", "marker", "right"),
             ("place:paris", "PARIS", "marker", "left")],
            facts=["np.waterloo_result"], polities=["Bourbon Kingdom of France", "Kingdom of Prussia",
                                                    "Kingdom of Great Britain"],
            motion="pan_west", seconds=5.5, label_en="BRUSSELS -> PARIS", label_ko="브뤼셀 → 파리",
            note="전장에서 수도로. 카메라는 서진."),
        cut(8, "OUTNUMBERED BY 15,000, THEN 46,000", "1만5천, 그다음 4만6천", "1805 / 1815", 1815,
            "reconstructed",
            "At Austerlitz the gap was about 15,000 men. At Waterloo it was about 46,000. "
            "Same commander, same corps system.",
            "아우스테를리츠의 격차는 약 1만 5천, 워털루는 약 4만 6천이었습니다. 같은 사령관, 같은 군단 체제입니다.",
            "OUTNUMBERED BY 15,000, THEN 46,000", "1만5천, 그다음 4만6천", "wide",
            [("place:austerlitz", "AUSTERLITZ", "marker", "right"),
             ("place:waterloo", "WATERLOO", "target", "left")],
            facts=["np.austerlitz_forces", "np.waterloo_forces"],
            polities=["Bourbon Kingdom of France", "Kingdom of Great Britain"],
            motion="hold", seconds=6.0, label_en="1805 vs 1815", label_ko="1805 대 1815",
            note="계산값: 연합 85,000−프랑스 70,000=15,000 / 연합 118,000−프랑스 72,000=46,000 "
                 "(뱅크 범위의 중앙값). 단일 연도 컷이 아니므로 year_label은 범위."),
    ])


# ====================================================================== 3. WW1
WW1 = dict(
    episode_id="03_ww1_western_front_gallipoli", order=3, playlist="historical_war",
    title_en="VERDUN, THE SOMME, GALLIPOLI — THREE WAYS TO COUNT",
    title_ko="베르됭·솜·갈리폴리 — 세 가지로 세는 법",
    logline_ko="열 달에 70만, 하루에 5만 7천, 8개월에 50만. 세 전장이 같은 참사를 다르게 셉니다.",
    hook_question_en="700,000 at Verdun, 57,470 in a single day on the Somme. Why keep attacking?",
    loop_bridge_en="Gallipoli counted the sick, Verdun counted the dead, the Somme counted one day — "
                   "and still they attacked. So why keep attacking?",
    era_span={"start_year": 1915, "end_year": 1918, "label_en": "1915 – 1918",
              "label_ko": "1915~1918", "status": "attested",
              "basis_ko": "갈리폴리(1915.4.25)~정전(1918.11.11). 베르됭·솜은 1916."},
    audio_bed="his_drum_113", sfx=["his_cannon", "his_fabric", "his_thud"],
    preset={"file": "playlist_presets.json", "key": "playlists.historical_war",
            "rail_preset": "ww1", "map_plate": "cold_slate_tactical",
            "grading": "paint_mute(land 46/48/50, sea 26/32/38, sat 0.16)"},
    rail={"start_year": 1915, "end_year": 1918, "tick_step_years": 1, "label_format": "YYYY"},
    fact_episodes=["ww1"],
    hashtags=["#history", "#ww1", "#verdun", "#somme", "#gallipoli", "#westernfront",
              "#documentary", "#map"],
    notes_ko=("1차대전용 참호 보병은 있지만 1914~18년 야포·쌍엽기 스프라이트가 없다. 그래서 포병·"
              "항공 컷은 만들지 않았다. 유틀란트 해전은 좌표 근거가 약해 제외하고 정전 컷으로 닫는다."),
    cuts=[
        cut(1, "VERDUN — 300 DAYS", "베르됭 — 300일", "21 FEB 1916", 1916, "attested",
            "21 February 1916, 7:15 in the morning. The bombardment at Verdun begins and does not stop for ten months.",
            "1916년 2월 21일 아침 7시 15분, 베르됭에 포격이 시작되고 열 달 동안 멈추지 않습니다.",
            "VERDUN — 300 DAYS, 700,000", "베르됭 — 300일, 70만", "close",
            [("place:verdun", "VERDUN", "target", "right")],
            facts=["w1.verdun_span"], polities=["German Empire", "French Third Republic"],
            units=[("unit_ww1_infantry_docu", "place:verdun", [-0.65, -0.4], 1.0)],
            motion="push_in", seconds=5.5, label_en="VERDUN", label_ko="베르됭",
            note="뫼즈강 동쪽 요새 지대. 도시 중심 근사점."),
        cut(2, "700,000 HURT — 306,000 GONE", "70만 사상, 30.6만 사망·실종", "1916", 1916, "consensus",
            "700,000 men are killed or wounded. Of those, 306,000 are dead or missing.",
            "70만 명이 죽거나 다쳤습니다. 그중 사망과 실종이 30만 6천 명입니다.",
            "700,000 HURT — 306,000 GONE", "70만 사상, 30.6만 사망", "close",
            [("place:verdun", "VERDUN", "target", "right")],
            facts=["w1.verdun_losses"], polities=["German Empire", "French Third Republic"],
            motion="hold", seconds=5.0, label_en="CASUALTIES vs DEAD", label_ko="사상자 대 사망자",
            note="'70만 사망'으로 읽히지 않게 사상자·사망자를 분리 표기."),
        cut(3, "141 DAYS ON THE SOMME", "솜의 141일", "1 JUL 1916", 1916, "attested",
            "Four months after Verdun begins, the Somme offensive opens. For 141 days both sides lose "
            "more than a million men, and the line moves ten kilometres.",
            "베르됭이 시작된 지 네 달 뒤, 솜 공세가 열립니다. 141일 동안 양측 사상자는 100만을 넘고, 전선은 10킬로미터 움직입니다.",
            "141 DAYS, 1,000,000, 10 KM", "141일, 100만, 10km", "wide",
            [("place:thiepval_somme", "THE SOMME", "target", "right"),
             ("place:verdun", "VERDUN", "marker", "left")],
            facts=["w1.somme_span"], polities=["German Empire", "French Third Republic",
                                               "Kingdom of Great Britain"],
            units=[("unit_ww1_infantry_docu", "place:thiepval_somme", [0.6, -0.4], 0.95)],
            motion="pan_east", seconds=5.5, label_en="SOMME", label_ko="솜",
            note="베르됭에서 동쪽 솜까지. 진격선은 10km 이내."),
        cut(4, "57,470 IN ONE DAY", "하루 5만7천", "1 JUL 1916", 1916, "attested",
            "On that first day Britain loses 57,470 men, 19,240 of them killed.",
            "그 첫날 영국군은 5만 7,470명을 잃고, 그중 1만 9,240명이 전사합니다.",
            "57,470 IN ONE DAY", "하루 5만7천", "close",
            [("place:thiepval_somme", "1 JULY 1916", "target", "right")],
            facts=["w1.somme_day1"], polities=["German Empire", "Kingdom of Great Britain"],
            motion="hold", seconds=5.0, label_en="THE FIRST DAY", label_ko="첫날",
            note="영국군 수치. 같은 날 프랑스군 1,590명 사상도 있었다."),
        cut(5, "GALLIPOLI — 260 DAYS", "갈리폴리 — 260일", "25 APR 1915", 1915, "attested",
            "Ten months before Verdun, on 25 April 1915, the Allies land on the Gallipoli peninsula. "
            "The withdrawal ends on 9 January.",
            "베르됭보다 열 달 앞선 1915년 4월 25일, 연합군이 갈리폴리 반도에 내립니다. 철수는 이듬해 1월 9일에 끝납니다.",
            "GALLIPOLI — 260 DAYS", "갈리폴리 — 260일", "wide",
            [("place:gallipoli", "GALLIPOLI", "target", "right"),
             ("place:canakkale", "THE NARROWS", "marker", "left"),
             ("place:istanbul", "ISTANBUL", "marker", "left")],
            facts=["w1.gallipoli_span"], polities=["Ottoman Empire", "Kingdom of Great Britain",
                                                   "French Third Republic"],
            units=[("unit_ww1_infantry_docu", "place:gallipoli", [0.75, -0.3], 0.95)],
            motion="pan_east", seconds=5.5, label_en="THE DARDANELLES", label_ko="다르다넬스",
            note="반도 남단 상륙지에서 해협, 이스탄불까지 한 화면. 1915년 갈리폴리 상륙은 함정 보트와 "
                 "트롤어선으로 했으므로 2차대전 히긴스 보트(unit_landing_craft_docu)는 쓰지 않았다 — "
                 "시대가 다른 배를 얹으면 연출이 거짓이 된다."),
        cut(6, "115,000 AGAINST 186,000", "11.5만 대 18.6만", "1915", 1915, "attested",
            "The Allies lose 115,000; the Ottomans 186,000. 260 days, and the strait is never opened.",
            "연합군은 11만 5천, 오스만군은 18만 6천의 사상자를 냅니다. 260일 동안 해협은 열리지 않습니다.",
            "115,000 AGAINST 186,000", "11.5만 대 18.6만", "close",
            [("place:gallipoli", "GALLIPOLI", "target", "right")],
            facts=["w1.gallipoli_losses", "w1.gallipoli_span"],
            polities=["Ottoman Empire", "Kingdom of Great Britain"],
            motion="hold", seconds=5.0, label_en="CASUALTIES", label_ko="사상자",
            note="오스만 사망자는 66,000~86,700으로 추정이 갈린다."),
        cut(7, "68% SICK, NOT SHOT", "68%는 질병", "1915", 1915, "attested",
            "Sixty-eight per cent of British casualties at Gallipoli are sick, not wounded.",
            "갈리폴리에서 영국군 사상자의 68%는 총탄이 아니라 질병이었습니다.",
            "68% SICK, NOT SHOT", "68%는 질병", "close",
            [("place:gallipoli", "GALLIPOLI", "target", "right")],
            facts=["w1.gallipoli_illness"], polities=["Ottoman Empire", "Kingdom of Great Britain"],
            motion="hold", seconds=4.5, label_en="SICKNESS", label_ko="질병",
            note="질병 집계는 전투 사상자와 합산하지 않는다."),
        cut(8, "THREE BATTLES, THREE COUNTS", "세 전장, 세 가지 셈", "11 NOV 1918", 1918, "attested",
            "Verdun counted the dead, the Somme counted one day, Gallipoli counted the sick. "
            "The war ends on 11 November 1918.",
            "베르됭은 사망자를, 솜은 하루를, 갈리폴리는 질병을 셉니다. 전쟁은 1918년 11월 11일에 끝납니다.",
            "THREE BATTLES, THREE COUNTS", "세 전장, 세 가지 셈", "wide",
            [("place:compiegne", "COMPIEGNE", "target", "right"),
             ("place:verdun", "VERDUN", "marker", "left"),
             ("place:ypres", "YPRES", "marker", "left")],
            facts=["w1.verdun_losses", "w1.gallipoli_illness"],
            polities=["German Empire", "French Third Republic", "Kingdom of Great Britain"],
            motion="pan_west", seconds=6.5, label_en="THE ARMISTICE", label_ko="정전",
            note="루프 착지 컷. 정전 서명지로 서진하며 세 셈을 다시 보여준다."),
    ])


# ================================================================ 4. WW2 EUROPE
WW2_EU = dict(
    episode_id="04_ww2_stalingrad_normandy", order=4, playlist="historical_war",
    title_en="STALINGRAD TO NORMANDY — TWO SUMS",
    title_ko="스탈린그라드에서 노르망디까지 — 두 개의 셈",
    logline_ko="한 도시에 50만, 하루에 15만 6천. 동부전선의 포위와 서부전선의 상륙, 두 숫자가 전쟁의 방향을 바꾼다.",
    hook_question_en="Half a million men for one city. Then 156,000 on five beaches. Which number turned the war?",
    loop_bridge_en="Stalingrad took half a million. Normandy put 156,000 ashore in a single day. "
                   "So which number turned the war?",
    era_span={"start_year": 1942, "end_year": 1945, "label_en": "1942 – 1945",
              "label_ko": "1942~1945", "status": "attested",
              "basis_ko": "스탈린그라드(1942.8.23)~독일 항복(1945.5)."},
    audio_bed="his_drum_113", sfx=["his_cannon", "his_alarm", "his_radio_click"],
    preset={"file": "playlist_presets.json", "key": "playlists.historical_war",
            "rail_preset": "ww2", "map_plate": "cold_slate_tactical",
            "grading": "paint_mute(land 46/48/50, sea 26/32/38, sat 0.16)"},
    rail={"start_year": 1942, "end_year": 1945, "tick_step_years": 1, "label_format": "YYYY"},
    fact_episodes=["ww2"],
    hashtags=["#history", "#ww2", "#stalingrad", "#normandy", "#dday", "#easternfront",
              "#documentary", "#map"],
    notes_ko=("2026-11-23에 2차대전 보병(unit_ww2_infantry_docu)과 1944년 상륙정(unit_landing_craft_docu)을 "
              "만들어 포로 행렬과 D-Day 컷을 채웠다 — 이전에는 현대 LCAC 실루엣으로 대신해 시대가 틀렸다. "
              "보병 스프라이트는 야전 회색 외투라 독일군으로 읽히므로 노르망디 연합군 쪽에는 쓰지 않고, "
              "스탈린그라드 항복·포로 컷에만 배치했다. 1945년 베를린 컷은 숫자 없이 연대만 쓰고 "
              "fact_refs를 비웠다(unreferenced_cuts 참조)."),
    cuts=[
        cut(1, "FIVE MONTHS FOR ONE NAME", "한 이름에 다섯 달", "23 AUG 1942", 1942, "consensus",
            "23 August 1942: the German Sixth Army reaches the Volga at Stalingrad. The fighting lasts five months.",
            "1942년 8월 23일, 독일 6군이 스탈린그라드에서 볼가강에 닿습니다. 전투는 다섯 달 이어집니다.",
            "STALINGRAD — FIVE MONTHS", "스탈린그라드 — 다섯 달", "close",
            [("place:stalingrad", "STALINGRAD", "target", "right")],
            facts=["w2.stalingrad_span"], polities=["Nazi Germany", "Union of Soviet Socialist Republics"],
            units=[("unit_ww2_tank_docu", "place:stalingrad", [-0.7, -0.4], 0.95)],
            motion="push_in", seconds=5.5, label_en="THE VOLGA", label_ko="볼가강",
            note="볼가 서안 도시. 강을 등진 방어."),
        cut(2, "500,000 GERMAN LOSSES", "독일 50만 손실", "1942–43", 1943, "consensus",
            "Germany loses 500,000 men there — dead, missing and captured together.",
            "독일군은 그곳에서 50만을 잃습니다. 사망·실종·포로를 모두 합한 수입니다.",
            "500,000 GERMAN LOSSES", "독일 50만 손실", "close",
            [("place:stalingrad", "STALINGRAD", "target", "right")],
            facts=["w2.stalingrad_losses"], polities=["Nazi Germany", "Union of Soviet Socialist Republics"],
            motion="hold", seconds=5.0, label_en="LOSSES", label_ko="손실",
            note="'50만 전사'가 아니다. 손실 전체 집계."),
        cut(3, "91,000 TAKEN PRISONER", "포로 9만 1천", "2 FEB 1943", 1943, "consensus",
            "Ninety-one thousand surrender, including twenty-two generals. The end comes on 2 February 1943.",
            "9만 1천 명이 항복하고, 그 안에 장성 22명이 있습니다. 끝은 1943년 2월 2일입니다.",
            "91,000 TAKEN PRISONER", "포로 9만 1천", "close",
            [("place:stalingrad", "STALINGRAD", "target", "right")],
            facts=["w2.stalingrad_losses"], polities=["Nazi Germany", "Union of Soviet Socialist Republics"],
            motion="hold", seconds=4.5, label_en="THE POCKET", label_ko="포위",
            note="포로 수와 손실 총계를 섞지 않는다."),
        cut(4, "D-DAY — 156,000 ON FIVE BEACHES", "D-Day — 다섯 해변에 15만6천", "6 JUN 1944", 1944,
            "attested",
            "6 June 1944. 156,000 men land on five beaches in Normandy, carried by 5,000 to 6,939 ships "
            "and 11,000 aircraft.",
            "1944년 6월 6일, 15만 6천 명이 노르망디 다섯 해변에 올랐습니다. 배 5,000~6,939척, 항공기 1만 1천 기.",
            "D-DAY — 156,000 ON FIVE BEACHES", "D-Day — 15만6천, 다섯 해변", "close",
            [("place:omaha_beach", "OMAHA", "target", "right"),
             ("place:caen", "CAEN", "marker", "left")],
            facts=["w2.normandy_forces"], polities=["Nazi Germany", "United States of America",
                                                    "Kingdom of Great Britain"],
            motion="push_in", seconds=6.0, label_en="NORMANDY", label_ko="노르망디",
            note="오마하 해변과 캉. 1944년 상륙정(히긴스 보트, unit_landing_craft_docu)을 해변에 얹었다."),
        cut(5, "10,000 CASUALTIES, NOT DEATHS", "1만은 사상자, 사망자가 아니다", "6 JUN 1944", 1944,
            "attested",
            "Allied casualties on the first day are about 10,000. American dead are 1,465 — "
            "the 6,603 are casualties, not deaths.",
            "첫날 연합군 사상자는 약 1만 명입니다. 미군 전사는 1,465명이고, 6,603은 사상자입니다.",
            "10,000 CASUALTIES, NOT DEATHS", "1만은 사상자", "close",
            [("place:omaha_beach", "OMAHA", "target", "right")],
            facts=["w2.normandy_losses"], polities=["Nazi Germany", "United States of America",
                                                    "Kingdom of Great Britain"],
            motion="hold", seconds=5.5, label_en="THE FIRST DAY", label_ko="첫날",
            note="사상자와 전사를 혼동하지 않게 두 수치를 함께."),
        cut(6, "1945 — BERLIN", "1945 — 베를린", "MAY 1945", 1945, "attested",
            "By May 1945 the same armies meet in Berlin, and the war in Europe is over.",
            "1945년 5월, 같은 군대들이 베를린에서 만나고 유럽의 전쟁이 끝납니다.",
            "MAY 1945 — BERLIN", "1945년 5월, 베를린", "close",
            [("place:berlin", "BERLIN", "target", "right")],
            facts=[], polities=["Union of Soviet Socialist Republics", "United States of America",
                                "Kingdom of Great Britain"],
            motion="hold", seconds=4.5, label_en="THE END IN EUROPE", label_ko="유럽 전쟁의 끝",
            note="숫자 없는 연대 컷. 팩트 뱅크에 베를린 수치가 없어 fact_refs를 비웠다(연도만)."),
        cut(7, "TWO FRONTS, TWO SUMS", "두 전선, 두 개의 셈", "1942 / 1944", 1944, "consensus",
            "One front was broken by encirclement, the other opened by landing craft. "
            "Half a million lost, and 156,000 landed in a day.",
            "한 전선은 포위로 무너졌고, 다른 전선은 상륙정으로 열렸습니다. 50만을 잃고, 하루에 15만 6천이 올랐습니다.",
            "TWO FRONTS, TWO SUMS", "두 전선, 두 개의 셈", "wide",
            [("place:stalingrad", "STALINGRAD", "marker", "right"),
             ("place:omaha_beach", "NORMANDY", "target", "left")],
            facts=["w2.stalingrad_losses", "w2.normandy_forces"],
            polities=["Nazi Germany", "Union of Soviet Socialist Republics", "United States of America"],
            motion="pan_west", seconds=6.5, label_en="EAST -> WEST", label_ko="동부 → 서부",
            note="루프 착지 컷. 유럽 전체 폭(45° 경도)을 한 화면에."),
    ])


# ================================================================ 5. WW2 PACIFIC
WW2_PAC = dict(
    episode_id="05_ww2_pacific_midway", order=5, playlist="historical_war",
    title_en="MIDWAY — FIVE MINUTES, FOUR CARRIERS",
    title_ko="미드웨이 — 5분, 항모 4척",
    logline_ko="진주만에서 미드웨이까지 6개월, 그리고 섬을 하나씩 넘는 3년. 태평양 전쟁의 방향이 바뀐 오 분.",
    hook_question_en="Five minutes over one atoll. How can five minutes decide a war?",
    loop_bridge_en="Four carriers in five minutes, then three years of island landings to Tokyo Bay. "
                   "So how can five minutes decide a war?",
    era_span={"start_year": 1941, "end_year": 1945, "label_en": "1941 – 1945",
              "label_ko": "1941~1945", "status": "attested",
              "basis_ko": "진주만(1941.12.7)~항복 문서 조인(1945.9.2)."},
    audio_bed="his_drum_113", sfx=["his_alarm", "his_cannon", "his_radio_click"],
    preset={"file": "playlist_presets.json", "key": "playlists.historical_war",
            "rail_preset": "ww2", "map_plate": "cold_slate_tactical",
            "grading": "paint_mute(land 46/48/50, sea 26/32/38, sat 0.16)"},
    rail={"start_year": 1941, "end_year": 1945, "tick_step_years": 1, "label_format": "YYYY"},
    fact_episodes=["ww2"],
    hashtags=["#history", "#ww2", "#midway", "#pacificwar", "#pearlharbor",
              "#documentary", "#map", "#navalhistory"],
    notes_ko=("2026-11-23에 1942년형 항모(unit_ww2_carrier_docu, 직선 비행갑판·프로펠러 함재기)를 만들어 "
              "미드웨이 컷에 배치했다 — 이전에는 현대 원자력 항모를 쓸 수 없어 전함으로 대신했다. "
              "진주만·레이테·도쿄만 컷은 전함 스프라이트를 그대로 둔다(진주만의 표적과 미주리함이 전함이다). "
              "진주만·과달카날·레이테·도쿄만 컷은 수치 없이 연대만 쓰고 fact_refs를 비웠다."),
    cuts=[
        cut(1, "PEARL HARBOR, DEC 1941", "진주만, 1941년 12월", "7 DEC 1941", 1941, "attested",
            "7 December 1941. The same carriers that will fight at Midway open the war at Pearl Harbor.",
            "1941년 12월 7일. 미드웨이에서 싸울 바로 그 항모들이 진주만에서 전쟁을 엽니다.",
            "PEARL HARBOR, DEC 1941", "진주만, 1941년 12월", "close",
            [("place:pearl_harbor", "PEARL HARBOR", "target", "right")],
            facts=[], polities=["Empire of Japan", "United States of America"],
            units=[("unit_battleship_ww2_docu", "place:pearl_harbor", [0.75, -0.25], 0.95)],
            motion="hold", seconds=5.0, label_en="OAHU", label_ko="오아후",
            note="숫자 없는 개전 컷. 팩트 뱅크에 진주만 수치가 없다."),
        cut(2, "MIDWAY — FOUR CARRIERS SENT", "미드웨이 — 항모 4척", "4 JUN 1942", 1942, "attested",
            "June 1942. Japan sends four fleet carriers to take Midway; the US Navy is waiting, "
            "because its codebreakers named the target.",
            "1942년 6월, 일본은 항모 4척을 미드웨이에 보냅니다. 미 해군은 암호 해독으로 목표를 알고 기다립니다.",
            "MIDWAY — FOUR CARRIERS SENT", "미드웨이 — 항모 4척", "wide",
            [("place:midway", "MIDWAY", "target", "right")],
            facts=["w2.midway"], polities=["Empire of Japan", "United States of America"],
            motion="pan_west", seconds=5.5, label_en="HAWAIIAN CHAIN", label_ko="하와이 열도",
            note="환초와 오아후를 한 화면에. 태평양 한가운데."),
        cut(3, "THREE CARRIERS IN FIVE MINUTES", "5분에 항모 3척", "4 JUN 1942", 1942, "attested",
            "At about ten in the morning, three Japanese carriers burn within five minutes. "
            "The fourth follows in the afternoon.",
            "오전 열 시 무렵, 일본 항모 3척이 5분 사이에 불탑니다. 네 번째는 오후에 이어집니다.",
            "THREE CARRIERS IN FIVE MINUTES", "5분에 항모 3척", "close",
            [("place:midway", "MIDWAY", "target", "right")],
            facts=["w2.midway"], polities=["Empire of Japan", "United States of America"],
            units=[("unit_ww2_bomber_docu", "place:midway", [0.7, 0.25], 0.9)],
            motion="push_in", seconds=5.0, label_en="0945", label_ko="오전 9시 45분경",
            note="급강하 폭격기 편대를 환초 위에."),
        cut(4, "4 LOST vs 1 LOST", "4척 대 1척", "4–7 JUN 1942", 1942, "attested",
            "Japan loses four carriers. The US loses Yorktown — one carrier. The balance of the Pacific changes.",
            "일본은 항모 4척을 잃습니다. 미군은 요크타운 1척을 잃습니다. 태평양의 균형이 바뀝니다.",
            "4 CARRIERS LOST vs 1", "4척 대 1척", "close",
            [("place:midway", "MIDWAY", "target", "right")],
            facts=["w2.midway"], polities=["Empire of Japan", "United States of America"],
            motion="hold", seconds=5.0, label_en="4 vs 1", label_ko="4 대 1",
            note="요크타운은 6월 7일 침몰."),
        cut(5, "256 vs 144 AIRCRAFT", "항공기 256 대 144", "1942", 1942, "attested",
            "Japan loses 256 aircraft and more than 3,000 men. The US loses 144 aircraft and about 300.",
            "일본은 항공기 256기와 3천 명 이상을 잃습니다. 미군은 144기와 약 300명을 잃습니다.",
            "256 vs 144 AIRCRAFT", "항공기 256 대 144", "close",
            [("place:midway", "MIDWAY", "target", "right")],
            facts=["w2.midway_cost"], polities=["Empire of Japan", "United States of America"],
            motion="hold", seconds=5.0, label_en="AIRCRAFT LOST", label_ko="항공기 손실",
            note="인명 손실은 집계 기관마다 조금씩 다르다."),
        cut(6, "ISLAND BY ISLAND, NORTH", "섬을 하나씩, 북으로", "AUG 1942", 1942, "consensus",
            "The next landings are in the Solomons. Island by island, the war moves north.",
            "다음 상륙은 솔로몬 제도입니다. 섬을 하나씩 넘으며 전쟁이 북쪽으로 올라갑니다.",
            "ISLAND BY ISLAND, NORTH", "섬을 하나씩, 북으로", "wide",
            [("place:guadalcanal", "GUADALCANAL", "target", "right"),
             ("place:saipan", "THE MARIANAS", "marker", "left")],
            facts=["w2.midway"], polities=["Empire of Japan", "United States of America"],
            motion="pan_west", seconds=5.0, label_en="THE SOLOMONS", label_ko="솔로몬 제도",
            note="과달카날 1942년 8월 — 연대만 뱅크 밖. 미드웨이 사실을 앵커로 씀."),
        cut(7, "LEYTE — THE LAST FLEET", "레이테 — 마지막 함대", "OCT 1944", 1944, "consensus",
            "October 1944: the Japanese fleet comes out in force for the last time at Leyte Gulf.",
            "1944년 10월, 일본 연합함대가 레이테만에서 마지막으로 나옵니다.",
            "LEYTE — THE LAST FLEET", "레이테 — 마지막 함대", "wide",
            [("place:leyte", "LEYTE", "target", "right"),
             ("place:saipan", "SAIPAN", "marker", "left")],
            facts=[], polities=["Empire of Japan", "United States of America"],
            units=[("unit_battleship_ww2_docu", "place:leyte", [0.7, -0.3], 0.95)],
            motion="pan_west", seconds=5.0, label_en="THE PHILIPPINES", label_ko="필리핀",
            note="숫자 없는 연대 컷. 세계 최대 해전이라는 규모 서술은 뱅크 밖이라 쓰지 않았다."),
        cut(8, "TOKYO BAY, 2 SEPTEMBER 1945", "도쿄만, 1945년 9월 2일", "2 SEP 1945", 1945, "attested",
            "2 September 1945, Tokyo Bay: Japan signs the instrument of surrender on the deck of USS Missouri.",
            "1945년 9월 2일 도쿄만. 일본이 미주리함 갑판에서 항복 문서에 조인합니다.",
            "TOKYO BAY — 2 SEP 1945", "도쿄만, 1945.9.2", "wide",
            [("place:tokyo", "TOKYO", "target", "right"),
             ("place:okinawa", "OKINAWA", "marker", "left")],
            facts=[], polities=["Empire of Japan", "United States of America"],
            units=[("unit_battleship_ww2_docu", "place:tokyo", [0.7, -0.25], 0.95)],
            motion="push_in", seconds=6.0, label_en="TOKYO BAY", label_ko="도쿄만",
            note="루프 착지 컷. 미주리함 갑판 조인 — 연대만."),
    ])


# ================================================================= 6. KOREA
KOREA = dict(
    episode_id="06_korean_war_incheon", order=6, playlist="historical_war",
    title_en="NAKDONG PERIMETER TO INCHEON — 13 DAYS",
    title_ko="낙동강에서 인천까지 — 13일",
    logline_ko="160km 방어진지가 버티는 동안 110km 뒤에서 상륙이 준비된다. 3년 전쟁의 두 전환점.",
    hook_question_en="A 160-kilometre line held for a month. Then 75,000 men landed behind it. Which one stopped the North?",
    loop_bridge_en="The line held, the landing broke it, and the armistice still stands on the same ground. "
                   "So which one stopped the North?",
    era_span={"start_year": 1950, "end_year": 1953, "label_en": "1950 – 1953",
              "label_ko": "1950~1953", "status": "attested",
              "basis_ko": "개전 1950.6.25~정전협정 1953.7.27."},
    audio_bed="his_ticks_8", sfx=["his_cannon", "his_radio_click", "his_alarm"],
    preset={"file": "playlist_presets.json", "key": "playlists.historical_war",
            "rail_preset": "cold_war", "map_plate": "cold_slate_tactical",
            "grading": "paint_mute(land 46/48/50, sea 26/32/38, sat 0.16)"},
    rail={"start_year": 1950, "end_year": 1953, "tick_step_years": 1, "label_format": "YYYY"},
    fact_episodes=["korean_war"],
    hashtags=["#koreanwar", "#history", "#incheon", "#nakdong", "#korea",
              "#documentary", "#map", "#militaryhistory"],
    notes_ko=("한국전쟁용 보병 스프라이트가 없어 현대 보병(unit_infantry_docu)을 썼다 — 1950년 장비와 "
              "정확히 맞지는 않는다. 인천 상륙 컷에는 2차대전형 히긴스 보트(unit_landing_craft_docu)를 "
              "얹었다 — LCVP는 1950년 인천에서도 실제로 쓰인 선형이라 시대 차이가 없다. "
              "전차는 2차대전 중형전차로 대체. 함포 지원은 2차대전 전함 스프라이트. "
              "인천~서울 13일은 9.15→9.28 실측."),
    cuts=[
        cut(1, "25 JUNE 1950 — THE LINE BREAKS", "1950년 6월 25일 — 선이 깨지다", "25 JUN 1950", 1950,
            "attested",
            "25 June 1950. The war begins across the 38th parallel, and Seoul falls in three days.",
            "1950년 6월 25일, 38선에서 전쟁이 시작되고 사흘 만에 서울이 함락됩니다.",
            "25 JUNE 1950 — THE LINE BREAKS", "1950.6.25 — 38선", "close",
            [("place:parallel_38", "38TH PARALLEL", "target", "right"),
             ("place:seoul", "SEOUL", "marker", "left")],
            facts=["kw.span"], polities=["Democratic People's Republic of Korea", "Republic of Korea"],
            units=[("unit_infantry_docu", "place:parallel_38", [0.6, -0.35], 0.95)],
            motion="push_in", seconds=5.5, label_en="THE 38TH PARALLEL", label_ko="38선",
            note="개전선과 수도. 서울 함락은 6월 28일."),
        cut(2, "160 KM BY 80 KM, AROUND BUSAN", "부산을 감싼 160×80km", "4 AUG 1950", 1950, "attested",
            "4 August. The UN command holds a perimeter 160 kilometres north to south and 80 across, around Busan.",
            "8월 4일. 유엔군은 부산을 중심으로 남북 160킬로미터, 동서 80킬로미터의 방어진지를 만듭니다.",
            "160 KM BY 80 KM, AROUND BUSAN", "부산을 감싼 160×80km", "close",
            [("place:busan", "BUSAN", "target", "right"),
             ("place:nakdong", "THE NAKDONG", "marker", "left")],
            facts=["kw.pusan"], polities=["Republic of Korea", "United States of America",
                                          "Democratic People's Republic of Korea"],
            units=[("unit_infantry_docu", "place:nakdong", [-0.55, -0.45], 1.0)],
            motion="pan_east", seconds=5.5, label_en="THE PUSAN PERIMETER", label_ko="부산 교두보",
            note="낙동강에서 부산까지. 방어진지는 강을 등진 형태."),
        cut(3, "180,000 INSIDE THE PERIMETER", "방어진지 안 18만", "1 SEP 1950", 1950, "attested",
            "By 1 September the UN force inside the perimeter is 180,000, 92,000 of them South Korean.",
            "9월 1일, 방어진지 안의 유엔군은 18만 명이고 그중 9만 2천이 한국군입니다.",
            "180,000 INSIDE THE PERIMETER", "방어진지 안 18만", "close",
            [("place:busan", "BUSAN", "target", "right")],
            facts=["kw.pusan"], polities=["Republic of Korea", "United States of America"],
            motion="hold", seconds=5.0, label_en="UN COMMAND", label_ko="유엔군",
            note="병력 구성비를 자막으로. '최후의 방어선'은 수사."),
        cut(4, "INCHEON — 75,000, 261 SHIPS", "인천 — 7.5만, 261척", "15 SEP 1950", 1950, "attested",
            "15 September: 75,000 men land at Incheon from 261 ships.",
            "9월 15일, 7만 5천 명이 261척의 배에서 인천에 내립니다.",
            "INCHEON — 75,000, 261 SHIPS", "인천 — 7.5만, 261척", "close",
            [("place:incheon", "INCHEON", "target", "right"),
             ("place:seoul", "SEOUL", "marker", "right")],
            facts=["kw.inchon"], polities=["Republic of Korea", "United States of America"],
            units=[("unit_infantry_docu", "place:incheon", [0.7, -0.25], 0.95)],
            motion="push_in", seconds=5.5, label_en="OPERATION CHROMITE", label_ko="크로마이트 작전",
            note="함정 수는 261척(국방부)과 약 230척(NHHC)으로 갈린다."),
        cut(5, "13 DAYS: INCHEON TO SEOUL", "13일: 인천에서 서울", "15–28 SEP 1950", 1950, "attested",
            "Gimpo airfield on 19 September, Seoul on the 28th. Thirteen days after the landing.",
            "9월 19일 김포비행장, 28일 서울. 상륙 13일 만입니다.",
            "13 DAYS: INCHEON TO SEOUL", "13일: 인천에서 서울", "close",
            [("place:incheon", "INCHEON", "marker", "right"),
             ("place:seoul", "SEOUL", "target", "left")],
            facts=["kw.inchon_effect"], polities=["Republic of Korea", "United States of America"],
            motion="pan_east", seconds=5.0, label_en="13 DAYS", label_ko="13일",
            note="상륙지에서 수도로 동진. 즉시 탈환은 아니었다."),
        cut(6, "158 SESSIONS, 2 YEARS 17 DAYS", "158회, 2년 17일", "JUL 1951", 1951, "attested",
            "The fighting lasts three years. The armistice talks take 158 sessions over two years and seventeen days.",
            "전투는 3년 이어집니다. 정전 협상은 2년 17일 동안 158회 열립니다.",
            "158 SESSIONS, 2 YEARS 17 DAYS", "158회, 2년 17일", "close",
            [("place:kaesong", "KAESONG", "target", "right"),
             ("place:panmunjom", "PANMUNJOM", "marker", "left")],
            facts=["kw.span"], polities=["Republic of Korea", "Democratic People's Republic of Korea",
                                          "United States of America", "People's Republic of China"],
            motion="pan_east", seconds=5.5, label_en="THE TALKS", label_ko="정전 회담",
            note="개성에서 판문점으로 옮겨간 회담."),
        cut(7, "ARMISTICE, NOT PEACE", "정전, 평화가 아니다", "27 JUL 1953", 1953, "attested",
            "27 July 1953: an armistice is signed, not a peace treaty. The line is still there.",
            "1953년 7월 27일, 평화조약이 아니라 정전협정이 조인됩니다. 선은 아직 그 자리에 있습니다.",
            "ARMISTICE, NOT PEACE", "정전, 평화가 아니다", "close",
            [("place:panmunjom", "PANMUNJOM", "target", "right"),
             ("place:parallel_38", "THE LINE", "marker", "left")],
            facts=["kw.span"], polities=["Republic of Korea", "Democratic People's Republic of Korea",
                                          "United States of America"],
            motion="hold", seconds=5.0, label_en="THE MILITARY DEMARCATION LINE", label_ko="군사분계선",
            note="'종전'이 아니라 '정전'."),
        cut(8, "36,574 NAMES, 54,246 DEATHS", "3만6,574개 이름, 5만4,246명 사망", "1953", 1953, "attested",
            "36,574 American dead are named on the wall. The war's total American deaths are counted as 54,246.",
            "기념벽에는 미군 전사자 3만 6,574명의 이름이 새겨져 있습니다. 전쟁 기간 미군 사망은 5만 4,246명으로 집계됩니다.",
            "36,574 NAMES, 54,246 DEATHS", "3.6만 이름, 5.4만 사망", "wide",
            [("place:panmunjom", "PANMUNJOM", "marker", "right"),
             ("place:seoul", "SEOUL", "marker", "left"),
             ("place:busan", "BUSAN", "marker", "left")],
            facts=["kw.casualties"], polities=["Republic of Korea", "Democratic People's Republic of Korea",
                                                "United States of America"],
            motion="pull_out", seconds=6.0, label_en="THE COST", label_ko="비용",
            note="루프 착지 컷. 두 수치는 서로 다른 집계(전사 vs 전쟁기간 전체 사망)."),
    ])


HISTORICAL = [PUNIC, NAPOLEON, WW1, WW2_EU, WW2_PAC, KOREA]

# modern_geo lives in its own module to keep this file readable
from modern_episodes import MODERN  # noqa: E402
from unit_fill import FILL, GAPS  # noqa: E402


def main():
    for playlist, episodes in (("historical_war", HISTORICAL), ("modern_geo", MODERN)):
        for ep in episodes:
            doc = build_episode(ep)
            d = OUT / playlist
            d.mkdir(parents=True, exist_ok=True)
            path = d / f"{ep['episode_id']}.json"
            path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"wrote {path.relative_to(C.ROOT)}  cuts={len(doc['cuts'])}  "
                  f"{doc['duration_target_s']}s")


if __name__ == "__main__":
    main()
