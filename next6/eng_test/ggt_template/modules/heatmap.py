"""Heatmap Engine — population / risk density from point or grid data.
Playlist fit: Human Map, Planet Under Pressure.

Demo data: Natural Earth 10m populated places POP_MAX (public domain).
The engine also accepts a regular grid (GHSL CC BY 4.0 or WorldPop CC BY 4.0).
No values are invented.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image
from .core import (WHITE, W, H, env, paste, text_sprite, load_json, soft_disc, AMBER,
                   great_circle)
from .searoute import is_ocean, screen_ocean_mask
from . import labels
from . import boundary
from . import extras

KIND = 'factory_heatmap'

# warm house ramp: transparent → gold → amber → red (not neon rainbow)
RAMP = np.array([
    [0, 0, 0, 0],
    [255, 90, 70, 70],
    [255, 60, 50, 150],
    [230, 30, 50, 210],
    [170, 10, 40, 235],
], dtype=np.float32)

def Heatmap(points=None, grid=None, a=0, b=10, value_key='value',
            labels=None, host=None, strength=1.0, txt='heatmap'):
    """points: [{lon,lat,value,name?}]; grid: {bbox:[w,s,e,n], width, height, values[row-major]}."""
    e = dict(kind=KIND, points=list(points or []), grid=grid, a=a, b=b,
             value_key=value_key, labels=list(labels or []),
             strength=strength, txt=txt, layer='under')
    if points:
        e['pts'] = [(p['lon'], p['lat']) for p in points]
    return _emit(e, host)

def from_ne_egypt(a, b, labels=None, host=None):
    data = load_json('heatmap_points.json')
    pts = [{'lon':p['lon'], 'lat':p['lat'], 'value':p['pop_max'], 'name':p['name']}
           for p in data['egypt'] if p.get('pop_max',0) > 0]
    labels = labels or ['Cairo']
    e = Heatmap(pts, a=a, b=b, labels=labels, host=host)
    e['region_fill'] = True
    e['rings'] = boundary.nile_subject_rings()
    e['mute'] = True
    e['fill_col'] = (163, 0, 2)   # #A30002 sampled from ref4 fill
    e['fill_alpha'] = 0.72
    # Cairo for rings + post-land label
    cairo = next((p for p in pts if str(p.get('name','')).lower() == 'cairo'), pts[0] if pts else None)
    if cairo:
        e['hero'] = {'lon': cairo['lon'], 'lat': cairo['lat'], 'name': cairo.get('name','Cairo'),
                     'value': cairo.get('value')}
        extras.TargetRings(cairo['lon'], cairo['lat'], a=a + 1.15, b=b,
                           n=3, outer_px=360, stroke=8, host=host)
    return e

def from_grid(grid, a, b, labels=None):
    """grid values must come from a licensed raster (GHSL / WorldPop)."""
    return Heatmap(grid=grid, a=a, b=b, labels=labels or [])

def _emit(e, host):
    if host is not None:
        host.append(e); return e
    try:
        import anim
        return anim._add(**e)
    except Exception:
        return e

def _colorize(acc):
    m = acc.max()
    if m <= 1e-6:
        return np.zeros(acc.shape+(4,), np.uint8)
    x = np.clip(acc/m, 0, 1)
    # slightly contrast
    # keep secondary corridors (Nile) visible next to a hot capital
    x = x ** 0.55
    n = len(RAMP)-1
    f = x*n
    i0 = np.floor(f).astype(np.int32)
    i1 = np.clip(i0+1, 0, n)
    t = (f-i0)[...,None]
    c = RAMP[i0]*(1-t) + RAMP[i1]*t
    return np.clip(c, 0, 255).astype(np.uint8)


def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.50, 0.25)
    if al <= 0:
        return
    rings = e.get('rings')
    if e.get('region_fill') and not rings:
        rings = boundary.nile_subject_rings()
        e['rings'] = rings
    if e.get('mute') and rings:
        boundary.mute_outside(fr, view, rings, desat=e.get("desat", 0.90), dim=e.get("dim", 0.48), alpha=al, outline=4)
    if e.get('region_fill') and rings:
        col = e.get('fill_col') or (163, 0, 2)
        boundary.fill_rings(fr, view, rings, col,
                            alpha=float(e.get('fill_alpha') or 0.72) * al, outline=4)
        # fire-orange bloom at the hero city (ref4 f_0025 #E27B2B)
        hero = e.get('hero')
        if hero:
            hx, hy = view(hero['lon'], hero['lat'])
            bloom = soft_disc(70, (226, 123, 43), (255, 140, 40), ring_w=0)
            paste(fr, bloom, hx, hy, al * 0.55, 1.0)
    else:
        _draw_points(fr, view, e, t, al)

    hero = e.get('hero')
    want = {s.lower() for s in (e.get('labels') or [])}
    label_at = float(e.get('label_at') or (e['a'] + 1.50))  # rings + 0.35 s
    if t >= label_at and hero and (not want or str(hero.get('name','')).lower() in want
                                   or 'cairo' in want):
        x, y = view(hero['lon'], hero['lat'])
        if 80 <= x <= W - 80 and 220 <= y <= 1480:
            val = int(hero.get('value') or 0)
            nm = hero.get('name') or 'Cairo'
            tag = f"{nm}  {val/1_000_000:.1f}M" if val >= 1_000_000 else nm
            labels.propose(tag, x, y + 36, col=WHITE, size=36, stroke=6,
                           kind='city', priority=900, ax=x, ay=y, figure=val >= 1_000_000)


def _draw_points(fr, view, e, t, al):
    """Fallback point splat for generic (non-region) heatmaps."""
    grow = env(t, e['a'], e['b'], 1.6, 0.25)[0]
    scale = 0.5
    hw, hh = W // 2, H // 2
    acc = np.zeros((hh, hw), np.float32)
    for pt in e.get('points') or []:
        try:
            x, y = view(pt['lon'], pt['lat'])
        except Exception:
            continue
        val = float(pt.get(e.get('value_key') or 'value') or pt.get('value') or 0)
        if val <= 0:
            continue
        r = max(5.0, min(62.0, 10.0 * math.sqrt(val / 1_000_000.0) * (1.6 * grow)))
        _splat(acc, x * scale, y * scale, r * scale, val)
    try:
        ocean = screen_ocean_mask(view, scale=scale)
        if ocean.shape == acc.shape:
            acc = acc.copy(); acc[ocean] = 0
    except Exception:
        pass
    from PIL import Image
    rgba = _colorize(acc)
    im = Image.fromarray(rgba, 'RGBA').resize((W, H), Image.BILINEAR)
    if al < 0.999:
        im.putalpha(im.getchannel('A').point(lambda v: int(v * al)))
    fr.alpha_composite(im)


def _splat(acc, x, y, r, weight):
    h, w = acc.shape
    ix, iy = int(x), int(y)
    rr = int(math.ceil(r * 3))
    x0, x1 = max(0, ix - rr), min(w, ix + rr + 1)
    y0, y1 = max(0, iy - rr), min(h, iy + rr + 1)
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    d2 = (xx - x) ** 2 + (yy - y) ** 2
    sig2 = (r * 0.85) ** 2 + 1e-6
    acc[y0:y1, x0:x1] += weight * np.exp(-d2 / (2 * sig2))
