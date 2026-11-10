"""Boundary Engine — mute-outside, faction tint, front steamroll.

Ported from template TerritoryTint / FillWipe / FrontLine behaviour so factory
demos can run without the live anim constructor table. Ocean is never painted.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
from .core import (W, H, RED, WHITE, GOLD, AMBER, env, ease, paste, load_json)
from .searoute import screen_ocean_mask

KIND = 'factory_boundary'
KIND_FRONT = 'factory_front'
_NILE_RINGS = None

FACTION = {
    'japan': (200, 30, 30),
    'red': (200, 30, 30),
    'ussr': (196, 186, 70),
    'yellow': (196, 186, 70),
    'usa': (40, 80, 170),
    'blue': (40, 80, 170),
    'amber': (230, 90, 40),
}


def _emit(e, host):
    if host is not None:
        host.append(e); return e
    try:
        import anim
        return anim._add(**e)
    except Exception:
        return e


def project_ring(view, ring):
    return [view(float(p[0]), float(p[1])) for p in ring]


def ring_mask(view, rings, scale=1.0):
    hw, hh = int(W * scale), int(H * scale)
    im = Image.new('L', (hw, hh), 0)
    d = ImageDraw.Draw(im)
    for ring in rings or []:
        pts = [(x * scale, y * scale) for x, y in project_ring(view, ring)]
        if len(pts) >= 3:
            d.polygon(pts, fill=255)
    return im


def mute_outside(fr, view, subject_rings, desat=0.82, dim=0.70, alpha=1.0, outline=4):
    """Grey the world outside subject_rings; keep subject colour + a light outline."""
    if not subject_rings or alpha <= 0:
        return
    mask = ring_mask(view, subject_rings, scale=1.0)
    # soft edge so the mute doesn't alias
    edge = mask.filter(ImageFilter.MaxFilter(max(3, outline * 2 + 1)))
    arr = np.asarray(fr).astype(np.float32)
    rgb = arr[:, :, :3]
    gray = rgb.mean(axis=2, keepdims=True)
    muted = gray + (rgb - gray) * (1.0 - desat)
    muted *= dim
    m = np.asarray(mask).astype(np.float32) / 255.0
    w = (1.0 - m) * float(alpha)
    try:
        ocean = screen_ocean_mask(view, scale=1.0)
        w = np.where(ocean, 0.0, w)
    except Exception:
        pass
    arr[:, :, :3] = rgb * (1.0 - w[..., None]) + muted * w[..., None]
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    fr.paste(out)
    if outline:
        rim = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(rim)
        for ring in subject_rings:
            pts = project_ring(view, ring)
            if len(pts) >= 2:
                d.line(pts + [pts[0]], fill=(255, 255, 255, int(230 * alpha)),
                       width=max(3, min(5, int(outline))), joint='curve')
        fr.alpha_composite(rim)


def fill_rings(fr, view, rings, col, alpha=0.70, outline=4):
    """Saturated land fill (faction / heatmap region). Clipped to land."""
    if not rings or alpha <= 0:
        return
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    rgba = (int(col[0]), int(col[1]), int(col[2]), int(255 * min(0.85, max(0.55, alpha))))
    for ring in rings:
        pts = project_ring(view, ring)
        if len(pts) >= 3:
            d.polygon(pts, fill=rgba)
    # clip ocean
    try:
        ocean = screen_ocean_mask(view, scale=1.0)
        arr = np.asarray(ov)
        arr[ocean, 3] = 0
        ov = Image.fromarray(arr, 'RGBA')
    except Exception:
        pass
    fr.alpha_composite(ov)
    if outline:
        rim = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rim)
        for ring in rings:
            pts = project_ring(view, ring)
            if len(pts) >= 2:
                rd.line(pts + [pts[0]], fill=(255, 255, 255, 230),
                        width=max(3, min(5, int(outline))), joint='curve')
        fr.alpha_composite(rim)


def FactionTint(rings, a, b, faction='japan', alpha=0.70, host=None, txt='tint'):
    col = FACTION.get(faction, FACTION['japan'])
    e = dict(kind=KIND, style='tint', rings=[list(r) for r in rings], a=a, b=b,
             faction=faction, col=col, alpha=float(alpha), txt=txt, layer='under')
    return _emit(e, host)


def MuteOutside(rings, a, b, desat=0.82, dim=0.70, host=None, txt='mute'):
    e = dict(kind=KIND, style='mute', rings=[list(r) for r in rings], a=a, b=b,
             desat=desat, dim=dim, txt=txt, layer='under')
    return _emit(e, host)


def FrontLine(path, attackers=None, defenders=None, a=0, b=10,
              marker_d=64, spacing=80, host=None, txt='front'):
    e = dict(kind=KIND_FRONT, path=list(path),
             attackers=list(attackers or []), defenders=list(defenders or []),
             a=a, b=b, marker_d=int(marker_d), spacing=int(spacing),
             steamroll=None, txt=txt, layer='over')
    return _emit(e, host)


def Steamroll(elem, t0, t1):
    """Attach a steamroll (advance 0→1 over [t0,t1], ≥ 2 s) to a FrontLine element."""
    elem['steamroll'] = (float(t0), float(max(t1, t0 + 2.0)))
    elem['cam_reacts'] = [{'t': float(t0), 'pan_h': 0.03, 'rot': 0.5, 'dur': 0.40, 'dive': True}]
    return elem


def corridor_poly(pts, half_w_deg=0.55):
    """Offset a polyline into a closed corridor polygon (geographic degrees)."""
    if len(pts) < 2:
        return list(pts)
    left, right = [], []
    for i, (lo, la) in enumerate(pts):
        if i == 0:
            dlo, dla = pts[1][0] - lo, pts[1][1] - la
        elif i == len(pts) - 1:
            dlo, dla = lo - pts[i - 1][0], la - pts[i - 1][1]
        else:
            dlo = pts[i + 1][0] - pts[i - 1][0]
            dla = pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(dlo, dla) or 1.0
        nx, ny = -dla / L * half_w_deg, dlo / L * half_w_deg
        left.append((lo + nx, la + ny))
        right.append((lo - nx, la - ny))
    return left + list(reversed(right))


def nile_subject_rings():
    """Single Nile-valley + delta polygon (NE populated-place coordinates)."""
    global _NILE_RINGS
    if _NILE_RINGS is not None:
        return _NILE_RINGS
    data = load_json('heatmap_points.json')
    pts = [(p['lon'], p['lat'], float(p.get('pop_max') or 0), p.get('name', ''))
           for p in data.get('egypt') or [] if p.get('pop_max', 0) > 0]
    by = {p[3].lower(): (p[0], p[1]) for p in pts}
    ordered = []
    for name in ('aswan', 'luxor', 'qina', 'qena', 'sohag', 'asyut', 'asyūt',
                 'minya', 'beni suef', 'el fayum', 'el giza', 'giza', 'cairo'):
        if name in by and by[name] not in ordered:
            ordered.append(by[name])
    if len(ordered) < 4:
        stem = [p for p in pts if 30.4 <= p[0] <= 33.2 and 23.8 <= p[1] <= 30.3]
        stem.sort(key=lambda p: p[1])
        ordered = [(p[0], p[1]) for p in stem]
    stem_ll = _densify(ordered, step=0.30)
    def _w(lo, la):
        if la < 27.5:
            return 0.30
        if la < 29.6:
            return 0.34
        if la < 30.25:
            return 0.42
        return 0.55
    body = _offset_var(stem_ll, _w) if len(stem_ll) >= 2 else list(stem_ll)
    # delta fan merged as the northern cap (west Alexandria → east Port Said)
    delta_pts = [(p[0], p[1]) for p in pts if p[1] >= 30.35 and 29.6 <= p[0] <= 32.4]
    if delta_pts:
        # include Cairo so the fan connects to the stem
        if 'cairo' in by:
            delta_pts.append(by['cairo'])
        fan = _hull(delta_pts)
        if fan and len(fan) >= 3:
            # one ring: valley body ∪ delta fan (draw both; fill overlaps cleanly)
            rings = [body, fan] if len(body) >= 3 else [fan]
        else:
            rings = [body] if len(body) >= 3 else []
    else:
        rings = [body] if len(body) >= 3 else []
    _NILE_RINGS = rings
    return rings


def _densify(pts, step=0.28):
    if len(pts) < 2:
        return list(pts)
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(d / max(step, 1e-6))))
        for i in range(1, n + 1):
            u = i / float(n)
            out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


def _offset_var(pts, width_fn):
    if len(pts) < 2:
        return list(pts)
    left, right = [], []
    for i, (lo, la) in enumerate(pts):
        if i == 0:
            dlo, dla = pts[1][0] - lo, pts[1][1] - la
        elif i == len(pts) - 1:
            dlo, dla = lo - pts[i - 1][0], la - pts[i - 1][1]
        else:
            dlo = pts[i + 1][0] - pts[i - 1][0]
            dla = pts[i + 1][1] - pts[i - 1][1]
        L = math.hypot(dlo, dla) or 1.0
        w = width_fn(lo, la)
        nx, ny = -dla / L * w, dlo / L * w
        left.append((lo + nx, la + ny))
        right.append((lo - nx, la - ny))
    return left + list(reversed(right))


def _hull(points):
    pts = sorted(set((round(p[0], 5), round(p[1], 5)) for p in points))
    if len(pts) <= 3:
        return pts
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.50, 0.20)
    if al <= 0:
        return
    style = e.get('style') or 'tint'
    rings = e.get('rings') or []
    if style == 'mute':
        mute_outside(fr, view, rings, desat=e.get('desat', 0.82),
                     dim=e.get('dim', 0.70), alpha=al, outline=4)
    else:
        fill_rings(fr, view, rings, e.get('col') or FACTION['japan'],
                   alpha=float(e.get('alpha') or 0.70) * al, outline=4)


def draw_front(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.35, 0.20)
    if al <= 0:
        return
    path = e.get('path') or []
    if len(path) < 2:
        return
    pts = [view(p[0], p[1]) for p in path]
    steam = e.get('steamroll')
    advance = 0.0
    if steam:
        t0, t1 = steam
        if t >= t0:
            advance = ease(min(1.0, max(0.0, (t - t0) / max(1e-6, t1 - t0))))
    # contact index
    total = 0.0
    lens = []
    for a, b in zip(pts, pts[1:]):
        l = math.hypot(b[0] - a[0], b[1] - a[1]); lens.append(l); total += l
    contact = advance * total
    # attacker tint behind contact
    if contact > 8:
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        # thick stroke along traversed path
        acc = 0.0
        drawn = [pts[0]]
        for (a, b), l in zip(zip(pts, pts[1:]), lens):
            if acc + l >= contact:
                u = (contact - acc) / max(l, 1e-6)
                drawn.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
                break
            drawn.append(b); acc += l
        if len(drawn) >= 2:
            d.line(drawn, fill=(200, 30, 30, int(160 * al)), width=70, joint='curve')
        fr.alpha_composite(ov.filter(ImageFilter.GaussianBlur(8)))
    # markers
    from .core import soft_disc, paste as _paste
    def _place(frac, fill, ring):
        goal = frac * total
        acc = 0.0
        for (a, b), l in zip(zip(pts, pts[1:]), lens):
            if acc + l >= goal and l > 0:
                u = (goal - acc) / l
                return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
            acc += l
        return pts[-1]
    md = int(e.get('marker_d') or 64)
    # defender row ahead of contact, attacker row on/behind
    n_atk = max(4, len(e.get('attackers') or []) or 6)
    n_def = max(4, len(e.get('defenders') or []) or 6)
    spacing = float(e.get('spacing') or 80)
    # distribute along path in two camps split by contact
    for i in range(n_atk):
        frac = max(0.0, min(0.98, (contact - (n_atk - i) * spacing) / max(total, 1)))
        if frac <= 0:
            continue
        x, y = _place(frac, None, None)
        spr = soft_disc(md / 2, (220, 50, 40), (255, 230, 230), ring_w=3)
        _paste(fr, spr, x, y, al, 1.0)
    for i in range(n_def):
        frac = max(0.02, min(0.99, (contact + 30 + i * spacing) / max(total, 1)))
        x, y = _place(frac, None, None)
        spr = soft_disc(md / 2 * 0.9, (210, 200, 80), (255, 255, 230), ring_w=3)
        _paste(fr, spr, x, y, al * (1.0 - 0.35 * advance), 1.0)


def egypt_front_path():
    """Suez–Sinai approach used as a steamroll demo path (NE city coords)."""
    return [(32.55, 31.0), (32.35, 30.0), (32.0, 29.0), (31.4, 27.5), (30.8, 26.0)]
