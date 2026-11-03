"""fc_arctic — photoreal Arctic actors (diomede-islands v2, 2026-10-30, t694u/t695u "그래픽도 진화 / 고퀄").
No 2D procedural art: ice = real aerial pack-ice photo (hero_lib sea_ice_photo.jpg) geo-anchored and revealed by a fractal
freeze-time field; walker / calendar = photoreal 3D sprites (hero_lib); trails are geo splines (drawPath, map choreography).
  PhotoSeaIceFX(t0,t1,t_full, field, bb, photo, tile_km, holes=[rings])  winter pack ice freezing outward from the shores
  IceWalkerFX(t0,t1, p0, p1, keys=[(t,frac)], file, px)                 person in a red parka crossing the ice, hesitating
  CalendarFlipFX(t0,t1, pos, day0, day1=None, flip_at=None, px)         photoreal tear-off calendar; page tears SAT -> SUN
  FlagCardFX(t0,t1, file, pos, wpx)                                     real flag sticker anchored to land/sea
  DayLightSplitFX(t0,t1, lon, west_col, east_col, a)                    split light grade either side of the date line"""
import math, numpy as np, skia
import gt, ggt_fx as FX, ggt_sprites as GS, svg_art as SA, ggt_cinema_skills as CS, ggt_kit as K
from gt import W, H, clamp
import fc_hero as HR
from fc_actors import FCActor, REGISTRY, photo_img, draw_label, GlowSplineFX
from fc_geo import sc as _sc

_SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)

def _ring_path(view, ring):
    pa = skia.Path(); pts = [_sc(view, p) for p in ring]; pa.moveTo(*pts[0])
    for q in pts[1:]: pa.lineTo(*q)
    pa.close(); return pa

def _fade_bottom(cv, y0=940.0, y1=1060.0):
    gp = skia.Paint(); gp.setBlendMode(skia.BlendMode.kDstIn)
    gp.setShader(skia.GradientShader.MakeLinear([(0, 0), (0, H)], [skia.Color4f(1, 1, 1, 1), skia.Color4f(1, 1, 1, 1), skia.Color4f(1, 1, 1, 0), skia.Color4f(1, 1, 1, 0)],
                                                [0.0, y0 / H, y1 / H, 1.0]))
    cv.drawPaint(gp)

def _ice_edge_fade(cv, sh, y0=880.0, y1=1052.0):
    """natural broken pack-ice edge above the caption band (no straight fade line): the ice photo's own luminance is added to a
    vertical ramp and thresholded, so the edge breaks apart along the real dark cracks into floes; sh is the geo-anchored ice
    shader, so the floe edge travels with the ice. Nothing survives below y1."""
    lp = skia.Paint(BlendMode=skia.BlendMode.kDstIn)
    lp.setColorFilter(skia.ColorFilters.Matrix([0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 7.0, -3.3]))
    cv.saveLayer(skia.Rect(0, 0, W, H), lp)
    ramp = skia.GradientShader.MakeLinear([(0, 0), (0, H)], [skia.Color4f(1, 1, 1, 0.62), skia.Color4f(1, 1, 1, 0.62), skia.Color4f(1, 1, 1, 0.0), skia.Color4f(1, 1, 1, 0.0)],
                                          [0.0, y0 / H, y1 / H, 1.0])
    cv.drawPaint(skia.Paint(Shader=ramp, BlendMode=skia.BlendMode.kSrc))
    lum = skia.Paint(Shader=sh, BlendMode=skia.BlendMode.kPlus)
    lum.setColorFilter(skia.ColorFilters.Matrix([0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.336, 0.660, 0.128, 0, -0.62]))
    cv.drawPaint(lum)
    cv.restore()

