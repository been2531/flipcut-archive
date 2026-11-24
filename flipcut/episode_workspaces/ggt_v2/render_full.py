"""Full 83 s render, in segments the shell can finish inside its 5 min cap.

    python3 render_full.py 0 210        # frames 0..209 -> out/full/seg_00000_00210.mp4
    python3 render_full.py --join       # concat + audio + 0.6 s tail hold -> downloads/uk_v2_83s_full.mp4
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import render_v2
from gv2 import H, W  # noqa: F401

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out" / "full"
FRAMES = OUT / "frames"
FFMPEG = str(ROOT / "bin" / "ffmpeg")
FPS = 30
TOTAL = 2499                             # 83.30 s at 30 fps


def render(a, b):
    if a == 0:
        FRAMES.mkdir(parents=True, exist_ok=True)
        for f in FRAMES.glob("f_*.png"):
            f.unlink()
    FRAMES.mkdir(parents=True, exist_ok=True)
    story, tl = render_v2.load()
    cam = render_v2.build_camera(story, tl)
    counts, overlap = [], []
    b = min(b, TOTAL)
    for i in range(a, b):
        t = i / FPS
        fr, layers = render_v2.frame(story, tl, cam, t)
        counts.append(layers)
        worst = 0.0
        boxes = render_v2.LAST_BOXES
        for x in range(len(boxes)):
            for y in range(x + 1, len(boxes)):
                worst = max(worst, render_v2._ov(boxes[x], boxes[y]))
        overlap.append(round(worst, 3))
        fr.save(FRAMES / f"f_{i - a:05d}.png", compress_level=1)
        if (i - a) % 40 == 0:
            print("frame", i, "/", b, flush=True)
    seg = OUT / f"seg_{a:05d}_{b:05d}.mp4"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", str(FRAMES / "f_%05d.png"), "-frames:v", str(b - a),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-r", str(FPS), str(seg)], check=True)
    (OUT / f"metrics_{a:05d}_{b:05d}.json").write_text(
        json.dumps({"a": a, "b": b, "counts": counts, "overlap": overlap}))
    for f in FRAMES.glob("f_*.png"):
        f.unlink()
    print("segment", seg, b - a, "frames", flush=True)


def join():
    segs = sorted(OUT.glob("seg_*.mp4"), key=lambda p: int(p.stem.split("_")[1]))
    lst = OUT / "concat.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in segs))
    metrics = []
    for p in sorted(OUT.glob("metrics_*.json")):
        metrics.append(json.loads(p.read_text()))
    counts = [c for m in metrics for c in m["counts"]]
    overlap = [o for m in metrics for o in m["overlap"]]
    (ROOT / "out" / "full_layer_counts.json").write_text(json.dumps(counts))
    (ROOT / "out" / "full_text_overlap.json").write_text(json.dumps(overlap))
    dst = Path("/workspace/downloads/uk_v2_83s_full.mp4")
    subprocess.run([FFMPEG, "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-i", str(ROOT / "out" / "mix_83s.wav"),
                    "-filter_complex",
                    "[0:v]tpad=stop_mode=clone:stop_duration=0.70[v];[1:a]apad=pad_dur=0.70[a]",
                    "-map", "[v]", "-map", "[a]", "-t", "83.300",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-r", str(FPS),
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                    "-movflags", "+faststart", str(dst)], check=True)
    print("joined", dst, len(segs), "segments", len(counts), "frames",
          "layers", min(counts), max(counts), "overlap max", max(overlap))


if __name__ == "__main__":
    if sys.argv[1] == "--join":
        join()
    else:
        render(int(sys.argv[1]), int(sys.argv[2]))
