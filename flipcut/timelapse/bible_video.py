#!/usr/bin/env python3
"""Bible 5 Empires v2 — the full film (1080x1920, 30 fps, 28.6 s).

Built on the approved v2 sheet (`bible_empires.py`): same top block, same 1-line
narration slot, same slim rail, same army badge — only now in motion:

* camera is dead still inside every cut; the S2<->S1 step-zoom is a real 0.45 s
  camera move rendered from a z8 plate that covers both framings;
* the army column marches the campaign vector, the clash bursts on arrival and the
  conquering empire's fill spreads outward from that point;
* the rail marker keeps moving through every cut edge; the frozen pin takes the
  colour of whoever holds Jerusalem;
* the 1-line subtitle is one fixed layout with word slots, so the spoken word
  pops in #FFD166 without ever reflowing the line.

  python3 bible_video.py still 6.9 out_bible_video/still.png
  python3 bible_video.py seg 0 150 out_bible_video/seg0.mp4
"""
from __future__ import annotations

import gc
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import anim_flag as A          # noqa: E402
import bible_data as BD        # noqa: E402
import bible_empires as BE     # noqa: E402
import bible_plan as PLAN      # noqa: E402

W, H, S = BE.W, BE.H, BE.S
CW, CH = BE.CW, BE.CH
FPS = PLAN.FPS
TOTAL = PLAN.TOTAL
OUT = HERE / "out_bible_video"
OUT.mkdir(exist_ok=True)
FFMPEG = "/workspace/bin/ffmpeg"

GOLD, CREAM, HL = BE.GOLD, BE.CREAM, BE.HL
C = BE.COLORS
COL = dict(BE.COLORS, gold=BE.GOLD)
JER = (35.2137, 31.7683)

PLATES = dict(S2="bible_s2_z7", S1="bible_s1_z8", MID="bible_mid_z8")
_BGMETA = {k: json.loads((BE.HERE / "data" / f"{v}.json").read_text()) for k, v in PLATES.items()}


# ------------------------------------------------------------------ camera
def cam_lerp(a, b, p):
    return BE.Cam(a.lon0 + (b.lon0 - a.lon0) * p, a.lon1 + (b.lon1 - a.lon1) * p,
                  BE._lat(a.y_top + (b.y_top - a.y_top) * p))


def plate_fits(cam, key):
    m = _BGMETA[key]
    lon0, lon1 = cam.lon0, cam.lon1
    lat_b, lat_t = cam.lat_bottom(), cam.top_lat
    return (lon0 >= m["bbox"][0] + 0.02 and lon1 <= m["bbox"][2] - 0.02
            and lat_b >= m["bbox"][1] + 0.02 and lat_t <= m["bbox"][3] - 0.02)


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


_BG = {}


def build_bg(cam, key):
    """Graded plate for an arbitrary camera (the stage plates come from BE)."""
    ck = (key, round(cam.lon0, 3), round(cam.lon1, 3), round(cam.top_lat, 3))
    if ck in _BG:
        return _BG[ck]
    if key in ("S1", "S2"):
        img = BE.base_plate(key)["img"]
    else:
        meta = _BGMETA[key]
        raw = BE.plate_crop(meta, cam)
        lm = BE.land_mask(cam)
        img = BE.grade(raw, lm).convert("RGBA")
        lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for name, g in BE.countries():
            for gg in getattr(g, "geoms", [g]):
                if gg.geom_type != "Polygon":
                    continue
                pts = cam.ring(gg.exterior.coords)
                if len(pts) < 2:
                    continue
                BE._dashed(d, [(p[0] + 1.1 * S, p[1] + 1.1 * S) for p in pts],
                           (0, 0, 0, 46), int(2.0 * S), (9, 7))
                BE._dashed(d, pts, (236, 243, 250, 62), int(1.5 * S), (9, 7))
        img.alpha_composite(lay)
        lay = Image.new("RGBA", (cam.w, cam.h), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for g in getattr(BE.land(), "geoms", [BE.land()]):
            if g.geom_type != "Polygon":
                continue
            pts = cam.ring(g.exterior.coords)
            if len(pts) > 1:
                d.line(pts, fill=BE.SEA_LINE + (110,), width=int(2.2 * S), joint="curve")
        img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6 * S)))
    if len(_BG) > 3:
        _BG.clear()
    _BG[ck] = img
    return img


