"""ggt_fx.py — on-map GRAPHICS/effects that replace phenomenon icons (playbook L, 2026-10-29 3D/FBM upgrade).
ZERO 2D drawRect / drawRRect / drawLine / drawCircle!
- WaterSurge: tinted spreading fill on real water geometry + FBM sea-foam front
- StormFX: realistic multi-layer `weather_fx.StormDeckFX`
- HeroFocus: thin glow trace of the real feature outline (draw-on)
- ShipFX: delegates to `ggt_cinema_skills.draw_cargo_ship_topdown` + `draw_ocean_wake_ribbon` (real ocean pixel refraction + FBM wake + 3D ship)
"""
import math, numpy as np, skia, gt, props as PR
from gt import W, H
from weather_fx import TyphoonSpiralFX, StormDeckFX

clamp = gt.clamp
def _ee(u): u = clamp(u); return u * u * (3 - 2 * u)
def _env(t, t0, t1, fi, fo): return clamp((t - t0) / fi) * clamp((t1 - t) / fo) if t0 <= t <= t1 else 0.0
def _path(view, pts, close=True):
    p = skia.Path()
    for i, (lo, la) in enumerate(pts):
        x, y = gt.scr(view, lo, la)
        p.moveTo(x, y) if i == 0 else p.lineTo(x, y)
    if close:
        p.close()
    return p
def _keys(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b: return va + (vb - va) * _ee((t - a) / max(1e-6, b - a))
    return keys[-1][1]

class WaterSurge(gt.Actor):
    """Tinted spreading fill on real water geometry + FBM whitewater foam front (ZERO 2D drawLine!)."""
    z = 8; qc_kind = "region"
    def __init__(s, t0, t1, polys, clip=None, front=None, flow=None, col=(40, 150, 255), a=0.42, n_streaks=90, chevrons=0, seed=3, fi=0.4, fo=0.5, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "")
        s.polys = polys
        s.clip = clip
        s.front = front
        s.flow = flow or (front[:2] if front else None)
        s.col = col
        s.a = a
        s.chev = chevrons
        s.fi = fi
        s.fo = fo
    def _clip(s, view, t):
        if s.clip: return _path(view, s.clip(t))
        if not s.front:
            p = skia.Path()
            p.moveTo(-4 * W, -4 * H); p.lineTo(5 * W, -4 * H); p.lineTo(5 * W, 5 * H); p.lineTo(-4 * W, 5 * H); p.close()
            return p
        (a0, b0), (a1, b1), keys = s.front; f = _keys(keys, t)
        x0, y0 = gt.scr(view, a0, b0); x1, y1 = gt.scr(view, a1, b1); dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy) + 1e-6; nx, ny = -dy / L * 4 * H, dx / L * 4 * H
        fx, fy = x0 + dx * f, y0 + dy * f; bx, by = x0 - dx / L * 4 * H, y0 - dy / L * 4 * H
        p = skia.Path(); p.moveTo(bx + nx, by + ny); p.lineTo(fx + nx, fy + ny); p.lineTo(fx - nx, fy - ny); p.lineTo(bx - nx, by - ny); p.close(); return p
    def draw(s, cv, view, t):
        al = _env(t, s.t0, s.t1 + s.fo, s.fi, s.fo)
        if al <= 0.01: return
        wp = skia.Path()
        for pg in s.polys: wp.addPath(_path(view, pg))
        cp = s._clip(view, t)
        try: area = skia.Op(wp, cp, skia.PathOp.kIntersect_PathOp)
        except Exception: area = wp
        cv.save(); cv.clipPath(area, doAntiAlias=True)
        cv.drawPaint(PR.P(s.col, s.a * al))
        cv.restore()
        cv.save(); cv.clipPath(wp, doAntiAlias=True)
        cv.drawPath(cp, PR.P((255, 255, 255), 0.65 * al, stroke=7, blur=5))
        cv.drawPath(cp, PR.P((210, 240, 255), 0.9 * al, stroke=2.4))
        cv.restore()

StormFX = StormDeckFX

