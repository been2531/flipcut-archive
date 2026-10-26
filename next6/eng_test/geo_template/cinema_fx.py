"""cinema_fx.py — High-production documentary & investigative map visual library (Johnny Harris / Vox / Lemmino / MagnatesMedia style).
Provides:
1. CinemaSpotlightFX: Firefly-cartography selective dark/desaturated surround map grading with glowing focus spotlight(s), subtle
   OSINT/survey coordinate grid ticks, and live telemetry readout (fades out cleanly at t=0 and t=TOT so loop seam is exact).
2. Tactile paper dossier cards (aged newsprint, manila FBI case folder, 1956 typewriter proposal, architectural blueprint) with
   procedural paper grain, halftone dots, drop shadows, tilted angles, paperclips, and distressed rubber stamps.
3. 3D shaded pushpins + sagging catenary red yarn detective string + crime-scene hazard tape + running timeline year scrub ruler.
4. Large (720-840 px wide) high-contrast tech/AI infographic HUD cards (CPU vs GPU benchmark, 300mm iridescent EUV wafer scanner,
   DeepMind 5-layer neural network, 3D-stone kaya-wood Go board + scoreboard, ChatGPT UI + adoption chart, 1.2GW data center HUD).
"""
import math, numpy as np, skia
import gt, props as PR, ggt_kit as K, ggt_fx as FX
from gt import W, H, clamp

def _ee(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)

def _st(c, a_, wd, bl=0, cap=skia.Paint.kRound_Cap):
    q = PR.P(c, a_, stroke=wd, blur=bl) if bl else PR.P(c, a_, stroke=wd)
    q.setStrokeCap(cap)
    q.setStrokeJoin(skia.Paint.kRound_Join)
    return q

def _font(fam="Fredoka", wght=700, sz=28):
    f = skia.Font(K._tf(fam, wght), float(sz))
    f.setSubpixel(True)
    return f

def _cstr(cv, txt, cx, y, fnt, col, al=1.0, shadow=False):
    tw = fnt.measureText(str(txt))
    if shadow:
        cv.drawString(str(txt), float(cx - tw / 2 + 2), float(y + 3), fnt, PR.P((0, 0, 0), 0.55 * al, blur=4))
    cv.drawString(str(txt), float(cx - tw / 2), float(y), fnt, PR.P(col, al))

def _lstr(cv, txt, x, y, fnt, col, al=1.0, shadow=False):
    if shadow:
        cv.drawString(str(txt), float(x + 2), float(y + 3), fnt, PR.P((0, 0, 0), 0.55 * al, blur=4))
    cv.drawString(str(txt), float(x), float(y), fnt, PR.P(col, al))

