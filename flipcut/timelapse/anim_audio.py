#!/usr/bin/env python3
"""Step 3: narration (Supertonic M1, the channel voice) + bed + transition SFX.

The archive's `modules.narrate` is the bank and the mixer: voice, the in-repo
CC0 docu bed at -22 dB, and its synthetic SFX. Two things are added here:

* one soft paper/fold hit of my own (band-limited noise grains, no hiss) at each
  year landing, because the owner's note on the other prototype was "치지직 소리가
  너무 큼" — a bright broadband whoosh is exactly what he does not want;
* authored line starts, so each sentence lands in its own act.

    python3 anim_audio.py            # writes anim/audio/mix.wav + report
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
ARCHIVE = Path("/workspace/flipcut-archive/ggt_template")
sys.path.insert(0, str(ARCHIVE))
sys.path.insert(0, str(HERE))

import modules.narrate as N  # noqa: E402

OUT = HERE / "anim" / "audio"
OUT.mkdir(parents=True, exist_ok=True)
SR = N.SR
DUR = 29.4

# `narrate._duration` shells out to ffprobe; this host ships a JSON-only stub,
# so the length is read with soundfile instead. Same number, no shell.
N._duration = lambda p: float(sf.info(str(p)).duration)

LINES = [
    "1795. The third partition erases Poland from the map.",
    "A hundred and twenty-three years later, it comes back.",
    "1939. Germany and the Soviet Union divide it again.",
    "1945. The borders shift west, and a fifth of the country is gone.",
]
STARTS = [0.80, 8.55, 16.55, 23.75]

# (time, bank name, dB under the voice)
EVENTS = [
    (0.05, "fill", -27.0),
    (6.40, "fill", -25.0), (14.40, "fill", -25.0), (21.60, "fill", -25.0),
    (9.28, "label", -28.0), (9.62, "label", -28.0), (9.96, "label", -28.0),
    (24.62, "label", -28.0), (24.96, "label", -28.0),
    (1.05, "label", -29.0), (1.30, "label", -29.0), (1.55, "label", -29.0),
]
PAPER_HITS = [0.00, 9.00, 17.00, 24.20]      # each era lands on a sheet


def paper_hit(d=0.34, seed=7):
    """A soft fold of map paper: 4 grains of 1.4-4 kHz noise over a quiet thud."""
    from scipy.signal import butter, sosfilt
    rng = np.random.default_rng(seed)
    t = np.arange(int(d * SR)) / SR
    out = np.zeros_like(t)
    sos = butter(2, [1400, 4200], btype="band", fs=SR, output="sos")
    for a, ln, amp in ((0.000, 0.09, 1.0), (0.055, 0.07, 0.62), (0.115, 0.10, 0.42), (0.20, 0.12, 0.26)):
        n = int(ln * SR)
        x = sosfilt(sos, rng.normal(0, 1, n))
        env = np.minimum(1, np.arange(n) / (0.004 * SR)) * np.exp(-np.arange(n) / (0.030 * SR))
        s = int(a * SR)
        out[s:s + n] += amp * x * env
    # the board under the paper
    thud = np.sin(2 * np.pi * 92 * t) * np.exp(-t * 26) * 0.5
    thud += np.sin(2 * np.pi * 138 * t) * np.exp(-t * 34) * 0.25
    out = out / (np.sqrt(np.mean(out ** 2)) + 1e-9) * 0.5 + thud * 0.4
    return out


def measure(path, target=-14.5):
    """Integrated loudness + true peak of a written wav, from ffmpeg's ebur128."""
    import re, subprocess
    r = subprocess.run(["/workspace/bin/ffmpeg", "-nostats", "-i", str(path),
                        "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    tp = re.findall(r"True peak:\s+(-?[\d.]+) dBTP", r) or re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    return I, (float(tp[-1]) if tp else None)


def finalize(mix, path, target=-14.5, tol=0.2):
    """Land on the loudness target by measured gain, keeping peaks under -1 dBFS.

    `modules.narrate.loudness_to` gets close but its limiter leaves the number
    short (-15.4 the first time); this closes the gap with a measured gain, and
    if that would push a transient over the ceiling it clips only those samples.
    """
    I = tp = None
    for _ in range(4):
        N.write_mix(mix, path)
        I, tp = measure(path)
        if abs(I - target) <= tol:
            break
        g = target - I
        mix = mix * (10 ** (g / 20))
        pk = float(np.max(np.abs(mix)))
        if pk > 0.840:                      # -1.5 dBFS: leaves AAC its headroom
            mix = np.clip(mix, -0.840, 0.840)
    N.write_mix(mix, path)
    I, tp = measure(path)
    return mix, I, tp


def main():
    data = N.synthesize_lines(LINES, OUT, starts=STARTS, total=DUR)
    voice, sr = sf.read(data["voice"])
    if sr != SR:
        raise RuntimeError(f"expected {SR} Hz, got {sr}")
    if voice.ndim > 1:
        voice = voice.mean(1)
    voice = np.asarray(voice, dtype=np.float64)

    mix, minfo = N.mix_voice(voice, EVENTS, bed_rel_db=-22.0)

    # paper hits, scaled against the voice the way the bank events are
    act = np.abs(voice) > 1e-3
    vr = float(np.sqrt(np.mean(voice[act] ** 2))) if act.any() else 0.05
    for i, at in enumerate(PAPER_HITS):
        x = paper_hit(seed=11 + i)
        x = x / (np.sqrt(np.mean(x ** 2)) + 1e-9) * vr * 10 ** (-24.0 / 20)
        s = int(at * SR)
        mix[s:s + len(x)] += x[: max(0, len(mix) - s)]

    mix, lufs = N.loudness_to(mix, -14.5)
    mix, I, tp = finalize(mix, OUT / "mix.wav", -14.5)
    lufs = dict(lufs, final_I=I, final_TP=tp)
    N.write_mix(mix, OUT / "mix.wav")
    rep = N.audio_report(mix, voice, words=sum(len(l.split()) for l in LINES))
    rep.update(lufs=lufs, mix=minfo, lines=LINES, starts=STARTS,
               line_durs=[round(s["b"] - s["a"], 2) for s in data["sentences"]],
               speech_s=data["speech_s"], speech_ratio_voice=data["speech_ratio"],
               paper_hits=PAPER_HITS, total_s=round(len(mix) / SR, 2))
    (OUT / "mix_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(json.dumps(rep, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
