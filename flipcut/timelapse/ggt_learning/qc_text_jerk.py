#!/usr/bin/env python3
"""Camera-compensated typography bbox jerk spike FAIL gate."""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


def _on_screen_anchor(r: dict) -> bool:
    ax, ay = r.get("ax"), r.get("ay")
    if ax is None:
        return True
    return -48 < ax < 1080 + 48 and 64 < ay < 1920 * 0.74 + 48


def evaluate(traces: list[dict], camera: list[dict] | None = None,
             jerk_fail: float = 18000.0) -> dict:
    """Jerk of the *offset* (lx-ax, ly-ay). That residual is already
    camera- and asset-compensated when labels use the same-frame transform.
    Tracks are split on time gaps so a later beat does not look like a hop.
    Off-screen anchors are ignored (place_all clamp is not a typography jump).
    """
    by = defaultdict(list)
    for r in traces:
        if not _on_screen_anchor(r):
            continue
        ox = r.get("ox")
        oy = r.get("oy")
        if ox is None:
            ox = r.get("lx", 0) - r.get("ax", 0)
            oy = r.get("ly", 0) - r.get("ay", 0)
        by[r.get("id") or r.get("text")].append((r["t"], float(ox), float(oy)))
    spikes = []
    per = {}
    for rid, rows in by.items():
        rows = sorted(rows)
        # split on gaps > 0.3s
        segs, cur = [], []
        prev_t = None
        for row in rows:
            if prev_t is not None and row[0] - prev_t > 0.30:
                if cur:
                    segs.append(cur)
                cur = []
            cur.append(row)
            prev_t = row[0]
        if cur:
            segs.append(cur)
        all_j = []
        spiked = []
        for seg in segs:
            if len(seg) < 6:
                continue
            ts = np.array([r[0] for r in seg])
            x = np.array([r[1] for r in seg], float)
            y = np.array([r[2] for r in seg], float)
            dt = np.clip(np.diff(ts), 1 / 60, 1.0)
            vx, vy = np.diff(x) / dt, np.diff(y) / dt
            if len(vx) < 3:
                continue
            ax = np.diff(vx) / dt[1:]
            ay = np.diff(vy) / dt[1:]
            j = np.hypot(np.diff(ax) / dt[2:], np.diff(ay) / dt[2:])
            all_j.extend(j.tolist())
            spiked.extend(float(ts[i + 3]) for i, v in enumerate(j) if v >= jerk_fail)
        if not all_j:
            continue
        arr = np.array(all_j)
        mx = float(arr.max())
        p95 = float(np.percentile(arr, 95))
        per[rid] = {"p95": round(p95, 1), "max": round(mx, 1), "spikes": spiked[:8],
                    "pass": mx < jerk_fail}
        for t_s in spiked:
            spikes.append({"id": rid, "t": t_s})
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
