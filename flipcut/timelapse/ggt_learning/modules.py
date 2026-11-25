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
                u = SS.exp_out((tt - tr.hop_t0) / max(1e-3, self.hop_s), self.k)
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
            # hysteresis: keep the locked offset unless the proposed slot is
            # clearly better *and* the current box is actually colliding.
            if follow and jump > self.hyst_px:
                cur_box = LL._box_at(spec, int(round(ax + cur[0])), int(round(ay + cur[1])))
                occ = LL.occluded_frac(cur_box, reserved)
                if occ > 0.08 or not LL._in_safe(cur_box, spec.kind):
                    if tr.hop_t0 is None:
                        tr.from_off = cur
                        tr.to_off = proposed_off
                        tr.hop_t0 = tt
            elif not follow and jump > self.hyst_px:
                if tr.hop_t0 is None:
                    tr.from_off = cur
                    tr.to_off = proposed_off
                    tr.hop_t0 = tt
            # current (possibly mid-hop) offset
            off = tr.offset
            if tr.hop_t0 is not None:
                u = SS.exp_out((tt - tr.hop_t0) / max(1e-3, self.hop_s), self.k)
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