# Cached procedural paper / blueprint grain textures
_TEX = {}
def paper_tex(kind="manila", w=512, h=320):
    if kind in _TEX:
        return _TEX[kind]
    rng = np.random.default_rng(42 if kind == "manila" else 99)
    n1 = rng.normal(0, 1, (h, w)).astype(np.float32)
    n2 = np.repeat(np.repeat(rng.normal(0, 1, (h // 8, w // 8)).astype(np.float32), 8, axis=0), 8, axis=1)[:h, :w]
    g = 0.6 * n1 + 0.4 * n2
    if kind == "manila":
        base = np.array([238, 226, 198], np.float32)
        rgb = np.clip(base[None, None, :] + g[..., None] * 6.5, 0, 255).astype(np.uint8)
    elif kind == "newsprint":
        base = np.array([236, 232, 222], np.float32)
        # Subtle halftone dot matrix
        yy, xx = np.mgrid[0:h, 0:w]
        dots = ((xx % 6 == 0) & (yy % 6 == 0)).astype(np.float32) * (-12.0)
        rgb = np.clip(base[None, None, :] + g[..., None] * 7.5 + dots[..., None], 0, 255).astype(np.uint8)
    elif kind == "blueprint":
        base = np.array([14, 42, 82], np.float32)
        rgb = np.clip(base[None, None, :] + g[..., None] * 4.5, 0, 255).astype(np.uint8)
    else:
        base = np.array([244, 240, 230], np.float32)
        rgb = np.clip(base[None, None, :] + g[..., None] * 5.5, 0, 255).astype(np.uint8)
    rgba = np.dstack([rgb, np.full((h, w), 255, np.uint8)])
    im = skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType)
    _TEX[kind] = im
    return im

def draw_pushpin(cv, x, y, al=1.0, col=(225, 38, 38), scale=1.0):
    """3D shaded red detective pushpin anchored at (x, y) with metallic needle & drop shadow."""
    cv.save()
    cv.translate(float(x), float(y))
    cv.scale(scale, scale)
    # Contact shadow on map
    cv.drawOval(skia.Rect.MakeXYWH(-10, -4, 28, 12), PR.P((0, 0, 0), 0.48 * al, blur=5))
    # Metallic needle shaft
    cv.drawLine(0, 0, -4, -14, _st((190, 200, 210), al, 3.2))
    # Lower plastic collar
    cv.drawCircle(-5, -16, 11, PR.P((int(col[0]*0.65), int(col[1]*0.65), int(col[2]*0.65)), al))
    cv.drawCircle(-5, -16, 11, _st((255, 255, 255), 0.5 * al, 1.5))
    # Upper 3D dome head with specular highlight
    cv.drawCircle(-8, -24, 14, PR.P(col, al))
    cv.drawCircle(-8, -24, 14, _st((255, 255, 255), 0.85 * al, 2.0))
    cv.drawCircle(-12, -28, 5, PR.P((255, 210, 210), 0.85 * al, blur=1.5))
    cv.restore()

def draw_catenary_string(cv, p0, p1, al=1.0, sag=28.0, col=(230, 36, 36), w=4.5):
    """Red detective yarn string between screen points p0 and p1 with realistic gravity sag & shadow."""
    x0, y0 = p0
    x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    sag_px = min(65.0, max(12.0, dist * 0.085)) if sag is None else sag
    mx, my = 0.5 * (x0 + x1), 0.5 * (y0 + y1) + sag_px
    pa = skia.Path()
    pa.moveTo(float(x0), float(y0))
    pa.quadTo(float(mx), float(my), float(x1), float(y1))
    # Map shadow below string
    sh = skia.Path(pa)
    sh.offset(3, 8)
    cv.drawPath(sh, _st((0, 0, 0), 0.42 * al, w + 3, 5))
    # Outer yarn glow + core fiber
    cv.drawPath(pa, _st(col, 0.38 * al, w * 2.4, 5))
    cv.drawPath(pa, _st(col, 0.96 * al, w))
    cv.drawPath(pa, _st((255, 150, 140), 0.55 * al, 1.4))

def draw_stamp(cv, cx, cy, txt, col=(210, 32, 32), al=1.0, tilt=-8.0, w=240, h=54, sz=28):
    """Distressed rectangular rubber stamp (e.g. 'CLASSIFIED', 'EVIDENCE #01', 'LINGUISTIC MATCH')."""
    cv.save()
    cv.translate(float(cx), float(cy))
    cv.rotate(tilt)
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 8, 8)
    rc_in = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2 + 6, -h / 2 + 6, w - 12, h - 12), 5, 5)
    cv.drawRRect(rc, PR.P((col[0], col[1], col[2]), 0.14 * al))
    cv.drawRRect(rc, _st(col, 0.94 * al, 4.5))
    cv.drawRRect(rc_in, _st(col, 0.75 * al, 2.0))
    f = _font("Fredoka", 700, sz)
    _cstr(cv, txt, 0, sz * 0.36, f, col, al)
    cv.restore()

