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
CARD_RIM_PX = 1.0               # a 1 px hairline, not a frame: the reference surface edge
CARD_CASE_PX = 1.0              # one dark pixel outside it so a bright desert cannot eat the edge
CARD_RADIUS_PX = 20.0
CARD_PLATE_RGBA = (12, 15, 20, 238)   # deep neutral surface (not a translucent grey box)
HAIRLINE_RGBA = (255, 255, 255, 64)
HAIRLINE_DARK = (0, 0, 0, 130)
SURFACE_RGBA = (11, 14, 19, 236)
ACCENT_RGB = (255, 201, 60)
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


def _tracked(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str,
             font: ImageFont.ImageFont, fill, tracking: float = 1.4) -> float:
    """Letterspaced small caps — the label row of a designed surface, not a caption line."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return x - xy[0]


def _tracked_width(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont,
                   tracking: float = 1.4) -> float:
    return sum(draw.textlength(c, font=font) for c in text) + tracking * max(0, len(text) - 1)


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
    """An archive card on a designed surface: photo, 1 px hairline, tracked caption row.

    The card is one object: a deep neutral surface, a single hairline that reads as an edge
    rather than a frame, the photograph inset by a fixed margin, and the caption set in
    letterspaced small caps under a 2 px accent tick. No drop shadow, no second frame.
    """
    src = Path(src)
    if not src.is_file():
        return (0, 0, 0, 0)
    body_w = int(round(w_px))
    body_h = int(round(body_w * 0.75))
    pad = int(round(7 * SCALE))
    cap_h = int(round((52 if label else 14) * SCALE))
    cw = body_w + 2 * pad
    ch = body_h + 2 * pad + cap_h
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    surface = Image.new("RGBA", (cw, ch), CARD_PLATE_RGBA)
    card.alpha_composite(Image.composite(surface, Image.new("RGBA", (cw, ch), (0, 0, 0, 0)),
                                        _rounded_mask((cw, ch), radius)))
    photo = Image.open(src).convert("RGB")
    card.paste(_cover(photo, (body_w, body_h)), (pad, pad))
    d = ImageDraw.Draw(card)
    if label:
        cap_y = pad + body_h + int(9 * SCALE)
        small = max(1, int(round(2 * SCALE)))
        d.rectangle((pad + int(1 * SCALE), cap_y + int(3 * SCALE),
                     pad + int(1 * SCALE) + small, cap_y + int(19 * SCALE)), fill=ACCENT_RGB + (235,))
        avail = body_w - int(12 * SCALE)
        txt = str(label).upper()
        px_cap = max(14, int(round(body_w * 0.040)))
        while px_cap > 12:
            f = _font(px_cap)
            if _tracked_width(d, txt, f, tracking=1.6 * SCALE) <= avail:
                break
            px_cap -= 1
        f = _font(px_cap)
        while txt and _tracked_width(d, txt + "…", f, tracking=1.6 * SCALE) > avail:
            txt = txt[:-1]
        if txt != str(label).upper():
            txt = txt.rstrip() + "…"
        _tracked(d, (pad + int(9 * SCALE), cap_y), txt, f, INK + (232,), tracking=1.6 * SCALE)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=int(radius), outline=HAIRLINE_DARK,
                        width=max(1, int(round(CARD_CASE_PX * SCALE))))
    d.rounded_rectangle((1, 1, cw - 2, ch - 2), radius=int(radius), outline=HAIRLINE_RGBA,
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
    """A circular magnifier, ringed by a single hairline on a deep surface.

    The measured reference ring is a thick cream band; at 1080 that reads as a donut and hides
    the thing it magnifies. What survives of the measurement is the diameter (388 px @ 720). The
    edge here is one 2 px ivory hairline with a 1 px dark step outside it, and the name rides on
    a surface chip under the circle in letterspaced caps - the same surface language as the
    comparison panel and the photo card.
    """
    if alpha <= 0.003 or view is None:
        return (0, 0, 0, 0)
    d = int(round(RING_OUTER_PX_720 * SCALE * max(0.35, scale)))
    if d < 120:
        return (0, 0, 0, 0)
    band = max(2, int(round(2 * (d / (RING_OUTER_PX_720 * SCALE)))))
    inner = d - 2 * band
    chip_h = int(round(54 * SCALE)) if label else 0
    tile = Image.new("RGBA", (d, d + chip_h + int(round(10 * SCALE))), (0, 0, 0, 0))
    tile.paste(_cover(view.convert("RGB"), (inner, inner)), (band, band), _circle_mask(inner))
    dr = ImageDraw.Draw(tile)
    dr.ellipse((band - 1, band - 1, d - band, d - band), outline=HAIRLINE_DARK, width=1)
    dr.ellipse((band, band, d - 1 - band, d - 1 - band), outline=(236, 240, 246, 232), width=band)
    if label:
        f = _font(int(round(25 * SCALE)))
        tw = _tracked_width(dr, str(label).upper(), f, tracking=1.8 * SCALE)
        chip_w = tw + 40 * SCALE
        chip = Image.new("RGBA", (int(round(chip_w)) + 2, chip_h), (0, 0, 0, 0))
        dc = ImageDraw.Draw(chip)
        dc.rounded_rectangle((0, 0, chip_w + 1, chip_h - 1), radius=int(chip_h * 0.34),
                             fill=SURFACE_RGBA, outline=HAIRLINE_RGBA, width=1)
        _tracked(dc, ((chip_w - tw) / 2, chip_h * 0.30), str(label).upper(), f, INK + (238,),
                 tracking=1.8 * SCALE)
        tile.alpha_composite(chip, (int((d - chip_w) / 2), d + int(round(6 * SCALE))))
    full_h = d + chip_h + int(round(6 * SCALE))
    cy = min(max(margin_px + full_h / 2, centre[1] - chip_h / 2),
             DEVICE_MAX_BOTTOM_FRAC * H - full_h / 2)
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
    d.rectangle((0, 0, bw - 1, bh - 1), outline=HAIRLINE_DARK, width=1)
    d.rectangle((1, 1, bw - 2, bh - 2), outline=(236, 240, 246, 216), width=max(1, int(round(1 * SCALE))))
    a = card.getchannel("A").point(lambda v: int(v * alpha))
    card.putalpha(a)
    ov.alpha_composite(card, (int(x), int(y)))
    return (int(x), int(y), int(x + bw), int(y + bh))


def entry_scale(a: float) -> float:
    """The card's 0.26 s entry: 0.94 -> 1.0 with the reference's exp-out feel."""
    u = max(0.0, min(1.0, a))
    return 0.94 + 0.06 * (1.0 - (1.0 - u) ** 3)
