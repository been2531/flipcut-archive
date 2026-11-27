"""Render driver: full sequences, segments or single stills."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, "/workspace/work/geoglobe2")
from gg2.scene import FPS, DURATION, H, W, Scene  # noqa: E402

FF = subprocess.run(["python3", "-c", "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"],
                    capture_output=True, text=True).stdout.strip()


def open_writer(path: str, fps: int = FPS):
    cmd = [FF, "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
           "-r", str(fps), "-i", "-",
           "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-g", "60", "-movflags", "+faststart", path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=DURATION)
    ap.add_argument("--out", type=str, default="")
    ap.add_argument("--still", type=float, default=None)
    ap.add_argument("--stills", type=str, default="")
    ap.add_argument("--still-dir", type=str, default="out/stills")
    args = ap.parse_args()

    scene = Scene()

    if args.still is not None or args.stills:
        os.makedirs(args.still_dir, exist_ok=True)
        times = [args.still] if args.still is not None else [float(x) for x in args.stills.split(",")]
        for t in times:
            t0 = time.time()
            img = scene.render(t, int(round(t * FPS)))
            p = os.path.join(args.still_dir, f"t{t:05.2f}.png")
            cv2.imwrite(p, img)
            print(f"{t:6.2f}s -> {p}  ({time.time() - t0:.2f}s)")
        return

    f0 = int(round(args.start * FPS))
    f1 = int(round(args.end * FPS))
    out = args.out or "out/video.mp4"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    wr = open_writer(out)
    t_start = time.time()
    for i in range(f0, f1):
        t = i / FPS
        img = scene.render(t, i)
        wr.stdin.write(img.tobytes())
        if (i - f0) % 20 == 0:
            el = time.time() - t_start
            done = i - f0 + 1
            eta = el / done * (f1 - f0 - done)
            print(f"frame {i}/{f1}  {el:.0f}s elapsed  eta {eta:.0f}s", flush=True)
    wr.stdin.close()
    wr.wait()
    print(f"wrote {out} frames {f0}..{f1} in {time.time() - t_start:.0f}s")


if __name__ == "__main__":
    main()
