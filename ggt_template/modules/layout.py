"""Chrome layout: keep CountUp / pills / network labels from colliding or clipping.

Compile-time solver mutates element `layout` windows and network `hide_labels`.
Harvest demos never call this, so copy proofs stay frozen.
"""
from __future__ import annotations

import math

from .core import W, H, text_sprite, WHITE, pose_at, collect_reacts, Cam

MONTSERRAT_BOLD = '/usr/share/fonts/truetype/sand-box/google/Montserrat/Montserrat-VariableFont_wght.ttf'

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
        if kind == 'factory_countup':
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
                if any(_overlap(box, ob, 24.0) for _, _, lst in obs for _, ob in lst):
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
        if kind == 'factory_countup':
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
        events = [it for it in items if it[0] in ('explosion', 'stamp')]
        pills = [it for it in items if it[0] == 'pill']
        nets = [it for it in items if it[0] == 'net']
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
