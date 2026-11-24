"""Build the Ref-vs-Ours comparison sheet (720p, 1:1 pairs)."""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import episode
import render_v2

ROOT = Path(__file__).resolve().parent
# The pairs are whatever reference stills the episode folder actually holds:
# `ref_stills/t<seconds>.jpg`, so a new reference needs no edit here.
def _pairs():
    out = []
    for p in sorted(episode.stills_dir().glob("t*")):
        try:
            out.append(float(p.stem[1:]))
        except ValueError:
            continue
    return out or [0.15, 0.60, 1.20, 3.80, 4.60, 6.20, 8.00, 9.00, 11.00, 12.00, 13.00, 15.00]
W, H = 720, 1280
CW, CH = 300, 533          # per-panel size in the sheet


def ssim(a, b):
    a = np.asarray(a.convert("L"), float)
    b = np.asarray(b.convert("L"), float)
    mu1, mu2 = a.mean(), b.mean()
    v1, v2 = a.var(), b.var()
    cov = ((a - mu1) * (b - mu2)).mean()
    c1, c2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    return ((2 * mu1 * mu2 + c1) * (2 * cov + c2)) / ((mu1 ** 2 + mu2 ** 2 + c1) * (v1 + v2 + c2))


def main():
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    font = ImageFont.truetype("/workspace/research/fonts/Montserrat-SemiBold.ttf", 17)
    small = ImageFont.truetype("/workspace/research/fonts/Montserrat-Regular.ttf", 14)
    rows = []
    for tr in _pairs():
        t = render_v2.map_ref_time(story, tl, tr)
        ours, layers = render_v2.frame(story, tl, cam, t)
        ours = ours.resize((W, H))
        cand = [episode.stills_dir() / f"t{tr:05.2f}{ext}" for ext in (".jpg", ".png")]
        cand += [episode.stills_dir() / f"t{tr:.2f}{ext}" for ext in (".jpg", ".png")]
        src = next(p for p in cand if p.is_file())
        ref = Image.open(src).convert("RGB")
        if ref.size != (W, H):
            # reference stills come from the browser player, which cannot exceed
            # the window height: 495x878 here. Same aspect, scaled once, and the
            # sheet says so, so a soft REF tile is never read as our render.
            ref = ref.resize((W, H), Image.LANCZOS)
        rows.append((tr, t, ref, ours, ssim(ref, ours), layers))
        print(f"{tr:6.2f} -> {t:6.2f}s  SSIM {ssim(ref, ours):.3f}  layers {layers}", flush=True)

    cols = 4 if len(rows) > 6 else 3
    cell_w = CW * 2 + 24
    cell_h = CH + 46
    rws = (len(rows) + cols - 1) // cols
    sheet = Image.new("RGB", (cell_w * cols, cell_h * rws), (16, 18, 22))
    d = ImageDraw.Draw(sheet)
    for i, (tr, t, ref, ours, s, layers) in enumerate(rows):
        cx, cy = (i % cols) * cell_w, (i // cols) * cell_h
        sheet.paste(ref.resize((CW, CH)), (cx + 6, cy + 34))
        sheet.paste(ours.resize((CW, CH)), (cx + CW + 12, cy + 34))
        d.text((cx + 8, cy + 8), f"REF t={tr:05.2f}s", font=font, fill=(255, 90, 90))
        d.text((cx + CW + 14, cy + 8), f"OURS t={t:05.2f}s", font=font, fill=(120, 220, 150))
        d.text((cx + 8, cy + CH + 36), f"SSIM {s:.3f} · layers {layers}", font=small, fill=(200, 200, 205))
        d.rectangle([cx + 4, cy + 32, cx + cell_w - 4, cy + CH + 35], outline=(60, 64, 72))
    out = Path("/workspace/downloads") / f"{episode.ep_dir().name}_v2_vs_ref_sheet.png"
    sheet.save(out)
    print("saved", out, sheet.size)
    json.dump([{"ref_t": r[0], "our_t": round(r[1], 3), "ssim": round(r[4], 4), "layers": r[5]} for r in rows],
              open(episode.out_dir() / "sheet_metrics.json", "w"), indent=1)


if __name__ == "__main__":
    main()
