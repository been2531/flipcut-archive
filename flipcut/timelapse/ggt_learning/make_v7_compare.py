#!/usr/bin/env python3
"""v6 vs v7 stills: tanker labels, region extent, explosion."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ggt_env as GE

OUT = GE.out_dir() / "v7_compare"
V6 = GE.out_dir() / "full_redsea_bab_el_mandeb_v6.mp4"
V7 = GE.out_dir() / "full_redsea_bab_el_mandeb_v7.mp4"

# (t, tag, out_name) — same timestamp both sides
PAIRS = [
    (35.5, "tanker / Galaxy Leader label", "v6_vs_v7_tanker_label.jpg"),
    (24.2, "Yemen region extent (wash + glow)", "v6_vs_v7_region_extent.jpg"),
    (30.5, "attack / explosion beat", "v6_vs_v7_explosion.jpg"),
]


def grab(mp4: str, t: float, tw=540, th=960) -> Image.Image:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", mp4, "-frames:v", "1",
        "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:color=101014",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    return Image.fromarray(np.frombuffer(raw, np.uint8).reshape((th, tw, 3)), "RGB")


def font(size: int):
    path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def caption(im: Image.Image, text: str, h: int = 56) -> Image.Image:
    bar = Image.new("RGB", (im.width, h), (16, 18, 22))
    ImageDraw.Draw(bar).text((12, 16), text, fill=(240, 240, 235), font=font(16))
    out = Image.new("RGB", (im.width, im.height + h), (16, 18, 22))
    out.paste(bar, (0, 0))
    out.paste(im, (0, h))
    return out


def hstack(imgs, gap=8):
    w = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    h = max(i.height for i in imgs)
    canvas = Image.new("RGB", (w, h), (16, 18, 22))
    x = 0
    for i in imgs:
        canvas.paste(i, (x, 0))
        x += i.width + gap
    return canvas


def main() -> int:
    if not V6.exists() or not V7.exists():
        print("missing v6 or v7", V6.exists(), V7.exists(), file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    # also a 5-frame tanker strip
    times = [33.5, 34.5, 35.5, 36.5, 37.5]
    rows = []
    for t in times:
        a = caption(grab(str(V6), t, 216, 384), f"v6  t={t:.1f}s", 36)
        b = caption(grab(str(V7), t, 216, 384), f"v7  t={t:.1f}s", 36)
        rows.append(hstack([a, b], gap=4))
    strip = Image.new("RGB", (rows[0].width, sum(r.height for r in rows) + 4 * 6), (16, 18, 22))
    y = 0
    for r in rows:
        strip.paste(r, (0, y))
        y += r.height + 6
    (OUT / "v6_vs_v7_tanker_label_strip.jpg").parent.mkdir(parents=True, exist_ok=True)
    strip.save(OUT / "v6_vs_v7_tanker_label_strip.jpg", quality=92)
    print("wrote", OUT / "v6_vs_v7_tanker_label_strip.jpg")
    for t, tag, name in PAIRS:
        a = caption(grab(str(V6), t), f"v6  t={t:.1f}s  {tag}")
        b = caption(grab(str(V7), t), f"v7  t={t:.1f}s  {tag}")
        sheet = hstack([a, b])
        dest = OUT / name
        sheet.save(dest, quality=92)
        print("wrote", dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
