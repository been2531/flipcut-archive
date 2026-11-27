"""Narration + sound design for the GeoGlobeTales-style 47s English short.

Writes:
  out/tts/l1..l5.mp3     Edge-TTS narration (Christopher, +8~9%)
  out/timing.json        word-accurate timeline used by the renderer
  out/mix.wav            48 kHz stereo mix (voice + music + SFX)
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import wave
from typing import Dict, List, Tuple

import numpy as np
from scipy import signal

sys.path.insert(0, "/workspace/work/geoglobe3")
from gg3 import timeline  # noqa: E402

SR = 48000
OUT = "/workspace/work/geoglobe3/out"
TTS = f"{OUT}/tts"
VOICE = "en-US-ChristopherNeural"

LINES = [
    ("l1", "How many neighbors does Canada have? Most people would say just one: the United States.", "+9%"),
    ("l2", "And they're right. The border between them stretches 8,891 kilometers, making it the longest land border on Earth.", "+9%"),
    ("l3", "But what makes it truly unbelievable is this: across this entire massive line, there are no military defenses, no barbed wire, and no soldiers.", "+9%"),
    ("l4", "In fact, the border cuts straight through streets, libraries, and even golf courses. Hit a golf ball on the 9th hole in Stanstead, and it lands in the United States.", "+9%"),
    ("l5", "It's officially known as the International Boundary, guarded only by mutual trust. Did you know this? Subscribe for more hidden geography facts!", "+8%"),
]
GAPS = [0.85, 0.55, 0.75, 0.65]   # silence after l1..l4
LEAD = 0.55                       # first word of l1
TAIL = 2.20                       # hold after the last word

FF = subprocess.run(["python3", "-c", "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"],
                    capture_output=True, text=True).stdout.strip()


# ------------------------------------------------------------------ io
def tts(key: str, text: str, rate: str) -> dict:
    import edge_tts

    path = f"{TTS}/{key}.mp3"
    meta_path = f"{TTS}/{key}.json"
    if os.path.exists(path) and os.path.exists(meta_path):
        with open(meta_path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    words: List[dict] = []

    async def go():
        c = edge_tts.Communicate(text, VOICE, rate=rate, pitch="-2Hz", boundary="WordBoundary")
        with open(path, "wb") as f:
            async for ch in c.stream():
                if ch["type"] == "audio":
                    f.write(ch["data"])
                elif ch["type"] == "WordBoundary":
                    words.append({"t": round(ch["offset"] / 1e7, 4),
                                  "d": round(ch["duration"] / 1e7, 4),
                                  "w": ch["text"]})
    asyncio.run(go())
    meta = {"text": text, "rate": rate, "words": words}
    with open(meta_path, "w", encoding="utf-8") as fh:
        json.dump(meta, fh)
    return meta


def duration(path: str) -> float:
    out = subprocess.run([FF, "-i", path], capture_output=True, text=True).stderr
    hh, mm, ss = out.split("Duration: ")[1].split(",")[0].strip().split(":")
    return int(hh) * 3600 + int(mm) * 60 + float(ss)


def load_mp3(path: str) -> np.ndarray:
    wav = path.replace(".mp3", ".wav")
    subprocess.run([FF, "-y", "-i", path, "-ar", str(SR), "-ac", "1", wav, "-loglevel", "error"], check=True)
    with wave.open(wav, "rb") as fh:
        n = fh.getnframes()
        data = np.frombuffer(fh.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
    return data


def trim_silence(x: np.ndarray, thresh: float = 0.005, pad_l: float = 0.03,
                 pad_r: float = 0.12) -> Tuple[np.ndarray, float]:
    idx = np.where(np.abs(x) > thresh)[0]
    if not len(idx):
        return x, 0.0
    a = max(0, idx[0] - int(pad_l * SR))
    b = min(len(x), idx[-1] + int(pad_r * SR))
    return x[a:b], a / SR


# ------------------------------------------------------------------ dsp helpers
def t_axis(dur: float) -> np.ndarray:
    return np.arange(int(dur * SR), dtype=np.float32) / SR


def bp(x: np.ndarray, lo: float, hi: float, order: int = 2) -> np.ndarray:
    sos = signal.butter(order, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], btype="band", output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def lp(x: np.ndarray, f: float, order: int = 2) -> np.ndarray:
    sos = signal.butter(order, f / (SR / 2), btype="low", output="sos")
    return signal.sosfilt(sos, x).astype(np.float32)


def sweep_bp(x: np.ndarray, f0: float, f1: float, q: float = 1.4, blocks: int = 96) -> np.ndarray:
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
        m = min(bs, n - i)
        if m > 0:
            out[i:i + m] += y[:m] * w[:m]
    return (out / (np.max(np.abs(out)) + 1e-6)).astype(np.float32)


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
    if i >= len(buf) or i < 0:
        return
    n = min(len(sig), len(buf) - i)
    if n <= 0:
        return
    l = gain * (1 - max(0.0, pan) * 0.55)
    r = gain * (1 - max(0.0, -pan) * 0.55)
    buf[i:i + n, 0] += sig[:n] * l
    buf[i:i + n, 1] += sig[:n] * r


# ------------------------------------------------------------------ elements
def drone(dur: float, seed: int = 11) -> np.ndarray:
    t = t_axis(dur)
    x = (0.55 * np.sin(2 * np.pi * 43.65 * t) +
         0.32 * np.sin(2 * np.pi * 65.41 * t + 0.4) +
         0.20 * np.sin(2 * np.pi * 87.31 * t + 1.1) +
         0.10 * np.sin(2 * np.pi * 130.8 * t + 2.0))
    lfo = 0.72 + 0.28 * np.sin(2 * np.pi * 0.05 * t)
    x = x * lfo
    rng = np.random.default_rng(seed)
    air = lp(rng.normal(0, 1, len(t)).astype(np.float32), 300)
    x = x + 0.42 * air / (np.max(np.abs(air)) + 1e-6)
    return x.astype(np.float32)


def riser(dur: float, seed: int = 21) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    noise = rng.normal(0, 1, n).astype(np.float32)
    s = sweep_bp(noise, 260, 5400, q=1.1)
    t = np.arange(n, dtype=np.float32) / SR
    env = (t / dur) ** 1.7
    x = s * env
    f0, f1 = 108.0, 690.0
    ph = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (t / dur)) / SR
    x = x + 0.30 * np.sin(ph) * env ** 1.4
    return (x / (np.max(np.abs(x)) + 1e-6) * env ** 0.2).astype(np.float32)


def impact(size: float = 1.0, seed: int = 31) -> np.ndarray:
    t = t_axis(1.9)
    sub = np.sin(2 * np.pi * np.cumsum(95 * np.exp(-t * 3.2) + 32) / SR) * np.exp(-t * 2.4)
    rng = np.random.default_rng(seed)
    nz = lp(rng.normal(0, 1, len(t)).astype(np.float32), 2600) * np.exp(-t * 9.0)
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
    crackle = bp(rng.normal(0, 1, n).astype(np.float32), 1800, 7000)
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


def click(seed: int = 81, bright: float = 6000.0) -> np.ndarray:
    n = int(0.05 * SR)
    rng = np.random.default_rng(seed)
    x = rng.normal(0, 1, n).astype(np.float32) * np.exp(-np.arange(n) / (0.006 * SR))
    return bp(x, 900, bright).astype(np.float32)


def thud(seed: int = 91) -> np.ndarray:
    t = t_axis(0.45)
    x = np.sin(2 * np.pi * np.cumsum(120 * np.exp(-t * 9) + 48) / SR) * np.exp(-t * 7.0)
    rng = np.random.default_rng(seed)
    nz = lp(rng.normal(0, 1, len(t)).astype(np.float32), 900) * np.exp(-t * 16.0)
    return ((x + 0.4 * nz) / (np.max(np.abs(x + 0.4 * nz)) + 1e-6)).astype(np.float32)


def putt(seed: int = 95) -> np.ndarray:
    t = t_axis(0.18)
    x = (np.sin(2 * np.pi * 2100 * t) * 0.6 + np.sin(2 * np.pi * 3300 * t) * 0.25) * np.exp(-t * 38)
    rng = np.random.default_rng(seed)
    return (x + 0.25 * bp(rng.normal(0, 1, len(t)).astype(np.float32), 2000, 8000) * np.exp(-t * 60)).astype(np.float32)


def riser_tick(dur: float) -> np.ndarray:
    """Fast rising tick flutter used under the odometer."""
    n = int(dur * SR)
    out = np.zeros(n, np.float32)
    t = 0.0
    rng = np.random.default_rng(101)
    while t < dur - 0.02:
        c = click(int(rng.integers(1, 9999)), 7200.0)
        i = int(t * SR)
        m = min(len(c), n - i)
        out[i:i + m] += c[:m] * (0.35 + 0.65 * (t / dur))
        t += 0.030 + 0.035 * (t / dur)
    return out


# ------------------------------------------------------------------ build
def main():
    os.makedirs(TTS, exist_ok=True)
    # 1. narration takes
    takes = {}
    for key, text, rate in LINES:
        takes[key] = tts(key, text, rate)

    # 2. schedule lines back to back
    lines = []
    cursor = LEAD
    for i, (key, text, rate) in enumerate(LINES):
        mp3 = f"{TTS}/{key}.mp3"
        audio, cut = trim_silence(load_mp3(mp3))
        words = [{"t": round(w["t"] - cut, 4), "d": w["d"], "w": w["w"]}
                 for w in takes[key]["words"]]
        words = [w for w in words if w["t"] + w["d"] > -0.05]
        dur = len(audio) / SR
        start = cursor
        lines.append({"key": key, "text": text, "rate": rate, "start": round(start, 4),
                      "end": round(start + dur, 4), "words": words})
        cursor = start + dur + (GAPS[i] if i < len(GAPS) else TAIL)
    total = round(cursor, 1)

    words: List[dict] = []
    for ln in lines:
        for i, w in enumerate(ln["words"]):
            words.append({"t": round(ln["start"] + w["t"], 4), "d": w["d"], "w": w["w"],
                          "line": ln["key"], "i": i})
    timing = {"duration": total, "voice": VOICE, "lines": lines, "words": words}
    with open(f"{OUT}/timing.json", "w", encoding="utf-8") as fh:
        json.dump(timing, fh, indent=1)

    tm = timeline.Timing(f"{OUT}/timing.json")
    b = timeline.beats(tm)

    # 3. mix
    n = int(total * SR)
    buf = np.zeros((n, 2), np.float32)
    voice_buf = np.zeros((n, 2), np.float32)

    for ln in lines:
        mp3 = f"{TTS}/{ln['key']}.mp3"
        audio, _ = trim_silence(load_mp3(mp3))
        v = lp(audio, 11500, 3)
        v = v / (np.max(np.abs(v)) + 1e-6) * 0.92
        add(voice_buf, v, ln["start"], 1.0)

    # music bed with slow swell
    dr = drone(total)
    tt = np.arange(len(dr), dtype=np.float32) / SR
    env = np.clip(tt / 1.4, 0, 1) * np.clip((total - 1.2 - tt) / 1.4, 0, 1)
    env = env * (0.75 + 0.25 * np.clip(tt / total, 0, 1))
    add(buf, dr, 0.0, 0.30)

    # hook
    add(buf, riser(2.4), b["map_in"] - 2.45, 0.40)
    add(buf, impact(1.0, 31), b["map_in"], 0.85)

    # flags
    add(buf, whoosh(0.62, 300, 2600, 41), b["flag_us"] - 0.06, 0.34, pan=-0.2)
    add(buf, cloth(0.55, 51), b["flag_us"] + 0.05, 0.26, pan=-0.2)
    add(buf, whoosh(0.58, 380, 3000, 42), b["flag_ca"] - 0.04, 0.30, pan=0.25)
    add(buf, cloth(0.5, 52), b["flag_ca"] + 0.04, 0.24, pan=0.25)

    # dual neon border: hum, draw, meet
    draw_dur = b["border_meet"] - b["border_start"]
    add(buf, electric(draw_dur + 0.4), b["border_start"], 0.20)
    add(buf, whoosh(0.7, 600, 5200, 43), b["border_meet"] - 0.66, 0.30)
    add(buf, impact(0.5, 33) * 0.55, b["border_meet"], 0.62)
    add(buf, chime(1.0), b["border_meet"] + 0.02, 0.14)

    # odometer flutter + settle thud
    add(buf, riser_tick(b["odo_end"] - b["odo_start"]), b["odo_start"], 0.17)
    add(buf, thud(), b["odo_end"], 0.30)
    add(buf, chime(1.1), b["odo_end"] + 0.015, 0.12)
    add(buf, click(83), b["card_in"], 0.16)

    # mystery: push in, pin drop
    add(buf, whoosh(0.85, 250, 1900, 44), b["mystery"] - 0.2, 0.26)
    add(buf, whoosh(0.55, 2200, 380, 45), b["pin_drop"], 0.26)     # falling air
    add(buf, thud(93), b["pin_land"], 0.52)
    add(buf, impact(0.45, 35) * 0.5, b["pin_land"], 0.44)
    for k, key in enumerate(("chip1", "chip2", "chip3")):
        add(buf, click(90 + k), b[key], 0.20)
        add(buf, chime(0.9), b[key] + 0.01, 0.07)

    # town / golf
    add(buf, whoosh(0.55, 280, 4200, 46), b["town"] - 0.30, 0.34)
    add(buf, impact(0.35, 37) * 0.35, b["town"], 0.34)
    add(buf, whoosh(0.7, 400, 2600, 47), b["streets"] - 0.1, 0.16)
    add(buf, chime(0.8), b["library"], 0.09)
    add(buf, putt(), b["golf"], 0.42)
    add(buf, whoosh(1.0, 500, 2400, 48), b["golf"] + 0.05, 0.16)
    add(buf, click(87, 5200), b["lands"], 0.24)
    add(buf, chime(1.2), b["lands"] + 0.02, 0.14)

    # outro
    add(buf, whoosh(0.9, 260, 1800, 49), b["outro"] - 0.35, 0.28)
    add(buf, impact(0.7, 39) * 0.5, b["outro"], 0.40)
    add(buf, chime(1.5), b["title"], 0.10)
    add(buf, whoosh(0.5, 500, 3600, 50), b["cta"] - 0.15, 0.22)
    add(buf, chime(1.3), b["cta"], 0.16)
    add(buf, impact(0.8, 41) * 0.7, b["fade_out"], 0.45)

    # duck the bed under the voice
    vmono = np.abs(voice_buf).max(axis=1)
    k = int(0.06 * SR)
    vs = np.convolve(vmono, np.ones(k) / k, mode="same").astype(np.float32)
    duck = 1.0 - 0.45 * np.clip(vs / 0.12, 0, 1)
    buf *= duck[:, None]
    buf += voice_buf * 1.05

    # final fade to silence with the picture
    tt = np.arange(n, dtype=np.float32) / SR
    fo = np.clip((total - 0.15 - tt) / 1.15, 0, 1) ** 1.4
    buf *= fo[:, None]

    # master
    for c in (0, 1):
        buf[:, c] = lp(buf[:, c], 17000, 2)
    peak = np.max(np.abs(buf)) + 1e-9
    buf = buf / peak * 1.05
    buf = np.tanh(buf * 1.15) / np.tanh(1.15) * 0.92
    data = (np.clip(buf, -1, 1) * 32767).astype(np.int16)
    with wave.open(f"{OUT}/mix.wav", "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(2)
        fh.setframerate(SR)
        fh.writeframes(data.tobytes())

    print(f"total {total:.2f}s")
    for ln in lines:
        print(f"  {ln['key']}: {ln['start']:6.2f} -> {ln['end']:6.2f}")
    for k, v in b.items():
        print(f"  beat {k:10s} {v:6.2f}")


if __name__ == "__main__":
    main()
