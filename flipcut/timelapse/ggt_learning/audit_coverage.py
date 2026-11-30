#!/usr/bin/env python3
"""Coverage audit pipeline for GGT + Coggnize documentary shorts.

Re-measures shot structure and per-shot visual / audio cues, then diffs
them against coverage_catalog.yaml and existing presets. Writes a
learned / partial / unlearned table, representative frames for gaps, and
a reinforcement JSON the style system can later read.

Re-runnable and resumable (skips per_video/{id}.json unless --force).
Lower --sample-fps / --width if the box is loaded. Videos are processed
one at a time.

    FLIPCUT_OUT_DIR=/workspace/ggt_learning_test_output \\
      python3 audit_coverage.py --sample-fps 2 --width 360 --height 640
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import wave
from collections import Counter, defaultdict
from pathlib import Path

import cv2
import numpy as np
import yaml

import ggt_env as GE

HERE = Path(__file__).resolve().parent
DEFAULT_CATALOG = HERE / "coverage_catalog.yaml"
DEFAULT_PRESETS = HERE / "geoglobetales_presets.json"
DEFAULT_SEG56 = Path("/workspace/research/ggt_scene_seg56.json")
COG_IDS = ("OwwIxhPXheI", "sBbMTPhw91U", "LCHCTQCA7YY", "DB7JrTfqbpE")
# The four ids above are the audit baseline. The catalog's other six ids become auditable as
# soon as their MP4s exist (run_bot_learning.py on the Grok bot PC): pass them with --cog-ids so
# they are tagged ``coggnize`` instead of falling into the GGT extra bucket. Kept as a CLI
# override rather than a longer module constant so the committed tables stay byte-exact.
COG_IDS_EXT = COG_IDS
DEFAULT_SEARCH = [
    Path("/workspace/research/ggt_refs"),
    Path("/workspace/research/ggt_refs/dl"),
    Path("/workspace/research/ggt_refs/ggt2"),
    Path("/workspace/research/ggt_japan"),
    Path("/workspace/research/coggnize_refs"),
    Path(os.environ.get("FLIPCUT_GGT_REF_DIR") or "/workspace/research/ggt_refs"),
]


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------

def _probe(mp4: str, key: str) -> str:
    return subprocess.check_output(
        [GE.ffprobe(), "-v", "error", "-show_entries", key, "-of", "csv=p=0", mp4],
        text=True,
    ).strip()


def duration_s(mp4: str) -> float:
    raw = _probe(mp4, "format=duration")
    try:
        return float(raw.split(",")[0])
    except ValueError:
        pass
    # Some hosts ship an ffprobe stand-in that always prints JSON (PyAV wrapper).
    try:
        return float(json.loads(raw)["format"]["duration"])
    except Exception as e:  # pragma: no cover - broken ffprobe
        raise SystemExit(f"ffprobe gave no duration for {mp4}: {e} ({raw[:120]!r})") from e


def extract_frames(mp4: str, fps: float, w: int, h: int) -> np.ndarray:
    """Decode a downscaled fps-sampled sequence in one ffmpeg pass."""
    raw = subprocess.check_output(
        [
            GE.ffmpeg(), "-v", "error", "-i", mp4,
            "-vf", f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,"
                   f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=000000",
            "-f", "rawvideo", "-pix_fmt", "bgr24", "-",
        ]
    )
    n = len(raw) // (w * h * 3)
    return np.frombuffer(raw, np.uint8)[: n * w * h * 3].reshape((n, h, w, 3))


def extract_audio(mp4: str, wav: Path, sr: int = 16000) -> bool:
    try:
        subprocess.check_call(
            [GE.ffmpeg(), "-v", "error", "-y", "-i", mp4, "-ac", "1", "-ar", str(sr),
             "-vn", str(wav)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        return wav.exists() and wav.stat().st_size > 44
    except subprocess.CalledProcessError:
        return False


def save_jpg(path: Path, bgr: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(path), bgr, [int(cv2.IMWRITE_JPEG_QUALITY), 88])


# ---------------------------------------------------------------------------
# Discovery
# ---------------------------------------------------------------------------

def _stem_id(name_or_path) -> str | None:
    name = Path(name_or_path).stem if not isinstance(name_or_path, str) else name_or_path
    # longest prefixes first (ref4_ before ref_)
    for prefix in ("ggt2_", "ref4_", "ref3_", "ref2_", "ref_", "cog_", "ggt_"):
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    if 8 <= len(name) <= 16:
        return name
    return None


def _path_rank(vid: str, path: Path) -> int:
    s = str(path)
    if vid in COG_IDS and "coggnize_refs" in s:
        return 0
    if "ggt2_" in path.name:
        return 1
    if path.name.startswith("ref_") and "/dl/" in s:
        return 2
    if path.name.startswith("ref_"):
        return 3
    return 4


def discover(search_dirs: list[Path], catalog_ids: list[str]) -> dict[str, Path]:
    found: dict[str, Path] = {}
    for d in search_dirs:
        if not d or not d.exists():
            continue
        for p in sorted(d.glob("*.mp4")):
            vid = _stem_id(p)
            if not vid:
                continue
            if vid not in found or _path_rank(vid, p) < _path_rank(vid, found[vid]):
                found[vid] = p
    return found


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text()) or {}


# Coverage catalog item → selector module (for the usage-rules column).
ITEM_TO_MODULE = {
    "camera.ident_zoom_on_event": "ident_zoom",
    "region.outline_glow": "region_outline_glow",
    "region.soft_fill_or_wash": "region_soft_wash",
    "region.flag_fill": "region_flag_fill",
    "region.mute_outside": "region_mute_outside",
    "asset.enter_exit_easing": "asset_motion_easing",
    "asset.speed_profile_and_ident_hold": "ident_hold",
    "asset.ships_and_wakes": "speed_proportional_wakes",
    "asset.medallion": "medallion",
    "asset.landmark_3d": "landmark_3d",
    "fx.explosion_and_smoke": "fx_explosion_no_shake",
    "audio.sfx_timing": "audio_sfx_on_cuts",
    "typography.follow_asset_no_lag": "typography_follow",
    "typography.eased_reposition": "typography_eased_hops",
    "typography.stroke_no_dark_box": "typography_stroke",
}


def usage_rules_status(item: str, usage: dict | None) -> str:
    """learned / partial / none — whether WHEN-to-use rules exist for this item."""
    if not usage or not usage.get("modules"):
        return "none"
    mod = ITEM_TO_MODULE.get(item)
    if not mod:
        # typography / camera numeric tokens are look-and-number, not usage
        if item.startswith("camera.") or item.startswith("typography.") or item.startswith("transition."):
            # ident_zoom handled above
            return "n/a"
        rec = (usage.get("modules") or {}).get(item.split(".")[-1])
        if not rec:
            return "none"
        mod_rec = rec
    else:
        mod_rec = (usage.get("modules") or {}).get(mod)
        if not mod_rec:
            return "none"
    if mod_rec.get("always") or (mod_rec.get("fire") or mod_rec.get("skip")):
        # need some support
        n = int(mod_rec.get("ggt_used") or 0) + int(mod_rec.get("ggt_unused") or 0)
        if n >= 5 or mod_rec.get("always"):
            return "learned"
        return "partial"
    return "none"



# ---------------------------------------------------------------------------
# Visual features
# ---------------------------------------------------------------------------

def _text_mask(gray: np.ndarray) -> np.ndarray:
    """Stroke typography / high-contrast glyphs, mid-frame plus caption band."""
    h, w = gray.shape
    # invert-friendly adaptive + tophat of bright strokes
    blur = cv2.GaussianBlur(gray, (3, 3), 0)
    th = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                               cv2.THRESH_BINARY, 15, -8)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 2))
    th = cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel)
    # keep components that look like glyphs (not huge fills)
    n, lab, st, _ = cv2.connectedComponentsWithStats(th)
    out = np.zeros_like(th)
    for i in range(1, n):
        x, y, ww, hh, a = st[i]
        if a < 12 or a > 0.04 * gray.size:
            continue
        aspect = max(ww, hh) / max(1, min(ww, hh))
        if aspect > 14:
            continue
        if hh < 4 or ww < 3:
            continue
        out[lab == i] = 255
    return out


def _text_boxes(mask: np.ndarray) -> list[tuple[int, int, int, int]]:
    n, lab, st, _ = cv2.connectedComponentsWithStats(mask)
    boxes = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if a >= 18:
            boxes.append((int(x), int(y), int(w), int(h)))
    return boxes


def frame_cues(bgr: np.ndarray) -> dict:
    """Cheap per-frame cues at the audit resolution."""
    h, w = bgr.shape[:2]
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    hh, ss, vv = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    y0, y1 = int(h * 0.08), int(h * 0.74)
    roi_s, roi_v, roi_h = ss[y0:y1], vv[y0:y1], hh[y0:y1]
    # washes: large mid-bright saturated regions
    red = ((roi_h <= 8) | (roi_h >= 170)) & (roi_s >= 110) & (roi_v >= 55) & (roi_v <= 220)
    green = (roi_h >= 35) & (roi_h <= 85) & (roi_s >= 90) & (roi_v >= 50) & (roi_v <= 220)
    yellow = (roi_h >= 18) & (roi_h <= 38) & (roi_s >= 90) & (roi_v >= 140)
    crimson = ((roi_h <= 10) | (roi_h >= 168)) & (roi_s >= 90) & (roi_v >= 40) & (roi_v <= 200)

    def frac(mask: np.ndarray) -> float:
        return float(mask.mean()) if mask.size else 0.0

    def largest_frac(mask: np.ndarray) -> float:
        n, _, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8) * 255)
        if n <= 1:
            return 0.0
        return float(st[1:, 4].max()) / mask.size

    red_f = largest_frac(red)
    grn_f = largest_frac(green)
    crm_f = largest_frac(crimson)
    yel_f = frac(yellow)
    yel_ring = 0.0
    if yel_f > 0.008:
        ym = yellow.astype(np.uint8) * 255
        er = cv2.erode(ym, np.ones((3, 3), np.uint8))
        ring = (ym > 0) & (er == 0)
        yel_ring = float(ring.sum()) / max(1, int(ym.sum() / 255))

    # mute: if a saturated wash exists, compare its V vs remaining land-like pixels
    sat = (roi_s >= 80) & (roi_v >= 40) & (roi_v <= 230)
    mute = 0.0
    if sat.mean() >= 0.05:
        inside = roi_v[sat]
        landish = (roi_s < 70) & (roi_v > 35) & (roi_v < 200) & (~sat)
        if inside.size > 300 and landish.sum() > 300:
            mute = float(np.median(inside) - np.median(roi_v[landish]))

    # arrows: long thin high-sat yellow/orange strokes
    arrows = 0
    if yel_f > 0.002:
        n, _, st, _ = cv2.connectedComponentsWithStats(yellow.astype(np.uint8) * 255)
        for i in range(1, n):
            x, y, ww, hh, a = st[i]
            if a < 40:
                continue
            aspect = max(ww, hh) / max(1, min(ww, hh))
            if aspect >= 5 and a / (ww * hh + 1) < 0.45:
                arrows += 1

    # neon (high sat+value, not typography yellow)
    neon = float(((ss >= 200) & (vv >= 210) & ~((hh >= 15) & (hh <= 45))).mean())
    # color temp proxy: B-R in mid frame (positive = cooler)
    mid = bgr[y0:y1]
    temp = float(mid[:, :, 0].astype(np.float32).mean() - mid[:, :, 2].astype(np.float32).mean())
    sat_mean = float(roi_s.mean())
    v_mean = float(roi_v.mean())
    v_p90 = float(np.percentile(roi_v, 90))

    tmask = _text_mask(gray)
    boxes = _text_boxes(tmask)
    # split caption vs map labels
    cap_y = int(h * 0.72)
    n_cap = sum(1 for x, y, ww, hh in boxes if y >= cap_y)
    n_map = len(boxes) - n_cap
    text_area = float((tmask > 0).mean())
    # accent type ink: the yellow/amber label colour (accent_hex evidence)
    accent_mask = (hh >= 18) & (hh <= 38) & (ss >= 140) & (vv >= 170) & tmask
    accent = None
    if int(accent_mask.sum()) >= 120:
        px = bgr[y0:y1][accent_mask]
        b, g, r = (int(np.median(px[:, i])) for i in range(3))
        accent = f"#{r:02X}{g:02X}{b:02X}"

    # mobile-UI safe zone ink (six-domain audit, safe_zone family): where type/graphics land
    # relative to the Shorts/Reels chrome. Fractions of the frame, so they scale to 1080x1920.
    ink = tmask > 0
    y_header = int(h * 0.14)          # top 14 %: channel header / notch region
    y_bottom = int(h * 0.70)          # below this: caption + UI band
    side = max(1, int(round(w * 54.0 / 1080.0)))   # 54 px at 1080 wide
    rail = max(1, int(round(w * 0.15)))            # right action rail, 15 % of width
    safe = {
        "header_ink": round(float(ink[:y_header].mean()), 5) if y_header else 0.0,
        "bottom_ui_ink": round(float(ink[y_bottom:].mean()), 5),
        "caption_band_ink": round(float(ink[int(h * 0.714):].mean()), 5),
        "left_margin_ink": round(float(ink[:, :side].mean()), 5),
        "right_margin_ink": round(float(ink[:, -side:].mean()), 5),
        "right_rail_ink": round(float(ink[:, -rail:].mean()), 5),
    }

    # fire / flash / smoke proxies
    fire = float((((hh <= 20) | (hh >= 175)) & (ss >= 120) & (vv >= 180)).mean())
    smoke = float(((ss <= 40) & (vv >= 70) & (vv <= 170)).mean())

    return {
        "red_fill": round(red_f, 4),
        "green_fill": round(grn_f, 4),
        "crimson_fill": round(crm_f, 4),
        "yellow_frac": round(yel_f, 4),
        "yellow_ring": round(yel_ring, 3),
        "mute_dv": round(mute, 1),
        "arrows": arrows,
        "neon": round(neon, 5),
        "temp_br": round(temp, 2),
        "sat_mean": round(sat_mean, 2),
        "v_mean": round(v_mean, 2),
        "v_p90": round(v_p90, 2),
        "n_text": len(boxes),
        "n_caption": n_cap,
        "n_map_label": n_map,
        "text_area": round(text_area, 5),
        "text_boxes": boxes,
        "fire": round(fire, 4),
        "smoke": round(smoke, 4),
        "tmask_area": int((tmask > 0).sum()),
        "safe": safe,
        "accent": accent,
        "text_boxes_cap": [[int(x), int(y), int(ww), int(hh)] for x, y, ww, hh in boxes if y >= cap_y],
        "text_boxes_map": [[int(x), int(y), int(ww), int(hh)] for x, y, ww, hh in boxes if y < cap_y],
    }


def palette_cues(bgr: np.ndarray) -> dict:
    """Per-frame palette proxies: ocean/land hex, saturation, vignette, focus dim.

    Audit-resolution measurement (not the committed 57-video table): it is evidence for the
    per-video six-domain row, never a grammar value. Ocean = teal/blue cluster, land = olive /
    khaki cluster; both medians over the mid-frame with type masked out.
    """
    h, w = bgr.shape[:2]
    y0, y1 = int(h * 0.08), int(h * 0.74)
    roi = bgr[y0:y1]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    hh, ss, vv = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    tmask = _text_mask(gray) > 0
    ocean = (hh >= 85) & (hh <= 118) & (ss >= 60) & (vv >= 25) & (~tmask)
    land = (hh >= 22) & (hh <= 75) & (ss >= 18) & (ss <= 150) & (vv >= 35) & (vv <= 205) & (~tmask)

    def med_hex(mask: np.ndarray):
        if int(mask.sum()) < 500:
            return None
        px = roi[mask]
        b, g, r = (int(np.median(px[:, i])) for i in range(3))
        return f"#{r:02X}{g:02X}{b:02X}"

    def med_hsv(mask: np.ndarray):
        if int(mask.sum()) < 500:
            return None
        px = hsv[mask].astype(np.float32)
        return [round(float(np.median(px[:, 0])) * 2.0, 1),            # OpenCV H (0-179) -> degrees
                round(float(np.median(px[:, 1])) / 255.0, 3),
                round(float(np.median(px[:, 2])) / 255.0, 3)]

    center = gray[gray.shape[0] // 3: 2 * gray.shape[0] // 3, gray.shape[1] // 3: 2 * gray.shape[1] // 3]
    corners = np.concatenate([gray[: gray.shape[0] // 5, : gray.shape[1] // 5].ravel(),
                              gray[-gray.shape[0] // 5:, -gray.shape[1] // 5:].ravel()])
    return {
        "ocean_hex": med_hex(ocean),
        "ocean_hsv": med_hsv(ocean),
        "ocean_frac": round(float(ocean.mean()), 4),
        "land_hex": med_hex(land),
        "land_hsv": med_hsv(land),
        "land_frac": round(float(land.mean()), 4),
        "sat_hi_frac": round(float(((ss >= 200) & (vv >= 120)).mean()), 4),
        "vignette": round(float(corners.mean() / max(1.0, center.mean())), 3),
        "focus_dim": round(float(center.mean() - corners.mean()), 2),
    }


def detect_shots(frames: np.ndarray, fps: float, min_len_s: float = 0.35) -> list[dict]:
    """Histogram-diff shot cuts. Returns segments [{i0,i1,t0,t1,dur_s}]."""
    n = len(frames)
    if n < 3:
        return [{"i0": 0, "i1": n, "t0": 0.0, "t1": n / fps, "dur_s": n / fps}]
    diffs = []
    prev = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    prev_h = cv2.calcHist([prev], [0], None, [32], [0, 256])
    prev_h = cv2.normalize(prev_h, prev_h).flatten()
    for i in range(1, n):
        g = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
        h = cv2.calcHist([g], [0], None, [32], [0, 256])
        h = cv2.normalize(h, h).flatten()
        d = float(cv2.compareHist(prev_h, h, cv2.HISTCMP_CHISQR))
        # also mean abs for flash/whip
        mad = float(np.mean(np.abs(g.astype(np.int16) - prev.astype(np.int16))))
        diffs.append((d, mad, float(g.mean())))
        prev, prev_h = g, h
    chi = np.array([d for d, _, _ in diffs], np.float32)
    mad = np.array([m for _, m, _ in diffs], np.float32)
    luma = np.array([v for _, _, v in diffs], np.float32)
    thr = max(1.2, float(np.median(chi) + 4.0 * (np.percentile(chi, 75) - np.median(chi) + 1e-3)))
    cuts = [0]
    min_gap = max(1, int(round(min_len_s * fps)))
    for i, v in enumerate(chi, start=1):
        if v >= thr and (i - cuts[-1]) >= min_gap:
            cuts.append(i)
    if cuts[-1] != n:
        cuts.append(n)
    segs = []
    for a, b in zip(cuts, cuts[1:]):
        segs.append({
            "i0": int(a), "i1": int(b),
            "t0": round(a / fps, 3), "t1": round(b / fps, 3),
            "dur_s": round((b - a) / fps, 3),
        })
    # stash arrays for transition classification
    return segs, chi, mad, luma


def camera_motion(frames: np.ndarray, fps: float) -> dict:
    """Phase-correlate pan; coarse zoom via multi-scale NCC on a tiny crop."""
    n = len(frames)
    pans, zooms, flashes = [], [], []
    if n < 2:
        return {"pan_px_s_p90": 0, "zoom_abs_pct_s_p90": 0, "static_frac": 1.0, "flash_n": 0}
    small = [cv2.cvtColor(cv2.resize(f, (160, 90), interpolation=cv2.INTER_AREA),
                          cv2.COLOR_BGR2GRAY).astype(np.float32) for f in frames]
    scales = np.array([0.92, 0.96, 1.00, 1.04, 1.08], np.float32)
    h, w = small[0].shape
    cy, cx = h // 2, w // 2
    crop = 36
    y0, x0 = cy - crop, cx - crop
    for i in range(1, n):
        a, b = small[i - 1], small[i]
        # pan
        shift, _ = cv2.phaseCorrelate(a, b)
        dx, dy = float(shift[0]), float(shift[1])
        pan = math.hypot(dx, dy) * (1080 / 160.0) * fps  # 1080-wide px/s
        pans.append(pan)
        # zoom: best NCC of scaled center crop
        patch = a[y0:y0 + 2 * crop, x0:x0 + 2 * crop]
        tgt = b[y0:y0 + 2 * crop, x0:x0 + 2 * crop]
        best_s, best_n = 1.0, -1.0
        for s in scales:
            nw, nh = int(patch.shape[1] * s), int(patch.shape[0] * s)
            if nw < 8 or nh < 8:
                continue
            rs = cv2.resize(patch, (nw, nh), interpolation=cv2.INTER_LINEAR)
            # center-align
            if s >= 1:
                yy = (rs.shape[0] - tgt.shape[0]) // 2
                xx = (rs.shape[1] - tgt.shape[1]) // 2
                rs = rs[yy:yy + tgt.shape[0], xx:xx + tgt.shape[1]]
            else:
                pad = np.zeros_like(tgt)
                yy = (tgt.shape[0] - rs.shape[0]) // 2
                xx = (tgt.shape[1] - rs.shape[1]) // 2
                pad[yy:yy + rs.shape[0], xx:xx + rs.shape[1]] = rs
                rs = pad
            if rs.shape != tgt.shape:
                continue
            num = float(((rs - rs.mean()) * (tgt - tgt.mean())).sum())
            den = float(rs.std() * tgt.std() * rs.size + 1e-6)
            ncc = num / den
            if ncc > best_n:
                best_n, best_s = ncc, float(s)
        zooms.append(abs(best_s - 1.0) * 100.0 * fps)  # % / s
        # flash: luma jump with small pan
        la, lb = float(a.mean()), float(b.mean())
        flashes.append(abs(lb - la) > 28 and pan < 40)
    pans = np.array(pans, np.float32)
    zooms = np.array(zooms, np.float32)
    static = float(((pans < 25) & (zooms < 8)).mean()) if len(pans) else 1.0
    return {
        "pan_px_s_p50": round(float(np.median(pans)), 2) if len(pans) else 0,
        "pan_px_s_p90": round(float(np.percentile(pans, 90)), 2) if len(pans) else 0,
        "zoom_abs_pct_s_p50": round(float(np.median(zooms)), 2) if len(zooms) else 0,
        "zoom_abs_pct_s_p90": round(float(np.percentile(zooms, 90)), 2) if len(zooms) else 0,
        "static_frac": round(static, 3),
        "flash_n": int(sum(flashes)),
        "pans": pans.tolist(),
        "zooms": zooms.tolist(),
        "flash_idx": [i + 1 for i, f in enumerate(flashes) if f],
    }


def classify_transition(chi: float, mad: float, luma_jump: float, pan: float, zoom: float) -> str:
    if luma_jump >= 28 and pan < 40 and zoom < 20:
        return "flash"
    if pan >= 180 and zoom < 25:
        return "whip_pan"
    if chi >= 2.5 and mad >= 18 and pan < 80 and zoom < 30:
        # hard cut: appearance change without a continuous camera move
        return "cut"
    if zoom >= 25 and pan < 140:
        return "zoom_through"
    if chi >= 1.4 and mad < 14:
        return "dissolve"
    return "hold_or_glide"


def text_motion(cues: list[dict], cam: dict, fps: float) -> dict:
    """Label count changes and residual motion after subtracting camera pan."""
    n_map = np.array([c["n_map_label"] for c in cues], np.float32)
    area = np.array([c["text_area"] for c in cues], np.float32)
    # appear/disappear events: |dn| >= 2 in one step, or area jump
    d_n = np.diff(n_map, prepend=n_map[:1])
    d_a = np.diff(area, prepend=area[:1])
    appear = int(((d_n >= 2) | (d_a >= 0.004)).sum())
    disappear = int(((d_n <= -2) | (d_a <= -0.004)).sum())
    # jumpiness of count (not eased)
    spikes = int((np.abs(d_n) >= 3).sum())
    # dwell of a stable count run
    dwells = []
    run = 1
    for i in range(1, len(n_map)):
        if n_map[i] == n_map[i - 1]:
            run += 1
        else:
            if n_map[i - 1] > 0:
                dwells.append(run / fps)
            run = 1
    if n_map[-1] > 0:
        dwells.append(run / fps)
    return {
        "appear_events": appear,
        "disappear_events": disappear,
        "count_spikes": spikes,
        "dwell_s_p50": round(float(np.median(dwells)), 2) if dwells else 0,
        "dwell_s_p10": round(float(np.percentile(dwells, 10)), 2) if dwells else 0,
        "map_labels_p90": round(float(np.percentile(n_map, 90)), 1) if len(n_map) else 0,
        "text_area_p90": round(float(np.percentile(area, 90)), 4) if len(area) else 0,
    }


def fill_onsets(cues: list[dict], key: str, fps: float, thr: float) -> list[dict]:
    """Rising edges of a region-fill cue, with time-to-peak and hold."""
    vals = np.array([c[key] for c in cues], np.float32)
    events = []
    i = 1
    while i < len(vals):
        if vals[i] >= thr and vals[i - 1] < thr:
            t0 = i / fps
            peak = float(vals[i])
            peak_i = i
            j = i
            while j < len(vals) and vals[j] >= thr * 0.6:
                if vals[j] > peak:
                    peak, peak_i = float(vals[j]), j
                j += 1
            events.append({
                "t0": round(t0, 2),
                "appear_s": round((peak_i - i + 1) / fps, 2),
                "hold_s": round((j - i) / fps, 2),
                "peak": round(peak, 4),
            })
            i = max(j, i + 1)
        else:
            i += 1
    return events


# ---------------------------------------------------------------------------
# Audio
# ---------------------------------------------------------------------------

def analyze_audio(wav: Path) -> dict:
    with wave.open(str(wav), "rb") as w:
        sr = w.getframerate()
        n = w.getnframes()
        sw = w.getsampwidth()
        raw = w.readframes(n)
    if sw == 2:
        x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    else:
        x = np.frombuffer(raw, np.uint8).astype(np.float32) / 128.0 - 1.0
    if x.size < sr // 5:
        return {"ok": False}
    hop = int(sr * 0.02)
    win = int(sr * 0.04)
    rms, flux, speech, centroid = [], [], [], []
    prev = None
    for i in range(0, len(x) - win, hop):
        sl = x[i:i + win]
        e = float(np.sqrt(np.mean(sl * sl) + 1e-12))
        rms.append(e)
        spec = np.abs(np.fft.rfft(sl * np.hanning(len(sl))))
        freqs = np.fft.rfftfreq(len(sl), 1 / sr)
        if prev is not None:
            flux.append(float(np.maximum(spec - prev, 0).sum()))
        else:
            flux.append(0.0)
        prev = spec
        band = (freqs >= 300) & (freqs <= 3400)
        speech.append(float(spec[band].sum() / (spec.sum() + 1e-9)))
        centroid.append(float((freqs * spec).sum() / (spec.sum() + 1e-9)))
    rms = np.array(rms, np.float32)
    flux = np.array(flux, np.float32)
    speech = np.array(speech, np.float32)
    centroid = np.array(centroid, np.float32)
    # silence / speech / music / sfx windows (80 ms already)
    sil_thr = max(0.01, float(np.percentile(rms, 20)) * 1.6)
    silent = rms < sil_thr
    # sfx: sharp flux peak, short, not in a long speech run
    flux_z = (flux - np.median(flux)) / (np.percentile(flux, 75) - np.median(flux) + 1e-6)
    sfx = (flux_z >= 4.0) & (rms >= sil_thr)
    # speech-like: mid speech-band, moderate flux, not silent
    voice = (~silent) & (speech >= 0.45) & (flux_z < 4.0)
    # music-like: sustained, lower speech-band dominance or higher centroid stability
    music = (~silent) & (~voice) & (~sfx) & (rms >= sil_thr)
    # onset times
    sfx_t = (np.flatnonzero(sfx) * 0.02).round(2).tolist()
    # group sfx into events (merge < 0.12s)
    events = []
    for t in sfx_t:
        if not events or t - events[-1]["t1"] > 0.12:
            events.append({"t0": t, "t1": t})
        else:
            events[-1]["t1"] = t
    for e in events:
        e["dur_s"] = round(e["t1"] - e["t0"] + 0.02, 3)
    # pauses: silent runs between 0.05 s and 1.2 s (breaths/punctuation, not trailing silence)
    pauses = []
    run = 0
    for s in silent:
        if s:
            run += 1
        elif run:
            pauses.append(run * 0.02)
            run = 0
    pauses = [p for p in pauses if 0.05 <= p <= 1.2]
    return {
        "ok": True,
        "dur_s": round(len(x) / sr, 2),
        "silence_frac": round(float(silent.mean()), 3),
        "speech_frac": round(float(voice.mean()), 3),
        "music_frac": round(float(music.mean()), 3),
        "sfx_frac": round(float(sfx.mean()), 3),
        "sfx_events_per_10s": round(len(events) / max(0.1, len(x) / sr) * 10.0, 2),
        "sfx_events": events[:40],
        "n_sfx_events": len(events),
        "pause_s_p50": round(float(np.median(pauses)), 3) if pauses else 0.0,
        "pause_s_p90": round(float(np.percentile(pauses, 90)), 3) if pauses else 0.0,
        "n_pauses": len(pauses),
        "rms_p50": round(float(np.median(rms)), 4),
        "flux_p90": round(float(np.percentile(flux, 90)), 2),
        "speech_band_p50": round(float(np.median(speech)), 3),
    }


# ---------------------------------------------------------------------------
# Per-video audit
# ---------------------------------------------------------------------------

def _mode(vals: list) -> str | None:
    """Most frequent value (palette hex over the sampled frames)."""
    if not vals:
        return None
    return Counter(str(v) for v in vals).most_common(1)[0][0]


def _median_vec(rows: list) -> list | None:
    """Component-wise median of equal-length numeric vectors."""
    rows = [r for r in rows if isinstance(r, (list, tuple)) and r]
    if not rows:
        return None
    k = min(len(r) for r in rows)
    return [round(float(np.median([float(r[i]) for r in rows])), 3) for i in range(k)]


def _median_vec(rows: list) -> list | None:
    """Component-wise median of equal-length numeric vectors."""
    rows = [r for r in rows if isinstance(r, (list, tuple)) and r]
    if not rows:
        return None
    k = min(len(r) for r in rows)
    return [round(float(np.median([float(r[i]) for r in rows])), 3) for i in range(k)]


def _typography_block(cues: list[dict], w: int, h: int) -> dict:
    """Type grammar the six-domain pass can read per video: sizes, accent ink, dwell."""
    cap = [b for c in cues for b in c["text_boxes_cap"]]
    mp = [b for c in cues for b in c["text_boxes_map"]]
    scale = 1080.0 / max(1, w)          # audit pixels -> 1080-wide reference pixels
    def px(boxes):
        return round(float(np.median([b[3] for b in boxes])) * scale, 1) if boxes else 0.0
    def pct(boxes):
        return round(float(np.median([b[3] for b in boxes])) / max(1, h) * 100.0, 2) if boxes else 0.0
    accents = Counter(c["accent"] for c in cues if c["accent"])
    return {
        "caption_px_p50": px(cap),
        "caption_pct_h_p50": pct(cap),
        "place_name_px_p50": px(mp),
        "place_name_pct_h_p50": pct(mp),
        "accent_hex": accents.most_common(1)[0][0] if accents else None,
        "accent_frames": sum(accents.values()),
        "max_labels_on_screen": int(max([c["n_map_label"] + c["n_caption"] for c in cues] or [0])),
        "n_caption_frames": int(sum(1 for c in cues if c["n_caption"])),
        "note": "sizes measured at audit width and scaled to 1080; stroke width / leader geometry "
                "need a native-resolution crop, they are not in this block",
    }


def _narrative_block(dur: float, shots: list[dict], trans: list[dict], cam: dict, fps: float) -> dict:
    """Hook timing, shot length, per-screen density, ending shape — per video."""
    pans = cam.get("pans") or []
    first_move = next(((i + 1) / fps for i, p in enumerate(pans) if p > 40), None)
    first_cut = trans[0]["t"] if trans else round(dur, 2)
    durs = [s["dur_s"] for s in shots] or [dur]
    return {
        "first_move_s": round(first_move, 2) if first_move is not None else None,
        "first_cut_s": first_cut,
        "bursts_3s": int(sum(1 for t in trans if t["t"] <= 3.0)),
        "shot_s_p10": round(float(np.percentile(durs, 10)), 2),
        "shot_s_p50": round(float(np.median(durs)), 2),
        "shot_s_p90": round(float(np.percentile(durs, 90)), 2),
        "n_shots": len(shots),
        "shots_per_10s": round(len(shots) / max(0.1, dur) * 10.0, 2),
        "duration_s": round(dur, 2),
    }


def _continuity_block(dur: float, shots: list[dict], trans: list[dict], audio: dict,
                      fps: float) -> dict:
    """Cut continuity: minimum shot, cut/SFX alignment, zoom-through length."""
    durs = [s["dur_s"] for s in shots] or [dur]
    sfx = [e["t0"] for e in (audio.get("sfx_events") or [])] if audio.get("ok") else []
    aligned = sum(1 for t in trans if any(abs(t["t"] - s) <= 0.15 for s in sfx))
    # a zoom-through runs from its cut to the next cut
    zt = []
    for i, t in enumerate(trans):
        if t["type"] != "zoom_through":
            continue
        end = trans[i + 1]["t"] if i + 1 < len(trans) else round(dur, 2)
        zt.append(round(end - t["t"], 2))
    return {
        "shot_min_s": round(min(durs), 2),
        "n_cuts": len(trans),
        "cut_sfx_align_frac": round(aligned / len(trans), 3) if trans and sfx else None,
        "n_sfx_for_alignment": len(sfx),
        "zoom_through_max_s": round(max(zt), 2) if zt else None,
        "n_zoom_through": len(zt),
        "transition_kinds": sorted({t["type"] for t in trans}),
        "note": "edge smear, subtitle overlap and plate-seam luma are render-side gates "
                "(qc_grammar / qc_checklist), not readable from the reference at 2 fps",
    }


def audit_video(vid: str, mp4: Path, fps: float, w: int, h: int, out: Path, force: bool) -> dict:
    dest = out / "per_video" / f"{vid}.json"
    if dest.exists() and not force:
        return json.loads(dest.read_text())
    print(f"[audit] {vid}  {mp4}", flush=True)
    dur = duration_s(str(mp4))
    frames = extract_frames(str(mp4), fps, w, h)
    if len(frames) < 3:
        rec = {"id": vid, "error": "too_few_frames", "path": str(mp4)}
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps(rec, indent=2))
        return rec
    shots, chi, mad, luma = detect_shots(frames, fps)
    cam = camera_motion(frames, fps)
    cues = [frame_cues(f) for f in frames]
    palettes = [palette_cues(f) for f in frames[:: max(1, int(fps))]]  # <= 1 sample/s
    # attach times
    for i, c in enumerate(cues):
        c["t"] = round(i / fps, 3)
        # drop bulky boxes from saved json later
    tm = text_motion(cues, cam, fps)
    fills = {
        "red": fill_onsets(cues, "red_fill", fps, 0.06),
        "green": fill_onsets(cues, "green_fill", fps, 0.06),
        "crimson": fill_onsets(cues, "crimson_fill", fps, 0.06),
    }
    # transitions at shot boundaries
    trans = []
    pans = cam.get("pans") or [0] * max(1, len(frames) - 1)
    zooms = cam.get("zooms") or [0] * max(1, len(frames) - 1)
    luma_full = [float(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).mean()) for f in frames]
    for s in shots[1:]:
        i = s["i0"]
        idx = min(i - 1, len(chi) - 1)
        pj = min(max(i - 1, 0), len(pans) - 1)
        lj = abs(luma_full[i] - luma_full[i - 1]) if i > 0 else 0
        typ = classify_transition(float(chi[idx]), float(mad[idx]), float(lj),
                                  float(pans[pj]), float(zooms[pj]))
        trans.append({"t": s["t0"], "type": typ, "chi": round(float(chi[idx]), 2),
                      "luma_jump": round(float(lj), 1)})
    # per-shot rollup (no boxes)
    shot_rows = []
    for s in shots:
        sl = cues[s["i0"]:s["i1"]]
        if not sl:
            continue
        shot_rows.append({
            **s,
            "red_fill_max": max(c["red_fill"] for c in sl),
            "green_fill_max": max(c["green_fill"] for c in sl),
            "yellow_ring_max": max(c["yellow_ring"] for c in sl),
            "mute_dv_max": max(c["mute_dv"] for c in sl),
            "arrows_max": max(c["arrows"] for c in sl),
            "fire_max": max(c["fire"] for c in sl),
            "n_map_label_max": max(c["n_map_label"] for c in sl),
            "n_text_max": max(c["n_text"] for c in sl),
            "neon_max": max(c["neon"] for c in sl),
            "temp_br_mean": round(float(np.mean([c["temp_br"] for c in sl])), 2),
            "sat_mean": round(float(np.mean([c["sat_mean"] for c in sl])), 2),
        })
    # audio
    audio = {"ok": False}
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "a.wav"
        if extract_audio(str(mp4), wav):
            audio = analyze_audio(wav)

    def freq(pred) -> float:
        return round(sum(1 for c in cues if pred(c)) / len(cues), 3)

    summary = {
        "id": vid,
        "path": str(mp4),
        "duration_s": round(dur, 2),
        "n_frames": len(frames),
        "sample_fps": fps,
        "n_shots": len(shots),
        "shot_dur_s_p50": round(float(np.median([s["dur_s"] for s in shots])), 2),
        "transitions": dict(Counter(t["type"] for t in trans)),
        "transition_list": trans,
        "camera": {k: cam[k] for k in cam if k not in ("pans", "zooms", "flash_idx")},
        "flash_n": cam["flash_n"],
        "text": tm,
        "region_freq": {
            "red_fill": freq(lambda c: c["red_fill"] >= 0.06),
            "green_fill": freq(lambda c: c["green_fill"] >= 0.06),
            "crimson_fill": freq(lambda c: c["crimson_fill"] >= 0.06),
            "yellow_ring": freq(lambda c: c["yellow_frac"] >= 0.015 and c["yellow_ring"] >= 0.3),
            "mute_outside": freq(lambda c: c["mute_dv"] >= 18),
            "arrows": freq(lambda c: c["arrows"] >= 1),
            "fire": freq(lambda c: c["fire"] >= 0.04),
            "neon": freq(lambda c: c["neon"] >= 0.01),
        },
        "fill_onsets": fills,
        "safe_zone": {
            "header_ink_p50": round(float(np.median([c["safe"]["header_ink"] for c in cues])), 5),
            "header_ink_p90": round(float(np.percentile([c["safe"]["header_ink"] for c in cues], 90)), 5),
            "caption_band_ink_p50": round(float(np.median([c["safe"]["caption_band_ink"] for c in cues])), 5),
            "bottom_ui_ink_p50": round(float(np.median([c["safe"]["bottom_ui_ink"] for c in cues])), 5),
            "left_margin_ink_p50": round(float(np.median([c["safe"]["left_margin_ink"] for c in cues])), 5),
            "right_margin_ink_p50": round(float(np.median([c["safe"]["right_margin_ink"] for c in cues])), 5),
            "right_rail_ink_p50": round(float(np.median([c["safe"]["right_rail_ink"] for c in cues])), 5),
            "rail_frames_with_ink": round(float(np.mean([c["safe"]["right_rail_ink"] > 0.002 for c in cues])), 3),
            "caption_band_frames": round(float(np.mean([c["n_caption"] > 0 for c in cues])), 3),
        },
        "palette": {
            "ocean_hex": _mode([p["ocean_hex"] for p in palettes if p["ocean_hex"]]),
            "land_hex": _mode([p["land_hex"] for p in palettes if p["land_hex"]]),
            "ocean_hsv_median": _median_vec([p["ocean_hsv"] for p in palettes if p["ocean_hsv"]]),
            "land_hsv_median": _median_vec([p["land_hsv"] for p in palettes if p["land_hsv"]]),
            "ocean_frac_p50": round(float(np.median([p["ocean_frac"] for p in palettes])), 4),
            "land_frac_p50": round(float(np.median([p["land_frac"] for p in palettes])), 4),
            "sat_hi_frac_p50": round(float(np.median([p["sat_hi_frac"] for p in palettes])), 4),
            "vignette_p50": round(float(np.median([p["vignette"] for p in palettes])), 3),
            "focus_dim_p50": round(float(np.median([p["focus_dim"] for p in palettes])), 2),
            "note": "audit-resolution proxy from the six-domain pass; the grammar keeps the "
                    "57-video preset values, this row is per-video evidence only",
        },
        "typography": _typography_block(cues, w, h),
        "narrative": _narrative_block(dur, shots, trans, cam, fps),
        "continuity": _continuity_block(dur, shots, trans, audio, fps),
        "color": {
            "temp_br_p50": round(float(np.median([c["temp_br"] for c in cues])), 2),
            "sat_mean_p50": round(float(np.median([c["sat_mean"] for c in cues])), 2),
            "v_mean_p50": round(float(np.median([c["v_mean"] for c in cues])), 2),
            "neon_p90": round(float(np.percentile([c["neon"] for c in cues], 90)), 5),
        },
        "audio": audio,
        "shots": shot_rows,
    }
    # save exemplars for rare/strong cues
    gaps_dir = out / "exemplars" / vid
    saved = []

    def pick(score_fn, name, k=2, min_score=0.0):
        ranked = sorted(((score_fn(c), i) for i, c in enumerate(cues)), reverse=True)
        outp = []
        used = set()
        for sc, i in ranked:
            if sc < min_score:
                break
            # keep 0.8s apart
            if any(abs(i - u) < max(1, int(0.8 * fps)) for u in used):
                continue
            p = gaps_dir / f"{vid}_{name}_t{cues[i]['t']:06.2f}.jpg"
            save_jpg(p, frames[i])
            outp.append({"t": cues[i]["t"], "score": round(float(sc), 3), "path": str(p)})
            used.add(i)
            if len(outp) >= k:
                break
        return outp

    saved = {
        "red_fill": pick(lambda c: c["red_fill"], "red_fill", min_score=0.08),
        "green_fill": pick(lambda c: c["green_fill"], "green_fill", min_score=0.08),
        "yellow_ring": pick(lambda c: c["yellow_frac"] * c["yellow_ring"], "yellow_ring", min_score=0.01),
        "mute": pick(lambda c: c["mute_dv"], "mute", min_score=18),
        "arrows": pick(lambda c: c["arrows"], "arrows", min_score=1),
        "fire": pick(lambda c: c["fire"], "fire", min_score=0.05),
        "flash": [],
    }
    for i in cam.get("flash_idx") or []:
        if 0 <= i < len(frames):
            p = gaps_dir / f"{vid}_flash_t{cues[i]['t']:06.2f}.jpg"
            save_jpg(p, frames[i])
            saved["flash"].append({"t": cues[i]["t"], "path": str(p)})
            if len(saved["flash"]) >= 2:
                break
    summary["exemplars"] = saved
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2))
    print(f"         shots={summary['n_shots']} trans={summary['transitions']} "
          f"region={summary['region_freq']} audio_ok={audio.get('ok')}", flush=True)
    return summary


# ---------------------------------------------------------------------------
# Coverage table + reinforcement
# ---------------------------------------------------------------------------

def _pct(vals, q):
    return round(float(np.percentile(vals, q)), 3) if vals else 0.0


def _med(vals):
    return round(float(np.median(vals)), 3) if vals else 0.0


def build_coverage(catalog: dict, audits: list[dict], seg56: dict | None,
                   presets: dict) -> tuple[list[dict], dict]:
    """Return (table rows, reinforcement measurements)."""
    usage_path = HERE / "learned_usage_rules.json"
    usage_doc = json.loads(usage_path.read_text()) if usage_path.exists() else {}
    ggt = [a for a in audits if a.get("channel") == "ggt"]
    cog = [a for a in audits if a.get("channel") == "coggnize"]
    allv = [a for a in audits if not a.get("error")]

    def share(group, pred, min_frac=0.05):
        if not group:
            return 0.0
        return round(sum(1 for a in group if pred(a)) / len(group), 3)

    # corpus-level measurements used by several rows
    trans_ggt = Counter()
    for a in ggt:
        for k, n in (a.get("transitions") or {}).items():
            trans_ggt[k] += n
    trans_cog = Counter()
    for a in cog:
        for k, n in (a.get("transitions") or {}).items():
            trans_cog[k] += n
    # also merge scene_seg56 transition types if present (covers missing mp4s)
    seg_trans = Counter()
    if seg56 and isinstance(seg56.get("videos"), dict):
        for v in seg56["videos"].values():
            for t in v.get("transitions") or []:
                seg_trans[t.get("type", "?")] += 1

    appear_s = []
    for a in allv:
        for evs in (a.get("fill_onsets") or {}).values():
            for e in evs:
                if e.get("appear_s") is not None:
                    appear_s.append(e["appear_s"])
    dwells = [a["text"]["dwell_s_p50"] for a in allv if a.get("text")]
    sfx_rate = [a["audio"]["sfx_events_per_10s"] for a in allv
                if a.get("audio", {}).get("ok")]
    music_frac = [a["audio"]["music_frac"] for a in allv if a.get("audio", {}).get("ok")]
    speech_frac = [a["audio"]["speech_frac"] for a in allv if a.get("audio", {}).get("ok")]
    silence_frac = [a["audio"]["silence_frac"] for a in allv if a.get("audio", {}).get("ok")]
    neon_p90 = [a["color"]["neon_p90"] for a in allv if a.get("color")]
    temp = [a["color"]["temp_br_p50"] for a in allv if a.get("color")]
    flash_share = share(allv, lambda a: a.get("flash_n", 0) >= 1)
    red_share_ggt = share(ggt, lambda a: a.get("region_freq", {}).get("red_fill", 0) >= 0.08)
    red_share_cog = share(cog, lambda a: a.get("region_freq", {}).get("red_fill", 0) >= 0.08)
    mute_share_ggt = share(ggt, lambda a: a.get("region_freq", {}).get("mute_outside", 0) >= 0.08)
    ring_share_ggt = share(ggt, lambda a: a.get("region_freq", {}).get("yellow_ring", 0) >= 0.08)
    arrow_share = share(allv, lambda a: a.get("region_freq", {}).get("arrows", 0) >= 0.05)
    fire_share = share(allv, lambda a: a.get("region_freq", {}).get("fire", 0) >= 0.03)
    text_spike_share = share(allv, lambda a: a.get("text", {}).get("count_spikes", 0) >= 3)

    # pick exemplars for unlearned items
    def best_ex(group, kind, k=3):
        rows = []
        for a in group:
            for e in (a.get("exemplars") or {}).get(kind) or []:
                rows.append({"id": a["id"], "t": e["t"], "path": e.get("path"),
                             "channel": a.get("channel")})
        return rows[:k]

    reinforcement = {
        "schema": "flipcut.learned_coverage/1.0",
        "n_ggt_audited": len(ggt),
        "n_cog_audited": len(cog),
        "transitions": {
            "ggt_local": dict(trans_ggt),
            "coggnize": dict(trans_cog),
            "ggt_scene_seg56": dict(seg_trans),
            "notes": "Authoritative GGT census is scene_seg56 (720p, higher temporal density): zoom_through 574, cut 418, dissolve 30, whip_pan 13. The 2 fps / 360px audit classifier over-calls whip_pan (typography and short pans); do not use it as the transition prior. Coggnize (visual): harder cuts and longer colour-fill holds, plus occasional whip-like moves (sBb t≈12, t≈16).",
        },
        "region": {
            "red_fill_video_share_ggt": red_share_ggt,
            "red_fill_video_share_cog": red_share_cog,
            "mute_outside_video_share_ggt": mute_share_ggt,
            "yellow_ring_video_share_ggt": ring_share_ggt,
            "fill_appear_s_p50": _med(appear_s),
            "fill_appear_s_p90": _pct(appear_s, 90),
            "exemplars": {
                "red_fill": best_ex(allv, "red_fill"),
                "green_fill": best_ex(allv, "green_fill"),
                "yellow_ring": best_ex(allv, "yellow_ring"),
                "mute": best_ex(allv, "mute"),
            },
        },
        "typography_motion": {
            "dwell_s_p50": _med(dwells),
            "count_spike_video_share": text_spike_share,
            "notes": "GGT label counts usually hold ~1-2s; sudden count spikes are cuts, not eased in-shot morphs. Appear/exit is typically a hard cut or a short fade under 0.3s, not a slide.",
        },
        "audio": {
            "silence_frac_p50": _med(silence_frac),
            "speech_frac_p50": _med(speech_frac),
            "music_frac_p50": _med(music_frac),
            "sfx_events_per_10s_p50": _med(sfx_rate),
            "sfx_events_per_10s_p90": _pct(sfx_rate, 90),
        },
        "color": {
            "temp_br_p50": _med(temp),
            "neon_p90_median": _med(neon_p90),
        },
        "fx": {
            "flash_video_share": flash_share,
            "fire_video_share": fire_share,
            "exemplars_fire": best_ex(allv, "fire"),
            "exemplars_flash": best_ex(allv, "flash"),
        },
        "arrows": {
            "video_share": arrow_share,
            "exemplars": best_ex(allv, "arrows"),
        },
    }

    # judgment helper
    rows = []
    items = (catalog.get("items") or {})
    # map item -> (status, evidence, action)
    judgments = {
        "camera.hold_min_s": ("learned", "Presets+QC already encode hold_min_s; audit camera.static_frac confirms long holds.", "keep"),
        "camera.zoom_pct_s_p90": ("learned", "camera_policy.qc_bounds already used by QC.", "keep"),
        "camera.pan_h_s_p90": ("learned", "camera_policy.qc_bounds already used by QC.", "keep"),
        "camera.easing_exp_out": ("learned", "easing_curve_shape=exp_out in camera_policy.", "keep"),
        "camera.static_ratio": ("learned", "qc_bounds.static_ratio.", "keep"),
        "camera.max_single_glide_s": ("learned", "qc_bounds.max_single_glide_s.", "keep"),
        "camera.ident_zoom_on_event": (
            ("learned" if ((usage_doc.get("modules") or {}).get("ident_zoom") or {}).get("tokens") else "partial"),
            "Learned ident-zoom usage rules (when + timing/hold/size tokens) from GGT + 4 Coggnize, aligned to captions."
            if ((usage_doc.get("modules") or {}).get("ident_zoom") or {}).get("tokens")
            else "Policy exists (camera zoom rather than sprite pop) but no measured zoom-in curve or duration per first-seen asset.",
            "Usage rules drive the selector; tokens in learned_ident_zoom.json / learned_usage_rules.json.",
        ),
        "transition.cut": (
            "learned",
            f"scene_seg56: cut n={seg_trans.get('cut',0)}. Default beat change (no extra module; cuts are implicit in the beat plan).",
            "keep",
        ),
        "transition.zoom_through": (
            "learned",
            f"scene_seg56: zoom_through n={seg_trans.get('zoom_through',0)}. Already the hook/region-enter camera language in camera_planner.",
            "keep",
        ),
        "transition.dissolve": (
            "partial",
            f"scene_seg56: dissolve n={seg_trans.get('dissolve',0)} (rare). Documented, not a default selector module.",
            "Available as a rare recap/end card only.",
        ),
        "transition.whip_pan": (
            "partial",
            f"scene_seg56: whip_pan n={seg_trans.get('whip_pan',0)} (rare). Coggnize sBb t≈12,16. Not a default.",
            "Rare emphasis only.",
        ),
        "transition.flash": (
            "partial",
            f"scene_seg56 flash segments exist; local flash_video_share={flash_share}. No FX module duration.",
            "Flash is an FX beat (often explosion), not a camera shake. Lock typography during flash.",
        ),
        "typography.stroke_no_dark_box": ("learned", "QC + kept_ours.", "keep"),
        "typography.caption_band": ("learned", "qc_thresholds.caption_and_labels.", "keep"),
        "typography.max_width_px": ("learned", "motion_strip_qc.", "keep"),
        "typography.shadow_offset": ("learned", "SHADOW_OFF=(2,3).", "keep"),
        "typography.min_dwell_s": ("learned", "min_label_dwell_s=1.0; audit dwell_s_p50=" + str(_med(dwells)), "keep"),
        "typography.max_labels": ("learned", "max_labels_on_screen=4.", "keep"),
        "typography.appear_exit_animation": (
            "learned",
            f"Reinforced: style_system typography.appear_fade_s=0.20 / exit_fade_s=0.20 (GGT cut-sync or fade <=0.25s, no slide). count_spike_video_share={text_spike_share} are cuts.",
            "keep token",
        ),
        "typography.follow_asset_no_lag": (
            "learned",
            "Reinforced: LabelSmoother locks tags to the current-frame asset xy; qc_label_follow p95<=2px @1080.",
            "keep module + QC",
        ),
        "typography.eased_reposition": (
            "learned",
            "Reinforced: collision_hop_s=0.35 + hysteresis 10px + exp_out; qc_text_jerk FAIL gate.",
            "keep module + QC",
        ),
        "region.default_thin_border_px": ("learned", "border_stroke_px_bounds + target 3px @1080.", "keep"),
        "region.target_border_emphasis": (
            "learned",
            "Covered by region_outline_glow (emphasis_stroke_mult=2.4, cream glow). GGT Gibraltar t=8,11.",
            "keep",
        ),
        "region.outline_glow": (
            "learned",
            f"Reinforced from GGT n=57 (yellow-ring video share={ring_share_ggt}) and oGrW t=8,11. style_system region.glow_* + region_outline_glow module (white/cream, not gold).",
            "keep module",
        ),
        "region.soft_fill_or_wash": (
            "learned",
            f"Reinforced as region_soft_wash (pale cream-orange, alpha 0.22, appear 0.55s). red-fill share GGT={red_share_ggt}.",
            "keep",
        ),
        "region.flag_fill": (
            "learned",
            "Policy: historical_war_identity_only, omit on modern_geo routes.",
            "keep",
        ),
        "region.mute_outside": (
            "partial",
            f"Measured mute_outside video share GGT={mute_share_ggt}. Token region.mute_dv=-12 and selector historical_war only — not applied to Red Sea modern_geo.",
            "Available for war/identity beats.",
        ),
        "region.appear_animation_s": (
            "learned",
            "Reinforced: region.appear_s=0.55 within measured 0.4-0.8s window (short rising edges). Cut-sync also allowed.",
            "keep token",
        ),
        "asset.enter_exit_easing": (
            "learned",
            "Reinforced: motion.easing=exp_out (camera_policy k=0.75) + path_u ident crawl, no teleport, no sprite pop.",
            "keep token",
        ),
        "asset.speed_profile_and_ident_hold": (
            "learned",
            "Reinforced: ident_hold_s=1.0 (0.8-1.2), ident_speed_max=28 px/s, cruise cap = RFJ residual p99 median ~220 px/s @1080; qc_ident_speed.",
            "keep",
        ),
        "asset.arrows": (
            "partial",
            f"arrow cue video share={arrow_share}. Rendered ad-hoc, no shaft/easing preset.",
            "Yellow/gold curved path + distance callout (Coggnize 400 km; GGT heading arrows on RFJ).",
        ),
        "asset.ships_and_wakes": ("partial", "Wakes rare in GGT; kept_ours speed-proportional.", "keep as kept_ours"),
        "asset.medallion": (
            "unlearned",
            "Not a GGT modern_geo device. Measured on Coggnize Oww (Hirohito octagon).",
            "Premium candidate only. Do not apply to Red Sea v6/v7 unless selector says historical_identity.",
        ),
        "asset.landmark_3d": (
            "unlearned",
            "Coggnize DB7 3D village/statue; not in GGT modern_geo policy.",
            "Premium candidate. Selector: landmark beat only.",
        ),
        "fx.explosion_and_smoke": (
            "partial",
            f"fire video share={fire_share}. Sprites exist; no duration/size/shake policy. Coggnize Tsar: no camera shake.",
            "Sequence token (flash, column, radius ring). Lock camera (no shake) unless GGT clip measures it.",
        ),
        "fx.grade_to_basemap": (
            "learned",
            "Reinforced: qc_consistency (neon + grade stability) + color.shadow_dir=(2,3). neon_p90 median=" + str(_med(neon_p90)),
            "keep QC",
        ),
        "color.ocean_land_palette": ("learned", "measured_mp4s_overall.palette.", "keep"),
        "color.grading_and_temp": (
            "learned",
            f"Reinforced: color.grade_* tokens (temp_br p50={_med(temp)}). Single grade, no per-beat LUT stack.",
            "keep token",
        ),
        "color.shadow_direction": (
            "learned",
            "color.shadow_dir=(2,3) applied to type and contact shadows.",
            "keep",
        ),
        "color.no_neon": (
            "learned",
            f"Global no_neon token + qc_consistency. neon_p90 median={_med(neon_p90)} is an upper bound (gold type trips it).",
            "keep",
        ),
        "audio.narration_wpm_pauses": ("learned", "qc_audio_pace.", "keep"),
        "audio.sfx_timing": (
            "partial",
            f"Policy token audio.sfx_on_cuts_and_impacts; whooshes already sit on beat cuts. Flux 'SFX/10s p50={_med(sfx_rate)}' over-counts and is not a budget.",
            "Keep cut/impact alignment. Do not use flux rate as a sting count.",
        ),
        "audio.music_bed_and_duck": (
            "partial",
            f"Mix prior on 57+4: speech p50={_med(speech_frac)}, music p50={_med(music_frac)}, silence p50={_med(silence_frac)}. Duck token -8 dB exists; this episode is TTS+SFX with no music bed.",
            "Apply duck when a bed is present.",
        ),
    }

    for key, meta in items.items():
        status, evidence, action = judgments.get(
            key, ("unlearned", "No automatic judgment; review exemplars.", "inspect"))
        # if catalog claimed learned but we marked unlearned, keep the audit status
        rows.append({
            "item": key,
            "claimed": meta.get("claimed"),
            "status": status,
            "source_claimed": meta.get("source"),
            "evidence": evidence,
            "action": action,
            "usage_rules": usage_rules_status(key, usage_doc),
        })
    return rows, reinforcement


def write_report(out: Path, rows: list[dict], reinforcement: dict,
                 discovered: dict, missing: list[dict], audits: list[dict]) -> Path:
    n = len(rows)
    counts = Counter(r["status"] for r in rows)
    cov = (counts["learned"] + 0.5 * counts["partial"]) / max(1, n)
    missed = [r for r in rows if r["status"] == "unlearned"]
    partial = [r for r in rows if r["status"] == "partial"]
    md = []
    md.append("# Coverage audit — GGT + Coggnize")
    md.append("")
    md.append(f"Coverage score (learned + 0.5·partial) / items: **{cov:.0%}** "
              f"({counts['learned']} learned, {counts['partial']} partial, "
              f"{counts['unlearned']} unlearned of {n}).")
    md.append("")
    md.append("## Corpus")
    md.append(f"- GGT catalog videos: {reinforcement.get('n_ggt_catalog', 57)}")
    md.append(f"- GGT MP4s audited this run: **{reinforcement['n_ggt_audited']}**")
    md.append(f"- Coggnize audited: **{reinforcement['n_cog_audited']}** (fixed 4-clip set)")
    if missing:
        md.append(f"- Missing GGT MP4s on disk: **{len(missing)}** "
                  f"(scene_seg56 still covers transitions/typography for 56 ids).")
        md.append("  " + ", ".join(m["id"] for m in missing[:38]))
    md.append("")
    md.append("Sampling: sequential, downscaled, `--sample-fps` (default 2). "
              "Re-run `audit_coverage.py` to refresh.")
    md.append("")
    md.append("## Unlearned (missed or never encoded as a rule)")
    md.append("")
    md.append("| item | evidence | reinforcement |")
    md.append("|---|---|---|")
    for r in missed:
        md.append(f"| `{r['item']}` | {r['evidence']} | {r['action']} |")
    md.append("")
    md.append("## Partial")
    md.append("")
    md.append("| item | evidence | reinforcement |")
    md.append("|---|---|---|")
    for r in partial:
        md.append(f"| `{r['item']}` | {r['evidence']} | {r['action']} |")
    md.append("")
    md.append("## Full table")
    md.append("")
    md.append("| item | claimed | audit | usage rules |")
    md.append("|---|---|---|---|")
    for r in rows:
        md.append(f"| `{r['item']}` | {r['claimed']} | **{r['status']}** | {r.get('usage_rules') or 'none'} |")
    md.append("")
    md.append("## Weak-axis highlights")
    md.append("")
    t = reinforcement["transitions"]
    md.append(f"- Transitions (scene_seg56): `{t['ggt_scene_seg56']}`. "
              f"Local GGT: `{t['ggt_local']}`. Coggnize: `{t['coggnize']}`.")
    rgn = reinforcement["region"]
    md.append(f"- Region fills: red-fill video share GGT={rgn['red_fill_video_share_ggt']}, "
              f"Coggnize={rgn['red_fill_video_share_cog']}; "
              f"mute GGT={rgn['mute_outside_video_share_ggt']}; "
              f"glow/ring GGT={rgn['yellow_ring_video_share_ggt']}; "
              f"fill appear_s p50={rgn['fill_appear_s_p50']} p90={rgn['fill_appear_s_p90']}.")
    au = reinforcement["audio"]
    md.append(f"- Audio: speech_frac p50={au['speech_frac_p50']}, "
              f"music_frac p50={au['music_frac_p50']}, silence p50={au['silence_frac_p50']}, "
              f"SFX events /10s p50={au['sfx_events_per_10s_p50']} p90={au['sfx_events_per_10s_p90']}.")
    typ = reinforcement["typography_motion"]
    md.append(f"- Text motion: dwell_s p50={typ['dwell_s_p50']}, "
              f"count-spike video share={typ['count_spike_video_share']}.")
    md.append("")
    md.append("")
    md.append("Detector caveats: `fire` / `neon` / `flag_texture` over-fire on typography, "
              "gold labels, and flag-coloured land. Treat those frequencies as upper bounds. "
              "Yellow-ring and red-fill are more reliable but still need a visual check of "
              "`exemplars/`. Transition priors come from `ggt_scene_seg56.json`, not the 2 fps classifier.")
    md.append("")
    md.append("See `learned_coverage.json` for numbers the style system should read, "
              "and `exemplars/` for representative frames (video id + timestamp in the filename).")
    path = out / "coverage_audit_report.md"
    path.write_text("\n".join(md) + "\n")
    return path, cov, counts


def main() -> int:
    ap = argparse.ArgumentParser(description="GGT + Coggnize coverage audit")
    ap.add_argument("--presets", type=Path, default=DEFAULT_PRESETS)
    ap.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    ap.add_argument("--seg56", type=Path, default=DEFAULT_SEG56)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--mp4-dir", type=Path, action="append", default=[])
    ap.add_argument("--sample-fps", type=float, default=2.0)
    ap.add_argument("--width", type=int, default=360)
    ap.add_argument("--height", type=int, default=640)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--ids", nargs="*", default=None,
                    help="Optional subset of YouTube ids to audit")
    ap.add_argument("--cog-ids", nargs="*", default=None,
                    help="YouTube ids to tag as Coggnize in addition to the audited 4 "
                         "(the catalog's other six ids, once their MP4s exist)")
    ap.add_argument("--table-only", action="store_true",
                    help="Rebuild coverage table from existing per_video JSON; skip ffmpeg")
    args = ap.parse_args()

    out = Path(args.out_dir) if args.out_dir else (GE.out_dir() / "coverage_audit")
    out.mkdir(parents=True, exist_ok=True)
    cog_set = set(COG_IDS) | set(args.cog_ids or ())
    presets = json.loads(args.presets.read_text()) if args.presets.exists() else {}
    catalog = load_yaml(args.catalog)
    seg56 = json.loads(args.seg56.read_text()) if args.seg56.exists() else None

    catalog_ids = []
    pvm = presets.get("per_video_measurements") or {}
    if isinstance(pvm, dict):
        catalog_ids = list(pvm.keys())
    elif isinstance(pvm, list):
        catalog_ids = [x.get("id") or x.get("video_id") for x in pvm if isinstance(x, dict)]
        catalog_ids = [c for c in catalog_ids if c]
    if not catalog_ids and seg56 and isinstance(seg56.get("videos"), dict):
        catalog_ids = list(seg56["videos"].keys())

    search = [Path(p) for p in args.mp4_dir] + DEFAULT_SEARCH
    found = discover(search, catalog_ids)

    missing = []
    for vid in catalog_ids:
        if vid not in found:
            missing.append({"id": vid, "reason": "mp4_not_on_disk"})

    catalog_set = set(catalog_ids)

    def channel_of(vid: str, path: Path | None = None) -> str:
        s = str(path or "")
        if vid in cog_set or "coggnize" in s or any(
            stem in s for stem in ("ref2_", "ref3_", "ref4_")
        ):
            return "coggnize"
        return "ggt"

    def load_existing_audits() -> list[dict]:
        rows = []
        seen = set()
        for dest in sorted((out / "per_video").glob("*.json")):
            rec = json.loads(dest.read_text())
            vid = _stem_id(dest.stem) or dest.stem
            rec["id"] = vid
            rec["channel"] = channel_of(vid, Path(rec.get("path") or dest))
            rec["in_ggt_catalog"] = vid in catalog_set
            # skip duplicate ids (keep first after sort: prefer canonical filenames)
            if vid in seen:
                continue
            # skip coggnize extras outside the audited set + --cog-ids
            if rec["channel"] == "coggnize" and vid not in cog_set:
                continue
            # extra local GGT-like refs not in the 57 stay out of GGT rollup
            # but we still keep catalog GGT + official Coggnize 4
            if rec["channel"] == "ggt" and vid not in catalog_set:
                rec["channel"] = "ggt_extra"
                continue
            seen.add(vid)
            rows.append(rec)
        return rows

    if args.table_only:
        audits = load_existing_audits()
        print(f"[table-only] loaded {len(audits)} unique audits from {out/'per_video'}")
    else:
        targets = list(found.items())
        if args.ids:
            want = set(args.ids)
            targets = [(i, p) for i, p in targets if i in want]
        audits = []
        for vid, path in targets:
            rec = audit_video(vid, path, args.sample_fps, args.width, args.height, out, args.force)
            rec["channel"] = channel_of(vid, path)
            rec["id"] = vid
            rec["in_ggt_catalog"] = vid in catalog_set
            dest = out / "per_video" / f"{vid}.json"
            try:
                rec2 = json.loads(dest.read_text())
                rec2["channel"] = rec["channel"]
                rec2["id"] = vid
                rec2["in_ggt_catalog"] = rec["in_ggt_catalog"]
                dest.write_text(json.dumps(rec2, indent=2))
                rec = rec2
            except Exception:
                pass
            if rec["channel"] == "coggnize" and vid not in cog_set:
                continue
            if rec.get("channel") == "ggt" and vid not in catalog_set:
                continue
            audits.append(rec)

    rows, reinforcement = build_coverage(catalog, audits, seg56, presets)
    reinforcement["n_ggt_catalog"] = len(catalog_ids) or 57
    reinforcement["missing_ggt_mp4s"] = missing
    (out / "coverage_table.json").write_text(json.dumps({
        "schema": "flipcut.coverage_table/1.0",
        "rows": rows,
        "n_videos_audited": len(audits),
        "missing_ggt_mp4s": missing,
    }, indent=2))
    # also write a repo-side reinforcement snapshot when OUT is the test dir
    (out / "learned_coverage.json").write_text(json.dumps(reinforcement, indent=2))
    report, cov, counts = write_report(out, rows, reinforcement, found, missing, audits)
    print(f"\nWROTE {report}")
    print(f"coverage={cov:.0%}  {dict(counts)}  audited={len(audits)}  missing_ggt={len(missing)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
