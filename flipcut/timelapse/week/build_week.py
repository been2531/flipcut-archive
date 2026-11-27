#!/usr/bin/env python3
"""Bake the six state maps of one episode (or all): one plate, six states.

    python3 build_week.py g1          # week/states/g1/map_1..6.png + meta.json
    python3 build_week.py all

The plate (sea / land / coast / rivers) is built once from the episode camera and
copied into every cut, so the camera is fixed by construction. Every fill is
measured (spherical km²) and written next to the pixels it came from.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wsrc  # noqa: E402
from episodes import EPISODES, ORDER  # noqa: E402

OUT = HERE / "states"
OUT.mkdir(parents=True, exist_ok=True)


def build(key):
    ep = EPISODES[key]
    cam_cfg = ep["cam"]
    cam = wsrc.camera(cam_cfg["lon0"], cam_cfg["lon1"], cam_cfg["lat_top"], cam_cfg["map_h"])
    src = wsrc.Src(ep)
    d = OUT / key
    d.mkdir(parents=True, exist_ok=True)
    meta = dict(key=key, title=ep["title"], camera=cam_cfg, cuts=[])
    for i, cut in enumerate(ep["cuts"], start=1):
        img = wsrc.map_image(cam, src, cut)
        img.convert("RGB").save(d / f"map_{i}.png", compress_level=1)
        rec = dict(n=i, year=cut["year"], sub=cut.get("sub"),
                   kicker=cut["kicker"], cap=cut["cap"], src=cut["src"],
                   labels=[], areas=[])
        for spec in cut.get("focus", []):
            g = src.geom(spec)
            name = spec[2] if len(spec) > 2 and isinstance(spec[2], str) else str(spec[1])
            rec["areas"].append(dict(name=name, km2=round(wsrc.sph_area(g))))
            b = g.bounds
            if (b[0] < cam_cfg["lon0"] - 0.05 or b[2] > cam_cfg["lon1"] + 0.05
                    or b[1] < cam_cfg["lat_bot"] - 0.05 or b[3] > cam_cfg["lat_top"] + 0.05):
                print(f"  !! CLIPPED {key} cut{i} {name}: {b[0]:.1f}..{b[2]:.1f} / {b[1]:.1f}..{b[3]:.1f} "
                      f"outside camera {cam_cfg['lon0']}..{cam_cfg['lon1']} / {cam_cfg['lat_bot']}..{cam_cfg['lat_top']}")
            print(f"  {key} cut{i} {name}: {wsrc.sph_area(g):,.0f} km2")
        for lab in cut.get("labels", []):
            name, lon, lat = lab[0], lab[1], lab[2]
            x, y = cam.px(lon, lat)
            rec["labels"].append(dict(name=name, lon=lon, lat=lat, x=round(x / wsrc.S, 1),
                                      y=round(y / wsrc.S, 1), style=lab[3],
                                      dx=lab[4], dy=lab[5], anchor=lab[6]))
        meta["cuts"].append(rec)
        print(f"  {key} cut{i} {cut['year']} saved, areas {[a['km2'] for a in rec['areas']]}")
        del img
    (d / "meta.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    print(key, "ok", len(ep["cuts"]), "cuts", "plate", cam_cfg)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    for k in (ORDER if arg == "all" else [arg]):
        build(k)
