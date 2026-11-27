"""BEFORE/AFTER for the antimeridian blank band (darien_gap 1.5-3.3 s).

BEFORE = the code as it was: `darien_globe` is a *crop* of the z4 world, so a
frame whose west edge passes -179 had no plate at all and `_carrier` filled it
with flat (8,48,66). AFTER = `world_z4` (full -180..180 plate, x wraps by wp).

    GGT_EP=... python3 dbg/make_blank_sheet.py
"""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw, ImageFont
import plate, render_v2

OUT = Path("/workspace/downloads/darien_v2_blank_fix_before_after.png")
FONTS = Path("/workspace/research/fonts")
PANEL = (432, 768)
GAP, PAD = 16, 24
INK, DIM, ACC, WARN = (238, 240, 244), (150, 158, 172), (120, 214, 160), (240, 110, 96)
TIMES = [1.70, 1.83, 2.00, 3.17]


def no_world():
    """Old plate set: everything except the full-world plate."""
    plate._PLATES = [p for p in plate.plates() if not p.get("wrap")]


def main():
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    real = plate.plates()

    def shots():
        out = []
        for t in TIMES:
            c = cam.at(t)
            pad = plate.pad_frac(c)
            out.append((t, render_v2.frame(story, tl, cam, t)[0], pad, plate.source(c)["name"]))
        return out

    # BEFORE: hide the world plate (the previous behaviour)
    plate._PLATES = [p for p in real if not p.get("wrap")]
    before = shots()
    # AFTER: the world plate (and its wrap) is in the index
    plate._PLATES = real
    after = shots()

    w, h = PANEL
    sheet = Image.new("RGB", (PAD * 2 + w * 2 + GAP, PAD + 74 + (h + 40) * len(TIMES)), (12, 14, 18))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 26)
    f_h = ImageFont.truetype(str(FONTS / "Montserrat-SemiBold.ttf"), 16)
    f = ImageFont.truetype(str(FONTS / "Montserrat-Regular.ttf"), 13)
    d.text((PAD, PAD), "Darien Gap · 1.7–3.2 s: 왼쪽 지도가 비던 원인과 수정", font=f_t, fill=INK)
    d.text((PAD, PAD + 36), "BEFORE = plate 없음(안티메리디안) → flat fill  |  AFTER = world_z4 판 + 경도 래핑",
           font=f, fill=DIM)
    for i in range(len(TIMES)):
        for col, (rows, head, colr) in enumerate(((before, "BEFORE", WARN), (after, "AFTER", ACC))):
            t, fr, pad, src = rows[i]
            cx = PAD + col * (w + GAP)
            cy = PAD + 74 + i * (h + 40)
            sheet.paste(fr.convert("RGB").resize(PANEL, Image.LANCZOS), (cx, cy))
            d.rectangle([cx, cy, cx + w - 1, cy + h - 1], outline=(52, 58, 70))
            d.text((cx, cy + h + 8), f"{head}  t={t:.2f}s · {src} · pad {pad*100:.1f}%",
                   font=f_h, fill=colr)
            print(head, t, src, round(pad, 4))
    sheet.save(OUT)
    print("saved", OUT, sheet.size)


if __name__ == "__main__":
    main()
