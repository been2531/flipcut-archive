"""Story Engine — hook → build → twist → close beat file → director plan.

A playlist episode is a beat file plus data. This compiler turns that file
into camera keys (QC-legal glides/holds) and a module playlist the renderer
or a scenes.py file can execute. It does not invent facts; every module call
points at licensed data already on disk.
"""
from __future__ import annotations
from .core import (plan_glides, GLIDE_MIN, load_json, _move_need, ZOOM_CAP,
                   ZOOM_CAP_HOOK, EASE_PEAK, zoom_cap_at, zoom_bands)
import math
import re

ROLES = ('hook', 'build', 'twist', 'close')

# --------------------------------------------------------------------------- #
# CHANNEL FORMAT — 80-second cut (work/ggt_deep_channel_bible.md §2-2)
# --------------------------------------------------------------------------- #
# 2025-10 the reference channel stopped making exactly-60 s cuts: of the 56
# films since, none is 60 s, the median is 82 s and the range is 73–114 s.
# 100–119 s films average 16.15 M views against 9.92 M for 60–79 s. So the
# *target* here is 75–95 s (ideal 82) with 60 s and 114 s as hard ends, and the
# 60 s-era episodes (incheon 58 s, hormuz 46 s) stay legal as legacy.
FORMAT_80S = dict(name='80s', band=(75.0, 95.0), ideal=82.0, min=60.0, max=114.0,
                  plates=2, hook_moves=(2, 4), hook_window=3.0, loop_tail=10.0)
FORMAT_60S = dict(name='60s', band=(40.0, 62.0), ideal=60.0, min=30.0, max=70.0,
                  plates=1, hook_moves=(2, 4), hook_window=3.0, loop_tail=8.0)


def format_of(total, declared=None):
    """Channel format for a cut. Explicit `format` wins, else length decides."""
    key = str(declared or '').strip().lower()
    if key in ('80s', '80', '80sec', '80secs', '82'):
        return dict(FORMAT_80S)
    if key in ('60s', '60', '60sec', '60secs'):
        return dict(FORMAT_60S)
    return dict(FORMAT_80S if float(total) >= 70.0 else FORMAT_60S)


def format_report(total, fmt=None, declared=None):
    """Where a cut sits against the format: bands and the three rhythm rules."""
    fmt = dict(fmt or format_of(total, declared))
    total = float(total)
    lo, hi = fmt['band']
    if total > fmt['max']:
        where = 'over'
    elif total > hi:
        where = 'long'
    elif total < fmt['min']:
        where = 'legacy'
    elif total < lo:
        where = 'short'
    else:
        where = 'in'
    return dict(format=fmt['name'], total=round(total, 2), band=list(fmt['band']),
                ideal=fmt['ideal'], min=fmt['min'], max=fmt['max'],
                where=where, plates_needed=int(fmt['plates']),
                hook_moves=list(fmt['hook_moves']), hook_window=fmt['hook_window'],
                loop_tail=fmt['loop_tail'])

# --------------------------------------------------------------------------- #
# POST_LAND_CHAIN — graphics land in order inside a beat
# --------------------------------------------------------------------------- #
# A beat is: the country fills / the camera lands, then the subject rings, then
# the hero graphic (prop, count, medallion, gauge), then the strike mark
# (arrow / stamp / impact), then the transition. Everything used to start at
# `t0 + 0.25` at once, so a beat read as one flat pile instead of a chain, and
# `POST_LAND_CHAIN` could not see an order to check.
LANDING_TIERS = {
    1: ('rings', 'target_rings', 'maplabel', 'countryfill', 'flagfill', 'flag_fill',
        'country_pack', 'hatch', 'meridian', 'caliper', 'shape_drop',
        # 2026-11-15 tier-1 devices: the hatched fill *is* the land, and the
        # leader label is the name that must be up before anything is added to it
        'hatched_fill', 'hatch_fill', 'hatchedfill', 'leader_label', 'leader'),
    2: ('prop', 'cutout_prop', 'count', 'count_grid', 'countup', 'medallion', 'medal',
        'inset', 'inset_card', 'tide', 'tide_gauge', 'image_inset', 'imageinset',
        'stat_pills', 'countup_pictogram', 'pictogram', 'hex_inset', 'hex',
        'hexinset', 'strike_label', 'strikethrough', 'strike'),
    3: ('arrow', 'curved', 'threat', 'stamp', 'explosion', 'boom', 'impact', 'glow',
        'flag_pin', 'flagpin', 'pin', 'road_sign', 'roadsign', 'sign',
        'measure_arrow', 'measure', 'rank_badge', 'rank', 'rankbadge',
        'emphasis', 'kinetic_emphasis'),
    4: ('flashburn', 'flash_burn', 'burn'),
}
LANDING_STEP = 0.20          # POST_LAND: ≥ land + 0.20 s
LANDING_BASE = 0.25          # tier-1 offset (the factory's frozen base)


def landing_tier(engine, kw=None):
    """1..4 for a graphic module, 0 for the land/caption layer itself."""
    eng = str(engine or '').lower()
    if eng in ('boundary', 'kinetic', 'sentence', 'timeline', 'grade', 'clouds',
               'cloud_vignette', 'vignette', 'basemap', 'opening_hook',
               # 2026-11-15 stage furniture: the plate and the wordmark are the
               # beat's own backdrop, so they must be there from its first frame
               'wordmark', 'wordmark_hook', 'type_hook', 'plate', 'plate_style',
               'bloom', 'glow_pass'):
        return 0
    if eng == 'label' and kw is not None:
        eng = str(kw.get('action') or kw.get('kind') or 'rings').lower()
    for tier, names in LANDING_TIERS.items():
        if eng in names:
            return tier
    return 2


def landing_offset(engine, kw=None):
    """Seconds after the beat's t0 at which this module may land."""
    tier = landing_tier(engine, kw)
    if tier <= 0:
        return 0.10
    return LANDING_BASE + LANDING_STEP * (tier - 1)


def validate(doc):
    bad = []
    if not doc.get('beats'):
        bad.append('no beats')
        return bad
    roles = [b.get('role') for b in doc['beats']]
    for r in ROLES:
        if r not in roles:
            bad.append(f'missing role {r}')
    prev = -1
    for i,b in enumerate(doc['beats']):
        if b.get('t0', 0) < prev:
            bad.append(f'beat {i} t0 goes backwards')
        if b.get('t1', 0) <= b.get('t0', 0):
            bad.append(f'beat {i} t1 <= t0')
        prev = b.get('t0', 0)
        if not b.get('focus') or 'lon' not in b['focus']:
            bad.append(f'beat {i} missing focus')
        # lines are short on purpose (declutter / WORDS)
        line = str(b.get('line') or '')
        nw = sum(1 for w in line.split() if any(c.isalnum() for c in w))
        if nw > 8:
            bad.append(f'beat {i} line has {nw} words (>8); keep hook copy short')
    return bad


def _beat_extends_cut(b):
    """Later beats keep the cut stamp/explosion only when the story asks."""
    if not b:
        return False
    if b.get('extend_cut') or b.get('cut_hold'):
        return True
    for m in b.get('modules') or []:
        engine = str(m.get('engine') or '').lower()
        action = str(m.get('action') or '').lower()
        kind = str(m.get('kind') or '').lower()
        if engine in ('stamp', 'explosion') or action in ('stamp', 'explosion', 'glow', 'boom'):
            return True
        if kind in ('factory_stamp', 'factory_explosion'):
            return True
    return False


def cut_event_until(beats, cut_t):
    """Stamp / explosion / cut-label lifetime ends with the host cut beat.

    Consecutive shot_type=='cut' beats do not inherit the blast unless the
    story explicitly extends it (`extend_cut`, `cut_hold`, or its own stamp
    / explosion module).
    """
    if cut_t is None:
        return None
    host = None
    ct = float(cut_t)
    for b in beats or []:
        if float(b['t0']) - 1e-6 <= ct < float(b['t1']) - 1e-9:
            host = b
            break
    if host is None:
        for b in beats or []:
            if (str(b.get('shot_type') or '') == 'cut'
                    and float(b['t0']) - 1e-6 <= ct <= float(b['t1']) + 1e-6):
                host = b
                break
    if host is None:
        return None
    until = float(host['t1'])
    seen = False
    for b in beats or []:
        if b is host:
            seen = True
            continue
        if not seen:
            continue
        if _beat_extends_cut(b):
            until = float(b['t1'])
        else:
            break
    return until


def cut_label_until(beats, keys, holds, cut_t):
    """Back-compat alias: cut chrome ends with the host cut beat."""
    return cut_event_until(beats, cut_t)



KNOWN_COUNTRIES = (
    ('saudi arabia', 'Saudi Arabia'),
    ('yemen', 'Yemen'),
    ('egypt', 'Egypt'),
)


def last_cut_t1(beats):
    ts = [float(b['t1']) for b in beats or [] if str(b.get('shot_type') or '') == 'cut']
    return max(ts) if ts else None


def countries_in_text(text):
    blob = str(text or '').lower().replace('’', "'")
    out = []
    for key, canon in KNOWN_COUNTRIES:
        if key in blob and canon not in out:
            out.append(canon)
    return out


def named_countries(beats):
    names = []
    for b in beats or []:
        blob = ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line'))
        for c in countries_in_text(blob):
            if c not in names:
                names.append(c)
    return names



TOPONYMS = (
    # longer phrases first
    ('indian ocean', 'Indian Ocean', 62.0, 8.0, 'sea'),
    ('mediterranean', 'Mediterranean', 28.0, 33.5, 'sea'),
    ('red sea', 'Red Sea', 38.6, 20.0, 'sea'),
    ('cape town', 'Cape Town', 18.433042, -33.918065, 'city'),
    ('jeddah', 'Jeddah', 39.217252, 21.518835, 'city'),
    ('cape', 'Cape', 18.433042, -33.918065, 'city'),
)


def narrated_places(beats):
    """Admin-0 countries + seas + landing cities named in VO/caption."""
    places = []
    seen = set()
    for c in named_countries(beats):
        places.append({'name': c, 'kind': 'country'})
        seen.add(c.lower())
    blob = ' '.join(
        ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line'))
        for b in beats or []
    ).lower().replace('’', "'")
    for key, name, lon, lat, kind in TOPONYMS:
        if name.lower() in seen:
            continue
        if key in blob:
            places.append({'name': name, 'kind': kind, 'lon': lon, 'lat': lat})
            seen.add(name.lower())
            seen.add(key)
    return places


