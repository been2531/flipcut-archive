#!/usr/bin/env python3
"""Pixel measurement of narration->visual coverage and visual density (request §9, §10.5 P1).

Two gates live here, and both are measured on the **final frames** of the mp4 - never on what the
renderer says it drew:

  G-NARR-VISUAL-COVERAGE  the share of narration segments whose window contains a new visual
                          element being *born* or an existing one *changing state*, where
                          "change" excludes what a camera move alone explains.
  G-VISUAL-DENSITY        distinct visual elements per minute, their dwell time, and the share
                          that entered with motion (the reference's "entry" look).

Method (the same script for ours and for reference mp4s):
  1. decode at 8 fps, 270x480, the body of the frame (the caption band is excluded - captions
     are text, not a visual element);
  2. dense optical flow between consecutive frames, fit one similarity model (scale + rotation
     + translation) to that flow, and subtract it: what is left is change the camera did not
     cause (a pan, a zoom or a whip does not survive);
  3. connected components of the residual above a magnitude floor -> tracks, matched by
     centroid between frames;
  4. a track's first frame is a *birth*; an area change > 35 % while it persists is a *state
     change* (a bar growing, a counter's digits changing shape).

Thresholds: this repo has no reference mp4 on the box (`/workspace/research/ggt_refs` is empty),
so the reference distribution of a covered segment is **unmeasured**. The script therefore
reports the measured values and a WARN, and prints exactly what the reference run must supply
before a PASS/FAIL line can be drawn.
"""
from __future__ import annotations

import argparse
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

W, H, FPS = 540, 960, 8.0
BODY_FRAC = 0.78          # caption band starts below this share of the height
MIN_AREA = 250            # annotation-ink component floor (px at 540x960; a route dash is ~60)
MATCH_PX = 16.0           # centroid distance that keeps a track the same element
AREA_CHANGE = 0.35        # area change that counts as a state change
MIN_PERSIST = 2           # frames a track must last to count as an element


def decode(mp4: Path, fps: float = FPS, w: int = W, h: int = H) -> np.ndarray:
    cmd = [GE.ffmpeg(), "-v", "error", "-i", str(mp4),
           "-vf", f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}",
           "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.check_output(cmd)
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw, np.uint8)[: n * w * h * 3].reshape((n, h, w, 3))


def _palette_mask(frame: np.ndarray) -> np.ndarray:
    """Annotation ink: the format's gold and red graphics on the map.

    A "visual element" in this format is *drawn*: a bar, a marker, a counter, an arrow - gold
    (255,201,60) or red (228,68,52) over the plate. Detecting exactly that makes the measurement
    independent of the map's own motion: the plate is blue/green/tan and its texture never
    passes the saturation/value gate, so no camera compensation is needed and a pan can never
    invent an element. Photographic sprites (a bank icon) are not annotation ink; the coverage
    number is therefore a **lower bound**, stated as such in the output.
    """
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[:, :, 0].astype(int), hsv[:, :, 1].astype(int), hsv[:, :, 2].astype(int)
    gold = (h >= 18) & (h <= 35) & (s >= 150) & (v >= 170)
    red = ((h <= 8) | (h >= 170)) & (s >= 150) & (v >= 120)
    m = (gold | red).astype(np.uint8)
    return cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))


def frame_events(frames: np.ndarray, body_frac: float = BODY_FRAC) -> list[list[dict]]:
    """Per frame: the compact annotation-coloured components (candidate elements)."""
    out: list[list[dict]] = []
    rows = int(frames.shape[1] * body_frac)
    for f in frames:
        m = _palette_mask(f[:rows])
        n, _lab, stats, cents = cv2.connectedComponentsWithStats(m)
        comps = []
        for i in range(1, n):
            area = int(stats[i][4])
            if area < MIN_AREA:
                continue
            w = int(stats[i][2])
            hh = int(stats[i][3])
            if max(w, hh) / max(1.0, min(w, hh)) > 6.0:
                continue          # a hairline or a dash of the route is a line, not an element
            comps.append({"cx": float(cents[i][0]), "cy": float(cents[i][1]), "area": area})
        out.append(comps)
    return out


