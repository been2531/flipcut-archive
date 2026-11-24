#!/usr/bin/env python3
"""Quantitative style metrics on captured reference frames.
For each channel's live_frame.png: palette size, neutral share, background share,
mean saturation, edge density (detail), gradient smoothness.
"""
import json, glob, os
import numpy as np
from PIL import Image

OUT = '/workspace/downloads/ref_styles'


def metrics(p):
    im = Image.open(p).convert('RGB')
    im.thumbnail((360, 640))
    a = np.asarray(im).astype(np.float32)
    h, w, _ = a.shape
    # saturation (HSV)
    mx = a.max(2); mn = a.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    # neutral share: low chroma pixels
    neutral = float((sat < 0.12).mean())
    # color count at 5-bit quantization covering 90% of pixels
    q = (a // 32).astype(np.int32)
    key = q[:, :, 0] * 64 + q[:, :, 1] * 8 + q[:, :, 2]
    vals, counts = np.unique(key, return_counts=True)
    order = np.argsort(-counts)
    cum = np.cumsum(counts[order]) / key.size
    n90 = int(np.searchsorted(cum, 0.90) + 1)
    # background share = most common quantized color
    bg_share = float(counts[order][0] / key.size)
    # edge density via sobel on luma
    luma = (0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2])
    gx = np.abs(np.diff(luma, axis=1))[:-1, :]
    gy = np.abs(np.diff(luma, axis=0))[:, :-1]
    g = np.sqrt(gx ** 2 + gy ** 2)
    edge = float((g > 18).mean())
    # gradient smoothness: share of pixels with small-but-nonzero gradient (soft ramps)
    soft = float(((g > 1) & (g < 6)).mean())
    # top palette hex
    top = []
    for i in order[:6]:
        idx = vals[i]
        r, gg, b = (idx // 64) * 32 + 16, ((idx // 8) % 8) * 32 + 16, (idx % 8) * 32 + 16
        top.append((f'#{r:02x}{gg:02x}{b:02x}', round(float(counts[i] / key.size), 3)))
    return dict(size=[w, h], n90=n90, neutral=round(neutral, 3), bg=round(bg_share, 3),
                sat=round(float(sat.mean()), 3), sat_hi=round(float((sat > 0.55).mean()), 3),
                edge=round(edge, 4), soft=round(soft, 4), top=top)


rows = {}
for f in sorted(glob.glob(f'{OUT}/*/live_frame.png')):
    ch = f.split('/')[-2]
    rows[ch] = metrics(f)

json.dump(rows, open('/workspace/work/format_research/style_metrics.json', 'w'), indent=1)
hdr = f"{'channel':26}{'n90':>5}{'neutral':>9}{'bg':>7}{'sat':>7}{'satHi':>7}{'edge':>8}{'soft':>7}"
print(hdr)
for ch, m in sorted(rows.items(), key=lambda kv: kv[1]['n90']):
    print(f"{ch[:26]:26}{m['n90']:>5}{m['neutral']:>9.2f}{m['bg']:>7.2f}{m['sat']:>7.2f}{m['sat_hi']:>7.2f}{m['edge']:>8.3f}{m['soft']:>7.3f}")