def spoken_figures(beats):
    """Spoken percents / digits that require a stat card (not caption-only)."""
    import re
    figs = []
    for b in beats or []:
        blob = ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line'))
        for m in re.findall(r'(\d+)\s*%', blob):
            token = f'{m}%'
            if token not in figs:
                figs.append(token)
        low = blob.lower()
        words = {'ninety': '90%', 'twenty-five': '25%', 'twenty five': '25%'}
        for w, token in words.items():
            if w in low and token not in figs:
                figs.append(token)
    return figs


def _ensure_named_country_packs(beats, elements):
    from . import extras
    for b in beats or []:
        blob = ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line'))
        for country in countries_in_text(blob):
            a, bb = float(b['t0']) + 0.08, float(b['t1'])
            has_fill = any(
                e.get('kind') in (extras.KIND_FLAGFILL, extras.KIND_COUNTRYFILL)
                and country.lower() in str(e.get('country') or '').lower()
                and float(e.get('a') or 0) < bb and float(e.get('b') or 0) > float(b['t0'])
                for e in elements
            )
            has_lab = any(
                e.get('kind') == extras.KIND_MAPLABEL
                and country.lower() in str(e.get('text') or '').lower()
                and float(e.get('a') or 0) < bb and float(e.get('b') or 0) > float(b['t0'])
                for e in elements
            )
            if not has_fill:
                extras.CountryPack(country, a, bb, host=elements)
            elif not has_lab:
                efill = next(
                    (e for e in elements
                     if e.get('kind') in (extras.KIND_FLAGFILL, extras.KIND_COUNTRYFILL)
                     and country.lower() in str(e.get('country') or '').lower()),
                    None)
                lon = (efill or {}).get('lon')
                lat = (efill or {}).get('lat')
                if lon is not None and lat is not None:
                    extras.MapLabel(country, lon, lat, a, bb, host=elements)


def _ensure_place_markers(beats, elements):
    """Seas and cities named in VO get an on-map label (countries use CountryPack)."""
    from . import extras
    for b in beats or []:
        blob = ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line')).lower()
        a, bb = float(b['t0']) + 0.08, float(b['t1'])
        for key, name, lon, lat, kind in TOPONYMS:
            if kind == 'country' or key not in blob:
                continue
            has_lab = any(
                e.get('kind') == extras.KIND_MAPLABEL
                and name.lower() in str(e.get('text') or '').lower()
                and float(e.get('a') or 0) < bb and float(e.get('b') or 0) > float(b['t0'])
                for e in elements
            )
            if not has_lab:
                extras.MapLabel(name, lon, lat, a, bb, host=elements)



def _suggested_country_focus(name):
    """Pick lon/lat/hd so the named country covers a readable share of the frame."""
    from .boundary import country_rings
    from .extras import country_centroid
    from .core import W, H
    import math
    rings = country_rings(name)
    if not rings:
        return None
    xs, ys = [], []
    for ring in rings:
        for pt in ring:
            xs.append(float(pt[0])); ys.append(float(pt[1]))
    if not xs:
        return None
    cen = country_centroid(rings)
    clon = float(cen[0]) if cen else (min(xs) + max(xs)) / 2.0
    clat = float(cen[1]) if cen else (min(ys) + max(ys)) / 2.0
    lon_span = max(3.0, max(xs) - min(xs))
    lat_span = max(3.0, max(ys) - min(ys))
    target = 0.055  # bbox fraction: readable subject without over-tight zooms
    hd = math.sqrt(lon_span * lat_span / (target * (H / float(W))))
    hd = max(22.0, min(90.0, hd * 1.15))
    return {'lon': clon, 'lat': clat, 'hd': hd,
            'lon_span': lon_span, 'lat_span': lat_span}


def _bbox_frac(focus, lon_span, lat_span):
    from .core import W, H
    hd = max(float((focus or {}).get('hd') or 1.0), 1.0)
    return (lon_span / hd) * (lat_span / (hd * (H / float(W))))


def _frame_named_country_beats(beats):
    """A beat that names a country must actually show that country.

    Only rewrite the authored focus when the current camera would leave the
    country as a sliver (keeps already-good Egypt-scale frames, and avoids
    a tight zoom that later CAM_SMOOTH / BASEMAP_RES cannot survive).
    """
    for b in beats or []:
        blob = ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line'))
        names = countries_in_text(blob)
        if not names:
            continue
        sug = _suggested_country_focus(names[0])
        if not sug:
            continue
        f = b.setdefault('focus', {})
        if _bbox_frac(f, sug['lon_span'], sug['lat_span']) >= 0.05:
            continue
        f['lon'] = sug['lon']
        f['lat'] = sug['lat']
        f['hd'] = sug['hd']


def _beat_names_country(b):
    blob = ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line'))
    return countries_in_text(blob)


HERO_HOLD_FRAC = 0.60


def _pace_named_country_hops(beats):
    """Lock a named-country hero hold for ≥60% of the beat, then glide.

    The camera must sit on the country (compile sets focus to its centroid)
    from arrival through arrival + 0.6*(t1-t0) before the next hop starts.
    If the next beat is also a named country, that hop must finish in time
    for *its* 60% hold (arrive ≤ t1 - 0.6*dur). Widen both cameras just
    enough that CAM_SMOOTH still fits.
    """
    for i, b in enumerate(beats or []):
        if not _beat_names_country(b):
            continue
        arrive = float(b.get('_arrive_t', b['t0']))
        b['_arrive_t'] = arrive
        dur = float(b['t1']) - float(b['t0'])
        hold_end = min(float(b['t1']), arrive + HERO_HOLD_FRAC * max(dur, 0.0))
        if i + 1 >= len(beats):
            continue
        nxt = beats[i + 1]
        fb = b.setdefault('focus', {})
        fn = nxt.setdefault('focus', {})
        nxt_dur = float(nxt['t1']) - float(nxt['t0'])
        if _beat_names_country(nxt):
            next_latest = float(nxt['t1']) - HERO_HOLD_FRAC * max(nxt_dur, 0.0)
        else:
            next_latest = float(nxt['t1'])
        fitted = False
        for _ in range(64):
            need = _move_need(float(fb['lon']), float(fb['lat']), float(fb['hd']),
                              float(fn['lon']), float(fn['lat']), float(fn['hd']))[2]
            arrive_n = hold_end + need
            if arrive_n <= next_latest + 1e-6:
                nxt['_arrive_t'] = float(max(float(nxt['t0']), arrive_n))
                fitted = True
                break
            # Keep the two hds similar so zoom_frac stays cheap; cap at 90°.
            fb['hd'] = min(90.0, float(fb['hd']) * 1.035)
            if _beat_names_country(nxt):
                fn['hd'] = min(90.0, float(fn['hd']) * 1.035)
            else:
                fn['hd'] = min(140.0, float(fn['hd']) * 1.03)
        if not fitted:
            need = _move_need(float(fb['lon']), float(fb['lat']), float(fb['hd']),
                              float(fn['lon']), float(fn['lat']), float(fn['hd']))[2]
            nxt['_arrive_t'] = float(min(next_latest, max(float(nxt['t0']), hold_end + need)))



def _rhyme_close_with_hook(beats):
    """Last close beat returns to hook framing so a replay / payoff visually loops."""
    if not beats:
        return
    hook = next((b for b in beats
                 if b.get('role') == 'hook' or b.get('shot_type') == 'hook'), beats[0])
    closes = [b for b in beats
              if b.get('role') == 'close' or b.get('shot_type') == 'close']
    if not closes:
        return
    last = closes[-1]
    if last is closes[0]:
        mods = last.get('modules') or []
        has_cu = any((m.get('engine') == 'countup' or m.get('action') == 'countup')
                     for m in mods)
        if not has_cu:
            return
    hf = hook.get('focus') or {}
    lf = last.setdefault('focus', {})
    if hf.get('lon') is not None:
        lf['lon'] = float(hf['lon'])
    if hf.get('lat') is not None:
        lf['lat'] = float(hf['lat'])
    if hf.get('hd') is not None:
        lf['hd'] = float(hf['hd'])
    _pace_rhyme_hop(beats, last, hook)


def _pace_rhyme_hop(beats, last, hook):
    """Start the close zoom-back early enough that loop hd matches hook within 5%."""
    try:
        idx = next(i for i, b in enumerate(beats) if b is last)
    except StopIteration:
        return
    if idx == 0:
        return
    prev = beats[idx - 1]
    pf = prev.get('focus') or {}
    lf = last.setdefault('focus', {})
    hf = hook.get('focus') or {}
    if pf.get('hd') is None or lf.get('hd') is None:
        return
    hook_hd = float(hf.get('hd') or lf['hd'])
    lf['hd'] = hook_hd
    end = float(last.get('t1') or last.get('t0'))

    def _need():
        return _move_need(float(pf['lon']), float(pf['lat']), float(pf['hd']),
                          float(lf['lon']), float(lf['lat']), float(lf['hd']))[2]

    start_t = float(prev.get('_arrive_t', prev.get('t0') or 0))
    need = _need()
    if start_t + need > end + 1e-6:
        shortage = (start_t + need) - end
        prev['_arrive_t'] = float(prev.get('_arrive_t', prev['t0'])) - shortage
        start_t = float(prev['_arrive_t'])
        need = _need()
    if start_t + need <= end + 1e-6:
        last['_arrive_t'] = max(float(last['t0']), start_t + need)
        return
    # Still short: allow loop hd within 5% of the hook (never the old 25% band).
    lo, hi = hook_hd * 0.95, hook_hd * 1.05
    phd = float(pf['hd'])
    max_dt = max(end - start_t, 1e-6)
    zf_cap = max_dt * ZOOM_CAP / EASE_PEAK
    if phd > 1e-6 and zf_cap > 1e-6:
        legal_lo = phd / math.exp(zf_cap)
        legal_hi = phd * math.exp(zf_cap)
        a, btm = max(lo, legal_lo), min(hi, legal_hi)
        if a <= btm:
            lf['hd'] = min(max(hook_hd, a), btm)
        else:
            lf['hd'] = min(max(legal_lo, lo), hi)
    last['_arrive_t'] = min(end, max(float(last['t0']), start_t + _need()))


def _max_zoom_rate(keys, holds, total, hz=30.0):
    """Peak frame zoom rate (%/s) of a key list, sampled like `qc.check_camera`."""
    import math
    from .core import interpolate_cam
    prev = None
    worst, at = 0.0, 0.0
    n = max(2, int(float(total) * hz))
    for i in range(n + 1):
        t = i / hz
        lon, lat, hd = interpolate_cam(keys, t, holds)
        if prev is not None:
            r = abs(math.log(max(hd, 1e-6)) - math.log(max(prev, 1e-6))) * hz
            if r > worst:
                worst, at = r, t
        prev = hd
    return worst, at


