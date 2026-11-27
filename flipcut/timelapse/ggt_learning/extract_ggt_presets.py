#!/usr/bin/env python3
"""Deterministic GeoGlobeTales style & preset extractor (no AI, modest CPU).

Reads:
  - flipcut/research/ggt_recent_analysis/meta_all168_full.json (168 episodes)
  - flipcut/research/ggt_precision/raw/{aud_uk,aud_darien,motion_uk,hue_uk,uk_whisper2,darien_whisper}.json
  - flipcut/timelapse/playlist_presets.json
  - optional /workspace/wt-merge/ggt_template/refs_metrics.json (22 GGT refs)
  - local GeoGlobeTales reference MP4s (e.g. /workspace/research/ggt_refs/**/*.mp4)

Extracts per-video video/camera/palette/composition/audio measurements using OpenCV + ffmpeg
at modest CPU (2 fps downscaled + 5 fps first-4s hook), aggregates medians and p10-p90 ranges
(never means alone), and writes geoglobetales_presets.json.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggt_env as GE  # noqa: E402

import cv2
import numpy as np
from scipy import signal as sg

KST = timezone(timedelta(hours=9))

REPO_ROOT = Path(__file__).resolve().parents[3]
META_168_DEFAULT = REPO_ROOT / "flipcut" / "research" / "ggt_recent_analysis" / "meta_all168_full.json"
PRECISION_RAW_DEFAULT = REPO_ROOT / "flipcut" / "research" / "ggt_precision" / "raw"
# Snapshot of the committed precision summary: the raw 720p PCM/Whisper outputs are not
# all in-repo (uk_whisper2.json is missing upstream), so a bare `make presets` used to drop
# precision_720p_2vid_summary and break byte-exact regeneration. The snapshot keeps
# regeneration reproducible on any host; raw files, when present, still win.
PRECISION_SNAPSHOT_DEFAULT = Path(__file__).resolve().parent / "inputs" / "precision_2vid_summary.json"
PLAYLIST_PRESETS_DEFAULT = Path(__file__).resolve().parent / "inputs" / "playlist_presets.json"  # snapshot (file removed from flipcut/timelapse)
REFS_METRICS_DEFAULT = Path(__file__).resolve().parent / "inputs" / "refs_metrics_summary.json"
REF_MP4_DIR_DEFAULT = GE.ref_dir() or Path("/workspace/research/ggt_refs")
OUT_DEFAULT = Path(__file__).resolve().parent / "geoglobetales_presets.json"


def stats_summary(vals: list[float]) -> dict | None:
    clean = [float(x) for x in vals if x is not None and np.isfinite(x)]
    if not clean:
        return None
    arr = np.array(clean, dtype=np.float64)
    return {
        "n": int(arr.size),
        "min": round(float(np.min(arr)), 4),
        "p10": round(float(np.percentile(arr, 10)), 4),
        "p25": round(float(np.percentile(arr, 25)), 4),
        "median": round(float(np.median(arr)), 4),
        "p75": round(float(np.percentile(arr, 75)), 4),
        "p90": round(float(np.percentile(arr, 90)), 4),
        "max": round(float(np.max(arr)), 4),
    }


def classify_playlist_theme(title: str, desc: str = "") -> str:
    t_low = title.lower()
    d_low = desc.lower()
    biblical_re = re.compile(r"\b(bible|biblical|jerusalem|ancient israel|kingdom of israel|judah|moses|exodus|assyria|babylon|jesus|apostle|old testament)\b")
    if biblical_re.search(t_low) or biblical_re.search(d_low):
        return "biblical"
    war_title_re = re.compile(
        r"\b(war|wars|invade|invaded|invasion|empire|imperial|colony|colonies|conquer|conquered|battle|bought|purchase|independence|revolution|napoleon|soviet|ussr|ww1|ww2|world war|hundred years|joan of arc|british|spanish empire|partition|divided|treaty|falkland|civil war|sold|sell|took over|colonized|roman|ottoman|aztec|inca|crusade)\b"
    )
    war_desc_re = re.compile(
        r"\b(world war|civil war|hundred years' war|louisiana purchase|napoleon|invade|invasion|colonial|imperial|partition|divided in 1974)\b"
    )
    if war_title_re.search(t_low) or war_desc_re.search(d_low):
        return "historical_war"
    return "modern_geo"


def analyze_catalog_168(meta_path: Path) -> dict:
    raw = json.loads(meta_path.read_text(encoding="utf-8"))
    items = []
    for r in raw:
        dur = int(r.get("dur") or 0)
        views = int(r.get("views") or 0)
        likes = int(r.get("likes") or 0)
        pub = str(r.get("pub") or "")
        title = str(r.get("title") or "")
        desc = str(r.get("desc") or "")
        theme = classify_playlist_theme(title, desc)
        items.append({
            "id": r["id"],
            "title": title,
            "dur": dur,
            "views": views,
            "likes": likes,
            "pub": pub,
            "ym": pub[:7],
            "theme": theme,
        })

    pre = [x for x in items if x["ym"] < "2025-10"]
    post = [x for x in items if x["ym"] >= "2025-10"]

    def title_stats(subset):
        durs = [x["dur"] for x in subset]
        views = [x["views"] for x in subset]
        return {
            "count": len(subset),
            "duration_s": stats_summary(durs),
            "views": stats_summary(views),
            "exact_60s_count": sum(1 for x in subset if x["dur"] == 60),
        }

    by_theme = {}
    for th in ("biblical", "historical_war", "modern_geo"):
        sub = [x for x in items if x["theme"] == th]
        by_theme[th] = title_stats(sub)

    patterns = {
        "difference": lambda t: "difference" in t.lower(),
        "vs": lambda t: bool(re.search(r"\bvs\.?\b", t.lower())),
        "why_start": lambda t: t.lower().lstrip().startswith("why"),
        "how_start": lambda t: t.lower().lstrip().startswith("how"),
        "superlative": lambda t: any(w in t.lower() for w in ("longest", "biggest", "largest", "strangest", "closest", "smallest", "fastest", "shortest")),
        "has_number": lambda t: bool(re.search(r"\d+", t)),
    }
    pat_stats = {}
    for pname, fn in patterns.items():
        sub = [x for x in items if fn(x["title"])]
        pat_stats[pname] = {
            "count": len(sub),
            "views": stats_summary([x["views"] for x in sub]),
            "duration_s": stats_summary([x["dur"] for x in sub]),
        }

    return {
        "total_episodes": len(items),
        "date_range": [min(x["pub"][:10] for x in items), max(x["pub"][:10] for x in items)],
        "all_168": title_stats(items),
        "pre_2025_10_era": title_stats(pre),
        "post_2025_10_era": title_stats(post),
        "by_theme_proxy": by_theme,
        "title_patterns": pat_stats,
    }


def extract_audio_stats(mp4_path: Path, tmp_dir: Path) -> dict | None:
    pcm_path = tmp_dir / f"{mp4_path.stem}.pcm"
    try:
        cmd = [
            GE.ffmpeg(), "-y", "-nostdin", "-loglevel", "error",
            "-i", str(mp4_path), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", str(pcm_path)
        ]
        subprocess.run(cmd, check=True, timeout=45)
        pcm = np.fromfile(pcm_path, dtype=np.int16).astype(np.float32) / 32768.0
        if pcm.size < 1600:
            return None
        sr = 16000
        hop = 160  # 10ms
        nfft = 1024
        n_frames = len(pcm) // hop
        frames = pcm[: n_frames * hop].reshape(n_frames, hop)
        rms = np.sqrt(np.mean(frames * frames, axis=1) + 1e-12)
        db = 20.0 * np.log10(rms + 1e-9)

        f, t_stft, Z = sg.stft(pcm, fs=sr, nperseg=nfft, noverlap=nfft - hop, window="hann", boundary=None)
        mag = np.abs(Z)
        m = min(len(db), mag.shape[1])
        db = db[:m]
        mag = mag[:, :m]
        t_stft = t_stft[:m]

        def band_rms(lo, hi):
            idx = (f >= lo) & (f < hi)
            if not np.any(idx):
                return np.zeros(m)
            return np.sqrt(np.mean(mag[idx] ** 2, axis=0))

        e_low = band_rms(20, 150)
        e_speech = band_rms(300, 3000)
        e_high = band_rms(4000, 8000)

        # Spectral flux onsets (SFX / emphasis / hard cut transients)
        S = mag / (np.sum(mag, axis=0, keepdims=True) + 1e-9)
        flux = np.sqrt(np.sum(np.diff(S, axis=1) ** 2, axis=0))
        flux = np.concatenate([[0.0], flux])
        flux_s = np.convolve(flux, np.ones(3) / 3.0, mode="same")
        peaks, _ = sg.find_peaks(flux_s, height=float(np.percentile(flux_s, 96)), distance=10)
        dur_s = len(pcm) / sr

        # Silence runs >= 180ms (using -38 dBFS or p10+4dB clamped)
        sil_thr = min(-34.0, max(-48.0, float(np.percentile(db, 10)) + 4.0))
        sil = db < sil_thr
        pauses = []
        i = 0
        while i < len(sil):
            if sil[i]:
                j = i
                while j < len(sil) and sil[j]:
                    j += 1
                pdur = (j - i) * 0.01
                if pdur >= 0.18:
                    pauses.append(pdur)
                i = j
            else:
                i += 1

        # High-band silence floor check (if BGM bed exists, 300Hz-3kHz floor stays high even in speech pauses)
        speech_floor_db = float(np.percentile(20.0 * np.log10(e_speech + 1e-9), 5))
        speech_active_frac = float(np.mean(db >= sil_thr))

        return {
            "dur_s": round(dur_s, 2),
            "rms_mean_db": round(float(np.mean(db)), 2),
            "rms_p95_db": round(float(np.percentile(db, 95)), 2),
            "rms_p5_db": round(float(np.percentile(db, 5)), 2),
            "speech_band_p5_db": round(speech_floor_db, 2),
            "speech_active_frac": round(speech_active_frac, 4),
            "pause_count_ge_180ms": len(pauses),
            "pause_total_s": round(float(sum(pauses)), 2),
            "pause_median_ms": round(float(np.median(pauses) * 1000), 1) if pauses else 0.0,
            "pause_p90_ms": round(float(np.percentile(pauses, 90) * 1000), 1) if pauses else 0.0,
            "pause_max_ms": round(float(max(pauses) * 1000), 1) if pauses else 0.0,
            "onsets_per_s": round(len(peaks) / max(dur_s, 0.1), 3),
            "low_to_speech_ratio": round(float(np.mean(e_low) / (np.mean(e_speech) + 1e-9)), 3),
            "high_to_speech_ratio": round(float(np.mean(e_high) / (np.mean(e_speech) + 1e-9)), 3),
        }
    finally:
        if pcm_path.exists():
            pcm_path.unlink()


def rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return f"#{rgb[0]:02x}{rgb[1]:02x}{rgb[2]:02x}"


def ffprobe_video(mp4_path: Path) -> tuple[int, int, float, float] | None:
    try:
        out = subprocess.check_output(
            [GE.ffprobe(), "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height,r_frame_rate,duration",
             "-of", "json", str(mp4_path)],
            text=True, timeout=20,
        )
        st = json.loads(out).get("streams", [])
        if not st:
            return None
        s = st[0]
        w, h = int(s["width"]), int(s["height"])
        num, den = (s.get("r_frame_rate") or "30/1").split("/")
        fps = float(num) / max(1.0, float(den))
        dur = float(s.get("duration") or 0.0)
        return w, h, fps, dur
    except Exception:
        return None


def decode_ffmpeg_frames(mp4_path: Path, w: int, h: int, fps_target: float, max_s: float | None = None) -> list[np.ndarray]:
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "error", "-i", str(mp4_path)]
    if max_s is not None:
        cmd += ["-t", f"{max_s:.2f}"]
    cmd += ["-vf", f"fps={fps_target},scale={w}:{h}:flags=area", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.check_output(cmd, timeout=90)
    frame_bytes = w * h * 3
    n = len(raw) // frame_bytes
    if n <= 0:
        return []
    arr = np.frombuffer(raw[: n * frame_bytes], dtype=np.uint8).reshape((n, h, w, 3))
    return [arr[i] for i in range(n)]


def extract_video_stats(mp4_path: Path) -> dict | None:
    info = ffprobe_video(mp4_path)
    if not info:
        return None
    w_orig, h_orig, fps, dur_s = info
    if dur_s <= 0.2 or w_orig <= 0 or h_orig <= 0:
        return None

    W, H = 270, 480
    hook_frames = decode_ffmpeg_frames(mp4_path, W, H, fps_target=5.0, max_s=min(4.0, dur_s))
    body_frames = decode_ffmpeg_frames(mp4_path, W, H, fps_target=2.0, max_s=None)
    if not body_frames:
        return None

    sampled = []
    for i, fr in enumerate(hook_frames):
        t = i * 0.2
        if t < 4.0:
            sampled.append((i, t, fr, True))
    for j, fr in enumerate(body_frames):
        t = j * 0.5
        if t >= 4.0:
            sampled.append((len(hook_frames) + j, t, fr, False))

    orb = cv2.ORB_create(900)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)

    prev_gray = None
    prev_t = None
    prev_kp = None
    prev_des = None
    prev_hist = None

    motion_rows = []
    cut_times = []
    burst_times = []
    ocean_rgbs = []
    land_rgbs = []
    ocean_fracs = []
    land_fracs = []
    sat_hi_fracs = []
    red_fracs = []
    yel_fracs = []
    top_ink_fracs = []
    cap_band_ink_fracs = []
    bot_margin_ink_fracs = []
    label_proxy_counts = []
    hook_caption_present = False

    my0, my1 = int(H * 0.12), int(H * 0.66)

    for idx, t, small, is_hook in sampled:
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        map_gray = gray[my0:my1, :]

        # Palette & composition every ~0.5s (skip dense 0.2s duplicates after hook)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        h_ch = hsv[:, :, 0].astype(np.int32)
        s_ch = hsv[:, :, 1].astype(np.int32)
        v_ch = hsv[:, :, 2].astype(np.int32)

        # Hist in map region for cut detection
        hist = cv2.calcHist([hsv[my0:my1, :]], [0, 1], None, [18, 16], [0, 180, 0, 256])
        cv2.normalize(hist, hist)

        if idx == 1 or (0.15 <= t <= 0.45):
            # Check caption band ink at opening (~0.2-0.4s)
            cap_zone = (v_ch[int(H * 0.66):int(H * 0.82), :] > 205) & (s_ch[int(H * 0.66):int(H * 0.82), :] < 50)
            if float(np.mean(cap_zone)) > 0.008:
                hook_caption_present = True

        # Sample color/composition at <=2 fps (idx % 1 for t>4, or t in {0, 0.4, 1.0, 1.4, 2.0, 2.4, 3.0, 3.4, 4.0})
        if t > 4.0 or (idx % 2 == 0):
            # Ocean teal/cyan/blue
            ocean_m = (h_ch >= 82) & (h_ch <= 118) & (s_ch >= 45) & (v_ch >= 20) & (v_ch <= 215)
            land_m = (h_ch >= 12) & (h_ch <= 75) & (s_ch >= 18) & (v_ch >= 40) & (v_ch <= 230)
            ocean_fracs.append(float(np.mean(ocean_m)))
            land_fracs.append(float(np.mean(land_m)))
            if np.sum(ocean_m) > 80:
                ocean_rgbs.append(np.median(rgb[ocean_m], axis=0))
            if np.sum(land_m) > 80:
                land_rgbs.append(np.median(rgb[land_m], axis=0))

            sat_hi_fracs.append(float(np.mean((s_ch >= 140) & (v_ch >= 100))))
            red_fracs.append(float(np.mean(((h_ch <= 12) | (h_ch >= 168)) & (s_ch >= 115) & (v_ch >= 80))))
            yel_fracs.append(float(np.mean((h_ch >= 18) & (h_ch <= 36) & (s_ch >= 115) & (v_ch >= 120))))

            bright_white = (v_ch > 210) & (s_ch < 45)
            top_ink_fracs.append(float(np.mean(bright_white[:int(H * 0.14), :])))
            cap_band_ink_fracs.append(float(np.mean(bright_white[int(H * 0.66):int(H * 0.82), :])))
            bot_margin_ink_fracs.append(float(np.mean(bright_white[int(H * 0.86):, :])))

            # Connected components proxy for label/text blocks on map zone every ~2s
            if int(round(t * 2)) % 4 == 0:
                # High-contrast bright or outlined label candidates on half-res (540x960)
                mid = cv2.resize(small, (540, 960), interpolation=cv2.INTER_LINEAR)
                mg = cv2.cvtColor(mid, cv2.COLOR_BGR2GRAY)[int(960 * 0.12):int(960 * 0.66), :]
                # Top-hat / white text candidate mask
                bw = ((mg > 220)).astype(np.uint8) * 255
                bw = cv2.dilate(bw, np.ones((3, 9), np.uint8), iterations=1)
                num_lbl, _, stats_cc, _ = cv2.connectedComponentsWithStats(bw)
                cnt = 0
                for ci in range(1, num_lbl):
                    area = stats_cc[ci, cv2.CC_STAT_AREA]
                    cw = stats_cc[ci, cv2.CC_STAT_WIDTH]
                    ch = stats_cc[ci, cv2.CC_STAT_HEIGHT]
                    if 120 <= area <= 18000 and 18 <= cw <= 380 and 8 <= ch <= 95:
                        cnt += 1
                label_proxy_counts.append(cnt)

        kp, des = orb.detectAndCompute(map_gray, None)
        if prev_gray is not None:
            dt = max(0.05, t - prev_t)
            mae = float(np.mean(np.abs(map_gray.astype(np.float32) - prev_gray.astype(np.float32))))
            hcorr = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)) if prev_hist is not None else 1.0

            is_cut = (hcorr < 0.72) or (mae > 26.0)
            if is_cut:
                cut_times.append(t)
            if mae > 8.0 or is_cut:
                burst_times.append(t)

            zoom_pct_s = None
            pan_h_s = None
            if (not is_cut) and des is not None and prev_des is not None and len(kp) >= 15 and len(prev_kp) >= 15:
                matches = bf.match(prev_des, des)
                if len(matches) >= 12:
                    matches = sorted(matches, key=lambda m: m.distance)[:120]
                    src = np.float32([prev_kp[m.queryIdx].pt for m in matches]).reshape(-1, 1, 2)
                    dst = np.float32([kp[m.trainIdx].pt for m in matches]).reshape(-1, 1, 2)
                    M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.5)
                    if M is not None and inl is not None and int(inl.sum()) >= 8:
                        s = float(np.sqrt(M[0, 0] ** 2 + M[0, 1] ** 2))
                        if 0.4 <= s <= 2.5:
                            dx, dy = float(M[0, 2]), float(M[1, 2])
                            zoom_pct_s = abs(s - 1.0) / dt * 100.0
                            pan_h_s = float(np.hypot(dx, dy) / H / dt)

            motion_rows.append({
                "t": round(t, 2),
                "dt": round(dt, 3),
                "mae": round(mae, 2),
                "hcorr": round(hcorr, 3),
                "is_cut": bool(is_cut),
                "zoom_pct_s": round(zoom_pct_s, 2) if zoom_pct_s is not None else None,
                "pan_h_s": round(pan_h_s, 4) if pan_h_s is not None else None,
            })

        prev_gray = map_gray
        prev_t = t
        prev_kp = kp
        prev_des = des
        prev_hist = hist


    # Aggregate camera motion, holds, glides & easing shape
    valid_m = [r for r in motion_rows if r["zoom_pct_s"] is not None]
    zoom_vals = [r["zoom_pct_s"] for r in valid_m]
    pan_vals = [r["pan_h_s"] for r in valid_m]

    # Holds: consecutive pairs where zoom_pct_s < 2.5 and pan_h_s < 0.025
    holds = []
    cur_h = 0.0
    # runs break at cuts / untracked frames (zoom None), so a hold never spans a cut
    for r in motion_rows:
        if r["zoom_pct_s"] is None:
            if cur_h >= 0.4:
                holds.append(cur_h)
            cur_h = 0.0
            continue
        if r["zoom_pct_s"] < 2.5 and r["pan_h_s"] < 0.025:
            cur_h += r["dt"]
        else:
            if cur_h >= 0.4:
                holds.append(cur_h)
            cur_h = 0.0
    if cur_h >= 0.4:
        holds.append(cur_h)

    # Glides: consecutive pairs where zoom_pct_s >= 8.0 or pan_h_s >= 0.05
    glides = []
    easing_ratios = []
    cur_g = []
    for r in motion_rows + [{"zoom_pct_s": None}]:
        if r["zoom_pct_s"] is not None and (r["zoom_pct_s"] >= 8.0 or r["pan_h_s"] >= 0.05):
            cur_g.append(r)
        else:
            if cur_g:
                gdur = sum(x["dt"] for x in cur_g)
                glides.append(gdur)
                if len(cur_g) >= 2:
                    mid = len(cur_g) // 2
                    sp1 = np.mean([x["zoom_pct_s"] + x["pan_h_s"] * 100 for x in cur_g[:mid]])
                    sp2 = np.mean([x["zoom_pct_s"] + x["pan_h_s"] * 100 for x in cur_g[mid:]])
                    if sp2 > 0.5:
                        easing_ratios.append(float(sp1 / sp2))
                cur_g = []

    moving_time = sum(r["dt"] for r in valid_m if (r["zoom_pct_s"] >= 2.5 or r["pan_h_s"] >= 0.025))
    tracked_time = sum(r["dt"] for r in valid_m) or 1.0

    hook_rows = [r for r in motion_rows if r["t"] <= 3.1]
    hook_bursts = sum(1 for r in hook_rows if r["mae"] > 8.0 or r["is_cut"])
    hook_zooms = [r["zoom_pct_s"] for r in hook_rows if r["zoom_pct_s"] is not None]
    hook_pans = [r["pan_h_s"] for r in hook_rows if r["pan_h_s"] is not None]

    # Cut intervals
    cut_intervals = np.diff([0.0] + cut_times + [dur_s]).tolist() if cut_times else [dur_s]
    # Burst intervals (deduped within 0.4s)
    dedup_bursts = []
    for bt in burst_times:
        if not dedup_bursts or (bt - dedup_bursts[-1]) >= 0.4:
            dedup_bursts.append(bt)
    burst_intervals = np.diff([0.0] + dedup_bursts + [dur_s]).tolist() if dedup_bursts else [dur_s]

    ocean_med = tuple(int(round(x)) for x in np.median(ocean_rgbs, axis=0)) if ocean_rgbs else None
    land_med = tuple(int(round(x)) for x in np.median(land_rgbs, axis=0)) if land_rgbs else None

    return {
        "orig_res": f"{w_orig}x{h_orig}",
        "fps": round(fps, 2),
        "dur_s": round(dur_s, 2),
        "hook_0_3s": {
            "burst_count": int(hook_bursts),
            "caption_present_opening": bool(hook_caption_present),
            "max_zoom_pct_s": round(max(hook_zooms), 2) if hook_zooms else None,
            "max_pan_h_s": round(max(hook_pans), 4) if hook_pans else None,
        },
        "cuts_detected": len(cut_times),
        "cut_interval_median_s": round(float(np.median(cut_intervals)), 2),
        "burst_interval_median_s": round(float(np.median(burst_intervals)), 2),
        "moving_frac": round(float(moving_time / tracked_time), 4),
        "zoom_pct_s_median": round(float(np.median(zoom_vals)), 2) if zoom_vals else None,
        "zoom_pct_s_p90": round(float(np.percentile(zoom_vals, 90)), 2) if zoom_vals else None,
        "pan_h_s_median": round(float(np.median(pan_vals)), 4) if pan_vals else None,
        "pan_h_s_p90": round(float(np.percentile(pan_vals, 90)), 4) if pan_vals else None,
        "hold_count": len(holds),
        "hold_median_s": round(float(np.median(holds)), 2) if holds else 0.0,
        "hold_max_s": round(float(max(holds)), 2) if holds else 0.0,
        "glide_count": len(glides),
        "glide_median_s": round(float(np.median(glides)), 2) if glides else 0.0,
        "glide_max_s": round(float(max(glides)), 2) if glides else 0.0,
        "glide_p90_s": round(float(np.percentile(glides, 90)), 2) if glides else 0.0,
        "easing_front_to_back_ratio": round(float(np.median(easing_ratios)), 3) if easing_ratios else None,
        "palette": {
            "ocean_hex": rgb_to_hex(ocean_med) if ocean_med else None,
            "ocean_rgb": list(ocean_med) if ocean_med else None,
            "ocean_frac_median": round(float(np.median(ocean_fracs)), 4),
            "land_hex": rgb_to_hex(land_med) if land_med else None,
            "land_rgb": list(land_med) if land_med else None,
            "land_frac_median": round(float(np.median(land_fracs)), 4),
            "sat_hi_frac_median": round(float(np.median(sat_hi_fracs)), 4),
            "red_accent_frac_median": round(float(np.median(red_fracs)), 4),
            "yellow_accent_frac_median": round(float(np.median(yel_fracs)), 4),
        },
        "composition": {
            "top_header_ink_median": round(float(np.median(top_ink_fracs)), 5),
            "caption_band_ink_median": round(float(np.median(cap_band_ink_fracs)), 5),
            "bottom_margin_ink_median": round(float(np.median(bot_margin_ink_fracs)), 5),
            "map_label_proxy_median": round(float(np.median(label_proxy_counts)), 1) if label_proxy_counts else None,
            "map_label_proxy_p90": round(float(np.percentile(label_proxy_counts, 90)), 1) if label_proxy_counts else None,
            "map_label_proxy_max": int(max(label_proxy_counts)) if label_proxy_counts else None,
        },
    }


def load_precision_raw(prec_dir: Path) -> dict:
    out = {}
    for key in ("aud_uk", "aud_darien"):
        p = prec_dir / f"{key}.json"
        if p.exists():
            d = json.loads(p.read_text())
            out[key] = {
                "dur_s": d.get("dur_s"),
                "loudness": d.get("loudness"),
                "n_silence_runs": d.get("n_silence_runs"),
                "onsets_per_s": d.get("onsets_per_s"),
            }
    for key in ("uk_whisper2", "darien_whisper"):
        p = prec_dir / f"{key}.json"
        if p.exists():
            d = json.loads(p.read_text())
            segs = d.get("segments", [])
            words = sum(len(s.get("words", [])) for s in segs) or sum(len(s.get("text", "").split()) for s in segs)
            dur = float(d.get("dur") or 0.0)
            out[key] = {
                "dur_s": round(dur, 2),
                "segments": len(segs),
                "words": words,
                "overall_wpm": round(words / max(dur / 60.0, 0.1), 1) if dur else None,
            }
    return out


def aggregate_video_group(rows: list[dict]) -> dict:
    if not rows:
        return {"n": 0}
    def gather(fn):
        vals = []
        for r in rows:
            v = fn(r)
            if v is not None:
                vals.append(v)
        return stats_summary(vals)

    return {
        "n": len(rows),
        "duration_s": gather(lambda r: None if r.get("truncated") else r["video"]["dur_s"]),
        "n_truncated_downloads": sum(1 for r in rows if r.get("truncated")),
        "hook_0_3s": {
            "burst_count": gather(lambda r: r["video"]["hook_0_3s"]["burst_count"]),
            "caption_present_rate": round(sum(1 for r in rows if r["video"]["hook_0_3s"]["caption_present_opening"]) / len(rows), 3),
            "max_zoom_pct_s": gather(lambda r: r["video"]["hook_0_3s"]["max_zoom_pct_s"]),
            "max_pan_h_s": gather(lambda r: r["video"]["hook_0_3s"]["max_pan_h_s"]),
        },
        "tempo_and_camera": {
            "cut_interval_median_s": gather(lambda r: r["video"]["cut_interval_median_s"]),
            "burst_interval_median_s": gather(lambda r: r["video"]["burst_interval_median_s"]),
            "moving_frac": gather(lambda r: r["video"]["moving_frac"]),
            "zoom_pct_s_median": gather(lambda r: r["video"]["zoom_pct_s_median"]),
            "zoom_pct_s_p90": gather(lambda r: r["video"]["zoom_pct_s_p90"]),
            "pan_h_s_median": gather(lambda r: r["video"]["pan_h_s_median"]),
            "pan_h_s_p90": gather(lambda r: r["video"]["pan_h_s_p90"]),
            "hold_median_s": gather(lambda r: r["video"]["hold_median_s"]),
            "hold_max_s": gather(lambda r: r["video"]["hold_max_s"]),
            "glide_median_s": gather(lambda r: r["video"]["glide_median_s"]),
            "glide_p90_s": gather(lambda r: r["video"].get("glide_p90_s")),
            "glide_max_s": gather(lambda r: r["video"].get("glide_max_s")),
            "easing_front_to_back_ratio": gather(lambda r: r["video"]["easing_front_to_back_ratio"]),
        },
        "palette": {
            "ocean_frac_median": gather(lambda r: r["video"]["palette"]["ocean_frac_median"]),
            "land_frac_median": gather(lambda r: r["video"]["palette"]["land_frac_median"]),
            "sat_hi_frac_median": gather(lambda r: r["video"]["palette"]["sat_hi_frac_median"]),
            "red_accent_frac_median": gather(lambda r: r["video"]["palette"]["red_accent_frac_median"]),
            "yellow_accent_frac_median": gather(lambda r: r["video"]["palette"]["yellow_accent_frac_median"]),
            "sample_ocean_hexes": [r["video"]["palette"]["ocean_hex"] for r in rows if r["video"]["palette"]["ocean_hex"]],
            "sample_land_hexes": [r["video"]["palette"]["land_hex"] for r in rows if r["video"]["palette"]["land_hex"]],
        },
        "composition": {
            "top_header_ink_median": gather(lambda r: r["video"]["composition"]["top_header_ink_median"]),
            "caption_band_ink_median": gather(lambda r: r["video"]["composition"]["caption_band_ink_median"]),
            "bottom_margin_ink_median": gather(lambda r: r["video"]["composition"]["bottom_margin_ink_median"]),
            "map_label_proxy_median": gather(lambda r: r["video"]["composition"]["map_label_proxy_median"]),
            "map_label_proxy_p90": gather(lambda r: r["video"]["composition"]["map_label_proxy_p90"]),
            "map_label_proxy_max": gather(lambda r: r["video"]["composition"]["map_label_proxy_max"]),
        },
        "audio": {
            "rms_mean_db": gather(lambda r: r["audio"]["rms_mean_db"] if r.get("audio") else None),
            "rms_p95_db": gather(lambda r: r["audio"]["rms_p95_db"] if r.get("audio") else None),
            "speech_band_p5_db": gather(lambda r: r["audio"]["speech_band_p5_db"] if r.get("audio") else None),
            "speech_active_frac": gather(lambda r: r["audio"]["speech_active_frac"] if r.get("audio") else None),
            "pause_median_ms": gather(lambda r: r["audio"]["pause_median_ms"] if r.get("audio") else None),
            "pause_max_ms": gather(lambda r: r["audio"]["pause_max_ms"] if r.get("audio") else None),
            "onsets_per_s": gather(lambda r: r["audio"]["onsets_per_s"] if r.get("audio") else None),
        },
    }


def _rel(p: Path) -> str:
    try:
        return str(Path(p).resolve().relative_to(REPO_ROOT))
    except ValueError:
        return Path(p).name


def build_camera_policy(agg_all: dict) -> dict:
    """Event-bound camera policy: presets give ONLY easing shape + QC bounds (from measured p10/p90)."""
    tc = agg_all["tempo_and_camera"]
    er = tc["easing_front_to_back_ratio"]
    mf = tc["moving_frac"]
    return {
        "target_and_timing_binding": "event_bound_only",
        "fixed_timers_or_fixed_coords_allowed": False,
        "description": "Camera destinations and timing are NEVER fixed timers. They are computed dynamically from each scene's emphasized asset bbox/coordinates (territory polygon, advancing route/arrow tip, or key number label). Presets provide ONLY (a) easing curve shape and (b) QC bounds.",
        "easing_curve_shape": {"type": "exp_out", "k": 0.75,
                               "measured_front_to_back_ratio_median": er["median"],
                               "measured_front_to_back_ratio_p10_p90": [er["p10"], er["p90"]]},
        "qc_bounds": {
            "hold_min_s": 0.5, "hold_readability_target_s": [0.5, 1.0], "hold_max_s": 2.5,
            "hold_trigger": "key_number_or_label_only",
            "static_ratio_target": round(1.0 - mf["median"], 3),
            "static_ratio_bounds": [round(1.0 - mf["p90"], 3), round(1.0 - mf["p10"], 3)],
            "zoom_pct_s_p90_upper_bound": tc["zoom_pct_s_p90"]["p90"],
            # longest single continuous camera move: per-video max glide, p90 across videos
            "max_single_glide_s": (tc.get("glide_max_s") or {}).get("p90"),
            "single_glide_s_warn": (tc.get("glide_max_s") or {}).get("median"),
            "single_glide_s_p90_reference": (tc.get("glide_p90_s") or {}).get("median"),
            "pan_h_s_p90_upper_bound": round(tc["pan_h_s_p90"]["p90"], 4),
            "max_labels_on_screen": 4, "top_14pct_clear": True,
            "top_header_ink_upper_bound": round(float(agg_all["composition"]["top_header_ink_median"]["p90"]), 5),
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta-168", type=Path, default=META_168_DEFAULT)
    ap.add_argument("--precision-raw", type=Path, default=PRECISION_RAW_DEFAULT)
    ap.add_argument("--playlist-presets", type=Path, default=PLAYLIST_PRESETS_DEFAULT)
    ap.add_argument("--refs-metrics", type=Path, default=REFS_METRICS_DEFAULT)
    ap.add_argument("--mp4-dir", type=Path, default=REF_MP4_DIR_DEFAULT)
    ap.add_argument("--extra-mp4-dir", type=Path, action="append", default=[], help="Additional dirs (e.g. batch downloads)")
    ap.add_argument("--tmp-dir", type=Path, default=REPO_ROOT.parent / "tmp_audio")
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    ap.add_argument("--max-videos", type=int, default=0, help="0 = process all matched local MP4s")
    ap.add_argument("--from-measurements", type=Path, default=None,
                    help="Skip MP4 measurement; re-aggregate from a per-video list or a presets JSON's per_video_measurements "
                         "(deterministic: regenerates the committed geoglobetales_presets.json byte-for-byte)")
    ap.add_argument("--with-timestamp", action="store_true", help="add generated_at/elapsed (breaks byte-exact reproducibility)")
    ap.add_argument("--channel", default=None,
                    help="Measure every MP4 in --mp4-dir as this channel (no GGT catalog id filter). "
                         "Use when learning a non-GGT reference channel.")
    ap.add_argument("--channel-url", default=None, help="Optional channel URL stored in sources.channel")
    args = ap.parse_args()

    t_start = time.time()
    args.tmp_dir.mkdir(parents=True, exist_ok=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)

    meta168 = json.loads(args.meta_168.read_text(encoding="utf-8"))
    by_id = {x["id"]: x for x in meta168}
    catalog_summary = analyze_catalog_168(args.meta_168)
    precision_summary = load_precision_raw(args.precision_raw)
    src_presets = None
    if args.from_measurements is not None:
        try:
            src_presets = json.loads(Path(args.from_measurements).read_text(encoding="utf-8"))
        except Exception:
            src_presets = None
    for base in ((src_presets or {}).get("precision_720p_2vid_summary"),
                 (json.loads(PRECISION_SNAPSHOT_DEFAULT.read_text(encoding="utf-8"))
                  if PRECISION_SNAPSHOT_DEFAULT.is_file() else None)):
        if not base:
            continue
        for k, v in base.items():
            precision_summary.setdefault(k, v)
    pp = json.loads(args.playlist_presets.read_text(encoding="utf-8"))

    refs_metrics_summary = None
    if args.refs_metrics.exists():
        rm = json.loads(args.refs_metrics.read_text(encoding="utf-8"))
        refs_metrics_summary = {
            "ggt_medians_n22": rm.get("medians", {}).get("ggt"),
            "thresholds": rm.get("thresholds"),
        }

    if args.from_measurements:
        src = json.loads(args.from_measurements.read_text(encoding="utf-8"))
        per_video = src["per_video_measurements"] if isinstance(src, dict) else src
        mp4s = []
    else:
        per_video = None
    # Find matched GGT MP4s (or every MP4 when --channel is set)
    mp4s = []
    seen_ids = set()
    channel_mode = bool(args.channel)
    for d in ([] if per_video is not None else [args.mp4_dir] + list(args.extra_mp4_dir)):
        if not d.exists():
            continue
        for m in sorted(d.rglob("*.mp4")):
            if channel_mode:
                vid = m.stem
                # skip sidecar transcodes
                if vid.endswith(".f616") or vid.endswith("_h264"):
                    continue
                if vid not in seen_ids:
                    seen_ids.add(vid)
                    mp4s.append((vid, m))
                continue
            vid = next((v for v in by_id if v in m.name), None)
            # one file per id (prefer first dir / non-_h264 duplicates are skipped)
            if vid and vid not in seen_ids:
                seen_ids.add(vid)
                mp4s.append((vid, m))
    if not channel_mode:
        mp4s.sort(key=lambda pair: -int(by_id[pair[0]].get("views") or 0))
    if args.max_videos > 0:
        mp4s = mp4s[: args.max_videos]

    def _info_json(mp4_path: Path) -> dict:
        for cand in (mp4_path.with_suffix(".info.json"), mp4_path.parent / f"{mp4_path.stem}.info.json"):
            if cand.is_file():
                try:
                    return json.loads(cand.read_text())
                except Exception:
                    return {}
        return {}

    if per_video is None:
        per_video = []
    for vid, mp4_path in mp4s:
        if channel_mode and vid not in by_id:
            info = _info_json(mp4_path)
            title = info.get("title") or info.get("fulltitle") or vid
            views = int(info.get("view_count") or 0)
            pub = info.get("upload_date")
            desc = info.get("description") or ""
            theme = classify_playlist_theme(title, desc)
            meta = {"title": title, "views": views, "pub": pub, "desc": desc}
        else:
            meta = by_id[vid]
            theme = classify_playlist_theme(meta.get("title", ""), meta.get("desc", ""))
        print(f"[extract] {vid} ({theme}, {int(meta.get('views') or 0):,} views) {mp4_path.name}", flush=True)
        vstat = extract_video_stats(mp4_path)
        astat = extract_audio_stats(mp4_path, args.tmp_dir)
        if vstat:
            per_video.append({
                "id": vid,
                "title": meta.get("title"),
                "views": int(meta.get("views") or 0),
                "pub": meta.get("pub"),
                "theme_proxy": theme,
                "source_file": mp4_path.name,
                # android_vr format-18 downloads 403 after ~55-61s; those files cover only the first part
                "truncated": ".trunc" in mp4_path.name,
                "video": vstat,
                "audio": astat,
                **({"channel": args.channel} if channel_mode else {}),
            })

    # Clean tmp_dir if empty
    try:
        shutil.rmtree(args.tmp_dir, ignore_errors=True)
    except Exception:
        pass

    agg_all = aggregate_video_group(per_video)
    agg_war = aggregate_video_group([r for r in per_video if r["theme_proxy"] == "historical_war"])
    agg_mod = aggregate_video_group([r for r in per_video if r["theme_proxy"] == "modern_geo"])

    # Build playlist-specific presets merging GGT measurements + playlist_presets.json
    playlists_out = {}
    for pl_name in ("biblical", "historical_war", "modern_geo"):
        base_pl = pp.get("playlists", {}).get(pl_name, {})
        if pl_name == "biblical":
            ggt_sub = {"n": 0, "note": "GeoGlobeTales 168편 카탈로그에 성경 소재 0편 — 리듬/카메라/자막 규격은 GGT 전체 중앙값·범위에서 상속하고, 색감·연대 레일·지리 DB는 playlist_presets.json을 사용."}
            dur_range = [55, 85]
        elif pl_name == "historical_war":
            ggt_sub = agg_war
            dur_range = [
                int(round((agg_war.get("duration_s") or {}).get("p10") or 62)),
                int(round((agg_war.get("duration_s") or {}).get("p90") or 101)),
            ]
        else:
            ggt_sub = agg_mod
            dur_range = [
                int(round((agg_mod.get("duration_s") or {}).get("p10") or 60)),
                int(round((agg_mod.get("duration_s") or {}).get("p90") or 98)),
            ]

        playlists_out[pl_name] = {
            "label": base_pl.get("label"),
            "ko": base_pl.get("ko"),
            "ggt_analog_sample": ggt_sub,
            "recommended_ranges": {
                "duration_s_range": dur_range,
                "post_2025_10_ggt_duration_p10_p90": [
                    catalog_summary["post_2025_10_era"]["duration_s"]["p10"],
                    catalog_summary["post_2025_10_era"]["duration_s"]["p90"],
                ],
                "target_wpm_range": [175, 210],
                "caption_band_y_pct_range": [70.0, 76.0],
                "caption_font_px_1080_range": [40, 66],
                "beat_duration_s_range": [2.5, 4.5],
                "max_still_hold_s": 2.0,
                "min_hold_s": 0.45,
                "max_concurrent_map_labels": 4,
                "hook_0_3s_min_bursts": 2,
                "bgm_bed_default": False,
                "terrain_basemap_mode": "dem_hillshade_plus_chaikin_borders",
            },
            "visual_and_geo_from_playlist_presets": {
                "map_plate": base_pl.get("map_plate"),
                "palette": base_pl.get("palette"),
                "geo_primary": (base_pl.get("geo") or {}).get("primary_borders"),
                "audio_bank_ref": base_pl.get("audio"),
            },
        }

    # Build deterministic QC thresholds strictly grounded in measured p10/p90 & precision audit
    qc_thresholds = {
        "duration_s": {"min": 45.0, "post_2025_10_ggt_p10": catalog_summary["post_2025_10_era"]["duration_s"]["p10"], "post_2025_10_ggt_p90": catalog_summary["post_2025_10_era"]["duration_s"]["p90"], "max": 115.0},
        "hook_first_3s": {"caption_present_at_t0_4s": True, "min_motion_bursts": 2, "max_empty_intro_s": 0.0},
        "camera_presets": {
            "allow_1to1_flight_copying": False,
            "moving_frac_range": [agg_all["tempo_and_camera"]["moving_frac"]["p10"], agg_all["tempo_and_camera"]["moving_frac"]["p90"]],
            "zoom_pct_s_median_range": [agg_all["tempo_and_camera"]["zoom_pct_s_median"]["p10"], agg_all["tempo_and_camera"]["zoom_pct_s_median"]["p90"]],
            "zoom_pct_s_p90_cap": agg_all["tempo_and_camera"]["zoom_pct_s_p90"]["p90"],
            "pan_h_s_median_range": [agg_all["tempo_and_camera"]["pan_h_s_median"]["p10"], agg_all["tempo_and_camera"]["pan_h_s_median"]["p90"]],
            "min_hold_s": 0.45,
            "max_hold_s": 2.5,
            "preferred_easing": "exp_out" if (agg_all["tempo_and_camera"]["easing_front_to_back_ratio"]["median"] or 1.0) > 1.1 else "ease_in_out",
            "measured_easing_front_to_back_ratio": agg_all["tempo_and_camera"]["easing_front_to_back_ratio"],
        },
        "caption_and_labels": {
            "caption_y_pct_720p_measured": 71.4,
            "caption_cap_h_pct_measured": 2.42,
            "caption_1080p_y_range": [1340, 1465],
            "caption_1080p_font_px_range": [40, 66],
            "top_header_ink_max": round(float(agg_all["composition"]["top_header_ink_median"]["p90"]), 5),
            "max_labels_on_screen": 4,
            "min_label_dwell_s": 1.0,
            "simultaneous_conflicting_numbers": 0,
        },
        "palette": {
            "ocean_frac_range": [agg_all["palette"]["ocean_frac_median"]["p10"], agg_all["palette"]["ocean_frac_median"]["p90"]],
            "sat_hi_frac_max": round(float(agg_all["palette"]["sat_hi_frac_median"]["p90"]), 4),
            "sample_ocean_hexes": agg_all["palette"]["sample_ocean_hexes"][:8],
            "sample_land_hexes": agg_all["palette"]["sample_land_hexes"][:8],
        },
        "audio": {
            "bgm_bed_default": False,
            "max_pause_s": round(float(agg_all["audio"]["pause_max_ms"]["p90"]) / 1000.0, 2),
            "median_pause_ms_range": [agg_all["audio"]["pause_median_ms"]["p10"], agg_all["audio"]["pause_median_ms"]["p90"]],
            "onsets_per_s_range": [agg_all["audio"]["onsets_per_s"]["p10"], agg_all["audio"]["onsets_per_s"]["p90"]],
        },
        "side_by_side_qc_required": True,
    }

    output = {
        "schema": "flipcut.geoglobetales_presets/1.0",
        **({"generated_at_kst": datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S KST")} if args.with_timestamp else {}),
        "generator": "flipcut/timelapse/ggt_learning/extract_ggt_presets.py",
        **({"elapsed_s": round(time.time() - t_start, 2)} if args.with_timestamp else {}),
        "sources": {
            "catalog_168": "flipcut/research/ggt_recent_analysis/meta_all168_full.json",
            "precision_raw_2": "flipcut/research/ggt_precision/raw/",
            "local_ref_mp4s_measured": len(per_video),
            "refs_metrics_json": _rel(args.refs_metrics) if refs_metrics_summary else None,
            "playlist_presets_json": _rel(args.playlist_presets),
            **({"channel": {"name": args.channel, "url": args.channel_url, "n": len(per_video)}} if args.channel else {}),
        },
        "catalog_168_summary": catalog_summary,
        "precision_720p_2vid_summary": precision_summary,
        "refs_metrics_summary": refs_metrics_summary,
        "measured_mp4s_overall": agg_all,
        "playlists": playlists_out,
        "qc_thresholds": qc_thresholds,
        "camera_policy": build_camera_policy(agg_all),
        "per_video_measurements": per_video,
    }

    args.out.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.out} ({len(per_video)} MP4s, {time.time() - t_start:.1f}s)")


if __name__ == "__main__":
    main()
