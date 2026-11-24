#!/usr/bin/env python3
"""Negative tests for validate_hybrid.py — prove the validator is not vacuous.

    (cd scenarios/hybrid_v2 && python3 selftest_hybrid.py)

Each case copies a pilot JSON, breaks exactly one thing, runs the real validator and
requires (a) exit code != 0 and (b) a specific error text. All files are restored in a
finally block, and the last step re-runs the validator on the restored set expecting PASS.
Results are written to `selftest_report.json` next to this file.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable

BIBLE = "bible_01_hezekiah_sennacherib.json"
PAST = "past_01_hannibal_cannae.json"
MODERN = "modern_01_hormuz_tsmc_chokepoint.json"


def cut(doc, n):
    return next(c for c in doc["cuts"] if c["n"] == n)


def m_coords(d):
    cut(d, 1)["pins"][0]["coords"] = [35.2, 32.2]


def m_subtitle(d):
    cut(d, 1)["subtitle_1line"] = "X" * 60


def m_tail(d):
    cut(d, 1)["tail_s"] = 0.9


def m_asset(d):
    cut(d, 3)["units"][0]["asset_id"] = "unit_nope_docu"


def m_fact(d):
    cut(d, 2)["fact_refs"] = ["fe.nope"]


def m_backdrop(d):
    cut(d, 2)["backdrop"] = "bg_nope"


def m_stage(d):
    cut(d, 2)["stage"]["y"] = 900


def m_number(d):
    # same word count, so the only thing broken is number provenance
    c = cut(d, 1)
    c["narration_1line"] = c["narration_1line"].replace("722", "999")


def m_sub_number(d):
    cut(d, 1)["subtitle_1line"] = "HORMUZ — 99 KM"


def m_fxname(d):
    cut(d, 4)["fx"][0]["fx"] = "fx_nope"


def m_dataref(d):
    cut(d, 1)["data_refs"][0]["value"] = 30.0


def m_bed(d):
    d["audio"]["bed"] = "bib_temple_sub_60"


def m_fxrange(d):
    cut(d, 4)["fx"][0]["from"] = 0.90
    cut(d, 4)["fx"][0]["to"] = 0.20


def m_fxparams(d):
    cut(d, 7)["fx"][0]["params"].pop("quote", None)


def m_seconds(d):
    cut(d, 4)["seconds"] = round(cut(d, 4)["seconds"] + 1.0, 1)


def m_scene(d):
    cut(d, 1)["scene"] = "vignette"


def m_foot(d):
    cut(d, 5)["units"][0]["foot_y"] = 1600


def m_depth(d):
    # the bigger camp pushed to the back while the smaller one stays in front
    cut(d, 5)["units"][0]["depth"] = "far"      # carthage, h 0.14
    cut(d, 5)["units"][1]["depth"] = "near"     # rome, h 0.13


CASES = [
    (BIBLE, "pin coords drift from bank", m_coords, "coords"),
    (BIBLE, "subtitle over 55 chars", m_subtitle, "> 55"),
    (BIBLE, "tail outside 0.5-0.7 s", m_tail, "tail_s"),
    (BIBLE, "unknown sprite id", m_asset, "not in docu manifest"),
    (BIBLE, "unknown fact id", m_fact, "not in biblical fact bank"),
    (PAST, "unknown backdrop id", m_backdrop, "not in backdrops_manifest"),
    (PAST, "stage.y not from manifest", m_stage, "stage.y"),
    (BIBLE, "uncovered narration number", m_number, "numbers not covered"),
    (MODERN, "uncovered subtitle number", m_sub_number, "numbers not covered"),
    (MODERN, "unknown story_fx name", m_fxname, "not defined in story_fx.py"),
    (MODERN, "data_ref value differs from bank", m_dataref, "width_km"),
    (MODERN, "bed from another playlist", m_bed, "not in audio bank"),
    (MODERN, "fx range inverted", m_fxrange, "range"),
    (MODERN, "fx missing required param", m_fxparams, "missing params"),
    (PAST, "seconds no longer match timing model", m_seconds, "seconds"),
    (MODERN, "map cut declared vignette", m_scene, "oneOf"),
    (BIBLE, "vignette unit in subtitle safe band", m_foot, "foot_y"),
    (PAST, "depth order broken", m_depth, "depth order"),
]


def run_validator():
    return subprocess.run([PY, "validate_hybrid.py"], cwd=HERE,
                          capture_output=True, text=True)


def main():
    originals = {n: (HERE / n).read_bytes() for n in (BIBLE, PAST, MODERN)}
    results = []
    try:
        base = run_validator()
        print(f"baseline: exit {base.returncode}, "
              f"{'PASS' if 'RESULT: PASS' in base.stdout else 'FAIL'}")
        for fname, label, mutate, expect in CASES:
            doc = json.loads(originals[fname])
            mutate(doc)
            (HERE / fname).write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
            r = run_validator()
            caught = r.returncode != 0 and expect in r.stdout
            first = next((ln for ln in r.stdout.splitlines() if ln.startswith("ERROR")), "")
            results.append({"file": fname, "case": label, "expected": expect,
                            "caught": caught, "exit": r.returncode, "first_error": first})
            print(f"  {'CAUGHT ' if caught else 'MISSED '} {label:<42} -> {first[:110]}")
            (HERE / fname).write_bytes(originals[fname])
    finally:
        for n, b in originals.items():
            (HERE / n).write_bytes(b)

    final = run_validator()
    restored = final.returncode == 0 and "RESULT: PASS" in final.stdout
    print(f"restored set: exit {final.returncode}, {'PASS' if restored else 'FAIL'}")
    all_caught = all(r["caught"] for r in results)
    print(f"RESULT: {'PASS' if all_caught and restored else 'FAIL'} — "
          f"{sum(r['caught'] for r in results)}/{len(results)} defects caught")
    (HERE / "selftest_report.json").write_text(json.dumps({
        "generated": "scenarios/hybrid_v2/selftest_hybrid.py",
        "result": "PASS" if all_caught and restored else "FAIL",
        "restored_pass": restored,
        "cases": results,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0 if all_caught and restored else 1


if __name__ == "__main__":
    raise SystemExit(main())
