#!/usr/bin/env python3
"""Documentary broadcast tone: tactical markers, thin vector lines, hairline leaders.

The look this module replaces is the "sticker" register: a photoreal 3D hull with a Kelvin
wake, a 6-8 px gold route with a dark outline, a fat glow pin, a heavy number plate. That
register sells a *thumbnail*; a broadcast-desk map sells a *briefing*. The difference is
not saturation alone, it is line weight and material:

  * ``tactical_hull``      - a 90 deg top-down plan silhouette in low-saturation steel with a
                             1.2 px hairline and no shadow, so the marker reads as a plot
                             symbol rather than a toy. Container / tanker / carrier / warship.
  * ``tactical_marker``    - the hull at a heading plus (optionally) a small target ring.
  * ``target_ring``        - 1.5 px ring, four 4 px ticks, 2 px hot centre: a reticle, no bloom.
  * ``thin_line``          - 1.5-2.5 px sharp route with a small open arrowhead.
  * ``leader`` / ``docu_label`` - 1 px hairline from a place point to tracked caps, with a thin
                             drop shadow (2 px offset, 2 px blur, ~45 % alpha) instead of the
                             heavy glyph stroke.
  * ``spotlight``          - 5-10 % centre-weighted vignette that darkens the frame's edge so
                             cream type keeps its contrast on a dark sea or desert.

Every function takes screen pixels in the 1080x1920 frame and draws into an RGBA layer the
caller owns (``ov`` ink, ``glow`` additive light), the same layers the rest of the engine uses.
"""
from __future__ import annotations

import functools
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import ggt_level as GL

HERE = Path(__file__).resolve().parent
W, H = 1080, 1920
CREAM = (248, 244, 230)
STEEL = (96, 104, 112)
STEEL_DECK = (116, 124, 132)
STEEL_DARK = (52, 58, 65)
STEEL_LIGHT = (168, 176, 184)
EDGE = (214, 221, 227)
HAIRLINE = (232, 238, 242)
FONT_INTER = GL.FONT_INTER
FONT_ANTON = GL.FONT_ANTON

# Documented tone numbers (see FLAG_TONE_RULES.md): the sheet measures these from the frames.
TONE = {
    "route_px": (1.5, 2.5),
    "arrow_px": 9.0,
    "leader_px": 1.0,
    "ring_px": 1.5,
    "label_shadow": {"offset": (2, 2), "blur": 2.0, "alpha": 115},
    "spotlight": 0.08,
    "marker_sat": 0.18,
}


# ---------------------------------------------------------------- text
@functools.lru_cache(maxsize=128)
def _font(size: int, heavy: bool = False) -> ImageFont.FreeTypeFont:
    p = FONT_ANTON if heavy and FONT_ANTON.is_file() else FONT_INTER
    f = ImageFont.truetype(str(p), int(size))
    try:
        f.set_variation_by_name("SemiBold" if not heavy else "Black")
    except Exception:  # noqa: BLE001 - a static face has no named instances
        pass
    return f


