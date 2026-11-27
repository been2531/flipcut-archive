#!/usr/bin/env python3
"""Build the per-playlist audio bank: 3 playlists x 4 beds + 6 SFX, all synthesised here.

Why synthesised: the licence has to be ours. The archive already ships
`modules/bgm.py` (two CC0 documentary beds built from sine/noise) and
`modules/narrate._sfx_bank` (procedural whoosh/thud). This bank adds twelve beds
and eighteen one-shots that do not repeat those: different tempi, keys, and
instrument recipes per playlist, so a biblical cut never sounds like a war cut.

Loudness
  beds  -> -23.0 LUFS integrated (bed reference; `modules.narrate` then places the
           bed -22 dB under the voice, and the final mix lands at -14.5 LUFS)
  sfx   -> true peak -6 dBFS (impacts are transient; LUFS on a 0.4 s hit is not a
           meaningful level), with the measured LUFS kept in the manifest

Every bed is written as an exact loop: tonal parts close on integer cycles, LFO
periods divide the loop, and the noisy tail is crossfaded into the head (the same
trick as modules/bgm.py). `seam_step` in the manifest reports the sample-level
discontinuity at the loop point relative to peak.

    python3 audio_bank/build_audio_bank.py            # build + measure everything
    python3 audio_bank/build_audio_bank.py --only biblical
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
SR = 48000
FFMPEG = "/workspace/bin/ffmpeg" if Path("/workspace/bin/ffmpeg").exists() else "ffmpeg"

# ------------------------------------------------------------------ primitives


def t_axis(n):
    return np.arange(n) / SR


def env_ad(n, a=0.005, d=0.3, curve=6.0):
    a_n = max(1, int(a * SR))
    e = np.ones(n)
    e[:a_n] = np.linspace(0, 1, a_n)
    tail = np.exp(-np.linspace(0, curve, n))
    return e * (0.35 + 0.65 * tail) if d <= 0 else e * tail


def one_pole_lp(x, coeff=0.05):
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):          # cheap but O(n); arrays here are <= 1e6
        acc += coeff * (v - acc)
        y[i] = acc
    return y


def lp_ma(x, k):
    if k <= 1:
        return x
    return np.convolve(x, np.ones(k) / k, "same")


def band_noise(n, lo, hi, seed, smooth=1):
    from scipy.signal import butter, sosfilt
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n)
    sos = butter(4, [lo / (SR / 2), hi / (SR / 2)], btype="band", output="sos")
    y = sosfilt(sos, x)
    if smooth > 1:
        y = lp_ma(y, smooth)
    return y / (np.max(np.abs(y)) + 1e-9)


def pluck(freq, dur, seed, decay=0.996, bright=0.5):
    """Karplus-Strong plucked string."""
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    N = max(2, int(SR / freq))
    buf = rng.normal(0, 1, N)
    buf = lp_ma(buf, max(1, int((1 - bright) * 6)))
    out = np.zeros(n)
    for i in range(n):
        v = buf[i % N]
        out[i] = v
        buf[i % N] = decay * 0.5 * (buf[i % N] + buf[(i + 1) % N])
    return out


def bell(freq, dur, seed=0, partials=((1, 1.0), (2.76, 0.5), (5.4, 0.25), (8.9, 0.12))):
    t = t_axis(int(dur * SR))
    out = np.zeros_like(t)
    for mul, amp in partials:
        out += amp * np.sin(2 * np.pi * freq * mul * t) * np.exp(-t * (3.0 + mul))
    return out / (np.max(np.abs(out)) + 1e-9)


def drum(freq0, freq1, dur, seed, noise=0.25, click=True):
    rng = np.random.default_rng(seed)
    t = t_axis(int(dur * SR))
    f = np.linspace(freq0, freq1, len(t))
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7.0)
    out = body
    if noise:
        out = out + noise * band_noise(len(t), 80, 1800, seed) * np.exp(-t * 25)
    if click:
        out = out + 0.15 * rng.normal(0, 1, len(t)) * np.exp(-t * 120)
    return out / (np.max(np.abs(out)) + 1e-9)


def add(buf, sig, at_s, gain=1.0):
    i = int(at_s * SR)
    if i >= len(buf):
        return buf
    n = min(len(sig), len(buf) - i)
    buf[i:i + n] += gain * sig[:n]
    return buf


def seamless(x, loop_n, fade_n):
    """Wrap the tail of x (length loop_n+fade_n) into the head with an equal-power fade."""
    if fade_n <= 0 or len(x) < loop_n + fade_n:
        return x[:loop_n]
    w = np.sqrt(np.linspace(0, 1, fade_n))
    head = x[:fade_n] * w + x[loop_n:loop_n + fade_n] * np.sqrt(np.maximum(0, 1 - w ** 2))
    return np.concatenate([head, x[fade_n:loop_n]])


def lowpass(x, fc=7500.0, order=2):
    from scipy.signal import butter, sosfilt
    sos = butter(order, fc / (SR / 2), btype="low", output="sos")
    return sosfilt(sos, x)


def finish(x, peak_db=-6.0, tame=True):
    if tame:
        # the owner's standing note: a bright broadband top reads as static (치지직).
        # Filter with the tail wrapped to the head so the loop point stays closed.
        wrap = min(len(x), 4096)
        y = lowpass(np.concatenate([x[-wrap:], x]), 7500.0)[wrap:]
        x = 0.65 * y + 0.35 * x
    x = x - np.mean(x)
    x = np.tanh(x * 1.4) / math.tanh(1.4)
    return x * (10 ** (peak_db / 20) / (np.max(np.abs(x)) + 1e-12))


def stereo(x, haas_ms=0.0):
    if haas_ms <= 0:
        return np.stack([x, x], 1)
    d = int(SR * haas_ms / 1000)
    return np.stack([x, np.roll(x, d)], 1)


def loop_len(beats, bpm):
    return beats * 60.0 / bpm


# ------------------------------------------------------------------ beds
def bed_bib_lyre(loop=10.0):
    """Dorian lyre ostinato, 72 BPM, frame drum on 1 and 4."""
    n = int((loop + 0.05) * SR)
    out = np.zeros(n)
    root = 146.83                       # D3
    scale = [0, 2, 3, 5, 7, 9, 10]      # Dorian
    pattern = [0, 2, 4, 3, 2, 0, -1, 0]
    step = 60.0 / 72 / 2                # eighth notes
    for i in range(int(loop / step)):
        deg = pattern[i % len(pattern)]
        f = root * 2 ** ((scale[deg % 7] + 12 * (deg // 7)) / 12)
        add(out, pluck(f, 1.6, seed=100 + i, decay=0.995, bright=0.6), i * step, 0.30)
    # low drone D2 with a fifth, closing on the loop
    tt = t_axis(n)
    out += 0.22 * np.sin(2 * np.pi * 73.42 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * tt / loop))
    out += 0.10 * np.sin(2 * np.pi * 110.0 * tt)
    # frame drum
    beat = 60.0 / 72
    for b in range(int(loop / beat)):
        acc = 1.0 if b % 4 == 0 else 0.45
        add(out, drum(70, 46, 0.5, seed=200 + b, noise=0.18), b * beat, 0.55 * acc)
    out += 0.05 * band_noise(n, 400, 3000, 7) * (0.5 + 0.5 * np.sin(2 * np.pi * tt / loop))
    return seamless(finish(out), int(loop * SR), int(0.05 * SR))


def bed_bib_wind(loop=16.0):
    """Desert wind, no rhythm: band noise swells + distant bell + low drone."""
    n = int((loop + 0.2) * SR)
    tt = t_axis(n)
    out = 0.55 * band_noise(n, 120, 1400, 11) * (0.45 + 0.35 * np.sin(2 * np.pi * tt / loop)
                                                 + 0.2 * np.sin(2 * np.pi * 2 * tt / loop + 1))
    out += 0.30 * np.sin(2 * np.pi * 55.0 * tt) * (0.7 + 0.3 * np.sin(2 * np.pi * tt / loop))
    out += 0.12 * np.sin(2 * np.pi * 82.41 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 2 * tt / loop + 0.7))
    add(out, bell(440.0, 3.0), loop * 0.35, 0.18)
    add(out, bell(660.0, 3.0), loop * 0.78, 0.12)
    return seamless(finish(out), int(loop * SR), int(0.2 * SR))


def bed_bib_temple(loop=12.0):
    """Temple sub-drone with a slow overtone shimmer (60 BPM heart)."""
    n = int((loop + 0.1) * SR)
    tt = t_axis(n)
    out = np.zeros(n)
    for mul, amp in ((1, 1.0), (1.5, 0.35), (2, 0.22), (3, 0.10)):
        out += amp * np.sin(2 * np.pi * 58.27 * mul * tt + mul)
    out *= 0.35 + 0.15 * np.sin(2 * np.pi * tt / loop)
    # shimmer: high partials that breathe
    out += 0.07 * np.sin(2 * np.pi * 466.16 * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * 2 * tt / loop))
    out += 0.05 * np.sin(2 * np.pi * 698.46 * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * tt / loop + 2))
    beat = 1.0
    for b in range(int(loop)):
        add(out, drum(52, 38, 1.2, seed=300 + b, noise=0.06, click=False), b * beat, 0.5)
    return seamless(finish(out), int(loop * SR), int(0.1 * SR))


def bed_bib_march(loop=10.0):
    """Dust march, 96 BPM: low tom + shuffle grain + low drone."""
    n = int((loop + 0.05) * SR)
    out = np.zeros(n)
    beat = 60.0 / 96
    for b in range(int(loop / beat)):
        add(out, drum(90, 55, 0.4, seed=400 + b, noise=0.35), b * beat, 0.7 if b % 2 == 0 else 0.4)
        if b % 4 == 2:
            add(out, drum(180, 120, 0.18, seed=500 + b, noise=0.5), b * beat + beat / 2, 0.25)
    tt = t_axis(n)
    out += 0.18 * np.sin(2 * np.pi * 65.41 * tt) * (0.7 + 0.3 * np.sin(2 * np.pi * tt / loop))
    out += 0.08 * band_noise(n, 2000, 6000, 13) * (0.3 + 0.3 * np.sin(2 * np.pi * 4 * tt / loop))
    return seamless(finish(out), int(loop * SR), int(0.05 * SR))


def bed_his_drum(bpm=78, loop=None, root=49.0, seed0=600):
    """Deep war drum + sub, matching the measured territory-timelapse tempo."""
    loop = loop or loop_len(16, bpm)
    n = int((loop + 0.05) * SR)
    out = np.zeros(n)
    beat = 60.0 / bpm
    for b in range(16):
        acc = 1.0 if b % 4 == 0 else (0.7 if b % 2 == 0 else 0.45)
        add(out, drum(64, 40, 0.75, seed=seed0 + b, noise=0.2, click=b % 4 == 0), b * beat, 0.8 * acc)
        if b % 4 == 2:
            add(out, drum(120, 80, 0.2, seed=seed0 + 50 + b, noise=0.4), b * beat + beat / 2, 0.22)
    tt = t_axis(n)
    out += 0.20 * np.sin(2 * np.pi * root * tt) * (0.75 + 0.25 * np.sin(2 * np.pi * tt / loop))
    out += 0.06 * band_noise(n, 150, 900, seed0 + 9) * (0.5 + 0.5 * np.sin(2 * np.pi * 2 * tt / loop))
    return seamless(finish(out), int(loop * SR), int(0.05 * SR)), loop


def bed_his_steel(loop=16.0):
    """Cold metallic resonance + a saw pad a minor third apart."""
    n = int((loop + 0.2) * SR)
    tt = t_axis(n)
    out = 0.30 * np.sin(2 * np.pi * 43.65 * tt)
    out += 0.10 * np.sin(2 * np.pi * 87.31 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * tt / loop))
    # metallic ring: inharmonic partials excited twice per loop
    for k, (f, a) in enumerate(((329.6, 0.10), (493.9, 0.07), (740.0, 0.05))):
        out += a * np.sin(2 * np.pi * f * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * (k + 1) * tt / loop))
    # bowed pad: soft saw via summed sines
    for f, a in ((110.0, 0.10), (130.81, 0.08), (164.81, 0.05)):
        out += a * sum(np.sin(2 * np.pi * f * h * tt) / h for h in range(1, 6))
    out += 0.04 * band_noise(n, 800, 4000, 21) * (0.5 + 0.5 * np.sin(2 * np.pi * 3 * tt / loop))
    return seamless(finish(out), int(loop * SR), int(0.2 * SR))


def bed_his_ticks(loop=8.0):
    """Clock ticks over a sub drone: tension without melody."""
    n = int((loop + 0.05) * SR)
    out = np.zeros(n)
    tt = t_axis(n)
    out += 0.22 * np.sin(2 * np.pi * 46.25 * tt) * (0.7 + 0.3 * np.sin(2 * np.pi * tt / loop))
    for i in range(16):
        at = i * 0.5
        tick = bell(2400 + (i % 2) * 400, 0.08, partials=((1, 1), (2.1, 0.4)))
        add(out, tick, at, 0.10 if i % 2 else 0.16)
    out += 0.05 * band_noise(n, 900, 3500, 31) * (0.5 + 0.5 * np.sin(2 * np.pi * 2 * tt / loop))
    return seamless(finish(out), int(loop * SR), int(0.05 * SR))


def bed_mod_pulse(loop=None, bpm=130):
    """News pulse: four-on-the-floor kick, offbeat tick, rising pad."""
    loop = loop or loop_len(16, bpm)
    n = int((loop + 0.05) * SR)
    out = np.zeros(n)
    beat = 60.0 / bpm
    for b in range(16):
        add(out, drum(95, 48, 0.35, seed=700 + b, noise=0.12, click=False), b * beat, 0.85)
        if b % 2 == 1:
            add(out, bell(2400, 0.06, partials=((1, 1),)), b * beat, 0.10)
    tt = t_axis(n)
    for f, a in ((55.0, 0.20), (82.41, 0.08), (110.0, 0.06)):
        out += a * np.sin(2 * np.pi * f * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 2 * tt / loop))
    out += 0.06 * band_noise(n, 1500, 5000, 41) * (0.4 + 0.4 * np.sin(2 * np.pi * 4 * tt / loop))
    return seamless(finish(out), int(loop * SR), int(0.05 * SR)), loop


def bed_mod_data(loop=8.0):
    """Digital ticks + soft sub: briefing underlay, no melody."""
    n = int((loop + 0.05) * SR)
    out = np.zeros(n)
    tt = t_axis(n)
    out += 0.20 * np.sin(2 * np.pi * 51.91 * tt)
    rng = np.random.default_rng(51)
    for i in range(32):
        at = i * 0.25 + (0.02 if i % 3 == 0 else 0)
        f = float(rng.choice([1800, 2400, 3000, 3400]))
        add(out, bell(f, 0.05, partials=((1, 1),)), at, 0.05 if i % 4 else 0.09)
    out += 0.05 * band_noise(n, 300, 1200, 61) * (0.5 + 0.5 * np.sin(2 * np.pi * tt / loop))
    return seamless(finish(out), int(loop * SR), int(0.05 * SR))


def bed_mod_omen(loop=16.0):
    """Low ominous drone with a slow riser — for map-wide briefing shots."""
    n = int((loop + 0.2) * SR)
    tt = t_axis(n)
    out = 0.30 * np.sin(2 * np.pi * 41.2 * tt) * (0.8 + 0.2 * np.sin(2 * np.pi * tt / loop))
    out += 0.12 * np.sin(2 * np.pi * 61.74 * tt + 0.5)
    out += 0.06 * np.sin(2 * np.pi * 92.5 * tt) * (0.5 + 0.5 * np.sin(2 * np.pi * 2 * tt / loop))
    # slow riser: band noise whose centre climbs and falls once per loop
    from scipy.signal import butter, sosfilt
    rng = np.random.default_rng(71)
    x = rng.normal(0, 1, n)
    out += 0.10 * lp_ma(x, 24) * (0.4 + 0.6 * np.sin(2 * np.pi * tt / loop - math.pi / 2) ** 2)
    sos = butter(2, [200 / (SR / 2), 1200 / (SR / 2)], btype="band", output="sos")
    out += 0.05 * sosfilt(sos, x) * (0.5 + 0.5 * np.sin(2 * np.pi * 2 * tt / loop))
    return seamless(finish(out), int(loop * SR), int(0.2 * SR))


def bed_mod_engine(loop=12.0):
    """Ship/engine hum + sonar-ish swell."""
    n = int((loop + 0.2) * SR)
    tt = t_axis(n)
    out = 0.28 * np.sin(2 * np.pi * 38.0 * tt)
    for h in (2, 3, 5):
        out += 0.08 / h * np.sin(2 * np.pi * 38.0 * h * tt + h)
    out *= 0.85 + 0.15 * np.sin(2 * np.pi * 6 * tt / loop)
    out += 0.05 * band_noise(n, 100, 600, 81) * (0.6 + 0.4 * np.sin(2 * np.pi * tt / loop))
    add(out, bell(880, 2.5, partials=((1, 1), (1.5, 0.3))), loop * 0.55, 0.10)
    return seamless(finish(out), int(loop * SR), int(0.2 * SR))


# ------------------------------------------------------------------ sfx
def sfx(kind: str, seed: int = 0):
    rng = np.random.default_rng(seed)
    if kind == "shofar":
        d = 2.2; t = t_axis(int(d * SR))
        f = 196 * (1 + 0.06 * np.sin(2 * np.pi * 0.8 * t))
        tone = sum(np.sin(2 * np.pi * np.cumsum(f) / SR * h) / h ** 1.6 for h in range(1, 8))
        breath = band_noise(len(t), 300, 2500, seed) * 0.25
        e = np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.6)
        x = (tone + breath) * e
    elif kind == "stone_stamp":
        d = 0.7; t = t_axis(int(d * SR))
        x = drum(120, 60, d, seed, noise=0.5) + 0.5 * band_noise(len(t), 1500, 5000, seed) * np.exp(-t * 60)
    elif kind == "scroll":
        d = 1.1; t = t_axis(int(d * SR))
        x = band_noise(len(t), 800, 6000, seed) * (np.sin(np.pi * t / d) ** 2) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t))
    elif kind == "crowd":
        d = 3.0; t = t_axis(int(d * SR))
        x = band_noise(len(t), 200, 1800, seed) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * t))
        x *= np.minimum(1, t / 0.5) * np.minimum(1, (d - t) / 0.8)
    elif kind == "arrow":
        d = 0.5; t = t_axis(int(d * SR))
        f = np.linspace(2400, 600, len(t))
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12) + 0.4 * band_noise(len(t), 1000, 6000, seed) * np.exp(-t * 20)
    elif kind == "water_drop":
        d = 0.5; t = t_axis(int(d * SR))
        x = np.sin(2 * np.pi * np.cumsum(np.linspace(1200, 300, len(t))) / SR) * np.exp(-t * 18)
    elif kind == "war_thud":
        d = 1.0; t = t_axis(int(d * SR))
        x = drum(70, 32, d, seed, noise=0.35) + 0.2 * band_noise(len(t), 40, 300, seed) * np.exp(-t * 6)
    elif kind == "metal_clash":
        d = 0.9; t = t_axis(int(d * SR))
        x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * r) for f, r in ((1850, 12), (2730, 16), (3910, 22)))
        x += 0.5 * band_noise(len(t), 2000, 9000, seed) * np.exp(-t * 30)
    elif kind == "cannon":
        d = 2.0; t = t_axis(int(d * SR))
        x = drum(60, 24, d, seed, noise=0.6) + 0.6 * lp_ma(rng.normal(0, 1, len(t)), 12) * np.exp(-t * 3.5)
    elif kind == "radio_click":
        d = 0.25; t = t_axis(int(d * SR))
        x = band_noise(len(t), 1200, 7000, seed) * (np.sin(2 * np.pi * 30 * t) > 0) * np.exp(-t * 8)
    elif kind == "alarm":
        d = 1.2; t = t_axis(int(d * SR))
        x = (np.sin(2 * np.pi * 880 * t) + 0.5 * np.sin(2 * np.pi * 1320 * t)) * ((t * 2) % 1 < 0.5)
        x *= np.minimum(1, (d - t) / 0.1)
    elif kind == "fabric":
        d = 0.6; t = t_axis(int(d * SR))
        x = band_noise(len(t), 1500, 9000, seed) * np.exp(-t * 9) * np.linspace(1, 0.2, len(t))
    elif kind == "sonar":
        d = 2.6; t = t_axis(int(d * SR))
        x = np.sin(2 * np.pi * 1180 * t) * np.exp(-t * 3.2) + 0.3 * np.sin(2 * np.pi * 590 * t) * np.exp(-t * 2.0)
    elif kind == "data_blip":
        d = 0.3; t = t_axis(int(d * SR))
        f = 900 + 1400 * (t / d)
        x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22)
    elif kind == "beep":
        d = 0.45; t = t_axis(int(d * SR))
        x = np.sin(2 * np.pi * 1560 * t) * (np.exp(-t * 10)) + 0.3 * np.sin(2 * np.pi * 780 * t) * np.exp(-t * 8)
    elif kind == "stamp_thud":
        d = 0.6; t = t_axis(int(d * SR))
        x = drum(140, 70, d, seed, noise=0.45) + 0.3 * band_noise(len(t), 3000, 8000, seed) * np.exp(-t * 80)
    elif kind == "heli":
        d = 1.6; t = t_axis(int(d * SR))
        x = np.sin(2 * np.pi * 26 * t) * 0.8 + 0.3 * band_noise(len(t), 100, 800, seed)
        x *= 0.5 + 0.5 * np.sin(2 * np.pi * 13 * t)
        x *= np.minimum(1, t / 0.2) * np.minimum(1, (d - t) / 0.3)
    elif kind == "glitch":
        d = 0.5; t = t_axis(int(d * SR))
        x = band_noise(len(t), 2000, 12000, seed) * (rng.integers(0, 2, len(t)) * 0.7 + 0.3) * np.exp(-t * 6)
    else:
        raise KeyError(kind)
    return finish(x, peak_db=-6.0)


# ------------------------------------------------------------------ specs
BEDS = [
    ("bib_lyre_dorian_72", "biblical", 72, "Dorian lyre ostinato + frame drum", bed_bib_lyre),
    ("bib_desert_wind_16", "biblical", None, "desert wind + distant bells (ambient)", bed_bib_wind),
    ("bib_temple_sub_60", "biblical", 60, "temple sub-drone, 60 BPM heart", bed_bib_temple),
    ("bib_march_dust_96", "biblical", 96, "dust march, low tom + grain", bed_bib_march),
    ("his_drum_78", "historical_war", 78, "deep war drum 78 BPM (matches measured territory refs)", bed_his_drum),
    ("his_drum_113", "historical_war", 113, "deep war drum 113 BPM", lambda: bed_his_drum(bpm=113, root=58.27, seed0=900)),
    ("his_steel_drone_16", "historical_war", None, "cold metallic drone + bowed pad", bed_his_steel),
    ("his_ticks_8", "historical_war", None, "clock ticks over sub drone", bed_his_ticks),
    ("mod_pulse_130", "modern_geo", 130, "news pulse, four-on-the-floor", bed_mod_pulse),
    ("mod_data_ticks_8", "modern_geo", None, "digital ticks + soft sub", bed_mod_data),
    ("mod_omen_16", "modern_geo", None, "ominous low drone with slow riser", bed_mod_omen),
    ("mod_engine_12", "modern_geo", None, "ship engine hum + sonar swell", bed_mod_engine),
]

SFX = [
    ("bib_shofar", "biblical", "shofar", "ram's horn blast (2.2 s)"),
    ("bib_stone_stamp", "biblical", "stone_stamp", "stone stamp / seal press"),
    ("bib_scroll", "biblical", "scroll", "scroll unroll (band-limited paper)"),
    ("bib_crowd", "biblical", "crowd", "crowd murmur (3 s)"),
    ("bib_arrow", "biblical", "arrow", "arrow release whoosh"),
    ("bib_water_drop", "biblical", "water_drop", "water drop (oasis)"),
    ("his_thud", "historical_war", "war_thud", "low war-drum impact"),
    ("his_metal_clash", "historical_war", "metal_clash", "steel clash"),
    ("his_cannon", "historical_war", "cannon", "cannon boom + noise tail"),
    ("his_radio_click", "historical_war", "radio_click", "field-radio click"),
    ("his_alarm", "historical_war", "alarm", "two-tone alert (siren-free)"),
    ("his_fabric", "historical_war", "fabric", "flag/coat fabric flap"),
    ("mod_sonar", "modern_geo", "sonar", "sonar ping"),
    ("mod_data_blip", "modern_geo", "data_blip", "data blip (rising chirp)"),
    ("mod_beep", "modern_geo", "beep", "UI beep"),
    ("mod_stamp_thud", "modern_geo", "stamp_thud", "briefing stamp thud"),
    ("mod_heli", "modern_geo", "heli", "helicopter rotor thump"),
    ("mod_glitch", "modern_geo", "glitch", "digital glitch burst"),
]

TARGET_BED_LUFS = -23.0
TARGET_SFX_PEAK_DB = -6.0


# ------------------------------------------------------------------ loudness
def measure(path: Path):
    out = subprocess.run(
        [FFMPEG, "-hide_banner", "-nostats", "-i", str(path), "-af",
         "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", out, re.S)
    if not m:
        return None
    d = json.loads(m.group(0))
    return {"i": float(d["input_i"]), "tp": float(d["input_tp"]),
            "lra": float(d["input_lra"]), "thresh": float(d["input_thresh"])}


def normalise_lufs(path: Path, target: float, tol=0.25, passes=3):
    info = measure(path)
    if info is None:
        return None
    for _ in range(passes):
        err = target - info["i"]
        if abs(err) <= tol:
            break
        gain = err
        tmp = path.with_suffix(".tmp.wav")
        subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(path), "-af", f"volume={gain:.2f}dB",
                        "-c:a", "pcm_s24le", str(tmp)], check=True)
        tmp.replace(path)
        info = measure(path)
    return info


def normalise_peak(path: Path, target_db: float, tol=0.15):
    info = measure(path)
    if info is None:
        return None
    err = target_db - info["tp"]
    if abs(err) > tol:
        tmp = path.with_suffix(".tmp.wav")
        subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(path), "-af", f"volume={err:.2f}dB",
                        "-c:a", "pcm_s24le", str(tmp)], check=True)
        tmp.replace(path)
        info = measure(path)
    return info


def seam_step(path: Path):
    x, _ = sf.read(str(path), always_2d=True)
    d = abs(float(x[0, 0] - x[-1, 0]))
    peak = float(np.max(np.abs(x))) + 1e-12
    return round(d / peak, 5)


# ------------------------------------------------------------------ main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=None, help="biblical | historical_war | modern_geo")
    ap.add_argument("--no-measure", action="store_true")
    args = ap.parse_args(argv)

    beds_dir = HERE / "beds"
    sfx_dir = HERE / "sfx"
    beds_dir.mkdir(exist_ok=True)
    sfx_dir.mkdir(exist_ok=True)

    manifest = {"licence": "CC0-1.0 (original synthesis — sine/noise primitives, no samples)",
                "attribution": "None required (own work)",
                "sample_rate": SR, "channels": 2,
                "bed_target_lufs": TARGET_BED_LUFS,
                "sfx_target_true_peak_dbfs": TARGET_SFX_PEAK_DB,
                "loudness_note": "Beds are integrated-LUFS normalised; one-shots are true-peak "
                                 "normalised because LUFS of a 0.4 s transient is meaningless. "
                                 "The final cut still goes through modules.narrate (mix -> -14.5 LUFS).",
                "beds": [], "sfx": []}

    for name, playlist, bpm, desc, fn in BEDS:
        if args.only and playlist != args.only:
            continue
        r = fn()
        if isinstance(r, tuple):
            x, loop = r
        else:
            x, loop = r, None
        path = beds_dir / f"{name}.wav"
        sf.write(str(path), stereo(x, haas_ms=12.0), SR, subtype="PCM_24")
        info = None if args.no_measure else normalise_lufs(path, TARGET_BED_LUFS)
        manifest["beds"].append({
            "id": name, "playlist": playlist, "kind": "bed",
            "file": str(path.relative_to(HERE.parent)),
            "bpm": bpm, "loop_seconds": round(loop if loop else len(x) / SR, 4),
            "recipe": desc,
            "lufs": round(info["i"], 2) if info else None,
            "true_peak_dbfs": round(info["tp"], 2) if info else None,
            "seam_step": seam_step(path),
            "seed": "deterministic",
        })
        print(f"  bed {name:<22} {round(len(x)/SR,2):>5}s  LUFS "
              f"{manifest['beds'][-1]['lufs']}  seam {manifest['beds'][-1]['seam_step']}")

    for name, playlist, kind, desc in SFX:
        if args.only and playlist != args.only:
            continue
        x = sfx(kind, seed=abs(hash(name)) % 10000)
        path = sfx_dir / f"{name}.wav"
        sf.write(str(path), stereo(x), SR, subtype="PCM_24")
        info = None if args.no_measure else normalise_peak(path, TARGET_SFX_PEAK_DB)
        manifest["sfx"].append({
            "id": name, "playlist": playlist, "kind": "sfx", "recipe_kind": kind,
            "file": str(path.relative_to(HERE.parent)),
            "seconds": round(len(x) / SR, 3),
            "lufs": round(info["i"], 2) if info else None,
            "true_peak_dbfs": round(info["tp"], 2) if info else None,
            "recipe": desc,
        })
        print(f"  sfx {name:<22} {len(x)/SR:>4.2f}s  peak "
              f"{manifest['sfx'][-1]['true_peak_dbfs']}  LUFS {manifest['sfx'][-1]['lufs']}")

    # merge with any earlier partial build
    mpath = HERE / "manifest.json"
    if mpath.exists() and args.only:
        old = json.loads(mpath.read_text(encoding="utf-8"))
        have = {b["id"] for b in manifest["beds"]}
        manifest["beds"] += [b for b in old.get("beds", []) if b["id"] not in have]
        have = {s["id"] for s in manifest["sfx"]}
        manifest["sfx"] += [s for s in old.get("sfx", []) if s["id"] not in have]
        manifest["beds"].sort(key=lambda b: b["id"])
        manifest["sfx"].sort(key=lambda s: s["id"])

    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"beds {len(manifest['beds'])}, sfx {len(manifest['sfx'])} -> {mpath}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
