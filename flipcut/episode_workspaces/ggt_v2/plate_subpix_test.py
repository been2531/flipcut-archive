"""Geometry tests for the subpixel plate sampler (`plate._carrier` + `resize(box=)`).

Three things have to be true for the crop to be a *resampling* of the camera
rect and not a rounded approximation of it:

1. **Where the output looks.** An image whose pixel value *is* the source
   coordinate ('F' mode: value = x) must come out as the same coordinate ramp:
   output pixel centre j reads source `x0 + (j + 0.5) * (x1 - x0) / 1080`.
   Floor/ceil of the rect (the old bug) shows up as an offset of up to 1 px, and
   BICUBIC / LANCZOS reproduce a linear ramp exactly, so the filter does not
   blur the measurement. A 'F' image is used so nothing saturates at 255.
2. **The pad path.** When the rect runs off the plate the fill is pasted at an
   integer offset; the fractional rect has to be expressed in *carrier* pixels,
   so the valid interior stays at exactly the same coordinates as the inside
   case. Checked on rects that straddle the right, bottom and left+top edges.
3. **Sub-pixel continuity.** 0.05 plate px steps must each move the picture
   (a bit-identical pair is the frozen-frame symptom), and the response must be
   proportional to the step — not quantised to 0 / 1 px.

    python3 plate_subpix_test.py
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

import plate

W, H = 1080, 1920


def ramp(w, h):
    """'F' image whose value is the source x coordinate (pixel centre x+0.5)."""
    xs = (np.arange(w, dtype=np.float32) + 0.5)[None, :]
    return Image.fromarray(np.repeat(xs, h, 0), "F")


def sine(w, h, per=8.0):
    xs = np.arange(w, dtype=np.float32)
    ys = np.arange(h, dtype=np.float32)
    a = 128 + 127 * np.sin(2 * np.pi * xs / per)[None, :]
    a = a + 0 * ys[:, None]
    return Image.fromarray(a.astype(np.float32), "F")


def valid_span(n, rect_lo, rect_hi, src_lo, src_hi, edge=4.0):
    """Output pixel index range whose *centre* samples inside the real plate.

    `edge` is in plate pixels and must cover the resample support (LANCZOS 3 px)
    so the check never reads the filter's ring at the pad boundary.
    """
    s = (rect_hi - rect_lo) / n
    j0 = (src_lo + edge - rect_lo) / s - 0.5
    j1 = (src_hi - edge - rect_lo) / s - 0.5
    return max(0, int(math.ceil(j0))), min(n, int(math.floor(j1)) + 1)


def measure(im, x0, y0, x1, y1, resample):
    piece, fbox = plate._carrier(im, x0, y0, x1, y1, 0.0)
    if piece.width > 1080 * 3:               # mirrors crop(): the pre-reduce path
        piece, fbox = plate._shrink(piece, fbox)
    out = np.asarray(piece.resize((W, H), resample, box=fbox)).astype(np.float32)
    j0, j1 = valid_span(W, x0, x1, max(0.0, x0), min(x1, float(im.width)))
    # x is the only axis painted; every row is the same ramp
    got = out[H // 2, j0:j1]
    j = np.arange(j0, j1) + 0.5
    want = x0 + j * (x1 - x0) / W
    return float(np.abs(got - want).max()), (j0, j1)


def main():
    im = ramp(1600, 2200)
    cases = [
        ("inside, integer-rect", (100.0, 120.0, 600.0, 900.0)),
        ("inside, .31/.74 frac", (100.31, 120.74, 600.27, 900.06)),
        ("inside, .97/.02 frac", (100.97, 120.02, 600.49, 900.98)),
        ("straddle right edge", (1400.4, 120.7, 1700.2, 900.3)),
        ("straddle bottom edge", (100.6, 1900.2, 600.9, 2099.5)),
        ("straddle left+top", (0.3, 0.8, 300.2, 500.5)),
        ("partly off left+top", (-60.3, -40.8, 300.2, 500.5)),
    ]
    print("geometry: output pixel j must read source x0 + (j+.5)*span/W")
    worst = 0.0
    for name, r in cases:
        for tag, res in (("BICUBIC", Image.BICUBIC), ("LANCZOS", Image.LANCZOS)):
            ex, rng = measure(im, *r, res)
            worst = max(worst, ex)
            print(f"  {name:22s} {tag:8s} max |err| {ex:6.3f} px  ({rng[1] - rng[0]} px checked)")
    print("\nreduce path (carrier > 3240 px: crop() box-filters first, then resamples)")
    big = ramp(3700, 900)
    for name, r in (("big, .4/.7 frac", (20.4, 20.7, 3660.2, 700.3)),
                    ("big, .9/.1 frac", (20.9, 20.1, 3660.7, 700.9))):
        for tag, res in (("BICUBIC", Image.BICUBIC), ("LANCZOS", Image.LANCZOS)):
            ex, rng = measure(big, *r, res)
            worst = max(worst, ex)
            print(f"  {name:22s} {tag:8s} max |err| {ex:6.3f} px  ({rng[1] - rng[0]} px checked)")
    # plate px: the pre-reduce path adds up to 0.135 at a 3.4x downscale (0.045
    # output px); the plain path stays under 0.02. The old integer crop was off by
    # up to 1.0 plate px = up to 2.5 output px on the opening frame.
    ok1 = worst < 0.15

    print("\nsubpixel continuity (upscale, span 436 plate px, 8 px-period sine)")
    tex = sine(1600, 2200)
    x0, y0 = 200.0, 300.0
    span = 436.0

    def frame(dx):
        piece, fbox = plate._carrier(tex, x0 + dx, y0, x0 + dx + span, y0 + span * H / W, 0.0)
        return np.asarray(piece.resize((W, H), Image.LANCZOS, box=fbox), dtype=np.float32)[400:-400, 40:-40]

    base = frame(0.0)
    mads = {}
    for step in (0.05, 0.1, 0.2, 0.4):
        mads[step] = float(np.abs(frame(step) - base).mean())
    print("  " + "  ".join(f"{s:+.2f}px -> MAD {v:.3f}" for s, v in mads.items()))
    r1 = mads[0.1] / max(1e-9, mads[0.05])
    r2 = mads[0.2] / max(1e-9, mads[0.1])
    print(f"  ratios {r1:.2f}x, {r2:.2f}x (linear = 2.00x)")
    ok2 = all(v > 1e-4 for v in mads.values()) and 1.5 <= r1 <= 2.5 and 1.5 <= r2 <= 2.5

    print("\nold path for comparison (integer crop, no box=)")
    def old_frame(dx):
        x1 = x0 + dx + span
        y1 = y0 + span * H / W
        box = (int(math.floor(x0 + dx)), int(math.floor(y0)), int(math.ceil(x1)), int(math.ceil(y1)))
        return np.asarray(tex.crop(box).resize((W, H), Image.LANCZOS),
                          dtype=np.float32)[400:-400, 40:-40]
    ob, om = old_frame(0.0), []
    for step in (0.05, 0.1, 0.2, 0.4):
        om.append(float(np.abs(old_frame(step) - ob).mean()))
    print("  " + "  ".join(f"{s:+.2f}px -> MAD {v:.3f}" for s, v in zip((0.05, 0.1, 0.2, 0.4), om)))
    print(f"  old path dead pairs (MAD < 1e-6): {sum(1 for v in om if v < 1e-6)}/4")

    print("\nRESULT", "PASS" if (ok1 and ok2) else "FAIL",
          f"(geometry {worst:.3f} plate px, continuity {ok2})")


if __name__ == "__main__":
    main()
