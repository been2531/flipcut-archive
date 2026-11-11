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
        h += max(36, fs * 0.28)
    return w, h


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
    w, h = countup_size(e)
    return _box_from_center(float(x), float(y), w, h)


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
        show = nid in label_set or (cut_id and nid == cut_id and cut_t is not None and t >= float(cut_t))
        if not show:
            continue
        nm = name or str(nid).replace('_', ' ').title()
        if _label_hidden(hidden, nid, nm, t):
            continue
        x, y = cam(float(lon), float(lat))
        r = float(e.get('node_d') or 110) / 2.0
        text = f'{nm} cut' if (nid == cut_id and cut_t is not None and t >= float(cut_t)) else nm
        tw, th = max(48, 18 * max(1, len(text))), 40
        y_lab = y + r + 30
        out.append((_norm(nm), _box_from_center(x, y_lab, tw, th)))
    return out


def _label_hidden(hidden, nid, name, t):
    nl = _norm(name)
    ni = _norm(nid)
    for h in hidden or []:
        key = _norm(h.get('name') or h.get('id') or '')
        if key and key not in (nl, ni) and key not in nl and nl not in key:
            continue
        if float(h.get('a') or 0) - 1e-6 <= t <= float(h.get('b') or 0) + 1e-6:
            return True
    return False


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


def resolve_layout(plan):
    """Mutate maplabel layout windows and network hide_labels. Idempotent enough."""
    beats = list(plan.get('beats') or [])
    elements = list(plan.get('elements') or [])
    if not beats or not elements:
        return plan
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
        reserved = slams + events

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
                # Hide under a slam / stat card only. Cut labels may sit near
                # their stamp; colour-pills are the ones that must leave the blast.
                if any(_overlap(box, r) for r in slams):
                    e.setdefault('hide_labels', []).append(
                        {'name': name, 'a': t0, 'b': t1})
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
