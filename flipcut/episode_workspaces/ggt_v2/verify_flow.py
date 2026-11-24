"""Continuity audit of the joined MP4: motion smoothness + element disappearances.

    python3 verify_flow.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import av

MP4 = Path("/workspace/downloads/uk_v2_83s_full.mp4")
ROOT = Path(__file__).resolve().parent


def main():
    prev = None
    md = []
    with av.open(str(MP4)) as c:
        st = c.streams.video[0]
        for fr in c.decode(st):
            a = fr.to_ndarray(format="gray").astype(np.int16)[::4, ::4]
            if prev is not None:
                md.append(float(np.abs(a - prev).mean()))
            prev = a
    md = np.array(md)
    d = np.diff(md)
    print("frames", len(md) + 1, "mean diff p50 %.2f p95 %.2f max %.2f" %
          (np.percentile(md, 50), np.percentile(md, 95), md.max()))
    frozen = [(i / 30, round(float(md[i]), 3)) for i in range(len(md)) if md[i] < 0.25]
    print("near-freeze frames (<0.25):", frozen[:12], "count", len(frozen))
    # a snap = a frame whose change is far outside its own neighbourhood
    spikes = []
    for i in range(3, len(md) - 3):
        loc = np.median(md[i - 3:i + 4])
        if md[i] > max(1.2, loc * 2.2) and md[i] - loc > 1.0:
            spikes.append((round(i / 30, 2), round(float(md[i]), 2), round(float(loc), 2)))
    print("isolated spikes (frame change > 2.2x its neighbourhood):", spikes)

    counts = json.loads((ROOT / "out" / "full_layer_counts.json").read_text())[:len(md) + 1]
    drops, rises = [], []
    for i in range(1, len(counts)):
        dd = counts[i] - counts[i - 1]
        if dd <= -2:
            drops.append((round(i / 30, 2), counts[i - 1], counts[i]))
        if dd >= 2:
            rises.append((round(i / 30, 2), counts[i - 1], counts[i]))
    print("overlay count drops >=2 in one frame:", drops[:20], "count", len(drops))
    print("overlay count rises >=2 in one frame:", rises[:20], "count", len(rises))
    json.dump({"md": [round(float(v), 3) for v in md], "spikes": spikes,
               "drops": drops, "rises": rises},
              open(ROOT / "out" / "flow_audit.json", "w"))


if __name__ == "__main__":
    main()
