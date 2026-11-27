#!/usr/bin/env python3
"""Step 2: Brian narration + a low documentary bed + arrival accents, -14.5 LUFS.

The voice is the foreground; the bed is a 55 Hz sub-drone with a pulse every two
beats and two filtered air bands, and the accents are band-limited (no broadband
hiss: the owner's standing note is that a bright whoosh sounds like static).
Arrival impacts peak at -24 dBFS *relative to the voice*, i.e. barely there.

  python3 bible_audio.py
"""
from __future__ import annotations

import asyncio
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

import bible_plan as PLAN

HERE = Path(__file__).resolve().parent
OUT = HERE / "out_bible_video"
OUT.mkdir(exist_ok=True)
SR = 48000
DUR = PLAN.TOTAL
FFMPEG = "/workspace/bin/ffmpeg"


def to_wav(src, dst):
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(src),
                    "-ac", "1", "-ar", str(SR), str(dst)], check=True)


def band_noise(n, lo, hi, seed):
    from scipy.signal import butter, sosfilt
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n)
    sos = butter(2, [lo, hi], btype="band", fs=SR, output="sos")
    return sosfilt(sos, x)


def bed(n, seed=11):
    """55 Hz sub-drone + two air bands + a soft two-beat pulse. Nothing above 3 kHz."""
    from scipy.signal import butter, sosfilt
    t = np.arange(n) / SR
    x = 0.55 * np.sin(2 * np.pi * 55 * t) + 0.24 * np.sin(2 * np.pi * 82.5 * t + 0.7)
    x += band_noise(n, 110, 600, seed) * 0.16
    x += band_noise(n, 900, 2600, seed) * 0.035
    x *= 0.80 + 0.20 * np.sin(2 * np.pi * t / 13.0)
    # a heartbeat under the narration, never on top of it
    per = 0.72
    pulse = np.zeros(n)
    for k in range(int(DUR / per) + 2):
        s = int(k * per * SR)
        ln = min(int(0.16 * SR), n - s)
        if ln <= 0:
            break
        e = np.exp(-np.arange(ln) / (0.045 * SR))
        pulse[s:s + ln] += np.sin(2 * np.pi * 62 * np.arange(ln) / SR) * e
    x += pulse * 0.30
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def whoosh(d=0.55, seed=3):
    from scipy.signal import butter, sosfilt
    n = int(d * SR)
    t = np.arange(n) / SR
    base = np.random.default_rng(seed).normal(0, 1, n)
    out = np.zeros(n)
    for lo, hi, amp in ((200, 900, 1.0), (600, 2200, 0.45)):
        out += sosfilt(butter(2, [lo, hi], btype="band", fs=SR, output="sos"), base) * amp
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.7
    return out * env / (np.sqrt(np.mean((out * env) ** 2)) + 1e-9)


def impact(d=0.60, seed=5):
    """Low thud + a short dry grain, band-limited to 0.4-3.6 kHz. No hiss tail."""
    from scipy.signal import butter, sosfilt
    n = int(d * SR)
    t = np.arange(n) / SR
    thud = (np.sin(2 * np.pi * 58 * t) * np.exp(-t * 11) * 0.9
            + np.sin(2 * np.pi * 104 * t) * np.exp(-t * 16) * 0.30)
    grain = sosfilt(butter(2, [400, 3600], btype="band", fs=SR, output="sos"),
                    np.random.default_rng(seed).normal(0, 1, n))
    grain *= np.exp(-t * 30) * 0.18
    x = thud + grain
    return x / (np.max(np.abs(x)) + 1e-9)


