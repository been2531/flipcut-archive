#!/usr/bin/env python3
"""Unit placement for cuts that were written without a sprite, plus the few cuts that
honestly have no suitable asset in the 60-piece bank.

Keyed by (episode_id, subtitle_1line) so the table can be audited against the JSON.
A cut that stays empty must appear in GAPS with the reason it is empty; the validator
fails on an undeclared unitless cut.

2026-11-23 WAR-THEATRE GAP FILL (6종 추가): 카르타고·2차대전 보병·2차대전 상륙정·
2차대전 항모·VLCC·모스형 LNG선. 이 6종이 들어오면서 아래 컷들이 채워졌고, 화물이
원유인데 컨테이너선을 쓰던 컷은 원유 탱커로 바로잡았다(화물 종류 불일치 해소).

2026-11-23 SEMICONDUCTOR FILL (팩 3종): `unit_euv_lithography_docu`·
`unit_semiconductor_fab_docu`가 들어와 대만 3개 데이터 컷이 GAPS에서 FILL로 넘어왔다.
숫자만 있던 컷에 시설·장비가 서고, 남은 빈 컷은 호르무즈 가정 컷 1개뿐이다.
"""
from __future__ import annotations

# (asset_id, anchor_ref, offset, h)
FILL = {
    # ---------------------------------------------------------------- Punic
    ("01_punic_hannibal_alps", "24 DAYS, 37 ELEPHANTS"):
        [("unit_carthage_docu", "place:montgenevre", [0.55, -0.35], 0.95)],
    ("01_punic_hannibal_alps", "CANNAE — 80,000 AGAINST 50,000"):
        [("unit_carthage_docu", "place:cannae", [0.62, -0.40], 0.95)],
    ("01_punic_hannibal_alps", "ZAMA — THE FIRST DEFEAT"):
        [("unit_carthage_docu", "place:zama", [-0.72, -0.40], 0.95)],
    ("01_punic_hannibal_alps", "70,000 OR 48,200 — BOTH ANCIENT"):
        [("unit_rome_legion_docu", "place:cannae", [-0.55, -0.30], 0.95)],
    ("01_punic_hannibal_alps", "THE SALT STORY IS 19TH CENTURY"):
        [("unit_rome_legion_docu", "place:carthage", [0.55, -0.35], 0.90)],
    # ------------------------------------------------------------- Napoleon
    ("02_napoleon_austerlitz_waterloo", "70,000 AGAINST 80,000 — AND HE WINS"):
        [("unit_musketeer_line_docu", "place:austerlitz", [0.60, -0.35], 0.95)],
    ("02_napoleon_austerlitz_waterloo", "9,000 LOST, 30,000 LOST"):
        [("unit_field_cannon_docu", "place:austerlitz", [-0.60, -0.30], 0.90)],
    ("02_napoleon_austerlitz_waterloo", "PRESSBURG, THEN 1,000 YEARS END"):
        [("unit_musketeer_line_docu", "place:bratislava", [0.55, -0.35], 0.90)],
    ("02_napoleon_austerlitz_waterloo", "NEARLY 50,000 IN ONE DAY"):
        [("unit_musketeer_line_docu", "place:waterloo", [-0.55, -0.35], 0.95)],
    ("02_napoleon_austerlitz_waterloo", "23 YEARS OF WAR END HERE"):
        [("unit_musketeer_line_docu", "place:waterloo", [0.50, -0.30], 0.90)],
    ("02_napoleon_austerlitz_waterloo", "OUTNUMBERED BY 15,000, THEN 46,000"):
        [("unit_field_cannon_docu", "place:austerlitz", [0.55, -0.30], 0.85)],
    # ------------------------------------------------------------------ WW1
    ("03_ww1_western_front_gallipoli", "115,000 AGAINST 186,000"):
        [("unit_ww1_infantry_docu", "place:gallipoli", [0.55, -0.30], 0.95)],
    ("03_ww1_western_front_gallipoli", "68% SICK, NOT SHOT"):
        [("unit_ww1_infantry_docu", "place:gallipoli", [-0.55, -0.30], 0.95)],
    ("03_ww1_western_front_gallipoli", "700,000 HURT — 306,000 GONE"):
        [("unit_ww1_infantry_docu", "place:verdun", [0.55, -0.35], 0.95)],
    ("03_ww1_western_front_gallipoli", "57,470 IN ONE DAY"):
        [("unit_ww1_infantry_docu", "place:thiepval_somme", [-0.55, -0.30], 0.95)],
    ("03_ww1_western_front_gallipoli", "THREE BATTLES, THREE COUNTS"):
        [("unit_ww1_infantry_docu", "place:compiegne", [0.60, -0.30], 0.90)],
    # ------------------------------------------------------------- WW2 EU
    ("04_ww2_stalingrad_normandy", "500,000 GERMAN LOSSES"):
        [("unit_ww2_tank_docu", "place:stalingrad", [0.60, -0.35], 0.90)],
    ("04_ww2_stalingrad_normandy", "91,000 TAKEN PRISONER"):
        [("unit_ww2_infantry_docu", "place:stalingrad", [-0.58, -0.40], 0.95)],
    ("04_ww2_stalingrad_normandy", "D-DAY — 156,000 ON FIVE BEACHES"):
        [("unit_landing_craft_docu", "place:omaha_beach", [0.68, -0.22], 0.95)],
    ("04_ww2_stalingrad_normandy", "10,000 CASUALTIES, NOT DEATHS"):
        [("unit_ww2_bomber_docu", "place:omaha_beach", [0.55, 0.30], 0.80)],
    ("04_ww2_stalingrad_normandy", "TWO FRONTS, TWO SUMS"):
        [("unit_ww2_tank_docu", "place:stalingrad", [-0.60, -0.35], 0.85)],
    ("04_ww2_stalingrad_normandy", "MAY 1945 — BERLIN"):
        [("unit_ww2_tank_docu", "place:berlin", [0.55, -0.35], 0.90)],
    # -------------------------------------------------------------- Pacific
    ("05_ww2_pacific_midway", "MIDWAY — FOUR CARRIERS SENT"):
        [("unit_ww2_carrier_docu", "place:midway", [0.68, -0.25], 0.90)],
    ("05_ww2_pacific_midway", "4 CARRIERS LOST vs 1"):
        [("unit_ww2_carrier_docu", "place:midway", [-0.68, -0.25], 0.90)],
    ("05_ww2_pacific_midway", "256 vs 144 AIRCRAFT"):
        [("unit_ww2_bomber_docu", "place:midway", [0.60, 0.30], 0.85)],
    ("05_ww2_pacific_midway", "ISLAND BY ISLAND, NORTH"):
        [("unit_landing_craft_docu", "place:guadalcanal", [-0.65, -0.20], 0.90)],
    # --------------------------------------------------------------- Korea
    ("06_korean_war_incheon", "INCHEON — 75,000, 261 SHIPS"):
        [("unit_landing_craft_docu", "place:incheon", [-0.62, -0.18], 0.95)],
    ("06_korean_war_incheon", "180,000 INSIDE THE PERIMETER"):
        [("unit_infantry_docu", "place:busan", [0.60, -0.35], 0.95)],
    ("06_korean_war_incheon", "13 DAYS: INCHEON TO SEOUL"):
        [("unit_infantry_docu", "place:seoul", [0.60, -0.35], 0.95)],
    ("06_korean_war_incheon", "158 SESSIONS, 2 YEARS 17 DAYS"):
        [("marker_bunker_base_docu", "place:kaesong", [0.55, -0.30], 0.85)],
    ("06_korean_war_incheon", "ARMISTICE, NOT PEACE"):
        [("marker_bunker_base_docu", "place:panmunjom", [0.55, -0.30], 0.85)],
    ("06_korean_war_incheon", "36,574 NAMES, 54,246 DEATHS"):
        [("unit_infantry_docu", "place:panmunjom", [-0.55, -0.35], 0.90)],
    # ------------------------------------------------------- Red Sea / Suez
    ("01_red_sea_suez_crisis", "THE SOUTHERN GATE OF SUEZ"):
        [("unit_container_ship_docu", "chokepoint:bab_el_mandeb", [0.70, -0.20], 0.90)],
    ("01_red_sea_suez_crisis", "HALF THE SHIPS, 70% OF THE BOXES"):
        [("unit_container_ship_docu", "chokepoint:suez_canal", [-0.70, -0.20], 0.90)],
    ("01_red_sea_suez_crisis", "8.8 → 4.9 MILLION BARRELS A DAY"):
        [("unit_oil_tanker_docu", "chokepoint:suez_canal", [-0.70, -0.20], 0.90)],
    ("01_red_sea_suez_crisis", "LNG THROUGH THE RED SEA: ZERO"):
        [("unit_lng_carrier_docu", "chokepoint:bab_el_mandeb", [0.68, -0.20], 0.90)],
    ("01_red_sea_suez_crisis", "CAPE OF GOOD HOPE: 9.3 MILLION"):
        [("unit_oil_tanker_docu", "chokepoint:cape_of_good_hope", [-0.70, -0.25], 0.90)],
    ("01_red_sea_suez_crisis", "+7,600 KM — 12 MORE DAYS"):
        [("unit_oil_tanker_docu", "place:ras_tanura", [0.62, -0.22], 0.85)],
    ("01_red_sea_suez_crisis", "30% OF LAST YEAR'S TRAFFIC"):
        [("unit_container_ship_docu", "chokepoint:suez_canal", [0.70, -0.20], 0.90)],
    # -------------------------------------------------------------- Hormuz
    ("02_strait_of_hormuz_chokepoint", "HORMUZ — 21 MILES WIDE"):
        [("unit_oil_tanker_docu", "chokepoint:hormuz", [0.70, -0.18], 0.90)],
    ("02_strait_of_hormuz_chokepoint", "11 KM OF USABLE WATER"):
        [("unit_container_ship_docu", "chokepoint:hormuz", [-0.70, -0.15], 0.90)],
    ("02_strait_of_hormuz_chokepoint", "BYPASS: 3.5–5.5 MILLION b/d"):
        [("unit_oil_tanker_docu", "place:yanbu", [0.60, -0.22], 0.85)],
    ("02_strait_of_hormuz_chokepoint", "LNG: 11.4 BILLION ft³ A DAY"):
        [("unit_lng_carrier_docu", "chokepoint:hormuz", [-0.68, -0.18], 0.90)],
    ("02_strait_of_hormuz_chokepoint", "ONE YEAR, TWO PUBLISHED VALUES"):
        [("unit_oil_tanker_docu", "chokepoint:hormuz", [0.65, -0.18], 0.85)],
    # -------------------------------------------------------------- Taiwan
    ("03_taiwan_strait_chips_chain", "A LINE DRAWN IN 1955"):
        [("unit_fighter_docu", "chokepoint:taiwan_strait", [0.60, 0.25], 0.80)],
    ("03_taiwan_strait_chips_chain", "THE CENTRE OF THE FIRST CHAIN"):
        [("unit_carrier_docu", "chokepoint:taiwan_strait", [-0.80, -0.20], 0.85)],
    ("03_taiwan_strait_chips_chain", "126 KM AND 92% — ONE MAP"):
        [("unit_container_ship_docu", "chokepoint:taiwan_strait", [0.70, -0.20], 0.85)],
    ("03_taiwan_strait_chips_chain", "WHAT IS ACTUALLY AT RISK?"):
        [("unit_fighter_docu", "chokepoint:taiwan_strait", [-0.60, 0.25], 0.80)],
    # 반도체 3컷 — 2026-11-23 팩(unit_euv_lithography·unit_semiconductor_fab)으로 GAPS에서 이동.
    # 92% 생산능력 = 그 능력을 만드는 노광 장비, 70.2% 점유 = 회사의 팹 단지, 74% 매출 =
    # 다시 첨단 공정 장비. 세 컷 모두 신주(HSINCHU)에 앵커하고 좌우로 오프셋을 갈랐다.
    ("03_taiwan_strait_chips_chain", "92% OF SUB-10NM CAPACITY"):
        [("unit_euv_lithography_docu", "place:hsinchu", [0.55, -0.35], 0.90)],
    ("03_taiwan_strait_chips_chain", "TSMC: 70.2% OF FOUNDRY"):
        [("unit_semiconductor_fab_docu", "place:hsinchu", [-0.60, -0.35], 0.92)],
    ("03_taiwan_strait_chips_chain", "74% OF REVENUE BELOW 7NM"):
        [("unit_euv_lithography_docu", "place:hsinchu", [0.62, -0.32], 0.86)],
    # ------------------------------------------------------------- Ukraine
    ("04_ukraine_drone_missile_warfare", "4,800 KM² IN 2025 — 0.8%"):
        [("unit_artillery_mlrs_docu", "hotspot:ukraine_front", [0.70, -0.35], 0.90)],
    ("04_ukraine_drone_missile_warfare", "56,700 STRIKES, 4× LAST YEAR"):
        [("unit_fpv_drone_docu", "hotspot:ukraine_front", [0.55, 0.25], 0.80)],
    ("04_ukraine_drone_missile_warfare", "810 DRONES IN ONE NIGHT"):
        [("unit_fpv_drone_docu", "hotspot:ukraine_front", [-0.55, 0.25], 0.80)],
    ("04_ukraine_drone_missile_warfare", "19–20% OF THE COUNTRY"):
        [("unit_armor_docu", "hotspot:ukraine_front", [0.60, -0.35], 0.90)],
    ("04_ukraine_drone_missile_warfare", "THE LAND DIDN'T MOVE"):
        [("unit_armor_docu", "hotspot:ukraine_front", [-0.60, -0.35], 0.90)],
    # ----------------------------------------------------------- Black Sea
    ("05_black_sea_grain_corridor", "KERCH — THE AZOV GATE"):
        [("unit_container_ship_docu", "chokepoint:kerch_strait", [0.65, -0.20], 0.85)],
    ("05_black_sea_grain_corridor", "AZOV PORTS OUT OF THE CORRIDOR"):
        [("unit_container_ship_docu", "place:mariupol", [-0.60, -0.20], 0.85)],
    ("05_black_sea_grain_corridor", "0.9 KM OF DOOR"):
        [("unit_container_ship_docu", "chokepoint:turkish_straits", [0.60, -0.15], 0.80)],
    ("05_black_sea_grain_corridor", "56 COUNTRIES ON THE OTHER END"):
        [("unit_container_ship_docu", "chokepoint:turkish_straits", [-0.60, -0.15], 0.80)],
    ("05_black_sea_grain_corridor", "WHO CONTROLS THE DOOR?"):
        [("unit_container_ship_docu", "chokepoint:kerch_strait", [0.60, -0.20], 0.80)],
    # ------------------------------------------------------------- Malacca
    ("06_malacca_strait_chokepoint", "22.5 MILLION b/d IN 2024"):
        [("unit_oil_tanker_docu", "chokepoint:malacca", [0.70, -0.18], 0.85)],
    ("06_malacca_strait_chokepoint", "23.2 MILLION b/d IN 1H25"):
        [("unit_oil_tanker_docu", "chokepoint:malacca", [-0.70, -0.18], 0.85)],
    ("06_malacca_strait_chokepoint", "SINGAPORE STRAIT — THE SAME 2.7 KM"):
        [("unit_container_ship_docu", "chokepoint:singapore_strait", [0.65, -0.10], 0.85)],
    ("06_malacca_strait_chokepoint", "GULF OIL, ONE WAY EAST"):
        [("unit_oil_tanker_docu", "port:gulf_to_east_asia/hong_kong", [-0.62, -0.20], 0.80)],
    ("06_malacca_strait_chokepoint", "SUNDA TOO SHALLOW, LOMBOK DEEP"):
        [("unit_oil_tanker_docu", "chokepoint:sunda_strait", [0.60, -0.18], 0.80)],
    ("06_malacca_strait_chokepoint", "SHORTEST OR NARROWEST?"):
        [("unit_container_ship_docu", "chokepoint:singapore_strait", [-0.65, -0.10], 0.85)],
}

# cuts that stay empty, and why. The validator requires every empty cut to be listed.
GAPS = {
    ("02_strait_of_hormuz_chokepoint", "WHAT HAPPENS IF IT CLOSES?"):
        "가정 컷 — 무기 배치 이미지를 넣으면 시나리오가 사실처럼 읽힌다. 유닛 없이 숫자만",
}
