#!/usr/bin/env python3
"""FlipCut · 8 candidate unit styles, one reusable asset set each.

A  token       boardgame token — grounded disc + dark ink silhouette
B  editorial   editorial ink — thin parchment rim + contact shadow + wake/footsteps
C  glow        strategy rim-glow — warm outer halo
D  coin        medallion coin — bronze/slate emblem coin
E  3d_mini     tabletop 3D miniature   (generated raster, stylegen/e_<kind>.png)
F  cartoon     cel-shaded comic unit   (generated raster, stylegen/f_<kind>.png)
G  engraving   hand-tinted copperplate (generated raster, stylegen/g_<kind>.png)
H  wooden_piece carved wooden piece    (generated raster, stylegen/h_<kind>.png)

Styles A–D are drawn 100 % in code from the ``unit_sprites`` figure pens (the
silhouettes the film already owns). The four raster styles were generated once
with the ``images`` command on a flat magenta key, matted here to a clean alpha,
and composited at the *same sprite height* so the comparison is like-for-like.

    python3 unit_styles.py strip      # 8 styles over real map plate → out_bible/
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

import unit_sprites as U

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
GEN = HERE / "stylegen"

SS = U.SS
PAD = U.PAD

# ------------------------------------------------------------------ palette
INK_TOKEN = (26, 24, 22)          # warm dark ink (token body)
INK_EDIT = (30, 32, 36)           # #1E2024
INK_GLOW = (16, 17, 20)
PARCH = (232, 220, 196)
CREAM = (251, 244, 231)
GOLD = (240, 196, 120)
BRONZE = (150, 108, 66)
SLATE = (74, 82, 92)
STEEL_L = (232, 218, 188)
STEEL_D = (128, 112, 84)

SEA_KINDS = ("apostle_sea", "merchant_sea")
SOLID_FIT = ("army", "people", "apostle_land", "apostle_sea",
             "merchant_land", "merchant_sea")
PIN_KINDS = ("clash", "church", "kingdom")

STYLES = {
    "token": dict(letter="A", ko="보드게임 토큰", en="BOARDGAME TOKEN",
                  tag="원형 베이스 디스크 + 잉크 실루엣", raster=False,
                  note="얇은 경사 베이스 · 제국색 상판 · 금속 림 · 맵 위 드롭섀도"),
    "editorial": dict(letter="B", ko="에디토리얼 잉크", en="EDITORIAL INK",
                      tag="얇은 양피지 테두리 + 접지 그림자", raster=False,
                      note="스티커 없음 · 잉크 #1E2024 · 1.2px 55% 양피지 에지 · 선박 V자 항적"),
    "glow": dict(letter="C", ko="전략맵 림글로우", en="STRATEGY RIM-GLOW",
                 tag="따뜻한 외곽 광휘", raster=False,
                 note="3단 소프트 글로우 — 군대=제국색 · 사도·교회=금 · 상인=오커"),
    "coin": dict(letter="D", ko="메달리온 코인", en="MEDALLION COIN",
                 tag="청동·슬레이트 문장 코인", raster=False,
                 note="금테 코인 · 단색 문장(투구+창 / 지팡이+사람 / 돛배 / 낙타)"),
    "3d_mini": dict(letter="E", ko="3D 미니어처", en="3D MINIATURE",
                    tag="테이블탑 수지 미니어처", raster=True,
                    note="이미지 생성 1회 → 마젠타 키 매트 → 접지 그림자 합성"),
    "cartoon": dict(letter="F", ko="그래픽노블 카툰", en="GRAPHIC NOVEL",
                    tag="셀 셰이딩 만화", raster=True,
                    note="굵은 잉크 라인 + 2톤 셀 셰이딩 · 흰 스티커 테두리 없음"),
    "engraving": dict(letter="G", ko="빈티지 동판화", en="ENGRAVING",
                      tag="손채색 동판화 + 수채 워시", raster=True,
                      note="18~19세기 동판화 크로스해칭 + 오커 수채 — 고지도 질감과 동일 계열"),
    "wooden_piece": dict(letter="H", ko="원목 워룸 피스", en="WOODEN PIECE",
                         tag="조각 목재·청동 피스", raster=True,
                         note="각진 조각면 + 호두나무 결 · 청동 장식 · 워룸 토큰 느낌"),
}
ORDER = ("token", "editorial", "glow", "coin", "3d_mini", "cartoon", "engraving", "wooden_piece")


def style_glow_color(kind: str, accent):
    """Warm ring colour per family: empire colour for army, gold for holy, ochre for trade."""
    if kind == "army":
        return _mix(_bright(accent, 0.25), (255, 214, 150), 0.62)
    if kind in ("apostle_land", "apostle_sea", "church", "clash"):
        return (255, 206, 132)
    if kind in ("merchant_land", "merchant_sea", "people"):
        return (226, 172, 98)
    return (226, 188, 126)


def _bright(c, t):
    return tuple(int(round(v + (255 - v) * t)) for v in c)


def _mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


# ------------------------------------------------------------------ figure pens
def _pens(kind, scale, phase, color, variant=0, margin=0):
    w, h, ax, ay = U.SPEC[kind]
    k = scale * SS
    sk = U.Sketch(w + 2 * PAD, h + 2 * PAD, k)
    U._DRAW[kind](sk, color, round((phase % U.CYCLE) * U.STEPS) / U.STEPS, variant)
    if margin:
        for pen in sk.pens:
            pen.ox += margin / pen.k
            pen.oy += margin / pen.k
    return sk, k, (w, h, ax, ay)


def _pen_rgb(pen, ink: tuple, boost: float = 0.0):
    """Body colour with every ink pixel retinted to the style's ink."""
    rgb = np.asarray(pen.c).copy()
    d = np.abs(rgb.astype(np.int16) - np.array(U.INK)).max(-1) <= 8
    rgb[d] = ink
    c = np.abs(rgb.astype(np.int16) - np.array(U.CREAM)).max(-1) <= 6
    rgb[c] = (226, 212, 186)          # paper-white accents → parchment
    if boost:
        keep = ~(d | c)
        rgb[keep] = np.clip(rgb[keep].astype(np.float32)
                            + (255 - rgb[keep].astype(np.float32)) * boost, 0, 255).astype(np.uint8)
    return rgb


