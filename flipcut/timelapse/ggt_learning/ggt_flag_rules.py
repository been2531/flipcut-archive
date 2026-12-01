#!/usr/bin/env python3
"""Flag representation: the branching rule and its looks as shared parts.

A place is identified three ways, and which one is used is a *rule*, not a taste of the
frame's author (``flag_representation_rules.json`` is the single source):

  * a playlist the corpus measured WITHOUT flags (``modern_geo``) gets no flag at all: the
    country is named on/near its land and may take the ordinary ink fill; the size rule below
    is not consulted (``genre_gate`` -> ``mode='none'``, ``genre_omits_flags``).
  * ``territory_flag_fill``  - the country polygon is filled with its own flag, blended with
    the plate's relief, ringed with a cream rim and named on the territory. Used when the
    episode is naming the country itself and its smallest on-screen appearance is still big
    enough that the pattern AND the name read.
  * ``floating_flag_card``   - the flat flag badge over a dark name plate on a stem
    (``ggt_level.flag_badge``; GeoGlobeTales grammar: a rectangular flag above a dark name
    plate - a planted 3D tack is explicitly not observed in the reference corpus). Used when
    the episode names the country but it is a micro territory (too small at its most
    zoomed-out appearance) or a remote power acting from outside the frame.
  * ``hatch_fill``           - 45-degree diagonal hatch over a *state*, not a country: an
    occupied / controlled pocket, a disputed or blockaded water, a threat range. Never laid
    over a country's flag fill - the beat uses one of the two, not both on one polygon.

Episode consistency (user, 2026-12-01): a country keeps ONE form from the first frame to the
last. The mode is pinned from the country's *smallest* appearance in the episode (its most
zoomed-out frame), so a zoom in or out can never swap a card for a fill mid-shot.

Everything here takes screen pixels in the 1080x1920 frame or a country name; the caller
supplies the polygon (already projected with the frame's own ``scr``) so the fill is
registered with the plate and the border hairlines.
"""
from __future__ import annotations

import functools
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import ggt_level as GL

HERE = Path(__file__).resolve().parent
RULE_PATH = HERE / "flag_representation_rules.json"
FLAGS3D = GL.FLAGS3D
W, H = 1080, 1920
CREAM = GL.CREAM


# ---------------------------------------------------------------- the rule
@functools.lru_cache(maxsize=1)
def rule() -> dict:
    """The committed rule document (thresholds, modes, measurements)."""
    return json.loads(RULE_PATH.read_text())


def genre_gate(playlist: str | None) -> dict:
    """Does this episode's playlist use flags at all, per the measured corpus?

    The size rule only chooses BETWEEN a territory fill and a badge; it cannot say that a
    playlist uses no flag at all. That is a separate, measured fact and `flag_representation_
    rules.json` -> ``genre_gate`` carries it: ``ggt_flag_callout_visual.json`` measured the GGT
    corpus as ``modern_geo_route`` = "country names sit on or near the land ... No flag, no 3D
    tack" and ``red_sea_v5_policy.flags`` = "omit entirely", while historical_war uses both a
    flag-striped country fill and a flag badge + name plate. An episode outside those two
    playlists is unmeasured, and an unmeasured genre does not get an invented flag.
    """
    g = rule().get("genre_gate") or {}
    pl = str(playlist or "").strip()
    playlists = g.get("playlists") or {}
    rec = dict(playlists.get(pl) or g.get("default") or {"flags": "omit",
                                                       "reason": "genre_unmeasured_omits_flags"})
    return rec | {"playlist": pl, "matched": pl in playlists}


def flags_allowed(playlist: str | None) -> bool:
    """True only when the playlist's reference corpus is measured to draw flags."""
    return str(genre_gate(playlist).get("flags")) == "allow"


def thresholds() -> tuple[float, float]:
    t = rule()["thresholds"]
    return float(t["area_min_px2"]), float(t["min_side_px"])