# ------------------------------------------------------------------ fills
class Fill:
    def __init__(self, cam, bg_rgb, geom, color, origin, opacity=1.0, contour=True):
        canvas = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        BE.fill_territory(canvas, dict(img=canvas, rgb=bg_rgb), cam, geom, color,
                          opacity=opacity, contour=contour)
        bb = canvas.getbbox()
        self.ok = bb is not None
        if not self.ok:
            return
        x0, y0, x1, y1 = bb
        crop = canvas.crop(bb)
        self.rgb = crop.convert("RGB")
        self.alpha = np.asarray(crop.getchannel("A")).astype(np.float32) / 255.0
        ox, oy = origin
        cx = int(min(max(ox - x0, 0), x1 - x0 - 1))
        cy = int(min(max(oy - y0, 0), y1 - y0 - 1))
        seed = np.ones(self.alpha.shape, bool)
        seed[cy, cx] = False
        self.d = ndimage.distance_transform_edt(seed).astype(np.float32)
        ins = self.alpha > 0.02
        self.dmax = float(self.d[ins].max()) if ins.any() else 0.0
        self.edge = 52.0 * S
        self.box = (x0, y0)
        self.max = self.dmax + self.edge
        self.glow = None

    def draw(self, img, R):
        if not self.ok or R <= 0:
            return
        a = np.clip((R - self.d) / self.edge, 0.0, 1.0) * self.alpha
        m = Image.fromarray((a * 255).astype(np.uint8))
        img.paste(self.rgb, self.box, m)
        # bright frontier riding the spread, so the empire reads as advancing
        if R < self.max - 2:
            band = np.clip(1.0 - np.abs(self.d - R) / (self.edge * 1.1), 0.0, 1.0) * self.alpha
            band *= 0.55 * (1.0 - R / self.max) ** 0.5
            if float(band.max()) > 0.02:
                if self.glow is None:
                    self.glow = Image.new("RGB", (self.rgb.width, self.rgb.height), (255, 226, 170))
                img.paste(self.glow, self.box, Image.fromarray((band * 255).astype(np.uint8)))


