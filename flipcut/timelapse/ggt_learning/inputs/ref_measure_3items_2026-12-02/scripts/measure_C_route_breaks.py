#!/usr/bin/env python3
"""(C) route-line continuity / breaks around labels in the reference mp4s (Coggnize dotted route lines).

Reference route = chain of round white dots (~18 px dia, ~30 px pitch on the 1080x1920 grid).  Per 0.5 s frame:
  dots     compact white components (HSV S<=45,V>=215), aspect<=1.35, circle-fill>=0.75, area 80-450, outside OCR polygons (+4 px)
  chains   dots linked <=55 px; a chain needs >=5 dots with spacing CV<=0.45 (rejects snow/texture)
  gaps     (i) intra-chain spacing > 1.5x chain pitch, (ii) bridges between two chain ends 55-240 px apart whose bridge direction is
           collinear (<=25 deg) with both chain end directions.
  a gap/bridge is "under_label" when its segment crosses an OCR polygon (labels, subtitle, chips; overlay/watermark excluded) grown 10 px.
  Per crossing: gap_px, chord_px (length of the segment inside the grown polygon), edge_px (distance from the nearest full dot centre to
  the polygon, per side), partial_dots (small white compact bits 15-110 px area within 14 px of the segment = a dot half covered by the label).
  Reading: partial dots next to the label mean the label was drawn ON TOP of a continuing route.  A knockout (dots removed with padding)
  leaves no partial dots and edge_px >= dot radius + pad.  Instances without partial dots are reported as 'ambiguous', not as knockout.
"""
import json, sys, time
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
from common import *
import cv2, numpy as np, subprocess
from scipy.spatial import cKDTree
W, H = 1080, 1920
SAVE_DIR = OUT / "data" / "route_frames"

def frames(path, fps=2.0):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE); n = W * H * 3; i = 0
    while True:
        b = p.stdout.read(n)
        if len(b) < n: break
        yield i, np.frombuffer(b, np.uint8).reshape(H, W, 3); i += 1
    p.wait()

def poly_mask(quads, grow):
    m = np.zeros((H, W), np.uint8)
    for q in quads:
        cv2.fillPoly(m, [np.round(np.array(q, np.float32)).astype(np.int32)], 1)
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))) if grow else m

def comps(img, textm):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 1] <= 45) & (hsv[..., 2] >= 215)).astype(np.uint8)
    n, lab, st, ce = cv2.connectedComponentsWithStats(m)
    dots, bits = [], []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        cx, cy = ce[i]
        if textm[int(cy), int(cx)]: continue
        if 80 <= a <= 450 and 12 <= w <= 26 and 12 <= h <= 26 and max(w, h) / min(w, h) <= 1.35 and a / (np.pi * w * h / 4) >= 0.75:
            dots.append((float(cx), float(cy), int(a)))
        elif 15 <= a < 110:
            bits.append((float(cx), float(cy), int(a)))
    return dots, bits

def chains_of(dots):
    if len(dots) < 5: return []
    P = np.array([[d[0], d[1]] for d in dots]); tr = cKDTree(P)
    par = list(range(len(P)))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for i, j in tr.query_pairs(55):
        par[f(i)] = f(j)
    groups = {}
    for i in range(len(P)): groups.setdefault(f(i), []).append(i)
    out = []
    for g in groups.values():
        if len(g) < 5: continue
        Q = P[g]
        # order: tree diameter via nearest-neighbour MST
        from scipy.sparse.csgraph import minimum_spanning_tree, shortest_path
        from scipy.sparse import csr_matrix
        D = np.linalg.norm(Q[:, None] - Q[None], axis=2); D[D > 55] = 0
        T = minimum_spanning_tree(csr_matrix(D)); T = T + T.T
        dist = shortest_path(T, unweighted=True)
        a = np.unravel_index(np.argmax(np.where(np.isinf(dist), -1, dist)), dist.shape)[0]
        b = int(np.argmax(np.where(np.isinf(dist[a]), -1, dist[a])))
        path = shortest_path(T, indices=a, return_predecessors=True, unweighted=True)[1]
        seq = [b]
        while seq[-1] != a:
            seq.append(path[seq[-1]])
        seq = seq[::-1]
        if len(seq) < 5: continue
        pts = Q[seq]
        sp = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        if sp.std() / sp.mean() > 0.45 and np.median(sp) > 0 and (sp > 1.5 * np.median(sp)).sum() > 2: continue
        out.append({"pts": pts, "pitch": float(np.median(sp)), "ids": [g[k] for k in seq]})
    return out