def _fit_story_routes(beats, targets, elements, total, keys=None, holds=None,
                      margin=0.955, rounds=3):
    """Widen a beat's camera until the routes it stages fit the safe frame.

    Judged exactly the way `qc.check_flow` judges it — the same three sample
    times and the same tolerance (`OFFFRAME_MAX_FRAC`) — so the compiler fixes
    what the gate would block and does not balloon a close-up because a route
    runs off the edge at a moment nobody measures. Widening only; the authored
    centre and the shot intent stay.
    """
    from .core import Cam, SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1, pose_at, collect_reacts
    from .qc import OFFFRAME_MAX_FRAC
    flows = [e for e in elements or [] if e.get('kind') == 'factory_flow']
    if not flows:
        return []
    from .flow import _gc_chain, _route_ll, route_draw_u
    paths = []
    for e in flows:
        for i, r in enumerate(e.get('routes') or []):
            path = r.get('_sea')
            if not path:
                lls = _route_ll(r)
                path = _gc_chain(lls) if len(lls) >= 2 else []
                r['_sea'] = path
            paths.append((e, i, path))
    reacts = collect_reacts(elements)
    pad = 8
    sx0, sy0, sx1, sy1 = SAFE_X0 + pad, SAFE_Y0 + pad, SAFE_X1 - pad, SAFE_Y1 - pad
    cx, cy = (sx0 + sx1) / 2.0, (sy0 + sy1) / 2.0
    hw, hh = 0.5 * (sx1 - sx0) * margin, 0.5 * (sy1 - sy0) * margin
    need_by_beat = {}
    for t in [tt for tt in (4.0, 6.8, min(float(total) - 0.2, 9.2))
              if 0.0 <= tt <= float(total)]:
        lon, lat, hd, rot = pose_at(t, keys or [], holds or set(), reacts)
        cam = Cam(lon, lat, hd, rot)
        worst = 1.0
        for e, i, path in paths:
            if len(path) < 2:
                continue
            if t < float(e.get('a') or 0) - 1e-6 or t > float(e.get('b') or 1e9) + 1e-6:
                continue
            u = route_draw_u(e, t, i)
            upto = max(2, int(round(u * (len(path) - 1))) + 1)
            pts = [cam(p[0], p[1]) for p in path[:upto]]
            out = [(x, y) for x, y in pts if not (sx0 <= x <= sx1 and sy0 <= y <= sy1)]
            if len(out) <= max(2, int(len(pts) * OFFFRAME_MAX_FRAC)):
                continue
            for x, y in out:
                worst = max(worst, abs(x - cx) / hw, abs(y - cy) / hh)
        if worst > 1.0:
            bi = 0
            for j, b in enumerate(beats):
                if float(b['t0']) - 1e-6 <= t < float(b['t1']) - 1e-9:
                    bi = j
                    break
            need_by_beat[bi] = max(need_by_beat.get(bi, 1.0), worst)
    for bi, f in need_by_beat.items():
        beats[bi]['focus']['hd'] = float(beats[bi]['focus']['hd']) * min(f * 1.01, 1.35)
    return [[int(bi), round(float(f), 3)] for bi, f in sorted(need_by_beat.items())]


def _apply_camera_preset(doc):
    """`story.json` → camera motion preset (hold drift + glide roll).

    Accepts a preset name ("cinematic"/"punchy"/"drift"/"locked") or a dict with
    `preset` plus `pan` / `rot` / `roll` overrides. Called on every compile, so a
    plan without a `camera` block resets to the locked house look instead of
    inheriting the previous episode's rates.
    """
    from .core import set_motion_preset
    cam = (doc or {}).get('camera') if isinstance(doc, dict) else None
    if not cam:
        set_motion_preset(None)
        return None
    if isinstance(cam, str):
        return set_motion_preset(cam)
    if isinstance(cam, dict):
        # 2026-11-15: `breath` (the living-hold log-zoom push) was documented on
        # the preset but not accepted here, so a story could not turn the push
        # off. A dive that follows a hold then carried the breath release
        # (zoom-in) against the authored zoom-out and CAM_DIVE reported a whip.
        kw = {k: cam[k] for k in ('pan', 'rot', 'roll', 'hold_pan', 'hold_rot',
                                  'glide_roll', 'breath', 'hold_zoom', 'living')
              if k in cam}
        return set_motion_preset(cam.get('preset') or 'cinematic', **kw)
    return set_motion_preset(None)


TRANSITIONS = ('glide', 'snap', 'cut')


def _apply_transitions(beats):
    """Transition grammar per beat: glide (default) / snap / cut.

    A `cut` beat gets the factory flash-burn on its own instant (the factory has
    no instant camera teleport — a cut is a 0.55 s snap plus the burn), and a
    `snap` beat is flagged for `plan_glides`, which spends the whole glide budget
    at once instead of easing in over a long move.
    """
    for b in beats:
        tr = str(b.get('transition') or 'glide').strip().lower()
        b['transition'] = tr if tr in TRANSITIONS else 'glide'
        if tr != 'cut':
            continue
        mods = b.setdefault('modules', [])
        has_fb = any(str(m.get('engine') or '').lower() in ('flashburn', 'flash_burn', 'burn')
                     for m in mods)
        if not has_fb and float(b.get('t0') or 0.0) >= 0.4:
            mods.insert(0, dict(engine='flashburn', action='flashburn',
                                at=float(b['t0']), dur=0.5, side='left'))


def apply_opening_hook(beats, doc):
    """Merge `doc['opening_hook']` into the first beat (0–3 s rhythm).

    The preset supplies the 4 camera shots of the reference opening and one
    off-map device, so a story only declares *which* hook it wants. The first
    beat must start at 0.0 — that is the rule the sheet checks (HOOK_3S).
    """
    hook = (doc or {}).get('opening_hook')
    if not hook or not beats:
        return None
    if isinstance(hook, str):
        hook = {'kind': hook}
    from . import refdevices as rd
    b = beats[0]
    f = b.setdefault('focus', {})
    frag = rd.opening_hook(hook.get('kind') or 'question_zoomout',
                           lon=hook.get('lon', f.get('lon', 0.0)),
                           lat=hook.get('lat', f.get('lat', 0.0)),
                           hd=hook.get('hd', f.get('hd', 6.0)),
                           caption=hook.get('caption') or b.get('caption') or '',
                           **{k: v for k, v in hook.items()
                              if k in ('device', 'src', 'w', 'xy', 'rank', 'country',
                                       'label', 'value', 'unit', 'word', 'role', 'sub',
                                       'label_lon', 'label_lat', 'label_fs', 'label_dy')})
    if float(b.get('t0') or 0.0) > 1e-6:
        b['t0'] = 0.0
    shots = [sh for sh in frag['cam_shots'] if float(sh['t']) < float(b.get('t1') or 3.0) - 0.05]
    if len(shots) >= 2:
        b['cam_shots'] = shots
    mods = list(frag.get('modules') or []) + list(b.get('modules') or [])
    b['modules'] = mods
    if frag.get('caption') and not b.get('caption'):
        b['caption'] = frag['caption']
    b['opening_hook'] = frag['kind']
    return frag


AUDIO_FIRST_GAP_MAX = 0.25


def retime_to_voice(beats, timings, total=None):
    """Audio-First: beat windows follow the spoken lines instead of a fixed grid.

    The authored cut placed a ~4 s line in an 8 s window; the gap that produced
    is what the owner heard as "TTS too slow" (44 s of silence in 82 s). Here
    each beat starts where its line starts and ends where the next line starts,
    so every cut lands on the voice and the silence between beats is exactly the
    inter-line gap (0.15–0.25 s, from `narrate.build_timeline`).

    Returns the (possibly new) total. Beats whose count does not match the
    sentence count are left alone and the total is unchanged.
    """
    sents = list((timings or {}).get('sentences') or [])
    if not beats or len(sents) != len(beats):
        return float(total or (timings or {}).get('total') or 0.0)
    starts = [float(s.get('a') or 0.0) for s in sents]
    end_total = float(total or (timings or {}).get('total') or 0.0)
    for i, b in enumerate(beats):
        b['t0'] = 0.0 if i == 0 else round(starts[i], 3)
        b['t1'] = round(starts[i + 1], 3) if i + 1 < len(beats) else round(end_total, 3)
        b['narration_t0'] = round(starts[i], 3)
        b['narration_t1'] = round(float(sents[i].get('b') or starts[i]), 3)
    return end_total


