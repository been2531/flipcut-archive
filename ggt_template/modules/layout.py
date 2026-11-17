"""Chrome layout: keep CountUp / pills / network labels from colliding or clipping.

Compile-time solver mutates element `layout` windows and network `hide_labels`.
Harvest demos never call this, so copy proofs stay frozen.
"""
from __future__ import annotations

import math

from .core import (W, H, text_sprite, WHITE, pose_at, collect_reacts, Cam,
                   SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1)

try:  # host-resolved display face (frozen host path first)
    from ..paths import montserrat as _montserrat
except Exception:
    from paths import montserrat as _montserrat
MONTSERRAT_BOLD = _montserrat('bold')

# Shorts *grid* plus a caption-band ceiling (captions sit near y=1288).
PILL_X0, PILL_Y0, PILL_X1, PILL_Y1 = 90, 160, 990, 1180
MARGIN = 12.0
PILL_MAX_DETACH = 240.0
_CAPTION_GEOM = {}


def _norm(text):
    return ' '.join(str(text or '').lower().replace('_', ' ').replace('–', '-').split())


def _overlap(a, b, margin=MARGIN):
    if not a or not b:
        return False
    return not (a[2] + margin <= b[0] or b[2] + margin <= a[0]
                or a[3] + margin <= b[1] or b[3] + margin <= a[1])


def _clamp_center(cx, cy, pw, ph):
    hw, hh = pw / 2.0, ph / 2.0
    cx = min(max(cx, PILL_X0 + hw), PILL_X1 - hw)
    cy = min(max(cy, PILL_Y0 + hh), PILL_Y1 - hh)
    return cx, cy


def _box_from_center(cx, cy, pw, ph):
    return (cx - pw / 2.0, cy - ph / 2.0, cx + pw / 2.0, cy + ph / 2.0)


def maplabel_size(e):
    text = str(e.get('text') or '')
    fs = int(e.get('fs') or 44)
    spr = text_sprite(text, size=fs, col=tuple(e.get('col') or WHITE),
                      stroke=int(e.get('stroke') or 0),
                      font_path=e.get('font_path') or MONTSERRAT_BOLD,
                      weight=e.get('weight') or 900, shadow=None)
    return spr.width + 44, spr.height + 24


def countup_size(e):
    text = f"{e.get('prefix') or ''}{int(round(float(e.get('value') or 0)))}{e.get('suffix') or ''}"
    fs = int(e.get('fs') or 160)
    spr = text_sprite(text, size=fs, col=WHITE, stroke=0,
                      font_path=MONTSERRAT_BOLD, weight=900)
    slam = 1.18
    w, h = spr.width * slam, spr.height * slam
    if e.get('label'):
        from .extras import countup_sub_fs
        lab = text_sprite(str(e['label']), size=countup_sub_fs(e), col=WHITE, stroke=5,
                          font_path=MONTSERRAT_BOLD, weight=800)
        # label centre sits at y + 0.42·num_h (+0.15·lab_h); box grows downward
        h = spr.height * slam / 2.0 + spr.height * 0.42 + lab.height * 0.65
        w = max(w, float(lab.width))
        return w, h, spr.height * slam / 2.0
    return w, h, h / 2.0


def _cam_at(plan, t):
    keys, holds = plan.get('cam_keys') or [], set(plan.get('holds') or [])
    lon, lat, hd, rot = pose_at(t, keys, holds, collect_reacts(plan.get('elements')))
    return Cam(lon, lat, hd, rot)


def _active(e, t):
    return float(e.get('a') or 0) - 1e-6 <= t <= float(e.get('b') or 0) + 1e-6


def layout_at(e, t):
    """Return the layout window covering t, if any."""
    for w in e.get('layout') or []:
        if float(w.get('a') or 0) - 1e-6 <= t <= float(w.get('b') or 0) + 1e-6:
            return w
    return None


def maplabel_box(e, cam, t):
    if not _active(e, t):
        return None
    win = layout_at(e, t)
    if win and win.get('hide'):
        return None
    x, y = cam(float(e['lon']), float(e['lat']))
    if win and win.get('dxy') is not None:
        dx, dy = win['dxy']
    else:
        dx, dy = e.get('dxy') or (0, -42)
    pw, ph = maplabel_size(e)
    cx, cy = _clamp_center(x + dx, y + dy, pw, ph)
    return _box_from_center(cx, cy, pw, ph)


def countgrid_box(e, cam=None, t=None):
    """Screen footprint of a `CountGrid` (kind factory_count), or None.

    Mirrors `extras.draw_count` exactly (cols/rows, cell, gap, aspect,
    overlap). The grid sits at a fixed pixel origin, so no camera is needed;
    the row/column walk is what a stat card must not walk into.
    """
    if t is not None and not _active(e, t):
        return None
    n = max(12, int(e.get('n') or 24))
    cell = max(28, min(80, int(e.get('cell') or 48)))
    gap = int(e['gap']) if e.get('gap') is not None else 10
    if e.get('cols') and e.get('rows'):
        cols, rows = int(e['cols']), int(e['rows'])
    else:
        cols = int(math.ceil(math.sqrt(n * 0.75)))
        rows = int(math.ceil(n / cols))
    ox, oy = e.get('origin') or (W * 0.22, H * 0.38)
    aspect = float(e.get('aspect') or 1.0)
    fh = max(cell, int(round(cell * aspect)))
    step_x = cell + gap
    step_y = max(8, fh + gap - int(e.get('overlap') or 0))
    w = (cols - 1) * step_x + cell
    h = (rows - 1) * step_y + fh
    return (float(ox), float(oy), float(ox + w), float(oy + h))


def countup_box(e, cam, t):
    if not _active(e, t):
        return None
    if e.get('xy'):
        x, y = e.get('xy')
    elif e.get('lon') is not None and e.get('lat') is not None:
        x, y = cam(float(e['lon']), float(e['lat']))
    else:
        x, y = (W / 2, 520)
    w, h, top = countup_size(e)
    return (float(x) - w / 2.0, float(y) - top, float(x) + w / 2.0, float(y) - top + h)


def event_box(e, cam, t):
    if not _active(e, t):
        return None
    if e.get('lon') is None or e.get('lat') is None:
        return None
    x, y = cam(float(e['lon']), float(e['lat']))
    kind = e.get('kind') or ''
    if kind == 'factory_explosion':
        r = float(e.get('r') or 160) * 1.15
    elif kind == 'factory_stamp':
        r = float(e.get('d') or 180) / 2.0
    else:
        return None
    return (x - r, y - r, x + r, y + r)



_LABEL_WH = {}


def _net_label_wh(text, fs=36, stroke=6):
    key = (str(text), int(fs), int(stroke))
    hit = _LABEL_WH.get(key)
    if hit is None:
        spr = text_sprite(str(text), size=int(fs), col=WHITE, stroke=int(stroke))
        hit = (float(spr.width), float(spr.height))
        _LABEL_WH[key] = hit
    return hit


def _node_ll(n):
    if isinstance(n, dict):
        return n.get('id') or n.get('name'), float(n['lon']), float(n['lat']), n.get('name')
    return None, None, None, None


