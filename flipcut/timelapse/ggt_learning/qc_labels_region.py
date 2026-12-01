#!/usr/bin/env python3
"""Label / territory gates for one episode render (request §6).

Every gate is a pure function of the renderer's own sidecars, so it measures what was
actually drawn (not a re-detection from pixels) and always has a real denominator: a gate
that looked at nothing FAILS instead of passing empty (the old label/occlusion scripts ran
on `tracks {}` / `n_frames: 0` and reported PASS).

Gates
  G-LBL-DWELL   every visible run of a label >= typography.min_dwell_s (1.0 s, presets)
  G-LBL-FLICKER the same text never returns inside typography.flicker_gap_s (0.6 s)
  G-LBL-CLIP    >=95% of visible frames have the whole bbox inside the frame (no edge cut)
  G-LBL-OCC     <=1% of visible frames overlap an asset/route line >=8%; no caption-band frame
  G-LBL-SPEED   >=85% of visible frames move the label no faster than the pan p90 (406 px/s)
  G-LBL-ANCHOR  collision offset drift <= 40 px per track, <= 4 px per frame
  G-LBL-COUNT   at most presets max_labels_on_screen (4) labels at once
  G-REGION      every spec `wash` beat shows the wash within 0.8 s, holds >=1.0 s, has a glow frame
  G-IDENT-HOLD  every ident zoom hold sits inside ident_hold_s_bounds (0.8-1.2 s)
  G-STAGING     every asset a beat draws is staged (ident zoom / motion trace coverage)
  G-QC-LIVE     the gates evaluated something: tracks, frames, camera events, label count

Usage (the runner calls `evaluate`; the CLI re-reads one stem's sidecars):
  python3 qc_labels_region.py --stem out/red_sea
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict

# G-LBL-OCC: a visible typography frame (alpha>=0.5) is a violation when
# its recorded occupancy is at or above this fraction. The frame-fraction cap
# is OCC_FRAME_FRAC_LIMIT. Do not loosen either value.
OCC_OVERLAP_LIMIT = 0.08
OCC_FRAME_FRAC_LIMIT = 0.01
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import style_system as SS  # noqa: E402

FRAME_S = 1.0 / 30.0
EDGE_TOL_S = 1.5 * FRAME_S          # one rounding frame at a run edge


def _by_id(rows: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        out[str(r.get("id"))].append(r)
    return out


def _runs(rows: list[dict], visible, dt: float = FRAME_S) -> list[list[dict]]:
    runs: list[list[dict]] = []
    cur: list[dict] = []
    for r in sorted(rows, key=lambda x: float(x["t"])):
        if cur and float(r["t"]) - float(cur[-1]["t"]) > 2 * dt:
            # A gap in the samples is a gap on screen (the label was not drawn).
            runs.append(cur)
            cur = []
        if visible(r):
            cur.append(r)
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return runs


def _span(run: list[dict], dt: float = FRAME_S) -> float:
    if not run:
        return 0.0
    if len(run) == 1:
        return dt
    return float(run[-1]["t"]) - float(run[0]["t"]) + dt


def _sample_dt(rows: list[dict]) -> float:
    """Sample interval of the traces (30 fps render, or a lower-rate audit pass)."""
    ts = sorted({round(float(r["t"]), 4) for r in rows if "t" in r})
    diffs = [b - a for a, b in zip(ts, ts[1:]) if b - a > 1e-6]
    if not diffs:
        return FRAME_S
    diffs.sort()
    return float(diffs[len(diffs) // 2])


def _visible(r: dict) -> bool:
    return float(r.get("alpha", 0.0)) >= 0.9 and float(r.get("in_frac", 1.0)) >= 0.95


def evaluate(traces: list[dict], tokens: dict, region_frames: list[dict] | None = None,
             wash_beats: dict[str, float] | None = None,
             spec_beat_times: dict[str, tuple[float, float]] | None = None,
             ident_ops: list[dict] | None = None, staged_ids: set[str] | None = None,
             required_asset_ids: set[str] | None = None, camera_events: int = 0,
             max_labels_on_screen: int = 0) -> dict:
    """Run every gate. Returns {pass, gates, violations, samples}."""
    typ = tokens["typography"]
    min_dwell = float(typ["min_dwell_s"])
    flicker = float(typ["flicker_gap_s"])
    drift_max = float(typ["anchor_drift_max_px"])
    number_drift = float(typ.get("number_drift_max_px") or drift_max)
    step_max = float(typ["drift_px_per_frame"])
    speed_max = float(typ["max_speed_px_s"])
    max_labels = int(typ.get("max_labels") or 4)
    region = tokens["region"]
    region_appear = float(region["appear_s"]) + 0.25    # 0.55 s ease + one settle margin
    region_min = float(typ["min_dwell_s"])
    region_frames = region_frames or []
    wash_beats = wash_beats or {}
    spec_beat_times = spec_beat_times or {}
    ident_ops = ident_ops or []
    staged_ids = set(staged_ids or set())
    required_asset_ids = set(required_asset_ids or set())
    hold_lo, hold_hi = (tokens["motion"].get("ident_hold_s_bounds") or [0.8, 1.2])

    gates: dict[str, dict] = {}

    def gate(name: str, ok: bool, **detail) -> None:
        gates[name] = {"pass": bool(ok), **detail}

    rows = [r for r in traces if "t" in r and "lx" in r]
    dt = _sample_dt(rows)
    sample_dt = dt  # the trace cadence; later loops reuse the name ``dt`` for a pair's gap
    by_id = _by_id(rows)
    n_tracks = len(by_id)
    n_frames = len({round(float(r["t"]), 4) for r in rows})

    # ---- G-LBL-DWELL / G-LBL-FLICKER
    short, runs_n = [], 0
    flickers = []
    for rid, rs in by_id.items():
        runs = _runs(rs, _visible, dt)
        runs_n += len(runs)
        for run in runs:
            d = _span(run, dt)
            if d < min_dwell - EDGE_TOL_S:
                short.append({"id": rid, "text": run[0].get("text"), "t0": round(float(run[0]["t"]), 2),
                              "dur": round(d, 2)})
        for a, b in zip(runs, runs[1:]):
            gap = float(b[0]["t"]) - (float(a[-1]["t"]) + dt)
            if gap <= flicker:
                flickers.append({"id": rid, "text": b[0].get("text"),
                                 "gap": round(gap, 3), "t": round(float(b[0]["t"]), 2)})
    gate("G-LBL-DWELL", runs_n > 0 and not short, n_runs=runs_n, min_s=min_dwell, violations=short[:12])
    gate("G-LBL-FLICKER", runs_n > 0 and not flickers, gap_s=flicker, violations=flickers[:12])

    # ---- G-LBL-CLIP
    vis = [r for r in rows if float(r.get("alpha", 0)) >= 0.5]
    clipped = [r for r in vis if float(r.get("in_frac", 1.0)) < 0.999]
    clip_frac = (len(clipped) / len(vis)) if vis else 1.0
    gate("G-LBL-CLIP", bool(vis) and clip_frac <= 0.05, n_frames=len(vis),
         clip_frac=round(clip_frac, 4),
         worst=[{"id": r.get("id"), "t": r.get("t"), "in_frac": r.get("in_frac")} for r in clipped[:8]])

    # ---- G-LBL-OCC (asset / route-line overlap + caption band)
    occ_rows = [r for r in vis if float(r.get("occ", 0.0)) >= OCC_OVERLAP_LIMIT]
    band_rows = [r for r in vis if float(r.get("cap_frac", 0.0)) >= 0.3]
    occ_frac = (len(occ_rows) / len(vis)) if vis else 1.0
    gate("G-LBL-OCC", bool(vis) and occ_frac <= OCC_FRAME_FRAC_LIMIT and not band_rows, n_frames=len(vis),
         occ_frac=round(occ_frac, 4), band_frames=len(band_rows),
         worst=[{"id": r.get("id"), "t": r.get("t"), "occ": r.get("occ")} for r in occ_rows[:8]])

    # ---- G-LBL-SPEED
    speeds: list[float] = []
    per_id: dict[str, list[float]] = defaultdict(list)
    for rid, rs in by_id.items():
        for run in _runs(rs, lambda r: float(r.get("alpha", 0)) >= 0.5 and float(r.get("in_frac", 1.0)) >= 0.95, dt):
            for a, b in zip(run, run[1:]):
                dt = float(b["t"]) - float(a["t"])
                if dt <= 0:
                    continue
                d = ((float(b["lx"]) - float(a["lx"])) ** 2 + (float(b["ly"]) - float(a["ly"])) ** 2) ** 0.5
                per_id[rid].append(d / dt)
    for v in per_id.values():
        speeds.extend(v)
    within = sum(1 for v in speeds if v <= speed_max)
    speed_ok = (within / len(speeds)) if speeds else 0.0
    gate("G-LBL-SPEED", bool(speeds) and speed_ok >= 0.85, n_pairs=len(speeds),
         within_frac=round(speed_ok, 4), cap_px_s=speed_max,
         fastest=[{"id": k, "max_px_s": round(max(v), 1)} for k, v in
                  sorted(per_id.items(), key=lambda kv: -max(kv[1] or [0]))[:5]])

    # ---- G-LBL-ANCHOR (collision offset drift from the preferred offset, not the raw
    #      range: a callout's pref_dy is -60..70 by design. The in-frame clamp is reported
    #      separately - an edge label must be nudged, and nudging is not drift.)
    anchor_fail = []
    for rid, rs in by_id.items():
        rs = sorted(rs, key=lambda r: float(r["t"]))
        for run in _runs(rs, _visible, dt):
            # The dodge is what the label does *on top of* the offset its op asked for: the same
            # id can be re-queued by another op with a different dx/dy, and that is not drift.
            dodge = [(float(r.get("ox", 0.0)) - float(r.get("px", 0.0)),
                      float(r.get("oy", 0.0)) - float(r.get("py", 0.0))) for r in run]
            dev = [(dx * dx + dy * dy) ** 0.5 for dx, dy in dodge]
            # A dodge step is only a "slide" while the map is calm: when the camera whips (the
            # anchor itself moves > 8 px/frame) the label is re-seated, and the ease would put it
            # off-frame. The drawn position is clamped, so the viewer sees it pinned, not sliding.
            anchor_steps = [((float(b.get("ax", 0.0)) - float(a.get("ax", 0.0))) ** 2 +
                             (float(b.get("ay", 0.0)) - float(a.get("ay", 0.0))) ** 2) ** 0.5
                            for a, b in zip(run, run[1:])]
            steps = [((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) ** 0.5
                     for a, b, mv, ra, rb in zip(dodge, dodge[1:], anchor_steps, run, run[1:])
                     if mv <= 8.0 and not (ra.get("snap") or rb.get("snap")
                                           or ra.get("seam") or rb.get("seam"))]
            snaps = sum(1 for r in run if r.get("snap"))
            drift = max(dev) if dev else 0.0
            biggest = max(steps) if steps else 0.0
            allowed = number_drift if str(run[0].get("kind")) == "number" else drift_max
            # drift_px_per_frame is a @30 fps token: one trace sample covers dt*30 frames, so a
            # hop that is legal in the video (4 px/frame) reads 24 px at a 0.2 s cadence.
            step_cap = step_max * max(1.0, sample_dt * 30.0)
            # traces store 3 decimals, so a 4 px/frame hop can read 4.0008
            if drift > allowed + 0.5 or biggest > step_cap + 0.05 or snaps > 3:
                anchor_fail.append({"id": rid, "t0": round(float(run[0]["t"]), 2),
                                    "drift_px": round(drift, 1), "step_px": round(biggest, 2)})
    clamp_used = sum(1 for r in rows if abs(float(r.get("cx", 0))) > 1 or abs(float(r.get("cy", 0))) > 1)
    gate("G-LBL-ANCHOR", n_tracks > 0 and not anchor_fail, drift_max_px=drift_max,
         number_drift_max_px=number_drift,
         step_max_px=step_max, clamp_frames=clamp_used, violations=anchor_fail[:12])

    # ---- G-LBL-REST (request §7.2-6)
    # A label that is not covered and whose preferred offset has not changed must not move: the
    # collision offset is held by hysteresis, so its drift there is exactly 0. The old code kept
    # re-running the offset spiral and eased the label toward a zero-overlap candidate every
    # frame, which slid a still anchor's number 19.6 px/s (§7.1-c). Re-seating while covered is
    # allowed and its speed cap is unmeasured (reported, not failed).
    rest_fail, rest_rows = [], 0
    hop_fail = []
    max_hop_s = 2.0 * float(min_dwell)
    hop_start: dict[str, float] = {}
    for rid, rs in by_id.items():
        rs = sorted(rs, key=lambda r: float(r["t"]))
        for run in _runs(rs, _visible, sample_dt):
            for a, b in zip(run, run[1:]):
                converging = (abs(float(b.get("ox", 0.0)) - float(b.get("tx", b.get("ox", 0.0)))) > 1.0
                              or abs(float(b.get("oy", 0.0)) - float(b.get("ty", b.get("oy", 0.0)))) > 1.0)
                if converging:
                    # A dodge may ease into place, but it may not slide: a hop that lasts
                    # longer than two read-times is the drift, not the ease.
                    t0 = hop_start.setdefault(rid, float(b.get("t", 0.0)))
                    if float(b.get("t", 0.0)) - t0 > max_hop_s + EDGE_TOL_S:
                        hop_fail.append({"id": rid, "t": round(float(b.get("t", 0.0)), 2),
                                         "hop_s": round(float(b.get("t", 0.0)) - t0, 2)})
                    continue
                hop_start.pop(rid, None)
                if float(a.get("occ", 0.0)) > 0.02 or float(b.get("occ", 0.0)) > 0.02:
                    continue  # covered: moving out is the point
                if (abs(float(a.get("tx", 0)) - float(b.get("tx", 0))) > 0.5
                        or abs(float(a.get("ty", 0)) - float(b.get("ty", 0))) > 0.5):
                    continue  # a new seat was chosen between these samples
                if a.get("snap") or b.get("snap"):
                    continue
                if (abs(float(a.get("px", 0.0)) - float(b.get("px", 0.0))) > 0.5
                        or abs(float(a.get("py", 0.0)) - float(b.get("py", 0.0))) > 0.5):
                    continue  # the op itself asked for a new offset
                rest_rows += 1
                da = (float(a.get("ox", 0.0)) - float(a.get("px", 0.0)),
                      float(a.get("oy", 0.0)) - float(a.get("py", 0.0)))
                db = (float(b.get("ox", 0.0)) - float(b.get("px", 0.0)),
                      float(b.get("oy", 0.0)) - float(b.get("py", 0.0)))
                moved = ((db[0] - da[0]) ** 2 + (db[1] - da[1]) ** 2) ** 0.5
                if moved > 1.0:
                    rest_fail.append({"id": rid, "t": round(float(b.get("t", 0.0)), 2),
                                      "moved_px": round(moved, 2)})
    gate("G-LBL-REST", n_tracks > 0 and not rest_fail and not hop_fail, intervals=rest_rows,
         max_hop_s=round(max_hop_s, 2), violations=(rest_fail + hop_fail)[:12])

    # ---- G-LBL-COUNT
    per_t: dict[float, int] = defaultdict(int)
    for r in rows:
        if float(r.get("alpha", 0)) >= 0.5:
            per_t[round(float(r["t"]), 3)] += 1
    peak = max(per_t.values()) if per_t else 0
    gate("G-LBL-COUNT", bool(per_t) and peak <= max_labels, peak=peak, max_labels=max_labels,
         camera_max_labels=max_labels_on_screen)

    # ---- G-REGION (only beats inside the audited window: a partial/chunked run did not
    #      render the rest, and that is not a missing wash)
    reg_fail = []
    audited = sorted({round(float(r["t"]), 3) for r in rows})
    for bid, at in wash_beats.items():
        bs, be = spec_beat_times.get(bid, (0.0, 0.0))
        if audited and (be < audited[0] - 0.05 or bs > audited[-1] + 0.05):
            continue
        fr = [f for f in region_frames if f.get("beat") == bid]
        shown = [f for f in fr if float(f.get("tw", 0.0)) > 0.05]
        glow = [f for f in fr if f.get("glow")]
        first_t = float(shown[0]["t"]) - bs if shown else None
        held = 0.0
        if shown:
            run = [f for f in fr if float(f.get("tw", 0.0)) > 0.05]
            held = float(run[-1]["t"]) - float(run[0]["t"]) + dt
        ok = bool(shown) and first_t is not None and first_t <= region_appear + EDGE_TOL_S \
            and held >= region_min - EDGE_TOL_S and bool(glow)
        if not ok:
            reg_fail.append({"beat": bid, "first_s": None if first_t is None else round(first_t, 2),
                             "held_s": round(held, 2), "glow_frames": len(glow)})
    gate("G-REGION", bool(wash_beats) and not reg_fail, n_beats=len(wash_beats),
         appear_cap_s=round(region_appear, 2), min_hold_s=region_min, violations=reg_fail)

    # ---- G-IDENT-HOLD
    holds = []
    for op in ident_ops:
        h = float(op.get("t_hold1", 0)) - float(op.get("t_hold0", 0))
        holds.append({"asset": op.get("asset_id"), "beat": op.get("beat_id"), "hold_s": round(h, 3)})
    bad_holds = [h for h in holds if not (float(hold_lo) - 1e-6 <= h["hold_s"] <= float(hold_hi) + 1e-6)]
    gate("G-IDENT-HOLD", bool(holds) and not bad_holds, n=len(holds),
         bounds_s=[float(hold_lo), float(hold_hi)], violations=bad_holds[:12])

    # ---- G-STAGING
    missing = sorted(required_asset_ids - staged_ids)
    gate("G-STAGING", bool(required_asset_ids) and not missing,
         required=len(required_asset_ids), staged=len(staged_ids & required_asset_ids), missing=missing)

    # ---- G-QC-LIVE
    gate("G-QC-LIVE", n_tracks > 0 and n_frames > 0 and camera_events > 0 and peak > 0,
         n_tracks=n_tracks, n_frames=n_frames, camera_events=camera_events, max_labels=peak)

    violations = [f"{k}: {v}" for k, v in gates.items() if not v["pass"]]
    return {"pass": not violations, "gates": gates, "violations": violations,
            "samples": {"n_tracks": n_tracks, "n_frames": n_frames, "dt_s": round(dt, 4)}}


def _load(stem: Path) -> dict:
    def j(suffix: str, default):
        p = stem.parent / f"{stem.name}.{suffix}"
        return json.loads(p.read_text()) if p.is_file() else default
    return {
        "traces": (j("label_traces.json", {}) or {}).get("traces") or [],
        "region": (j("region_frames.json", {}) or {}).get("frames") or [],
        "ident": j("ident_zoom.json", {}) or {},
        "spec": j("spec_echo.json", {}) or {},
        "episode": j("episode_qc.json", {}) or {},
    }


def _cli() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stem", type=Path, default=None)
    ap.add_argument("--merge", type=Path, nargs="+", default=None,
                    help="evaluate several `episode_render.py --dump` files together")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    if args.merge:
        traces, region, ident, beats = [], [], [], []
        required, staged, cam_events, max_labels = set(), set(), 0, 0
        seen_rows: dict[tuple, dict] = {}
        seen_reg: dict[tuple, dict] = {}
        for p in args.merge:
            d = json.loads(p.read_text())
            # A chunk that starts late supersedes the earlier chunk's rows from that point on:
            # the overlap exists only to carry the renderer's state into the new chunk.
            starts = [float(c.get("from_s") or 0.0) for c in d.get("chunks") or []]
            cut = min(starts) if starts else 0.0
            if cut > 0:
                seen_rows = {k: v for k, v in seen_rows.items() if float(v.get("t", 0.0)) < cut}
                seen_reg = {k: v for k, v in seen_reg.items() if float(v.get("t", 0.0)) < cut}
            seam = cut if cut > 0 else None
            for r in d.get("traces") or []:
                if seam is not None and abs(float(r.get("t", 0.0)) - seam) <= 0.15:
                    r["seam"] = True       # the first frames of a chunk continue a replay
                seen_rows[(r.get("id"), round(float(r.get("t", 0.0)), 3))] = r
            for f in d.get("region") or []:
                seen_reg[(f.get("beat"), round(float(f.get("t", 0.0)), 3))] = f
            traces = list(seen_rows.values())
            region = list(seen_reg.values())
            if (d.get("ident") or {}).get("ops"):
                ident = d["ident"]["ops"]
            for b in d.get("beats") or []:
                if b["id"] not in {x["id"] for x in beats}:
                    beats.append(b)
            required |= set(d.get("required_asset_ids") or [])
            staged |= set(d.get("staged_ids") or [])
            cam_events = max(cam_events, int(d.get("camera_events") or 0))
            max_labels = max(max_labels, int(d.get("max_labels_on_screen") or 0))
        ev = evaluate(traces, SS.load(), region_frames=region,
                      wash_beats={b["id"]: float(b.get("wash_at", 0.0)) for b in beats if b.get("wash")},
                      spec_beat_times={b["id"]: (float(b["t0"]), float(b["t1"])) for b in beats},
                      ident_ops=ident, staged_ids=staged, required_asset_ids=required,
                      camera_events=cam_events, max_labels_on_screen=max_labels)
        ev["merged"] = [str(p) for p in args.merge]
        dest = args.out or (args.merge[0].with_name(args.merge[0].stem + ".label_qc.json"))
        dest.write_text(json.dumps(ev, indent=1))
        print(json.dumps({"pass": ev["pass"], "violations": ev["violations"],
                          "samples": ev["samples"]}, ensure_ascii=False, indent=1))
        return 0 if ev["pass"] else 1
    if args.stem is None:
        ap.error("--stem or --merge is required")
    doc = _load(args.stem)
    beat_times = {b["id"]: (float(b["t0"]), float(b["t1"])) for b in doc["spec"].get("beats") or []}
    wash = {b["id"]: float(b.get("wash_at", 0.0)) for b in doc["spec"].get("beats") or [] if b.get("wash")}
    ev = evaluate(doc["traces"], SS.load(), region_frames=doc["region"], wash_beats=wash,
                  spec_beat_times=beat_times, ident_ops=(doc["ident"] or {}).get("ops") or [],
                  staged_ids=set(doc["spec"].get("staged_ids") or []),
                  required_asset_ids=set(doc["spec"].get("required_asset_ids") or []),
                  camera_events=int(doc["spec"].get("camera_events") or 0),
                  max_labels_on_screen=int((doc["episode"].get("camera") or {}).get("max_labels_on_screen") or 0))
    dest = args.out or (args.stem.parent / f"{args.stem.name}.label_qc.json")
    dest.write_text(json.dumps(ev, indent=1))
    print(json.dumps({"pass": ev["pass"], "violations": ev["violations"]}, ensure_ascii=False, indent=1))
    return 0 if ev["pass"] else 1


if __name__ == "__main__":
    sys.exit(_cli())
