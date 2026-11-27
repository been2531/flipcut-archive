"""Heatmap Engine — population / risk density from point or grid data.
Playlist fit: Human Map, Planet Under Pressure.

Demo data: Natural Earth 10m populated places POP_MAX (public domain).
The engine also accepts a regular grid (GHSL CC BY 4.0 or WorldPop CC BY 4.0).
No values are invented.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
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
    from .style import is_copy
    data = load_json('heatmap_points.json')
    pts = [{'lon':p['lon'], 'lat':p['lat'], 'value':p['pop_max'], 'name':p['name']}
           for p in data['egypt'] if p.get('pop_max',0) > 0]
    labels = labels or ['Cairo', 'Alexandria']
    e = Heatmap(pts, a=a, b=b, labels=labels, host=host)
    # Stage A: outline-only country (ref4 mute_4.0 does not fill Japan red).
    # Stage B: light house crimson on the real Egypt admin-0 polygon.
    e['rings'] = boundary.country_rings('Egypt')
    e['mute'] = True
    e['region_fill'] = not is_copy()
    e['fill_col'] = (163, 0, 2)
    e['fill_alpha'] = 0.32
    named = {str(p.get('name','')).lower(): p for p in pts}
    cairo = named.get('cairo') or (pts[0] if pts else None)
    alex = named.get('alexandria')
    blasts = []
    if cairo:
        e['hero'] = {'lon': cairo['lon'], 'lat': cairo['lat'], 'name': cairo.get('name','Cairo'),
                     'value': cairo.get('value')}
        blasts.append(e['hero'])
    if alex:
        blasts.append({'lon': alex['lon'], 'lat': alex['lat'], 'name': alex.get('name','Alexandria'),
                       'value': alex.get('value')})
    e['blasts'] = blasts
    # TargetRings are staged by the demo AFTER the dive (f_0055 moment), not on the fire beat.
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


def _rings_mask(view, rings, size=(W, H), blur=1.4):
    """Land mask of the subject's own polygons, in screen space.

    A density/blast layer is about *the country*, so the sea beside the coast
    must stay clear — the same rule as the point splat's ocean clip, applied to
    the region fills and blast blooms (the −1.0 defect was Alexandria's bloom
    painting the Mediterranean: mean ocean alpha 21.2).
    """
    m = Image.new('L', size, 0)
    d = ImageDraw.Draw(m)
    for r in rings or []:
        pts = []
        for p in r:
            try:
                pts.append(tuple(view(float(p[0]), float(p[1]))))
            except Exception:
                continue
        if len(pts) >= 3:
            d.polygon(pts, fill=255)
    if blur:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    return m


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
                            alpha=float(e.get('fill_alpha') or 0.32) * al, outline=5)
    elif rings and e.get('mute'):
        # copy stage: country reads from the glowing white outline alone (ref4 f_0025)
        boundary._glow_outline(fr, view, rings, alpha=al, width=5)

    # Photographic blast (layered bloom + smoke + embers). Measured mute_4.0 cores ~98-100 px.
    # Draw the hero last so a neighbour's smoke veil cannot wash out its core.
    blasts = list(e.get('blasts') or [])
    if e.get('hero') and not blasts:
        blasts = [e['hero']]
    hero = e.get('hero') or {}
    def _is_hero(c):
        return (abs(float(c.get('lon', 0)) - float(hero.get('lon') or 0)) < 1e-6
                and abs(float(c.get('lat', 0)) - float(hero.get('lat') or 0)) < 1e-6) if hero else False
    ordered = [c for c in blasts if not _is_hero(c)] + [c for c in blasts if _is_hero(c)]
    # Blasts/heat are clipped to the subject's land polygons when the element is
    # a regional heat (rings known). They are drawn into their own layer so the
    # bloom cannot leak onto the sea beside the coast.
    clip = bool(e.get('clip_rings', True)) and bool(rings) and bool(e.get('region_fill') or e.get('mute'))
    target = Image.new('RGBA', fr.size, (0, 0, 0, 0)) if clip else fr
    # Keep plates from overlapping at country scale: shrink r so 2.2*r <= 0.90*min neighbour distance.
    xy = []
    for city in ordered:
        try:
            xy.append(view(city['lon'], city['lat']))
        except Exception:
            xy.append((None, None))
    for i, city in enumerate(ordered):
        x, y = xy[i]
        r = 130
        if x is not None:
            dists = [math.hypot(x - ox, y - oy) for j, (ox, oy) in enumerate(xy)
                     if j != i and ox is not None]
            if dists:
                gap = min(dists)
                r = max(52, min(r, int(gap * 0.78 / 2.2)))
        extras.draw_explosion(target, view, dict(
            kind=extras.KIND_EXPLOSION, lon=city['lon'], lat=city['lat'],
            a=e['a'] + 0.35, b=e['b'], r=r, txt='blast'), t)
    if clip:
        land = _rings_mask(view, rings, size=fr.size)
        target.putalpha(ImageChops.multiply(target.getchannel('A'), land))
        fr.alpha_composite(target)

    if not rings and not e.get('mute') and not e.get('region_fill'):
        _draw_points(fr, view, e, t, al)

    from .style import is_copy
    want = {s.lower() for s in (e.get('labels') or [])}
    label_at = float(e.get('label_at') or (e['a'] + 0.80))
    for i, city in enumerate(blasts):
        nm = city.get('name') or ''
        if want and nm.lower() not in want:
            continue
        if t < label_at:
            continue
        x, y = view(city['lon'], city['lat'])
        if not (80 <= x <= W - 80 and 220 <= y <= 1480):
            continue
        val = int(city.get('value') or 0)
        if is_copy() or i > 0 or val < 1_000_000:
            tag, fig = nm, False
        else:
            tag, fig = f"{nm}  {val/1_000_000:.1f}M", True
        labels.propose(tag, x, y + 52, col=WHITE, size=40, stroke=2,
                       kind='city', priority=900 - i, ax=x, ay=y, figure=fig)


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
