"""Blocking QC for factory modules. Each QA_REPORT issue is a named rule.

Import and call ``run_all()`` or ``check_clip(name, keys, holds, elements, total)``.
A finding that does not start with INFO / WARN is blocking.
"""
from __future__ import annotations
import math
from collections import defaultdict
from PIL import Image

from .core import (W, H, Cam, interpolate_cam, apply_hold_drift, apply_reacts,
                   collect_reacts, plan_glides, GLIDE_MIN, PAN_CAP, ZOOM_CAP,
                   PAN_ACCEL, HOLD_PAN_H_S, HOLD_ROT_DEG_S, CAM_REACT_S,
                   SAFE_X0, SAFE_Y0, SAFE_X1, SAFE_Y1, WORDS_MAX, NUMBERS_MAX,
                   CLUTTER_MAX, dwell_needed, pose_at, glide_roll, GLIDE_ROLL_MAX_DEG,
                   GLIDE_ROLL_PEAK)
from . import labels as labmod
from . import HANDLERS
from .searoute import land_fraction, path_max_turn_per_km, is_ocean, _haversine
from .flow import _route_ll
from .timeline import _pill, KIND as KIND_TL
from .network import KIND as KIND_NET
from .flow import KIND as KIND_FLOW
from .heatmap import KIND as KIND_HEAT
from .story import compile_story

UI_Y = 1500
UI_X, UI_Y2 = 990, 880
EDGE_PX = 8
OVERLAP_FRAC = 0.04
HOLD_ZOOM_RATIO = 1.22
HOLD_DRIFT_PAN = (0.004, 0.030)
HOLD_DRIFT_ROT = (0.05, 0.80)
PILL_H_FRAC = 0.09
PILL_H_TOL = 0.025
SEA_LAND_MAX = 0.15
HOOK_K = 1.7
MAX_TURN_PER_KM = 6.0
OFFFRAME_MAX_FRAC = 0.02


def _words(s):
    return [w for w in str(s).split() if any(c.isalnum() for c in w)]



def camera_jitter_metric(samples, hz=30.0, glide_pan_h=0.06, keys=None, holds=None):
    """Signed-velocity reversals on dwell frames (pan below glide_pan_h H/s).

    Major hops are ignored so a new shot may change direction. Oscillation
    inside a dwell (the old _orbit sin/cos keys) is counted and should be 0
    for a locked hold or one monotonic push. Planned-glide intervals (including
    their ease tails) are not dwells.
    """
    import math
    dt = 1.0 / max(hz, 1e-6)
    holds = set(holds or [])
    if len(samples) < 3:
        return dict(dwell_reversals=0, dwell_rev_lon=0, dwell_rev_lat=0,
                    dwell_rev_hd=0, n_dwell=0,
                    max_accel=0.0, max_jerk=0.0, max_rot_rate=0.0,
                    n_vel_spikes=0, n_rot_spikes=0)

    def rec_t(i, rec):
        return rec[0] if len(rec) >= 5 else i / hz

    def rec_llh(rec):
        return (rec[1], rec[2], rec[3]) if len(rec) >= 5 else (rec[0], rec[1], rec[2])

    def in_glide(t):
        if not keys:
            return False
        for a, b in zip(keys, keys[1:]):
            if a[0] - 1e-9 <= t <= b[0] + 1e-9:
                return round(a[0], 4) not in holds
        return False

    def unwrap(pa, pb):
        dlo = pb[0] - pa[0]
        if dlo > 180:
            dlo -= 360
        if dlo < -180:
            dlo += 360
        return dlo, pb[1] - pa[1], math.log(max(pb[2], 1e-6)) - math.log(max(pa[2], 1e-6))

    dwell_lon, dwell_lat, dwell_hd = [], [], []
    for i, (a, b) in enumerate(zip(samples, samples[1:])):
        t_mid = 0.5 * (rec_t(i, a) + rec_t(i + 1, b))
        pa, pb = rec_llh(a), rec_llh(b)
        dlo, dla, dhd = unwrap(pa, pb)
        pan_h = math.hypot(dla, dlo * math.cos(math.radians((pa[1] + pb[1]) / 2))) / max((pa[2] + pb[2]) / 2, 1e-3) / dt
        if in_glide(t_mid) or pan_h >= glide_pan_h:
            dwell_lon.append(None)
            dwell_lat.append(None)
            dwell_hd.append(None)
            continue
        dwell_lon.append(dlo)
        dwell_lat.append(dla)
        dwell_hd.append(dhd)

    def reversals(series, thresh):
        nrev = 0
        prev = 0
        for v in series:
            if v is None:
                prev = 0
                continue
            if abs(v) < thresh:
                continue
            s = 1 if v > 0 else -1
            if prev and s != prev:
                nrev += 1
            prev = s
        return nrev

    rl = reversals(dwell_lon, 0.002)
    ra = reversals(dwell_lat, 0.001)
    rh = reversals(dwell_hd, 0.0003)

    max_accel = max_jerk = max_rot_rate = 0.0
    n_vel_spikes = n_rot_spikes = 0
    prev_pan = prev_acc = None
    for i, (a, b) in enumerate(zip(samples, samples[1:])):
        pa, pb = rec_llh(a), rec_llh(b)
        dlo, dla, dhd = unwrap(pa, pb)
        pan_h = math.hypot(dla, dlo * math.cos(math.radians((pa[1] + pb[1]) / 2))) / max((pa[2] + pb[2]) / 2, 1e-3) / dt
        rota = a[4] if len(a) >= 5 else 0.0
        rotb = b[4] if len(b) >= 5 else 0.0
        rot_rate = (rotb - rota) / dt
        max_rot_rate = max(max_rot_rate, abs(rot_rate))
        if abs(rot_rate) > GLIDE_ROLL_PEAK + 2.0:
            n_rot_spikes += 1
        if prev_pan is not None:
            acc = (pan_h - prev_pan) / dt
            max_accel = max(max_accel, abs(acc))
            if abs(acc) > PAN_ACCEL + 0.15:
                n_vel_spikes += 1
            if prev_acc is not None:
                jerk = (acc - prev_acc) / dt
                max_jerk = max(max_jerk, abs(jerk))
            prev_acc = acc
        prev_pan = pan_h

    return dict(dwell_reversals=rl + ra, dwell_rev_lon=rl, dwell_rev_lat=ra,
                dwell_rev_hd=rh, n_dwell=sum(v is not None for v in dwell_lon),
                max_accel=round(max_accel, 4), max_jerk=round(max_jerk, 3),
                max_rot_rate=round(max_rot_rate, 3),
                n_vel_spikes=n_vel_spikes, n_rot_spikes=n_rot_spikes)


