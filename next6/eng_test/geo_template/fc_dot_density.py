"""fc_dot_density — proportional-dot map from CSV / GeoJSON with animated reveal + legend."""
import math
import numpy as np
import skia
from fc_constants import W, H, clamp
import fc_actors as FA
from fc_geo import sc as _sc
from fc_panel_util import make_label, register_extra_labels
from fc_dot_density_io import load_points


def dot_radius(value, scale, vmin, vmax):
    if vmax <= vmin:
        return scale
    u = (value - vmin) / (vmax - vmin)
    return scale * (0.35 + 0.65 * math.sqrt(max(0.0, u)))


class DotDensityFX(FA.FCActor):
    """Animated dot-density layer.  data=path, dot_scale_px=18, reveal_dur=1.4, legend=[{text,value?}]."""
    z = 34
    phenomenon = True

    def __init__(s, t0, t1, data, dot_scale_px=18.0, reveal_dur=1.4, legend=None, **kw):
        kw.setdefault("fi", 0.15)
        kw.setdefault("fo", 0.2)
        super().__init__(t0, t1, **kw)
        s.points = load_points(data)
        s.dot_scale_px = float(dot_scale_px)
        s.reveal_dur = float(reveal_dur)
        vals = [p["value"] for p in s.points] or [1.0]
        s.vmin, s.vmax = min(vals), max(vals)
        leg = legend or [{"text": "1 dot ≈ unit", "value": s.vmax}]
        extras = [make_label(L["text"], W // 2, H - 220 - 56 * i, size=36, delay=0.2 + 0.08 * i) for i, L in enumerate(leg)]
        register_extra_labels(s, extras + ([dict(s.label)] if s.label else []))

    def draw(s, cv, view, t):
        al = s.env(t)
        if not al:
            return
        dt = t - s.t0
        bob = s.bobv(dt)
        n = len(s.points)
        shown = int(clamp(dt / s.reveal_dur, 0.0, 1.0) * n)
        for i, p in enumerate(s.points[:shown]):
            x, y = _sc(view, (p["lon"], p["lat"]))
            r = dot_radius(p["value"], s.dot_scale_px, s.vmin, s.vmax)
            FA.glow_dot(cv, x, y, r, (255, 120, 70), al * 0.85)
        import fc_panel_util as _PU; _PU.draw_extra_labels(s, cv, dt, bob, al)
        FA.draw_label(cv, s.label, dt, bob, al, s.f_lab)