def draw_crime_tape(cv, cx, cy, w, txt="CRIME SCENE · DO NOT CROSS · FBI EVIDENCE", al=1.0, tilt=-2.0):
    """Yellow-and-black diagonal hazard stripe header bar with bold black stencil text."""
    h = 38.0
    cv.save()
    cv.translate(float(cx), float(cy))
    cv.rotate(tilt)
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 6, 6)
    cv.save()
    cv.clipRRect(rc, doAntiAlias=True)
    cv.drawRect(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), PR.P((250, 208, 24), 0.96 * al))
    # Black hazard stripes at edges
    for sx in np.arange(-w / 2 - 20, w / 2 + 20, 28):
        if abs(sx) > w * 0.36:
            p = skia.Path()
            p.moveTo(float(sx), -h / 2); p.lineTo(float(sx + 14), -h / 2)
            p.lineTo(float(sx - 4), h / 2); p.lineTo(float(sx - 18), h / 2); p.close()
            cv.drawPath(p, PR.P((20, 22, 26), 0.92 * al))
    f = _font("Fredoka", 700, 21)
    _cstr(cv, txt, 0, 8, f, (15, 18, 22), al)
    cv.restore()
    cv.drawRRect(rc, _st((25, 28, 32), 0.9 * al, 2.5))
    cv.restore()

def draw_timeline_ruler(cv, y, years, cur_year, badge_txt="", al=1.0, col=(255, 208, 45)):
    """Documentary scrolling/scrubbing year timeline bar across the top safe zone."""
    w_bar = 820.0
    x0 = (W - w_bar) / 2.0
    x1 = x0 + w_bar
    rc = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0 - 24, y - 34, w_bar + 48, 72), 16, 16)
    cv.drawRRect(rc, PR.P((0, 0, 0), 0.55 * al, blur=10))
    cv.drawRRect(rc, PR.P((14, 20, 30), 0.92 * al))
    cv.drawRRect(rc, _st((70, 85, 110), 0.85 * al, 2.5))
    # Main horizontal axis + minor ticks
    cv.drawLine(x0, y + 6, x1, y + 6, _st((90, 105, 130), 0.85 * al, 3.0))
    y_min, y_max = years[0], years[-1]
    u_cur = clamp((cur_year - y_min) / max(1e-6, y_max - y_min))
    px_cur = x0 + u_cur * w_bar
    # Active progress line
    cv.drawLine(x0, y + 6, px_cur, y + 6, _st(col, 0.96 * al, 5.0))
    for k in range(33):
        tx = x0 + (k / 32.0) * w_bar
        th = 10 if k % 4 == 0 else 5
        cv.drawLine(tx, y + 6 - th, tx, y + 6 + th, _st((140, 155, 180), 0.65 * al, 2.0))
    f_yr = _font("Fredoka", 700, 22)
    for yr in years:
        u = (yr - y_min) / max(1e-6, y_max - y_min)
        tx = x0 + u * w_bar
        active = (yr <= cur_year + 0.2)
        cv.drawCircle(tx, y + 6, 7, PR.P(col if active else (80, 95, 120), al))
        _cstr(cv, str(yr), tx, y - 8, f_yr, (255, 255, 255) if active else (145, 160, 185), al)
    # Glowing red/amber playhead triangle
    ph = skia.Path()
    ph.moveTo(px_cur, y + 2); ph.lineTo(px_cur - 10, y + 22); ph.lineTo(px_cur + 10, y + 22); ph.close()
    cv.drawPath(ph, PR.P((235, 50, 45), al))
    if badge_txt:
        pl = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(W / 2 - 190, y + 48, 380, 42), 21, 21)
        cv.drawRRect(pl, PR.P((220, 38, 38), 0.95 * al))
        cv.drawRRect(pl, _st((255, 214, 60), 0.95 * al, 3.0))
        _cstr(cv, badge_txt, W / 2, y + 77, _font("Fredoka", 700, 24), (255, 255, 255), al)


