"""Fetch NASA GIBS WMTS tiles and stitch a Web-Mercator mosaic.

Public-domain NASA imagery (Blue Marble Shaded Relief + Bathymetry, Landsat WELD).
Writes  <name>.png  and  <name>.json  (zoom, tile-pixel origin, size) so the
renderer can map lon/lat -> mosaic pixel exactly.
"""
from __future__ import annotations
import json
import math
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import numpy as np
from PIL import Image

TILE = 256
GIBS = "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best"
OUT = os.path.dirname(os.path.abspath(__file__))

TMS = {
    "BlueMarble_ShadedRelief_Bathymetry": "GoogleMapsCompatible_Level8",
    "Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual": "GoogleMapsCompatible_Level12",
    "ASTER_GDEM_Color_Shaded_Relief": "GoogleMapsCompatible_Level12",
    "VIIRS_SNPP_CorrectedReflectance_TrueColor": "GoogleMapsCompatible_Level9",
}


def lonlat_to_tilepx(lon, lat, z):
    """Web Mercator (EPSG:3857) lon/lat -> global pixel coordinate at zoom z."""
    n = 2 ** z
    x = (lon + 180.0) / 360.0 * n * TILE
    s = math.sin(math.radians(lat))
    y = (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * n * TILE
    return x, y


def build(name, layer, z, lon0, lat0, lon1, lat1, time="default", ext="jpeg"):
    x0, y0 = lonlat_to_tilepx(lon0, lat1, z)   # top-left
    x1, y1 = lonlat_to_tilepx(lon1, lat0, z)   # bottom-right
    tx0, ty0 = int(x0 // TILE), int(y0 // TILE)
    tx1, ty1 = int(x1 // TILE), int(y1 // TILE)
    cols, rows = tx1 - tx0 + 1, ty1 - ty0 + 1
    print(f"[{name}] z{z} tiles {cols}x{rows} = {cols*rows}", flush=True)

    tms = TMS.get(layer, f"GoogleMapsCompatible_Level{z}")
    if time == "default":
        base = f"{GIBS}/{layer}/default/{tms}"
        url = base + "/{z}/{y}/{x}." + ext
    else:
        base = f"{GIBS}/{layer}/default/{time}/{tms}"
        url = base + "/{z}/{y}/{x}." + ext

    canvas = Image.new("RGB", (cols * TILE, rows * TILE), (0, 0, 0))

    def fetch(item):
        i, j = item
        u = url.format(z=z, y=ty0 + j, x=tx0 + i)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(u, timeout=30) as r:
                    data = r.read()
                im = Image.open(BytesIO(data)).convert("RGB")
                return (i, j, im)
            except Exception as e:  # noqa: BLE001
                if attempt == 3:
                    print("  FAIL", u, e, flush=True)
                    return (i, j, None)
        return (i, j, None)

    items = [(i, j) for j in range(rows) for i in range(cols)]
    with ThreadPoolExecutor(max_workers=8) as ex:
        for i, j, im in ex.map(fetch, items):
            if im is not None:
                canvas.paste(im, (i * TILE, j * TILE))

    # crop to the exact requested bbox
    left = int(round(x0 - tx0 * TILE))
    top = int(round(y0 - ty0 * TILE))
    right = int(round(x1 - tx0 * TILE))
    bottom = int(round(y1 - ty0 * TILE))
    canvas = canvas.crop((left, top, right, bottom))

    png = os.path.join(OUT, f"{name}.png")
    canvas.save(png)
    meta = dict(name=name, layer=layer, zoom=z, time=time,
                lon0=lon0, lat0=lat0, lon1=lon1, lat1=lat1,
                px_x0=float(x0), px_y0=float(y0), w=canvas.size[0], h=canvas.size[1])
    with open(os.path.join(OUT, f"{name}.json"), "w") as f:
        json.dump(meta, f, indent=1)
    print(f"[{name}] saved {canvas.size}", flush=True)
    return meta


if __name__ == "__main__":
    jobs = [
        # wide pull-out plate (whole region, bathymetry legs)
        dict(name="wmb_z7", layer="BlueMarble_ShadedRelief_Bathymetry", z=7,
             lon0=118.0, lat0=29.5, lon1=136.0, lat1=43.5),
        # peninsula plate
        dict(name="wmb_z8", layer="BlueMarble_ShadedRelief_Bathymetry", z=8,
             lon0=123.0, lat0=33.5, lon1=131.0, lat1=40.2),
        # natural-color land plate (peninsula)
        dict(name="landsat_z9", layer="Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual",
             z=9, lon0=123.0, lat0=33.5, lon1=131.0, lat1=40.2, time="2000-12-01", ext="jpeg"),
        # Incheon / Seoul theatre
        dict(name="landsat_z11", layer="Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual",
             z=11, lon0=126.2, lat0=37.05, lon1=127.35, lat1=37.90, time="2000-12-01", ext="jpeg"),
        # Wolmido hard-cut close-up
        dict(name="landsat_z12", layer="Landsat_WELD_CorrectedReflectance_TrueColor_Global_Annual",
             z=12, lon0=126.50, lat0=37.38, lon1=126.82, lat1=37.62, time="2000-12-01", ext="jpeg"),
        # crisp terrain shading for the Pusan pocket
        dict(name="aster_z10_pusan", layer="ASTER_GDEM_Color_Shaded_Relief", z=10,
             lon0=128.3, lat0=34.6, lon1=129.6, lat1=35.6),
    ]
    only = sys.argv[1:] if len(sys.argv) > 1 else None
    for j in jobs:
        if only and j["name"] not in only:
            continue
        build(**j)
