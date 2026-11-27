"""Plate + layer composition for the v2 UK test (PLATE / LAYER / TYPO modules).

Second pass changes (2026-11-16):
  PLATE   the 4096->8192 world upscale is gone; every frame is served by the
          regional plate that covers it (plate.py), graded in three explicit
          passes (photo / sea / land) against a NE admin-0 land mask.
  LABEL   region labels are placed by labels_v2: pole of inaccessibility first,
          clearance-ordered candidates next, never over a coast or another box.
  LAYER   a frame-level layout pass claims boxes in priority order, so a badge,
          flag card or quote that appears later displaces the text it would sit
          on, and a label that cannot be moved is dropped instead of drawn on
          top of a device ("04.50 s" wordmark under the hex badges, "10.34 s"
          `four` over `and Northern Ireland`).
  INVERSE the 14.90 s plate keeps the satellite background and paints only the
          UK cream (it used to replace the whole frame with dark navy).
"""
from __future__ import annotations

import math
import random
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import assets_bridge
import premium_props
import staging
import stage
import gv2
import labels_v2
import plate as plate_mod
import stagecraft
from gv2 import (H, W, WHITE, badge_sprite, caption_sprite, draw_leader, face,
                 flag_card, glyph_crown, glyph_guard, glyph_passport,
                 glyph_swords, paste, prop_white, region_rings, text_sprite,
                 _font_px)


# ------------------------------------------------------------------ grade
SEA = np.array([41, 100, 112], np.float32)
LAND = np.array([120, 116, 70], np.float32)
# The two tints above were measured off the UK reference. A story may carry its
# own (`story["grade"]`) — the Darien reference's land is jungle green, and the
# olive tint printed the Amazon khaki. Nothing else in the grade changes.
_TINT = {"sea": SEA, "land": LAND}


def set_grade(story):
    g = (story or {}).get("grade") or {}
    _TINT["sea"] = np.array(g.get("sea", SEA), np.float32)
    _TINT["land"] = np.array(g.get("land", LAND), np.float32)
    # 0.70 is the UK/Darien olive. A border short wants the satellite to keep
    # reading under the political fill, so a story can lower just the land mix.
    _TINT["land_mix"] = float(g.get("land_mix", 0.70))
    # `photo` keeps the satellite's own land colour (dingo fence / Chile)
    _TINT["photo"] = bool(g.get("photo"))
    if g.get("caption_fs"):
        gv2.CAPTION_FS = int(g["caption_fs"])


def _lum(arr):
    return arr[:, :, 0] * 0.299 + arr[:, :, 1] * 0.587 + arr[:, :, 2] * 0.114


def _stretch(v, lo=8, hi=92):
    return np.clip((v - lo) / max(1e-3, hi - lo), 0.0, 1.0)


def grade(base, land, state="sat"):
    """Three passes: photo contrast, sea teal with bathymetry, land olive.

    The reference's own measured means are the target: sea (42,95,105) with its
    relief spanning ~60-96 luma, land (105,105,70)-ish olive holding the photo's
    texture. Keeping the plate's luminance inside each pass is what keeps the
    bathymetry ridges and the hill shading visible instead of flat tinting.
    """
    arr = np.asarray(base.convert("RGB")).astype(np.float32)
    lum = _lum(arr)
    # pass 1 — photographic base: contrast + saturation around the plate mean
    m = float(np.median(lum)) or 1.0
    out = m + (arr - m) * 1.06
    g = out.mean(2, keepdims=True)
    out = g + (out - g) * 1.10
    layers = ["photo"]

    if state == "flash":
        fr = Image.new("RGBA", (W, H), (250, 249, 246, 255))
        return fr, ["flash"]

    # pass 2 — sea. An inland close-up (Domrémy, a siege town) has no sea
    # pixels; percentile on an empty sample used to throw and kill the frame.
    sea_l = lum[~land]
    if sea_l.size:
        slo, shi = np.percentile(sea_l, 4), np.percentile(sea_l, 96)
        s = _stretch(lum, slo, shi)
        # floor raised / range narrowed from the first pass: the Atlantic trench
        # was crushing to (32,77,85) against the reference's (36,98,111)
        sea_rgb = _TINT["sea"][None, None, :] * (0.80 + 0.40 * s)[:, :, None]
        out[~land] = sea_rgb[~land]
        layers.append("sea")

    # pass 3 — land. A photo grade (`grade.photo`) leaves the satellite's own
    # colour; otherwise olive modulated by the photo's own relief.
    if _TINT.get("photo"):
        if sea_l.size:
            out[~land] = out[~land] * 0.72 + sea_rgb[~land] * 0.28
        layers.append("land:photo")
    elif land.any():
        ll = lum[land]
        lmed = float(np.median(ll)) or 1.0
        ratio = np.clip(ll / lmed, 0.55, 1.45)[:, None]
        land_rgb = _TINT["land"][None, :] * ratio
        photo = out[land]
        mix = float(_TINT.get("land_mix", 0.70))
        out[land] = photo * (1.0 - mix) + land_rgb * mix
        layers.append("land")
        # Admin-0 paints the Great Lakes and wide estuaries as land, so the olive
        # pass used to bury the water a ship is sailing on. A pixel that is clearly
        # blue in the photograph keeps that colour. Coasts that are not blue stay olive.
        waterish = (land & (arr[:, :, 2] > arr[:, :, 0] + 18)
                    & (arr[:, :, 2] > arr[:, :, 1] + 8)
                    & (arr[:, :, 2] > 45) & (arr[:, :, 0] < 110))
        if waterish.any():
            out[waterish] = arr[waterish]
            layers.append("inland-water")

    if state == "night":
        # The Darien reference turns the map dark for the "why is it called the
        # most dangerous place" turn (18.3-22.8 s): the plate is still the
        # satellite, just sunk to ~1/3 exposure with a cold cast, so the red
        # region glow on top reads as the only light in frame.
        out = out * 0.30 + np.array([12, 26, 34], np.float32) * 0.70
        layers.append("night")

    if state == "pastel":
        out = out * 0.80 + np.array([236, 232, 226], np.float32) * 0.20
        layers.append("pastel")
    out = np.clip((out - 128) * 1.04 + 128 + np.array([4, 2, 0], np.float32), 0, 255)
    return Image.fromarray(out.astype(np.uint8)).convert("RGBA"), layers


_VIG = None


def vignette():
    global _VIG
    if _VIG is None:
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        dx = (x - W / 2) / (W / 2)
        dy = (y - H / 2) / (H / 2)
        r = np.clip(np.sqrt(dx * dx + dy * dy) / 1.32, 0, 1)
        a = (r ** 2.2) * 74
        im = Image.fromarray(np.dstack([np.zeros_like(a), np.zeros_like(a), np.zeros_like(a), a]).astype(np.uint8))
        _VIG = im
    return _VIG


def _wipe_layer(lay, cover, angle):
    """Soft leading edge. `cover` 0 hides the layer; 1 leaves it untouched."""
    if cover >= 0.999:
        return lay
    arr = np.asarray(lay).astype(np.float32)
    h, w = arr.shape[:2]
    if h < 2 or w < 2:
        return lay
    yy, xx = np.mgrid[0:h, 0:w]
    ang = math.radians(angle)
    proj = xx * math.cos(ang) + yy * math.sin(ang)
    lo, hi = float(proj.min()), float(proj.max())
    span = max(1.0, hi - lo)
    front = lo + span * max(0.0, min(1.0, cover))
    band = max(18.0, 0.07 * span)
    mask = np.clip((front - proj) / band, 0.0, 1.0)
    arr[:, :, 3] *= mask
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def _fill_water_mask(fr, land):
    """Water that the political outline and the plate's mask both call land.

    An inland river is *inside* its country's polygon — the France–Brazil border
    runs down the middle of the Oyapock — and the Natural Earth mask is
    rasterised from those same polygons, so neither of them can tell the channel
    from the forest on either bank. The plate can: water is graded blue, land
    olive. A fill cut to `land & ~water` stops at the river bank instead of
    running down the channel and ending on a straight border line out in the
    water (france_brazil 44.6-50 s, the AMAPÁ estuary).

    The blue test is deliberately narrow (blue over red by a clear margin, and
    blue bright enough to be open water) and is opened by a 1 px disc so a
    single dark pixel of forest shadow cannot punch a hole in a fill.
    """
    if land is None:
        return None
    a = np.asarray(fr.convert("RGB")).astype(np.int16)
    w = ((a[..., 2] - a[..., 0] > 18) & (a[..., 2] > 62) & (a[..., 1] >= a[..., 0]))
    if not w.any():
        return land
    im = Image.fromarray((w * 255).astype(np.uint8), "L")
    im = im.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    w = np.asarray(im) > 127
    return land & ~w


def _land_clip(lay, x0, y0, land, grow=0):
    """Cut a fill layer back to the frame's land mask.

    A region is drawn from its *political* outline, and that outline does not
    stop at the water: Amapá's northern edge runs down the middle of the
    Oyapock's mouth, so the tint used to lie over the open estuary as a sheet
    of coloured paper with one straight edge (44.6-50 s). The plate's land mask
    is rasterised from the same Natural Earth coast the grade and the coastline
    use, so clipping a fill to it puts the tint on the shore and nowhere else.

    Two guards keep the clip from eating a fill it does not understand: a box
    that is (almost) all land is left alone, and a box with no land at all is
    left alone too — that is a plate not covering this frame, not a sea.
    """
    if land is None:
        return lay
    h, w = lay.height, lay.width
    sub = land[y0:y0 + h, x0:x0 + w]
    if sub.shape != (h, w):
        pad = np.zeros((h, w), bool)
        sh, sw = min(h, sub.shape[0]), min(w, sub.shape[1])
        if sh <= 0 or sw <= 0:
            return lay
        pad[:sh, :sw] = sub[:sh, :sw]
        sub = pad
    frac = float(sub.mean())
    if frac > 0.985 or frac < 0.002:
        return lay
    m = Image.fromarray((sub.astype(np.float32) * 255).astype(np.uint8), "L")
    if grow:
        # The coast line is a 1-2 px stroke drawn *on* the mask's own edge, and a
        # hard cut leaves it half alpha wherever it sits exactly on the coast.
        # The line layer is cut against a mask grown by this many pixels, so the
        # outline survives while a line running out over open water does not.
        m = m.filter(ImageFilter.MaxFilter(2 * int(grow) + 1))
    # A hair of feather: a binary mask steps along the diagonal of a coast.
    m = m.filter(ImageFilter.GaussianBlur(0.8))
    arr = np.array(lay)
    a = arr[:, :, 3].astype(np.float32) * (np.asarray(m).astype(np.float32) / 255.0)
    arr[:, :, 3] = np.clip(a, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


def _fill_polygon(fr, pts, col, alpha, stroke=(255, 255, 255), stroke_w=2,
                  cover=1.0, wipe_angle=210.0, hatch=None, rim=None, land=None):
    if alpha < 0.04 or len(pts) < 3:
        return
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    pad = 26
    x0, y0 = int(max(0, min(xs) - pad)), int(max(0, min(ys) - pad))
    x1, y1 = int(min(W, max(xs) + pad)), int(min(H, max(ys) + pad))
    if x1 - x0 < 3 or y1 - y0 < 3:
        return
    w, h = x1 - x0, y1 - y0
    loc = [(p[0] - x0, p[1] - y0) for p in pts]
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.polygon([(x + 1, y + 3) for x, y in loc], fill=(0, 0, 0, 46))
    lay = lay.filter(ImageFilter.GaussianBlur(4))
    fr.alpha_composite(_land_clip(lay, x0, y0, land), (x0, y0))
    lay2 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(lay2)
    d2.polygon(loc, fill=tuple(col) + (int(255 * alpha),))
    if cover < 0.999:
        lay2 = _wipe_layer(lay2, cover, wipe_angle)
    fr.alpha_composite(_land_clip(lay2, x0, y0, land), (x0, y0))
    if hatch:
        import marks
        stripes = marks.hatch_overlay((w, h), loc, hatch, alpha)
        fr.alpha_composite(_land_clip(stripes, x0, y0, land), (x0, y0))
    abs_pts = [(x + x0, y + y0) for x, y in loc]
    # boundary: REF t=09.00s has a single thin white coast line and no black
    # halo — the 2px+3 halo read as a 7px outline at 1080 and made every fill
    # look pasted on. A crisp line is right for England and wrong for the outer
    # Hebrides: on a 20 px island a 2 px line at alpha 228 is most of the island,
    # and the west coast read as a string of white dots (13.51 s). Weight and
    # alpha now follow the polygon's own size, so a small island keeps a hairline
    # that fades into the coast it sits on.
    span = max(max(xs) - min(xs), max(ys) - min(ys))
    k = min(1.0, max(0.0, span / 150.0))
    w_px = 1 if span < 70 else stroke_w
    a_line = int(round(228 * (0.42 + 0.58 * k) * (1.0 if cover >= 0.999 else cover)))
    hx0, hy0 = int(max(0, x0 - 8)), int(max(0, y0 - 8))
    hx1, hy1 = int(min(W, x1 + 8)), int(min(H, y1 + 8))
    halo = Image.new("RGBA", (hx1 - hx0, hy1 - hy0), (0, 0, 0, 0))
    edge = [(p[0] - hx0, p[1] - hy0) for p in abs_pts]
    edge.append(edge[0])
    ImageDraw.Draw(halo).line(edge,
                              fill=(0, 0, 0, int(round(60 * (0.35 + 0.65 * k)))),
                              width=w_px + 1, joint="curve")
    fr.alpha_composite(_land_clip(halo.filter(ImageFilter.GaussianBlur(0.9)), hx0, hy0, land, 1),
                       (hx0, hy0))
    if rim:
        glow = Image.new("RGBA", (hx1 - hx0, hy1 - hy0), (0, 0, 0, 0))
        ImageDraw.Draw(glow).line(edge, fill=tuple(rim) + (int(180 * min(1.0, alpha * 1.4)),),
                                  width=max(6, w_px + 5), joint="curve")
        fr.alpha_composite(_land_clip(glow.filter(ImageFilter.GaussianBlur(3.5)), hx0, hy0, land, 1),
                           (hx0, hy0))
    # The coast line is drawn on its own layer so it can be cut with the fill:
    # a white outline across the estuary is the same defect as the tint across it.
    line = Image.new("RGBA", (hx1 - hx0, hy1 - hy0), (0, 0, 0, 0))
    ImageDraw.Draw(line).line(edge, fill=stroke + (a_line,), width=w_px, joint="curve")
    fr.alpha_composite(_land_clip(line, hx0, hy0, land, 1), (hx0, hy0))


def _spin(im, rot):
    """Rotate a frame by the camera roll. 0 leaves it north-up."""
    if abs(rot) < 0.4:
        return im
    return im.rotate(-rot, resample=Image.BICUBIC, expand=False)


def frame_plate(cam, state="sat", fills=(), t=0.0):
    if getattr(cam, "proj", None) == "globe":
        import globe
        fr = globe.render(cam)
        layers = ["globe"]
        _paint_fills(fr, cam, fills, t, layers)
        fr.alpha_composite(vignette())
        layers.append("vignette")
        return fr, layers
    rot = float(getattr(cam, "rot", 0) or 0)
    if state == "grid":
        # A flat blueprint sheet: no satellite under the grid.
        fr = Image.new("RGBA", (W, H), (21, 82, 176, 255))
        d = ImageDraw.Draw(fr)
        step = 64
        for x in range(0, W, step):
            d.line([(x, 0), (x, H)], fill=(78, 140, 214, 255), width=2)
        for y in range(0, H, step):
            d.line([(0, y), (W, y)], fill=(78, 140, 214, 255), width=2)
        return fr, ["grid"]
    base = _spin(plate_mod.crop(cam), rot)
    # A close satellite plate (market_z15) is the picture. Grading it as sea
    # would paint the rock teal, which is how a 300 m skerry disappeared.
    if plate_mod.source(cam).get("grade") == "photo" and state == "sat":
        fr = base.convert("RGBA")
        layers = ["photo"]
        import border as _border
        import linework
        for f in fills:
            if t < float(f.get("a", 0)) or t > float(f.get("b", 1e9)):
                continue
            # one envelope for every fill path (this branch used to carry its own
            # copy of border.fill_gain while `_paint_fills` carried another)
            alpha = linework.fill_alpha(dict(f, ease=f.get("ease", 0.48)), t)
            col = _hex(f.get("col") or "#888888")
            for ring in region_rings(f["region"]):
                pts = [cam(x, y) for x, y in ring]
                if max(p[0] for p in pts) < -50 or min(p[0] for p in pts) > W + 50:
                    continue
                if f.get("flag"):
                    _border.paint_flag_fill(fr, pts, f["flag"], alpha)
                else:
                    _fill_polygon(fr, pts, col, alpha)
            layers.append("fill")
        fr.alpha_composite(vignette())
        return fr, layers + ["vignette"]
    land = plate_mod.land(cam)
    if abs(rot) >= 0.4:
        lm = Image.fromarray((land.astype(np.uint8) * 255), "L")
        land = np.asarray(_spin(lm, rot)) > 110
    if state == "photo":
        # The satellite plate, barely touched: contrast only, no land tint.
        # A close-up (Hispaniola) needs the photo, not the parchment grade.
        arr = np.asarray(base.convert("RGB")).astype(np.float32)
        m = float(np.median(arr)) or 1.0
        out = np.clip(m + (arr - m) * 1.08, 0, 255).astype(np.uint8)
        fr = Image.fromarray(out, "RGB").convert("RGBA")
        return fr, ["photo"]
    if state == "inverse":
        fr, layers = grade(base, land, "sat")
        # keep the satellite plate; only the UK polygon turns cream
        rings = region_rings("United Kingdom")
        for ring in rings:
            pts = [cam(x, y) for x, y in ring]
            if max(p[0] for p in pts) < -60 or min(p[0] for p in pts) > W + 60:
                continue
            _fill_polygon(fr, pts, (236, 230, 216), 0.93, stroke=(255, 255, 255), stroke_w=3)
        layers.append("inverse:uk")
        fr.alpha_composite(vignette())
        return fr, layers + ["vignette"]
    if state in assets_bridge.PLATE_STYLES and state != "satellite":
        # the archive's own plate looks (blueprint / sepia / dark), palette taken
        # from modules/basemap_style.paint_* — reachable from the v2 compositor
        # through the one bridge, so an episode can cut to a non-satellite plate
        # without a second renderer.
        fr = assets_bridge.plate_look(state, base, land)
        layers = [f"look:{state}"]
    else:
        fr, layers = grade(base, land, state)
    if getattr(cam, "keep_ice", False):
        fr = _keep_ice(fr, base)
        fr = _south_cap(fr, cam)
        layers.append("ice")
    if getattr(cam, "oblique", None):
        fr = _oblique_view(fr, cam.oblique)
        layers.append("oblique")
    # The mask the plate was graded with is the mask the fills are cut to: the
    # tint stops at the same coastline the grade does, and one frame asks for it
    # once. `state == "photo"` returned above (no mask is computed there).
    _paint_fills(fr, cam, fills, t, layers, land=land)
    if float(getattr(cam, "blur", 0) or 0) > 0.4:
        fr = fr.filter(ImageFilter.GaussianBlur(float(cam.blur)))
    if getattr(cam, "tint", None):
        fr = _flat_tint(fr, cam.tint)
    if float(getattr(cam, "clouds", 0) or 0) > 0:
        fr = _cloud_layer(fr, float(cam.clouds))
    if float(getattr(cam, "warm", 0) or 0) > 0:
        fr = _warm_light(fr, float(cam.warm))
    # a photo grade (`grade.photo`, dingo fence) keeps the satellite clean
    if not _TINT.get("photo"):
        fr.alpha_composite(vignette())
        layers.append("vignette")
    return fr, layers


def _keep_ice(fr, base):
    """Bright, nearly grey land stays white. The olive grade was painting Greenland brown."""
    src = np.asarray(base.convert("RGB"))
    mx = src.max(axis=2)
    mn = src.min(axis=2)
    ice = (mx > 205) & ((mx.astype(np.int16) - mn.astype(np.int16)) < 34)
    arr = np.array(fr.convert("RGBA"))
    arr[ice, 0] = src[ice, 0]
    arr[ice, 1] = src[ice, 1]
    arr[ice, 2] = src[ice, 2]
    return Image.fromarray(arr)


def _south_cap(fr, cam):
    """The world plate ends near lat -78. Paint the frame below that edge white."""
    import plate as plate_mod
    p = plate_mod.source(cam)
    if not str(p.get("name", "")).startswith("world"):
        return fr
    _x0, y0, _x1, y1, _s = plate_mod.rect(cam, p)
    if y1 <= p["h"] + 1:
        return fr
    span = y1 - y0
    if span < 1:
        return fr
    yb = int(round((p["h"] - y0) / span * fr.height))
    yb = max(0, min(fr.height, yb))
    if yb >= fr.height:
        return fr
    arr = np.array(fr.convert("RGBA"), copy=True)
    yb = int(yb)
    arr[yb:, :, 0] = 236
    arr[yb:, :, 1] = 242
    arr[yb:, :, 2] = 248
    arr[yb:, :, 3] = 255
    out = Image.fromarray(np.ascontiguousarray(arr), "RGBA")
    return out


def _flat_tint(fr, tint):
    """Flatten the plate toward a pale land / dark sea, for a silhouette beat."""
    import plate as plate_mod
    land = np.asarray(plate_mod.land(fr) if False else None)
    # land mask is not on the image; use the blue-vs-not test on the graded plate
    a = np.asarray(fr.convert("RGB")).astype(np.float32)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    sea = (b > r + 8) & (b > 40)
    lc = np.array(tint.get("land", [210, 198, 160]), np.float32)
    sc = np.array(tint.get("sea", [10, 32, 48]), np.float32)
    out = np.where(sea[:, :, None], sc, lc)
    return Image.fromarray(out.astype(np.uint8)).convert("RGBA")


def _warm_light(fr, amount):
    """A warm sun on the right of a blurred plate. `amount` is 0..1."""
    a = np.asarray(fr).astype(np.float32)
    a[:, :, 0] = np.clip(a[:, :, 0] * (1.0 + 0.28 * amount) + 22 * amount, 0, 255)
    a[:, :, 1] = np.clip(a[:, :, 1] * (1.0 + 0.06 * amount) + 6 * amount, 0, 255)
    a[:, :, 2] = np.clip(a[:, :, 2] * (1.0 - 0.22 * amount), 0, 255)
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    nx = (xx - a.shape[1] * 0.72) / (a.shape[1] * 0.45)
    ny = (yy - a.shape[0] * 0.42) / (a.shape[0] * 0.45)
    glow = np.clip(1.0 - np.sqrt(nx * nx + ny * ny), 0, 1) ** 1.6
    a[:, :, :3] = np.clip(a[:, :, :3] + glow[:, :, None] * np.array([255, 210, 150]) * (0.45 * amount), 0, 255)
    return Image.fromarray(a.astype(np.uint8))


def _cloud_layer(fr, amount):
    """Soft white banks over a blurred plate. `amount` is 0..1."""
    lay = Image.new("RGBA", fr.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    rng = np.random.RandomState(7)
    n = 18
    for i in range(n):
        x = int(rng.randint(-120, fr.size[0]))
        y = int(rng.randint(-60, fr.size[1]))
        w = int(rng.randint(360, 780))
        h = int(rng.randint(120, 280))
        a = int(90 * amount + rng.randint(0, 50))
        d.ellipse([x, y, x + w, y + h], fill=(255, 255, 255, min(210, a)))
    return Image.alpha_composite(fr, lay.filter(ImageFilter.GaussianBlur(32)))


def _oblique_view(fr, spec):
    """Pitch a nadir plate so a small territory reads as an aerial, not a map.

    `pitch` is degrees off vertical. The far edge of the frame narrows, which
    is the same cue as looking along the ground. The near edge stays wide, so
    a runway in the foreground stays readable.
    """
    pitch = max(20.0, min(70.0, float(spec.get("pitch", 48))))
    w, h = fr.size
    inset = int(w * 0.22 * (pitch / 70.0))
    # source corners for the output quad: upper-left, lower-left, lower-right, upper-right
    quad = (inset, int(h * 0.08), 0, h - 1, w - 1, h - 1, w - 1 - inset, int(h * 0.08))
    out = fr.transform((w, h), Image.QUAD, quad, Image.BICUBIC)
    return out


def _paint_fills(fr, cam, fills, t, layers, land=None):
    # One tint per region, even if the story hands over two: two fills of the
    # same region used to composite (0.42 + 0.42 = 0.66) and the plate under
    # them vanished, with a visible tone step where the second one began
    # (france_brazil 50.25-51.64 s, the Oyapock shot). The compiler merges the
    # windows (autodirect.pass_fill_continuity); this keeps a hand-written
    # story from stacking them too.
    seen = {}
    uniq = []
    for f in fills:
        if t < float(f.get("a", 0)) or t > float(f.get("b", 1e9)):
            continue
        reg = f.get("region")
        if isinstance(reg, str):
            if reg in seen:
                # the later window wins its colour when it is the authored one
                if f.get("col") and not seen[reg].get("col"):
                    uniq[uniq.index(seen[reg])] = f
                continue
            seen[reg] = f
        uniq.append(f)
    fills = uniq
    # A fill locates a region at map scale; on a street-scale frame the same
    # alpha is a wash that erases the very river the shot is about (the
    # Oiapoque bridge is 1.15 deg tall). The tint thins out as the camera
    # closes in instead of switching off.
    hd = float(getattr(cam, "hd", 8.0) or 8.0)
    zoom_k = min(1.0, max(0.30, (hd / 3.0) ** 0.6))
    # The mask covers the plate *before* the first fill is painted — a fill's own
    # blue would read back as water and cut its neighbour — and only when a plain
    # polygon fill is on screen. `frame_plate` already holds the land mask when
    # it graded the plate; a globe frame has none and is left unclipped.
    cut = None
    if any(not f.get("photo") and not f.get("flag") and not (f.get("transfer") or f.get("from"))
           for f in fills):
        if land is None:
            try:
                land = plate_mod.land(cam)
            except Exception:                                     # noqa: BLE001
                land = False                       # "asked and failed": no clip
        if land is not None and land is not False:
            cut = _fill_water_mask(fr, land)
    for f in fills:
        if t < float(f.get("a", 0)) or t > float(f.get("b", 1e9)):
            continue
        alpha = float(f.get("alpha", 0.78))
        # A fill with `transfer` (or `from`) sweeps the new colour on
        # (stagecraft). Everything else uses one smootherstep envelope in and
        # out: `ease` seconds, default 0.48 (border.fill_gain), so a fill
        # neither pops on nor drops off in one frame.
        if f.get("transfer") or f.get("from"):
            stagecraft.paint_transfer(fr, cam, f, t, _fill_polygon, _hex, region_rings)
            layers.append("transfer:" + (f["region"] if isinstance(f["region"], str)
                                         else str(f.get("name") or "inline")))
            continue
        a0 = float(f.get("a", 0))
        b0 = float(f.get("b", 1e9))
        import border as _border
        import linework
        ease = float(f.get("ease", 0.48))
        # `wipe` (seconds, staging) is a directional eased reveal; the compiler
        # sets 0.55 when neither `wipe` nor `ease` is authored. With a wipe the
        # fill arrives by `cover` and only the exit uses the smootherstep
        # envelope. `wipe: 0` is an explicit pop in. Otherwise `ease` seconds
        # (default 0.48, border.fill_gain) fades it in and out.
        wipe = f.get("wipe")
        cover = 1.0
        if wipe is not None and not f.get("ease"):
            if float(wipe) > 0:
                cover = staging.fill_cover(t, a0, float(wipe))
                if cover < 0.02:
                    continue
            alpha *= _border.fill_gain(t, a0 - 1e3, b0, ease)
        else:
            # the same eased ramp the photo branch uses (linework.fill_alpha):
            # a cubic ease-out in, a 0.18 s tail out
            alpha = linework.fill_alpha(dict(f, ease=ease), t)
        alpha *= zoom_k
        rings = region_rings(f["region"])
        col = _hex(f.get("col") or "#888888")
        ang = float(f.get("wipe_angle", 210))
        for ring in rings:
            pts = [cam(x, y) for x, y in ring]
            if max(p[0] for p in pts) < -50 or min(p[0] for p in pts) > W + 50:
                continue
            rim = f.get("rim")
            if isinstance(rim, str):
                rim = _hex(rim)
            hatch = f.get("hatch")
            # `hatch` as a dict {gap, ang, w, col} is the marks stripe overlay
            # drawn inside _fill_polygon; a plain truthy `hatch` (+ hatch_col,
            # hatch_angle, hatch_spacing) is border.paint_hatch.
            if f.get("photo"):
                _photo_fill(fr, cam, pts, str(f["photo"]), alpha * cover, col)
            elif f.get("flag"):
                _border.paint_flag_fill(fr, pts, f["flag"], alpha * cover)
            else:
                _fill_polygon(fr, pts, col, alpha, cover=cover, wipe_angle=ang,
                              hatch=hatch if isinstance(hatch, dict) else None, rim=rim,
                              land=cut)
            if hatch and not isinstance(hatch, dict):
                _border.paint_hatch(fr, pts, f.get("hatch_col") or col, alpha * cover,
                                    angle=float(f.get("hatch_angle", 46)),
                                    spacing=float(f.get("hatch_spacing", 18)))
        layers.append("fill:" + (f["region"] if isinstance(f["region"], str) else str(f.get("name") or "inline")))


def _photo_fill(fr, cam, pts, plate_name, alpha, tint):
    """Paste high-res satellite into the polygon instead of a flat flood.

    `plate` is a basemap name (`gib_rock`). Each screen pixel inside the
    polygon is unprojected and sampled from that plate, then tinted.
    """
    import plate as plate_mod
    import numpy as np
    p = next((q for q in plate_mod.plates() if q["name"] == plate_name), None)
    if p is None or getattr(cam, "proj", None) == "globe":
        _fill_polygon(fr, pts, tint, alpha * 0.5)
        return
    xs = [q[0] for q in pts]
    ys = [q[1] for q in pts]
    x0, y0 = int(max(0, min(xs))), int(max(0, min(ys)))
    x1, y1 = int(min(W, max(xs))), int(min(H, max(ys)))
    if x1 - x0 < 4 or y1 - y0 < 4:
        return
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).polygon([(q[0] - x0, q[1] - y0) for q in pts], fill=255)
    m = np.asarray(mask) > 128
    if not m.any():
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    kx = float(getattr(cam, "kx", None) or cam.k)
    ky = float(getattr(cam, "ky", None) or cam.k)
    mx = cam.Xc + (xx - W / 2.0) * kx
    my = cam.Yc + (yy - H / 2.0) * ky
    wp = float(__import__("modules.core", fromlist=["MERC_SIZE"]).MERC_SIZE.get())
    lon = mx / wp * 360.0 - 180.0
    # lat_of is scalar; vectorise the inverse mercator
    lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * my / wp))))
    src = np.asarray(plate_mod._img(p))
    px = (lon + 180.0) / 360.0 * p["wp"] - p["ox"]
    rlat = np.radians(np.clip(lat, -85, 85))
    fy = (1 - np.log(np.tan(rlat) + 1 / np.cos(rlat)) / np.pi) / 2
    py = fy * p["wp"] - p["oy"]
    x_i = np.clip(px.astype(np.int32), 0, src.shape[1] - 1)
    y_i = np.clip(py.astype(np.int32), 0, src.shape[0] - 1)
    samp = src[y_i, x_i].astype(np.float32)
    tint_a = np.array(tint, np.float32)
    samp = samp * 0.72 + tint_a * 0.28
    base = np.asarray(fr.crop((x0, y0, x1, y1)).convert("RGBA")).astype(np.float32)
    a = (m.astype(np.float32) * alpha)[..., None]
    rgb = base[:, :, :3] * (1 - a) + samp * a
    out = np.concatenate([rgb, np.full((*m.shape, 1), 255.0)], axis=2)
    fr.paste(Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)), (x0, y0))


def _paint_fills_unused():
    return


def stage_mod():
    """Lazy import: stage pulls plates and props, comp is imported first."""
    import stage
    return stage


def _hex(s):
    if isinstance(s, (list, tuple)):
        return tuple(int(v) for v in s[:3])
    s = str(s).lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def subjects_of(story):
    """The regions the episode is about — what it may paint anywhere.

    Read from the story's own wordmark/display text (`United Kingdom`) and an
    optional `subjects` list. A region that is only mentioned once (Ireland in
    the partition beats) is **not** a subject: it has to be said or targeted in
    the beat that paints it, then it may carry forward.
    """
    out = {str(s).strip() for s in (story.get("subjects") or []) if str(s).strip()}
    for b in story.get("beats") or []:
        for ov in b.get("overlays") or []:
            if ov.get("kind") in ("wordmark", "display") and ov.get("text"):
                out.add(str(ov["text"]).strip())
    return out


