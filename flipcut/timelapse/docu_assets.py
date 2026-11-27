#!/usr/bin/env python3
"""FlipCut · documentary (실사 다큐) asset bank — pedestal-free unit sprites.

Reuses the civ bank's matte/resize core (`assets_civ/normalize.py`) so the two
banks share one colour-bleed matte and one 512 canvas convention.  What changes
is the *spec*: prompts are photoreal documentary (real anatomy / weapon
proportions, matte iron·cloth·leather·wood, muted palette, no gold trim), and
every piece is forbidden a display base — no plinth, no ring, no pole, no
flagpole — so the sheet module can stand it on satellite terrain with only a
contact shadow (`docu_sheet.unit()`).

  python3 docu_assets.py                 # raw/*.png → assets_docu/*.png + manifest.json
  python3 docu_assets.py --id unit_x     # one piece
  python3 docu_assets.py --check         # QC only, no write

Manifest mirrors `assets_civ/manifest.json` (id/era/category/fit/ko/file/bbox/
anchor/foot/prompt/qc) so both banks read the same way; this bank adds
`figure_h` (height of the drawn ink, i.e. one soldier's scale on the canvas)
and `base=0` to declare the pedestal-free contract.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "assets_civ"))

from normalize import matte, clean_resize  # noqa: E402

RAW = HERE / "assets_docu" / "raw"
OUT = HERE / "assets_docu"
MANIFEST = OUT / "manifest.json"
CANVAS, GROUND_Y, GROUND_X, FOOT_MARGIN = 512, 488, 256, 10

# ---------------------------------------------------------------- style block
STYLE = (
    "photorealistic documentary still, realistic human and machine proportions, "
    "matte materials (iron, cloth, leather, wood, weathered paint), "
    "muted desaturated natural palette, no glossy highlights, no gold ornament, "
    "soft even daylight from slightly above, crisp fine detail, "
    "isolated single subject with a small margin inside the frame, "
    "flat solid magenta #FF00FF background, no text, no letters, no watermark, "
    "no border, no display base, no pedestal, no plinth, no circular ring, "
    "no stand, no pole, no flagpole, no scenery, no ground plane, no cast shadow"
)
AIR = (" no support structure, no pylon, no strings, flying unsupported,")

SPECS = [
    # ============================================================== ANCIENT
    ("unit_assyria_docu", "ancient", "military", 452, "아시리아 중보병(3인 대열)",
     "three Assyrian heavy infantrymen of the 8th century BC marching in a loose file, "
     "iron scale armour, tall pointed bronze helmets, tall curved wicker shields, "
     "ash-wood spears, braided black beards, dusty sandals, both feet flat on the ground"),
    ("unit_babylon_docu", "ancient", "military", 452, "신바빌로니아 왕실 군단(3인 대열)",
     "three Neo-Babylonian royal guardsmen of the 6th century BC marching in a loose file, "
     "deep lapis-lazuli blue dyed wool tunics under bronze scale armour, tall crested "
     "bronze helmets, round shields painted with a striding lion emblem, iron-tipped spears, "
     "full tightly curled black beards, worn leather shoes, both feet flat on the ground"),
    ("unit_persia_docu", "ancient", "military", 452, "페르시아 불사신(3인 대열)",
     "three Achaemenid Persian Immortals of the 5th century BC in a marching file, "
     "tall fluted felt caps, patterned Median robes over scale corselets, "
     "wicker shields, spears and short bows, trimmed beards, soft leather shoes on the ground"),
    ("unit_rome_legion_docu", "ancient", "military", 452, "로마 군단병(3인 대열)",
     "three Roman legionaries of the 1st century AD marching in file, lorica segmentata "
     "banded iron armour, imperial Gallic helmets with cheek guards, rectangular curved "
     "scutum shields, drawn pila, hobnailed caligae on packed earth"),
    ("unit_macedon_docu", "ancient", "military", 452, "마케도니아 팔랑크스(3인 대열)",
     "three Macedonian phalangites of the 4th century BC in a dense file, eighteen-foot "
     "sarissa pikes angled forward, small round bronze-faced shields, Phrygian helmets, "
     "short purple chlamys cloaks, greaves, sandals on the ground"),
    ("unit_egypt_chariot_docu", "ancient", "military", 470, "이집트 전차부대(2량)",
     "two ancient Egyptian two-man war chariots side by side, a driver and an archer with "
     "a composite bow in each, two matched horses per chariot, blue and red painted livery, "
     "six-spoked wheels, leather harness, wheels and hooves resting on the ground"),
    ("unit_exodus_docu", "ancient", "civilian", 452, "출애굽 이주민 무리",
     "a small group of ancient Israelite migrants on the move: a bearded old man leaning on "
     "a staff, a woman carrying a bundle on her head, a boy leading a goat, rolled tent "
     "cloth and a clay water jar, dusty undyed linen, sandals on the ground"),
    ("unit_builders_docu", "ancient", "civilian", 452, "성벽 건축자",
     "three ancient masons carrying a rough-cut limestone block on a wooden shoulder yoke, "
     "one holds a chisel and mallet, coiled rope at the belt, leather aprons, dust, "
     "sandals on the ground"),
    ("unit_harvest_docu", "ancient", "civilian", 452, "농부·수확꾼",
     "three ancient farmers harvesting ripe wheat with iron sickles, sheaves bound with "
     "straw, a woven basket and a clay water jar, linen tunics and head cloths, bare feet "
     "and sandals on the ground"),
    ("unit_apostle_docu", "ancient", "figure", 452, "사도·순례자(2인)",
     "two first-century apostles walking as pilgrims, plain undyed wool cloaks, a walking "
     "staff and a rolled parchment scroll, worn sandals, one grey-bearded and one younger, "
     "feet flat on the ground"),
    ("unit_prophet_docu", "ancient", "figure", 452, "왕·선지자",
     "an ancient Israelite king in a long embroidered robe with a plain gold band crown "
     "standing beside a prophet in a rough camel-hair mantle holding a staff and scroll, "
     "both bare-headed or simply wrapped, feet flat on the ground"),
    ("unit_galley_docu", "ancient", "naval_trade", 470, "고대 갤리선",
     "an ancient Greek trireme warship seen from a three-quarter elevated angle, long "
     "narrow wooden hull with a bronze ram, a single furled square sail on the mast, "
     "two banks of oars along the side, weathered planking and rope, no water, no wake"),
    ("unit_merchant_ship_docu", "ancient", "naval_trade", 470, "로마·페니키아 상선",
     "a Roman-era merchant sailing ship seen from a three-quarter elevated angle, broad "
     "round-hulled wooden freighter, one square sail partly set, steering oar, stacked "
     "amphorae and crates lashed on deck, patched sailcloth, no water, no wake"),
    ("unit_camel_caravan_docu", "ancient", "naval_trade", 470, "낙타 상단",
     "a trade caravan of three loaded dromedary camels with packed bales and waterskins, "
     "two robed drivers walking with a rope halter, desert-weathered cloth, hooves on "
     "the ground"),
    # ============================================================= MEDIEVAL
    ("unit_knights_docu", "medieval", "military", 470, "중세 기사·기병(3기 열)",
     "three medieval knights on horseback riding in a column, mail hauberk and early plate "
     "armour, flat-topped great helms, kite shields, upright lances, caparisoned horses, "
     "hooves on the ground"),
    ("unit_hussar_docu", "medieval", "military", 470, "폴란드 후사르(3기 열)",
     "three Polish winged hussars of the 17th century riding in a column, feathered wings "
     "on the back, leopard and tiger skins over steel half-armour, long hollow lances, "
     "bridle with leopard pelt, hooves on the ground"),
    ("unit_caravel_docu", "medieval", "naval_trade", 470, "캐러벨 범선",
     "a sixteenth-century caravel seen from a three-quarter elevated angle, two masts with "
     "partly set square sails and a lateen mizzen, weathered planked hull, coiled ropes, "
     "no water, no wake"),
    # ============================================================== MODERN
    ("unit_infantry_docu", "modern", "military", 452, "현대 보병 분대(3인 대열)",
     "three modern infantrymen in a file, olive and tan combat uniforms, kevlar helmets "
     "with night-vision mounts, plate carriers, assault rifles at low ready, dusty boots "
     "flat on the ground"),
    ("unit_armor_docu", "modern", "military", 470, "현대 기갑부대(3량 종대)",
     "three modern main battle tanks in a column seen from a three-quarter elevated angle, "
     "dusty tan and green camouflage, worn tracks and stowage boxes, thermal sight hoods, "
     "tracks resting on the ground"),
    ("unit_fighter_docu", "modern", "military", 470, "현대 전투기 편대(3기)",
     "three modern multirole fighter jets in a tight echelon formation banking slightly, "
     "seen from a three-quarter high angle, matte grey-green camouflage with weathered "
     "panel lines, external fuel tanks and wingtip missiles"),
    ("unit_helicopter_docu", "modern", "military", 470, "공격헬기 편대(3기)",
     "three modern attack helicopters in a low staggered formation, matte dark olive "
     "camouflage, stub wings with rocket pods, four-blade rotors, sensor turret under "
     "the nose"),
    ("marker_radar_docu", "modern", "marker", 460, "방공 레이더 기지",
     "a modern air-defence radar site: a heavy military truck carrying a large rotating "
     "planar array radar, its outrigger legs lowered, sandbags and cable drums beside it, "
     "matte military green, tyres on the ground"),
    ("unit_carrier_docu", "modern", "naval_trade", 470, "항공모함",
     "a modern nuclear aircraft carrier seen from a three-quarter elevated angle, flat "
     "flight deck with parked fighters and helicopters, island superstructure with radar "
     "masts, weathered grey non-skid deck, no water, no wake"),
    ("unit_container_ship_docu", "modern", "naval_trade", 470, "컨테이너 화물선",
     "a large modern container ship seen from a three-quarter elevated angle, hull loaded "
     "with stacked colour-faded containers, white accommodation block aft, funnel and "
     "radar mast, rust streaks, no water, no wake"),
    ("unit_refugee_docu", "modern", "civilian", 452, "난민 행렬",
     "a column of displaced people walking: a father with a bundle on his shoulder, a "
     "mother holding a child's hand, an elderly man with a stick, a boy pulling a "
     "two-wheeled handcart, worn jackets and headscarves, dusty shoes on the ground"),
    # ============================================================== FUTURE
    ("unit_satellite_docu", "future", "military", 460, "정찰 위성",
     "a modern reconnaissance satellite seen from a three-quarter angle, matt white "
     "thermal-blanket body, dark blue-black solar arrays on their booms, a steerable dish "
     "antenna and a small thruster cluster, in space"),
    ("unit_drone_docu", "future", "military", 470, "무인 정찰기 편대(3기)",
     "three unmanned reconnaissance aircraft (long-winged propeller drones with a satcom "
     "bulge and an underwing sensor ball) flying in a staggered formation, matte grey "
     "composite skin, weathered panel lines"),
    ("marker_spaceport_docu", "future", "marker", 460, "우주발사대",
     "a space launch complex seen from a three-quarter elevated angle: a stainless steel "
     "launch vehicle standing on its launch mount beside a red lattice service tower, "
     "concrete apron with a water tower and cable trays, weathered metal, no sky, no scenery"),
    # ================================== BIBLE · OLD TESTAMENT (창세기~말라기)
    ("unit_patriarch_shepherd_docu", "ancient", "civilian", 452, "족장·양떼 목자 무리",
     "three ancient Canaanite patriarchal nomads of the second millennium BC: a bearded "
     "elder in a wrapped head cloth and long striped wool robe leaning on a shepherd's "
     "staff, a younger man with a lamb across his shoulders, a woman leading a goat on a "
     "rope, a rolled goat-hair tent bundle and a leather waterskin at their feet, dusty "
     "sandals and bare feet flat on the ground"),
    ("unit_ark_covenant_docu", "ancient", "figure", 452, "언약궤 행렬(레위 제사장 4인)",
     "four Levite priests in plain white linen tunics seen from the side, carrying the Ark "
     "of the Covenant on two long acacia-wood poles across their shoulders, the ark a plain "
     "rectangular acacia chest with a flat gold lid and two hammered gold cherub figures "
     "facing each other with spread wings, one older priest walking ahead, dusty bare feet "
     "flat on the ground"),
    ("unit_israelite_army_docu", "ancient", "military", 452, "고대 이스라엘 전사 3인 대열",
     "three ancient Israelite warriors of the Davidic kingdom standing in a file, plain "
     "conical bronze helmets, quilted linen and leather scale corselets, small round wooden "
     "shields with bronze studs, short iron-tipped spears and a sling, curled black beards, "
     "undyed tunics with a single faded red stripe, leather sandals flat on the ground; "
     "clearly distinct from Assyrian and Babylonian soldiers, no tall pointed helmet, no "
     "wicker shield, no braided beard"),
    ("landmark_tabernacle_docu", "ancient", "landmark", 460, "광야 성막(회막)",
     "the wilderness Tabernacle of Moses seen from a three-quarter elevated angle: a long "
     "rectangular tent shrine of layered goat-hair curtains over a gilded wooden frame, a "
     "fine linen screen wall enclosing a rectangular courtyard, a bronze altar and a bronze "
     "basin standing in the court, an entrance curtain of blue, purple and scarlet yarn, "
     "wooden posts and guy ropes, no flag; the courtyard posts and curtain walls stand "
     "directly on the ground"),
    ("landmark_temple_docu", "ancient", "landmark", 460, "예루살렘 성전",
     "the Jerusalem Temple on Mount Moriah seen from a three-quarter elevated angle: a "
     "massive ashlar limestone platform with a retaining wall, a broad facade of pale "
     "dressed stone with a tall pillared entrance porch, cedar-roofed side chambers, a wide "
     "monumental stairway and a low parapet, warm weathered limestone, no gold glare, no "
     "flag, no people; the platform's own retaining wall meets the ground"),
    ("landmark_walled_city_docu", "ancient", "landmark", 470, "고대 성곽 도시(여리고·사마리아)",
     "an ancient walled hill city of the Levant seen from a three-quarter elevated angle: a "
     "thick rubble-and-ashlar city wall with a battered glacis slope, a projecting square "
     "gate tower with a dark arched gate, a few flat-roofed stone houses showing above the "
     "wall, a rock-cut cistern mouth outside the gate, sun-bleached limestone and mud brick, "
     "no flag, no people, no siege equipment; the wall's foundation meets the ground"),
    # ================================== BIBLE · NEW TESTAMENT (마태~계시록)
    ("unit_disciples_docu", "ancient", "figure", 452, "갈릴리 제자 무리(4인)",
     "a small band of four first-century Galilean disciples walking together: two bearded "
     "fishermen in coarse undyed linen tunics with rope belts and a heavy work apron, a "
     "young man with a woven shoulder bag, an older man with a rolled prayer shawl over his "
     "shoulder, plain leather sandals, sun-weathered faces, a reed basket of flatbread and "
     "dried fish, feet flat on the ground; ordinary working men, not robed pilgrims with "
     "staffs, no halo, no halo ring"),
    ("unit_fishing_boat_docu", "ancient", "naval_trade", 470, "1세기 갈릴리 어선",
     "a first-century Galilean fishing boat seen from a three-quarter elevated angle: a "
     "small round-bellied wooden boat with clinker-style planking, a low mast with a furled "
     "square sail, oars shipped along the gunwales, a heap of woven cast net and a folded "
     "drag net with cork floats bundled inside the hull, coiled rope and a wooden bucket on "
     "the deck, weathered cedar planks, no water, no wake; nothing draped over the outside "
     "of the hull, not a warship, no ram, no sail set"),
    ("unit_roman_siege_docu", "ancient", "military", 470, "로마 공성 병기(발리스타·공병)",
     "a Roman siege train of the 1st century AD seen from a three-quarter elevated angle: a "
     "wooden torsion ballista on its timber frame with iron fittings and twisted sinew "
     "springs, a larger onager with its throwing arm cocked and a stone ball in the sling, "
     "three legionaries in lorica segmentata working the winch and stacking cut stones, a "
     "wicker siege mantlet and a coil of rope beside them, weathered timber and iron, "
     "wheels and hobnailed boots on the ground"),
    ("landmark_early_church_docu", "ancient", "landmark", 460, "초대교회·회당",
     "a small early Christian meeting hall of the first to second century seen from a "
     "three-quarter elevated angle: a plain rectangular mud-brick and rubble-stone house "
     "church with a flat roof and a narrow arched doorway, a simple walled courtyard with a "
     "stone bench and a clay water jar, one small round window, sun-baked plaster and "
     "weathered timber lintels, no cross emblem, no flag, no people; the walls meet the ground"),
    ("marker_epistle_scroll_docu", "ancient", "marker", 452, "고대 양피지 두루마리",
     "a thick rolled parchment scroll of the first century lying at a slight angle, one end "
     "unrolled into a gently curved sheet, tied with a thin leather cord, a cut reed pen and "
     "a small clay inkwell beside it, aged yellowed parchment with visible fibre and water "
     "stains, blank weathered surface with no writing, resting directly on the ground, no "
     "stand, no base, no book cover"),
    # ======================= WAR-THEATRE GAP FILL (2026-11-23, 6종)
    # 과거 전쟁·현대 지정학 12편에서 에셋 공백으로 비어 있던 컷을 채우는 6종.
    # spec 4개 열(era/category)은 docu_war 와 같은 관례를 따른다 — 군함은 naval,
    # 상선은 naval_trade.
    ("unit_carthage_docu", "ancient", "military", 452, "카르타고 보병·전투 코끼리 편성",
     "a Carthaginian field column of the Second Punic War: two Libyan spearmen in unbleached "
     "linen tunics with a narrow crimson hem and simple conical bronze helmets, small round "
     "shields with a plain bronze boss and iron-tipped spears, walking beside one African "
     "war elephant that carries a plain wooden howdah with two crew and a mahout on its neck, "
     "weathered leather harness and rope girths, dusty hide and ochre cloth, both men's feet "
     "and the elephant's feet flat on the ground"),
    ("unit_ww2_infantry_docu", "worldwar", "military", 452, "2차 세계대전 보병(3인 대열)",
     "three World War Two infantrymen of 1943 marching in a loose file, worn field-grey "
     "greatcoats over padded jackets, scuffed steel helmets, canvas belts and bread bags, "
     "bolt-action rifles slung muzzle-down, cloth wraps over the boots, gaunt dirty faces, "
     "both feet flat on the ground"),
    ("unit_landing_craft_docu", "worldwar", "naval", 470, "2차대전 상륙정(LCVP·히긴스 보트)",
     "a World War Two Higgins-boat style landing craft (LCVP) seen from a three-quarter "
     "elevated angle, blunt shallow-draught wooden bow with its steel ramp lowered onto the "
     "beach, open cargo well with two rows of seated infantry in steel helmets with rifles "
     "held upright, a small armoured coxswain's house aft and two machine-gun mounts, "
     "weathered blue-grey paint with rust streaks along the strakes, no water, no wake; "
     "the flat bottom of the hull is the lowest line"),
    ("unit_ww2_carrier_docu", "worldwar", "naval", 470, "2차대전 항공모함",
     "a World War Two fleet aircraft carrier of 1942 seen from a three-quarter elevated "
     "angle, straight flush wooden flight deck with a dark deck-edge stripe and parked "
     "propeller fighters and dive bombers ranged forward, compact island superstructure with "
     "a lattice mast on the starboard side, weathered grey hull with a dark two-tone "
     "camouflage measure and rust streaks, no water, no wake"),
    ("unit_oil_tanker_docu", "modern", "naval_trade", 470, "대형 원유 운반선(VLCC)",
     "a very large crude carrier (VLCC) supertanker seen from a three-quarter elevated "
     "angle, long low hull with red antifouling paint below a dark boot-top stripe, wide flat "
     "main deck crossed by pipelines and catwalks, a central manifold of valve wheels, one "
     "large funnel above a compact aft accommodation block with a small helideck, pale "
     "weathered grey and white paint with rust streaks, no water, no wake"),
    ("unit_lng_carrier_docu", "modern", "naval_trade", 470, "모스형 LNG 운반선",
     "a Moss-type LNG carrier seen from a three-quarter elevated angle, four huge spherical "
     "aluminium cargo tanks in insulated white domes standing in a row along the deck, long "
     "white hull with a narrow dark blue band and rust streaks, aft accommodation block with "
     "a squat steam-turbine funnel and a small helideck, deck piping and walkways between "
     "the tanks, no water, no wake"),
]

# pieces whose subject legitimately carries plain gold (the STYLE block bans
# decorative gold, which would otherwise fight the subject)
GOLD_OK = {"unit_ark_covenant_docu"}
GOLD_ALT = "the only gold is plain hammered sheet gold, no decorative gold trim, "

TERMS = {  # per-piece additions to the prose
    "unit_fighter_docu": "",
    "unit_helicopter_docu": "",
    "unit_drone_docu": "",
    "unit_satellite_docu": "",
    "unit_galley_docu": "",
    "unit_merchant_ship_docu": "",
    "unit_caravel_docu": "",
    "unit_carrier_docu": "",
    "unit_container_ship_docu": "",
}

# plates whose subject is an open mesh (netting) — the magenta key shows through
# the weave as a solid pink band that the soft-edge defringe does not reach
PURGE_IDS = {"unit_fishing_boat_docu"}


def defringe(im: Image.Image, max_d: float = 8.0) -> Image.Image:
    """Kill violet fringe left on soft edges (thin hair, wispy beards).

    The shared matte only makes a pixel transparent when it is *strongly*
    key-coloured; a hair strand blended 20–30 % into the magenta plate stays
    ~90 % opaque but keeps a violet cast.  Those pixels sit on the silhouette
    band, so they are repainted from the nearest clean interior colour.  Solid
    interior colour — including genuine purple cloaks — is never touched.
    """
    arr = np.asarray(im).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3] / 255.0
    key = np.clip((np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]) / 255.0, 0, 3)
    core = (al > 0.90) & (key < 0.02)
    if not core.any():
        return im
    dist, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    band = (ndimage.binary_dilation((al > 0.02) & (al < 0.995), np.ones((5, 5)))
            & (key > 0.015) & (al > 0.05) & (dist <= max_d))
    if not band.any():
        return im
    out = rgb.copy()
    out[band] = rgb[iy[band], ix[band]]
    # residual despill on the same band: pull any leftover magenta cast to neutral
    band2 = ((al > 0.02) & (al < 0.995)) | ndimage.binary_dilation(
        (al > 0.02) & (al < 0.995), np.ones((3, 3)))
    ex = np.clip(np.minimum(out[..., 0], out[..., 2]) - out[..., 1] - 2, 0, None)
    ex = np.where(band2, ex, 0)[..., None]
    out = out - np.dstack([ex * 0.55, ex * 0.05, ex * 0.95])
    return Image.fromarray(np.dstack([np.clip(out, 0, 255), arr[..., 3]]).astype(np.uint8), "RGBA")


def purge_key(im: Image.Image, thresh: float = 0.05, max_d: float = 7.0) -> Image.Image:
    """Repaint *opaque* key-coloured patches from the nearest clean interior colour.

    `defringe` only works on the soft silhouette band.  An open mesh (a cast net)
    lets the magenta plate show through the weave as an opaque pink patch inside
    the silhouette; those pixels are alpha≈1 and key>0.05, so they are repainted
    from the nearest non-key pixel and the leftover cast is pulled to neutral.
    Applied only to ids in `PURGE_IDS`, because a genuinely purple cloak would
    also trip a key test.
    """
    arr = np.asarray(im).astype(np.float32)
    rgb, al = arr[..., :3], arr[..., 3] / 255.0
    key = np.clip((np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1]) / 255.0, 0, 3)
    bad = (key > thresh) & (al > 0.5)
    if not bad.any():
        return im
    dist, (iy, ix) = ndimage.distance_transform_edt(~bad, return_indices=True)
    out = rgb.copy()
    fill = bad & (dist <= max_d)
    out[fill] = rgb[iy[fill], ix[fill]]
    ex = np.clip(np.minimum(out[..., 0], out[..., 2]) - out[..., 1] - 2, 0, None)
    ex = np.where(bad, ex, 0)[..., None]
    out = out - np.dstack([ex * 0.60, ex * 0.05, ex * 0.95])
    return Image.fromarray(np.dstack([np.clip(out, 0, 255), arr[..., 3]]).astype(np.uint8), "RGBA")


def prompt_for(aid: str) -> str:
    spec = next(s for s in SPECS if s[0] == aid)
    body = spec[5]
    style = STYLE.replace("no gold ornament, ", GOLD_ALT) if aid in GOLD_OK else STYLE
    air = aid in ("unit_fighter_docu", "unit_helicopter_docu", "unit_drone_docu",
                  "unit_satellite_docu")
    return f"{style} — {body}.{AIR if air else ''}"


def build(spec, qc_only=False):
    aid, era, cat, fit, ko, _body = spec
    src = RAW / f"{aid}.png"
    raw = Image.open(src)
    rgba, key = matte(raw)

    bb = rgba.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bb:
        raise RuntimeError(f"{aid}: empty matte")
    sprite = rgba.crop(bb)

    # fit on the longest side, but never taller than the canvas allows
    s = min(fit / max(sprite.width, sprite.height),
            (GROUND_Y - FOOT_MARGIN) / sprite.height,
            (CANVAS - 2 * FOOT_MARGIN) / sprite.width)
    w = max(1, round(sprite.width * s))
    h = max(1, round(sprite.height * s))
    sprite = clean_resize(sprite, (w, h))

    sprite = defringe(sprite)
    if aid in PURGE_IDS:
        sprite = purge_key(sprite)
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    x0 = int(round(GROUND_X - w / 2))
    y0 = GROUND_Y - h
    canvas.alpha_composite(sprite, (x0, y0))

    # real ground line = last row with mass (ignores a stray spear tip below)
    cov = (np.asarray(canvas)[..., 3] > 40).sum(1).astype(np.float32)
    peak = cov.max() if cov.size else 0
    rows = np.where(cov >= max(3.0, peak * 0.22))[0]
    foot_y = int(rows.max()) if rows.size else GROUND_Y

    arr = np.asarray(canvas).astype(np.float32)
    al = arr[..., 3] / 255.0
    edge = (al > 0.12) & (al < 0.55)
    if edge.any():
        ec = arr[..., :3][edge]
        pink = float(np.mean(np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]))
        keyness = np.clip((np.minimum(ec[:, 0], ec[:, 2]) - ec[:, 1]) / 255.0, 0, 1)
        halo = float(np.mean(keyness > 0.25))
        bright = float(np.mean(ec.mean(-1)))
    else:
        pink = halo = bright = 0.0
    soft = float(((al > 0.02) & (al < 0.98)).mean())
    cover = float((al > 0.5).mean())
    corner = float(al[:8, :8].max())
    keyness = np.clip((np.minimum(arr[..., 0], arr[..., 2]) - arr[..., 1]) / 255.0, 0, 3)
    band = ((al > 0.05) & (al < 0.985)) | ndimage.binary_dilation(
        (al > 0.05) & (al < 0.985), np.ones((3, 3)))
    edge_key = float(keyness[band].mean()) if band.any() else 0.0
    qc = dict(edge_pink=round(pink, 2), halo_ratio=round(halo, 4),
              edge_bright=round(bright, 1), soft_ratio=round(soft, 4),
              cover=round(cover, 4), corner_alpha=round(corner, 3),
              edge_key=round(edge_key, 4), key=[int(v) for v in key],
              halo_ok=bool(round(halo, 4) == 0.0 and corner == 0.0 and edge_key < 0.02))
    entry = dict(
        id=aid, era=era, category=cat, ko=ko, fit=fit,
        file=f"assets_docu/{aid}.png",
        canvas=[CANVAS, CANVAS], bbox=[x0, y0, x0 + w, y0 + h],
        size=[w, h], anchor=[GROUND_X, GROUND_Y], foot=[GROUND_X, foot_y],
        figure_h=h, base=0, style="docu",
        prompt=prompt_for(aid),
        raw=f"assets_docu/raw/{aid}.png",
        source="AI-generated with the `images` command (flat #FF00FF key, matted by assets_civ/normalize.matte)",
        license="AI-generated for this workspace — no third-party asset licence",
        qc=qc,
    )
    if not qc_only:
        canvas.save(OUT / f"{aid}.png", optimize=True)
    return canvas, entry


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", default="")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    old = {}
    if MANIFEST.exists():
        m = json.loads(MANIFEST.read_text())
        for e in (m.get("assets") or []):
            old[e["id"]] = e
        for k, v in m.items():          # legacy flat id->entry manifest
            if isinstance(v, dict) and v.get("id"):
                old.setdefault(v["id"], v)

    entries, bad = [], []
    for spec in SPECS:
        if a.id and spec[0] != a.id:
            continue
        if not (RAW / f"{spec[0]}.png").exists():
            print(f"  ! missing raw {spec[0]}")
            continue
        _, e = build(spec, a.check)
        entries.append(e)
        if not e["qc"]["halo_ok"]:
            bad.append((spec[0], e["qc"]))
        print(f"  {spec[0]:26s} {e['size'][0]:4d}x{e['size'][1]:<4d} "
              f"halo={e['qc']['halo_ratio']:.4f} pink={e['qc']['edge_pink']:6.2f} "
              f"soft={e['qc']['soft_ratio']:.3f} cover={e['qc']['cover']:.3f}")

    if a.check:
        print(f"\nchecked {len(entries)} | halo failures: {len(bad)}")
        sys.exit(2 if bad else 0)

    all_e = {**old, **{e["id"]: e for e in entries}}
    own = [s[0] for s in SPECS if s[0] in all_e]
    # keep pieces another pipeline added to the manifest (e.g. unit_babylon_docu
    # from the 5-empires task) — never silently drop a foreign id
    foreign = [k for k in old if k not in own]
    order = own + foreign
    assets = [all_e[k] for k in order]
    manifest = dict(
        name="FlipCut documentary (실사 다큐) asset bank — pedestal-free sprites",
        version="1.0",
        canvas=[CANVAS, CANVAS],
        anchor=[GROUND_X, GROUND_Y],
        convention="feet on the alpha bottom (foot), centred; longest side = fit; base=0 means no plinth/ring/pole is baked in",
        lighting="soft even daylight from slightly above-left, matte surfaces, muted palette",
        generator="`images` command, flat #FF00FF key → matte() in assets_civ/normalize.py",
        halo_budget=0.0,
        count=len(assets),
        eras=sorted({e["era"] for e in assets}),
        categories=sorted({e["category"] for e in assets}),
        assets=assets,
    )
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
    print(f"\nmanifest: {len(assets)} assets → {MANIFEST}")
    if bad:
        print("HALO FAILURES:", bad)
        sys.exit(2)


if __name__ == "__main__":
    main()