class PhotoSeaIceFX(FCActor):
    """real aerial pack-ice photo, geo-anchored (mirror-tiled every tile_km), revealed by a precomputed freeze-time field
    (shore distance + fractal noise -> craggy natural front), a bright slush rim on the advancing front, slow floe drift,
    islands kept as rock (holes), faded above the caption band."""
    z = 9; qc_kind = "region"; phenomenon = True; key = True; wake = True
    shows = {"ice", "bridge"}
    def __init__(s, t0, t1, t_full, field, bb, photo="sea_ice_photo.jpg", tile_km=5.5, holes=None, a=0.97, drift_kmps=(0.004, 0.0), **kw):
        kw.setdefault("fi", 0.15); kw.setdefault("fo", 0.5); kw.setdefault("tag", "sea_ice"); super().__init__(t0, t1, **kw)
        s.t_full = t_full; s.F = np.load(field).astype(np.float32); s.bb = tuple(bb); s.photo = photo; s.tile_km = tile_km
        s.holes = [list(r) for r in (holes or [])]; s.a = a; s.drift = drift_kmps; s._cache = {}
    def screen_px(s, view, t): return 600.0
    def _masks(s, u):
        q = round(u, 2)
        if q in s._cache: return s._cache[q]
        x = np.clip((q * 1.08 - s.F) / 0.10, 0, 1); a = x * x * (3 - 2 * x)
        rim = np.clip(1.0 - np.abs(x - 0.35) / 0.35, 0, 1) ** 1.5 * (1.0 if q < 0.995 else 0.35)
        def im(v):
            g = (v * 255).astype(np.uint8); return skia.Image.fromarray(np.ascontiguousarray(np.dstack([g, g, g, g])), colorType=skia.kRGBA_8888_ColorType)
        r = (im(a), im(rim))
        if len(s._cache) < 120: s._cache[q] = r
        return r
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        u = FX._ee(clamp((t - s.t0) / max(0.1, s.t_full - s.t0)))
        ma, mr = s._masks(u)
        x0, y0 = _sc(view, (s.bb[0], s.bb[2])); x1, y1 = _sc(view, (s.bb[1], s.bb[3]))
        k = HR.view_km(view); ppk = W / k
        ox, oy = _sc(view, (s.bb[0], s.bb[2]))
        im = photo_img(s.photo); tp = s.tile_km * ppk
        mx = skia.Matrix(); mx.setScale(tp / im.width(), tp / im.width()); mx.postTranslate(ox + s.drift[0] * t * ppk * 60, oy)
        sh = im.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, _SAMP, mx)   # seamless tile (no mirror kaleidoscope)
        m2 = skia.Matrix(); m2.setScale(tp * 0.61 / im.width(), tp * 0.61 / im.width()); m2.postRotate(37.0); m2.postTranslate(ox + 0.37 * tp, oy + 0.21 * tp)
        sh2 = im.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, _SAMP, m2)
        cv.saveLayer(skia.Rect(0, 0, W, H), skia.Paint(Alphaf=s.a * al))
        cv.drawPaint(skia.Paint(Shader=sh))
        cv.drawPaint(skia.Paint(Shader=sh2, BlendMode=skia.BlendMode.kMultiply, Alphaf=0.55))   # second rotated scale breaks the repeat
        # cold light: very slight blue lift in the shadows, keeps the photo's own texture
        cv.drawPaint(skia.Paint(Color4f=skia.Color4f(0.55, 0.72, 0.95, 0.10), BlendMode=skia.BlendMode.kMultiply))
        rect = skia.Rect(x0, y0, x1, y1)
        cv.drawImageRect(mr, rect, _SAMP, skia.Paint(Color4f=skia.Color4f(0.96, 0.99, 1.0, 0.55), BlendMode=skia.BlendMode.kScreen, ColorFilter=skia.ColorFilters.Blend(skia.Color4f(0.96, 0.99, 1, 1).toColor(), skia.BlendMode.kSrcIn)))
        cv.drawImageRect(ma, rect, _SAMP, skia.Paint(BlendMode=skia.BlendMode.kDstIn))
        cl = skia.Paint(AntiAlias=True); cl.setBlendMode(skia.BlendMode.kClear)
        for r in s.holes: cv.drawPath(_ring_path(view, r), cl)
        _ice_edge_fade(cv, sh)
        cv.restore()
        draw_label(cv, s.label, t - s.t0, s.bobv(t - s.t0), al, s.f_lab)