def _full(pen, margin, W, H):
    """Pen mask + rgb pasted onto the wide canvas."""
    m = np.asarray(pen.m) > 127
    ph, pw = m.shape
    mm = np.zeros((H, W), bool)
    mm[margin:margin + ph, margin:margin + pw] = m
    rr = np.zeros((H, W, 3), np.uint8)
    rr[margin:margin + ph, margin:margin + pw] = np.asarray(pen.c)
    return mm, rr


def _body(pen, margin, W, H, ink, boost=0.0):
    m = np.asarray(pen.m) > 127
    rgb = _pen_rgb(pen, ink, boost)
    ph, pw = m.shape
    arr = np.zeros((H, W, 4), np.uint8)
    arr[margin:margin + ph, margin:margin + pw, :3] = rgb
    arr[margin:margin + ph, margin:margin + pw, 3] = np.where(m, 255, 0)
    return Image.fromarray(arr, "RGBA")


def _crop(mask, unit):
    ys, xs = np.where(mask)
    y1 = float(ys.max())
    band = mask[max(0, int(y1) - int(0.10 * unit)): int(y1) + 1]
    bx = np.where(band.any(0))[0]
    x0, x1 = float(xs.min()), float(xs.max())
    return (float(bx.min() + bx.max()) / 2.0), y1, x0, x1


def _ellipse_pts(cx, cy, rx, ry, rot=0.0, n=72):
    ca, sa = math.cos(rot), math.sin(rot)
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = math.cos(a) * rx, math.sin(a) * ry
        out.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return out


