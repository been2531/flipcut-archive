"""fc_same_scale_compare — overlay regions at identical true scale (km-accurate) with drag-in animation."""
import math
import numpy as np
import skia
from fc_constants import W, H, clamp
import ggt_sprites as GS
import ggt_cinema_skills as CS
import fc_actors as FA
from fc_geo import sc as _sc, dest, km as _km
from fc_panel_util import make_label, pill_labels, register_extra_labels

_BOX = {}


def _region_box_img(side_km, col=(255, 214, 45), n=128):
    key = (side_km, col, n)
    if key in _BOX:
        return _BOX[key]
    arr = np.zeros((n, n, 4), np.uint8)
    arr[..., 0:3] = col
    arr[..., 3] = 180
    edge = np.clip(np.minimum(np.arange(n), n - 1 - np.arange(n))[:, None] / 8.0, 0, 1)
    arr[..., 3] = (arr[..., 3] * np.minimum(edge, edge.T)).astype(np.uint8)
    im = skia.Image.fromarray(np.ascontiguousarray(arr), colorType=skia.kRGBA_8888_ColorType)
    _BOX[key] = im
    return im


class SameScaleCompareFX(FA.FCActor):
    """Stack 2-3 regions at equal km scale onto a familiar anchor.  regions=[{name, side_km, at:(lon,lat), col?, delay?}], anchor=(lon,lat)."""
    z = 35
    phenomenon = True

    def __init__(s, t0, t1, regions, anchor, drag_dur=0.9, **kw):
        kw.setdefault("fi", 0.2)
        kw.setdefault("fo", 0.22)
        kw.setdefault("bob", (4.0, 2.8))
        super().__init__(t0, t1, **kw)
        s.regions = list(regions)
        s.anchor = tuple(anchor)
        s.drag_dur = float(drag_dur)
        extras = [make_label(r.get("name", ""), 80, 120 + 46 * i, size=38, delay=r.get("delay", 0.12) + 0.2) for i, r in enumerate(s.regions)]
        km_lbl = make_label("Same scale · bar = 50 km", W // 2, H - 300, size=36, delay=0.35)
        register_extra_labels(s, extras + [km_lbl] + ([dict(s.label)] if s.label else []))

    def _side_px(s, view, side_km):
        lat = s.anchor[1]
        return side_km * view[2] / _km(1.0, lat) * W  # view[2]/km(1) = 1/frame_km; old code divided -> k^2 too big

    def draw(s, cv, view, t):
        al = s.env(t)
        if not al:
            return
        dt = t - s.t0
        bob = s.bobv(dt)
        ax, ay = _sc(view, s.anchor)
        for i, r in enumerate(s.regions):
            dly = r.get("delay", 0.15 * i)
            u = GS._ee(clamp((dt - dly) / s.drag_dur, 0.0, 1.0))
            if u <= 0.01:
                continue
            side_km = float(r.get("side_km", 100.0))
            px = s._side_px(view, side_km) * u
            ox, oy = _sc(view, r["at"])
            dx = (ax - ox) * (1.0 - u)
            dy = (ay - oy) * (1.0 - u)
            im = _region_box_img(side_km, tuple(r.get("col", (255, 214, 45))))
            cv.drawImageRect(im, skia.Rect.MakeXYWH(ox + dx - px / 2, oy + dy - px / 2, px, px),
                             skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=0.75 * al))
            FA.glow_dot(cv, ox + dx, oy + dy, px * 0.08, tuple(r.get("col", (255, 214, 45))), al * 0.5)
        ref_km = 50.0
        bar = s._side_px(view, ref_km)
        bx, by = ax + 40, ay + 60
        bar_im = _region_box_img(ref_km, (240, 240, 240))
        cv.drawImageRect(bar_im, skia.Rect.MakeXYWH(bx, by, bar, 8), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(Alphaf=0.9 * al))
        import fc_panel_util as _PU; _PU.draw_extra_labels(s, cv, dt, bob, al)
        FA.draw_label(cv, s.label, dt, bob, al, s.f_lab)
