#!/usr/bin/env python3
"""Event-Bound Camera Planner & QC Bounds Validator (no fixed timers/coords).

Camera targets and timing are computed dynamically from each scene's asset events:
  - territory_focus : compute target center + zoom span from polygon/bbox
  - route_follow    : smoothly follow advancing arrow/route tip from t0..t1
  - number_label    : hold camera ONLY when a key number/label appears so it can be read
  - union_focus     : frame multiple emphasized geometries/waypoints simultaneously

Presets from geoglobetales_presets.json supply ONLY:
  (a) Easing curve shape (exp_out deceleration, k=0.75)
  (b) QC bounds (each hold >= 0.5-1.0s, static ratio ~20% in [0.05, 0.39],
      zoom speed p90 <= 74.56 %/s, max labels <= 4, top 14% clear).
"""
from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from functools import lru_cache
from typing import Any

import numpy as np

import style_system as SS

PRESETS_DEFAULT = Path(__file__).resolve().parent / "geoglobetales_presets.json"


def lat_to_merc_y(lat: float) -> float:
    r = math.radians(max(-85.0511, min(85.0511, lat)))
    return (1.0 - math.log(math.tan(r) + 1.0 / math.cos(r)) / math.pi) / 2.0


def merc_y_to_lat(my: float) -> float:
    n = math.pi - 2.0 * math.pi * my
    return math.degrees(math.atan(math.sinh(n)))


def lon_to_merc_x(lon: float) -> float:
    return (lon + 180.0) / 360.0


def merc_x_to_lon(mx: float) -> float:
    return mx * 360.0 - 180.0


def exp_out(u: float, k: float = 0.75) -> float:
    u = max(0.0, min(1.0, float(u)))
    if k <= 1e-6:
        return u
    return (1.0 - math.exp(-k * u)) / (1.0 - math.exp(-k))


def bbox_to_cam_state(
    bbox: list[float],
    aspect_wh: float = 1080.0 / 1920.0,
    safe_y_band: tuple[float, float] = (0.14, 0.66),
    pad_frac: float = 0.35,
    min_span_mx: float = 0.015,
) -> tuple[float, float, float]:
    """Compute (frame_center_mx, frame_center_my, span_mx) placing bbox inside safe map band."""
    lon0, lat0, lon1, lat1 = bbox
    mx0, mx1 = lon_to_merc_x(min(lon0, lon1)), lon_to_merc_x(max(lon0, lon1))
    my0, my1 = lat_to_merc_y(max(lat0, lat1)), lat_to_merc_y(min(lat0, lat1))  # my0=north (smaller), my1=south
    bw = max(1e-5, mx1 - mx0)
    bh = max(1e-5, my1 - my0)

    safe_h_frac = max(0.25, safe_y_band[1] - safe_y_band[0])
    safe_center_y = 0.5 * (safe_y_band[0] + safe_y_band[1])  # ~0.40 on 9:16 portrait

    # Full frame height in Mercator units = span_mx / aspect_wh
    # Require bw*(1+pad) <= span_mx  AND  bh*(1+pad) <= (span_mx / aspect_wh) * safe_h_frac
    req_w = bw * (1.0 + pad_frac)
    req_h_as_w = (bh * (1.0 + pad_frac)) * aspect_wh / safe_h_frac
    span_mx = max(min_span_mx, req_w, req_h_as_w)
    span_my = span_mx / aspect_wh

    asset_cx = 0.5 * (mx0 + mx1)
    asset_cy = 0.5 * (my0 + my1)
    # Shift frame center south so asset_cy sits at safe_center_y (0.40 instead of 0.50)
    frame_cy = asset_cy + (0.5 - safe_center_y) * span_my
    return (asset_cx, frame_cy, span_mx)


def lerp_cam(a: tuple[float, float, float], b: tuple[float, float, float], w: float) -> tuple[float, float, float]:
    # Log-linear zoom interpolation keeps perceived zoom velocity smooth
    s_a = math.log(max(1e-6, a[2]))
    s_b = math.log(max(1e-6, b[2]))
    span = math.exp(s_a + (s_b - s_a) * w)
    cx = a[0] + (b[0] - a[0]) * w
    cy = a[1] + (b[1] - a[1]) * w
    return (cx, cy, span)


