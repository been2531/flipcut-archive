#!/usr/bin/env python3
"""Regenerate 06_five_empires_v3_1.json from bible3_civ.CUTS + the text table below.

The JSON is the source of truth for the queue; this script only exists so the v3.1
binding can be rebuilt from the renderer if a CUTS value ever changes. Running it
OVERWRITES the episode file — re-run validate_scenarios.py afterwards.
"""
import ast, json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent.parent
src = (HERE / 'bible3_civ.py').read_text()
tree = ast.parse(src)
node = next(b for b in tree.body if isinstance(b, ast.Assign)
            and any(getattr(t, 'id', None) == 'CUTS' for t in b.targets))
CUTS = eval(compile(ast.Expression(body=node.value), '<cuts>', 'eval'), {'dict': dict})

CITY_KEY = {"JERUSALEM": "jerusalem", "MEMPHIS": "memphis", "THEBES": "thebes",
            "SAMARIA": "samaria_1", "NINEVEH": "nineveh", "BABYLON": "babylon_1",
            "TYRE": "tyre", "CAESAREA": "caesarea", "ANTIOCH": "antioch_1"}

TEXT = {
 "01": dict(title="ONE CITY, FIVE EMPIRES", title_ko="한 도시, 다섯 제국",
   narr="One city on a ridge, and five empires pass through it in fifteen centuries.",
   narr_ko="능선 위의 도시 하나를, 열다섯 세기 동안 다섯 제국이 지나갑니다.",
   sub="1,500 YEARS, FIVE EMPIRES", sub_ko="1,500년, 다섯 제국",
   facts=["fe.assyria722", "fe.rome70"], scr=[], motion="hold",
   note="표지. 5제국 국경 고스트 워시 + 예루살렘 펄스 링."),
 "02": dict(title="EGYPT", title_ko="이집트",
   narr="Egypt's New Kingdom reaches into Canaan, and the land sits inside an empire.",
   narr_ko="이집트 신왕국이 가나안까지 뻗고, 그 땅은 제국 안에 들어갑니다.",
   sub="CANAAN UNDER THE PHARAOHS", sub_ko="파라오 아래의 가나안",
   facts=[], scr=["Exod 12:40"], motion="hold",
   note="영토는 egypt_1400(Cliopatria 1400 BC 행). 카메라는 v3.1 고정 S2."),
 "03": dict(title="ISRAEL & JUDAH", title_ko="이스라엘과 유다",
   narr="The homeland splits in two, and the northern kingdom looks north for allies.",
   narr_ko="땅이 둘로 갈라지고, 북왕국은 북쪽에서 동맹을 찾습니다.",
   sub="THE HOMELAND DIVIDES", sub_ko="땅이 둘로 갈라지다",
   facts=["um.division"], scr=["1 Kgs 12:16"], motion="hold",
   note="israel_900 + judah_900 두 워시. v3.1에서 CUT 03도 S2로 통일됨."),
 "04": dict(title="ASSYRIA", title_ko="아시리아",
   narr="Assyria marches west and ends the northern kingdom in 722.",
   narr_ko="아시리아가 서쪽으로 진군해 722년에 북왕국을 끝냅니다.",
   sub="NORTHERN ISRAEL FALLS", sub_ko="북이스라엘이 사라지다",
   facts=["fe.assyria722"], scr=["2 Kgs 17:6"], motion="hold",
   note="assyria_722 ∪ israel_900 (722년 합병 반영)."),
 "05": dict(title="BABYLON", title_ko="바빌론",
   narr="Babylon burns the temple in 586, and the city empties for seventy years.",
   narr_ko="바빌론이 586년에 성전을 태우고, 도시는 칠십 년 동안 비어 있습니다.",
   sub="JERUSALEM DESTROYED", sub_ko="예루살렘이 무너지다",
   facts=["fe.babylon597", "fe.babylon586"], scr=["2 Kgs 25:8-9"], motion="hold",
   note="597(사료 확인)과 586(사료 공백)을 한 컷에서 구분해 말한다."),
 "06": dict(title="PERSIA", title_ko="페르시아",
   narr="Cyrus opens Babylon without a fight and sends the exiles home.",
   narr_ko="키루스가 싸우지 않고 바빌론을 열고, 유배민을 고향으로 보냅니다.",
   sub="CYRUS ALLOWS RETURN", sub_ko="키루스가 귀환을 허락하다",
   facts=["fe.persia539", "fe.persia_opis"], scr=["Ezra 1:1-3"], motion="hold",
   note="persia_539 ∪ babylon_586(레반트 상속분). 성안은 무혈이지만 오피스 전투가 앞섰다."),
 "07": dict(title="MACEDON", title_ko="마케도니아",
   narr="Alexander takes Tyre after seven months, and the Levant changes language.",
   narr_ko="알렉산드로스가 일곱 달 공성 끝에 두로를 차지하고, 레반트의 언어가 바뀝니다.",
   sub="ALEXANDER TAKES THE LEVANT", sub_ko="알렉산드로스가 레반트를 차지하다",
   facts=["fe.macedon332"], scr=[], motion="hold",
   note="macedon_332 = Cliopatria 'Macedonian Empire' -333..-332 행."),
 "08": dict(title="ROME", title_ko="로마",
   narr="Rome burns the temple in AD 70, and the spoils go to the capital.",
   narr_ko="서기 70년 로마가 성전을 다시 태우고, 약탈품은 수도로 갑니다.",
   sub="THE TEMPLE FALLS", sub_ko="성전이 다시 타다",
   facts=["fe.rome70"], scr=["Matt 24:2"], motion="hold",
   note="rome_70 = 'Roman Empire' 68..77 행. 티투스 개선문 약탈품."),
}

