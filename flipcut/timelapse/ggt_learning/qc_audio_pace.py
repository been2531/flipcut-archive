#!/usr/bin/env python3
"""Deterministic Audio Pace & Pause QC for GGT-style narrated Shorts.

Measures directly from the rendered MP4 (16kHz mono PCM via ffmpeg) plus optional
narration metadata (WordBoundary timestamps + tts_rate):
  - Overall WPM (spoken words / total duration)
  - Speaking WPM (spoken words / active speech duration)
  - Pause durations (median, p90, max) from acoustic RMS envelope AND word gaps
  - Forbids TTS slowdown (rate < 0%, e.g. -13%)

Thresholds documented in flipcut/timelapse/ggt_learning/rules.yaml (audio_pace_qc).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggt_env as GE  # noqa: E402

import numpy as np
import yaml

RULES_DEFAULT = Path(__file__).resolve().parent / "rules.yaml"


def _int_to_words(n: int) -> list[str]:
    ones = [
        "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
        "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
    ]
    tens = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

    def under_1000(x: int) -> list[str]:
        out: list[str] = []
        if x >= 100:
            out += [ones[x // 100], "hundred"]
            x %= 100
        if x >= 20:
            out.append(tens[x // 10])
            if x % 10:
                out.append(ones[x % 10])
        elif x > 0 or not out:
            out.append(ones[x])
        return out

    if n == 0:
        return ["zero"]
    if 1900 <= n <= 2099:
        hi, lo = n // 100, n % 100
        if hi == 20 and lo < 10:
            return ["two", "thousand"] + ([ones[lo]] if lo else [])
        return under_1000(hi) + (under_1000(lo) if lo else ["hundred"])
    out: list[str] = []
    if n >= 1_000_000:
        out += under_1000(n // 1_000_000) + ["million"]
        n %= 1_000_000
    if n >= 1000:
        out += under_1000(n // 1000) + ["thousand"]
        n %= 1000
    if n > 0:
        out += under_1000(n)
    return out


def count_spoken_words(lines: list[str]) -> int:
    total = 0
    for line in lines:
        for tok in re.findall(r"[A-Za-z0-9,]+", line):
            clean = tok.replace(",", "")
            if clean.isdigit():
                total += len(_int_to_words(int(clean)))
            else:
                total += 1
    return total


def extract_pcm_16k(video_path: Path) -> tuple[np.ndarray, int]:
    sr = 16000
    cmd = [
        GE.ffmpeg(), "-nostdin", "-v", "error",
        "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-",
    ]
    raw = subprocess.check_output(cmd, timeout=30)
    pcm = np.frombuffer(raw, dtype=np.float32)
    return pcm, sr


def segment_speech_pcm(pcm: np.ndarray, sr: int, min_pause_s: float = 0.14) -> dict:
    win = int(0.020 * sr)
    hop = int(0.010 * sr)
    hop_s = hop / sr
    if len(pcm) < win:
        return {"total_dur_s": len(pcm) / sr, "speech_active_s": 0.0, "pauses_s": []}

    n_frames = 1 + (len(pcm) - win) // hop
    rms = np.empty(n_frames, dtype=np.float32)
    for i in range(n_frames):
        seg = pcm[i * hop : i * hop + win]
        rms[i] = float(np.sqrt(np.mean(seg * seg)))

    p90 = float(np.percentile(rms, 90))
    thr = max(1e-4, p90 * 0.08)
    raw_sp = rms > thr

    # Drop isolated micro-transients (< 90ms) such as a brief SFX pop inside silence
    sp = raw_sp.copy()
    min_sp_hops = max(1, int(round(0.09 / hop_s)))
    in_run, rs = False, 0
    for idx, val in enumerate(sp):
        if val and not in_run:
            in_run, rs = True, idx
        elif not val and in_run:
            if idx - rs < min_sp_hops:
                sp[rs:idx] = False
            in_run = False
    if in_run and len(sp) - rs < min_sp_hops:
        sp[rs:] = False

    # Bridge short articulatory dips (< min_pause_s) inside phrases
    min_pause_hops = max(2, int(round(min_pause_s / hop_s)))
    in_gap, gs = False, 0
    for idx, val in enumerate(sp):
        if not val and not in_gap:
            in_gap, gs = True, idx
        elif val and in_gap:
            if idx - gs < min_pause_hops:
                sp[gs:idx] = True
            in_gap = False

    sp_idx = np.where(sp)[0]
    if sp_idx.size == 0:
        return {"total_dur_s": len(pcm) / sr, "speech_active_s": 0.0, "pauses_s": []}

    pauses: list[float] = []
    in_gap, gs = False, 0
    for idx in range(int(sp_idx[0]), int(sp_idx[-1]) + 1):
        if not sp[idx] and not in_gap:
            in_gap, gs = True, idx
        elif sp[idx] and in_gap:
            pauses.append(round((idx - gs) * hop_s, 4))
            in_gap = False

    speech_active_s = float(np.sum(sp)) * hop_s
    return {
        "total_dur_s": round(len(pcm) / sr, 4),
        "speech_active_s": round(speech_active_s, 4),
        "speech_start_s": round(int(sp_idx[0]) * hop_s, 4),
        "speech_end_s": round(int(sp_idx[-1]) * hop_s, 4),
        "pauses_s": pauses,
        "rms_p90": round(p90, 5),
        "rms_threshold": round(thr, 5),
    }


def _parse_rate(val: str | float | None) -> float | None:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    return float(str(val).strip().rstrip("%"))


def evaluate_audio_pace(
    video_path: Path,
    narration_meta_path: Path | None = None,
    rules_path: Path = RULES_DEFAULT,
    tts_rate_override: str | None = None,
) -> dict:
    rules = yaml.safe_load(rules_path.read_text(encoding="utf-8")).get("audio_pace_qc", {})

    if narration_meta_path is None:
        cand = video_path.with_suffix(".narration_meta.json")
        if cand.is_file():
            narration_meta_path = cand

    meta = json.loads(narration_meta_path.read_text(encoding="utf-8")) if narration_meta_path and narration_meta_path.is_file() else {}

    pcm, sr = extract_pcm_16k(video_path)
    seg = segment_speech_pcm(pcm, sr, min_pause_s=0.14)

    lines = meta.get("lines") or []
    words_meta = meta.get("words") or []
    spoken_words = count_spoken_words(lines) if lines else len(words_meta)
    wb_tokens = len(words_meta)

    total_dur_s = seg["total_dur_s"]
    speech_active_s = seg["speech_active_s"]
    wpm_overall = round(spoken_words / (total_dur_s / 60.0), 2) if total_dur_s > 0 and spoken_words > 0 else None
    wpm_speaking = round(spoken_words / (speech_active_s / 60.0), 2) if speech_active_s > 0 and spoken_words > 0 else None

    pauses = seg["pauses_s"]
    pause_med = round(float(np.median(pauses)), 4) if pauses else 0.0
    pause_p90 = round(float(np.percentile(pauses, 90)), 4) if pauses else 0.0
    pause_max = round(float(max(pauses)), 4) if pauses else 0.0

    # Also compute WordBoundary inter-word gaps >= 0.14s if metadata available
    wb_pauses: list[float] = []
    for a, b in zip(words_meta, words_meta[1:]):
        gap = float(b["t0"]) - (float(a["t0"]) + float(a["dur"]))
        if gap >= 0.14:
            wb_pauses.append(round(gap, 4))

    tts_rate_pct = _parse_rate(tts_rate_override)
    if tts_rate_pct is None:
        tts_rate_pct = _parse_rate(meta.get("tts_rate_pct", meta.get("tts_rate")))

    checks: list[dict] = []

    def add_check(name: str, val, status: str, detail: str):
        checks.append({"metric": name, "value": val, "status": status, "detail": detail})

    # 1. TTS slowdown forbidden
    min_rate = float(rules.get("min_tts_rate_pct", 0.0))
    if tts_rate_pct is not None:
        if rules.get("forbid_negative_tts_rate", True) and tts_rate_pct < min_rate:
            add_check("tts_rate_pct", tts_rate_pct, "FAIL", f"TTS slowdown {tts_rate_pct:+.1f}% < {min_rate:+.1f}% forbidden")
        else:
            add_check("tts_rate_pct", tts_rate_pct, "PASS", f"TTS rate {tts_rate_pct:+.1f}% >= {min_rate:+.1f}%")
    else:
        add_check("tts_rate_pct", None, "WARN", "No tts_rate metadata provided")

    # 2. Overall WPM
    p_lo, p_hi = rules.get("wpm_overall_bounds_pass", [170.0, 198.0])
    w_lo, w_hi = rules.get("wpm_overall_bounds_warn", [160.0, 212.0])
    if wpm_overall is None:
        add_check("wpm_overall", None, "FAIL", "Could not measure overall WPM")
    elif p_lo <= wpm_overall <= p_hi:
        add_check("wpm_overall", wpm_overall, "PASS", f"Within PASS [{p_lo}, {p_hi}] (GGT ref 179.5-183.1)")
    elif w_lo <= wpm_overall <= w_hi:
        add_check("wpm_overall", wpm_overall, "WARN", f"Outside PASS [{p_lo}, {p_hi}], inside WARN [{w_lo}, {w_hi}]")
    else:
        add_check("wpm_overall", wpm_overall, "FAIL", f"Outside WARN [{w_lo}, {w_hi}]")

    # 3. Speaking WPM
    sp_lo, sp_hi = rules.get("wpm_speaking_bounds_pass", [185.0, 222.0])
    sw_lo, sw_hi = rules.get("wpm_speaking_bounds_warn", [175.0, 235.0])
    if wpm_speaking is None:
        add_check("wpm_speaking", None, "FAIL", "Could not measure speaking WPM")
    elif sp_lo <= wpm_speaking <= sp_hi:
        add_check("wpm_speaking", wpm_speaking, "PASS", f"Within PASS [{sp_lo}, {sp_hi}] (GGT ref 195.8-208.6)")
    elif sw_lo <= wpm_speaking <= sw_hi:
        add_check("wpm_speaking", wpm_speaking, "WARN", f"Outside PASS [{sp_lo}, {sp_hi}], inside WARN [{sw_lo}, {sw_hi}]")
    else:
        add_check("wpm_speaking", wpm_speaking, "FAIL", f"Outside WARN [{sw_lo}, {sw_hi}]")

    # 4. Pause median
    pm_lo, pm_hi = rules.get("pause_median_s_pass", [0.15, 0.40])
    wm_lo, wm_hi = rules.get("pause_median_s_warn", [0.10, 0.55])
    if pm_lo <= pause_med <= pm_hi:
        add_check("pause_median_s", pause_med, "PASS", f"Within PASS [{pm_lo}, {pm_hi}]s (GGT ref 0.24-0.32s)")
    elif wm_lo <= pause_med <= wm_hi:
        add_check("pause_median_s", pause_med, "WARN", f"Outside PASS [{pm_lo}, {pm_hi}]s, inside WARN [{wm_lo}, {wm_hi}]s")
    else:
        add_check("pause_median_s", pause_med, "FAIL", f"Outside WARN [{wm_lo}, {wm_hi}]s")

    # 5. Pause p90
    p90_pass = float(rules.get("pause_p90_s_pass_max", 0.66))
    p90_warn = float(rules.get("pause_p90_s_warn_max", 0.85))
    if pause_p90 <= p90_pass:
        add_check("pause_p90_s", pause_p90, "PASS", f"<= {p90_pass}s GGT p90 cap")
    elif pause_p90 <= p90_warn:
        add_check("pause_p90_s", pause_p90, "WARN", f"Above {p90_pass}s, <= {p90_warn}s")
    else:
        add_check("pause_p90_s", pause_p90, "FAIL", f"Exceeds {p90_warn}s max pause p90")

    statuses = [c["status"] for c in checks]
    overall = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")

    return {
        "video": str(video_path),
        "narration_meta": str(narration_meta_path) if narration_meta_path else None,
        "status": overall,
        "summary_counts": {s: statuses.count(s) for s in ("PASS", "WARN", "FAIL")},
        "metrics": {
            "total_dur_s": total_dur_s,
            "speech_active_s": speech_active_s,
            "spoken_words": spoken_words,
            "word_boundary_tokens": wb_tokens,
            "tts_rate_pct": tts_rate_pct,
            "wpm_overall": wpm_overall,
            "wpm_speaking": wpm_speaking,
            "pause_count": len(pauses),
            "pauses_s": pauses,
            "pause_median_s": pause_med,
            "pause_p90_s": pause_p90,
            "pause_max_s": pause_max,
            "word_boundary_pauses_s": wb_pauses,
            "word_boundary_pause_median_s": round(float(np.median(wb_pauses)), 4) if wb_pauses else 0.0,
            "word_boundary_pause_p90_s": round(float(np.percentile(wb_pauses, 90)), 4) if wb_pauses else 0.0,
        },
        "checks": checks,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", type=Path, required=True)
    ap.add_argument("--narration-meta", type=Path, default=None)
    ap.add_argument("--tts-rate", type=str, default=None)
    ap.add_argument("--rules", type=Path, default=RULES_DEFAULT)
    ap.add_argument("--out-json", type=Path, default=GE.out_dir() / "qc_audio_pace_report.json")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    rep = evaluate_audio_pace(args.video, args.narration_meta, args.rules, args.tts_rate)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"Audio Pace QC: {rep['status']} | counts={rep['summary_counts']} | metrics={json.dumps({k: v for k, v in rep['metrics'].items() if not isinstance(v, list)})}")
    for c in rep["checks"]:
        print(f"  [{c['status']:4s}] {c['metric']}: {c['value']} ({c['detail']})")
    print(f"Report: {args.out_json}")
    if args.strict and rep["status"] == "FAIL":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
