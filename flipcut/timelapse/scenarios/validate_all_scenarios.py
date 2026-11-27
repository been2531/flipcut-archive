#!/usr/bin/env python3
"""Full-file validation of the historical_war / modern_geo scenario queue.

    python3 scenarios/validate_all_scenarios.py            # 12 files, PASS/FAIL
    python3 scenarios/validate_all_scenarios.py --json     # write validation_report.json
    python3 scenarios/validate_all_scenarios.py --verbose

Nothing is trusted from the builder: every id is looked up again in the bank that owns
it, every pin coordinate is re-resolved from its ref, every camera window is recomputed
against its pins, and every data_ref value is re-read from the EIA series / width field.

Checks
  A  file set — 6 + 6, filenames exactly as the brief lists them, order 1..6
  B  top level — schema, hook question, loop bridge, era span, metadata, attribution
  C  metadata — youtube title <=100 chars, hashtags, pinned sources with a real URL
  D  cuts — numbering, narration, subtitle length <=55, zoom vocab, seconds, total 30-75s
  E  assets — every unit id exists in assets_docu/manifest.json, anchor resolves
  F  geo — every pin ref resolves, coords match, pins inside the computed window,
           window aspect is 9:16 in mercator
  G  cliopatria — polity names cover the cut year, snapshot years exist on disk
  H  modern — chokepoint/hotspot/port ids exist, ports belong to their route
  I  facts — fact ids + fact episodes exist, data_ref values equal the bank value,
             unreferenced cuts carry no non-date numbers
  J  loop — the hook's question clause comes back in loop_bridge_en
"""
from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

import scenario_core as C

SCEN = C.SCEN
SUB_MAX = 55
YEAR_STATUS = {"attested", "consensus", "debated", "reconstructed", "primary_text"}
EPISODES = {
    "historical_war": [
        ("01_punic_hannibal_alps.json", "01_punic_hannibal_alps"),
        ("02_napoleon_austerlitz_waterloo.json", "02_napoleon_austerlitz_waterloo"),
        ("03_ww1_western_front_gallipoli.json", "03_ww1_western_front_gallipoli"),
        ("04_ww2_stalingrad_normandy.json", "04_ww2_stalingrad_normandy"),
        ("05_ww2_pacific_midway.json", "05_ww2_pacific_midway"),
        ("06_korean_war_incheon.json", "06_korean_war_incheon"),
    ],
    "modern_geo": [
        ("01_red_sea_suez_crisis.json", "01_red_sea_suez_crisis"),
        ("02_strait_of_hormuz_chokepoint.json", "02_strait_of_hormuz_chokepoint"),
        ("03_taiwan_strait_chips_chain.json", "03_taiwan_strait_chips_chain"),
        ("04_ukraine_drone_missile_warfare.json", "04_ukraine_drone_missile_warfare"),
        ("05_black_sea_grain_corridor.json", "05_black_sea_grain_corridor"),
        ("06_malacca_strait_chokepoint.json", "06_malacca_strait_chokepoint"),
    ],
}

errors: list = []
warnings: list = []
info: list = []
stats = {"episodes": 0, "cuts": 0, "pins": 0, "units": 0, "fact_refs": 0,
         "data_refs": 0, "sub_max": 0}


def err(where: str, msg: str):
    errors.append(f"{where}: {msg}")


def warn(where: str, msg: str):
    warnings.append(f"{where}: {msg}")



KO_UNIT = (("억", 1e8), ("만", 1e4), ("천", 1e3))


def bank_numbers(text: str) -> set:
    """Digits in a fact-bank string, with Korean 만/천/억 multipliers resolved."""
    t = text or ""
    for unit, mult in KO_UNIT:
        t = re.sub(r"(\d[\d,]*\.?\d*)\s*" + unit,
                   lambda m, mult=mult: f" {float(m.group(1).replace(',', '')) * mult} ", t)
    return {round(float(x.replace(",", "")), 2)
            for x in re.findall(r"\d[\d,]*\.?\d*", t)}


def narration_numbers(text: str) -> list:
    """Numbers a viewer would read, minus dates, years and ordinals."""
    t = re.sub(DAY_MONTH_RE, " ", text)
    t = re.sub(r"\b\d{1,2}(?:st|nd|rd|th)\b", " ", t)          # 38th parallel
    t = re.sub(r"\b(?:1[5-9]\d\d|20\d\d)\b", " ", t)
    return [round(float(x.replace(",", "")), 2)
            for x in re.findall(r"\d[\d,]*\.?\d*", t)]