def tracked(text: str, size: int, tracking: float = 0.10, heavy: bool = False) -> Image.Image:
    """One line of type with letter-spacing, as an RGBA sprite (tracking is a docu tell)."""
    f = _font(size, heavy)
    gap = size * float(tracking)
    ws = [f.getlength(ch) for ch in text]
    w = int(sum(ws) + gap * max(0, len(text) - 1)) + 8
    asc, desc = f.getmetrics()
    im = Image.new("RGBA", (max(1, w), asc + desc + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 4.0
    for ch, cw in zip(text, ws):
        d.text((x, 4), ch, font=f, fill=(255, 255, 255, 255))
        x += cw + gap
    return im


def _tinted(spr: Image.Image, fill, alpha: int = 255) -> Image.Image:
    out = Image.new("RGBA", spr.size, tuple(fill) + (0,))
    out.putalpha(spr.getchannel("A").point(lambda v: int(v * alpha / 255)))
    return out


def docu_label(layer: Image.Image, text: str, x: float, y: float, *, size: int = 40,
               tracking: float = 0.10, fill=CREAM, alpha: float = 1.0, anchor: str = "center",
               heavy: bool = False, shadow: dict | None = None) -> tuple[int, int, int, int]:
    """Cream tracked caps with a thin drop shadow - no glyph stroke, no box, no glow."""
    sh = shadow or TONE["label_shadow"]
    spr = tracked(text, size, tracking, heavy=heavy)
    ink = _tinted(spr, fill, int(255 * GL.clamp(alpha)))
    if anchor == "left":
        x0 = int(x)
    elif anchor == "right":
        x0 = int(x - spr.width)
    else:
        x0 = int(x - spr.width / 2)
    y0 = int(y - spr.height / 2)
    if float(sh["alpha"]) > 0:
        shp = tracked(text, size, tracking, heavy=heavy)
        # a light halo under dark ink on bright ground; a dark shadow under cream ink
        shadow_col = (255, 252, 244) if sh.get("light") else (0, 0, 0)
        s = _tinted(shp, shadow_col, int(float(sh["alpha"]) * GL.clamp(alpha)))
        s = s.filter(ImageFilter.GaussianBlur(float(sh["blur"])))
        layer.alpha_composite(s, (x0 + int(sh["offset"][0]), y0 + int(sh["offset"][1])))
    layer.alpha_composite(ink, (x0, y0))
    return (x0, y0, x0 + spr.width, y0 + spr.height)


# ---------------------------------------------------------------- plates
def spotlight(frame_bgr: np.ndarray, strength: float = TONE["spotlight"]) -> np.ndarray:
    """Centre-weighted 5-10 % vignette: edge luma down, centre untouched (briefing desk look)."""
    h, w = frame_bgr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w * 0.5, h * 0.46
    r = np.sqrt(((xx - cx) / (w * 0.62)) ** 2 + ((yy - cy) / (h * 0.58)) ** 2)
    fall = np.clip((r - 0.55) / 0.85, 0.0, 1.0) ** 1.35
    gain = 1.0 - float(strength) * fall
    return np.clip(frame_bgr.astype(np.float32) * gain[..., None], 0, 255).astype(np.uint8)


def metal_grade(img: Image.Image, sat: float = TONE["marker_sat"], contrast: float = 1.12,
                outline: tuple | None = HAIRLINE, outline_px: float = 1.2) -> Image.Image:
    """Turn a real sprite into a plot symbol: low saturation, steel lift, 1.2 px hairline."""
    im = img.convert("RGBA")
    rgb = np.asarray(im.convert("RGB")).astype(np.float32)
    gray = cv2.cvtColor(rgb.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)[..., None]
    rgb = rgb * sat + gray * (1 - sat)
    rgb = np.clip((rgb - 128) * contrast + 132, 0, 255)
    out = im.copy()
    out.putalpha(im.getchannel("A"))
    out.paste(Image.fromarray(rgb.astype(np.uint8)), (0, 0), im)
    if outline is not None:
        a = np.asarray(out.getchannel("A"))
        core = (a > 127).astype(np.uint8)
        k = np.ones((3, 3), np.uint8)
        edge = core - cv2.erode(core, k)
        e = cv2.GaussianBlur(edge.astype(np.float32), (3, 3), 0.6)
        arr = np.asarray(out.convert("RGB")).astype(np.float32)
        arr = arr * (1 - e[..., None]) + np.array(outline, np.float32) * e[..., None]
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        out.putalpha(im.getchannel("A"))
    return out


# ---------------------------------------------------------------- tactical markers
@functools.lru_cache(maxsize=64)
def tactical_hull(kind: str, w: int = 110) -> Image.Image | None:
    """A 90 deg top-down plan silhouette: low-saturation steel, hairline edge, no shadow.

    The hull outline is a real plan form (fine entry, parallel body, rounded transom) so it
    reads as a chart symbol rather than an icon: a straight-edged triangle bow is the tell of
    a toy.
    """
    kind = str(kind).lower()
    ratio = {"container": 4.6, "tanker": 5.4, "carrier": 4.1, "warship": 7.4}.get(kind)
    if ratio is None:
        return None
    w = int(max(28, w))
    h = int(max(9, round(w / ratio)))
    S = 4
    cw, ch = w * S, h * S
    im = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    entry = 0.20 if kind == "carrier" else 0.15
    p_entry = 1.25 if kind == "carrier" else 0.62

    def half(t: float) -> float:
        if t < entry:
            u = max(0.0, t) / entry
            return 0.5 * (u ** p_entry)
        if t > 0.985:
            return 0.5 * (1.0 - 0.02)
        if t > 0.93:
            u = (1.0 - t) / 0.07
            return 0.5 * (0.80 + 0.20 * (u ** 0.45))
        return 0.5

    n = 48
    top = [(t / n, 0.5 - half(t / n) * 0.94) for t in range(n + 1)]
    bot = [(t / n, 0.5 + half(t / n) * 0.94) for t in range(n, -1, -1)]
    hull = [(x * cw, y * ch) for x, y in top + bot]
    d.polygon(hull, fill=tuple(STEEL) + (255,))
    # deck plate (a touch lighter), leaving a 1.5 px hull margin so the edge reads
    m = 0.055
    top = [(t / n, 0.5 - half(t / n) * 0.94 + m) for t in range(n + 1)]
    bot = [(t / n, 0.5 + half(t / n) * 0.94 - m) for t in range(n, -1, -1)]
    deck = [(x * cw, y * ch) for x, y in top + bot]
    d.polygon(deck, fill=tuple(STEEL_DECK) + (255,))

    if kind == "carrier":
        # angled flight deck: runway dashes down the centreline, island to starboard
        y = ch * 0.5
        for i in range(7):
            x0 = cw * (0.22 + i * 0.098)
            d.rectangle([x0, y - ch * 0.045, x0 + cw * 0.035, y + ch * 0.045],
                        fill=tuple(STEEL_DARK) + (200,))
        d.rectangle([cw * 0.74, ch * 0.10, cw * 0.83, ch * 0.30], fill=tuple(STEEL_DARK) + (245,))
        d.rectangle([cw * 0.74, ch * 0.10, cw * 0.83, ch * 0.30], outline=tuple(STEEL_LIGHT) + (110,),
                    width=max(1, S // 2))
        d.rectangle([cw * 0.50, ch * 0.12, cw * 0.56, ch * 0.24], fill=tuple(STEEL_DARK) + (220,))
        d.line([(cw * 0.12, ch * 0.5), (cw * 0.9, ch * 0.5)], fill=tuple(STEEL_DARK) + (90,),
               width=max(1, S // 2))
    elif kind in ("container", "tanker"):
        if kind == "container":
            x0, x1 = cw * (entry + 0.05), cw * 0.855
            bays = 9
            for b in range(bays):
                xb = x0 + (x1 - x0) * b / bays
                d.line([(xb, ch * 0.22), (xb, ch * 0.78)], fill=tuple(STEEL_DARK) + (120,),
                       width=max(1, S // 2))
            d.line([(x0, ch * 0.5), (x1, ch * 0.5)], fill=tuple(STEEL_DARK) + (90,),
                   width=max(1, S // 2))
        else:
            d.line([(cw * (entry + 0.06), ch * 0.5), (cw * 0.84, ch * 0.5)],
                   fill=tuple(STEEL_DARK) + (170,), width=max(1, S))
            for b in range(4):
                xb = cw * (0.30 + b * 0.14)
                d.line([(xb, ch * 0.26), (xb, ch * 0.74)], fill=tuple(STEEL_DARK) + (140,),
                       width=max(1, S))
        # deckhouse aft (both classes)
        d.rectangle([cw * 0.875, ch * 0.24, cw * 0.945, ch * 0.76], fill=tuple(STEEL_DARK) + (240,))
        d.rectangle([cw * 0.875, ch * 0.24, cw * 0.945, ch * 0.76], outline=tuple(STEEL_LIGHT) + (90,),
                    width=max(1, S // 2))
    else:  # warship
        d.rectangle([cw * 0.56, ch * 0.32, cw * 0.70, ch * 0.68], fill=tuple(STEEL_DARK) + (235,))
        d.ellipse([cw * 0.30, ch * 0.38, cw * 0.38, ch * 0.62], outline=tuple(STEEL_DARK) + (200,),
                  width=max(1, S))
        d.rectangle([cw * 0.84, ch * 0.36, cw * 0.92, ch * 0.64], fill=tuple(STEEL_DARK) + (200,))

    im = im.transpose(Image.FLIP_LEFT_RIGHT)   # bow to the right = 0 deg on screen
    im = im.resize((w, h), Image.LANCZOS)
    # hairline: a soft 1 px inner edge, kept faint so a 20 px-tall hull is not all outline
    a = np.asarray(im.getchannel("A"))
    core = (a > 100).astype(np.uint8)
    if core.any():
        edge = core - cv2.erode(core, np.ones((3, 3), np.uint8))
        e = cv2.GaussianBlur(edge.astype(np.float32), (3, 3), 0.5)[..., None] * 0.75
        arr = np.asarray(im.convert("RGB")).astype(np.float32)
        arr = arr * (1 - e) + np.array(EDGE, np.float32) * e
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
        im.putalpha(Image.fromarray(a))
    return im


def target_ring(ov: Image.Image, glow: Image.Image, x: float, y: float, r: float = 26.0, *,
                col=CREAM, alpha: float = 1.0, ticks: bool = True, width: float = TONE["ring_px"],
                glow_strength: float = 0.28) -> None:
    """A reticle: hairline ring + four ticks + a 2 px hot centre. No neon disc."""
    a = GL.clamp(alpha)
    if a <= 0:
        return
    dg = ImageDraw.Draw(glow)
    dg.ellipse([x - r * 1.5, y - r * 1.5, x + r * 1.5, y + r * 1.5],
               fill=tuple(col) + (int(26 * glow_strength * a),))
    d = ImageDraw.Draw(ov)
    d.ellipse([x - r, y - r, x + r, y + r], outline=tuple(col) + (int(225 * a),), width=max(1, int(width)))
    if ticks:
        t = r * 0.26
        for ang in (0, 90, 180, 270):
            c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
            d.line([(x + c * (r - t), y + s * (r - t)), (x + c * r * 1.16, y + s * r * 1.16)],
                   fill=tuple(col) + (int(225 * a),), width=max(1, int(width)))
    d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=tuple(col) + (int(240 * a),))


def tactical_marker(ov: Image.Image, glow: Image.Image, x: float, y: float, kind: str = "container",
                    *, w: int = 110, angle_deg: float = 0.0, alpha: float = 1.0,
                    ring: bool = False, ring_px: float = 30.0, label: str = "",
                    label_dy: float = 0, label_size: int = 26) -> dict:
    """Plot a hull on the map at a heading; optional reticle and tracked name."""
    a = GL.clamp(alpha)
    hull = tactical_hull(kind, int(w))
    if hull is None or a <= 0:
        return {"drawn": False}
    im = hull
    if abs(angle_deg) > 0.05:
        # screen heading (0 = east, y down): PIL rotates counter-clockwise, so negate
        im = im.rotate(-float(angle_deg), resample=Image.BICUBIC, expand=True)
    if a < 0.999:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    box = GL._paste_rot(ov, im, x, y, 1.0, 0.0, 1.0)
    if ring:
        target_ring(ov, glow, x, y, r=float(ring_px), alpha=a)
    if label:
        docu_label(ov, label, x, y + label_dy, size=int(label_size), tracking=0.12, alpha=a)
    return {"drawn": True, "box_px": list(box), "kind": kind, "w_px": int(w),
            "angle_deg": round(float(angle_deg), 1)}


# ---------------------------------------------------------------- lines
def _bbox(pts, pad: float) -> tuple[int, int, int, int]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (int(math.floor(min(xs) - pad)), int(math.floor(min(ys) - pad)),
            int(math.ceil(max(xs) + pad)), int(math.ceil(max(ys) + pad)))


def thin_line(ov: Image.Image, pts: list, *, width: float = 2.0, col=HAIRLINE, alpha: float = 1.0,
              dashed: bool = False, dash=(14.0, 10.0), arrow: bool = False,
              head_px: float = TONE["arrow_px"]) -> dict:
    """A 1.5-2.5 px sharp polyline with a small open arrowhead, drawn antialiased.

    Drawn into a bbox-sized RGBA tile at 3x and downsampled: PIL's own line is 1 px-hard and
    reads as a video cable, while a fat dark-outlined stroke reads as a game route.
    """
    a = GL.clamp(alpha)
    if a <= 0 or len(pts) < 2:
        return {"drawn": False}
    S = 3
    pad = head_px + width * 3 + 6
    x0, y0, x1, y1 = _bbox(pts, pad)
    x1, y1 = min(W, x1), min(H, y1)
    x0, y0 = max(0, x0), max(0, y0)
    if x1 <= x0 or y1 <= y0:
        return {"drawn": False}
    tile = Image.new("RGBA", ((x1 - x0) * S, (y1 - y0) * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)

    def P(p):
        return ((p[0] - x0) * S, (p[1] - y0) * S)

    wpx = max(1, int(round(width * S)))
    if dashed:
        on, off = float(dash[0]) * S, float(dash[1]) * S
        for i in range(len(pts) - 1):
            p, q = pts[i], pts[i + 1]
            seg = math.hypot(q[0] - p[0], q[1] - p[1]) * S
            if seg <= 0:
                continue
            u = 0.0
            while u < seg:
                v = min(seg, u + on)
                a0 = (p[0] + (q[0] - p[0]) * (u / seg), p[1] + (q[1] - p[1]) * (u / seg))
                a1 = (p[0] + (q[0] - p[0]) * (v / seg), p[1] + (q[1] - p[1]) * (v / seg))
                d.line([P(a0), P(a1)], fill=tuple(col) + (int(235 * a),), width=wpx)
                u += on + off
    else:
        d.line([P(p) for p in pts], fill=tuple(col) + (int(235 * a),), width=wpx, joint="curve")
    if arrow:
        p, q = pts[-2], pts[-1]
        ang = math.atan2(q[1] - p[1], q[0] - p[0])
        hx, hy = float(q[0]), float(q[1])
        spread = math.radians(26)
        for s in (+1, -1):
            tip = (hx - head_px * math.cos(ang + s * spread), hy - head_px * math.sin(ang + s * spread))
            d.line([P((hx, hy)), P(tip)], fill=tuple(col) + (int(235 * a),), width=wpx)
    tile = tile.resize(((x1 - x0), (y1 - y0)), Image.LANCZOS)
    ov.alpha_composite(tile, (x0, y0))
    return {"drawn": True, "box_px": [x0, y0, x1, y1], "width_px": float(width),
            "arrow": bool(arrow), "head_px": float(head_px)}


def leader(ov: Image.Image, p0, p1, text: str = "", *, size: int = 32, tracking: float = 0.12,
           col=CREAM, alpha: float = 1.0, side: str = "auto", gap: float = 8.0,
           elbow: bool = False, ink=None, shadow: dict | None = None) -> dict:
    """A 1 px hairline from a place to its name (an elbow when asked), plus tracked caps."""
    a = GL.clamp(alpha)
    if a <= 0:
        return {"drawn": False}
    d = ImageDraw.Draw(ov)
    pts = [(float(p0[0]), float(p0[1]))]
    if elbow:
        pts.append((float(p0[0]), float(p1[1])))
    pts.append((float(p1[0]), float(p1[1])))
    d.line(pts, fill=tuple(col) + (int(235 * a),), width=1)
    d.ellipse([p0[0] - 2.0, p0[1] - 2.0, p0[0] + 2.0, p0[1] + 2.0], fill=tuple(col) + (int(240 * a),))
    box = None
    if text:
        if side == "auto":
            side = "right" if p1[0] >= p0[0] else "left"
        tx = p1[0] + gap if side == "right" else p1[0] - gap
        anchor = "left" if side == "right" else "right"
        box = docu_label(ov, text, tx, p1[1], size=size, tracking=tracking, alpha=a, anchor=anchor,
                         fill=ink if ink is not None else CREAM, shadow=shadow)
    return {"drawn": True, "pts": [list(map(round, p)) for p in pts], "text_box": list(box) if box else None}
