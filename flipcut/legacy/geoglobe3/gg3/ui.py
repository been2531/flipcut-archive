"""Typography, glass HUD panels, pins and small UI ornaments."""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Dict, Sequence, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ASSETS = "/workspace/work/geoglobe3/assets"
FONT_FILES = {
    "kr": f"{ASSETS}/NotoSansKR.ttf",
    "en": f"{ASSETS}/Inter.ttf",
    "mono": f"{ASSETS}/JetBrainsMono.ttf",
}


@lru_cache(maxsize=128)
def font(kind: str, size: int, weight: int = 800, opsz: int = 32) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_FILES[kind], size)
    try:
        if kind == "en":
            f.set_variation_by_axes([opsz, weight])
        else:
            f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def text_mask(text: str, f: ImageFont.FreeTypeFont, spacing: float = 0.0,
              pad: int = 8) -> Tuple[np.ndarray, Tuple[int, int]]:
    """Alpha mask of a text line with optional letter spacing."""
    if spacing == 0.0:
        box = f.getbbox(text)
        w = box[2] + pad * 2
        h = box[3] + pad * 2
        img = Image.new("L", (max(1, w), max(1, h)), 0)
        d = ImageDraw.Draw(img)
        d.text((pad - box[0], pad - box[1]), text, font=f, fill=255)
        return np.asarray(img, np.float32) / 255.0, (pad - box[0], pad - box[1])
    widths = []
    for ch in text:
        b = f.getbbox(ch)
        widths.append(f.getlength(ch))
    total = sum(widths) + spacing * (len(text) - 1)
    box = f.getbbox(text)
    h = box[3] - box[1] + pad * 2
    img = Image.new("L", (int(total) + pad * 2, int(h)), 0)
    d = ImageDraw.Draw(img)
    x = pad
    for ch in text:
        bb = f.getbbox(ch)
        d.text((x - bb[0], pad - box[1]), ch, font=f, fill=255)
        x += f.getlength(ch) + spacing
    return np.asarray(img, np.float32) / 255.0, (pad, pad)


def paste_alpha(dst: np.ndarray, src_rgb, alpha: np.ndarray, x: int, y: int):
    """Alpha-composite src (H,W,3) or a colour broadcast onto dst (float 0..1)."""
    H, W = dst.shape[:2]
    h, w = alpha.shape
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    sx0, sy0 = x0 - x, y0 - y
    a = alpha[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)][..., None]
    src = np.asarray(src_rgb, np.float32)
    if src.ndim == 1:
        s = src.reshape(1, 1, 3)
    elif src.ndim == 2:
        s = src[..., None]
    elif src.shape[0] >= alpha.shape[0] and src.shape[1] >= alpha.shape[1]:
        s = src[sy0:sy0 + (y1 - y0), sx0:sx0 + (x1 - x0)]
        if s.shape[2] == 1:
            s = np.repeat(s, 3, axis=2)
    else:
        s = src
    if s.shape[0] != (y1 - y0) or s.shape[1] != (x1 - x0):
        s = np.broadcast_to(s, ((y1 - y0), (x1 - x0), 3))
    dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + s * a


def draw_text(frame: np.ndarray, text: str, kind: str, size: int, weight: int, xy: Tuple[float, float],
              color=(1, 1, 1), anchor: str = "mm", alpha: float = 1.0, spacing: float = 0.0,
              shadow: float = 0.0, shadow_radius: float = 9.0, shadow_offset=(0, 5),
              glow_color=None, glow_strength: float = 0.0, scale: float = 1.0,
              stroke: float = 0.0, stroke_color=(0, 0, 0)):
    """Draw one line; anchor is relative to the text box (l/c/r + t/m/b)."""
    if alpha <= 0.002:
        return
    f = font(kind, size, weight)
    m, _ = text_mask(text, f, spacing)
    if scale != 1.0:
        nh, nw = int(m.shape[0] * scale), int(m.shape[1] * scale)
        m = cv2.resize(m, (nw, nh), interpolation=cv2.INTER_LINEAR if scale < 1 else cv2.INTER_CUBIC)
    h, w = m.shape
    a = anchor if len(anchor) > 1 else ("c" + anchor)
    ax = {"l": 0.0, "c": 0.5, "r": 1.0, "m": 0.5}.get(a[0], 0.5)
    ay = {"t": 0.0, "m": 0.5, "b": 1.0}.get(a[1], 0.5)
    x = int(round(xy[0] - ax * w))
    y = int(round(xy[1] - ay * h))
    col = np.asarray(color, np.float32)
    if glow_color is not None and glow_strength > 0:
        g = cv2.GaussianBlur(m, (0, 0), max(2.0, size * 0.10)) * glow_strength
        paste_alpha(frame, np.asarray(glow_color, np.float32).reshape(1, 1, 3) * 1.0, g, x, y)
    if stroke > 0:
        k = int(max(1, round(stroke)))
        st_mask = cv2.dilate(m, np.ones((k * 2 + 1, k * 2 + 1), np.float32)) * alpha * 0.85
        paste_alpha(frame, np.asarray(stroke_color, np.float32), st_mask, x, y)
    if shadow > 0:
        sh = cv2.GaussianBlur(m, (0, 0), shadow_radius) * shadow
        paste_alpha(frame, np.zeros((1, 1, 3), np.float32), sh, x + shadow_offset[0], y + shadow_offset[1])
    paste_alpha(frame, col.reshape(1, 1, 3) * np.ones((1, 1, 3), np.float32), m * alpha, x, y)


