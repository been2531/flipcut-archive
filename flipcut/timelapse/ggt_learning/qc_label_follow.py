#!/usr/bin/env python3
"""PASS if same-frame lock residual (label vs ax+ox, ay+oy) p95 <= 2px @1080."""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


def evaluate(traces: list[dict], cap_px: float = 2.0) -> dict:
    by: dict[str, list] = defaultdict(list)
    for r in traces:
        if r.get("kind") == "place" and not r.get("id", "").startswith(("container", "tanker", "missile", "drone", "callout", "asia", "cape", "galaxy")):
            # still include follow ids explicitly below
            pass
        by[r["id"]].append(r)
    per = {}
    fails = []
    for rid, rows in by.items():
        rows = sorted(rows, key=lambda r: r["t"])
        # only moving-asset follow tracks (offset should be stable)
        follow_like = any(k in rid for k in ("container", "tanker", "missile", "drone", "galaxy", "callout", "asia", "cape"))
        if not follow_like:
            continue
        # Same-frame lock: the label must sit on (ax+ox, ay+oy). Collision
        # hops change the offset on purpose; that is typography, not lag.
        dev = []
        for r in rows:
            dx = float(r["lx"]) - float(r["ax"]) - float(r["ox"])
            dy = float(r["ly"]) - float(r["ay"]) - float(r["oy"])
            dev.append((dx * dx + dy * dy) ** 0.5)
        p95 = float(np.percentile(dev, 95)) if dev else 0.0
        rec = {"n": int(len(dev)), "p95_px": round(p95, 3), "pass": p95 <= cap_px}
        per[rid] = rec
        if not rec["pass"]:
            fails.append(rid)
    overall = all(v["pass"] for v in per.values()) if per else True
    return {"gate": "label_follow_offset", "pass": overall, "cap_px": cap_px,
            "tracks": per, "fails": fails}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--traces", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--cap-px", type=float, default=2.0)
    args = ap.parse_args()
    traces = json.loads(args.traces.read_text())
    if isinstance(traces, dict):
        traces = traces.get("traces") or traces.get("labels") or []
    ev = evaluate(traces, args.cap_px)
    dest = args.out or args.traces.with_name("qc_label_follow.json")
    dest.write_text(json.dumps(ev, indent=2))
    print(("PASS" if ev["pass"] else "FAIL"), ev["gate"], "fails=", ev["fails"], "tracks", ev["tracks"])
    return 0 if ev["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
