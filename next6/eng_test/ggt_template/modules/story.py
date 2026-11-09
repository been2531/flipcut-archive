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

def compile_story(doc):
    """Return a plan: {cam_keys, holds, total, beats, modules, report}."""
    if isinstance(doc, str):
        doc = load_json(doc)
    errs = validate(doc)
    beats = list(doc['beats'])
    total = float(doc.get('total') or beats[-1]['t1'])
    targets = []
    for b in beats:
        f = b['focus']
        targets.append((float(b['t0']), float(f['lon']), float(f['lat']), float(f['hd'])))
    keys, holds = plan_glides(targets, total)
    # sanity: every non-first segment that is not a hold-frozen copy should be >= GLIDE_MIN
    glide_ok = []
    for a,c in zip(keys, keys[1:]):
        dur = c[0]-a[0]
        frozen = round(a[0],4) in holds
        if not frozen:
            glide_ok.append(dur >= GLIDE_MIN - 1e-6)
    elements = instantiate_modules(beats, total, doc.get('data') or {})
    plan = {
        'id': doc.get('id'),
        'playlist': doc.get('playlist'),
        'title': doc.get('title'),
        'total': total,
        'cam_keys': keys,
        'holds': sorted(holds),
        'beats': beats,
        'elements': elements,
        'data': doc.get('data') or {},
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


def instantiate_modules(beats, total, data=None):
    """Turn beat['modules'] into renderable factory elements.

    Consecutive Flow `show` actions with the same route set become ONE FlowRoutes
    spanning the first-to-last beat (year/highlight keyed) so paths never redraw.
    """
    elements = []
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
                    't': float(b['t0']),
                    'year': m.get('year'),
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
            elif eng == 'network' and net is None:
                net = dict(a=float(b['t0']), b=float(b.get('t1', total)), spec=m)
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
        from_landing_data(net['a'], net['b'],
                          cut_id=spec.get('cut_id', 'alexandria'),
                          cut_t=spec.get('cut_t', (net['a'] + net['b']) / 2),
                          host=elements)
    return elements


def beat_at(plan, t):
    for b in plan['beats']:
        if b['t0'] <= t <= b['t1']:
            return b
    if t < plan['beats'][0]['t0']:
        return plan['beats'][0]
    return plan['beats'][-1]
