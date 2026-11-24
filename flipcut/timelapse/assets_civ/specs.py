#!/usr/bin/env python3
"""FlipCut · Civilization-style asset bank — master spec ("tabletop ecosystem").

Every asset is one image-generation call on a flat magenta key, matted by
normalize.py into a 512×512 RGBA sprite with a recorded ground anchor.

The style block below is identical for every prompt: that is what makes 50
separately generated pieces read as ONE hand-painted tabletop set.

Fields: id, era, category, fit-px (longest side on the 512 canvas), Korean
label, prompt subject.  era ∈ ancient | medieval | modern | future | universal
category ∈ military | civilian | figure | naval_trade | city | marker | fx
"""
from __future__ import annotations

# --- the single style sentence every asset shares -------------------------
STYLE = (
    "hand-painted 3D tabletop strategy board-game miniature piece, "
    "chunky slightly stylized proportions like a Civilization VI game piece, "
    "3/4 isometric top-down view, warm matte paint, aged bronze and gold accents, "
    "muted earthy palette, crisp clean silhouette, soft studio key light from the upper left, "
    "isolated single object, whole object fully inside the frame with a small margin, "
    "no scenery, no ground plane, no cast shadow, "
    "flat solid magenta #FF00FF background, no text, no letters, no watermark"
)

