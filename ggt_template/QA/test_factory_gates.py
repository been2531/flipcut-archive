#!/usr/bin/env python3
"""Tests for fingerprint scoring, geo/fact verification, the hidden-chokepoint
series template and the self-improvement ratchet. Headless, no render.

  python3 ggt_template/QA/test_factory_gates.py            # all parts
  python3 ggt_template/QA/test_factory_gates.py geo ledger # some parts
  python3 ggt_template/QA/test_factory_gates.py fingerprint --mp4 /workspace/review/pilot1_81753dd.mp4
"""
from __future__ import annotations

import copy
import json
import pickle
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PLAN = HERE / 'fixtures' / 'red_sea_81753dd_plan.pkl'
DOC = HERE / 'fixtures' / 'red_sea_81753dd_doc.json'
PILOT = ROOT / 'pilots' / 'red-sea-europe-asia-cables'
SERIES = ROOT / 'series' / 'hidden_chokepoint'

RESULTS = []


def ok(name, cond, note=''):
    RESULTS.append((name, bool(cond), note))
    print(f"  {'PASS' if cond else 'FAIL'}  {name}  {note}")


def fixture():
    return pickle.loads(PLAN.read_bytes()), json.loads(DOC.read_text(encoding='utf-8'))


def sources():
    return json.loads((PILOT / 'sources.json').read_text(encoding='utf-8'))


def fails(checks, name):
    return [c for c in checks if c['name'] == name and not c['pass']]


# ---------------------------------------------------------------------------

def test_fingerprint(mp4=None):
    print('fingerprint')
    from modules import fingerprint as F
    tg = json.loads(F.TARGETS.read_text(encoding='utf-8')) if F.TARGETS.is_file() else None
    ok('targets file exists', tg is not None, str(F.TARGETS.name))
    if not tg:
        return
    refs = set()
    for t in tg['types'].values():
        refs |= set(t['refs'])
    own = [r for r in refs if any(m in r.lower() for m in F.OWN_CHANNEL_MARKERS)]
    ok('own channel never a target', not own, f'{len(refs)} external refs')
    ok('own-channel filter works', F.is_own_channel('x', {'file': '/x/ggt_template/pilots/a/out/a.mp4'}))
    rt = F.load_targets('route') or {}
    need = {'cut_rate_per_10s', 'text_h_frac', 'labels_per_frame', 'pan_h_s_median',
            'hook_big_text_t', 'first_graphic_t', 'big_text_cards_per_min'}
    have = set((rt.get('ranges') or {}))
    ok('route target covers required metrics', need <= have, f'missing={sorted(need - have)}')
    plan, doc = fixture()
    m = F.episode_metrics(plan, mp4) if mp4 else {}
    sc = F.score(m, F.story_type(doc))
    print('    metrics', json.dumps(m))
    for c in sc:
        print(f"    {'ok ' if c['pass'] else 'OUT'} {c['detail']}  fix={c['fix']}")
    ok('every out-of-range metric has a rule or is needs_human',
       all(c['pass'] or c['fix'] in (None,) or c['fix'] for c in sc))
    # synthetic out-of-range → fix rule applied by frame_qc.apply_rules
    from modules.frame_qc import apply_rules
    lo = rt['ranges']['text_h_frac']['lo']
    fake = F.score({'text_h_frac': lo * 0.5}, 'route')
    fs0 = [e.get('fs') for e in plan['elements'] if e.get('kind') == 'factory_kinetic'][0]
    p2 = copy.deepcopy(plan)
    did, params = apply_rules(p2, doc, {'checks': fake}, {})
    fs1 = [e.get('fs') for e in p2['elements'] if e.get('kind') == 'factory_kinetic'][0]
    ok('low text height → caption_scale up', did and did[0]['rule'] == 'caption_scale' and fs1 > fs0,
       f'fs {fs0}→{fs1}')
    # queue → replay on the next render's freshly compiled plan
    from modules.frame_qc import queue_fixes, replay_fixes
    hi = rt['ranges']['text_h_frac']['hi']
    with tempfile.TemporaryDirectory() as d:
        rep = {'checks': [dict(c, soft=True) for c in F.score({'text_h_frac': hi * 2}, 'route')]}
        q1, h1 = queue_fixes(copy.deepcopy(plan), doc, rep, d)
        fresh = copy.deepcopy(plan)
        replay_fixes(fresh, doc, d)
        fs2 = [e.get('fs') for e in fresh['elements'] if e.get('kind') == 'factory_kinetic'][0]
        ok('fingerprint fix is queued and replayed next render', q1 and fs2 < fs0, f'fs {fs0}→{fs2}')
        for _ in range(6):
            q, h = queue_fixes(copy.deepcopy(plan), doc, rep, d)
        ok('bounded rule exhausts → needs_human (🙋)', 'text_h_frac' in h, f'needs_human={h}')
        rep2 = {'checks': [dict(c, soft=True) for c in F.score({'big_text_cards_per_min': 0.0}, 'route')]}
        _, h2 = queue_fixes(copy.deepcopy(plan), doc, rep2, d)
        ok('metric without a rule → needs_human', 'big_text_cards_per_min' in h2, f'needs_human={h2}')
        rep3 = {'checks': [dict(c, soft=True) for c in F.score(
            {'cut_rate_per_10s': 0.0, 'pan_h_s_median': 9.9}, 'route')]}
        q3, h3 = queue_fixes(copy.deepcopy(plan), doc, rep3, d)
        ok('owner-rule metrics (cut rate, camera pan) stay advisory: no queue, no 🙋',
           not h3 and not [x for x in q3 if x['for'] in ('cut_rate_per_10s', 'pan_h_s_median')],
           f'queued={q3} needs={h3}')


