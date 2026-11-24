#!/usr/bin/env python3
"""Mix the 15 s test: the five takes on their beat clocks + the repo's own SFX bank.

No music bed: the reference channel has none (its holds sit at -96 dB), and a
15 s motion test is judged on the ink. The SFX are the repo's synthesised
library, so nothing new is shipped with the piece.
"""
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

GGT = Path("/workspace/flipcut-archive/ggt_template")
sys.path.insert(0, str(GGT / "v2core"))
sys.path.insert(0, str(GGT))
SR = 48000
EP = Path("/workspace/work/fb_lite/ep15")
OUT = Path("/workspace/work/fb_lite/audio15")
OUT.mkdir(exist_ok=True)

tl = json.loads((EP / "out" / "master_timeline.json").read_text())
TOTAL = tl["total"]
n = int(round(TOTAL * SR)) + SR // 2
mix = np.zeros(n, dtype=np.float32)


def add(x, at, gain=1.0):
    i = int(round(at * SR))
    if i < 0:
        x = x[-i:]
        i = 0
    j = min(n, i + len(x))
    if j > i:
        mix[i:j] += (np.asarray(x, dtype=np.float32)[: j - i] * gain)


# ---- voice
for b in tl["beats"]:
    i = int(b["id"][1]) - 1
    wav = Path(f"/workspace/work/fb_lite/vo15/c_{i:03d}.wav")
    x, sr = sf.read(str(wav), dtype="float32")
    assert sr == SR, (wav, sr)
    if x.ndim > 1:
        x = x.mean(1)
    add(x, b["speech"][0], 1.0)

# ---- sfx (the repo's bank; the piece carries no new assets)
from modules.narrate import _sfx_bank  # noqa: E402

rng = np.random.default_rng(7)
S = _sfx_bank(n, rng)

# a cut is a cut: one short whoosh under each, quieter than the take
for b in tl["beats"][1:]:
    add(S["whoosh"], b["t0"] - 0.06, 0.20)
add(S["whoosh"], 0.0, 0.14)
# the peel and each ribbon landing
c5 = tl["beats"][4]["t0"]
add(S["whooshL"], c5 + 0.06, 0.26)      # ink leaving the paper
add(S["stamp"], c5 + 0.74, 0.22)        # 730 lands on the board
add(S.get("tick", S["popb"]), c5 + 1.86, 0.20)   # 623 lands
add(S["popb"], c5 + 2.72, 0.24)         # the 107 km tail

# ---- level: takes peak-normalised, then a gentle limiter
def rms_db(x):
    return 20 * np.log10(max(1e-9, float(np.sqrt(np.mean(x ** 2)))))


peak = float(np.max(np.abs(mix)))
mix = mix / max(1e-9, peak) * 0.89
# soft clip anything still over
mix = np.tanh(mix * 1.06) / np.tanh(1.06)
mix = mix / max(1e-9, float(np.max(np.abs(mix)))) * 0.89

st = np.stack([mix, mix], 1)
sf.write(str(OUT / "mix.wav"), st, SR, subtype="PCM_24")
print("mix", round(len(mix) / SR, 3), "s  peak", round(float(np.max(np.abs(mix))), 3),
      "rms dB", round(rms_db(mix), 1))
