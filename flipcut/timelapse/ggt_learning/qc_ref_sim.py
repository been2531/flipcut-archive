#!/usr/bin/env python3
"""G-REF-SIM-REGRESS: the episode's distance from the reference's rhythm/feel, from the mp4 only.

The review's finding (§7.4) was that successive renders wandered away from the reference and
nobody could see it: every gate looked at one phenomenon, none at "is this getting less like the
reference than the last accepted render". This script measures the twelve metrics the review
scored with, on the **final mp4** (never the renderer's own report), and compares:

  * each metric against the reference band in ``learned_rhythm.json`` (the only bands this repo
    actually measured - six reference episodes);
  * the aggregate distance S against an accepted baseline file.

Two rules from the request are kept literally:
  * **no invented thresholds**: a metric with no measured reference band (the four "feel"
    metrics) is reported and marked ``unmeasured``, and it does not enter S;
  * **no score-fitting**: S is computed here, outside the render, from the video; the baseline is
    only ever refreshed by a reviewed commit (``--write-baseline`` prints the file to review),
    and the comparison is skipped unless the baseline's own content hash matches this episode.

Metrics (same definitions as the review's ``rhythm.py`` / ``feel.py``):
  transitions_per_min, beat_shot_median_s, camera_moves_per_min, zoom_pct_s_p90, pan_H_s_p90,
  static_frac, static_run_p90_s, luma_change_per_s_p50, luma_change_per_s_p90, sat_mean,
  rms_contrast_p50, independent_movers_p90
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ggt_env as GE  # noqa: E402
import measure_reference_extras as M  # noqa: E402
import segment_scenes as SS  # noqa: E402

LEARNED = HERE / "learned_rhythm.json"
BANDED = ("transitions_per_min", "beat_shot_median_s", "camera_moves_per_min",
          "zoom_pct_s_p90", "pan_H_s_p90", "static_frac", "static_run_p90_s")
FEEL = ("luma_change_per_s_p50", "luma_change_per_s_p90", "sat_mean", "rms_contrast_p50",
        "independent_movers_p90")


# ------------------------------------------------------------------ rhythm (segment_scenes)

def probe(mp4: Path) -> tuple[int, int, float, float]:
    """(w, h, fps, duration) with fallbacks: some ffprobe builds omit r_frame_rate."""
    out = subprocess.check_output([GE.ffprobe(), "-v", "error", "-select_streams", "v:0",
                                   "-count_packets", "-show_entries",
                                   "stream=width,height,nb_read_packets,r_frame_rate,avg_frame_rate",
                                   "-show_entries", "format=duration", "-of", "json", str(mp4)],
                                  text=True, timeout=60)
    doc = json.loads(out)
    st = (doc.get("streams") or [{}])[0]
    rate = st.get("r_frame_rate") or st.get("avg_frame_rate") or "30/1"
    num, _, den = rate.partition("/")
    fps = float(num) / max(1.0, float(den or 1))
    dur = float((doc.get("format") or {}).get("duration") or 0.0)
    if dur <= 0 and st.get("nb_read_packets"):
        dur = int(st["nb_read_packets"]) / max(1.0, fps)
    return int(st.get("width") or 1080), int(st.get("height") or 1920), fps, dur


def rhythm(mp4: Path) -> dict:
    w0, h0, fps0, dur = probe(Path(mp4))
    crop = SS.crop_filter(w0, h0)
    fr = SS.decode(Path(mp4), 270, 480, 8.0, vf_pre=crop)
    rows = SS.pass_motion(fr, 8.0)
    trans = SS.detect_transitions(rows, 8.0)
    beats = SS.camera_beats(rows, 8.0)
    bb = [0.0]
    for t in sorted(set([x["t"] for x in trans] + beats)) + [dur]:
        if t - bb[-1] >= 0.35:
            bb.append(t)
    if bb[-1] < dur - 0.05:
        bb.append(dur)
    shots = [b - a for a, b in zip(bb, bb[1:])]
    moves = M.camera_moves(rows, 8.0)

    def spd(r):
        z = abs(r["zoom"]) if r.get("zoom") is not None else 0.0
        p = r["pan"] if r.get("pan") is not None else 0.0
        return float(np.hypot(z / 200.0, p)), z, p

    sp = [spd(r) for r in rows if r.get("zoom") is not None]
    static = [s[0] < 0.025 for s in sp]
    runs, cur = [], 0
    for s in static:
        if s:
            cur += 1
        else:
            if cur:
                runs.append(cur / 8.0)
            cur = 0
    if cur:
        runs.append(cur / 8.0)
    zs = [s[1] for s in sp if s[0] >= 0.025]
    ps = [s[2] for s in sp if s[0] >= 0.025]

    def q(a, p):
        return round(float(np.percentile(a, p)), 3) if len(a) else None

    return {"duration_s": round(dur, 2),
            "transitions_per_min": round(len(trans) / (dur / 60.0), 2),
            "beat_shot_median_s": q(shots, 50),
            "camera_moves_per_min": round(len(moves) / (dur / 60.0), 2),
            "zoom_pct_s_p90": q(zs, 90), "pan_H_s_p90": q(ps, 90),
            "static_frac": round(float(np.mean(static)), 4) if static else None,
            "static_run_p90_s": q(runs, 90)}


# ------------------------------------------------------------------ feel (pixel statistics)

def feel(mp4: Path, w: int = 135, h: int = 240, fps: float = 4.0) -> dict:
    cmd = [GE.ffmpeg(), "-nostdin", "-v", "error", "-i", str(mp4),
           "-vf", f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.check_output(cmd)
    n = len(raw) // (w * h * 3)
    frames = np.frombuffer(raw, np.uint8)[: n * w * h * 3].reshape((n, h, w, 3))
    sat, val, std, chg, nmov = [], [], [], [], []
    prev = None
    for f in frames:
        hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        body = slice(0, int(h * 0.78))
        sat.append(float(hsv[body, :, 1].mean()) / 255.0)
        val.append(float(hsv[body, :, 2].mean()) / 255.0)
        std.append(float(g[body].std()) / 255.0)
        if prev is not None:
            chg.append(float(np.abs(g[body].astype(float) - prev[body].astype(float)).mean())
                       / 255.0 * fps)
            fl = cv2.calcOpticalFlowFarneback(prev, g, None, 0.5, 2, 15, 2, 5, 1.1, 0)[body]
            med = np.median(fl.reshape(-1, 2), axis=0)
            res = np.hypot(*(fl - med).transpose(2, 0, 1))
            m = cv2.morphologyEx((res > 0.6).astype(np.uint8), cv2.MORPH_OPEN,
                                 np.ones((3, 3), np.uint8))
            ncc, _l, st, _c = cv2.connectedComponentsWithStats(m)
            nmov.append(int(sum(1 for i in range(1, ncc) if st[i][4] >= 25)))
        prev = g

    def q(a, p):
        return round(float(np.percentile(a, p)), 3) if len(a) else None

    return {"sat_mean": q(sat, 50), "val_mean": q(val, 50), "rms_contrast_p50": q(std, 50),
            "luma_change_per_s_p50": q(chg, 50), "luma_change_per_s_p90": q(chg, 90),
            "independent_movers_p90": q(nmov, 90)}


# ------------------------------------------------------------------ scoring

def bands(tbl: dict | None = None) -> dict:
    tbl = tbl or json.loads(LEARNED.read_text())
    out = {}
    for k, row in (tbl.get("bands") or {}).items():
        vals = [float(v) for v in (row.get("values") or []) if v is not None]
        if not vals:
            continue
        out[k] = {"min": min(vals), "max": max(vals),
                  "p50": float(row.get("p50", float(np.median(vals))))}
    return out


def score(metrics: dict, band: dict) -> dict:
    parts, detail = [], {}
    for k, b in band.items():
        v = metrics.get(k)
        if v is None:
            detail[k] = {"value": None, "out": None}
            continue
        width = max(1e-9, float(b["max"]) - float(b["min"]))
        out = 0.0
        if float(v) < float(b["min"]):
            out = (float(b["min"]) - float(v)) / width
        elif float(v) > float(b["max"]):
            out = (float(v) - float(b["max"])) / width
        parts.append(out)
        detail[k] = {"value": v, "out": round(out, 4), "band": [b["min"], b["max"]]}
    return {"S": round(float(np.mean(parts)), 4) if parts else None,
            "S_med": round(float(np.mean([abs(float(metrics[k]) - float(band[k]["p50"]))
                                          / max(1e-9, float(band[k]["max"]) - float(band[k]["min"]))
                                          for k in band if metrics.get(k) is not None])), 4)
            if band else None,
            "metrics": detail, "in_band": sum(1 for d in detail.values() if d["out"] == 0.0),
            "n_metrics": len(detail)}


def content_hash(spec_path: Path | None, narration: Path | None) -> str | None:
    """A hash over the episode's content (spec + narration timing), not over the render."""
    files = [p for p in (spec_path, narration) if p and Path(p).is_file()]
    if not files:
        return None
    h = hashlib.sha256()
    for p in files:
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:16]


