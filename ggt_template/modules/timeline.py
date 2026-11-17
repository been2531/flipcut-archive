"""Timeline Engine — a year counter that drives state changes.
Playlist fit: Border Wars, World on Edge, Global Flows (then vs now).

The year pill is the state clock: callers supply keyed states
[{year, ...payload}]. At time t the engine reports the active year
and a 0–1 blend into the next key so other modules can retarget.
"""
from __future__ import annotations
from PIL import Image, ImageDraw
from .core import (WHITE, INK, RED, W, H, env, ease, paste, text_sprite, font, load_json,
                   SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1)
from . import labels
from .extras import format_date, RING_GOLD
from .core import dive_react

KIND = 'factory_timeline'

def Timeline(keys, anchor=('scr', W/2, 230), a=0, b=10, host=None, txt='year',
             chrome=None, fs=None, nudge_first=False, nudge_at=None):
    """keys: [(t, year), ...] or [{'t':, 'year':, ...extra}].

    chrome: 'year_flare' (ref3 1979), 'white_title' (ref4 f_0169),
    'gold_title' (ref4 f_0055), or None (auto from the year string).
    nudge_first: the *first* key is a state change (a beat-level Timeline whose
    year differs from the previous beat's), so the camera reacts once then
    holds — the old reacts-only-tail rule left CAM_REACT firing on story compiles
    where every beat owns a single-key Timeline.
    """
    norm = []
    for k in keys:
        if isinstance(k, dict):
            norm.append(k)
        else:
            norm.append({'t': k[0], 'year': k[1]})
    norm = sorted(norm, key=lambda x: x['t'])
    reacts = [{'t': float(k['t']), 'pan_h': 0.03, 'rot': 0.55, 'dur': 0.40}
              for k in norm[1:]]
    if nudge_first and norm:
        reacts.insert(0, {'t': float(nudge_at if nudge_at is not None else norm[0]['t']),
                          'pan_h': 0.03, 'rot': 0.55, 'dur': 0.40})
    e = dict(kind=KIND, keys=norm, anchor=anchor, a=a, b=b, txt=txt, layer='top',
             cam_reacts=reacts, chrome=chrome, fs=fs)
    return _emit(e, host)

def from_events(a, b, times=None, host=None):
    """Load timeline_events.json and spread the events across [a,b]."""
    ev = load_json('timeline_events.json')['events']
    if times is None:
        n = len(ev)
        times = [a + (b-a-0.8)*i/max(1, n-1) for i in range(n)]
    keys = []
    for t, e in zip(times, ev):
        keys.append({'t': t, 'year': e['year'], 'label': e.get('label',''), 'fact': e.get('fact','')})
    return Timeline(keys, a=a, b=b, host=host)

def active(e, t):
    """Return (year, u_to_next, key, next_key). u=0 just after this key."""
    keys = e['keys']
    if t <= keys[0]['t']:
        return keys[0]['year'], 0.0, keys[0], keys[0]
    if t >= keys[-1]['t']:
        return keys[-1]['year'], 0.0, keys[-1], keys[-1]
    for a,b in zip(keys, keys[1:]):
        if a['t'] <= t <= b['t']:
            u = (t-a['t'])/max(1e-6, b['t']-a['t'])
            return a['year'], u, a, b
    return keys[-1]['year'], 0.0, keys[-1], keys[-1]

def _emit(e, host):
    if host is not None:
        host.append(e); return e
    try:
        import anim
        return anim._add(**e)
    except Exception:
        return e


