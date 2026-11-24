#!/usr/bin/env python3
"""Step 2 of the Bible 5 Empires v3.2 film: Brian narration, tight cuts, low-end hits.

v3.1 과 같은 CC0 `audio_bank` 성경 베드를 쓰되, 문장 사이를 0.05초로 붙이고
컷이 바뀌는 지점마다 저역 붐(합성, 90→38 Hz)을, 도착 지점마다 돌 스탬프를 딱 맞춘다.

  bed   bib_temple_sub_60 (0.72) + bib_desert_wind_16 (0.42) → 7.5 kHz LPF → 보이스 −22 dB
  boom  68→38 Hz 사인 스윕 × exp(-t/0.18) — 광대역 whoosh 없음 (대표님 기준)
  hit   bib_stone_stamp — 유닛 도착 / 영토 번짐 착지
  horn  bib_shofar — 표지 훅
Master −14.5 LUFS.

  python3 bible3b_audio.py            # → out_bible_v32/mix.wav + mix_report.json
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
import bible3b_plan as BQ        # noqa: E402

OUT = HERE / "out_bible_v32"
OUT.mkdir(exist_ok=True)
BANK = HERE / "audio_bank"
SR = 48000
FFMPEG = "/workspace/bin/ffmpeg"
PLAN = BQ.build([c["sub"] for c in BC.CUTS])
TOTAL = PLAN["total"]
CUTS = PLAN["cuts"]

BED_REL_DB = -22.0
BED_LIFT_DB = 8.0
LPF_HZ = 7500.0
TARGET_LUFS = -14.5
BOOM_DB = -19.0          # 컷마다 저역 붐 (보이스 피크 기준)
STAMP_DB = -21.0         # 도착 스탬프
ARROW_DB = -27.0         # 화살표 드로잉 개시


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


def highpass(x, hz=30.0):
    from scipy.signal import butter, sosfilt
    sos = butter(2, hz, btype="high", fs=SR, output="sos")
    return sosfilt(sos, x)


def rms(x):
    return float(np.sqrt(np.mean(x ** 2)) + 1e-12)


def band_db(x, lo, hi):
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


def boom(dur=0.55):
    """저역 붐 — 68→38 Hz 사인 스윕 + 짧은 클릭. 광대역 성분 없음."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 68.0 * np.exp(-t / 0.12) + 38.0
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-t / 0.20) * np.clip(t / 0.006, 0, 1)
    body = np.sin(ph) * env
    body += 0.22 * np.sin(2 * ph) * env ** 1.6
    click = np.exp(-t / 0.010) * np.sin(2 * np.pi * 1180 * t) * 0.10
    return highpass(body + click, 26.0)


def main():
    n = int(round(TOTAL * SR))
    t = np.arange(n) / SR

    voice = np.zeros(n)
    for cut, rec in zip(CUTS, BQ.TTS):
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

    sub = tile(load_mono(BANK / "beds" / "bib_temple_sub_60.wav"), n)
    air = tile(load_mono(BANK / "beds" / "bib_desert_wind_16.wav"), n)
    sub /= rms(sub)
    air /= rms(air)
    bed = lowpass(0.72 * sub + 0.42 * air)
    env = np.abs(voice)
    k = int(0.12 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    env /= (env.max() + 1e-9)
    act_s = np.clip(env * 6.0, 0, 1) ** 0.7
    gain_db = BED_REL_DB + BED_LIFT_DB * (1.0 - act_s)
    bed_g = bed / rms(bed) * rel_rms(0.0) * 10 ** (gain_db / 20.0)

    sfx = np.zeros(n)
    marks = [("bib_shofar", 0.06, -17.0, "cover hook")]
    for c in CUTS:
        if c["i"] > 0:
            marks.append(("__boom", c["t0"], BOOM_DB, f"cut {c['tag']} 전환 붐"))
        if c["arr_t"]:
            marks.append(("bib_stone_stamp", c["arr_t"], STAMP_DB, f"arrival {c['tag']}"))
        if c["i"] > 0 and c["relay"]["arrow"]:
            marks.append(("bib_arrow", c["relay"]["arrow"][0], ARROW_DB,
                          f"arrow {c['tag']}"))
    for name, at, db, why in marks:
        if name == "__boom":
            x = boom()
        else:
            x = load_mono(BANK / "sfx" / f"{name}.wav")
        x = x / (np.max(np.abs(x)) + 1e-9) * rel_pk(db)
        s = int(max(0, (at - 0.01) * SR))
        seg = x[:max(0, n - s)]
        sfx[s:s + len(seg)] += seg

    mix = voice + bed_g + sfx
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

    # ---- 문장 사이 무음 실측 (RMS 게이트 -45 dBFS, 10 ms 창)
    hop = int(0.01 * SR)
    fr = mix[: (len(mix) // hop) * hop].reshape(-1, hop)
    r = np.sqrt((fr ** 2).mean(1) + 1e-18)
    db = 20 * np.log10(r + 1e-12)
    thr = -45.0
    gaps = []
    for a, b in zip(CUTS, CUTS[1:]):
        i0 = int(a["aud1"] / 0.01)
        i1 = int(b["aud0"] / 0.01)
        if i1 > i0:
            seg = db[i0:i1]
            gaps.append(dict(a=a["tag"], b=b["tag"],
                             gap_s=round(b["aud0"] - a["aud1"], 3),
                             silent_s=round(float((seg < thr).sum()) * 0.01, 2),
                             min_db=round(float(seg.min()), 1)))
    max_gap = max(g["silent_s"] for g in gaps) if gaps else 0.0

    rep = dict(voice="en-US-BrianNeural", rate="+0%", total_s=TOTAL,
               lines=[dict(tag=c["tag"], t=c["line_t0"], aud0=c["aud0"], aud1=c["aud1"],
                           text=c["text"]) for c in CUTS],
               bed=dict(sources=["bib_temple_sub_60", "bib_desert_wind_16"],
                        mix="0.72 sub + 0.42 air", lpf_hz=LPF_HZ,
                        rel_db=BED_REL_DB, gap_lift_db=BED_LIFT_DB,
                        hi_band_rel_db_before=band_db(0.72 * sub + 0.42 * air, 7500, 12000),
                        hi_band_rel_db_after=band_db(bed, 7500, 12000)),
               sfx=[dict(id=s if s != "__boom" else "synth_boom", at=round(a, 3),
                         rel_peak_db=d, why=w) for s, a, d, w in marks],
               lufs=round(I, 2), true_peak=tp, lra=lra,
               gaps=gaps, max_silence_s=max_gap,
               note="문장 간 무음 ≤0.05 s 목표 — 실제 믹스의 RMS 게이트(−45 dBFS) 실측")
    (OUT / "mix_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in rep.items() if k != "sfx"}, indent=1, ensure_ascii=False))
    print("sfx", len(marks), "max silence", max_gap)


if __name__ == "__main__":
    main()
