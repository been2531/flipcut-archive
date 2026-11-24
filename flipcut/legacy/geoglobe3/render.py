"""Render driver: segments, stills, concat + audio mux."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, "/workspace/work/geoglobe3")
from gg3.scene import FPS, H, W, Scene  # noqa: E402

ROOT = "/workspace/work/geoglobe3"
FF = subprocess.run(["python3", "-c", "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"],
                    capture_output=True, text=True).stdout.strip()


def open_writer(path: str):
    cmd = [FF, "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-",
           "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-g", "60", "-movflags", "+faststart", path]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--out", type=str, default="")
    ap.add_argument("--stills", type=str, default="")
    ap.add_argument("--still-dir", type=str, default="out/stills")
    args = ap.parse_args()

    scene = Scene()
    end = args.end if args.end is not None else scene.duration

    if args.stills:
        os.makedirs(args.still_dir, exist_ok=True)
        for s in args.stills.split(","):
            t = float(s)
            t0 = time.time()
            img = scene.render(t, int(round(t * FPS)))
            p = os.path.join(args.still_dir, f"t{t:05.2f}.png")
            cv2.imwrite(p, img)
            print(f"{t:6.2f}s -> {p} ({time.time() - t0:.2f}s)", flush=True)
        return

    f0, f1 = int(round(args.start * FPS)), int(round(end * FPS))
    out = args.out or f"{ROOT}/out/seg/seg_{f0:04d}.mp4"
    os.makedirs(os.path.dirname(out), exist_ok=True)
    wr = open_writer(out)
    t_start = time.time()
    for i in range(f0, f1):
        wr.stdin.write(scene.render(i / FPS, i).tobytes())
        if (i - f0) % 60 == 0:
            el = time.time() - t_start
            done = i - f0 + 1
            print(f"frame {i}/{f1}  {el:.0f}s  eta {el / done * (f1 - f0 - done):.0f}s", flush=True)
    wr.stdin.close()
    wr.wait()
    print(f"wrote {out} frames {f0}..{f1} in {time.time() - t_start:.0f}s", flush=True)


if __name__ == "__main__":
    main()