def network_label_boxes(e, cam, t):
    """Approximate on-screen boxes for visible network node labels."""
    if not _active(e, t) or not (e.get('nodes') or e.get('labels')):
        return []
    label_set = set(str(x) for x in (e.get('labels') or []))
    hidden = e.get('hide_labels') or []
    cut = e.get('cut') or {}
    cut_id = str(cut.get('id') or '')
    cut_t = cut.get('t')
    out = []
    for n in e.get('nodes') or []:
        nid, lon, lat, name = _node_ll(n)
        if nid is None:
            continue
        cut_until = cut.get('until')
        cut_label_t = cut.get('label_t', cut_t)
        cut_on = (cut_id and str(nid) == cut_id and cut_label_t is not None
                  and t >= float(cut_label_t)
                  and (cut_until is None or t <= float(cut_until) + 0.45))
        if e.get('node_windows') is not None:
            from .network import node_visible
            show = node_visible(e, nid, t) and (cut_on or str(nid) != cut_id)
        else:
            show = nid in label_set or cut_on
        if not show:
            continue
        nm = name or str(nid).replace('_', ' ').title()
        adj, dxy = _label_adjust(hidden, nid, nm, t)
        if adj == 'hide':
            continue
        x, y = cam(float(lon), float(lat))
        r = float(e.get('node_d') or 110) / 2.0
        text = f'{nm} cut' if cut_on else nm
        tw, th = _net_label_wh(text)
        y_lab = y + r + 30
        if dxy:
            x += dxy[0]; y_lab += dxy[1]
        out.append((_norm(nm), _box_from_center(x, y_lab, tw, th)))
    return out


def network_pin_boxes(e, cam, t):
    """Boxes of visible node pins (disc + 1.4× glow) — stat cards must clear them."""
    if not _active(e, t) or not e.get('nodes'):
        return []
    from .network import node_visible
    r = max(90.0, min(130.0, float(e.get('node_d') or 110))) / 2.0 * 1.4
    out = []
    for n in e.get('nodes') or []:
        nid, lon, lat, name = _node_ll(n)
        if nid is None or not node_visible(e, nid, t):
            continue
        x, y = cam(lon, lat)
        if not (-80 <= x <= W + 80 and -80 <= y <= H + 80):
            continue
        out.append((_norm(name or nid), (x - r, y - r, x + r, y + r)))
    return out


def _label_adjust(hidden, nid, name, t):
    """('hide', None), ('nudge', (dx, dy)), or (None, None).

    A hide window always wins (slam / unresolvable overlap). Otherwise the
    last matching nudge applies, so later camera poses can restyle the label.
    """
    nl = _norm(name)
    ni = _norm(nid)
    kind, dxy = None, None
    for h in hidden or []:
        key = _norm(h.get('name') or h.get('id') or '')
        if key and key not in (nl, ni) and key not in nl and nl not in key:
            continue
        if float(h.get('a') or 0) - 1e-6 <= t <= float(h.get('b') or 0) + 1e-6:
            if h.get('dxy'):
                kind, dxy = 'nudge', (float(h['dxy'][0]), float(h['dxy'][1]))
            else:
                return 'hide', None
    return kind, dxy


def _label_hidden(hidden, nid, name, t):
    kind, _ = _label_adjust(hidden, nid, name, t)
    return kind == 'hide'


def _dedupe_maplabels(beats, elements):
    """At most one MapLabel per toponym per beat. Prefer the first (story-declared)."""
    labels = [e for e in elements if e.get('kind') == 'factory_maplabel']
    for b in beats or []:
        t0, t1 = float(b['t0']), float(b['t1'])
        seen = {}
        for e in labels:
            if float(e.get('b') or 0) < t0 or float(e.get('a') or 0) > t1:
                continue
            key = _norm(e.get('text'))
            if not key:
                continue
            if key in seen:
                e.setdefault('layout', []).append({'a': t0, 'b': t1, 'hide': True})
            else:
                seen[key] = e


def _hide_maplabel_if_network_dup(beats, elements):
    """A network node label already marks the place — drop the extra pill."""
    nets = [e for e in elements if e.get('kind') == 'factory_network' or e.get('nodes')]
    net_names = set()
    for net in nets:
        for n in net.get('labels') or []:
            net_names.add(_norm(n))
        cut_id = str(((net.get('cut') or {}).get('id') or ''))
        if cut_id:
            net_names.add(_norm(cut_id))
    if not net_names:
        return
    for b in beats or []:
        t0, t1 = float(b['t0']), float(b['t1'])
        for e in elements:
            if e.get('kind') != 'factory_maplabel':
                continue
            if float(e.get('b') or 0) < t0 or float(e.get('a') or 0) > t1:
                continue
            if _norm(e.get('text')) in net_names:
                e.setdefault('layout', []).append({'a': t0, 'b': t1, 'hide': True})


def _place_pill(cam, e, reserved, t):
    x, y = cam(float(e['lon']), float(e['lat']))
    pw, ph = maplabel_size(e)
    base = list(e.get('dxy') or (0, -42))
    candidates = [tuple(base), (0, -42), (0, 52), (-90, 0), (90, 0),
                  (0, -96), (0, 88), (-80, -56), (80, -56), (-80, 56), (80, 56),
                  (0, -160), (0, 140), (-160, -40), (160, -40), (-140, 80),
                  (140, 80), (0, -220), (-200, 0), (200, 0)]
    for dx, dy in candidates:
        cx, cy = _clamp_center(x + dx, y + dy, pw, ph)
        if math.hypot(cx - x, cy - y) > PILL_MAX_DETACH:
            continue  # a pill 400 px from its place (1536 'Cape') names the wrong spot
        box = _box_from_center(cx, cy, pw, ph)
        if any(_overlap(box, r) for r in reserved):
            continue
        # Must sit fully inside the pill safe area (no truncated 'Indian O').
        if box[0] < PILL_X0 - 0.5 or box[2] > PILL_X1 + 0.5:
            continue
        if box[1] < PILL_Y0 - 0.5 or box[3] > PILL_Y1 + 0.5:
            continue
        return (cx - x, cy - y), box, False
    return tuple(base), None, True



def caption_box(e, t):
    """On-screen box for a caption-band / kinetic sentence (fixed anchor)."""
    if e.get('kind') != 'factory_kinetic' or not _active(e, t):
        return None
    if e.get('lon') is not None:  # geo-anchored kinetic, not the caption band
        return None
    raw = str(e.get('text') or '')
    if not raw:
        return None
    fs = int(e.get('fs') or 40)
    ax, ay = e.get('anchor') or (W / 2.0, H * 0.58)
    cache_key = (id(e), raw, fs, round(float(ax), 1), round(float(ay), 1),
                 int(e.get('stroke') or 6))
    cached = _CAPTION_GEOM.get(cache_key)
    if cached is not None:
        return cached
    lines = [ln.strip() for ln in raw.replace('\\n', '\n').split('\n') if ln.strip()] or [raw]
    widths, heights = [], []
    for line in lines:
        spr = text_sprite(line, size=fs, col=WHITE, stroke=int(e.get('stroke') or 6))
        widths.append(spr.width)
        heights.append(spr.height)
    gap = max(4, int(round(fs * 0.10)))
    total_h = sum(heights) + gap * max(0, len(heights) - 1)
    max_w = max(widths) if widths else 0
    pad = 10.0
    box = (ax - max_w / 2.0 - pad, ay - total_h / 2.0 - pad,
           ax + max_w / 2.0 + pad, ay + total_h / 2.0 + pad)
    _CAPTION_GEOM[cache_key] = box
    return box


def inset_box(e, t):
    if not _active(e, t):
        return None
    kind = e.get('kind') or ''
    if kind == 'factory_inset':
        rows = e.get('rows') or []
        w, h = 360.0, 70.0 + 52.0 * max(1, len(rows))
        x, y = e.get('xy') or (90, 240)
        return (float(x), float(y), float(x) + w, float(y) + h)
    if kind == 'factory_imageinset':
        x, y = e.get('xy') or (540, 640)  # card centre
        max_w = int(e.get('max_w') or 460)
        title = str(e.get('title') or '')
        tw, th = max_w, max_w
        path = e.get('image')
        if path:
            from pathlib import Path as _P
            from PIL import Image as _Im
            pp = _P(path)
            if not pp.is_file():
                from .core import ROOT
                pp = ROOT / path
            if pp.is_file():
                im = _Im.open(pp)
                tw, th = im.size
                if tw > max_w:
                    th = max(1, int(th * max_w / tw))
                    tw = max_w
        pad = 18
        card_w = tw + pad * 2
        card_h = th + pad * 2 + (48 if title else 0)
        return (float(x) - card_w / 2.0, float(y) - card_h / 2.0,
                float(x) + card_w / 2.0, float(y) + card_h / 2.0)
    return None


