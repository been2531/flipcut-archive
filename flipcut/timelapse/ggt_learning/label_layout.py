"""Deterministic label / callout placement that avoids other labels and assets.

Offsets are a fixed spiral of screen-pixel deltas. The first candidate with
zero overlap against reserved rectangles wins; if none is clear, the
minimum-overlap candidate is used. Same inputs always yield the same output.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Safe band on 1080x1920 — same formulas as render_event_test
FRAME_W, FRAME_H = 1080, 1920
SAFE_TOP = int(FRAME_H * 0.145)  # 278
CAPTION_CENTER = int(round(FRAME_H * 0.714))  # 1371
# draw_map_label keeps the anchor in [SAFE_TOP+24, CAPTION_CENTER-110]
LABEL_Y_MAX = CAPTION_CENTER - 110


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


def _in_safe(box: tuple[int, int, int, int], kind: str = "place") -> bool:
    if box[0] < 8 or box[2] > FRAME_W - 8:
        return False
    cy = 0.5 * (box[1] + box[3])
    h = box[3] - box[1]
    if kind == "number":
        return cy >= SAFE_TOP + h * 0.5 + 8 and cy <= CAPTION_CENTER - 130 - h * 0.5
    return cy >= SAFE_TOP + 24 and cy <= LABEL_Y_MAX


def place_one(
    spec: LabelSpec,
    reserved: list[tuple[int, int, int, int]],
    offsets: list[tuple[int, int]] | None = None,
) -> PlacedLabel:
    ax, ay = int(round(spec.anchor_x)), int(round(spec.anchor_y))
    best: PlacedLabel | None = None
    for dx, dy in (offsets or OFFSETS):
        x, y = ax + dx, ay + dy
        box = _box_at(spec, x, y)
        if not _in_safe(box, spec.kind):
            continue
        frac = occluded_frac(box, reserved)
        cand = PlacedLabel(spec.text, x, y, box, spec.kind, frac, (dx, dy))
        if frac <= 1e-6:
            return cand
        if best is None or frac < best.occluded_frac:
            best = cand
    if best is not None:
        return best
    # Everything is in the caption/top band: clamp into the safe band and accept
    x = min(FRAME_W - spec.width // 2 - 8, max(spec.width // 2 + 8, ax))
    y_hi = (CAPTION_CENTER - 130 - spec.height * 0.5) if spec.kind == "number" else LABEL_Y_MAX
    y_lo = SAFE_TOP + (spec.height * 0.5 + 8 if spec.kind == "number" else 24)
    y = int(min(y_hi, max(y_lo, ay)))
    box = _box_at(spec, x, y)
    return PlacedLabel(spec.text, x, y, box, spec.kind, occluded_frac(box, reserved), (x - ax, y - ay))


def place_all(
    specs: list[LabelSpec],
    asset_boxes: list[tuple[int, int, int, int]] | None = None,
) -> list[PlacedLabel]:
    """Place labels in given order. Earlier labels are reserved for later ones."""
    reserved = list(asset_boxes or [])
    placed: list[PlacedLabel] = []
    # numbers first (larger, more important), then place names, then callouts
    order = sorted(range(len(specs)), key=lambda i: ({"number": 0, "place": 1, "callout": 2}.get(specs[i].kind, 3), i))
    slot: list[PlacedLabel | None] = [None] * len(specs)
    for i in order:
        p = place_one(specs[i], reserved)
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
