"""Rendered-output gates for the by-eye defects frame_qc let through (1536).

Each gate returns rig3d-style checks {name, pass, beat, t, metric, limit,
detail, fix}. Geometry comes from the same shared projection the renderer
uses (layout._cam_at → Cam, network.link_geometry, layout box helpers); pixel
evidence comes from the encoded mp4 when one is given (or from stills).

  dup_number      one spoken number emphasised twice at once (stat card +
                  red caption highlight / second card / pill)          → number_dedupe
  flag_fill       country fill must cover its land polygon: visible fill
                  pixels / polygon pixels, leak outside it, and no flag
                  texture on a near-rectangular polygon ("floating card") → flag_tint
  label_density   labels_per_frame (fingerprint detector, 270×480) above
                  the ref band hi                                       → label_dedupe
  route_on_land   drawn cable/route pixels on basemap land (land mask
                  rasterised through the same Cam)                      → offshore_reroute
  label_overlap   label-on-label overlap incl. stat cards and node pins;
                  stat-card subtitle under the readable floor           → card_replace
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# thresholds (calibrated so the 1536 render fails each, see QA/test_render_gates_1536.py)
FILL_COVER_MIN = 0.80      # visible fill px / land-polygon px
FILL_LEAK_MAX = 0.10       # fill px outside polygon(+14 px) / polygon px
FLAG_RECT_MAX = 0.75       # flag texture allowed only if polygon/minAreaRect < this (Egypt 0.78)
ROUTE_LAND_FRAC_MAX = 0.03 # drawn line px on land / drawn line px (per link)
ROUTE_LAND_PX_MIN = 30     # … and at least this many half-res px (ignore specks)
CARD_SUB_MIN = 44
LINE_W = 12                # network.draw stroke width (full res)


def _check(**kw):
    if 'pass_' in kw:
        kw['pass'] = bool(kw.pop('pass_'))
    kw.setdefault('pass', True)
    kw.setdefault('beat', '')
    kw.setdefault('t', None)
    kw.setdefault('metric', 0)
    kw.setdefault('limit', 0)
    kw.setdefault('detail', '')
    kw.setdefault('fix', None)
    if kw['pass']:
        kw['fix'] = None
    return kw


def _beat_at(plan, t):
    for b in plan.get('beats') or []:
        if float(b['t0']) - 1e-6 <= t <= float(b['t1']) + 1e-6:
            return str(b.get('id') or '')
    return ''


def sample_times(plan):
    out = []
    for b in plan.get('beats') or []:
        t0, t1 = float(b['t0']), float(b['t1'])
        for f in (0.3, 0.5, 0.8):
            out.append(round(t0 + f * (t1 - t0), 2))
    return sorted(set(out))


def _active(e, t):
    return float(e.get('a') or 0) - 1e-6 <= t <= float(e.get('b') or 0) + 1e-6


# ---------------------------------------------------------------------------
# frames
# ---------------------------------------------------------------------------

def mp4_frames(mp4, times, dest=None):
    from .frame_qc import extract_times
    p = Path(mp4)
    tag = hashlib.md5(f'{p.resolve()}:{p.stat().st_size}:{p.stat().st_mtime}'.encode()).hexdigest()[:10]
    dest = Path(dest or '/tmp/ggt_gates') / tag
    return extract_times(p, times, dest)


class _Merc:
    """episode mercator bound for the duration of a with-block."""

    def __init__(self, plan, size_cap=None):
        self.plan, self.cap = plan, size_cap

    def __enter__(self):
        from .core import build_mercator, BM_EQ, MERC_W, MERC_SIZE
        from . import searoute
        src = self.plan.get('basemap_src') or BM_EQ
        size = int(self.plan.get('basemap_merc_size') or MERC_W)
        if self.cap:
            size = min(size, int(self.cap))
        self.tok = MERC_SIZE.set(size)
        self.merc = build_mercator(src=src, cache=f'/tmp/ggt_factory_merc_{size}_{Path(str(src)).stem}.jpg',
                                   size=size)
        searoute.set_ocean_merc(self.merc)
        return self.merc

    def __exit__(self, *a):
        from .core import MERC_SIZE
        MERC_SIZE.reset(self.tok)


def render_frames(plan, times, size_cap=4096):
    from .demo_render import render_still
    out = {}
    with _Merc(plan, size_cap) as merc:
        for t in times:
            fr, _ = render_still(plan.get('cam_keys') or [], plan.get('holds') or set(),
                                 plan.get('elements') or [], float(t), merc=merc)
            out[round(float(t), 2)] = fr.convert('RGB')
    return out


# ---------------------------------------------------------------------------
# 1. duplicate spoken number
# ---------------------------------------------------------------------------

def _red_px(im, box):
    if im is None or not box:
        return 0
    a = np.asarray(im.convert('RGB').crop(tuple(int(v) for v in box)))
    r, g, b = a[..., 0].astype(int), a[..., 1].astype(int), a[..., 2].astype(int)
    return int(((r > 190) & (g < 110) & (b < 110)).sum())


def check_dup_numbers(plan, frames=None):
    from .story import number_tokens, countup_token
    from .layout import caption_box, countup_box, _cam_at
    els = plan.get('elements') or []
    out, seen = [], set()
    total = float(plan.get('total') or 0)
    t = 0.0
    while t <= total:
        emph = []   # (token, element-kind)
        for e in els:
            if not _active(e, t):
                continue
            k = e.get('kind') or ''
            if k == 'factory_countup':
                emph.append((countup_token(e), 'stat card', e))
            elif k == 'factory_kinetic':
                for tok, _col in e.get('highlights') or []:
                    for n in number_tokens(tok):
                        emph.append((n, 'caption highlight', e))
            elif k == 'factory_maplabel' and not any(w.get('hide') for w in e.get('layout') or []
                                                    if float(w['a']) <= t <= float(w['b'])):
                for n in number_tokens(e.get('text')):
                    emph.append((n, 'pill', e))
            elif k in ('factory_inset', 'factory_statpills'):
                txt = ' '.join(str(x) for x in (e.get('title'), e.get('rows'), e.get('items')))
                for n in number_tokens(txt):
                    emph.append((n, 'card', e))
        by = {}
        for tok, kind, e in emph:
            by.setdefault(tok, []).append((kind, e))
        for tok, lst in by.items():
            if len(lst) < 2:
                continue
            key = (tok, tuple(sorted(id(e) for _, e in lst)))
            if key in seen:
                continue
            seen.add(key)
            ev = ''
            if frames:
                tt = min(frames, key=lambda x: abs(x - t))
                if abs(tt - t) < 1.5:
                    cam = _cam_at(plan, tt)
                    reds = []
                    for kind, e in lst:
                        box = caption_box(e, tt) if kind == 'caption highlight' else (
                            countup_box(e, cam, tt) if kind == 'stat card' else None)
                        if box:
                            reds.append(f'{kind} red_px={_red_px(frames[tt], box)}')
                    ev = f" | frame t={tt:.2f}: " + ', '.join(reds)
            out.append(_check(
                name='dup_number', pass_=False, beat=_beat_at(plan, t), t=round(t, 2),
                metric=len(lst), limit=1,
                detail=f"DUP_NUMBER {tok!r} rendered {len(lst)}× at once: "
                       + ' + '.join(k for k, _ in lst) + ev,
                fix='number_dedupe'))
        t += 0.1
    for c in out:
        c['pass'] = False
    if not out:
        out.append(_check(name='dup_number', detail='ok: every number emphasised once'))
    return out


# ---------------------------------------------------------------------------
# 2. country / flag fill coverage
# ---------------------------------------------------------------------------

def _poly_mask(cam, rings, scale=0.5):
    from .core import project_path, W, H
    m = Image.new('L', (int(W * scale), int(H * scale)), 0)
    d = ImageDraw.Draw(m)
    for r in rings:
        pts = [(x * scale, y * scale) for x, y in project_path(cam, r)]
        if len(pts) >= 3:
            d.polygon(pts, fill=255)
    return np.asarray(m) > 0


def _rectangularity(mask):
    import cv2
    ys, xs = np.nonzero(mask)
    if len(xs) < 20:
        return 0.0
    pts = np.stack([xs, ys], 1).astype(np.float32)
    (_, _), (w, h), _ = cv2.minAreaRect(pts)
    return float(mask.sum()) / max(1.0, w * h)


def _own_pill_mask(plan, fill, cam, t, shape, scale=0.5):
    from .layout import maplabel_box, _norm
    m = Image.new('L', (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(m)
    name = _norm(fill.get('country'))
    for e in plan.get('elements') or []:
        if e.get('kind') == 'factory_maplabel' and _norm(e.get('text')) == name:
            b = maplabel_box(e, cam, t)
            if b:
                d.rectangle([v * scale for v in b], fill=255)
    return np.asarray(m) > 0


def _cable_mask(plan, cam, t, shape, scale=0.5):
    from .network import link_geometry
    m = Image.new('L', (shape[1], shape[0]), 0)
    d = ImageDraw.Draw(m)
    for e in plan.get('elements') or []:
        if not e.get('nodes') or not _active(e, t):
            continue
        g = link_geometry(e, cam, t)
        for _, Q in g['ew'] + g['ns']:
            d.line([(x * scale, y * scale) for x, y in Q], fill=255, width=int((LINE_W + 10) * scale))
        for _, Q, _v in g['dead']:
            d.line([(x * scale, y * scale) for x, y in Q], fill=255, width=int((LINE_W + 10) * scale))
    return np.asarray(m) > 0


def check_flag_fill(plan, frames=None, size_cap=None):
    """Visible fill vs the country's land polygon, from frame − (frame without fill)."""
    from .demo_render import render_still
    from .layout import _cam_at
    from .searoute import screen_ocean_mask
    fills = [e for e in plan.get('elements') or []
             if e.get('kind') in ('factory_flagfill', 'factory_countryfill') and e.get('rings')]
    out = []
    if not fills:
        return [_check(name='flag_fill', detail='ok: no country fills')]
    with _Merc(plan, size_cap) as merc:
        for e in fills:
            a, b = float(e['a']), float(e['b'])
            t = round(a + 0.65 * (b - a), 2)
            cam = _cam_at(plan, t)
            land = ~screen_ocean_mask(cam, 0.5)
            poly = _poly_mask(cam, e['rings']) & land
            area = int(poly.sum())
            beat = _beat_at(plan, t)
            if area < 200:
                out.append(_check(name='flag_fill', pass_=False, beat=beat, t=t, metric=area,
                                  limit=200, detail=f"FLAG_FILL {e.get('country')} polygon only {area}px on screen",
                                  fix='hero_hold_replan'))
                continue
            others = [x for x in plan.get('elements') or [] if x is not e]
            base, _ = render_still(plan.get('cam_keys') or [], plan.get('holds') or set(),
                                   others, t, merc=merc)
            # still vs still: the plan renders deterministically (the 1536 plan
            # reproduces its mp4), while an mp4 seek is ±1 frame off and moving
            # pulses/pins would then read as fill leak.
            if True:
                shot, _ = render_still(plan.get('cam_keys') or [], plan.get('holds') or set(),
                                       plan.get('elements') or [], t, merc=merc)
            A = np.asarray(shot.convert('RGB').resize((poly.shape[1], poly.shape[0]), Image.BOX)).astype(int)
            B = np.asarray(base.convert('RGB').resize((poly.shape[1], poly.shape[0]), Image.BOX)).astype(int)
            diff = np.abs(A - B).mean(axis=2) > 16
            import cv2
            grown = cv2.dilate(poly.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
            # Allowed occluders: the country's own name pill and the cables
            # themselves. Any other chrome over the fill (a node label, a
            # pin, a card) counts against coverage — that is the 1536 defect.
            allow = _own_pill_mask(plan, e, cam, t, poly.shape) | _cable_mask(plan, cam, t, poly.shape)
            denom = int((poly & ~allow).sum()) or area
            cover = float((diff & poly & ~allow).sum()) / denom
            leak = float((diff & ~grown).sum()) / area
            rect = _rectangularity(poly)
            flag_tex = str(e.get('mode') or '') == 'flag'
            card = flag_tex and rect >= FLAG_RECT_MAX
            ok = cover >= FILL_COVER_MIN and leak <= FILL_LEAK_MAX and not card
            why = []
            if cover < FILL_COVER_MIN:
                why.append(f'visible fill covers {cover:.0%} of the land polygon (<{FILL_COVER_MIN:.0%}: '
                           'occluded or not clipped to it)')
            if leak > FILL_LEAK_MAX:
                why.append(f'fill leaks {leak:.0%} outside the polygon')
            if card:
                why.append(f'flag texture on a {rect:.2f}-rectangular polygon reads as a floating card')
            c = _check(name='flag_fill', pass_=ok, beat=beat, t=t, metric=round(cover, 3),
                       limit=FILL_COVER_MIN,
                       detail=(f"FLAG_FILL {e.get('country')} cover={cover:.2f} leak={leak:.2f} "
                               f"rect={rect:.2f} mode={e.get('mode')}"
                               + ('' if ok else ' — ' + '; '.join(why))),
                       fix=None if ok else 'flag_tint')
            c['pass'] = ok
            out.append(c)
    return out


# ---------------------------------------------------------------------------
# 3. label density (fingerprint detector, same 270×480 pipeline)
# ---------------------------------------------------------------------------

def labels_per_frame(frames):
    from .fingerprint import _text_mask, _text_bands, _blobs, FW, FH
    vals = []
    for t in sorted(frames):
        a = np.asarray(frames[t].convert('RGB').resize((FW, FH), Image.BOX))
        m = _text_mask(a)
        vals.append(_blobs(m) if _text_bands(m) else 0)
    return (float(np.median(vals)) if vals else 0.0), vals


def label_band(story_type='route'):
    from .fingerprint import load_targets
    r = ((load_targets(story_type) or {}).get('ranges') or {}).get('labels_per_frame') or {}
    return float(r.get('lo', 3.6)), float(r.get('hi', 5.4))


def check_label_density(plan, frames, story_type='route', measured=None):
    lo, hi = label_band(story_type)
    if measured is None:
        measured, vals = labels_per_frame(frames)
    else:
        vals = []
    ok = measured <= hi + 1e-6
    worst = ''
    if vals:
        ts = sorted(frames)
        i = int(np.argmax(vals))
        worst = f' worst t={ts[i]:.2f}s ({vals[i]})'
    c = _check(name='label_density', pass_=ok, beat='', t=None, metric=round(measured, 2),
               limit=hi, direction=None if ok else 'down', metric_key='labels_per_frame',
               detail=f"LABEL_DENSITY labels_per_frame={measured:.2f} ref band {lo:.2f}–{hi:.2f}{worst}",
               fix=None if ok else 'label_dedupe')
    c['pass'] = ok
    return [c]


# ---------------------------------------------------------------------------
# 4. route / cable pixels on land
# ---------------------------------------------------------------------------

def _line_colored(arr):
    """Pixels that look like a drawn cable (cyan / amber / cut red / yellow)."""
    r, g, b = arr[..., 0].astype(int), arr[..., 1].astype(int), arr[..., 2].astype(int)
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = (mx - mn) / np.maximum(mx, 1)
    cyan = (b > 150) & (g > 150) & (r < 140)
    amber = (r > 200) & (g > 120) & (b < 110)
    red = (r > 190) & (g < 90) & (b < 90)
    return (sat > 0.35) & (cyan | amber | red)


def check_route_on_land(plan, frames=None, size_cap=None):
    from .layout import _cam_at
    from .searoute import screen_ocean_mask
    from .network import link_geometry
    from .core import W, H
    import cv2
    nets = [e for e in plan.get('elements') or [] if e.get('nodes')]
    if not nets:
        return [_check(name='route_on_land', detail='ok: no networks')]
    times = sorted(frames) if frames else sample_times(plan)
    worst = {}
    sc = 0.5
    with _Merc(plan, size_cap):
        for t in times:
            cam = _cam_at(plan, t)
            land = ~screen_ocean_mask(cam, sc)
            # Water narrower than the stroke (Gulf of Suez at continental zoom)
            # cannot hold a 12 px line: spill next to such water is exempt; a
            # centreline over land never is.
            edt = cv2.distanceTransform((~land).astype(np.uint8), cv2.DIST_L2, 3)
            win = int((LINE_W + 4) * sc) * 2 + 1   # must exceed the width tested
            local_w = cv2.dilate(edt, np.ones((win, win), np.uint8)) * 2.0
            narrow = cv2.dilate(((local_w > 0) & (local_w < (LINE_W + 4) * sc)).astype(np.uint8),
                                np.ones((int(LINE_W * sc) + 3,) * 2, np.uint8)) > 0
            arr = None
            if frames and t in frames:
                arr = np.asarray(frames[t].convert('RGB').resize((land.shape[1], land.shape[0]), Image.BOX))
            for e in nets:
                if not _active(e, t):
                    continue
                g = link_geometry(e, cam, t)
                terr = {tuple(sorted(p)) for p in e.get('terrestrial_crossings') or []}
                lk_by = {(lk.get('id') or f"{lk.get('a')}-{lk.get('b')}"): lk for lk in e['links']}
                excl = Image.new('L', (land.shape[1], land.shape[0]), 0)
                dx = ImageDraw.Draw(excl)
                for n in e['nodes']:
                    x, y = cam(float(n['lon']), float(n['lat']))
                    rr = 40 * sc
                    dx.ellipse([x * sc - rr, y * sc - rr, x * sc + rr, y * sc + rr], fill=255)
                excl = np.asarray(excl) > 0
                for lid, Q in g['ew'] + g['ns']:
                    lk = lk_by.get(lid) or {}
                    if lk.get('terrestrial') or tuple(sorted((lk.get('a'), lk.get('b')))) in terr:
                        continue
                    m = Image.new('L', (land.shape[1], land.shape[0]), 0)
                    ImageDraw.Draw(m).line([(x * sc, y * sc) for x, y in Q], fill=255,
                                           width=max(2, int(LINE_W * sc)))
                    fp = (np.asarray(m) > 0) & ~excl
                    n_fp = int(fp.sum())
                    if n_fp < 20:
                        continue
                    on = fp & land & ~narrow
                    if arr is not None:
                        on = on & _line_colored(arr)
                    n_on = int(on.sum())
                    frac = n_on / n_fp
                    key = lid
                    if frac > worst.get(key, (0,))[0]:
                        ys, xs = np.nonzero(on)
                        at = (int(xs.mean() / sc), int(ys.mean() / sc)) if len(xs) else None
                        worst[key] = (frac, n_on, t, at)
    out = []
    for lid, (frac, n_on, t, at) in sorted(worst.items(), key=lambda kv: -kv[1][0]):
        bad = frac > ROUTE_LAND_FRAC_MAX and n_on >= ROUTE_LAND_PX_MIN
        if not bad:
            continue
        c = _check(name='route_on_land', pass_=False, beat=_beat_at(plan, t), t=t,
                   metric=round(frac, 3), limit=ROUTE_LAND_FRAC_MAX,
                   detail=(f"ROUTE_ON_LAND {lid} t={t:.2f}s {frac:.1%} of its drawn line px "
                           f"({n_on} half-res px) sit on basemap land near {at}"),
                   fix='offshore_reroute')
        c['pass'] = False
        out.append(c)
    if not out:
        top = max(worst.values(), key=lambda v: v[0]) if worst else (0, 0, None, None)
        out.append(_check(name='route_on_land',
                          detail=f'ok: worst link {top[0]:.1%} of line px on land'))
    return out


# ---------------------------------------------------------------------------
# 5. label-on-label overlap incl. stat cards and pins
# ---------------------------------------------------------------------------

def _items_at(plan, t):
    from .layout import collect_chrome, _cam_at, network_pin_boxes
    items = list(collect_chrome(plan, t))
    cam = _cam_at(plan, t)
    for e in plan.get('elements') or []:
        if e.get('nodes'):
            items += [('pin', n, b) for n, b in network_pin_boxes(e, cam, t)]
    return items


CARDS = ('countup', 'stat', 'inset')
LABELS = ('pill', 'net')


def check_label_overlap(plan, step=1.0 / 6.0):
    from .layout import _overlap, MARGIN
    from .extras import countup_sub_fs
    out, seen = [], set()
    for e in plan.get('elements') or []:
        if e.get('kind') == 'factory_countup' and e.get('label'):
            fs = countup_sub_fs(e)   # legacy size when the plan predates sub_fs
            if fs < CARD_SUB_MIN:
                c = _check(name='label_overlap', pass_=False, beat=_beat_at(plan, float(e['a'])),
                           t=round(float(e['a']), 2), metric=fs, limit=CARD_SUB_MIN,
                           detail=f"CARD_SUBTITLE {e.get('label')!r} {fs}px < {CARD_SUB_MIN}px floor",
                           fix='card_replace')
                c['pass'] = False
                out.append(c)
    total = float(plan.get('total') or 0)
    t = 0.0
    while t <= total:
        try:
            items = _items_at(plan, t)
        except Exception:
            t += step
            continue
        for i, (ka, na, ba) in enumerate(items):
            for kb, nb, bb in items[i + 1:]:
                pair = {ka, kb}
                if ka in CARDS or kb in CARDS:
                    other = kb if ka in CARDS else ka
                    if other not in CARDS + LABELS + ('pin', 'caption', 'explosion', 'stamp'):
                        continue
                    margin = 0.0 if other == 'pin' else MARGIN
                elif pair <= set(LABELS) | {'pin'} and pair & set(LABELS):
                    if 'pin' in pair:
                        # a node label sits under its own pin by design
                        lab = na if ka != 'pin' else nb
                        pin = na if ka == 'pin' else nb
                        if str(lab).replace(' cut', '') == str(pin):
                            continue
                    margin = 0.0
                else:
                    continue
                if not _overlap(ba, bb, margin):
                    continue
                key = (ka, str(na), kb, str(nb))
                if key in seen:
                    continue
                seen.add(key)
                c = _check(name='label_overlap', pass_=False, beat=_beat_at(plan, t), t=round(t, 2),
                           metric=1, limit=0,
                           detail=f"LABEL_OVERLAP t={t:.2f}s {ka}:{str(na)[:24]!r} overlaps {kb}:{str(nb)[:24]!r}",
                           fix='card_replace' if (ka in CARDS or kb in CARDS) else 'label_dedupe')
                c['pass'] = False
                out.append(c)
        t += step
    if not out:
        out.append(_check(name='label_overlap', detail='ok: no label/card overlap'))
    return out


# ---------------------------------------------------------------------------

def run_render_gates(plan, mp4=None, frames=None, story_type='route', size_cap=None,
                     density_measured=None):
    """All five gates. frames: {t: PIL} (mp4 extracts or stills)."""
    times = sample_times(plan)
    if frames is None:
        if mp4 and Path(mp4).is_file():
            frames = mp4_frames(mp4, times)
        else:
            frames = render_frames(plan, times)
    checks = []
    checks += check_dup_numbers(plan, frames)
    checks += check_flag_fill(plan, frames if mp4 else None, size_cap=size_cap)
    checks += check_label_density(plan, frames, story_type, measured=density_measured)
    checks += check_route_on_land(plan, frames, size_cap=size_cap)
    checks += check_label_overlap(plan)
    return checks
