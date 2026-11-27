"""incheon/render.py
Streams frames straight into ffmpeg (rawvideo over stdin) - no PNG sequence -
then muxes the mix and writes preview stills.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image

import audio
import scene
from frame import H, W

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
FPS = 30
FF = audio.ffmpeg()


def encoder(out_path: str, wav: str | None):
    cmd = [FF, "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if wav:
        cmd += ["-i", wav]
    cmd += ["-c:v", "libx264", "-profile:v", "main", "-level", "4.1", "-preset", "veryfast",
            "-threads", "1", "-crf", "19", "-pix_fmt", "yuv420p", "-g", "60"]
    if wav:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-shortest"]
    cmd += ["-movflags", "+faststart", out_path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)


def run(out_path: str, wav: str, t_start=0.0, t_end=None, stills=()):
    total = scene.TOTAL
    t_end = t_end or total
    n0, n1 = int(round(t_start * FPS)), int(round(t_end * FPS))
    proc = encoder(out_path, wav)
    t0 = time.time()
    frame_bytes = W * H * 3
    saved = set()
    for i in range(n0, n1):
        t = i / FPS
        f, props, texts, name = scene.render(t)
        proc.stdin.write(np.ascontiguousarray(f).tobytes())
        for s in stills:
            if s not in saved and t >= s:
                Image.fromarray(f).save(os.path.join(OUT, f"still_{s:05.2f}.png"))
                saved.add(s)
        if i % 90 == 0:
            el = time.time() - t0
            done = i - n0 + 1
            rate = done / max(1e-6, el)
            print(f"  {t:5.2f}s {name:14s} {rate:4.1f} fps  eta {(n1-i)/max(rate,0.1)/60:4.1f} min",
                  flush=True)
    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", "ignore")
    code = proc.wait()
    if code != 0:
        print(err[-3000:], file=sys.stderr)
        raise SystemExit(f"ffmpeg failed ({code})")
    print(f"[render] wrote {out_path} in {(time.time()-t0)/60:.1f} min")


def segment_render(out_dir: str, wav: str, parts):
    """Renders the film in short segments so peak memory stays small."""
    os.makedirs(out_dir, exist_ok=True)
    segs = []
    for k, (a, b) in enumerate(parts):
        p = os.path.join(out_dir, f"seg{k}.mp4")
        print(f"[seg {k}] {a:.2f}-{b:.2f}s -> {p}", flush=True)
        run(p, None, a, b)
        segs.append(p)
    lst = os.path.join(out_dir, "list.txt")
    with open(lst, "w") as f:
        for p in segs:
            f.write(f"file '{os.path.abspath(p)}'\n")
    return segs, lst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(OUT, "incheon_landing.mp4"))
    ap.add_argument("--wav", default=os.path.join(OUT, "mix.wav"))
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--segment", action="store_true")
    ap.add_argument("--parts", default="0,20,40,58")
    a = ap.parse_args()
    if a.segment:
        parts = [tuple(float(x) for x in p.split("-")) for p in a.parts.split(",")] if "-" in a.parts \
            else [(float(a.parts.split(",")[i]), float(a.parts.split(",")[i + 1]))
                  for i in range(len(a.parts.split(",")) - 1)]
        segs, lst = segment_render(os.path.join(OUT, "seg"), a.wav, parts)
        out = a.out
        subprocess.run([FF, "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", a.wav,
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
                        "-shortest", "-movflags", "+faststart", out], check=True)
        print(f"[render] concat -> {out}")
        return
    run(a.out, a.wav, a.start, a.end, stills=(2.4, 10.2, 28.6, 41.8, 51.4, 56.2))


if __name__ == "__main__":
    main()
