"""Render modules that read only style_system tokens + the current-frame transform."""
from __future__ import annotations

import math
from pathlib import Path
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import label_layout as LL
import style_system as SS

W, H = 1080, 1920

# Boundary ink below this cover is a pixel of anti-aliasing around a candidate box, not a
# line the type sits on; only a real coastline / border crossing is worth moving for.
EDGE_EPS = 0.03


# ---------------------------------------------------------------------------
# Motion profile (ident hold + speed cap)
# ---------------------------------------------------------------------------

def path_u(t: float, t0: float, t1: float, tokens: dict) -> float:
    """Ease a path parameter: ident crawl, then the rest of the path."""
    mot = tokens["motion"]
    hold = float(mot["ident_hold_s"])
    crawl = float(mot["ident_crawl_frac"])
    k = float(mot["easing_k"])
    if t <= t0:
        return 0.0
    if t1 <= t0:
        return 1.0
    if t < t0 + hold:
        return crawl * SS.exp_out((t - t0) / max(1e-3, hold), k)
    rest = (t - (t0 + hold)) / max(1e-3, t1 - (t0 + hold))
    return min(1.0, crawl + (1.0 - crawl) * min(1.0, rest))


def on_screen(x: float, y: float, margin: float = 48.0,
              w: int = W, h: int = H) -> bool:
    """Typography-safe map area (exclude tight caption/top bands)."""
    return (-margin) < x < (w + margin) and 64 < y < (h * 0.74 + margin)


def in_frame(x: float, y: float, margin: float = 8.0,
             w: int = W, h: int = H) -> bool:
    """Asset is visible on the 1080x1920 short, including the caption band."""
    return (-margin) < x < (w + margin) and (-margin) < y < (h + margin)


def advance_along(path: list[tuple[float, float]], start: tuple[float, float] | None,
                  max_dist: float) -> tuple[float, float]:
    """Walk a polyline toward its end by at most max_dist pixels."""
    if not path:
        return start or (0.0, 0.0)
    if start is None:
        return path[0]
    # find nearest segment, then advance
    best_i, best_d, best_p = 0, 1e18, path[0]
    for i in range(len(path) - 1):
        ax, ay = path[i]
        bx, by = path[i + 1]
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        if L2 < 1e-6:
            continue
        u = max(0.0, min(1.0, ((start[0] - ax) * vx + (start[1] - ay) * vy) / L2))
        px, py = ax + u * vx, ay + u * vy
        d = math.hypot(start[0] - px, start[1] - py)
        if d < best_d:
            best_i, best_d, best_p = i, d, (px, py)
    # Never teleport onto the path — consume budget while closing the gap.
    budget = max_dist
    if start is not None and best_d > 1e-3:
        if best_d <= budget:
            x, y = best_p
            budget -= best_d
        else:
            s = budget / best_d
            return (start[0] + (best_p[0] - start[0]) * s,
                    start[1] + (best_p[1] - start[1]) * s)
    else:
        x, y = best_p
    i = best_i
    while budget > 0 and i < len(path) - 1:
        nx, ny = path[i + 1]
        seg = math.hypot(nx - x, ny - y)
        if seg <= budget:
            x, y = nx, ny
            budget -= seg
            i += 1
        else:
            s = budget / seg
            x, y = x + (nx - x) * s, y + (ny - y) * s
            budget = 0
    return (x, y)


class IdentMotion:
    """Off-screen: approach at cruise cap. First on-screen: ident hold, then cruise.

    The cap is approached with a first-order ramp instead of being switched: at the end of
    the ident window the old code jumped 28 -> 220 px/s in one frame (a visible launch the
    viewer read as "too fast"), and it stopped dead at the lane end. Both are now eased over
    the measured settle window (``motion.speed_tau_s``, the ident-hold p10 of the reference).
    """

    def __init__(self, tokens: dict):
        mot = tokens["motion"]
        self.hold = float(mot["ident_hold_s"])
        self.ident_cap = float(mot["ident_speed_max_px_s"])
        self.cruise_cap = float(mot["asset_speed_px_s_p90"])
        self.tau = float(mot.get("speed_tau_s") or 0.4)
        self.cap_smooth: dict[str, float] = {}
        self.state: dict[str, dict] = {}

    def ease_cap(self, sid: str, cap: float, dt: float) -> float:
        """First-order approach to the phase cap (no speed step at ident -> cruise)."""
        prev = float(self.cap_smooth.get(sid, min(cap, self.ident_cap)))
        if self.tau <= 1e-6 or dt <= 0.0:
            out = float(cap)
        else:
            k = 1.0 - math.exp(-float(dt) / self.tau)
            out = prev + (float(cap) - prev) * k
        self.cap_smooth[sid] = out
        return out

    def cap_for(self, sid: str, t: float, visible: bool) -> tuple[float, str]:
        st = self.state.setdefault(sid, {"phase": "approach", "t_on": None})
        if st["phase"] == "approach" and visible:
            st["phase"] = "ident"
            st["t_on"] = t
        if st["phase"] == "ident":
            if t - float(st["t_on"] or t) >= self.hold:
                st["phase"] = "cruise"
            else:
                return self.ident_cap, "ident"
        if st["phase"] == "cruise":
            return self.cruise_cap, "cruise"
        return self.cruise_cap, "approach"


def cap_step(prev_xy: tuple[float, float] | None, xy: tuple[float, float],
             dt: float, cap_px_s: float) -> tuple[float, float]:
    if prev_xy is None or dt <= 0:
        return xy
    dx, dy = xy[0] - prev_xy[0], xy[1] - prev_xy[1]
    dist = math.hypot(dx, dy)
    maxd = cap_px_s * dt
    if dist <= maxd or dist < 1e-6:
        return xy
    s = maxd / dist
    return (prev_xy[0] + dx * s, prev_xy[1] + dy * s)


def interp_idx(pts: list[tuple[float, float]], s: float) -> tuple[float, float]:
    """Point at a fractional index along a polyline."""
    if not pts:
        return (0.0, 0.0)
    if len(pts) == 1 or s <= 0:
        return (float(pts[0][0]), float(pts[0][1]))
    if s >= len(pts) - 1:
        return (float(pts[-1][0]), float(pts[-1][1]))
    i = int(math.floor(s))
    u = s - i
    ax, ay = pts[i]
    bx, by = pts[i + 1]
    return (ax + (bx - ax) * u, ay + (by - ay) * u)


def step_path_idx(geo_pts: list[tuple[float, float]], s: float, scr_fn,
                  cap_px: float, s_max: float, probe: float = 0.08
                  ) -> tuple[float, tuple[float, float]]:
    """Advance a *geographic* path index so current-frame screen arc <= cap_px.

    The ship's identity is the path parameter, not last frame's screen xy, so a
    camera pan/zoom cannot snap the hull onto the route tip.
    """
    if not geo_pts:
        return 0.0, (0.0, 0.0)
    s_max = max(0.0, min(float(s_max), float(len(geo_pts) - 1)))
    s = max(0.0, min(float(s), s_max))
    xy = scr_fn(interp_idx(geo_pts, s))
    budget = max(0.0, float(cap_px))
    while budget > 1e-4 and s < s_max - 1e-9:
        ds = min(probe, s_max - s)
        xy2 = scr_fn(interp_idx(geo_pts, s + ds))
        dist = math.hypot(xy2[0] - xy[0], xy2[1] - xy[1])
        if dist <= 1e-6:
            s += ds
            xy = xy2
            continue
        if dist <= budget:
            s += ds
            budget -= dist
            xy = xy2
        else:
            s += ds * (budget / dist)
            xy = scr_fn(interp_idx(geo_pts, s))
            budget = 0.0
    return s, (float(xy[0]), float(xy[1]))


def route_draw_u(t: float, t0: float, t1: float) -> float:
    """Fraction of a route polyline to ink. Ident lives on GeoPathTraveler."""
    return max(0.02, min(1.0, (t - t0) / max(0.1, t1 - t0)))


def ident_hold_visible(age: float, tokens: dict, in_live_slot: bool = False,
                       appear_delay_s: float = 0.12) -> bool:
    """Keep a short-lived unit on screen for the ident window.

    Live-slot lists (e.g. last-N strikes) may drop an asset before the
    ident hold finishes; this extends visibility through hold + appear_delay.
    """
    hold = float(tokens["motion"]["ident_hold_s"])
    return bool(in_live_slot) or (0 <= age <= hold + appear_delay_s)


def parked_motion_trace(t: float, sid: str, x: float, y: float,
                        intrinsic: float = 0.0, phase: str = "ident") -> dict:
    return {
        "t": round(float(t), 4), "id": sid, "x": x, "y": y,
        "speed_px_s": round(float(intrinsic), 2),
        "intrinsic_px_s": round(float(intrinsic), 2),
        "phase": phase, "visible": in_frame(x, y),
    }


@dataclass
class TravelFrame:
    xy: tuple[float, float]
    angle: float
    cap: float
    phase: str
    visible: bool
    s: float
    t_on: float | None

    def motion_trace(self, t: float, sid: str, px_per_idx: float | None = None) -> dict:
        # ``s`` is the geographic path index (G-SHIP-MONO): a hull's progress may not run
        # backwards or jump outside a camera cut window, and a trace with the index makes
        # that a measurement instead of a claim. ``px_per_idx`` converts an index step to the
        # screen distance it would mean in a still camera, so a jump can be told apart from
        # the camera's own pan.
        out = {
            "t": round(float(t), 4), "id": sid,
            "x": self.xy[0], "y": self.xy[1],
            "speed_px_s": round(self.cap, 2),
            "intrinsic_px_s": round(self.cap, 2),
            "phase": self.phase, "visible": bool(self.visible),
            "s": round(float(self.s), 4),
        }
        if px_per_idx is not None:
            out["px_per_idx"] = round(float(px_per_idx), 4)
        return out


class GeoPathTraveler:
    """Travel an asset along a *geographic* polyline with ident hold.

    Path identity is the geo index, re-projected with the current camera
    each frame, so a pan/zoom cannot snap the hull onto the route tip.
    Ident starts on the first on-screen frame of the hull itself.
    """

    def __init__(self, tokens: dict, fps: float = 30.0):
        self.ident = IdentMotion(tokens)
        self.fps = float(fps)
        self.s: dict[str, float] = {}
        self.xy: dict[str, tuple[float, float]] = {}
        self.ang: dict[str, float] = {}
        # Last time this hull was stepped. The path budget is speed x *elapsed* time, so a
        # QC replay at 0.2 s and the 30 fps encode put the hull in the same place; a fixed
        # 1/fps budget made the trace describe a ship 30x slower than the video
        # (request §8.2: trace ink and painted glyphs disagreed by 26-35 px).
        self._t_last: dict[str, float] = {}

    def step(self, sid: str, geo_pts: list[tuple[float, float]], scr_fn,
             t: float, s_max: float, vis_margin: float = 8.0,
             tan_px: float = 0.0) -> TravelFrame:
        s = self.s.get(sid, 0.0)
        t_prev = self._t_last.get(sid)
        dt = (float(t) - float(t_prev)) if t_prev is not None else (1.0 / self.fps)
        if not (0.0 < dt <= 1.0):
            # a chunked render may jump backwards or hold still; then this frame advances
            # exactly as one frame would
            dt = 1.0 / self.fps
        self._t_last[sid] = float(t)
        xy0 = scr_fn(interp_idx(geo_pts, s))
        vis0 = in_frame(xy0[0], xy0[1], margin=vis_margin)
        cap, phase = self.ident.cap_for(sid, t, vis0)
        # Ease the cap (start / ident -> cruise) and brake into the lane end instead of a
        # dead stop: both were single-frame steps before (request: "부드럽게 움직여져야해").
        cap = self.ident.ease_cap(sid, cap, dt)
        s_end = max(0.0, min(float(s_max), float(len(geo_pts) - 1)))
        xy_end = scr_fn(interp_idx(geo_pts, s_end))
        rem = math.hypot(xy_end[0] - xy0[0], xy_end[1] - xy0[1])
        stop_zone = max(1e-6, cap * self.ident.tau)
        if rem < stop_zone:
            cap *= max(0.0, rem / stop_zone)
        s, xy = step_path_idx(geo_pts, s, scr_fn, cap * dt, float(s_max))
        self.s[sid] = s
        self.xy[sid] = xy
        vis = in_frame(xy[0], xy[1], margin=vis_margin)
        if vis and phase == "approach":
            # Hull crossed the frame this step: start ident on this frame.
            cap, phase = self.ident.cap_for(sid, t, True)
        # Heading from a secant over one hull length, not from a fixed index step: on a dense
        # curved strait the old +-0.2/+0.4 index tangent turned with every vertex (the gold
        # arrow rode a heading that twitched), while a secant over the hull's own length is a
        # moving average of the course — the same rule for every route in every episode.
        half = max(4.0, float(tan_px) * 0.5)
        s0, s1 = float(s), float(s)
        while s0 > 0.0:
            q = scr_fn(interp_idx(geo_pts, s0))
            if math.hypot(xy[0] - q[0], xy[1] - q[1]) >= half:
                break
            s0 = max(0.0, s0 - 0.05)
        while s1 < float(len(geo_pts) - 1):
            q = scr_fn(interp_idx(geo_pts, s1))
            if math.hypot(q[0] - xy[0], q[1] - xy[1]) >= half:
                break
            s1 = min(float(len(geo_pts) - 1), s1 + 0.05)
        p0 = scr_fn(interp_idx(geo_pts, s0))
        p1 = scr_fn(interp_idx(geo_pts, s1))
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-3:
            ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        else:
            ang = self.ang.get(sid, 0.0)
        # No hull can swing wider than the arc it actually sails: bound the per-frame turn by
        # the angle subtended by half a hull length at this frame's speed. This only clips
        # impossible flips (a switchback vertex, a lane re-entry), never a real turn.
        prev = self.ang.get(sid)
        if prev is not None:
            radius = max(8.0, float(tan_px) * 0.5)
            max_turn = max(0.02, (float(cap) / max(1.0, self.fps)) / radius)
            d = (ang - prev + math.pi) % (2.0 * math.pi) - math.pi
            ang = prev + max(-max_turn, min(max_turn, d))
        self.ang[sid] = ang
        t_on = self.ident.state.get(sid, {}).get("t_on")
        return TravelFrame(xy=xy, angle=ang, cap=cap, phase=phase,
                           visible=bool(vis), s=s, t_on=t_on)


