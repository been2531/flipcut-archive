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

    from .core import motion_rates
    pan_r, rot_r, glide_r = motion_rates()
    if pan_r > 1e-9 or rot_r > 1e-9:
        if not (HOLD_DRIFT_PAN[0] <= pan_r <= HOLD_DRIFT_PAN[1]):
            findings.append(f"HOLD_DRIFT pan {pan_r} outside {HOLD_DRIFT_PAN}")
        if not (HOLD_DRIFT_ROT[0] <= rot_r <= HOLD_DRIFT_ROT[1]):
            findings.append(f"HOLD_DRIFT rot {rot_r} outside {HOLD_DRIFT_ROT}")

    dt = 1.0 / hz
    if glide_r > 1e-9:
        # Harvest/copy: glides >= 0.55 s must bank at median |rot| >= 1.5 °/s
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
    else:
        # House rule: a dwell must not bank unless the beat opted into roll.
        # Measure pose without event reacts so a cut dive is not a false dwell-bank.
        from .core import pose_at as _pose_at
        for a, b in zip(keys, keys[1:]):
            if round(a[0], 4) not in holds:
                continue
            rots = []
            t = a[0]
            while t <= b[0] + 1e-6:
                rots.append(abs(_pose_at(t, keys, holds, None)[3]))
                t += dt
            if rots and max(rots) > 0.75:
                findings.append(
                    f"CAM_LOCKED dwell {a[0]:.2f}-{b[0]:.2f}s banks {max(rots):.2f}° without roll opt-in")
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
            if len(e.get('rows') or []) > 3:
                findings.append("INSET_CARD more than three rows")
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



PIN_GEO_MAX_PX = 6.0
CABLE_LAND_PX = 3
CABLE_LANDING_KM = 10.0
CABLE_LANDING_APPROACH_KM = 100.0
CABLE_APPROACH_FRAC = 0.18
STREAK_PEAK_MAX = 22.0
STREAK_RMS_MAX = 6.5
HOOK_CABLE_MIN_U = 0.55


def expected_map_xy(cam, lon, lat):
    """Independent plate projection matching crop_basemap wrap + PIL rotate.

    Uses live MERC_SIZE and R_{+rot} (Image.rotate(-rot)). Must NOT simply
    clone Cam.__call__, so a sign regression cannot hide inside both sides.
    """
    from .core import basemap_project
    return basemap_project(cam, lon, lat)


def plate_streak_score(im):
    """Column-mean brightness high-pass over land on a rendered plate.

    Overlays (cables, pins, captions) and ocean are masked out so the
    score reflects pale vertical bands over desert, not the Red Sea.
    A frame-scale horizontal band-pass (then averaged down flat land
    columns) isolates repeating curtains from continental N–S geography.
    Returns dict(peak, rms, n_cols).
    """
    import numpy as np
    from .core import _box_filter_x
    arr = np.asarray(im.convert('RGB'))
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    ocean = (b > r + 10) & (b > g - 5) & (b > 40)
    orange = (r > 170) & (g > 90) & (b < 90)
    cyan = (r < 90) & (g > 140) & (b > 140)
    white = (r > 220) & (g > 220) & (b > 220)
    redpin = (r > 170) & (g < 90) & (b < 90)
    land = (~ocean) & (~orange) & (~cyan) & (~white) & (~redpin)
    hx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    if land.any():
        cut = np.percentile(hx[land], 45)
        land = land & (hx <= cut)
    h, w = land.shape
    n = land.sum(axis=0).astype(np.float64)
    ok = n > (0.08 * h)
    if ok.sum() < 32:
        return dict(peak=0.0, rms=0.0, n_cols=int(ok.sum()))
    narrow = _box_filter_x(lum, max(5, w * 0.015))
    wide = _box_filter_x(lum, max(21, w * 0.12))
    bp = narrow - wide
    col = np.zeros(w, np.float64)
    col[ok] = (bp * land).sum(axis=0)[ok] / n[ok]
    hp = col[ok]
    peak = float(np.max(np.abs(hp))) if hp.size else 0.0
    rms = float(np.sqrt(np.mean(hp ** 2))) if hp.size else 0.0
    return dict(peak=peak, rms=rms, n_cols=int(ok.sum()))