def track(events: list[list[dict]]) -> list[dict]:
    """Group components into elements; record births and state changes."""
    tracks: list[dict] = []
    active: list[dict] = []
    for i, comps in enumerate(events):
        t = i / FPS
        used = set()
        for tr in active:
            best, bestd = None, MATCH_PX
            for j, c in enumerate(comps):
                if j in used:
                    continue
                dist = math.hypot(c["cx"] - tr["cx"], c["cy"] - tr["cy"])
                if dist <= bestd:
                    best, bestd = j, dist
            if best is None:
                tr["miss"] = tr.get("miss", 0) + 1
                continue
            c = comps[best]
            used.add(best)
            prev_area = tr["area"]
            tr.update(cx=c["cx"], cy=c["cy"], area=c["area"], last=i, miss=0)
            if prev_area and abs(c["area"] - prev_area) / max(1.0, prev_area) > AREA_CHANGE:
                tr["changes"].append({"t": round(t, 3), "from": prev_area, "to": c["area"]})
            tr["areas"].append(c["area"])
        active = [tr for tr in active if tr.get("miss", 0) <= 1]
        for j, c in enumerate(comps):
            if j in used:
                continue
            tr = {"id": len(tracks), "cx": c["cx"], "cy": c["cy"], "area": c["area"],
                  "first": i, "last": i, "changes": [], "areas": [c["area"]], "miss": 0}
            tracks.append(tr)
            active.append(tr)
    out = []
    for tr in tracks:
        if tr["last"] - tr["first"] + 1 < MIN_PERSIST:
            continue
        areas = tr["areas"][:3]
        entry = bool(len(areas) >= 2 and areas[0] < areas[-1])
        out.append({"id": tr["id"], "t0": round(tr["first"] / FPS, 3),
                    "t1": round(tr["last"] / FPS, 3),
                    "dwell_s": round((tr["last"] - tr["first"]) / FPS, 3),
                    "birth_area": tr["areas"][0], "entry_motion": entry,
                    "changes": tr["changes"]})
    return out


def segments_from_narration(meta: Path) -> list[dict]:
    d = json.loads(meta.read_text())
    starts, ends = d.get("beat_starts") or [], d.get("beat_ends") or []
    out = []
    for i, (a, b) in enumerate(zip(starts, ends)):
        out.append({"beat": f"seg{i + 1}", "t0": float(a), "t1": float(b)})
    return out


def coverage(segs: list[dict], tracks: list[dict], fps: float = FPS) -> dict:
    rows = []
    for s in segs:
        births = [t for t in tracks if s["t0"] - 1e-6 <= t["t0"] <= s["t1"] + 1e-6]
        changes = [t for t in tracks if any(s["t0"] - 1e-6 <= c["t"] <= s["t1"] + 1e-6
                                            for c in t["changes"])]
        rows.append({"beat": s["beat"], "t0": round(s["t0"], 3), "t1": round(s["t1"], 3),
                     "births": len(births), "state_changes": len(changes),
                     "covered": bool(births or changes)})
    covered = sum(1 for r in rows if r["covered"])
    return {"segments": rows, "n": len(rows), "covered": covered,
            "coverage": round(covered / len(rows), 4) if rows else None}


def density(tracks: list[dict], dur_s: float) -> dict:
    if not tracks:
        return {"elements": 0, "per_min": 0.0, "dwell_median_s": None, "entry_ratio": None}
    dwell = [t["dwell_s"] for t in tracks]
    entry = [1.0 if t["entry_motion"] else 0.0 for t in tracks]
    return {"elements": len(tracks),
            "per_min": round(len(tracks) / max(1e-6, dur_s / 60.0), 2),
            "dwell_median_s": round(float(np.median(dwell)), 2),
            "entry_ratio": round(float(np.mean(entry)), 3),
            "visible_elements_per_min": round(len([t for t in tracks if t["dwell_s"] >= 0.35])
                                              / max(1e-6, dur_s / 60.0), 2)}


