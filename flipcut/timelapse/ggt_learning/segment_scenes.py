#!/usr/bin/env python3
"""Deterministic scene-type segmentation + transition + typography stats for map Shorts (no AI).

For each MP4 (low-res is fine, e.g. 360x640):
  pass A (4 fps, 180x320): global camera motion via ORB + partial affine (zoom %/s, pan H/s),
          HSV-hist cut/dissolve detection, red/flash colour events, thin-line (route) growth,
          map hue-change area (territory recolour).
  pass B (2 fps, 360x640): map-embedded typography (bright fill + dark stroke glyphs) ->
          text-line count, largest cap height %H, position (cx%, cy%).
Segments = intervals between cuts/dissolves, further split at camera beats
(a >=0.5s hold followed by a large move). Each segment gets ONE scene type from rules.yaml:
  hook_3step_pullout, territory_shift, route_or_corridor, battle_or_chokepoint_flash,
  comparison_or_reveal, ending_payoff   (fallback: establishing_or_other)
using fixed, documented heuristics (see classify_segment). Outputs per-video segments and
aggregated per-scene-type ranges (median + p10/p90, never means alone).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggt_env as GE  # noqa: E402

import cv2
import numpy as np

SCENE_TYPES = [
    "hook_3step_pullout", "territory_shift", "route_or_corridor",
    "battle_or_chokepoint_flash", "comparison_or_reveal", "ending_payoff", "establishing_or_other",
]


def stats(vals):
    vals = [float(v) for v in vals if v is not None and np.isfinite(v)]
    if not vals:
        return None
    a = np.array(vals)
    return {"n": int(a.size), "median": round(float(np.median(a)), 3), "p10": round(float(np.percentile(a, 10)), 3),
            "p90": round(float(np.percentile(a, 90)), 3), "min": round(float(a.min()), 3), "max": round(float(a.max()), 3)}


def probe(mp4: Path):
    out = subprocess.check_output([GE.ffprobe(), "-v", "error", "-select_streams", "v:0", "-count_packets",
                                   "-show_entries", "stream=width,height,nb_read_packets,r_frame_rate",
                                   "-of", "json", str(mp4)], text=True, timeout=60)
    s = json.loads(out)["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    fps = float(num) / max(1.0, float(den))
    return int(s["width"]), int(s["height"]), fps, int(s.get("nb_read_packets") or 0) / max(1.0, fps)


def decode(mp4: Path, w: int, h: int, fps: float, vf_pre: str = ""):
    vf = f"{vf_pre}fps={fps},scale={w}:{h}:flags=area"
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "quiet", "-err_detect", "ignore_err", "-i", str(mp4),
           "-vf", vf, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True, timeout=240).stdout
    fb = w * h * 3
    n = len(raw) // fb
    return np.frombuffer(raw[: n * fb], dtype=np.uint8).reshape((n, h, w, 3)) if n else np.zeros((0, h, w, 3), np.uint8)


def crop_filter(w0: int, h0: int) -> str:
    """Horizontal (16:9) sources: centre-crop a 9:16 window so all metrics share the vertical frame."""
    if w0 > h0:
        cw = int(h0 * 9 / 16) // 2 * 2
        return f"crop={cw}:{h0}:{(w0 - cw) // 2}:0,"
    return ""


# ---------- pass A: motion / colour ----------
def pass_motion(frames: np.ndarray, fps: float):
    H, W = frames.shape[1:3]
    my0, my1 = int(H * 0.12), int(H * 0.66)
    orb = cv2.ORB_create(600)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    rows = []
    prev = None
    for i, fr in enumerate(frames):
        t = i / fps
        hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
        hh, ss, vv = hsv[..., 0].astype(np.int16), hsv[..., 1].astype(np.int16), hsv[..., 2].astype(np.int16)
        mh, ms, mv = hh[my0:my1], ss[my0:my1], vv[my0:my1]
        gray = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)[my0:my1]
        hist = cv2.calcHist([hsv[my0:my1]], [0, 1], None, [18, 16], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        red = float(np.mean(((mh <= 8) | (mh >= 170)) & (ms >= 120) & (mv >= 90)))
        bright = float(np.mean(mv))
        sat = (ms >= 110) & (mv >= 110)
        # thin saturated strokes (routes/arrows): saturated pixels removed by a 5x5 opening
        sat_u8 = sat.astype(np.uint8)
        thin = sat_u8 & (1 - cv2.morphologyEx(sat_u8, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
        thin_frac = float(np.mean(thin))
        kp, des = orb.detectAndCompute(gray, None)
        row = {"t": round(t, 3), "red": red, "bright": bright, "thin": thin_frac,
               "zoom": None, "pan": None, "dx": 0.0, "dy": 0.0, "hcorr": 1.0, "mae": 0.0, "hue_change": 0.0, "scale": 1.0}
        if prev is not None:
            p_gray, p_hist, p_kp, p_des, p_h = prev
            row["mae"] = float(np.mean(np.abs(gray.astype(np.int16) - p_gray.astype(np.int16))))
            row["hcorr"] = float(cv2.compareHist(p_hist, hist, cv2.HISTCMP_CORREL))
            if des is not None and p_des is not None and len(kp) >= 15 and len(p_kp) >= 15:
                m = bf.match(p_des, des)
                if len(m) >= 12:
                    m = sorted(m, key=lambda x: x.distance)[:120]
                    src = np.float32([p_kp[x.queryIdx].pt for x in m]).reshape(-1, 1, 2)
                    dst = np.float32([kp[x.trainIdx].pt for x in m]).reshape(-1, 1, 2)
                    M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.0)
                    if M is not None and inl is not None and int(inl.sum()) >= 8:
                        s = float(np.hypot(M[0, 0], M[0, 1]))
                        if 0.5 <= s <= 2.0:
                            row["scale"] = s
                            row["zoom"] = (s - 1.0) * fps * 100.0          # signed %/s (+ = zoom in)
                            row["pan"] = float(np.hypot(M[0, 2], M[1, 2]) / H * fps)
                            row["dx"], row["dy"] = float(M[0, 2]) / H, float(M[1, 2]) / H
                            # territory recolour: hue change in pixels after motion compensation
                            warped = cv2.warpAffine(p_h.astype(np.uint8), M, (W, my1 - my0), flags=cv2.INTER_NEAREST,
                                                    borderMode=cv2.BORDER_REPLICATE)
                            dh = np.abs(warped.astype(np.int16) - mh)
                            dh = np.minimum(dh, 180 - dh)
                            row["hue_change"] = float(np.mean((dh >= 18) & (ms >= 60)))
        rows.append(row)
        prev = (gray, hist, kp, des, mh.astype(np.int16))
    return rows


def detect_transitions(rows, fps):
    """cut: single-frame hcorr<0.55 or mae>30 with no valid affine. dissolve: >=2 consecutive frames of
    moderate hist change (0.55<=hcorr<0.85) without valid affine. zoom_through/whip: big affine move at boundary."""
    trans = []
    i = 1
    n = len(rows)
    while i < n:
        r = rows[i]
        no_aff = r["zoom"] is None
        if no_aff and (r["hcorr"] < 0.55 or r["mae"] > 30):
            trans.append({"t": r["t"], "type": "cut", "dur_s": 0.0})
            i += 1
            continue
        if no_aff and r["hcorr"] < 0.85 and r["mae"] > 6:
            j = i
            while j < n and rows[j]["zoom"] is None and rows[j]["hcorr"] < 0.9 and rows[j]["mae"] > 4:
                j += 1
            if j - i >= 2:
                trans.append({"t": rows[i]["t"], "type": "dissolve", "dur_s": round((j - i) / fps, 2)})
                i = j
                continue
        if r["zoom"] is not None and abs(r["zoom"]) >= 120:
            trans.append({"t": r["t"], "type": "zoom_through", "dur_s": round(1 / fps, 2)})
        elif r["pan"] is not None and r["pan"] >= 1.2:
            trans.append({"t": r["t"], "type": "whip_pan", "dur_s": round(1 / fps, 2)})
        i += 1
    # dedupe within 0.4s
    out = []
    for tr in trans:
        if out and tr["t"] - out[-1]["t"] < 0.4:
            continue
        out.append(tr)
    return out


def static_runs(rows, t0, t1, fps):
    holds, cur = [], 0
    for r in rows:
        if not (t0 <= r["t"] < t1) or r["zoom"] is None:
            if cur >= 2:
                holds.append(cur / fps)
            cur = 0
            continue
        if abs(r["zoom"]) < 2.5 and r["pan"] < 0.025:
            cur += 1
        else:
            if cur >= 2:
                holds.append(cur / fps)
            cur = 0
    if cur >= 2:
        holds.append(cur / fps)
    return holds


def camera_beats(rows, fps):
    """Times where a >=0.5s hold ends and a large move (|zoom|>=15%/s or pan>=0.08H/s) starts."""
    beats, cur = [], 0
    for r in rows:
        if r["zoom"] is None:
            cur = 0
            continue
        if abs(r["zoom"]) < 2.5 and r["pan"] < 0.025:
            cur += 1
        else:
            if cur / fps >= 0.5 and (abs(r["zoom"]) >= 15 or r["pan"] >= 0.08):
                beats.append(r["t"])
            cur = 0
    return beats


# ---------- pass B: typography ----------
def text_lines(fr):
    H, W = fr.shape[:2]
    y0, y1 = int(H * 0.14), int(H * 0.66)
    roi = fr[y0:y1]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    s, v = hsv[..., 1], hsv[..., 2]
    raw = (((v >= 200) & (s <= 70)) | ((v >= 175) & (s >= 100) & (hsv[..., 0] >= 15) & (hsv[..., 0] <= 35))).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(raw)
    keep = np.zeros_like(raw)
    min_h, max_h = max(5, int(H * 0.009)), int(H * 0.07)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a < 10 or h < min_h or h > max_h or w > h * 1.6 + 6:
            continue
        x0, yy0, x1, yy1 = max(0, x - 2), max(0, y - 2), min(W, x + w + 2), min(y1 - y0, y + h + 2)
        sub = (lab[yy0:yy1, x0:x1] == i).astype(np.uint8)
        ring = (cv2.dilate(sub, np.ones((3, 3), np.uint8)) > 0) & (sub == 0)
        if ring.sum() < 6 or float(np.mean(gray[yy0:yy1, x0:x1][ring] < 80)) < 0.25:
            continue
        keep[lab == i] = 1
    lines = cv2.dilate(keep, np.ones((max(1, int(H * 0.004)), max(3, int(W * 0.03))), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(lines)
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        ys, xs = np.where(keep[y:y + h, x:x + w] > 0)
        if ys.size < 20 or w < W * 0.04:
            continue
        # cap height = 80th pct of glyph heights in the line
        sub_n, _, sub_st, _ = cv2.connectedComponentsWithStats(keep[y:y + h, x:x + w])
        gh = [sub_st[k, 3] for k in range(1, sub_n) if sub_st[k, 4] >= 6]
        if len(gh) < 2:
            continue
        cap = float(np.percentile(gh, 80))
        out.append({"cap_pct_h": cap / H * 100.0, "cx_pct": (x + w / 2) / W * 100.0,
                    "cy_pct": (y0 + y + h / 2) / H * 100.0, "w_pct": w / W * 100.0, "glyphs": len(gh)})
    return out


def pass_text(frames: np.ndarray, fps: float):
    res = []
    for i, fr in enumerate(frames):
        res.append({"t": round(i / fps, 3), "lines": text_lines(fr)})
    return res


# ---------- classification ----------
def classify_segment(seg, vid_dur, full_length, red_thr):
    """Fixed priority order (first match wins):
    1 hook_3step_pullout : starts <1.0s, or starts <3.5s with net zoom-out (scale product <0.9) or >=2 bursts
    2 ending_payoff      : full-length file and segment ends within the last 6s (or covers the end)
    3 battle_or_chokepoint_flash : red area rises inside the segment (peak >= red_thr = max(0.03, 1.5*video p90)
                           and peak-start >= 0.02), or an in-shot brightness flash (+25 V in 1 frame, affine still valid)
    4 route_or_corridor  : thin saturated strokes grow >= +0.02 of map area with the max in the last 40% of the
                           segment, or consistent camera travel (|net displacement| >= 0.35 H, |net zoom| < 25%)
    5 comparison_or_reveal : >=3 simultaneous text lines, or a large label (cap >= 3.0%H) held >= 1.0s
    6 territory_shift    : motion-compensated hue-change area peak >= 0.06 with low camera motion
    7 establishing_or_other
    """
    if seg["t0"] < 1.0 or (seg["t0"] < 3.5 and (seg["net_scale"] < 0.9 or seg["bursts"] >= 2)):
        return "hook_3step_pullout"
    if full_length and seg["t1"] >= vid_dur - 6.0:
        return "ending_payoff"
    if (seg["red_peak"] >= red_thr and seg["red_rise"] >= 0.02) or seg["flash"]:
        return "battle_or_chokepoint_flash"
    if (seg["thin_growth"] >= 0.02 and seg["thin_peak_late"]) or (seg["net_disp_h"] >= 0.35 and abs(seg["net_scale"] - 1) < 0.25):
        return "route_or_corridor"
    if seg["text_lines_max"] >= 3 or seg["big_label_held_s"] >= 1.0:
        return "comparison_or_reveal"
    if seg["hue_change_peak"] >= 0.06 and seg["zoom_abs_median"] < 15:
        return "territory_shift"
    return "establishing_or_other"


def analyze_video(mp4: Path, full_length: bool, fps_a=4.0, fps_b=2.0):
    w0, h0, fps0, dur = probe(mp4)
    pre = crop_filter(w0, h0)
    fa = decode(mp4, 180, 320, fps_a, pre)
    if len(fa) < 8:
        return None
    dur = len(fa) / fps_a
    rows = pass_motion(fa, fps_a)
    del fa
    fb = decode(mp4, 360, 640, fps_b, pre)
    trows = pass_text(fb, fps_b)
    del fb

    trans = detect_transitions(rows, fps_a)
    bounds = sorted(set([0.0] + [tr["t"] for tr in trans] + camera_beats(rows, fps_a) + [dur]))
    # merge segments shorter than 0.75s into the previous one
    merged = [bounds[0]]
    for b in bounds[1:]:
        if b - merged[-1] >= 0.75 or b == dur:
            merged.append(b)
    if len(merged) >= 3 and merged[-1] - merged[-2] < 0.75:
        merged.pop(-2)

    reds = [r["red"] for r in rows]
    red_thr = max(0.03, float(np.percentile(reds, 90)) * 1.5)
    segs = []
    for t0, t1 in zip(merged[:-1], merged[1:]):
        rs = [r for r in rows if t0 <= r["t"] < t1]
        if not rs:
            continue
        val = [r for r in rs if r["zoom"] is not None]
        zabs = [abs(r["zoom"]) for r in val]
        pans = [r["pan"] for r in val]
        net_scale = float(np.prod([r["scale"] for r in val])) if val else 1.0
        bright = [r["bright"] for r in rs]
        flash = any(rs[k + 1]["bright"] - rs[k]["bright"] >= 25 and rs[k + 1]["zoom"] is not None
                    for k in range(len(rs) - 1))
        thin = [r["thin"] for r in rs]
        thin_peak_late = int(np.argmax(thin)) >= int(len(thin) * 0.6)
        net_dx = float(sum(r["dx"] for r in val)) if val else 0.0
        net_dy = float(sum(r["dy"] for r in val)) if val else 0.0
        ts = [x for x in trows if t0 <= x["t"] < t1]
        n_lines = [len(x["lines"]) for x in ts]
        caps = [ln["cap_pct_h"] for x in ts for ln in x["lines"]]
        big_frames = sum(1 for x in ts if any(ln["cap_pct_h"] >= 3.0 for ln in x["lines"]))
        seg = {
            "t0": round(t0, 2), "t1": round(t1, 2), "dur_s": round(t1 - t0, 2),
            "zoom_abs_median": round(float(np.median(zabs)), 2) if zabs else 0.0,
            "zoom_abs_p90": round(float(np.percentile(zabs, 90)), 2) if zabs else 0.0,
            "zoom_signed_median": round(float(np.median([r["zoom"] for r in val])), 2) if val else 0.0,
            "pan_h_s_median": round(float(np.median(pans)), 4) if pans else 0.0,
            "pan_h_s_p90": round(float(np.percentile(pans, 90)), 4) if pans else 0.0,
            "pan_path_h": round(float(np.sum(pans) / fps_a), 3) if pans else 0.0,
            "net_scale": round(net_scale, 3),
            "holds_s": [round(h, 2) for h in static_runs(rows, t0, t1, fps_a)],
            "bursts": int(sum(1 for r in rs if r["mae"] > 8)),
            "red_peak": round(max(r["red"] for r in rs), 4),
            "red_rise": round(max(r["red"] for r in rs) - rs[0]["red"], 4),
            "net_disp_h": round(float(np.hypot(net_dx, net_dy)), 3),
            "thin_peak_late": bool(thin_peak_late),
            "flash": bool(flash),
            "thin_growth": round(float(max(thin) - thin[0]), 5),
            "hue_change_peak": round(max(r["hue_change"] for r in rs), 4),
            "text_lines_max": int(max(n_lines)) if n_lines else 0,
            "text_lines_median": float(np.median(n_lines)) if n_lines else 0.0,
            "label_cap_pct_h_median": round(float(np.median(caps)), 2) if caps else None,
            "label_cap_pct_h_max": round(float(max(caps)), 2) if caps else None,
            "big_label_held_s": round(big_frames / fps_b, 2),
            "big_label_positions": [[round(ln["cx_pct"], 1), round(ln["cy_pct"], 1), round(ln["cap_pct_h"], 2)]
                                    for x in ts for ln in x["lines"] if ln["cap_pct_h"] >= 3.0][:6],
        }
        seg["scene_type"] = classify_segment(seg, dur, full_length, red_thr)
        segs.append(seg)

    # typography at scale (all text lines in the video)
    all_lines = [ln for x in trows for ln in x["lines"]]
    big = [ln for ln in all_lines if ln["cap_pct_h"] >= 3.0]
    typo = {
        "text_lines_per_frame": stats([len(x["lines"]) for x in trows]),
        "all_label_cap_pct_h": stats([ln["cap_pct_h"] for ln in all_lines]),
        "number_or_title_cap_pct_h": stats([ln["cap_pct_h"] for ln in big]),
        "number_or_title_cx_pct": stats([ln["cx_pct"] for ln in big]),
        "number_or_title_cy_pct": stats([ln["cy_pct"] for ln in big]),
        "place_label_cap_pct_h": stats([ln["cap_pct_h"] for ln in all_lines if ln["cap_pct_h"] < 2.6]),
    }
    return {"src_res": f"{w0}x{h0}", "cropped_to_vertical": bool(pre), "analyzed_dur_s": round(dur, 2),
            "full_length": full_length, "transitions": trans, "segments": segs, "typography": typo,
            "red_thr": round(red_thr, 4)}


def aggregate(videos: dict):
    per_type = {k: [] for k in SCENE_TYPES}
    trans_all, trans_dur = [], []
    order_pairs = {}
    for vid, v in videos.items():
        prev = None
        for s in v["segments"]:
            per_type[s["scene_type"]].append(s)
            if prev:
                key = f"{prev}->{s['scene_type']}"
                order_pairs[key] = order_pairs.get(key, 0) + 1
            prev = s["scene_type"]
        for tr in v["transitions"]:
            trans_all.append(tr["type"])
            if tr["type"] == "dissolve":
                trans_dur.append(tr["dur_s"])
    out = {}
    n_vid = len(videos)
    for k, segs in per_type.items():
        if not segs:
            out[k] = {"n_segments": 0}
            continue
        out[k] = {
            "n_segments": len(segs),
            "n_videos_with_type": sum(1 for v in videos.values() if any(s["scene_type"] == k for s in v["segments"])),
            "share_of_videos": round(sum(1 for v in videos.values() if any(s["scene_type"] == k for s in v["segments"])) / max(1, n_vid), 3),
            "duration_s": stats([s["dur_s"] for s in segs]),
            "zoom_abs_pct_s_median": stats([s["zoom_abs_median"] for s in segs]),
            "zoom_abs_pct_s_p90": stats([s["zoom_abs_p90"] for s in segs]),
            "pan_h_s_median": stats([s["pan_h_s_median"] for s in segs]),
            "pan_h_s_p90": stats([s["pan_h_s_p90"] for s in segs]),
            "net_scale": stats([s["net_scale"] for s in segs]),
            "hold_s": stats([h for s in segs for h in s["holds_s"]]),
            "text_lines_max": stats([s["text_lines_max"] for s in segs]),
            "label_cap_pct_h_median": stats([s["label_cap_pct_h_median"] for s in segs]),
            "label_cap_pct_h_max": stats([s["label_cap_pct_h_max"] for s in segs]),
        }
    tc = {t: trans_all.count(t) for t in sorted(set(trans_all))}
    per_vid_tr = [len(v["transitions"]) / max(1.0, v["analyzed_dur_s"]) * 10 for v in videos.values()]
    typ = {
        "number_or_title_cap_pct_h": stats([v["typography"]["number_or_title_cap_pct_h"]["median"] for v in videos.values() if v["typography"]["number_or_title_cap_pct_h"]]),
        "number_or_title_cy_pct": stats([v["typography"]["number_or_title_cy_pct"]["median"] for v in videos.values() if v["typography"]["number_or_title_cy_pct"]]),
        "number_or_title_cx_pct": stats([v["typography"]["number_or_title_cx_pct"]["median"] for v in videos.values() if v["typography"]["number_or_title_cx_pct"]]),
        "place_label_cap_pct_h": stats([v["typography"]["place_label_cap_pct_h"]["median"] for v in videos.values() if v["typography"]["place_label_cap_pct_h"]]),
        "text_lines_per_frame_p90": stats([v["typography"]["text_lines_per_frame"]["p90"] for v in videos.values() if v["typography"]["text_lines_per_frame"]]),
    }
    return {"n_videos": n_vid, "scene_types": out,
            "transitions": {"counts": tc, "per_10s_per_video": stats(per_vid_tr), "dissolve_dur_s": stats(trans_dur)},
            "scene_order_top": sorted(order_pairs.items(), key=lambda x: -x[1])[:12],
            "typography_per_video_medians": typ}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mp4", type=Path, nargs="*", default=[])
    ap.add_argument("--mp4-dir", type=Path, action="append", default=[])
    ap.add_argument("--id-regex", default=r"([A-Za-z0-9_-]{11})")
    ap.add_argument("--group", default="ggt")
    ap.add_argument("--meta-ids", type=Path, default=None, help="JSON list with 'id' keys; only files containing a known id are used")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    files = list(args.mp4)
    for d in args.mp4_dir:
        files += sorted(d.rglob("*.mp4"))
    known_ids = [x["id"] for x in json.loads(args.meta_ids.read_text())] if args.meta_ids else None
    videos, seen = {}, set()
    t_start = time.time()
    for f in files:
        if "_h264" in f.name:
            continue
        if known_ids is not None:
            vid = next((k for k in known_ids if k in f.name), None)
            if vid is None:
                continue
        else:
            m = re.search(args.id_regex, f.stem.replace(".trunc", ""))
            vid = m.group(1) if m else f.stem
        if vid in seen:
            continue
        seen.add(vid)
        full = ".trunc" not in f.name
        try:
            r = analyze_video(f, full)
        except Exception as e:  # keep going on one bad file
            print(f"[skip] {f.name}: {e}", flush=True)
            continue
        if r:
            r["file"] = f.name
            videos[vid] = r
            types = [s["scene_type"] for s in r["segments"]]
            print(f"[seg] {vid} {r['analyzed_dur_s']}s full={full} segs={len(types)} trans={len(r['transitions'])}", flush=True)
    agg = aggregate(videos)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"schema": "flipcut.scene_segmentation/1.0", "group": args.group,
                                    "elapsed_s": round(time.time() - t_start, 1), "aggregate": agg,
                                    "videos": videos}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Wrote {args.out} ({len(videos)} videos)")


if __name__ == "__main__":
    main()