SPECS = [
    # =========================================================== ANCIENT
    # ---------------------------------------------------------- military
    ("unit_army_egypt", "ancient", "military", 404, "이집트 전차부대",
     "an Ancient Egyptian war chariot pulled by two horses with a bare-chested pharaoh "
     "spearman holding a long spear and a round shield, blue and gold livery"),
    ("unit_army_assyria_babylon", "ancient", "military", 400, "아시리아·바빌론 중보병",
     "two Mesopotamian heavy infantrymen in iron scale armour with pointed bronze helmets, "
     "tall curved wicker shields, a slung bow and a spear, long braided beards"),
    ("unit_army_persia", "ancient", "military", 400, "페르시아 불사조 부대",
     "two Achaemenid Persian Immortals in ceremonial robes with wicker shields, "
     "spears and short bows, patterned trousers and a tall mitre cap"),
    ("unit_army_rome", "ancient", "military", 400, "로마 군단병",
     "three Roman legionaries in lorica segmentata with crested helmets, "
     "large curved scutum shields bearing a golden eagle wing, drawn gladius and pilum"),
    ("unit_army_macedon", "ancient", "military", 400, "마케도니아 팔랑크스",
     "two Macedonian phalangites with very long sarissa pikes, small round shields and "
     "bronze Phrygian helmets, a royal purple cloak on one of them"),
    # ---------------------------------------------------------- civilian
    ("unit_people_exodus", "ancient", "civilian", 400, "출애굽 이주민 무리",
     "a small group of ancient Hebrew travellers on the move: an old man with a staff, "
     "a woman carrying a bundle on her head, a child, a goat and a rolled tent, "
     "dusty linen robes, warm ochre"),
    ("unit_builders", "ancient", "civilian", 396, "성벽 건축자",
     "two ancient masons carrying a wooden yoke with a cut stone block, "
     "one with a chisel and mallet, a short ladder leaning at the side, "
     "leather aprons and dusty sandals"),
    ("unit_workers_harvest", "ancient", "civilian", 390, "농부·수확꾼",
     "two ancient farmers with sickles and a woven basket of wheat sheaves, "
     "a water jar and a hoe, simple linen tunics and head cloths"),
    # ---------------------------------------------------------- figures
    ("unit_apostle_paul", "ancient", "figure", 404, "사도 바울",
     "a travelling apostle figure in a long ochre cloak with a walking staff and a rolled "
     "parchment scroll at his belt, sandals, sparse beard, a subtle warm gold rim light "
     "on his shoulders"),
    ("unit_figure_prophet_king", "ancient", "figure", 404, "왕·선지자",
     "an ancient Near-Eastern king in a deep crimson robe with a gold crown, "
     "an anointed horn and a sceptre in one hand, a scroll in the other, "
     "long beard and a jewelled pectoral"),
    ("unit_jesus_ministry", "ancient", "figure", 404, "예수 공생애",
     "a gentle radiant traveller in a cream robe with a pale blue mantle, "
     "open welcoming hand, a soft warm halo glow behind the head, "
     "barefoot, calm expression, muted gold light"),
    ("unit_figure_moses", "ancient", "figure", 404, "모세",
     "an ancient prophet with a long white beard holding two stone tablets and "
     "a wooden staff, flowing earth-toned robe with a belt, dust of the desert"),
    # ---------------------------------------------------------- naval_trade
    ("unit_ship_galley", "ancient", "naval_trade", 450, "고대 갤리선",
     "an ancient Mediterranean trireme war galley with a single square sail, "
     "two rows of oars, a bronze ram at the bow and a curved stern ornament, "
     "painted red and ochre hull"),
    ("unit_ship_merchant", "ancient", "naval_trade", 450, "로마·페니키아 상선",
     "a broad Roman-Hellenistic merchant sailing ship with a square sail, "
     "a curved stern, deck cargo of clay amphorae and rope coils, "
     "warm terracotta and cream"),
    ("unit_caravan_camel", "ancient", "naval_trade", 450, "낙타 대상",
     "a caravan of two loaded dromedary camels in single file with spice bales, "
     "saddlebags and rolled carpets, led by a robed trader with a staff, "
     "desert ochre and faded indigo"),
    # ---------------------------------------------------------- markers
    ("marker_temple_jerusalem", "ancient", "marker", 330, "예루살렘 성전",
     "a miniature Second Temple sanctuary: a white limestone temple with a gold-crowned "
     "facade on a raised stone platform with a low surrounding wall"),
    ("marker_temple_solomon", "ancient", "marker", 330, "솔로몬 성전",
     "a miniature First Temple complex: a cedar-roofed sanctuary with two tall bronze "
     "pillars at the entrance, a stone altar with a small fire, and colonnaded courts"),
    ("marker_church_beacon", "ancient", "marker", 320, "초대 교회·선교 거점",
     "a miniature early house-church of rough stone with a small bell gable and a "
     "warm glowing gold cross above the door"),
    ("marker_church_basilica", "ancient", "marker", 330, "초대교회 바실리카",
     "a miniature early Christian basilica with a colonnaded porch, a timber roof and "
     "a rounded apse, pale stone with a warm gold cross"),
    ("marker_fortress_siege", "ancient", "marker", 340, "성채·공성",
     "a miniature ancient stone fortress: a square citadel with crenellated towers, "
     "a gatehouse and a strip of city wall on a rocky mound"),
    ("marker_clash_battle", "universal", "marker", 310, "교전 표식",
     "two crossed ancient bronze swords with leather-wrapped grips and a small round "
     "shield behind them, mounted as a battle emblem"),
    ("marker_crown_kingdom", "universal", "marker", 300, "왕조·왕관",
     "an ancient royal crown of gold with inset garnets and a small bronze band, "
     "floating slightly tilted as a dynasty emblem"),
    ("marker_scroll_treaty", "universal", "marker", 300, "조약·봉인 문서",
     "a rolled parchment scroll with a red wax seal and a hanging silk ribbon, "
     "aged cream paper and dark wood ends"),
    ("marker_scroll_decree", "universal", "marker", 300, "칙령·키루스 실린더",
     "a small clay cylinder decree with cuneiform bands and a broken corner, "
     "resting on a dark stone base, terracotta clay"),
    ("marker_harbor_port", "ancient", "marker", 350, "항구·등대",
     "a miniature ancient Mediterranean harbour: a stone quay with mooring rings, "
     "a tall lighthouse tower with a fire brazier on top, and a small moored boat"),
    # ---------------------------------------------------------- cities
    ("city_ancient_levant", "ancient", "city", 452, "레반트 성벽 도시",
     "a miniature walled Levantine hill city: pale limestone walls with square towers, "
     "clustered flat-roofed stone houses and a small citadel, olive tree at the gate"),
    ("city_mesopotamia_ziggurat", "ancient", "city", 452, "메소포타미아 지구라트 도시",
     "a miniature Mesopotamian mudbrick city with a great stepped ziggurat of "
     "blue-glazed brick and a vaulted Ishtar-style gate, flat roofs and palm trees"),
    ("city_egypt_pyramid", "ancient", "city", 452, "이집트 피라미드 도시",
     "a miniature Nile city with two limestone pyramids, a tall obelisk and a low "
     "temple with pylon gate beside a strip of river reeds"),
    ("city_classical_rome", "ancient", "city", 452, "로마 고전 도시",
     "a miniature Greco-Roman city: a colonnaded forum temple with a red tiled roof, "
     "a curved amphitheatre and a short arcade of aqueduct arches"),

    # =========================================================== MEDIEVAL
    ("unit_army_medieval", "medieval", "military", 404, "중세 기사·할버드병",
     "a medieval European knight on foot in plate armour with a heater shield and a halberd, "
     "a surcoat with a red cross, warm steel and gold"),
    ("unit_settler_wagon", "medieval", "civilian", 412, "개척자 마차",
     "a pioneer covered wagon with a cream canvas bonnet drawn by two oxen, "
     "a crate and a barrel strapped to the side, weathered wood and brass"),
    ("unit_army_hussar", "medieval", "military", 404, "폴란드 후사르",
     "a Polish winged hussar cavalryman on a barded horse with leopard pelt, "
     "a long lance with a pennant and feathered wings on his back, "
     "crimson and gold armour"),
    ("unit_ship_caravel", "medieval", "naval_trade", 450, "캐러벨 탐험선",
     "a Renaissance caravel with three masts, a large square mainsail and lateen sails, "
     "a raised stern castle, coiled ropes and a small pennant, warm oak and cream sails"),
    ("city_medieval_castle", "medieval", "city", 452, "중세 성",
     "a miniature medieval European castle: a tall stone keep with crenellations, "
     "curtain walls with round towers, a gatehouse and two hanging banners"),
    ("marker_cathedral_gothic", "medieval", "marker", 340, "고딕 성당",
     "a miniature gothic cathedral with two tall spires, a rose window and flying "
     "buttresses, pale stone with warm gold window light"),

    # ============================================================ MODERN
    ("unit_army_modern", "modern", "military", 420, "현대 기갑부대",
     "a modern main battle tank in desert camouflage with two infantry soldiers in "
     "helmets and body armour walking beside it, stowed packs and an antenna"),
    ("unit_army_ww2", "modern", "military", 396, "20세기 보병",
     "two 1940s infantry soldiers in greatcoats and steel helmets with bolt-action rifles, "
     "a small rolled pack and a light machine-gun tripod, desaturated olive and khaki"),
    ("unit_air_fighter", "modern", "military", 460, "현대 전투기 편대",
     "a formation of two modern stealth fighter jets in grey low-visibility paint, "
     "swept delta wings and twin tail fins, flying as a pair"),
    ("unit_ship_carrier", "modern", "naval_trade", 470, "항공모함",
     "a modern aircraft carrier with a flat angled flight deck, an island superstructure "
     "and two parked jet fighters, haze-grey hull"),
    ("unit_ship_container", "modern", "naval_trade", 470, "컨테이너 화물선",
     "a modern container cargo ship loaded with neat stacks of red, blue, green and "
     "orange shipping containers and a white bridge tower"),
    ("unit_refugee_column", "modern", "civilian", 404, "난민 행렬",
     "a column of 1940s refugees on the move: a woman with a suitcase, an old man "
     "with a bundle, a child, and a handcart piled with household goods, "
     "grey-brown wool coats and worn boots"),
    ("marker_border_checkpoint", "modern", "marker", 340, "국경 검문소",
     "a miniature modern border checkpoint: a striped barrier gate beside a small "
     "concrete guard booth with a watchtower and a coil of razor wire"),
    ("city_modern_skyline", "modern", "city", 452, "현대 스카이라인",
     "a miniature modern metropolis of glass skyscrapers with a tapered tower, "
     "rooftop gardens and a lit plaza, cool glass with warm window light"),
    ("marker_radar_defense", "modern", "marker", 330, "방공 레이더",
     "a miniature air-defence site: a rotating radar dish on a truck bed beside a "
     "boxy missile launcher raised at an angle, military green and grey"),

    # ============================================================ FUTURE
    ("unit_future_drone", "future", "military", 420, "자율 드론 편대",
     "a miniature swarm of autonomous tactical quadcopter drones, one larger command "
     "drone and three smaller ones in formation, gunmetal and glowing cyan accents"),
    ("unit_future_satellite", "future", "military", 440, "정찰 위성",
     "a miniature orbital reconnaissance satellite with two gold solar-panel wings, "
     "a white cylindrical body and a dish antenna, slight orbital tilt"),
    ("marker_spaceport_rocket", "future", "marker", 420, "우주발사대",
     "a miniature rocket launch pad: a tall white launch vehicle on a flame trench "
     "with a steel service gantry and a small fuel tank, warm floodlights"),
    ("marker_datacenter_node", "future", "marker", 330, "AI 데이터센터",
     "a miniature data-centre node: a dark stack of server racks with glowing cyan "
     "and amber indicator lights and a coil of thick cable, in a low tech crate"),
    ("unit_future_colonist", "future", "civilian", 400, "미래 개척자",
     "two futuristic colonists in soft white pressure suits with clear helmets "
     "carrying a supply crate and a seed canister, warm gold visor glow"),
    ("unit_ship_future_freighter", "future", "naval_trade", 460, "미래 자율 화물선",
     "a sleek autonomous cargo freighter with a flat deck of sealed modular "
     "containers, a solar-sail wing on the stern and glowing cyan running lights"),
    ("city_future_arcology", "future", "city", 452, "미래 아콜로지",
     "a miniature futuristic arcology city: a sleek spiral spire city inside a "
     "transparent eco-dome with terraced gardens and a ring transit line, "
     "white ceramic and warm gold with cyan light"),
    ("unit_future_mech", "future", "military", 430, "미래 워커",
     "a miniature bipedal walker mech with heavy armoured legs, a compact cockpit "
     "and shoulder-mounted cannon, sand-grey armour with amber lights"),

    # ========================================================== UNIVERSAL FX
    ("fx_siege_fire_smoke", "universal", "fx", 360, "공성 화재·연기",
     "a stylized tabletop fire effect: several chunky orange-and-gold flames with a "
     "curling grey-brown smoke plume rising, matte painted toy-like look"),
    ("fx_clash_explosion", "universal", "fx", 340, "교전 폭발",
     "a stylized circular battle impact burst: a chunky warm gold and amber starburst "
     "with a small dust ring, matte painted toy-like look"),
    ("fx_gold_route_node", "universal", "fx", 320, "무역 거점",
     "a small trade node: a neat stack of gold coins, a small open spice chest and "
     "two rolled silk bolts, warm gold and deep red"),
    ("fx_cyber_route_node", "future", "fx", 320, "데이터 거점",
     "a small futuristic network node: a glass cube over a glowing cyan circuit plate "
     "with amber light dots, matte toy-like look"),
    ("prop_olive_palm_cluster", "universal", "fx", 340, "팔레스타인 수목",
     "a miniature cluster of two date palms and one gnarled olive tree with a small "
     "rock, matte painted tabletop terrain piece"),
    ("prop_mountain_pass", "universal", "fx", 340, "산길 관문",
     "a miniature rocky mountain pass: two weathered stone cliff faces with a narrow "
     "stair path and a small wooden watchtower on the ridge"),
    ("prop_ruins_columns", "universal", "fx", 320, "폐허 기둥",
     "a miniature ruin of three broken classical columns with fallen capitals and "
     "rubble, dust-grey marble with warm sand"),
    ("prop_obelisk_altar", "universal", "fx", 330, "오벨리스크·제단",
     "a miniature ancient stone altar with a carved bull relief beside a slender "
     "sandstone obelisk with a gold cap"),
]

