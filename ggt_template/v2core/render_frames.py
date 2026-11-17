"""Render the 15 s test's frames in chunks (the shell caps one call at 5 min).

    python3 render_frames.py 0 150      # frames 0..149 -> out/seg_v2 + counts_0_150.json
Then:
    python3 render_frames.py --merge    # merge counts, encode the mp4
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import episode
import render_v2
from gv2 import H, W

ROOT = Path(__file__).resolve().parent
OUT = episode.out_dir()
SEG = episode.seg_dir()
FFMPEG = episode.ffmpeg()
FPS = 30


def main(a, b):
    SEG.mkdir(exist_ok=True)
    if int(a) == 0:
        for f in SEG.glob("f_*.png"):
            f.unlink()
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    counts, overlap = [], []
    for i in range(int(a), int(b)):
        t = i / FPS
        fr, layers = render_v2.frame(story, tl, cam, t)
        counts.append(layers)
        worst = 0.0
        for x in range(len(render_v2.LAST_BOXES)):
            for y in range(x + 1, len(render_v2.LAST_BOXES)):
                worst = max(worst, render_v2._ov(render_v2.LAST_BOXES[x], render_v2.LAST_BOXES[y]))
        overlap.append(round(worst, 3))
        fr.save(SEG / f"f_{i:05d}.png", compress_level=1)
        if i % 50 == 0:
            print("frame", i, flush=True)
    (OUT / f"counts_{a}_{b}.json").write_text(json.dumps({"counts": counts, "overlap": overlap}))


def merge():
    n = len(sorted(SEG.glob("f_*.png")))
    counts, overlap = [0] * n, [0.0] * n
    for p in sorted(OUT.glob("counts_*.json")):
        d = json.loads(p.read_text())
        a, b = [int(v) for v in p.stem.split("_")[1:3]]
        counts[a:b] = d["counts"]
        overlap[a:b] = d["overlap"]
    (OUT / "layer_counts_15s.json").write_text(json.dumps(counts))
    story, _tl = render_v2.load()
    (OUT / "layer_counts_meta.json").write_text(json.dumps(
        {"story_hash": render_v2.story_hash(story), "frames": n}))
    (OUT / "text_overlap_15s.json").write_text(json.dumps(overlap))
    dur = n / FPS                     # was a fixed 15 s (name and -t) whatever --end said
    out = episode.out_root() / f"{render_v2.episode.ep_dir().name}_v2_{dur:g}s_test.mp4"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", str(SEG / "f_%05d.png"), "-i", str(OUT / "mix_83s.wav"),
                    "-map", "0:v:0", "-map", "1:a:0", "-t", f"{dur:.3f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-shortest", "-movflags", "+faststart", str(out)], check=True)
    print("encoded", out, n, "frames, layers min", min(counts), "max", max(counts))


if __name__ == "__main__":
    if sys.argv[1] == "--merge":
        merge()
    else:
        main(*sys.argv[1:3])
