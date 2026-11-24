"""incheon/typo.py
Poppins-Bold typography on a numpy RGB frame, with the 4-5px ink stroke the
brief calls for. Sprites are cached, so a frame only pays for a paste.
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = "/workspace/globe_flip/assets/fonts/Poppins-Bold.ttf"
FONT_SEMI = "/workspace/globe_flip/assets/fonts/Poppins-SemiBold.ttf"

GOLD = (255, 210, 77)        # #ffd24d
WHITE = (255, 255, 255)
CRIMSON = (224, 36, 56)      # #e02438
INK = (7, 11, 18)
STEEL = (176, 198, 214)

_font_cache: dict = {}
_sprite_cache: dict = {}


def font(size: int, semi: bool = False):
    key = (size, semi)
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(FONT_SEMI if semi else FONT_PATH, size)
    return _font_cache[key]


def text_size(s: str, size: int, stroke: int = 4, spacing: float = 0.0, semi: bool = False):
    f = font(size, semi)
    w = f.getlength(s) + spacing * max(0, len(s) - 1)
    asc, desc = f.getmetrics()
    return int(round(w + stroke * 2)), int(round(asc + desc + stroke * 2))


def _sprite(s: str, size: int, color, stroke: int, stroke_fill, spacing: float, semi: bool):
    key = (s, size, color, stroke, stroke_fill, round(spacing, 2), semi)
    if key in _sprite_cache:
        return _sprite_cache[key]
    w, h = text_size(s, size, stroke, spacing, semi)
    im = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = font(size, semi)
    x = stroke
    y = stroke
    if spacing:
        for ch in s:
            d.text((x, y), ch, font=f, fill=(*color, 255), stroke_width=stroke,
                   stroke_fill=(*stroke_fill, 255) if stroke else None)
            x += f.getlength(ch) + spacing
    else:
        d.text((x, y), s, font=f, fill=(*color, 255), stroke_width=stroke,
               stroke_fill=(*stroke_fill, 255) if stroke else None)
    arr = np.asarray(im)
    _sprite_cache[key] = arr
    return arr


def paste_alpha(frame: np.ndarray, rgb: np.ndarray, alpha: np.ndarray, x: int, y: int):
    """Alpha-composite an RGB + alpha patch at (x, y), clipping to the frame."""
    H, W = frame.shape[:2]
    ph, pw = alpha.shape
    x0, y0 = int(x), int(y)
    x1, y1 = x0 + pw, y0 + ph
    sx0, sy0 = max(0, -x0), max(0, -y0)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(W, x1), min(H, y1)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sub_a = alpha[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)]
    sub_c = rgb[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)]
    if sub_a.dtype != np.float32:
        sub_a = sub_a.astype(np.float32) / 255.0
    region = frame[dy0:dy1, dx0:dx1].astype(np.float32)
    region *= (1.0 - sub_a[..., None])
    region += sub_c.astype(np.float32) * sub_a[..., None]
    frame[dy0:dy1, dx0:dx1] = np.clip(region, 0, 255).astype(np.uint8)


def text(frame: np.ndarray, s: str, xy, size: int, color=WHITE, anchor="mm",
         stroke: int = 4, stroke_fill=INK, alpha: float = 1.0, spacing: float = 0.0,
         semi: bool = False, box=None, shadow: bool = True):
    """Draws text; returns the bbox it occupies (x0, y0, x1, y1) for the QA gate."""
    if alpha <= 0.01 or not s:
        return None
    spr = _sprite(s, size, color, stroke, stroke_fill, spacing, semi)
    ph, pw = spr.shape[:2]
    x, y = xy
    if anchor[0] == "l":
        x0 = x
    elif anchor[0] == "r":
        x0 = x - pw
    else:
        x0 = x - pw / 2
    if anchor[1] == "t":
        y0 = y
    elif anchor[1] == "b":
        y0 = y - ph
    elif anchor[1] == "a":       # alphabetic baseline-ish (visual centre of caps)
        y0 = y - size * 0.36
    else:
        y0 = y - ph / 2
    a = spr[..., 3].astype(np.float32) / 255.0 * float(np.clip(alpha, 0, 1))
    # report the ink box, not the padded sprite box (keeps stacked lines distinct)
    ink = spr[..., 3] > 8
    if ink.any():
        rows = np.where(ink.any(1))[0]
        cols = np.where(ink.any(0))[0]
        ix0, iy0 = int(cols[0]), int(rows[0])
        ix1, iy1 = int(cols[-1]) + 1, int(rows[-1]) + 1
    else:
        ix0, iy0, ix1, iy1 = 0, 0, pw, ph
    if shadow:
        import cv2
        sh = cv2.GaussianBlur(a, (0, 0), max(3.0, size * 0.11)) * 0.72
        paste_alpha(frame, np.zeros_like(spr[..., :3]), sh, int(round(x0)), int(round(y0 + max(2, size * 0.05))))
    paste_alpha(frame, spr[..., :3], a, int(round(x0)), int(round(y0)))
    bb = (int(x0) + ix0, int(y0) + iy0, int(x0) + ix1, int(y0) + iy1)
    if box is not None:
        box.append(bb)
    return bb


def hairline(frame: np.ndarray, x0, y0, x1, y1, color=GOLD, alpha=0.7, thick=2):
    H, W = frame.shape[:2]
    tmp = np.zeros((H, W), np.uint8)
    import cv2
    cv2.line(tmp, (int(x0), int(y0)), (int(x1), int(y1)), 255, thick, cv2.LINE_AA)
    a = (tmp.astype(np.float32) / 255.0 * alpha)[..., None]
    frame[:] = (frame * (1 - a) + np.asarray(color, np.float32) * a).astype(np.uint8)


def rule(frame: np.ndarray, x0, x1, y, color=GOLD, alpha=0.55, thick=2):
    """A thin rule that fades out at both ends - the 'no crude box' separator."""
    H, W = frame.shape[:2]
    xs = np.arange(int(x0), int(x1))
    if len(xs) == 0:
        return
    t = (xs - x0) / max(1, (x1 - x0))
    f = np.sin(np.pi * np.clip(t, 0, 1)) ** 1.4 * alpha
    y0 = max(0, int(y))
    y1 = min(H, int(y) + thick)
    band = frame[y0:y1, xs[0]:xs[-1]].astype(np.float32)
    a = f.reshape(1, -1, 1)[:, :band.shape[1], :]
    band = band * (1 - a) + np.asarray(color, np.float32).reshape(1, 1, 3) * a
    frame[y0:y1, xs[0]:xs[-1]] = np.clip(band, 0, 255).astype(np.uint8)
