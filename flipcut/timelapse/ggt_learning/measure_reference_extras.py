#!/usr/bin/env python3
"""Measure hook, cut rhythm, AV sync, map color/lighting, locator devices,
time markers, path lines, endings, and camera easing on GGT + Coggnize
reference Shorts vs our renders.

Script-only (no AI, no xAI API). Only measured values are written. Items that
cannot be measured reliably here are flagged `unmeasured` or `low_confidence`
so the request doc can hand them to Pickle with a method.

Usage:
  python3 measure_reference_extras.py --out OUT_DIR
  python3 measure_reference_extras.py --out OUT_DIR --ours a.mp4 b.mp4
  python3 measure_reference_extras.py --out OUT_DIR --summarize-only
  python3 measure_reference_extras.py --out OUT_DIR --videos ggt
  python3 measure_reference_extras.py --out OUT_DIR --only RFJhzBwVFSs

Paths: FLIPCUT_GGT_REF_DIR (default /workspace/research/ggt_refs);
Japan RFJ is in the sibling ggt_japan/ directory; Coggnize in sibling coggnize_refs/.
Typography tracks (years/dates) are read from
flipcut/research/evidence/text_typography/data/tracks_{ref6,ours}.json when present.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
from scipy import signal

try:  # audio-only dependency: the camera/motion measurements below do not need it
    import librosa
except Exception:  # pragma: no cover - host without librosa still measures motion
    librosa = None

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ggt_env as GE  # noqa: E402
import segment_scenes as SS  # noqa: E402

REF_DIR = Path(os.environ.get("FLIPCUT_GGT_REF_DIR") or "/workspace/research/ggt_refs")
JAPAN = REF_DIR.parent / "ggt_japan" / "RFJhzBwVFSs.mp4"
COG_DIR = REF_DIR.parent / "coggnize_refs"
TYPO_DIR = HERE.parent.parent / "research" / "evidence" / "text_typography" / "data"
SUBS = REF_DIR / "subs"

GGT6 = ["RFJhzBwVFSs", "6yqQ2N7Yy1Q", "DjhZuN0woDY", "FmWxPKSGdms", "mtXDt-TJht4", "odfKkOyob24"]
COG4 = ["DB7JrTfqbpE", "LCHCTQCA7YY", "OwwIxhPXheI", "sBbMTPhw91U"]
DEFAULT_OURS = [
    Path("/workspace/ggt_learning_test_output/upload_pr_fix/red_sea.mp4"),
    Path("/workspace/ggt_learning_test_output/upload_pr_fix/panama_canal.mp4"),
    Path("/workspace/ggt_learning_test_output/full_redsea_bab_el_mandeb_v8c.mp4"),
]
MAP_Y0, MAP_Y1 = 0.08, 0.66


def pct(vals, q):
    a = np.asarray([float(v) for v in vals if v is not None and np.isfinite(v)], dtype=float)
    if a.size == 0:
        return None
    return round(float(np.percentile(a, q)), 4)


def stats(vals, nd=3):
    a = np.asarray([float(v) for v in vals if v is not None and np.isfinite(v)], dtype=float)
    if a.size == 0:
        return None
    return {
        "n": int(a.size),
        "median": round(float(np.median(a)), nd),
        "p10": round(float(np.percentile(a, 10)), nd),
        "p90": round(float(np.percentile(a, 90)), nd),
        "min": round(float(a.min()), nd),
        "max": round(float(a.max()), nd),
    }


def hex_of(bgr):
    b, g, r = [int(round(x)) for x in bgr]
    return f"#{r:02X}{g:02X}{b:02X}"


def counterish(items):
    d = {}
    for i in items:
        d[i] = d.get(i, 0) + 1
    return d


def video_path(vid: str) -> Path:
    if vid == "RFJhzBwVFSs":
        return JAPAN
    p = REF_DIR / f"ref_{vid}.mp4"
    if p.exists():
        return p
    p = COG_DIR / f"{vid}.mp4"
    if p.exists():
        return p
    hits = list(REF_DIR.glob(f"*{vid}*.mp4")) + list(COG_DIR.glob(f"{vid}.mp4"))
    if hits:
        return hits[0]
    raise FileNotFoundError(vid)


def ours_id(mp4: Path) -> str:
    if mp4.stem.startswith("full_redsea"):
        return "ours_" + mp4.stem
    if mp4.parent.name in {"upload_pr_fix", "upload_main"}:
        return f"ours_{mp4.parent.name}_{mp4.stem}"
    return "ours_" + mp4.stem


# ------------------------------ captions / narration ------------------------------
def caption_events(vid: str):
    for cand in (SUBS / f"{vid}.en.json3", REF_DIR / f"ref_{vid}.en.json3", REF_DIR / f"ref_{vid}.en-orig.json3"):
        if cand.exists():
            ev = json.loads(cand.read_text()).get("events", [])
            out = []
            for e in ev:
                txt = " ".join(s.get("utf8", "") for s in e.get("segs", [])).strip()
                if not txt:
                    continue
                out.append((e["tStartMs"] / 1000.0, (e["tStartMs"] + e.get("dDurationMs", 0)) / 1000.0, txt))
            return out
    return []


def first_caption_word(events):
    for t0, t1, txt in events:
        clean = re.sub(r"\[.*?\]", "", txt).strip()
        if clean:
            return {"t": round(t0, 3), "text": clean[:80], "source": "caption"}
    return None


def ours_first_word(mp4: Path):
    f = mp4.with_name(mp4.stem + ".narration_meta.json")
    if not f.exists():
        return None, []
    words = json.loads(f.read_text()).get("words", [])
    wins = [(w["t0"], w["t0"] + w.get("dur", 0), w["text"]) for w in words]
    first = None
    if words:
        first = {"t": round(float(words[0]["t0"]), 3), "text": words[0]["text"], "source": "narration_meta"}
    return first, wins


# ------------------------------ audio ------------------------------
def extract_audio(mp4: Path, sr: int = 22050) -> np.ndarray:
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", str(sr),
           "-f", "f32le", "-acodec", "pcm_f32le", "-"]
    raw = subprocess.run(cmd, capture_output=True, timeout=180).stdout
    return np.frombuffer(raw, dtype=np.float32)


def ebur128(mp4: Path, t0: float | None = None, t1: float | None = None):
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "info"]
    if t0 is not None:
        cmd += ["-ss", f"{t0:.3f}"]
    cmd += ["-i", str(mp4)]
    if t0 is not None and t1 is not None:
        cmd += ["-t", f"{max(0.05, t1 - t0):.3f}"]
    cmd += ["-vn", "-ac", "2", "-ar", "48000", "-filter_complex", "ebur128=peak=true", "-f", "null", "-"]
    err = subprocess.run(cmd, capture_output=True, text=True, timeout=180).stderr
    out = {"integrated_lufs": None, "lra_lu": None, "true_peak_dbtp": None, "raw_ok": False}
    integ = re.findall(r"Integrated loudness:\s*([+-]?\d+(?:\.\d+)?)\s*LUFS", err)
    if not integ:
        integ = re.findall(r"\bI:\s*([+-]?\d+(?:\.\d+)?)\s*LUFS", err)
    lra = re.findall(r"Loudness range:\s*([+-]?\d+(?:\.\d+)?)\s*LU", err)
    if not lra:
        lra = re.findall(r"\bLRA:\s*([+-]?\d+(?:\.\d+)?)\s*LU", err)
    peak = re.findall(r"True peak:\s*([+-]?\d+(?:\.\d+)?)\s*dB(?:TP|FS)", err)
    if not peak:
        peak = re.findall(r"Peak:\s*([+-]?\d+(?:\.\d+)?)\s*dB(?:TP|FS)", err)
    if integ:
        out["integrated_lufs"] = round(float(integ[-1]), 2)
        out["raw_ok"] = True
    if lra:
        out["lra_lu"] = round(float(lra[-1]), 2)
    if peak:
        out["true_peak_dbtp"] = round(float(peak[-1]), 2)
    return out


def speech_windows_from_events(events, duration):
    wins = []
    for t0, t1, txt in events:
        clean = re.sub(r"\[.*?\]", "", txt).strip()
        if clean and (t1 - t0) >= 0.05:
            wins.append((max(0.0, t0), min(duration, t1)))
    return wins


def merge_windows(wins, gap=0.15):
    if not wins:
        return []
    wins = sorted(wins)
    out = [list(wins[0])]
    for a, b in wins[1:]:
        if a <= out[-1][1] + gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def invert_windows(wins, duration):
    cur, out = 0.0, []
    for a, b in wins:
        if a > cur + 0.05:
            out.append((cur, a))
        cur = max(cur, b)
    if duration > cur + 0.05:
        out.append((cur, duration))
    return out


def rms_of_windows(y, sr, wins):
    segs = []
    for a, b in wins:
        i0, i1 = int(a * sr), int(b * sr)
        if i1 > i0 + 32:
            segs.append(y[i0:i1])
    if not segs:
        return None
    cat = np.concatenate(segs)
    return round(float(np.sqrt(np.mean(cat ** 2))), 5)


def band_rms_series(y, sr, lo, hi, hop=512, n_fft=2048):
    if librosa is None:
        raise RuntimeError("librosa is required for audio measurements (pip install librosa)")
    s = librosa.stft(y, n_fft=n_fft, hop_length=hop)
    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    mask = (freqs >= lo) & (freqs <= hi)
    mag = np.abs(s[mask, :])
    rms = np.sqrt(np.mean(mag ** 2, axis=0) + 1e-12)
    times = librosa.frames_to_time(np.arange(rms.size), sr=sr, hop_length=hop, n_fft=n_fft)
    return times, rms


def acoustic_speech_onset(y, sr):
    if librosa is None:
        raise RuntimeError("librosa is required for audio measurements (pip install librosa)")
    """First time a speech-band envelope stays up for >=180 ms.

    Music beds can still trigger this; caption/narration time is the preferred
    'first spoken word' and this is a cross-check.
    """
    if y.size < sr // 2:
        return None
    b, a = signal.butter(4, [300 / (sr / 2), 3500 / (sr / 2)], btype="band")
    try:
        sp = signal.filtfilt(b, a, y)
    except Exception:
        sp = y
    hop = int(sr * 0.02)
    win = int(sr * 0.04)
    n = max(1, (sp.size - win) // hop)
    env = np.array([np.sqrt(np.mean(sp[i * hop:i * hop + win] ** 2)) for i in range(n)])
    if env.size < 10:
        return None
    med0 = float(np.median(env[: min(4, env.size)]))
    p95 = float(np.percentile(env, 95))
    thr = max(3.0 * (med0 + 1e-5), 0.12 * p95, 0.004)
    run, first = 0, None
    need = int(0.18 / 0.02)
    for i, v in enumerate(env):
        if v >= thr:
            run += 1
            if run >= need:
                first = (i - need + 1) * 0.02
                break
        else:
            run = 0
    return None if first is None else round(float(first), 3)



def acoustic_pause_windows(y, sr, min_s=0.45):
    if librosa is None:
        raise RuntimeError("librosa is required for audio measurements (pip install librosa)")
    """Intervals where the speech-band envelope stays below a threshold for >= min_s.

    Used as music-only (or near-pause) windows when captions cover almost the whole Short.
    """
    if y.size < sr:
        return []
    b, a = signal.butter(4, [300 / (sr / 2), 3500 / (sr / 2)], btype="band")
    try:
        sp = signal.filtfilt(b, a, y)
    except Exception:
        sp = y
    hop = int(sr * 0.02)
    win = int(sr * 0.04)
    n = max(1, (sp.size - win) // hop)
    env = np.array([np.sqrt(np.mean(sp[i * hop:i * hop + win] ** 2)) for i in range(n)])
    if env.size < 10:
        return []
    thr = float(np.percentile(env, 25))
    # never let the threshold sit above a quiet but real pause; cap at 0.35*median
    thr = min(thr, 0.45 * float(np.median(env)) + 1e-5)
    low = env <= max(thr, 1e-5)
    wins, i = [], 0
    while i < low.size:
        if not low[i]:
            i += 1
            continue
        j = i
        while j < low.size and low[j]:
            j += 1
        dur = (j - i) * 0.02
        if dur >= min_s:
            wins.append((round(i * 0.02, 3), round(j * 0.02, 3)))
        i = j
    return wins


def audio_onsets_and_beats(y, sr):
    if librosa is None:
        raise RuntimeError("librosa is required for audio measurements (pip install librosa)")
    onsets = librosa.onset.onset_detect(y=y, sr=sr, units="time", backtrack=True, delta=0.07)
    try:
        tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
        tempo = float(np.atleast_1d(tempo)[0])
        beats = np.asarray(beats, dtype=float)
    except Exception:
        tempo, beats = None, np.array([])
    return np.asarray(onsets, dtype=float), (round(tempo, 2) if tempo else None), beats


def ebur128_windows(mp4: Path, wins, duration, label):
    wins = [(a, b) for a, b in wins if (b - a) >= 0.12]
    if not wins:
        return {"label": label, "integrated_lufs": None, "total_s": 0.0, "n_windows": 0}
    wins = sorted(wins, key=lambda w: -(w[1] - w[0]))
    total = sum(b - a for a, b in wins)
    if total < 0.5:
        return {"label": label, "integrated_lufs": None, "total_s": round(total, 3), "n_windows": len(wins),
                "note": "too_short_for_lufs"}
    longest = max(wins, key=lambda w: w[1] - w[0])
    use = longest if (longest[1] - longest[0]) >= 1.0 else wins[0]
    r = ebur128(mp4, use[0], use[1])
    r["label"] = label
    r["total_s"] = round(use[1] - use[0], 3)
    r["n_windows"] = 1
    r["window_mode"] = "longest_or_first_usable"
    return r


# ------------------------------ color / lighting ------------------------------
def map_band(fr):
    h, w = fr.shape[:2]
    return fr[int(h * MAP_Y0):int(h * MAP_Y1)]


def sea_land_masks(bgr):
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    sea = ((h >= 80) & (h <= 135) & (s >= 35) & (v >= 20) & (v <= 230))
    land_hue = ((h <= 50) | ((h >= 20) & (h <= 85)))
    land = (~sea) & (v >= 28) & (v <= 220) & (((s >= 25) & land_hue) | ((s < 25) & (v >= 50) & (v <= 180)))
    textish = (v >= 230) & (s <= 40)
    sea = sea & ~textish
    land = land & ~textish
    return sea, land, hsv


def vignette_ratio(fr):
    h, w = fr.shape[:2]
    v = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)[..., 2].astype(np.float32)
    y1 = int(h * 0.70)
    vv = v[:y1]
    hh, ww = vv.shape
    cy, cx = hh // 2, ww // 2
    ry, rx = int(hh * 0.18), int(ww * 0.18)
    yy, xx = np.ogrid[:hh, :ww]
    center = (yy - cy) ** 2 / max(ry, 1) ** 2 + (xx - cx) ** 2 / max(rx, 1) ** 2 <= 1
    m = 0.10
    corners = np.zeros_like(vv, dtype=bool)
    corners[: int(hh * m), : int(ww * m)] = True
    corners[: int(hh * m), -int(ww * m):] = True
    corners[-int(hh * m):, : int(ww * m)] = True
    corners[-int(hh * m):, -int(ww * m):] = True
    c = float(np.median(vv[center])) if center.any() else float("nan")
    k = float(np.median(vv[corners])) if corners.any() else float("nan")
    ratio = (k / c) if c > 1 else None
    return {"ratio": None if ratio is None else round(ratio, 4),
            "center_v": round(c, 1), "corner_v": round(k, 1)}


def focus_brighten(band, sea, land):
    mask = sea | land
    v = cv2.cvtColor(band, cv2.COLOR_BGR2HSV)[..., 2].astype(np.float32)
    if int(mask.sum()) < 500:
        return {"delta_v": None, "core_v": None, "surround_v": None, "core_frac": None}
    blur = cv2.GaussianBlur(v, (0, 0), 12)
    usable = blur[mask]
    thr = float(np.percentile(usable, 80))
    core = mask & (blur >= thr)
    surround = mask & ~core
    core_v = float(np.median(v[core])) if core.any() else None
    sur_v = float(np.median(v[surround])) if surround.any() else None
    delta = (core_v - sur_v) if (core_v is not None and sur_v is not None) else None
    return {
        "delta_v": None if delta is None else round(delta, 2),
        "core_v": None if core_v is None else round(core_v, 1),
        "surround_v": None if sur_v is None else round(sur_v, 1),
        "core_frac": round(float(core.mean()), 3),
    }


def color_stats_from_frames(frames):
    sea_pix, land_pix = [], []
    sat_all, v_all = [], []
    vig, focus = [], []
    for fr in frames:
        band = map_band(fr)
        sea, land, hsv = sea_land_masks(band)
        s, v = hsv[..., 1].astype(np.float32), hsv[..., 2].astype(np.float32)
        sat_all.append(float(np.median(s)))
        v_all.append(float(np.median(v)))
        if int(sea.sum()) >= 200:
            sea_pix.append(band[sea])
        if int(land.sum()) >= 200:
            land_pix.append(band[land])
        vig.append(vignette_ratio(fr))
        focus.append(focus_brighten(band, sea, land))

    def pack_pixels(chunks):
        if not chunks:
            return None
        pix = np.concatenate(chunks, axis=0)
        if pix.shape[0] > 200_000:
            rng = np.random.default_rng(0)
            pix = pix[rng.choice(pix.shape[0], 200_000, replace=False)]
        med = np.median(pix, axis=0)
        hsv = cv2.cvtColor(med.astype(np.uint8).reshape(1, 1, 3), cv2.COLOR_BGR2HSV)[0, 0]
        return {
            "n_pixels": int(sum(c.shape[0] for c in chunks)),
            "median_bgr": [int(round(x)) for x in med],
            "median_hex": hex_of(med),
            "median_h": int(hsv[0]),
            "median_s": int(hsv[1]),
            "median_v": int(hsv[2]),
        }

    return {
        "sea": pack_pixels(sea_pix),
        "land": pack_pixels(land_pix),
        "map_band_median_sat": stats(sat_all, 1),
        "map_band_median_v": stats(v_all, 1),
        "vignette_corner_over_center_v": stats([x["ratio"] for x in vig], 3),
        "highlight": stats([x["delta_v"] for x in focus], 2),
        "highlight_surround_v": stats([x["surround_v"] for x in focus], 1),
        "highlight_core_v": stats([x["core_v"] for x in focus], 1),
        "method": ("hsv_sea_h80-135_s>=35; land complementary tan/green; "
                   "vignette=corner/center V; highlight=p80 blur blob vs remainder"),
    }


# ------------------------------ locators ------------------------------
def detect_inset_candidates(fr):
    """Corner rectangle with a strong border and map-like interior. Candidates only."""
    h, w = fr.shape[:2]
    gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
    edges = cv2.dilate(cv2.Canny(gray, 60, 160), np.ones((3, 3), np.uint8))
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cands = []
    for c in contours:
        x, y, bw, bh = cv2.boundingRect(c)
        area = bw * bh
        if area < 0.02 * w * h or area > 0.28 * w * h:
            continue
        ar = bw / max(bh, 1)
        if not (0.45 <= ar <= 2.4):
            continue
        cx, cy = x + bw / 2, y + bh / 2
        cornerish = (cx < 0.40 * w or cx > 0.60 * w) and (cy < 0.45 * h or cy > 0.55 * h)
        if not cornerish or y > 0.70 * h:
            continue
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.04 * peri, True)
        if len(approx) < 4 or len(approx) > 8:
            continue
        roi = fr[y:y + bh, x:x + bw]
        sea, land, _ = sea_land_masks(roi)
        mapish = float(sea.mean() + land.mean())
        if mapish < 0.25:
            continue
        cands.append({
            "x_pct": round(100 * x / w, 1), "y_pct": round(100 * y / h, 1),
            "w_pct": round(100 * bw / w, 1), "h_pct": round(100 * bh / h, 1),
            "mapish": round(mapish, 3),
        })
    cands.sort(key=lambda d: -d["w_pct"] * d["h_pct"])
    kept = []
    for c in cands:
        if any(abs(c["x_pct"] - k["x_pct"]) < 8 and abs(c["y_pct"] - k["y_pct"]) < 8 for k in kept):
            continue
        kept.append(c)
        if len(kept) >= 3:
            break
    return kept


def detect_globe_candidate(fr):
    h, w = fr.shape[:2]
    small = cv2.resize(fr, (w // 2, h // 2))
    gray = cv2.medianBlur(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), 5)
    min_r = int(0.16 * min(small.shape[:2]))
    max_r = int(0.55 * min(small.shape[:2]))
    circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, dp=1.2, minDist=min_r,
                               param1=120, param2=28, minRadius=min_r, maxRadius=max_r)
    if circles is None:
        return None
    c = circles[0][0]
    r_frac = float((c[2] * 2) / min(h, w))
    return {"r_frac_of_min_side": round(r_frac, 3),
            "cy_pct": round(100.0 * (c[1] * 2) / h, 1),
            "cx_pct": round(100.0 * (c[0] * 2) / w, 1)}


# ------------------------------ path lines ------------------------------
def stroke_width_px(mask, scale_to_1920):
    if mask.sum() < 40:
        return None
    dist = cv2.distanceTransform(mask.astype(np.uint8), cv2.DIST_L2, 3)
    ker = np.ones((3, 3), np.uint8)
    mx = cv2.dilate(dist, ker)
    skel = (dist == mx) & (dist >= 0.8) & (mask.astype(bool))
    vals = dist[skel]
    if vals.size < 15:
        vals = dist[mask.astype(bool) & (dist > 0)]
    if vals.size < 10:
        return None
    med = float(np.median(vals)) * 2.0
    return round(med * scale_to_1920, 2)


def color_class_masks(band):
    hsv = cv2.cvtColor(band, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    classes = {
        "gold": (h >= 12) & (h <= 40) & (s >= 90) & (v >= 110),
        "red": ((h <= 8) | (h >= 170)) & (s >= 110) & (v >= 90),
        "cyan": (h >= 80) & (h <= 110) & (s >= 80) & (v >= 120),
        "white": (s <= 50) & (v >= 200),
    }
    out = {}
    for name, m in classes.items():
        u8 = m.astype(np.uint8)
        opened = cv2.morphologyEx(u8, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
        thin = u8 & (1 - opened)
        thin = cv2.morphologyEx(thin, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        out[name] = thin
    return out


def dashed_score(mask):
    if mask.sum() < 40:
        return None
    num, labels, stats_, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
    areas = stats_[1:, cv2.CC_STAT_AREA]
    if areas.size < 3:
        return {"style": "solid_or_short", "n_components": int(areas.size), "confidence": "low"}
    mid = areas[(areas >= 8) & (areas <= 400)]
    large = areas[areas > 400]
    if mid.size >= 5 and large.size <= 1:
        return {"style": "dashed_candidate", "n_mid": int(mid.size), "n_large": int(large.size),
                "median_comp_area": int(np.median(mid)), "confidence": "low"}
    if large.size >= 1 and mid.size <= 3:
        return {"style": "solid_candidate", "n_mid": int(mid.size), "n_large": int(large.size),
                "confidence": "low"}
    return {"style": "unclear", "n_mid": int(mid.size), "n_large": int(large.size), "confidence": "low"}


def path_metrics_on_frames(frames, src_h):
    scale = 1920.0 / src_h
    per_class = defaultdict(list)
    dashed = defaultdict(list)
    for fr in frames:
        band = map_band(fr)
        masks = color_class_masks(band)
        for name, m in masks.items():
            frac = float(m.mean())
            if frac < 0.0004:
                continue
            w_px = stroke_width_px(m, scale)
            if w_px is not None:
                per_class[name].append({"width_px_1080x1920": w_px, "frac": round(frac, 5)})
            d = dashed_score(m)
            if d:
                dashed[name].append(d)
    out = {}
    for name, rows in per_class.items():
        widths = [r["width_px_1080x1920"] for r in rows]
        out[name] = {
            "width_px_1080x1920": stats(widths, 2),
            "width_pct_frame_w": stats([100.0 * w / 1080.0 for w in widths], 3),
            "n_frames_with_stroke": len(rows),
            "dashed_votes": counterish([d["style"] for d in dashed.get(name, [])]),
        }
    return out


def draw_on_events(thin_series, fps, min_s=0.35, max_s=3.0):
    if len(thin_series) < 8:
        return []
    t = np.array([r["t"] for r in thin_series], float)
    y = np.array([r["thin"] for r in thin_series], float)
    ys = np.convolve(y, np.ones(3) / 3, mode="same")
    ev, i = [], 1
    while i < len(ys) - 3:
        dy = ys[i] - ys[i - 1]
        if dy > 0.0008 and ys[i] > ys[max(0, i - 3):i].mean() + 0.0005:
            j, peak = i, ys[i]
            while j < len(ys) - 1 and ys[j + 1] + 1e-6 >= ys[j] * 0.98 and (ys[j + 1] >= peak * 0.9 or ys[j + 1] >= ys[j]):
                j += 1
                peak = max(peak, ys[j])
                if (t[j] - t[i]) > max_s:
                    break
            dur = t[j] - t[max(0, i - 1)]
            gain = peak - ys[max(0, i - 1)]
            if min_s <= dur <= max_s and gain >= 0.0012:
                ev.append({"t0": round(float(t[max(0, i - 1)]), 3), "t1": round(float(t[j]), 3),
                           "dur_s": round(float(dur), 3), "gain_frac": round(float(gain), 5)})
            i = j + 1
            continue
        i += 1
    kept = []
    for e in ev:
        if kept and e["t0"] - kept[-1]["t0"] < 0.3:
            continue
        kept.append(e)
    return kept


# ------------------------------ easing ------------------------------
def camera_moves(rows, fps, min_s=0.45):
    def speed(r):
        z = abs(r["zoom"]) if r.get("zoom") is not None else 0.0
        p = r["pan"] if r.get("pan") is not None else 0.0
        return float(np.hypot(z / 200.0, p))

    moves, i, n = [], 0, len(rows)
    while i < n:
        if rows[i].get("zoom") is None or speed(rows[i]) < 0.04:
            i += 1
            continue
        j = i
        while j < n and rows[j].get("zoom") is not None and speed(rows[j]) >= 0.025:
            j += 1
        dur = (j - i) / fps
        if dur >= min_s:
            seg = rows[i:j]
            disp = [0.0]
            zooms, pans = [], []
            for a in seg:
                dt = 1.0 / fps
                z = (a["zoom"] or 0.0) / 100.0
                p = a["pan"] or 0.0
                disp.append(disp[-1] + float(np.hypot(z, p)) * dt)
                zooms.append(a["zoom"] or 0.0)
                pans.append(p)
            D = disp[-1]
            if D >= 0.03:
                arr = np.array(disp[1:], float)
                arr = arr / arr[-1]
                tt = np.linspace(0, 1, arr.size)
                lin, ease = tt, 3 * tt ** 2 - 2 * tt ** 3
                rmse_lin = float(np.sqrt(np.mean((arr - lin) ** 2)))
                rmse_ease = float(np.sqrt(np.mean((arr - ease) ** 2)))
                t50 = float(tt[np.searchsorted(arr, 0.5)]) if arr[-1] >= 0.5 else None
                vel = np.gradient(arr, tt) if arr.size >= 3 else np.array([0.0])
                peak = float(np.max(np.abs(vel))) + 1e-9
                k = max(1, arr.size // 5)
                v0 = float(np.mean(np.abs(vel[:k]))) / peak
                v1 = float(np.mean(np.abs(vel[-k:]))) / peak
                kind = "zoom" if np.median(np.abs(zooms)) >= np.median(np.abs(pans)) * 100 else "pan"
                moves.append({
                    "t0": round(seg[0]["t"], 3), "t1": round(seg[-1]["t"], 3),
                    "dur_s": round(dur, 3), "kind": kind,
                    "median_zoom_pct_s": round(float(np.median(zooms)), 2),
                    "median_pan_H_s": round(float(np.median(pans)), 3),
                    "t50": None if t50 is None else round(t50, 3),
                    "v_start_over_peak": round(v0, 3), "v_end_over_peak": round(v1, 3),
                    "rmse_linear": round(rmse_lin, 4), "rmse_ease_inout": round(rmse_ease, 4),
                    "closer_to": "ease_inout" if rmse_ease < rmse_lin else "linear",
                })
        i = max(j, i + 1)
    return moves


def first_motion(rows, mae_thr=2.2, zoom_thr=6.0, pan_thr=0.03, need=2):
    run = 0
    for i, r in enumerate(rows):
        if i == 0:
            continue
        moving = (r.get("mae", 0) >= mae_thr
                  or (r.get("zoom") is not None and abs(r["zoom"]) >= zoom_thr)
                  or (r.get("pan") is not None and r["pan"] >= pan_thr))
        if moving:
            run += 1
            if run >= need:
                return round(rows[i - need + 1]["t"], 3)
        else:
            run = 0
    return None


def opening_composition(fr):
    h, w = fr.shape[:2]
    sea, land, hsv = sea_land_masks(map_band(fr))
    land_u8 = land.astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(land_u8, connectivity=8)
    largest = int(st[1:, cv2.CC_STAT_AREA].max()) if n > 1 else 0
    top = fr[: int(h * 0.32)]
    bright = float((cv2.cvtColor(top, cv2.COLOR_BGR2GRAY) >= 210).mean())
    band = map_band(fr)
    g = cv2.cvtColor(band, cv2.COLOR_BGR2GRAY).astype(np.float32)
    en = np.abs(cv2.Laplacian(g, cv2.CV_32F, ksize=3))
    ys, xs = np.indices(en.shape)
    wsum = float(en.sum()) + 1e-6
    cy = float((ys * en).sum() / wsum)
    cx = float((xs * en).sum() / wsum)
    return {
        "sea_frac_map_band": round(float(sea.mean()), 4),
        "land_frac_map_band": round(float(land.mean()), 4),
        "largest_land_frac_of_map_band": round(largest / max(land.size, 1), 4),
        "top32_bright_frac": round(bright, 4),
        "detail_centroid_cx_pct": round(cx / w * 100, 1),
        "detail_centroid_cy_pct": round((MAP_Y0 * h + cy) / h * 100, 1),
        "mean_luma": round(float(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).mean()), 1),
    }


def hook_zoom_series(rows_hi):
    cum, cums = 1.0, []
    for r in rows_hi:
        s = r.get("scale") or 1.0
        if 0.5 <= s <= 2.0:
            cum *= s
        cums.append(cum)
    if not cums:
        return None
    return {
        "net_scale_0_to_3s": round(float(cums[-1]), 3),
        "max_scale_vs_start": round(float(max(cums) / cums[0]), 3),
        "min_scale_vs_start": round(float(min(cums) / cums[0]), 3),
    }


# ------------------------------ typography time markers ------------------------------
def load_typo_tracks():
    out = {}
    for name in ("tracks_ref6.json", "tracks_ours.json"):
        path = TYPO_DIR / name
        if not path.exists():
            continue
        for item in json.loads(path.read_text()):
            out[item["vid"]] = item["tracks"]
    return out


def time_markers_from_tracks(vid, tracks_by_vid, typo_vid_aliases):
    tracks, used = [], None
    for k in list(typo_vid_aliases) + [vid]:
        if k in tracks_by_vid:
            tracks = tracks_by_vid[k]
            used = k
            break
    years, dates, seq = [], [], []
    for t in tracks:
        typ = t.get("type", "")
        rec = {k: t.get(k) for k in ("text", "type", "t0", "t1", "dwell_s", "cx_pct", "cy_pct", "h_pct", "w_pct", "case")}
        if typ == "year":
            years.append(rec)
        elif typ == "date":
            dates.append(rec)
        txt = (t.get("text") or "")
        if re.search(r"\b(part|step|day)\s*#?\s*\d+\b", txt, re.I) or re.match(r"^#?\d+[\.\)]\s", txt.strip()):
            seq.append(rec)
    return {
        "source_tracks_key": used,
        "years": years, "dates": dates, "sequence_like": seq,
        "n_year_tracks": len(years), "n_date_tracks": len(dates),
        "n_sequence_like_tracks": len(seq),
        "note": "From measure_text_typography.py tracks when present. sequence_like is a regex over those tracks.",
    }


def decode_span(mp4: Path, w, h, fps, t0, t1, vf_pre=""):
    vf = f"{vf_pre}fps={fps},scale={w}:{h}:flags=area"
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "quiet", "-err_detect", "ignore_err",
           "-ss", f"{max(0, t0):.3f}", "-t", f"{max(0.05, t1 - t0):.3f}",
           "-i", str(mp4), "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, timeout=180).stdout
    fb = w * h * 3
    n = len(raw) // fb
    return np.frombuffer(raw[: n * fb], dtype=np.uint8).reshape((n, h, w, 3)) if n else np.zeros((0, h, w, 3), np.uint8)


def grab(mp4: Path, t, w, h, vf_pre=""):
    vf = f"{vf_pre}scale={w}:{h}:flags=area"
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", str(mp4),
           "-frames:v", "1", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, timeout=60).stdout
    fb = w * h * 3
    if len(raw) < fb:
        return None
    return np.frombuffer(raw[:fb], dtype=np.uint8).reshape((h, w, 3))


def loop_back(hook_frames, end_frames, fps):
    if hook_frames is None or end_frames is None or len(hook_frames) == 0 or len(end_frames) == 0:
        return None
    n = max(1, int(round(0.5 * fps)))

    def pack(fs):
        return np.stack([cv2.resize(f, (90, 160), interpolation=cv2.INTER_AREA) for f in fs], 0)

    A, B = pack(hook_frames[:n]), pack(end_frames[-n:])
    f0 = cv2.resize(hook_frames[0], (90, 160), interpolation=cv2.INTER_AREA)
    f1 = cv2.resize(end_frames[-1], (90, 160), interpolation=cv2.INTER_AREA)
    mae_ff = float(np.mean(np.abs(f0.astype(np.int16) - f1.astype(np.int16))))
    hsv0 = cv2.cvtColor(f0, cv2.COLOR_BGR2HSV)
    hsv1 = cv2.cvtColor(f1, cv2.COLOR_BGR2HSV)
    h0 = cv2.calcHist([hsv0], [0, 1], None, [18, 16], [0, 180, 0, 256])
    h1 = cv2.calcHist([hsv1], [0, 1], None, [18, 16], [0, 180, 0, 256])
    cv2.normalize(h0, h0)
    cv2.normalize(h1, h1)
    corr_ff = float(cv2.compareHist(h0, h1, cv2.HISTCMP_CORREL))
    m0 = A.mean(axis=0).astype(np.uint8)
    m1 = B.mean(axis=0).astype(np.uint8)
    mae_win = float(np.mean(np.abs(m0.astype(np.int16) - m1.astype(np.int16))))
    return {
        "first_vs_last_frame_mae": round(mae_ff, 2),
        "first_vs_last_frame_hcorr": round(corr_ff, 3),
        "first_0.5s_vs_last_0.5s_mae": round(mae_win, 2),
        "loop_likely": bool(corr_ff >= 0.85 and mae_ff <= 18),
        "method": "90x160 resize; hist correlation + MAE; loop_likely if hcorr>=0.85 and MAE<=18 (heuristic, not a learned token)",
    }


# ------------------------------ per-video ------------------------------
def analyze_video(mp4: Path, vid: str, typo, typo_aliases, speech_events, first_word_hint):
    w0, h0, fps0, duration = SS.probe(mp4)
    crop = SS.crop_filter(w0, h0)
    mw, mh, mfps = 270, 480, 8.0
    frames_m = SS.decode(mp4, mw, mh, mfps, vf_pre=crop)
    rows = SS.pass_motion(frames_m, mfps) if len(frames_m) else []
    trans = SS.detect_transitions(rows, mfps) if rows else []
    hard = [tr for tr in trans if tr["type"] in ("cut", "dissolve")]
    boundaries = [0.0] + [tr["t"] for tr in hard] + [duration]
    shots = [round(b - a, 3) for a, b in zip(boundaries, boundaries[1:]) if b - a >= 0.05]
    beats = SS.camera_beats(rows, mfps) if rows else []
    beat_bounds = [0.0] + sorted(set([tr["t"] for tr in trans] + beats)) + [duration]
    bb = [beat_bounds[0]]
    for t in beat_bounds[1:]:
        if t - bb[-1] >= 0.35:
            bb.append(t)
    if bb[-1] < duration - 0.05:
        bb.append(duration)
    beat_shots = [round(b - a, 3) for a, b in zip(bb, bb[1:])]
    trans_counts = counterish([tr["type"] for tr in trans])
    trans_per_min = {k: round(v / (duration / 60.0), 2) for k, v in trans_counts.items()} if duration else {}

    hfps, hw, hh = 15.0, 360, 640
    hook_frames = decode_span(mp4, hw, hh, hfps, 0.0, min(4.0, duration), crop)
    hook_rows = SS.pass_motion(hook_frames, hfps) if len(hook_frames) else []
    hook_trans = SS.detect_transitions(hook_rows, hfps) if hook_rows else []
    first_cut = None
    for tr in hook_trans + trans:
        if tr["t"] >= 0.08:
            first_cut = {"t": tr["t"], "type": tr["type"],
                         "source": "hook15fps" if tr in hook_trans else "full8fps"}
            break
    if first_cut is None and not trans:
        first_cut = {"t": None, "type": "none_in_video", "source": "full8fps"}
    first_hard = None
    for tr in hook_trans + trans:
        if tr["t"] >= 0.08 and tr["type"] in ("cut", "dissolve"):
            first_hard = {"t": tr["t"], "type": tr["type"],
                          "source": "hook15fps" if tr in hook_trans else "full8fps"}
            break
    if first_hard is None:
        first_hard = {"t": None, "type": "none_in_video" if not trans else "no_hard_cut_or_dissolve",
                      "source": "full8fps"}

    first_motion_t = first_motion(hook_rows) if hook_rows else None
    comp_t, comp = 0.25, None
    if len(hook_frames):
        idx = 0
        for i, fr in enumerate(hook_frames):
            if fr.mean() > 25:
                idx = i
                break
        i25 = min(len(hook_frames) - 1, int(round(0.25 * hfps)))
        if hook_frames[i25].mean() > 25:
            idx = i25
        comp_t = idx / hfps
        comp = opening_composition(hook_frames[idx])
        i0, i5 = 0, min(len(hook_frames) - 1, int(round(0.5 * hfps)))
        comp["luma_t0"] = round(float(hook_frames[i0].mean()), 1)
        comp["luma_t0_5"] = round(float(hook_frames[i5].mean()), 1)
        comp["fade_in_luma_gain"] = round(comp["luma_t0_5"] - comp["luma_t0"], 1)
    hook_zoom = hook_zoom_series(hook_rows) if hook_rows else None

    end_t0 = max(0.0, duration - 4.0)
    end_frames = decode_span(mp4, hw, hh, hfps, end_t0, duration, crop)
    end_luma = [round(float(fr.mean()), 1) for fr in end_frames] if len(end_frames) else []
    end_fade = None
    if end_luma:
        end_fade = {
            "luma_start_of_last_4s": end_luma[0],
            "luma_last_frame": end_luma[-1],
            "luma_delta": round(end_luma[-1] - end_luma[0], 1),
            "min_luma": min(end_luma),
        }
    loop = loop_back(hook_frames, end_frames, hfps)
    last_shot_dur = shots[-1] if shots else None
    last_beat_dur = beat_shots[-1] if beat_shots else None

    if duration > 5:
        color_times = list(np.linspace(min(2.0, duration * 0.1), max(duration - 2.0, duration * 0.5), 8))
    else:
        color_times = list(np.linspace(0, duration * 0.9, 4))
    color_frames = [f for f in (grab(mp4, t, 540, 960, crop) for t in color_times) if f is not None]
    color = color_stats_from_frames(color_frames) if color_frames else None

    loc_times = [i * 0.5 for i in range(int(min(8, duration) * 2) + 1)]
    loc_times += [duration * x for x in (0.25, 0.5, 0.75) if duration * x > 8]
    insets, globes = [], []
    for t in loc_times:
        fr = grab(mp4, t, 360, 640, crop)
        if fr is None:
            continue
        for c in detect_inset_candidates(fr):
            rec = dict(c)
            rec["t"] = round(t, 2)
            insets.append(rec)
        if t <= 6.5:
            g = detect_globe_candidate(fr)
            if g:
                rec = dict(g)
                rec["t"] = round(t, 2)
                globes.append(rec)

    path = path_metrics_on_frames(color_frames, 960) if color_frames else {}
    thin_series = [{"t": r["t"], "thin": r["thin"]} for r in rows]
    draw_ons = draw_on_events(thin_series, mfps)
    moves = camera_moves(rows, mfps) if rows else []

    sr = 22050
    y = extract_audio(mp4, sr)
    loud = ebur128(mp4)
    speech_on = acoustic_speech_onset(y, sr) if y.size else None
    onsets, tempo, beats_t = audio_onsets_and_beats(y, sr) if y.size else (np.array([]), None, np.array([]))
    any_onset = None
    if y.size:
        hop = int(sr * 0.02)
        env = np.array([np.sqrt(np.mean(y[i:i + hop] ** 2)) for i in range(0, max(1, y.size - hop), hop)])
        thr = max(0.008, float(np.percentile(env, 20)) * 4)
        for i, v in enumerate(env):
            if v >= thr:
                any_onset = round(i * 0.02, 3)
                break

    wins = merge_windows(speech_windows_from_events(speech_events, duration))
    non = [(a, b) for a, b in invert_windows(wins, duration) if b - a >= 0.2]
    pauses = acoustic_pause_windows(y, sr) if y.size else []
    # YouTube captions often cover the whole Short; acoustic pauses are then the music-only windows.
    caption_non_s = sum(b - a for a, b in non)
    if caption_non_s < 1.0 and pauses:
        non = pauses
        non_source = "acoustic_speech_pauses"
    else:
        non_source = "caption_gaps" if non else "none"
    speech_rms = rms_of_windows(y, sr, wins) if y.size else None
    nonspeech_rms = rms_of_windows(y, sr, non) if y.size else None
    speech_lufs = ebur128_windows(mp4, wins, duration, "speech_windows") if wins else None
    music_lufs = ebur128_windows(mp4, non, duration, "nonspeech_windows") if non else None

    band = None
    if y.size:
        t_s, sp_r = band_rms_series(y, sr, 300, 3500)
        _, lo_r = band_rms_series(y, sr, 40, 200)
        _, hi_r = band_rms_series(y, sr, 5000, 10000)
        music_proxy = np.sqrt(0.5 * lo_r ** 2 + 0.5 * hi_r ** 2)

        def median_in(times, series, windows):
            m = np.zeros(times.size, dtype=bool)
            for a, b in windows:
                m |= (times >= a) & (times < b)
            if not m.any():
                return None
            return round(float(np.median(series[m])), 5)

        band = {
            "speech_band_rms_in_speech_windows": median_in(t_s, sp_r, wins),
            "speech_band_rms_in_nonspeech_windows": median_in(t_s, sp_r, non),
            "music_proxy_rms_in_speech_windows": median_in(t_s, music_proxy, wins),
            "music_proxy_rms_in_nonspeech_windows": median_in(t_s, music_proxy, non),
            "method": "STFT median RMS; speech 300-3500 Hz; music_proxy = mix of 40-200 + 5-10 kHz",
        }
        if band["music_proxy_rms_in_speech_windows"] and band["music_proxy_rms_in_nonspeech_windows"]:
            band["music_proxy_ratio_speech_over_nonspeech"] = round(
                band["music_proxy_rms_in_speech_windows"] / max(band["music_proxy_rms_in_nonspeech_windows"], 1e-9), 3)

    audio_end = None
    if y.size and duration > 2:
        last4 = y[int(max(0, (duration - 4) * sr)):]
        last04 = y[int(max(0, (duration - 0.4) * sr)):]
        mid = y[int(duration * 0.3 * sr):int(duration * 0.6 * sr)]
        audio_end = {
            "rms_last_4s": round(float(np.sqrt(np.mean(last4 ** 2))) if last4.size else 0, 5),
            "rms_last_0.4s": round(float(np.sqrt(np.mean(last04 ** 2))) if last04.size else 0, 5),
            "rms_mid_30_60pct": round(float(np.sqrt(np.mean(mid ** 2))) if mid.size else 0, 5),
        }
        if audio_end["rms_mid_30_60pct"]:
            audio_end["last_0.4s_over_mid"] = round(audio_end["rms_last_0.4s"] / max(audio_end["rms_mid_30_60pct"], 1e-9), 3)

    visual_events = []
    for tr in trans:
        visual_events.append((tr["t"], "transition_" + tr["type"]))
    for i in range(1, len(rows)):
        if rows[i]["red"] - rows[i - 1]["red"] >= 0.012:
            visual_events.append((rows[i]["t"], "red_jump"))
        if rows[i]["thin"] - rows[i - 1]["thin"] >= 0.002:
            visual_events.append((rows[i]["t"], "thin_jump"))
    vis_t = np.array([v[0] for v in visual_events], float) if visual_events else np.array([])
    av = {"n_audio_onsets": int(onsets.size), "n_visual_events": len(visual_events),
          "matched": 0, "offsets_s": [], "median_offset_s": None, "match_rate": None,
          "window_s": 0.40, "confidence": "low",
          "method": "librosa onset vs cut/red-jump/thin-jump; offset = audio - visual (positive = audio late)"}
    if onsets.size and vis_t.size:
        offs = []
        for t in onsets:
            j = int(np.argmin(np.abs(vis_t - t)))
            dt = float(t - vis_t[j])
            if abs(dt) <= 0.40:
                offs.append(dt)
        av["matched"] = len(offs)
        av["offsets_s"] = [round(x, 3) for x in offs[:80]]
        av["median_offset_s"] = None if not offs else round(float(np.median(offs)), 3)
        av["p10_offset_s"] = None if not offs else round(float(np.percentile(offs, 10)), 3)
        av["p90_offset_s"] = None if not offs else round(float(np.percentile(offs, 90)), 3)
        av["match_rate"] = round(len(offs) / onsets.size, 3)

    beat_align = None
    cam = np.array(beats, float) if beats else np.array([])
    if beats_t.size and cam.size:
        offs = []
        for t in cam:
            j = int(np.argmin(np.abs(beats_t - t)))
            dt = float(t - beats_t[j])
            if abs(dt) <= 0.25:
                offs.append(dt)
        beat_align = {
            "tempo_bpm": tempo, "n_camera_beats": int(cam.size), "n_music_beats": int(beats_t.size),
            "matched": len(offs), "match_rate": round(len(offs) / max(cam.size, 1), 3),
            "median_offset_s": None if not offs else round(float(np.median(offs)), 3),
            "confidence": "low",
            "method": "camera_beats (hold-then-move) vs librosa beat_track, window 0.25 s",
        }
    elif tempo is not None:
        beat_align = {"tempo_bpm": tempo, "n_music_beats": int(beats_t.size), "matched": None, "confidence": "n/a"}

    typo_marks = time_markers_from_tracks(vid, typo, typo_aliases)
    hook_trans_3s = [tr for tr in (hook_trans or []) if tr["t"] <= 3.05]

    return {
        "vid": vid, "path": str(mp4), "src_wh": [w0, h0], "src_fps": round(fps0, 3),
        "duration_s": round(float(duration), 3),
        "hook": {
            "first_transition": first_cut,
            "first_hard_cut_or_dissolve": first_hard,
            "transitions_in_first_3s": hook_trans_3s,
            "first_motion_s": first_motion_t,
            "first_spoken_hint": first_word_hint,
            "acoustic_speech_onset_s": speech_on,
            "acoustic_any_onset_s": any_onset,
            "composition_t": round(comp_t, 3),
            "composition": comp,
            "zoom_first_3s": hook_zoom,
        },
        "rhythm": {
            "n_transitions": len(trans),
            "transition_counts": trans_counts,
            "transitions_per_min": trans_per_min,
            "shot_dur_s_by_hard_cut_or_dissolve": stats(shots, 3),
            "n_hard_boundaries": len(hard),
            "n_shots": len(shots),
            "shot_dur_s_by_cut_or_camera_beat": stats(beat_shots, 3),
            "n_camera_beats": len(beats),
            "transitions": trans,
        },
        "audio": {
            "full_mix_ebur128": loud,
            "speech_windows_s": round(sum(b - a for a, b in wins), 3),
            "nonspeech_windows_s": round(sum(b - a for a, b in non), 3),
            "nonspeech_window_source": non_source,
            "acoustic_pause_windows_s": round(sum(b - a for a, b in pauses), 3),
            "n_acoustic_pauses": len(pauses),
            "speech_rms": speech_rms,
            "nonspeech_rms": nonspeech_rms,
            "rms_ratio_speech_over_nonspeech": None if not (speech_rms and nonspeech_rms) else round(speech_rms / max(nonspeech_rms, 1e-9), 3),
            "speech_window_lufs": speech_lufs,
            "nonspeech_window_lufs": music_lufs,
            "bands": band,
            "ending_audio": audio_end,
            "av_sync_onsets": av,
            "music_accent_vs_camera": beat_align,
        },
        "color": color,
        "locators": {
            "inset_candidates": insets,
            "n_inset_candidate_frames": len(insets),
            "globe_candidates": globes,
            "n_globe_candidate_frames": len(globes),
            "confidence": "low",
            "method": "corner rectangles with map-like interior (Canny+contour); Hough circles r>=0.16 of min side in first 6.5 s. Candidates only.",
            "scale_or_distance_markers": "see typography quantity_unit tracks; dedicated scale-bar detector not run (Pickle or a later pass).",
        },
        "time_markers": typo_marks,
        "path_lines": {
            "width_by_color": path,
            "draw_on_events": draw_ons,
            "draw_on_dur_s": stats([e["dur_s"] for e in draw_ons], 3),
            "end_cap_shape": {"status": "unmeasured", "reason": "needs a stroke tracer + cap classifier; handed to Pickle"},
        },
        "ending": {
            "last_hard_shot_dur_s": last_shot_dur,
            "last_beat_shot_dur_s": last_beat_dur,
            "luma": end_fade,
            "loop_back": loop,
        },
        "easing": {
            "n_moves": len(moves),
            "moves": moves,
            "t50": stats([m["t50"] for m in moves], 3),
            "v_start_over_peak": stats([m["v_start_over_peak"] for m in moves], 3),
            "v_end_over_peak": stats([m["v_end_over_peak"] for m in moves], 3),
            "closer_to_counts": counterish([m["closer_to"] for m in moves]),
        },
        "unmeasured_here": [
            {"item": "asset_drop_shadows", "reason": "needs per-asset mattes; no reliable automatic shadow detector in this pass"},
            {"item": "bank_angle_on_turns", "reason": "needs single-unit sprite tracking + heading vs path tangent"},
            {"item": "path_line_end_caps", "reason": "cap shape classifier not implemented"},
            {"item": "scale_bar_device", "reason": "not a dedicated detector this pass"},
        ],
    }



def json_default(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, Path):
        return str(o)
    raise TypeError(type(o))


def _collect(rows, path, mapf=None):
    vals = []
    for r in rows:
        cur, ok = r, True
        for k in path.split("."):
            if cur is None or not isinstance(cur, dict) or k not in cur:
                ok = False
                break
            cur = cur[k]
        if not ok or cur is None:
            continue
        if mapf:
            cur = mapf(cur)
        if cur is None:
            continue
        if isinstance(cur, (int, float)) and np.isfinite(cur):
            vals.append(float(cur))
    return stats(vals, 3)


def summarize(results):
    def group(pred):
        return [r for r in results if pred(r)]

    refs_ggt = group(lambda r: r.get("family") == "ggt")
    refs_cog = group(lambda r: r.get("family") == "coggnize")
    refs = group(lambda r: not str(r["vid"]).startswith("ours_"))
    ours = group(lambda r: str(r["vid"]).startswith("ours_"))
    out = {"n_videos": len(results), "groups": {}}
    for name, rows in (("ggt6", refs_ggt), ("cog4", refs_cog), ("refs_all", refs), ("ours", ours)):
        if not rows:
            continue
        closer = counterish([m["closer_to"] for r in rows for m in r["easing"]["moves"]])
        trans_all = {}
        for r in rows:
            for k, v in r["rhythm"]["transition_counts"].items():
                trans_all[k] = trans_all.get(k, 0) + v
        widths = {}
        for r in rows:
            for col, rec in (r["path_lines"].get("width_by_color") or {}).items():
                st = rec.get("width_px_1080x1920") or {}
                if st and st.get("median") is not None:
                    widths.setdefault(col, []).append(st["median"])
        hard_meds = [(r["rhythm"]["shot_dur_s_by_hard_cut_or_dissolve"] or {}).get("median") for r in rows]
        beat_meds = [(r["rhythm"]["shot_dur_s_by_cut_or_camera_beat"] or {}).get("median") for r in rows]
        out["groups"][name] = {
            "n": len(rows),
            "vids": [r["vid"] for r in rows],
            "duration_s": _collect(rows, "duration_s"),
            "hook_first_transition_s": _collect(rows, "hook", lambda h: (h.get("first_transition") or {}).get("t")),
            "hook_first_hard_cut_or_dissolve_s": _collect(rows, "hook", lambda h: (h.get("first_hard_cut_or_dissolve") or {}).get("t")),
            "hook_first_motion_s": _collect(rows, "hook.first_motion_s"),
            "hook_first_spoken_caption_or_meta_s": _collect(rows, "hook", lambda h: (h.get("first_spoken_hint") or {}).get("t")),
            "hook_acoustic_speech_onset_s": _collect(rows, "hook.acoustic_speech_onset_s"),
            "hook_net_scale_0_to_3s": _collect(rows, "hook.zoom_first_3s", lambda z: (z or {}).get("net_scale_0_to_3s")),
            "hook_top32_bright_frac": _collect(rows, "hook.composition", lambda c: (c or {}).get("top32_bright_frac")),
            "hook_largest_land_frac": _collect(rows, "hook.composition", lambda c: (c or {}).get("largest_land_frac_of_map_band")),
            "hook_fade_in_luma_gain": _collect(rows, "hook.composition", lambda c: (c or {}).get("fade_in_luma_gain")),
            "shot_dur_hard_per_video_median_s": hard_meds,
            "shot_dur_hard_of_per_video_medians": stats([x for x in hard_meds if x is not None], 3),
            "n_hard_boundaries_per_video": stats([r["rhythm"]["n_hard_boundaries"] for r in rows], 2),
            "n_transitions_per_video": stats([r["rhythm"]["n_transitions"] for r in rows], 2),
            "transition_counts_sum": trans_all,
            "shot_dur_beat_of_per_video_medians": stats([x for x in beat_meds if x is not None], 3),
            "full_mix_lufs": _collect(rows, "audio.full_mix_ebur128", lambda x: (x or {}).get("integrated_lufs")),
            "full_mix_lra": _collect(rows, "audio.full_mix_ebur128", lambda x: (x or {}).get("lra_lu")),
            "rms_ratio_speech_over_nonspeech": _collect(rows, "audio.rms_ratio_speech_over_nonspeech"),
            "music_proxy_ratio": _collect(rows, "audio.bands", lambda b: (b or {}).get("music_proxy_ratio_speech_over_nonspeech")),
            "av_match_rate": _collect(rows, "audio.av_sync_onsets", lambda a: a.get("match_rate")),
            "av_median_offset_s": _collect(rows, "audio.av_sync_onsets", lambda a: a.get("median_offset_s")),
            "vignette_corner_over_center": _collect(rows, "color.vignette_corner_over_center_v", lambda s: (s or {}).get("median")),
            "highlight_delta_v": _collect(rows, "color.highlight", lambda s: (s or {}).get("median")),
            "map_sat": _collect(rows, "color.map_band_median_sat", lambda s: (s or {}).get("median")),
            "sea_hexes": [(r["vid"], ((r["color"] or {}).get("sea") or {}).get("median_hex")) for r in rows],
            "land_hexes": [(r["vid"], ((r["color"] or {}).get("land") or {}).get("median_hex")) for r in rows],
            "n_videos_with_inset_candidates": sum(1 for r in rows if r["locators"]["n_inset_candidate_frames"] > 0),
            "n_videos_with_globe_candidates": sum(1 for r in rows if r["locators"]["n_globe_candidate_frames"] > 0),
            "n_year_tracks_per_video": stats([r["time_markers"]["n_year_tracks"] for r in rows], 2),
            "n_date_tracks_per_video": stats([r["time_markers"]["n_date_tracks"] for r in rows], 2),
            "draw_on_dur_s": _collect(rows, "path_lines.draw_on_dur_s", lambda s: (s or {}).get("median")),
            "path_width_px_median_by_color": {k: stats(v, 2) for k, v in widths.items()},
            "loop_likely_count": sum(1 for r in rows if (r["ending"].get("loop_back") or {}).get("loop_likely")),
            "first_vs_last_hcorr": _collect(rows, "ending.loop_back", lambda x: (x or {}).get("first_vs_last_frame_hcorr")),
            "first_vs_last_mae": _collect(rows, "ending.loop_back", lambda x: (x or {}).get("first_vs_last_frame_mae")),
            "ending_luma_delta": _collect(rows, "ending.luma", lambda x: (x or {}).get("luma_delta")),
            "ending_audio_last_over_mid": _collect(rows, "audio.ending_audio", lambda x: (x or {}).get("last_0.4s_over_mid")),
            "easing_t50": _collect(rows, "easing.t50", lambda s: (s or {}).get("median")),
            "easing_v_start": _collect(rows, "easing.v_start_over_peak", lambda s: (s or {}).get("median")),
            "easing_v_end": _collect(rows, "easing.v_end_over_peak", lambda s: (s or {}).get("median")),
            "easing_closer_to": closer,
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--videos", default="ggt+cog", help="ggt | cog | ggt+cog")
    ap.add_argument("--ours", nargs="*", default=None)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--summarize-only", action="store_true")
    ap.add_argument("--skip-ours", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "per_video").mkdir(exist_ok=True)

    typo = load_typo_tracks()
    jobs = []
    if "ggt" in args.videos:
        for vid in GGT6:
            jobs.append((vid, video_path(vid), "ggt", [vid]))
    if "cog" in args.videos:
        for vid in COG4:
            jobs.append((vid, video_path(vid), "coggnize", [vid]))
    if args.only:
        jobs = [j for j in jobs if j[0] in set(args.only)]

    ours_paths = []
    if not args.skip_ours:
        ours_paths = [Path(p) for p in args.ours] if args.ours else [p for p in DEFAULT_OURS if p.exists()]

    results = []
    if args.summarize_only:
        for path in sorted((out / "per_video").glob("*.json")):
            results.append(json.loads(path.read_text()))
    else:
        for vid, path, family, aliases in jobs:
            print(f"== {vid} ({family}) {path}", flush=True)
            ev = caption_events(vid)
            rec = analyze_video(path, vid, typo, aliases, ev, first_caption_word(ev))
            rec["family"] = family
            (out / "per_video" / f"{vid}.json").write_text(json.dumps(rec, indent=2, default=json_default))
            results.append(rec)
        typo_ours_alias = {
            "ours_upload_pr_fix_red_sea": ["ours_red_sea"],
            "ours_upload_pr_fix_panama_canal": ["ours_panama_canal"],
            "ours_full_redsea_bab_el_mandeb_v8c": ["ours_full_redsea_bab_el_mandeb_v8c"],
        }
        for path in ours_paths:
            vid = ours_id(path)
            print(f"== {vid} (ours) {path}", flush=True)
            first, wins = ours_first_word(path)
            rec = analyze_video(path, vid, typo, typo_ours_alias.get(vid, [vid]), wins, first)
            rec["family"] = "ours"
            (out / "per_video" / f"{vid}.json").write_text(json.dumps(rec, indent=2, default=json_default))
            results.append(rec)

    summary = summarize(results)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=json_default))
    lines = ["# reference extras — auto summary (measured only)", ""]
    for g, rec in summary["groups"].items():
        lines.append(f"## {g} n={rec['n']}")
        for k, v in rec.items():
            if k != "n":
                lines.append(f"- {k}: `{json.dumps(v, default=json_default)}`")
        lines.append("")
    (out / "summary.md").write_text("\n".join(lines))
    print("wrote", out / "summary.json")


if __name__ == "__main__":
    main()
