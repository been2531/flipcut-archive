#!/usr/bin/env python3
"""GGT-grade level pack: the four look upgrades as shared engine parts.

Every part here is a *common* component: a spec names it in an `op`, the engine calls it,
and no episode carries its own copy of the drawing code. Values (accent ink, glow rim,
hatch period, safe zone, easing) come from ``style_system`` tokens, i.e. from
``learned_grammar.json`` - the same table ``qc_grammar`` measures against.

  1. ``hook_block`` / ``draw_hook``  - heavy top-centre hook typography, accent word with a
     red/gold neon bloom, plus ``curved_arrow``: a thick, tapered, hand-drawn curve.
  2. ``TiltProjection``              - a subtle 3D horizon perspective for the plate (and the
     same homography for every overlay's screen point, so nothing drifts), and
     ``night_frame``                  - a clean solid night/tactical plate with no hatch
     stripes, so a fill reads as solid ink + outer glow.
  3. ``flag_pair`` / ``glow_pin``    - high-density point assets: the 3D flag pair card and a
     glowing map pin, replacing the thin straight arrow at borders and chokepoints.
  4. (camera) the wide foreground -> point ``exp_out`` opening is planned in
     ``camera_planner`` from ``region.wide_bbox``; this module only supplies the ink.

Coordinates: everything takes screen pixels in the 1080x1920 frame (``W``, ``H``).
"""
from __future__ import annotations

import functools
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
W, H = 1080, 1920
FONT_INTER = HERE / "fonts" / "Inter-Variable.ttf"
FONT_ANTON = HERE / "fonts" / "Anton-Regular.ttf"
FLAGS3D = HERE.parents[2] / "ggt_template" / "assets" / "flags3d"

CREAM = (248, 244, 230)
WHITE = (255, 255, 255)
RED = (252, 40, 34)
GOLD = (255, 205, 60)


# ---------------------------------------------------------------- small helpers
def hex_rgb(s: str | tuple | list, default=(255, 205, 60)) -> tuple[int, int, int]:
    if isinstance(s, (tuple, list)) and len(s) >= 3:
        return tuple(int(v) for v in s[:3])
    if not isinstance(s, str) or not s.startswith("#"):
        return default
    s = s.lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def clamp(x: float, a: float = 0.0, b: float = 1.0) -> float:
    return a if x < a else (b if x > b else float(x))


def ramp(u: float, dur: float = 0.28) -> float:
    """0->1 appear ramp (GGT cuts on or fades <=0.25 s; no slide-on)."""
    return clamp(float(u) / max(1e-6, float(dur)))


def envelope(t: float, t_in: float, t_out: float, din: float = 0.28, dout: float = 0.24) -> float:
    """Alpha of an element that appears at ``t_in`` and leaves at ``t_out``."""
    if t < t_in or t > t_out + dout:
        return 0.0
    a = ramp(t - t_in, din)
    if t > t_out:
        a *= 1.0 - ramp(t - t_out, dout)
    return a


@functools.lru_cache(maxsize=64)
def heavy_font(size: int, weight: str = "Black") -> ImageFont.FreeTypeFont:
    """The hook/display face: Inter at its heaviest, with Anton as the fallback."""
    p = FONT_INTER if FONT_INTER.is_file() else FONT_ANTON
    f = ImageFont.truetype(str(p), int(size))
    try:
        f.set_variation_by_name(weight)
    except Exception:  # noqa: BLE001 - a static face has no named instances
        try:
            f.set_variation_by_axes([14.0, 900.0])
        except Exception:  # noqa: BLE001
            pass
    return f


def _skew(im: Image.Image, deg: float) -> Image.Image:
    """Slant a sprite (the reference display face leans right)."""
    if abs(deg) < 0.1:
        return im
    k = math.tan(math.radians(deg))
    w, h = im.size
    pad = int(abs(k) * h) + 4
    out = Image.new("RGBA", (w + pad, h), (0, 0, 0, 0))
    # affine: x' = x + k*(h-y) ; shear keeps the baseline row still
    out.paste(im, (pad if k < 0 else 0, 0))
    return out.transform(out.size, Image.AFFINE,
                         (1, k, -k * h if k > 0 else 0, 0, 1, 0), resample=Image.BICUBIC)


@functools.lru_cache(maxsize=128)
def text_sprite(text: str, size: int, fill: tuple, stroke: int = 0,
                stroke_fill: tuple | None = None, skew_deg: float = 0.0) -> Image.Image:
    """One text line as an RGBA sprite with the GGT drop shadow (no box behind type)."""
    font = heavy_font(size)
    pad = int(size * 0.35) + stroke + 8
    bb = font.getbbox(text)
    w = max(1, bb[2] - bb[0]) + pad * 2
    h = max(1, bb[3] - bb[1]) + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(sh).text((pad - bb[0] + 3, pad - bb[1] + 5), text, font=font,
                            fill=(0, 0, 0, 150),
                            stroke_width=max(1, stroke), stroke_fill=(0, 0, 0, 150))
    sh = sh.filter(ImageFilter.GaussianBlur(3))
    im.alpha_composite(sh)
    d.text((pad - bb[0], pad - bb[1]), text, font=font, fill=tuple(fill) + (255,),
           stroke_width=int(stroke), stroke_fill=(tuple(stroke_fill) + (255,))
           if stroke_fill else None)
    return _skew(im, skew_deg)


