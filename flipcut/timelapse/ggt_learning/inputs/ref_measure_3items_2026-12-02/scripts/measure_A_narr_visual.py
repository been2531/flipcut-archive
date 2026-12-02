#!/usr/bin/env python3
"""(A) narration->visual coverage + visual density on the reference mp4s.

V1 = the repo's own qc_narr_visual.analyze()/coverage()/density() at origin/main 95d6b72d, imported unchanged
     (gold/red annotation-ink tracks, 8 fps, 540x960). Segments come from the reference's own caption json3.
V2 = colour-agnostic supplement (V1 only sees gold (255,201,60)/red (228,68,52) ink, so for a reference with other
     colours it is a lower bound): camera-compensated change energy per 0.5 s bin, using the same decode.
"""
import json, sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from common import *
sys.path.insert(0, str(SRC))
import cv2, numpy as np
from scipy.signal import find_peaks
from scipy.ndimage import median_filter
import qc_narr_visual as Q

def v2_energy(frames):
    """per frame pair: share of body pixels that changed after removing a fitted camera similarity transform."""
    rows = int(frames.shape[1] * Q.BODY_FRAC)
    g = [cv2.GaussianBlur(cv2.cvtColor(f[:rows], cv2.COLOR_BGR2GRAY), (5, 5), 0) for f in frames]
    out = [0.0]
    h, w = g[0].shape
    ys, xs = np.mgrid[8:h - 8:24, 8:w - 8:24]
    pts = np.stack([xs.ravel(), ys.ravel()], 1).astype(np.float32)
    for i in range(1, len(g)):
        flow = cv2.calcOpticalFlowFarneback(g[i - 1], g[i], None, 0.5, 3, 15, 3, 5, 1.2, 0)
        d = flow[pts[:, 1].astype(int), pts[:, 0].astype(int)]
        M, _ = cv2.estimateAffinePartial2D(pts, pts + d, method=cv2.RANSAC, ransacReprojThreshold=1.5)
        if M is None:
            M = np.array([[1, 0, 0], [0, 1, 0]], np.float32)
        warped = cv2.warpAffine(g[i - 1], M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        diff = cv2.absdiff(warped, g[i])
        m = (diff > 28).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        out.append(float(m.mean()))
    return out

def main():
    res = {}
    for vid in IDS:
        mp4 = MP4 / f"{vid}.mp4"
        if not mp4.exists() or not (MP4 / f"{vid}.en.json3").exists():
            res[vid] = {"status": "unmeasured", "reason": "mp4 or captions missing"}
            continue
        t = time.time()
        try:
            frames = Q.decode(mp4)
            dur = len(frames) / Q.FPS
            tracks = Q.track(Q.frame_events(frames))
            den = Q.density(tracks, dur)
            ent = v2_energy(frames)
            rows_ = int(frames.shape[1] * Q.BODY_FRAC)
            pal = [float(Q._palette_mask(f[:rows_]).mean()) for f in frames]   # share of the body the gold/red mask covers
            row = {"status": "measured", "duration_s": round(dur, 2), "v1_density": den, "v1_tracks": len(tracks),
                   "v1_births_per_min": round(len(tracks) / (dur / 60), 2), "segmentations": {}}
            # V3 = onset events: change-energy peaks above a 1.5 s rolling-median baseline (camera/parallax baseline removed)
            e_ = np.array(ent); base = median_filter(e_, size=12, mode="nearest"); exc = e_ - base
            row["v3_peaks"] = {}
            for p in (0.005, 0.01, 0.02):
                pk, _ = find_peaks(exc, height=p, distance=2)
                row["v3_peaks"][str(p)] = {"times_s": [round(float(k) / Q.FPS, 3) for k in pk], "per_min": round(len(pk) / (dur / 60), 2)}
            for name, clause in (("sentence", False), ("clause", True)):
                segs = sentences(vid, clause=clause)
                cov = Q.coverage(segs, tracks)
                v2 = []
                for s in segs:
                    a, b = int(s["t0"] * Q.FPS), max(int(s["t1"] * Q.FPS), int(s["t0"] * Q.FPS) + 1)
                    seg_e = ent[a:b + 1]
                    # fraction of 0.5 s bins (4 frames) in the segment that hold change energy above the floor
                    bins = [max(seg_e[k:k + 4]) for k in range(0, len(seg_e), 4)] or [0.0]
                    v2.append({"beat": s["beat"], "t0": round(s["t0"], 2), "t1": round(s["t1"], 2),
                               "peak_energy": round(max(seg_e) if seg_e else 0.0, 5),
                               "mean_energy": round(float(np.mean(seg_e)) if seg_e else 0.0, 5)})
                for p in (0.005, 0.01, 0.02):
                    cv_ = sum(1 for r in v2 if r["peak_energy"] >= p) / len(v2) if v2 else None
                    cov[f"v2_coverage_peak_ge_{p}"] = None if cv_ is None else round(cv_, 4)
                for p in (0.005, 0.01, 0.02):
                    tp = row["v3_peaks"][str(p)]["times_s"]
                    cv3 = sum(1 for sg in segs if any(sg["t0"] - 1e-6 <= x <= sg["t1"] + 1e-6 for x in tp)) / len(segs) if segs else None
                    cov[f"v3_coverage_onset_ge_{p}"] = None if cv3 is None else round(cv3, 4)
                cov["v2_segments"] = v2
                cov["texts"] = [s["text"] for s in segs]
                row["segmentations"][name] = cov
            row["v1_palette_mask_share"] = pct(pal)
            row["v2_energy_per_frame"] = [round(x, 5) for x in ent]
            row["v2_events"] = {}
            for p in (0.005, 0.01, 0.02):
                runs, k = [], 0
                on = [e >= p for e in ent]
                i = 0
                while i < len(on):
                    if on[i]:
                        j = i
                        while j + 1 < len(on) and (on[j + 1] or (j + 2 < len(on) and on[j + 2])):
                            j += 1
                        runs.append((i / Q.FPS, (j + 1) / Q.FPS)); i = j + 1
                    else:
                        i += 1
                row["v2_events"][str(p)] = {"events": len(runs), "per_min": round(len(runs) / (dur / 60), 2),
                                            "busy_time_share": round(sum(b - a for a, b in runs) / dur, 3)}
            row["v2_energy_mean"] = round(float(np.mean(ent)), 5)
            row["v2_energy_p90"] = round(float(np.percentile(ent, 90)), 5)
            row["v1_tracks_detail"] = tracks
            res[vid] = row
            print(vid, "ok", round(time.time() - t, 1), "s", den["per_min"], row["segmentations"]["sentence"]["coverage"], flush=True)
        except Exception as e:
            res[vid] = {"status": "failed", "reason": repr(e)}
            print(vid, "FAILED", e, flush=True)
        del frames
    ok = {k: v for k, v in res.items() if v["status"] == "measured"}
    agg = {"n_videos": len(ok), "ids": list(ok)}
    for name in ("sentence", "clause"):
        agg[name] = {"v1_coverage": pct([v["segmentations"][name]["coverage"] for v in ok.values()]),
                     "v1_segments_total": sum(v["segmentations"][name]["n"] for v in ok.values()),
                     "v1_segments_covered_total": sum(v["segmentations"][name]["covered"] for v in ok.values()),
                     **{f"v2_coverage_peak_ge_{p}": pct([v["segmentations"][name][f"v2_coverage_peak_ge_{p}"] for v in ok.values()]) for p in (0.005, 0.01, 0.02)},
                     **{f"v3_coverage_onset_ge_{p}": pct([v["segmentations"][name][f"v3_coverage_onset_ge_{p}"] for v in ok.values()]) for p in (0.005, 0.01, 0.02)},
                     "v3_segments_total": {str(p): None for p in ()}}
    agg["v1_per_min"] = pct([v["v1_density"]["per_min"] for v in ok.values()])
    agg["v1_visible_elements_per_min"] = pct([v["v1_density"].get("visible_elements_per_min") for v in ok.values()])
    agg["v1_dwell_median_s"] = pct([v["v1_density"]["dwell_median_s"] for v in ok.values()])
    agg["v1_entry_ratio"] = pct([v["v1_density"]["entry_ratio"] for v in ok.values()])
    for p in ("0.005", "0.01", "0.02"):
        agg[f"v3_onsets_per_min_ge_{p}"] = pct([v["v3_peaks"][p]["per_min"] for v in ok.values()])
    for p in ("0.005", "0.01", "0.02"):
        agg[f"v2_events_per_min_ge_{p}"] = pct([v["v2_events"][p]["per_min"] for v in ok.values()])
        agg[f"v2_busy_time_share_ge_{p}"] = pct([v["v2_events"][p]["busy_time_share"] for v in ok.values()])
    agg["v1_palette_mask_share_median_per_video"] = pct([v["v1_palette_mask_share"]["p50"] for v in ok.values()])
    agg["v2_energy_mean"] = pct([v["v2_energy_mean"] for v in ok.values()])
    doc = {"schema": "flipcut.ref_measure_A/1.0", "base_commit": "95d6b72d", "method": __doc__, "per_video": res, "aggregate": agg}
    (OUT / "data" / "A_narr_visual.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