def check_fills(story):
    """Which region fills are allowed, and which are just the neighbour.

    A `plate.fills` entry is allowed when one of these holds:

      0. the region is an episode subject (`subjects_of`): the story is about it,
      1. the beat says it — the region's name is in the beat's own line, or an
         overlay in that beat anchors to it (`region` on a label, capital or
         numeral),
      2. it continues a fill that was justified in an earlier beat (`a < 0` and
         the region already justified): a plate keeps its colours between beats,
      3. it carries an explicit `why` — on the fill, or one string for the whole
         plate (`plate.why`) — where the author states the reason.

    Anything else is a country being coloured because it sits next to the
    subject. UK `b03_capitals` painted the whole Republic of Ireland cream while
    the line was "each one has its own capital": the reference frame at 11.5 s
    has Ireland in its own satellite colours, untouched.

    Returns (allowed, violations); each row is (beat, region, why).
    """
    subjects = subjects_of(story)
    justified = {s: "episode subject" for s in subjects}
    allowed, bad = [], []
    for b in story.get("beats") or []:
        pl = b.get("plate") or {}
        text = (b.get("say") or "").lower()
        own = {str(ov.get("region")) for ov in (b.get("overlays") or []) if ov.get("region")}
        for f in pl.get("fills") or []:
            r = str(f.get("region") or "")
            why = str(f.get("why") or pl.get("why") or "").strip()
            if not r:
                bad.append({"beat": b.get("id"), "region": None, "why": None,
                            "problem": "a fill with no region"})
                continue
            # `Panama|Darién` is one place expressed as country + province; the
            # line may say either half (`Darien`, `Panama`), so both are tested.
            names = {r} | {x.strip() for x in r.split("|") if x.strip()}
            said = any(x.lower() in text for x in names)
            if r in subjects:
                allowed.append((b.get("id"), r, "episode subject"))
            elif why:
                justified.setdefault(r, b.get("id"))
                allowed.append((b.get("id"), r, "why: " + why))
            elif said:
                justified.setdefault(r, b.get("id"))
                allowed.append((b.get("id"), r, "said in the line"))
            elif r in own:
                justified.setdefault(r, b.get("id"))
                allowed.append((b.get("id"), r, "overlay target"))
            elif float(f.get("a", 0.0)) < 0 and r in justified:
                allowed.append((b.get("id"), r, "carried from " + str(justified[r])))
            else:
                bad.append({"beat": b.get("id"), "region": r, "a": f.get("a"),
                            "why": None, "problem": "region is neither said, targeted "
                            "nor carried from a beat that justified it"})
    return allowed, bad


# ------------------------------------------------------------------ layout
PRIO = {"medallion": 64, "hex_badge": 62, "flag_card": 60, "quote": 58, "inset": 57, "blast": 56,
        "eyes": 55, "archive": 54,
        "prop": 50, "crowd": 30, "chip": 46, "display": 44, "wordmark": 42,
        "game_ui": 16,
        "number": 40, "label": 34, "capital": 26, "flash": 70,
        # map line-work sits under every piece of type: it is the subject, the
        # words are the reading of it
        "route": 18, "measure": 36, "pulse": 48, "gauge": 52, "compare": 22,
        "card": 24,
        "border": 17, "split": 16, "rider": 49, "beacon": 51,
        "magnifier": 64, "thumb": 53, "emblem": 47,
        # lower priority draws later, so the glass and the second camera sit on top
        "pathtext": 20, "loupe": 12, "world_card": 16}
TEXT_KINDS = {"wordmark", "label", "display", "number", "chip", "capital"}
# quote is drawn as a card of its own (its sprites are built in draw_overlays),
# so it is a text element for collision purposes but not for the sprite pass.
BOX_TEXT = TEXT_KINDS | {"quote"}

# A viewer has to be able to read what appears. Seconds below are the on-screen
# time each kind needs: the reference's shortest legible label run is 1.2 s, and
# a caption under 0.7 s is gone before the eye lands on it. An overlay whose
# authored window is shorter keeps drawing after its speech passes instead of
# flashing.
MIN_DWELL = {"label": 1.30, "capital": 1.35, "chip": 1.30, "number": 1.30,
             "inset": 1.60, "archive": 1.50,
             "display": 1.30, "wordmark": 0.60, "quote": 1.50,
             "route": 1.60, "measure": 1.50}
WORDMARK_MAX_W = 0.88       # a wordmark never occupies more than 88 % of W
TEXT_MAX_W = 0.88           # no text sprite is drawn wider than 88 % of W
MIN_CAP = 0.70              # a caption shorter than this was never read
CAP_HOLD = 0.25             # how long a caption may outlive its own speech
SLIVER = 0.30               # a region this narrow (vs its own name) is not named
FADE_OUT = 0.18             # the fade is time the viewer cannot read the text

# ---------------------------------------------------------------- type system
# One face for every place name on the map (2026-11-19, user: "지명 폰트 1종
# 통일"). The map used to set countries in Cinzel and regions / water / ranges in
# Playfair Display Italic, so `FRANCE` beside `Guyane française` beside `THE
# BRIDGE` read as three different posters on one plate. Every name written on
# the land is now Cinzel Bold; the hierarchy is carried by **size, tracking and
# colour only** — never by a second typeface:
#   country  the largest and the most open, cream ink
#   region   one size down, tracking halved (a département / island / border)
#   feature  the smallest, coolest ink — water, ranges, bridges, a city name
#   capital  a city marker: the smallest of all, the widest tracking
#   caption  Montserrat Bold — read, not placed (a line of speech, not a name)
#   number   Playfair Display Bold — a cartouche numeral, not a UI badge
LABEL_FACE = "cinzel_bold"
LABEL_FS = 66                 # x ov['fs'] (0.74-0.92) → 49-61 px, cap ~2.2-2.75 %H
CAPITAL_FACE = "cinzel_bold"
CAPITAL_FS = 42
NUMBER_FACE = "playfair_bold"
NUMBER_SCALE = 1.25          # the story's numerals were sized for Archivo Black 900

# role → (face, tracking, size multiplier, ink colour). One face (LABEL_FACE);
# what separates the three levels is the size (0.92 / 0.76 / 0.60 of LABEL_FS),
# the air between the letters and how warm the ink is.
LABEL_ROLE = {
    "country": ("cinzel_bold", 0.145, 0.92, (250, 244, 230)),
    "region": ("cinzel_bold", 0.085, 0.76, (245, 237, 222)),
    "feature": ("cinzel_bold", 0.050, 0.60, (226, 234, 238)),
}
# The open setting a country name falls back to when the country is narrower than
# the tracked word at this framing: still tracked, still Cinzel, but a third of
# the air — 0.145 em put `FRANCE` 76 px wider than France at 1.2 s.
LABEL_FIT_TRACK = 0.045
CREAM = (248, 241, 227)
GOLD = (214, 180, 116)
RULE_W = 0.078               # hairline width as a share of W (84 px at 1080)

# Every text element carries the same two shadows and nothing else: a tight one
# that holds the silhouette against bright land, and one soft, wide one that
# seats it on the satellite plate. The old stack was a 3 % outline plus three
# blurs, which is what read as a thick cheap border.
SH_TIGHT = {"dx": 0, "dy": 1, "blur": 1.6, "col": (0, 0, 0), "alpha": 172}
SH_SOFT = {"dx": 0, "dy": 6, "blur": 13, "col": (0, 0, 0), "alpha": 112}
TWO_TIER = [SH_TIGHT, SH_SOFT]
# Ink for a bright ground (a cream country fill, a desert plate): a deep warm
# grey that keeps its weight, held off the ground by a light halo instead of a
# dark one. Cream type on a cream fill is not a style choice — it is unreadable.
SH_LIGHT = [{"dx": 0, "dy": 1, "blur": 2.0, "col": (255, 252, 244), "alpha": 130},
            {"dx": 0, "dy": 0, "blur": 10.0, "col": (255, 250, 238), "alpha": 62}]
DARK_INK = (38, 34, 28)
LUM_DARK = 0.46              # above this, a name is set in dark ink
_INK_LOCK = {}


def _box_lum(fr, box, q=(50.0,)):
    """Luminance quantiles under a text box (0 black .. 1 white).

    The median, not a high percentile: a name whose box catches a bright patch
    of a dark fill was being read as "bright ground" and set in dark ink on the
    dark fill (france_brazil 58 s: `France` came out grey on navy). A caller may
    ask for the ends of the range as well: an ink is only as good as its *worst*
    ground, and a name on a fill edge has a bright half and a dark one.
    """
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return tuple(0.0 for _ in q)
    arr = np.asarray(fr.convert("RGB").crop((x0, y0, x1, y1)), np.float32) / 255.0
    lum = arr[..., 0] * 0.2126 + arr[..., 1] * 0.7152 + arr[..., 2] * 0.0722
    return tuple(float(np.percentile(lum, p)) for p in q)


CREAM_L = 0.958              # luminance of the cream ink (250, 244, 230)
DARK_L = 0.135               # luminance of the warm dark ink (38, 34, 28)
STRADDLE = 0.30              # a box whose ground spans more than this is an edge


def _ink_free(ov):
    """Is this name's colour the default ink, rather than a design choice?

    A story that authors `col: [255, 255, 255]` on a label means "the white
    name", not "never adapt": `Belgium` was set in plain white over its own
    mustard fill because of that, and read as a washed-out word on a bright
    ground. Anything that is not near-white (gold, navy, a brand colour) is a
    choice and is left alone.
    """
    col = ov.get("col")
    if not col:
        return True
    try:
        c = tuple(int(v) for v in col[:3])
    except (TypeError, ValueError):
        return False
    return min(c) >= 235


def _ink_for(it, fr):
    """cream or dark ink, chosen by the contrast each one actually keeps.

    The median luminance under the box was a coin flip on a fill's edge: half of
    `Belgium` on its mustard and half on the satellite plate read "bright" by a
    hair, and whichever ink won was wrong for one half of the name. Each ink is
    now scored by its *worst* case over the ground the box covers — the brightest
    patch for cream ink, the darkest for dark ink — so a name that straddles a
    fill edge takes the ink that survives both sides, and the sprite is given a
    seat shadow (`_seat`) so its letters do not depend on which side of the edge
    each one lands.

    The choice is locked per name (first frame it is drawn) with a margin, so a
    camera drift across a fill's edge changes it once instead of flickering.
    """
    key = it.get("key") or id(it)
    prev = _INK_LOCK.get(key)
    lo, mid, hi = _box_lum(fr, it.get("box") or (0, 0, 0, 0), (5.0, 50.0, 95.0))
    it["_seat"] = bool((hi - lo) > STRADDLE and mid > 0.18)
    cream = (CREAM_L + 0.05) / (hi + 0.05)          # worst: on the brightest ground
    dark = (lo + 0.05) / (DARK_L + 0.05)            # worst: on the darkest ground
    pick = "dark" if dark >= cream else "cream"
    if prev == "cream" and pick == "dark" and dark < cream * 1.12:
        pick = "cream"
    elif prev == "dark" and pick == "cream" and cream < dark * 1.12:
        pick = "dark"
    _INK_LOCK[key] = pick
    return pick


def _frames_of(overlay, tl_beat):
    a = tl_beat["t0"] + float(overlay.get("a", 0))
    b = tl_beat["t0"] + float(overlay.get("b", 0)) if overlay.get("b") is not None else None
    need = MIN_DWELL.get(overlay["kind"])
    if need and b is not None and b - a < need + FADE_OUT:
        b = a + need + FADE_OUT
    return max(0.0, a), b


def _active(overlay, tl_beat, t):
    a, b = _frames_of(overlay, tl_beat)
    if b is not None and b <= a:
        b = None
    if t < a - 1e-6:
        return None
    if b is not None and t > b:
        return None
    return a, b


def _pop(t, a, dur=0.34):
    u = min(1.0, max(0.0, (t - a) / dur))
    return 1 - (1 - u) ** 3


def _settle(u, over=0.10):
    """Ease-out with a 1 % overshoot that settles — the reference's own pop.

    A plain ease-out arrives from below and stops dead; the eye reads that as a
    mechanical stop. 1-2 % past the target and back is what an animator's
    overshoot does, and it is small enough that the type never reads as bouncing.
    """
    u = min(1.0, max(0.0, u))
    return 1.0 + (1.0 + over) * (u - 1.0) ** 3 + over * (u - 1.0) ** 2


def _fade_in(t, a, dur=0.16):
    if dur <= 0:
        return 1.0 if t >= a else 0.0
    u = min(1.0, max(0.0, (t - a) / dur))
    return 1.0 - (1.0 - u) ** 2


def _fade_out(t, b, dur=0.18):
    u = min(1.0, max(0.0, (b - t) / dur))
    return u * u * (3 - 2 * u)


from collections import OrderedDict

_SPR = OrderedDict()
_SPR_MAX = 240
_SPR_BYTES = 0
_SPR_BUDGET = 420 * 1024 * 1024      # sprites are cached by pixel, not by entry


SHADOW_TIGHT = {"dx": 0, "dy": 2, "blur": 2, "col": (0, 0, 0), "alpha": 165}
SHADOW_WIDE = {"dx": 2, "dy": 9, "blur": 15, "col": (0, 0, 0), "alpha": 120}


def _shkey(shadow):
    if not shadow:
        return None
    if isinstance(shadow, dict):
        shadow = [shadow]
    return tuple((s["dx"], s["dy"], s["blur"], tuple(s["col"]), s["alpha"]) for s in shadow)


def _sprite(text, fs, col, face_name, stroke=0, shadow=None, tracking=0.0, grad=None):
    key = (text, int(fs), tuple(col), face_name, stroke, _shkey(shadow), round(float(tracking), 4),
           None if not grad else (tuple(grad[0]), tuple(grad[1])))
    global _SPR_BYTES
    hit = _SPR.get(key)
    if hit is not None:
        _SPR.move_to_end(key)
        return hit
    spr = text_sprite(text, fs, col, face_name, stroke=stroke, shadow=shadow,
                      tracking=tracking, grad=grad)
    _SPR[key] = spr
    _SPR_BYTES += spr.width * spr.height * 4
    while (_SPR_BYTES > _SPR_BUDGET or len(_SPR) > _SPR_MAX) and len(_SPR) > 1:
        _, old = _SPR.popitem(last=False)
        _SPR_BYTES -= old.width * old.height * 4
    return spr


def _ink_pad(spr):
    return int(getattr(spr, "_pad", 0) or 0)


def _ink_wh(spr):
    p = _ink_pad(spr)
    return max(1, spr.width - 2 * p), max(1, spr.height - 2 * p)


def _center(spr, x, y):
    return (x - spr.width / 2, y - spr.height / 2, x + spr.width / 2, y + spr.height / 2)


def _anchor(ov, cam):
    if ov.get("pos"):
        return W * ov["pos"][0], H * ov["pos"][1]
    if ov.get("geo") or ov.get("anchor"):
        return cam(*(ov.get("geo") or ov.get("anchor")))
    return W / 2.0, H / 2.0


_CUES = {}


def caption_cues(tl):
    """One caption cue per clause, merged until each is readable.

    The old lookup scanned clauses in order and took the first whose window
    (+0.22 s tail) held t, so a short clause behind a long one never got its own
    turn: `right?` (0.08 s of speech) got 4 frames. Here a cue runs from its
    clause's start to the next clause's start (capped at +0.25 s past its own
    end), and anything still under MIN_CAP is folded into its neighbour — text
    joined when the result stays inside the 6-word caption line.
    """
    key = id(tl)
    if key in _CUES:
        return _CUES[key]
    clips = [(bi, c) for bi, tb in enumerate(tl["beats"]) for c in tb["clauses"]]
    cues = []
    for i, (bi, c) in enumerate(clips):
        cap = (c.get("cap") or "").strip()
        if not cap:
            continue
        nxt = clips[i + 1][1]["t0"] if i + 1 < len(clips) else None
        end = c["t1"] + CAP_HOLD
        if nxt is not None:
            end = min(end, max(c["t1"] + 0.06, nxt - 0.02))
        cues.append({"cap": cap, "t0": round(c["t0"], 3), "t1": round(end, 3),
                     "beat": bi, "clause": c.get("i", 0), "merged": 0})
    i = 0
    while i < len(cues):
        c = cues[i]
        if c["t1"] - c["t0"] >= MIN_CAP - 1e-6:
            i += 1
            continue
        prev = cues[i - 1] if i > 0 else None
        nxtc = cues[i + 1] if i + 1 < len(cues) else None
        if prev is not None:
            joined = (prev["cap"].rstrip(" ,.;:") + ", " + c["cap"].lstrip()).strip()
            if len(joined.split()) <= 6:
                prev["cap"] = joined
                prev["t1"] = c["t1"]
                prev["merged"] += 1
                cues.pop(i)
                continue
        if nxtc is not None:
            joined = (c["cap"].rstrip(" ,.;:") + ", " + nxtc["cap"].lstrip()).strip()
            if len(joined.split()) <= 6:
                nxtc["cap"] = joined
                nxtc["t0"] = c["t0"]
                nxtc["merged"] += 1
                cues.pop(i)
                continue
        i += 1
    _CUES[key] = cues
    return cues


def active_cue(tl, t):
    for c in caption_cues(tl):
        if c["t0"] - 1e-6 <= t <= c["t1"]:
            return c
    return None


def collect(story, tl, cam, t):
    """Active overlays for t, with their drawable sprite and claimed box."""
    import border as _border
    stages = _border.index_stages(story, tl)
    out = []
    for b, tb in zip(story["beats"], tl["beats"]):
        if t < tb["t0"] - 2.0:
            continue
        for i, ov in enumerate(b.get("overlays") or []):
            if ov.get("_culled"):
                continue
            w = _active(ov, tb, t)
            if w is None:
                continue
            key = f"{b['id']}#{i:02d}"
            out.append(dict(ov=ov, win=w, prio=PRIO.get(ov["kind"], 30),
                            key=key, stage=stages.get(key),
                            hold=ov.get("enter") == "hold" or stagecraft.continuing(story, tl, ov)))
    out.sort(key=lambda o: (-o["prio"], o["win"][0]))
    # a pid that is already on screen from the previous beat must not be drawn
    # twice across the join, and must not play its entrance again
    return stagecraft.drop_superseded(out)


def _label_role(ov):
    """Which level of the map's hierarchy a label belongs to.

    A story may name a country without a `region` (greenland_remake: `Greenland`)
    and a feature with one (`AMAPÁ` is Brazil|Amapá), so the role is read from
    the shape of the overlay: a sub-national region is always `Country|Region`,
    an authored all-caps string is a feature or a water body.

    2026-11-19 (user: "지명 폰트 1종 통일"): an authored `face` no longer chooses
    a second typeface. A name written on the map is Cinzel Bold at one of three
    sizes; an episode that asked for Playfair here (the UK's closing `United
    Kingdom`, Darien's road names) now gets the same face and keeps only its
    role's size and ink, which is what makes the plate read as one map.
    """
    reg = str(ov.get("region") or "")
    if "|" in reg:
        return ("region", None)
    txt = str(ov.get("text") or "")
    letters = [c for c in txt if c.isalpha()]
    if letters and all(c.isupper() for c in letters):
        # an authored all-caps name is a place *inside* the map's subject — a
        # city, a river, a strait, a mountain range (KOUROU, OYAPOCK,
        # TUMUC-HUMAC) — not a country, even when the compiler resolved its
        # region for the land test
        return ("feature", None)
    return ("country", None)


def is_header(ov):
    """The editorial header: a figure with its kicker, in the top band.

    Its seat is authored, not solved. Every avoidance pass used to slide it —
    three pixels of box overlap with a country name moved `623 km / SPAIN` 213 px
    down into the middle of the frame, and another moved it a third of a frame
    left. A header is the frame's first reading: it stays where the story put it,
    and the name underneath is the one that yields.
    """
    if ov.get("kind") != "number" or not ov.get("sub"):
        return False
    pos = ov.get("pos") or [0.5, 1.0]
    try:
        return float(pos[1]) < 0.34
    except (TypeError, ValueError, IndexError):
        return False


def _label_sprite(text, fs, col, face_name, tracking=0.015, stroke=None, shadow=None):
    """One- or two-line label sprite (the reference stacks `Northern/Ireland`).

    Two shadows and (optionally) a hairline outline do the work: the tight
    shadow seals the silhouette on bright land, the soft one lifts the word off
    the plate. 2026-11-19: the outline is off by default — a country name is
    seated by shadow, not wrapped in a black keyline.
    """
    shadow = shadow or TWO_TIER
    if stroke is None:
        stroke = max(1, int(round(fs * 0.020)))
    tr = tracking
    if "\n" not in text:
        return _sprite(text, fs, col, face_name, stroke, shadow, tr)
    parts = text.split("\n")
    sprs = [_sprite(p, fs, col, face_name, stroke, shadow, tr) for p in parts]
    # 줄 간격: 각 줄 스프라이트의 위아래에는 그림자 여백(pad)이 같이 들어 있다.
    # 그 여백을 그대로 이어 붙이면 `Northern` 과 `Ireland` 사이가 한 줄만큼
    # 벌어져 두 낱말로 읽힌다. 폰트 메트릭의 잉크 높이를 빼서 pad 를 구하고,
    # 그 두 배를 상쇄한 뒤 줄바꿈 간격만 남긴다.
    try:
        asc, desc = _font_px(face_name, fs).getmetrics()
        pad = max(0, int((sprs[0].height - (asc + desc)) / 2))
    except Exception:                                             # noqa: BLE001
        pad = 0
    gap = -2 * pad + int(round(fs * 0.16))
    w = max(sp.width for sp in sprs)
    h = sum(sp.height for sp in sprs) + gap * (len(sprs) - 1)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    im._pad = max(_ink_pad(sp) for sp in sprs)
    y = 0
    for sp in sprs:
        im.alpha_composite(sp, (int((w - sp.width) / 2), y))
        y += sp.height + gap
    return im


def _fit_fs(text, fs, face_name, tracking, max_w):
    """Largest size at which `text` still fits `max_w` px (font metrics, no guess).

    A stacked label fits by its longest line — and a newline must never reach
    `getlength()` (raqm throws on it), so the string is measured line by line.
    """
    try:
        f = _font_px(face_name, fs)
    except Exception:                                             # noqa: BLE001
        return fs
    w = 0.0
    for line in str(text).split("\n"):
        w = max(w, sum(f.getlength(c) for c in line)
                + tracking * fs * max(0, len(line) - 1))
    if w <= max_w or w <= 1:
        return fs
    return max(6, fs * max_w / w)


def _fit_sprite(text, fs, max_w, build, face_name=None, tracking=0.0,
                floor=14.0, tries=6):
    """Largest size at which the sprite that is actually drawn fits `max_w`.

    `_fit_fs` only reads font metrics; the drawn sprite also carries the stroke
    and the shadow padding, so the first guess can still be a few pixels wide.
    The loop re-measures the real sprite and converges in one or two passes.
    Nothing is ever returned wider than `max_w`.
    """
    if face_name:
        fs = _fit_fs(text, fs, face_name, tracking, max_w)
    spr = None
    for _ in range(tries):
        if fs < floor:
            return None
        spr = build(fs)
        if spr.width <= max_w:
            return spr
        fs = max(floor * 0.5, fs * max(0.5, max_w / max(1, spr.width)) * 0.995)
    return spr


def _text_for_main(ov, cam, scale=1.0, fit_w=None):
    kind = ov["kind"]
    if kind == "wordmark":
        # The wordmark is set against the map's own zoom (the reference dives out
        # of a super-tight crop of it), but it may never run off the frame: the
        # 0.15-0.6 s hook used to clip `…d Kin…` on both sides at hd 4.7. The
        # size is the camera's natural size, capped at WORDMARK_MAX_W of the
        # frame width — measured on the sprite that is actually drawn (font
        # metrics alone left the `U` touching the left edge at 0.25 s).
        #
        # `bleed` used to opt out of the cap entirely, and that is exactly what
        # broke the Darién wordmark: at 7.4 s the camera sits at hd 4.6, so the
        # authored 0.46 H became ~900 px and `Darién Gap` was drawn 5 405 px
        # wide — five frame widths, with only `én` landing inside the frame
        # (IMG_2282). A wordmark the viewer cannot read is a defect, not a
        # style: `bleed` now only chooses the reference's frame-wide *look*
        # (Archivo Black, hairline stroke, largest size that fits the safe
        # width). The whole word fits inside 0.88 W on one line — 950 px at
        # 1080 wide — so the mark still reads as frame-wide type.
        hd_ref = 4.7
        fs = float(ov.get("fs") or ov.get("size_h", 0.31) * H) * hd_ref / cam.hd * scale
        tr = -0.012
        col = tuple(ov.get("col", (248, 240, 222)))
        grad = None if col != (248, 240, 222) else ((252, 247, 234), (223, 205, 173))
        bleed = bool(ov.get("bleed"))
        face_name = ov.get("face", "archivo_black" if bleed else "playfair_black")
        max_w = WORDMARK_MAX_W * W

        def _build(size, _face=face_name, _bleed=bleed):
            return _sprite(ov["text"], size, col, _face,
                           max(1, int(round(size * 0.012))) if _bleed else 0,
                           TWO_TIER, tracking=tr, grad=grad)

        return _fit_sprite(ov["text"], fs, max_w, _build, face_name, tr)
    if kind == "label":
        # A name on the map is set by its place in the hierarchy, not by the
        # weight the compiler happened to pick: country (Cinzel, tracked),
        # sub-national region and features/water (Playfair Italic). An authored
        # `face` still wins — the UK's closing `United Kingdom` asks for
        # Playfair, Darien's jungle roads for the italic.
        role, face = _label_role(ov)
        dark = ov.get("_ink") == "dark"
        sh = SH_LIGHT if dark else TWO_TIER
        if ov.get("_seat"):
            # A name whose box straddles a fill edge (Belgium on its mustard, half
            # of the word on the satellite) keeps *one* ink for both halves, so it
            # is seated harder instead of being right for one side only.
            sh = (list(SH_LIGHT) + [{"dx": 0, "dy": 0, "blur": 9.0,
                                     "col": (255, 250, 238), "alpha": 118}]) if dark else \
                 (list(TWO_TIER) + [{"dx": 0, "dy": 0, "blur": 9.0,
                                     "col": (0, 0, 0), "alpha": 96}])
        if face:
            fs = LABEL_FS * float(ov.get("fs", 1.0)) * scale
            col = tuple(ov.get("col", DARK_INK if dark else (250, 245, 235)))
            tr = 0.015 if face.startswith("montserrat") else 0.03
            stroke = None if face.startswith("montserrat") else 0
            build = lambda s, _c=col, _f=face, _t=tr, _s=stroke, _sh=sh: _label_sprite(  # noqa: E731
                str(ov["text"]), s, _c, _f, _t, _s, _sh)
        else:
            stroke = 0
            face, tr, size_k, col = LABEL_ROLE[role]
            fs = LABEL_FS * float(ov.get("fs", 1.0)) * size_k * scale
            col = tuple(ov.get("col", DARK_INK if dark else col))
            build = lambda s, _c=col, _f=face, _t=tr, _sh=sh: _label_sprite(  # noqa: E731
                str(ov["text"]), s, _c, _f, _t, 0, _sh)
        # A stacked label is sized by its longest line and nothing capped it: the
        # UK's closing `United Kingdom / of Great Britain / and Northern
        # Ireland` (fs 1.45) ran 32 px off both edges at 74.9 s. Same safe width
        # as every other text element.
        #
        # 2026-11-19: a name that has a country to sit in (`fit_w`, from
        # labels_v2.band_width) is set to that width — tracking *first*, because
        # the open Cinzel setting is what made `FRANCE` wider than France, and the
        # size only after that. The tracking is relaxed to the floor before a
        # single pixel of size is given up, so the name stays as legible as the
        # framing allows.
        max_w = TEXT_MAX_W * W
        if fit_w:
            max_w = min(max_w, float(fit_w))
            if role == "country" and not ov.get("col"):
                probe = build(fs)
                if probe is not None and probe.width > max_w:
                    tight = min(tr, LABEL_FIT_TRACK)
                    build = (lambda s, _c=col, _f=face, _t=tight, _s=stroke, _sh=sh:  # noqa: E731
                             _label_sprite(str(ov["text"]), s, _c, _f, _t, _s, _sh)) if face else \
                            (lambda s, _c=col, _f=face, _t=tight, _sh=sh:  # noqa: E731
                             _label_sprite(str(ov["text"]), s, _c, _f, _t, 0, _sh))
                    tr = tight
        return _fit_sprite(str(ov["text"]), fs, max_w, build, face, tr)
    if kind == "display":
        fs = ov.get("size_h", 0.08) * H * scale
        col = tuple(ov.get("col", (248, 240, 222)))
        face_name = ov.get("face", "playfair_bold")
        grad = ((253, 248, 235), (226, 208, 176))
        build = lambda s: _sprite(ov["text"], s, col, face_name, 0, TWO_TIER,  # noqa: E731
                                  tracking=-0.014, grad=grad)
        # `ARMED GANGS` at 51.8 s was 1 114 px wide — 60 px off each edge, the
        # same clipping the wordmark had. Display type takes the same cap.
        return _fit_sprite(ov["text"], fs, TEXT_MAX_W * W, build, face_name, -0.014)
    if kind == "number":
        # A numeral here is a cartouche mark on the map, not a UI badge: serif,
        # tracked open, white with a hairline, no colour plate behind it.
        # The cartouche is fitted to the same 0.88 W cap as display type: a
        # counted `$15,000,000` used to run off the left edge. An authored
        # `face` keeps its own size (no NUMBER_SCALE).
        face = ov.get("face") or NUMBER_FACE
        scale_n = 1.0 if ov.get("face") else NUMBER_SCALE
        fs = ov.get("size_h", 0.08) * H * scale * scale_n
        col = tuple(ov.get("col") or CREAM)
        grad = ((253, 248, 235), (228, 210, 178)) if col == CREAM else None
        # A serif numeral sitting on the satellite is sealed by its shadows, not
        # by a black keyline: one hairline pixel only where the ink is white
        # (the inverse cream plate), so the counters never fill in.
        def _build(size, _col=col, _grad=grad, _face=face):
            stroke = max(1, int(round(size * 0.008))) if _col == (255, 255, 255) else 0
            sh = TWO_TIER
            if ov.get("_halo"):
                # A numeral that lands on a colour fill needs contrast, but not a
                # black plate behind it: a wide soft shadow seats the cream ink
                # on the fill the way the plate did, without drawing a box.
                sh = list(TWO_TIER) + [{"dx": 0, "dy": 0,
                                        "blur": max(6.0, size * 0.085),
                                        "col": (0, 0, 0), "alpha": 132}]
            return _sprite(ov["text"], size, _col, _face, stroke, sh,
                           tracking=0.02, grad=_grad)
        # bleed: the reference lets a year run off the frame on purpose
        if ov.get("bleed"):
            return _build(fs)
        return _fit_sprite(ov["text"], fs, TEXT_MAX_W * W, _build, face, 0.02)
    if kind == "capital":
        # A city marker is the smallest name on the plate and the most open: the
        # same Cinzel as every other name, so a capital and a country are two
        # sizes of one typeface (2026-11-19).
        fs = CAPITAL_FS * scale
        dark = ov.get("_ink") == "dark"
        return _sprite(ov["text"], fs,
                       tuple(ov.get("col") or (DARK_INK if dark else (250, 244, 230))),
                       ov.get("face", CAPITAL_FACE), 0,
                       SH_LIGHT if dark else TWO_TIER, tracking=0.16)
    if kind == "chip":
        # A kicker line, not a button: Cinzel caps, tracked open, cream ink and
        # the same two shadows as every other word on the map. It takes the same
        # 0.88 W cap as every other text element: a figure converted into a
        # kicker (`THE LONGEST BORDER`) inherits the figure's size and ran 300 px
        # off both edges at 32.4 s.
        fs = ov.get("size_h", 0.030) * H * scale
        face_c = ov.get("face", "cinzel_bold")
        return _fit_sprite(str(ov["text"]), fs, TEXT_MAX_W * W,
                           lambda s, _c=tuple(ov.get("col") or CREAM), _f=face_c:
                           _sprite(str(ov["text"]), s, _c, _f, 0, TWO_TIER, tracking=0.095),
                           face_c, 0.095)
    return None


# A number on its own (`BILLIONS` at 30.3 s) tells the viewer nothing: what is
# counted, and in what? Display, wordmark and number devices draw their `sub`
# line (unit / subject — the compiler derives it, see autodirect.NUMBER_CONTEXT)
# under the main type, as one sprite so layout and QC see one box.
SUB_FACE = "montserrat_medium"
SUB_COL = (246, 239, 224)
_SUB_CACHE = OrderedDict()


def _gold_rule(w_px, thickness=1.0):
    """A hairline editorial rule: 1 px of gold with a whisper of shadow under it.

    It is what replaced the black pill: the main figure, a short rule, then the
    tracked kicker. At 1080 wide the rule runs 60-90 px, never the full width of
    the type — it punctuates, it does not underline.
    """
    w = max(8, int(round(w_px)))
    pad = 6
    im = Image.new("RGBA", (w + 2 * pad, int(thickness) + 2 * pad + 2), (0, 0, 0, 0))
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rectangle([pad, pad + 1, pad + w - 1, pad + 1 + thickness - 1],
                fill=GOLD + (235,))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(0.6)))
    d2 = ImageDraw.Draw(im)
    d2.rectangle([pad, pad + 1, pad + w - 1, pad + thickness], fill=GOLD + (248,))
    d2.line([(pad + 2, pad + thickness + 2), (pad + w - 3, pad + thickness + 2)],
            fill=(0, 0, 0, 110), width=1)
    im._pad = pad
    return im