class IceWalkerFX(FCActor):
    """photoreal walker (hero_lib walker_parka_photoreal_3d) crossing between p0 -> p1 by frac keys, gait bob + sway, footprints
    pressed into the snow behind (soft blue-grey dashed geo trail), hesitating (no forward motion) once stopped at the border."""
    z = 24; qc_kind = "region"; phenomenon = True; key = True; wake = True
    shows = {"walker", "person"}
    def __init__(s, t0, t1, p0, p1, keys, file="walker_parka_photoreal_3d.png", px=118.0, **kw):
        kw.setdefault("fi", 0.25); kw.setdefault("fo", 0.3); kw.setdefault("tag", "walker"); super().__init__(t0, t1, **kw)
        s.p0 = tuple(p0); s.p1 = tuple(p1); s.keys = [tuple(k) for k in keys]; s.file = file; s.px = px
    def screen_px(s, view, t): return s.px
    def frac(s, t):
        k = s.keys
        if t <= k[0][0]: return k[0][1]
        for (ta, fa), (tb, fb) in zip(k, k[1:]):
            if t <= tb: u = (t - ta) / max(1e-6, tb - ta); u = u * u * (3 - 2 * u); return fa + (fb - fa) * u
        return k[-1][1]
    def qc_anchor(s, view, t):
        f = s.frac(t); x0, y0 = _sc(view, s.p0); x1, y1 = _sc(view, s.p1); return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        f = s.frac(t); x0, y0 = _sc(view, s.p0); x1, y1 = _sc(view, s.p1)
        x = x0 + (x1 - x0) * f; y = y0 + (y1 - y0) * f
        moving = abs(s.frac(t + 0.05) - f) > 1e-4
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0)) + 90.0
        # footprints in the snow: two offset dashed rows (left/right boot) along the walked part
        if f > 0.01:
            nx, ny = -(y1 - y0), (x1 - x0); nl = math.hypot(nx, ny) or 1.0; nx, ny = nx / nl * 7, ny / nl * 7
            for side, ph in ((1, 0.0), (-1, 11.0)):
                pa = skia.Path(); pa.moveTo(x0 + nx * side, y0 + ny * side); pa.lineTo(x - (x - x0) * 0.04 + nx * side, y - (y - y0) * 0.04 + ny * side)
                p = CS._st((70, 95, 125), 0.55 * al, 7.0); p.setStrokeCap(skia.Paint.kRound_Cap); p.setPathEffect(skia.DashPathEffect.Make([5, 17], ph)); cv.drawPath(pa, p)
        if moving: bob = 1.0 + 0.035 * math.sin(t * 13.0); sway = 4.0 * math.sin(t * 6.5)
        else: bob = 1.0 + 0.012 * math.sin(t * 3.0); sway = 6.0 * math.sin(t * 1.9)   # hesitating at the closed border, looking around
        HR.sprite(cv, s.file, x, y, s.px * bob, ang + sway, al, shadow=(6.0, 8.0, 3.0, 0.42))
        draw_label(cv, s.label, t - s.t0, s.bobv(t - s.t0), al, s.f_lab)

class ClipGlowSplineFX(GlowSplineFX):
    """GlowSplineFX kept out of the caption band (faded 940..1050 px) - for meridians / calipers that run off the bottom."""
    def draw(s, cv, view, t):
        if not s.env(t): return
        cv.saveLayer(skia.Rect(0, 0, W, H), None)
        lab = s.label
        gap_rect = s._label_gap_rect(view, t, lab=lab)
        al = s.env(t)
        dt = t - s.t0
        s._draw_spline_glow(cv, view, t, al, gap_rect=s._gap_clip_rect(view, t, gap_rect))
        _fade_bottom(cv, 940.0, 1050.0)
        cv.restore()
        draw_label(cv, lab, dt, s.bobv(dt), al, s.f_lab)

