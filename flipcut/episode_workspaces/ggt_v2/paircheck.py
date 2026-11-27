"""Targeted REF|OURS pair sheets at chosen reference times (bigger panels than allpairs).

    python3 paircheck.py <tag> 20 22 25 52 ...
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import render_v2

ROOT = Path(__file__).resolve().parent
OUTD = Path("/workspace/downloads/_pair")
PW, PH = 500, 889


def ssim(a, b):
    a = np.asarray(a.convert("L").resize((180, 320)), float)
    b = np.asarray(b.convert("L").resize((180, 320)), float)
    mu1, mu2 = a.mean(), b.mean()
    v1, v2 = a.var(), b.var()
    cov = ((a - mu1) * (b - mu2)).mean()
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return ((2 * mu1 * mu2 + c1) * (2 * cov + c2)) / ((mu1 ** 2 + mu2 ** 2 + c1) * (v1 + v2 + c2))


def main(tag, times, per=3):
    OUTD.mkdir(exist_ok=True)
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    font = ImageFont.truetype("/workspace/research/fonts/Montserrat-SemiBold.ttf", 20)
    small = ImageFont.truetype("/workspace/research/fonts/Montserrat-Regular.ttf", 17)
    rows = []
    for tr in times:
        t = render_v2.map_ref_time(story, tl, tr)
        ours, layers = render_v2.frame(story, tl, cam, t)
        path = OUTD / f"{tag}_ours_{tr:05.2f}.png"
        ours.save(path)
        ref = Image.open(ROOT / "ref_stills" / f"t{tr:05.2f}.jpg").convert("RGB")
        rows.append((tr, t, ref, ours.resize((PW, PH)), ssim(ref, ours), layers))
        print(f"{tr:6.2f} -> {t:6.2f}  ssim {rows[-1][4]:.3f} layers {layers}  {path}", flush=True)
    for k in range(0, len(rows), per):
        grp = rows[k:k + per]
        sh = Image.new("RGB", (PW * 2 + 30, (PH + 40) * len(grp) + 6), (16, 18, 22))
        d = ImageDraw.Draw(sh)
        for i, (tr, t, ref, ours, s, layers) in enumerate(grp):
            cy = i * (PH + 40) + 30
            sh.paste(ref.resize((PW, PH)), (6, cy))
            sh.paste(ours, (PW + 24, cy))
            d.text((8, cy - 26), f"REF t={tr:05.2f}s", font=font, fill=(255, 90, 90))
            d.text((PW + 26, cy - 26), f"OURS t={t:05.2f}s", font=font, fill=(120, 220, 150))
            d.text((PW * 2 - 210, cy - 24), f"ssim {s:.3f} L{layers}", font=small, fill=(200, 200, 205))
        out = OUTD / f"{tag}_big_{k // per}.png"
        sh.save(out)
        print("saved", out)


if __name__ == "__main__":
    main(sys.argv[1], [float(x) for x in sys.argv[2:]])