def compile_story(doc):
    """Return a plan: {cam_keys, holds, total, beats, modules, report}."""
    if isinstance(doc, str):
        doc = load_json(doc)
    _apply_camera_preset(doc)
    errs = validate(doc)
    beats = list(doc['beats'])
    total = float(doc.get('total') or beats[-1]['t1'])
    fmt = format_of(total, doc.get('format'))
    if fmt['name'] == '80s' and not (doc.get('camera')):
        # the 80 s cut is never a locked frame: living hold is its default
        from .core import set_motion_preset
        set_motion_preset('living')
    apply_opening_hook(beats, doc)
    _apply_transitions(beats)
    _frame_named_country_beats(beats)
    prev_hd = None
    close_applied = False
    for b in beats:
        f = b.setdefault('focus', {})
        hd = float(f['hd'])
        if b.get('role') == 'close' and prev_hd and not close_applied:
            # CLOSE_PULLOUT: apply once to the first close shot, not stacked on holds
            hd = max(hd, prev_hd * 1.8)
            f['hd'] = hd
            close_applied = True
        prev_hd = float(f['hd'])
    _rhyme_close_with_hook(beats)
    _pace_named_country_hops(beats)
    targets = []
    for b in beats:
        f = b['focus']
        snap = str(b.get('transition') or '').lower() in ('snap', 'cut')
        shots = b.get('cam_shots') or []
        if shots:
            # a multi-shot beat (the opening hook): each shot is its own arrival
            for sh in shots:
                targets.append({
                    't': float(sh.get('t', b['t0'])),
                    'lon': float(sh.get('lon', f['lon'])),
                    'lat': float(sh.get('lat', f['lat'])),
                    'hd': float(sh.get('hd', f['hd'])),
                    'dive_through': bool(sh.get('dive_through')),
                    'snap': bool(sh.get('snap')),
                })
            continue
        targets.append({
            't': float(b.get('_arrive_t', b['t0'])), 'lon': float(f['lon']), 'lat': float(f['lat']),
            'hd': float(f['hd']),
            'dive_through': bool(b.get('dive_through') or f.get('dive_through')),
            'snap': snap,
        })
    # a multi-shot hook beat defines the opening itself (no synthetic 1.7x)
    hook_k = 1.0 if any(b.get('cam_shots') for b in beats) else 1.7
    # Beat cuts: every cut is a band where QC allows ZOOM_CAP_HOOK; only the
    # declared hard transitions (snap / cut / whip / punch) plan a faster move.
    cuts = [float(b['t0']) for b in beats[1:]]
    fast_cuts = [float(b['t0']) for b in beats[1:]
                 if str(b.get('transition') or '').lower() in ('snap', 'cut', 'whip', 'punch')]
    keys, holds = plan_glides(targets, total, hook_k=hook_k,
                              hook_cap=ZOOM_CAP_HOOK, fast_cuts=fast_cuts)
    # sanity: every non-first segment that is not a hold-frozen copy should be >= GLIDE_MIN
    glide_ok = []
    for a,c in zip(keys, keys[1:]):
        dur = c[0]-a[0]
        frozen = round(a[0],4) in holds
        if not frozen:
            glide_ok.append(dur >= GLIDE_MIN - 1e-6)
    elements = instantiate_modules(beats, total, doc.get('data') or {}, doc=doc)
    # the camera owes every staged route a place in the frame
    route_fit = []
    for _ in range(3):
        fit = _fit_story_routes(beats, targets, elements, total, keys, holds)
        if not fit:
            break
        route_fit.append(fit)
        # the fit widened the twist; the close still owes the pull-out ratio, else
        # the last shot no longer reads as "pull back" (CLOSE_PULLOUT)
        prev = None
        for b in beats:
            hd_b = float(b['focus']['hd'])
            if b.get('role') == 'close' and prev:
                hd_b = max(hd_b, min(prev * 1.8, 240.0))
                b['focus']['hd'] = hd_b
            prev = hd_b
        for _ in range(6):
            targets = [{'t': float(b.get('_arrive_t', b['t0'])), 'lon': float(b['focus']['lon']),
                        'lat': float(b['focus']['lat']), 'hd': float(b['focus']['hd']),
                        'dive_through': bool(b.get('dive_through') or b['focus'].get('dive_through'))}
                       for b in beats]
            keys, holds = plan_glides(targets, total, hook_k=hook_k,
                                      hook_cap=ZOOM_CAP_HOOK, fast_cuts=fast_cuts)
            # a wider pull-out still has to be *smooth*: ease the zoom that the
            # available glide time cannot deliver (CAM_SMOOTH)
            rate, t_at = _max_zoom_rate(keys, holds, total)
            if rate <= zoom_cap_at(t_at, cuts) * 1.0:
                break
            bi = 0
            for j, b in enumerate(beats):
                if float(b['t0']) - 1e-6 <= t_at < float(b['t1']) - 1e-9:
                    bi = j
                    break
            beats[bi]['focus']['hd'] = float(beats[bi]['focus']['hd']) * 0.96
    _apply_basemap(doc, total, elements)
    captions = _apply_captions(beats, elements)
    _scope_network_nodes(beats, elements)
    _dedupe_number_emphasis(elements)
    cut_t = None
    for e in elements:
        if e.get('cut') and e['cut'].get('t') is not None:
            cut_t = float(e['cut']['t'])
            break
    until = cut_event_until(beats, cut_t)
    if until is not None:
        for e in elements:
            if e.get('cut') and e['cut'].get('t') is not None:
                cur = e['cut'].get('until')
                if cur is None or float(cur) > float(until) + 0.05:
                    e['cut']['until'] = float(until)
            if e.get('kind') in ('factory_stamp', 'factory_explosion'):
                # Clamp only the cut-tied effect, not a later beat's own stamp.
                a = float(e.get('a') or 0)
                if a < float(until) - 0.05 and float(e.get('b') or 0) > float(until) + 0.05:
                    e['b'] = float(until)
        # Cut label must dwell ≥1.2s and still end with the cut beat. Start it
        # with the stamp/explosion (or 1.25s before until) rather than the
        # spoken-word instant, which can sit at the tail of a long cut beat.
        host_t0 = None
        if cut_t is not None:
            for b in beats:
                if float(b['t0']) - 1e-6 <= float(cut_t) < float(b['t1']) - 1e-9:
                    host_t0 = float(b['t0'])
                    break
        fx_as = [float(e.get('a') or 0) for e in elements
                 if e.get('kind') in ('factory_stamp', 'factory_explosion')
                 and float(e.get('a') or 0) < float(until) - 0.05]
        earliest = float(until) - 1.25
        if fx_as:
            earliest = min(earliest, min(fx_as))
        if host_t0 is not None:
            earliest = max(host_t0 + 0.05, earliest)
        for e in elements:
            if e.get('cut') and e['cut'].get('t') is not None:
                e['cut']['label_t'] = min(float(e['cut']['t']), earliest)
    _date_above_rings(elements)
    _ensure_named_country_packs(beats, elements)
    _ensure_place_markers(beats, elements)
    plan = {
        'id': doc.get('id'),
        'playlist': doc.get('playlist'),
        'title': doc.get('title'),
        'total': total,
        'cam_keys': keys,
        'holds': sorted(holds),
        'cuts': [round(c, 3) for c in cuts],
        'zoom_cap': ZOOM_CAP,
        'zoom_cap_hook': ZOOM_CAP_HOOK,
        'zoom_bands': [[round(a, 3), round(b, 3), cap] for a, b, cap in zoom_bands(cuts)],
        'visual_density': doc.get('visual_density'),
        'audio_first': doc.get('audio_first'),
        'beats': beats,
        'elements': elements,
        'captions': captions,
        'cut_t': cut_t,
        'cut_until': until,
        'data': doc.get('data') or {},
        'basemap': doc.get('basemap'),
        'basemap_src': doc.get('basemap_src'),
        'basemap_merc_size': doc.get('basemap_merc_size'),
        'basemap_ref': ((doc.get('reference') or {}).get('basemap_ref')
                        or doc.get('basemap_ref')),
        'color_grade': doc.get('color_grade'),
        # the ASSET_REUSE family gate is per story type; carry it on the plan so
        # check_clip (not only the episode runner) sees the same story type.
        'story_type': doc.get('story_type'),
        'format': fmt['name'],
        'format_report': format_report(total, fmt, doc.get('format')),
        'transitions': [b.get('transition') for b in beats],
        'opening_hook': (doc.get('opening_hook') or {}).get('kind')
                        if isinstance(doc.get('opening_hook'), dict)
                        else doc.get('opening_hook'),
        'errors': errs,
        'glide_ok': all(glide_ok) if glide_ok else True,
        'report': {
            'n_beats': len(beats),
            'roles': [b.get('role') for b in beats],
            'n_cam_keys': len(keys),
            'n_elements': len(elements),
            'element_kinds': [e.get('kind') for e in elements],
            'min_nonhold_dt': min((c[0]-a[0] for a,c in zip(keys,keys[1:]) if round(a[0],4) not in holds), default=None),
            'route_fit': route_fit,
        }
    }
    from .layout import resolve_layout
    resolve_layout(plan)
    return plan