def _collect_obstacles(elements, cam, t, include_events=True):
    boxes = []
    for e in elements:
        kind = e.get('kind') or ''
        if kind == 'factory_countup':
            box = countup_box(e, cam, t)
            if box:
                boxes.append(box)
        elif kind == 'factory_statpills' and _active(e, t):
            items = e.get('items') or []
            boxes.append((48, 200, 430, 200 + 72 * max(1, len(items))))
        elif kind == 'factory_kinetic':
            box = caption_box(e, t)
            if box:
                boxes.append(box)
        elif kind in ('factory_inset', 'factory_imageinset'):
            box = inset_box(e, t)
            if box:
                boxes.append(box)
        elif include_events and kind in ('factory_explosion', 'factory_stamp'):
            box = event_box(e, cam, t)
            if box:
                boxes.append(box)
    return boxes


CARD_Y0, CARD_Y1 = 230, 1150   # stat cards: below the top safe line, above captions


# --------------------------------------------------------------------------- #
# Screen-space chrome: a prop and a road sign may not stack on each other
# --------------------------------------------------------------------------- #
# Chrome that carries its own pixel anchor can be moved by the solver. Chrome
# that is tied to a place on the map (gauge, blast, pin, rings) is an obstacle
# only — moving it would name the wrong spot.
# A prop stands on the map at a place that fits its terrain, so it is an
# obstacle, not furniture: moving it to dodge a sign is how the carrier ended up
# on the beach. Signs and stamps yield to it instead.
CHROME_MOVABLE = ('factory_roadsign', 'factory_stamp', 'factory_iconbubble')
CHROME_STATIC = ('factory_prop', 'tide_gauge', 'factory_inset_disc',
                 'factory_explosion', 'factory_rings')
CHROME_PRIORITY = {'factory_prop': 70, 'factory_stamp': 45, 'factory_roadsign': 30,
                   'factory_iconbubble': 42, 'factory_rings': 60,
                   'tide_gauge': 80, 'factory_inset_disc': 80,
                   'factory_explosion': 90}
CHROME_EDGE = 18.0
CHROME_REACH = (0.34 * W, 0.30 * H)      # a moved sign must stay near where it was put
BAND_CLEAR_MIN = 10.0                    # clearance above the subtitle band


# --------------------------------------------------------------------------- #
# Terrain domain: a warship is on water, a tank is on land (2026-11-14)
# --------------------------------------------------------------------------- #
def screen_to_lonlat(cam, x, y):
    """Inverse of `Cam.__call__` (no tilt): screen px -> lon/lat."""
    import math
    from .core import W, H, axis_k, lat_of, MERC_SIZE
    kx, ky = axis_k(cam)
    dx, dy = float(x) - W / 2.0, float(y) - H / 2.0
    if abs(getattr(cam, 'rot', 0.0) or 0.0) > 0.05:
        a = -math.radians(float(cam.rot))
        dx, dy = dx * math.cos(a) - dy * math.sin(a), dx * math.sin(a) + dy * math.cos(a)
    X = cam.Xc + dx * kx
    Y = cam.Yc + dy * ky
    mw = float(MERC_SIZE.get())
    lon = ((X % mw) / mw) * 360.0 - 180.0
    lat = lat_of(Y, mw)
    return lon, lat


def prop_terrain_frac(e, cam, domain, samples=None):
    """Share of a prop's footprint on its own terrain (geographic, stable).

    Uses the Natural Earth 0.25° ocean grid rather than the basemap mask bound
    at render time: the merc plate can be re-bound between planning and QC, and
    reading the same *place* must give the same answer in both.
    """
    from .asset_registry import terrain_ok
    w = float(e.get('w') or 0.20 * W)
    h = w * 0.62
    if e.get('lon') is not None and e.get('lat') is not None:
        # geo-anchored: sample in degrees, so the verdict does not depend on
        # which camera happens to be asking (plan and QC must agree). A hull is
        # long, so a ship is asked to sit a little further from the shore than
        # a tank is asked to sit from the waterline.
        lon0, lat0 = float(e['lon']), float(e['lat'])
        dx, dy = (0.90, 0.60) if domain == 'sea' else (0.45, 0.30)
        pts = [(lon0, lat0), (lon0 - dx, lat0), (lon0 + dx, lat0),
               (lon0, lat0 - dy), (lon0, lat0 + dy)]
    else:
        cx = float(e.get('x') if e.get('x') is not None else 0.72 * W)
        cy = float(e.get('y') if e.get('y') is not None else 0.58 * H)
        pts = []
        for px, py in [(cx, cy), (cx - 0.32 * w, cy), (cx + 0.32 * w, cy),
                       (cx, cy - 0.32 * h), (cx, cy + 0.32 * h)]:
            try:
                pts.append(screen_to_lonlat(cam, px, py))
            except Exception:
                continue
    hit = tot = 0
    for lon, lat in pts:
        tot += 1
        hit += int(terrain_ok(lon, lat, domain))
    return (hit / float(tot)) if tot else None