# ------------------------------------------------------------------ pin
def pin_rings(img, cam, accent, pulse):
    x, y = cam.px(*JER)
    half = int(76 * S)
    if x < -half or y < -half or x > CW + half or y > CH + half:
        return None
    tile = Image.new("RGBA", (2 * half, 2 * half), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    cx = cy = half
    acc = BE.bright(accent, 0.35)
    k = 1.0 + 0.05 * pulse
    d.ellipse([cx - 58 * S, cy - 58 * S, cx + 58 * S, cy + 58 * S], fill=(0, 0, 0, 46))
    for rr, wd, al in ((54, 1.3, 58), (40, 1.7, 104), (27, 2.4, 176)):
        r2 = rr * k
        d.ellipse([cx - r2 * S, cy - r2 * S, cx + r2 * S, cy + r2 * S],
                  outline=acc + (int(al * (0.72 + 0.28 * pulse)),), width=max(1, int(wd * S)))
    for a in (0, 90, 180, 270):
        rad = math.radians(a)
        d.line([(cx + math.cos(rad) * 16 * S, cy + math.sin(rad) * 16 * S),
                (cx + math.cos(rad) * 22 * S, cy + math.sin(rad) * 22 * S)],
               fill=(255, 246, 226, 220), width=int(1.6 * S))
    d.ellipse([cx - 9 * S, cy - 9 * S, cx + 9 * S, cy + 9 * S],
              outline=(255, 248, 232, 250), width=int(3.0 * S))
    d.ellipse([cx - 3.4 * S, cy - 3.4 * S, cx + 3.4 * S, cy + 3.4 * S], fill=(255, 236, 192, 255))
    return tile, (int(round(x - half)), int(round(y - half)))


# ------------------------------------------------------------------ army
_ARMY = {}


def army_tile(color, scale, kind):
    key = (tuple(color), round(scale, 2), kind % 2)
    if key not in _ARMY:
        u = S * scale * 1.42
        pad = int(48 * u) + 4
        canvas = Image.new("RGBA", (2 * pad, 2 * pad), (0, 0, 0, 0))
        BE._army_draw(canvas, pad, pad, color, scale, kind)
        _ARMY[key] = (canvas, pad)
    return _ARMY[key]


class March:
    """The column: units ride fixed distances behind the arrow tip."""

    def __init__(self, cam, waypoints, off=22.0):
        wl = BE.catmull(waypoints, 220)
        self.pts = np.array([cam.px(*p) for p in wl], np.float32)
        seg = np.linalg.norm(np.diff(self.pts, axis=0), axis=1)
        self.cum = np.concatenate([[0.0], np.cumsum(seg)])
        self.total = float(self.cum[-1])
        log = self.total / S
        n = 3 if log >= 380 else (2 if log >= 210 else 1)
        self.scales = {3: (1.15, 0.93, 0.76), 2: (1.15, 0.90), 1: (1.25,)}[n]
        lead_back = 0.05 * log
        spacing = (0.27 if n == 3 else 0.34) * log
        self.backs = [(lead_back + j * spacing) * S for j in range(n)]
        self.off = off * S
        self.u0 = min(0.62, max(0.05, (self.backs[-1] / S + 12.0) / log))

    def at(self, s):
        s = min(max(s, 0.0), self.total)
        i = int(np.searchsorted(self.cum, s))
        i = min(max(i, 1), len(self.cum) - 1)
        f = (s - self.cum[i - 1]) / max(1e-6, self.cum[i] - self.cum[i - 1])
        p = self.pts[i - 1] + (self.pts[i] - self.pts[i - 1]) * f
        t = self.pts[i] - self.pts[i - 1]
        n = math.hypot(float(t[0]), float(t[1])) or 1.0
        return p, (float(t[0]) / n, float(t[1]) / n)

    def draw(self, img, u, color, kind=0, t=0.0):
        lead = min(max(u, 0.02), 1.0) * self.total
        rects = []
        for j, (back, sc) in enumerate(zip(self.backs, self.scales)):
            p, tg = self.at(lead - back)
            nx, ny = tg[1], -tg[0]
            bob = 1.2 * S * math.sin(2 * math.pi * (t * 2.15 + j * 0.31))
            x = p[0] + nx * self.off
            y = p[1] + ny * self.off + bob
            tile, pad = army_tile(color, sc, kind + j)
            img.paste(tile, (int(round(x)) - pad, int(round(y)) - pad), tile)
            rects.append(((x - pad) / S, (y - pad) / S, (x + pad) / S, (y + pad) / S))
        return rects


# ------------------------------------------------------------------ clash
def clash_draw(img, x, y, p, accent=(255, 226, 168)):
    """0..1 impact: spokes snap out, core flashes, rings ride out behind them."""
    if p <= 0 or p >= 1:
        return
    r = 170 * S
    tile = Image.new("RGBA", (int(2 * r), int(2 * r)), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    cx = cy = int(r)
    e = ease_out(p)
    fade = (1 - p) ** 1.3
    # soft hot core so the burst reads even over a dark empire fill
    gr = (44 + 26 * e) * S
    glow = Image.new("RGBA", tile.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([cx - gr, cy - gr, cx + gr, cy + gr],
                                 fill=accent + (int(90 * (1 - p) ** 2),))
    tile = Image.alpha_composite(tile, glow.filter(ImageFilter.GaussianBlur(9 * S)))
    d = ImageDraw.Draw(tile)
    for i in range(8):
        a = i * math.pi / 4 + 0.06
        r0 = (8 + 12 * e) * S
        r1 = (14 + 46 * e) * (1.0 if i % 2 == 0 else 0.62) * S
        d.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                (cx + math.cos(a) * r1, cy + math.sin(a) * r1)],
               fill=(20, 16, 12, int(210 * fade)), width=int(7.4 * S * (1 - 0.35 * p)))
        d.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0),
                (cx + math.cos(a) * r1, cy + math.sin(a) * r1)],
               fill=accent + (int(255 * fade),), width=int(3.6 * S * (1 - 0.3 * p)))
    for rr, aa in (((30 + 34 * e), 165), ((16 + 58 * e), 95)):
        d.ellipse([cx - rr * S, cy - rr * S, cx + rr * S, cy + rr * S],
                  outline=accent + (int(aa * (1 - p) ** 2.2),), width=int(2.4 * S))
    if p < 0.45:
        fl = (1 - p / 0.45) ** 1.5
        cr = 16 * S * (1.0 - 0.25 * p)
        d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(255, 252, 244, int(238 * fl)),
                  outline=(255, 236, 190, int(255 * fl)), width=int(2.4 * S))
    img.alpha_composite(tile, dest=(int(round(x - r)), int(round(y - r))))


# ------------------------------------------------------------------ text
class Top:
    def __init__(self, cut):
        canvas = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        r = BE.top_block(canvas, cut["name"], cut["year_txt"], cut["hook"],
                         name_size=cut.get("name_size", 86), year_size=cut.get("year_size", 114))
        x0 = min(v[0] for v in r) - 30
        x1 = max(v[2] for v in r) + 30
        y0 = min(v[1] for v in r) - 24
        y1 = max(v[3] for v in r) + 24
        self.box = (int(max(0, x0 * S)), int(max(0, y0 * S)),
                    int(min(CW, x1 * S)), int(min(CH, y1 * S)))
        self.layer = canvas.crop(self.box)
        self.rects = [tuple(v) for v in r]

    def draw(self, img, a):
        if a <= 0.004:
            return
        lay = self.layer
        if a < 0.996:
            lay = lay.copy()
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
        img.alpha_composite(lay, dest=self.box[:2])


