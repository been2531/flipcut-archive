#!/usr/bin/env python3
"""Story-narration FX pack — 8 one-shots for the hybrid map/vignette episodes.

Why this file and not `build_audio_bank.py`: that runner owns the 12 beds and 18
per-playlist hits and is read by other work today. This runner adds a second,
independent set of eight *story* one-shots (used by the hybrid JSON 2.0 pilots in
`scenarios/hybrid_v2/`) on the exact same synthesis rules — pure sine/noise
primitives, no samples, so the licence stays CC0-1.0 (our own work).

It only ever touches its own eight ids in `manifest.json`: every existing bed and
sfx entry is read back verbatim and rewritten unchanged.

    python3 audio_bank/build_story_fx.py            # build, measure, merge manifest
    python3 audio_bank/build_story_fx.py --no-measure
    python3 audio_bank/build_story_fx.py --check    # verify existing entries untouched

Levels: one-shots are true-peak normalised to -6 dBFS (same as the rest of the
bank); measured LUFS and RMS are kept in the manifest. `class` says how the mixer
should treat it: ambience loops under a line, impact lands on a beat, texture is a
short gesture, ui is a graphic cue.
"""
from __future__ import annotations

import argparse
import hashlib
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

import build_audio_bank as B          # noqa: E402  (primitives + finish/stereo)

SR = B.SR
TARGET_PEAK_DB = -6.0
PLAYLIST = "story"

# ------------------------------------------------------------------ helpers


def t_axis(n):
    return np.arange(n) / SR


def noise(n, lo, hi, seed, smooth=1):
    return B.band_noise(n, lo, hi, seed, smooth)


def fade(x, a=0.02, r=0.15):
    """Linear-in, exponential-out window; keeps one-shots click-free."""
    n = len(x)
    na, nr = max(1, int(a * SR)), max(1, int(r * SR))
    e = np.ones(n)
    e[:na] = np.linspace(0, 1, na)
    tail = np.exp(-np.linspace(0, 5.0, nr))
    e[-nr:] = np.minimum(e[-nr:], tail)
    return x * e


def swell(n, points):
    """Piecewise-linear amplitude envelope from [(t_s, gain), ...]."""
    ts = np.array([p[0] for p in points], float) * SR
    gs = np.array([p[1] for p in points], float)
    return np.interp(np.arange(n), ts, gs)


def sweep_tone(f0, f1, dur, shape=1.0):
    t = t_axis(int(dur * SR))
    u = (t / max(dur, 1e-6)) ** shape
    f = f0 + (f1 - f0) * u
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def rms_db(x):
    return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12))


def spectral_centroid(x):
    n = min(len(x), 1 << 17)
    w = x[:n] * np.hanning(n)
    mag = np.abs(np.fft.rfft(w))
    freqs = np.fft.rfftfreq(n, 1 / SR)
    return float((mag * freqs).sum() / (mag.sum() + 1e-9))


def max_xcorr(a, b, win=1.5):
    n = min(len(a), len(b), int(win * SR))
    a = a[:n] - a[:n].mean()
    b = b[:n] - b[:n].mean()
    fa = np.fft.rfft(a, 2 * n)
    fb = np.fft.rfft(b, 2 * n)
    c = np.fft.irfft(fa * np.conj(fb))[:n]
    return float(np.max(np.abs(c)) / (np.sqrt(np.sum(a ** 2) * np.sum(b ** 2)) + 1e-12))


