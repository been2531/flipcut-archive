"""Harvest extras — rings, stamps, counts, medallions, kinetic, caliper, arrows.

Drawn by factory HANDLERS so demos do not depend on live anim constructors.
"""
from __future__ import annotations
import math
from PIL import Image, ImageDraw, ImageFilter
from .core import (W, H, WHITE, INK, RED, GOLD, AMBER, env, ease, ease_out, paste,
                   text_sprite, font, soft_disc, live_float, spring)

KIND_RINGS = 'factory_rings'
KIND_STAMP = 'factory_stamp'
KIND_COUNT = 'factory_count'
KIND_MEDAL = 'factory_medallion'
KIND_KINETIC = 'factory_kinetic'
KIND_CALIPER = 'factory_caliper'
KIND_ARROW = 'factory_arrow'

MONTHS = ['January','February','March','April','May','June',
          'July','August','September','October','November','December']


def format_date(val):
    """'1945-08-09' or year → title case date / year string."""
    if val is None:
        return ''
    s = str(val).strip()
    if len(s) >= 10 and s[4] == '-' and s[7] == '-':
        try:
            y, m, d = int(s[0:4]), int(s[5:7]), int(s[8:10])
            return f"{MONTHS[m-1]} {d}, {y}"
        except (ValueError, IndexError):
            return s
    return s


def _emit(e, host):
    if host is not None:
        host.append(e); return e
    try:
        import anim
        return anim._add(**e)
    except Exception:
        return e


def TargetRings(lon, lat, a, b, n=3, outer_px=280, stroke=5, col=None,
                spin_deg_s=20, expand=(20, 160), host=None, txt='rings'):
    e = dict(kind=KIND_RINGS, lon=float(lon), lat=float(lat), a=a, b=b,
             n=int(n), outer_px=int(outer_px), stroke=int(stroke),
             col=tuple(col or AMBER), spin=float(spin_deg_s),
             expand=tuple(expand), txt=txt, layer='over')
    return _emit(e, host)


def draw_rings(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.35, 0.20)
    if al <= 0:
        return
    x, y = view(e['lon'], e['lat'])
    if not (-80 <= x <= W + 80 and -80 <= y <= H + 80):
        return
    n = max(2, int(e.get('n') or 3))
    outer = float(e.get('outer_px') or 280)
    # keep outer diameter in the 240–320 band
    outer = max(240.0, min(320.0, outer))
    stroke = max(4, min(6, int(e.get('stroke') or 5)))
    col = e.get('col') or AMBER
    exp0, exp1 = e.get('expand') or (20, 160)
    grow = ease(min(1.0, max(0.0, (t - e['a']) / 0.55)))
    spin = float(e.get('spin') or 20) * (t - e['a'])
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    bob = live_float(t, amp=2.0, period=2.8, seed=3)
    cx, cy = x, y + bob
    for i in range(n):
        frac = (i + 1) / n
        r = (exp0 + (outer / 2 - exp0) * grow) * frac
        r = max(8.0, r)
        rgba = (int(col[0]), int(col[1]), int(col[2]), int((200 - 30 * i) * al))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=rgba, width=stroke)
        # reticle ticks on the outer ring
        if i == n - 1:
            for k in range(4):
                ang = math.radians(spin + k * 90)
                x0 = cx + (r - 14) * math.cos(ang)
                y0 = cy + (r - 14) * math.sin(ang)
                x1 = cx + (r + 10) * math.cos(ang)
                y1 = cy + (r + 10) * math.sin(ang)
                d.line([(x0, y0), (x1, y1)], fill=rgba, width=stroke)
    # inner glow disc
    glow = soft_disc(18 * grow, (255, 200, 80), col, ring_w=3)
    paste(fr, glow, cx, cy, al * 0.85, 1.0)
    fr.alpha_composite(ov)


def Stamp(a, b, x=None, y=None, lon=None, lat=None, d=180, host=None, txt='no'):
    e = dict(kind=KIND_STAMP, a=a, b=b, x=x, y=y, lon=lon, lat=lat,
             d=int(d), txt=txt, layer='top')
    return _emit(e, host)


