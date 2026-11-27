"""Measure how smooth the *rendered* 0-15 s is: frame-to-frame motion, its
first difference (a jolt) and its second difference (an acceleration kick).

The camera curve can be smooth while the picture still stutters (a label that
teleports, a plate that flips, a cut). This reads the actual PNG frames the MP4
was encoded from, so the numbers are what the eye sees.

Three probes, all on a 96x170 grey thumbnail of every frame (the same reduction
the reference capture used, `refcam2/*.txt`):

  `mad`   mean |delta| 0-255 per frame            — how much is happening
  `jolt`  |mad[i] - mad[i-1]|                     — a jump in how much is happening
  `shift` global translation (phase correlation)  — how far the picture moved
  `jerk`  |shift[i] - shift[i-1]|                 — a jump in how fast it moves

    python3 frame_flow_check.py [--json out.json]
    python3 frame_flow_check.py --ranges 1:10,30:40,75:90   # per-frame table

The per-frame table is for checking a *specific* window after a fix (a frozen
frame reads MAD 0.00-0.03, a 1 px kick reads 3-4; both are single frames, so the
corpus percentiles above hide them). `dup` marks a frame whose PNG is
byte-identical to the previous one — a frame where nothing moved at all.
"""
from __future__ import annotations

import json
import sys

import numpy as np
from PIL import Image

import episode

SEG = episode.seg_dir()
FPS = 30
TW, TH = 240, 427


def thumb(p):
    return np.asarray(Image.open(p).convert("L").resize((TW, TH), Image.BILINEAR), dtype=np.float32)


def phase_shift(a, b):
    """Translation of b relative to a, in pixels of the *full* frame (1920 wide)."""
    fa = np.fft.rfft2(a - a.mean())
    fb = np.fft.rfft2(b - b.mean())
    r = fa * np.conj(fb)
    r /= np.maximum(np.abs(r), 1e-9)
    c = np.fft.irfft2(r)
    iy, ix = np.unravel_index(np.argmax(c), c.shape)

    def sub(a, b, d):                    # quadratic peak fit, -0.5..+0.5 px
        den = (a - 2 * b + d)
        return 0.0 if abs(den) < 1e-9 else 0.5 * (a - d) / den

    h, w = c.shape
    dx = ix + sub(c[iy, (ix - 1) % w], c[iy, ix], c[iy, (ix + 1) % w])
    dy = iy + sub(c[(iy - 1) % h, ix], c[iy, ix], c[(iy + 1) % h, ix])
    if dx > w / 2:
        dx -= w
    if dy > h / 2:
        dy -= h
    return dx * 1920.0 / TW, dy * 1920.0 / TH


def main():
    files = sorted(SEG.glob("f_*.png"))
    if not files:
        raise SystemExit("no rendered frames in " + str(SEG))
    thumbs = [thumb(p) for p in files]
    mad, shift = [], []
    for i in range(1, len(thumbs)):
        mad.append(float(np.abs(thumbs[i] - thumbs[i - 1]).mean()))
        sx, sy = phase_shift(thumbs[i - 1], thumbs[i])
        shift.append(float(np.hypot(sx, sy)))
    jolt = [abs(mad[i] - mad[i - 1]) for i in range(1, len(mad))]
    jerk = [abs(shift[i] - shift[i - 1]) for i in range(1, len(shift))]

    def top(v, n=6):
        idx = np.argsort(v)[-n:][::-1]
        return [(round((i + 2) / FPS, 2), round(float(v[i]), 2)) for i in idx]

    out = {
        "frames": len(files),
        "seconds": round(len(files) / FPS, 3),
        "mad": {"p50": round(float(np.median(mad)), 2), "p95": round(float(np.percentile(mad, 95)), 2),
                "max": round(float(max(mad)), 2), "max_at": round((int(np.argmax(mad)) + 2) / FPS, 2)},
        "jolt": {"p50": round(float(np.median(jolt)), 2), "p95": round(float(np.percentile(jolt, 95)), 2),
                 "max": round(float(max(jolt)), 2), "top": top(jolt)},
        "shift_px": {"p50": round(float(np.median(shift)), 2), "p95": round(float(np.percentile(shift, 95)), 2),
                     "max": round(float(max(shift)), 2), "max_at": round((int(np.argmax(shift)) + 2) / FPS, 2)},
        "jerk_px": {"p50": round(float(np.median(jerk)), 2), "p95": round(float(np.percentile(jerk, 95)), 2),
                    "max": round(float(max(jerk)), 2), "top": top(jerk)},
        "frozen_1px": int(sum(1 for s in shift if s < 1.0)),
    }
    print(json.dumps(out, indent=1))
    if "--json" in sys.argv:
        p = sys.argv[sys.argv.index("--json") + 1]
        open(p, "w").write(json.dumps(out, indent=1))
    if "--ranges" in sys.argv:
        spec = sys.argv[sys.argv.index("--ranges") + 1]
        import hashlib
        h = [hashlib.md5(p.read_bytes()).hexdigest() for p in files]
        mad_f = [None] + mad                      # mad_f[f] = |f - (f-1)|
        for part in spec.split(","):
            a, b = (int(v) for v in part.split(":"))
            b = min(b, len(files) - 1)
            print(f"\n--- frames {a}..{b} ---")
            print("  f     t    MAD   d(MAD)  shift  dup")
            for f in range(a, b + 1):
                m = mad_f[f]
                prev = mad_f[f - 1] if f > 1 else None
                d = "" if (m is None or prev is None) else f"{m - prev:+5.2f}"
                print(f"{f:4d} {f / FPS:6.3f} {m:6.2f}   {d:>6s} {shift[f - 1]:6.2f} "
                      f"{'DUP' if h[f] == h[f - 1] else ''}")
            vals = [mad_f[f] for f in range(a, b + 1)]
            print(f"  min {min(vals):.2f}  max {max(vals):.2f}  "
                  f"frozen(<0.2) {sum(1 for v in vals if v < 0.2)}/{len(vals)}")


if __name__ == "__main__":
    main()
