"""Replay the burst camera and report its rhythm numbers (before/after a change).

    python3 cam_burst_replay.py            # current camera_burst.py  -> out/cam_burst_replay_after.json
    python3 cam_burst_replay.py --before   # camera_burst.py.pre_burst_dist -> out/cam_burst_replay_before.json

Why this exists: the first version of `camera_burst.py` interpolated only between
the authored compositions, so the UK episode crept at 0.5-2.5 px/frame for seven
seconds (1.5-8.5 s) and then snapped 18.6 px/frame inside 0.8 s (8.7-9.4 s), with
3.8 s between one burst ending and the next starting. The numbers a QC gate needs
to catch that are measured here, on the same camera curve the renderer evaluates:

  * `max_burst_gap_s`          longest stretch between one burst ending and the
                               next starting (a long hold with no pulse).
  * `peak_px_per_frame`        per burst, the loudest 30 fps step of the map under
                               the camera (1080x1920 frame, so px are real px).
  * `peak_to_median_ratio`     the loudest burst over the median of the bursts a
                               viewer can actually see (peak >= 3 px/frame): one
                               burst spiking above the rest of the episode.
  * `max_still_s`              longest run of frames below 2 px/frame (the "dead"
                               stretch the eye reads as a freeze).
  * `travel_per_burst_max_h`   the most travel (frame heights) one burst carries.

Both files are written from the same code, so the comparison is honest.
"""
from __future__ import annotations

import importlib.util
import json
import statistics
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import gv2                                     # noqa: E402
import render_v2                               # noqa: E402

FPS = 30


