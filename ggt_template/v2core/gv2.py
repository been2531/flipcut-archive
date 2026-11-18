"""v2 AUDIO_FIRST renderer for the GeoGlobeTales UK replication test.

Reuses the archive's verified projection/basemap/font/text_sprite primitives
(flipcut-archive/ggt_template/modules/core.py) and adds the five v2 modules:

  camera   exp-out glides, whip 0.15-0.6 s, punch keys, 0.02-0.07 H/s hold drift
  plate    satellite / inverted / pastel / flash states over the measured grade
  layers   wordmark dive, leader labels, hex badges, region fills, capitals,
           display serif words, big numerals, flag cards, props, quote, blast
  typo     caption band y=71.4 %H, cap 2.42 %H (measured from the reference)
  qc       11 gates in qc_v2.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
ARCH = ROOT.parent                     # ggt_template/ (this file lives in v2core/)
sys.path.insert(0, str(ARCH))

import modules.core as core  # noqa: E402
import paths as apaths  # noqa: E402  (ggt_template/paths.py)
import camera_burst  # noqa: E402  (the burst+creep camera grammar)

W, H = core.W, core.H
MERC_PX = 8192
SRC_PX = 4096
CACHE = ROOT / "cache"
CACHE.mkdir(exist_ok=True)
_MERC = None
# Cam captures Xc/Yc/k from MERC_SIZE at construction: pin it before any Cam.
core.MERC_SIZE.set(MERC_PX)

CAPTION_Y = 0.714 * H
CAPTION_FS = 64          # cap 46 px = 2.42 %H at 1080 (measured)
WHITE = (255, 255, 255)


# ---------------------------------------------------------------- projection
def merc():
    global _MERC
    if _MERC is None:
        core.MERC_SIZE.set(SRC_PX)
        base = core.build_mercator(cache=str(CACHE / "merc_4096.jpg"), size=SRC_PX)
        # The only PD source on this box is a 4096 px equirect plate; the test
        # renders at ~110 px/deg, so upscale once with LANCZOS and unsharp
        # instead of letting crop_basemap's BILINEAR do it per frame.
        big = base.resize((MERC_PX, MERC_PX), Image.LANCZOS)
        big = big.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=2))
        _MERC = big
        core.MERC_SIZE.set(MERC_PX)   # building the source plate reset it to SRC_PX
    return _MERC


# The reference's map is not an isotropic mercator: measured against its own
# stills the same frame holds ~1.4x more longitude than a 9:16 kx=ky cut of the
# same vertical field (a 3D globe seen slightly from above foreshortens the
# ground). `XS` is that ratio for the current episode; 1.0 is a plain mercator,
# which is what the UK episode was built on.
XS = 1.0
# Independent vertical scale and a screen-y shift. 1.0 / 0 is a plain mercator.
# A shot-matched episode sets these per beat (see Camera.at).
YS = 1.0
Y_OFF = 0.0


def Cam(lon, lat, hd, rot=0.0):
    core.MERC_SIZE.set(MERC_PX)
    # 0.008°, not 0.4°: a border short dives onto an island a few hundred
    # metres across (Märket). The UK episode never authors an hd under 6°,
    # so the lower floor does not move any of its frames.
    c = core.Cam(lon, lat, max(0.008, float(hd)), rot=rot)
    c.kx = c.k * XS
    c.ky = c.k * YS
    if Y_OFF:
        c.Yc += float(Y_OFF) * c.ky
    return c


# ---------------------------------------------------------------- camera
#
# v3 was one global PCHIP through every authored key. Smooth, but it was not the
# reference's grammar: 66 moves on the 83 s episode (the reference fires 35), no
# frame ever still, and an 11x zoom range against the reference's 3-4x. The
# reference sits still and then finishes a move in 0.6-0.8 s.
#
# v4 (camera_burst.py) keeps the authored compositions, drops the spline, and
# plays the reference's grammar instead: a **burst** of 0.40-1.20 s per move,
# shaped like the measured cumulative profile (1/3 of the travel in the first
# 20 %, 88 % by 80 %), that hands its residual speed to a **creep** finishing the
# trip inside the hold. Geometry branches into four modes (reframe / pan /
# zoom_in / zoom_out) whose only difference is distance and burst length. hd is
# compressed into the reference's 6.5-26° (4x) range, and there is no roll and no
# regular breathing (the reference has neither).


class Camera(camera_burst.Camera):
    """Burst-and-creep camera bound to this renderer's projection."""

    def __init__(self, story, tl):
        # `story["cam_range"]` (a pair of degrees, or "authored") lets an episode
        # carry the reference's own zoom regime; without it the UK 6.5-26° rule
        # still applies, so the 83 s episode is unchanged.
        self._story = story
        self._tl = tl
        import plate as _plate

        def _covers(lon, lat, hd):
            try:
                c = Cam(float(lon), float(lat), float(hd))
                return _plate.pad_frac(c) <= 1e-6
            except Exception:                                     # noqa: BLE001
                return True

        super().__init__(camera_burst.comps_from_story(story, tl, story.get("cam_range")),
                         Cam, total=tl["total"], policy=story.get("cam_policy"))
        # A frame-matched episode turns the operator drift off. A few degrees
        # of wander at a wide field moves a continent off the reference still.
        # It keeps the micro drift: a frozen hold is a defect of its own, and
        # 0.02 H/s is 20 px/s at hd 8 -- alive, but far inside the framing
        # tolerance the reference stills are matched at.
        if story.get("cam_drift") is False:
            self.DRIFT = camera_burst.DRIFT_MICRO

    def _axes(self, t):
        """Per-beat horizontal scale, vertical scale and screen-y shift."""
        ys, yoff, xs = 1.0, 0.0, XS
        beats = (self._story or {}).get("beats") or []
        tlbeats = (self._tl or {}).get("beats") or []
        for sb, tb in zip(beats, tlbeats):
            if tb["t0"] - 0.02 <= t <= tb["t1"] + 0.02:
                cam = sb.get("cam") or {}
                ys = float(cam.get("ys") or 1.0)
                yoff = float(cam.get("y_off") or 0.0)
                if cam.get("xs") is not None:
                    xs = float(cam["xs"])
                break
        return ys, yoff, xs

    def at(self, t):
        global YS, Y_OFF, XS
        YS, Y_OFF, XS = self._axes(t)
        return super().at(t)


