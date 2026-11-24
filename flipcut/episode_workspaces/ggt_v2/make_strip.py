"""0-15 s continuous-frame strip: one frame every 0.5 s, left to right, top down.

A still pair can look right while the motion between them is broken, so this
reads the *rendered* frames the MP4 was encoded from (out/seg_v2) in order and
lays them out on one page. Every tile is 2.7 s apart in time order; the eye can
follow the camera from tile to tile the way it would in the video.

    python3 make_strip.py            # -> downloads/uk_v2_flow_strip.png
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import episode

ROOT = Path(__file__).resolve().parent
SEG = episode.seg_dir()
OUTP = Path("/workspace/downloads") / f"{episode.ep_dir().name}_v2_flow_strip.png"
FPS = 30
STEP = 0.25        # seconds between tiles
COLS = 8
TW = 232           # tile width
TH = 412


def main():
    idx = [int(round(s * FPS)) for s in
           [i * STEP for i in range(int(15.0 / STEP) + 1)] if round(s * FPS) < 450]
    font = ImageFont.truetype("/workspace/research/fonts/Montserrat-SemiBold.ttf", 20)
    small = ImageFont.truetype("/workspace/research/fonts/Montserrat-Regular.ttf", 15)
    rows = (len(idx) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * (TW + 8) + 8, rows * (TH + 30) + 30), (14, 16, 20))
    d = ImageDraw.Draw(sheet)
    d.text((10, 6), f"{episode.ep_dir().name} v2 — 0-15 s flow strip "
                    "(one frame every 0.25 s, from the rendered 30 fps frames)",
           font=font, fill=(240, 240, 245))
    for k, fi in enumerate(idx):
        p = SEG / f"f_{fi:05d}.png"
        if not p.is_file():
            continue
        im = Image.open(p).convert("RGB").resize((TW, TH), Image.LANCZOS)
        cx = 8 + (k % COLS) * (TW + 8)
        cy = 30 + (k // COLS) * (TH + 30)
        sheet.paste(im, (cx, cy + 18))
        d.text((cx + 2, cy + 1), f"t={fi / FPS:05.2f}s  f{fi}", font=small, fill=(160, 220, 180))
    sheet.save(OUTP)
    print("saved", OUTP, sheet.size, "tiles", len(idx))


if __name__ == "__main__":
    main()
