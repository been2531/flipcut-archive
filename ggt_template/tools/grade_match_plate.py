#!/usr/bin/env python3
"""Colour-match a hi-res (Sentinel-2 / EOX) plate to its Blue Marble parent.

Why: `prep_plates.fill_blank` only swaps EOX's flat "no data" navy. S2
cloudless keeps its own sea (cyan shallows, near-black deep, tile-seamed
patches) and a greener/greyer land grade, so a cut from a z8 Blue Marble plate
into the z9/z10 S2 plate reads as a different film stock (Hormuz 9-11 s).

What it does, for a plate with `fill_from` in index.json:
  * land (plate's own NE land mask): per-channel CDF match to the parent's land
    pixels over the same ground, blended `--land` (default 0.85) so S2 texture
    stays but the colour is the parent's;
  * sea: the parent's pixels (exact mercator remap, slight blur), feathered
    across the coastline so shallows do not become a hard edge.
The original is kept beside it as `<name>.orig.jpg` (gitignored by *.orig? no —
keep it out of commits) and the run is idempotent from that original.

Usage: python3 tools/grade_match_plate.py me_hormuz_s2 me_bab_s2 [--land 0.85]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

Image.MAX_IMAGE_PIXELS = None
BM = Path(__file__).resolve().parents[1] / "assets" / "basemaps"


def _cdf_match(src, ref):
    out = np.empty_like(src, dtype=np.float32)
    for c in range(3):
        s, r = src[:, c], ref[:, c]
        sv, si, sc = np.unique(s, return_inverse=True, return_counts=True)
        rv, rc = np.unique(r, return_counts=True)
        sq = np.cumsum(sc) / s.size
        rq = np.cumsum(rc) / r.size
        out[:, c] = np.interp(sq, rq, rv)[si]
    return out


def match(name, land_w=0.85):
    idx = {p["name"]: p for p in json.loads((BM / "index.json").read_text())["plates"]}
    p = idx[name]
    par = idx[p.get("fill_from") or ""]
    orig = BM / f"{name}.orig.jpg"
    if not orig.is_file():
        Image.open(BM / f"{name}.jpg").save(orig, quality=95)
    a = np.asarray(Image.open(orig).convert("RGB")).astype(np.float32)
    land = np.asarray(Image.open(BM / f"{name}_land.png").convert("L")) > 127
    ref_im = np.asarray(Image.open(BM / f"{par['name']}.jpg").convert("RGB"))
    H, W = land.shape
    ys, xs = np.mgrid[0:H, 0:W]
    k = par["wp"] / float(p["wp"])
    sx = np.clip(((xs + p["ox"]) * k - par["ox"]).astype(int), 0, ref_im.shape[1] - 1)
    sy = np.clip(((ys + p["oy"]) * k - par["oy"]).astype(int), 0, ref_im.shape[0] - 1)
    ref = ref_im[sy, sx].astype(np.float32)
    ref = np.asarray(Image.fromarray(ref.astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))).astype(np.float32)
    out = a.copy()
    if land.any():
        m = _cdf_match(a[land].astype(np.uint8), ref[land].astype(np.uint8))
        out[land] = (1 - land_w) * a[land] + land_w * m
    # sea from the parent, feathered over ~6 px of coast
    feather = np.asarray(Image.fromarray((land * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(3.0))).astype(np.float32)[:, :, None] / 255.0
    out = feather * out + (1 - feather) * ref
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(BM / f"{name}.jpg", quality=93)
    return {"plate": name, "parent": par["name"], "land_px": int(land.sum()),
            "land_mean_before": a[land].mean(0).round(1).tolist() if land.any() else None,
            "land_mean_after": out[land].mean(0).round(1).tolist() if land.any() else None,
            "parent_land_mean": ref[land].mean(0).round(1).tolist() if land.any() else None}


if __name__ == "__main__":
    lw = 0.85
    args = sys.argv[1:]
    if "--land" in args:
        i = args.index("--land"); lw = float(args[i + 1]); del args[i:i + 2]
    for n in args:
        print(json.dumps(match(n, lw)))
