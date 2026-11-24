"""Grid+refine camera fit on blurred land probability (linear-lat model)."""
from __future__ import annotations
import glob, itertools, json, math, os, sys
import cv2
import numpy as np
from scipy.optimize import minimize

sys.path.insert(0, "/workspace/work/ggt_v2/refcam")
import fitgeom2 as F

F.load_plate()
MODEL = "lin"


def ref_maps(path, work_h=420, blur=5.0):
    bgr = cv2.imread(path)
    h, w = bgr.shape[:2]
    sc = work_h / h
    small = cv2.resize(bgr, (int(w * sc), work_h), interpolation=cv2.INTER_AREA)
    c = F.three_class(small)
    land = (c == 1).astype(np.float32)
    ok = (c < 200).astype(np.float32)
    return cv2.GaussianBlur(land, (0, 0), blur), cv2.GaussianBlur(ok, (0, 0), blur)


def cost_factory(ref, ok):
    H, W = ref.shape

    def cost(p):
        lon0, lat0, P, A = p
        if not (3 < P < 90 and 1.3 < A < 3.2 and 25 < lat0 < 75):
            return 1.0
        m = F.sample(lon0, lat0, P, A, W, H, MODEL)
        w = ok * (m > 0.001)
        sw = w.sum()
        if sw < 0.2 * W * H:
            return 1.0
        d = (m - ref) ** 2 * w
        return float(d.sum() / sw)
    return cost


def exhaustive(path, P_rng, A_rng, lon_rng, lat_rng):
    ref, ok = ref_maps(path)
    cost = cost_factory(ref, ok)
    best = None
    for lon0, lat0, P, A in itertools.product(lon_rng, lat_rng, P_rng, A_rng):
        c = cost((lon0, lat0, P, A))
        if best is None or c < best[0]:
            best = (c, (lon0, lat0, P, A))
    r = minimize(cost, np.array(best[1], float), method="Powell",
                 options=dict(xtol=1e-5, ftol=1e-9, maxiter=8000))
    return r.fun, tuple(r.x), best


if __name__ == "__main__":
    path = sys.argv[1]
    mode = sys.argv[2] if len(sys.argv) > 2 else "wide"
    if mode == "wide":
        f, p, grid = exhaustive(path,
                                np.arange(28, 52, 2.0), np.arange(1.70, 2.21, 0.1),
                                np.arange(-7.0, -1.4, 0.5), np.arange(51.5, 57.1, 0.5))
    else:
        f, p, grid = exhaustive(path,
                                np.arange(30, 50, 1.0), np.arange(1.75, 2.16, 0.05),
                                np.arange(-6.0, -2.0, 0.25), np.arange(52.0, 56.1, 0.25))
    print(f"grid={grid[0]:.4f} best grid {grid[1]}")
    print(f"rms={math.sqrt(f):.4f} cost={f:.4f} lon={p[0]:+.2f} lat={p[1]:+.2f} "
          f"P={p[2]:.2f} A={p[3]:.3f} hd={p[1] and 420/(p[3]*p[2]):.2f}")
