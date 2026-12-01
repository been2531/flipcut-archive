#!/usr/bin/env python3
"""PR #25 review §3.2 — is the hormuz edge_smear a plate overrun or a fade artefact?

Run on a rendered tail (``--from-s 55.5 --to-s 60.98 --no-qc``): prints, per sampled
frame, the camera view box, the distance from the view edge to the covering plate edge in
plate pixels, and the edge-streak measure of the current detector. Then it multiplies one
mid-episode frame by a fade ramp and measures the same edges: the streak count walks up as
the light goes out, with no geometry change at all.

    python3 edge_smear_diagnose.py <tail.mp4> <plates_dir> <episode.yaml> [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
GGT = HERE.parents[2] / "timelapse" / "ggt_learning"
sys.path.insert(0, str(GGT))

import ggt_env as GE  # noqa: E402
from qc_motion_strip import ANALYZE_H, ANALYZE_W, SCALE_TO_1080, measure_edge_smear  # noqa: E402


def old_measure(bgr: np.ndarray) -> dict:
    """The pre-fix detector (no content guard), kept here to show the defect."""
    if bgr.shape[1] != ANALYZE_W or bgr.shape[0] != ANALYZE_H:
        bgr = cv2.resize(bgr, (ANALYZE_W, ANALYZE_H), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    edges, mx = {}, 0.0
    for name, strip, ax in (("left", gray[:, :60], 1), ("right", gray[:, -60:][:, ::-1], 1),
                            ("top", gray[:60, :], 0), ("bottom", gray[-60:, :][::-1, :], 0)):
        diffs = np.mean(np.abs(np.diff(strip, axis=ax)), axis=1 - ax)
        perp = np.std(strip, axis=1 - ax)
        run = 0
        for d, p in zip(diffs, perp):
            if d < 0.16 and p > 3.0:
                run += 1
            else:
                break
        edges[name] = round(float(run * SCALE_TO_1080), 1)
        mx = max(mx, edges[name])
    return {"max_smear_1080_px": mx, "edges_1080_px": edges}


def frames(path: Path, fps: float = 2.5):
    pr = subprocess.Popen([GE.ffmpeg(), "-nostdin", "-v", "error", "-i", str(path),
                           "-vf", f"fps={fps}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    n = 1080 * 1920 * 3
    i = 0
    while True:
        b = pr.stdout.read(n)
        if len(b) < n:
            break
        yield i / fps, cv2.cvtColor(np.frombuffer(b, np.uint8).reshape(1920, 1080, 3), cv2.COLOR_RGB2BGR)
        i += 1


def plate_margin_px(renderer, t: float) -> dict:
    """Distance from the camera view box to the covering plate's box, in plate pixels."""
    lon, lat, span, _ = renderer.plan.evaluate(t)
    hh = span * 1920.0 / 1080.0
    view = (lon - span / 2, lat - hh / 2, lon + span / 2, lat + hh / 2)
    # The camera samples the finest plate that covers the view (PlateStack), so the margin
    # that matters is the one on that plate, not on the world fallback.
    best = None
    for p in renderer.stack.plates:
        bb = p.get("bbox")
        if not bb:
            continue
        cover = bb[0] <= view[0] and bb[1] <= view[1] and bb[2] >= view[2] and bb[3] >= view[3]
        if cover and (best is None or float(p.get("wp") or 0) > float(best[2] or 0)):
            best = (p["name"], bb, p.get("wp"))
    if not best:
        return {"view": [round(v, 2) for v in view], "covering_plate": None}
    name, bb, wp = best
    px_per_deg = float(wp) / 360.0 if wp else 0.0
    return {"view": [round(v, 2) for v in view], "covering_plate": name,
            "margin_px": {"left": round((view[0] - bb[0]) * px_per_deg, 1),
                          "right": round((bb[2] - view[2]) * px_per_deg, 1),
                          "bottom": round((view[1] - bb[1]) * px_per_deg, 1),
                          "top": round((bb[3] - view[3]) * px_per_deg, 1)}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("tail_mp4", type=Path)
    ap.add_argument("plates_dir", type=Path)
    ap.add_argument("spec", type=Path)
    ap.add_argument("--json", type=Path, default=None)
    args = ap.parse_args(argv)

    import episode_render as ER
    import camera_planner as CP
    import modules as MOD
    import style_system as SS

    spec = ER.load_spec(args.spec)
    work = args.plates_dir.parent / "work" / args.spec.stem
    timing = ER.load_timing(spec, work)
    presets = json.loads((GGT / "geoglobetales_presets.json").read_text())
    scene = ER.staging_spec(spec, timing)
    tokens = SS.load()
    plan = CP.build_event_camera_plan(scene, presets)
    iz = MOD.IdentZoom(tokens)
    iz.opportunities(scene)
    plan = iz.overlay(plan, scene)
    stage = ER.Stage(spec, scene, tokens, ER.SEL.load(), args.spec)
    r = ER.EpisodeRenderer(spec, scene, timing, plan, args.plates_dir, work, stage, iz)

    out = {"tail": str(args.tail_mp4), "spec": args.spec.stem, "frames": [], "fade_sweep": []}
    seq = list(frames(args.tail_mp4))
    for t_local, bgr in seq:
        t = t_local + float(seq[0][0]) if seq else t_local
        out["frames"].append({"t": round(t, 2), "frame_mean_luma": round(float(bgr.mean()), 1),
                              "old": old_measure(bgr), "new": measure_edge_smear(bgr),
                              **plate_margin_px(r, t)})
    if seq:
        mid = seq[len(seq) // 2][1]
        for k in (1.0, 0.5, 0.25, 0.17, 0.12, 0.08):
            f = np.clip(mid.astype(np.float32) * k, 0, 255).astype(np.uint8)
            out["fade_sweep"].append({"mul": k, "frame_mean_luma": round(float(f.mean()), 1),
                                      "old": old_measure(f), "new": measure_edge_smear(f)})
    text = json.dumps(out, indent=1)
    if args.json:
        args.json.write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
