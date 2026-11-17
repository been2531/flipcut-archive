"""fc_panel_util — shared screen-panel chrome + multi-label keep-out helpers for direction / election modules."""
import math
import numpy as np
import skia
from fc_constants import W, H
import ggt_sprites as GS
import ggt_cinema_skills as CS
import fc_actors as FA

_CACHE = {}


def _rounded_panel(w, h, pad=12, rad=22):
    key = (int(w), int(h), pad, rad)
    if key in _CACHE:
        return _CACHE[key]
    arr = np.zeros((h, w, 4), np.uint8)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ix = np.minimum(xx, w - 1 - xx)
    iy = np.minimum(yy, h - 1 - yy)
    inside = (ix >= rad) & (iy >= rad)
    corner = (~inside) & (((ix - rad) ** 2 + (iy - rad) ** 2) <= rad ** 2)
    mask = (inside | corner).astype(np.float32)
    arr[..., 0:3] = (18, 28, 48)
    arr[..., 3] = (mask * 235 + 0.5).astype(np.uint8)
    edge = np.clip(1.0 - np.minimum(ix, iy) / max(rad, 1), 0, 1)
    arr[..., 0] = np.clip(arr[..., 0] + edge * 40, 0, 255)
    arr[..., 1] = np.clip(arr[..., 1] + edge * 55, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] + edge * 70, 0, 255)
    im = skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType)
    _CACHE[key] = im
    return im


def panel_rect(side="right", margin=36, width_frac=0.42, y_frac=0.18, h_frac=0.52):
    pw = int(W * width_frac)
    ph = int(H * h_frac)
    y0 = int(H * y_frac)
    if side == "right":
        x0 = W - margin - pw
    else:
        x0 = margin
    return x0, y0, x0 + pw, y0 + ph


def slide_offset(u, side="right", dist=120.0):
    """u in 0..1: panel slides in from off-screen."""
    k = GS._ee(min(1.0, max(0.0, u)))
    dx = (1.0 - k) * dist * (1.0 if side == "right" else -1.0)
    return dx, 0.0


def draw_panel(cv, rect, al, slide_u=1.0, side="right"):
    x0, y0, x1, y1 = rect
    pw, ph = x1 - x0, y1 - y0
    dx, dy = slide_offset(slide_u, side=side)
    im = _rounded_panel(pw, ph)
    p = skia.Paint(AntiAlias=True, Alphaf=float(min(1.0, al)))
    cv.drawImageRect(im, skia.Rect.MakeXYWH(x0 + dx, y0 + dy, pw, ph), skia.SamplingOptions(skia.FilterMode.kLinear), p)
    return skia.Rect.MakeLTRB(x0 + dx, y0 + dy, x1 + dx, y1 + dy)  # was MakeXYWH(…, x1, y1): content overflowed the panel


def pill_labels(extra_labels, cv, dt, bob, al):
    """Draw dict labels (same schema as FCActor.label) for keep-out registration."""
    for lab in extra_labels or []:
        if not lab or not lab.get("text"):
            continue
        f = lab.get("_font") or GS._font("Fredoka", 700, lab.get("size", 38))
        FA.draw_label(cv, lab, dt, bob, al, f)


def draw_extra_labels(actor, cv, dt, bob, al):
    """extra_labels were registered for keep-out but never drawn; draw them (main label excluded: FA.draw_label does it)."""
    main = getattr(actor, "label", None)
    pill_labels([l for l in getattr(actor, "extra_labels", []) if l != main], cv, dt, bob, al)


def make_label(text, x, y, size=38, delay=0.0, **kw):
    d = dict(text=text, x=x, y=y, size=size, delay=delay, fg=(255, 255, 255), bg=(10, 18, 34), border=(255, 214, 45))
    d.update(kw)
    return d


def register_extra_labels(actor, labels):
    actor.extra_labels = list(labels or [])
