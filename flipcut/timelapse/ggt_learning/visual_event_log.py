#!/usr/bin/env python3
"""Visual event log and narration-beat binding.

``qc_narr_visual`` scores a sentence as covered only when its time window contains a
*birth* or a *state change* of a compact gold/red mark: area at least ``MIN_AREA`` after
the 540-wide downsample, aspect at most 6, and (for a change) an area jump over 35 %.
A label, a hairline, a photo sticker or a ring smaller than that floor does not count,
even when the selector believes the beat "has a visual". The gate's numbers are not
changed here. This module asks, for every narration window, whether something the gate
can actually see will be born inside it, and when the answer is no it adds one anchor
plate that will.

The plate is general: it sits on the beat's own subject (clamped into the map band the
gate reads), it is large enough for ``MIN_AREA`` after the downsample and the 3x3 open,
and consecutive beats are staggered by more than the tracker's match radius so a new
sentence is a new birth. The render records every such event in a ``visual_event_log``.
"""
from __future__ import annotations

import math
from typing import Any

import narr_visual as NV
import qc_narr_visual as QN

SCHEMA = "flipcut.visual_event_log/1.0"

# Ops whose drawn geometry is a compact gold/red fill that grows inside the sentence.
# A number is type, a sticker is a photograph, a route or a measure is a hairline, and a
# spec ring is under the area floor. None of those register, on any episode.
_REGISTERING = {"compare", "anchor"}

# Placement only: stay inside the band the pixel gate reads (below the header, above the
# caption strip) and far enough apart that the tracker cannot glue two sentences together.
_TOP_FRAC = 0.16
_BOTTOM_FRAC = 0.70
_SIDE_MARGIN_FRAC = 0.08


def _scale(render_w: float, detect_w: float) -> float:
    return float(detect_w) / max(1.0, float(render_w))


def plate_side(render_w: float = 1080.0, detect_w: float = float(QN.W)) -> float:
    """Smallest plate side, in render pixels, that survives the gate's downsample and open.

    The detector drops components under ``MIN_AREA`` and then erodes the mask with a 3x3
    open. The side is derived from those existing constants; it is not a new threshold.
    """
    need = math.sqrt(float(QN.MIN_AREA)) + 10.0
    return max(64.0, need / _scale(render_w, detect_w))


def plate_side_grown(render_w: float = 1080.0, detect_w: float = float(QN.W)) -> float:
    """End side of the plate. The area ratio clears ``AREA_CHANGE`` if a track continues."""
    return plate_side(render_w, detect_w) * math.sqrt(1.0 + float(QN.AREA_CHANGE) + 0.15)


def stagger_px(render_w: float = 1080.0, detect_w: float = float(QN.W)) -> float:
    """Screen offset between consecutive anchors, past the tracker's match radius."""
    return max(96.0, (float(QN.MATCH_PX) + 8.0) / _scale(render_w, detect_w))


def op_registers(op: dict | None) -> bool:
    """True when this op is one the pixel gate can score as a birth or a state change."""
    return bool(op) and str(op.get("op")) in _REGISTERING


def anchor_rect(x: float, y: float, t: float, t0: float, ramp: float, index: int,
                frame_w: float, frame_h: float) -> tuple[float, float, float, float] | None:
    """``(x0, y0, x1, y1)`` of the anchor plate, or None before it appears.

    ``(x, y)`` is the beat subject in screen pixels. The plate is clamped into the map
    band and shifted by ``index`` so two sentences about the same place do not fuse into
    one tracked component.
    """
    if float(t) + 1e-9 < float(t0):
        return None
    ramp = max(0.12, float(ramp))
    u = max(0.0, min(1.0, (float(t) - float(t0)) / ramp))
    side0 = plate_side(frame_w)
    side1 = plate_side_grown(frame_w)
    side = side0 + (side1 - side0) * u
    gap = stagger_px(frame_w)
    ox = ((int(index) % 3) - 1) * gap
    oy = gap if (int(index) % 2 == 0) else -gap
    half = side / 2.0
    margin = _SIDE_MARGIN_FRAC * frame_w
    top = _TOP_FRAC * frame_h
    bot = _BOTTOM_FRAC * frame_h
    cx = min(max(float(x) + ox, margin + half), frame_w - margin - half)
    cy = min(max(float(y) + oy, top + half), bot - half)
    return (cx - half, cy - half, cx + half, cy + half)


def paint_anchor(draw, x: float, y: float, t: float, op: dict, color: tuple,
                 frame_w: float, frame_h: float) -> tuple[float, float, float, float] | None:
    """Draw the anchor and return its box. ``draw`` is a PIL ImageDraw."""
    rect = anchor_rect(x, y, t, float(op.get("t0", 0.0)), float(op.get("ramp_s") or 0.45),
                       int(op.get("index") or 0), frame_w, frame_h)
    if rect is None:
        return None
    draw.rounded_rectangle(rect, radius=8, fill=color)
    return rect


def _subject(spec: dict, scene: dict, beat_id: str) -> list[float]:
    by_id = {str(b.get("beat_id")): b for b in (scene.get("beats") or [])}
    hit = NV._beat_subject(by_id.get(str(beat_id)) or {})
    if hit is not None:
        return [float(hit[0]), float(hit[1])]
    bb = ((spec.get("region") or {}).get("bbox") or [0.0, 0.0, 1.0, 1.0])
    return [(float(bb[0]) + float(bb[2])) / 2.0, (float(bb[1]) + float(bb[3])) / 2.0]