def add_bloom(rgb: np.ndarray, glow: Image.Image, strength: float = 1.0,
              radius: float = 18.0, down: int = 4) -> np.ndarray:
    """Add a blurred glow layer onto an RGB frame (light adds, ink fades).

    Blurred at 1/``down`` resolution: an 18 px halo is a low-frequency field, and blurring it
    at full 1080x1920 cost more than every other layer in the frame put together.
    """
    h, w = rgb.shape[:2]
    small = glow.resize((max(1, w // down), max(1, h // down)), Image.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(max(1.0, radius / down)))
    gn = np.asarray(small, dtype=np.float32)
    if (gn.shape[0], gn.shape[1]) != (h, w):
        gn = cv2.resize(gn, (w, h), interpolation=cv2.INTER_LINEAR)
    a = gn[..., 3:4] / 255.0
    add = gn[..., :3] * a * float(strength)
    return np.clip(rgb.astype(np.float32) + add, 0, 255).astype(np.uint8)


def tint_mask(mask: Image.Image, col: tuple, alpha: int = 255) -> Image.Image:
    """L mask -> RGBA of one colour."""
    solid = Image.new("RGBA", mask.size, tuple(col) + (alpha,))
    solid.putalpha(mask.point(lambda v: int(v * alpha / 255)))
    return solid


# ---------------------------------------------------------------- 1. hook typography
@functools.lru_cache(maxsize=32)
def hook_block(lines: tuple[str, ...], accent: str, size_big: int = 104, size_small: int = 64,
               accent_hex: str = "#FC2822", layout: str = "block",
               tilt_deg: float = -6.0, skew_deg: float = -7.0) -> Image.Image:
    """The hook card: an accent word in heavy type + neon-bloomed, the rest in white.

    ``layout="block"`` puts the accent word at the left and the remaining lines stacked to
    its right (the reference's "NOT / as simple / as it looks"); ``layout="stack"`` centres
    every line. The bloom is the accent word's own glyph alpha blurred twice, so the halo hugs
    the letters; the canvas is padded well past the blur radius so the glow is never cut off
    at the sprite edge (that cut read as a grey rectangle around the word).
    """
    col_accent = hex_rgb(accent_hex, RED)
    big = text_sprite(accent, size_big, col_accent, stroke=3, stroke_fill=(70, 6, 4),
                      skew_deg=skew_deg)
    small = [text_sprite(t, size_small, WHITE, stroke=2, stroke_fill=(18, 18, 20),
                         skew_deg=skew_deg) for t in lines]
    pad = max(110, int(size_big * 1.1))
    gap = 6
    if layout == "stack":
        width = max([big.width] + [s.width for s in small])
        height = big.height + sum(s.height for s in small) - gap * len(small)
        big_pos = (pad + (width - big.width) // 2, pad)
        rows = [(pad + (width - r.width) // 2, pad + big.height - gap)]  # placeholder, filled below
        ys = []
        y = pad
        for r in [big] + small:
            ys.append((pad + (width - r.width) // 2, y))
            y += r.height - gap
        height = y - pad + gap
    else:
        col_w = max(1, max((s.width for s in small), default=1))
        width = big.width + gap + col_w
        height = max(big.height, sum(s.height for s in small) - gap * (len(small) - 1))
        big_pos = (pad, pad + max(0, (height - big.height) // 2))
        ys = []
        y = pad + 6
        for s in small:
            ys.append((pad + big.width + gap, y))
            y += s.height - gap
        ys = [big_pos] + ys
    canvas = Image.new("RGBA", (width + pad * 2, height + pad * 2), (0, 0, 0, 0))
    halo = Image.new("L", canvas.size, 0)
    halo.paste(big.getchannel("A"), big_pos)
    canvas.alpha_composite(tint_mask(halo.filter(ImageFilter.GaussianBlur(26)), col_accent, 118))
    canvas.alpha_composite(tint_mask(halo.filter(ImageFilter.GaussianBlur(9)), (255, 120, 80), 105))
    for r, (x, y) in zip([big] + small, ys):
        canvas.alpha_composite(r, (x, y))
    if abs(tilt_deg) > 0.1:
        canvas = canvas.rotate(float(tilt_deg), resample=Image.BICUBIC, expand=True)
    return canvas


def draw_hook(ov: Image.Image, sprite: Image.Image, cx: float, cy: float, alpha: float,
              scale: float = 1.0) -> tuple[int, int, int, int]:
    """Composite a hook sprite; returns its painted box (for the label/asset obstacle set)."""
    alpha = clamp(alpha)
    if alpha <= 0.0:
        return (0, 0, 0, 0)
    im = sprite
    if abs(scale - 1.0) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if alpha < 0.999:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    x = int(cx - im.width / 2)
    y = int(cy - im.height / 2)
    ov.alpha_composite(im, (max(0, x), max(0, y)))
    return (x, y, x + im.width, y + im.height)


# ---------------------------------------------------------------- 1b. curved arrow
def curved_arrow(ov: Image.Image, p0: tuple[float, float], p1: tuple[float, float],
                 bulge: float = 0.32, width: float = 11.0, col: tuple = WHITE,
                 alpha: float = 1.0, head: float = 30.0, t_draw: float = 1.0) -> None:
    """Thick, tapered hand-drawn curve from ``p0`` to ``p1`` with a V head at ``p1``.

    Drawn at 2x and downsampled so the variable width reads as ink rather than a vector
    stroke; the tail starts thin (a pen lifted) and the body thickens toward the head, the
    way the reference annotation does.
    """
    alpha = clamp(alpha)
    t_draw = clamp(t_draw)
    if alpha <= 0.0 or t_draw <= 0.0:
        return
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 8:
        return
    nx, ny = -dy / dist, dx / dist
    mid = ((p0[0] + p1[0]) / 2 + nx * bulge * dist, (p0[1] + p1[1]) / 2 + ny * bulge * dist)
    layer = Image.new("RGBA", (W * 2, H * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    n = 30
    pts = []
    for i in range(n + 1):
        u = (i / n) * t_draw
        x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * mid[0] + u * u * p1[0]
        y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * mid[1] + u * u * p1[1]
        pts.append((x * 2, y * 2))
    for i in range(len(pts) - 1):
        u = i / max(1, len(pts) - 1)
        wv = width * (0.42 + 0.82 * u) * 2
        d.line([pts[i], pts[i + 1]], fill=tuple(col) + (int(255 * alpha),),
               width=max(2, int(round(wv))), joint="curve")
    if t_draw > 0.985:
        tip = (p1[0] * 2, p1[1] * 2)
        a = math.atan2(p1[1] - pts[-2][1] / 2, p1[0] - pts[-2][0] / 2)
        for sgn in (-0.62, 0.62):
            ex = tip[0] - math.cos(a + sgn) * head * 2
            ey = tip[1] - math.sin(a + sgn) * head * 2
            d.line([tip, (ex, ey)], fill=tuple(col) + (int(255 * alpha),),
                   width=max(2, int(round(width * 1.1 * 2))), joint="curve")
    layer = layer.resize((W, H), Image.LANCZOS)
    ov.alpha_composite(layer)


# ---------------------------------------------------------------- 2. 3D tilt + night plate
class TiltProjection:
    """Subtle horizon perspective: the plate is a plane tilted away at the top.

    A homography maps orthographic screen px to the tilted screen; the plate is warped with
    it and *every* overlay point goes through ``map``, so borders, routes, labels and hulls
    share one projection and cannot drift apart. ``strength`` 0 disables it (identity).
    """

    def __init__(self, strength: float = 0.10, w: int = W, h: int = H):
        self.w, self.h = int(w), int(h)
        self.strength = max(0.0, min(0.5, float(strength)))
        self.enabled = self.strength > 1e-4
        if not self.enabled:
            self.M = np.eye(3, dtype=np.float64)
            self.Mi = np.eye(3, dtype=np.float64)
            return
        s = self.strength
        kt = max(0.80, 1.0 - 1.15 * s)        # top edge narrowing
        zoom = 1.0 / kt                       # cover the corners after narrowing
        cx = self.w / 2.0
        src = np.array([[0, 0], [self.w, 0], [self.w, self.h], [0, self.h]], dtype=np.float32)
        # After warping, the top edge sits a little higher (the plane recedes) and the bottom
        # edge a little lower; horizontal scale shrinks toward the top (horizon perspective).
        top_w = self.w * kt * zoom
        bot_w = self.w * 1.02 * zoom
        dst = np.array([[cx - top_w / 2, -self.h * 0.035],
                        [cx + top_w / 2, -self.h * 0.035],
                        [cx + bot_w / 2, self.h * 1.035],
                        [cx - bot_w / 2, self.h * 1.035]], dtype=np.float32)
        self.M = cv2.getPerspectiveTransform(src, dst).astype(np.float64)
        # Anchor the frame centre: a perspective divide moves it off-centre, and the camera
        # centre must stay the camera centre or every beat's framing shifts with the tilt.
        cy_now = float(self.map((cx, self.h / 2.0))[1])
        dst = dst + np.array([[0.0, self.h / 2.0 - cy_now]] * 4, dtype=np.float32)
        self.M = cv2.getPerspectiveTransform(src, dst).astype(np.float64)
        self.Mi = np.linalg.inv(self.M)

    def map(self, pt: tuple[float, float]) -> tuple[float, float]:
        if not self.enabled:
            return (float(pt[0]), float(pt[1]))
        x, y = float(pt[0]), float(pt[1])
        v = self.M @ np.array([x, y, 1.0])
        if abs(v[2]) < 1e-9:
            return (x, y)
        return (float(v[0] / v[2]), float(v[1] / v[2]))

    def map_many(self, pts) -> list[tuple[float, float]]:
        if not self.enabled:
            return [(float(p[0]), float(p[1])) for p in pts]
        arr = np.asarray([[float(p[0]), float(p[1]), 1.0] for p in pts], dtype=np.float64)
        v = arr @ self.M.T
        z = np.where(np.abs(v[:, 2]) < 1e-9, 1.0, v[:, 2])
        return list(zip((v[:, 0] / z).tolist(), (v[:, 1] / z).tolist()))

    def warp(self, frame_bgr: np.ndarray) -> np.ndarray:
        if not self.enabled:
            return frame_bgr
        return cv2.warpPerspective(frame_bgr, self.M, (self.w, self.h),
                                   flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def satellite_look(frame_bgr: np.ndarray, look: dict | None, amount: float = 1.0) -> np.ndarray:
    """The measured GGT plate grade (``visual.plates.satellite`` -> dark navy briefing).

    The rule carries the recipe measured off the reference plates: land saturation 0.86 /
    brightness 0.90, a navy-charcoal tint (land 24 %, sea 34 % toward the target inks) and a
    1.08 contrast. Without it the plate stays an ungraded hillshade - the single biggest gap
    between our frames and the reference. ``amount`` scales every step so a spec can soften it.
    """
    gr = ((look or {}).get("grading") or {})
    if not gr or amount <= 0:
        return frame_bgr
    # Land/sea split from the plate's own luminance (no HSV round trip: it cost more than
    # every other grade step together and the recipe is expressible in BGR). Graded at half
    # resolution and upscaled: the recipe is a smooth tone curve, so the 2x cost bought nothing
    # a viewer could see.
    h, w = frame_bgr.shape[:2]
    small = cv2.resize(frame_bgr, (max(1, w // 2), max(1, h // 2)), interpolation=cv2.INTER_AREA)
    luma = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    luma = cv2.GaussianBlur(luma, (3, 3), 0)
    land = np.clip((luma - 0.16) / 0.14, 0.0, 1.0)[..., None]
    f = small.astype(np.float32)
    sat_s = 1.0 + (float(gr.get("land_saturation", 1.0)) - 1.0) * amount
    bri_s = 1.0 + (float(gr.get("land_brightness", 1.0)) - 1.0) * amount
    if abs(sat_s - 1.0) > 1e-3 or abs(bri_s - 1.0) > 1e-3:
        grey = (0.114 * f[..., 0] + 0.587 * f[..., 1] + 0.299 * f[..., 2])[..., None]
        land_f = (grey + (f - grey) * sat_s) * bri_s
        f = f * (1.0 - land) + land_f * land
    tint = gr.get("navy_charcoal_tint") or {}
    if tint:
        land_t = np.array(list(reversed(tint.get("land_target_rgb") or [24, 30, 40])), dtype=np.float32)
        sea_t = np.array(list(reversed(tint.get("sea_target_rgb") or [10, 18, 30])), dtype=np.float32)
        lm = float(tint.get("land_mix", 0.0)) * amount
        sm = float(tint.get("sea_mix", 0.0)) * amount
        mix = land * lm + (1.0 - land) * sm
        f = f * (1.0 - mix) + (land_t * land + sea_t * (1.0 - land)) * mix
    c = 1.0 + (float(gr.get("contrast", 1.0)) - 1.0) * amount
    if abs(c - 1.0) > 1e-3:
        f = (f - 128.0) * c + 128.0
    small_out = np.clip(f, 0, 255).astype(np.uint8)
    return cv2.resize(small_out, (w, h), interpolation=cv2.INTER_LINEAR)


def water_mask(frame_bgr: np.ndarray, lo: float = 8.0, hi: float = 20.0,
               blur: float = 1.2) -> np.ndarray:
    """Soft 0..1 mask of open water on a plate: the blue-dominant field.

    One definition of "water" for every plate step. A luminance split (what the old night
    plate and the navy tint used) reads bright shallow water as land and dark land as sea; a
    satellite sea is blue-dominant at every depth (Red Sea ``(16,46,62)``: B-R 46; desert
    ``(190,170,150)``: B-R -40) at every exposure, so the channel difference is the stable
    fact. ``lo..hi`` is the soft ramp; ``blur`` keeps coastlines from stair-stepping.
    """
    f = np.asarray(frame_bgr, dtype=np.float32)
    excess = f[..., 0] - f[..., 2]                       # B - R (BGR)
    m = np.clip((excess - float(lo)) / max(1e-6, float(hi) - float(lo)), 0.0, 1.0)
    if blur and blur > 0:
        m = cv2.GaussianBlur(m.astype(np.float32), (0, 0), float(blur))
    return np.clip(m, 0.0, 1.0)


def ocean_tone_lock(frame_bgr: np.ndarray, s_target: float = 0.55, v_target: float = 0.38,
                    mix: float = 1.0, min_frac: float = 0.004) -> np.ndarray:
    """Put the plate's water on the measured reference ocean tone (``#2B5261`` family).

    The plate grade (``satellite_look``) pushes the sea 34 % toward a near-black navy and
    then contrast 1.08, which lands deep Red Sea water on ``rgb(13,45,60)``: water, but a
    tone the eye (and G-ASSET-PLATE's water test, ``b > 62``) cannot separate from a dark
    land shadow. The learned reference ocean is ``#2B5261`` - ``map_color.ocean_hex[0]``,
    i.e. HSV ``s 0.55 / v 0.38`` - so the sea is put back on *that* measured tone instead of
    on a gate number.

    Hue and the depth gradient are kept: one gain on S and one on V, taken from the medians
    over the water mask, so shallow shelf keeps its lighter, less saturated read while deep
    water lands on the reference. ``mix`` scales how far the gain goes; ``min_frac`` skips a
    frame whose water is a sliver (a canal close-up) where the median would be noise.
    """
    m = water_mask(frame_bgr)
    if m.size == 0 or float(m.mean()) < float(min_frac):
        return frame_bgr
    sel = m > 0.5
    if int(sel.sum()) < 64:
        return frame_bgr
    hsv = cv2.cvtColor(np.ascontiguousarray(frame_bgr), cv2.COLOR_BGR2HSV).astype(np.float32)
    s_med = float(np.median(hsv[..., 1][sel])) / 255.0
    v_med = float(np.median(hsv[..., 2][sel])) / 255.0
    if s_med <= 1e-3 or v_med <= 1e-3 or float(mix) <= 0.0:
        return frame_bgr
    s_gain = (float(s_target) / s_med) ** float(mix)
    v_gain = (float(v_target) / v_med) ** float(mix)
    s_gain = float(np.clip(s_gain, 0.35, 2.5))
    v_gain = float(np.clip(v_gain, 0.35, 2.5))
    hsv[..., 1] = np.clip((hsv[..., 1] / 255.0) * (1.0 + (s_gain - 1.0) * m), 0.0, 1.0) * 255.0
    hsv[..., 2] = np.clip((hsv[..., 2] / 255.0) * (1.0 + (v_gain - 1.0) * m), 0.0, 1.0) * 255.0
    return cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)


def night_frame(frame_bgr: np.ndarray, sea: tuple = (16, 20, 28), land: tuple = (54, 50, 44),
                relief: float = 1.05, sea_relief: float = 0.10,
                sea_floor: float = 0.96) -> np.ndarray:
    """Solid night/tactical plate: no hatch stripes, no photo grain, just ink and relief.

    Land is a dark warm grey and water a deep navy that is still *water*: G-ASSET-PLATE
    samples the plate under a hull and asks it to read as water (``b >= r-8`` and ``b > 62``),
    and the old near-black sea ``(16,20,28)`` shrank to ``rgb(11,14,19)`` here - a hull in a
    night beat (red_sea b05, t=34.8) failed on its own plate. The sea now keeps the frame's
    water mask (``water_mask``: a canal corridor counts, a dark land shadow does not) and a
    nearly flat navy ``sea`` tone instead of the land relief curve; the caller hands in the
    reference ocean tone scaled down, so night water is the same family as day water.
    """
    f = frame_bgr.astype(np.float32)                      # BGR
    luma = (0.114 * f[..., 0] + 0.587 * f[..., 1] + 0.299 * f[..., 2]) / 255.0
    luma = cv2.GaussianBlur(luma, (3, 3), 0)
    is_water = water_mask(frame_bgr)[..., None]
    sea_c = np.array(list(reversed(sea)), dtype=np.float32)[None, None, :]   # RGB -> BGR
    land_c = np.array(list(reversed(land)), dtype=np.float32)[None, None, :]
    base = sea_c * is_water + land_c * (1.0 - is_water)
    shade_land = 0.62 + relief * np.clip(luma - 0.10, 0.0, 1.0) * 1.6
    shade_sea = sea_floor + sea_relief * np.clip(luma - 0.10, 0.0, 1.0)
    shade = (shade_land * (1.0 - is_water[..., 0]) + shade_sea * is_water[..., 0])[..., None]
    return np.clip(base * shade, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- 2b. country fill + rim
@functools.lru_cache(maxsize=6)
def hatch_coverage(w: int = W, h: int = H, gap: float = 21.0, width: float = 4.0,
                   ang: float = 45.0) -> np.ndarray:
    """Screen-space diagonal hatch coverage 0..1 (``/`` strokes; period measured across)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    th = math.radians(ang)
    d = -xx * math.sin(th) + yy * math.cos(th)
    frac = np.mod(d, float(gap))
    a = np.clip(1.0 - np.abs(frac - width * 0.5) / max(0.7, width * 0.5), 0.0, 1.0)
    return a.astype(np.float32)


def polygon_mask(polys: list[list[tuple[float, float]]], w: int = W, h: int = H,
                 blur: float = 1.2, down: int = 2) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """Rasterise projected rings into a 0..1 coverage mask, plus its painted bounding box.

    Drawn at 1/``down`` resolution and upscaled (a fill is a soft ink area, not a pixel-exact
    shape), and the caller gets the bbox so the blend can run on that rectangle instead of the
    whole 1080x1920 frame - the difference between 0.5 s and 0.02 s per filled frame.
    """
    xs = [p[0] for ring in polys for p in ring]
    ys = [p[1] for ring in polys for p in ring]
    if not xs:
        return np.zeros((h, w), np.float32), (0, 0, 0, 0)
    pad = 4
    x0 = max(0, int(min(xs)) - pad); x1 = min(w, int(max(xs)) + pad)
    y0 = max(0, int(min(ys)) - pad); y1 = min(h, int(max(ys)) + pad)
    if x1 <= x0 or y1 <= y0:
        return np.zeros((h, w), np.float32), (0, 0, 0, 0)
    dw, dh = max(1, (x1 - x0) // down), max(1, (y1 - y0) // down)
    im = Image.new("L", (dw, dh), 0)
    d = ImageDraw.Draw(im)
    for ring in polys:
        if len(ring) >= 3:
            d.polygon([((float(px) - x0) / down, (float(py) - y0) / down) for px, py in ring], fill=255)
    if blur > 0:
        im = im.filter(ImageFilter.GaussianBlur(float(blur) / down))
    m = np.asarray(im, dtype=np.float32) / 255.0
    if down != 1:
        m = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR)
    full = np.zeros((h, w), np.float32)
    full[y0:y1, x0:x1] = m
    return full, (x0, y0, x1, y1)


def solid_fill(rgb: np.ndarray, polys: list[list[tuple[float, float]]], color,
               alpha: float = 0.85, hatch: bool = False, hatch_alpha: float = 0.0,
               rim: tuple = CREAM, rim_w: int = 4, glow: float = 0.6,
               hatch_gap: float = 21.0, hatch_width: float = 4.0,
               rim_backing: float = 0.0) -> np.ndarray:
    """Country fill in the reference language: solid ink (+optional hatch) + cream rim + glow.

    ``hatch=False`` on a night plate gives exactly the brief's "clean solid fill + outer glow"
    with no stripe texture. Blended inside the fill's own bounding box only.
    """
    if not polys or alpha <= 0:
        return rgb
    m, (x0, y0, x1, y1) = polygon_mask(polys)
    if x1 <= x0 or y1 <= y0:
        return rgb
    sub = rgb[y0:y1, x0:x1]
    ms = m[y0:y1, x0:x1]
    a = (ms * clamp(alpha))[..., None]
    col = np.array(list(reversed(hex_rgb(color, (226, 118, 44)))), dtype=np.float32)
    if hatch and hatch_alpha > 0:
        ha = hatch_coverage(W, H, float(hatch_gap), float(hatch_width), 45.0)[y0:y1, x0:x1]
        ha = ha * float(hatch_alpha)
        cream = np.array(list(reversed(CREAM)), dtype=np.float32)[None, None, :]
        fill = col[None, None, :] * (1 - ha[..., None]) + cream * ha[..., None]
    else:
        fill = np.broadcast_to(col, (y1 - y0, x1 - x0, 3)).astype(np.float32)
    out = sub.astype(np.float32) * (1 - a) + fill * a
    if rim_w > 0 or glow > 0:
        core = (ms > 0.5).astype(np.uint8)
        if rim_w > 0:
            if rim_backing > 0:
                # dark casing outside the cream rim: a cream hairline alone measures under
                # 2:1 on sunlit sand, and the edge of the fill stops reading (mobile review)
                kb = np.ones((int(rim_w) * 2 + 4, int(rim_w) * 2 + 4), np.uint8)
                outer = cv2.dilate(core, kb) - core
                ba = cv2.GaussianBlur(outer.astype(np.float32), (3, 3), 0.9)[..., None]
                ba = np.clip(ba * float(rim_backing), 0, 1)
                out = out * (1 - ba) + np.array([10, 12, 14], dtype=np.float32)[None, None, :] * ba
            k = np.ones((int(rim_w) * 2 + 1, int(rim_w) * 2 + 1), np.uint8)
            edge = core - cv2.erode(core, k)
            ea = cv2.GaussianBlur(edge.astype(np.float32), (3, 3), 0.8)[..., None]
            out = out * (1 - ea) + np.array(list(reversed(rim)), dtype=np.float32)[None, None, :] * ea
        if glow > 0:
            g = cv2.GaussianBlur(core.astype(np.float32), (0, 0), 9.0)
            g = np.clip(g - core * 0.55, 0, 1)[..., None] * float(glow)
            out = out + np.array(list(reversed(rim)), dtype=np.float32)[None, None, :] * g
    rgb[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)
    return rgb


# ---------------------------------------------------------------- GGT zone hatch
def hatch_zone(rgb: np.ndarray, polys: list[list[tuple[float, float]]], *,
               color: tuple = (226, 74, 60), spacing_px: float = 7.0, width_px: float = 2.2,
               wash_alpha: float = 0.10, line_alpha: float = 0.27, angle_deg: float = 45.0,
               rim: tuple = CREAM, rim_w: int = 5, glow: float = 0.4,
               rim_backing: float = 0.5) -> np.ndarray:
    """Diagonal hatch over a *state* (occupied pocket / disputed water / threat range).

    The geometry and ink come from ``learned_grammar.json`` visual.region.hatch
    (occupation_hatch): 45 deg, 7 px spacing, rgba(226,74,60,70) over a light wash of the same
    red - not a cream-striped country fill, which is what made a zone read as a country
    (user, 2026-12-01). A 5 px cream rim on a dark casing keeps the zone edge readable on
    bright sand at phone size.
    """
    if not polys:
        return rgb
    m, (x0, y0, x1, y1) = polygon_mask(polys)
    if x1 <= x0 or y1 <= y0:
        return rgb
    sub = rgb[y0:y1, x0:x1].astype(np.float32)
    ms = m[y0:y1, x0:x1]
    col = np.array(list(reversed(color)), dtype=np.float32)
    # light red wash first (a hotspot box reads as an area before its stripes read)
    w = np.clip(ms * float(wash_alpha), 0, 1)[..., None]
    out = sub * (1 - w) + col[None, None, :] * w
    # then the 45-degree lines, period = spacing_px measured across the stripes
    ha = hatch_coverage(W, H, float(spacing_px), float(width_px), float(angle_deg))[y0:y1, x0:x1]
    la = np.clip(ha * ms * float(line_alpha), 0, 1)[..., None]
    out = out * (1 - la) + col[None, None, :] * la
    if rim_w > 0 or glow > 0:
        core = (ms > 0.5).astype(np.uint8)
        if rim_w > 0:
            if rim_backing > 0:
                kb = np.ones((int(rim_w) * 2 + 4, int(rim_w) * 2 + 4), np.uint8)
                outer = cv2.dilate(core, kb) - core
                ba = cv2.GaussianBlur(outer.astype(np.float32), (3, 3), 0.9)[..., None]
                ba = np.clip(ba * float(rim_backing), 0, 1)
                out = out * (1 - ba) + np.array([10, 12, 14], dtype=np.float32)[None, None, :] * ba
            k = np.ones((int(rim_w) * 2 + 1, int(rim_w) * 2 + 1), np.uint8)
            edge = core - cv2.erode(core, k)
            ea = cv2.GaussianBlur(edge.astype(np.float32), (3, 3), 0.8)[..., None]
            out = out * (1 - ea) + np.array(list(reversed(rim)), dtype=np.float32)[None, None, :] * ea
        if glow > 0:
            g = cv2.GaussianBlur(core.astype(np.float32), (0, 0), 9.0)
            g = np.clip(g - core * 0.55, 0, 1)[..., None] * float(glow)
            out = out + np.array(list(reversed(rim)), dtype=np.float32)[None, None, :] * g
    rgb[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)
    return rgb


# ---------------------------------------------------------------- 3. point assets
@functools.lru_cache(maxsize=64)
def flag_card(code: str, w: int = 120, border: int = 7, radius: int = 9) -> Image.Image | None:
    """A 3D waving flag in a rounded white card (the reference's flag callout)."""
    p = FLAGS3D / f"{code.upper()}.png"
    if not p.is_file():
        return None
    im = Image.open(p).convert("RGBA")
    im = im.resize((w, max(1, int(w * im.height / im.width))), Image.LANCZOS)
    card = Image.new("RGBA", (im.width + border * 2, im.height + border * 2), (0, 0, 0, 0))
    mask = Image.new("L", card.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, card.width - 1, card.height - 1],
                                           radius=radius, fill=255)
    card.paste(Image.new("RGBA", card.size, (252, 250, 242, 255)), (0, 0), mask)
    inner = Image.new("L", im.size, 0)
    ImageDraw.Draw(inner).rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=4, fill=255)
    card.paste(im, (border, border), inner)
    # drop shadow under the card
    out = Image.new("RGBA", (card.width + 24, card.height + 26), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle([12, 16, 12 + card.width, 16 + card.height],
                                         radius=radius, fill=150)
    out.alpha_composite(tint_mask(sh.filter(ImageFilter.GaussianBlur(7)), (0, 0, 0), 210))
    out.alpha_composite(card, (8, 6))
    return out


def _paste_rot(ov: Image.Image, sprite: Image.Image, x: float, y: float, scale: float = 1.0,
               rot: float = 0.0, alpha: float = 1.0) -> tuple[int, int, int, int]:
    im = sprite
    if abs(scale - 1.0) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if abs(rot) > 0.05:
        im = im.rotate(float(rot), resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    x0, y0 = int(x - im.width / 2), int(y - im.height / 2)
    ov.alpha_composite(im, (max(0, x0), max(0, y0)))
    return (x0, y0, x0 + im.width, y0 + im.height)


def flag_pair(ov: Image.Image, glow: Image.Image, x: float, y: float,
              codes: tuple[str, str], w: int = 116, gap_px: float = 96.0,
              rot: tuple[float, float] = (-8.0, 7.0), scale: float = 1.0,
              alpha: float = 1.0, stem_to: tuple[float, float] | None = None,
              connector: bool = True) -> list[tuple[int, int, int, int]]:
    """Two 3D flag cards joined by a white bracket, pinned to the disputed point.

    Replaces the thin straight arrow at a border/chokepoint: the pair of flags says *who* is
    on each side without a label, and the connector reads as the line between them.
    """
    boxes = []
    a = flag_card(codes[0], w=w)
    b = flag_card(codes[1], w=w)
    if a is None or b is None:
        return boxes
    ax, ay = x - gap_px * 0.35, y - gap_px * 0.55
    bx, by = x + gap_px * 0.42, y + gap_px * 0.42
    if stem_to is not None:
        d = ImageDraw.Draw(ov)
        d.line([(x, y), stem_to], fill=(255, 255, 255, int(215 * clamp(alpha))), width=5)
    if connector:
        d = ImageDraw.Draw(ov)
        c = (255, 255, 255, int(235 * clamp(alpha)))
        d.line([(ax + (bx - ax) * 0.30, ay + (by - ay) * 0.30 + w * 0.30),
                (bx, by)], fill=c, width=6)
    boxes.append(_paste_rot(ov, a, ax, ay, scale, rot[0], alpha))
    boxes.append(_paste_rot(ov, b, bx, by, scale, rot[1], alpha))
    dg = ImageDraw.Draw(glow)
    dg.line([(ax, ay), (bx, by)], fill=(255, 255, 255, 40), width=18)
    return boxes


def glow_pin(ov: Image.Image, glow: Image.Image, x: float, y: float, r: float = 11.0,
             col: tuple = (255, 150, 40), alpha: float = 1.0, pulse: float = 0.0) -> None:
    """A glowing map pin: soft halo, solid core, hot centre, pulsing ring."""
    alpha = clamp(alpha)
    if alpha <= 0:
        return
    rr = r * (1.0 + 0.35 * pulse)
    dg = ImageDraw.Draw(glow)
    dg.ellipse([x - rr * 3.0, y - rr * 3.0, x + rr * 3.0, y + rr * 3.0],
               fill=tuple(col) + (int(120 * alpha),))
    if pulse > 0.02:
        dg.ellipse([x - rr * 5.0 * pulse, y - rr * 5.0 * pulse,
                    x + rr * 5.0 * pulse, y + rr * 5.0 * pulse],
                   outline=tuple(col) + (int(120 * (1 - pulse) * alpha),), width=5)
    d = ImageDraw.Draw(ov)
    d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=tuple(col) + (int(240 * alpha),))
    d.ellipse([x - rr * 0.48, y - rr * 0.48, x + rr * 0.48, y + rr * 0.48],
              fill=(255, 246, 224, int(255 * alpha)))


# ---------------------------------------------------------------- GGT flag / pin grammar
# The GeoGlobeTales corpus measured in ``ggt_flag_callout_visual.json`` and
# ``learned_grammar.json`` states the rule for a flag call-out:
#
#   flags.planted_3d_or_plate_flags_observed : false
#   flag_badge_plus_name : 'rectangular flag immediately above a dark name plate, centered on
#                           the country; later circular alliance discs'
#   pins.style           : 'simple red teardrop with white center at route points, not a 3D
#                           photo map-tack'
#   pins.size_px_1080x1920 : [53, 72]
#
# So a call-out is a FLAT rectangle + a dark plate under it, and a route point is a teardrop.
# A tilted 3D waving-flag card (``flag_card``) is a Coggnize/own invention, not GGT grammar.
GGT_BADGE = {"aspect": 1.5, "edge_px": 2, "plate_rgb": (10, 14, 20), "plate_alpha": 226,
             "text_rgb": (240, 244, 250), "pad_px": (12, 7), "gap_px": 5,
             "radius_px": 4, "text_px": 26, "casing_rgb": (10, 13, 17)}
GGT_PIN = {"w": 53, "h": 72, "rgb": (226, 74, 60), "core_rgb": (250, 248, 242),
           "casing_rgb": (10, 13, 17)}


def _flat_flag(code: str, w: int, h: int) -> Image.Image | None:
    """The cape texture cover-fitted into a flat rectangle (no tilt, no card)."""
    p = FLAGS3D / f"{str(code).upper()}.png"
    if not p.is_file():
        return None
    im = Image.open(p).convert("RGBA")
    s = max(w / im.width, h / im.height)
    rw, rh = max(w, int(round(im.width * s))), max(h, int(round(im.height * s)))
    im = im.resize((rw, rh), Image.LANCZOS)
    x0, y0 = (rw - w) // 2, (rh - h) // 2
    return im.crop((x0, y0, x0 + w, y0 + h))


def flag_badge(code: str, w: int = 84, label: str = "", label_px: int = 0,
               alpha: float = 1.0, badge: dict | None = None) -> Image.Image | None:
    """Flat flag badge over a dark name plate - the GGT call-out, not a 3D tack.

    Returns one RGBA sprite (badge + plate) whose width is ``w``; the caller pastes it with
    the point of interest at the sprite's bottom-centre, the way GGT centres the badge on the
    country. ``label`` is written in cream caps on the plate; an empty label gives the badge
    alone (a repeat call-out that already carries its name in the type).
    """
    cfg = dict(GGT_BADGE, **(badge or {}))
    a = clamp(alpha)
    if a <= 0:
        return None
    bw = max(28, int(w))
    bh = max(18, int(round(bw / float(cfg["aspect"]))))
    flag = _flat_flag(code, bw, bh)
    if flag is None:
        return None
    lpx = int(label_px or cfg["text_px"])
    spr_txt = None
    if label:
        spr_txt = text_sprite(str(label).upper(), lpx, tuple(cfg["text_rgb"]), stroke=0).copy()
    pad_x, pad_y = cfg["pad_px"]
    plate_w = max(bw, (spr_txt.width + 2 * pad_x) if spr_txt else 0)
    plate_h = (spr_txt.height + 2 * pad_y) if spr_txt else 0
    out_w = max(bw, plate_w) + 2 * int(cfg["edge_px"]) + 2
    out_h = bh + (int(cfg["gap_px"]) + plate_h if spr_txt else 0) + 2 * int(cfg["edge_px"]) + 2
    out = Image.new("RGBA", (out_w, out_h), (0, 0, 0, 0))
    x0 = (out_w - bw) // 2
    y0 = cfg["edge_px"] + 1
    # dark casing behind the rectangle: a flat flag on a bright desert needs the contour
    d = ImageDraw.Draw(out)
    e = int(cfg["edge_px"])
    d.rectangle([x0 - e, y0 - e, x0 + bw + e - 1, y0 + bh + e - 1],
                fill=tuple(cfg["casing_rgb"]) + (int(235 * a),))
    out.alpha_composite(flag, (x0, y0))
    # a 1 px cream hairline inside the flag rect keeps the bands off the casing
    d.rectangle([x0, y0, x0 + bw - 1, y0 + bh - 1], outline=(248, 244, 230, int(210 * a)), width=1)
    if spr_txt is not None:
        px0 = (out_w - plate_w) // 2
        py0 = y0 + bh + int(cfg["gap_px"])
        d.rounded_rectangle([px0, py0, px0 + plate_w - 1, py0 + plate_h - 1],
                            radius=int(cfg["radius_px"]), fill=tuple(cfg["plate_rgb"]) + (int(cfg["plate_alpha"] * a),))
        if a < 0.999:
            spr_txt.putalpha(spr_txt.getchannel("A").point(lambda v: int(v * a)))
        out.alpha_composite(spr_txt, (px0 + (plate_w - spr_txt.width) // 2, py0 + pad_y))
    return out


def red_pin(ov: Image.Image, glow: Image.Image, x: float, y: float, h: float = 72.0,
            alpha: float = 1.0, cfg: dict | None = None) -> dict:
    """GGT route-point pin: a red teardrop with a white centre, tip on the point.

    ``pins.size_px_1080x1920`` is [53, 72] in the call-out grammar, so the default height is
    the measured one and the width follows the same ratio. A soft halo goes on the light
    layer so the pin reads on a navy sea without a drop shadow.
    """
    c = dict(GGT_PIN, **(cfg or {}))
    a = clamp(alpha)
    if a <= 0:
        return {"drawn": False}
    hh = float(h)
    ww = hh * float(c["w"]) / float(c["h"])
    r = ww * 0.5
    cy = y - hh + r
    pts = []
    for k in range(36):
        th = math.pi * (0.15 + 0.70 * k / 35.0)          # the round head, open at the bottom
        pts.append((x - r * math.cos(th), cy - r * math.sin(th)))
    pts += [(x, y)]
    grow = Image.new("RGBA", (int(ww * 3), int(hh * 1.6)), (0, 0, 0, 0))
    ox, oy = ww * 1.5, hh
    dl = ImageDraw.Draw(grow)
    dl.ellipse([ox - r * 1.55, oy - hh + r - r * 1.55, ox + r * 1.55, oy - hh + r + r * 1.55],
               fill=tuple(c["rgb"]) + (int(60 * a),))
    glow.alpha_composite(grow, (int(x - ox), int(y - oy)))
    d = ImageDraw.Draw(ov)
    casing = [(x + (px - x) * 1.14, y + (py - y) * 1.10) for px, py in pts]
    d.polygon(casing, fill=tuple(c["casing_rgb"]) + (int(240 * a),))
    d.polygon(pts, fill=tuple(c["rgb"]) + (int(245 * a),))
    d.ellipse([x - r * 0.30, cy - r * 0.30, x + r * 0.30, cy + r * 0.30],
              fill=tuple(c["core_rgb"]) + (int(255 * a),))
    return {"drawn": True, "box_px": [int(x - ww / 2), int(y - hh), int(x + ww / 2), int(y)],
            "mode": "red_teardrop_pin", "w_px": round(ww, 1), "h_px": round(hh, 1)}


def range_rings(ov: Image.Image, glow: Image.Image, x: float, y: float, px_per_km: float,
                cfg: dict, alpha: float = 1.0, t: float = 0.0) -> dict:
    """GGT chokepoint range rings (visual.region.chokepoint_ring) around a point.

    ``rings``/``radii_km``/``dash``/``rgba`` and the pulse window all come from the grammar
    table, so a re-measurement moves the render and its gate together. The stroke has a dark
    casing at the grammar's own width: 1.2 px of #F0BF64 alone disappears at phone size.
    """
    a = clamp(alpha)
    if a <= 0 or px_per_km <= 0:
        return {"drawn": False}
    # The grammar's gold, carried at its own width but a touch more saturated than the measured
    # 150-alpha stroke: (240,191,100) blends to a hue that is no longer the format's gold on a
    # blue sea (the coverage metric that reads gold ink could not see our own rings), and a phone
    # reads the crisper gold better on a desert plate.
    rgba = tuple(cfg.get("rgba") or (247, 190, 74, 205))
    width = float(cfg.get("width_px") or 1.2)
    dash = cfg.get("dash") or [6, 6]
    pulse = cfg.get("pulse") or {}
    period = float(pulse.get("period_s") or 2.4)
    lo, hi = (pulse.get("alpha_range") or [0.25, 0.55])[:2]
    u = 0.5 + 0.5 * math.sin(2 * math.pi * (t / max(1e-6, period)) - math.pi / 2) if pulse else 0.5
    pa = float(lo) + (float(hi) - float(lo)) * u if pulse else 1.0
    # Mobile floor: the grammar's own 0.25-0.55 pulse over a 150-alpha stroke reads as a grey
    # dash on a brown desert (seen at b12, 83 s). The pulse keeps its shape, lifted into the
    # band where a 2.4 px dashed ring is still a ring at phone size.
    pa = 0.55 + 0.45 * pa if pulse else 1.0
    al = int(round(float(rgba[3]) * pa * a))
    core_w = max(2.2, width * 1.8)          # mobile floor: 1.2 px of gold vanishes on a phone
    case_w = core_w + 2.4
    d = ImageDraw.Draw(ov)
    dg = ImageDraw.Draw(glow)
    drawn = []
    for radius_km in (cfg.get("radii_km") or []):
        rr = float(radius_km) * float(px_per_km)
        if rr < 24 or rr > 3.0 * max(W, H):
            continue
        box = [x - rr, y - rr, x + rr, y + rr]
        # dashed circle, drawn as arc segments so the dash reads at phone size
        on, off = int(dash[0]), int(dash[1])
        step = 360.0 / max(12, int(round(2 * math.pi * rr / max(6.0, (on + off) * 3.0))))
        k = 0.0
        while k < 360.0:
            d.arc(box, k, min(360.0, k + step * 0.55), fill=(8, 10, 14, int(al * 0.85)), width=int(round(case_w)))
            d.arc(box, k, min(360.0, k + step * 0.55), fill=tuple(rgba[:3]) + (al,), width=int(round(core_w)))
            k += step
        dg.ellipse(box, fill=tuple(rgba[:3]) + (int(al * 0.25),))
        drawn.append({"r_km": float(radius_km), "r_px": round(rr, 1)})
    return {"drawn": bool(drawn), "rings": drawn, "width_px": round(core_w, 2),
            "alpha": round(pa, 3), "rgb": list(rgba[:3]), "mode": "chokepoint_ring"}


# ---------------------------------------------------------------- country geometry
@functools.lru_cache(maxsize=1)
def _ne_reader():
    import shapefile  # pyshp
    shp = HERE.parent / "data" / "ne_admin0" / "ne_10m_admin_0_countries.shp"
    return shapefile.Reader(str(shp))


@functools.lru_cache(maxsize=128)
def country_polygons(name: str) -> tuple:
    """Exterior rings (lon, lat) of one country from Natural Earth 10m admin-0."""
    try:
        r = _ne_reader()
    except Exception:  # noqa: BLE001 - geometry is optional; the beat then draws no fill
        return ()
    out = []
    want = name.strip().lower()
    for sr in r.iterShapeRecords():
        d = sr.record.as_dict()
        names = {str(d.get(k) or "").strip().lower() for k in ("NAME", "ADMIN", "SOVEREIGNT")}
        if want not in names:
            continue
        pts = sr.shape.points
        parts = list(sr.shape.parts) + [len(pts)]
        for i in range(len(parts) - 1):
            ring = [(float(x), float(y)) for x, y in pts[parts[i]:parts[i + 1]]]
            if len(ring) >= 4:
                out.append(tuple(ring))
    return tuple(out)


def project(polys, scr) -> list[list[tuple[float, float]]]:
    """Project a country's lon/lat rings to screen px with the frame's own ``scr``."""
    return [[scr(p) for p in ring] for ring in polys]
