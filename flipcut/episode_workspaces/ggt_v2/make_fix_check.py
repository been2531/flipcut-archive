"""Build downloads/uk_v2_module_fixes_check.png — the four module fixes, one sheet.

    python3 make_fix_check.py

Renders each still from the current modules (no MP4, no re-encode) and labels it
with the fix and the measured number the fix is held to. `12.00 s` is included
because `b03_capitals` runs 11.25-12.68 s in this timeline: the Ireland fill that
was removed is only on screen *inside* b03, while 13.51 s falls in b04 (where
Ireland was already unpainted) and is kept for the coast-stroke comparison.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import render_v2                              # noqa: E402

OUT = Path("/workspace/downloads/uk_v2_module_fixes_check.png")
FONTS = Path("/workspace/research/fonts")
PANEL = (540, 960)
GAP = 18
PAD = 26
INK = (238, 240, 244)
DIM = (150, 158, 172)
ACC = (120, 214, 160)

SHOTS = [
    (0.25, "0.25 s", "wordmark: centred, >= 5 %W margin",
     "width re-clamped on the drawn sprite, centred: the `U` is no longer cut"),
    (12.00, "12.00 s", "b03: Ireland no longer painted",
     "the Ireland fill is gone; the republic keeps its own satellite colours"),
    (13.51, "13.51 s", "small-island coast stroke attenuated",
     "1 px / alpha 96 below a 70 px span (was 2 px / alpha 228): no more white dots"),
    (14.35, "14.35 s", "flash overlay drawn",
     "the box-less flash is no longer skipped: the 14.22-14.58 s exposure plays"),
]


def wrap(d, text, font, width):
    """Greedy wrap to a measured pixel width (no overflow into the next panel)."""
    out, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if d.textlength(trial, font=font) <= width or not line:
            line = trial
        else:
            out.append(line)
            line = word
    if line:
        out.append(line)
    return out


def main():
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    w, h = PANEL
    cols = 2
    sheet_w = PAD * 2 + w * cols + GAP * (cols - 1)
    sheet_h = PAD * 2 + 108 + (h + 96) * 2 + GAP
    im = Image.new("RGB", (sheet_w, sheet_h), (12, 14, 18))
    d = ImageDraw.Draw(im)
    f_t = ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 30)
    f_h = ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 20)
    f = ImageFont.truetype(str(FONTS / "Montserrat-Regular.ttf"), 15)
    d.text((PAD, PAD), "UK v2 - module fixes check (four defects baked into work/ggt_v2)",
           font=f_t, fill=INK)
    d.text((PAD, PAD + 40),
           "rendered from the patched modules at 1080x1920 · no MP4 re-encode · "
           "camera_burst.py · comp.py · story_v2.json · qc_v2.py",
           font=f, fill=DIM)
    for i, (t, tlab, head, note) in enumerate(SHOTS):
        fr, layers = render_v2.frame(story, tl, cam, t)
        fr = fr.convert("RGB").resize(PANEL, Image.LANCZOS)
        cx = PAD + (i % cols) * (w + GAP)
        cy = PAD + 108 + (i // cols) * (h + 96 + GAP)
        im.paste(fr, (cx, cy))
        d.rectangle([cx, cy, cx + w - 1, cy + h - 1], outline=(52, 58, 70))
        d.text((cx, cy + h + 10), f"{tlab}  ·  {head}", font=f_h, fill=ACC)
        yy = cy + h + 40
        for line in wrap(d, note, f, w - 6):
            d.text((cx, yy), line, font=f, fill=DIM)
            yy += 20
        d.text((cx, yy + 2), f"layers drawn: {layers}", font=f, fill=(110, 116, 128))
        print(t, layers)
    im.save(OUT)
    print("saved", OUT, im.size)


if __name__ == "__main__":
    main()