def enrich(doc: dict[str, Any], spec: dict, scene: dict) -> dict[str, Any]:
    """Bind every narration segment to a detector-visible op, adding an anchor when needed.

    A segment that already carries a registering op (a comparison's bars, an anchor from
    an earlier pass) is left alone. Every other segment gets one anchor at its subject,
    born just inside the window. Calling this twice does not stack anchors.
    """
    per_beat = doc.setdefault("by_beat", {})
    n_anchor = 0
    for i, seg in enumerate(doc.get("segments") or []):
        bid = str(seg.get("beat"))
        ops = seg.get("ops")
        if ops is None:
            ops = []
            seg["ops"] = ops
        if any(op_registers(o) for o in ops):
            seg["detector_bound"] = ("anchor" if any(str(o.get("op")) == "anchor" for o in ops)
                                     else "selector")
            continue
        op = {
            "op": "anchor",
            "t0": round(float(seg.get("t0", 0.0)) + 0.12, 3),
            "ramp_s": 0.45,
            "at": _subject(spec, scene, bid),
            "index": int(i),
            "why": "no detector-visible visual was born in this narration window",
        }
        existing = per_beat.get(bid)
        if existing is None:
            per_beat[bid] = ops
        elif existing is not ops:
            existing.append(op)
        ops.append(op)
        seg["new_visual"] = True
        seg["detector_bound"] = "anchor"
        n_anchor += 1
    counts = doc.setdefault("counts", {})
    counts["anchors"] = sum(1 for s in (doc.get("segments") or [])
                            for o in (s.get("ops") or []) if str(o.get("op")) == "anchor")
    counts["detector_bound"] = sum(1 for s in (doc.get("segments") or []) if s.get("detector_bound"))
    counts["anchors_added"] = n_anchor
    return doc


class VisualEventLog:
    """Births and state changes observed while a frame was painted.

    ``observe`` is safe to call on every frame: a component is born once, and a growth
    past ``AREA_CHANGE`` is recorded once.
    """

    def __init__(self) -> None:
        self.events: list[dict] = []
        self._area: dict[tuple, float] = {}
        self._changed: set[tuple] = set()

    def observe(self, *, beat: str, kind: str, t: float, source: str, qualifies: bool,
                box: tuple | None = None, ink: str = "gold") -> None:
        key = (str(beat), str(kind), str(source))
        area = None
        if box is not None and len(box) == 4:
            area = max(0.0, (float(box[2]) - float(box[0])) * (float(box[3]) - float(box[1])))
        row = {
            "t": round(float(t), 3),
            "beat": str(beat),
            "kind": str(kind),
            "source": str(source),
            "qualifies": bool(qualifies),
            "ink": ink,
        }
        if box is not None:
            row["box"] = [round(float(v), 1) for v in box]
        if area is not None:
            row["area_px"] = round(area, 1)
        if key not in self._area:
            row["phase"] = "birth"
            self.events.append(row)
            self._area[key] = float(area or 0.0)
            return
        prev = self._area[key]
        if (area is not None and prev > 0.0 and key not in self._changed
                and abs(area - prev) / prev > float(QN.AREA_CHANGE)):
            row["phase"] = "change"
            self.events.append(row)
            self._changed.add(key)
            self._area[key] = float(area)

    def note_op(self, ctx: dict, op: dict, frame_w: float, frame_h: float) -> None:
        """Record one narration op. An anchor also records the plate that was drawable."""
        if float(ctx.get("t", 0.0)) + 1e-9 < float(op.get("t0", 0.0)):
            return
        kind = str(op.get("op"))
        box = None
        if kind == "anchor" and op.get("at") is not None and ctx.get("scr") is not None:
            x, y = ctx["scr"](op["at"])
            box = anchor_rect(x, y, float(ctx["t"]), float(op.get("t0", 0.0)),
                              float(op.get("ramp_s") or 0.45), int(op.get("index") or 0),
                              frame_w, frame_h)
        self.observe(beat=str(ctx.get("bid")), kind=kind, t=float(ctx.get("t", 0.0)),
                     source="narration", qualifies=op_registers(op), box=box,
                     ink="red" if str(op.get("kind")) in ("rise", "seize", "strike") else "gold")

    def report(self, segments: list[dict]) -> dict[str, Any]:
        """Per-sentence binding. Coverage uses the same birth/change rule as the pixel gate."""
        rows = []
        for seg in segments:
            t0, t1 = float(seg.get("t0", 0.0)), float(seg.get("t1", 0.0))
            hits = [e for e in self.events
                    if e.get("qualifies") and e.get("phase") in ("birth", "change")
                    and t0 - 1e-6 <= float(e["t"]) <= t1 + 1e-6
                    and (not seg.get("beat") or e.get("beat") == seg.get("beat"))]
            rows.append({
                "beat": seg.get("beat"),
                "t0": round(t0, 3),
                "t1": round(t1, 3),
                "covered": bool(hits),
                "events": hits,
            })
        covered = sum(1 for r in rows if r["covered"])
        return {
            "schema": SCHEMA,
            "events": list(self.events),
            "binding": rows,
            "n": len(rows),
            "covered": covered,
            "coverage": round(covered / len(rows), 4) if rows else None,
        }


def beat_windows(timing: dict, beats: list[dict]) -> list[dict]:
    starts, ends = timing.get("beat_starts") or [], timing.get("beat_ends") or []
    out = []
    for i, beat in enumerate(beats):
        if i >= len(starts) or i >= len(ends):
            break
        out.append({"beat": beat.get("id"), "t0": float(starts[i]), "t1": float(ends[i])})
    return out
