#!/usr/bin/env python3
"""Bake the two Bible-Geography basemap plates (Stage 1 close / Stage 2 wide).

Same source as the rest of the FlipCut stack: NASA GIBS WMTS EPSG:3857,
BlueMarble_ShadedRelief_Bathymetry, public domain. One plate per camera stage so
the close view is native z8 and the wide view stays z7 (both above frame res).

  python3 prep_bible.py
"""
from __future__ import annotations

import io
import json
import math
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
TILES = DATA / "cache_gibs"
GIBS = ("https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/{layer}/default/"
        "{time}/{tms}/{z}/{row}/{col}.jpeg")
LAYER = "BlueMarble_ShadedRelief_Bathymetry"
TMS = "GoogleMapsCompatible_Level8"

PLATES = [
    # name, z, (lon0, lat0, lon1, lat1) - margin around the camera frame
    ("bible_s1_z8", 8, (31.15, 25.05, 39.95, 37.25)),
    ("bible_s2_z7", 7, (24.35, 8.20, 49.65, 48.75)),
    # WEST — Paul's voyage + AD 70 Rome (2026-11-23): Malta 14.4E · Rome 12.5E sit
    # outside bible_med_z8's 19.8E edge. Covers every WEST window in
    # scenarios/biblical/10·11 (max top_lat 46.335, min bottom lat 27.043).
    ("bible_west_z8", 8, (6.0, 27.0, 27.0, 46.5)),
]


def _f(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def fetch(z, row, col, tries=4):
    p = TILES / f"{LAYER}_{z}_{row}_{col}.jpg"
    if p.is_file() and p.stat().st_size > 1200:
        return p
    url = GIBS.format(layer=LAYER, time="default", tms=TMS, z=z, row=row, col=col)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                b = r.read()
            if len(b) < 300:
                raise RuntimeError(f"short tile {len(b)}")
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b)
            return p
        except Exception as e:                                   # noqa: BLE001
            last = e
            time.sleep(0.5 * (i + 1))
    raise RuntimeError(f"tile {z}/{row}/{col} failed: {last}")


def bake(name, z, bbox):
    lon0, lat0, lon1, lat1 = bbox
    wp = 256 * (2 ** z)
    x0, x1 = (lon0 + 180) / 360 * wp, (lon1 + 180) / 360 * wp
    y0, y1 = _f(lat1) * wp, _f(lat0) * wp
    c0, c1 = int(x0 // 256), int((x1 - 1) // 256)
    r0, r1 = int(y0 // 256), int((y1 - 1) // 256)
    W, H = (c1 - c0 + 1) * 256, (r1 - r0 + 1) * 256
    print(f"{name}: {c1 - c0 + 1}x{r1 - r0 + 1} tiles -> {W}x{H}", flush=True)
    t0 = time.time()
    jobs = [(row, col) for row in range(r0, r1 + 1) for col in range(c0, c1 + 1)]
    done = [0]

    def work(j):
        row, col = j
        p = fetch(z, row, col)
        done[0] += 1
        if done[0] % 60 == 0:
            print(f"  {done[0]}/{len(jobs)} {time.time() - t0:.0f}s", flush=True)
        return p

    with ThreadPoolExecutor(max_workers=12) as ex:
        paths = list(ex.map(work, jobs))
    canvas = Image.new("RGB", (W, H), (8, 48, 66))
    for (row, col), p in zip(jobs, paths):
        canvas.paste(Image.open(p).convert("RGB"), ((col - c0) * 256, (row - r0) * 256))
    bx0, by0 = int(round(x0 - c0 * 256)), int(round(y0 - r0 * 256))
    bx1, by1 = int(round(x1 - c0 * 256)), int(round(y1 - r0 * 256))
    plate = canvas.crop((bx0, by0, bx1, by1))
    ox, oy = c0 * 256 + bx0, r0 * 256 + by0
    out = DATA / f"{name}.jpg"
    plate.save(out, quality=92)
    doc = dict(name=name, z=z, bbox=list(bbox), file=str(out), wp=wp, ox=ox, oy=oy,
               w=plate.width, h=plate.height, layer=LAYER, source="gibs",
               licence="Public domain (NASA Blue Marble Shaded Relief + Bathymetry, via NASA GIBS)")
    (DATA / f"{name}.json").write_text(json.dumps(doc, indent=1))
    print(f"{name}: {plate.size} {len(jobs)} tiles {time.time() - t0:.0f}s "
          f"{plate.width / (lon1 - lon0):.1f} px/deg")


if __name__ == "__main__":
    for spec in PLATES:
        bake(*spec)
