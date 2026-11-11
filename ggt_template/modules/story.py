"""Story Engine — hook → build → twist → close beat file → director plan.

A playlist episode is a beat file plus data. This compiler turns that file
into camera keys (QC-legal glides/holds) and a module playlist the renderer
or a scenes.py file can execute. It does not invent facts; every module call
points at licensed data already on disk.
"""
from __future__ import annotations
from .core import plan_glides, GLIDE_MIN, load_json, _move_need, ZOOM_CAP, EASE_PEAK
import math
import re

ROLES = ('hook', 'build', 'twist', 'close')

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


def compile_story(doc):
    """Return a plan: {cam_keys, holds, total, beats, modules, report}."""
    if isinstance(doc, str):
        doc = load_json(doc)
    errs = validate(doc)
    beats = list(doc['beats'])
    total = float(doc.get('total') or beats[-1]['t1'])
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
        targets.append({
            't': float(b.get('_arrive_t', b['t0'])), 'lon': float(f['lon']), 'lat': float(f['lat']),
            'hd': float(f['hd']),
            'dive_through': bool(b.get('dive_through') or f.get('dive_through')),
        })
    keys, holds = plan_glides(targets, total)
    # sanity: every non-first segment that is not a hold-frozen copy should be >= GLIDE_MIN
    glide_ok = []
    for a,c in zip(keys, keys[1:]):
        dur = c[0]-a[0]
        frozen = round(a[0],4) in holds
        if not frozen:
            glide_ok.append(dur >= GLIDE_MIN - 1e-6)
    elements = instantiate_modules(beats, total, doc.get('data') or {}, doc=doc)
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
    _ensure_named_country_packs(beats, elements)
    _ensure_place_markers(beats, elements)
    plan = {
        'id': doc.get('id'),
        'playlist': doc.get('playlist'),
        'title': doc.get('title'),
        'total': total,
        'cam_keys': keys,
        'holds': sorted(holds),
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
        'errors': errs,
        'glide_ok': all(glide_ok) if glide_ok else True,
        'report': {
            'n_beats': len(beats),
            'roles': [b.get('role') for b in beats],
            'n_cam_keys': len(keys),
            'n_elements': len(elements),
            'element_kinds': [e.get('kind') for e in elements],
            'min_nonhold_dt': min((c[0]-a[0] for a,c in zip(keys,keys[1:]) if round(a[0],4) not in holds), default=None),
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
    year_keys = []
    flow = dict(route_ids=[], year_at=[], highlight_at=[], a=None, b=None)
    heat = None
    net = None
    for b in beats:
        focus = b.get('focus') or {}
        for m in b.get('modules') or []:
            eng = m.get('engine')
            act = m.get('action') or 'show'
            if eng == 'timeline' and act in ('set_year', 'show', 'tick'):
                year_keys.append({
                    't': float(b['t0']) + 0.25,  # POST_LAND_CHAIN: date after land
                    'year': m.get('year') or m.get('date'),
                    'date': m.get('date'),
                    'label': m.get('label') or '',
                    'lon': focus.get('lon'),
                    'lat': focus.get('lat'),
                })
            elif eng == 'flow':
                if flow['a'] is None:
                    flow['a'] = float(b['t0'])
                flow['b'] = float(b.get('t1', total))
                for rid in m.get('routes') or []:
                    if rid not in flow['route_ids']:
                        flow['route_ids'].append(rid)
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
            elif eng in ('label', 'extras', 'rings', 'stamp', 'kinetic', 'medallion',
                         'count', 'caliper', 'arrow', 'date', 'explosion', 'road_sign',
                         'flag_pin', 'hatch', 'shape_drop', 'inset', 'stat_pills', 'meridian',
                         'flagfill', 'flag_fill', 'countryfill', 'country_pack', 'maplabel', 'countup', 'image_inset', 'imageinset'):
                kw = {k: v for k, v in m.items() if k not in ('engine', 'action')}
                call_module(eng, act, float(b['t0']) + 0.25, float(b.get('t1', total)),
                            focus=focus, host=over, **kw)
    if year_keys:
        from .timeline import Timeline
        dedup = []
        for k in year_keys:
            if k.get('year') is None:
                continue
            if not dedup or dedup[-1]['year'] != k['year']:
                dedup.append(k)
        if dedup:
            Timeline(dedup, a=0.0, b=total, host=elements)
    if flow['route_ids']:
        from .flow import from_eia_data
        y0 = flow['year_at'][0][1] if flow['year_at'] else 2024
        h0 = flow['highlight_at'][0][1] if flow['highlight_at'] else None
        e = from_eia_data(flow['a'] or 0.0, flow['b'] or total, year=y0,
                          highlight=h0, route_ids=flow['route_ids'], host=elements)
        e['year_at'] = flow['year_at']
        e['highlight_at'] = flow['highlight_at']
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
    return under + elements + over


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
                   'flagfill', 'flag_fill', 'countryfill', 'country_pack', 'maplabel', 'countup', 'image_inset', 'imageinset'):
        action, engine = engine, 'label'

    if engine == 'boundary':
        from . import boundary
        rings = subject_rings(kw.get('rings') or kw.get('subject'))
        if action in ('mute', 'mute_outside'):
            return boundary.MuteOutside(rings, t0, t1, host=host)
        if action in ('front', 'steamroll'):
            path = kw.get('path') or boundary.egypt_front_path()
            front = boundary.FrontLine(path, a=t0, b=t1,
                                       marker_d=kw.get('marker_d') or 64,
                                       spacing=kw.get('spacing') or 80, host=host)
            if action == 'steamroll' or kw.get('steamroll', True):
                boundary.Steamroll(front, float(kw.get('steam_t0') or t0 + 0.2),
                                   float(kw.get('steam_t1') or t1))
            return front
        if action in ('flag', 'flagfill', 'flag_fill'):
            from . import extras
            return extras.FlagFill(kw.get('country') or kw.get('name') or kw.get('subject') or 'Egypt',
                                   t0, t1, mode='flag', alpha=kw.get('alpha') or 0.48,
                                   outline=kw.get('outline') or 5, host=host)
        return boundary.FactionTint(rings, t0, t1,
                                    faction=kw.get('faction'),
                                    col=kw.get('col'),
                                    alpha=kw.get('alpha') or 0.70, host=host)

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
            return extras.CountGrid(t0, t1, n=kw.get('n') or 24, cell=kw.get('cell') or 48, host=host)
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
        if action in ('explosion', 'glow', 'boom'):
            lon, lat = _resolve_at(kw, focus, lon, lat)
            return extras.ExplosionGlow(float(lon or 0), float(lat or 0), t0, t1,
                                        r=kw.get('r') or 180, host=host)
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
            return extras.MapLabel(kw.get('text') or kw.get('name') or kw.get('country') or '',
                                   float(lon or 0), float(lat or 0), t0, t1,
                                   fs=kw.get('fs') or 44, host=host)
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
        if str(b.get('shot_type') or '') == 'hook' or '90%' in text:
            if '90%' in text:
                highlights = [('90%', (255, 56, 56))]
        KineticTrail(text, a, bb, anchor=(W / 2, 1288), fs=80, col=WHITE,
                     reveal='phrase', host=elements, highlights=highlights)
        caps.append((a, bb, text, str(b.get('narration') or '')))
    return caps


def beat_at(plan, t):
    for b in plan['beats']:
        if b['t0'] <= t <= b['t1']:
            return b
    if t < plan['beats'][0]['t0']:
        return plan['beats'][0]
    return plan['beats'][-1]
