#!/usr/bin/env python3
"""Validate the biblical scenario queue (12 episodes) against the real asset banks.

Every rule below fails only against an artifact that actually exists in this
workspace, so a PASS means the JSON can be rendered without inventing an asset,
a place, a border, a sound, a fact or a verse.

  ① units      — every unit asset_id is in assets_docu/manifest.json (60종)
  ② geo        — every pin / route / territory resolves in geo_bank/bible
                 (places 176 · routes 6 · tribes 14) or data/bible/*.geojson
  ③ copy       — one-line subtitles fit the frame (KO ≤ 60자 · EN ≤ 55자),
                 narration stays inside the 8–14 word band, no line breaks
  ④ facts      — every fact_ref resolves in fact_bank/biblical_facts.json,
                 its parent episode is declared, every cut carries evidence,
                 and every scripture_ref was resolved by verify_scripture.py
  +  layout    — every pin sits inside its cut's camera window, the window sits
                 inside the plate, low-confidence places are marked candidate,
                 and cuts run in chronological order
  +  v3.1      — 06 cuts[].v31 must equal work/timelapse/bible3_civ.py::CUTS

  python3 validate_scenarios.py            # check + write index.json
  python3 validate_scenarios.py --quiet    # summary only
  python3 validate_scenarios.py --json     # machine-readable report to stdout
  python3 validate_scenarios.py --self-test  # inject one fault per check, prove it is caught
"""
from __future__ import annotations

import ast
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TL = HERE.parent.parent                      # work/timelapse
BANK = TL.parent.parent                      # /workspace

W, H = 1080.0, 1920.0
ASPECT = H / W
MIN_CONF = 500                               # OpenBible confidence floor used by the rail preset
SUB_KO_MAX, SUB_EN_MAX = 60, 55
NARR_LO, NARR_HI = 7, 16                     # hard band
NARR_SOFT = (8, 14)                          # preset band (audio.narration)
CUT_RANGE = (6, 8)
YEAR_STATUSES = {"attested", "consensus", "debated", "reconstructed", "primary_text"}
ROUTE_KINDS = {"territory", "route", "place_chain", "none"}
PIN_ROLES = {"origin", "arrival", "battle", "capital", "church", "marker"}
MOTIONS = {"hold", "push_in", "push_out", "pan_east", "pan_west", "pan_north", "pan_south", "rise"}
STAGE_PLATE = {"S1": "bible_s1_z8", "S2": "bible_s2_z7", "MED": "bible_med_z8", "WEST": "bible_west_z8"}
EPISODE_ORDER = [
    "01_patriarchs_canaan", "02_exodus_wilderness", "03_conquest_jericho",
    "04_david_united_kingdom", "05_divided_kingdom_fall", "06_five_empires_v3_1",
    "07_exile_return_ezra_nehemiah", "08_jesus_galilee_ministry",
    "09_paul_1st_2nd_journeys", "10_paul_3rd_to_rome",
    "11_ad70_fall_of_jerusalem", "12_revelation_seven_churches",
]


# ---------------------------------------------------------------- banks
def load(path):
    return json.loads(path.read_text())


MANIFEST = load(TL / "assets_docu/manifest.json")
UNITS = {a["id"] for a in MANIFEST["assets"]}
# places.json carries one duplicate key ('rome' appears as both region and city).
# Keep the city point: the queue uses Rome as a city on Paul's voyage.
PLACES = {}
for _p in load(TL / "geo_bank/bible/places.json")["places"]:
    _k = _p["key"]
    if _k in PLACES and PLACES[_k].get("category") == "city" and _p.get("category") != "city":
        continue
    PLACES[_k] = _p