class IdentCallouts:
    """First-appearance typography: one key per asset, hold + fade, on-screen only."""

    def __init__(self, tokens: dict):
        self.tokens = tokens
        self.done: dict[str, float] = {}
        self.dy: dict[str, float] = {}

    def scale_mul(self, kind: str, first_t: float) -> float:
        # GGT: no sprite scale-pop; the camera zoom does the work.
        return 1.0 if self.tokens["motion"].get("no_sprite_scale_pop", True) else 1.0

    def _ggt(self) -> dict:
        return (self.tokens.get("ggt") or {}).get("ident_tag") or {}

    def pop_mul(self, key: str, t: float) -> float:
        """Brief scale pop on an icon's first appearance (ggt_flag_callout_visual.json).

        The projector's ``fast_object_identification`` reads: "first appearance of a type:
        1.0-1.5s short name tag + brief sprite scale pop; omit on repeats of the same type".
        The pop is one half-sine over ``sprite_pop_s`` starting at the tag's own first frame,
        so it dies out long before the icon is measured for heading or contrast.
        """
        ggt = self._ggt()
        peak = float(ggt.get("sprite_pop_peak") or 1.0)
        dur = float(ggt.get("sprite_pop_s") or 0.0)
        first = self.done.get(key)
        if peak <= 1.0 or dur <= 0 or first is None:
            return 1.0
        age = float(t) - float(first)
        if age < 0 or age > dur:
            return 1.0
        import math as _m
        return 1.0 + (peak - 1.0) * _m.sin(_m.pi * age / dur)

    def request(self, kind: str, x: float, y: float, tag: str,
                first_t: float, t: float, follow_id: str | None = None,
                proper_name: str | None = None,
                asset_half_h: float | None = None,
                label_half_h: float = 22.0, text_is_type: bool = False) -> dict | None:
        typ = self.tokens["typography"]
        margin = float(typ.get("callout_on_screen_margin", 24.0))
        dy = float(typ.get("callout_dy", -60.0))
        if asset_half_h is not None:
            # Sit above the sprite's own top edge, not a fixed -60 px: a 124 px tanker scaled
            # for an ident zoom is taller than that, and the tag ended up on the hull. The value
            # is fixed at the tag's first appearance; letting it grow with the sprite made the
            # tag chase a moving preferred offset.
            gap = float(typ.get("callout_gap_px", 14.0))
            dy = -(float(asset_half_h) + gap + float(label_half_h))
        # Tags only for a proper name (episode-spec field) by default. With the GGT call-out
        # grammar on (ggt.ident_tag.allow_type_name) a *type* name is also allowed, exactly once
        # per type per episode for the grammar's short hold, which is the reference's
        # "first appearance of a type" rule.
        require = bool(typ.get("ident_tag_requires_proper_name", True))
        ggt = self._ggt()
        allow_type = bool(ggt.get("allow_type_name")) and bool(text_is_type)
        generics = {g.strip().lower() for g in (typ.get("generic_type_names") or [])}
        name = (proper_name or "").strip()
        text = name or (tag or "").strip()
        key_l = " ".join(text.lower().split())
        if require and not name and not allow_type:
            return None
        if not allow_type and (key_l in generics or (not name and key_l in generics)):
            return None
        if not text:
            return None
        # Do not arm the hold clock while the asset is still off the short.
        if not in_frame(x, y, margin=margin):
            return None
        key = ("type:" + key_l) if allow_type else (follow_id or kind)
        self.done.setdefault(key, first_t)
        dy = self.dy.setdefault(key, dy)
        first_t = self.done[key]
        age = t - first_t
        # A type tag's *painted* window is the hold plus the label module's own exit fade, and
        # the gate reads the painted window (1.0-1.5 s, +/- one 0.2 s sample). Eligibility is
        # therefore armed 0.3 s short of the learned hold: panama's "Container SHIP" measured
        # 1.8 s painted off a 1.3 s request (G-NUM/type-tag FAIL 2026-12-03).
        hold = ((float(ggt.get("hold_s") or 1.3) - 0.3) if allow_type
                else float(self.tokens["motion"]["ident_hold_s"]) + 0.2)
        fade = float(typ["exit_fade_s"])
        if 0 <= age <= hold + fade:
            return {
                "id": key if allow_type else (follow_id or f"callout:{kind}"),
                "text": text, "ax": float(x), "ay": float(y),
                "pref_dx": 0.0, "pref_dy": dy,
                "kind": "callout", "follow": True,
                "type_tag": bool(allow_type),
            }
        return None


# ---------------------------------------------------------------------------
# Typography: same-frame follow + eased collision hops
# ---------------------------------------------------------------------------

@dataclass
class _Track:
    offset: tuple[float, float]
    from_off: tuple[float, float]
    to_off: tuple[float, float]
    hop_t0: float | None = None
    appear_t0: float = 0.0
    last_asset: tuple[float, float] = (0.0, 0.0)
    last_bbox: tuple[int, int, int, int] = (0, 0, 0, 0)
    kind: str = "place"
    text: str = ""
    pref: tuple[float, float] = (0.0, 0.0)
    vis_t0: float = 0.0            # start of the current continuous visible run
    vis_last: float = -1e9         # last time this track was drawn
    drawn: bool = False            # drawn on the previous frame
    rel_t0: float | None = None    # start of the release fade (None while visible)
    last_xy: tuple[float, float] = (0.0, 0.0)
    last_off: tuple[float, float] = (0.0, 0.0)
    last_clamp: tuple[float, float] = (0.0, 0.0)
    last_alpha: float = 0.0
    block_until: float = 0.0
    suppressed: bool = False       # the last visible run ended on an asset overlap (not an op end)
    last_req: dict | None = None   # the last real request, so a held record keeps its style
    last_leader: dict | None = None  # leader hairline geometry at the last drawn frame


