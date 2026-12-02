#!/usr/bin/env python3
"""OCR every 0.5 s frame (1080x1920) of a reference mp4 with RapidOCR (same engine as measure_text_typography.py). Cache -> data/ocr/<id>.json"""
import json, subprocess, sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from common import *
import numpy as np
from rapidocr_onnxruntime import RapidOCR
W, H, FPS = 1080, 1920, 2.0

def frames(path):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = W * H * 3; i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield i / FPS, np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1
    p.wait()

vid = sys.argv[1]
(OUT / "data" / "ocr").mkdir(parents=True, exist_ok=True)
eng = RapidOCR(); res = []; t0 = time.time()
for t, f in frames(MP4 / f"{vid}.mp4"):
    r, _ = eng(f); r = r or []
    res.append({"t": t, "boxes": [{"quad": [[float(x), float(y)] for x, y in b[0]], "text": b[1], "score": float(b[2])} for b in r]})
json.dump({"id": vid, "fps": FPS, "size": [W, H], "frames": res}, open(OUT / "data" / "ocr" / f"{vid}.json", "w"))
print(vid, len(res), "frames", round(time.time() - t0), "s")