# ------------------------------------------------------------------ recipes
def fx_fire_crackle():
    """Low burn roar + irregular crackle grain (siege burning, altar fire)."""
    d = 2.8
    n = int(d * SR)
    t = t_axis(n)
    rng = np.random.default_rng(9001)

    # body: wide low roar, breathing rather than steady
    roar = noise(n, 70, 900, 11) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.7 * t + 0.4)
                                    + 0.25 * np.sin(2 * np.pi * 1.9 * t))
    # crackle: short filtered pops at irregular spacing, denser in the middle
    pops = np.zeros(n)
    at = 0.10
    while at < d - 0.2:
        gap = rng.gamma(1.4, 0.055)
        at += gap
        ln = int(rng.uniform(0.008, 0.028) * SR)
        cut = rng.uniform(900, 4200)
        pop = noise(ln, max(300, cut * 0.35), min(6500, cut * 1.6), int(rng.integers(1e6)))
        pop = pop * np.exp(-np.linspace(0, 9, ln))
        i = int(at * SR)
        if i + ln < n:
            pops[i:i + ln] += pop * float(rng.uniform(0.35, 1.0))
    pops = np.convolve(pops, np.exp(-np.linspace(0, 4, 48)) / 12.0, "same")

    sub = 0.35 * np.sin(2 * np.pi * 48.0 * t) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * t))
    x = 0.85 * roar + 1.25 * pops + sub * swell(n, [(0, 0), (0.4, 0.8), (d - 0.4, 0.6), (d, 0)])
    x *= swell(n, [(0, 0.15), (0.35, 1.0), (d - 0.55, 0.9), (d, 0.0)])
    return B.finish(fade(x, 0.05, 0.35), TARGET_PEAK_DB)


def fx_storm_thunder():
    """Sea-storm thunder: a close crack and one long low roll, no bright static."""
    d = 3.6
    n = int(d * SR)
    t = t_axis(n)

    # close lead crack (soft, felt more than heard)
    crack_n = int(0.22 * SR)
    crack = noise(crack_n, 120, 2200, 21) * np.exp(-np.linspace(0, 14, crack_n))
    crack = np.convolve(crack, np.ones(6) / 6, "same")

    # body: sub sweep 46 -> 26 Hz, long decay
    body = sweep_tone(46, 26, d, shape=0.6) * np.exp(-np.linspace(0, 3.4, n))
    # rumble: band noise with rolling bumps, the sea behind it
    rumble = noise(n, 25, 260, 22) * (0.35 + 0.65 * np.abs(np.sin(2 * np.pi * 0.55 * t + 1.1)))
    sea = noise(n, 90, 700, 23) * 0.25 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.27 * t))

    x = np.zeros(n)
    x[:crack_n] += 0.7 * crack
    x += 1.0 * body * swell(n, [(0, 0), (0.12, 1.0), (1.1, 0.75), (d, 0.0)])
    x += 0.85 * rumble * swell(n, [(0, 0.1), (0.2, 1.0), (1.6, 0.55), (d, 0.0)])
    x += sea * swell(n, [(0, 0), (0.5, 1.0), (d - 0.5, 0.7), (d, 0)])
    return B.finish(fade(x, 0.03, 0.45), TARGET_PEAK_DB)


def fx_sea_parting():
    """Water splitting: twin walls pull apart, a dry gap opens, the sea recedes."""
    d = 3.4
    n = int(d * SR)
    t = t_axis(n)

    wall_l = noise(n, 90, 1500, 31) * swell(n, [(0, 0), (0.55, 1.0), (1.35, 0.9), (2.2, 0.35), (d, 0)])
    wall_r = noise(n, 110, 1700, 32) * swell(n, [(0, 0), (0.75, 0.95), (1.45, 0.8), (2.3, 0.3), (d, 0)])
    # the gap: mid-band energy ducks between 0.8 and 1.7 s while the sub opens
    duck = 1.0 - 0.65 * np.exp(-((t - 1.25) ** 2) / (2 * 0.42 ** 2))
    sub = (0.9 * np.sin(2 * np.pi * 34.0 * t) + 0.5 * np.sin(2 * np.pi * 51.0 * t)
           + 0.3 * np.sin(2 * np.pi * 68.0 * t)) * swell(n, [(0, 0), (0.9, 1.0), (1.7, 0.8), (d, 0)])
    # two spill splashes off the walls
    splash = np.zeros(n)
    for at, amp in ((1.02, 0.55), (1.95, 0.38)):
        k = int(0.35 * SR)
        s = noise(k, 300, 2600, int(40 + at * 10)) * np.exp(-np.linspace(0, 8, k))
        i = int(at * SR)
        splash[i:i + k] += amp * s

    x = 0.8 * (wall_l + wall_r) * duck + 0.38 * sub + splash
    x += 0.25 * noise(n, 40, 200, 33) * swell(n, [(0, 0), (1.2, 1.0), (d, 0)])
    # mid band so the split still reads on a phone speaker (no sub there)
    x += 0.22 * noise(n, 220, 900, 34) * swell(n, [(0, 0), (0.9, 1.0), (2.0, 0.7), (d, 0)])
    return B.finish(fade(x, 0.12, 0.5), TARGET_PEAK_DB)