def measure(text: str, kind: str, size: int, weight: int, spacing: float = 0.0) -> Tuple[int, int]:
    f = font(kind, size, weight)
    m, _ = text_mask(text, f, spacing)
    return m.shape[1], m.shape[0]


# --------------------------------------------------------------------------- glass panel
def rounded_mask(w: int, h: int, radius: int) -> np.ndarray:
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (radius, 0), (w - radius, h), 255, -1)
    cv2.rectangle(m, (0, radius), (w, h - radius), 255, -1)
    for cx, cy in ((radius, radius), (w - radius, radius), (radius, h - radius), (w - radius, h - radius)):
        cv2.circle(m, (cx, cy), radius, 255, -1)
    return m.astype(np.float32) / 255.0


def glass_panel(frame: np.ndarray, x: int, y: int, w: int, h: int, radius: int = 30,
                fill: float = 0.62, tint=(0.02, 0.05, 0.09), blur: float = 22.0,
                border: float = 1.5, border_top=(0.62, 0.92, 1.0), border_alpha=0.55,
                noise: float = 0.025, seed: int = 0, accent: bool = True) -> Tuple[int, int]:
    """Backdrop-blurred rounded panel composited in place. Returns its position."""
    H, W = frame.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    region = frame[y0:y1, x0:x1]
    blurred = cv2.GaussianBlur(region, (0, 0), blur)
    rgb = blurred * (1 - fill) + np.asarray(tint, np.float32).reshape(1, 1, 3) * fill
    rng = np.random.default_rng(seed)
    nz = rng.normal(0, noise, (region.shape[0], region.shape[1], 1)).astype(np.float32)
    rgb = rgb + nz
    mask = rounded_mask(x1 - x0, y1 - y0, radius)[..., None]
    frame[y0:y1, x0:x1] = region * (1 - mask) + rgb * mask

    # hairline border with a vertical gradient
    bm = np.zeros((y1 - y0, x1 - x0), np.float32)
    grad = np.linspace(1.0, 0.06, y1 - y0).astype(np.float32)[:, None]
    outer = rounded_mask(x1 - x0, y1 - y0, radius)
    inner = rounded_mask(max(1, x1 - x0 - 2), max(1, y1 - y0 - 2), max(1, radius - 1))
    pad = np.zeros_like(outer)
    pad[1:-1, 1:-1] = inner
    ring = np.clip(outer - pad, 0, 1)
    ring = cv2.GaussianBlur(ring, (0, 0), 0.7) * grad * border_alpha
    frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - ring[..., None]) + \
        np.asarray(border_top, np.float32).reshape(1, 1, 3) * ring[..., None]

    # inner top highlight (glass sheen)
    sheen = np.zeros((y1 - y0, x1 - x0), np.float32)
    cv2.line(sheen, (radius + 6, 3), (x1 - x0 - radius - 6, 3), 1.0, 2)
    sheen = cv2.GaussianBlur(sheen, (0, 0), 2.5) * 0.30
    frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - sheen[..., None] * 0.0) + \
        np.array([0.55, 0.85, 1.0], np.float32).reshape(1, 1, 3) * sheen[..., None]

    if accent:
        # corner ticks
        L = 22
        t = np.zeros_like(outer)
        for (cx, cy, dx, dy) in ((6, 6, 1, 1), (x1 - x0 - 6, 6, -1, 1),
                                 (6, y1 - y0 - 6, 1, -1), (x1 - x0 - 6, y1 - y0 - 6, -1, -1)):
            cv2.line(t, (cx, cy), (cx + dx * L, cy), 1.0, 2)
            cv2.line(t, (cx, cy), (cx, cy + dy * L), 1.0, 2)
        t = cv2.GaussianBlur(t, (0, 0), 0.6) * 0.55
        frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - t[..., None]) + \
            np.array([0.45, 0.90, 1.0], np.float32).reshape(1, 1, 3) * t[..., None]
    return x, y


