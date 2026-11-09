"""Shared label grammar: WORDS <= 3, at most 1 figure, <= 3 labels, safe-area clamp, spatial dedupe."""
from __future__ import annotations
import math
from .core import (W, H, WHITE, INK, text_sprite, paste,
                   SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1,
                   UI_RIGHT_X, UI_RIGHT_Y0, UI_BOTTOM_Y,
                   WORDS_MAX, NUMBERS_MAX, CLUTTER_MAX)

_SHORTEN = [
    ('Strait of Hormuz', 'Hormuz'),
    ('Cape of Good Hope', 'Cape'),
    ('Suez Canal', 'Suez'),
    ('Bab el-Mandeb', 'Mandeb'),
    ('Bab el Mandeb', 'Mandeb'),
    ('Bab-el-Mandeb', 'Mandeb'),
    ('Red Sea primary', 'Red Sea'),
    ('Cape reroute', 'Cape'),
    (' million b/d', 'M'),
    ('M b/d', 'M'),
    (' b/d', ''),
    ('El Giza', 'Giza'),
    ('Al Jizah', 'Giza'),
]

_items = []


def reset():
    _items.clear()


def words(text):
    return [w for w in str(text).split() if any(c.isalnum() for c in w)]


def nwords(text):
    return len(words(text))


def has_figure(text):
    return any(c.isdigit() for c in str(text))


def squeeze(text, limit=WORDS_MAX):
    s = ' '.join(str(text).split())
    for a, b in _SHORTEN:
        s = s.replace(a, b)
    s = ' '.join(s.split())
    ws = words(s)
    if len(ws) <= limit:
        return s
    # keep a trailing figure if present
    fig = [w for w in ws if any(c.isdigit() for c in w)]
    keep = ws[:limit]
    if fig and fig[-1] not in keep:
        keep = ws[: max(0, limit - 1)] + [fig[-1]]
    return ' '.join(keep[:limit])


def _box(spr, x, y):
    return [x - spr.width / 2, y - spr.height / 2, x + spr.width / 2, y + spr.height / 2]


def _clamp_center(spr, x, y):
    hw, hh = spr.width / 2, spr.height / 2
    x = min(max(x, SAFE_X0 + hw), SAFE_X1 - hw)
    y = min(max(y, SAFE_Y0 + hh), SAFE_Y1 - hh)
    # YouTube right-rail / bottom bar
    if y + hh > UI_RIGHT_Y0:
        x = min(x, UI_RIGHT_X - hw)
    y = min(y, UI_BOTTOM_Y - hh)
    return x, y


def _anchor_on_map(ax, ay):
    if ax < SAFE_X0 - 60 or ay < SAFE_Y0 - 60:
        return False
    if ay > UI_BOTTOM_Y + 40 or ay > SAFE_Y1 + 80:
        return False
    if ax > UI_RIGHT_X + 40 and ay > UI_RIGHT_Y0:
        return False
    return True


def overlap_frac(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    inter = (x1 - x0) * (y1 - y0)
    return inter / max(1.0, min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1])))


def propose(text, x, y, col=WHITE, size=34, stroke=6, kind='text',
            priority=0, ax=None, ay=None, figure=None, draw=True):
    """Queue a label. Drawn later by flush() so clutter/number caps can be applied globally."""
    text = squeeze(text)
    if not text or nwords(text) == 0:
        return
    if not _anchor_on_map(ax if ax is not None else x, ay if ay is not None else y):
        return
    fig = has_figure(text) if figure is None else bool(figure)
    _items.append(dict(text=text, x=x, y=y, col=col, size=size, stroke=stroke,
                       kind=kind, priority=int(priority), ax=ax if ax is not None else x,
                       ay=ay if ay is not None else y, figure=fig, draw=draw))


def flush(fr):
    if not _items:
        return []
    items = sorted(_items, key=lambda it: (-it['priority'], -it['size']))
    # spatial dedupe: if anchors are close, keep the higher-priority item
    kept = []
    for it in items:
        too_close = False
        for k in kept:
            if math.hypot(it['ax'] - k['ax'], it['ay'] - k['ay']) < 80:
                too_close = True
                break
        if too_close:
            continue
        kept.append(it)
    # caps
    out = []
    n_fig = 0
    for it in kept:
        if it['kind'] == 'year':
            out.append(it)
            continue
        if it['figure'] and n_fig >= NUMBERS_MAX:
            # drop the figure, keep a nameless? just drop
            continue
        if sum(1 for x in out if x['kind'] != 'year') + (0 if it['kind'] == 'year' else 1) > CLUTTER_MAX:
            # count year toward clutter as well
            pass
        if len(out) >= CLUTTER_MAX:
            continue
        if it['figure']:
            n_fig += 1
        out.append(it)
    drawn = []
    for it in out:
        if it['kind'] == 'year' or not it.get('draw', True):
            drawn.append(dict(it, box=[it['x'] - 8, it['y'] - 8, it['x'] + 8, it['y'] + 8]))
            continue
        spr = text_sprite(it['text'], it['size'], it['col'], stroke=it['stroke'])
        x, y = _clamp_center(spr, it['x'], it['y'])
        # if still overlapping a previous box, nudge down
        box = _box(spr, x, y)
        for prev in drawn:
            if overlap_frac(box, prev['box']) > 0.04:
                y = prev['box'][3] + spr.height / 2 + 8
                x, y = _clamp_center(spr, x, y)
                box = _box(spr, x, y)
        paste(fr, spr, x, y, 1.0, 1.0)
        it = dict(it, x=x, y=y, box=box)
        drawn.append(it)
    _items.clear()
    return drawn
