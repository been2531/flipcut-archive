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
    """Off-screen: approach at cruise cap. First on-screen: ident hold, then cruise."""

    def __init__(self, tokens: dict):
        mot = tokens["motion"]
        self.hold = float(mot["ident_hold_s"])
        self.ident_cap = float(mot["ident_speed_max_px_s"])
        self.cruise_cap = float(mot["asset_speed_px_s_p90"])
        self.state: dict[str, dict] = {}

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

    def motion_trace(self, t: float, sid: str) -> dict:
        return {
            "t": round(float(t), 4), "id": sid,
            "x": self.xy[0], "y": self.xy[1],
            "speed_px_s": round(self.cap, 2),
            "intrinsic_px_s": round(self.cap, 2),
            "phase": self.phase, "visible": bool(self.visible),
        }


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

    def step(self, sid: str, geo_pts: list[tuple[float, float]], scr_fn,
             t: float, s_max: float, vis_margin: float = 8.0) -> TravelFrame:
        s = self.s.get(sid, 0.0)
        xy0 = scr_fn(interp_idx(geo_pts, s))
        vis0 = in_frame(xy0[0], xy0[1], margin=vis_margin)
        cap, phase = self.ident.cap_for(sid, t, vis0)
        s, xy = step_path_idx(geo_pts, s, scr_fn, cap / self.fps, float(s_max))
        self.s[sid] = s
        self.xy[sid] = xy
        vis = in_frame(xy[0], xy[1], margin=vis_margin)
        if vis and phase == "approach":
            # Hull crossed the frame this step: start ident on this frame.
            cap, phase = self.ident.cap_for(sid, t, True)
        s_tan = min(s + 0.4, float(s_max))
        p0 = scr_fn(interp_idx(geo_pts, max(0.0, s - 0.2)))
        p1 = scr_fn(interp_idx(geo_pts, s_tan))
        if math.hypot(p1[0] - p0[0], p1[1] - p0[1]) > 1e-3:
            ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        else:
            ang = self.ang.get(sid, 0.0)
        self.ang[sid] = ang
        t_on = self.ident.state.get(sid, {}).get("t_on")
        return TravelFrame(xy=xy, angle=ang, cap=cap, phase=phase,
                           visible=bool(vis), s=s, t_on=t_on)


