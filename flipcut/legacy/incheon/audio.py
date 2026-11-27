"""incheon/audio.py
Voice + score for the 58 s cut.

* edge-tts (en-US-ChristopherNeural) per scene line, with WordBoundary timings
  that the subtitle layer reads back.
* Each line is auto-fitted to its scene window by nudging the speaking rate.
* Score: a low drone, sub-bass impacts on the hook and the landing, a riser
  into the landing, soft ticks. Everything synthesized here with NumPy.
"""
from __future__ import annotations

import asyncio
import json
import math
import os
import subprocess
import wave

import numpy as np

import scene as S

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
TTS = os.path.join(OUT, "tts")
SR = 44100
VOICE = "en-US-ChristopherNeural"


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


LINES = [
    # (key, scene index, text, first rate)
    ("s1", 0, "With a 32-foot tidal swing, the landing that saved South Korea was only possible a few days a month.", "+8%"),
    ("s2", 1, "June 25th, 1950. The North invades.", "+8%"),
    ("s3", 2, "The red front pushes south, until only Pusan remains.", "+6%"),
    ("s4", 3, "General MacArthur bets everything on one impossible landing.", "+4%"),
    ("s5", 4, "At Pusan, a thin line holds the last port open.", "+4%"),
    ("s6", 5, "Secretly, he masses 261 ships and 75,000 troops.", "+8%"),
    ("s7", 6, "The target: Wolmido, the doorstep of Incheon harbor.", "+4%"),
    ("s8", 7, "Thirty-two foot tides leave one narrow window a month.", "+4%"),
    ("s9", 8, "September 15th, 1950. The Marines storm ashore.", "+2%"),
    ("s10", 9, "The front collapses, and the North Korean army breaks.", "+6%"),
    ("s11", 10, "Thirteen days later, Seoul is liberated.", "+2%"),
    ("s12", 11, "Operation Chromite. The gamble that saved a nation.", "+6%"),
]


async def _speak(text: str, rate: str, path: str):
    import edge_tts
    c = edge_tts.Communicate(text, VOICE, rate=rate, boundary="WordBoundary")
    words = []
    with open(path, "wb") as f:
        async for ch in c.stream():
            if ch["type"] == "audio":
                f.write(ch["data"])
            elif ch["type"] == "WordBoundary":
                words.append([round(ch["offset"] / 1e7, 3), round(ch["duration"] / 1e7, 3), ch["text"]])
    return words


def _duration(path: str) -> float:
    p = subprocess.run([ffmpeg(), "-i", path], capture_output=True, text=True)
    line = [l for l in p.stderr.splitlines() if "Duration:" in l][0]
    hh, mm, ss = line.split("Duration: ")[1].split(",")[0].strip().split(":")
    return int(hh) * 3600 + int(mm) * 60 + float(ss)


def _decode(path: str) -> np.ndarray:
    wav = path.replace(".mp3", ".wav")
    subprocess.run([ffmpeg(), "-y", "-i", path, "-ar", str(SR), "-ac", "1", wav],
                   capture_output=True)
    with wave.open(wav, "rb") as w:
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
        if w.getnchannels() == 2:
            data = data.reshape(-1, 2).mean(1)
    os.remove(wav)
    return data


def _atempo(src: str, dst: str, tempo: float):
    subprocess.run([ffmpeg(), "-y", "-i", src, "-filter:a", f"atempo={tempo:.4f}", dst],
                   capture_output=True)


def build_voice():
    """One uniform reading rate for the whole film; a line that overruns its
    window is time-compressed slightly (pitch preserved) instead of re-read at a
    different speed, so the narrator never audibly changes pace mid-film."""
    os.makedirs(TTS, exist_ok=True)
    lines = []
    for key, si, text, _rate in LINES:
        sc = S.SCENES[si]
        t0 = sc["t0"] + 0.16
        t1 = sc["t1"] - 0.12
        window = t1 - t0
        rate = "+8%"
        p = os.path.join(TTS, f"{key}.mp3")
        words = asyncio.run(_speak(text, rate, p))
        dur = _duration(p)
        tempo = 1.0
        if dur > window:
            tempo = min(1.14, dur / window)
            q = os.path.join(TTS, f"{key}_t.mp3")
            _atempo(p, q, tempo)
            p = q
            dur = _duration(p)
            words = [[w[0] / tempo, w[1] / tempo, w[2]] for w in words]
        data = _decode(p)
        peak = float(np.max(np.abs(data))) or 1.0
        data = data / peak * 0.92
        nz = int(np.argmax(np.abs(data) > 0.012))
        if nz > 0:
            words = [[w[0] - nz / SR, w[1], w[2]] for w in words]
            data = data[nz:]
        end = min(len(data) / SR, max(0.2, words[-1][0] + words[-1][1] + 0.16))
        data = data[: int(end * SR)]
        words = [[round(max(0.0, w[0] + t0), 3), w[1], w[2]] for w in words]
        lines.append(dict(key=key, scene=si, t0=t0, text=text, rate=rate, tempo=round(tempo, 3),
                          dur=round(len(data) / SR, 3), window=round(window, 2),
                          words=words, audio=data))
        print(f"  {key} tempo={tempo:.2f} dur={len(data)/SR:5.2f}s window={window:4.2f}s "
              f"slack={window-len(data)/SR:+.2f}s words={len(words)}")
    return lines


