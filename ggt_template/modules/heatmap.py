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
from .core import (WHITE, W, H, env, paste, text_sprite, load_json, soft_disc, AMBER)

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
    labels = labels or ['Cairo','Alexandria','Giza','Luxor','Aswan']
    return Heatmap(pts, a=a, b=b, labels=labels, host=host)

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
    x = x ** 0.75
    n = len(RAMP)-1
    f = x*n
    i0 = np.floor(f).astype(np.int32)
    i1 = np.clip(i0+1, 0, n)
    t = (f-i0)[...,None]
    c = RAMP[i0]*(1-t) + RAMP[i1]*t
    return np.clip(c, 0, 255).astype(np.uint8)

def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.4, 0.25)
    if al <= 0:
        return
    # grow-in
    grow = env(t, e['a'], e['b'], 1.6, 0.25)[0]
    scale = 0.5  # half-res splat
    hw, hh = W//2, H//2
    acc = np.zeros((hh, hw), np.float32)

    points = list(e.get('points') or [])
    # expand grid cells to points if provided (no invented values)
    g = e.get('grid')
    if g and g.get('values'):
        west, south, east, north = g['bbox']
        gw, gh = int(g['width']), int(g['height'])
        vals = g['values']
        for iy in range(gh):
            lat = north - (iy+0.5)*(north-south)/gh
            for ix in range(gw):
                v = vals[iy*gw+ix]
                if not v:
                    continue
                lon = west + (ix+0.5)*(east-west)/gw
                points.append({'lon': lon, 'lat': lat, 'value': float(v)})

    if not points:
        return

    # splat
    for p in points:
        try:
            x,y = view(p['lon'], p['lat'])
        except Exception:
            continue
        val = float(p.get(e.get('value_key') or 'value') or p.get('value') or 0)
        if val <= 0:
            continue
        if x < -80 or x > W+80 or y < -80 or y > H+80:
            continue
        # radius grows with sqrt(population) and shrinks a bit when zoomed out
        r = 10.0 * math.sqrt(val / 1_000_000.0) * (1.6*grow) * float(e.get('strength') or 1)
        r = max(5.0, min(62.0, r))
        _splat(acc, x*scale, y*scale, r*scale, val)

    rgba = _colorize(acc)
    im = Image.fromarray(rgba, 'RGBA').resize((W,H), Image.BILINEAR)
    if al < 0.999:
        im.putalpha(im.getchannel('A').point(lambda v: int(v*al)))
    fr.alpha_composite(im)

    # city labels for a short named list — parked on the point, no leaders
    want = {s.lower() for s in (e.get('labels') or [])}
    if want:
        for p in e.get('points') or []:
            nm = str(p.get('name') or '')
            nl=nm.lower()
            if nl not in want and not any(w in nl or nl.endswith(w) for w in want):
                continue
            x,y = view(p['lon'], p['lat'])
            if not (80 <= x <= W-80 and 220 <= y <= 1480):
                continue
            val = int(p.get('value') or 0)
            if val >= 1_000_000:
                tag = f"{nm}  {val/1_000_000:.1f}M"
            else:
                tag = f"{nm}  {val:,}"
            lab = text_sprite(tag, 34, WHITE, stroke=6)
            paste(fr, lab, x, y+28, al, 1.0)

def _splat(acc, x, y, r, weight):
    h, w = acc.shape
    ix, iy = int(x), int(y)
    rr = int(math.ceil(r*3))
    x0, x1 = max(0, ix-rr), min(w, ix+rr+1)
    y0, y1 = max(0, iy-rr), min(h, iy+rr+1)
    if x0>=x1 or y0>=y1:
        return
    yy, xx = np.ogrid[y0:y1, x0:x1]
    d2 = (xx-x)**2 + (yy-y)**2
    sig2 = (r*0.85)**2 + 1e-6
    acc[y0:y1, x0:x1] += weight * np.exp(-d2/(2*sig2))
