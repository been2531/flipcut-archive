#!/usr/bin/env python3
"""FAIL if a generic English type-name tag appears in label traces."""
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


def evaluate(traces: list[dict]) -> dict:
    hits = []
    for r in traces:
        text = re.sub(r"\s+", " ", str(r.get("text") or "").strip().lower())
        if text in GENERIC:
            hits.append({"t": r.get("t"), "id": r.get("id"), "text": r.get("text")})
    return {"gate": "no_generic_type_tags", "pass": not hits, "hits": hits,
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
    print(("PASS" if ev["pass"] else "FAIL"), ev["gate"], "hits=", ev["hits"][:8])
    return 0 if ev["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
