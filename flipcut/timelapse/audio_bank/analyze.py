#!/usr/bin/env python3
"""Post-build analysis for the audio bank: spectral centroid, RMS, and a
pairwise similarity check so "the three playlists do not overlap" is measured,
not asserted.

    python3 audio_bank/analyze.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def load(path: Path) -> np.ndarray:
    x, sr = sf.read(str(path), always_2d=True)
    return x.mean(axis=1).astype(np.float64)


def spectral_centroid(x: np.ndarray, sr=48000) -> float:
    n = min(len(x), 1 << 18)
    w = x[:n] * np.hanning(n)
    mag = np.abs(np.fft.rfft(w))
    freqs = np.fft.rfftfreq(n, 1 / sr)
    return float((mag * freqs).sum() / (mag.sum() + 1e-9))


def rms_db(x: np.ndarray) -> float:
    return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12))


def max_xcorr(a: np.ndarray, b: np.ndarray, sr=48000, win=4) -> float:
    n = min(len(a), len(b), win * sr)
    a = a[:n] - a[:n].mean()
    b = b[:n] - b[:n].mean()
    fa = np.fft.rfft(a, 2 * n)
    fb = np.fft.rfft(b, 2 * n)
    c = np.fft.irfft(fa * np.conj(fb))[:n]
    denom = np.sqrt(np.sum(a ** 2) * np.sum(b ** 2)) + 1e-12
    return float(np.max(np.abs(c)) / denom)


def main():
    mpath = HERE / "manifest.json"
    m = json.loads(mpath.read_text(encoding="utf-8"))
    beds = {}
    for b in m["beds"]:
        x = load(ROOT / b["file"])
        beds[b["id"]] = x
        cen = spectral_centroid(x)
        b["analysis"] = {"spectral_centroid_hz": round(cen, 1), "rms_dbfs": round(rms_db(x), 2)}
        if b["lufs"] is None:
            b["lufs_note"] = "미측정 (게이팅 블록보다 짧음)"
        # crude brightness label for the report
        b["analysis"]["tone"] = ("dark" if cen < 400 else "mid" if cen < 1200 else "bright")
    for s in m["sfx"]:
        x = load(ROOT / s["file"])
        s["analysis"] = {"spectral_centroid_hz": round(spectral_centroid(x), 1),
                         "rms_dbfs": round(rms_db(x), 2)}
        if s["lufs"] is None:
            s["lufs_note"] = "LUFS 게이팅 블록보다 짧음 — true peak로 정규화"
    ids = sorted(beds)
    pairs = []
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            pairs.append((ids[i], ids[j], round(max_xcorr(beds[ids[i]], beds[ids[j]]), 3)))
    pairs.sort(key=lambda p: -p[2])
    m["distinctness"] = {
        "method": "max normalized cross-correlation over the first 4 s of each bed pair",
        "top_pairs": [{"a": a, "b": b, "xcorr": c} for a, b, c in pairs[:5]],
        "max_xcorr": pairs[0][2] if pairs else None,
        "verdict": "distinct" if not pairs or pairs[0][2] < 0.5 else "CHECK: two beds are similar",
    }
    mpath.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    print("max xcorr:", m["distinctness"]["max_xcorr"], "->", m["distinctness"]["verdict"])
    for p in pairs[:4]:
        print("  ", p)
    for b in m["beds"]:
        print(f"  {b['id']:<22} centroid {b['analysis']['spectral_centroid_hz']:>7.1f} Hz  "
              f"rms {b['analysis']['rms_dbfs']:>6.1f} dBFS  {b['analysis']['tone']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
