#!/usr/bin/env python3
"""Type-tag gate: a generic type name may appear once, briefly, on first appearance.

The GGT projector's `fast_object_identification` rule (ggt_flag_callout_visual.json):
"first appearance of a type: 1.0-1.5 s short name tag + brief sprite scale pop; omit on
repeats of the same type". The gate does not forbid the learned tags - it forbids the two
things that rule rules out:

  * the same type named again (a repeat: a second run of the same generic text), and
  * the tag staying up like a permanent caption (a run longer than the learned hold+fade).

So one run of 1.0-1.5 s per type is what a reference episode shows, and that is what this
gate accepts. ``pass`` is False when a generic type is repeated or held past that window;
the sampled frames of the accepted window are reported in ``tags`` for the record.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

GENERIC = {
    "missile", "missiles", "drone", "drones", "tanker", "tankers",
    "container ship", "container", "aircraft", "ship", "ships",
    "fighter", "bomber", "jet", "jets", "plane", "planes",
}

# The learned hold (ggt.ident_tag.hold_s = 1.3 s) plus the typography exit fade (0.2 s) is
# the longest a first-appearance type tag may be read; the short end is the label module's
# minimum read time (typography.min_dwell_s = 1.0 s). One sample of the gate cadence is the
# edge tolerance: a run of 1.0 s reads as 0.8-1.2 s at 0.2 s samples, and the window stays
# 1.0-1.5 s on the timeline.
MIN_TAG_S = 1.0
MAX_TAG_S = 1.5
DEFAULT_DT = 0.2   # the gate replay's sample step (also the edge tolerance)


def _norm(text) -> str:
    return re.sub(r"\s+", " ", str(text or "").strip().lower())


def _runs(rows: list[dict], dt: float) -> list[list[dict]]:
    """Visible runs (alpha >= 0.5) of one text, in time order."""
    runs: list[list[dict]] = []
    cur: list[dict] = []
    for r in sorted(rows, key=lambda x: float(x.get("t") or 0.0)):
        if cur and float(r["t"]) - float(cur[-1]["t"]) > 2.0 * dt:
            runs.append(cur)
            cur = []
        if float(r.get("alpha", 1.0) if r.get("alpha") is not None else 1.0) >= 0.5:
            cur.append(r)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return runs


def _span(run: list[dict], dt: float) -> float:
    if not run:
        return 0.0
    if len(run) == 1:
        return dt
    return float(run[-1]["t"]) - float(run[0]["t"]) + dt


def evaluate(traces: list[dict], min_s: float = MIN_TAG_S, max_s: float = MAX_TAG_S,
             dt: float = DEFAULT_DT) -> dict:
    by_text: dict[str, list[dict]] = {}
    for r in traces:
        key = _norm(r.get("text"))
        if key in GENERIC:
            by_text.setdefault(key, []).append(r)

    tol = max(1e-6, float(dt))
    tags, bad = [], []
    for key, rows in sorted(by_text.items()):
        runs = _runs(rows, dt)
        spans = [round(_span(run, dt), 2) for run in runs]
        tags.append({"text": (rows[0].get("text") or "").strip(), "runs": len(runs),
                     "hold_s": spans, "t0": [round(float(run[0]["t"]), 2) for run in runs],
                     "samples": len(rows)})
        if len(runs) > 1:
            # A repeat: the reference names a type once ("cape container is a repeat so no tag").
            bad.append({"text": rows[0].get("text"), "reason": "repeated", "runs": len(runs),
                        "t0": [round(float(run[0]["t"]), 2) for run in runs], "hold_s": spans})
            continue
        if not spans:
            continue
        held = spans[0]
        if held < min_s - tol or held > max_s + tol:
            bad.append({"text": rows[0].get("text"),
                        "reason": "hold_out_of_window", "hold_s": held,
                        "window_s": [min_s, max_s], "t0": round(float(runs[0][0]["t"]), 2)})
    return {"gate": "no_generic_type_tags", "pass": not bad,
            "policy": "once per type, 1.0-1.5 s on first appearance; repeats and permanent tags fail",
            "window_s": [min_s, max_s], "window_tol_s": tol,
            "types": len(tags), "tags": tags, "violations": bad[:8],
            "hits": [{"t": r.get("t"), "id": r.get("id"), "text": r.get("text")}
                     for rows in by_text.values() for r in rows][:12],
            "n_traces": len(traces)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--traces", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    raw = json.loads(args.traces.read_text())
    traces = raw.get("traces") or raw.get("labels") or raw
    ev = evaluate(traces)
    dest = args.out or args.traces.with_name("v8b_qc_generic_tags.json")
    dest.write_text(json.dumps(ev, indent=2))
    print(("PASS" if ev["pass"] else "FAIL"), ev["gate"], "types=", ev["types"],
          "violations=", ev["violations"][:4])
    return 0 if ev["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
