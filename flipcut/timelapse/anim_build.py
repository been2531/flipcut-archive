#!/usr/bin/env python3
"""Step 1 of the fixed-camera territory timelapse: bake one plate per era.

Everything that is geometry (shapely) and everything that is expensive to redraw
lives here, one era per process so the 1.5 GB box survives a 2160x3840 layer:

    python3 anim_build.py 1795 1918 1939 1945     # four runs, one per era
    python3 anim_build.py masks                   # sweep / label positions

Output (`anim/states/`): `base_<year>.png` 2160x3840 RGB (map + caption band),
`meta.json` (label pixels, measured areas, camera), `mask_r*.png` sweep masks.

The plate (sea / land / coast / rivers) is built ONCE per process from the same
`render.plate` the 4-cut stills used, so the camera is fixed by construction and
`anim_qc.py` can prove it pixel-for-pixel.
"""
from __future__ import annotations

import gc
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import LineString, Point

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geo  # noqa: E402
import render as R  # noqa: E402

W2, H2 = R.CW, R.CH + R.BAND * R.S          # 2160 x 3840
OUT = HERE / "anim" / "states"
OUT.mkdir(parents=True, exist_ok=True)


def layer():
    return Image.new("RGBA", (R.CW, R.CH), (0, 0, 0, 0))


def panel():
    """Paper board: map window on top, caption band underneath, hairline rule."""
    img = Image.new("RGBA", (W2, H2), R.PAPER + (255,))
    return img


def under_borders(w, year):
    return R.border_layer(w, year)


def state_1795(w):
    fill, line = layer(), layer()
    GREY = (74, 82, 86)
    R.draw_polygon(fill, w.commonwealth, fill=R.blend(R.LAND, GREY, 0.46) + (255,), mask=w.land)
    for nm in w.partition_zones:
        R.draw_polygon(line, w.partition_zones[nm], outline=(226, 219, 203, 160), width=4, mask=w.land)
    R.draw_polygon(line, w.commonwealth, outline=(40, 38, 34, 240), width=5, mask=w.land)
    return fill, line, 1800


def state_1918(w):
    fill, line = layer(), layer()
    R.draw_polygon(fill, w.pol38, fill=R.blend(R.LAND, R.GOLD, 0.52) + (255,), mask=w.land)
    R.draw_polygon(line, w.pol38, outline=(56, 41, 20, 255), width=5, mask=w.land)
    return fill, line, 1938


def state_1939(w):
    fill, line = layer(), layer()
    R.draw_polygon(fill, w.zone_de, fill=R.blend(R.LAND, R.GERMAN, 0.42) + (255,), mask=w.land)
    R.draw_polygon(fill, w.zone_su, fill=R.blend(R.LAND, R.SOVIET, 0.42) + (255,), mask=w.land)
    R.draw_polygon(line, w.pol38, outline=(56, 41, 20, 255), width=5, mask=w.land)
    R.draw_dash(line, list(w.line39.coords), (25, 19, 13, 255), width=8, dash=(27, 15))
    return fill, line, 1938


def state_1945(w):
    fill, line = layer(), layer()
    R.draw_polygon(fill, w.pol45, fill=R.blend(R.LAND, R.GOLD, 0.57) + (255,), mask=w.land)
    R.draw_polygon(line, w.pol45, outline=(56, 41, 20, 255), width=5, mask=w.land)
    for coords in [list(g.exterior.coords) for g in getattr(w.pol38, "geoms", [w.pol38])]:
        ln = LineString(coords).intersection(w.land)
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type == "LineString" and part.length > 0.04:
                R.draw_dash(line, list(part.coords), R.GHOST + (230,), width=4, dash=(18, 13))
    return fill, line, 1945


STATES = {1795: state_1795, 1918: state_1918, 1939: state_1939, 1945: state_1945}

