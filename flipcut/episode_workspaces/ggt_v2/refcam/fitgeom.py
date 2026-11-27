"""Absolute camera fit for reference frames: land/water IoU against the NE 10m mask.

Screen model (free aspect, two candidate vertical laws):
    lon = lon0 + (x - W/2) / P                      P = px per degree of longitude
    model 'merc':  y = H/2 + (merc(lat0) - merc(lat)) * K ,  K = 360*cos(lat0)*A*P
    model 'lin':   y = H/2 + (lat0 - lat) * A * P
A = (px per degree of latitude) / (px per degree of longitude);  A = 1/cos(lat0)
is web mercator, A = 1 is plate carree.

Fills and labels are classified *unknown* so they never vote.
"""
from __future__ import annotations
import glob, json, math, os, sys
import cv2
import numpy as np
from PIL import Image
from scipy.optimize import minimize

BM = "/workspace/work/ggt_v2/assets/basemaps"
Image.MAX_IMAGE_PIXELS = None

PLATE = None
PLATE_META = None


def merc(lat):
    r = np.radians(np.clip(lat, -85.0, 85.0))
    return (1 - np.log(np.tan(r) + 1 / np.cos(r)) / np.pi) / 2


def load_plate(name="uk_mid"):
    global PLATE, PLATE_META
    doc = json.loads(open(BM + "/index.json").read())
    p = next(x for x in doc["plates"] if x["name"] == name)
    m = Image.open(p["land_mask"]).convert("L")
    PLATE = np.ascontiguousarray((np.asarray(m) > 110).astype(np.float32))
    PLATE_META = p
    return p


def three_class(bgr):
    """0 = sea, 1 = land, 255 = unknown (flat overlay)."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h = hsv[..., 0].astype(int)          # OpenCV 0..180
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


def sample_land(lon0, lat0, P, A, W, H, model="merc"):
    p = PLATE_META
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


def cost_of(ref, lon0, lat0, P, A, model="merc"):
    W = ref.shape[1]
    H = ref.shape[0]
    m = sample_land(lon0, lat0, P, A, W, H, model) > 0.5
    ok = ref < 200
    land = (ref == 1) & ok
    sea = (ref == 0) & ok
    agree = (m & land).sum() + (~m & sea).sum()
    tot = land.sum() + sea.sum()
    return 1.0 - agree / max(1, tot)


def fit_frame(bgr, model="merc", half=True):
    small = cv2.resize(bgr, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA) if half else bgr
    ref = three_class(small)
    best = None
    for lon0 in np.arange(-10, 4, 2.0):
        for lat0 in np.arange(48, 60, 2.0):
            for P in (14, 20, 28, 38, 52):
                for A in (1.6, 2.0, 2.4, 2.8):
                    c = cost_of(ref, lon0, lat0, P, A, model)
                    if best is None or c < best[0]:
                        best = (c, lon0, lat0, P, A)

    def obj(p):
        lon0, lat0, P, A = p
        if not (5 < P < 120 and 0.8 < A < 4.0 and 40 < lat0 < 65):
            return 1.0
        return cost_of(ref, lon0, lat0, P, A, model)

    r = minimize(obj, np.array(best[1:], float), method="Powell",
                 options=dict(xtol=1e-4, ftol=1e-7, maxiter=4000))
    lon0, lat0, P, A = r.x
    return dict(cost=float(r.fun), lon0=float(lon0), lat0=float(lat0),
                P=float(P), A=float(A), model=model)


if __name__ == "__main__":
    load_plate()
    fs = sorted(glob.glob("/workspace/work/ggt_v2/ref_stills/t*.jpg"))
    if len(sys.argv) > 1:
        sel = sys.argv[1:]
        fs = [f for f in fs if any(os.path.basename(f)[1:-4].startswith(s) for s in sel)]
    out = []
    for f in fs:
        bgr = cv2.imread(f)
        t = float(os.path.basename(f)[1:-4])
        res = {}
        for model in ("merc", "lin"):
            r = fit_frame(bgr, model=model)
            res[model] = r
            print(f"t={t:6.2f} {model}: cost={r['cost']:.4f} lon={r['lon0']:+.2f} "
                  f"lat={r['lat0']:+.2f} P={r['P']:5.2f} A={r['A']:.3f}", flush=True)
        out.append(dict(t=t, **res))
    json.dump(out, open("/workspace/work/ggt_v2/refcam/geom_probe.json", "w"), indent=1)
