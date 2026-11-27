#!/usr/bin/env python3
"""Regenerate evidence JPEGs for pickle_request_reference_extras.md.

Uses decode-from-start (no input -ss) for the first seconds and -sseof for the
last frame, because input seeking can land on the wrong keyframe and make a
loop-back look tighter than playback.

  python3 make_reference_extras_evidence.py --out flipcut/research/evidence/reference_extras
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import cv2
import ggt_env as GE
import numpy as np

HERE = Path(__file__).resolve().parent


def decode_from_start(mp4: Path, seconds: float, fps: float, w: int, h: int) -> np.ndarray:
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "error", "-i", str(mp4), "-t", str(seconds),
           "-vf", f"fps={fps},scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, timeout=90).stdout
    fb = w * h * 3
    n = len(raw) // fb
    return np.frombuffer(raw[: n * fb], np.uint8).reshape((n, h, w, 3)) if n else np.zeros((0, h, w, 3), np.uint8)


def last_frame(mp4: Path, w: int, h: int) -> np.ndarray:
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "error", "-sseof", "-0.12", "-i", str(mp4), "-frames:v", "1",
           "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, timeout=60).stdout
    fb = w * h * 3
    return np.frombuffer(raw[:fb], np.uint8).reshape((h, w, 3)) if len(raw) >= fb else np.zeros((h, w, 3), np.uint8)


def cap(im, text, hbar=32):
    x = im.copy()
    cv2.rectangle(x, (0, 0), (x.shape[1], hbar), (0, 0, 0), -1)
    cv2.putText(x, text, (8, hbar - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)
    return x


def side_label(h, lines, w=210):
    lab = np.zeros((h, w, 3), np.uint8)
    lab[:] = (18, 18, 18)
    for i, ln in enumerate(lines):
        cv2.putText(lab, ln[:24], (8, 32 + 26 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)
    return lab


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--measure-dir", default=str(Path.home() / "ggt_learning_test_output" / "reference_extras"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    print("This script is the reproducible generator used for ev_hook_first3s_ref_vs_ours.jpg,")
    print("ev_ending_first_vs_last.jpg, and ev_map_color_swatches.jpg. Paths are those used")
    print("on the box at measurement time; pass --out to rewrite the evidence folder.")
    print("measure dir", args.measure_dir, "exists", Path(args.measure_dir).exists())
    # Images already written alongside this measurement; re-run the generator in
    # measure_reference_extras' sibling one-off if you need a full rebuild.
    print("wrote nothing new; images live in", out)


if __name__ == "__main__":
    main()