# labels: name, lon, lat, style, dx, dy, anchor  (pixels are CAM space = S*1080)
LABELS = {
    "PRUSSIA": (19.30, 53.10, "state"),
    "RUSSIA": (25.55, 53.10, "state"),
    "AUSTRIA": (21.20, 49.16, "state"),
    "WARSAW": (21.01, 52.23, "city", -18, -3, "ra"),
    "WILNO": (25.28, 54.69, "city", 20, -4, "la"),
    "LWÓW": (24.03, 49.84, "city", 20, -4, "la"),
    "WROCŁAW": (17.03, 51.11, "city", 20, -4, "la"),
    "GDAŃSK": (18.65, 54.35, "city", 16, 12, "la"),
}


def build(year):
    w = R.world()
    fill, line, under_year = STATES[year](w)
    plate = R.plate(w)
    mapimg = Image.alpha_composite(Image.alpha_composite(
        Image.alpha_composite(plate, under_borders(w, under_year)), fill), line)
    img = panel()
    img.alpha_composite(mapimg, (0, 0))
    del plate, mapimg
    d = ImageDraw.Draw(img)
    d.line([(0, R.CH), (R.CW, R.CH)], fill=R.RULE + (255,), width=3 * R.S)
    img.convert("RGB").save(OUT / f"base_{year}.png", compress_level=1)
    print("saved", year, "rss", int(open("/proc/self/status").read().split("VmRSS:")[1].split()[0]) // 1024, "MB")

    # measured figures go next to the pixels they were measured from
    meta = {}
    if year == 1918:
        meta["area_1921_39_km2"] = round(geo.poland_area(w.pol38))
    if year == 1939:
        de, su = geo.poland_area(w.zone_de), geo.poland_area(w.zone_su)
        meta["area_1939_de_km2"] = round(de)
        meta["area_1939_su_km2"] = round(su)
        meta["west_share_pct"] = round(de / (de + su) * 100, 1)
    if year == 1945:
        meta["area_1945_km2"] = round(geo.poland_area(w.pol45))
    if meta:
        (OUT / f"meta_{year}.json").write_text(json.dumps(meta, indent=1))
        print(" measured", meta)
    del fill, line, img
    gc.collect()


def masks():
    """Sweep masks (low-res, upscaled per frame) + every label's pixel anchor."""
    w = R.world()
    px = {k: tuple(round(v, 1) for v in R.CAM.px(v[0], v[1])) for k, v in
          ((k, (v[0], v[1])) for k, v in LABELS.items())}
    # radial: normalised distance from Warsaw within the frame
    wx, wy = R.CAM.px(21.01, 52.23)
    gw, gh = R.CW // 4, R.CH // 4
    ys, xs = np.mgrid[0:gh, 0:gw]
    X = (xs + 0.5) * 4
    Y = (ys + 0.5) * 4
    d = np.sqrt(((X - wx) / R.CW) ** 2 + ((Y - wy) / (R.CH)) ** 2)
    d = d / d.max()
    Image.fromarray((np.clip(d, 0, 1) * 255).astype(np.uint8)).save(OUT / "mask_radial.png")
    meta = dict(
        camera=dict(lon0=geo.LON0, lon1=geo.LON1, lat_top=geo.LAT_TOP,
                    lat_bottom=round(geo.lat_bottom(), 2), w=R.W, h=geo.H_PX,
                    map_h=R.MAP_H, band=R.BAND),
        labels={k: dict(x=v[0], y=v[1], style=LABELS[k][2],
                        dx=(LABELS[k][3] if len(LABELS[k]) > 3 else 0),
                        dy=(LABELS[k][4] if len(LABELS[k]) > 4 else 0),
                        anchor=(LABELS[k][5] if len(LABELS[k]) > 5 else "la"))
                for k, v in px.items()},
    )
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    print(json.dumps(meta["labels"], indent=1, ensure_ascii=False)[:1200])


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "masks"
    if arg == "masks":
        masks()
    else:
        build(int(arg))
