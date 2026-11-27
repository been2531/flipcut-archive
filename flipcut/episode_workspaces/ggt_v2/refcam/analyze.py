"""Reference camera-motion grammar: events, easing shapes, freezes, speech sync."""
from __future__ import annotations
import json, math, sys
import numpy as np

sys.path.insert(0, "/workspace/work/ggt_v2/refcam")
from energy_raw import CHUNKS

FPS = 10.0


def load_energy():
    t, v = [], []
    for ch in CHUNKS:
        for tok in ch.split():
            a, b = tok.split(":")
            t.append(float(a))
            v.append(float(b))
    t = np.array(t)
    v = np.array(v)
    o = np.argsort(t)
    return t[o], v[o]


def uniform(t, v, fps=FPS, dur=83.4):
    g = np.arange(0, dur, 1 / fps)
    return g, np.interp(g, t, v, left=0, right=0)


def medfilt(x, k=3):
    pad = k // 2
    xp = np.pad(x, (pad, pad), mode="edge")
    return np.array([np.median(xp[i:i + k]) for i in range(len(x))])


def find_freezes(e, g, thr=0.05, min_len=0.3):
    out = []
    i = 0
    while i < len(e):
        if e[i] <= thr:
            j = i
            while j < len(e) and e[j] <= thr:
                j += 1
            if (j - i) / FPS >= min_len:
                out.append(dict(t0=float(g[i]), t1=float(g[min(j, len(e) - 1)]),
                                dur=float((j - i) / FPS)))
            i = j
        else:
            i += 1
    return out


def find_moves(e, g, thr_floor=3.0, k=9):
    """Events = runs above max(floor, 2x local baseline)."""
    base = medfilt(e, 31)
    thr = np.maximum(thr_floor, 1.6 * base)
    on = e > thr
    # bridge gaps of 1 sample so an event does not split at its own dip
    for i in range(1, len(on) - 1):
        if not on[i] and on[i - 1] and on[i + 1]:
            on[i] = True
    moves = []
    i = 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            # extend to where energy falls back below the floor
            seg = e[i:j]
            moves.append(dict(i0=int(i), i1=int(j), t0=float(g[i]),
                              t1=float(g[min(j, len(e) - 1)]),
                              dur=float((j - i) / FPS), peak=float(seg.max()),
                              peak_t=float(g[i + int(np.argmax(seg))]),
                              area=float(seg.sum() / FPS)))
            i = j
        else:
            i += 1
    return moves, base, thr


def cumulative(seg):
    c = np.cumsum(seg)
    if c[-1] <= 0:
        return None
    return c / c[-1]


def fit_models(u, p):
    """u = normalised time 0..1, p = normalised progress 0..1."""
    out = {}
    # linear
    out["linear"] = float(np.mean((p - u) ** 2))
    # power ease-out 1-(1-u)^a
    best = (9e9, None)
    for a in np.arange(1.0, 8.01, 0.05):
        f = 1 - (1 - u) ** a
        e = float(np.mean((p - f) ** 2))
        if e < best[0]:
            best = (e, a)
    out["easeout_pow"] = best[0]
    out["easeout_pow_a"] = float(best[1])
    # exponential
    best = (9e9, None)
    for tau in np.arange(0.05, 0.9, 0.005):
        f = (1 - np.exp(-u / tau)) / (1 - np.exp(-1 / tau))
        e = float(np.mean((p - f) ** 2))
        if e < best[0]:
            best = (e, tau)
    out["exp"] = best[0]
    out["exp_tau"] = float(best[1])
    # smoothstep
    f = 3 * u ** 2 - 2 * u ** 3
    out["smoothstep"] = float(np.mean((p - f) ** 2))
    # ease-in-out power (symmetric)
    best = (9e9, None)
    for a in np.arange(1.0, 4.01, 0.05):
        f = np.where(u < 0.5, 0.5 * (2 * u) ** a, 1 - 0.5 * (2 * (1 - u)) ** a)
        e = float(np.mean((p - f) ** 2))
        if e < best[0]:
            best = (e, a)
    out["easeinout_pow"] = best[0]
    out["easeinout_pow_a"] = float(best[1])
    return out


