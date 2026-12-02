#!/usr/bin/env python3
"""Visual event log and editorial narration binding.

The pixel gate stays the judge of coverage. This module does not draw a shape in
order to clear that gate. It records the visuals the renderer actually emits, and it
adds a mark only when a narration window has none.

That mark, when it is added, is a named place pin: the same red teardrop and place name
a spec ``pin`` already uses, at a geo point the sentence itself names. A sentence that
names no place and carries no other cue stays uncovered. An unlabeled plate is never
emitted.
"""
from __future__ import annotations

import re
from typing import Any

SCHEMA = "flipcut.visual_event_log/1.0"

# Ops that already put an editorial mark on the beat. A window with any of these is left
# alone. ``wash`` is the territory itself lighting up; stacking a second mark on it is not
# a missing cue.
CUE_OPS = {
    "dot", "ring", "label", "number", "measure", "route", "ship", "strikes", "unit", "fx",
    "wash", "fill", "hook_text", "curve_arrow", "flag_pair", "glow_pin", "chokepoint_ring",
    "pin", "micro_flag", "tactical", "leader", "target", "hatch_zone", "compare",
    "duration", "sticker", "marker",
}


def _label_text(op: dict) -> str:
    label = op.get("label")
    if isinstance(label, dict):
        return str(label.get("text") or "").strip()
    if isinstance(label, str):
        return label.strip()
    return str(op.get("text") or op.get("new_text") or op.get("base_text") or "").strip()


def is_editorial(op: dict | None) -> bool:
    """A mark the viewer was meant to read. A blank plate is not one.

    A pin this module adds has to carry the place name. A ring or a pin the spec
    already asked for is a cue even when the name sits on a separate label op.
    """
    if not op:
        return False
    kind = str(op.get("op") or "")
    if kind not in CUE_OPS:
        return False
    if kind == "pin" and op.get("added_by") == "editorial":
        return bool(_label_text(op))
    return True


def has_cue(ops: list[dict] | None) -> bool:
    """True when the beat already draws something, so enrichment must not add a mark."""
    return any(str((op or {}).get("op") or "") in CUE_OPS for op in (ops or []))


def _named_place(spec: dict, narration: str) -> tuple[str, list[float]] | None:
    """A geo point whose name the sentence actually says, longest name first.

    The match is the point's own key against the words of this sentence. No place is
    invented, and a key shorter than four letters is ignored so a stray ``of`` cannot
    become a pin.
    """
    points = ((spec.get("geo") or {}).get("points") or {})
    words = set(re.findall(r"[a-z0-9]+", str(narration or "").lower()))
    best: tuple[int, str, list[float]] | None = None
    for key, coord in points.items():
        if not isinstance(coord, (list, tuple)) or len(coord) < 2:
            continue
        tokens = [t for t in re.findall(r"[a-z0-9]+", str(key).lower()) if len(t) >= 4]
        if not tokens or not all(t in words for t in tokens):
            continue
        rank = sum(len(t) for t in tokens)
        if best is None or rank > best[0]:
            best = (rank, str(key).replace("_", " "), [float(coord[0]), float(coord[1])])
    if best is None:
        return None
    return best[1], best[2]


def _append_op(doc: dict, seg: dict, op: dict) -> None:
    ops = seg.get("ops")
    if ops is None:
        ops = []
        seg["ops"] = ops
    bid = str(seg.get("beat"))
    per_beat = doc.setdefault("by_beat", {})
    existing = per_beat.get(bid)
    if existing is None:
        per_beat[bid] = ops
    elif existing is not ops:
        existing.append(op)
    ops.append(op)


