"""Absolute camera fit v2: smooth (least-squares) land/water fit with grid init.

params: lon0, lat0, P (px per deg lon), A (px/deg lat / px/deg lon), vertical law.
Objective: squared difference of Gaussian-blurred land-probability maps, only on
valid (non-overlay) pixels.  Smooth enough for Gauss-Newton / least_squares.
"""
from __future__ import annotations
import glob, json, math, os, sys
import cv2
import numpy as np
from PIL import Image
from scipy.optimize import least_squares

BM = "/workspace/work/ggt_v2/assets/basemaps"
Image.MAX_IMAGE_PIXELS = None

PLATE = None
META = None


def merc(lat):
    r = np.radians(np.clip(lat, -85.0, 85.0))
    return (1 - np.log(np.tan(r) + 1 / np.cos(r)) / np.pi) / 2


def load_plate(name="uk_mid"):
    global PLATE, META
    doc = json.loads(open(BM + "/index.json").read())
    p = next(x for x in doc["plates"] if x["name"] == name)
    m = Image.open(p["land_mask"]).convert("L")
    a = (np.asarray(m) > 110).astype(np.float32)
    # blur the plate once at plate resolution so remaps are smooth
    PLATE = np.ascontiguousarray(cv2.GaussianBlur(a, (0, 0), 6.0))
    META = p
    return p


def three_class(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].astype(int)
    s = hsv[..., 1].astype(int)
    v = hsv[..., 2].astype(int)
    sea = (h >= 86) & (h <= 104) & (s > 140) & (v > 55)
    white = (v > 190) & (s < 80)
    red = ((h < 7) | (h > 172)) & (s > 125) & (v > 70)
    green = (h >= 42) & (h < 74) & (s > 145) & (v > 65)
    blue = (h >= 107) & (h < 136) & (s > 105)
    orange = (h >= 7) & (h < 16) & (s > 160) & (v > 110)
    pink = (h >= 156) & (h <= 172) & (s > 60) & (v > 170)
    unk = white | red | green | blue | orange | pink
    out = np.ones(sea.shape, np.uint8)
    out[sea] = 0
    out[unk] = 255
    return out


def build_ref(bgr, work_h=420, blur=4.0):
    h, w = bgr.shape[:2]
    sc = work_h / h
    small = cv2.resize(bgr, (int(w * sc), work_h), interpolation=cv2.INTER_AREA)
    c = three_class(small)
    land = (c == 1).astype(np.float32)
    ok = (c < 200).astype(np.float32)
    return (cv2.GaussianBlur(land, (0, 0), blur),
            cv2.GaussianBlur(ok, (0, 0), blur), small)


def sample(lon0, lat0, P, A, W, H, model):
    p = META
    wp = p["wp"]
    xs = np.arange(W, dtype=np.float64)
    ys = np.arange(H, dtype=np.float64)
    lon = lon0 + (xs - W / 2.0) / P
    if model == "merc":
        K = 360.0 * math.cos(math.radians(lat0)) * A * P
        mrow = (merc(lat0) - (ys - H / 2.0) / K) * wp - p["oy"]
    else:
        lat = lat0 - (ys - H / 2.0) / (A * P)
        mrow = merc(lat) * wp - p["oy"]
    mcol = (lon + 180.0) / 360.0 * wp - p["ox"]
    mx = np.ascontiguousarray(np.tile(mcol, (H, 1)), dtype=np.float32)
    my = np.ascontiguousarray(np.tile(mrow[:, None], (1, W)), dtype=np.float32)
    return cv2.remap(PLATE, mx, my, cv2.INTER_LINEAR, borderValue=0.0)


def fit_frame(bgr, model="lin", work_h=420, verbose=False, init=None):
    ref, ok, _ = build_ref(bgr, work_h)
    H, W = ref.shape

    def resid(p):
        lon0, lat0, P, A = p
        m = sample(lon0, lat0, P, A, W, H, model)
        return ((m - ref) * ok).ravel()

    if init is None:
        best = None
        for lon0 in np.arange(-12, 4, 2.0):
            for lat0 in np.arange(48, 60, 2.0):
                for P in (6, 8, 10, 13, 17, 22, 30):
                    for A in (1.4, 1.8, 2.2, 2.6, 3.0):
                        r = resid([lon0, lat0, P, A])
                        c = float((r * r).mean())
                        if best is None or c < best[0]:
                            best = (c, lon0, lat0, P, A)
        init = best[1:]
    r = least_squares(resid, np.array(init, float), method="lm", xtol=1e-8, ftol=1e-8,
                      diff_step=2e-3, max_nfev=600)
    lon0, lat0, P, A = r.x
    return dict(rms=float(math.sqrt((r.fun ** 2).mean())), lon0=float(lon0),
                lat0=float(lat0), P=float(P), A=float(A), model=model,
                hd=float(H / (A * P)))


if __name__ == "__main__":
    load_plate()
    fs = sorted(glob.glob("/workspace/work/ggt_v2/ref_stills/t*.jpg"))
    if len(sys.argv) > 1:
        sel = sys.argv[1:]
        fs = [f for f in fs if any(os.path.basename(f)[1:-4].startswith(s) for s in sel)]
    for f in fs:
        bgr = cv2.imread(f)
        t = float(os.path.basename(f)[1:-4])
        for model in ("lin", "merc"):
            r = fit_frame(bgr, model=model)
            print(f"t={t:6.2f} {model} rms={r['rms']:.4f} lon={r['lon0']:+6.2f} "
                  f"lat={r['lat0']:+5.2f} P={r['P']:6.2f} A={r['A']:.3f} hd={r['hd']:5.2f}",
                  flush=True)
