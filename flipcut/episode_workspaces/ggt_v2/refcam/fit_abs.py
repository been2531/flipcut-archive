"""Absolute per-frame camera fit (multi-resolution grid, no fragile local optimiser).

params: lon0 (deg), lat0 (deg), P (px per deg lon at this work height),
        A (px/deg lat / px/deg lon),  lat = lat0 - (y-H/2)/(A*P)
Cost  : masked MSE between Gaussian-blurred land probabilities.
"""
from __future__ import annotations
import glob, itertools, json, math, os, sys
import cv2
import numpy as np

sys.path.insert(0, "/workspace/work/ggt_v2/refcam")
import fitgeom2 as F

F.load_plate()
MODEL = "lin"


def maps(path, work_h, blur):
    bgr = cv2.imread(path)
    if bgr is None:
        from PIL import Image
        bgr = cv2.cvtColor(np.asarray(Image.open(path).convert("RGB")), cv2.COLOR_RGB2BGR)
    h, w = bgr.shape[:2]
    sc = work_h / h
    small = cv2.resize(bgr, (int(round(w * sc)), work_h), interpolation=cv2.INTER_AREA)
    c = F.three_class(small)
    land = (c == 1).astype(np.float32)
    ok = (c < 200).astype(np.float32)
    return cv2.GaussianBlur(land, (0, 0), blur), cv2.GaussianBlur(ok, (0, 0), blur), small


def grid(ref, ok, center, half, steps):
    lon_r = np.arange(center[0] - half[0], center[0] + half[0] + 1e-9, steps[0])
    lat_r = np.arange(center[1] - half[1], center[1] + half[1] + 1e-9, steps[1])
    P_r = np.arange(center[2] - half[2], center[2] + half[2] + 1e-9, steps[2])
    A_r = np.arange(center[3] - half[3], center[3] + half[3] + 1e-9, steps[3])
    H, W = ref.shape
    best = None
    for lon0, lat0, P, A in itertools.product(lon_r, lat_r, P_r, A_r):
        if not (4.0 < P < 40.0 and 1.3 < A < 3.0 and 30 < lat0 < 72):
            continue
        m = F.sample(float(lon0), float(lat0), float(P), float(A), W, H, MODEL)
        w = ok * (m > 0.001)
        sw = w.sum()
        if sw < 0.2 * W * H:
            continue
        c = float((((m - ref) ** 2) * w).sum() / sw)
        if best is None or c < best[0]:
            best = (c, (float(lon0), float(lat0), float(P), float(A)))
    return best


def fit(path, init=(-3.0, 54.5, 11.5, 1.9), wide=False, work_h=300, blur=5.0):
    ref, ok, small = maps(path, work_h, blur)
    if wide:
        best = grid(ref, ok, (-2.0, 54.0, 12.0, 1.9), (10.0, 6.0, 5.0, 0.5),
                    (1.0, 1.0, 0.5, 0.1))
    else:
        best = grid(ref, ok, init, (1.5, 1.2, 1.2, 0.25), (0.5, 0.4, 0.4, 0.05))
    # second pass at higher resolution around the winner
    ref2, ok2, _ = maps(path, 2 * work_h, blur)
    W, H = ref2.shape[1], ref2.shape[0]
    sc = 2.0
    best2 = grid(ref2, ok2, (best[1][0], best[1][1], best[1][2] * sc, best[1][3]),
                 (0.5, 0.5, 0.6, 0.12), (0.25, 0.25, 0.2, 0.04))
    if best2 is None:
        best2 = (best[0], best[1])
    lon0, lat0, P, A = best2[1]
    return dict(rms=math.sqrt(best2[0]), lon0=lon0, lat0=lat0, P=P * (work_h / 100.0) / 0.0 if False else P,
                A=A, hd=2 * work_h / (A * P), work_h=2 * work_h)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "stills"
    src = "ref_stills" if which == "stills" else "ref_cap"
    files = sorted(glob.glob(f"/workspace/work/ggt_v2/{src}/t*.jpg"))
    out = []
    init = None
    for i, f in enumerate(files):
        t = float(os.path.basename(f)[1:-4])
        r = fit(f, init=init, wide=(init is None))
        r["t"] = t
        # carry the solution forward at the same work height
        init = (r["lon0"], r["lat0"], r["P"], r["A"])
        out.append(r)
        print(f"t={t:6.2f} rms={r['rms']:.4f} lon={r['lon0']:+6.2f} lat={r['lat0']:+5.2f} "
              f"P={r['P']:6.2f} A={r['A']:.3f} hd={r['hd']:5.2f}", flush=True)
    json.dump(out, open(f"/workspace/work/ggt_v2/refcam/abs_{which}.json", "w"), indent=1)