def instantiate_modules(beats, total, data=None, doc=None):
    """Turn beat['modules'] into renderable factory elements.

    Consecutive Flow `show` actions with the same route set become ONE FlowRoutes
    spanning the first-to-last beat (year/highlight keyed) so paths never redraw.
    """
    elements = []
    under = []
    over = []
    top = []
    year_keys = []
    flow = dict(route_ids=[], year_at=[], highlight_at=[], a=None, b=None,
                route_start={}, route_stops={})
    heat = None
    net = None
    prev_year = None
    for b in beats:
        focus = b.get('focus') or {}
        # the beat's own subject rings — the date belongs above them (rubric 5.4)
        beat_rings = None
        for mm in b.get('modules') or []:
            if mm.get('engine') == 'rings' and mm.get('lon') is not None:
                beat_rings = mm
                break
        for m in b.get('modules') or []:
            eng = m.get('engine')
            act = m.get('action') or 'show'
            if eng == 'timeline' and act in ('set_year', 'show', 'tick'):
                yk = {
                    't': float(b['t0']) + 0.25,  # POST_LAND_CHAIN: date after land
                    'year': m.get('year') or m.get('date'),
                    'date': m.get('date'),
                    'label': m.get('label') or '',
                    'lon': focus.get('lon'),
                    'lat': focus.get('lat'),
                }
                # a date over target rings sits *above* them: the compiler ties
                # the date to the rings the same beat stages (the hook's date
                # used to print across the Hormuz ring because the two were
                # authored at different coordinates).
                if beat_rings is not None:
                    yk['lon'] = beat_rings.get('lon', yk['lon'])
                    yk['lat'] = beat_rings.get('lat', yk['lat'])
                # a date over target rings is placed above them: carry the ring
                # size (and any authored nudge) from the module spec
                for k in ('outer_px', 'dx', 'dy', 'cx', 'cy'):
                    src = m if m.get(k) is not None else (beat_rings or {})
                    if src.get(k) is not None:
                        yk[k] = src[k]
                yk['_beat_b'] = float(b.get('t1', total))
                yk['_beat_t0'] = float(b['t0'])
                # a year that changes on a beat is a camera event: the frame
                # reacts once, then holds (CAM_REACT).
                yr_val = m.get('year') if m.get('year') is not None else m.get('date')
                yk['_year_change'] = (prev_year is not None and yr_val is not None
                                      and str(yr_val) != str(prev_year))
                if yr_val is not None:
                    prev_year = yr_val
                year_keys.append(yk)
            elif eng == 'flow':
                if flow['a'] is None:
                    flow['a'] = float(b['t0'])
                flow['b'] = float(b.get('t1', total))
                for rid in m.get('routes') or []:
                    if rid not in flow['route_ids']:
                        flow['route_ids'].append(rid)
                    # a route starts drawing on the beat that names it, not all
                    # at once (the Cape branch used to be half-drawn while the
                    # camera was still on Hormuz)
                    flow['route_start'].setdefault(rid, float(b['t0']))
                for rid, stop in (m.get('stops') or {}).items():
                    flow['route_stops'].setdefault(rid, stop)
                if m.get('highlight'):
                    flow['highlight_at'].append((float(b['t0']), m['highlight']))
                yr = m.get('year')
                if yr is None:
                    for mm in b.get('modules') or []:
                        if mm.get('engine') == 'timeline' and mm.get('year') is not None:
                            yr = mm['year']
                if yr is not None:
                    flow['year_at'].append((float(b['t0']), yr))
            elif eng == 'heatmap' and heat is None:
                heat = dict(a=float(b['t0']), b=float(b.get('t1', total)), spec=m)
            elif eng == 'network':
                spec = {k: v for k, v in m.items() if k not in ('engine', 'action')}
                if net is None:
                    net = dict(a=0.0, b=float(total), spec=spec)
                else:
                    net['spec'].update(spec)
                    net['b'] = float(total)
            elif eng == 'boundary':
                kw = {k: v for k, v in m.items() if k not in ('engine', 'action')}
                dest = under if act in ('mute', 'mute_outside', 'tint', 'faction', 'show') else over
                call_module('boundary', act, float(b['t0']) + 0.05, float(b.get('t1', total)),
                            focus=focus, host=dest, **kw)
            elif eng in ('wordmark', 'wordmark_hook', 'type_hook', 'marker', 'marker_oval',
                         'oval', 'icon_bubble', 'iconbubble', 'bubble', 'flag_card',
                         'flagcard', 'flag_icon', 'archive', 'archive_card', 'photo_card',
                         'bloom', 'glow_pass', 'neon', 'neon_line', 'fence',
                         'plate', 'plate_style',
                         # 2026-11-15 tier-1 devices (bible §3/§5)
                         'hatched_fill', 'hatch_fill', 'hatchedfill',
                         'countup_pictogram', 'pictogram', 'count_pictogram',
                         'strike_label', 'strikethrough',
                         'measure_arrow', 'measure',
                         'rank_badge', 'rankbadge', 'rank',
                         'emphasis', 'kinetic_emphasis',
                         'hex_inset', 'hexinset', 'hex',
                         'leader_label', 'leaderlabel', 'leader'):
                # 2026-11-15 reference devices: the wordmark and a plate belong
                # under the map overlays (the country outline is drawn *over* the
                # letters); the rest are stage chrome.
                kw = {k: v for k, v in m.items()
                      if k not in ('engine', 'action', 't1', 'dur')}
                dest = under if eng in ('wordmark', 'wordmark_hook', 'type_hook',
                                        'plate', 'plate_style',
                                        'hatched_fill', 'hatch_fill', 'hatchedfill') else over
                # 2026-11-15: the wordmark can be lifted above the map furniture
                # (`"layer": "top"`). A hatch / country tint / white coastline is
                # drawn after the old `under` wordmark, which cut the letters in
                # half on the Inchon hook and loop; `top` keeps the type whole and
                # a `reline` outline remains the one line that crosses it.
                want_layer = kw.get('layer')
                if want_layer is not None:
                    want_layer = str(want_layer).strip().lower()
                    if eng in ('wordmark', 'wordmark_hook', 'type_hook') and \
                            want_layer in ('under', 'over', 'top'):
                        dest = {'under': under, 'over': over, 'top': top}[want_layer]
                    else:
                        kw.pop('layer', None)
                hook_dev = bool(kw.pop('from_beat_start', False) or kw.pop('hook_device', False))
                # a hook device that is *type or a plate* belongs to the first
                # frame (0.10 s); any other device still lands on its POST_LAND
                # tier — the leader label was landing 0.10 s after the beat,
                # under the 0.18 s the chain requires.
                if hook_dev and landing_tier(eng, kw) <= 0:
                    t0_m = float(b['t0']) + 0.10
                else:
                    t0_m = float(b['t0']) + landing_offset(eng, kw)
                # A hook device can leave before its beat does: `dur` (or an
                # explicit t1) ends the element early so a wordmark does not
                # grow out of the frame while the camera exits to the next beat.
                t1_m = m.get('t1')
                if t1_m is None and m.get('dur') is not None:
                    t1_m = t0_m + float(m['dur'])
                if t1_m is None and hook_dev:
                    # an opening device belongs to the 0–3 s window, not the beat
                    t1_m = min(float(b.get('t1', total)), t0_m + 3.1)
                end_m = float(t1_m) if t1_m is not None else float(b.get('t1', total))
                call_module(eng, act, t0_m, end_m, focus=focus, host=dest, **kw)
            elif eng in ('label', 'extras', 'rings', 'stamp', 'kinetic', 'medallion',
                         'count', 'caliper', 'arrow', 'date', 'explosion', 'road_sign',
                         'flag_pin', 'hatch', 'shape_drop', 'inset', 'stat_pills', 'meridian',
                         'flagfill', 'flag_fill', 'countryfill', 'country_pack', 'maplabel',
                         'countup', 'image_inset', 'imageinset', 'prop', 'cutout_prop',
                         'tide', 'tide_gauge', 'clouds', 'cloud_vignette', 'vignette',
                         'flashburn', 'flash_burn', 'burn'):
                kw = {k: v for k, v in m.items()
                      if k not in ('engine', 'action', 't1', 'dur')}
                # A module may name its own window (`t1` or `dur`) so a graphic
                # can leave before a long camera pull-out shrinks it out of spec
                # (the Fundy bore arrows: the beat is 4.5 s but the camera starts
                # a 7× pull-out at +0.6 s, and the hero-area gate then measures a
                # quarter-drawn arrow).
                t0_m = float(b['t0']) + landing_offset(eng, kw)
                t1_m = m.get('t1')
                if t1_m is None and m.get('dur') is not None:
                    t1_m = t0_m + float(m['dur'])
                call_module(eng, act, t0_m,
                            float(t1_m) if t1_m is not None else float(b.get('t1', total)),
                            focus=focus, host=over, **kw)
    if year_keys:
        from .timeline import Timeline
        # One Timeline per shot: a date belongs to the beat that names it. A
        # single 0–total element kept the hook's year pill on screen through
        # every later beat (measured on the Hormuz spec).
        groups, cur, cur_b = [], [], None
        for k in year_keys:
            if k.get('year') is None:
                continue
            if cur and abs(float(k.get('_beat_b', 0)) - float(cur_b or 0)) > 1e-6:
                groups.append((cur, cur_b))
                cur = []
            cur.append(k)
            cur_b = k.get('_beat_b', cur_b)
        if cur:
            groups.append((cur, cur_b))
        for grp, gb in groups:
            dedup = []
            for k in grp:
                if not dedup or dedup[-1]['year'] != k['year']:
                    dedup.append(k)
            if not dedup:
                continue
            a_t = float(dedup[0]['t']) - 0.25
            b_t = float(gb if gb is not None else total)
            # A year change on a beat is a camera event, and each beat now owns
            # its own one-key Timeline (so the old per-key reacts list was always
            # empty and CAM_REACT fired). nudge_first makes the first key push.
            nudge = bool(dedup and dedup[0].pop('_year_change', False))
            nudge_at = dedup[0].pop('_beat_t0', None) if dedup else None
            Timeline(dedup, a=max(0.0, a_t), b=max(a_t + 0.6, b_t),
                     nudge_first=nudge, nudge_at=nudge_at, host=elements)
    if flow['route_ids']:
        from .flow import from_eia_data
        y0 = flow['year_at'][0][1] if flow['year_at'] else 2024
        h0 = flow['highlight_at'][0][1] if flow['highlight_at'] else None
        e = from_eia_data(flow['a'] or 0.0, flow['b'] or total, year=y0,
                          highlight=h0, route_ids=flow['route_ids'],
                          route_stops=flow['route_stops'] or None, host=elements)
        e['year_at'] = flow['year_at']
        e['highlight_at'] = flow['highlight_at']
        # per-route draw start: a route exists on screen from the beat that
        # stages it (story logic), not from the flow's first frame.
        e['route_start'] = dict(flow['route_start'])
        e['route_stops'] = dict(flow['route_stops'])
    if heat:
        from .heatmap import from_ne_egypt
        from_ne_egypt(heat['a'], heat['b'], host=elements)
    if net:
        from .network import from_landing_data
        spec = net['spec']
        kw = {k: spec[k] for k in (
            'links', 'sea_only', 'vias', 'water_vias', 'mute_countries',
            'traveler', 'orthogonal', 'faction_fill', 'mute',
            'cut_label_size', 'cut_label_col', 'cut_label_stroke', 'draw_dur', 'draw_lead', 'terrestrial_crossings',
            'labels', 'cut_until',
        ) if k in spec}
        if 'traveler' not in kw:
            kw['traveler'] = 'pulse'
        for k in ('offshore_km', 'node_windows', 'pulses_per_link', 'pulse_max'):
            if k in spec:
                kw[k] = spec[k]
        if kw.get('sea_only', True) and 'offshore_km' not in kw:
            kw['offshore_km'] = 110.0   # 12 px cable + glow must not sit on the coast
        kw.setdefault('pulses_per_link', 1)
        kw.setdefault('pulse_max', 4)
        from_landing_data(net['a'], net['b'],
                          cut_id=spec.get('cut_id', 'alexandria'),
                          cut_t=spec.get('cut_t', (net['a'] + net['b']) / 2),
                          host=elements, **kw)
    return under + elements + over + top


def _date_above_rings(elements):
    """A date pill over target rings is placed above them (rubric 5.4).

    The rings element and the timeline key are authored separately, so the
    compiler is what ties them: if a date key sits on a ring, the key inherits
    that ring's outer size and the pill moves up instead of printing over it.
    """
    rings = [e for e in elements or [] if e.get('kind') == 'factory_rings']
    if not rings:
        return
    for e in elements or []:
        if e.get('kind') != 'factory_timeline':
            continue
        for k in e.get('keys') or []:
            if k.get('lon') is None or k.get('lat') is None or k.get('outer_px'):
                continue
            for r in rings:
                if (abs(float(k['lon']) - float(r['lon'])) < 0.05
                        and abs(float(k['lat']) - float(r['lat'])) < 0.05):
                    k['outer_px'] = int(r.get('outer_px') or 360)
                    break


def subject_rings(spec='nile'):
    """Resolve a story/scenes ring spec to lon/lat rings."""
    from . import boundary
    if spec in (None, True, 'nile', 'egypt'):
        return boundary.nile_subject_rings()
    if spec in ('egypt_admin0', 'country', 'egypt-border'):
        return boundary.country_rings('Egypt')
    if isinstance(spec, (list, tuple)) and spec and isinstance(spec[0], (list, tuple)):
        return list(spec)
    if isinstance(spec, str) and spec.strip():
        try:
            return boundary.country_rings(spec.strip())
        except Exception:
            pass
    return boundary.nile_subject_rings()


