"""Deterministic label / callout placement that avoids other labels and assets.

Offsets are a fixed spiral of screen-pixel deltas. The first candidate with
zero overlap against reserved rectangles wins; if none is clear, the
minimum-overlap candidate is used. Same inputs always yield the same output.

``BoundaryInkMap`` is the third kind of obstacle: the bright hairline the base plate draws
for coastlines and country borders. White type on that line loses its contrast (measured on
the PR #26 sheet at hormuz t=51.8), so a candidate that lands on it is penalised the same way
an asset box is. It is read from the plate itself, so it follows any camera move on any
episode without a per-episode list of coasts.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import cv2
import numpy as np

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
    # Rotation the label is painted with (learned tilt). A tilted word covers a larger
    # axis-aligned box than its upright metrics, and the gates measure the painted box.
    tilt: float = 0.0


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


def expand_box(box: tuple[int, int, int, int] | list, pad: float) -> tuple[float, float, float, float]:
    """Grow a box by ``pad`` px on every side (route halo / arrow clearance)."""
    p = float(pad)
    return (float(box[0]) - p, float(box[1]) - p, float(box[2]) + p, float(box[3]) + p)


def _seg_inside_t(ax: float, ay: float, bx: float, by: float,
                  box: tuple[float, float, float, float]) -> tuple[float, float] | None:
    """Parameter interval of segment a-b inside ``box``, or None if they miss."""
    x0, y0, x1, y1 = box
    dx, dy = bx - ax, by - ay
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if abs(p) < 1e-12:
            if q < 0:
                return None
            continue
        r = q / p
        if p < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return None
    if t1 - t0 <= 1e-9:
        return None
    return (t0, t1)


def _merge_intervals(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not ivs:
        return []
    ivs = sorted(ivs)
    out = [ivs[0]]
    for a, b in ivs[1:]:
        if a <= out[-1][1] + 1e-9:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def _complement_unit(ivs: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """[0, 1] minus merged sub-intervals."""
    merged = _merge_intervals([(max(0.0, a), min(1.0, b)) for a, b in ivs if b > a])
    out, cur = [], 0.0
    for a, b in merged:
        if a - cur > 1e-9:
            out.append((cur, a))
        cur = max(cur, b)
    if 1.0 - cur > 1e-9:
        out.append((cur, 1.0))
    return out


def _seg_outside_all(ax: float, ay: float, bx: float, by: float,
                     boxes: list[tuple[float, float, float, float]]) -> list[tuple[float, float]]:
    inside = []
    for box in boxes:
        iv = _seg_inside_t(ax, ay, bx, by, box)
        if iv is not None:
            inside.append(iv)
    return _complement_unit(inside) if inside else [(0.0, 1.0)]


def gap_polyline(pts: list, boxes: list, pad: float = 0.0) -> list[list[tuple[float, float]]]:
    """Split a polyline so it does not run through any typography box + pad.

    Used both to paint routes with an under-label knockout and to recompute
    ``line_cover_frac`` against what is actually drawn. Generic: any polyline,
    any axis-aligned ink boxes, pad from the typography ``line_obstacle_px`` token.
    """
    if not pts or len(pts) < 2:
        return []
    if not boxes:
        return [[(float(p[0]), float(p[1])) for p in pts]]
    expanded = [expand_box(b, pad) for b in boxes]
    out: list[list[tuple[float, float]]] = []
    current: list[tuple[float, float]] = []

    def _flush():
        nonlocal current
        if len(current) >= 2:
            out.append(current)
        current = []

    def _join(p0: tuple[float, float], p1: tuple[float, float]) -> None:
        nonlocal current
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 1e-6:
            return
        if current and math.hypot(current[-1][0] - p0[0], current[-1][1] - p0[1]) < 1e-6:
            current.append(p1)
        else:
            _flush()
            current = [p0, p1]

    for i in range(len(pts) - 1):
        ax, ay = float(pts[i][0]), float(pts[i][1])
        bx, by = float(pts[i + 1][0]), float(pts[i + 1][1])
        for t0, t1 in _seg_outside_all(ax, ay, bx, by, expanded):
            p0 = (ax + (bx - ax) * t0, ay + (by - ay) * t0)
            p1 = (ax + (bx - ax) * t1, ay + (by - ay) * t1)
            _join(p0, p1)
    _flush()
    return out


def gap_line_entries(entries: list | None, boxes: list, pad: float = 0.0) -> list:
    """Apply ``gap_polyline`` to the ``lines`` list used by ``line_cover_frac``.

    Only entries tagged ``gap=True`` (drawn routes / carry-overs) are split;
    measurement ticks stay intact so occ still matches what is painted on the map.
    """
    if not entries:
        return []
    out = []
    for entry in entries:
        if not isinstance(entry, dict) or not entry.get("gap"):
            out.append(entry)
            continue
        pts = entry.get("pts") or []
        pieces = gap_polyline(pts, boxes, pad=pad)
        if not pieces:
            continue
        for piece in pieces:
            rec = dict(entry)
            rec["pts"] = piece
            out.append(rec)
    return out


# A coastline / country border hairline on the plate is a thin bright ridge: a white top-hat
# isolates it from broad bright terrain (beach sand, desert, snow) which is not ink. The two
# values are plate properties, not episode values: the vector border layer paints the inner
# hairline at ~1.15 px of ivory (220,240,248) and the terrain bake adds a warm shore band.
BOUNDARY_LUMA_MIN = 120.0
BOUNDARY_CONTRAST_MIN = 26.0
BOUNDARY_CELL_PX = 8


class BoundaryInkMap:
    """Bright boundary ink (coastline / country border) of one base plate, as a density grid.

    ``cover(box)`` returns the fraction (0..1) of the box a boundary line runs through, so a
    typography candidate can be scored the same way an asset box or a route polyline scores
    it. Built from the plate the frame actually shows, so camera moves need no bookkeeping.
    """

    __slots__ = ("_sum", "_cell", "_gw", "_gh", "_w", "_h", "ink_px")

    def __init__(self, integral: np.ndarray, cell: int, w: int, h: int, ink_px: int = 0):
        self._sum = integral
        self._cell = int(cell)
        self._gh, self._gw = int(integral.shape[0]) - 1, int(integral.shape[1]) - 1
        self._w, self._h = int(w), int(h)
        self.ink_px = int(ink_px)

    @classmethod
    def from_plate(cls, plate: np.ndarray, cell: int = BOUNDARY_CELL_PX,
                   luma_min: float = BOUNDARY_LUMA_MIN,
                   contrast_min: float = BOUNDARY_CONTRAST_MIN) -> "BoundaryInkMap | None":
        """Detect the hairline in a plate image (RGB or BGR; luma is channel-order agnostic)."""
        if plate is None:
            return None
        arr = np.asarray(plate)
        if arr.ndim == 3:
            luma = arr[..., :3].astype(np.float32).mean(axis=2)
        elif arr.ndim == 2:
            luma = arr.astype(np.float32)
        else:
            return None
        if luma.size == 0:
            return None
        u8 = np.clip(luma, 0, 255).astype(np.uint8)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
        tophat = cv2.morphologyEx(u8, cv2.MORPH_TOPHAT, kernel)
        ink = ((tophat >= float(contrast_min)) & (u8 >= float(luma_min))).astype(np.float32)
        h, w = ink.shape[:2]
        cell = max(1, int(cell))
        gw, gh = max(1, int(round(w / cell))), max(1, int(round(h / cell)))
        grid = cv2.resize(ink, (gw, gh), interpolation=cv2.INTER_AREA)
        integral = cv2.integral(grid.astype(np.float64))
        return cls(integral, cell, w, h, ink_px=int(ink.sum()))

    def cover(self, box) -> float:
        """Fraction of ``box`` (x0, y0, x1, y1) that boundary ink runs through (0..1)."""
        c = float(self._cell)
        gx0 = max(0, int(math.floor(float(box[0]) / c)))
        gy0 = max(0, int(math.floor(float(box[1]) / c)))
        gx1 = min(self._gw, int(math.ceil(float(box[2]) / c)))
        gy1 = min(self._gh, int(math.ceil(float(box[3]) / c)))
        if gx1 <= gx0 or gy1 <= gy0:
            return 0.0
        s = self._sum
        total = float(s[gy1, gx1] - s[gy0, gx1] - s[gy1, gx0] + s[gy0, gx0])
        cells = float((gx1 - gx0) * (gy1 - gy0))
        return max(0.0, min(1.0, total / cells))

    def with_strokes(self, polylines: list, width_px: float, closed: bool = True) -> "BoundaryInkMap":
        """Add bright vector strokes drawn on top of the plate (a highlighted region's outline).

        A territory wash draws its own ivory outline (modules.draw_outline_glow) above the
        plate; white type on that line has the same contrast problem the plate coastline has
        (panama t=9.8: "PANAMA" on the white Panama outline), so the placement must know it.
        """
        if not polylines:
            return self
        mask = np.zeros((self._h, self._w), np.uint8)
        w = max(1, int(round(float(width_px))))
        for pts in polylines:
            if len(pts) < 2:
                continue
            arr = np.asarray([[int(round(float(x))), int(round(float(y)))] for x, y in pts], np.int32)
            cv2.polylines(mask, [arr], bool(closed), 255, w, cv2.LINE_AA)
        grid_new = cv2.resize(mask.astype(np.float32) / 255.0, (self._gw, self._gh), interpolation=cv2.INTER_AREA)
        grid_old = np.diff(np.diff(self._sum, axis=0), axis=1).astype(np.float32)
        grid = np.maximum(grid_old, grid_new)
        return BoundaryInkMap(cv2.integral(grid.astype(np.float64)), self._cell,
                              self._w, self._h, ink_px=self.ink_px)


def leader_line(box, anchor, max_len: float | None = None, gap_px: float = 8.0) -> dict | None:
    """Geometry of a leader hairline from a label box to its anchor point, or None.

    Reference device (GGT `LeaderLabel`, Diomede 28.1 s, measured in
    research/ggt_tier1_devices_2026-11-15.md): when the target area is too busy to carry the
    word, the word sits in clean space and a thin hairline (~120 px) ends in a small dot on
    the place. The same 56 px + dot form is used by the channel's rank badges.

    The line starts ``gap_px`` outside the box edge nearest the anchor, so it never touches a
    glyph, and runs straight to the anchor. A leader longer than ``max_len`` is refused: past
    that distance the viewer stops reading it as "this label points there".
    """
    ax, ay = float(anchor[0]), float(anchor[1])
    bx0, by0, bx1, by1 = (float(v) for v in box)
    if bx0 <= ax <= bx1 and by0 <= ay <= by1:
        return None  # the anchor is under the type: the box itself points
    px = min(max(ax, bx0), bx1)
    py = min(max(ay, by0), by1)
    dx, dy = ax - px, ay - py
    dist = math.hypot(dx, dy)
    if dist <= 1e-6:
        return None
    ux, uy = dx / dist, dy / dist
    x0, y0 = px + ux * float(gap_px), py + uy * float(gap_px)
    length = math.hypot(ax - x0, ay - y0)
    if max_len is not None and length > float(max_len) + 1e-6:
        return None
    if length < 4.0:
        return None
    return {"x0": round(x0, 2), "y0": round(y0, 2), "x1": round(ax, 2), "y1": round(ay, 2),
            "len": round(length, 2)}


def point_box_distance(x: float, y: float, box: tuple) -> float:
    """Distance from a point to an axis-aligned box (0 if inside)."""
    x0, y0, x1, y1 = box
    dx = max(x0 - x, 0.0, x - x1)
    dy = max(y0 - y, 0.0, y - y1)
    return math.hypot(dx, dy)


def seg_box_distance(x0: float, y0: float, x1: float, y1: float, box: tuple) -> float:
    """Minimum distance from a segment to an axis-aligned box (0 if they overlap)."""
    if _seg_inside_t(x0, y0, x1, y1, (float(box[0]), float(box[1]), float(box[2]), float(box[3]))) is not None:
        return 0.0
    # Endpoints vs box, plus closest point on each box edge vs the segment.
    best = min(point_box_distance(x0, y0, box), point_box_distance(x1, y1, box))
    edges = [
        (box[0], box[1], box[2], box[1]),
        (box[2], box[1], box[2], box[3]),
        (box[2], box[3], box[0], box[3]),
        (box[0], box[3], box[0], box[1]),
    ]
    for ax, ay, bx, by in edges:
        best = min(best, _seg_seg_distance(x0, y0, x1, y1, ax, ay, bx, by))
    return best


def _seg_seg_distance(ax: float, ay: float, bx: float, by: float,
                      cx: float, cy: float, dx: float, dy: float) -> float:
    """Minimum distance between two finite segments."""
    # Closest points on two segments (Ericson).
    abx, aby = bx - ax, by - ay
    cdx, cdy = dx - cx, dy - cy
    acx, acy = ax - cx, ay - cy
    a = abx * abx + aby * aby
    e = cdx * cdx + cdy * cdy
    f = cdx * acx + cdy * acy
    if a <= 1e-12 and e <= 1e-12:
        return math.hypot(ax - cx, ay - cy)
    if a <= 1e-12:
        s, t = 0.0, max(0.0, min(1.0, f / e))
    else:
        c = abx * acx + aby * acy
        if e <= 1e-12:
            t, s = 0.0, max(0.0, min(1.0, -c / a))
        else:
            b = abx * cdx + aby * cdy
            denom = a * e - b * b
            s = 0.0 if denom <= 1e-12 else max(0.0, min(1.0, (b * f - c * e) / denom))
            t = (b * s + f) / e
            if t < 0.0:
                t = 0.0
                s = max(0.0, min(1.0, -c / a))
            elif t > 1.0:
                t = 1.0
                s = max(0.0, min(1.0, (b - c) / a))
    px, py = ax + s * abx, ay + s * aby
    qx, qy = cx + t * cdx, cy + t * cdy
    return math.hypot(px - qx, py - qy)


def arrow_clears_boxes(x0: float, y0: float, x1: float, y1: float,
                       width: float, boxes: list, clear_px: float) -> bool:
    """True when the shaft (capsule of radius width/2 + clear_px) misses every box."""
    radius = max(0.0, float(width) * 0.5 + float(clear_px))
    for box in boxes:
        if seg_box_distance(x0, y0, x1, y1, box) <= radius + 1e-6:
            return False
    return True


def resolve_heading_arrow(mark: dict, boxes: list, clear_px: float,
                          abs_min: float, frame_w: float = 1080.0,
                          frame_h: float = 1920.0, margin: float = 4.0) -> dict | None:
    """Shift / shorten / hide a gold flow arrow so it does not cover typography.

    Tries the original length, then shorter shafts down to ``abs_min`` (the learned
    flow floor), then a small perpendicular shift of the tail at the shortest legal
    length, then hides. Returns a (possibly shortened/shifted) mark, or None.
    """
    L0 = float(mark.get("length") or 0.0)
    if L0 <= 0:
        return None
    rad = math.radians(float(mark.get("angle_deg") or 0.0))
    ux, uy = math.cos(rad), math.sin(rad)
    px, py = -uy, ux
    x0, y0 = float(mark["x"]), float(mark["y"])  # tail, away from the hull
    hx, hy = x0 + ux * L0, y0 + uy * L0          # head, at the stern
    width = float(mark.get("width") or 10.6)

    def _tail(length, sx=0.0, sy=0.0) -> tuple[float, float, float]:
        # Retract the tail toward the (possibly shifted) head; the arrow still points at the hull.
        head_x, head_y = hx + sx, hy + sy
        return head_x - ux * length, head_y - uy * length, length

    def _ok(x, y, length) -> bool:
        x1, y1 = x + ux * length, y + uy * length
        box = (min(x, x1) - 2, min(y, y1) - 2, max(x, x1) + 2, max(y, y1) + 2)
        if box[0] < margin or box[1] < margin or box[2] > frame_w - margin or box[3] > frame_h - margin:
            return False
        return arrow_clears_boxes(x, y, x1, y1, width, boxes, clear_px)

    lengths = [L0]
    # A few intermediate lengths, then the learned floor (never below it).
    for frac in (0.85, 0.70, 0.55):
        L = max(float(abs_min), L0 * frac)
        if L + 0.5 < lengths[-1]:
            lengths.append(L)
    if float(abs_min) + 0.5 < lengths[-1]:
        lengths.append(float(abs_min))

    for L in lengths:
        tx, ty, _ = _tail(L)
        if _ok(tx, ty, L):
            out = dict(mark)
            out["x"], out["y"], out["length"] = tx, ty, L
            return out

    # Lateral shift of the whole shaft at the shortest legal length, same heading.
    L = min(L0, max(float(abs_min), lengths[-1]))
    for sign in (1.0, -1.0):
        for mul in (1.0, 2.0):
            dx, dy = px * float(clear_px) * mul * sign, py * float(clear_px) * mul * sign
            tx, ty, _ = _tail(L, dx, dy)
            if _ok(tx, ty, L):
                out = dict(mark)
                out["x"], out["y"], out["length"] = tx, ty, L
                return out
    return None