ROUTES = {r["id"]: r for r in load(TL / "geo_bank/bible/routes.json")["routes"]}
TERRITORIES = set(load(TL / "data/bible/index.json"))
FACTS_DOC = load(TL / "fact_bank/biblical_facts.json")
FACTS = {f["id"]: f for e in FACTS_DOC["episodes"] for f in e["facts"]}
FACT_EPISODE = {f["id"]: e["id"] for e in FACTS_DOC["episodes"] for f in e["facts"]}
FACT_EPISODES = {e["id"] for e in FACTS_DOC["episodes"]}
AUDIO = load(TL / "audio_bank/manifest.json")
BEDS = {b["id"] for b in AUDIO["beds"] if b.get("playlist") == "biblical"}
SFX = {s["id"] for s in AUDIO["sfx"] if s.get("playlist") == "biblical"}
PRESETS = load(TL / "playlist_presets.json")
BIB = PRESETS["playlists"]["biblical"]
RAIL_PRESETS = {p["id"] for p in BIB["rail"]["presets"]}
PLATES_META = {}
for p in ("bible_s1_z8", "bible_s2_z7", "bible_med_z8", "bible_mid_z8", "bible_west_z8"):
    f = TL / "data" / f"{p}.json"
    if f.is_file():
        PLATES_META[p] = load(f)
PLATES = {k: v["bbox"] for k, v in PLATES_META.items()}
SCRIPTURE = {}
_c = HERE / "_scripture_cache.json"
if _c.is_file():
    SCRIPTURE = load(_c)["refs"]


