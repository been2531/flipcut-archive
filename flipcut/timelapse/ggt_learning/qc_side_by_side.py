#!/usr/bin/env python3
"""Deterministic 1:1 Side-by-Side Visual QC Contact Sheet Generator (no AI).

Picks top-viewed GeoGlobeTales reference shorts, extracts keyframes at matching beats,
pairs each reference frame beside our rendered frame, computes objective pixel/palette/
composition/relief diffs against geoglobetales_presets.json qc_thresholds, and outputs:
  1) A 1:1 visual comparison contact sheet PNG
  2) A JSON QC metrics & PASS/WARN/FAIL report

Supports:
  - Comparing a rendered MP4 (--render-video) against top-N reference shorts (--top-n)
  - Comparing a folder of rendered beat stills (--render-stills-dir, e.g. t_03.00.png or
    explicit --render-frames f1,f2,f3 --times 3.0,7.0,12.5) against a reference MP4 (--ref-id or --top-n)
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggt_env as GE  # noqa: E402

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

REPO_ROOT = Path(__file__).resolve().parents[3]
META_168_DEFAULT = REPO_ROOT / "flipcut" / "research" / "ggt_recent_analysis" / "meta_all168_full.json"
PRESETS_DEFAULT = Path(__file__).resolve().parent / "geoglobetales_presets.json"
REF_DIR_DEFAULT = GE.ref_dir() or Path("/workspace/research/ggt_refs")


def load_font(size: int) -> ImageFont.ImageFont:
    for fp in (
        GE.font_path("sans_bold") or "", GE.font_path("sans") or "", GE.font_path("inter") or "",
    ):
        if Path(fp).is_file():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def ffprobe_dur(mp4: Path) -> float:
    out = subprocess.check_output(
        [GE.ffprobe(), "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(mp4)],
        text=True, timeout=15,
    ).strip()
    return float(out or 0.0)


def extract_frame_ffmpeg(mp4: Path, t_s: float, out_w: int = 540, out_h: int = 960) -> Image.Image:
    cmd = [
        GE.ffmpeg(), "-nostdin", "-v", "error",
        "-ss", f"{max(0.0, t_s):.3f}", "-i", str(mp4),
        "-frames:v", "1",
        "-vf", f"scale={out_w}:{out_h}:force_original_aspect_ratio=decrease,pad={out_w}:{out_h}:(ow-iw)/2:(oh-ih)/2:color=101014",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    raw = subprocess.check_output(cmd, timeout=25)
    need = out_w * out_h * 3
    if len(raw) < need:
        raise RuntimeError(f"Failed extracting frame at {t_s:.2f}s from {mp4}")
    arr = np.frombuffer(raw[:need], dtype=np.uint8).reshape((out_h, out_w, 3))
    return Image.fromarray(arr, mode="RGB")


def fit_frame(im: Image.Image, out_w: int = 540, out_h: int = 960) -> Image.Image:
    im = im.convert("RGB")
    if im.size == (out_w, out_h):
        return im
    return im.resize((out_w, out_h), Image.Resampling.LANCZOS)



def _text_mask(bgr: np.ndarray) -> np.ndarray:
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    s_ch, v_ch = hsv[:, :, 1], hsv[:, :, 2]
    h_ch = hsv[:, :, 0]
    bright = ((v_ch >= 210) & (s_ch <= 60)) | ((v_ch >= 190) & (s_ch >= 110) & (h_ch >= 12) & (h_ch <= 38))
    # typography always sits on a dark stroke / shadow / box within a few px; sunlit terrain does not
    dark = (cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY) < 75).astype(np.uint8)
    near_dark = cv2.dilate(dark, np.ones((9, 9), np.uint8)) > 0
    raw = (bright & near_dark).astype(np.uint8) * 255
    n, lab, st, _ = cv2.connectedComponentsWithStats(raw)
    keep = np.zeros_like(raw)
    for i in range(1, n):
        x, y, w, hgt, area = st[i]
        if area < 25 or hgt < 6:
            continue
        extent = area / max(1, w * hgt)
        if extent < 0.06:
            continue
        keep[lab == i] = 255
    return keep


def _dark_plate_hits(bgr: np.ndarray, text: np.ndarray, k: float) -> list[dict]:
    """Filled dark plate behind typography, whether or not it carries a bright outline.

    The outline-driven pass below needs a bright frame around the text, so a plain dark
    rounded rectangle (the '12% GLOBAL TRADE' badge drawn without the accent outline)
    slipped through: 0 hits on qc_fixtures.draw_old_badge(outline=False).

    This pass measures *four* strips just outside the glyph box: text on a filled plate has
    flat dark plate on every side (>=6px), text drawn with a stroke/shadow has map on every
    side. A plate also has to be darker than a ring further out, so a caption sitting on
    genuinely dark water (GGT does that) is not mistaken for a box.

    Measured on tests/qc_fixtures.py: flags all five badge/pill cases (including the
    outline-less and the semi-transparent pill) and none of the stroked/clean frames.
    """
    H, W = bgr.shape[:2]
    # HSV value (max channel), not luma: GGT's forbidden plates are neutral-dark (V < 95)
    # while dark sea is bright enough in V (128+) that luma alone cannot tell them apart
    # (measured: stroked white text on the fixture's dark ocean false-positived on luma).
    val = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)[:, :, 2].astype(np.float32)
    map_med = float(np.median(val[int(H * 0.12):int(H * 0.66), :]))
    pad = max(5, int(round(7 * k)))
    bw = max(2, int(round(3 * k)))
    ow = max(4, int(round(6 * k)))

    def strip_stats(y0, y1, x0, x1):
        y0, y1, x0, x1 = max(0, y0), min(H, y1), max(0, x0), min(W, x1)
        if y1 - y0 < 1 or x1 - x0 < 1:
            return None
        v = val[y0:y1, x0:x1].ravel()
        return float(np.median(v)), float(np.std(v))

    # Loose ink (V >= 180) rather than _text_mask: that mask is tuned for stroked display
    # type and drops small/thin glyph runs (measured: 0 px on the outline-less badge whose
    # two text lines are only 108 bright pixels in total).
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    ink = (((hsv[:, :, 2] >= 205) & (hsv[:, :, 1] <= 60)) |      # white display type
           ((hsv[:, :, 2] >= 200) & (hsv[:, :, 1] >= 130))).astype(np.uint8)  # accent (yellow/red)
    n, lab, st, _ = cv2.connectedComponentsWithStats(
        cv2.dilate(ink * 255, np.ones((max(3, int(7 * k)), max(7, int(19 * k))), np.uint8)))
    hits: list[dict] = []
    for i in range(1, n):
        x, y, w, h, _ = st[i]
        if w < 30 * k or h < 12 * k:
            continue
        ys, xs = np.where((ink[y:y + h, x:x + w] > 0))
        if ys.size < 40 * k * k:
            continue
        tx0, ty0 = x + int(xs.min()), y + int(ys.min())
        tx1, ty1 = x + int(xs.max()) + 1, y + int(ys.max()) + 1
        inner = {
            "top": strip_stats(ty0 - pad - bw, ty0 - pad, tx0, tx1),
            "bottom": strip_stats(ty1 + pad, ty1 + pad + bw, tx0, tx1),
            "left": strip_stats(ty0, ty1, tx0 - pad - bw, tx0 - pad),
            "right": strip_stats(ty0, ty1, tx1 + pad, tx1 + pad + bw),
        }
        if any(v is None for v in inner.values()):
            continue
        meds = [v[0] for v in inner.values()]
        stds = [v[1] for v in inner.values()]
        # A tight plate can leave one side of the glyph box nearly flush (the fixture's
        # outline-less badge sits 2px off its own bottom edge), so require 3 of 4 sides.
        dark_sides = [v[0] <= 95.0 and v[1] <= 30.0 for v in inner.values()]
        if sum(dark_sides) < 3:
            continue
        if max(m for m, ok in zip(meds, dark_sides) if ok) > 95.0:
            continue
        outer = {
            "top": strip_stats(ty0 - pad - bw - ow, ty0 - pad - bw, tx0, tx1),
            "bottom": strip_stats(ty1 + pad + bw, ty1 + pad + bw + ow, tx0, tx1),
            "left": strip_stats(ty0, ty1, tx0 - pad - bw - ow, tx0 - pad - bw),
            "right": strip_stats(ty0, ty1, tx1 + pad + bw, tx1 + pad + bw + ow),
        }
        om = [v[0] for v in outer.values() if v is not None]
        if not om:
            continue
        plate_med = float(np.median([m for m, ok in zip(meds, dark_sides) if ok]))
        brighter = sum(1 for v in om if v >= plate_med + 12.0)
        if brighter < 2 and map_med - plate_med < 20.0:
            continue
        hits.append({
            "kind": "filled_box_no_outline",
            "bbox": [int(tx0 - pad), int(ty0 - pad), int((tx1 - tx0) + 2 * pad), int((ty1 - ty0) + 2 * pad)],
            "text_bbox": [int(tx0), int(ty0), int(tx1 - tx0), int(ty1 - ty0)],
            "plate_median": round(plate_med, 1), "plate_std": round(max(stds), 2),
            "outside_median": round(max(om), 1), "delta": round(max(om) - plate_med, 1),
            "margins_px": [int(pad)] * 4, "neutral_dark": True,
        })
    return hits


def detect_dark_text_boxes(bgr: np.ndarray, scale_to_1080: float | None = None) -> list[dict]:
    """FAIL if a filled dark rectangle / pill sits behind typography (GGT never does this).

    v2 (t177u review): the v1 test (12px-pad background stats) missed real badges because the
    pad reached past the pill into the map and a bright outline joined the text. v2 grows a
    *region*: pixels darker than (surrounding map median - 10, capped at 90) plus the text/outline
    pixels, keeps the connected region that holds the text, and calls it a box when that region
      - is bounded (does not touch the search window = text bbox + 2.2x margin),
      - extends >= 5px (1080 grid) beyond the text ink on all four sides,
      - is solid: >= 82% of its bounding rectangle is filled (rect/pill), and
      - its non-text pixels are flat (std <= 26) and darker than the outside ring by >= 12.
    Stroke+shadow typography fails the "all four sides" and "solid" tests, so it passes.
    """
    H, W = bgr.shape[:2]
    k = scale_to_1080 if scale_to_1080 else W / 1080.0
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hsv_all = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    sat = hsv_all[:, :, 1].astype(np.float32)
    val = hsv_all[:, :, 2].astype(np.float32)
    text = _text_mask(bgr)
    clus = cv2.dilate(text, np.ones((max(3, int(14 * k)), max(5, int(30 * k))), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(clus)
    hits = []
    # Floor of 4px (not 2) so downscaled stroke typography cannot look like a
    # 2px "filled box". At 360x640 / 540x960, a GGT stroke halo collapses to
    # ~2px on all sides (v5 '30 km' at t=45.38 was a false positive). Real
    # pills still have >=6px margins at 360 and >=9px at 540.
    min_m = max(4, int(round(5 * k)))
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if w < 30 * k or h < 12 * k:
            continue
        ys, xs = np.where(text[y:y + h, x:x + w] > 0)
        if ys.size < 40 * k * k:
            continue
        tx0, ty0, tx1, ty1 = x + xs.min(), y + ys.min(), x + xs.max() + 1, y + ys.max() + 1
        mx, my = int(max(24 * k, (tx1 - tx0) * 0.6)), int(max(24 * k, (ty1 - ty0) * 1.2))
        X0, Y0, X1, Y1 = max(0, tx0 - mx), max(0, ty0 - my), min(W, tx1 + mx), min(H, ty1 + my)
        win = gray[Y0:Y1, X0:X1]
        border = np.concatenate([win[:3].ravel(), win[-3:].ravel(), win[:, :3].ravel(), win[:, -3:].ravel()])
        out_med = float(np.median(border))
        thr = min(90.0, out_med - 10.0)
        if thr <= 8:
            continue
        twin = text[Y0:Y1, X0:X1] > 0
        cand = ((win < thr) | cv2.dilate(twin.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)).astype(np.uint8)
        cand = cv2.morphologyEx(cand, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
        cn, clab, cst, _ = cv2.connectedComponentsWithStats(cand)
        cy, cx = (ty0 + ty1) // 2 - Y0, (tx0 + tx1) // 2 - X0
        # region holding most text pixels
        ids, cnt = np.unique(clab[twin], return_counts=True)
        ids, cnt = ids[ids > 0], cnt[ids > 0]
        if ids.size == 0:
            continue
        r = int(ids[np.argmax(cnt)])
        bx, by, bw, bh, barea = cst[r]
        # (B) outlined badge: a bright frame encloses the text, so the text-pixel bbox *is* the
        # box edge. Look for solid dark fill inside it that survives a 13px erosion (strokes and
        # drop shadows are <= ~10px wide on the 1080 grid; badge fill around glyphs is wider).
        ix0, iy0, ix1, iy1 = tx0 - X0, ty0 - Y0, tx1 - X0, ty1 - Y0
        inner = win[iy0:iy1, ix0:ix1]
        dark_flat = ((inner < thr) & ~cv2.dilate(twin[iy0:iy1, ix0:ix1].astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)).astype(np.uint8)
        ek = max(5, int(round(13 * k))) | 1
        er = cv2.erode(dark_flat, np.ones((ek, ek), np.uint8))
        er_frac = float(er.mean())
        tin = twin[iy0:iy1, ix0:ix1]
        bandw = max(2, int(round(5 * k)))
        edge_cov = [
            float(tin[:bandw].any(axis=0).mean()), float(tin[-bandw:].any(axis=0).mean()),
            float(tin[:, :bandw].any(axis=1).mean()), float(tin[:, -bandw:].any(axis=1).mean()),
        ]
        framed = sum(c >= 0.75 for c in edge_cov) >= 3
        big_enough = (tx1 - tx0) >= 60 * k and (ty1 - ty0) >= 30 * k
        if framed and big_enough and er_frac >= 0.05 and dark_flat.sum() > 0:
            fill = inner[dark_flat > 0]
            if float(np.std(fill)) <= 26 and out_med - float(np.median(fill)) >= 12:
                fsat = float(np.median(sat[Y0 + iy0:Y0 + iy1, X0 + ix0:X0 + ix1][dark_flat > 0]))
                fval = float(np.median(val[Y0 + iy0:Y0 + iy1, X0 + ix0:X0 + ix1][dark_flat > 0]))
                hits.append({"fill_sat": round(fsat, 1), "fill_v": round(fval, 1), "neutral_dark": bool(fval < 95),
                    "bbox": [int(tx0), int(ty0), int(tx1 - tx0), int(ty1 - ty0)], "kind": "outlined_or_tight_box",
                    "eroded_dark_frac": round(er_frac, 3), "frame_edge_cov": [round(c, 2) for c in edge_cov], "bg_median": round(float(np.median(fill)), 1),
                    "bg_std": round(float(np.std(fill)), 2), "outside_median": round(out_med, 1),
                })
                continue
        touches = bx <= 0 or by <= 0 or bx + bw >= (X1 - X0) or by + bh >= (Y1 - Y0)
        if touches:
            continue
        m_l, m_t = (tx0 - X0) - bx, (ty0 - Y0) - by
        m_r, m_b = (bx + bw) - (tx1 - X0), (by + bh) - (ty1 - Y0)
        if min(m_l, m_t, m_r, m_b) < min_m:
            continue
        solid = barea / max(1, bw * bh)
        reg = clab[by:by + bh, bx:bx + bw] == r
        nontext = reg & ~twin[by:by + bh, bx:bx + bw] & (win[by:by + bh, bx:bx + bw] < thr)
        if nontext.sum() < 60 * k * k:
            continue
        bg = win[by:by + bh, bx:bx + bw][nontext]
        bg_med, bg_std = float(np.median(bg)), float(np.std(bg))
        if solid >= 0.82 and bg_std <= 26 and (out_med - bg_med) >= 12:
            fsat = float(np.median(sat[Y0:Y1, X0:X1][by:by + bh, bx:bx + bw][nontext]))
            fval = float(np.median(val[Y0:Y1, X0:X1][by:by + bh, bx:bx + bw][nontext]))
            hits.append({
                # "dark" = max-channel value < 95 (black / translucent-black plate). GGT's own tinted
                # label tags (e.g. dark-red 'USSR', V~150) are reported as tinted, not failed.
                "fill_sat": round(fsat, 1), "fill_v": round(fval, 1), "neutral_dark": bool(fval < 95),
                "bbox": [int(X0 + bx), int(Y0 + by), int(bw), int(bh)], "kind": "filled_box",
                "text_bbox": [int(tx0), int(ty0), int(tx1 - tx0), int(ty1 - ty0)],
                "solidity": round(float(solid), 3), "margins_px": [int(m_l), int(m_t), int(m_r), int(m_b)],
                "bg_median": round(bg_med, 1), "bg_std": round(bg_std, 2),
                "outside_median": round(out_med, 1), "delta": round(out_med - bg_med, 1),
            })
    for h in _dark_plate_hits(bgr, text, k):
        bx0, by0, bw0, bh0 = h["bbox"]
        dup = False
        for e in hits:
            ex, ey, ew, eh = e["bbox"]
            ix = max(0, min(bx0 + bw0, ex + ew) - max(bx0, ex))
            iy = max(0, min(by0 + bh0, ey + eh) - max(by0, ey))
            inter = ix * iy
            if inter / max(1, bw0 * bh0 + ew * eh - inter) > 0.35:
                dup = True
                break
        if not dup:
            hits.append(h)
    return hits


def measure_frame(im: Image.Image) -> dict:
    rgb = np.asarray(im, dtype=np.uint8)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    H, W = rgb.shape[:2]
    h_ch = hsv[:, :, 0].astype(np.int32)
    s_ch = hsv[:, :, 1].astype(np.int32)
    v_ch = hsv[:, :, 2].astype(np.int32)

    ocean_m = (h_ch >= 82) & (h_ch <= 118) & (s_ch >= 45) & (v_ch >= 20) & (v_ch <= 215)
    land_m = (h_ch >= 12) & (h_ch <= 75) & (s_ch >= 18) & (v_ch >= 40) & (v_ch <= 230)
    ocean_rgb = np.median(rgb[ocean_m], axis=0).tolist() if np.sum(ocean_m) > 80 else None
    land_rgb = np.median(rgb[land_m], axis=0).tolist() if np.sum(land_m) > 80 else None

    sat_hi = float(np.mean((s_ch >= 140) & (v_ch >= 100)))
    bright = (v_ch > 210) & (s_ch < 45)
    top_ink = float(np.mean(bright[: int(H * 0.14), :]))
    cap_ink = float(np.mean(bright[int(H * 0.66) : int(H * 0.82), :]))

    gray_map = cv2.cvtColor(bgr[int(H * 0.12) : int(H * 0.66), :], cv2.COLOR_BGR2GRAY)
    relief_lap_std = float(np.std(cv2.Laplacian(gray_map, cv2.CV_32F)))
    luma_med = float(np.median(v_ch[int(H * 0.12) : int(H * 0.66), :]))

    all_boxes = detect_dark_text_boxes(bgr)
    boxes = [b for b in all_boxes if b.get("neutral_dark")]
    return {
        "filled_dark_text_boxes": len(boxes),
        "filled_dark_text_box_regions": boxes,
        # tinted label plates (e.g. GGT's dark-red 'USSR' tag) are GGT-legit: reported, not failed
        "tinted_label_boxes": len(all_boxes) - len(boxes),
        "ocean_frac": round(float(np.mean(ocean_m)), 4),
        "land_frac": round(float(np.mean(land_m)), 4),
        "ocean_rgb": [int(round(x)) for x in ocean_rgb] if ocean_rgb else None,
        "land_rgb": [int(round(x)) for x in land_rgb] if land_rgb else None,
        "sat_hi_frac": round(sat_hi, 4),
        "top_header_ink": round(top_ink, 5),
        "caption_band_ink": round(cap_ink, 5),
        "relief_lap_std": round(relief_lap_std, 2),
        "map_luma_median": round(luma_med, 1),
    }


def compare_pair(ref_m: dict, ren_m: dict, qc_thr: dict) -> dict:
    flags = []
    ocean_dist = None
    if ref_m["ocean_rgb"] and ren_m["ocean_rgb"]:
        ocean_dist = round(float(np.linalg.norm(np.array(ref_m["ocean_rgb"]) - np.array(ren_m["ocean_rgb"]))), 1)
        if ocean_dist > 55.0:
            flags.append(f"ocean_rgb_dist={ocean_dist}>55")

    sat_cap = float((qc_thr.get("palette") or {}).get("sat_hi_frac_max", 0.32))
    if ren_m["sat_hi_frac"] > sat_cap:
        flags.append(f"sat_hi={ren_m['sat_hi_frac']:.3f}>{sat_cap:.3f}")

    top_cap = float((qc_thr.get("caption_and_labels") or {}).get("top_header_ink_max", 0.005))
    if ren_m["top_header_ink"] > max(0.015, top_cap):
        flags.append(f"top_header_clutter={ren_m['top_header_ink']:.4f}")

    if ren_m["caption_band_ink"] < 0.002:
        flags.append("missing_caption_band_ink")

    if ren_m["relief_lap_std"] < 8.0 and ref_m["relief_lap_std"] >= 12.0:
        flags.append(f"flat_2d_map(lap={ren_m['relief_lap_std']:.1f}<ref {ref_m['relief_lap_std']:.1f})")

    fail_flags = []
    n_boxes = int(ren_m.get("filled_dark_text_boxes") or 0)
    if n_boxes > 0:
        fail_flags.append(f"filled_dark_box_behind_text={n_boxes}")

    status = "PASS"
    if fail_flags:
        status = "FAIL"
    elif flags:
        status = "WARN" if len(flags) == 1 else "FAIL"

    return {
        "status": status,
        "flags": fail_flags + flags,
        "ocean_rgb_dist": ocean_dist,
        "sat_hi_delta": round(ren_m["sat_hi_frac"] - ref_m["sat_hi_frac"], 4),
        "relief_lap_ratio": round(ren_m["relief_lap_std"] / max(1.0, ref_m["relief_lap_std"]), 3),
        "caption_ink_delta": round(ren_m["caption_band_ink"] - ref_m["caption_band_ink"], 5),
    }


def resolve_ref_mp4s(ref_dir: Path, meta_168: Path, ref_ids: list[str] | None, top_n: int) -> list[dict]:
    meta = json.loads(meta_168.read_text(encoding="utf-8"))
    by_id = {x["id"]: x for x in meta}
    found = []
    for p in sorted(ref_dir.rglob("*.mp4")):
        vid = next((v for v in by_id if v in p.name), None)
        if vid:
            found.append({"id": vid, "path": p, "views": int(by_id[vid].get("views") or 0), "title": by_id[vid].get("title", "")})
    if ref_ids:
        picked = [x for x in found if x["id"] in ref_ids]
        return picked
    found.sort(key=lambda x: -x["views"])
    return found[:top_n]


def find_still_for_time(stills_dir: Path, t_s: float) -> Path | None:
    files = sorted(list(stills_dir.glob("*.png")) + list(stills_dir.glob("*.jpg")))
    best = None
    best_d = 1e9
    for f in files:
        m = re.search(r"(\d+(?:\.\d+)?)", f.stem)
        if not m:
            continue
        ft = float(m.group(1))
        if abs(ft - t_s) < best_d:
            best_d = abs(ft - t_s)
            best = f
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--presets", type=Path, default=PRESETS_DEFAULT)
    ap.add_argument("--meta-168", type=Path, default=META_168_DEFAULT)
    ap.add_argument("--ref-dir", type=Path, default=REF_DIR_DEFAULT)
    ap.add_argument("--ref-id", action="append", default=None, help="Specific GGT video id(s)")
    ap.add_argument("--top-n", type=int, default=3, help="Pick top-N viewed local ref shorts when --ref-id omitted")
    ap.add_argument("--render-video", type=Path, default=None, help="Our rendered MP4 to compare")
    ap.add_argument("--render-stills-dir", type=Path, default=None, help="Folder of t_*.png stills to compare")
    ap.add_argument("--render-frames", nargs="*", default=None, help="Explicit list of render frame paths")
    ap.add_argument("--times", default="1.5,12.0,30.0,55.0", help="Beat timestamps in seconds when comparing stills/frames")
    ap.add_argument("--beat-fracs", default="0.02,0.18,0.45,0.78", help="Normalized beat fractions when comparing 2 videos")
    ap.add_argument("--cell-w", type=int, default=360)
    ap.add_argument("--cell-h", type=int, default=640)
    ap.add_argument("--out-sheet", type=Path, required=True)
    ap.add_argument("--out-json", type=Path, required=True)
    args = ap.parse_args()

    presets = json.loads(args.presets.read_text(encoding="utf-8"))
    qc_thr = presets.get("qc_thresholds", {})
    refs = resolve_ref_mp4s(args.ref_dir, args.meta_168, args.ref_id, args.top_n)
    if not refs:
        raise SystemExit(f"No matching reference MP4s found in {args.ref_dir}")

    cw, ch = args.cell_w, args.cell_h
    rows_meta = []
    pair_images = []  # (label_str, ref_img, ren_img, diff_dict)

    if args.render_frames:
        times = [float(x) for x in args.times.split(",") if x.strip()]
        ref = refs[0]
        for idx, fpath in enumerate(args.render_frames):
            t_s = times[idx] if idx < len(times) else times[-1]
            ref_im = extract_frame_ffmpeg(ref["path"], t_s, cw, ch)
            ren_im = fit_frame(Image.open(fpath), cw, ch)
            rm = measure_frame(ref_im)
            nm = measure_frame(ren_im)
            diff = compare_pair(rm, nm, qc_thr)
            label = f"Ref {ref['id']} ({ref['views']:,}v) @ {t_s:.2f}s  vs  {Path(fpath).name}"
            pair_images.append((label, ref_im, ren_im, diff))
            rows_meta.append({"label": label, "t_s": t_s, "ref_id": ref["id"], "render_frame": str(fpath), "ref_metrics": rm, "render_metrics": nm, "diff": diff})
    elif args.render_stills_dir:
        times = [float(x) for x in args.times.split(",") if x.strip()]
        ref = refs[0]
        for t_s in times:
            st = find_still_for_time(args.render_stills_dir, t_s)
            if not st:
                continue
            ref_im = extract_frame_ffmpeg(ref["path"], t_s, cw, ch)
            ren_im = fit_frame(Image.open(st), cw, ch)
            rm = measure_frame(ref_im)
            nm = measure_frame(ren_im)
            diff = compare_pair(rm, nm, qc_thr)
            label = f"Ref {ref['id']} ({ref['views']:,}v) @ {t_s:.2f}s  vs  {st.name}"
            pair_images.append((label, ref_im, ren_im, diff))
            rows_meta.append({"label": label, "t_s": t_s, "ref_id": ref["id"], "render_frame": str(st), "ref_metrics": rm, "render_metrics": nm, "diff": diff})
    elif args.render_video:
        ren_dur = ffprobe_dur(args.render_video)
        fracs = [float(x) for x in args.beat_fracs.split(",") if x.strip()]
        for ref in refs:
            ref_dur = ffprobe_dur(ref["path"])
            for fr in fracs:
                rt = max(0.2, min(ref_dur - 0.3, ref_dur * fr))
                nt = max(0.2, min(ren_dur - 0.3, ren_dur * fr))
                ref_im = extract_frame_ffmpeg(ref["path"], rt, cw, ch)
                ren_im = extract_frame_ffmpeg(args.render_video, nt, cw, ch)
                rm = measure_frame(ref_im)
                nm = measure_frame(ren_im)
                diff = compare_pair(rm, nm, qc_thr)
                label = f"Beat {int(fr*100)}% | Ref {ref['id']} ({ref['views']:,}v @{rt:.1f}s) vs Render @{nt:.1f}s"
                pair_images.append((label, ref_im, ren_im, diff))
                rows_meta.append({"label": label, "beat_frac": fr, "ref_id": ref["id"], "ref_t_s": round(rt, 2), "render_t_s": round(nt, 2), "ref_metrics": rm, "render_metrics": nm, "diff": diff})
    else:
        raise SystemExit("Provide one of --render-video, --render-stills-dir, or --render-frames")

    if not pair_images:
        raise SystemExit("No frame pairs generated")

    # Assemble 1:1 contact sheet: each row = [REF | RENDER | DIFF SUMMARY], 2 rows per band or vertical stack
    pad = 16
    hdr_h = 54
    row_hdr_h = 34
    info_w = 270
    row_w = cw * 2 + info_w + pad * 4
    total_h = hdr_h + len(pair_images) * (ch + row_hdr_h + pad) + pad

    sheet = Image.new("RGB", (row_w, total_h), (14, 15, 19))
    d = ImageDraw.Draw(sheet)
    f_title = load_font(20)
    f_sub = load_font(15)
    f_mono = load_font(14)

    n_pass = sum(1 for _, _, _, df in pair_images if df["status"] == "PASS")
    n_warn = sum(1 for _, _, _, df in pair_images if df["status"] == "WARN")
    n_fail = sum(1 for _, _, _, df in pair_images if df["status"] == "FAIL")
    d.text((pad, 14), f"FlipCut 1:1 Side-by-Side QC (No AI) | Pairs={len(pair_images)} PASS={n_pass} WARN={n_warn} FAIL={n_fail}", font=f_title, fill=(242, 236, 220))

    y = hdr_h
    for i, (label, ref_im, ren_im, diff) in enumerate(pair_images):
        st_color = (120, 235, 160) if diff["status"] == "PASS" else ((250, 210, 95) if diff["status"] == "WARN" else (245, 110, 110))
        d.text((pad, y + 6), f"[{diff['status']}] {label}", font=f_sub, fill=st_color)
        fy = y + row_hdr_h
        sheet.paste(ref_im, (pad, fy))
        sheet.paste(ren_im, (pad * 2 + cw, fy))

        # Overlay small tags
        d.rectangle((pad + 6, fy + 6, pad + 88, fy + 30), fill=(0, 0, 0))
        d.text((pad + 12, fy + 10), "REF 1:1", font=f_mono, fill=(255, 220, 120))
        rx = pad * 2 + cw
        d.rectangle((rx + 6, fy + 6, rx + 114, fy + 30), fill=(0, 0, 0))
        d.text((rx + 12, fy + 10), "OUR RENDER", font=f_mono, fill=(140, 235, 255))

        # Right side metrics box
        ix = pad * 3 + cw * 2
        rm = rows_meta[i]["ref_metrics"]
        nm = rows_meta[i]["render_metrics"]
        lines = [
            f"Status: {diff['status']}",
            f"Ocean RGB dist: {diff['ocean_rgb_dist']}",
            f"Ref ocean: {rm['ocean_rgb']}",
            f"Our ocean: {nm['ocean_rgb']}",
            f"SatHi ref/our: {rm['sat_hi_frac']:.3f}/{nm['sat_hi_frac']:.3f}",
            f"Relief lap ref/our: {rm['relief_lap_std']:.1f}/{nm['relief_lap_std']:.1f}",
            f"Relief ratio: {diff['relief_lap_ratio']}",
            f"Cap ink ref/our: {rm['caption_band_ink']:.4f}/{nm['caption_band_ink']:.4f}",
            f"Top ink ref/our: {rm['top_header_ink']:.4f}/{nm['top_header_ink']:.4f}",
            f"Dark text boxes ref/our: {rm.get('filled_dark_text_boxes', 0)}/{nm.get('filled_dark_text_boxes', 0)}",
            "",
            "Flags:",
        ] + ([f"- {fl}" for fl in diff["flags"]] or ["- none"])
        ty = fy + 8
        for ln in lines:
            d.text((ix, ty), ln, font=f_mono, fill=(225, 225, 230) if not ln.startswith("- ") or ln == "- none" else st_color)
            ty += 22

        y = fy + ch + pad

    args.out_sheet.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out_sheet)
    report = {
        "schema": "flipcut.side_by_side_qc/1.0",
        "summary": {"pairs": len(pair_images), "pass": n_pass, "warn": n_warn, "fail": n_fail},
        "pairs": rows_meta,
    }
    args.out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved 1:1 QC contact sheet: {args.out_sheet} (PASS={n_pass}, WARN={n_warn}, FAIL={n_fail})")


if __name__ == "__main__":
    main()