def call_module(engine, action='show', t0=0.0, t1=10.0, focus=None, host=None, **kw):
    """Public dispatcher for scenes.py and story JSON.

    engine/action pairs episodes can write directly:
      boundary: mute | tint | front | steamroll
      heatmap:  show          (NE Egypt / Nile fill + mute + target rings)
      network:  show          (landing-city corridors + optional cut_id/cut_t)
      flow:     show          (EIA routes= [...], highlight=, year=)
      timeline: set_year      (year= or date='1945-08-09')
      label / extras:
                rings | stamp | kinetic | medallion | count | caliper | arrow
                explosion | road_sign | flag_pin | hatch | shape_drop | inset | stat_pills
    Camera is not an element — put dive_through / hd on the beat focus;
    compile_story runs plan_glides (CLOSE_PULLOUT + DIVE_THROUGH).
    """
    focus = focus or {}
    engine = str(engine or '').lower()
    action = str(action or 'show').lower()
    # allow engine='stamp' as shorthand for extras/stamp
    if engine in ('rings', 'stamp', 'kinetic', 'medallion', 'count', 'caliper', 'arrow', 'date',
                   'explosion', 'road_sign', 'flag_pin', 'hatch', 'shape_drop', 'inset', 'stat_pills', 'meridian',
                   'flagfill', 'flag_fill', 'countryfill', 'country_pack', 'maplabel',
                   'countup', 'image_inset', 'imageinset', 'prop', 'cutout_prop',
                   'tide', 'tide_gauge', 'clouds', 'cloud_vignette', 'vignette',
                   'flashburn', 'flash_burn', 'burn'):
        action, engine = engine, 'label'

    # --- 2026-11-15 reference devices (modules/refdevices.py) ----------------
    if engine in ('wordmark', 'wordmark_hook', 'type_hook'):
        from . import refdevices as rd
        lines = kw.get('lines')
        if lines:
            lines = [dict(row) for row in lines]
        return rd.WordmarkHook(kw.get('text') or '', t0, t1,
                               fs=kw.get('fs') or 150,
                               col=kw.get('col'),
                               font=kw.get('font') or 'playfair_black',
                               lines=lines,
                               lon=kw.get('lon', focus.get('lon')),
                               lat=kw.get('lat', focus.get('lat')),
                               xy=kw.get('xy'),
                               hd_ref=kw.get('hd_ref') or focus.get('hd'),
                               align=kw.get('align') or 'center',
                               glow=kw.get('glow') if kw.get('glow') is not None else 14,
                               stroke=kw.get('stroke') or 0,
                               shadow=kw.get('shadow') or True,
                               tracking=kw.get('tracking') if kw.get('tracking') is not None else 0.004,
                               reline=kw.get('reline'),
                               reline_w=kw.get('reline_w') or 6,
                               reline_col=kw.get('reline_col'),
                               fit=kw.get('fit') or 0.92,
                               angle_deg=kw.get('angle_deg') or 0.0,
                               layer=kw.get('layer') or 'top', host=host)
    if engine in ('marker', 'marker_oval', 'oval'):
        from . import refdevices as rd
        return rd.MarkerOval(t0, t1, lon=kw.get('lon', focus.get('lon')),
                             lat=kw.get('lat', focus.get('lat')), xy=kw.get('xy'),
                             w=kw.get('w') or 520, h=kw.get('h') or 260,
                             rot=kw.get('rot') or 0.0, col=kw.get('col'),
                             width=kw.get('width') or 9,
                             label=kw.get('label'),
                             label_font=kw.get('label_font') or 'caveat_bold',
                             label_fs=kw.get('label_fs') or 74,
                             label_col=kw.get('label_col'),
                             seed=kw.get('seed') or 7, host=host)
    if engine in ('icon_bubble', 'iconbubble', 'bubble'):
        from . import refdevices as rd
        return rd.IconBubble(kw.get('icon') or '',
                             float(kw.get('lon', focus.get('lon')) or 0),
                             float(kw.get('lat', focus.get('lat')) or 0),
                             t0, t1, d=kw.get('d') or 112,
                             ring=kw.get('ring'), field=kw.get('field'),
                             stand=kw.get('stand') or 110,
                             target=tuple(kw['target']) if kw.get('target') else None,
                             stroke=kw.get('stroke') or 3,
                             label=kw.get('label'),
                             label_fs=kw.get('label_fs') or 38, host=host)
    if engine in ('flag_card', 'flagcard', 'flag_icon'):
        from . import refdevices as rd
        return rd.FlagCard(kw.get('country') or kw.get('name') or '',
                           float(kw.get('lon', focus.get('lon')) or 0),
                           float(kw.get('lat', focus.get('lat')) or 0),
                           t0, t1, w=kw.get('w') or 150,
                           tilt=kw.get('tilt') if kw.get('tilt') is not None else -5,
                           border=kw.get('border') or 6,
                           fill_from=kw.get('fill_from'), host=host)
    if engine in ('archive', 'archive_card', 'photo_card'):
        from . import refdevices as rd
        return rd.ArchivePhotoCard(kw.get('src') or kw.get('image') or '',
                                   t0, t1, w=kw.get('w') or 520,
                                   tilt=kw.get('tilt') if kw.get('tilt') is not None else -7,
                                   lon=kw.get('lon'), lat=kw.get('lat'),
                                   xy=kw.get('xy'),
                                   slide=kw.get('slide') or (0, 190),
                                   blur=bool(kw.get('blur', True)),
                                   label=kw.get('label'),
                                   label_font=kw.get('label_font') or 'cinzel_bold',
                                   label_fs=kw.get('label_fs') or 32,
                                   oval=kw.get('oval'), host=host)
    if engine in ('bloom', 'glow_pass'):
        from . import refdevices as rd
        return rd.Bloom(t0, t1, radius=kw.get('radius') or 16,
                        strength=kw.get('strength') or 0.55,
                        threshold=kw.get('threshold') or 0.62,
                        tint=kw.get('tint'), q=kw.get('q') or 4, host=host)
    if engine in ('neon', 'neon_line', 'fence'):
        from . import refdevices as rd
        return rd.NeonLine(kw.get('pts') or [], t0, t1, col=kw.get('col'),
                           w=kw.get('w') or 7, glow=kw.get('glow') or 26,
                           draw_s=kw.get('draw_s') or 0.9, host=host)
    if engine in ('plate', 'plate_style'):
        from . import refdevices as rd
        extra = {k: v for k, v in kw.items()
                 if k in rd.PLATE_KEYS}
        # a plate that ends exactly where the next one begins leaves a 0.10 s
        # hole (PLATE_STYLE gate), so one beat may name the plate window itself
        # and the compiler overlaps neighbours by `blend` seconds.
        a0 = float(kw.get('a') if kw.get('a') is not None else t0)
        b0 = float(kw.get('b') if kw.get('b') is not None else t1)
        blend = float(kw.get('blend') or 0.0)
        if blend:
            a0, b0 = a0 - blend, b0 + blend
        return rd.PlateStyle(kw.get('style') or 'sand', a=a0, b=b0,
                             host=host, **extra)

    if engine in ('hatched_fill', 'hatch_fill', 'hatchedfill'):
        from . import refdevices as rd
        return rd.HatchedFill(country=kw.get('country'), rings=kw.get('rings'),
                              a=t0, b=t1, col=kw.get('col'),
                              hatch_col=kw.get('hatch_col'),
                              spacing=kw.get('spacing') or 20,
                              width=kw.get('width') or 3,
                              angle=kw.get('angle') if kw.get('angle') is not None else 45,
                              alpha=kw.get('alpha') if kw.get('alpha') is not None else 0.55,
                              hatch_alpha=kw.get('hatch_alpha') or 0.85,
                              outline=kw.get('outline'),
                              outline_w=kw.get('outline_w') or 5,
                              draw_on=kw.get('draw_on') or 0.9, host=host)
    if engine in ('countup_pictogram', 'pictogram', 'count_pictogram'):
        from . import refdevices as rd
        return rd.CountUpPictogram(kw.get('value') if kw.get('value') is not None else 0,
                                   t0, t1, unit=kw.get('unit', '%'),
                                   label=kw.get('label') or '',
                                   icon=kw.get('icon') or 'person',
                                   n=kw.get('n') or 10, fs=kw.get('fs') or 150,
                                   xy=kw.get('xy'), lon=kw.get('lon'), lat=kw.get('lat'),
                                   icon_px=kw.get('icon_px') or 78,
                                   gap=kw.get('gap') or 16, col=kw.get('col'),
                                   icon_col=kw.get('icon_col'), glow=kw.get('glow') or 12,
                                   tick=kw.get('tick') or 0.9, fill=kw.get('fill'),
                                   host=host)
    if engine in ('strike_label', 'strikethrough'):
        from . import refdevices as rd
        return rd.StrikethroughLabel(kw.get('text') or '',
                                     float(kw.get('lon', focus.get('lon')) or 0),
                                     float(kw.get('lat', focus.get('lat')) or 0),
                                     t0, t1, fs=kw.get('fs') or 86,
                                     col=kw.get('col'), font=kw.get('font') or 'montserrat',
                                     stroke=kw.get('stroke') or 0,
                                     glow=kw.get('glow') if kw.get('glow') is not None else 20,
                                     strike_word=kw.get('strike_word'),
                                     strike_col=kw.get('strike_col'),
                                     strike_w=kw.get('strike_w'),
                                     strike_angle=kw.get('strike_angle',
                                                         -7.0),
                                     dxy=kw.get('dxy') or (0, 0), host=host)
    if engine in ('measure_arrow', 'measure'):
        from . import refdevices as rd
        p0 = kw.get('p0') or [focus.get('lon'), focus.get('lat')]
        p1 = kw.get('p1') or [focus.get('lon'), focus.get('lat')]
        return rd.MeasureArrow(p0, p1, t0, t1, text=kw.get('text', 'auto'),
                               col=kw.get('col'), w=kw.get('w') or 6,
                               head=kw.get('head') or 30,
                               label_fs=kw.get('label_fs') or 54,
                               draw_s=kw.get('draw_s') or 0.8,
                               dots=bool(kw.get('dots', True)),
                               dot_col=kw.get('dot_col'), glow=kw.get('glow') or 10,
                               label_off=kw.get('label_off', -46),
                               head_style=kw.get('head_style') or 'double',
                               band=kw.get('band', 'auto'),
                               band_top=kw.get('band_top'), host=host)
    if engine in ('rank_badge', 'rankbadge', 'rank'):
        from . import refdevices as rd
        # `rank=0` and `prefix=''` are meaningful (the empty island's badge reads
        # "0"), and `x or default` turned both into "#1"
        rk = kw.get('rank')
        rk = 1 if rk is None else rk
        px = kw.get('prefix')
        return rd.RankBadge(rk, lon=kw.get('lon', focus.get('lon')),
                            lat=kw.get('lat', focus.get('lat')), a=t0, b=t1,
                            xy=kw.get('xy'), fs=kw.get('fs') or 64,
                            col=kw.get('col'), leader=bool(kw.get('leader', True)),
                            prefix='#' if px is None else px,
                            leader_px=kw.get('leader_px') or 70,
                            swaps=kw.get('swaps'), host=host)
    if engine in ('emphasis', 'kinetic_emphasis'):
        from . import refdevices as rd
        return rd.KineticEmphasis(kw.get('text') or '', t0, t1,
                                  xy=kw.get('xy'),
                                  lon=kw.get('lon', focus.get('lon')),
                                  lat=kw.get('lat', focus.get('lat')),
                                  rows=kw.get('rows'), fs=kw.get('fs') or 220,
                                  role=kw.get('role') or 'no', col=kw.get('col'),
                                  stroke=kw.get('stroke') if kw.get('stroke') is not None else 10,
                                  stroke_col=kw.get('stroke_col'),
                                  glow=kw.get('glow') if kw.get('glow') is not None else 26,
                                  rotate=kw.get('rotate') if kw.get('rotate') is not None else -8,
                                  sub=kw.get('sub'), sub_fs=kw.get('sub_fs'),
                                  sub_col=kw.get('sub_col'), fit=kw.get('fit') or 0.82,
                                  host=host)
    if engine in ('hex_inset', 'hexinset', 'hex'):
        from . import refdevices as rd
        return rd.HexInset(kw.get('src') or kw.get('image') or '', t0, t1,
                           w=kw.get('w') or 470, xy=kw.get('xy'),
                           lon=kw.get('lon'), lat=kw.get('lat'),
                           frame=kw.get('frame') or 22,
                           tilt=kw.get('tilt') or 0.0, host=host)
    if engine in ('leader_label', 'leaderlabel', 'leader'):
        from . import refdevices as rd
        return rd.LeaderLabel(kw.get('text') or '',
                              float(kw.get('lon', focus.get('lon')) or 0),
                              float(kw.get('lat', focus.get('lat')) or 0),
                              t0, t1, dy=kw.get('dy') if kw.get('dy') is not None else -150,
                              fs=kw.get('fs') or 92, col=kw.get('col'),
                              leader=kw.get('leader') or 3, dot=kw.get('dot') or 7,
                              align=kw.get('align') or 'center',
                              font=kw.get('font') or 'montserrat',
                              serif=bool(kw.get('serif')), host=host)
    if engine == 'boundary':
        from . import boundary
        rings = subject_rings(kw.get('rings') or kw.get('subject'))
        if action in ('mute', 'mute_outside'):
            return boundary.MuteOutside(rings, t0, t1, host=host)
        if action in ('front', 'steamroll'):
            path = kw.get('path') or boundary.egypt_front_path()
            front = boundary.FrontLine(path, a=t0, b=t1,
                                       marker_d=kw.get('marker_d') or 64,
                                       spacing=kw.get('spacing') or 80,
                                       rows=kw.get('rows') or boundary.FRONT_ROWS,
                                       emblem=kw.get('emblem') or 'rising_sun',
                                       def_emblem=kw.get('def_emblem'),
                                       att_col=kw.get('att_col'),
                                       def_col=kw.get('def_col'), host=host)
            if action == 'steamroll' or kw.get('steamroll', True):
                boundary.Steamroll(front, float(kw.get('steam_t0') or t0 + 0.2),
                                   float(kw.get('steam_t1') or t1))
            return front
        if action in ('flag', 'flagfill', 'flag_fill'):
            from . import extras
            return extras.FlagFill(kw.get('country') or kw.get('name') or kw.get('subject') or 'Egypt',
                                   t0, t1, mode='flag', alpha=kw.get('alpha') or 0.48,
                                   outline=kw.get('outline') or 5, host=host)
        # `border_pins` defaults to True and paints the ref4 *Japan* grammar
        # (rising-sun emblem inside, red disc outside, lat_min 29.8°). A story
        # about a different country must be able to turn it off — painting
        # rising-sun pins along the Korean border is a factual error, not a style.
        return boundary.FactionTint(rings, t0, t1,
                                    faction=kw.get('faction'),
                                    col=kw.get('col'),
                                    alpha=kw.get('alpha') or 0.70,
                                    border_pins=bool(kw.get('border_pins', True)),
                                    dot_style=kw.get('dot_style') or 'solid',
                                    pin_emblem=kw.get('pin_emblem'),
                                    marker_d=kw.get('marker_d') or 50,
                                    pin_ll=kw.get('pin_ll'),
                                    dot_ll=kw.get('dot_ll'),
                                    outline=kw.get('outline') or 4,
                                    host=host)

    if engine == 'heatmap':
        from .heatmap import from_ne_egypt
        return from_ne_egypt(t0, t1, host=host)

    if engine == 'network':
        from .network import from_landing_data
        nkw = {k: kw[k] for k in (
            'links', 'sea_only', 'vias', 'water_vias', 'mute_countries',
            'traveler', 'orthogonal', 'faction_fill', 'mute',
            'cut_label_size', 'cut_label_col', 'cut_label_stroke', 'draw_dur', 'draw_lead', 'terrestrial_crossings',
            'labels', 'cut_until',
        ) if k in kw}
        return from_landing_data(t0, t1,
                                 cut_id=kw.get('cut_id', 'alexandria'),
                                 cut_t=kw.get('cut_t', (t0 + t1) / 2), host=host, **nkw)

    if engine == 'flow':
        from .flow import from_eia_data
        return from_eia_data(t0, t1, year=kw.get('year') or 2024,
                             highlight=kw.get('highlight') or 'hormuz',
                             route_ids=kw.get('routes') or kw.get('route_ids'),
                             host=host)

    if engine == 'timeline':
        from .timeline import Timeline
        lon, lat = focus.get('lon'), focus.get('lat')
        key = {'t': t0, 'year': kw.get('year') or kw.get('date'),
               'label': kw.get('label') or '', 'lon': lon, 'lat': lat}
        # a date over target rings is placed above them; pass the ring size so
        # the placement can clear the ring it belongs to
        for k in ('outer_px', 'dx', 'dy', 'cx', 'cy'):
            if kw.get(k) is not None:
                key[k] = kw[k]
        return Timeline([key], a=t0, b=t1, host=host)

    if engine in ('label', 'extras'):
        from . import extras
        lon = kw.get('lon', focus.get('lon'))
        lat = kw.get('lat', focus.get('lat'))
        if action in ('rings', 'target_rings', 'show') and action != 'stamp':
            if action == 'show' and kw.get('text'):
                action = 'kinetic'
            else:
                return extras.TargetRings(float(lon or 0), float(lat or 0), t0, t1,
                                          n=kw.get('n') or 3, outer_px=kw.get('outer_px') or 360,
                                          host=host)
        if action in ('rings', 'target_rings'):
            return extras.TargetRings(float(lon or 0), float(lat or 0), t0, t1,
                                      n=kw.get('n') or 3, outer_px=kw.get('outer_px') or 360,
                                      host=host)
        if action == 'stamp':
            lon, lat = _resolve_at(kw, focus, lon, lat)
            return extras.Stamp(t0, t1, lon=lon, lat=lat, d=kw.get('d') or 180, host=host)
        if action in ('clouds', 'cloud_vignette', 'vignette'):
            # Edge cumulus vignette (ref4 de-composition: mercator + grade +
            # overlays + edge clouds). Wired so a story.json can stage it.
            return extras.CloudVignette(kw.get('preset') or 'light_edge',
                                        a=t0, b=t1, host=host)
        if action in ('flashburn', 'flash_burn', 'burn'):
            # Transition on the cut instant: pass `at` explicitly for a word cue.
            at = kw.get('at') if kw.get('at') is not None else (t0 + t1) / 2.0
            return extras.FlashBurn(float(at), dur=kw.get('dur') or 0.55,
                                    side=kw.get('side') or 'left',
                                    peak=kw.get('peak') or 0.82, host=host)
        if action in ('kinetic', 'sentence'):
            return extras.KineticTrail(kw.get('text') or kw.get('line') or '',
                                       t0, t1, fs=kw.get('fs') or 40,
                                       col=kw.get('col'),
                                       anchor=tuple(kw['anchor']) if kw.get('anchor') else None,
                                       host=host)
        if action in ('medallion', 'medal'):
            return extras.Medallion(kw.get('name') or kw.get('person') or '',
                                    faction=kw.get('faction') or 'japan',
                                    a=t0, b=t1, lon=lon if kw.get('x') is None else None,
                                    lat=lat if kw.get('x') is None else None,
                                    x=kw.get('x'), y=kw.get('y'),
                                    hero=bool(kw.get('hero')),
                                    shape=kw.get('shape') or 'octagon', host=host)
        if action in ('count', 'count_grid'):
            # `icon` points at the frozen silhouette family (soldier/ship/…),
            # so a count grid is a library asset row, not the built-in glyph.
            return extras.CountGrid(t0, t1, n=kw.get('n') or 24, cell=kw.get('cell') or 48,
                                    icon=kw.get('icon'),
                                    aspect=kw.get('aspect') or 1.0,
                                    origin=tuple(kw['origin']) if kw.get('origin') else None,
                                    col=kw.get('col'), host=host)
        if action == 'caliper':
            return extras.Caliper(tuple(kw['a_ll']), tuple(kw['b_ll']),
                                  kw.get('text') or '', t0, t1, host=host)
        if action in ('arrow', 'curved', 'threat'):
            return extras.CurvedArrow(tuple(kw['a_ll']), tuple(kw['b_ll']),
                                      t0, t1, bulge=kw.get('bulge') or 0.22,
                                      stroke=kw.get('stroke') or 22, host=host)
        if action == 'date':
            from .timeline import Timeline
            return Timeline([{'t': t0, 'year': kw.get('date') or kw.get('year'),
                              'lon': lon, 'lat': lat}], a=t0, b=t1, host=host)
        if action in ('tide', 'tide_gauge'):
            # InsetDisc + rising water sheet (BATTLEFIELD §B8). `assets/`-free by
            # design: it magnifies the frame the renderer already drew.
            lon, lat = _resolve_at(kw, focus, lon, lat)
            return extras.TideGauge(float(lon or 0), float(lat or 0), t0, t1,
                                    d=kw.get('d') or 470,
                                    level=kw.get('level') or 0.62,
                                    label=kw.get('label') or '32 ft',
                                    zoom=kw.get('zoom') or 2.4,
                                    rise=kw.get('rise'), host=host)
        if action in ('explosion', 'boom', 'impact'):
            # ImpactFX (assets/blasts plates + flash + shock ring), not the
            # hand-drawn ExplosionGlow: ASSET_REUSE blocks a flat glow dot.
            lon, lat = _resolve_at(kw, focus, lon, lat)
            return extras.ImpactFX(float(lon or 0), float(lat or 0), t0, t1,
                                   r=kw.get('r') or 120, host=host)
        if action == 'glow':
            lon, lat = _resolve_at(kw, focus, lon, lat)
            return extras.ExplosionGlow(float(lon or 0), float(lat or 0), t0, t1,
                                        r=kw.get('r') or 180, host=host)
        if action in ('prop', 'cutout_prop', 'cutout'):
            from . import extras
            return extras.CutoutProp(kw.get('name') or kw.get('prop') or '',
                                     t0, t1, x=kw.get('x'), y=kw.get('y'),
                                     lon=kw.get('lon'), lat=kw.get('lat'),
                                     w=kw.get('w'), yaw=kw.get('yaw') or 0,
                                     rot=kw.get('rot') or 0,
                                     hero=bool(kw.get('hero', True)), host=host)
        if action in ('road_sign', 'roadsign', 'sign'):
            return extras.RoadSign(t0, t1, top=kw.get('top') or 'GOOD CHOICE',
                                   bottom=kw.get('bottom') or 'BAD CHOICE',
                                   w=kw.get('w') or 280, x=kw.get('x'), y=kw.get('y'), host=host)
        if action in ('flag_pin', 'flagpin', 'pin'):
            return extras.FlagPin(float(lon or 0), float(lat or 0), t0, t1,
                                  faction=kw.get('faction') or 'japan',
                                  h=kw.get('h') or 50, host=host)
        if action in ('hatch', 'hatch_zone'):
            rings = subject_rings(kw.get('rings') or kw.get('subject'))
            return extras.HatchZone(rings, t0, t1, spacing=kw.get('spacing') or 22, host=host)
        if action in ('shape_drop', 'shapedrop'):
            rings = subject_rings(kw.get('rings') or kw.get('subject'))
            return extras.ShapeDrop(rings, t0, t1, dx=kw.get('dx') or 200,
                                    dy=kw.get('dy') or -280, host=host)
        if action in ('inset', 'inset_card'):
            return extras.InsetCard(kw.get('title') or '', kw.get('rows') or [], t0, t1,
                                    xy=kw.get('xy'), host=host)
        if action in ('meridian', 'date_line'):
            return extras.Meridian(float(kw.get('lon') or lon or 0), t0, t1,
                                   stroke=kw.get('stroke') or 6,
                                   dashed=bool(kw.get('dashed')), host=host)
        if action in ('stat_pills', 'pills'):
            return extras.StatPills(kw.get('items') or [], t0, t1,
                                    x=kw.get('x') or 90, y0=kw.get('y0') or 240, host=host)
        if action in ('flagfill', 'flag_fill', 'flag'):
            return extras.FlagFill(kw.get('country') or kw.get('name') or kw.get('subject') or '',
                                   t0, t1, mode=kw.get('mode') or 'flag',
                                   alpha=kw.get('alpha') or 0.48,
                                   outline=kw.get('outline') or 5, host=host)
        if action in ('countryfill', 'country_fill', 'tint_country'):
            return extras.CountryFill(kw.get('country') or kw.get('name') or '',
                                      t0, t1, mode=kw.get('mode') or 'tint',
                                      alpha=kw.get('alpha') or 0.32, col=kw.get('col'), host=host)
        if action in ('maplabel', 'name', 'country_label'):
            # angle_deg / style='text' / font carry the 2026-11-15 X4 relaxation
            # (tilted serif place names, UK t≈49 "Ireland").
            return extras.MapLabel(kw.get('text') or kw.get('name') or kw.get('country') or '',
                                   float(lon or 0), float(lat or 0), t0, t1,
                                   fs=kw.get('fs') or 44,
                                   col=kw.get('col'), dxy=kw.get('dxy'),
                                   angle_deg=kw.get('angle_deg') or 0.0,
                                   font=kw.get('font'), style=kw.get('style'),
                                   stroke=kw.get('stroke') or 0,
                                   shadow=kw.get('shadow'), host=host)
        if action in ('country_pack', 'named_country', 'country'):
            return extras.CountryPack(kw.get('country') or kw.get('name') or '',
                                      t0, t1, host=host, mode=kw.get('mode') or 'tint')
        if action in ('countup', 'count_up', 'slam'):
            return extras.CountUp(kw.get('value') or kw.get('n') or kw.get('number') or 0,
                                  t0, t1, suffix=kw.get('suffix') if kw.get('suffix') is not None else '%',
                                  prefix=kw.get('prefix') or '',
                                  label=kw.get('label') or '',
                                  fs=kw.get('fs') or 160,
                                  xy=tuple(kw['xy']) if kw.get('xy') else None,
                                  lon=kw.get('lon', lon), lat=kw.get('lat', lat),
                                  col=kw.get('col'), host=host)
        if action in ('image_inset', 'imageinset', 'photo_inset'):
            return extras.ImageInset(kw.get('title') or '', kw.get('image') or kw.get('src') or '',
                                     t0, t1, xy=kw.get('xy'), max_w=kw.get('max_w') or 460, host=host)
    raise ValueError(f'unknown engine/action {engine}/{action}')



