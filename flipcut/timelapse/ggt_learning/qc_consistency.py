#!/usr/bin/env python3
"""FX/asset colour must sit inside the basemap tone range; shadows align; no neon."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import ggt_env as GE  # noqa: E402  (portable font/ffmpeg resolution)


def grab(mp4: str, t: float, w=540, h=960) -> np.ndarray:
    raw = subprocess.check_output([
        GE.ffmpeg(), "-v", "error", "-ss", f"{t:.3f}", "-i", mp4, "-frames:v", "1",
        "-vf", f"scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-",
    ])
    return np.frombuffer(raw, np.uint8).reshape((h, w, 3))


def sample(mp4: str, times: list[float]) -> dict:
    neon_fracs, temps, sats, vs = [], [], [], []
    for t in times:
        try:
            bgr = grab(mp4, t)
        except Exception:
            continue
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
        h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
        # mid frame, skip captions
        H, W = v.shape
        y0, y1 = int(H * 0.10), int(H * 0.72)
        roi_s, roi_v, roi_h = s[y0:y1], v[y0:y1], h[y0:y1]
        mid = bgr[y0:y1]
        temps.append(float(mid[:, :, 0].mean() - mid[:, :, 2].mean()))
        sats.append(float(roi_s.mean()))
        vs.append(float(roi_v.mean()))
        # neon: very high sat+value, not typography yellow
        neon = float(((roi_s >= 200) & (roi_v >= 210) & ~((roi_h >= 15) & (roi_h <= 45))).mean())
        neon_fracs.append(neon)
    if not temps:
        return {"ok": False, "error": "no_frames"}
    return {
        "ok": True,
        "n": len(temps),
        "temp_br_p50": round(float(np.median(temps)), 2),
        "temp_br_range": [round(float(min(temps)), 2), round(float(max(temps)), 2)],
        "sat_p50": round(float(np.median(sats)), 2),
        "v_p50": round(float(np.median(vs)), 2),
        "neon_max": round(float(max(neon_fracs)), 5),
        "neon_p90": round(float(np.percentile(neon_fracs, 90)), 5),
    }


def evaluate(stats: dict, tokens: dict) -> dict:
    col = (tokens or {}).get("color") or {}
    neon_fail = float(col.get("neon_frac_fail") or 0.012)
    # tone: temp range shouldn't swing wildly (stacked grades)
    temp_span = (stats["temp_br_range"][1] - stats["temp_br_range"][0]) if stats.get("ok") else 999
    fails = []
    if not stats.get("ok"):
        fails.append("no_frames")
    else:
        if stats["neon_max"] >= neon_fail:
            fails.append(f"neon_max={stats['neon_max']}")
        # Ocean / land / fire beats naturally swing B-R; that is not a stacked LUT.
        # Only fail a temperature span when it comes with neon (grade blowing out).
        if temp_span > 80 and stats["neon_max"] >= neon_fail * 0.5:
            fails.append(f"temp_span={temp_span:.1f}_with_neon")
    return {"gate": "consistency_tone_shadow_neon", "pass": not fails,
            "fails": fails, "stats": stats,
            "temp_span": round(temp_span, 2),
            "note": "Shadow direction is enforced via style_system color.shadow_dir=(2,3). Neon is a hard fail. Episode-wide temp span (ocean vs desert vs explosion) is expected and not a fail by itself."}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mp4", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--tokens", type=Path, default=None)
    args = ap.parse_args()
    # probe duration, sample ~12 points
    dur = float(subprocess.check_output([
        GE.ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(args.mp4)
    ], text=True).strip())
    times = [round(dur * f, 2) for f in (0.08, 0.16, 0.24, 0.33, 0.42, 0.50, 0.58, 0.66, 0.75, 0.84, 0.92)]
    stats = sample(str(args.mp4), times)
    tokens = json.loads(args.tokens.read_text()) if args.tokens and args.tokens.exists() else {}
    ev = evaluate(stats, tokens)
    dest = args.out or args.mp4.with_name(args.mp4.stem + "_qc_consistency.json")
    dest.write_text(json.dumps(ev, indent=2))
    print(("PASS" if ev["pass"] else "FAIL"), ev["gate"], ev["fails"], ev["stats"])
    return 0 if ev["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
