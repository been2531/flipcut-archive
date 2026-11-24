#!/usr/bin/env python3
"""FlipCut · 3시대 지도 톤 비교 시트 — biblical / historical_war / modern_geo.

재생목록 3종의 **시대별 지도 베이스플레이트 그레이딩**과 `assets_docu` 유닛의
**luma 기반 자동 가독성 분리**(밝은 지형 → 국소 소프트 스크림 / 어두운 지형 → 림 대비)를
한 장에서 비교한다. 새로 그린 지도가 아니라 기존 자산의 재조합이다.

  plate  : work/timelapse/data/bible_s2_z7.jpg · bible_mid_z8.jpg · poland_z8.jpg
           (NASA Blue Marble shaded relief, GIBS / public domain)
           그레이딩 계수는 playlist_presets.json 의 map_plate.grading 그대로
  geo    : data/bible/*.geojson (Cliopatria CC BY 4.0) · geo_bank/historical_war/
           cliopatria_snapshots/1939.geojson · geo_bank/modern_geo/shipping_routes.json
           · Natural Earth 10m admin0 / coastline
  units  : assets_docu/*.png (manifest.json) — docu_sheet.unit() 의 스프라이트 수학 그대로
  문법   : docu_sheet.T / D.arrow / D.aa_tile / D.smooth, civ_sheet.banner (다크 슬레이트 배너)

  python3 eras_sheet.py cut A|B|C|all      # out_eras/eras_A..C.png (1620x2880)
  python3 eras_sheet.py sheet              # downloads/flipcut_3eras_map_tone_sheet.png

정지 시트만 — MP4 · TTS · 오디오 · GitHub 푸시 없음.

프리셋 대비 한 곳만 보정한다: modern_geo 의 navy tint(land_mix 0.24)는 이미 어두운 판을
전제하므로, 밝은 사막 판에서는 목표 톤(다크 네이비 브리핑)에 닿지 않는다(실측 land L 0.62).
그래서 land/sea mix 0.55 + 노출 0.78 로 목표색 land (24,30,40) 에 맞췄다 — 시트의 C 컷
캡션에 실측 L 을 그대로 적었다. 나머지 두 판은 프리셋 계수 그대로다.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import box, shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
for p in (str(HERE), str(HERE / "geo_bank")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bank as GB                # noqa: E402  geo_bank/bank.py
import bible_data as BD          # noqa: E402
import bible_empires as BE       # noqa: E402
import civ_sheet as CIV          # noqa: E402
import docu_sheet as D           # noqa: E402

S = 1.5
W, H = 1080, 1920
CW, CH = int(W * S), int(H * S)
DOWNLOADS = Path("/workspace/downloads")
OUTS = HERE / "out_eras"

FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONT / "Cinzel-Bold.ttf")
MONT_BLACK = str(FONT / "Montserrat-Black.ttf")
MONT_B = str(FONT / "Montserrat-Bold.ttf")
MONT_SB = str(FONT / "Montserrat-SemiBold.ttf")
PLAY_IT = str(FONT / "PlayfairDisplay-Italic-Black.ttf")
KR = D.KR

CREAM = (247, 242, 231)
BRASS = (223, 199, 160)
MUTED = (189, 185, 175)

PRESETS = json.loads((HERE / "playlist_presets.json").read_text())
NE_SHP = Path("/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp")

# ---------------------------------------------------------------- camera / plate


class Cam(BE.Cam):
    """BE.Cam + a plate crop that clamps instead of asserting at raster edges."""

    def __init__(self, lon0, lon1, top_lat, w=CW, h=CH):
        super().__init__(lon0, lon1, top_lat, w=w, h=h)


def plate_crop(meta: dict, cam: Cam) -> Image.Image:
    wp, ox, oy = meta["wp"], meta["ox"], meta["oy"]
    plate = Image.open(meta["file"]).convert("RGB")
    x0 = (cam.lon0 + 180) / 360 * wp
    x1 = (cam.lon1 + 180) / 360 * wp
    y0 = BE._mercf(cam.top_lat) * wp
    y1 = y0 + (x1 - x0) * cam.h / cam.w
    b = (x0 - ox, y0 - oy, x1 - ox, y1 - oy)
    out = Image.new("RGB", (cam.w, cam.h), (8, 12, 18))
    cx0, cy0 = max(0, int(b[0])), max(0, int(b[1]))
    cx1, cy1 = min(plate.width, int(b[2])), min(plate.height, int(b[3]))
    if cx1 > cx0 and cy1 > cy0:
        part = plate.crop((cx0, cy0, cx1, cy1))
        px = round((cx0 - b[0]) / (b[2] - b[0]) * cam.w)
        py = round((cy0 - b[1]) / (b[3] - b[1]) * cam.h)
        pw = round((cx1 - cx0) / (b[2] - b[0]) * cam.w)
        ph = round((cy1 - cy0) / (b[3] - b[1]) * cam.h)
        out.paste(part.resize((max(1, pw), max(1, ph)), Image.LANCZOS), (px, py))
    return out


def meta(name: str) -> dict:
    return json.loads((HERE / "data" / f"{name}.json").read_text())


# ---------------------------------------------------------------- geometry loader


@lru_cache(maxsize=8)
def ne_region(bounds: tuple):
    """Natural Earth 10m admin0 clipped to a lon/lat box → (land, [(name, geom)])."""
    import shapefile
    reg = box(*bounds)
    land_gs, countries = [], []
    r = shapefile.Reader(str(NE_SHP))
    fields = [f[0] for f in r.fields[1:]]
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        b = shp.bbox
        if b[2] < bounds[0] or b[0] > bounds[2] or b[3] < bounds[1] or b[1] > bounds[3]:
            continue
        g = shape(shp.__geo_interface__)
        if not g.is_valid:
            g = g.buffer(0)
        gg = g.intersection(reg)
        if gg.is_empty:
            continue
        land_gs.append(gg)
        d = dict(zip(fields, rec))
        countries.append((d.get("NAME_EN") or d.get("NAME"), gg))
    return unary_union(land_gs), countries


def geom_bible(key: str):
    _p, g = BD.load(key)
    return g


def geom_borders(year: int):
    """Cliopatria snapshot → [(name, geom)] (CC BY 4.0)."""
    p = HERE / "geo_bank" / "historical_war" / "cliopatria_snapshots" / f"{year}.geojson"
    feats = json.loads(p.read_text())["features"]
    out = []
    for f in feats:
        g = shape(f["geometry"])
        if not g.is_valid:
            g = g.buffer(0)
        out.append((f["properties"]["name"], g))
    return out


def land_mask(cam: Cam, land) -> Image.Image:
    m = Image.new("L", (cam.w, cam.h), 0)
    d = ImageDraw.Draw(m)
    for g in getattr(land, "geoms", [land]):
        if g.geom_type != "Polygon":
            continue
        d.polygon(cam.ring(g.exterior.coords), fill=255)
        for r in g.interiors:
            d.polygon(cam.ring(r.coords), fill=0)
    return m


def raster(cam: Cam, geom, clip) -> Image.Image:
    m = Image.new("L", (cam.w, cam.h), 0)
    d = ImageDraw.Draw(m)
    g = geom.intersection(clip)
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon" or p.area <= 0:
            continue
        d.polygon(cam.ring(p.exterior.coords), fill=255)
        for r in p.interiors:
            d.polygon(cam.ring(r.coords), fill=0)
    return m


# ---------------------------------------------------------------- grading (presets)

def grade_warm(raw: Image.Image, lm: Image.Image) -> Image.Image:
    """biblical map_plate: warm_sand_teal_satellite (BE.grade = same coefficients)."""
    return BE.grade(raw, lm).convert("RGBA")


def _vig(w: int, h: int, amount: float, power: float, rx: float = 1.6, ry: float = 1.3) -> np.ndarray:
    yy = np.arange(h, dtype=np.float32)[:, None] / h
    xx = np.arange(w, dtype=np.float32)[None, :] / w
    rr = np.sqrt(((xx - 0.5) * rx) ** 2 + ((yy - 0.5) * ry) ** 2)
    return np.clip(1.0 - amount * np.clip(rr - 0.25, 0, 2) ** power, 0.45, 1.0)[..., None]


def grade_slate(raw: Image.Image, lm: Image.Image) -> Image.Image:
    """historical_war map_plate: cold_slate_tactical (paint_mute 계수 그대로)."""
    g = PRESETS["playlists"]["historical_war"]["map_plate"]["grading"]
    a = np.asarray(raw).astype(np.float32)
    lum = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
    rgb = lum[..., None] + (a - lum[..., None]) * float(g["desaturation"])
    land = np.asarray(lm) > 127
    rgb[land] = rgb[land] * (1 - g["land_mix"]) + np.array(g["land_rgb"], np.float32) * g["land_mix"]
    rgb[~land] = rgb[~land] * (1 - g["sea_mix"]) + np.array(g["sea_rgb"], np.float32) * g["sea_mix"]
    rgb = (rgb - 127.5) * float(g["contrast"]) + 127.5
    rgb = np.clip(rgb * float(g["brightness"]), 0, 255)
    rgb = rgb * _vig(CW, CH, 0.14, 1.5)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")


def grade_navy(raw: Image.Image, lm: Image.Image) -> Image.Image:
    """modern_geo map_plate: dark_navy_briefing (satellite_finish + navy tint)."""
    g = PRESETS["playlists"]["modern_geo"]["map_plate"]["grading"]
    a = np.asarray(raw).astype(np.float32)
    land = np.asarray(lm) > 127
    lum = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
    rgb = lum[..., None] + (a - lum[..., None]) * float(g["land_saturation"])
    rgb[land] *= float(g["land_brightness"])
    # shelf: shallow-water band just outside the coast
    sh = np.asarray(lm.filter(ImageFilter.GaussianBlur(26)), np.float32) / 255.0
    sh = np.clip(sh * 1.9, 0, 1) * (~land)
    sea = np.array(g["shelf"]["sea_rgb"], np.float32)
    rgb = rgb * (1 - sh[..., None] * g["shelf"]["amount"]) + sea * (sh[..., None] * g["shelf"]["amount"])
    nt = g["navy_charcoal_tint"]
    # 프리셋 land_mix 0.24 는 이미 어두운 판을 전제한다. 밝은 사막 판(land L≈0.72)에서는
    # 목표 톤(dark navy briefing)에 닿지 않아(실측 L 0.62) land/sea mix 를 0.55 로 올리고
    # 노출을 0.78 로 내려 목표색 land (24,30,40) 에 맞춘다 — 3시대 대비를 성립시키는 보정.
    lm_ = max(float(nt["land_mix"]), 0.55)
    sm_ = max(float(nt["sea_mix"]), 0.55)
    rgb[land] = rgb[land] * (1 - lm_) + np.array(nt["land_target_rgb"], np.float32) * lm_
    rgb[~land] = rgb[~land] * (1 - sm_) + np.array(nt["sea_target_rgb"], np.float32) * sm_
    rgb = (rgb - 127.5) * float(g["contrast"]) + 127.5
    rgb = np.clip(rgb * 0.78 + 2.0, 0, 255)
    rgb = rgb * _vig(CW, CH, g["vignette"]["amount"], g["vignette"]["power"], 1.0, 1.0)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")


# ---------------------------------------------------------------- luma toolkit

def _lin(c: float) -> float:
    c = c / 255.0 if c > 1.0 else c
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rel_lum(rgb) -> float:
    return 0.2126 * _lin(rgb[0]) + 0.7152 * _lin(rgb[1]) + 0.0722 * _lin(rgb[2])


def contrast_ratio(l1: float, l2: float) -> float:
    a, b = sorted((max(0.0, l1), max(0.0, l2)))
    return round((b + 0.05) / (a + 0.05), 2)


def px_rect(rect) -> tuple:
    return tuple(int(round(v * S)) for v in rect)


def local_luma(arr: np.ndarray, rect, pad: float = 8.0) -> float:
    x0, y0, x1, y1 = px_rect(rect)
    p = int(pad * S)
    sub = arr[max(0, y0 - p):min(CH, y1 + p), max(0, x0 - p):min(CW, x1 + p)]
    if sub.size == 0:
        return 0.0
    return float((sub[..., 0] * 0.299 + sub[..., 1] * 0.587 + sub[..., 2] * 0.114).mean() / 255.0)


def soft_scrim(img: Image.Image, rect, alpha: float, pad: float = 16.0,
               blur: float = 20.0, color=(7, 9, 12)) -> None:
    """국소 소프트 스크림 — a feathered dark patch, never a box."""
    if alpha <= 0.5:
        return
    x0, y0, x1, y1 = px_rect(rect)
    p = pad * S
    m = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(m).rounded_rectangle([x0 - p, y0 - p * 0.7, x1 + p, y1 + p * 0.8],
                                        radius=p * 0.9, fill=int(min(255, alpha)))
    m = m.filter(ImageFilter.GaussianBlur(blur * S))
    lay = Image.new("RGBA", (CW, CH), tuple(color) + (0,))
    lay.putalpha(m)
    img.alpha_composite(lay)


def adaptive_text(img: Image.Image, text: str, x: float, y: float, size: float,
                  font_path: str = CINZEL, fill=CREAM, anchor: str = "l",
                  tracking: float = 0.0, stroke: float = 0.7, shadow: bool = True,
                  alpha: float = 1.0, qc=None, tag: str = "", scrim_max: float = 132.0,
                  scrim_pad: float = 14.0) -> dict:
    """D.T + luma-measured local scrim. Returns the ink rect and the measurement."""
    wd, th, _ = BE.measure(text, size, font_path, tracking)
    left = x if anchor == "l" else (x - wd / 2 if anchor == "c" else x - wd)
    rect = (left, y, left + wd, y + th)
    arr = np.asarray(img.convert("RGB"))
    before = local_luma(arr, rect, scrim_pad * 0.5)
    need = max(0.0, (before - 0.42) / 0.34)
    a = min(scrim_max, need * scrim_max)
    soft_scrim(img, rect, a, pad=scrim_pad)
    after = local_luma(np.asarray(img.convert("RGB")), rect, scrim_pad * 0.5)
    r = D.T(img, text, x, y, size, font_path, fill, anchor=anchor, tracking=tracking,
            stroke=stroke, shadow=shadow, alpha=alpha, qc=qc, tag=tag)
    tl = rel_lum(fill)
    return dict(rect=r, luma_before=round(before, 3), luma_after=round(after, 3),
                scrim_alpha=round(a, 1),
                cr_before=contrast_ratio(tl, before * before),
                cr_after=contrast_ratio(tl, after * after))


# ---------------------------------------------------------------- territory / borders

def territory_wash(img: Image.Image, cam: Cam, geom, color, opacity: float,
                   base_rgb: np.ndarray, land, relief_k: float = 0.22) -> Image.Image | None:
    mask = raster(cam, geom, land)
    if not mask.getbbox():
        return None
    x0, y0, x1, y1 = mask.getbbox()
    shade = BE.relief_of(base_rgb, y0, y1, x0, x1, mask.crop((x0, y0, x1, y1)))[..., None]
    yy = np.linspace(0, 1, max(1, y1 - y0))[:, None, None]
    col = np.array(color, np.float32)[None, None, :]
    plate = col * (1.05 - 0.09 * yy)
    out = plate * (1.0 - relief_k * (1.0 - shade))
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    lay.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))
    lay.putalpha(mask.point(lambda v: int(v * opacity)))
    img.alpha_composite(lay)
    er = mask.filter(ImageFilter.MinFilter(9))
    rim = ImageChops.subtract(mask, er)
    dark = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    dark.paste((0, 0, 0, 255), (0, 0), rim.point(lambda v: int(v * 0.22 * opacity)))
    img.alpha_composite(dark)
    return mask


def _rings(cam: Cam, geom, land):
    clip = geom.intersection(land)
    out = []
    for g in getattr(clip, "geoms", [clip]):
        if g.geom_type != "Polygon":
            continue
        out.append(D.smooth(cam.ring(g.exterior.coords), 1))
        for r in g.interiors:
            out.append(D.smooth(cam.ring(r.coords), 1))
    return out


def border_glow(img: Image.Image, cam: Cam, geom, land, glow=(240, 206, 140),
                core=(255, 249, 233), wide: float = 13.0, core_w: float = 2.6) -> None:
    """biblical: 발광 경계 리본 — soft halo + luminous ribbon + cream hairline."""
    rings = _rings(cam, geom, land)
    if not rings:
        return
    gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(gl)
    for ring in rings:
        d.line(ring + [ring[0]], fill=tuple(glow) + (120,), width=int(wide * S), joint="curve")
    gl = gl.filter(ImageFilter.GaussianBlur(9 * S))
    gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.42)))
    img.alpha_composite(gl)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line([(p[0], p[1] + 2.2 * S) for p in ring + [ring[0]]],
               fill=(28, 20, 10, 140), width=int(9 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2 * S)))
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line(ring + [ring[0]], fill=tuple(glow) + (238,), width=max(2, int(5.0 * S)), joint="curve")
    img.alpha_composite(lay)
    D.aa_tile(img, (0, 0, CW, CH), lambda dd, ox, oy, k: [
        dd.line([((p[0] - ox) * k, (p[1] - oy) * k) for p in ring + [ring[0]]],
                fill=tuple(core) + (210,), width=max(1, int(round(core_w * S * k))), joint="curve")
        for ring in rings], pad=6)


def border_lines(img: Image.Image, cam: Cam, geoms, land, rgba, width: float = 1.3,
                 dash: tuple | None = None, under=(0, 0, 0, 26)) -> None:
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for geom in geoms:
        for ring in _rings(cam, geom, land):
            if len(ring) < 2:
                continue
            if dash:
                BE._dashed(d, ring + [ring[0]], under, max(1, int((width + 1.0) * S)),
                           (dash[0] * S, dash[1] * S))
                BE._dashed(d, ring + [ring[0]], rgba, max(1, int(width * S)),
                           (dash[0] * S, dash[1] * S))
            else:
                d.line(ring + [ring[0]], fill=rgba, width=max(1, int(width * S)), joint="curve")
    img.alpha_composite(lay)


def coast_line(img: Image.Image, cam: Cam, land, rgba=(236, 232, 214, 92), width: float = 1.4,
               blur: float = 0.5) -> None:
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for g in getattr(land, "geoms", [land]):
        if g.geom_type != "Polygon":
            continue
        pts = cam.ring(g.exterior.coords)
        if len(pts) > 1:
            d.line(pts, fill=rgba, width=max(1, int(width * S)), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur * S)))


# ---------------------------------------------------------------- units (adaptive)

def unit_docu(img: Image.Image, cam: Cam, aid: str, lon: float, lat: float, h: float = 138.0,
              sat: float = 0.72, qc=None, tag: str | None = None) -> dict:
    """docu_sheet.unit() math + luma-based separation.

    어두운 지형: 실루엣 바깥에 크림 림(1.5 px) → 어두운 배경과 몸이 붙지 않는다.
    밝은 지형: 접지 주변에 어두운 소프트 스크림 → 흰 사막에서 형태가 뜬다.
    """
    sp = Image.open(D.SPRITES / f"{aid}.png").convert("RGBA")
    src = np.asarray(sp).astype(np.float32)
    rgb, al = src[..., :3], src[..., 3:4]
    L = rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    rgb = L[..., None] + (rgb - L[..., None]) * sat
    rgb = np.clip((rgb - 128) * 1.06 + 128 + 2, 0, 255)
    sp = Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")
    sp = sp.crop(sp.getbbox())
    sc = h / sp.height
    sp = sp.resize((max(1, round(sp.width * sc)), max(1, round(h))), Image.LANCZOS)
    x, y = cam.px(lon, lat)
    pw, ph = sp.width, sp.height
    px, py = int(x - pw / 2), int(y - ph)

    arr = np.asarray(img.convert("RGB"))
    bg = local_luma(arr, (px / S, py / S, (px + pw) / S, (py + ph) / S), pad=2)
    # the sprite's own figure luminance (opaque body only)
    fig = np.asarray(sp).astype(np.float32)
    fig_l = (fig[..., 0] * 0.299 + fig[..., 1] * 0.587 + fig[..., 2] * 0.114)
    body = fig[..., 3] > 200
    fig_lum = float(fig_l[body].mean() / 255.0) if body.any() else 0.5

    # bright ground → local scrim, but it never closes the gap to the figure below 0.13 L
    need = max(0.0, (bg - 0.46)) / 0.30 * 150.0
    if fig_lum > bg:
        scrim_a = need
    else:
        room = max(0.0, (bg - fig_lum) - 0.075)
        scrim_a = min(need, room / max(bg, 1e-3) * 255.0)
    delta0 = abs(fig_lum - bg)
    rim_a = np.clip(max(0.0, (0.36 - bg) / 0.28) * 105.0
                    + max(0.0, 0.10 - delta0) / 0.10 * 45.0, 0.0, 155.0)

    # 1) bright terrain → feathered dark scrim under the figure
    if scrim_a > 1:
        m = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(m).ellipse([x - pw * 0.62, y - ph * 0.86, x + pw * 0.62, y + 9 * S],
                                  fill=int(min(255, scrim_a)))
        m = m.filter(ImageFilter.GaussianBlur(15 * S))
        lay = Image.new("RGBA", (CW, CH), (8, 10, 12, 0))
        lay.putalpha(m)
        img.alpha_composite(lay)
    # 2) contact shadow (always) — docu grammar: no pedestal
    sh = Image.new("L", (CW, CH), 0)
    rx, ry = pw * 0.42, max(5.0, ph * 0.055)
    ImageDraw.Draw(sh).ellipse([x - rx, y - ry, x + rx, y + ry], fill=155)
    sh = sh.filter(ImageFilter.GaussianBlur(5.5 * S))
    shadow_l = Image.new("RGBA", (CW, CH), (10, 10, 12, 0))
    shadow_l.putalpha(sh.point(lambda v: int(v * 0.55)))
    img.alpha_composite(shadow_l, (0, int(1.2 * S)))
    # 3) dark terrain → outer cream rim so the silhouette separates
    if rim_a > 1:
        a = sp.getchannel("A")
        edge = ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(5)))
        edge = edge.filter(ImageFilter.GaussianBlur(1.1 * S))
        rim = Image.new("RGBA", sp.size, (238, 232, 214, 0))
        rim.putalpha(edge.point(lambda v: int(v * rim_a / 255.0)))
        base = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        base.alpha_composite(rim, (px, py))
        img.alpha_composite(base)
    img.alpha_composite(sp, (px, py))

    # what the eye actually sees at the silhouette: the 1-3 px band just outside the alpha
    a = sp.getchannel("A")
    band = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(5)), a)
    sub = np.asarray(img.convert("RGB"))[py:py + ph, px:px + pw].astype(np.float32)
    bm = np.asarray(band) > 60
    lums = (sub[..., 0] * 0.299 + sub[..., 1] * 0.587 + sub[..., 2] * 0.114)[bm] / 255 \
        if bm.any() else np.array([bg], np.float32)
    edge_l = float(lums.mean())
    edge_p90 = float(np.percentile(lums, 90))

    rect = (px / S, py / S, (px + pw) / S, (py + ph) / S)
    if qc is not None:
        qc.append((rect, tag or f"UNIT:{aid}"))
    return dict(asset=aid, rect=[round(v, 1) for v in rect], h=h,
                bg_luma=round(bg, 3), figure_luma=round(fig_lum, 3),
                delta_l=round(abs(fig_lum - bg), 3),
                edge_luma=round(edge_l, 3), edge_delta=round(edge_l - bg, 3),
                edge_p90=round(edge_p90, 3), edge_peak_delta=round(edge_p90 - bg, 3),
                scrim_alpha=round(scrim_a, 1), rim_alpha=round(rim_a, 1),
                cr=contrast_ratio(fig_lum * fig_lum, bg * bg),
                edge_cr=contrast_ratio(fig_lum * fig_lum, edge_l * edge_l))


# ---------------------------------------------------------------- arrows / rings

def _path(pts, cam):
    return [cam.px(*p) for p in BE.catmull(pts, 320)]


def glow_path(img: Image.Image, pts, cam, color, width: float, alpha: float = 70.0) -> None:
    pl = _path(pts, cam)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line(pl, fill=tuple(color) + (int(alpha),), width=int(width * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(7 * S)))


def chevrons(img: Image.Image, pts, cam, color, width: float, at=(0.46, 0.64, 0.82),
             size: float = 15.0, alpha: int = 210) -> None:
    pl = _path(pts, cam)
    cum = [0.0]
    for a, b in zip(pl, pl[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    total = cum[-1] or 1.0
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for frac in at:
        target = frac * total
        k = next((i for i, c in enumerate(cum) if c >= target), len(cum) - 1)
        k = max(1, min(len(pl) - 2, k))
        p0, p1 = pl[k - 1], pl[k + 1]
        ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        cx, cy = pl[k]
        for sgn in (-1, 1):
            a2 = ang + sgn * math.radians(38)
            tip = (cx + math.cos(a2) * size * S, cy + math.sin(a2) * size * S)
            d.line([tip, (cx, cy)], fill=tuple(color) + (alpha,), width=max(1, int(width * 0.28 * S)))
    img.alpha_composite(lay)


def ring_km(img: Image.Image, cam: Cam, lon: float, lat: float, km: float, color,
            dash=(9, 9), width: float = 1.2, alpha: int = 150) -> float:
    """Conformal range ring: mercator keeps a geodesic circle circular at this scale."""
    x, y = cam.px(lon, lat)
    km_per_px = (111.32 * math.cos(math.radians(lat))) / (cam.w / cam.x_span)
    r = km / km_per_px
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    seg = 2.5 * S
    circ = 2 * math.pi * r
    step = seg / circ * 360.0
    a = 0.0
    on = dash[0] / (dash[0] + dash[1])
    span = step * (dash[0] / 2.5) * 0.5
    while a < 360.0:
        if on:
            d.arc([x - r, y - r, x + r, y + r], a, a + max(span, step * 0.9),
                  fill=tuple(color) + (alpha,), width=max(1, int(width * S)))
        a += max(span, step * 0.9) if on else step
        on = not on
    img.alpha_composite(lay)
    return r / S


# ---------------------------------------------------------------- rail / scalebar

def rail(img: Image.Image, cam: Cam, lo: float, hi: float, year: float,
         left_label: str, right_label: str, year_label: str, y: float = 1774.0,
         x0: float = 104.0, x1: float = 976.0, accent=(226, 176, 96), qc=None) -> None:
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
    d.line([(xe * S, (y - 12) * S), (xe * S, (y + 9) * S)], fill=tuple(accent) + (235,),
           width=max(2, int(1.8 * S)))
    d.ellipse([(xe - 2.4) * S, (y - 12 - 2.4) * S, (xe + 2.4) * S, (y - 12 + 2.4) * S],
              fill=(248, 232, 202, 255), outline=(28, 20, 12, 210), width=max(1, int(1.0 * S)))
    img.alpha_composite(lay)
    adaptive_text(img, left_label, x0, y + 12, 14, CINZEL, (214, 208, 196), tracking=0.18,
                  stroke=0.4, alpha=0.90, qc=qc, tag="TL-L", scrim_max=70)
    adaptive_text(img, right_label, x1, y + 12, 14, CINZEL, (214, 208, 196), anchor="r",
                  tracking=0.18, stroke=0.4, alpha=0.90, qc=qc, tag="TL-R", scrim_max=70)
    if year_label:
        anc = "r" if frac > 0.78 else "l"
        dxx = -10 if anc == "r" else 10
        adaptive_text(img, year_label, xe + dxx, y - 38, 16, CINZEL, BRASS, anchor=anc,
                      tracking=0.20, stroke=0.5, qc=qc, tag="TL-YEAR", scrim_max=80)


def scalebar(img: Image.Image, cam: Cam, km: float = 200.0, x: float = 104.0,
             y: float = 1668.0, qc=None) -> None:
    lat = (cam.top_lat + cam.lat_bottom()) / 2
    km_deg = 111.32 * math.cos(math.radians(lat))
    px_deg = W / cam.x_span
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
    adaptive_text(img, f"{int(km)} km", x + ln + 10, y - 8, 12.5, CINZEL, (226, 220, 206),
                  tracking=0.14, stroke=0.4, alpha=0.66, qc=qc, tag="SCALE", scrim_max=60)


def compass(img: Image.Image, x: float = 968.0, y: float = 1636.0, qc=None) -> None:
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    col = (236, 230, 216, 150)
    d.line([(x * S, (y + 34) * S), (x * S, (y + 4) * S)], fill=col, width=max(1, int(1.0 * S)))
    d.polygon([(x * S, y * S), ((x - 5) * S, (y + 12) * S), ((x + 5) * S, (y + 12) * S)],
              fill=(236, 230, 216, 165))
    img.alpha_composite(lay)
    adaptive_text(img, "N", x, y + 38, 12.5, CINZEL, (226, 220, 206), anchor="c",
                  tracking=0.14, stroke=0.4, alpha=0.66, qc=qc, tag="N", scrim_max=60)


def credit(img: Image.Image, text: str, qc=None) -> None:
    adaptive_text(img, text, 104, 1846, 11.0, KR, (226, 221, 210), tracking=0.01,
                  stroke=0.3, shadow=True, alpha=0.80, qc=qc, tag="CREDIT", scrim_max=140,
                  scrim_pad=8)
    adaptive_text(img, "FLIPCUT · 3-ERA TONE", 976, 1846, 9.8, CINZEL, (226, 221, 210),
                  anchor="r", tracking=0.22, stroke=0.3, shadow=True, alpha=0.75, qc=qc,
                  tag="CREDIT-R", scrim_max=140, scrim_pad=8)


# ---------------------------------------------------------------- headers

def header(img: Image.Image, overline: str, title: str, year: str, hook: str,
           accent=(240, 206, 140), qc=None, title_max: float = 900.0) -> dict:
    """Era header: luma-measured top scrim, then Cinzel lines (same geometry in all cuts)."""
    arr = np.asarray(img.convert("RGB"))
    band_l = local_luma(arr, (44, 90, W - 44, 360), pad=0)
    strength = float(np.clip(120 + (band_l - 0.30) * 260, 96, 236))
    yy = np.arange(CH, dtype=np.float32).reshape(-1, 1) / S
    scr = np.zeros((CH, 1, 4), np.float32)
    a = np.clip((660 - yy) / 660, 0, 1) ** 1.75 * strength
    a += np.clip((yy - 1660) / 260, 0, 1) * 34
    scr[:, 0, 3] = np.clip(a, 0, 255)[:, 0]
    scr[:, 0, :3] = 7
    img.alpha_composite(Image.fromarray(scr.astype(np.uint8)).resize((CW, CH)))

    r1 = D.T(img, overline, W / 2, 104, 19, CINZEL, accent, anchor="c", tracking=0.40,
             stroke=0.6, alpha=0.94, qc=qc, tag="OVERLINE")
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    y0 = r1[3] + 17
    ImageDraw.Draw(lay).line([((W / 2 - 66) * S, y0 * S), ((W / 2 + 66) * S, y0 * S)],
                             fill=tuple(accent) + (110,), width=max(1, int(1.0 * S)))
    img.alpha_composite(lay)
    ts = BE._fit(title, 100, CINZEL, 0.06, title_max)
    r2 = D.T(img, title, W / 2, y0 + 14, ts, CINZEL, CREAM, anchor="c", tracking=0.06,
             stroke=1.1, qc=qc, tag="TITLE")
    ys = BE._fit(year, 40, CINZEL, 0.30, 820.0)
    r3 = D.T(img, year, W / 2, r2[3] + 22, ys, CINZEL, BRASS, anchor="c", tracking=0.30,
             stroke=0.8, qc=qc, tag="YEAR")
    r4 = D.T(img, hook, W / 2, r3[3] + 16, 21, CINZEL, MUTED, anchor="c", tracking=0.30,
             stroke=0.6, alpha=0.96, qc=qc, tag="HOOK")
    return dict(band_luma=round(band_l, 3), scrim_strength=round(strength, 1),
                title_rect=[round(v, 1) for v in r2])


def tactical_tag(img: Image.Image, cam: Cam, lon: float, lat: float, text: str,
                 below: bool = False, size: float = 22, dx: float = 0.0,
                 accent=(242, 239, 230), qc=None, tag: str = "") -> dict:
    """historical_war state label: Montserrat upper + tracking, dot + hairline, no box."""
    x, y = cam.px(lon, lat)
    x, y = x / S + dx, y / S
    wd, th, _ = BE.measure(text, size, MONT_B, 0.16)
    top = (y + 22) if below else (y - 22 - th)
    left = x - wd / 2
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(x * S, (y - (7 if below else -7)) * S), (x * S, (top - (5 if below else -5)) * S)],
           fill=tuple(accent) + (110,), width=max(1, int(1.0 * S)))
    d.ellipse([(x - 3.0) * S, (y - 3.0) * S, (x + 3.0) * S, (y + 3.0) * S],
              fill=(252, 246, 232, 255), outline=(12, 14, 18, 220), width=max(1, int(1.0 * S)))
    d.line([(left * S, (top + th + 5) * S), ((left + wd) * S, (top + th + 5) * S)],
           fill=tuple(accent) + (90,), width=max(1, int(0.9 * S)))
    img.alpha_composite(lay)
    info = adaptive_text(img, text, left, top, size, MONT_B, accent, tracking=0.16,
                         stroke=0.9, qc=qc, tag=tag or text, scrim_max=120, scrim_pad=8)
    info["rect"] = (left, top, left + wd, top + th)
    if qc is not None:
        qc[-1] = (info["rect"], tag or text)
    return info


def outline_pill(img: Image.Image, cam: Cam, lon: float, lat: float, text: str,
                 below: bool = False, size: float = 21, dx: float = 0.0,
                 edge=(214, 226, 238), qc=None, tag: str = "") -> dict:
    """modern_geo city banner: outline pill (no dark box), Cinzel, 1 px hairline."""
    x, y = cam.px(lon, lat)
    x, y = x / S + dx, y / S
    wd, th, _ = BE.measure(text, size, CINZEL, 0.14)
    pad_x, pad_y = 13.0, 7.0
    bw, bh = wd + pad_x * 2, th + pad_y * 2
    bx = x - bw / 2
    by = (y + 24) if below else (y - 24 - bh)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(x * S, (y - (6 if below else -6)) * S), (x * S, (by + (0 if below else bh)) * S)],
           fill=tuple(edge) + (120,), width=max(1, int(1.0 * S)))
    d.ellipse([(x - 2.6) * S, (y - 2.6) * S, (x + 2.6) * S, (y + 2.6) * S],
              fill=(248, 244, 232, 255), outline=(10, 14, 20, 220), width=max(1, int(1.0 * S)))
    sh = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(sh).rounded_rectangle([(bx + 1) * S, (by + 3) * S, (bx + bw + 1) * S,
                                          (by + bh + 3) * S], radius=bh * 0.5 * S, fill=120)
    sh = sh.filter(ImageFilter.GaussianBlur(5 * S))
    shadow = Image.new("RGBA", (CW, CH), (4, 6, 10, 0))
    shadow.putalpha(sh)
    img.alpha_composite(shadow)
    lay2 = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(lay2)
    d2.rounded_rectangle([bx * S, by * S, (bx + bw) * S, (by + bh) * S], radius=bh * 0.5 * S,
                         fill=(10, 16, 26, 96), outline=tuple(edge) + (185,),
                         width=max(1, int(1.0 * S)))
    img.alpha_composite(lay2)
    info = adaptive_text(img, text, x, by + pad_y, size, CINZEL, (232, 238, 244), anchor="c",
                         tracking=0.14, stroke=0.6, qc=qc, tag=tag or text, scrim_max=0)
    rect = (bx - 1, by - 1, bx + bw + 1, by + bh + 1)
    if qc is not None:
        qc[-1] = (rect, tag or text)
    info["rect"] = rect
    return info


def region_txt(img: Image.Image, cam: Cam, text: str, lon: float, lat: float, size: float = 40,
               tracking: float = 0.34, alpha: float = 0.52, font=CINZEL, qc=None,
               tag: str = "REGION") -> dict:
    x, y = cam.px(lon, lat)
    return adaptive_text(img, text, x / S, y / S, size, font, CREAM, anchor="c",
                         tracking=tracking, stroke=0.5, alpha=alpha, qc=qc, tag=tag,
                         scrim_max=96, scrim_pad=12)


# ---------------------------------------------------------------- QC helpers

def qc_report(tag: str, qc, paths, extra_paths=()):
    bad = []
    for i in range(len(qc)):
        for j in range(i + 1, len(qc)):
            a, b = qc[i][0], qc[j][0]
            if not (a[2] <= b[0] + 1 or a[0] >= b[2] - 1 or a[3] <= b[1] + 1 or a[1] >= b[3] - 1):
                bad.append([qc[i][1], qc[j][1]])
    off = [t for r, t in qc if r[0] < -1 or r[1] < -1 or r[2] > W + 1 or r[3] > H + 1]
    hits = []
    for r, t in qc:
        if t.startswith(("UNIT", "REGION", "SEA")):
            continue
        for (px, py) in paths:
            x, y = px / S, py / S
            if r[0] - 3 <= x <= r[2] + 3 and r[1] - 2 <= y <= r[3] + 2:
                hits.append([t, round(x, 1), round(y, 1)])
                break
    unit_hits = []
    for r, t in qc:
        if not t.startswith("UNIT"):
            continue
        for (px, py) in extra_paths:
            x, y = px / S, py / S
            if r[0] - 2 <= x <= r[2] + 2 and r[1] - 2 <= y <= r[3] + 2:
                unit_hits.append([t, round(x, 1), round(y, 1)])
                break
    return dict(cut=tag, overlaps=bad, off_frame=off, arrow_text_hits=hits,
                arrow_unit_hits=unit_hits, rects=len(qc))


def _cam_bounds(cam: Cam):
    return (round(cam.lon0 - 0.5, 2), round(cam.lat_bottom() - 0.5, 2),
            round(cam.lon1 + 0.5, 2), round(cam.top_lat + 0.5, 2))


# ---------------------------------------------------------------- CUT A · biblical

def cut_biblical() -> tuple[Image.Image, dict]:
    cam = Cam(32.0, 45.0, 42.0)
    D.CAM = cam
    land, countries = ne_region(_cam_bounds(cam))
    lm = land_mask(cam, land)
    plate = grade_warm(plate_crop(meta("bible_mid_z8"), cam), lm)
    img = plate.copy()
    base_rgb = np.asarray(img.convert("RGB"))
    qc, paths = [], []

    # modern borders 15 % dotted (preset biblical.map_plate.overlays.modern_borders)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _n, g in countries:
        for ring in _rings(cam, g, land):
            if len(ring) < 2:
                continue
            BE._dashed(d, [(p[0] + 1.0 * S, p[1] + 1.0 * S) for p in ring + [ring[0]]],
                       (0, 0, 0, 24), int(2.0 * S), (9 * S, 7 * S))
            BE._dashed(d, ring + [ring[0]], (238, 244, 250, 40), max(1, int(1.3 * S)),
                       (9 * S, 7 * S))
    img.alpha_composite(lay)
    coast_line(img, cam, land, (236, 232, 214, 92), 1.3, 0.5)

    # Assyria 722 BC: warm wash + glowing ribbon; Israel 900 BC outline (what falls)
    assy = geom_bible("assyria_722")
    territory_wash(img, cam, assy, (214, 176, 112), 0.36, base_rgb, land, relief_k=0.20)
    border_glow(img, cam, assy, land, glow=(244, 202, 130), wide=14.0, core_w=2.6)
    israel = geom_bible("israel_900")
    border_lines(img, cam, [israel], land, (255, 240, 205, 190), 1.5, dash=(13, 11))
    D.rivers_docu(img, alpha=88)

    # campaign arrow NINEVEH → SAMARIA (gold, glowing, chevrons)
    arrow_pts = [(43.10, 36.55), (41.90, 36.15), (40.40, 35.60), (38.80, 34.80),
                 (37.40, 33.95), (36.40, 33.30), (35.55, 32.62), (35.22, 32.35)]
    glow_path(img, arrow_pts, cam, (240, 196, 126), width=34, alpha=80)
    _a, paths = D.arrow(img, arrow_pts, color=(240, 194, 120), width=14.0, alpha=242,
                        head_len=3.0, head_hw=2.15, tail=0.62)
    chevrons(img, arrow_pts, cam, (255, 232, 188), width=14.0, at=(0.40, 0.58, 0.76), size=12)

    units = [unit_docu(img, cam, "unit_assyria_docu", 42.85, 35.05, h=160.0, sat=0.74, qc=qc)]
    # city grammar: dark-slate banner (civ), capital star, thin pins
    b1 = CIV.banner(img, cam, 43.15, 36.36, "NINEVEH", (240, 206, 140), capital=True,
                    size=24, qc=qc, tag="BANNER:NINEVEH")
    b2 = CIV.banner(img, cam, 35.19, 32.28, "SAMARIA", (240, 206, 140), size=22, dx=150,
                    qc=qc, tag="BANNER:SAMARIA")
    banners = [dict(text="NINEVEH", rect=[round(v, 1) for v in b1],
                    bg_luma=round(local_luma(base_rgb, b1), 3),
                    cr=contrast_ratio(rel_lum((247, 242, 231)), rel_lum((21, 25, 33)))),
               dict(text="SAMARIA", rect=[round(v, 1) for v in b2],
                    bg_luma=round(local_luma(base_rgb, b2), 3),
                    cr=contrast_ratio(rel_lum((247, 242, 231)), rel_lum((21, 25, 33))))]
    D.pin(img, 35.21, 31.77, "JERUSALEM", size=21, capital=True, anchor="l", dx=12, dy=4,
          qc=qc, tag="CITY:JERUSALEM")
    txt = [region_txt(img, cam, "ASSYRIA", 39.00, 34.40, 36, 0.34, 0.50, qc=qc),
           region_txt(img, cam, "Mare Nostrum", 33.62, 34.02, 22, 0.10, 0.44,
                      font=PLAY_IT, qc=qc, tag="SEA"),
           region_txt(img, cam, "ARABIAN DESERT", 41.30, 28.20, 24, 0.16, 0.40,
                      font=PLAY_IT, qc=qc, tag="SEA")]

    hdr = header(img, "THE NEO-ASSYRIAN EMPIRE", "ASSYRIA", "722 BC", "NORTHERN ISRAEL FALLS",
                 accent=(240, 206, 140), qc=qc)
    rail(img, cam, -1500, 100, -722, "1500 BC", "AD 100", "722 BC", qc=qc)
    scalebar(img, cam, 200.0, qc=qc)
    compass(img, qc=qc)
    credit(img, "BASEMAP NASA Blue Marble (PD) · BORDERS Cliopatria v0.21 (CC BY 4.0) · "
                "COAST/RIVERS Natural Earth 10m (PD) · UNIT assets_docu", qc=qc)

    info = qc_report("A", qc, paths)
    info.update(era="biblical", header=hdr, units=units, texts=txt, banners=banners,
                mean_luma=round(float(np.asarray(img.convert("RGB")).mean() / 255), 3))
    return img.convert("RGB"), info


# ---------------------------------------------------------------- CUT B · historical_war

def cut_historical() -> tuple[Image.Image, dict]:
    cam = Cam(13.0, 29.0, 60.5)
    D.CAM = cam
    land, countries = ne_region(_cam_bounds(cam))
    lm = land_mask(cam, land)
    plate = grade_slate(plate_crop(meta("poland_z8"), cam), lm)
    img = plate.copy()
    base_rgb = np.asarray(img.convert("RGB"))
    qc, paths = [], []

    coast_line(img, cam, land, (198, 212, 220, 84), 1.5, 0.6)

    feats = geom_borders(1939)
    cam_box = cam.box()
    fills = {
        "Nazi Germany": ((58, 58, 60), 0.50),
        "Second Polish Republic": ((190, 60, 68), 0.36),
        "Union of Soviet Socialist Republics": ((96, 34, 34), 0.40),
        "Free City of Danzig": ((240, 196, 120), 0.50),
        "Kingdom of Lithuania": ((70, 86, 66), 0.34),
        "Republic of Latvia": ((70, 80, 96), 0.30),
        "Estonia": ((70, 80, 96), 0.28),
        "Kingdom of Romania": ((86, 74, 60), 0.28),
        "Hungarian Republic": ((88, 70, 56), 0.26),
    }
    for name, g in feats:
        if name in fills:
            col, op = fills[name]
            territory_wash(img, cam, g, col, op, base_rgb, land, relief_k=0.20)

    # Cliopatria 1939 borders (solid national line, under-shadow)
    for name, g in feats:
        if not g.intersects(cam_box):
            continue
        border_lines(img, cam, [g], land, (238, 244, 250, 70), 1.25)
    pol = dict(feats).get("Second Polish Republic")
    if pol is not None:
        border_lines(img, cam, [pol], land, (246, 208, 172, 185), 1.7)

    # two advances: west 1 Sep · east 17 Sep (red = advance, single meaning)
    west = [(13.3, 53.75), (15.0, 53.35), (16.8, 52.95), (18.4, 52.62), (19.75, 52.45)]
    east = [(28.85, 54.35), (27.2, 53.8), (25.8, 53.2), (24.6, 52.6), (23.9, 52.2)]
    both = []
    for pts in (west, east):
        glow_path(img, pts, cam, (226, 74, 60), width=40, alpha=86)
        _a, pl = D.arrow(img, pts, color=(226, 74, 60), width=21.0, alpha=232,
                         head_len=2.8, head_hw=2.15, tail=0.55)
        chevrons(img, pts, cam, (255, 226, 210), width=21.0, at=(0.35, 0.58, 0.80), size=15)
        both += pl
    paths = both

    units = [unit_docu(img, cam, "unit_ww2_tank_docu", 22.20, 49.60, h=165.0, sat=0.66, qc=qc),
             unit_docu(img, cam, "unit_musketeer_line_docu", 16.70, 50.40, h=165.0, sat=0.66, qc=qc)]
    # unit-tone probes: two eras on one slate plate, each labelled so neither reads as 1939
    adaptive_text(img, "1939 · ARMOR", 620, 1302, 12.5, MONT_B, (238, 232, 220), anchor="c",
                  tracking=0.14, stroke=0.5, qc=qc, tag="UNIT-TAG:ARMOR", scrim_max=110,
                  scrim_pad=6)
    adaptive_text(img, "1795 · MUSKET LINE", 249, 1218, 12.5, MONT_B, (238, 232, 220),
                  anchor="c", tracking=0.14, stroke=0.5, qc=qc, tag="UNIT-TAG:MUSKET",
                  scrim_max=110, scrim_pad=6)

    tags = [tactical_tag(img, cam, 21.00, 52.23, "WARSAW", below=True, size=21, qc=qc, tag="CITY:WARSAW"),
            tactical_tag(img, cam, 18.65, 54.35, "DANZIG", below=False, size=18, dx=-40, qc=qc),
            tactical_tag(img, cam, 24.00, 49.84, "LWÓW", below=True, size=18, qc=qc),
            tactical_tag(img, cam, 25.28, 54.69, "WILNO", below=True, size=18, qc=qc)]
    txt = [region_txt(img, cam, "POLAND", 19.60, 51.00, 34, 0.40, 0.62, font=MONT_BLACK,
                      qc=qc, tag="REGION"),
           region_txt(img, cam, "GERMANY", 14.75, 51.95, 17, 0.26, 0.60, font=MONT_B,
                      qc=qc, tag="REGION"),
           region_txt(img, cam, "USSR", 27.15, 53.10, 17, 0.26, 0.60, font=MONT_B,
                      qc=qc, tag="REGION"),
           region_txt(img, cam, "Baltic Sea", 19.20, 55.40, 20, 0.12, 0.46, font=PLAY_IT,
                      qc=qc, tag="SEA")]

    hdr = header(img, "SEPTEMBER CAMPAIGN · TWO FRONTS", "POLAND", "1939",
                 "TWO ARMIES CLOSE IN", accent=(242, 214, 190), qc=qc)
    rail(img, cam, 1795, 2019, 1939, "1795", "2019", "1939", accent=(226, 120, 104), qc=qc)
    scalebar(img, cam, 200.0, qc=qc)
    compass(img, qc=qc)
    credit(img, "BORDERS Cliopatria v0.21 (CC BY 4.0) · BASEMAP NASA Blue Marble (PD) · "
                "COAST Natural Earth 10m (PD) · UNITS assets_docu", qc=qc)

    info = qc_report("B", qc, paths, extra_paths=both)
    info.update(era="historical_war", header=hdr, units=units, texts=txt,
                mean_luma=round(float(np.asarray(img.convert("RGB")).mean() / 255), 3))
    return img.convert("RGB"), info


# ---------------------------------------------------------------- CUT C · modern_geo

def cut_modern() -> tuple[Image.Image, dict]:
    cam = Cam(27.5, 40.5, 36.8)
    D.CAM = cam
    land, countries = ne_region(_cam_bounds(cam))
    lm = land_mask(cam, land)
    plate = grade_navy(plate_crop(meta("bible_s2_z7"), cam), lm)
    img = plate.copy()
    base_rgb = np.asarray(img.convert("RGB"))
    qc, paths = [], []

    # Natural Earth 10m admin-0 hairline (solid, no dash — preset modern_borders)
    keep = {"Egypt", "Israel", "Jordan", "Saudi Arabia", "Sudan", "Eritrea", "Yemen",
            "Ethiopia", "Cyprus", "Turkey", "Greece", "Libya", "Syria", "Lebanon",
            "Iraq", "Palestine", "Djibouti", "Somalia", "South Sudan"}
    for name, g in countries:
        if name in keep:
            border_lines(img, cam, [g], land, (214, 226, 238, 88), 1.15)
    coast_line(img, cam, land, (240, 247, 243, 118), 1.7, 0.5)

    route = GB.shipping_route("gulf_to_suez")
    chk = {c["id"]: c for c in GB.chokepoints()}
    suez = chk["suez_canal"]["coords"]
    # Suez canal itself: Port Said → Ismailia → Suez
    canal = [(32.29, 31.26), (32.27, 30.60), (32.55, 30.02)]
    glow_path(img, canal, cam, (86, 196, 214), width=16, alpha=70)
    D.arrow(img, canal, color=(120, 214, 228), width=4.2, alpha=235, head_len=2.2,
            head_hw=1.6, tail=0.8)

    # Red Sea lane: port/chokepoint order from the bank, interpolated along the sea
    lane = [(39.80, 18.60), (39.00, 19.80), (37.90, 21.40), (36.70, 23.20),
            (35.50, 25.00), (34.30, 26.90), (33.30, 28.60), (32.62, 29.95)]
    glow_path(img, lane, cam, (86, 196, 214), width=18, alpha=76)
    _a, paths = D.arrow(img, lane, color=(96, 202, 220), width=5.4, alpha=238,
                        head_len=2.4, head_hw=1.7, tail=0.62)

    # 250 / 500 km range rings at the canal
    r250 = ring_km(img, cam, suez[0], suez[1], 250, (240, 191, 100), width=1.35, alpha=170)
    r500 = ring_km(img, cam, suez[0], suez[1], 500, (240, 191, 100), width=1.35, alpha=132)

    units = [unit_docu(img, cam, "unit_carrier_docu", 36.55, 25.10, h=120.0, sat=0.70, qc=qc),
             unit_docu(img, cam, "unit_fpv_drone_docu", 33.35, 26.60, h=140.0, sat=0.72, qc=qc)]

    sx, sy = cam.px(*suez)
    D.pin(img, suez[0], suez[1], "SUEZ", size=20, dx=26, dy=-8, qc=qc, tag="CITY:SUEZ")
    pill = outline_pill(img, cam, 32.42, 30.55, "SUEZ CANAL", below=False, size=20, dx=-118,
                        qc=qc)
    tags = [pill]
    banners = [dict(text="SUEZ CANAL", rect=[round(v, 1) for v in pill["rect"]],
                    bg_luma=round(local_luma(base_rgb, pill["rect"]), 3),
                    cr=contrast_ratio(rel_lum((232, 238, 244)), rel_lum((10, 16, 26))))]
    txt = [region_txt(img, cam, "RED SEA", 36.60, 22.90, 30, 0.18, 0.46, font=PLAY_IT,
                      qc=qc, tag="SEA"),
           region_txt(img, cam, "SINAI", 33.10, 28.55, 16, 0.28, 0.58, font=MONT_B,
                      qc=qc, tag="REGION"),
           region_txt(img, cam, "EGYPT", 30.10, 26.60, 19, 0.30, 0.55, font=MONT_B,
                      qc=qc, tag="REGION"),
           region_txt(img, cam, "SAUDI ARABIA", 37.70, 29.80, 19, 0.30, 0.55, font=MONT_B,
                      qc=qc, tag="REGION")]
    # ring labels sit on the ring, 315° and 225°
    for km, r, ang in ((250, r250, 135), (500, r500, 100)):
        lx = sx / S + (r - 16) * math.cos(math.radians(ang))
        ly = sy / S + (r - 16) * math.sin(math.radians(ang))
        txt.append(adaptive_text(img, f"{km} km", lx, ly, 14, CINZEL, (240, 206, 140),
                                 anchor="c", tracking=0.16, stroke=0.5, alpha=0.95,
                                 qc=qc, tag="RING"))

    hdr = header(img, "CHOKEPOINT BRIEFING · NOV 2026", "SUEZ CANAL", "2026",
                 "THE RED SEA CORRIDOR", accent=(150, 206, 220), qc=qc)
    rail(img, cam, 2000, 2026, 2026, "2000", "NOV 2026", None, accent=(150, 206, 220), qc=qc)
    scalebar(img, cam, 200.0, qc=qc)
    compass(img, qc=qc)
    credit(img, "BORDERS Natural Earth 10m (PD) · ROUTES geo_bank/modern_geo (NE/EIA, PD) · "
                "BASEMAP NASA Blue Marble (PD) · UNITS assets_docu", qc=qc)

    info = qc_report("C", qc, paths)
    info.update(era="modern_geo", header=hdr, units=units, texts=txt, banners=banners,
                ring250_px=round(r250, 1), ring500_px=round(r500, 1),
                mean_luma=round(float(np.asarray(img.convert("RGB")).mean() / 255), 3))
    return img.convert("RGB"), info


CUTS = {"A": cut_biblical, "B": cut_historical, "C": cut_modern}


# ---------------------------------------------------------------- detail crops

DETAIL_BOXES = {   # native px, 560 × 560 — no cut letters, unit + banner/border in frame
    "A": (1060, 740, 1620, 1300),    # unit_assyria + NINEVEH banner + camel-train arrow
    "B": (494, 1415, 1054, 1975),    # WARSAW tag + west arrow head + POLAND + tank
    "C": (835, 1567, 1395, 2127),    # carrier + Red Sea lane + coast hairline
}


def detail_box(info: dict, tag: str, size_native: int = 560) -> tuple:
    return DETAIL_BOXES[tag]


# ---------------------------------------------------------------- sheet

def build_sheet() -> Path:
    from PIL import ImageFont

    MW, MH = 1920, 2140
    MARGIN, GAP = 80, 40
    COLW, CUTH = 560, 996
    DET = 560

    PAPER = (231, 226, 217)
    INK = (26, 28, 32)
    MUTED_C = (104, 102, 96)
    RULE = (203, 197, 186)
    ACCENT = (150, 110, 60)
    PANEL = (232, 227, 218)

    _fc: dict = {}

    def font(path, size):
        k = (path, int(size))
        if k not in _fc:
            _fc[k] = ImageFont.truetype(path, int(size))
        return _fc[k]

    sheet = Image.new("RGB", (MW, MH), PAPER)
    d = ImageDraw.Draw(sheet)
    reg: list = []

    def T(xy, s, f, fill, anchor="la", tracking=0.0):
        x, y = xy
        widths = [d.textlength(c, font=f) for c in s]
        w = sum(widths) + tracking * f.size * max(0, len(s) - 1)
        if anchor[0] == "m":
            x -= w / 2
        elif anchor[0] == "r":
            x -= w
        bb = f.getbbox(s)
        top = y + bb[1]
        if tracking:
            cx = x
            for c, cw in zip(s, widths):
                d.text((cx, y), c, font=f, fill=fill)
                cx += cw + tracking * f.size
        else:
            d.text((x, y), s, font=f, fill=fill)
        rect = (x, top, x + w, top + (bb[3] - bb[1]))
        reg.append((rect, s[:26]))
        return rect

    def wrap(s, f, maxw):
        out, line = [], ""
        for w in s.split(" "):
            test = (line + " " + w).strip()
            if d.textlength(test, font=f) > maxw and line:
                out.append(line)
                line = w
            else:
                line = test
        if line:
            out.append(line)
        return out

    infos = {t: json.loads((OUTS / f"eras_{t}.json").read_text()) for t in "ABC"}

    # ---- header
    T((MARGIN, 40), "FlipCut · 3시대 지도 톤 비교 시트", font(KR, 46), INK)
    T((MARGIN, 108),
      "재생목록 3종의 시대별 베이스플레이트 그레이딩 + assets_docu 유닛의 luma 기반 자동 가독성 분리"
      " — 밝은 지형엔 국소 소프트 스크림, 어두운 지형엔 림 대비", font(KR, 20), MUTED_C)
    T((MARGIN, 140),
      "1620×2880 원본 3컷 · 하단 1:1 원본 픽셀 3크롭 · 정지 시트 — MP4 · TTS · 오디오 · GitHub 푸시 없음",
      font(KR, 18), MUTED_C)
    T((MW - MARGIN, 44), "3-ERA MAP TONE", font(CINZEL, 18), ACCENT, anchor="ra", tracking=0.18)
    T((MW - MARGIN, 76), "3 CUTS · 3 CROPS", font(KR, 16), MUTED_C, anchor="ra")
    T((MW - MARGIN, 100), "biblical / historical_war / modern_geo", font(KR, 15), MUTED_C,
      anchor="ra")
    d.line([(MARGIN, 176), (MW - MARGIN, 176)], fill=INK, width=2)

    d.rounded_rectangle([MARGIN, 190, MW - MARGIN, 230], radius=4, fill=PANEL)
    T((MARGIN + 16, 198),
      "판 그레이딩   warm_sand_teal_satellite  ·  cold_slate_tactical  ·  dark_navy_briefing"
      "        공통 QC   텍스트·배너·유닛 교차 0  ·  프레임 이탈 0  ·  화살표-라벨 접촉 0",
      font(KR, 14.5), (120, 104, 78))

    # ---- 3 cuts
    LABELS = [("①", "biblical · 성경", "WARM SAND / TEAL"),
              ("②", "historical_war · 과거 전쟁", "COLD SLATE / TACTICAL"),
              ("③", "modern_geo · 현재 지정학", "DARK NAVY / BRIEFING")]
    for i, tag in enumerate("ABC"):
        x = MARGIN + i * (COLW + GAP)
        num, ko, en = LABELS[i]
        T((x, 246), f"{num} {ko}", font(KR, 20), INK)
        T((x + COLW, 249), en, font(CINZEL, 13.5), ACCENT, anchor="ra", tracking=0.16)
        im = Image.open(OUTS / f"eras_{tag}.png").convert("RGB").resize((COLW, CUTH), Image.LANCZOS)
        sh = Image.new("RGBA", (COLW + 36, CUTH + 36), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rectangle([16, 16, 16 + COLW, 16 + CUTH], fill=(58, 50, 40, 255))
        sh = sh.filter(ImageFilter.GaussianBlur(9))
        sh.putalpha(sh.split()[3].point(lambda v: int(v * 0.30)))
        sheet.paste(Image.new("RGB", sh.size, PAPER), (x - 16, 276 - 10), sh)
        sheet.paste(im, (x, 276))
        d.rectangle([x - 1, 275, x + COLW, 276 + CUTH], outline=RULE, width=1)
        reg.append(((x, 276, x + COLW, 276 + CUTH), f"CUT{tag}"))

    # ---- captions with measured numbers (4 fixed rows per column)
    def uvals(tag, idx=0):
        return infos[tag]["units"][idx]

    a0, b0, b1 = uvals("A"), uvals("B"), uvals("B", 1)
    c0, c1 = uvals("C"), uvals("C", 1)
    caps = [
        ["따뜻한 사막/양피지 톤 · 다크 슬레이트 시티 배너 · 발광 경계",
         f"assyria_docu · 배경 L {a0['bg_luma']:.2f} → 스크림 α {a0['scrim_alpha']:.0f} · 인접 L {a0['edge_luma']:.2f}",
         f"배너 배경 L {infos['A']['banners'][1]['bg_luma']:.2f} · 텍스트 대비 {infos['A']['banners'][1]['cr']:.1f}:1 · 헤더 스크림 {infos['A']['header']['scrim_strength']:.0f}",
         f"판 평균 L {infos['A']['mean_luma']:.2f} · 아시리아 워시 + 이스라엘 점선"],
        ["차가운 슬레이트 전술 톤 · Cliopatria 1939 국경 · 진군 화살표",
         f"ww2_tank · 배경 L {b0['bg_luma']:.2f} → 림 α {b0['rim_alpha']:.0f} · 인접 L {b0['edge_luma']:.2f}",
         f"musketeer_line · 배경 L {b1['bg_luma']:.2f} → 림 α {b1['rim_alpha']:.0f} · 인접 L {b1['edge_luma']:.2f}",
         f"판 평균 L {infos['B']['mean_luma']:.2f} · 헤더 스크림 {infos['B']['header']['scrim_strength']:.0f}"],
        ["다크 네이비 위성 브리핑 톤 · Natural Earth 헤어라인 · 수에즈/홍해 항로",
         f"carrier · 배경 L {c0['bg_luma']:.2f} → 림 α {c0['rim_alpha']:.0f} · 인접 L {c0['edge_luma']:.2f}",
         f"fpv_drone · 배경 L {c1['bg_luma']:.2f} → 림 α {c1['rim_alpha']:.0f} · 인접 L {c1['edge_luma']:.2f}",
         f"250/500 km 링 {infos['C']['ring250_px']:.0f}/{infos['C']['ring500_px']:.0f}px · 판 평균 L {infos['C']['mean_luma']:.2f}"],
    ]
    ycap = 276 + CUTH + 16
    fcap = font(KR, 15)
    for i, lines in enumerate(caps):
        x = MARGIN + i * (COLW + GAP)
        for j, ln in enumerate(lines):
            fill = MUTED_C if j else (66, 62, 56)
            T((x, ycap + j * 24), ln, fcap, fill)

    # ---- 1:1 details
    d.line([(MARGIN, 1398), (MW - MARGIN, 1398)], fill=RULE, width=1)
    T((MARGIN, 1406), "1:1 DETAIL — 원본 픽셀 그대로", font(KR, 20), INK)
    T((MW - MARGIN, 1409), "유닛 밀착감 · 배너 가독성 · 국경선 톤을 확대·축소 없이 비교",
      font(KR, 16), MUTED_C, anchor="ra")
    det_caps = [
        "unit_assyria_docu 접지 그림자 + 자동 소프트 스크림 / NINEVEH 다크 슬레이트 배너 / 발광 경계",
        "unit_ww2_tank_docu + 진군 화살표 / Cliopatria 1939 국경 / 슬레이트 판 위 명도 분리",
        "unit_carrier_docu 크림 림 + 홍해 항로 / 해안 헤어라인 / RED SEA 라벨",
    ]
    for i, tag in enumerate("ABC"):
        x = MARGIN + i * (COLW + GAP)
        im = Image.open(OUTS / f"eras_{tag}.png").convert("RGB")
        bx = detail_box(infos[tag], tag, DET)
        sheet.paste(im.crop(bx), (x, 1444))
        d.rectangle([x - 1, 1443, x + DET, 1444 + DET], outline=RULE, width=1)
        reg.append(((x, 1444, x + DET, 1444 + DET), f"DETAIL{tag}"))
        T((x, 2018), f"1:1 · px {bx[0]},{bx[1]}–{bx[2]},{bx[3]}", font(KR, 13.5), ACCENT)
        for k, wl in enumerate(wrap(det_caps[i], font(KR, 14.5), DET)):
            T((x, 2038 + k * 20), wl, font(KR, 14.5), MUTED_C)

    # ---- footer
    d.line([(MARGIN, 2098), (MW - MARGIN, 2098)], fill=RULE, width=1)
    T((MARGIN, 2108),
      "BASEMAP NASA Blue Marble Shaded Relief (PD) · BORDERS Cliopatria v0.21 (CC BY 4.0) / "
      "Natural Earth 10m (PD) · ROUTES geo_bank modern_geo (NE/EIA, PD) · UNITS assets_docu (자체 생성)",
      font(KR, 12.5), MUTED_C)
    T((MW - MARGIN, 2108), "FLIPCUT · 3-ERA MAP TONE · 2026-11-23", font(CINZEL, 12.5),
      ACCENT, anchor="ra", tracking=0.14)

    # ---- sheet QC
    bad = []
    for i in range(len(reg)):
        for j in range(i + 1, len(reg)):
            a, b = reg[i][0], reg[j][0]
            if not (a[2] <= b[0] + 0.5 or a[0] >= b[2] - 0.5 or
                    a[3] <= b[1] + 0.5 or a[1] >= b[3] - 0.5):
                bad.append((reg[i][1], reg[j][1]))
    off = [t for r, t in reg if r[0] < 0 or r[1] < 0 or r[2] > MW or r[3] > MH]
    out = DOWNLOADS / "flipcut_3eras_map_tone_sheet.png"
    sheet.save(out)
    qc = dict(sheet=str(out), size=list(sheet.size), text_overlaps=bad, off_frame=off,
              rects=len(reg))
    (OUTS / "sheet_qc.json").write_text(json.dumps(qc, indent=1, ensure_ascii=False))
    print(json.dumps({k: v for k, v in qc.items() if k != "rects"}, ensure_ascii=False))
    return out


# ---------------------------------------------------------------- main

def render(tags: str) -> None:
    OUTS.mkdir(parents=True, exist_ok=True)
    todo = list("ABC") if tags == "all" else [tags]
    for t in todo:
        img, info = CUTS[t]()
        p = OUTS / f"eras_{t}.png"
        img.save(p)
        (OUTS / f"eras_{t}.json").write_text(json.dumps(info, indent=1, ensure_ascii=False))
        print(f"{p.name} {img.size} overlaps={info['overlaps']} off={info['off_frame']} "
              f"arrow_text={info['arrow_text_hits']} arrow_unit={info['arrow_unit_hits']}")
        for u in info["units"]:
            print("   ", u["asset"], "bg", u["bg_luma"], "dl", u["delta_l"],
                  "scrim", u["scrim_alpha"], "rim", u["rim_alpha"], "cr", u["cr"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="sheet", choices=["cut", "sheet", "all"])
    ap.add_argument("tag", nargs="?", default="A", choices=["A", "B", "C", "all"])
    a = ap.parse_args()
    if a.what == "cut":
        render(a.tag)
    elif a.what == "all":
        render("all")
        build_sheet()
    else:
        if not all((OUTS / f"eras_{t}.json").exists() for t in "ABC"):
            render("all")
        build_sheet()


if __name__ == "__main__":
    main()
