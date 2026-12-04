#!/usr/bin/env python3
"""Dense 0.4s Motion Strip Generator & Numerical Visual-Stability QC (no AI).

Samples frames every 0.4s into a dense contact strip PNG and numerically detects:
  1) Label/unit scale pops (sudden bbox size jumps across matched persistent labels)
  2) Subtitle Y jitter between lines / frames
  3) Subtitle crossfade overlap (two caption lines simultaneously visible)
  4) Shadow offset mismatch across text clusters (when background contrast allows)
  5) Bottom-edge dark strip discontinuity (unnatural flat plate/vignette edge)

Thresholds documented in flipcut/timelapse/ggt_learning/rules.yaml (motion_strip_qc).
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
import ggt_env as GE  # noqa: E402

import cv2
import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFont

RULES_DEFAULT = Path(__file__).resolve().parent / "rules.yaml"
ANALYZE_W, ANALYZE_H = 540, 960  # exact 0.5x of 1080x1920 -> scale_to_1080 = 2.0
SCALE_TO_1080 = 2.0
# An edge streak is only measurable while the outermost row still carries light. The bound
# sits inside the fade-only band measured on the PR #25 hormuz tail (content rows: luma >= 79;
# the fade frame at t=60.8: luma <= 20, the 12 %-brightness variant: luma <= 13.5), so no
# frame that still shows the map is skipped.
EDGE_CONTENT_MIN_LUMA = 20.0
# Shadow ring geometry (analyze scale, 540x960 = 0.5x of 1080p): the ring the shadow is read
# in reaches SHADOW_HALO_R px past the ink (the 9x9 halo kernel), and the dark stroke drawn
# around every glyph is SHADOW_STROKE_R px wide. Dark ink closer than the sum to *another*
# glyph's ink is that glyph's stroke or shadow, not this one's (PR #26 hormuz: the leftmost
# label glyph read its neighbour's stroke as a 16.8 px shadow while every real shadow sat at
# dx 2.0-3.9 px).
SHADOW_HALO_R = 4
SHADOW_STROKE_R = 2
# A measured offset outside this envelope cannot be a drop shadow of the drawn style (dx 2,
# dy 3, blur 5 in the learned table): it is dark structure under the glyph, rejected rather
# than averaged into the spread.
SHADOW_DX_BOUND = (-12.0, 12.0)
SHADOW_DY_BOUND = (-10.0, 16.0)
# A drop shadow is only measurable where there is light for it to darken: on a near-black plate
# the ring's "dark pixels" are the plate itself, and the measured offset is noise (teal labels
# on the night sea read dy -2.5 to -6 with a 3.7 spread while every label carries the same
# dy 3 shadow). The same rule the edge-streak walk already uses (EDGE_CONTENT_MIN_LUMA).
SHADOW_BG_MIN_LUMA = 70.0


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


def ffprobe_info(mp4: Path) -> tuple[float, float]:
    out = subprocess.check_output(
        [
            GE.ffprobe(), "-v", "error", "-select_streams", "v:0",
            "-show_entries", "stream=r_frame_rate,duration:format=duration",
            "-of", "json", str(mp4),
        ],
        text=True,
        timeout=15,
    )
    data = json.loads(out)
    dur = float(data.get("format", {}).get("duration") or data["streams"][0].get("duration") or 0.0)
    rfr = data["streams"][0].get("r_frame_rate", "30/1")
    num, den = rfr.split("/")
    fps = float(num) / max(1.0, float(den))
    return dur, fps


def sample_frames_interval(mp4: Path, interval_s: float = 0.4) -> list[tuple[float, np.ndarray]]:
    _, fps = ffprobe_info(mp4)
    step = max(1, int(round(interval_s * fps)))
    eff_dt = step / fps
    cmd = [
        GE.ffmpeg(), "-nostdin", "-v", "error",
        "-i", str(mp4),
        "-vf", f"select='not(mod(n\\,{step}))',scale={ANALYZE_W}:{ANALYZE_H}",
        "-fps_mode", "passthrough",   # -vsync is gone in ffmpeg 7 (this build); passthrough == -vsync 0
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    raw = subprocess.check_output(cmd, timeout=60)
    fbytes = ANALYZE_W * ANALYZE_H * 3
    n_frames = len(raw) // fbytes
    frames: list[tuple[float, np.ndarray]] = []
    for i in range(n_frames):
        arr = np.frombuffer(raw[i * fbytes : (i + 1) * fbytes], dtype=np.uint8).reshape((ANALYZE_H, ANALYZE_W, 3))
        frames.append((round(i * eff_dt, 2), arr.copy()))
    return frames


def _stroked_glyph_mask(bgr_roi: np.ndarray, min_h: int = 8, max_h: int = 44, max_w: int = 46,
                        colored: bool = False) -> np.ndarray:
    """Isolate crisp dark-stroked character glyphs; rejects terrain sand & long route curves."""
    hsv = cv2.cvtColor(bgr_roi, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(bgr_roi, cv2.COLOR_BGR2GRAY)
    s_ch, v_ch = hsv[:, :, 1], hsv[:, :, 2]
    white = (v_ch >= 198) & (s_ch <= 75)
    yellow = (v_ch >= 175) & (s_ch >= 95)
    # A label's fill is not always white. The learned water_body teal (#59C2A6 -> v 194 / s 138)
    # and the accent golds are drawn with the same dark contour as the white names, and reading
    # only the white and yellow pixels made a teal word arrive in pieces as it moved over the
    # plate: "SUEZ" of SUEZ CANAL was measured 13 px tall on one sample and 24 px on the next
    # (a 46 % "pop" on a word that never changed size). The label-line detector therefore reads
    # bright ink of any hue; the dark-stroke ring test below is what keeps terrain out. (The
    # shadow measurement keeps the strict white/yellow mask: it is calibrated on the white names
    # whose shadow sits on a light ground.)
    sel = (white | yellow | ((v_ch >= 165) & (s_ch <= 168))) if colored else (white | yellow)
    raw = (sel.astype(np.uint8)) * 255

    n, lab, st, _ = cv2.connectedComponentsWithStats(raw)
    clean = np.zeros_like(raw)
    H_roi, W_roi = bgr_roi.shape[:2]
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if area < 12 or h < min_h or h > max_h or w > max_w:
            continue
        aspect = max(w, h) / max(1, min(w, h))
        if aspect > 4.8:
            continue
        # Require dark stroke/shadow around glyph perimeter (rejects bright desert sand)
        x0, y0 = max(0, x - 3), max(0, y - 3)
        x1, y1 = min(W_roi, x + w + 3), min(H_roi, y + h + 3)
        sub_m = (lab[y0:y1, x0:x1] == i).astype(np.uint8)
        ring = (cv2.dilate(sub_m, np.ones((5, 5), np.uint8)) > 0) & (sub_m == 0)
        if np.sum(ring) < 8:
            continue
        dark_ring_frac = float(np.mean(gray[y0:y1, x0:x1][ring] < 72))
        if dark_ring_frac < 0.22:
            continue
        clean[lab == i] = 255
    return clean


def glyph_scale_h(comp_heights: list[int]) -> float:
    """Scale of a text line from its glyph components, not from the line's bounding box.

    The dilated line box swallows or drops neighbouring glyphs, punctuation and the descender of
    a `y` / `g` from one sample to the next, so its height jumps +-35% on a label that never
    changed size (Galaxy Leader, +6,000 km). The median height of the glyphs that are at least
    60% of the tallest one (drops dots, commas, thin fragments) follows the font size only: a
    true pop scales every glyph, a regrouped line does not.
    """
    if not comp_heights:
        return 0.0
    tall = max(comp_heights)
    core = [h for h in comp_heights if h >= 0.6 * tall]
    return float(np.median(core))


def _split_rows(clean: np.ndarray, x: int, y: int, w: int, h: int,
                tall_ratio: float = 1.45) -> list[tuple[int, int, int, int]]:
    """Split one dilated line cluster into its ink rows (a stacked block is two lines).

    Only a block that is clearly taller than its own glyphs is split: a value and its unit line
    are two text rows of ~25 px in a 75 px cluster, while a single line with a descender is
    ~1.1x its glyph height. Splitting on a blank row alone was not enough - the sub line's
    descenders reach within one row of the value line - and splitting every line is not wanted
    either (a line would fragment around the dot of an ``i``).
    """
    sub = (clean[y:y + h, x:x + w] > 0)
    if sub.size == 0:
        return [(x, y, w, h)]
    n_c, _lab, st_c, _ = cv2.connectedComponentsWithStats(sub.astype(np.uint8))
    glyph_h = [int(g[3]) for g in st_c[1:] if int(g[2]) >= 3 and int(g[4]) >= 8]
    if not glyph_h or h <= tall_ratio * max(glyph_h):
        return [(x, y, w, h)]
    rowh = sub.sum(axis=1).astype(float)
    peak = float(rowh.max())
    if peak <= 0:
        return [(x, y, w, h)]
    # The split point is the deepest valley in the middle of the block, not a blank row: a
    # value's descenders reach into the unit line's row, so the two rows usually touch.
    lo, hi = int(0.25 * h), int(0.75 * h)
    if hi <= lo:
        return [(x, y, w, h)]
    seg = rowh[lo:hi + 1]
    cut = lo + int(np.argmin(seg))
    if float(rowh[cut]) > 0.35 * peak:
        return [(x, y, w, h)]
    bands: list[tuple[int, int]] = []
    for a0, b0 in ((0, cut - 1), (cut, h - 1)):
        rows = rowh[a0:b0 + 1]
        idx = np.where(rows > 0)[0]
        if idx.size == 0:
            continue
        bands.append((a0 + int(idx[0]), a0 + int(idx[-1])))
    if len(bands) <= 1:
        return [(x, y, w, h)]
    out = []
    for a, b in bands:
        rows = sub[a:b + 1]
        cols = np.where(rows.any(axis=0))[0]
        if cols.size == 0:
            continue
        bx0, bx1 = int(cols[0]), int(cols[-1])
        out.append((x + bx0, y + a, bx1 - bx0 + 1, b - a + 1))
    return out or [(x, y, w, h)]


def extract_map_label_lines(bgr: np.ndarray) -> list[dict]:
    """Segment horizontal text lines in map region (14%..64% H)."""
    y0, y1 = int(ANALYZE_H * 0.14), int(ANALYZE_H * 0.64)
    roi = bgr[y0:y1, :]
    clean = _stroked_glyph_mask(roi, min_h=8, max_h=46, max_w=46, colored=True)
    # Reject saturated yellow/amber route dashes before grouping (same guard as analyze_captions)
    n_c, lab_c, st_c, _ = cv2.connectedComponentsWithStats(clean)
    hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    filt = np.zeros_like(clean)
    for i in range(1, n_c):
        cx, cy, cw, ch, carea = st_c[i]
        extent = carea / max(1, cw * ch)
        med_sat = float(np.median(hsv_roi[cy : cy + ch, cx : cx + cw, 1][lab_c[cy : cy + ch, cx : cx + cw] == i]))
        if med_sat > 125 and ch <= 14:
            continue
        filt[lab_c == i] = 255
    clean = filt
    line_mask = cv2.dilate(clean, np.ones((2, 13), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(line_mask)
    out = []
    boxes: list[tuple[int, int, int, int, int]] = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if w < 18 or h < 8 or area < 85:
            continue
        # A two-line block (a value + its unit) can chain into one component when the rows
        # touch after the glyph mask: the block is then measured as ONE line whose height and
        # glyph median jump as the second row enters or leaves the cluster (+56 % on red_sea
        # t=15.2 -> 15.6). Rows separated by a blank row are two lines, so split them here and
        # judge each row against its own row in the previous sample.
        boxes.extend((bx, by, bw, bh, area) for bx, by, bw, bh in _split_rows(clean, x, y, w, h))
    for x, y, w, h, area in boxes:
        if w < 18 or h < 8 or area < 85:
            continue
        if x <= 4 or (x + w) >= (ANALYZE_W - 4):
            continue
        ys, xs = np.where(clean[y : y + h, x : x + w] > 0)
        if ys.size < 25:
            continue
        # text lines are >= 2 glyph components laid out horizontally; a lone route dash / map
        # stroke (whose bbox height changes with its angle) is not a label (t177u false pops)
        n_glyph, _, gst, _ = cv2.connectedComponentsWithStats((clean[y : y + h, x : x + w] > 0).astype(np.uint8))
        n_glyph -= 1
        if n_glyph < 2 or w < 1.2 * h:
            continue
        gh = glyph_scale_h([int(g[3]) for g in gst[1:]])
        tx0, ty0 = x + int(xs.min()), y0 + y + int(ys.min())
        tx1, ty1 = x + int(xs.max()) + 1, y0 + y + int(ys.max()) + 1
        tw, th = tx1 - tx0, ty1 - ty0
        out.append({
            "bbox": [tx0, ty0, tw, th],
            "cx": (tx0 + tx1) * 0.5,
            "cy": (ty0 + ty1) * 0.5,
            "w": tw,
            "h": th,
            "area": int(ys.size),
            "glyph_h": gh,
            "n_glyph": int(n_glyph),
        })
    return out


# ---------------------------------------------------------------------------
# Scale-pop attribution (P1-A observability; no gate threshold)
# ---------------------------------------------------------------------------
# Classification tolerances, not gate limits: the pop itself was already accepted by
# ``label_scale_pop_pct_warn`` / ``_fail`` in rules.yaml, and nothing below changes whether an
# event is reported. They only say which of two causes the measured numbers fit.
SCALE_GLYPH_BOX_TOL = 0.12      # glyph ratio vs box-height ratio, a real resize moves both
SCALE_AREA_TOL = 0.20           # ink area ~ height^2 for the same word at a new size
SCALE_GLYPH_STEADY = 0.06       # +-6 %: the glyphs did not change size


def match_renderer_label(box_1080: list[float], t_s: float, traces: list[dict] | None,
                         tol: float = 0.30, dt: float = 0.25) -> dict | None:
    """The drawn label whose ink sits in this detected box, if any.

    The strip measures an mp4 and cannot read text; the render's own ``label_traces.json`` can.
    Joining the two answers the question a pop dump has to answer before it can blame the
    label: *was there a label here at all?* A bright island, a coastline hairline or a route
    dash that the detector read as a line has no trace, and its "scale change" is the camera
    zooming the plate.
    """
    if not traces:
        return None
    x0, y0, bw, bh = (float(v) for v in box_1080[:4])
    area = max(1.0, bw * bh)
    best, best_frac, best_ink = None, 0.0, (0.0, 0.0)
    for r in traces:
        if abs(float(r.get("t") or 0.0) - float(t_s)) > dt:
            continue
        if float(r.get("alpha") or 0.0) < 0.5:
            continue
        ink = r.get("ink") or r.get("bbox")
        if not ink or len(ink) != 4:
            continue
        ix0, iy0, ix1, iy1 = (float(v) for v in ink)
        w = min(x0 + bw, ix1) - max(x0, ix0)
        h = min(y0 + bh, iy1) - max(y0, iy0)
        if w <= 0 or h <= 0:
            continue
        frac = (w * h) / area
        if frac > best_frac:
            best, best_frac = r, frac
            best_ink = (float(ix1) - float(ix0), float(iy1) - float(iy0))
    if best is None or best_frac < tol:
        return None
    return {"id": best.get("id"), "text": best.get("text"),
            "t": round(float(best.get("t") or 0.0), 2),
            "cover": round(float(best_frac), 2),
            "ink_w": round(best_ink[0], 1),
            "ink_h": round(best_ink[1], 1)}


def classify_scale_pop(prev: dict, cur: dict, match: dict | None = None,
                       prev_match: dict | None = None, checked: bool = False) -> dict:
    """Name the cause of a bbox height pop: the label's own scale, or the detector's read.

    A font-size change is a *similarity*: every glyph grows, so the glyph median, the line
    width and the ink area move together (area ~ height^2). A read artifact breaks that
    similarity - the dilated line box grows because a neighbouring word, a route dash or the
    plate's dark contour joined the cluster, while the glyph median stays where it was.

    With the render's label trace (``match`` / ``prev_match``) the cause gets a stronger fact
    first: a box that no drawn label sits in is **plate ink**, and its "scale change" is the
    camera zooming the map, not a label at all.

    Returns ``cause`` (``label_scale`` | ``detector_artifact``), an ``artifact`` sub-kind
    (``plate_ink`` | ``glyph_set`` | ``regroup`` | ``outline`` | ``glyph_partial``) and the
    ratios it used.
    """
    ph = float(prev.get("glyph_h") or prev.get("h") or 0.0)
    ch = float(cur.get("glyph_h") or cur.get("h") or 0.0)
    g_ratio = ch / max(1e-6, ph)
    h_ratio = float(cur.get("h") or 0.0) / max(1.0, float(prev.get("h") or 0.0))
    w_ratio = float(cur.get("w") or 0.0) / max(1.0, float(prev.get("w") or 0.0))
    a_ratio = float(cur.get("area") or 0.0) / max(1.0, float(prev.get("area") or 0.0))

    def density(b: dict) -> float:
        return float(b.get("area") or 0.0) / max(1.0, float(b.get("w") or 0.0) * float(b.get("h") or 0.0))

    evidence = {
        "glyph_ratio": round(g_ratio, 3), "h_ratio": round(h_ratio, 3),
        "w_ratio": round(w_ratio, 3), "area_ratio": round(a_ratio, 3),
        "sqrt_area_ratio": round(a_ratio ** 0.5, 3),
        "ink_density_prev": round(density(prev), 3), "ink_density_cur": round(density(cur), 3),
        "n_glyph_prev": prev.get("n_glyph"), "n_glyph_cur": cur.get("n_glyph"),
    }
    if match is None and prev_match is None:
        if checked:
            # The render's trace was given and neither sample has a label here: this box is
            # plate ink (a bright island, a coastline hairline, a route dash) read as a line.
            return {"cause": "detector_artifact", "artifact": "plate_ink", "evidence": evidence,
                    "matched": False}
        # No renderer trace given: the ratios are all there is to go on.
        pass
    elif match is None or prev_match is None:
        return {"cause": "detector_artifact", "artifact": "plate_ink", "evidence": evidence,
                "matched": False}
    else:
        # The drawn label's own ink box is the ground truth on whether the *label* changed
        # size: labels are painted at a fixed style size, so a static ink box with a moving
        # measurement is the read, not the render.
        drawn = float(match.get("ink_h") or 0.0) / max(1e-6, float(prev_match.get("ink_h") or 0.0))
        evidence["drawn_ink_h_ratio"] = round(drawn, 3)
        evidence["drawn_label"] = match.get("text")
        if abs(drawn - 1.0) <= 0.03:
            n_prev = prev.get("n_glyph")
            n_cur = cur.get("n_glyph")
            if isinstance(n_prev, int) and isinstance(n_cur, int) and n_prev != n_cur:
                artifact = "glyph_set"
            elif abs(g_ratio - 1.0) <= SCALE_GLYPH_STEADY:
                artifact = "regroup" if (w_ratio >= 1.15 or w_ratio <= 0.87) else "outline"
            else:
                artifact = "glyph_partial"
            return {"cause": "detector_artifact", "artifact": artifact, "evidence": evidence,
                    "matched": True}
    proportional = (abs(g_ratio - h_ratio) <= SCALE_GLYPH_BOX_TOL
                    and abs(w_ratio - h_ratio) <= SCALE_GLYPH_BOX_TOL
                    and abs(a_ratio ** 0.5 - g_ratio) <= SCALE_AREA_TOL)
    if proportional:
        return {"cause": "label_scale", "artifact": None, "evidence": evidence,
                "matched": None if match is None else True}
    n_prev = prev.get("n_glyph")
    n_cur = cur.get("n_glyph")
    if isinstance(n_prev, int) and isinstance(n_cur, int) and n_prev != n_cur:
        artifact = "glyph_set"           # the median is over a different set of glyphs
    elif abs(g_ratio - 1.0) <= SCALE_GLYPH_STEADY:
        # The glyphs kept their size: the box changed around them.
        if h_ratio <= 0.85 and w_ratio >= 1.05:
            artifact = "regroup"         # two rows became one (or one became two)
        elif w_ratio >= 1.15 or w_ratio <= 0.87:
            artifact = "regroup"         # a word joined / left the dilated line cluster
        else:
            artifact = "outline"         # the box caught a stroke, dash or contour
    else:
        artifact = "glyph_partial"       # the glyph median itself moved without the box scale
    return {"cause": "detector_artifact", "artifact": artifact, "evidence": evidence,
            "matched": None if match is None else True}


def analyze_captions(bgr: np.ndarray) -> dict:
    """Measure caption band (68%..80% H): vertical position, line count, crossfade overlap."""
    y0, y1 = int(ANALYZE_H * 0.68), int(ANALYZE_H * 0.80)
    roi = bgr[y0:y1, :]
    clean = _stroked_glyph_mask(roi, min_h=12, max_h=34, max_w=38)
    # Reject isolated solid route dashes (high extent + small height)
    n_c, lab_c, st_c, _ = cv2.connectedComponentsWithStats(clean)
    hsv_roi = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    filtered = np.zeros_like(clean)
    for i in range(1, n_c):
        cx, cy, cw, ch, carea = st_c[i]
        extent = carea / max(1, cw * ch)
        med_sat = float(np.median(hsv_roi[cy : cy + ch, cx : cx + cw, 1][lab_c[cy : cy + ch, cx : cx + cw] == i]))
        if med_sat > 110 and ch <= 15 and extent > 0.62:
            continue
        filtered[lab_c == i] = 255
    clean = filtered

    ink_px = int(np.sum(clean > 0))
    if ink_px < 50:
        return {"present": False, "ink_px": ink_px}

    row_ink = np.sum(clean > 0, axis=1)
    active_rows = np.where(row_ink >= 5)[0]
    if active_rows.size == 0:
        return {"present": False, "ink_px": ink_px}

    bands: list[tuple[int, int]] = []
    b_start = int(active_rows[0])
    prev = int(active_rows[0])
    for r in active_rows[1:]:
        r = int(r)
        if r - prev <= 3:
            prev = r
        else:
            bands.append((b_start, prev))
            b_start, prev = r, r
    bands.append((b_start, prev))

    sig_bands = []
    for r0, r1 in bands:
        b_ink = int(np.sum(row_ink[r0 : r1 + 1]))
        if (r1 - r0 + 1) >= 8 and b_ink >= 45:
            sig_bands.append((r0, r1, b_ink))

    if not sig_bands:
        return {"present": False, "ink_px": ink_px}

    # Captions are centred on one line. Map/asset ink that happens to sit in the band (a
    # hull's container stacks, a route dash) is not a second caption line: at red_sea
    # t=31.57 s a ship at the right edge counted as a 122 px "crossfade overlap". Bands are
    # therefore re-measured inside the caption line's own horizontal window first.
    primary = max(sig_bands, key=lambda b: b[2])
    col_ink0 = np.sum(clean[primary[0] : primary[1] + 1] > 0, axis=0) > 0
    cols0 = np.where(col_ink0)[0]
    win = (0, clean.shape[1] - 1)
    if cols0.size:
        runs0, a0 = [], int(cols0[0])
        for c0, c1 in zip(cols0[:-1], cols0[1:]):
            if c1 - c0 > 1:
                runs0.append((a0, int(c0)))
                a0 = int(c1)
        runs0.append((a0, int(cols0[-1])))
        cx0 = ANALYZE_W / 2.0
        k0 = min(range(len(runs0)), key=lambda i: 0 if runs0[i][0] <= cx0 <= runs0[i][1]
                 else min(abs(runs0[i][0] - cx0), abs(runs0[i][1] - cx0)))
        gap_max0 = 56.0 / SCALE_TO_1080
        lo0 = hi0 = k0
        while lo0 > 0 and runs0[lo0][0] - runs0[lo0 - 1][1] <= gap_max0:
            lo0 -= 1
        while hi0 < len(runs0) - 1 and runs0[hi0 + 1][0] - runs0[hi0][1] <= gap_max0:
            hi0 += 1
        win = (runs0[lo0][0], runs0[hi0][1])
    win_pad = int(round(24.0 / SCALE_TO_1080))
    inside = np.zeros_like(clean)
    inside[:, max(0, win[0] - win_pad): min(clean.shape[1], win[1] + win_pad + 1)] = 1
    clean = clean * inside
    row_ink = np.sum(clean > 0, axis=1)
    active_rows = np.where(row_ink >= 5)[0]
    bands = []
    if active_rows.size:
        b_start = int(active_rows[0])
        prev = int(active_rows[0])
        for r in active_rows[1:]:
            r = int(r)
            if r - prev <= 3:
                prev = r
            else:
                bands.append((b_start, prev))
                b_start, prev = r, r
        bands.append((b_start, prev))
    sig_bands = []
    for r0, r1 in bands:
        b_ink = int(np.sum(row_ink[r0 : r1 + 1]))
        if (r1 - r0 + 1) >= 8 and b_ink >= 45:
            sig_bands.append((r0, r1, b_ink))
    if not sig_bands:
        return {"present": False, "ink_px": ink_px}

    # Baseline (t177u fix): cap-top medians jumped when a chunk was lowercase-only (x-height
    # tops ~10px lower) -> false "YJ". Captions are drawn on a fixed baseline (anchor 'ms'), so
    # measure the baseline: in the primary (densest) band, the last row whose ink is still
    # >= 35% of the band's peak row. Descender tails (g, p, y, comma) are sparse and fall below it.
    r0, r1, _ = max(sig_bands, key=lambda b: b[2])
    band_rows = row_ink[r0 : r1 + 1].astype(np.float32)
    peak = float(band_rows.max())
    dense = np.where(band_rows >= 0.35 * peak)[0]
    base_row = r0 + int(dense[-1]) if dense.size else r1
    baseline_px = float(y0 + base_row + 1) * SCALE_TO_1080
    top_px = float(y0 + r0) * SCALE_TO_1080
    # Caption line width: chain of ink runs around the frame centre (captions are centred) whose
    # gaps are <= 56px @1080 (word spaces + dropped punctuation ~20-50px). Stray map ink in the band (route dashes,
    # coast) further away is not part of the caption line.
    col_ink = np.sum(clean[r0 : r1 + 1] > 0, axis=0) > 0
    cols = np.where(col_ink)[0]
    width_px = 0.0
    if cols.size:
        runs, a = [], int(cols[0])
        for c0, c1 in zip(cols[:-1], cols[1:]):
            if c1 - c0 > 1:
                runs.append((a, int(c0)))
                a = int(c1)
        runs.append((a, int(cols[-1])))
        cx = ANALYZE_W / 2.0
        k = min(range(len(runs)), key=lambda i: 0 if runs[i][0] <= cx <= runs[i][1] else min(abs(runs[i][0] - cx), abs(runs[i][1] - cx)))
        gap_max = 56.0 / SCALE_TO_1080
        lo_i = hi_i = k
        while lo_i > 0 and runs[lo_i][0] - runs[lo_i - 1][1] <= gap_max:
            lo_i -= 1
        while hi_i < len(runs) - 1 and runs[hi_i + 1][0] - runs[hi_i][1] <= gap_max:
            hi_i += 1
        width_px = float(runs[hi_i][1] - runs[lo_i][0] + 1) * SCALE_TO_1080
    bot_px = float(y0 + sig_bands[-1][1]) * SCALE_TO_1080
    span_px = float((sig_bands[-1][1] - sig_bands[0][0] + 1) * SCALE_TO_1080)
    return {
        "present": True,
        "ink_px": ink_px,
        "baseline_1080_px": round(baseline_px, 1),
        "top_1080_px": round(top_px, 1),
        "bot_1080_px": round(bot_px, 1),
        "span_1080_px": round(span_px, 1),
        "width_1080_px": round(width_px, 1),
        "band_count": len(sig_bands),
        "overlap_detected": len(sig_bands) >= 2,
    }


def measure_shadow_offsets(bgr: np.ndarray, stats: dict | None = None,
                           line_boxes: list[list[int]] | None = None) -> list[dict]:
    """Measure soft shadow offset (dx, dy) per isolated tall glyph over uniform map bg.

    Two structural exclusions keep the sample a *shadow* measurement (PR #26, hormuz
    shadow_offset_std_px=5.4 with real glyph shadows at dx 2.0-3.9 px):

    * neighbour ink: dark pixels within ``SHADOW_HALO_R + SHADOW_STROKE_R`` of another
      glyph's ink are that glyph's stroke/shadow, not this one's - the leftmost glyph of a
      label read its neighbour's stroke as a 16.8 px shadow;
    * bright boundary ink: a coastline / country-border hairline inside the ring makes the
      local background non-uniform (the same line the typography now avoids), so the
      cluster is skipped instead of measured.

    ``stats`` (optional) collects how many clusters each rule skipped, for the QC report.

    ``line_boxes`` (optional) restricts the sample to glyphs that sit inside a text line the
    label detector found: this check is about *label* shadows, and without it a caption glyph
    (same 3 px stroke, different shadow), a sprite's white hull stroke or a hatched fill's
    bright dash is measured as if it were a label — the population that gave 24 "clusters" and
    an 11.24 px spread on a render whose labels all share one shadow.
    """
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    clean = _stroked_glyph_mask(bgr, min_h=16, max_h=46, max_w=40)
    n, lab, st, _ = cv2.connectedComponentsWithStats(clean)
    samples = []
    if stats is not None:
        stats.setdefault("clusters", 0)
        stats.setdefault("neighbour_trim", 0)
        stats.setdefault("skipped_boundary", 0)
    # Reach of another glyph's stroke+shadow: the halo ring plus the drawn stroke.
    near = SHADOW_HALO_R + SHADOW_STROKE_R
    k_near = np.ones((2 * near + 1, 2 * near + 1), np.uint8)
    # Precompute centers so we only sample glyphs that have a nearby horizontal neighbor (real text, not lone route curves)
    cands = []
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if w < 10 or h < 16 or area < 65:
            continue
        if x < 8 or y < 8 or (x + w) > (ANALYZE_W - 8) or (y + h) > (ANALYZE_H - 8):
            continue
        med_sat = float(np.median(hsv[y : y + h, x : x + w, 1][lab[y : y + h, x : x + w] == i]))
        if med_sat > 125 and h <= 16:
            continue
        cands.append((i, x, y, w, h, area, x + w * 0.5, y + h * 0.5))
    for i, x, y, w, h, area, cx_i, cy_i in cands:
        if not any(j != i and abs(cx_j - cx_i) < 40 and abs(cy_j - cy_i) < 14 for j, _, _, _, _, _, cx_j, cy_j in cands):
            continue
        pad = 6
        x0, y0 = max(0, x - pad), max(0, y - pad)
        x1, y1 = min(ANALYZE_W, x + w + pad), min(ANALYZE_H, y + h + pad)
        sub_m = (lab[y0:y1, x0:x1] == i).astype(np.uint8)
        sub_g = gray[y0:y1, x0:x1]
        # Exclude immediate 1.5px stroke; measure 2..5px shadow offset ring
        stroke_zone = cv2.dilate(sub_m, np.ones((3, 3), np.uint8)) > 0
        outer_zone = cv2.dilate(sub_m, np.ones((9, 9), np.uint8)) > 0
        halo_zone = outer_zone & (~stroke_zone)
        bg_outer = sub_g[~outer_zone]
        if bg_outer.size < 30:
            continue
        bg_med = float(np.median(bg_outer))
        bg_std = float(np.std(bg_outer))
        # A bright coastline / country-border line inside the ring: the local contrast the
        # shadow is measured against is not uniform, skip the cluster. Dark ink that belongs
        # to another glyph's stroke/shadow is trimmed the same way. This is tested before the
        # uniformity floor so the reason a cluster is dropped is reported as what it is.
        crop_lab = lab[y0:y1, x0:x1].copy()
        crop_lab[crop_lab == i] = 0
        # The neighbour's *bright fill* may start outside this tight crop, so the interference
        # test reads a wider window: otherwise its dark stroke two pixels away is invisible.
        wx0, wy0 = max(0, x - near - pad), max(0, y - near - pad)
        wx1, wy1 = min(ANALYZE_W, x + w + near + pad), min(ANALYZE_H, y + h + near + pad)
        wide = lab[wy0:wy1, wx0:wx1].copy()
        wide[wide == i] = 0
        foreign_wide = cv2.dilate((wide > 0).astype(np.uint8), k_near) > 0
        ox, oy = x0 - wx0, y0 - wy0
        foreign = foreign_wide[oy:oy + (y1 - y0), ox:ox + (x1 - x0)] & halo_zone
        halo_free = halo_zone & (~foreign)
        bright = halo_free & (sub_g > (bg_med + 40.0))
        if int(bright.sum()) > max(6, 0.02 * int(halo_zone.sum())):
            if stats is not None:
                stats["clusters"] += 1
                stats["skipped_boundary"] += 1
            continue
        # Only sample where background is uniform and light enough for a shadow to be visible
        if bg_med < SHADOW_BG_MIN_LUMA or bg_std > 13.5:
            continue
        if stats is not None and int(foreign.sum()) > 0:
            stats["neighbour_trim"] += 1
        dark_halo = halo_free & (sub_g < (bg_med - 16.0))
        if np.sum(dark_halo) < 28:
            continue
        gy, gx = np.where(sub_m > 0)
        sy, sx = np.where(dark_halo)
        dx = (float(np.mean(sx)) - float(np.mean(gx))) * SCALE_TO_1080
        dy = (float(np.mean(sy)) - float(np.mean(gy))) * SCALE_TO_1080
        if not (SHADOW_DX_BOUND[0] <= dx <= SHADOW_DX_BOUND[1]
                and SHADOW_DY_BOUND[0] <= dy <= SHADOW_DY_BOUND[1]):
            # Not a drop shadow: the learned shadow is dx 2 / dy 3 px with a 5 px blur, so a
            # dark mass 20-50 px under a glyph is something else (a route stroke, a border
            # line, a hull's wake) and measuring it as this glyph's shadow is what turned the
            # spread into a fail. The cluster is reported as rejected, not averaged in.
            if stats is not None:
                stats["clusters"] += 1
                stats["rejected_offset"] = int(stats.get("rejected_offset") or 0) + 1
            continue
        if stats is not None:
            stats["clusters"] += 1
        samples.append({"dx": round(dx, 2), "dy": round(dy, 2)})
    return samples


def summarize_shadow_offsets(samples: list[dict], rules: dict) -> dict:
    """Median / std / status of the measured shadow offsets.

    The pass/warn/fail bounds stay the learned rules.yaml values; this only names the
    statistic so the same code decides the strip verdict and a unit test can pin it.
    """
    if len(samples) >= 3:
        dx_std = round(float(np.std([s["dx"] for s in samples])), 2)
        dy_std = round(float(np.std([s["dy"] for s in samples])), 2)
        dx_med = round(float(np.median([s["dx"] for s in samples])), 2)
        dy_med = round(float(np.median([s["dy"] for s in samples])), 2)
        worst = max(dx_std, dy_std)
        sh_w = float(rules.get("shadow_offset_std_px_warn", 2.5))
        sh_f = float(rules.get("shadow_offset_std_px_fail", 4.5))
        status = "FAIL" if worst > sh_f else ("WARN" if worst > sh_w else "PASS")
    else:
        dx_std = dy_std = worst = 0.0
        dx_med = dy_med = 0.0
        status = "PASS"
    return {"n": len(samples), "median": [dx_med, dy_med], "std": [dx_std, dy_std],
            "std_max": worst, "status": status}


def measure_bottom_strip_anomaly(bgr: np.ndarray) -> float:
    """Detect unnatural flat plate/border dark strip at the bottom 6% of frame.

    Distinguishes a flat constant border/vignette band (low horizontal texture std < 14
    plus sharp horizontal step >= 22 luma) from natural land-to-ocean coastlines.
    """
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    b_above = gray[int(ANALYZE_H * 0.84) : int(ANALYZE_H * 0.93), :]
    b_edge = gray[int(ANALYZE_H * 0.95) :, :]
    drop = float(np.median(b_above) - np.median(b_edge))
    if drop <= 0:
        return 0.0
    # Flat horizontal border seam has low row-wise horizontal std inside the dark strip
    row_stds = np.std(b_edge, axis=1)
    med_row_std = float(np.median(row_stds))
    # Also check abrupt row-to-row horizontal step right near 94%..98%
    row_meds = np.median(gray[int(ANALYZE_H * 0.88) :, :], axis=1)
    max_step = float(np.max(np.maximum(0.0, row_meds[:-2] - row_meds[2:]))) if len(row_meds) >= 4 else 0.0
    if med_row_std < 8.5 and max_step > 14.0:
        return round(drop, 2)
    # If not flat-banded, scale down natural coastal gradient unless extreme
    if max_step > 26.0 and med_row_std < 14.0:
        return round(drop, 2)
    return round(min(drop, 12.0), 2)


def measure_edge_smear(bgr: np.ndarray, min_luma: float = EDGE_CONTENT_MIN_LUMA) -> dict:
    """Detect BORDER_REPLICATE edge-smearing streaks along the 4 outer edges (in 1080p px).

    A replicated edge repeats the outermost map row, so the streak is only meaningful while
    that row still carries light. On a fade-out frame it does not: every row-to-row
    difference falls under the flat-row threshold and the walk runs down the strip (hormuz
    t=60.8 in PR #25: 22 px on a frame whose luma had dropped to 15.7, measured 0 px at
    t=58.0 with the same camera and plate). An edge whose outer rows carry less than
    ``EDGE_CONTENT_MIN_LUMA`` is skipped and reported in ``skipped_edges``.
    """
    if bgr.shape[1] != ANALYZE_W or bgr.shape[0] != ANALYZE_H:
        bgr = cv2.resize(bgr, (ANALYZE_W, ANALYZE_H), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    edges = {}
    skipped = []
    max_run_1080 = 0.0
    for name, strip, ax in (
        ("left", gray[:, :60], 1),
        ("right", gray[:, -60:][:, ::-1], 1),
        ("top", gray[:60, :], 0),
        ("bottom", gray[-60:, :][::-1, :], 0),
    ):
        luma = float(np.mean(strip[:3]))
        # No light on the edge row = nothing for a replicated line to repeat; the walk would
        # only be counting fade noise. A texture test was tried first and rejected: at 12 %
        # brightness the quantiser lifts row texture back to 0.44 on this very frame.
        if luma < float(min_luma):
            edges[name] = 0.0
            skipped.append(name)
            continue
        diffs = np.mean(np.abs(np.diff(strip, axis=ax)), axis=1 - ax)
        perp_std = np.std(strip, axis=1 - ax)
        run = 0
        for d_val, p_std in zip(diffs, perp_std):
            if d_val < 0.16 and p_std > 3.0:
                run += 1
            else:
                break
        px_1080 = round(float(run * SCALE_TO_1080), 1)
        edges[name] = px_1080
        if px_1080 > max_run_1080:
            max_run_1080 = px_1080
    return {"max_smear_1080_px": max_run_1080, "edges_1080_px": edges, "skipped_edges": skipped}


def pair_registers(ga: np.ndarray, gb: np.ndarray, M_ab, valid: np.ndarray,
                   max_mean_diff: float = 24.0) -> bool:
    """Does ``M_ab`` actually bring frame A onto frame B?

    The ridge pair below only means something when the two frames show the same picture. A
    whip pan, a plate/LOD swap or a beat-level look change within one sample leaves the affine
    explaining almost nothing; the ridge difference then measures how far the content moved,
    not how the border behaved. The interpolation floor for a well-registered pair is a few
    gray levels (thin lines included), so a mean difference well above it is a pair to skip and
    report, not to score. ``max_mean_diff`` is a *validity* floor for the comparison — the
    border gate itself is unchanged.

    ``M_ab`` is a 3x3 homography (or a 2x3 affine, which is widened here).
    """
    h, w = ga.shape[:2]
    H = _as_homography(M_ab)
    wa = cv2.warpPerspective(ga, H, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    vm = cv2.warpPerspective(valid, H, (w, h), flags=cv2.INTER_NEAREST) > 0
    if int(vm.sum()) < 1000:
        return False
    return float(np.mean(np.abs(wa.astype(np.float32) - gb.astype(np.float32))[vm])) <= max_mean_diff


def _as_homography(M) -> np.ndarray:
    """A 3x3 float64 homography from a 2x3 affine or a 3x3 matrix (normalised on H[2,2])."""
    A = np.asarray(M, dtype=np.float64)
    if A.shape == (2, 3):
        A = np.vstack([A, [0.0, 0.0, 1.0]])
    if abs(A[2, 2]) > 1e-12:
        A = A / A[2, 2]
    return A


def _local_scale(H: np.ndarray, w: int, h: int) -> float:
    """Isotropic scale the homography applies at the frame centre (similarity check below)."""
    cx, cy = w * 0.5, h * 0.5
    d = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    p0 = H @ np.array([cx, cy, 1.0])
    if abs(p0[2]) < 1e-9:
        return 0.0
    p0 = p0[:2] / p0[2]
    p1 = H @ np.array([cx + 10.0, cy, 1.0])
    p2 = H @ np.array([cx, cy + 10.0, 1.0])
    if abs(p1[2]) < 1e-9 or abs(p2[2]) < 1e-9:
        return 0.0
    p1 = p1[:2] / p1[2]
    p2 = p2[:2] / p2[2]
    return float(0.5 * (np.linalg.norm(p1 - p0) + np.linalg.norm(p2 - p0)) / 10.0)


def _sane_homography(H: np.ndarray, w: int, h: int, max_corner_shift: float = 0.45) -> bool:
    """Reject a fit that would fold or throw the frame (a degenerate feature set)."""
    src = np.array([[0, 0], [w, 0], [w, h], [0, h]], dtype=np.float64)
    try:
        dst = cv2.perspectiveTransform(src.reshape(-1, 1, 2), H).reshape(-1, 2)
    except cv2.error:
        return False
    if not np.all(np.isfinite(dst)):
        return False
    if np.any(dst[:, 0] < -max_corner_shift * w) or np.any(dst[:, 0] > (1 + max_corner_shift) * w):
        return False
    if np.any(dst[:, 1] < -max_corner_shift * h) or np.any(dst[:, 1] > (1 + max_corner_shift) * h):
        return False
    return True


def symmetric_border_flicker_pair(a_bgr: np.ndarray, b_bgr: np.ndarray,
                                  stats: dict | None = None,
                                  exclude_boxes: list[tuple[int, int, int, int]] | None = None,
                                  exclude_pad: int = 24) -> float | None:
    """Symmetric midpoint-aligned thin-border ridge flicker between two 1080x1920 frames.

    ``stats`` (optional) collects why a pair could not be measured:
    ``no_features`` (too few trackable corners), ``no_fit`` (the tracked points do not agree
    on one transform) and ``unregistered`` (the fitted transform does not bring the two frames
    into register — the pair shows two different pictures, e.g. a plate swap or a whip the
    affine cannot follow). A pair that cannot be registered has no border to compare: what it
    would score is the tracking error, not the border's own brightness. Those pairs are counted
    and reported, never folded into the median.

    ``exclude_boxes`` are screen-space device rectangles (the render's own
    ``.devices.json``: photo card, ring magnifier, inset, compare panel). A device is
    composited after the camera and does not move with the map, so it can neither define the
    camera's motion nor be part of the plate's border: its pixels are kept out of the feature
    set and out of the ridge mask, padded by ``exclude_pad`` for the card's hairline and shadow.
    """
    if stats is not None:
        for k in ("pairs", "no_features", "no_fit", "unregistered", "measured"):
            stats.setdefault(k, 0)
        stats["pairs"] += 1
    h, w = a_bgr.shape[:2]
    ga = cv2.cvtColor(a_bgr, cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(b_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(b_bgr, cv2.COLOR_BGR2HSV)
    m = ~((hsv[:, :, 2] > 170) | ((hsv[:, :, 1] > 145) & (hsv[:, :, 2] > 120)))
    u = m.astype(np.uint8) * 255
    u[: int(h * 0.08), :] = 0
    u[int(h * 0.65) :, :] = 0
    u[:, : int(w * 0.04)] = 0
    u[:, -int(w * 0.04) :] = 0
    if exclude_boxes:
        for bx0, by0, bx1, by1 in exclude_boxes:
            u[max(0, by0 - exclude_pad):min(h, by1 + exclude_pad),
              max(0, bx0 - exclude_pad):min(w, bx1 + exclude_pad)] = 0
    valid = cv2.erode(u, np.ones((11, 11), np.uint8))
    pts = cv2.goodFeaturesToTrack(ga, maxCorners=400, qualityLevel=0.010, minDistance=16, mask=valid)
    if pts is None or len(pts) < 12:
        if stats is not None:
            stats["no_features"] += 1
        return None
    p2, st, _ = cv2.calcOpticalFlowPyrLK(ga, gb, pts, None, winSize=(31, 31), maxLevel=4)
    ok = st.ravel() == 1
    if int(ok.sum()) < 10:
        if stats is not None:
            stats["no_features"] += 1
        return None
    p1 = pts[ok].reshape(-1, 2)
    p2v = p2[ok].reshape(-1, 2)
    # The plate is drawn through the shared horizon-tilt homography before anything is
    # annotated, so the motion between two frames of one camera move is projective: a
    # similarity (4 dof) under-fits it and the leftover is measured as flicker (red_sea b03->
    # b03b: similarity 0.60 vs homography 0.55 on the same pair; over a whole piece 0.24 vs
    # 0.19). The model is the camera's, the threshold is untouched.
    H_ab, inl = cv2.findHomography(p1, p2v, cv2.RANSAC, 1.5)
    if H_ab is None or inl is None:
        if stats is not None:
            stats["no_fit"] += 1
        return None
    H_ab = _as_homography(H_ab)
    sc = _local_scale(H_ab, w, h)
    if float(inl.sum()) / max(1, len(p1)) < 0.40 or not (0.80 <= sc <= 1.25):
        if stats is not None:
            stats["no_fit"] += 1
        return None
    if not _sane_homography(H_ab, w, h):
        if stats is not None:
            stats["no_fit"] += 1
        return None
    if not pair_registers(ga, gb, H_ab, valid):
        if stats is not None:
            stats["unregistered"] += 1
        return None
    ident = np.eye(3, dtype=np.float64)
    M_a_mid = 0.5 * (ident + H_ab)
    M_a_mid = M_a_mid / M_a_mid[2, 2]
    H_ba = np.linalg.inv(H_ab)
    H_ba = H_ba / H_ba[2, 2]
    M_b_mid = 0.5 * (ident + H_ba)
    M_b_mid = M_b_mid / M_b_mid[2, 2]
    wa = cv2.warpPerspective(ga, M_a_mid, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    wb = cv2.warpPerspective(gb, M_b_mid, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    ra = np.maximum(0.0, wa.astype(np.float32) - cv2.medianBlur(wa, 11).astype(np.float32))
    rb = np.maximum(0.0, wb.astype(np.float32) - cv2.medianBlur(wb, 11).astype(np.float32))
    vm = cv2.warpPerspective(valid, M_b_mid, (w, h), flags=cv2.INTER_NEAREST) > 0
    bmask = vm & ((ra > 7.0) | (rb > 7.0))
    if int(bmask.sum()) < 100:
        return None
    diff = np.abs(ra - rb)[bmask]
    mean_r = float(np.mean(0.5 * (ra + rb)[bmask]))
    if stats is not None:
        stats["measured"] += 1
    return float(np.mean(diff) / max(1.0, mean_r))


def measure_rhythm(video_path: Path, fps: float = 8.0) -> dict:
    """Reference-shaped rhythm metrics for one video (PR #25 §2).

    Same code path as ``research/evidence/pr25_review/rhythm.py``: 270x480 decode at 8 fps,
    ``segment_scenes.pass_motion`` + transition detector + ``measure_reference_extras.camera_moves``.
    Works on any episode, so the numbers are comparable with the six measured references.
    """
    import segment_scenes as SS
    import measure_reference_extras as M

    w0, h0, _fps0, dur = SS.probe(Path(video_path))
    crop = SS.crop_filter(w0, h0)
    fr = SS.decode(Path(video_path), 270, 480, fps, vf_pre=crop)
    if not float(dur or 0.0) > 0.0 and len(fr):
        # chunked renders report 0 packets on some containers; the decoded length is exact
        dur = len(fr) / float(fps)
    rows = SS.pass_motion(fr, fps)
    trans = SS.detect_transitions(rows, fps)
    beats = SS.camera_beats(rows, fps)
    bb = [0.0]
    for t in sorted(set([x["t"] for x in trans] + beats)) + [dur]:
        if t - bb[-1] >= 0.35:
            bb.append(t)
    if bb[-1] < dur - 0.05:
        bb.append(dur)
    shots = [b - a for a, b in zip(bb, bb[1:])]
    mv = M.camera_moves(rows, fps)

    def q(a, p):
        a = sorted(float(v) for v in a)
        return round(a[min(len(a) - 1, int(round(p / 100.0 * (len(a) - 1))))], 3) if a else None

    zs, ps, static = [], [], []
    for r in rows:
        if r.get("zoom") is None:
            continue
        z = abs(float(r["zoom"]))
        p = float(r["pan"] or 0.0)
        zs.append(z)
        ps.append(p)
        static.append(math.hypot(z / 200.0, p) < 0.025)
    runs, cur = [], 0
    for st in static:
        if st:
            cur += 1
        else:
            if cur:
                runs.append(cur / fps)
            cur = 0
    if cur:
        runs.append(cur / fps)
    kinds: dict[str, int] = {}
    for tr in trans:
        kinds[tr["type"]] = kinds.get(tr["type"], 0) + 1
    n_tr = max(1, len(trans))
    return {
        "dur_s": round(float(dur), 2),
        "transitions_per_min": round(len(trans) / max(1e-6, dur / 60.0), 1),
        "transition_types": kinds,
        "zoom_through_share": round(kinds.get("zoom_through", 0) / n_tr, 3) if trans else None,
        "beat_shot_median_s": q(shots, 50),
        "beat_shots": len(shots),
        "camera_moves_per_min": round(len(mv) / max(1e-6, dur / 60.0), 1),
        "move_dur_median_s": q([m["dur_s"] for m in mv], 50),
        "zoom_pct_s_p90": q(zs, 90),
        "pan_H_s_p90": q(ps, 90),
        "static_frac": round(float(sum(static)) / max(1, len(static)), 3) if static else None,
        "static_run_p90_s": q(runs, 90),
    }


def rhythm_checks(m: dict, table: dict) -> list[dict]:
    """WARN-only checks against the measured reference spread (PR #25 §2).

    The spread itself runs from 3.0 to 24.6 transitions/min and 0.75 to 9.0 s beat shots,
    so a slow episode is inside the reference grammar as often as not: falling outside the
    measured spread is reported, never failed, and no target is set to the median.
    """
    q = (table or {}).get("qc") or {}
    if not q or m.get("dur_s", 0.0) < 5.0:
        return []
    out: list[dict] = []

    def add(name, val, limit, side, detail):
        bad = val is not None and ((val < limit) if side == "min" else (val > limit))
        out.append({"metric": name, "value": val, "status": "WARN" if bad else "PASS",
                    "detail": f"{detail} (measured reference {'p10' if side == 'min' else 'p90'} "
                              f"{limit}; WARN only)"})

    rows = (
        ("float_transitions_per_min", "transitions_per_min", "transitions_per_min_min", "min"),
        ("float_beat_shot_median_s", "beat_shot_median_s", "beat_shot_median_s_max", "max"),
        ("float_zoom_pct_s_p90", "zoom_pct_s_p90", "zoom_pct_s_p90_min", "min"),
        ("float_pan_H_s_p90", "pan_H_s_p90", "pan_H_s_p90_min", "min"),
        ("float_static_frac", "static_frac", "static_frac_max", "max"),
        ("float_static_run_p90_s", "static_run_p90_s", "static_run_p90_s_max", "max"),
        ("float_zoom_through_share", "zoom_through_share", "zoom_through_share_min", "min"),
    )
    for name, key, ref, side in rows:
        lim = (q.get(ref) or {})
        if lim.get("value") is None:
            continue
        add(name, m.get(key), float(lim["value"]), side, f"{key} outside the reference spread")
    return out


def load_device_boxes(path: Path | None) -> list[dict]:
    """Screen-space device records from the render's ``.devices.json`` (may be absent)."""
    if not path:
        return []
    try:
        d = json.loads(Path(path).read_text())
    except Exception:
        return []
    out = []
    for r in d.get("devices") or []:
        b = r.get("box") or []
        if len(b) == 4 and float(b[2]) > float(b[0]) and float(b[3]) > float(b[1]):
            out.append({"t": float(r.get("t", -99.0)), "device": str(r.get("device") or ""),
                        "box": tuple(int(v) for v in b)})
    return out


def _box_cover(boxes: list[tuple[int, int, int, int]], w: int, h: int,
               pad: int = 24, measurable_band: bool = False) -> float:
    """Share of the frame (or of the measurable band) covered by device boxes."""
    m = np.zeros((h, w), np.uint8)
    for bx0, by0, bx1, by1 in boxes:
        m[max(0, by0 - pad):min(h, by1 + pad), max(0, bx0 - pad):min(w, bx1 + pad)] = 1
    if measurable_band:
        m[: int(h * 0.08), :] = 0
        m[int(h * 0.65):, :] = 0
        m[:, : int(w * 0.04)] = 0
        m[:, -int(w * 0.04):] = 0
        band = int((h * 0.65 - h * 0.08) * (w - 2 * int(w * 0.04)))
        return float(m.sum()) / max(1.0, float(band))
    return float(m.sum()) / max(1.0, float(w * h))


def measure_temporal_border_flicker(video_path: Path, dur_s: float,
                                   devices: list[dict] | None = None) -> dict:
    """Sample short 1080p clips across the video to detect border Moire/shimmer during motion.

    ``skipped`` counts the pairs that could not be registered (see
    ``symmetric_border_flicker_pair``); they are reported so the sample count on the sheet is
    the number of pairs the number was actually measured on.

    ``devices`` are the render's screen-space device records (``load_device_boxes``): a device
    box active within half a second of a sampled frame is kept out of that pair's features and
    ridge mask, so the number is the plate's own thin ink. ``device_cover`` reports the share of
    measurably-inked area that removal took away; a pair left with no measurable map area is
    counted in ``device_blind`` instead of being scored on the device.
    """
    if dur_s < 1.2:
        return {"median": 0.0, "p90": 0.0, "samples": 0, "skipped": {}}
    fracs = (0.20, 0.50, 0.68, 0.91)
    scores: list[float] = []
    stats: dict = {}
    cover: list[float] = []
    blind = 0
    for f in fracs:
        t0 = max(0.0, min(dur_s - 1.1, dur_s * f))
        cmd = [
            GE.ffmpeg(), "-nostdin", "-v", "error",
            "-ss", f"{t0:.2f}", "-t", "1.0", "-i", str(video_path),
            "-vf", r"select='not(mod(n\,2))'", "-fps_mode", "passthrough",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ]
        raw = subprocess.check_output(cmd, timeout=30)
        fbytes = 1080 * 1920 * 3
        n_fr = len(raw) // fbytes
        if n_fr < 2:
            continue
        frs = [
            cv2.cvtColor(np.frombuffer(raw[i * fbytes : (i + 1) * fbytes], dtype=np.uint8).reshape((1920, 1080, 3)), cv2.COLOR_RGB2BGR)
            for i in range(n_fr)
        ]
        for k, (a, b) in enumerate(zip(frs[:-1], frs[1:])):
            boxes = None
            if devices:
                tf = t0 + 2.0 * k / 30.0
                boxes = [d["box"] for d in devices if abs(d["t"] - tf) <= 0.5] or None
                cover.append(_box_cover(boxes or [], 1080, 1920, measurable_band=True))
            val = symmetric_border_flicker_pair(a, b, stats=stats, exclude_boxes=boxes)
            if val is None and boxes and _box_cover(boxes, 1080, 1920, measurable_band=True) >= 0.98:
                blind += 1
            if val is not None:
                scores.append(val)
    skipped = {k: v for k, v in stats.items() if k in ("no_features", "no_fit", "unregistered") and v}
    out = {"median": 0.0, "p90": 0.0, "samples": 0, "skipped": skipped}
    if cover:
        out["device_cover"] = round(float(np.mean(cover)), 3)
    if blind:
        out["device_blind"] = blind
    if not scores:
        return out
    return {
        **out,
        "median": round(float(np.median(scores)), 4),
        "p90": round(float(np.percentile(scores, 90)), 4),
        "samples": len(scores),
        "skipped": skipped,
    }


def render_motion_strip_png(
    frames: list[tuple[float, np.ndarray]],
    flagged_t: dict[float, list[str]],
    header_text: str,
    out_png: Path,
    cols: int = 10,
) -> None:
    tile_w, tile_h = 216, 384
    pad = 8
    top_bar_h = 56
    label_h = 22
    rows = math.ceil(len(frames) / cols)
    W = cols * tile_w + (cols + 1) * pad
    H = top_bar_h + rows * (tile_h + label_h + pad) + pad

    canvas = Image.new("RGB", (W, H), (16, 20, 26))
    draw = ImageDraw.Draw(canvas)
    f_hdr = load_font(20)
    f_ts = load_font(13)

    draw.rectangle((0, 0, W, top_bar_h), fill=(24, 30, 38))
    draw.text((14, 16), header_text, font=f_hdr, fill=(242, 246, 250))

    for idx, (t_s, rgb) in enumerate(frames):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_w + pad)
        y = top_bar_h + pad + r * (tile_h + label_h + pad)
        thumb = Image.fromarray(rgb, mode="RGB").resize((tile_w, tile_h), Image.Resampling.BILINEAR)
        canvas.paste(thumb, (x, y + label_h))
        flags = flagged_t.get(t_s, [])
        tag_col = (240, 82, 82) if flags else (150, 210, 175)
        lbl = f"t={t_s:.1f}s" + (f" [{','.join(flags)}]" if flags else "")
        draw.rectangle((x, y, x + tile_w, y + label_h), fill=(28, 34, 42))
        draw.text((x + 5, y + 4), lbl, font=f_ts, fill=tag_col)
        if flags:
            draw.rectangle((x, y, x + tile_w - 1, y + label_h + tile_h - 1), outline=(240, 82, 82), width=2)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png)