def seg_poly_chord(p, q, pm):
    """length of segment p->q inside mask pm (sampled every px)"""
    L = float(np.hypot(q[0] - p[0], q[1] - p[1])); n = max(2, int(L))
    xs = np.clip(np.linspace(p[0], q[0], n).astype(int), 0, W - 1); ys = np.clip(np.linspace(p[1], q[1], n).astype(int), 0, H - 1)
    return float(pm[ys, xs].sum() * L / n)

def analyse(img, ocr_boxes, kinds):
    allq = [b["quad"] for b in ocr_boxes]
    ptext = poly_mask(allq, 4)
    lblq = [b["quad"] for b, k in zip(ocr_boxes, kinds) if k != "overlay"]
    lm = poly_mask(lblq, 10)
    dots, bits = comps(img, ptext)
    ch = chains_of(dots)
    dot_r = float(np.median([np.sqrt(4 * d[2] / np.pi) / 2 for d in dots])) if dots else None
    res = {"n_dots": len(dots), "n_chains": len(ch), "chains": [], "gaps": [], "dot_r_px": None if dot_r is None else round(dot_r, 1)}
    if not ch: return res
    for c in ch:
        res["chains"].append({"n": len(c["pts"]), "pitch": round(c["pitch"], 1), "start": c["pts"][0].round(0).tolist(), "end": c["pts"][-1].round(0).tolist(),
                              "label_overlap_px": round(sum(seg_poly_chord(c["pts"][i], c["pts"][i + 1], lm) for i in range(len(c["pts"]) - 1)), 1)})
    def edge_dist(pt):
        d = cv2.distanceTransform(1 - lm, cv2.DIST_L2, 3) if False else None
        return d
    inv = None
    cands = []
    for ci, c in enumerate(ch):
        pts = c["pts"]
        for i in range(len(pts) - 1):
            L = float(np.linalg.norm(pts[i + 1] - pts[i]))
            if L > 1.5 * c["pitch"]:
                cands.append(("intra", ci, pts[i], pts[i + 1], L, c["pitch"]))
    for a in range(len(ch)):
        for b in range(a + 1, len(ch)):
            for ea in (0, -1):
                for eb in (0, -1):
                    pa, pb = ch[a]["pts"][ea], ch[b]["pts"][eb]
                    L = float(np.linalg.norm(pa - pb))
                    if not (55 < L <= 240): continue
                    da = pa - ch[a]["pts"][1 if ea == 0 else -2]; db = pb - ch[b]["pts"][1 if eb == 0 else -2]
                    br = pb - pa
                    ang = lambda u, v: np.degrees(np.arccos(np.clip(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9), -1, 1)))
                    if ang(da, br) <= 25 and ang(db, -br) <= 25:
                        cands.append(("bridge", (a, b), pa, pb, L, 0.5 * (ch[a]["pitch"] + ch[b]["pitch"])))
    dtr = cv2.distanceTransform(1 - lm, cv2.DIST_L2, 3)
    for kind, ref, p, q, L, pitch in cands:
        chord = seg_poly_chord(p, q, lm)
        under = chord > 0
        mid = (p + q) / 2
        near_bits = [bt for bt in bits if np.hypot(bt[0] - mid[0], bt[1] - mid[1]) <= L / 2 + 14 and
                     abs((q - p)[0] * (bt[1] - p[1]) - (q - p)[1] * (bt[0] - p[0])) / max(L, 1) <= 14]
        edge = None
        if under:
            # distance from each end dot centre to the (ungrown) text polygon = how close the route stays to the ink
            tm = poly_mask(lblq, 0); dd = cv2.distanceTransform(1 - tm, cv2.DIST_L2, 3)
            edge = [round(float(dd[int(p[1]), int(p[0])]), 1), round(float(dd[int(q[1]), int(q[0])]), 1)]
        res["gaps"].append({"kind": kind, "gap_px": round(L, 1), "pitch_px": round(pitch, 1), "excess_px": round(L - pitch, 1),
                            "under_label": bool(under), "chord_px": round(chord, 1), "edge_px": edge,
                            "partial_dots": len(near_bits), "dot_r_px": res["dot_r_px"], "p": p.round(0).tolist(), "q": q.round(0).tolist()})
    return res

