#!/usr/bin/env python3
"""Measure hull size / hull-vs-water contrast in reference frames (and optionally a render).

The numbers behind ``learned_asset_placement.json -> visibility`` come from here, so the
floors can be re-measured instead of trusted. Reference frames are the ones committed under
``flipcut/research/evidence/vessel_water/``; a render can be measured with ``--frame``.

    python3 measure_asset_visibility.py
    python3 measure_asset_visibility.py --frame /path/to/frame.png --box 400,900,700,1200

Output: JSON on stdout, one row per hull blob (oriented length, %W, %FH, hull/water dL).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent.parent
EVIDENCE = REPO / "flipcut" / "research" / "evidence" / "vessel_water"


def luma(a: np.ndarray) -> np.ndarray:
    return 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]


def feret(pts: np.ndarray) -> float:
    best = 0.0
    for th in np.arange(0.0, 180.0, 5.0):
        r = math.radians(th)
        u = pts @ np.array([math.cos(r), math.sin(r)])
        best = max(best, float(u.max() - u.min()))
    return best


def measure(path: Path, box=None, thresh: float = 155.0, bright_hull: bool = True,
            min_px: int = 120, max_px: int = 40000) -> dict:
    from scipy import ndimage
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    W, H = im.size
    x0, y0 = 0, 0
    if box:
        x0, y0, x1, y1 = box
        a = a[y0:y1, x0:x1]
    L = luma(a)
    mask = L > thresh if bright_hull else L < thresh
    lab, n = ndimage.label(mask)
    rows = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if not (min_px <= len(xs) <= max_px):
            continue
        length = feret(np.c_[xs, ys])
        if length < 20:
            continue
        m = np.zeros(L.shape, bool)
        m[ys, xs] = True
        ring = ndimage.binary_dilation(m, iterations=10) & ~ndimage.binary_dilation(m, iterations=3)
        if ring.sum() < 40:
            continue
        hull_l, water_l = float(np.median(L[ys, xs])), float(np.median(L[ring]))
        rows.append({"len_px": round(length, 1), "pct_w": round(100 * length / W, 2),
                     "pct_fh": round(100 * length / H, 2), "area_px": int(len(xs)),
                     "hull_luma": round(hull_l, 1), "water_luma": round(water_l, 1),
                     "delta_luma": round(abs(hull_l - water_l), 1),
                     "cx": int(x0 + xs.mean()), "cy": int(y0 + ys.mean())})
    rows.sort(key=lambda r: -r["len_px"])
    return {"file": str(Path(path).name), "frame": [W, H], "threshold": thresh,
            "bright_hull": bright_hull, "hulls": rows[:12]}


def summarize(rows: list[dict]) -> dict:
    lens = [r["len_px"] for r in rows]
    dls = [r["delta_luma"] for r in rows]
    if not lens:
        return {}
    lens.sort()
    dls.sort()

    def q(v, p):
        return round(v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))], 1)

    return {"n": len(lens), "len_min": lens[0], "len_p50": q(lens, 50), "len_max": lens[-1],
            "pct_w_min": min(r["pct_w"] for r in rows), "pct_w_p50": q([r["pct_w"] for r in rows], 50),
            "delta_l_min": dls[0], "delta_l_p50": q(dls, 50), "delta_l_max": dls[-1]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--frame", type=Path, default=None, help="a rendered frame to measure too")
    ap.add_argument("--box", default="", help="x0,y0,x1,y1 crop for --frame")
    ap.add_argument("--thresh", type=float, default=155.0)
    ap.add_argument("--dark", action="store_true", help="hull is darker than the water")
    ap.add_argument("--out", type=Path, default=None, help="write the JSON here as well")
    args = ap.parse_args(argv)

    out: dict = {"evidence_dir": "flipcut/research/evidence/vessel_water"}
    sets = {
        "ggt_fleet_t10.4": measure(EVIDENCE / "ggt_RFJhzBwVFSs_t10.4s_fleet_on_water.jpg",
                                   box=(60, 600, 700, 1050), thresh=150.0, bright_hull=True),
        "ggt_midway_t26.4": measure(EVIDENCE / "ggt_RFJhzBwVFSs_t26.4s_midway_ships_on_water.jpg",
                                    box=(100, 470, 1000, 900), thresh=155.0),
    }
    for k, v in sets.items():
        # blobs wider than a quarter frame are a hull merged with its gold heading arrow
        whole = [h for h in v["hulls"] if h["pct_w"] <= 25.0]
        v["whole_hulls"], v["arrow_merged_excluded"] = len(whole), len(v["hulls"]) - len(whole)
        out[k] = v
        out[k + "_summary"] = summarize(whole)
    if args.frame and args.frame.exists():
        box = tuple(float(x) for x in args.box.split(",")) if args.box else None
        rend = measure(args.frame, box=box, thresh=args.thresh, bright_hull=not args.dark)
        out["rendered"] = rend
        out["rendered_summary"] = summarize(rend["hulls"])
    text = json.dumps(out, indent=1, ensure_ascii=False)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