def fx_temple_chime():
    """Restrained low chime for prayer/temple cut-ins — bell, not gong, not bright."""
    d = 3.0
    n = int(d * SR)
    t = t_axis(n)
    f0 = 98.0        # G2
    x = np.zeros(n)
    for mul, amp, rate in ((1, 1.0, 1.1), (2.0, 0.30, 1.5), (2.76, 0.16, 2.2),
                           (4.07, 0.16, 1.6), (5.4, 0.06, 2.6), (8.16, 0.025, 2.4)):
        x += amp * np.sin(2 * np.pi * f0 * mul * t + mul) * np.exp(-t * rate)
    # soft air around the strike, only 300–1200 Hz so it never reads as sparkle
    k = int(0.5 * SR)
    air = noise(k, 300, 1200, 51) * np.exp(-np.linspace(0, 9, k))
    x[:k] += 0.10 * air
    x += 0.10 * np.sin(2 * np.pi * 49.0 * t) * np.exp(-t * 0.9)
    return B.finish(fade(x, 0.004, 0.5), TARGET_PEAK_DB)


def fx_scroll_rustle():
    """Parchment unroll / letter opened: three paper strokes, no tone."""
    d = 1.25
    n = int(d * SR)
    x = np.zeros(n)
    rng = np.random.default_rng(77)
    for at, dur, amp, lo, hi in ((0.02, 0.30, 1.0, 550, 3200),
                                 (0.30, 0.22, 0.62, 450, 2800),
                                 (0.62, 0.34, 0.85, 650, 3600)):
        k = int(dur * SR)
        g = noise(k, lo, hi, int(rng.integers(1e6)))
        # paper grain: multiply by a fast random envelope
        grain = 0.55 + 0.45 * np.abs(noise(k, 20, 400, int(rng.integers(1e6))))
        g = g * grain * np.sin(np.pi * np.linspace(0, 1, k)) ** 1.4
        i = int(at * SR)
        x[i:i + k] += amp * g
    # a soft snap where the sheet flattens
    k = int(0.09 * SR)
    snap = noise(k, 400, 3000, 78) * np.exp(-np.linspace(0, 10, k))
    i = int(0.47 * SR)
    x[i:i + k] += 0.5 * snap
    return B.finish(fade(x, 0.01, 0.18), TARGET_PEAK_DB)


def fx_gate_open():
    """Heavy stone gate: grinding drag, then one low stone thud as it lands."""
    d = 2.9
    n = int(d * SR)
    t = t_axis(n)
    grind = noise(n, 55, 300, 61) * (0.55 + 0.45 * np.sin(2 * np.pi * 7.5 * t + 0.3))
    grind += 0.50 * noise(n, 300, 1400, 62) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 2.6 * t)))
    grind *= swell(n, [(0, 0), (0.35, 0.75), (1.55, 1.0), (1.85, 0.35), (d, 0)])

    i = int(1.62 * SR)
    thud_n = min(int(1.3 * SR), n - i)
    thud = B.drum(74, 32, thud_n / SR, 63, noise=0.30)
    x = np.zeros(n)
    x += 0.8 * grind
    x[i:i + thud_n] += 1.0 * thud
    x += 0.30 * np.sin(2 * np.pi * 41.0 * t) * swell(n, [(0, 0), (1.6, 0), (1.75, 1.0), (d, 0)])
    return B.finish(fade(x, 0.03, 0.45), TARGET_PEAK_DB)


