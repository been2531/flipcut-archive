"""Camera fit by direct image correlation against the GIBS plate.

Same source imagery as the reference, so gradient-magnitude correlation is far
better conditioned than a land-mask IoU.  Model: equirect + free vertical
stretch (lon = lon0 + (x-W/2)/P ,  lat = lat0 - (y-H/2)/(A*P)).
"""
from __future__ import annotations
import glob, json, math, os, sys
import cv2
import numpy as np
from PIL import Image
from scipy.optimize import minimize

Image.MAX_IMAGE_PIXELS = None
BM = "/workspace/work/ggt_v2/assets/basemaps"

_G = {}


def merc(lat):
    r = np.radians(np.clip(lat, -85.0, 85.0))
    return (1 - np.log(np.tan(r) + 1 / np.cos(r)) / np.pi) / 2


def load_plate(name="uk_mid"):
    global _G
    if _G:
        return _G["meta"]
    doc = json.loads(open(BM + "/index.json").read())
    p = next(x for x in doc["plates"] if x["name"] == name)
    im = Image.open(p["file"]).convert("L")
    a = np.asarray(im).astype(np.float32)
    a = cv2.GaussianBlur(a, (0, 0), 2.0)
    gx = cv2.Sobel(a, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(a, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)
    _G = dict(plate=np.ascontiguousarray(mag / (mag.std() + 1e-9)), meta=p)
    return p


def overlay_mask(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].astype(int)
    s = hsv[..., 1].astype(int)
    v = hsv[..., 2].astype(int)
    white = (v > 185) & (s < 85)
    red = ((h < 7) | (h > 172)) & (s > 120) & (v > 60)
    green = (h >= 42) & (h < 74) & (s > 140) & (v > 60)
    blue = (h >= 107) & (h < 136) & (s > 100)
    orange = (h >= 7) & (h < 16) & (s > 155) & (v > 105)
    pink = (h >= 156) & (h <= 172) & (s > 55) & (v > 165)
    unk = (white | red | green | blue | orange | pink).astype(np.uint8) * 255
    unk = cv2.dilate(unk, np.ones((5, 5), np.uint8))
    return unk


def prep_ref(path, work_h=None):
    bgr = cv2.imread(path, cv2.IMREAD_COLOR)
    if bgr is None:
        bgr = cv2.cvtColor(np.asarray(Image.open(path).convert("RGB")), cv2.COLOR_RGB2BGR)
    if work_h and bgr.shape[0] > work_h:
        sc = work_h / bgr.shape[0]
        bgr = cv2.resize(bgr, (int(bgr.shape[1] * sc), work_h), interpolation=cv2.INTER_AREA)
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 1.0)
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = cv2.magnitude(gx, gy)
    unk = overlay_mask(bgr)
    wgt = (unk == 0).astype(np.float32)
    wgt = cv2.erode(wgt, np.ones((5, 5), np.float32))
    return mag, wgt


def render(lon0, lat0, P, A, W, H):
    p = _G["meta"]
    xs = np.arange(W, dtype=np.float64)
    ys = np.arange(H, dtype=np.float64)
    lon = lon0 + (xs - W / 2.0) / P
    lat = lat0 - (ys - H / 2.0) / (A * P)
    mcol = (lon + 180.0) / 360.0 * p["wp"] - p["ox"]
    mrow = merc(lat) * p["wp"] - p["oy"]
    mx = np.ascontiguousarray(np.tile(mcol, (H, 1)), dtype=np.float32)
    my = np.ascontiguousarray(np.tile(mrow[:, None], (1, W)), dtype=np.float32)
    return cv2.remap(_G["plate"], mx, my, cv2.INTER_LINEAR, borderValue=0.0)


def make_cost(ref, wgt):
    H, W = ref.shape

    def cost(p):
        lon0, lat0, P, A = p
        if not (3 < P < 90 and 1.3 < A < 3.2 and 25 < lat0 < 75):
            return 1.0
        m = render(lon0, lat0, P, A, W, H)
        w = wgt * (m != 0)
        sw = w.sum()
        if sw < 0.15 * W * H:
            return 1.0
        a = (m - (m * w).sum() / sw)
        b = (ref - (ref * w).sum() / sw)
        va = (a * a * w).sum()
        vb = (b * b * w).sum()
        if va < 1e-6 or vb < 1e-6:
            return 1.0
        return float(1.0 - (a * b * w).sum() / np.sqrt(va * vb))

    return cost


def fit(path, init, work_h=640, refine=True):
    ref, wgt = prep_ref(path, work_h)
    cost = make_cost(ref, wgt)
    best = None
    lon0, lat0, P, A = init
    for dl in np.arange(-1.5, 1.6, 1.5):
        for dt in np.arange(-1.5, 1.6, 1.5):
            for dP in (0.75, 0.88, 1.0, 1.13, 1.3):
                for dA in (0.85, 1.0, 1.15):
                    c = cost((lon0 + dl, lat0 + dt, P * dP, A * dA))
                    if best is None or c < best[0]:
                        best = (c, (lon0 + dl, lat0 + dt, P * dP, A * dA))
    if not refine:
        return best
    r = minimize(cost, np.array(best[1], float), method="Powell",
                 options=dict(xtol=1e-5, ftol=1e-8, maxiter=6000))
    return r.fun, tuple(r.x)


if __name__ == "__main__":
    load_plate()
    path = sys.argv[1]
    init = tuple(float(x) for x in sys.argv[2:6]) if len(sys.argv) >= 6 else (-4.0, 54.0, 35.0, 1.9)
    c, p = fit(path, init)
    print(f"cost={c:.4f} lon={p[0]:+.2f} lat={p[1]:+.2f} P={p[2]:.2f} A={p[3]:.3f} "
          f"hd={1280/(p[3]*p[2]):.2f}")
