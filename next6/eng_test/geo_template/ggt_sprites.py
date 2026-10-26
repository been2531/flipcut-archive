"""ggt_sprites.py — Clean `@GeoGlobeTales` 1:1 Visual Grammar Library (2026-10-26).
STRICT RULES:
1. ZERO fake oscillating procedural cloud blobs.
2. StateFillFX glows vividly (`alpha=0.48`) at state/country scale (`w >= 160 km`) and smoothly fades out on close city/street zooms
   (`w < 75 km`) so state borders never cut a green/cyan box seam across close-up cities, while building footprints stay sharp!
3. Every map dot/pin has a self-explanatory `@GeoGlobeTales` Pin Label (`draw_ggt_pin`) telling the viewer what that spot is.
4. One clean, self-contained hero visual per beat — zero overlapping mini-icons or cluttered handles!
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

def draw_ggt_pin(cv, px, py, title, sub="", col=(255, 214, 40), dy=-48, sz=26, al=1.0, scale=1.0, pulse_t=None):
    """Signature `@GeoGlobeTales` self-explanatory map point marker:
    Crisp white-rimmed glowing map pin dot at `(px, py)` + clean dark-slate/white-rimmed tag right above/below it
    so the viewer immediately knows what every dot on the map represents!"""
    if al <= 0.01 or scale <= 0.01:
        return
    if pulse_t is not None:
        ph = (pulse_t * 1.15) % 1.0
        cv.drawCircle(float(px), float(py), float((16 + 44 * ph) * scale), _st(col, 0.72 * al * (1.0 - ph), 4.0))
    # Map pin dot with white die-cut rim
    cv.drawCircle(float(px), float(py + 3), float(12 * scale), PR.P((0, 0, 0), 0.55 * al, blur=4))
    cv.drawCircle(float(px), float(py), float(12 * scale), PR.P((255, 255, 255), al))
    cv.drawCircle(float(px), float(py), float(8.5 * scale), PR.P(col, al))
    if not title:
        return
    f1 = _font("Fredoka", 700, sz)
    f2 = _font("Fredoka", 600, max(18, int(sz * 0.78)))
    w1 = f1.measureText(str(title))
    w2 = f2.measureText(str(sub)) if sub else 0.0
    bw = max(w1, w2) + sz * 1.15
    bh = (sz * 2.15) if sub else (sz * 1.45)
    lx = float(clamp(px, bw / 2 + 24, W - bw / 2 - 24))
    ly = float(py + dy * scale)
    # Short connector stem from pin to tag
    cv.drawLine(float(px), float(py), lx, ly, _st((255, 255, 255), 0.92 * al, 3.5))
    cv.save()
    cv.translate(lx, ly)
    cv.scale(float(scale), float(scale))
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-bw / 2, -bh / 2, bw, bh), 14, 14)
    cv.drawRRect(rc, PR.P((0, 0, 0), 0.55 * al, blur=8))
    cv.drawRRect(rc, PR.P((16, 22, 32), 0.94 * al))
    cv.drawRRect(rc, _st((255, 255, 255), 0.95 * al, 3.2))
    if sub:
        cv.drawString(str(title), float(-w1 / 2), float(-bh * 0.06), f1, PR.P(col, al))
        cv.drawString(str(sub), float(-w2 / 2), float(bh * 0.34), f2, PR.P((235, 240, 248), al))
    else:
        cv.drawString(str(title), float(-w1 / 2), float(sz * 0.35), f1, PR.P(col, al))
    cv.restore()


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
    """GeoGlobeTales-style Vibrant State / Country Polygon Fill (`alpha = 0.48`).
    Automatically fades out large state/country polygons when the camera zooms in below `w = 160 km` so close-up city views
    stay 100% natural and never show a low-res state border seam cutting across a city, while building footprints stay sharp!"""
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
    """Renders the detailed multi-layer `police_cruiser_svg` with Red & Blue radial optical emergency flares."""
    if al <= 0.01 or scale <= 0.01:
        return
    is_red = (int(t * 10.0 + idx) % 2 == 0)
    s_col = (255, 38, 45) if is_red else (38, 145, 255)
    ph = ((t * 2.4 + idx * 0.25) % 1.0)
    cv.drawCircle(float(x), float(y), float((36 + 58 * ph) * scale), _st(s_col, 0.78 * al * (1 - ph), 5.0, 2))
    cv.drawCircle(float(x), float(y), float(30 * scale), PR.P(s_col, 0.42 * al, blur=10))
    im = SA.police_cruiser_svg(is_red=is_red)
    SA.draw_img(cv, im, x, y, scale=scale, rot_deg=ang_deg, al=al)


class PoliceCarConvoyFX(gt.Actor):
    """Multiple detailed SVG Police Cruisers converging along road paths toward `target` with flashing Red & Blue emergency light strobes."""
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
            d = _st((255, 255, 255), 0.85 * al, 4.0)
            d.setPathEffect(skia.DashPathEffect.Make([12, 8], (-t * 45) % 20))
            cv.drawLine(sx, sy, px, py, d)
            draw_vector_police_car(cv, px, py, ang, t, idx=idx, scale=s.scale * _spring(dt + 0.05), al=al)


def draw_hooded_suspect(cv, cx, cy, scale=1.0, al=1.0, arrested=False, show_q=True):
    """Renders the detailed 1987 FBI composite sketch SVG (`hooded_suspect_svg`) with die-cut white border."""
    if al <= 0.01 or scale <= 0.01:
        return
    im = SA.hooded_suspect_svg(arrested=arrested)
    SA.draw_img(cv, im, cx, cy, scale=scale, al=al)
    if show_q and not arrested:
        qx, qy = cx + 88 * scale, cy - 88 * scale
        cv.drawCircle(qx, qy, 28 * scale, PR.P((255, 214, 40), al))
        cv.drawCircle(qx, qy, 28 * scale, _st((255, 255, 255), al, 4.0))
        _cstr(cv, "?", qx, qy + 14 * scale, _font("Fredoka", 700, int(42 * scale)), (18, 20, 26), al, shadow=False, outline_w=0)


def draw_fbi_shield(cv, cx, cy, scale=1.0, al=1.0):
    """Crisp vector FBI Task Force Shield Emblem (navy & gold crest shield + bold 'FBI' stencil + white die-cut sticker border)."""
    if al <= 0.01 or scale <= 0.01:
        return
    cv.save()
    cv.translate(float(cx), float(cy))
    cv.scale(float(scale), float(scale))
    sh = skia.Path()
    sh.moveTo(0, -68)
    sh.cubicTo(28, -68, 56, -54, 62, -42)
    sh.cubicTo(62, 12, 42, 48, 0, 72)
    sh.cubicTo(-42, 48, -62, 12, -62, -42)
    sh.cubicTo(-56, -54, -28, -68, 0, -68)
    sh.close()
    cv.save(); cv.translate(3, 6); cv.drawPath(sh, PR.P((0, 0, 0), 0.55 * al, blur=8)); cv.restore()
    cv.drawPath(sh, _st((255, 255, 255), al, 11.0))
    cv.drawPath(sh, PR.P((16, 42, 92), al))
    cv.drawPath(sh, _st((255, 210, 55), al, 5.5))
    cv.drawRect(skia.Rect.MakeXYWH(-42, -24, 84, 34), PR.P((255, 210, 55), al))
    _cstr(cv, "FBI", 0, 4, _font("Fredoka", 700, 32), (14, 28, 64), al, shadow=False, outline_w=0)
    cv.restore()