def snap_props_to_terrain(plan, cam=None, t=None, need=0.80, max_r=320):
    """Stand every prop on its own terrain and anchor it to the map.

    A prop is a miniature *standing on the basemap*, so a pixel anchor is not
    enough: while the camera glides, a fixed screen point slides across the
    coast (stage 2: the tank crossed water on the intro zoom). The authored
    anchor is therefore converted to geography once, snapped to the nearest
    spot of the prop's own terrain, and kept there for the whole shot — the map
    moves under it, as it would for a model on a real landscape.
    """
    import math
    els = list(plan.get('elements') or [])
    props = [e for e in els if (e.get('kind') or '') == 'factory_prop']
    if not props:
        return []
    tt = float(t if t is not None else 0.5 * float(plan.get('total') or 10.0))
    cam = cam or _cam_at(plan, tt)
    from .asset_registry import prop_domain
    out = []
    for e in props:
        dom = e.get('_domain') or prop_domain(e.get('name') or '',
                                              (e.get('_prop') or {}).get('path'))
        e['_domain'] = dom
        if dom not in ('sea', 'land'):
            continue
        w = float(e.get('w') or 0.20 * W)
        x = float(e.get('x') if e.get('x') is not None else 0.72 * W)
        y = float(e.get('y') if e.get('y') is not None else 0.58 * H)
        if e.get('lon') is None or e.get('lat') is None:
            lon, lat = screen_to_lonlat(cam, x, y)
            e.setdefault('_anchored_from_xy', (x, y))
            e['lon'], e['lat'] = round(lon, 4), round(lat, 4)
        # stand well inside the terrain, not on the waterline: a tank whose
        # body hangs over the beach still reads as "in the sea" (the defect)
        frac = prop_terrain_frac(e, cam, dom)
        if frac is not None and frac >= 0.999:
            e['_terrain_frac'] = round(float(frac), 3)
            out.append({'prop': e.get('name'), 'domain': dom,
                        'lon': e['lon'], 'lat': e['lat'], 'snap_deg': 0.0})
            continue
        lon0, lat0 = float(e['lon']), float(e['lat'])
        # The snap may not walk the prop out of the frame: at 2° of camera height
        # a 0.7° walk (the warship's, hunting a 99.9 %-water footprint) puts the
        # hull off-screen while the beat still says "261 ships". Bound the search
        # to a third of the frame, then accept the best footprint it found.
        hd_try = None
        try:
            hd_try = abs(float(cam.y - cam.y)) if False else None
        except Exception:
            pass
        max_deg = 3.0
        try:
            from .core import pose_at as _pose
            _lo, _la, _hdh, _r = _pose(tt, plan.get('cam_keys') or [], set(plan.get('holds') or []),
                                       collect_reacts(els))
            max_deg = max(0.25, 0.35 * float(_hdh))
        except Exception:
            pass
        best = None
        for want in (0.999, need, 0.60):
            for r in range(1, max_r + 1, 2):
                step = r * 0.05
                if step > max_deg:
                    break
                n = max(8, int(round(math.pi * r / 1.2)))
                for k in range(n):
                    ang = 2 * math.pi * k / n
                    lo = lon0 + step * math.cos(ang) / max(0.2, math.cos(math.radians(lat0)))
                    la = lat0 + step * math.sin(ang)
                    if abs(la) > 82:
                        continue
                    f = prop_terrain_frac(dict(e, lon=lo, lat=la), cam, dom)
                    if f is not None and f >= want:
                        best_r = step
                        best = (lo, la, f)
                        break
                if best:
                    break
            if best:
                break
        if best:
            e['lon'], e['lat'] = round(best[0], 4), round(best[1], 4)
            e['_terrain_frac'] = round(float(best[2]), 3)
            e['_terrain_snap_deg'] = round(float(max(abs(best[0] - lon0),
                                                     abs(best[1] - lat0))), 3)
            out.append({'prop': e.get('name'), 'domain': dom, 'lon': e['lon'],
                        'lat': e['lat'], 'snap_deg': e['_terrain_snap_deg'],
                        'from': [round(lon0, 3), round(lat0, 3)]})
        else:
            e['_terrain_frac'] = frac
            out.append({'prop': e.get('name'), 'domain': dom, 'unsnapped': True,
                        'frac': frac})
    return out


_PROP_ASPECT = {}


def prop_aspect(e):
    """(w, h) aspect of the prop sprite the renderer will paste.

    `chrome_box` used a fixed 0.62 height, but what `draw_prop` pastes is the
    library render trimmed to its body: a carrier is ~0.45 and an extruded
    tank ~0.8. With 0.62 the sign cleared a box the prop did not fill, so its
    corner still sat on the hull (the stage-2 props still).
    """
    key = (str(e.get('name') or ''), int(round(float(e.get('yaw') or 0))),
           int(e.get('w') or 0))
    if key in _PROP_ASPECT:
        return _PROP_ASPECT[key]
    aspect = 0.62
    try:
        from . import extras
        im, _info = extras._resolve_prop(e)
        if im is not None and im.width > 8:
            bbox = im.split()[-1].point(lambda v: 255 if v > 18 else 0).getbbox()
            if bbox:
                im = im.crop(bbox)
            if im.width > 8:
                aspect = max(0.18, min(1.6, im.height / float(im.width)))
    except Exception:
        pass
    _PROP_ASPECT[key] = aspect
    return aspect


def chrome_box(e, cam=None, t=0.0):
    """Screen box (x0, y0, x1, y1) of a movable/static chrome piece, or None.

    `resolve_chrome_collisions` referenced this helper without it ever being
    defined, so the whole screen-space solve raised and was swallowed by its
    caller — the road sign stayed on top of the hero carrier (measured on the
    stage-2 still). Sizes come from what the renderer actually draws, and a
    map-bound piece is projected first, then displaced by its own pixel nudge.
    """
    kind = e.get('kind') or ''
    if kind == 'factory_prop':
        w = float(e.get('w') or 0.20 * W)
        h = float(e.get('_prop_box')[1]) if e.get('_prop_box') else w * prop_aspect(e)
    elif kind == 'factory_roadsign':
        # `_road_sign_sprite` is (w+24) wide and 0.78w + its pole tall, pasted
        # centred: a 0.62-aspect box under-measured it by ~45 %, so the sign's
        # panel sat on the prop it was supposed to clear
        w0 = float(e.get('w') or 300)
        w = w0 + 24.0
        h = 0.78 * w0 * (1.0 + 0.32) + 12.0
    elif kind == 'factory_stamp':
        w = h = float(e.get('d') or 200)
    elif kind in ('tide_gauge', 'factory_inset_disc'):
        w = h = float(e.get('d') or 470)
    elif kind == 'factory_rings':
        # `TargetRings` draws the outer circle at `outer_px` clamped 240–480,
        # centred on its map point: a ring larger than that is not on screen.
        w = h = max(240.0, min(480.0, float(e.get('outer_px') or 360))) + 8.0
    elif kind == 'factory_iconbubble':
        # disc + its caption: `bubble_extent` owns this geometry so the layout
        # and the renderer cannot disagree about what the badge occupies
        w = None
        h = None
    elif kind == 'factory_explosion':
        w = h = 2.4 * float(e.get('r') or 100)
    else:
        return None
    x, y = e.get('x'), e.get('y')
    if e.get('lon') is not None and cam is not None:
        # map-bound chrome is drawn from its projection; its x/y may be stale.
        # The layout nudge is a *pixel* delta (`_chrome_dxy`), so add it after
        # projecting — the old code added the pixel count to the longitude.
        try:
            px, py = cam(float(e['lon']), float(e['lat']))
            ddx, ddy = e.get('_chrome_dxy') or (0.0, 0.0)
            x, y = px + float(ddx), py + float(ddy)
        except Exception:
            pass
    if x is None or y is None:
        return None
    if e.get('lon') is not None and kind == 'factory_prop':
        e['x'], e['y'] = float(x), float(y)
    if kind == 'factory_iconbubble':
        from .refdevices import bubble_extent
        return bubble_extent(e, float(x), float(y))
    w = max(8.0, w)
    h = max(8.0, h)
    return (float(x) - w / 2.0, float(y) - h / 2.0,
            float(x) + w / 2.0, float(y) + h / 2.0)


def _chrome_time(a, b, total):
    lo = max(0.0, float(a or 0.0))
    hi = min(float(total or 1e9), float(b if b is not None else total or 1e9))
    return 0.5 * (lo + hi)


def _band_box():
    """The subtitle band as a layout obstacle (everything below its top)."""
    try:
        from .refdevices import caption_band_top
        top = float(caption_band_top())
    except Exception:
        return None
    if top <= 0:
        return None
    return (0.0, top, float(W), float(H))


