#!/usr/bin/env python3
"""Shot pacing: keep measured camera holds inside the gate for any episode spec.

``camera_planner.validate_plan`` counts a static run — a stretch where zoom stays under
2.5 %/s and pan under 0.025 H/s, sampled at 0.1 s — and fails it when the run is longer
than ``hold_max_s`` (2.5 s) or, once it is long enough to count, shorter than
``hold_min_s`` (0.5 s). An ``exp_out`` glide spends its last stretch almost flat, and that
tail plus the read hold after it is one run. A beat that already "has a move" can still
park for several seconds. That is a property of the easing, not of one episode.

``pace`` inserts a closed framing breath inside every run the gate would fail for being
too long. The breath is a linear push-in and return on the shot that is already framed:
constant-ratio zoom, fast enough to be a real glide (above the static floor and above the
8 %/s glide threshold) and well under the zoom p90 cap. It leaves from the camera state
the plan already had and returns to the state the plan already had, and the curve on
either side is the original curve (a clip keeps its parent's ease parameter), so the rest
of the episode does not move. Thresholds are read from the same presets the gate reads.
Nothing here names an episode or loosens a limit.
"""
from __future__ import annotations

import math
from typing import Any

import camera_planner as CP

# A push the hold gate cannot call static and the glide gate still calls a move.
# The zoom p90 cap (about 73 %/s) is applied on top of this, never instead of it.
_BREATH_ZOOM_PCT_S = 16.0
# Planned static pieces stay this far inside the gate so the 0.1 s sample grid cannot
# round a repaired run back over the cap or under the minimum.
_INSIDE_MAX_S = 0.35
_INSIDE_MIN_S = 0.20
_BREATH_S = 0.80
_BREATH_FLOOR_S = 0.46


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
