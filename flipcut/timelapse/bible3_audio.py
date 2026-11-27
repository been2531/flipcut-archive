#!/usr/bin/env python3
"""Step 2 of the Bible 5 Empires v3.1 film: Brian narration + biblical bank bed/sfx.

Bed comes from the CC0 `audio_bank` biblical playlist (no synthesis here):
  bib_temple_sub_60   12 s  temple sub-drone, 60 BPM heart      — 주 베드
  bib_desert_wind_16  16 s  desert wind + distant bells         — 공기층
Both are tiled to the film length and low-passed at 7.5 kHz (상단 7.5 kHz 감쇠),
then sat 22 dB under the voice (간격에서는 +8 dB로 숨을 쉰다).
Accents: bib_shofar on the cover hook, bib_stone_stamp on each arrival.
Master −14.5 LUFS, true peak ≤ −1.0 dBTP.

  python3 bible3_audio.py            # → out_bible_v3/mix.wav + mix_report.json
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bible3_civ as BC          # noqa: E402
import bible3_plan as BP        # noqa: E402

OUT = HERE / "out_bible_v3"
OUT.mkdir(exist_ok=True)
BANK = HERE / "audio_bank"
SR = 48000
FFMPEG = "/workspace/bin/ffmpeg"
PLAN = BP.build([c["sub"] for c in BC.CUTS])
TOTAL = PLAN["total"]
CUTS = PLAN["cuts"]

BED_REL_DB = -22.0          # 보이스 아래 −22 dB
BED_LIFT_DB = 8.0           # 간격에서 +8 dB
LPF_HZ = 7500.0             # 상단 감쇠
TARGET_LUFS = -14.5


# ------------------------------------------------------------------ helpers
def to_wav(src, dst):
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(src),
                    "-ac", "1", "-ar", str(SR), str(dst)], check=True)


def load_mono(path):
    x, sr = sf.read(path)
    if x.ndim > 1:
        x = x.mean(1)
    if sr != SR:
        raise SystemExit(f"{path}: {sr} Hz")
    return x.astype(np.float64)


def tile(x, n):
    out = np.zeros(n)
    L = len(x)
    for i in range(0, n, L):
        seg = x[:min(L, n - i)]
        out[i:i + len(seg)] += seg
    return out


def lowpass(x, hz=LPF_HZ):
    from scipy.signal import butter, sosfilt
    sos = butter(4, hz, btype="low", fs=SR, output="sos")
    return sosfilt(sos, x)


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-12)


def band_db(x, lo, hi):
    """에너지 비(대역/전체)를 dB로 — 7.5 kHz 감쇠 근거."""
    from scipy.signal import butter, sosfilt
    sos = butter(4, [lo, min(hi, SR / 2 - 200)], btype="band", fs=SR, output="sos")
    b = sosfilt(sos, x)
    return round(10 * math.log10((np.mean(b ** 2) + 1e-18) / (np.mean(x ** 2) + 1e-18)), 1)


def measure(path):
    r = subprocess.run([FFMPEG, "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    tp = re.findall(r"True peak:\s+(-?[\d.]+) dBTP", r) or re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    lra = re.findall(r"LRA:\s+(-?[\d.]+) LU", r)
    return I, (float(tp[-1]) if tp else None), (float(lra[-1]) if lra else None)


def write(mix, path):
    pk = float(np.max(np.abs(mix))) or 1.0
    if pk > 0.95:
        mix = mix * (0.95 / pk)
    sf.write(path, np.stack([mix, mix], 1), SR, subtype="PCM_24")


# ------------------------------------------------------------------ main
def main():
    n = int(round(TOTAL * SR))
    t = np.arange(n) / SR

    # ---- voice
    voice = np.zeros(n)
    for cut, rec in zip(CUTS, BP.TTS):
        mp3 = Path(rec["mp3"])
        wav = mp3.with_suffix(".wav")
        if not wav.exists() or wav.stat().st_mtime < mp3.stat().st_mtime:
            to_wav(mp3, wav)
        x = load_mono(wav)
        s = int(cut["line_t0"] * SR)
        seg = x[:max(0, n - s)]
        voice[s:s + len(seg)] += seg
    act = np.abs(voice) > 3e-4
    vr = rms(voice[act]) if act.any() else 0.05
    vp = float(np.max(np.abs(voice))) or 0.5
    rel_rms = lambda db: vr * 10 ** (db / 20.0)
    rel_pk = lambda db: vp * 10 ** (db / 20.0)

    # ---- bed (biblical bank, 7.5 kHz low-pass)
    sub = tile(load_mono(BANK / "beds" / "bib_temple_sub_60.wav"), n)
    air = tile(load_mono(BANK / "beds" / "bib_desert_wind_16.wav"), n)
    sub /= rms(sub)
    air /= rms(air)
    bed = lowpass(0.72 * sub + 0.42 * air)

    # 지속적인 숨 — 보이스가 없는 구간에서 8 dB 올라온다
    env = np.abs(voice)
    k = int(0.12 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    env /= (env.max() + 1e-9)
    act_s = np.clip(env * 6.0, 0, 1) ** 0.7
    gain_db = BED_REL_DB + BED_LIFT_DB * (1.0 - act_s)
    bed_g = bed / rms(bed) * rel_rms(0.0) * 10 ** (gain_db / 20.0)

    # ---- sfx
    sfx = np.zeros(n)
    marks = [("bib_shofar", 0.06, -17.0, "cover hook")]
    for c in CUTS:
        if c["arr_t"]:
            marks.append(("bib_stone_stamp", c["arr_t"], -21.0, f"arrival {c['tag']}"))
    for name, at, db, why in marks:
        x = load_mono(BANK / "sfx" / f"{name}.wav")
        x = x / (np.max(np.abs(x)) + 1e-9) * rel_pk(db)
        s = int(max(0, (at - 0.01) * SR))
        seg = x[:max(0, n - s)]
        sfx[s:s + len(seg)] += seg

    mix = voice + bed_g + sfx
    # tail fade matching the picture (0.45 s)
    kf = int(0.45 * SR)
    mix[-kf:] *= np.linspace(1, 0, kf) ** 1.4

    for _ in range(6):
        write(mix, OUT / "mix.wav")
        I, tp, lra = measure(OUT / "mix.wav")
        if abs(I - TARGET_LUFS) <= 0.08:
            break
        mix = mix * 10 ** ((TARGET_LUFS - I) / 20)
        pk = float(np.max(np.abs(mix)))
        if pk > 0.89:
            mix = np.clip(mix, -0.89, 0.89)
    write(mix, OUT / "mix.wav")
    I, tp, lra = measure(OUT / "mix.wav")

    voice_only = voice * (10 ** ((TARGET_LUFS - I) / 20) if False else 1.0)
    # silence-gap level, for the report
    gaps = np.ones(n, bool)
    for c in CUTS:
        a = int((c["line_t0"] - 0.05) * SR)
        b = int((c["speech_end"] + 0.05) * SR)
        gaps[max(0, a):min(n, b)] = False
    gap_db = 20 * math.log10(rms(mix[gaps]) + 1e-9)
    act_db = 20 * math.log10(rms(voice[act]) * (10 ** ((TARGET_LUFS - I) / 20)) + 1e-9)

    rep = dict(voice="en-US-BrianNeural", rate="+0%", total_s=TOTAL,
               lines=[dict(tag=c["tag"], t=c["line_t0"], text=c["text"]) for c in CUTS],
               bed=dict(sources=["bib_temple_sub_60", "bib_desert_wind_16"],
                        mix="0.72 sub + 0.42 air", lpf_hz=LPF_HZ,
                        rel_db=BED_REL_DB, gap_lift_db=BED_LIFT_DB,
                        hi_band_rel_db_before=band_db(0.72 * sub + 0.42 * air, 7500, 12000),
                        hi_band_rel_db_after=band_db(bed, 7500, 12000)),
               sfx=[dict(id=s, at=a, rel_peak_db=d, why=w) for s, a, d, w in marks],
               lufs=round(I, 2), true_peak=tp, lra=lra,
               voice_rms_dbfs=round(act_db, 1), gap_rms_dbfs=round(gap_db, 1),
               voice_minus_gap_db=round(act_db - gap_db, 1),
               note="bed = bib_temple_sub_60 + bib_desert_wind_16 (CC0, audio_bank), "
                    "low-passed 7.5 kHz, −22 dB under voice, +8 dB in gaps")
    (OUT / "mix_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(json.dumps(rep, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
