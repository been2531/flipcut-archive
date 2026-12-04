"""Quiz audio: synthesised bed + SFX + the two spoken lines.

The reference quiz runs on music and a countdown, not narration, so the voice
carries only the hook and the closing score question. Every other sound is
generated here from sine/noise primitives (no third-party samples, so the
licence is ours to give away): a soft 100 BPM pulse bed, a tick on each of the
three seconds, and a bell on the answer.

Voice: Supertonic M1 through the factory's narration helper
(`ggt_template/modules/narrate.py`), the same voice every FlipCut episode uses.
Without that runtime the build falls back to bed + SFX and says so; the pilots
shipped in `build/` were rendered with the voice.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from . import paths as P

SR = 48000
BPM = 100.0
BEAT = 60.0 / BPM


# ---- tool discovery --------------------------------------------------------
def ffmpeg_exe() -> str:
    env = os.environ.get('FFMPEG')
    if env and Path(env).is_file():
        return env
    got = shutil.which('ffmpeg')
    if got:
        return got
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:  # noqa: BLE001
        raise RuntimeError('ffmpeg not found (set FFMPEG)') from e


def ffprobe_exe() -> str | None:
    env = os.environ.get('FFPROBE')
    if env and Path(env).is_file():
        return env
    return shutil.which('ffprobe')


def _tts_ready() -> bool:
    return Path('/workspace/venv-supertonic/bin/python').is_file()


# ---- primitives ------------------------------------------------------------
def _t(d):
    return np.arange(int(round(d * SR))) / SR


def _env(n, a=0.004, r=0.05):
    e = np.ones(n)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def tick(strength=1.0) -> np.ndarray:
    """A short mechanical click — 1 kHz ping + 4 ms noise."""
    d = 0.055
    t = _t(d)
    ping = np.sin(2 * np.pi * 1750 * t) * np.exp(-t / 0.012)
    ping += 0.5 * np.sin(2 * np.pi * 900 * t) * np.exp(-t / 0.018)
    rng = np.random.default_rng(7)
    nz = rng.standard_normal(len(t)) * np.exp(-t / 0.004) * 0.25
    return (ping + nz) * _env(len(t), 0.001, 0.02) * 0.30 * strength


def bell() -> np.ndarray:
    """Answer reveal: a clean two-partial chime with a soft body."""
    d = 1.25
    t = _t(d)
    s = (0.62 * np.sin(2 * np.pi * 1046.5 * t) * np.exp(-t / 0.42)
         + 0.30 * np.sin(2 * np.pi * 1568.0 * t) * np.exp(-t / 0.30)
         + 0.18 * np.sin(2 * np.pi * 523.25 * t) * np.exp(-t / 0.55))
    s += 0.06 * np.sin(2 * np.pi * 2093.0 * t) * np.exp(-t / 0.12)
    return s * _env(len(t), 0.002, 0.25) * 0.55


def boom() -> np.ndarray:
    d = 0.55
    t = _t(d)
    f = 88 * np.exp(-t / 0.16) + 42
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.20)
    return s * _env(len(t), 0.002, 0.2) * 0.55


def _soft_kick() -> np.ndarray:
    d = 0.20
    t = _t(d)
    f = 120 * np.exp(-t / 0.035) + 48
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.07)
    return s * _env(len(t), 0.002, 0.08) * 0.55


def _shaker(rng) -> np.ndarray:
    d = 0.045
    t = _t(d)
    nz = rng.standard_normal(len(t))
    # cheap high-pass: difference of neighbouring samples
    nz = np.diff(np.concatenate([[0.0], nz]))
    return nz * np.exp(-t / 0.012) * _env(len(t), 0.001, 0.015) * 0.10


def bed(dur: float, fade_in=0.25, fade_out=0.9) -> np.ndarray:
    """A restrained pulse bed: sub drone + soft kick on 1/3 + offbeat shaker."""
    n = int(round(dur * SR))
    out = np.zeros(n)
    rng = np.random.default_rng(11)

    # sub drone (two partials, slow breathing)
    t = np.arange(n) / SR
    drone = (0.055 * np.sin(2 * np.pi * 55.0 * t)
             + 0.028 * np.sin(2 * np.pi * 82.5 * t + 0.4))
    drone *= 0.75 + 0.25 * np.sin(2 * np.pi * t / 7.2)
    out += drone

    kick = _soft_kick()
    shk = _shaker(rng)
    beat_i = 0
    pos = 0.0
    while pos < dur:
        # kick on beats 1 and 3 of each 4-beat bar
        if beat_i % 4 in (0, 2):
            s = int(round(pos * SR))
            e = min(n, s + len(kick))
            out[s:e] += kick[:e - s] * 0.90
        # shaker on the offbeat
        s = int(round((pos + BEAT / 2) * SR))
        e = min(n, s + len(shk))
        if s < n:
            out[s:e] += shk[:e - s] * 0.75
        beat_i += 1
        pos += BEAT

    # air: very low filtered noise, gives the bed a room
    air = rng.standard_normal(n) * 0.004
    kernel = np.ones(64) / 64.0
    air = np.convolve(air, kernel, mode='same')
    out += air

    # gentle fades
    ni, no = int(fade_in * SR), int(fade_out * SR)
    if ni:
        out[:ni] *= np.linspace(0, 1, ni)
    if no:
        out[-no:] *= np.linspace(1, 0, no)
    return out


# ---- voice -----------------------------------------------------------------
def _synth_one(text: str, wav: Path):
    sys.path.insert(0, str(P.GGT))
    from modules import narrate
    narrate._synth_sentence(text, wav, speed=1.05)


def ensure_lines(spec, cache_dir: Path | None = None) -> list[dict]:
    """Synthesize the two spoken lines once and cache them on disk.

    The voice is the slow part of a build (a few seconds per line), so the wavs
    live under `assets/audio/` keyed by spec id and are reused on every rerun.
    Returns [] when the Supertonic runtime is absent; the build then ships
    bed + SFX only and says so in its report.
    """
    import soundfile as sf
    cache_dir = Path(cache_dir or P.AUDIO)
    cache_dir.mkdir(parents=True, exist_ok=True)
    texts = [spec['voice']['intro'], spec['voice']['outro']]
    out = []
    for i, text in enumerate(texts):
        wav = cache_dir / f'{spec["id"]}_line{i}.wav'
        if not (wav.is_file() and wav.stat().st_size > 4000):
            if not _tts_ready():
                return []
            _synth_one(text, wav)
        out.append(dict(i=i, text=text, path=str(wav),
                        dur=round(float(sf.info(str(wav)).duration), 3)))
    return out


def synth_voice(lines, starts) -> tuple[np.ndarray, list[dict], list[str]]:
    """Place the cached narration lines at their absolute starts."""
    import soundfile as sf
    if not lines:
        return np.zeros(0), [], ['supertonic runtime missing — voice skipped']
    out = []
    recs = []
    for i, line in enumerate(lines):
        w, sr = sf.read(line['path'])
        if w.ndim > 1:
            w = w.mean(1)
        if sr != SR:
            raise RuntimeError(f'expected {SR} Hz, got {sr}')
        recs.append(dict(i=i, text=line['text'], start=round(float(starts[i]), 3),
                         dur=round(len(w) / SR, 3)))
        out.append((float(starts[i]), w))
    total = max(a + len(w) / SR for a, w in out) + 0.1
    buf = np.zeros(int(round(total * SR)))
    for a, w in out:
        s = int(round(a * SR))
        e = min(len(buf), s + len(w))
        buf[s:e] += w[:e - s]
    return buf, recs, []


# ---- mix -------------------------------------------------------------------
def _duck(bed_sig: np.ndarray, voice: np.ndarray, depth_db=-9.0) -> np.ndarray:
    """Sidechain-style ducking: bed drops while the voice is speaking."""
    if len(voice) == 0:
        return bed_sig
    env = np.abs(voice).astype(np.float64)
    # 40 ms RMS-ish envelope
    k = int(0.04 * SR)
    env = np.convolve(env, np.ones(k) / k, mode='same')
    gate = np.clip(env / (np.percentile(env[env > 1e-4], 60) + 1e-9), 0, 1)
    k2 = int(0.12 * SR)
    gate = np.convolve(gate, np.ones(k2) / k2, mode='same')[:len(bed_sig)]
    if len(gate) < len(bed_sig):
        gate = np.pad(gate, (0, len(bed_sig) - len(gate)))
    gain = 10 ** ((depth_db * gate) / 20.0)
    return bed_sig * gain


def place(buf: np.ndarray, sig: np.ndarray, at: float, gain_db=0.0):
    s = int(round(at * SR))
    if s >= len(buf):
        return
    e = min(len(buf), s + len(sig))
    buf[s:e] += sig[:e - s] * (10 ** (gain_db / 20.0))


def build_audio(spec, plan, out_wav: Path, tts=True, lines=None) -> dict:
    sys.path.insert(0, str(P.GGT))
    total = plan['total']
    n = int(round(total * SR))
    mix = bed(total)

    place(mix, boom(), 0.02, -6.0)
    for q in plan['qs']:
        for k in range(3):
            place(mix, tick(1.0 if k < 2 else 1.15), q['a'] + 0.02 + k, -8.0)
        place(mix, bell(), q['count_b'] + 0.01, -5.0)

    notes = []
    voice = np.zeros(n)
    vrecs = []
    if tts:
        lines = ensure_lines(spec) if lines is None else lines
        starts = [0.12, plan['outro'][0] + 0.35]
        voice, vrecs, notes = synth_voice(lines, starts)
        for r in vrecs:
            if r['start'] + r['dur'] > total:
                notes.append(f"line {r['i']} runs {r['start'] + r['dur'] - total:.2f}s past the cut")
        if len(voice):
            if len(voice) < n:
                voice = np.pad(voice, (0, n - len(voice)))
            else:
                voice = voice[:n]
            mix = _duck(mix, voice, -9.0)
            mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.55
            vpk = np.max(np.abs(voice)) + 1e-9
            mix += voice / vpk * 0.62

    from modules import narrate
    mix, info = narrate.loudness_to(mix, target=-14.0)
    narrate.write_mix(mix, out_wav)
    report = dict(loudness=info, duration=round(total, 3),
                  voice=[{k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()}
                         for r in vrecs],
                  voice_notes=notes,
                  bed='synthesised quiz pulse (100 BPM, CC0-generated)',
                  sfx='synthesised tick / bell / boom (CC0-generated)')
    return report


def encode_video(frame_iter, fps, out_mp4: Path, crf=18):
    ff = ffmpeg_exe()
    cmd = [ff, '-hide_banner', '-loglevel', 'error', '-y',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1080x1920', '-r', str(fps),
           '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf),
           '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out_mp4)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fr in frame_iter:
            p.stdin.write(fr.tobytes())
        p.stdin.close()
    finally:
        rc = p.wait()
    if rc != 0:
        raise RuntimeError(f'ffmpeg encode failed ({rc})')
    return out_mp4


def mux(video: Path, audio: Path, out: Path):
    ff = ffmpeg_exe()
    subprocess.run([ff, '-hide_banner', '-loglevel', 'error', '-y',
                    '-i', str(video), '-i', str(audio),
                    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
                    '-shortest', '-movflags', '+faststart', str(out)], check=True)
    return out


def audio_report(path: Path) -> dict:
    """Duration, integrated loudness and true peak of the finished wav."""
    import soundfile as sf
    info = sf.info(str(path))
    out = dict(duration=round(info.frames / info.samplerate, 3),
               sr=info.samplerate, channels=info.channels)
    fp = ffprobe_exe()
    if fp:
        ff = ffmpeg_exe()
        r = subprocess.run([ff, '-nostats', '-i', str(path), '-af', 'ebur128=peak=true',
                            '-f', 'null', '-'], capture_output=True, text=True)
        import re
        blob = r.stderr
        m = re.findall(r'I:\s+(-?[\d.]+) LUFS', blob)
        p = re.findall(r'True peak:\s+(-?[\d.]+) dBTP', blob) or re.findall(r'Peak:\s+(-?[\d.]+) dBFS', blob)
        if m:
            out['lufs'] = float(m[-1])
        if p:
            out['true_peak_db'] = float(p[-1])
    return out
