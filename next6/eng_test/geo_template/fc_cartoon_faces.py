"""fc_cartoon_faces — original vector country-face overlays (World Ji Ke style); spec flag cartoon_faces: true required."""
import math
import numpy as np
import skia
from fc_constants import clamp
import ggt_sprites as GS
import fc_actors as FA
from fc_geo import sc as _sc

EXPRESSIONS = ("neutral", "shocked", "smug", "sad", "happy")
_FACE = {}


def _face_sprite(expr, n=96):
    key = (expr, n)
    if key in _FACE:
        return _FACE[key]
    arr = np.zeros((n, n, 4), np.uint8)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    cx, cy = n / 2, n / 2
    rr = np.hypot(xx - cx, yy - cy) / (n * 0.48)
    mask = np.clip(1.0 - rr, 0, 1) ** 1.2
    arr[..., 0:3] = (250, 235, 210)
    arr[..., 3] = (mask * 255).astype(np.uint8)
    ex = int(n * 0.32)
    ey = int(n * 0.38)
    for dx in (-ex, ex):
        arr[int(cy - 6): int(cy + 6), int(cx + dx - 5): int(cx + dx + 5), 0:3] = (30, 30, 40)
        arr[int(cy - 6): int(cy + 6), int(cx + dx - 5): int(cx + dx + 5), 3] = 255
    mouth_y = int(cy + n * 0.18)
    if expr == "happy":
        arr[mouth_y: mouth_y + 8, int(cx - 14): int(cx + 14), 0:3] = (180, 60, 60)
    elif expr == "sad":
        arr[mouth_y: mouth_y + 6, int(cx - 12): int(cx + 12), 0:3] = (80, 80, 100)
    elif expr == "shocked":
        arr[int(cy + n * 0.12): int(cy + n * 0.22), int(cx - 8): int(cx + 8), 0:3] = (40, 40, 50)
    elif expr == "smug":
        arr[mouth_y: mouth_y + 5, int(cx - 10): int(cx + 14), 0:3] = (120, 70, 70)
    else:
        arr[mouth_y: mouth_y + 4, int(cx - 10): int(cx + 10), 0:3] = (90, 90, 100)
    im = skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType)
    _FACE[key] = im
    return im


def draw_face(cv, x, y, r, expr, al, view_km=None):
    """Scale with zoom: r grows when view is wider."""
    if view_km and view_km > 0:
        r = r * clamp(800.0 / view_km, 0.45, 1.8)
    im = _face_sprite(expr if expr in EXPRESSIONS else "neutral", 128)
    cv.drawImageRect(im, skia.Rect.MakeXYWH(x - r, y - r, 2 * r, 2 * r), skia.SamplingOptions(skia.FilterMode.kLinear),
                     skia.Paint(Alphaf=float(min(1.0, al))))


class CartoonCountryFaceFX(FA.FCActor):
    """Face anchored to country centroid; expression in EXPRESSIONS; optional party_icon 'donkey'|'elephant' (neutral icons)."""
    z = 38
    phenomenon = True

    def __init__(s, t0, t1, at, expression="neutral", size_px=72, party_icon=None, **kw):
        kw.setdefault("fi", 0.12)
        kw.setdefault("fo", 0.18)
        super().__init__(t0, t1, **kw)
        s.at = tuple(at)
        s.expression = expression
        s.size_px = float(size_px)
        s.party_icon = party_icon

    def draw(s, cv, view, t):
        al = s.env(t)
        if not al:
            return
        dt = t - s.t0
        x, y = _sc(view, s.at)
        vk = view[2] if view is not None else 800.0
        draw_face(cv, x, y + s.bobv(dt), s.size_px, s.expression, al, view_km=vk)
        if s.party_icon in ("donkey", "elephant"):
            off = 48 if s.party_icon == "donkey" else -48
            col = (72, 118, 198) if s.party_icon == "donkey" else (198, 92, 92)
            FA.glow_dot(cv, x + off, y - 20, 22, col, al * 0.6)
        FA.draw_label(cv, s.label, dt, s.bobv(dt), al, s.f_lab)