class IdentCallouts:
    """First-appearance typography: one key per asset, hold + fade, on-screen only."""

    def __init__(self, tokens: dict):
        self.tokens = tokens
        self.done: dict[str, float] = {}

    def scale_mul(self, kind: str, first_t: float) -> float:
        # GGT: no sprite scale-pop; the camera zoom does the work.
        return 1.0 if self.tokens["motion"].get("no_sprite_scale_pop", True) else 1.0

    def request(self, kind: str, x: float, y: float, tag: str,
                first_t: float, t: float, follow_id: str | None = None) -> dict | None:
        typ = self.tokens["typography"]
        margin = float(typ.get("callout_on_screen_margin", 24.0))
        dy = float(typ.get("callout_dy", -60.0))
        # Do not arm the hold clock while the asset is still off the short.
        if not in_frame(x, y, margin=margin):
            return None
        key = follow_id or kind
        self.done.setdefault(key, first_t)
        first_t = self.done[key]
        age = t - first_t
        hold = float(self.tokens["motion"]["ident_hold_s"]) + 0.2
        fade = float(typ["exit_fade_s"])
        if 0 <= age <= hold + fade:
            return {
                "id": follow_id or f"callout:{kind}",
                "text": tag, "ax": float(x), "ay": float(y),
                "pref_dx": 0.0, "pref_dy": dy,
                "kind": "callout", "follow": True,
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


class LabelSmoother:
    """Anchor labels to the current-frame asset (or geo) position.

    Collision avoidance never snaps: it eases the offset over hop_s with
    hysteresis so a one-frame overlap does not jump the tag.
    """

    def __init__(self, tokens: dict):
        self.t = tokens
        typ = tokens["typography"]
        self.hop_s = float(typ["collision_hop_s"])
        self.hyst_px = float(typ["collision_hysteresis_px"])
        self.appear_s = float(typ["appear_fade_s"])
        self.k = float(tokens["motion"]["easing_k"])
        self.tracks: dict[str, _Track] = {}
        self.traces: list[dict] = []

    def reset_unused(self, live_ids: set[str]) -> None:
        for kid in list(self.tracks):
            if kid not in live_ids:
                del self.tracks[kid]

    def place(self, tt: float, requests: list[dict],
              asset_boxes: list[tuple[int, int, int, int]]) -> list[dict]:
        """requests: {id, text, ax, ay, kind, pref_dx, pref_dy, follow, font, extra}

        ax, ay must already be the *current frame* screen position of the
        asset or geo anchor. Returns draw records with sub-pixel xy + alpha.
        """
        typ = self.t["typography"]
        # first pass: desired boxes from current offsets (or preferred)
        specs: list[LL.LabelSpec] = []
        ids: list[str] = []
        live: set[str] = set()
        for req in requests:
            rid = req["id"]
            live.add(rid)
            tw, th = LL.text_size(req["text"], req["font"])
            pref = (float(req.get("pref_dx") or 0), float(req.get("pref_dy") or 0))
            tr = self.tracks.get(rid)
            if tr is None:
                tr = _Track(offset=pref, from_off=pref, to_off=pref,
                            appear_t0=tt, last_asset=(req["ax"], req["ay"]),
                            kind=req.get("kind") or "place", text=req["text"])
                self.tracks[rid] = tr
            # hop in progress?
            off = tr.offset
            if tr.hop_t0 is not None:
                u = SS.min_jerk((tt - tr.hop_t0) / max(1e-3, self.hop_s))
                off = (tr.from_off[0] + (tr.to_off[0] - tr.from_off[0]) * u,
                       tr.from_off[1] + (tr.to_off[1] - tr.from_off[1]) * u)
                if u >= 1.0:
                    off = tr.to_off
                    tr.hop_t0 = None
                tr.offset = off
            ax, ay = float(req["ax"]), float(req["ay"])
            specs.append(LL.LabelSpec(req["text"], ax + off[0], ay + off[1],
                                      tw, th, kind=req.get("kind") or "place"))
            ids.append(rid)
        self.reset_unused(live)
        placed = LL.place_all(specs, asset_boxes) if specs else []

        out = []
        reserved = list(asset_boxes or [])
        for req, spec, pl, rid in zip(requests, specs, placed, ids):
            tr = self.tracks[rid]
            ax, ay = float(req["ax"]), float(req["ay"])
            follow = bool(req.get("follow", True))
            proposed_off = (pl.x - ax, pl.y - ay)
            cur = tr.offset
            jump = math.hypot(proposed_off[0] - cur[0], proposed_off[1] - cur[1])
            # Only hop for a real on-screen collision. Never chase place_all's
            # safe-band clamp when the anchor itself is off-screen (that was
            # the v6/v7 "text jump" — 200-600px offsets in one hop).
            cur_box = LL._box_at(spec, int(round(ax + cur[0])), int(round(ay + cur[1])))
            occ = LL.occluded_frac(cur_box, reserved)
            anchor_vis = on_screen(ax, ay)
            if jump > self.hyst_px and occ > 0.08 and anchor_vis and tr.hop_t0 is None:
                # cap a single hop so we cannot slide halfway across the frame
                hop = min(jump, 80.0)
                s = hop / jump
                tr.from_off = cur
                tr.to_off = (cur[0] + (proposed_off[0] - cur[0]) * s,
                             cur[1] + (proposed_off[1] - cur[1]) * s)
                tr.hop_t0 = tt
            # current (possibly mid-hop) offset
            off = tr.offset
            if tr.hop_t0 is not None:
                u = SS.min_jerk((tt - tr.hop_t0) / max(1e-3, self.hop_s))
                off = (tr.from_off[0] + (tr.to_off[0] - tr.from_off[0]) * u,
                       tr.from_off[1] + (tr.to_off[1] - tr.from_off[1]) * u)
                if u >= 1.0:
                    off, tr.hop_t0 = tr.to_off, None
                tr.offset = off
            x, y = ax + off[0], ay + off[1]
            tw, th = spec.width, spec.height
            # bbox is x0,y0,x1,y1 (same as label_layout)
            bbox = (int(round(x - tw / 2)), int(round(y - th / 2)),
                    int(round(x + tw / 2)), int(round(y + th / 2)))
            reserved.append(bbox)
            tr.last_asset = (ax, ay)
            tr.last_bbox = bbox
            fade = min(1.0, (tt - tr.appear_t0) / max(1e-3, self.appear_s))
            rec = {
                "id": rid, "text": req["text"], "kind": spec.kind,
                "x": x, "y": y, "alpha": fade, "bbox": bbox,
                "ax": ax, "ay": ay, "ox": off[0], "oy": off[1],
                "extra": req.get("extra"),
            }
            out.append(rec)
            self.traces.append({
                "t": round(tt, 4), "id": rid, "text": req["text"], "kind": spec.kind,
                "ax": round(ax, 3), "ay": round(ay, 3),
                "lx": round(x, 3), "ly": round(y, 3),
                "ox": round(off[0], 3), "oy": round(off[1], 3),
                "bbox": list(bbox),
            })
        return out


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
                  alpha: float = 1.0) -> tuple[int, int, int, int]:
        """Resize, rotate to heading, draw height shadow, paste."""
        tokens = tokens or self.tokens
        length_px = max(8.0, float(length_px) * float(pose.scale))
        h = max(6.0, length_px * (im.height / max(1, im.width)))
        spr = im.resize((int(round(length_px)), int(round(h))), Image.Resampling.LANCZOS)
        deg = -math.degrees(pose.angle) + pose.bank_deg * 0.25
        rot = spr.rotate(deg, expand=True, resample=Image.Resampling.BICUBIC)
        if alpha < 1.0:
            a = rot.getchannel("A").point(lambda v, al=alpha: int(v * al))
            rot.putalpha(a)
        x, y = pose.xy
        # shadow under the rotated sprite
        draw_contact_shadow(ov, rot, x, y, tokens, lift_px=pose.lift_px, alpha=alpha)
        px = int(round(x - rot.width * 0.5))
        py = int(round(y - rot.height * 0.5 - pose.lift_px))
        ov.alpha_composite(rot, (px, py))
        return (px, py, px + rot.width, py + rot.height)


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