def build_camera(story, tl):
    global XS
    XS = float(((story.get("projection") or {}).get("xs")) or 1.0)
    return Camera(story, tl)


# ---------------------------------------------------------------- geo rings
_REG_CACHE = {}
REGION_ADM1 = {
    "England": ["England"],
    "Scotland": ["Scotland"],
    "Wales": ["Wales"],
    "Northern Ireland": ["Northern Ireland"],
}
# resolved through paths.py (GGT_NE_DIR / GGT_NE_ADM1, data/ne*, research/ne/*); tools/fetch_ne.py fills a fresh clone
NE_ADM1 = str(apaths.ne_adm1_shp())
NE_ADM0 = str(apaths.ne_shp())


def _rings_from_shp(path, want, field, tol=0.01):
    import shapefile
    from shapely.geometry import shape
    out = []
    r = shapefile.Reader(path)
    fields = [f[0] for f in r.fields[1:]]
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        key = None
        for w in want:
            if str(d.get(field) or "").strip().lower() == w.lower() or \
               str(d.get("NAME") or "").strip().lower() == w.lower():
                key = w
        if not key:
            continue
        g = shape(shp.__geo_interface__).simplify(tol, preserve_topology=True)
        geoms = list(getattr(g, "geoms", [g]))
        for gg in geoms:
            if gg.is_empty:
                continue
            try:
                out.append([(float(x), float(y)) for x, y in gg.exterior.coords])
            except Exception:
                pass
    return out


def _nation_rings(nation, tol=0.02):
    """Union of Natural Earth 10m admin-1 features whose GEONUNIT is `nation`.

    NE admin-1 splits the UK at county level, so England/Scotland/Wales/Northern
    Ireland are the union of that nation's features (public domain 10m).
    """
    import shapefile
    from shapely.geometry import shape
    from shapely.ops import unary_union
    r = shapefile.Reader(NE_ADM1)
    fields = [f[0] for f in r.fields[1:]]
    geoms = []
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        if str(d.get("geonunit") or "").strip().lower() != nation.lower():
            continue
        geoms.append(shape(shp.__geo_interface__))
    if not geoms:
        return []
    g = unary_union(geoms)
    g = g.buffer(0.004).buffer(-0.004)      # close county-border slivers
    g = g.simplify(tol, preserve_topology=True)
    out = []
    for gg in getattr(g, "geoms", [g]):
        if gg.is_empty or gg.area < 0.010:    # drop islets/slivers the frame cannot use
            continue
        try:
            ring = [(float(x), float(y)) for x, y in gg.exterior.coords]
        except Exception:
            continue
        if len(ring) >= 8:
            out.append(ring)
    return out


def _adm1_rings(country, prov, tol=0.02):
    """Union of Natural Earth 10m admin-1 features of one province in one country.

    The Darien Gap is a *sub-national* place (Panama's Darién province plus the
    Colombian side of the border), so admin-0 cannot express it. This is the same
    10m public-domain source the admin-0 fills use, selected by country + name.
    """
    import shapefile
    from shapely.geometry import shape
    from shapely.ops import unary_union
    r = shapefile.Reader(NE_ADM1)
    fields = [f[0] for f in r.fields[1:]]
    geoms = []
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = {k.lower(): v for k, v in zip(fields, rec)}
        if str(d.get("admin") or "").strip().lower() != country.strip().lower():
            continue
        nm = str(d.get("name") or d.get("name_en") or "").strip().lower()
        if nm != prov.strip().lower():
            continue
        geoms.append(shape(shp.__geo_interface__))
    if not geoms:
        return []
    g = unary_union(geoms).buffer(0.002).buffer(-0.002)
    g = g.simplify(tol, preserve_topology=True)
    out = []
    for gg in getattr(g, "geoms", [g]):
        if gg.is_empty or gg.area < 0.002:
            continue
        try:
            ring = [(float(x), float(y)) for x, y in gg.exterior.coords]
        except Exception:                                         # noqa: BLE001
            continue
        if len(ring) >= 8:
            out.append(ring)
    return out


def _hi_rings(name):
    """A committed higher-res ring, when Natural Earth 10m clips the country.

    `data/hi_rings.json` is checked before the on-disk cache, because that
    cache was written from the coarse shapefile and would otherwise win.
    """
    p = Path(__file__).resolve().parents[1] / "data" / "hi_rings.json"
    if not p.is_file():
        return None
    try:
        doc = json.loads(p.read_text())
    except Exception:                                          # noqa: BLE001
        return None
    raw = doc.get(name)
    if not raw:
        return None
    return [[(float(x), float(y)) for x, y in ring] for ring in raw]
