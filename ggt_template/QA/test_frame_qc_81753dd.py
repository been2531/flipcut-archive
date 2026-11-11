#!/usr/bin/env python3
"""Prove every 81753dd by-eye defect is caught by frame_qc gates.

The 81753dd compile (Yemen never held, Aden under captions, fiber inset over
Suez, cut stamp leaking into three_systems, loop hd 58.7) is stored as a
fixture. The matching mp4 is /workspace/review/pilot1_81753dd.mp4 (not
committed). Plan gates catch all five defects; --pixel also scores decoded
frames from the mp4.

Usage (from the factory-ready repo root):

  python3 ggt_template/QA/test_frame_qc_81753dd.py
  python3 ggt_template/QA/test_frame_qc_81753dd.py \\
      --mp4 /workspace/review/pilot1_81753dd.mp4
"""
from __future__ import annotations

import argparse
import copy
import json
import pickle
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent  # ggt_template/
REPO = ROOT.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FIXTURE_PLAN = HERE / 'fixtures' / 'red_sea_81753dd_plan.pkl'
FIXTURE_DOC = HERE / 'fixtures' / 'red_sea_81753dd_doc.json'
DEFAULT_MP4 = Path('/workspace/review/pilot1_81753dd.mp4')
FALLBACK_MP4 = Path('/tmp/ggt_81753dd/red-sea-europe-asia-cables.mp4')

# (gate name, substring that must appear in a failing detail)
REQUIRED = (
    ('caption_overlap', 'aden'),          # Aden under kinetic captions
    ('hero_hold', 'yemen'),               # Yemen never reached a locked hold
    ('inset_overlap', 'suez'),            # fiber inset over the Suez label
    ('stamp_lifetime', 'three_systems'),  # cut remnant into three_systems
    ('loop_hd', '58.'),                   # loop hd 58.7 vs hook 55
)


def load_fixture():
    if not FIXTURE_PLAN.is_file() or not FIXTURE_DOC.is_file():
        raise SystemExit(f'missing fixtures: {FIXTURE_PLAN} {FIXTURE_DOC}')
    plan = pickle.loads(FIXTURE_PLAN.read_bytes())
    doc = json.loads(FIXTURE_DOC.read_text(encoding='utf-8'))
    return plan, doc


def hits(report, name, needle):
    needle = needle.lower()
    out = []
    for c in report.get('checks') or []:
        if c.get('pass') or c.get('name') != name:
            continue
        blob = ' '.join(str(c.get(k) or '') for k in ('detail', 'beat', 'name'))
        if needle in blob.lower():
            out.append(c)
    return out


def prove_required(report):
    rows = []
    ok = True
    for name, needle in REQUIRED:
        found = hits(report, name, needle)
        rows.append((name, needle, found))
        if not found:
            ok = False
    return ok, rows


def test_apply_and_guards(plan, doc, report):
    from modules.frame_qc import apply_rules, RULES, _rule_layout_nudge

    clone = copy.deepcopy(plan)
    story = copy.deepcopy(doc)
    did, params = apply_rules(clone, story, report, {})
    rules = {d['rule'] for d in did}
    expect = {'layout_nudge', 'hero_hold_replan', 'cut_lifetime_clamp',
              'loop_rhyme_replan'}
    missing = expect - rules
    # Bounded exhaustion: a fourth layout pass no longer changes the value.
    old, new = _rule_layout_nudge(clone, story, {'layout_passes': 3})
    exhausted = old == new
    return {
        'applied': sorted(rules),
        'missing_rules': sorted(missing),
        'n_fixes': len(did),
        'layout_exhausted': exhausted,
        'ok': not missing and exhausted and bool(did),
        'known_rules': sorted(RULES),
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--mp4', default=None)
    ap.add_argument('--pixel', action='store_true',
                    help='Also run merc/pixel gates (slower).')
    ap.add_argument('--out', default='/tmp/ggt_frame_qc_81753dd')
    args = ap.parse_args(argv)

    mp4 = Path(args.mp4) if args.mp4 else (
        DEFAULT_MP4 if DEFAULT_MP4.is_file() else FALLBACK_MP4)
    if not mp4.is_file():
        print(f'WARN  mp4 not found at {mp4}; running plan gates only')
        mp4 = None

    from modules.frame_qc import run_frame_qc, EXPECTED_81753DD

    plan, doc = load_fixture()
    strip = Path('/tmp/ggt_81753dd/beats_the_reference.jpg')
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    report = run_frame_qc(
        plan, doc, mp4=mp4, out_dir=out_dir,
        strip_path=strip if strip.is_file() else None,
        pixel=bool(args.pixel),
        labels=False,
    )

    ok, rows = prove_required(report)
    print(f"mp4     {mp4}")
    print(f"n_block {report['n_block']}")
    print(f"needs_human {report['needs_human']}")
    print(f"auto_fixable {report['auto_fixable']}")
    print('--- required 81753dd defects ---')
    for name, needle, found in rows:
        detail = (found[0].get('detail') if found else '') or ''
        flag = 'FAIL(caught)' if found else 'MISS'
        print(f"  {flag:12} {name:18} needle={needle!r}  {detail[:160]}")

    fired = {c['name'] for c in report.get('checks') or [] if not c.get('pass')}
    print(f"fired gates: {sorted(fired)}")
    extra_missing = [n for n in EXPECTED_81753DD if n not in fired]
    if extra_missing:
        print(f"EXPECTED_81753DD not fired: {extra_missing}")
        ok = False

    guards = test_apply_and_guards(plan, doc, report)
    print('--- apply_rules ---')
    print(f"  applied {guards['applied']} missing={guards['missing_rules']} "
          f"layout_exhausted={guards['layout_exhausted']}")
    if not guards['ok']:
        ok = False

    summary = {
        'ok': ok,
        'mp4': str(mp4) if mp4 else None,
        'n_block': report['n_block'],
        'fired': sorted(fired),
        'required': [
            {'name': n, 'needle': nd, 'caught': bool(f),
             'detail': (f[0].get('detail') if f else None)}
            for n, nd, f in rows
        ],
        'apply_rules': guards,
    }
    (out_dir / 'test_81753dd.json').write_text(
        json.dumps(summary, indent=2, ensure_ascii=False, default=str) + '\n',
        encoding='utf-8')
    print('PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