STATUS = {"01": "reconstructed", "02": "consensus", "03": "consensus", "04": "debated",
          "05": "debated", "06": "attested", "07": "attested", "08": "attested"}


def terr_keys(terr):
    out = []
    for x, _, _ in terr:
        if x == "ghost":
            continue
        for k in x.split("|"):
            if k not in out:
                out.append(k)
    return out


cuts = []
for i, c in enumerate(CUTS):
    t = TEXT[c['tag']]
    pins = [dict(place_key=CITY_KEY[city[2]], label_en=city[2],
                 role="capital" if city[3].get("capital") else "marker")
            for city in c['cities']]
    units = [dict(asset_id=u[0], lon=u[1], lat=u[2], h=u[3], anchor="v3.1")
             for u in c['units']]
    cuts.append(dict(
        n=i + 1, title=t['title'], title_ko=t['title_ko'],
        year_label=c['year'], year_num=c['year_num'], year_status=STATUS[c['tag']],
        narration_1line=t['narr'], narration_1line_ko=t['narr_ko'],
        subtitle_1line=t['sub'], subtitle_1line_ko=t['sub_ko'],
        empire_or_route=dict(kind="territory", id=None,
                             places=[p['place_key'] for p in pins],
                             territory_keys=terr_keys(c['terr']) + (list(c.get('ghost') or []) if c['tag'] == '01' else []),
                             label_en=c['overline'], label_ko=c['overline']),
        pins=pins, units=units,
        camera_mode=dict(plate="bible_s2_z7", stage="S2",
                         window={"lon0": 25.0, "lon1": 49.0, "top_lat": 48.0},
                         motion=t['motion'], note_ko=t['note']),
        fact_refs=t['facts'], scripture_refs=t['scr'],
        v31=dict(tag=c['tag'], name=c['name'], year=c['year'], year_num=c['year_num'],
                 color_key=c['key'], hook=c['hook'], overline=c['overline'],
                 terr=c['terr'], ghost=c.get('ghost'), route=c.get('route'),
                 route_dashed=c.get('route_dashed', False), units=c['units'],
                 cities=c['cities'], region=c.get('region'), region2=c.get('region2'),
                 sea=c['sea'], clash=c.get('clash'), cover=c.get('cover'),
                 unit_note=c['unit_note'], sub=c['sub']),
    ))

doc = {
 "schema": "flipcut-scenario/1.0",
 "episode_id": "06_five_empires_v3_1",
 "order": 6,
 "playlist": "biblical",
 "channel": "@globeflipx",
 "title_en": "ONE CITY, FIVE EMPIRES",
 "title_ko": "성경 속 5대 제국 — 한 도시, 다섯 제국",
 "logline_ko": "예루살렘 하나를 두고 앗수르·바빌론·페르시아·마케도니아·로마가 차례로 주인이 된다. 핵심 연도 네 개는 성경 밖 사료로 이중 확인된다.",
 "era_span": {"start_year": -722, "end_year": 70,
              "label_en": "722 BC – AD 70", "label_ko": "BC 722~AD 70",
              "status": "debated",
              "basis_ko": "5대 제국 교체기. 722·701·597·539년은 성경 밖 사료로 이중 확인되고, 586년만 사료 공백에 걸린다. 표지 연도(1500 BC – AD 100)는 레일 범위."},
 "audio_bed": "bib_temple_sub_60",
 "sfx_palette": ["bib_shofar", "bib_stone_stamp", "bib_crowd"],
 "preset": {"file": "playlist_presets.json", "key": "playlists.biblical",
            "rail_preset": "second_temple", "stage": "S2",
            "plate": "bible_s2_z7", "grading": "warm_sand_teal_satellite"},
 "fact_episodes": ["five_empires", "united_monarchy"],
 "territories": ["egypt_1400", "israel_900", "judah_900", "assyria_722",
                 "babylon_586", "persia_539", "macedon_332", "rome_70"],
 "routes": [],
 "cuts": cuts,
 "v31_binding": {
   "source": "work/timelapse/bible3_civ.py::CUTS",
   "renderer": "python3 bible3_civ.py all  → out_bible/v3_1/0N_*.png",
   "contract": "cuts[].v31 은 CUTS 원본을 그대로 옮긴 것. tag·name·year·terr·units·cities·sub가 원본과 다르면 validate_scenarios.py가 실패한다.",
   "camera": "8컷 전부 S2 고정(25–49E, top 48N). 컷 간 줌 없음 — v3.1 확정 사항."
 },
 "notes_ko": "v3.1 규격 그대로. cuts[].v31 블록이 렌더러 CUTS와 1:1로 묶여 있고, 검증 스크립트가 ast로 bible3_civ.py의 CUTS를 읽어 대조한다.",
 "attribution": "Bible geocoding data: OpenBible.info (CC BY 4.0) · Borders: Cliopatria v0.21 (Seshat) CC BY 4.0 · Courtesy: Natural Earth · AI voice",
}

out = Path(__file__).resolve().parent / '06_five_empires_v3_1.json'
out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
print("wrote", out, len(cuts), "cuts")