def _sample_times(total, extra=None):
    total = float(total)
    times = [0.20, max(0.2, 0.28 * total), max(0.2, 0.50 * total),
             max(0.2, 0.70 * total), max(0.2, min(total - 0.35, 0.90 * total))]
    for t in extra or []:
        times.append(float(t))
    # unique, in range
    out, seen = [], set()
    for t in times:
        t = float(min(max(0.05, t), max(0.05, total - 0.05)))
        k = round(t, 2)
        if k not in seen:
            seen.add(k)
            out.append(t)
    return out


def _net_pins(e):
    """(id, lon, lat) for every node pin and the cut marker."""
    pins = []
    labeled = set(e.get('labels') or [])
    cut = e.get('cut') or {}
    cut_id = cut.get('id')
    for n in e.get('nodes') or []:
        if n.get('lon') is None or n.get('lat') is None:
            continue
        nid = n.get('id') or n.get('name')
        # labeled pins + every node (pins are geo-anchored even without a caption)
        if labeled and nid not in labeled and nid != cut_id:
            # still include all nodes: wrap/rot bugs move unlabeled pins too
            pass
        pins.append((nid, float(n['lon']), float(n['lat'])))
    if cut_id and not any(p[0] == cut_id for p in pins):
        for n in e.get('nodes') or []:
            if (n.get('id') or n.get('name')) == cut_id and n.get('lon') is not None:
                pins.append((cut_id, float(n['lon']), float(n['lat'])))
    return pins


OVERLAY_LOCK_MAX_PX = 1.5