def _resolve_at(kw, focus, lon, lat):
    """Resolve module at=/city= to landing-city coordinates."""
    ident = kw.get('at') or kw.get('city')
    if ident:
        cities = load_json('landing_cities.json')['cities']
        if ident not in cities:
            raise KeyError(f'unknown landing city {ident!r}')
        c = cities[ident]
        return float(c['lon']), float(c['lat'])
    return lon, lat


def _apply_basemap(doc, total, elements):
    style = (doc or {}).get('basemap')
    if style:
        from .extras import BasemapStyle
        BasemapStyle(style, a=0.0, b=total, host=elements)
    grade = (doc or {}).get('color_grade')
    if grade:
        from .extras import ColorGrade
        kw = {}
        if (doc or {}).get('land_shoulder', 175) is not None:
            kw['land_shoulder'] = float((doc or {}).get('land_shoulder', 175))
        ColorGrade(grade, a=0.0, b=float(total), host=elements, **kw)


def _beat_text(b):
    return ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line')).lower()


def _scope_network_nodes(beats, elements):
    """Beat-scoped node pins/labels (1536: 14 labels/frame vs ref 3.6–5.4).

    A landing node is only on screen during beats whose narration / caption /
    line names it; the cut node also shows through its cut callout window
    (network.node_visible). An explicit spec 'node_windows' wins.
    """
    for e in elements:
        if not e.get('nodes') or e.get('node_windows') is not None:
            continue
        wins = {}
        for n in e['nodes']:
            nid = str(n.get('id') or n.get('name'))
            names = {nid.replace('_', ' ').lower(), str(n.get('name') or '').lower()}
            names.discard('')
            for b in beats:
                txt = _beat_text(b)
                if any(re.search(r'\b' + re.escape(nm) + r'\b', txt) for nm in names):
                    wins.setdefault(nid, []).append([float(b['t0']), float(b['t1'])])
        e['node_windows'] = wins


