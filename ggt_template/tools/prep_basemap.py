"""Build the factory's satellite plate: Blue Marble land + ocean bathymetry.

The frozen proofs were cut from `bm_land_ne_bathy_8192.jpg`, which lived only
on the original box. This tool rebuilds an equivalent plate from public-domain
sources so `modules.core.build_mercator` can run anywhere:

* land, ice and colour  — NASA Blue Marble (public domain, 4k equirectangular)
* ocean relief          — Natural Earth II shaded relief + water
                          (`merc_NE2_LR_LC_SR_W_4096.jpg`, pinned in
                          `data/basemap_cache/`, public domain)

The ocean is not a flat fill: NE2's bathymetric shading is high-passed and
applied as a luminance detail over a deep-teal sea, which is the ref4 look
(sea ≈ #062C3F, land photographic). Land keeps the Blue Marble photograph.

Usage
-----
    python3 tools/prep_basemap.py                      # write data/basemap_cache/bm_land_ne_bathy_4096.jpg
    python3 tools/prep_basemap.py --size 8192          # wider plate
    python3 tools/prep_basemap.py --check              # report only

Output is deterministic: same inputs → byte-identical file.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from paths import BM_CANDIDATES, PINNED_MERC, DATA  # noqa: E402

OUT = DATA / 'basemap_cache' / 'bm_land_ne_bathy_4096.jpg'
SEA_BASE = (8, 48, 66)          # ref4 f_0121 sea #083042
SEA_DETAIL = 0.85               # bounded below: ±55 % luminance (clamped),               # bathymetry luminance modulation (raised
                                # 2026-11-14: the mercator only carries ~11 px/deg,
                                # so a 34° camera upsamples it ~5x and the ocean
                                # read as a flat fill; measured sea std 0.6 vs REF 15)
LAND_SAT = 1.02                 # Blue Marble reads pale next to the ref
LAND_CONTRAST = 1.05
LAND_BRIGHT = 0.86


def _merc_to_equi(merc: Image.Image, w: int, h: int) -> Image.Image:
    """Sample a mercator plate (top=-85°, bottom=85°) into an equirect grid."""
    mw, mh = merc.size
    src = np.asarray(merc.convert('RGB'))
    lat = 90.0 - (np.arange(h) + 0.5) / h * 180.0
    r = np.clip(lat, -85.0, 85.0)
    y = (1 - np.log(np.tan(np.radians(r)) + 1 / np.cos(np.radians(r))) / math.pi) / 2
    # the pinned plate spans the full mercator square; rescale to its height
    yi = np.clip((y * mh).astype(np.int32), 0, mh - 1)
    xs = np.arange(w)
    xi = np.clip((xs / w * mw).astype(np.int32), 0, mw - 1)
    return Image.fromarray(src[yi][:, xi])


def _sea_mask(bm: np.ndarray) -> np.ndarray:
    """Blue Marble water: blue clearly above the red/green average."""
    a = bm.astype(np.float32)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    sea = (b - (r + g) / 2.0) > 14.0
    m = Image.fromarray((sea * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(2))
    return np.asarray(m).astype(np.float32) / 255.0


def _grade_land(rgb: np.ndarray) -> np.ndarray:
    a = rgb.astype(np.float32) / 255.0
    lum = a.mean(2, keepdims=True)
    a = np.clip((a - lum) * LAND_SAT + lum, 0, 1)
    a = np.clip((a - 0.5) * LAND_CONTRAST + 0.5, 0, 1) * LAND_BRIGHT
    return np.clip(a * 255.0, 0, 255)


def build(bm_path: Path, merc_path: Path, w: int) -> Image.Image:
    h = w // 2
    bm = Image.open(bm_path).convert('RGB').resize((w, h), Image.LANCZOS)
    bm_a = np.asarray(bm)
    sea = _sea_mask(bm_a)

    ne2_equi = _merc_to_equi(Image.open(merc_path).convert('RGB'), w, h)
    # blur 4 (was 9): at a 34° camera the plate is upsampled ~5x, so keep the
    # bathymetry's finer structure — blur 9 left the ocean reading as a fill
    relief = np.asarray(ne2_equi.filter(ImageFilter.GaussianBlur(4)).convert('L'), dtype=np.float32)
    # high-pass: NE2's bathymetric shading only, mean removed
    detail = relief - relief.mean()
    detail = detail / (np.percentile(np.abs(detail), 99) + 1e-6)
    detail = np.clip(detail, -1, 1)

    land = _grade_land(bm_a)
    sea_col = np.array(SEA_BASE, dtype=np.float32)[None, None, :]
    # clamped modulation: an unclamped (1 + D*detail) went negative and crushed
    # the ocean to black at D>1 (measured p5 V 0.039)
    mod = np.clip(1.0 + SEA_DETAIL * detail, 0.72, 1.45)
    sea_rgb = sea_col * mod[:, :, None]
    # keep a little of the photographed water so coasts do not read as cut-outs
    sea_rgb = sea_rgb * 0.82 + bm_a.astype(np.float32) * 0.18
    out = land * (1 - sea[:, :, None]) + sea_rgb * sea[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument('--size', type=int, default=4096)
    ap.add_argument('--out', default=str(OUT))
    ap.add_argument('--bm', default=None)
    ap.add_argument('--merc', default=str(PINNED_MERC))
    ap.add_argument('--check', action='store_true')
    args = ap.parse_args()

    bm = Path(args.bm) if args.bm else next((p for p in BM_CANDIDATES if p and Path(p).is_file()), None)
    merc = Path(args.merc)
    ready = {
        'source_blue_marble': str(bm) if bm else None,
        'source_ne2_relief': str(merc) if merc.is_file() else None,
        'out': args.out,
        'size': args.size,
    }
    if args.check or not bm or not merc.is_file():
        print(json.dumps({**ready, 'buildable': bool(bm and merc.is_file())}, indent=2))
        return 0 if (bm and merc.is_file()) else 1

    plate = build(bm, merc, args.size)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    plate.save(out, quality=94, subsampling=0)
    digest = hashlib.sha256(out.read_bytes()).hexdigest()[:16]
    side = out.with_suffix('.json')
    side.write_text(json.dumps({
        **ready,
        'sources': [
            {'what': 'land / ice / colour photograph', 'asset': str(bm),
             'licence': 'Public domain (NASA Blue Marble)'},
            {'what': 'ocean bathymetry shading', 'asset': str(merc),
             'licence': 'Public domain (Natural Earth II, shaded relief + water)'},
        ],
        'sea_base_rgb': list(SEA_BASE), 'sea_detail': SEA_DETAIL,
        'sha256_16': digest,
    }, indent=2))
    print(json.dumps({**ready, 'sha256_16': digest}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
