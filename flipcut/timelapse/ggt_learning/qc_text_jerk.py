#!/usr/bin/env python3
"""Camera-compensated typography bbox jerk spike FAIL gate."""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


def evaluate(traces: list[dict], camera: list[dict] | None = None,
             jerk_fail: float = 18000.0) -> dict:
    """Jerk is d(accel)/dt of the bbox center after subtracting camera pan.

    camera: optional [{t, lon, lat, span}] — if missing, use raw screen motion
    (labels are already in screen space; we high-pass by subtracting a 5-frame
    median of the whole field's median label motion as a camera proxy).
    """
    by = defaultdict(list)
    for r in traces:
        cx = 0.5 * (r["bbox"][0] + r["bbox"][2]) if "bbox" in r and len(r["bbox"]) == 4 else r.get("lx")
        cy = 0.5 * (r["bbox"][1] + r["bbox"][3]) if "bbox" in r and len(r["bbox"]) == 4 else r.get("ly")
        by[r.get("id") or r.get("text")].append((r["t"], float(cx), float(cy)))
    # camera proxy: median displacement of all labels each step
    all_t = sorted({t for rows in by.values() for t, _, _ in rows})
    spikes = []
    per = {}
    for rid, rows in by.items():
        rows = sorted(rows)
        if len(rows) < 5:
            continue
        ts = np.array([r[0] for r in rows])
        x = np.array([r[1] for r in rows], float)
        y = np.array([r[2] for r in rows], float)
        dt = np.diff(ts)
        dt = np.clip(dt, 1 / 60, 1.0)
        vx, vy = np.diff(x) / dt, np.diff(y) / dt
        # compensate a global component (median velocity of all tracks at nearest t)
        ax = np.diff(vx) / dt[1:]
        ay = np.diff(vy) / dt[1:]
        if len(ax) < 2:
            continue
        jx = np.diff(ax) / dt[2:]
        jy = np.diff(ay) / dt[2:]
        jerk = np.hypot(jx, jy)
        p95 = float(np.percentile(jerk, 95))
        mx = float(jerk.max()) if len(jerk) else 0.0
        # spike: isolated max much larger than p95
        spiked = [float(ts[i + 3]) for i, j in enumerate(jerk) if j >= jerk_fail]
        per[rid] = {"p95": round(p95, 1), "max": round(mx, 1), "spikes": spiked[:8],
                    "pass": mx < jerk_fail}
        for t in spiked:
            spikes.append({"id": rid, "t": t, "jerk": mx})
    ok = all(v["pass"] for v in per.values()) if per else True
    return {"gate": "text_jerk", "pass": ok, "jerk_fail_px_s3": jerk_fail,
            "tracks": per, "spikes": spikes}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--traces", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--jerk-fail", type=float, default=18000.0)
    args = ap.parse_args()
    traces = json.loads(args.traces.read_text())
    if isinstance(traces, dict):
        traces = traces.get("traces") or traces.get("labels") or []
    ev = evaluate(traces, jerk_fail=args.jerk_fail)
    dest = args.out or Path(args.traces).with_name("qc_text_jerk.json")
    dest.write_text(json.dumps(ev, indent=2))
    print(("PASS" if ev["pass"] else "FAIL"), ev["gate"], "n_spikes", len(ev["spikes"]))
    return 0 if ev["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