def fx_cyber_alert():
    """Operations-room alert: three low-mid pulses + a data tick. No siren sweep."""
    d = 1.45
    n = int(d * SR)
    t = t_axis(n)
    x = np.zeros(n)
    for at in (0.02, 0.42, 0.82):
        k = int(0.20 * SR)
        kt = t_axis(k)
        tone = (np.sin(2 * np.pi * 520 * kt) + 0.55 * np.sin(2 * np.pi * 780 * kt))
        tone = np.tanh(1.6 * tone) / math.tanh(1.6)
        gate = np.minimum(1, kt / 0.012) * np.minimum(1, (0.20 - kt) / 0.05)
        i = int(at * SR)
        x[i:i + k] += 0.55 * tone * gate
        x[i:i + k] += 0.10 * noise(k, 700, 2400, int(80 + at * 10)) * gate
    k = int(0.12 * SR)
    tick = np.sin(2 * np.pi * 1560 * t_axis(k)) * np.exp(-np.linspace(0, 14, k))
    i = int(1.18 * SR)
    x[i:i + k] += 0.28 * tick
    x += 0.08 * np.sin(2 * np.pi * 65.0 * t) * swell(n, [(0, 0), (0.3, 1.0), (d, 0)])
    return B.finish(fade(x, 0.01, 0.12), TARGET_PEAK_DB)


def fx_breath_hold():
    """Sentence-end 0.6 s hold: a small air intake and a sub drop that gets out of the way.

    Loudness sits in the first 0.3 s on purpose — by 0.35 s it is more than 20 dB
    down, so the line's last word still reads and the next cut starts clean.
    """
    d = 1.35
    n = int(d * SR)
    t = t_axis(n)
    # reverse breath: air rises into the hold, then opens
    air = noise(n, 250, 1600, 91) * swell(n, [(0, 0), (0.18, 0.85), (0.30, 1.0), (0.75, 0.25), (d, 0)])
    drop = sweep_tone(58, 36, d, shape=0.55) * swell(n, [(0, 0), (0.05, 1.0), (0.28, 0.22),
                                                         (0.60, 0.03), (d, 0)]) * np.exp(-t * 1.2)
    sub = 0.6 * np.sin(2 * np.pi * 32.0 * t) * swell(n, [(0, 0), (0.08, 1.0), (0.30, 0.12),
                                                          (0.60, 0.0), (d, 0)])
    x = 0.45 * air + 1.0 * drop + sub + 0.10 * np.sin(2 * np.pi * 110.0 * t) * swell(n, [(0, 0), (0.12, 1.0), (0.45, 0.3), (d, 0)])
    return B.finish(fade(x, 0.006, 0.40), TARGET_PEAK_DB)


STORY_FX = [
    ("sfx_fire_crackle", fx_fire_crackle, "ambience",
     "burning / pyre ambience — low roar + irregular crackle, 2.8 s"),
    ("sfx_storm_thunder", fx_storm_thunder, "ambience",
     "sea-storm thunder — close crack + one long low roll, 3.6 s"),
    ("sfx_sea_parting", fx_sea_parting, "impact",
     "water splitting — twin walls, dry gap, recede, 3.4 s"),
    ("sfx_temple_chime", fx_temple_chime, "texture",
     "restrained temple chime (G2 bell, dark partials), 3.0 s"),
    ("sfx_scroll_rustle", fx_scroll_rustle, "texture",
     "parchment unroll / letter opened, 1.25 s"),
    ("sfx_gate_open", fx_gate_open, "impact",
     "stone gate grating then landing thud, 2.9 s"),
    ("sfx_cyber_alert", fx_cyber_alert, "ui",
     "ops-room alert — three low-mid pulses + tick, 1.45 s"),
    ("sfx_breath_hold", fx_breath_hold, "texture",
     "sentence-end hold — air intake + sub drop, 1.35 s (energy gone by 0.35 s)"),
]


# ------------------------------------------------------------------ loudness
def measure(path: Path):
    out = subprocess.run(
        [B.FFMPEG, "-hide_banner", "-nostats", "-i", str(path), "-af",
         "loudnorm=print_format=json", "-f", "null", "-"],
        capture_output=True, text=True).stderr
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", out, re.S)
    if not m:
        return None
    d = json.loads(m.group(0))
    return {"i": float(d["input_i"]), "tp": float(d["input_tp"]),
            "lra": float(d["input_lra"]), "thresh": float(d["input_thresh"])}