# --------------------------------------------------------------------------- pin
def make_pin_sprite(scale: float = 1.0, color=(0.42, 0.86, 1.0)) -> Tuple[np.ndarray, np.ndarray]:
    """RGBA sprite of a glossy 3D map pin; tip at the bottom centre."""
    w, h = int(150 * scale), int(210 * scale)
    cx, tip_y = w // 2, h - 4
    r = int(38 * scale)
    head_y = int(tip_y - 2.05 * r)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx - cx) / r
    dy = (yy - head_y) / r
    body = np.zeros((h, w), np.float32)
    # round head
    body = np.where(dx * dx + dy * dy <= 1.0, 1.0, body)
    # tapered tail from the head down to the tip
    y0 = head_y
    span = tip_y - y0
    rel = np.clip((yy - y0) / span, 0, 1)
    half = r * (1.0 - rel) ** 0.85
    tail = ((yy >= y0) & (yy <= tip_y) & (np.abs(xx - cx) <= half)).astype(np.float32)
    body = np.maximum(body, tail)
    body = cv2.GaussianBlur(body, (0, 0), max(0.6, 1.0 * scale))
    body = np.clip((body - 0.35) * 1.7, 0, 1)

    base = np.asarray(color, np.float32)
    light = np.clip(0.55 + 0.75 * (-dx * 0.5 - dy * 0.72), 0, 1)[..., None]
    rgb = base * (0.30 + 0.85 * light) + light ** 3 * 0.55
    # vertical sheen
    sheen = np.clip(1.0 - np.abs(dx * 0.9 + 0.42) * 2.2, 0, 1)[..., None] * np.clip(1 - rel[..., None] * 2.2, 0, 1)
    rgb = np.clip(rgb + sheen * 0.25, 0, 1)
    rgb = np.clip(rgb * (0.75 + 0.45 * (1 - rel[..., None])), 0, 1)

    alpha = body
    # dark outline: only the outer 2px rim
    hard = (body > 0.5).astype(np.uint8)
    er = cv2.erode(hard, np.ones((5, 5), np.uint8)).astype(np.float32)
    outline = np.clip(body - cv2.GaussianBlur(er, (0, 0), 0.8), 0, 1)[..., None]
    rgb = rgb * (1 - outline) + np.array([0.02, 0.07, 0.11], np.float32) * outline
    # hole
    hd = np.sqrt((xx - cx) ** 2 + (yy - head_y) ** 2) / (r * 0.40)
    hole = np.clip(1.2 - hd, 0, 1)[..., None]
    rgb = rgb * (1 - hole) + np.array([0.03, 0.09, 0.14], np.float32) * hole
    ring = np.clip(1.0 - np.abs(hd - 1.05) * 3.0, 0, 1)[..., None] * 0.7
    rgb = np.clip(rgb + ring * np.array([0.7, 0.95, 1.0], np.float32), 0, 1)
    return rgb.astype(np.float32), alpha.astype(np.float32)


_PIN_CACHE: Dict[float, Tuple[np.ndarray, np.ndarray]] = {}


