#!/usr/bin/env python3
"""Shot pacing: keep measured camera holds inside the gate for any episode spec.

``camera_planner.validate_plan`` counts a static run — a stretch where zoom stays under
2.5 %/s and pan under 0.025 H/s, sampled at 0.1 s — and fails it when the run is longer
than ``hold_max_s`` (2.5 s) or, once it is long enough to count, shorter than
``hold_min_s`` (0.5 s). An ``exp_out`` glide spends its last stretch almost flat, and that
tail plus the read hold after it is one run. A beat that already "has a move" can still
park for several seconds. That is a property of the easing, not of one episode.

``pace`` does two things, both from the measured reference tables and neither naming an
episode:

1. ``cadence`` cuts every narration beat into the reference's own shot length. The
   reference changes shot every 2.4 s (median) and never holds one past 4.6 s (p90), while a
   beat lasts as long as its sentence. Inside each beat the plan is split into shots at that
   cadence and the boundary is a fast zoom-through - the reference's dominant transition
   (82-87 % of its detected transitions): a 1.5x scale change in ~0.3 s, which the shared
   detector (``segment_scenes.detect_transitions``, |zoom| >= 120 %/s) reads as one, and the
   shots alternate between the beat's own framing and a tighter one so the frame never grows
   past what the beat already asked for.

2. It inserts a closed framing breath inside every static run the hold gate would fail for
   being too long. The breath is a linear push-in and return on the shot that is already
   framed: constant-ratio zoom, fast enough to be a real glide (above the static floor and
   above the 8 %/s glide threshold) and well under the zoom p90 cap. It leaves from the
   camera state the plan already had and returns to the state the plan already had, and the
   curve on either side is the original curve (a clip keeps its parent's ease parameter), so
   the rest of the episode does not move.

Thresholds are read from the same presets and learned tables the gates read. Nothing here
names an episode or loosens a limit.
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

import camera_planner as CP
import style_system as SS

# A push the hold gate cannot call static and the glide gate still calls a move.
# The zoom p90 cap (about 73 %/s) is applied on top of this, never instead of it.
_BREATH_ZOOM_PCT_S = 16.0
# Planned static pieces stay this far inside the gate so the 0.1 s sample grid cannot
# round a repaired run back over the cap or under the minimum.
_INSIDE_MAX_S = 0.35
_INSIDE_MIN_S = 0.20
_BREATH_S = 0.80
_BREATH_FLOOR_S = 0.46
# ``segment_scenes.detect_transitions`` calls a frame a zoom-through at this rate; a shot
# boundary is planned to clear it, so the cut the viewer sees is the cut the QC measures.
_ZOOM_THROUGH_DETECT_PCT_S = 120.0
_DETECT_FPS = 8.0
# Margin over the detector floor: the affine estimate on a real frame reports a little less
# than the plan's exact log-lerp rate, so the bridge is planned this much faster.
_DETECT_MARGIN = 1.35
# A planned static piece keeps this much more than the gate's floor: a 0.5 s segment that
# starts between two samples measures 0.4 s on the gate's 0.1 s grid.
_HOLD_PAD_S = 0.10


def _bounds(presets: dict[str, Any]) -> dict[str, float]:
    box = (presets.get("camera_policy") or {}).get("qc_bounds") or {}
    return {
        "hold_min": float(box.get("hold_min_s", 0.5)),
        "hold_max": float(box.get("hold_max_s", 2.5)),
        "zoom_cap": float(box.get("zoom_pct_s_p90_upper_bound", 73.5)),
    }


def _push_factor(half_s: float, zoom_cap: float, dt: float = CP.SAMPLE_DT) -> float:
    """Span ratio of a push-in whose per-sample zoom rate sits inside the gate.

    Log-lerp zoom (what ``lerp_cam`` does) has a constant span ratio per second, so every
    sample of the breath is the same rate: above the static floor, under the p90 cap.
    """
    rate = min(_BREATH_ZOOM_PCT_S, max(CP.STATIC_ZOOM_PCT_S * 3.0, zoom_cap * 0.25))
    rate = min(rate, zoom_cap * 0.45)
    step = 1.0 / (1.0 + rate * dt / 100.0)
    return float(step ** (max(half_s, dt) / dt))


def _on_grid(t: float, dt: float = CP.SAMPLE_DT) -> float:
    """Snap to the gate's sample grid so a push and its return never share one sample.

    A sample that starts on the way in and ends on the way out measures a zero zoom,
    and the gate would call that sample static. Landing the apex on a sample keeps
    every step inside the breath on one side of the turn.
    """
    return round(round(float(t) / dt) * dt, 5)


def _merc(plan: CP.EventCameraPlan, t: float) -> tuple[float, float, float]:
    lon, lat, span_deg, _ = plan.evaluate(float(t))
    return (CP.lon_to_merc_x(lon), CP.lat_to_merc_y(lat), float(span_deg) / 360.0)


def _layout(t0: float, t1: float, hold_max: float, hold_min: float) -> list[tuple[float, float]]:
    """Breath windows that split ``[t0, t1]`` into static pieces the gate accepts."""
    dur = float(t1) - float(t0)
    if round(dur, 2) <= hold_max + 1e-6:
        return []
    target = max(hold_min + 0.4, hold_max - _INSIDE_MAX_S)
    piece_min = hold_min + _INSIDE_MIN_S
    n = max(2, int(math.ceil(dur / target)))
    # Positive breath time left after every static piece has its minimum.
    room = dur - n * piece_min
    if room <= 1e-6:
        n = 2
        room = dur - n * piece_min
    breath = min(_BREATH_S, room / max(1, n - 1))
    breath = max(_BREATH_FLOOR_S, breath)
    # If the floor ate the minimum pieces, give the pieces the time and keep the breath
    # just long enough that every sample inside it is moving.
    if dur - (n - 1) * breath < n * piece_min:
        breath = max(0.30, (dur - n * hold_min) / max(1, n - 1))
    piece = (dur - (n - 1) * breath) / n
    windows = []
    cursor = float(t0)
    for _ in range(n - 1):
        cursor += piece
        windows.append((cursor, cursor + breath))
        cursor += breath
    return windows


def _clip(seg: CP.Segment, t0: float, t1: float, f0: float, f1: float) -> CP.Segment | None:
    """The portion ``f0..f1`` of ``seg``, keeping the parent's ease and route parameter."""
    if t1 - t0 < 1e-4 or f1 - f0 < 1e-6:
        return None
    eu0, eu1 = float(seg.ease_u0), float(seg.ease_u1)
    pu0, pu1 = float(seg.path_u0), float(seg.path_u1)
    return CP.Segment(
        t0=float(t0), t1=float(t1), kind=seg.kind,
        state_a=seg.state_a, state_b=seg.state_b,
        waypoints=seg.waypoints,
        span_mx_start=seg.span_mx_start, span_mx_end=seg.span_mx_end,
        reason=seg.reason, easing=seg.easing,
        ease_u0=eu0 + (eu1 - eu0) * f0, ease_u1=eu0 + (eu1 - eu0) * f1,
        path_u0=pu0 + (pu1 - pu0) * f0, path_u1=pu0 + (pu1 - pu0) * f1,
    )


