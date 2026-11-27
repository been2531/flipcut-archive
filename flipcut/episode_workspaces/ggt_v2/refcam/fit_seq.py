"""Fit every reference still (and optionally every thumbnail) sequentially.

Each frame is initialised from the previous frame's solution, then refined by
least squares; a small local grid guards against a bad previous fit.
"""
from __future__ import annotations
import glob, json, math, os, sys
import cv2
import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, "/workspace/work/ggt_v2/refcam")
import fitgeom2 as F

MODEL = "lin"
F.load_plate()


def fit_one(bgr, init, work_h=420, bounds_A=(1.55, 2.75)):
    ref, ok, _ = F.build_ref(bgr, work_h)
    H, W = ref.shape

    def resid(p):
        lon0, lat0, P, A = p
        m = F.sample(lon0, lat0, P, A, W, H, MODEL)
        return ((m - ref) * ok).ravel()

    def score(p):
        r = resid(p)
        return float((r * r).mean())

    best = None
    cands = [init]
    lon0, lat0, P, A = init
    for dl in (-1.0, 0.0, 1.0):
        for dt in (-1.0, 0.0, 1.0):
            for dP in (0.92, 1.0, 1.09):
                cands.append((lon0 + dl, lat0 + dt, P * dP, A))
    for c in cands:
        s = score(c)
        if best is None or s < best[0]:
            best = (s, c)
    r = least_squares(resid, np.array(best[1], float), method="trf",
                      bounds=([-160, 30, 3.0, bounds_A[0]], [160, 75, 90.0, bounds_A[1]]),
                      xtol=1e-9, ftol=1e-9, diff_step=1e-3, max_nfev=400)
    lon0, lat0, P, A = r.x
    return dict(rms=float(math.sqrt(score(r.x))), lon0=float(lon0), lat0=float(lat0),
                P=float(P), A=float(A), hd=float(H / (A * P)))


def run(files, ts, out_path, init=None):
    res = []
    for f, t in zip(files, ts):
        bgr = cv2.imread(f)
        if init is None:
            # wide bootstrap
            b = None
            for lon0 in np.arange(-12, 2, 2.0):
                for lat0 in np.arange(48, 60, 2.0):
                    for P in (7, 9, 12, 16, 22):
                        for A in (1.8, 2.1, 2.4):
                            ref, ok, _ = F.build_ref(bgr, 420)
                            H, W = ref.shape
                            m = F.sample(lon0, lat0, P, A, W, H, MODEL)
                            s = float((((m - ref) * ok) ** 2).mean())
                            if b is None or s < b[0]:
                                b = (s, (lon0, lat0, P, A))
            init = b[1]
        r = fit_one(bgr, init)
        init = (r["lon0"], r["lat0"], r["P"], r["A"])
        res.append(dict(t=t, **r))
        print(f"t={t:6.2f} rms={r['rms']:.4f} lon={r['lon0']:+6.2f} lat={r['lat0']:+5.2f} "
              f"P={r['P']:6.2f} A={r['A']:.3f} hd={r['hd']:5.2f}", flush=True)
    json.dump(res, open(out_path, "w"), indent=1)
    return res


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "stills"
    if which == "stills":
        files = sorted(glob.glob("/workspace/work/ggt_v2/ref_stills/t*.jpg"))
        ts = [float(os.path.basename(f)[1:-4]) for f in files]
        run(files, ts, "/workspace/work/ggt_v2/refcam/geom_stills.json")
    else:
        files = sorted(glob.glob("/workspace/work/ggt_v2/ref_cap/t*.jpg"))
        ts = [float(os.path.basename(f)[1:-4]) for f in files]
        init = None
        gp = "/workspace/work/ggt_v2/refcam/geom_stills.json"
        if os.path.exists(gp):
            g = json.load(open(gp))
            near = min(g, key=lambda r: abs(r["t"] - ts[0]))
            init = (near["lon0"], near["lat0"], near["P"], near["A"])
        run(files, ts, "/workspace/work/ggt_v2/refcam/geom_cap.json", init=init)