def _pill(year, sub=''):
    """Year or full-date chrome ~9% of frame height, subtitle squeezed to <= 3 words."""
    from .labels import squeeze
    try:
        from .extras import format_date
        ytxt = format_date(year)
        if ytxt == str(year) and str(year).isdigit():
            ytxt = str(int(year))
    except Exception:
        ytxt = str(year)
        try:
            ytxt = str(int(year))
        except (TypeError, ValueError):
            pass
    sub = squeeze(sub, 3) if sub else ''
    target = int(round(0.09 * H))          # pill height
    year_fs = max(72, int(target * 0.62))  # ~107 when target=173
    sub_fs = 32 if sub else 0
    tf = font(year_fs)
    sf = font(sub_fs) if sub else None
    dummy = Image.new('RGBA', (8, 8)); d = ImageDraw.Draw(dummy)
    bx = d.textbbox((0, 0), ytxt, font=tf)
    tw, th = bx[2] - bx[0], bx[3] - bx[1]
    sw = sh = 0
    if sub:
        sb = d.textbbox((0, 0), sub, font=sf)
        sw, sh = sb[2] - sb[0], sb[3] - sb[1]
    pad_x, pad_y = 28, 16
    w = max(tw, sw) + pad_x * 2
    h = th + (sh + 6 if sub else 0) + pad_y * 2
    # pad extra so total height is ~9% H
    if h < target:
        extra = target - h
        pad_y += extra // 2
        h = th + (sh + 6 if sub else 0) + pad_y * 2
    im = Image.new('RGBA', (int(w), int(h)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=22, fill=RED + (235,), outline=(255, 255, 255, 230), width=3)
    d.text(((w - tw) / 2, pad_y - bx[1] - 2), ytxt, font=tf, fill=WHITE + (255,))
    if sub:
        d.text(((w - sw) / 2, pad_y + th + 2), sub, font=sf, fill=(255, 230, 230, 255))
    return im


def _is_full_date(val):
    s = str(val or '')
    return len(s) >= 10 and s[4] == '-' and s[7] == '-'


DATE_GOLD_COPY = (235, 214, 42)  # bold yellow date on ref4 f_0055 (A street)
DATE_GOLD_STORY = (211, 203, 51)  # measured mean of gold date pixels on rings_9.0 (B story)
try:  # host-resolved faces (frozen host paths first)
    from ..paths import roboto as _roboto, montserrat as _montserrat
except Exception:
    from paths import roboto as _roboto, montserrat as _montserrat
ROBOTO_VAR = _roboto('regular')
MONTSERRAT_VAR = _montserrat('bold')


def _year_counter_sprite(year, fs=110):
    """ref3 1979 grammar: large white year with a faint line under it."""
    from PIL import Image, ImageDraw, ImageFilter
    spr = text_sprite(str(year), size=int(fs), col=WHITE, stroke=8,
                      font_path=MONTSERRAT_VAR, weight=700)
    # Full-width canvas so the under-line can span the ocean as in the ref.
    cw = W
    ch = spr.height + 56
    canvas = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    year_cx = cw / 2.0
    year_cy = spr.height / 2.0 + 10
    # Faint bright horizontal line just under the baseline (ref3 t5.5).
    flare = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(flare)
    line_y = int(year_cy + spr.height * 0.36)
    d.rectangle([30, line_y - 5, cw - 30, line_y + 5], fill=(255, 255, 255, 45))
    d.rectangle([70, line_y - 2, cw - 70, line_y + 2], fill=(255, 255, 255, 110))
    d.rectangle([40, line_y, cw - 40, line_y + 1], fill=(255, 255, 255, 210))
    flare = flare.filter(ImageFilter.GaussianBlur(radius=3.2))
    d = ImageDraw.Draw(flare)
    d.rectangle([50, line_y, cw - 50, line_y], fill=(255, 255, 255, 200))
    canvas.alpha_composite(flare)
    paste(canvas, spr, year_cx, year_cy, 1.0, 1.0)
    return canvas


def _white_title(text, fs=80):
    """ref4 f_0169 date title: large white Montserrat with a soft dark stroke."""
    return text_sprite(text, size=int(fs), col=WHITE, stroke=8,
                       font_path=MONTSERRAT_VAR, weight=700)


def _gold_title(text, col=None, plain=False):
    """Ref4 f_0055: big gold date (measured body ~40-50 px / full bbox h=121, w~510).

    A street stills use Montserrat Black 900 and DATE_GOLD_COPY.
    Story t4 passes col=DATE_GOLD_STORY and plain=True to keep its
    approved default font + measured gold.
    """
    from .style import is_copy
    fs = 80
    if col is None:
        col = DATE_GOLD_COPY if is_copy() else RING_GOLD
    if is_copy() and not plain:
        from .extras import MONTSERRAT_BOLD
        return text_sprite(text, size=fs, col=col, stroke=8,
                           font_path=MONTSERRAT_BOLD, weight=900)
    return text_sprite(text, size=fs, col=col, stroke=8)


def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.25, 0.18)
    if al <= 0:
        return
    keys = e.get('keys') or []
    if keys and t < float(keys[0]['t']) - 1e-6:
        return  # DATE_CHROME must not appear during the glide
    year, u, key, nxt = active(e, t)
    roll = 0.0
    prev_year = year
    prev_sub = ''
    for i, k in enumerate(e['keys']):
        if 0 <= t - k['t'] < 0.4:
            if i > 0:
                prev_year = e['keys'][i - 1]['year']
                prev_sub = e['keys'][i - 1].get('label', '')
                year = k['year']
                roll = 1 - (t - k['t']) / 0.4
            break
    sub = key.get('label') or ''
    # geo-anchor on the active key (lon/lat) falling back to view of stored coords
    def _pos(k, spr):
        if k.get('lon') is not None and k.get('lat') is not None:
            x, y = view(k['lon'], k['lat'])
            y = y - spr.height / 2 - 48
            return x, y
        anc = e.get('anchor') or ('scr', W / 2, 230)
        if anc[0] == 'geo':
            return view(anc[1], anc[2])
        return (anc[1] if anc[0] == 'scr' else W / 2,
                anc[2] if anc[0] == 'scr' else 230)

    def _clamp(spr, x, y):
        hw, hh = spr.width / 2, spr.height / 2
        return (min(max(x, SAFE_X0 + hw), SAFE_X1 - hw),
                min(max(y, SAFE_Y0 + hh), SAFE_Y1 - hh))

    from .style import is_copy
    chrome = (e.get('chrome') or key.get('chrome') or '')
    if not chrome:
        if _is_full_date(year) or _is_full_date(prev_year):
            chrome = 'gold_title'
        elif is_copy():
            chrome = 'year_flare'
    use_gold = chrome == 'gold_title'
    if chrome == 'year_flare':
        grow = ease(min(1.0, max(0.0, (t - float(key.get('t') or e['a'])) / 0.45)))
        spr = _year_counter_sprite(year, fs=int(e.get('fs') or 110))
        x, y = W / 2.0, float(key.get('cy') or 250.0)
        x, y = _clamp(spr, x, y)
        paste(fr, spr, x, y, al, 0.88 + 0.12 * grow)
        labels.propose(str(year), x, y, kind='year', priority=100,
                       size=int(0.09 * H), figure=False, ax=x, ay=y, draw=False)
        return
    if chrome == 'white_title':
        grow = ease(min(1.0, max(0.0, (t - float(key.get('t') or e['a'])) / 0.45)))
        from .extras import format_date as _fd
        import re
        txt = _fd(year) if _is_full_date(year) else str(year)
        # f_0169 writes "August 9, 1945" (no ordinal).
        txt = re.sub(r'(\d+)(?:st|nd|rd|th)', r'\1', txt)
        spr = _white_title(txt, fs=int(e.get('fs') or 80))
        if key.get('lon') is not None and key.get('lat') is not None:
            gx, gy = view(key['lon'], key['lat'])
            x, y = gx, gy - float(key.get('outer_px') or 200) / 2.0 - spr.height / 2
        else:
            x, y = _pos(key, spr)
        if key.get('cx') is not None:
            x = float(key['cx'])
        if key.get('cy') is not None:
            y = float(key['cy'])
        x, y = _clamp(spr, x, y)
        paste(fr, spr, x, y, al, 0.88 + 0.12 * grow)
        labels.propose(txt, x, y, kind='year', priority=100,
                       size=int(e.get('fs') or 80), figure=False, ax=x, ay=y, draw=False)
        return
    if use_gold:
        grow = ease(min(1.0, max(0.0, (t - float(key.get('t') or e['a'])) / 0.55)))
        txt = format_date(year)
        spr = _gold_title(txt, col=key.get('col'),
                          plain=bool(key.get('gold_plain')))
        # Centre the date over the rings (f_0055: date cy=680, rings cy=964, outer~450).
        if key.get('lon') is not None and key.get('lat') is not None:
            gx, gy = view(key['lon'], key['lat'])
            outer = float(key.get('outer_px') or 450)
            x = gx + float(key.get('dx') or 0)
            y = gy - outer / 2.0 - spr.height / 2.0 - 16 + float(key.get('dy') or 0)
        else:
            x, y = _pos(key, spr)
        # Authored dx (street date) must be allowed past SAFE_X; the wide
        # gold sprite was being recentred by _clamp and looked too centered.
        if key.get('dx') is None:
            x, y = _clamp(spr, x, y)
        paste(fr, spr, x, y, al, 0.86 + 0.14 * grow)
    elif roll > 0.02:
        a = _pill(prev_year, prev_sub)
        b = _pill(year, key.get('label', ''))
        x, y = _clamp(b, *_pos(key, b))
        paste(fr, a, x, y - 40 * (1 - roll), al * roll, 1.0)
        paste(fr, b, x, y + 40 * roll, al, 1.0)
        spr = b
    else:
        spr = _pill(year, sub)
        x, y = _pos(key, spr)
        if (key.get('lon') is not None and key.get('lat') is not None
                and key.get('outer_px')):
            # The date sits *above* the target rings and never on them (ref4
            # f_0055: date cy 680, rings centre 964, outer 450).
            outer = float(key.get('outer_px') or 450)
            gx, gy = view(key['lon'], key['lat'])
            x = gx + float(key.get('dx') or 0)
            y = gy - outer / 2.0 - spr.height / 2.0 - 16 + float(key.get('dy') or 0)
        x, y = _clamp(spr, x, y)
        paste(fr, spr, x, y, al, sc)
        e['_date_box'] = (x - spr.width / 2.0, y - spr.height / 2.0,
                          x + spr.width / 2.0, y + spr.height / 2.0)
        e['_date_h_pct'] = round(spr.height / float(H), 4)
    # reserve chrome slot; the pill itself is already painted
    labels.propose(format_date(year) or str(year), x, y, kind='year', priority=100,
                   size=int(0.09 * H), figure=False, ax=x, ay=y, draw=False)