def _excise(segments: list[CP.Segment], b0: float, b1: float) -> list[CP.Segment]:
    out: list[CP.Segment] = []
    for seg in segments:
        if seg.t1 <= b0 + 1e-9 or seg.t0 >= b1 - 1e-9:
            out.append(seg)
            continue
        dur = max(1e-9, float(seg.t1) - float(seg.t0))
        if seg.t0 < b0 - 1e-9:
            pre = _clip(seg, seg.t0, b0, 0.0, (b0 - seg.t0) / dur)
            if pre is not None:
                out.append(pre)
        if seg.t1 > b1 + 1e-9:
            post = _clip(seg, b1, seg.t1, (b1 - seg.t0) / dur, 1.0)
            if post is not None:
                out.append(post)
    return out


def _insert(plan: CP.EventCameraPlan, b0: float, b1: float, zoom_cap: float) -> None:
    """Replace ``[b0, b1]`` with a push-in that starts and ends on the plan's own states."""
    s0 = _merc(plan, b0)
    s1 = _merc(plan, b1)
    mid_t = _on_grid(b0 + (b1 - b0) * 0.5)
    mid_t = min(b1 - CP.SAMPLE_DT, max(b0 + CP.SAMPLE_DT, mid_t))
    half = max(CP.SAMPLE_DT, min(mid_t - b0, b1 - mid_t))
    factor = _push_factor(half, zoom_cap)
    span = 0.5 * (s0[2] + s1[2]) * factor
    mid = (0.5 * (s0[0] + s1[0]), 0.5 * (s0[1] + s1[1]), span)
    breath = [
        CP.Segment(t0=b0, t1=mid_t, kind="transition", state_a=s0, state_b=mid,
                   reason="shot_breath:push_in", easing="zoom_through"),
        CP.Segment(t0=mid_t, t1=b1, kind="transition", state_a=mid, state_b=s1,
                   reason="shot_breath:return", easing="zoom_through"),
    ]
    # States were sampled from the plan *before* this window is cut, so a later window
    # that has not been cut yet still evaluates as the original curve.
    plan.segments = _excise(plan.segments, b0, b1) + breath
    plan.segments.sort(key=lambda s: (s.t0, s.t1, s.reason))


