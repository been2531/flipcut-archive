#!/usr/bin/env python3
"""One comparison sheet for the Actions run: a column per episode, QC status header, three representative frames.

env: OUT_DIR, EPISODES (space separated). Writes OUT_DIR/ci_sheet.jpg. Needs ffmpeg/ffprobe on PATH and Pillow.
Always writes a sheet and exits 0: a missing render shows as a FAIL column with "no frame" cells,
OUT_DIR is created when missing (the publish job runs on its own runner, so a failed render left no
ci_out at all), and if drawing fails the step writes an error sheet instead of crashing.
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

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


def _ensure_dir(path: str) -> str:
    """Create the sheet's directory (and any parents) before anything is written there.

    The publish job runs on its own runner, so ``ci_out`` only exists when the render job's
    upload step put it there. A failed render therefore left no directory at all and
    ``sheet.save()`` raised ``FileNotFoundError`` - the CI failure this guard removes.
    """
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    return d


def _save(sheet: "Image.Image", path: str) -> str:
    """Save the sheet, creating its directory first; never lose the sheet to a write error."""
    try:
        _ensure_dir(path)
        sheet.save(path, quality=85)
        return path
    except Exception as e:  # an uncreatable / read-only / full runner still gets a sheet
        fallback = str(Path(tempfile.gettempdir()) / Path(path).name)
        try:
            sheet.save(fallback, quality=85)
        except Exception:  # nothing left to try; the reason is printed below and main() exits 0
            pass
        print(f"WARN sheet not written to {path} ({type(e).__name__}: {e}); wrote {fallback}",
              file=sys.stderr)
        return fallback


def error_sheet(path: str, eps: list[str], err: BaseException) -> str | None:
    """A readable sheet for the case the sheet itself failed: the reason, on the red header."""
    W = max(360, len(eps or ["(none)"]) * (FW + 8) + 8)
    try:
        im = Image.new("RGB", (W, 200), (18, 18, 22))
        d = ImageDraw.Draw(im)
        f = ImageFont.load_default()
        d.rectangle([0, 0, W, 64], fill=COL["FAIL"])
        d.text((10, 10), "CI SHEET FAILED", font=f, fill=(255, 255, 255))
        d.text((10, 80), f"{type(err).__name__}: {err}"[:160], font=f, fill=(240, 240, 240))
        d.text((10, 104), "episodes: " + " ".join(eps or ["(none)"]), font=f, fill=(220, 220, 220))
        d.text((10, 128), "the render did not produce this run's frames; see the render job log",
               font=f, fill=(200, 200, 200))
    except Exception as e:  # even drawing must not break the step's contract
        print(f"WARN could not draw an error sheet ({type(e).__name__}: {e})", file=sys.stderr)
        return None
    return _save(im, path)


def main() -> int:
    out = os.environ.get("OUT_DIR") or "ci_out"
    eps = (os.environ.get("EPISODES") or "").split()
    path = os.path.join(out, "ci_sheet.jpg")
    try:
        _ensure_dir(path)
        hf, sf = font(20), font(11)
        head_h = 96
        W = max(1, len(eps)) * (FW + 8) + 8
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
        path = _save(sheet, path)
        print("sheet", path, sheet.size)
    except Exception as e:  # the step promises a sheet and exit 0, even when it cannot draw one
        fallback = error_sheet(path, eps, e)
        print("sheet", fallback, "error fallback:", type(e).__name__, e, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
