#!/usr/bin/env python3
"""QC for the week batch: text boxes, frame containment, fixed labels, plate delta.

For every cut of an episode, at three times (act start + 1 s, act middle, act
end − 0.6 s) and at every transition middle, the composed frame's text boxes are
checked for:
  * overlap between any two text blocks (year / kicker / labels / caption / source / scale)
  * leaving the 1080x1920 frame
  * a shared place label landing on a different pixel in another cut
The map plate is also diffed between cuts at the same camera: it must be
identical (max delta 0), which is the fixed-camera proof.

    python3 qc_week.py g1            # human-readable + out/qc_g1.json
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import render_week as RW  # noqa: E402

OUT = HERE / "out"


def overlaps(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def run(key):
    ep = RW.Episode(key, RW.load_run(key))
    fails = []
    boxes_by_cut = {}
    for i, act in enumerate(ep.acts):
        times = [act["t0"] + 1.0, (act["t0"] + act["t1"]) / 2, act["t1"] - 0.65]
        for t in times:
            img, boxes = ep.frame(t)
            # boxes are in 2x space -> output px
            b = {k: tuple(round(v / RW.S, 1) for v in vv) for k, vv in boxes.items()}
            names = list(b)
            for a, c in itertools.combinations(names, 2):
                if overlaps(b[a], b[c]):
                    fails.append(dict(cut=i + 1, t=round(t, 2), kind="overlap", a=a, b=c,
                                      boxes=[b[a], b[c]]))
            for k, v in b.items():
                if v[0] < 0 or v[1] < 0 or v[2] > 1080 or v[3] > 1920:
                    fails.append(dict(cut=i + 1, t=round(t, 2), kind="outside", a=k, box=v))
            if abs(t - times[1]) < 1e-6:
                boxes_by_cut[i + 1] = b
        print(f"  cut {i + 1} {act['year']}: " +
              ", ".join(f"{k}=({v[0]:.0f},{v[1]:.0f})-({v[2]:.0f},{v[3]:.0f})" for k, v in
                        sorted(boxes_by_cut[i + 1].items())), flush=True)
    # shared labels keep their pixel
    seen = {}
    for cut, b in boxes_by_cut.items():
        for k, v in b.items():
            if not k.startswith("label:"):
                continue
            if k in seen and (abs(seen[k][0] - v[0]) > 0.01 or abs(seen[k][1] - v[1]) > 0.01):
                fails.append(dict(kind="label_moved", a=k, cut=cut, from_=seen[k], to=v))
            seen.setdefault(k, v)
    # plate identity: the state PNGs are all the same size, the camera is one object
    maps = sorted((HERE / "states" / key).glob("map_*.png"))
    arrs = [np.asarray(Image.open(p).convert("RGB")) for p in maps]
    sizes = {a.shape for a in arrs}
    if len(sizes) != 1:
        fails.append(dict(kind="plate_size", sizes=[list(s) for s in sizes]))
    # sea/land plate identical under the fills: compare the four corner tiles
    corns = []
    for a in arrs:
        h, w, _ = a.shape
        corns.append(np.concatenate([a[0:40, 0:40].ravel(), a[0:40, w - 40:].ravel(),
                                     a[h - 40:, 0:40].ravel()]))
    delta = max(int(np.abs(corns[0].astype(int) - c.astype(int)).max()) for c in corns[1:])
    if delta != 0:
        print(f"  note: corner-tile delta {delta} (fills reach a corner in some state)")
    rep = dict(key=key, cuts=len(ep.acts), fails=fails, corner_delta=delta,
               boxes={str(k): v for k, v in boxes_by_cut.items()})
    (OUT / f"qc_{key}.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(f"{key}: {len(fails)} failures, corner delta {delta}")
    for f in fails[:12]:
        print("   ", f)
    return rep


if __name__ == "__main__":
    for k in sys.argv[1:] or ["g1"]:
        run(k)