def shots(plan: CP.EventCameraPlan, dedupe_s: float | None = None) -> list[float]:
    """Camera shot lengths: the time between the plan's own visible shot changes.

    A shot changes where the plan jumps or whips - the segments ``transition_segments`` and
    this module mark ``zoom_through`` / ``cut``. A slow glide is a move inside a shot, so it
    does not open one; that is the same rule the reference's detector applies to its frames.
    Two shot changes closer together than the detector's own 0.4 s dedupe window are one
    change (``segment_scenes.detect_transitions`` keeps the first and drops the rest), so the
    plan is read with the same window instead of inventing a shot between them.
    """
    segs = list(getattr(plan, "segments", None) or [])
    if not segs:
        return []
    win = float(dedupe_s if dedupe_s is not None else shot_table()["min"])
    bounds = [0.0]
    for seg in sorted(segs, key=lambda s: (s.t0, s.t1, s.reason)):
        if seg.easing in ("zoom_through", "cut") and float(seg.t0) - bounds[-1] >= win - 1e-9:
            bounds.append(float(seg.t0))
    bounds.append(float(getattr(plan, "duration_s", bounds[-1])))
    return [round(b - a, 3) for a, b in zip(bounds, bounds[1:]) if b - a > 1e-6]


def shot_table() -> dict[str, float]:
    """The reference's own shot lengths (``learned_reference_extras.cuts``), via style_system.

    ``p50`` is the cadence a beat is cut at and ``p90`` the longest shot the reference ever
    holds; ``min_shot_s`` is the shortest shot its detector counts. A missing table raises
    instead of falling back to a number invented here.
    """
    cuts = ((SS.load().get("reference_extras") or {}).get("cuts") or {})
    ln = cuts.get("shot_len_s") or {}
    if ln.get("p50") is None or ln.get("p90") is None:
        raise KeyError("learned_reference_extras.cuts.shot_len_s is missing; run "
                       "measure_reference_extras.py (no shot length is guessed here)")
    return {"target": float(ln["p50"]), "hard": float(ln["p90"]),
            "min": float(cuts.get("min_shot_s") or 0.4)}


def _fast_bridge_s(ratio: float, cap_s: float) -> float:
    """Bridge duration that makes ``ratio`` read as the detector's zoom-through.

    The detector reports ``(scale_per_frame - 1) * fps * 100``, so a log-lerp bridge of
    ``ratio`` over ``d`` seconds reads ``(ratio**(1/(fps*d)) - 1) * fps * 100``. Solve that
    for the detector floor with a margin, and never plan slower than the learned cap.
    """
    floor = 1.0 + _ZOOM_THROUGH_DETECT_PCT_S * _DETECT_MARGIN / (100.0 * _DETECT_FPS)
    # The reference's transition is a *snap*: two to three frames, read as one gesture. A bridge
    # long enough to be tracked frame by frame (the old 0.27 s solve) is a whip instead: the map
    # smears for eight frames and every 1 px ridge in it changes brightness between frames, which
    # is exactly what motion_strip's border_flicker then measures (0.28-0.36 vs 0.26 on a
    # shipped episode).
    # Three frames still clear the detector floor by a wide margin (1.5x in 0.1 s = 500 %/s).
    return max(3.0 / 30.0, min(float(cap_s), math.log(max(1.0001, ratio)) / (math.log(floor) * _DETECT_FPS)))


