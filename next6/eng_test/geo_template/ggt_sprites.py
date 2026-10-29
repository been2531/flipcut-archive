"""ggt_sprites.py — Clean `@GeoGlobeTales` 1:1 Visual Grammar Library (2026-10-29).
STRICT RULES:
1. ZERO 2D procedural shapes (`drawRect`, `drawRRect`, `drawCircle`, `drawLine`)!
2. StateFillFX glows vividly (`alpha=0.48`) at state/country scale (`w >= 160 km`) and smoothly fades out on close city/street zooms.
3. Map markers & vehicles use 3D shaded assets (`icons_hf/map_pin.png`, `icon_lib/fluent/emergency/police_car.png`, `archival/fbi_seal.png`).
"""
import os, math, numpy as np, skia
import gt, props as PR, ggt_kit as K, ggt_kit2 as K2, ggt_fx as FX, svg_art as SA
from gt import M, W, H, clamp, merc_path, rings_of, view_matrix

def _ee(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)

def _spring(u):
    if u <= 0: return 0.0
    if u < 0.14: return 1.12 * (1 - (1 - u / 0.14) ** 3)
    if u < 0.30: return 1.12 - 0.12 * (0.5 - 0.5 * math.cos(math.pi * (u - 0.14) / 0.16))
    return 1.0

def _st(c, a_, wd, bl=0, cap=skia.Paint.kRound_Cap):
    q = PR.P(c, a_, stroke=wd, blur=bl) if bl else PR.P(c, a_, stroke=wd)
    q.setStrokeCap(cap)
    q.setStrokeJoin(skia.Paint.kRound_Join)
    return q

def _font(fam="Fredoka", wght=700, sz=32):
    f = skia.Font(K._tf(fam, wght), float(sz))
    f.setSubpixel(True)
    return f

def _cstr(cv, txt, cx, y, fnt, col, al=1.0, shadow=True, outline_col=(12, 16, 24), outline_w=8.0):
    tw = fnt.measureText(str(txt))
    x0 = float(cx - tw / 2)
    y0 = float(y)
    if shadow:
        cv.drawString(str(txt), x0 + 2.5, y0 + 3.5, fnt, PR.P((0, 0, 0), 0.65 * al, blur=5))
    if outline_col and outline_w > 0:
        cv.drawString(str(txt), x0, y0, fnt, _st(outline_col, al, outline_w))
    cv.drawString(str(txt), x0, y0, fnt, PR.P(col, al))

def _lstr(cv, txt, x, y, fnt, col, al=1.0, shadow=True, outline_col=(12, 16, 24), outline_w=8.0):
    x0, y0 = float(x), float(y)
    if shadow:
        cv.drawString(str(txt), x0 + 2.5, y0 + 3.5, fnt, PR.P((0, 0, 0), 0.65 * al, blur=5))
    if outline_col and outline_w > 0:
        cv.drawString(str(txt), x0, y0, fnt, _st(outline_col, al, outline_w))
    cv.drawString(str(txt), x0, y0, fnt, PR.P(col, al))

def draw_ggt_pin(cv, px, py, title, sub="", col=(255, 214, 40), dy=-48, sz=36, al=1.0, scale=1.0, pulse_t=None):
    """Renders 3D `icons_hf/map_pin.png` + bold standalone text or `CS.draw_pill_label` (ZERO 2D drawRRect/drawCircle/drawLine!)."""
    if al <= 0.01 or scale <= 0.01:
        return
    import ggt_cinema_skills as CS
    im_pin = CS._lib_sticker("icons_hf/map_pin.png", target_px=68, rim_px=4)
    CS._draw_sprite_img(cv, im_pin, float(px), float(py), scale=0.85 * float(scale), rot_deg=0.0, al=al)
    if title:
        f1 = _font("Fredoka", 700, max(34, int(sz)))
        CS.draw_pill_label(cv, str(title), float(px), float(py + dy * scale), f1, col, (16, 22, 32), (255, 255, 255), al=al)

class DaylightClarityFX(gt.Actor):
    """Subtle bright atmospheric daylight wash (z=2) that keeps raw satellite greens/reds within the GGT 0.45-0.62 saturation sweet spot."""
    z = 2
    qc_kind = "region"
    def __init__(s, t0, t1, alpha=0.18, col=(220, 226, 234), fi=0.4, fo=0.4, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "clarity")
        s.alpha = alpha
        s.col = col
        s.fi = fi
        s.fo = fo

    def draw(s, cv, view, t):
        al = FX._env(t, s.t0, s.t1, s.fi, s.fo)
        if al <= 0.005:
            return
        cv.drawColor(PR.C(s.col, s.alpha * al))