def _vgrad(mask, c_top, c_bot, y0, y1):
    H, W = mask.shape
    yy = np.clip((np.arange(H, dtype=np.float32) - y0) / max(1.0, (y1 - y0)), 0, 1)[:, None, None]
    top = np.array(c_top, np.float32)[None, None, :]
    bot = np.array(c_bot, np.float32)[None, None, :]
    rgb = np.broadcast_to(top * (1 - yy) + bot * yy, (H, W, 3))
    a = np.where(mask, 255, 0).astype(np.uint8)
    arr = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), a]).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _layer(color, a: np.ndarray) -> Image.Image:
    H, W = a.shape
    arr = np.zeros((H, W, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = np.clip(a, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


# ------------------------------------------------------------------ A · token
def _compose_token(sk, kind, ref_h, k, color, margin, W, H):
    unit = ref_h * k
    masks = [_full(p, margin, W, H)[0] for p in sk.pens]
    sea = kind in SEA_KINDS
    accent = _mix(color if kind not in PIN_KINDS else _bright(color, 0.15), (24, 20, 18), 0.08)
    if sea:
        accent = _mix(accent, (48, 78, 92), 0.36)
    face_l = _bright(accent, 0.26)
    face_d = _mix(accent, (20, 16, 14), 0.30)

    bases = []
    un = np.zeros((H, W), bool)
    for m in masks:
        un |= m
    ys, xs = np.where(un)
    y1 = float(ys.max())
    x0, x1 = float(xs.min()), float(xs.max())
    halfw = (x1 - x0) / 2.0
    rx = (0.66 if sea else 0.72) * halfw + (0.10 if sea else 0.12) * unit
    ry = rx * (0.32 if sea else 0.31)
    bases.append((float(x0 + x1) / 2.0, y1, rx, ry))

    tile = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # one soft cast shadow for the whole set of bases
    sh = Image.new("L", (W, H), 0)
    ds = ImageDraw.Draw(sh)
    for cx, cy, rx, ry in bases:
        ds.polygon(_ellipse_pts(cx + 0.035 * unit, cy + 0.10 * unit + ry * 0.25, rx * 1.02, ry * 1.15), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(max(1.0, unit * 0.045)))
    tile = Image.alpha_composite(tile, _layer((4, 5, 8), np.asarray(sh) * 0.78))
    for cx, cy, rx, ry in bases:
        # disc thickness: a darker lip below the top face
        side = Image.new("L", (W, H), 0)
        ImageDraw.Draw(side).polygon(_ellipse_pts(cx, cy + 0.020 * unit, rx, ry), fill=255)
        tile = Image.alpha_composite(tile, _vgrad(np.asarray(side) > 127, _mix(face_d, (24, 18, 14), 0.35),
                                                  (30, 24, 18), cy - ry, cy + ry + 0.05 * unit))
        # metal rim
        rim = Image.new("L", (W, H), 0)
        ImageDraw.Draw(rim).polygon(_ellipse_pts(cx, cy, rx, ry), fill=255)
        tile = Image.alpha_composite(tile, _vgrad(np.asarray(rim) > 127, (252, 238, 208), (150, 118, 78),
                                                  cy - ry, cy + ry))
        # painted top face
        top = Image.new("L", (W, H), 0)
        ImageDraw.Draw(top).polygon(_ellipse_pts(cx, cy - 0.004 * unit, rx * 0.855, ry * 0.80), fill=255)
        tile = Image.alpha_composite(tile, _vgrad(np.asarray(top) > 127, _bright(accent, 0.34), face_d,
                                                  cy - ry, cy + ry))
        # engraved inner ring + dark edge on the painted face
        ring = Image.new("L", (W, H), 0)
        dr = ImageDraw.Draw(ring)
        dr.polygon(_ellipse_pts(cx, cy - 0.006 * unit, rx * 0.70, ry * 0.62), fill=0)
        dr.polygon(_ellipse_pts(cx, cy - 0.006 * unit, rx * 0.65, ry * 0.57), fill=255)
        tile = Image.alpha_composite(tile, _layer(_mix(accent, CREAM, 0.28), np.asarray(ring) * 0.40))
    # figures: warm dark ink + delicate 1 px parchment rim, standing on the bases
    for pen, m in zip(sk.pens, masks):
        dist = ndimage.distance_transform_edt(~m)
        rim_m = (dist <= max(1.0, 1.15 * k)) & ~m
        tile = Image.alpha_composite(tile, _layer(_bright(PARCH, 0.35), rim_m * 225))
        tile = Image.alpha_composite(tile, _body(pen, margin, W, H, INK_TOKEN, boost=0.10))
    return tile


# ------------------------------------------------------------------ B · editorial
def _wake(tile, kind, unit, cx, y1, x0, x1, k, sea):
    lay = Image.new("RGBA", tile.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if sea:
        # V wake trailing in open water behind the stern (clear of hull and oars)
        ax, ay = x0 - 0.03 * unit, y1 - 0.01 * unit
        for dy, al0 in ((-0.20, 150), (0.16, 170)):
            p0 = (ax, ay)
            p1 = (ax - 0.26 * unit, ay + dy * 0.30 * unit)
            p2 = (ax - 0.42 * unit, ay + dy * unit)
            pts = []
            for i in range(13):
                t = i / 12.0
                pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                            (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
            for i, pt in enumerate(pts[:-1]):
                f = 1.0 - i / (len(pts) - 1)
                d.line([pt, pts[i + 1]], fill=CREAM + (int(al0 * f ** 0.7),),
                       width=max(1, int(round((0.5 + 1.3 * f) * k))))
        for i, (rr, al) in enumerate(((0.026, 120), (0.020, 88), (0.014, 58))):
            ccx = ax - (0.50 + 0.14 * i) * unit
            ccy = ay + (0.20 if i % 2 == 0 else 0.20 - 0.34 * (1 if i == 1 else 0)) * unit
            d.ellipse([ccx - rr * unit, ccy - rr * unit * 0.46, ccx + rr * unit, ccy + rr * unit * 0.46],
                      fill=CREAM + (al,))
    else:
        for i, (dd, rr, al) in enumerate(((0.14, 0.036, 125), (0.29, 0.027, 95), (0.44, 0.020, 66))):
            fx = cx - dd * unit
            fy = y1 + (0.012 if i % 2 == 0 else 0.028) * unit
            d.ellipse([fx - rr * unit, fy - rr * unit * 0.44, fx + rr * unit, fy + rr * unit * 0.44],
                      fill=CREAM + (al,))
        for dd, al in ((0.22, 62), (0.36, 44)):
            fx, fy = cx - dd * unit, y1 - 0.085 * unit
            d.ellipse([fx - 0.008 * unit, fy - 0.008 * unit, fx + 0.008 * unit, fy + 0.008 * unit],
                      fill=CREAM + (al,))
    tile.alpha_composite(lay)


def _compose_editorial(sk, kind, ref_h, k, color, margin, W, H, phase=0.0):
    unit = ref_h * k
    masks = [_full(p, margin, W, H)[0] for p in sk.pens]
    un = np.zeros((H, W), bool)
    for m in masks:
        un |= m
    cx, y1, x0, x1 = _crop(un, unit)
    sea = kind in SEA_KINDS

    tile = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("L", (W, H), 0)
    if sea:
        ImageDraw.Draw(sh).polygon(_ellipse_pts(cx, y1 - 0.02 * unit, 0.50 * unit, 0.085 * unit), fill=115)
    else:
        ImageDraw.Draw(sh).polygon(_ellipse_pts(cx, y1 - 0.005 * unit, 0.34 * unit, 0.10 * unit), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(max(1.0, unit * 0.04)))
    tile = Image.alpha_composite(tile, _layer((6, 7, 10), np.asarray(sh) * 0.85))
    # silhouette: warm dark sepia-slate + 1.2 px translucent parchment edge
    e = max(1.0, 1.2 * k)
    for pen, m in zip(sk.pens, masks):
        dist = ndimage.distance_transform_edt(~m)
        edge = dist <= e
        al = np.clip(255.0 * 0.55 * (1.0 - dist / (e * 1.6)), 0, 255)
        al = np.where(edge, al, 0)
        fe = Image.fromarray(al.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.3 * k))
        tile = Image.alpha_composite(tile, _layer(PARCH, np.asarray(fe)))
        tile = Image.alpha_composite(tile, _body(pen, margin, W, H, INK_EDIT))
    _wake(tile, kind, unit, cx, y1, x0, x1, k, sea)
    return tile


# ------------------------------------------------------------------ C · glow
def _compose_glow(sk, kind, ref_h, k, color, margin, W, H):
    unit = ref_h * k
    masks = [_full(p, margin, W, H)[0] for p in sk.pens]
    un = np.zeros((H, W), bool)
    for m in masks:
        un |= m
    gc = style_glow_color(kind, color)
    dist = ndimage.distance_transform_edt(~un)
    cx, y1, x0, x1 = _crop(un, unit)
    tile = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).polygon(_ellipse_pts(cx, y1 - 0.01 * unit, 0.42 * unit, 0.10 * unit), fill=115)
    sh = sh.filter(ImageFilter.GaussianBlur(max(1.0, unit * 0.05)))
    tile = Image.alpha_composite(tile, _layer((5, 6, 9), np.asarray(sh) * 0.8))
    for reach, blur, amax in ((0.155, 0.055, 58), (0.068, 0.022, 138), (0.024, 0.009, 236)):
        band = np.clip(1.0 - dist / (reach * unit), 0, 1) ** 1.35
        band = ndimage.gaussian_filter(band, max(0.8, blur * unit))
        tile = Image.alpha_composite(tile, _layer(gc, band * amax))
    catch = np.clip(1.0 - dist / (0.012 * unit), 0, 1) ** 1.2 * (~un)
    tile = Image.alpha_composite(tile, _layer(_bright(gc, 0.55), catch * 150))
    for pen in sk.pens:
        tile = Image.alpha_composite(tile, _body(pen, margin, W, H, INK_GLOW))
    return tile


# ------------------------------------------------------------------ D · coin
def _emblem(d, kind, cx, cy, R):
    """Single-colour, ultra-legible emblem inside the coin (R = emblem radius, SS px)."""
    Wd = max(2, int(round(R * 0.10)))

    def P(x, y):
        return (cx + x * R, cy + y * R)

    def ln(p0, p1, w=Wd):
        d.line([P(*p0), P(*p1)], fill=255, width=w, joint="curve")

    def poly(pts):
        d.polygon([P(*p) for p in pts], fill=255)

    def ring(r, w=Wd):
        d.ellipse([cx - r * R, cy - r * R, cx + r * R, cy + r * R], outline=255, width=w)

    if kind == "army":
        # crossed spears behind a round shield: the fastest-reading military mark
        for s in (1, -1):
            ln((-0.82 * s, 0.84), (0.60 * s, -0.86), max(2, int(Wd * 0.85)))
            poly([(0.64 * s, -0.94), (0.36 * s, -0.70), (0.50 * s, -0.54)])
        d.ellipse([cx - 0.52 * R, cy - 0.52 * R, cx + 0.52 * R, cy + 0.52 * R], fill=255)
        d.ellipse([cx - 0.38 * R, cy - 0.38 * R, cx + 0.38 * R, cy + 0.38 * R], fill=0)
        d.ellipse([cx - 0.13 * R, cy - 0.13 * R, cx + 0.13 * R, cy + 0.13 * R], fill=255)
    elif kind == "people":
        ln((0.56, -0.74), (0.56, 0.78), max(2, int(Wd * 0.85)))
        for dx, sc, dy in ((-0.30, 1.0, 0.0), (0.14, 0.80, 0.10)):
            hx, hy = dx, -0.26 + dy
            d.ellipse([cx + (hx - 0.16 * sc) * R, cy + (hy - 0.16 * sc) * R,
                       cx + (hx + 0.16 * sc) * R, cy + (hy + 0.16 * sc) * R], fill=255)
            poly([(hx - 0.20 * sc, hy + 0.15 * sc), (hx + 0.20 * sc, hy + 0.15 * sc),
                  (hx + 0.30 * sc, 0.80), (hx - 0.30 * sc, 0.80)])
    elif kind == "apostle_land":
        ring(0.32, max(2, int(Wd * 0.65)))
        d.ellipse([cx - 0.15 * R, cy - 0.32 * R, cx + 0.15 * R, cy - 0.02 * R], fill=255)
        poly([(-0.24, 0.0), (0.24, 0.0), (0.40, 0.80), (-0.40, 0.80)])
        ln((0.50, 0.78), (0.50, -0.58), max(2, int(Wd * 0.85)))
        pts = [P(0.50, -0.58)]
        for i in range(7):
            a = -math.pi / 2 + i * math.pi / 8
            pts.append(P(0.50 + 0.16 * math.cos(a), -0.58 + 0.16 * math.sin(a)))
        d.line(pts, fill=255, width=max(2, int(Wd * 0.85)), joint="curve")
    elif kind in ("apostle_sea", "merchant_sea"):
        ln((0.0, 0.16), (0.0, -0.80), max(2, int(Wd * 0.80)))
        poly([(0.05, -0.74), (0.05, 0.08), (0.68, 0.08)])                    # main sail
        poly([(-0.05, -0.66), (-0.05, 0.08), (-0.48, 0.08)])                 # fore sail
        hull = [(-0.84, 0.18), (0.84, 0.18)]
        for i in range(13):
            t = i / 12.0
            hull.append((0.84 - 1.68 * t, 0.18 + 0.62 * math.sin(math.pi * t) ** 0.75))
        poly(hull[::-1])
        if kind == "merchant_sea":
            d.rectangle([cx - 0.26 * R, cy - 0.02 * R, cx - 0.08 * R, cy + 0.14 * R], fill=255)
    elif kind == "merchant_land":
        # dromedary profile: hump, long neck, small head, four legs, pack crate
        d.ellipse([cx - 0.40 * R, cy - 0.02 * R, cx + 0.22 * R, cy + 0.26 * R], fill=255)
        d.ellipse([cx - 0.26 * R, cy - 0.24 * R, cx - 0.02 * R, cy + 0.04 * R], fill=255)
        ln((0.12, 0.02), (0.34, -0.40), max(3, int(Wd * 1.0)))
        d.ellipse([cx + 0.26 * R, cy - 0.52 * R, cx + 0.50 * R, cy - 0.36 * R], fill=255)
        ln((0.50, -0.44), (0.62, -0.38), max(2, int(Wd * 0.7)))
        for lx in (-0.34, -0.16, 0.02, 0.16):
            ln((lx, 0.16), (lx + 0.02, 0.66), max(2, int(Wd * 0.8)))
        ln((-0.40, 0.08), (-0.56, 0.24), max(2, int(Wd * 0.6)))
        d.rectangle([cx - 0.30 * R, cy - 0.44 * R, cx - 0.10 * R, cy - 0.24 * R], fill=255)
    elif kind == "church":
        ln((0.0, -0.72), (0.0, 0.30), int(Wd * 1.25))
        ln((-0.30, -0.36), (0.30, -0.36), int(Wd * 1.25))
        poly([(-0.60, 0.74), (-0.60, 0.30), (0.0, -0.04), (0.60, 0.30), (0.60, 0.74)])
        poly([(-0.12, 0.74), (-0.12, 0.42), (0.02, 0.30), (0.16, 0.42), (0.16, 0.74)])
    elif kind == "clash":
        for s in (1, -1):
            ln((-0.64 * s, 0.60), (0.56 * s, -0.64), int(Wd * 1.1))
            poly([(0.58 * s, -0.66), (0.28 * s, -0.52), (0.46 * s, -0.36)])
            gx, gy = -0.38 * s, 0.34
            ln((gx - 0.15, gy - 0.15), (gx + 0.15, gy + 0.15), int(Wd * 0.9))
    elif kind == "kingdom":
        poly([(-0.58, 0.32), (0.58, 0.32), (0.52, 0.54), (-0.52, 0.54)])
        for dx, hgt in ((-0.42, 0.28), (0.0, 0.50), (0.42, 0.28)):
            poly([(dx - 0.17, 0.30), (dx, 0.30 - hgt), (dx + 0.17, 0.30)])
            d.ellipse([cx + (dx - 0.06) * R, cy + (0.30 - hgt - 0.06) * R,
                       cx + (dx + 0.06) * R, cy + (0.30 - hgt + 0.06) * R], fill=255)


def _compose_coin(sk, kind, ref_h, k, color, margin, W, H):
    unit = ref_h * k
    masks = [_full(p, margin, W, H)[0] for p in sk.pens]
    un = np.zeros((H, W), bool)
    for m in masks:
        un |= m
    cx, y1, x0, x1 = _crop(un, unit)
    sea = kind in SEA_KINDS
    R = unit * (0.30 if kind in PIN_KINDS else 0.33)
    cy = y1 - R * 0.94
    face = _mix(SLATE, (28, 34, 42), 0.25) if sea else _mix(BRONZE, (52, 36, 24), 0.18)
    face_l, face_d = _bright(face, 0.20), _mix(face, (24, 18, 14), 0.45)

    tile = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh = Image.new("L", (W, H), 0)
    ImageDraw.Draw(sh).polygon(_ellipse_pts(cx + 0.05 * R, cy + R * 1.00, R * 0.98, R * 0.34), fill=175)
    sh = sh.filter(ImageFilter.GaussianBlur(max(1.0, R * 0.10)))
    tile = Image.alpha_composite(tile, _layer((4, 5, 8), np.asarray(sh) * 0.80))
    rim = Image.new("L", (W, H), 0)
    ImageDraw.Draw(rim).polygon(_ellipse_pts(cx, cy, R, R), fill=255)
    tile = Image.alpha_composite(tile, _vgrad(np.asarray(rim) > 127, (238, 206, 148), (124, 88, 42),
                                              cy - R, cy + R))
    face_m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(face_m).ellipse([cx - R * 0.88, cy - R * 0.88, cx + R * 0.88, cy + R * 0.88], fill=255)
    tile = Image.alpha_composite(tile, _vgrad(np.asarray(face_m) > 127, face_l, face_d, cy - R, cy + R))
    ring = Image.new("L", (W, H), 0)
    rd = ImageDraw.Draw(ring)
    rd.ellipse([cx - R * 0.855, cy - R * 0.855, cx + R * 0.855, cy + R * 0.855], outline=255,
               width=max(1, int(R * 0.035)))
    rd.ellipse([cx - R * 0.70, cy - R * 0.70, cx + R * 0.70, cy + R * 0.70], outline=150,
               width=max(1, int(R * 0.022)))
    tile = Image.alpha_composite(tile, _layer(_mix(face_d, (12, 9, 7), 0.4), np.asarray(ring) * 0.75))
    em = Image.new("L", (W, H), 0)
    _emblem(ImageDraw.Draw(em), kind, cx, cy + R * 0.02, R * 0.60)
    emc = (246, 234, 208) if not sea else (236, 240, 236)
    tile = Image.alpha_composite(tile, _layer(emc, np.asarray(em)))
    hi = Image.new("L", (W, H), 0)
    ImageDraw.Draw(hi).arc([cx - R * 0.97, cy - R * 0.97, cx + R * 0.97, cy + R * 0.97],
                           200, 292, fill=255, width=max(1, int(R * 0.10)))
    hi = hi.filter(ImageFilter.GaussianBlur(max(1.0, R * 0.025)))
    tile = Image.alpha_composite(tile, _layer((255, 248, 232), np.asarray(hi) * 0.55))
    return tile


# ------------------------------------------------------------------ raster styles
_CACHE_A: dict = {}
_KEY = np.array([255, 0, 255], np.float32)


def _matte(path: Path) -> Image.Image:
    key = str(path)
    if key in _CACHE_A:
        return _CACHE_A[key]
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    score = (np.minimum(R, B) - G) / 255.0
    alpha = 1.0 - np.clip((score - 0.12) / 0.40, 0, 1)
    alpha = ndimage.gaussian_filter(alpha, 0.6)
    al = np.clip(alpha, 0, 1)[..., None]
    rgb = (a - (1 - al) * _KEY) / np.maximum(al, 1e-3)
    rgb = np.clip(rgb, 0, 255)
    rgb = np.where(al > 0.995, a, rgb)
    al_m = (alpha > 0.55)
    lab, n = ndimage.label(al_m)
    if n > 1:
        sizes = ndimage.sum(al_m, lab, range(1, n + 1))
        keep = np.zeros(n + 1, bool)
        keep[1:] = sizes > max(40, sizes.max() * 0.06)
        alpha = alpha * keep[lab]
    img = Image.fromarray(np.dstack([rgb, (alpha * 255)]).astype(np.uint8), "RGBA")
    img = img.crop(img.getchannel("A").point(lambda v: 255 if v > 110 else 0).getbbox())
    _CACHE_A[key] = img
    return img


def _solid_h(alpha: np.ndarray) -> int:
    """Height of the visually solid body (thin standards/spears do not count)."""
    rows = (alpha > 0.5).sum(1)
    if rows.max() == 0:
        return int(alpha.shape[0])
    return int((rows > rows.max() * 0.15).sum())


_SOLID: dict = {}


def _code_solid(kind: str) -> float:
    """Solid height (final px, scale 1) of the code silhouette for this kind."""
    if kind in _SOLID:
        return _SOLID[kind]
    sk, k, _ = _pens(kind, 1.0, 0.0, (150, 118, 78))
    m = np.zeros_like(np.asarray(sk.pens[0].m) > 127)
    for p in sk.pens:
        m |= np.asarray(p.m) > 127
    _SOLID[kind] = _solid_h(m.astype(np.float32)) / SS
    return _SOLID[kind]


def _raster_tile(style: str, kind: str, scale: float):
    p = GEN / f"{STYLES[style]['letter'].lower()}_{kind}.png"
    im = _matte(p)
    al = np.asarray(im.getchannel("A")).astype(np.float32) / 255.0
    # match the *solid body* height to the code silhouette, not the raw bbox:
    # a tall standard or a wide brim must not make the figures smaller
    if kind in SOLID_FIT:
        target = _code_solid(kind) * scale
        solid = max(1, _solid_h(al))
        h = int(round(target / solid * im.height))
    else:
        h = int(round(U.HEIGHT_REF[kind] * scale))
    h = int(min(max(h, 0.62 * U.HEIGHT_REF[kind] * scale), 1.55 * U.HEIGHT_REF[kind] * scale))
    r = h / im.height
    w = max(1, int(round(im.width * r)))
    im = im.convert("RGBa").resize((w, max(1, h)), Image.LANCZOS).convert("RGBA")
    margin = int(round(0.20 * h)) + 6
    tile = Image.new("RGBA", (w + 2 * margin, h + 2 * margin), (0, 0, 0, 0))
    al = np.asarray(im.getchannel("A")).astype(np.float32) / 255.0
    sh = ndimage.gaussian_filter(al, max(1.0, 0.040 * h))
    sh = ndimage.shift(sh, (0.045 * h, 0.012 * h), order=1)
    pad = np.zeros((tile.height, tile.width), np.float32)
    pad[margin:margin + h, margin:margin + w] = sh
    tile.alpha_composite(_layer((4, 5, 8), pad * 255 * 0.60))
    tile.alpha_composite(im, (margin, margin))
    return tile, (margin + w / 2.0, margin + h)


# ------------------------------------------------------------------ public
def render(kind: str, style: str, scale: float = 1.0, phase: float = 0.0,
           color=(150, 118, 78), variant: int = 0):
    """Return (RGBA tile, (anchor_x, anchor_y)) for one unit in one style."""
    if STYLES[style]["raster"]:
        return _raster_tile(style, kind, scale)
    ref_h = U.HEIGHT_REF[kind]
    margin_k = 0.42 * ref_h
    sk, k, (w, h, ax, ay) = _pens(kind, scale, phase, color, variant)
    margin = int(round(margin_k * k))
    pw, ph = sk.pens[0].m.size
    W, H = pw + 2 * margin, ph + 2 * margin
    if style == "token":
        img = _compose_token(sk, kind, ref_h, k, color, margin, W, H)
    elif style == "editorial":
        img = _compose_editorial(sk, kind, ref_h, k, color, margin, W, H, phase)
    elif style == "glow":
        img = _compose_glow(sk, kind, ref_h, k, color, margin, W, H)
    elif style == "coin":
        img = _compose_coin(sk, kind, ref_h, k, color, margin, W, H)
    else:
        raise ValueError(style)
    out = img.resize((max(1, round(W / SS)), max(1, round(H / SS))), Image.LANCZOS)
    return out, (((ax + PAD) * k + margin) / SS, ((ay + PAD) * k + margin) / SS)


def draw(img, kind: str, style: str, x, y, scale=1.0, phase=0.0, color=(150, 118, 78), variant=0):
    tile, (ax, ay) = render(kind, style, scale, phase, color, variant)
    px, py = int(round(x - ax)), int(round(y - ay))
    img.alpha_composite(tile, (max(0, px), max(0, py)), (max(0, -px), max(0, -py)))
    return (px, py, px + tile.width, py + tile.height)


def prewarm(styles=None, kinds=None, scales=(1.0,)):
    for st in (styles or ORDER):
        for kind in (kinds or U.KINDS):
            for sc in scales:
                render(kind, st, sc)
    return len(_CACHE_A)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "sheet":
        import unit_styles_sheet
        unit_styles_sheet.build()
    else:
        print(__doc__)
