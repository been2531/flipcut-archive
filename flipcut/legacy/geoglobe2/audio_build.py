"""Narration + sound design for the GeoGlobeTales-style sample."""
from __future__ import annotations

import asyncio
import math
import os
import subprocess
import wave
from typing import Dict, List, Sequence, Tuple

import numpy as np
from scipy import signal

SR = 48000
OUT = "/workspace/work/geoglobe2/out"
TTS = f"{OUT}/tts"

VOICE = "ko-KR-InJoonNeural"

LINES = [
    ("l1", "세계에서 가장 긴 국경은 어디일까요?", "+0%", 0.62),
    ("l2", "미국과 캐나다 사이, 팔천팔백구십일 킬로미터.", "+6%", 3.72),
    ("l3", "지구 둘레의 약 사 분의 일. 그런데 이 국경에는 철조망도, 군대도 없습니다.", "+16%", 7.90),
    ("l4", "세계에서 가장 긴 비무장 국경입니다.", "+8%", 13.36),
    ("l5", "지도 위의 한 줄, 팔천팔백구십일 킬로미터.", "+13%", 16.05),
]

FF = subprocess.run(["python3", "-c", "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"],
                    capture_output=True, text=True).stdout.strip()


# ------------------------------------------------------------------ io
def tts(text: str, rate: str, path: str, voice: str = VOICE) -> None:
    import edge_tts

    async def go():
        c = edge_tts.Communicate(text, voice, rate=rate, pitch="-3Hz")
        await c.save(path)

    asyncio.run(go())