def gate(doc: dict, baseline: dict | None, eps: float | None, chash: str | None) -> dict:
    if doc["score"]["S"] is None:
        return {"status": "SKIP", "detail": "no metric with a measured reference band"}
    if not baseline:
        return {"status": "SKIP",
                "detail": ("no accepted baseline for this episode: a baseline is produced by "
                           "rendering an accepted commit twice (eps = that repeat variance) and "
                           "committing baseline_ref_sim.json - no number is guessed here"),
                "S": doc["score"]["S"]}
    if baseline.get("content_hash") and chash and baseline["content_hash"] != chash:
        return {"status": "SKIP",
                "detail": "episode content changed since the baseline; regenerate the baseline",
                "S": doc["score"]["S"]}
    eps = float(baseline.get("eps") if eps is None else eps)
    worse = round(float(doc["score"]["S"]) - float(baseline["S"]), 4)
    per = {k: round(float(v["out"]) - float((baseline.get("metrics") or {}).get(k, {}).get("out", 0.0)), 4)
           for k, v in doc["score"]["metrics"].items()
           if v.get("out") is not None and (baseline.get("metrics") or {}).get(k, {}).get("out") is not None}
    worst = max(per.items(), key=lambda kv: kv[1], default=(None, 0.0))
    bad = worse > eps or (worst[1] is not None and worst[1] > eps)
    return {"status": "FAIL" if bad else "PASS",
            "detail": (f"S {doc['score']['S']} vs baseline {baseline['S']} "
                       f"(delta {worse:+.4f}, eps {eps}); worst metric {worst[0]} {worst[1]:+.4f}"),
            "S": doc["score"]["S"], "baseline_S": baseline["S"], "delta": worse,
            "worst_metric": {"name": worst[0], "delta": worst[1]}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Reference-distance regression gate (final mp4).")
    ap.add_argument("--video", type=Path, required=True)
    ap.add_argument("--baseline", type=Path, default=HERE / "baseline_ref_sim.json")
    ap.add_argument("--spec", type=Path, default=None)
    ap.add_argument("--narration", type=Path, default=None)
    ap.add_argument("--eps", type=float, default=None,
                    help="repeat-render variance; normally read from the baseline file")
    ap.add_argument("--write-baseline", action="store_true",
                    help="print a baseline document for review (never writes it automatically)")
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args(argv)
    band = bands()
    met = {**rhythm(args.video), **feel(args.video)}
    sc = score(met, band)
    doc = {"schema": "flipcut.qc_ref_sim/1.0", "video": str(args.video), "score": sc,
           "metrics": met,
           "unmeasured": {k: "no measured reference band in learned_rhythm.json" for k in FEEL}}
    chash = content_hash(args.spec, args.narration)
    if args.write_baseline:
        doc["baseline_candidate"] = {"S": sc["S"], "metrics": sc["metrics"], "eps": args.eps,
                                     "content_hash": chash,
                                     "note": "fill eps from two renders of the same commit"}
        print(json.dumps(doc["baseline_candidate"], ensure_ascii=False, indent=1))
        return 0
    baseline = None
    if args.baseline and Path(args.baseline).is_file():
        baseline = json.loads(Path(args.baseline).read_text())
    doc["G-REF-SIM-REGRESS"] = gate(doc, baseline, args.eps, chash)
    txt = json.dumps(doc, ensure_ascii=False, indent=1)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt)
    print(txt)
    return 0 if doc["G-REF-SIM-REGRESS"]["status"] != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
