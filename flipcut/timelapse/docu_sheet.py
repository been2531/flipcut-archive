#!/usr/bin/env python3
"""FlipCut · realistic documentary version — 4-cut static sheet.

Everything game-flavoured is removed from the Civ study: no hex grid, no HP
bars, no neon border glow, no city banner pills, no pedestal rings, no gold
chevron routes, no HUD. What replaces it is the high-end documentary map
grammar (Vox / Kings and Generals "premium" register):

  · real NASA shaded-relief plate, desaturated and contrast-held
  · low-chroma translucent territory wash that keeps the terrain visible
  · one thin crisp border (dark grounding line + cream hairline), no glow
  · tapered editorial arrow, no glow, no chevrons
  · pedestal-free realistic unit sprites with a soft contact shadow only
  · thin city pins + tracked serif labels (no pill, no plate)
  · soft top gradient with Cinzel title / year / one-line copy
  · one 1 px chronology rail at the foot, plus a source credit line
  · modern borders stay as 15 % dotted lines

Static sheet only — no MP4, no TTS, no audio, no strip.

  python3 docu_sheet.py cut A       # out_docu/docu_A.png (1620x2880)
  python3 docu_sheet.py sheet       # downloads/flipcut_docu_realistic_sheet.png
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
for p in (str(HERE), str(HERE / "assets_civ")):
    if p not in sys.path:
        sys.path.insert(0, p)

import anim_flag as A            # noqa: E402
import bible_data as BD          # noqa: E402
import bible_empires as BE       # noqa: E402

S = 1.5
W, H = 1080, 1920
CW, CH = int(W * S), int(H * S)
DOWNLOADS = Path("/workspace/downloads")
OUTS = HERE / "out_docu"
SPRITES = HERE / "assets_docu"

FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONT / "Cinzel-Bold.ttf")
PLAY_IT = str(FONT / "PlayfairDisplay-Italic-Black.ttf")
NOTO_SERIF = str(FONT / "NotoSerif-Bold.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"

CREAM = (247, 242, 231)
BRASS = (223, 199, 160)
MUTED_TXT = (189, 185, 175)

# documentary palette: low chroma only. wa = territory wash, br = border cream
COL = {
    "assyria": dict(wa=(126, 134, 140)),
    "babylon": dict(wa=(108, 110, 132)),
    "persia": dict(wa=(126, 112, 110)),
}
ARROW = (186, 88, 68)          # muted brick, the only warm accent on the map
ARROW_MOD = (72, 80, 88)       # steel ink for the modern corridor

CAM = BE.Cam(30.0, 46.0, 42.0, w=CW, h=CH)


# ------------------------------------------------------------------ plate
_plate: dict = {}


def plate():
    """S2 plate, documentary grade: desaturated, relief-forward, mute sea."""
    if "p" in _plate:
        return _plate["p"]
    meta = json.loads((HERE / "data" / "bible_mid_z8.json").read_text())
    raw = BE.plate_crop(meta, CAM)
    lm = BE.land_mask(CAM)
    g = np.asarray(BE.grade(raw, lm)).astype(np.float32) / 255.0
    L = (g[..., 0] * 0.299 + g[..., 1] * 0.587 + g[..., 2] * 0.114)[..., None]
    # desaturate hard toward luminance, then re-draw the relief in the luminance
    out = L + (g - L) * 0.34
    blur = np.asarray(Image.fromarray((np.clip(L[..., 0], 0, 1) * 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(11 * S))).astype(np.float32) / 255.0
    Lc = np.clip(L[..., 0] + 0.70 * (L[..., 0] - blur), 0.02, 1.0)[..., None]
    out = out * np.clip(Lc / np.maximum(L, 1e-3), 0.45, 1.95)
    out = (out - 0.5) * 1.16 + 0.455
    # sea reads as muted steel-slate, land keeps its warm bone tone
    lmF = (np.asarray(lm).astype(np.float32) / 255.0)[..., None]
    sea_tint = np.array([0.94, 0.99, 1.02], np.float32)
    land_tint = np.array([1.03, 1.0, 0.95], np.float32)
    out = out * (lmF * land_tint + (1 - lmF) * sea_tint)
    # water: pull the bathymetric navy toward slate so it stops competing
    gray = out.mean(axis=2, keepdims=True)
    slate = gray * 0.90 + 0.055
    out = np.where(lmF > 0.5, out, out * 0.45 + slate * np.array([0.94, 0.99, 1.04], np.float32) * 0.55)
    out = np.clip(out, 0, 1)
    out = np.where(lmF > 0.5, out, out * 0.93 + 0.040)        # water floor
    out = out * out * (3 - 2 * out) * 0.34 + out * 0.66      # gentle S-curve
    yy = np.arange(CH, dtype=np.float32)[:, None] / CH
    xx = np.arange(CW, dtype=np.float32)[None, :] / CW
    rr = np.sqrt(((xx - 0.5) * 1.55) ** 2 + ((yy - 0.5) * 1.25) ** 2)
    vig = np.clip(1.0 - 0.26 * np.clip(rr - 0.34, 0, 2) ** 1.7, 0.55, 1.0)[..., None]
    out = out * vig
    img = Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8)).convert("RGBA")

    # modern borders: 15 % dotted (light) with a whisper of dark under it
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _nm, gg in BE.countries():
        for g2 in getattr(gg, "geoms", [gg]):
            if g2.geom_type != "Polygon":
                continue
            pts = CAM.ring(g2.exterior.coords)
            if len(pts) < 2:
                continue
            BE._dashed(d, [(p[0] + 1.0 * S, p[1] + 1.0 * S) for p in pts],
                       (0, 0, 0, 24), int(2.0 * S), (9, 7))
            BE._dashed(d, pts, (238, 244, 250, 40), max(1, int(1.3 * S)), (9, 7))
    img.alpha_composite(lay)

    # coastline: one quiet sea-line
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for g2 in getattr(BE.land(), "geoms", [BE.land()]):
        if g2.geom_type != "Polygon":
            continue
        pts = CAM.ring(g2.exterior.coords)
        if len(pts) > 1:
            d.line(pts, fill=(206, 216, 220, 74), width=max(1, int(1.4 * S)), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.5 * S)))

    _plate["p"] = dict(img=img, rgb=np.asarray(img.convert("RGB")), land=lm)
    return _plate["p"]



def aa_tile(img, bbox, fn, scale=2, pad=4):
    """Draw crisp vector art on a supersampled tile, then composite down."""
    x0, y0, x1, y1 = [int(round(v)) for v in bbox]
    x0, y0 = max(0, x0 - pad), max(0, y0 - pad)
    x1, y1 = min(CW, x1 + pad), min(CH, y1 + pad)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    tile = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
    fn(ImageDraw.Draw(tile), x0, y0, scale)
    img.alpha_composite(tile.resize((w, h), Image.LANCZOS), (x0, y0))


def smooth(pts, iters=1):
    """Chaikin corner-cutting: coarse polity polygons read as natural borders."""
    p = list(pts)
    if len(p) > 2 and p[0] == p[-1]:
        p = p[:-1]
    for _ in range(iters):
        out = []
        for a, b in zip(p, p[1:] + p[:1]):
            out.append((a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25))
            out.append((a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75))
        p = out
    return p + [p[0]]


def rivers_docu(img, alpha=96):
    """Quiet rivers: a soft slate thread, never a cyan road."""
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for rv in BE.rivers():
        ln = rv.intersection(BE.land())
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type != "LineString" or part.length < 0.05:
                continue
            pts = CAM.ring(list(part.coords))
            if len(pts) < 2:
                continue
            d.line(pts, fill=(12, 22, 28, 70), width=max(1, int(3.0 * S)), joint="curve")
            d.line(pts, fill=(150, 174, 182, alpha), width=max(1, int(1.5 * S)), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.7 * S)))


# ------------------------------------------------------------------ territory
def territory(img, geom, key, alpha=152):
    """Relief-preserving tint + one thin crisp border. No glow, no ribbon."""
    base = plate()
    mask = BE._raster(CAM, geom, BE.land())
    if not mask.getbbox():
        return None
    x0, y0, x1, y1 = mask.getbbox()
    sub = base["rgb"][y0:y1, x0:x1].astype(np.float32)
    Ls = sub[..., 0] * 0.299 + sub[..., 1] * 0.587 + sub[..., 2] * 0.114
    tint = np.array(COL[key]["wa"], np.float32)
    tv = tint / 205.0
    col = np.clip(sub * tv, 0, 255)
    a = alpha / 255.0
    out = sub * (1 - a) + col * a
    lay = Image.new("RGBA", (CAM.w, CAM.h), (0, 0, 0, 0))
    lay.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))
    lay.putalpha(mask.point(lambda v: int(v * 0.92)))
    img.alpha_composite(lay)
    # inner edge shade: the territory reads as a shaded area, not a flat fog
    from PIL import ImageChops
    er = mask.filter(ImageFilter.MinFilter(41))
    band = ImageChops.subtract(mask, er).filter(ImageFilter.GaussianBlur(9 * S))
    dk = Image.new("RGBA", (CAM.w, CAM.h), (18, 22, 26, 0))
    dk.putalpha(band.point(lambda v: int(v * 0.30)))
    img.alpha_composite(dk)

    clip = geom.intersection(BE.land())
    rings = []
    for g in getattr(clip, "geoms", [clip]):
        if g.geom_type != "Polygon":
            continue
        rings.append(smooth(CAM.ring(g.exterior.coords), 1))
        for r in g.interiors:
            rings.append(smooth(CAM.ring(r.coords), 1))
    if not rings:
        return mask
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line(ring + [ring[0]], fill=(6, 8, 10, 130), width=int(4.6 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.6 * S)))
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line(ring + [ring[0]], fill=(10, 12, 14, 150),
               width=max(1, int(2.9 * S)), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.5 * S)))
    xs = [p[0] for r in rings for p in r]
    ys = [p[1] for r in rings for p in r]
    bw = max(1.8 * S, 1.2)

    def _cream(d, ox, oy, k):
        for ring in rings:
            pts = [((p[0] - ox) * k, (p[1] - oy) * k) for p in ring]
            d.line(pts + [pts[0]], fill=(243, 239, 227, 242),
                   width=max(1, int(round(bw * k))), joint="curve")

    aa_tile(img, (min(xs), min(ys), max(xs), max(ys)), _cream, pad=8)
    return mask


# ------------------------------------------------------------------ arrow
def arrow(img, pts, color=ARROW, width=16.0, alpha=234, dashed=False,
          head_len=2.7, head_hw=2.05, tail=0.72, head=True):
    """Tapered editorial arrow: flat thin tail, clean shoulders, one head."""
    pl = [CAM.px(*p) for p in BE.catmull(pts, 300)]
    cum = [0.0]
    for a, b in zip(pl, pl[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    total = cum[-1] or 1.0
    hl = width * S * head_len
    t_head = max(0.05, (total - hl) / total)

    def at(t):
        d = t * total
        for i in range(1, len(cum)):
            if cum[i] >= d:
                f = (d - cum[i - 1]) / max(1e-6, cum[i] - cum[i - 1])
                p = (pl[i - 1][0] + (pl[i][0] - pl[i - 1][0]) * f,
                     pl[i - 1][1] + (pl[i][1] - pl[i - 1][1]) * f)
                ang = math.atan2(pl[i][1] - pl[i - 1][1], pl[i][0] - pl[i - 1][0])
                return p, ang
        return pl[-1], math.atan2(pl[-1][1] - pl[-2][1], pl[-1][0] - pl[-2][0])

    left, right = [], []
    for i, (x, y) in enumerate(pl):
        t = cum[i] / total
        a2 = pl[min(i + 1, len(pl) - 1)]
        b2 = pl[max(i - 1, 0)]
        ang = math.atan2(a2[1] - b2[1], a2[0] - b2[0])
        f = min(1.0, t / t_head)
        w = width * S * (tail + (1.0 - tail) * f ** 0.82) / 2.0
        left.append((x + math.sin(ang) * w, y - math.cos(ang) * w))
        right.append((x - math.sin(ang) * w, y + math.cos(ang) * w))
    if len(left) < 2:
        return None
    base, ang = at(t_head)
    tip = pl[-1]
    hw = width * S * head_hw / 2.0 if head else 0.0
    hpts = [tip,
            (base[0] + math.sin(ang) * hw, base[1] - math.cos(ang) * hw),
            (base[0] - math.sin(ang) * hw, base[1] + math.cos(ang) * hw)]

    sh = Image.new("L", (CW, CH), 0)
    sd = ImageDraw.Draw(sh)
    if dashed:
        acc, seg = 0.0, [pl[0]]
        for a3, b3 in zip(pl, pl[1:]):
            seg.append(b3)
            acc += math.dist(a3, b3)
            if acc >= 24 * S:
                sd.line(seg, fill=140, width=int(width * S * 0.34), joint="curve")
                seg, acc = [b3], 0.0
        if len(seg) > 1:
            sd.line(seg, fill=140, width=int(width * S * 0.34), joint="curve")
    else:
        sd.polygon(left + right[::-1], fill=150)
    if head:
        sd.polygon(hpts, fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(4.5 * S))
    shadow = Image.new("RGBA", (CW, CH), (6, 8, 10, 0))
    shadow.putalpha(sh.point(lambda v: int(v * 0.40)))
    img.alpha_composite(shadow, (0, int(2.2 * S)))

    if not dashed:
        allp = left + right + hpts
        bx0 = min(p[0] for p in allp); bx1 = max(p[0] for p in allp)
        by0 = min(p[1] for p in allp); by1 = max(p[1] for p in allp)

        def _body(d, ox, oy, k):
            lp = [((p[0] - ox) * k, (p[1] - oy) * k) for p in left]
            rp = [((p[0] - ox) * k, (p[1] - oy) * k) for p in right]
            hp = [((p[0] - ox) * k, (p[1] - oy) * k) for p in hpts]
            d.polygon(lp + rp[::-1], fill=color + (alpha,))
            if head:
                d.polygon(hp, fill=color + (min(255, alpha + 10),))
            d.line(lp, fill=(255, 244, 226, 62), width=max(1, int(1.1 * S * k)))

        aa_tile(img, (bx0, by0, bx1, by1), _body, pad=8)
        return [CAM.px(*p) for p in pts], pl

    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if dashed:
        acc, seg = 0.0, [pl[0]]
        for a3, b3 in zip(pl, pl[1:]):
            seg.append(b3)
            acc += math.dist(a3, b3)
            if acc >= 24 * S:
                d.line([(p[0], p[1] + 1.4 * S) for p in seg], fill=(10, 12, 12, 120),
                       width=int(width * S * 0.34) + max(2, int(1.6 * S)), joint="curve")
                d.line(seg, fill=color + (alpha,), width=int(width * S * 0.34), joint="curve")
                seg, acc = [b3], 0.0
        if len(seg) > 1:
            d.line([(p[0], p[1] + 1.4 * S) for p in seg], fill=(10, 12, 12, 120),
                   width=int(width * S * 0.34) + max(2, int(1.6 * S)), joint="curve")
            d.line(seg, fill=color + (alpha,), width=int(width * S * 0.34), joint="curve")
    else:
        d.polygon(left + right[::-1], fill=color + (alpha,))
    if head:
        d.polygon(hpts, fill=color + (min(255, alpha + 10),))
    if not dashed:
        d.line(left, fill=(255, 244, 226, 60), width=max(1, int(1.1 * S)))
    img.alpha_composite(lay)
    return [CAM.px(*p) for p in pts], pl


# ------------------------------------------------------------------ text / labels
def T(img, text, x, y, size, font_path=CINZEL, fill=CREAM, anchor="l",
      tracking=0.0, stroke=0.7, shadow=True, alpha=1.0, qc=None, tag=""):
    """Text with ink-top y. anchor l/c/r at x. Returns ink rect in 1080-space."""
    wd, th, _ = BE.measure(text, size, font_path, tracking)
    left = x if anchor == "l" else (x - wd / 2 if anchor == "c" else x - wd)
    r = BE.paste_text_left(img, text, left, y, size, font_path, tracking=tracking,
                           fill=fill, stroke=stroke, shadow=shadow, alpha=alpha)
    if qc is not None:
        qc.append((r, tag or text[:22]))
    return r


def pin(img, lon, lat, text, size=25, dx=0.0, dy=0.0, anchor="l",
        tone=CREAM, capital=False, qc=None, tag=""):
    """Thin document pin: soft shadow, cream ring, tiny core. No pill, no plate."""
    x, y = CAM.px(lon, lat)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rr = 4.6 * S
    d.ellipse([x - rr + 1.6 * S, y - rr + 2.2 * S, x + rr + 1.6 * S, y + rr + 2.2 * S],
              fill=(0, 0, 0, 120))
    lay = lay.filter(ImageFilter.GaussianBlur(0.8 * S))
    img.alpha_composite(lay)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=(14, 16, 18, 170),
              width=max(1, int(2.0 * S)))
    d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=tone + (238,),
              width=max(1, int(1.5 * S)))
    if capital:
        d.ellipse([x - 1.9 * S, y - 1.9 * S, x + 1.9 * S, y + 1.9 * S], fill=tone + (250,))
    img.alpha_composite(lay)
    r = T(img, text, x / S + dx, y / S + dy, size, CINZEL, tone, anchor=anchor,
          tracking=0.19, stroke=0.85, qc=qc, tag=tag or text)
    return r


def region_label(img, text, lon, lat, size=46, tracking=0.34, alpha=0.50, qc=None):
    x, y = CAM.px(lon, lat)
    return T(img, text, x / S, y / S, size, CINZEL, CREAM, anchor="c",
             tracking=tracking, stroke=0.5, alpha=alpha, qc=qc, tag="REGION")


def state_name(img, text, lon, lat, size=24, alpha=0.95, qc=None):
    """Country names: same cream lettering as the pins, no dot, wider tracking."""
    x, y = CAM.px(lon, lat)
    wd, th, _ = BE.measure(text, size, CINZEL, 0.24)
    top = y / S - th / 2
    r = T(img, text, x / S, top, size, CINZEL, CREAM, anchor="c", tracking=0.24,
          stroke=1.0, qc=qc, tag=text[:22], alpha=alpha)
    return r


def sea_label(img, text, lon, lat, size=26, alpha=0.52, tracking=0.12, qc=None):
    x, y = CAM.px(lon, lat)
    return T(img, text, x / S, y / S, size, PLAY_IT, (238, 236, 228), anchor="c",
             tracking=tracking, stroke=0.5, alpha=alpha, qc=qc, tag="SEA")


def unit(img, aid, lon, lat, h=84.0, sat=0.55, alpha=250, shadow=1.0, qc=None):
    """Pedestal-free sprite + soft contact shadow. No ring, no base, no pole."""
    sp = Image.open(SPRITES / f"{aid}.png").convert("RGBA")
    src = np.asarray(sp).astype(np.float32)
    rgb, al = src[..., :3], src[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = np.clip((rgb - 128) * 1.06 + 128 + 2, 0, 255)
    sp = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")
    # crop to the sprite's own ink so the height is the figure height
    bb = sp.getbbox()
    sp = sp.crop(bb)
    sc = h / sp.height
    sp = sp.resize((max(1, round(sp.width * sc)), max(1, round(h))), Image.LANCZOS)
    x, y = CAM.px(lon, lat)
    px, py = int(x - sp.width / 2), int(y - sp.height)
    # contact shadow: an ellipse that sits under the feet, no ring
    sh = Image.new("L", (CW, CH), 0)
    rx, ry = sp.width * 0.40, max(5.0, sp.height * 0.055)
    ImageDraw.Draw(sh).ellipse([x - rx, y - ry, x + rx, y + ry], fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(5.5 * S))
    shadow_l = Image.new("RGBA", (CW, CH), (10, 10, 12, 0))
    shadow_l.putalpha(sh.point(lambda v: int(v * 0.55 * shadow)))
    img.alpha_composite(shadow_l, (0, int(1.2 * S)))
    img.alpha_composite(sp, (px, py))
    r = (px / S, py / S, (px + sp.width) / S, (py + sp.height) / S)
    if qc is not None:
        qc.append((r, f"UNIT:{aid}"))
    return r


# ------------------------------------------------------------------ header / timeline
def header(img, overline, title, year, hook, qc=None, title_max=900.0):
    yy = np.arange(CH, dtype=np.float32).reshape(-1, 1) / S
    scr = np.zeros((CH, 1, 4), np.float32)
    a = np.clip((660 - yy) / 660, 0, 1) ** 1.75 * 205
    a += np.clip((yy - 1660) / 260, 0, 1) * 34
    scr[:, 0, 3] = np.clip(a, 0, 255)[:, 0]
    scr[:, 0, :3] = 7
    img.alpha_composite(Image.fromarray(scr.astype(np.uint8)).resize((CW, CH)))

    r1 = T(img, overline, W / 2, 104, 19, CINZEL, MUTED_TXT, anchor="c",
           tracking=0.40, stroke=0.6, alpha=0.96, qc=qc, tag="OVERLINE")
    # hairline, no ornament
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    y0 = r1[3] + 17
    d.line([((W / 2 - 66) * S, y0 * S), ((W / 2 + 66) * S, y0 * S)],
           fill=(232, 224, 206, 108), width=max(1, int(1.0 * S)))
    img.alpha_composite(lay)
    ts = BE._fit(title, 104, CINZEL, 0.06, title_max)
    r2 = T(img, title, W / 2, y0 + 16, ts, CINZEL, CREAM, anchor="c",
           tracking=0.06, stroke=1.1, qc=qc, tag="TITLE")
    ys = BE._fit(year, 42, CINZEL, 0.30, 800.0)
    r3 = T(img, year, W / 2, r2[3] + 26, ys, CINZEL, BRASS, anchor="c",
           tracking=0.30, stroke=0.9, qc=qc, tag="YEAR")
    hs = BE._fit(hook, 21, CINZEL, 0.34, 880.0)
    r4 = T(img, hook, W / 2, r3[3] + 15, hs, CINZEL, (200, 194, 180), anchor="c",
           tracking=0.34, stroke=0.7, alpha=0.96, qc=qc, tag="HOOK")
    return [r1, r2, r3, r4]


def timeline(img, year, lo=-1500, hi=100, y=1774.0, x0=104.0, x1=976.0, qc=None):
    """One 1 px chronology rail. Nothing else."""
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(x0 * S, (y + 2) * S), (x1 * S, (y + 2) * S)], fill=(0, 0, 0, 70),
           width=max(1, int(1.2 * S)))
    d.line([(x0 * S, y * S), (x1 * S, y * S)], fill=(236, 230, 216, 118),
           width=max(1, int(1.0 * S)))
    n = 10
    for k in range(n + 1):
        tx = x0 + (x1 - x0) * k / n
        hgt = 6.0 if k % 2 == 0 else 3.5
        d.line([(tx * S, (y - hgt) * S), (tx * S, (y + hgt) * S)],
               fill=(238, 232, 218, 92), width=max(1, int(0.9 * S)))
    frac = min(1.0, max(0.0, (year - lo) / (hi - lo)))
    xe = x0 + (x1 - x0) * frac
    d.line([(xe * S, (y - 12) * S), (xe * S, (y + 9) * S)],
           fill=(226, 176, 96, 235), width=max(2, int(1.8 * S)))
    d.ellipse([(xe - 2.4) * S, (y - 12 - 2.4) * S, (xe + 2.4) * S, (y - 12 + 2.4) * S],
              fill=(248, 232, 202, 255), outline=(28, 20, 12, 210),
              width=max(1, int(1.0 * S)))
    img.alpha_composite(lay)
    rects = []
    rects.append(T(img, "1500 BC", x0, y + 12, 14, CINZEL, (214, 208, 196), anchor="l",
                   tracking=0.18, stroke=0.4, alpha=0.90, qc=qc, tag="TL-L"))
    rects.append(T(img, "AD 100" if hi <= 100 else "AD 2026", x1, y + 12, 14, CINZEL,
                   (214, 208, 196), anchor="r", tracking=0.18, stroke=0.4, alpha=0.90,
                   qc=qc, tag="TL-R"))
    lab = f"{abs(year)} BC" if year < 0 else f"AD {year}"
    anc = "r" if frac > 0.78 else "l"
    dxx = -10 if anc == "r" else 10
    rects.append(T(img, lab, xe + dxx, y - 38, 16, CINZEL, BRASS, anchor=anc,
                   tracking=0.20, stroke=0.5, qc=qc, tag="TL-YEAR"))
    return rects



def scalebar(img, km=300.0, x=104.0, y=1668.0, qc=None):
    """Cartographic scale bar — reads as a real map, not a UI element."""
    lat = 31.0
    km_deg = 111.32 * math.cos(math.radians(lat))
    px_deg = W / CAM.x_span
    ln = km / km_deg * px_deg
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    col = (238, 232, 218, 150)
    d.line([(x * S, (y + 2) * S), ((x + ln) * S, (y + 2) * S)], fill=(0, 0, 0, 60),
           width=max(1, int(1.0 * S)))
    d.line([(x * S, y * S), ((x + ln) * S, y * S)], fill=col, width=max(1, int(1.0 * S)))
    for k in (0, 0.5, 1):
        tx = x + ln * k
        d.line([(tx * S, (y - (5 if k < 1 else 7)) * S), (tx * S, (y + (5 if k < 1 else 7)) * S)],
               fill=col, width=max(1, int(1.0 * S)))
    img.alpha_composite(lay)
    r = T(img, f"{int(km)} km", x + ln + 10, y - 8, 12.5, CINZEL, (226, 220, 206),
          anchor="l", tracking=0.14, stroke=0.4, alpha=0.66, qc=qc, tag="SCALE")


def compass(img, x=968.0, y=1636.0, qc=None):
    """Small N needle."""
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    col = (236, 230, 216, 150)
    d.line([(x * S, (y + 34) * S), (x * S, (y + 4) * S)], fill=col, width=max(1, int(1.0 * S)))
    d.polygon([(x * S, y * S), ((x - 5) * S, (y + 12) * S), ((x + 5) * S, (y + 12) * S)],
              fill=(236, 230, 216, 165))
    img.alpha_composite(lay)
    T(img, "N", x, y + 38, 12.5, CINZEL, (226, 220, 206), anchor="c", tracking=0.14,
      stroke=0.4, alpha=0.66, qc=qc, tag="N")


def credit(img, text, qc=None):
    r = T(img, text, 104, 1846, 11.0, KR, (214, 209, 198), anchor="l", tracking=0.01,
          stroke=0, shadow=False, alpha=0.50, qc=qc, tag="CREDIT")
    r2 = T(img, "FLIPCUT · DOCU", 976, 1846, 10.0, CINZEL, (214, 209, 198),
           anchor="r", tracking=0.22, stroke=0, shadow=False, alpha=0.46, qc=qc, tag="CREDIT-R")
    return [r, r2]


# ------------------------------------------------------------------ scenes
CREDIT_ANCIENT = ("NASA Blue Marble shaded relief · Territory Cliopatria / Seshat v0.21 (CC BY 4.0) · "
                  "Coast, rivers Natural Earth 10m")

SCENES = [
    dict(tag="A", file="docu_A", ko="① 722 BC · 아시리아", year="722 BC", year_num=-722,
         overline="THE NEO-ASSYRIAN EMPIRE", title="ASSYRIA",
         hook="THE NORTHERN KINGDOM FALLS", terr="assyria_722", key="assyria",
         route=[(43.15, 36.05), (41.5, 35.15), (39.7, 34.25), (37.6, 33.25), (35.62, 32.52)],
         unit=("unit_assyria_docu", 42.55, 35.05, 100.0),
         cities=[(43.15, 36.36, "NINEVEH", dict(size=26, dx=18, dy=-18, anchor="l")),
                 (35.19, 32.28, "SAMARIA", dict(size=25, dx=-16, dy=-9, anchor="r")),
                 (35.2137, 31.7683, "JERUSALEM", dict(size=25, dx=17, dy=12, anchor="l"))],
         region=None,
         sea=("MEDITERRANEAN SEA", 33.0, 33.9, 23, 0.50),
         credit=CREDIT_ANCIENT),
    dict(tag="B", file="docu_B", ko="② 586 BC · 바빌론", year="586 BC", year_num=-586,
         overline="THE NEO-BABYLONIAN EMPIRE", title="BABYLON",
         hook="JERUSALEM IS DESTROYED", terr="babylon_586", key="babylon",
         route=[(42.95, 32.3), (41.3, 32.52), (39.6, 32.34), (37.8, 32.02), (36.0, 31.9),
                (35.72, 31.9)], aw=18.0,
         unit=("unit_assyria_docu", 42.55, 32.42, 100.0),
         cities=[(44.42, 32.54, "BABYLON", dict(size=26, dx=0, dy=13, anchor="c")),
                 (35.2137, 31.7683, "JERUSALEM", dict(size=22, dx=15, dy=8, anchor="l"))],
         region=("BABYLONIA", 42.4, 35.5, 34, 0.58),
         sea=("MEDITERRANEAN SEA", 33.0, 33.9, 23, 0.48),
         credit=CREDIT_ANCIENT),
    dict(tag="C", file="docu_C", ko="③ 539 BC · 페르시아", year="539 BC", year_num=-539,
         overline="THE ACHAEMENID EMPIRE", title="PERSIA",
         hook="BABYLON FALLS TO CYRUS", terr=("persia_539", "babylon_586"), key="persia",
         route=[(45.95, 36.35), (45.45, 35.15), (44.95, 34.1), (44.55, 33.3), (44.42, 32.9)], aw=17.0,
         unit=None,
         cities=[(44.42, 32.54, "BABYLON", dict(size=23, dx=-16, dy=6, anchor="r")),
                 (36.29, 33.51, "DAMASCUS", dict(size=24, dx=17, dy=-9, anchor="l")),
                 (35.2137, 31.7683, "JERUSALEM", dict(size=24, dx=17, dy=7, anchor="l"))],
         region=None,
         sea=("MEDITERRANEAN SEA", 33.0, 33.9, 23, 0.46),
         credit=CREDIT_ANCIENT),
    dict(tag="D", file="docu_D", ko="④ AD 2026 · 현대 지정학", year="AD 2026", year_num=2026,
         overline="SAME GROUND · MODERN BORDERS", title="THE SAME GROUND", title_max=790.0,
         hook="EVERY ROUTE STILL RUNS THROUGH HERE", terr=None, key=None,
         route=[(31.2, 33.7), (32.3, 31.7), (32.6, 30.0), (33.4, 28.2), (35.0, 25.5),
                (37.2, 22.4), (38.7, 20.1)],
         unit=None,
         cities=[(36.29, 33.51, "DAMASCUS", dict(size=24, dx=-17, dy=-20, anchor="r")),
                 (44.36, 33.31, "BAGHDAD", dict(size=24, dx=-17, dy=-20, anchor="r")),
                 (35.21, 31.77, "JERUSALEM", dict(size=23, dx=17, dy=8, anchor="l"))],
         states=[("SYRIA", 38.6, 35.15, 22), ("IRAQ", 41.3, 32.5, 23),
                 ("ZAGROS", 44.95, 34.65, 16), ("SAUDI ARABIA", 42.0, 24.2, 22),
                 ("EGYPT", 31.4, 26.2, 21)],
         chokepoint=(32.55, 29.97, "SUEZ"),
         lane_label=("RED SEA", 36.9, 23.4),
         region=None,
         sea=("MEDITERRANEAN", 32.9, 32.6, 21, 0.48),
         credit=("NASA Blue Marble shaded relief · Modern borders Natural Earth 10m (dotted 15%) · "
                 "Rivers Natural Earth 10m")),
]


def scene(sc: dict):
    base = plate()
    img = base["img"].copy()
    qc: list = []
    paths = []

    # ---- territory
    if sc["terr"]:
        geoms = []
        keys = sc["terr"] if isinstance(sc["terr"], tuple) else (sc["terr"],)
        for k in keys:
            _p, g = BD.load(k)
            geoms.append(g)
        geom = unary_union(geoms) if len(geoms) > 1 else geoms[0]
        territory(img, geom, sc["key"])
    rivers_docu(img)

    # ---- modern state names (dotted borders only, no fills)
    for (name, lon, lat, sz) in sc.get("states", []):
        state_name(img, name, lon, lat, size=sz, qc=qc)

    # ---- route
    if sc["route"]:
        modern = sc["tag"] == "D"
        out = arrow(img, sc["route"], color=(236, 231, 216) if modern else ARROW,
                    width=10.0 if modern else sc.get("aw", 17.0), alpha=205 if modern else 236,
                    dashed=modern, head=not modern)
        if out:
            paths = out[1]

    # ---- unit
    if sc["unit"]:
        aid, lon, lat, hh = sc["unit"]
        unit(img, aid, lon, lat, h=hh, qc=qc)

    # ---- city pins
    for (lon, lat, name, opt) in sc["cities"]:
        if not opt.get("size", 20):
            continue
        pin(img, lon, lat, name, qc=qc, **opt)
    if sc.get("chokepoint"):
        lon, lat, name = sc["chokepoint"]
        pin(img, lon, lat, name, size=22, dx=-16, dy=-24, anchor="r",
            tone=(240, 226, 196), qc=qc)
    if sc.get("lane_label"):
        txt, lon, lat = sc["lane_label"]
        sea_label(img, txt, lon, lat, size=19, alpha=0.62, tracking=0.22, qc=qc)

    # ---- region + sea
    if sc["region"]:
        name, lon, lat, sz, al = sc["region"]
        region_label(img, name, lon, lat, size=sz, alpha=al, qc=qc)
    if sc["sea"]:
        txt, lon, lat, sz, al = sc["sea"]
        sea_label(img, txt, lon, lat, size=sz, alpha=al, qc=qc)

    # ---- editorial inset rule (print frame, not a UI box)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    m = 26.0
    d.rectangle([m * S, m * S, (W - m) * S, (H - m) * S],
                outline=(240, 234, 220, 56), width=max(1, int(1.0 * S)))
    d.rectangle([(m + 3) * S, (m + 3) * S, (W - m - 3) * S, (H - m - 3) * S],
                outline=(6, 8, 10, 60), width=max(1, int(1.0 * S)))
    img.alpha_composite(lay)

    # ---- header / timeline / credit
    hrects = header(img, sc["overline"], sc["title"], sc["year"], sc["hook"], qc=qc,
                    title_max=sc.get("title_max", 900.0))
    trects = timeline(img, sc["year_num"], hi=(2026 if sc["tag"] == "D" else 100), qc=qc)
    scalebar(img, qc=qc)
    compass(img, qc=qc)
    credit(img, sc["credit"])

    # ---------------- QC: pairwise overlaps, frame bounds, arrow hits
    bad = []
    for i in range(len(qc)):
        for j in range(i + 1, len(qc)):
            a, b = qc[i][0], qc[j][0]
            if not (a[2] <= b[0] + 1 or a[0] >= b[2] - 1 or
                    a[3] <= b[1] + 1 or a[1] >= b[3] - 1):
                bad.append((qc[i][1], qc[j][1]))
    off = [t for r, t in qc if r[0] < -1 or r[1] < -1 or r[2] > W + 1 or r[3] > H + 1]
    # a label sitting on the arrow line
    hits = []
    for r, t in qc:
        if t.startswith(("UNIT", "REGION", "SEA")):
            continue
        for (px, py) in paths:
            x, y = px / S, py / S
            if r[0] - 3 <= x <= r[2] + 3 and r[1] - 2 <= y <= r[3] + 2:
                hits.append(t)
                break
    info = dict(scene=sc["tag"], overlaps=bad, off_frame=off, arrow_hits=hits,
                rects=[(t, [round(v, 1) for v in r]) for r, t in qc])
    return img.convert("RGB"), info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="sheet", choices=["cut", "sheet", "all"])
    ap.add_argument("scene", nargs="?", default="A")
    a = ap.parse_args()
    OUTS.mkdir(parents=True, exist_ok=True)
    todo = SCENES if a.what == "all" else [next(s for s in SCENES if s["tag"] == a.scene)]
    if a.what in ("cut", "all"):
        for sc in todo:
            img, info = scene(sc)
            p = OUTS / f"{sc['file']}.png"
            img.save(p)
            (OUTS / f"{sc['file']}.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
            print(p.name, img.size, "overlaps:", info["overlaps"], "off:", info["off_frame"],
                  "arrow_hits:", info["arrow_hits"])
    if a.what in ("sheet", "all"):
        import docu_sheet_sheet as SB
        SB.build()


if __name__ == "__main__":
    main()