class Sub:
    """One fixed line, typeset once. Natural word widths with an even gap; the
    spoken word pops about its own centre with a per-word ceiling that can never
    reach its neighbour."""
    POP = 1.075
    GAP = 0.34

    def __init__(self, cut):
        self.tokens = cut["tokens"]
        words = [(t["disp"], t["emph"]) for t in self.tokens]
        size = 54.0
        while size > 24:
            ws = [BE.measure(w, size, BE.MONT_BLACK, 0.012)[0] for w, _ in words]
            total = sum(ws) + self.GAP * size * (len(words) - 1)
            if total <= BE.SUB_MAX_W:
                break
            size -= 1
        self.size = size
        caph = BE.measure("H", size, BE.MONT_BLACK, 0.012)[1]
        self.y_top = BE.SUB_Y - caph / 2
        self.caph = caph
        gap = self.GAP * size
        self.slots = []
        x = W / 2 - total / 2
        for (word, emph), wd in zip(words, ws):
            cx = x + wd / 2
            tiles = {}
            for name, col in (("w", (255, 255, 255)), ("g", HL)):
                f = ImageFont.truetype(BE.MONT_BLACK, max(6, int(size * S)))
                lay = A.text_layer(word, f, 0.012 * size * S, col + (255,),
                                   stroke=max(2, int(2.2 * S)), stroke_fill=(6, 8, 10, 235),
                                   shadow=((0, int(3.4 * S)), 10 * S, (0, 0, 0), 215))
                tiles[name] = lay
            room = max(0.0, gap / 2 - 1.5 * S)
            cap = 1.0 + (2 * room) / max(1.0, wd * S)
            self.slots.append(dict(cx=cx, emph=emph, tiles=tiles, w=wd,
                                   pop=min(self.POP, cap)))
            x += wd + gap
        self.total = total
        # dark soft patch behind the line (subtle, never a HUD box)
        x0 = W / 2 - total / 2 - 26
        x1 = W / 2 + total / 2 + 26
        y0 = self.y_top - 10
        y1 = self.y_top + caph + 10
        self.box = (int(max(0, (x0 - 20) * S)), int(max(0, (y0 - 20) * S)),
                    int(min(CW, (x1 + 20) * S)), int(min(CH, (y1 + 20) * S)))
        patch = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        f = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(f).rounded_rectangle([(x0) * S, (y0) * S, (x1) * S, (y1) * S],
                                            radius=17 * S, fill=104)
        f = f.filter(ImageFilter.GaussianBlur(18 * S))
        dark = Image.new("RGBA", (CW, CH), (5, 7, 10, 0))
        dark.putalpha(f)
        patch.alpha_composite(dark)
        self.patch = patch.crop(self.box)
        self.rect = (x0, y0, x1, y1)

    def highlight(self, i, t):
        """0..1 highlight for word i, from its own WordBoundary onset/offset."""
        tok = self.tokens[i]
        rise = 0.05
        fall = 0.06
        if t < tok["t0"] - 0.02:
            return 0.0
        if t < tok["t0"] + rise:
            return smooth((t - tok["t0"] + 0.02) / (rise + 0.02))
        if t < tok["t1"]:
            return 1.0
        if t < tok["t1"] + fall:
            return 1.0 - smooth((t - tok["t1"]) / fall)
        return 0.0

    def draw(self, img, t, alpha):
        if alpha <= 0.004:
            return []
        lay = self.patch
        if alpha < 0.996:
            lay = lay.copy()
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(lay, dest=self.box[:2])
        rects = []
        for i, s in enumerate(self.slots):
            h = self.highlight(i, t)
            dt = max(0.0, t - self.tokens[i]["t0"])
            top = s["pop"]
            pop = 1.0 + (top - 1.0) * math.exp(-dt / 0.055) if h > 0 else 1.0
            rise = 3.2 * math.exp(-dt / 0.075) if h > 0 else 0.0
            base_a = 1.0 if s["emph"] else (1.0 - h)
            gold_a = 1.0 if s["emph"] else h
            for name, a in (("w", base_a), ("g", gold_a)):
                if a <= 0.004:
                    continue
                lay = s["tiles"][name]
                w, hh = lay["w"], lay["h"]
                ox, oy = lay["ox"], lay["oy"]
                if pop > 1.001:
                    lay = dict(lay)
                    lay["img"] = lay["img"].resize(
                        (max(1, int(round(lay["img"].width * pop))),
                         max(1, int(round(lay["img"].height * pop)))), Image.LANCZOS)
                # the ink box grows about its own centre, so the word pops in place
                x = s["cx"] * S - w * pop / 2 - ox * pop
                y = self.y_top * S + hh / 2 - hh * pop / 2 - oy * pop - rise * S
                A.paste_layer(img, lay, x, y, a * alpha)
            wd = s["w"] * pop
            rects.append((s["cx"] - wd / 2, self.y_top, s["cx"] + wd / 2, self.y_top + self.caph))
        return rects