def keep_chrome_above_band(plan=None, elements=None, band_top=None):
    """Lift icon badges so badge + caption clear the subtitle band.

    Measured defect (fundy_tide 11.00 s, `build_tides`): the TIDE badge was
    placed on its map point with a 150 px leader, so its leader dot and caption
    printed through `two high tides a day`. A badge is furniture, not terrain:
    the map point it points at is the leader's end, so the badge may move up
    while the point stays where it is.

    The lift is recorded as a pixel nudge (`_chrome_dxy`, like every other
    map-bound move) and the renderer repeats the solve, so a plan that skips
    `resolve_layout` (a demo or a still) cannot print through the words either.
    """
    els = list(elements if elements is not None else (plan or {}).get('elements') or [])
    if band_top is None:
        from .refdevices import caption_band_top
        try:
            band_top = float(caption_band_top())
        except Exception:
            return []
    total = float((plan or {}).get('total') or 0.0) or None
    cam = None
    if plan is not None and plan.get('cam_keys'):
        try:
            cam = _cam_at(plan, 0.5 * float(plan.get('total') or 10.0))
        except Exception:
            cam = None
    moved = []
    for e in els:
        if (e.get('kind') or '') != 'factory_iconbubble':
            continue
        if e.get('band', 'auto') in (False, 'off', 'none', 'no'):
            continue
        # measure at the middle of the badge's own window: a badge is active in
        # one beat, and the camera elsewhere in the episode would project its
        # map point hundreds of pixels out of the frame (the first pass lifted a
        # badge by 906 px because it was measured on the mid-episode camera)
        c = cam
        if plan is not None and plan.get('cam_keys'):
            try:
                c = _cam_at(plan, 0.5 * (float(e.get('a') or 0.0) +
                                         float(e.get('b') or (total or 10.0))))
            except Exception:
                c = cam
        if c is None and e.get('lon') is not None:
            continue
        box = chrome_box(e, c, 0.0)
        if not box:
            continue
        limit = float(band_top) - BAND_CLEAR_MIN
        if box[3] <= limit + 0.5:
            continue
        dy = float(box[3]) - limit
        old = e.get('_chrome_dxy') or (0.0, 0.0)
        e['_moved_from'] = (round(float(old[0]), 1), round(float(old[1]), 1))
        e['_chrome_dxy'] = (round(float(old[0]), 1), round(float(old[1]) - dy, 1))
        e['_chrome_box'] = tuple(round(v, 1) for v in chrome_box(e, c, 0.0) or box)
        e['_band_lift'] = round(float(dy), 1)
        moved.append(('factory_iconbubble', e.get('txt'), e['_moved_from'],
                      (round(float(old[0]), 1), round(float(old[1]) - dy, 1))))
    return moved


def resolve_chrome_collisions(plan=None, elements=None, cam=None, t=0.0):
    """Move movable chrome off higher-priority chrome. Mutates x / `_chrome_dxy`.

    Compile-time, like the rest of this module: it runs before the frame is
    drawn, records what it moved (`_moved_from`) and never touches a piece
    that is tied to a place on the map.

    Solved **pairwise at the time both pieces are on screen**. The old solve
    took one camera (episode midpoint) for every piece, so a sign and a prop
    that never share a frame were pushed apart, while two pieces that do share
    a beat were measured with whatever camera the midpoint happened to hold.
    """
    els = list(elements if elements is not None else (plan or {}).get('elements') or [])
    total = float((plan or {}).get('total') or 0.0) or None

    def _cam(time):
        if plan is not None:
            try:
                return _cam_at(plan, time)
            except Exception:
                pass
        return cam

    items = []
    for e in els:
        kind = e.get('kind') or ''
        if kind not in CHROME_MOVABLE and kind not in CHROME_STATIC:
            continue
        items.append(e)
    if len(items) < 2:
        return []
    moved = []
    for _pass in range(3):
        any_move = False
        for i, a in enumerate(items):
            for b in items[i + 1:]:
                a0 = float(a.get('a') or 0.0)
                a1 = float(a.get('b') if a.get('b') is not None else (total or 1e9))
                b0 = float(b.get('a') or 0.0)
                b1 = float(b.get('b') if b.get('b') is not None else (total or 1e9))
                lo, hi = max(a0, b0), min(a1, b1)
                if hi - lo < 0.05:
                    continue                      # never on screen together
                c = _cam(0.5 * (lo + hi))
                box_a = chrome_box(a, c, 0.5 * (lo + hi))
                box_b = chrome_box(b, c, 0.5 * (lo + hi))
                if not box_a or not box_b:
                    continue
                if not _overlap(box_a, box_b, 6.0):
                    continue
                pa = CHROME_PRIORITY.get(a.get('kind'), 50)
                pb = CHROME_PRIORITY.get(b.get('kind'), 50)
                if pa == pb:
                    pa = pa + (1 if a0 <= b0 else -1)   # earlier keeps its spot
                first, second = (a, b) if pa > pb else (b, a)
                box = box_a if first is a else box_b
                hit = box_b if first is a else box_a
                fixed = box_a if first is a else box_b
                # only furniture moves: a prop is placed on its terrain and a
                # gauge/stamp marks a place, so neither may be walked off it
                if (second.get('kind') or '') not in CHROME_MOVABLE:
                    if (first.get('kind') or '') in CHROME_MOVABLE:
                        second, first = first, second
                        hit, fixed = fixed, hit
                        box = hit
                    else:
                        continue
                # clear *everything* on screen at that moment, not just the piece
                # we tripped over: avoiding one box at a time walked the sign up
                # the frame in three hops (980 → 1137 → 823 → 510 px)
                avoid = []
                for other in items:
                    if other is second:
                        continue
                    o0 = float(other.get('a') or 0.0)
                    o1 = float(other.get('b') if other.get('b') is not None else (total or 1e9))
                    if min(o1, hi) - max(o0, lo) < 0.05:
                        continue          # not on screen with this piece
                    ob = chrome_box(other, c, 0.5 * (lo + hi))
                    if ob:
                        avoid.append(ob)
                if _move_off(second, hit, avoid or [fixed], c, 0.5 * (lo + hi)):
                    any_move = True
                    moved.append((second.get('kind'), second.get('txt'),
                                  second.get('_moved_from'),
                                  (second.get('x'), second.get('y'))))
        if not any_move:
            break
    return moved


def _move_off(e, box, fixed, cam, t):
    """Slide a movable piece off every box in `fixed` and record the nudge.

    Returns True if it moved. `fixed` is a single box or a list of boxes.

    The candidate set is a dense 16-px grid around where the piece was put,
    searched by increasing distance, and the first candidate that clears every
    obstacle (and stays above the subtitle band) is taken. The old set jumped a
    whole box step per axis, so a road sign standing on a target ring had only
    two answers — stay, or fly 495 px up the frame — and both are wrong. When
    the frame has no lateral room (the fundy sign: safe x 54–1026, ring
    330–719) the grid still returns the *smallest* vertical escape, 352 px.
    """
    fixed_list = list(fixed) if isinstance(fixed, (list, tuple)) and fixed and \
        isinstance(fixed[0], (list, tuple)) else [fixed]
    bw, bh = box[2] - box[0], box[3] - box[1]
    x0 = float(e.get('x') if e.get('x') is not None else (box[0] + box[2]) / 2.0)
    y0 = float(e.get('y') if e.get('y') is not None else (box[1] + box[3]) / 2.0)
    # Dense ring search, nearest first. A badge row needs a 60 px slide onto a
    # free patch, and a ring edge needs 40–80 px; coarse box-sized steps gave
    # neither, so a crowded row ended up either untouched or thrown across the
    # frame. The grid is 16 px and the reach is the same as before.
    rx, ry = min(CHROME_REACH[0], 0.42 * W), CHROME_REACH[1]
    grid = 16.0
    offs = []
    ix = 0
    while ix * grid <= rx:
        iy = 0
        while iy * grid <= ry:
            for sx in ((0,) if ix == 0 else (-1, 1)):
                for sy in ((0,) if iy == 0 else (-1, 1)):
                    offs.append((sx * ix * grid, sy * iy * grid))
            iy += 1
        ix += 1
    offs.sort(key=lambda s: math.hypot(s[0], s[1]))
    best = None
    for ox, oy in offs:
        nx, ny = x0 + ox, y0 + oy
        bx = (nx - bw / 2.0, ny - bh / 2.0, nx + bw / 2.0, ny + bh / 2.0)
        if bx[0] < SAFE_X0 - 40 or bx[2] > SAFE_X1 + 40:
            continue
        if bx[1] < SAFE_Y0 - 40 or bx[3] > SAFE_Y1 + 40:
            continue
        band = _band_box()
        if band and _overlap(bx, band, BAND_CLEAR_MIN):
            continue
        if any(_overlap(bx, ob, 10.0) for ob in fixed_list):
            continue
        best = (nx, ny, bx)
        break
    if best is None:
        return False
    nx, ny, bx = best
    if abs(nx - x0) <= 0.5 and abs(ny - y0) <= 0.5:
        return False
    e['_moved_from'] = (round(x0, 1), round(y0, 1))
    if e.get('lon') is not None and e.get('lat') is not None:
        # place-bound chrome: keep the map anchor, move by a pixel offset
        # (writing x/y would be overwritten by the projection next frame)
        old = e.get('_chrome_dxy') or (0.0, 0.0)
        e['_chrome_dxy'] = (round(float(old[0]) + (nx - x0), 1),
                            round(float(old[1]) + (ny - y0), 1))
    else:
        e['x'], e['y'] = float(round(nx, 1)), float(round(ny, 1))
    e['_chrome_box'] = tuple(round(v, 1) for v in bx)
    return True