class CalendarFlipFX(FCActor):
    """photoreal tear-off desk calendar (hero_lib calendar_blank_photoreal_3d) with the day printed on its page; with flip_at the
    front page (day0) tears off and falls away, revealing day1 underneath."""
    z = 29; qc_kind = "label"
    shows = {"calendar", "day"}
    PAGE = (0.06, 0.24, 0.97, 0.985)   # page area in the trimmed sprite (fractions)
    def __init__(s, t0, t1, pos, day0, day1=None, flip_at=None, px=230.0, sub0=None, sub1=None, file="calendar_blank_photoreal_3d.png", **kw):
        kw.setdefault("fi", 0.2); kw.setdefault("fo", 0.3); kw.setdefault("bob", (4.0, 2.4)); super().__init__(t0, t1, **kw)
        s.pos = pos; s.day0 = day0; s.day1 = day1; s.flip_at = flip_at; s.px = px; s.sub0 = sub0; s.sub1 = sub1; s.file = file
        s.f_day = skia.Font(K._tf("Roboto", 900), px * 0.36); s.f_sub = skia.Font(K._tf("Fredoka", 700), max(36.0, px * 0.16))
        s.txt = " ".join(x for x in (day0, day1, sub0, sub1) if x)
        s._img = None
    def screen_px(s, view, t): return s.px
    def _base(s):
        if s._img is None:
            from PIL import Image
            a = Image.open(HR._path(s.file)).convert("RGBA"); s._img = skia.Image.fromarray(np.asarray(a).copy(), colorType=skia.kRGBA_8888_ColorType)
        return s._img
    def _page_text(s, cv, cx, cy, w, h, day, sub, al):
        GS._cstr(cv, day, cx, cy - h * 0.02, s.f_day, (30, 34, 44), al, outline_w=0.0)
        if sub: GS._cstr(cv, sub, cx, cy + h * 0.30, s.f_sub, (200, 40, 40), al, outline_w=0.0)
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; k = GS._spring(dt * 1.2); bob = s.bobv(dt)
        x, y = (s.pos[1], s.pos[2]) if s.pos[0] == "scr" else _sc(view, s.pos)
        y += bob; im = s._base(); sc_ = s.px / im.width()
        w, h = im.width() * sc_, im.height() * sc_
        cv.save(); cv.translate(x, y); cv.rotate(-3.0 + 1.5 * math.sin(dt * 1.3)); cv.scale(k, k)
        shp = skia.Paint(AntiAlias=True, Alphaf=0.45 * al, ImageFilter=skia.ImageFilters.Blur(8, 8)); shp.setColorFilter(skia.ColorFilters.Blend(skia.ColorBLACK, skia.BlendMode.kSrcIn))
        cv.drawImageRect(im, skia.Rect(-w / 2 + 8, -h / 2 + 12, w / 2 + 8, h / 2 + 12), _SAMP, shp)
        cv.drawImageRect(im, skia.Rect(-w / 2, -h / 2, w / 2, h / 2), _SAMP, skia.Paint(AntiAlias=True, Alphaf=al))
        px0, py0, px1, py1 = [v for v in s.PAGE]; L, T, R_, B = -w / 2 + w * px0, -h / 2 + h * py0, -w / 2 + w * px1, -h / 2 + h * py1
        cx, cy = (L + R_) / 2, (T + B) / 2
        flip = 0.0 if (s.flip_at is None or t < s.flip_at) else clamp((t - s.flip_at) / 0.75)
        if s.day1 and flip > 0: s._page_text(cv, cx, cy, R_ - L, B - T, s.day1, s.sub1, al)
        if flip < 1.0:
            cv.save()
            if flip > 0:   # front page tears off: swings down + away around its bottom-left corner, fading
                e = flip * flip; cv.translate(L, T); cv.rotate(-38.0 * e); cv.translate(-L + 60 * e, -T + 180 * e)
            src = skia.Rect(im.width() * px0, im.height() * py0, im.width() * px1, im.height() * py1)
            pa = skia.Paint(AntiAlias=True, Alphaf=al * (1.0 - flip))
            if flip > 0: cv.drawImageRect(im, src, skia.Rect(L, T, R_, B), _SAMP, pa)
            s._page_text(cv, cx, cy, R_ - L, B - T, s.day0, s.sub0, al * (1.0 - flip))
            cv.restore()
        cv.restore()