def episode_thresholds() -> tuple[float, float]:
    """The consistency floor: a country must clear this at its most zoomed-out frame."""
    e = rule().get("episode") or {}
    return float(e.get("area_min_px2", 30000)), float(e.get("min_side_px", 150))


def measure(scr_polys, frame: tuple[int, int] = (W, H)) -> dict:
    """Projected footprint of one country: filled area and the shortest bbox side, in px."""
    w, h = frame
    mask = np.zeros((h, w), np.uint8)
    for ring in scr_polys:
        pts = np.asarray([[float(x), float(y)] for x, y in ring], np.float32)
        if len(pts) >= 3:
            cv2.fillPoly(mask, [np.round(pts).astype(np.int32)], 255)
    area = int(np.count_nonzero(mask))
    ys, xs = np.nonzero(mask)
    if area == 0 or len(xs) == 0:
        return {"area_px2": 0, "bbox_px": [0, 0], "min_side_px": 0}
    bw, bh = int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
    return {"area_px2": area, "bbox_px": [bw, bh], "min_side_px": min(bw, bh)}


def decide_episode(measures: list[dict], remote: bool = False, playlist: str | None = None,
                   subject: bool = False) -> dict:
    """Pin one country's mode for the whole episode from its most zoomed-out appearance.

    Two gates, in this order: the playlist's own measured flag usage (``genre_gate``) and then
    the size rule. A playlist the corpus measured without flags returns ``mode='none'`` whatever
    the country's size - the episode names the country instead (user, 2026-12-01: modern_geo
    실측은 "flags: omit entirely").

    ``measures`` is every frame the country is the flag subject (its polygons projected by
    that frame's own camera). The episode uses the *smallest* footprint: a country that is
    big in a close-up but 40 px wide in the wide shot would otherwise change from a flag
    fill to a card (or back) as the camera moves, which reads as a glitch (user, 2026-12-01).

    ``subject`` marks the episode's own subject country: inside a flag playlist it is filled
    even in the wide opening - the min-area rule keeps a zoom from swapping a card for a fill,
    but the country the narration is about must not become a badge because the establishing
    shot makes it small for one second.
    """
    gate = genre_gate(playlist)
    if str(gate.get("flags")) != "allow":
        rows = [m for m in measures if m]
        worst = min(rows, key=lambda m: (int(m.get("area_px2") or 0),
                                         int(m.get("min_side_px") or 0))) if rows else {}
        return {"mode": "none", "reason": str(gate.get("reason") or "genre_omits_flags"),
                "genre": gate.get("playlist"), "genre_matched": gate.get("matched"),
                "frames": len(rows), "area_px2": int(worst.get("area_px2") or 0),
                "min_side_px": int(worst.get("min_side_px") or 0),
                "evidence": gate.get("evidence") or []}
    area_min, side_min = episode_thresholds()
    rows = [m for m in measures if m]
    if not rows:
        return {"mode": "floating_flag_card", "reason": "not_on_screen", "frames": 0,
                "area_px2": 0, "min_side_px": 0, "genre": gate.get("playlist")}
    worst = min(rows, key=lambda m: (int(m.get("area_px2") or 0), int(m.get("min_side_px") or 0)))
    area, side = int(worst.get("area_px2") or 0), int(worst.get("min_side_px") or 0)
    rec = {"frames": len(rows), "area_px2": area, "min_side_px": side,
           "episode_area_min_px2": int(area_min), "episode_min_side_px": int(side_min),
           "genre": gate.get("playlist")}
    if remote:
        return rec | {"mode": "floating_flag_card", "reason": "remote_power_out_of_view"}
    if subject:
        return rec | {"mode": "territory_flag_fill", "reason": "episode_subject_country"}
    if area < area_min:
        return rec | {"mode": "floating_flag_card", "reason": "micro_territory_area",
                      "failed": f"smallest area {area} < {int(area_min)}"}
    if side < side_min:
        return rec | {"mode": "floating_flag_card", "reason": "micro_territory_side",
                      "failed": f"smallest min_side {side} < {int(side_min)}"}
    return rec | {"mode": "territory_flag_fill", "reason": "visible_in_every_frame"}