def _with_sub(spr, ov):
    # Up to two sub lines: `sub` is the unit / subject, `sub2` lets the compiler
    # fold a second top-frame pill into the same reading instead of stacking a
    # second dark pill over the map (france_brazil 41-45 s / 60-62 s).
    subs = [str(ov.get("sub") or "").strip(), str(ov.get("sub2") or "").strip()]
    subs = [s for s in subs if s]
    if not subs:
        return spr
    if spr is None:
        return spr
    # A sentence parked under a digit is a second caption. It blows the box
    # up until the digits pile on top of each other. A unit ("THE NORTH",
    # "b/d") stays. A clause does not.
    if ov.get("kind") == "number":
        # `sub` is a unit ("THE NORTH", "b/d"); a clause does not qualify. A
        # compiled `sub2` is a tag the compiler folded into this reading
        # ("CLAIMED BY FRANCE"), not a sentence, so it may run a little longer.
        keep = []
        for i, sub in enumerate(subs):
            if len(sub.split()) <= (4 if i == 1 else 2):
                keep.append(sub)
        subs = keep
        if not subs:
            return spr
    rule_on = bool(ov.get("rule", True)) and ov.get("kind") in ("number", "display", "chip")
    key = (id(spr), spr.width, spr.height, tuple(subs), rule_on)
    hit = _SUB_CACHE.get(key)
    if hit is not None:
        return hit
    p1 = _ink_pad(spr)
    ink_h = max(1, spr.height - 2 * p1)
    fs = min(56.0, max(34.0, ink_h * 0.32))
    sub_sh = [{"dx": 0, "dy": 1, "blur": 1.5, "col": (0, 0, 0), "alpha": 200},
              {"dx": 0, "dy": 5, "blur": 9.0, "col": (0, 0, 0), "alpha": 108}]
    lines = []
    for sub in subs:
        s2 = _sprite(sub, fs, SUB_COL, SUB_FACE, 0, sub_sh, tracking=0.14)
        p2 = _ink_pad(s2)
        while s2.width - 2 * p2 > TEXT_MAX_W * W and fs > 24:
            fs *= 0.9
            s2 = _sprite(sub, fs, SUB_COL, SUB_FACE, 0, sub_sh, tracking=0.14)
            p2 = _ink_pad(s2)
        lines.append((s2, p2))
    rule_w = min(90.0 * W / 1080.0, max(60.0 * W / 1080.0, 0.55 * spr.width))
    rule = _gold_rule(rule_w) if rule_on else None
    gap = max(6, int(fs * 0.30))
    rule_h = (rule.height - 2 * rule._pad) if rule is not None else 0
    line_h = max(1, int(round(fs * 1.16)))
    extra = (gap + rule_h) if rule is not None else 0
    h = int(spr.height - p1 + extra + len(lines) * (gap + line_h))
    w = max([spr.width] + [l[0].width for l in lines] + ([rule.width] if rule is not None else []))
    im = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    im.alpha_composite(spr, ((int(w) - spr.width) // 2, 0))
    y = spr.height - p1
    pad = p1
    if rule is not None:
        # the rule sits in the gap between the figure and the kicker
        im.alpha_composite(rule, (int((w - rule.width) / 2),
                                 int(y + gap - rule._pad)))
        y += gap + rule_h
    for s2, p2 in lines:
        im.alpha_composite(s2, ((int(w) - s2.width) // 2, int(y + gap - p2)))
        y += gap + line_h
        pad = min(pad, p2)
    im._pad = pad
    _SUB_CACHE[key] = im
    while len(_SUB_CACHE) > 48:
        _SUB_CACHE.popitem(last=False)
    return im


def _text_for(ov, cam, scale=1.0, fit_w=None):
    spr = _text_for_main(ov, cam, scale, fit_w)
    # a chip takes a sub line too: the compiler folds a second top-frame pill
    # into the first one's `sub2` instead of stacking a second dark pill
    if ov.get("kind") in ("display", "wordmark", "number", "chip") and (ov.get("sub") or ov.get("sub2")):
        return _with_sub(spr, ov)
    return spr


def _stack_lines(ov, cam, scale, text):
    """The same label set as a two-line block (narrow countries, per labels_v2)."""
    if not text:
        return None
    try:
        return _text_for(dict(ov, text=text), cam, scale)
    except Exception:                                             # noqa: BLE001
        return None


SCALES = (1.0, 0.88, 0.76, 0.65, 0.55)
CAP_SIDES = ((1, 0), (-1, 0), (0.0, -1.2), (0.0, 1.2), (1, -0.6), (-1, 1.0))


def _clear_dots(planned, cam):
    """No name is ever written over a capital's dot, and no name over another.

    The dot is fixed on its town while the words around it are placed, so a label
    planned *before* the towns (france_brazil `THE BRIDGE`, 47.6-49.6 s) could
    still take the pixel the dot lands on. This runs last: every name that lands
    on a dot (or, after stepping off it, on another name) is re-seated by trying
    the box-sized offsets around its anchor and taking the first that is clear of
    every dot and every other word at every sample of its window.
    """
    dots = []
    for pl in planned:
        dg = pl.get("dot")
        if dg and pl["ov"].get("kind") in ("capital", "pin"):
            dots.append((dg, pl["win"]))
    if not dots:
        return
    others = [pl for pl in planned
              if pl["ov"].get("kind") in ("label", "capital", "number", "display", "chip")]
    for pl in others:
        ov = pl["ov"]
        if ov.get("kind") == "capital" or is_header(ov):
            continue
        if ov.get("kind") == "label" and ov.get("region"):
            # a country's own name is held to its country (TEXT_ON_LAND): moving
            # it to dodge a dot is how `Belgium` ended up 13 % on Belgium
            continue
        win = pl["win"]
        spr = pl.get("spr")

        def hits(off):
            n = 0
            for t in _sample_times(win[0], win[1], 5):
                ct = cam.at(t)
                x, y = _plan_anchor(pl, ct, t)
                bx = _plan_box(ov, spr, x + off[0], y + off[1])
                if bx[0] < 6 or bx[2] > W - 6 or bx[1] < 6 or bx[3] > H - 6:
                    n += 2
                for dg, dw in dots:
                    if not _plan_window_overlap(win, dw):
                        continue
                    dxx, dyy = ct(float(dg[0]), float(dg[1]))
                    if bx[0] - 5 <= dxx <= bx[2] + 5 and bx[1] - 5 <= dyy <= bx[3] + 5:
                        n += 3
                for op in others:
                    if op is pl or not _plan_window_overlap(win, op["win"]):
                        continue
                    ob = _plan_box(op["ov"], op.get("spr"), *_plan_anchor(op, ct, t))
                    if labels_v2.overlap(bx, [ob]) > 0:
                        n += 1
            return n

        base = pl.get("off") or (0.0, 0.0)
        if hits(base) == 0:
            continue
        bx = _plan_box(ov, spr, *cam.at(0.5 * (win[0] + win[1]))(
            *_plan_anchor(pl, cam.at(0.5 * (win[0] + win[1])), 0.5 * (win[0] + win[1]))))
        bw = max(24.0, bx[2] - bx[0])
        bh = max(18.0, bx[3] - bx[1])
        best = (hits(base), base)
        for dx, dy in ((0, -1.0), (0, 1.0), (-1.25, 0), (1.25, 0), (0, -1.9), (0, 1.9),
                       (-1.25, -1.0), (1.25, 1.0), (-1.25, 1.0), (1.25, -1.0),
                       (0, -2.8), (0, 2.8)):
            off = (round(base[0] + dx * bw, 1), round(base[1] + dy * bh, 1))
            h = hits(off)
            if h < best[0]:
                best = (h, off)
            if h == 0:
                break
        pl["off"] = best[1]


def _capital_anchor(ov, spr, cam, dot):
    """Put a capital's text on the side of the dot that stays on its own land.

    Edinburgh sits on the east coast: the first pass wrote the name straight out
    over the North Sea (13.41 s). The side is chosen by measuring the box
    against the region polygon instead of trusting a hand-set dx.
    """
    dot = (dot[0], dot[1])
    region = ov.get("region")
    best = None
    for k, (sx, sy) in enumerate(CAP_SIDES):
        if sx > 0:
            x = dot[0] + spr.width * 0.5 + 32 + float(ov.get("dx", 0.0))
        elif sx < 0:
            x = dot[0] - spr.width * 0.5 - 32 + float(ov.get("dx", 0.0))
        else:
            x = dot[0] + float(ov.get("dx", 0.0))
        y = dot[1] + (spr.height * 1.05 if sy > 0 else -spr.height * 1.05 if sy < 0 else 0) \
            + float(ov.get("dy", 0.0)) * (0 if region else 1)
        b = _center(spr, x, y)
        share = labels_v2.share_box(region, b, cam) if region else 1.0
        if best is None or share > best[0]:
            best = (share, x, y)
        if share >= 0.72:
            return x, y
    return best[1], best[2]


def _nudge(box, claimed, allow_lead=False):
    """Nearest free spot for a box whose own anchor is taken.

    The old pass dropped the text ("a device owns these pixels"), which is how
    `Wales` (06.5 s), `Ireland` (53.6 s), `own laws` (39.9 s) and `titles`
    (58.3 s) came out at 0.00 s — four overlays authored, paid for in the
    timeline, and never seen. A label may step aside by up to ~1.6 box widths
    before it is allowed to disappear; the caller draws a leader line back to
    its point when it has moved.
    """
    w = box[2] - box[0]
    h = box[3] - box[1]
    steps = [(0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1),
             (0, -1.7), (0, 1.7), (-1.5, 0), (1.5, 0), (-1.4, -1.4), (1.4, -1.4),
             (-1.4, 1.4), (1.4, 1.4)]
    best = None
    for sx, sy in steps:
        nx = box[0] + sx * w * 0.62
        ny = box[1] + sy * h * 0.95
        nb = (nx, ny, nx + w, ny + h)
        if nb[0] < 10 or nb[2] > W - 10 or nb[1] < 10 or nb[3] > H - 10:
            continue
        ov = labels_v2.overlap(nb, claimed)
        if ov <= 0.05:
            return nb
        if best is None or ov < best[0]:
            best = (ov, nb)
    return None


FREE_LAND = ("England", "Scotland", "Wales", "Northern Ireland", "Ireland")
_POS_CHOICE = {}


def _land_share(box, cam):
    tot = 0.0
    for name in FREE_LAND:
        try:
            tot += labels_v2.share_box(name, box, cam) or 0.0
        except Exception:                                         # noqa: BLE001
            pass
    return min(1.0, tot)


def _free_pos(ov, spr, cam, claimed, t):
    """Pick, once, the on-screen spot where a big display word covers least.

    `four` used to sit at a fixed 0.5/0.3 and landed across Scotland's coast and
    the Highlands (10.10 s). Candidates are scored by the share of the box that
    falls on one of the five nations' land plus the share already claimed by a
    higher-priority box, and the winner is kept for the element's whole life so
    the word does not hop between frames as the camera moves.
    """
    k = id(ov)
    if k in _POS_CHOICE:
        return _POS_CHOICE[k]
    cands = ov.get("pos_cands") or [(0.5, 0.22), (0.28, 0.30), (0.72, 0.30),
                                    (0.5, 0.42), (0.26, 0.16), (0.74, 0.16),
                                    (0.34, 0.46), (0.66, 0.46)]
    best = None
    for c in cands:
        px, py = float(c[0]), float(c[1])
        x, y = W * px, H * py
        box = _center(spr, x, y)
        if box[0] < 12 or box[2] > W - 12 or box[1] < 12 or box[3] > H - 12:
            cost = 9.0
        else:
            cost = labels_v2.overlap(box, claimed) * 4.0 + _land_share(box, cam)
        if best is None or cost < best[0]:
            best = (cost, x, y)
    _POS_CHOICE[k] = (best[1], best[2])
    return _POS_CHOICE[k]


_STICKY = {}

DEVICE_KINDS = {"flag_card", "hex_badge", "chip", "quote", "prop", "blast", "eyes",
                "inset", "archive", "beacon", "rider"}


def _sticky_get(ov, spr, cam, claimed):
    """Where this label stood last frame, re-projected on the map.

    Re-searching the polygon every frame made a label that lost one candidate
    flicker on and off (`Ireland`, 53.6-56.8 s: on in bursts, missing 75 of its
    98 frames). A label is pinned in lon/lat by its first placement and only
    re-searched when something higher-priority actually takes its pixels.
    """
    st = _STICKY.get(id(ov))
    if not st:
        return None
    lon, lat, lead = st
    x, y = cam(lon, lat)
    box = _center(spr, x, y)
    if box[0] < 10 or box[2] > W - 10 or box[1] < 10 or box[3] > H - 10:
        return None
    if labels_v2.overlap(box, claimed) > 0.10:
        return None
    return (x, y), lead


def _sticky_put(ov, cam, x, y, lead):
    try:
        lon, lat = stage.unproject(cam, x, y)
    except Exception:                                             # noqa: BLE001
        return
    _STICKY[id(ov)] = (lon, lat, lead)


def _nudge(box, claimed, margin=10.0):
    """Nearest free spot for a box whose own anchor is taken.

    The old pass dropped the text ("a device owns these pixels"), which is how
    `Wales` (06.5 s), `Ireland` (53.6 s), `own laws` (39.9 s) and `titles`
    (58.3 s) came out at 0.00 s — four overlays authored, paid for in the
    timeline, and never seen. The search is a distance-ordered grid so a label
    boxed in at the frame edge can still slide a few hundred pixels out.
    """
    w = box[2] - box[0]
    h = box[3] - box[1]
    x0 = min(max(box[0], margin), W - margin - w)
    y0 = min(max(box[1], margin), H - margin - h)
    cands = []
    for sy in (-2.4, -1.8, -1.2, -0.6, 0.0, 0.6, 1.2, 1.8, 2.4):
        for sx in (-2.8, -2.1, -1.4, -0.7, 0.0, 0.7, 1.4, 2.1, 2.8):
            cands.append((abs(sx) * 1.0 + abs(sy) * 1.4, sx, sy))
    cands.sort()
    for _, sx, sy in cands:
        nx = x0 + sx * w * 0.55
        ny = y0 + sy * h * 0.85
        nb = (nx, ny, nx + w, ny + h)
        if nb[0] < margin or nb[2] > W - margin or nb[1] < margin or nb[3] > H - margin:
            continue
        if labels_v2.overlap(nb, claimed) <= 0.05:
            return nb
    return None


def _shift_device(it, avoid, claimed):
    """Move a device a little so the text it landed on can be read.

    A flag card, badge or chip claims pixels first because it is the louder
    object, but when it sits exactly where a label has to be — the Irish flag
    over Ireland at 53.6 s, the `One passport` chip over the four capitals at
    13.5 s — the answer is to separate them, not to delete the label.
    """
    box = it["box"]
    w = box[2] - box[0]
    h = box[3] - box[1]
    others = [b for b in claimed if b is not box]
    for sx, sy in ((0, 1), (0, -1), (1, 0), (-1, 0), (0, 2), (0, -2),
                   (1, 1), (-1, -1), (1, -1), (-1, 1), (0, 3), (0, -3)):
        nx = box[0] + sx * w * 0.62
        ny = box[1] + sy * h * 0.55
        nb = (nx, ny, nx + w, ny + h)
        if nb[0] < 8 or nb[2] > W - 8 or nb[1] < 8 or nb[3] > H - 8:
            continue
        if labels_v2.overlap(nb, others) > 0.05:
            continue
        if labels_v2.overlap(nb, [avoid]) > 0.05:
            continue
        for i, b in enumerate(claimed):
            if b is box:
                claimed[i] = nb
                break
        it["box"] = nb
        it["anchor"] = ((nb[0] + nb[2]) / 2, (nb[1] + nb[3]) / 2)
        it["shifted"] = True
        return True
    return False


def _make_room(region, spr, cam, claimed, placed):
    """Shift the devices sitting on this region's own label spot, if it helps."""
    g = labels_v2.main_mass(region)
    if g is None:
        return False
    p0 = g.representative_point()
    x, y = cam(p0.x, p0.y)
    want = _center(spr, x, y)
    hits = [it for it in placed
            if it["ov"]["kind"] in DEVICE_KINDS
            and labels_v2.overlap(it["box"], [want]) > 0.02]
    hits.sort(key=lambda it: -labels_v2.overlap(it["box"], [want]))
    moved = 0
    for it in hits[:2]:
        if _shift_device(it, want, claimed):
            moved += 1
    return moved > 0


def _region_search(ov, spr, cam, claimed):
    best = None
    for sc in SCALES:
        cand = spr if sc == 1.0 else _text_for(ov, cam, sc)
        if cand is None:
            continue
        got = labels_v2.place(ov["region"], cand, cam, claimed)
        if got is None:
            continue
        if best is None or got[3] > best[2][3]:
            best = (cand, got, got)
        if got[3] >= labels_v2.FIT:
            best = (cand, got, got)
            break
    return best


FREE_LAND = ("England", "Scotland", "Wales", "Northern Ireland", "Ireland")
_POS_CHOICE = {}


def _land_share(box, cam):
    tot = 0.0
    for name in FREE_LAND:
        try:
            tot += labels_v2.share_box(name, box, cam) or 0.0
        except Exception:                                         # noqa: BLE001
            pass
    return min(1.0, tot)


def _free_pos(ov, spr, cam, claimed, t):
    """Pick, once, the on-screen spot where a big display word covers least.

    `four` used to sit at a fixed 0.5/0.3 and landed across Scotland's coast and
    the Highlands (10.10 s). Candidates are scored by the share of the box that
    falls on one of the five nations' land plus the share already claimed by a
    higher-priority box, and the winner is kept for the element's whole life so
    the word does not hop between frames as the camera moves.
    """
    k = id(ov)
    if k in _POS_CHOICE:
        return _POS_CHOICE[k]
    cands = ov.get("pos_cands") or [(0.5, 0.22), (0.28, 0.30), (0.72, 0.30),
                                    (0.5, 0.42), (0.26, 0.16), (0.74, 0.16),
                                    (0.34, 0.46), (0.66, 0.46)]
    best = None
    for c in cands:
        px, py = float(c[0]), float(c[1])
        x, y = W * px, H * py
        box = _center(spr, x, y)
        if box[0] < 12 or box[2] > W - 12 or box[1] < 12 or box[3] > H - 12:
            cost = 9.0
        else:
            cost = labels_v2.overlap(box, claimed) * 4.0 + _land_share(box, cam)
        if best is None or cost < best[0]:
            best = (cost, x, y)
    _POS_CHOICE[k] = (best[1], best[2])
    return _POS_CHOICE[k]


# ------------------------------------------------------------------ layout plan
#
# The v1-v3 layout pass solved placement *per frame*: at every one of 30 frames a
# second it re-ran the collision search and took whatever candidate came out on
# top. As soon as the camera moved or a chip appeared, the winning candidate
# changed and the same word was suddenly somewhere else (measured on 0-15 s:
# 7 elements teleporting, 53 times, worst 200 px in one frame — `one passport`
# at 02.00 s, the four capitals at 13-14.6 s, `four` at 09.37 s).
#
# v4 decides once, before the first frame, and then never moves anything:
#
#   * every element is planned in priority order over its WHOLE lifetime,
#   * a candidate is scored against every higher-priority element that will be on
#     screen at any moment of that lifetime (so a label that will be overlapped
#     later is placed clear of it from its first frame instead of being pushed
#     aside later),
#   * the result is stored as a geo anchor (lon/lat) for anything that belongs to
#     the terrain, or as a screen point for a fixed-position device, and the
#     renderer only projects it — the text rides the map, it never re-solves.
#
# Text that is anchored to the map is what makes the label move with the coast it
# names; sub-pixel projection (gv2.paste) keeps that motion from stepping.

_PLAN = {}
_PLAN_KEYS = {}
_PLAN_FOR = None


def overlay_key(story):
    m = {}
    for b in story["beats"]:
        for i, ov in enumerate(b.get("overlays") or []):
            m[id(ov)] = f"{b['id']}#{i:02d}"
    return m


def _plan_box(ov, spr, x, y):
    """Box a planned element claims at a position (matches draw_overlays)."""
    kind = ov["kind"]
    if kind == "hex_badge":
        w = float(ov["size_w"]) * W / 2.0
        return (x - w, y - w, x + w, y + w)
    if kind == "flag_card":
        w = float(ov.get("size_w", 0.2)) * W / 2.0
        return (x - w, y - w * 1.5, x + w, y + w * 1.5)
    if kind == "crowd":
        return crowd_box(ov, x, y)
    if kind == "gauge":
        # the column plus its threshold labels, which run right of the glass
        gw, gh = gauge_size(ov)
        tw = max([len(f"{m[0]} ft  {m[1]}") for m in ov.get("marks") or [[0, ""]]]) * 46 * 0.62
        return (x - gw / 2, y - gh / 2 - gh * 0.12, x - gw / 2 + gw * 0.46 + tw, y + gh / 2)
    if kind == "pulse":
        r = float(ov.get("r", 0.12)) * W
        return (x - r, y - r, x + r, y + r)
    if kind == "prop" and premium_props.path(ov.get("icon")):
        ps = premium_props.sprite(str(ov.get("icon")), int(float(ov.get("h", 0.09)) * H),
                                  int(ov.get("yaw", 0) or 0))
        return (x - ps.width / 2, y - ps.height / 2, x + ps.width / 2, y + ps.height / 2)
    if kind in ("prop", "blast", "eyes", "beacon", "thumb", "emblem"):
        h = float(ov.get("h", ov.get("size", 0.08))) * H
        return (x - h, y - h, x + h, y + h)
    if kind == "magnifier":
        r = float(ov.get("r", 0.18)) * min(W, H)
        return (x - r, y - r, x + r * 1.8, y + r * 1.8)
    if kind == "number" and spr is not None:
        # The sprite's shadow padding is taller than the digit. The occlusion
        # gate uses this box, so it has to be the ink, not the padding. The ink
        # is taken from the whole sprite, not its last band: a header with a
        # rule and a kicker line puts the kicker in that band, and the box then
        # sat a third of a frame left of the type it was measuring.
        ink = spr.getchannel("A").point(lambda p: 255 if p > 40 else 0)
        bb = ink.getbbox()
        if bb:
            return (x - spr.width / 2 + bb[0], y - spr.height / 2 + bb[1],
                    x - spr.width / 2 + bb[2], y - spr.height / 2 + bb[3])
    if spr is None:
        return (x - 10, y - 10, x + 10, y + 10)
    p = _ink_pad(spr)
    if p:
        return (x - spr.width / 2 + p, y - spr.height / 2 + p,
                x + spr.width / 2 - p, y + spr.height / 2 - p)
    return _center(spr, x, y)


def _plan_anchor(pl, cam_t, t=None):
    if pl["mode"] == "screen":
        ox, oy = pl.get("off") or (0.0, 0.0)
        return pl["x"] + ox, pl["y"] + oy
    if pl["mode"] == "path":
        tt = 0.5 * (pl["win"][0] + pl["win"][1]) if t is None else t
        ps = stage.pose(pl["ov"], cam_t, tt, pl["win"][0], pl["win"][1])
        return (ps[0], ps[1]) if ps else (-9999.0, -9999.0)
    ov = pl.get("ov") or {}
    if ov.get("kind") == "prop" and (ov.get("track") or {}).get("pts") and t is not None:
        lon, lat, _heading = staging.ride_pose(ov["track"]["pts"], t, pl["win"][0], ov["track"])
        x, y = cam_t(lon, lat)
    else:
        x, y = cam_t(pl["lon"], pl["lat"])
    if pl.get("off"):
        return x + pl["off"][0], y + pl["off"][1]
    return x, y


def _plan_window_overlap(a, b):
    return not (a[1] < b[0] or b[1] < a[0])


def _sample_times(a, b, n=9):
    if b - a < 1e-6:
        return [a]
    return [a + (b - a) * i / (n - 1) for i in range(n)]


_LINES = []          # (overlay, (a, b)) of every route / pipeline, for occlusion
_GLYPHS = []         # (overlay, (a, b)) of every pathtext glyph run
_FIXED = []          # (box, (a, b)) of screen-placed furniture + the caption band
_MEASURE_LOCK = {}   # key -> {"ang", "u", "side"}: one reading, one attitude


def _merc_pt(lon, lat):
    """(x, y) in the renderer's Mercator units, y growing downward."""
    lon, lat = float(lon), float(lat)
    l = max(-85.0, min(85.0, lat))
    x = (lon + 180.0) / 360.0 * 8192.0
    y = (1.0 - math.log(math.tan(math.radians(l)) + 1.0 / math.cos(math.radians(l))) / math.pi) \
        / 2.0 * 8192.0
    return x, y


def _path_axis(pts):
    """The whole path's main axis, in radians (screen convention).

    2026-11-19: `_place_measure_labels` re-derived the label's angle from the
    *clipped* screen end points every frame, so as the camera zoomed the two ends
    fell out of frame one at a time and `623 km` rotated 90 deg between 6.0 and
    7.5 s. The attitude of a reading is a property of the geography, not of the
    crop: it is fixed once, from the full geo path.
    """
    m = [_merc_pt(p[0], p[1]) for p in (pts or [])]
    if len(m) < 2:
        return 0.0
    n = len(m)
    mx = sum(p[0] for p in m) / n
    my = sum(p[1] for p in m) / n
    sxx = sum((p[0] - mx) ** 2 for p in m)
    syy = sum((p[1] - my) ** 2 for p in m)
    sxy = sum((p[0] - mx) * (p[1] - my) for p in m)
    ang = 0.5 * math.atan2(2.0 * sxy, sxx - syy)
    vx, vy = m[-1][0] - m[0][0], m[-1][1] - m[0][1]
    if math.cos(ang) * vx + math.sin(ang) * vy < 0:
        ang += math.pi
    # a reading is never set upside down
    if ang > math.pi / 2:
        ang -= math.pi
    elif ang < -math.pi / 2:
        ang += math.pi
    return ang


def _densify(pts, step=6.0):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(d // step))
        for i in range(1, k + 1):
            u = i / k
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


def _point_at_frac(pts, frac):
    """Point at `frac` of the path's length (not of its vertex count)."""
    if len(pts) < 2:
        return pts[0]
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    total = sum(seg) or 1.0
    want = max(0.0, min(1.0, frac)) * total
    run = 0.0
    for (a, b), d in zip(zip(pts, pts[1:]), seg):
        if run + d >= want and d > 0:
            u = (want - run) / d
            return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        run += d
    return pts[-1]


def _measure_rot(ov, ang, al=1.0):
    """The reading sprite, rotated to the fixed attitude."""
    spr = _sprite(measure_reading(ov)[0], int(float(ov.get("fs", 54))),
                  _hex(ov.get("col", CREAM)), "playfair_bold", 0, TWO_TIER, 0.02)
    return spr.rotate(-math.degrees(ang), expand=True, resample=Image.BICUBIC)


def _lock_center(ov, cam, lock, rot):
    """The reading's centre for this frame: fixed u, fixed side, fixed attitude."""
    raw = [(float(p[0]), float(p[1])) for p in (ov.get("pts") or [])]
    pts = [cam(x, y) for x, y in raw]
    if len(pts) < 2:
        return _measure_label(ov, pts)[1:]
    ang = float(lock.get("ang") or 0.0)
    mx, my = _point_at_frac(_densify(pts), float(lock.get("u", 0.5)))
    nx, ny = -math.sin(ang), math.cos(ang)
    off = min(rot.width, rot.height) * 0.5 + float(ov.get("gap", 12.0))
    cx = mx + nx * off * float(lock.get("side", 1.0))
    cy = my + ny * off * float(lock.get("side", 1.0))
    cx = min(max(cx, rot.width / 2 + 8), W - rot.width / 2 - 8)
    cy = min(max(cy, rot.height / 2 + 8), gv2.CAPTION_Y - 0.055 * H - rot.height / 2)
    return rot, cx, cy


def _measure_locks(story, tl, cam, planned):
    """Pick each reading's u / side / attitude once, for its whole life.

    Scored over the whole window at the real camera, against the type already
    planned and the caption band, so the reading is not re-chosen per frame (the
    per-frame choice is what made `623 km` jump from vertical to horizontal at
    7.5 s and stutter before it).
    """
    _MEASURE_LOCK.clear()
    others = [q for q in planned if q.get("spr") is not None
              and q["ov"].get("kind") in BOX_TEXT and "lon" in q]
    for b, tb in zip(story["beats"], tl["beats"]):
        for i, ov in enumerate(b.get("overlays") or []):
            if ov.get("kind") != "measure" or not ov.get("text") or ov.get("caliper"):
                continue
            if len(ov.get("pts") or []) < 2:
                continue
            ang = _path_axis(ov["pts"])
            try:
                rot = _measure_rot(ov, ang)
            except Exception:                                     # noqa: BLE001
                continue
            a, z = _frames_of(ov, tb)
            z = z if z is not None else a + 8.0
            cap = (0.0, gv2.CAPTION_Y - 0.07 * H, float(W), float(H))
            best = None
            for u in (0.5, 0.42, 0.58, 0.34, 0.66):
                for side in (1.0, -1.0):
                    lock = {"ang": ang, "u": u, "side": side}
                    pen = 0.0
                    for t in _sample_times(a, z, 7):
                        ct = cam.at(t)
                        _r, cx, cy = _lock_center(ov, ct, lock, rot)
                        raw = [ct(float(p[0]), float(p[1])) for p in ov["pts"]]
                        want = _point_at_frac(_densify(raw), u)
                        pen += 0.0006 * max(0.0, math.hypot(cx - want[0], cy - want[1]) - 120.0)
                        bx = (cx - rot.width / 2, cy - rot.height / 2,
                              cx + rot.width / 2, cy + rot.height / 2)
                        pen += 3.0 * _box_overlap(bx, cap)
                        for q in others:
                            qw = q.get("win") or (0, 1e9)
                            if qw[1] < a or qw[0] > z:
                                continue
                            pen += labels_v2.overlap(bx, [_plan_box(q["ov"], q.get("spr"),
                                                                   *_plan_anchor(q, ct, t))])
                    if best is None or pen < best[0]:
                        best = (pen, lock)
            if best is not None:
                _MEASURE_LOCK[f"{b['id']}#{i:02d}"] = best[1]



def _build_fixed(story, tl, cam):
    """Obstacles a geo prop must step around that are not in `planned` yet:
    screen-placed gauges / chips / numbers / insets and the caption band
    (Inchon 28-32 s: a nudged landing craft under the caption and the gauge)."""
    _FIXED.clear()
    import gv2
    cap_h = 0.055 * H
    _FIXED.append(((W * 0.06, gv2.CAPTION_Y - cap_h, W * 0.94, gv2.CAPTION_Y + cap_h),
                   (0.0, float(tl.get("total", 1e9)))))
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            k = ov.get("kind")
            if not ov.get("pos") or ov.get("geo") or k not in (
                    "gauge", "chip", "number", "display", "wordmark", "quote", "inset",
                    "archive", "flag_card", "hex_badge"):
                continue
            a_, z_ = _frames_of(ov, tb)
            z_ = z_ if z_ is not None else a_ + 8.0
            x, y = W * float(ov["pos"][0]), H * float(ov["pos"][1])
            try:
                spr = _text_for(ov, cam.at(0.5 * (a_ + z_))) if k in TEXT_KINDS else None
                bx = _plan_box(ov, spr, x, y)
                if k == "number":
                    # the sub line sits under the figure
                    bx = (bx[0], bx[1], bx[2], bx[3] + 0.05 * H)
            except Exception:                                     # noqa: BLE001
                continue
            _FIXED.append((bx, (a_, z_)))


def _fixed_hit(bx, t):
    m = 0.0
    for fb, (fa, fz) in _FIXED:
        if fa <= t <= fz:
            m = max(m, _box_overlap(bx, fb))
    return m


def _glyph_hit(bx, ct, t, pad=4.0):
    """0.25 when a glyph run (bent type such as `LOOOONG`) crosses box bx at t."""
    import craft
    for gov, (ga, gz) in _GLYPHS:
        if not (ga <= t <= gz):
            continue
        for gb in craft.pathtext_boxes(gov, ct):
            if labels_v2.overlap((bx[0] + pad, bx[1] + pad, bx[2] - pad, bx[3] - pad), [gb]) > 0:
                return 0.25
    return 0.0


def _line_hit(bx, ct, t):
    """0.25 when a drawn line (route / pipeline) or a glyph run runs through bx."""
    g = _glyph_hit(bx, ct, t)
    if g:
        return g
    for lov, (la, lz) in _LINES:
        if not (la <= t <= lz):
            continue
        hw = stage.line_width(lov) / 2.0
        n = 0
        for x, y in stage.line_points(lov, ct, t, la):
            if bx[0] - hw <= x <= bx[2] + hw and bx[1] - hw <= y <= bx[3] + hw:
                n += 1
                if n >= 2:
                    return 0.25
    return 0.0


def _conflict(ov, spr, anchor_fn, win, planned, cam):
    """Worst overlap with anything already planned that shares this window,
    drawn lines included (text and static props never sit on a line)."""
    nviol = 0
    worst = 0.0
    # five samples, not nine: the overlap of a static device with a camera move
    # is monotone enough that the extra four never changed a decision, and the
    # planner asks this once per candidate seat (a plan is seconds, not frames)
    ts = _sample_times(win[0], win[1], 5)
    lines = ov.get("kind") in TEXT_KINDS or (ov.get("kind") == "prop" and not ov.get("path")
                                               and not ov.get("on_line"))
    for t in ts:
        ct = cam.at(t)
        bx = _plan_box(ov, spr, *anchor_fn(ct))
        m = _line_hit(bx, ct, t) if lines else 0.0
        if ov.get("kind") == "prop" and not ov.get("path"):
            m = max(m, _fixed_hit(bx, t))
        for pl in planned:
            if not _plan_window_overlap(win, pl["win"]):
                continue
            ob = _plan_box(pl["ov"], pl["spr"], *_plan_anchor(pl, ct, t))
            m = max(m, labels_v2.overlap(bx, [ob]))
            dot_g = pl.get("dot")
            if dot_g:
                # the dot is drawn, so it is an obstacle like the word
                dxx, dyy = ct(float(dot_g[0]), float(dot_g[1]))
                m = max(m, labels_v2.overlap(bx, [(dxx - 13, dyy - 13, dxx + 13, dyy + 13)]))
            if m > 0.35:
                break
        worst = max(worst, m)
        if m > 0.05:
            nviol += 1
    return nviol, worst


def _best_candidate(ov, spr, cands, win, planned, cam, quality=None):
    """First candidate with no conflict; else the least conflicted, then quality.

    cands: list of ("geo", lon, lat) / ("screen", x, y).
    quality: cand -> float, higher is better (land share, interior fit, ...).
    """
    best = None
    for c in cands:
        if c[0] == "geo":
            fn = (lambda lon, lat: (lambda ct: ct(lon, lat)))(c[1], c[2])
        else:
            fn = (lambda x, y: (lambda ct: (x, y)))(c[1], c[2])
        nv, worst = _conflict(ov, spr, fn, win, planned, cam)
        q = 0.0 if quality is None else float(quality(c))
        score = (nv, worst, -q)
        if nv == 0 and worst <= 0.02:
            return c, 0.0
        if best is None or score < best[0]:
            best = (score, c)
    return (best[1] if best else None), (best[0][1] if best else 1.0)


def _nudge_cands(ov, spr, base, win, cam):
    """Positions to try when an element's own anchor is taken (box-sized steps)."""
    bx = _plan_box(ov, spr, base[0], base[1])
    w = max(24.0, bx[2] - bx[0])
    h = max(24.0, bx[3] - bx[1])
    out = []
    steps = [(0, 0), (0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, -1), (-1, 1), (1, 1),
             (0, -1.7), (0, 1.7), (-1.5, 0), (1.5, 0), (-1.4, -1.4), (1.4, -1.4),
             (-1.4, 1.4), (1.4, 1.4), (0, -2.4), (0, 2.4), (-2.2, 0), (2.2, 0)]
    for sx, sy in steps:
        x = base[0] + sx * w * 0.62
        y = base[1] + sy * h * 0.95
        b = _plan_box(ov, spr, x, y)
        if b[0] < 12 or b[2] > W - 12 or b[1] < 12 or b[3] > H - 12:
            continue
        out.append(("screen", x, y))
    return out


def _nudge_prop(pl, ov, spr, win, planned, cam):
    """Shift a map prop off any type it would cover. The shift is stored as
    geo, so the prop rides the camera instead of being re-solved each frame."""
    mid = cam.at(0.5 * (win[0] + win[1]))
    blockers = []
    for other in planned:
        if other["ov"]["kind"] not in BOX_TEXT:
            continue
        if not _plan_window_overlap(win, other["win"]):
            continue
        blockers.append(_plan_box(other["ov"], other.get("spr"), *_plan_anchor(other, mid)))
    # The caption band is a blocker even though it is not an overlay.
    import gv2
    blockers.append((W * 0.06, gv2.CAPTION_Y - 0.045 * H, W * 0.94, gv2.CAPTION_Y + 0.045 * H))
    x, y = mid(pl["lon"], pl["lat"])
    box = _plan_box(ov, spr, x, y)
    dx, dy = staging.separate_box(box, blockers)
    if abs(dx) + abs(dy) < 1.0:
        return
    try:
        lon, lat = labels_v2.unproject(mid, x + dx, y + dy)
    except Exception:                                             # noqa: BLE001
        return
    pl["lon"], pl["lat"] = float(lon), float(lat)


def build_plan(story, tl, cam):
    """Decide every element's position once, for the whole episode."""
    global _PLAN, _PLAN_KEYS, _PLAN_FOR
    _PLAN, _PLAN_KEYS = {}, overlay_key(story)
    insts = []
    _LINES.clear()
    _GLYPHS.clear()
    _build_fixed(story, tl, cam)
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov["kind"] in ("route", "pipeline"):
                a_, z_ = _frames_of(ov, tb)
                _LINES.append((ov, (a_, z_ if z_ is not None else a_ + 8.0)))
            elif ov["kind"] == "pathtext":
                a_, z_ = _frames_of(ov, tb)
                _GLYPHS.append((ov, (a_, z_ if z_ is not None else a_ + 8.0)))
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        for i, ov in enumerate(b.get("overlays") or []):
            if ov["kind"] in ("flash", "route", "measure", "compare", "pipeline",
                              "border", "split", "rider") or (
                    ov["kind"] == "card" and ov.get("face") == "insert"):
                continue
            a, b2 = _frames_of(ov, tb)
            if b2 is None:
                b2 = a + 8.0
            if b2 < a:
                b2 = a + 0.8
            # 작은 나라(웨일스·북아일랜드)의 지역명은 먼저 앉힌다. 큰 나라가
            # 먼저 자리를 잡으면 작은 나라 라벨이 설 자리가 없어 옆 나라 글자와
            # 겹친다(2026-11-16 실측: `Wales` 와 `England` 0.19 겹침).
            area = 1e9
            if ov.get("kind") == "label" and ov.get("region"):
                try:
                    g = labels_v2.main_mass(ov["region"])
                    area = float(g.area) if g is not None else 1e9
                except Exception:                                 # noqa: BLE001
                    area = 1e9
            insts.append({"ov": ov, "win": (a, b2), "prio": ov.get("prio", PRIO.get(ov["kind"], 30)),
                          "key": f"{b['id']}#{i:02d}", "beat": b["id"], "area": area})
    # travellers first: their screen track is fixed by the story, so labels and
    # static props must step around them, not the reverse (Hormuz 50.5 s: the
    # pickup drove over `Dhubab`)
    insts.sort(key=lambda d: (0 if d["ov"].get("path") else 1, -d["prio"], d["area"], d["win"][0]))

    planned = []
    for it in insts:
        ov, win = it["ov"], it["win"]
        kind = ov["kind"]
        mid = cam.at(0.5 * (win[0] + win[1]))
        text = kind in TEXT_KINDS
        spr = None
        scale = 1.0
        if text:
            spr = _text_for(ov, mid)
            if spr is None:
                continue
        elif kind in ("inset", "archive"):
            spr = _media_sprite(ov)
            if spr is None:
                continue
        pl = {"ov": ov, "win": win, "spr": spr, "leader": False, "scale": scale,
              "kind": kind}

        if kind == "label" and ov.get("aim") == "coast" and ov.get("geo") and ov.get("region"):
            # The label stays where it was authored (above the country). The
            # leader hits the facing coast, not an interior point and not the sea.
            import border as _border
            lon, lat = float(ov["geo"][0]), float(ov["geo"][1])
            pl.update(mode="geo", lon=lon, lat=lat, leader=True,
                      aim=_border.coast_aim(ov["region"], lon, lat))
            _PLAN[it["key"]] = pl
            planned.append(pl)
            continue
        if kind == "number" and ov.get("region"):
            import border as _border
            lon, lat = _border.seat_number(ov["region"], ov.get("geo"), spr, mid)
            pl.update(mode="geo", lon=float(lon), lat=float(lat))
            _PLAN[it["key"]] = pl
            planned.append(pl)
            continue
        if kind == "emblem" and ov.get("region") and not ov.get("geo"):
            import border as _border
            heart = _border.region_heart(ov["region"])
            if heart:
                pl.update(mode="geo", lon=heart[0], lat=heart[1])
                _PLAN[it["key"]] = pl
                planned.append(pl)
                continue
        if kind in ("label", "number") and ov.get("region"):
            # A region label has three rules, in this order:
            #   1. its type is sized to the country, not to the frame — `Wales` at
            #      56 px is 2.5x wider than Wales on screen at 08 s, which is what
            #      printed it across England,
            #   2. it sits inside its own polygon and clear of everything it will
            #      share the screen with during its whole life,
            #   3. if the polygon is too narrow for any size that can be read, it
            #      steps outside and points back with a leader line, the way the
            #      reference labels Northern Ireland.
            name = ov["region"]
            g = labels_v2.main_mass(name)
            k = max(1e-6, mid.k)
            width_deg = (g.bounds[2] - g.bounds[0]) if g is not None else 4.0
            max_px = 0.78 * width_deg * labels_v2.MERC_DEG / k
            # 2026-11-19: the size rule had three multipliers in series — this
            # fit floor (0.55), the story's own `fs`, and the avoidance pass'
            # `scales` (0.55) — so `Belgium` was set at 0.38 of the authored
            # size and read as a smudge. There is now one floor, and it is the
            # readable one; a country narrower than that keeps the size and
            # overhangs its own coast instead of shrinking (see labels_v2).
            sc_fit = min(1.0, max(labels_v2.MIN_SCALE, max_px / max(1.0, float(spr.width))))
            # 2026-11-19: a country name may not cross its own coast. The width the
            # region really offers across the rows this word will cover, measured
            # at the *widest* framing in the window (a name fitted to the middle
            # camera still hung its `F` over the Bay of Biscay at 1.2 s), and the
            # middle of that stretch, which is where the word has to sit. The type
            # settler takes it from there: tracking first, size only after that.
            fit_w, fit_lon = None, None
            if g is not None and ov.get("kind") == "label":
                p0 = g.representative_point()
                # the rows the *letters* cover: the sprite box carries the shadow
                # padding above and below the ink, and measuring those rows too
                # makes the country narrower than it is under the word
                hh_deg = max(0.05, (float(_ink_wh(spr)[1]) * 0.5) * k / labels_v2.MERC_DEG)
                best_span = None
                for tt in labels_v2._times(win, 5):
                    got = labels_v2.band_span(name, p0.y, cam.at(tt), hh_deg)
                    if got is None:
                        continue
                    if best_span is None or got[0] < best_span[0]:
                        best_span = got
                if best_span is not None:
                    # A floor of 0.62 of the authored ink: a name shrunk below that
                    # is not a country label any more (greenland's `United
                    # Kingdom` at the 0 s frame vanished into a 30 px word). Below
                    # the floor the name keeps its size and overhangs land it can
                    # see, which the land lock then judges.
                    fit_w = max(best_span[0] * 0.94, 0.62 * float(_ink_wh(spr)[0]))
                    fit_lon = best_span[1]
                    spr = _text_for(ov, mid, sc_fit, fit_w=fit_w) or spr
                    # Second pass: the rows a *smaller* word covers are narrower
                    # than the rows it was first fitted against, and on a country
                    # that comes to a point (Germany at the Baltic, France at the
                    # Mediterranean) that gap is a fifth of its width. One more
                    # read at the word's own height gives the size back.
                    hh2 = max(0.05, (float(_ink_wh(spr)[1]) * 0.5) * k / labels_v2.MERC_DEG)
                    if hh2 < hh_deg * 0.85:
                        best2 = None
                        for tt in labels_v2._times(win, 5):
                            got = labels_v2.band_span(name, p0.y, cam.at(tt), hh2)
                            if got is not None and (best2 is None or got[0] < best2[0]):
                                best2 = got
                        if best2 is not None and best2[0] > best_span[0]:
                            fit_w, fit_lon = best2[0] * 0.94, best2[1]
                            spr = _text_for(ov, mid, sc_fit, fit_w=fit_w) or spr
            if fit_w is None:
                spr = _text_for(ov, mid, sc_fit) or spr
            # A country that is a sliver at this framing (chile at the 120 deg
            # opening: 28 px wide on a 323 px word) has no seat that is on it:
            # the name would be pinned to the margin, out over the Pacific. Such
            # a name is not shown here; the next shot, where the country is
            # legible, shows it. `SLIVER` is the on-screen width under which a
            # name cannot sit on its own country at all.
            on_px = width_deg * labels_v2.MERC_DEG / k
            if g is not None and on_px < SLIVER * float(spr.width):
                ov["_culled"] = True
                continue

            def seat_state(c, spr=spr):
                """Worst land state of this name at this seat over the window."""
                return labels_v2.window_state(name, spr, cam.at, win, c[1], c[2])

            def quality(c):
                return seat_state(c)["share"]

            # The reference never points a region name with a dot and an arrow
            # (REF t=09.00s): the name is written inside/over its own country.
            # It is now measured at every sample of the window, not only at the
            # middle of it, so a camera move inside the window cannot carry the
            # name off its country (france_brazil: `France` sat on the Bay of
            # Biscay for 4 s while the camera glided).
            cands = [("geo", lon, lat) for lon, lat in labels_v2.sites(name)][:18]
            # …and the seats of the part of the region that is actually on this
            # frame. A country whose middle is two frames away (`Brazil` at the
            # 67 s close-up) used to be parked at its own centre, off the map;
            # the visible part is where a name can be read (2026-11-19).
            try:
                vis = labels_v2.visible_sites(name, mid)
            except Exception:                                     # noqa: BLE001
                vis = []
            if vis:
                cands = [("geo", float(lo), float(la)) for lo, la in vis[:6]] + cands
            if fit_lon is not None and -180.0 <= float(fit_lon) <= 180.0:
                # the middle of the stretch that is inside the country on every row
                # of the word: it competes on the same score as every other site and
                # wins whenever it is as much on land
                cands.insert(0, ("geo", float(fit_lon), float(p0.y)))
            scored = []
            for c in cands:
                st = seat_state(c)
                nv, worst = _conflict(ov, spr, lambda ct, c=c: ct(c[1], c[2]), win, planned, cam)
                ok = labels_v2.window_ok(st)
                live = labels_v2.window_live(st)
                scored.append(((0 if (ok and nv == 0 and worst <= 0.02) else
                                1 if ok else 2 if live else 3,
                                round(-st["share"], 3), round(worst, 3), nv), c, st, ok, live))
            scored.sort(key=lambda s: s[0])
            pick = scored[0][1] if scored else None
            bounded = bool(scored and not scored[0][3])
            if bounded and labels_v2.two_lines(name) and g is not None:
                # a narrow country: a two-line block is narrower than the one
                # line, so it can hold more of its own land at the same size
                two = _stack_lines(ov, mid, sc_fit, labels_v2.two_lines(name))
                if two is not None:
                    scored2 = []
                    for c in cands:
                        st = labels_v2.window_state(name, two, cam.at, win, c[1], c[2])
                        nv, worst = _conflict(ov, two, lambda ct, c=c: ct(c[1], c[2]),
                                              win, planned, cam)
                        scored2.append(((0 if (labels_v2.window_ok(st) and nv == 0) else
                                         1 if labels_v2.window_ok(st) else
                                         2 if labels_v2.window_live(st) else 3,
                                         round(-st["share"], 3)), c, st))
                    scored2.sort(key=lambda s: s[0])
                    if scored2 and scored2[0][0][0] < scored[0][0][0] or \
                            (scored2 and scored2[0][0][0] == 0 and not scored[0][3]):
                        spr = two
                        pl["text2"] = labels_v2.two_lines(name)
                        pick = scored2[0][1]
                        bounded = not labels_v2.window_ok(scored2[0][2])
            if pick is not None and g is not None:
                # A name is never left floating on the water: if the window's
                # best seat is still off its own land, the seat becomes the
                # polygon's own deep interior point (polylabel), not a guess.
                st = labels_v2.window_state(name, spr, cam.at, win, pick[1], pick[2])
                if not labels_v2.window_live(st):
                    # …the visible part's own interior point: for a country the
                    # camera only sees a corner of (`Brazil` at 67 s) the whole
                    # country's centre is off the map entirely
                    heart = None
                    try:
                        vis = labels_v2.visible_sites(name, mid)
                        heart = vis[0] if vis else None
                    except Exception:                             # noqa: BLE001
                        heart = None
                    geo = g.representative_point()
                    p0 = geo
                    if heart is not None:
                        pick = ("geo", float(heart[0]), float(heart[1]))
                    else:
                        pick = ("geo", p0.x, p0.y)
                    st = labels_v2.window_state(name, spr, cam.at, win, pick[1], pick[2])
                pl.update(mode="geo", lon=pick[1], lat=pick[2], spr=spr,
                          fit_w=(round(fit_w, 1) if fit_w and not pl.get("text2") else None),
                          scale=round(sc_fit, 3), leader=False,
                          bounded=bool(bounded), land={"share": round(st["share"], 3),
                                                       "inside": bool(st["inside"]),
                                                       "sea": round(st["sea"], 3)})
            else:
                # nothing on its own land anywhere in the window: the name is
                # not shown there (a name out at sea is worse than no name)
                pl["_culled"] = True
                pl.update(mode="geo", lon=(ov.get("geo") or [0, 0])[0],
                          lat=(ov.get("geo") or [0, 0])[1], spr=spr,
                          scale=round(sc_fit, 3), leader=False, skip=True)

        elif kind == "capital":
            # The name sits beside its own dot, at the box edge rather than a
            # whole sprite-height away: the v3 offset put `Edinburgh` 1.6 deg
            # north of Edinburgh, out over the Firth. The side is chosen by
            # conflict first and by how much of it falls on its own nation
            # second — Wales is narrow enough that the correct answer at
            # 13 s is to write `Cardiff` over the channel, as the reference does.
            dot = _anchor(ov, mid)
            region = ov.get("region")
            sides = [(1, 0), (-1, 0), (0, -1), (0, 1), (1, -1), (-1, -1), (1, 1), (-1, 1)]
            cands = []
            # ring 0 touches the dot; ring 1 steps one more box out, used only
            # when every touching side sits on a line / prop / caption (a
            # pipeline end such as `Yanbu` has its own line through one side)
            for ring, gap in ((0, (14, 4)), (1, (14 + spr.width * 0.45, 4 + spr.height * 0.9))):
                for sx, sy in sides:
                    x = dot[0] + (spr.width * 0.5 + gap[0]) * sx if sx else dot[0]
                    y = dot[1] + (spr.height * 0.5 + gap[1]) * sy if sy else dot[1]
                    cands.append(("screen", x, y, ring))
            def q_cap(c, region=region, spr=spr, mid=mid):
                return labels_v2.share_box(region, _center(spr, c[1], c[2]), mid) if region else 1.0
            def _clamped(c, spr=spr):
                # judged where it will be drawn: the frame clamp below used to
                # slide `Abqaiq` (right edge) onto its own refinery prop
                bx0, by0, bx1, by1 = _center(spr, c[1], c[2])
                dx = (26 - bx0) if bx0 < 26 else ((W - 26) - bx1 if bx1 > W - 26 else 0)
                dy = (26 - by0) if by0 < 26 else ((H * 0.64) - by1 if by1 > H * 0.64 else 0)
                return (c[0], c[1] + dx, c[2] + dy, c[3])
            # (no mid-camera clamp: the side is judged dot-relative at every
            # sample, and layout pins <= 40 px or lets the name leave)
            dgeo = tuple(float(v) for v in (ov.get("geo") or _unproject(mid, dot)))
            best = None
            for c in cands:
                # the name rides its dot at a fixed screen offset, so a capital
                # that lives across several framings stays beside its place
                # (Hormuz: `Abqaiq` planned at the 24 s zoom sat 3.7 deg west at 17 s)
                ox, oy = c[1] - dot[0], c[2] - dot[1]
                nv, worst = _conflict(ov, spr, lambda ct, ox=ox, oy=oy: (ct(*dgeo)[0] + ox, ct(*dgeo)[1] + oy),
                                      win, planned, cam)
                q = q_cap(c)
                score = (nv, round(worst, 3), c[3], -round(q, 3))
                if best is None or score < best[0]:
                    best = (score, c)
            pick = best[1]
            # `London` at 58.9 s was written over the right edge and cut in half by
            # the frame. A capital's name is clamped into the frame (and above the
            # caption band) instead of being allowed to slide off it.
            bx0, by0, bx1, by1 = _center(spr, pick[1], pick[2])
            dx = (26 - bx0) if bx0 < 26 else ((W - 26) - bx1 if bx1 > W - 26 else 0)
            dy = (26 - by0) if by0 < 26 else ((H * 0.64) - by1 if by1 > H * 0.64 else 0)
            # the offset is the side choice only; the frame clamp is a per-frame
            # matter for layout (a clamp folded into the offset put `Yanbu`
            # 300 px from its dot and `Abqaiq` mid-desert at 20.5 s)
            pl.update(mode="geo", lon=dgeo[0], lat=dgeo[1], off=(pick[1] - dot[0], pick[2] - dot[1]),
                      dot=dgeo)

        elif text and (ov.get("pos") or ov.get("pos_free")):
            base = _anchor(ov, mid)
            cands = [("screen", base[0], base[1])]
            if ov.get("pos_free"):
                for c in (ov.get("pos_cands") or
                          [(0.5, 0.22), (0.28, 0.30), (0.72, 0.30), (0.5, 0.42),
                           (0.26, 0.16), (0.74, 0.16), (0.34, 0.46), (0.66, 0.46)]):
                    cands.append(("screen", W * float(c[0]), H * float(c[1])))
                def q_pos(c, spr=spr):
                    return _land_share(_center(spr, c[1], c[2]), mid)
                c, wv = _best_candidate(ov, spr, cands, win, planned, cam, q_pos)
            else:
                c, wv = _best_candidate(ov, spr, cands, win, planned, cam)
            if c is None:
                c = cands[0]
            if wv > 0.05:
                nudge = _best_candidate(ov, spr,
                                        [("screen", a, b) for _, a, b in _nudge_cands(ov, spr, (c[1], c[2]), win, cam)],
                                        win, planned, cam)
                if nudge[0] is not None and nudge[1] < wv:
                    c = nudge[0]
            pl.update(mode="screen", x=c[1], y=c[2])

        elif text:
            base = _anchor(ov, mid)
            cands = [("screen", base[0], base[1])] + \
                [("screen", a, b) for _, a, b in _nudge_cands(ov, spr, base, win, cam)]
            c, wv = _best_candidate(ov, spr, cands, win, planned, cam)
            if c is None:
                c = cands[0]
            if ov.get("geo"):
                lon, lat = stage.unproject(mid, c[1], c[2])
                pl.update(mode="geo", lon=lon, lat=lat)
            else:
                pl.update(mode="screen", x=c[1], y=c[2])

        elif kind == "medallion":
            spr = stagecraft.medallion_from(ov)
            if spr is None:
                continue
            pl["spr"] = spr
            base = _anchor(ov, mid)
            cands = [("screen", base[0], base[1])] + \
                [("screen", a, b_) for _, a, b_ in _nudge_cands(ov, spr, base, win, cam)]
            c, _wv = _best_candidate(ov, spr, cands, win, planned, cam)
            if c is None:
                c = cands[0]
            pl.update(mode="screen", x=c[1], y=c[2], spr=spr)
        else:
            # devices: their authored geo (or position) is the design; they keep it
            if kind == "prop" and ov.get("place") == "auto":
                # compiler-placed prop (premium_props.pass_props): the clearest
                # site of its region, else the nearest clear grid cell; it is
                # planned after type, so it never lands on a label
                cands = premium_props.place_candidates(ov, mid, W, H, gv2.CAPTION_Y, labels_v2)
                best = None
                for c in cands:
                    af = (lambda ct, c=c: ct(c[1], c[2])) if c[0] == "geo" else \
                        (lambda ct, c=c, m=mid: ct(*stage.unproject(m, c[1], c[2])))
                    nv, worst = _conflict(ov, None, af, win, planned, cam)
                    key = (nv, round(worst, 3))
                    if best is None or key < best[0]:
                        best = (key, c)
                    if nv == 0:
                        break
                if best is not None:
                    c = best[1]
                    lon, lat = (c[1], c[2]) if c[0] == "geo" else stage.unproject(mid, c[1], c[2])
                    pl.update(mode="geo", lon=float(lon), lat=float(lat))
                    _seat_prop(ov, pl)
                    _PLAN[it["key"]] = pl
                    planned.append(pl)
                    continue
            if kind == "crowd" and ov.get("region") and not (ov.get("geo") or ov.get("anchor")):
                # a crowd stands on its own region (it used to fall through to
                # the screen centre), on the clearest site of it: props already
                # planned on the same country keep their spot
                cands = list(labels_v2.sites(ov["region"]))[:24]
                if not cands:
                    g = labels_v2.main_mass(ov["region"])
                    cands = [(g.representative_point().x, g.representative_point().y)] if g else []
                best = None
                for lon, lat in cands:
                    nv, worst = _conflict(ov, None, lambda ct, lon=lon, lat=lat: ct(lon, lat),
                                          win, planned, cam)
                    key = (nv, round(worst, 3))
                    if best is None or key < best[0]:
                        best = (key, lon, lat)
                    if nv == 0:
                        break
                if best is not None:
                    pl.update(mode="geo", lon=float(best[1]), lat=float(best[2]))
                    _PLAN[it["key"]] = pl
                    planned.append(pl)
                    continue
            if ov.get("path"):
                # a traveller: its box is wherever the path puts it at t
                pl.update(mode="path")
            elif ov.get("geo") or ov.get("anchor"):
                g0 = ov.get("geo", ov.get("anchor"))
                pl.update(mode="geo", lon=float(g0[0]), lat=float(g0[1]))
                if kind == "prop":
                    # authored geo is a hint: a static prop steps off lines, other
                    # props and planned type, staying as near its spot as it can
                    nv, worst = _conflict(ov, None, lambda ct, g0=g0: ct(float(g0[0]), float(g0[1])),
                                          win, planned, cam)
                    if nv:
                        bx0 = _plan_box(ov, None, *mid(float(g0[0]), float(g0[1])))
                        bw, bh = bx0[2] - bx0[0], bx0[3] - bx0[1]
                        cx, cy = mid(float(g0[0]), float(g0[1]))
                        best = (nv, worst, 0.0, 0.0, 0.0)
                        for sx, sy in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, -1),
                                       (-1, 1), (1, 1), (0, -1.6), (0, 1.6), (-1.6, 0), (1.6, 0),
                                       (0, -2.4), (0, 2.4), (-2.4, 0), (2.4, 0),
                                       (-1.6, -1.6), (1.6, -1.6), (-1.6, 1.6), (1.6, 1.6),
                                       (0, -3.4), (0, 3.4), (-3.4, 0), (3.4, 0)):
                            ox, oy = sx * bw * 0.75, sy * bh * 0.85
                            lo, la = _unproject(mid, (cx + ox, cy + oy))
                            if ov.get("icon") and premium_props.canonical(ov["icon"]) in stage.MARITIME \
                                    and stage.is_land(round(lo, 3), round(la, 3)):
                                continue
                            if (ov.get("land_only") or premium_props.canonical(ov.get("icon")) in stage.LAND_MOVERS) \
                                    and not stage.is_land(round(lo, 3), round(la, 3)):
                                continue
                            # a screen offset from its own spot: the prop keeps
                            # beside its place at every zoom of a long life
                            nv2, w2 = _conflict(ov, None, lambda ct, ox=ox, oy=oy, g=g0: (
                                ct(float(g[0]), float(g[1]))[0] + ox, ct(float(g[0]), float(g[1]))[1] + oy),
                                win, planned, cam)
                            d2 = math.hypot(sx, sy)
                            if (nv2, w2, d2) < best[:3]:
                                best = (nv2, w2, d2, ox, oy)
                            if nv2 == 0:
                                break
                        if best[3] or best[4]:
                            pl.update(off=(best[3], best[4]))
                        if best[0] and ov.get("auto"):
                            # a compiler-added prop with no clean seat is culled,
                            # never stacked on type / lines (reviewer: stray props)
                            ov["_culled"] = True
                            continue
            else:
                px, py = ov.get("pos", (0.5, 0.5))
                pl.update(mode="screen", x=W * float(px), y=H * float(py))

        # A figure seated on the pole stays there. The word moves off it.
        if kind == "prop" and pl.get("mode") == "geo" and not ov.get("track") \
                and not ov.get("lock") and ov.get("seat") != "pole" and not ov.get("path"):
            _nudge_prop(pl, ov, spr, win, planned, cam)
        # a maritime hull typed onto land steps into the water
        _seat_prop(ov, pl)

        _PLAN[it["key"]] = pl
        planned.append(pl)

    _prop_off_obstacles(planned, cam)
    _separate_type(planned, cam)
    _clear_dots(planned, cam)
    _reseat_visible(planned, cam)
    _separate_crowds(planned, cam)
    _measure_locks(story, tl, cam, planned)
    _PLAN_FOR = story
    return _PLAN


def _crowd_extent(pl, ct):
    """(minx, miny, maxx, maxy) of every figure a crowd draws at camera ct."""
    off = pl.get("off") or (0.0, 0.0)
    x, y = ct(pl["lon"], pl["lat"])
    figs = crowd_figures(pl["ov"], x + off[0], y + off[1])
    if not figs:
        return None
    bx = [g[4] for g in figs]
    return (min(b[0] for b in bx), min(b[1] for b in bx),
            max(b[2] for b in bx), max(b[3] for b in bx))


def _prop_off_obstacles(planned, cam):
    """A prop steps off a drawn line, other props and the caption band.

    OCCLUSION counts a line running through a static prop's box as an overlap:
    dingo's treadmill sits exactly where the 5,614 km fence crosses the frame
    (3.75 s of overlap) and the dingo silhouette lands on the same line 1.75 s
    later. Two props of two beats were authored at the same screen point
    (`settler_b` twice at 0.44/0.36) and stacked for 1.75 s.

    The authored geo/pos is a hint, so the prop keeps its place *near* the hint:
    screen offsets around it are tried first, then (for a prop with nowhere clear
    on that ring) a coarse search over the frame. The winner is stored as `off`,
    which both the plan and the layout apply, so the prop rides the camera.
    """
    ring = []
    for s_ in (1.0, 1.7, 2.6, 3.8, 5.2):
        ring += [(0, -s_), (0, s_), (-s_, 0), (s_, 0), (-s_, -s_), (s_, -s_), (-s_, s_), (s_, s_)]
    props = [pl for pl in planned if pl["ov"].get("kind") == "prop"
             and pl.get("mode") in ("geo", "screen")]
    # map names are held to the same rule: a country label that lands on the
    # 4,270 km line reads as a caption on a wire (chile b01_hook#01, 4.5 s).
    names = [pl for pl in planned if pl["ov"].get("kind") in ("label", "capital", "chip")
             and pl.get("mode") in ("geo", "screen") and pl.get("spr") is not None]
    for pl in props + names:
        ov = pl["ov"]
        if ov.get("path") or ov.get("on_line") or ov.get("lock") or ov.get("track"):
            continue
        win = pl["win"]
        reg = ov.get("region")
        reg = reg.split("|")[-1] if isinstance(reg, str) else None
        others = [q for q in planned if q is not pl and _plan_window_overlap(win, q["win"])
                  and (q["ov"].get("kind") == "prop" or q["ov"].get("kind") in BOX_TEXT)]

        def proxy(off):
            return {"mode": pl["mode"], "x": pl.get("x", 0.0), "y": pl.get("y", 0.0),
                    "lon": pl.get("lon"), "lat": pl.get("lat"), "ov": ov,
                    "win": win, "off": off}

        def bad(off):
            pr = proxy(off)
            n = 0
            for t in _sample_times(win[0], win[1], 4):
                ct = cam.at(t)
                x, y = _plan_anchor(pr, ct, t)
                bx = _plan_box(ov, pl.get("spr"), x, y)
                if bx[0] < 6 or bx[1] < 6 or bx[2] > W - 6 or bx[3] > H - 6:
                    n += 1
                    continue
                if _line_hits(bx, ct, t) >= 2 or _fixed_hit(bx, t) > 0.06:
                    n += 1
                    continue
                if reg is not None:
                    # 2026-11-19: this pass is what pushed `France` 237 px left
                    # and 134 px down, out over the Atlantic, to dodge a device.
                    # A region name may step aside — it may not step into water.
                    st = labels_v2.land_state_fast(reg, bx, ct)
                    if not st["inside"] or st["sea"] > labels_v2.SEA_MAX:
                        n += 1
                        continue
                for q in others:
                    qb = _plan_box(q["ov"], q.get("spr"), *_plan_anchor(q, ct, t))
                    if labels_v2.overlap(bx, [qb]) > 0.12:
                        n += 1
                        break
            return n

        base = tuple(pl.get("off") or (0.0, 0.0))
        if bad(base) == 0:
            continue
        mid = cam.at(0.5 * (win[0] + win[1]))
        x0, y0 = _plan_anchor(dict(proxy(base), off=(0.0, 0.0)), mid, 0.5 * (win[0] + win[1]))
        bx0 = _plan_box(ov, None, x0, y0)
        bw, bh = max(24.0, bx0[2] - bx0[0]), max(24.0, bx0[3] - bx0[1])
        best = (bad(base), 0.0, base)
        for sx, sy in ring:
            off = (base[0] + sx * bw * 0.62, base[1] + sy * bh * 0.72)
            cand = (bad(off), abs(sx) + abs(sy), off)
            if cand < best:
                best = cand
            if cand[0] == 0:
                break
        if best[0] > 0:                                  # nowhere clear on the ring
            for gx in range(-3, 4):
                for gy in range(-4, 5):
                    if gx == 0 and gy == 0:
                        continue
                    off = (base[0] + gx * W * 0.11, base[1] + gy * H * 0.07)
                    cand = (bad(off), abs(gx) * W * 0.11 + abs(gy) * H * 0.07, off)
                    if cand < best:
                        best = cand
                    if cand[0] == 0:
                        break
                if best[0] == 0:
                    break
        if best[0] < bad(base):
            pl["off"] = (round(best[2][0], 1), round(best[2][1], 1))
            if reg is not None and pl.get("mode") == "geo" and "lon" in pl:
                # a *pixel* offset on a geo-anchored name stops being an offset
                # the moment the camera zooms: the same 237 px is 2 deg at one
                # framing and 30 deg at the next, so the name leaves the coast
                # as the camera moves (france_brazil 7.5-10.5 s). The shift is
                # resolved into the anchor itself, so it rides the terrain.
                tmid = 0.5 * (win[0] + win[1])
                ct = cam.at(tmid)
                x, y = _plan_anchor(pl, ct, tmid)
                try:
                    lon, lat = labels_v2.unproject(ct, x, y)
                except Exception:                                 # noqa: BLE001
                    lon, lat = pl["lon"], pl["lat"]
                pl["lon"], pl["lat"] = float(lon), float(lat)
                pl.pop("off", None)


def _line_hits(box, ct, t, need=2):
    """How many drawn-line points fall inside `box` (SATISFIED at `need`)."""
    for lov, (la, lz) in _LINES:
        if not (la <= t <= lz):
            continue
        hw = stage.line_width(lov) / 2.0
        n = 0
        for x, y in stage.line_points(lov, ct, t, la):
            if box[0] - hw <= x <= box[2] + hw and box[1] - hw <= y <= box[3] + hw:
                n += 1
                if n >= need:
                    return n
    return 0


def _reseat_visible(planned, cam):
    """A name is placed where its ground is on screen for its whole window.

    The planner scores a label by fit (share of the box inside the country) and
    by conflict with other elements — never by whether the camera can see the
    spot. chile's `CHILE` (a 323 px display label) was therefore seated on a
    southern site the camera left at 2.5 s: the layout dropped it for all 140
    frames of its window (TEXT_DWELL: an overlay that never reaches the screen).
    The seat is moved to the deepest interior site of the same country that the
    camera keeps in frame, and kept there.
    """
    import labels_v2 as _lv
    for pl in planned:
        ov = pl["ov"]
        if ov.get("kind") not in ("label", "capital") or pl.get("mode") != "geo" \
                or "lon" not in pl or ov.get("track") or ov.get("path"):
            continue
        win = pl["win"]
        ts = _sample_times(win[0], win[1], 5)

        spr = pl.get("spr")

        def seen(lon, lat):
            n = 0
            for t in ts:
                x, y = cam.at(t)(lon, lat)
                if not (-40.0 <= x <= W + 40.0 and -40.0 <= y <= H + 40.0):
                    continue
                if spr is None:
                    n += 1
                    continue
                box = _plan_box(ov, spr, x, y)
                cb = _clamp_box(box, spr, margin=26)
                # the layout drops a name it has to drag more than 40 px (the
                # caption band is the usual reason), so a seat is only good if
                # it survives that clamp where it is
                if math.hypot(cb[0] - box[0], cb[1] - box[1]) <= 40.0:
                    n += 1
            return n

        cur = (pl["lon"], pl["lat"])
        vis = seen(*cur)
        if vis >= len(ts) - 1:
            continue
        reg = ov.get("region")
        cands = []
        if isinstance(reg, str):
            try:
                cands = [(float(a), float(b)) for a, b in _lv.sites(reg)][:30]
            except Exception:                                     # noqa: BLE001
                cands = []
        best = (vis, cur, 0.0)
        for c in cands:
            v = seen(*c)
            d = math.hypot(c[0] - cur[0], c[1] - cur[1])
            if v > best[0] or (v == best[0] and best[2] and d < best[2]):
                best = (v, c, d)
        if best[0] >= max(3, len(ts) - 1):
            if best[1] != cur:
                pl["lon"], pl["lat"] = best[1]
        else:
            # nowhere on its own ground can this name be read: culling it is
            # the only frame that is not a defect (TEXT_DWELL counts a name that
            # never reaches the screen). The renderer already skips `_culled`.
            ov["_culled"] = True


def _cap_crowd_figures(crowds):
    """Every crowd on screen at once shares one figure budget.

    SPRITE_OVERLAP counts the figures of *all* crowds in a frame: dingo b11
    shows two dingo flocks and two sheep flocks in one wide shot, 40 figures
    against a cap of 12. The authored counts keep their proportion and shrink
    into the budget (never below two animals, so a crowd still reads as a
    crowd).
    """
    n = len(crowds)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(n):
        for j in range(i + 1, n):
            if _plan_window_overlap(crowds[i]["win"], crowds[j]["win"]):
                a, b = find(i), find(j)
                if a != b:
                    parent[a] = b
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)

    def cnt(pl):
        return max(1, int(pl["ov"].get("n", 9)))

    for g in groups.values():
        tot = sum(cnt(crowds[i]) for i in g)
        if len(g) < 2 or tot <= CROWD_MAX:
            continue
        share = CROWD_MAX / float(tot)
        for i in g:
            ov = crowds[i]["ov"]
            ov["n"] = max(2, int(round(cnt(crowds[i]) * share)))
        guard = 24
        while sum(cnt(crowds[i]) for i in g) > CROWD_MAX and guard:
            guard -= 1
            big = max(g, key=lambda i: cnt(crowds[i]))
            ov = crowds[big]["ov"]
            ov["n"] = max(2, cnt(crowds[big]) - 1)


def _separate_crowds(planned, cam, rounds=6):
    """Two crowds never stand in each other (dingo 40.75 s: two sheep flocks
    3.6 deg apart at hd 72, their figures 270 px wide and 123 px apart measured
    0.949 overlap — the two flocks read as one blob of sheep).

    The plan first slides the later crowd's anchor away from the earlier one,
    then, if the frame has no room for that, shrinks both flocks' figure height
    (a crowd is *a number of animals at a size*, not a fixed stamp). Both are
    stored on the plan, so the separation rides the camera instead of being
    re-solved per frame.
    """
    crowds = [pl for pl in planned if pl["ov"].get("kind") == "crowd"
              and pl.get("mode") == "geo" and "lon" in pl]
    if len(crowds) < 2:
        return
    _cap_crowd_figures(crowds)
    for _r in range(rounds):
        shrunk = False
        for i, a in enumerate(crowds):
            for b in crowds[i + 1:]:
                if not _plan_window_overlap(a["win"], b["win"]):
                    continue
                t0 = max(a["win"][0], b["win"][0])
                t1 = min(a["win"][1], b["win"][1])
                ts = [t0 + (t1 - t0) * k / 4.0 for k in range(5)]
                worst = 0.0
                for t in ts:
                    ct = cam.at(t)
                    ea, eb = _crowd_extent(a, ct), _crowd_extent(b, ct)
                    if ea is None or eb is None:
                        continue
                    worst = max(worst, _box_overlap(ea, eb))
                if worst <= CROWD_OVERLAP_MAX * 0.75:
                    continue
                ct = cam.at(0.5 * (t0 + t1))
                ea, eb = _crowd_extent(a, ct), _crowd_extent(b, ct)
                if ea is None or eb is None:
                    continue
                need_x = min(ea[2] - eb[0], eb[2] - ea[0])
                need_y = min(ea[3] - eb[1], eb[3] - ea[1])
                off = list(b.get("off") or (0.0, 0.0))
                fit = False
                if need_x <= need_y:
                    sgn = 1.0 if (eb[0] + eb[2]) >= (ea[0] + ea[2]) else -1.0
                    step = (need_x + 18.0) * sgn
                    cx = (eb[0] + eb[2]) / 2 + step
                    if 0.02 * W <= cx <= 0.98 * W:
                        off[0] += step
                        fit = True
                else:
                    sgn = 1.0 if (eb[1] + eb[3]) >= (ea[1] + ea[3]) else -1.0
                    step = (need_y + 18.0) * sgn
                    cy = (eb[1] + eb[3]) / 2 + step
                    if 0.04 * H <= cy <= 0.94 * H:
                        off[1] += step
                        fit = True
                if fit:
                    b["off"] = (round(off[0], 1), round(off[1], 1))
                    continue
                # no room to slide: the two flocks get smaller
                for pl in (a, b):
                    ov = pl["ov"]
                    h = float(ov.get("fig_h", CROWD_H))
                    ov["fig_h"] = round(max(0.016, h * 0.84), 4)
                    pl.pop("off", None)
                shrunk = True
        if not shrunk:
            return


def _separate_type(planned, cam):
    """Move a label or number off a prop, a line of type, or the caption band.

    A seated figure stays on the pole. The word shrinks before it is allowed
    to stay on top of that figure. The shift is stored as lon/lat.
    """
    import gv2
    graphics = [pl for pl in planned if pl["ov"].get("kind") in ("prop", "flag_card", "crowd")]
    # A prop whose box enters the caption band is lifted in screen space.
    cap = (W * 0.08, gv2.CAPTION_Y - 0.05 * H, W * 0.92, gv2.CAPTION_Y + 0.05 * H)
    for pl in graphics:
        if pl["ov"].get("kind") != "prop" or pl.get("mode") not in ("geo", "path"):
            continue
        win = pl["win"]
        samples = [win[0] + (win[1] - win[0]) * u for u in (0.05, 0.3, 0.55, 0.8, 0.95)]
        lift = 0.0
        for tt in samples:
            ct = cam.at(min(tt, 1e9))
            x, y = _plan_anchor(pl, ct, tt)
            box = _plan_box(pl["ov"], pl.get("spr"), x, y)
            if box[3] + 28 > cap[1] and box[2] > cap[0] and box[0] < cap[2]:
                lift = max(lift, box[3] + 28 - cap[1])
        if lift > 1:
            ox, oy = pl.get("off") or (0.0, 0.0)
            pl["off"] = (ox, oy - lift)
    for pl in planned:
        if pl["ov"].get("kind") not in ("label", "number", "capital") or pl["ov"].get("pin"):
            continue
        if pl.get("mode") != "geo":
            continue
        win = pl["win"]
        mid = cam.at(0.5 * (win[0] + win[1]))
        samples = [win[0] + (win[1] - win[0]) * u for u in (0.04, 0.28, 0.52, 0.76, 0.96)]

        reg = pl["ov"].get("region")
        reg = reg.split("|")[-1] if isinstance(reg, str) else None
        # A land-held name is held to the land-lock share, not to the old 0.22:
        # the runtime nudge used to accept a seat with a fifth of the word on
        # its country and the rest on the sea.
        # A country narrower than the readable type is already allowed to
        # overhang its coast (labels_v2 window_live), so the runtime nudge may
        # accept a seat with a sixth of the word on it — as long as it gets the
        # word off a drawn line (chile: `CHILE` lay along the country's own
        # route for four seconds).
        need = labels_v2.LOCK if reg else 0.22
        if reg and pl.get("bounded"):
            need = 0.15

        def hits(lon, lat, spr):
            for tt in samples:
                ct = cam.at(tt)
                x, y = ct(lon, lat)
                bx = _plan_box(pl["ov"], spr, x, y)
                if bx[0] < 8 or bx[2] > W - 8 or bx[1] < 8 or bx[3] > H * 0.66:
                    return True
                if reg and spr is not None and labels_v2.share_box(
                        reg, _center(spr, x, y), ct) < need:
                    # a region name that steps off its own country to dodge a
                    # caption ends up over open water (greenland's Denmark read
                    # as a label on the North Sea at 3.6 s): a spot with less
                    # than the lock share of the word on the country is not a spot.
                    return True
                if reg and spr is not None:
                    st = labels_v2.land_state_fast(reg, bx, ct)
                    # the word may overhang its own coast (a country narrower
                    # than readable type), but its centre always stays on its
                    # own land: chile's `Chile` was nudged onto Argentina
                    if not st["inside"] or st["sea"] > labels_v2.SEA_MAX:
                        return True
                    ins = st.get("inset")
                    if ins is not None and ins < labels_v2.INSET and not pl.get("bounded"):
                        # a name that touches the border has left its country:
                        # `French Guiana` across the Oyapock, `Germany` over
                        # the Rhine
                        return True
                blockers = [cap]
                for g in graphics + [o for o in planned if o is not pl
                                     and o["ov"].get("kind") in ("label", "number", "capital", "display")]:
                    gw = g.get("win") or (0, 1e9)
                    if gw[1] < win[0] or gw[0] > win[1]:
                        continue
                    gx, gy = _plan_anchor(g, ct, tt)
                    gb = _plan_box(g["ov"], g.get("spr"), gx, gy)
                    blockers.append((gb[0] - 18, gb[1] - 18, gb[2] + 18, gb[3] + 18))
                    dot_g = g.get("dot")
                    if dot_g:
                        dx0, dy0 = ct(float(dot_g[0]), float(dot_g[1]))
                        blockers.append((dx0 - 13, dy0 - 13, dx0 + 13, dy0 + 13))
                # a top pill is a device the map must read around, not under
                if labels_v2.overlap(bx, blockers) > 0:
                    return True
                if _fixed_hit(bx, tt) > 0:
                    return True
                # A station name that still contains the stroke fails OCCLUSION
                # even when it has stepped off every prop.
                if _line_hit((bx[0] - 8, bx[1] - 8, bx[2] + 8, bx[3] + 8), ct, tt) > 0:
                    return True
            return False

        spr = pl.get("spr")
        if spr is not None and not hits(pl["lon"], pl["lat"], spr):
            continue
        x0, y0 = mid(pl["lon"], pl["lat"])
        found = None
        # A region name is never shrunk to make room: the floor is readable type
        # (labels_v2.MIN_SCALE was already applied when the sprite was built), so
        # it moves instead.
        scales = (1.0,) if reg else (1.0, 0.72, 0.55)
        for sc in scales:
            use = spr
            if spr is not None and sc < 0.99:
                use = spr.resize((max(8, int(spr.width * sc)), max(8, int(spr.height * sc))))
            spots = [(x0, y0)]
            bw = max(20.0, (use.width if use is not None else 80))
            bh = max(16.0, (use.height if use is not None else 36))
            for rad in (1.1, 1.8, 2.6, 3.4, 4.4):
                for k in range(12):
                    ang = k / 12.0 * math.tau
                    spots.append((x0 + math.cos(ang) * bw * rad * 0.55,
                                  y0 + math.sin(ang) * bh * rad * 0.7))
            if not reg:
                # fixed screen corners are a last resort for a free-floating
                # callout; a region name may not teleport into the sea
                for xy in ((0.5 * W, 0.20 * H), (0.18 * W, 0.22 * H), (0.82 * W, 0.22 * H),
                           (0.22 * W, 0.58 * H), (0.78 * W, 0.58 * H), (0.5 * W, 0.60 * H)):
                    spots.append(xy)
            for x, y in spots:
                try:
                    lon, lat = labels_v2.unproject(mid, x, y)
                except Exception:                                 # noqa: BLE001
                    continue
                if not hits(lon, lat, use):
                    found = (lon, lat, use, sc)
                    break
            if found:
                break
        if not found and spr is not None:
            # Last resort: step off the nearest stroke along its normal.
            # Station names are authored on the disc, so every interior site
            # can still contain the line.
            x, y = x0, y0
            nearest = None
            for lov, (la, lz) in _LINES:
                if lz < win[0] or la > win[1]:
                    continue
                pts = stage.line_points(lov, mid, 0.5 * (win[0] + win[1]), la)
                for a, bq in zip(pts, pts[1:]):
                    vx, vy = bq[0] - a[0], bq[1] - a[1]
                    seg = math.hypot(vx, vy) or 1.0
                    u = max(0.0, min(1.0, ((x - a[0]) * vx + (y - a[1]) * vy) / (seg * seg)))
                    qx, qy = a[0] + vx * u, a[1] + vy * u
                    d = math.hypot(x - qx, y - qy)
                    if nearest is None or d < nearest[0]:
                        nearest = (d, -vy / seg, vx / seg)
            if nearest is not None:
                dist = max(36.0, spr.height * 0.7 + 28.0)
                for sgn in (1.0, -1.0):
                    try:
                        lon, lat = labels_v2.unproject(
                            mid, x + nearest[1] * dist * sgn, y + nearest[2] * dist * sgn)
                    except Exception:                             # noqa: BLE001
                        continue
                    if not hits(lon, lat, spr):
                        found = (lon, lat, spr, 1.0)
                        break
        if not found:
            continue
        lon, lat, use, sc = found
        pl["lon"], pl["lat"] = float(lon), float(lat)
        pl["leader"] = False
        if sc < 0.99 and use is not None:
            pl["spr"] = use
            pl["scale"] = round(float(pl.get("scale") or 1.0) * sc, 3)
def _seat_prop(ov, pl):
    """A maritime hull that was typed onto land steps into the water.

    The push itself is stage.to_sea (the same mask the sea-mask gate reads).
    """
    if ov.get("kind") != "prop" or pl.get("mode") != "geo" or "lon" not in pl:
        return
    icon = premium_props.canonical(ov.get("icon")) or ""
    if icon not in stage.MARITIME or ov.get("land_ok"):
        return
    lon, lat = stage.to_sea(float(pl["lon"]), float(pl["lat"]))
    pl["lon"], pl["lat"] = float(lon), float(lat)


def _unproject(cam_t, xy):
    try:
        return stage.unproject(cam_t, xy[0], xy[1])
    except Exception:                                             # noqa: BLE001
        return (0.0, 0.0)


def ensure_plan(story, tl, cam):
    if _PLAN_FOR is not story or not _PLAN:
        build_plan(story, tl, cam)
    return _PLAN


def _place_measure_labels(items, cam, t, boxes):
    """The reading of a measure is set beside it, never through other ink.

    `draw_measure` puts its reading at the span's midpoint, one line-height off
    the stroke, with no idea what else is on the frame: chile 7.0 s printed
    `4,270 km` (rotated 90°) straight through the vertical `LOOOONG`, and the
    two read as one garbled word. The candidate set is the same grammar (along
    the span, either side, a few offsets), scored against the type and the
    glyph runs that are actually laid out at this frame, so the reading stays a
    reading. The chosen point is stored on the item the painter reads.
    """
    import craft
    import gv2
    glyphs = []
    for it in items:
        ov = it.get("ov") or {}
        if ov.get("kind") == "pathtext":
            try:
                glyphs.extend(craft.pathtext_boxes(ov, cam))
            except Exception:                                     # noqa: BLE001
                pass
    obst = [b for b in boxes if b and b[2] > b[0]]
    obst += [g for g in glyphs if g[2] > g[0]]
    cap = (0.0, gv2.CAPTION_Y - 0.07 * H, float(W), float(H))
    for it in items:
        ov = it.get("ov") or {}
        if ov.get("kind") != "measure" or not ov.get("text") or ov.get("caliper"):
            continue
        if it.get("label_lock"):
            # one attitude, one seat, fixed at build_plan: nothing is re-chosen
            # per frame, so the reading cannot rotate or stutter
            continue
        pts = it.get("screen_pts")
        if not pts:
            pts = [cam(float(p[0]), float(p[1])) for p in (ov.get("pts") or [])[:2]]
        if len(pts) < 2:
            continue
        try:
            rot, cx0, cy0 = _measure_label(ov, pts)
        except Exception:                                         # noqa: BLE001
            continue
        w, h = float(rot.width), float(rot.height)
        if w < 2 or h < 2:
            continue
        ang = math.atan2(pts[-1][1] - pts[0][1], pts[-1][0] - pts[0][0])
        nx, ny = -math.sin(ang), math.cos(ang)
        cands = [(cx0, cy0)]
        for u in (0.5, 0.42, 0.58, 0.34, 0.66, 0.26, 0.74):
            mx = pts[0][0] + (pts[-1][0] - pts[0][0]) * u
            my = pts[0][1] + (pts[-1][1] - pts[0][1]) * u
            for sgn in (1.0, -1.0):
                for off in (0.5 * w + 16.0, w + 22.0, 1.7 * w):
                    cands.append((mx + nx * off * sgn, my + ny * off * sgn))

        def score(c):
            bx = (c[0] - w / 2, c[1] - h / 2, c[0] + w / 2, c[1] + h / 2)
            if bx[0] < 10 or bx[2] > W - 10 or bx[1] < 10 or bx[3] > H - 10:
                return 1e9
            s = 0.0
            for ob in obst:
                s += _box_overlap(bx, ob)
            cap_ov = _box_overlap(bx, cap)
            return s + (cap_ov * 12.0 if cap_ov else 0.0)

        best = min(cands, key=score)
        if score(best) >= 1e8:
            continue
        if abs(best[0] - cx0) > 0.5 or abs(best[1] - cy0) > 0.5:
            if score(best) < score((cx0, cy0)) - 0.5:
                it["label_at"] = (float(best[0]), float(best[1]))


def layout(items, cam, t):
    """Project each planned element onto the frame; nothing is re-solved here.

    The only per-frame reshaping left is the frame-edge clamp, which is a
    continuous function of the camera (a label near the edge slides along it
    instead of being re-searched to another slot).
    """
    claimed, boxes, placed = [], [], []
    for it in items:
        ov = it["ov"]
        kind = ov["kind"]
        if kind in ("route", "measure", "compare", "pipeline", "border", "split"):
            # Geo line-work is projected at draw time and claims no text pixels:
            # a full-frame box here would make the overlap audit report every
            # caption as colliding with the highway.
            it["anchor"] = (W / 2.0, H / 2.0)
            it["box"] = (-1e6, -1e6, -1e6, -1e6)
            if kind == "measure":
                it["label_lock"] = _MEASURE_LOCK.get(it.get("key"))
            placed.append(it)
            continue
        if kind == "card" and ov.get("face") == "insert":
            it.update(box=(0.0, 0.0, float(W), float(H)), anchor=(W / 2.0, H / 2.0))
            placed.append(it)
            continue
        if kind == "rider":
            import border as _border
            raw = [(float(p[0]), float(p[1])) for p in (ov.get("pts") or [])]
            if len(raw) >= 2:
                screen = [cam(px, py) for px, py in raw]
                frac = _border.rider_frac(t, it["win"][0], ov.get("reveal") or 0,
                                          ov.get("travel") or 3.0, lag=float(ov.get("lag") or 0))
                x, y, _dx, _dy = _border.point_along(screen, max(0.02, frac))
            else:
                x, y = W / 2.0, H / 2.0
            hh = float(ov.get("h", 0.07)) * H
            it["anchor"] = (x, y)
            it["box"] = (x - hh * 0.5, y - hh * 0.5, x + hh * 0.5, y + hh * 0.5)
            placed.append(it)
            continue
        if kind == "flash":
            # A flash is a full-frame exposure with no text and no subject box.
            # It used to be dropped here — `if kind == "flash" and "box" not in
            # it: continue` — and since `draw_overlays` only draws items that
            # layout placed, the 14.22-14.58 s transition flash was authored,
            # measured and never drawn: the 14.73 s cream plate then cut over with
            # no transition at all. It now owns the frame for its window.
            it.update(box=(0.0, 0.0, float(W), float(H)), anchor=(W / 2.0, H / 2.0))
            placed.append(it)
            continue
        pl = _PLAN.get(it.get("key"))
        spr = None
        if kind in TEXT_KINDS:
            if pl is not None and pl.get("spr") is not None and kind != "wordmark":
                spr = pl["spr"]
            else:
                spr = _text_for(ov, cam, (pl or {}).get("scale", 1.0))
            if spr is None:
                it["drop_reason"] = "nosprite"
                continue
        elif kind in ("inset", "archive", "medallion"):
            if kind == "medallion":
                spr = (pl or {}).get("spr") or stagecraft.medallion_from(ov)
            else:
                spr = (pl or {}).get("spr") or _media_sprite(ov)
            if spr is None:
                it["drop_reason"] = "nosprite"
                continue
            it["spr"] = spr
        if pl is None:                      # unplanned element: authored anchor
            anchor = _anchor(ov, cam)
            if kind == "capital":
                it["dot"] = anchor
            box = _plan_box(ov, spr, anchor[0], anchor[1])
            it.update(box=box, anchor=anchor, spr=spr, need_leader=bool(ov.get("leader")),
                      dot=it.get("dot"))
            claimed.append(box)
            placed.append(it)
            boxes.append(box)
            continue

        if pl["mode"] == "screen":
            x, y = pl["x"], pl["y"]
            if pl.get("off"):
                x, y = x + pl["off"][0], y + pl["off"][1]
        elif pl["mode"] == "path":
            ps = stage.pose(ov, cam, t, it["win"][0], it["win"][1])
            if ps is None:
                continue
            x, y = ps[0], ps[1]
            it["heading"] = ps[2]
        else:
            lon, lat = pl["lon"], pl["lat"]
            # A rider's position is the path at this frame, not the geo it was
            # planned at. A sea prop is pushed off land before the anchor is set,
            # so the box QC sees is the box that is drawn.
            if kind == "prop" and (ov.get("track") or {}).get("pts"):
                lon, lat, heading = staging.ride_pose(
                    ov["track"]["pts"], t, it["win"][0], ov["track"])
                it["ride_yaw"] = staging.asset_yaw(heading)
                if ov.get("sea") or ov["track"].get("sea"):
                    lon, lat = staging.snap_to_sea(lon, lat, heading)
            elif kind == "prop" and ov.get("sea"):
                lon, lat = staging.snap_to_sea(lon, lat, float(ov.get("heading") or 0))
            x, y = cam(lon, lat)
            if pl.get("off"):
                x, y = x + pl["off"][0], y + pl["off"][1]
        anchor = (x, y)
        if kind == "capital":
            dot_geo = pl.get("dot") or ov.get("geo")
            dot = cam(dot_geo[0], dot_geo[1]) if dot_geo else anchor
            it["dot"] = dot
        need_leader = bool(pl.get("leader"))
        it["scale"] = float(pl.get("scale") or 1.0)
        if pl.get("fit_w"):
            # the width this name was set to inside its own country: a rebuild
            # at another ink (cream <-> dark) has to keep the same fit
            it["fit_w"] = pl["fit_w"]
        if pl.get("text2"):
            it["text2"] = pl["text2"]
        box = _plan_box(ov, spr, x, y)
        if kind == "wordmark":
            # The authored position is x = 0.46 W. With the sprite at its 0.90 W
            # cap that leaves 11 px between the `U` and the left edge (measured at
            # 0.25 s), so the wordmark is always centred and then pushed in until
            # both side margins are at least 5 % W. Both are continuous functions
            # of the camera, so the mark still moves with the zoom instead of
            # jumping. A `bleed` wordmark is the reference's frame-wide treatment
            # (7.6 s): it stays centred and is allowed to run off both edges.
            # A `bleed` wordmark used to sit at its authored x with no clamp,
            # because it was authored wider than the frame. It is now capped at
            # 0.88 W (see `_text_for`), which is only safe while it is centred:
            # at 0.42 W a 950 px mark would still lose 21 px off the left edge,
            # so both kinds take the same continuous clamp.
            half = (spr.width) / 2.0
            x = min(max(W / 2.0, 0.05 * W + half), W - 0.05 * W - half)
            y = pl["y"] if pl["mode"] == "screen" else y
            box = _plan_box(ov, spr, x, y)
            anchor = (x, y)
        # a geo-anchored name whose place is off the frame is not dragged onto
        # it (Hormuz 3.5 s: `Abqaiq` clamped beside Yanbu, 1 100 km away)
        geo_off = kind in ("label", "capital") and pl["mode"] == "geo" and not (
            -60 <= anchor[0] <= W + 60 and -60 <= anchor[1] <= H + 60)
        if kind in ("label", "display", "capital"):
            cb = _clamp_box(box, spr, margin=26)
            drag = math.hypot(cb[0] - box[0], cb[1] - box[1])
            # a name whose ground is entirely off the frame is simply not drawn
            # (a geo label pinned to the safe margin before the camera arrives
            # read as `Belgium` on the sea at 12.0 s); the pin is for a name that
            # is partly on the frame and owes the viewer its dwell
            if geo_off and (box[2] < 0 or box[0] > W or box[3] < 0 or box[1] > H):
                continue
            if geo_off or (kind in ("label", "capital") and pl["mode"] == "geo"
                           and drag > 40):
                # EDGE_HOLD. A geo name was dropped the frame its ground left the
                # frame (or the moment the frame-edge clamp had to drag it more
                # than 40 px), and TEXT_DWELL then read a window that was
                # authored 1.3 s+ as a 0.77 s flash: greenland's `Greenland` read
                # 0.767 s and 1.033 s while the camera glided off its seat
                # (84 -> 83 regression). A name the viewer has been shown is
                # owed MIN_DWELL of screen time: until it has had that, it holds
                # on the frame's safe margin (26 px in, above the caption band)
                # instead of leaving with the map. Past its dwell the old rule
                # stands - the name leaves with its place, so a long glide does
                # not pin a stale word to the edge.
                need = float(MIN_DWELL.get(kind, 1.30)) + FADE_OUT
                wa = float(it["win"][0] or 0.0)
                if t <= wa + need + 1e-6:
                    # the pin holds the name at the margin. If the clamp has
                    # taken it off its own country (chile's `CHILE` at 1.4 s, a
                    # 120 deg view, pinned to the bottom margin over the Pacific)
                    # it is not shown: a name is never let out to sea for its dwell.
                    reg0 = ov.get("region")
                    if reg0:
                        cxb, cyb = (cb[0] + cb[2]) / 2.0, (cb[1] + cb[3]) / 2.0
                        try:
                            if labels_v2.share_box(reg0, (cxb - 3, cyb - 3, cxb + 3, cyb + 3), cam) < 0.5:
                                continue
                        except Exception:                         # noqa: BLE001
                            pass
                    it["pinned"] = True
                else:
                    continue
            if abs(cb[0] - box[0]) > 0.5 or abs(cb[1] - box[1]) > 0.5:
                box = cb
                x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
                anchor = (x, y)
        it.update(box=box, anchor=anchor, spr=spr, need_leader=need_leader,
                  aim=pl.get("aim"))
        claimed.append(box)
        placed.append(it)
        boxes.append(box)
    _place_measure_labels(items, cam, t, boxes)
    return claimed, boxes


def _quote_card(spr1, spr2):
    """Quote card: soft shadow, gradient plate, gold rule, bevel rim.

    The card existed in the timeline but `TEXT_KINDS` sent it into the sprite
    pass, which has no quote branch — it returned None and the whole 2.45 s
    beat drew nothing (found by the frame-by-frame dwell audit). Now that it is
    drawn, it gets the same finish as the chips: a gradient body, a 1 px rim
    with a lit top edge, a gold rule on the left and a real drop shadow.
    """
    w = max(spr1.width, spr2.width) + 80
    h = spr1.height + spr2.height + 60
    pad = 26
    im = Image.new("RGBA", (int(w + pad), int(h + pad)), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([pad * 0.5, pad * 0.5 + 8, pad * 0.5 + w, pad * 0.5 + h + 8],
                                         radius=26, fill=(0, 0, 0, 130))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)))
    body = np.zeros((int(h) + 2, int(w) + 2, 3), np.uint8)
    yy = np.linspace(0, 1, body.shape[0])[:, None, None]
    top = np.array([32, 37, 46], float)
    bot = np.array([12, 14, 19], float)
    body[:] = np.clip(top[None, None, :] * (1 - yy) + bot[None, None, :] * yy, 0, 255).astype(np.uint8)
    body_im = Image.fromarray(body).convert("RGBA")
    mask = Image.new("L", body_im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, int(w), int(h)], radius=26, fill=238)
    body_im.putalpha(mask)
    im.alpha_composite(body_im, (int(pad * 0.5), int(pad * 0.5)))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([pad * 0.5 + 0.5, pad * 0.5 + 0.5, pad * 0.5 + w, pad * 0.5 + h],
                        radius=26, outline=(255, 255, 255, 62), width=1)
    d.line([(pad * 0.5 + 26, pad * 0.5 + 1.5), (pad * 0.5 + w - 26, pad * 0.5 + 1.5)],
           fill=(255, 255, 255, 84), width=1)
    d.rounded_rectangle([pad * 0.5 + 12, pad * 0.5 + 16, pad * 0.5 + 16, pad * 0.5 + h - 16],
                        radius=2, fill=(255, 206, 120, 230))
    im.alpha_composite(spr1, (int(pad * 0.5 + (w - spr1.width) / 2), int(pad * 0.5 + 18)))
    im.alpha_composite(spr2, (int(pad * 0.5 + (w - spr2.width) / 2),
                              int(pad * 0.5 + 26 + spr1.height)))
    return im