def merc_span(window: dict) -> float:
    return C.merc(window["top_lat"]) - C.merc(window["bottom_lat"])


def question_clause(hook: str) -> str:
    parts = [p.strip() for p in re.split(r"(?<=[.?!])\s+", hook.strip()) if p.strip()]
    return parts[-1] if parts else hook


DAY_MONTH_RE = (r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|"
                r"September|October|November|December)\b")


def loose_numbers(text: str) -> list:
    t = re.sub(DAY_MONTH_RE, " ", text)
    t = re.sub(r"\b(?:1[5-9]\d\d|20\d\d)\b", " ", t)
    return re.findall(r"\d+", t)


# ------------------------------------------------------------------ checks
def check_file_set(playlist: str):
    d = SCEN / playlist
    if not d.is_dir():
        err(playlist, "folder missing")
        return []
    present = sorted(p.name for p in d.glob("*.json"))
    expected = [name for name, _ in EPISODES[playlist]]
    for name in expected:
        if name not in present:
            err(playlist, f"missing {name}")
    for name in present:
        if name not in expected:
            err(playlist, f"unexpected file {name} (the queue must hold exactly 12 files)")
    return EPISODES[playlist]


def check_episode(playlist: str, path: Path, expect_id: str) -> dict:
    where = f"{playlist}/{path.name}"
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:                                   # noqa: BLE001
        err(where, f"JSON parse failed — {e}")
        return {}
    stats["episodes"] += 1

    # ---- B top level
    if doc.get("schema") != "flipcut-scenario/1.0":
        err(where, f"schema {doc.get('schema')!r}")
    if doc.get("episode_id") != expect_id:
        err(where, f"episode_id {doc.get('episode_id')!r} != {expect_id!r}")
    if doc.get("playlist") != playlist:
        err(where, f"playlist {doc.get('playlist')!r} != folder {playlist!r}")
    for key in ("title_en", "title_ko", "logline_ko", "hook_question_en", "loop_bridge_en",
                "era_span", "metadata", "cuts", "attribution", "audio_bed"):
        if not doc.get(key):
            err(where, f"missing {key}")
    hook = doc.get("hook_question_en", "")
    if not hook.strip().endswith("?"):
        err(where, "hook_question_en is not a question")
    if len(hook.split()) > 24:
        warn(where, f"hook is {len(hook.split())} words — 1.5s read is tight")
    loop = doc.get("loop_bridge_en", "")
    clause = question_clause(hook).lower().rstrip("?.! ")
    if clause and clause not in loop.lower():
        err(where, f"loop_bridge_en does not bring the hook back ('{clause}')")
    era = doc.get("era_span", {})
    for k in ("start_year", "end_year", "label_en", "label_ko", "status"):
        if k not in era:
            err(where, f"era_span missing {k}")
    if era.get("status") not in YEAR_STATUS:
        err(where, f"era_span status {era.get('status')!r}")

    # ---- audio really exists
    beds = {b["id"] for b in C.audio()["beds"] if b["playlist"] == playlist}
    sfx = {s["id"] for s in C.audio()["sfx"] if s["playlist"] == playlist}
    if doc.get("audio_bed") not in beds:
        err(where, f"audio_bed {doc.get('audio_bed')!r} not in audio bank for {playlist}")
    for s in doc.get("sfx_palette", []):
        if s not in sfx:
            err(where, f"sfx {s!r} not in audio bank for {playlist}")

    preset = doc.get("preset", {})
    if preset.get("key") != f"playlists.{playlist}":
        err(where, f"preset.key {preset.get('key')!r}")
    rp = preset.get("rail_preset")
    if rp is not None:
        known = {p["id"] for p in C.presets()["playlists"][playlist]["rail"]["presets"]}
        if rp not in known:
            err(where, f"rail_preset {rp!r} not in playlist presets {sorted(known)}")

    # ---- C metadata
    md = doc.get("metadata", {})
    for k in ("youtube_title", "hashtags", "playlist", "pinned_sources_comment"):
        if k not in md:
            err(where, f"metadata missing {k}")
    yt = md.get("youtube_title", "")
    if not yt:
        err(where, "empty youtube_title")
    elif len(yt) > 100:
        err(where, f"youtube_title {len(yt)} chars > 100")
    if md.get("playlist") != playlist:
        err(where, f"metadata.playlist {md.get('playlist')!r}")
    tags = md.get("hashtags", [])
    if len(tags) < 3:
        err(where, "fewer than 3 hashtags")
    for t in tags:
        if not t.startswith("#") or " " in t:
            err(where, f"bad hashtag {t!r}")
    comment = md.get("pinned_sources_comment", "")
    urls = re.findall(r"https?://\S+", comment)
    if not urls:
        err(where, "pinned_sources_comment has no URL")
    bank_urls = {s["url"] for s in C.fact_sources(playlist).values()}
    for u in urls:
        if u not in bank_urls:
            err(where, f"pinned comment URL not in fact-bank sources: {u}")
    if doc.get("attribution") not in comment:
        warn(where, "attribution line missing from pinned comment")

    # ---- D/E/F/G/H/I per cut
    cuts = doc.get("cuts", [])
    if len(cuts) < 6:
        err(where, f"only {len(cuts)} cuts")
    total = 0.0
    prev_year = None
    rail = doc.get("rail", {})
    for i, c in enumerate(cuts, start=1):
        cw = f"{where} cut {c.get('n')}"
        stats["cuts"] += 1
        if c.get("n") != i:
            err(cw, f"n {c.get('n')} out of order")
        for k in ("title", "title_ko", "year_label", "year_num", "year_status",
                  "narration_1line", "narration_1line_ko", "subtitle_1line",
                  "subtitle_1line_ko", "zoom", "empire_or_route", "pins", "units",
                  "camera_mode", "geo_refs", "fact_refs", "seconds"):
            if k not in c:
                err(cw, f"missing {k}")
        sub = c.get("subtitle_1line", "")
        stats["sub_max"] = max(stats["sub_max"], len(sub))
        if len(sub) > SUB_MAX:
            err(cw, f"subtitle {len(sub)} chars > {SUB_MAX}")
        if not sub:
            err(cw, "empty subtitle_1line")
        if c.get("zoom") not in ("wide", "close"):
            err(cw, f"zoom {c.get('zoom')!r}")
        if c.get("year_status") not in YEAR_STATUS:
            err(cw, f"year_status {c.get('year_status')!r}")
        secs = c.get("seconds", 0)
        if not isinstance(secs, (int, float)) or secs <= 0:
            err(cw, f"seconds {secs!r}")
        total += secs or 0

        # ---- E assets — every cut carries a sprite unless it declares why not
        if not c.get("units"):
            declared = {u.get("n") for u in doc.get("unitless_cuts", [])}
            if c.get("n") not in declared:
                err(cw, "no unit placement and not declared in unitless_cuts")
        # ---- E assets
        for u in c.get("units", []):
            stats["units"] += 1
            aid = u.get("asset_id")
            if aid not in C.assets():
                err(cw, f"asset {aid!r} not in manifest")
                continue
            try:
                res = C.resolve(u.get("anchor_ref", ""), playlist)
            except KeyError as e:
                err(cw, f"unit anchor {u.get('anchor_ref')!r} — {e}")
                continue
            if list(res["coords"]) != list(u.get("coords", [])):
                err(cw, f"unit {aid} coords {u.get('coords')} != bank {res['coords']}")
            if u.get("era") != C.assets()[aid]["era"]:
                err(cw, f"unit {aid} era tag {u.get('era')!r} != manifest")
            if not (0.5 <= float(u.get("h", 0)) <= 1.2):
                warn(cw, f"unit {aid} height {u.get('h')} outside 0.5–1.2")

        # ---- F geo
        pins = c.get("pins", [])
        pts = []
        for p in pins:
            stats["pins"] += 1
            try:
                res = C.resolve(p.get("ref", ""), playlist)
            except KeyError as e:
                err(cw, f"pin {p.get('ref')!r} — {e}")
                continue
            if list(res["coords"]) != list(p.get("coords", [])):
                err(cw, f"pin {p.get('ref')} coords {p.get('coords')} != bank {res['coords']}")
            pts.append(res["coords"])
            if p.get("role") not in ("origin", "arrival", "target", "marker"):
                err(cw, f"pin role {p.get('role')!r}")
        if not pins:
            err(cw, "no pins")
        cam = c.get("camera_mode", {})
        w = cam.get("window", {})
        for k in ("lon0", "lon1", "top_lat", "bottom_lat"):
            if k not in w:
                err(cw, f"window missing {k}")
        if all(k in w for k in ("lon0", "lon1", "top_lat", "bottom_lat")):
            if not (-180.5 <= w["lon0"] < w["lon1"] <= 180.5):
                err(cw, f"window lon {w['lon0']}..{w['lon1']} outside world")
            if not (w["bottom_lat"] < w["top_lat"]):
                err(cw, f"window lat inverted {w['bottom_lat']}..{w['top_lat']}")
            if w["top_lat"] > 85 or w["bottom_lat"] < -85:
                err(cw, "window beyond mercator limits")
            ratio = merc_span(w) / (w["lon1"] - w["lon0"])
            if abs(ratio - C.ASPECT) > 0.02:
                err(cw, f"window aspect {ratio:.3f} != 9:16 ({C.ASPECT:.3f})")
            for res_pt, p in zip(pts, pins):
                if not C.inside(w, res_pt):
                    err(cw, f"pin {p.get('ref')} outside its own camera window")
            if cam.get("motion") not in ("hold", "push_in", "pull_out",
                                         "pan_west", "pan_east"):
                err(cw, f"motion {cam.get('motion')!r}")

        # ---- G cliopatria
        pol = c.get("geo_refs", {}).get("cliopatria", {})
        year = c.get("year_num")
        names = pol.get("polities", [])
        for n in names:
            if not any(p["name"] == n and p["from_year"] <= year <= p["to_year"]
                       for p in C.polities()):
                err(cw, f"polity {n!r} does not cover {year}")
        snap = pol.get("snapshot")
        if snap is not None and snap not in C.snapshot_years():
            err(cw, f"snapshot {snap} not on disk")
        if playlist == "historical_war" and not names:
            warn(cw, "historical cut with no Cliopatria polity")
        if playlist == "modern_geo" and names:
            warn(cw, "modern cut references Cliopatria polities")

        # ---- H modern geo
        gr = c.get("geo_refs", {})
        for cid in gr.get("chokepoints", []):
            if cid not in C.chokepoints():
                err(cw, f"chokepoint {cid!r} missing")
        for hid in gr.get("hotspots", []):
            if hid not in C.hotspots():
                err(cw, f"hotspot {hid!r} missing")
        for pid in gr.get("ports", []):
            route_id, _, port_id = pid.partition("/")
            if route_id not in C.routes():
                err(cw, f"route {route_id!r} missing")
            elif not any(p["kind"] == "port" and p["id"] == port_id
                         for p in C.routes()[route_id]["path"]):
                err(cw, f"port {port_id!r} not on {route_id!r}")
        for rid in gr.get("shipping_routes", []):
            if rid not in C.routes():
                err(cw, f"shipping route {rid!r} missing")

        # ---- I facts
        facts = C.facts(playlist)
        for fid in c.get("fact_refs", []):
            stats["fact_refs"] += 1
            if fid not in facts:
                err(cw, f"fact {fid!r} not in fact bank")
        for d in c.get("data_refs", []):
            stats["data_refs"] += 1
            kind, _, ident = d.get("ref", "").partition(":")
            if kind != "chokepoint" or ident not in C.chokepoints():
                err(cw, f"data_ref {d.get('ref')!r} is not a bank chokepoint")
                continue
            bank = C.chokepoints()[ident]
            field = d.get("field", "")
            if field == "width_km":
                if bank["width_km"] is None or abs(bank["width_km"] - d["value"]) > 1e-9:
                    err(cw, f"{ident} width_km {bank['width_km']} != {d['value']}")
            elif field.startswith("eia_flows."):
                yr = field.split(".", 1)[1]
                years = [str(y) for y in bank["eia_flows"]["years"]]
                if yr not in years:
                    err(cw, f"{ident} has no EIA year {yr}")
                elif abs(bank["eia_flows"]["values"][years.index(yr)] - d["value"]) > 1e-9:
                    err(cw, f"{ident} EIA {yr} != {d['value']}")
            else:
                err(cw, f"data_ref field {field!r} unsupported")
        # every number a viewer reads must come from a referenced fact, a data_ref,
        # or be explained in the cut's own camera note (derivations, unit conflicts)
        allowed: set = set()
        for fid in c.get("fact_refs", []):
            fx = facts.get(fid)
            if not fx:
                continue
            blob = " ".join(str(fx.get(k, "")) for k in
                            ("claim_ko", "value_ko", "narration_ko", "subtitle_ko"))
            blob += " " + " ".join(str(e.get("note_ko", "")) for e in fx.get("evidence", []))
            allowed |= bank_numbers(blob)
        for d in c.get("data_refs", []):
            allowed.add(round(float(d["value"]), 2))
        note = c.get("camera_mode", {}).get("note_ko", "") + " " + c.get("note_ko", "")
        explained = bank_numbers(note)
        unexplained = [n for n in narration_numbers(c.get("narration_1line", ""))
                       if round(n, 2) not in allowed and round(n, 2) not in explained]
        if unexplained:
            err(cw, f"numbers not covered by any fact/data ref: {unexplained}")

        if not c.get("fact_refs") and not c.get("data_refs"):
            digits = loose_numbers(c.get("narration_1line", ""))
            if digits:
                err(cw, f"unreferenced cut carries numbers {digits}")
            if not c.get("camera_mode", {}).get("note_ko"):
                err(cw, "unreferenced cut without a note explaining why")

        rail_mode = c.get("year_rail", "land")
        if rail_mode not in ("land", "off"):
            err(cw, f"year_rail {rail_mode!r}")
        if rail_mode == "land" and year is not None:
            if prev_year is not None and year < prev_year:
                err(cw, f"year rail goes backwards ({prev_year} -> {year})")
            prev_year = year
            r0, r1 = rail.get("start_year"), rail.get("end_year")
            if isinstance(r0, int) and isinstance(r1, int) and not (r0 <= year <= r1):
                err(cw, f"year {year} outside rail {r0}..{r1}")

    dts = doc.get("duration_target_s")
    if not isinstance(dts, (int, float)) or abs(dts - total) > 0.01:
        err(where, f"duration_target_s {dts} != sum(cut seconds) {round(total, 2)}")
    if not 30 <= total <= 75:
        err(where, f"total {total}s outside playlist range 30–75s")
    return doc


