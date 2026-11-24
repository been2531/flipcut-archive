#!/usr/bin/env python3
"""Fixed-camera Poland border timelapse — 4-cut concept sheet.

One projection and one camera for all four cuts; the sea/land/coast/river plate
is built once and reused, so the framing is pixel-identical by construction
(verified afterwards by diffing the plate-only layer of every cell).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.geometry import LineString, Point
from shapely.ops import split, unary_union

import geo

S = 2
W = geo.W_PX
MAP_H = 1640
BAND = geo.H_PX - MAP_H
CW, CH = W * S, MAP_H * S

FONT = Path("/workspace/flipcut-archive/ggt_template/assets/fonts")
CINZEL = str(FONT / "Cinzel-Bold.ttf")
MONT_B = str(FONT / "Montserrat-Bold.ttf")
MONT_SB = str(FONT / "Montserrat-SemiBold.ttf")
MONT_M = str(FONT / "Montserrat-Medium.ttf")
KR = "/workspace/.local/share/fonts/NotoSansKR.ttf"

SEA = (124, 150, 161)
LAND = (234, 226, 211)
COAST = (86, 103, 108)
RIVER = (138, 162, 171)
NEIGHBOUR = (152, 139, 116)
INK = (30, 25, 19)
INK_SOFT = (82, 72, 58)
GOLD = (168, 112, 34)
GERMAN = (104, 36, 28)
SOVIET = (44, 76, 94)
GHOST = (104, 92, 73)
CREAM = (247, 242, 231)
PAPER = (241, 234, 220)
RULE = (198, 186, 165)


def blend(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


# ---------------------------------------------------------------- geometry
def chaikin(ring, iters=1):
    pts = list(ring)
    for _ in range(iters):
        out = []
        for i in range(len(pts) - 1):
            (x0, y0), (x1, y1) = pts[i], pts[i + 1]
            out.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            out.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        out.append(out[0])
        pts = out
    return pts


def smooth_geom(g, iters=1):
    from shapely.geometry import Polygon

    polys = []
    for p in getattr(g, "geoms", [g]):
        if p.geom_type != "Polygon":
            continue
        np_ = Polygon(chaikin(list(p.exterior.coords), iters),
                      [chaikin(list(r.coords), iters) for r in p.interiors])
        if not np_.is_valid:
            np_ = np_.buffer(0)
        polys.append(np_)
    return unary_union(polys) if polys else g


class Cam:
    def __init__(self, lon0, lon1, lat_top, w, h):
        self.lon0, self.lon1 = lon0, lon1
        self.w, self.h = w, h
        self.x_span = lon1 - lon0
        self.y_top = geo.merc(lon0, lat_top)[1]
        self.y_span = self.x_span * h / w

    def px(self, lon, lat):
        x, y = geo.merc(lon, lat)
        return ((x - self.lon0) / self.x_span * self.w,
                (self.y_top - y) / self.y_span * self.h)

    def ring(self, coords):
        return [self.px(*c[:2]) for c in coords]

    def lat_bottom(self):
        return math.degrees(2 * math.atan(math.exp(math.radians(self.y_top - self.y_span))) - math.pi / 2)


CAM = Cam(geo.LON0, geo.LON1, geo.LAT_TOP, CW, CH)


def draw_polygon(layer, geom, fill=None, outline=None, width=1, mask=None):
    if geom is None or geom.is_empty:
        return
    if mask is not None:
        geom = geom.intersection(mask)
        if geom.is_empty:
            return
    d = ImageDraw.Draw(layer)
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type != "Polygon":
            continue
        ext = CAM.ring(g.exterior.coords)
        if fill is not None and len(ext) >= 3:
            d.polygon(ext, fill=fill)
        if outline is not None:
            d.line(ext + [ext[0]], fill=outline, width=width, joint="curve")
        if fill is not None:
            for r in g.interiors:
                d.polygon(CAM.ring(r.coords), fill=(0, 0, 0, 0))


def draw_dash(layer, coords, color, width=4, dash=(17, 12)):
    d = ImageDraw.Draw(layer)
    pts = CAM.ring(coords)
    on, off = dash
    drawing, acc = True, 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg == 0:
            continue
        t = 0.0
        while t < seg - 1e-9:
            step = min((on if drawing else off) - acc, seg - t)
            a = (x0 + (x1 - x0) * t / seg, y0 + (y1 - y0) * t / seg)
            b = (x0 + (x1 - x0) * (t + step) / seg, y0 + (y1 - y0) * (t + step) / seg)
            if drawing:
                d.line([a, b], fill=color, width=width)
            t += step
            acc += step
            if acc >= (on if drawing else off) - 1e-9:
                drawing = not drawing
                acc = 0.0


# ---------------------------------------------------------------- text
def tracked_text(d, xy, text, font, fill, tracking=0.0, anchor="la"):
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    asc, desc = font.getmetrics()
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    if anchor[1] == "m":
        y -= (asc + desc) / 2
    for ch, w in zip(text, widths):
        d.text((x, y), ch, font=font, fill=fill, anchor="la")
        x += w + tracking
    return total


def text_box(d, xy, text, font, tracking=0.0, anchor="la"):
    widths = [d.textlength(ch, font=font) for ch in text]
    total = sum(widths) + tracking * (len(text) - 1)
    asc, desc = font.getmetrics()
    x, y = xy
    if anchor[0] == "m":
        x -= total / 2
    elif anchor[0] == "r":
        x -= total
    if anchor[1] == "m":
        y -= (asc + desc) / 2
    return (x, y, x + total, y + asc + desc)


def softened_text(img, xy, text, font, fill, tracking=0, anchor="la",
                  halo=(245, 239, 227, 215), hw=5, shadow=None):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        tracked_text(ImageDraw.Draw(sh), (xy[0] + shadow[0], xy[1] + shadow[1]),
                     text, font, shadow[2], tracking, anchor)
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(shadow[3])))
    if hw:
        hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        hd = ImageDraw.Draw(hl)
        for dx in range(-hw, hw + 1, 2):
            for dy in range(-hw, hw + 1, 2):
                if dx * dx + dy * dy > hw * hw:
                    continue
                tracked_text(hd, (xy[0] + dx, xy[1] + dy), text, font, halo, tracking, anchor)
        img.alpha_composite(hl.filter(ImageFilter.GaussianBlur(hw * 0.5)))
    tracked_text(ImageDraw.Draw(layer), xy, text, font, fill, tracking, anchor)
    img.alpha_composite(layer)


# ---------------------------------------------------------------- world
class World:
    def __init__(self):
        self.land = geo._ne_land()
        self.land_in = self.land.buffer(-0.03)
        self.coast = geo.linework(self.land)
        self.pol38 = smooth_geom(geo.cshapes_country("Poland", "1939-08-01"), 1)
        self.pol45 = smooth_geom(geo.cshapes_country("Poland", "1945-12-31"), 1)
        line = geo.demarcation_1939()
        parts = list(split(self.pol38, line).geoms)
        de_pts = [Point(21.01, 52.23), Point(19.94, 50.06), Point(16.93, 52.41),
                  Point(19.46, 51.76), Point(22.93, 54.10)]     # Warsaw, Krakow, Poznan, Lodz, Suwalki
        de = [p for p in parts if any(p.contains(q) for q in de_pts)]
        su = [p for p in parts if p not in de]
        self.zone_de = unary_union(de)
        self.zone_su = unary_union(su)
        self.line39 = line
        self.sets = {
            1800: geo.load_year(1800),
            1938: geo.cshapes_at("1939-08-01"),
            1945: geo.cshapes_at("1945-12-31"),
        }
        self.borders = {y: [c for n, g in feats for c in geo.linework(g)]
                        for y, feats in self.sets.items()}
        # the 1800 plate is digitised very coarsely: simplify, then round it off
        self.borders[1800] = [chaikin(list(LineString(c).simplify(0.06).coords), 2)
                              for c in self.borders[1800]]
        self.rivers = self._rivers()
        self.commonwealth = smooth_geom(self._commonwealth(), 1)
        y18 = dict(self.sets[1800])
        self.partition_zones = {}
        for nm in ("Prussia", "Russian Empire", "Austrian Empire"):
            if nm in y18:
                self.partition_zones[nm] = smooth_geom(
                    self.commonwealth.intersection(y18[nm]), 1)
        try:  # the Free City was annexed by Germany on 1 Sep 1939
            self.zone_de = unary_union(
                [self.zone_de, geo.cshapes_country("Danzig", "1939-08-01")])
        except KeyError:
            pass

    def _commonwealth(self):
        import json
        d = json.loads((geo.DATA / "world_1700.geojson").read_text())
        for ft in d["features"]:
            if "Commonwealth" in (ft["properties"].get("NAME") or ""):
                g = __import__("shapely.geometry", fromlist=["shape"]).shape(ft["geometry"])
                return g if g.is_valid else g.buffer(0)
        raise KeyError("commonwealth")

    def on_land(self, lon, lat):
        return self.land.contains(Point(lon, lat))

    def _rivers(self):
        import shapefile
        r = shapefile.Reader(str(geo.DATA / "ne_rivers/ne_10m_rivers_lake_centerlines.shp"))
        fields = [f[0] for f in r.fields[1:]]
        out = []
        for rec, shp in zip(r.iterRecords(), r.iterShapes()):
            d = dict(zip(fields, rec))
            if d.get("featurecla") not in ("River", "Lake Centerline"):
                continue
            b = shp.bbox
            if b[2] < 13 or b[0] > 29 or b[3] < 44 or b[1] > 59:
                continue
            pts = [(x, y) for x, y in shp.points]
            if len(pts) > 1:
                out.append(pts)
        return out


_world = None


def world():
    global _world
    if _world is None:
        _world = World()
    return _world


def plate(w):
    img = Image.new("RGBA", (CW, CH), SEA + (255,))
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    draw_polygon(lay, w.land, fill=LAND + (255,))
    img = Image.alpha_composite(img, lay)
    rl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rl)
    for coords in w.rivers:
        for a, b in zip(coords, coords[1:]):
            if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 0.35:
                continue
            rd.line([CAM.px(*a), CAM.px(*b)], fill=RIVER + (150,), width=3)
    img = Image.alpha_composite(img, rl)
    cl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    for coords in w.coast:
        pts = CAM.ring(coords)
        if len(pts) > 1:
            ImageDraw.Draw(cl).line(pts, fill=COAST + (255,), width=3, joint="curve")
    return Image.alpha_composite(img, cl)


def border_layer(w, key):
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for coords in w.borders[key]:
        ln = LineString(coords).intersection(w.land_in)
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type != "LineString" or part.length < 0.04:
                continue
            pts = list(part.coords)
            for a, b in zip(pts, pts[1:]):
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1.2:
                    continue
                if not w.on_land((a[0] + b[0]) / 2, (a[1] + b[1]) / 2):
                    continue
                d.line([CAM.px(*a), CAM.px(*b)], fill=NEIGHBOUR + (235,), width=3)
    return lay


GHOST1795 = False


def zone_border_layer(w):
    """The 1795 partition lines, drawn as the story element."""
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    cw = w.commonwealth.buffer(0.05)
    for coords in w.borders[1800]:
        ln = LineString(coords)
        if not ln.intersects(cw):
            continue
        ln = ln.intersection(w.land_in)
        for part in getattr(ln, "geoms", [ln]):
            if part.geom_type != "LineString" or part.length < 0.04:
                continue
            pts = list(part.coords)
            for a, b in zip(pts, pts[1:]):
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1.2:
                    continue
                if not w.on_land((a[0] + b[0]) / 2, (a[1] + b[1]) / 2):
                    continue
                d.line([CAM.px(*a), CAM.px(*b)], fill=(64, 54, 40, 230), width=6)
    return lay


CUTS = [
    dict(year=1795, src=1800, kicker="THIRD PARTITION",
         cap="Gone from the map for 123 years",
         note="1795 · 제3차 분할 — 프로이센·러시아·오스트리아가 폴란드-리투아니아를 지웠다 (회색 면=1772 영토)",
         srcnote="BORDERS: HISTORICAL-BASEMAPS (1800) · NATURAL EARTH 10M",
         labels=[("PRUSSIA", 19.30, 53.10, "state"),
                 ("RUSSIA", 25.55, 53.10, "state"),
                 ("AUSTRIA", 21.20, 49.16, "state")]),
    dict(year=1918, src=1938, kicker="INDEPENDENCE",
         cap="Poland returns to the map",
         note="1918 · 재독립 — 동부 국경은 1921 리가 조약에서 확정(제2공화국)",
         srcnote="BORDERS: CShapes 2.0 (1921–1939) · NATURAL EARTH 10M",
         labels=[("WARSAW", 21.01, 52.23, "city", -14, -3, "ra"),
                 ("WILNO", 25.28, 54.69, "city", 16, -4),
                 ("LWÓW", 24.03, 49.84, "city", 16, -4)]),
    dict(year=1939, src=1938, kicker="INVADED AND DIVIDED",
         cap="Germany 48%, the USSR 52%",
         note="1939 · 분할 — 9월 28일 조약선(피사–나레프–부크–산), 독일 48.4% / 소련 51.6%",
         srcnote="BORDERS: CShapes 2.0 · 28 SEP 1939 TREATY MAP · BELLIGERENT ZONES",
         labels=[("WARSAW", 21.01, 52.23, "city", -14, -3, "ra"),
                 ("WILNO", 25.28, 54.69, "city", 16, -4),
                 ("LWÓW", 24.03, 49.84, "city", 16, -4)]),
    dict(year=1945, src=1945, kicker="NEW BORDERS",
         cap="Shifted west, one fifth smaller",
         note="1945 · 국경 서진 — 386,418 → 312,679 km² (19% 감소), 오데르–나이세 / 커즌선",
         srcnote="BORDERS: CShapes 2.0 (1945) · NATURAL EARTH 10M · POTSDAM / YALTA",
         labels=[("WARSAW", 21.01, 52.23, "city", -14, -3, "ra"),
                 ("WROCŁAW", 17.03, 51.11, "city", 16, -4),
                 ("GDAŃSK", 18.65, 54.35, "city", 12, 10)]),
]


def hatch_layer(layer, geom, mask, color, spacing=26, width=2, angle=45):
    """Fine 45-degree hatch inside a polygon (drawn as a masked diagonal strip pattern)."""
    hatch = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(hatch)
    step = spacing * 1.42
    for i in range(-CH, CW + CH, int(step)):
        d.line([(i, 0), (i + CH, CH)], fill=color, width=width)
    m = Image.new("L", (CW, CH), 0)
    draw_polygon_mask(m, geom, mask)
    hatch.putalpha(Image.composite(hatch.getchannel("A").point(lambda v: v), Image.new("L", (CW, CH), 0), m))
    return Image.alpha_composite(layer, hatch)


def draw_polygon_mask(mask_img, geom, clip=None):
    d = ImageDraw.Draw(mask_img)
    if clip is not None:
        geom = geom.intersection(clip)
    for g in getattr(geom, "geoms", [geom]):
        if g.geom_type != "Polygon":
            continue
        d.polygon(CAM.ring(g.exterior.coords), fill=255)
        for r in g.interiors:
            d.polygon(CAM.ring(r.coords), fill=0)


RECORD = {}


def cell(cut, w):
    boxes = {}
    img = plate(w).copy()
    img = Image.alpha_composite(img, border_layer(w, cut["src"]))


    fl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ol = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    y = cut["year"]
    edge = (56, 41, 20, 255)
    if y == 1795:
        # the Commonwealth's land drained to cold grey and cut three ways: no gold survives
        GREY = (74, 82, 86)
        draw_polygon(fl, w.commonwealth, fill=blend(LAND, GREY, 0.46) + (255,), mask=w.land)
        for nm in w.partition_zones:
            draw_polygon(ol, w.partition_zones[nm], outline=(226, 219, 203, 150), width=4, mask=w.land)
        draw_polygon(ol, w.commonwealth, outline=(40, 38, 34, 235), width=5, mask=w.land)
    if y == 1918:
        draw_polygon(fl, w.pol38, fill=blend(LAND, GOLD, 0.52) + (255,), mask=w.land)
        draw_polygon(ol, w.pol38, outline=edge, width=5, mask=w.land)
    elif y == 1939:
        draw_polygon(fl, w.zone_de, fill=blend(LAND, GERMAN, 0.42) + (255,), mask=w.land)
        draw_polygon(fl, w.zone_su, fill=blend(LAND, SOVIET, 0.42) + (255,), mask=w.land)
        draw_polygon(ol, w.pol38, outline=edge, width=5, mask=w.land)
    elif y == 1945:
        draw_polygon(fl, w.pol45, fill=blend(LAND, GOLD, 0.57) + (255,), mask=w.land)
        draw_polygon(ol, w.pol45, outline=edge, width=5, mask=w.land)
    img = Image.alpha_composite(img, fl)
    img = Image.alpha_composite(img, ol)

    gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    if y == 1945:      # 1939 outline, dashed, as the reference the eye compares to
        for coords in [list(g.exterior.coords) for g in getattr(w.pol38, "geoms", [w.pol38])]:
            ln = LineString(coords).intersection(w.land)
            for part in getattr(ln, "geoms", [ln]):
                if part.geom_type == "LineString" and part.length > 0.04:
                    draw_dash(gl, list(part.coords), GHOST + (225,), width=4, dash=(18, 13))
    if y == 1939:
        draw_dash(gl, list(w.line39.coords), (25, 19, 13, 255), width=8, dash=(27, 15))
    img = Image.alpha_composite(img, gl)

    frame = Image.new("RGBA", (CW, CH + BAND * S), PAPER + (255,))
    frame.paste(img, (0, 0))
    d = ImageDraw.Draw(frame)
    d.line([(0, CH), (CW, CH)], fill=RULE + (255,), width=3 * S)

    f_year = ImageFont.truetype(CINZEL, int(266 * S))
    f_kick = ImageFont.truetype(MONT_SB, int(28 * S))
    f_lab = ImageFont.truetype(CINZEL, int(29 * S))
    f_state = ImageFont.truetype(MONT_SB, int(22 * S))
    f_cap = ImageFont.truetype(MONT_SB, int(41 * S))
    f_sm = ImageFont.truetype(MONT_M, int(15 * S))

    softened_text(frame, (70 * S, 112 * S), str(y), f_year, CREAM + (255,), tracking=1 * S,
                  halo=None, hw=0, shadow=(6 * S, 8 * S, (22, 32, 38, 125), 9 * S))
    tracked_text(d, (76 * S, 398 * S), cut["kicker"], f_kick, CREAM + (240,), tracking=6.5 * S)
    yb = text_box(d, (70 * S, 112 * S), str(y), f_year, 1 * S)
    boxes["year"] = (yb[0] / S, yb[1] / S, yb[2] / S,
                     (112 * S + f_year.getbbox("1795")[3]) / S)   # ink height, not line box
    boxes["kicker"] = tuple(v / S for v in text_box(d, (76 * S, 398 * S), cut["kicker"], f_kick, 6.5 * S))
    d.line([(78 * S, 448 * S), (188 * S, 448 * S)], fill=CREAM + (175,), width=3 * S)

    for lab in cut["labels"]:
        name, lon, lat, kind = lab[:4]
        dx, dy = (lab[4], lab[5]) if len(lab) > 5 else (15, -2)
        align = lab[6] if len(lab) > 6 else "la"
        x, yy = CAM.px(lon, lat)
        if kind == "city":
            softened_text(frame, (x + dx * S, yy + dy * S), name, f_lab, INK + (255,),
                          tracking=2.5 * S, halo=(246, 240, 228, 220), hw=5 * S, anchor=align)
            boxes["label:" + name] = tuple(
                v / S for v in text_box(d, (x + dx * S, yy + dy * S), name, f_lab, 2.5 * S, align))
        else:
            softened_text(frame, (x + dx * S, yy + dy * S), name, f_state, INK_SOFT + (255,),
                          tracking=4.5 * S, halo=(246, 240, 228, 200), hw=5 * S, anchor=align)
            boxes["label:" + name] = tuple(
                v / S for v in text_box(d, (x + dx * S, yy + dy * S), name, f_state, 4.5 * S, align))

    tracked_text(d, (CW / 2, CH + 58 * S), cut["cap"], f_cap, INK + (255,),
                 tracking=0.3 * S, anchor="ma")
    boxes["caption"] = tuple(v / S for v in text_box(d, (CW / 2, CH + 58 * S), cut["cap"], f_cap,
                                                     0.3 * S, "ma"))

    km = 200
    x0, y0 = 74 * S, CH + 196 * S
    x1 = x0 + km / (111.32 * math.cos(math.radians(51.5))) / CAM.x_span * CW
    d.line([(x0, y0), (x1, y0)], fill=INK_SOFT + (230,), width=3 * S)
    for xx in (x0, x1):
        d.line([(xx, y0 - 7 * S), (xx, y0 + 7 * S)], fill=INK_SOFT + (230,), width=3 * S)
    tracked_text(d, (x0, y0 - 29 * S), "200 KM", f_sm, INK_SOFT + (210,), tracking=1.4 * S)
    tracked_text(d, (CW - 74 * S, CH + 200 * S), cut["srcnote"],
                 f_sm, INK_SOFT + (175,), tracking=0.9 * S, anchor="ra")

    boxes["source"] = tuple(v / S for v in text_box(d, (CW - 74 * S, CH + 200 * S), cut["srcnote"],
                                                    f_sm, 0.9 * S, "ra"))
    boxes["scale"] = (74, (CH + 160 * S) / S, x1 / S, (CH + 206 * S) / S)
    boxes["platerow"] = (0, 0, W, MAP_H)
    RECORD[cut["year"]] = boxes
    return frame.convert("RGB").resize((W, geo.H_PX), Image.LANCZOS)


# ---------------------------------------------------------------- sheet
SHEET_PAD = 46
GUT = 26
NOTE_H = 78


def build_sheet(cells):
    cols, rows = 2, 2
    sw = SHEET_PAD * 2 + cols * W + GUT
    head = 236
    sh = head + rows * (geo.H_PX + NOTE_H) + GUT + SHEET_PAD
    sheet = Image.new("RGB", (sw, sh), (19, 16, 13))
    d = ImageDraw.Draw(sheet)
    f_t = ImageFont.truetype(KR, 46)
    f_s = ImageFont.truetype(KR, 23)
    f_tag = ImageFont.truetype(MONT_SB, 20)
    f_note = ImageFont.truetype(KR, 22)
    f_num = ImageFont.truetype(MONT_B, 19)

    d.text((SHEET_PAD, 52), "FlipCut — 고정 카메라 · 폴란드 국경 타임랩스 (4컷 시안)", font=f_t,
           fill=(247, 242, 231))
    d.text((SHEET_PAD, 116),
           "카메라 1대 고정 · 메르카토르 · 경도 13.0–29.0°E / 위도 59.0–"
           f"{CAM.lat_bottom():.1f}°N · 4컷 판 픽셀 델타 0 · 컷당 지명 3개 · 자막 y 0.885H 고정",
           font=f_s, fill=(168, 156, 138))
    d.text((SHEET_PAD, 158),
           "BORDERS: CShapes 2.0 (1921·1939·1945) · historical-basemaps (1800) · NATURAL EARTH 10M · "
           "28 Sep 1939 treaty map · 1080×1920 실프레임",
           font=f_s, fill=(126, 116, 101))

    for i, (cut, im) in enumerate(cells):
        col, row = i % cols, i // cols
        x = SHEET_PAD + col * (W + GUT)
        y = head + row * (geo.H_PX + NOTE_H + GUT)
        sheet.paste(im, (x, y))
        d = ImageDraw.Draw(sheet)
        d.text((x, y + geo.H_PX + 22), f"{i + 1:02d}", font=f_num, fill=(198, 158, 96))
        d.text((x + 40, y + geo.H_PX + 20), cut["note"], font=f_note, fill=(190, 178, 159))
    out = Path("/workspace/downloads/flipcut_timelapse_concepts.png")
    sheet.save(out, optimize=True)
    print(out, sheet.size, round(out.stat().st_size / 1e6, 2), "MB")
    return out


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    out = Path("/workspace/work/timelapse/out")
    out.mkdir(exist_ok=True)
    w = world()
    cells = []
    idx = range(4) if which == "all" else [int(which)]
    for i in idx:
        im = cell(CUTS[i], w)
        p = out / f"cut_{i}_{CUTS[i]['year']}.png"
        im.save(p)
        print(p)
        cells.append((CUTS[i], im))
    if which == "sheet" or which == "all":
        build_sheet(cells)


if __name__ == "__main__":
    main()
