#!/usr/bin/env python3
"""Narration (edge-tts) + transition SFX + low bed, landed on −14.5 LUFS.

Four lines, each landing inside its act. The whooshes are band-limited noise
sweeps (no broadband hiss: the owner's note on an earlier prototype was
"치지직 소리가 너무 큼"), the impacts are a low thud plus a short paper grain.

    python3 flag_audio.py             # writes anim_flag/audio/mix.wav + report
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

HERE = Path(__file__).resolve().parent
OUT = HERE / "anim_flag" / "audio"
OUT.mkdir(parents=True, exist_ok=True)
SR = 48000
DUR = 28.0
FFMPEG = "/workspace/bin/ffmpeg"
FFPROBE = "/workspace/bin/ffprobe"
VOICE = "en-US-GuyNeural"
RATE = "-2%"

LINES = [
    "1795. The third partition erases Poland from the map.",
    "A hundred and twenty-three years later, it returns.",
    "1939. Germany and the USSR divide it again.",
    "1945. The border moves west, and a fifth of the country is gone.",
]
STARTS = [0.78, 9.45, 17.02, 24.32]
TRANS = [6.00, 13.20, 20.80]
LANDS = [1.10, 9.40, 16.80, 24.20]


async def synth(i, text, path):
    import edge_tts
    c = edge_tts.Communicate(text, VOICE, rate=RATE)
    audio = b""
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
    path.write_bytes(audio)


def to_wav(src, dst):
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(src),
                    "-ac", "1", "-ar", str(SR), str(dst)], check=True)


def dur(path):
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return float(sf.info(str(path)).duration)


def band_noise(n, lo, hi, seed):
    from scipy.signal import butter, sosfilt
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n)
    sos = butter(2, [lo, hi], btype="band", fs=SR, output="sos")
    return sosfilt(sos, x)


def whoosh(d=0.85, seed=3):
    """Rising-then-falling band sweep, soft edges, no hiss above 5 kHz."""
    from scipy.signal import butter, sosfilt
    n = int(d * SR)
    t = np.arange(n) / SR
    base = np.random.default_rng(seed).normal(0, 1, n)
    # sweep a band-pass centre by mixing two filtered layers
    out = np.zeros(n)
    for lo, hi, amp in ((180, 900, 1.0), (500, 2200, 0.55), (1200, 4200, 0.22)):
        sos = butter(2, [lo, hi], btype="band", fs=SR, output="sos")
        out += sosfilt(sos, base) * amp
    env = np.minimum(1.0, t / (0.18 * d)) * np.minimum(1.0, (d - t) / (0.35 * d))
    env = env ** 1.6
    return out * env / (np.sqrt(np.mean(out ** 2)) + 1e-9)


def swell(d, seed=9):
    """Low band-limited air under a whole transition, so the map never goes mute."""
    from scipy.signal import butter, sosfilt
    n = int(d * SR)
    t = np.arange(n) / SR
    base = np.random.default_rng(seed).normal(0, 1, n)
    out = np.zeros(n)
    for lo, hi, amp in ((160, 620, 1.0), (600, 1600, 0.35)):
        sos = butter(2, [lo, hi], btype="band", fs=SR, output="sos")
        out += sosfilt(sos, base) * amp
    env = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.4
    return out * env / (np.sqrt(np.mean(out ** 2)) + 1e-9)


def impact(d=0.55, seed=5):
    t = np.arange(int(d * SR)) / SR
    thud = (np.sin(2 * np.pi * 58 * t) * np.exp(-t * 9) * 0.9
            + np.sin(2 * np.pi * 104 * t) * np.exp(-t * 14) * 0.35)
    grain = band_noise(len(t), 900, 3800, seed) * np.exp(-t * 26) * 0.30
    return (thud + grain) / (np.sqrt(np.mean((thud + grain) ** 2)) + 1e-9)


def bed(n, seed=11):
    """A quiet room tone under everything: 55 Hz + two soft air bands."""
    t = np.arange(n) / SR
    x = 0.5 * np.sin(2 * np.pi * 55 * t) + 0.22 * np.sin(2 * np.pi * 82.5 * t + 0.7)
    x += band_noise(n, 120, 700, seed) * 0.25
    x *= 0.75 + 0.25 * np.sin(2 * np.pi * t / 14.0)
    return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)


def measure(path):
    r = subprocess.run([FFMPEG, "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    tp = re.findall(r"True peak:\s+(-?[\d.]+) dBTP", r) or re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    return I, (float(tp[-1]) if tp else None)


def write(mix, path):
    peak = float(np.max(np.abs(mix))) or 1.0
    if peak > 0.92:
        mix = mix * (0.92 / peak)
    sf.write(path, np.stack([mix, mix], 1), SR, subtype="PCM_24")


def main():
    paths = []
    for i, text in enumerate(LINES):
        mp3 = OUT / f"line{i}.mp3"
        asyncio.run(synth(i, text, mp3))
        wav = OUT / f"line{i}.wav"
        to_wav(mp3, wav)
        paths.append(wav)
        print(i, "dur", round(dur(mp3), 2), "|", text)
    if any(dur(p) <= 0.3 for p in paths):
        raise SystemExit("synthesis failed")

    mix = np.zeros(int(DUR * SR))
    voice = np.zeros_like(mix)
    for i, p in enumerate(paths):
        x, sr = sf.read(p)
        if sr != SR:
            raise SystemExit(f"sr {sr}")
        if x.ndim > 1:
            x = x.mean(1)
        s = int(STARTS[i] * SR)
        voice[s:s + len(x)] += x[: max(0, len(mix) - s)]
    voice *= 1.0

    act = np.abs(voice) > 1e-4
    vr = float(np.sqrt(np.mean(voice[act] ** 2))) if act.any() else 0.05
    rel = lambda db: vr * 10 ** (db / 20)

    n = len(mix)
    b = bed(n)
    mix += b / (np.sqrt(np.mean(b ** 2))) * rel(-31.0)

    for i, (at, nxt) in enumerate(zip(TRANS + [DUR], TRANS[1:] + [DUR])):
        w = whoosh(seed=21 + i)
        w = w / (np.sqrt(np.mean(w ** 2))) * rel(-18.0)
        s = int((at - 0.30) * SR)
        mix[s:s + len(w)] += w[: max(0, len(mix) - s)]
    # a low swell spans each transition so no stretch of map is silent
    for i, tr in enumerate(((6.00, 9.40), (13.20, 16.80), (20.80, 24.20))):
        d = tr[1] - tr[0] + 0.5
        sw = swell(d, seed=41 + i)
        sw = sw / (np.sqrt(np.mean(sw ** 2))) * rel(-26.0)
        s = int((tr[0] - 0.25) * SR)
        mix[s:s + len(sw)] += sw[: max(0, len(mix) - s)]
    for i, at in enumerate(LANDS):
        h = impact(seed=31 + i)
        h = h / (np.sqrt(np.mean(h ** 2))) * rel(-15.5)
        s = int((at - 0.02) * SR)
        mix[s:s + len(h)] += h[: max(0, len(mix) - s)]

    mix = mix + voice
    # loudness to -14.5 LUFS, true peak under -1.5 dBFS
    for _ in range(5):
        write(mix, OUT / "mix.wav")
        I, tp = measure(OUT / "mix.wav")
        if abs(I + 14.4) <= 0.10:
            break
        mix *= 10 ** ((-14.4 - I) / 20)
        pk = float(np.max(np.abs(mix)))
        if pk > 0.84:
            mix = np.clip(mix, -0.84, 0.84)
    write(mix, OUT / "mix.wav")
    I, tp = measure(OUT / "mix.wav")

    # what the file actually holds, measured
    tail = 0.6
    fade = np.ones(n)
    k = int(tail * SR)
    fade[-k:] = np.linspace(1, 0, k) ** 1.5
    mix_f = mix * fade
    write(mix_f, OUT / "mix.wav")
    I2, tp2 = measure(OUT / "mix.wav")

    rep = dict(voice=VOICE, rate=RATE, lines=LINES, starts=STARTS,
               line_durs=[round(dur(p), 2) for p in paths],
               speech_s=round(sum(dur(p) for p in paths), 2),
               speech_ratio=round(sum(dur(p) for p in paths) / DUR, 3),
               trans=TRANS, lands=LANDS, lufs_before_fade=round(I, 2),
               true_peak_before_fade=tp, lufs=round(I2, 2), true_peak=tp2,
               total_s=DUR, sfx=dict(whoosh_db=-18.0, impact_db=-15.5, bed_db=-31.0, swell_db=-26.0),
               note="whoosh = 180-4200 Hz band layers, impact = 58/104 Hz thud + 0.9-3.8 kHz grain")
    (OUT / "mix_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(json.dumps(rep, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