def _clamp_pt(x, y, w, h, margin=14.0):
    """Pull a painted centre in until its own glyph box is inside the frame.

    Text boxes have been clamped since the UK loop labels, but everything that
    is *not* an `it["box"]` text — the route's gap X, a blast frame, a 3D prop
    pasted at a coastline — was drawn at exactly its projected point. When that
    point sits in the last 80 px of the frame the glyph is cut by the edge
    (Darien 2.2-3.7 s: the white X at Panama, half of it outside the right
    border). Clamping the painted centre keeps the mark legible.
    """
    if w >= W - 2 * margin:
        return W / 2, y
    if h >= H - 2 * margin:
        return x, H / 2
    return (min(max(x, margin + w / 2), W - margin - w / 2),
            min(max(y, margin + h / 2), H - margin - h / 2))


def _clamp_box(box, spr, margin=26):
    """Keep a screen-anchored label inside the frame.

    The loop labels (70.9-77.1 s) are anchored at lon -13/-14, which is off the
    left edge of a UK frame: the word was drawn half clipped and its callout
    entered from outside. Pulling the box inside and letting the leader do the
    pointing is the reference's own grammar.
    """
    w = box[2] - box[0]
    h = box[3] - box[1]
    # the caption band owns the bottom of the frame: a label clamped down there
    # printed on top of the caption (`Northern Ireland`, 76.8 s)
    ylim = min(H - margin, gv2.CAPTION_Y - 0.055 * H) - h
    x0 = min(max(box[0], margin), W - margin - w)
    y0 = min(max(box[1], margin), ylim)
    return (x0, y0, x0 + w, y0 + h)


