#!/usr/bin/env python3
"""Same-timestamp v4/v5 stills plus 2.5x wake crops, with optional GGT ref stills."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ggt_env as GE

OUT = GE.out_dir() / "v5_compare"
V4 = GE.out_dir() / "full_redsea_bab_el_mandeb_v4.mp4"
V5 = GE.out_dir() / "full_redsea_bab_el_mandeb_v5.mp4"

# Beats chosen to show flags/overlap (v4), first-seen callout, tanker wake, cape repeat
TIMES = [
    (6.0, "route_callout"),
    (7.0, "route_container"),
    (24.2, "houthis_yemen"),
    (29.2, "attacks_first"),
    (30.5, "attacks"),
    (35.5, "galaxy_tanker"),
    (37.0, "galaxy_turn"),
    (51.0, "cape_container"),
]

# Ship-centric crops (1080x1920). Tune after a first extract if needed.
WAKE_CROPS = {
    # cx, cy, box on the 1080 frame (center, size)
    (7.0, "v4"): (540, 980, 420),
    (7.0, "v5"): (540, 980, 420),
    (35.5, "v4"): (540, 980, 480),
    (35.5, "v5"): (540, 980, 480),
    (37.0, "v4"): (540, 980, 480),
    (37.0, "v5"): (540, 980, 480),
    (51.0, "v4"): (540, 1100, 460),
    (51.0, "v5"): (540, 1100, 460),
}


def grab(mp4: Path, t: float) -> np.ndarray:
    raw = subprocess.check_output([
        "ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4),
        "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-",
    ])
    arr = np.frombuffer(raw, dtype=np.uint8)
    # 1080x1920
    return arr.reshape((1920, 1080, 3))


def font(size: int, bold: bool = True):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(path, size)


def caption_bar(im: Image.Image, text: str, h: int = 48) -> Image.Image:
    bar = Image.new("RGB", (im.width, h), (16, 18, 22))
    d = ImageDraw.Draw(bar)
    d.text((16, 10), text, fill=(240, 240, 235), font=font(22))
    out = Image.new("RGB", (im.width, im.height + h), (16, 18, 22))
    out.paste(bar, (0, 0))
    out.paste(im, (0, h))
    return out


def hstack(imgs: list[Image.Image], gap: int = 8, bg=(16, 18, 22)) -> Image.Image:
    w = sum(i.width for i in imgs) + gap * (len(imgs) - 1)
    h = max(i.height for i in imgs)
    canvas = Image.new("RGB", (w, h), bg)
    x = 0
    for i in imgs:
        canvas.paste(i, (x, 0))
        x += i.width + gap
    return canvas


def crop_zoom(bgr: np.ndarray, cx: int, cy: int, size: int, scale: float = 2.5) -> Image.Image:
    h, w = bgr.shape[:2]
    half = size // 2
    x0, y0 = max(0, cx - half), max(0, cy - half)
    x1, y1 = min(w, cx + half), min(h, cy + half)
    cut = bgr[y0:y1, x0:x1]
    # If the ship isn't near the default center, snap to the highest-detail blob in mid-frame
    zoom = cv2.resize(cut, (int(cut.shape[1] * scale), int(cut.shape[0] * scale)), interpolation=cv2.INTER_NEAREST)
    return Image.fromarray(cv2.cvtColor(zoom, cv2.COLOR_BGR2RGB))


def auto_ship_center(bgr: np.ndarray, seed: tuple[int, int] | None = None) -> tuple[int, int]:
    """Prefer a high-frequency mid-band blob (ship/wake) near a seed."""
    h, w = bgr.shape[:2]
    y0, y1 = int(h * 0.28), int(h * 0.70)
    gray = cv2.cvtColor(bgr[y0:y1], cv2.COLOR_BGR2GRAY)
    lap = cv2.GaussianBlur(np.abs(cv2.Laplacian(gray, cv2.CV_32F, ksize=3)), (9, 9), 0)
    # suppress the caption-adjacent and large typography (bright stroke)
    yy, xx = np.unravel_index(int(np.argmax(lap)), lap.shape)
    cx, cy = int(xx), int(yy + y0)
    if seed is not None:
        # if argmax is far from seed, keep seed unless the peak is strong and reasonably close
        if abs(cx - seed[0]) > 280 or abs(cy - seed[1]) > 320:
            return seed
    return cx, cy


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    frames = {}
    for t, name in TIMES:
        a = grab(V4, t)
        b = grab(V5, t)
        frames[(t, "v4")] = a
        frames[(t, "v5")] = b
        # side-by-side full frames, scaled to half for a readable sheet
        def half(bgr, tag):
            rgb = Image.fromarray(cv2.cvtColor(cv2.resize(bgr, (540, 960), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB))
            return caption_bar(rgb, tag, 40)
        pair = hstack([half(a, f"v4  t={t:.1f}s  {name}"), half(b, f"v5  t={t:.1f}s  {name}")])
        dest = OUT / f"sbs_{name}_t{t:g}s.jpg"
        pair.save(dest, quality=92)
        print("wrote", dest)

    # wake zooms
    for t, name in TIMES:
        if "container" not in name and "tanker" not in name and "galaxy" not in name:
            continue
        zooms = []
        for ver in ("v4", "v5"):
            bgr = frames[(t, ver)]
            seed = (540, 980 if t < 50 else 1100)
            cx, cy = auto_ship_center(bgr, seed)
            z = crop_zoom(bgr, cx, cy, 440, scale=2.5)
            zooms.append(caption_bar(z, f"{ver}  t={t:.1f}s  {name}  2.5x  ({cx},{cy})", 44))
        sheet = hstack(zooms)
        dest = OUT / f"wake_{name}_t{t:g}s_2p5x.jpg"
        sheet.save(dest, quality=93)
        print("wrote", dest)

    print("OK", OUT)


if __name__ == "__main__":
    sys.exit(main() or 0)