def _scaled(state: tuple[float, float, float], mult: float) -> tuple[float, float, float]:
    return (float(state[0]), float(state[1]), float(state[2]) * float(mult))


def _copy_plan(plan: CP.EventCameraPlan) -> CP.EventCameraPlan:
    """A plan with its own segments, so a trial cut set cannot change the caller's plan."""
    import copy as _copy
    out = CP.EventCameraPlan(segments=[_copy.deepcopy(s) for s in plan.segments],
                             duration_s=plan.duration_s, easing_k=plan.easing_k,
                             safe_y_band=getattr(plan, "safe_y_band", (0.14, 0.66)),
                             aspect_wh=getattr(plan, "aspect_wh", 1080.0 / 1920.0))
    out.transition_counts = dict(getattr(plan, "transition_counts", {}) or {})
    return out


def _split(segments: list[CP.Segment], times: list[float]) -> list[CP.Segment]:
    """Cut segments at ``times`` (a clip keeps its parent's ease, so nothing re-eases)."""
    out = list(segments)
    for t in sorted({round(float(x), 5) for x in times}):
        nxt: list[CP.Segment] = []
        for seg in out:
            if not (seg.t0 + 1e-6 < t < seg.t1 - 1e-6):
                nxt.append(seg)
                continue
            dur = max(1e-9, float(seg.t1) - float(seg.t0))
            f = (t - float(seg.t0)) / dur
            left = _clip(seg, seg.t0, t, 0.0, f)
            right = _clip(seg, t, seg.t1, f, 1.0)
            if left is not None:
                nxt.append(left)
            if right is not None:
                nxt.append(right)
        out = nxt
    return out


def _rescale(segments: list[CP.Segment], t0: float, t1: float, mult: float) -> None:
    """Multiply the span of every segment inside ``[t0, t1]`` by ``mult`` (in place)."""
    if abs(mult - 1.0) < 1e-9:
        return
    for seg in segments:
        if seg.t0 < t0 - 1e-6 or seg.t1 > t1 + 1e-6:
            continue
        seg.state_a = _scaled(seg.state_a, mult)
        seg.state_b = _scaled(seg.state_b, mult)
        if seg.span_mx_start is not None:
            seg.span_mx_start = float(seg.span_mx_start) * mult
        if seg.span_mx_end is not None:
            seg.span_mx_end = float(seg.span_mx_end) * mult


def beat_windows(plan: CP.EventCameraPlan, scene: dict | None) -> list[tuple[str, float, float]]:
    """``(beat_id, t0, t1)`` of the plan's beats, from the scene or from the segment reasons.

    ``build_event_camera_plan`` names every segment ``"<beat_id>:<what>"``, so the plan alone
    carries the beat windows; the scene is preferred when the caller has it, because a beat
    whose events built no segment would otherwise be invisible.
    """
    if scene:
        out = []
        for b in scene.get("beats") or []:
            bid = str(b.get("beat_id") or b.get("id") or "")
            if not bid or b.get("t_start") is None or b.get("t_end") is None:
                continue
            out.append((bid, float(b["t_start"]), float(b["t_end"])))
        if out:
            return sorted(out, key=lambda r: r[1])
    seen: dict[str, list[float]] = {}
    for seg in plan.segments:
        bid = str(seg.reason).split(":", 1)[0]
        if not bid:
            continue
        box = seen.setdefault(bid, [float(seg.t0), float(seg.t1)])
        box[0] = min(box[0], float(seg.t0))
        box[1] = max(box[1], float(seg.t1))
    return sorted(((b, v[0], v[1]) for b, v in seen.items()), key=lambda r: r[1])