def _edge_point(box, target, pad=8.0):
    """Where a leader line leaves its text box: on the box edge facing the target.

    It used to start inside the box (0.18 w, 0.30 h from the centre), so the
    line was drawn straight through the label's own letters.
    """
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    dx, dy = target[0] - cx, target[1] - cy
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return (cx, cy)
    sx = (box[2] - box[0]) / 2 + pad
    sy = (box[3] - box[1]) / 2 + pad
    t = min(sx / abs(dx) if dx else 1e9, sy / abs(dy) if dy else 1e9)
    return (cx + dx * t, cy + dy * t)


# ------------------------------------------------------------ map line-work
# Two devices the UK episode never needed and the Darien reference cannot work
# without: the route line (the Pan-American Highway, drawn on in yellow, broken
# by a red X where the Gap is) and a measured span (the reference's 160 km
# double arrow). Both are geometry in lon/lat, projected per frame, so they stay
# glued to the terrain through every zoom.

def _chaikin(pts, it=2):
    """Corner-cutting of the authored waypoints (a road, not a zigzag)."""
    for _ in range(it):
        out = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            out.append((0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]))
            out.append((0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]))
        out.append(pts[-1])
        pts = out
    return pts


def _resample(pts, step=3.0):
    """Dense sample of a polyline every `step` px (so dashes have length)."""
    out = [pts[0]]
    carry = 0.0
    for a, b in zip(pts, pts[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        seg = math.hypot(dx, dy)
        if seg < 1e-6:
            continue
        t = (step - carry) / seg if carry else 0.0
        while t <= 1.0:
            out.append((a[0] + dx * t, a[1] + dy * t))
            t += step / seg
        carry = (carry + seg) % step
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out


def _dash_runs(pts, on, off):
    """Split a dense polyline into the 'on' runs of a dash pattern."""
    runs, cur = [], [pts[0]]
    left, drawing = on, True
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b[0] - a[0], b[1] - a[1])
        if seg <= 1e-6:
            continue
        pos = 0.0
        while pos < seg - 1e-9:
            take = min(left, seg - pos)
            p0 = (a[0] + (b[0] - a[0]) * pos / seg, a[1] + (b[1] - a[1]) * pos / seg)
            pos += take
            p1 = (a[0] + (b[0] - a[0]) * pos / seg, a[1] + (b[1] - a[1]) * pos / seg)
            if drawing:
                cur.append(p1)
            left -= take
            if left <= 1e-9:
                if drawing and len(cur) > 1:
                    runs.append(cur)
                    cur = []
                drawing = not drawing
                left = on if drawing else off
                if drawing:
                    cur = [p1]
    if drawing and len(cur) > 1:
        runs.append(cur)
    return runs


def _dot(fr, xy, r, al, core=(255, 255, 255), halo=True):
    """A reference-style waypoint: white core, black ring, soft glow."""
    if halo:
        lay = Image.new("RGBA", (int(4 * r + 40), int(4 * r + 40)), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        c = (lay.width / 2, lay.height / 2)
        d.ellipse([c[0] - r * 1.9, c[1] - r * 1.9, c[0] + r * 1.9, c[1] + r * 1.9],
                  fill=core + (int(90 * al),))
        lay = lay.filter(ImageFilter.GaussianBlur(r * 0.9))
        fr.alpha_composite(lay, (int(xy[0] - c[0]), int(xy[1] - c[1])))
    d = ImageDraw.Draw(fr)
    d.ellipse([xy[0] - r - 2, xy[1] - r - 2, xy[0] + r + 2, xy[1] + r + 2],
              fill=(0, 0, 0, int(190 * al)))
    d.ellipse([xy[0] - r, xy[1] - r, xy[0] + r, xy[1] + r], fill=core + (int(250 * al),))


def glow_paste(fr, spr, x, y, al, col, radius, strength=1.0, sc=1.0):
    """A coloured bloom behind a sprite — the reference's neon type treatment.

    The green `Darién G...` wordmark at 7.6 s and the skull at 9.9 s both sit on
    a heavy coloured halo that is wider than the glyphs and clearly *behind* them.
    The sprite's own alpha is the stencil, tinted to `col` and blurred by
    `radius` px, composited twice (wide/weak, tight/strong) so the core stays
    saturated and the edge fades instead of stopping.
    """
    if spr is None or al <= 0.01:
        return
    s = spr
    if abs(sc - 1) > 0.01:
        s = spr.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))),
                       Image.BILINEAR)
    pad = int(radius * 2.4) + 4
    a = s.getchannel("A")
    for r, k in ((radius, 0.55), (radius * 0.48, 0.85)):
        lay = Image.new("RGBA", (s.width + 2 * pad, s.height + 2 * pad), (0, 0, 0, 0))
        tint = Image.new("RGBA", s.size, tuple(col) + (0,))
        tint.putalpha(a.point(lambda v: int(v * k * strength)))
        lay.alpha_composite(tint, (pad, pad))
        lay = lay.filter(ImageFilter.GaussianBlur(max(1.0, r)))
        fr.alpha_composite(_scaled(lay, al), (int(x - lay.width / 2), int(y - lay.height / 2)))


