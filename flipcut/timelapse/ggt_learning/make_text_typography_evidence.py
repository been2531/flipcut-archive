#!/usr/bin/env python3
"""Evidence images for pickle_request_text_typography.md, built from measure_text_typography.py output.

  python3 make_text_typography_evidence.py --ref-dir OUT_REF --ours-dir OUT_OURS --out EVIDENCE_DIR
Writes: ev_ref_text_types.jpg (one measured crop per text type), ev_numeric_position_map.jpg
(numeric-text positions, reference vs ours), ev_labels_ref_vs_ours.jpg, ev_numbers_ref_vs_ours.jpg.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

import ggt_env as GE

REF = Path(os.environ.get("FLIPCUT_GGT_REF_DIR") or (Path.home() / "research" / "ggt_refs"))
OUT_BASE = Path(os.environ.get("FLIPCUT_OUT_DIR") or (Path.home() / "ggt_learning_test_output"))
OUT_ROOT = OUT_BASE / "upload_pr_fix"
W, H = 1080, 1920


def video_path(vid: str) -> Path:
    if vid == "RFJhzBwVFSs":
        return REF.parent / "ggt_japan" / "RFJhzBwVFSs.mp4"
    if vid.startswith("ours_"):
        n = vid[5:]
        for p in (OUT_ROOT / f"{n}.mp4", OUT_BASE / f"{n}.mp4"):
            if p.exists():
                return p
    for pat in (f"ref*_{vid}.mp4", f"ggt2/ggt2_{vid}.mp4"):
        g = list(REF.glob(pat))
        if g:
            return g[0]
    raise FileNotFoundError(vid)


def frame(vid: str, t: float) -> np.ndarray:
    cmd = [GE.ffmpeg(), "-v", "error", "-ss", f"{t:.3f}", "-i", str(video_path(vid)), "-frames:v", "1", "-vf", f"scale={W}:{H}",
           "-f", "image2pipe", "-vcodec", "png", "-"]
    b = subprocess.run(cmd, capture_output=True).stdout
    return cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_COLOR)


def font(sz):
    p = GE.font_path("inter")
    f = ImageFont.truetype(p, sz) if p else ImageFont.load_default()
    try:
        f.set_variation_by_axes([14.0, 700.0])
    except Exception:
        pass
    return f


def crop(vid, tr, pad_w=2.2, minw=380, hh=230):
    t = (tr["t0"] + tr["t1"]) / 2
    img = frame(vid, t)
    cx, cy = tr["cx_pct"] / 100 * W, tr["cy_pct"] / 100 * H
    bw = max(minw, tr["w_pct"] / 100 * W * pad_w)
    x0, x1 = int(max(0, min(W - bw, cx - bw / 2))), int(min(W, max(bw, cx + bw / 2)))
    y0, y1 = int(max(0, min(H - hh * 2, cy - hh))), int(min(H, max(hh * 2, cy + hh)))
    c = img[y0:y1, x0:x1]
    return cv2.resize(c, (480, int(480 * c.shape[0] / c.shape[1])))


def captioned(img_bgr, text):
    im = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, im.width, 26), fill=(0, 0, 0))
    d.text((6, 3), text, font=font(16), fill=(255, 255, 255))
    return im


def sheet(tiles, cols, path):
    if not tiles:
        return
    tw, th = max(t.width for t in tiles), max(t.height for t in tiles)
    rows = (len(tiles) + cols - 1) // cols
    s = Image.new("RGB", (tw * cols, th * rows), (20, 20, 20))
    for i, t in enumerate(tiles):
        s.paste(t, ((i % cols) * tw, (i // cols) * th))
    s.save(path, quality=88)


def load_tracks(d: Path, tag: str):
    out = []
    for v in json.loads((d / f"tracks_{tag}.json").read_text()):
        for t in v["tracks"]:
            out.append({**t, "vid": v["vid"]})
    return out


def med_pick(tracks, n=2, key="h_pct"):
    if not tracks:
        return []
    med = np.median([t[key] for t in tracks])
    stable = [t for t in tracks if t["dwell_s"] >= 1.0] or tracks
    return sorted(stable, key=lambda t: abs(t[key] - med))[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref-dir", type=Path, required=True)
    ap.add_argument("--ours-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ref-tag", default="ggt")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    ref, ours = load_tracks(a.ref_dir, a.ref_tag), load_tracks(a.ours_dir, "ours")
    # 1) one measured crop per type
    tiles = []
    for ty in ("country", "water_body", "event_title", "name_other", "bare_number", "quantity_unit", "year", "date"):
        for tr in med_pick([t for t in ref if t["type"] == ty], 2):
            st = tr.get("style") or {}
            fb = st.get("fill_bgr")
            hexf = "#%02X%02X%02X" % (int(fb[2]), int(fb[1]), int(fb[0])) if fb else "?"
            cap = f"{ty} '{tr['text'][:18]}' h={tr['h_pct']}%H tilt={tr['tilt_deg']} fill={hexf} dwell={tr['dwell_s']}s"
            tiles.append(captioned(crop(tr["vid"], tr), cap))
    sheet(tiles, 4, a.out / "ev_ref_text_types.jpg")
    # 2) numeric position map
    num_t = ("bare_number", "quantity_unit", "percent", "year", "date")
    cv = np.full((960, 540 * 2 + 20, 3), 28, np.uint8)
    for k, (tracks, col, name) in enumerate(((ref, (255, 170, 60), "reference (GGT)"), (ours, (60, 160, 255), "ours (red_sea, panama, v8c)"))):
        ox = k * 560
        cv2.rectangle(cv, (ox, 0), (ox + 540, 959), (45, 45, 45), 1)
        cv2.rectangle(cv, (ox, 0), (ox + 540, int(0.145 * 960)), (70, 40, 40), -1)            # top 14.5 % unsafe
        cy0 = int(0.713 * 960)
        cv2.rectangle(cv, (ox, cy0 - 13), (ox + 540, cy0 + 13), (90, 90, 90), -1)             # subtitle band
        for t in tracks:
            if t["type"] in num_t:
                r = max(4, int(t["h_pct"] * 3.2))
                cv2.circle(cv, (ox + int(t["cx_pct"] / 100 * 540), int(t["cy_pct"] / 100 * 960)), r, col, 2)
        cv2.putText(cv, name, (ox + 8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (240, 240, 240), 1, cv2.LINE_AA)
        cv2.putText(cv, "subtitle band", (ox + 8, cy0 + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (230, 230, 230), 1, cv2.LINE_AA)
    cv2.imwrite(str(a.out / "ev_numeric_position_map.jpg"), cv)
    # 3) labels / numbers: ref vs ours side by side
    def pick(tracks, types, text_sub=None, vid=None):
        c = [t for t in tracks if t["type"] in types and (vid is None or t["vid"].startswith(vid))]
        if text_sub:
            c = [t for t in c if text_sub.lower() in t["text"].lower()]
        return med_pick(c, 1)
    lab = []
    for tr in pick(ref, ("water_body",), vid="6yqQ") + pick(ref, ("country",)) + pick(ref, ("event_title",)):
        lab.append(captioned(crop(tr["vid"], tr), "REF " + tr["type"] + " '" + tr["text"][:20] + "'"))
    for tr in pick(ours, ("water_body",), "RED") + pick(ours, ("country",), "YEMEN") + pick(ours, ("name_other",), "BABEL"):
        lab.append(captioned(crop(tr["vid"], tr), "OURS " + tr["type"] + " '" + tr["text"][:20] + "'"))
    sheet(lab, 3, a.out / "ev_labels_ref_vs_ours.jpg")
    num = []
    for tr in pick(ref, ("quantity_unit",), "mi", "Fm") + pick(ref, ("bare_number",)) + pick(ref, ("quantity_unit",), "year"):
        num.append(captioned(crop(tr["vid"], tr, 2.0, 420, 260), "REF " + tr["type"] + " '" + tr["text"][:20] + "'"))
    for tr in pick(ours, ("bare_number",), "26,434", "ours_red_sea") + pick(ours, ("percent",), "12%", "ours_red_sea") + pick(ours, ("quantity_unit",), "30", "ours_red_sea"):
        num.append(captioned(crop(tr["vid"], tr, 2.0, 420, 260), "OURS " + tr["type"] + " '" + tr["text"][:20] + "'"))
    sheet(num, 3, a.out / "ev_numbers_ref_vs_ours.jpg")
    print("wrote evidence to", a.out)


if __name__ == "__main__":
    main()
