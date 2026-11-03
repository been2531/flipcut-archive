"""fc_cross_section — animated terrain / water-depth cross-section panel (Baikal-style direction module)."""
import math
import numpy as np
import skia
from fc_constants import W, H, clamp
import ggt_sprites as GS
import ggt_cinema_skills as CS
import fc_actors as FA
from fc_geo import sc as _sc, screen_path
from fc_panel_util import draw_panel, panel_rect, make_label, pill_labels, register_extra_labels

_PROF = {}


def _profile_texture(profile, water_depth_m, pw, ph, land=(92, 168, 98), water=(35, 110, 190)):
    """Raster elevation profile; profile = [(dist_km, elev_m), ...].  DEM numbers may come from spec (Copernicus GLO-30 / SRTM PD)."""
    key = (tuple(profile), water_depth_m, pw, ph)
    if key in _PROF:
        return _PROF[key]
    pts = sorted(profile, key=lambda p: p[0])
    xs = np.array([p[0] for p in pts], np.float32)
    ys = np.array([p[1] for p in pts], np.float32)
    xmin, xmax = xs[0], xs[-1]
    ymax0 = float(ys.max())
    ymin = min(float(water_depth_m) * -1.0, float(ys.min()) - 50.0)
    ymax = ymax0 + max(80.0, 0.08 * (ymax0 - ymin))
    grid = np.zeros((ph, pw, 4), np.uint8)
    xx = np.linspace(xmin, xmax, pw, dtype=np.float32)
    yy_i = np.linspace(ymax, ymin, ph, dtype=np.float32)
    elev = np.interp(xx, xs, ys)
    for j, yv in enumerate(yy_i):
        for i, ev in enumerate(elev):
            if yv > ev:
                c = land if ev >= 0 else water
                grid[j, i, 0:3] = c
                grid[j, i, 3] = 255
            elif yv > -water_depth_m:
                t = clamp((yv + water_depth_m) / max(water_depth_m, 1e-3), 0, 1)
                grid[j, i, 0] = int(water[0] * (0.6 + 0.4 * t))
                grid[j, i, 1] = int(water[1] * (0.6 + 0.4 * t))
                grid[j, i, 2] = int(water[2] * (0.7 + 0.3 * t))
                grid[j, i, 3] = 255
    im = skia.Image.fromarray(np.ascontiguousarray(grid), colorType=skia.kRGBA_8888_ColorType)
    _PROF[key] = im
    return im


class CrossSectionFX(FA.FCActor):
    """Screen panel: elevation profile + depth labels; slides in from a map anchor line.
      profile [(dist_km, elev_m), ...], water_depth_m, map_line [(lon,lat)..], slide_dur=0.85, side='right'."""
    z = 36
    layer = "screen"
    phenomenon = True

    def __init__(s, t0, t1, profile, water_depth_m=800.0, map_line=None, slide_dur=0.85, side="right", depth_labels=None, **kw):
        kw.setdefault("fi", 0.2)
        kw.setdefault("fo", 0.22)
        kw.setdefault("bob", (3.0, 2.5))
        super().__init__(t0, t1, **kw)
        s.profile = [tuple(p) for p in profile]
        s.water_depth_m = float(water_depth_m)
        s.map_line = list(map_line or [])
        s.slide_dur = float(slide_dur)
        s.side = side
        s.depth_labels = depth_labels or []
        rect = panel_rect(side=side)
        extras = []
        for dl in s.depth_labels:
            extras.append(make_label(dl.get("text", ""), rect[0] + 24, rect[1] + 40 + 44 * len(extras), size=dl.get("size", 36), delay=dl.get("delay", 0.15)))
        if s.label:
            extras.append(dict(s.label))
        register_extra_labels(s, extras)

    def draw(s, cv, view, t):
        al = s.env(t)
        if not al:
            return
        dt = t - s.t0
        bob = s.bobv(dt)
        u = clamp(dt / s.slide_dur, 0.0, 1.0)
        rect = draw_panel(cv, panel_rect(side=s.side), al, slide_u=u, side=s.side)
        pw, ph = int(rect.width()), int(rect.height())
        tex = _profile_texture(s.profile, s.water_depth_m, max(8, pw - 48), max(8, ph - 72))
        inner = skia.Rect(rect.left() + 24, rect.top() + 56, rect.right() - 24, rect.bottom() - 16)
        cv.drawImageRect(tex, inner, skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=al))
        if s.map_line and u > 0.05:
            pa = screen_path(view, s.map_line)
            grow = GS._ee(u)
            pm = skia.PathMeasure(pa, False)
            L = pm.getLength()
            if L > 20:
                sub = skia.Path()
                pm.getSegment(0, L * grow, sub, True)
                cv.drawPath(sub, CS._st((255, 214, 45), 0.85 * al, 5.0))
                end = pm.getPosTan(L * grow)
                if end:
                    pos, _ = end
                    FA.glow_dot(cv, float(pos.x()), float(pos.y()), 38.0, (255, 214, 45), al * 0.7)
        import fc_panel_util as _PU; _PU.draw_extra_labels(s, cv, dt, bob, al)
        FA.draw_label(cv, s.label, dt, bob, al, s.f_lab)