def named_points(spec: dict | None) -> dict[str, list[tuple[float, float]]]:
    """The map points each beat names: its labels, pins, numbers, rings and units.

    A cut may tighten the frame, but it may not take off screen a point the sentence is
    talking about - that is how a beat's own cue (a name, a pin, a figure) stops being a
    birth in the coverage measure. Read from the spec's ops, so nothing is per episode.
    """
    out: dict[str, list[tuple[float, float]]] = {}
    if not spec:
        return out
    points = ((spec.get("geo") or {}).get("points") or {})

    def resolve(key):
        if isinstance(key, (list, tuple)) and len(key) >= 2 and all(isinstance(v, (int, float)) for v in key[:2]):
            return (float(key[0]), float(key[1]))
        if isinstance(key, str) and key in points:
            pt = points[key]
            return (float(pt[0]), float(pt[1]))
        return None

    for beat in spec.get("beats") or []:
        bid = str(beat.get("id"))
        got: list[tuple[float, float]] = []
        for op in beat.get("ops") or []:
            for key in ("at", "at_mid_of", "arrow_at"):
                if op.get(key) is None:
                    continue
                val = resolve(op[key])
                if isinstance(val, list):
                    got.extend(val)
                elif val is not None:
                    got.append(val)
        if got:
            out[bid] = got
    return out


def _keeps_points(plan: CP.EventCameraPlan, t: float, ratio: float,
                  pts: list[tuple[float, float]]) -> bool:
    """True when every named point still sits inside the tightened frame at ``t``."""
    import episode_kit as K
    lon, lat, span, _kind = plan.evaluate(float(t))
    tight = float(span) / float(ratio)
    for p in pts:
        x, y = K.MP_screen(p, lon, lat, tight)
        if not (0.05 * K.W <= x <= 0.95 * K.W and 0.08 * K.H <= y <= 0.94 * K.H):
            return False
    return True


def cut_times(plan: CP.EventCameraPlan, t0: float, t1: float, st: dict[str, float],
              bridge_s: float, hold_min: float = 0.5, ratio: float = 1.5,
              focus: list[tuple[float, float]] | None = None) -> list[float]:
    """Shot boundaries inside one beat, on the reference's median shot length.

    A boundary is dropped when it lands on a shot change the plan already has (its own
    zoom-through, cut or route follow): the beat keeps the move it was written with, and a
    second transition half a beat later would be the pumping this pass exists to avoid.
    A boundary inside a static read hold also keeps ``hold_min`` of that hold on each side,
    because a cut that leaves a 0.3 s sliver is the hold gate's flash, not a shot.
    """
    span = float(t1) - float(t0)
    if span < st["target"] + bridge_s + st["min"]:
        return []
    # Only a real visible change blocks a boundary. A route follow is a continuous move
    # inside a shot, so the cadence may cut during one (the follow keeps its own tip).
    existing = [float(s.t0) for s in plan.segments if s.easing in ("zoom_through", "cut")]
    holds = [(float(s.t0), float(s.t1)) for s in plan.segments if s.kind == "hold_read"]

    keep = float(hold_min) + _HOLD_PAD_S

    def fits(c: float) -> bool:
        if focus and not _keeps_points(plan, min(float(t1), c + bridge_s + 0.2), ratio, focus):
            # The tight shot would push a point this beat names off the frame.
            return False
        b = c + bridge_s
        for h0, h1 in holds:
            if h0 - 1e-6 <= c <= h1 + 1e-6:
                # The cut lands inside this hold: the piece before it must be readable, and
                # so must the piece after the bridge when the bridge ends inside the hold.
                if c - h0 < keep - 1e-6:
                    return False
                if b < h1 - 1e-6 and h1 - b < keep - 1e-6:
                    return False
            elif h0 - 1e-6 <= b <= h1 + 1e-6:
                # The bridge tail lands inside a hold that starts after the cut.
                if h1 - b < keep - 1e-6:
                    return False
        return True

    out: list[float] = []
    t = float(t0) + st["target"]
    while t + bridge_s + st["min"] <= float(t1) - 1e-6:
        c = round(t, 3)
        if not (all(abs(c - e) > 0.35 for e in existing + out) and fits(c)):
            # Slide the boundary to the nearest point that is clear of the plan's own shot
            # changes and keeps both static pieces readable; when nothing nearby works, the
            # beat keeps its shot.
            for alt in (0.2, -0.2, 0.45, -0.45, 0.7, -0.7, 1.0):
                cand = round(c + alt, 3)
                if (cand + bridge_s + st["min"] <= float(t1) - 1e-6
                        and all(abs(cand - e) > 0.35 for e in existing + out) and fits(cand)):
                    c = cand
                    break
        if all(abs(c - e) > 0.35 for e in existing + out) and fits(c):
            out.append(c)
        t += st["target"]
    # The last shot stays inside the reference's longest shot.
    while out and (float(t1) - out[-1] - bridge_s) > st["hard"] + 1e-6:
        cand = round(out[-1] + st["target"], 3)
        if cand + bridge_s + st["min"] > float(t1) - 1e-6 or not fits(cand):
            break
        out.append(cand)
    return out