def draw_pin(frame: np.ndarray, x: float, y: float, scale: float = 1.0, alpha: float = 1.0,
             t: float = 0.0, color=(0.42, 0.86, 1.0), pulse: bool = True):
    """A glossy 3D pin whose tip sits at (x, y) on the map plane."""
    H_, W_ = frame.shape[:2]
    if alpha <= 0.01:
        return
    r = 38 * scale
    # ground shadow
    g = np.zeros((H_, W_), np.float32)
    cv2.ellipse(g, (int(x), int(y)), (int(r * 0.95), int(r * 0.30)), 0, 0, 360, 0.6, -1)
    g = cv2.GaussianBlur(g, (0, 0), 9 * scale)
    frame *= (1 - np.clip(g * 0.85 * alpha, 0, 0.9)[..., None])
    if pulse:
        rings = np.zeros((H_, W_), np.float32)
        for k in range(3):
            ph = (t * 0.5 + k / 3.0) % 1.0
            rr = int(r * (1.0 + 3.0 * ph))
            a = (1 - ph) ** 2.2 * alpha
            cv2.ellipse(rings, (int(x), int(y)), (rr, max(2, int(rr * 0.30))), 0, 0, 360,
                        float(a) * 0.9, max(1, int(2 * scale)), cv2.LINE_AA)
        rings = cv2.GaussianBlur(rings, (0, 0), 1.6)
        frame[:] = fx_screen(frame, rings * 0.75, color)

    if scale not in _PIN_CACHE:
        _PIN_CACHE[scale] = make_pin_sprite(scale, color)
    rgb, a = _PIN_CACHE[scale]
    ph, pw = a.shape
    x0 = int(round(x - pw / 2))
    y0 = int(round(y - ph + 2))
    # glow behind the pin
    gl = np.zeros((H_, W_), np.float32)
    gy0, gy1 = max(0, y0), min(H_, y0 + ph)
    gx0, gx1 = max(0, x0), min(W_, x0 + pw)
    if gy1 > gy0 and gx1 > gx0:
        gl[gy0:gy1, gx0:gx1] = a[gy0 - y0:gy1 - y0, gx0 - x0:gx1 - x0]
    gl = cv2.GaussianBlur(gl, (0, 0), 22 * scale) * 0.7 * alpha
    frame[:] = fx_screen(frame, gl, color)
    paste_alpha(frame, rgb, a * alpha, x0, y0)


def fx_screen(frame: np.ndarray, layer: np.ndarray, color) -> np.ndarray:
    c = np.asarray(color, np.float32).reshape(1, 1, 3)
    add = np.clip(layer, 0, 1)[..., None] * c
    return 1.0 - (1.0 - frame) * (1 - add)


def leader_line(frame: np.ndarray, pts: Sequence[Tuple[float, float]], alpha: float = 0.55,
                color=(0.55, 0.9, 1.0), width: int = 2, dot: bool = True):
    if alpha <= 0.01 or len(pts) < 2:
        return
    H, W = frame.shape[:2]
    m = np.zeros((H, W), np.float32)
    arr = np.round(np.asarray(pts, np.float32)).astype(np.int32)
    cv2.polylines(m, [arr], False, 1.0, width, cv2.LINE_AA)
    if dot:
        cv2.circle(m, tuple(arr[-1]), 5, 1.0, -1, cv2.LINE_AA)
        cv2.circle(m, tuple(arr[0]), 3, 1.0, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), 0.8) * alpha
    frame[:] = frame * (1 - m[..., None]) + np.asarray(color, np.float32).reshape(1, 1, 3) * m[..., None]


# --------------------------------------------------------------------------- v3 additions
def draw_number(frame: np.ndarray, value: float, xy: Tuple[float, float], size: int, weight: int,
                alpha: float = 1.0, color=(1, 1, 1), speed: float = 0.0,
                anchor: str = "lm", glow_color=None, glow_strength: float = 0.0) -> int:
    """Monospaced-feel integer with motion ghosting for the odometer read-out.

    speed is the digits-per-second rate; higher speed smears the glyphs vertically.
    Returns the drawn width in px.
    """
    text = f"{int(round(value)):,}"
    f = font("en", size, weight)
    adv = f.getlength("0")
    width = int(round(adv * len(text)))
    x0 = xy[0]
    if anchor[0] == "c":
        x0 -= width / 2
    elif anchor[0] == "r":
        x0 -= width
    smear = float(np.clip(speed / 3800.0, 0, 1)) * size * 0.10
    if smear > 0.5 and alpha > 0.02:
        for k, off in ((2, -smear), (3, smear)):
            draw_text(frame, text, "en", size, weight, (x0, xy[1] + off), color=color,
                      anchor="lm", alpha=alpha * 0.20, glow_color=color, glow_strength=0.0)
    draw_text(frame, text, "en", size, weight, (x0, xy[1]), color=color, anchor="lm",
              alpha=alpha, glow_color=glow_color, glow_strength=glow_strength)
    return width


