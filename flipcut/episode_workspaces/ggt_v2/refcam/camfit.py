"""Global similarity (scale+translation) estimation between reference frames.

For each candidate scale s, A is warped about the frame centre and the residual
translation is recovered with phase correlation against B.  The (s, dx, dy) with
the strongest normalised correlation response wins; sub-pixel refinement uses a
parabola on the response surface.
"""
from __future__ import annotations
import glob, os
import cv2
import numpy as np

CAP = "/workspace/work/ggt_v2/ref_cap"
UP = 2  # upsample factor for sub-pixel accuracy


def _prep(path):
    im = cv2.imread(path, cv2.IMREAD_COLOR)
    if im is None:
        return None
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    s, v = hsv[..., 1].astype(int), hsv[..., 2].astype(int)
    ov = ((s > 135) | (v > 228) | (v < 35)).astype(np.uint8)
    ov = cv2.dilate(ov, np.ones((5, 5), np.uint8))
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    g = cv2.inpaint(g, ov * 255, 4, cv2.INPAINT_TELEA)
    g = cv2.resize(g, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    g = cv2.GaussianBlur(g, (0, 0), 1.2).astype(np.float32)
    # high-pass so coastlines carry the correlation
    g = g - cv2.GaussianBlur(g, (0, 0), 6.0)
    win = cv2.createHanningWindow(g.shape[::-1], cv2.CV_32F)
    return g, win, float(1 - (ov > 0).mean())


def _warp_scale(g, s, center):
    M = np.array([[s, 0, (1 - s) * center[0]], [0, s, (1 - s) * center[1]]], np.float32)
    return cv2.warpAffine(g, M, (g.shape[1], g.shape[0]), flags=cv2.INTER_LINEAR)


def fit(gA, winA, gB, winB, scales):
    c = (gA.shape[1] / 2.0, gA.shape[0] / 2.0)
    best = None
    for s in scales:
        As = _warp_scale(gA, s, c)
        (dx, dy), resp = cv2.phaseCorrelate(As, gB, (winA * winB).astype(np.float32))
        if best is None or resp > best[3]:
            best = (s, dx, dy, resp)
    return best


def refine(gA, winA, gB, winB, s0, ds=0.004, n=8):
    scales = np.linspace(s0 - 3 * ds, s0 + 3 * ds, n)
    return fit(gA, winA, gB, winB, scales)


def series(pairs=None, step_scales=None):
    files = sorted(glob.glob(CAP + "/t*.jpg"))
    ts = [float(os.path.basename(f)[1:-4]) for f in files]
    pre = [_prep(f) for f in files]
    out = []
    for i in range(len(files) - 1):
        dt = ts[i + 1] - ts[i]
        if dt <= 0:
            continue
        gA, wA, fA = pre[i]
        gB, wB, fB = pre[i + 1]
        span = min(0.12, 0.10 + 0.05 * dt)   # expected |log s| search half-width
        sc = 1.0 + np.linspace(-span, span, 25)
        s, dx, dy, resp = fit(gA, wA, gB, wB, sc)
        s, dx, dy, resp = refine(gA, wA, gB, wB, s)
        out.append(dict(t0=ts[i], t1=ts[i + 1], dt=dt, s=s, dx=dx / UP, dy=dy / UP,
                        resp=resp, valid=min(fA, fB)))
        print(f"{ts[i]:6.2f}->{ts[i+1]:6.2f} dt={dt:.2f} s={s:.4f} "
              f"t=({dx/UP:+.2f},{dy/UP:+.2f}) resp={resp:.3f} valid={min(fA,fB):.2f}", flush=True)
    return out


if __name__ == "__main__":
    series()
