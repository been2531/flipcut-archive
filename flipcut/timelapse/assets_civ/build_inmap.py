#!/usr/bin/env python3
"""FlipCut · Civ asset bank — real in-map test cuts.

Seven 9:16 cuts on the real FlipCut satellite/relief plates, each one proving a
different era of the bank: biblical voyage, siege & exile, Roman east, crusader
Levant, exodus, modern trade and a future network cut.

    python3 build_inmap.py                 # out_civ/cut_*.png (1620×2880)
    python3 build_inmap.py --sheet         # + downloads/flipcut_civ_inmap_contact.png
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import shape

HERE = Path(__file__).resolve().parent
TL = HERE.parent
for p in (str(HERE), str(TL)):
    if p not in sys.path:
        sys.path.insert(0, p)

import bible_empires as BE      # noqa: E402
import civ_assets as CA         # noqa: E402
import ui_kits as UK            # noqa: E402

OUT = HERE / "out_civ"
DOWNLOADS = Path("/workspace/downloads")

S = 1.5
W, H = 1080, 1920
CW, CH = int(W * S), int(H * S)

# plate name → (baked plate, camera)
PLATES = {
    "S1": ("bible_s1_z8", BE.Cam(31.8, 39.3, 36.6, w=CW, h=CH)),
    "S2": ("bible_s2_z7", BE.Cam(25.0, 49.0, 48.0, w=CW, h=CH)),
    "M": ("bible_med_z8", BE.Cam(21.6, 37.4, 42.9, w=CW, h=CH)),
    "LEV": ("bible_s1_z8", BE.Cam(32.4, 36.8, 35.1, w=CW, h=CH)),
    "EGY": ("bible_med_z8", BE.Cam(28.6, 35.8, 33.4, w=CW, h=CH)),
    "LEVW": ("bible_s1_z8", BE.Cam(32.0, 37.2, 34.8, w=CW, h=CH)),
}

# territory palette: wash, luminous border, deep shade
PAL = {
    "egypt": dict(wa=(104, 84, 40), br=(232, 190, 104), dk=(48, 38, 20)),
    "assyria": dict(wa=(86, 104, 124), br=(176, 212, 240), dk=(46, 60, 76)),
    "babylon": dict(wa=(58, 78, 146), br=(132, 176, 250), dk=(30, 42, 88)),
    "persia": dict(wa=(100, 46, 78), br=(172, 92, 138), dk=(54, 24, 44)),
    "rome": dict(wa=(118, 70, 60), br=(212, 138, 112), dk=(64, 34, 28)),
    "israel": dict(wa=(112, 90, 46), br=(244, 210, 130), dk=(52, 40, 18)),
    "church": dict(wa=(100, 84, 54), br=(250, 212, 140), dk=(46, 36, 18)),
    "medieval": dict(wa=(102, 50, 50), br=(216, 122, 112), dk=(48, 22, 22)),
    "modern": dict(wa=(74, 84, 94), br=(182, 200, 212), dk=(34, 40, 48)),
    "future": dict(wa=(46, 86, 94), br=(124, 220, 228), dk=(20, 42, 48)),
    "trade": dict(wa=(104, 78, 36), br=(236, 186, 102), dk=(48, 36, 16)),
}

CITIES = {
    "JERUSALEM": (35.23, 31.78), "SAMARIA": (35.18, 32.28), "NINEVEH": (43.15, 36.36),
    "BABYLON": (44.42, 32.54), "ANTIOCH": (36.16, 36.20), "EPHESUS": (27.34, 37.94),
    "SALAMIS": (33.90, 35.18), "ALEXANDRIA": (29.92, 31.20), "BYZANTIUM": (28.98, 41.01),
    "ATHENS": (23.73, 37.98), "ACRE": (35.07, 32.92), "SUEZ": (32.55, 29.97),
    "PORT SAID": (32.30, 31.26), "TARSUS": (34.90, 36.92), "DAMASCUS": (36.29, 33.51),
    "CAIRO": (31.24, 30.04), "TYRE": (35.20, 33.27), "MEMPHIS": (31.25, 29.85),
    "CORINTH": (22.88, 37.91), "SMYRNA": (27.14, 38.42),
}

_plate: dict = {}


# ------------------------------------------------------------------ plate
def base_plate(key: str):
    if key in _plate:
        return _plate[key]
    meta_name, cam = PLATES[key]
    meta = json.loads((TL / "data" / f"{meta_name}.json").read_text())
    raw = BE.plate_crop(meta, cam)
    lm = BE.land_mask(cam)
    img = BE.grade(raw, lm).convert("RGBA")
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for _nm, g in BE.countries():
        for gg in getattr(g, "geoms", [g]):
            if gg.geom_type != "Polygon":
                continue
            pts = cam.ring(gg.exterior.coords)
            if len(pts) > 2:
                BE._dashed(d, pts, (236, 243, 250, 26), int(1.3 * S), (9, 7))
    img.alpha_composite(lay)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for g in getattr(BE.land(), "geoms", [BE.land()]):
        if g.geom_type != "Polygon":
            continue
        pts = cam.ring(g.exterior.coords)
        if len(pts) > 1:
            d.line(pts, fill=BE.SEA_LINE + (85,), width=int(1.9 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6 * S)))
    # gentle vignette so the frame reads like the films
    yy, xx = np.mgrid[0:cam.h, 0:cam.w].astype(np.float32)
    nx = (xx - cam.w / 2) / (cam.w / 2)
    ny = (yy - cam.h / 2) / (cam.h / 2)
    rr = np.sqrt(nx * nx * 0.72 + ny * ny)
    vig = 1.0 - 0.22 * np.clip(rr - 0.55, 0, 2) ** 1.6
    a = np.asarray(img.convert("RGB")).astype(np.float32) * vig[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    _plate[key] = dict(img=img, rgb=np.asarray(img.convert("RGB")), land=lm, cam=cam)
    return _plate[key]


def geom(key: str):
    d = json.loads((TL / "data" / "bible" / f"{key}.geojson").read_text())
    g = shape(d["features"][0]["geometry"])
    if not g.is_valid:
        g = g.buffer(0)
    return g


# -------------------------------------------------------------- territory
def territory(img, base, cam, g, key, alpha=112, border=True, min_ring=260):
    c = PAL[key]
    mask = BE._raster(cam, g, BE.land())
    if not mask.getbbox():
        return mask
    x0, y0, x1, y1 = mask.getbbox()
    shade = BE.relief_of(base["rgb"], y0, y1, x0, x1,
                         mask.crop((x0, y0, x1, y1)))[..., None]
    yy = np.linspace(0, 1, max(1, y1 - y0))[:, None, None]
    col = np.array(c["wa"], np.float32)[None, None, :]
    plate = col * (1.02 - 0.06 * yy)
    out = plate * (1.0 - 0.30 * (1.0 - shade))
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    lay.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))
    lay.putalpha(mask.point(lambda v: int(v * alpha / 255)))
    img.alpha_composite(lay)

    er = mask.filter(ImageFilter.MinFilter(21))
    band = ImageChops.subtract(mask, er).filter(ImageFilter.GaussianBlur(5 * S))
    glow = Image.new("RGBA", (cam.w, cam.h), c["br"] + (0,))
    glow.putalpha(band.point(lambda v: int(v * 0.26)))
    img.alpha_composite(glow)
    er2 = mask.filter(ImageFilter.MinFilter(9))
    rim = ImageChops.subtract(mask, er2)
    dk = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    dk.paste((4, 6, 10, 255), (0, 0), rim.point(lambda v: int(v * 0.28)))
    img.alpha_composite(dk)

    if not border:
        return mask
    clip = g.intersection(BE.land())
    rings = []
    for gg in getattr(clip, "geoms", [clip]):
        if gg.geom_type != "Polygon":
            continue
        r0 = cam.ring(gg.exterior.coords)
        if len(r0) > 2 and _perim(r0) >= min_ring * S:
            rings.append(r0)
        for r in gg.interiors:
            rr_ = cam.ring(r.coords)
            if len(rr_) > 2 and _perim(rr_) >= min_ring * S:
                rings.append(rr_)
    if not rings:
        return mask
    gl = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(gl)
    for ring in rings:
        d.line(list(ring) + [ring[0]], fill=c["br"] + (140,), width=int(14 * S), joint="curve")
    gl = gl.filter(ImageFilter.GaussianBlur(8 * S))
    gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.50)))
    img.alpha_composite(gl)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line([(p[0], p[1] + 2.0 * S) for p in list(ring) + [ring[0]]],
               fill=c["dk"] + (130,), width=int(10 * S), joint="curve")
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2 * S)))
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line(list(ring) + [ring[0]], fill=c["br"] + (228,), width=int(6.2 * S), joint="curve")
    img.alpha_composite(lay)
    lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for ring in rings:
        d.line(list(ring) + [ring[0]], fill=(255, 249, 233, 215),
               width=max(2, int(1.3 * S)), joint="curve")
    img.alpha_composite(lay)
    return mask


def _perim(pts):
    n = 0.0
    for i in range(len(pts) - 1):
        n += ((pts[i + 1][0] - pts[i][0]) ** 2 + (pts[i + 1][1] - pts[i][1]) ** 2) ** 0.5
    return n


def region_label(img, cam, text, lon, lat, size=48, tracking=0.38,
                 color=(255, 248, 232)):
    x, y = cam.px(lon, lat)
    UK.text_tracked(img, (x, y), text, size * S, tracking=tracking,
                    color=color + (232,), stroke=max(2, int(0.9 * S)),
                    stroke_fill=(12, 12, 14, 150),
                    shadow=((0, 2.5 * S), 5 * S, (0, 0, 0), 175), anchor_y="mid",
                    anchor_x="center")


def sea_label(img, cam, text, lon, lat, size=22, alpha=165, tracking=0.24):
    x, y = cam.px(lon, lat)
    UK.text_tracked(img, (x, y), text, size * S, tracking=tracking,
                    color=(236, 243, 247, alpha), stroke=max(1, int(0.5 * S)),
                    stroke_fill=(6, 14, 22, 110), anchor_y="mid", anchor_x="center")


# ------------------------------------------------------------------ pieces
def fit(aid, frac):
    e = CA.info(aid)
    return frac * CH / max(e["size"])


def place(img, cam, aid, lon, lat, faction, frac=0.062, **kw):
    return CA.compose_unit(img, aid, *cam.px(lon, lat), faction, scale=fit(aid, frac), **kw)


def city(img, cam, name, faction, capital=False, icon=None, below=False,
         size=25, asset=None, frac=0.10, ring_style="pool", dx=0.0):
    x, y = CITIES[name][0], CITIES[name][1]
    px, py = cam.px(x, y)
    if asset:
        CA.compose_unit(img, asset, px, py, faction, scale=fit(asset, frac),
                        ring_style=ring_style)
    return UK.city_banner(img, px, py, name, CA.colour(faction), capital=capital,
                          icon=icon, below=below, size=size * S, offset=dx * S)


def route(img, cam, pts, color=(247, 226, 172), width=6.0, **kw):
    CA.route(img, [cam.px(lon, lat) for lon, lat in pts], color=color,
             width=width * S, **kw)


def title(img, text, sub, color=(238, 196, 126), size=74):
    UK.era_plaque(img, CW / 2, 250, text, sub, color, size=size, tracking=0.10)


def footer(img, text, color=(238, 228, 206)):
    size = 29.0
    f = ImageFont.truetype(UK.MONT_SB, int(size))
    while size > 14 and UK.measure(text, f, 0.30 * size)[0] > CW * 0.86:
        size *= 0.96
        f = ImageFont.truetype(UK.MONT_SB, int(size))
    UK.text_tracked(img, (CW / 2, CH - 220), text, size, font_path=UK.MONT_SB,
                    tracking=0.30, color=color + (215,),
                    shadow=((0, 3), 6, (0, 0, 0), 150), anchor_y="mid", anchor_x="center")


# ------------------------------------------------------------------ cuts
def cut_paul():
    base = base_plate("M")
    cam = base["cam"]
    img = base["img"].copy()
    territory(img, base, cam, geom("rome_100"), "rome", alpha=58, border=False)
    sea_label(img, cam, "MARE  NOSTRUM", 29.2, 34.2, size=22, alpha=140)
    route(img, cam, [(36.16, 36.20), (35.1, 35.6), (33.9, 35.18), (32.4, 35.5),
                     (30.4, 36.3), (28.4, 37.4)], width=6.0)
    place(img, cam, "unit_ship_merchant", 30.8, 36.0, "trade", frac=0.058)
    region_label(img, cam, "EGYPT", 31.5, 27.4, size=34, tracking=0.36, color=(240, 214, 166))
    place(img, cam, "unit_apostle_paul", 35.78, 36.82, "church", frac=0.052)
    city(img, cam, "ANTIOCH", "church", capital=True, icon="cross", size=24, below=True,
         asset="marker_church_beacon", frac=0.054, dx=-0.35)
    city(img, cam, "ALEXANDRIA", "church", size=20, below=True, icon="anchor",
         asset="marker_harbor_port", frac=0.058)
    place(img, cam, "unit_ship_merchant", 29.5, 32.9, "trade", frac=0.040)
    city(img, cam, "SALAMIS", "church", icon="cross", size=20, below=True)
    city(img, cam, "EPHESUS", "church", icon="cross", size=21, below=True,
         asset="marker_church_basilica", frac=0.050)
    place(img, cam, "fx_gold_route_node", 32.9, 35.35, "trade", frac=0.032,
          ring_style="pool", ring_on=False)
    title(img, "THE WORD CROSSES THE SEA", "ACTS 13–15 · 46–57 AD")
    footer(img, "ROME'S ROADS, PAUL'S ROUTE")
    return img


def cut_jerusalem():
    base = base_plate("LEV")
    cam = base["cam"]
    img = base["img"].copy()
    territory(img, base, cam, geom("babylon_586"), "babylon", alpha=22, border=False)
    territory(img, base, cam, geom("judah_900"), "israel", alpha=116)
    region_label(img, cam, "JUDAH", 34.55, 30.55, size=24, tracking=0.34)
    route(img, cam, [(36.55, 33.9), (36.0, 33.1), (35.5, 32.3), (35.3, 31.9)],
          width=5.6, color=(255, 226, 168))
    place(img, cam, "unit_army_assyria_babylon", 36.35, 33.55, "babylon", frac=0.062)
    place(img, cam, "unit_people_exodus", 36.3, 32.45, "israel", frac=0.052,
          ring_on=False)
    city(img, cam, "JERUSALEM", "israel", capital=True, size=25, below=True,
         asset="marker_temple_jerusalem", frac=0.058)
    place(img, cam, "fx_siege_fire_smoke", 34.92, 31.95, "israel", frac=0.042,
          ring_on=False)
    place(img, cam, "marker_fortress_siege", 34.55, 31.45, "israel", frac=0.044,
          ring_style="pool")
    place(img, cam, "marker_clash_battle", 35.75, 31.5, "babylon", frac=0.028,
          ring_on=False)
    title(img, "JERUSALEM FALLS", "586 BC · THE BABYLONIAN EXILE", (210, 154, 112), size=72)
    footer(img, "THE TEMPLE BURNS · THE PEOPLE ARE LED EAST")
    return img


def cut_rome():
    base = base_plate("S2")
    cam = base["cam"]
    img = base["img"].copy()
    territory(img, base, cam, geom("rome_100"), "rome", alpha=86, min_ring=340)
    region_label(img, cam, "IMPERIVM  ROMANVM", 31.9, 40.35, size=32, tracking=0.32)
    route(img, cam, [(28.98, 41.01), (31.6, 39.2), (34.4, 37.4), (36.16, 36.2)],
          width=5.6, dashed=False, chevrons=3)
    route(img, cam, [(36.16, 36.2), (35.9, 33.4), (35.35, 32.1)], width=5.0,
          dashed=False)
    place(img, cam, "unit_army_rome", 33.4, 38.4, "rome", frac=0.058)
    place(img, cam, "unit_caravan_camel", 36.75, 34.6, "trade", frac=0.055)
    place(img, cam, "unit_ship_galley", 30.6, 35.6, "rome", frac=0.050)
    city(img, cam, "BYZANTIUM", "rome", capital=True, size=23,
         asset="city_classical_rome", frac=0.062)
    city(img, cam, "ANTIOCH", "rome", size=21, below=True)
    city(img, cam, "ALEXANDRIA", "rome", size=20, below=True)
    city(img, cam, "JERUSALEM", "rome", size=20, below=True, icon="cross")
    place(img, cam, "marker_clash_battle", 35.15, 36.85, "rome", frac=0.032,
          ring_on=False)
    title(img, "ONE EMPIRE, ONE ROAD", "PAX ROMANA · AD 100", (212, 138, 112), size=74)
    footer(img, "LEGIONS, SHIPS AND CARAVANS ON THE SAME MAP")
    return img


def cut_crusade():
    base = base_plate("LEV")
    cam = base["cam"]
    img = base["img"].copy()
    route(img, cam, [(34.1, 33.55), (34.5, 33.35), (34.95, 33.02)], width=5.0,
          color=(255, 228, 194), head=20)
    place(img, cam, "unit_ship_caravel", 33.95, 33.72, "medieval", frac=0.046)
    place(img, cam, "unit_army_medieval", 34.85, 33.35, "medieval", frac=0.058)
    city(img, cam, "ACRE", "medieval", capital=True, size=24, icon="cross", below=True,
         asset="city_medieval_castle", frac=0.075)
    city(img, cam, "JERUSALEM", "medieval", size=21, icon="cross", below=True,
         asset="marker_cathedral_gothic", frac=0.050)
    place(img, cam, "marker_crown_kingdom", 35.62, 33.35, "medieval", frac=0.034,
          ring_on=False)
    title(img, "THE CROSS IN THE EAST", "THE CRUSADER STATES · 1099", (216, 122, 112), size=70)
    footer(img, "CASTLE, CATHEDRAL, KNIGHT AND CARAVEL")
    return img


def cut_exodus():
    base = base_plate("EGY")
    cam = base["cam"]
    img = base["img"].copy()
    territory(img, base, cam, geom("egypt_1400"), "egypt", alpha=74, border=False)
    route(img, cam, [(31.3, 30.55), (32.2, 30.3), (33.1, 29.95), (33.9, 29.45),
                     (34.35, 28.95)], width=5.6, color=(255, 236, 190), chevrons=2)
    place(img, cam, "unit_people_exodus", 33.75, 29.55, "israel", frac=0.070)
    place(img, cam, "prop_mountain_pass", 34.35, 28.92, "israel", frac=0.052,
          ring_style="pool")
    place(img, cam, "prop_olive_palm_cluster", 32.45, 30.35, "israel", frac=0.036,
          ring_on=False)
    city(img, cam, "MEMPHIS", "egypt", capital=True, size=22, below=True,
         asset="city_egypt_pyramid", frac=0.062)
    sea_label(img, cam, "RED  SEA", 34.6, 26.9, size=20, alpha=150)
    sea_label(img, cam, "MEDITERRANEAN", 30.0, 31.8, size=18, alpha=140)
    title(img, "OUT OF EGYPT", "THE EXODUS · c. 1250 BC", (232, 190, 104), size=74)
    footer(img, "PEOPLE, PASS AND PALM ON THE DESERT ROAD")
    return img


def cut_modern():
    base = base_plate("EGY")
    cam = base["cam"]
    img = base["img"].copy()
    route(img, cam, [(32.25, 31.4), (32.45, 30.6), (32.55, 29.97), (32.6, 29.4)],
          width=6.0, color=(158, 228, 242), chevrons=2, head=22)
    place(img, cam, "unit_ship_container", 30.85, 31.55, "modern", frac=0.050)
    place(img, cam, "unit_ship_carrier", 33.05, 29.25, "modern", frac=0.048)
    city(img, cam, "CAIRO", "modern", capital=True, size=23,
         asset="city_modern_skyline", frac=0.066)
    city(img, cam, "PORT SAID", "modern", size=20, below=True, icon="anchor")
    place(img, cam, "marker_radar_defense", 32.95, 30.75, "modern", frac=0.044,
          ring_style="pool")
    place(img, cam, "fx_gold_route_node", 32.35, 30.45, "trade", frac=0.028,
          ring_on=False)
    sea_label(img, cam, "MEDITERRANEAN", 30.2, 32.6, size=18, alpha=150)
    title(img, "THE WORLD'S SHORTEST ROAD", "SUEZ · 1869 — TODAY", (182, 200, 212), size=64)
    footer(img, "CONTAINER SHIPS AND CARRIERS ON THE CANAL")
    return img


def cut_future():
    base = base_plate("LEVW")
    cam = base["cam"]
    img = base["img"].copy()
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for lon in np.arange(32.2, 37.2, 0.5):
        d.line([cam.px(lon, 26.5), cam.px(lon, 35.0)], fill=(124, 220, 228, 20),
               width=int(1.1 * S))
    for lat in np.arange(26.5, 35.0, 0.5):
        d.line([cam.px(32.0, lat), cam.px(37.2, lat)], fill=(124, 220, 228, 20),
               width=int(1.1 * S))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))
    link = (150, 234, 242)
    route(img, cam, [(33.6, 34.2), (34.0, 32.4), (35.15, 32.05)], width=4.0,
          color=link, dashed=False, head=0)
    route(img, cam, [(35.15, 32.05), (36.4, 32.4)], width=4.0, color=link,
          dashed=False, head=0)
    route(img, cam, [(35.15, 32.05), (36.4, 33.6)], width=4.0, color=link,
          dashed=False, head=0)
    city(img, cam, "JERUSALEM", "future", capital=True, size=22,
         asset="city_future_arcology", frac=0.072)
    place(img, cam, "marker_datacenter_node", 34.0, 32.4, "future", frac=0.044,
          ring_style="pool")
    place(img, cam, "marker_spaceport_rocket", 36.4, 33.6, "future", frac=0.050,
          ring_style="pool")
    place(img, cam, "fx_cyber_route_node", 36.4, 32.4, "future", frac=0.034,
          ring_on=False)
    place(img, cam, "unit_future_drone", 33.2, 33.2, "future", frac=0.036,
          ring_on=False)
    place(img, cam, "unit_future_satellite", 33.6, 34.2, "future", frac=0.034,
          ring_on=False)
    region_label(img, cam, "LEVANT  CORRIDOR", 34.4, 30.3, size=26, tracking=0.34,
                 color=(178, 238, 242))
    title(img, "THE NEXT CARTOGRAPHY", "AI CORRIDOR · 2100", (124, 220, 228), size=68)
    footer(img, "ARCOLOGY · COMPUTE HUB · SPACEPORT · ORBITAL LINK")
    return img


CUTS = [
    ("cut1_paul", cut_paul, "바울의 전도 항로", "PAUL'S VOYAGE", "ancient"),
    ("cut2_jerusalem", cut_jerusalem, "예루살렘 함락", "FALL OF JERUSALEM", "ancient"),
    ("cut3_rome", cut_rome, "로마 제국의 동방", "ROMAN EAST", "ancient"),
    ("cut4_crusade", cut_crusade, "십자군 레반트", "CRUSADER LEVANT", "medieval"),
    ("cut5_exodus", cut_exodus, "출애굽 경로", "THE EXODUS", "ancient"),
    ("cut6_modern", cut_modern, "수에즈 현대 물류", "MODERN SUEZ", "modern"),
    ("cut7_future", cut_future, "미래 AI 회랑", "FUTURE CORRIDOR", "future"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    made = []
    for name, fn, ko, en, era in CUTS:
        if a.only and name not in a.only.split(","):
            continue
        img = fn()
        img.convert("RGB").save(OUT / f"{name}.png", quality=95)
        made.append(name)
        print("  ", name, img.size, flush=True)
    if a.sheet and made:
        ims = [Image.open(OUT / f"{n}.png") for n in made]
        tw = 380
        th = int(tw * 16 / 9)
        sheet = Image.new("RGB", (tw * len(ims) + 20 * (len(ims) + 1), th + 40), (16, 18, 22))
        for i, im in enumerate(ims):
            sheet.paste(im.resize((tw, th), Image.LANCZOS), (20 + i * (tw + 20), 20))
        sheet.save(DOWNLOADS / "flipcut_civ_inmap_contact.png")


if __name__ == "__main__":
    main()