def sample_polyline(waypoints: list[list[float]], u: float) -> tuple[float, float]:
    """Return interpolated (lon, lat) at cumulative arc-length progress u in [0, 1]."""
    u = max(0.0, min(1.0, float(u)))
    pts = [np.array([lon_to_merc_x(p[0]), lat_to_merc_y(p[1])], dtype=np.float64) for p in waypoints]
    if len(pts) == 1:
        return (waypoints[0][0], waypoints[0][1])
    segs = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(len(pts) - 1)]
    tot = sum(segs) or 1e-9
    target = u * tot
    acc = 0.0
    for i, sl in enumerate(segs):
        if acc + sl >= target or i == len(segs) - 1:
            lu = (target - acc) / max(sl, 1e-9)
            p = pts[i] + (pts[i + 1] - pts[i]) * max(0.0, min(1.0, lu))
            return (merc_x_to_lon(float(p[0])), merc_y_to_lat(float(p[1])))
        acc += sl
    return (waypoints[-1][0], waypoints[-1][1])



# ---------------------------------------------------------------- transition kinds (§2)
# The reference changes scene with a fast zoom (zoom_through = 82-87 % of its detected
# transitions in the two episodes counted type by type) and almost never with a slow glide
# or a hard cut. A beat boundary that must change zoom by this much is therefore a
# zoom-through; a boundary whose new view shares no area with the old one is a cut.
#
# The three numbers used to live here as `ZOOM_THROUGH_MIN_SPAN_RATIO`, `ZOOM_THROUGH_MAX_DUR_S`
# and `CUT_CENTER_SHIFT_VIEWS` - a second copy of values that `learned_rhythm.json` already
# carries, so a re-measured table never reached the planner (request §7.5 / §10.1). They now
# come from `style_system.load()` only. If the table is missing, planning fails loudly instead
# of falling back to an invented threshold.


@lru_cache(maxsize=1)
def transition_rule() -> dict:
    """The learned transition rule (``learned_rhythm.transition_rule``) via style_system."""
    rule = (SS.load().get("rhythm") or {}).get("transition_rule") or {}
    if not (rule.get("zoom_through") and rule.get("cut")):
        raise KeyError("learned_rhythm.transition_rule is missing; run "
                       "build_learned_bot_requests.py (no threshold is guessed here)")
    return rule


def zoom_through_min_span_ratio(rule: dict | None = None) -> float:
    return float((rule or transition_rule())["zoom_through"]["min_span_ratio"])


def zoom_through_max_dur_s(rule: dict | None = None) -> float:
    return float((rule or transition_rule())["zoom_through"]["max_dur_s"])


def cut_center_shift_views(rule: dict | None = None) -> float:
    return float((rule or transition_rule())["cut"]["center_shift_views_min"])


def _view_h(state: tuple[float, float, float]) -> float:
    return max(1e-9, float(state[2]) / (1080.0 / 1920.0))