# Hundred Years' War, about 1429. English-held France was the north coast
# (Normandy, Picardy, Calais), the Paris basin, Maine, and Guyenne on the
# Atlantic. These are Natural Earth 10m admin-1 departments, unioned. The
# complement is the rest of metropolitan France. No hand-drawn rings.
ENGLISH_FRANCE_1429 = (
    "Manche", "Calvados", "Orne", "Eure", "Seine-Maritime",
    "Nord", "Pas-de-Calais", "Somme", "Oise", "Aisne",
    "Paris", "Hauts-de-Seine", "Seine-Saint-Denis", "Val-de-Marne",
    "Val-d'Oise", "Yvelines", "Essonne", "Seine-et-Marne", "Seien-et-Marne",
    "Eure-et-Loir",
    "Sarthe", "Mayenne", "Maine-et-Loire",
    "Vienne", "Deux-Sèvres", "Charente", "Charente-Maritime", "Vendée",
    "Gironde", "Dordogne", "Lot-et-Garonne", "Landes", "Pyrénées-Atlantiques",
    "Gers", "Lot",
)
BURGUNDY_DEPTS = ("Côte-d'Or", "Saône-et-Loire", "Yonne", "Nièvre")
PROVINCE_UNIONS = {
    "English France 1429": ("France", ENGLISH_FRANCE_1429, False),
    "French France 1429": ("France", ENGLISH_FRANCE_1429, True),
    "Burgundy": ("France", BURGUNDY_DEPTS, False),
}


def _adm1_union(country, names, exclude=False, tol=0.018):
    """Union of Natural Earth 10m admin-1 departments in one country.

    `exclude` keeps every metropolitan department that is not in `names`.
    Overseas departments are left out. The rings are the real coastlines.
    """
    import shapefile
    from shapely.geometry import shape
    from shapely.ops import unary_union
    want = {n.strip().lower() for n in names}
    r = shapefile.Reader(NE_ADM1)
    fields = [f[0] for f in r.fields[1:]]
    geoms = []
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = {k.lower(): v for k, v in zip(fields, rec)}
        if str(d.get("admin") or "").strip().lower() != country.strip().lower():
            continue
        if "overseas" in str(d.get("type_en") or "").lower():
            continue
        nm = str(d.get("name") or "").strip().lower()
        hit = nm in want
        if exclude and hit:
            continue
        if not exclude and not hit:
            continue
        geoms.append(shape(shp.__geo_interface__))
    if not geoms:
        return []
    g = unary_union(geoms).buffer(0.004).buffer(-0.004)
    g = g.simplify(tol, preserve_topology=True)
    out = []
    for gg in getattr(g, "geoms", [g]):
        if gg.is_empty or gg.area < 0.02:
            continue
        try:
            ring = [(float(x), float(y)) for x, y in gg.exterior.coords]
        except Exception:                                         # noqa: BLE001
            continue
        if len(ring) >= 8:
            out.append(ring)
    return out


def region_rings(name):
    # An inline ring set is allowed (a hand-authored corridor the atlas has no
    # polygon for); it is used as-is and never cached.
    if isinstance(name, (list, tuple)):
        return [[(float(x), float(y)) for x, y in ring] for ring in name]
    hi = _hi_rings(name)
    if hi:
        return hi
    if name in _REG_CACHE:
        return _REG_CACHE[name]
    cache = CACHE / "regions.json"
    doc = json.loads(cache.read_text()) if cache.is_file() else {}
    if name in doc:
        rings = [[(float(x), float(y)) for x, y in ring] for ring in doc[name]]
        _REG_CACHE[name] = rings
        return rings
    if name in PROVINCE_UNIONS:
        country, names, exclude = PROVINCE_UNIONS[name]
        rings = _adm1_union(country, names, exclude)
    elif "|" in name:
        country, prov = name.split("|", 1)
        rings = _adm1_rings(country, prov)
    elif name in REGION_ADM1:
        rings = _nation_rings(name)
    elif name == "Ireland":
        rings = _rings_from_shp(NE_ADM0, ["Ireland"], "ADMIN", tol=0.01)
    elif name == "United Kingdom":
        rings = _rings_from_shp(NE_ADM0, ["United Kingdom"], "ADMIN", tol=0.012)
    elif name == "North America":
        # REF t=03.40 s: the whole northern landmass floods light blue, not one
        # country. Natural Earth admin-0 is the source for all of it.
        rings = _rings_from_shp(NE_ADM0, ["Canada", "United States of America", "Mexico",
                                          "Guatemala", "Belize", "Honduras", "El Salvador",
                                          "Nicaragua", "Costa Rica", "Panama",
                                          "Greenland"], "ADMIN", tol=0.02)
    elif name == "South America":
        rings = _rings_from_shp(NE_ADM0, ["Colombia", "Venezuela", "Guyana", "Suriname",
                                          "Ecuador", "Peru", "Brazil", "Bolivia", "Chile",
                                          "Argentina", "Paraguay", "Uruguay"], "ADMIN", tol=0.02)
    else:
        rings = _rings_from_shp(NE_ADM0, [name], "ADMIN", tol=0.015)
    _REG_CACHE[name] = rings
    doc[name] = rings
    cache.write_text(json.dumps(doc))
    return rings


def project_ring(cam, ring):
    return [cam(x, y) for x, y in ring]


