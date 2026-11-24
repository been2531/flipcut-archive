#!/usr/bin/env python3
"""FlipCut · intuitive unit sprites — 5 unit families, 9 sprites, 100 % code.

The old bible map used a compact "badge" (flag + shield + crossed spears inside
a 40 px disc). At phone scale it read as a road sign, not as an army. This module
draws **bold side-view silhouettes** instead — marching soldiers, a civilian
column, an apostle with staff + scroll, a square-sail galley, a loaded camel
caravan, a wide-hulled merchantman — plus the three arrival pins (clash /
church / kingdom).

Every sprite is built from deterministic vector primitives (PIL paths + a
distance-transform sticker pass), never from raster artwork:

  * body      → flat ink silhouette (dark, so it holds on bright desert)
  * sticker   → cream keyline grown from the body mask by ``OUTLINE`` × sprite
                height, so the same shape separates on dark ocean and relief
  * drop      → soft dark shadow under the keyline
  * accent    → one colour per family: empire colour on army shields/banner,
                ochre packs on civilians/merchants, gold halo/rays on holy
  * figures   → each person is staged as its own sticker, so overlapping ranks
                keep their individual silhouettes instead of melting together

Motion is analytic and cached: ``phase`` is seconds, wraps every ``CYCLE`` (4 s)
and every motion rate divides it, so a 30 fps pass reuses ``STEPS`` frames per
second instead of redrawing. Call ``prewarm`` once per film for zero per-frame
cost.

    from unit_sprites import draw, draw_column, prewarm, KINDS, render
    prewarm(["army", "apostle_sea"], scales=(1.2,))          # ~1 s/frame → ~2 ms
    draw(img, "army", x, y, scale=1.2, phase=t, color=(122, 72, 62))
    draw_column(img, "people", cam, [(31.25, 29.85), (35.2, 31.78)], scale=1.2)

    python3 unit_sprites.py strip     # quick sprite strip for inspection
    python3 unit_sprites.py sheet     # full contact sheet (downloads/)

The sheet builder lives in unit_sheet.py: 1:1 showcase over ocean + desert, then
four in-map 9:16 cuts on the real Bible basemaps with automated overlap /
contrast QC.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

# ------------------------------------------------------------------ style
CREAM = (251, 244, 231)          # sticker keyline
INK = (17, 20, 26)               # silhouette body
INK_SOFT = (43, 48, 57)          # interior detail that never touches the keyline
SHADOW = (3, 5, 9)
GOLD = (240, 191, 100)
GOLD_D = (183, 133, 54)
WARM = (255, 227, 173)
BONE = (222, 212, 190)
SAIL = (208, 200, 181)     # sailcloth, kept below the cream keyline's brightness
SAIL_SEAM = (120, 112, 96)

OUTLINE = 0.052                  # keyline thickness ÷ sprite height
SHADOW_OFF = 0.055               # shadow offset ÷ sprite height
SHADOW_BLUR = 0.030
SS = 4                           # supersample factor before downscale
PAD = 26                         # design-px margin so no sprite ever clips

FAMILIES = {
    "army": "군대", "people": "백성·이주민", "apostle": "인물·사도",
    "merchant": "상인·무역", "event": "도착 사건 핀",
}
KINDS = ("army", "people", "apostle_land", "apostle_sea",
         "merchant_land", "merchant_sea", "clash", "church", "kingdom")
PIN_KINDS = ("clash", "church", "kingdom")

# design box (w, h, anchor_x, anchor_y) in design px at scale 1.0.
# anchor is where the sprite is "planted": feet, keel or pin centre.
SPEC = {
    "army":          (178, 138, 75, 145),
    "people":        (198, 128, 84, 134),
    "apostle_land":  (152, 134, 104, 145),
    "apostle_sea":   (252, 160, 128, 140),
    "merchant_land": (252, 140, 142, 147),
    "merchant_sea":  (234, 150, 119, 132),
    "clash":         (122, 122, 66, 125),
    "church":        (142, 154, 72, 153),
    "kingdom":       (132, 126, 71, 135),
}
HEIGHT_REF = {k: SPEC[k][1] for k in SPEC}


TAU = 2 * math.pi
CYCLE = 4.0                      # phase wraps every 4 s; all motion rates divide it
STEPS = 12                       # motion frames per second (cache granularity)


def _osc(ph: float, rate: float = 1.0) -> float:
    """Periodic motion term: phase is in seconds, rate in cycles/second."""
    return math.sin(TAU * ph * rate)


def _disk(r: int) -> np.ndarray:
    r = max(1, int(r))
    y, x = np.ogrid[-r:r + 1, -r:r + 1]
    return (x * x + y * y) <= r * r


# ------------------------------------------------------------------ pen
class Pen:
    """Draws a sprite twice — body mask (L) and body colour (RGB) — at SS."""

    def __init__(self, w: float, h: float, k: float, ox: float = 0.0, oy: float = 0.0):
        self.k = k
        self.ox, self.oy = ox, oy
        self.w, self.h = w, h
        self.W, self.H = max(2, int(round(w * k))), max(2, int(round(h * k)))
        self.m = Image.new("L", (self.W, self.H), 0)
        self.c = Image.new("RGB", (self.W, self.H), (0, 0, 0))
        self.g = Image.new("L", (self.W, self.H), 0)          # glow mask
        self._dm, self._dc, self._dg = (ImageDraw.Draw(self.m), ImageDraw.Draw(self.c),
                                        ImageDraw.Draw(self.g))

    # -- primitives (design coords in, SS pixels out)
    def _p(self, pts):
        k, ox, oy = self.k, self.ox, self.oy
        return [((x + ox) * k, (y + oy) * k) for x, y in pts]

    def poly(self, pts, color, ring=0.0, ring_color=INK):
        """Filled polygon; ``ring`` grows a keyline of ring_color outside the edge
        (used for light accents so they never melt into the cream sticker)."""
        p = self._p(pts)
        self._dm.polygon(p, fill=255)
        self._dc.polygon(p, fill=ring_color if ring > 0 else color)
        if ring > 0:
            w = max(1, int(round(ring * 2 * self.k)))
            self._dm.polygon(p, outline=255, width=w)
            self._dc.polygon(p, outline=ring_color, width=w)
            self._dm.polygon(p, fill=255)
            self._dc.polygon(p, fill=color)

    def stroke(self, pts, w, color, caps=True, ring=0.0):
        p = self._p(pts)
        wpx = max(1, int(round(w * self.k)))
        if ring > 0:
            self._dm.line(p, fill=255, width=wpx + int(ring * 2 * self.k), joint="curve")
            self._dc.line(p, fill=INK, width=wpx + int(ring * 2 * self.k), joint="curve")
        self._dm.line(p, fill=255, width=wpx, joint="curve")
        self._dc.line(p, fill=color, width=wpx, joint="curve")
        if caps:
            r = w / 2.0
            for x, y in (pts[0], pts[-1]):
                self.disc(x, y, r, color)

    def disc(self, cx, cy, r, color):
        k = self.k
        cx, cy = cx + self.ox, cy + self.oy
        box = [(cx - r) * k, (cy - r) * k, (cx + r) * k, (cy + r) * k]
        self._dm.ellipse(box, fill=255)
        self._dc.ellipse(box, fill=color)

    def ellip(self, cx, cy, rx, ry, color, ring=0.0, rot=0.0):
        if abs(rot) < 1e-6:
            cx, cy = cx + self.ox, cy + self.oy
            box = [(cx - rx) * self.k, (cy - ry) * self.k, (cx + rx) * self.k, (cy + ry) * self.k]
            self._dm.ellipse(box, fill=255)
            self._dc.ellipse(box, fill=INK if ring > 0 else color)
            if ring > 0:
                w = max(1, int(round(ring * 2 * self.k)))
                self._dm.ellipse(box, outline=255, width=w)
                self._dc.ellipse(box, outline=INK, width=w)
                self._dm.ellipse(box, fill=255)
                self._dc.ellipse(box, fill=color)
        else:
            n = 22
            pts = [(cx + math.cos(a) * rx, cy + math.sin(a) * ry) for a in
                   [i * 2 * math.pi / n for i in range(n)]]
            ca, sa = math.cos(rot), math.sin(rot)
            pts = [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca)
                   for x, y in pts]
            self.poly(pts, color, ring)

    def glow(self, cx, cy, r, strength=255):
        cx, cy = cx + self.ox, cy + self.oy
        self._dg.ellipse([(cx - r) * self.k, (cy - r) * self.k, (cx + r) * self.k,
                          (cy + r) * self.k], fill=strength)

    def glow_poly(self, pts, strength=255):
        self._dg.polygon(self._p(pts), fill=strength)

    # -- sticker compose
    def compose(self, ref_h: float, glow_color=WARM, glow_alpha=0.55):
        m = np.asarray(self.m) > 127
        H, W = m.shape
        unit = ref_h * self.k
        r_out = max(2, int(round(OUTLINE * unit)))
        r_sh = max(2, int(round(OUTLINE * 0.85 * unit)))
        off = max(2, int(round(SHADOW_OFF * unit)))
        blur = max(1.0, SHADOW_BLUR * unit)

        dist = ndimage.distance_transform_edt(~m)
        outline = dist <= r_out
        shadow = dist <= r_sh
        shadow = np.roll(np.roll(shadow, off // 2 + 1, axis=0), off, axis=1)

        tile = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = np.asarray(self.g).astype(np.float32) / 255.0
        if g.max() > 0:
            ga = Image.fromarray((np.clip(ndimage.gaussian_filter(g, unit * 0.045), 0, 1)
                                  * 255 * glow_alpha).astype(np.uint8))
            lay = Image.new("RGBA", (W, H), glow_color + (0,))
            lay.putalpha(ga)
            tile = Image.alpha_composite(tile, lay)

        sa = Image.fromarray((ndimage.gaussian_filter(shadow.astype(np.float32), blur)
                              * 165).clip(0, 255).astype(np.uint8))
        lay = Image.new("RGBA", (W, H), SHADOW + (0,))
        lay.putalpha(sa)
        tile = Image.alpha_composite(tile, lay)

        lay = Image.new("RGBA", (W, H), CREAM + (255,))
        lay.putalpha(Image.fromarray((outline * 255).astype(np.uint8)))
        tile = Image.alpha_composite(tile, lay)

        body = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        body.paste(self.c, (0, 0), Image.fromarray((m * 255).astype(np.uint8)))
        tile = Image.alpha_composite(tile, body)

        out = tile.resize((max(1, W // SS), max(1, H // SS)), Image.LANCZOS)
        return out


class Sketch:
    """Collects one Pen per figure so each silhouette keeps its own keyline."""

    def __init__(self, w: float, h: float, k: float):
        self.w, self.h, self.k = w, h, k
        self.pens: list = []

    def pen(self) -> "Pen":
        p = Pen(self.w, self.h, self.k, PAD, PAD)
        self.pens.append(p)
        return p


# ------------------------------------------------------------------ figures
def _p(u, x, y, X, Y, sgn=1.0):
    """figure-space (x right, y up, 0..100 tall) → design px."""
    return (X + sgn * x * u * 0.01, Y - y * u * 0.01)


class Sketch:
    """Collects one Pen per figure so each silhouette keeps its own keyline."""

    def __init__(self, w: float, h: float, k: float):
        self.w, self.h, self.k = w, h, k
        self.pens: list = []

    def pen(self) -> "Pen":
        p = Pen(self.w, self.h, self.k, PAD, PAD)
        self.pens.append(p)
        return p


# ------------------------------------------------------------------ figures
def _p(u, x, y, X, Y, sgn=1.0):
    """figure-space (x right, y up, 0..100 tall) → design px."""
    return (X + sgn * x * u * 0.01, Y - y * u * 0.01)


# --- army ---------------------------------------------------------------
def _soldier(p: Pen, X, Y, u, color, ph=0.0, shield=True, banner=False):
    """Side-view soldier: crested helmet, striding legs, planted spear, shield."""
    bob = -abs(_osc(ph)) * 1.6
    step = _osc(ph)
    g = lambda x, y: _p(u, x, y + bob, X, Y)               # noqa: E731
    # standard behind the figure (leading soldier only)
    if banner:
        p.stroke([g(-30, 16), g(-30, 134)], 3.6, INK)
        p.poly([g(-30, 134), g(-30, 112), g(6, 118), g(-8, 123), g(6, 129), g(-30, 125)], color)
        p.disc(*g(-30, 137), 3.4, color)
    # legs: rear then front
    p.stroke([g(-4, 46), g(-9 - 2 * step, 24), g(-13 - 4 * step, 4)], 9.6, INK)
    p.stroke([g(5, 46), g(9 + 2 * step, 24), g(13 + 4 * step, 4)], 9.6, INK)
    p.ellip(*g(-15 - 4 * step, 2.8), 6.4, 2.8, INK)
    p.ellip(*g(15 + 4 * step, 2.8), 6.4, 2.8, INK)
    # tunic + torso
    p.poly([g(-13, 47), g(13, 50), g(15, 31), g(-15, 29)], INK)
    p.poly([g(-11, 46), g(11, 49), g(12, 73), g(-9, 76)], INK)
    # spear, planted behind the shoulder and angled forward
    a, b = g(-14, 2), g(6, 103)
    p.stroke([a, b], 4.4, INK)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    ln, wd = u * 0.16, u * 0.075
    nx, ny = -math.sin(ang), math.cos(ang)
    p.poly([b, (b[0] - math.cos(ang) * ln + nx * wd / 2, b[1] - math.sin(ang) * ln + ny * wd / 2),
            (b[0] - math.cos(ang) * ln - nx * wd / 2, b[1] - math.sin(ang) * ln - ny * wd / 2)], INK)
    # head + helmet + crest
    p.disc(*g(0, 81), 7.8, INK)
    p.disc(*g(0, 85), 9.6, INK)
    p.poly([g(-10, 84), g(12, 84), g(10, 80), g(-11, 80)], INK)
    p.poly([g(8, 87), g(5, 97), g(-1, 103), g(-10, 104), g(-18, 100), g(-23, 93),
            g(-16, 97), g(-9, 99), g(-3, 96), g(2, 90)], INK)
    # round shield in front of the chest
    if shield:
        p.disc(*g(7, 57), 13.6, color)
        p.stroke([g(7, 46), g(7, 68)], 3.0, CREAM)          # shield emblem: simple cross
        p.stroke([g(-5, 57), g(19, 57)], 3.0, CREAM)
        p.stroke([g(2, 68), g(11, 64)], 5.4, INK)          # arm to the shield rim


ACCENT_STEEL = (233, 225, 207)


# --- people -------------------------------------------------------------
def _civilian(p: Pen, X, Y, u, kind, ph=0.0):
    """Robed walker; kind 0 elder+staff, 1 back-bundle, 2 head-load, 3 child."""
    bob = -abs(_osc(ph)) * 2.0
    step = _osc(ph)
    g = lambda x, y: _p(u, x, y + bob, X, Y)               # noqa: E731
    lean = 6.0 if kind == 0 else 2.0
    # carried load behind the body
    if kind == 1:
        cxx, cyy = g(-14, 56)
        p.ellip(cxx, cyy, u * 0.150, u * 0.170, PACK, ring=2.0)
        p.poly([(cxx - u * 0.12, cyy + u * 0.145), (cxx + u * 0.11, cyy + u * 0.125),
                (cxx + u * 0.11, cyy + u * 0.195), (cxx - u * 0.12, cyy + u * 0.215)],
               PACK_D, ring=1.6)
    # legs / feet
    p.stroke([g(-2, 25), g(-6 - 3 * step, 3)], 7.4, INK)
    p.stroke([g(5, 25), g(9 + 3 * step, 3)], 7.4, INK)
    p.ellip(*g(-8 - 3 * step, 2.6), 5.8, 2.6, INK)
    p.ellip(*g(11 + 3 * step, 2.6), 5.8, 2.6, INK)
    # robe: shoulders → flared hem
    p.poly([g(-10 + lean, 58), g(10 + lean, 60), g(15, 22), g(-15, 20)], INK)
    # head / hood
    hx = lean * 0.6
    p.disc(*g(hx, 68), 8.2, INK)
    p.poly([g(-9 + hx, 72), g(9 + hx, 72), g(8 + hx, 60), g(-9 + hx, 62)], INK)
    if kind == 0:                       # elder: staff + stoop
        p.stroke([g(-15 + lean, 2), g(-11 + lean, 64)], 3.8, INK)
        p.stroke([g(-2 + lean, 56), g(-12 + lean, 50)], 5.2, INK)
    elif kind == 1:                     # strap over the shoulder
        p.stroke([g(-4, 60), g(-14, 44)], 4.0, INK)
    elif kind == 2:                     # head load + balance hand
        cxx, cyy = g(0, 80)
        p.ellip(cxx, cyy, u * 0.160, u * 0.088, PACK, ring=2.0)
        p.stroke([g(-5, 73), g(-8, 58)], 3.8, INK)
        p.stroke([g(6, 62), g(12, 70)], 4.6, INK)
    else:                               # child, hand up
        p.stroke([g(4, 48), g(12, 42)], 4.4, INK)


PACK = (191, 141, 82)
PACK_D = (149, 103, 55)


# --- apostle ------------------------------------------------------------
def _apostle(p: Pen, X, Y, u, ph=0.0, halo=True):
    """Robed traveller: tall staff, scroll, warm halo ring behind the head."""
    bob = -abs(_osc(ph)) * 1.2
    step = _osc(ph)
    g = lambda x, y: _p(u, x, y + bob, X, Y)               # noqa: E731
    if halo:
        cxx, cyy = g(0, 70)
        p.glow(cxx, cyy, u * 0.26, 200)
        r = u * 0.145
        n = 44
        ring = [(cxx + math.cos(2 * math.pi * i / n) * r,
                 cyy + math.sin(2 * math.pi * i / n) * r) for i in range(n + 1)]
        p.stroke(ring, u * 0.036, GOLD)
    # feet + long robe
    p.ellip(*g(-4 - 2 * step, 2.6), 5.4, 2.6, INK)
    p.ellip(*g(6 + 2 * step, 2.6), 5.4, 2.6, INK)
    p.poly([g(-10, 58), g(10, 60), g(14, 4), g(4, 1), g(-13, 3)], INK)
    p.poly([g(-11, 44), g(11, 46), g(15, 3), g(-14, 2)], INK)
    # head + hair
    p.disc(*g(0, 68), 8.0, INK)
    p.poly([g(-8, 72), g(8, 72), g(7, 62), g(-7, 64)], INK)
    # staff arm + staff with crook
    p.stroke([g(9, 56), g(17, 50)], 5.6, INK)
    p.stroke([g(17, 2), g(17, 84)], 4.2, INK)
    p.stroke([g(17, 84), g(12, 88), g(6, 85)], 4.2, INK)
    # scroll in the near hand
    p.ellip(*g(12, 46), 7.4, 3.6, BONE, ring=1.8, rot=-0.40)


# --- camel --------------------------------------------------------------
def _camel(p: Pen, X, Y, u, ph=0.0, load=True):
    """Dromedary with pack saddle + cargo (the caravan's unmistakable read)."""
    bob = -abs(_osc(ph, 0.5)) * 1.2
    sw = _osc(ph, 0.5)
    g = lambda x, y: _p(u, x, y + bob, X, Y)               # noqa: E731
    # legs (far pair thinner)
    p.stroke([g(16, 44), g(18 + 3 * sw, 24), g(20 + 6 * sw, 3)], 7.0, INK)
    p.stroke([g(-16, 44), g(-19 - 3 * sw, 23), g(-21 - 6 * sw, 3)], 7.0, INK)
    p.stroke([g(8, 44), g(10 - 2 * sw, 24), g(11 - 4 * sw, 3)], 6.0, INK_SOFT)
    p.stroke([g(-8, 44), g(-11 + 2 * sw, 23), g(-12 + 4 * sw, 3)], 6.0, INK_SOFT)
    p.ellip(*g(22 + 6 * sw, 2.6), 5.4, 2.6, INK)
    p.ellip(*g(-23 - 6 * sw, 2.6), 5.4, 2.6, INK)
    p.ellip(*g(12 - 4 * sw, 2.4), 4.6, 2.4, INK_SOFT)
    p.ellip(*g(-13 + 4 * sw, 2.4), 4.6, 2.4, INK_SOFT)
    # body, hump
    p.ellip(*g(0, 50), u * 0.235, u * 0.150, INK)
    p.disc(*g(-3, 63), u * 0.105, INK)
    # neck, head, ear
    p.stroke([g(18, 55), g(28, 68), g(31, 83)], 12.0, INK)
    p.stroke([g(31, 84), g(40, 82)], 9.0, INK)                          # head + muzzle
    p.ellip(*g(44, 81), u * 0.042, u * 0.030, INK, rot=0.30)
    p.poly([g(29, 88), g(33, 96), g(26, 91)], INK)                      # ear
    # tail
    p.stroke([g(-22, 58), g(-28, 45)], 3.8, INK)
    if load:
        cxx, cyy = g(-2, 50)
        p.poly([g(-16, 54), g(11, 54), g(13, 71), g(-14, 71)], PACK, ring=2.0)
        p.stroke([g(-14, 60), g(12, 60)], 2.6, INK)
        p.ellip(*g(-2, 74), u * 0.115, u * 0.040, PACK_D, ring=1.8, rot=0.05)
        p.stroke([g(-4, 42), g(-2, 68)], 3.0, INK)


def _handler(p: Pen, X, Y, u, color):
    """Caravan driver: walking, staff, rope to the lead camel."""
    g = lambda x, y: _p(u, x, y, X, Y)                     # noqa: E731
    p.stroke([g(-3, 26), g(-6, 3)], 5.4, INK)
    p.stroke([g(3, 26), g(7, 3)], 5.4, INK)
    p.poly([g(-9, 54), g(9, 55), g(11, 26), g(-11, 26)], INK)
    p.poly([g(-9, 42), g(10, 43), g(12, 24), g(-12, 24)], color)
    p.disc(*g(0, 61), 7.0, INK)
    p.poly([g(-7, 66), g(7, 66), g(6, 56), g(-6, 57)], INK)
    p.stroke([g(8, 47), g(16, 53)], 4.2, INK)
    p.stroke([g(-10, 3), g(-10, 58)], 3.2, INK)


# ------------------------------------------------------------------ sprites
def _draw_army(sk: Sketch, color, phase, variant):
    X, Y = 96, 124
    u = 96.0
    for dx, dy, sc, po, sh, ban in ((-58, -25, 0.66, 2.2, False, False),
                                    (-30, -12, 0.80, 1.1, True, False),
                                    (0, 0, 0.96, 0.0, True, True)):
        bob = -abs(math.sin(phase + po)) * 1.8
        _soldier(sk.pen(), X + dx, Y + dy + bob, u * sc, color, phase + po, sh, ban)


def _draw_people(sk: Sketch, color, phase, variant):
    X, Y = 104, 114
    u = 84.0
    for dx, dy, sc, kind, po in ((-78, -8, 0.82, 1, 2.4),
                                 (-44, -3, 0.94, 0, 1.2),
                                 (-8, 0, 1.0, 2, 0.0),
                                 (26, -3, 0.96, 1, 0.7)):
        _civilian(sk.pen(), X + dx, Y + dy, u * sc, kind, phase + po)
    ch = sk.pen()
    _civilian(ch, X + 52, Y - 2, u * 0.54, 3, phase + 3.1)      # child at the head


def _draw_apostle_land(sk: Sketch, color, phase, variant):
    X, Y = 56, 122
    u = 100.0
    _apostle(sk.pen(), X + 14, Y + 2, u * 0.66, phase + 1.7, halo=False)   # companion
    _apostle(sk.pen(), X + 58, Y, u, phase, halo=True)                      # Paul


def _draw_apostle_sea(sk: Sketch, color, phase, variant):
    p = sk.pen()
    """Single-masted square-sail galley: crescent hull, high prow and stern."""
    u = 100.0
    X, Y = 125, 132
    heel = _osc(phase, 0.25) * 0.035
    bob = abs(_osc(phase, 0.25)) * 1.3

    def g(x, y):
        xx = x * math.cos(heel) - y * math.sin(heel)
        yy = x * math.sin(heel) + y * math.cos(heel)
        return _p(u, xx, yy + bob, X, Y)
    # oars (behind hull)
    for i in range(5):
        x0 = -46 + i * 22
        p.stroke([g(x0, 10), g(x0 - 15, -14)], 5.2, INK)
    # hull: chunky crescent, thick enough to read as a boat
    p.poly([g(-84, 50), g(-56, 43), g(0, 41), g(56, 43), g(84, 50),
            g(90, 38), g(60, 8), g(0, 3), g(-60, 8), g(-90, 38)], INK)
    p.stroke([g(-83, 50), g(-91, 66), g(-85, 75)], 8.0, INK)          # stern post
    p.stroke([g(83, 50), g(91, 66), g(85, 75)], 8.0, INK)             # prow post
    p.disc(*g(77, 36), 3.2, INK)                                       # oculus
    p.stroke([g(-78, 38), g(-99, 2)], 3.8, INK)                        # steering oar
    p.poly([g(-99, 2), g(-106, -12), g(-92, -6)], INK)                 # blade
    # mast + yard + square sail (cloth tone kept clearly off the cream keyline)
    p.stroke([g(0, 40), g(0, 122)], 5.0, INK)
    p.stroke([g(-40, 118), g(40, 118)], 3.6, INK)
    p.poly([g(-33, 116), g(-32, 72), g(0, 66), g(32, 72), g(33, 116)], SAIL, ring=1.2)
    p.stroke([g(-32, 92), g(32, 92)], 4.4, GOLD_D)
    p.disc(*g(0, 124), 3.2, INK)


def _draw_merchant_land(sk: Sketch, color, phase, variant):
    p = sk.pen()
    u = 92.0
    X, Y = 110, 124
    for dx, dy, sc, po in ((22, -9, 0.88, 1.4), (-36, 0, 1.0, 0.0)):
        _camel(p, X + dx, Y + dy, u * sc, phase + po)
    _handler(p, X + 100, Y + 2, u * 0.80, color)
    p.stroke([(X + 98, Y - 44), (X + 66, Y - 42)], 3.0, INK)        # rope
    p.stroke([(X + 60, Y - 40), (X + 30, Y - 40)], 3.0, INK)


def _draw_merchant_sea(sk: Sketch, color, phase, variant):
    p = sk.pen()
    """Wide-hulled cargo vessel: deep round hull, deck cargo, small square sail."""
    u = 100.0
    X, Y = 113, 124
    heel = _osc(phase, 0.25) * 0.026
    bob = abs(_osc(phase, 0.25)) * 1.1

    def g(x, y):
        xx = x * math.cos(heel) - y * math.sin(heel)
        yy = x * math.sin(heel) + y * math.cos(heel)
        return _p(u, xx, yy + bob, X, Y)
    # deep, rounded hull
    p.poly([g(-78, 54), g(-50, 46), g(0, 44), g(50, 46), g(78, 54),
            g(86, 40), g(58, 6), g(0, -2), g(-58, 6), g(-86, 40)], INK)
    p.stroke([g(-78, 52), g(-92, 62), g(-84, 74)], 9.0, INK)            # high stern
    p.stroke([g(78, 52), g(90, 62), g(84, 72)], 8.0, INK)               # prow
    p.stroke([g(-78, 44), g(-94, 12)], 3.8, INK)                        # steering oar
    # deck cargo above the gunwale: crates + amphorae
    p.poly([g(-38, 46), g(-16, 46), g(-16, 62), g(-38, 62)], PACK, ring=2.0)
    p.poly([g(-12, 46), g(6, 46), g(6, 57), g(-12, 57)], PACK_D, ring=1.8)
    for i in range(3):
        cxx, cyy = g(24 + i * 10, 50)
        p.ellip(cxx, cyy, u * 0.050, u * 0.040, BONE, ring=1.5)
        p.stroke([(cxx - u * 0.02, cyy - u * 0.038), (cxx + u * 0.02, cyy - u * 0.038)], 2.0, PACK_D)
    # mast + small square sail, centred on the hull
    p.stroke([g(-2, 46), g(-2, 106)], 4.4, INK)
    p.stroke([g(-32, 102), g(30, 102)], 3.4, INK)
    p.poly([g(-30, 99), g(-28, 66), g(-2, 60), g(26, 66), g(28, 99)], SAIL, ring=1.2)
    p.stroke([g(-29, 82), g(27, 82)], 4.0, GOLD_D)
    p.disc(*g(-2, 109), 2.8, INK)


def _draw_clash(sk: Sketch, color, phase, variant):
    p = sk.pen()
    """Crossed swords over an impact burst."""
    X, Y = 60, 60
    p.glow(X, Y, 44, 150)
    for i in range(8):
        a = i * math.pi / 4 + math.pi / 8
        r1 = 44 if i % 2 == 0 else 34
        p.poly([(X + math.cos(a - 0.20) * 16, Y + math.sin(a - 0.20) * 16),
                (X + math.cos(a) * r1, Y + math.sin(a) * r1),
                (X + math.cos(a + 0.20) * 16, Y + math.sin(a + 0.20) * 16)], GOLD)
    for s in (1, -1):
        a0 = (X - s * 34, Y + 34)
        a1 = (X + s * 30, Y - 30)
        ang = math.atan2(a1[1] - a0[1], a1[0] - a0[0])
        nx, ny = -math.sin(ang), math.cos(ang)
        p.stroke([a0, a1], 8.0, INK)
        p.poly([a1, (a1[0] - math.cos(ang) * 12 + nx * 6, a1[1] - math.sin(ang) * 12 + ny * 6),
                (a1[0] - math.cos(ang) * 12 - nx * 6, a1[1] - math.sin(ang) * 12 - ny * 6)], INK)
        gx, gy = a0[0] + math.cos(ang) * 8, a0[1] + math.sin(ang) * 8
        p.stroke([(gx + nx * 11, gy + ny * 11), (gx - nx * 11, gy - ny * 11)], 5.2, INK)
        p.stroke([(gx - math.cos(ang) * 4, gy - math.sin(ang) * 4),
                  (a0[0] - math.cos(ang) * 12, a0[1] - math.sin(ang) * 12)], 5.0, INK)
        p.disc(a0[0] - math.cos(ang) * 14, a0[1] - math.sin(ang) * 14, 4.0, INK)
    p.disc(X, Y, 5.0, CREAM)


def _draw_church(sk: Sketch, color, phase, variant):
    p = sk.pen()
    """Warm radiant light + basilica beacon with a cross."""
    X, Y = 70, 112
    cx, cy = X, Y - 46
    p.glow(cx, cy, 50, 210)
    for i in range(8):
        a = -math.pi / 2 + i * math.pi / 4
        r0, r1 = 22, (46 if i % 2 == 0 else 36)
        p.poly([(cx + math.cos(a - 0.14) * r0, cy + math.sin(a - 0.14) * r0),
                (cx + math.cos(a) * r1, cy + math.sin(a) * r1),
                (cx + math.cos(a + 0.14) * r0, cy + math.sin(a + 0.14) * r0)], GOLD)
    # chapel: gabled nave + apse
    p.poly([(X - 44, Y + 20), (X - 44, Y - 8), (X - 10, Y - 34), (X + 18, Y - 12),
            (X + 24, Y + 20)], INK)
    p.poly([(X + 18, Y + 20), (X + 18, Y - 12), (X + 38, Y + 2), (X + 38, Y + 20)], INK)
    p.poly([(X - 14, Y + 20), (X - 14, Y + 2), (X - 5, Y - 5), (X + 4, Y + 2),
            (X + 4, Y + 20)], CREAM, ring=1.8)
    # cross above the gable
    p.stroke([(X - 10, Y - 36), (X - 10, Y - 68)], 7.4, INK)
    p.stroke([(X - 25, Y - 51), (X + 5, Y - 51)], 7.4, INK)


def _draw_kingdom(sk: Sketch, color, phase, variant):
    p = sk.pen()
    """Crisp crown standard: three-point crown on a short staff."""
    X, Y = 65, 88
    # crown band
    p.poly([(X - 38, Y + 4), (X + 38, Y + 4), (X + 34, Y - 18), (X - 34, Y - 18)], GOLD)
    p.poly([(X - 38, Y + 4), (X + 38, Y + 4), (X + 37, Y - 3), (X - 37, Y - 3)], GOLD_D)
    # three points with ball tips
    for dx, hgt in ((-30, 20), (0, 30), (30, 20)):
        p.poly([(X + dx - 13, Y - 16), (X + dx, Y - 16 - hgt), (X + dx + 13, Y - 16)], GOLD)
        p.disc(X + dx, Y - 18 - hgt, 4.8, GOLD)
    for dx in (-19, 0, 19):
        p.disc(X + dx, Y - 8, 3.8, CREAM)
    p.poly([(X - 42, Y + 8), (X + 42, Y + 8), (X + 38, Y + 13), (X - 38, Y + 13)], INK)


_DRAW = {
    "army": _draw_army, "people": _draw_people,
    "apostle_land": _draw_apostle_land, "apostle_sea": _draw_apostle_sea,
    "merchant_land": _draw_merchant_land, "merchant_sea": _draw_merchant_sea,
    "clash": _draw_clash, "church": _draw_church, "kingdom": _draw_kingdom,
}

_cache: dict = {}


def render(kind: str, scale: float = 1.0, phase: float = 0.0, color=(150, 118, 78),
           variant: int = 0):
    """Render one sprite. Returns (RGBA tile, (anchor_x, anchor_y) in tile px)."""
    key = (kind, round(scale, 3), round((phase % CYCLE) * STEPS) / STEPS, tuple(color), variant)
    hit = _cache.get(key)
    if hit is not None:
        return hit
    w, h, ax, ay = SPEC[kind]
    k = scale * SS
    sk = Sketch(w + 2 * PAD, h + 2 * PAD, k)
    _DRAW[kind](sk, color, round((phase % CYCLE) * STEPS) / STEPS, variant)
    tile = Image.new("RGBA", (int(round(sk.w * k)) // SS, int(round(sk.h * k)) // SS), (0, 0, 0, 0))
    for pen in sk.pens:
        tile = Image.alpha_composite(tile, pen.compose(HEIGHT_REF[kind]))
    out = (tile, ((ax + PAD) * scale, (ay + PAD) * scale))
    if len(_cache) > 600:
        _cache.clear()
    _cache[key] = out
    return out


def prewarm(kinds=None, scales=(1.0,), color=(150, 118, 78), steps: int = int(CYCLE * STEPS)):
    """Render every phase step up front so a 30 fps pass is pure compositing.

    One walk cycle is under a second, so ``steps`` frames of ``phase`` cover it;
    anything in between reuses the nearest cached step.
    """
    for kind in (kinds or KINDS):
        for sc in scales:
            for i in range(steps):
                render(kind, sc, CYCLE * i / steps, color)
    return len(_cache)


def size(kind: str, scale: float = 1.0):
    tile, (ax, ay) = render(kind, scale)
    return tile.width, tile.height, ax, ay


def draw(img: Image.Image, kind: str, x: float, y: float, scale: float = 1.0,
         phase: float = 0.0, color=(150, 118, 78), variant: int = 0, alpha: float = 1.0):
    """Paste a sprite with its anchor at (x, y). Returns its bbox on ``img``."""
    tile, (ax, ay) = render(kind, scale, phase, color, variant)
    if alpha < 1.0:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: int(v * alpha)))
    px, py = int(round(x - ax)), int(round(y - ay))
    img.alpha_composite(tile, (max(0, px), max(0, py)), (max(0, -px), max(0, -py)))
    return (px + ax * 0.0, py, px + tile.width, py + tile.height)


def geo_draw(img, kind, cam, lon, lat, scale=1.0, **kw):
    x, y = cam.px(lon, lat)
    return draw(img, kind, x, y, scale, **kw)


def draw_column(img, kind, cam, route, scale=1.0, spacing=None, phase=0.0, count=3,
                color=(150, 118, 78), offset=(0.0, 0.0)):
    """March N sprites along a lon/lat polyline (usually a campaign arrow).

    ``spacing`` is in screen px along the route; the tail of the column sits
    behind the head of the arrow so the tip stays visible.
    """
    pts = [cam.px(lon, lat) for lon, lat in route]
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    total = cum[-1]
    if spacing is None:
        spacing = scale * 74
    backs = [spacing * 0.55 + spacing * i for i in range(count)]
    out = []
    for i, back in enumerate(backs):
        target = max(0.0, total - back)
        j = min(len(cum) - 1, max(1, int(np.searchsorted(cum, target))))
        seg = (cum[j] - cum[j - 1]) or 1.0
        f = (target - cum[j - 1]) / seg
        px = pts[j - 1][0] + (pts[j][0] - pts[j - 1][0]) * f + offset[0]
        py = pts[j - 1][1] + (pts[j][1] - pts[j - 1][1]) * f + offset[1]
        sc = scale * (1.0 - 0.10 * i)
        rect = draw(img, kind, px, py, sc, phase + i * 1.3, color, variant=i)
        out.append(dict(rect=rect, scale=round(sc, 3)))
    return out


# ------------------------------------------------------------------ strip / sheet
def _strip(path: Path, scales=(1.0, 2.6)):
    cell_w, gap = 300, 16
    rows = len(scales)
    W = gap + (cell_w + gap) * len(KINDS)
    H = gap + rows * 460
    img = Image.new("RGBA", (W, H), (27, 36, 48, 255))
    d = ImageDraw.Draw(img)
    for r, s in enumerate(scales):
        y0 = gap + r * 460
        for c, kind in enumerate(KINDS):
            x0 = gap + c * (cell_w + gap)
            d.rectangle([x0, y0, x0 + cell_w, y0 + 440], fill=(140, 123, 91))
            d.rectangle([x0, y0, x0 + cell_w // 2, y0 + 440], fill=(27, 36, 48))
            draw(img, kind, x0 + cell_w // 2, y0 + 400, s, 0.6, (122, 72, 62))
            d.text((x0 + 8, y0 + 8), f"{kind} {s:g}x", fill=(255, 255, 255))
    img.convert("RGB").save(path)
    print(path, img.size)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "strip"
    if what == "strip":
        _strip(HERE / "out_bible/unit_strip.png")
    elif what == "sheet":
        import unit_sheet  # noqa: E402
        unit_sheet.build()