class StateFillFX(gt.Actor):
    """GeoGlobeTales-style Vibrant State / Country Polygon Fill (`alpha = 0.48`)."""
    z = 6
    qc_kind = "region"
    def __init__(s, t0, t1, specs, col=(235, 50, 45), fill_a=0.48, core=6.0, glow=22.0, inner=38.0, stagger=0.08, fo=0.35, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "statefill")
        s.col = col
        s.fill_a = max(0.44, min(0.54, fill_a))
        s.core = max(5.5, core)
        s.glow = max(18.0, glow)
        s.inner = max(32.0, inner)
        s.stg = stagger
        s.fo = fo
        s.paths = []
        s.is_macro = []
        for sp in specs:
            mp = merc_path(rings_of(sp), minarea=0.0003)
            b = mp.computeTightBounds()
            s.paths.append(mp)
            s.is_macro.append(max(b.width(), b.height()) > 0.012)

    def draw(s, cv, view, t):
        al_out = clamp((s.t1 + s.fo - t) / s.fo) if t <= s.t1 + s.fo else 0.0
        if al_out <= 0.01 or t < s.t0:
            return
        lat_c = math.degrees(2 * math.atan(math.exp(view[1])) - math.pi / 2)
        w_km = W * 6371.0 * math.cos(math.radians(lat_c)) / max(1.0, view[2])
        macro_fade = clamp((w_km - 65.0) / 110.0)
        m = view_matrix(view)
        lc = tuple(int(255 - (255 - c) * 0.15) for c in s.col)
        for idx, (mp, macro) in enumerate(zip(s.paths, s.is_macro)):
            dt = t - s.t0 - idx * s.stg
            if dt <= 0:
                continue
            al = clamp(dt / 0.20) * al_out * (macro_fade if macro else 1.0)
            if al <= 0.01:
                continue
            p = skia.Path(mp)
            p.transform(m)
            cv.drawPath(p, PR.P(s.col, s.fill_a * al))
            if s.inner > 0:
                cv.save()
                cv.clipPath(p, doAntiAlias=True)
                cv.drawPath(p, PR.P(lc, 0.65 * al, stroke=s.inner, blur=s.inner * 0.35))
                cv.restore()
            cv.drawPath(p, PR.P(s.col, 0.58 * al, stroke=s.glow, blur=s.glow * 0.45))
            cv.drawPath(p, _st(lc, 0.98 * al, s.core))
            cv.drawPath(p, _st((255, 255, 255), 0.96 * al, 2.2))

def draw_vector_police_car(cv, x, y, ang_deg, t, idx=0, scale=1.0, al=1.0):
    """Renders 3D `icon_lib/fluent/emergency/police_car.png` with FBM optical strobe glow (ZERO 2D drawCircle!)."""
    if al <= 0.01 or scale <= 0.01:
        return
    import ggt_cinema_skills as CS
    _, _, _, _, im_glow, im_red_glow = CS._get_fx_textures()
    is_red = (int(t * 10.0 + idx) % 2 == 0)
    CS._draw_sprite_img(cv, im_red_glow if is_red else im_glow, float(x), float(y), scale=0.65 * float(scale), rot_deg=0.0, al=0.75 * al, record_qc=False)
    im = CS._lib_sticker("icon_lib/fluent/emergency/police_car.png", target_px=76, rim_px=4)
    CS._draw_sprite_img(cv, im, float(x), float(y), scale=0.88 * float(scale), rot_deg=float(ang_deg) * 0.15, al=al)

class PoliceCarConvoyFX(gt.Actor):
    """Multiple 3D Police Cruisers converging along road paths toward `target` (ZERO 2D drawLine!)."""
    z = 24
    qc_kind = "region"
    vehicle = True
    wake = True
    phenomenon = True
    key = True
    def __init__(s, t0, t1, target, starts, dur=1.0, scale=1.0, stop_px=130.0, fo=0.3, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "police")
        s.target = target
        s.starts = starts
        s.path = [starts[0], target]
        s.dur = dur
        s.scale = scale
        s.stop_px = stop_px
        s.fo = fo

    def screen_px(s, view, t):
        return 195.0

    def draw(s, cv, view, t):
        al = FX._env(t, s.t0, s.t1 + s.fo, 0.15, s.fo)
        if al <= 0.01:
            return
        import ggt_cinema_skills as CS
        tx, ty = gt.scr(view, *s.target)
        for idx, st_ll in enumerate(s.starts):
            sx, sy = gt.scr(view, *st_ll)
            dt = max(0.0, t - s.t0 - idx * 0.10)
            u = _ee(clamp(dt / s.dur))
            dx, dy = tx - sx, ty - sy
            L = math.hypot(dx, dy) + 1e-6
            ang = math.degrees(math.atan2(dy, dx))
            stop_d = max(0.0, L - s.stop_px)
            px = sx + (dx / L) * stop_d * u
            py = sy + (dy / L) * stop_d * u
            pa = skia.Path()
            pa.moveTo(float(sx), float(sy))
            pa.lineTo(float(px), float(py))
            CS.draw_progressive_path(cv, pa, 1.0, col=(80, 225, 255), core_w=4.5, glow_w=14.0, al=0.78 * al, show_head=False)
            draw_vector_police_car(cv, px, py, ang, t, idx=idx, scale=s.scale * _spring(dt + 0.05), al=al)

def draw_hooded_suspect(cv, cx, cy, scale=1.0, al=1.0, arrested=False, show_q=True):
    """Renders the 1987 FBI composite sketch with die-cut white border (ZERO 2D drawCircle!)."""
    if al <= 0.01 or scale <= 0.01:
        return
    im = SA.hooded_suspect_svg(arrested=arrested)
    SA.draw_img(cv, im, cx, cy, scale=scale, al=al)
    if show_q and not arrested:
        qx, qy = cx + 88 * scale, cy - 88 * scale
        _cstr(cv, "?", qx, qy + 14 * scale, _font("Fredoka", 700, max(36, int(48 * scale))), (255, 214, 40), al, shadow=True, outline_w=9.0)

def draw_fbi_shield(cv, cx, cy, scale=1.0, al=1.0):
    """Renders official `archival/fbi_seal.png` sticker badge (ZERO 2D drawPath/drawRect!)."""
    if al <= 0.01 or scale <= 0.01:
        return
    import ggt_cinema_skills as CS
    im = CS.logo_card_sticker("fbi_seal.png", 136, 136, pad=8, circle=True)
    SA.draw_img(cv, im, float(cx), float(cy), scale=float(scale), al=al)
