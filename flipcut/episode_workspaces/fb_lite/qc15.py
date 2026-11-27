"""Quantitative gate for the 15 s test.

1. text overlap, every frame, every pair of painted boxes
2. caption band: one y for the whole episode
3. camera lock: a plate patch inside a cut must be pixel-identical frame to frame
   (the camera is the one thing this test claims, so it is measured, not assumed)
4. the delivered file: duration, size, fps, streams
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, "/workspace/work/fb_lite")
import render15 as R

qc = []
for p in sorted(R.SEG.glob("qc_*.json")):
    qc += json.loads(p.read_text())
qc.sort(key=lambda r: r["f"])
print("frames", len(qc))
worst = max(qc, key=lambda r: r["worst"])
print("worst text overlap  %.4f  frame %d (%.2fs)  %s  n_text=%d"
      % (worst["worst"], worst["f"], worst["f"] / 30, worst["pair"], worst["n_text"]))
over = [r for r in qc if r["worst"] > 0.02]
print("frames over 2%% overlap:", len(over))

cys = {}
for r in qc:
    if r["cap_y"]:
        cys.setdefault(r["cut"], set()).add(r["cap_y"])
for k in sorted(cys):
    v = sorted(cys[k])
    print("cut %d caption y: %.1f .. %.1f  (n distinct %d)" % (k, v[0], v[-1], len(v)))
all_y = sorted({y for s in cys.values() for y in s})
print("caption y across episode: %s" % (all_y if len(all_y) < 4 else (all_y[0], all_y[-1])))

# ---- camera lock
bd = R.Board()
PATCH = (60, 120, 140, 200)     # x, y, w, h — upper-left sea, no ink at any cut
print("\ncamera lock (max |frame - frame| in a 140x80 plate patch, per cut):")
for c in bd.cuts:
    ims = []
    for k in (0.25, 0.5, 0.8):
        t = c["t0"] + (c["dur"] * k)
        fr, _b = bd.frame(t)
        ims.append(np.asarray(fr.crop((PATCH[0], PATCH[1], PATCH[0] + PATCH[2],
                                       PATCH[1] + PATCH[3])).convert("L"), dtype=np.int16))
    d = max(int(np.abs(ims[0] - ims[1]).max()), int(np.abs(ims[1] - ims[2]).max()))
    print("  cut %d  max delta %d" % (c["i"] + 1, d))

# ---- delivered file
FF = "/workspace/flipcut-archive/ggt_template/v2core/bin/ffmpeg"
dst = Path("/workspace/downloads/flipcut_lite_15s_test.mp4")
r = subprocess.run([FF, "-hide_banner", "-i", str(dst)], capture_output=True, text=True)
print("\n".join(l.strip() for l in r.stderr.splitlines()
                if "Duration" in l or "Stream" in l))
print("size %.2f MB" % (dst.stat().st_size / 1e6))
nt = [r0["n_text"] for r0 in qc]
print("text boxes per frame: min %d max %d ; frames with 0 text: %d"
      % (min(nt), max(nt), sum(1 for v in nt if v == 0)))
