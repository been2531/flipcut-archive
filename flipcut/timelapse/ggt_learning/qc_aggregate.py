#!/usr/bin/env python3
"""One QC summary for a rendered episode, with an exit code (request §10.3 / §10.5 P1).

Before this, the CI job ran the motion-strip and audio-pace checks with ``|| true``: their
results were written to JSON and nobody's exit code ever reflected them, so "the render passed"
meant only that the frames were encoded. This collects every sidecar a render writes -

    <ep>*.episode_qc.json      camera / label / border / banding / generic tags
    <ep>*.bot_qc.json          the bot-request gates
    <ep>_qc_motion_strip.json  rhythm strip
    <ep>_qc_audio_pace.json    narration pace
    <ep>*.ref_sim.json         G-REF-SIM-REGRESS
    <ep>*.narr_visual.json     narration -> visual selection (counts, retimes)
    <ep>*.qc_narr_visual.json  pixel coverage / density

into one table with a single verdict and exit code (2 = a FAIL anywhere, 1 = a missing required
sidecar, 0 = ok). ``publish_and_notify`` can call it after collecting the artifacts; the JSON it
writes is the same table, so the Telegram summary and the exit code cannot disagree.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REQUIRED = ("episode_qc", "bot_qc")
OPTIONAL = ("motion_strip", "audio_pace", "ref_sim", "narr_visual", "qc_narr_visual")


def _find(root: Path, ep: str, kind: str) -> Path | None:
    pats = {
        "episode_qc": [f"{ep}.episode_qc.json", f"{ep}_qc.episode_qc.json"],
        "bot_qc": [f"{ep}.bot_qc.json", f"{ep}_qc.bot_qc.json"],
        "motion_strip": [f"{ep}_qc_motion_strip.json", f"{ep}.qc_motion_strip.json"],
        "audio_pace": [f"{ep}_qc_audio_pace.json", f"{ep}.qc_audio_pace.json"],
        "ref_sim": [f"{ep}.ref_sim.json", f"{ep}_qc.ref_sim.json"],
        "narr_visual": [f"{ep}.narr_visual.json", f"{ep}_qc.narr_visual.json"],
        "qc_narr_visual": [f"{ep}.qc_narr_visual.json", f"{ep}_qc.qc_narr_visual.json"],
    }.get(kind, [])
    for name in pats:
        p = root / name
        if p.is_file():
            return p
    return None


def _gate(row) -> str:
    if isinstance(row, dict):
        st = row.get("status") or row.get("pass")
        if isinstance(st, bool):
            return "PASS" if st else "FAIL"
        if st:
            return str(st)
        if row.get("passed") is not None:
            return "PASS" if row["passed"] else "FAIL"
    if isinstance(row, bool):
        return "PASS" if row else "FAIL"
    return str(row)


def summarize(root: Path, ep: str) -> dict:
    out = {"episode": ep, "sections": {}, "fails": [], "missing": []}
    for kind in REQUIRED + OPTIONAL:
        p = _find(root, ep, kind)
        if p is None:
            (out["missing"] if kind in REQUIRED else []).append(kind)
            out["sections"][kind] = {"status": "MISSING" if kind in REQUIRED else "N/A"}
            continue
        try:
            doc = json.loads(p.read_text())
        except Exception as e:
            out["sections"][kind] = {"status": "FAIL", "detail": f"unreadable: {e}"}
            out["fails"].append(f"{kind}: unreadable")
            continue
        if kind == "episode_qc":
            g = {"camera": _gate(doc.get("camera_passed")),
                 "labels": _gate((doc.get("label_gates") or {}).get("pass")),
                 "generic_tags": _gate((doc.get("generic_tags") or {}).get("pass"))}
            st = "FAIL" if "FAIL" in g.values() else "PASS"
            out["sections"][kind] = {"status": st, "gates": g,
                                     "violations": doc.get("violations") or []}
        elif kind == "bot_qc":
            gates = {k: _gate(v) for k, v in (doc.get("gates") or {}).items()}
            fails = [k for k, v in gates.items() if v == "FAIL"]
            warns = [k for k, v in gates.items() if v == "WARN"]
            # A WARN that names only its gate sends the reviewer back to the artifact zip. The
            # gate's own payload goes into the log beside the name, so the CI log says what the
            # number was (a CI sheet cannot carry it and the render zip is the heavy artifact).
            why = {k: (doc.get("gates") or {}).get(k) for k in fails + warns}
            out["sections"][kind] = {"status": "FAIL" if fails else ("WARN" if warns else "PASS"),
                                     "fails": fails, "warns": warns, "n": len(gates),
                                     "why": why}
        elif kind == "motion_strip":
            st = doc.get("status") or ("PASS" if doc.get("pass") else "WARN")
            out["sections"][kind] = {"status": _gate(st),
                                     "checks": [c.get("status") for c in doc.get("checks") or []]}
        elif kind == "audio_pace":
            out["sections"][kind] = {"status": _gate(doc.get("status") or doc.get("pass")),
                                     "detail": doc.get("detail") or doc.get("warnings")}
        elif kind == "ref_sim":
            out["sections"][kind] = {"status": _gate((doc.get("G-REF-SIM-REGRESS") or {}).get("status")),
                                     "detail": (doc.get("G-REF-SIM-REGRESS") or {}).get("detail"),
                                     "S": (doc.get("score") or {}).get("S")}
        elif kind == "narr_visual":
            c = doc.get("counts") or {}
            out["sections"][kind] = {"status": "PASS",
                                     "segments": c.get("segments"),
                                     "with_new_visual": c.get("segments_with_new_visual"),
                                     "ops": c.get("ops"), "retimed": c.get("numbers_retimed")}
        elif kind == "qc_narr_visual":
            gates = {k: _gate(v.get("status")) for k, v in (doc.get("gates") or {}).items()}
            fails = [k for k, v in gates.items() if v == "FAIL"]
            warns = [k for k, v in gates.items() if v == "WARN"]
            out["sections"][kind] = {"status": "FAIL" if fails else ("WARN" if warns else "PASS"),
                                     "gates": gates,
                                     "coverage": (doc.get("coverage_gate") or {}).get("coverage"),
                                     "density_per_min": (doc.get("density") or {}).get("per_min")}
        st = out["sections"][kind]["status"]
        if st == "FAIL":
            out["fails"].append(kind)
    out["status"] = "FAIL" if out["fails"] else ("MISSING" if out["missing"] else "PASS")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Aggregate one episode's QC sidecars.")
    ap.add_argument("--dir", type=Path, required=True, help="directory holding the sidecars")
    ap.add_argument("--episode", action="append", default=None,
                    help="episode id (repeatable); default: every *.episode_qc.json stem")
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args(argv)
    eps = args.episode
    if not eps:
        eps = sorted({p.name.split(".")[0] for p in args.dir.glob("*.episode_qc.json")})
    docs = [summarize(args.dir, e) for e in eps]
    doc = {"schema": "flipcut.qc_aggregate/1.0", "episodes": docs,
           "status": ("FAIL" if any(d["status"] == "FAIL" for d in docs)
                      else ("MISSING" if any(d["status"] == "MISSING" for d in docs) else "PASS"))}
    for d in docs:
        print(f"== {d['episode']}: {d['status']}  fails={d['fails'] or '-'} missing={d['missing'] or '-'}")
        for k, v in d["sections"].items():
            print(f"   {k:16s} {v.get('status'):5s} "
                  + (f"{v.get('detail') or ''}" if v.get("detail") else "")
                  + (f" fails={v['fails']}" if v.get("fails") else "")
                  + (f" warns={v['warns']}" if v.get("warns") else ""))
            for name, payload in (v.get("why") or {}).items():
                print(f"      {name}: {json.dumps(payload, ensure_ascii=False, sort_keys=True)[:600]}")
    txt = json.dumps(doc, ensure_ascii=False, indent=1)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt)
    if doc["status"] == "FAIL":
        return 2
    if doc["status"] == "MISSING":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
