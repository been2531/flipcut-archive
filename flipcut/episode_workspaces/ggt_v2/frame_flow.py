"""End-to-end motion check on the rendered PNGs (the frames the MP4 is built from).

Camera continuity is measured on the curve; this measures what actually reached
the screen: the mean absolute luminance difference between consecutive frames,
and the frame-to-frame change of that difference. A camera or layout jump shows
up as one frame whose difference is several times the local rate, which is what
the eye reads as a stutter — independently of why it happened.

    python3 frame_flow.py [--from 0 --to 450]
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
SEG = ROOT / "out" / "seg_v2"
OUT = ROOT / "out"


def main(a=0, b=450):
    frames = sorted(SEG.glob("f_*.png"))[a:b]
    prev = None
    diffs = []
    for i, p in enumerate(frames):
        im = np.asarray(Image.open(p).convert("L").resize((270, 480), Image.BILINEAR), np.float32)
        if prev is not None:
            diffs.append(float(np.abs(im - prev).mean()))
        prev = im
    med = statistics.median(diffs)
    spikes = [[i, round(d, 3), round(d / max(1e-6, med), 1)]
              for i, d in enumerate(diffs) if d > 3.0 * med]
    step = [abs(diffs[i] - diffs[i - 1]) for i in range(1, len(diffs))]
    doc = {"frames": len(frames), "pairs": len(diffs),
           "mad_median": round(med, 3), "mad_max": round(max(diffs), 3),
           "spikes_over_3x_median": spikes[:12],
           "step_median": round(statistics.median(step), 3), "step_max": round(max(step), 3),
           "step_max_at": int(np.argmax(step)) + 1}
    (OUT / "frame_flow.json").write_text(json.dumps(doc, indent=1))
    print(json.dumps(doc, indent=1))


if __name__ == "__main__":
    a = int(sys.argv[sys.argv.index("--from") + 1]) if "--from" in sys.argv else 0
    b = int(sys.argv[sys.argv.index("--to") + 1]) if "--to" in sys.argv else 450
    main(a, b)
