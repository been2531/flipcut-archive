#!/usr/bin/env python3
"""Negative proof for the 2026-11-15 tier-1 gates (no MP4, no episode render).

    python3 QA/tier1_gates_proof.py

Each case builds a *defect* and asserts that the named gate fires. A gate that
never speaks is worse than no gate: this is the same approach as
`QA/hook_gates_proof.py` for the previous device set.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from modules.core import W, H, plan_glides  # noqa: E402
from modules import qc  # noqa: E402
from modules import refdevices as rd  # noqa: E402
from modules import extras  # noqa: E402
from modules.story import format_of, format_report  # noqa: E402


def _keys(total=10.0, lon=-77.6, lat=8.3, hd=8.0):
    return plan_glides([(0.0, lon, lat, hd)], total)


def _blocking(findings, allow_warn=False):
    """Findings that actually block (a gate's own INFO line is not a hit)."""
    out = []
    for f in findings or []:
        f = str(f)
        if f.startswith('INFO'):
            continue
        if f.startswith('WARN') and not allow_warn:
            continue
        out.append(f)
    return out


def build_cases():
    cases = []

    def add(name, needle, fn, allow_warn=False):
        cases.append((name, needle, fn, allow_warn))

    k, h = _keys()

    # --- HATCH_FILL --------------------------------------------------------
    def hatch(angle=45, spacing=20, width=3, col=(214, 118, 42), alpha=0.58):
        el = []
        rd.HatchedFill('Panama', 0.0, 10.0, col=col, spacing=spacing, width=width,
                       angle=angle, alpha=alpha, host=el)
        return qc.check_hatched_fills(k, h, el, 10.0)

    add('hatch angle 0 (stripe, not a hatch)', 'HATCH_FILL', lambda: hatch(angle=0))
    add('hatch spacing 4 px', 'HATCH_FILL', lambda: hatch(spacing=4))
    add('hatch line 9 px', 'HATCH_FILL', lambda: hatch(width=9))
    add('two countries, same colour', 'HATCH_FILL', lambda: (
        lambda el: qc.check_hatched_fills(k, h, el, 10.0))(
        [rd.HatchedFill('Panama', 0.0, 10.0, col=(214, 118, 42)),
         rd.HatchedFill('Colombia', 0.0, 10.0, col=(218, 122, 46))]))

    # --- COUNTUP_PICTO -----------------------------------------------------
    def picto(n=10, tick=0.9, icon='person'):
        el = []
        rd.CountUpPictogram(27, 0.0, 10.0, unit='%', n=n, icon=icon, tick=tick,
                            xy=(W * 0.35, H * 0.35), host=el)
        return qc.check_pictograms(k, h, el, 10.0)

    add('pictogram row of 5', 'COUNTUP_PICTO', lambda: picto(n=5))
    add('icon that is not in the library', 'COUNTUP_PICTO', lambda: picto(icon='unicorn'))
    # a static figure: the element is hand-edited to hold one value over 100 s
    def static_picto():
        el = []
        e = rd.CountUpPictogram(27, 0.0, 10.0, unit='%', xy=(W * 0.35, H * 0.35), host=el)
        e['tick'] = 1e6
        return qc.check_pictograms(k, h, el, 10.0)
    add('count-up that never counts', 'never counts', static_picto)

    # --- STRIKE_LABEL ------------------------------------------------------
    add('strike on a word that is not on screen', 'STRIKE_LABEL', lambda:
        qc.check_strikes([rd.StrikethroughLabel('Caspian Sea', 50.6, 41.9, 0.0, 10.0,
                                                strike_word='Ocean')], 10.0))
    add('strike in yellow (not the role red)', 'STRIKE_LABEL', lambda:
        qc.check_strikes([rd.StrikethroughLabel('Caspian Sea', 50.6, 41.9, 0.0, 10.0,
                                                strike_word='Sea',
                                                strike_col=rd.ACCENT_YELLOW)], 10.0))

    # --- MEASURE_ARROW -----------------------------------------------------
    add('measure label that disagrees with the coordinates', 'MEASURE_ARROW', lambda:
        qc.check_measures(k, h, [rd.MeasureArrow((-168.09, 65.60), (-169.66, 66.08),
                                                 0.0, 10.0, text='50 km')], 10.0))

    # --- RANK_BADGE --------------------------------------------------------
    add('rank 0', 'RANK_BADGE', lambda:
        qc.check_rank_badges(k, h, [rd.RankBadge(0, lon=-52.0, lat=-10.0, a=0.0, b=10.0)], 10.0))
    add('swaps 0.05 s apart', 'RANK_BADGE', lambda:
        qc.check_rank_badges(k, h, [rd.RankBadge(1, lon=-52.0, lat=-10.0, a=0.0, b=10.0,
                                                 swaps=[{'t': 3.0, 'rank': 5},
                                                        {'t': 3.05, 'rank': 4}])], 10.0))

    # --- EMPHASIS ----------------------------------------------------------
    add('emphasis at caption size', 'EMPHASIS', lambda:
        qc.check_emphasis(k, h, [rd.KineticEmphasis('NOT', 0.0, 10.0, fs=120,
                                                    xy=(W * 0.5, H * 0.3))], 10.0))
    add('emphasis in yellow on a prohibition beat', 'EMPHASIS', lambda:
        qc.check_emphasis(k, h, [rd.KineticEmphasis('NOT', 0.0, 10.0, fs=240, role='no',
                                                    col=rd.ACCENT_YELLOW,
                                                    xy=(W * 0.5, H * 0.3))], 10.0))
    add('emphasis on the caption band', 'EMPHASIS', lambda:
        qc.check_emphasis(k, h, [rd.KineticEmphasis('NOT', 0.0, 10.0, fs=240,
                                                    xy=(W * 0.5, H * 0.67))], 10.0))

    # --- HEX_INSET ---------------------------------------------------------
    add('hex border 4 px', 'HEX_INSET', lambda:
        qc.check_hex_insets([rd.HexInset('truman_loc_1945.jpg', 0.0, 10.0, frame=4)], 10.0))
    add('hex inset with a missing image', 'HEX_INSET', lambda:
        qc.check_hex_insets([rd.HexInset('no_such_photo.jpg', 0.0, 10.0)], 10.0))

    # --- LEADER_LABEL ------------------------------------------------------
    add('leader label sitting in the caption band', 'LEADER_LABEL', lambda:
        qc.check_leader_labels(k, h, [rd.LeaderLabel('Diomede', -168.79, 65.75, 0.0, 10.0,
                                                     dy=-40, fs=92)], 10.0))

    # --- HOOK_3S ----------------------------------------------------------
    def hook_no_caption():
        keys, holds = plan_glides([{'t': 0.0, 'lon': -77.6, 'lat': 8.3, 'hd': 8.0},
                                   {'t': 2.0, 'lon': -77.2, 'lat': 8.6, 'hd': 10.0}], 82.0,
                                  hook_k=1.0)
        return qc.check_hook_3s(keys, holds, [], 82.0,
                                plan={'format': '80s'})
    add('80 s cut with no caption at 0.0 s', 'HOOK_3S', hook_no_caption)

    def hook_one_move():
        keys, holds = plan_glides([(1.0, -77.6, 8.3, 8.0), (8.0, -77.6, 8.3, 8.0)], 82.0)
        el = [extras.KineticTrail('a caption', 0.0, 3.0, anchor=(W / 2, 1288), fs=80)]
        return qc.check_hook_3s(keys, holds, el, 82.0, plan={'format': '80s'})
    add('80 s cut with one camera move in 0–3 s', 'HOOK_3S', hook_one_move)

    def hook_no_device():
        keys, holds = plan_glides([{'t': 0.2, 'lon': -77.6, 'lat': 8.3, 'hd': 6.0},
                                   {'t': 1.0, 'lon': -77.3, 'lat': 8.6, 'hd': 7.0},
                                   {'t': 2.4, 'lon': -77.6, 'lat': 8.3, 'hd': 8.0}], 82.0,
                                  hook_k=1.0)
        el = [extras.KineticTrail('a caption', 0.0, 3.0, anchor=(W / 2, 1288), fs=80)]
        return qc.check_hook_3s(keys, holds, el, 82.0, plan={'format': '80s'})
    add('80 s cut with no off-map visual in 0–3 s', 'HOOK_3S', hook_no_device)

    # --- DURATION / PLATE_SWAPS / LOOP_RETURN ------------------------------
    def fmt(total, plates=3, declared='80s'):
        keys, holds = plan_glides([{'t': 0.0, 'lon': -77.6, 'lat': 8.3, 'hd': 8.0},
                                   {'t': total, 'lon': -77.6, 'lat': 8.3, 'hd': 8.0}], total,
                                  hook_k=1.0)
        el = [rd.PlateStyle('sepia', 10.0, 20.0), rd.PlateStyle('dark', 20.0, 30.0),
              rd.PlateStyle('blueprint', 30.0, 40.0)]
        el = el[:plates]
        plan = {'format': declared, 'format_report': format_report(total, format_of(total, declared))}
        return qc.check_channel_format(plan, el, keys, holds, total)
    add('120 s cut (over the 114 s ceiling)', 'DURATION', lambda: fmt(120.0))
    add('65 s cut declared as the 80 s format', 'DURATION',
        lambda: fmt(65.0, declared='80s'))
    add('46 s legacy cut (must NOT block)', 'NO_BLOCK', lambda: fmt(46.0, declared=None))
    add('82 s cut with one plate', 'PLATE_SWAPS', lambda: fmt(82.0, plates=1))
    def fmt_far(total=82.0):
        keys, holds = plan_glides([{'t': 0.0, 'lon': -77.6, 'lat': 8.3, 'hd': 8.0},
                                   {'t': total * 0.5, 'lon': -77.6, 'lat': 8.3, 'hd': 8.0},
                                   {'t': total, 'lon': -60.0, 'lat': 20.0, 'hd': 30.0}],
                                  total, hook_k=1.0)
        plan = {'format': '80s', 'format_report': format_report(total, format_of(total, '80s'))}
        return qc.check_channel_format(plan, [rd.PlateStyle('sepia', 10.0, 20.0)],
                                       keys, holds, total)
    add('82 s cut whose last 10 s is somewhere else', 'LOOP_RETURN', fmt_far)

    # --- TRANSITION --------------------------------------------------------
    def trans(tr):
        keys, holds = plan_glides([(0.0, -77.6, 8.3, 8.0), (20.0, -77.0, 9.0, 8.0),
                                   (40.0, -70.0, 12.0, 9.0)], 60.0, hook_k=1.0)
        beats = [{'id': 'a', 't0': 0.0, 'role': 'hook', 'transition': 'glide'},
                 {'id': 'b', 't0': 20.0, 'role': 'build', 'transition': 'glide'},
                 {'id': 'c', 't0': 40.0, 'role': 'twist', 'transition': tr}]
        return qc.check_transitions({'beats': beats}, keys, holds, [], 60.0)
    add('twist arriving on a long smooth glide (WARN by design)', 'TRANSITION',
        lambda: trans('glide'), allow_warn=True)

    return cases


def main():
    rows = []
    ok = 0
    for name, needle, fn, allow_warn in build_cases():
        try:
            findings = fn() or []
        except Exception as exc:                     # a gate that crashes is a fail
            rows.append(dict(case=name, ok=False, note=f'raised {exc!r}'))
            continue
        if needle == 'NO_BLOCK':
            good = not _blocking(findings)
            rows.append(dict(case=name, ok=good, gate='(legacy cut stays legal)',
                             fired=[] if good else _blocking(findings)[:1]))
            ok += 1 if good else 0
            continue
        hit = [f for f in _blocking(findings, allow_warn) if needle in f]
        good = bool(hit)
        ok += 1 if good else 0
        rows.append(dict(case=name, ok=good, gate=needle, fired=hit[:1]))
    out = ROOT / 'QA' / 'tier1_gates_proof.json'
    out.write_text(json.dumps(dict(passed=ok, total=len(rows), rows=rows), indent=2,
                              ensure_ascii=False))
    for r in rows:
        mark = 'PASS' if r['ok'] else 'FAIL'
        print(f"{mark}  {r['case']}")
        if r.get('fired'):
            print(f"      → {r['fired'][0][:150]}")
        elif r.get('note'):
            print(f"      → {r['note']}")
    print(f"\n{ok}/{len(rows)}  →  {out}")
    return 0 if ok == len(rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
