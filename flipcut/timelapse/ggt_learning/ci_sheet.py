#!/usr/bin/env python3
"""One comparison sheet for the Actions run: a column per episode, QC status header, three representative frames.

env: OUT_DIR, EPISODES (space separated). Writes OUT_DIR/ci_sheet.jpg. Needs ffmpeg/ffprobe on PATH and Pillow.
Always writes a sheet and exits 0: a missing render shows as a FAIL column with "no frame" cells,
OUT_DIR is created when missing (the publish job runs on its own runner, so a failed render left no
ci_out at all), and if drawing fails the step writes an error sheet instead of crashing.
"""
from __future__ import annotations

import io
import json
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
# Scale-pop crops (P1-A): up to this many of the motion strip's label_scale_pop_events per
# episode, each shown prev/cur side by side so the cause can be read off the pixels.
POP_MAX = 4
POP_W = 131                 # tile width for a scale-pop crop (two per row would be 131)
POP_CAP = 18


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
        out = (r.stdout or "").strip()
        try:
            return float(out)
        except ValueError:
            # ffprobe builds that ignore csv here answer JSON; read the field instead of
            # dropping every frame cell on a parse quirk.
            data = json.loads(out)
            return float((data.get("format") or {}).get("duration"))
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


def frame_crop(path, t, box, out_w=POP_W, pad_frac=0.18, min_h=24, max_h=96):
    """Crop a 1080-grid box out of the mp4 at ``t``, as fractions of the source frame.

    The crop filter is given ``iw``/``ih`` fractions, so the source resolution never has to be
    probed (the CI's ffprobe build may not report it) and a 1080x1920 assumption cannot go
    wrong on an odd-size render. The tile keeps the crop's own aspect: a wide name stays a wide,
    short strip instead of being squeezed into a square the sheet's caption can swallow.
    """
    try:
        x, y, w, h = (float(v) for v in box[:4])
        px, py = max(10.0, w * pad_frac * 0.35), max(9.0, h * pad_frac)
        fx = max(0.0, (x - px) / 1080.0)
        fy = max(0.0, (y - py) / 1920.0)
        fw = min(1.0 - fx, (w + 2 * px) / 1080.0)
        fh = min(1.0 - fy, (h + 2 * py) / 1920.0)
        if fw <= 0 or fh <= 0:
            return None
        out_h = int(round(out_w * (fh * 1920.0) / max(1e-6, fw * 1080.0)))
        out_h = max(min_h, min(max_h, out_h))
        vf = (f"crop=iw*{fw:.5f}:ih*{fh:.5f}:iw*{fx:.5f}:ih*{fy:.5f},"
              f"scale={out_w}:{out_h}:flags=neighbor")
        r = subprocess.run([GE.ffmpeg(), "-nostdin", "-v", "error", "-ss", f"{t:.2f}", "-i", path,
                            "-frames:v", "1", "-vf", vf, "-f", "image2pipe", "-vcodec", "png", "-"],
                           capture_output=True, timeout=120)
        return Image.open(io.BytesIO(r.stdout)).convert("RGB")
    except Exception:
        return None


def pop_events(out: str, ep: str) -> list[dict]:
    """The motion strip's label scale-pop events, richest first (the sheet shows the worst)."""
    try:
        rep = json.loads(Path(f"{out}/{ep}_qc_motion_strip.json").read_text(encoding="utf-8"))
    except Exception:
        return []
    evs = list(((rep.get("metrics") or {}).get("label_scale_pop_events")) or [])
    return sorted(evs, key=lambda e: -float(e.get("pop_pct") or 0.0))


def pop_caption(e: dict) -> str:
    """One line that fits a column: when, how much, which label, and the attributed cause."""
    who = ((e.get("renderer_label") or {}).get("text")) or ""
    cause = str(e.get("cause") or "")
    art = str(e.get("artifact") or "").replace("glyph_", "g_").replace("plate_ink", "plate")
    tag = "scale" if cause == "label_scale" else (f"read:{art}" if art else "read")
    return f"t={float(e.get('t_s') or 0):.1f}s {float(e.get('pop_pct') or 0):+.0f}% {who} {tag}".strip()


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
        # Scale-pop crops make the sheet taller, so their rows are counted before the canvas.
        pops = {e: pop_events(out, e)[:POP_MAX] for e in eps}
        pop_rows = max([len(v) for v in pops.values()], default=0)
        pop_block = (POP_CAP + 4 + pop_rows * (POP_CAP + 2 * 96 + 8)) if pop_rows else 0
        W = max(1, len(eps)) * (FW + 8) + 8
        H = head_h + len(FRACS) * (FH + 6) + pop_block + 8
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
            # Scale-pop evidence: prev/cur crops of each flagged label, with its cause, so the
            # sheet shows whether the word really changed size or the detector mis-read it.
            # Each event gets the full column width; the two crops sit one above the other so a
            # 390 px-wide name is still readable at this size.
            y = head_h + len(FRACS) * (FH + 6)
            evs = pops.get(e) or []
            if pop_rows:
                d.text((x + 4, y + 2), f"label scale pops: {len(evs)}", font=sf,
                       fill=(240, 120, 120) if evs else (150, 210, 175))
                y += POP_CAP + 4
                for ev in evs:
                    t_cur = float(ev.get("t_s") or 0.0)
                    t_prev = float(ev.get("prev_t_s") or max(0.0, t_cur - 0.4))
                    box_c = ev.get("bbox_cur_1080") or [0, 0, 80, 40]
                    box_p = ev.get("bbox_prev_1080") or box_c
                    d.text((x + 2, y), pop_caption(ev)[:40], font=sf, fill=(235, 235, 240))
                    y += POP_CAP
                    for k, (tt, bx) in enumerate(((t_prev, box_p), (t_cur, box_c))):
                        im = frame_crop(mp4, min(tt, max(0.0, (dur or tt) - 0.05)), bx)
                        tile_h = im.height if im is not None else 28
                        if im is None:
                            d.rectangle([x, y, x + FW, y + tile_h], fill=(60, 60, 66))
                        else:
                            sheet.paste(im, (x, y))
                        d.text((x + 3, y + 1), ("prev" if k == 0 else "cur"), font=sf,
                               fill=(255, 230, 120))
                        y += tile_h + 2
                    y += 4
        path = _save(sheet, path)
        print("sheet", path, sheet.size)
    except Exception as e:  # the step promises a sheet and exit 0, even when it cannot draw one
        fallback = error_sheet(path, eps, e)
        print("sheet", fallback, "error fallback:", type(e).__name__, e, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