def _cut_beat(plan: CP.EventCameraPlan, t0: float, t1: float, cuts: list[float],
              bridge_s: float, ratio: float) -> None:
    """Split ``[t0, t1]`` into shots at ``cuts``, each boundary a fast zoom-through.

    Shots alternate between the beat's own framing (1.0) and a tighter one (1/ratio); the
    last shot is always the beat's own framing, so a beat still ends on the settle its
    author wrote. Every shot's own animation is kept, only its span is scaled, so a route
    follow inside a shot still follows its route and a hold still holds.
    """
    n = len(cuts) + 1
    mults = [1.0 if (n - 1 - i) % 2 == 0 else 1.0 / float(ratio) for i in range(n)]
    bounds = [float(t0)] + list(cuts) + [float(t1)]
    marks = []
    for c in cuts:
        marks.extend([c, min(float(t1), c + bridge_s)])
    plan.segments = _split(plan.segments, marks)
    for i in range(n):
        start = bounds[i] + (bridge_s if i > 0 else 0.0)
        if bounds[i + 1] - start <= 1e-6:
            continue
        _rescale(plan.segments, start, bounds[i + 1], mults[i])
    for i, c in enumerate(cuts):
        a = _merc(plan, c)
        b = _merc(plan, min(float(t1), c + bridge_s))
        plan.segments = _excise(plan.segments, c, min(float(t1), c + bridge_s))
        if b[2] <= 0 or a[2] <= 0:
            continue
        plan.segments.append(CP.Segment(
            t0=float(c), t1=min(float(t1), c + bridge_s), kind="transition",
            state_a=a, state_b=b, reason="shot_cadence:zoom_through", easing="zoom_through"))
    plan.segments.sort(key=lambda s: (s.t0, s.t1, s.reason))
    plan.transition_counts = dict(getattr(plan, "transition_counts", {}) or {})
    plan.transition_counts["zoom_through"] = plan.transition_counts.get("zoom_through", 0) + len(cuts)


def _weld_short_holds(plan: CP.EventCameraPlan, hold_min: float) -> None:
    """Give a static piece the cut left too short its read time, from its own neighbour.

    The hold gate counts a static run below ``hold_min`` as a flash. A cut can land close to
    the head or tail of a hold and leave a 0.3-0.4 s sliver; the sliver takes the time from
    the transition beside it (which stays a move), so nothing on screen changes except that
    the camera arrives a moment earlier.
    """
    segs = sorted(plan.segments, key=lambda s: (s.t0, s.t1, s.reason))
    for i, seg in enumerate(segs):
        if seg.kind != "hold_read":
            continue
        dur = float(seg.t1) - float(seg.t0)
        want = float(hold_min) + _HOLD_PAD_S
        if dur >= want - 1e-6 or dur <= 1e-4:
            continue
        need = want - dur
        prev = segs[i - 1] if i > 0 else None
        nxt = segs[i + 1] if i + 1 < len(segs) else None
        if prev is not None and prev.t1 >= seg.t0 - 1e-6 and prev.kind != "hold_read":
            steal = min(need, max(0.0, (prev.t1 - prev.t0) - 0.2))
            if steal > 1e-4:
                prev.t1 = prev.t1 - steal
                seg.t0 = seg.t0 - steal
                need -= steal
        if need > 1e-4 and nxt is not None and nxt.t0 <= seg.t1 + 1e-6 and nxt.kind != "hold_read":
            steal = min(need, max(0.0, (nxt.t1 - nxt.t0) - 0.2))
            if steal > 1e-4:
                nxt.t0 = nxt.t0 + steal
                seg.t1 = seg.t1 + steal
                need -= steal
    plan.segments.sort(key=lambda s: (s.t0, s.t1, s.reason))


