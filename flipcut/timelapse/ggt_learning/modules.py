"""Render modules that read only style_system tokens + the current-frame transform."""
from __future__ import annotations

import math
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
    """Visible map area (exclude tight caption/top bands)."""
    return (-margin) < x < (w + margin) and 64 < y < (h * 0.74 + margin)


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