def measure(path):
    r = subprocess.run([FFMPEG, "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    tp = re.findall(r"True peak:\s+(-?[\d.]+) dBTP", r) or re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    return I, (float(tp[-1]) if tp else None)


def write(mix, path):
    pk = float(np.max(np.abs(mix))) or 1.0
    if pk > 0.94:
        mix = mix * (0.94 / pk)
    sf.write(path, np.stack([mix, mix], 1), SR, subtype="PCM_24")


def main():
    wavs = []
    for rec in PLAN.TTS:
        mp3 = Path(rec["mp3"])
        wav = mp3.with_suffix(".wav")
        if not wav.exists() or wav.stat().st_mtime < mp3.stat().st_mtime:
            to_wav(mp3, wav)
        wavs.append(wav)

    n = int(round(DUR * SR))
    voice = np.zeros(n)
    for cut, wav in zip(PLAN.CUTS, wavs):
        x, sr = sf.read(wav)
        if sr != SR:
            raise SystemExit(f"sr {sr}")
        if x.ndim > 1:
            x = x.mean(1)
        s = int(cut["line_t0"] * SR)
        seg = x[: max(0, n - s)]
        voice[s:s + len(seg)] += seg
    act = np.abs(voice) > 3e-4
    vr = float(np.sqrt(np.mean(voice[act] ** 2))) if act.any() else 0.05
    vp = float(np.max(np.abs(voice))) or 0.5      # the voice's own loudest point
    rel_rms = lambda db: vr * 10 ** (db / 20.0)
    rel_pk = lambda db: vp * 10 ** (db / 20.0)

    mix = np.zeros(n)
    b = bed(n)
    mix += b / (np.sqrt(np.mean(b ** 2)) + 1e-9) * rel_rms(-29.0)

    for i, t0 in enumerate(PLAN.CUT_EDGES):
        w = whoosh(seed=21 + i)
        w = w / (np.sqrt(np.mean(w ** 2)) + 1e-9) * rel_rms(-30.0)
        s = int(max(0, (t0 - 0.22) * SR))
        mix[s:s + len(w)] += w[: max(0, n - s)]

    for i, t0 in enumerate(PLAN.IMPACTS):
        h = impact(seed=31 + i)
        h = h / (np.max(np.abs(h)) + 1e-9) * rel_pk(-24.0)      # peak, not RMS
        s = int(max(0, (t0 - 0.01) * SR))
        mix[s:s + len(h)] += h[: max(0, n - s)]

    mix = mix + voice
    # tail fade, matching the picture
    k = int(0.42 * SR)
    mix[-k:] *= np.linspace(1, 0, k) ** 1.4

    for _ in range(5):
        write(mix, OUT / "mix.wav")
        I, tp = measure(OUT / "mix.wav")
        if abs(I + 14.5) <= 0.08:
            break
        mix = mix * 10 ** ((-14.5 - I) / 20)
        pk = float(np.max(np.abs(mix)))
        if pk > 0.87:
            mix = np.clip(mix, -0.87, 0.87)
    write(mix, OUT / "mix.wav")
    I, tp = measure(OUT / "mix.wav")

    rep = dict(voice="en-US-BrianNeural", rate="+0%", total_s=DUR,
               line_starts=[c["line_t0"] for c in PLAN.CUTS],
               speech_s=round(sum(c["speech_end"] - c["line_t0"] for c in PLAN.CUTS), 2),
               impacts=PLAN.IMPACTS, cut_edges=PLAN.CUT_EDGES,
               gains=dict(voice_db=0.0, bed_db=-29.0, whoosh_db=-30.0,
                          impact_peak_db=-24.0, impact_vs='voice true peak',
                          voice_rms_dbfs=round(20 * math.log10(vr), 1),
                          voice_peak_dbfs=round(20 * math.log10(vp), 1)),
               lufs=round(I, 2), true_peak=tp,
               note="bed = 55/82.5 Hz drone + 62 Hz two-beat pulse + 110-600/900-2600 Hz air; "
                    "impact = 58/104 Hz thud + 0.4-3.6 kHz dry grain, peak -24 dBFS vs voice")
    (OUT / "mix_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(json.dumps(rep, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