def load_mp3(path: str) -> np.ndarray:
    wav = path.replace(".mp3", ".wav")
    subprocess.run([FF, "-y", "-i", path, "-ar", str(SR), "-ac", "1", wav, "-loglevel", "error"],
                   check=True)
    with wave.open(wav, "rb") as fh:
        n = fh.getnframes()
        data = np.frombuffer(fh.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    return data


def trim_silence(x: np.ndarray, thresh: float = 0.006, pad: float = 0.04) -> np.ndarray:
    idx = np.where(np.abs(x) > thresh)[0]
    if not len(idx):
        return x
    a = max(0, idx[0] - int(pad * SR))
    b = min(len(x), idx[-1] + int(pad * SR))
    return x[a:b]


# ------------------------------------------------------------------ dsp helpers
def t_axis(dur: float) -> np.ndarray:
    return np.arange(int(dur * SR), dtype=np.float32) / SR


def env_ad(n: int, attack: float, decay: float, curve: float = 1.6) -> np.ndarray:
    t = np.arange(n, dtype=np.float32) / SR
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    d = np.exp(-np.maximum(t - attack, 0) / max(decay, 1e-4) * 1.0) ** curve
    return (a * d).astype(np.float32)


def bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    sos = signal.butter(order, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], btype="band", output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def lp(x: np.ndarray, f: float, order: int = 2) -> np.ndarray:
    sos = signal.butter(order, f / (SR / 2), btype="low", output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def sweep_bp(x: np.ndarray, f0: float, f1: float, q: float = 1.4, blocks: int = 96) -> np.ndarray:
    """Time-varying band pass by block-wise filtering + crossfade."""
    n = len(x)
    bs = max(64, n // blocks)
    out = np.zeros(n, np.float32)
    win = np.hanning(bs * 2).astype(np.float32)
    for i in range(0, n, bs):
        seg = x[max(0, i - bs // 2):i + bs * 2]
        frac = i / max(1, n - bs)
        fc = f0 * (f1 / f0) ** frac
        bw = max(60.0, fc / q)
        y = bp(seg, max(30.0, fc - bw / 2), min(SR / 2 - 500, fc + bw / 2))
        y = y[-bs:]
        if len(y) < bs:
            y = np.pad(y, (bs - len(y), 0))
        w = win[:bs] if len(win) >= bs else np.ones(bs, np.float32)
        out[i:i + bs] += y * w[:len(y)]
    peak = np.max(np.abs(out)) + 1e-6
    return (out / peak).astype(np.float32)


def reverb(x: np.ndarray, decay: float = 0.9, wet: float = 0.32, seed: int = 3) -> np.ndarray:
    n = int(decay * SR * 1.6)
    rng = np.random.default_rng(seed)
    ir = rng.normal(0, 1, n).astype(np.float32) * np.exp(-np.arange(n) / (decay * SR * 0.45))
    ir = lp(ir, 5200)
    ir /= np.max(np.abs(ir)) + 1e-6
    wetsig = signal.fftconvolve(x, ir)[:len(x)]
    wetsig /= (np.max(np.abs(wetsig)) + 1e-6)
    return (x * (1 - wet) + wetsig * wet * (np.max(np.abs(x)) + 1e-9)).astype(np.float32)


def add(buf: np.ndarray, sig: np.ndarray, at: float, gain: float = 1.0, pan: float = 0.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    n = min(len(sig), len(buf) - i)
    if n <= 0:
        return
    l = gain * (1 - max(0.0, pan) * 0.6)
    r = gain * (1 - max(0.0, -pan) * 0.6)
    buf[i:i + n, 0] += sig[:n] * l
    buf[i:i + n, 1] += sig[:n] * r


# ------------------------------------------------------------------ elements
def drone(dur: float) -> np.ndarray:
    t = t_axis(dur)
    x = (0.55 * np.sin(2 * np.pi * 41.2 * t) +
         0.35 * np.sin(2 * np.pi * 61.7 * t + 0.4) +
         0.22 * np.sin(2 * np.pi * 82.4 * t + 1.1) +
         0.10 * np.sin(2 * np.pi * 123.5 * t + 2.0))
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * 0.07 * t)
    x = x * lfo
    # air bed
    rng = np.random.default_rng(11)
    air = lp(rng.normal(0, 1, len(t)).astype(np.float32), 320)
    x = x + 0.35 * air / (np.max(np.abs(air)) + 1e-6)
    return x.astype(np.float32)


def riser(dur: float) -> np.ndarray:
    rng = np.random.default_rng(21)
    n = int(dur * SR)
    noise = rng.normal(0, 1, n).astype(np.float32)
    s = sweep_bp(noise, 260, 5200, q=1.1)
    t = np.arange(n, dtype=np.float32) / SR
    env = (t / dur) ** 1.7
    x = s * env
    # tonal rise
    f0, f1 = 110.0, 660.0
    ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (t / dur)) / SR
    x = x + 0.28 * np.sin(ph) * env ** 1.4
    return x.astype(np.float32) / (np.max(np.abs(x)) + 1e-6)


def impact(size: float = 1.0, seed: int = 31) -> np.ndarray:
    t = t_axis(1.9)
    sub = np.sin(2 * np.pi * np.cumsum(95 * np.exp(-t * 3.2) + 32) / SR)
    sub = sub * np.exp(-t * 2.4)
    rng = np.random.default_rng(seed)
    nz = rng.normal(0, 1, len(t)).astype(np.float32)
    nz = lp(nz, 2600) * np.exp(-t * 9.0)
    metal = (0.5 * np.sin(2 * np.pi * 317 * t) + 0.35 * np.sin(2 * np.pi * 511 * t + 1) +
             0.25 * np.sin(2 * np.pi * 887 * t + 2)) * np.exp(-t * 4.2)
    x = 1.0 * sub + 0.55 * nz + 0.10 * metal
    x = reverb(x, 0.7, 0.28, seed)
    x = x / (np.max(np.abs(x)) + 1e-6)
    return (x * np.exp(-t * 0.6)).astype(np.float32)


def whoosh(dur: float = 0.55, f0: float = 350, f1: float = 3200, seed: int = 41) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    noise = rng.normal(0, 1, n).astype(np.float32)
    x = sweep_bp(noise, f0, f1, q=1.6)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.4
    return (x * env).astype(np.float32)


def cloth(dur: float = 0.5, seed: int = 51) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    noise = rng.normal(0, 1, n).astype(np.float32)
    x = bp(noise, 700, 5200, 2)
    t = np.arange(n, dtype=np.float32) / SR
    env = np.exp(-t * 7.5) * (1 - np.exp(-t * 90))
    flutter = 1.0 + 0.35 * np.sin(2 * np.pi * 17 * t)
    return (x * env * flutter).astype(np.float32)


def electric(dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    hum = (np.sin(2 * np.pi * 60 * t) * 0.5 + np.sin(2 * np.pi * 120 * t) * 0.25 +
           np.sin(2 * np.pi * 181 * t) * 0.15)
    rng = np.random.default_rng(61)
    crackle = rng.normal(0, 1, n).astype(np.float32)
    crackle = bp(crackle, 1800, 7000)
    mask = (np.abs(crackle) > 2.4).astype(np.float32)
    crackle = crackle * mask * 0.5
    x = hum * 0.5 + crackle
    env = np.clip(t / 0.35, 0, 1) * np.clip((dur - t) / 0.4, 0, 1)
    return (x * env).astype(np.float32)


def chime(dur: float = 1.1, seed: int = 71) -> np.ndarray:
    t = t_axis(dur)
    x = (np.sin(2 * np.pi * 1320 * t) * 0.5 + np.sin(2 * np.pi * 1980 * t) * 0.28 +
         np.sin(2 * np.pi * 2640 * t) * 0.14)
    x = x * np.exp(-t * 5.0) * (1 - np.exp(-t * 120))
    return (x * 0.6 + 0.4 * reverb(x, 0.6, 0.35)).astype(np.float32)


def click(seed: int = 81) -> np.ndarray:
    n = int(0.06 * SR)
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n).astype(np.float32) * np.exp(-np.arange(n) / (0.008 * SR))
    return bp(x, 900, 6000).astype(np.float32)


# ------------------------------------------------------------------ build
def build(beats: Dict[str, float], total: float) -> Tuple[np.ndarray, List[Tuple[str, float, float]]]:
    n = int(total * SR)
    buf = np.zeros((n, 2), np.float32)
    voice_buf = np.zeros((n, 2), np.float32)
    timings = []

    # narration
    for key, text, rate, at in LINES:
        mp3 = f"{TTS}/{key}.mp3"
        if not os.path.exists(mp3):
            tts(text, rate, mp3)
        v = trim_silence(load_mp3(mp3))
        # gentle de-ess / presence
        v = lp(v, 12000, 3)
        v = v / (np.max(np.abs(v)) + 1e-6) * 0.92
        add(voice_buf, v, at, 1.0)
        timings.append((key, at, at + len(v) / SR))

    # ---- music / sfx
    dr = drone(total)
    env = np.clip(np.arange(len(dr)) / (1.2 * SR), 0, 1) * np.clip((total - np.arange(len(dr)) / SR) / 1.0, 0, 1)
    add(buf, dr * env, 0.0, 0.30)

    add(buf, riser(2.5), beats["map_in"] - 2.55, 0.42)
    add(buf, impact(1.0, 31), beats["map_in"], 0.85)
    add(buf, whoosh(0.6, 300, 2600, 41), beats["flag_us"] - 0.05, 0.34, pan=-0.2)
    add(buf, cloth(0.55, 51), beats["flag_us"] + 0.06, 0.26, pan=-0.2)
    add(buf, whoosh(0.55, 380, 3000, 42), beats["flag_ca"] - 0.02, 0.28, pan=0.25)
    add(buf, cloth(0.5, 52), beats["flag_ca"] + 0.05, 0.22, pan=0.25)
    add(buf, impact(0.4, 33) * 0.5, beats["impact2"], 0.55)

    e = electric(beats["border_end"] - beats["border_start"] + 0.25)
    add(buf, e, beats["border_start"], 0.20)
    add(buf, sweep_bp(np.random.default_rng(91).normal(0, 1, int(1.2 * SR)).astype(np.float32), 500, 4000),
        beats["border_end"] - 0.15, 0.0)   # placeholder (kept silent)
    add(buf, click(81), beats["card_in"], 0.20)
    add(buf, chime(1.2), beats["card_in"] + 0.02, 0.16)

    add(buf, whoosh(0.9, 250, 1800, 44), 13.05, 0.30)
    add(buf, impact(0.6, 35) * 0.55, 13.30, 0.40)
    add(buf, chime(1.4), 14.55, 0.10)
    add(buf, impact(0.8, 37) * 0.8, beats["fade_out"], 0.50)

    # duck the bed under the voice
    vmono = np.abs(voice_buf).max(axis=1)
    k = int(0.06 * SR)
    vs = np.convolve(vmono, np.ones(k) / k, mode="same").astype(np.float32)
    duck = 1.0 - 0.45 * np.clip(vs / 0.12, 0, 1)
    buf *= duck[:, None]
    buf += voice_buf * 1.05
    return buf, timings


def master(buf: np.ndarray, total: float) -> np.ndarray:
    n = int(total * SR)
    if len(buf) < n:
        buf = np.pad(buf, ((0, n - len(buf)), (0, 0)))
    buf = buf[:n]
    buf[:, 0] = lp(buf[:, 0], 17000, 2)
    buf[:, 1] = lp(buf[:, 1], 17000, 2)
    # soft clip + normalise
    peak = np.max(np.abs(buf)) + 1e-9
    buf = buf / peak * 1.05
    buf = np.tanh(buf * 1.15) / np.tanh(1.15)
    buf *= 0.92
    return buf.astype(np.float32)


def write_wav(path: str, buf: np.ndarray):
    data = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(2)
        fh.setframerate(SR)
        fh.writeframes(data.tobytes())


if __name__ == "__main__":
    from gg2.scene import BEAT
    total = 20.0
    buf, timings = build(BEAT, total)
    buf = master(buf, total)
    write_wav(f"{OUT}/mix.wav", buf)
    for k, a, b in timings:
        print(f"{k}: {a:.2f} -> {b:.2f}  ({b - a:.2f}s)")