def chip(frame: np.ndarray, label: str, xy: Tuple[float, float], alpha: float = 1.0,
         icon: str = "x", accent=(1.0, 0.42, 0.42), font_size: int = 30, pad_x: int = 26,
         mono: bool = True, tracking: float = 2.4) -> Tuple[int, int]:
    """Small dark pill with a struck-out glyph: used for 'no fences / no soldiers'."""
    if alpha <= 0.01:
        return 0, 0
    kind = "mono" if mono else "en"
    f = font(kind, font_size, 700)
    tw = f.getlength(label) + tracking * (len(label) - 1)
    hh = int(font_size * 2.15)
    ww = int(tw + pad_x * 2 + (font_size * 1.2 if icon else 0))
    x = int(xy[0] - ww / 2)
    y = int(xy[1] - hh / 2)
    H_, W_ = frame.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W_, x + ww), min(H_, y + hh)
    if x1 <= x0 or y1 <= y0:
        return 0, 0
    mask = rounded_mask(x1 - x0, y1 - y0, (y1 - y0) // 2)
    region = frame[y0:y1, x0:x1]
    rgb = region * 0.22 + np.array([0.010, 0.030, 0.055], np.float32) * 0.78
    frame[y0:y1, x0:x1] = region * (1 - mask[..., None] * alpha) + rgb * (mask[..., None] * alpha)
    ring = np.clip(mask - np.pad(rounded_mask(max(1, x1 - x0 - 2), max(1, y1 - y0 - 2),
                                              max(1, (y1 - y0) // 2 - 1)), 1), 0, 1)
    ring = cv2.GaussianBlur(ring, (0, 0), 0.6)
    frame[y0:y1, x0:x1] = frame[y0:y1, x0:x1] * (1 - ring[..., None] * alpha) + \
        np.asarray(accent, np.float32).reshape(1, 1, 3) * 0.55 * ring[..., None] * alpha
    tx = x + pad_x
    if icon:
        ix, iy = tx + font_size * 0.36, xy[1]
        rr = font_size * 0.30
        cv2.circle(frame, (int(ix), int(iy)), int(rr), accent, 2, cv2.LINE_AA)
        d = rr * 0.62
        cv2.line(frame, (int(ix - d), int(iy - d)), (int(ix + d), int(iy + d)), accent, 2, cv2.LINE_AA)
        cv2.line(frame, (int(ix - d), int(iy + d)), (int(ix + d), int(iy - d)), accent, 2, cv2.LINE_AA)
        tx += font_size * 1.25
    draw_text(frame, label, kind, font_size, 700, (tx, xy[1] - 1), color=(0.93, 0.97, 1.0),
              anchor="lm", alpha=alpha, spacing=tracking)
    return ww, hh


def cta_pill(frame: np.ndarray, x: float, y: float, alpha: float, t: float) -> None:
    """Subscribe button: white pill, dark label, pulsing ring, sliding arrow."""
    if alpha <= 0.01:
        return
    w, h = 430, 96
    x0, y0 = int(x - w / 2), int(y - h / 2)
    pulse = 0.5 + 0.5 * math.sin(t * 3.2)
    mask = rounded_mask(w, h, h // 2)
    rgb = np.array([0.97, 0.99, 1.0], np.float32).reshape(1, 1, 3)
    H_, W_ = frame.shape[:2]
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(W_, x0 + w), min(H_, y0 + h)
    m = mask[ya - y0:yb - y0, xa - x0:xb - x0][..., None] * alpha
    gloss = (0.55 + 0.45 * np.exp(-((np.arange(yb - ya)[:, None] - (yb - ya) * 0.30) / (0.42 * h)) ** 2))
    frame[ya:yb, xa:xb] = frame[ya:yb, xa:xb] * (1 - m) + rgb * gloss[..., None] * m
    # outer glow ring
    r = int(h * 0.75 + 6 * pulse)
    ring = np.zeros((H_, W_), np.float32)
    cv2.ellipse(ring, (int(x), int(y)), (w // 2 + int(10 + 5 * pulse), r), 0, 0, 360, 0.55, 2, cv2.LINE_AA)
    ring = cv2.GaussianBlur(ring, (0, 0), 3.0) * alpha
    frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(ring[..., None] * np.array([0.55, 0.85, 1.0], np.float32), 0, 1))
    draw_text(frame, "SUBSCRIBE", "en", 34, 800, (x - 26, y + 1), color=(0.03, 0.08, 0.13),
              anchor="mm", alpha=alpha, spacing=1.2)
    ax = x + 130 + 4 * math.sin(t * 4.0)
    cv2.line(frame, (int(ax), int(y)), (int(ax + 26), int(y)), (0.05, 0.12, 0.18), 4, cv2.LINE_AA)
    cv2.line(frame, (int(ax + 26), int(y)), (int(ax + 14), int(y - 11)), (0.05, 0.12, 0.18), 4, cv2.LINE_AA)
    cv2.line(frame, (int(ax + 26), int(y)), (int(ax + 14), int(y + 11)), (0.05, 0.12, 0.18), 4, cv2.LINE_AA)


def draw_pin_drop(frame: np.ndarray, x: float, y: float, lift: float, scale: float = 0.95,
                  alpha: float = 1.0, t: float = 0.0, color=(1.0, 0.30, 0.34),
                  squash: float = 1.0) -> None:
    """3D pin falling from `lift` px above its ground point, with a ground shadow that
    tightens as it lands. squash < 1 flattens the sprite on impact."""
    if alpha <= 0.01:
        return
    H_, W_ = frame.shape[:2]
    gy = y
    r = 38 * scale
    # ground shadow: wide + soft when high, tight + dark when landed
    k = float(np.clip(lift / 520.0, 0, 1))
    sw = r * (1.05 + 1.5 * k)
    sh = max(4.0, r * (0.30 + 0.42 * k) * (0.7 + 0.3 * squash))
    g = np.zeros((H_, W_), np.float32)
    cv2.ellipse(g, (int(x), int(gy)), (int(sw), int(sh)), 0, 0, 360, 1.0, -1)
    g = cv2.GaussianBlur(g, (0, 0), 10 * scale + 14 * k)
    frame *= (1 - np.clip(g * (0.55 - 0.28 * k) * alpha, 0, 0.85)[..., None])
    if lift > 1.0:
        # contact ring stays on the ground while the pin is airborne
        ring = np.zeros((H_, W_), np.float32)
        cv2.ellipse(ring, (int(x), int(gy)), (int(r * 1.15), int(r * 0.36)), 0, 0, 360, 1.0, 1, cv2.LINE_AA)
        ring = cv2.GaussianBlur(ring, (0, 0), 1.4) * 0.25 * alpha
        frame[:] = 1.0 - (1.0 - frame) * (1.0 - np.clip(ring[..., None] * np.asarray(color, np.float32), 0, 1))
    if scale not in _PIN_CACHE:
        _PIN_CACHE[scale] = make_pin_sprite(scale, color)
    rgb, a = _PIN_CACHE[scale]
    if squash != 1.0:
        nh = max(2, int(a.shape[0] * squash))
        rgb = cv2.resize(rgb, (a.shape[1], nh), interpolation=cv2.INTER_LINEAR)
        a = cv2.resize(a, (a.shape[1], nh), interpolation=cv2.INTER_LINEAR)
    ph, pw = a.shape
    ty = y - lift
    x0 = int(round(x - pw / 2))
    y0 = int(round(ty - ph + 2))
    gl = np.zeros((H_, W_), np.float32)
    gy0, gy1 = max(0, y0), min(H_, y0 + ph)
    gx0, gx1 = max(0, x0), min(W_, x0 + pw)
    if gy1 > gy0 and gx1 > gx0:
        gl[gy0:gy1, gx0:gx1] = a[gy0 - y0:gy1 - y0, gx0 - x0:gx1 - x0]
    gl = cv2.GaussianBlur(gl, (0, 0), 22 * scale) * 0.65 * alpha
    frame[:] = fx_screen(frame, gl, color)
    paste_alpha(frame, rgb, a * alpha, x0, y0)


def panel_tag(frame: np.ndarray, label: str, sub: str, xy: Tuple[float, float], alpha: float,
              accent=(0.45, 0.90, 1.0), size: int = 26) -> None:
    """Small HUD readout: mono label + value, hairline rule above."""
    if alpha <= 0.01:
        return
    x, y = xy
    draw_text(frame, label, "mono", size - 6, 600, (x, y), color=(0.55, 0.80, 0.95),
              anchor="lm", alpha=0.85 * alpha, spacing=3.0)
    draw_text(frame, sub, "mono", size, 700, (x, y + size + 8), color=accent,
              anchor="lm", alpha=alpha, spacing=1.5)
