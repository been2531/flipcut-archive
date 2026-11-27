#!/usr/bin/env python3
"""Bake the Poland 4-cut basemap plate (full-bleed satellite/terrain relief).

Same source, layer, georeference convention and tile cache as
flipcut-archive/ggt_template/v2core/prep_plates.py:
NASA GIBS WMTS EPSG:3857, BlueMarble_ShadedRelief_Bathymetry, public domain.
The archive has no plate that covers 13-29 E / 44-59 N at z8 (baltic_z8 stops
at 56 N, eu_west_z8w at 13 E, europe_north_z6 is z6 = 1.5x upsample for this
frame), so this bakes the missing rung into this work dir rather than touching
the archive.

Usage: python3 prep_base.py [--force]
"""
from __future__ import annotations

import io
import json
import math
import time
import urllib.request
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
TILES = DATA / "cache_gibs"
GIBS = ("https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{layer}/default/"
        "{time}/{tms}/{z}/{row}/{col}.jpeg")
LAYER = "BlueMarble_ShadedRelief_Bathymetry"
TMS = "GoogleMapsCompatible_Level8"

NAME = "poland_z8"
Z = 8
BBOX = (12.55, 42.40, 29.45, 61.15)      # lon0, lat0, lon1, lat1 (margin round the camera;
                                        # the full 1920 frame runs 60.50 N down to 43.22 N)


def _f(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def fetch(z, row, col, tries=4):
    p = TILES / f"{LAYER}_{z}_{row}_{col}.jpg"
    if p.is_file() and p.stat().st_size > 1200:
        return Image.open(p).convert("RGB")
    url = GIBS.format(layer=LAYER, time="default", tms=TMS, z=z, row=row, col=col)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                b = r.read()
            if len(b) < 300:
                raise RuntimeError(f"short tile {len(b)}")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b)
            return Image.open(io.BytesIO(b)).convert("RGB")
        except Exception as e:                                   # noqa: BLE001
            last = e
            time.sleep(0.6 * (i + 1))
    raise RuntimeError(f"tile {z}/{row}/{col} failed: {last}")


def main(force=False):
    lon0, lat0, lon1, lat1 = BBOX
    wp = 256 * (2 ** Z)
    x0, x1 = (lon0 + 180) / 360 * wp, (lon1 + 180) / 360 * wp
    y0, y1 = _f(lat1) * wp, _f(lat0) * wp
    c0, c1 = int(x0 // 256), int((x1 - 1) // 256)
    r0, r1 = int(y0 // 256), int((y1 - 1) // 256)
    W, H = (c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256
    canvas = Image.new("RGB", (W, H), (8, 48, 66))
    n, t0 = 0, time.time()
    for row in range(r0, r1 + 1):
        for col in range(c0, c1 + 1):
            canvas.paste(fetch(Z, row, col), ((col - c0) * 256, (row - r0) * 256))
            n += 1
            if n % 40 == 0:
                print(f"  {n} tiles {time.time() - t0:.0f}s", flush=True)
    bx0, by0 = int(round(x0 - c0 * 256)), int(round(y0 - r0 * 256))
    bx1, by1 = int(round(x1 - c0 * 256)), int(round(y1 - r0 * 256))
    plate = canvas.crop((bx0, by0, bx1, by1))
    ox, oy = c0 * 256 + bx0, r0 * 256 + by0
    out = DATA / f"{NAME}.jpg"
    plate.save(out, quality=93)
    doc = dict(name=NAME, z=Z, bbox=list(BBOX), file=str(out), wp=wp, ox=ox, oy=oy,
               w=plate.width, h=plate.height, layer=LAYER, source="gibs",
               endpoint="https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/",
               licence="Public domain (NASA Blue Marble Shaded Relief + Bathymetry, via NASA GIBS)")
    (DATA / f"{NAME}.json").write_text(json.dumps(doc, indent=1))
    print(f"{NAME}: {plate.size} {n} tiles, {plate.width / (lon1 - lon0):.1f} px/deg lon")


if __name__ == "__main__":
    main(force="--force" in __import__("sys").argv)