class Rail:
    def __init__(self, cut=None):
        self.band_y0 = int((BE.TL_Y - 62) * S)
        self.band_y1 = int((BE.TL_Y + 62) * S)

    def draw(self, img, year, alpha=1.0):
        hgt = self.band_y1 - self.band_y0
        band = Image.new("RGBA", (CW, hgt), (0, 0, 0, 0))
        off = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        BE.timeline(off, year)
        band.alpha_composite(off.crop((0, self.band_y0, CW, self.band_y1)))
        if alpha < 0.996:
            band.putalpha(band.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(band, dest=(0, self.band_y0))


# ------------------------------------------------------------------ scrim
def make_scrim():
    yy = np.arange(CH)[:, None] / S
    scr = np.zeros((CH, 1, 4), np.float32)
    a = np.clip((yy - 1360) / (1920 - 1360), 0, 1) ** 1.25 * 148
    at = np.clip((470 - yy) / 470, 0, 1) ** 1.5 * 46
    scr[:, 0, 3] = np.clip(a + at, 0, 255)[:, 0]
    scr[:, 0, :3] = 4
    full = Image.fromarray(scr.astype(np.uint8)).resize((CW, CH))
    top = full.crop((0, 0, CW, int(500 * S)))
    bot = full.crop((0, int(1290 * S), CW, CH))
    return (top, (0, 0)), (bot, (0, int(1290 * S)))


SCRIM = make_scrim()


# ------------------------------------------------------------------ scene
class Scene:
    def __init__(self, cut, cam, key):
        self.cut, self.cam, self.key = cut, cam, key
        self.bg = build_bg(cam, key)
        self.bg_rgb = np.asarray(self.bg.convert("RGB"))
        self.overlay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        self.fills = []
        self.army = None
        self.clash = None
        self.clash_ll = None
        self.pin_side = "right"
        self.map_rgb = None
        self.rects_static = []
        self.dyn = []            # (tag, rect) of things that move
        self.build()

    # -- per cut content, same order as bible_empires.draw_cut -------------
    def fill(self, geom, color, origin_ll, opacity=1.0, contour=True):
        f = Fill(self.cam, self.bg_rgb, geom, color, self.cam.px(*origin_ll), opacity, contour)
        self.fills.append(f)
        return f

    def build(self):
        cut, cam, ov = self.cut, self.cam, self.overlay
        kind = cut["kind"]
        route = None
        # capture every label rect the v2 draw calls hand back, for the QC pass
        rec = []
        orig = {n: getattr(BE, n) for n in ("city", "paste_text", "paste_text_left",
                                            "paste_text_right", "inside_label")}

        def wrap(fn):
            def f(img, *a, **kw):
                r = fn(img, *a, **kw)
                if r:
                    rec.append(tuple(r))
                return r
            return f

        for n, fn in orig.items():
            setattr(BE, n, wrap(fn))
        try:
            if kind == "egypt":
                _pr, g = BD.load("egypt_1400")
                self.fill(g, C["egypt"], (31.25, 29.85))
                route = [(31.45, 27.55), (31.25, 29.85), (31.62, 30.30), (32.3, 30.72),
                         (33.3, 30.80), (34.3, 31.15), (34.9, 31.85), (35.19, 32.58)]
                BE.campaign(ov, cam, route, (255, 234, 190), width=12, head=27)
                BE.city(ov, cam, 31.25, 29.85, "MEMPHIS", 23, dx=16, side="left")
                BE.city(ov, cam, 35.19, 32.58, "MEGIDDO", 22, dx=14, dy=-20)
                self.march(route, C["egypt"], off=23.0)
                self.clash_ll = (35.19, 32.58)
            elif kind == "israel":
                _pi, gi = BD.load("israel_900")
                _pj, gj = BD.load("judah_900")
                self.fill(gi, C["israel"], (35.2, 31.8))
                self.fill(gj, C["judah"], (34.86, 31.52))
                BE.inside_label(ov, cam, gi, "ISRAEL", size=33, anchor=(35.35, 32.95))
                _jx, _jy = cam.px(34.86, 31.52)
                BE.paste_text_right(ov, "JUDAH", (_jx - 18 * S) / S, _jy / S, 24, BE.MONT_SB,
                                    tracking=0.14, fill=CREAM, stroke=0.9)
                BE.city(ov, cam, 35.19, 32.28, None)
                self.pin_side = "right"
            elif kind == "assyria":
                _pa, g = BD.load("assyria_722")
                self.fill(g, C["assyria"], (35.19, 32.28))
                BE.outline_dashed(ov, cam, BD.load("israel_900")[1])
                route = [(43.15, 36.36), (41.6, 35.7), (39.4, 34.9), (37.3, 33.9),
                         (36.2, 33.2), (35.35, 32.5)]
                BE.campaign(ov, cam, route, (255, 234, 190), width=13, head=28)
                BE.city(ov, cam, 43.15, 36.36, "NINEVEH", 23, dx=14)
                BE.leader(ov, cam, (35.19, 32.28), (34.25, 32.62))
                BE.city(ov, cam, 35.19, 32.28, None)
                _sx, _sy = cam.px(34.25, 32.62)
                BE.paste_text_left(ov, "SAMARIA", (_sx - 104 * S) / S, (_sy - 12 * S) / S, 21,
                                   BE.MONT_SB, tracking=0.13, fill=(246, 240, 228), stroke=0.9)
                BE.inside_label(ov, cam, g, "ASSYRIA", size=42, anchor=(41.5, 37.2))
                self.pin_side = "left"
                self.march(route, C["assyria"], off=23.0)
                self.clash_ll = (35.19, 32.28)
            elif kind == "babylon":
                _pb, g = BD.load("babylon_586")
                self.fill(g, C["babylon"], (35.25, 31.8))
                route = [(44.42, 32.54), (42.2, 32.9), (39.6, 32.6), (37.2, 32.0),
                         (35.9, 31.75), (35.3, 31.78)]
                BE.campaign(ov, cam, route, (255, 234, 190), width=13, head=28)
                BE.campaign(ov, cam, [(35.5, 32.05), (36.8, 32.75), (39.2, 33.35), (41.8, 33.55),
                                      (43.6, 33.4), (44.25, 33.0)], (240, 198, 142), width=7,
                            head=21, dashed=True)
                _ex, _ey = cam.px(38.0, 33.02)
                BE.paste_text(ov, "EXILE", _ex / S, (_ey - 54 * S) / S, 19, BE.MONT_B, tracking=0.22,
                              fill=(246, 214, 162), stroke=0.9)
                BE.city(ov, cam, 44.42, 32.54, "BABYLON", 23, dx=14)
                BE.inside_label(ov, cam, g, "BABYLONIA", size=40, anchor=(41.8, 35.3))
                self.march(route, C["babylon"], off=23.0)
                self.clash_ll = (35.25, 31.8)
                self.pin_side = "left"
            elif kind == "persia":
                _pp, g = BD.load("persia_539")
                old = self.fill(BD.load("babylon_586")[1], C["babylon"], (44.42, 32.54),
                                opacity=0.85, contour=False)
                old.static = True
                self.fill(g, C["persia"], (44.42, 32.54))
                route = [(49.0, 34.45), (48.7, 34.1), (47.0, 33.3), (45.6, 32.9), (44.5, 32.6)]
                BE.campaign(ov, cam, route, (255, 234, 190), width=14, head=28)
                BE.campaign(ov, cam, [(44.1, 32.75), (41.6, 32.85), (39.0, 32.5), (37.0, 32.0),
                                      (35.5, 31.82)], (240, 200, 146), width=7, head=21, dashed=True)
                _rx, _ry = cam.px(38.6, 32.2)
                BE.paste_text(ov, "RETURN", _rx / S, (_ry - 26 * S) / S, 19, BE.MONT_B, tracking=0.2,
                              fill=(246, 214, 162), stroke=0.9)
                BE.city(ov, cam, 44.42, 32.54, "BABYLON", 22, dx=10, dy=34)
                BE.inside_label(ov, cam, g, "PERSIA", size=44, anchor=(43.6, 37.5))
                self.march(route, C["persia"], off=-16.0)
                self.clash_ll = (44.42, 32.54)
                self.pin_side = "left"
            elif kind == "rome":
                _pr2, g = BD.load("rome_100")
                self.fill(g, C["rome"], (35.25, 31.82))
                route = [(36.16, 36.2), (36.0, 34.6), (35.7, 33.4), (35.35, 32.3), (35.25, 31.9)]
                BE.campaign(ov, cam, route, (255, 234, 190), width=13, head=26)
                BE.city(ov, cam, 36.16, 36.2, "ANTIOCH", 22, dx=14, dy=-40)
                BE.city(ov, cam, 29.92, 31.2, "ALEXANDRIA", 22, dx=12, dy=30)
                self.march(route, C["rome"], off=23.0)
                self.clash_ll = (35.25, 31.82)
                self.pin_side = "left"
            elif kind == "intro":
                pts = [(31.2, 30.2), (32.6, 31.2), (34.2, 32.4), (35.4, 33.5), (36.6, 34.5),
                       (38.4, 35.5), (40.2, 36.0), (42.0, 36.2), (44.0, 35.6), (45.6, 34.4)]
                wl = BE.catmull(pts, 160)
                pl = [cam.px(*p) for p in wl]
                lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
                BE._dashed(ImageDraw.Draw(lay), pl, (255, 234, 190, 245), int(3.4 * S), (17 * S, 9 * S))
                ov.alpha_composite(lay)
                _cx, _cy = cam.px(41.5, 35.35)
                BE.paste_text(ov, "THE FERTILE CRESCENT", _cx / S, (_cy + 18 * S) / S, 24, BE.MONT_B,
                              tracking=0.18, fill=(255, 238, 200), stroke=1.0)
                for nm, lo, la, sz in (("TURKEY", 33.0, 39.2, 20), ("IRAQ", 45.6, 31.6, 19),
                                       ("EGYPT", 30.2, 27.2, 19), ("SAUDI ARABIA", 41.0, 25.2, 19)):
                    x, y = cam.px(lo, la)
                    BE.paste_text(ov, nm, x / S, (y - 10) / S, sz, BE.MONT_SB, tracking=0.22,
                                  fill=(248, 244, 236), stroke=0.7, alpha=0.62)
        finally:
            for n, fn in orig.items():
                setattr(BE, n, fn)
        BE.rivers_on_top(ov, cam)
        # pin label rides on the overlay; the rings are drawn per frame
        px, py = cam.px(*JER)
        tw, th, _ = BE.measure("JERUSALEM", 26, BE.MONT_B, 0.18)
        gap = 31
        if self.pin_side == "right":
            pin_rect = BE.paste_text_left(ov, "JERUSALEM", (px + gap * S) / S, (py - th / 2) / S, 26,
                                          BE.MONT_B, tracking=0.18, fill=(255, 240, 208), stroke=1.0)
        else:
            pin_rect = BE.paste_text_left(ov, "JERUSALEM", (px - gap * S) / S - tw, (py - th / 2) / S,
                                          26, BE.MONT_B, tracking=0.18, fill=(255, 240, 208), stroke=1.0)
        self.label_rects = rec + [tuple(pin_rect)]
        self.pin_xy = (px / S, py / S)
        self.map_rgb = self.bg.convert("RGB")

    def march(self, route, color, off=22.0):
        self.army = March(self.cam, route, off)
        self.army_color = color

    # -- one frame of map (no text) ---------------------------------------
    def map_image(self, t, reveal=None):
        img = self.bg.copy()
        for i, f in enumerate(self.fills):
            if not f.ok:
                continue
            R = reveal(i, f, t) if reveal else f.max
            f.draw(img, R)
        img.alpha_composite(self.overlay)
        return img


# ------------------------------------------------------------------ text cache
_TOP, _SUB = {}, {}
RAIL = Rail()


def texts(cut):
    tag = cut["tag"]
    if tag not in _TOP:
        _TOP[tag] = Top(cut)
        _SUB[tag] = Sub(cut)
    return _TOP[tag], _SUB[tag]


# ------------------------------------------------------------------ schedule
def army_u(cut, t, u0=0.06):
    """Column progress: eases out of the start and lands exactly on arrival."""
    if cut["arr_t"] is None:
        return 1.0
    t0 = cut["t0"] + 0.10
    t1 = cut["arr_t"]
    if t < t0:
        return u0
    if t >= t1:
        return 1.0
    return u0 + (1.0 - u0) * smooth((t - t0) / (t1 - t0))


def reveal_of(cut, tag):
    """(kind, start time, duration, alpha) of the empire's fill spread."""
    if tag in ("egypt",):
        return ("army", None, None)
    if tag in ("assyria", "babylon", "persia", "rome"):
        return ("clash", cut["arr_t"] + 0.04, 0.85)
    return ("full", None, None)


def scene_frame(sc, t, cut, alpha_map=1.0, text_alpha=1.0, with_map_only=False):
    kind = cut["kind"]
    rel = t - cut["t0"]
    rr = reveal_of(cut, kind)

    def reveal(i, f, tt):
        if getattr(f, "static", False):
            return f.max
        if rr[0] == "full":
            return f.max
        if rr[0] == "army":
            u = army_u(cut, tt, sc.army.u0 if sc.army else 0.06)
            return f.max * min(1.0, max(0.0, (u - 0.08) / 0.92)) ** 1.05
        u = (tt - rr[1]) / rr[2]
        return 0.0 if u <= 0 else f.max * ease_out(u)

    img = sc.map_image(t, reveal)
    # pin: carries the previous empire's colour until the clash
    pin_t = cut["pin_at"]
    old_c, new_c = COL[cut["pin_from"]], COL[cut["pin_to"]]
    k = 1.0 if pin_t is None or t >= pin_t + 0.34 else (
        0.0 if t < pin_t else smooth((t - pin_t) / 0.34))
    accent = tuple(int(round(old_c[j] + (new_c[j] - old_c[j]) * k)) for j in range(3))
    pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t / 1.55 + 0.9)
    pr = pin_rings(img, sc.cam, accent, pulse)
    dyn = []
    if pr:
        tile, box = pr
        img.alpha_composite(tile, dest=box)
        dyn.append(("PIN", (box[0] / S, box[1] / S, (box[0] + tile.width) / S,
                            (box[1] + tile.height) / S)))
    if sc.army is not None:
        for r in sc.army.draw(img, army_u(cut, t, sc.army.u0), sc.army_color, t=t):
            dyn.append(("ARMY", r))
    if sc.clash_ll and cut["arr_t"] and t >= cut["arr_t"]:
        x, y = sc.cam.px(*sc.clash_ll)
        clash_draw(img, x, y, (t - cut["arr_t"]) / 0.70)
        dyn.append(("CLASH", ((x - 50 * S) / S, (y - 50 * S) / S,
                              (x + 50 * S) / S, (y + 50 * S) / S)))
    if with_map_only:
        return img, dyn
    top, sub = texts(cut)
    top.draw(img, text_alpha)
    img.alpha_composite(SCRIM[0][0], dest=SCRIM[0][1])
    img.alpha_composite(SCRIM[1][0], dest=SCRIM[1][1])
    sub_a = text_alpha * (1.0 if t >= cut["line_t0"] - 0.10 else 0.0)
    if sub_a > 0:
        sub_a *= smooth((t - (cut["line_t0"] - 0.10)) / 0.16)
        sub_a *= 1.0 - smooth((t - (cut["t1"] - 0.16)) / 0.16)
    for r in sub.draw(img, t, sub_a):
        dyn.append(("SUB", r))
    RAIL.draw(img, PLAN.year_at(t), text_alpha)
    return img, dyn