class FlagCardFX(FCActor):
    """real flag sticker (CS.logo_card_sticker) anchored to a geo point or screen point; spring in, slow sway."""
    z = 26; qc_kind = "label"
    def __init__(s, t0, t1, file, pos, wpx=145, off=(0, 0), **kw):
        kw.setdefault("fi", 0.12); kw.setdefault("fo", 0.25); kw.setdefault("bob", (4.0, 2.2)); super().__init__(t0, t1, **kw)
        s.pos = pos; s.off = tuple(off); s.wpx = wpx; s.im = CS.logo_card_sticker(file, wpx, int(wpx * 0.6), pad=7)
        s.shows = {"russia"} if "russia" in file else ({"usa", "america", "alaska"} if "usa" in file else set())
    def screen_px(s, view, t): return float(s.wpx)
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        dt = t - s.t0; x, y = (s.pos[1], s.pos[2]) if s.pos[0] == "scr" else _sc(view, s.pos)
        SA.draw_img(cv, s.im, x + s.off[0], y + s.off[1] + s.bobv(dt), scale=GS._spring(dt), rot_deg=2.5 * math.sin(dt * 1.7), al=al)

class DayLightSplitFX(FCActor):
    """cinematic split light either side of the date line: warm low morning sun on the west (tomorrow) side, cool noon light on
    the east side, soft 120 px feathered seam that follows the meridian on screen."""
    z = 4; key = False; qc_kind = "region"
    def __init__(s, t0, t1, lon, lat=65.76, west_col=(255, 170, 80), east_col=(120, 190, 255), a=0.22, **kw):
        kw.setdefault("fi", 0.8); kw.setdefault("fo", 0.6); super().__init__(t0, t1, **kw)
        s.lon = lon; s.lat = lat; s.wc = west_col; s.ec = east_col; s.a = a
    def draw(s, cv, view, t):
        al = s.env(t)
        if not al: return
        x, _ = _sc(view, (s.lon, s.lat)); fx = clamp(x / W, 0.02, 0.98); f = 90.0 / W; br = 0.9 + 0.1 * math.sin(t * 0.9)
        cs_ = [skia.Color4f(s.wc[0] / 255, s.wc[1] / 255, s.wc[2] / 255, 1), skia.Color4f(s.wc[0] / 255, s.wc[1] / 255, s.wc[2] / 255, 1),
               skia.Color4f(s.ec[0] / 255, s.ec[1] / 255, s.ec[2] / 255, 1), skia.Color4f(s.ec[0] / 255, s.ec[1] / 255, s.ec[2] / 255, 1)]
        sh = skia.GradientShader.MakeLinear([(0, 0), (W, 0)], cs_, [0.0, max(0.0, fx - f), min(1.0, fx + f), 1.0])
        cv.saveLayer(skia.Rect(0, 0, W, H), skia.Paint(BlendMode=skia.BlendMode.kSoftLight, Alphaf=s.a * al * br * 2.2))
        cv.drawPaint(skia.Paint(Shader=sh)); _fade_bottom(cv, 980.0, 1060.0); cv.restore()

for _c in (PhotoSeaIceFX, IceWalkerFX, ClipGlowSplineFX, CalendarFlipFX, FlagCardFX, DayLightSplitFX): REGISTRY[_c.__name__] = _c
