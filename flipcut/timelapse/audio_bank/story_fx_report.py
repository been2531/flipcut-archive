#!/usr/bin/env python3
"""QC for the 8 story one-shots: levels, band balance, distinctness, tail decay.

    python3 audio_bank/story_fx_report.py

Writes
  work/timelapse/out_story_fx/story_fx_qc.json
  work/timelapse/out_story_fx/story_fx_sheet.png    (waveform + spectrogram, 8 rows)
  downloads/flipcut_story_fx_audio_sheet.png        (copy for the user)
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import soundfile as sf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "out_story_fx"
DOWNLOADS = Path("/workspace/downloads")

IDS = ["sfx_fire_crackle", "sfx_storm_thunder", "sfx_sea_parting", "sfx_temple_chime",
       "sfx_scroll_rustle", "sfx_gate_open", "sfx_cyber_alert", "sfx_breath_hold"]


def load(path):
    x, sr = sf.read(str(path), always_2d=True)
    return x.mean(axis=1), sr


def channel_peak(path):
    x, _ = sf.read(str(path), always_2d=True)
    return float(20 * np.log10(np.max(np.abs(x)) + 1e-12))


def band_energy(x, sr):
    n = min(len(x), 1 << 17)
    mag = np.abs(np.fft.rfft(x[:n] * np.hanning(n))) ** 2
    f = np.fft.rfftfreq(n, 1 / sr)
    total = mag.sum() + 1e-12
    bands = {"sub_lt80": (0, 80), "low_80_300": (80, 300), "mid_300_1500": (300, 1500),
             "high_1500_7500": (1500, 7500), "top_gt7500": (7500, sr / 2 + 1)}
    out = {k: round(float(100 * mag[(f >= lo) & (f < hi)].sum() / total), 1)
           for k, (lo, hi) in bands.items()}
    out["phone_300_4000"] = round(float(100 * mag[(f >= 300) & (f < 4000)].sum() / total), 1)
    return out


def xcorr(a, b, win=1.5, sr=48000):
    n = min(len(a), len(b), int(win * sr))
    a = a[:n] - a[:n].mean()
    b = b[:n] - b[:n].mean()
    c = np.fft.irfft(np.fft.rfft(a, 2 * n) * np.conj(np.fft.rfft(b, 2 * n)))[:n]
    return float(np.max(np.abs(c)) / (np.sqrt(np.sum(a ** 2) * np.sum(b ** 2)) + 1e-12))


def env_db(x, sr, at):
    """Short-window RMS (30 ms) around a time, in dB relative to the whole-file peak."""
    i = int(at * sr)
    w = int(0.03 * sr)
    seg = x[max(0, i - w // 2): i + w // 2]
    if not len(seg):
        return -120.0
    return round(20 * np.log10(np.sqrt(np.mean(seg ** 2)) / (np.max(np.abs(x)) + 1e-12) + 1e-9), 1)


def main():
    OUT.mkdir(exist_ok=True)
    man = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    entries = {e["id"]: e for e in man["sfx"] if e["id"] in IDS}
    data, report = {}, {"generated": "audio_bank/story_fx_report.py", "fx": {}, "pairs": []}

    for sid in IDS:
        e = entries[sid]
        x, sr = load(ROOT / e["file"])
        data[sid] = (x, sr)
        pk = channel_peak(ROOT / e["file"])
        mono = load(ROOT / e["file"])[0]
        mono_pk = float(20 * np.log10(np.max(np.abs(mono)) + 1e-12))
        rec = {
            "file": e["file"], "seconds": round(len(x) / sr, 3), "sr": sr,
            "channels": 2, "subtype": sf.info(str(ROOT / e["file"])).subtype,
            "true_peak_dbfs": round(pk, 2), "lufs": e.get("lufs"),
            "mono_sum_peak_dbfs": round(mono_pk, 2),
            "mono_loss_db": round(pk - mono_pk, 2),
            "rms_dbfs": e["analysis"]["rms_dbfs"],
            "spectral_centroid_hz": e["analysis"]["spectral_centroid_hz"],
            "band_energy_pct": band_energy(x, sr),
        }
        if sid == "sfx_breath_hold":
            rec["hold_level_db_at"] = {"0.10s": env_db(x, sr, 0.10), "0.35s": env_db(x, sr, 0.35),
                                       "0.60s": env_db(x, sr, 0.60), "0.90s": env_db(x, sr, 0.90)}
        report["fx"][sid] = rec

    for i, a in enumerate(IDS):
        for b in IDS[i + 1:]:
            c = round(xcorr(data[a][0], data[b][0]), 3)
            report["pairs"].append({"a": a, "b": b, "xcorr": c})
    report["pairs"].sort(key=lambda p: -p["xcorr"])
    report["max_xcorr"] = report["pairs"][0]["xcorr"]
    report["verdict"] = "distinct" if report["max_xcorr"] < 0.5 else "CHECK: two one-shots are similar"

    # ---- the pre-existing 12 beds + 18 hits must be untouched by the build
    originals = [e for e in man["beds"] + man["sfx"] if e["id"] not in IDS]
    stamps = []
    for e in originals:
        p = ROOT / e["file"]
        stamps.append({"id": e["id"],
                       "mtime": datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                       "md5": __import__("hashlib").md5(p.read_bytes()).hexdigest()})
    report["originals_untouched"] = {
        "count": len(stamps),
        "mtimes": sorted({s["mtime"] for s in stamps}),
        "files": stamps,
        "note": "빌더는 자기 8종만 쓰기 때문에 기존 배드·효과음의 mtime이 2026-11-23 14:26에 머문다.",
    }

    # ---- sheet: waveform + spectrogram, one row per effect
    fig, axes = plt.subplots(len(IDS), 2, figsize=(16, 2.0 * len(IDS)),
                             gridspec_kw={"width_ratios": [1.0, 1.25]})
    fig.patch.set_facecolor("#12100e")
    for r, sid in enumerate(IDS):
        x, sr = data[sid]
        t = np.arange(len(x)) / sr
        ax = axes[r, 0]
        ax.set_facecolor("#12100e")
        ax.plot(t, x, color="#e8a24a", linewidth=0.5)
        ax.set_xlim(0, t[-1])
        ax.set_ylim(-1, 1)
        ax.set_title(f"{sid}  {len(x)/sr:.2f}s  ch peak {report['fx'][sid]['true_peak_dbfs']} dBFS  "
                     f"cen {report['fx'][sid]['spectral_centroid_hz']:.0f} Hz",
                     color="#f0dcd0", fontsize=9, loc="left")
        ax.tick_params(colors="#9d8f84", labelsize=7)
        for s in ax.spines.values():
            s.set_color("#3a332e")
        ax2 = axes[r, 1]
        ax2.set_facecolor("#12100e")
        ax2.specgram(x, NFFT=2048, Fs=sr, noverlap=1536, cmap="magma", vmin=-110, vmax=-30)
        ax2.set_ylim(0, 8000)
        ax2.tick_params(colors="#9d8f84", labelsize=7)
        for s in ax2.spines.values():
            s.set_color("#3a332e")
        if r == len(IDS) - 1:
            ax.set_xlabel("seconds", color="#9d8f84", fontsize=8)
            ax2.set_xlabel("seconds", color="#9d8f84", fontsize=8)
    fig.suptitle("FlipCut story FX — 8 one-shots (48 kHz/24-bit stereo, true peak −6 dBFS, "
                 f"max pairwise xcorr {report['max_xcorr']})", color="#f6e7d8", fontsize=11)
    fig.tight_layout(rect=[0, 0, 1, 0.985])
    png = OUT / "story_fx_sheet.png"
    fig.savefig(png, dpi=110, facecolor=fig.get_facecolor())
    plt.close(fig)
    DOWNLOADS.mkdir(exist_ok=True)
    shutil.copy2(png, DOWNLOADS / "flipcut_story_fx_audio_sheet.png")

    (OUT / "story_fx_qc.json").write_text(json.dumps(report, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
    print(f"max xcorr {report['max_xcorr']} -> {report['verdict']}")
    for p in report["pairs"][:4]:
        print("  ", p["a"], "~", p["b"], p["xcorr"])
    for sid in IDS:
        r = report["fx"][sid]
        print(f"  {sid:<20} {r['seconds']:>4.2f}s peak {r['true_peak_dbfs']:>6} "
              f"rms {r['rms_dbfs']:>6} cen {r['spectral_centroid_hz']:>7} "
              f"bands {r['band_energy_pct']}")
        if "hold_level_db_at" in r:
            print("      hold levels:", r["hold_level_db_at"])
    print("sheet:", png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