def zoom_frame(t, z):
    """One continuous camera move; the cut's content switches hard at the
    midpoint, where the frame is moving fastest, so nothing ghosts."""
    cut_a = PLAN.CUTS[z["cut_a"]]
    cut_b = PLAN.CUTS[z["cut_b"]]
    p = (t - z["t0"]) / (z["t1"] - z["t0"])
    e = smooth(p)
    cam = cam_lerp(BE.CAMS[z["frm"]], BE.CAMS[z["to"]], e)
    key = "S2" if p < 0.25 else "MID"
    if not plate_fits(cam, key):
        key = "S2" if plate_fits(cam, "S2") else "MID"
    second = p >= 0.5
    cut, sc = (cut_b, Scene(cut_b, cam, key)) if second else (cut_a, Scene(cut_a, cam, key))
    img, dyn = scene_frame(sc, t, cut, with_map_only=True)
    top_a, sub_a = texts(cut_a)
    top_b, sub_b = texts(cut_b)
    a_a = 1.0 - smooth((p - 0.40) / 0.07)
    a_b = smooth((p - 0.53) / 0.07)
    top_a.draw(img, a_a)
    top_b.draw(img, a_b)
    img.alpha_composite(SCRIM[0][0], dest=SCRIM[0][1])
    img.alpha_composite(SCRIM[1][0], dest=SCRIM[1][1])
    for sub, ct, a in ((sub_a, cut_a, a_a), (sub_b, cut_b, a_b)):
        aa = a
        if aa > 0:
            aa *= smooth((t - (ct["line_t0"] - 0.10)) / 0.16)
            aa *= 1.0 - smooth((t - (ct["t1"] - 0.16)) / 0.16)
        sub.draw(img, t, aa)
    RAIL.draw(img, PLAN.year_at(t), 1.0)
    return img, dyn