def _line_mask(plan, cam, t, scale=0.25):
    """Low-res mask of drawn network polylines (shared link_geometry)."""
    from PIL import Image, ImageDraw
    import numpy as np
    m = Image.new('L', (int(W * scale), int(H * scale)), 0)
    d = ImageDraw.Draw(m)
    from .network import link_geometry
    for e in plan.get('elements') or []:
        if not e.get('nodes') or not _active(e, t):
            continue
        g = link_geometry(e, cam, t)
        for _, Q in g['ew'] + g['ns']:
            d.line([(x * scale, y * scale) for x, y in Q], fill=255, width=max(2, int(18 * scale)))
    return np.asarray(m) > 0


def card_obstacles(plan, cam, t, skip=None):
    """Every on-screen box a stat card must not touch at t (pins included)."""
    obs = []
    for e in plan.get('elements') or []:
        if e is skip:
            continue
        kind = e.get('kind') or ''
        if kind == 'factory_count':
            b = countgrid_box(e, cam, t)
            if b:
                obs.append(('grid', b))
        elif kind == 'factory_countup':
            b = countup_box(e, cam, t)
            if b:
                obs.append(('countup', b))
        elif kind == 'factory_maplabel':
            b = maplabel_box(e, cam, t)
            if b:
                obs.append(('pill', b))
        elif kind in ('factory_explosion', 'factory_stamp'):
            b = event_box(e, cam, t)
            if b:
                obs.append(('event', b))
        elif kind == 'factory_kinetic':
            b = caption_box(e, t)
            if b:
                obs.append(('caption', b))
        elif kind in ('factory_inset', 'factory_imageinset'):
            b = inset_box(e, t)
            if b:
                obs.append(('inset', b))
        elif e.get('nodes'):
            obs += [('net', b) for _, b in network_label_boxes(e, cam, t)]
            obs += [('pin', b) for _, b in network_pin_boxes(e, cam, t)]
    return obs