def _drift_offsets(drift_px: float, step: float = 12.0) -> list[tuple[float, float]]:
    """Candidate collision offsets near the preferred offset, |d| <= drift_px.

    A label may move off its preferred offset to dodge an asset, but never further than
    the anchor-drift token (G-LBL-ANCHOR). Every earlier behaviour let the spiral walk
    245 px (red_sea RED SEA) and 88 px (panama GATUN) off the anchor.
    """
    out = [(0.0, 0.0)]
    dirs = [(0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (1, 1), (-1, 1), (-1, -1)]
    rings = int(drift_px // step) + 1
    for r in range(1, rings + 1):
        d = r * step
        if d > drift_px + 1e-6:
            break
        for dx, dy in dirs:
            if math.hypot(dx * d, dy * d) <= drift_px + 1e-6:
                out.append((dx * d, dy * d))
        for dy in (-d - step / 2, d + step / 2):
            if abs(dy) <= drift_px + 1e-6:
                out.append((0.0, dy))
    return out


class LabelSmoother:
    """Anchor labels to the current-frame asset (or geo) position.

    Visibility rules (request §5-3), all from style_system tokens:
      * a label is drawn only when its whole bbox fits the typography-safe band
        (top 14% clear, caption band clear) - nothing is clipped at an edge;
      * it never drifts further than `anchor_drift_max_px` from its preferred offset;
      * once shown it stays for `min_dwell_s` (+ fade-in), even when its op ends;
      * the same text returning inside `flicker_gap_s` continues the same run (no blink);
      * a route/measurement polyline is an obstacle like a ship box;
      * new labels wait while the camera is still panning (`settle_pan_h_s`).
    """

    def __init__(self, tokens: dict):
        self.t = tokens
        typ = tokens["typography"]
        # The old eased-hop pair (collision_hop_s / collision_hysteresis_px) is replaced by the
        # drift budget + per-frame step cap below; the tokens stay in style_system for the
        # audit log's history but no renderer reads them.
        self.appear_s = float(typ["appear_fade_s"])
        self.exit_s = float(typ["exit_fade_s"])
        self.min_dwell = float(typ["min_dwell_s"]) + self.appear_s
        self.flicker_gap = float(typ["flicker_gap_s"])
        # Occlusion suppressions of this pass, for the QC sidecar (frame, hidden ids, kept ids).
        self.suppress_log: list[dict] = []
        # End of the beat the frame being placed belongs to: a latched label may not be held
        # past it (see the latch at the end of ``place``).
        self.beat_end: float | None = None
        self.drift_max = float(typ["anchor_drift_max_px"])
        self.number_drift = float(typ.get("number_drift_max_px") or self.drift_max)
        self.step_px = float(typ["drift_px_per_frame"])
        # Above this anchor step (px/frame) the label is riding a moving camera: keep its
        # offset steady instead of dodging, so the camera cannot drag it off its anchor.
        self.freeze_px = float(typ.get("anchor_freeze_px") or 6.0)
        self.clamp_max = float(typ["clamp_max_px"])
        self.edge = float(typ["edge_margin_px"])
        self.line_px = float(typ["line_obstacle_px"])
        # A candidate whose ink sits on the plate's bright boundary hairline (coastline /
        # country border) would be white type on a white line; score it like a partial
        # occlusion. Below EDGE_EPS the cover is a pixel of anti-aliasing, not a line.
        self.edge_penalty = float(typ.get("edge_ink_penalty") or 1.0)
        # Reference device (GGT LeaderLabel / rank badge): when the anchor's own area is too
        # busy for the word, the word steps aside and a hairline + dot keeps the link. The
        # trigger is how far the label had to dodge from where its op wanted it; an ident tag
        # that sits above a hull by design is at its preferred offset and gets no leader.
        self.leader_trigger = float(typ.get("leader_trigger_px") if typ.get("leader_trigger_px") is not None else 1e9)
        self.leader_reach = float(typ.get("leader_reach_px") or 0.0)
        self.leader_gap = float(typ.get("leader_gap_px") or 8.0)
        # Minimum air between two labels' ink boxes: without it a place name can land with its
        # unit line touching the next name (panama t=9.8 "Panama"/"Pacific" read as one block).
        self.label_gap = float(typ.get("label_gap_px") or 0.0)
        # Learned ink gap between a value and a name (the same 4 px _separate_numbers uses).
        self.ink_gap_px = float(typ.get("label_ink_gap_px") or 4.0)
        cap_top = float(LL.CAPTION_BAND_TOP) - float(LL.CAPTION_BAND_FEATHER) - float(typ["caption_clear_px"])
        self.band = (LL.SAFE_TOP, min(LL.LABEL_Y_MAX, cap_top))
        # G-NUM-ZONE requires a number's bottom to stay 12% of the frame above the caption line
        # (qc_bot_requests.CAPTION_Y). Placement has to obey the gate it will be judged by, or a
        # value pushed below a place name is legal for layout and fails the run.
        self.number_band = (self.band[0], min(self.band[1], LL.CAPTION_CENTER - 0.12 * LL.FRAME_H))
        self.k = float(tokens["motion"]["easing_k"])
        self.tracks: dict[str, _Track] = {}
        self.traces: list[dict] = []

    def reset_unused(self, live_ids: set[str]) -> None:
        for kid in list(self.tracks):
            if kid not in live_ids and self.tracks[kid].rel_t0 is not None:
                del self.tracks[kid]

    # ---- geometry helpers
    @staticmethod
    def _tilted(w: float, h: float, tilt: float) -> tuple[float, float]:
        """Axis-aligned size of a w x h box rotated by ``tilt`` degrees (the painted box)."""
        if abs(float(tilt)) <= 0.05:
            return float(w), float(h)
        a = math.radians(abs(float(tilt)))
        return (w * math.cos(a) + h * math.sin(a), h * math.cos(a) + w * math.sin(a))

    def _bbox(self, spec: LL.LabelSpec, x: float, y: float) -> tuple[int, int, int, int]:
        """Reservation box: the glyph box plus the layout pad (used for label-label collisions)."""
        w, h = self._tilted(spec.width, spec.height, getattr(spec, "tilt", 0.0))
        hw, hh = w // 2 + spec.pad, h // 2 + spec.pad
        return (int(round(x - hw)), int(round(y - hh)), int(round(x + hw)), int(round(y + hh)))

    @staticmethod
    def _ink(spec: LL.LabelSpec, x: float, y: float) -> tuple[int, int, int, int]:
        """Ink box: what the type actually covers (no layout pad), used for occlusion / clipping
        fractions the way the request measured them on pixels. A tilted label covers its
        rotated axis-aligned box, which is what the frame shows (G-LBL-INK-MATCH)."""
        w, h = LabelSmoother._tilted(spec.width, spec.height, getattr(spec, "tilt", 0.0))
        hw, hh = w / 2.0, h / 2.0
        return (int(round(x - hw)), int(round(y - hh)), int(round(x + hw)), int(round(y + hh)))

    def _band_shift(self, box: tuple[int, int, int, int],
                    band: tuple[float, float] | None = None) -> tuple[float, float]:
        """The (dx, dy) that would put the box inside frame + band, whatever its size.

        Split out of ``_band_fit`` so a trace can report *how far* a seat was out of the band
        when the clamp budget refused it (P0-C: a re-seat forced by the band has to name the
        pixels, not just the word).
        """
        top, bottom = band if band is not None else self.band
        dx = 0.0
        dy = 0.0
        if box[0] < self.edge:
            dx = self.edge - box[0]
        elif box[2] > W - self.edge:
            dx = (W - self.edge) - box[2]
        if box[1] < top:
            dy = top - box[1]
        elif box[3] > bottom:
            dy = bottom - box[3]
        return float(dx), float(dy)

    def _band_fit(self, box: tuple[int, int, int, int],
                  band: tuple[float, float] | None = None) -> tuple[float, float] | None:
        """(cx, cy) needed to fit the box in frame + band, or None if past clamp_max."""
        dx, dy = self._band_shift(box, band)
        if abs(dx) > self.clamp_max + 1e-6 or abs(dy) > self.clamp_max + 1e-6:
            return None
        return (float(dx), float(dy))

    @staticmethod
    def _area(box) -> float:
        return max(1.0, float(box[2] - box[0])) * max(1.0, float(box[3] - box[1]))

    def _edge_frac(self, boundary, ink) -> float:
        """Fraction of the ink box the plate's bright boundary ink runs through (0 if none)."""
        if boundary is None:
            return 0.0
        cover = float(boundary.cover(ink))
        return cover if cover > EDGE_EPS else 0.0

    def _channel_fracs(self, box) -> tuple[float, float, float]:
        """(in_frame, caption_band, line) fractions of a bbox."""
        fw = max(0, min(W, box[2]) - max(0, box[0]))
        fh = max(0, min(H, box[3]) - max(0, box[1]))
        in_frac = fw * fh / self._area(box)
        bt = LL.CAPTION_BAND_TOP - LL.CAPTION_BAND_FEATHER
        bb = LL.CAPTION_BAND_BOTTOM + LL.CAPTION_BAND_FEATHER
        bh = max(0, min(bb, box[3]) - max(bt, box[1]))
        cap_frac = fw * bh / self._area(box)
        return in_frac, float(cap_frac), 0.0

    # ---- placement
    def _hide_or_hold(self, tr: _Track, tt: float, rid: str,
                      ax: float | None = None, ay: float | None = None) -> dict | None:
        """This frame's box cannot be placed: hold it briefly, then hide.

        While the minimum read time is still owed, the label keeps the read it was promised
        (a 0.3 s flash as SUEZ CANAL left the frame is a blink, not a read). The held word
        rides its own anchor with the offset it already had instead of freezing at the last
        screen pixel: a camera pan under a frozen label left "CAPE OF GOOD HOPE" floating
        over South Africa, 350 px from the cape it names (red_sea t=56.6-57.0). The hold is
        still clamped into the typography band, and when it cannot be made legal it ends the
        run rather than dragging type into the caption band.

        After that it hides and waits out flicker_gap before it may come back, so a label
        cannot pop off and on.
        """
        age = tt - tr.vis_t0
        if tr.drawn and age < self.min_dwell and (tt - tr.vis_last) <= 2 * self.flicker_gap:
            hx, hy = float(tr.last_xy[0]), float(tr.last_xy[1])
            if ax is not None and ay is not None:
                hx = float(ax) + tr.offset[0] + tr.last_clamp[0]
                hy = float(ay) + tr.offset[1] + tr.last_clamp[1]
            if tr.last_bbox and len(tr.last_bbox) == 4:
                bw = max(1, int(tr.last_bbox[2]) - int(tr.last_bbox[0]))
                bh = max(1, int(tr.last_bbox[3]) - int(tr.last_bbox[1]))
                spec = LL.LabelSpec(tr.text, 0, 0, bw, bh, kind=tr.kind)
                band = self.number_band if tr.kind == "number" else self.band
                cl = self._band_fit(self._bbox(spec, hx, hy), band)
                if cl is None:
                    # The anchor has left the type band (the camera panned the subject to the
                    # bottom edge): a camera-frozen hold is the lesser evil over a 0.6 s flash,
                    # because the name then keeps the read it was promised.
                    hx, hy = float(tr.last_xy[0]), float(tr.last_xy[1])
                    cl = self._band_fit(self._bbox(spec, hx, hy), band)
                if cl is None:
                    tr.drawn = False
                    tr.rel_t0 = None
                    tr.suppressed = True
                    tr.block_until = max(float(getattr(tr, "block_until", 0.0)),
                                         tt + self.flicker_gap)
                    return None
                hx += cl[0]
                hy += cl[1]
            tr.vis_last = tt
            tr.rel_t0 = None
            return self._record(tr, rid, None, LL.LabelSpec(tr.text, 0, 0, 1, 1, kind=tr.kind),
                                tr.last_asset[0], tr.last_asset[1],
                                hx, hy, 1.0, 0.0, held=True, why="hold")
        was_drawn = bool(tr.drawn)
        tr.drawn = False
        tr.rel_t0 = None
        # Only a *finished run* is a suppression: a label that has not appeared yet must still
        # be allowed to enter when its anchor becomes placeable (the suppressed rule below would
        # otherwise keep it off screen for the rest of the beat).
        if was_drawn:
            tr.suppressed = True
        tr.block_until = max(float(getattr(tr, "block_until", 0.0)), tt + self.flicker_gap)
        return None

    def _separate_numbers(self, requests: list[dict], held_boxes: list | None = None) -> None:
        """Lay a value out around the place names it shares ground with, before placing it.

        Request §4 ("수치 상자가 지명과 겹치면 수치를 먼저 옮기고 그래도 겹치면 지명을 밀어").
        The offset spiral below cannot separate the two on its own: a two-line block is
        ~200 px tall while a number may drift only `number_drift_max_px`, so it never clears a
        name that sits inside its box. Deciding the side here, on the preferred offsets, keeps
        the drawn position at the (adjusted) preferred offset, so the anchor gate still sees a
        layout choice instead of a dodge.

        PR #25 §3.1: the name a value lands next to is often *held* from an earlier beat and
        has no request this frame (panama t=30.4: the 14,000 block's reserve box overlapped
        "Atlantic" by 4 px while neither asked again). Those drawn labels' ink boxes are
        passed in and separated from as well, with the learned 4 px ink gap.
        """
        rows = []
        for i, req in enumerate(requests):
            tw, th = LL.text_size(req["text"], req["font"])
            tw = max(tw, float(req.get("block_w") or 0.0))
            th = max(th, float(req.get("block_h") or 0.0))
            rows.append({"i": i, "number": (req.get("kind") or "place") == "number",
                         "req": req, "w": tw, "h": th})

        def box_of(row) -> tuple[float, float, float, float]:
            req = row["req"]
            x = float(req["ax"]) + float(req.get("pref_dx") or 0)
            y = float(req["ay"]) + float(req.get("pref_dy") or 0)
            return (x - row["w"] / 2.0, y - row["h"] / 2.0, x + row["w"] / 2.0, y + row["h"] / 2.0)

        gap_px = float(getattr(self, "ink_gap_px", 4.0) or 4.0)
        held = [tuple(float(v) for v in b) for b in (held_boxes or []) if len(b or []) == 4]
        for num in [r for r in rows if r["number"]]:
            lab_boxes = [box_of(lab) for lab in rows if not lab["number"]] + held
            for lb in lab_boxes:
                nb = box_of(num)
                near = (nb[0] < lb[2] + gap_px and lb[0] - gap_px < nb[2]
                        and nb[1] < lb[3] + gap_px and lb[1] - gap_px < nb[3])
                if not near:
                    continue
                h = num["h"]
                # nearest side that leaves the learned ink gap; the band decides what is legal
                steps = sorted((lb[1] - gap_px - h - nb[1], lb[3] + gap_px - nb[1]), key=abs)
                for step in steps:
                    y = float(num["req"].get("pref_dy") or 0) + step
                    trial = (nb[0], nb[1] + step, nb[2], nb[3] + step)
                    if trial[1] < self.number_band[0] or trial[3] > self.number_band[1]:
                        continue
                    other = [box_of(lab) for lab in rows if not lab["number"]] + held
                    if any(trial[0] < o[2] + gap_px and o[0] - gap_px < trial[2]
                           and trial[1] < o[3] + gap_px and o[1] - gap_px < trial[3]
                           for o in other if o is not lb):
                        continue
                    num["req"]["pref_dy"] = y
                    break

    def _held_label_ink(self, requests: list[dict]) -> list[tuple[int, int, int, int]]:
        """Ink boxes of labels still on screen this frame that asked for nothing.

        A place name placed in an earlier beat keeps riding its anchor; it is not in this
        frame's request list, so a value arriving later could not see it (§3.1).
        """
        asked = {r.get("id") for r in requests}
        out: list[tuple[int, int, int, int]] = []
        for rid, tr in self.tracks.items():
            if rid in asked or not getattr(tr, "drawn", False):
                continue
            box = getattr(tr, "last_ink", None) or getattr(tr, "last_bbox", None)
            if box and len(box) == 4 and float(box[2]) > float(box[0]):
                out.append(tuple(int(v) for v in box))
        return out

    def _anchor_step(self, tr, ax: float, ay: float) -> float:
        """How far the anchor itself moved since this label was last drawn (px/frame).

        A label that hops while the camera is whipping is being re-seated by the camera,
        not by a collision (the same rule the anchor gate applies to its step cap).
        """
        if tr is None or not getattr(tr, "drawn", False):
            return 0.0
        return math.hypot(float(ax) - float(tr.last_asset[0]), float(ay) - float(tr.last_asset[1]))

    def place(self, tt: float, requests: list[dict],
              asset_boxes: list[tuple[int, int, int, int]],
              lines: list[list[tuple[float, float]]] | None = None,
              cam_busy: bool = False,
              boundary=None,
              beat_end: float | None = None) -> list[dict]:
        """requests: {id, text, ax, ay, kind, pref_dx, pref_dy, follow, font, extra}

        ax, ay must already be the *current frame* screen position of the asset or geo
        anchor. Returns draw records with sub-pixel xy + alpha.

        ``boundary`` is the frame's ``label_layout.BoundaryInkMap``: a candidate whose ink
        lands on the plate's bright coastline / border hairline is penalised, so white type
        steps off the line onto open map instead of sitting on it (PR #26 t=51.8).
        """
        live: set[str] = set()
        out: list[dict] = []
        self._t_now = tt
        self.beat_end = float(beat_end) if beat_end is not None else None
        moving = any(self._anchor_step(self.tracks.get(r["id"]), r["ax"], r["ay"]) > self.freeze_px
                     for r in requests)
        # Layout (a value steps off the place name it shares ground with) is always decided;
        # `moving` only governs whether a placed label hops to a new dodge this frame.
        self._separate_numbers(requests, self._held_label_ink(requests))
        reserved = list(asset_boxes or [])
        # Text already on screen this frame (a held label from an earlier beat, or the name a
        # value shares ground with) is an obstacle for a value's offset search too, not only for
        # the pre-placement pass: a number that drifts back under a held name is a collision the
        # G-NUM-NOOVERLAP gate sees (panama t=62.8, 1 px).
        label_boxes: list[tuple[int, int, int, int]] = list(self._held_label_ink(requests))
        # Diagnostic only: the kind of every reserved box (asset sprite / label ink / the gap ring
        # around a label). It lets a trace say *what* a label dodged instead of just that it
        # moved, which is what the P0-C dump needs; nothing reads it to choose a seat.
        reserved_kind: list[str] = ["asset"] * len(reserved)
        offsets = _drift_offsets(self.drift_max)
        for req in requests:
            rid = req["id"]
            live.add(rid)
            tw, th = LL.text_size(req["text"], req["font"])
            # A two-line numeric block is taller AND wider than its primary line; reserve
            # the drawn block, so layout and the edge clamp see the line that is painted
            # (a wider unit line under "20%" ran off the left edge at hormuz t=30.5).
            tw = max(tw, float(req.get("block_w") or 0.0))
            th = max(th, float(req.get("block_h") or 0.0))
            pref = (float(req.get("pref_dx") or 0), float(req.get("pref_dy") or 0))
            kind = req.get("kind") or "place"
            band_k = self.number_band if kind == "number" else self.band
            # tw/th already come from the painter's measured box (tilt included), so the spec
            # carries no extra rotation: one rectangle for layout, clamp and pixel gate.
            spec = LL.LabelSpec(req["text"], 0.0, 0.0, tw, th, kind=kind, tilt=0.0)
            tr = self.tracks.get(rid)
            if tr is None:
                tr = _Track(offset=pref, from_off=pref, to_off=pref, appear_t0=tt,
                            last_asset=(req["ax"], req["ay"]), kind=kind, text=req["text"], pref=pref,
                            vis_t0=tt)
                self.tracks[rid] = tr
                offsets = _drift_offsets(self.drift_max)
            ax, ay = float(req["ax"]), float(req["ay"])
            if tt < float(getattr(tr, "block_until", 0.0)):
                continue
            if (getattr(tr, "suppressed", False) and beat_end is not None
                    and float(beat_end) - tt < self.min_dwell - 1e-9):
                # A run cut by an asset overlap may only come back if its own minimum read time
                # still fits before the beat ends; otherwise the return is the 0.2 s tail the
                # dwell gate counts as a flash. Stay hidden and let the label end with its beat.
                continue
            # The caller may refine the preferred offset frame to frame (an ident tag sits above
            # the sprite's top edge, which grows with the ident zoom). Keep the track in step so
            # drift is measured against what was actually asked for this frame.
            if abs(pref[0] - tr.pref[0]) > 1e-6 or abs(pref[1] - tr.pref[1]) > 1e-6:
                # the preferred offset itself moved (a tag above a growing sprite): move with it, so
                # only the collision dodge is eased and the drift stays a dodge measurement
                dxp, dyp = pref[0] - tr.pref[0], pref[1] - tr.pref[1]
                tr.offset = (tr.offset[0] + dxp, tr.offset[1] + dyp)
                tr.pref = pref
            # A label anchored inside an asset box belongs to that asset (a tag above a hull, a
            # number pinned on the ship it names): the sprite's own box is not its occluder.
            # Only assets get that exemption - text already on screen always counts, or a value
            # anchored inside a place name never saw the name it was covering (G-NUM-NOOVERLAP).
            own = [b for b in (asset_boxes or []) if b[0] <= ax <= b[2] and b[1] <= ay <= b[3]]
            keep = [i for i, b in enumerate(reserved) if b not in own]
            obstacles = [reserved[i] for i in keep]
            obstacle_kind = [reserved_kind[i] for i in keep]
            if kind == "number":
                # A value must not sit on a place name either: text already on screen from an
                # earlier beat is an obstacle for the hold test as well as for the search
                # (otherwise the hold pins the value and the step-past block is the only
                # thing that could move it, which is a re-seat the gate would read as drift).
                extra = [b for b in label_boxes if b not in obstacles]
                obstacles = obstacles + extra
                obstacle_kind = obstacle_kind + ["label"] * len(extra)
            budget = self.number_drift if kind == "number" else self.drift_max
            if budget > self.drift_max + 1e-6:
                offsets = _drift_offsets(budget)
            frozen = self._anchor_step(tr, ax, ay) > self.freeze_px
            chosen = None
            pinned = False
            # Why the hysteresis hold was not available this frame (diagnostic): "band" when the
            # held seat can no longer be made legal inside the clamp budget, "cover" when an
            # asset/label box sits on it.
            pin_fail = ""
            # The held seat's own numbers when the hold had to be abandoned (diagnostic).
            pin_extra: dict = {}
            if tr.drawn:
                # G-LBL-REST hysteresis: a label holds the offset it already has while that
                # offset is still clear, instead of re-running the spiral and hopping toward
                # a different zero-overlap candidate every frame. The old code only did this
                # while the camera whipped, so a still anchor's number slid 19.6 px/s toward
                # the preferred offset (request §7.1-c). A label that is actually covered
                # still dodges: the hold is about not moving for free, not about staying
                # under a hull.
                off_now = (tr.offset[0], tr.offset[1])
                box_now = self._bbox(spec, ax + off_now[0], ay + off_now[1])
                clamp_now = self._band_fit(box_now, band_k)
                if clamp_now is not None:
                    cbox_now = (box_now[0] + int(round(clamp_now[0])), box_now[1] + int(round(clamp_now[1])),
                                box_now[2] + int(round(clamp_now[0])), box_now[3] + int(round(clamp_now[1])))
                    ink_now = self._ink(spec, ax + off_now[0] + clamp_now[0], ay + off_now[1] + clamp_now[1])
                    occ_now = LL.occluded_frac(ink_now, obstacles)
                    line_now = LL.line_cover_frac(ink_now, lines, self.line_px)
                    edge_now = self._edge_frac(boundary, ink_now)
                    if occ_now <= 0.02:
                        # A route stroke or a plate coastline under the type is a *preference*,
                        # not coverage: the letters paint above the line, and the coastline
                        # penalty only decides where a label first appears. Holding on it is
                        # what keeps a clear label still; re-optimising it every frame is what
                        # slid SUEZ CANAL 4 px per step forever.
                        chosen = (off_now, clamp_now, cbox_now, occ_now, edge_now,
                                  occ_now + line_now + self.edge_penalty * edge_now)
                        pinned = True
                    else:
                        pin_fail = "cover"
                        pin_extra = {"pin_occ": round(float(occ_now), 4)}
                else:
                    pin_fail = "band"
                    need = self._band_shift(box_now, band_k)
                    pin_extra = {"pin_clamp_need": [round(need[0], 1), round(need[1], 1)]}
            for dx, dy in offsets:
                if pinned:
                    break
                off = (tr.pref[0] + dx, tr.pref[1] + dy)
                if abs(off[0] - tr.pref[0]) > budget + 1e-6:
                    continue
                box = self._bbox(spec, ax + off[0], ay + off[1])
                clamp = self._band_fit(box, band_k)
                if clamp is None:
                    continue
                # clamp shifts the box, which shifts its overlap test with it
                cbox = (box[0] + int(round(clamp[0])), box[1] + int(round(clamp[1])),
                        box[2] + int(round(clamp[0])), box[3] + int(round(clamp[1])))
                ink = self._ink(spec, ax + off[0] + clamp[0], ay + off[1] + clamp[1])
                occ = LL.occluded_frac(ink, obstacles)
                line = LL.line_cover_frac(ink, lines, self.line_px)
                edge = self._edge_frac(boundary, ink)
                score = occ + line + self.edge_penalty * edge
                if chosen is None or score < chosen[5] - 1e-9:
                    chosen = (off, clamp, cbox, occ, edge, score)
                if score <= 0.02:
                    break
            if chosen is None:
                rec = self._hide_or_hold(tr, tt, rid, ax, ay)
                if rec:
                    out.append(rec)
                continue
            off, clamp, cbox, occ, edge, _score = chosen
            tr.to_off = (off[0], off[1])
            why, why_detail = self._why_for(pinned, pin_fail, off, tr.pref, clamp, occ,
                                            self._ink(spec, ax + off[0] + clamp[0], ay + off[1] + clamp[1]),
                                            edge, lines, obstacles, obstacle_kind)
            if pin_extra:
                why_detail.update(pin_extra)
            if kind == "number" and label_boxes and not pinned and LL.occluded_frac(
                    LL.expand_box(cbox, self.ink_gap_px), label_boxes) > 1e-6:
                # A value never sits on a place name (request §4: "30% OF CONTAINER TRAFFIC"
                # over "RED SEA"). The offset spiral stays inside the number's drift budget,
                # which a 200 px two-line block cannot use to clear a label that sits inside
                # it, so the value steps past the label (above it first) as long as the result
                # stays in the safe band and clears the text.
                moved = None
                for lb in label_boxes:
                    if not (cbox[0] < lb[2] and lb[0] < cbox[2]
                            and cbox[1] < lb[3] and lb[1] < cbox[3]):
                        continue
                    box_h = cbox[3] - cbox[1]
                    steps = sorted((lb[1] - 14 - box_h - cbox[1], lb[3] + 14 - cbox[1]),
                                   key=abs)
                    for step_y in steps:
                        trial = (off[0], off[1] + step_y)
                        box = self._bbox(spec, ax + trial[0], ay + trial[1])
                        cl = self._band_fit(box, band_k)
                        if cl is None:
                            continue
                        tbox = (box[0] + int(round(cl[0])), box[1] + int(round(cl[1])),
                                box[2] + int(round(cl[0])), box[3] + int(round(cl[1])))
                        ink = self._ink(spec, ax + trial[0] + cl[0], ay + trial[1] + cl[1])
                        oc = LL.occluded_frac(ink, obstacles)
                        eg = self._edge_frac(boundary, ink)
                        if (LL.occluded_frac(LL.expand_box(ink, self.ink_gap_px), label_boxes) <= 1e-6
                                and oc + self.edge_penalty * eg <= 0.5
                                and math.hypot(trial[0] - tr.pref[0],
                                               trial[1] - tr.pref[1]) <= budget + 1e-6):
                            moved = (trial, cl, tbox, oc, eg)
                            break
                    if moved is not None:
                        break
                if moved is not None:
                    off, clamp, cbox, occ, edge = moved
            if occ > 0.5:
                # An asset or a route line covers most of the box: not drawing the label is
                # better than drawing it under a ship (G-LBL-OCC).
                why, why_detail = "cover", {"occ": round(float(occ), 3), "hidden": True}
                rec = self._hide_or_hold(tr, tt, rid, ax, ay)
                if rec:
                    out.append(rec)
                continue
            # Box-only occupancy at the same ink that produced `occ` (before the eased hop).
            # Route knockout later replaces the line term; this value must not include it.
            ink_occ = self._ink(spec, ax + off[0] + clamp[0], ay + off[1] + clamp[1])
            box_occ = LL.occluded_frac(ink_occ, obstacles)
            # eased hop toward the chosen offset, capped per *second* (drift_px_per_frame is a
            # @30 fps token). A per-sample cap made the hop 6x slower in the 0.2 s QC replay
            # than in the video, so a dodge that took 0.5 s on screen was recorded as a 3 s
            # slide (G-LBL-REST).
            jump = math.hypot(off[0] - tr.offset[0], off[1] - tr.offset[1])
            t_prev = getattr(self, "_t_hop", None)
            dt_hop = (float(tt) - float(t_prev)) if (t_prev is not None and 0 < tt - t_prev <= 1.0) else (1.0 / 30.0)
            self._t_hop = float(tt)
            max_step = self.step_px * max(1.0, dt_hop * 30.0)
            if jump > 1e-6:
                if not tr.drawn:
                    # A label that is not on screen yet appears at its chosen spot. The eased
                    # hop exists so a visible word does not teleport, not to drag a new one
                    # across the map - that slide crosses other labels and snaps every frame
                    # (hormuz t=50: a number appearing 96 px off its anchor snapped 6 times).
                    tr.offset = (off[0], off[1])
                else:
                    step = min(jump, max_step)
                    tr.offset = (tr.offset[0] + (off[0] - tr.offset[0]) * step / jump,
                                 tr.offset[1] + (off[1] - tr.offset[1]) * step / jump)
            # The clamp has to be measured on the position actually drawn this frame (the
            # eased offset can be mid-hop), otherwise a label slips into the caption band.
            box_now = self._bbox(spec, ax + tr.offset[0], ay + tr.offset[1])
            clamp = self._band_fit(box_now, band_k)
            snapped = False
            if clamp is not None and kind == "number" and label_boxes and not pinned:
                # The drawn position is the eased offset, which can still be mid-hop; a value
                # must not cross a place name on its way to a clear spot (G-NUM-NOOVERLAP),
                # so the hop finishes now when the eased box hits text the target clears.
                ink_now = self._ink(spec, ax + tr.offset[0] + clamp[0], ay + tr.offset[1] + clamp[1])
                if LL.occluded_frac(ink_now, label_boxes) > 1e-6:
                    # A snap is the end of a hop, not a frame that is already standing on its
                    # target: marking a steady position every frame made one label report six
                    # "snaps" (gate allows 3).
                    if math.hypot(tr.offset[0] - off[0], tr.offset[1] - off[1]) > 1e-6:
                        snapped = True
                    tr.offset = off
                    box_now = self._bbox(spec, ax + tr.offset[0], ay + tr.offset[1])
                    clamp = self._band_fit(box_now, band_k)
            if clamp is None:
                # Mid-hop the box is still out of band: being legal on screen outranks the ease,
                # so finish the hop now (the chosen offset was already validated).
                tr.offset = off
                snapped = True
                box_now = self._bbox(spec, ax + tr.offset[0], ay + tr.offset[1])
                clamp = self._band_fit(box_now, band_k)
            if clamp is None:
                rec = self._hide_or_hold(tr, tt, rid, ax, ay)
                if rec:
                    out.append(rec)
                continue
            # dwell / flicker bookkeeping
            was_drawn = tr.drawn
            if not was_drawn and tr.vis_last > -1e8 and (tt - tr.vis_last) <= self.flicker_gap:
                pass  # continuation: keep vis_t0, no second fade-in
            elif not was_drawn:
                tr.vis_t0 = tt
            tr.rel_t0 = None
            tr.drawn = True
            tr.vis_last = tt
            x = ax + tr.offset[0] + clamp[0]
            y = ay + tr.offset[1] + clamp[1]
            # a fresh label waits for the camera to settle (request §5-3-2)
            if cam_busy and (tt - tr.vis_t0) < 1e-6:
                tr.drawn = False
                tr.vis_t0 = tt
                continue
            alpha = min(1.0, (tt - tr.vis_t0) / max(1e-3, self.appear_s))
            # Leader hairline to the anchor when the word had to step away from where its op
            # wanted it (the reference's LeaderLabel form; an ident tag at its own preferred
            # offset does not move, so it gets no leader).
            leader = None
            dodge = math.hypot(tr.offset[0] - tr.pref[0], tr.offset[1] - tr.pref[1])
            if dodge >= self.leader_trigger and not pinned:
                leader = LL.leader_line(self._ink(spec, x, y), (ax, ay),
                                        max_len=self.leader_reach, gap_px=self.leader_gap)
            tr.last_xy = (x, y)
            tr.last_off = tr.offset
            tr.last_clamp = clamp
            tr.last_asset = (ax, ay)
            tr.last_bbox = cbox
            tr.last_alpha = alpha
            tr.last_req = req
            tr.last_leader = leader
            tr.suppressed = False
            if beat_end is not None:
                tr.beat_end = float(beat_end)
            out.append(self._record(tr, rid, req, spec, ax, ay, x, y, alpha, occ, held=False,
                                    snapped=snapped, box_occ=box_occ, edge=edge, leader=leader,
                                    why=("snap" if snapped and why in ("pref", "pin") else why),
                                    why_detail=why_detail))
            reserved.append(cbox)
            reserved_kind.append("label")
            if kind != "number":
                label_boxes.append(cbox)
                if self.label_gap > 0.0:
                    g = self.label_gap / 2.0
                    reserved.append((cbox[0] - g, cbox[1] - g, cbox[2] + g, cbox[3] + g))
                    reserved_kind.append("label_gap")
        # latched labels: hold for min dwell, release after it
        for rid, tr in self.tracks.items():
            if rid in live or not tr.drawn:
                continue
            age = tt - tr.vis_t0
            if age < self.min_dwell:
                out.append(self._record(tr, rid, None, LL.LabelSpec(tr.text, 0, 0, 1, 1, kind=tr.kind),
                                        tr.last_asset[0], tr.last_asset[1],
                                        tr.last_xy[0], tr.last_xy[1], 1.0, 0.0, held=True,
                                        why="hold"))
                tr.vis_last = tt
                tr.rel_t0 = None
                continue
            # dwell satisfied: fade out from the last position
            if tr.rel_t0 is None:
                tr.rel_t0 = tt
            u = (tt - tr.rel_t0) / max(1e-3, self.exit_s)
            if u >= 1.0:
                tr.drawn = False
                continue
            out.append(self._record(tr, rid, None, LL.LabelSpec(tr.text, 0, 0, 1, 1, kind=tr.kind),
                                    tr.last_asset[0], tr.last_asset[1],
                                    tr.last_xy[0], tr.last_xy[1], 1.0 - u, 0.0, held=True,
                                    why="fade"))
            tr.vis_last = tt
        self.reset_unused(live)
        return out

    def revise_line_occ(self, lines: list | None) -> None:
        """Record the route-line cover of this frame's labels (report only, never a reason to hide).

        Routes are no longer knocked out under typography (R-ROUTE-1: the letters are painted
        above the line, so a stroke under a word is not an occlusion). ``occ`` therefore stays
        the asset-box fraction measured in ``place``; the line term is kept as ``line_occ`` so
        the route-continuity and label reports still carry it.
        """
        t = round(float(self._t_now), 4)
        for tr in self.traces:
            if tr.get("t") != t:
                continue
            ink = tr.get("ink")
            if not ink or lines is None:
                continue
            tr["line_occ"] = round(LL.line_cover_frac(tuple(int(v) for v in ink), lines,
                                                      self.line_px), 4)

    def suppress_occluded(self, recs: list[dict], limit: float, hard_occ: float = 0.5) -> list[dict]:
        """Do not paint typography whose *asset* occupancy still exceeds G-LBL-OCC.

        A hull that sits in the ink cannot be cleared inside the drift budget, so the label is
        withheld this frame (alpha 0) rather than drawn under a ship. A route stroke is not a
        reason to hide a label any more (R-ROUTE-1); ``place`` already prefers offsets that
        cross fewer strokes, and the letters paint above the line. Suppression is one decision:
        the trace alpha and the draw record alpha are set together here.

        Two rules keep a momentary overlap from reading as a blink (the label gates measure
        *runs*: a one-sample hole splits a 1.4 s tag into 0.8 s + 0.4 s, and the second piece
        is a sub-second flash):

        * while the minimum read time is still owed, a hull passing over the words does not
          hide them - the tag keeps the read it was promised instead of becoming a flash;
        * once a label *is* suppressed the run ends there (``drawn=False`` + a flicker-gap
          block), so it cannot come back for a 0.2 s tail.
        """
        t = round(float(self._t_now), 4)
        hide = set()
        held: list[str] = []
        for tr in self.traces:
            if tr.get("t") != t:
                continue
            if float(tr.get("alpha") or 0.0) < 0.5 or float(tr.get("occ") or 0.0) < float(limit):
                continue
            track = self.tracks.get(str(tr.get("id")))
            occ = float(tr.get("occ") or 0.0)
            if (track is not None and track.drawn and occ < float(hard_occ)
                    and (t - float(track.vis_t0)) < self.min_dwell - 1e-9):
                held.append(str(tr.get("id")))
                continue
            tr["alpha"] = 0.0
            hide.add(tr.get("id"))
            if track is not None:
                track.drawn = False
                track.rel_t0 = None
                track.vis_last = t
                track.suppressed = True
                track.block_until = max(float(getattr(track, "block_until", 0.0)),
                                        t + self.flicker_gap)
        for rec in recs:
            if rec.get("id") in hide:
                rec["alpha"] = 0.0
        if hide or held:
            self.suppress_log.append({"t": t, "hidden": sorted(hide), "held": held})
        return recs

    @staticmethod
    def _overlap_hits(ink, obstacles, kinds, top: int = 2) -> list[dict]:
        """Which reserved boxes cover this ink box, as a fraction of the ink (diagnostic).

        The placement search already knows the total ``occ``; the trace should also say what
        produced it (an asset sprite, another label's ink, or the gap ring around one), which
        is the difference between "the ship it names is under the word" and "another name was
        already there" when a dump is read back.
        """
        x0, y0, x1, y1 = (float(v) for v in ink)
        area = max(1.0, (x1 - x0) * (y1 - y0))
        hits: list[dict] = []
        for b, k in zip(obstacles or [], kinds or []):
            bx0, by0, bx1, by1 = (float(v) for v in b)
            w = min(x1, bx1) - max(x0, bx0)
            h = min(y1, by1) - max(y0, by0)
            if w > 0 and h > 0:
                hits.append({"kind": str(k), "frac": round(w * h / area, 3)})
        hits.sort(key=lambda d: -d["frac"])
        return hits[:top]

    def _why_for(self, pinned: bool, pin_fail: str, off, pref, clamp, occ: float, ink,
                 edge: float, lines, obstacles, kinds) -> tuple[str, dict]:
        """One-word reason for this frame's seat, with the numbers that produced it.

        The vocabulary is the answer to "what moved the label":

        * ``pin``   - it kept the seat it had (G-LBL-REST hysteresis, nothing asked for it);
        * ``pref``  - its preferred offset was clear, no clamp needed;
        * ``band``  - the seat changed so the box stays inside the frame/typography band
          (the anchor left the band, or the clamp budget was exceeded);
        * ``cover`` - an asset or another label covered the type, so it dodged;
        * ``line``  - a route/measurement stroke was preferred away from;
        * ``coast`` - the plate's coastline/border hairline was preferred away from;
        * ``snap``  - a mid-hop position was finished early to stay legal.

        ``pin_fail`` says why the hysteresis seat was unavailable (``band`` or ``cover``), which
        is the trigger a re-seat trace has to name; it is diagnostic data only and no branch
        below reads it.
        """
        dodge = round(math.hypot(off[0] - pref[0], off[1] - pref[1]), 2)
        clamp_xy = [round(float(clamp[0]), 1), round(float(clamp[1]), 1)] if clamp else None
        detail = {"dodge": dodge, "clamp": clamp_xy, "occ": round(float(occ), 4)}
        if pinned:
            detail["pinned"] = True
            return "pin", detail
        line_cov = LL.line_cover_frac(ink, lines, self.line_px)
        detail["line"] = round(float(line_cov), 4)
        detail["edge"] = round(float(edge), 4)
        if pin_fail:
            detail["pin_fail"] = pin_fail
        hits = self._overlap_hits(ink, obstacles, kinds)
        if hits:
            detail["hits"] = hits
        if occ > 0.02 or pin_fail == "cover":
            # The held seat was covered (pin_fail) even when the new seat is clear enough to
            # keep the label under the 2 % draw limit: the re-seat was still a cover dodge.
            return "cover", detail
        if pin_fail == "band" or (clamp_xy and max(abs(clamp_xy[0]), abs(clamp_xy[1])) > 0.5):
            detail["clamp_budget"] = round(float(self.clamp_max), 1)
            return "band", detail
        if line_cov > 1e-6:
            return "line", detail
        if edge > 1e-6:
            return "coast", detail
        if dodge <= 0.5:
            return "pref", detail
        # A dodge with no obstacle, no line, no coast and no clamp left: the preferred seat was
        # rejected by the band budget (a candidate that needs more than clamp_max), so the seat
        # that survived the spiral is a band decision as well.
        return "band", detail

    def _record(self, tr: _Track, rid: str, req: dict | None, spec: LL.LabelSpec,
                ax: float, ay: float, x: float, y: float, alpha: float, occ: float,
                held: bool, snapped: bool = False, box_occ: float | None = None,
                edge: float = 0.0, leader: dict | None = None,
                why: str = "", why_detail: dict | None = None) -> dict:
        bbox = self._bbox(spec, x, y) if req is not None else tr.last_bbox
        ink = self._ink(spec, x, y) if req is not None else getattr(tr, "last_ink", tr.last_bbox)
        if req is not None:
            tr.last_ink = ink
        in_frac, cap_frac, _ = self._channel_fracs(ink)
        # A held record has no request of its own: reuse the track's last one so the label is
        # drawn with its own kind/font/extra (a number kept for its read time must not come
        # back as a default "count" block at a different size than it was placed at).
        src = req if req is not None else (tr.last_req or {})
        asset_occ = 0.0 if box_occ is None else float(box_occ)
        rec = {
            "id": rid, "text": tr.text, "kind": spec.kind,
            "x": x, "y": y, "alpha": alpha, "bbox": bbox, "ink": list(ink),
            "ax": ax, "ay": ay, "ox": tr.offset[0], "oy": tr.offset[1],
            "cx": tr.last_clamp[0], "cy": tr.last_clamp[1],
            "extra": src.get("extra"), "held": held,
            "font": src.get("font"), "tilt": src.get("tilt"),
            "style_px": src.get("style_px"),
            "asset_occ": round(float(asset_occ), 4),
            "leader": leader,
        }
        self.traces.append({
            "t": round(float(self._t_now), 4),
            "id": rid, "text": tr.text, "kind": spec.kind,
            "ax": round(ax, 3), "ay": round(ay, 3),
            "lx": round(x, 3), "ly": round(y, 3),
            "ox": round(tr.offset[0], 3), "oy": round(tr.offset[1], 3),
            "cx": round(tr.last_clamp[0], 3), "cy": round(tr.last_clamp[1], 3),
            "bbox": list(bbox), "ink": list(ink),
            "alpha": round(float(alpha), 4),
            "in_frac": round(float(in_frac), 4), "cap_frac": round(float(cap_frac), 4),
            "occ": round(float(occ), 4), "asset_occ": round(float(asset_occ), 4),
            "edge": round(float(edge), 4),
            "lead": (round(float(leader["len"]), 1) if leader else 0.0),
            "held": bool(held), "snap": bool(snapped),
            "px": round(float(tr.pref[0]), 3), "py": round(float(tr.pref[1]), 3),
            "tx": round(float(getattr(tr, "to_off", tr.pref)[0]), 3),
            "ty": round(float(getattr(tr, "to_off", tr.pref)[1]), 3),
            "why": str(why or ""),
            "why_detail": (why_detail or {}),
        })
        return rec


# ---------------------------------------------------------------------------
# Region extent: soft wash (via plate tint weight) + outline glow
# ---------------------------------------------------------------------------

def region_weight(tt: float, t0: float, tokens: dict) -> float:
    appear = float(tokens["region"]["appear_s"])
    return SS.exp_out((tt - t0) / max(1e-3, appear), tokens["motion"]["easing_k"]) if tt >= t0 else 0.0


def draw_outline_glow(ov: Image.Image, rings_xy: list[list[tuple[float, float]]],
                      tokens: dict, weight: float) -> None:
    if weight <= 0.02 or not rings_xy:
        return
    rgn = tokens["region"]
    col = rgn["glow_color"]
    alpha = int(col[3] * weight)
    glow_w = float(rgn["glow_width_px"])
    core_w = max(2.0, float(rgn["default_border_px"]) * float(rgn["emphasis_stroke_mult"]) * 0.45)
    # paint on a scratch layer, blur for the soft halo, then composite
    layer = Image.new("RGBA", ov.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for ring in rings_xy:
        if len(ring) < 3:
            continue
        pts = [(float(x), float(y)) for x, y in ring]
        d.line(pts + pts[:1], fill=(col[0], col[1], col[2], alpha), width=int(round(glow_w * 2)))
    layer = layer.filter(ImageFilter.GaussianBlur(radius=2.2))
    d2 = ImageDraw.Draw(layer)
    for ring in rings_xy:
        if len(ring) < 3:
            continue
        pts = [(float(x), float(y)) for x, y in ring]
        d2.line(pts + pts[:1], fill=(255, 252, 245, min(255, alpha + 40)), width=max(2, int(round(core_w))))
    ov.alpha_composite(layer)


# ---------------------------------------------------------------------------
# FX policy: no camera shake
# ---------------------------------------------------------------------------

def camera_shake_offset(tokens: dict) -> tuple[float, float]:
    if tokens["camera"].get("no_shake_on_fx", True) or tokens["fx"].get("explosion_shake") is False:
        return (0.0, 0.0)
    return (0.0, 0.0)


# ---------------------------------------------------------------------------
# Wake gate (module stays; default off)
# ---------------------------------------------------------------------------

def wake_enabled(tokens: dict, length_px: float) -> bool:
    """Wake only at close-zoom / hero scale. Below the token, it stays off."""
    try:
        cap = float(tokens["motion"]["wake_hero_min_px"])
    except (KeyError, TypeError, ValueError):
        cap = 200.0
    return float(length_px) >= cap


# ---------------------------------------------------------------------------
# Height: prop scale + contact shadow (Coggnize depth cue)
# ---------------------------------------------------------------------------

def contact_shadow_offset(tokens: dict, lift_px: float = 0.0) -> tuple[float, float]:
    col = tokens.get("color") or {}
    dx, dy = col.get("shadow_dir") or (2, 3)
    k = float(col.get("height_shadow_scale") or 0.35)
    s = 1.0 + k * (float(lift_px) / 40.0)
    return (float(dx) * s, float(dy) * s)


def draw_contact_shadow(ov: Image.Image, im: Image.Image, x: float, y: float,
                        tokens: dict, lift_px: float = 0.0, alpha: float = 1.0
                        ) -> None:
    """Soft drop shadow under a sprite. Offset grows with lift (height)."""
    if not im or not tokens.get("motion", {}).get("contact_shadow", True):
        return
    col = tokens.get("color") or {}
    sh_a = float(col.get("shadow_alpha") or 0.42) * float(alpha)
    blur = float(col.get("shadow_blur_px") or 4.0)
    ox, oy = contact_shadow_offset(tokens, lift_px)
    mask = im.getchannel("A") if "A" in im.getbands() else None
    if mask is None:
        return
    shad = Image.new("RGBA", im.size, (8, 12, 16, 0))
    shad.putalpha(mask.point(lambda a, sa=sh_a: int(a * sa)))
    if blur > 0:
        shad = shad.filter(ImageFilter.GaussianBlur(radius=blur))
    px = int(round(x - im.width * 0.5 + ox))
    py = int(round(y - im.height * 0.5 + oy))
    ov.alpha_composite(shad, (px, py))


# ---------------------------------------------------------------------------
# Tu-95-style flight: curved path, bank, hero-to-cruise scale, shadow
# ---------------------------------------------------------------------------

@dataclass
class FlightPose:
    xy: tuple[float, float]
    angle: float
    bank_deg: float
    scale: float
    lift_px: float
    shadow_dx: float
    shadow_dy: float
    u: float
    speed_frac: float
    phase: str


class Tu95Motion:
    """Curved path + bank + hero-to-cruise scale for aircraft, missiles, drones.

    Ships keep GGT IdentMotion / GeoPathTraveler — that language is more
    premium for hulls. This module is the Coggnize Tu-95 pass.
    """

    def __init__(self, tokens: dict):
        self.tokens = tokens
        mot = tokens["motion"]
        self.bank_max = float(mot.get("tu95_bank_max_deg") or 18.0)
        self.bulge = float(mot.get("tu95_curve_bulge") or 0.18)
        self.hero = float(mot.get("tu95_hero_scale") or 1.35)
        self.cruise = float(mot.get("tu95_cruise_scale") or 1.0)
        self.hero_s = float(mot.get("tu95_hero_s") or 0.8)
        self.lift0 = float(mot.get("tu95_lift_px") or 28.0)

    def pose(self, t: float, t0: float, t1: float,
             p0: tuple[float, float], p1: tuple[float, float]) -> FlightPose:
        span = max(1e-3, float(t1) - float(t0))
        hold = float(self.tokens["motion"]["ident_hold_s"])
        # Transit first, then ident hold at the target (almost stopped).
        transit = max(0.25, span - hold) if span > hold + 0.2 else max(0.25, span * 0.35)
        u_time = (float(t) - float(t0))
        if u_time <= transit:
            u = max(0.0, min(1.0, u_time / transit))
            phase = "ident" if u_time < self.hero_s else "cruise"
            speed_frac = 1.0
        else:
            u = 1.0
            phase = "ident"
            speed_frac = 0.0
        # quadratic Bezier with a perpendicular bulge
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        cx = (p0[0] + p1[0]) * 0.5 + nx * self.bulge * L
        cy = (p0[1] + p1[1]) * 0.5 + ny * self.bulge * L
        omu = 1.0 - u
        x = omu * omu * p0[0] + 2 * omu * u * cx + u * u * p1[0]
        y = omu * omu * p0[1] + 2 * omu * u * cy + u * u * p1[1]
        tx = 2 * omu * (cx - p0[0]) + 2 * u * (p1[0] - cx)
        ty = 2 * omu * (cy - p0[1]) + 2 * u * (p1[1] - cy)
        ang = math.atan2(ty, tx)
        bank = self.bank_max * math.sin(math.pi * u) * (1.0 if speed_frac else 0.0)
        # hero-to-cruise scale (time-based, not path-u, so a hold stays readable)
        if u_time <= 0:
            scale = self.hero
        elif u_time >= self.hero_s:
            scale = self.cruise
        else:
            k = SS.min_jerk(u_time / self.hero_s)
            scale = self.hero + (self.cruise - self.hero) * k
        lift = self.lift0 * (0.65 + 0.35 * math.sin(math.pi * max(0.0, min(1.0, u))))
        sdx, sdy = contact_shadow_offset(self.tokens, lift)
        return FlightPose(xy=(x, y), angle=ang, bank_deg=bank, scale=scale,
                          lift_px=lift, shadow_dx=sdx, shadow_dy=sdy,
                          u=u, speed_frac=speed_frac, phase=phase)

    def composite(self, ov: Image.Image, im: Image.Image, pose: FlightPose,
                  length_px: float, tokens: dict | None = None,
                  alpha: float = 1.0, nose_deg: float = 0.0,
                  separate: dict | None = None) -> tuple[int, int, int, int]:
        """Resize, rotate to heading, draw height shadow, paste.

        ``nose_deg`` is the sprite's native nose direction (PIL CCW from +X, y-up).
        Supplying it makes a missile whose PNG points left fly nose-first instead of
        keeping the baked orientation. ``separate`` is the learned halo+rim pair that
        keeps a unit from dissolving into a dark sea or a bright desert.
        """
        tokens = tokens or self.tokens
        length_px = max(8.0, float(length_px) * float(pose.scale))
        h = max(6.0, length_px * (im.height / max(1, im.width)))
        spr = im.resize((int(round(length_px)), int(round(h))), Image.Resampling.LANCZOS)
        deg = -math.degrees(pose.angle) - float(nose_deg) + pose.bank_deg * 0.25
        rot = spr.rotate(deg, expand=True, resample=Image.Resampling.BICUBIC)
        if alpha < 1.0:
            a = rot.getchannel("A").point(lambda v, al=alpha: int(v * al))
            rot.putalpha(a)
        x, y = pose.xy
        if separate:
            # height shadow stays; the hull only swaps its flat offset shadow for the
            # halo+rim pair so the unit reads over water and sand alike.
            draw_contact_shadow(ov, rot, x, y, tokens, lift_px=pose.lift_px, alpha=alpha)
            return self._paste_separated(ov, rot, x, y - pose.lift_px, separate)
        # shadow under the rotated sprite
        draw_contact_shadow(ov, rot, x, y, tokens, lift_px=pose.lift_px, alpha=alpha)
        px = int(round(x - rot.width * 0.5))
        py = int(round(y - rot.height * 0.5 - pose.lift_px))
        ov.alpha_composite(rot, (px, py))
        return (px, py, px + rot.width, py + rot.height)

    def _paste_separated(self, ov, rot, x, y, separate: dict):
        """Halo + rim under the sprite (no second shadow; the height shadow is already drawn)."""
        import episode_kit as K
        return K.paste_hull(ov, rot, x, y, separate, shadow=False)


# ---------------------------------------------------------------------------
# Explosion sequence: flash core, shock ring, smoke; no camera shake; 1-3 at once
# ---------------------------------------------------------------------------

class ExplosionSequence:
    """Coggnize Tsar-style sequence on top of the existing FX bank frames."""

    def __init__(self, tokens: dict):
        self.tokens = tokens
        fx = tokens["fx"]
        self.flash_s = float(fx.get("flash_s") or 0.18)
        self.ring_s = float(fx.get("shock_ring_s") or 0.45)
        self.smoke_s = float(fx.get("smoke_s") or 1.8)
        self.max_n = int(fx.get("max_concurrent_explosions") or 3)

    def allow(self, rank: int) -> bool:
        """`rank` 0 is the most recent live explosion."""
        return 0 <= int(rank) < self.max_n

    def draw(self, ov: Image.Image, bank, x: float, y: float, age: float,
             size: str = "medium", rank: int = 0, typography_locked: bool = True
             ) -> list[tuple[int, int, int, int]]:
        """Procedural flash + shock ring, then bank explosion/smoke frames.

        Camera shake is not applied here; camera_shake_offset() stays (0,0)
        when tokens.fx.explosion_shake is false. Typography is not moved.
        """
        del typography_locked  # typography stays locked by not shifting labels
        boxes: list[tuple[int, int, int, int]] = []
        if age < 0:
            return boxes
        pyro = self.allow(rank)
        radius = 90 if size == "small" else 130 if size == "medium" else 170
        if pyro:
            boxes.append(self._flash_and_ring(ov, x, y, age, radius))
            if age >= self.flash_s * 0.5 and bank is not None:
                fx_id = {
                    "small": "fx_explosion_small_docu",
                    "medium": "fx_explosion_medium_docu",
                    "large": "fx_explosion_large_docu",
                }.get(size, "fx_explosion_medium_docu")
                canvas = 150 if size == "small" else 200 if size == "medium" else 260
                try:
                    bank.paste_fx(ov, fx_id, x, y, t_s=max(0.0, age - self.flash_s * 0.5),
                                  canvas_px=canvas, hold_last=True)
                    boxes.append((int(x - canvas / 2), int(y - canvas / 2),
                                  int(x + canvas / 2), int(y + canvas / 2)))
                except Exception:
                    pass
        # smoke can linger a bit longer than the pyro cap (aftermath)
        if age >= self.ring_s * 0.6 and bank is not None:
            smoke_a = 0.88 if pyro else 0.55
            canvas = 210 if pyro else 180
            try:
                bank.paste_fx(ov, "fx_smoke_oil_docu", x, y,
                              t_s=max(0.0, age - self.ring_s * 0.6),
                              canvas_px=canvas, alpha=smoke_a, hold_last=True)
                boxes.append((int(x - canvas / 2), int(y - canvas / 2),
                              int(x + canvas / 2), int(y + canvas / 2)))
            except Exception:
                pass
        return [b for b in boxes if b]

    def _flash_and_ring(self, ov: Image.Image, x: float, y: float,
                        age: float, radius: float) -> tuple[int, int, int, int]:
        layer = Image.new("RGBA", ov.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        if age < self.flash_s:
            u = max(0.0, min(1.0, age / max(1e-3, self.flash_s)))
            a = int(230 * (1.0 - u))
            r = radius * (0.35 + 0.85 * u)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(255, 252, 245, a))
        if age < self.ring_s:
            u = max(0.0, min(1.0, age / max(1e-3, self.ring_s)))
            r = radius * (0.55 + 2.1 * u)
            a = int(210 * (1.0 - u))
            w = max(2, int(round(7 * (1.0 - 0.6 * u))))
            # cream ring, not gold neon
            d.ellipse((x - r, y - r, x + r, y + r), outline=(248, 244, 230, a), width=w)
        ov.alpha_composite(layer)
        pad = int(radius * 3.2)
        return (int(x - pad), int(y - pad), int(x + pad), int(y + pad))


# ---------------------------------------------------------------------------
# Landmark 3D drop + medallion — slots ready, no invented mesh or likeness
# ---------------------------------------------------------------------------

def draw_landmark_3d(ov: Image.Image, bank, asset_id: str | None,
                     x: float, y: float, tokens: dict, *,
                     has_mesh: bool, t_drop: float = 0.0,
                     canvas_px: int = 220) -> bool:
    """Drop a 3D landmark with contact shadow. No-op without a real mesh."""
    if not has_mesh or not asset_id:
        return False
    if not tokens.get("premium", {}).get("landmark_3d_requires_mesh", True):
        # still require a real asset id
        pass
    u = SS.min_jerk(max(0.0, min(1.0, t_drop / 0.45)))
    lift = (1.0 - u) * 48.0
    scale = 0.86 + 0.14 * u
    try:
        # landing shadow first
        # bank.paste does not return the image; draw a token shadow disc
        ox, oy = contact_shadow_offset(tokens, lift)
        disc = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
        ImageDraw.Draw(disc).ellipse((2, 2, 62, 30), fill=(8, 12, 16, int(90 * u)))
        disc = disc.filter(ImageFilter.GaussianBlur(radius=3))
        ov.alpha_composite(disc, (int(x - 32 + ox), int(y - 16 + oy)))
        bank.paste(ov, asset_id, x, y, canvas_px=int(canvas_px * scale), lift_px=lift)
        return True
    except Exception:
        return False


def draw_medallion(ov: Image.Image, portrait_path: str | Path | None,
                   x: float, y: float, tokens: dict, *,
                   licensed: bool, name: str = "",
                   size_px: int = 280) -> bool:
    """Octagon plate + licensed portrait. No-op without a licensed file."""
    if not licensed or not portrait_path:
        return False
    path = Path(portrait_path)
    if not path.is_file():
        return False
    if tokens.get("premium", {}).get("medallion_requires_licensed_person", True) and not licensed:
        return False
    try:
        src = Image.open(path).convert("RGBA")
    except Exception:
        return False
    # plate
    s = int(size_px)
    plate = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(plate)
    m = s * 0.12
    octagon = [
        (s * 0.5, m), (s - m, s * 0.3), (s - m, s * 0.7), (s * 0.5, s - m),
        (m, s * 0.7), (m, s * 0.3),
    ]
    # actually 6 pts; use 8
    k = 0.4142 * (s / 2 - m)
    cx, cy, r = s / 2, s / 2, s / 2 - m
    pts = []
    for i in range(8):
        ang = math.radians(-90 + i * 45)
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(pts, fill=(180, 36, 36, 255), outline=(248, 244, 230, 255))
    # portrait circle-clipped into the plate (real photo only)
    side = int(s * 0.72)
    port = src.resize((side, side), Image.Resampling.LANCZOS)
    ov.alpha_composite(plate, (int(x - s / 2), int(y - s / 2)))
    ov.alpha_composite(port, (int(x - side / 2), int(y - side / 2 - s * 0.04)))
    del name
    return True


# ---------------------------------------------------------------------------
# Ident zoom (camera). Tokens and fire/skip come from learned usage rules.
# ---------------------------------------------------------------------------

@dataclass
class IdentZoomOp:
    beat_id: str
    asset_id: str
    object_type: str
    t0: float          # zoom-in start (line start + learned word offset)
    t_hold0: float
    t_hold1: float
    t1: float          # ease-out end, always <= line end
    line_t0: float
    line_t1: float
    lon: float
    lat: float
    design_px: float
    target_px: float
    factor: float      # target / design
    path: list | None = None
    path_t0: float | None = None
    path_t1: float | None = None


def _repair_short_holds(segs, min_hold: float = 0.6):
    """Steal time from neighbors so hold_read segments stay >= 0.6s.

    Camera QC samples at 0.1s and flags static runs below 0.5s. A 0.5s
    segment can measure as 0.4s on that grid, so keep planned holds at
    0.6s. Very short tail leftovers are merged away if they cannot grow.
    """
    segs = sorted(list(segs), key=lambda s: (s.t0, s.t1, s.reason))
    i = 0
    while i < len(segs):
        s = segs[i]
        dur = float(s.t1) - float(s.t0)
        if s.kind != "hold_read" or dur >= min_hold - 1e-4 or dur <= 1e-4:
            i += 1
            continue
        need = min_hold - dur
        if i > 0 and segs[i - 1].t1 >= s.t0 - 1e-3:
            prev = segs[i - 1]
            steal = min(need, max(0.0, (prev.t1 - prev.t0) - 0.15))
            if steal > 1e-4:
                prev.t1 = prev.t1 - steal
                s.t0 = s.t0 - steal
                dur = s.t1 - s.t0
                need = min_hold - dur
        if need > 1e-4 and i + 1 < len(segs) and segs[i + 1].t0 <= s.t1 + 1e-3:
            nxt = segs[i + 1]
            steal = min(need, max(0.0, (nxt.t1 - nxt.t0) - 0.15))
            if steal > 1e-4:
                nxt.t0 = nxt.t0 + steal
                s.t1 = s.t1 + steal
                dur = s.t1 - s.t0
        if dur < min_hold - 1e-4:
            if i > 0:
                segs[i - 1].t1 = s.t1
                segs.pop(i)
                continue
            if i + 1 < len(segs):
                segs[i + 1].t0 = s.t0
                segs.pop(i)
                continue
        i += 1
    return segs


# Single-token type synonyms. Phrases ("galaxy leader") stay distinctive.
_IDENT_GENERIC_KEYS = {
    "ship", "ships", "vessel", "vessels", "tanker", "tankers", "carrier", "carriers",
    "fleet", "convoy", "boat", "boats", "freighter",
    "missile", "missiles", "rocket", "rockets",
    "drone", "drones",
    "aircraft", "plane", "planes", "bomber", "bombers", "jet", "jets",
    "fighter", "fighters", "airplane", "airplanes",
    "helicopter", "helicopters",
    "tank", "tanks",
    "submarine", "submarines",
}


# Beat tags that make a beat's subject an *attack cluster* rather than one identifiable unit.
_ATTACK_FX_TAGS = {"explosion", "explosions", "missile", "missiles", "drone", "drones",
                   "strike", "strikes", "attack", "bombing", "shelling"}
# Air/FX types that belong to that cluster.
_AIR_TYPES = {"cruise_missile", "ballistic_missile", "drone", "fpv_drone", "fighter",
              "helicopter", "bomber", "unknown_air"}


def _is_air_or_fx_type(typ) -> bool:
    t = str(typ or "").lower()
    if t in _AIR_TYPES:
        return True
    return any(w in t for w in ("missile", "drone", "aircraft", "fighter", "jet", "bomber",
                                "helicopter", "heli", "plane", "uav"))


def _strike_asset_ids(spec: dict) -> set[str]:
    """Assets a beat stages as an attack effect (a `strikes` op's `assets`).

    Reads the staging scene (`strike_assets`, written by episode_render.staging_spec) and
    falls back to the raw spec's ops, so the rule holds whether it is handed the scene or
    the episode yaml.
    """
    out: set[str] = {str(a) for a in (spec.get("strike_assets") or [])}
    for b in (spec.get("beats") or []):
        for op in (b.get("ops") or []):
            if op.get("op") == "strikes":
                out |= {str(a) for a in (op.get("assets") or [])}
    return out


def _ident_key_is_generic(k: str, typ: str | None = None) -> bool:
    k = (k or "").strip().lower()
    if not k or " " in k:
        return False
    typ = (typ or "").strip().lower()
    if typ and k in {typ, typ + "s"}:
        return True
    return k in _IDENT_GENERIC_KEYS


class IdentZoom:
    """Script-timed ident zoom: push in, hold, ease out, using learned tokens."""

    def __init__(self, tokens: dict, usage_rules: dict | None = None):
        self.tokens = tokens
        self.rules = usage_rules if usage_rules is not None else tokens.get("usage_rules") or {}
        self.ops: list[IdentZoomOp] = []

    def _tok(self, name: str, default: float) -> float:
        cam = self.tokens.get("camera") or {}
        iz = (self.rules.get("modules") or {}).get("ident_zoom") or {}
        src = iz.get("tokens") or {}
        if src.get(name) is not None:
            return float(src[name])
        return float(cam.get(name, default))

    def opportunities(self, spec: dict, sel_table: dict | None = None) -> list[IdentZoomOp]:
        import selector as SEL
        table = sel_table if sel_table is not None else SEL.load()
        assets = list(spec.get("assets") or [])
        mentioned: set[str] = set()
        ops: list[IdentZoomOp] = []
        in_s = max(0.25, self._tok("ident_zoom_in_s", 1.0))
        hold_s = max(0.35, self._tok("ident_zoom_hold_s", 0.8))
        out_s = max(0.20, self._tok("ident_zoom_out_s", 0.6))
        word_off = self._tok("ident_zoom_word_offset_s", 0.0)
        # cap zoom-in by learned/plan zoom p90 if present
        zoom_p90 = float((self.tokens.get("camera") or {}).get("zoom_pct_s_p90") or 73.5)
        self.required = []

        for beat in spec.get("beats") or []:
            line = (beat.get("narration") or "")
            line_t0 = float(beat.get("t_start") or 0)
            line_t1 = float(beat.get("t_end") or line_t0 + 1)
            beat_type = beat.get("beat_type") or ""
            tags = list(beat.get("tags") or [])
            # mentions in this line
            first, repeat, hits = [], [], []
            tl = " " + line.lower() + " "
            focus_ids = list(beat.get("focus_assets") or [])
            beat_id = beat.get("beat_id")

            def _key_in_line(k: str) -> bool:
                k = (k or "").strip().lower()
                if not k:
                    return False
                if " " in k:
                    return k in tl
                return bool(__import__("re").search(rf"\b{__import__('re').escape(k)}s?\b", tl))

            for a in assets:
                matched = False
                if a.get("id") in focus_ids or a.get("type") in focus_ids:
                    matched = True
                else:
                    typ = a.get("type") or ""
                    keys = list(a.get("script_keys") or [])
                    if a.get("proper_name"):
                        keys.append(a["proper_name"])
                    distinctive = [k for k in keys if not _ident_key_is_generic(k, typ)]
                    generic = [k for k in keys + [typ] if _ident_key_is_generic(k, typ)]
                    if any(_key_in_line(k) for k in distinctive):
                        matched = True
                    elif any(_key_in_line(k) for k in generic):
                        # generic "ships"/"missiles" attach only to the asset
                        # staged on this beat, not a later cape or named tanker.
                        if a.get("beat_id") == beat_id or (
                            not a.get("beat_id") and not a.get("proper_name")
                        ):
                            matched = True
                if not matched:
                    continue
                typ = a.get("type") or a.get("id") or "object"
                hits.append(a)
                if typ in mentioned:
                    repeat.append(typ)
                else:
                    first.append(typ)
                    mentioned.add(typ)
            ctx = {
                "beat_type": beat_type,
                "first_mentions": first,
                "repeat_mentions": repeat,
                "line": line,
                "focus_assets": list(beat.get("focus_assets") or []),
            }
            flags = {
                "has_mesh": False,
                "licensed": False,
                "has_proper_name": any(bool((a.get("proper_name") or "").strip()) for a in hits),
                "ship_hero_scale": False,
            }
            mods = SEL.select(table, tags, flags=flags, context=ctx, usage_rules=self.rules)
            # Script intro/focus assets always get a zoom; the learned model
            # can also fire ident_zoom on other beats.
            model_fired = SEL.has(mods, "ident_zoom")
            # picks computed below; skip the beat only if neither applies.
            # Every script-intro or focus asset on the beat gets its own zoom.
            # Previous one-pick-per-beat logic dropped e.g. drone when missile
            # shared the line.
            picks = []
            seen_ids: set[str] = set()
            focus_ids = list(beat.get("focus_assets") or [])
            # A projectile staged by a `strikes` op is part of the beat's attack cluster, not a
            # unit the viewer is asked to identify: a hero zoom on one missile hides the raid
            # (user: the beat's subject must carry the shot). Rule is keyed off the spec's ops
            # and tags, so it holds for any new episode.
            fx_ids = _strike_asset_ids(spec)
            attack_beat = bool(set(t.lower() for t in tags) & _ATTACK_FX_TAGS)
            for a in hits:
                if str(a.get("id") or "") in fx_ids:
                    continue
                if attack_beat and _is_air_or_fx_type(a.get("type")):
                    continue
                typ = a.get("type") or a.get("id") or "object"
                aid = str(a.get("id") or "")
                if typ in first or aid in focus_ids or typ in focus_ids:
                    if aid and aid not in seen_ids:
                        reason = "focus" if (aid in focus_ids or typ in focus_ids) else "first_mention"
                        picks.append((a, reason))
                        seen_ids.add(aid)
            if not picks:
                if attack_beat and hits:
                    # The beat's only mentioned objects are its attack FX: the cluster is the
                    # subject, so no hero zoom is mounted at all (a 264 px missile hid the raid).
                    continue
                if not model_fired:
                    continue
                # beat itself is the focus (e.g. strike without parsed keys)
                picks = [({"id": beat.get("beat_id"), "type": "focus", "design_px": 96.0}, "focus")]

            def _mention_pos(asset: dict) -> int:
                tl = line.lower()
                best = 10 ** 9
                keys = [asset.get("type") or ""] + list(asset.get("script_keys") or [])
                if asset.get("proper_name"):
                    keys.append(asset["proper_name"])
                for k in keys:
                    k = (k or "").strip().lower()
                    if not k:
                        continue
                    i = tl.find(k)
                    if i >= 0:
                        best = min(best, i)
                return best

            picks.sort(key=lambda pr: _mention_pos(pr[0]))

            def _factor_and_target(design: float) -> tuple[float, float]:
                iz_tok = ((self.rules.get("modules") or {}).get("ident_zoom") or {}).get("tokens") or {}
                cam = self.tokens.get("camera") or {}
                size_driven = bool(iz_tok.get("ident_zoom_size_driven")
                                   or cam.get("ident_zoom_size_driven"))
                src = iz_tok.get("ident_zoom_target_source") or cam.get("ident_zoom_target_source")
                target = iz_tok.get("ident_zoom_target_px")
                if target is None:
                    target = cam.get("ident_zoom_target_px")
                # Peak-icon measurements (trusted 80-480px @1080) drive on-screen size.
                if (size_driven or src == "peak_icon") and target and 80.0 <= float(target) <= 480.0:
                    target_px = float(target)
                    factor = max(1.2, min(5.0, target_px / max(16.0, design)))
                    return factor, target_px
                mag = iz_tok.get("ident_zoom_magnitude")
                if mag is None:
                    mag = cam.get("ident_zoom_factor")
                if mag is not None and float(mag) >= 1.05:
                    factor = max(1.15, float(mag))
                    return factor, design * factor
                target_px = max(40.0, self._tok("ident_zoom_target_px", 180.0))
                factor = max(1.05, target_px / max(16.0, design))
                return factor, target_px

            t_cursor = line_t0 + max(0.0, word_off)
            remaining = len(picks)
            for pick, reason in picks:
                self.required.append({
                    "asset_id": str(pick.get("id") or ""),
                    "beat_id": str(beat.get("beat_id") or ""),
                    "reason": reason,
                })
                lonlat = pick.get("lonlat")
                if not lonlat:
                    bb = beat.get("focus_bbox") or beat.get("settle_bbox")
                    if bb and len(bb) >= 4:
                        lonlat = ((bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2)
                if not lonlat:
                    continue
                design = float(pick.get("design_px") or 96.0)
                factor, target_px = _factor_and_target(design)
                # keep zoom-in rate under the camera p90 cap
                need = (factor - 1.0) * 100.0 / max(8.0, zoom_p90)
                use_in = max(in_s, need)
                # Ident hold must stay inside the learned GGT window (0.8-1.2 s). The old
                # line-budget arithmetic pressed it to 0.5-0.6 s, which is why the new render
                # measured 0.5 s holds against v8c's 0.8-1.2 s (request G-IDENT-HOLD).
                bounds = (self.tokens.get("motion") or {}).get("ident_hold_s_bounds") or [0.8, 1.2]
                hold_lo, hold_hi = float(bounds[0]), float(bounds[1])
                hold_target = max(hold_lo, min(hold_hi, hold_s))
                overflow = float((self.tokens.get("typography") or {}).get("ident_hold_overflow_s") or 0.0)
                eff_end = line_t1 + overflow
                budget = max(0.4, eff_end - t_cursor) / max(1, remaining)
                use_hold, use_out = hold_target, out_s
                if use_in + use_hold + use_out > budget:
                    # shrink the ease first, then the hold, but never below the GGT floor
                    use_out = max(0.15, min(use_out, budget - use_in - use_hold))
                    if use_in + use_hold + use_out > budget:
                        use_in = max(0.45, budget - use_hold - use_out)
                    if use_in + use_hold + use_out > budget:
                        use_hold = max(hold_lo, budget - use_in - use_out)
                t0 = float(t_cursor)
                t_hold0 = t0 + use_in
                t_hold1 = t_hold0 + use_hold
                t1 = min(eff_end, t_hold1 + use_out)
                # If the line budget shortened in_s, cap the factor so the
                # zoom-in rate stays under p90; never drop below a readable floor.
                max_f = 1.0 + max(0.15, use_in) * max(8.0, zoom_p90) / 100.0
                if factor > max_f:
                    factor = max(1.2, min(factor, max_f))
                    target_px = design * factor
                path = pick.get("path") or None
                path_t0 = pick.get("path_t0")
                path_t1 = pick.get("path_t1")
                if path and path_t0 is None:
                    path_t0, path_t1 = line_t0, line_t1
                ops.append(IdentZoomOp(
                    beat_id=str(beat.get("beat_id") or ""),
                    asset_id=str(pick.get("id") or ""),
                    object_type=str(pick.get("type") or "focus"),
                    t0=float(t0), t_hold0=float(t_hold0), t_hold1=float(t_hold1),
                    t1=float(t1), line_t0=float(line_t0), line_t1=float(line_t1),
                    lon=float(lonlat[0]), lat=float(lonlat[1]),
                    design_px=design, target_px=float(target_px), factor=float(factor),
                    path=list(path) if path else None,
                    path_t0=None if path_t0 is None else float(path_t0),
                    path_t1=None if path_t1 is None else float(path_t1),
                ))
                t_cursor = t1
                remaining -= 1
        self.ops = ops
        return ops

    def overlay(self, plan, spec: dict, sel_table: dict | None = None):
        """Splice ident-zoom segments into an EventCameraPlan. Returns the plan."""
        import camera_planner as CP
        if not self.ops:
            self.opportunities(spec, sel_table)
        if not self.ops or not getattr(plan, "segments", None):
            return plan

        def state_at(t: float):
            lon, lat, span_deg, _ = plan.evaluate(t)
            return (CP.lon_to_merc_x(lon), CP.lat_to_merc_y(lat), float(span_deg) / 360.0)

        def _pos_at(op: IdentZoomOp, t: float):
            path = op.path or []
            if len(path) >= 1 and op.path_t0 is not None and op.path_t1 is not None:
                span_s = max(1e-3, float(op.path_t1) - float(op.path_t0))
                u = max(0.0, min(1.0, (t - float(op.path_t0)) / span_s))
                pts = [(float(p[0]), float(p[1])) for p in path]
                lon, lat = interp_idx(pts, u * max(0.0, len(pts) - 1))
                return lon, lat
            return op.lon, op.lat

        def target_state(op: IdentZoomOp, cur, t: float):
            span = max(1e-4, cur[2] / max(1.05, op.factor))
            span_my = span / (1080.0 / 1920.0)
            lon, lat = _pos_at(op, t)
            mx = CP.lon_to_merc_x(lon)
            my = CP.lat_to_merc_y(lat) + (0.5 - 0.40) * span_my
            return (mx, my, span)

        segs = list(plan.segments)
        for op in self.ops:
            cur = state_at(op.t0)
            tgt0 = target_state(op, cur, op.t_hold0)
            tgt1 = target_state(op, cur, op.t_hold1)
            after = state_at(op.t1)
            new: list = []
            for s in segs:
                if s.t1 <= op.t0 + 1e-4 or s.t0 >= op.t1 - 1e-4:
                    new.append(s)
                    continue
                # piece before the zoom
                if s.t0 < op.t0 - 1e-4:
                    pre = CP.Segment(t0=s.t0, t1=op.t0, kind=s.kind, state_a=s.state_a,
                                     state_b=state_at(op.t0), waypoints=s.waypoints,
                                     span_mx_start=s.span_mx_start, span_mx_end=s.span_mx_end,
                                     reason=s.reason)
                    new.append(pre)
                # piece after the zoom
                if s.t1 > op.t1 + 1e-4:
                    post = CP.Segment(t0=op.t1, t1=s.t1, kind=s.kind, state_a=after,
                                      state_b=s.state_b, waypoints=s.waypoints,
                                      span_mx_start=s.span_mx_start, span_mx_end=s.span_mx_end,
                                      reason=s.reason)
                    new.append(post)
            new.append(CP.Segment(t0=op.t0, t1=op.t_hold0, kind="transition",
                                  state_a=cur, state_b=tgt0,
                                  reason=f"{op.beat_id}:ident_zoom_in:{op.asset_id}"))
            # Track the object during the hold at constant tight span. A short
            # follow still reads as a hold when pan stays under the QC cap.
            hold_kind = "hold_read" if (abs(tgt1[0]-tgt0[0]) < 1e-6 and abs(tgt1[1]-tgt0[1]) < 1e-6) else "transition"
            new.append(CP.Segment(t0=op.t_hold0, t1=op.t_hold1, kind=hold_kind,
                                  state_a=tgt0, state_b=tgt1,
                                  reason=f"{op.beat_id}:ident_zoom_hold:{op.asset_id}"))
            new.append(CP.Segment(t0=op.t_hold1, t1=op.t1, kind="transition",
                                  state_a=tgt1, state_b=after,
                                  reason=f"{op.beat_id}:ident_zoom_out:{op.asset_id}"))
            segs = sorted(new, key=lambda s: (s.t0, s.t1, s.reason))
        plan.segments = _repair_short_holds(segs, min_hold=0.6)
        return plan

    def op_at(self, t: float) -> IdentZoomOp | None:
        for op in self.ops:
            if op.t0 - 1e-4 <= t <= op.t1 + 1e-4:
                return op
        return None

    def covers(self, asset_id: str, t: float) -> bool:
        """True when this asset should stay visible for an ident-zoom hold."""
        aid = str(asset_id or "")
        for op in self.ops:
            if op.asset_id == aid and op.t0 - 1e-3 <= t <= op.t1 + 1e-3:
                return True
        return False

    def size_px(self, t: float, design_px: float, aid: str | None = None) -> float:
        """On-screen size: grows to target_px during the ident zoom, else design.

        Only the *identified* unit grows. A hull that merely shares the shot used to be
        scaled by the same camera factor (galaxy_tanker ident 2.13x put the neighbouring
        container at 230 px), which is how every hull in a hero shot ended up oversized.
        The reference holds its other units at the learned icon size across 5-40 deg spans
        (``visibility.zoom`` constant-icon mode), so an unidentified asset keeps its design
        size here unless the caller has no asset id (legacy call).
        """
        op = self.op_at(t)
        if op is None:
            return float(design_px)
        if aid is not None and str(aid) != str(op.asset_id):
            return float(design_px)
        tgt = op.target_px if abs(design_px - op.design_px) < 1.0 or design_px <= 0 else design_px * op.factor
        if t <= op.t_hold0:
            u = 0.0 if op.t_hold0 <= op.t0 else (t - op.t0) / (op.t_hold0 - op.t0)
            u = 0.5 * (1.0 - __import__("math").cos(__import__("math").pi * max(0.0, min(1.0, u))))
            return float(design_px + (tgt - design_px) * u)
        if t <= op.t_hold1:
            return float(tgt)
        u = 0.0 if op.t1 <= op.t_hold1 else (t - op.t_hold1) / (op.t1 - op.t_hold1)
        u = 0.5 * (1.0 - __import__("math").cos(__import__("math").pi * max(0.0, min(1.0, u))))
        return float(tgt + (design_px - tgt) * u)

    def sidecar(self) -> dict:
        return {
            "schema": "flipcut.ident_zoom_sidecar/1.0",
            "n": len(self.ops),
            "required": list(getattr(self, "required", [])),
            "ops": [
                {
                    "beat_id": o.beat_id, "asset_id": o.asset_id, "object_type": o.object_type,
                    "t0": round(o.t0, 3), "t_hold0": round(o.t_hold0, 3),
                    "t_hold1": round(o.t_hold1, 3), "t1": round(o.t1, 3),
                    "line_t0": round(o.line_t0, 3), "line_t1": round(o.line_t1, 3),
                    "lon": o.lon, "lat": o.lat, "design_px": o.design_px,
                    "target_px": o.target_px, "factor": round(o.factor, 3),
                    "tracks": bool(o.path),
                }
                for o in self.ops
            ],
        }
