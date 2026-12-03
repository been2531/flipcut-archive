"""Non-map visual devices from the measured reference set (photo card, ring magnifier, inset).

The three devices exist to break the "one map variation per shot" monotony the reference never
has: GGT's own opener taxonomy is a map pull-out, a 3D object, a wordmark **or a photo card**,
and its locator vocabulary is measured as ``globe / inset / photo_card / scale_bar /
ring_magnifier`` (learned_reference_extras.json -> hook, locators; the measured sizes are
``ring_magnifier_px {outer: 388, ring_px: 72}`` and ``inset_corner_margin_pct: 6.0`` on the 720p
reference frames). This module draws those three, screen-space, in the same ink as the rest of
the episode (cream hairline + dark casing), so a device reads as part of the picture rather than
a sticker.

Everything is data: a beat opts in with an op, e.g.

    - {op: photo_card, src: assets/photos/red_sea_Ever_Given.jpg, at_frac: 0.18,
       until_frac: 0.86, x: 0.5, y: 0.44, size: 0.66, label: "Ever Given, Suez, 2021"}
    - {op: ring_magnifier, at: BAB, zoom: 0.45, at_frac: 0.10, until_frac: 0.92}
    - {op: inset, bbox: [26.0, 2.0, 60.0, 34.0], corner: tr, at_frac: 0.0, until_frac: 1.0}

Drawn sizes are the measured 720p values scaled by the frame height (H / 720), the same rule the
vector border uses; nothing here is hand-tuned per episode.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
REF_FRAME_H = 720.0
SCALE = H / REF_FRAME_H

# ---- measured reference geometry (learned_reference_extras.json -> locators) -------------
RING_OUTER_PX_720 = 388.0
RING_BAND_PX_720 = 72.0
INSET_MARGIN_PCT = 6.0
# Nothing a device draws may reach the caption band: the strip's caption detector reads a second
# line of type there as a double-line caption (motion_strip FAIL, 2026-12-03), and a card in the
# band is over the words the viewer is reading.
DEVICE_MAX_BOTTOM_FRAC = 0.655
INSET_W_PX_720 = 210.0          # corner locator card width (reference locator card)
INSET_ASPECT = 0.82             # width / height
CARD_RIM_PX = 2.0               # cream hairline on a card, matches the vector border ink
CARD_CASE_PX = 4.0              # dark casing under it (keeps the card off a bright desert)
CARD_RADIUS_PX = 22.0
CARD_PLATE_RGBA = (18, 22, 28, 226)
INK = (226, 232, 238)           # the ivory hairline colour of the map borders
CASE = (10, 12, 14)

HERE = Path(__file__).resolve().parent


def _font(px: int) -> ImageFont.ImageFont:
    """The episode's own Inter (the same family every other word on screen uses)."""
    try:
        import ggt_env as GE
        return GE.load_font("inter", int(px), weight=600.0)
    except Exception:  # noqa: BLE001
        pass
    for p in (HERE / "fonts" / "Inter-Variable.ttf", HERE / "fonts" / "Anton-Regular.ttf"):
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), int(px))
            except Exception:  # noqa: BLE001
                continue
    return ImageFont.load_default()


def _fit_text(text: str, max_w: float, px: int):
    """The label at the largest size that still fits the strip, with an ellipsis as a last resort."""
    for size in (px, int(px * 0.92), int(px * 0.84), int(px * 0.76), int(px * 0.68)):
        f = _font(max(12, size))
        w = f.getbbox(text)[2] - f.getbbox(text)[0] if hasattr(f, "getbbox") else len(text) * size * 0.5
        if w <= max_w:
            return [(text, size, f)]
    f = _font(max(12, int(px * 0.68)))
    out = text
    while out and (f.getbbox(out + "…")[2] - f.getbbox(out + "…")[0]) > max_w:
        out = out[:-1]
    return [(out + "…", int(px * 0.68), f)]


def _rounded_mask(size: tuple[int, int], radius: float) -> Image.Image:
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=int(radius), fill=255)
    return m


