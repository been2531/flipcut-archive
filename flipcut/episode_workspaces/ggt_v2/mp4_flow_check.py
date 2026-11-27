"""MAD read back from the *encoded* MP4 (not the PNG frames it was made from).

`frame_flow_check.py` measures `out/seg_v2/f_*.png`. What the user watches is the
H.264 file, where a near-static frame can be coded as a skip block and a
sub-pixel move can be chewed up by the 4:2:0 chroma grid. This decodes every
frame with PyAV and runs the same 240x427 grey-thumbnail MAD, so the numbers are
the delivered file's.

    python3 mp4_flow_check.py /workspace/downloads/darien_v2_15s_test.mp4 \
        --ranges 1:10,30:40,75:90
"""
from __future__ import annotations

import hashlib
import json
import sys

import av
import numpy as np
from PIL import Image

TW, TH = 240, 427
FPS = 30


def decode(path):
    with av.open(path) as c:
        vs = [s for s in c.streams if s.type == "video"][0]
        w, h = vs.codec_context.width, vs.codec_context.height
        thumbs, hashes, n = [], [], 0
        for frame in c.decode(vs):
            im = frame.to_image().convert("L").resize((TW, TH), Image.BILINEAR)
            thumbs.append(np.asarray(im, dtype=np.float32))
            hashes.append(hashlib.md5(np.asarray(im, dtype=np.uint8).tobytes()).hexdigest())
            n += 1
        return thumbs, hashes, (w, h)


def main():
    path = sys.argv[1]
    thumbs, hashes, size = decode(path)
    mad = [float(np.abs(thumbs[i] - thumbs[i - 1]).mean()) for i in range(1, len(thumbs))]
    dup = [hashes[i] == hashes[i - 1] for i in range(1, len(hashes))]
    jolt = [abs(mad[i] - mad[i - 1]) for i in range(1, len(mad))]
    out = {
        "file": path,
        "frames": len(thumbs),
        "seconds": round(len(thumbs) / FPS, 3),
        "size": size,
        "mad": {"p50": round(float(np.median(mad)), 2), "p95": round(float(np.percentile(mad, 95)), 2),
                "max": round(float(max(mad)), 2), "max_at": round((int(np.argmax(mad)) + 2) / FPS, 2),
                "min": round(float(min(mad)), 2),
                "frozen_lt_0.2": int(sum(1 for v in mad if v < 0.2))},
        "jolt": {"p50": round(float(np.median(jolt)), 2), "p95": round(float(np.percentile(jolt, 95)), 2),
                 "max": round(float(max(jolt)), 2)},
        "identical_frames": int(sum(dup)),
    }
    print(json.dumps(out, indent=1))
    if "--ranges" in sys.argv:
        spec = sys.argv[sys.argv.index("--ranges") + 1]
        mad_f = [None] + mad
        for part in spec.split(","):
            a, b = (int(v) for v in part.split(":"))
            b = min(b, len(thumbs) - 1)
            print(f"\n--- decoded frames {a}..{b} ---")
            print("   f     t    MAD   d(MAD)  dup")
            for f in range(a, b + 1):
                prev = mad_f[f - 1] if f > 1 else None
                d = "" if (mad_f[f] is None or prev is None) else f"{mad_f[f] - prev:+5.2f}"
                print(f"{f:4d} {f / FPS:6.3f} {mad_f[f]:6.2f}   {d:>6s}  "
                      f"{'DUP' if dup[f - 1] else ''}")
            vals = [mad_f[f] for f in range(a, b + 1)]
            print(f"  min {min(vals):.2f}  max {max(vals):.2f}  "
                  f"frozen(<0.2) {sum(1 for v in vals if v < 0.2)}/{len(vals)}")


if __name__ == "__main__":
    main()
