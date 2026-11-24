"""Shared measurement library for the reference camera cross-check (2026-11-16).

Same 10 Hz browser-playback frame-difference method and same event-detection
parameters as the UK reference analysis (work/ggt_v2/refcam), so the numbers are
directly comparable.
"""
from __future__ import annotations
import json
import os
import sys
import numpy as np

FPS = 10.0
REF2 = "/workspace/work/ggt_v2/refcam2"
REF1 = "/workspace/work/ggt_v2/refcam"


def parse_txt(path):
    t, v = [], []
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            for tok in line.split():
                a, b = tok.split(":")
                t.append(float(a))
                v.append(float(b))
    t, v = np.array(t), np.array(v)
    o = np.argsort(t)
    return t[o], v[o]


def uk_series():
    sys.path.insert(0, REF1)
    from energy_raw import CHUNKS
    t, v = [], []
    for ch in CHUNKS:
        for tok in ch.split():
            a, b = tok.split(":")
            t.append(float(a))
            v.append(float(b))
    t, v = np.array(t), np.array(v)
    o = np.argsort(t)
    return t[o], v[o]


def uniform(t, v, dur=None, fps=FPS):
    if dur is None:
        dur = float(t[-1]) + 1.0 / fps
    g = np.arange(0, dur, 1.0 / fps)
    return g, np.interp(g, t, v, left=0, right=0)


def medfilt(x, k=3):
    pad = k // 2
    xp = np.pad(x, (pad, pad), mode="edge")
    return np.array([np.median(xp[i:i + k]) for i in range(len(x))])


def rolling_med(x, k):
    pad = k // 2
    xp = np.pad(x, (pad, pad), mode="edge")
    return np.array([np.median(xp[i:i + k]) for i in range(len(x))])


def find_freezes(e, g, thr=0.05, min_len=0.3):
    out, i = [], 0
    while i < len(e):
        if e[i] <= thr:
            j = i
            while j < len(e) and e[j] <= thr:
                j += 1
            if (j - i) / FPS >= min_len:
                out.append(dict(t0=float(g[i]), t1=float(g[min(j, len(e) - 1)]), dur=float((j - i) / FPS)))
            i = j
        else:
            i += 1
    return out


def find_cuts(e, g, abs_thr=25.0, rel=2.5):
    """An isolated one- or two-sample spike far above its neighbourhood = an
    editorial hard cut (content change), not a camera move."""
    out = []
    n = len(e)
    for i in range(2, n - 2):
        if e[i] < abs_thr:
            continue
        nb = np.concatenate([e[max(0, i - 4):i], e[i + 1:i + 5]])
        if len(nb) and e[i] > rel * max(np.median(nb), 1e-6):
            if out and g[i] - out[-1]["t"] <= 0.25:
                if e[i] > out[-1]["v"]:
                    out[-1].update(t=float(g[i]), v=float(e[i]))
                continue
            out.append(dict(t=float(g[i]), v=float(e[i])))
    return out


def find_moves(e, g, thr_floor=3.0, min_samples=3, cut_mask=None):
    base = rolling_med(e, 31)
    thr = np.maximum(thr_floor, 1.6 * base)
    on = e > thr
    if cut_mask is not None:
        on &= ~cut_mask
    for i in range(1, len(on) - 1):
        if not on[i] and on[i - 1] and on[i + 1] and not (cut_mask is not None and cut_mask[i]):
            on[i] = True
    out, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            seg = e[i:j]
            if (j - i) >= min_samples:
                out.append(dict(i0=int(i), i1=int(j), t0=float(g[i]),
                                t1=float(g[min(j, len(e) - 1)]),
                                dur=float((j - i) / FPS), peak=float(seg.max()),
                                peak_t=float(g[i + int(np.argmax(seg))]),
                                area=float(seg.sum() / FPS)))
            i = j
        else:
            i += 1
    return out, base, thr


def profile(seg, n=20):
    if len(seg) < 5 or seg.sum() <= 0:
        return None
    u = np.linspace(0, 1, len(seg))
    return np.interp(np.linspace(0, 1, n), u, seg / seg.max())


def move_stats(mv, e, g, dur):
    recs = []
    for m in mv:
        seg = e[m["i0"]:m["i1"]]
        c = np.cumsum(seg)
        c = c / c[-1] if c[-1] > 0 else c
        k = len(seg) - 1
        recs.append(dict(m, p20=float(c[int(round(0.2 * k))]), p50=float(c[int(round(0.5 * k))]),
                         p80=float(c[int(round(0.8 * k))]),
                         peak_frac=float((m["peak_t"] - m["t0"]) / max(m["dur"], 1e-6))))
    mask = np.ones(len(e), bool)
    for m in mv:
        mask[m["i0"]:m["i1"]] = False
    still = e[mask]
    gaps = [b["t0"] - a["t1"] for a, b in zip(mv[:-1], mv[1:])]
    durs = np.array([m["dur"] for m in mv])
    s = dict(
        n_moves=len(mv),
        dur=dur,
        move_dur_median=float(np.median(durs)) if len(durs) else None,
        move_dur_p25=float(np.percentile(durs, 25)) if len(durs) else None,
        move_dur_p75=float(np.percentile(durs, 75)) if len(durs) else None,
        move_dur_min=float(durs.min()) if len(durs) else None,
        move_dur_max=float(durs.max()) if len(durs) else None,
        motion_share=float(durs.sum() / dur) if len(durs) else 0.0,
        moves_per_10s=float(len(durs) / dur * 10),
        median_peak=float(np.median([m["peak"] for m in mv])) if mv else None,
        still_energy_median=float(np.median(still)) if len(still) else None,
        dead_share=float((still < 0.3).mean()) if len(still) else None,
        creep_share=float(((still >= 0.3) & (still < 3.0)).mean()) if len(still) else None,
        gap_median=float(np.median(gaps)) if gaps else None,
        p20=float(np.median([r["p20"] for r in recs])) if recs else None,
        p50=float(np.median([r["p50"] for r in recs])) if recs else None,
        p80=float(np.median([r["p80"] for r in recs])) if recs else None,
        peak_frac=float(np.median([r["peak_frac"] for r in recs])) if recs else None,
    )
    return recs, s


def load_video(vid):
    path = os.path.join(REF2, vid + ".txt")
    t, v = parse_txt(path)
    return t, v


VIDEOS = {
    "X4xOSvcREyI": dict(title="Is the UK a Country?", date="2026-11-12", dur=83.301, src="refcam/energy_raw (reused)"),
    "ulmKClgP85g": dict(title="The Darien Gap", date="2024-10-05", dur=60.041),
    "iZS0b9U9UPs": dict(title="World's Longest Fence — Dingo Fence", date="2026-10-25", dur=62.121),
    "iaeYlPNeZio": dict(title="America's Geographic Nightmare — New Orleans", date="2026-10-22", dur=92.7),
    "ZwZo-3ZLbA4": dict(title="Difference Between House and Senate", date="2026-11-04", dur=114.3),
}
