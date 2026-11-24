#!/usr/bin/env python3
"""Build the three flipcut-hybrid/2.0 pilots (bible · past · modern).

    python3 scenarios/hybrid_v2/build_hybrid_v2.py
    python3 scenarios/hybrid_v2/build_hybrid_v2.py --check   # report timing only

The builder owns nothing that must be true: pin and unit coordinates are resolved
from the banks here, the 9:16 camera window is computed from the pins by
`scenario_core.window_for`, sprite era/category are copied from the docu manifest,
backdrop stage heights are copied from backdrops_manifest.json, and the pinned
source comment is generated from the fact bank. `validate_hybrid.py` then re-resolves
all of it from scratch.

Timing model (one rule for every cut):
    seconds = lead_in 0.35 s + narration_est_s + tail_s
    narration_est_s = words / 2.5   (documentary English read, measured on the
                                     existing 12-episode queue: 2.5–3.0 w/s)
    tail_s = 0.5–0.7 s sentence-end hold (sfx_breath_hold sits in this window)
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import hybrid_core as H

HERE = Path(__file__).resolve().parent
OUT = HERE
LEAD_S = 0.35
WPS = 2.5


def est(words: int) -> float:
    return round(words / WPS, 1)


# ------------------------------------------------------------------ cut helpers
def map_cut(n, *, title, title_ko, year_label, year_num, year_status, narr, narr_ko,
            sub, sub_ko, zoom, pins, units=(), facts, datas=(), tail=0.6,
            motion="push_in", note="", fx=(), number_basis_ko="", transition="cut",
            beats=(), sub_emphasis=(), opening=None, pins_from=0.0):
    return dict(_kind="map", n=n, title=title, title_ko=title_ko,
                year_label=year_label, year_num=year_num, year_status=year_status,
                narration_1line=narr, narration_1line_ko=narr_ko,
                subtitle_1line=sub, subtitle_1line_ko=sub_ko,
                zoom=zoom, pins=pins, units=list(units), fx=list(fx),
                fact_refs=list(facts), data_refs=list(datas), tail_s=tail,
                motion=motion, note=note, number_basis_ko=number_basis_ko,
                transition_in=transition, year_rail="off" if year_num > 1900 else "land",
                beats=list(beats), sub_emphasis=list(sub_emphasis), opening=opening,
                pins_from=pins_from)


def vig_cut(n, *, title, title_ko, year_label, year_num, year_status, narr, narr_ko,
            sub, sub_ko, backdrop, units, fx, facts, tail=0.6, motion="push_in",
            note="", number_basis_ko="", transition="cut", datas=(),
            beats=(), sub_emphasis=(), map_alt=None):
    return dict(_kind="vignette", n=n, title=title, title_ko=title_ko,
                year_label=year_label, year_num=year_num, year_status=year_status,
                narration_1line=narr, narration_1line_ko=narr_ko,
                subtitle_1line=sub, subtitle_1line_ko=sub_ko,
                backdrop=backdrop, units=units, fx=fx, fact_refs=list(facts),
                data_refs=list(datas), tail_s=tail, motion=motion, note=note,
                number_basis_ko=number_basis_ko, transition_in=transition,
                beats=list(beats), sub_emphasis=list(sub_emphasis), map_alt=map_alt)


def pin(ref, label_en, role, side):
    return {"ref": ref, "label_en": label_en, "role": role, "label_side": side}


def munit(asset_id, anchor_ref, offset, h):
    return {"asset_id": asset_id, "anchor_ref": anchor_ref, "offset": offset, "h": h}


def vunit(asset_id, x, foot_y, h, depth):
    return {"asset_id": asset_id, "x": x, "foot_y": foot_y, "h": h, "depth": depth}


def fx(name, frm, to, **params):
    return {"fx": name, "from": frm, "to": to, "params": params}


def beat(t, kind, **kw):
    """지도 비트 — 1.5~2 초마다 화면에 하나씩 사건이 지나간다."""
    return dict(t=t, kind=kind, **kw)


def map_alt(*, zoom, pins, units=(), fx=(), beats=(), motion="push_in", note):
    """컷인(vignette)을 100 % 지도판(`--map-only`)에서 대신할 같은 사건의 지도 클로즈업."""
    return dict(zoom=zoom, pins=list(pins), units=list(units), fx=list(fx),
                beats=list(beats), motion=motion, note=note)


# ================================================================== EP 1
BIBLE = {
    "schema": "flipcut-hybrid/2.0",
    "episode_id": "bible_01_hezekiah_sennacherib",
    "order": 1,
    "playlist": "biblical",
    "channel": "@globeflipx",
    "title_en": "HEZEKIAH — THE LETTER AND THE NIGHT",
    "title_ko": "히스기야 — 편지와 그 밤, 그리고 새벽",
    "logline_ko": "BC 722 사마리아가 넘어간 뒤, BC 701 산헤립이 유다 46개 성을 쓸고 예루살렘 앞에 선다. "
                  "편지 한 장이 성전에 펼쳐지고, 그 밤 진영이 비고, 새벽에 왕은 니네베로 돌아간다.",
    "hook_question_en": "Why does the Assyrian record never say the city fell?",
    "loop_bridge_en": "Forty-six cities, a caged king, and not one line that says Jerusalem fell. "
                      "So why does the Assyrian record never say the city fell?",
    "era_span": {"start_year": -722, "end_year": -701, "label_en": "722 – 701 BC",
                 "label_ko": "BC 722~701", "status": "attested",
                 "basis_ko": "사마리아 함락(BC 722, 720설 있음)과 산헤립 원정(BC 701) — 팩트 뱅크 fe.assyria722·fe.sennacherib701."},
    "audio": {"bed": "bib_temple_sub_60",
              "sfx_palette": ["sfx_temple_chime", "sfx_scroll_rustle", "sfx_gate_open",
                              "sfx_fire_crackle", "sfx_breath_hold"],
              "mix_note_ko": "배드는 bib_temple_sub_60 하나. 컷인에서 종·양피지·성문·불을 한 번씩만 얹고, "
                             "모든 컷 끝 0.5~0.7 s 여운에는 sfx_breath_hold를 -24 dB로 깐다."},
    "preset": {"file": "playlist_presets.json", "key": "playlists.biblical",
               "map_plate": "bible_mid_z8", "grading": "BE.grade + night/dawn grade (story_fx)"},
    "fact_episodes": ["five_empires"],
    "story_arc_ko": "지도(남은 도시) → 컷인(성벽·성전·밤) → 지도(새벽)의 3단. 컷인은 모두 '그 순간'만 보여주고 "
                    "수치는 지도 컷에 둔다 — 지도가 사실, 컷인이 호흡.",
    "cuts": [
        map_cut(1, title="THE NORTH FALLS", title_ko="북쪽이 먼저 넘어간다",
                year_label="722 BC", year_num=-722, year_status="debated",
                narr="In 722 BC Assyria takes Samaria. The northern kingdom leaves the map for good.",
                narr_ko="기원전 722년, 앗수르가 사마리아를 가져갑니다. 북왕국이 지도에서 사라집니다.",
                sub="SAMARIA FALLS — 722 BC", sub_ko="사마리아 함락 — BC 722",
                sub_emphasis=["SAMARIA", "722"],
                zoom="wide", pins=[pin("place:nineveh", "NINEVEH", "origin", "left"),
                                   pin("place:samaria_1", "SAMARIA", "target", "right")],
                units=[munit("unit_assyria_docu", "place:nineveh", [0.85, -0.35], 0.8)],
                facts=["fe.assyria722"], motion="push_in",
                opening=dict(left=dict(value="46", label="JUDAH'S CITIES"),
                             right=dict(value="1", label="LEFT STANDING"),
                             hook="WHY DOES THE ASSYRIAN RECORD NEVER SAY THE CITY FELL?",
                             y=878, dur=2.4),
                pins_from=2.45,
                beats=[beat(2.55, "arrow", dur=1.9),
                       beat(4.45, "fall", lon=35.195, lat=32.27611),
                       beat(5.90, "pulse")],
                note="니네베→사마리아. 아시리아 3인 대열을 수도 쪽에 두고 남하 방향을 화면 대각선으로."),
        map_cut(2, title="FORTY-SIX CITIES", title_ko="마흔여섯 개 성",
                year_label="701 BC", year_num=-701, year_status="attested",
                narr="In 701 his successor takes forty-six walled cities of Judah. Lachish is one of them.",
                narr_ko="기원전 701년, 그의 아들이 유다의 성 46개를 차지합니다. 라기스도 그중 하나입니다.",
                sub="46 CITIES — 701 BC", sub_ko="성 46개 — BC 701",
                sub_emphasis=["46", "CITIES"],
                zoom="close", pins=[pin("place:lachish", "LACHISH", "origin", "left"),
                                    pin("place:jerusalem", "JERUSALEM", "target", "right")],
                units=[munit("unit_assyria_docu", "place:lachish", [-0.18, 0.12], 0.7)],
                facts=["fe.sennacherib701"], tail=0.55,
                beats=[beat(0.80, "counter", **{"from": 1, "to": 46, "label": "CITIES FALL", "dur": 1.8}),
                       beat(2.70, "fall", lon=34.84917, lat=31.56528),
                       beat(3.20, "arrow", dur=1.7)],
                note="라기스와 예루살렘만. 46개 성은 지도에 다 찍지 않고 숫자로 말한다(성 목록은 사료에 없다)."),
        vig_cut(3, title="THE BREACH", title_ko="성벽이 열린다",
                year_label="701 BC", year_num=-701, year_status="attested",
                narr="At Lachish the wall is breached, and the prisoners are counted by the Assyrian king.",
                narr_ko="라기스에서 성벽이 뚫립니다. 사로잡힌 사람들은 앗수르 왕의 기록에 숫자로 남습니다.",
                sub="LACHISH: THE BREACH", sub_ko="라기스 — 성벽이 뚫리다",
                sub_emphasis=["LACHISH", "BREACH"],
                backdrop="bg_ancient_city_wall",
                units=[vunit("unit_assyria_docu", 320, 1268, 0.20, "near")],
                fx=[fx("fx_siege_pulse_breach", 0.05, 0.92, x=560, y=860, radius=210, breach_at=0.58)],
                facts=["fe.sennacherib701"], tail=0.6, motion="push_in",
                map_alt=map_alt(zoom="close",
                                pins=[pin("place:lachish", "LACHISH", "target", "left")],
                                units=[munit("unit_assyria_docu", "place:lachish", [0.12, 0.06], 0.95)],
                                fx=[],
                                beats=[beat(3.90, "fall", lon=34.84917, lat=31.56528),
                                       beat(5.40, "counter", **{"from": 0, "to": 1,
                                                                 "label": "CITY TAKEN", "dur": 1.4})],
                                motion="push_in",
                                note="라기스 지도 클로즈업(3.4°) — 포위 링(자동) + 함락 X·불꽃·연기로 성벽을 대신한다."),
                note="빈 성벽 무대 위에 아시리아 대열 하나 + 포위 링. 인물 다수를 만들지 않는다(‘전멸’ 연출 금지)."),
        map_cut(4, title="ONE CITY LEFT", title_ko="남은 도시 하나",
                year_label="701 BC", year_num=-701, year_status="attested",
                narr="Jerusalem is left alone. The prism says its king is caged like a bird inside.",
                narr_ko="예루살렘만 남습니다. 프리즘은 그 왕을 새장에 든 새 같다고 적습니다.",
                sub="ONE CITY LEFT", sub_ko="남은 도시 하나",
                sub_emphasis=["ONE", "CITY"],
                zoom="close", pins=[pin("place:jerusalem", "JERUSALEM", "target", "right")],
                units=[munit("unit_assyria_docu", "place:jerusalem", [0.95, -0.45], 0.75)],
                facts=["fe.sennacherib701"], tail=0.6,
                beats=[beat(1.10, "counter", **{"from": 46, "to": 1, "label": "CITY LEFT", "dur": 1.8}),
                       beat(3.90, "pulse"), beat(5.60, "pulse")],
                note="도시 하나만 남긴 프레임. ‘함락’이 아니라 ‘포위’임을 말로만 밝히고, 성벽에 X를 찍지 않는다."),
        vig_cut(5, title="THE LETTER", title_ko="편지 한 장",
                year_label="701 BC", year_num=-701, year_status="attested",
                narr="Hezekiah carries the letter up into the temple and spreads it out before the LORD.",
                narr_ko="히스기야는 편지를 성전으로 가지고 올라가 주 앞에 펼칩니다.",
                sub="THE LETTER, OPENED", sub_ko="편지, 펼쳐지다",
                sub_emphasis=["LETTER", "OPENED"],
                backdrop="bg_temple_interior",
                units=[vunit("char_king_ancient_docu", 500, 1232, 0.26, "mid")],
                fx=[fx("fx_prayer_pillar_beam", 0.04, 0.38, x=520, y=900),
                    fx("fx_scroll_callout", 0.38, 1.0, x=540, y=700, speaker="2 KINGS 19:14",
                       quote="He spread it before the LORD.", preset="parchment")],
                facts=["fe.sennacherib701"], tail=0.65, motion="hold",
                map_alt=map_alt(zoom="close",
                                pins=[pin("place:jerusalem", "JERUSALEM", "marker", "right")],
                                units=[munit("char_king_ancient_docu", "place:jerusalem", [-0.16, 0.12], 0.55)],
                                fx=[fx("fx_prayer_pillar_beam", 0.04, 0.38, lon=35.23417, lat=31.77667,
                                       half_apex=26.0, half_top=96.0),
                                    fx("fx_scroll_callout", 0.40, 1.0, x=958, y=1168,
                                       speaker="2 KINGS 19:14", prefer="ul",
                                       quote="He spread it before the LORD.", preset="parchment",
                                       quote_size=31.0)],
                                beats=[beat(1.50, "pulse"), beat(4.80, "pulse")],
                                motion="hold",
                                note="예루살렘 지도 클로즈업(3.4°) 위로 기도 빛줄기 + 인용 카드. 방 배경 없음."),
                note="성전 주랑 위에 왕 1인 + 두루마리. 인용 카드는 본문 그대로(2 Kgs 19:14)만 싣고 해설을 넣지 않는다."),
        vig_cut(6, title="THAT NIGHT", title_ko="그 밤",
                year_label="701 BC", year_num=-701, year_status="primary_text",
                narr="That night the Assyrian camp is struck: a hundred and eighty-five thousand men lie dead.",
                narr_ko="그 밤, 앗수르 진영이 쳐맞습니다. 십팔만 오천 명입니다.",
                sub="THAT NIGHT", sub_ko="그 밤",
                sub_emphasis=["NIGHT"],
                backdrop="bg_night_encampment",
                units=[vunit("unit_assyria_docu", 650, 1396, 0.13, "far")],
                fx=[],
                facts=["fe.sennacherib701"], tail=0.7, motion="hold",
                number_basis_ko="185,000은 2 Kgs 19:35 본문 수치. 성경 밖 사료로는 확인되지 않아 status=primary_text로 둔다.",
                map_alt=map_alt(zoom="mid",
                                pins=[pin("place:jerusalem", "JERUSALEM", "marker", "right")],
                                units=[munit("unit_assyria_docu", "place:jerusalem", [0.22, -0.34], 0.52)],
                                fx=[fx("fx_day_night_dawn", 0.0, 0.45, hold_night=True)],
                                beats=[beat(1.00, "counter", **{"from": 0, "to": 185000,
                                                                 "label": "MEN — 2 KGS 19:35", "dur": 1.8}),
                                       beat(2.30, "out", lon=35.470, lat=31.980),
                                       beat(3.90, "out", lon=35.030, lat=31.760),
                                       beat(5.50, "out", lon=35.350, lat=31.585)],
                                motion="hold",
                                note="예루살렘 지도 클로즈업(6°)이 완전한 밤으로 내려앉고, 진영 횃불이 하나씩 꺼진다."),
                note="원거리 횃불만. 인물을 크게 세우지 않고 밤 그레이딩만 t 0.46까지 내린다(완전한 밤)."),
        map_cut(7, title="DAWN", title_ko="새벽",
                year_label="701 BC", year_num=-701, year_status="attested",
                narr="By dawn the camp is empty. Sennacherib goes home to Nineveh and does not return.",
                narr_ko="새벽이 되자 진영은 비어 있습니다. 산헤립은 니네베로 돌아가고 다시 오지 않습니다.",
                sub="DAWN: THE CAMP IS EMPTY", sub_ko="새벽 — 진영이 비다",
                sub_emphasis=["DAWN", "EMPTY"],
                zoom="wide", pins=[pin("place:jerusalem", "JERUSALEM", "origin", "right"),
                                   pin("place:nineveh", "NINEVEH", "arrival", "left")],
                units=[munit("unit_assyria_docu", "place:nineveh", [0.7, -0.4], 0.6)],
                facts=["fe.sennacherib701"], tail=0.6,
                fx=[fx("fx_day_night_dawn", 0.0, 0.85, dawn_angle_deg=90, night0=1.0)],
                beats=[beat(0.55, "arrow", dur=2.0),
                       beat(1.60, "out", lon=35.245, lat=31.790),
                       beat(2.90, "out", lon=35.220, lat=31.760)],
                note="지도 위 새벽 전선을 동쪽에서 쓸어 오게 한다. 유닛은 니네베(돌아간 곳)에만 남긴다."),
        map_cut(8, title="WHAT THE PRISM LEAVES OUT", title_ko="프리즘이 빼놓은 것",
                year_label="701 BC", year_num=-701, year_status="attested",
                narr="Forty-six cities, a caged king — and not one line that says the city fell.",
                narr_ko="성 46개, 새장에 든 왕. 그러나 도시가 함락됐다는 문장은 한 줄도 없습니다.",
                sub="46 CITIES, NO FALL", sub_ko="성 46개, 함락은 없음",
                sub_emphasis=["46", "NO", "FALL"],
                zoom="wide", pins=[pin("place:nineveh", "NINEVEH", "origin", "left"),
                                   pin("place:jerusalem", "JERUSALEM", "target", "right")],
                units=[munit("unit_assyria_docu", "place:nineveh", [0.7, -0.4], 0.55)],
                facts=["fe.sennacherib701"], tail=0.7, motion="hold",
                beats=[beat(0.35, "arrow", dur=2.0),
                       beat(3.10, "counter", **{"from": 0, "to": 0, "label": "FALLS IN THE PRISM", "dur": 1.8}),
                       beat(5.30, "pulse")],
                note="루프 착지 컷. 훅의 질문을 마지막 문장으로 되돌린다."),
    ],
    "qc_notes_ko": "BC 701 원정은 성경(2 Kgs 18–19)과 테일러 프리즘(BM 91032)이 서로 다른 것만 주장한다 — 프리즘은 "
                   "'새장의 새'까지만 쓰고 함락은 쓰지 않는다. 두 기록의 차이를 '거짓말'로 해설하지 않았다. "
                   "185,000은 성경 본문 수치로만 두었다(primary_text). 지도 컷은 모두 은행 좌표·팩트 id만 참조한다.",
    "attribution": H.presets()["playlists"]["biblical"]["attribution"],
}

# ================================================================== EP 2
PAST = {
    "schema": "flipcut-hybrid/2.0",
    "episode_id": "past_01_hannibal_cannae",
    "order": 2,
    "playlist": "historical_war",
    "channel": "@globeflipx",
    "title_en": "HANNIBAL — THE RING AT CANNAE",
    "title_ko": "한니발 — 칸나이의 고리",
    "logline_ko": "사군툼에서 시작해 알프스를 넘고, BC 216년 8월 2일 칸나이에서 적은 군대가 큰 군대를 "
                  "가운데로 삼킨다. 이긴 쪽은 그 뒤 14년 만에 전쟁을 잃는다.",
    "hook_question_en": "How does a smaller army surround a bigger one?",
    "loop_bridge_en": "Cannae was won and the war was lost — but on that field the smaller army closed a ring "
                      "around the bigger one. How does a smaller army surround a bigger one?",
    "era_span": {"start_year": -264, "end_year": -146, "label_en": "264 – 146 BC",
                 "label_ko": "BC 264~146", "status": "consensus",
                 "basis_ko": "포에니 전쟁 세 차례의 시작·종료 연도 — 팩트 뱅크 pw.span."},
    "audio": {"bed": "his_drum_78",
              "sfx_palette": ["sfx_gate_open", "sfx_fire_crackle", "sfx_storm_thunder",
                              "sfx_breath_hold", "his_thud"],
              "mix_note_ko": "78 BPM 저역 드럼 위에 성문·불·천둥을 컷인에만. 컷 끝 여운은 sfx_breath_hold -24 dB."},
    "preset": {"file": "playlist_presets.json", "key": "playlists.historical_war",
               "map_plate": "cold_slate_tactical", "grading": "paint_mute(land 46/48/50, sea 26/32/38, sat 0.16)"},
    "fact_episodes": ["punic_wars"],
    "story_arc_ko": "BC 219 사군툼 → BC 218 알프스 → BC 216 칸나이 하루 → BC 202 자마. 컷인은 성벽·야영지·전장 세 곳만.",
    "cuts": [
        map_cut(1, title="THE SECOND WAR BEGINS", title_ko="두 번째 전쟁이 시작된다",
                year_label="219 BC", year_num=-219, year_status="attested",
                narr="In 219 BC Hannibal attacks Saguntum, and the second war with Rome begins in Spain.",
                narr_ko="기원전 219년, 한니발이 사군툼을 칩니다. 로마와의 두 번째 전쟁이 시작됩니다.",
                sub="SAGUNTUM — THE SECOND WAR", sub_ko="사군툼 — 두 번째 전쟁",
                zoom="wide", pins=[pin("place:carthage", "CARTHAGE", "origin", "left"),
                                   pin("place:saguntum", "SAGUNTUM", "target", "right")],
                units=[munit("unit_carthage_docu", "place:carthage", [0.9, -0.2], 0.8)],
                facts=["pw.span"], tail=0.6,
                number_basis_ko="사군툼 공성 219 BC — 팩트 뱅크 pw.span은 2차 전쟁 218~201만 적는다. "
                                "219년은 공성 시작 연도(폴리비오스 III.6, 리비우스 XXI)로, 컷 연대에만 쓴다.",
                note="카르타고→사군툼. 지중해 서안을 한 화면에."),
        vig_cut(2, title="THE CITY FALLS", title_ko="도시가 넘어간다",
                year_label="219 BC", year_num=-219, year_status="attested",
                narr="Saguntum falls. Hannibal does not wait for Rome to move: he strikes first, overland.",
                narr_ko="사군툼이 함락됩니다. 한니발은 로마를 기다리지 않고 먼저 움직입니다. 육로로.",
                sub="THE CITY FALLS", sub_ko="도시가 함락되다",
                backdrop="bg_ancient_city_wall",
                units=[vunit("unit_carthage_docu", 370, 1266, 0.21, "near")],
                fx=[fx("fx_siege_pulse_breach", 0.05, 0.90, x=610, y=880, radius=195, breach_at=0.55)],
                facts=["pw.span"], tail=0.55, motion="push_in",
                note="고대 석벽 무대 + 카르타고 편성(보병·전투 코끼리). 로마 군단은 이 컷에 넣지 않는다(공성측이 다르다)."),
        map_cut(3, title="OVER THE ALPS", title_ko="알프스를 넘다",
                year_label="218 BC", year_num=-218, year_status="attested",
                narr="Twenty-four days over the Alps. He comes down with twenty thousand foot and six thousand horse; the elephants are not counted.",
                narr_ko="알프스를 24일 만에 넘습니다. 내려왔을 때 남은 병력은 보병 2만, 기병 6천. 코끼리 수는 기록에 없습니다.",
                sub="THE ALPS IN 24 DAYS", sub_ko="알프스 24일",
                zoom="wide", pins=[pin("place:carthage", "CARTHAGE", "origin", "left"),
                                   pin("place:montgenevre", "ALPS", "arrival", "right")],
                units=[munit("unit_carthage_docu", "place:montgenevre", [-0.7, -0.25], 0.55)],
                facts=["pw.alps"], tail=0.6,
                note="카르타고에서 알프스 고개로. 코끼리 생존 수는 확정되지 않아 유닛 수로 말하지 않는다."),
        map_cut(4, title="EIGHTY AGAINST FIFTY", title_ko="8만 대 5만",
                year_label="216 BC", year_num=-216, year_status="debated",
                narr="At Cannae Rome brings eighty thousand foot and six thousand horse. Hannibal has about fifty thousand.",
                narr_ko="칸나이에서 로마는 보병 8만, 기병 6천을 끌고 나옵니다. 한니발은 5만쯤입니다.",
                sub="80,000 AGAINST 50,000", sub_ko="8만 대 5만",
                zoom="close", pins=[pin("place:cannae", "CANNAE", "target", "right")],
                units=[munit("unit_rome_legion_docu", "place:cannae", [-0.75, 0.3], 0.7),
                       munit("unit_carthage_docu", "place:cannae", [0.75, -0.3], 0.7)],
                facts=["pw.cannae_forces"], tail=0.6,
                note="양측을 한 프레임에. 로마군 규모는 5만~8만6천설이 있어 status=debated."),
        vig_cut(5, title="THE NIGHT BEFORE", title_ko="그 전날 밤",
                year_label="216 BC", year_num=-216, year_status="attested",
                narr="On the night of the second of August, fifty thousand men camp opposite eighty thousand.",
                narr_ko="8월 2일 밤, 5만 명이 8만 명 맞은편에 진을 칩니다.",
                sub="THE NIGHT BEFORE", sub_ko="그 전날 밤",
                backdrop="bg_night_encampment",
                units=[vunit("unit_carthage_docu", 290, 1404, 0.14, "far"),
                       vunit("unit_rome_legion_docu", 810, 1414, 0.13, "far")],
                fx=[],
                facts=["pw.cannae_forces"], tail=0.6, motion="hold",
                note="양쪽 진영을 좌우로 멀리. 밤 그레이딩만 내리고 횃불·인물을 키우지 않는다."),
        map_cut(6, title="THE WINGS CLOSE", title_ko="양 날개가 닫힌다",
                year_label="216 BC", year_num=-216, year_status="debated",
                narr="Hannibal lets the Roman centre push forward into the trap, and his wings close behind it.",
                narr_ko="한니발은 로마 중앙이 밀고 들어오게 두고, 자기 양 날개를 그 뒤로 닫습니다.",
                sub="THE WINGS CLOSE", sub_ko="양 날개가 닫힌다",
                zoom="close", pins=[pin("place:cannae", "CANNAE", "target", "right")],
                units=[munit("unit_rome_legion_docu", "place:cannae", [-0.45, 0.15], 0.65),
                       munit("unit_carthage_docu", "place:cannae", [0.55, -0.2], 0.65)],
                facts=["pw.cannae_forces"], tail=0.55,
                fx=[fx("fx_siege_pulse_breach", 0.08, 0.55, x=540, y=960, radius=150, breach_at=0.9)],
                note="포위 링을 t 0.55에서 멈춰 '닫히는 고리'로만 쓴다(함락 X·충격파는 breach_at 0.9 뒤라 나오지 않는다)."),
        vig_cut(7, title="THE FIELD", title_ko="그날의 들판",
                year_label="216 BC", year_num=-216, year_status="debated",
                narr="By evening the dead are counted: 48,200 by Livy, 70,000 by Polybius.",
                narr_ko="저녁이 되자 사망자가 세어집니다. 리비우스는 4만 8,200, 폴리비우스는 7만입니다.",
                sub="48,200 OR 70,000 — ONE AFTERNOON", sub_ko="4만 8,200 혹은 7만 — 하루",
                backdrop="bg_medieval_battlefield",
                units=[vunit("unit_carthage_docu", 250, 1432, 0.10, "far")],
                fx=[fx("fx_day_night_dawn", 0.0, 0.58, dawn_angle_deg=270)],
                facts=["pw.cannae_losses"], tail=0.65, motion="hold",
                note="배경은 시대 표지가 없는 젖은 평원(고랑·말뚝·안개)만 쓰고, 유닛은 카르타고 편성으로 한정했다. "
                     "중세 복장·기사·야전포는 넣지 않는다."),
        map_cut(8, title="CANNAE WON, THE WAR LOST", title_ko="칸나이는 이겼고 전쟁은 졌다",
                year_label="202 BC", year_num=-202, year_status="consensus",
                narr="Cannae was won. Fourteen years later, at Zama, the war was lost, and Carthage with it.",
                narr_ko="칸나이는 이겼습니다. 14년 뒤 자마에서 전쟁을 잃습니다.",
                sub="CANNAE WON, THE WAR LOST", sub_ko="칸나이 승리, 전쟁 패배",
                zoom="wide", pins=[pin("place:carthage", "CARTHAGE", "origin", "left"),
                                   pin("place:zama", "ZAMA", "arrival", "right")],
                units=[munit("unit_rome_legion_docu", "place:zama", [0.7, -0.3], 0.55)],
                facts=["pw.zama"], tail=0.7, motion="hold",
                note="루프 착지 컷. 자마 전투 위치는 확정되지 않아 좌표는 은행 값(place:zama)만 쓴다."),
    ],
    "qc_notes_ko": "칸나이 병력·사망자는 사료 간 차이가 커(폴리비오스 7만 / 리비우스 4.8만) 한 값을 확정하지 않고 "
                   "status=debated로 두었다. 컷인은 219 사군툼·216 전날 밤·216 들판 세 곳이며, 들판 배경은 "
                   "시대 표지가 없는 평원만 쓴다. 219 BC는 팩트 뱅크에 없는 연도라 number_basis_ko에 근거를 적었다.",
    "attribution": H.presets()["playlists"]["historical_war"]["attribution"],
}

# ================================================================== EP 3
MODERN = {
    "schema": "flipcut-hybrid/2.0",
    "episode_id": "modern_01_hormuz_tsmc_chokepoint",
    "order": 3,
    "playlist": "modern_geo",
    "channel": "@globeflipx",
    "title_en": "TWO STRAITS, ONE CHAIN",
    "title_ko": "두 개의 해협, 하나의 사슬",
    "logline_ko": "호르무즈는 최협 33.8km, 실제 항로는 11km. 하루 2,090만 배럴이 지난다. "
                  "대만 해협은 126km이고, 최첨단 칩 92%가 그 뒤에서 나온다. 두 병목 모두 우회로가 없다.",
    "hook_question_en": "What do a 33.8-kilometre strait and a 126-kilometre one have in common?",
    "loop_bridge_en": "One carries a fifth of the world's oil, the other most of its advanced chips, and neither "
                      "has a backup lane. What do a 33.8-kilometre strait and a 126-kilometre one have in common?",
    "era_span": {"start_year": 2025, "end_year": 2026, "label_en": "2025 – 2026",
                 "label_ko": "2025~2026", "status": "attested",
                 "basis_ko": "EIA 1H25 흐름·IEA 2026-02 팩트시트·TSMC 2Q25/TrendForce — 팩트 뱅크 hz.*·tw.*."},
    "audio": {"bed": "mod_engine_12",
              "sfx_palette": ["mod_sonar", "sfx_cyber_alert", "sfx_sea_parting",
                              "sfx_breath_hold", "mod_stamp_thud"],
              "mix_note_ko": "배드는 mod_engine_12. 해협 컷에 소나, 작전실 컷인에 sfx_cyber_alert 한 번, "
                             "컷 끝 여운은 sfx_breath_hold -24 dB."},
    "preset": {"file": "playlist_presets.json", "key": "playlists.modern_geo",
               "map_plate": "satellite_finish", "grading": "satellite + sea_glow (chokepoint ring in red)"},
    "fact_episodes": ["hormuz", "taiwan_strait"],
    "story_arc_ko": "호르무즈(폭·항로·물량·우회로) → 대만(폭·칩 점유) → 다시 호르무즈로 착지. "
                    "숫자는 지도 컷, 사람·설비는 컷인.",
    "cuts": [
        map_cut(1, title="THIRTY-THREE KILOMETRES", title_ko="33킬로미터",
                year_label="2025", year_num=2025, year_status="attested",
                narr="At its narrowest, the Strait of Hormuz is 21 miles across: 33.8 kilometres.",
                narr_ko="호르무즈 해협의 가장 좁은 곳은 21마일, 33.8킬로미터입니다.",
                sub="HORMUZ — 33.8 KM (21 MILES)", sub_ko="호르무즈 — 33.8km (21마일)",
                zoom="close", pins=[pin("chokepoint:hormuz", "HORMUZ", "target", "right")],
                units=[munit("unit_oil_tanker_docu", "chokepoint:hormuz", [0.0, 0.42], 0.85)],
                facts=["hz.width"], datas=[{"ref": "chokepoint:hormuz", "field": "width_km", "value": 33.8}],
                tail=0.6,
                note="EIA 21마일=33.8km를 자막·나레이션 기준으로. IEA는 21해리=39km로 적는다 — 단위 차이이며 "
                     "fact hz.width의 39km는 그 값이다. 한 컷에 두 단위를 섞지 않는다."),
        map_cut(2, title="ELEVEN KILOMETRES", title_ko="11킬로미터",
                year_label="2025", year_num=2025, year_status="attested",
                narr="Inside that width, tankers use two lanes and a buffer: about eleven kilometres.",
                narr_ko="그 폭 안에서 탱커가 쓰는 길은 진입·진출 차선과 완충지대를 합쳐 11킬로미터입니다.",
                sub="11 KM OF LANE", sub_ko="항로는 11km",
                zoom="close", pins=[pin("chokepoint:hormuz", "HORMUZ", "target", "right")],
                units=[munit("unit_oil_tanker_docu", "chokepoint:hormuz", [-0.45, 0.3], 0.85),
                       munit("unit_container_ship_docu", "chokepoint:hormuz", [0.5, 0.34], 0.85)],
                facts=["hz.width"], tail=0.55,
                note="폭이 아니라 '쓸 수 있는 물'을 보여주는 컷. 차선 폭 2해리×2 + 완충 2해리 = 약 11km."),
        map_cut(3, title="TWENTY MILLION BARRELS", title_ko="2,090만 배럴",
                year_label="2025", year_num=2025, year_status="attested",
                narr="In the first half of 2025, 20.9 million barrels a day pass through it, and most go east.",
                narr_ko="2025년 상반기, 하루 2,090만 배럴이 이곳을 지납니다. 대부분 동쪽으로 갑니다.",
                sub="20.9 MILLION BARRELS A DAY", sub_ko="하루 2,090만 배럴",
                zoom="close", pins=[pin("chokepoint:hormuz", "HORMUZ", "origin", "left"),
                                    pin("port:gulf_to_east_asia/muscat", "MUSCAT", "arrival", "right")],
                units=[munit("unit_oil_tanker_docu", "port:gulf_to_east_asia/muscat", [0.6, 0.35], 0.85)],
                facts=["hz.oil"], tail=0.6,
                datas=[{"ref": "chokepoint:hormuz", "field": "eia_flows.1H25", "value": 20.9}],
                note="EIA 1H25 2,090만 b/d. '세계 석유 소비의 약 20%'는 분모가 석유액체 전체라 자막에 쓰지 않는다."),
        vig_cut(4, title="THE SAME WATER", title_ko="같은 물길",
                year_label="2025", year_num=2025, year_status="attested",
                narr="The same water carries 11.4 billion cubic feet a day of liquefied gas.",
                narr_ko="같은 물길이 하루 114억 큐빅피트의 액화가스를 나릅니다.",
                sub="AND 11.4 Bcf A DAY OF LNG", sub_ko="그리고 LNG 하루 114억 ft³",
                backdrop="bg_modern_strait_port",
                units=[vunit("unit_oil_tanker_docu", 300, 1252, 0.17, "mid"),
                       vunit("unit_lng_carrier_docu", 770, 1322, 0.12, "far")],
                fx=[fx("fx_day_night_dawn", 0.0, 0.22, dawn_angle_deg=90)],
                facts=["hz.lng"], tail=0.6, motion="drift_right",
                note="부감 항만 위 수면에만 배를 얹는다(스프라이트가 3/4 부감이라 수평 시점에서는 뜬다). "
                     "해질녘 그레이딩은 t 0.5까지만."),
        map_cut(5, title="THE BYPASS", title_ko="우회로",
                year_label="2025", year_num=2025, year_status="attested",
                narr="The pipelines that skip the strait carry 3.5 to 5.5 million barrels a day.",
                narr_ko="해협을 피하는 송유관은 하루 350만~550만 배럴을 나릅니다.",
                sub="BYPASS: 3.5–5.5 MILLION b/d", sub_ko="우회 송유관 350~550만 b/d",
                zoom="wide", pins=[pin("place:ras_tanura", "RAS TANURA", "origin", "left"),
                                   pin("place:yanbu", "YANBU", "arrival", "right")],
                units=[munit("unit_oil_tanker_docu", "place:yanbu", [0.6, 0.3], 0.85)],
                facts=["hz.alternatives"], tail=0.6,
                note="사우디 횡단 송유관 동·서 끝(라스타누라·얀부). 명목 여력이며 실제 가동률과 다르다."),
        map_cut(6, title="THE SECOND STRAIT", title_ko="두 번째 해협",
                year_label="2025", year_num=2025, year_status="attested",
                narr="The second chokepoint is 126 kilometres wide, and 92 per cent of the most advanced chips are made behind it.",
                narr_ko="두 번째 병목은 폭 126킬로미터. 최첨단 칩 92%가 그 뒤에서 만들어집니다.",
                sub="126 KM — 92% OF ADVANCED CHIPS", sub_ko="126km — 최첨단 칩 92%",
                zoom="close", pins=[pin("chokepoint:taiwan_strait", "TAIWAN STRAIT", "target", "left"),
                                    pin("place:hsinchu", "HSINCHU", "marker", "right")],
                units=[munit("unit_semiconductor_fab_docu", "place:hsinchu", [0.7, -0.3], 0.5)],
                facts=["tw.width", "tw.advanced_capacity"], tail=0.65,
                note="최협 126~130km 범위 중 126만 자막에 쓴다. 92%는 2019년 SIA/BCG 수치 — '현재'로 말하지 않는다."),
        vig_cut(7, title="SEVENTY POINT TWO", title_ko="70.2퍼센트",
                year_label="2025", year_num=2025, year_status="attested",
                narr="One company, TSMC, takes 70.2 per cent of the world's foundry revenue.",
                narr_ko="한 회사, TSMC가 세계 파운드리 매출의 70.2%를 가져갑니다.",
                sub="TSMC: 70.2% OF FOUNDRY REVENUE", sub_ko="TSMC — 파운드리 매출 70.2%",
                backdrop="bg_semiconductor_fab",
                units=[vunit("unit_euv_lithography_docu", 380, 1452, 0.18, "mid"),
                       vunit("unit_semiconductor_fab_docu", 800, 1462, 0.16, "far")],
                fx=[fx("fx_scroll_callout", 0.28, 1.0, x=540, y=660, speaker="TRENDFORCE · 2Q25",
                       quote="70.2% of foundry revenue — a record", preset="dark", source="TrendForce 2025-09-01")],
                facts=["tw.tsmc_share"], tail=0.6, motion="push_in",
                note="클린룸 무대. 데이터 카드는 dark 프리셋(양피지 아님), 출처는 카드 하단에만."),
        map_cut(8, title="NO SECOND LANE", title_ko="두 번째 차선은 없다",
                year_label="2025", year_num=2025, year_status="attested",
                narr="One strait moves the oil, the other moves the chips — and neither has a second lane.",
                narr_ko="한 해협은 기름을, 다른 해협은 칩을 옮깁니다. 둘 다 두 번째 차선이 없습니다.",
                sub="TWO STRAITS, NO SECOND LANE", sub_ko="두 해협, 두 번째 차선 없음",
                zoom="close", pins=[pin("chokepoint:hormuz", "HORMUZ", "target", "right")],
                units=[munit("unit_oil_tanker_docu", "chokepoint:hormuz", [0.0, 0.42], 0.85)],
                facts=["hz.oil", "tw.advanced_capacity"], tail=0.7, motion="hold",
                note="루프 착지 컷. 두 해협을 한 프레임에 담지 않고(지구 반대편) 말로 연결한다."),
    ],
    "qc_notes_ko": "호르무즈 폭은 EIA 21마일(33.8km)을 기준으로 하고 IEA 21해리(39km)와의 단위 차이를 note에 적었다. "
                   "92%는 2019년 데이터, 70.2%는 2025년 2분기 매출 기준 — 두 해를 자막에 함께 표기하지 않고 "
                   "각 컷 note에 남겼다. 봉쇄 시나리오의 결과 수치(유가 등)는 쓰지 않았다.",
    "attribution": H.presets()["playlists"]["modern_geo"]["attribution"],
}

EPISODES = [BIBLE, PAST, MODERN]


def resolve_map_alt(alt: dict, playlist: str) -> dict:
    """map_alt 원본(pin/munit 참조) → 렌더러가 바로 쓰는 좌표·창·fx·비트."""
    pins = []
    for p in alt["pins"]:
        res = H.resolve(p["ref"], playlist)
        pins.append({"ref": p["ref"], "coords": res["coords"], "label_en": p["label_en"],
                     "role": p["role"], "label_side": p["label_side"]})
    units = []
    for u in alt["units"]:
        res = H.resolve(u["anchor_ref"], playlist)
        a = H.assets()[u["asset_id"]]
        units.append({"asset_id": u["asset_id"], "anchor_ref": u["anchor_ref"],
                      "coords": res["coords"], "offset": u["offset"], "h": u["h"],
                      "era": a["era"], "category": a["category"]})
    window = H.window_for([p["coords"] for p in pins], alt["zoom"])
    return {"camera_mode": {"base": "gibs_bluemarble",
                            "zoom_level": 6 if alt["zoom"] == "wide" else 7,
                            "window": window, "motion": alt["motion"],
                            "note_ko": alt["note"]},
            "pins": pins, "units": units, "fx": alt["fx"], "beats": alt["beats"]}


# ------------------------------------------------------------------ assembly
def build_cut(ep: dict, raw: dict) -> dict:
    playlist = ep["playlist"]
    words = len(raw["narration_1line"].split())
    narr_est = est(words)
    seconds = round(narr_est + LEAD_S + raw["tail_s"], 1)

    cut = {
        "n": raw["n"], "scene": raw["_kind"],
        "title": raw["title"], "title_ko": raw["title_ko"],
        "year_label": raw["year_label"], "year_num": raw["year_num"],
        "year_status": raw["year_status"],
        "narration_1line": raw["narration_1line"],
        "narration_1line_ko": raw["narration_1line_ko"],
        "subtitle_1line": raw["subtitle_1line"],
        "subtitle_1line_ko": raw["subtitle_1line_ko"],
        "seconds": seconds, "narration_est_s": narr_est, "tail_s": raw["tail_s"],
        "transition_in": raw["transition_in"],
        "fact_refs": raw["fact_refs"],
    }
    if raw["data_refs"]:
        cut["data_refs"] = raw["data_refs"]
    if raw["number_basis_ko"]:
        cut["number_basis_ko"] = raw["number_basis_ko"]
    if raw.get("beats"):
        cut["beats"] = raw["beats"]
    if raw.get("sub_emphasis"):
        cut["sub_emphasis"] = raw["sub_emphasis"]
    if raw.get("opening"):
        cut["opening"] = raw["opening"]
    if raw.get("pins_from"):
        cut["pins_from"] = raw["pins_from"]
    if raw.get("map_alt"):
        cut["map_alt"] = resolve_map_alt(raw["map_alt"], playlist)

    if raw["_kind"] == "map":
        pins = []
        for p in raw["pins"]:
            res = H.resolve(p["ref"], playlist)
            pins.append({"ref": p["ref"], "coords": res["coords"], "label_en": p["label_en"],
                         "role": p["role"], "label_side": p["label_side"]})
        units = []
        for u in raw["units"]:
            res = H.resolve(u["anchor_ref"], playlist)
            a = H.assets()[u["asset_id"]]
            units.append({"asset_id": u["asset_id"], "anchor_ref": u["anchor_ref"],
                          "coords": res["coords"], "offset": u["offset"], "h": u["h"],
                          "era": a["era"], "category": a["category"]})
        window = H.window_for([p["coords"] for p in pins], raw["zoom"])
        geo = {"places": [p["ref"].split(":", 1)[1] for p in pins if p["ref"].startswith("place:")],
               "chokepoints": [p["ref"].split(":", 1)[1] for p in pins if p["ref"].startswith("chokepoint:")],
               "hotspots": [], "ports": [p["ref"].split(":", 1)[1] for p in pins if p["ref"].startswith("port:")],
               "shipping_routes": sorted({p["ref"].split(":", 1)[1].split("/")[0]
                                          for p in pins if p["ref"].startswith("port:")})}
        cut.update({
            **({"beat_ko": raw["beat_ko"]} if raw.get("beat_ko") else {}),
            "zoom": raw["zoom"], "pins": pins, "units": units,
            "camera_mode": {"base": "gibs_bluemarble",
                            "zoom_level": 7 if raw["zoom"] == "close" else 6,
                            "window": window, "motion": raw["motion"], "note_ko": raw["note"]},
            "geo_refs": geo, "year_rail": raw["year_rail"],
        })
        if raw["fx"]:
            cut["fx"] = raw["fx"]
    else:
        bd = H.backdrops()[raw["backdrop"]]
        units = []
        for u in raw["units"]:
            a = H.assets()[u["asset_id"]]
            units.append({"asset_id": u["asset_id"], "x": u["x"], "foot_y": u["foot_y"],
                          "h": u["h"], "era": a["era"], "category": a["category"],
                          "depth": u["depth"]})
        cut.update({
            "backdrop": raw["backdrop"],
            "stage": {"y": bd["stage_y"], "scale": 1.0},
            "units": units, "fx": raw["fx"],
            "camera": {"motion": raw["motion"], "note_ko": raw["note"]},
        })
    return cut


def build_episode(ep: dict) -> dict:
    cuts = [build_cut(ep, c) for c in ep["cuts"]]
    total = round(sum(c["seconds"] for c in cuts), 1)
    fact_ids = []
    for c in cuts:
        for fid in c["fact_refs"]:
            if fid not in fact_ids:
                fact_ids.append(fid)
    md = {
        "youtube_title": H.youtube_title(ep["title_en"], ep["hook_question_en"]),
        "hashtags": ep.get("hashtags") or [],
        "playlist": ep["playlist"],
        "pinned_sources_comment": H.pinned_sources_comment(ep["playlist"], fact_ids),
    }
    out = {k: v for k, v in ep.items() if k not in ("cuts", "hashtags")}
    out["duration_target_s"] = total
    out["metadata"] = md
    out["cuts"] = cuts
    return out


HASHTAGS = {
    "bible_01_hezekiah_sennacherib": ["#bible", "#hezekiah", "#assyria", "#sennacherib",
                                      "#2kings", "#ancienthistory", "#documentary", "#map"],
    "past_01_hannibal_cannae": ["#history", "#hannibal", "#cannae", "#carthage", "#ancientrome",
                                "#punicwars", "#documentary", "#map"],
    "modern_01_hormuz_tsmc_chokepoint": ["#geopolitics", "#hormuz", "#taiwan", "#semiconductors",
                                         "#supplychain", "#oil", "#documentary", "#map"],
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)

    rows = []
    for ep in EPISODES:
        ep = dict(ep)
        ep["hashtags"] = HASHTAGS[ep["episode_id"]]
        doc = build_episode(ep)
        path = OUT / f"{ep['episode_id']}.json"
        rows.append((ep["episode_id"], len(doc["cuts"]), doc["duration_target_s"],
                     sum(1 for c in doc["cuts"] if c["scene"] == "vignette")))
        if not args.check:
            path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
    for eid, n, total, nv in rows:
        print(f"  {eid:<38} cuts {n}  vignettes {nv}  total {total}s")
    totals = [r[2] for r in rows]
    print(f"  durations {totals} — all inside 55–58 s: {all(55 <= t <= 58 for t in totals)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