_NUM_RE = None


def number_tokens(text):
    """Spoken-number tokens ('90%', '25%', '2024') normalised for comparison."""
    global _NUM_RE
    if _NUM_RE is None:
        _NUM_RE = re.compile(r'\d+(?:[.,]\d+)?\s*%?')
    return {m.group(0).replace(' ', '').replace(',', '') for m in _NUM_RE.finditer(str(text or ''))}


def countup_token(e):
    v = float(e.get('value') or 0)
    num = str(int(round(v))) if abs(v - round(v)) < 1e-6 else str(v)
    return f"{e.get('prefix') or ''}{num}{e.get('suffix') or ''}".strip()


def _dedupe_number_emphasis(elements):
    """One emphasis per number: a stat card wins over a red caption highlight.

    Caption *text* is never changed (approved); only the duplicate highlight
    colour on the same number while its card is on screen is dropped.
    """
    cards = [e for e in elements if e.get('kind') == 'factory_countup']
    for k in elements:
        if k.get('kind') != 'factory_kinetic' or not k.get('highlights'):
            continue
        keep = []
        for tok, col in k['highlights']:
            norm = str(tok).replace(' ', '')
            dup = any(countup_token(c) == norm
                      and min(float(c['b']), float(k['b'])) - max(float(c['a']), float(k['a'])) > 0.05
                      for c in cards)
            if not dup:
                keep.append((tok, col))
        k['highlights'] = keep or None


def _apply_captions(beats, elements):
    """Ref4 caption band: white KineticTrail at y=1288, fs=80, timed to the beat."""
    from .extras import KineticTrail
    from .core import W, WHITE
    caps = []
    for b in beats:
        text = b.get('caption') if b.get('caption') is not None else b.get('line')
        if not text:
            continue
        text = str(text).replace('\\n', '\n')
        a, bb = float(b['t0']), float(b['t1'])
        highlights = None
        if '{' in text and ':' in text:
            # caption token roles: `{num:80%}` → the data cyan of bible §4-3, so
            # red stays prohibition/correction and yellow stays rank/route
            from .refdevices import caption_highlights, caption_plain
            hl = caption_highlights(text)
            if hl:
                highlights = hl
                text = caption_plain(text)
        if highlights is None and (str(b.get('shot_type') or '') == 'hook' or '90%' in text):
            if '90%' in text:
                highlights = [('90%', (255, 56, 56))]
        # 2026-11-15 reference pass: a 6-px black outline at 80 px read as a
        # sticker on every frame. The reference caption is clean type over a
        # soft dark shadow, so the band keeps its size/position and loses the
        # outline (still white — the house caption rule and CAPGAP gate stand).
        KineticTrail(text, a, bb, anchor=(W / 2, 1288), fs=80, col=WHITE,
                     reveal='phrase', host=elements, highlights=highlights,
                     stroke=2,
                     shadow=dict(dx=0, dy=4, blur=8, col=(0, 0, 0), alpha=190))
        caps.append((a, bb, text, str(b.get('narration') or '')))
    # the subtitle band is a real line on screen; tell the ref devices where it
    # starts so a measure arrow / label can stop above it instead of printing
    # through the words (measured on the Inchon flank arrow).
    if caps:
        try:
            from .refdevices import set_caption_band
            tops = []
            for e in elements:
                if e.get('kind') == 'factory_kinetic' and e.get('lon') is None:
                    ay = float((e.get('anchor') or (0, 1288))[1])
                    if abs(ay - 1288.0) < 24:
                        tops.append(ay - 79.0)      # fs 80 line + stroke pad
            set_caption_band(min(tops) if tops else None)
        except Exception:
            pass
    return caps


def beat_at(plan, t):
    for b in plan['beats']:
        if b['t0'] <= t <= b['t1']:
            return b
    if t < plan['beats'][0]['t0']:
        return plan['beats'][0]
    return plan['beats'][-1]
