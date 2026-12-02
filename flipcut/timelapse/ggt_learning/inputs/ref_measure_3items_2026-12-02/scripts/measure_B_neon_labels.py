#!/usr/bin/env python3
"""(B) glyph / outline / glow / contrast / OCR-readability of on-screen map labels in the reference mp4s.

Pipeline (same order the PR #25 review asked for): OCR box first (ocr_cache.py) -> text polygon -> fill/outline via the repo's
measure_text_typography.measure_style() (imported unchanged) -> glow profile OUTSIDE the glyph fill mask (this file).
Subtitles (burned-in word captions), the channel watermark and the map-tile credit are excluded; only map labels / numbers /
chips are measured.  Glow definition (measurement parameters, not gates):
  fill mask   = pixels inside the OCR polygon (grown 2 px) whose Lab distance to the measured fill colour <= 28
  d(x)        = distance to the fill mask (px, 1080x1920 grid)
  ring bin k  = pixels with 2k < d <= 2k+2 (k=0..23, i.e. up to 48 px), excluding other OCR polygons (+8 px)
  far ref     = median Lab of ring pixels with 60 < d <= 80
  dL(k)       = mean L(ring k) - L(far);  tint(k) = dE(far, fill) - dE(ring k, fill)   (positive = ring is closer to the fill colour than the background is)
  glow width  = largest ring edge (px) such that, for every bin up to it beyond the outline, dL >= +5, tint >= 8 and dL does not rise
                outward by more than 2 (a glow fades; a bright terrain patch does not)   (0 = none)
  dark halo   = same with dL <= -8 (a drop shadow / dark outline halo, reported separately)
"""
import json, sys, re, time, difflib
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from common import *
sys.path.insert(0, str(SRC))
import cv2, numpy as np, subprocess
import measure_text_typography as MT
W, H = 1080, 1920

def norm(s): return re.sub(r"[^a-z0-9]", "", s.lower())

def frames_at(path, times, fps=2.0):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = W * H * 3; i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield i, np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1
    p.wait()

def lab_img(bgr): return cv2.cvtColor(bgr.astype(np.float32) / 255.0, cv2.COLOR_BGR2LAB)   # true CIE Lab: L 0-100

def hsv_of(bgr):
    h, s, v = cv2.cvtColor(np.uint8([[bgr]]), cv2.COLOR_BGR2HSV)[0, 0]
    return int(h) * 2, float(s) / 255, float(v) / 255