def decide(meas: dict, remote: bool = False, playlist: str | None = None,
           subject: bool = False) -> dict:
    """Single-frame decision (kept for a one-shot op and the rule's own unit tests)."""
    gate = genre_gate(playlist)
    if str(gate.get("flags")) != "allow":
        return {"mode": "none", "reason": str(gate.get("reason") or "genre_omits_flags"),
                "genre": gate.get("playlist"), "genre_matched": gate.get("matched"),
                "area_px2": int((meas or {}).get("area_px2") or 0),
                "min_side_px": int((meas or {}).get("min_side_px") or 0),
                "evidence": gate.get("evidence") or []}
    area_min, side_min = thresholds()
    area, side = int(meas.get("area_px2") or 0), int(meas.get("min_side_px") or 0)
    if remote:
        return {"mode": "floating_flag_card", "reason": "remote_power_out_of_view",
                "area_px2": area, "min_side_px": side}
    if subject:
        return {"mode": "territory_flag_fill", "reason": "episode_subject_country",
                "area_px2": area, "min_side_px": side}
    if area < area_min:
        return {"mode": "floating_flag_card", "reason": "micro_territory_area",
                "area_px2": area, "min_side_px": side,
                "failed": f"area {area} < {int(area_min)}"}
    if side < side_min:
        return {"mode": "floating_flag_card", "reason": "micro_territory_side",
                "area_px2": area, "min_side_px": side,
                "failed": f"min_side {side} < {int(side_min)}"}
    return {"mode": "territory_flag_fill", "reason": "visible_territory",
            "area_px2": area, "min_side_px": side}


# ---------------------------------------------------------------- flag texture
@functools.lru_cache(maxsize=64)
def flag_texture(code: str) -> Image.Image | None:
    """The flag as a flat-ish cloth: the committed 3D flag, cropped off its edge highlight.

    The bank asset (``ggt_template/assets/flags3d/<CC>.png``) is already a waving cloth with no
    card, so a small inset is all that is needed to lose the rim highlight that would otherwise
    read as a border inside the territory.
    """
    p = FLAGS3D / f"{str(code).upper()}.png"
    if not p.is_file():
        return None
    im = Image.open(p).convert("RGBA")
    ix, iy = int(im.width * 0.035), int(im.height * 0.045)
    return im.crop((ix, iy, im.width - ix, im.height - iy))


