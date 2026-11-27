#!/usr/bin/env python3
"""Hidden-chokepoint series template: data table (+ script lines) → episode.

No AI inside the pipeline. Script lines come from batched script writing
(`batch` writes one prompt JSONL for an external writer; `ingest` validates
the returned lines). Building does not render anything.

  # validate + build an episode folder (story.json, sources.json, script.md)
  python3 ggt_template/series/hidden_chokepoint/build.py build \\
      tables/<id>.json scripts/<id>.json --out ggt_template/pilots/<id>

  # write batched script-writing prompts for many tables (no API call)
  python3 ggt_template/series/hidden_chokepoint/build.py batch tables/*.json \\
      --out /tmp/chokepoint_batch.jsonl

  # validate returned script lines without building
  python3 ggt_template/series/hidden_chokepoint/build.py ingest tables/<id>.json scripts/<id>.json
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # ggt_template/
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

TEMPLATE = HERE / 'template.json'
PH = re.compile(r'^\{\{(.+)\}\}$')
ROLE_HEAD = {'hook': 'HOOK', 'build': 'BUILD', 'twist': 'TWIST', 'close': 'CLOSE'}


def _get(table, path):
    cur = table
    for k in path.split('.'):
        if isinstance(cur, list):
            cur = cur[int(k)]
        else:
            if k not in cur:
                raise KeyError(f'table is missing {path!r}')
            cur = cur[k]
    return cur


def _city(path, table):
    from modules.geo_verify import gazetteer
    parts = path.split('.')
    field = parts[-1]
    cid = _get(table, '.'.join(parts[:-1]))
    g = gazetteer()
    if cid not in g:
        raise KeyError(f'{cid!r} is not in the Natural Earth gazetteer')
    return float(g[cid][field])


def resolve(obj, table):
    if isinstance(obj, dict):
        return {k: resolve(v, table) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve(v, table) for v in obj]
    if isinstance(obj, str):
        m = PH.match(obj)
        if not m:
            return obj
        key = m.group(1)
        if key.startswith('@city:'):
            return _city(key[6:], table)
        if key.startswith('@rows:'):
            return [[n, 'cut'] for n in _get(table, key[6:])]
        return copy.deepcopy(_get(table, key))
    return obj


def validate_script(tpl, table, script):
    from modules.geo_verify import check_numbers
    errs = []
    lines = script.get('lines') or []
    rules = tpl.get('script_rules') or {}
    if len(lines) != len(tpl['slots']):
        errs.append(f"need {len(tpl['slots'])} lines, got {len(lines)}")
    for slot, ln in zip(tpl['slots'], lines):
        if ln.get('id') != slot['slot']:
            errs.append(f"line {ln.get('id')!r} does not match slot {slot['slot']!r}")
        for k in ('narration', 'line', 'caption'):
            if not str(ln.get(k) or '').strip():
                errs.append(f"{slot['slot']}: missing {k}")
        words = len(str(ln.get('caption') or '').replace('\n', ' ').split())
        if words > max(rules.get('max_caption_words', 4), 4) + 1:
            errs.append(f"{slot['slot']}: caption {words} words")
    story_like = {'beats': [{'id': l.get('id'), 'narration': l.get('narration')} for l in lines]}
    for c in check_numbers(story_like, {'claims': table.get('sources') or []}):
        if not c['pass']:
            errs.append(c['detail'])
    for k in ('hook', 'impact'):
        n = (table.get('numbers') or {}).get(k)
        if n is not None:
            claim = (table.get('sources') or [])[int(n.get('claim', 0))]
            if str(n['value']) not in claim.get('claim', ''):
                errs.append(f"numbers.{k}={n['value']} not in its claim: {claim.get('claim')!r}")
    return errs


def build_story(table, script, tpl=None):
    tpl = tpl or json.loads(TEMPLATE.read_text(encoding='utf-8'))
    errs = validate_script(tpl, table, script)
    if errs:
        raise SystemExit('script/table invalid:\n  ' + '\n  '.join(errs))
    lines = {l['id']: l for l in script['lines']}
    story = {'id': table['id'], 'playlist': table['playlist'], 'title': table['title'],
             'title_ko': table.get('title_ko') or table['title'],
             'total': tpl['defaults'].get('total', 45.0)}
    d = tpl['defaults']
    for k in ('builder', 'basemap', 'basemap_reason'):
        story[k] = d[k]
    story['cut'] = resolve(tpl['cut'], table)
    story['data'] = resolve(tpl['data'], table)
    story['reference'] = copy.deepcopy(tpl['reference'])
    beats = []
    for slot in tpl['slots']:
        ln = lines[slot['slot']]
        b = {'id': slot['slot'], 'role': slot['role'], 'shot_type': slot['shot_type'],
             'narration': ln['narration'], 'line': ln['line'], 'caption': ln['caption'],
             'focus': resolve(slot['focus'], table),
             'techniques': list(slot['techniques'])}
        mods = resolve(slot.get('modules') or [], table)
        if mods or slot['slot'] != 'hook_number':
            b['modules'] = mods
        if slot['slot'] == 'hook_number':
            b['modules'] = mods
        beats.append(b)
    story['beats'] = beats
    for k in ('basemap_src', 'basemap_merc_size', 'color_grade'):
        if k in d:
            story[k] = d[k]
    sources = {'slug': table['id'], 'playlist': table['playlist'],
               'claims': copy.deepcopy(table.get('sources') or [])}
    return story, sources


def script_md(table, story):
    out = [f"# {table['playlist']} — {table['title']}",
           f"**Slug:** `{table['id']}`", f"**Working title:** {table['title']}",
           f"**Playlist:** {table['playlist']}",
           '', 'Generated from the hidden_chokepoint series template. '
               'Narration comes from batched script writing; numbers are checked against sources.json.',
           '', '## Narration (English)', '']
    role = None
    for b in story['beats']:
        if b['role'] != role:
            if role is not None:
                out.append('')
            role = b['role']
            out.append(f"**{ROLE_HEAD.get(role, role.upper())}**")
        out.append(b['narration'])
    out += ['', '## Sources', '']
    for c in table.get('sources') or []:
        out.append(f"- {c['claim']} — {c['source']} {c.get('url', '')}".rstrip())
    return '\n'.join(out) + '\n'


def batch_prompts(tables, out):
    tpl = json.loads(TEMPLATE.read_text(encoding='utf-8'))
    with open(out, 'w', encoding='utf-8') as f:
        for p in tables:
            t = json.loads(Path(p).read_text(encoding='utf-8'))
            f.write(json.dumps({
                'id': t['id'],
                'task': ('Write one narration sentence, a short line and a ≤4-word caption '
                         'for each slot, in order. Use only numbers present in the sources. '
                         'The last line loops back to the hook.'),
                'slots': [{'slot': s['slot'], 'role': s['role'], 'shot_type': s['shot_type']}
                          for s in tpl['slots']],
                'facts': {k: t[k] for k in ('hub', 'approach', 'country_a', 'country_b', 'cut',
                                            'systems', 'numbers', 'detour') if k in t},
                'sources': t.get('sources') or [],
                'return_format': {'id': t['id'], 'lines': [
                    {'id': '<slot>', 'narration': '', 'line': '', 'caption': ''}]},
            }, ensure_ascii=False) + '\n')
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('table')
    b.add_argument('script')
    b.add_argument('--out', required=True)
    i = sub.add_parser('ingest')
    i.add_argument('table')
    i.add_argument('script')
    bt = sub.add_parser('batch')
    bt.add_argument('tables', nargs='+')
    bt.add_argument('--out', required=True)
    a = ap.parse_args(argv)
    if a.cmd == 'batch':
        print(batch_prompts(a.tables, a.out))
        return 0
    table = json.loads(Path(a.table).read_text(encoding='utf-8'))
    script = json.loads(Path(a.script).read_text(encoding='utf-8'))
    if a.cmd == 'ingest':
        errs = validate_script(json.loads(TEMPLATE.read_text(encoding='utf-8')), table, script)
        print('OK' if not errs else 'INVALID\n  ' + '\n  '.join(errs))
        return 0 if not errs else 1
    story, sources = build_story(table, script)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / 'story.json').write_text(json.dumps(story, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'sources.json').write_text(json.dumps(sources, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    (out / 'script.md').write_text(script_md(table, story), encoding='utf-8')
    print(f'built {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
