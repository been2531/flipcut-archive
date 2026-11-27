#!/usr/bin/env python3
"""FlipCut · Civ UI kit — reusable strategy-UI components.

  city_banner(...)   charcoal glass banner + faction stripe + capital star,
                     metallic rim, auto-fit Cinzel text, leader + dot
  glow_border(...)   outer soft faction glow + crisp inner stroke (mask or polygon)
  era_plaque(...)    slim translucent bronze/gold-trimmed ribbon / title plaque
  faction_chip(...)  small era / category chip used by the catalogue

No heavy black boxes: plates are translucent glass with a bronze or faction
hairline, and text always carries a soft shadow so it reads on bright desert.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONTS / "Cinzel-Bold.ttf")
SERIF = str(FONTS / "NotoSerif-Bold.ttf")
ITALIC = str(FONTS / "PlayfairDisplay-Italic-Black.ttf")
MONT_B = str(FONTS / "Montserrat-Bold.ttf")
MONT_SB = str(FONTS / "Montserrat-SemiBold.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"

CREAM = (250, 244, 230)
GOLD = (238, 196, 126)


# --------------------------------------------------------------- text utils
def measure(text, font, tracking=0.0):
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    if tracking == 0:
        box = d.textbbox((0, 0), text, font=font)
        return box[2] - box[0], box[3] - box[1], box[1]
    w = 0.0
    ref = None
    for ch in text:
        box = d.textbbox((0, 0), ch, font=font)
        if ref is None:
            ref = box[3] - box[1]
        w += d.textlength(ch, font=font) + tracking
    return w - (tracking if text else 0), ref or 0, 0


def text_tracked(img, xy, text, size, font_path=CINZEL, color=CREAM,
                 tracking=0.10, stroke=0, stroke_fill=(8, 10, 14, 170),
                 shadow=None, anchor_y="top", anchor_x="left"):
    """Draw letter-spaced text; tracking is a fraction of the font size."""
    font = ImageFont.truetype(font_path, int(size))
    track = tracking * size
    w, h, _ = measure(text, font, track)
    x, y = xy
    if anchor_x == "center":
        x -= w / 2
    elif anchor_x == "right":
        x -= w
    if anchor_y == "mid":
        y -= h / 2
    elif anchor_y == "bottom":
        y -= h
    d = ImageDraw.Draw(img)
    if shadow:
        off, blur, col, a = shadow
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        cx = x
        for ch in text:
            sd.text((cx + off[0], y + off[1]), ch, font=font,
                    fill=col + (a,), stroke_width=stroke, stroke_fill=col + (a,))
            cx += sd.textlength(ch, font=font) + track
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)))
    cx = x
    for ch in text:
        d.text((cx, y), ch, font=font, fill=color,
               stroke_width=stroke, stroke_fill=stroke_fill)
        cx += d.textlength(ch, font=font) + track
    return w, h


# --------------------------------------------------------------- components
def _line(img, pts, color, width):
    ImageDraw.Draw(img).line(pts, fill=color, width=max(1, int(width)), joint="curve")


def city_banner(img, x, y, text, faction=(214, 178, 116), capital=False,
                size=26, below=False, icon=None, offset=0.0, tracking=0.13,
                style="glass", leader=True, text_color=CREAM):
    """Civ city banner. (x, y) is the city point on the map.

    style: "glass" (bridled charcoal) or "parchment" (warm paper for bright maps)
    """
    W, H = img.size
    accent = tuple(int(v) for v in faction[:3])
    pad_x = size * 0.62
    stripe = max(3.0, size * 0.20)
    icon_w = size * 0.95 if (capital or icon) else 0.0
    tw, th, _ = measure(text, ImageFont.truetype(CINZEL, int(size)), tracking * size)
    bw = tw + icon_w + pad_x * 2 + stripe
    bh = th + size * 0.62
    bx = x + offset - bw / 2
    by = (y + size * 1.05) if below else (y - size * 1.05 - bh)
    bx = max(size * 0.5, min(bx, W - bw - size * 0.5))
    by = max(size * 0.6, min(by, H - bh - size * 0.6))

    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)

    # leader from the city dot to the banner
    px = max(bx + stripe + 6, min(bx + bw - 6, x))
    if leader and abs(px - x) > size * 0.5:
        yb = by + 2 if below else by + bh - 2
        _line(lay, [(x, y - (size * 0.34 if below else -size * 0.34)), (px, yb)],
              (10, 12, 16, 140), max(1.0, size * 0.13))
        _line(lay, [(x, y - (size * 0.34 if below else -size * 0.34)), (px, yb)],
              accent + (225,), max(1.0, size * 0.055))
    if below:
        tri = [(px, by + 1), (px - size * 0.26, by - size * 0.34),
               (px + size * 0.26, by - size * 0.34)]
    else:
        tri = [(px, by + bh - 1), (px - size * 0.26, by + bh + size * 0.34),
               (px + size * 0.26, by + bh + size * 0.34)]
    d.polygon(tri, fill=(20, 24, 31, 238), outline=accent + (200,))
    # city point
    d.polygon([(x, y - size * 0.24), (x + size * 0.20, y), (x, y + size * 0.24),
               (x - size * 0.20, y)], fill=accent + (245,), outline=(10, 12, 16, 220))
    d.ellipse([x - size * 0.10, y - size * 0.10, x + size * 0.10, y + size * 0.10],
              fill=(252, 246, 232, 255))

    # plate shadow
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).rounded_rectangle(
        [bx + size * 0.05, by + size * 0.18, bx + bw + size * 0.05, by + bh + size * 0.20],
        radius=size * 0.16, fill=170)
    sh = sh.filter(ImageFilter.GaussianBlur(size * 0.18))
    shl = Image.new("RGBA", (W, H), (3, 4, 7, 0))
    shl.putalpha(sh)
    img.alpha_composite(shl)

    # plate
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    if style == "parchment":
        body = (240, 230, 208, 244)
        edge = (86, 66, 42, 210)
    else:
        body = (20, 24, 31, 238)
        edge = accent + (170,)
    pd.rounded_rectangle([bx, by, bx + bw, by + bh], radius=size * 0.16,
                         fill=body, outline=edge, width=max(1, int(size * 0.045)))
    # faction stripe
    pd.rounded_rectangle([bx + 1, by + 2, bx + stripe + 1, by + bh - 2],
                         radius=size * 0.08, fill=accent + (255,))
    # metallic top rim
    pd.line([(bx + stripe + 4, by + 1), (bx + bw - 4, by + 1)],
            fill=(255, 249, 235, 90), width=max(1, int(size * 0.035)))
    img.alpha_composite(plate)

    # icon
    ix = bx + stripe + pad_x * 0.55
    cy = by + bh / 2
    if capital:
        star = []
        for i in range(10):
            rr = size * 0.26 if i % 2 == 0 else size * 0.11
            a = -math.pi / 2 + i * math.pi / 5
            star.append((ix + size * 0.10 + math.cos(a) * rr, cy + math.sin(a) * rr))
        ImageDraw.Draw(img).polygon(star, fill=(246, 205, 128, 255),
                                    outline=(26, 20, 10, 220))
    elif icon == "cross":
        d2 = ImageDraw.Draw(img)
        d2.rectangle([ix + size * 0.02, cy - size * 0.30, ix + size * 0.13, cy + size * 0.30],
                     fill=(248, 208, 132, 255))
        d2.rectangle([ix - size * 0.12, cy - size * 0.13, ix + size * 0.27, cy - size * 0.02],
                     fill=(248, 208, 132, 255))
    elif icon == "anchor":
        d2 = ImageDraw.Draw(img)
        d2.line([(ix + size * 0.08, cy - size * 0.26), (ix + size * 0.08, cy + size * 0.18)],
                fill=(236, 226, 200, 255), width=max(1, int(size * 0.06)))
        d2.arc([ix - size * 0.13, cy - size * 0.02, ix + size * 0.29, cy + size * 0.32],
               20, 160, fill=(236, 226, 200, 255), width=max(1, int(size * 0.055)))
    elif icon == "coin":
        d2 = ImageDraw.Draw(img)
        d2.ellipse([ix - size * 0.06, cy - size * 0.18, ix + size * 0.26, cy + size * 0.18],
                   fill=(226, 176, 96, 255), outline=(60, 42, 18, 220))
    tx = bx + stripe + pad_x * 0.55 + icon_w
    text_tracked(img, (tx, by + (bh - th) / 2 - th * 0.05), text, size,
                 tracking=tracking, color=(250, 244, 230, 255) if style == "glass" else (36, 28, 20, 255),
                 stroke=max(1, int(size * 0.028)),
                 stroke_fill=(8, 10, 14, 150) if style == "glass" else (255, 250, 235, 120),
                 shadow=((0, size * 0.06), size * 0.10, (0, 0, 0),
                         150 if style == "glass" else 70))
    return (bx, by, bx + bw, by + bh)


def glow_border(img, shape, faction=(176, 212, 240), outer=16, inner=3.0,
                glow=0.55, shine=True, offset=2.0):
    """Civ territory border: soft outer glow + crisp inner stroke.

    shape: L-mode mask image, or a list of (x, y) polygon points.
    """
    W, H = img.size
    accent = tuple(int(v) for v in faction[:3])
    if isinstance(shape, Image.Image):
        mask = shape.convert("L")
        if mask.size != (W, H):
            mask = mask.resize((W, H), Image.LANCZOS)
    else:
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).polygon([(p[0], p[1]) for p in shape], fill=255)

    # outer glow — from the border band only, never the whole shape
    ma0 = np.asarray(mask, dtype=np.int16)
    inner_m = np.asarray(mask.filter(ImageFilter.MinFilter(max(3, int(outer) * 2 + 1))),
                         dtype=np.int16)
    band = np.clip(ma0 - inner_m, 0, 255).astype(np.uint8)
    gl = Image.new("RGBA", (W, H), accent + (0,))
    gl.putalpha(Image.fromarray(band, "L").point(lambda v: int(v * glow * 1.6)))
    gl = gl.filter(ImageFilter.GaussianBlur(max(2.0, outer * 0.5)))
    img.alpha_composite(gl)
    gl2 = Image.new("RGBA", (W, H), accent + (0,))
    gl2.putalpha(Image.fromarray(band, "L").point(lambda v: int(v * glow * 0.7)))
    img.alpha_composite(gl2.filter(ImageFilter.GaussianBlur(max(1.0, outer * 0.12))))
    # dark grounding under the ribbon
    under = Image.new("L", (W, H), 0)
    under.paste(mask.point(lambda v: int(v * 0.42)), (0, int(round(offset))))
    dk = Image.new("RGBA", (W, H), (4, 6, 10, 0))
    dk.putalpha(under.filter(ImageFilter.GaussianBlur(1.2)))
    img.alpha_composite(dk)
    # crisp inner stroke
    ma = np.asarray(mask, dtype=np.int16)
    k = max(3, int(inner) * 2 + 1)
    er = np.asarray(mask.filter(ImageFilter.MinFilter(k)), dtype=np.int16)
    rim = np.clip((ma - er) * 1.6, 0, 255).astype(np.uint8)
    stroke = Image.new("RGBA", (W, H), accent + (255,))
    stroke.putalpha(Image.fromarray(rim, "L"))
    img.alpha_composite(stroke)
    if shine:
        er2 = np.asarray(mask.filter(ImageFilter.MinFilter(3)), dtype=np.int16)
        hair = np.clip((ma - er2) * 0.75, 0, 255).astype(np.uint8)
        sh = Image.new("RGBA", (W, H), (255, 250, 236, 0))
        sh.putalpha(Image.fromarray(hair, "L"))
        img.alpha_composite(sh)


def era_plaque(img, x, y, title, sub=None, faction=(226, 176, 96), size=64,
               tracking=0.16, align="center", width_pad=1.5, style="ribbon",
               sub_size=None, shadow=True):
    """Slim translucent bronze/gold-trimmed plaque — no heavy black box.

    (x, y) is the *centre* of the plaque. Returns its rect.
    """
    W, H = img.size
    accent = tuple(int(v) for v in faction[:3])
    # auto-fit: shrink the type until the plaque fits the frame with a margin
    margin = size * 0.9
    while True:
        f_title = ImageFont.truetype(CINZEL, int(size))
        tw, th, _ = measure(title, f_title, tracking * size)
        sub_size = sub_size or size * 0.40
        f_sub = ImageFont.truetype(MONT_SB, int(sub_size))
        sw, sh_, _ = measure(sub, f_sub, 0.28 * sub_size) if sub else (0, 0, 0)
        bw = max(tw, sw) + size * width_pad
        if bw + margin * 2 <= W or size <= 12:
            break
        size *= 0.94
        sub_size = None
    margin = size * 0.9
    bh = th + (sh_ + sub_size * 1.15 if sub else 0) + size * 0.78
    bx, by = x - bw / 2, y - bh / 2

    if shadow:
        sh = Image.new("L", (W, H), 0)
        ImageDraw.Draw(sh).rounded_rectangle(
            [bx + size * 0.06, by + size * 0.18, bx + bw + size * 0.06, by + bh + size * 0.20],
            radius=size * 0.22, fill=180)
        sl = Image.new("RGBA", (W, H), (4, 5, 8, 0))
        sl.putalpha(sh.filter(ImageFilter.GaussianBlur(size * 0.22)))
        img.alpha_composite(sl)

    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pd = ImageDraw.Draw(plate)
    r = size * 0.22
    # glass body with a warm bronze gradient
    grad = Image.new("RGBA", (int(bw), int(bh)))
    gd = ImageDraw.Draw(grad)
    for i in range(max(1, int(bh))):
        t = i / max(1, bh - 1)
        c = (int(26 + 16 * (1 - t)), int(24 + 12 * (1 - t)), int(22 + 8 * (1 - t)))
        gd.line([(0, i), (bw, i)], fill=c + (int(212 + 16 * (1 - t)),))
    m = Image.new("L", (int(bw), int(bh)), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=r, fill=255)
    plate.paste(grad, (int(bx), int(by)), m)
    pd.rounded_rectangle([bx, by, bx + bw, by + bh], radius=r,
                         outline=accent + (205,), width=max(1, int(size * 0.035)))
    pd.line([(bx + r, by + size * 0.045), (bx + bw - r, by + size * 0.045)],
            fill=(255, 249, 235, 110), width=max(1, int(size * 0.03)))
    # small gold caps
    for cx in (bx - size * 0.10, bx + bw + size * 0.10):
        pd.polygon([(cx, y - size * 0.16), (cx + size * 0.11, y),
                    (cx, y + size * 0.16), (cx - size * 0.11, y)],
                   fill=accent + (235,), outline=(20, 16, 10, 200))
    img.alpha_composite(plate)

    tx = x - tw / 2 if align == "center" else bx + size * width_pad / 2
    ty = by + size * 0.40
    text_tracked(img, (tx, ty), title, size, tracking=tracking,
                 color=(250, 242, 226, 255), stroke=max(1, int(size * 0.035)),
                 stroke_fill=(6, 6, 8, 150),
                 shadow=((0, size * 0.05), size * 0.10, (0, 0, 0), 165))
    if sub:
        sx = x - sw / 2 if align == "center" else tx
        text_tracked(img, (sx, ty + th + sub_size * 1.05), sub, sub_size,
                     font_path=MONT_SB, tracking=0.28, color=accent + (245,),
                     shadow=((0, sub_size * 0.08), sub_size * 0.12, (0, 0, 0), 140))
    return (bx, by, bx + bw, by + bh)


def faction_chip(img, xy, text, color=(226, 176, 96), size=15, pad=None):
    """Tiny rounded chip (era / category labels in the catalogue)."""
    pad = pad or size * 0.55
    f = ImageFont.truetype(MONT_B, int(size))
    w, h, _ = measure(text, f, size * 0.16)
    x, y = xy
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x, y, x + w + pad * 2, y + h + pad * 1.1], radius=size * 0.5,
                        fill=tuple(int(v * 0.26) for v in color) + (210,),
                        outline=color + (200,), width=1)
    text_tracked(img, (x + pad, y + pad * 0.5), text, size, font_path=MONT_B,
                 color=color + (250,), tracking=0.16)
    return (x, y, x + w + pad * 2, y + h + pad * 1.1)
