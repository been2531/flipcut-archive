"""Regional base-map plates for the v2 UK test (PLATE input stage).

Replaces the single 4096->8192 world mercator with the three plates baked by
`prep_plates.py` (NASA GIBS Blue Marble Shaded Relief + Bathymetry, public
domain). Each frame is served by the *finest* plate that fully covers the
camera rectangle, so a hd 8-14° frame reads at its native ~300 px/deg instead
of a 20x upsample.

Every plate also ships a land/sea mask rasterised from the same Natural Earth
10m admin-0 polygons the region overlays draw, so the grade's coast and the
drawn coastline are the same line.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent
ARCH = ROOT.parent                     # ggt_template/
BM = ARCH / "assets" / "basemaps"
BASE_MERC = 8192            # the merc size `core.Cam.k` is computed against
PAD = 4                     # the rect must sit this many plate px inside

_PLATES = None
_IMGS = {}
_MASKS = {}


def plates():
    global _PLATES
    if _PLATES is None:
        doc = json.loads((BM / "index.json").read_text())
        # finest first; at equal z the plate covering more ground wins (the world
        # plate and the hemisphere crop are both z4, and only the world one can
        # serve a frame whose west edge crosses the antimeridian)
        _PLATES = sorted(doc["plates"], key=lambda p: (-p["z"], -p["w"] * p["h"]))
    return _PLATES


def _cover(p, cam, fw=1080, fh=1920):
    """Fraction of this frame's rectangle the plate actually carries.

    Only a plate baked from -180..180 (`wrap`) may carry a frame across the
    antimeridian: its x runs the whole world width, so x beyond either edge is
    the other side of the map, not missing data.
    """
    w, h = p["w"], p["h"]
    x0, y0, x1, y1, _ = rect(cam, p, fw, fh)
    if x1 - x0 <= 0 or y1 - y0 <= 0:
        return 0.0
    if p.get("wrap"):
        xw = min(w, x1 - x0)
    else:
        xw = max(0.0, min(x1, w) - max(x0, 0.0))
    yh = max(0.0, min(y1, h) - max(y0, 0.0))
    return (xw * yh) / ((x1 - x0) * (y1 - y0))


def world():
    """The plate baked across the whole world (x wraps by `wp`)."""
    return next((p for p in plates() if p.get("wrap")), None)


def pad_frac(cam, p=None):
    """Share of the frame that would be flat pad fill (no plate carries it)."""
    p = p or pick(cam)
    return max(0.0, 1.0 - _cover(p, cam))


def _f(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2


def _img(p):
    im = _IMGS.get(p["name"])
    if im is None:
        Image.MAX_IMAGE_PIXELS = None
        im = Image.open(BM / f"{p['name']}.jpg").convert("RGB")
        _IMGS[p["name"]] = im
    return im


def _mask(p):
    m = _MASKS.get(p["name"])
    if m is None:
        Image.MAX_IMAGE_PIXELS = None
        m = Image.open(BM / f"{p['name']}_land.png").convert("L")
        _MASKS[p["name"]] = m
    return m


def rect(cam, p, fw=1080, fh=1920):
    """Camera rectangle in plate pixels: (x0, y0, x1, y1) + plate scale.

    `fw`/`fh` are the frame the camera is drawn on; the loupe asks for a disc of
    its own size so the lens can be served by a finer plate than the whole
    1080 x 1920 frame would fit on.
    """
    s = p["wp"] / float(BASE_MERC)
    cx = (cam.lon + 180.0) / 360.0 * p["wp"] - p["ox"]
    cy = _f(cam.lat) * p["wp"] - p["oy"]
    kx = float(getattr(cam, "kx", None) or cam.k)
    ky = float(getattr(cam, "ky", None) or cam.k)
    hw = 0.5 * float(fw) * kx * s
    hh = 0.5 * float(fh) * ky * s
    return cx - hw, cy - hh, cx + hw, cy + hh, s


def pick(cam, fw=1080, fh=1920):
    """Finest plate whose rectangle fully covers the frame (pad included)."""
    ps = plates()
    for p in ps:
        x0, y0, x1, y1, _ = rect(cam, p, fw, fh)
        if p.get("wrap"):
            # x wraps, so only y has to fit
            x_ok = (x1 - x0) <= p["w"]
        else:
            x_ok = x0 >= PAD and x1 <= p["w"] - PAD
        if x_ok and y0 >= PAD and y1 <= p["h"] - PAD:
            return p
    return ps[-1]           # widest plate; a hair of edge repeat at hd > 46


def source(cam, fw=1080, fh=1920):
    """The plate `crop()`/`land()` will read for this camera.

    `pick()` first. If the finest plate cannot carry the whole frame (the frame
    reaches past its edge), the world plate takes over *whole frame* rather than
    letting `_carrier` paint a flat band: mixing a z5 body with a z4 strip puts a
    sharpness seam in the middle of a moving frame, which reads worse than one
    consistent (if coarser) plate. `pad_frac()` reports the residual.
    """
    p = pick(cam, fw, fh)
    if _cover(p, cam, fw, fh) >= 1.0 - 1e-9:
        return p
    w = world()
    # A frame wider than every regional plate must not be painted from the
    # plate that happens to be last in the list. Use whichever plate actually
    # covers more of the rectangle. The world plate wins a full-height view
    # (lat about ±80) that a city plate only clips.
    if w is not None and _cover(w, cam, fw, fh) + 1e-9 >= _cover(p, cam, fw, fh):
        return w
    return p


def which(cam):
    return pick(cam)["name"]


def _carrier(im, x0, y0, x1, y1, fill, wrap_w=0):
    """Integer-pixel crop that *carries* the fractional rect, and that rect.

    PIL crops on whole pixels only. The camera rect is fractional (`rect()`),
    and the old code floored it to ints and resized that integer crop with no
    `box=`, so the subpixel part of the move was thrown away at the crop: a
    camera travelling less than one plate pixel per frame returned the *same*
    crop for two frames (a frozen frame) and then a whole-pixel jump (a 1-frame
    stutter). Measured on the Darien plate, bit-identical crops at 0.067, 0.167,
    1.133, 1.233, 2.600, 2.767 and 2.833 s, each followed by a 1 px kick.

    The integer crop is therefore only a carrier: the fractional rect travels
    alongside it (in the carrier's own coordinates, so a pad offset is already
    folded in) and goes to `resize(box=...)`, which samples the source at the
    true subpixel offsets.
    """
    w, h = im.size
    bx0, by0 = int(math.floor(x0)), int(math.floor(y0))
    bx1, by1 = int(math.ceil(x1)), int(math.ceil(y1))
    bx1 = max(bx1, bx0 + 1)
    by1 = max(by1, by0 + 1)
    if wrap_w and (bx0 < 0 or bx1 > w):
        # antimeridian: the world plate's x is periodic with its own width, so
        # the part past one edge is the map's other side. Paste every wrapped
        # copy that intersects the carrier box; only y may still need pad fill
        # (the poles) — which is why the fill stays as the last resort.
        canvas = Image.new(im.mode, (bx1 - bx0, by1 - by0), fill)
        sy0, sy1 = max(0, by0), min(h, by1)
        for k in (-1, 0, 1):
            if sy1 <= sy0:
                break
            dx0, dx1 = bx0 - k * wrap_w, bx1 - k * wrap_w
            sx0, sx1 = max(0, dx0), min(w, dx1)
            if sx1 > sx0:
                canvas.paste(im.crop((sx0, sy0, sx1, sy1)), (sx0 + k * wrap_w - bx0, sy0 - by0))
        return canvas, (x0 - bx0, y0 - by0, x1 - bx0, y1 - by0)
    if bx0 < 0 or by0 < 0 or bx1 > w or by1 > h:
        canvas = Image.new(im.mode, (bx1 - bx0, by1 - by0), fill)
        sx0, sy0 = max(0, bx0), max(0, by0)
        sx1, sy1 = min(w, bx1), min(h, by1)
        if sx1 > sx0 and sy1 > sy0:
            canvas.paste(im.crop((sx0, sy0, sx1, sy1)), (sx0 - bx0, sy0 - by0))
        piece = canvas
    else:
        piece = im.crop((bx0, by0, bx1, by1))
    return piece, (x0 - bx0, y0 - by0, x1 - bx0, y1 - by0)


def _shrink(piece, fbox, fw=1080):
    """Box-filter a big carrier down first — speed only, not geometry.

    `reduce(k)` maps output pixel i onto input [i*k, (i+1)*k), i.e. it is a pure
    coordinate scale of 1/k, so the rect is divided by the same k and the region
    that lands on the output is unchanged (no re-quantisation: the fractional
    rect is scaled, not rounded).
    """
    k = max(1, int(piece.width / float(fw) / 1.6))
    if k <= 1:
        return piece, fbox
    return piece.reduce(k), tuple(v / k for v in fbox)


def crop(cam, fw=1080, fh=1920):
    """RGB plate for the camera, `fw` x `fh`, sampled at the true subpixel rect."""
    p = source(cam, fw, fh)
    im = _img(p)
    x0, y0, x1, y1, s = rect(cam, p, fw, fh)
    piece, fbox = _carrier(im, x0, y0, x1, y1, (8, 48, 66), p["w"] if p.get("wrap") else 0)
    src = piece.width
    if src > fw * 3:
        piece, fbox = _shrink(piece, fbox, fw)
    return piece.resize((fw, fh), Image.LANCZOS if src > fw else Image.BICUBIC,
                        box=fbox)


def land(cam):
    """Boolean land mask at frame size (True = land)."""
    import numpy as np
    p = source(cam)
    m = _mask(p)
    x0, y0, x1, y1, s = rect(cam, p)
    piece, fbox = _carrier(m, x0, y0, x1, y1, 0, p["w"] if p.get("wrap") else 0)
    a = np.asarray(piece.resize((1080, 1920), Image.BILINEAR, box=fbox))
    return a > 110
