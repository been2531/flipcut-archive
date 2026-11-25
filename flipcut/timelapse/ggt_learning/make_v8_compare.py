#!/usr/bin/env python3
"""v7 vs v8 stills, plus v8 vs Coggnize reference frames."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ggt_env as GE

OUT = GE.out_dir() / "v8_compare"
V7 = GE.out_dir() / "full_redsea_bab_el_mandeb_v7.mp4"
V8 = GE.out_dir() / "full_redsea_bab_el_mandeb_v8.mp4"
COG = GE.out_dir() / "coggnize_premium_refs"

PAIRS = [
    (35.5, "tanker / Galaxy Leader label", "v7_vs_v8_tanker_label.jpg"),
    (24.2, "Yemen region extent (wash + glow)", "v7_vs_v8_region_extent.jpg"),
    (30.5, "attack / explosion beat", "v7_vs_v8_explosion.jpg"),
]

COG_PAIRS = [
    (COG / "LCHCTQCA7YY" / "LCHCTQCA7YY_t10.00.jpg",
     "Coggnize LCHCTQCA7YY  t=10.0s  Tu-95 motion",
     29.8, "v8  t=29.8s  missile/drone Tu-95 flight",
     "cog_tu95_vs_v8.jpg"),
    (COG / "LCHCTQCA7YY" / "LCHCTQCA7YY_t16.00.jpg",
     "Coggnize LCHCTQCA7YY  t=16.0s  scale + contact shadow",
     29.5, "v8  t=29.5s  height via scale + shadow",
     "cog_height_vs_v8.jpg"),
    (COG / "LCHCTQCA7YY" / "LCHCTQCA7YY_t23.50.jpg",
     "Coggnize LCHCTQCA7YY  t=23.5s  explosion (no shake)",
     30.5, "v8  t=30.5s  flash + shock ring + smoke",
     "cog_explosion_vs_v8.jpg"),
]


def grab(mp4: str, t: float, tw=540, th=960) -> Image.Image:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", mp4, "-frames:v", "1",
        "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:color=101014",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    return Image.fromarray(np.frombuffer(raw, np.uint8).reshape((th, tw, 3)), "RGB")


def load_still(path: Path, tw=540, th=960) -> Image.Image:
    im = Image.open(path).convert("RGB")
    im = im.resize((tw, th), Image.Resampling.LANCZOS)
    return im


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
    if not V8.exists():
        print("missing v8", V8, file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    if V7.exists():
        times = [33.5, 34.5, 35.5, 36.5, 37.5]
        rows = []
        for t in times:
            a = caption(grab(str(V7), t, 216, 384), f"v7  t={t:.1f}s", 36)
            b = caption(grab(str(V8), t, 216, 384), f"v8  t={t:.1f}s", 36)
            rows.append(hstack([a, b], gap=4))
        strip = Image.new("RGB", (rows[0].width, sum(r.height for r in rows) + 4 * 6), (16, 18, 22))
        y = 0
        for r in rows:
            strip.paste(r, (0, y))
            y += r.height + 6
        strip.save(OUT / "v7_vs_v8_tanker_label_strip.jpg", quality=92)
        print("wrote", OUT / "v7_vs_v8_tanker_label_strip.jpg")
        for t, tag, name in PAIRS:
            a = caption(grab(str(V7), t), f"v7  t={t:.1f}s  {tag}")
            b = caption(grab(str(V8), t), f"v8  t={t:.1f}s  {tag}")
            dest = OUT / name
            hstack([a, b]).save(dest, quality=92)
            print("wrote", dest)
    for ref, left_tag, t, right_tag, name in COG_PAIRS:
        if not ref.exists():
            print("missing cog still", ref, file=sys.stderr)
            continue
        a = caption(load_still(ref), left_tag)
        b = caption(grab(str(V8), t), right_tag)
        dest = OUT / name
        hstack([a, b]).save(dest, quality=92)
        print("wrote", dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