def place_stat_cards(plan):
    """Put each CountUp card in clear sea / empty space for its whole window.

    Hard: no overlap (≥MARGIN) with pins, node labels, pills, events, insets
    or captions at the card's start, middle and end. Soft score: ocean under
    the card, minus cable lines under it, minus distance from the default.
    """
    import numpy as np
    from .searoute import screen_ocean_mask
    for e in plan.get('elements') or []:
        if e.get('kind') != 'factory_countup' or e.get('xy_locked'):
            continue
        a, b = float(e['a']), float(e['b'])
        ts = sorted({round(a + min(0.35, (b - a) / 3), 3), round((a + b) / 2, 3),
                     round(max(a, b - 0.25), 3)})
        cams = []
        for t in ts:
            try:
                cams.append((t, _cam_at(plan, t)))
            except Exception:
                pass
        if not cams:
            continue
        w, h, top = countup_size(e)
        tm, cm = cams[len(cams) // 2]
        try:
            ocean = screen_ocean_mask(cm, 0.25)
        except Exception:
            ocean = None
        lines = _line_mask(plan, cm, tm)
        obs = [(t, cam, card_obstacles(plan, cam, t, skip=e)) for t, cam in cams]
        best, best_s = None, -1e9
        x0, x1 = 40 + w / 2.0, W - 40 - w / 2.0
        for cy in range(int(CARD_Y0 + top), int(CARD_Y1 - (h - top)) + 1, 30):
            for cx in np.linspace(x0, max(x0, x1), 9):
                box = (cx - w / 2.0, cy - top, cx + w / 2.0, cy - top + h)
                if any(_overlap(box, ob, 48.0 if kind == 'grid' else 24.0)
                       for _, _, lst in obs for kind, ob in lst):
                    continue
                sx0, sy0 = int(box[0] * 0.25), int(box[1] * 0.25)
                sx1, sy1 = int(box[2] * 0.25), int(box[3] * 0.25)
                sea = float(ocean[sy0:sy1, sx0:sx1].mean()) if ocean is not None else 0.5
                cab = float(lines[sy0:sy1, sx0:sx1].mean())
                dist = math.hypot(cx - W / 2.0, cy - 520) / 1000.0
                s = sea - 6.0 * cab - 0.25 * dist
                if s > best_s:
                    best, best_s = (float(cx), float(cy)), s
        if best:
            e['xy'] = best
            e['card_score'] = round(best_s, 3)


def resolve_layout(plan):
    """Mutate maplabel layout windows and network hide_labels. Idempotent enough."""
    beats = list(plan.get('beats') or [])
    elements = list(plan.get('elements') or [])
    if elements and plan.get('place_chrome', True):
        # Runs before the beat work so a still-only plan (no beats) is fixed too.
        # A camera is needed for the map-anchored pieces (gauge, blast): without
        # one they would not be obstacles and a sign could land on a gauge.
        cam, tc = None, 0.5 * float(plan.get('total') or 10.0)
        try:
            cam = _cam_at(plan, tc)
        except Exception:
            cam = None
        # terrain first (physical: a hull cannot stand on land), then the
        # badges above the subtitle band, then the chrome solve so a sign walks
        # off the prop/gauge it was posted on
        try:
            plan['terrain_moves'] = snap_props_to_terrain(plan, cam=cam, t=tc)
        except Exception:
            pass
        try:
            plan['band_moves'] = keep_chrome_above_band(plan)
        except Exception:
            pass
        try:
            plan['chrome_moves'] = resolve_chrome_collisions(plan, cam=cam, t=tc)
        except Exception:
            pass
    if not beats or not elements:
        return plan
    if plan.get('place_cards', True):
        place_stat_cards(plan)
    _dedupe_maplabels(beats, elements)
    _hide_maplabel_if_network_dup(beats, elements)

    for b in beats:
        t0, t1 = float(b['t0']), float(b['t1'])
        t = (t0 + t1) / 2.0
        try:
            cam = _cam_at(plan, t)
        except Exception:
            continue
        slams = []
        events = []
        captions = []
        insets = []
        for e in elements:
            kind = e.get('kind') or ''
            if kind == 'factory_countup':
                box = countup_box(e, cam, t)
                if box:
                    slams.append(box)
            elif kind in ('factory_explosion', 'factory_stamp'):
                box = event_box(e, cam, t)
                if box:
                    events.append(box)
            elif kind == 'factory_statpills' and _active(e, t):
                items = e.get('items') or []
                slams.append((48, 200, 430, 200 + 72 * max(1, len(items))))
            elif kind == 'factory_kinetic':
                box = caption_box(e, t)
                if box:
                    captions.append(box)
            elif kind in ('factory_inset', 'factory_imageinset'):
                box = inset_box(e, t)
                if box:
                    insets.append(box)
        pins = []
        for e in elements:
            if e.get('nodes'):
                pins += [bx for _, bx in network_pin_boxes(e, cam, t)]
        reserved = slams + events + captions + insets + pins

        placed = []
        for e in elements:
            if e.get('kind') != 'factory_maplabel':
                continue
            overlap = min(float(e.get('b') or 0), t1) - max(float(e.get('a') or 0), t0)
            if overlap < 0.05:
                continue
            if layout_at(e, t) and layout_at(e, t).get('hide'):
                continue
            dxy, box, hide = _place_pill(cam, e, reserved + placed, t)
            win = {'a': t0, 'b': t1, 'dxy': dxy, 'hide': bool(hide)}
            e.setdefault('layout', []).append(win)
            if box and not hide:
                placed.append(box)

        for e in elements:
            if not (e.get('kind') == 'factory_network' or e.get('nodes')):
                continue
            for name, box in network_label_boxes(e, cam, t):
                # Hide under a slam / stat card only at beat mid; the dense
                # pass below also yields to captions and insets.
                if any(_overlap(box, r) for r in slams):
                    e.setdefault('hide_labels', []).append(
                        {'name': name, 'a': t0, 'b': t1})

    # Dense pass: captions and insets persist for the beat, and camera motion
    # can slide a node name into them on frames the mid-sample missed.
    total = float(plan.get('total') or beats[-1]['t1'])
    step = 1.0 / 30.0
    t = 0.0
    nudge_opts = [(0, -80), (0, 80), (-100, 0), (100, 0),
                  (0, -140), (-90, -60), (90, -60), (0, 120), (-120, 40), (120, 40)]
    while t <= total + 1e-9:
        try:
            cam = _cam_at(plan, t)
        except Exception:
            t += step
            continue
        obstacles = _collect_obstacles(elements, cam, t, include_events=False)
        for e in elements:
            if not (e.get('kind') == 'factory_network' or e.get('nodes')):
                continue
            # measure raw (un-hidden) boxes by temporarily ignoring our own windows
            raw_hidden = list(e.get('hide_labels') or [])
            for n in e.get('nodes') or []:
                nid, lon, lat, name = _node_ll(n)
                if nid is None:
                    continue
                nm = name or str(nid).replace('_', ' ').title()
                label_set = set(str(x) for x in (e.get('labels') or []))
                cut = e.get('cut') or {}
                cut_until = cut.get('until')
                cut_label_t = cut.get('label_t', cut.get('t'))
                cut_on = (str(cut.get('id') or '') == str(nid)
                          and cut_label_t is not None and t >= float(cut_label_t)
                          and (cut_until is None or t <= float(cut_until) + 0.45))
                show = nid in label_set or cut_on
                if not show:
                    continue
                adj, dxy = _label_adjust(raw_hidden, nid, nm, t)
                if adj == 'hide':
                    continue
                x, y = cam(float(lon), float(lat))
                r = float(e.get('node_d') or 110) / 2.0
                textn = f'{nm} cut' if cut_on else nm
                tw, th = _net_label_wh(textn)
                ox = dxy[0] if dxy else 0.0
                oy = dxy[1] if dxy else 0.0
                box0 = _box_from_center(x + ox, y + r + 30 + oy, tw, th)
                if not any(_overlap(box0, rbox) for rbox in obstacles):
                    continue
                placed = False
                for dx, dy in nudge_opts:
                    box = _box_from_center(x + dx, y + r + 30 + dy, tw, th)
                    if any(_overlap(box, rbox) for rbox in obstacles):
                        continue
                    e.setdefault('hide_labels', []).append(
                        {'name': _norm(nm), 'a': t, 'b': t + step + 1e-3, 'dxy': (dx, dy)})
                    placed = True
                    break
                if not placed:
                    e.setdefault('hide_labels', []).append(
                        {'name': _norm(nm), 'a': t, 'b': t + step + 1e-3})
        t += step

    t = 0.0
    while t <= total + 1e-9:
        try:
            cam = _cam_at(plan, t)
        except Exception:
            t += step
            continue
        scored = []
        for e in elements:
            if not (e.get('kind') == 'factory_network' or e.get('nodes')):
                continue
            for name, box in network_label_boxes(e, cam, t):
                cx = (box[0] + box[2]) / 2.0
                cy = (box[1] + box[3]) / 2.0
                pri = abs(cx - W / 2.0) + abs(cy - H / 2.0)
                scored.append((pri, e, name, box))
        scored.sort(key=lambda row: row[0])
        kept = []
        for pri, e, name, box in scored:
            if any(_overlap(box, kb) for kb in kept):
                e.setdefault('hide_labels', []).append(
                    {'name': name, 'a': t, 'b': t + step + 1e-3})
            else:
                kept.append(box)
        t += step

    t = 0.0
    while t <= total + 1e-9:
        try:
            cam = _cam_at(plan, t)
        except Exception:
            t += step
            continue
        obstacles = []
        for e in elements:
            kind = e.get('kind') or ''
            if kind == 'factory_kinetic':
                box = caption_box(e, t)
                if box:
                    obstacles.append(box)
            elif kind in ('factory_inset', 'factory_imageinset'):
                box = inset_box(e, t)
                if box:
                    obstacles.append(box)
            elif kind == 'factory_countup':
                box = countup_box(e, cam, t)
                if box:
                    obstacles.append(box)
        if obstacles:
            for e in elements:
                if e.get('kind') != 'factory_maplabel' or not _active(e, t):
                    continue
                box = maplabel_box(e, cam, t)
                if box and any(_overlap(box, rbox) for rbox in obstacles):
                    e.setdefault('layout', []).append(
                        {'a': t, 'b': t + step + 1e-3, 'hide': True})
        t += step
    return plan


def collect_chrome(plan, t):
    """Visible chrome boxes at t, after layout. For QC gates."""
    cam = _cam_at(plan, t)
    items = []
    for e in plan.get('elements') or []:
        kind = e.get('kind') or ''
        if kind == 'factory_count':
            box = countgrid_box(e, t=t)
            if box:
                items.append(('grid', e.get('txt') or 'countgrid', box))
        elif kind == 'factory_countup':
            box = countup_box(e, cam, t)
            if box:
                items.append(('countup', e.get('txt') or 'countup', box))
        elif kind == 'factory_maplabel':
            box = maplabel_box(e, cam, t)
            if box:
                items.append(('pill', e.get('text') or '', box))
        elif kind in ('factory_explosion', 'factory_stamp'):
            box = event_box(e, cam, t)
            if box:
                items.append((kind.replace('factory_', ''), e.get('txt') or kind, box))
        elif kind == 'factory_statpills' and _active(e, t):
            items.append(('stat', 'statpills', (48, 200, 430, 280)))
        elif kind == 'factory_network' or e.get('nodes'):
            for name, box in network_label_boxes(e, cam, t):
                items.append(('net', name, box))
        elif kind == 'factory_kinetic':
            box = caption_box(e, t)
            if box:
                items.append(('caption', (e.get('text') or 'caption')[:24], box))
        elif kind in ('factory_inset', 'factory_imageinset'):
            box = inset_box(e, t)
            if box:
                items.append(('inset', e.get('title') or e.get('txt') or 'inset', box))
        elif kind == 'factory_iconbubble':
            # a badge paints its disc *and* a caption under it; the badge only
            # counts while it is on screen
            if _active(e, t):
                box = chrome_box(e, cam, t)
                if box:
                    items.append(('bubble', e.get('txt') or 'iconbubble', box))
        elif kind in ('factory_rings', 'tide_gauge', 'factory_roadsign'):
            if _active(e, t):
                box = chrome_box(e, cam, t)
                if box:
                    items.append((('rings' if kind == 'factory_rings' else
                                    ('gauge' if kind == 'tide_gauge' else 'sign')),
                                   e.get('txt') or kind, box))
    return items


def check_collisions(plan):
    findings = []
    for b in plan.get('beats') or []:
        t = (float(b['t0']) + float(b['t1'])) / 2.0
        try:
            items = collect_chrome(plan, t)
        except Exception as exc:
            findings.append(f'CHROME_LAYOUT t={t:.2f}s inspect failed: {exc}')
            continue
        slams = [it for it in items if it[0] in ('countup', 'stat')]
        grids = [it for it in items if it[0] == 'grid']
        events = [it for it in items if it[0] in ('explosion', 'stamp')]
        pills = [it for it in items if it[0] == 'pill']
        nets = [it for it in items if it[0] == 'net']
        # A CountGrid (the 261-ship / 75,000-troop block) is chrome a stat card
        # may not touch either: the Inchon '261' landed on the ship grid's right
        # column because the grid was not an obstacle anywhere.
        for ha, hb, hbox in slams + events:
            for ga, gb, gbox in grids:
                if _overlap(hbox, gbox, 32.0):
                    findings.append(
                        f"CHROME_OVERLAP {b.get('id')} t={t:.2f}s {ha}:{hb} hits "
                        f"grid:{gb} (need ≥32px gap)")
        # Network node names may sit next to their own cut stamp; pills may not.
        for ha, hb, hbox in slams:
            for la, lb, lbox in pills + nets:
                if _overlap(hbox, lbox, MARGIN):
                    findings.append(
                        f"CHROME_OVERLAP {b.get('id')} t={t:.2f}s {ha}:{hb} hits {la}:{lb} "
                        f"(need ≥{MARGIN:.0f}px gap)")
        for ha, hb, hbox in events:
            for la, lb, lbox in pills:
                if _overlap(hbox, lbox, MARGIN):
                    findings.append(
                        f"CHROME_OVERLAP {b.get('id')} t={t:.2f}s {ha}:{hb} hits {la}:{lb} "
                        f"(need ≥{MARGIN:.0f}px gap)")
        pills = [it for it in items if it[0] == 'pill']
        for i, (a0, n0, b0) in enumerate(pills):
            for a1, n1, b1 in pills[i + 1:]:
                if _overlap(b0, b1, MARGIN):
                    findings.append(
                        f"CHROME_OVERLAP {b.get('id')} t={t:.2f}s pills {n0!r} & {n1!r}")
        # CAPTION_CLEAR — a badge or a posted sign is furniture in front of the
        # words, so its body (a badge's caption included) must finish above the
        # subtitle band. Measured defect: fundy_tide 11.00 s printed the TIDE
        # badge's caption and its leader dot through `two high tides a day`.
        band = None
        try:
            from .refdevices import caption_band_top
            band = float(caption_band_top())
        except Exception:
            band = None
        for ca, cn, cb in items:
            if ca == 'caption':
                band = cb[1] if band is None else min(band, cb[1])
        if band:
            for ka, kn, kb in items:
                if ka not in ('bubble', 'sign'):
                    continue
                if kb[3] > band - 4.0:
                    findings.append(
                        f"CAPTION_CLEAR {b.get('id')} t={t:.2f}s {ka}:{kn} reaches "
                        f"y={kb[3]:.0f}, inside the caption band (top {band:.0f})")
        # ROAD_SIGN_CLEAR — a sign posted on the map may not sit on the gauge or
        # target ring that marks the place it is commenting on (fundy_tide
        # 43.00 s put the WALK AT LOW sign over the ring's right edge).
        for sa, sn, sb in [it for it in items if it[0] == 'sign']:
            for oa, on, ob in items:
                if oa not in ('gauge', 'rings'):
                    continue
                if _overlap(sb, ob, 8.0):
                    findings.append(
                        f"ROAD_SIGN_CLEAR {b.get('id')} t={t:.2f}s sign {sn!r} sits on "
                        f"{oa}:{on} — separate them (layout.resolve_chrome_collisions)")
    return findings


def check_pill_safe(plan):
    findings = []
    for b in plan.get('beats') or []:
        t = (float(b['t0']) + float(b['t1'])) / 2.0
        try:
            items = collect_chrome(plan, t)
        except Exception:
            continue
        for kind, name, box in items:
            if kind != 'pill':
                continue
            if box[0] < PILL_X0 - 0.5 or box[2] > PILL_X1 + 0.5:
                findings.append(
                    f"PILL_CLIP {b.get('id')} {name!r} x=[{box[0]:.0f},{box[2]:.0f}] "
                    f"outside {PILL_X0}–{PILL_X1}")
            if box[1] < PILL_Y0 - 0.5 or box[3] > PILL_Y1 + 0.5:
                findings.append(
                    f"PILL_CLIP {b.get('id')} {name!r} y=[{box[1]:.0f},{box[3]:.0f}] "
                    f"outside {PILL_Y0}–{PILL_Y1}")
    return findings


def check_duplicate_pills(plan):
    findings = []
    for b in plan.get('beats') or []:
        t = (float(b['t0']) + float(b['t1'])) / 2.0
        try:
            items = collect_chrome(plan, t)
        except Exception:
            continue
        seen = {}
        for kind, name, box in items:
            if kind not in ('pill', 'net'):
                continue
            key = _norm(name.replace(' cut', ''))
            seen.setdefault(key, []).append(kind)
        for key, kinds in seen.items():
            if len(kinds) > 1:
                findings.append(
                    f"DUP_PILL {b.get('id')} {key!r} appears {len(kinds)}× ({','.join(kinds)})")
        for kind, name, box in items:
            if kind != 'pill':
                continue
            for hk, hn, hbox in items:
                if hk in ('explosion', 'stamp') and _overlap(box, hbox, MARGIN):
                    findings.append(
                        f"PILL_ON_EVENT {b.get('id')} {name!r} overlaps {hk}")
    return findings


def _iter_times(plan, step=1.0 / 30.0):
    total = float(plan.get('total') or 0)
    beats = plan.get('beats') or []
    if not total and beats:
        total = float(beats[-1]['t1'])
    t = 0.0
    while t <= total + 1e-9:
        yield t
        t += step


def check_caption_vs_labels(plan):
    """Zero caption-band / kinetic vs network or pill label overlap on every frame."""
    findings = []
    for t in _iter_times(plan):
        try:
            items = collect_chrome(plan, t)
        except Exception as exc:
            findings.append(f'CAPTION_LABEL t={t:.2f}s inspect failed: {exc}')
            continue
        caps = [it for it in items if it[0] == 'caption']
        labs = [it for it in items if it[0] in ('net', 'pill')]
        for ca, cn, cb in caps:
            for la, ln, lb in labs:
                if _overlap(cb, lb, MARGIN):
                    findings.append(
                        f"CAPTION_LABEL t={t:.2f}s caption {cn!r} overlaps {la}:{ln}")
                    if len(findings) >= 12:
                        return findings
    return findings


def check_inset_vs_labels(plan):
    """Insets (fiber cards, system lists) must not cover labels."""
    findings = []
    for t in _iter_times(plan):
        try:
            items = collect_chrome(plan, t)
        except Exception:
            continue
        insets = [it for it in items if it[0] == 'inset']
        labs = [it for it in items if it[0] in ('net', 'pill')]
        for ia, inm, ib in insets:
            for la, ln, lb in labs:
                if _overlap(ib, lb, MARGIN):
                    findings.append(
                        f"INSET_LABEL t={t:.2f}s inset {inm!r} overlaps {la}:{ln}")
                    if len(findings) >= 12:
                        return findings
    return findings