# ---------------------------------------------------------------------- score
def env(n, a=0.01, d=0.3, s=0.0, r=0.4, sustain=0.6):
    """Simple ADSR over n samples."""
    t = np.arange(n) / SR
    e = np.zeros(n, np.float32)
    na, nd, nr = max(1, int(a * SR)), max(1, int(d * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    e[na:na + nd] = np.linspace(1, sustain, min(nd, n - na))
    e[na + nd:] = sustain
    if nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def boom(dur=0.9, f0=58.0, f1=34.0, amp=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-t * 3.4)
    click = np.random.default_rng(3).normal(0, 1, n) * np.exp(-t * 55) * 0.35
    return (amp * (sub + click)).astype(np.float32)


def riser(dur=1.6, amp=0.12):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(5).normal(0, 1, n)
    # sweep a simple one-pole low-pass upward
    out = np.zeros(n, np.float32)
    cut = 300 + 2600 * (t / dur) ** 2
    a = np.clip(1 - np.exp(-2 * np.pi * cut / SR), 0.002, 0.9)
    prev = 0.0
    for i in range(n):
        prev += a[i] * (noise[i] - prev)
        out[i] = prev
    out *= (t / dur) ** 2.2
    return (out / (np.max(np.abs(out)) + 1e-6) * amp).astype(np.float32)


def tick(amp=0.06, f=2400.0, dur=0.05):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 90) * amp).astype(np.float32)


def drone(total, amp=0.05):
    n = int(total * SR)
    t = np.arange(n) / SR
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.055 * t + 0.7)
    base = (np.sin(2 * np.pi * 55.0 * t) * 0.55 +
            np.sin(2 * np.pi * 82.4 * t + 0.4) * 0.30 +
            np.sin(2 * np.pi * 110.0 * t * 1.001) * 0.15)
    air = np.random.default_rng(9).normal(0, 1, n).astype(np.float32)
    # cheap low-pass on the air band
    air = np.convolve(air, np.ones(64, np.float32) / 64, mode="same")
    out = base * (0.55 + 0.45 * lfo) + air * 0.5
    # slow swell: quiet under dialogue, louder in the last scene
    shape = np.ones(n, np.float32)
    fade = int(1.2 * SR)
    shape[:fade] = np.linspace(0, 1, fade)
    shape[-int(2.0 * SR):] *= np.linspace(1, 0.2, int(2.0 * SR))
    return (out * shape * amp).astype(np.float32)


def place(buf, sound, at):
    i = int(at * SR)
    if i >= len(buf):
        return
    n = min(len(sound), len(buf) - i)
    buf[i:i + n] += sound[:n]


def build_mix(total: float, lines):
    n = int(total * SR)
    voice = np.zeros(n, np.float32)
    for ln in lines:
        place(voice, ln["audio"], ln["t0"])

    bed = np.zeros(n, np.float32)
    place(bed, drone(total, 0.035), 0.0)
    # impacts: hook, landing, title
    place(bed, boom(1.0, 62, 30, 0.55), 0.02)
    place(bed, boom(0.8, 70, 36, 0.30), S.SCENES[1]["t0"])
    place(bed, boom(0.7, 66, 34, 0.26), S.SCENES[8]["t0"] + 0.55)
    place(bed, boom(1.4, 54, 26, 0.42), S.SCENES[11]["t0"] + 0.02)
    # risers into the landing and the reversal
    place(bed, riser(1.7, 0.10), S.SCENES[8]["t0"] - 1.7)
    place(bed, riser(1.3, 0.07), S.SCENES[9]["t0"] - 1.3)
    # ticks on the tide gauge and the date flip
    for k in range(8):
        place(bed, tick(0.05, 2100 + 90 * k), S.SCENES[7]["t0"] + 0.65 + k * 0.30)
    place(bed, tick(0.07, 1500), S.SCENES[10]["t0"] + 1.7)
    place(bed, tick(0.06, 1900), S.SCENES[10]["t0"] + 1.95)

    mix = voice * 1.0 + bed * 0.9
    # gentle limiter
    peak = float(np.max(np.abs(mix))) or 1.0
    if peak > 0.94:
        mix = mix / peak * 0.94
    # fade in/out
    fi = int(0.25 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)
    fo = int(0.9 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo)
    return mix


def write_wav(path: str, mono: np.ndarray):
    stereo = np.stack([mono, mono], 1)
    pcm = np.clip(stereo * 32767, -32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def run():
    os.makedirs(OUT, exist_ok=True)
    print("[audio] voice...")
    lines = build_voice()
    total = S.TOTAL
    print(f"[audio] mixing {total:.2f}s")
    mix = build_mix(total, lines)
    wav = os.path.join(OUT, "mix.wav")
    write_wav(wav, mix)
    json.dump(dict(total=total, lines=[{k: v for k, v in ln.items() if k != "audio"} for ln in lines]),
              open(os.path.join(OUT, "voice.json"), "w"), indent=1)
    print(f"[audio] wrote {wav} ({len(mix)/SR:.2f}s)")
    return wav


if __name__ == "__main__":
    run()