# ---------------------------------------------------------------- art helpers
_FACES = {
    "playfair_black": apaths.face_path("playfair_black"),
    "playfair_bold": apaths.face_path("playfair_bold"),
    "playfair_italic_black": apaths.face_path("playfair_italic_black"),
    "cormorant_semibold": apaths.face_path("cormorant_semibold"),
    "cinzel_bold": apaths.face_path("cinzel_bold"),
    "montserrat_black": apaths.face_path("montserrat_black") or "/workspace/research/fonts/Montserrat-Black.ttf",
    "montserrat_bold": apaths.face_path("montserrat_bold") or "/workspace/research/fonts/Montserrat-Bold.ttf",
    "montserrat_semibold": apaths.face_path("montserrat_semibold") or "/workspace/research/fonts/Montserrat-SemiBold.ttf",
    "montserrat_medium": apaths.face_path("montserrat_medium") or "/workspace/research/fonts/Montserrat-Medium.ttf",
    "archivo_black": apaths.face_path("archivo_black") or "/workspace/research/fonts/ArchivoBlack-Regular.ttf",
}


def face(name):
    p = _FACES.get(name) or apaths.face_path("playfair_black")
    return p


_FONT_CACHE = {}
_FONT_MAX = 96


def _font_px(face_name, px):
    key = (face_name, int(px))
    f = _FONT_CACHE.get(key)
    if f is None:
        f = ImageFont.truetype(face(face_name), int(px))
        if len(_FONT_CACHE) > _FONT_MAX:
            _FONT_CACHE.clear()
        _FONT_CACHE[key] = f
    return f


def _vgrad(w, h, top, bot):
    """Vertical gradient the height of a sprite (used as a text fill).

    Built as a 1 px column and stretched: a wordmark sprite can be 12 000 px
    wide, and materialising an (h x w x 3) float array for it was a 700 MB
    allocation per glyph run.
    """
    h = max(1, h)
    g = np.linspace(0.0, 1.0, h)[:, None]
    arr = np.array(top, float)[None, :] * (1 - g) + np.array(bot, float)[None, :] * g
    strip = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8).reshape(h, 1, 3)).convert("RGBA")
    return strip.resize((max(1, w), h), Image.NEAREST)