def main():
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    allr = {}
    for vid in IDS:
        cache = OUT / "data" / "ocr" / f"{vid}.json"
        if not cache.exists() or not (MP4 / f"{vid}.mp4").exists():
            allr[vid] = {"status": "unmeasured", "reason": "no OCR cache / mp4"}; continue
        ocr = json.load(open(cache))["frames"]; t0 = time.time(); rows = []
        for i, img in frames(MP4 / f"{vid}.mp4"):
            if i >= len(ocr): break
            bx = ocr[i]["boxes"]
            kinds = []
            for b in bx:
                q = np.array(b["quad"]); cx, cy = q.mean(0); n = "".join(ch for ch in b["text"].lower() if ch.isalnum())
                kinds.append("overlay" if ("coggnize" in n or n.startswith("tiles") or "esri" in n or cy > 0.93 * H or (cy < 0.08 * H and cx > 0.5 * W)) else "label")
            r = analyse(img, bx, kinds); r["t"] = ocr[i]["t"]; r["n_label_boxes"] = sum(1 for k in kinds if k == "label")
            rows.append(r)
            if r["n_chains"] and any(g["under_label"] for g in r["gaps"]) and len(list(SAVE_DIR.glob(f"{vid}_*.jpg"))) < 6:
                cv2.imwrite(str(SAVE_DIR / f"{vid}_{ocr[i]['t']:05.1f}.jpg"), cv2.resize(img, (540, 960)), [cv2.IMWRITE_JPEG_QUALITY, 70])
        dur = len(rows) / 2.0
        gaps = [g for r in rows for g in r["gaps"]]
        allr[vid] = {"status": "measured", "n_frames": len(rows), "duration_s": dur, "frames_with_route": sum(1 for r in rows if r["n_chains"]),
                     "frames": rows, "sec": round(time.time() - t0)}
        print(vid, "route frames", allr[vid]["frames_with_route"], "gaps", len(gaps), round(time.time() - t0), "s", flush=True)
    ok = {v: r for v, r in allr.items() if r["status"] == "measured"}
    G = [dict(g, vid=v, t=fr["t"]) for v, r in ok.items() for fr in r["frames"] for g in fr["gaps"]]
    under = [g for g in G if g["under_label"]]; other = [g for g in G if not g["under_label"]]
    agg = {"n_videos": len(ok), "videos_with_route_frames": [v for v, r in ok.items() if r["frames_with_route"]],
           "route_frames_total": sum(r["frames_with_route"] for r in ok.values()), "frames_total": sum(r["n_frames"] for r in ok.values()),
           "route_frames_per_video": {v: r["frames_with_route"] for v, r in ok.items()},
           "route_seconds_per_video": {v: r["frames_with_route"] / 2.0 for v, r in ok.items()},
           "chain_frames_with_label_overlap": sum(1 for r in ok.values() for fr in r["frames"] if any(c["label_overlap_px"] > 0 for c in fr["chains"])),
           "gaps_total": len(G), "gaps_under_label": len(under), "gaps_other": len(other),
           "under_label": {"gap_px": pct([g["gap_px"] for g in under]), "excess_over_pitch_px": pct([g["excess_px"] for g in under]), "chord_px": pct([g["chord_px"] for g in under]),
                           "edge_px": pct([e for g in under if g["edge_px"] for e in g["edge_px"]]), "with_partial_dots": sum(1 for g in under if g["partial_dots"] > 0),
                           "without_partial_dots": sum(1 for g in under if g["partial_dots"] == 0),
                           # dots whose centre is closer than dot radius + 10 px (repo pad=10) to the text polygon would have been removed by a knockout
                           "dot_closer_than_r_plus_10": sum(1 for g in under if g["edge_px"] and min(g["edge_px"]) < (g["dot_r_px"] or 9) + 10),
                           "ambiguous_both_sides_ge_r_plus_10": sum(1 for g in under if g["edge_px"] and min(g["edge_px"]) >= (g["dot_r_px"] or 9) + 10),
                           "not_knockout_evidence_share": round(sum(1 for g in under if g["partial_dots"] > 0 or (g["edge_px"] and min(g["edge_px"]) < (g["dot_r_px"] or 9) + 10)) / max(1, len(under)), 3),
                           "partial_dot_share": round(sum(1 for g in under if g["partial_dots"] > 0) / max(1, len(under)), 3)},
           "other": {"gap_px": pct([g["gap_px"] for g in other]), "excess_over_pitch_px": pct([g["excess_px"] for g in other]), "kinds": {k: sum(1 for g in other if g["kind"] == k) for k in ("intra", "bridge")}},
           "pitch_px": pct([c["pitch"] for r in ok.values() for fr in r["frames"] for c in fr["chains"]])}
    # per route frame, independent of gap-grouping: share with any under-label gap
    agg["route_frames_with_under_label_gap"] = sum(1 for r in ok.values() for fr in r["frames"] if fr["n_chains"] and any(g["under_label"] for g in fr["gaps"]))
    (OUT / "data" / "C_route_breaks.json").write_text(json.dumps({"schema": "flipcut.ref_measure_C/1.0", "base_commit": "95d6b72d", "method": __doc__, "per_video": allr, "aggregate": agg, "gaps": G}, ensure_ascii=False))
    print(json.dumps(agg, indent=1)[:3500])

if __name__ == "__main__":
    main()