def _cover(tex: Image.Image, w: int, h: int) -> np.ndarray:
    """Scale-to-cover then centre crop, so the flag keeps its aspect at any territory shape."""
    w, h = max(1, int(w)), max(1, int(h))
    s = max(w / tex.width, h / tex.height)
    rw, rh = max(w, int(round(tex.width * s))), max(h, int(round(tex.height * s)))
    im = tex.resize((rw, rh), Image.LANCZOS)
    x0, y0 = (rw - w) // 2, (rh - h) // 2
    rgb = np.asarray(im.convert("RGB"))[y0:y0 + h, x0:x0 + w]
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def _tile(tex: Image.Image, w: int, h: int, tile_w: float, mirror: bool = True) -> np.ndarray:
    """A cushion of the flag at its own aspect, repeated (mirrored, so no seam) to fill the bbox.

    A single flag stretched over a whole country turns its three bands into three colour
    fields; at a fixed cloth size the bands repeat and the eye reads a flag *pattern*.
    """
    w, h = max(1, int(w)), max(1, int(h))
    tw = max(48, int(tile_w))
    th = max(24, int(round(tw * tex.height / tex.width)))
    t = np.asarray(tex.convert("RGB").resize((tw, th), Image.LANCZOS))
    rows = int(np.ceil(h / th)) + 1
    cols = int(np.ceil(w / tw)) + 1
    canvas = np.zeros((rows * th, cols * tw, 3), np.uint8)
    for r in range(rows):
        for c in range(cols):
            if mirror and (c % 2):
                tile = t[:, ::-1]
            else:
                tile = t
            if mirror and (r % 2):
                tile = tile[::-1, :]
            canvas[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = tile
    rgb = canvas[:h, :w]
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


# ---------------------------------------------------------------- mode 1: the fill
def territory_flag_fill(frame_bgr: np.ndarray, scr_polys, code: str, *, alpha: float = 0.46,
                        relief: float = 0.85, rim=CREAM, rim_w: int = 4, glow: float = 0.30,
                        desat: float = 0.0, dye: float = 0.90, rim_backing: float = 0.55,
                        tile_px: float = 0.0) -> tuple[np.ndarray, dict]:
    """Fill a country polygon with its flag, keeping the plate's relief inside the cloth.

    The flag is multiplied by the plate's own luma detail (normalised against its local base
    blur), so a hillshade or a wadi shows through the cloth instead of sitting under a sticker.
    Returns the new frame and the measurement/decision record for QC.
    """
    tex = flag_texture(code)
    h, w = frame_bgr.shape[:2]
    mask = np.zeros((h, w), np.uint8)
    for ring in scr_polys:
        pts = np.asarray([[float(x), float(y)] for x, y in ring], np.float32)
        if len(pts) >= 3:
            cv2.fillPoly(mask, [np.round(pts).astype(np.int32)], 255)
    rec = measure(scr_polys, (w, h)) | {"code": str(code).upper()}
    if tex is None or rec["area_px2"] == 0:
        return frame_bgr, rec | {"drawn": False, "why": "no_texture" if tex is None else "empty_mask"}

    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = int(xs.min()), int(xs.max()) + 1, int(ys.min()), int(ys.max()) + 1
    cloth = (_tile(tex, x1 - x0, y1 - y0, tile_px) if float(tile_px) > 0
             else _cover(tex, x1 - x0, y1 - y0)).astype(np.float32)
    if desat > 0:
        gray = cv2.cvtColor(cloth.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
        cloth = cloth * (1 - desat) + gray[..., None] * desat

    sub = frame_bgr[y0:y1, x0:x1].astype(np.float32)
    luma = cv2.cvtColor(sub.astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32) + 1.0
    sig = max(6.0, min(x1 - x0, y1 - y0) * 0.055)
    base = cv2.GaussianBlur(luma, (0, 0), sig) + 1.0
    detail = np.clip(luma / base, 0.55, 1.75)
    shade = 1.0 + float(relief) * (detail - 1.0)

    m = (mask[y0:y1, x0:x1].astype(np.float32) / 255.0)[..., None]
    m = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]
    a = np.clip(float(alpha), 0.0, 1.0)
    # `dye`: the cloth is printed on the terrain, not laid on top of it - a white stripe at
    # full value glares on a bright desert, so the plate keeps a little of its own darkness.
    cloth = np.clip(cloth * shade[..., None] * float(dye), 0, 255)
    # Inner shade at the boundary: the fill sits *in* the border instead of pasting over it.
    inner = cv2.erode((mask[y0:y1, x0:x1] > 127).astype(np.uint8), np.ones((9, 9), np.uint8))
    inner = cv2.GaussianBlur(inner.astype(np.float32), (0, 0), 3.0)[..., None]
    cloth = cloth * (0.80 + 0.20 * inner)
    out = sub * (1 - m * a) + cloth * (m * a)

    if rim_w > 0 or glow > 0:
        core = (mask[y0:y1, x0:x1] > 127).astype(np.uint8)
        if rim_w > 0:
            # A dark backing ring outside the cream rim: on a sunlit desert a 4 px cream
            # hairline alone measured under 2:1, and the territory edge stopped reading
            # (mobile review, 2026-12-01). The pair keeps the same cream as before.
            if rim_backing > 0:
                kb = np.ones((int(rim_w) * 2 + 4, int(rim_w) * 2 + 4), np.uint8)
                outer = cv2.dilate(core, kb) - core
                ba = cv2.GaussianBlur(outer.astype(np.float32), (3, 3), 0.9)[..., None]
                ba = np.clip(ba * float(rim_backing), 0, 1)
                out = out * (1 - ba) + np.array([10, 12, 14], np.float32)[None, None, :] * ba
            k = np.ones((int(rim_w) * 2 + 1, int(rim_w) * 2 + 1), np.uint8)
            edge = core - cv2.erode(core, k)
            ea = cv2.GaussianBlur(edge.astype(np.float32), (3, 3), 0.8)[..., None]
            out = out * (1 - ea) + np.array(list(reversed(rim)), np.float32)[None, None, :] * ea
        if glow > 0:
            g = cv2.GaussianBlur(core.astype(np.float32), (0, 0), 11.0)
            g = np.clip(g - core * 0.55, 0, 1)[..., None] * float(glow)
            out = out + np.array(list(reversed(rim)), np.float32)[None, None, :] * g

    frame = frame_bgr.copy()
    frame[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)
    rec |= {"drawn": True, "box_px": [x0, y0, x1, y1], "alpha": round(a, 3),
            "relief": float(relief), "rim_w": int(rim_w), "glow": float(glow)}
    return frame, rec


# ---------------------------------------------------------------- mode 3: the zone hatch
def hatch_zone(frame_bgr: np.ndarray, scr_polys, *, color: str = "#E24A3C", alpha: float = 1.0,
               hatch_alpha: float | None = None, rim=CREAM, rim_w: int = 5, glow: float = 0.40,
               gap_px: float | None = None, width_px: float | None = None) -> tuple[np.ndarray, dict]:
    """Diagonal hatch over a *state or range*, never over a country's flag fill.

    A country a beat names gets its flag (or its card); a pocket the episode is describing - the
    Houthi-run northwest, a blockaded water, a threat range - gets the hatch, because the hatch
    says "this area, this condition" rather than "this country".

    The stroke geometry and ink are the GGT occupation hatch (45 deg, 7 px spacing,
    rgba(226,74,60,70)) held in `flag_representation_rules.json` -> "hatch" and sourced from
    learned_grammar.json visual.region.hatch, so a re-measurement moves both.
    """
    if not scr_polys:
        return frame_bgr, {"drawn": False, "why": "empty"}
    rec = measure(scr_polys, (frame_bgr.shape[1], frame_bgr.shape[0]))
    if rec["area_px2"] == 0:
        return frame_bgr, rec | {"drawn": False, "why": "empty_mask"}
    h = rule().get("hatch") or {}
    rgba = h.get("rgba") or [226, 74, 60, 70]
    out = GL.hatch_zone(frame_bgr, scr_polys, color=tuple(int(v) for v in rgba[:3]),
                        spacing_px=float(gap_px if gap_px is not None else h.get("spacing_px", 7.0)),
                        width_px=float(width_px if width_px is not None else h.get("line_width_px", 2.6)),
                        wash_alpha=float(h.get("wash_alpha", 0.16)) * float(alpha),
                        line_alpha=float(h.get("line_alpha", 0.42)) if hatch_alpha is None else hatch_alpha
                        * float(alpha),
                        angle_deg=float(h.get("angle_deg", 45.0)),
                        rim=rim, rim_w=int(rim_w), glow=float(glow), rim_backing=0.5)
    rec |= {"drawn": True, "mode": "hatch_fill", "spacing_px": h.get("spacing_px", 7.0),
            "angle_deg": h.get("angle_deg", 45.0), "rgba": rgba, "rim_w": int(rim_w)}
    return out, rec


# ---------------------------------------------------------------- mode 2: the cards
def _leader(draw: ImageDraw.ImageDraw, p0, p1, alpha: int = 215, width: float = 3.5) -> None:
    """Card leader line that survives a phone screen: dark casing + cream core + end tick.

    A 1.5 px hairline was the documented docu-tone value, but on a 1080x1920 phone frame it
disappears over water and sand (user, 2026-12-01). The casing is what makes a 3.5 px
    cream line read on a bright plate and on a dark one.
    """
    import math
    w = max(2.0, float(width))
    draw.line([tuple(p0), tuple(p1)], fill=(8, 10, 14, min(255, int(alpha * 0.9))),
              width=int(round(w + 2.5)))
    draw.line([tuple(p0), tuple(p1)], fill=(248, 244, 230, alpha), width=int(round(w)))
    # an end tick at the subject end: the stem reads as a call-out, not a stray stroke
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    for s in (+1, -1):
        tip = (p1[0] + (w + 3.5) * math.cos(ang + s * 2.2), p1[1] + (w + 3.5) * math.sin(ang + s * 2.2))
        draw.line([tuple(p0), tip], fill=(8, 10, 14, min(255, int(alpha * 0.9))), width=int(round(w + 2.5)))
        draw.line([tuple(p1), tip], fill=(248, 244, 230, alpha), width=int(round(w)))


def micro_flag_pin(ov: Image.Image, glow: Image.Image, x: float, y: float, code: str, *,
                   w: int = 84, dx: float = 0.0, dy: float = -62.0, alpha: float = 1.0,
                   ring: bool = True, col=(255, 150, 40), label: str = "",
                   label_size: int = 26) -> dict:
    """A micro territory: flat flag badge + dark name plate on a stem from the exact point.

    GeoGlobeTales grammar (``ggt_flag_callout_visual.json`` flags.flag_badge_plus_name): a
    rectangular flag above a dark name plate, never a tilted 3D tack. The point keeps a 5 px
    dot (this is a place, not a territory); the badge says whose it is.
    """
    a = GL.clamp(alpha)
    if a <= 0:
        return {"drawn": False}
    badge = GL.flag_badge(code, w=int(w), label=label, label_px=int(label_size), alpha=a)
    if badge is None:
        return {"drawn": False, "why": "no_texture"}
    cx, cy = x + dx, y + dy
    d = ImageDraw.Draw(ov)
    # the stem starts at the badge's bottom edge (the plate), not its centre
    _leader(d, (x, y), (cx, cy + badge.height * 0.5), alpha=int(235 * a))
    if ring:
        dg = ImageDraw.Draw(glow)
        dg.ellipse([x - 26, y - 26, x + 26, y + 26], fill=tuple(col) + (int(70 * a),))
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=tuple(col) + (int(235 * a),))
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 246, 224, int(255 * a)))
    box = GL._paste_rot(ov, badge, cx, cy, 1.0, 0.0, 1.0)
    return {"drawn": True, "box_px": list(box), "mode": "floating_flag_card",
            "code": str(code).upper(), "grammar": "ggt_flag_badge_plus_name_plate",
            "stem_px": [round(x, 1), round(y, 1), round(cx, 1), round(cy, 1)]}


def remote_flag_card(ov: Image.Image, glow: Image.Image, x: float, y: float, code: str, *,
                     wg: int = 96, label: str = "", leader_to=None, alpha: float = 1.0,
                     side: str = "right") -> dict:
    """A remote power acting from outside the frame: flag badge + leader off-frame.

    ``leader_to`` is the screen point the power comes FROM (a frame edge or an off-map arrow
    tip). The badge sits on the opposite side of it, and the leader carries the eye there.
    """
    a = GL.clamp(alpha)
    badge = GL.flag_badge(code, w=int(wg), label=label, alpha=a)
    if badge is None or a <= 0:
        return {"drawn": False}
    box = GL._paste_rot(ov, badge, x, y, 1.0, 0.0, 1.0)
    d = ImageDraw.Draw(ov)
    if leader_to is not None:
        _leader(d, (x, y + badge.height * 0.4), tuple(leader_to), alpha=int(240 * a))
    return {"drawn": True, "box_px": list(box), "mode": "floating_flag_card_remote",
            "code": str(code).upper(), "grammar": "ggt_flag_badge_plus_name_plate"}
