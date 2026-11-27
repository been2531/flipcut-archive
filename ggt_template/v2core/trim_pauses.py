"""Snap clause edges to the audio, then cap the long pauses (PAUSE_BAND).

Two measured defects in the first pass:

1. The forced alignment left b02's "England, Wales, Scotland" clause starting at
   8.56 s while the voice actually starts it at ~8.05 s (one word span had
   collapsed to 0.05 s). Every downstream gap then inherited a fake 1.06 s hole.
   `snap()` moves each clause edge to the speech onset/offset measured on the
   waveform (RMS envelope, 10 ms hop) when that is within SNAP_S of the current
   edge, and rescales that clause's word spans into the corrected window.

2. Any clause gap still over MAX_GAP is trimmed from the middle of the verified
   silence, and every later time shifts with it, so the voice and the timeline
   stay in sync (`trim()`).

Both steps write out/voice_new.wav + out/master_timeline.json; the original
voice is kept as out/voice_src.wav.

Usage: python3 trim_pauses.py [max_gap]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
SNAP_S = 0.62
HOP = 0.01


def envelope(x, sr):
    w = int(HOP * sr)
    n = len(x) // w
    return np.array([float(np.sqrt(np.mean(x[i * w:(i + 1) * w] ** 2))) for i in range(n)])


def snap(tl, env, sr):
    """Move clause edges onto the measured speech edges — bounded by neighbours.

    Only an edge that currently sits in *silence* is moved, only within SNAP_S,
    and never past the neighbouring clause. The earlier version searched for the
    first loud frame in a +-0.62 s window without that guard, so an edge could
    latch onto the previous clause's speech and the clauses overlapped.
    """
    thr = max(0.006, float(np.median(env)) * 1.2)
    loud = env > thr
    n = len(loud)

    def is_loud(t):
        i = int(t / HOP)
        return 0 <= i < n and bool(loud[i])

    def onset_after(t, lo):
        i = max(int(lo / HOP), 0)
        j = min(int((t + SNAP_S) / HOP), n - 3)
        while i <= j:
            if loud[i] and loud[i:i + 3].all():
                return i * HOP
            i += 1
        return None

    def offset_before(t, hi):
        j = min(int(hi / HOP), n - 1)
        i = max(int((t - SNAP_S) / HOP), 0)
        while j >= i:
            if loud[j] and loud[max(0, j - 2):j + 1].all():
                return (j + 1) * HOP
            j -= 1
        return None

    moved = 0
    clauses = sorted([c for b in tl["beats"] for c in b["clauses"]], key=lambda c: c["t0"])
    total = tl.get("total") or len(env) * HOP
    for k, c in enumerate(clauses):
        lo = (clauses[k - 1]["t1"] + 0.04) if k > 0 else 0.0
        hi = (clauses[k + 1]["t0"] - 0.04) if k + 1 < len(clauses) else total
        t0, t1 = c["t0"], c["t1"]
        new0, new1 = t0, t1
        if not is_loud(t0):
            cand = onset_after(t0, max(lo, t0 - SNAP_S))
            if cand is not None and abs(cand - t0) <= SNAP_S:
                new0 = cand
        if not is_loud(t1):
            cand = offset_before(t1, min(hi, t1 + SNAP_S))
            if cand is not None and abs(cand - t1) <= SNAP_S:
                new1 = cand
        new0, new1 = max(new0, lo), min(new1, hi)
        if new1 - new0 < 0.30:
            continue
        if abs(new0 - t0) < 0.05 and abs(new1 - t1) < 0.05:
            continue
        span0, span1 = t1 - t0, new1 - new0
        for w in c["words"]:
            w["a"] = max(new0, min(new1, new0 + (w["a"] - t0) * span1 / max(1e-6, span0)))
            w["b"] = max(new0, min(new1, new0 + (w["b"] - t0) * span1 / max(1e-6, span0)))
        c["t0"], c["t1"] = new0, new1
        moved += 1
    for b in tl["beats"]:
        b["t0"] = min(c["t0"] for c in b["clauses"])
        b["t1"] = max(c["t1"] for c in b["clauses"])
    print(f"snapped {moved} clause edges (threshold {thr:.4f})")


def trim(x, sr, tl, max_gap, keep=0.46):
    edges = sorted((c["t0"], c["t1"]) for b in tl["beats"] for c in b["clauses"])
    cuts = []
    for (a0, a1), (b0, b1) in zip(edges, edges[1:]):
        gap = b0 - a1
        if gap <= max_gap:
            continue
        want = min(gap - keep, gap - 0.30)
        cut_start, cut_end = a1 + 0.18, a1 + 0.18 + want
        if cut_end > b0 - 0.10:
            cut_end = b0 - 0.10
            cut_start = cut_end - want
        i0, i1 = int(cut_start * sr), int(cut_end * sr)
        seg = x[i0:i1]
        if len(seg) < 100 or float(np.max(np.abs(seg))) > 0.05:
            print(f"  keep {a1:.2f}-{b0:.2f}: not silent enough ({float(np.max(np.abs(seg))):.3f})")
            continue
        cuts.append((i0, i1))
    if not cuts:
        print("no pause over", max_gap)
        return x
    parts, last = [], 0
    for i0, i1 in cuts:
        parts.append(x[last:i0])
        last = i1
    parts.append(x[last:])
    y = np.concatenate(parts)

    def sh(t):
        d = sum((i1 - i0) / sr for i0, i1 in cuts if t > i1 / sr)
        return t - d

    for b in tl["beats"]:
        for c in b["clauses"]:
            c["t0"], c["t1"] = sh(c["t0"]), sh(c["t1"])
            for w in c["words"]:
                w["a"], w["b"] = sh(w["a"]), sh(w["b"])
        b["t0"], b["t1"] = min(c["t0"] for c in b["clauses"]), max(c["t1"] for c in b["clauses"])
    print(f"trimmed {len(cuts)} pauses ({[round((i1 - i0) / sr, 2) for i0, i1 in cuts]})")
    return y


def main(max_gap=0.85):
    tl_p = OUT / "master_timeline.json"
    tl = json.loads(tl_p.read_text())
    src = OUT / "voice_src.wav"
    if not src.is_file():
        src.write_bytes(Path(tl["voice"]).read_bytes())
    x, sr = sf.read(str(src), always_2d=False)
    if x.ndim > 1:
        x = x.mean(1)
    env = envelope(x, sr)
    snap(tl, env, sr)
    y = trim(x, sr, tl, max_gap)
    out_p = OUT / "voice_new.wav"
    sf.write(str(out_p), y, sr, subtype="PCM_16")
    tl["total"] = len(y) / sr
    tl["voice"] = str(out_p)
    tl["word_list"] = [w for b in tl["beats"] for c in b["clauses"] for w in c["words"]]
    tl_p.write_text(json.dumps(tl, indent=1))
    gaps = []
    for b in tl["beats"]:
        cl = b["clauses"]
        gaps += [cl[i + 1]["t0"] - cl[i]["t1"] for i in range(len(cl) - 1)]
    tb = tl["beats"]
    gaps += [tb[i + 1]["t0"] - tb[i]["t1"] for i in range(len(tb) - 1)]
    print(f"total {tl['total']:.2f}s  max gap {max(gaps):.3f}s  n={len(gaps)}")


if __name__ == "__main__":
    main(*[float(a) for a in sys.argv[1:2]])
