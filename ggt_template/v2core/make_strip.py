"""Review strip: one frame every `step` seconds, straight from the delivered MP4.

Why this exists (2026-11-19): a 9-still sheet looked clean while the video was
not — `France` sat on the Bay of Biscay for four seconds, `623 km` flipped from
vertical to horizontal mid-shot, `620 km BELGIUM` was up before the camera
arrived, and `Guyane française` was printed twice on one frame. None of that is
visible on nine stills; all of it is visible on a 0.5 s strip.

    # the first 15 s, 0.5 s apart, from the delivered file
    python3 make_strip.py /workspace/downloads/ep.mp4 --end 15 --step 0.5 \
        --out /workspace/downloads/ep_first15s_strip.jpg

    # first 15 s + a strip around every cut in the episode's own timeline
    python3 make_strip.py ep.mp4 --end 15 --step 0.5 --cuts \
        --out /workspace/downloads/ep_strip.jpg

    # any window, from the episode folder's rendered frames
    python3 make_strip.py --start 60 --end 70 --step 1.0

`--cuts` reads `out/master_timeline.json` (or `timeline.json`) beside the story,
so a "cut" is a beat boundary the engine actually timed, not a guessed scene
change. Each cut gets `--cut-before` seconds before it and `--cut-after` after.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import episode

DEFAULT_STEP = 0.25
DEFAULT_COLS = 8
TILE_W = 232
TILE_H = 412
HDR = 30


def _fonts():
    import gv2
    try:
        big = ImageFont.truetype(gv2.face("montserrat_semibold"), 20)
        small = ImageFont.truetype(gv2.face("montserrat_medium"), 15)
    except Exception:                                             # noqa: BLE001
        big = small = ImageFont.load_default()
    return big, small


def _times(a, b, step):
    n = max(1, int(round((b - a) / step)))
    return [round(a + i * step, 3) for i in range(n + 1) if a + i * step <= b + 1e-6]


def _cut_times():
    """Beat boundaries of the current episode, from its own timeline."""
    try:
        p = episode.timeline_path()
        tl = json.loads(Path(p).read_text())
        return sorted({round(float(b["t0"]), 2) for b in tl.get("beats") or []})[1:]
    except Exception:                                             # noqa: BLE001
        return []


def _grab_video(path, times, fps=30):
    """Decoded frames at `times` (nearest frame), one pass over the file.

    A time past the last frame (a 70.000 s request on a 70.000 s file) maps to the
    last frame that exists instead of a hole in the sheet.
    """
    import av
    want = {}
    for t in sorted(set(times)):
        want[int(round(t * fps))] = t
    out, last = {}, None
    c = av.open(str(path))
    try:
        for i, frame in enumerate(c.decode(video=0)):
            last = (i, frame)
            if i in want:
                out[want[i]] = frame.to_image().convert("RGB")
                if len(out) == len(want):
                    break
    finally:
        c.close()
    if last is not None and len(out) < len(want):
        im = last[1].to_image().convert("RGB")
        for i, t in want.items():
            if t not in out and i >= last[0]:
                out[t] = im
    return out


def _grab_frames(times, fps=30):
    """Frames the render wrote (out/seg_v2/f_XXXXX.png)."""
    seg = episode.seg_dir()
    out = {}
    for t in times:
        p = seg / f"f_{int(round(t * fps)):05d}.png"
        if p.is_file():
            out[t] = Image.open(p).convert("RGB")
    return out


def _section(sheet, d, title, times, got, font, small, cols=TILE_W and DEFAULT_COLS,
             tw=TILE_W, th=TILE_H, top=0):
    d.text((10, top + 6), title, font=font, fill=(240, 240, 245))
    for k, t in enumerate(times):
        im = got.get(t)
        cx = 8 + (k % cols) * (tw + 8)
        cy = top + HDR + (k // cols) * (th + HDR)
        d.text((cx + 2, cy + 1), f"t={t:05.2f}s", font=small, fill=(160, 220, 180))
        if im is None:
            d.text((cx + 8, cy + th // 2), "missing", font=small, fill=(255, 90, 90))
            continue
        sheet.paste(im.resize((tw, th), Image.LANCZOS), (cx, cy + 18))
    rows = (len(times) + cols - 1) // cols
    return top + HDR + rows * (th + HDR)


def build(video=None, start=0.0, end=15.0, step=0.5, cuts=False, cut_before=1.0,
          cut_after=2.0, out=None, cols=DEFAULT_COLS, tw=TILE_W, th=TILE_H):
    font, small = _fonts()
    sections = []

    # the main window
    t_first = _times(start, end, step)
    sections.append((f"{episode.ep_dir().name} — {start:g}-{end:g} s, one frame every {step:g} s"
                     f" ({len(t_first)} tiles, decoded from the delivered file)"
                     if video else
                     f"{episode.ep_dir().name} — {start:g}-{end:g} s, every {step:g} s", t_first))

    # a window around every cut
    if cuts:
        for c in _cut_times():
            a = max(0.0, c - cut_before)
            b = c + cut_after
            sections.append((f"cut @ {c:.2f} s", _times(a, b, step)))

    times = sorted({t for _t, ts in sections for t in ts})
    got = _grab_video(video, times) if video else _grab_frames(times)

    width = 8 + cols * (tw + 8)
    # height: lay out once to measure
    probe = Image.new("RGB", (width, 10))
    d = ImageDraw.Draw(probe)
    y = 0
    plan = []
    for title, ts in sections:
        rows = (len(ts) + cols - 1) // cols
        plan.append((title, ts, y))
        y += HDR + rows * (th + HDR)
    sheet = Image.new("RGB", (width, y + 10), (14, 16, 20))
    d = ImageDraw.Draw(sheet)
    for title, ts, top in plan:
        _section(sheet, d, title, ts, got, font, small, cols=cols, tw=tw, th=th, top=top)
    dest = Path(out) if out else episode.out_root() / f"{episode.ep_dir().name}_strip.jpg"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.suffix.lower() in (".jpg", ".jpeg"):
        sheet.save(dest, quality=92)
    else:
        sheet.save(dest)
    print(json.dumps({"strip": str(dest), "size": sheet.size, "tiles": len(times),
                      "sections": len(sections), "video": str(video) if video else None}))
    return dest


def legacy():
    """`ggt.py strip <ep>`: the old 0-15 s flow strip from the rendered frames."""
    seg = episode.seg_dir()
    step = DEFAULT_STEP
    times = [i * step for i in range(int(15.0 / step) + 1)]
    got = _grab_frames(times)
    font, small = _fonts()
    cols, tw, th = DEFAULT_COLS, 232, 412
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (8 + cols * (tw + 8), HDR + rows * (th + HDR) + 10), (14, 16, 20))
    d = ImageDraw.Draw(sheet)
    _section(sheet, d, f"{episode.ep_dir().name} v2 — 0-15 s flow strip "
                       f"(one frame every {step} s, from the rendered 30 fps frames)",
             times, got, font, small, cols=cols, tw=tw, th=th, top=0)
    out = episode.out_root() / f"{episode.ep_dir().name}_v2_flow_strip.png"
    sheet.save(out)
    print("saved", out, sheet.size, "tiles", len(times))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="0.5 s review strip from an MP4 (or rendered frames)")
    ap.add_argument("video", nargs="?", help="MP4 to decode; omit for the episode's rendered frames")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=15.0)
    ap.add_argument("--step", type=float, default=0.5)
    ap.add_argument("--cuts", action="store_true", help="also lay out a window around every cut")
    ap.add_argument("--cut-before", type=float, default=1.0)
    ap.add_argument("--cut-after", type=float, default=2.0)
    ap.add_argument("--cols", type=int, default=DEFAULT_COLS)
    ap.add_argument("--tw", type=int, default=TILE_W)
    ap.add_argument("--th", type=int, default=TILE_H)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.video is None and a.start == 0.0 and a.end == 15.0 and a.step == DEFAULT_STEP:
        return legacy()
    return build(Path(a.video) if a.video else None, a.start, a.end, a.step, a.cuts,
                 a.cut_before, a.cut_after, a.out, a.cols, a.tw, a.th)


if __name__ == "__main__":
    main()