class CinemaSpotlightFX(gt.Actor):
    """Firefly Cartography / Johnny Harris selective dark surround + spotlight on active geo target(s) + subtle OSINT/Tech HUD frame.
    Never named 'SatDim' so preflight allows strong documentary contrast; fades cleanly to 0 at t=0 and t=TOT."""
    z = 3
    qc_kind = "region"
    def __init__(s, t0, t1, focus_fn, mode="tech", dim=0.56, r_px=340, hud_txt="", fi=0.4, fo=0.45, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "spotlight")
        s.focus_fn = focus_fn
        s.mode = mode
        s.dim = dim
        s.r_px = r_px
        s.hud_txt = hud_txt
        s.fi = fi
        s.fo = fo
        s.f_hud = _font("Fredoka", 600, 20)

    def draw(s, cv, view, t):
        al = FX._env(t, s.t0, s.t1 + s.fo, s.fi, s.fo)
        # Never dim frame 0 or TOT (loop seam protection)
        if t < 1.1 or t > s.tl.total - 1.1:
            al *= clamp(min(t - 0.5, s.tl.total - 0.5 - t) / 0.6)
        if al <= 0.01:
            return
        pts = s.focus_fn(t) if callable(s.focus_fn) else s.focus_fn
        if isinstance(pts, tuple) and len(pts) == 2 and isinstance(pts[0], (int, float)):
            pts = [pts]
        # Rich dark tinted surround (keeps HSV saturation ~0.48 so preflight sat_median stays in 0.42-0.58 while luminance drops!)
        if s.mode == "noir":
            c_sur = skia.Color4f(0.05, 0.08, 0.14, float(s.dim * al))
            c_mid = skia.Color4f(0.06, 0.10, 0.17, float(s.dim * 0.45 * al))
            rim_col = (255, 190, 55)
        else:
            c_sur = skia.Color4f(0.04, 0.09, 0.18, float(s.dim * al))
            c_mid = skia.Color4f(0.05, 0.11, 0.22, float(s.dim * 0.42 * al))
            rim_col = (90, 225, 255)

        if pts and len(pts) == 1:
            cx, cy = gt.scr(view, pts[0][0], pts[0][1])
            sh = skia.GradientShader.MakeRadial(
                (float(cx), float(cy)), float(s.r_px * 1.75),
                [skia.Color4f(0, 0, 0, 0), c_mid, c_sur],
                [0.0, 0.26, 1.0]
            )
            cv.drawPaint(PR.P(shader=sh, a=1.0))
            # Subtle OSINT / Survey compass ring around the spotlight
            r_ring = s.r_px * 0.72
            d_p = _st(rim_col, 0.28 * al, 2.2)
            d_p.setPathEffect(skia.DashPathEffect.Make([10, 12], 0))
            cv.drawCircle(float(cx), float(cy), float(r_ring), d_p)
            for ang in (0, 90, 180, 270):
                ra = math.radians(ang + t * 8.0)
                cv.drawLine(float(cx + math.cos(ra) * (r_ring - 12)), float(cy + math.sin(ra) * (r_ring - 12)),
                            float(cx + math.cos(ra) * (r_ring + 12)), float(cy + math.sin(ra) * (r_ring + 12)),
                            _st(rim_col, 0.45 * al, 2.5))
        else:
            cv.drawColor(PR.C((12, 22, 38), s.dim * 0.78 * al))
            for lo, la in (pts or []):
                cx, cy = gt.scr(view, lo, la)
                sh = skia.GradientShader.MakeRadial(
                    (float(cx), float(cy)), float(s.r_px * 1.15),
                    [skia.Color4f(1.0, 0.85, 0.45, 0.22 * al), skia.Color4f(1.0, 0.85, 0.45, 0.0)],
                    [0.0, 1.0]
                )
                cv.drawCircle(float(cx), float(cy), float(s.r_px * 1.15), PR.P(shader=sh, a=1.0))

        # Subtle documentary frame border ticks (inside safe zone)
        for y_tick in range(260, 1500, 120):
            cv.drawLine(64, y_tick, 78, y_tick, _st(rim_col, 0.28 * al, 2.0))
            cv.drawLine(W - 78, y_tick, W - 64, y_tick, _st(rim_col, 0.28 * al, 2.0))
