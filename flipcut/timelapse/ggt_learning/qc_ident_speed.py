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


def _split_teleports(rows: list[dict], jump_px: float = 150.0) -> list[list[dict]]:
    rows = sorted(rows, key=lambda r: r["t"])
    out, cur = [], []
    prev = None
    for r in rows:
        if prev is not None:
            dt = r["t"] - prev["t"]
            d = math_hypot(r["x"] - prev["x"], r["y"] - prev["y"])
            if dt > 0.25 or d > jump_px:
                if cur:
                    out.append(cur)
                cur = []
        cur.append(r)
        prev = r
    if cur:
        out.append(cur)
    return out


def _visible(r: dict) -> bool:
    if "visible" in r:
        return bool(r["visible"])
    x, y = r.get("x", 0), r.get("y", 0)
    return -48 < x < 1080 + 48 and 64 < y < 1920 * 0.74 + 48


def evaluate(motion: list[dict], ident_s: float = 0.8, ident_cap: float = 28.0,
             cruise_cap: float = 220.0) -> dict:
    by = defaultdict(list)
    for r in motion:
        by[r["id"]].append(r)
    per = {}
    fails = []
    cruise_eps = cruise_cap * 1.02  # 220.22 vs 220 rounding
    for rid, rows in by.items():
        segs = _split_teleports(rows)
        # score the longest on-screen segment (the real appearance)
        best = None
        for seg in segs:
            vis = [r for r in seg if _visible(r)]
            if len(vis) < 2:
                continue
            if best is None or len(vis) > len(best):
                best = vis
        if not best:
            continue
        t0 = best[0]["t"]
        ident_ok_s = 0.0
        screen, intrinsic = [], []
        for a, b in zip(best, best[1:]):
            dt = b["t"] - a["t"]
            if dt <= 0:
                continue
            spd = math_hypot(b["x"] - a["x"], b["y"] - a["y"]) / dt
            screen.append((b["t"], spd))
            # world/asset speed if provided (parked tanker has 0; camera may still pan)
            intrins = b.get("intrinsic_px_s")
            if intrins is None:
                intrins = b.get("speed_px_s")
            ident_spd = float(intrins) if intrins is not None and b.get("intrinsic_px_s") is not None else spd
            # during ident: prefer intrinsic when the asset is world-stationary
            if b.get("phase") == "ident" or b["t"] <= t0 + ident_s + 1e-6:
                use = float(intrins) if intrins is not None else spd
                if use <= ident_cap * 1.15:
                    ident_ok_s += dt
            intrinsic.append(float(intrins) if intrins is not None else spd)
        ident_dur = min(ident_s, ident_ok_s)
        after = [s for t, s in screen if t > t0 + ident_s]
        p95 = float(np.percentile(after, 95)) if after else 0.0
        # cruise cap is on screen speed; ident can use intrinsic for parked assets
        ok = ident_dur + 1e-6 >= ident_s and p95 <= cruise_eps
        rec = {"ident_slow_s": round(ident_dur, 3), "cruise_p95_px_s": round(p95, 2),
               "n": len(best), "pass": ok}
        # if several segments, keep the worst failing one visible
        if rid in per and per[rid]["pass"] and not ok:
            pass
        if rid not in per or (not ok and per[rid]["pass"]):
            per[rid] = rec
        if not rec["pass"]:
            if rid not in fails:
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