def glow_profile(img, quad, fill_bgr, others):
    xs, ys = np.array(quad)[:, 0], np.array(quad)[:, 1]
    pad = 100
    x0, x1 = max(0, int(xs.min()) - pad), min(W, int(xs.max()) + pad)
    y0, y1 = max(0, int(ys.min()) - pad), min(H, int(ys.max()) + pad)
    crop = img[y0:y1, x0:x1]; hh, ww = crop.shape[:2]
    lab = lab_img(crop)
    poly = np.zeros((hh, ww), np.uint8)
    cv2.fillPoly(poly, [np.round(np.array(quad, np.float32) - [x0, y0]).astype(np.int32)], 1)
    poly = cv2.dilate(poly, np.ones((5, 5), np.uint8))
    fl = cv2.cvtColor(np.float32([[fill_bgr]]) / 255.0, cv2.COLOR_BGR2LAB)[0, 0]
    fill = ((np.linalg.norm(lab - fl, axis=2) <= 28) & (poly > 0)).astype(np.uint8)
    fill = cv2.morphologyEx(fill, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    if fill.sum() < 30: return None
    dist = cv2.distanceTransform(1 - fill, cv2.DIST_L2, 3)
    excl = np.zeros((hh, ww), np.uint8)
    for q in others:
        cv2.fillPoly(excl, [np.round(np.array(q, np.float32) - [x0, y0]).astype(np.int32)], 1)
    excl = cv2.dilate(excl, np.ones((17, 17), np.uint8)) > 0
    L = lab[:, :, 0]
    far = (dist > 60) & (dist <= 80) & ~excl
    if far.sum() < 400: return None
    far_lab = np.median(lab[far], axis=0)
    de_far = float(np.linalg.norm(far_lab - fl))
    dL, tint, npx = [], [], []
    for k in range(24):
        m = (dist > 2 * k) & (dist <= 2 * k + 2) & ~excl
        if m.sum() < 40:
            dL.append(None); tint.append(None); npx.append(int(m.sum())); continue
        ml = lab[m]
        dL.append(float(ml[:, 0].mean() - far_lab[0]))
        tint.append(float(de_far - np.linalg.norm(ml.mean(0) - fl)))
        npx.append(int(m.sum()))
    return {"dL": dL, "tint": tint, "n_px": npx, "de_far_fill": de_far, "far_lab": far_lab.tolist()}

def widths(prof, outline_w):
    start = int(np.ceil((outline_w or 0) / 2.0))
    gw = 0; dh = 0
    for k in range(start, 24):
        if prof["dL"][k] is None: break
        decaying = (k == start) or prof["dL"][k] <= prof["dL"][k - 1] + 2      # a glow fades outward; a bright terrain patch does not
        if prof["dL"][k] >= 5 and prof["tint"][k] >= 8 and decaying: gw = 2 * k + 2
        else: break
    for k in range(start, 24):
        if prof["dL"][k] is None: break
        if prof["dL"][k] <= -8: dh = 2 * k + 2
        else: break
    return gw, dh

def label_class(fill_bgr, text):
    h, s, v = hsv_of(fill_bgr)
    if s < 0.22 and v >= 0.78: return "white"
    if s >= 0.55 and v >= 0.70: return "saturated_bright"
    if v < 0.35: return "dark"
    return "other"

def main():
    allr = {}
    for vid in IDS:
        cache = OUT / "data" / "ocr" / f"{vid}.json"
        if not cache.exists() or not (MP4 / f"{vid}.mp4").exists():
            allr[vid] = {"status": "unmeasured", "reason": "no OCR cache / mp4"}; continue
        t0 = time.time()
        ocr = json.load(open(cache))["frames"]
        cw = words(vid)
        recs = []
        # subtitle band: y-centre of boxes whose text equals a caption word (+-0.6 s) -> modal band
        ys = []
        for fr in ocr:
            near = {norm(w) for t, w in cw if abs(t - fr["t"]) <= 0.6}
            for b in fr["boxes"]:
                if norm(b["text"]) in near and len(norm(b["text"])) >= 3:
                    ys.append(np.mean([p[1] for p in b["quad"]]))
        band = (float(np.median(ys)) if ys else None)
        for i, img in frames_at(MP4 / f"{vid}.mp4", None):
            if i >= len(ocr): break
            fr = ocr[i]; near = {norm(w) for t, w in cw if abs(t - fr["t"]) <= 0.6}
            quads = [b["quad"] for b in fr["boxes"]]
            for j, b in enumerate(fr["boxes"]):
                w_, h_, ang, cx, cy = MT.quad_geom(b["quad"])
                txt = b["text"]; n = norm(txt)
                if not n: continue
                kind = "label"
                if "coggnize" in n or n.startswith("tiles") or "esri" in n or cy > 0.93 * H or (cy < 0.08 * H and cx > 0.5 * W): kind = "overlay"
                elif band and abs(cy - band) < 0.04 * H and abs(cx - W / 2) < 0.3 * W and n in {norm(x) for x in near}: kind = "subtitle"
                elif band and abs(cy - band) < 0.03 * H and abs(cx - W / 2) < 0.12 * W and h_ > 0.03 * H: kind = "subtitle_unmatched"
                rec = {"t": fr["t"], "text": txt, "score": round(b["score"], 3), "kind": kind, "h_px": round(h_, 1),
                       "h_pct": round(h_ / H, 4), "w_px": round(w_, 1), "angle": round(ang, 1), "cx": round(cx, 1), "cy": round(cy, 1)}
                if kind == "label" and h_ >= 12:
                    try:
                        st = MT.measure_style(img, b["quad"])
                    except Exception as e:
                        st = None
                    if st:
                        fb = np.array(st["fill_bgr"])
                        rec.update({"fill_bgr": [round(x) for x in fb], "bg_bgr": [round(x) for x in st["bg_bgr"]],
                                    "stem_px": st["stem_px"], "stem_over_h": round(st["stem_px"] / h_, 4),
                                    "stroke_contrast": st["stroke_contrast"], "contrast_ratio": st["contrast_ratio"],
                                    "outline_px": (st["outline"] or {}).get("width_px"),
                                    "outline_bgr": (st["outline"] or {}).get("bgr")})
                        hh_, ss_, vv_ = hsv_of(fb)
                        rec.update({"fill_h": hh_, "fill_s": round(ss_, 3), "fill_v": round(vv_, 3),
                                    "fill_L": round(float(cv2.cvtColor(np.float32([[fb]]) / 255.0, cv2.COLOR_BGR2LAB)[0, 0, 0]), 1),
                                    "cls": label_class(fb, txt)})
                        try:
                            prof = glow_profile(img, b["quad"], fb, [q for k, q in enumerate(quads) if k != j])
                        except Exception:
                            prof = None
                        if prof:
                            gw, dh = widths(prof, rec["outline_px"])
                            rec.update({"glow_w_px": gw, "dark_halo_w_px": dh,
                                        "dL_3_10": None if None in prof["dL"][1:5] else round(float(np.mean(prof["dL"][1:5])), 2),
                                        "tint_3_10": None if None in prof["tint"][1:5] else round(float(np.mean(prof["tint"][1:5])), 2),
                                        "profile_dL": [None if x is None else round(x, 1) for x in prof["dL"][:12]],
                                        "profile_tint": [None if x is None else round(x, 1) for x in prof["tint"][:12]]})
                recs.append(rec)
        allr[vid] = {"status": "measured", "n_frames": len(ocr), "subtitle_band_cy": band, "detections": recs, "sec": round(time.time() - t0)}
        print(vid, "ok", len(recs), round(time.time() - t0), "s", flush=True)
    # aggregate over label detections that have a full style measurement
    ok = [(v, d) for v, r in allr.items() if r["status"] == "measured" for d in r["detections"] if d["kind"] == "label" and "cls" in d]
    def grp(f): return [d for _, d in ok if f(d)]
    def summ(ds):
        return {"n_detections": len(ds), "n_videos": len({v for v, d in ok if d in ds}),
                "h_pct": pct([d["h_pct"] for d in ds]), "stem_over_h": pct([d["stem_over_h"] for d in ds]),
                "contrast_ratio": pct([d["contrast_ratio"] for d in ds]), "fill_L": pct([d["fill_L"] for d in ds]),
                "fill_s": pct([d["fill_s"] for d in ds]), "fill_v": pct([d["fill_v"] for d in ds]),
                "outline_px": pct([d.get("outline_px") for d in ds if d.get("outline_px") is not None]),
                "outline_present_share": round(sum(1 for d in ds if d.get("outline_px") is not None) / max(1, len(ds)), 3),
                "glow_present_share": round(sum(1 for d in ds if d.get("glow_w_px", 0) > 0) / max(1, len([d for d in ds if "glow_w_px" in d])), 3),
                "glow_w_px_all": pct([d["glow_w_px"] for d in ds if "glow_w_px" in d]),
                "glow_w_px_when_present": pct([d["glow_w_px"] for d in ds if d.get("glow_w_px", 0) > 0]),
                "dark_halo_present_share": round(sum(1 for d in ds if d.get("dark_halo_w_px", 0) > 0) / max(1, len([d for d in ds if "dark_halo_w_px" in d])), 3),
                "dark_halo_w_px_when_present": pct([d["dark_halo_w_px"] for d in ds if d.get("dark_halo_w_px", 0) > 0]),
                "dL_3_10": pct([d.get("dL_3_10") for d in ds]), "tint_3_10": pct([d.get("tint_3_10") for d in ds]),
                "ocr_score": pct([d["score"] for d in ds]),
                "ocr_readable_share_ge_0.8": round(sum(1 for d in ds if d["score"] >= 0.8) / max(1, len(ds)), 3)}
    agg = {"all_labels": summ(grp(lambda d: True))}
    for c in ("white", "saturated_bright", "dark", "other"):
        agg["class_" + c] = summ(grp(lambda d, c=c: d["cls"] == c))
    agg["per_video_counts"] = {v: {"labels": sum(1 for d in r["detections"] if d["kind"] == "label"),
                                   "styled": sum(1 for d in r["detections"] if d["kind"] == "label" and "cls" in d),
                                   "subtitle": sum(1 for d in r["detections"] if d["kind"].startswith("subtitle"))}
                               for v, r in allr.items() if r["status"] == "measured"}
    (OUT / "data" / "B_labels_glow.json").write_text(json.dumps({"schema": "flipcut.ref_measure_B/1.0", "base_commit": "95d6b72d", "method": __doc__, "per_video": allr, "aggregate": agg}, ensure_ascii=False))
    print(json.dumps(agg["all_labels"], indent=1)[:3000])

if __name__ == "__main__":
    main()