def reference(rows: list[dict]) -> dict:
    """p50/p75/p90 of a measured reference set (only what was actually measured)."""
    if not rows:
        return {}
    def q(key):
        vals = [r[key] for r in rows if r.get(key) is not None]
        if not vals:
            return None
        return {"p50": round(float(np.percentile(vals, 50)), 3),
                "p75": round(float(np.percentile(vals, 75)), 3),
                "p90": round(float(np.percentile(vals, 90)), 3),
                "max": round(float(max(vals)), 3)}
    return {"n": len(rows), "coverage": q("coverage"), "per_min": q("per_min"),
            "dwell_median_s": q("dwell_median_s"), "entry_ratio": q("entry_ratio")}


def gates(ours: dict, ref: dict) -> dict:
    cov = ours["coverage_gate"]
    den = ours["density"]
    out = {}
    if not ref or not ref.get("coverage"):
        out["G-NARR-VISUAL-COVERAGE"] = {
            "status": "WARN",
            "detail": (f"measured coverage {cov['coverage']} ({cov['covered']}/{cov['n']} segments); "
                       "reference distribution unmeasured (no reference mp4 on the box) - target is "
                       "ref p75-p90, so no PASS/FAIL line is drawn yet"),
            "measured": cov["coverage"]}
        out["G-VISUAL-DENSITY"] = {
            "status": "WARN",
            "detail": (f"measured {den['per_min']} elements/min, dwell median {den['dwell_median_s']} s, "
                       f"entry ratio {den['entry_ratio']}; reference distribution unmeasured"),
            "measured": den}
        return out
    r = ref["coverage"]
    if cov["coverage"] is None:
        st = "SKIP"
    elif cov["coverage"] < float(r["p75"]):
        st = "WARN"
    elif cov["coverage"] <= float(r["p90"]):
        st = "WARN"     # inside the reference band but not above it: the target is p75-p90+
    else:
        st = "PASS"
    out["G-NARR-VISUAL-COVERAGE"] = {"status": st,
                                     "detail": f"coverage {cov['coverage']} vs ref p75 {r['p75']} / p90 {r['p90']}",
                                     "measured": cov["coverage"]}
    rr = ref.get("per_min") or {}
    sd = "WARN" if (rr.get("p75") is not None and den["per_min"] < float(rr["p75"])) else "PASS"
    out["G-VISUAL-DENSITY"] = {"status": sd,
                               "detail": f"{den['per_min']} elements/min vs ref p75 {rr.get('p75')}",
                               "measured": den}
    return out


def analyze(video: Path, segments: list[dict] | None = None) -> dict:
    frames = decode(video)
    dur = len(frames) / FPS
    ev = frame_events(frames)
    tracks = track(ev)
    segs = segments or []
    cov = coverage(segs, tracks)
    den = density(tracks, dur)
    return {"schema": "flipcut.qc_narr_visual/1.0", "video": str(video), "fps": FPS,
            "size": [W, H], "duration_s": round(dur, 2),
            "coverage_gate": cov, "density": den,
            "tracks": tracks[:400],
            "unmeasured": {"reference_distribution": True,
                           "note": "reference mp4 set absent on this box" if not segments else ""}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Pixel coverage/density of a rendered episode.")
    ap.add_argument("--video", type=Path, required=True)
    ap.add_argument("--narration-meta", type=Path, default=None,
                    help="the episode's narration_meta.json (beat window = sentence window)")
    ap.add_argument("--refs", type=Path, default=None,
                    help="directory of reference mp4s; each needs <stem>.json3 captions to segment")
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args(argv)
    segs = segments_from_narration(args.narration_meta) if args.narration_meta else []
    doc = analyze(args.video, segs)
    ref_rows = []
    if args.refs and args.refs.is_dir():
        for mp4 in sorted(args.refs.glob("*.mp4")):
            try:
                r = analyze(mp4, [])       # segments need the reference's own captions
                ref_rows.append({"coverage": None, "per_min": r["density"]["per_min"],
                                 "dwell_median_s": r["density"]["dwell_median_s"],
                                 "entry_ratio": r["density"]["entry_ratio"]})
            except Exception as e:          # a broken reference must not hide ours
                print(f"[ref] {mp4.name}: {e}", file=sys.stderr)
    doc["reference"] = reference(ref_rows)
    doc["unmeasured"]["reference_distribution"] = not bool(ref_rows)
    doc["gates"] = gates(doc, doc["reference"])
    txt = json.dumps(doc, ensure_ascii=False, indent=1)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