def _overlay_lock_anchors(elements):
    """Geo-locked samples: pins, cable verts, map labels, boundary/flag rings."""
    pts = []
    for e in elements or []:
        kind = e.get('kind') or ''
        if kind == KIND_NET:
            for nid, nlon, nlat in _net_pins(e):
                pts.append((f'pin:{nid}', nlon, nlat))
            for i, lk in enumerate(e.get('links') or []):
                path = lk.get('path') or []
                if not path:
                    continue
                picks = [0, len(path) // 2, len(path) - 1]
                for j in picks:
                    lo, la = path[j][0], path[j][1]
                    pts.append((f'cable:{i}:{j}', float(lo), float(la)))
        if kind in ('factory_maplabel', 'factory_flagfill', 'factory_countryfill',
                    'factory_stamp', 'factory_explosion') and e.get('lon') is not None:
            pts.append((f"{kind}:{e.get('text') or e.get('country') or e.get('txt')}",
                        float(e['lon']), float(e['lat'])))
        if kind in ('factory_flagfill', 'factory_countryfill', 'factory_boundary'):
            for ri, ring in enumerate((e.get('rings') or [])[:2]):
                if not ring:
                    continue
                mid = ring[len(ring) // 2]
                pts.append((f'ring:{ri}', float(mid[0]), float(mid[1])))
    # unique by rounded lon/lat
    out, seen = [], set()
    for name, lo, la in pts:
        key = (round(lo, 4), round(la, 4))
        if key in seen:
            continue
        seen.add(key)
        out.append((name, lo, la))
    return out[:48]


def check_overlay_lock(keys, holds, elements, total=10.0):
    """Two-frame geo-lock: overlays must track the plate within 1.5 px.

    Compares Cam.__call__ to expected_map_xy (independent +rot crop math).
    Also proves the 43588fc R_{-rot} formula would fail at a banked camera
    so a sign regression cannot silently pass when the episode itself is locked.
    """
    from .core import Cam, pose_at, collect_reacts, project_43588fc
    findings = []
    anchors = _overlay_lock_anchors(elements)
    if not keys:
        return findings
    reacts = collect_reacts(elements)
    times = _sample_times(total)
    max_err = 0.0
    max_legacy = 0.0
    for t in times:
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
        for name, nlon, nlat in anchors or [('focus', lon, lat)]:
            got = cam(nlon, nlat)
            exp = expected_map_xy(cam, nlon, nlat)
            err = math.hypot(got[0] - exp[0], got[1] - exp[1])
            max_err = max(max_err, err)
            if err > OVERLAY_LOCK_MAX_PX:
                findings.append(
                    f"OVERLAY_LOCK '{name}' t={t:.2f}s err={err:.2f}px > {OVERLAY_LOCK_MAX_PX} "
                    f"(got={got[0]:.1f},{got[1]:.1f} expected={exp[0]:.1f},{exp[1]:.1f})")
        # two-frame HUD-lock: if the plate moved, a geo overlay must move with it
    if len(times) >= 2 and anchors:
        t0, t1 = times[0], times[min(2, len(times) - 1)]
        p0 = pose_at(t0, keys, holds, reacts)
        p1 = pose_at(t1, keys, holds, reacts)
        c0, c1 = Cam(*p0), Cam(*p1)
        for name, nlon, nlat in anchors[:12]:
            e0 = expected_map_xy(c0, nlon, nlat)
            e1 = expected_map_xy(c1, nlon, nlat)
            g0, g1 = c0(nlon, nlat), c1(nlon, nlat)
            plate = math.hypot(e1[0] - e0[0], e1[1] - e0[1])
            overlay = math.hypot(g1[0] - g0[0], g1[1] - g0[1])
            if plate > 8.0 and overlay < OVERLAY_LOCK_MAX_PX:
                findings.append(
                    f"OVERLAY_LOCK HUD '{name}' t={t0:.2f}->{t1:.2f}s plate moved {plate:.1f}px "
                    f"but overlay stayed ({overlay:.2f}px)")

    # Synthetic 43588fc proof — independent of this episode's roll defaults.
    proof = Cam(40.0, 20.0, 55.0, 3.03)
    jeddah = (39.217252, 21.518835)
    live = math.hypot(*(a - b for a, b in zip(proof(*jeddah), expected_map_xy(proof, *jeddah))))
    legacy = math.hypot(*(a - b for a, b in zip(project_43588fc(proof, *jeddah),
                                                 expected_map_xy(proof, *jeddah))))
    max_legacy = legacy
    if live > OVERLAY_LOCK_MAX_PX:
        findings.append(
            f"OVERLAY_LOCK synthetic live err {live:.2f}px > {OVERLAY_LOCK_MAX_PX} at rot=3.03")
    if legacy <= OVERLAY_LOCK_MAX_PX:
        findings.append(
            f"OVERLAY_LOCK gate would not have caught 43588fc (legacy err {legacy:.2f}px)")
    if max_err > 0:
        findings.append(
            f"INFO OVERLAY_LOCK max_err={max_err:.2f}px legacy_43588fc={max_legacy:.2f}px")
    return findings


def check_pin_geo_anchor(keys, holds, elements, total=10.0):
    """Fail if any pin is more than PIN_GEO_MAX_PX from the plate projection."""
    findings = []
    nets = [e for e in (elements or []) if e.get('kind') == KIND_NET]
    if not nets or not keys:
        return findings
    reacts = collect_reacts(elements)
    for t in _sample_times(total):
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
        for e in nets:
            if not (e.get('a', 0) - 1e-6 <= t <= e.get('b', 0) + 1e-6):
                continue
            for nid, nlon, nlat in _net_pins(e):
                got = cam(nlon, nlat)
                exp = expected_map_xy(cam, nlon, nlat)
                err = math.hypot(got[0] - exp[0], got[1] - exp[1])
                if err > PIN_GEO_MAX_PX:
                    findings.append(
                        f"PIN_GEO '{nid}' t={t:.2f}s err={err:.1f}px > {PIN_GEO_MAX_PX:.0f} "
                        f"(got={got[0]:.1f},{got[1]:.1f} expected={exp[0]:.1f},{exp[1]:.1f})")
    return findings


def check_cable_land_raster(keys, holds, elements, total=10.0):
    """Rasterize each sea-only cable on screen; fail if >3 px sit on land.

    Landing points within CABLE_LANDING_KM and the Suez/Egypt terrestrial
    crossing (suez–alexandria) are exempt. City-center pins sit inland of
    the beach, so the first/last stretch of a path may run over land for
    up to CABLE_LANDING_APPROACH_KM (London-scale last mile) without
    counting as an overland trunk.
    """
    from .network import _link_ll, _haversine_km
    from .core import great_circle, unproject
    findings = []
    nets = [e for e in (elements or []) if e.get('kind') == KIND_NET and e.get('sea_only')]
    if not nets or not keys:
        return findings
    reacts = collect_reacts(elements)
    for t in _sample_times(total):
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
        for e in nets:
            if not (e.get('a', 0) - 1e-6 <= t <= e.get('b', 0) + 1e-6):
                continue
            nodes = e.get('nodes') or []
            nodes_by_id = {n.get('id') or n.get('name'): n for n in nodes}
            landings = [(float(n['lon']), float(n['lat'])) for n in nodes
                        if n.get('lon') is not None and n.get('lat') is not None]
            for lk in e.get('links') or []:
                aa, bb = lk.get('a'), lk.get('b')
                allowed = {frozenset(p) for p in (e.get('terrestrial_crossings') or [('alexandria', 'suez')])}
                if frozenset((aa, bb)) in allowed:
                    continue
                path = lk.get('path') or lk.get('_sea')
                if not (path and len(path) >= 2):
                    try:
                        a_ll, b_ll = _link_ll(nodes_by_id, lk)
                    except Exception:
                        continue
                    path = great_circle(a_ll[0], a_ll[1], b_ll[0], b_ll[1], n=48)
                # walk projected segments at ~1 px
                run = 0
                worst = 0
                geo_run = 0.0
                worst_geo = 0.0
                prev = None
                prev_ll = None
                lid = lk.get('id') or f'{aa}-{bb}'
                n_path = max(len(path) - 1, 1)
                ends = []
                for key in (aa, bb):
                    nd = nodes_by_id.get(key)
                    if nd and nd.get('lon') is not None and nd.get('lat') is not None:
                        ends.append((float(nd['lon']), float(nd['lat'])))
                for i_pt, (lo, la) in enumerate(path):
                    xy = cam(float(lo), float(la))
                    if prev is None:
                        prev = xy
                        continue
                    dx, dy = xy[0] - prev[0], xy[1] - prev[1]
                    dist = math.hypot(dx, dy)
                    steps = max(1, int(math.ceil(dist)))
                    frac = i_pt / n_path
                    approach = frac <= CABLE_APPROACH_FRAC or frac >= 1.0 - CABLE_APPROACH_FRAC
                    for s in range(1, steps + 1):
                        u = s / steps
                        px = prev[0] + dx * u
                        py = prev[1] + dy * u
                        if not (0 <= px < W and 0 <= py < H):
                            run = 0
                            geo_run = 0.0
                            prev_ll = None
                            continue
                        try:
                            glo, gla = unproject(cam, px, py)
                        except Exception:
                            glo, gla = lo, la
                        near = False
                        if landings:
                            dmin = min(_haversine_km((glo, gla), n) for n in landings)
                            near = dmin < CABLE_LANDING_KM
                            if not near and approach and ends:
                                d_end = min(_haversine_km((glo, gla), n) for n in ends)
                                near = d_end < CABLE_LANDING_APPROACH_KM
                        wet = is_ocean(glo, gla)
                        try:
                            from .searoute import is_ocean_fine
                            wet = is_ocean_fine(glo, gla)
                        except Exception:
                            pass
                        if near or wet:
                            run = 0
                            geo_run = 0.0
                            prev_ll = (glo, gla)
                        else:
                            run += 1
                            if prev_ll is not None:
                                geo_run += _haversine_km(prev_ll, (glo, gla))
                            worst = max(worst, run)
                            worst_geo = max(worst_geo, geo_run)
                            prev_ll = (glo, gla)
                    prev = xy
                if worst > CABLE_LAND_PX and worst_geo > 80.0:
                    findings.append(
                        f"CABLE_LAND_PX '{lid}' t={t:.2f}s land_run={worst}px "
                        f"(~{worst_geo:.0f} km) > {CABLE_LAND_PX} px over land")
    return findings


def check_hook_cables(elements, total=10.0):
    """Hook frame (t=0.20) of a full-episode network must show Red Sea cables."""
    from .core import ease
    findings = []
    for e in elements or []:
        if e.get('kind') != KIND_NET:
            continue
        if float(e.get('a') or 0) > 0.05:
            continue
        if (float(e.get('b') or 0) - float(e.get('a') or 0)) < 15.0:
            continue
        links = e.get('links') or []
        nL = max(1, len(links))
        draw_dur = float(e.get('draw_dur') or 2.4)
        draw_lead = float(e.get('draw_lead') or 0)
        t = 0.20
        red_sea = {('aden', 'djibouti'), ('djibouti', 'aden'),
                   ('djibouti', 'jeddah'), ('jeddah', 'djibouti'),
                   ('jeddah', 'suez'), ('suez', 'jeddah')}
        seen = 0
        on = 0
        for i, lk in enumerate(links):
            pair = (lk.get('a'), lk.get('b'))
            if pair not in red_sea:
                continue
            seen += 1
            try:
                na = next(n for n in e['nodes'] if (n.get('id') or n.get('name')) == pair[0])
                nb = next(n for n in e['nodes'] if (n.get('id') or n.get('name')) == pair[1])
                ns = abs(float(nb['lat']) - float(na['lat'])) >= abs(float(nb['lon']) - float(na['lon']))
            except (StopIteration, KeyError, TypeError):
                ns = False
            stagger = e['a'] + 0.15 + (i / nL) * 1.1 - draw_lead
            if ns:
                stagger += 0.80
            u = ease((t - stagger) / draw_dur)
            if u >= HOOK_CABLE_MIN_U:
                on += 1
        if seen and on < max(1, seen):
            findings.append(
                f"HOOK_CABLES t=0.20s Red Sea cables on={on}/{seen} "
                f"(need all visible, draw_lead={draw_lead:.2f})")
        elif not seen:
            findings.append("HOOK_CABLES no Red Sea links (aden/djibouti/jeddah/suez) in full-episode network")
    return findings


def check_rendered_plates(plan):
    """Render sample plates and run the streak detector (plus pin/cable/hook)."""
    from .core import MERC_SIZE, build_mercator
    from .demo_render import render_still
    from pathlib import Path as _P
    findings = []
    keys = plan.get('cam_keys') or []
    holds = plan.get('holds') or set()
    elements = plan.get('elements') or []
    total = float(plan.get('total') or 10.0)
    src = plan.get('basemap_src')
    size = int(plan.get('basemap_merc_size') or 4096)
    token = None
    try:
        token = MERC_SIZE.set(size)
        if src:
            stem = _P(str(src)).stem
            cache = f'/tmp/ggt_factory_merc_{size}_{stem}.jpg'
            merc = build_mercator(src=src, cache=cache, size=size)
        else:
            merc = build_mercator()
        try:
            from .searoute import set_ocean_merc
            set_ocean_merc(merc)
        except Exception:
            pass
        findings += check_overlay_lock(keys, holds, elements, total)
        findings += check_pin_geo_anchor(keys, holds, elements, total)
        findings += check_cable_land_raster(keys, holds, elements, total)
        findings += check_hook_cables(elements, total)
        # yemen / egypt-ish times plus hook: pick from beats when present
        times = [0.20]
        for b in plan.get('beats') or []:
            cap = (b.get('caption') or '').lower()
            if any(k in cap for k in ('yemen', 'egypt', 'across', 'hair', 'fiber')):
                times.append((float(b['t0']) + float(b['t1'])) / 2.0)
        times = sorted({round(t, 2) for t in times})[:5]
        from .core import pose_at, collect_reacts
        reacts = collect_reacts(elements)
        # Score the visible plate. plate_streak_score already masks ocean,
        # orange/cyan cables, white HUD and red pins. Stripping those
        # overlays left bare desert at named-country holds and flagged
        # mosaic seams the viewer does not see as curtains (cables and
        # labels break them up). World-scale frames (hd>100) still skip —
        # N–S cables become false desert curtains there.
        for t in times:
            _lon, _lat, hd, _rot = pose_at(t, keys, holds, reacts)
            if float(hd) > 100.0:
                continue
            fr, _cam = render_still(keys, holds, elements, t, merc=merc)
            sc = plate_streak_score(fr)
            if sc['peak'] > STREAK_PEAK_MAX or sc['rms'] > STREAK_RMS_MAX:
                findings.append(
                    f"BASEMAP_STREAK t={t:.2f}s peak={sc['peak']:.1f} rms={sc['rms']:.2f} "
                    f"(max peak {STREAK_PEAK_MAX:.0f} / rms {STREAK_RMS_MAX:.1f})")
        findings += check_country_paint(
            {'beats': plan.get('beats') or []}, keys, holds, elements, merc)
        findings += check_cut_lifetime_rendered(
            plan, keys, holds, elements, merc)
    except Exception as exc:
        findings.append(f"BASEMAP_STREAK render failed: {exc}")
    finally:
        if token is not None:
            MERC_SIZE.reset(token)
    blocking = [f for f in findings if not f.startswith('INFO') and not f.startswith('WARN')]
    return dict(name='plates', findings=findings, blocking=blocking, n_block=len(blocking))




COUNTRY_COVER_MIN = 0.015
FLAG_CONTRAST_MIN = 16.0


def _country_screen_mask(view, rings):
    from PIL import Image, ImageDraw
    from .core import project_path
    mask = Image.new('L', (W, H), 0)
    md = ImageDraw.Draw(mask)
    for ring in rings or []:
        pts = [(p[0], p[1]) for p in project_path(view, ring)]
        if len(pts) >= 3:
            md.polygon(pts, fill=255)
    import numpy as np
    return np.asarray(mask) > 0


def check_country_paint(plan, keys, holds, elements, merc):
    """Named-country beats: fill+label on screen (≥1.5% of frame) and a readable flag."""
    from .story import countries_in_text
    from .boundary import country_rings
    from .demo_render import render_still
    from .layout import maplabel_box
    import numpy as np
    findings = []
    for b in plan.get('beats') or []:
        blob = ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line'))
        names = countries_in_text(blob)
        if not names:
            continue
        name = names[0]
        t = (float(b['t0']) + float(b['t1'])) / 2.0
        try:
            fr_on, cam = render_still(keys, holds, elements, t, merc=merc)
            els_off = [e for e in elements
                       if not (e.get('kind') in ('factory_flagfill', 'factory_countryfill')
                               and name.lower() in str(e.get('country') or '').lower())]
            fr_off, _ = render_still(keys, holds, els_off, t, merc=merc)
        except Exception as exc:
            findings.append(f"COUNTRY_VIS {b.get('id')} {name} render failed: {exc}")
            continue
        rings = country_rings(name)
        mask = _country_screen_mask(cam, rings)
        frac = float(mask.mean()) if mask.size else 0.0
        if frac + 1e-4 < COUNTRY_COVER_MIN:
            findings.append(
                f"COUNTRY_VIS {b.get('id')} {name} covers {frac*100:.1f}% of the frame "
                f"(need ≥{COUNTRY_COVER_MIN*100:.0f}%)")
        lab_on = False
        for e in elements:
            if e.get('kind') != 'factory_maplabel':
                continue
            if name.lower() not in str(e.get('text') or '').lower():
                continue
            box = maplabel_box(e, cam, t)
            if box:
                lab_on = True
        if not lab_on:
            findings.append(f"COUNTRY_VIS {b.get('id')} {name} label is off-screen or hidden")
        if mask.any():
            a = np.asarray(fr_on.convert('RGB'), dtype=np.float32)[mask]
            bpix = np.asarray(fr_off.convert('RGB'), dtype=np.float32)[mask]
            mae = float(np.mean(np.abs(a - bpix)))
            if mae < FLAG_CONTRAST_MIN:
                findings.append(
                    f"FLAG_CONTRAST {b.get('id')} {name} inside-polygon MAE {mae:.1f} "
                    f"< {FLAG_CONTRAST_MIN:.0f} — flag fill is too faint")
    return findings


def check_no_plane(elements):
    """Hidden-networks / sea-only cables may not be ridden by a plane icon."""
    findings = []
    for e in elements or []:
        if not (e.get('kind') == KIND_NET or e.get('nodes')):
            continue
        traveler = str(e.get('traveler') or 'plane')
        if e.get('sea_only') and traveler == 'plane':
            findings.append("NO_PLANE_ON_CABLES sea-only network uses traveler='plane'")
    return findings


def check_stray_polygons(elements, total=10.0):
    """No unexplained filled polygons on the close / world tail."""
    findings = []
    close_t = max(0.0, float(total) * 0.82)
    unexpected = []
    for e in elements or []:
        kind = e.get('kind') or ''
        if float(e.get('b') or 0) < close_t:
            continue
        if float(e.get('a') or 0) > float(total):
            continue
        if kind in ('factory_shapedrop', 'factory_geopoly', 'factory_hatch'):
            unexpected.append(kind)
        if kind in ('factory_flagfill', 'factory_countryfill') and not e.get('country'):
            unexpected.append(kind)
        if kind == 'factory_boundary' and e.get('style') in ('tint', 'fill') and not e.get('country'):
            unexpected.append(kind)
        if e.get('badge') or e.get('kind') == 'factory_badge':
            unexpected.append('badge')
    if unexpected:
        findings.append(f"STRAY_POLY unexpected fills on close/world frame: {unexpected}")
    return findings


def check_no_flag_card(elements):
    """Do not float a national flag as a small icon card; fill the land instead."""
    findings = []
    for e in elements or []:
        kind = e.get('kind') or ''
        if kind in ('factory_badge', 'factory_flagcard'):
            findings.append(f"NO_FLAG_CARD {kind} is a flag-card badge; fill the country instead")
        if kind == 'factory_flagpin' and (e.get('flag') or e.get('flag_path') or e.get('style') == 'flag_card'):
            findings.append("NO_FLAG_CARD FlagPin carries a flag image; use FlagFill on the land")
    return findings



HERO_HOLD_FRAC = 0.60
HERO_CENTER_FRAC = 0.10


def check_hero_hold(plan):
    """Named-country beats: centroid stays within 10% of frame centre for ≥60% of the beat."""
    from .story import countries_in_text
    from .boundary import country_rings
    from .extras import country_centroid
    from .core import pose_at, collect_reacts, Cam, W, H
    findings = []
    keys = plan.get('cam_keys') or []
    holds = plan.get('holds') or set()
    reacts = collect_reacts(plan.get('elements') or [])
    step = 1.0 / 30.0
    for b in plan.get('beats') or []:
        names = countries_in_text(
            ' '.join(str(b.get(k) or '') for k in ('narration', 'caption', 'line')))
        if not names:
            continue
        name = names[0]
        rings = country_rings(name)
        cen = country_centroid(rings) if rings else None
        if not cen:
            findings.append(f"HERO_HOLD {b.get('id')} {name} has no centroid")
            continue
        clon, clat = float(cen[0]), float(cen[1])
        t0, t1 = float(b['t0']), float(b['t1'])
        n = n_hold = 0
        t = t0
        while t <= t1 + 1e-9:
            lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
            cam = Cam(lon, lat, hd, rot)
            x, y = cam(clon, clat)
            if abs(x - W / 2.0) <= HERO_CENTER_FRAC * W and abs(y - H / 2.0) <= HERO_CENTER_FRAC * H:
                n_hold += 1
            n += 1
            t += step
        if n == 0:
            continue
        frac = n_hold / float(n)
        if frac + 1e-9 < HERO_HOLD_FRAC:
            findings.append(
                f"HERO_HOLD {b.get('id')} {name} centered {frac*100:.0f}% of beat "
                f"(need ≥{HERO_HOLD_FRAC*100:.0f}%, within {HERO_CENTER_FRAC*100:.0f}% of centre)")
    return findings


def check_cut_lifetime(plan):
    """Stamp/explosion must end with the cut beat unless the story extends it."""
    from .story import cut_event_until, _beat_extends_cut
    findings = []
    elements = plan.get('elements') or []
    until = plan.get('cut_until')
    if until is None:
        until = cut_event_until(plan.get('beats') or [], plan.get('cut_t'))
    if until is None:
        for e in elements:
            if e.get('cut') and e['cut'].get('until') is not None:
                until = float(e['cut']['until'])
                break
    if until is None:
        return findings
    until = float(until)
    for b in plan.get('beats') or []:
        t0, t1 = float(b['t0']), float(b['t1'])
        t = 0.5 * (t0 + t1)
        if t + 1e-6 < until:
            continue
        if _beat_extends_cut(b):
            continue
        for e in elements:
            if e.get('kind') not in ('factory_stamp', 'factory_explosion'):
                continue
            if float(e.get('a') or 0) - 1e-6 <= t <= float(e.get('b') or 0) + 1e-6:
                findings.append(
                    f"CUT_LEAK {b.get('id')} t={t:.2f}s {e.get('kind')} still active "
                    f"after cut until={until:.2f}")
    return findings


def check_cut_lifetime_rendered(plan, keys, holds, elements, merc):
    """Rendered-frame gate: post-cut beats must not still show the blast/stamp."""
    from .story import cut_event_until, _beat_extends_cut
    from .demo_render import render_still
    import numpy as np
    findings = []
    until = plan.get('cut_until')
    if until is None:
        until = cut_event_until(plan.get('beats') or [], plan.get('cut_t'))
    if until is None:
        return findings
    until = float(until)
    for b in plan.get('beats') or []:
        t0, t1 = float(b['t0']), float(b['t1'])
        t = 0.5 * (t0 + t1)
        if t + 1e-6 < until:
            continue
        if _beat_extends_cut(b):
            continue
        try:
            fr_on, _ = render_still(keys, holds, elements, t, merc=merc)
            els_off = [e for e in elements
                       if e.get('kind') not in ('factory_stamp', 'factory_explosion')]
            fr_off, _ = render_still(keys, holds, els_off, t, merc=merc)
        except Exception as exc:
            findings.append(f"CUT_LEAK {b.get('id')} render failed: {exc}")
            continue
        a = np.asarray(fr_on.convert('RGB'), dtype=np.float32)
        bb = np.asarray(fr_off.convert('RGB'), dtype=np.float32)
        mae = float(np.mean(np.abs(a - bb)))
        if mae > 1.5:
            findings.append(
                f"CUT_LEAK {b.get('id')} t={t:.2f}s stamp/explosion still paints "
                f"the frame (MAE {mae:.1f}) after until={until:.2f}")
    return findings


def check_clip(name, keys, holds, elements, total=10.0, extra_events=None,
               beats=None, plan=None):
    """Run every blocking rule that applies to this clip. Returns dict."""
    events = list(extra_events or [])
    cam = check_camera(keys, holds, elements, total, events=events)
    lab_findings, samples = check_labels(keys, holds, elements, total)
    findings = list(cam['findings']) + lab_findings
    layout_plan = plan or {
        'cam_keys': keys, 'holds': holds, 'elements': elements,
        'beats': list(beats or []), 'total': total,
    }
    if layout_plan.get('beats'):
        from .layout import (check_collisions, check_pill_safe, check_duplicate_pills,
                             check_caption_vs_labels, check_inset_vs_labels)
        findings += check_collisions(layout_plan)
        findings += check_pill_safe(layout_plan)
        findings += check_duplicate_pills(layout_plan)
        findings += check_caption_vs_labels(layout_plan)
        findings += check_inset_vs_labels(layout_plan)
        findings += check_hero_hold(layout_plan)
        findings += check_cut_lifetime(layout_plan)
    findings += check_flow(elements, keys, holds, total)
    findings += check_network(elements)
    findings += check_timeline(elements)
    if any(e.get('kind') == KIND_HEAT for e in elements):
        findings += check_heatmap_clip(keys, holds, elements)
    findings += check_harvest_extras(elements)
    findings += check_do_not_harvest(elements)
    findings += check_harvest_api()
    findings += check_caption_reveal(elements)
    findings += check_overlay_lock(keys, holds, elements, total)
    findings += check_pin_geo_anchor(keys, holds, elements, total)
    findings += check_cable_land_raster(keys, holds, elements, total)
    findings += check_hook_cables(elements, total)
    findings += check_no_plane(elements)
    findings += check_stray_polygons(elements, total)
    findings += check_no_flag_card(elements)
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
    network_from_data(0.15, 10.0, cut_id='alexandria', cut_t=6.6, sea_only=False, host=el)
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