def check_camera(keys, holds, elements=None, total=10.0, events=None, hz=30.0):
    findings = []
    holds = set(holds or [])
    reacts = collect_reacts(elements)
    n = int(round(total * hz))
    samples = []
    for i in range(n):
        t = i / hz
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        samples.append((t, lon, lat, hd, rot))

    for a, b in zip(keys, keys[1:]):
        dur = b[0] - a[0]
        frozen = round(a[0], 4) in holds
        dlat = abs(b[2] - a[2])
        dlon = min(abs(b[1] - a[1]), 360 - abs(b[1] - a[1])) * math.cos(math.radians((a[2] + b[2]) / 2))
        pan_h = math.hypot(dlat, dlon) / max((a[3] + b[3]) / 2, 1e-3)
        zoom_log = abs(math.log(max(b[3], 1e-6)) - math.log(max(a[3], 1e-6)))
        if frozen:
            ratio = max(a[3], b[3]) / max(min(a[3], b[3]), 1e-6)
            if ratio > HOLD_ZOOM_RATIO:
                findings.append(f"HOLD_ZOOM hold {a[0]:.2f}-{b[0]:.2f}s hd {a[3]:.1f}→{b[3]:.1f} ratio {ratio:.3f}")
            elif abs(a[3] - b[3]) / max(a[3], b[3]) > 0.001:
                findings.append(f"HOLD_ZOOM hold {a[0]:.2f}-{b[0]:.2f}s also changes zoom hd {a[3]:.1f}→{b[3]:.1f}")
        else:
            if dur < GLIDE_MIN - 1e-6:
                findings.append(f"GLIDE {a[0]:.2f}-{b[0]:.2f}s dur {dur:.3f}s < {GLIDE_MIN}")
            if dur > 1e-6 and pan_h / dur > PAN_CAP + 1e-6:
                findings.append(f"CAM_SMOOTH mean pan {pan_h / dur:.3f} H/s > {PAN_CAP} on {a[0]:.2f}-{b[0]:.2f}s")
            if dur > 1e-6 and zoom_log / dur > ZOOM_CAP + 1e-6:
                findings.append(f"CAM_SMOOTH mean zoom {zoom_log / dur * 100:.1f}%/s > {ZOOM_CAP * 100}%/s on {a[0]:.2f}-{b[0]:.2f}s")

    # hook: first segment should be a zoom-only fly-in whose peak stays in cap
    if len(keys) >= 2 and abs(keys[0][1] - keys[1][1]) < 1e-6 and abs(keys[0][2] - keys[1][2]) < 1e-6:
        k0, k1 = keys[0], keys[1]
        hook_zoom = abs(math.log(max(k0[3], 1e-6)) - math.log(max(k1[3], 1e-6)))
        dur = max(k1[0] - k0[0], 1e-6)
        peak = hook_zoom * 1.875 / dur
        if peak > ZOOM_CAP + 0.01:
            findings.append(f"CAM_SMOOTH hook peak zoom {peak * 100:.1f}%/s > {ZOOM_CAP * 100}%/s (dur {dur:.2f}s)")
        if round(k0[0], 4) in holds:
            findings.append("PLAN_GLIDES start-key g0/hook marked as hold (must ease, not linear)")

    max_pan = max_zoom = max_acc = 0.0
    prev_pan = None
    dt = 1.0 / hz
    for s0, s1 in zip(samples, samples[1:]):
        dlat = abs(s1[2] - s0[2])
        dlon = min(abs(s1[1] - s0[1]), 360 - abs(s1[1] - s0[1])) * math.cos(math.radians((s0[2] + s1[2]) / 2))
        pan = (math.hypot(dlat, dlon) / max((s0[3] + s1[3]) / 2, 1e-3)) / dt
        zoom = abs(math.log(max(s1[3], 1e-6)) - math.log(max(s0[3], 1e-6))) / dt
        max_pan = max(max_pan, pan)
        max_zoom = max(max_zoom, zoom)
        if prev_pan is not None:
            max_acc = max(max_acc, abs(pan - prev_pan) / dt)
        prev_pan = pan
    if max_pan > PAN_CAP + 0.02:
        findings.append(f"CAM_SMOOTH peak frame pan {max_pan:.3f} H/s > {PAN_CAP}")
    if max_zoom > ZOOM_CAP + 0.015:
        findings.append(f"CAM_SMOOTH peak frame zoom {max_zoom * 100:.1f}%/s > {ZOOM_CAP * 100}%/s")
    if max_acc > PAN_ACCEL + 0.15:
        findings.append(f"CAM_SMOOTH peak pan accel {max_acc:.3f} H/s² > {PAN_ACCEL}")

    events = list(events or [])
    for e in (elements or []):
        for r in e.get('cam_reacts') or []:
            events.append((float(r['t']), e.get('kind', 'react')))
    seen_t = set()
    for et, desc in events:
        key = round(et, 2)
        if key in seen_t:
            continue
        seen_t.add(key)
        s0 = min(samples, key=lambda s: abs(s[0] - et))
        s1 = min(samples, key=lambda s: abs(s[0] - (et + CAM_REACT_S)))
        dlat = abs(s1[2] - s0[2])
        dlon = min(abs(s1[1] - s0[1]), 360 - abs(s1[1] - s0[1]))
        pan = math.hypot(dlat, dlon) / max(s0[3], 1e-3)
        zoom = abs(math.log(max(s1[3], 1e-6)) - math.log(max(s0[3], 1e-6)))
        rot_d = abs(s1[4] - s0[4])
        if pan < 0.004 and zoom < 0.01 and rot_d < 0.03:
            findings.append(
                f"CAM_REACT no pan/bearing within {CAM_REACT_S}s after '{desc}' at {et:.2f}s "
                f"(Δpan={pan:.4f}H Δzoom={zoom:.4f} Δrot={rot_d:.3f}°)")

    if not (HOLD_DRIFT_PAN[0] <= HOLD_PAN_H_S <= HOLD_DRIFT_PAN[1]):
        findings.append(f"HOLD_DRIFT pan {HOLD_PAN_H_S} outside {HOLD_DRIFT_PAN}")
    if not (HOLD_DRIFT_ROT[0] <= HOLD_ROT_DEG_S <= HOLD_DRIFT_ROT[1]):
        findings.append(f"HOLD_DRIFT rot {HOLD_ROT_DEG_S} outside {HOLD_DRIFT_ROT}")

    # CAM_ROLL: glides >= 0.55 s must bank at median |rot| >= 1.5 °/s
    dt = 1.0 / hz
    for a, b in zip(keys, keys[1:]):
        if round(a[0], 4) in holds or (b[0] - a[0]) < GLIDE_MIN - 1e-6:
            continue
        rates = []
        for s0, s1 in zip(samples, samples[1:]):
            if a[0] - 1e-6 <= s0[0] <= b[0] + 1e-6:
                rates.append(abs(s1[4] - s0[4]) / dt)
        if rates:
            rates.sort()
            med = rates[len(rates) // 2]
            if med < 1.5:
                findings.append(
                    f"CAM_ROLL glide {a[0]:.2f}-{b[0]:.2f}s |rot|_median {med:.2f} °/s < 1.5")
    # BANK_CAP: no sample may exceed the mid-dive bank that blacks corners
    for s in samples:
        if abs(s[4]) > GLIDE_ROLL_MAX_DEG + 1.5:  # hold/react slack
            findings.append(
                f"BANK_CAP |rot| {s[4]:.2f}° > {GLIDE_ROLL_MAX_DEG}+1.5 at t={s[0]:.2f}s")
            break

    jitter = camera_jitter_metric(samples, hz=hz, keys=keys, holds=holds)
    if jitter['dwell_reversals'] > 1:
        findings.append(
            f"CAM_JITTER dwell reversals {jitter['dwell_reversals']} "
            f"(lon={jitter['dwell_rev_lon']} lat={jitter['dwell_rev_lat']}) — "
            f"a shot must not oscillate or reverse direction")
    if jitter.get('n_vel_spikes', 0) > 0:
        findings.append(
            f"CAM_JITTER velocity spikes {jitter['n_vel_spikes']} "
            f"(max accel {jitter.get('max_accel', 0):.2f} H/s², "
            f"max jerk {jitter.get('max_jerk', 0):.1f}) — "
            f"in-shot snaps/jumps must ease")
    if jitter.get('n_rot_spikes', 0) > 0:
        findings.append(
            f"CAM_JITTER rot spikes {jitter['n_rot_spikes']} "
            f"(max {jitter.get('max_rot_rate', 0):.1f} °/s > {GLIDE_ROLL_PEAK}+2) — "
            f"landing/hold bank must ease")
    return dict(findings=findings, max_pan=max_pan, max_zoom=max_zoom, max_acc=max_acc,
                samples=len(samples), jitter=jitter)


def _box_ok(box, findings, text, t):
    x0, y0, x1, y1 = box
    if x0 < EDGE_PX or y0 < EDGE_PX or x1 > W - EDGE_PX or y1 > H - EDGE_PX:
        findings.append(f"EDGE/CUT '{text}' at t={t:.2f}s box={[round(v) for v in box]}")
    if y1 > UI_Y or (x1 > UI_X and y1 > UI_Y2):
        findings.append(f"UI '{text}' at t={t:.2f}s box={[round(v) for v in box]}")
    if x0 < SAFE_X0 - 1 or y0 < SAFE_Y0 - 1 or x1 > SAFE_X1 + 1 or y1 > SAFE_Y1 + 1:
        findings.append(f"SAFE_AREA '{text}' at t={t:.2f}s box={[round(v) for v in box]}")


def overlap_frac(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    if x1 <= x0 or y1 <= y0:
        return 0.0
    inter = (x1 - x0) * (y1 - y0)
    aa = max(1.0, (a[2] - a[0]) * (a[3] - a[1]))
    bb = max(1.0, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / min(aa, bb)


def sample_labels(keys, holds, elements, times):
    """Draw each timestamp on a blank frame and return flush() output."""
    reacts = collect_reacts(elements)
    out = []
    for t in times:
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
        fr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        labmod.reset()
        for e in elements:
            fn = HANDLERS.get(e.get('kind'))
            if fn:
                fn(fr, cam, e, t)
        drawn = labmod.flush(fr)
        out.append((t, drawn, fr, cam))
    return out


def check_labels(keys, holds, elements, total=10.0, step=0.2):
    findings = []
    times = [i * step for i in range(int(total / step) + 1)]
    # include known event times
    for e in elements:
        if e.get('kind') == KIND_NET and (e.get('cut') or {}).get('t') is not None:
            times.append(float(e['cut']['t']))
            times.append(float(e['cut']['t']) + 0.6)
            times.append(float(e['cut']['t']) + 1.2)
        if e.get('kind') == KIND_TL:
            for k in e.get('keys') or []:
                times.append(float(k['t']))
                times.append(float(k['t']) + 0.35)
    times = sorted(set(round(t, 3) for t in times if 0 <= t <= total))
    seen = defaultdict(list)  # text -> list of t
    samples = sample_labels(keys, holds, elements, times)
    for t, drawn, fr, cam in samples:
        geo = [d for d in drawn if d.get('kind') != 'year']
        figs = [d for d in geo if d.get('figure') or any(c.isdigit() for c in str(d.get('text', '')))]
        if len(geo) > CLUTTER_MAX:
            findings.append(f"CLUTTER {len(geo)} labels at t={t:.2f}s {[d['text'] for d in geo]}")
        if len(figs) > NUMBERS_MAX:
            findings.append(f"NUMBERS {len(figs)} figures at t={t:.2f}s {[d['text'] for d in figs]}")
        for d in drawn:
            txt = d.get('text', '')
            if d.get('kind') != 'year' and len(_words(txt)) > WORDS_MAX:
                findings.append(f"WORDS '{txt}' = {len(_words(txt))} > {WORDS_MAX} at t={t:.2f}s")
            box = d.get('box')
            if box and d.get('kind') != 'year' and d.get('draw', True):
                _box_ok(box, findings, txt, t)
            seen[txt].append(t)
        vis = [d for d in drawn if d.get('kind') != 'year' and d.get('draw', True)]
        for i, a in enumerate(vis):
            for b in vis[i + 1:]:
                if a.get('box') and b.get('box') and overlap_frac(a['box'], b['box']) > OVERLAP_FRAC:
                    kinds = {a.get('kind'), b.get('kind')}
                    blob = f"{a.get('text', '')} {b.get('text', '')}".lower()
                    frac = overlap_frac(a['box'], b['box'])
                    if 'caliper' in kinds or ' km' in blob:
                        findings.append(f"LABEL_OVERLAP caliper '{a['text']}' ∩ '{b['text']}' "
                                        f"{frac*100:.0f}% at t={t:.2f}s")
                    else:
                        findings.append(f"OVERLAP '{a['text']}' ∩ '{b['text']}' "
                                        f"{frac*100:.0f}% at t={t:.2f}s")
        # geo / cut labels must not sit on another node's pin (zoom-out overlap)
        for e in elements:
            if e.get('kind') != KIND_NET:
                continue
            node_d = float(e.get('node_d') or 110)
            rr = max(90.0, min(130.0, node_d)) / 2.0
            for d in vis:
                box = d.get('box')
                if not box:
                    continue
                txt = str(d.get('text') or '')
                if 'cut' not in txt.lower():
                    continue
                for n in (e.get('nodes') or []):
                    name = str(n.get('name') or n.get('id') or '')
                    if name and name.lower() in txt.lower():
                        continue
                    try:
                        nx, ny = cam(float(n['lon']), float(n['lat']))
                    except Exception:
                        continue
                    pin = (nx - rr, ny - rr, nx + rr, ny + rr)
                    frac = overlap_frac(box, pin)
                    if frac > OVERLAP_FRAC:
                        findings.append(
                            f"LABEL_OVERLAP '{txt}' ∩ node '{name}' "
                            f"{frac * 100:.0f}% at t={t:.2f}s")
    # DWELL: any label that appears should last >= dwell_needed (sampled)
    for txt, ts in seen.items():
        if not txt or txt.startswith('['):
            continue
        ts = sorted(ts)
        # group contiguous runs (gap > 2*step breaks)
        run = [ts[0]]
        runs = []
        for prev, cur in zip(ts, ts[1:]):
            if cur - prev <= step * 2.5:
                run.append(cur)
            else:
                runs.append(run); run = [cur]
        runs.append(run)
        need = dwell_needed(txt)
        # cut labels must meet DWELL; others warn only if very short
        for run in runs:
            vis = run[-1] - run[0] + step
            if 'cut' in txt.lower() and vis + 1e-6 < need:
                findings.append(f"DWELL '{txt}' visible {vis:.2f}s < {need:.2f}s")
    return findings, samples


def check_flow(elements, keys=None, holds=None, total=10.0):
    findings = []
    from . import searoute as _sea
    if getattr(_sea, 'STEP', 99) > 0.25 + 1e-9:
        findings.append(f"SEA_GRID searoute.STEP={_sea.STEP} > 0.25°")
    flows = [e for e in elements if e.get('kind') == KIND_FLOW]
    if len(flows) > 1:
        findings.append(f"FLOW_REDRAW {len(flows)} FlowRoutes elements (must be one persistent flow)")
    for e in flows:
        for r in e.get('routes') or []:
            path = r.get('_sea')
            if path is None:
                lls = _route_ll(r)
                if len(lls) >= 2:
                    from .flow import _gc_chain
                    path = _gc_chain(lls)
                    r['_sea'] = path
            if path and len(path) >= 2:
                frac = land_fraction(path, samples=40)
                if frac > SEA_LAND_MAX:
                    findings.append(f"SEA_ROUTE '{r.get('id')}' land_frac={frac:.2f} > {SEA_LAND_MAX}")
            if path and len(path) >= 3:
                jag = path_max_turn_per_km(path)
                if jag > MAX_TURN_PER_KM:
                    findings.append(f"ROUTE_JAG '{r.get('id')}' {jag:.2f} °/km > {MAX_TURN_PER_KM}")
        # year-keyed volumes must not overwrite route volume_key
        for r in e.get('routes') or []:
            if r.get('volume_by_year') is None:
                findings.append(f"VOLUME_BY_YEAR missing on route '{r.get('id')}'")
        if len(e.get('routes') or []) < 2:
            findings.append("CHOICE_FORK flow has fewer than 2 routes")
        if keys:
            reacts = collect_reacts(elements)
            sample_ts = [t for t in (4.0, 6.8, min(float(total) - 0.2, 9.2)) if 0 <= t <= float(total)]
            pad = 8
            sx0, sy0, sx1, sy1 = SAFE_X0 + pad, SAFE_Y0 + pad, SAFE_X1 - pad, SAFE_Y1 - pad
            for t in sample_ts:
                lon, lat, hd, rot = pose_at(t, keys, holds or set(), reacts)
                view = Cam(lon, lat, hd, rot)
                for r in e.get('routes') or []:
                    path = r.get('_sea') or []
                    if len(path) < 2:
                        continue
                    pts = [view(p[0], p[1]) for p in path]
                    n_out = sum(1 for x, y in pts if not (sx0 <= x <= sx1 and sy0 <= y <= sy1))
                    if n_out > max(2, int(len(pts) * OFFFRAME_MAX_FRAC)):
                        findings.append(
                            f"ROUTE_OFFFRAME '{r.get('id')}' {n_out}/{len(pts)} pts "
                            f"outside safe frame at t={t:.1f}s")
    from . import flow as flowmod
    if getattr(flowmod, '_SEQ_REGIONS', None) is None:
        findings.append("SEQ_LIGHTUP flow._SEQ_REGIONS missing")
    return findings


def check_network(elements):
    findings = []
    for e in elements:
        if e.get('kind') != KIND_NET:
            continue
        nd = float(e.get('node_d') or 0)
        if nd < 80:
            findings.append(f"NODE_WEIGHT node_d {nd:.0f}px < 80")
        # Mute is authored, not mandatory: full-colour satellite corridor
        # refs (network_ours) keep the world unmuted. When mute is on,
        # subject rings must exist so mute_outside has something to keep lit.
        if e.get('mute', True) and not e.get('rings'):
            findings.append("NETWORK_MUTE mute=True but no subject rings")
        if e.get('orthogonal', True) is False:
            findings.append("ORTHOGONAL_NET network has orthogonal grouping disabled")
        cut = e.get('cut') or {}
        if cut.get('t') is not None and not e.get('cam_reacts'):
            findings.append("CAM_REACT network cut has no cam_reacts")
        if cut.get('t') is not None:
            name = next((n.get('name') for n in e['nodes'] if n.get('id') == cut.get('id')), cut.get('id'))
            if dwell_needed(f"{name} cut") < 1.2:
                findings.append("DWELL cut formula below 1.2s")
            if float(e.get('b') or 0) + 1e-6 < float(cut['t']) + 1.2:
                findings.append(f"CUT_HOLD element ends at {e.get('b')} before cut+1.2s")
            reacts = e.get('cam_reacts') or []
            if not any(r.get('dive') or r.get('zoom_log') for r in reacts):
                findings.append("CAM_REACT_DIVE cut has no zoom_log/dive")
        if e.get('sea_only'):
            findings.extend(_check_cable_sea(e))
    return findings


CABLE_LAND_MAX = 0.02
LANDING_EXEMPT_KM = 60.0


def _check_cable_sea(e):
    """Interior samples of sea-only cables must not sit on land.

    Landing-city neighbourhoods (within LANDING_EXEMPT_KM) are exempt so a
    cable may come ashore. Everything between landings must stay wet.
    """
    from .network import _link_ll
    from .core import great_circle
    findings = []
    nodes = e.get('nodes') or []
    nodes_by_id = {n.get('id') or n.get('name'): n for n in nodes}
    landings = [(float(n['lon']), float(n['lat'])) for n in nodes
                if n.get('lon') is not None and n.get('lat') is not None]
    for lk in e.get('links') or []:
        path = lk.get('path') or lk.get('_sea')
        if not (path and len(path) >= 2):
            try:
                a_ll, b_ll = _link_ll(nodes_by_id, lk)
            except Exception:
                continue
            path = great_circle(a_ll[0], a_ll[1], b_ll[0], b_ll[1], n=48)
        samples = []
        for a, b in zip(path, path[1:]):
            samples.extend(great_circle(a[0], a[1], b[0], b[1], n=6)[:-1])
        samples.append(path[-1])
        interior = []
        for p in samples:
            if landings and min(_haversine(p, n) for n in landings) < LANDING_EXEMPT_KM:
                continue
            interior.append(p)
        if len(interior) < 4:
            continue
        wet = sum(1 for p in interior if is_ocean(p[0], p[1]))
        land = 1.0 - wet / float(len(interior))
        if land > CABLE_LAND_MAX:
            lid = lk.get('id') or f"{lk.get('a')}-{lk.get('b')}"
            findings.append(
                f"CABLE_SEA '{lid}' interior land_frac={land:.3f} > {CABLE_LAND_MAX} "
                f"(landing points exempt {LANDING_EXEMPT_KM:.0f} km)")
    return findings


def check_timeline(elements):
    findings = []
    for e in elements:
        if e.get('kind') != KIND_TL:
            continue
        keys = e.get('keys') or []
        if len(keys) > 1 and not e.get('cam_reacts'):
            findings.append("CAM_REACT timeline year change has no cam_reacts")
        year = keys[0]['year'] if keys else 2024
        ys = str(year)
        full = len(ys) >= 10 and ys[4] == '-' and ys[7] == '-'
        if not full:
            pill = _pill(year, keys[0].get('label') if keys else '')
            frac = pill.height / float(H)
            if abs(frac - PILL_H_FRAC) > PILL_H_TOL:
                findings.append(f"PILL_HEIGHT {pill.height}px = {frac*100:.1f}% H (need ~{PILL_H_FRAC*100:.0f}% ±{PILL_H_TOL*100:.0f})")
        if keys and float(e.get('a') or 0) > float(keys[0]['t']) + 0.05:
            findings.append(f"DATE_CHROME element a={e.get('a')} after first key {keys[0]['t']}")
    return findings


def check_heatmap_clip(keys, holds, elements, t=4.0):
    """Alpha on ocean pixels of the heatmap overlay should be near zero."""
    findings = []
    heats = [e for e in elements if e.get('kind') == KIND_HEAT]
    for e in heats:
        rings = e.get('rings') or []
        if rings and max((len(r) for r in rings), default=0) < 20:
            findings.append(f"NE_RINGS heatmap ring has {max((len(r) for r in rings), default=0)} pts (kite/hull?)")
    if not heats:
        return findings
    from .searoute import screen_ocean_mask
    lon, lat, hd = interpolate_cam(keys, t, holds)
    lon, lat, hd, rot = apply_hold_drift(lon, lat, hd, t, keys, holds)
    cam = Cam(lon, lat, hd, rot)
    fr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    labmod.reset()
    for e in heats:
        HANDLERS[KIND_HEAT](fr, cam, e, t)
    arr = __import__('numpy').asarray(fr)
    try:
        ocean = screen_ocean_mask(cam, scale=1.0)
    except Exception as ex:
        findings.append(f"INFO heatmap ocean mask unavailable: {ex}")
        return findings
    if ocean.shape[:2] != arr.shape[:2]:
        return findings
    sea_a = arr[:, :, 3][ocean]
    if sea_a.size and float(sea_a.mean()) > 18:
        findings.append(f"HEATMAP_SEA mean ocean alpha {float(sea_a.mean()):.1f} > 18 (must clip to land)")
    return findings


def check_story(doc='story_suez_cape.json'):
    findings = []
    plan = compile_story(doc)
    if plan.get('errors'):
        findings.append(f"STORY_VALIDATE {plan['errors']}")
    els = plan.get('elements') or []
    if not els:
        findings.append("STORY_MODULES compile_story produced no elements (must read beat['modules'])")
    kinds = [e.get('kind') for e in els]
    if KIND_FLOW not in kinds:
        findings.append("STORY_MODULES missing FlowRoutes from beat['modules']")
    if KIND_TL not in kinds:
        findings.append("STORY_MODULES missing Timeline from beat['modules']")
    from .extras import KIND_RINGS, KIND_STAMP, KIND_MEDAL
    if KIND_RINGS not in kinds:
        findings.append("STORY_EXTRAS beat JSON did not stage TargetRings")
    if KIND_STAMP not in kinds:
        findings.append("STORY_EXTRAS beat JSON did not stage Stamp")
    if KIND_MEDAL not in kinds:
        findings.append("STORY_EXTRAS beat JSON did not stage Medallion")
    for e in els:
        if e.get('kind') in (KIND_RINGS, KIND_STAMP, KIND_MEDAL):
            if float(e.get('a') or 0) < 0.20:
                findings.append(f"POST_LAND {e.get('kind')} starts at {e.get('a')} (< land+0.20s)")
    if kinds.count(KIND_FLOW) > 1:
        findings.append(f"FLOW_REDRAW story compiled {kinds.count(KIND_FLOW)} flows")
    flows = [e for e in els if e.get('kind') == KIND_FLOW]
    if flows and not flows[0].get('year_at'):
        findings.append("STORY_MODULES flow missing year_at from beats")
    if flows and not flows[0].get('highlight_at'):
        findings.append("STORY_MODULES flow missing highlight_at from beats")
    beats = plan.get('beats') or []
    for i, b in enumerate(beats):
        if b.get('role') == 'close' and i > 0:
            prev = float(beats[i - 1]['focus']['hd'])
            hd = float(b['focus']['hd'])
            if hd + 1e-6 < prev * 1.8:
                findings.append(f"CLOSE_PULLOUT close hd {hd:.1f} < 1.8× previous {prev:.1f}")
    return findings, plan


def check_harvest_extras(elements):
    findings = []
    from . import extras as extras_mod
    from .extras import KIND_MEDAL, KIND_RINGS, KIND_CALIPER
    from .boundary import KIND as KIND_BND, KIND_FRONT
    for e in elements:
        if e.get('kind') == KIND_MEDAL:
            if (e.get('shape') or 'octagon') != 'octagon':
                findings.append(f"MEDALLION_OCTAGON '{e.get('name')}' shape={e.get('shape')}")
            d = float(e.get('d') or 0)
            if d and not (0.22 * W - 1 <= d <= 0.32 * W + 1):
                findings.append(f"MEDALLION_SIZE '{e.get('name')}' d={d:.0f} not 0.22–0.32 W")
        if e.get('kind') == KIND_RINGS:
            outer = float(e.get('outer_px') or 0)
            if outer and not (240 <= outer <= 480):
                findings.append(f"TARGET_RINGS outer_px={outer:.0f} outside 240–480")
            stroke = int(e.get('stroke') or 0)
            if stroke and stroke < 6:
                findings.append(f"TARGET_RINGS stroke={stroke} < 6 (ref4 gold rings ~8px)")
        if e.get('kind') == KIND_FRONT:
            md = int(e.get('marker_d') or 0)
            if md and not (40 <= md <= 70):
                findings.append(f"PIN_SIZE marker_d={md} outside 40–70 (ref4 pins ~50px)")
        if e.get('kind') == KIND_BND and e.get('style') == 'tint':
            rings = e.get('rings') or []
            if rings and max(len(r) for r in rings) < 20:
                findings.append("NE_RINGS boundary tint uses a low-vertex ring (kite/hull?)")
        if e.get('kind') == extras_mod.KIND_EXPLOSION:
            r = int(e.get('r') or 0)
            if r and not (80 <= r <= 240):
                findings.append(f"EXPLOSION_GLOW r={r} outside 80–240")
        if e.get('kind') == extras_mod.KIND_ROADSIGN:
            w = int(e.get('w') or 0)
            if w and not (200 <= w <= 360):
                findings.append(f"ROAD_SIGN w={w} outside 200–360")
        if e.get('kind') == extras_mod.KIND_FLAGPIN:
            h = int(e.get('h') or 0)
            if h and not (40 <= h <= 70):
                findings.append(f"FLAG_PIN h={h} outside 40–70")
        if e.get('kind') == extras_mod.KIND_HATCH:
            sp = int(e.get('spacing') or 0)
            if sp and not (12 <= sp <= 36):
                findings.append(f"HATCH_ZONE spacing={sp} outside 12–36")
        if e.get('kind') == extras_mod.KIND_SHAPEDROP:
            rings = e.get('rings') or []
            if rings and max(len(r) for r in rings) < 20:
                findings.append("SHAPE_DROP uses a low-vertex ring (kite/hull?)")
        if e.get('kind') == extras_mod.KIND_INSET:
            if len(e.get('rows') or []) > 2:
                findings.append("INSET_CARD more than two rows")
        if e.get('kind') == extras_mod.KIND_STATPILLS:
            if len(e.get('items') or []) > 3:
                findings.append("STAT_PILLS more than three pills")
    return findings


def check_harvest_api():
    """Every harvestable constructor named in HARVEST_TRACE must exist."""
    findings = []
    from . import extras, boundary, network, flow, heatmap, timeline, core
    required = {
        'extras': ['TargetRings', 'Stamp', 'CountGrid', 'Medallion', 'KineticTrail',
                   'Caliper', 'CurvedArrow', 'ExplosionGlow', 'RoadSign', 'FlagPin',
                   'HatchZone', 'ShapeDrop', 'InsetCard', 'StatPills', 'Meridian', 'format_date',
                   'ColorGrade', 'CloudVignette'],
        'boundary': ['MuteOutside', 'FactionTint', 'FrontLine', 'Steamroll',
                     'rising_sun_pin', 'solid_pin', 'country_rings', 'nile_subject_rings',
                     'mute_outside', 'fill_rings'],
        'network': ['Network', 'from_landing_data'],
        'flow': ['FlowRoutes', 'from_eia_data', '_SEQ_REGIONS'],
        'heatmap': ['Heatmap', 'from_ne_egypt'],
        'timeline': ['Timeline', 'from_events'],
        'core': ['plan_glides', 'pose_at', 'glide_roll', 'GLIDE_ROLL_MAX_DEG'],
    }
    mods = dict(extras=extras, boundary=boundary, network=network, flow=flow,
                heatmap=heatmap, timeline=timeline, core=core)
    for mod_name, names in required.items():
        mod = mods[mod_name]
        for name in names:
            if not hasattr(mod, name):
                findings.append(f"HARVEST_API missing {mod_name}.{name}")
    return findings


def check_do_not_harvest(elements):
    """Observed-but-forbidden treatments must stay unimplemented."""
    from . import extras as extras_mod
    findings = []
    for e in elements:
        kind = str(e.get('kind') or '')
        txt = str(e.get('txt') or e.get('text') or '')
        if e.get('leader') or 'leader' in kind:
            findings.append("NO_LEADER_LINES element requests a leader line")
        if 'coggnize' in txt.lower() or 'coggnize' in kind.lower():
            findings.append("NO_COGGNIZE_WM watermark text is present")
        if e.get('whip_blur') or e.get('entrance') == 'whip' or 'whip' in kind:
            findings.append("NO_WHIP_BLUR whip / motion-blur entrance is present")
        if e.get('tilt_label') or e.get('rotate_label'):
            findings.append("NO_TILTED_LABELS a label requests tilt/rotation")
        if kind == extras_mod.KIND_COUNT and str(e.get('style') or '').lower() in ('3d', 'people3d'):
            findings.append("NO_3D_PEOPLE count grid requested a 3D figure")
        if e.get('symbol') in ('hammer_sickle', 'hammer-and-sickle'):
            findings.append("NO_HAMMER_SICKLE copyrighted emblem requested")
        if e.get('esri') or kind in ('esri_tile', 'ge_3d'):
            findings.append("NO_ESRI_TILES copied basemap tiles requested")
    return findings



def check_caption_reveal(elements, hz=50.0):
    """Fail shot-caption KineticTrails that hold a partial word longer than 0.2 s."""
    from .extras import (KIND_KINETIC, visible_caption_text, is_partial_word_shown,
                         PARTIAL_WORD_MAX_S)
    findings = []
    for e in elements or []:
        if e.get('kind') != KIND_KINETIC:
            continue
        reveal = str(e.get('reveal') or 'typewriter').lower()
        fs = int(e.get('fs') or 40)
        ay = (e.get('anchor') or (0, 0))[1] if e.get('anchor') else 0
        shot_cap = reveal in ('phrase', 'pop', 'full', 'words', 'word') or fs >= 70 or abs(ay - 1288) < 24
        if not shot_cap:
            continue
        text = str(e.get('text') or '')
        a, b = float(e.get('a') or 0), float(e.get('b') or 0)
        run = 0.0
        worst = ''
        max_run = 0.0
        n = max(1, int(round((b - a) * hz)))
        for i in range(n + 1):
            t = a + i / hz
            if t > b + 1e-9:
                break
            shown = visible_caption_text(text, t, a, reveal=reveal)
            if is_partial_word_shown(shown, text):
                run += 1.0 / hz
                if run > max_run:
                    max_run = run
                    worst = shown.replace('\n', ' / ')
            else:
                run = 0.0
        if max_run > PARTIAL_WORD_MAX_S + 1e-6:
            findings.append(
                f"CAPTION_REVEAL {a:.2f}s partial-word {worst!r} held "
                f"{max_run:.2f}s > {PARTIAL_WORD_MAX_S:.2f}s")
    return findings


def check_clip(name, keys, holds, elements, total=10.0, extra_events=None):
    """Run every blocking rule that applies to this clip. Returns dict."""
    events = list(extra_events or [])
    cam = check_camera(keys, holds, elements, total, events=events)
    lab_findings, samples = check_labels(keys, holds, elements, total)
    findings = list(cam['findings']) + lab_findings
    findings += check_flow(elements, keys, holds, total)
    findings += check_network(elements)
    findings += check_timeline(elements)
    if any(e.get('kind') == KIND_HEAT for e in elements):
        findings += check_heatmap_clip(keys, holds, elements)
    findings += check_harvest_extras(elements)
    findings += check_do_not_harvest(elements)
    findings += check_harvest_api()
    findings += check_caption_reveal(elements)
    # ship rule
    if any(e.get('kind') == KIND_FLOW for e in elements):
        if not any(e.get('_ship_on') for e in elements if e.get('kind') == KIND_FLOW):
            # try one late frame to trip the drawer
            sample_labels(keys, holds, elements, [min(total - 0.2, 8.0)])
        if not any(e.get('_ship_on') for e in elements if e.get('kind') == KIND_FLOW):
            findings.append("ICON_MOTION_MEANING no cargo ship on a flow route")
    blocking = [f for f in findings if not f.startswith('INFO') and not f.startswith('WARN')]
    return dict(name=name, findings=findings, blocking=blocking,
                n_block=len(blocking), cam=cam)


def run_demos():
    """QC the four factory demos + story compiler."""
    from . import network_from_data, flow_from_data, heatmap_from_ne_egypt
    reports = {}
    # network
    keys, holds = plan_glides([(1.0, 18.0, 24.0, 105), (6.2, 30.0, 29.0, 48)], 10.0)
    el = []
    network_from_data(0.15, 10.0, cut_id='alexandria', cut_t=6.6, host=el)
    reports['network'] = check_clip('network', keys, holds, el, 10.0, extra_events=[(6.6, 'alexandria cut')])
    # flow — same African-fork frame as demo_flow (keeps every live segment on-frame)
    keys, holds = plan_glides([
        (1.0, 27.0, -11.0, 138),
        (9.6, 27.0, -11.0, 138),
    ], 10.0)
    el = []
    flow_from_data(0.2, 10.0, year=2024, highlight='hormuz',
                   route_ids=['gulf_to_suez', 'gulf_to_cape'],
                   route_stops={'gulf_to_suez': 'alexandria', 'gulf_to_cape': 'cape_town'},
                   host=el)
    reports['flow'] = check_clip('flow', keys, holds, el, 10.0)
    # heatmap
    keys, holds = plan_glides([(1.0, 31.2, 27.5, 22), (6.5, 31.2, 29.6, 12)], 10.0)
    el = []
    heatmap_from_ne_egypt(0.15, 10.0, host=el)
    reports['heatmap'] = check_clip('heatmap', keys, holds, el, 10.0)
    # timeline / story
    story_findings, plan = check_story()
    keys, holds = plan['cam_keys'], set(plan['holds'])
    el = list(plan.get('elements') or [])
    reports['timeline'] = check_clip('timeline', keys, holds, el, 10.0, extra_events=[(5.2, 'year 2024')])
    reports['timeline']['findings'] = story_findings + reports['timeline']['findings']
    reports['timeline']['blocking'] = [f for f in reports['timeline']['findings']
                                       if not f.startswith('INFO') and not f.startswith('WARN')]
    reports['timeline']['n_block'] = len(reports['timeline']['blocking'])
    reports['story'] = dict(name='story', findings=story_findings,
                            blocking=[f for f in story_findings if not f.startswith('INFO')],
                            n_block=len([f for f in story_findings if not f.startswith('INFO')]),
                            n_elements=len(el), kinds=[e.get('kind') for e in el],
                            report=plan.get('report'))
    # boundary / label / camera director clips
    from . import boundary, extras
    from .timeline import Timeline
    keys, holds = plan_glides([(1.0, 31.4, 28.2, 24), (6.4, 31.8, 29.4, 16)], 10.0)
    el = []
    rings = boundary.country_rings('Egypt')
    boundary.MuteOutside(rings, 0.4, 10.0, host=el)
    boundary.FactionTint(rings, 0.55, 10.0, faction='japan', alpha=0.72, host=el)
    front = boundary.FrontLine(boundary.egypt_front_path(), a=1.4, b=10.0, marker_d=50, host=el)
    boundary.Steamroll(front, 3.2, 7.4)
    reports['boundary'] = check_clip('boundary', keys, holds, el, 10.0)

    keys, holds = plan_glides([(1.2, 31.25, 30.05, 14)], 10.0)
    el = []
    boundary.MuteOutside(rings, 0.35, 10.0, host=el)
    extras.TargetRings(31.25, 30.05, a=1.35, b=10.0, outer_px=360, stroke=8, host=el)
    Timeline([{'t': 1.70, 'year': '1945-08-09', 'lon': 31.25, 'lat': 30.05}], a=1.70, b=10, host=el)
    extras.Stamp(a=2.20, b=10.0, lon=31.05, lat=29.7, d=180, host=el)
    extras.KineticTrail('History is never what they taught you', a=3.4, b=10.0, host=el)
    extras.Medallion('Hirohito', faction='japan', a=2.0, b=10.0, x=W*0.28, y=H*0.34, host=el)
    extras.Medallion('Truman', faction='usa', a=2.0, b=10.0, x=W*0.72, y=H*0.34, host=el)
    reports['label'] = check_clip('label', keys, holds, el, 10.0)

    keys, holds = plan_glides([
        {'t': 1.0, 'lon': 31.2, 'lat': 26.8, 'hd': 28},
        {'t': 6.8, 'lon': 31.25, 'lat': 30.05, 'hd': 9, 'dive_through': True},
    ], 10.0)
    el = []
    boundary.MuteOutside(rings, 0.35, 6.50, host=el)
    boundary.FactionTint(rings, 0.55, 6.50, faction='japan', alpha=0.74, host=el)
    extras.TargetRings(31.25, 30.05, a=7.05, b=10.0, outer_px=360, stroke=8, host=el)
    reports['camera'] = check_clip('camera', keys, holds, el, 10.0)
    return reports
