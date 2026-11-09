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
    plan = {
        'id': doc.get('id'),
        'playlist': doc.get('playlist'),
        'title': doc.get('title'),
        'total': total,
        'cam_keys': keys,
        'holds': sorted(holds),
        'beats': beats,
        'data': doc.get('data') or {},
        'errors': errs,
        'glide_ok': all(glide_ok) if glide_ok else True,
        'report': {
            'n_beats': len(beats),
            'roles': [b.get('role') for b in beats],
            'n_cam_keys': len(keys),
            'min_nonhold_dt': min((c[0]-a[0] for a,c in zip(keys,keys[1:]) if round(a[0],4) not in holds), default=None),
        }
    }
    return plan

def beat_at(plan, t):
    for b in plan['beats']:
        if b['t0'] <= t <= b['t1']:
            return b
    if t < plan['beats'][0]['t0']:
        return plan['beats'][0]
    return plan['beats'][-1]