def _box_to_center_views(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.hypot(float(b[0]) - float(a[0]), float(b[1]) - float(a[1])) / _view_h(b)


def transition_kind(a: tuple[float, float, float], b: tuple[float, float, float], window_s: float,
                    rule: dict | None = None) -> str:
    """'zoom_through' | 'cut' | 'glide' for a beat-boundary camera change."""
    rule = rule or transition_rule()
    sa, sb = max(1e-9, float(a[2])), max(1e-9, float(b[2]))
    ratio = max(sa / sb, sb / sa)
    if _box_to_center_views(a, b) >= cut_center_shift_views(rule):
        return "cut"
    if ratio >= zoom_through_min_span_ratio(rule) and window_s >= zoom_through_max_dur_s(rule):
        return "zoom_through"
    return "glide"


def transition_segments(t0: float, t1: float, a, b, reason: str,
                        counts: dict | None = None) -> list["Segment"]:
    """One beat-boundary bridge, with the learned transition kind on ``Segment.easing``.

    The kind changes the easing only, never the time budget: the reference's zoom-through is
    a fast zoom that still fills its bridge, and compressing it into a hold would just move
    time from "slow glide" to "static shot" (red_sea static_ratio 0.29 -> 0.44, over the
    camera gate). A cut is a hard jump at the end of the window for a boundary whose new view
    shares no area with the old one.
    """
    kind = transition_kind(a, b, t1 - t0)
    if counts is not None:
        counts[kind] = counts.get(kind, 0) + 1
    if kind == "cut" and t1 - t0 > 1e-3:
        hold = max(0.0, (t1 - t0) - 1.0 / 30.0)
        segs = [Segment(t0=t0, t1=t0 + hold, kind="hold_read", state_a=a, state_b=a,
                        reason=reason + ":cut_hold", easing="cut")] if hold > 1e-3 else []
        segs.append(Segment(t0=t0 + hold, t1=t1, kind="transition", state_a=b, state_b=b,
                            reason=reason + ":cut", easing="cut"))
        return segs
    return [Segment(t0=t0, t1=t1, kind="transition", state_a=a, state_b=b,
                    reason=reason + ":" + kind, easing=kind)]


@dataclass
class Segment:
    t0: float
    t1: float
    kind: str  # "transition", "route_follow", "hold_read"
    state_a: tuple[float, float, float]
    state_b: tuple[float, float, float]
    waypoints: list[list[float]] | None = None
    span_mx_start: float | None = None
    span_mx_end: float | None = None
    reason: str = ""
    # Learned transition kind for this bridge ("zoom_through" | "glide" | "cut"); the segment
    # stays kind="transition" so the camera gate keeps measuring it as a move.
    easing: str = ""
    # Parameter window of this clip inside its parent bridge. Defaults reproduce the
    # unsplit curve: local time 0..1 maps to the full ease / route progress.
    ease_u0: float = 0.0
    ease_u1: float = 1.0
    path_u0: float = 0.0
    path_u1: float = 1.0


class EventCameraPlan:
    def __init__(self, segments: list[Segment], duration_s: float, easing_k: float = 0.75, safe_y_band=(0.14, 0.66), aspect_wh=1080.0 / 1920.0):
        self.segments = segments
        self.duration_s = duration_s
        self.easing_k = easing_k
        self.safe_y_band = safe_y_band
        self.aspect_wh = aspect_wh
        # Learned transition kinds used by this plan (request §2): reported by the QC sidecar.
        self.transition_counts: dict[str, int] = {}

    def in_cut(self, t: float) -> bool:
        """True inside a hard-cut window of this plan.

        A cut is the only moment the viewer sees the map jump, so it is the only moment a
        hull's path index may be re-seated (G-SHIP-MONO). The window is the camera's own
        cut segment (``transition_segments`` marks both its hold and its jump ``easing='cut'``),
        not a per-episode timer.
        """
        for s in self.segments:
            if s.easing == "cut" and float(s.t0) - 1e-9 <= float(t) <= float(s.t1) + 1e-9:
                return True
        return False

    def evaluate(self, t: float) -> tuple[float, float, float, str]:
        """Return (center_lon, center_lat, span_lon_deg, active_kind) at time t."""
        t = max(0.0, min(self.duration_s, float(t)))
        seg = self.segments[-1]
        for s in self.segments:
            if s.t0 <= t <= s.t1 + 1e-9:
                seg = s
                break
        dt = max(1e-6, seg.t1 - seg.t0)
        local = max(0.0, min(1.0, (t - seg.t0) / dt))
        # A clip stores the parent parameter range so splitting a bridge does not re-ease it.
        u = float(seg.ease_u0) + (float(seg.ease_u1) - float(seg.ease_u0)) * local
        u_path = float(seg.path_u0) + (float(seg.path_u1) - float(seg.path_u0)) * local

        if seg.kind == "hold_read":
            mx, my, span_mx = seg.state_a
            return (merc_x_to_lon(mx), merc_y_to_lat(my), span_mx * 360.0, seg.kind)

        if seg.kind == "route_follow" and seg.waypoints:
            # Smoothly track advancing route tip using gentle front-loaded easing at ends
            u_path = max(0.0, min(1.0, u_path))
            tip_u = 0.85 * u_path + 0.15 * exp_out(u_path, k=2.2)
            lon_tip, lat_tip = sample_polyline(seg.waypoints, tip_u)
            mx_tip, my_tip = lon_to_merc_x(lon_tip), lat_to_merc_y(lat_tip)
            sa = math.log(max(1e-6, seg.span_mx_start or seg.state_a[2]))
            sb = math.log(max(1e-6, seg.span_mx_end or seg.state_b[2]))
            span_mx = math.exp(sa + (sb - sa) * exp_out(u_path, k=self.easing_k))
            span_my = span_mx / self.aspect_wh
            safe_center_y = 0.5 * (self.safe_y_band[0] + self.safe_y_band[1])
            frame_cy = my_tip + (0.5 - safe_center_y) * span_my
            return (merc_x_to_lon(mx_tip), merc_y_to_lat(frame_cy), span_mx * 360.0, seg.kind)

        if seg.easing == "zoom_through":
            # Constant-speed bridge: the reference's zoom-through is a fast even zoom, and a
            # linear bridge has no near-static head or tail for the hold gate to flag (an
            # ease-in head or S-curve tail reads as a 0.2-0.4 s hold).
            w = max(0.0, min(1.0, u))
        else:
            w = exp_out(max(0.0, min(1.0, u)), k=self.easing_k)
        mx, my, span_mx = lerp_cam(seg.state_a, seg.state_b, w)
        return (merc_x_to_lon(mx), merc_y_to_lat(my), span_mx * 360.0, seg.kind)


def _with_mover(bbox: list[float], mover: list[float] | None) -> list[float]:
    """Union a framing box with the live mover's own position (request §7.2-1(i)).

    The mover is the hull a beat draws on a route (``mover_plan``). Framing it is what keeps the
    actor the sentence is about inside the shot; the hull's lane then brakes at the frame edge
    instead of being dragged back or lost off-screen. Only the mover's own position is added, so
    a route that wanders far from the subject cannot widen the shot.
    """
    if mover is None:
        return list(bbox)
    x, y = float(mover[0]), float(mover[1])
    return [min(float(bbox[0]), x), min(float(bbox[1]), y),
            max(float(bbox[2]), x), max(float(bbox[3]), y)]


def build_event_camera_plan(scene_spec: dict[str, Any], presets: dict[str, Any],
                            movers: dict[str, list[float]] | None = None) -> EventCameraPlan:
    cam_pol = presets.get("camera_policy", {})
    easing_k = float((cam_pol.get("easing_curve_shape") or {}).get("k", 0.75))
    bounds = cam_pol.get("qc_bounds", {})
    hold_min = float(bounds.get("hold_min_s", 0.5))
    hold_max = float(bounds.get("hold_max_s", 2.5))
    movers = movers or {}

    beats = scene_spec["beats"]
    total_dur = max(float(b["t_end"]) for b in beats)
    segments: list[Segment] = []
    counts: dict[str, int] = {}

    # Initial state: slightly zoomed-out context around first beat's primary asset
    first_beat = beats[0]
    first_bbox = first_beat.get("focus_bbox") or first_beat.get("asset_bbox")
    cur_state = bbox_to_cam_state(first_bbox, pad_frac=float(first_beat.get("start_pad_frac", 1.15)))

    for b in beats:
        t0 = float(b["t_start"])
        t1 = float(b["t_end"])
        mover = movers.get(str(b.get("beat_id")))
        events = b.get("events", [])
        # Sort events chronologically
        events = sorted(events, key=lambda e: float(e["t"] if "t" in e else (e["t0"] if "t0" in e else e.get("t_appear", t0))))

        # Compute beat's primary asset target
        cursor_t = t0
        for ev in events:
            et = ev.get("type")
            if et in ("territory_focus", "union_focus", "chokepoint_focus"):
                t_ev = max(cursor_t, float(ev.get("t", cursor_t)))
                t_arr = min(t1, float(ev.get("t_arrive", t_ev + 0.9)))
                target_state = bbox_to_cam_state(
                    _with_mover(ev["bbox"], mover),
                    pad_frac=float(ev.get("pad_frac", 0.35)),
                    min_span_mx=float(ev.get("min_span_deg", 5.0)) / 360.0,
                )
                if t_arr > cursor_t + 1e-3:
                    segments.extend(transition_segments(
                        cursor_t, t_arr, cur_state, target_state, f"{b['beat_id']}:{et}",
                        counts=counts))
                    cur_state = target_state
                    cursor_t = t_arr

            elif et == "route_follow":
                wps = ev["waypoints"]
                t_draw0 = max(cursor_t, float(ev.get("t0", cursor_t)))
                t_draw1 = min(t1, float(ev.get("t1", t1 - 0.8)))
                # First smoothly glide to route start if needed
                start_bbox = [wps[0][0] - 1.5, wps[0][1] - 1.5, wps[0][0] + 1.5, wps[0][1] + 1.5]
                start_state = bbox_to_cam_state(start_bbox, pad_frac=0.6, min_span_mx=float(ev.get("span_deg_start", 12.0)) / 360.0)
                if t_draw0 > cursor_t + 0.05:
                    segments.extend(transition_segments(
                        cursor_t, t_draw0, cur_state, start_state,
                        f"{b['beat_id']}:to_route_start", counts=counts))
                    cur_state = start_state
                span_start_mx = float(ev.get("span_deg_start", cur_state[2] * 360.0)) / 360.0
                span_end_mx = float(ev.get("span_deg_end", span_start_mx * 360.0)) / 360.0
                end_lon, end_lat = wps[-1][0], wps[-1][1]
                end_my = lat_to_merc_y(end_lat) + (0.5 - 0.40) * (span_end_mx / (1080.0 / 1920.0))
                end_state = (lon_to_merc_x(end_lon), end_my, span_end_mx)
                segments.append(Segment(
                    t0=t_draw0, t1=t_draw1, kind="route_follow",
                    state_a=cur_state, state_b=end_state,
                    waypoints=wps, span_mx_start=span_start_mx, span_mx_end=span_end_mx,
                    reason=f"{b['beat_id']}:route_follow",
                ))
                cur_state = end_state
                cursor_t = t_draw1

            elif et == "number_label":
                t_app = max(cursor_t, float(ev.get("t_appear", cursor_t)))
                hold_s = max(hold_min, min(hold_max, float(ev.get("hold_for_read_s", 0.8))))
                t_hold_end = min(t1, t_app + hold_s)
                if ev.get("bbox"):
                    target_state = bbox_to_cam_state(
                        _with_mover(ev["bbox"], mover),
                        pad_frac=float(ev.get("pad_frac", 0.35)),
                        min_span_mx=float(ev.get("min_span_deg", 6.0)) / 360.0,
                    )
                else:
                    target_state = cur_state
                if t_app > cursor_t + 0.05:
                    segments.extend(transition_segments(
                        cursor_t, t_app, cur_state, target_state,
                        f"{b['beat_id']}:to_number_{ev.get('text','')}", counts=counts))
                    cur_state = target_state
                if t_hold_end > t_app + 0.05:
                    segments.append(Segment(
                        t0=t_app, t1=t_hold_end, kind="hold_read",
                        state_a=cur_state, state_b=cur_state,
                        reason=f"{b['beat_id']}:hold_read:{ev.get('text','')}",
                    ))
                    cursor_t = t_hold_end

        # If trailing time remains after beat events, gently drift then rest.
        # The exp_out transition is almost flat in its last ~0.3 s, and that flat tail used to
        # land on the beat boundary and be measured as a 0.3 s hold below hold_min_s. Giving the
        # settle its own short hold_read keeps the rest readable (>= hold_min_s) and the tail out
        # of the sub-hold warning.
        if cursor_t < t1 - 0.02:
            drift_bbox = b.get("settle_bbox")
            if drift_bbox:
                s_state = bbox_to_cam_state(drift_bbox, pad_frac=float(b.get("settle_pad_frac", 0.45)))
                tail = min(float(hold_min), max(0.0, (t1 - cursor_t) * 0.5))
                t_arrive = max(cursor_t + 0.02, t1 - tail)
                segments.extend(transition_segments(
                    cursor_t, t_arrive, cur_state, s_state, f"{b['beat_id']}:settle",
                    counts=counts))
                if t1 - t_arrive > 1e-3:
                    segments.append(Segment(
                        t0=t_arrive, t1=t1, kind="hold_read",
                        state_a=s_state, state_b=s_state,
                        reason=f"{b['beat_id']}:settle_hold",
                    ))
                cur_state = s_state
            else:
                segments.append(Segment(
                    t0=cursor_t, t1=t1, kind="hold_read",
                    state_a=cur_state, state_b=cur_state,
                    reason=f"{b['beat_id']}:tail_hold",
                ))

    plan = EventCameraPlan(segments=segments, duration_s=total_dur, easing_k=easing_k)
    plan.transition_counts = dict(counts)
    return plan


GLIDE_ZOOM_PCT_S = 8.0   # same thresholds as extract_ggt_presets glide runs
GLIDE_PAN_H_S = 0.05
CUT_ZOOM_PCT_S = 400.0   # a single-sample jump this large is a cut, which ends a glide
# A sample is a static hold when it is under BOTH of these. validate_plan and the shot
# planner share them so a repaired plan is judged by the same definition the gate uses.
STATIC_ZOOM_PCT_S = 2.5
STATIC_PAN_H_S = 0.025
SAMPLE_DT = 0.1
HOLD_MIN_COUNT_S = 0.15


def glide_runs(zoom_rates: list[float], pan_rates: list[float], dt: float) -> list[float]:
    """Durations of continuous camera moves (zoom >= 8 %/s or pan >= 0.05 H/s), split at cuts."""
    runs, cur = [], 0.0
    for z, pn in zip(zoom_rates, pan_rates):
        if z >= CUT_ZOOM_PCT_S:
            if cur > 0:
                runs.append(round(cur, 2))
            cur = 0.0
            continue
        if z >= GLIDE_ZOOM_PCT_S or pn >= GLIDE_PAN_H_S:
            cur += dt
        elif cur > 0:
            runs.append(round(cur, 2))
            cur = 0.0
    if cur > 0:
        runs.append(round(cur, 2))
    return runs


def check_glide_bound(glides: list[float], bounds: dict[str, Any]) -> tuple[str, str]:
    """FAIL above max_single_glide_s (p90 of per-video longest glide), WARN above the median."""
    longest = max(glides, default=0.0)
    hard = bounds.get("max_single_glide_s")
    soft = bounds.get("single_glide_s_warn")
    if hard is not None and longest > float(hard) + 1e-6:
        return "FAIL", f"longest_glide={longest:.2f}s > max_single_glide_s {hard}"
    if soft is not None and longest > float(soft) + 1e-6:
        return "WARN", f"longest_glide={longest:.2f}s > measured median longest {soft}s"
    return "PASS", f"longest_glide={longest:.2f}s"


def sample_motion(plan: EventCameraPlan, dt: float = SAMPLE_DT):
    """Zoom %/s, pan H/s and the static flag between samples, on the gate's own grid.

    ``is_static[j]`` is the step from ``ts[j]`` to ``ts[j + 1]``. A step is static only when
    it is under both ``STATIC_ZOOM_PCT_S`` and ``STATIC_PAN_H_S`` — the same test
    ``validate_plan`` has always used.
    """
    ts = np.arange(0.0, plan.duration_s + 1e-9, dt)
    samples = [plan.evaluate(float(t)) for t in ts]
    zoom_rates: list[float] = []
    pan_rates: list[float] = []
    is_static: list[bool] = []
    for i in range(1, len(samples)):
        lon0, lat0, sp0, _ = samples[i - 1]
        lon1, lat1, sp1, _ = samples[i]
        scale_ratio = sp0 / max(1e-6, sp1)
        z_pct_s = abs(scale_ratio - 1.0) / dt * 100.0
        dx_deg = lon1 - lon0
        dy_deg = (lat_to_merc_y(lat1) - lat_to_merc_y(lat0)) * 360.0
        span_h_deg = max(1e-6, sp0 / (1080.0 / 1920.0))
        pan_h_s = math.hypot(dx_deg, dy_deg) / span_h_deg / dt
        zoom_rates.append(z_pct_s)
        pan_rates.append(pan_h_s)
        is_static.append(z_pct_s < STATIC_ZOOM_PCT_S and pan_h_s < STATIC_PAN_H_S)
    return ts, samples, zoom_rates, pan_rates, is_static


def static_intervals(is_static: list[bool], ts, dt: float = SAMPLE_DT,
                     min_dur: float = HOLD_MIN_COUNT_S) -> list[tuple[float, float, float]]:
    """``(t0, t1, dur)`` of static runs the hold gate would count (``dur >= min_dur``)."""
    runs: list[tuple[float, float, float]] = []
    j0 = None
    for j, st in enumerate(is_static):
        if st and j0 is None:
            j0 = j
        elif not st and j0 is not None:
            dur = (j - j0) * dt
            if dur >= min_dur - 1e-9:
                runs.append((float(ts[j0]), float(ts[j]), dur))
            j0 = None
    if j0 is not None:
        dur = (len(is_static) - j0) * dt
        if dur >= min_dur - 1e-9:
            runs.append((float(ts[j0]), float(ts[j0]) + dur, dur))
    return runs


def validate_plan(plan: EventCameraPlan, scene_spec: dict[str, Any], presets: dict[str, Any]) -> dict[str, Any]:
    bounds = presets["camera_policy"]["qc_bounds"]
    dt = SAMPLE_DT
    ts, _samples, zoom_rates, pan_rates, is_static = sample_motion(plan, dt)

    # Hold segment durations
    holds = []
    cur = 0.0
    for st in is_static:
        if st:
            cur += dt
        else:
            if cur >= 0.15:
                holds.append(round(cur, 2))
            cur = 0.0
    if cur >= 0.15:
        holds.append(round(cur, 2))

    static_ratio = float(np.mean(is_static)) if is_static else 0.0
    zoom_p90 = float(np.percentile(zoom_rates, 90)) if zoom_rates else 0.0
    pan_p90 = float(np.percentile(pan_rates, 90)) if pan_rates else 0.0

    # Label & top-14% check
    max_labels = max((len(b.get("labels", [])) for b in scene_spec["beats"]), default=0)
    top_violations = [
        f"{b['beat_id']}:{lb.get('text')}"
        for b in scene_spec["beats"]
        for lb in b.get("labels", [])
        if float(lb.get("y_frac", 0.4)) < 0.14
    ]

    violations = []
    sr_lo, sr_hi = bounds["static_ratio_bounds"]
    if not (sr_lo <= static_ratio <= sr_hi):
        violations.append(f"static_ratio={static_ratio:.3f} outside [{sr_lo}, {sr_hi}]")
    h_min = float(bounds["hold_min_s"])
    h_max = float(bounds["hold_max_s"])
    short_holds = [h for h in holds if h < h_min - 1e-6]
    long_holds = [h for h in holds if h > h_max + 1e-6]
    if short_holds:
        violations.append(f"holds below {h_min}s: {short_holds}")
    if long_holds:
        violations.append(f"holds above {h_max}s: {long_holds}")
    if zoom_p90 > float(bounds["zoom_pct_s_p90_upper_bound"]):
        violations.append(f"zoom_pct_s_p90={zoom_p90:.2f} > {bounds['zoom_pct_s_p90_upper_bound']}")
    if pan_p90 > float(bounds["pan_h_s_p90_upper_bound"]):
        violations.append(f"pan_h_s_p90={pan_p90:.3f} > {bounds['pan_h_s_p90_upper_bound']}")
    if max_labels > int(bounds["max_labels_on_screen"]):
        violations.append(f"max_labels={max_labels} > {bounds['max_labels_on_screen']}")
    if top_violations:
        violations.append(f"top_14pct_violations={top_violations}")
    glides = glide_runs(zoom_rates, pan_rates, dt)
    glide_status, glide_detail = check_glide_bound(glides, bounds)
    warnings = []
    if glide_status == "FAIL":
        violations.append(glide_detail)
    elif glide_status == "WARN":
        warnings.append(glide_detail)

    return {
        "passed": len(violations) == 0,
        "violations": violations,
        "warnings": warnings,
        "metrics": {
            "duration_s": plan.duration_s,
            "longest_glide_s": max(glides, default=0.0),
            "glides_s": glides,
            "static_ratio": round(static_ratio, 4),
            "moving_frac": round(1.0 - static_ratio, 4),
            "holds_s": holds,
            "zoom_pct_s_median": round(float(np.median(zoom_rates)), 2) if zoom_rates else 0.0,
            "zoom_pct_s_p90": round(zoom_p90, 2),
            "pan_h_s_median": round(float(np.median(pan_rates)), 4) if pan_rates else 0.0,
            "pan_h_s_p90": round(pan_p90, 4),
            "max_labels_on_screen": max_labels,
            "top_14pct_clear": len(top_violations) == 0,
        },
        "segments": [
            {
                "t0": round(s.t0, 2),
                "t1": round(s.t1, 2),
                "kind": s.kind,
                "reason": s.reason,
            }
            for s in plan.segments
        ],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene-spec", type=Path, required=True)
    ap.add_argument("--presets", type=Path, default=PRESETS_DEFAULT)
    ap.add_argument("--out-json", type=Path, default=None)
    args = ap.parse_args()

    presets = json.loads(args.presets.read_text(encoding="utf-8"))
    spec = json.loads(args.scene_spec.read_text(encoding="utf-8"))
    plan = build_event_camera_plan(spec, presets)
    report = validate_plan(plan, spec, presets)
    txt = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(txt, encoding="utf-8")
    print(txt)
    if not report["passed"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