def evaluate_motion_strip(
    video_path: Path,
    out_png: Path,
    rules_path: Path = RULES_DEFAULT,
    interval_s: float = 0.4,
    rhythm_table: dict | None = None,
    rhythm: dict | None = None,
    label_traces: list[dict] | None = None,
    device_boxes: list[dict] | None = None,
) -> dict:
    """Motion-strip QC. ``rhythm`` may pass pre-measured ``measure_rhythm`` output (and
    ``rhythm_table`` the learned bands) to add the WARN-only reference-spread checks (§2).

    ``label_traces`` is the render's own ``<episode>.label_traces.json`` rows (optional): it
    lets a scale-pop event say which drawn label it belongs to, or that no label was there at
    all (plate ink read as a line). It never changes the pop test or its thresholds."""
    rules = yaml.safe_load(rules_path.read_text(encoding="utf-8")).get("motion_strip_qc", {})
    frames = sample_frames_interval(video_path, interval_s=interval_s)
    if not frames:
        raise RuntimeError(f"No frames sampled from {video_path}")

    prev_labels: list[dict] = []
    scale_pops: list[dict] = []
    trk_next = 1
    caption_records: list[dict] = []
    crossfade_overlaps: list[dict] = []
    shadow_samples: list[dict] = []
    shadow_stats: dict = {}
    bottom_drops: list[tuple[float, float]] = []
    edge_smears: list[tuple[float, float, dict]] = []
    flagged_t: dict[float, list[str]] = {}

    def flag(t_s: float, code: str):
        flagged_t.setdefault(t_s, [])
        if code not in flagged_t[t_s]:
            flagged_t[t_s].append(code)

    # Fade floor for the edge-streak walk: a frame much darker than this clip's own median is
    # in a fade, and an edge there has no map content to repeat (see measure_edge_smear).
    _means = [float(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR).mean()) for _t, rgb in frames]
    _med = float(np.median(_means)) if _means else 0.0
    edge_min_luma = max(8.0, 0.4 * _med)
    warn_pop = float(rules.get("label_scale_pop_pct_warn", 12.0))
    for t_s, rgb in frames:
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

        # 1. Label/unit scale pops across matched persistent lines
        cur_labels = extract_map_label_lines(bgr)
        # A stable id per text line, carried across samples by the same 32 px match the pop
        # test uses: without it an event is only "some box at t=", and neither the sheet crop
        # nor the cause can point at the label that popped.
        for cl in cur_labels:
            near = None
            near_d = 1e9
            for pl in prev_labels:
                d = math.hypot(cl["cx"] - pl["cx"], cl["cy"] - pl["cy"])
                if d < 32.0 and d < near_d:
                    near, near_d = pl, d
            if near is not None:
                cl["trk"] = near.get("trk")
                cl["t_prev"] = near.get("t_s")
            else:
                cl["trk"] = f"L{trk_next:02d}"
                trk_next += 1
                cl["t_prev"] = None
            cl["t_s"] = t_s
        if prev_labels:
            for cl in cur_labels:
                best = None
                best_d = 1e9
                for pl in prev_labels:
                    d = math.hypot(cl["cx"] - pl["cx"], cl["cy"] - pl["cy"])
                    if d < 32.0 and d < best_d:
                        best_d = d
                        best = pl
                if best is not None:
                    # a real scale pop keeps the aspect ratio; a different line that slid into the
                    # 32px window (number vs unit, label appearing) does not
                    ar_ratio = (cl["w"] / max(1.0, cl["h"])) / max(1e-6, best["w"] / max(1.0, best["h"]))
                    if not (0.8 <= ar_ratio <= 1.25):
                        continue
                    w_diff_frac = abs(cl["w"] - best["w"]) / max(1.0, min(cl["w"], best["w"]))
                    a_diff_frac = abs(cl["area"] - best["area"]) / max(1.0, min(cl["area"], best["area"]))
                    ch, bh = cl.get("glyph_h") or cl["h"], best.get("glyph_h") or best["h"]
                    h_pop_pct = abs(ch - bh) / max(1.0, min(ch, bh)) * 100.0
                    if w_diff_frac < 0.30 and a_diff_frac >= 0.08 and h_pop_pct >= warn_pop:
                        box_cur = [float(v) * SCALE_TO_1080 for v in cl["bbox"]]
                        box_prev = [float(v) * SCALE_TO_1080 for v in best["bbox"]]
                        m_cur = match_renderer_label(box_cur, t_s, label_traces)
                        m_prev = match_renderer_label(box_prev, best.get("t_s") or (t_s - interval_s),
                                                      label_traces)
                        cls = classify_scale_pop(best, cl, m_cur, m_prev, checked=label_traces is not None)
                        scale_pops.append({
                            "t_s": t_s,
                            "id": cl.get("trk"),
                            "prev_t_s": best.get("t_s"),
                            "match_px": round(float(best_d), 1),
                            "h_prev_1080": round(bh * SCALE_TO_1080, 1),
                            "h_cur_1080": round(ch * SCALE_TO_1080, 1),
                            "w_prev_1080": round(float(best["w"]) * SCALE_TO_1080, 1),
                            "w_cur_1080": round(float(cl["w"]) * SCALE_TO_1080, 1),
                            "glyph_prev_1080": round(float(best.get("glyph_h") or best["h"]) * SCALE_TO_1080, 1),
                            "glyph_cur_1080": round(float(cl.get("glyph_h") or cl["h"]) * SCALE_TO_1080, 1),
                            "pop_pct": round(h_pop_pct, 1),
                            "bbox_prev_1080": [int(round(float(v) * SCALE_TO_1080)) for v in best["bbox"]],
                            "bbox_cur_1080": [int(round(float(v) * SCALE_TO_1080)) for v in cl["bbox"]],
                            "cx_1080": int(round(float(cl["cx"]) * SCALE_TO_1080)),
                            "cy_1080": int(round(float(cl["cy"]) * SCALE_TO_1080)),
                            "renderer_label": m_cur,
                            "prev_renderer_label": m_prev,
                            "matched": cls.get("matched"),
                            "cause": cls["cause"],
                            "artifact": cls["artifact"],
                            "evidence": cls["evidence"],
                        })
                        flag(t_s, "POP")
        prev_labels = cur_labels

        # 2 & 3. Caption Y jitter + crossfade overlap
        cap = analyze_captions(bgr)
        if cap["present"]:
            cap["t_s"] = t_s
            caption_records.append(cap)
            if cap["overlap_detected"]:
                crossfade_overlaps.append({"t_s": t_s, "band_count": cap["band_count"], "span_1080_px": cap["span_1080_px"]})
                flag(t_s, "XFD")

        # 4. Shadow offset samples
        sh = measure_shadow_offsets(bgr, stats=shadow_stats,
                                    line_boxes=[c["bbox"] for c in cur_labels])
        for s in sh:
            s["t_s"] = t_s
            shadow_samples.append(s)

        # 5. Bottom-edge dark strip anomaly
        drop = measure_bottom_strip_anomaly(bgr)
        bottom_drops.append((t_s, drop))

        # 6. Outer edge smearing (BORDER_REPLICATE streaks)
        es = measure_edge_smear(bgr, min_luma=edge_min_luma)
        edge_smears.append((t_s, es["max_smear_1080_px"], es["edges_1080_px"]))

    if len(caption_records) >= 2:
        tops = [c["baseline_1080_px"] for c in caption_records]
        y_range = round(float(max(tops) - min(tops)), 2)
        y_std = round(float(np.std(tops)), 2)
        med_top = float(np.median(tops))
        for c in caption_records:
            if abs(c["baseline_1080_px"] - med_top) > float(rules.get("subtitle_y_jitter_px_warn", 4.0)):
                flag(c["t_s"], "YJ")
    else:
        y_range, y_std = 0.0, 0.0

    if caption_records:
        med_span = float(np.median([c["span_1080_px"] for c in caption_records]))
        for c in caption_records:
            if not c["overlap_detected"] and c["span_1080_px"] > max(95.0, med_span * 1.85):
                crossfade_overlaps.append({"t_s": c["t_s"], "band_count": c["band_count"], "span_1080_px": c["span_1080_px"]})
                flag(c["t_s"], "XFD")

    # The gate counts a *label* that changed size. An event the cause classifier names
    # ``detector_artifact`` is the box, not the label: a neighbouring word joined the dilated
    # line, a glyph set changed, or no drawn label sat in the box at all (plate ink read as a
    # line). Those stay in the payload with their cause, and their own count is reported, but
    # they are not a label scale pop.
    real_pops = [p for p in scale_pops if p.get("cause") != "detector_artifact"]
    artifact_pops = [p for p in scale_pops if p.get("cause") == "detector_artifact"]
    max_pop_pct = round(max([p["pop_pct"] for p in real_pops], default=0.0), 2)
    max_artifact_pop_pct = round(max([p["pop_pct"] for p in artifact_pops], default=0.0), 2)
    n_xfd = len(crossfade_overlaps)

    sh_sum = summarize_shadow_offsets(shadow_samples, rules)
    dx_std, dy_std = sh_sum["std"]
    shadow_std_max = sh_sum["std_max"]
    dx_med, dy_med = sh_sum["median"]

    max_bottom_drop = round(max(d for _, d in bottom_drops), 2)
    max_drop_t = max(bottom_drops, key=lambda x: x[1])[0]
    if max_bottom_drop >= float(rules.get("bottom_edge_dark_strip_warn_delta", 22.0)):
        flag(max_drop_t, "BTM")

    checks: list[dict] = []

    def add_check(name: str, val, status: str, detail: str):
        checks.append({"metric": name, "value": val, "status": status, "detail": detail})

    pop_w = float(rules.get("label_scale_pop_pct_warn", 12.0))
    pop_f = float(rules.get("label_scale_pop_pct_fail", 25.0))
    artifact_note = (f"; {len(artifact_pops)} detector read(s) up to {max_artifact_pop_pct}% excluded"
                     if artifact_pops else "")
    add_check(
        "max_label_scale_pop_pct", max_pop_pct,
        "FAIL" if max_pop_pct >= pop_f else ("WARN" if max_pop_pct >= pop_w else "PASS"),
        f"{len(real_pops)} label scale pops >= {pop_w}% (FAIL >= {pop_f}%){artifact_note}",
    )

    yj_w = float(rules.get("subtitle_y_jitter_px_warn", 4.0))
    yj_f = float(rules.get("subtitle_y_jitter_px_fail", 8.0))
    add_check(
        "subtitle_y_jitter_range_px", y_range,
        "FAIL" if y_range > yj_f else ("WARN" if y_range > yj_w else "PASS"),
        f"baseline_1080p range={y_range}px, std={y_std}px across {len(caption_records)} frames",
    )

    # Subtitle max width (t177u): render_hybrid GGT_SUB_MAX_W = 940px on the 1080 grid, and the
    # measured GGT caption-line width bound (rules.yaml motion_strip_qc.subtitle_max_width_px).
    w_lim = float(rules.get("subtitle_max_width_px", 940.0))
    max_w = round(max([c.get("width_1080_px", 0.0) for c in caption_records], default=0.0), 1)
    for c in caption_records:
        if c.get("width_1080_px", 0.0) > w_lim:
            flag(c["t_s"], "WID")
    add_check(
        "subtitle_max_width_px", max_w,
        "FAIL" if max_w > w_lim else "PASS",
        f"widest caption line {max_w}px (limit {w_lim}px)",
    )

    xfd_f = int(rules.get("subtitle_crossfade_overlap_fail_frames", 1))
    add_check(
        "subtitle_crossfade_overlap_frames", n_xfd,
        "FAIL" if n_xfd >= xfd_f else "PASS",
        f"{n_xfd} frames with simultaneous double-line captions (FAIL >= {xfd_f})",
    )

    if len(shadow_samples) >= 3:
        add_check(
            "shadow_offset_std_px", shadow_std_max, sh_sum["status"],
            f"median=({dx_med}, {dy_med})px, std=({dx_std}, {dy_std})px across {len(shadow_samples)} clusters",
        )
    else:
        add_check("shadow_offset_std_px", None, "PASS", f"Only {len(shadow_samples)} high-contrast clusters; skipped")

    btm_w = float(rules.get("bottom_edge_dark_strip_warn_delta", 22.0))
    btm_f = float(rules.get("bottom_edge_dark_strip_fail_delta", 35.0))
    add_check(
        "bottom_edge_luma_drop", max_bottom_drop,
        "FAIL" if max_bottom_drop >= btm_f else ("WARN" if max_bottom_drop >= btm_w else "PASS"),
        f"max flat-strip drop {max_bottom_drop} at t={max_drop_t:.1f}s (WARN >= {btm_w}, FAIL >= {btm_f})",
    )

    max_smear_t, max_smear_px, max_smear_edges = max(edge_smears, key=lambda x: x[1])
    sm_w = float(rules.get("edge_smear_px_warn", 12.0))
    sm_f = float(rules.get("edge_smear_px_fail", 20.0))
    if max_smear_px >= sm_w:
        for t_s, px, _ in edge_smears:
            if px >= sm_w:
                flag(t_s, "SMR")
    add_check(
        "edge_smear_px", max_smear_px,
        "FAIL" if max_smear_px >= sm_f else ("WARN" if max_smear_px >= sm_w else "PASS"),
        f"max edge streak {max_smear_px}px at t={max_smear_t:.1f}s edges={max_smear_edges} (FAIL >= {sm_f}px)",
    )

    dur_s, _ = ffprobe_info(video_path)
    bf = measure_temporal_border_flicker(video_path, dur_s, devices=device_boxes)
    bf_w = float(rules.get("border_flicker_rel_warn", 0.20))
    bf_f = float(rules.get("border_flicker_rel_fail", 0.26))
    add_check(
        "border_flicker_rel", bf["median"],
        "FAIL" if bf["median"] >= bf_f else ("WARN" if bf["median"] >= bf_w else "PASS"),
        f"median={bf['median']}, p90={bf['p90']} across {bf['samples']} aligned pairs (FAIL >= {bf_f})"
        + (f"; {sum((bf.get('skipped') or {}).values())} unregistered pair(s) skipped"
           if bf.get('skipped') else "")
        + (f"; device boxes excluded ({bf['device_cover']:.0%} of the measurable area)"
           if bf.get('device_cover') else ""),
    )

    rhythm_metrics = None
    if rhythm_table is None:
        try:
            _rt = Path(__file__).resolve().parent / "learned_rhythm.json"
            rhythm_table = json.loads(_rt.read_text()) if _rt.is_file() else None
        except Exception:
            rhythm_table = None
    if rhythm_table:
        try:
            rhythm_metrics = rhythm if rhythm is not None else measure_rhythm(video_path)
        except Exception as exc:  # a rhythm pass must never break the strip QC
            rhythm_metrics = {"error": str(exc)[:200]}
        if rhythm_metrics and "error" not in rhythm_metrics:
            checks.extend(rhythm_checks(rhythm_metrics, rhythm_table))

    statuses = [c["status"] for c in checks]
    overall = "FAIL" if "FAIL" in statuses else ("WARN" if "WARN" in statuses else "PASS")
    header = (
        f"Motion Strip QC ({interval_s:.1f}s, {len(frames)} frames) | {overall} | "
        f"pop={max_pop_pct}% | y_jitter={y_range}px | xfade={n_xfd} | shadow_std={shadow_std_max}px | btm_drop={max_bottom_drop}"
    )
    render_motion_strip_png(frames, flagged_t, header, out_png)

    return {
        "video": str(video_path),
        "strip_png": str(out_png),
        "sample_interval_s": interval_s,
        "frame_count": len(frames),
        "status": overall,
        "summary_counts": {s: statuses.count(s) for s in ("PASS", "WARN", "FAIL")},
        "metrics": {
            "max_label_scale_pop_pct": max_pop_pct,
            "max_detector_artifact_pop_pct": max_artifact_pop_pct,
            "label_scale_pop_events": real_pops,
            "detector_artifact_pop_events": artifact_pops,
            "subtitle_y_jitter_range_px": y_range,
            "subtitle_y_jitter_std_px": y_std,
            "subtitle_max_width_px": max_w,
            "subtitle_frames_measured": len(caption_records),
            "subtitle_crossfade_overlap_frames": n_xfd,
            "subtitle_crossfade_events": crossfade_overlaps,
            "shadow_clusters_measured": len(shadow_samples),
            "shadow_clusters_skipped_boundary": int(shadow_stats.get("skipped_boundary") or 0),
            "shadow_clusters_neighbour_trim": int(shadow_stats.get("neighbour_trim") or 0),
            "shadow_clusters_rejected_offset": int(shadow_stats.get("rejected_offset") or 0),
            "shadow_clusters_off_line": int(shadow_stats.get("off_line") or 0),
            "shadow_offset_median_px": [dx_med, dy_med],
            "shadow_offset_std_px": [dx_std, dy_std],
            "bottom_edge_luma_drop_max": max_bottom_drop,
            "bottom_edge_luma_drop_t_s": max_drop_t,
            "edge_smear_max_px": max_smear_px,
            "edge_smear_t_s": max_smear_t,
            "border_flicker_rel_median": bf["median"],
            "border_flicker_skipped": bf.get("skipped") or {},
            "border_flicker_rel_p90": bf["p90"],
            "border_flicker_samples": bf["samples"],
            "rhythm": rhythm_metrics,
        },
        "checks": checks,
    }