def test_geo():
    print('geo')
    from modules import geo_verify as G
    from modules.frame_qc import apply_rules
    plan, doc = fixture()
    src = sources()
    base = G.verify(plan, doc, src)
    ok('Red Sea plan passes geo + facts', not [c for c in base if not c['pass']],
       f'{len(base)} checks')

    p = copy.deepcopy(plan)
    net = next(e for e in p['elements'] if e['kind'] == 'factory_network')
    aden = next(n for n in net['nodes'] if n['id'] == 'aden')
    aden['lon'] += 1.0
    c = G.verify(p, doc, src)
    ok('moved Aden pin fails', fails(c, 'geo_pin'), fails(c, 'geo_pin')[0]['detail'] if fails(c, 'geo_pin') else '')
    did, _ = apply_rules(p, doc, {'checks': c}, {})
    ok('geo_snap_pin auto-corrects', not fails(G.verify(p, doc, src), 'geo_pin'),
       str([d['rule'] for d in did]))

    p = copy.deepcopy(plan)
    yem = next(e for e in p['elements'] if e.get('country') == 'Yemen')
    yem['rings'] = [[(44, 13), (52, 13), (52, 19), (44, 19), (44, 13)]]
    c = G.verify(p, doc, src)
    ok('box-shaped Yemen border fails', fails(c, 'geo_border'),
       fails(c, 'geo_border')[0]['detail'] if fails(c, 'geo_border') else '')
    apply_rules(p, doc, {'checks': c}, {})
    ok('geo_replace_rings auto-corrects', not fails(G.verify(p, doc, src), 'geo_border'))

    d2 = copy.deepcopy(doc)
    d2['beats'][0]['narration'] = 'Over ninety-five percent of Europe–Asia internet capacity runs through one sea.'
    c = G.check_numbers(d2, src)
    ok('unsourced spoken number blocks', fails(c, 'fact_number'),
       fails(c, 'fact_number')[0]['detail'] if fails(c, 'fact_number') else '')
    ok('fact mismatch has no auto-fix (script is approved)', all(x['fix'] is None for x in fails(c, 'fact_number')))

    d3 = copy.deepcopy(doc)
    d3['beats'][7]['narration'] = 'Aden to Jeddah is 500 km.'
    c = G.check_distances_areas(d3, plan)
    ok('wrong Aden–Jeddah distance blocks', fails(c, 'geo_distance'),
       fails(c, 'geo_distance')[0]['detail'] if fails(c, 'geo_distance') else '')
    d3['beats'][7]['narration'] = 'Aden to Jeddah is 1,110 km.'
    ok('correct distance passes', not fails(G.check_distances_areas(d3, plan), 'geo_distance'))
    d4 = copy.deepcopy(doc)
    d4['beats'][6]['narration'] = 'Egypt covers 400,000 km².'
    ok('wrong Egypt area blocks', fails(G.check_distances_areas(d4, plan), 'geo_area'))

    p = copy.deepcopy(plan)
    net = next(e for e in p['elements'] if e['kind'] == 'factory_network')
    ln = next(l for l in net['links'] if l['id'] == 'mumbai-aden')
    ln['path'] = [(72.85, 19.02), (60.0, 23.0), (50.0, 22.0), (45.01, 12.78)]  # over Arabia
    c = G.check_cables(p)
    ok('cable drawn over land fails', fails(c, 'geo_cable'),
       fails(c, 'geo_cable')[0]['detail'] if fails(c, 'geo_cable') else '')


