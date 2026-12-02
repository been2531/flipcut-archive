#!/usr/bin/env python3
"""(C2) continuous / neon route-line breaks at labels (the reference's solid + glowing lines; C handles the white dotted style).

Per 0.5 s frame (1080x1920):
  line mask   white top-hat (31 px ellipse) of the max(B,G,R) channel >= 55 and value >= 170, minus OCR polygons (+3 px), minus blobs thicker
              than 12 px (distance-transform max) -> skeleton -> skeleton components >= 60 px long
  stub        skeleton end point (degree 1) outside a label polygon at distance d <= 45 px whose last-25-px tangent points at the polygon
              (angle between tangent and the direction to the nearest polygon point <= 30 deg)
  d           distance (px) from the stub end to the OCR text polygon (labels, subtitles and chips; overlay/watermark excluded).
              d <= 4: the line runs right up to the glyphs (label drawn on top, no knockout).  d >= 10: a gap around the label (knockout / hidden)
  through     two stubs of one polygon on opposite sides (tangent angle between them >= 150 deg, lateral offset <= 30 px) = the same line passes behind the label
Only OCR-detected text is a 'label'; graphic labels the OCR misses are not counted (limitation).
"""
import json, sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from common import *
import cv2, numpy as np, subprocess
from skimage.morphology import skeletonize
from scipy import ndimage as ndi
W, H = 1080, 1920
DBG = OUT / "data" / "stub_debug"

def frames(path, fps=2.0):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = W * H * 3; i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield i, np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1
    p.wait()

K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))
NB = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

def walk(sk, y, x, n=25):
    pts = [(x, y)]; seen = {(x, y)}
    for _ in range(n):
        nxt = None
        for dy, dx in NB:
            yy, xx = pts[-1][1] + dy, pts[-1][0] + dx
            if 0 <= yy < H and 0 <= xx < W and sk[yy, xx] and (xx, yy) not in seen:
                nxt = (xx, yy); break
        if nxt is None: break
        pts.append(nxt); seen.add(nxt)
    return pts

