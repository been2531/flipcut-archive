"""Pan/zoom proxies for every reference thumbnail, without global geometry fit.

* zoom proxy  : fraction of the frame that is NOT sea (fills sit on land, so they
                do not disturb it), calibrated later against plate renders.
* pan         : masked normalised cross-correlation of ocean texture between
                consecutive frames (overlays are excluded by the mask, so screen
                fixed text/badges cannot lock the estimate to zero).
"""
from __future__ import annotations
import glob, json, os
import cv2
import numpy as np

CAP = "/workspace/work/ggt_v2/ref_cap"


def masks(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].astype(int)
    s = hsv[..., 1].astype(int)
    v = hsv[..., 2].astype(int)
    sea = (h >= 86) & (h <= 104) & (s > 140) & (v > 55)
    white = (v > 185) & (s < 85)
    red = ((h < 7) | (h > 172)) & (s > 120) & (v > 60)
    green = (h >= 42) & (h < 74) & (s > 140) & (v > 60)
    blue = (h >= 107) & (h < 136) & (s > 100)
    orange = (h >= 7) & (h < 16) & (s > 155) & (v > 105)
    pink = (h >= 156) & (h <= 172) & (s > 55) & (v > 165)
    unk = white | red | green | blue | orange | pink
    return sea, unk


def prep(path, up=3):
    bgr = cv2.imread(path)
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = cv2.resize(g, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC)
    g = cv2.GaussianBlur(g, (0, 0), 0.8)
    sea, unk = masks(bgr)
    sea = cv2.resize(sea.astype(np.uint8), (g.shape[1], g.shape[0]), interpolation=cv2.INTER_NEAREST)
    unk = cv2.resize(unk.astype(np.uint8), (g.shape[1], g.shape[0]), interpolation=cv2.INTER_NEAREST)
    sea = cv2.erode(sea, np.ones((9, 9), np.uint8))
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)
    valid = (sea > 0) & (unk == 0)
    frac_land = float(1.0 - sea.mean())
    return dict(mag=mag, valid=valid.astype(np.float32), frac_land=frac_land,
                up=up, shape=g.shape)


def pair_shift(A, B, max_shift_px=18, scales=(0.98, 0.99, 1.0, 1.01, 1.02)):
    """Best (s, dx, dy) mapping B onto A: A(x) ~ B(s*(x-c)+c + d)."""
    up = A["up"]
    h, w = A["mag"].shape
    c = (w / 2.0, h / 2.0)
    best = None
    for s in scales:
        M = np.array([[s, 0, (1 - s) * c[0]], [0, s, (1 - s) * c[1]]], np.float32)
        Bs = cv2.warpAffine(B["mag"], M, (w, h), flags=cv2.INTER_LINEAR)
        vB = cv2.warpAffine(B["valid"], M, (w, h), flags=cv2.INTER_NEAREST)
        valid = ((A["valid"] > 0.5) & (vB > 0.5)).astype(np.float32)
        # central template of B, searched in A
        tpl_h, tpl_w = int(h * 0.5), int(w * 0.6)
        y0 = (h - tpl_h) // 2
        x0 = (w - tpl_w) // 2
        tpl = Bs[y0:y0 + tpl_h, x0:x0 + tpl_w]
        msk = valid[y0:y0 + tpl_h, x0:x0 + tpl_w]
        if msk.mean() < 0.25:
            continue
        pad = int(max_shift_px * up)
        sy0 = max(0, y0 - pad)
        sy1 = min(h, y0 + tpl_h + pad)
        sx0 = max(0, x0 - pad)
        sx1 = min(w, x0 + tpl_w + pad)
        roi = A["mag"][sy0:sy1, sx0:sx1]
        m3 = cv2.merge([msk, msk, msk])
        try:
            res = cv2.matchTemplate(cv2.merge([roi, roi, roi]),
                                    cv2.merge([tpl, tpl, tpl]),
                                    cv2.TM_CCORR_NORMED, mask=m3)
        except cv2.error:
            continue
        res = np.nan_to_num(res, nan=-1, posinf=-1, neginf=-1)
        _, mx, _, mloc = cv2.minMaxLoc(res)
        if best is None or mx > best[0]:
            best = (mx, s, mloc[0] + sx0 - x0, mloc[1] + sy0 - y0)
    if best is None:
        return None
    score, s, dx, dy = best
    return dict(score=float(score), s=float(s), dx=float(dx / up), dy=float(dy / up))


def run(limit=None):
    files = sorted(glob.glob(CAP + "/t*.jpg"))
    ts = [float(os.path.basename(f)[1:-4]) for f in files]
    pre = [prep(f) for f in files]
    out = []
    for i in range(len(files) - 1):
        dt = ts[i + 1] - ts[i]
        if dt <= 0.001:
            continue
        r = pair_shift(pre[i], pre[i + 1])
        d = dict(t0=ts[i], t1=ts[i + 1], dt=dt, frac_land=pre[i]["frac_land"],
                 frac_land_next=pre[i + 1]["frac_land"])
        if r:
            d.update(r)
        out.append(d)
    json.dump(out, open("/workspace/work/ggt_v2/refcam/panzoom.json", "w"), indent=1)
    for d in out:
        if "score" in d:
            print(f"{d['t0']:6.2f}->{d['t1']:6.2f} dt={d['dt']:.2f} land={d['frac_land']:.3f} "
                  f"s={d['s']:.3f} d=({d['dx']:+6.2f},{d['dy']:+6.2f}) sc={d['score']:.3f}",
                  flush=True)
        else:
            print(f"{d['t0']:6.2f}->{d['t1']:6.2f} dt={d['dt']:.2f} land={d['frac_land']:.3f} FAIL", flush=True)


if __name__ == "__main__":
    run()
