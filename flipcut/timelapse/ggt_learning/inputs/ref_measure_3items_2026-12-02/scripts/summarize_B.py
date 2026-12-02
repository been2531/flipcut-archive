#!/usr/bin/env python3
"""Final aggregation of B: re-reads data/B_labels_glow.json (per-detection records) and writes data/B_summary.json.
Definitions (measurement parameters, stated in SUMMARY.md): glow present = glow_w_px >= 6 (<=4 px is anti-aliasing / outline); neon candidate = fill
HSV s>=0.55 & v>=0.70 ('saturated_bright'); OCR score >= 0.5 and glyph height >= 30 px; watermark-like text ('cogg', '@cog', 'esri') dropped.
Tracks = detections of one video linked greedily (<= 1.0 s gap, centre moves <= 80 px, OCR text may differ); track value = median over its detections."""
import json, re, sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from common import *
import numpy as np
b = json.load(open(OUT / "data" / "B_labels_glow.json"))
def norm(s): return re.sub(r"[^a-z0-9]", "", s.lower())
dets = []
for v, r in b["per_video"].items():
    if r["status"] != "measured": continue
    for d in r["detections"]:
        n = norm(d["text"])
        if d["kind"] != "label" or "cls" not in d or "glow_w_px" not in d: continue
        if "cogg" in n or n.startswith("cog") or "esri" in n or d["score"] < 0.5 or d["h_px"] < 30: continue
        dets.append(dict(d, vid=v, n=n))
def tracks(ds):
    """greedy spatial tracking: a detection joins the track last seen <= 1.0 s earlier whose last centre is within 80 px (same video); OCR text may vary."""
    out = []
    for v in {d["vid"] for d in ds}:
        active = []
        for d in sorted([d for d in ds if d["vid"] == v], key=lambda d: d["t"]):
            best = None
            for c in active:
                if d["t"] - c[-1]["t"] <= 1.0 and np.hypot(d["cx"] - c[-1]["cx"], d["cy"] - c[-1]["cy"]) <= 80 and (best is None or c[-1]["t"] > best[-1]["t"]):
                    best = c
            if best is None:
                best = [d]; active.append(best); out.append(best)
            else:
                best.append(d)
    return out
def med(c, k): 
    vals = [d[k] for d in c if d.get(k) is not None]
    return float(np.median(vals)) if vals else None
def block(ds):
    tr = tracks(ds)
    T = [{"vid": c[0]["vid"], "text": max((d["text"] for d in c), key=len), "t0": c[0]["t"], "t1": c[-1]["t"], "dwell_s": c[-1]["t"] - c[0]["t"] + 0.5, "n_det": len(c),
          "h_pct": med(c, "h_pct"), "h_px": med(c, "h_px"), "glow_w_px": med(c, "glow_w_px"), "dark_halo_w_px": med(c, "dark_halo_w_px"), "contrast_ratio": med(c, "contrast_ratio"),
          "fill_v": med(c, "fill_v"), "fill_s": med(c, "fill_s"), "fill_L": med(c, "fill_L"), "outline_px": med(c, "outline_px"), "score": med(c, "score"), "stem_over_h": med(c, "stem_over_h"),
          "fill_hex": "#%02X%02X%02X" % tuple(int(x) for x in np.median([d["fill_bgr"][::-1] for d in c], axis=0))} for c in tr]
    def s(f): return pct([t[f] for t in T if t[f] is not None])
    gp = [t for t in T if (t["glow_w_px"] or 0) >= 6]
    return {"n_detections_0.5s": len(ds), "n_tracks": len(T), "n_videos": len({t["vid"] for t in T}),
            "tracks_with_glow_ge_6px": len(gp), "glow_present_share_tracks": round(len(gp) / max(1, len(T)), 3),
            "glow_present_share_detections": round(sum(1 for d in ds if d["glow_w_px"] >= 6) / max(1, len(ds)), 3),
            "glow_w_px_tracks_all": s("glow_w_px"), "glow_w_px_tracks_when_present": pct([t["glow_w_px"] for t in gp]),
            "glow_w_over_glyph_h_when_present": pct([t["glow_w_px"] / t["h_px"] for t in gp]),
            "glyph_h_pct_of_frame_H": s("h_pct"), "stem_over_h": s("stem_over_h"), "contrast_ratio": s("contrast_ratio"), "fill_L": s("fill_L"), "fill_v": s("fill_v"), "fill_s": s("fill_s"),
            "outline_px": s("outline_px"), "outline_present_share_tracks": round(sum(1 for t in T if t["outline_px"]) / max(1, len(T)), 3),
            "dark_halo_present_share_tracks": round(sum(1 for t in T if (t["dark_halo_w_px"] or 0) > 0) / max(1, len(T)), 3),
            "dwell_s": s("dwell_s"), "ocr_score": s("score"),
            "ocr_readable_share_ge_0.8_tracks": round(sum(1 for t in T if t["score"] >= 0.8) / max(1, len(T)), 3),
            "ocr_readable_share_ge_0.8_detections": round(sum(1 for d in ds if d["score"] >= 0.8) / max(1, len(ds)), 3)}, T
out = {"definition": __doc__}; trk = {}
for name, f in (("all_styled_labels", lambda d: True), ("neon_candidate_saturated_bright", lambda d: d["cls"] == "saturated_bright"),
                ("white_fill", lambda d: d["cls"] == "white"), ("dark_fill", lambda d: d["cls"] == "dark"), ("other_fill", lambda d: d["cls"] == "other")):
    out[name], trk[name] = block([d for d in dets if f(d)])
nc = trk["neon_candidate_saturated_bright"]
out["neon_candidate_glow_tracks_by_video"] = {v: sum(1 for t in nc if t["vid"] == v and (t["glow_w_px"] or 0) >= 6) for v in IDS}
out["neon_candidate_tracks_by_video"] = {v: sum(1 for t in nc if t["vid"] == v) for v in IDS}
out["neon_glow_track_list"] = sorted([{k: (round(x, 3) if isinstance(x, float) else x) for k, x in t.items()} for t in nc if (t["glow_w_px"] or 0) >= 6], key=lambda t: (t["vid"], t["t0"]))
(OUT / "data" / "B_summary.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
for k in ("all_styled_labels", "neon_candidate_saturated_bright", "white_fill", "dark_fill", "other_fill"):
    o = out[k]; print(k, o["n_tracks"], o["n_videos"], "glow_share", o["glow_present_share_tracks"], o["glow_w_px_tracks_when_present"].get("p50"), "h%", o["glyph_h_pct_of_frame_H"].get("p50"), "contrast", o["contrast_ratio"].get("p50"), "ocr>=.8", o["ocr_readable_share_ge_0.8_tracks"])
print(out["neon_candidate_glow_tracks_by_video"], out["neon_candidate_tracks_by_video"])
