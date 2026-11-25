#!/usr/bin/env python3
"""PASS if first-seen ident window is >=0.8s under the ident speed cap
and in-cruise screen speed p95 is <= GGT asset p90 cap.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


def evaluate(motion: list[dict], ident_s: float = 0.8, ident_cap: float = 28.0,
             cruise_cap: float = 220.0) -> dict:
    by = defaultdict(list)
    for r in motion:
        by[r["id"]].append(r)
    per = {}
    fails = []
    for rid, rows in by.items():
        rows = sorted(rows, key=lambda r: r["t"])
        t0 = rows[0]["t"]
        speeds = []
        ident_ok_s = 0.0
        for a, b in zip(rows, rows[1:]):
            dt = b["t"] - a["t"]
            if dt <= 0:
                continue
            spd = math_hypot(b["x"] - a["x"], b["y"] - a["y"]) / dt
            speeds.append((b["t"], spd))
            if b["t"] <= t0 + ident_s + 1e-6 and spd <= ident_cap * 1.15:
                ident_ok_s += dt
        ident_dur = min(ident_s, ident_ok_s)
        after = [s for t, s in speeds if t > t0 + ident_s]
        p95 = float(np.percentile(after, 95)) if after else 0.0
        ok = ident_dur + 1e-6 >= ident_s and p95 <= cruise_cap
        per[rid] = {"ident_slow_s": round(ident_dur, 3), "cruise_p95_px_s": round(p95, 2), "pass": ok}
        if not ok:
            fails.append(rid)
    return {"gate": "ident_and_speed", "pass": (not fails), "ident_s": ident_s,
            "ident_cap_px_s": ident_cap, "cruise_cap_px_s": cruise_cap,
            "tracks": per, "fails": fails}


def math_hypot(a, b):
    return float((a * a + b * b) ** 0.5)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--motion", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--ident-s", type=float, default=0.8)
    ap.add_argument("--ident-cap", type=float, default=28.0)
    ap.add_argument("--cruise-cap", type=float, default=220.0)
    args = ap.parse_args()
    rows = json.loads(args.motion.read_text())
    if isinstance(rows, dict):
        rows = rows.get("motion") or rows.get("traces") or []
    ev = evaluate(rows, args.ident_s, args.ident_cap, args.cruise_cap)
    dest = args.out or args.motion.with_name("qc_ident_speed.json")
    dest.write_text(json.dumps(ev, indent=2))
    print(("PASS" if ev["pass"] else "FAIL"), ev["gate"], ev["fails"], ev["tracks"])
    return 0 if ev["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
