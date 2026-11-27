"""Visual style helpers: fonts, glow layers, neon lines, pins, label cards, vignette."""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Iterable, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_PATH = "assets/fonts_NotoSansKR.ttf"


@lru_cache(maxsize=64)
def font(size: int, weight: str = "Bold") -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(FONT_PATH, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def text_size(text: str, f: ImageFont.FreeTypeFont) -> Tuple[int, int]:
    box = f.getbbox(text)
    return box[2] - box[0], box[3] - box[1], box


def draw_text(img: Image.Image, xy, text, f, fill=(255, 255, 255, 255), anchor="la",
              shadow: bool = False, shadow_offset=(0, 3), shadow_alpha=150, stroke=0,
              stroke_fill=None):
    d = ImageDraw.Draw(img)
    x, y = xy
    if shadow:
        d.text((x + shadow_offset[0], y + shadow_offset[1]), text, font=f,
               fill=(0, 0, 0, shadow_alpha), anchor=anchor)
    d.text((x, y), text, font=f, fill=fill, anchor=anchor, stroke_width=stroke,
           stroke_fill=stroke_fill)


def glow_layer(size, draw_fn) -> Image.Image:
    """Render with draw_fn onto a half-resolution L mask and blur it."""
    w, h = size
    mask = Image.new("L", (w // 2, h // 2), 0)
    d = ImageDraw.Draw(mask)
    draw_fn(d, 0.5)
    return mask


def blur_upscale(mask: Image.Image, size, radius: float) -> np.ndarray:
    m = mask.filter(ImageFilter.GaussianBlur(radius))
    m = m.resize(size, Image.BILINEAR)
    return np.asarray(m, dtype=np.float32) / 255.0


def add_light(frame: np.ndarray, mask: np.ndarray, color: Sequence[float], intensity: float):
    """frame is (H, W, 3) float32 in 0..1; mask is (H, W) float32."""
    if intensity <= 0.001:
        return
    m = (mask * intensity)[..., None]
    frame += m * np.asarray(color, dtype=np.float32)[None, None, :]


def neon_paths(frame: np.ndarray, polys, color, progress: float = 1.0,
               core_width: float = 3.0, glow: float = 1.0, size=None, casing: bool = True):
    """Draw glowing polylines (all of them) with a single set of blur passes."""
    if progress <= 0:
        return
    h, w = frame.shape[:2]
    size = size or (w, h)
    polys = [np.asarray(p) for p in polys if len(p) >= 2]
    if not polys:
        return

    core = Image.new("L", (w, h), 0)
    dc = ImageDraw.Draw(core)
    casing = Image.new("L", (w // 2, h // 2), 0)
    dk = ImageDraw.Draw(casing)
    inner = Image.new("L", (w // 2, h // 2), 0)
    di = ImageDraw.Draw(inner)
    outer = Image.new("L", (w // 4, h // 4), 0)
    do = ImageDraw.Draw(outer)
    for p in polys:
        pts = [tuple(map(float, q)) for q in p]
        dc.line(pts, fill=255, width=int(round(core_width)), joint="curve")
        di.line([(q[0] * 0.5, q[1] * 0.5) for q in pts], fill=255,
                width=max(1, int(core_width * 0.6)), joint="curve")
        do.line([(q[0] * 0.25, q[1] * 0.25) for q in pts], fill=255,
                width=max(1, int(core_width * 0.5)), joint="curve")
        dk.line([(q[0] * 0.5, q[1] * 0.5) for q in pts], fill=255,
                width=max(2, int(core_width * 1.9)), joint="curve")

    col = np.asarray(color, dtype=np.float32)[None, None, :]

    if casing:
        mc = blur_upscale(casing, (w, h), 2.0)
        frame *= (1.0 - mc[..., None] * 0.55)

    core_arr = np.asarray(core.filter(ImageFilter.GaussianBlur(0.7)), dtype=np.float32) / 255.0
    frame += (core_arr * glow * 1.30)[..., None] * col

    m1 = blur_upscale(inner, (w, h), 6.0 * glow + 2.0)
    frame += (m1 * glow * 0.90)[..., None] * col

    m2 = blur_upscale(outer, (w, h), 9.0)
    frame += (m2 * glow * 0.55)[..., None] * col


def neon_path(frame: np.ndarray, pts: np.ndarray, color, progress: float = 1.0,
              core_width: float = 3.0, glow: float = 1.0, size=None):
    neon_paths(frame, [pts], color, progress, core_width, glow, size)


def ring(frame: np.ndarray, center, radius: float, color, intensity: float = 1.0, width: float = 2.0):
    h, w = frame.shape[:2]
    layer = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(layer)
    x, y = center
    d.ellipse([x - radius, y - radius, x + radius, y + radius], outline=255, width=max(1, int(width)))
    arr = np.asarray(layer.filter(ImageFilter.GaussianBlur(0.8)), dtype=np.float32) / 255.0
    frame += (arr * intensity)[..., None] * np.asarray(color, dtype=np.float32)[None, None, :]


def soft_dot(frame: np.ndarray, center, radius: float, color, intensity: float = 1.0):
    h, w = frame.shape[:2]
    layer = Image.new("L", (w // 2, h // 2), 0)
    d = ImageDraw.Draw(layer)
    x, y = center[0] * 0.5, center[1] * 0.5
    r = max(1.0, radius * 0.5)
    d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    arr = blur_upscale(layer, (w, h), max(2.0, radius * 0.6))
    frame += (arr * intensity)[..., None] * np.asarray(color, dtype=np.float32)[None, None, :]


def label_card(img: Image.Image, xy, title: str, value: str | None = None, accent=(80, 220, 255),
               alpha: int = 215, padding=(22, 16), title_size=34, value_size=54,
               anchor: str = "lt", align: str = "left"):
    """Dark rounded card with an accent bar: `title` small caps over an optional big `value`."""
    ft = font(title_size, "SemiBold")
    fv = font(value_size, "Black") if value else None
    tw, th, _ = text_size(title, ft)
    vw, vh = (0, 0)
    if value:
        vw, vh, _ = text_size(value, fv)
    cw = max(tw, vw) + padding[0] * 2 + 8
    ch = th + vh + padding[1] * 2 + (10 if value else 0)
    x, y = xy
    if "c" in anchor:
        x -= cw / 2
    if "r" in anchor:
        x -= cw
    if "m" in anchor:
        y -= ch / 2
    if "b" in anchor:
        y -= ch

    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle([x, y, x + cw, y + ch], radius=16, fill=(6, 12, 20, alpha))
    d.rounded_rectangle([x, y, x + 6, y + ch], radius=3, fill=accent + (235,))
    d.rounded_rectangle([x, y, x + cw, y + ch], radius=16, outline=accent + (90,), width=2)
    d.text((x + padding[0] + 8, y + padding[1] - 2), title, font=ft, fill=(226, 236, 245, 245))
    if value:
        d.text((x + padding[0] + 8, y + padding[1] + th + 6), value, font=fv, fill=(255, 255, 255, 255))
    img.alpha_composite(layer) if img.mode == "RGBA" else img.paste(layer, (0, 0), layer)


def vignette(w: int, h: int, strength: float = 0.55, power: float = 2.4) -> np.ndarray:
    yy = np.linspace(-1, 1, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1, 1, w, dtype=np.float32)[None, :]
    r = np.sqrt((xx * 1.0) ** 2 + (yy * 0.72) ** 2)
    v = np.clip(1.0 - strength * (r ** power), 0.0, 1.0)
    return v[..., None].astype(np.float32)


def radial_zoom_blur(arr: np.ndarray, amount: float, samples: int = 4) -> np.ndarray:
    """Cheap radial (zoom) motion blur around the frame centre."""
    if amount <= 0.001:
        return arr
    h, w = arr.shape[:2]
    cx, cy = w / 2.0, h / 2.0
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    acc = np.zeros_like(arr)
    for i in range(samples):
        k = 1.0 + amount * (i / max(1, samples - 1))
        sx = cx + (xs - cx) * k
        sy = cy + (ys - cy) * k
        valid = (sx >= 0) & (sx < w - 1) & (sy >= 0) & (sy < h - 1)
        ix = np.clip(sx.astype(np.int32), 0, w - 2)
        iy = np.clip(sy.astype(np.int32), 0, h - 2)
        sampled = arr[iy, ix]
        acc += np.where(valid[..., None], sampled, arr)
    return acc / samples
