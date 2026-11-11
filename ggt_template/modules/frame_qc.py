"""Post-render / pre-render frame QC with rule-based self-correction.

Modelled on daily_info_reels/tools/rig3d/pipeline.py: every check carries an
optional `fix` rule; apply_rules() steps bounded params; repeated params or an
unchanged metric stop the loop and mark needs_human. No AI inside the loop.

Low-res previews (render_still at failed beat mids) iterate up to max_iter
times; make_episode then does one full encode.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from PIL import Image

from .core import W, H, ROOT


def extract_times(mp4, times, dest_dir):
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    out = {}
    mp4 = Path(mp4)
    if not mp4.is_file():
        return out
    for t in times:
        t = float(t)
        dest = dest_dir / f'frame_t{t:.2f}.jpg'
        if not dest.is_file():
            subprocess.run([
                'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
                '-ss', f'{t:.3f}', '-i', str(mp4),
                '-frames:v', '1', '-q:v', '2', str(dest),
            ], check=False)
        if dest.is_file():
            out[round(t, 2)] = Image.open(dest).convert('RGB')
    return out


def beat_times(plan):
    return [round((float(b['t0']) + float(b['t1'])) / 2.0, 2)
            for b in plan.get('beats') or []]


def beat_at(plan, t):
    t = float(t)
    for b in plan.get('beats') or []:
        if float(b['t0']) - 1e-6 <= t <= float(b['t1']) + 1e-6:
            return str(b.get('id') or '')
    return ''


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
    return kw


# ---------------------------------------------------------------------------
# Individual gates. Each returns a list of check dicts.
# ---------------------------------------------------------------------------

def check_btr_pairing(story):
    from .beats_the_reference import DEFAULT_MATCHED_REFS, _single_ref_frame
    out = []
    refs = dict(DEFAULT_MATCHED_REFS)
    refs.update(((story or {}).get('reference') or {}).get('shot_type_refs') or {})
    for key in ('cut', 'stamp'):
        rel = refs.get(key)
        name = Path(rel).name.lower() if rel else ''
        ok = bool(rel) and 'stamp' in name
        out.append(_check(
            name='btr_stamp', beat='', t=None,
            metric=0 if ok else 1, limit=0, pass_=None,
            detail=f"{key} ref {rel}",
            fix=None if ok else 'btr_stamp_ref'))
        out[-1]['pass'] = ok
        if not rel:
            out[-1]['detail'] = f'{key} has no matched ref'
    for key, rel in refs.items():
        if not rel:
            continue
        p = Path(rel)
        if not p.is_file():
            p = ROOT / rel
        if not p.is_file():
            continue
        try:
            im = Image.open(p).convert('RGB')
        except Exception:
            continue
        cropped = _single_ref_frame(im)
        wide = cropped.size[0] > cropped.size[1] * 2.2
        out.append(_check(
            name='btr_filmstrip', beat='', t=None,
            metric=cropped.size[0] / max(cropped.size[1], 1), limit=2.2,
            pass_=not wide,
            detail=f"{key} {rel} {cropped.size[0]}×{cropped.size[1]}",
            fix=None if not wide else 'btr_crop_filmstrip'))
        out[-1]['pass'] = not wide
    return out


def check_btr_strip_file(path):
    out = []
    p = Path(path) if path else None
    if not p or not p.is_file():
        return out
    im = Image.open(p).convert('RGB')
    w, h = im.size
    if w < 80 or h < 80:
        return out
    import numpy as np
    arr = np.asarray(im)
    row_lum = arr.mean(axis=(1, 2))
    dark = row_lum < 18
    cuts = [0]
    i = 0
    while i < h:
        if dark[i]:
            while i < h and dark[i]:
                i += 1
            if i < h:
                cuts.append(i)
        i += 1
    cuts.append(h)
    for a, b in ((a, b) for a, b in zip(cuts, cuts[1:]) if (b - a) > 80):
        row = arr[a:b]
        rh, rw = row.shape[:2]
        ref = row[:, rw // 2:]
        lum = ref.mean(axis=2)
        ys, xs = (lum > 28).nonzero()
        if len(ys) < 50:
            continue
        ch, cw = int(ys.max() - ys.min() + 1), int(xs.max() - xs.min() + 1)
        if cw > ch * 2.2 and ch < rh * 0.45:
            out.append(_check(
                name='btr_filmstrip', beat='', t=None,
                metric=cw / max(ch, 1), limit=2.2, pass_=False,
                detail=f"strip {p.name} row y={a}-{b} ref {cw}×{ch}",
                fix='btr_crop_filmstrip'))
            out[-1]['pass'] = False
            break
    return out


def _from_strings(findings, name, fix, plan):
    """Lift string findings into structured checks (first 8 of each name)."""
    t_re = re.compile(r't=([0-9.]+)s')
    out = []
    n = 0
    for f in findings or []:
        s = str(f)
        if s.startswith('INFO') or s.startswith('WARN'):
            continue
        m = t_re.search(s)
        t = float(m.group(1)) if m else None
        beat = ''
        for tok in s.split():
            # "HERO_HOLD yemen" / "CUT_LEAK three_systems"
            break
        parts = s.split()
        if len(parts) >= 2 and parts[0].isupper() or '_' in parts[0]:
            maybe = parts[1] if len(parts) > 1 else ''
            ids = {str(b.get('id') or '') for b in (plan.get('beats') or [])}
            if maybe in ids:
                beat = maybe
        if t is not None and not beat:
            beat = beat_at(plan, t)
        out.append(_check(
            name=name, beat=beat, t=t, metric=1, limit=0, pass_=False,
            detail=s, fix=fix))
        out[-1]['pass'] = False
        n += 1
        if n >= 8:
            break
    return out


def collect_checks(plan, story=None, mp4=None, frames=None, out_dir=None,
                   strip_path=None, pixel=True, labels=True):
    """Run every gate; return a list of structured checks."""
    from .layout import (
        check_caption_vs_labels, check_inset_vs_labels,
        check_collisions, check_pill_safe, check_duplicate_pills,
    )
    from .qc import (
        check_hero_hold, check_cut_lifetime, check_labels,
        check_overlay_lock, check_stray_polygons, check_no_plane,
        check_no_flag_card, check_camera,
    )
    from .reference_applied import check_loop_rhyme

    story = story or plan
    checks = []

    caps = check_caption_vs_labels(plan)
    checks += _from_strings(caps, 'caption_overlap', 'layout_nudge', plan)
    if not caps:
        checks.append(_check(name='caption_overlap', pass_=True, detail='ok'))
        checks[-1]['pass'] = True

    ins = check_inset_vs_labels(plan)
    checks += _from_strings(ins, 'inset_overlap', 'layout_nudge', plan)
    if not ins:
        checks.append(_check(name='inset_overlap', pass_=True, detail='ok'))
        checks[-1]['pass'] = True

    checks += _from_strings(check_collisions(plan), 'chrome_overlap', 'layout_nudge', plan)
    checks += _from_strings(check_pill_safe(plan), 'edge_clip', 'layout_nudge', plan)
    dups = check_duplicate_pills(plan)
    checks += _from_strings(dups, 'dup_toponym', 'label_dedupe', plan)
    if not dups:
        checks.append(_check(name='dup_toponym', pass_=True, detail='ok'))
        checks[-1]['pass'] = True

    if labels:
        lab, _ = check_labels(plan.get('cam_keys') or [], plan.get('holds') or set(),
                              plan.get('elements') or [], float(plan.get('total') or 0))
        lab = [f for f in lab if not str(f).startswith('INFO')]
        checks += _from_strings(
            [f for f in lab if str(f).startswith('OVERLAP') or 'LABEL_OVERLAP' in str(f)],
            'label_overlap', 'label_dedupe', plan)
        checks += _from_strings(
            [f for f in lab if 'EDGE' in str(f) or 'SAFE_AREA' in str(f) or 'PILL_CLIP' in str(f)],
            'edge_clip', 'layout_nudge', plan)
        checks += _from_strings(
            [f for f in lab if str(f).startswith('DWELL')],
            'label_dwell', None, plan)

    heroes = check_hero_hold(plan)
    checks += _from_strings(heroes, 'hero_hold', 'hero_hold_replan', plan)
    if not heroes:
        checks.append(_check(name='hero_hold', pass_=True, detail='ok'))
        checks[-1]['pass'] = True

    leaks = check_cut_lifetime(plan)
    checks += _from_strings(leaks, 'stamp_lifetime', 'cut_lifetime_clamp', plan)
    if not leaks:
        checks.append(_check(name='stamp_lifetime', pass_=True, detail='ok'))
        checks[-1]['pass'] = True

    locks = check_overlay_lock(
        plan.get('cam_keys') or [], plan.get('holds') or set(),
        plan.get('elements') or [], float(plan.get('total') or 0))
    checks += _from_strings(locks, 'geo_lock', None, plan)
    if not locks:
        checks.append(_check(name='geo_lock', pass_=True, detail='ok'))
        checks[-1]['pass'] = True

    checks += _from_strings(check_stray_polygons(plan.get('elements') or [],
                                                 float(plan.get('total') or 0)),
                            'stray_polygons', None, plan)
    checks += _from_strings(check_no_plane(plan.get('elements') or []),
                            'stray_polygons', None, plan)
    checks += _from_strings(check_no_flag_card(plan.get('elements') or []),
                            'stray_polygons', None, plan)

    rhyme = check_loop_rhyme(plan, story)
    if rhyme.get('ok'):
        checks.append(_check(name='loop_hd', pass_=True, detail=rhyme.get('note') or 'ok'))
        checks[-1]['pass'] = True
    else:
        for f in rhyme.get('findings') or ['LOOP_RHYME']:
            c = _check(name='loop_hd', beat='loop', t=None, metric=1, limit=0,
                       pass_=False, detail=str(f), fix='loop_rhyme_replan')
            c['pass'] = False
            checks.append(c)

    cam = check_camera(plan.get('cam_keys') or [], plan.get('holds') or set(),
                       plan.get('elements') or [], float(plan.get('total') or 0))
    jerk = [f for f in (cam.get('findings') or [])
            if not str(f).startswith('INFO') and not str(f).startswith('WARN')]
    checks += _from_strings(jerk, 'camera_jerk', 'cam_smooth_replan', plan)
    if not jerk:
        checks.append(_check(name='camera_jerk', pass_=True, detail='ok'))
        checks[-1]['pass'] = True

    checks += check_btr_pairing(story)
    if strip_path:
        checks += check_btr_strip_file(strip_path)

    if pixel:
        checks += _pixel_checks(plan, mp4, frames, out_dir)

    # normalize pass key (some helpers used pass_=)
    for c in checks:
        if 'pass_' in c:
            c['pass'] = bool(c.pop('pass_'))
    return checks


def _pixel_checks(plan, mp4, frames, out_dir):
    from .qc import (check_cut_lifetime_rendered, check_country_paint,
                     plate_streak_score, STREAK_PEAK_MAX, STREAK_RMS_MAX)
    out = []
    decoded = dict(frames or {})
    times = beat_times(plan)
    if mp4 and times:
        dest = Path(out_dir) / 'review_frames' if out_dir else Path('/tmp/ggt_frame_qc')
        decoded.update(extract_times(mp4, times, dest))
    try:
        from .core import MERC_SIZE, build_mercator, BM_EQ
        src = plan.get('basemap_src') or BM_EQ
        size = int(plan.get('basemap_merc_size') or 4096)
        token = MERC_SIZE.set(size)
        try:
            stem = Path(str(src)).stem
            merc = build_mercator(src=src, cache=f'/tmp/ggt_factory_merc_{size}_{stem}.jpg',
                                  size=size)
            leaks = check_cut_lifetime_rendered(
                plan, plan.get('cam_keys') or [], plan.get('holds') or set(),
                plan.get('elements') or [], merc)
            out += _from_strings(leaks, 'stamp_lifetime', 'cut_lifetime_clamp', plan)
            vis = check_country_paint(
                {'beats': plan.get('beats') or []},
                plan.get('cam_keys') or [], plan.get('holds') or set(),
                plan.get('elements') or [], merc)
            out += _from_strings(
                [f for f in vis if 'FLAG_CONTRAST' in str(f)],
                'flag_contrast', 'flag_alpha_bump', plan)
            out += _from_strings(
                [f for f in vis if 'COUNTRY_VIS' in str(f)],
                'country_visibility', 'hero_hold_replan', plan)
        finally:
            MERC_SIZE.reset(token)
    except Exception as exc:
        out.append(_check(name='pixel_render', pass_=False, detail=str(exc), fix=None))
        out[-1]['pass'] = False

    for b in plan.get('beats') or []:
        cap = (b.get('caption') or '').lower()
        if not any(k in cap for k in ('yemen', 'egypt', 'across', 'over 90')):
            continue
        t = round((float(b['t0']) + float(b['t1'])) / 2.0, 2)
        im = decoded.get(t)
        if im is None:
            continue
        sc = plate_streak_score(im)
        ok = sc['peak'] <= STREAK_PEAK_MAX and sc['rms'] <= STREAK_RMS_MAX
        c = _check(name='streaks', beat=str(b.get('id') or ''), t=t,
                   metric=max(sc['peak'], sc['rms']),
                   limit=max(STREAK_PEAK_MAX, STREAK_RMS_MAX),
                   pass_=ok,
                   detail=f"peak={sc['peak']:.1f} rms={sc['rms']:.2f}",
                   fix=None if ok else 'country_hd_widen')
        c['pass'] = ok
        out.append(c)
    return out


def preview_failed_beats(plan, beat_ids, dest_dir=None):
    """Low-res stand-in for a beat re-render: stills at each failed beat mid."""
    from .demo_render import render_still
    from .core import MERC_SIZE, build_mercator, BM_EQ
    dest_dir = Path(dest_dir or '/tmp/ggt_frame_qc/preview')
    dest_dir.mkdir(parents=True, exist_ok=True)
    ids = set(beat_ids or [])
    frames = {}
    src = plan.get('basemap_src') or BM_EQ
    size = min(int(plan.get('basemap_merc_size') or 4096), 4096)  # low-res preview
    token = MERC_SIZE.set(size)
    try:
        merc = build_mercator(src=src, cache=f'/tmp/ggt_factory_merc_{size}_{Path(str(src)).stem}.jpg',
                              size=size)
        for b in plan.get('beats') or []:
            if str(b.get('id') or '') not in ids:
                continue
            t = round((float(b['t0']) + float(b['t1'])) / 2.0, 2)
            fr, _ = render_still(plan.get('cam_keys') or [], plan.get('holds') or set(),
                                 plan.get('elements') or [], t, merc=merc)
            path = dest_dir / f'preview_{b.get("id")}_t{t:.2f}.jpg'
            fr.convert('RGB').save(path, quality=85)
            frames[t] = fr.convert('RGB')
    finally:
        MERC_SIZE.reset(token)
    return frames


# ---------------------------------------------------------------------------
# Fix rules — bounded param steps, exhausted when the value no longer changes.
# ---------------------------------------------------------------------------

def _rebuild_cam(plan):
    from .core import plan_glides
    beats = list(plan.get('beats') or [])
    total = float(plan.get('total') or (beats[-1]['t1'] if beats else 0))
    targets = []
    for b in beats:
        f = b.get('focus') or {}
        targets.append({
            't': float(b.get('_arrive_t', b['t0'])),
            'lon': float(f['lon']), 'lat': float(f['lat']),
            'hd': float(f['hd']),
            'dive_through': bool(b.get('dive_through') or f.get('dive_through')),
        })
    if not targets:
        return
    keys, holds = plan_glides(targets, total)
    plan['cam_keys'] = keys
    plan['holds'] = sorted(holds)


def _rule_layout_nudge(plan, story, params):
    from .layout import resolve_layout
    n = int(params.get('layout_passes', 0)) + 1
    if n > 3:
        return params.get('layout_passes'), params.get('layout_passes')
    resolve_layout(plan)
    params['layout_passes'] = n
    return n - 1, n


def _rule_hero_hold(plan, story, params):
    from .story import _pace_named_country_hops
    step = int(params.get('hero_steps', 0)) + 1
    if step > 4:
        return params.get('hero_steps'), params.get('hero_steps')
    _pace_named_country_hops(plan.get('beats') or [])
    _rebuild_cam(plan)
    params['hero_steps'] = step
    return step - 1, step


def _rule_cut_lifetime(plan, story, params):
    from .story import cut_event_until
    until = cut_event_until(plan.get('beats') or [], plan.get('cut_t'))
    old = plan.get('cut_until')
    if until is None or (old is not None and abs(float(old) - float(until)) < 1e-6):
        return old, old
    plan['cut_until'] = until
    for e in plan.get('elements') or []:
        if e.get('cut') and e['cut'].get('t') is not None:
            e['cut']['until'] = float(until)
        if e.get('kind') in ('factory_stamp', 'factory_explosion'):
            a = float(e.get('a') or 0)
            if a < float(until) - 0.05 and float(e.get('b') or 0) > float(until) + 0.05:
                e['b'] = float(until)
    return old, until


def _rule_loop_rhyme(plan, story, params):
    from .story import _rhyme_close_with_hook
    closes = [b for b in (plan.get('beats') or [])
              if b.get('role') == 'close' or b.get('shot_type') == 'close']
    old = (closes[-1].get('focus') or {}).get('hd') if closes else None
    _rhyme_close_with_hook(plan.get('beats') or [])
    _rebuild_cam(plan)
    new = (closes[-1].get('focus') or {}).get('hd') if closes else None
    return old, new


def _rule_flag_alpha(plan, story, params):
    old = params.get('flag_alpha')
    bumped = []
    for e in plan.get('elements') or []:
        if e.get('kind') not in ('factory_flagfill', 'factory_countryfill'):
            continue
        a = float(e.get('alpha') or e.get('opacity') or 0.78)
        nxt = min(0.95, a + 0.08)
        e['alpha'] = nxt
        if 'opacity' in e:
            e['opacity'] = nxt
        bumped.append(nxt)
    new = max(bumped) if bumped else old
    params['flag_alpha'] = new
    return old, new


def _rule_btr_stamp(plan, story, params):
    rel = 'QA/refs/ref4_stamp_t40.3.jpg'
    ref = (story or {}).setdefault('reference', {})
    refs = ref.setdefault('shot_type_refs', {})
    old = (refs.get('cut'), refs.get('stamp'))
    refs['cut'] = rel
    refs['stamp'] = rel
    params['btr_stamp'] = rel
    return old, (rel, rel)


def _rule_country_hd(plan, story, params):
    from .story import _beat_names_country
    old = params.get('country_hd_scale', 1.0)
    new = min(1.25, float(old) * 1.06)
    if abs(new - old) < 1e-6:
        return old, old
    for b in plan.get('beats') or []:
        if not _beat_names_country(b):
            continue
        f = b.setdefault('focus', {})
        if f.get('hd') is not None:
            f['hd'] = min(90.0, float(f['hd']) * 1.06)
    _rebuild_cam(plan)
    params['country_hd_scale'] = new
    return old, new


def _rule_cam_smooth(plan, story, params):
    n = int(params.get('cam_rebuilds', 0)) + 1
    if n > 3:
        return params.get('cam_rebuilds'), params.get('cam_rebuilds')
    _rebuild_cam(plan)
    params['cam_rebuilds'] = n
    return n - 1, n


RULES = {
    'layout_nudge': _rule_layout_nudge,
    'label_dedupe': _rule_layout_nudge,
    'hero_hold_replan': _rule_hero_hold,
    'cut_lifetime_clamp': _rule_cut_lifetime,
    'loop_rhyme_replan': _rule_loop_rhyme,
    'flag_alpha_bump': _rule_flag_alpha,
    'btr_stamp_ref': _rule_btr_stamp,
    'btr_crop_filmstrip': _rule_btr_stamp,  # pairing to a single stamp still
    'country_hd_widen': _rule_country_hd,
    'cam_smooth_replan': _rule_cam_smooth,
}


def apply_rules(plan, story, report, params=None):
    """Apply each distinct auto-fixable rule once. Returns (did, params).

    A rule whose value does not change is exhausted (skipped).
    """
    params = dict(params or {})
    did = []
    seen_rule = set()
    for c in report.get('checks') or []:
        if c.get('pass') or not c.get('fix'):
            continue
        rule = c['fix']
        if rule in seen_rule or rule not in RULES:
            continue
        seen_rule.add(rule)
        old, new = RULES[rule](plan, story, params)
        if new == old:
            continue
        did.append({'rule': rule, 'old': old, 'new': new,
                    'for': [x.get('name') for x in report.get('checks') or []
                            if not x.get('pass') and x.get('fix') == rule]})
    from .layout import resolve_layout
    if did:
        resolve_layout(plan)
    return did, params


def _metrics_key(report):
    fails = [(c.get('name'), c.get('beat'), round(float(c.get('metric') or 0), 4))
             for c in report.get('checks') or [] if not c.get('pass')]
    return json.dumps(sorted(fails), default=str)


def run_frame_qc(plan, story=None, mp4=None, frames=None, out_dir=None,
                 strip_path=None, pixel=True, labels=True):
    story = story or plan
    checks = collect_checks(plan, story, mp4=mp4, frames=frames,
                            out_dir=out_dir, strip_path=strip_path, pixel=pixel,
                            labels=labels)
    blocking = [c for c in checks if not c.get('pass')]
    findings = [c.get('detail') or c.get('name') for c in blocking]
    auto_fixable = sorted({c['fix'] for c in blocking if c.get('fix')})
    needs_human = sorted({c['name'] for c in blocking if not c.get('fix')})
    checklist = beat_chrome_checklist(plan, findings)
    report = {
        'ok': not blocking,
        'pass': not blocking,
        'checks': checks,
        'findings': findings,
        'blocking': findings,
        'n_block': len(blocking),
        'auto_fixable': auto_fixable,
        'needs_human': needs_human,
        'checklist': checklist,
        'mp4': str(mp4) if mp4 else None,
    }
    if out_dir:
        dest = Path(out_dir) / 'frame_qc.json'
        dest.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str) + '\n',
                        encoding='utf-8')
    return report


def beat_chrome_checklist(plan, findings):
    rows = []
    for b in plan.get('beats') or []:
        t0, t1 = float(b['t0']), float(b['t1'])
        mid = round((t0 + t1) / 2.0, 2)
        bid = str(b.get('id') or '')
        rel = [s for s in findings if bid in str(s) or f't={mid:.2f}s' in str(s)]
        items = [
            ('caption_clear', not any('CAPTION_LABEL' in x or 'caption_overlap' in x for x in rel)),
            ('inset_clear', not any('INSET_LABEL' in x or 'inset_overlap' in x for x in rel)),
            ('no_overlap', not any(str(x).startswith('OVERLAP') or 'CHROME_OVERLAP' in str(x) for x in rel)),
            ('no_clip', not any('PILL_CLIP' in x or 'EDGE' in x or 'SAFE_AREA' in x for x in rel)),
            ('hero_ok', not any('HERO_HOLD' in x or 'COUNTRY_VIS' in x for x in rel)),
            ('stamp_ok', not any('CUT_LEAK' in x or 'stamp_lifetime' in x for x in rel)),
        ]
        rows.append({'id': bid, 't': mid,
                     'checks': [{'name': n, 'ok': ok} for n, ok in items],
                     'findings': rel, 'ok': all(ok for _, ok in items)})
    return rows


def run_qc_loop(plan, story, out_dir=None, max_iter=3, mp4=None, pixel=False,
                 labels=True):
    """Self-correcting loop: QC → apply_rules → low-res beat preview, ≤ max_iter.

    `pixel=False` for the cheap pre-encode loop (plan gates only). After the
    full render, call run_frame_qc(..., pixel=True, mp4=...). Failed beats are
    still re-rendered as low-res stills so the next pass can see them.
    """
    out_dir = Path(out_dir) if out_dir else None
    params = {}
    seen_sigs = set()
    history = []
    last = None
    stop = None
    preview_frames = {}
    for it in range(max_iter):
        report = run_frame_qc(plan, story, mp4=mp4, frames=preview_frames or None,
                              out_dir=out_dir, pixel=pixel, labels=labels)
        last = report
        metric = _metrics_key(report)
        entry = {'iter': it, 'n_block': report['n_block'],
                 'auto_fixable': report['auto_fixable'],
                 'needs_human': report['needs_human'],
                 'metric': metric}
        if history and metric == history[-1].get('metric') and not report['ok']:
            stop = 'unchanged_metric'
            history.append(entry)
            break
        history.append(entry)
        if report['ok']:
            return {'ok': True, 'needs_human': [], 'exhausted': False,
                    'stop': None, 'iterations': history, 'report': report,
                    'fixes': [f for h in history for f in (h.get('fixes') or [])]}
        did, params = apply_rules(plan, story, report, params)
        history[-1]['fixes'] = did
        if not did:
            stop = 'no_applicable_rules'
            break
        sig = json.dumps([(d['rule'], str(d.get('new'))) for d in did], default=str)
        if sig in seen_sigs:
            stop = 'repeated_params'
            break
        seen_sigs.add(sig)
        failed_beats = sorted({c.get('beat') for c in report.get('checks') or []
                               if not c.get('pass') and c.get('beat')})
        if failed_beats:
            try:
                preview_frames = preview_failed_beats(
                    plan, failed_beats,
                    dest_dir=(out_dir / 'preview') if out_dir else None)
            except Exception as exc:
                history[-1]['preview_error'] = str(exc)
    else:
        stop = 'max_iter'
        report = last

    needs = list(report.get('needs_human') or [])
    if report.get('n_block'):
        # remaining auto-fixable issues after the loop also need a human
        if stop in ('repeated_params', 'unchanged_metric', 'max_iter', 'no_applicable_rules'):
            needs = sorted(set(needs) | {c['name'] for c in report.get('checks') or []
                                         if not c.get('pass')})
    result = {
        'ok': not report.get('n_block'),
        'needs_human': needs,
        'exhausted': bool(stop and report.get('n_block')),
        'stop': stop,
        'iterations': history,
        'report': report,
        'fixes': [f for h in history for f in (h.get('fixes') or [])],
    }
    if out_dir:
        (Path(out_dir) / 'qc_loop.json').write_text(
            json.dumps(result, indent=2, ensure_ascii=False, default=str) + '\n',
            encoding='utf-8')
    return result


# Back-compat alias used by the previous single-retry hook.
def apply_auto_adjust(plan, report):
    did, _ = apply_rules(plan, None, report, {})
    return plan if did else None


# Tokens the 81753dd by-eye pass must trip.
EXPECTED_81753DD = (
    'caption_overlap',
    'inset_overlap',
    'hero_hold',
    'stamp_lifetime',
    'loop_hd',
)