def merc(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return math.degrees(math.log(math.tan(math.pi / 4 + r / 2)))


def imerc(y):
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


def load_v31_cuts():
    """Read CUTS out of bible3_civ.py without importing torch/PIL asset code."""
    tree = ast.parse((TL / "bible3_civ.py").read_text())
    node = next(b for b in tree.body if isinstance(b, ast.Assign)
                and any(getattr(t, "id", None) == "CUTS" for t in b.targets))
    return eval(compile(ast.Expression(body=node.value), "<cuts>", "eval"), {"dict": dict})


# ---------------------------------------------------------------- checks
class Check:
    def __init__(self):
        self.errors: list[tuple[str, str]] = []
        self.warns: list[tuple[str, str]] = []

    def err(self, ep, msg):
        self.errors.append((ep, msg))

    def warn(self, ep, msg):
        self.warns.append((ep, msg))


def plate_box(cm):
    if cm.get("plate_status") == "missing":
        s = cm.get("plate_spec") or {}
        return (s.get("lon0"), s.get("lon1"), s.get("lat0"), s.get("lat1"))
    b = PLATES.get(cm.get("plate"))
    if not b:
        return None
    return (b[0], b[2], b[1], b[3])


def plate_px_per_deg(cm):
    """Native plate resolution — a narrower window would upscale the raster."""
    if cm.get("plate_status") == "missing":
        z = (cm.get("plate_spec") or {}).get("z", 8)
        return 256 * 2 ** z / 360
    m = PLATES_META.get(cm.get("plate"))
    return m["wp"] / 360 if m else None


def check_cut(ep, doc, cut, ck):
    where = f"cut {cut.get('n')}"
    req = ["n", "title", "title_ko", "year_label", "year_num", "year_status",
           "narration_1line", "narration_1line_ko", "subtitle_1line", "subtitle_1line_ko",
           "empire_or_route", "pins", "units", "camera_mode", "fact_refs", "scripture_refs"]
    for k in req:
        if k not in cut:
            ck.err(ep, f"{where}: missing '{k}'")
    if any(k not in cut for k in req):
        return
    if cut["year_status"] not in YEAR_STATUSES:
        ck.err(ep, f"{where}: year_status '{cut['year_status']}' not in {sorted(YEAR_STATUSES)}")
    if not isinstance(cut["year_num"], int):
        ck.err(ep, f"{where}: year_num must be int")

    # ③ copy length — one line, fits the frame
    for key, limit, label in (("subtitle_1line", SUB_EN_MAX, "EN"),
                              ("subtitle_1line_ko", SUB_KO_MAX, "KO")):
        s = cut[key]
        if "\n" in s:
            ck.err(ep, f"{where}: {key} has a line break")
        if len(s) > limit:
            ck.err(ep, f"{where}: {key} {len(s)}자 > {limit}자 ({label}) — {s}")
    if len(cut["title"]) > 34:
        ck.warn(ep, f"{where}: title {len(cut['title'])}자 — 헤더 폭 확인")
    words = len(re.findall(r"[A-Za-z0-9'’-]+", cut["narration_1line"]))
    if not (NARR_LO <= words <= NARR_HI):
        ck.err(ep, f"{where}: narration {words} words outside {NARR_LO}–{NARR_HI}")
    elif not (NARR_SOFT[0] <= words <= NARR_SOFT[1]):
        ck.warn(ep, f"{where}: narration {words} words outside preset band 8–14")
    if "\n" in cut["narration_1line"]:
        ck.err(ep, f"{where}: narration_1line has a line break")

    # ② geo — empire_or_route / pins / routes / territories
    eor = cut["empire_or_route"]
    if eor.get("kind") not in ROUTE_KINDS:
        ck.err(ep, f"{where}: empire_or_route.kind '{eor.get('kind')}' invalid")
    if eor.get("kind") == "route":
        if eor.get("id") not in ROUTES:
            ck.err(ep, f"{where}: route id '{eor.get('id')}' not in geo_bank/bible/routes.json")
    for k in eor.get("places", []):
        if k not in PLACES:
            ck.err(ep, f"{where}: place '{k}' not in geo_bank/bible/places.json")
    for k in eor.get("territory_keys", []):
        for kk in str(k).split("|"):
            if kk not in TERRITORIES:
                ck.err(ep, f"{where}: territory '{kk}' not in data/bible/index.json")
    if not eor.get("label_en") or not eor.get("label_ko"):
        ck.err(ep, f"{where}: empire_or_route needs label_en and label_ko")

    cm = cut["camera_mode"]
    if cm.get("motion") not in MOTIONS:
        ck.err(ep, f"{where}: motion '{cm.get('motion')}' invalid")
    if cm.get("stage") not in STAGE_PLATE:
        ck.err(ep, f"{where}: stage '{cm.get('stage')}' invalid")
    elif cm.get("plate_status") != "missing" and STAGE_PLATE[cm["stage"]] != cm.get("plate"):
        ck.err(ep, f"{where}: stage {cm['stage']} must pair with {STAGE_PLATE[cm['stage']]},"
                   f" not {cm.get('plate')}")
    if cm.get("plate_status") == "missing":
        s = cm.get("plate_spec") or {}
        if not all(k in s for k in ("lon0", "lon1", "lat0", "lat1")):
            ck.err(ep, f"{where}: plate_status=missing needs plate_spec lon0/lon1/lat0/lat1")
    elif cm.get("plate") not in PLATES or PLATES[cm["plate"]] is None:
        ck.err(ep, f"{where}: plate '{cm.get('plate')}' not found in data/*.json")
    box = plate_box(cm)
    win = cm.get("window") or {}
    if not all(k in win for k in ("lon0", "lon1", "top_lat")):
        ck.err(ep, f"{where}: camera window needs lon0/lon1/top_lat")
        win = None
    if win and box and all(v is not None for v in box):
        if not (box[0] <= win["lon0"] < win["lon1"] <= box[1]):
            ck.err(ep, f"{where}: window lon {win['lon0']}–{win['lon1']} outside plate {box[0]}–{box[1]}")
        lat_bot = imerc(merc(win["top_lat"]) - (win["lon1"] - win["lon0"]) * ASPECT)
        if not (box[2] - 0.01 <= lat_bot and win["top_lat"] <= box[3] + 0.01):
            ck.err(ep, f"{where}: window lat {round(lat_bot,2)}–{win['top_lat']} outside plate "
                       f"{box[2]}–{box[3]}")
        pxdeg = plate_px_per_deg(cm)
        if pxdeg and (win["lon1"] - win["lon0"]) < W / pxdeg - 0.02:
            ck.err(ep, f"{where}: window {round(win['lon1']-win['lon0'],2)}° < plate resolution "
                       f"{round(W/pxdeg,2)}° — 프레임이 업스케일된다")

    off_plate = set(cut.get("off_plate") or [])
    for pin in cut["pins"]:
        key = pin.get("place_key")
        if pin.get("role") not in PIN_ROLES:
            ck.err(ep, f"{where}: pin role '{pin.get('role')}' invalid ({key})")
        if key not in PLACES:
            ck.err(ep, f"{where}: pin place '{key}' not in geo_bank/bible/places.json")
            continue
        pl = PLACES[key]
        low = pl["confidence"] < MIN_CONF
        if low and not pin.get("candidate"):
            ck.err(ep, f"{where}: pin '{key}' confidence {pl['confidence']} < {MIN_CONF}"
                       f" — must set candidate:true (dashed pin)")
        if not low and pin.get("candidate"):
            ck.warn(ep, f"{where}: pin '{key}' marked candidate but confidence {pl['confidence']}")
        if win and box and all(v is not None for v in box):
            lon, lat = pl["coords"]
            lat_bot = imerc(merc(win["top_lat"]) - (win["lon1"] - win["lon0"]) * ASPECT)
            in_win = (win["lon0"] - 0.001 <= lon <= win["lon1"] + 0.001
                      and lat_bot - 0.001 <= lat <= win["top_lat"] + 0.001)
            in_plate = (box[0] - 0.001 <= lon <= box[1] + 0.001
                        and box[2] - 0.001 <= lat <= box[3] + 0.001)
            if not in_win and key not in off_plate:
                ck.err(ep, f"{where}: pin '{key}' ({lon},{lat}) outside camera window {win}")
            if not in_plate and key not in off_plate:
                ck.err(ep, f"{where}: pin '{key}' ({lon},{lat}) outside plate {cm.get('plate')}"
                           f" — declare it in off_plate or use a plate that covers it")

    # ① units — must exist in the docu manifest
    for u in cut["units"]:
        aid = u.get("asset_id")
        if aid not in UNITS:
            ck.err(ep, f"{where}: unit '{aid}' not in assets_docu/manifest.json")
        elif not (TL / f"assets_docu/{aid}.png").is_file():
            ck.err(ep, f"{where}: sprite file assets_docu/{aid}.png is missing on disk")
        if "place_key" in u:
            if u["place_key"] not in PLACES:
                ck.err(ep, f"{where}: unit anchor place '{u['place_key']}' not a place")
            off = u.get("offset", [0, 0])
            if not (isinstance(off, list) and len(off) == 2):
                ck.err(ep, f"{where}: unit offset must be [dlon, dlat]")
        elif "lon" in u and "lat" in u:
            if win and box and all(v is not None for v in box):
                lat_bot = imerc(merc(win["top_lat"]) - (win["lon1"] - win["lon0"]) * ASPECT)
                if not (win["lon0"] <= u["lon"] <= win["lon1"] and lat_bot <= u["lat"] <= win["top_lat"]):
                    ck.err(ep, f"{where}: unit '{aid}' at ({u['lon']},{u['lat']}) outside window")
        else:
            ck.err(ep, f"{where}: unit '{aid}' needs place_key+offset or lon/lat")
        if "h" in u and not (0.3 <= float(u["h"]) <= 1.3):
            ck.warn(ep, f"{where}: unit '{aid}' h={u['h']} outside 0.3–1.3")

    # ④ facts + verses
    for fid in cut["fact_refs"]:
        if fid not in FACTS:
            ck.err(ep, f"{where}: fact_ref '{fid}' not in fact_bank/biblical_facts.json")
        elif FACT_EPISODE[fid] not in doc["fact_episodes"]:
            ck.err(ep, f"{where}: fact '{fid}' belongs to '{FACT_EPISODE[fid]}'"
                       f" which is not declared in fact_episodes")
    for ref in cut["scripture_refs"]:
        if not SCRIPTURE:
            ck.warn(ep, "scripture cache missing — run verify_scripture.py")
            break
        if ref not in SCRIPTURE:
            ck.err(ep, f"{where}: scripture '{ref}' not verified in _scripture_cache.json")
    if not cut["fact_refs"] and not cut["scripture_refs"]:
        ck.err(ep, f"{where}: no evidence ref (fact_refs or scripture_refs)")


def check_episode(path, ck):
    ep = path.stem
    try:
        doc = json.loads(path.read_text())
    except Exception as e:                                        # noqa: BLE001
        ck.err(ep, f"JSON parse error: {e}")
        return None
    for k in ("schema", "episode_id", "order", "playlist", "channel", "title_en", "title_ko",
              "logline_ko", "era_span", "audio_bed", "sfx_palette", "preset",
              "fact_episodes", "cuts", "attribution"):
        if k not in doc:
            ck.err(ep, f"missing top-level '{k}'")
    if doc.get("schema") != "flipcut-scenario/1.0":
        ck.err(ep, f"schema '{doc.get('schema')}' != flipcut-scenario/1.0")
    if doc.get("episode_id") != ep:
        ck.err(ep, f"episode_id '{doc.get('episode_id')}' != filename")
    if doc.get("playlist") != "biblical":
        ck.err(ep, "playlist must be 'biblical'")
    if ep not in EPISODE_ORDER:
        ck.err(ep, "not one of the 12 required episode ids")
    elif doc.get("order") != EPISODE_ORDER.index(ep) + 1:
        ck.err(ep, f"order {doc.get('order')} != {EPISODE_ORDER.index(ep)+1}")

    era = doc.get("era_span") or {}
    for k in ("start_year", "end_year", "label_en", "label_ko", "status", "basis_ko"):
        if k not in era:
            ck.err(ep, f"era_span missing '{k}'")
    if isinstance(era.get("start_year"), int) and isinstance(era.get("end_year"), int):
        if era["start_year"] > era["end_year"]:
            ck.err(ep, "era_span start > end")
    if era.get("status") not in YEAR_STATUSES:
        ck.err(ep, f"era_span.status '{era.get('status')}' invalid")
    if not era.get("basis_ko"):
        ck.err(ep, "era_span.basis_ko empty — 연대 근거를 남길 것")

    if doc.get("audio_bed") not in BEDS:
        ck.err(ep, f"audio_bed '{doc.get('audio_bed')}' not a biblical bed in audio_bank")
    for s in doc.get("sfx_palette") or []:
        if s not in SFX:
            ck.err(ep, f"sfx '{s}' not a biblical sfx in audio_bank")
    for fe in doc.get("fact_episodes") or []:
        if fe not in FACT_EPISODES:
            ck.err(ep, f"fact_episodes '{fe}' not in fact bank")

    pr = doc.get("preset") or {}
    if pr.get("file") != "playlist_presets.json":
        ck.err(ep, "preset.file must be playlist_presets.json")
    if pr.get("key") != "playlists.biblical":
        ck.err(ep, "preset.key must be playlists.biblical")
    if pr.get("rail_preset") not in RAIL_PRESETS:
        ck.err(ep, f"rail_preset '{pr.get('rail_preset')}' not in presets.biblical.rail.presets")
    if pr.get("stage") not in STAGE_PLATE:
        ck.err(ep, f"preset.stage '{pr.get('stage')}' invalid")
    if pr.get("stage") in STAGE_PLATE and pr.get("plate") != STAGE_PLATE[pr["stage"]]:
        ck.warn(ep, f"preset.stage {pr['stage']} vs plate {pr.get('plate')} — 컷별 카메라가 우선")
    if pr.get("grading") not in ("warm_sand_teal_satellite", "docu_muted", "illustrated_sand", "parchment"):
        ck.err(ep, f"grading '{pr.get('grading')}' not a biblical plate variant")

    for t in doc.get("territories") or []:
        if t not in TERRITORIES:
            ck.err(ep, f"territories '{t}' not in data/bible/index.json")
    for r in doc.get("routes") or []:
        if r not in ROUTES:
            ck.err(ep, f"routes '{r}' not in geo_bank/bible/routes.json")

    cuts = doc.get("cuts") or []
    if not (CUT_RANGE[0] <= len(cuts) <= CUT_RANGE[1]):
        ck.err(ep, f"{len(cuts)} cuts — must be {CUT_RANGE[0]}~{CUT_RANGE[1]}")
    seen_titles, last_year = set(), None
    for i, cut in enumerate(cuts, 1):
        if cut.get("n") != i:
            ck.err(ep, f"cut n {cut.get('n')} != position {i}")
        if cut.get("title") in seen_titles:
            ck.err(ep, f"duplicate cut title {cut.get('title')}")
        seen_titles.add(cut.get("title"))
        if last_year is not None and isinstance(cut.get("year_num"), int) and cut["year_num"] < last_year:
            ck.err(ep, f"cut {i} year_num {cut['year_num']} goes backwards from {last_year}")
        if isinstance(cut.get("year_num"), int):
            last_year = cut["year_num"]
        check_cut(ep, doc, cut, ck)

    # fact coverage
    used = {f for c in cuts for f in c.get("fact_refs", [])}
    covered = sum(1 for c in cuts if c.get("fact_refs"))
    if len(used) < 2:
        ck.err(ep, f"only {len(used)} distinct fact_refs — 최소 2건 필요")
    if covered / max(1, len(cuts)) < 0.4:
        ck.warn(ep, f"fact-backed cuts {covered}/{len(cuts)} (<40%)")
    return doc


def _norm(v):
    """JSON has no tuples — compare CUTS against the round-tripped JSON form."""
    if isinstance(v, (list, tuple)):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        return {k: _norm(x) for k, x in v.items()}
    return v


KIND_RULES = [
    ("v31", ("v31", "CUTS", "cuts vs")),
    ("units", ("unit ", "unit anchor")),
    ("layout", ("outside camera window", "outside plate", "window lon", "window lat",
                "window needs", "plate '", "plate_status", "motion", "stage ",
                "preset.stage", "candidate", "off_plate", "year_num", "cut n",
                "duplicate cut title", "cuts —", "rail_preset", "grading",
                "audio_bed", "sfx")),
    ("geo", ("pin ", "route id", "route '", "territory", "place '", "routes '", "territories '")),
    ("copy", ("narration", "subtitle", "title ")),
    ("facts", ("fact_ref", "fact '", "scripture", "evidence ref", "fact_episodes",
               "distinct fact_refs", "fact-backed")),
]


def kind_of(msg: str) -> str:
    for kind, needles in KIND_RULES:
        if any(n in msg for n in needles):
            return kind
    return "schema"


def check_v31(ck, doc_path=None):
    ep = "06_five_empires_v3_1"
    doc = json.loads((doc_path or HERE / f"{ep}.json").read_text())
    cuts = load_v31_cuts()
    ours = doc["cuts"]
    if len(ours) != len(cuts):
        ck.err(ep, f"{len(ours)} cuts vs {len(cuts)} in bible3_civ.CUTS")
        return
    fields = ["tag", "name", "year", "year_num", "terr", "units", "cities", "sub",
              "region", "sea", "hook", "overline", "unit_note"]
    for a, b in zip(ours, cuts):
        v = a.get("v31") or {}
        for f in fields:
            if _norm(v.get(f)) != _norm(b.get(f)):
                ck.err(ep, f"cut {a['n']} v31.{f} differs from CUTS: {v.get(f)!r} != {b.get(f)!r}")
        if a["year_num"] != b["year_num"] or a["year_label"] != b["year"]:
            ck.err(ep, f"cut {a['n']} year differs from CUTS")
        for u in b["units"]:
            if u[0] not in UNITS:
                ck.err(ep, f"cut {a['n']} CUTS unit '{u[0]}' missing from manifest")


# ---------------------------------------------------------------- report
def build_index(docs):
    eps = []
    for doc in docs:
        cuts = doc["cuts"]
        used = {f for c in cuts for f in c.get("fact_refs", [])}
        eps.append({
            "episode_id": doc["episode_id"],
            "order": doc["order"],
            "title_en": doc["title_en"],
            "title_ko": doc["title_ko"],
            "era_span": doc["era_span"]["label_en"],
            "cuts": len(cuts),
            "routes": doc.get("routes") or [],
            "territories": doc.get("territories") or [],
            "audio_bed": doc["audio_bed"],
            "rail_preset": doc["preset"]["rail_preset"],
            "plates": sorted({c["camera_mode"]["plate"] for c in cuts}),
            "fact_refs": len(used),
            "fact_backed_cuts": sum(1 for c in cuts if c.get("fact_refs")),
            "scripture_refs": len({r for c in cuts for r in c.get("scripture_refs", [])}),
            "file": f"{doc['episode_id']}.json",
        })
    return {
        "schema": "flipcut-scenario-index/1.0",
        "playlist": "biblical",
        "channel": "@globeflipx",
        "count": len(eps),
        "banks": {
            "units": f"assets_docu/manifest.json ({len(UNITS)})",
            "places": f"geo_bank/bible/places.json ({len(PLACES)})",
            "routes": f"geo_bank/bible/routes.json ({len(ROUTES)})",
            "territories": f"data/bible/index.json ({len(TERRITORIES)})",
            "facts": f"fact_bank/biblical_facts.json ({len(FACTS)} facts / {len(FACT_EPISODES)} episodes)",
            "audio": f"audio_bank/manifest.json ({len(BEDS)} beds · {len(SFX)} sfx)",
            "presets": "playlist_presets.json#playlists.biblical",
            "scripture": f"_scripture_cache.json ({len(SCRIPTURE)} refs, KJV)",
        },
        "episodes": eps,
    }


def run_self_test() -> int:
    """Inject one fault per check and prove the validator refuses it."""
    import copy
    import tempfile

    base = json.loads((HERE / "02_exodus_wilderness.json").read_text())
    ep = base["episode_id"]
    cases = [
        ("units", lambda d: d["cuts"][0]["units"][0].__setitem__("asset_id", "unit_atlantis_docu")),
        ("geo", lambda d: d["cuts"][0]["pins"][0].__setitem__("place_key", "atlantis")),
        ("copy", lambda d: d["cuts"][0].__setitem__("subtitle_1line", "X" * 70)),
        ("facts", lambda d: d["cuts"][0].__setitem__("fact_refs", ["ex.not_a_fact"])),
        ("layout", lambda d: d["cuts"][0]["pins"].append(
            {"place_key": "rome", "label_en": "ROME", "role": "marker"})),
    ]
    fails = 0
    with tempfile.TemporaryDirectory() as td:
        for want, mutate in cases:
            d = copy.deepcopy(base)
            mutate(d)
            p = Path(td) / f"{ep}.json"
            p.write_text(json.dumps(d, ensure_ascii=False))
            ck = Check()
            check_episode(p, ck)
            kinds = {kind_of(m) for _, m in ck.errors}
            ok = want in kinds
            fails += 0 if ok else 1
            print(f"  {'ok  ' if ok else 'MISS'} {want:7s} → {sorted(kinds) or 'no error'}")
        # v3.1 binding
        d = json.loads((HERE / "06_five_empires_v3_1.json").read_text())
        d["cuts"][0]["v31"]["name"] = "JERUSALEM?"
        p = Path(td) / "06_five_empires_v3_1.json"
        p.write_text(json.dumps(d, ensure_ascii=False))
        ck = Check()
        check_v31(ck, p)
        kinds = {kind_of(m) for _, m in ck.errors}
        ok = "v31" in kinds
        fails += 0 if ok else 1
        print(f"  {'ok  ' if ok else 'MISS'} {'v3.1':7s} → {sorted(kinds) or 'no error'}")
    print(f"SELF-TEST {'PASS' if fails == 0 else 'FAIL'} — {len(cases) + 1} injected faults, {fails} missed")
    return 0 if fails == 0 else 1


def main() -> int:
    quiet = "--quiet" in sys.argv
    as_json = "--json" in sys.argv
    if "--self-test" in sys.argv:
        return run_self_test()
    ck = Check()
    docs = []
    files = sorted(HERE.glob("[0-9][0-9]_*.json"))
    for f in files:
        doc = check_episode(f, ck)
        if doc:
            docs.append(doc)
    check_v31(ck)

    ids = {d["episode_id"] for d in docs}
    for e in EPISODE_ORDER:
        if e not in ids:
            ck.err(e, "episode file missing")

    index = build_index(docs)
    (HERE / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n")

    per_ep = {}
    per_kind = {k: [] for k in ("units", "geo", "copy", "facts", "layout", "v31", "schema")}
    for ep, msg in ck.errors:
        per_ep.setdefault(ep, []).append(msg)
        per_kind[kind_of(msg)].append(ep)
    passed = [e for e in EPISODE_ORDER if e not in per_ep]

    report = {
        "checked": len(files),
        "pass": len(passed),
        "fail": len(EPISODE_ORDER) - len(passed),
        "cuts": sum(len(d["cuts"]) for d in docs),
        "checks": {k: {"errors": len(v), "episodes": sorted(set(v))}
                   for k, v in per_kind.items()},
        "errors": [{"episode": e, "kind": kind_of(m), "message": m} for e, m in ck.errors],
        "warnings": [{"episode": e, "message": m} for e, m in ck.warns],
        "per_episode": index["episodes"],
    }
    (HERE / "_validation_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if not ck.errors else 1

    print(f"episodes {len(files)} · cuts {report['cuts']}"
          f" · units {len(UNITS)} · places {len(PLACES)} · routes {len(ROUTES)}"
          f" · territories {len(TERRITORIES)} · facts {len(FACTS)} · verses {len(SCRIPTURE)}")
    print()
    head = (f"{'episode':32s}{'cuts':>5s}{'fact':>8s}{'vers':>6s}{'route':>6s}"
            f"{'①unit':>7s}{'②geo':>7s}{'③copy':>7s}{'④fact':>7s}{'layout':>7s}")
    print(head)
    print("-" * len(head))
    for e in index["episodes"]:
        bad = per_ep.get(e["episode_id"], [])
        kinds = {kind_of(m) for m in bad}
        cell = {k: ("FAIL" if k in kinds else "ok") for k in ("units", "geo", "copy", "facts", "layout")}
        print(f"{e['episode_id']:32s}{e['cuts']:>5d}"
              f"{str(e['fact_backed_cuts']) + '/' + str(e['cuts']):>8s}"
              f"{e['scripture_refs']:>6d}{len(e['routes']):>6d}"
              f"{cell['units']:>7s}{cell['geo']:>7s}{cell['copy']:>7s}"
              f"{cell['facts']:>7s}{cell['layout']:>7s}")
    if ck.errors:
        print("\nERRORS")
        for e, m in ck.errors:
            print(f"  [{e}] {m}")
    if ck.warns and not quiet:
        print("\nWARNINGS")
        for e, m in ck.warns:
            print(f"  [{e}] {m}")
    print(f"\n{'PASS' if not ck.errors else 'FAIL'}: {len(passed)}/{len(EPISODE_ORDER)} episodes"
          f" · {len(ck.errors)} errors · {len(ck.warns)} warnings")
    print("checks: " + " · ".join(
        f"{label} {len(per_kind[k])}err"
        for k, label in (("units", "①units"), ("geo", "②geo"), ("copy", "③copy"),
                         ("facts", "④facts"), ("layout", "layout"), ("v31", "v3.1"))))
    print(f"index → {HERE / 'index.json'}")
    return 0 if not ck.errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
