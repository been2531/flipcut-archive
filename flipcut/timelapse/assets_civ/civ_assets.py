#!/usr/bin/env python3
"""FlipCut · Civ asset bank — runtime library.

Drop any asset from ``manifest.json`` onto any map with a Civilization-style
tilted faction base ring and a real contact shadow:

    from civ_assets import compose_unit, load_asset
    compose_unit(plate, "unit_army_rome", 640, 980, "rome", scale=0.9)

Everything is resolution independent: the plate can be 1080×1920, 1620×2880 or
a 512 catalogue swatch, and the ring / shadow scale with the sprite.

Other helpers
  compose_unit(...)      sprite + optional ring + contact shadow, anchor at feet
  place_column(...)      a staggered 2–3 piece formation of the same unit
  ring(...)              just the Civ base ring (for hand-placed cases)
  contact_shadow(...)    just the grounded shadow
  route(...)             dashed / chevroned movement line with a soft glow
  tint_sprite(...)       re-light a sprite to a faction's warm grade
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "manifest.json"

CANVAS = 512
GROUND_X, GROUND_Y = 256, 488

DEFAULT_DEEP = (36, 30, 24)
DEFAULT_WASH = (96, 78, 50)

_cache: dict[str, Image.Image] = {}
_manifest = None


# ------------------------------------------------------------------ manifest
def manifest() -> dict:
    global _manifest
    if _manifest is None:
        _manifest = json.loads(MANIFEST.read_text())
    return _manifest


def info(asset_id: str) -> dict:
    for e in manifest()["assets"]:
        if e["id"] == asset_id:
            return e
    raise KeyError(asset_id)


def load_asset(asset_id: str) -> Image.Image:
    if asset_id not in _cache:
        _cache[asset_id] = Image.open(HERE / "assets" / f"{asset_id}.png").convert("RGBA")
    return _cache[asset_id]


def scaled(asset_id: str, scale: float) -> Image.Image:
    key = f"{asset_id}@{scale:.4f}"
    if key not in _cache:
        im = load_asset(asset_id)
        if abs(scale - 1.0) < 1e-6:
            _cache[key] = im
        else:
            w = max(1, int(round(im.width * scale)))
            h = max(1, int(round(im.height * scale)))
            _cache[key] = im.resize((w, h), Image.LANCZOS)
    return _cache[key]


def colour(faction) -> tuple:
    if isinstance(faction, (tuple, list)):
        return tuple(int(v) for v in faction[:3])
    from specs import FACTIONS
    return FACTIONS.get(faction, (214, 178, 116))


def ramp(faction):
    if isinstance(faction, (tuple, list)):
        c = colour(faction)
        return tuple(int(v * 0.32) for v in c), tuple(int(v * 0.68) for v in c)
    from specs import FACTION_RAMP
    return FACTION_RAMP.get(faction, (DEFAULT_DEEP, DEFAULT_WASH))


# ------------------------------------------------------------------ ring
def ring(bg: Image.Image, x: float, y: float, rx: float, faction,
         ry_ratio=0.34, pulse=0.0, ss=3, strength=1.0, style="disc"):
    """Civ-style tilted base ring drawn straight onto ``bg`` at any resolution.

    style="disc"  faction disc + bright rim + inner highlight (units)
    style="pool"  soft elliptical glow pool only (buildings / cities)
    """
    accent = colour(faction)
    deep, wash = ramp(faction)
    rx = max(4.0, rx)
    ry = max(2.0, rx * ry_ratio)
    W, H = bg.size
    pad = int(rx * 0.55 + 18)
    x0, y0 = int(x - rx - pad), int(y - ry - pad)
    x1, y1 = int(x + rx + pad), int(y + ry + pad)
    lw, lh = x1 - x0, y1 - y0
    if lw <= 0 or lh <= 0:
        return

    def lx(px):        # local coords, supersampled
        return (px - x0) * ss

    def ly(py):
        return (py - y0) * ss

    lay = Image.new("RGBA", (lw * ss, lh * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cx, cy = lx(x), ly(y)
    RX, RY = rx * ss, ry * ss

    if style == "disc":
        # outer glow (soft faction light spilling on the map)
        g = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        gd.ellipse([cx - RX - 7 * ss, cy - RY - 5 * ss, cx + RX + 7 * ss, cy + RY + 5 * ss],
                   fill=accent + (int(70 + 90 * pulse),))
        g = g.filter(ImageFilter.GaussianBlur(6 * ss))
        lay.alpha_composite(g)
        # gradient disc, top-lit
        n = 22
        top = tuple(int(accent[k] * 0.52 + wash[k] * 0.46 + 8) for k in range(3))
        bot = tuple(int(deep[k] * 0.72 + accent[k] * 0.24) for k in range(3))
        disc = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        dd = ImageDraw.Draw(disc)
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            tm = (t0 + t1) / 2
            c = tuple(int(top[k] * (1 - tm) + bot[k] * tm) for k in range(3))
            f = math.sqrt(max(0.0, 1 - (2 * tm - 1) ** 2))
            dd.rectangle([cx - RX * f, cy - RY + 2 * RY * t0,
                          cx + RX * f, cy - RY + 2 * RY * t1 + 1], fill=c + (238,))
        lay.alpha_composite(disc)
        # rims: dark edge, faction stroke, cream inner hairline, top arc shine
        d.ellipse([cx - RX, cy - RY, cx + RX, cy + RY],
                  outline=(14, 13, 12, 235), width=int(3.2 * ss))
        d.ellipse([cx - RX, cy - RY, cx + RX, cy + RY],
                  outline=accent + (255,), width=max(1, int(2.1 * ss)))
        d.ellipse([cx - RX * 0.82, cy - RY * 0.82, cx + RX * 0.82, cy + RY * 0.82],
                  outline=(255, 249, 232, 70), width=max(1, int(0.9 * ss)))
        d.arc([cx - RX * 0.97, cy - RY * 0.97, cx + RX * 0.97, cy + RY * 0.97],
              198, 342, fill=(255, 250, 236, int(200 + 55 * pulse)),
              width=max(1, int(1.5 * ss)))
    else:  # soft pool
        g = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(g)
        for i, a in ((1.22, 34), (1.0, 58), (0.72, 44)):
            gd.ellipse([cx - RX * i, cy - RY * i, cx + RX * i, cy + RY * i],
                       fill=accent + (int(a * strength),))
        lay.alpha_composite(g.filter(ImageFilter.GaussianBlur(9 * ss)))
        d.ellipse([cx - RX, cy - RY, cx + RX, cy + RY],
                  outline=accent + (int(120 * strength),), width=max(1, int(1.2 * ss)))

    lay = lay.resize((lw, lh), Image.LANCZOS)
    if strength < 1.0:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * strength)))
    bg.alpha_composite(lay, (x0, y0))


def contact_shadow(bg: Image.Image, x: float, y: float, rx: float, ry=None,
                   strength=0.55, ss=2, spread=0.34):
    """Soft grounded shadow under a piece (light from the upper left)."""
    ry = rx * 0.30 if ry is None else ry
    W, H = bg.size
    pad = int(rx * 0.9 + 12)
    x0, y0 = int(x - rx - pad), int(y - ry - pad)
    x1, y1 = int(x + rx + pad), int(y + ry * 2.2 + pad)
    lw, lh = max(1, x1 - x0), max(1, y1 - y0)
    lay = Image.new("L", (lw * ss, lh * ss), 0)
    d = ImageDraw.Draw(lay)
    cx, cy = (x - x0) * ss, (y - y0) * ss
    RX, RY = rx * ss, ry * ss
    d.ellipse([cx - RX, cy - RY * 0.35 + RY * spread, cx + RX, cy + RY * 1.9 + RY * spread],
              fill=int(150 * strength))
    lay = lay.filter(ImageFilter.GaussianBlur(max(1.0, 5.0 * ss)))
    lay = lay.resize((lw, lh), Image.LANCZOS)
    sh = Image.new("RGBA", (lw, lh), (4, 5, 8, 0))
    sh.putalpha(lay.point(lambda v: int(v * 0.62)))
    bg.alpha_composite(sh, (x0, y0))


# ------------------------------------------------------------------ units
def _blit(bg: Image.Image, tile: Image.Image, px: int, py: int):
    """alpha_composite that clips safely at every frame edge."""
    W, H = bg.size
    x0, y0 = max(0, px), max(0, py)
    x1, y1 = min(W, px + tile.width), min(H, py + tile.height)
    if x1 <= x0 or y1 <= y0:
        return
    bg.alpha_composite(tile.crop((x0 - px, y0 - py, x1 - px, y1 - py)), (x0, y0))


def compose_unit(bg: Image.Image, asset_id: str, x: float, y: float,
                 faction=None, scale: float = 1.0, ring_on: bool = True,
                 shadow: bool = True, pulse: float = 0.0, alpha: float = 1.0,
                 ring_scale: float = 1.0, ring_style: str | None = None,
                 tint=None, glow: float = 0.0):
    """Place one asset with its feet at (x, y). Returns (x0, y0, x1, y1)."""
    e = info(asset_id)
    sprite = scaled(asset_id, scale)
    fx_, fy_ = e.get("foot") or e["anchor"]
    ax = fx_ * scale
    ay = fy_ * scale
    px = int(round(x - ax))
    py = int(round(y - ay))

    # footprint radius from the sprite's own bbox, so a wide ship reads wide
    foot_w = e["size"][0] * scale
    rstyle = ring_style or ("pool" if e["category"] in ("city",) else "disc")
    rx = max(10.0, foot_w * (0.46 if e["category"] in ("naval_trade", "city") else 0.34)) * ring_scale

    if shadow:
        contact_shadow(bg, x, y - 2 * scale, rx * 0.92,
                       strength=0.62 if e["category"] in ("city", "naval_trade") else 0.5)
    if ring_on and rstyle != "none":
        ring(bg, x, y, rx, faction or (200, 170, 110), pulse=pulse, style=rstyle)

    tile = sprite
    if tint is not None:
        tile = tint_sprite(tile, tint)
    if alpha < 1.0:
        tile = tile.copy()
        tile.putalpha(tile.getchannel("A").point(lambda v: int(v * alpha)))
    if glow > 0:
        gl = tile.filter(ImageFilter.GaussianBlur(6))
        ga = gl.getchannel("A").point(lambda v: int(v * glow))
        halo = Image.new("RGBA", tile.size, colour(faction or (240, 200, 130)) + (0,))
        halo.putalpha(ga)
        _blit(bg, halo, px, py)
    _blit(bg, tile, px, py)
    return (px, py, px + tile.width, py + tile.height)


def place_column(bg, asset_id, x, y, faction=None, scale=1.0, n=2,
                 dx=0.34, dy=0.10, **kw):
    """Civ-style stack: n copies of the same piece, back-left → front-right."""
    e = info(asset_id)
    w = e["size"][0] * scale
    h = e["size"][1] * scale
    rects = []
    for i in range(n):
        k = (n - 1 - i) / max(1, n - 1) if n > 1 else 0.0
        rects.append(compose_unit(bg, asset_id, x - k * w * dx, y - k * h * dy,
                                  faction, scale * (0.92 + 0.08 * (1 - k)), **kw))
    return rects


def tint_sprite(tile: Image.Image, tint) -> Image.Image:
    """Warm re-light (faction colour cast on the lit side), keeps alpha."""
    c = colour(tint)
    arr = np.asarray(tile).astype(np.float32)
    rgb = arr[..., :3]
    lum = rgb.mean(-1, keepdims=True) / 255.0
    cast = np.array(c, np.float32)[None, None, :]
    out = rgb * (1 - 0.28) + (cast * (0.55 + 0.45 * lum)) * 0.28
    return Image.fromarray(np.dstack([np.clip(out, 0, 255), arr[..., 3]]).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ routes
def route(bg: Image.Image, pts, color=(247, 226, 172), width=5.0, dashed=True,
          glow=True, head=26, chevrons=0, alpha=220):
    """Movement line with a soft glow, optional dashes and arrowhead."""
    if len(pts) < 2:
        return
    lay = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if dashed:
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            seg = math.hypot(x1 - x0, y1 - y0)
            step = 16.0
            t = 0.0
            while t < seg:
                a = t / seg
                b = min(1.0, (t + step * 0.58) / seg)
                d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a),
                        (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)],
                       fill=color + (alpha,), width=int(width))
                t += step
    else:
        d.line(pts, fill=color + (alpha,), width=int(width), joint="curve")
    if chevrons:
        for i in range(chevrons):
            f = (i + 0.5) / chevrons
            idx = min(len(pts) - 2, int(f * (len(pts) - 1)))
            x0, y0 = pts[idx]
            x1, y1 = pts[idx + 1]
            ang = math.atan2(y1 - y0, x1 - x0)
            mx = x0 + (x1 - x0) * ((f * (len(pts) - 1)) % 1)
            my = y0 + (y1 - y0) * ((f * (len(pts) - 1)) % 1)
            for s in (-1, 1):
                a2 = ang + s * 2.5
                d.line([(mx, my), (mx + math.cos(a2) * width * 2.4,
                                   my + math.sin(a2) * width * 2.4)],
                       fill=color + (alpha,), width=int(width * 0.9))
    if head:
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        ang = math.atan2(y1 - y0, x1 - x0)
        p = [(x1, y1),
             (x1 - math.cos(ang - 0.42) * head, y1 - math.sin(ang - 0.42) * head),
             (x1 - math.cos(ang + 0.42) * head, y1 - math.sin(ang + 0.42) * head)]
        d.polygon(p, fill=color + (alpha,))
    if glow:
        gl = lay.filter(ImageFilter.GaussianBlur(max(2.0, width * 1.4)))
        gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.55)))
        bg.alpha_composite(gl)
    bg.alpha_composite(lay)


# ------------------------------------------------------------------ swatches
def split_swatch(size, ocean=(22, 46, 66), desert=(206, 178, 128), angle=1.0):
    """Diagonal two-tone map swatch: dark ocean upper-left, bright desert lower-right."""
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = (xx / w * 0.55 + yy / h * 0.45 - 0.5) * angle
    k = np.clip(0.5 + t, 0, 1)[..., None]
    o = np.array(ocean, np.float32)
    s = np.array(desert, np.float32)
    arr = o * (1 - k) + s * k
    rng = np.random.default_rng(3)
    n = rng.normal(0, 3.2, (h, w, 1)).astype(np.float32)
    arr = np.clip(arr + n, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