def _scaled(im, al):
    if al >= 0.999:
        return im
    out = im.copy()
    out.putalpha(out.getchannel("A").point(lambda v: int(v * al)))
    return out


def _skull(h_px, col=(255, 250, 250)):
    """The reference's danger mark: a cartoon skull over crossed bones.

    Drawn, not stitched: the archive has no skull asset, and at 9.9 s the mark is
    ~0.30 H tall with a red bloom, so a scaled-down 32 px icon would fall apart.
    """
    key = ("skull", int(h_px // 2 * 2), tuple(col))
    hit = _ART_CACHE.get(key)
    if hit is not None:
        _ART_CACHE.move_to_end(key)
        return hit
    S = max(32, int(h_px)) * 3
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bone = tuple(min(255, int(c * 0.96)) for c in col) + (255,)
    bw = S * 0.115
    for sgn in (1, -1):
        x0, y0 = S * (0.5 - sgn * 0.30), S * (0.5 + sgn * 0.30)
        x1, y1 = S * (0.5 + sgn * 0.30), S * (0.5 - sgn * 0.30)
        d.line([(x0, y0), (x1, y1)], fill=bone, width=int(bw))
        for (bx, by), ph in (((x0, y0), 0.0), ((x1, y1), 0.0)):
            for o in (-0.055, 0.055):
                r = bw * 0.62
                d.ellipse([bx + o * S - r, by - r * sgn * 0.2 - r, bx + o * S + r, by - r * sgn * 0.2 + r],
                          fill=bone)
    # cranium + jaw
    cx, cy, rx, ry = S * 0.5, S * 0.455, S * 0.255, S * 0.235
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry * 0.92], fill=tuple(col) + (255,))
    d.rounded_rectangle([cx - rx * 0.52, cy + ry * 0.55, cx + rx * 0.52, cy + ry * 1.02],
                        radius=int(rx * 0.18), fill=tuple(col) + (255,))
    # eye sockets, nose, teeth in the ink of the bloom behind
    ink = (18, 8, 10, 255)
    for sx in (-1, 1):
        ex = cx + sx * rx * 0.42
        d.ellipse([ex - rx * 0.28, cy - ry * 0.34, ex + rx * 0.28, cy + ry * 0.20], fill=ink)
    d.polygon([(cx, cy + ry * 0.18), (cx - rx * 0.13, cy + ry * 0.48),
               (cx + rx * 0.13, cy + ry * 0.48)], fill=ink)
    for i in (-2, -1, 0, 1, 2):
        d.line([(cx + i * rx * 0.19, cy + ry * 0.62), (cx + i * rx * 0.19, cy + ry * 0.98)],
               fill=ink, width=max(2, int(rx * 0.055)))
    im = im.resize((int(h_px * 0.92), int(h_px * 0.92)), Image.LANCZOS)
    _ART_CACHE[key] = im
    return im


def draw_danger(fr, ov, cam, t, a, b, al):
    """Red danger zone: a bloom over the region plus the skull mark.

    REF t=09.90 s: the highlighted jungle is a hot red cloud that bleeds past the
    coastline, with a white skull-and-crossbones sitting in the middle of it. The
    region fill alone (plate fills) is flat and reads as a sticker.
    """
    g = ov.get("lonlat") or ov.get("geo") or [-77.6, 8.4]
    x, y = cam(float(g[0]), float(g[1]))
    grow = min(1.0, max(0.0, (t - a) / float(ov.get("grow", 0.45))))
    grow = 1.0 - (1.0 - grow) ** 3
    r = float(ov.get("r", 0.34)) * W * grow
    col = _hex(ov.get("col", [214, 22, 20]))
    if r > 3:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dl = ImageDraw.Draw(lay)
        for k, kk in ((1.0, 0.55), (0.62, 0.85)):
            dl.ellipse([x - r * k, y - r * k * 0.86, x + r * k, y + r * k * 0.86],
                       fill=col + (int(150 * kk * al),))
        fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r * 0.32)))
    n = 1
    if ov.get("skull", True) and grow > 0.35:
        h_px = float(ov.get("skull_h", 0.30)) * H
        spr = _skull(h_px)
        sc = 0.86 + 0.14 * grow
        if -spr.width <= x <= W + spr.width and -spr.height <= y <= H + spr.height:
            x, y = _clamp_pt(x, y, spr.width * sc, spr.height * sc, margin=12.0)
        else:
            return n
        glow_paste(fr, spr, x, y, al, col, h_px * 0.10, 1.0, sc)
        paste(fr, spr, x, y, al=al * min(1.0, (grow - 0.35) / 0.4), sc=sc)
        n += 1
    return n


# Hero line-work (routes, roads, cables, fronts) is the subject of the shot, not
# a hairline: the Darién render drew the Pan-American at 5-9.5 px against a
# reference whose highway reads at ~24 px on a 1080 frame. Every route is drawn
# at least HERO_MIN_PX (at 1080 wide) with a glow and a dark outline; a story
# may ask for thicker, never thinner. QC HERO_LINE measures the drawn stroke.
HERO_MIN_PX = 22.0
HERO_MIN_GLOW = 1.0
HERO_OUTLINE_PX = 3.0
# Boxes already claimed by type, so a station or measure label can step aside.
AVOID_BOXES: list = []


def _thick_line(d, run, fill, width):
    """A wide polyline with no seams: PIL's joints on 3 px segments leave dark
    ticks across a 22 px stroke, so every vertex also gets a round cap."""
    wi = max(1, int(round(width)))
    d.line(run, fill=fill, width=wi, joint="curve")
    if wi >= 6:
        r = wi / 2.0
        step = max(1, int(r / 3.0))
        for x, y in run[::step] + [run[-1]]:
            d.ellipse([x - r, y - r, x + r, y + r], fill=fill)


def route_px(ov):
    """(stroke px, glow k) a route is actually drawn with.

    `thin` is a dashed great-circle, a few pixels wide (floor 2 px, no glow
    unless authored). `fine: true` is a march of dots or a supply trace, not
    the hero stroke: it keeps the authored width (floor 4 px) so an army path
    is not forced up to the 22 px highway. The hero floor is for a road that
    is the subject of the shot.
    """
    authored = float(ov.get("w", 0.006)) * W
    if ov.get("thin"):
        return max(2.0, authored), float(ov.get("glow", 0) or 0)
    if ov.get("fine"):
        return max(4.0, authored), float(ov.get("glow", 0.35))
    authored = max(2.0, authored)
    w = max(authored, HERO_MIN_PX * W / 1080.0)
    glow_k = max(float(ov.get("glow", 1.0)), HERO_MIN_GLOW)
    return w, glow_k


def draw_route(fr, ov, cam, t, a, b, al):
    """Route polyline: halo, glowing stroke, dash pattern, gap mark, waypoints."""
    if ov.get("look") == "bolt":
        return stagecraft.draw_bolt(fr, ov, cam, t, a, al)
    pts = [cam(float(x), float(y)) for x, y in ov["pts"]]
    if getattr(cam, "proj", None) == "globe":
        # a vertex on the far side is parked off-canvas; dropping it stops the
        # stroke from shooting across space to that point
        pts = [p for p in pts if p[0] > -2000 and p[1] > -2000]
    if len(pts) < 2:
        return 0
    w_auth = max(2.0, float(ov.get("w", 0.006)) * W)
    w, glow_k = route_px(ov)
    col = _hex(ov.get("col", [250, 214, 16]))
    full = _resample(_chaikin(pts, 2), 3.0)
    dur = float(ov.get("reveal") or 0)
    reveal = dur
    f = 1.0 if dur <= 0 or ov.get("_continued") else min(1.0, max(0.0, (t - a) / dur))
    # the pen eases out (same curve as the station head in _decorate_line)
    f = 1.0 - (1.0 - f) ** 2
    rec = full
    if dur > 0 and f < 0.999:
        n = max(2, int(len(full) * f))
        rec = full[:n]
    dash = ov.get("dash")
    k_dash = max(1.0, w / w_auth)         # a dash pattern authored for a hairline
    runs = (_dash_runs(rec, float(dash[0]) * k_dash, float(dash[1]) * k_dash)
            if dash else [rec])
    if str(ov.get("style") or "") == "barber" and len(rec) > 1:
        # white ribbon under the coloured dashes (the long-haul route)
        rib = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        _thick_line(ImageDraw.Draw(rib), rec, (255, 255, 255, int(235 * al)), max(4.0, w * 0.85))
        fr.alpha_composite(rib)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # dark outline, or a light casing when the story asks for one (a fence)
    casing = ov.get("casing")
    outline = tuple(int(c) for c in casing) if casing else (0, 0, 0)
    out_a = int(235 * al) if casing else int(150 * al)
    out_w = w + (8 if casing else 2 * HERO_OUTLINE_PX)
    for run in runs:
        if len(run) > 1:
            _thick_line(d, run, outline + (out_a,), out_w)
    fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.4)))
    if glow_k > 0:
        glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dg = ImageDraw.Draw(glow)
        for run in runs:
            if len(run) > 1:
                _thick_line(dg, run, col + (int(min(255, 150 * glow_k) * al),),
                            w * min(2.1 * max(1.0, glow_k), 2.6))
        fr.alpha_composite(glow.filter(ImageFilter.GaussianBlur(min(30.0, w * 0.6 * max(1.0, glow_k)))))
    core = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(core)
    for run in runs:
        if len(run) > 1:
            _thick_line(d2, run, col + (255,), w)
    if al < 0.999:
        core.putalpha(core.getchannel("A").point(lambda v: int(v * al)))
    fr.alpha_composite(core)
    if str(ov.get("style") or "") == "pipe" and len(rec) > 1:
        # a pipeline is a casing plus a bright bore, not one flat ribbon
        bore = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        db = ImageDraw.Draw(bore)
        light = tuple(min(255, c + 70) for c in col)
        for run in runs:
            if len(run) > 1:
                _thick_line(db, run, light + (int(235 * al),), max(4.0, w * 0.38))
        fr.alpha_composite(bore)
    if ov.get("head") and len(rec) > 3:
        # arrowhead on the drawn tip (a front advancing / a counter-stroke)
        tip = rec[-1]
        back = rec[max(0, len(rec) - 1 - max(3, int(w * 1.2 / 3.0)))]
        ang = math.atan2(tip[1] - back[1], tip[0] - back[0])
        hl, hw_ = w * 2.6, w * 1.55
        bx, by = tip[0] - math.cos(ang) * hl * 0.35, tip[1] - math.sin(ang) * hl * 0.35
        p0 = (bx + math.cos(ang) * hl, by + math.sin(ang) * hl)
        p1 = (bx - math.sin(ang) * hw_, by + math.cos(ang) * hw_)
        p2 = (bx + math.sin(ang) * hw_, by - math.cos(ang) * hw_)
        hd = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dh = ImageDraw.Draw(hd)
        dh.polygon([p0, p1, p2], fill=(0, 0, 0, int(160 * al)))
        fr.alpha_composite(hd.filter(ImageFilter.GaussianBlur(3)))
        hd2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(hd2).polygon([p0, p1, p2], fill=col + (int(255 * al),))
        fr.alpha_composite(hd2)
    n_drawn = 1 if runs else 0
    n_drawn += _decorate_line(fr, ov, rec, cam, t, a, al, w, col)
    for xy in ov.get("dots") or []:
        _dot(fr, cam(float(xy[0]), float(xy[1])), max(5.0, w * 0.62 + 4.0), al)
    gap = ov.get("gap")
    if gap:
        # The reference marks the break itself, not the line: a bright X with a
        # red bloom, sized to the frame rather than to the map.
        g = gap.get("lonlat") or gap
        x, y = cam(float(g[0]), float(g[1]))
        r = float(gap.get("size", 0.075)) * W * min(1.0, 0.35 + 0.65 * al)
        if reveal > 0:
            r *= min(1.0, max(0.0, (t - a) / max(0.12, reveal * 0.7)))
        if r > 2:
            # the mark itself must stay whole: at 2.2-3.7 s the X sits on Panama
            # which is off the right edge of the pan, so half of it was cut by
            # the border. Clamp the glyph, not its geography — but only while its
            # anchor is still (nearly) in view: at 0.0-1.6 s Panama is thousands
            # of px away and a mark pinned to the edge would announce a place
            # that is not in the shot.
            if not (-r <= x <= W + r and -r <= y <= H + r):
                return n_drawn + _dress_route(fr, ov, cam, full, rec, t, a, al, w, col)
            x, y = _clamp_pt(x, y, r * 1.3, r * 1.3, margin=6.0)
            xk = float(ov.get("x_glow", 1.0))
            bloom = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            db = ImageDraw.Draw(bloom)
            for k in (1.0, 0.62):
                for sgn in (1, -1):
                    db.line([(x - r * k * 0.8, y - sgn * r * k * 0.8),
                             (x + r * k * 0.8, y + sgn * r * k * 0.8)],
                            fill=(240, 40, 34, int(min(255, 200 * xk) * al)),
                            width=int(r * 0.46 * (1.0 + 0.4 * (xk - 1.0))))
            fr.alpha_composite(bloom.filter(ImageFilter.GaussianBlur(r * 0.22)))
            d3 = ImageDraw.Draw(fr)
            for sgn in (1, -1):
                d3.line([(x - r * 0.55, y - sgn * r * 0.55), (x + r * 0.55, y + sgn * r * 0.55)],
                        fill=(255, 255, 255, int(252 * al)),
                        width=max(3, int(r * 0.17 * float(ov.get("x_w", 1.0)))))
            n_drawn += 1
    if ov.get("flow") or ov.get("stations") or ov.get("caps"):
        n_drawn += stagecraft.dress_route(fr, ov, cam, t, a, rec, col, w, al,
                                           f if reveal > 0 else 1.0)
    return n_drawn


def _decorate_line(fr, ov, rec, cam, t, a, al, w, col):
    """Flow chevrons, front ticks, stations and endpoint discs on a route.

    A pipeline or a front is drawn on, not dropped as one mesh: the stroke
    reveal (already applied to `rec`) is the pen, stations light when the pen
    passes them, and chevrons keep moving after the line is complete.
    """
    style = str(ov.get("style") or "")
    want_flow = bool(ov.get("flow") or style == "flow")
    want_front = bool(ov.get("front") or style == "front")
    stations = ov.get("stations") or []
    if not (want_flow or want_front or stations or ov.get("ends")):
        return 0
    n = 0
    d = ImageDraw.Draw(fr)
    if want_flow and len(rec) > 1:
        for poly in staging.chevron_polylines(
                rec, t, spacing=max(70.0, w * 4.4), speed=78.0, size=max(9.0, w * 0.72)):
            d.line(poly, fill=col + (int(235 * al),), width=max(3, int(w * 0.34)), joint="curve")
            n += 1
    if want_front and len(rec) > 1:
        for seg in staging.front_ticks(rec, spacing=max(30.0, w * 2.1), length=max(11.0, w * 0.9)):
            d.line(seg, fill=col + (int(245 * al),), width=max(3, int(w * 0.28)))
            n += 1
    reveal = float(ov.get("reveal") or 0.0)
    head = 1.0
    if reveal > 0:
        f = min(1.0, max(0.0, (t - a) / reveal))
        head = 1.0 - (1.0 - f) ** 2
    if stations and ov.get("pts"):
        for s, on in zip(stations, staging.stations_lit(ov["pts"], stations, head)):
            geo = s.get("geo")
            if not geo:
                continue
            x, y = cam(float(geo[0]), float(geo[1]))
            if not (-40 <= x <= W + 40 and -40 <= y <= H + 40):
                continue
            r = max(8.0, w * 0.55) * (1.0 if on else 0.62)
            ink = col if on else (170, 176, 184)
            d.ellipse([x - r, y - r, x + r, y + r],
                      fill=ink + (int((245 if on else 120) * al),),
                      outline=(255, 255, 255, int(230 * al)), width=3)
            # Names go through the text planner (pass_stage adds a label).
            # Drawing them here as well put "Orleans" on top of the disc.
            if on and s.get("name") and not ov.get("station_labels"):
                spr = _sprite(str(s["name"]), 34, (255, 255, 255), "montserrat_black",
                              0, TWO_TIER, 0.02)
                paste(fr, spr, x, y + r + spr.height * 0.62, al=al)
            n += 1
    if ov.get("ends") and len(rec) >= 2:
        for x, y in (rec[0], rec[-1]):
            r = max(8.0, w * 0.5)
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (int(250 * al),),
                      outline=(255, 255, 255, int(245 * al)), width=3)
            n += 1
    return n
def _dress_route(fr, ov, cam, full, rec, t, a, al, w, col):
    """Retired. Flow, stations, riders and sea seating are stage.py.

    The name stays so an old call fails closed (draws nothing) instead of
    painting a second copy of the line.
    """
    return 0


def draw_pulse(fr, ov, x, y, t, a, al):
    """Strike rings: `n` concentric rings expanding from a point and fading.

    The battlefield answer to a cheap explosion sprite — the hit is marked by
    where it lands, not by a fireball sitting on the map. `r` is the outer
    radius (share of W), `period` the seconds per ring, `col` the ring colour.
    """
    n = int(ov.get("n", 3))
    period = float(ov.get("period", 0.9))
    rmax = float(ov.get("r", 0.12)) * W
    col = _hex(ov.get("col", [255, 70, 60]))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    u0 = max(0.0, t - a)
    for i in range(n):
        u = (u0 - i * period / n) / period
        if u < 0:
            continue
        u = u % 1.0
        r = rmax * (0.12 + 0.88 * (1 - (1 - u) ** 2))
        fade = (1 - u) ** 1.3
        wid = max(4, int(W * 0.012 * (1.2 - 0.6 * u)))
        d.ellipse([x - r, y - r, x + r, y + r], outline=col + (int(235 * fade * al),), width=wid)
    core = max(8.0, rmax * 0.10)
    d.ellipse([x - core, y - core, x + core, y + core], fill=col + (int(240 * al),),
              outline=(255, 255, 255, int(240 * al)), width=3)
    glow = lay.filter(ImageFilter.GaussianBlur(9))
    fr.alpha_composite(glow)
    fr.alpha_composite(lay)
    return 1


def gauge_size(ov):
    gh = float(ov.get("h", 0.34)) * H
    return gh * 0.62, gh * 1.12


def draw_gauge(fr, ov, x, y, t, a, al):
    """A tide / level gauge: a glass column whose water rises from rise[0] to
    rise[1] over `dur` s, a big live readout, and labelled threshold marks
    (`marks: [[23, "LANDING CRAFT"], [29, "LST"]]`) that light when reached."""
    v0, v1 = [float(v) for v in ov["rise"]]
    vmax = float(ov.get("max", max(v0, v1) * 1.1))
    dur = float(ov.get("dur", 1.6))
    unit = str(ov.get("unit", ""))
    u = min(1.0, max(0.0, (t - a - 0.2) / max(0.1, dur)))
    u = 1 - (1 - u) ** 2
    v = v0 + (v1 - v0) * u
    gw, gh = gauge_size(ov)
    cw, ch = gw * 0.30, gh * 0.78
    cx0, cy0 = x - gw / 2 + gw * 0.08, y - gh / 2 + gh * 0.13
    cx1, cy1 = cx0 + cw, cy0 + ch
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle([cx0 - 8, cy0 - 8, cx1 + 8, cy1 + 8], radius=int(cw * 0.35),
                        fill=(8, 16, 24, int(170 * al)), outline=(255, 255, 255, int(235 * al)), width=5)
    lvl = cy1 - ch * min(1.0, v / vmax)
    water = _hex(ov.get("col", [70, 190, 255]))
    d.rounded_rectangle([cx0, lvl, cx1, cy1], radius=int(cw * 0.25), fill=water + (int(235 * al),))
    d.rectangle([cx0, lvl, cx1, lvl + 6], fill=(220, 245, 255, int(240 * al)))
    for mv, mlab in ov.get("marks") or []:
        my = cy1 - ch * min(1.0, float(mv) / vmax)
        hit = v >= float(mv) - 1e-6
        mc = (255, 214, 40) if hit else (200, 205, 210)
        d.line([(cx0 - 14, my), (cx1 + 18, my)], fill=mc + (int(250 * al),), width=6)
        spr = _sprite(f"{float(mv):g} {unit}  {mlab}".strip(), 46, mc, "montserrat_black", 0, TWO_TIER, 0.02)
        lay.alpha_composite(spr, (int(cx1 + 26), int(my - spr.height / 2)))
    fr.alpha_composite(lay)
    big = _sprite(f"{v:.0f} {unit}".strip(), int(gh * 0.16), (255, 255, 255), "archivo_black", 2, TWO_TIER, -0.01)
    paste(fr, big, x - gw / 2 + gw * 0.08 + cw / 2 + gw * 0.02, cy0 - gh * 0.06 - big.height * 0.25, al=al)
    return 1


EARTH_KM = 6371.0088
KM_PER_MI = 1.609344
# a length reading, in the units a measure may print (`4,270 km`, `30 mi`)
KM_RE = re.compile(r"(\d[\d,.']*)\s*(km|kilometres?|kilometers?|mi|miles?)\b", re.I)


def _km_between(a, b):
    """Great-circle distance between two lon/lat pairs, in km."""
    lon1, lat1 = math.radians(float(a[0])), math.radians(float(a[1]))
    lon2, lat2 = math.radians(float(b[0])), math.radians(float(b[1]))
    h = (math.sin((lat2 - lat1) / 2.0) ** 2
         + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2.0) ** 2)
    return 2.0 * EARTH_KM * math.asin(min(1.0, math.sqrt(max(0.0, h))))


