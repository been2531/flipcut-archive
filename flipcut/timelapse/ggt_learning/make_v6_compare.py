#!/usr/bin/env python3
"""v6 vs GGT and v6 vs Coggnize stills for the v6 report.

v6 is a GGT copy + kept_ours. Coggnize frames are shown only as premium-candidate
references; they were not applied to the render.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ggt_env as GE

OUT = GE.out_dir() / "v6_compare"
V6 = GE.out_dir() / "full_redsea_bab_el_mandeb_v6.mp4"
COG = Path("/workspace/research/coggnize_refs")
GGT = Path("/workspace/research/ggt_refs")
PREMIUM = GE.out_dir() / "coggnize_premium_refs"

# (left_mp4, left_t, left_tag, right_mp4, right_t, right_tag, out_name)
PAIRS = [
    # GGT copy check (modern_geo typography / map, no planted flags)
    (
        str(next((c for c in [GGT/"dl"/"ref_oGrW_SVy-UI.mp4", GGT/"oGrW_SVy-UI.mp4", GGT/"ref_oGrW_SVy-UI.mp4"] if c.exists()), None)),
        8.0, "GGT oGrW_SVy-UI  t=8.0s  country type on land",
        str(V6), 24.2, "v6  t=24.2s  Yemen/Houthis (GGT copy, no planted flags)",
        "ggt_vs_v6_labels.jpg",
    ),
    # Coggnize aircraft (deferred) vs v6 ships
    (
        str(COG / "LCHCTQCA7YY.mp4"), 10.0,
        "Coggnize LCHCTQCA7YY  t=10.0s  Tu-95 (premium, not in v6)",
        str(V6), 35.5, "v6  t=35.5s  tanker + speed-proportional wake (kept_ours)",
        "cog_tu95_vs_v6_tanker.jpg",
    ),
    # Coggnize medallion (deferred) vs v6 typography
    (
        str(COG / "OwwIxhPXheI.mp4"), 47.5,
        "Coggnize OwwIxhPXheI  t=47.5s  Hirohito medallion (premium, not in v6)",
        str(V6), 24.2, "v6  t=24.2s  stroked type, no portrait plate",
        "cog_medallion_vs_v6.jpg",
    ),
    # Coggnize explosion (deferred) vs v6
    (
        str(COG / "LCHCTQCA7YY.mp4"), 28.5,
        "Coggnize LCHCTQCA7YY  t=28.5s  Tsar Bomba flash (premium, not in v6)",
        str(V6), 30.5, "v6  t=30.5s  Red Sea attack beat (GGT copy)",
        "cog_explosion_vs_v6.jpg",
    ),
    # Coggnize building landmark (deferred)
    (
        str(COG / "DB7JrTfqbpE.mp4"), 35.0,
        "Coggnize DB7JrTfqbpE  t=35.0s  Kijong-dong 3D village (premium, not in v6)",
        str(V6), 6.0, "v6  t=6.0s  route callout, no 3D landmark mesh",
        "cog_village_vs_v6.jpg",
    ),
]


def ffprobe_wh(mp4: str) -> tuple[int, int]:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", mp4,
    ], text=True).strip()
    w, h = out.split("x")
    return int(w), int(h)


def grab(mp4: str, t: float, tw=540, th=960) -> Image.Image:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", mp4,
        "-frames:v", "1",
        "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease,pad={tw}:{th}:(ow-iw)/2:(oh-ih)/2:color=101014",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ])
    return Image.fromarray(np.frombuffer(raw, np.uint8).reshape((th, tw, 3)), "RGB")


def font(size: int):
    path = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
    return ImageFont.truetype(str(path), size) if path.exists() else ImageFont.load_default()


def caption(im: Image.Image, text: str, h: int = 64) -> Image.Image:
    bar = Image.new("RGB", (im.width, h), (16, 18, 22))
    d = ImageDraw.Draw(bar)
    d.text((12, 8), text, fill=(240, 240, 235), font=font(16))
    out = Image.new("RGB", (im.width, im.height + h), (16, 18, 22))
    out.paste(bar, (0, 0))
    out.paste(im, (0, h))
    return out


def hstack(imgs: list[Image.Image], gap: int = 8) -> Image.Image:
    w = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    h = max(i.height for i in imgs)
    canvas = Image.new("RGB", (w, h), (16, 18, 22))
    x = 0
    for i in imgs:
        canvas.paste(i, (x, 0))
        x += i.width + gap
    return canvas


def main() -> int:
    if not V6.exists():
        print(f"missing {V6}", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    written = []
    for left, lt, ltag, right, rt, rtag, name in PAIRS:
        if not left or not Path(left).exists():
            print("skip (missing left)", name, left)
            continue
        a = caption(grab(left, lt), ltag)
        b = caption(grab(right, rt), rtag)
        sheet = hstack([a, b])
        dest = OUT / name
        sheet.save(dest, quality=92)
        print("wrote", dest)
        written.append(dest)
    print("OK", len(written), "sheets in", OUT)
    return 0


if __name__ == "__main__":
    sys.exit(main())
