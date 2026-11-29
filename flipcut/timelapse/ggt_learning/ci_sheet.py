#!/usr/bin/env python3
"""One comparison sheet for the Actions run: a column per episode, QC status header, three representative frames.

env: OUT_DIR, EPISODES (space separated). Writes OUT_DIR/ci_sheet.jpg. Needs ffmpeg/ffprobe on PATH and Pillow.
Always writes a sheet (a missing render shows as a FAIL column) and exits 0.
"""
from __future__ import annotations

import io
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

import ci_common as C
import ggt_env as GE

FW, FH = 270, 480
COL = {"PASS": (46, 160, 67), "WARN": (219, 171, 9), "FAIL": (207, 34, 46)}
FRACS = (0.15, 0.50, 0.85)


def font(size):
    """Vendored / system font through the package's own portable lookup (no fixed path)."""
    path = GE.font_path("sans_bold") or GE.font_path("inter")
    if path:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def duration(path):
    try:
        r = subprocess.run([GE.ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                           capture_output=True, text=True, timeout=60)
        return float(r.stdout.strip())
    except Exception:
        return None


def frame(path, t):
    try:
        r = subprocess.run([GE.ffmpeg(), "-nostdin", "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1",
                            "-vf", f"scale={FW}:{FH}", "-f", "image2pipe", "-vcodec", "png", "-"],
                           capture_output=True, timeout=120)
        return Image.open(io.BytesIO(r.stdout)).convert("RGB")
    except Exception:
        return None


def main() -> int:
    out, eps = os.environ["OUT_DIR"], os.environ["EPISODES"].split()
    hf, sf = font(20), font(11)
    head_h = 96
    W = len(eps) * (FW + 8) + 8
    H = head_h + len(FRACS) * (FH + 6) + 8
    sheet = Image.new("RGB", (W, H), (18, 18, 22))
    d = ImageDraw.Draw(sheet)
    for i, e in enumerate(eps):
        x = 8 + i * (FW + 8)
        v = C.verdict(out, e)
        mp4 = f"{out}/{e}.mp4"
        dur = duration(mp4) if os.path.isfile(mp4) else None
        d.rectangle([x, 4, x + FW, head_h - 4], fill=COL[v["status"]])
        d.text((x + 8, 8), e, font=hf, fill=(255, 255, 255))
        d.text((x + 8, 34), f"{v['status']} {round(dur) if dur else '-'}s  motion {v['motion']}  audio {v['audio']}",
               font=sf, fill=(255, 255, 255))
        d.text((x + 8, 54), (", ".join(v["fails"]) or "no failing gate")[:46], font=sf, fill=(255, 255, 255))
        d.text((x + 8, 72), (", ".join(v["fails"])[46:92]), font=sf, fill=(255, 255, 255))
        for j, fr in enumerate(FRACS):
            y = head_h + j * (FH + 6)
            im = frame(mp4, dur * fr) if dur else None
            if im is None:
                d.rectangle([x, y, x + FW, y + FH], fill=(60, 60, 66))
                d.text((x + 8, y + 8), "no frame", font=sf, fill=(220, 220, 220))
            else:
                sheet.paste(im, (x, y))
                d.text((x + 6, y + 4), f"t={dur * fr:.1f}s", font=sf, fill=(255, 255, 255))
    path = f"{out}/ci_sheet.jpg"
    sheet.save(path, quality=85)
    print("sheet", path, sheet.size)
    return 0


if __name__ == "__main__":
    sys.exit(main())