def _merge_slivers(plan: CP.EventCameraPlan, min_s: float = 0.2) -> None:
    """Fold a transition too short to be a move into the segment after it (or before)."""
    segs = sorted(plan.segments, key=lambda s: (s.t0, s.t1, s.reason))
    i = 0
    while i < len(segs):
        seg = segs[i]
        dur = float(seg.t1) - float(seg.t0)
        if seg.kind == "hold_read" or dur >= min_s - 1e-6:
            i += 1
            continue
        if i + 1 < len(segs) and segs[i + 1].t0 <= seg.t1 + 1e-6:
            segs[i + 1].t0 = seg.t0
            segs.pop(i)
            continue
        if i > 0 and segs[i - 1].t1 >= seg.t0 - 1e-6:
            segs[i - 1].t1 = seg.t1
            segs.pop(i)
            continue
        i += 1
    plan.segments = segs


def _splice_hold(plan: CP.EventCameraPlan, a: float, want: float) -> None:
    """Replace ``[a, a+want]`` with one static read hold, keeping the curve on both sides."""
    end = float(a) + float(want)
    segs = sorted(plan.segments, key=lambda s: (s.t0, s.t1, s.reason))
    state = _merc(plan, a)
    out: list[CP.Segment] = []
    for seg in segs:
        if seg.t1 <= a + 1e-9 or seg.t0 >= end - 1e-9:
            out.append(seg)
            continue
        dur = max(1e-9, float(seg.t1) - float(seg.t0))
        if seg.t0 < a - 1e-9:
            head = _clip(seg, seg.t0, a, 0.0, (a - seg.t0) / dur)
            if head is not None:
                out.append(head)
        if seg.t1 > end + 1e-9:
            tail = _clip(seg, end, seg.t1, (end - seg.t0) / dur, 1.0)
            if tail is not None:
                out.append(tail)
    out.append(CP.Segment(t0=float(a), t1=end, kind="hold_read", state_a=state, state_b=state,
                          reason="shot_cadence:read_hold"))
    plan.segments = sorted(out, key=lambda s: (s.t0, s.t1, s.reason))


def _widen_short_statics(plan: CP.EventCameraPlan, hold_min: float) -> None:
    """Grow a static run the gate would count as a flash into a legal read hold.

    A cut can leave a 0.3-0.4 s static piece behind: the flat tail of an ``exp_out`` glide
    that used to run into the next hold, or a hold sliced close to its own edge. The run
    becomes a ``hold_read`` of ``hold_min`` - nothing moves inside it, the camera has already
    arrived - and the segments it replaces keep their own curve on either side.
    """
    want = float(hold_min) + _HOLD_PAD_S
    for _ in range(3):
        ts, _samples, _z, _p, is_static = CP.sample_motion(plan)
        runs = [r for r in CP.static_intervals(is_static, ts)
                if 0.15 - 1e-9 <= r[2] < float(hold_min) - 1e-6]
        if not runs:
            return
        a = float(runs[0][0])
        _splice_hold(plan, a, want)
        _merge_slivers(plan)


def _zoom_p90(plan: CP.EventCameraPlan) -> float:
    _ts, _samples, zoom_rates, _pan, _static = CP.sample_motion(plan)
    return float(np.percentile(zoom_rates, 90)) if zoom_rates else 0.0