def text_sprite(text, fs, col=WHITE, face_name="montserrat_black", stroke=0,
                shadow=None, tracking=0.0, grad=None, ss=2):
    """Type set by hand: optical tracking, gradient fill, layered shadow.

    The archive primitive drew the whole string into one canvas with a single
    blur, which read flat at caption size and muddy at wordmark size. This one
    (1) supersamples 2x and downsamples with LANCZOS so the stems and the
    stroke get real grey edges, (2) places glyphs one by one so the tracking is
    a design value (-0.02 em on the serif display words, +0.01 em on captions)
    instead of whatever the font's default spacing happens to be, (3) stacks two
    shadows — a tight dark one that keeps the silhouette crisp on bright land,
    and a wide soft one that lifts it off the satellite plate — and (4) fills
    with a vertical gradient so the type carries light instead of one flat tone.
    """
    text = str(text)
    if not text:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0))
    fs = max(6, int(round(fs)))
    sh_list = []
    if shadow:
        sh_list = [shadow] if isinstance(shadow, dict) else list(shadow)
    shadows = []
    for sh in sh_list:
        shadows.append(dict(dx=int(sh.get("dx", 0)), dy=int(sh.get("dy", 4)),
                            blur=float(sh.get("blur", 4)),
                            col=tuple(sh.get("col", (0, 0, 0))),
                            alpha=int(sh.get("alpha", 190))))
    stroke_px = int(round(stroke)) if stroke else 0
    pad = stroke_px + 4
    for sh in shadows:
        pad = max(pad, stroke_px + 4 + int(abs(sh["dx"]) + abs(sh["dy"]) + sh["blur"] * 2))
    # supersample only while the result stays a sane size
    S = ss if (fs * len(text) * 4 < 900_000 and fs >= 18) else 1
    f = _font_px(face_name, fs * S)
    asc, desc = f.getmetrics()
    tr = float(tracking) * fs * S
    chars = list(text)
    adv = [f.getlength(ch) for ch in chars]
    tw = sum(adv) + tr * max(0, len(chars) - 1)
    wpx = int(math.ceil(tw)) + 2 * (pad + stroke_px) * S
    hpx = asc + desc + 2 * (pad + stroke_px) * S
    im = Image.new("RGBA", (max(1, wpx), max(1, hpx)), (0, 0, 0, 0))
    # 그림자/외곽선이 차지하는 여백. 충돌·폴리곤 내부 판정은 글자 잉크만 봐야
    # 한다 — 이 여백까지 박스로 치면 웨일스 라벨이 잉글랜드 라벨과 겹친 것으로
    # 판정돼 계속 밀려난다.
    im._pad = pad + stroke_px
    ox = (pad + stroke_px) * S
    oy = (pad + stroke_px) * S

    def _draw(draw, fill, sw=0, sfill=None):
        x = ox
        for ch, a in zip(chars, adv):
            draw.text((x, oy), ch, font=f, fill=fill, stroke_width=sw,
                      stroke_fill=sfill if sfill is not None else fill)
            x += a + tr

    # 1. shadows, wide to tight so the tight one stays on top
    for sh in sorted(shadows, key=lambda s: -s["blur"]):
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        scol = sh["col"] + (sh["alpha"],)
        _draw(d, scol, sw=S * max(1, stroke_px // 2), sfill=scol)
        if sh["blur"] > 0.5:
            lay = lay.filter(ImageFilter.GaussianBlur(sh["blur"] * S))
        im.alpha_composite(lay, (int(sh["dx"] * S), int(sh["dy"] * S)))
    # 2. outline (dark) then the fill on top of it
    if stroke_px:
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        _draw(ImageDraw.Draw(lay), (9, 12, 16, 255), sw=stroke_px * S)
        im.alpha_composite(lay)
    if grad:
        mask = Image.new("L", im.size, 0)
        _draw(ImageDraw.Draw(mask), 255)
        fill_im = _vgrad(im.width, im.height, tuple(grad[0]), tuple(grad[1]))
        fill_im.putalpha(mask)
        im.alpha_composite(fill_im)
    else:
        lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
        _draw(ImageDraw.Draw(lay), tuple(col) + (255,))
        im.alpha_composite(lay)
    # 3. bevel: a 1-px light line along the top edge of the glyphs
    a = np.asarray(im.getchannel("A"))
    if a.size and a.max() > 8:
        shift = max(1, int(round(2 * S)))
        edge = np.zeros_like(a)
        edge[shift:, :] = np.clip(a[:-shift, :].astype(np.int16) - a[shift:, :].astype(np.int16), 0, 255)
        edge = (edge * 0.55).astype(np.uint8)
        hi = Image.new("RGBA", im.size, (255, 255, 255, 0))
        hi.putalpha(Image.fromarray(edge))
        im.alpha_composite(hi)
    pad_out = pad + stroke_px
    if S > 1:
        im = im.resize((max(1, im.width // S), max(1, im.height // S)), Image.LANCZOS)
    im._pad = pad_out          # 잉크 밖 그림자 여백(px). 충돌 판정에서 뺀다.
    return im


def paste(fr, spr, x, y, al=1.0, sc=1.0):
    """Center-paste a sprite at a sub-pixel position.

    core.paste passes a possibly negative destination to alpha_composite, which
    PIL rejects, so a 4383 px wordmark never landed. Crop to the visible part.

    The v2 version rounded the destination to whole pixels. Every label is
    anchored to the map, so at a slow drift (2 px/frame) that rounding made a
    label step, hold, step, hold — and at a clamp on the frame edge it read as
    jitter. The fractional part is now carried by a bilinear shift on a 1 px
    padded copy of the sprite, so the type moves by the same sub-pixel amount the
    coastline under it does.
    """
    if spr is None:
        return
    s = spr
    if abs(sc - 1) > 0.01:
        s = spr.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))), Image.BILINEAR)
    if al < 0.999:
        s = s.copy()
        s.putalpha(s.getchannel("A").point(lambda v: int(v * al)))
    px = x - s.width / 2.0
    py = y - s.height / 2.0
    ix, iy = math.floor(px), math.floor(py)
    fx, fy = px - ix, py - iy
    if fx > 0.02 or fy > 0.02:
        s = s.transform((s.width + 2, s.height + 2), Image.AFFINE,
                        (1, 0, -(1 + fx), 0, 1, -(1 + fy)), resample=Image.BILINEAR)
        px, py = ix - 1, iy - 1
    else:
        px, py = ix, iy
    px, py = int(px), int(py)
    cx0, cy0 = max(0, -px), max(0, -py)
    cx1, cy1 = min(s.width, W - px), min(s.height, H - py)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    if (cx0, cy0, cx1, cy1) != (0, 0, s.width, s.height):
        s = s.crop((cx0, cy0, cx1, cy1))
    fr.alpha_composite(s, (px + cx0, py + cy0))


def _hex_points(cx, cy, r, flat=True):
    pts = []
    for i in range(6):
        a = math.radians(60 * i + (0 if flat else 30))
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def badge_sprite(size_w, col, glyph, glyph_scale=0.52):
    """Hexagon badge: drop shadow, colour glow, domed body, rim, 1 px highlight.

    Drawn at 3x and downsampled, so the six edges are clean instead of the
    stair-stepped polygon a 1x PIL fill left at 216 px. Depth is built the way
    the reference does it: a soft shadow under the hex, a colour glow bleeding
    past the rim, a body that darkens toward the edge (so the face reads domed),
    a white rim, and a single 1 px light line just inside it on the lit side.
    """
    w = int(W * size_w)
    S = 3 if w <= 260 else 2
    r = w / 2.0 * S
    pad = int(w * 0.34) * S
    D = int(w * S + pad * 2)
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    cx = cy = D / 2
    pts = _hex_points(cx, cy, r, flat=False)
    # 1. drop shadow
    sh = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    ImageDraw.Draw(sh).polygon([(x + w * S * 0.02, y + w * S * 0.055) for x, y in pts],
                               fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(w * S * 0.055)))
    # 2. colour glow — the reference badge bleeds its own colour well past the
    #    rim (REF t=03.80s), in two soft rings: a wide halo and a tighter bloom.
    glow = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    ImageDraw.Draw(glow).polygon(pts, fill=tuple(col) + (92,))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(w * S * 0.17)))
    tight = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    ImageDraw.Draw(tight).polygon(pts, fill=tuple(col) + (104,))
    im.alpha_composite(tight.filter(ImageFilter.GaussianBlur(w * S * 0.065)))
    # 3. domed body (radial gradient clipped by the hex)
    mask = Image.new("L", (D, D), 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    yy, xx = np.mgrid[0:D, 0:D].astype(np.float32)
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(1.0, r)
    g = np.clip(1.14 - 0.36 * dist ** 2, 0.66, 1.14)
    body = np.zeros((D, D, 3), np.uint8)
    for c in range(3):
        body[:, :, c] = np.clip(col[c] * g, 0, 255)
    body_im = Image.fromarray(body).convert("RGBA")
    body_im.putalpha(mask.point(lambda v: int(v * 0.95)))
    im.alpha_composite(body_im)
    # 4. bevel: shade the bottom-right rim, lift the top-left
    d = ImageDraw.Draw(im)
    rw = max(2, int(w * S * 0.016))
    d.line([(pts[3][0], pts[3][1]), (pts[4][0], pts[4][1]), (pts[5][0], pts[5][1])],
           fill=(0, 0, 0, 62), width=int(rw * 1.6), joint="curve")
    # 5. rim
    d.line(pts + [pts[0]], fill=(255, 255, 255, 214), width=rw, joint="curve")
    # 6. one 1 px light line inside the rim on the lit (top-left) arcs
    k = (r - rw * 1.25) / r
    ins = [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]
    d.line([ins[0], ins[1], ins[2]], fill=(255, 255, 255, 92),
           width=max(1, int(w * S * 0.006)), joint="curve")
    if glyph is not None:
        gsp = glyph(size=int(w * S * glyph_scale))
        if gsp is not None:
            gx = int(cx - gsp.width / 2)
            gy = int(cy - gsp.height / 2)
            gsh = Image.new("RGBA", gsp.size, (0, 0, 0, 0))
            gsh.paste((0, 0, 0, 105), (0, 0), gsp.getchannel("A"))
            gsh = gsh.filter(ImageFilter.GaussianBlur(max(1, w * S * 0.012)))
            im.alpha_composite(gsh, (gx + max(1, int(w * S * 0.012)), gy + max(1, int(w * S * 0.022))))
            im.alpha_composite(gsp, (gx, gy))
    return im.resize((max(1, D // S), max(1, D // S)), Image.LANCZOS)


def glyph_crown(size):
    return _icon_white("crown", size)


def glyph_passport(size):
    im = Image.new("RGBA", (size, int(size * 0.78)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w, h = im.size
    d.rounded_rectangle([2, 2, w - 2, h - 2], radius=int(w * 0.09),
                        outline=(255, 255, 255, 255), width=max(4, int(size * 0.075)))
    # spine
    d.line([(w * 0.18, h * 0.16), (w * 0.18, h * 0.84)], fill=(255, 255, 255, 240),
           width=max(3, int(size * 0.035)))
    # globe mark on the cover
    r = w * 0.20
    cx, cy = w * 0.56, h * 0.50
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, 255),
              width=max(3, int(size * 0.05)))
    d.ellipse([cx - r * 0.45, cy - r, cx + r * 0.45, cy + r],
              outline=(255, 255, 255, 230), width=max(2, int(size * 0.032)))
    d.line([(cx - r, cy), (cx + r, cy)], fill=(255, 255, 255, 230), width=max(2, int(size * 0.032)))
    return im


def glyph_guard(size):
    """Guardsman glyph — the archive's own soldier silhouette (readable at 40 px).

    Hand-drawn hat/head/shoulder blocks read as a lamp at badge size; this is the
    repo asset (assets/icons/silhouette/soldier_white.png) the template already
    ships for its guard beat.
    """
    im = _icon_white("soldier", size)
    if im is None:
        return None
    return im


def glyph_swords(size):
    """One heraldic sword, as the reference draws it over Scotland at 31 s.

    The two crossed swords this used to draw read as a pinwheel at 1080: at a
    14 % frame height each blade was 8 px wide. One sword with a tapered blade,
    a cross guard, a grip and a pommel reads as a sword at any size.
    """
    S = int(size) * 2
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = S * 0.5, S * 0.5
    ang = math.radians(38)
    ux, uy = math.sin(ang), -math.cos(ang)
    px, py = math.cos(ang), math.sin(ang)
    white = (243, 238, 229, 255)
    L = S * 0.46
    G = S * 0.13                       # grip length behind the guard
    off = (L - G) / 2.0                # keep the whole sword centred
    h0 = (cx - ux * off, cy - uy * off)
    tip = (h0[0] + ux * L, h0[1] + uy * L)
    w0 = S * 0.042
    a1 = (h0[0] + px * w0, h0[1] + py * w0)
    a2 = (h0[0] - px * w0, h0[1] - py * w0)
    b1 = (tip[0] + px * w0 * 0.16, tip[1] + py * w0 * 0.16)
    b2 = (tip[0] - px * w0 * 0.16, tip[1] - py * w0 * 0.16)
    d.polygon([h0, a1, b1, tip, b2, a2], fill=white)
    # fuller: a thin dark line down the middle so the blade is not a white slab
    d.line([h0, (tip[0] - ux * S * 0.03, tip[1] - uy * S * 0.03)],
           fill=(150, 146, 138, 120), width=max(2, int(S * 0.010)))
    # cross guard
    gx = S * 0.115
    d.line([(h0[0] + px * gx, h0[1] + py * gx), (h0[0] - px * gx, h0[1] - py * gx)],
           fill=white, width=max(4, int(S * 0.040)))
    for sgn in (1, -1):
        r = S * 0.017
        ex, ey = h0[0] + px * gx * sgn, h0[1] + py * gx * sgn
        d.ellipse([ex - r, ey - r, ex + r, ey + r], fill=white)
    # grip + pommel
    h1 = (h0[0] - ux * G, h0[1] - uy * G)
    d.line([h0, h1], fill=white, width=max(4, int(S * 0.032)))
    r = S * 0.028
    d.ellipse([h1[0] - r, h1[1] - r, h1[0] + r, h1[1] + r], fill=white)
    return im.resize((int(size), int(size)), Image.LANCZOS)


def _icon_white(name, size):
    p = None
    for cand in (ARCH / "assets" / "icons" / "fluent_color" / f"{name}.png",
                 ARCH / "assets" / "icons" / "system" / f"{name}.png",
                 ARCH / "assets" / "icons" / "silhouette" / f"{name}_white.png"):
        if cand.is_file():
            p = cand
            break
    if p is None:
        return None
    im = Image.open(p).convert("RGBA")
    a = im.getchannel("A")
    if a.getextrema()[0] > 200:          # opaque icon: treat dark pixels as empty
        g = im.convert("L")
        a = g.point(lambda v: 255 if v < 128 else 0)
    im = Image.merge("RGBA", (Image.new("L", im.size, 255),) * 3 + (a,))
    im.thumbnail((size, size), Image.LANCZOS)
    return im


def prop_white(name, h_px, col=WHITE):
    im = _icon_white(name, int(h_px))
    if im is None:
        return None
    if tuple(col) != WHITE:
        a = im.getchannel("A")
        im = Image.merge("RGBA", (Image.new("L", im.size, col[0]),
                                  Image.new("L", im.size, col[1]),
                                  Image.new("L", im.size, col[2]), a))
    return im


def flag_image(name, w_px):
    p = ROOT / "assets" / f"flag_{name}.png"
    if not p.is_file():
        # ISO-coded national flags live in assets/flags/<CC>.png (KR, KP, ...)
        p = ROOT.parent / "assets" / "flags" / f"{str(name).upper()}.png"
    if not p.is_file():
        # shaded flag renders (SE, FI, CY, TR, GR, ...) — not flat emoji
        p = ROOT.parent / "assets" / "flags3d" / f"{str(name).upper()}.png"
    h = int(w_px * 0.6)
    if name == "red_ensign":
        im = Image.new("RGB", (int(w_px), h), (186, 22, 40))
        jack = _union_jack(max(8, int(w_px * 0.46)), max(6, int(h * 0.54)))
        im.paste(jack, (0, 0))
        return im
    if name in ("england", "eng") and not p.is_file():
        im = Image.new("RGB", (int(w_px), h), (255, 255, 255))
        d = ImageDraw.Draw(im)
        d.rectangle([0, h * 0.38, w_px, h * 0.62], fill=(200, 16, 46))
        d.rectangle([w_px * 0.38, 0, w_px * 0.62, h], fill=(200, 16, 46))
        return im
    if name == "uk":
        return _union_jack(w_px, h)
    if name == "ireland" and not p.is_file():
        im = Image.new("RGB", (int(w_px), h), (255, 255, 255))
        d = ImageDraw.Draw(im)
        third = w_px / 3
        d.rectangle([0, 0, third, h], fill=(22, 155, 98))
        d.rectangle([2 * third, 0, w_px, h], fill=(255, 136, 62))
        return im
    if p.is_file():
        im = Image.open(p).convert("RGB").resize((int(w_px), h), Image.LANCZOS)
        return im
    im = Image.new("RGB", (int(w_px), h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    if name == "ireland":
        third = w_px / 3
        d.rectangle([0, 0, third, h], fill=(22, 155, 98))
        d.rectangle([2 * third, 0, w_px, h], fill=(255, 136, 62))
    return im


def _union_jack(w, h):
    """Union Flag drawn to spec at any size (no upscaled bitmap).

    The asset in `assets/` is a 250 px palette PNG, so at a 216 px card it was
    both soft and carrying a white fringe on the fly. This draws the 1:2 flag
    geometrically: blue field, white saltire (1/5 H), red saltires offset to the
    hoist side of each white arm (1/15 H), then the white/red cross of St George
    (1/3 H white fimbriation under 1/5 H red).
    """
    from PIL import Image as _I
    S = 4                                         # supersample for clean diagonals
    Wp, Hp = int(w * S), int(h * S)
    im = _I.new("RGB", (Wp, Hp), (1, 33, 105))
    d = ImageDraw.Draw(im)
    ww = Hp / 5.0                                 # white saltire arm
    rw = Hp / 15.0                                # red saltire arm
    diag = math.hypot(Wp, Hp)
    ux, uy = Wp / diag, -Hp / diag                # up-right diagonal direction
    nx, ny = -uy, ux                              # normal
    for sgn in (1, -1):
        cxn, cyn = Wp / 2, Hp / 2
        d.line([(cxn - ux * diag / 2, cyn - uy * diag / 2 * sgn),
                (cxn + ux * diag / 2, cyn + uy * diag / 2 * sgn)],
               fill=(255, 255, 255), width=int(ww))
    off = (ww - rw) / 2.0 * 0.95
    d.line([(Wp / 2 - ux * diag / 2 + nx * off, Hp / 2 - uy * diag / 2 + ny * off),
            (Wp / 2 + ux * diag / 2 + nx * off, Hp / 2 + uy * diag / 2 + ny * off)],
           fill=(200, 16, 46), width=int(rw))
    d.line([(Wp / 2 - ux * diag / 2 - nx * off, Hp / 2 + uy * diag / 2 - ny * off),
            (Wp / 2 + ux * diag / 2 - nx * off, Hp / 2 - uy * diag / 2 - ny * off)],
           fill=(200, 16, 46), width=int(rw))
    d.rectangle([0, Hp / 2 - Hp / 6, Wp, Hp / 2 + Hp / 6], fill=(255, 255, 255))
    d.rectangle([Wp / 2 - Hp / 6, 0, Wp / 2 + Hp / 6, Hp], fill=(255, 255, 255))
    d.rectangle([0, Hp / 2 - Hp / 10, Wp, Hp / 2 + Hp / 10], fill=(200, 16, 46))
    d.rectangle([Wp / 2 - Hp / 10, 0, Wp / 2 + Hp / 10, Hp], fill=(200, 16, 46))
    return im.resize((int(w), int(h)), _I.LANCZOS)


def flag_card(flag, size_w, crown=False):
    """Flag card: cream mount, hairline, drop shadow, inset flag with a rim.

    A flat rectangle with the flag pasted at its edge read as a sticker. The
    card now carries its own light: a soft shadow under it, a 1 px dark hairline
    plus a 1 px inner highlight around the mount, and the flag inset far enough
    that the mount reads as a frame.
    """
    w = int(W * size_w)
    fh = int(w * 0.6)
    pad = max(4, int(w * 0.045))
    ch = int(w * 0.34) if crown else 0
    cw = w + pad * 2
    cht = fh + pad * 2 + ch
    sp = int(w * 0.10)
    im = Image.new("RGBA", (cw + sp * 2, cht + sp * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([sp, sp + sp * 0.35, sp + cw, sp + cht + sp * 0.35],
                                         radius=int(w * 0.06), fill=(0, 0, 0, 120))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(sp * 0.55)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([sp, sp + ch, sp + cw - 1, sp + cht - 1], radius=int(w * 0.055),
                        fill=(250, 248, 244, 255), outline=(24, 26, 30, 70), width=2)
    d.rounded_rectangle([sp + 2, sp + ch + 2, sp + cw - 3, sp + cht - 3], radius=int(w * 0.05),
                        outline=(255, 255, 255, 140), width=1)
    fl = flag_image(flag, w).convert("RGBA")
    im.alpha_composite(fl, (sp + pad, sp + ch + pad))
    d.rectangle([sp + pad, sp + ch + pad, sp + pad + w - 1, sp + ch + pad + fl.height - 1],
                outline=(20, 22, 26, 80), width=1)
    if crown:
        c = _icon_white("crown", int(w * 0.30))
        if c is not None:
            csh = Image.new("RGBA", c.size, (0, 0, 0, 0))
            csh.paste((0, 0, 0, 110), (0, 0), c.getchannel("A"))
            y0 = sp - int(w * 0.02)
            im.alpha_composite(csh, (int(sp + cw / 2 - c.width / 2) + 2, y0 + 3))
            im.alpha_composite(c, (int(sp + cw / 2 - c.width / 2), y0))
    return im


def caption_sprite(text, fs=CAPTION_FS):
    """Caption band type: Montserrat Black, +0.01 em tracking, two-tier shadow.

    The single hard drop shadow the first pass used clipped the counters at
    2.42 %H. A tight shadow keeps the silhouette and a wider, softer one lifts
    the line off the plate; the tracking is what stops the black weight from
    reading as a solid block on a phone.
    """
    return text_sprite(text, fs, WHITE, "montserrat_bold", stroke=0,
                       shadow=[{"dx": 0, "dy": 2, "blur": 2, "col": (0, 0, 0), "alpha": 190},
                               {"dx": 0, "dy": 6, "blur": 11, "col": (0, 0, 0), "alpha": 120}],
                       tracking=0.018)


def draw_leader(fr, a, b, col=(255, 255, 255), w=5, arrow=True, dot=True, al=1.0):
    """Leader line / callout: dark halo, bright core, arrowhead, ringed endpoint.

    A 3 px white line over the teal sea and over the cream inverse plate was
    invisible at phone size. The line is now drawn twice — a wide dark halo
    (blurred, so it survives on bright land and on the pale plate) under a
    brighter, thicker core — and it ends in an arrowhead on a dark-ringed dot.

    `al` follows the label's own fade: the line used to appear at full opacity
    four frames before its text faded in, so a lone white dot sat in Wales.
    """
    ax, ay = a
    bx, by = b
    ln = math.hypot(bx - ax, by - ay)
    if ln < 1.0 or al <= 0.02:
        return
    pad = int(w * 3 + 14)
    x0 = int(min(ax, bx) - pad)
    y0 = int(min(ay, by) - pad)
    x1 = int(max(ax, bx) + pad)
    y1 = int(max(ay, by) + pad)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    lay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(ax - x0, ay - y0), (bx - x0, by - y0)], fill=(0, 0, 0, int(170 * al)), width=w + 5)
    lay = lay.filter(ImageFilter.GaussianBlur(2.0))
    fr.alpha_composite(lay, (x0, y0))
    d = ImageDraw.Draw(fr)
    core = tuple(col) + (int(252 * al),)
    d.line([a, b], fill=core, width=w)
    ux, uy = (bx - ax) / ln, (by - ay) / ln
    r = w * 1.9
    tip_x, tip_y = (bx - ux * (r * 2.6), by - uy * (r * 2.6)) if dot else (bx, by)
    if arrow:
        hl = w * 3.4
        hw = w * 2.0
        px, py = tip_x - ux * hl, tip_y - uy * hl
        d.polygon([(tip_x, tip_y), (px - uy * hw, py + ux * hw), (px + uy * hw, py - ux * hw)],
                  fill=core, outline=(0, 0, 0, int(190 * al)))
    if dot:
        d.ellipse([bx - r - 2.5, by - r - 2.5, bx + r + 2.5, by + r + 2.5],
                  fill=(0, 0, 0, int(190 * al)))
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=tuple(col) + (int(255 * al),))
