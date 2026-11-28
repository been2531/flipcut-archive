"""Deterministic label / callout placement that avoids other labels and assets.

Offsets are a fixed spiral of screen-pixel deltas. The first candidate with
zero overlap against reserved rectangles wins; if none is clear, the
minimum-overlap candidate is used. Same inputs always yield the same output.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# Safe band on 1080x1920 — same formulas as render_event_test
FRAME_W, FRAME_H = 1080, 1920
SAFE_TOP = int(FRAME_H * 0.145)  # 278
CAPTION_CENTER = int(round(FRAME_H * 0.714))  # 1371
# draw_map_label keeps the anchor in [SAFE_TOP+24, CAPTION_CENTER-110]
LABEL_Y_MAX = CAPTION_CENTER - 110
# Caption band the overlay alpha feathers over (episode_kit.caption_band_alpha draws it;
# it lives here so placement, the alpha array and the QC gate share one band).
CAPTION_BAND_TOP = CAPTION_CENTER - 80      # 1291
CAPTION_BAND_BOTTOM = CAPTION_CENTER + 70   # 1441
CAPTION_BAND_FEATHER = 40


def _spiral_offsets(step: int = 22, rings: int = 8) -> list[tuple[int, int]]:
    """Deterministic ring of offsets: 0, then N, E, S, W, then diagonals, then larger rings."""
    out = [(0, 0)]
    dirs = [(0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (1, 1), (-1, 1), (-1, -1)]
    for r in range(1, rings + 1):
        d = r * step
        for dx, dy in dirs:
            out.append((dx * d, dy * d))
        # two extra meridians so vertical country names can climb further
        out.append((0, -d - step // 2))
        out.append((0, d + step // 2))
    return out


OFFSETS = _spiral_offsets()


def iou_area(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> int:
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    return max(0, ix1 - ix0) * max(0, iy1 - iy0)


def occluded_frac(box: tuple[int, int, int, int], others: list[tuple[int, int, int, int]]) -> float:
    w = max(1, box[2] - box[0])
    h = max(1, box[3] - box[1])
    inter = 0
    for o in others:
        inter += iou_area(box, o)
    return min(1.0, inter / float(w * h))


@dataclass
class LabelSpec:
    text: str
    anchor_x: float
    anchor_y: float
    width: int
    height: int
    kind: str = "place"  # place | number | callout
    pad: int = 6


@dataclass
class PlacedLabel:
    text: str
    x: int
    y: int
    bbox: tuple[int, int, int, int]
    kind: str
    occluded_frac: float
    offset: tuple[int, int]


def _box_at(spec: LabelSpec, x: int, y: int) -> tuple[int, int, int, int]:
    # draw_map_label uses anchor="mm" (center)
    hw, hh = spec.width // 2 + spec.pad, spec.height // 2 + spec.pad
    return (x - hw, y - hh, x + hw, y + hh)


def _in_safe(box: tuple[int, int, int, int], kind: str = "place",
             band: tuple[int, int] | None = None) -> bool:
    """Full bbox inside the typography-safe map area (no part may leave the frame).

    `band` is (top_y, bottom_y): the vertical window the whole bbox must fit into. The
    caller passes the token-derived window (top 14% clear, caption band clear); the
    defaults reproduce label_layout's own constants.
    """
    top, bottom = band if band else (SAFE_TOP, LABEL_Y_MAX)
    if box[0] < 8 or box[2] > FRAME_W - 8:
        return False
    if box[1] < top or box[3] > bottom:
        return False
    return True


def _seg_len_in_box(ax: float, ay: float, bx: float, by: float,
                    box: tuple[int, int, int, int]) -> float:
    """Length of segment a-b inside `box` (Liang-Barsky clip)."""
    x0, y0, x1, y1 = box
    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if abs(p) < 1e-12:
            if q < 0:
                return 0.0
            continue
        r = q / p
        if p < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return 0.0
    return math.hypot(dx, dy) * (t1 - t0)


def line_cover_frac(box: tuple[int, int, int, int],
                    lines: list | None,
                    stroke_px: float) -> float:
    """Fraction of a label box covered by route/measurement polylines.

    A route line is an obstacle for a label the same way a ship box is: the request measured
    labels sitting on the yellow route in 3.6% (red_sea) / 0.4% (panama) of label frames
    because LabelSmoother only knew about asset boxes. Each entry may be a plain polyline or
    {"pts", "w", "duty"} - a dashed route only covers its on-runs (`duty`), which is what the
    frame shows.
    """
    if not lines:
        return 0.0
    w = max(1, box[2] - box[0])
    h = max(1, box[3] - box[1])
    covered = 0.0
    for entry in lines:
        if isinstance(entry, dict):
            pts = entry.get("pts") or []
            stroke = float(entry.get("w") or stroke_px)
            duty = float(entry.get("duty") if entry.get("duty") is not None else 1.0)
        else:
            pts, stroke, duty = entry, float(stroke_px), 1.0
        length = 0.0
        for i in range(len(pts) - 1):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            length += _seg_len_in_box(float(ax), float(ay), float(bx), float(by), box)
        covered += length * duty * max(1.0, stroke)
    return min(1.0, covered / float(w * h))


def place_one(
    spec: LabelSpec,
    reserved: list[tuple[int, int, int, int]],
    offsets: list[tuple[int, int]] | None = None,
    band: tuple[int, int] | None = None,
    lines: list[list[tuple[float, float]]] | None = None,
    line_px: float = 0.0,
) -> PlacedLabel:
    ax, ay = int(round(spec.anchor_x)), int(round(spec.anchor_y))
    best: PlacedLabel | None = None
    for dx, dy in (offsets or OFFSETS):
        x, y = ax + dx, ay + dy
        box = _box_at(spec, x, y)
        if not _in_safe(box, spec.kind, band):
            continue
        frac = max(occluded_frac(box, reserved), line_cover_frac(box, lines, line_px))
        cand = PlacedLabel(spec.text, x, y, box, spec.kind, frac, (dx, dy))
        if frac <= 1e-6:
            return cand
        if best is None or frac < best.occluded_frac:
            best = cand
    if best is not None:
        return best
    # No candidate fits the safe band: clamp into it and accept. The label is still
    # fully on screen and the caller reports the clamp as its own correction.
    top, bottom = band if band else (SAFE_TOP, LABEL_Y_MAX)
    x = min(FRAME_W - spec.width // 2 - 8, max(spec.width // 2 + 8, ax))
    hh = spec.height // 2 + spec.pad
    y = int(min(bottom - hh, max(top + hh, ay)))
    box = _box_at(spec, x, y)
    return PlacedLabel(spec.text, x, y, box, spec.kind,
                       max(occluded_frac(box, reserved), line_cover_frac(box, lines, line_px)),
                       (x - ax, y - ay))


def place_all(
    specs: list[LabelSpec],
    asset_boxes: list[tuple[int, int, int, int]] | None = None,
    band: tuple[int, int] | None = None,
    lines: list[list[tuple[float, float]]] | None = None,
    line_px: float = 0.0,
) -> list[PlacedLabel]:
    """Place labels in given order. Earlier labels are reserved for later ones."""
    reserved = list(asset_boxes or [])
    placed: list[PlacedLabel] = []
    # numbers first (larger, more important), then place names, then callouts
    order = sorted(range(len(specs)), key=lambda i: ({"number": 0, "place": 1, "callout": 2}.get(specs[i].kind, 3), i))
    slot: list[PlacedLabel | None] = [None] * len(specs)
    for i in order:
        p = place_one(specs[i], reserved, band=band, lines=lines, line_px=line_px)
        slot[i] = p
        reserved.append(p.bbox)
    return [s for s in slot if s is not None]


def text_size(text: str, font) -> tuple[int, int]:
    """Best-effort glyph size; works with PIL ImageFont."""
    try:
        bbox = font.getbbox(text)
        return int(bbox[2] - bbox[0]), int(bbox[3] - bbox[1])
    except Exception:
        dummy_w = max(8, int(len(text) * 18))
        return dummy_w, 28