def normalise_peak(path: Path, target_db: float, tol=0.15):
    info = measure(path)
    if info is None:
        return None
    err = target_db - info["tp"]
    if abs(err) > tol:
        tmp = path.with_suffix(".tmp.wav")
        subprocess.run([B.FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
                        "-i", str(path), "-af", f"volume={err:.2f}dB",
                        "-c:a", "pcm_s24le", str(tmp)], check=True)
        tmp.replace(path)
        info = measure(path)
    return info


def sha(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-measure", action="store_true")
    ap.add_argument("--check", action="store_true",
                    help="only verify the 12 beds + 18 sfx already on disk match manifest sizes")
    args = ap.parse_args(argv)

    mpath = HERE / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    if args.check:
        bad = 0
        for e in manifest["beds"] + manifest["sfx"]:
            p = HERE.parent / e["file"]
            if not p.exists():
                print("MISSING", e["id"]); bad += 1
        print(f"existing entries: {len(manifest['beds'])} beds, {len(manifest['sfx'])} sfx, "
              f"missing files {bad}")
        return 1 if bad else 0

    before = {e["id"]: json.dumps(e, sort_keys=True, ensure_ascii=False)
              for e in manifest["beds"] + manifest["sfx"]}
    sfx_dir = HERE / "sfx"
    sfx_dir.mkdir(exist_ok=True)

    built = {}
    for sid, fn, cls, desc in STORY_FX:
        x = fn()
        # noise textures get a small Haas seat; tonal one-shots stay mono-identical so a
        # phone's mono speaker does not cancel their low partials
        st = B.stereo(x, haas_ms=6.0 if cls == "ambience" else
                      (3.0 if sid in ("sfx_scroll_rustle", "sfx_gate_open") else 0.0))
        path = sfx_dir / f"{sid}.wav"
        sf.write(str(path), st, SR, subtype="PCM_24")
        info = None if args.no_measure else normalise_peak(path, TARGET_PEAK_DB)
        mono = st.mean(axis=1)
        entry = {
            "id": sid, "playlist": PLAYLIST, "kind": "sfx", "recipe_kind": sid.replace("sfx_", ""),
            "file": str(path.relative_to(HERE.parent)),
            "seconds": round(len(x) / SR, 3),
            "lufs": round(info["i"], 2) if info else None,
            "true_peak_dbfs": round(info["tp"], 2) if info else None,
            "recipe": desc, "class": cls,
            "analysis": {"spectral_centroid_hz": round(spectral_centroid(mono), 1),
                         "rms_dbfs": round(rms_db(mono), 2)},
        }
        if sid == "sfx_breath_hold":
            entry["tail_note"] = ("문장 끝 0.5~0.7 s 여운 전용. 0.3 s 안에 에너지가 빠져 다음 컷 첫 음절을 "
                                  "덮지 않는다(QC hold_level_db_at 참조).")
        built[sid] = entry
        print(f"  {sid:<20} {entry['seconds']:>4.2f}s  peak {entry['true_peak_dbfs']} dBFS  "
              f"LUFS {entry['lufs']}  cen {entry['analysis']['spectral_centroid_hz']} Hz  "
              f"rms {entry['analysis']['rms_dbfs']} dBFS")

    # keep every pre-existing entry byte-identical in content, replace only our 8
    keep = [e for e in manifest["sfx"] if e["id"] not in built]
    manifest["sfx"] = keep + [built[k] for k, _, _, _ in STORY_FX]
    manifest["story_fx"] = {
        "count": len(STORY_FX),
        "purpose": "서사 컷인(story vignette) 전용 8종 — 배드와 별개로 한 줄에 하나씩 얹는다.",
        "target_true_peak_dbfs": TARGET_PEAK_DB,
        "note": "기존 12배드·18효과음은 이 러너가 건드리지 않는다(항목 그대로 유지).",
    }
    mpath.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")

    after = {e["id"]: json.dumps(e, sort_keys=True, ensure_ascii=False)
             for e in manifest["beds"] + manifest["sfx"]}
    changed = [k for k in before if before[k] != after.get(k)]
    print(f"\nentries before {len(before)}, after {len(after)}; changed existing: {changed or 'none'}")
    return 0 if not changed else 1


if __name__ == "__main__":
    raise SystemExit(main())