def main():
    t, v = load_energy()
    g, e = uniform(t, v)
    e = medfilt(e, 3)
    freezes = find_freezes(e, g)
    moves, base, thr = find_moves(e, g)
    print(f"duration {g[-1]:.1f}s  samples {len(g)}")
    print(f"freezes (E<=0.05 for >=0.3s): {len(freezes)}, total {sum(f['dur'] for f in freezes):.1f}s")
    for f in freezes:
        if f["dur"] >= 0.5:
            print(f"   froze {f['t0']:6.2f}-{f['t1']:6.2f}  {f['dur']:4.2f}s")
    big = [m for m in moves if m["dur"] >= 0.3]
    print(f"\nmoves >=0.3s: {len(big)}  (total {sum(m['dur'] for m in big):.1f}s)")
    print(f"{'#':>2} {'t0':>6} {'t1':>6} {'dur':>5} {'peak':>6} {'pk@':>5} {'area':>6} "
          f"{'p20':>5} {'p50':>5} {'p80':>5}  model")
    recs = []
    for i, m in enumerate(big):
        seg = e[m["i0"]:m["i1"]]
        p = cumulative(seg)
        if p is None or len(seg) < 4:
            continue
        u = np.linspace(0, 1, len(seg))
        fit = fit_models(u, p)
        cand = {k: fit[k] for k in ("linear", "easeout_pow", "exp", "smoothstep", "easeinout_pow")}
        best = min(cand, key=cand.get)
        i20 = int(round(0.2 * (len(seg) - 1)))
        i50 = int(round(0.5 * (len(seg) - 1)))
        i80 = int(round(0.8 * (len(seg) - 1)))
        rec = dict(idx=i, t0=m["t0"], t1=m["t1"], dur=m["dur"], peak=m["peak"],
                   peak_t=m["peak_t"], peak_frac=(m["peak_t"] - m["t0"]) / max(m["dur"], 1e-6),
                   area=m["area"], p20=float(p[i20]), p50=float(p[i50]), p80=float(p[i80]),
                   best=best, **fit)
        recs.append(rec)
        print(f"{i:2d} {m['t0']:6.2f} {m['t1']:6.2f} {m['dur']:5.2f} {m['peak']:6.1f} "
              f"{rec['peak_frac']:5.2f} {m['area']:6.2f} {rec['p20']:5.2f} {rec['p50']:5.2f} "
              f"{rec['p80']:5.2f}  {best}")

    counts = {}
    for r in recs:
        counts[r["best"]] = counts.get(r["best"], 0) + 1
    print("\nbest-model histogram:", counts)
    for k in ("easeout_pow", "exp", "easeinout_pow"):
        vals = [r[k + ("_a" if k != "exp" else "_tau")] for r in recs if r["best"] == k]
        if vals:
            print(f"  {k} params: {np.round(vals, 2).tolist()} (median {np.median(vals):.2f})")

    durs = np.array([r["dur"] for r in recs])
    print(f"\nmove duration: median {np.median(durs):.2f}s  p25 {np.percentile(durs,25):.2f} "
          f"p75 {np.percentile(durs,75):.2f}  min {durs.min():.2f} max {durs.max():.2f}")
    p20 = np.array([r["p20"] for r in recs]); p50 = np.array([r["p50"] for r in recs])
    p80 = np.array([r["p80"] for r in recs])
    pf = np.array([r["peak_frac"] for r in recs])
    print(f"progress at 20%: median {np.median(p20):.2f}   at 50%: {np.median(p50):.2f}   "
          f"at 80%: {np.median(p80):.2f}")
    print(f"peak-speed position: median {np.median(pf):.2f} of the move")

    json.dump(dict(moves=recs, freezes=freezes), open("/workspace/work/ggt_v2/refcam/motion.json", "w"), indent=1)
    np.savez("/workspace/work/ggt_v2/refcam/energy.npz", g=g, e=e, base=base, thr=thr)


if __name__ == "__main__":
    main()