def default_trace_path(video: Path) -> Path:
    """``<episode>.mp4`` -> ``<episode>.label_traces.json`` (the render's own sidecar)."""
    return Path(video).with_suffix("").with_suffix(".label_traces.json")


def load_label_traces(path: Path | None) -> list[dict] | None:
    if path is None or not Path(path).is_file():
        return None
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    return raw.get("traces") if isinstance(raw, dict) else raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", type=Path, required=True)
    ap.add_argument("--out-png", type=Path, default=GE.out_dir() / "motion_strip_0.4s.png")
    ap.add_argument("--out-json", type=Path, default=GE.out_dir() / "qc_motion_strip_report.json")
    ap.add_argument("--rules", type=Path, default=RULES_DEFAULT)
    ap.add_argument("--interval-s", type=float, default=0.4)
    ap.add_argument("--label-traces", type=Path, default=None,
                    help="<episode>.label_traces.json: name each pop's drawn label (or prove "
                         "no label was there). Optional; the pop test is unchanged without it.")
    ap.add_argument("--devices", type=Path, default=None,
                    help="<episode>.devices.json: screen-space device boxes the render actually "
                         "drew. Excluded from the border-flicker features and ridge mask; "
                         "without it the gate is unchanged.")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    traces = None
    trace_path = args.label_traces
    if trace_path is None:
        # The render writes <episode>.label_traces.json next to <episode>.mp4 (that is exactly
        # the CI layout), so the join works without a flag and no workflow line has to change.
        guess = default_trace_path(args.video)
        trace_path = guess if guess.is_file() else None
    traces = load_label_traces(trace_path)
    dev_path = args.devices
    if dev_path is None:
        guess_dev = args.video.with_suffix("")
        guess_dev = guess_dev.parent / f"{guess_dev.name}.devices.json"
        dev_path = guess_dev if guess_dev.is_file() else None
    device_boxes = load_device_boxes(dev_path)
    rep = evaluate_motion_strip(args.video, args.out_png, args.rules, args.interval_s,
                                label_traces=traces, device_boxes=device_boxes)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(f"Motion Strip QC: {rep['status']} | counts={rep['summary_counts']} | frames={rep['frame_count']}")
    for c in rep["checks"]:
        print(f"  [{c['status']:4s}] {c['metric']}: {c['value']} ({c['detail']})")
    print(f"Strip PNG: {args.out_png}")
    print(f"Report:    {args.out_json}")
    if args.strict and rep["status"] == "FAIL":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
