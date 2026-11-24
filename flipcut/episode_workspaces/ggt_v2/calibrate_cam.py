"""Match our camera framing to a reference still by coloured-fill area.

The reference is not a web-mercator crop (its x scale runs ~1.4x the mercator
x scale), so a bbox fit over-reads. Area fraction of the coloured fills is
projection-tolerant: iterate hd until our fill covers the same share of the
frame the reference does, keeping the centre from the bbox solve.
"""
import json
import math
import sys

import cv2
import numpy as np
from PIL import Image

W, H = 720, 1280


def frac(a):
    a = np.asarray(a.convert("RGB")).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    red = (r > 100) & (g < 105) & (b < 105) & (r - g > 50) & (r - b > 50)
    blue = (b > 100) & (b - r > 45) & (b - g > 25) & (g < 150)
    green = (g > 85) & (g - r > 25) & (g - b > 25)
    orange = (r > 130) & (g > 80) & (g < 185) & (b < 100) & (r - b > 70) & (g - b > 35)
    pink = (r > 195) & (r < 252) & (b > 150) & (b < 225) & (g > 150) & (g < 220) & (r - b > 12)
    m = red | blue | green | orange | pink
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    return float(m.sum()) / (W * H)


def main():
    import render_v2
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    pairs = [(float(x.split(":")[0]), x.split(":")[1]) for x in sys.argv[1:]]
    out = {}
    for tr, bid in pairs:
        ref = Image.open(f"/workspace/work/ggt_v2/ref_stills/t{tr:05.2f}.jpg")
        rf = frac(ref)
        t = render_v2.map_ref_time(story, tl, tr)
        b = next(b for b in story["beats"] if b["id"] == bid)
        tb = next(b for b in tl["beats"] if b["id"] == bid)
        # which move key covers t
        keys = b["cam"]["moves"]
        rel = t - tb["t0"]
        ki = min(range(len(keys)), key=lambda i: abs(keys[i][0] - rel))
        frames = []
        for it in range(3):
            fr, _ = render_v2.frame(story, tl, cam, t)
            of = frac(fr.resize((W, H)))
            ratio = math.sqrt(max(of, 1e-6) / max(rf, 1e-6))
            frames.append((round(of, 4), round(ratio, 3), keys[ki][3]))
            if abs(ratio - 1) < 0.05:
                break
            keys[ki][3] = round(keys[ki][3] * ratio, 2)
            cam = render_v2.build_camera(story, tl)
        out[bid] = keys
        print(f"ref {tr:05.2f} {bid:18s} ref_frac {rf:.5f} ours " +
              " -> ".join(f"{o[0]:.5f}(x{o[1]:.2f},hd{o[2]})" for o in frames), flush=True)
    json.dump(story, open("/workspace/work/ggt_v2/story_v2.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
