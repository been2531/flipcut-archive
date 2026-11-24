"""3-parameter (uniform scale + translation) fit of consecutive reference frames.

Overlay pixels (fills / labels / captions / badges) are excluded with colour rules
and the cost is a masked, normalised SSD on gradient magnitude, so flat overlay
plates carry no weight.  No rotation term: the reference camera never rolls.
"""
from __future__ import annotations
import glob, json, os, sys
import cv2
import numpy as np
from scipy.optimize import minimize


def overlay_mask(bgr):
    """255 where the pixel belongs to a flat design overlay, not the map."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].astype(int) * 2  # 0..358 deg
    s = hsv[..., 1].astype(int)
    v = hsv[..., 2].astype(int)
    white = (v > 195) & (s < 70)                      # labels, captions, flag white
    red = ((h < 12) | (h > 348)) & (s > 110)
    orange = (h >= 12) & (h < 30) & (s > 150) & (v > 110)
    green = (h >= 45) & (h < 75) & (s > 120)
    blue = (h >= 200) & (h < 250) & (s > 110)
    pink = (h >= 320) & (h < 348) & (s > 60) & (v > 170)
    m = (white | red | orange | green | blue | pink).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    return m


def prep(path, work_h=640):
    bgr = cv2.imread(path, cv2.IMREAD_COLOR)
    h, w = bgr.shape[:2]
    sc = work_h / h
    bgr = cv2.resize(bgr, (int(round(w * sc)), work_h), interpolation=cv2.INTER_AREA)
    m = overlay_mask(bgr)
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 1.0)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)
    mag = mag / (mag.std() + 1e-6)
    wgt = (m == 0).astype(np.float32)
    wgt = cv2.erode(wgt, np.ones((9, 9), np.float32))
    return dict(mag=mag, wgt=wgt, mask=m)


def make_cost(A, B):
    H, W = A["mag"].shape
    cx, cy = W / 2.0, H / 2.0
    gB, wB_raw = B["mag"], B["wgt"]

    def cost(p):
        s, tx, ty = p
        if not (0.5 < s < 1.8):
            return 1.0
        M = np.array([[s, 0, (1 - s) * cx + tx], [0, s, (1 - s) * cy + ty]], np.float32)
        gA = cv2.warpAffine(A["mag"], M, (W, H), flags=cv2.INTER_LINEAR,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        wA = cv2.warpAffine(A["wgt"], M, (W, H), flags=cv2.INTER_NEAREST,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        w = wA * wB_raw
        sw = w.sum()
        if sw < 0.05 * W * H:
            return 1.0
        mA = (gA * w).sum() / sw
        mB = (gB * w).sum() / sw
        da = gA - mA
        db = gB - mB
        va = (da * da * w).sum()
        vb = (db * db * w).sum()
        if va < 1e-6 or vb < 1e-6:
            return 1.0
        return float(1.0 - (da * db * w).sum() / np.sqrt(va * vb))

    return cost


def fit_pair(pa, pb, s_guess=1.0, t_guess=(0.0, 0.0), verbose=False):
    A, B = prep(pa), prep(pb)
    H, W = A["mag"].shape
    cost = make_cost(A, B)
    best = None
    starts = [(s_guess, t_guess[0] + dx, t_guess[1] + dy)
              for dx in (-6, 0, 6) for dy in (-6, 0, 6)]
    starts = [(s_guess * 1.01, t_guess[0], t_guess[1]),
              (s_guess * 0.99, t_guess[0], t_guess[1])] + starts
    for p0 in starts:
        r = minimize(cost, np.array(p0, float), method="Powell",
                     options=dict(xtol=1e-4, ftol=1e-7, maxiter=4000))
        if best is None or r.fun < best.fun:
            best = r
    s, tx, ty = best.x
    if verbose:
        print("  cost", best.fun, "s", s, "t", tx, ty)
    return dict(s=float(s), tx=float(tx), ty=float(ty), cost=float(best.fun),
                scale=1.0 / (H / 720.0))


if __name__ == "__main__":
    stills = sorted(glob.glob("/workspace/work/ggt_v2/ref_stills/t*.jpg"))
    ts = [float(os.path.basename(f)[1:-4]) for f in stills]
    a = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    b = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    for i in range(a, min(b, len(stills) - 1)):
        r = fit_pair(stills[i], stills[i + 1], verbose=True)
        print(f"{ts[i]:6.2f}->{ts[i+1]:6.2f} s={r['s']:.5f} "
              f"t=({r['tx']:+.2f},{r['ty']:+.2f}) cost={r['cost']:.4f}", flush=True)