_SCENE = {}


def scene_for(cut):
    tag = cut["tag"]
    if tag not in _SCENE:
        if len(_SCENE) > 1:
            _SCENE.clear()
            gc.collect()
        _SCENE[tag] = Scene(cut, BE.CAMS[cut["stage"]], cut["stage"])
    return _SCENE[tag]


def frame(t):
    z = PLAN.zoom_at(t)
    if z:
        img, dyn = zoom_frame(t, z)
    else:
        cut = PLAN.cut_at(t)
        img, dyn = scene_frame(scene_for(cut), t, cut)
    out = img.convert("RGB")
    if img.size != (W, H):
        out = out.resize((W, H), Image.LANCZOS)
    fade = 1.0
    if t > TOTAL - 0.42:
        fade = min(fade, smooth((TOTAL - t) / 0.42))
    if fade < 0.999:
        out = Image.fromarray((np.asarray(out).astype(np.float32) * fade).astype(np.uint8))
    return out, dyn


# ------------------------------------------------------------------ io
def enc(f0, f1, path, crf=17):
    n = f1 - f0
    cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf),
           "-pix_fmt", "yuv420p", "-g", "60", str(path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    rows = []
    for i in range(f0, f1):
        t = i / FPS
        img, dyn = frame(t)
        p.stdin.write(img.tobytes())
        rows.append(dict(f=i, t=round(t, 3), dyn=[(k, [round(v, 1) for v in r]) for k, r in dyn]))
        if i % 30 == 0:
            print("frame", i, f"/{f1}", flush=True)
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed")
    print(path, "done", round(n / FPS, 2), "s", flush=True)
    return rows


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "still"
    if cmd == "still":
        t = float(sys.argv[2])
        p = Path(sys.argv[3]) if len(sys.argv) > 3 else OUT / f"still_{t:05.2f}.png"
        img, dyn = frame(t)
        img.save(p)
        print(p, img.size)
        print(json.dumps([(k, [round(v, 1) for v in r]) for k, r in dyn]))
    elif cmd == "seg":
        f0, f1 = int(sys.argv[2]), int(sys.argv[3])
        p = Path(sys.argv[4])
        rows = enc(f0, f1, p)
        (OUT / f"rows_{f0:04d}.json").write_text(json.dumps(rows))
