#!/usr/bin/env python3
"""Validate the flipcut-hybrid/2.0 pilots against schema.json *and* the banks.

    python3 scenarios/hybrid_v2/validate_hybrid.py
    python3 scenarios/hybrid_v2/validate_hybrid.py --json      # write hybrid_report.json
    python3 scenarios/hybrid_v2/validate_hybrid.py --verbose

Two layers:
  1. STRUCTURE — a small JSON-Schema reader runs schema.json over each file
     (type, required, enum, const, pattern, min/max, items, allOf, oneOf, not, $ref).
     The schema is the source of truth for which fields a map or vignette cut must have.
  2. SEMANTICS — nothing is trusted from the builder:
     every ref is re-resolved (place/chokepoint/hotspot/port), every pin sits inside a
     recomputed 9:16 window, every sprite exists with the same era/category, every
     backdrop and stage_y matches backdrops_manifest.json, every fx name exists in
     story_fx.py with valid parameters, every bed/sfx exists in the audio bank, and every
     number a viewer reads is traceable to a referenced fact, a data_ref, or an explicit
     number_basis_ko.

Checks
  A file set + ids + order        G vignette backdrop/stage/units
  B top level + hook/loop + era   H story_fx names, ranges, params
  C metadata + sources             I audio bed / sfx palette
  D cut timing + tail + subtitles  J facts + data_refs + number coverage
  E map pins + camera window       K hybrid balance (map vs vignette, no 3 vignettes in a row)
  F map units                      L cross-episode uniqueness
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import hybrid_core as H

HERE = Path(__file__).resolve().parent
SCHEMA_PATH = HERE / "schema.json"
SUB_MAX = 55
LEAD_S = 0.35
WPS = 2.5
YEAR_STATUS = {"attested", "consensus", "debated", "reconstructed", "primary_text"}

EPISODES = [
    ("bible_01_hezekiah_sennacherib", "biblical", 1),
    ("past_01_hannibal_cannae", "historical_war", 2),
    ("modern_01_hormuz_tsmc_chokepoint", "modern_geo", 3),
]

# parameters each story_fx layer requires. Only the keys the renderer needs.
FX_REQUIRED = {
    "fx_day_night_dawn": set(),
    "fx_prayer_pillar_beam": {"x", "y"},
    "fx_siege_pulse_breach": {"x", "y", "radius"},
    "fx_fire_smoke": {"x", "y"},
    "fx_storm_sea_part": {"mode"},
    "fx_scroll_callout": {"x", "y", "speaker", "quote"},
}
FX_ALLOWED = {
    # lon/lat: 지도 컷에서 도시 좌표에 효과를 앉힌다 (x/y 대신)
    "fx_day_night_dawn": {"dawn_angle_deg", "hold_night", "night0", "grade_bottom"},
    "fx_prayer_pillar_beam": {"x", "y", "lon", "lat", "half_apex", "half_top", "warmth"},
    "fx_siege_pulse_breach": {"x", "y", "lon", "lat", "radius", "breach_at", "color"},
    "fx_fire_smoke": {"x", "y", "lon", "lat", "seed", "scale", "wind"},
    "fx_storm_sea_part": {"pts", "mode", "width", "seed"},
    "fx_scroll_callout": {"x", "y", "speaker", "quote", "preset", "source", "max_w",
                          "quote_size", "prefer"},
}

errors: list = []
warnings: list = []
stats = {"episodes": 0, "cuts": 0, "map": 0, "vignette": 0, "pins": 0, "units": 0,
         "fx": 0, "fact_refs": 0, "data_refs": 0, "sub_max": 0, "maps": 0}


def err(where, msg):
    errors.append(f"{where}: {msg}")


def warn(where, msg):
    warnings.append(f"{where}: {msg}")


# ------------------------------------------------------------------ 1. schema
def _type_ok(inst, t):
    if isinstance(t, list):
        return any(_type_ok(inst, x) for x in t)
    return {"object": isinstance(inst, dict), "array": isinstance(inst, list),
            "string": isinstance(inst, str), "boolean": isinstance(inst, bool),
            "null": inst is None,
            "number": isinstance(inst, (int, float)) and not isinstance(inst, bool),
            "integer": isinstance(inst, int) and not isinstance(inst, bool)}.get(t, True)


def schema_validate(inst, sch, root, path, errs):
    """Small JSON-Schema subset, enough for schema.json (no external deps)."""
    if "$ref" in sch:
        ref = sch["$ref"]
        if not ref.startswith("#/"):
            errs.append(f"{path}: only local $ref supported ({ref})")
            return
        node = root
        for part in ref[2:].split("/"):
            node = node[part]
        schema_validate(inst, node, root, path, errs)
        return

    if "const" in sch and inst != sch["const"]:
        errs.append(f"{path}: {inst!r} != const {sch['const']!r}")
    if "enum" in sch and inst not in sch["enum"]:
        errs.append(f"{path}: {inst!r} not in {sch['enum']}")
    t = sch.get("type")
    if t and not _type_ok(inst, t):
        errs.append(f"{path}: type {type(inst).__name__} != {t}")
        return

    if isinstance(inst, dict):
        for k in sch.get("required", []):
            if k not in inst:
                errs.append(f"{path}: missing {k}")
        for k, sub in sch.get("properties", {}).items():
            if k in inst:
                schema_validate(inst[k], sub, root, f"{path}.{k}", errs)
    if isinstance(inst, list):
        if len(inst) < sch.get("minItems", 0):
            errs.append(f"{path}: {len(inst)} items < {sch['minItems']}")
        if "maxItems" in sch and len(inst) > sch["maxItems"]:
            errs.append(f"{path}: {len(inst)} items > {sch['maxItems']}")
        if "items" in sch:
            for i, v in enumerate(inst):
                schema_validate(v, sch["items"], root, f"{path}[{i}]", errs)
    if isinstance(inst, str):
        if len(inst) < sch.get("minLength", 0):
            errs.append(f"{path}: {len(inst)} chars < {sch['minLength']}")
        if "maxLength" in sch and len(inst) > sch["maxLength"]:
            errs.append(f"{path}: {len(inst)} chars > {sch['maxLength']}")
        if "pattern" in sch and not re.search(sch["pattern"], inst):
            errs.append(f"{path}: {inst!r} does not match {sch['pattern']}")
    if isinstance(inst, (int, float)) and not isinstance(inst, bool):
        if "minimum" in sch and inst < sch["minimum"]:
            errs.append(f"{path}: {inst} < {sch['minimum']}")
        if "maximum" in sch and inst > sch["maximum"]:
            errs.append(f"{path}: {inst} > {sch['maximum']}")

    for sub in sch.get("allOf", []):
        schema_validate(inst, sub, root, path, errs)
    if "oneOf" in sch:
        ok, branch_errs = 0, []
        for sub in sch["oneOf"]:
            tmp = []
            schema_validate(inst, sub, root, path, tmp)
            if not tmp:
                ok += 1
            else:
                branch_errs.append(tmp)
        if ok != 1:
            errs.append(f"{path}: {ok} oneOf branches matched (need exactly 1)")
            for tmp in branch_errs:
                errs.extend(tmp[:4])          # say what each branch objected to
    if "not" in sch:
        tmp = []
        schema_validate(inst, sch["not"], root, path, tmp)
        if not tmp:
            errs.append(f"{path}: matches a forbidden shape ({sch['not']})")


# ------------------------------------------------------------------ 2. numbers
KO_UNIT = (("억", 1e8), ("만", 1e4), ("천", 1e3))


def bank_numbers(text):
    t = text or ""
    for unit, mult in KO_UNIT:
        t = re.sub(r"(\d[\d,]*\.?\d*)\s*" + unit,
                   lambda m, mult=mult: f" {float(m.group(1).replace(',', '')) * mult} ", t)
    return {round(float(x.replace(",", "")), 2) for x in re.findall(r"\d[\d,]*\.?\d*", t)}


YEAR_RE = re.compile(r"\b(?:1[5-9]\d\d|20\d\d)\b")
DATE_RE = re.compile(r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|"
                     r"September|October|November|December)\b")


def read_numbers(text):
    t = DATE_RE.sub(" ", text or "")
    t = YEAR_RE.sub(" ", t)
    t = re.sub(r"\bBC\b|\bAD\b", " ", t)
    return [round(float(x.replace(",", "")), 2) for x in re.findall(r"\d[\d,]*\.?\d*", t)]


def question_clause(hook):
    parts = [p.strip() for p in re.split(r"(?<=[.?!])\s+", hook.strip()) if p.strip()]
    return parts[-1] if parts else hook


# ------------------------------------------------------------------ checks
def check_structure(where, doc, schema):
    errs = []
    schema_validate(doc, schema, schema, "$", errs)
    for e in errs:
        err(where, f"schema {e}")


def check_top(where, doc, eid, playlist, order):
    if doc.get("episode_id") != eid:
        err(where, f"episode_id {doc.get('episode_id')!r}")
    if doc.get("playlist") != playlist:
        err(where, f"playlist {doc.get('playlist')!r} != {playlist!r}")
    if doc.get("order") != order:
        err(where, f"order {doc.get('order')} != {order}")
    hook = doc.get("hook_question_en", "")
    loop = doc.get("loop_bridge_en", "")
    clause = question_clause(hook).lower().rstrip("?.! ")
    if clause and clause not in loop.lower():
        err(where, f"loop_bridge_en does not bring the hook back ('{clause}')")
    era = doc.get("era_span", {})
    if era.get("start_year", 0) > era.get("end_year", 0):
        err(where, "era_span start > end")
    if era.get("status") not in YEAR_STATUS:
        err(where, f"era_span status {era.get('status')!r}")
    total = round(sum(c.get("seconds", 0) for c in doc.get("cuts", [])), 2)
    if abs(doc.get("duration_target_s", 0) - total) > 0.05:
        err(where, f"duration_target_s {doc.get('duration_target_s')} != sum {total}")
    if not 55 <= total <= 58:
        err(where, f"total {total}s outside 55–58 s")


def check_metadata(where, doc, playlist):
    md = doc.get("metadata", {})
    if md.get("playlist") != playlist:
        err(where, f"metadata.playlist {md.get('playlist')!r}")
    yt = md.get("youtube_title", "")
    if len(yt) > 100:
        err(where, f"youtube_title {len(yt)} chars > 100")
    if len(md.get("hashtags", [])) < 3:
        err(where, "fewer than 3 hashtags")
    comment = md.get("pinned_sources_comment", "")
    urls = re.findall(r"https?://\S+", comment)
    if not urls:
        err(where, "pinned_sources_comment has no URL")
    bank_urls = {s["url"] for s in H.fact_sources(playlist).values()}
    for u in urls:
        if u not in bank_urls:
            err(where, f"pinned URL not in fact-bank sources: {u}")
    if doc.get("attribution") not in comment:
        warn(where, "attribution line missing from pinned comment")


def check_audio(where, doc, playlist):
    a = doc.get("audio", {})
    if a.get("bed") not in H.beds_for(playlist):
        err(where, f"bed {a.get('bed')!r} not in audio bank for {playlist}")
    ids = H.audio_ids()
    for sid in a.get("sfx_palette", []):
        if sid not in ids:
            err(where, f"sfx {sid!r} not in audio bank")
    for sid in a.get("sfx_palette", []):
        p = H.ROOT / next(e["file"] for e in H.audio()["sfx"] if e["id"] == sid)
        if not p.exists():
            err(where, f"sfx file missing on disk: {sid}")


def check_cut_common(where, doc, c, prev_year):
    n = c.get("n")
    words = len(c.get("narration_1line", "").split())
    est = round(words / WPS, 1)
    if abs(est - c.get("narration_est_s", 0)) > max(0.15, 0.15 * est):
        err(where, f"narration_est_s {c.get('narration_est_s')} != words/{WPS} = {est}")
    want = round(c.get("narration_est_s", 0) + LEAD_S + c.get("tail_s", 0), 1)
    if abs(want - c.get("seconds", 0)) > 0.15:
        err(where, f"seconds {c.get('seconds')} != lead {LEAD_S} + est + tail {want}")
    if not 0.5 <= c.get("tail_s", 0) <= 0.7:
        err(where, f"tail_s {c.get('tail_s')} outside 0.5–0.7")
    sub = c.get("subtitle_1line", "")
    stats["sub_max"] = max(stats["sub_max"], len(sub))
    if len(sub) > SUB_MAX:
        err(where, f"subtitle {len(sub)} chars > {SUB_MAX}")
    if c.get("year_status") not in YEAR_STATUS:
        err(where, f"year_status {c.get('year_status')!r}")
    if c.get("transition_in") not in ("cut", "dissolve", "whip"):
        err(where, f"transition_in {c.get('transition_in')!r}")
    if not c.get("fact_refs"):
        err(where, "no fact_refs")
    rail = c.get("year_rail")
    if c.get("scene") == "map" and rail not in ("land", "off"):
        err(where, f"year_rail {rail!r}")
    if rail == "land" and prev_year is not None and c.get("year_num", 0) < prev_year:
        err(where, f"year rail goes backwards ({prev_year} -> {c.get('year_num')})")


def check_map(where, doc, c, playlist, prev_year):
    stats["map"] += 1
    stats["maps"] += 1
    zoom = c.get("zoom")
    if zoom not in ("wide", "close"):
        err(where, f"zoom {zoom!r}")
    pts = []
    for p in c.get("pins", []):
        stats["pins"] += 1
        try:
            res = H.resolve(p.get("ref", ""), playlist)
        except KeyError as e:
            err(where, f"pin {p.get('ref')!r} — {e}")
            continue
        if list(res["coords"]) != list(p.get("coords", [])):
            err(where, f"pin {p.get('ref')} coords {p.get('coords')} != bank {res['coords']}")
        pts.append(res["coords"])
        if p.get("role") not in ("origin", "arrival", "target", "marker"):
            err(where, f"pin role {p.get('role')!r}")
    if not c.get("pins"):
        err(where, "no pins")
    cam = c.get("camera_mode", {})
    w = cam.get("window", {})
    if pts:
        try:
            calc = H.window_for(pts, zoom)
        except Exception as e:                                   # noqa: BLE001
            err(where, f"window_for failed — {e}")
            calc = None
        if calc:
            for k in ("lon0", "lon1", "top_lat", "bottom_lat"):
                if abs(w.get(k, 0) - calc[k]) > 0.002:
                    err(where, f"window.{k} {w.get(k)} != recomputed {calc[k]}")
    if all(k in w for k in ("lon0", "lon1", "top_lat", "bottom_lat")):
        if not (-180.5 <= w["lon0"] < w["lon1"] <= 180.5):
            err(where, "window lon outside world")
        if not w["bottom_lat"] < w["top_lat"]:
            err(where, "window lat inverted")
        ratio = (H.merc(w["top_lat"]) - H.merc(w["bottom_lat"])) / (w["lon1"] - w["lon0"])
        if abs(ratio - H.ASPECT) > 0.02:
            err(where, f"window aspect {ratio:.3f} != 9:16")
        for ref, pt in zip([p["ref"] for p in c.get("pins", [])], pts):
            if not H.inside(w, pt):
                err(where, f"pin {ref} outside its own window")
    if cam.get("motion") not in ("hold", "push_in", "pull_out", "pan_west", "pan_east"):
        err(where, f"camera motion {cam.get('motion')!r}")
    if not cam.get("note_ko"):
        err(where, "camera note empty")

    units = c.get("units", [])
    for u in units:
        stats["units"] += 1
        a = H.assets().get(u.get("asset_id"))
        if not a:
            err(where, f"asset {u.get('asset_id')!r} not in docu manifest")
            continue
        if u.get("era") != a["era"]:
            err(where, f"{u['asset_id']} era {u.get('era')!r} != {a['era']!r}")
        if u.get("category") != a["category"]:
            err(where, f"{u['asset_id']} category {u.get('category')!r} != {a['category']!r}")
        try:
            res = H.resolve(u.get("anchor_ref", ""), playlist)
        except KeyError as e:
            err(where, f"unit anchor {u.get('anchor_ref')!r} — {e}")
            continue
        if list(res["coords"]) != list(u.get("coords", [])):
            err(where, f"unit {u['asset_id']} coords != anchor bank")
        if not 0.5 <= u.get("h", 0) <= 1.2:
            warn(where, f"unit {u['asset_id']} h {u.get('h')} outside 0.5–1.2")

    gr = c.get("geo_refs", {})
    for pid in gr.get("places", []):
        if pid not in H.places(playlist):
            err(where, f"geo_ref place {pid!r} missing")
    for cid in gr.get("chokepoints", []):
        if cid not in H.chokepoints():
            err(where, f"chokepoint {cid!r} missing")
    for rid in gr.get("shipping_routes", []):
        if rid not in H.routes():
            err(where, f"route {rid!r} missing")
    for pid in gr.get("ports", []):
        route_id, _, port_id = pid.partition("/")
        if route_id not in H.routes():
            err(where, f"route {route_id!r} missing")
        elif not any(p["kind"] == "port" and p["id"] == port_id for p in H.routes()[route_id]["path"]):
            err(where, f"port {port_id!r} not on {route_id!r}")
    pol = gr.get("cliopatria")
    if pol:
        names = {p["name"] for p in json.loads(
            (H.ROOT / "geo_bank" / "historical_war" / "cliopatria_index.json").read_text()
        )["polities"]}
        for name in pol.get("polities", []):
            if name not in names:
                err(where, f"polity {name!r} not in Cliopatria index")
    # year inside optional top-level rail
    rail = doc.get("rail")
    if rail and c.get("year_rail") == "land":
        if not rail["start_year"] <= c.get("year_num", 0) <= rail["end_year"]:
            err(where, f"year {c.get('year_num')} outside rail")
    check_fx(where, c)


def check_vignette(where, doc, c, playlist):
    stats["vignette"] += 1
    bd = H.backdrops().get(c.get("backdrop"))
    if not bd:
        err(where, f"backdrop {c.get('backdrop')!r} not in backdrops_manifest")
        return
    stage = c.get("stage", {})
    if stage.get("y") != bd["stage_y"]:
        err(where, f"stage.y {stage.get('y')} != manifest stage_y {bd['stage_y']}")
    if not stage.get("scale"):
        err(where, "stage.scale missing")
    if len(c.get("units", [])) < 1:
        err(where, "vignette has no unit")
    boxes = []
    for u in c.get("units", []):
        stats["units"] += 1
        a = H.assets().get(u.get("asset_id"))
        if not a:
            err(where, f"asset {u.get('asset_id')!r} not in docu manifest")
            continue
        if u.get("era") != a["era"]:
            err(where, f"{u['asset_id']} era {u.get('era')!r} != {a['era']!r}")
        if u.get("category") != a["category"]:
            err(where, f"{u['asset_id']} category {u.get('category')!r} != {a['category']!r}")
        if not 40 <= u.get("x", 0) <= 1040:
            err(where, f"{u['asset_id']} x {u.get('x')} outside 40–1040")
        if not 0.10 <= u.get("h", 0) <= 0.70:
            err(where, f"{u['asset_id']} h {u.get('h')} outside 0.10–0.70")
        fy = u.get("foot_y", 0)
        if not bd["stage_y"] - 280 <= fy <= bd["stage_y"] + 8:
            err(where, f"{u['asset_id']} foot_y {fy} not on stage {bd['stage_y']}")
        if fy > 1570:
            err(where, f"{u['asset_id']} foot_y {fy} inside subtitle safe band")
        if u.get("depth") not in ("near", "mid", "far"):
            err(where, f"{u['asset_id']} depth {u.get('depth')!r}")
        # renderer geometry: sprite height = h * 1920, width from the asset bbox aspect
        bx = a.get("bbox") or [0, 0, a["canvas"][0], a["canvas"][1]]
        bw, bh = max(1.0, bx[2] - bx[0]), max(1.0, bx[3] - bx[1])
        box_w = u.get("h", 0) * 1920 * bw / bh
        x0, x1 = u.get("x", 0) - box_w / 2, u.get("x", 0) + box_w / 2
        y0 = fy - u.get("h", 0) * 1920
        if x0 < -12 or x1 > 1092:
            err(where, f"{u['asset_id']} box {x0:.0f}..{x1:.0f} runs off the 1080 canvas")
        boxes.append((u["asset_id"], x0, y0, x1, fy, u.get("depth")))
        if y0 < 60:
            warn(where, f"{u['asset_id']} top {y0:.0f} touches the frame edge")
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a1, *ra, d1 = boxes[i]
            a2, *rb, d2 = boxes[j]
            ox = min(ra[2], rb[2]) - max(ra[0], rb[0])
            oy = min(ra[3], rb[3]) - max(ra[1], rb[1])
            if ox > 0 and oy > 0:
                area = ox * oy
                small = min((ra[2] - ra[0]) * (ra[3] - ra[1]),
                            (rb[2] - rb[0]) * (rb[3] - rb[1])) or 1
                if area / small > 0.30:
                    err(where, f"units {a1} and {a2} overlap {100*area/small:.0f}% of the smaller sprite")
    bydepth = {}
    for u in c.get("units", []):
        bydepth.setdefault(u.get("depth"), []).append(u.get("h", 0))
    order = [d for d in ("near", "mid", "far") if d in bydepth]
    for a, b in zip(order, order[1:]):
        if max(bydepth[a]) < min(bydepth[b]):
            err(where, f"depth order broken: {a} sprites smaller than {b} ones")
    if c.get("camera", {}).get("motion") not in ("hold", "push_in", "pull_out", "drift_left", "drift_right"):
        err(where, f"camera motion {c.get('camera', {}).get('motion')!r}")
    if not c.get("camera", {}).get("note_ko"):
        err(where, "camera note empty")
    check_fx(where, c)


def check_fx(where, c):
    names = H.story_fx_names()
    items = c.get("fx", [])
    if not items:
        return
    prev_to = -1.0
    for f in items:
        stats["fx"] += 1
        name = f.get("fx")
        if name not in names:
            err(where, f"fx {name!r} not defined in story_fx.py")
            continue
        frm, to = f.get("from"), f.get("to")
        if not 0.0 <= frm < to <= 1.0:
            err(where, f"{name} range {frm}..{to} invalid")
        params = f.get("params", {})
        have = set(params)
        if "lon" in have and "lat" in have:
            have = (have - {"lon", "lat"}) | {"x", "y"}
        missing = FX_REQUIRED.get(name, set()) - have
        if missing:
            err(where, f"{name} missing params {sorted(missing)}")
        extra = set(params) - FX_ALLOWED.get(name, set())
        if extra:
            err(where, f"{name} unknown params {sorted(extra)}")
        if name == "fx_siege_pulse_breach" and "breach_at" in params:
            # a ring must not pass its breach unless the note says the city falls
            if params["breach_at"] < to and "함락" not in (c.get("camera", {}).get("note_ko", "")) \
                    and c.get("scene") == "map":
                warn(where, "siege ring reaches breach_at on a map cut without a fall note")
        if frm < prev_to:
            warn(where, f"{name} starts before the previous fx ends")
        prev_to = to


BEAT_KINDS = {"arrow", "counter", "fall", "out", "pulse"}


def check_beats(where, c, secs):
    """지도 비트 — 1.5~2 초 간격 사건(화살표/카운터/함락/횃불) + 오프닝 훅."""
    beats = c.get("beats", [])
    prev = None
    for b in beats:
        k = b.get("kind")
        if k not in BEAT_KINDS:
            err(where, f"beat kind {k!r} not in {sorted(BEAT_KINDS)}")
            continue
        t = b.get("t")
        if not isinstance(t, (int, float)) or not 0.0 <= t <= secs - 0.20:
            err(where, f"beat {k} t {t} outside 0..{secs - 0.20:.2f}")
            continue
        if k == "counter":
            for q in ("from", "to", "label"):
                if q not in b:
                    err(where, f"counter beat missing {q}")
            if len(str(b.get("label", ""))) > 26:
                err(where, f"counter label {b.get('label')!r} too long (>26)")
        if k in ("fall", "out") and not ("lon" in b and "lat" in b):
            err(where, f"{k} beat needs lon/lat")
        if k == "arrow" and not 0.6 <= b.get("dur", 0) <= 3.0:
            err(where, f"arrow dur {b.get('dur')} outside 0.6–3.0")
        if k in ("counter", "fall", "out") and prev is not None and t - prev < 1.2:
            warn(where, f"beats {prev:.2f}s → {t:.2f}s closer than 1.2 s")
        if k in ("counter", "fall", "out"):
            prev = t
    op = c.get("opening")
    if op:
        if c.get("n") != 1:
            err(where, "opening hook is only allowed on cut 1")
        for side in ("left", "right"):
            cell = op.get(side, {})
            if not cell.get("value") or not cell.get("label"):
                err(where, f"opening.{side} needs value+label")
        if len(str(op.get("hook", ""))) < 12:
            err(where, "opening hook line missing")
        if not 1.0 <= op.get("dur", 0) <= 3.0:
            err(where, f"opening dur {op.get('dur')} outside 1.0–3.0")


def check_map_alt(where, c, playlist):
    """`--map-only` 대체 컷 — 컷인과 같은 사건을 지도 클로즈업으로 옮긴다."""
    alt = c.get("map_alt")
    if not alt:
        return
    if c.get("scene") != "vignette":
        err(where, "map_alt only on vignette cuts")
        return
    pts = []
    for p in alt.get("pins", []):
        try:
            res = H.resolve(p.get("ref", ""), playlist)
        except KeyError as e:
            err(where, f"map_alt pin {p.get('ref')!r} — {e}")
            continue
        if list(res["coords"]) != list(p.get("coords", [])):
            err(where, f"map_alt pin {p.get('ref')} coords != bank")
        pts.append(res["coords"])
    if not pts:
        err(where, "map_alt needs at least one pin")
        return
    cam = alt.get("camera_mode", {})
    w = cam.get("window", {})
    span = w.get("lon1", 0) - w.get("lon0", 0)
    if not 2.8 <= span <= 14.0:
        err(where, f"map_alt window {span:.2f}° outside the 3–14° closeup band")
    ratio = ((H.merc(w["top_lat"]) - H.merc(w["bottom_lat"])) / span) if span else 0
    if abs(ratio - H.ASPECT) > 0.02:
        err(where, f"map_alt window aspect {ratio:.3f} != 9:16")
    if cam.get("motion") not in ("hold", "push_in", "pull_out", "pan_west", "pan_east"):
        err(where, f"map_alt motion {cam.get('motion')!r}")
    if not cam.get("note_ko"):
        err(where, "map_alt camera note empty")
    check_fx(where, {"fx": alt.get("fx", []), "scene": "map",
                     "camera": {"note_ko": cam.get("note_ko", "")}})
    check_beats(where, {"beats": alt.get("beats", []), "n": c.get("n")}, c["seconds"])


def check_facts(where, c, playlist, facts_all):
    for fid in c.get("fact_refs", []):
        stats["fact_refs"] += 1
        if fid not in facts_all:
            err(where, f"fact {fid!r} not in {playlist} fact bank")
    allowed = set()
    for fid in c.get("fact_refs", []):
        fx = facts_all.get(fid)
        if not fx:
            continue
        blob = " ".join(str(fx.get(k, "")) for k in
                        ("claim_ko", "value_ko", "narration_ko", "subtitle_ko", "caution_ko"))
        blob += " " + " ".join(str(e.get("note_ko", "")) for e in fx.get("evidence", []))
        allowed |= bank_numbers(blob)
    for d in c.get("data_refs", []):
        stats["data_refs"] += 1
        kind, _, ident = d.get("ref", "").partition(":")
        if kind != "chokepoint" or ident not in H.chokepoints():
            err(where, f"data_ref {d.get('ref')!r} is not a bank chokepoint")
            continue
        bank = H.chokepoints()[ident]
        field = d.get("field", "")
        if field == "width_km":
            if bank["width_km"] is None or abs(bank["width_km"] - d["value"]) > 1e-9:
                err(where, f"{ident} width_km {bank['width_km']} != {d['value']}")
        elif field.startswith("eia_flows."):
            yr = field.split(".", 1)[1]
            years = [str(y) for y in bank["eia_flows"]["years"]]
            if yr not in years:
                err(where, f"{ident} has no EIA year {yr}")
            elif abs(bank["eia_flows"]["values"][years.index(yr)] - d["value"]) > 1e-9:
                err(where, f"{ident} EIA {yr} != {d['value']}")
        else:
            err(where, f"data_ref field {field!r} unsupported")
        allowed.add(round(float(d["value"]), 2))
    basis = c.get("number_basis_ko", "")
    explained = bank_numbers(basis)
    for source, text in (("narration", c.get("narration_1line", "")),
                         ("subtitle", c.get("subtitle_1line", ""))):
        bad = [x for x in read_numbers(text)
               if round(x, 2) not in allowed and round(x, 2) not in explained]
        if bad:
            err(where, f"{source} numbers not covered: {bad}")


def check_episode(path, eid, playlist, order):
    where = path.name
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:                                       # noqa: BLE001
        err(where, f"JSON parse failed — {e}")
        return None
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    stats["episodes"] += 1
    check_structure(where, doc, schema)
    check_top(where, doc, eid, playlist, order)
    check_metadata(where, doc, playlist)
    check_audio(where, doc, playlist)

    facts_all = H.facts(playlist)
    declared = {e["id"] for e in json.loads(H.FACTS[playlist].read_text())["episodes"]}
    for fe in doc.get("fact_episodes", []):
        if fe not in declared:
            err(where, f"fact episode {fe!r} not in bank")

    prev_year = None
    cuts = doc.get("cuts", [])
    n_map = sum(1 for c in cuts if c.get("scene") == "map")
    n_vig = sum(1 for c in cuts if c.get("scene") == "vignette")
    if n_map < 5:
        err(where, f"only {n_map} map cuts — a hybrid episode is map-led")
    if n_vig < 2:
        err(where, f"only {n_vig} vignette cut-ins")
    run = 0
    for i, c in enumerate(cuts, start=1):
        cw = f"{where} cut {c.get('n')}"
        stats["cuts"] += 1
        if c.get("n") != i:
            err(cw, f"n {c.get('n')} out of order")
        run = run + 1 if c.get("scene") == "vignette" else 0
        if run >= 3:
            err(cw, "three vignettes in a row — the map disappears")
        check_cut_common(cw, doc, c, prev_year)
        check_facts(cw, c, playlist, facts_all)
        check_beats(cw, c, c["seconds"])
        check_map_alt(cw, c, playlist)
        if c.get("scene") == "map":
            check_map(cw, doc, c, playlist, prev_year)
            if c.get("year_rail") == "land":
                prev_year = c.get("year_num")
        elif c.get("scene") == "vignette":
            check_vignette(cw, doc, c, playlist)

    vig_s = sum(c["seconds"] for c in cuts if c.get("scene") == "vignette")
    total = sum(c["seconds"] for c in cuts) or 1
    share = 100 * vig_s / total
    if not 15 <= share <= 45:
        err(where, f"vignette share {share:.1f}% outside 15–45%")
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)

    expected = {f"{eid}.json" for eid, _, _ in EPISODES}
    present = {p.name for p in HERE.glob("*.json")} - {"schema.json", "hybrid_report.json",
                                                        "selftest_report.json"}
    for name in sorted(expected - present):
        err(name, "missing file")
    for name in sorted(present - expected):
        err(name, "unexpected JSON file in hybrid_v2/")

    docs = {}
    for eid, playlist, order in EPISODES:
        p = HERE / f"{eid}.json"
        if p.exists():
            docs[eid] = check_episode(p, eid, playlist, order)

    hooks = [d.get("hook_question_en") for d in docs.values() if d]
    titles = [d.get("metadata", {}).get("youtube_title") for d in docs.values() if d]
    if len(set(hooks)) != len(hooks):
        err("playlist", "duplicate hook between episodes")
    if len(set(titles)) != len(titles):
        err("playlist", "duplicate youtube_title between episodes")

    print("=" * 72)
    print(f"hybrid: {stats['episodes']} episodes, {stats['cuts']} cuts "
          f"({stats['map']} map / {stats['vignette']} vignette), {stats['pins']} pins, "
          f"{stats['units']} unit placements, {stats['fx']} story_fx layers, "
          f"{stats['fact_refs']} fact refs, {stats['data_refs']} data refs")
    print(f"longest subtitle: {stats['sub_max']} chars (limit {SUB_MAX})")
    for w in warnings:
        print(("WARN  " if args.verbose else "warn  ") + w)
    print(f"warnings: {len(warnings)}   errors: {len(errors)}")
    for e in errors:
        print("ERROR", e)
    print("RESULT:", "PASS" if not errors else "FAIL")
    print("=" * 72)

    if args.json:
        report = {"generated": "scenarios/hybrid_v2/validate_hybrid.py",
                  "schema": "flipcut-hybrid/2.0",
                  "result": "PASS" if not errors else "FAIL",
                  "stats": stats, "errors": errors, "warnings": warnings,
                  "episodes": [{"file": f"scenarios/hybrid_v2/{eid}.json",
                                "playlist": pl, "cuts": len(d.get("cuts", [])),
                                "seconds": d.get("duration_target_s"),
                                "vignette_share_pct": round(100 * sum(
                                    c["seconds"] for c in d["cuts"] if c["scene"] == "vignette")
                                    / d["duration_target_s"], 1),
                                "subtitle_max": max(len(c["subtitle_1line"]) for c in d["cuts"])}
                               for eid, pl, _ in EPISODES if (d := docs.get(eid))]}
        out = HERE / "hybrid_report.json"
        out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"report: {out.relative_to(H.ROOT)}")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
