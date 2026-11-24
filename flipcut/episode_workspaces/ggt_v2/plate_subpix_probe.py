"""Plate-level subpixel probe: does the *map* move smoothly frame to frame?

`plate.crop()` crops on integer plate pixels. Before 2026-11-17 it floored the
camera rect to ints and resized that integer crop with no `box=`, so the
fractional part of the camera move was thrown away at the crop: a camera that
travels less than one plate pixel per frame produced the *same* crop twice
(→ a frozen frame) and then a whole-pixel jump (→ a 1-frame stutter). The
rendered MP4 showed it as MAD 3.9 → 0.3 → 3.9 at 2.6-2.9 s and a dead frame at
f=2.

This probe measures the plate alone (no overlays, no grade), so a stutter here
is the crop's and a stutter in the MP4 that this does not show is the overlays'.

    GGT_EP=/workspace/work/ggt_v2/episodes/darien_gap python3 plate_subpix_probe.py
"""
from __future__ import annotations

import sys

import numpy as np
from PIL import Image

import episode
import gv2
import plate

TW, TH = 240, 427
FPS = 30


def thumb(im):
    return np.asarray(im.convert("L").resize((TW, TH), Image.BILINEAR), dtype=np.float32)


def main():
    story, tl = episode.load()
    cam = gv2.build_camera(story, tl)
    ranges = [(1, 10), (30, 40), (75, 90)]
    if len(sys.argv) > 1 and sys.argv[1] == "wide":
        ranges = [(1, 450)]
    want = set()
    for a, b in ranges:
        want.update(range(a, b + 1))
    lo, hi = min(want), max(want)

    rows = {}
    prev = None
    for f in range(lo, hi + 1):
        t = f / FPS
        c = cam.at(t)
        p = plate.pick(c)
        x0, y0, x1, y1, s = plate.rect(c, p)
        im = plate.crop(c)
        th = thumb(im)
        mad = None if prev is None else float(np.abs(th - prev[0]).mean())
        dup = None if prev is None else bool(np.array_equal(np.asarray(im), prev[1]))
        rows[f] = dict(t=round(t, 3), plate=p["name"], fx=round(x0 % 1.0, 3), fy=round(y0 % 1.0, 3),
                       w=round(x1 - x0, 2), h=round(y1 - y0, 2), mad=mad, dup=dup)
        prev = (th, np.asarray(im))

    for a, b in ranges:
        print(f"\n--- frames {a}..{b} ({a / FPS:.2f}-{b / FPS:.2f}s) ---")
        print(" f     t   plate       frac_x frac_y   W      H    MAD   dup")
        for f in range(a, b + 1):
            r = rows[f]
            madv = "      " if r["mad"] is None else f"{r['mad']:6.2f}"
            print(f"{f:3d} {r['t']:6.3f}  {r['plate']:9s}  {r['fx']:6.3f} {r['fy']:6.3f} "
                  f"{r['w']:7.2f} {r['h']:7.2f} {madv}  "
                  f"{'DUP' if r['dup'] else ''}")
        vals = [rows[f]["mad"] for f in range(a + 1, b + 1)]
        print(f"  MAD mean {np.mean(vals):.2f}  min {np.min(vals):.2f}  max {np.max(vals):.2f}  "
              f"zero-pairs {sum(1 for v in vals if v < 0.2)}  dup frames "
              f"{sum(1 for f in range(a, b + 1) if rows[f]['dup'])}")

    allv = [rows[f]["mad"] for f in range(lo + 1, hi + 1)]
    print(f"\nALL {lo}..{hi}: MAD p50 {np.median(allv):.2f} p95 {np.percentile(allv, 95):.2f} "
          f"max {np.max(allv):.2f}  <0.2 pairs {sum(1 for v in allv if v < 0.2)}/{len(allv)}")


if __name__ == "__main__":
    main()
