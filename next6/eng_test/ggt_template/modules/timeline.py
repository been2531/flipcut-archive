"""Timeline Engine — a year counter that drives state changes.
Playlist fit: Border Wars, World on Edge, Global Flows (then vs now).

The year pill is the state clock: callers supply keyed states
[{year, ...payload}]. At time t the engine reports the active year
and a 0–1 blend into the next key so other modules can retarget.
"""
from __future__ import annotations
from PIL import Image, ImageDraw
from .core import (WHITE, INK, RED, W, H, env, ease, paste, text_sprite, font, load_json)

KIND = 'factory_timeline'

def Timeline(keys, anchor=('scr', W/2, 230), a=0, b=10, host=None, txt='year'):
    """keys: [(t, year), ...] or [{'t':, 'year':, ...extra}]."""
    norm = []
    for k in keys:
        if isinstance(k, dict):
            norm.append(k)
        else:
            norm.append({'t': k[0], 'year': k[1]})
    norm = sorted(norm, key=lambda x: x['t'])
    e = dict(kind=KIND, keys=norm, anchor=anchor, a=a, b=b, txt=txt, layer='top')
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
    ytxt = str(int(year))
    tf = font(72)
    sf = font(28) if sub else None
    dummy = Image.new('RGBA',(8,8)); d=ImageDraw.Draw(dummy)
    bx = d.textbbox((0,0), ytxt, font=tf)
    tw = bx[2]-bx[0]
    th = bx[3]-bx[1]
    sw = sh = 0
    if sub:
        sb = d.textbbox((0,0), sub, font=sf)
        sw, sh = sb[2]-sb[0], sb[3]-sb[1]
    pad_x, pad_y = 28, 14
    w = max(tw, sw) + pad_x*2
    h = th + (sh+6 if sub else 0) + pad_y*2
    im = Image.new('RGBA', (int(w), int(h)), (0,0,0,0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0,0,w-1,h-1], radius=18, fill=RED+(235,), outline=(255,255,255,230), width=3)
    d.text(((w-tw)/2, pad_y-bx[1]-2), ytxt, font=tf, fill=WHITE+(255,))
    if sub:
        d.text(((w-sw)/2, pad_y+th+2), sub, font=sf, fill=(255,230,230,255,))
    return im

def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.25, 0.18)
    if al <= 0:
        return
    year, u, key, nxt = active(e, t)
    # odometer: if we are within 0.35s after a key change, roll digits
    roll = 0.0
    prev_year = year
    for k in e['keys']:
        if 0 <= t - k['t'] < 0.4:
            # find previous
            idx = e['keys'].index(k)
            if idx > 0:
                prev_year = e['keys'][idx-1]['year']
                year = k['year']
                roll = 1 - (t-k['t'])/0.4
            break
    sub = key.get('label') or ''
    if roll > 0.02:
        a = _pill(prev_year, e['keys'][max(0, e['keys'].index(key)-1)].get('label',''))
        b = _pill(year, key.get('label',''))
        # slide old up, new in from below
        anc = e.get('anchor') or ('scr', W/2, 230)
        x = anc[1] if anc[0]=='scr' else W/2
        y = anc[2] if anc[0]=='scr' else 230
        paste(fr, a, x, y - 40*(1-roll), al*(roll), 1.0)
        paste(fr, b, x, y + 40*roll, al, 1.0)
    else:
        spr = _pill(year, sub)
        anc = e.get('anchor') or ('scr', W/2, 230)
        x = anc[1] if anc[0]=='scr' else W/2
        y = anc[2] if anc[0]=='scr' else 230
        paste(fr, spr, x, y, al, sc)