def analyse(img, boxes, kinds):
    lab_idx = [i for i, k in enumerate(kinds) if k != "overlay"]
    tm = np.zeros((H, W), np.uint8)
    for i in lab_idx:
        cv2.fillPoly(tm, [np.round(np.array(boxes[i]["quad"], np.float32)).astype(np.int32)], i + 1)
    allm = np.zeros((H, W), np.uint8)
    for b in boxes:
        cv2.fillPoly(allm, [np.round(np.array(b["quad"], np.float32)).astype(np.int32)], 1)
    allm = cv2.dilate(allm, np.ones((7, 7), np.uint8))
    mx = img.max(2)
    th = cv2.morphologyEx(mx, cv2.MORPH_TOPHAT, K)
    m = ((th >= 55) & (mx >= 170) & (allm == 0)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    dt = cv2.distanceTransform(m, cv2.DIST_L2, 3)
    lab, n = ndi.label(m, np.ones((3, 3)))
    if n:
        mxd = ndi.maximum(dt, lab, index=np.arange(1, n + 1))
        thick = np.isin(lab, np.where(mxd > 12)[0] + 1)
        m[thick] = 0
    sk = skeletonize(m > 0)
    lab, n = ndi.label(sk, np.ones((3, 3)))
    sizes = ndi.sum(sk, lab, index=np.arange(1, n + 1)) if n else []
    keep = np.isin(lab, np.where(np.array(sizes) >= 60)[0] + 1) if n else np.zeros_like(sk)
    sk = sk & keep
    nbc = ndi.convolve(sk.astype(np.uint8), np.ones((3, 3), np.uint8), mode="constant") * sk
    ys, xs = np.where(sk & (nbc == 2))
    out = {"skel_px": int(sk.sum()), "n_end": int(len(xs)), "stubs": [], "through": []}
    if not len(xs): return out
    stubs = []
    for i in lab_idx:
        pm = (tm == i + 1).astype(np.uint8)
        d = cv2.distanceTransform(1 - pm, cv2.DIST_L2, 3)
        # nearest-point direction via gradient of d
        gy, gx = np.gradient(d)
        for y, x in zip(ys, xs):
            dd = float(d[y, x])
            if dd > 45: continue
            pts = walk(sk, y, x)
            if len(pts) < 12: continue
            tang = np.array([x - pts[-1][0], y - pts[-1][1]], float); nt = np.linalg.norm(tang)
            if nt < 1: continue
            tang /= nt
            toward = np.array([-gx[y, x], -gy[y, x]]); nn = np.linalg.norm(toward)
            if nn < 1e-6: continue
            toward /= nn
            ang = np.degrees(np.arccos(np.clip(np.dot(tang, toward), -1, 1)))
            if ang <= 30:
                stubs.append({"box": i, "text": boxes[i]["text"], "kind": kinds[i], "d_px": round(dd, 1), "x": int(x), "y": int(y), "tx": round(float(tang[0]), 2), "ty": round(float(tang[1]), 2), "ang": round(float(ang), 1)})
    out["stubs"] = stubs
    for i in {s["box"] for s in stubs}:
        ss = [s for s in stubs if s["box"] == i]
        for a in range(len(ss)):
            for b in range(a + 1, len(ss)):
                ta = np.array([ss[a]["tx"], ss[a]["ty"]]); tb = np.array([ss[b]["tx"], ss[b]["ty"]])
                if np.degrees(np.arccos(np.clip(np.dot(ta, tb), -1, 1))) >= 150:
                    pa = np.array([ss[a]["x"], ss[a]["y"]], float); pb = np.array([ss[b]["x"], ss[b]["y"]], float)
                    v = pb - pa; L = np.linalg.norm(v)
                    lat = abs(v[0] * ta[1] - v[1] * ta[0])
                    if lat <= 30 and L > 5:
                        out["through"].append({"box": i, "text": ss[a]["text"], "d_a": ss[a]["d_px"], "d_b": ss[b]["d_px"], "span_px": round(float(L), 1), "lateral_px": round(float(lat), 1)})
    return out

def main():
    DBG.mkdir(parents=True, exist_ok=True)
    allr = {}
    for vid in IDS:
        cache = OUT / "data" / "ocr" / f"{vid}.json"
        if not cache.exists() or not (MP4 / f"{vid}.mp4").exists():
            allr[vid] = {"status": "unmeasured", "reason": "no OCR cache / mp4"}; continue
        ocr = json.load(open(cache))["frames"]; t0 = time.time(); rows = []; saved = 0
        for i, img in frames(MP4 / f"{vid}.mp4"):
            if i >= len(ocr): break
            bx = ocr[i]["boxes"]; kinds = []
            for b in bx:
                q = np.array(b["quad"]); cx, cy = q.mean(0); n = "".join(c for c in b["text"].lower() if c.isalnum())
                kinds.append("overlay" if ("coggnize" in n or n.startswith("tiles") or "esri" in n or cy > 0.93 * H or (cy < 0.08 * H and cx > 0.5 * W) or not n) else "label")
            r = analyse(img, bx, kinds); r["t"] = ocr[i]["t"]; r["n_label_boxes"] = sum(1 for k in kinds if k == "label")
            rows.append(r)
            if r["through"] and saved < 4:
                ov = img.copy()
                for s in r["stubs"]: cv2.circle(ov, (s["x"], s["y"]), 12, (0, 0, 255), 3)
                for b in bx: cv2.polylines(ov, [np.round(np.array(b["quad"])).astype(np.int32)], True, (255, 0, 255), 2)
                cv2.imwrite(str(DBG / f"{vid}_{ocr[i]['t']:05.1f}.jpg"), cv2.resize(ov, (540, 960)), [cv2.IMWRITE_JPEG_QUALITY, 70]); saved += 1
        allr[vid] = {"status": "measured", "n_frames": len(rows), "frames": rows, "sec": round(time.time() - t0)}
        print(vid, "stubs", sum(len(r["stubs"]) for r in rows), "through", sum(len(r["through"]) for r in rows), round(time.time() - t0), "s", flush=True)
    ok = {v: r for v, r in allr.items() if r["status"] == "measured"}
    S = [dict(s, vid=v, t=fr["t"]) for v, r in ok.items() for fr in r["frames"] for s in fr["stubs"]]
    T = [dict(s, vid=v, t=fr["t"]) for v, r in ok.items() for fr in r["frames"] for s in fr["through"]]
    sub = [s for s in S]
    agg = {"n_videos": len(ok), "frames_total": sum(r["n_frames"] for r in ok.values()),
           "frames_with_line_pixels": sum(1 for r in ok.values() for fr in r["frames"] if fr["skel_px"] > 0),
           "frames_with_stub_at_label": sum(1 for r in ok.values() for fr in r["frames"] if fr["stubs"]),
           "frames_with_through": sum(1 for r in ok.values() for fr in r["frames"] if fr["through"]),
           "per_video": {v: {"frames": r["n_frames"], "frames_with_stub": sum(1 for fr in r["frames"] if fr["stubs"]), "stubs": sum(len(fr["stubs"]) for fr in r["frames"]), "through": sum(len(fr["through"]) for fr in r["frames"])} for v, r in ok.items()},
           "stubs_total": len(S), "stub_d_px": pct([s["d_px"] for s in S]),
           "stub_d_le_4_share": round(sum(1 for s in S if s["d_px"] <= 4) / max(1, len(S)), 3),
           "stub_d_ge_10_share": round(sum(1 for s in S if s["d_px"] >= 10) / max(1, len(S)), 3),
           "through_total": len(T), "through_d_px": pct([d for t in T for d in (t["d_a"], t["d_b"])]),
           "through_span_px": pct([t["span_px"] for t in T]),
           "through_both_d_le_4_share": round(sum(1 for t in T if max(t["d_a"], t["d_b"]) <= 4) / max(1, len(T)), 3),
           "through_any_d_ge_10_share": round(sum(1 for t in T if max(t["d_a"], t["d_b"]) >= 10) / max(1, len(T)), 3)}
    (OUT / "data" / "C2_line_stubs.json").write_text(json.dumps({"schema": "flipcut.ref_measure_C2/1.0", "base_commit": "95d6b72d", "method": __doc__, "per_video": allr, "aggregate": agg, "stubs": S, "through": T}, ensure_ascii=False))
    print(json.dumps(agg, indent=1)[:3500])

if __name__ == "__main__":
    main()
