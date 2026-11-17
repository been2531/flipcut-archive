"""Supertonic worker: one model load, many clause takes, silence-trimmed 48 kHz mono.

Usage:
    venv-supertonic/bin/python synth_worker.py job.json

job.json: {"texts": [...], "speed": 1.13, "outdir": "...", "voice": "M1", "force": bool}
Optional per-take control (2026-11-17): `speeds` {index: speed} and `force_idx`
[list]. The model's rate follows the sentence, not the number: one Darien beat
came out at 171 wpm beside neighbours at 210-250, which stretched its beat by
3.5 s and dragged every later still out of step with the reference.
Writes <outdir>/c_XXX.wav and <outdir>/takes.json with duration + text.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

job = json.load(open(sys.argv[1]))
texts = job["texts"]
speed = float(job.get("speed", 1.13))
voice = job.get("voice", "M1")
outdir = Path(job["outdir"])
outdir.mkdir(parents=True, exist_ok=True)
force = bool(job.get("force"))
force_idx = set(job.get("force_idx") or [])
speeds = {int(k): float(v) for k, v in (job.get("speeds") or {}).items()}
# supertonic draws its starting latent from np.random; pin it per take so a
# fresh clone re-synthesises the same voice (and the same QC numbers).
seed = int(job.get("seed", 1234))
SR = 48000

import supertonic  # noqa: E402

tts = supertonic.TTS(model="supertonic-3")
style = tts.get_voice_style(voice)

takes = []
for i, text in enumerate(texts):
    sp = speeds.get(i, speed)
    dst = outdir / f"c_{i:03d}.wav"
    meta = {"i": i, "text": text, "wav": str(dst)}
    if dst.is_file() and dst.stat().st_size > 1000 and not (force or i in force_idx):
        w, sr = sf.read(str(dst))
        meta["dur"] = round(len(w) / sr, 3)
        takes.append(meta)
        continue
    np.random.seed(seed + i)
    wav, dur = tts.synthesize(text, voice_style=style, total_steps=12,
                              speed=sp, lang="en", silence_duration=0.0)
    x = np.asarray(wav, dtype=np.float32)
    if x.ndim > 1:  # supertonic returns (channels, samples)
        x = x.mean(0) if x.shape[0] <= 2 else x.mean(1)
    # resample to 48k if needed (supertonic returns 44.1k)
    src_sr = int(getattr(tts, "sample_rate", 0) or 44100)
    if src_sr != SR:
        n = int(round(len(x) * SR / src_sr))
        x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)
    # trim leading/trailing silence at -45 dBFS
    thr = 10 ** (-45 / 20)
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx):
        a = max(0, idx[0] - int(0.008 * SR))
        b = min(len(x), idx[-1] + int(0.02 * SR))
        x = x[a:b]
    sf.write(str(dst), x, SR)
    meta["dur"] = round(len(x) / SR, 3)
    takes.append(meta)

json.dump({"speed": speed, "voice": voice, "sample_rate": SR, "takes": takes},
          open(outdir / "takes.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({"n": len(takes), "total_s": round(sum(t["dur"] for t in takes), 2),
                  "words": sum(len(t["text"].split()) for t in takes)}))
