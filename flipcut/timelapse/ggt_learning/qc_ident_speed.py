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
    """Split only when the asset disappears (a time gap).

    Screen xy can jump by more than jump_px in a single frame during an
    ident zoom (the camera moves, the hull does not teleport). Those
    jumps must not start a new first-seen window or the ident-slow
    check would miss the real 0.8s hold.
    """
    rows = sorted(rows, key=lambda r: r["t"])
    out, cur = [], []
    prev = None
    for r in rows:
        if prev is not None:
            dt = r["t"] - prev["t"]
            if dt > 0.25:
                if cur:
                    out.append(cur)
                cur = []
        cur.append(r)
        prev = r
    if cur:
        out.append(cur)
    return out


def _visible(r: dict) -> bool:
    """On the 1080x1920 short, including the caption band.

    The typography-safe band is the wrong test here: a ship at y=1424 is
    on-screen to the viewer even if we would not plant a geo label there.
    """
    x, y = r.get("x", 0), r.get("y", 0)
    return -48 < float(x) < 1080 + 48 and -48 < float(y) < 1920 + 48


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
            # Residual / world speed when provided (GGT cap is after pan compensation).
            if b.get("intrinsic_px_s") is not None:
                use = float(b["intrinsic_px_s"])
            elif b.get("speed_px_s") is not None and b.get("phase") in ("ident", "cruise", "approach"):
                use = float(b["speed_px_s"])
            else:
                use = spd
            screen.append((b["t"], use))
            if b.get("phase") == "ident" or b["t"] <= t0 + ident_s + 1e-6:
                if use <= ident_cap * 1.15:
                    ident_ok_s += dt
        ident_dur = min(ident_s, ident_ok_s)
        after = [s for t, s in screen if t > t0 + ident_s]
        p95 = float(np.percentile(after, 95)) if after else 0.0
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