def draw_stamp(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    u = min(1.0, max(0.0, (t - e['a']) / 0.40))
    sc = spring(u) if u < 1 else 1.0
    al = min(1.0, u * 2)
    if e.get('lon') is not None:
        x, y = view(e['lon'], e['lat'])
    else:
        x = e.get('x') if e.get('x') is not None else W / 2
        y = e.get('y') if e.get('y') is not None else H * 0.42
    y = y + live_float(t, amp=4.0, period=3.4, seed=1)
    D = max(160, min(200, int(e.get('d') or 180)))
    im = Image.new('RGBA', (D + 8, D + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    m = 4
    d.ellipse([m, m, D + m, D + m], outline=RED + (240,), width=14)
    # diagonal slash
    inset = 28
    d.line([(m + inset, m + inset), (m + D - inset, m + D - inset)],
           fill=RED + (240,), width=14)
    paste(fr, im, x, y, al, sc)


def CountGrid(a, b, n=24, cell=48, gap=10, col=None, origin=None, host=None, txt='count'):
    e = dict(kind=KIND_COUNT, a=a, b=b, n=int(n), cell=int(cell), gap=int(gap),
             col=tuple(col or GOLD), origin=origin or (W * 0.22, H * 0.38),
             txt=txt, layer='over')
    return _emit(e, host)


def _person(cell, col):
    im = Image.new('RGBA', (cell, cell), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    fill = col + (255,)
    # flat silhouette: head + body (never a 3D person)
    hr = max(4, int(cell * 0.16))
    cx = cell / 2
    d.ellipse([cx - hr, 4, cx + hr, 4 + 2 * hr], fill=fill)
    body = [cx, 4 + 2 * hr + 1,
            cx + cell * 0.28, cell - 6,
            cx - cell * 0.28, cell - 6]
    d.polygon(body, fill=fill)
    return im


def draw_count(fr, view, e, t):
    if t < e['a']:
        return
    n = max(12, int(e.get('n') or 24))
    cell = max(40, min(56, int(e.get('cell') or 48)))
    gap = int(e.get('gap') or 10)
    cols = int(math.ceil(math.sqrt(n * 0.75)))
    rows = int(math.ceil(n / cols))
    ox, oy = e.get('origin') or (W * 0.22, H * 0.38)
    stagger = 0.10
    spr = _person(cell, e.get('col') or GOLD)
    for i in range(n):
        t0 = e['a'] + (i // cols) * stagger
        if t < t0:
            continue
        u = min(1.0, (t - t0) / 0.30)
        sc = spring(u)
        al = min(1.0, u * 1.8)
        c, r = i % cols, i // cols
        x = ox + c * (cell + gap)
        y = oy + r * (cell + gap)
        if y + cell > 1500 or (x + cell > 990 and y > 880):
            continue
        paste(fr, spr, x, y, al, sc)


def Medallion(name, faction='japan', a=0, b=10, d=None, lon=None, lat=None,
              x=None, y=None, host=None, hero=False):
    dw = 0.34 * W if hero else 0.20 * W
    e = dict(kind=KIND_MEDAL, name=str(name), faction=faction, a=a, b=b,
             d=float(d or dw), lon=lon, lat=lat, x=x, y=y, hero=bool(hero),
             txt=name, layer='top')
    return _emit(e, host)


_FACTION_COL = {
    'japan': (200, 30, 30), 'red': (200, 30, 30),
    'ussr': (196, 186, 70), 'yellow': (196, 186, 70),
    'usa': (40, 80, 170), 'blue': (40, 80, 170),
}


def draw_medallion(fr, view, e, t):
    al, sc0 = env(t, e['a'], e['b'], 0.40, 0.20)
    if al <= 0:
        return
    u = min(1.0, max(0.0, (t - e['a']) / 0.40))
    sc = spring(u) * sc0
    if e.get('lon') is not None:
        x, y = view(e['lon'], e['lat'])
    else:
        x = e.get('x') if e.get('x') is not None else W * 0.32
        y = e.get('y') if e.get('y') is not None else H * 0.36
    y = y + live_float(t, amp=6.0, period=3.1, seed=hash(e.get('name') or '') % 9)
    D = int(e.get('d') or 0.20 * W)
    D = max(int(0.14 * W), min(int(0.40 * W), D))
    col = _FACTION_COL.get(e.get('faction') or 'japan', (200, 30, 30))
    im = Image.new('RGBA', (D + 8, D + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    m = 4
    d.ellipse([m, m, D + m, D + m], fill=col + (230,), outline=(180, 180, 180, 230), width=5)
    # greyscale bust placeholder (flat)
    br = int(D * 0.18)
    d.ellipse([m + D/2 - br, m + D*0.28 - br, m + D/2 + br, m + D*0.28 + br], fill=(230, 230, 230, 240))
    d.polygon([(m + D*0.22, m + D*0.82), (m + D*0.78, m + D*0.82),
               (m + D*0.68, m + D*0.48), (m + D*0.32, m + D*0.48)], fill=(210, 210, 210, 240))
    paste(fr, im, x, y, al, sc)
    # name pill overlapping lower rim ~35%
    pill = text_sprite(str(e.get('name') or ''), size=28, col=WHITE, stroke=5)
    paste(fr, pill, x, y + D * 0.32, al, 1.0)


def KineticTrail(text, a, b, anchor=None, fs=40, col=None, host=None):
    e = dict(kind=KIND_KINETIC, text=str(text), a=a, b=b,
             anchor=anchor or (W / 2, H * 0.58), fs=int(fs),
             col=tuple(col or GOLD), txt=text, layer='top', chrome=True)
    return _emit(e, host)


def draw_kinetic(fr, view, e, t):
    if t < e['a'] or t > e['b']:
        return
    words = [w for w in str(e.get('text') or '').split() if w]
    if not (3 <= len(words) <= 8):
        # still draw; QC will flag if out of band
        pass
    text = ' '.join(words)
    u = ease(min(1.0, max(0.0, (t - e['a']) / 0.55)))
    n = max(1, int(len(text) * u))
    shown = text[:n]
    if not shown:
        return
    fs = max(36, int(e.get('fs') or 40))
    spr = text_sprite(shown, size=fs, col=e.get('col') or GOLD, stroke=6)
    ax, ay = e.get('anchor') or (W / 2, H * 0.58)
    # keep above caption band (CAPGAP: bottom < 1500-77... caption ~1400)
    ay = min(ay, 1288)
    paste(fr, spr, ax, ay, 1.0, 1.0)


def Caliper(a_ll, b_ll, text, a, b, fs=48, col=None, host=None):
    e = dict(kind=KIND_CALIPER, a_ll=tuple(a_ll), b_ll=tuple(b_ll),
             text=str(text), a=a, b=b, fs=int(fs),
             col=tuple(col or WHITE), txt=text, layer='over', figure=True)
    return _emit(e, host)


def draw_caliper(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.35, 0.20)
    if al <= 0:
        return
    x0, y0 = view(*e['a_ll'])
    x1, y1 = view(*e['b_ll'])
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    col = (e.get('col') or WHITE) + (int(230 * al),)
    d.line([(x0, y0), (x1, y1)], fill=col, width=4)
    # end ticks perpendicular
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1
    px, py = -dy / L * 14, dx / L * 14
    d.line([(x0 - px, y0 - py), (x0 + px, y0 + py)], fill=col, width=5)
    d.line([(x1 - px, y1 - py), (x1 + px, y1 + py)], fill=col, width=5)
    fr.alpha_composite(ov)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    # number sits 18 px off the line, rotation = 0
    mx += 0 if abs(px) > abs(py) else 18
    my += 18 if abs(px) <= abs(py) else 0
    fs = max(42, int(e.get('fs') or 48))
    spr = text_sprite(str(e.get('text') or ''), size=fs, col=e.get('col') or WHITE, stroke=7)
    # clamp into safe area
    from .core import SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1
    mx = min(max(mx, SAFE_X0 + spr.width / 2), SAFE_X1 - spr.width / 2)
    my = min(max(my, SAFE_Y0 + spr.height / 2), SAFE_Y1 - spr.height / 2)
    paste(fr, spr, mx, my, al, 1.0)


def CurvedArrow(a_ll, b_ll, a, b, bulge=0.22, stroke=22, col=None, host=None, txt='arrow'):
    e = dict(kind=KIND_ARROW, a_ll=tuple(a_ll), b_ll=tuple(b_ll), a=a, b=b,
             bulge=float(bulge), stroke=int(stroke), col=tuple(col or GOLD),
             txt=txt, layer='over')
    return _emit(e, host)


def _bezier(p0, p1, p2, n=32):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        x = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0]
        y = u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def draw_arrow(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.55, 0.20)
    if al <= 0:
        return
    p0 = view(*e['a_ll'])
    p2 = view(*e['b_ll'])
    dx, dy = p2[0] - p0[0], p2[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    bulge = max(0.15, float(e.get('bulge') or 0.22))
    ctrl = (p0[0] + dx / 2 - dy / L * bulge * L,
            p0[1] + dy / 2 + dx / L * bulge * L)
    pts = _bezier(p0, ctrl, p2, n=36)
    draw_u = ease(min(1.0, max(0.0, (t - e['a']) / 0.55)))
    k = max(2, int(len(pts) * draw_u))
    Q = pts[:k]
    stroke = max(14, int(e.get('stroke') or 22))
    col = e.get('col') or GOLD
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    if len(Q) >= 2:
        d.line(Q, fill=col + (int(230 * al),), width=stroke, joint='curve')
        # arrow head
        hx, hy = Q[-1]
        if len(Q) >= 2:
            tx, ty = Q[-2]
            vx, vy = hx - tx, hy - ty
            vL = math.hypot(vx, vy) or 1
            vx, vy = vx / vL, vy / vL
            hs = stroke * 1.6
            left = (hx - vx * hs + (-vy) * hs * 0.65, hy - vy * hs + vx * hs * 0.65)
            right = (hx - vx * hs - (-vy) * hs * 0.65, hy - vy * hs - vx * hs * 0.65)
            d.polygon([ (hx, hy), left, right ], fill=col + (int(240 * al),))
        # travelling pulse after draw-on
        if draw_u > 0.98:
            ph = ((t - e['a']) * 0.55) % 1.0
            ix = min(len(pts) - 1, int(ph * (len(pts) - 1)))
            px, py = pts[ix]
            d.ellipse([px - 10, py - 10, px + 10, py + 10], fill=WHITE + (int(200 * al),))
    fr.alpha_composite(ov)


DRAW = {
    KIND_RINGS: draw_rings,
    KIND_STAMP: draw_stamp,
    KIND_COUNT: draw_count,
    KIND_MEDAL: draw_medallion,
    KIND_KINETIC: draw_kinetic,
    KIND_CALIPER: draw_caliper,
    KIND_ARROW: draw_arrow,
}