def cadence(plan: CP.EventCameraPlan, scene: dict | None = None,
            presets: dict[str, Any] | None = None,
            spec: dict | None = None) -> CP.EventCameraPlan:
    """Cut every beat into reference-length shots with a fast zoom-through at each boundary.

    The plan is judged by the camera gate's zoom p90 too, and each zoom-through spends a few
    samples above that cap, so the pass plans its cuts and then thins them (every other one,
    from the end) until the plan it produced sits inside the same bound the gate reads. It
    never touches the bound itself.
    """
    if not getattr(plan, "segments", None):
        return plan
    rule = CP.transition_rule()
    ratio = CP.zoom_through_min_span_ratio(rule)
    cap = CP.zoom_through_max_dur_s(rule)
    bridge_s = _fast_bridge_s(ratio, cap)
    st = shot_table()
    hold_min = _bounds(presets or {}).get("hold_min", 0.5)
    zoom_cap = ((presets or {}).get("camera_policy", {}).get("qc_bounds", {})
                .get("zoom_pct_s_p90_upper_bound"))
    named = named_points(spec)
    cands: list[tuple[float, float, float, float]] = []
    for _bid, t0, t1 in beat_windows(plan, scene):
        prev = float(t0)
        for c in cut_times(plan, t0, t1, st, bridge_s, hold_min, ratio, named.get(_bid)):
            cands.append((c - prev, float(t0), float(t1), float(c)))
            prev = c + bridge_s
    if not cands:
        return plan
    # The shot a boundary would split, longest first: a limited budget is spent where the
    # longest shots are, which is also where the reference's p90 bound is being broken.
    cands.sort(key=lambda r: (-r[0], r[3]))

    def build(n: int) -> CP.EventCameraPlan:
        trial = _copy_plan(plan)
        by_beat: dict[tuple[float, float], list[float]] = {}
        for _v, t0, t1, c in cands[:n]:
            by_beat.setdefault((t0, t1), []).append(c)
        for (t0, t1), cs in sorted(by_beat.items()):
            _cut_beat(trial, t0, t1, sorted(cs), bridge_s, ratio)
        _weld_short_holds(trial, hold_min)
        _widen_short_statics(trial, hold_min)
        return trial

    if zoom_cap is None:
        chosen = build(len(cands))
    else:
        cap_v = float(zoom_cap)
        lo, hi = 0, len(cands)
        chosen = None
        while lo < hi:
            mid = (lo + hi + 1) // 2
            trial = build(mid)
            if _zoom_p90(trial) <= cap_v + 1e-9:
                lo, chosen = mid, trial
            else:
                hi = mid - 1
    if chosen is None:
        return plan
    # The plan is edited in place: callers hold the object they planned with.
    plan.segments = chosen.segments
    plan.transition_counts = dict(getattr(chosen, "transition_counts", {}) or {})
    return plan


def failing_runs(plan: CP.EventCameraPlan, hold_max: float) -> list[tuple[float, float, float]]:
    """Static runs whose rounded duration is over ``hold_max``, on the gate's own grid."""
    ts, _, _, _, is_static = CP.sample_motion(plan)
    runs = []
    for t0, t1, dur in CP.static_intervals(is_static, ts):
        if round(dur, 2) > hold_max + 1e-6:
            runs.append((t0, t1, dur))
    return runs


def pace(plan: CP.EventCameraPlan, presets: dict[str, Any]) -> CP.EventCameraPlan:
    """Break every over-long static run. A plan the gate already accepts is not touched."""
    if not getattr(plan, "segments", None):
        return plan
    box = _bounds(presets)
    for _ in range(4):
        runs = failing_runs(plan, box["hold_max"])
        windows: list[tuple[float, float]] = []
        for t0, t1, _dur in runs:
            windows.extend(_layout(t0, t1, box["hold_max"], box["hold_min"]))
        if not windows:
            return plan
        # Cut later windows first. Each breath samples the curve as it stands, and a
        # later cut does not move the earlier part of a bridge (clips keep the parent ease).
        for b0, b1 in reversed(windows):
            _insert(plan, b0, b1, box["zoom_cap"])
    return plan