def _cover(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Scale-and-crop so the photo fills the box without stretching (a stretched photo is AI-looking)."""
    iw, ih = img.size
    tw, th = size
    s = max(tw / iw, th / ih)
    nw, nh = max(tw, int(round(iw * s))), max(th, int(round(ih * s)))
    res = img.resize((nw, nh), Image.Resampling.LANCZOS)
    x = (nw - tw) // 2
    y = (nh - th) // 2
    return res.crop((x, y, x + tw, y + th))


def _paste_card(dst: Image.Image, card: Image.Image, xy: tuple[float, float], alpha: float,
                scale: float = 1.0, radius: float = CARD_RADIUS_PX) -> tuple[int, int, int, int]:
    """Composite a rounded card (with its own dark casing) at ``xy`` = centre."""
    if alpha <= 0.003:
        return (0, 0, 0, 0)
    if abs(scale - 1.0) > 1e-3:
        nw, nh = max(1, int(card.width * scale)), max(1, int(card.height * scale))
        card = card.resize((nw, nh), Image.Resampling.LANCZOS)
        radius = radius * scale
    a = card.getchannel("A").point(lambda v: int(v * alpha))
    card = card.copy()
    card.putalpha(a)
    x = int(round(xy[0] - card.width / 2))
    y = int(round(xy[1] - card.height / 2))
    dst.alpha_composite(card, (x, y))
    return (x, y, x + card.width, y + card.height)


def photo_card(ov: Image.Image, src: Path, centre: tuple[float, float], w_px: float,
               alpha: float, label: str | None = None, scale: float = 1.0,
               radius: float = CARD_RADIUS_PX) -> tuple[int, int, int, int]:
    """A measured archive-card: photo, cream hairline rim over a dark casing, caption strip.

    ``w_px`` is the card body width; the card is 4:3 and the caption strip sits inside the
    card's lower edge, so the device reads as one object and never as loose text.
    """
    src = Path(src)
    if not src.is_file():
        return (0, 0, 0, 0)
    body_w = int(round(w_px))
    body_h = int(round(body_w * 0.75))
    pad = int(round(6 * SCALE))
    cap_h = int(round((46 if label else 0) * SCALE))
    cw = body_w + 2 * pad
    ch = body_h + 2 * pad + cap_h
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    plate = Image.new("RGBA", (cw, ch), CARD_PLATE_RGBA)
    card.alpha_composite(Image.composite(plate, Image.new("RGBA", (cw, ch), (0, 0, 0, 0)),
                                        _rounded_mask((cw, ch), radius)))
    photo = Image.open(src).convert("RGB")
    card.paste(_cover(photo, (body_w, body_h)), (pad, pad))
    d = ImageDraw.Draw(card)
    if label:
        # the caption strip is part of the card: dark band, then the label fitted to its width
        band_y0 = pad + body_h
        d.rectangle((pad, band_y0, pad + body_w, band_y0 + cap_h), fill=(16, 20, 25, 236))
        parts = _fit_text(str(label), body_w - int(10 * SCALE), int(30 * SCALE))
        d.text((pad + int(5 * SCALE), band_y0 + (cap_h - parts[0][1]) / 2), parts[0][0],
               font=parts[0][2], fill=INK + (240,))
    # rim: dark casing then cream hairline, drawn on the rounded outline
    d.rounded_rectangle((1, 1, cw - 2, ch - 2), radius=int(radius),
                        outline=CASE + (200,), width=int(round(CARD_CASE_PX * SCALE)))
    d.rounded_rectangle((int(round(2.5 * SCALE)), int(round(2.5 * SCALE)),
                         cw - 1 - int(round(2.5 * SCALE)), ch - 1 - int(round(2.5 * SCALE))),
                        radius=int(radius), outline=INK + (232,),
                        width=max(1, int(round(CARD_RIM_PX * SCALE))))
    half_h = (card.height * scale) / 2.0
    cy = min(centre[1], DEVICE_MAX_BOTTOM_FRAC * H - half_h)
    return _paste_card(ov, card, (centre[0], cy), alpha, scale=scale, radius=radius)


def _circle_mask(d: int) -> Image.Image:
    m = Image.new("L", (d, d), 0)
    ImageDraw.Draw(m).ellipse((0, 0, d - 1, d - 1), fill=255)
    return m


def ring_magnifier(ov: Image.Image, view: Image.Image, centre: tuple[float, float],
                   alpha: float, label: str | None = None, scale: float = 1.0,
                   margin_px: float = 26.0) -> tuple[int, int, int, int]:
    """A circular magnifier of a tighter map view, ringed in the map's own ivory hairline.

    ``view`` is the magnified map already rendered by the caller at the frame's aspect; this
    crops it to the circle and keeps the place name on its own dark chip *under* the circle, so
    the label never sits on the thing it names and never gets clipped by the ring. ``centre`` is
    clamped inside the frame: a device half off the edge reads as a mistake, not a composition.
    """
    if alpha <= 0.003 or view is None:
        return (0, 0, 0, 0)
    d = int(round(RING_OUTER_PX_720 * SCALE * max(0.35, scale)))
    if d < 120:
        return (0, 0, 0, 0)
    band = max(8, int(round(18 * (d / (RING_OUTER_PX_720 * SCALE)))))
    inner = d - 2 * band
    chip_h = int(round(58 * SCALE)) if label else 0
    tile = Image.new("RGBA", (d, d + chip_h), (0, 0, 0, 0))
    tile.paste(_cover(view.convert("RGB"), (inner, inner)), (band, band), _circle_mask(inner))
    dr = ImageDraw.Draw(tile)
    dr.ellipse((band, band, d - 1 - band, d - 1 - band), outline=(10, 12, 14, 235), width=band + 2)
    dr.ellipse((band, band, d - 1 - band, d - 1 - band), outline=INK + (238,), width=band)
    if label:
        f = _font(int(round(34 * SCALE)))
        tw = dr.textlength(str(label), font=f)
        chip_w = tw + 36
        chip = Image.new("RGBA", (int(round(chip_w)) + 2, chip_h), (0, 0, 0, 0))
        dc = ImageDraw.Draw(chip)
        dc.rounded_rectangle((0, 0, chip_w + 1, chip_h - 2), radius=chip_h // 2,
                             fill=(14, 18, 22, 234), outline=INK + (215,), width=2)
        dc.text((chip_w / 2 - tw / 2, (chip_h - 2) / 2 - f.getbbox("H")[3] / 2 + 3), str(label),
                font=f, fill=INK + (242,))
        tile.alpha_composite(chip, (int((d - chip_w) / 2), d - int(round(10 * SCALE))))
    cy = min(max(margin_px + d / 2, centre[1]), DEVICE_MAX_BOTTOM_FRAC * H - d / 2 - chip_h)
    return _paste_card(ov, tile, (max(margin_px + d / 2, min(W - margin_px - d / 2, centre[0])), cy),
                       alpha, scale=1.0, radius=d / 2)


def inset_card(ov: Image.Image, view: Image.Image, corner: str, alpha: float,
               w_px: float | None = None, scale: float = 1.0,
               box_rect: tuple[float, float, float, float] | None = None) -> tuple[int, int, int, int]:
    """Corner locator: a small wide map with the current view marked, 6 % in from the corner."""
    if alpha <= 0.003 or view is None:
        return (0, 0, 0, 0)
    bw = int(round((w_px or INSET_W_PX_720 * SCALE) * max(0.5, scale)))
    bh = int(round(bw / INSET_ASPECT))
    m = int(round(INSET_MARGIN_PCT / 100.0 * W))
    if corner in ("tr", "br"):
        x = W - m - bw
    else:
        x = m
    if corner in ("bl", "br"):
        y = H - m - bh
    else:
        y = m
    card = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    card.paste(_cover(view.convert("RGB"), (bw, bh)), (0, 0))
    d = ImageDraw.Draw(card)
    if box_rect:
        d.rectangle([int(v) for v in box_rect], outline=(255, 214, 102, 240), width=3)
    d.rectangle((0, 0, bw - 1, bh - 1), outline=CASE + (220,), width=int(round(4 * SCALE)))
    d.rectangle((int(2 * SCALE), int(2 * SCALE), bw - 1 - int(2 * SCALE), bh - 1 - int(2 * SCALE)),
                outline=INK + (230,), width=max(1, int(round(2 * SCALE))))
    a = card.getchannel("A").point(lambda v: int(v * alpha))
    card.putalpha(a)
    ov.alpha_composite(card, (int(x), int(y)))
    return (int(x), int(y), int(x + bw), int(y + bh))


def entry_scale(a: float) -> float:
    """The card's 0.26 s entry: 0.94 -> 1.0 with the reference's exp-out feel."""
    u = max(0.0, min(1.0, a))
    return 0.94 + 0.06 * (1.0 - (1.0 - u) ** 3)
