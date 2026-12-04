"""EOX Sentinel-2 cloudless 2016 (CC BY 4.0) 타일을 받아 메르카토르 플레이트로 굽는다.

    python3 tools/fetch_plate.py <name> <lon0> <lat0> <lon1> <lat1> <z>
    python3 tools/fetch_plate.py world_z5 -180 -62 180 80 5 --out flipcut/ranking_map/assets/plates

플레이트는 `<name>.jpg` + `<name>.json`(z, 타일 x0/y0, 크기)로 저장되고, 렌더 엔진은
json만 보고 픽셀↔경위도 변환을 한다. 타일 캐시는 `tiles/<z>/<x>_<y>.jpg`에 남으므로
범위를 넓혀 다시 구워도 이미 받은 타일은 다시 받지 않는다.
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import math
import os
import subprocess
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILE = os.path.join(ROOT, "tiles")
OUT = os.path.join(ROOT, "flipcut", "ranking_map", "assets", "plates")
URL = "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"
UA = "FlipCut-map-render/1.0"


def tx(lon, z):
    return int((lon + 180) / 360 * 2 ** z)


def ty(lat, z):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return int((1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * 2 ** z)


def job(a):
    z, x, y = a
    p = os.path.join(TILE, str(z), f"{x}_{y}.jpg")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if os.path.exists(p) and os.path.getsize(p) > 300:
        return 0
    return subprocess.run(["curl", "-s", "-f", "--retry", "2", "--max-time", "30", "-A", UA,
                           "-o", p, URL.format(z=z, x=x, y=y)]).returncode


def build(name, lon0, lat0, lon1, lat1, z, out_dir=None, quality=86):
    out = out_dir or OUT
    xs = range(tx(lon0, z), tx(lon1, z) + 1)
    ys = range(ty(lat1, z), ty(lat0, z) + 1)
    jobs = [(z, x, y) for x in xs for y in ys]
    with cf.ThreadPoolExecutor(12) as ex:
        rc = list(ex.map(job, jobs))
    print(name, len(rc), "tiles, fail", sum(1 for r in rc if r), flush=True)
    im = Image.new("RGB", (256 * len(xs), 256 * len(ys)), (8, 21, 30))
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            p = os.path.join(TILE, str(z), f"{x}_{y}.jpg")
            try:
                im.paste(Image.open(p).convert("RGB"), (256 * i, 256 * j))
            except Exception:
                pass
    os.makedirs(out, exist_ok=True)
    im.save(os.path.join(out, name + ".jpg"), quality=quality, optimize=True)
    meta = dict(name=name, z=z, src="EOX s2cloudless 2016 (CC BY 4.0)",
                x0=int(xs[0]), y0=int(ys[0]), x1=int(xs[-1]), y1=int(ys[-1]),
                nx=len(xs), ny=len(ys), w=im.width, h=im.height, zz=z,
                lon0=lon0, lat0=lat0, lon1=lon1, lat1=lat1)
    json.dump(meta, open(os.path.join(out, name + ".json"), "w"), indent=1)
    print("  plate", im.size, os.path.getsize(os.path.join(out, name + ".jpg")), flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    quality = 86
    if "--quality" in args:
        i = args.index("--quality")
        quality = int(args[i + 1])
        del args[i:i + 2]
    build(args[0], *map(float, args[1:5]), int(args[5]), quality=quality)
