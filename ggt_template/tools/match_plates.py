#!/usr/bin/env python3
"""Colour-match close plates to the plate they cut from/to.

A Sentinel-2 close plate (EOX, olive/khaki) and the Blue Marble mid plate it
zooms out of (dark green) read as two different maps at every zoom handoff.
This matches each plate that has `fill_from` to that parent: per-channel mean
and spread of its LAND pixels are moved onto the parent's land pixels over the
same footprint (Web-Mercator pixel mapping from index.json `wp/ox/oy`). Sea is
already the parent's (fill_from), so only land shifts. Idempotent: the raw bake
is kept once as `<name>.raw.jpg` and every run starts from it.

    python3 tools/match_plates.py korea_seoul_s2 korea_naktong_s2 korea_wolmido_s2
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
BM = HERE / "assets" / "basemaps"


def _plates():
    return {p["name"]: p for p in json.loads((BM / "index.json").read_text())["plates"]}


def _land(p, size):
    m = Image.open(BM / f"{p['name']}_land.png").convert("L").resize(size)
    return np.asarray(m) > 127


def match(name, idx, strength=1.0):
    c = idx[name]
    par = idx[c["fill_from"]]
    raw = BM / f"{name}.raw.jpg"
    cur = BM / f"{name}.jpg"
    if not raw.is_file():
        shutil.copy2(cur, raw)
    im = np.asarray(Image.open(raw).convert("RGB")).astype(np.float32)
    h, w = im.shape[:2]
    land_c = _land(c, (w, h))
    pim = np.asarray(Image.open(BM / f"{par['name']}.jpg").convert("RGB")).astype(np.float32)
    land_p_full = _land(par, (pim.shape[1], pim.shape[0]))
    # sample the parent on a coarse grid of child pixels
    ys, xs = np.mgrid[0:h:4, 0:w:4]
    fx = (c["ox"] + xs + 0.5) / c["wp"]
    fy = (c["oy"] + ys + 0.5) / c["wp"]
    px = np.clip((fx * par["wp"] - par["ox"]).astype(int), 0, pim.shape[1] - 1)
    py = np.clip((fy * par["wp"] - par["oy"]).astype(int), 0, pim.shape[0] - 1)
    both = land_c[ys, xs] & land_p_full[py, px]
    if both.sum() < 200:
        print(name, "too little shared land; skipped")
        return
    src = im[ys, xs][both]
    ref = pim[py, px][both]
    out = im.copy()
    for k in range(3):
        ms, ss = src[:, k].mean(), src[:, k].std() + 1e-3
        mr, sr = ref[:, k].mean(), ref[:, k].std() + 1e-3
        g = float(np.clip(sr / ss, 0.6, 1.6))
        ch = (im[:, :, k] - ms) * g + mr
        ch = im[:, :, k] + (ch - im[:, :, k]) * strength
        out[:, :, k] = np.where(land_c, ch, im[:, :, k])
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(cur, quality=92)
    print(name, "->", par["name"], "land mean", src.mean(0).round(1).tolist(), "->", ref.mean(0).round(1).tolist())


if __name__ == "__main__":
    idx = _plates()
    for n in sys.argv[1:]:
        match(n, idx)