def enrich(doc: dict[str, Any], spec: dict, scene: dict | None = None) -> dict[str, Any]:
    """Add a named pin only where a window has no editorial cue. Otherwise leave it.

    ``scene`` is accepted so the render pipeline can keep passing the staging dict. The
    place comes from the spec's own geo points and the sentence, not from the camera.
    Calling this twice does not stack pins.
    """
    del scene  # the staging scene is not a source of new marks
    beats = {str(b.get("id")): b for b in (spec.get("beats") or [])}
    added = 0
    for seg in doc.get("segments") or []:
        beat = beats.get(str(seg.get("beat"))) or {}
        narr_ops = list(seg.get("ops") or [])
        spec_ops = list(beat.get("ops") or [])
        own_pins = [o for o in narr_ops if o.get("added_by") == "editorial"]
        others = [o for o in narr_ops if o.get("added_by") != "editorial"]
        if has_cue(spec_ops) or has_cue(others):
            seg["editorial"] = "existing"
            continue
        if own_pins:
            seg["editorial"] = "pin"
            continue
        named = _named_place(spec, str(seg.get("text") or beat.get("narration") or ""))
        if named is None:
            seg["editorial"] = "uncovered"
            continue
        label, at = named
        _append_op(doc, seg, {
            "op": "pin",
            "t0": round(float(seg.get("t0", 0.0)) + 0.12, 3),
            "at": at,
            "label": {"text": label},
            "added_by": "editorial",
            "why": "the sentence names this place and the beat draws nothing else",
        })
        seg["editorial"] = "pin"
        seg["new_visual"] = True
        added += 1
    counts = doc.setdefault("counts", {})
    counts["editorial_pins"] = sum(
        1 for s in (doc.get("segments") or []) for o in (s.get("ops") or [])
        if str(o.get("op")) == "pin" and o.get("added_by") == "editorial")
    counts["editorial_added"] = added
    counts["uncovered"] = sum(1 for s in (doc.get("segments") or []) if s.get("editorial") == "uncovered")
    return doc


class VisualEventLog:
    """One row per visual the renderer emitted. Not a prediction of the pixel gate.

    ``observe`` is safe on every frame: the same beat, kind, source and text are stored
    once. ``covered`` on a window means an editorial mark was recorded there. A window
    with none stays uncovered. The pixel gate is a separate measurement and is not
    satisfied by anything this log writes.
    """

    def __init__(self) -> None:
        self.events: list[dict] = []
        self._seen: set[tuple] = set()

    def observe(self, *, beat: str, kind: str, t: float, source: str, text: str = "",
                editorial: bool = False) -> None:
        key = (str(beat), str(kind), str(source), str(text))
        if key in self._seen:
            return
        self._seen.add(key)
        row = {
            "t": round(float(t), 3),
            "beat": str(beat),
            "kind": str(kind),
            "source": str(source),
            "editorial": bool(editorial),
            "phase": "shown",
        }
        if text:
            row["text"] = text
        self.events.append(row)

    def note_op(self, ctx: dict, op: dict, source: str = "narration") -> None:
        if float(ctx.get("t", 0.0)) + 1e-9 < float(op.get("t0", 0.0) or 0.0):
            return
        self.observe(beat=str(ctx.get("bid")), kind=str(op.get("op") or ""),
                     t=float(ctx.get("t", 0.0)), source=source, text=_label_text(op),
                     editorial=is_editorial(op))

    def report(self, segments: list[dict]) -> dict[str, Any]:
        rows = []
        for seg in segments:
            t0, t1 = float(seg.get("t0", 0.0)), float(seg.get("t1", 0.0))
            hits = [e for e in self.events
                    if e.get("editorial") and t0 - 1e-6 <= float(e["t"]) <= t1 + 1e-6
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
            "uncovered": len(rows) - covered,
            "coverage": round(covered / len(rows), 4) if rows else None,
            "pixel_gate": "not assumed; qc_narr_visual measures the frames",
        }


def beat_windows(timing: dict, beats: list[dict]) -> list[dict]:
    starts, ends = timing.get("beat_starts") or [], timing.get("beat_ends") or []
    out = []
    for i, beat in enumerate(beats):
        if i >= len(starts) or i >= len(ends):
            break
        out.append({"beat": beat.get("id"), "t0": float(starts[i]), "t1": float(ends[i])})
    return out
