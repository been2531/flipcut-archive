#!/usr/bin/env python3
"""QC for the three playlist banks. Nothing is trusted that is not re-read here.

Checks
  1  every JSON parses
  2  bible: 176 places, lon/lat inside the Levant+Mediterranean window, all route
     stops resolvable with a scripture ref, 14 tribes with closed hulls
  3  historical_war: Cliopatria index/snapshot counts, CShapes marked
     non-commercial, snapshot years all present
  4  modern_geo: 15 chokepoints (coords inside their own bbox), EIA flow arrays
     the same length as the year axis, 6 routes whose chokepoint ids exist,
     12 hotspots containing their anchor
  5  audio: 12 beds + 18 sfx, beds at -23.0 LUFS +-0.3, sfx true peak -6 +-0.3,
     loop seam step < 0.05, >=3 beds and >=3 sfx per playlist
  6  playlist_presets.json: 3 playlists, each with rail + map_plate.grading +
     overlays + units + audio; every referenced unit id exists in
     assets_docu/manifest.json; every referenced bed/sfx id exists

    python3 geo_bank/verify.py            # console + bank_report.json
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
WS = ROOT.parent.parent

errors, warnings, info = [], [], []


def ok(cond, msg):
    if not cond:
        errors.append(msg)
    return cond


def warn(cond, msg):
    if not cond:
        warnings.append(msg)
    return cond


def load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:                                  # noqa: BLE001
        errors.append(f"JSON parse failed: {path.relative_to(WS)} — {e}")
        return None


def inside(coords, bbox, pad=1e-6):
    lon, lat = coords[:2]
    return bbox[0] - pad <= lon <= bbox[2] + pad and bbox[1] - pad <= lat <= bbox[3] + pad


def check_bible():
    places = load(HERE / "bible" / "places.json")
    routes = load(HERE / "bible" / "routes.json")
    tribes = load(HERE / "bible" / "tribes.json")
    every = load(HERE / "bible" / "all_places.json")
    src = load(HERE / "bible" / "SOURCE.json")
    if not all([places, routes, tribes, every, src]):
        return
    ok(places["count"] == len(places["places"]) == 176, f"bible places count {places['count']}")
    ok(not places["missing"], f"bible missing keys {places['missing']}")
    ok(places["licence"] == "CC BY 4.0", "bible licence")
    ok(src["commercial_ok"] is True, "bible commercial_ok")
    win = [10.0, 10.0, 60.0, 45.0]
    outside = [p["key"] for p in places["places"] if not inside(p["coords"], win)]
    ok(not outside, f"bible coords outside Levant/Med window: {outside}")
    low = [p["key"] for p in places["places"] if p["confidence"] < 100]
    info.append(f"bible: {len(low)} places with confidence < 100 (renderer should use >=500)")
    ok(every["count"] >= 1300, f"all_places count {every['count']}")
    for r in routes["routes"]:
        ok(r["n_stops"] == len(r["stops"]) >= 7, f"route {r['id']} stops {r['n_stops']}")
        ok(all(s["scripture"] for s in r["stops"]), f"route {r['id']} missing scripture")
        ok(all(s["coords"] for s in r["stops"]), f"route {r['id']} missing coords")
    names = {r["id"] for r in routes["routes"]}
    ok({"exodus", "paul_1", "paul_2", "paul_3", "rev7"} <= names, f"routes present: {names}")
    ok(len(tribes["tribes"]) == 14, f"tribes {len(tribes['tribes'])}")
    for t in tribes["tribes"]:
        ok(t["hull"][0] == t["hull"][-1], f"tribe {t['tribe']} hull not closed")
        ok(t["hull_area_km2"] > 0, f"tribe {t['tribe']} area 0")
        ok(len(t["towns"]) >= 2, f"tribe {t['tribe']} towns {len(t['towns'])}")
    warn(max(t["hull_area_km2"] for t in tribes["tribes"]) < 20000,
         "tribe hulls look like territory areas — they are town footprints")


def check_historical():
    ci = load(HERE / "historical_war" / "cliopatria_index.json")
    csi = load(HERE / "historical_war" / "cshapes_index.json")
    hbm = load(HERE / "historical_war" / "historical_basemaps_index.json")
    src = load(HERE / "historical_war" / "SOURCE.json")
    if not all([ci, csi, hbm, src]):
        return
    ok(ci["commercial_ok"] is True and ci["licence"] == "CC BY 4.0", "cliopatria licence")
    ok(csi["commercial_ok"] is False, "CShapes MUST be flagged non-commercial")
    ok("NC" in csi["licence"], "CShapes licence string must say NC")
    ok(len(ci["polities"]) == ci["count"] > 13000, f"cliopatria index {ci['count']}")
    ok(len(csi["periods"]) == csi["count"] == 710, f"cshapes periods {csi['count']}")
    ok(csi["coverage"].startswith("1886"), "cshapes coverage start")
    years = src["curated_years"]
    for y in years:
        cp = HERE / "historical_war" / "cliopatria_snapshots" / f"{y}.geojson"
        cs = HERE / "historical_war" / "cshapes_snapshots" / f"{y}.geojson"
        ok(cp.exists(), f"missing Cliopatria snapshot {y}")
        ok(cs.exists(), f"missing CShapes snapshot {y}")
        if cp.exists():
            d = load(cp)
            ok(len(d["features"]) >= 60, f"Cliopatria {y} only {len(d['features'])} features")
            ok(d["licence"].startswith("CC BY 4.0"), f"Cliopatria {y} licence")
    ok(len(hbm["years"]) == 30, f"historical-basemaps years {len(hbm['years'])}")
    ok(hbm["licence"] == "GPL-3.0", "historical-basemaps licence")


def check_modern():
    cp = load(HERE / "modern_geo" / "chokepoints.json")
    rt = load(HERE / "modern_geo" / "shipping_routes.json")
    hs = load(HERE / "modern_geo" / "hotspots.json")
    if not all([cp, rt, hs]):
        return
    ok(cp["count"] == len(cp["chokepoints"]) == 15, f"chokepoints {cp['count']}")
    ids = {c["id"] for c in cp["chokepoints"]}
    for c in cp["chokepoints"]:
        ok(inside(c["coords"], c["bbox"]), f"chokepoint {c['id']} anchor outside bbox")
        if c["eia_flows"]:
            ok(len(c["eia_flows"]["values"]) == len(c["eia_flows"]["years"]),
               f"chokepoint {c['id']} flow/value length mismatch")
        for corridor in c["corridors"]:
            ok(corridor in {r["id"] for r in rt["routes"]}, f"chokepoint {c['id']} unknown corridor {corridor}")
    with_flows = sum(1 for c in cp["chokepoints"] if c["eia_flows"])
    info.append(f"modern: {with_flows}/15 chokepoints carry EIA flow series")
    widths = [c["id"] for c in cp["chokepoints"] if c["width_km"]]
    info.append(f"modern: published widths only for {widths}")
    for r in rt["routes"]:
        ok(len(r["path"]) >= 3, f"route {r['id']} too short")
        ok(all(p["coords"] for p in r["path"]), f"route {r['id']} point missing coords")
        for p in r["path"]:
            if p["kind"] == "chokepoint":
                ok(p["id"] in ids, f"route {r['id']} unknown chokepoint {p['id']}")
    for h in hs["hotspots"]:
        ok(inside(h["anchor"], h["bbox"]), f"hotspot {h['id']} anchor outside bbox")
    ok("NOT front lines" in hs["warning"], "hotspot warning missing")


def check_audio():
    m = load(ROOT / "audio_bank" / "manifest.json")
    if not m:
        return
    ok(len(m["beds"]) == 12, f"beds {len(m['beds'])}")
    ok(len(m["sfx"]) == 18, f"sfx {len(m['sfx'])}")
    for pl, n_bed, n_sfx in (("biblical", 4, 6), ("historical_war", 4, 6), ("modern_geo", 4, 6)):
        ok(sum(b["playlist"] == pl for b in m["beds"]) >= max(3, n_bed - 1), f"{pl} beds")
        ok(sum(s["playlist"] == pl for s in m["sfx"]) >= max(3, n_sfx - 1), f"{pl} sfx")
    for b in m["beds"]:
        ok((ROOT / b["file"]).exists(), f"missing bed file {b['file']}")
        ok(b["lufs"] is not None and abs(b["lufs"] + 23.0) <= 0.3, f"bed {b['id']} LUFS {b['lufs']}")
        ok(b["seam_step"] < 0.05, f"bed {b['id']} seam step {b['seam_step']}")
    for s in m["sfx"]:
        ok((ROOT / s["file"]).exists(), f"missing sfx file {s['file']}")
        ok(abs(s["true_peak_dbfs"] + 6.0) <= 0.3, f"sfx {s['id']} peak {s['true_peak_dbfs']}")
    if "distinctness" in m:
        ok(m["distinctness"]["max_xcorr"] < 0.6,
           f"beds too similar: {m['distinctness']['top_pairs'][:2]}")


def check_presets():
    p = load(ROOT / "playlist_presets.json")
    if not p:
        return
    man = load(ROOT / "assets_docu" / "manifest.json") or {"assets": []}
    unit_ids = {a["id"] for a in man["assets"]}
    am = load(ROOT / "audio_bank" / "manifest.json") or {"beds": [], "sfx": []}
    bed_ids = {b["id"] for b in am["beds"]}
    sfx_ids = {s["id"] for s in am["sfx"]}
    ok(set(p["playlists"]) == {"biblical", "historical_war", "modern_geo"}, "preset playlists")
    for name, pl in p["playlists"].items():
        for key in ("geo", "map_plate", "rail", "palette", "units", "audio", "attribution"):
            ok(key in pl, f"preset {name} missing {key}")
        ok("grading" in pl["map_plate"], f"preset {name} missing map_plate.grading")
        ok("overlays" in pl["map_plate"], f"preset {name} missing map_plate.overlays")
        ok(pl["rail"]["start_year"] <= pl["rail"]["end_year"] if isinstance(pl["rail"]["end_year"], int)
           else True, f"preset {name} rail order")
        for era, ids in pl["units"].get("era_map", {}).items():
            bad = [i for i in ids if i not in unit_ids]
            ok(not bad, f"preset {name} unknown unit ids {bad}")
        for role, bid in pl["audio"]["beds"].items():
            if bid in ("default",) or not isinstance(bid, str):
                continue
            ok(bid in bed_ids, f"preset {name} audio.beds.{role} -> {bid}")
        ok(pl["audio"]["beds"]["default"] in bed_ids, f"preset {name} default bed")
        for ev, ids in pl["audio"]["sfx_map"].items():
            bad = [i for i in ids if i not in sfx_ids]
            ok(not bad, f"preset {name} audio.sfx_map.{ev} unknown {bad}")
        ok(pl["audio"]["lufs_final"] == -14.5, f"preset {name} lufs_final")
        info.append(f"preset {name}: rail {pl['rail']['start_year']}..{pl['rail']['end_year']}, "
                    f"grading keys {len(pl['map_plate']['grading'])}, units {sum(len(v) for v in pl['units']['era_map'].values())}")
    lm = {r["source"]: r for r in p["licence_matrix"]}
    csharp = [r for r in p["licence_matrix"] if "CShapes" in r["source"]]
    ok(csharp and csharp[0]["commercial_ok"] is False, "preset licence matrix must flag CShapes NC")


def check_paths():
    required = [
        "playlist_presets.json",
        "geo_bank/bible/places.json", "geo_bank/bible/routes.json", "geo_bank/bible/tribes.json",
        "geo_bank/bible/all_places.json", "geo_bank/bible/raw/ancient.jsonl",
        "geo_bank/historical_war/cliopatria_index.json", "geo_bank/historical_war/cshapes_index.json",
        "geo_bank/historical_war/historical_basemaps_index.json",
        "geo_bank/modern_geo/chokepoints.json", "geo_bank/modern_geo/shipping_routes.json",
        "geo_bank/modern_geo/hotspots.json",
        "data/ne_admin0/ne_10m_admin_0_countries.shp",
        "data/cliopatria/cliopatria_polities_only_v021.geojson",
        "data/cshapes/CShapes-2.0.shp",
        "audio_bank/manifest.json",
        "assets_docu/manifest.json",
    ]
    for rel in required:
        ok((ROOT / rel).exists(), f"missing required file {rel}")


def main():
    check_paths()
    check_bible()
    check_historical()
    check_modern()
    check_audio()
    check_presets()
    report = {"errors": errors, "warnings": warnings, "info": info,
              "status": "PASS" if not errors else "FAIL"}
    (HERE / "bank_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for line in info:
        print("  ·", line)
    for w in warnings:
        print("  ! ", w)
    for e in errors:
        print("  X ", e)
    print(f"\n{report['status']}: {len(errors)} errors, {len(warnings)} warnings")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