def test_template():
    print('template')
    sys.path.insert(0, str(SERIES))
    import importlib
    build = importlib.import_module('build')
    table = json.loads((SERIES / 'tables' / 'red-sea-europe-asia-cables.json').read_text(encoding='utf-8'))
    script = json.loads((SERIES / 'scripts' / 'red-sea-europe-asia-cables.json').read_text(encoding='utf-8'))
    story, src = build.build_story(table, script)
    pilot = json.loads((PILOT / 'story.json').read_text(encoding='utf-8'))
    for b in pilot['beats']:
        b.pop('t0', None)
        b.pop('t1', None)
    ok('table → story.json reproduces the Red Sea pilot', story == pilot)
    ok('table → sources.json reproduces the pilot',
       src == json.loads((PILOT / 'sources.json').read_text(encoding='utf-8')))
    from modules.narrate import parse_narration_lines
    ok('generated script.md narration matches',
       parse_narration_lines(build.script_md(table, story)) ==
       parse_narration_lines((PILOT / 'script.md').read_text(encoding='utf-8')))
    bad = copy.deepcopy(script)
    bad['lines'][9]['narration'] = 'About forty percent of Asia–Europe traffic was affected.'
    errs = build.validate_script(json.loads(build.TEMPLATE.read_text(encoding='utf-8')), table, bad)
    ok('unsourced number in batch script is rejected', any('40' in e for e in errs), errs[0] if errs else '')
    t2 = copy.deepcopy(table)
    t2['cut']['site'] = 'atlantis'
    try:
        build.build_story(t2, script)
        ok('unknown place is rejected', False)
    except (KeyError, SystemExit) as exc:
        ok('unknown place is rejected', True, str(exc)[:80])


def test_ledger():
    print('ledger')
    from modules import ledger as L
    from modules import fingerprint as F
    if not F.TARGETS.is_file():
        ok('ledger needs targets', False)
        return
    rt = F.load_targets('route')['ranges']
    m_ok = {k: r['median'] for k, r in rt.items()}
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / 'ledger.jsonl'
        L.append('ep1', 'route', m_ok, True, path=path)
        fl = L.floors('route', path=path)
        ok('passed episode raises the floor', fl and all(v[0] == 1.0 for v in fl.values()),
           f'{len(fl)} metrics')
        worse = dict(m_ok)
        worse['text_h_frac'] = rt['text_h_frac']['lo'] * 0.5
        c = L.ratchet_checks(worse, 'route', path=path)
        reg = [x for x in c if not x['pass']]
        ok('regression below best passed fails', reg and reg[0]['metric_key'] == 'text_h_frac',
           reg[0]['detail'] if reg else '')
        ok('regression carries the fingerprint fix rule first', reg and reg[0]['fix'] == 'caption_scale')
        worse2 = dict(m_ok)
        worse2['big_text_cards_per_min'] = rt['big_text_cards_per_min']['hi'] * 3 + 1
        reg2 = [x for x in L.ratchet_checks(worse2, 'route', path=path) if not x['pass']]
        ok('regression without a rule → needs_human (🙋)', reg2 and reg2[0]['fix'] is None,
           str([x['name'] for x in reg2]))
        worse3 = dict(m_ok)
        worse3['cut_rate_per_10s'] = rt['cut_rate_per_10s']['hi'] * 3 + 1
        reg3 = [x for x in L.ratchet_checks(worse3, 'route', path=path) if not x['pass']]
        ok('cut-rate regression stays advisory (no ratchet block)', not reg3, str(reg3))
        L.append('ep_fail', 'route', worse, False, path=path)
        ok('failed episode does not move the floor', L.floors('route', path=path) == fl)
        ok('targets stay the references (floor never sets ranges)',
           F.load_targets('route')['ranges'] == rt)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    mp4 = None
    if '--mp4' in args:
        i = args.index('--mp4')
        mp4 = args[i + 1]
        del args[i:i + 2]
    parts = args or ['fingerprint', 'geo', 'template', 'ledger']
    for p in parts:
        if p == 'fingerprint':
            test_fingerprint(mp4)
        elif p == 'geo':
            test_geo()
        elif p == 'template':
            test_template()
        elif p == 'ledger':
            test_ledger()
    bad = [r for r in RESULTS if not r[1]]
    print(f"{len(RESULTS) - len(bad)}/{len(RESULTS)} passed")
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