def check_cross(playlist: str, docs: dict):
    """Episode ids, orders, hook uniqueness across the playlist."""
    orders = [d.get("order") for d in docs.values() if d]
    if sorted(orders) != list(range(1, len(EPISODES[playlist]) + 1)):
        err(playlist, f"orders {orders} are not 1..{len(EPISODES[playlist])}")
    hooks = [d.get("hook_question_en") for d in docs.values() if d]
    if len(set(hooks)) != len(hooks):
        err(playlist, "duplicate hook between episodes")
    titles = [d.get("metadata", {}).get("youtube_title") for d in docs.values() if d]
    if len(set(titles)) != len(titles):
        err(playlist, "duplicate youtube_title between episodes")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true", help="write validation_report.json")
    ap.add_argument("--verbose", action="store_true")
    args = ap.parse_args(argv)

    docs_by_playlist = {}
    for playlist in EPISODES:
        docs = {}
        for name, eid in check_file_set(playlist):
            path = SCEN / playlist / name
            if path.exists():
                docs[eid] = check_episode(playlist, path, eid)
        check_cross(playlist, docs)
        docs_by_playlist[playlist] = docs

    print("=" * 72)
    print(f"scenarios: {stats['episodes']} episodes, {stats['cuts']} cuts, "
          f"{stats['pins']} pins, {stats['units']} unit placements, "
          f"{stats['fact_refs']} fact refs, {stats['data_refs']} data refs")
    print(f"longest subtitle: {stats['sub_max']} chars (limit {SUB_MAX})")
    for w in warnings:
        if args.verbose:
            print("WARN ", w)
    print(f"warnings: {len(warnings)}   errors: {len(errors)}")
    for e in errors:
        print("ERROR", e)
    print("RESULT:", "PASS" if not errors else "FAIL")
    print("=" * 72)

    if args.json:
        report = {
            "generated": "validate_all_scenarios.py",
            "result": "PASS" if not errors else "FAIL",
            "stats": stats,
            "errors": errors,
            "warnings": warnings,
            "episodes": {
                pl: [{"file": f"{pl}/{eid}.json",
                      "title": d.get("title_ko"),
                      "cuts": len(d.get("cuts", [])),
                      "seconds": d.get("duration_target_s"),
                      "subtitle_max": max((len(c["subtitle_1line"]) for c in d.get("cuts", [])),
                                          default=0)}
                     for eid, d in docs.items() if d]
                for pl, docs in docs_by_playlist.items()
            },
        }
        out = SCEN / "validation_report.json"
        out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"report: {out.relative_to(C.ROOT)}")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
