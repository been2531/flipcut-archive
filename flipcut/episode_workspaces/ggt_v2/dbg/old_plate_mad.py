"""Paired before/after: full rendered frames with the old integer crop vs the
subpixel crop, same overlays, same camera.

Renders the windows in the brief (1-10, 30-40, 75-90) twice, in memory only (no
PNG, no MP4, `out/seg_v2` is not touched), and prints the per-frame MAD the
delivered video is judged by.

    GGT_EP=/workspace/work/ggt_v2/episodes/darien_gap python3 dbg/old_plate_mad.py
"""
from __future__ import annotations

import shutil
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, "/workspace/work/ggt_v2")

import comp                     # noqa: E402
import episode                  # noqa: E402
import gv2                      # noqa: E402
import plate                    # noqa: E402

TW, TH = 240, 427
FPS = 30
RANGES = [(1, 10), (30, 40), (75, 90)]


def load_old():
    shutil.copy("/workspace/work/ggt_v2/plate.py.pre_subpix",
                "/workspace/work/ggt_v2/_plate_old_tmp.py")
    import _plate_old_tmp as old
    return old


def run(story, tl, cam, tag):
    res = {}
    for a, b in RANGES:
        prev, mads = None, []
        for f in range(a - 1, b + 1):
            fr, _ = comp_frame(story, tl, cam, f / FPS)
            th = np.asarray(fr.convert("L").resize((TW, TH), Image.BILINEAR), np.float32)
            if prev is not None and f >= a:
                mads.append((f, float(np.abs(th - prev).mean())))
            prev = th
        res[(a, b)] = mads
        vals = [m for _, m in mads]
        print(f"  {tag} {a:3d}..{b:<3d} min {min(vals):5.2f} max {max(vals):5.2f} "
              f"frozen(<0.2) {sum(1 for v in vals if v < 0.2)}  "
              + " ".join(f"{m:.2f}" for _, m in mads))
    return res


def comp_frame(story, tl, cam, t):
    import render_v2
    return render_v2.frame(story, tl, cam, t)


def main():
    story, tl = episode.load()
    cam = gv2.build_camera(story, tl)
    print("old = plate.py.pre_subpix (integer crop, no box=)")
    old = load_old()
    o_crop, o_land = plate.crop, plate.land
    comp.plate_mod = old
    r_old = run(story, tl, cam, "OLD")
    comp.plate_mod = plate
    print("new = plate.py (subpixel rect -> resize(box=))")
    r_new = run(story, tl, cam, "NEW")
    print("\nworst per window (old -> new):")
    for k in r_old:
        a = [m for _, m in r_old[k]]
        b = [m for _, m in r_new[k]]
        print(f"  {k[0]:3d}..{k[1]:<3d} min MAD {min(a):5.2f} -> {min(b):5.2f}   "
              f"frame-to-frame swing {max(a) - min(a):5.2f} -> {max(b) - min(b):5.2f}")


if __name__ == "__main__":
    main()
