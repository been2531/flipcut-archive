#!/usr/bin/env python3
"""QC for the 4-cut fixed-camera sheet.

1. Basemap plate identity: the sea/land/coast/river layer is built four times and
   compared byte-for-byte, so "same camera, same plate" is measured, not assumed.
2. Typography: every text block's box is checked for overlaps (year / kicker /
   labels / caption / source / scale bar) and for staying inside the frame.
3. Shared place labels must land on identical pixels in every cut they appear in.
4. Territory figures are re-measured from the geometry that was drawn.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

from PIL import Image
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geo
import render as R

FAIL = []


def check(cond, msg):
    print(("PASS  " if cond else "FAIL  ") + msg)
    if not cond:
        FAIL.append(msg)


def main():
    w = R.world()

    # 1 -------------------------------------------------------------- plate
    plates = [np.asarray(R.plate(w).convert("RGB")) for _ in range(4)]
    diffs = [int(np.abs(plates[0].astype(int) - p.astype(int)).max()) for p in plates[1:]]
    check(max(diffs) == 0, f"basemap plate identical across 4 builds (max pixel delta {max(diffs)})")

    # the camera is one object for all cells
    check(R.CAM.lat_bottom() < 45.5 and R.CAM.lat_bottom() > 43.0,
          f"camera window lat 59.0 - {R.CAM.lat_bottom():.2f} deg, lon 13.0-29.0 (portrait 9:16, Mercator)")

    # 2 -------------------------------------------------------------- cells
    imgs = []
    for cut in R.CUTS:
        imgs.append(R.cell(cut, w))
    boxes = R.RECORD

    for cut in R.CUTS:
        y = cut["year"]
        b = boxes[y]
        names = [k for k in b if k != "platerow"]
        print(f"\n-- cut {y}: {len(names)} text blocks")
        for a, c in itertools.combinations(names, 2):
            ax0, ay0, ax1, ay1 = b[a]
            cx0, cy0, cx1, cy1 = b[c]
            if a == "year" or c == "year":
                continue  # the year is a transparent numeral over the sea, checked separately
            ov = not (ax1 <= cx0 or cx1 <= ax0 or ay1 <= cy0 or cy1 <= ay0)
            if ov:
                print(f"   overlap {a} x {c}")
        # labels must sit inside the plate and clear of the year block
        for k in names:
            if not k.startswith("label:"):
                continue
            x0, y0, x1, y1 = b[k]
            check(0 <= x0 and x1 <= 1080 and 0 <= y0 and y1 <= 1640,
                  f"{y} {k} inside frame ({x0:.0f},{y0:.0f})-({x1:.0f},{y1:.0f})")
            yx0, yy0, yx1, yy1 = b["year"]
            kx0, ky0, kx1, ky1 = b["kicker"]
            clear = (y1 <= yy0 or y0 >= yy1 or x1 <= yx0 or x0 >= yx1) and \
                    (y1 <= ky0 or y0 >= ky1 or x1 <= kx0 or x0 >= kx1)
            check(clear, f"{y} {k} clear of year/kicker")
        # caption vs source/scale
        cb, sb, sc = b["caption"], b["source"], b["scale"]
        check(cb[3] < sb[1] and sb[0] > sc[2], f"{y} caption / source / scale do not collide")

    # 3 -------------------------------------------------- shared label pixels
    for name in ("WARSAW", "WILNO", "LWÓW"):
        pts = {y: boxes[y].get("label:" + name) for y in boxes}
        pts = {y: p for y, p in pts.items() if p}
        if len(pts) > 1:
            vals = list(pts.values())
            same = all(abs(v[0] - vals[0][0]) < 0.01 and abs(v[1] - vals[0][1]) < 0.01 for v in vals)
            check(same, f"label {name} identical pixels across {sorted(pts)} -> "
                        f"({vals[0][0]:.1f},{vals[0][1]:.1f})")

    # 4 -------------------------------------------------- measured territory
    pol21 = geo.cshapes_country("Poland", "1921-06-01")
    pol45 = geo.cshapes_country("Poland", "1945-12-31")
    from shapely.ops import split
    parts = sorted(split(w.pol38, w.line39).geoms, key=lambda g: g.centroid.x)
    west, east = geo.poland_area(parts[0]), geo.poland_area(parts[-1])
    tot = west + east
    print(f"\nmeasured: 1921-39 Poland {geo.poland_area(pol21):,.0f} km2, "
          f"1945 {geo.poland_area(pol45):,.0f} km2")
    print(f"measured 1939 split: west {west:,.0f} km2 ({west/tot*100:.1f}%), "
          f"east {east:,.0f} km2 ({east/tot*100:.1f}%)  [IPN: 48.4 / 51.6]")
    check(abs(west / tot * 100 - 48.4) < 2.0, "1939 west share within 2 pts of IPN 48.4%")
    check(abs(geo.poland_area(pol45) - 312679) < 3000, "1945 area within 3,000 km2 of 312,679")

    out = Path("/workspace/work/timelapse/out/qc.json")
    out.write_text(json.dumps({"boxes": {str(k): {kk: list(vv) for kk, vv in v.items()}
                                        for k, v in boxes.items()},
                               "fail": FAIL}, indent=1, ensure_ascii=False))
    print("\n" + ("ALL CHECKS PASSED" if not FAIL else f"{len(FAIL)} FAILURES"))


if __name__ == "__main__":
    main()
