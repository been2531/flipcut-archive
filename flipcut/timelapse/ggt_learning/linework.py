#!/usr/bin/env python3
"""Screen-space thin linework: GGT-style measurement/dimension lines and hairline routes.

Why this module exists
  The measurement line over Bab el-Mandeb was drawn with a 10px dark casing + 5px core
  (render_full_episode.py, `STRAIT_LINE`), and routes with 11px casing + 6px core. GGT's
  measured border class is ~2px at 720p (~3px at 1080), i.e. everything on the map reads
  as a *thin* line; a 10px stroke reads as a marker, not a measurement.

Design
  * Widths come from `linework_policy.json` (screen px on the 1080 grid), never per-beat
    constants. The policy file is generated/checked by `measure_linework.py`, which can
    measure real reference frames when they are available.
  * Strokes are rasterised on a 2x layer and composited once, so 2.2px lines stay crisp and
    anti-aliased at any zoom (no width jump when the camera zooms).
  * A dimension line carries its own geometry (end ticks + tick stroke) so QC can measure
    exactly what was drawn: `LineworkLayer.strokes` records width_px, bbox and label box.

This is additive: nothing here changes existing staging; callers opt in per line.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
POLICY_PATH = HERE / "linework_policy.json"
SS = 2  # supersample factor for anti-aliased thin strokes


def load_policy(path: Path | None = None) -> dict:
    p = Path(path) if path else POLICY_PATH
    if p.is_file():
        return json.loads(p.read_text(encoding="utf-8"))
    return default_policy()


def default_policy() -> dict:
    """Fallback equal to the committed policy (kept in sync by tests/test_linework.py)."""
    return {
        "schema": "flipcut.linework_policy/1.0",
        "canvas": [1080, 1920],
        "measurement_line": {"core_px": 2.2, "casing_px": 1.0, "tick_px": 9.0,
                             "tick_stroke_px": 2.0, "total_px": 4.2, "qc_bounds_px": [1.4, 5.0]},
        "route_line": {"core_px": 6.0, "casing_px": 12.0},
        "border_stroke": {"core_px": 1.15, "casing_px": 2.4, "target_px": 3.0,
                          "qc_bounds_px": [0.8, 4.5]},
    }


class LineworkLayer:
    """Accumulate thin strokes at 2x, composite once. Records what was drawn for QC."""

    def __init__(self, size: tuple[int, int] = (1080, 1920), policy: dict | None = None):
        self.W, self.H = size
        self.policy = policy or load_policy()
        self._layer = Image.new("RGBA", (self.W * SS, self.H * SS), (0, 0, 0, 0))
        self._d = ImageDraw.Draw(self._layer)
        self.strokes: list[dict] = []
        self.labels: list[dict] = []

    # ---------- primitives ----------
    def measurement_line(self, a: tuple[float, float], b: tuple[float, float],
                         color=(255, 201, 60, 245), casing=(10, 14, 18, 230),
                         label: str | None = None, font: ImageFont.ImageFont | None = None,
                         label_side: int = -1, name: str = "") -> dict:
        """Dimension line: thin core + hairline casing + perpendicular end ticks (+ label).

        `label_side` = -1 puts the label above the line, +1 below; it is offset by more than
        the casing width so the label ink never touches the stroke (0px overlap).
        """
        p = self.policy["measurement_line"]
        core = float(p["core_px"]) * SS
        case = float(p["casing_px"]) * SS
        tick = float(p["tick_px"]) * SS
        tick_w = float(p["tick_stroke_px"]) * SS
        A = (a[0] * SS, a[1] * SS)
        B = (b[0] * SS, b[1] * SS)
        self._d.line([A, B], fill=casing, width=int(round(core + 2 * case)))
        self._d.line([A, B], fill=color, width=max(1, int(round(core))))
        dx, dy = B[0] - A[0], B[1] - A[1]
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        for P in (A, B):
            self._d.line([(P[0] - nx * tick / 2, P[1] - ny * tick / 2),
                          (P[0] + nx * tick / 2, P[1] + ny * tick / 2)],
                         fill=casing, width=int(round(tick_w + 2 * case)))
            self._d.line([(P[0] - nx * tick / 2, P[1] - ny * tick / 2),
                          (P[0] + nx * tick / 2, P[1] + ny * tick / 2)],
                         fill=color, width=max(1, int(round(tick_w))))
        rec = {"kind": "measurement_line", "name": name, "a": [round(a[0], 1), round(a[1], 1)],
               "b": [round(b[0], 1), round(b[1], 1)], "length_px": round(n / SS, 1),
               "core_px": p["core_px"], "total_px": round(p["core_px"] + 2 * p["casing_px"], 2),
               "bbox": [round(min(a[0], b[0]) - tick / SS, 1), round(min(a[1], b[1]) - tick / SS, 1),
                        round(abs(b[0] - a[0]) + tick / SS, 1), round(abs(b[1] - a[1]) + tick / SS, 1)]}
        if label and font is not None:
            mx, my = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
            # offset along the screen-space unit normal: total/2 (stroke+casing) + 8px gap,
            # measured from the line centre so the label ink never touches the stroke
            off = (float(p["total_px"]) / 2.0 + 10.0) * (1.0 if label_side > 0 else -1.0)
            nx_s, ny_s = -dy / n or 0.0, dx / n or 0.0
            lx, ly = mx + nx_s * off, my + ny_s * off
            dd = ImageDraw.Draw(self._layer)
            px = int(round(lx * SS))
            py = int(round(ly * SS))
            asc, _ = font.getmetrics()
            anchor = "ms" if label_side < 0 else "ma"
            # stroke + shadow exactly like the caption grammar (no box, no plate)
            for ox, oy, col in ((2, 3, (10, 14, 18, 200)), (0, 0, (10, 14, 18, 235))):
                dd.text((px + ox, py + oy), label, font=font, fill=col, anchor=anchor,
                        stroke_width=3, stroke_fill=col)
            dd.text((px, py), label, font=font, fill=(248, 244, 232, 255), anchor=anchor)
            bb = dd.textbbox((px, py), label, font=font, anchor=anchor, stroke_width=3)
            rec["label"] = label
            rec["label_bbox"] = [round(v / SS, 1) for v in bb]
            self.labels.append({"text": label, "bbox": rec["label_bbox"]})
        self.strokes.append(rec)
        return rec

    def polyline(self, pts: list[tuple[float, float]], color=(255, 201, 60, 238),
                 casing=(10, 14, 18, 215), kind: str = "route_line",
                 dash: tuple[float, float] | None = None, name: str = "") -> dict:
        """Thin route polyline (policy widths). `dash` = (on_px, off_px) in screen px."""
        p = self.policy[kind]
        core = float(p["core_px"]) * SS
        case = float(p["casing_px"]) * SS
        segs = _screen_segments(pts, dash, SS) if dash else [
            [(x * SS, y * SS) for x, y in pts]]
        for seg in segs:
            if len(seg) < 2:
                continue
            self._d.line(seg, fill=casing, width=max(1, int(round(case))), joint="curve")
            self._d.line(seg, fill=color, width=max(1, int(round(core))), joint="curve")
        rec = {"kind": kind, "name": name, "points": len(pts), "core_px": p["core_px"],
               "casing_px": p["casing_px"], "total_px": round(p["core_px"] + p["casing_px"], 2)}
        self.strokes.append(rec)
        return rec

    # ---------- composite ----------
    def composite(self, base: Image.Image) -> Image.Image:
        small = self._layer.resize((self.W, self.H), Image.Resampling.LANCZOS)
        out = Image.alpha_composite(base.convert("RGBA"), small)
        return out.convert("RGB")


def _screen_segments(pts, dash, ss):
    """Dash a polyline in screen space (constant dash length at any zoom)."""
    on, off = dash
    out, cur, drawing, carry = [], [], True, 0.0
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg < 1e-6:
            continue
        pos = 0.0
        while pos < seg:
            reach = (on if drawing else off) - carry
            step = min(reach, seg - pos)
            if drawing:
                a = (x0 + (x1 - x0) * pos / seg, y0 + (y1 - y0) * pos / seg)
                b = (x0 + (x1 - x0) * (pos + step) / seg, y0 + (y1 - y0) * (pos + step) / seg)
                if cur:
                    cur.append((b[0] * ss, b[1] * ss))
                else:
                    cur = [(a[0] * ss, a[1] * ss), (b[0] * ss, b[1] * ss)]
            pos += step
            carry += step
            if carry >= (on if drawing else off) - 1e-9:
                if drawing and len(cur) >= 2:
                    out.append(cur)
                cur, carry = [], 0.0
                drawing = not drawing
    if drawing and len(cur) >= 2:
        out.append(cur)
    return out


def _runs_1d(v: np.ndarray, max_len: int = 16) -> list[int]:
    """Lengths of contiguous ink runs (1px threshold) up to max_len."""
    out, cur = [], 0
    for x in v:
        if x:
            cur += 1
        elif cur:
            if cur <= max_len:
                out.append(cur)
            cur = 0
    if cur and cur <= max_len:
        out.append(cur)
    return out


def stroke_width_px(img: "Image.Image", bbox: list[float] | None = None,
                    dark: bool = True) -> dict:
    """Dominant thin-stroke width in a region, in px on the 1080 grid.

    Measured as the median of short ink runs scanned horizontally and vertically: a stroke
    of width w gives a run of ~w perpendicular to itself, so the median over both axes is the
    stroke width regardless of orientation (a 45-degree stroke reads w*sqrt(2) on one axis and
    is trimmed by the run-length cap). Calibrated on synthetic lines: drawn 2/3/6px ->
    2.0/3.0/6.0 (see measure_linework.py --self-test).
    """
    import cv2

    im = np.asarray(img.convert("L"))
    if bbox:
        x, y, w, h = [int(round(v)) for v in bbox]
        im = im[max(0, y):y + max(1, h), max(0, x):x + max(1, w)]
    if im.size == 0:
        return {"strokes_px": 0, "median_px": None, "p90_px": None}
    med = float(np.median(im))
    mask = (im < med - 18) if dark else (im > med + 18)
    if mask.sum() < 40:
        mask = (im > med + 18) if dark else (im < med - 18)
    m = mask.astype(np.uint8)
    runs = _runs_1d(m.sum(axis=0) > 0)          # placeholder to keep dtype usage
    hruns: list[int] = []
    for row in m:
        hruns += _runs_1d(row)
    vruns: list[int] = []
    for col in m.T:
        vruns += _runs_1d(col)
    allr = sorted(hruns + vruns)
    if len(allr) < 8:
        return {"strokes_px": len(allr), "median_px": None, "p90_px": None}
    return {"strokes_px": len(allr), "median_px": round(float(np.median(allr)), 2),
            "p90_px": round(float(np.percentile(allr, 90)), 2)}


def accent_width_px(img: "Image.Image", a: tuple[float, float], b: tuple[float, float],
                    color=(255, 201, 60), tol: int = 70, samples: int = 17,
                    max_px: float = 14.0) -> dict:
    """Thickness of the accent-core of a drawn line, measured on the composed frame.

    Walks the perpendicular at sample points and counts pixels within `tol` of the core colour.
    Unlike a darkness test this is immune to dark terrain around the line (measured: the
    darkness walk read 18px for a 2.2px line over a DEM plate).
    """
    rgb = np.asarray(img.convert("RGB")).astype(np.int16)
    H, W = rgb.shape[:2]
    mask = (np.abs(rgb[:, :, 0] - color[0]) <= tol) & (np.abs(rgb[:, :, 1] - color[1]) <= tol) \
        & (np.abs(rgb[:, :, 2] - color[2]) <= tol)
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    px, py = -dy / n, dx / n
    widths = []
    for i in range(samples):
        u = (i + 0.5) / samples
        if min(u, 1 - u) < 0.10:
            continue
        x0, y0 = a[0] + dx * u, a[1] + dy * u
        thick = 0.0
        for sgn in (1, -1):
            t = 0.0
            while t < max_px:
                xx, yy = int(round(x0 + px * sgn * t)), int(round(y0 + py * sgn * t))
                if not (0 <= xx < W and 0 <= yy < H) or not mask[yy, xx]:
                    break
                t += 0.5
            thick += t
        if thick > 0:
            widths.append(thick)
    if not widths:
        return {"samples": 0, "median_px": None}
    return {"samples": len(widths), "median_px": round(float(np.median(widths)), 2),
            "max_px": round(float(np.max(widths)), 2)}


def seg_distance_px(bbox: list[float], a: tuple[float, float], b: tuple[float, float]) -> float:
    """Shortest distance from a label bbox to a line segment (0 if they touch)."""
    x, y, w, h = bbox

    def pt_seg(px, py):
        vx, vy = b[0] - a[0], b[1] - a[1]
        L2 = vx * vx + vy * vy or 1e-9
        t = max(0.0, min(1.0, ((px - a[0]) * vx + (py - a[1]) * vy) / L2))
        cx, cy = a[0] + t * vx, a[1] + t * vy
        return math.hypot(px - cx, py - cy)

    corners = [(x, y), (x + w, y), (x, y + h), (x + w, y + h), (x + w / 2, y + h / 2)]
    return round(min(pt_seg(cx, cy) for cx, cy in corners), 2)


def perpendicular_width_px(img: "Image.Image", a: tuple[float, float], b: tuple[float, float],
                           samples: int = 17, max_px: float = 14.0) -> dict:
    """Thickness of the drawn strokes across a known segment (QC for measurement lines).

    Samples `samples` points along a->b, walks the perpendicular in both directions while the
    pixel is ink (darker than the local background), and reports the median full thickness.
    """
    im = np.asarray(img.convert("L")).astype(np.float32)
    H, W = im.shape[:2]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    px, py = -dy / n, dx / n
    bg = float(np.median(im))
    widths = []
    for i in range(samples):
        u = (i + 0.5) / samples
        x0, y0 = a[0] + dx * u, a[1] + dy * u
        # skip near the end ticks (they inflate thickness)
        if min(u, 1 - u) < 0.08:
            continue
        thick = 0.0
        for sgn in (1, -1):
            t = 0.0
            while t < max_px:
                xx, yy = int(round(x0 + px * sgn * t)), int(round(y0 + py * sgn * t))
                if not (0 <= xx < W and 0 <= yy < H):
                    break
                if im[yy, xx] >= bg - 18:
                    break
                t += 0.5
            thick += t
        if thick > 0:
            widths.append(thick)
    if not widths:
        return {"samples": 0, "median_px": None}
    return {"samples": len(widths), "median_px": round(float(np.median(widths)), 2),
            "max_px": round(float(np.max(widths)), 2)}
