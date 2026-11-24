"""Reference motion energy analysis from the 30 fps frame-difference capture."""
from __future__ import annotations
import json, math
import numpy as np

CAP = "/workspace/downloads/ggt_uk_capture.json"


def load(fps=30.0):
    d = json.load(open(CAP))
    t = np.array([x[0] for x in d["diffs"]], float)
    v = np.array([x[1] for x in d["diffs"]], float)
    dur = d["duration"]
    grid = np.arange(0, dur, 1 / fps)
    # diffs are per-frame-difference over an interval; place at interval midpoint
    e = np.interp(grid, t, v, left=0, right=0)
    return grid, e, dur


def rolling_median(x, k):
    pad = k // 2
    xp = np.pad(x, (pad, pad), mode="edge")
    return np.array([np.median(xp[i:i + k]) for i in range(len(x))])


def events(e, grid, thr_abs=1.2, thr_rel=2.2):
    base = rolling_median(e, 91)            # ~3 s window baseline
    thr = np.maximum(thr_abs, thr_rel * base)
    on = e > thr
    ev = []
    i = 0
    n = len(on)
    while i < n:
        if on[i]:
            j = i
            while j < n and on[j]:
                j += 1
            seg = e[i:j]
            ev.append(dict(i0=i, i1=j, t0=grid[i], t1=grid[min(j, n - 1)],
                           peak=float(seg.max()), area=float(seg.sum() / 30.0),
                           peak_t=float(grid[i + int(np.argmax(seg))]),
                           n=j - i))
            i = j
        else:
            i += 1
    return ev, base, thr


if __name__ == "__main__":
    grid, e, dur = load()
    ev, base, thr = events(e, grid)
    print("frames", len(e), "duration", dur)
    print("median E", np.median(e), "p90", np.percentile(e, 90), "max", e.max())
    print("frac frames E<0.5:", float((e < 0.5).mean()))
    print(f"{'#':>2} {'t0':>6} {'t1':>6} {'dur':>5} {'peak':>6} {'area':>6}  shape")
    for k, x in enumerate(ev):
        seg = e[x["i0"]:x["i1"]]
        pk = int(np.argmax(seg))
        rise = pk / max(1, x["n"] - 1)
        print(f"{k:2d} {x['t0']:6.2f} {x['t1']:6.2f} {x['t1']-x['t0']:5.2f} "
              f"{x['peak']:6.1f} {x['area']:6.2f}  risefrac={rise:.2f} n={x['n']}")
