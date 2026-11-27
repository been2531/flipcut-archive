"""incheon/qa.py
Runs the shared broadcast quality gate (globe_flip/core/quality_gate.py) over
sample frames of the finished cut and prints what it finds.
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, "/workspace/globe_flip")
from core.quality_gate import VisualQualityGate  # noqa: E402

import scene  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def sample_times(step=0.25):
    ts = []
    t = 0.0
    while t < scene.TOTAL:
        ts.append(round(t, 3))
        t += step
    return ts


def contrast_ratio(img, boxes):
    """WCAG ratio between glyph pixels and local background for each text box."""
    import numpy as np
    g = np.asarray(Image.fromarray(img).convert("L")).astype(np.float32) / 255.0
    worst = 99.0
    for (x0, y0, x1, y1) in boxes:
        patch = g[max(0, y0):y1, max(0, x0):x1]
        if patch.size < 40:
            continue
        hi = float(np.percentile(patch, 92))
        lo = float(np.percentile(patch, 35))
        if hi < 0.72:      # text still fading in/out - not a contrast reading
            continue
        worst = min(worst, (hi + 0.05) / (lo + 0.05))
    return worst


def run(times=None, verbose=True):
    times = times or sample_times()
    rows = []
    for t in times:
        img, props, texts, name = scene.render(t)
        pil = Image.fromarray(img)
        res = VisualQualityGate.evaluate_frame_artifacts(pil, props, texts)
        res.update(t=t, scene=name, props=props, texts=texts,
                   contrast=round(contrast_ratio(img, texts), 2))
        rows.append(res)
        if verbose and not res["passed"]:
            print(f"[{t:6.2f}] {name:14s} score={res['quality_score']:5.1f} "
                  f"props={res['props_count']}")
            for v in res["violations"]:
                print("         ", v)
    bad = [r for r in rows if not r["passed"]]
    summary = dict(frames=len(rows), failed=len(bad),
                   min_score=min(r["quality_score"] for r in rows),
                   max_props=max(r["props_count"] for r in rows),
                   min_text_contrast=min(r["contrast"] for r in rows),
                   structural_failures=sum(
                       1 for r in rows
                       if any(not v.startswith("Low contrast") for v in r["violations"])))
    print(json.dumps(summary))
    json.dump(dict(summary=summary, rows=[{k: v for k, v in r.items() if k not in ("props", "texts")}
                                          for r in rows]),
              open(os.path.join(HERE, "out", "qa.json"), "w"), indent=1)
    return rows


if __name__ == "__main__":
    ts = [float(x) for x in sys.argv[1:]] or None
    run(ts)