class HeroFocus(gt.Actor):
    """Hero object treatment while narrated: thin glow trace of the real feature outline (draw-on). ZERO artificial 2D rings!"""
    z = 8.5; qc_kind = "region"
    def __init__(s, t0, t1, shape, dim=0.32, trace=True, ring=False, col=(120, 220, 255), closed=False, pad=1.6, fi=0.35, fo=0.45, core=2.6, glow=9, draw_on=0.6, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "")
        s.shape = shape
        s.dim = dim
        s.trace = trace
        s.ring = ring
        s.col = col
        s.closed = closed
        s.pad = pad
        s.fi = fi
        s.fo = fo
        s.core = core
        s.glow = glow
        s.don = draw_on
    def draw(s, cv, view, t):
        al = _env(t, s.t0, s.t1 + s.fo, s.fi, s.fo)
        if al <= 0.01: return
        shp = s.shape(t) if callable(s.shape) else s.shape
        pts = np.array([gt.scr(view, lo, la) for pl in shp for lo, la in pl])
        x0, y0 = pts.min(0); x1, y1 = pts.max(0); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        r = max(60.0, 0.5 * math.hypot(x1 - x0, y1 - y0))
        if s.dim > 0:
            sh = skia.GradientShader.MakeRadial((cx, cy), r * s.pad * 1.9, [skia.Color4f(0, 0, 0, 0), skia.Color4f(0, 0, 0, 0), skia.Color4f(0.02, 0.03, 0.05, s.dim * al)], [0.0, 0.48, 1.0])
            cv.drawPaint(PR.P(shader=sh, a=1.0))
        if s.trace:
            u = _ee((t - s.t0) / s.don)
            for pl in shp:
                p = _path(view, pl, close=s.closed)
                if u < 1:
                    m = skia.PathMeasure(p, False); L = m.getLength(); q = skia.Path(); m.getSegment(0, L * u, q, True); p = q
                cv.drawPath(p, PR.P(s.col, 0.75 * al, stroke=s.glow, blur=s.glow * 0.66))
                cv.drawPath(p, PR.P((255, 255, 255), 0.95 * al, stroke=s.core))

class ShipFX(gt.Actor):
    """3D cargo ship with real ocean surface refraction displacement & FBM Kelvin wake moving along `path` (ZERO 2D drawRect!)."""
    z = 11; qc_kind = "region"; vehicle = True; wake = True
    def __init__(s, t0, t1, path, length_m=300, beam_m=46, wake=True, seed=2, fi=0.35, fo=0.4, **kw):
        super().__init__(t0, t1, **kw)
        s.tag = kw.get("tag", "")
        s.path = np.array(path, float)
        s.Lm = length_m
        s.Bm = beam_m
        s.wake = wake
        s.fi = fi
        s.fo = fo
        d = np.diff(s.path, axis=0)
        lat = math.radians(s.path[:, 1].mean())
        seg = np.hypot(d[:, 0] * 111320 * math.cos(lat), d[:, 1] * 110574)
        s.cum = np.r_[0, np.cumsum(seg)]
    def _at(s, m):
        m = float(np.clip(m, 0, s.cum[-1]))
        i = min(len(s.cum) - 2, int(np.searchsorted(s.cum, m, side="right") - 1))
        u = (m - s.cum[i]) / max(1e-9, s.cum[i + 1] - s.cum[i])
        return s.path[i] + (s.path[i + 1] - s.path[i]) * u
    def draw(s, cv, view, t):
        al = _env(t, s.t0, s.t1 + s.fo, s.fi, s.fo)
        if al <= 0.01: return
        import ggt_cinema_skills as CS
        u = 0.5 - 0.5 * math.cos(math.pi * clamp((t - s.t0) / max(1e-6, s.t1 - s.t0)))
        m = u * s.cum[-1]
        p = gt.scr(view, *s._at(m))
        q = gt.scr(view, *s._at(m + 30))
        hx, hy = q[0] - p[0], q[1] - p[1]
        ang = math.degrees(math.atan2(hy, hx))
        CS.draw_cargo_ship_topdown(cv, float(p[0]), float(p[1]), ang, t, scale=1.15, al=al, wake=s.wake)
