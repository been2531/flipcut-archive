#!/usr/bin/env python3
"""FlipCut · Civ style SCOPE study — how far to carry the Civilization language.

Three scopes on the same two Bible plates (722 BC Assyria, 586 BC Babylon):

  o1  hybrid      satellite plate + mini pieces + city banners + glowing borders
  o2  minimal     satellite plate + mini pieces only (plain fill, plain serif labels)
  o3  full board  o1 + hex grid + HP bars + turn HUD (top resources / bottom unit bar)

Static sheet only — no MP4, no TTS, no audio, no strip.

  python3 civ_scope3.py cut 1 A     # out_bible/scope/o1_A.png (1620x2880)
  python3 civ_scope3.py sheet       # downloads/flipcut_civ_scope_3way_sheet.png
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
for p in (str(HERE), str(HERE / "assets_civ")):
    if p not in sys.path:
        sys.path.insert(0, p)

import bible_data as BD          # noqa: E402
import bible_empires as BE       # noqa: E402
import civ_sheet as C            # noqa: E402
import unit_styles as ST         # noqa: E402

S = C.S
W, H = C.W, C.H
CW, CH = C.CW, C.CH
DOWNLOADS = C.DOWNLOADS
OUTS = HERE / "out_bible" / "scope"

CINZEL = C.CINZEL
KR = C.KR


# ------------------------------------------------------------------ scenes
SCENES = [
    dict(tag="A", year="722 BC", year_num=-722, key="assyria", name="ASSYRIA",
         hook="NORTHERN ISRAEL FALLS", overline="THE NEO-ASSYRIAN EMPIRE",
         ko="722 BC · 아시리아 침공", terr="assyria_722",
         camp=[(43.15, 36.36), (41.6, 35.7), (39.4, 34.9), (37.3, 33.9),
               (36.2, 33.2), (35.35, 32.42)],
         units=[dict(kind="army", lon=39.55, lat=34.86, scale=0.86, phase=0.20,
                     pennant=True, tag="ARMY-A")],
         cities=[(35.19, 32.28, "SAMARIA", dict(size=24, dx=150, pl_dx=-60, pl_dy=-24), 46),
                 (35.2137, 31.7683, "JERUSALEM", dict(capital=True, below=True, dx=-56), 100),
                 (43.15, 36.36, "NINEVEH", dict(size=22, below=True, dx=34), 100)],
         clash=None,
         region=("ASSYRIA", 41.35, 32.15, 44),
         sea=("Arabian Desert", 40.6, 27.4, 26, 0.36, "ARABIA"),
         army_panel=("ARMY · ASSYRIA", 92, 45)),
    dict(tag="B", year="586 BC", year_num=-586, key="babylon", name="BABYLON",
         hook="JERUSALEM DESTROYED", overline="THE NEO-BABYLONIAN EMPIRE",
         ko="586 BC · 바빌론 포위", terr="babylon_586",
         camp=[(44.42, 32.54), (42.2, 32.9), (39.6, 32.6), (37.2, 32.0),
               (35.9, 31.75), (35.34, 31.79)],
         units=[dict(kind="army", lon=42.60, lat=32.75, scale=0.86, phase=0.15,
                     pennant=True, tag="ARMY-B")],
         cities=[(44.42, 32.54, "BABYLON", dict(size=23, dx=104), 100),
                 (35.2137, 31.7683, "JERUSALEM", dict(capital=True, below=True), 41)],
         clash=(35.40, 32.50, 0.26),
         region=("BABYLONIA", 41.5, 36.0, 46),
         sea=("Arabian Desert", 40.6, 27.4, 26, 0.36, "ARABIA"),
         army_panel=("ARMY · BABYLON", 88, 52)),
]

SCOPE = {
    1: dict(ko="안 1", name="하이브리드", en="OPTION 1 · HYBRID", rec=True,
            line="피스 + 시티 배너 + 발광 국경 — Civ 문법의 핵심 3종만",
            layers=[("발광 국경", 1), ("시티 배너", 1), ("피스", 1),
                    ("육각·HP", 0), ("턴 HUD", 0)],
            cap=("발광 국경·시티 배너·피스 3종만으로 '전략 게임' 인상이 완성된다. "
                 "위성 지형이 그대로 살아 있고, 편당 제작 부담도 낮다."),
            verdict="추천 · 균형점"),
    2: dict(ko="안 2", name="최소 적용", en="OPTION 2 · MINIMAL", rec=False,
            line="피스만 — 국경은 일반 채움, 지명은 일반 세리프",
            layers=[("발광 국경", 0), ("시티 배너", 0), ("피스", 1),
                    ("육각·HP", 0), ("턴 HUD", 0)],
            cap=("피스만 얹은 최소 침습. 지도 읽기는 가장 깔끔하고 제작 부담이 최저지만, "
                 "지명이 일반 라벨이라 '문명' 인상은 약하다."),
            verdict="부담 최저 · 인상 약함"),
    3: dict(ko="안 3", name="풀 보드게임", en="OPTION 3 · FULL BOARD", rec=False,
            line="육각 타일 + HP 바 + 턴 HUD까지 전면 적용",
            layers=[("발광 국경", 1), ("시티 배너", 1), ("피스", 1),
                    ("육각·HP", 1), ("턴 HUD", 1)],
            cap=("육각 타일·HP 바·턴 HUD까지 얹어 게임 체감은 최대. 다만 9:16 세로에서 "
                 "HUD가 지도를 잠식하고, 편당 제작·검수 요소가 3배로 늘어난다."),
            verdict="체감 최대 · 부담 최대"),
}


# ------------------------------------------------------------------ primitives
def hex_grid(img, r=64.0, cream=(250, 246, 232), alpha=54):
    """Translucent pointy-top Civ hex overlay: dark under-line + cream hairline."""
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    R = r * S
    hstep = math.sqrt(3.0) * R
    vstep = 1.5 * R
    rows = int(CH / vstep) + 3
    ang = [math.radians(90 + 60 * k) for k in range(6)]
    for j in range(-1, rows):
        cy = j * vstep
        xoff = (hstep / 2.0) if (j % 2) else 0.0
        for i in range(-1, int(CW / hstep) + 2):
            cx = i * hstep + xoff
            pts = [(cx + R * math.cos(a), cy + R * math.sin(a)) for a in ang]
            d.polygon([(x + 1.2 * S, y + 1.8 * S) for x, y in pts],
                      outline=(8, 10, 14, 62), width=max(1, int(1.7 * S)))
            d.polygon(pts, outline=cream + (alpha,), width=max(1, int(1.5 * S)))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.35 * S)))


def plain_territory(img, base, cam, geom, key, alpha=96):
    """Minimal scope: subdued translucent fill + thin neutral outline, no glow."""
    c = C.COL[key]
    mask = BE._raster(cam, geom, BE.land())
    if not mask.getbbox():
        return None
    x0, y0, x1, y1 = mask.getbbox()
    shade = BE.relief_of(base["rgb"], y0, y1, x0, x1,
                         mask.crop((x0, y0, x1, y1)))[..., None]
    col = np.array(c["wa"], np.float32)[None, None, :]
    out = col * (0.98 + 0.12 * shade)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    lay.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))
    lay.putalpha(mask.point(lambda v: int(v * alpha / 255)))
    img.alpha_composite(lay)

    clip = geom.intersection(BE.land())
    rings = []
    for g in getattr(clip, "geoms", [clip]):
        if g.geom_type != "Polygon":
            continue
        rings.append(cam.ring(g.exterior.coords))
        for r in g.interiors:
            rings.append(cam.ring(r.coords))
    if not rings:
        return mask
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line(ring + [ring[0]], fill=(8, 10, 14, 96), width=int(3.4 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.9 * S)))
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line(ring + [ring[0]], fill=(242, 238, 228, 170),
               width=max(1, int(1.5 * S)), joint="curve")
    img.alpha_composite(lay)
    return mask


def plain_label(img, cam, lon, lat, text, size=26, dx=0.0, dy=0.0, below=False,
                qc=None, tag=""):
    """Minimal scope city name: plain tracked serif caps + a small map dot."""
    x, y = cam.px(lon, lat)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.ellipse([x - 4.4 * S, y - 4.4 * S, x + 4.4 * S, y + 4.4 * S],
              fill=(252, 246, 232, 242), outline=(10, 12, 16, 210),
              width=max(1, int(1.3 * S)))
    img.alpha_composite(lay)
    ty = (y / S + 18.0) if below else (y / S - size * 1.28 + dy)
    r = BE.paste_text(img, text, x / S + dx, ty, size, CINZEL, tracking=0.22,
                      fill=(250, 243, 228), stroke=0.85, shadow=True, alpha=0.96)
    if qc is not None:
        qc.append((r, tag or text))
    return r


def hp_bar(img, rect, frac, qc=None, tag="HP", width=None, h=10.0, above=7.0, top=None):
    """Civ HP bar sitting on top of a banner / unit."""
    x0, y0, x1, y1 = rect
    bw = width if width else min(168.0, (x1 - x0) * 0.66)
    bx = (x0 + x1) / 2 - bw / 2
    by = top if top is not None else (y0 - above - h)
    frac = max(0.0, min(1.0, frac))
    col = (104, 198, 96) if frac > 0.6 else (226, 174, 78) if frac > 0.3 else (212, 84, 72)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([(bx + 1) * S, (by + 2.4) * S, (bx + bw + 1) * S, (by + h + 3.0) * S],
                        radius=(h / 2) * S, fill=(0, 0, 0, 120))
    d.rounded_rectangle([bx * S, by * S, (bx + bw) * S, (by + h) * S],
                        radius=(h / 2) * S, fill=(12, 14, 18, 232),
                        outline=(240, 214, 160, 165), width=max(1, int(1.2 * S)))
    if frac > 0:
        d.rounded_rectangle([(bx + 2) * S, (by + 2) * S, (bx + (bw - 4) * frac) * S,
                             (by + h - 2) * S], radius=((h - 4) / 2) * S, fill=col + (255,))
        d.line([(bx + 5) * S, (by + 2.4) * S, (bx + (bw - 6) * frac) * S, (by + 2.4) * S],
               fill=(255, 255, 255, 70), width=max(1, int(1.0 * S)))
    for k in (1, 2, 3):
        tx = bx + bw * k / 4
        d.line([(tx * S, (by + 1.5) * S), (tx * S, (by + h - 1.5) * S)],
               fill=(8, 10, 14, 130), width=max(1, int(0.9 * S)))
    img.alpha_composite(lay)
    r = (bx, by, bx + bw, by + h)
    if qc is not None:
        qc.append((r, tag))
    return r


def selected_ring(img, cam, lon, lat, accent=(255, 226, 158), scale=1.0):
    """Civ 'selected unit' dashed highlight ring around a piece base."""
    x, y = cam.px(lon, lat)
    rx = 106 * scale * S
    ry = rx * 0.34
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for k in range(16):
        a0 = k * 22.5 + 4.0
        d.arc([x - rx, y - ry, x + rx, y + ry], a0, a0 + 13.0,
              fill=accent + (255,), width=max(3, int(3.4 * S)))
    gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ImageDraw.Draw(gl).ellipse([x - rx, y - ry, x + rx, y + ry],
                               outline=accent + (120,), width=max(2, int(8 * S)))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(4 * S)))
    img.alpha_composite(lay)


# ------------------------------------------------------------------ HUD (scope 3)
def _glass(img, rect, radius=7.0, fill=(16, 19, 26, 216), edge=(214, 178, 116, 145)):
    x0, y0, x1, y1 = rect
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([x0 * S, (y0 + 5) * S, x1 * S, (y1 + 6) * S],
                        radius=radius * S, fill=(0, 0, 0, 130))
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=radius * S,
                        fill=fill, outline=edge, width=max(1, int(1.3 * S)))
    img.alpha_composite(lay)


def hud_top(img, qc, accent, turn=42, era="CLASSICAL", gold=320, faith=180):
    """Slim Civ resource bar: TURN · ERA · GOLD · FAITH."""
    x0, x1, y0, y1 = 30.0, W - 30.0, 26.0, 96.0
    _glass(img, (x0, y0, x1, y1), radius=8.0)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([(x0 + 1) * S, (y0 + 1) * S, (x0 + 6) * S, (y1 - 1) * S],
                        radius=2 * S, fill=accent + (255,))
    img.alpha_composite(lay)

    x = x0 + 20
    rects = []
    r = BE.paste_text_left(img, "TURN", x, y0 + 10, 13, CINZEL, tracking=0.34,
                           fill=(196, 186, 168), stroke=0.5, alpha=0.95)
    x += (r[2] - r[0]) + 10
    r = BE.paste_text_left(img, str(turn), x, y0 + 24, 30, CINZEL, tracking=0.06,
                           fill=(250, 242, 226), stroke=1.0)
    x += (r[2] - r[0]) + 26
    d.line([(x * S, (y0 + 13) * S), (x * S, (y1 - 13) * S)],
           fill=(206, 172, 116, 120), width=max(1, int(1.2 * S)))
    x += 26
    r = BE.paste_text_left(img, "ERA", x, y0 + 10, 13, CINZEL, tracking=0.34,
                           fill=(196, 186, 168), stroke=0.5, alpha=0.95)
    x += (r[2] - r[0]) + 10
    r = BE.paste_text_left(img, era, x, y0 + 24, 24, CINZEL, tracking=0.18,
                           fill=(244, 214, 158), stroke=0.8)
    # right resources
    rx = x1 - 18
    for label, val, icon in (("FAITH", faith, "star"), ("GOLD", gold, "coin")):
        tw, th, _ = BE.measure(str(val), 26, CINZEL, 0.06)
        lw, lh, _ = BE.measure(label, 12, CINZEL, 0.30)
        rx -= tw
        BE.paste_text_left(img, str(val), rx, y0 + 27, 26, CINZEL, tracking=0.06,
                           fill=(250, 242, 226), stroke=0.9)
        rx -= 30
        if icon == "coin":
            lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            cy = (y0 + y1) / 2 + 2
            d.ellipse([(rx - 20) * S, (cy - 11) * S, (rx + 0) * S, (cy + 11) * S],
                      fill=(226, 184, 108, 245), outline=(92, 66, 30, 220),
                      width=max(1, int(1.4 * S)))
            d.ellipse([(rx - 16) * S, (cy - 7) * S, (rx - 4) * S, (cy + 5) * S],
                      outline=(255, 244, 214, 120), width=max(1, int(1.2 * S)))
            img.alpha_composite(lay)
        else:
            circ = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            ImageDraw.Draw(circ).polygon(
                [(p[0] * S, p[1] * S) for p in C.star_poly(rx - 10, (y0 + y1) / 2 + 2, 11.5)],
                fill=(232, 214, 150, 240), outline=(88, 72, 36, 220))
            img.alpha_composite(circ)
        rx -= lw + 26
        BE.paste_text_left(img, label, rx, y0 + 14, 12, CINZEL, tracking=0.30,
                           fill=(196, 186, 168), stroke=0.4, alpha=0.9)
        rx -= 30
    rects.append(((x0, y0, x1, y1), "HUD-TOP"))
    if qc is not None:
        qc.extend(rects)
    return rects


def hud_bottom(img, qc, accent, army=("ARMY · ASSYRIA", 92, 45), city=("JERUSALEM", 4)):
    """Bottom game bar: selected unit card (HP + strength) / city pop / END TURN."""
    y0, y1 = 1764.0, 1862.0
    # selected unit card
    x0, x1 = 34.0, 502.0
    _glass(img, (x0, y0, x1, y1), radius=8.0, fill=(18, 21, 28, 224))
    tile, (ax, ay) = ST.render("army", "engraving", 0.42 * S, 0.0, accent)
    fx, fy = (x0 + 40) * S, (y1 - 12) * S
    img.alpha_composite(tile, (int(fx - ax), int(fy - ay)))
    BE.paste_text_left(img, "SELECTED UNIT", x0 + 84, y0 + 10, 12, CINZEL,
                       tracking=0.30, fill=(196, 186, 168), stroke=0.4, alpha=0.92)
    BE.paste_text_left(img, army[0], x0 + 84, y0 + 27, 22, CINZEL, tracking=0.14,
                       fill=(250, 242, 226), stroke=0.9)
    hp_rect = (x0 + 84, y1 - 30, x0 + 250, y1 - 9)
    hp_bar(img, hp_rect, army[1] / 100.0, qc=None, width=166.0, h=11.0, above=0.0)
    BE.paste_text_left(img, f"HP {army[1]}/100", x0 + 258, y1 - 27, 14, CINZEL,
                       tracking=0.10, fill=(232, 226, 210), stroke=0.5, alpha=0.95)
    BE.paste_text_left(img, f"STR {army[2]}", x1 - 74, y1 - 27, 15, CINZEL,
                       tracking=0.12, fill=(244, 208, 150), stroke=0.6, alpha=0.95)

    # city chip
    cx0, cx1 = 520.0, 676.0
    _glass(img, (cx0, y0, cx1, y1), radius=8.0, fill=(18, 21, 28, 224))
    BE.paste_text_left(img, "CITY", cx0 + 14, y0 + 10, 12, CINZEL, tracking=0.30,
                       fill=(196, 186, 168), stroke=0.4, alpha=0.92)
    csz = 20.0
    while csz > 11 and BE.measure(city[0], csz, CINZEL, 0.10)[0] > (cx1 - cx0) - 28:
        csz -= 1
    BE.paste_text_left(img, city[0], cx0 + 14, y0 + 27, csz, CINZEL, tracking=0.10,
                       fill=(250, 242, 226), stroke=0.9)
    BE.paste_text_left(img, f"POP {city[1]}", cx0 + 14, y1 - 30, 14, CINZEL,
                       tracking=0.10, fill=(244, 208, 150), stroke=0.5, alpha=0.95)

    # end turn button
    bx0, bx1 = 700.0, W - 34.0
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([bx0 * S, (y0 + 5) * S, bx1 * S, (y1 + 6) * S],
                        radius=8 * S, fill=(0, 0, 0, 140))
    d.rounded_rectangle([bx0 * S, y0 * S, bx1 * S, y1 * S], radius=8 * S,
                        fill=(46, 38, 24, 240), outline=(238, 196, 126, 230),
                        width=max(1, int(1.8 * S)))
    d.line([(bx0 + 4) * S, (y0 + 4) * S, (bx1 - 4) * S, (y0 + 4) * S],
           fill=(255, 246, 220, 90), width=max(1, int(1.2 * S)))
    tri = [((bx1 - 26) * S, (y0 + 22) * S), ((bx1 - 26) * S, (y1 - 22) * S),
           ((bx1 - 11) * S, (y0 + y1) / 2 * S)]
    d.polygon(tri, fill=(250, 214, 146, 245))
    img.alpha_composite(lay)
    tx, ty, _ = BE.measure("END TURN", 30, CINZEL, 0.16)
    BE.paste_text_left(img, "END TURN", (bx0 + bx1) / 2 - tx / 2 - 8, (y0 + y1) / 2 - 20,
                       30, CINZEL, tracking=0.16, fill=(252, 240, 214), stroke=1.0)
    return [((34.0, y0, W - 34.0, y1), "HUD-BOT")]


# ------------------------------------------------------------------ one cut
def scene(scope: int, sc: dict):
    cam = C.CAMS["W"]
    base = C.base_plate("W")
    img = base["img"].copy()
    qc: list = []
    accent = C.COL[sc["key"]]["br"]
    _, g = BD.load(sc["terr"])

    if scope == 3:
        hex_grid(img)
    if scope == 2:
        plain_territory(img, base, cam, g, sc["key"])
    else:
        C.territory(img, base, cam, g, sc["key"], alpha=104)
    BE.rivers_on_top(img, cam, alpha=150)
    C.route(img, cam, sc["camp"], chevrons=3)

    unit_rects = {}
    for u in sc["units"]:
        r = C.unit(img, cam, u["kind"], u["lon"], u["lat"], accent, u["scale"],
                   u["phase"], pennant=u.get("pennant", False),
                   deep=C.COL[sc["key"]]["dk"], wash=C.COL[sc["key"]]["wa"],
                   tag=u["tag"], qc=qc)
        unit_rects[u["tag"]] = r
        if scope == 3:
            selected_ring(img, cam, u["lon"], u["lat"], scale=u["scale"])
            hpx = r[3] - r[1]
            hp_bar(img, r, 0.92, qc=qc, tag=f"HP-{u['tag']}", h=9.0,
                   top=r[3] - 0.74 * hpx)

    if sc["clash"]:
        C.clash(img, cam, sc["clash"][0], sc["clash"][1], scale=sc["clash"][2], qc=qc)

    for (lon, lat, txt, opt, hp) in sc["cities"]:
        if scope == 2:
            plain_label(img, cam, lon, lat, txt, size=opt.get("size", 24) + 2,
                        dx=opt.get("pl_dx", opt.get("dx", 0.0)),
                        dy=opt.get("pl_dy", 0.0),
                        below=opt.get("below", False), qc=qc, tag=txt)
        else:
            r = C.banner(img, cam, lon, lat, txt, accent, qc=qc,
                         **{k: v for k, v in opt.items() if not k.startswith("pl_")})
            if scope == 3 and hp < 100:
                hp_bar(img, r, hp / 100.0, qc=qc, tag=f"HP-{txt}")

    name, lon, lat, size = sc["region"]
    C.region_label(img, cam, g, name, lon, lat, size=size, tracking=0.34, qc=qc)
    stx, slon, slat, ssz, sal, stag = sc["sea"]
    C.sea_label(img, stx, slon, slat, cam, size=ssz, alpha=sal, tag=stag, qc=qc)

    C.header_fog(img, alpha=150.0, y0=560.0)
    hrects = C.header(img, sc["name"], sc["year"], sc["hook"], accent,
                      overline=sc["overline"], name_max=980.0, scrim=52.0)
    trects = C.timeline(img, sc["year_num"])
    tops = [(r, f"HEADER{i + 1}") for i, r in enumerate(hrects)]
    tops += [(r, f"TIMELINE{i + 1}") for i, r in enumerate(trects)]
    if scope == 3:
        tops += hud_top(img, qc, accent)
        tops += hud_bottom(img, qc, accent, army=sc["army_panel"],
                           city=("JERUSALEM" if sc["tag"] == "B" else "SAMARIA", 4))
    rest = list(qc)

    bad = []
    allowed = []
    for i in range(len(rest)):
        for j in range(i + 1, len(rest)):
            a, b = rest[i][0], rest[j][0]
            if not (a[2] <= b[0] + 2 or a[0] >= b[2] - 2
                    or a[3] <= b[1] + 2 or a[1] >= b[3] - 2):
                ta, tb = rest[i][1], rest[j][1]
                # a unit HP bar is drawn over its own unit tile by design
                if tb == f"HP-{ta}" or ta == f"HP-{tb}":
                    allowed.append((ta, tb))
                else:
                    bad.append((ta, tb))
    for a, ta in rest:
        for b, tb in tops:
            if tb.startswith("HUD-TOP"):
                continue
            if not (a[2] <= b[0] + 2 or a[0] >= b[2] - 2
                    or a[3] <= b[1] + 2 or a[1] >= b[3] - 2):
                bad.append((ta, tb))
    # frame bounds
    out = []
    for r, t in rest + tops:
        if r[0] < -1 or r[1] < -1 or r[2] > W + 1 or r[3] > H + 1:
            out.append(t)
    info = dict(scope=scope, scene=sc["tag"], overlaps=bad, off_frame=out,
                allowed=allowed,
                rects=[(t, [round(v, 1) for v in r]) for r, t in rest + tops])
    return img.convert("RGB"), info


# ------------------------------------------------------------------ sheet
def build_sheet():
    import civ_sheet_build as SB

    MW, MH = 3004, 2400
    MARGIN, COLW, GAP = 56, 940, 36
    CUTW, CUTH, DET = 432, 768, 900

    BG, PANEL, LINE = SB.BG, SB.PANEL, SB.LINE
    CREAM, GOLD, MUTED = SB.CREAM, SB.GOLD, SB.MUTED

    sheet = Image.new("RGB", (MW, MH), BG)
    d = ImageDraw.Draw(sheet)
    reg: list = []          # (rect, tag) every drawn text / frame, for QC

    def T(xy, s, f, fill, anchor="la", tracking=0.0, tag=""):
        SB.text(d, xy, s, f, fill, anchor=anchor, tracking=tracking)
        w, _ = SB.dims(s, f, tracking)
        bb = f.getbbox(s)
        x, y = xy
        if anchor[0] == "m":
            x -= w / 2
        elif anchor[0] == "r":
            x -= w
        top = y + bb[1]
        rect = (x, top, x + w, top + (bb[3] - bb[1]))
        reg.append((rect, tag or s[:20]))
        return rect

    def wrap(s, f, maxw, maxlines=3):
        words, line, lines = s.split(" "), "", []
        for w in words:
            test = (line + " " + w).strip()
            if d.textlength(test, font=f) > maxw and line:
                lines.append(line)
                line = w
            else:
                line = test
        lines.append(line)
        return lines[:maxlines]

    # ---- header band ------------------------------------------------------
    sheet.paste(PANEL, (0, 0, MW, 178))
    d.line([(0, 178), (MW, 178)], fill=LINE, width=2)
    T((MARGIN, 32), "문명(Civ) 스타일 — 적용 범위 3안 비교", SB.font(KR, 46), CREAM)
    T((MARGIN, 100), "같은 씬(722 BC 아시리아 침공 · 586 BC 바빌론 포위)에 Civ 레이어를 어디까지 얹을지",
      SB.font(KR, 24), MUTED)
    T((MW - MARGIN, 36), "FLIPCUT · CIV SCOPE STUDY", SB.font(CINZEL, 20), GOLD,
      anchor="ra", tracking=0.14)
    T((MW - MARGIN, 72), "공통 고정 · 위성 베이스맵 / Cinzel 제목 / 연대 레일",
      SB.font(KR, 19), MUTED, anchor="ra")
    ftag = SB.font(KR, 15)
    tw_tag, _ = SB.dims("1620×2880 원본 · 1:1 크롭", ftag)
    d.rounded_rectangle([MW - MARGIN - tw_tag - 40, 104, MW - MARGIN, 142], radius=5,
                        fill=(52, 42, 24), outline=(238, 196, 126, 210), width=1)
    T((MW - MARGIN - (tw_tag + 40) / 2, 113), "1620×2880 원본 · 1:1 크롭", ftag, GOLD,
      anchor="ma")

    # ---- columns ---------------------------------------------------------
    for i, scope in enumerate((1, 2, 3)):
        o = SCOPE[scope]
        x = MARGIN + i * (COLW + GAP)
        card = (x, 196, x + COLW, MH - 96)
        d.rounded_rectangle(card, radius=12, fill=PANEL,
                            outline=(238, 196, 126, 120) if o["rec"] else LINE,
                            width=3 if o["rec"] else 1)

        # -- title row
        ch = T((x + 24, 208), o["ko"], SB.font(KR, 42), CREAM)
        fch = SB.font(KR, 17)
        badge = "추천" if o["rec"] else o["verdict"]
        bw_, _ = SB.dims(badge, fch)
        bx0 = ch[2] + 14
        d.rounded_rectangle([bx0, 220, bx0 + bw_ + 26, 256], radius=4,
                            fill=(150, 116, 54) if o["rec"] else (44, 52, 64))
        T((bx0 + 13, 226), badge, fch, (255, 246, 226) if o["rec"] else (186, 194, 204))
        T((x + COLW - 24, 216), o["en"], SB.font(CINZEL, 17), MUTED, anchor="ra",
          tracking=0.16)
        T((x + 24, 268), o["name"], SB.font(KR, 30), GOLD if o["rec"] else CREAM)
        T((x + 24, 310), o["line"], SB.font(KR, 22), MUTED)

        # -- layer chips (on / off)
        lx = x + 24
        for nm, on in o["layers"]:
            f = SB.font(KR, 18)
            w, _ = SB.dims(nm, f)
            wd = w + 44
            d.rounded_rectangle([lx, 348, lx + wd, 380], radius=16,
                                fill=(54, 44, 26) if on else (24, 29, 38),
                                outline=(226, 182, 112, 190) if on else (52, 60, 72),
                                width=1)
            d.ellipse([lx + 13, 358, lx + 25, 370],
                      fill=(240, 194, 122) if on else (58, 66, 78))
            T((lx + 33, 354), nm, f, (250, 240, 218) if on else (128, 136, 148))
            lx += wd + 10

        # -- two 9:16 cuts
        for k, sc in enumerate(SCENES):
            cx = x + 20 + k * (CUTW + GAP)
            T((cx, 390), sc["ko"], SB.font(KR, 19), MUTED)
            d.rectangle([cx - 1, 424 - 1, cx + CUTW + 1, 424 + CUTH + 1],
                        outline=LINE, width=1)
            im = Image.open(OUTS / f"o{scope}_{sc['tag']}.png").convert("RGB")
            sheet.paste(im.resize((CUTW, CUTH), Image.LANCZOS), (cx, 424))
            reg.append(((cx, 424, cx + CUTW, 424 + CUTH), f"CUT{scope}{sc['tag']}"))

        # -- 1:1 detail (same window in all three columns, 722 BC scene)
        dy = 1262
        T((x + 24, dy - 34), "1:1 DETAIL — 배너 · 국경 · HP (722 BC)", SB.font(KR, 21), CREAM)
        T((x + COLW - 24, dy - 30), "원본 픽셀 1:1", SB.font(KR, 17), MUTED, anchor="ra")
        dx0 = x + (COLW - DET) // 2
        d.rectangle([dx0 - 1, dy - 1, dx0 + DET + 1, dy + DET + 1], outline=LINE, width=1)
        det = (Image.open(OUTS / f"o{scope}_A.png").convert("RGB")
               .crop((443, 1255, 1343, 2155)))
        sheet.paste(det, (dx0, dy))
        reg.append(((dx0, dy, dx0 + DET, dy + DET), f"DETAIL{scope}"))

        # -- caption
        fcap = SB.font(KR, 21)
        for j, ln in enumerate(wrap(o["cap"], fcap, COLW - 48)):
            T((x + 24, dy + DET + 20 + j * 30), ln, fcap, MUTED)

    # ---- footer ----------------------------------------------------------
    fy = MH - 72
    d.line([(MARGIN, fy), (MW - MARGIN, fy)], fill=LINE, width=2)
    T((MARGIN, fy + 12),
      "BASEMAP NASA Blue Marble Shaded Relief (PD) · BORDERS Cliopatria / Seshat v0.21 (CC BY 4.0) · "
      "COAST/RIVERS Natural Earth 10m (PD) · PIECES assets_civ 60종 · UI civ_sheet territory/banner · TYPE Cinzel + Noto Sans KR",
      SB.font(KR, 16), MUTED)
    T((MW - MARGIN, fy + 12), "FLIPCUT · CIV SCOPE 3-WAY · 2026-11-23", SB.font(CINZEL, 16),
      GOLD, anchor="ra", tracking=0.12)

    # ---- sheet QC: overlaps (0 px tolerance), bounds, column containment --
    bad = []
    for i in range(len(reg)):
        for j in range(i + 1, len(reg)):
            a, b = reg[i][0], reg[j][0]
            if not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3]):
                bad.append((reg[i][1], reg[j][1]))
    off = [t for r, t in reg if r[0] < 0 or r[1] < 0 or r[2] > MW or r[3] > MH]
    cols = []
    for i, scope in enumerate((1, 2, 3)):
        x = MARGIN + i * (COLW + GAP)
        for r, t in reg:
            if t.startswith((f"CUT{scope}", f"DETAIL{scope}")):
                if r[0] < x - 1 or r[2] > x + COLW + 1:
                    cols.append(t)
    # nothing inside a card may be clipped by the card edge
    clipped = []
    card_bot = MH - 96
    for r, t in reg:
        if r[1] <= 178 or r[1] >= card_bot:
            continue                      # header band / footer
        cx = (r[0] + r[2]) / 2
        k = int((cx - MARGIN) // (COLW + GAP))
        if k not in (0, 1, 2):
            continue
        x0 = MARGIN + k * (COLW + GAP)
        if r[0] < x0 + 8 or r[2] > x0 + COLW - 8 or r[3] > card_bot - 8:
            clipped.append(t)

    out = DOWNLOADS / "flipcut_civ_scope_3way_sheet.png"
    sheet.save(out)
    info = dict(sheet=str(out), size=list(sheet.size), text_overlaps=bad,
                off_frame=off, column_overflow=cols, card_clipped=clipped,
                rects=len(reg))
    (HERE / "out_bible" / "civ_scope3_sheet_qc.json").write_text(json.dumps(info, indent=1))
    print(json.dumps({k: v for k, v in info.items() if k != "rects"}, ensure_ascii=False))
    return out, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", nargs="?", default="sheet", choices=["cut", "sheet", "all"])
    ap.add_argument("scope", nargs="?", type=int, default=2)
    ap.add_argument("scene", nargs="?", default="B")
    a = ap.parse_args()
    OUTS.mkdir(parents=True, exist_ok=True)
    if a.what in ("cut", "all"):
        todo = ([(s, sc) for s in (1, 2, 3) for sc in SCENES] if a.what == "all"
                else [(a.scope, next(s for s in SCENES if s["tag"] == a.scene))])
        for scope, sc in todo:
            img, info = scene(scope, sc)
            p = OUTS / f"o{scope}_{sc['tag']}.png"
            img.save(p)
            (OUTS / f"o{scope}_{sc['tag']}.json").write_text(json.dumps(info, indent=1))
            print(p, img.size, "overlaps:", info["overlaps"], "off:", info["off_frame"])
    if a.what in ("sheet", "all"):
        build_sheet()


if __name__ == "__main__":
    main()
