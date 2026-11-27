#!/usr/bin/env python3
"""Measure how GeoGlobeTales uses flags, pins, insets, nametags and ship wakes.

Samples local GGT reference MP4s under /workspace/research/ggt_refs (the
preset-linked corpus that actually sits in that folder). Writes JSON plus
an atlas and hit crops for visual review.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import ggt_env as GE  # noqa: E402  (portable font/ffmpeg resolution)

HERE = Path(__file__).resolve().parent
OUT = Path("/workspace/ggt_learning_test_output/v5_measure")
REF_LIST = OUT / "ref_list.json"
# Prefer the 16 most-viewed local GGT refs if more exist; always record n.
TARGET_N = 16


def ffprobe_dur(path: Path) -> float:
    r = subprocess.run(
        [GE.ffprobe(), "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nk=1:nw=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(r.stdout.strip())


def sample_frames(path: Path, interval_s: float = 1.0, max_w: int = 540):
    """Yield (t_s, BGR uint8) at a fixed interval, letterboxed-free scaled."""
    dur = ffprobe_dur(path)
    # fps filter is simpler and consistent
    cmd = [
        GE.ffmpeg(), "-v", "error", "-i", str(path),
        "-vf", f"fps=1/{interval_s},scale={max_w}:-2",
        "-f", "rawvideo", "-pix_fmt", "bgr24", "-",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    # probe scaled size
    info = subprocess.run(
        [GE.ffprobe(), "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    ow, oh = [int(x) for x in info.split(",")]
    w = max_w
    h = int(round(oh * (w / ow)))
    if h % 2:
        h += 1  # ffmpeg scale even
    # re-read actual: use a single frame to get exact size if needed
    nbytes = w * h * 3
    t = 0.0
    buf = proc.stdout
    frames = []
    while True:
        raw = buf.read(nbytes)
        if raw is None or len(raw) < nbytes:
            # try slightly different height (ffmpeg even rounding)
            break
        fr = np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3)
        frames.append((t, fr))
        t += interval_s
    proc.wait()
    if not frames:
        # fallback: extract to tmp jpgs
        tmp = OUT / "tmp_frames" / path.stem
        tmp.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [GE.ffmpeg(), "-y", "-v", "error", "-i", str(path),
             "-vf", f"fps=1/{interval_s},scale={max_w}:-2",
             str(tmp / "f_%04d.jpg")],
            check=True,
        )
        files = sorted(tmp.glob("*.jpg"))
        frames = []
        for i, f in enumerate(files):
            im = cv2.imread(str(f))
            if im is not None:
                frames.append((i * interval_s, im))
    return frames, dur


def text_mask(bgr: np.ndarray) -> np.ndarray:
    """Rough stroked-label mask: bright ink with a dark outline nearby."""
    h, w = bgr.shape[:2]
    # caption band ~71% — keep it but mark later
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    v, s = hsv[:, :, 2], hsv[:, :, 1]
    # white or gold type
    white = (v > 200) & (s < 80)
    gold = (v > 170) & (s > 80) & (s < 230) & (hsv[:, :, 0] > 15) & (hsv[:, :, 0] < 40)
    ink = white | gold
    # dark stroke neighbors
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    dark = gray < 70
    dark_d = cv2.dilate(dark.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=1)
    mask = ink & (dark_d > 0)
    # drop very large solid regions (not glyphs)
    mask = cv2.morphologyEx(mask.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    return mask


def label_boxes(mask: np.ndarray, min_area=40, frame_h=960):
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    boxes = []
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        if area < min_area or bh < 5 or bw < 4:
            continue
        if bh > 0.12 * frame_h:  # huge, probably not a place label
            # allow mid-size numbers
            if bh > 0.20 * frame_h:
                continue
        boxes.append(dict(x=int(x), y=int(y), w=int(bw), h=int(bh), area=int(area),
                          kind="number" if bh > 0.028 * frame_h and bw > 2 * bh else "label"))
    # merge nearby glyph boxes into lines
    boxes = _merge_boxes(boxes, gap_x=8, gap_y=6)
    return boxes


def _merge_boxes(boxes, gap_x=8, gap_y=6):
    if not boxes:
        return []
    items = sorted(boxes, key=lambda b: (b["y"], b["x"]))
    used = [False] * len(items)
    out = []
    for i, a in enumerate(items):
        if used[i]:
            continue
        x0, y0, x1, y1 = a["x"], a["y"], a["x"] + a["w"], a["y"] + a["h"]
        kind = a["kind"]
        used[i] = True
        changed = True
        while changed:
            changed = False
            for j, b in enumerate(items):
                if used[j]:
                    continue
                bx0, by0, bx1, by1 = b["x"], b["y"], b["x"] + b["w"], b["y"] + b["h"]
                # same line or overlapping
                if not (by1 < y0 - gap_y or by0 > y1 + gap_y):
                    if not (bx1 < x0 - gap_x or bx0 > x1 + gap_x):
                        x0, y0 = min(x0, bx0), min(y0, by0)
                        x1, y1 = max(x1, bx1), max(y1, by1)
                        if b["kind"] == "number":
                            kind = "number"
                        used[j] = True
                        changed = True
        out.append(dict(x=x0, y=y0, w=x1 - x0, h=y1 - y0, area=(x1 - x0) * (y1 - y0), kind=kind))
    return out


def detect_flag_badges(bgr: np.ndarray, labels, cap_y):
    """Small rectangular multi-hue blocks — UI/badge flags, not terrain."""
    h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    hits = []
    # candidate edges of saturated compact rectangles
    sat = hsv[:, :, 1]
    val = hsv[:, :, 2]
    # ignore caption band and very top
    roi_mask = np.zeros((h, w), np.uint8)
    roi_mask[int(h * 0.06):int(cap_y), :] = 255
    # high-sat or high-contrast small regions
    color = (sat > 80) & (val > 50) & (val < 250)
    color = cv2.morphologyEx(color.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    color = cv2.bitwise_and(color, roi_mask)
    n, lab, st, _ = cv2.connectedComponentsWithStats(color, connectivity=8)
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        if area < 40 or area > 0.04 * h * w:
            continue
        ar = bw / max(1, bh)
        pct_h = 100.0 * bh / h
        # badge-sized rectangle
        if not (1.15 <= ar <= 2.6 and 1.0 <= pct_h <= 10.0):
            # also allow vertical flags
            if not (0.38 <= ar <= 0.85 and 2.0 <= pct_h <= 12.0):
                continue
        patch = hsv[y:y + bh, x:x + bw]
        # require 2+ distinct hue modes among reasonably sat pixels
        ms = patch[:, :, 1] > 60
        if ms.mean() < 0.25:
            continue
        hues = patch[:, :, 0][ms]
        hist, _ = np.histogram(hues, bins=12, range=(0, 180))
        peaks = int((hist > 0.12 * hist.sum()).sum()) if hist.sum() else 0
        # stripe score: variance of hue along short axis
        stripe = _stripe_score(patch)
        if peaks < 2 and stripe < 0.18:
            continue
        # solidity / rectangularity
        sub = color[y:y + bh, x:x + bw] > 0
        fill = float(sub.mean())
        if fill < 0.35:
            continue
        # near a label?
        near, dist, side = _nearest_label((x, y, bw, bh), labels)
        # terrain fill would be large; these are compact
        typ = "badge"
        hits.append(dict(
            kind=typ, x=int(x), y=int(y), w=int(bw), h=int(bh),
            pct_h=round(pct_h, 2), aspect=round(ar, 2),
            peaks=peaks, stripe=round(stripe, 3), fill=round(fill, 2),
            near_label=near, label_dist_px=dist, label_side=side,
        ))
    return hits


def detect_flag_fills(bgr: np.ndarray, cap_y):
    """Large saturated flag-textured country fills on the terrain."""
    h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    sat, val, hue = hsv[:, :, 1], hsv[:, :, 2], hsv[:, :, 0]
    # GGT terrain is muted (sat typically low). Flag fills are unusually saturated
    # over a country-sized irregular region.
    hot = (sat > 90) & (val > 40) & (val < 230)
    hot[: int(h * 0.06)] = False
    hot[int(cap_y):] = False
    hot = cv2.morphologyEx(hot.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    hot = cv2.morphologyEx(hot, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(hot, connectivity=8)
    hits = []
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        frac = area / (h * w)
        if frac < 0.035 or frac > 0.55:
            continue
        # irregular (not a rectangle badge)
        sub = hot[y:y + bh, x:x + bw] > 0
        fill = float(sub.mean())
        if fill > 0.88 and 1.2 < (bw / max(1, bh)) < 2.4 and bh < 0.12 * h:
            continue  # that's a badge
        patch = hsv[y:y + bh, x:x + bw]
        ms = sub & (patch[:, :, 1] > 70)
        if ms.mean() < 0.2:
            continue
        hues = patch[:, :, 0][ms]
        hist, _ = np.histogram(hues, bins=12, range=(0, 180))
        peaks = int((hist > 0.10 * hist.sum()).sum()) if hist.sum() else 0
        if peaks < 2 and _stripe_score(patch) < 0.15:
            continue
        hits.append(dict(
            kind="terrain_fill", x=int(x), y=int(y), w=int(bw), h=int(bh),
            area_frac=round(frac, 4), peaks=peaks, fill=round(fill, 2),
            pct_h=round(100.0 * bh / h, 2),
        ))
    return hits


def _stripe_score(hsv_patch: np.ndarray) -> float:
    """0-1 score for horizontal or vertical banded hues."""
    if hsv_patch.size == 0:
        return 0.0
    h = hsv_patch[:, :, 0].astype(np.float32)
    s = hsv_patch[:, :, 1] > 50
    if s.mean() < 0.15:
        return 0.0
    # row-mean hue vs col-mean hue variance
    hm = np.where(s, h, np.nan)
    row = np.nanmean(hm, axis=1)
    col = np.nanmean(hm, axis=0)
    row = row[np.isfinite(row)]
    col = col[np.isfinite(col)]
    if row.size < 4 or col.size < 4:
        return 0.0
    return float(max(np.std(row), np.std(col)) / 40.0)


def detect_insets(bgr: np.ndarray, cap_y):
    """Magnifier / inset windows: a framed rectangle or circle, mid size."""
    h, w = bgr.shape[:2]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 60, 160)
    edges[int(cap_y):] = 0
    edges[: int(h * 0.05)] = 0
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    hits = []
    for c in contours:
        area = cv2.contourArea(c)
        if area < 0.02 * h * w or area > 0.45 * h * w:
            continue
        peri = cv2.arcLength(c, True)
        approx = cv2.approxPolyDP(c, 0.03 * peri, True)
        x, y, bw, bh = cv2.boundingRect(c)
        if bh < 0.12 * h or bw < 0.18 * w:
            continue
        # circularity or rectangularity
        circ = 4 * np.pi * area / max(1, peri ** 2)
        rect = area / max(1, bw * bh)
        shape = "circle" if circ > 0.65 else ("rect" if len(approx) in (4, 5, 6) and rect > 0.7 else None)
        if not shape:
            continue
        # a real inset usually has a bright or dark continuous border
        hits.append(dict(
            kind="inset_" + shape, x=int(x), y=int(y), w=int(bw), h=int(bh),
            area_frac=round(area / (h * w), 3), circ=round(float(circ), 2),
            pct_h=round(100.0 * bh / h, 2),
        ))
    return hits


def detect_pins(bgr, labels):
    """Small circular/teardrop markers near labels (not 3D photo tacks necessarily)."""
    h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    # bright yellow or red/white compact blobs
    yellow = (hsv[:, :, 0] > 15) & (hsv[:, :, 0] < 40) & (hsv[:, :, 1] > 80) & (hsv[:, :, 2] > 160)
    red = ((hsv[:, :, 0] < 10) | (hsv[:, :, 0] > 170)) & (hsv[:, :, 1] > 80) & (hsv[:, :, 2] > 80)
    white = (hsv[:, :, 2] > 210) & (hsv[:, :, 1] < 40)
    m = (yellow | red | white).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    hits = []
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        if area < 12 or area > 900:
            continue
        ar = bw / max(1, bh)
        pct = 100.0 * max(bw, bh) / h
        if not (0.3 < ar < 2.2 and 0.4 <= pct <= 3.5):
            continue
        fill = area / max(1, bw * bh)
        if fill < 0.35:
            continue
        near, dist, side = _nearest_label((x, y, bw, bh), labels)
        if dist is not None and dist > 0.12 * h:
            continue
        hits.append(dict(
            kind="pin_or_dot", x=int(x), y=int(y), w=int(bw), h=int(bh),
            pct_h=round(pct, 2), near_label=near, label_dist_px=dist, label_side=side,
        ))
    return hits


def detect_wake_ships(bgr, cap_y):
    """Elongated bright foam patches on dark ocean — possible Kelvin wakes + hulls."""
    h, w = bgr.shape[:2]
    b, g, r = bgr[:, :, 0], bgr[:, :, 1], bgr[:, :, 2]
    ocean = (b.astype(int) + 15 > r.astype(int)) & (b > 55) & (b < 160) & (r < 90)
    ocean[: int(h * 0.05)] = False
    ocean[int(cap_y):] = False
    if ocean.mean() < 0.04:
        return []
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    # bright foam on ocean
    foam = ocean & (gray > 150)
    foam = cv2.morphologyEx(foam.astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(foam, connectivity=8)
    hits = []
    for i in range(1, n):
        x, y, bw, bh, area = st[i]
        if area < 25 or area > 0.05 * h * w:
            continue
        ar = max(bw, bh) / max(1, min(bw, bh))
        if ar < 1.6:
            continue
        hits.append(dict(
            kind="wake_or_foam", x=int(x), y=int(y), w=int(bw), h=int(bh),
            area=int(area), aspect=round(ar, 2), pct_h=round(100.0 * max(bh, bw) / h, 2),
        ))
    return hits


def _nearest_label(box, labels):
    x, y, bw, bh = box
    cx, cy = x + bw / 2, y + bh / 2
    best = None
    for lb in labels:
        # skip caption-like (low on frame) later by caller
        lx, ly = lb["x"] + lb["w"] / 2, lb["y"] + lb["h"] / 2
        # gap (not center distance): edge-to-edge
        dx = 0 if (x <= lb["x"] + lb["w"] and lb["x"] <= x + bw) else min(abs((x + bw) - lb["x"]), abs((lb["x"] + lb["w"]) - x))
        dy = 0 if (y <= lb["y"] + lb["h"] and lb["y"] <= y + bh) else min(abs((y + bh) - lb["y"]), abs((lb["y"] + lb["h"]) - y))
        dist = float(np.hypot(dx, dy) if (dx or dy) else 0.0)
        # side
        if abs(cx - lx) >= abs(cy - ly):
            side = "left" if cx < lx else "right"
        else:
            side = "above" if cy < ly else "below"
        if best is None or dist < best[1]:
            best = (True, dist, side)
    if best is None:
        return False, None, None
    return True, round(best[1], 1), best[2]


def detect_callout_zoom(prev, cur, interval_s):
    """Very rough: a local region grew a lot vs the rest of the frame (inset/zoom)."""
    if prev is None or prev.shape != cur.shape:
        return None
    # global motion magnitude vs a sharp new high-freq patch appearing
    return None  # filled later if inset detector + temporal: new inset appears


def analyze_video(rec, interval_s=1.0):
    path = Path(rec["path"])
    frames, dur = sample_frames(path, interval_s=interval_s, max_w=540)
    if not frames:
        return dict(id=rec["id"], error="no_frames")
    H = frames[0][1].shape[0]
    W = frames[0][1].shape[1]
    cap_y = int(0.70 * H)
    tallies = dict(badge=0, terrain_fill=0, inset=0, pin_or_dot=0, wake_or_foam=0,
                   frames=len(frames), frames_with_badge=0, frames_with_fill=0,
                   frames_with_inset=0, frames_with_pin=0, frames_with_wake=0,
                   frames_with_label=0)
    badge_pcts, badge_sides, badge_dists = [], [], []
    pin_pcts, fill_fracs = [], []
    hits_out = []
    atlas_idx = [int(round(len(frames) * f)) for f in (0.08, 0.25, 0.42, 0.58, 0.75, 0.90)]
    atlas_idx = [min(max(i, 0), len(frames) - 1) for i in atlas_idx]
    atlas_frames = []
    for i, (t, bgr) in enumerate(frames):
        tm = text_mask(bgr)
        # drop caption-band labels from "map labels"
        labels = [b for b in label_boxes(tm, frame_h=H) if b["y"] + b["h"] < cap_y and b["y"] > 0.05 * H]
        if labels:
            tallies["frames_with_label"] += 1
        badges = detect_flag_badges(bgr, labels, cap_y)
        fills = detect_flag_fills(bgr, cap_y)
        insets = detect_insets(bgr, cap_y)
        pins = detect_pins(bgr, labels)
        wakes = detect_wake_ships(bgr, cap_y)
        if badges:
            tallies["frames_with_badge"] += 1
            tallies["badge"] += len(badges)
            for b in badges:
                badge_pcts.append(b["pct_h"])
                if b.get("label_side"):
                    badge_sides.append(b["label_side"])
                if b.get("label_dist_px") is not None:
                    badge_dists.append(b["label_dist_px"])
        if fills:
            tallies["frames_with_fill"] += 1
            tallies["terrain_fill"] += len(fills)
            fill_fracs.extend(f["area_frac"] for f in fills)
        if insets:
            tallies["frames_with_inset"] += 1
            tallies["inset"] += len(insets)
        if pins:
            tallies["frames_with_pin"] += 1
            tallies["pin_or_dot"] += len(pins)
            pin_pcts.extend(p["pct_h"] for p in pins)
        if wakes:
            tallies["frames_with_wake"] += 1
            tallies["wake_or_foam"] += len(wakes)
        interesting = badges or fills or insets or (wakes and len(wakes) >= 1)
        if interesting or i in atlas_idx:
            vis = bgr.copy()
            def box(items, col):
                for it in items:
                    cv2.rectangle(vis, (it["x"], it["y"]), (it["x"] + it["w"], it["y"] + it["h"]), col, 2)
            box(labels, (255, 255, 255))
            box(badges, (0, 180, 255))
            box(fills, (0, 0, 255))
            box(insets, (255, 0, 255))
            box(pins, (0, 255, 255))
            box(wakes, (255, 180, 0))
            if interesting:
                hit_path = OUT / "hits" / rec["id"] / f"t{t:.0f}.jpg"
                hit_path.parent.mkdir(parents=True, exist_ok=True)
                cv2.imwrite(str(hit_path), vis, [int(cv2.IMWRITE_JPEG_QUALITY), 88])
                hits_out.append(dict(
                    t=round(t, 2), path=str(hit_path),
                    badges=badges, fills=fills, insets=insets, pins=pins, wakes=wakes,
                ))
            if i in atlas_idx:
                atlas_frames.append((t, vis))
    n = max(1, tallies["frames"])
    def pct(k):
        return round(100.0 * tallies[k] / n, 1)
    summary = dict(
        id=rec["id"], title=rec["title"], theme=rec["theme"], path=rec["path"],
        dur_s=round(dur, 2), n_frames=n, interval_s=interval_s,
        frame_wh=[W, H],
        frac_frames_badge_pct=pct("frames_with_badge"),
        frac_frames_fill_pct=pct("frames_with_fill"),
        frac_frames_inset_pct=pct("frames_with_inset"),
        frac_frames_pin_pct=pct("frames_with_pin"),
        frac_frames_wake_pct=pct("frames_with_wake"),
        frac_frames_label_pct=pct("frames_with_label"),
        counts=tallies,
        badge_pct_h= _stats(badge_pcts),
        badge_label_dist_px= _stats(badge_dists),
        badge_sides={s: badge_sides.count(s) for s in sorted(set(badge_sides))},
        pin_pct_h=_stats(pin_pcts),
        fill_area_frac=_stats(fill_fracs),
        n_hit_frames=len(hits_out),
    )
    # atlas row
    if atlas_frames:
        cell_w, cell_h = atlas_frames[0][1].shape[1], atlas_frames[0][1].shape[0]
        row = np.zeros((cell_h, cell_w * len(atlas_frames), 3), np.uint8)
        for j, (t, fr) in enumerate(atlas_frames):
            row[:, j * cell_w:(j + 1) * cell_w] = fr
            cv2.putText(row, f"{rec['id']} t={t:.0f}s", (j * cell_w + 8, 22),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        atlas_path = OUT / "atlas" / f"{rec['id']}.jpg"
        atlas_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(atlas_path), row, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        summary["atlas"] = str(atlas_path)
    summary["hits"] = hits_out[:12]  # keep json smaller; files are on disk
    return summary


def _stats(xs):
    if not xs:
        return None
    a = np.array(xs, dtype=np.float32)
    return dict(n=int(a.size), median=round(float(np.median(a)), 2),
                p10=round(float(np.quantile(a, 0.10)), 2),
                p90=round(float(np.quantile(a, 0.90)), 2))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    recs = json.loads(REF_LIST.read_text())
    # 16 most complete / first 16 in the list (already GGT preset order, high-view first)
    chosen = recs[:TARGET_N] if len(recs) >= TARGET_N else recs
    print(f"measuring {len(chosen)} of {len(recs)} local GGT refs, interval=1.0s")
    results = []
    for i, rec in enumerate(chosen, 1):
        print(f"[{i}/{len(chosen)}] {rec['id']} ...", flush=True)
        try:
            s = analyze_video(rec, interval_s=1.0)
        except Exception as e:
            s = dict(id=rec["id"], error=str(e))
            print("  ERROR", e)
        results.append(s)
        if "error" not in s:
            print(f"  badge={s['frac_frames_badge_pct']}% fill={s['frac_frames_fill_pct']}% "
                  f"inset={s['frac_frames_inset_pct']}% pin={s['frac_frames_pin_pct']}% "
                  f"wake={s['frac_frames_wake_pct']}% label={s['frac_frames_label_pct']}%")
    outp = OUT / "ggt_flag_callout_measure.json"
    # corpus summary
    ok = [r for r in results if "error" not in r]
    def mean_frac(key):
        return round(float(np.mean([r[key] for r in ok])), 2) if ok else 0
    n_any_badge = sum(1 for r in ok if r["frac_frames_badge_pct"] >= 3)
    n_any_fill = sum(1 for r in ok if r["frac_frames_fill_pct"] >= 3)
    n_any_inset = sum(1 for r in ok if r["frac_frames_inset_pct"] >= 2)
    n_any_pin = sum(1 for r in ok if r["frac_frames_pin_pct"] >= 5)
    n_any_wake = sum(1 for r in ok if r["frac_frames_wake_pct"] >= 3)
    corpus = dict(
        n_videos=len(ok), n_listed=len(recs), target_n=TARGET_N,
        videos_with_badge_ge3pct=n_any_badge,
        videos_with_fill_ge3pct=n_any_fill,
        videos_with_inset_ge2pct=n_any_inset,
        videos_with_pin_ge5pct=n_any_pin,
        videos_with_wake_ge3pct=n_any_wake,
        mean_frac_frames_badge_pct=mean_frac("frac_frames_badge_pct"),
        mean_frac_frames_fill_pct=mean_frac("frac_frames_fill_pct"),
        mean_frac_frames_inset_pct=mean_frac("frac_frames_inset_pct"),
        mean_frac_frames_pin_pct=mean_frac("frac_frames_pin_pct"),
        mean_frac_frames_wake_pct=mean_frac("frac_frames_wake_pct"),
    )
    payload = dict(corpus=corpus, videos=results)
    outp.write_text(json.dumps(payload, indent=2, ensure_ascii=False))
    print("WROTE", outp)
    print("CORPUS", json.dumps(corpus, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
