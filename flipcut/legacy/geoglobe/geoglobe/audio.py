"""Narration (Edge-TTS), synthesised sound design and the final audio mix."""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import wave
from typing import Dict, List, Tuple

import numpy as np

SR = 44100


def ffmpeg_exe() -> str:
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


# --------------------------------------------------------------------------- narration
def synthesize(text: str, out_mp3: str, voice: str = "ko-KR-InJoonNeural",
               rate: str = "+6%", pitch: str = "+0Hz") -> Tuple[float, List[Dict]]:
    """Render speech with Edge-TTS. Returns (duration_s, word_boundaries)."""
    import edge_tts

    async def run():
        comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
        words: List[Dict] = []
        with open(out_mp3, "wb") as fh:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    fh.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    words.append({
                        "text": chunk["text"],
                        "start": chunk["offset"] / 1e7,
                        "end": (chunk["offset"] + chunk["duration"]) / 1e7,
                    })
        return words

    words = asyncio.run(run())
    dur = float(probe_duration(out_mp3))
    return dur, words


def probe_duration(path: str) -> float:
    out = subprocess.run([ffmpeg_exe(), "-i", path, "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    for line in out.splitlines():
        if "Duration:" in line:
            hms = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = hms.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def to_wav(src: str, dst: str, sr: int = SR) -> str:
    subprocess.run([ffmpeg_exe(), "-y", "-i", src, "-ac", "1", "-ar", str(sr),
                    "-acodec", "pcm_s16le", dst], check=True, capture_output=True)
    return dst


def load_wav(path: str) -> np.ndarray:
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        data = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768.0
        if w.getnchannels() > 1:
            data = data.reshape(-1, w.getnchannels()).mean(axis=1)
    return data


def write_wav(path: str, mono: np.ndarray, sr: int = SR):
    stereo = np.stack([mono, mono], axis=1)
    pcm = (np.clip(stereo, -1.0, 1.0) * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


# --------------------------------------------------------------------------- sound design
def _env(n: int, attack: float, decay: float, sr: int = SR) -> np.ndarray:
    a = max(1, int(attack * sr))
    e = np.ones(n, dtype=np.float32)
    a = min(a, n)
    e[:a] = np.linspace(0, 1, a) ** 2
    d = max(1, int(decay * sr))
    d = min(d, n)
    e[-d:] *= np.linspace(1, 0, d) ** 1.5
    return e


def _onepole_lp(x: np.ndarray, cutoff: np.ndarray, sr: int = SR) -> np.ndarray:
    """Time-varying one-pole low-pass; cutoff in Hz per sample."""
    a = np.exp(-2 * np.pi * np.clip(cutoff, 20, sr / 2) / sr).astype(np.float32)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = a[i] * acc + (1 - a[i]) * x[i]
        y[i] = acc
    return y


def build_bed(duration: float, beats: Dict[str, float], sr: int = SR) -> np.ndarray:
    """Ambient drone + zoom riser + arrival impact + draw-on shimmer."""
    n = int(duration * sr)
    t = np.arange(n, dtype=np.float32) / sr
    rng = np.random.default_rng(11)
    out = np.zeros(n, dtype=np.float32)

    # 1. low drone (two sines + slow tremolo), faded with the video
    drone = (0.55 * np.sin(2 * np.pi * 55.0 * t) + 0.35 * np.sin(2 * np.pi * 82.41 * t + 0.4)
             + 0.18 * np.sin(2 * np.pi * 110.0 * t + 1.1))
    drone *= 0.55 + 0.45 * np.sin(2 * np.pi * 0.09 * t)
    out += drone * 0.055 * _env(n, 1.2, 1.6)

    # 2. riser into the arrival
    z0, z1 = 0.0, beats["arrival"]
    i0, i1 = int(z0 * sr), int(z1 * sr)
    if i1 > i0:
        seg = np.arange(i1 - i0, dtype=np.float32) / sr
        span = max(1e-3, (i1 - i0) / sr)
        noise = rng.standard_normal(i1 - i0).astype(np.float32)
        sweep = 220.0 * (2 ** (3.2 * seg / span))
        band = noise - _onepole_lp(noise, sweep)
        band /= (np.abs(band).max() + 1e-6)
        amp = (seg / span) ** 2.2 * 0.22
        out[i0:i1] += band * amp
        # rising sine glide
        ph = 2 * np.pi * np.cumsum(40 * (2 ** (2.6 * seg / span))) / sr
        out[i0:i1] += np.sin(ph).astype(np.float32) * amp * 0.7

    # 3. impact
    a = beats["arrival"]
    i0 = int(a * sr)
    ln = int(1.4 * sr)
    if i0 + ln < n:
        seg = np.arange(ln, dtype=np.float32) / sr
        thump = np.sin(2 * np.pi * (58 - 28 * seg) * seg).astype(np.float32) * np.exp(-seg * 4.2)
        burst = rng.standard_normal(ln).astype(np.float32)
        burst = _onepole_lp(burst, np.full(ln, 1400.0, dtype=np.float32)) * np.exp(-seg * 9.0)
        out[i0:i0 + ln] += (thump * 0.5 + burst * 0.25).astype(np.float32)

    # 4. shimmer as the border draws on
    d0, d1 = beats["draw"], beats["draw"] + 2.2
    i0, i1 = int(d0 * sr), min(n, int(d1 * sr))
    if i1 > i0:
        seg = np.arange(i1 - i0, dtype=np.float32) / sr
        sweep = 900.0 + 2600.0 * (seg / max(1e-3, seg[-1]))
        noise = rng.standard_normal(i1 - i0).astype(np.float32)
        band = noise - _onepole_lp(noise, sweep)
        band /= (np.abs(band).max() + 1e-6)
        out[i0:i1] += band * (0.10 * np.exp(-seg * 1.4)).astype(np.float32)

    # 5. soft outro swell
    p = beats.get("outro")
    if p:
        i0 = int(p * sr)
        ln = min(n - i0, int(2.4 * sr))
        if ln > 0:
            seg = np.arange(ln, dtype=np.float32) / sr
            out[i0:i0 + ln] += (0.05 * np.sin(2 * np.pi * 110.0 * seg)
                                * _env(ln, 0.6, 1.4)).astype(np.float32)
    return out


def mix(narration: np.ndarray, bed: np.ndarray, duration: float, out_wav: str,
        speech_gain: float = 0.95, bed_gain: float = 1.0, sr: int = SR) -> str:
    n = int(duration * sr)
    mix = np.zeros(n, dtype=np.float32)
    s = narration[:n]
    mix[:len(s)] += s * speech_gain
    b = bed[:n]
    mix[:len(b)] += b * bed_gain

    # gentle limiter, then peak normalise to -1 dBFS
    peak = float(np.abs(mix).max())
    if peak > 0.98:
        mix = np.tanh(mix / peak * 1.35) * 0.9
    peak = float(np.abs(mix).max()) or 1.0
    mix *= 0.89 / max(peak, 1e-6)
    write_wav(out_wav, mix, sr)
    return out_wav


def subtitle_cues(words: List[Dict], lines: List[str], duration: float) -> List[Dict]:
    """Split narration into display lines and give each a start/end time."""
    total_chars = sum(len(w["text"]) for w in words)
    cues: List[Dict] = []
    if not words:
        t = 0.0
        for ln in lines:
            span = duration * len(ln) / max(1, sum(len(x) for x in lines))
            cues.append({"text": ln, "start": t, "end": t + span})
            t += span
        return cues

    idx = 0
    for ln in lines:
        target = len(ln.replace(" ", ""))
        acc = 0
        start = None
        end = None
        while idx < len(words) and acc < target:
            w = words[idx]
            if start is None:
                start = w["start"]
            acc += len(w["text"].replace(" ", ""))
            end = w["end"]
            idx += 1
        if start is None:
            start = cues[-1]["end"] if cues else 0.0
            end = start + 1.0
        cues.append({"text": ln, "start": float(start), "end": float(end) + 0.25})
    return cues
