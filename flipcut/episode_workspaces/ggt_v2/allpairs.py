"""Render OURS at every REF still time and build REF|OURS pair sheets (audit)."""
import sys, glob, os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import render_v2

ROOT = Path(__file__).resolve().parent
OUTD = Path("/workspace/downloads/_pair")
OUTD.mkdir(exist_ok=True)

ts = sorted(glob.glob(str(ROOT / "ref_stills" / "*.jpg")))
times = [float(os.path.basename(p)[1:-4]) for p in ts]


def ssim(a, b):
    a = np.asarray(a.convert("L").resize((180, 320)), float)
    b = np.asarray(b.convert("L").resize((180, 320)), float)
    mu1, mu2 = a.mean(), b.mean()
    v1, v2 = a.var(), b.var()
    cov = ((a - mu1) * (b - mu2)).mean()
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return ((2 * mu1 * mu2 + c1) * (2 * cov + c2)) / ((mu1 ** 2 + mu2 ** 2 + c1) * (v1 + v2 + c2))


def main(tag="cur"):
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    W, H = 720, 1280
    PW, PH = 300, 533
    font = ImageFont.truetype("/workspace/research/fonts/Montserrat-SemiBold.ttf", 15)
    small = ImageFont.truetype("/workspace/research/fonts/Montserrat-Regular.ttf", 13)
    rows = []
    for tr, p in zip(times, ts):
        t = render_v2.map_ref_time(story, tl, tr)
        ours, layers = render_v2.frame(story, tl, cam, t)
        ours = ours.resize((W, H))
        ours.save(OUTD / f"{tag}_ours_{tr:05.2f}.png")
        ref = Image.open(p).convert("RGB")
        rows.append((tr, t, ref, ours, ssim(ref, ours), layers))
        print(f"{tr:6.2f} -> {t:6.2f}  ssim {rows[-1][4]:.3f} layers {layers}", flush=True)
    # pair sheets, 4 pairs per sheet
    per = 4
    for k in range(0, len(rows), per):
        grp = rows[k:k + per]
        sh = Image.new("RGB", (PW * 2 * len(grp) + 8 * len(grp), PH + 44), (16, 18, 22))
        d = ImageDraw.Draw(sh)
        for i, (tr, t, ref, ours, s, layers) in enumerate(grp):
            cx = i * (PW * 2 + 8)
            sh.paste(ref.resize((PW, PH)), (cx + 2, 40))
            sh.paste(ours.resize((PW, PH)), (cx + PW + 6, 40))
            d.text((cx + 4, 4), f"REF {tr:05.2f}", font=font, fill=(255, 90, 90))
            d.text((cx + PW + 8, 4), f"OURS {t:05.2f}", font=font, fill=(120, 220, 150))
            d.text((cx + 4, 22), f"ssim {s:.3f} L{layers}", font=small, fill=(200, 200, 205))
        out = OUTD / f"{tag}_pairs_{k//per:02d}.png"
        sh.save(out)
        print("saved", out)
    allsh = Image.new("RGB", (PW * 2 + 8, (PH + 30) * len(rows)), (16, 18, 22))
    d = ImageDraw.Draw(allsh)
    for i, (tr, t, ref, ours, s, layers) in enumerate(rows):
        allsh.paste(ref.resize((PW, PH)), (2, i * (PH + 30) + 28))
        allsh.paste(ours.resize((PW, PH)), (PW + 6, i * (PH + 30) + 28))
        d.text((4, i * (PH + 30) + 2), f"REF {tr:05.2f} | OURS {t:05.2f}  ssim {s:.3f}", font=small, fill=(220, 220, 225))
    allsh.save(OUTD / f"{tag}_all.png")
    print("saved", OUTD / f"{tag}_all.png", allsh.size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cur")