def load_module(before: bool):
    """Current `camera_burst`, or the saved pre-rhythm copy."""
    if not before:
        import camera_burst
        return camera_burst
    path = ROOT / "camera_burst.py.pre_burst_dist"
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader("camera_burst_before", str(path))
    spec = importlib.util.spec_from_loader("camera_burst_before", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def build(mod, story, tl):
    return mod.Camera(mod.comps_from_story(story, tl), gv2.Cam, total=tl["total"])


def screen_speed(cam, t0, t1):
    """Map displacement per frame (px) and zoom rate (%/s) at 30 fps."""
    n = int(round((t1 - t0) * FPS)) + 1
    cs = [cam.at(t0 + i / FPS) for i in range(n)]
    lat = np.array([c.lat for c in cs])
    lon = np.array([c.lon for c in cs])
    hd = np.array([c.hd for c in cs])
    dlat = np.diff(lat)
    dlon = np.diff(lon) * np.cos(np.radians(lat[:-1]))
    pf = np.hypot(dlat, dlon) / hd[:-1] * gv2.H
    # "did the picture change": pan plus the frame-edge displacement a zoom makes
    # (a zoom-only burst moves nothing in `pf`, but it is not a still frame)
    pm = pf + 0.5 * np.abs(np.diff(np.log(hd))) * gv2.H
    zr = np.abs(np.diff(np.log(hd))) * FPS * 100.0
    return np.arange(len(pf)) / FPS + t0, pf, pm, zr


def events_of(mod, cam):
    """Burst windows: the module's own list, else the single burst per segment."""
    if hasattr(cam, "burst_events"):
        return cam.burst_events(0.0, cam.total)
    out = []
    for a, c in zip(cam.comps, cam.comps[1:]):
        L = c.burst
        T = max(1e-6, c.t - a.t)
        land = min(mod.LANDING_S, max(0.10, 0.30 * T))
        ts = max(0.0, a.t + (T - L - land))
        out.append({"t0": round(ts, 3), "t1": round(ts + L, 3), "L": round(L, 3),
                    "seg": round(c.t, 3), "mode": c.mode, "dist": round(c.dist, 3),
                    "n_in_seg": 1})
    return out


def still_runs(ts, pf, floor=2.0):
    """Longest run of frames below `floor` px/frame."""
    best = cur = 0.0
    start = None
    best_at = None
    for i, v in enumerate(pf):
        if v < floor:
            if cur == 0.0:
                start = ts[i]
            cur += 1 / FPS
            if cur > best:
                best, best_at = cur, start
        else:
            cur = 0.0
    return round(best, 2), (round(best_at, 2) if best_at is not None else None)


def main():
    before = "--before" in sys.argv
    mod = load_module(before)
    story, tl = render_v2.load()
    cam = build(mod, story, tl)

    ev = events_of(mod, cam)
    total = tl["total"]
    ts, pf, pm, zr = screen_speed(cam, 0.0, total)

    peaks, travels = [], []
    for e in ev:
        m = (ts > e["t0"] - 0.05) & (ts < e["t1"])
        peaks.append(round(float(pf[m].max()), 2) if m.any() else 0.0)
        travels.append(e["dist"])
    visible = [p for p in peaks if p >= 3.0]
    med_vis = statistics.median(visible) if visible else 1.0
    # per composition, the same reading the CAM_BURST gate takes: how far the
    # loudest move stands above the median move a viewer can see
    seg_peaks = []
    for a, c in zip(cam.comps, cam.comps[1:]):
        m = (ts >= a.t) & (ts < c.t)
        seg_peaks.append(float(pf[m].max()) if m.any() else 0.0)
    seg_vis = [p for p in seg_peaks if p >= 3.0] or [1e-6]
    med_seg = statistics.median(seg_vis)
    gaps = [round(ev[i]["t0"] - ev[i - 1]["t1"], 2) for i in range(1, len(ev))]
    still, still_at = still_runs(ts, pm)

    # rhythm: how much the map travels inside each 1 s window. A stretch that is
    # nearly still followed by one violent second shows up as a high max/median.
    def second_travel(p):
        n = int(len(p) // FPS)
        return [round(float(p[i * FPS:(i + 1) * FPS].sum()), 1) for i in range(n)]
    secs = second_travel(pf)
    med_sec = statistics.median(secs)
    rhythm = round(max(secs) / med_sec, 2) if med_sec else None
    rhythm_at = secs.index(max(secs))

    # the 0-15 s window the defect was reported in
    ts15, pf15, _, _ = screen_speed(cam, 0.0, 15.0)
    win = {}
    for a in np.arange(0.0, 15.0, 1.0):
        m = (ts15 >= a) & (ts15 < a + 1.0)
        win[f"{a:.0f}"] = round(float(pf15[m].max()), 1)

    num = {
        "before": before,
        "bursts": len(ev),
        "bursts_per_10s": round(len(ev) / total * 10, 2),
        "burst_len_s": [min(e["L"] for e in ev), max(e["L"] for e in ev)],
        "moving_share": round(sum(e["L"] for e in ev) / total, 3),
        "max_burst_gap_s": max(gaps) if gaps else None,
        "max_burst_gap_at": (ev[gaps.index(max(gaps))]["t0"] if gaps else None),
        "max_still_s": still, "max_still_at": still_at,
        "travel_rhythm_ratio": rhythm, "travel_rhythm_max_at": rhythm_at,
        "peak_px_max": max(peaks),
        "peak_px_median_visible": round(med_vis, 2),
        "peak_to_median_ratio": round(max(seg_peaks) / med_seg, 2),
        "peak_to_median_ratio_burst": round(max(peaks) / med_vis, 2),
        "travel_per_burst_max_h": round(max(travels), 3),
        "px_p50": round(float(np.median(pf)), 2),
        "px_p95": round(float(np.percentile(pf, 95)), 2),
        "content_px_p50": round(float(np.median(pm)), 2),
        "px_max_0_15": round(float(pf15.max()), 2),
        "px_max_0_15_at": round(float(ts15[int(pf15.argmax())]), 2),
        "per_second_max_px_0_15": win,
        "zoom_rate_p95_pct_s": round(float(np.percentile(zr, 95)), 1),
        "zoom_rate_max_pct_s": round(float(zr.max()), 1),
        "burst_windows": ev,
        "burst_peaks": peaks,
    }
    out = ROOT / "out" / f"cam_burst_replay_{'before' if before else 'after'}.json"
    out.write_text(json.dumps(num, indent=1, ensure_ascii=False))
    show = {k: v for k, v in num.items() if k not in ("burst_windows", "burst_peaks")}
    print(json.dumps(show, indent=1, ensure_ascii=False))
    print("wrote", out)


if __name__ == "__main__":
    main()
