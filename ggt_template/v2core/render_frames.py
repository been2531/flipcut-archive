"""Render the 15 s test's frames in chunks (the shell caps one call at 5 min).

    python3 render_frames.py 0 150      # frames 0..149 -> out/seg_v2 + counts_0_150.json
Then:
    python3 render_frames.py --merge    # merge counts, encode the mp4

`main(..., resume=True)` keeps existing frames and only paints the missing
ones. `merge(dest=..., n=...)` writes a chosen path and refuses a gap in 0..n-1.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import episode
import render_v2
from gv2 import H, W  # noqa: F401

ROOT = Path(__file__).resolve().parent
FFMPEG = episode.ffmpeg()
FPS = 30


def _out():
    return episode.out_dir()


def _seg():
    return episode.seg_dir()


def _load_counts(out: Path):
    counts, overlap = {}, {}
    for p in out.glob("counts_*.json"):
        try:
            a, b = [int(v) for v in p.stem.split("_")[1:3]]
            d = json.loads(p.read_text())
        except Exception:                                           # noqa: BLE001
            continue
        for i, c in enumerate(d.get("counts") or []):
            counts[a + i] = c
        for i, o in enumerate(d.get("overlap") or []):
            overlap[a + i] = o
    return counts, overlap


def main(a, b, resume=False):
    out, seg = _out(), _seg()
    seg.mkdir(exist_ok=True)
    if int(a) == 0 and not resume:
        for f in seg.glob("f_*.png"):
            f.unlink()
    cached_c, cached_o = _load_counts(out) if resume else ({}, {})
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    counts, overlap = [], []
    for i in range(int(a), int(b)):
        png = seg / f"f_{i:05d}.png"
        if resume and png.is_file() and png.stat().st_size >= 800 and i in cached_c:
            counts.append(cached_c[i])
            overlap.append(cached_o.get(i, 0.0))
            continue
        t = i / FPS
        fr, layers = render_v2.frame(story, tl, cam, t)
        counts.append(layers)
        worst = 0.0
        for x in range(len(render_v2.LAST_BOXES)):
            for y in range(x + 1, len(render_v2.LAST_BOXES)):
                worst = max(worst, render_v2._ov(render_v2.LAST_BOXES[x], render_v2.LAST_BOXES[y]))
        overlap.append(round(worst, 3))
        fr.save(png, compress_level=1)
        if i % 50 == 0:
            print("frame", i, flush=True)
    (out / f"counts_{a}_{b}.json").write_text(json.dumps({"counts": counts, "overlap": overlap}))


def _expected_n(seg: Path, n=None):
    if n is not None:
        return int(n)
    files = sorted(seg.glob("f_*.png"))
    if not files:
        raise SystemExit("merge: no frames in " + str(seg))
    idxs = []
    for p in files:
        try:
            idxs.append(int(p.stem.split("_")[1]))
        except (IndexError, ValueError):
            continue
    if not idxs:
        raise SystemExit("merge: no numbered frames")
    return max(idxs) + 1


def merge(dest=None, n=None, partial=False):
    out, seg = _out(), _seg()
    n = _expected_n(seg, n)
    missing = [i for i in range(n) if not (seg / f"f_{i:05d}.png").is_file()]
    if missing:
        raise SystemExit(f"merge: missing {len(missing)} frames (first {missing[:8]})")
    counts, overlap = [0] * n, [0.0] * n
    for p in sorted(out.glob("counts_*.json")):
        d = json.loads(p.read_text())
        a, b = [int(v) for v in p.stem.split("_")[1:3]]
        # clip to the requested length so a leftover tail does not matter
        src_c = d.get("counts") or []
        src_o = d.get("overlap") or []
        lo, hi = max(0, a), min(n, b)
        if lo >= hi:
            continue
        counts[lo:hi] = src_c[lo - a:hi - a]
        if src_o:
            overlap[lo:hi] = src_o[lo - a:hi - a]
    story, _tl = render_v2.load()
    meta = {"story_hash": render_v2.story_hash(story), "frames": n, "partial": bool(partial)}
    if partial:
        # A short trial must not become the canonical full-episode counts.
        (out / "layer_counts_partial.json").write_text(json.dumps(counts))
        (out / "text_overlap_partial.json").write_text(json.dumps(overlap))
        (out / "layer_counts_partial_meta.json").write_text(json.dumps(meta))
    else:
        (out / "layer_counts_15s.json").write_text(json.dumps(counts))
        (out / "layer_counts_meta.json").write_text(json.dumps(meta))
        (out / "text_overlap_15s.json").write_text(json.dumps(overlap))
    dur = n / FPS                     # was a fixed 15 s (name and -t) whatever --end said
    if dest is None:
        dest = episode.out_root() / f"{render_v2.episode.ep_dir().name}_v2_{dur:g}s_test.mp4"
    else:
        dest = Path(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
    mix = out / "mix_83s.wav"
    if not mix.is_file():
        raise SystemExit("merge: mix_83s.wav is missing — run `ggt.py mix` first")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", str(seg / "f_%05d.png"), "-i", str(mix),
                    "-map", "0:v:0", "-map", "1:a:0", "-t", f"{dur:.3f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-shortest", "-movflags", "+faststart", str(dest)], check=True)
    print("encoded", dest, n, "frames, layers min", min(counts), "max", max(counts))
    return dest


if __name__ == "__main__":
    if sys.argv[1] == "--merge":
        merge()
    else:
        resume = "--resume" in sys.argv
        args = [x for x in sys.argv[1:] if x != "--resume"]
        main(*args[0:2], resume=resume)