def measure_km(ov):
    """The span a measure draws, in km: the great circle of every leg."""
    pts = ov.get("pts") or []
    return sum(_km_between(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


def measure_reading(ov):
    """(text, value_km, basis) of the number a measure prints.

    A measure's label has two possible sources and the module used to let them
    sit on the same screen without saying which one it was: the span it draws
    (a straight geodesic on a Mercator plate) and a figure authored for it (the
    official length of a country, which is not a straight line). Chile showed
    both at once — `4,270 km` on the line's own label, 4,070 km of drawn span,
    and a counted plate climbing through 3,881 km beside it.

    The rule is now explicit and lives here, in one place:

      * an authored `text` *is* the reading; `basis` records where it comes from
        (`official`, `survey`, ...), and QC reports the gap to the drawn span;
      * with no `text` the label is the span itself, computed here, so a line
        and its number can never disagree.
    """
    span = measure_km(ov)
    txt = str(ov.get("text") or "").strip()
    if txt:
        m = KM_RE.search(txt)
        if m:
            v = float(m.group(1).replace(",", "").replace("'", ""))
            if m.group(2).lower().startswith("mi"):
                v *= KM_PER_MI
            return txt, v, str(ov.get("basis") or "authored")
        return txt, span, str(ov.get("basis") or "authored")
    unit = str(ov.get("unit") or "km")
    return f"{span:,.0f} {unit}", span, "measured"


# ------------------------------------------------------------- measure stroke
# One span, one stroke (2026-11-19, user: "선도 통일하던지 색상만 다르게").
# A measure is read at a glance or it is not read: a bright core wide enough to
# see across a satellite plate, and a dark keyline either side of it that holds
# the core off pale land, a white coast outline and the sea at once. No blurred
# halo — the glow is what made `730 km` bloom and `623 km` vanish. A story may
# change the core colour and nothing else; the width, the keyline and the head
# are the module's.
MEASURE_CORE = 7.0           # bright core, px at 1080 wide
MEASURE_CORE_COL = (231, 189, 120)   # the measure's own ink (a warm gold)
MEASURE_EDGE = 2.6           # dark keyline each side → 12.2 px total
MEASURE_EDGE_COL = (12, 10, 9)
MEASURE_EDGE_ALPHA = 224
MEASURE_HEAD = 3.0           # arrowhead length, in core widths
MEASURE_HEAD_W = 0.85        # arrowhead half-width, in core widths


def _measure_label(ov, pts, al=1.0, screen=None, label_at=None):
    """The rotated length label of a measure: (sprite, centre x, centre y).

    Shared by the painter and by `painted_bounds`, so the box the SAFE_MARGIN
    gate measures is the glyph that is actually drawn. A span whose ends are
    both off frame (chile's 4,270 km at 1.2x zoom-out) used to put the reading
    at a midpoint far outside the frame — the number was painted where nobody
    could see it. The centre is now clamped inside the frame (above the caption
    band) before it is pasted.
    """
    p0, p1 = pts[0], pts[-1]
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    spr = _sprite(measure_reading(ov)[0], int(float(ov.get("fs", 54))),
                  _hex(ov.get("col", CREAM)), "playfair_bold", 0, TWO_TIER, 0.02)
    rot = spr.rotate(-math.degrees(ang), expand=True, resample=Image.BICUBIC)
    if label_at:
        cx, cy = label_at
    else:
        cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        off = spr.height * 0.86
        cx += -math.sin(ang) * off
        cy += math.cos(ang) * off
        nx, ny = -math.sin(ang), math.cos(ang)
        cx, cy = linework_place(cx, cy, nx, ny, rot.width, rot.height)
    cx = min(max(cx, rot.width / 2 + 8), W - rot.width / 2 - 8)
    cy = min(max(cy, rot.height / 2 + 8), gv2.CAPTION_Y - 0.055 * H - rot.height / 2)
    return rot, cx, cy


def draw_measure(fr, ov, cam, t, a, b, al, screen=None, label_at=None, lock=None):
    """Two-point span: double-headed arrow with its length set along it.

    `screen` is a rerouted polyline in pixels (the occlusion solver bends it
    around text). `label_at` is where that label was cleared to.

    2026-11-19 (user, 18:40 and 19:05): one stroke for every measured span. The
    old painter took its width from the story (`w: 0.0035` → 3.8 px), laid a
    *blurred* black line under it and let the glow decide how the line read: the
    `623 km` Pyrenees line disappeared into the coast keyline while `730 km`
    bloomed a white halo over the Guiana shield. Every measure is now the same
    shape — a 7 px bright core with a 2.6 px dark keyline on each side, no blur —
    and the only thing a story may still choose is the core colour (`col`), which
    is how `427 km` (the river) and `303 km` (the watershed) stay apart on one
    plate without either one looking weaker than the other.
    """
    if screen and len(screen) >= 2:
        pts = [tuple(p) for p in screen]
    else:
        pts = [cam(float(x), float(y)) for x, y in ov["pts"][:2]]
    p0, p1 = pts[0], pts[-1]
    ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
    core = MEASURE_CORE
    # The core is the module's gold unless the story names a colour: a white
    # span on a white coast outline is two white lines with a shadow between
    # them, which is what read as a railway at 32.4 s.
    col = _hex(ov.get("col", list(MEASURE_CORE_COL)))
    grow = min(1.0, max(0.0, (t - a) / 0.30))
    grow = 1.0 - (1.0 - grow) ** 3
    import border as _border_m
    shown = _border_m.partial(pts, grow) if len(pts) > 2 else [
        p0, (p0[0] + (p1[0] - p0[0]) * grow, p0[1] + (p1[1] - p0[1]) * grow)]
    if len(shown) < 2:
        shown = [p0, p0]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    # edge pass: the whole span (line and heads) in one dark keyline colour
    d.line(shown, fill=MEASURE_EDGE_COL + (int(MEASURE_EDGE_ALPHA * al),),
           width=int(round(core + 2 * MEASURE_EDGE)), joint="curve")
    fr.alpha_composite(lay)
    d2 = ImageDraw.Draw(fr)
    d2.line(shown, fill=col + (int(255 * al),), width=int(round(core)), joint="curve")
    head = max(12.0, core * MEASURE_HEAD)
    for (ax, ay), sgn, tip in ((p0, +1, shown[0]), (p1, -1, shown[-1])):
        if ov.get("caliper"):
            pass
        elif sgn > 0 and grow < 0.98:
            continue
        else:
            # the head is the same two-pass shape as the line: a keyline
            # triangle grown by the edge, then the core triangle inside it
            def _tri(scale):
                bx, by = tip[0] + sgn * math.cos(ang) * head * scale, \
                    tip[1] + sgn * math.sin(ang) * head * scale
                nx, ny = -math.sin(ang) * head * MEASURE_HEAD_W * scale, \
                    math.cos(ang) * head * MEASURE_HEAD_W * scale
                return [(tip[0], tip[1]), (bx + nx, by + ny), (bx - nx, by - ny)]
            edge = (head + 2 * MEASURE_EDGE) / head
            d2.polygon(_tri(edge), fill=MEASURE_EDGE_COL + (int(MEASURE_EDGE_ALPHA * al),))
            d2.polygon(_tri(1.0), fill=col + (int(255 * al),))
        if ov.get("caliper"):
            # a channel bracket: the tick stands off the span, not a tiny cross
            nx_, ny_ = -math.sin(ang), math.cos(ang)
            tick = max(28.0, core * 7.0)
            d2.line([(tip[0] - nx_ * tick, tip[1] - ny_ * tick),
                     (tip[0] + nx_ * tick, tip[1] + ny_ * tick)],
                    fill=col + (int(255 * al),), width=int(round(core * 1.4)))
    txt = measure_reading(ov)[0]
    if ov.get("caliper") and txt and grow > 0.55:
        # miles over kilometres, stacked above the bracket, not rotated into it
        fs = int(float(ov.get("fs", 48)))
        spr1 = _sprite(str(txt), fs, _hex(ov.get("col", (255, 214, 40))), "montserrat_black", 0, TWO_TIER, 0.01)
        sub = str(ov.get("sub") or "")
        spr2 = _sprite(sub, int(fs * 0.82), (255, 255, 255), "montserrat_bold", 0, TWO_TIER, 0.01) if sub else None
        cx, cy = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        lift = (spr1.height + (spr2.height if spr2 else 0)) * 0.7 + 18
        paste(fr, spr1, cx, cy - lift, al=min(1.0, (grow - 0.55) / 0.45))
        if spr2 is not None:
            paste(fr, spr2, cx, cy - lift + spr1.height * 0.85, al=min(1.0, (grow - 0.55) / 0.45))
    elif txt and grow > 0.55 and lock:
        rot, cx, cy = _lock_center(ov, cam, lock, _measure_rot(ov, float(lock.get("ang") or 0.0)))
        paste(fr, rot, cx, cy, al=min(1.0, (grow - 0.55) / 0.45))
    elif txt and grow > 0.55:
        rot, cx, cy = _measure_label(ov, pts, al, screen=screen, label_at=label_at)
        paste(fr, rot, cx, cy, al=min(1.0, (grow - 0.55) / 0.45))
    return 2


_WATER_MASK = {}


def _water_mask(cam, ov):
    """Frame land mask, cached for this camera. None when the prop is not maritime."""
    if not ov.get("water"):
        return None
    key = (round(float(cam.lon), 3), round(float(cam.lat), 3), round(float(cam.hd), 4))
    hit = _WATER_MASK.get(key)
    if hit is None:
        _WATER_MASK.clear()
        hit = plate_mod.land(cam)
        _WATER_MASK[key] = hit
    return hit


def linework_place(x, y, nx, ny, tw, th):
    import linework
    return linework.place_off_line(x, y, nx, ny, tw, th, AVOID_BOXES)


# The map is the hero. Side panels stay under a fifth of the frame and the
# ink stays translucent, so a territory under the chrome still reads.
GAME_UI_SIDE = 0.145
GAME_UI_ALPHA = 118
Z_ORDER = {"danger": 0, "route": 1, "pipeline": 1, "border": 2, "split": 2, "measure": 3,
           "pulse": 4, "eyes": 5, "crowd": 5, "rider": 6, "prop": 6, "beacon": 6,
           "thumb": 6, "emblem": 6, "blast": 7, "card": 7, "gauge": 8, "magnifier": 8,
           "inset": 9, "archive": 9, "flag_card": 9, "hex_badge": 9,
           "pin": 9, "timer": 9, "ban": 9, "ring": 9, "flag_ring": 9, "ballot": 9, "elev": 10,
           "pathtext": 10, "capital": 10, "label": 10,
           "number": 11, "display": 11, "chip": 12, "quote": 12, "wordmark": 12,
           "loupe": 13, "world_card": 14, "game_ui": 18, "zoomblur": 19, "flash": 20}


def _count_text(ov, t, a):
    """`count_from`: the figure counts from the previous value (21.6 -> 5.1)
    instead of swapping on one frame."""
    import re as _re
    txt = str(ov.get("text", ""))
    m = _re.search(r"\d+(?:[.,]\d+)?", txt)
    if m is None:
        return txt
    if ov.get("count_from") is None and not ov.get("count"):
        return txt
    dur = float(ov.get("count_dur", 0.8))
    u = min(1.0, max(0.0, (t - a - 0.05) / dur))
    u = u * u * (3 - 2 * u)
    v1 = float(m.group(0).replace(",", ""))
    v0 = float(ov["count_from"]) if ov.get("count_from") is not None else 0.0
    dec = len(m.group(0).split(".")[1]) if "." in m.group(0) else 0
    v = v0 + (v1 - v0) * u
    return txt[:m.start()] + (f"{v:.{dec}f}") + txt[m.end():]


def _ui_fit(text, fs, max_w, col, font="montserrat_bold", tracking=0.01):
    """Shrink a panel line until it fits the narrow edge column."""
    spr = _sprite(str(text), fs, col, font, 0, None, tracking)
    while spr.width > max_w and fs > 13:
        fs -= 1
        spr = _sprite(str(text), fs, col, font, 0, None, tracking)
    return spr


def _ui_icon(kind, s):
    """A small resource or tab glyph. Original shapes, not a copied UI kit."""
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    k = str(kind).lower()
    if k in ("gold", "coin"):
        d.ellipse([1, 1, s - 2, s - 2], fill=(230, 186, 60, 255))
        d.ellipse([s // 3, s // 3, 2 * s // 3, 2 * s // 3], outline=(120, 80, 20, 255))
    elif k in ("grain",):
        d.polygon([(s // 2, 2), (s - 3, s - 2), (3, s - 2)], fill=(214, 176, 64, 255))
    elif k in ("wood",):
        d.rounded_rectangle([2, s // 3, s - 2, 2 * s // 3], radius=3, fill=(140, 86, 42, 255))
    elif k in ("stone",):
        d.polygon([(s // 2, 2), (s - 2, s // 2), (s // 2, s - 2), (2, s // 2)], fill=(170, 170, 176, 255))
    elif k in ("talk",):
        d.rounded_rectangle([2, 2, s - 2, s - 6], radius=3, fill=(220, 200, 150, 255))
    elif k in ("army",):
        d.line([(s // 2, 2), (s // 2, s - 2)], fill=(200, 200, 210, 255), width=2)
        d.line([(s // 2, 4), (s - 3, s // 3)], fill=(190, 50, 50, 255), width=2)
    elif k in ("faith",):
        d.line([(s // 2, 2), (s // 2, s - 2)], fill=(230, 210, 150, 255), width=2)
        d.line([(4, s // 3), (s - 4, s // 3)], fill=(230, 210, 150, 255), width=2)
    else:  # map
        d.ellipse([2, 2, s - 2, s - 2], outline=(180, 200, 160, 255))
        d.ellipse([s // 3, s // 3, 2 * s // 3, 2 * s // 3], fill=(80, 140, 80, 255))
    return im


def _draw_strategy_frame(fr, ov, al):
    """Slim strategy chrome: a thin resource bar, a green track over the map,
    two small bottom panels, and a thin tab bar. The map stays the middle.
    """
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ink = (22, 16, 12, int(230 * al))
    panel = (18, 14, 12, int(210 * al))
    line = (168, 138, 78, int(220 * al))
    top, bot = int(H * 0.046), int(H * 0.955)
    d.rectangle([0, 0, W, top], fill=ink)
    d.rectangle([0, bot, W, H], fill=ink)
    d.line([(0, top), (W, top)], fill=line, width=3)
    d.line([(0, bot), (W, bot)], fill=line, width=3)
    chips = ov.get("resources") or [["gold", "750"], ["grain", "3181"], ["wood", "751"], ["stone", "282"]]
    gap = W / max(1, len(chips))
    for i, pair in enumerate(chips):
        kind, val = str(pair[0]), str(pair[1])
        cx = int(gap * (i + 0.5))
        ic = _ui_icon(kind, 28)
        spr = _ui_fit(val, 24, int(gap * 0.55), (236, 214, 140), "montserrat_black", 0.02)
        chip_w = ic.width + spr.width + 28
        d.rounded_rectangle([cx - chip_w / 2, 12, cx + chip_w / 2, top - 12], radius=8,
                            fill=(54, 40, 22, int(230 * al)), outline=line, width=2)
        lay.alpha_composite(ic, (int(cx - chip_w / 2 + 8), (top - ic.height) // 2))
        lay.alpha_composite(spr, (int(cx - chip_w / 2 + 8 + ic.width + 6), (top - spr.height) // 2))
    # green progress track above England
    gx0, gy0 = int(W * 0.30), int(H * 0.24)
    gx1, gy1 = int(W * 0.62), gy0 + 16
    d.rounded_rectangle([gx0, gy0, gx1, gy1], radius=8, fill=(30, 28, 24, 220), outline=(90, 80, 50, 200))
    d.rounded_rectangle([gx0 + 2, gy0 + 2, gx0 + int((gx1 - gx0) * 0.72), gy1 - 2], radius=6,
                        fill=(70, 190, 70, 230))
    # two small panels, each about 30% of the width, sitting on the bottom
    x0, y0, x1, y1 = int(W * 0.02), int(H * 0.64), int(W * 0.32), bot - 8
    d.rounded_rectangle([x0, y0, x1, y1], radius=12, fill=panel, outline=line, width=2)
    spr = _ui_fit(str(ov.get("title") or "DISPATCH"), 22, x1 - x0 - 24, (212, 176, 96), "montserrat_black", 0.04)
    lay.alpha_composite(spr, (x0 + 14, y0 + 10))
    y = y0 + 10 + spr.height + 8
    for row in ov.get("log") or []:
        who, msg = (row[0], row[1]) if isinstance(row, (list, tuple)) else ("", str(row))
        col = (196, 72, 64) if "eng" in str(who).lower() else (90, 150, 220)
        s1 = _ui_fit(f"{who}: {msg}", 18, x1 - x0 - 28, col)
        if y + s1.height > y1 - 8:
            break
        lay.alpha_composite(s1, (x0 + 14, y))
        y += s1.height + 6
    # right notices, a matching 30% panel with the minimap inside it
    rx0, ry0, rx1 = int(W * 0.68), int(H * 0.62), int(W * 0.98)
    note_bot = y1
    d.rounded_rectangle([rx0, ry0, rx1, note_bot], radius=12, fill=panel, outline=line, width=2)
    spr = _ui_fit("NOTICES", 22, rx1 - rx0 - 24, (212, 176, 96), "montserrat_black", 0.04)
    lay.alpha_composite(spr, (rx0 + 14, ry0 + 10))
    y = ry0 + 10 + spr.height + 8
    for note in ov.get("notes") or []:
        s = _ui_fit(str(note), 18, rx1 - rx0 - 28, (230, 224, 210))
        if y + s.height > note_bot - int(H * 0.13):
            break
        lay.alpha_composite(s, (rx0 + 14, y))
        y += s.height + 6
    # minimap inside the bottom of the right panel
    mx0, my1 = rx0 + 12, note_bot - 10
    my0, mx1 = my1 - int(H * 0.11), rx1 - 12
    d.rounded_rectangle([mx0, my0, mx1, my1], radius=8, fill=(36, 52, 36, int(235 * al)), outline=line, width=2)
    d.polygon([(mx0 + 18, my1 - 18), (mx0 + 46, my0 + 16), (mx0 + 64, my1 - 30)], fill=(180, 48, 48, 230))
    d.polygon([(mx0 + 62, my0 + 28), (mx1 - 16, my0 + 18), (mx1 - 14, my1 - 16), (mx0 + 70, my1 - 14)],
              fill=(48, 90, 190, 230))
    d.polygon([(mx1 - 70, my0 + 20), (mx1 - 16, my0 + 36), (mx1 - 22, my1 - 36)], fill=(90, 120, 50, 220))
    tabs = ov.get("tabs") or ["Talk", "Army", "Coin", "Faith", "Map"]
    tw = W / max(1, len(tabs))
    for i, tab in enumerate(tabs):
        ic = _ui_icon(str(tab), 22)
        s = _ui_fit(str(tab), 16, int(tw * 0.9), (236, 220, 180), tracking=0.02)
        block = ic.width + 8 + s.width
        x = int(i * tw + (tw - block) / 2)
        lay.alpha_composite(ic, (x, bot + (H - bot - ic.height) // 2))
        lay.alpha_composite(s, (x + ic.width + 8, bot + (H - bot - s.height) // 2))
    fr.alpha_composite(lay)
    return 1


def draw_game_ui(fr, ov, al):
    """A strategy-game frame.

    `layout: "full"` is the reference arrangement: a resource bar, a chat box,
    notices with a minimap, and bottom tabs, with the coloured map in the
    middle. The default is the narrow edge chrome.
    """
    if ov.get("layout") == "full":
        return _draw_strategy_frame(fr, ov, al)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    ink = (22, 18, 14, int(GAME_UI_ALPHA * al))
    line = (196, 162, 96, int(170 * al))
    top, bot = int(H * 0.048), int(H * 0.955)
    side = int(W * GAME_UI_SIDE)
    d.rectangle([0, 0, W, top], fill=ink)
    d.rectangle([0, bot, W, H], fill=ink)
    d.rectangle([0, top, side, bot], fill=ink)
    d.rectangle([W - side, top, W, bot], fill=ink)
    d.line([(0, top), (W, top)], fill=line, width=2)
    d.line([(0, bot), (W, bot)], fill=line, width=2)
    d.line([(side, top), (side, bot)], fill=line, width=2)
    d.line([(W - side, top), (W - side, bot)], fill=line, width=2)
    chips = ov.get("resources") or [["gold", "750"], ["grain", "3k"], ["wood", "800"], ["stone", "300"]]
    gap = W / (len(chips) + 1)
    inner = max(48, side - 22)
    for i, pair in enumerate(chips):
        label, val = str(pair[0]), str(pair[1])
        cx = int(gap * (i + 1))
        spr = _ui_fit(f"{label}  {val}", 22, int(gap * 0.86), (236, 220, 180), tracking=0.02)
        chip_w = min(int(gap * 0.9), spr.width + 22)
        d.rounded_rectangle([cx - chip_w / 2, 8, cx + chip_w / 2, top - 8], radius=8,
                            fill=(48, 38, 24, int(150 * al)), outline=line, width=1)
        lay.alpha_composite(spr, (cx - spr.width // 2, (top - spr.height) // 2))
    y = top + 14
    spr = _ui_fit(str(ov.get("title") or "DISPATCH"), 22, inner, (196, 162, 96),
                  "montserrat_black", 0.04)
    lay.alpha_composite(spr, (12, y))
    y += spr.height + 10
    for row in ov.get("log") or []:
        who, msg = (row[0], row[1]) if isinstance(row, (list, tuple)) else ("", str(row))
        col = (186, 64, 54) if "eng" in str(who).lower() else (90, 150, 220)
        s1 = _ui_fit(str(who), 18, inner, col)
        s2 = _ui_fit(str(msg), 16, inner, (230, 226, 216))
        if y + s1.height + s2.height > bot - 8:
            break
        lay.alpha_composite(s1, (12, y))
        y += s1.height + 1
        lay.alpha_composite(s2, (12, y))
        y += s2.height + 8
    y = top + 14
    spr = _ui_fit("NOTICES", 22, inner, (196, 162, 96), "montserrat_black", 0.04)
    lay.alpha_composite(spr, (W - side + 10, y))
    y += spr.height + 10
    for note in ov.get("notes") or []:
        s = _ui_fit(str(note), 16, inner, (230, 226, 216))
        if y + s.height > bot - 8:
            break
        lay.alpha_composite(s, (W - side + 10, y))
        y += s.height + 8
    tabs = ov.get("tabs") or ["Talk", "Army", "Coin", "Faith"]
    tw = W / max(1, len(tabs))
    for i, tab in enumerate(tabs):
        s = _ui_fit(str(tab), 20, int(tw * 0.9), (236, 220, 180), tracking=0.03)
        lay.alpha_composite(s, (int(i * tw + (tw - s.width) / 2), bot + (H - bot - s.height) // 2))
    fr.alpha_composite(lay)
    return 1



def _twin_split(ov):
    """Two `split` overlays share a kind name. The dingo-fence twin screen
    carries `seam` / `side` / a second camera `right`; the border split cuts a
    `region` along a `line`."""
    return ov.get("kind") == "split" and (
        "seam" in ov or isinstance(ov.get("right"), dict)) and not ov.get("line")


def draw_overlays(items, fr, cam, t):
    """Draw the laid-out items; returns (n_layers, text boxes)."""
    drawn = 0
    text_boxes = []
    # The Wales/Ireland eyes are a device, but they were painted after the quote
    # (prio 55 against 58) and buried the line `Wait, was that an option?` at
    # 46.5 s. Devices that are not type go down first, so no prop can ever cover
    # a word the viewer is meant to read.
    # crowds go down with them: a prop on the same country (b12 `no_entry`) was
    # painted first and then buried under the figures
    # Line-work under devices, devices under type. game_ui is the window
    # over the map, so it paints last. STAGE_LAYER checks the same order.
    # AVOID_BOXES is the type already placed, so a measure label can step off it.
    global AVOID_BOXES
    AVOID_BOXES = [it["box"] for it in items
                   if it.get("box") and it["box"][0] > -1e5
                   and it["ov"]["kind"] not in ("route", "pipeline", "measure", "flash")]
    items = sorted(items, key=lambda o: Z_ORDER.get(o["ov"]["kind"], 6))
    stage.LAST_BOXES.clear()

    for it in items:
        if "box" not in it:
            continue
        ov, (a, b) = it["ov"], it["win"]
        kind = ov["kind"]
        # one continuous envelope: fade up from the frame it is born on, hold,
        # then ease out over the last 0.18 s instead of vanishing between frames
        # A device that covers a third of the frame (the 7.6 s wordmark, the 9.9 s
        # danger bloom) cannot materialise in 0.15 s: the frame difference jumps
        # from 0.3 to 13 in one frame and the eye reads a flash-cut. Those two
        # carry a longer authored fade.
        # A pid shared with the previous beat keeps the chain's birth, so the
        # fade does not dip and the entrance does not replay at the cut.
        import border as _border
        al, born, _held = _border.stage_alpha(
            t, a, b, it.get("stage"), fade_in=float(ov.get("fade_in", 0.15)))
        if it.get("hold") and not _held:
            # carried across a cut (stagecraft pid chain / enter: hold):
            # already on screen, so no entrance fade
            al = _fade_out(t, b, 0.18) if b is not None else 1.0
            _held = True
        if al <= 0.02:
            continue
        x, y = it["anchor"]
        spr = it.get("spr")
        if kind == "route":
            drawn += draw_route(fr, ov, cam, t, a, b, al) or 0
            if ov.get("flow"):
                run = stage.line_points(ov, cam, t, a)
                if len(run) > 3:
                    drawn += stage.draw_flow(fr, run, t, (255, 255, 255),
                                             max(4.0, route_px(ov)[0] * 0.30), al=al * 0.9,
                                             seed=len(ov["pts"]))
            if isinstance(ov.get("rider"), dict):
                spec = dict(ov["rider"])
                spec.setdefault("pts", ov["pts"])
                spec.setdefault("reveal", ov.get("reveal") or 0)
                spec["_born"] = born
                drawn += _border.draw_rider(fr, spec, cam, t, a, al, _water_mask(cam, spec)) or 0
            continue
        if kind == "pipeline":
            drawn += stage.draw_pipeline(fr, ov, cam, t, a, b, al) or 0
            continue
        if kind == "compare":
            drawn += stagecraft.draw_compare(fr, ov, cam, t, a, al) or 0
            continue
        if kind == "card" and ov.get("face"):
            # stagecraft card (`face` insert|board|title|sold|compass); a card
            # with `look` (plane|cabin) is a marks card, drawn below
            drawn += stagecraft.draw_card(fr, ov, cam, t, a, al) or 0
            continue
        if kind == "border":
            spec = dict(ov)
            if it.get("screen_pts"):
                spec["_screen"] = it["screen_pts"]
            drawn += _border.draw_border(fr, spec, cam, t, a, al) or 0
            continue
        if kind == "split" and _twin_split(ov):
            # twin screen (`seam`, `side`, camera `right`): craft.draw_split
            import craft
            drawn += craft.draw_split(fr, ov, al) or 0
            continue
        if kind == "split":
            # region cut in two along `line` (border.draw_split)
            drawn += _border.draw_split(fr, ov, cam, t, a, al) or 0
            continue
        if kind == "rider":
            spec = dict(ov)
            spec["_born"] = born
            drawn += _border.draw_rider(fr, spec, cam, t, a, al, _water_mask(cam, ov)) or 0
            continue
        if kind == "beacon":
            scb = 1.0 if _held else (0.7 + 0.3 * _settle((t - born) / 0.4, 0.06))
            drawn += _border.draw_beacon(fr, x, y, ov, t, born, al, sc=scb) or 0
            continue
        if kind == "magnifier":
            drawn += _border.draw_magnifier(fr, cam, ov, al, at=it.get("anchor")) or 0
            continue
        if kind == "thumb":
            scb = 1.0 if _held else (0.75 + 0.25 * _settle((t - born) / 0.35, 0.08))
            drawn += _border.draw_thumb(fr, x, y, ov, al, sc=scb) or 0
            continue
        if kind == "emblem":
            drawn += _border.draw_emblem(fr, x, y, ov, al) or 0
            continue
        if kind == "pathtext":
            import craft
            drawn += craft.draw_pathtext(fr, ov, cam, al) or 0
            continue
        if kind == "loupe":
            import craft
            drawn += craft.draw_loupe(fr, ov, al) or 0
            continue
        if kind == "zoomblur":
            import craft
            drawn += craft.draw_zoomblur(fr, ov, al) or 0
            continue
        if kind == "world_card":
            import craft
            drawn += craft.draw_worldcard(fr, ov, al) or 0
            continue
        if kind == "danger":
            drawn += draw_danger(fr, ov, cam, t, a, b, al) or 0
            continue
        if kind == "measure":
            drawn += draw_measure(fr, ov, cam, t, a, b, al,
                                  screen=it.get("screen_pts"), label_at=it.get("label_at"),
                                  lock=it.get("label_lock")) or 0
            continue
        if kind in ("pin", "timer", "ban", "ring", "flag_ring", "ballot", "card", "elev"):
            import marks
            drawn += marks.draw_mark(fr, ov, cam, t, a, b, al) or 0
            continue
        if kind in ("wordmark", "label", "display", "chip", "number", "capital"):
            if kind == "number" and ov.get("count"):
                live = dict(ov)
                live["text"] = count_text(ov, t, a)
                spr = _text_for(live, cam) or spr
            elif kind == "number" and ov.get("count_from") is not None:
                ct_ = _count_text(ov, t, a)
                if ct_ != ov.get("text"):
                    spr = _text_for(dict(ov, text=ct_), cam) or spr
            p = _settle((t - a) / 0.34, 0.10) if not it.get("hold") else 1.0
            if kind == "capital" and it.get("dot"):
                dx_, dy_ = it["dot"]
                d0 = ImageDraw.Draw(fr)
                r0 = 10 * p
                d0.ellipse([dx_ - r0 - 2.5, dy_ - r0 - 2.5, dx_ + r0 + 2.5, dy_ + r0 + 2.5],
                           fill=(0, 0, 0, int(185 * al)))
                d0.ellipse([dx_ - r0, dy_ - r0, dx_ + r0, dy_ + r0],
                           fill=(255, 255, 255, int(250 * al)))
            if kind == "number":
                sc = 0.82 + 0.18 * _settle(min(1.0, (t - born) / 0.42), 0.05)
                if it.get("plate") or ov.get("plate"):
                    # (2026-11-19) no solid plate any more — a wider soft shadow
                    halo = _text_for(dict(ov, _halo=True), cam)
                    if halo is not None:
                        spr = halo
                if ov.get("tally"):
                    shown = _border.tally_text(ov.get("text"), t, born, float(ov["tally"]))
                    spr = _text_for(dict(ov, text=shown), cam) or spr
            else:
                sc = 1.0 if kind in ("wordmark", "capital") else (
                    0.90 + 0.10 * p if kind == "chip" else 0.86 + 0.14 * p)
            if kind == "number" and ov.get("chip"):
                d = ImageDraw.Draw(fr)
                cw, chh = spr.width * 0.92, spr.height * 0.86
                d.rounded_rectangle([x - cw / 2, y - chh / 2, x + cw / 2, y + chh / 2],
                                    radius=int(chh * 0.22), fill=_hex(ov["chip"]) + (236,))
                drawn += 1
            elif kind == "number" and ov.get("sub") and y < 0.34 * H:
                # 2026-11-19: the dark pill is gone. The figure, its hairline
                # rule and the tracked kicker are one sprite (`_with_sub`), so
                # the header sits on the map as type — nothing frames it.
                pass
            if kind == "chip":
                paste(fr, spr, x, y, al=al, sc=sc)
                rw = min(90.0, max(60.0, spr.width * sc * 0.55))
                ry = y + spr.height * sc * 0.5 + 10 * sc
                d_r = ImageDraw.Draw(fr)
                d_r.line([(x - rw / 2, ry + 2), (x + rw / 2, ry + 2)],
                         fill=(0, 0, 0, int(105 * al)), width=1)
                d_r.line([(x - rw / 2, ry), (x + rw / 2, ry)],
                         fill=GOLD + (int(238 * al),), width=1)
                drawn += 1
                continue
            if kind in ("label", "capital") and _ink_free(ov):
                # The name is set in the ink the ground under it needs: cream on
                # the satellite, deep warm grey on a cream country fill. The
                # choice is locked per name (first frame it is drawn), so it
                # cannot flicker as the camera drifts across a fill's edge. A name
                # that sits across an edge (`_seat`) is re-set either way, with
                # the extra seat shadow that keeps one ink readable on both halves.
                ink = _ink_for(it, fr)
                if ink == "dark" or it.get("_seat"):
                    o2 = dict(ov, _ink=ink)
                    o2.pop("col", None)      # the default white gives way to the ink
                    if it.get("_seat"):
                        o2["_seat"] = True
                    if it.get("text2"):
                        o2["text"] = it["text2"]
                    s2 = _text_for(o2, cam, float(it.get("scale") or 1.0),
                                   fit_w=it.get("fit_w"))
                    if s2 is not None:
                        spr = s2
            if kind == "wordmark" and ov.get("glow"):
                glow_paste(fr, spr, x, y, al * float(ov.get("glow_alpha", 1.0)),
                           _hex(ov["glow"]), max(4.0, spr.height * float(ov.get("glow_r", 0.07))),
                           float(ov.get("glow_k", 1.0)), sc)
            paste(fr, spr, x, y, al=al, sc=sc)
            if kind == "number" and ov.get("bracket"):
                dbr = ImageDraw.Draw(fr)
                bw, bh = spr.width * 0.62 * sc, spr.height * 0.62 * sc
                x0, y0, x1, y1 = x - bw, y - bh, x + bw, y + bh
                dbr.line([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)],
                         fill=(255, 255, 255, int(210 * al)), width=2)
            drawn += 1
            if kind in ("label", "capital"):
                text_boxes.append(it["box"])
            target = None
            if it.get("aim"):
                target = cam(float(it["aim"][0]), float(it["aim"][1]))
            elif kind in ("label", "number"):
                if ov.get("region") and ov.get("aim") != "coast":
                    g = labels_v2.main_mass(ov["region"])
                    if g is not None:
                        p0 = g.representative_point()
                        target = cam(p0.x, p0.y)
                elif ov.get("leader"):
                    target = cam(float(ov["leader"][0]), float(ov["leader"][1]))
            # a region name is never pointed at, unless it explicitly aims at
            # its own coast (the Sweden / Finland leaders)
            if ov.get("region") and ov.get("aim") != "coast":
                target = None
            if it.get("leader_xy") and not ov.get("region"):
                target = it["leader_xy"]
            if target is not None and (it.get("need_leader") or ov.get("leader")):
                # a callout that lands on a badge or another label points at the
                # wrong thing; it is dropped rather than drawn into another object
                blocked = any(o is not it and "box" in o
                              and o["box"][0] - 6 <= target[0] <= o["box"][2] + 6
                              and o["box"][1] - 6 <= target[1] <= o["box"][3] + 6
                              for o in items)
                if not blocked and math.hypot(target[0] - x, target[1] - y) > 55 \
                        and 0 <= x <= W and 0 <= y <= H:
                    draw_leader(fr, _edge_point(it["box"], target), target, al=al)
                    drawn += 1
            continue
        if kind == "hex_badge":
            p = _settle((t - a) / 0.44, 0.07)
            spr = _badge(ov["size_w"] * (0.72 + 0.28 * p), _hex(ov["col"]), ov.get("icon"))
            x, y = _clamp_pt(x, y, spr.width, spr.height)
            paste(fr, spr, x, y, al=al)
            drawn += 1
            continue
        if kind == "flag_card":
            spr = _flag(ov["flag"], ov.get("size_w", 0.2), ov.get("crown"))
            p = _settle((t - a) / 0.38, 0.09)
            x, y = _clamp_pt(x, y, spr.width, spr.height, margin=10.0)
            paste(fr, spr, x, y, al=al, sc=0.8 + 0.2 * p)
            drawn += 1
            continue
        if kind in ("inset", "archive"):
            spr = it.get("spr") or _media_sprite(ov)
            if spr is None:
                continue
            if ov.get("frame") == "full":
                # A slow push and a few pixels of drift, the way the reference
                # plates creep instead of sitting as a still card.
                span = max(0.4, float(ov.get("b", a + 1)) - a)
                u = min(1.0, max(0.0, (t - a) / span))
                sc = 1.015 + 0.045 * u
                dy = (u - 0.5) * 22.0
                paste(fr, spr, W / 2, H / 2 + dy, al=al, sc=sc)
                drawn += 1
                continue
            p = _settle((t - a) / 0.44, 0.08)
            sc = 0.88 + 0.12 * p
            x, y = _clamp_pt(x, y, spr.width * sc, spr.height * sc, margin=10.0)
            paste(fr, spr, x, y, al=al, sc=sc)
            drawn += 1
            continue
        if kind == "medallion":
            spr = it.get("spr") or stagecraft.medallion_from(ov)
            if spr is None:
                continue
            p = 1.0 if it.get("hold") else _settle((t - a) / 0.42, 0.08)
            sc = 0.86 + 0.14 * p
            x, y = _clamp_pt(x, y, spr.width * sc, spr.height * sc, margin=8.0)
            paste(fr, spr, x, y, al=al, sc=sc)
            drawn += 1
            continue
        if kind == "prop":
            h_px = ov.get("h", 0.09) * H
            ic = str(ov.get("icon") or "")
            yaw = int(it.get("ride_yaw", ov.get("yaw", 0)) or 0)
            heading = None
            if ov.get("ride") and not ov.get("path"):
                x, y, heading = stagecraft.ride_screen(ov["ride"], cam, t, a)
                yaw = stagecraft.yaw_bin(heading)
                if ov.get("sea"):
                    x, y = stagecraft.berth(x, y, stagecraft.land_mask(cam))
            if ic == "islander":
                import marks
                hd_ = heading if heading is not None else it.get("heading")
                if hd_ is None:
                    hd_ = float(ov.get("rot") or 0)
                spr = marks.islander(int(h_px), hd_)
            elif ic == "swords":
                spr = glyph_swords(int(h_px))
            elif ic == "sail":
                import marks
                spr = marks.sail_bake(int(h_px))
            elif premium_props.illustrated_file(ic):
                spr = premium_props.illustrated_sprite(
                    ic, int(h_px), shadow=not ov.get("no_shadow", False),
                    sticker=bool(ov.get("sticker")))
            elif premium_props.path(ic, yaw):
                # curated PBR bake / Fluent 3D: natural colour, contact shadow
                spr = premium_props.sprite(ic, int(h_px), yaw)
            elif ic.startswith("art:"):
                spr = _prop_art(ic[4:], int(h_px))
            elif ic.startswith(("model:", "extrude:")) or assets_bridge.model_path(ic, yaw):
                # 3D-baked prop keeps its own colour + light (the archive's 92
                # models3d props / 27 extruded icons were unreachable from v2)
                spr = assets_bridge.prop_sprite(ic, int(h_px), None, yaw)
            elif _art_name(ic):
                # a plain sign name (`ban`, `no_entry`, `warning`) has a full-colour
                # glyph in the archive; the flat white mask tinted to `col` lost the
                # slash / bar / `!` and drew a plain disc (Darién 31 s, 48 s)
                spr = _prop_art(_art_name(ic), int(h_px))
            else:
                spr = (prop_white(ic, h_px, tuple(ov.get("col", WHITE)))
                       or assets_bridge.prop_sprite(ic, int(h_px),
                                                    tuple(ov.get("col", WHITE)), yaw))
            if it.get("heading") is not None and premium_props.path(ic) \
                    and ov.get("yaw_lock") is None:
                # a traveller: baked yaw nearest its screen heading + residual tilt
                spr = stage.heading_sprite(ic, int(h_px), it["heading"],
                                           stage.course(ov, cam, it["win"][0], it["win"][1])) or spr
            elif ov.get("yaw_lock") is not None and premium_props.path(ic):
                # `yaw_lock` pins the bake for a traveller whose three-angle set
                # does not contain its course (an airliner on a south-west
                # crossing: the ship-family yaw table reads the mirror backwards
                # and the nose ends up pointing away from the destination)
                spr = premium_props.sprite(ic, int(h_px), int(ov["yaw_lock"])) or spr
            if ov.get("rot") is not None and spr is not None and premium_props.path(ic):
                # a traveller whose course falls between the bakes: turn the
                # sprite to the line (PIL turns counter-clockwise, so a plane
                # drawn nose-east needs -135 for a south-west course)
                spr = spr.rotate(-float(ov["rot"]), expand=True, resample=Image.BICUBIC)
            if spr is None:
                continue
            if ov.get("silhouette"):
                ink = spr.getchannel("A")
                blk = Image.new("RGBA", spr.size, (12, 12, 14, 255))
                blk.putalpha(ink)
                spr = blk
            if ov.get("sticker"):
                pad = 14
                canvas = Image.new("RGBA", (spr.width + 2 * pad, spr.height + 2 * pad), (0, 0, 0, 0))
                canvas.paste(spr, (pad, pad), spr)
                ink = canvas.getchannel("A")
                for _ in range(3):
                    ink = ink.filter(ImageFilter.MaxFilter(5))
                white = Image.new("RGBA", canvas.size, (255, 255, 255, 255))
                white.putalpha(ink)
                white.alpha_composite(canvas)
                spr = white
            # A continued id is already in the shot (stagecraft hold, a border
            # pid chain, or staging `enter: hold`). A `track` rider settles
            # once. A traveller rocks less and leaves by stage.exit_scale.
            # Everyone else pops in, measured from the chain's birth so a
            # continued pid does not bounce.
            mode = ov.get("enter")
            if ov.get("track") and mode not in ("pop", "hold"):
                mode = mode or "ride"
            if it.get("hold") or mode == "hold" or _held:
                sc_, bob = 1.0, 0.0
            elif mode == "ride":
                sc_, bob = staging.entrance_scale(t, born, "ride")
            elif mode == "rise":
                u = stagecraft.smoother((t - born) / 0.36)
                sc_, bob = 1.0, (1.0 - u) * 42.0
            else:
                sc_, bob = premium_props.entrance(t, born, sum(map(ord, ic)) % 7)
            if it.get("heading") is not None:
                bob *= 0.5
            sc_ *= stage.exit_scale(ov, t, b)
            if ov.get("water"):
                x, y, _moved = _border.clear_water(x, y, _water_mask(cam, ov),
                                                   radius=float(ov.get("water_r", 140)))
            # Soft contact shadow under a standing figure. The illustrated
            # plates already carry their own ground; map tokens do not.
            if ov.get("shadow", True) and not ov.get("track") and not ov.get("ride") \
                    and not premium_props.illustrated_file(ic):
                bw = max(8, int(spr.width * sc_ * 0.72))
                bh = max(4, int(spr.height * sc_ * 0.08))
                blob = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
                ImageDraw.Draw(blob).ellipse([0, 0, bw - 1, bh - 1], fill=(0, 0, 0, 110))
                blob = blob.filter(ImageFilter.GaussianBlur(max(2, bh // 3)))
                paste(fr, blob, x, y + bob + spr.height * sc_ * 0.42, al=al * 0.85)
            if ov.get("glow"):
                rad = max(40, int(spr.height * sc_ * 1.15))
                glow = Image.new("RGBA", (rad * 2, rad * 2), (0, 0, 0, 0))
                gd = ImageDraw.Draw(glow)
                for i in range(10, 0, -1):
                    m = int(rad * i / 10)
                    gd.ellipse([rad - m, rad - m, rad + m, rad + m],
                               fill=(255, 246, 220, int(46 * i / 10)))
                glow = glow.filter(ImageFilter.GaussianBlur(max(8, rad // 8)))
                paste(fr, glow, x, y + bob, al=al)
            sw, sh = spr.width * sc_, spr.height * sc_
            if ov.get("track") or ov.get("sea") or ov.get("ride") or it.get("heading") is not None:
                if not (-spr.width <= x <= W + spr.width and -spr.height <= y <= H + spr.height):
                    continue
            elif -spr.width * 0.5 <= x <= W + spr.width * 0.5 \
                    and -spr.height * 0.5 <= y <= H + spr.height * 0.5:
                x, y = _clamp_pt(x, y, spr.width, spr.height)
            else:
                # a geo prop that has left the shot is not pinned to the edge
                continue
            paste(fr, spr, x, y + bob, al=al, sc=sc_)
            if ov.get("arrow"):
                darr = ImageDraw.Draw(fr)
                ax, ay = x - sw * 0.72, y - sh * 0.15
                s = max(16.0, sh * 0.22)
                darr.polygon([(ax, ay + s * 0.15), (ax + s * 0.85, ay - s * 0.35),
                              (ax + s * 0.55, ay - s * 0.15), (ax + s * 0.95, ay + s * 0.05),
                              (ax + s * 0.45, ay + s * 0.22)],
                             fill=(255, 255, 255, int(245 * al)))
            drawn += 1
            continue
        if kind == "quote":
            # REF t=46.00s: the quote is type on the map, not a card. The dark
            # plate the first pass drew was one more black box the reference does
            # not have, so the words sit straight on the plate with the same
            # three-tier shadow the labels use.
            spr1 = _sprite(ov["text"], 52, (255, 255, 255), "playfair_italic_black",
                           0, [{"dx": 0, "dy": 2, "blur": 2, "col": (0, 0, 0), "alpha": 175},
                               {"dx": 1, "dy": 7, "blur": 13, "col": (0, 0, 0), "alpha": 130}], -0.01)
            spr2 = _sprite(ov.get("sub", ""), 34, (255, 210, 120), "cormorant_semibold",
                           0, [{"dx": 0, "dy": 2, "blur": 2, "col": (0, 0, 0), "alpha": 165},
                               {"dx": 1, "dy": 6, "blur": 11, "col": (0, 0, 0), "alpha": 120}], 0.03)
            gap = 18
            tot = spr1.height + (gap + spr2.height if spr2.width else 0)
            y0 = y - tot / 2
            if spr1.width:
                paste(fr, spr1, x, y0 + spr1.height / 2, al=al)
            if spr2.width:
                paste(fr, spr2, x, y0 + spr1.height + gap + spr2.height / 2, al=al)
            drawn += 1
            continue
        if kind == "blast":
            p = _pop(t, a, 0.5)
            # the whole Kenney sequence is addressable now, not just frame 03
            im = assets_bridge.blast_sprite(str(ov.get("look") or "explosion"), p)
            s = int(ov.get("size", 0.16) * H * (0.6 + 0.6 * p))
            im = im.resize((max(1, s), max(1, int(s * im.height / im.width))), Image.LANCZOS)
            x, y = _clamp_pt(x, y, im.width, im.height, margin=8.0)
            paste(fr, im, x, y, al=al * 0.95)
            drawn += 1
            continue
        if kind == "eyes":
            r = ov.get("size", 0.05) * H
            d = ImageDraw.Draw(fr)
            for sx in (-1, 1):
                cx = x + sx * r * 1.15
                d.ellipse([cx - r, y - r, cx + r, y + r], fill=(255, 255, 255, 250),
                          outline=(20, 20, 20, 255), width=3)
                d.ellipse([cx - r * 0.42, y - r * 0.42, cx + r * 0.42, y + r * 0.42], fill=(15, 15, 15, 255))
                d.line([(cx - r * 0.92, y - r * 1.18), (cx + r * 0.92, y - r * 0.98)],
                       fill=(20, 20, 20, 255), width=max(3, int(r * 0.12)))
            drawn += 1
            continue
        if kind == "crowd":
            ic0 = crowd_icon(ov, float(ov.get("fig_h", CROWD_H)) * H)
            for fi_, (fx, fy, fh, tint, _box) in enumerate(crowd_figures(ov, x, y)):
                if ic0 is not None:
                    sc_ = fh / max(1.0, float(ov.get("fig_h", CROWD_H)) * H)
                    paste(fr, ic0, fx, fy, al=al, sc=sc_)
                else:
                    pp_ = premium_props.person(int(fh * _FIG_H), fi_, tint == CROWD_RED)
                    if pp_ is not None:
                        paste(fr, pp_, fx, fy, al=al)
                    else:
                        paste(fr, _figure(int(fh), tint), fx, fy, al=al)
                drawn += 1
            continue
        if kind == "pulse":
            drawn += draw_pulse(fr, ov, x, y, t, a, al)
            continue
        if kind == "gauge":
            drawn += draw_gauge(fr, ov, x, y, t, a, al)
            continue
        if kind == "game_ui":
            drawn += draw_game_ui(fr, ov, al)
            continue
        if kind == "flash":
            peak = float(ov.get("peak", 0.9))
            u = (t - a) / max(1e-6, (b - a))
            env = math.sin(math.pi * min(1.0, max(0.0, u))) ** 0.6
            lay = Image.new("RGBA", (W, H), (255, 255, 255, int(255 * peak * env)))
            fr.alpha_composite(lay)
            drawn += 1
    return drawn, text_boxes


_BADGE_CACHE = OrderedDict()
_FLAG_CACHE = OrderedDict()


_ART_CACHE = OrderedDict()


ART_ALIAS = {"ban": "prohibited", "stop": "no_entry", "danger_sign": "warning",
             "clock": "alarm_clock", "hourglass": "hourglass_not_done",
             "helmet": "military_helmet", "wave": "water_wave", "tide": "water_wave"}


def _art_name(ic):
    """Full-colour archive glyph for a plain icon name, if there is one."""
    if not ic or ":" in ic:
        return None
    name = ART_ALIAS.get(ic, ic)
    p = assets_bridge.ASSETS / "icons" / "fluent_color" / f"{name}.png"
    return name if p.is_file() else None


def _prop_art(name, h_px):
    """A real building/object from the archive's 3D icon set (keeps its shading).

    `prop_white` flattens an opaque icon into a single white alpha mask, which is
    how the Custom House and the Palace of Westminster ended up as white blobs.
    These carry their own light and shadow, so they are used as drawn, on top of
    a soft contact shadow so they sit on the plate instead of floating.
    """
    key = (name, int(h_px))
    hit = _ART_CACHE.get(key)
    if hit is not None:
        _ART_CACHE.move_to_end(key)
        return hit
    p = assets_bridge.icon_path(name) or (assets_bridge.ASSETS / "icons" / "fluent_color" / f"{name}.png")
    if not p.is_file():
        return None
    im = Image.open(p).convert("RGBA")
    hh = max(8, int(h_px))
    im = im.resize((max(1, int(im.width * hh / im.height)), hh), Image.LANCZOS)
    pad = max(6, int(hh * 0.10))
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    a = im.getchannel("A").point(lambda v: int(v * 0.62))
    sh.paste(Image.new("RGBA", im.size, (0, 0, 0, 255)), (pad + 2, pad + 6), a)
    out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(3, hh * 0.05))))
    out.alpha_composite(im, (pad, pad))
    _ART_CACHE[key] = out
    while len(_ART_CACHE) > 20:
        _ART_CACHE.popitem(last=False)
    return out


_FIG_CACHE = OrderedDict()


# A crowd is people, not a white mass. The first pass stacked n figures 0.52 of
# a figure apart (each figure is ~0.6 of its height wide), so 22-26 of them on
# Darién merged into one white blob. Now: at most CROWD_MAX figures, placed by
# rejection sampling with a minimum centre distance so no two overlap by more
# than a sliver, a warm off-white tint (the `red` share in red), and each
# figure keeps its own ground shadow. QC SPRITE_OVERLAP replays this layout.
CROWD_MAX = 12
CROWD_H = 0.044              # drawn person height, share of H (84 px at 1920): reads in a wide shot
CROWD_TINT = (236, 226, 204)
CROWD_RED = (236, 92, 78)
CROWD_OVERLAP_MAX = 0.12     # inter / smaller box, any two figures
_FIG_W, _FIG_H = 0.50, 0.82  # person ink inside a `_figure(h)` canvas, x h


def _box_overlap(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    if ix <= 0 or iy <= 0:
        return 0.0
    return ix * iy / max(1.0, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))


def crowd_figures(ov, x, y):
    """[(cx, cy, canvas_px, tint, person_box)] — the figures a crowd draws."""
    n_auth = int(ov.get("n", 9))
    n = max(1, min(CROWD_MAX, n_auth))
    n_red = min(n, int(round(int(ov.get("red", 0) or 0) * n / max(1, n_auth))))
    ph = float(ov.get("fig_h", CROWD_H)) * H
    rng = random.Random(f"{ov.get('region') or ov.get('geo')}-{n_auth}")
    rows = int(ov.get("rows") or (1 if n <= 4 else (2 if n <= 8 else 3)))
    per_row = math.ceil(n / rows)
    ic = crowd_icon(ov, ph)
    pw = (ic.width / max(1, ic.height)) * ph if ic is not None else ph * _FIG_W / _FIG_H
    out = []
    for r in range(rows):
        depth = rows - 1 - r
        sc = 1.0 - 0.10 * depth
        k = min(per_row, n - len(out))
        if k <= 0:
            break
        spread = float(ov.get("spread") or 1.0)
        vary = float(ov.get("vary") or 0.0)
        step = pw * sc * 1.18 * spread
        for i in range(k):
            jig = 1.0 + vary * rng.uniform(-1.0, 1.0)
            fx = x + (i - (k - 1) / 2) * step + (step * 0.5 if depth % 2 else 0.0) \
                + rng.uniform(-pw * 0.08, pw * 0.08)
            fy = y - depth * ph * 0.88 * spread + rng.uniform(-ph * 0.03, ph * 0.03)
            h_c = (ph * sc if ic is not None else ph * sc / _FIG_H) * jig
            bw, bh = pw * sc, ph * sc
            box = (fx - bw / 2, fy - bh / 2, fx + bw / 2, fy + bh / 2)
            out.append((fx, fy, h_c, depth, box))
    out.sort(key=lambda f: -f[3])           # back rows first
    reds = set(range(len(out) - n_red, len(out)))
    col = tuple(ov["col"]) if ov.get("col") else CROWD_TINT
    return [(f[0], f[1], f[2], CROWD_RED if i in reds else col, f[4])
            for i, f in enumerate(out)]


_CROWD_ICON = OrderedDict()


def crowd_icon(ov, ph):
    """Optional sprite a crowd repeats instead of the drawn figure: a fleet
    (`icon: "model:pp_warship"`, `yaw`) or troops (`icon: "art:soldier_rifle_oc"`)."""
    ic = ov.get("icon")
    if not ic:
        return None
    key = (ic, int(ov.get("yaw", 0) or 0), int(ph), tuple(ov.get("col") or ()))
    hit = _CROWD_ICON.get(key)
    if hit is not None:
        return hit
    if premium_props.illustrated_file(ic):
        im = premium_props.illustrated_sprite(ic, int(ph), shadow=True, sticker=False)
    elif premium_props.path(ic, int(ov.get("yaw", 0) or 0)):
        # curated bake (people / fleet / tanks) at the crowd's figure height
        im = premium_props.sprite(ic, int(ph), int(ov.get("yaw", 0) or 0))
    elif ic.startswith("art:"):
        p = assets_bridge.icon_path(ic[4:]) or (assets_bridge.ASSETS / "icons" / "props" / f"{ic[4:]}.png")
        im = Image.open(p).convert("RGBA") if p and Path(p).is_file() else None
        if im is not None:
            im = im.crop(im.getbbox())
            im = im.resize((max(1, int(im.width * ph / im.height)), int(ph)), Image.LANCZOS)
    else:
        name = ic.split(":", 1)[1] if ":" in ic else ic
        im = assets_bridge.prop_sprite(name, int(ph), tuple(ov["col"]) if ov.get("col") else None,
                                       int(ov.get("yaw", 0) or 0))
        if im is not None and im.getbbox():
            im = im.crop(im.getbbox())
            # the bridge fits the model inside an h_px canvas; a fleet needs the
            # hull itself at the crowd's figure height
            k = ph / max(1, im.height)
            if ic.startswith("model:") and int(ov.get("yaw", 0) or 0) in (45, 90):
                k *= 0.62                      # long hulls: height ~ 0.62 of a person slot
            im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    if im is not None and not premium_props.illustrated_file(ic):
        # dark contact rim so repeated sprites stay separate on any plate
        rim_a = im.getchannel("A").filter(ImageFilter.MaxFilter(5)).point(lambda v: int(v * 0.55))
        out = Image.new("RGBA", (im.width + 8, im.height + 8), (10, 10, 12, 0))
        r2 = Image.new("RGBA", im.size, (10, 10, 12, 255))
        r2.putalpha(rim_a)
        out.alpha_composite(r2, (4, 6))
        out.alpha_composite(im, (4, 4))
        im = out
    _CROWD_ICON[key] = im
    while len(_CROWD_ICON) > 16:
        _CROWD_ICON.popitem(last=False)
    return im


def crowd_box(ov, x, y):
    figs = crowd_figures(ov, x, y)
    if not figs:
        return (x - 10, y - 10, x + 10, y + 10)
    return (min(f[4][0] for f in figs), min(f[4][1] for f in figs),
            max(f[4][2] for f in figs), max(f[4][3] for f in figs))


def _figure(h_px, tint=None):
    """One small white figure with its own shading, so a crowd reads as people."""
    key = (int(h_px // 4 * 4), tuple(tint) if tint else None)
    hit = _FIG_CACHE.get(key)
    if hit is not None:
        _FIG_CACHE.move_to_end(key)
        return hit
    S = key[0] * 2
    im = Image.new("RGBA", (S, int(S * 0.86)), (0, 0, 0, 0))
    w, h = im.size
    d = ImageDraw.Draw(im)
    # drop shadow on the ground
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([w * 0.16, h * 0.86, w * 0.84, h * 0.99], fill=(0, 0, 0, 105))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(S * 0.012)))
    # torso: shoulders wider than the waist, then two legs with a gap
    body = [(w * 0.30, h * 0.72), (w * 0.27, h * 0.44), (w * 0.33, h * 0.33),
            (w * 0.67, h * 0.33), (w * 0.73, h * 0.44), (w * 0.70, h * 0.72)]
    d.polygon(body, fill=(246, 244, 240, 255), outline=(120, 120, 118, 60))
    d.rounded_rectangle([w * 0.34, h * 0.35, w * 0.66, h * 0.58], radius=int(w * 0.15),
                        fill=(252, 251, 248, 255))
    for lx in (0.355, 0.645):
        d.rounded_rectangle([w * lx - w * 0.085, h * 0.66, w * lx + w * 0.085, h * 0.95],
                            radius=int(w * 0.06), fill=(243, 241, 236, 255),
                            outline=(120, 120, 118, 55))
    # head with a soft side shadow
    hr = w * 0.175
    hx, hy = w * 0.5, h * 0.20
    d.ellipse([hx - hr * 1.08, hy - hr * 1.02, hx + hr * 1.08, hy + hr * 1.10],
              fill=(120, 118, 114, 70))
    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(250, 249, 246, 255))
    d.ellipse([hx - hr * 0.62, hy - hr * 0.72, hx + hr * 0.30, hy + hr * 0.10],
              fill=(255, 255, 252, 160))
    # arm sliver so two figures standing side by side do not merge into one mass
    d.line([(w * 0.275, h * 0.46), (w * 0.245, h * 0.72)], fill=(230, 228, 222, 230), width=max(2, int(S * 0.024)))
    d.line([(w * 0.725, h * 0.46), (w * 0.755, h * 0.72)], fill=(230, 228, 222, 230), width=max(2, int(S * 0.024)))
    # dark rim, so two figures side by side read as two people
    from PIL import ImageFilter as _IF
    rim_a = im.getchannel("A").filter(_IF.MaxFilter(7)).point(lambda v: int(v * 0.62))
    rim = Image.new("RGBA", im.size, (18, 16, 14, 0))
    rim.putalpha(rim_a)
    rim.alpha_composite(im)
    im = rim
    im = im.resize((key[0], int(im.height / 2)), Image.LANCZOS)
    if key[1]:
        from PIL import ImageChops
        r, g, b, a = im.split()
        r = ImageChops.multiply(r, Image.new("L", im.size, key[1][0]))
        g = ImageChops.multiply(g, Image.new("L", im.size, key[1][1]))
        b = ImageChops.multiply(b, Image.new("L", im.size, key[1][2]))
        im = Image.merge("RGBA", (r, g, b, a))
        if key[1][0] > 180 and key[1][1] < 140:
            # a red figure on a red (danger) fill drowned in it (Darién): red
            # figures get a light outer rim so they cut out of any red ground
            lr_a = a.filter(ImageFilter.MaxFilter(5)).point(lambda v: min(255, int(v * 1.2)))
            lr = Image.new("RGBA", im.size, (250, 246, 238, 0))
            lr.putalpha(lr_a)
            lr.alpha_composite(im)
            im = lr
    _FIG_CACHE[key] = im
    while len(_FIG_CACHE) > 24:
        _FIG_CACHE.popitem(last=False)
    return im


def _badge(size_w, col, icon):
    """Badges are drawn per frame; the 3x supersample has to be cached or it costs
    a third of a second on every frame the hex is up."""
    key = (round(float(size_w), 4), tuple(col), icon)
    hit = _BADGE_CACHE.get(key)
    if hit is not None:
        _BADGE_CACHE.move_to_end(key)
        return hit
    spr = badge_sprite(size_w, col, _glyph(icon))
    _BADGE_CACHE[key] = spr
    while len(_BADGE_CACHE) > 40:
        _BADGE_CACHE.popitem(last=False)
    return spr


def _flag(flag, size_w, crown):
    key = (flag, round(float(size_w), 4), bool(crown))
    hit = _FLAG_CACHE.get(key)
    if hit is not None:
        _FLAG_CACHE.move_to_end(key)
        return hit
    spr = flag_card(flag, size_w, crown)
    _FLAG_CACHE[key] = spr
    while len(_FLAG_CACHE) > 40:
        _FLAG_CACHE.popitem(last=False)
    return spr


def _glyph(name):
    return {"crown": glyph_crown, "passport": glyph_passport, "guard": glyph_guard}.get(name)


# ------------------------------------------------------------------ typo
def active_caption(tl, t):
    """The cue on screen at t (caption_cues: clause order alone lost short ones)."""
    return active_cue(tl, t)


CAP_SHADOW = [{"dx": 0, "dy": 1, "blur": 1.8, "col": (0, 0, 0), "alpha": 190},
              {"dx": 0, "dy": 6, "blur": 13, "col": (0, 0, 0), "alpha": 118}]


def count_text(ov, t, a):
    """Text of a counting number at t.

    Three authoring forms: `count: true` (climb to the figure in `text`),
    stagecraft's dict `{from, to, dur, fmt}` and the
    staging compiler's `[from, to]` pair (set by autodirect.pass_stage on a bare
    magnitude). The pair keeps the authored prefix/suffix (`$30`, `116 km`) and
    lands on the authored text on its last frame.
    """
    spec = ov.get("count")
    if isinstance(spec, dict):
        return stagecraft.count_text(ov, t, a)
    if spec is True:
        # `count: true` (flight/gibraltar): the figure in `text` climbs from 0
        # (or `count_from`) over `count_dur`
        return _count_text(ov, t, a)
    if isinstance(spec, (list, tuple)) and (
            ov.get("fmt") or ov.get("unit") or ov.get("count_ease")):
        # linework form: `fmt`, `unit`, `count_ease` (dingo / Chile)
        import linework
        return linework.count_text(ov, t, a)
    txt = str(ov.get("text") or "")
    if txt and t - a >= float(ov.get("dur", 0.8)):
        return txt
    s = staging.count_text(ov, t, a)
    import re as _re
    m = _re.match(r"^([$\u20ac\u00a3]?\s*)[\d,.]+(.*)$", txt.strip())
    return (m.group(1) + s + m.group(2)) if m else s


def caption_spr(cap, fs):
    """Caption sprite, cached by string: gv2.caption_sprite re-set the type each
    frame, which is the single most expensive thing the compositor did."""
    return _sprite(cap, fs, WHITE, "montserrat_bold", 0, CAP_SHADOW, 0.014)


# ------------------------------------------------------------------ caption line
# 2026-11-19 (user): the caption's y moved frame by frame — the occlusion planner
# picked the band with the least overlap inside each cue, and `stage.caption_anchor`
# moved it again to dodge a fill, so the same line of speech read at 07.00 s, at
# 12.60 s and at 32.40 s on three different heights. The band goes up and down
# under the viewer's eye, which is exactly what a line of type must not do.
#
# The caption now has **one line for the whole episode**: `caption_line()`. A
# one-line cue is centred on it; a stacked cue grows *upward* from it, so the
# bottom line — the line the eye lands on — never moves. The occlusion solver
# may still reframe the camera away from the band; it may no longer move the text.
def caption_line(story=None):
    """The one y every caption of this episode is set on."""
    import gv2
    cap = (story or {}).get("caption") or {}
    if cap.get("y"):
        return float(cap["y"]) * gv2.H
    return float(gv2.CAPTION_Y)


CAP_PITCH = 1.22             # line pitch of a stacked caption, in ink heights


def _caption_block(cap, fs):
    """(sprite, last_line_centre_from_top, line_height) for a caption string.

    One line is the ordinary case and costs one sprite. A cue with a break is
    stacked as its own lines rather than one sprite, so the block can hang from
    the fixed line instead of being centred on it.
    """
    lines = [ln for ln in str(cap).split("\n")]
    if len(lines) <= 1:
        spr = caption_spr(str(cap), fs)
        return spr, spr.height / 2.0, spr.height, 1
    sprs = [caption_spr(ln, fs) for ln in lines]
    lh = max(s.height for s in sprs)
    pitch = lh * CAP_PITCH
    w = max(s.width for s in sprs)
    h = int(round(pitch * (len(sprs) - 1) + lh))
    im = Image.new("RGBA", (max(1, w), max(1, h)), (0, 0, 0, 0))
    im._pad = max(_ink_pad(s) for s in sprs)
    for i, s in enumerate(sprs):
        im.alpha_composite(s, (int((w - s.width) / 2), int(round(i * pitch))))
    # centre of the *last* line, which is the one that sits on the fixed line
    return im, (len(sprs) - 1) * pitch + lh / 2.0, lh, len(sprs)


def draw_caption(fr, tl, t, avoid=(), y=None, story=None, cam_obj=None):
    """One caption line, entering in 0.20 s and leaving only when the speech does.

    The v2 caption popped in at 94 % and grew on a linear ramp — a scale-in with
    no easing reads as a flicker on a 6-word line. It now enters on the same 1 %
    overshoot settle the overlays use, at full opacity for its whole window
    (`caption_alpha`; no fade frames), with a scrim on a bright plate.
    Returns (n_drawn, box).

    2026-11-19: the band is fixed for the episode (`caption_line`) — the per-frame
    `y` an occlusion plan passes is ignored on purpose, and a stacked cue hangs
    upward from the same line. One y, every frame, zero jump.
    """
    c = active_caption(tl, t)
    if not c:
        return 0, None
    cap = (c.get("cap") or "").strip()
    if not cap:
        return 0, None
    plain = bool((story or {}).get("caption_fixed"))
    fs = int((story or {}).get("caption_fs") or (42 if plain else gv2.CAPTION_FS))
    spr, last_centre, _lh, _n = _caption_block(cap, fs)
    while spr.width > W * 0.90 and fs > 30:
        fs -= 3
        spr, last_centre, _lh, _n = _caption_block(cap, fs)
    u = (t - c["t0"]) / 0.20
    sc = 0.94 + 0.06 * _settle(u, 0.06)
    al = caption_alpha(tl, t)
    if al <= 0.02:
        return 0, None
    hw, hh = spr.width * sc / 2, spr.height * sc / 2
    # The fixed line. `y` (a per-frame occlusion choice) is deliberately not
    # used: the caption is the one element of the frame the viewer's eye tracks
    # across cues, and it holds one height from the hook to the last frame.
    line = caption_line(story)
    x = W / 2.0
    top = line - last_centre * sc          # block grows upward from the line
    y = top + hh
    box = (x - hw, top, x + hw, top + spr.height * sc)
    bg = caption_bg_lum(fr, box, spr)
    # A shot-matched caption is the reference's small white line: no dark box.
    # Other episodes keep the scrim when the plate is too bright to read.
    scrim = (not plain) and bg > CAP_BG_MAX
    if scrim:
        _caption_scrim(fr, box)
    elif plain:
        _caption_halo(fr, spr, x, y, sc, al)
    bg2 = caption_bg_lum(fr, box, spr) if scrim else bg
    LAST_CAPTION.clear()
    LAST_CAPTION.update(cap=cap, t=t, alpha=al, bg_l90=round(bg, 3), scrim=scrim,
                        bg_l90_after=round(bg2, 3), contrast=round(1.05 / (bg2 + 0.05), 2))
    paste(fr, spr, x, y, al=al, sc=sc)
    return 1, box


# A caption is read, so it is either on or off: the old 0.07 s fade-in and
# 0.10 s fade-out left a ghost frame of type on every cue that ended in a pause
# (Darién 42.5 s: `the only land route north` at a third of its opacity). The
# entry keeps its scale settle; the alpha holds 1.0 for the whole cue window.
# On a bright plate the caption gets a soft dark scrim instead of fading into it.
CAP_BG_MAX = 0.30            # relative luminance p90 behind the caption ink
LAST_CAPTION: dict = {}


def caption_alpha(tl, t):
    c = active_caption(tl, t)
    if not c or not (c.get("cap") or "").strip():
        return 0.0
    return 1.0


def _rel_lum(arr):
    a = arr[..., :3].astype(np.float32) / 255.0
    a = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]


def caption_bg_lum(fr, box, spr=None):
    """p90 relative luminance of the plate under the caption's ink box."""
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    p = _ink_pad(spr) if spr is not None else 0
    x0, y0, x1, y1 = max(0, x0 + p), max(0, y0 + p), min(W, x1 - p), min(H, y1 - p)
    if x1 - x0 < 4 or y1 - y0 < 4:
        return 0.0
    arr = np.asarray(fr.crop((x0, y0, x1, y1)).convert("RGB"))
    return float(np.percentile(_rel_lum(arr), 90))


def _caption_halo(fr, spr, x, y, sc, al):
    """A one-pixel dark edge on the glyphs so white type reads, with no box."""
    edge = spr.copy()
    r, g, b, a = edge.split()
    edge = Image.merge("RGBA", (Image.new("L", spr.size, 0),
                                Image.new("L", spr.size, 0),
                                Image.new("L", spr.size, 0), a))
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
        paste(fr, edge, x + dx * sc, y + dy * sc, al=al * 0.85, sc=sc)


def _caption_scrim(fr, box):
    x0, y0, x1, y1 = box
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).rounded_rectangle([x0 - 10, y0 + 6, x1 + 10, y1 - 6],
                                          radius=24, fill=(0, 0, 0, 120))
    fr.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))


def painted_bounds(items, cam=None, t=None):
    """(kind, label, box) for everything that gets painted, geo glyphs included.

    `it["box"]` covers type and the boxed devices, but the route's gap X, the
    danger skull and the measure arrows are drawn from projected points, so
    they had no place in any bounds check — which is why the half-cut X at
    2.2-3.7 s survived `overflow_audit` (it only looked at TEXTISH items).
    This is the single measurement both the audit script and the QC gate read.
    """
    out = []
    for it in items or ():
        ov = it["ov"]
        kind = ov["kind"]
        # `bleed` type is authored to run off the frame (the reference's 1261).
        if ov.get("bleed"):
            continue
        if kind == "route":
            gap = ov.get("gap")
            if gap:
                g = gap.get("lonlat") or gap
                x, y = cam(float(g[0]), float(g[1]))
                r = float(gap.get("size", 0.075)) * W
                if not (-r <= x <= W + r and -r <= y <= H + r):
                    continue
                x, y = _clamp_pt(x, y, r * 1.3, r * 1.3, margin=6.0)
                out.append((kind, "gap", (x - r * 0.55, y - r * 0.55,
                                          x + r * 0.55, y + r * 0.55)))
            continue
        if kind == "danger":
            if ov.get("skull", True):
                h_px = float(ov.get("skull_h", 0.30)) * H
                g = ov.get("lonlat") or ov.get("geo") or [-77.6, 8.4]
                x, y = cam(float(g[0]), float(g[1]))
                if not (-h_px <= x <= W + h_px and -h_px <= y <= H + h_px):
                    continue
                x, y = _clamp_pt(x, y, h_px * 1.24, h_px, margin=12.0)
                out.append((kind, "skull", (x - h_px * 0.62, y - h_px / 2,
                                            x + h_px * 0.62, y + h_px / 2)))
            continue
        if kind == "measure":
            pts = [cam(float(px), float(py)) for px, py in ov["pts"][:2]]
            if not (ov.get("text") or "").strip() or t is None:
                continue
            # the painted glyph, not the span: the arrow may run off frame but
            # the reading is never outside it (`_measure_label` clamps it)
            _rot, cx, cy = _measure_label(ov, pts)
            out.append((kind, ov.get("text"),
                        (cx - _rot.width / 2, cy - _rot.height / 2,
                         cx + _rot.width / 2, cy + _rot.height / 2)))
            continue
        if "box" in it and it.get("spr") is not None:
            out.append((kind, ov.get("text"), it["box"]))
    return out


_MEDIA_CACHE = OrderedDict()


def _hex_frame_mask(w, h, inset=0.0):
    """Flat-top hexagon: photographic inset frame (v1 `HexInset` grammar)."""
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    x0, y0, x1, y1 = inset, inset, w - inset, h - inset
    c = 0.22 * (y1 - y0)
    d.polygon([(x0, y0 + c), ((x0 + x1) / 2, y0), (x1, y0 + c),
               (x1, y1 - c), ((x0 + x1) / 2, y1), (x0, y1 - c)], fill=255)
    return m


def _dim_forest(im):
    """Pull the forest plate toward the reference: dimmer, less saturated, vignette."""
    a = np.asarray(im).astype(np.float32)
    a = a * 0.62 + 18
    gray = a.mean(axis=2, keepdims=True)
    a = gray * 0.45 + a * 0.55
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    nx = (xx - a.shape[1] / 2) / (a.shape[1] / 2)
    ny = (yy - a.shape[0] / 2) / (a.shape[0] / 2)
    vig = np.clip(1.0 - 0.55 * (nx * nx + ny * ny), 0.35, 1.0)[..., None]
    a = np.clip(a * vig, 0, 255).astype(np.uint8)
    return Image.fromarray(a, "RGB")


def _media_sprite(ov):
    """`inset` (hex real-photo plate) / `archive` (tilted white photo card).

    Both are the archive's own insert devices (`refdevices.HexInset` /
    `ArchivePhotoCard`) made addressable from the v2 story spec: the compositor
    had no way to cut away from the map to real imagery, which is why the
    reference's 22.9 s jungle still, 31.8 s blueprint plate and 37.9 s paper map
    were "not implemented". Any image the bridge can resolve is a valid `src`.
    """
    kind = ov["kind"]
    key = (kind, str(ov.get("src")), round(float(ov.get("size", 0.34)), 4),
           int(ov.get("aspect", 115)), round(float(ov.get("tilt", -3.0)), 2),
           str(ov.get("frame") or ""))
    hit = _MEDIA_CACHE.get(key)
    if hit is not None:
        _MEDIA_CACHE.move_to_end(key)
        return hit
    src = assets_bridge.load_image(str(ov.get("src") or ""))
    if src is None:
        return None
    if ov.get("frame") == "full":
        # A cutaway that replaces the map for its window (a diorama, a title
        # card). The hex frame is the inset's usual mount; this one is the shot.
        im = src.convert("RGB").resize((W, H), Image.LANCZOS)
        if "scene_forest" in str(ov.get("src") or ""):
            im = _dim_forest(im)
        im = im.convert("RGBA")
        _MEDIA_CACHE[key] = im
        return im
    if kind == "inset":
        w = max(80, int(float(ov.get("size", 0.34)) * W))
        ar = float(ov.get("aspect", 115)) / 100.0
        h = max(80, int(w * ar))
        pad = max(6, int(w * 0.035))
        mask = _hex_frame_mask(w, h)
        photo = assets_bridge.cover_crop(src, w, h)
        out = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
        sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
        sh.paste(Image.new("RGBA", (w, h), (0, 0, 0, 150)), (pad + 3, pad + 8), mask)
        out.alpha_composite(sh.filter(ImageFilter.GaussianBlur(max(4, w * 0.03))))
        out.paste(photo, (pad, pad), mask)
        full = Image.new("L", out.size, 0)
        full.paste(mask, (pad, pad))
        edge = np.asarray(full.filter(ImageFilter.MaxFilter(3)), np.float32) - \
            np.asarray(full.filter(ImageFilter.MinFilter(3)), np.float32)
        eimg = Image.fromarray(np.clip(edge, 0, 255).astype(np.uint8), "L")
        rim = Image.new("RGBA", out.size, (246, 240, 226, 235))
        out.paste(rim, (0, 0), eimg)
        out._pad = pad
    else:
        w = max(80, int(float(ov.get("size", 0.30)) * W))
        ar = float(ov.get("aspect", 120)) / 100.0
        h = max(60, int(w * ar))
        border = max(6, int(w * 0.055))
        photo = assets_bridge.cover_crop(src, w, h)
        card = Image.new("RGBA", (w + 2 * border, h + 2 * border), (250, 248, 243, 255))
        card.paste(photo, (border, border))
        shadow = Image.new("RGBA", card.size, (0, 0, 0, 0))
        shadow.paste(Image.new("RGBA", card.size, (0, 0, 0, 140)), (0, 0),
                     card.getchannel("A"))
        shadow = shadow.filter(ImageFilter.GaussianBlur(max(4, w * 0.035)))
        base = Image.new("RGBA", (card.width + 14, card.height + 18), (0, 0, 0, 0))
        base.alpha_composite(shadow, (5, 10))
        base.alpha_composite(card, (2, 2))
        out = base.rotate(float(ov.get("tilt", -3.0)), expand=True,
                          resample=Image.BICUBIC)
        out._pad = 8
    _MEDIA_CACHE[key] = out
    while len(_MEDIA_CACHE) > 6:
        _MEDIA_CACHE.popitem(last=False)
    return out
