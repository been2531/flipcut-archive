"""Story Engine — hook → build → twist → close beat file → director plan.

A playlist episode is a beat file plus data. This compiler turns that file
into camera keys (QC-legal glides/holds) and a module playlist the renderer
or a scenes.py file can execute. It does not invent facts; every module call
points at licensed data already on disk.
"""
from __future__ import annotations
from .core import plan_glides, GLIDE_MIN, load_json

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


def cut_label_until(beats, keys, holds, cut_t):
    """End the cut callout when the cut shot sequence ends or the camera leaves."""
    if cut_t is None:
        return None
    until = None
    in_seq = False
    for b in beats or []:
        if str(b.get('shot_type') or '') == 'cut':
            in_seq = True
            until = float(b['t1'])
        elif in_seq:
            break
    hold_set = {round(float(h), 4) for h in (holds or [])}
    for a, b in zip(keys or [], (keys or [])[1:]):
        if a[0] + 1e-9 >= float(cut_t) and round(a[0], 4) not in hold_set:
            until = a[0] if until is None else min(float(until), float(a[0]))
            break
    return until


def compile_story(doc):
    """Return a plan: {cam_keys, holds, total, beats, modules, report}."""
    if isinstance(doc, str):
        doc = load_json(doc)
    errs = validate(doc)
    beats = list(doc['beats'])
    total = float(doc.get('total') or beats[-1]['t1'])
    targets = []
    prev_hd = None
    close_applied = False
    for b in beats:
        f = dict(b['focus'])
        hd = float(f['hd'])
        if b.get('role') == 'close' and prev_hd and not close_applied:
            # CLOSE_PULLOUT: apply once to the first close shot, not stacked on holds
            hd = max(hd, prev_hd * 1.8)
            f['hd'] = hd
            b['focus']['hd'] = hd
            close_applied = True
        targets.append({
            't': float(b['t0']), 'lon': float(f['lon']), 'lat': float(f['lat']),
            'hd': hd, 'dive_through': bool(b.get('dive_through') or f.get('dive_through')),
        })
        prev_hd = hd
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
    cut_t = None
    for e in elements:
        if e.get('cut') and e['cut'].get('t') is not None:
            cut_t = float(e['cut']['t'])
            break
    until = cut_label_until(beats, keys, holds, cut_t)
    if until is not None:
        for e in elements:
            if e.get('cut') and e['cut'].get('t') is not None and e['cut'].get('until') is None:
                e['cut']['until'] = float(until)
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
                         'flag_pin', 'hatch', 'shape_drop', 'inset', 'stat_pills', 'meridian'):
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
                   'explosion', 'road_sign', 'flag_pin', 'hatch', 'shape_drop', 'inset', 'stat_pills', 'meridian'):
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
        return boundary.FactionTint(rings, t0, t1,
                                    faction=kw.get('faction') or 'japan',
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
        ColorGrade(grade, a=0.0, b=float(total), host=elements)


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
        KineticTrail(text, a, bb, anchor=(W / 2, 1288), fs=80, col=WHITE,
                     reveal='phrase', host=elements)
        caps.append((a, bb, text, str(b.get('narration') or '')))
    return caps


def beat_at(plan, t):
    for b in plan['beats']:
        if b['t0'] <= t <= b['t1']:
            return b
    if t < plan['beats'][0]['t0']:
        return plan['beats'][0]
    return plan['beats'][-1]
