#!/usr/bin/env python3
"""PASS if every script-introduced or focus object has a qualifying ident
zoom timed to its line (learned tokens). Sidecar `required` (or an optional
episode spec) is the coverage list; missing ops fail the gate.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def evaluate(sidecar: dict, motion: list[dict] | None = None,
             word_slop_s: float = 0.75, size_frac: float = 0.75) -> dict:
    ops = sidecar.get("ops") or sidecar.get("opportunities") or []
    fails = []
    recs = []
    for op in ops:
        line_t0 = float(op["line_t0"])
        line_t1 = float(op["line_t1"])
        t0 = float(op["t0"])
        t_hold0 = float(op["t_hold0"])
        t_hold1 = float(op["t_hold1"])
        t1 = float(op["t1"])
        hold_s = t_hold1 - t_hold0
        in_s = t_hold0 - t0
        reasons = []
        if t0 < line_t0 - word_slop_s or t0 > line_t1:
            reasons.append(f"zoom start {t0:.2f} not on line [{line_t0:.2f},{line_t1:.2f}]")
        if t_hold1 - 1e-3 > line_t1 + 0.05:
            reasons.append(f"hold ends after line ({t_hold1:.2f} > {line_t1:.2f})")
        if hold_s < 0.35:
            reasons.append(f"hold too short {hold_s:.2f}s")
        if in_s < 0.12:
            reasons.append(f"zoom-in too short {in_s:.2f}s")
        # optional measured size from motion traces
        size_ok = True
        meas = None
        if motion:
            mid = 0.5 * (t_hold0 + t_hold1)
            aid = op.get("asset_id") or ""
            pts = [r for r in motion if abs(r.get("t", -1) - mid) <= 0.2
                   and (not aid or r.get("id") == aid or aid in str(r.get("id") or ""))]
            sizes = []
            for r in pts:
                for k in ("size_px", "canvas_px"):
                    if r.get(k) is not None:
                        sizes.append(float(r[k]))
                        break
            # Motion traces may omit size; do not treat a missing field as 0px.
            if sizes:
                meas = max(sizes)
                tgt = float(op.get("target_px") or 0)
                if tgt and meas < tgt * size_frac:
                    size_ok = False
                    reasons.append(f"size {meas:.0f}px < {size_frac:.0%} of target {tgt:.0f}")
        ok = not reasons
        recs.append({"asset_id": op.get("asset_id"), "beat_id": op.get("beat_id"),
                     "t0": t0, "hold_s": round(hold_s, 3), "in_s": round(in_s, 3),
                     "meas_size_px": meas, "pass": ok, "reasons": reasons})
        if not ok:
            fails.append(op.get("asset_id") or op.get("beat_id"))
    required = list(sidecar.get("required") or [])
    have = {op.get("asset_id") for op in ops}
    missing = [r.get("asset_id") for r in required if r.get("asset_id") not in have]
    for aid in missing:
        fails.append(aid)
    overall = not fails
    return {"gate": "ident_zoom_script", "pass": overall, "n_ops": len(ops),
            "ops": recs, "fails": fails, "required": required, "missing": missing}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sidecar", type=Path, required=True)
    ap.add_argument("--motion", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    side = json.loads(args.sidecar.read_text())
    motion = None
    if args.motion and args.motion.exists():
        raw = json.loads(args.motion.read_text())
        motion = raw.get("motion") or raw.get("traces") or raw
    ev = evaluate(side, motion)
    dest = args.out or args.sidecar.with_name("v8b_qc_ident_zoom.json")
    dest.write_text(json.dumps(ev, indent=2))
    print(("PASS" if ev["pass"] else "FAIL"), ev["gate"], "n=", ev["n_ops"],
          "fails=", ev["fails"])
    return 0 if ev["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