BY_ID = {s[0]: s for s in SPECS}
CATS = {}
ERAS = {}
for _s in SPECS:
    CATS.setdefault(_s[2], []).append(_s[0])
    ERAS.setdefault(_s[1], []).append(_s[0])

# faction accents used across the films (Civ-style player colours)
FACTIONS = {
    "egypt": (214, 168, 82),
    "assyria": (176, 212, 240),
    "babylon": (126, 170, 248),
    "persia": (180, 96, 138),
    "rome": (206, 132, 108),
    "macedon": (150, 186, 132),
    "israel": (238, 208, 128),
    "church": (246, 208, 130),
    "medieval": (196, 92, 84),
    "poland": (206, 116, 128),
    "modern": (150, 164, 176),
    "future": (120, 216, 224),
    "trade": (226, 176, 96),
}

# faction palette deep/wash tones for the base rings
FACTION_RAMP = {
    "egypt": ((34, 28, 16), (86, 70, 40)),
    "assyria": ((24, 30, 36), (60, 74, 92)),
    "babylon": ((18, 24, 46), (48, 62, 108)),
    "persia": ((36, 18, 28), (92, 48, 70)),
    "rome": ((40, 22, 18), (100, 58, 46)),
    "macedon": ((24, 32, 22), (66, 86, 58)),
    "israel": ((40, 32, 16), (104, 84, 42)),
    "church": ((40, 32, 16), (108, 86, 44)),
    "medieval": ((40, 16, 16), (104, 46, 42)),
    "poland": ((40, 20, 24), (104, 54, 60)),
    "modern": ((22, 26, 30), (66, 74, 84)),
    "future": ((14, 30, 34), (44, 84, 92)),
    "trade": ((40, 30, 14), (104, 80, 38)),
}

RING_STYLE = {
    "military": dict(rx=0.34, ry=0.30, scale=1.0),
    "civilian": dict(rx=0.30, ry=0.28, scale=0.92),
    "figure": dict(rx=0.26, ry=0.26, scale=0.88),
    "naval_trade": dict(rx=0.36, ry=0.26, scale=0.95),
    "city": dict(rx=0.40, ry=0.30, scale=1.0),
    "marker": dict(rx=0.30, ry=0.28, scale=0.85),
    "fx": dict(rx=0.26, ry=0.24, scale=0.80),
}
