"""REFERENCE_APPLIED gate.

An episode declares, per shot in story.json, which HARVEST_TRACE techniques
fit that shot. The gate requires 100% of those declared rows to hold in the
compiled plan and in rendered stills (positions, sizes, colours, timing)
within the module's proof tolerance. Every other harvestable row must be
marked not_applicable with a one-line content reason so the user can check
the choices. Forbidden (X) rows are always not applicable.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image, ImageDraw

from .core import (ROOT, W, H, WHITE, text_sprite, paste, pose_at,
                   GLIDE_ROLL_MAX_DEG, collect_reacts)

TRACE = ROOT / 'HARVEST_TRACE.md'
PROOF = ROOT / 'QA' / 'harvest_proof'
POS_TOL_PX = 50          # caption/label position (~2.6% of H)
FS_CAPTION = (72, 88)    # ref4 caption size
NODE_D = (90, 130)
STAMP_D = (160, 200)
CUT_FS_MIN = 60
PULL_MIN = 1.8
HOOK_RATIO = (1.35, 1.95)
HOOK_WINDOW = (0.0, 4.0)  # the hook move lands by ~3 s (HOOK_3S), never past 4 s
POST_LAND = (0.20, 0.80)
WHITE_RGB = (255, 255, 255)


def parse_harvest_trace(path=None):
    path = Path(path or TRACE)
    text = path.read_text(encoding='utf-8')
    harvestable, forbidden = [], []
    section = None
    row_re = re.compile(
        r'^\|\s*([0-9A-Z]+(?:-\d+[a-z]?)?)\s*\|\s*([^|]+?)\s*\|'
    )
    for raw in text.splitlines():
        if raw.startswith('## Harvestable techniques'):
            section = 'h'
            continue
        if raw.startswith('## Observed but not harvested'):
            section = 'x'
            continue
        if raw.startswith('## ') and section:
            if raw.startswith('## Harvestable') or raw.startswith('## Observed'):
                pass
            else:
                if section == 'x' or raw.startswith('## API'):
                    section = None
        if section is None or not raw.startswith('|'):
            continue
        m = row_re.match(raw)
        if not m:
            continue
        rid, title = m.group(1).strip(), m.group(2).strip()
        if rid in ('#', '---') or title.lower() == 'technique':
            continue
        rec = {'id': rid, 'title': title, 'forbidden': section == 'x'}
        (forbidden if section == 'x' else harvestable).append(rec)
    return harvestable, forbidden


def _els(plan):
    return list(plan.get('elements') or [])


def _net(plan):
    for e in _els(plan):
        if e.get('kind') == 'factory_network' or e.get('nodes'):
            return e
    return None


def _of(plan, kind):
    return [e for e in _els(plan) if e.get('kind') == kind]


def _ok(ok, note, measured=None):
    return {'ok': bool(ok), 'note': note, 'measured': measured or {}}


def _caption_band_y(img):
    """Return (centroid_y, ymin, ymax) of the white caption band, or None."""
    if img is None:
        return None
    import numpy as np
    arr = np.asarray(img.convert('RGB'))
    y0, y1 = 1180, 1520
    band = arr[y0:y1]
    lum = band.mean(axis=2)
    sat = band.max(axis=2) - band.min(axis=2)
    mask = (lum > 180) & (sat < 50)
    if float(mask.mean()) < 0.002:
        return None
    rows = mask.any(axis=1)
    ys = np.where(rows)[0] + y0
    if len(ys) == 0:
        return None
    w = mask.mean(axis=1)[rows]
    cy = float(np.average(ys, weights=w))
    return int(round(cy)), int(ys.min()), int(ys.max())


def _corner_mean(img):
    if img is None:
        return None
    import numpy as np
    a = np.asarray(img.convert('RGB'))
    p = 12
    corners = [a[:p, :p], a[:p, -p:], a[-p:, :p], a[-p:, -p:]]
    return float(sum(c.mean() for c in corners) / 4.0)


def check_row(rid, ctx):
    plan, timings, stills = ctx['plan'], ctx.get('timings') or {}, ctx.get('stills') or {}
    keys, holds = plan.get('cam_keys') or [], set(plan.get('holds') or [])
    net = _net(plan)
    caps = _of(plan, 'factory_kinetic')
    stamps = _of(plan, 'factory_stamp')
    blasts = _of(plan, 'factory_explosion')
    mid_still = None
    if stills:
        mid_still = stills[sorted(stills)[len(stills) // 2]]

    if rid == '1':
        rots = []
        if keys and len(keys) >= 2:
            t0, t1 = float(keys[0][0]), float(keys[1][0])
            for i in range(5):
                t = t0 + (t1 - t0) * (i + 1) / 6.0
                pose = pose_at(t, keys, holds, [])
                rots.append(abs(float(pose[3])))
        mx = max(rots) if rots else 0.0
        corner = _corner_mean(mid_still)
        ok = mx <= GLIDE_ROLL_MAX_DEG + 0.15
        # hold or glide roll is applied by pose_at; cap is the hard fail
        note = f'max |roll| {mx:.2f}° (cap {GLIDE_ROLL_MAX_DEG}°)'
        if corner is not None:
            note += f'; corner mean {corner:.1f}'
            ok = ok and corner > 8.0
        return _ok(ok, note, {'max_abs_roll_deg': mx, 'corner_mean': corner})

    if rid == '3':
        ok = bool(net) and bool(net.get('mute')) and bool(net.get('rings'))
        return _ok(ok, f"mute={bool(net and net.get('mute'))} rings={len((net or {}).get('rings') or [])}")

    if rid == '7':
        cut_beats = [b for b in plan.get('beats') or [] if (b.get('shot_type') == 'cut' or b.get('id') == 'cut')]
        t0 = float(cut_beats[0]['t0']) if cut_beats else None
        if not stamps or t0 is None:
            return _ok(False, 'need a stamp timed after the cut beat lands')
        delta = float(stamps[0]['a']) - t0
        ok = POST_LAND[0] - 1e-6 <= delta <= POST_LAND[1] + 1e-6
        return _ok(ok, f'stamp starts {delta:.2f}s after cut-beat land (want {POST_LAND[0]:.2f}–{POST_LAND[1]:.2f})',
                   {'post_land_s': delta})

    if rid == '8':
        reacts = (net or {}).get('cam_reacts') or []
        ok = bool(net and net.get('cut', {}).get('t') is not None and reacts)
        return _ok(ok, f'cut_t={None if not net else (net.get("cut") or {}).get("t")} reacts={len(reacts)}')

    if rid == '10':
        nd = int((net or {}).get('node_d') or 0)
        cut_t = float(((net or {}).get('cut') or {}).get('t') or 0)
        hold = float(plan.get('total') or 0) - cut_t
        ok = bool(net) and NODE_D[0] <= nd <= NODE_D[1] and hold + 1e-6 >= 1.2
        return _ok(ok, f'node_d={nd} (want {NODE_D[0]}–{NODE_D[1]}), cut hold {hold:.2f}s',
                   {'node_d': nd, 'cut_hold_s': hold})

    if rid == '11':
        links = list((net or {}).get('links') or [])
        ids = [f"{lk.get('a')}-{lk.get('b')}" for lk in links]
        blob = ' '.join(ids).lower()
        ok = ('cape_town' in blob or 'cape-town' in blob) and ('jeddah' in blob or 'suez' in blob)
        return _ok(ok, f'links include Red Sea corridor and Africa bypass ({len(links)} edges)')

    if rid == '14':
        d = int(stamps[0].get('d') or 0) if stamps else 0
        ok = bool(stamps) and STAMP_D[0] <= d <= STAMP_D[1]
        return _ok(ok, f'stamp d={d} (want {STAMP_D[0]}–{STAMP_D[1]})', {'stamp_d': d})

    if rid == '18':
        geos = []
        for k in keys:
            if not geos or abs(k[3] - geos[-1]) > 1.0:
                geos.append(float(k[3]))
        # First close may pull out ≥ 1.8×; a later loop-payoff may zoom back
        # to the hook. Score the largest zoom-out, not the last hop.
        pulls = [(geos[i + 1] / geos[i]) for i in range(len(geos) - 1) if geos[i] > 1]
        pull = max(pulls) if pulls else 0.0
        last = keys[-1][0] if keys else 0
        prev = keys[-2][0] if len(keys) >= 2 else 0
        dur = last - prev
        ok = pull + 1e-6 >= PULL_MIN
        return _ok(ok, f'close hd ratio {pull:.2f} (need ≥ {PULL_MIN}), last hop {dur:.2f}s',
                   {'pull_ratio': pull, 'last_hop_s': dur})

    if rid == 'A':
        ok = bool(net and net.get('orthogonal'))
        note = f'orthogonal={bool(net and net.get("orthogonal"))}'
        if stills and net:
            import numpy as np
            im = mid_still
            if im is not None:
                arr = np.asarray(im.convert('RGB'))
                # orange vs teal corridor ink (two-colour draw)
                orange = ((arr[:, :, 0] > 160) & (arr[:, :, 1] > 80) & (arr[:, :, 2] < 90)).mean()
                teal = ((arr[:, :, 2] > arr[:, :, 0] + 15) & (arr[:, :, 1] > 60)).mean()
                note += f'; orange_frac={orange:.4f} teal_frac={teal:.4f}'
                ok = ok and (orange > 0.0004 or teal > 0.0004)
        return _ok(ok, note)

    if rid == 'B':
        ok = bool(blasts)
        return _ok(ok, f'explosion elements={len(blasts)}')

    if rid == 'I':
        trav = (net or {}).get('traveler')
        draw = float((net or {}).get('draw_dur') or 0)
        ok = bool(net and trav == 'pulse' and draw > 0)
        return _ok(ok, f"traveler={trav} draw_dur={draw}")

    if rid == 'J':
        ys = [float((e.get('anchor') or (0, 0))[1]) for e in caps]
        fss = [int(e.get('fs') or 0) for e in caps]
        cols = [tuple(e.get('col') or ()) for e in caps]
        y_ok = ys and all(abs(y - 1288) <= 1 for y in ys)
        fs_ok = fss and all(FS_CAPTION[0] <= f <= FS_CAPTION[1] for f in fss)
        col_ok = cols and all(c == WHITE_RGB for c in cols)
        measured = None
        for t, im in stills.items():
            measured = _caption_band_y(im)
            if measured is not None:
                break
        if measured is None:
            still_ok = True
            measured_y = None
        else:
            cy, ymin, ymax = measured
            measured_y = cy
            # two-line captions sit around the 1288 anchor; the block must cover it
            still_ok = (ymin - 8) <= 1288 <= (ymax + 8)
        ok = y_ok and fs_ok and col_ok and still_ok and bool(caps)
        return _ok(ok,
                   f'{len(caps)} captions fs={fss[:1]} y={ys[:1]} col={cols[:1]} still_y={measured_y}',
                   {'caption_y': ys, 'fs': fss, 'still_caption_y': measured_y,
                    'still_caption_span': list(measured) if measured else None})

    if rid == 'GGT-1':
        from .story import named_countries
        fills = _of(plan, 'factory_flagfill') + _of(plan, 'factory_countryfill')
        countries = named_countries(plan.get('beats') or [])
        blob = ' '.join(str(e.get('country') or '') for e in fills).lower()
        missing = [c for c in countries if c.lower() not in blob]
        n = len((net or {}).get('rings') or [])
        ok = (not missing and (fills or not countries)) or (not countries and n > 0)
        return _ok(ok, f'flag/country fills={len(fills)} named={countries} missing={missing} net_rings={n}')

    if rid == 'GGT-2':
        links = list((net or {}).get('links') or [])
        with_path = sum(1 for lk in links if lk.get('path'))
        ok = bool(net and net.get('sea_only')) and with_path == len(links) and links
        return _ok(ok, f'sea_only={bool(net and net.get("sea_only"))} paths={with_path}/{len(links)}')

    if rid == 'GGT-5':
        from .story import named_countries
        fs = int((net or {}).get('cut_label_size') or 0)
        col = tuple((net or {}).get('cut_label_col') or ())
        stroke = int((net or {}).get('cut_label_stroke') or 0)
        cut_ok = (not net) or (fs >= CUT_FS_MIN and col == WHITE_RGB and stroke >= 6)
        labs = _of(plan, 'factory_maplabel')
        blob = ' '.join(str(e.get('text') or '') for e in labs).lower()
        countries = named_countries(plan.get('beats') or [])
        missing = [c for c in countries if c.lower() not in blob]
        ok = cut_ok and not missing
        return _ok(ok, f'cut label fs={fs} col={col} stroke={stroke}; maplabels={ [e.get("text") for e in labs] } missing={missing}',
                   {'cut_label_size': fs, 'cut_label_col': col, 'cut_label_stroke': stroke,
                    'maplabels': [e.get('text') for e in labs]})

    if rid == 'EXIST-1':
        cam = ctx.get('cam') or {}
        findings = [f for f in (cam.get('findings') or []) if 'GLIDE' in f]
        return _ok(not findings and plan.get('glide_ok', True),
                   f'glide_ok={plan.get("glide_ok")} findings={findings}')

    if rid == 'EXIST-2':
        cam = ctx.get('cam') or {}
        findings = [f for f in (cam.get('findings') or [])
                    if any(k in f for k in ('CAM_SMOOTH', 'PAN', 'ZOOM', 'CAM_JITTER'))]
        return _ok(not findings, f'camera findings={findings or "none"}')

    if rid == 'EXIST-3':
        n = len(holds)
        return _ok(n >= 1, f'{n} true hold(s) (HOLD_DRIFT, no orbit)')

    if rid == 'EXIST-6':
        # House rules for on-screen place names. The row used to read only the
        # network element's labels, so a map episode that names places with a
        # leader label or a geo-locked wordmark read as "no labels at all".
        labs = [str(x) for x in ((net or {}).get('labels') or []) if str(x).strip()]
        for e in _els(plan):
            kind = e.get('kind')
            if kind == 'factory_wordmark':
                labs += [str(r.get('text') or '').strip() for r in (e.get('rows') or [])
                         if str(r.get('text') or '').strip()]
            elif kind in ('factory_leaderlabel', 'factory_countrylabel'):
                txt = str(e.get('text') or '').strip()
                if txt:
                    labs.append(txt)
        words = [len(lab.split()) for lab in labs]
        one_figure = all(len(re.findall(r'\d+', lab)) <= 1 for lab in labs)
        groups = 0
        for b in plan.get('beats') or []:
            t0, t1 = float(b.get('t0') or 0), float(b.get('t1') or 0)
            n = 0
            for e in _els(plan):
                kind = e.get('kind')
                t = None
                if kind == 'factory_wordmark':
                    t = float(e.get('a') or 0)
                elif kind in ('factory_leaderlabel', 'factory_countrylabel'):
                    t = float(e.get('a') or 0)
                if t is not None and t0 - 1e-6 <= t <= t1 + 1e-6:
                    n += 1
            groups = max(groups, n)
        # The house rule is "at most three names on screen at once", not three
        # names in the whole episode.
        ok = bool(labs) and groups <= 3 and one_figure and all(w <= 3 for w in words)
        return _ok(ok, f'authored map labels={labs} words={words} per-beat={groups} '
                       f'need 1–3 names on screen at once, ≤ 3 words each')

    if rid == 'EXIST-7':
        roles = {b.get('role') for b in plan.get('beats') or []}
        need = {'hook', 'build', 'twist', 'close'}
        ok = need <= roles and len(_els(plan)) > 0
        return _ok(ok, f'roles={sorted(roles)} elements={len(_els(plan))}')

    if rid == 'EXIST-8':
        # The hook move is the authored opening device (refdevices.opening_hook):
        # a short chain of keys — extreme close, pull out, drift, land — inside
        # the first ~3 s that ends on a hold. Reading keys[0]→keys[1] scored one
        # hop of that chain (~1.1x) instead of the span of the whole move, so a
        # legal 1.4x pull-out read as a failure. This row scores the span; the
        # per-second rate cap that keeps the ease peak legal is EXIST-2.
        hook_end = HOOK_WINDOW[1]
        for h in sorted(float(x) for x in (plan.get('holds') or [])):
            if HOOK_WINDOW[0] < h <= HOOK_WINDOW[1]:
                hook_end = h
                break
        win = [k for k in keys if float(k[0]) <= hook_end + 1e-6]
        if len(win) < 2:
            return _ok(False, f'{len(win)} camera key(s) inside the {hook_end:.2f}s hook window')
        hds = [float(k[3]) for k in win]
        ratio = max(hds) / max(min(hds), 1e-6)
        landed = round(float(win[-1][0]), 4) in holds
        ok = HOOK_RATIO[0] <= ratio <= HOOK_RATIO[1] and landed
        return _ok(ok, f'hook span {ratio:.2f}x over {len(win)} keys in 0–{hook_end:.2f}s '
                       f'(target {HOOK_RATIO[0]}–{HOOK_RATIO[1]}), lands on a hold={landed}',
                   {'hook_ratio': ratio, 'hook_keys': len(win), 'hook_window_s': hook_end})

    if rid == 'EXIST-9':
        ok = bool(net and net.get('mute'))
        return _ok(ok, f'network mute={bool(net and net.get("mute"))}')

    if rid == 'REF1-1':
        ok = bool(net and net.get('mute') and net.get('rings'))
        return _ok(ok, 'surroundings muted so the Red Sea corridor reads')

    if rid == 'REF1-2':
        # Any chrome the episode pins to lon/lat counts: a cut/stamp label, but
        # also the leader labels and wordmarks a plate episode uses instead of
        # a network cut. Only looking at stamps and captions read a plan whose
        # four labels are all geo-anchored as "nothing floats" failing.
        geo_els = [e for e in _els(plan) if e.get('lon') is not None
                   and e.get('lat') is not None 
                   and e.get('kind') in ('factory_stamp', 'factory_kinetic',
                                         'factory_leaderlabel', 'factory_wordmark',
                                         'factory_maplabel', 'factory_marker')]
        geo = bool(geo_els)
        if net and (net.get('cut') or {}).get('id'):
            geo = True
        names = [str(e.get('text') or e.get('kind')) for e in geo_els][:5]
        return _ok(geo, f'{len(geo_els)} geo-anchored label(s) {names}' if geo
                   else 'no geo-anchored cut/stamp/label',
                   {'geo_labels': len(geo_els)})

    if rid == '2':
        ok = any(bool(b.get('dive_through') or (b.get('focus') or {}).get('dive_through'))
                 for b in plan.get('beats') or [])
        return _ok(ok, f'dive_through on a beat/focus={ok}')

    if rid == '4':
        rings = _of(plan, 'factory_rings')
        return _ok(bool(rings), f'target rings={len(rings)}')

    if rid == '5':
        tints = [e for e in _els(plan) if e.get('style') == 'tint' or e.get('kind') in
                 ('factory_flagfill', 'factory_countryfill')]
        return _ok(bool(tints), f'tints/fills={len(tints)}')

    if rid == '6':
        ok = any(e.get('style') in ('front', 'steamroll') or 'steam' in str(e.get('kind') or '')
                 for e in _els(plan))
        return _ok(ok, f'front/steamroll present={ok}')

    if rid == '9':
        flows = [e for e in _els(plan) if 'flow' in str(e.get('kind') or '')]
        ok = any(e.get('highlight_at') or e.get('year_at') for e in flows)
        return _ok(ok, f'sequential flow keys on {len(flows)} flow element(s)')

    if rid == '12':
        arrows = _of(plan, 'factory_arrow')
        return _ok(bool(arrows), f'curved arrows={len(arrows)}')

    if rid == '13':
        grids = _of(plan, 'factory_count')
        ok = any(int(e.get('n') or 0) >= 12 for e in grids)
        return _ok(ok, f'count grids={len(grids)} n={[e.get("n") for e in grids]}')

    if rid == '15':
        tls = [e for e in _els(plan) if 'timeline' in str(e.get('kind') or '')]
        return _ok(bool(tls), f'timeline elements={len(tls)}')

    if rid == '16':
        medals = _of(plan, 'factory_medallion')
        return _ok(len(medals) >= 1, f'medallions={len(medals)}')

    if rid == '17':
        mids = [e for e in _of(plan, 'factory_kinetic')
                if float((e.get('anchor') or (0, 1288))[1]) < 1100]
        return _ok(bool(mids), f'mid-frame kinetics={len(mids)}')

    if rid == '19':
        cals = _of(plan, 'factory_caliper')
        return _ok(bool(cals), f'calipers={len(cals)}')

    if rid == '20':
        ok = any(e.get('_ship_on') or e.get('kind') == 'factory_prop' for e in _els(plan))
        return _ok(ok, f'library prop/ship present={ok}')

    if rid == 'C':
        pins = _of(plan, 'factory_flagpin')
        return _ok(bool(pins), f'flag pins={len(pins)}')

    if rid == 'D':
        signs = _of(plan, 'factory_roadsign')
        return _ok(bool(signs), f'road signs={len(signs)}')

    if rid == 'E':
        drops = _of(plan, 'factory_shapedrop')
        return _ok(bool(drops), f'shape drops={len(drops)}')

    if rid == 'F':
        insets = _of(plan, 'factory_inset')
        return _ok(bool(insets), f'insets={len(insets)} titles={[e.get("title") for e in insets]}')

    if rid == 'G':
        from .story import spoken_figures
        pills = _of(plan, 'factory_statpills')
        slams = _of(plan, 'factory_countup')
        figs = spoken_figures(plan.get('beats') or [])
        blob = ' '.join(str(it) for e in pills for it in (e.get('items') or []))
        for e in slams:
            blob += f" {int(e.get('value') or 0)}{e.get('suffix') or ''}"
        missing = [f for f in figs if f not in blob.replace(' ', '')]
        ok = bool(pills or slams) and not missing
        return _ok(ok, f'stat pills={len(pills)} countups={len(slams)} figures={figs} missing={missing} items={blob}')

    if rid == 'H':
        hatches = _of(plan, 'factory_hatch')
        return _ok(bool(hatches), f'hatch zones={len(hatches)}')

    if rid == 'GGT-2b':
        grades = _of(plan, 'factory_grade')
        return _ok(bool(grades), f'color grades={len(grades)}')

    if rid == 'GGT-2c':
        clouds = _of(plan, 'factory_clouds')
        return _ok(bool(clouds), f'cloud vignettes={len(clouds)}')

    if rid in ('GGT-3', 'GGT-4'):
        mers = _of(plan, 'factory_meridian')
        return _ok(bool(mers), f'meridians={len(mers)}')

    if rid == 'GGT-6':
        tints = [e for e in _els(plan) if e.get('style') == 'tint']
        return _ok(len(tints) >= 2, f'faction tints={len(tints)}')

    if rid == 'EXIST-4':
        flows = [e for e in _els(plan) if 'flow' in str(e.get('kind') or '')]
        return _ok(bool(flows), f'flow elements={len(flows)}')

    if rid == 'EXIST-5':
        heats = [e for e in _els(plan) if 'heat' in str(e.get('kind') or '')]
        return _ok(bool(heats), f'heatmap elements={len(heats)}')

    if rid in ('REF3-1', 'REF2-1'):
        medals = _of(plan, 'factory_medallion')
        return _ok(bool(medals), f'medallions={len(medals)}')

    return _ok(False, f'no checker for declared technique {rid}')


# Basemap grade vs a same-kind satellite ref. A visible grey-mute / crushed
# ocean plate must fail even if every harvest row measures as applied.
_OCEAN_L_MIN = 14.0
_OCEAN_TOL = dict(L=24.0, a=16.0, b=16.0, sat=0.28)
_LAND_TOL = dict(L=45.0, a=22.0, b=22.0, sat=0.35)
_MAP_SHOT_TYPES = ('hook', 'corridor', 'cut', 'detour', 'close')
_SKIP_SHOT_TYPES = ('caption', 'stamp')


def _rgb_to_lab(rgb):
    import numpy as np
    rgb = np.asarray(rgb, dtype=np.float64) / 255.0
    def inv(c):
        return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = inv(rgb[..., 0]), inv(rgb[..., 1]), inv(rgb[..., 2])
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
    xn, yn, zn = 0.95047, 1.0, 1.08883
    def f(t):
        d = 6.0 / 29.0
        return np.where(t > d ** 3, np.cbrt(t), t / (3 * d * d) + 4.0 / 29.0)
    fx, fy, fz = f(x / xn), f(y / yn), f(z / zn)
    return np.stack([116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)], -1)


def _hsv_sat(rgb):
    import numpy as np
    rgb = np.asarray(rgb, dtype=np.float64)
    mx = rgb.max(-1)
    mn = rgb.min(-1)
    return np.where(mx <= 1e-6, 0.0, (mx - mn) / np.maximum(mx, 1e-6))


def measure_plate(img):
    """Mean Lab / saturation of ocean and land, excluding overlays and captions."""
    import numpy as np
    if img is None:
        return None
    arr = np.asarray(img.convert('RGB'))
    h, w = arr.shape[:2]
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    ocean = (b > r + 15) & (b > g + 5) & (r < 90) & (b > 70) & (g < 170)
    ocean &= ~((g > 170) & (b > 170) & (r < 140))  # cyan cables
    # caption band
    y0, y1 = min(h, 1180), min(h, 1520)
    ocean[y0:y1, :] = False
    white = (arr.max(-1) > 180) & ((arr.max(-1) - arr.min(-1)) < 50)
    ocean &= ~white
    land = (~ocean) & (arr.max(-1) > 40) & (arr.min(-1) < 230) & ~white
    land[y0:y1, :] = False
    # drop stamp/pin reds from land so they don't skew Sahara stats
    land &= ~((r > 160) & (r > g + 40) & (r > b + 40))

    def pack(mask):
        pix = arr[mask]
        if len(pix) < 400:
            return None
        lab = _rgb_to_lab(pix.reshape(-1, 1, 3))[:, 0, :]
        sat = _hsv_sat(pix)
        y = 0.2126 * pix[:, 0] + 0.7152 * pix[:, 1] + 0.0722 * pix[:, 2]
        return {
            'n': int(len(pix)),
            'L': round(float(lab[:, 0].mean()), 2),
            'a': round(float(lab[:, 1].mean()), 2),
            'b': round(float(lab[:, 2].mean()), 2),
            'sat': round(float(sat.mean()), 4),
            'contrast': round(float(y.std()), 2),
            'rgb': [round(float(x), 1) for x in pix.mean(0)],
        }

    y_all = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    return {
        'ocean': pack(ocean),
        'land': pack(land),
        'contrast': round(float(y_all.std()), 2),
    }


def _stats_ok(ours, ref, tols, floor_L=None):
    if not ours or not ref:
        return False, 'missing ocean/land mask'
    notes = []
    ok = True
    for key, lim in tols.items():
        if key == 'sat':
            delta = abs(ours['sat'] - ref['sat'])
            if delta > lim + 1e-9:
                ok = False
                notes.append(f"sat Δ{delta:.3f}>{lim}")
        else:
            delta = abs(ours[key] - ref[key])
            if delta > lim + 1e-9:
                ok = False
                notes.append(f"{key} Δ{delta:.1f}>{lim}")
    if floor_L is not None and ours.get('L', 0) < floor_L:
        ok = False
        notes.append(f"L {ours['L']:.1f}<{floor_L} (crushed/grey ocean)")
    return ok, ('; '.join(notes) if notes else 'within tolerance')


def _source_px_at(hd, lat, eq_w, eq_h, merc, lon=None):
    import math
    hd = float(hd)
    lat = float(lat)
    if hd <= 1e-6:
        return {'limiting': 0.0}
    cos = max(0.08, math.cos(math.radians(lat)))
    lon_span = (W * hd / H) / cos
    src_w = lon_span * (eq_w / 360.0)
    src_h = hd * (eq_h / 180.0)
    ratio_w = src_w / W
    ratio_h = src_h / H
    merc_h = hd * (merc / 360.0) / cos
    merc_ratio_h = merc_h / H
    plate = None
    if lon is not None:
        # A regional plate serves this camera; measure against its own pixels
        # instead of the 4096 world mercator, or a sharp Inchon frame fails.
        try:
            from .basemap_region import plate_for_view
            got = plate_for_view(float(lon), lat, hd)
        except Exception:                                        # noqa: BLE001
            got = None
        if got:
            name, ppd_lat, world_px = got
            plate = name
            plate_h = hd * ppd_lat
            plate_w = lon_span * (world_px / 360.0)
            pr = min(plate_w / W, plate_h / H)
            if pr > max(ratio_w, ratio_h, merc_ratio_h):
                return {
                    'hd': hd,
                    'lat': lat,
                    'plate': plate,
                    'source_px': [round(plate_w, 1), round(plate_h, 1)],
                    'output_px': [W, H],
                    'source_per_output': {
                        'w': round(plate_w / W, 3),
                        'h': round(plate_h / H, 3),
                        'min': round(pr, 3),
                    },
                    'merc_sample_per_output_h': round(merc_ratio_h, 3),
                    'limiting': round(pr, 3),
                }
    return {
        'hd': hd,
        'lat': lat,
        'plate': plate,
        'source_px': [round(src_w, 1), round(src_h, 1)],
        'output_px': [W, H],
        'source_per_output': {
            'w': round(ratio_w, 3),
            'h': round(ratio_h, 3),
            'min': round(min(ratio_w, ratio_h), 3),
        },
        'merc_sample_per_output_h': round(merc_ratio_h, 3),
        'limiting': round(min(ratio_w, ratio_h, merc_ratio_h), 3),
    }


def source_px_per_shot(story, plan, sample_hz=30):
    """True source pixels vs 1080×1920, at authored foci AND every frame."""
    src = plan.get('basemap_src') or ''
    merc = int(plan.get('basemap_merc_size') or 4096)
    eq_w, eq_h = 24000, 12000
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        if src and Path(src).is_file():
            with Image.open(src) as im:
                eq_w, eq_h = im.size
    except Exception:
        pass
    rows = []
    seen = set()
    for b in story.get('beats') or []:
        f = b.get('focus') or {}
        key = (b.get('id'), f.get('hd'), f.get('lat'))
        if key in seen:
            continue
        seen.add(key)
        hd = float(f.get('hd') or 0)
        lat = float(f.get('lat') or 0)
        if hd <= 0:
            continue
        rec = _source_px_at(hd, lat, eq_w, eq_h, merc, lon=f.get('lon'))
        rec.update({'id': b.get('id'), 'shot_type': b.get('shot_type')})
        rows.append(rec)

    frame_min = None
    worst = None
    keys = plan.get('cam_keys') or []
    holds = plan.get('holds') or []
    total = float(plan.get('total') or 0)
    if keys and total > 0:
        reacts = collect_reacts(plan.get('elements'))
        n = int(round(total * sample_hz))
        for i in range(n + 1):
            t = i / float(sample_hz)
            if t > total + 1e-9:
                break
            lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
            rec = _source_px_at(hd, lat, eq_w, eq_h, merc, lon=lon)
            lim = rec['limiting']
            if frame_min is None or lim < frame_min:
                frame_min = lim
                worst = {'t': round(t, 3), **rec}

    ok = True if frame_min is None else frame_min >= 1.0 - 1e-6
    return {
        'source': src,
        'source_px': [eq_w, eq_h],
        'merc_size': merc,
        'shots': rows,
        'frame_min': worst,
        'frame_min_limiting': frame_min,
        'ok': ok,
        'sampled_hz': sample_hz,
    }


def needed_merc_size(plan, min_ratio=1.15):
    """Raise mercator width so every frame (incl. zooms) stays >= min_ratio.

    Returns the new size, or None if the authored size already qualifies or
    there is no high-res plate. Never exceeds the equirectangular source width.
    """
    import math
    src = plan.get('basemap_src') or ''
    current = int(plan.get('basemap_merc_size') or 4096)
    if not src:
        return None
    eq_w = 24000
    try:
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        if Path(src).is_file():
            with Image.open(src) as im:
                eq_w = im.size[0]
    except Exception:
        pass
    keys = plan.get('cam_keys') or []
    holds = plan.get('holds') or []
    total = float(plan.get('total') or 0)
    if not keys or total <= 0:
        return None
    reacts = collect_reacts(plan.get('elements'))
    need = float(current)
    hz = 30
    n = int(round(total * hz))
    for i in range(n + 1):
        t = i / float(hz)
        if t > total + 1e-9:
            break
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        if hd <= 1e-6:
            continue
        cos = max(0.08, math.cos(math.radians(lat)))
        req = min_ratio * H * 360.0 * cos / hd
        if req > need:
            need = req
    need_i = int(math.ceil(need / 256.0) * 256)
    need_i = min(need_i, int(eq_w))
    if need_i > current:
        return need_i
    return None


def evaluate_basemap_grade(plan, story, stills):
    ref_rel = (plan.get('basemap_ref')
               or ((story.get('reference') or {}).get('basemap_ref'))
               or 'QA/harvest_proof/network_ours_t4.0.jpg')
    ref_path = Path(ref_rel)
    if not ref_path.is_absolute():
        ref_path = ROOT / ref_rel
    # A factory-plate episode paints its own map look (sand / blueprint / sepia /
    # dark) as flat fills over the Natural Earth coastline instead of showing a
    # satellite plate. These sub-checks are photograph checks — sampled ocean and
    # land colour against a reference still, and source pixels per output pixel
    # of the satellite mercator — so no photograph exists to measure here. The
    # plate look itself is measured by PLATE_STYLE in `qc.check_clip`.
    plate_styles = sorted({str(e.get('style') or '') for e in _els(plan)
                           if e.get('kind') == 'factory_plate' and e.get('style')})
    if plate_styles:
        names = ', '.join(plate_styles)
        return {
            'ok': True,
            'skipped': 'authored plate',
            'plate_styles': plate_styles,
            'ref': str(ref_path),
            'note': ('not applicable: the episode draws factory plates '
                     f'({names}), so there is no photographic basemap to grade '
                     'against a reference still; plate tone is measured by '
                     'PLATE_STYLE'),
            'comparisons': [],
            'findings': [],
        }
    if not ref_path.is_file():
        return {
            'ok': False,
            'note': f'missing same-kind basemap ref {ref_path}',
            'ref': str(ref_path),
        }
    ref_img = Image.open(ref_path).convert('RGB')
    ref_stats = measure_plate(ref_img)
    # one still per map shot type (first beat of that type)
    our_by_type = {}
    for b in story.get('beats') or []:
        st = b.get('shot_type')
        if not st or st in _SKIP_SHOT_TYPES or st in our_by_type:
            continue
        if st not in _MAP_SHOT_TYPES:
            continue
        mid = round((float(b['t0']) + float(b['t1'])) / 2.0, 2)
        im = (stills or {}).get(mid)
        if im is None and stills:
            # nearest still
            im = stills[min(stills, key=lambda t: abs(float(t) - mid))]
        our_by_type[st] = (b.get('id'), im)

    comparisons = []
    findings = []
    all_ok = True
    for st, (bid, im) in our_by_type.items():
        ours = measure_plate(im)
        ocean_ok, ocean_note = _stats_ok(
            (ours or {}).get('ocean'), (ref_stats or {}).get('ocean'),
            _OCEAN_TOL, floor_L=_OCEAN_L_MIN)
        land_ok, land_note = _stats_ok(
            (ours or {}).get('land'), (ref_stats or {}).get('land'),
            _LAND_TOL)
        ok = bool(ocean_ok and land_ok)
        if not ok:
            all_ok = False
            findings.append(
                f'BASEMAP_GRADE {st}/{bid}: ocean {ocean_note}; land {land_note}'
            )
        comparisons.append({
            'shot_type': st,
            'beat': bid,
            'ok': ok,
            'ours': ours,
            'ocean_note': ocean_note,
            'land_note': land_note,
        })
    reso = source_px_per_shot(story, plan)
    if not reso.get('ok', True):
        all_ok = False
        worst = reso.get('frame_min') or {}
        findings.append(
            f"BASEMAP_RES frame_min {reso.get('frame_min_limiting')} "
            f"< 1.0 src-px/out-px at t={worst.get('t')}s "
            f"hd={worst.get('hd')} lat={worst.get('lat')}"
        )

    return {
        'ok': all_ok and bool(comparisons),
        'skipped': None,
        'ref': str(ref_path),
        'ref_cite': 'network_ours_t4.0.jpg (full-colour satellite corridor; no world mute)',
        'corridor_emphasis': (
            'none — same-kind ref network_ours_t4.0.jpg keeps full-colour '
            'satellite worldwide, so this episode does not mute surroundings'
        ),
        'ref_stats': ref_stats,
        'comparisons': comparisons,
        'findings': findings,
        'resolution': reso,
    }


def check_toponyms(plan, story):
    """Every narrated place (country, sea, city) has an on-map marker or label."""
    from .story import narrated_places
    beats = story.get('beats') or plan.get('beats') or []
    places = narrated_places(beats)
    labs = _of(plan, 'factory_maplabel')
    fills = _of(plan, 'factory_flagfill') + _of(plan, 'factory_countryfill')
    net = _net(plan)
    net_labs = [str(x).lower().replace('_', ' ') for x in list((net or {}).get('labels') or [])]
    cut_id = str(((net or {}).get('cut') or {}).get('id') or '').lower().replace('_', ' ')
    blob = ' '.join(str(e.get('text') or e.get('country') or '') for e in labs + fills).lower()
    missing = []
    for p in places:
        name = p['name']
        nl = name.lower()
        if nl in blob or nl in net_labs or nl == cut_id:
            continue
        # 'Cape' matches a 'Cape Town' label
        if any(nl in str(e.get('text') or '').lower() for e in labs):
            continue
        missing.append(name)
    return {
        'ok': not missing,
        'places': [p['name'] for p in places],
        'findings': [f'PLACE_MARK {m} is spoken but has no on-map marker/label' for m in missing],
        'note': 'ok' if not missing else 'missing ' + ', '.join(missing),
    }


def check_loop_payoff(plan, story):
    """Opening number (first spoken figure) returns as a graphic on a close beat."""
    from .story import spoken_figures
    figs = spoken_figures(story.get('beats') or plan.get('beats') or [])
    if not figs:
        return {'ok': True, 'note': 'no spoken figures', 'findings': []}
    lead = figs[0]
    total = float(plan.get('total') or 0)
    close_t = None
    for b in plan.get('beats') or []:
        if b.get('role') == 'close' or b.get('shot_type') == 'close':
            close_t = float(b.get('t0') or 0) if close_t is None else close_t
    if close_t is None:
        close_t = max(0.0, total * 0.8)
    slams = _of(plan, 'factory_countup') + _of(plan, 'factory_statpills')
    found = False
    for e in slams:
        if float(e.get('b') or 0) < close_t:
            continue
        blob = f"{int(e.get('value') or 0)}{e.get('suffix') or ''}"
        blob += ' '.join(str(it) for it in (e.get('items') or []))
        if lead.replace(' ', '') in blob.replace(' ', ''):
            found = True
    return {
        'ok': found,
        'findings': [] if found else [f'LOOP_PAYOFF opening figure {lead} does not return on the close'],
        'note': 'ok' if found else f'{lead} missing on close',
    }



def check_loop_rhyme(plan, story):
    """Last close beat returns near the hook camera (hd and lon/lat)."""
    beats = list(story.get('beats') or plan.get('beats') or [])
    if not beats:
        return {'ok': True, 'note': 'no beats', 'findings': []}
    hook = next((b for b in beats
                 if b.get('role') == 'hook' or b.get('shot_type') == 'hook'), beats[0])
    closes = [b for b in beats
              if b.get('role') == 'close' or b.get('shot_type') == 'close']
    if not closes:
        return {'ok': True, 'note': 'no close beat', 'findings': []}
    last = closes[-1]
    if last is closes[0]:
        mods = last.get('modules') or []
        has_cu = any((m.get('engine') == 'countup' or m.get('action') == 'countup')
                     for m in mods)
        if not has_cu:
            return {'ok': True, 'note': 'single close without payoff slam', 'findings': []}
    hf, lf = hook.get('focus') or {}, last.get('focus') or {}
    try:
        dhd = abs(float(lf['hd']) - float(hf['hd'])) / max(float(hf['hd']), 1.0)
        dist = ((float(lf['lon']) - float(hf['lon'])) ** 2
                + (float(lf['lat']) - float(hf['lat'])) ** 2) ** 0.5
    except (KeyError, TypeError, ValueError):
        return {'ok': False, 'findings': ['LOOP_RHYME hook/close focus missing'], 'note': 'missing focus'}
    ok = dhd <= 0.05 and dist <= 8.0
    return {
        'ok': ok,
        'findings': [] if ok else [
            f"LOOP_RHYME last close hd={lf.get('hd')} @ "
            f"({lf.get('lon')},{lf.get('lat')}) vs hook hd={hf.get('hd')} @ "
            f"({hf.get('lon')},{hf.get('lat')}) (need hd within 5% and ≤8°)"
        ],
        'note': 'ok' if ok else f'dhd={dhd:.2f} dist={dist:.1f}°',
    }


def check_first_word(timings):
    """First spoken word by 0.20 s (playbook R1)."""
    timings = timings or {}
    spans = list(timings.get('spans') or timings.get('sentences') or [])
    if not spans:
        return {'ok': True, 'note': 'no timings to check', 'findings': []}
    t0 = float(spans[0].get('a') or spans[0].get('t0') or spans[0].get('start') or 0)
    ok = t0 <= 0.20 + 1e-6
    return {
        'ok': ok,
        'findings': [] if ok else [f'FIRST_WORD_FAST first word at {t0:.2f}s > 0.20s'],
        'note': f'first word at {t0:.2f}s',
    }


def check_title_keywords(story):
    """Title carries the searchable place and key number. Does not rewrite the title."""
    title = str((story or {}).get('title') or '').lower()
    if not title:
        return {'ok': True, 'note': 'no title', 'findings': []}
    need = []
    blob = ' '.join(
        ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line'))
        for b in (story or {}).get('beats') or []
    ).lower()
    if 'red sea' in blob:
        need.append('red sea')
    if '90' in blob or 'ninety' in blob:
        need.append('90')
    missing = [k for k in need if k not in title]
    return {
        'ok': not missing,
        'findings': [] if not missing else [f'TITLE_KEYWORDS missing {missing} from title'],
        'note': 'ok' if not missing else f'missing {missing}',
    }


def check_named_country_pack(plan, story):
    """FAIL if a named country lacks outline + flag-or-tint + on-map label."""
    from .story import named_countries
    beats = story.get('beats') or plan.get('beats') or []
    countries = named_countries(beats)
    fills = _of(plan, 'factory_flagfill') + _of(plan, 'factory_countryfill')
    labs = _of(plan, 'factory_maplabel')
    fill_blob = ' '.join(str(e.get('country') or '') for e in fills).lower()
    lab_blob = ' '.join(str(e.get('text') or '') for e in labs).lower()
    missing = []
    for c in countries:
        cl = c.lower()
        if cl not in fill_blob:
            missing.append(f'{c}: no flag/tint fill')
        if cl not in lab_blob:
            missing.append(f'{c}: no on-map label')
    ok = not missing
    return {
        'ok': ok,
        'countries': countries,
        'fills': [e.get('country') for e in fills],
        'labels': [e.get('text') for e in labs],
        'findings': [f'NAMED_COUNTRY_PACK {m}' for m in missing],
        'note': 'ok' if ok else '; '.join(missing),
    }


def parse_na_map(raw):
    """`reference.not_applicable` as {row id: reason}.

    Accepts a mapping (row id → reason) or a list of ``"key: reason"`` strings.
    Rows from episodes/ carry the list form, which used to crash `dict(...)`.
    Family keys ("portraits", "network", …) are kept as written; `evaluate`
    reports any key that is not a HARVEST_TRACE row id instead of dropping it,
    so a coarse family note cannot silently stand in for a row-level reason.
    """
    if not raw:
        return {}
    if isinstance(raw, dict):
        return {str(k).strip(): str(v or '').strip() for k, v in raw.items()}
    out = {}
    for entry in raw:
        s = str(entry or '').strip()
        if not s:
            continue
        key, sep, reason = s.partition(':')
        key, reason = key.strip(), reason.strip()
        out[key or s] = reason or s
    return out


def evaluate(plan, story, timings=None, stills=None, cam=None):
    harvestable, forbidden = parse_harvest_trace()
    declared = []
    per_shot = []
    for b in story.get('beats') or plan.get('beats') or []:
        techs = [str(t) for t in (b.get('techniques') or [])]
        per_shot.append({'id': b.get('id'), 'shot_type': b.get('shot_type'),
                         'techniques': techs, 'line': b.get('line') or b.get('caption')})
        for t in techs:
            if t not in declared:
                declared.append(t)
    na_map = parse_na_map((story.get('reference') or {}).get('not_applicable'))
    ctx = dict(plan=plan, timings=timings, stills=stills or {}, cam=cam or {})
    rows = []
    findings = []
    from .story import named_countries, spoken_figures
    countries = named_countries(story.get('beats') or plan.get('beats') or [])
    figures = spoken_figures(story.get('beats') or plan.get('beats') or [])
    blocked_na = {}
    if countries:
        blocked_na['GGT-1'] = f'named country {countries} requires outline + flag-or-tint (cannot N/A GGT-1)'
        blocked_na['GGT-5'] = f'named country {countries} requires on-map labels (cannot N/A GGT-5)'
    if figures:
        blocked_na['G'] = f'spoken figures {figures} require stat cards (cannot N/A G)'

    h_ids = {r['id'] for r in harvestable}
    # Episodes under episodes/ carry no per-beat `techniques`; for those the plan
    # itself is the declaration, so a row counts as applied only when its own
    # checker measures it there. Every other row still needs a row-level reason.
    measured_mode = not declared
    for key in na_map:
        if key not in h_ids:
            findings.append(
                f'reference.not_applicable names {key!r}, which is not a HARVEST_TRACE row id '
                f'(give the row id, not a technique family)')
    def _na_row(rid, rec, reason, note=None):
        reason = str(reason or '').strip()
        if rid in blocked_na:
            findings.append(blocked_na[rid])
            return dict(id=rid, title=rec['title'], status='not_applicable',
                        ok=False, reason=reason, note=blocked_na[rid])
        if not reason:
            findings.append(f'{rid} N/A needs a content justification (got {reason!r})')
            return dict(id=rid, title=rec['title'], status='not_applicable',
                        ok=False, reason=reason, note='N/A justification too short')
        row = dict(id=rid, title=rec['title'], status='not_applicable', ok=True, reason=reason)
        if note:
            row['note'] = note
        return row

    for rec in harvestable:
        rid = rec['id']
        if measured_mode:
            chk = check_row(rid, ctx)
            if chk['ok']:
                if rid in na_map:
                    findings.append(f'{rid} measures in the plan but is listed not_applicable')
                rows.append(dict(id=rid, title=rec['title'], status='applied', ok=True,
                                 note=chk['note'], measured=chk.get('measured') or {},
                                 measured_in='plan'))
            elif rid in na_map:
                rows.append(_na_row(rid, rec, na_map[rid], note=chk['note']))
            else:
                findings.append(
                    f'{rid} ({rec["title"].split("—")[0].strip()}) is neither measured in the '
                    f'plan nor given a not_applicable reason: {chk["note"]}')
                rows.append(dict(id=rid, title=rec['title'], status='undeclared', ok=False,
                                 note=chk['note']))
            continue
        if rid in declared and rid in na_map:
            findings.append(f'{rid} is both declared applied and not_applicable')
        if rid in declared:
            chk = check_row(rid, ctx)
            row = dict(id=rid, title=rec['title'], status='applied',
                       ok=chk['ok'], note=chk['note'], measured=chk.get('measured') or {})
            if not chk['ok']:
                findings.append(f'{rid} {rec["title"].split("—")[0].strip()}: {chk["note"]}')
            rows.append(row)
        elif rid in na_map:
            rows.append(_na_row(rid, rec, na_map[rid]))
        else:
            findings.append(f'{rid} ({rec["title"].split("—")[0].strip()}) is not declared applied or not_applicable')
            rows.append(dict(id=rid, title=rec['title'], status='undeclared', ok=False,
                             note='declare this row on a shot or give a not-applicable reason'))

    extra = [d for d in declared if d not in h_ids]
    for d in extra:
        findings.append(f'{d} is declared on a shot but is not a HARVEST_TRACE harvestable row')

    pack = check_named_country_pack(plan, story)
    if not pack.get('ok'):
        findings.extend(pack.get('findings') or [pack.get('note') or 'named-country pack failed'])
    report_pack = pack
    topo = check_toponyms(plan, story)
    if not topo.get('ok'):
        findings.extend(topo.get('findings') or [topo.get('note') or 'toponym markers missing'])
    loop = check_loop_payoff(plan, story)
    if not loop.get('ok'):
        findings.extend(loop.get('findings') or [loop.get('note') or 'loop payoff missing'])
    rhyme = check_loop_rhyme(plan, story)
    if not rhyme.get('ok'):
        findings.extend(rhyme.get('findings') or [rhyme.get('note') or 'loop rhyme missing'])
    fw = check_first_word(timings)
    if not fw.get('ok'):
        findings.extend(fw.get('findings') or [fw.get('note')])
    tk = check_title_keywords(story)
    if not tk.get('ok'):
        findings.extend(tk.get('findings') or [tk.get('note')])

    for rec in forbidden:
        rows.append(dict(id=rec['id'], title=rec['title'], status='not_applicable',
                         ok=True, reason=f'Forbidden / not harvested: {rec["title"].split("—")[0].strip()}.'))

    applied_rows = [r for r in rows if r.get('status') == 'applied']
    applicable = len(applied_rows)
    applied_ok = sum(1 for r in applied_rows if r.get('ok'))
    grade = evaluate_basemap_grade(plan, story, stills)
    if not grade.get('ok'):
        findings.extend(grade.get('findings') or [grade.get('note') or 'basemap grade failed'])

    report = {
        'ok': not findings and applicable > 0 and applied_ok == applicable,
        'applied': applied_ok,
        'applicable': applicable,
        'pct': round(100.0 * applied_ok / applicable, 1) if applicable else 0.0,
        'na': sum(1 for r in rows if r.get('status') == 'not_applicable'),
        'findings': findings,
        'rows': rows,
        'per_shot': per_shot,
        'declared': declared,
        'basemap_grade': grade,
        'named_country_pack': report_pack,
        'toponyms': topo,
        'loop_payoff': loop,
        'loop_rhyme': rhyme,
        'first_word': fw,
        'title_keywords': tk,
    }
    return report


def write_report(report, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return path


def compose_proof_sheet(report, our_by_type, story, dest):
    """Side-by-side: our frame | reference proof frame, one row per shot type used."""
    refs = dict(((story.get('reference') or {}).get('shot_type_refs')) or {})
    types = []
    for b in story.get('beats') or []:
        st = b.get('shot_type')
        if st and st not in types:
            types.append(st)
    if 'caption' not in types:
        types.append('caption')
    tw, th = 270, 480
    pad, top, text_w = 16, 72, 420
    n = max(1, len(types))
    sheet = Image.new('RGB', (pad + tw + pad + tw + pad + text_w + pad,
                              top + n * (th + 12) + pad), (12, 14, 18))
    title = text_sprite(
        f"REFERENCE_APPLIED  {report['applied']}/{report['applicable']} applied",
        28, WHITE, stroke=4)
    paste(sheet.convert('RGBA'), title, sheet.width / 2, 28, 1, 1)
    # paste works on RGBA; redraw on RGB via a working RGBA canvas
    canvas = sheet.convert('RGBA')
    paste(canvas, title, canvas.width / 2, 28, 1, 1)
    d = ImageDraw.Draw(canvas)
    for i, st in enumerate(types):
        y = top + i * (th + 12)
        ours = our_by_type.get(st)
        if ours is not None:
            canvas.paste(ours.convert('RGB').resize((tw, th), Image.Resampling.LANCZOS), (pad, y))
        else:
            d.rectangle([pad, y, pad + tw, y + th], fill=(30, 32, 38, 255))
        ref_rel = refs.get(st, '')
        ref_path = ROOT / ref_rel if ref_rel else None
        if ref_path and ref_path.is_file():
            ref = Image.open(ref_path).convert('RGB')
            canvas.paste(ref.resize((tw, th), Image.Resampling.LANCZOS), (pad + tw + pad, y))
        else:
            d.rectangle([pad + tw + pad, y, pad + 2 * tw + pad, y + th], fill=(30, 32, 38, 255))
        x = pad + 2 * tw + 2 * pad
        paste(canvas, text_sprite(st, 28, WHITE, stroke=4), x + 8, y + 24, 0, 1)
        paste(canvas, text_sprite('ours', 18, (180, 188, 198), stroke=3), pad + 8, y + 18, 0, 1)
        paste(canvas, text_sprite('ref', 18, (180, 188, 198), stroke=3),
              pad + tw + pad + 8, y + 18, 0, 1)
        # techniques on this shot type
        techs = []
        for row in report.get('per_shot') or []:
            if row.get('shot_type') == st:
                for t in row.get('techniques') or []:
                    if t not in techs:
                        techs.append(t)
        line = ', '.join(techs) or ('caption band (J)' if st == 'caption' else '')
        paste(canvas, text_sprite(line[:48], 18, (210, 214, 220), stroke=3), x + 8, y + 64, 0, 1)
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert('RGB').save(dest, quality=92)
    return dest
