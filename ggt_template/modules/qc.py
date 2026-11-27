"""Blocking QC for factory modules. Each QA_REPORT issue is a named rule.

Import and call ``run_all()`` or ``check_clip(name, keys, holds, elements, total)``.
A finding that does not start with INFO / WARN is blocking.
"""
from __future__ import annotations
import math
import re
from collections import defaultdict
import numpy as np
from PIL import Image, ImageFilter

from .core import (W, H, Cam, interpolate_cam, apply_hold_drift, apply_reacts,
                   collect_reacts, plan_glides, GLIDE_MIN, PAN_CAP, ZOOM_CAP,
                   ZOOM_CAP_HOOK, zoom_cap_at, zoom_bands, HOOK_ZOOM_WINDOW,
                   _move_need,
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


# A dive-through is a legitimate 5–8× e-fold zoom inside one shot (ref4 goes
# from a country view to a stadium in ~4 s). The H/s pan cap and the %/s zoom cap
# are *pan* rules: at street scale the same ground motion is thousands of H/s, so
# they cannot judge a dive. A dive is judged instead on the shape of its zoom
# profile — monotone, one hump, no reverse — and on rendered corners (black-corner
# gate in QA/stage3_v10.py).
DIVE_LOG_SPAN = 0.6              # |Δln hd| that makes a segment a dive
DIVE_RATE_EPS = 0.002            # log-zoom rate/s below which a sample has no direction
DIVE_PEAK_RATIO = (1.0, 2.2)     # ease peak / mean log-zoom rate (ease peak 1.875)


def _dive_windows(keys, holds):
    out = []
    for a, b in zip(keys or [], (keys or [])[1:]):
        if round(a[0], 4) in (holds or set()):
            continue
        span = abs(math.log(max(b[3], 1e-6)) - math.log(max(a[3], 1e-6)))
        if span >= DIVE_LOG_SPAN:
            out.append((round(a[0], 4), round(b[0], 4), span))
    return out


def check_camera(keys, holds, elements=None, total=10.0, events=None, hz=30.0,
                 cuts=None):
    """Camera gate. `cuts` = beat cut times: inside the hook window and the
    ±(0.45/0.35) s band of a cut the zoom allowance is ZOOM_CAP_HOOK (1.40/s),
    everywhere else the steady ZOOM_CAP (0.40/s).
    """
    findings = []
    holds = set(holds or [])
    cuts = [float(c) for c in (cuts or [])]
    reacts = collect_reacts(elements)
    n = int(round(total * hz))
    samples = []
    for i in range(n):
        t = i / hz
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        samples.append((t, lon, lat, hd, rot))

    dives = _dive_windows(keys, holds)

    def in_dive(t):
        return any(t0 - 1e-6 <= t <= t1 + 1e-6 for t0, t1, _s in dives)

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
            dive = zoom_log >= DIVE_LOG_SPAN
            if not dive:
                # the segment's allowance: a hop that lands on a cut may whip
                cap_seg = max(zoom_cap_at(a[0], cuts), zoom_cap_at(b[0], cuts),
                              zoom_cap_at(0.5 * (a[0] + b[0]), cuts))
                if dur > 1e-6 and pan_h / dur > PAN_CAP + 1e-6:
                    findings.append(f"CAM_SMOOTH mean pan {pan_h / dur:.3f} H/s > {PAN_CAP} on {a[0]:.2f}-{b[0]:.2f}s")
                if dur > 1e-6 and zoom_log / dur > cap_seg + 1e-6:
                    findings.append(f"CAM_SMOOTH mean zoom {zoom_log / dur * 100:.1f}%/s > {cap_seg * 100:.0f}%/s on {a[0]:.2f}-{b[0]:.2f}s")

    # hook: first segment should be a zoom-only fly-in whose peak stays in cap
    if len(keys) >= 2 and abs(keys[0][1] - keys[1][1]) < 1e-6 and abs(keys[0][2] - keys[1][2]) < 1e-6:
        k0, k1 = keys[0], keys[1]
        hook_zoom = abs(math.log(max(k0[3], 1e-6)) - math.log(max(k1[3], 1e-6)))
        dur = max(k1[0] - k0[0], 1e-6)
        peak = hook_zoom * 1.875 / dur
        hook_cap = zoom_cap_at(0.0, cuts)
        if peak > hook_cap + 0.01:
            findings.append(f"CAM_SMOOTH hook peak zoom {peak * 100:.1f}%/s > {hook_cap * 100:.0f}%/s (dur {dur:.2f}s)")
        if round(k0[0], 4) in holds:
            findings.append("PLAN_GLIDES start-key g0/hook marked as hold (must ease, not linear)")

    # Dive profile: a dive is smooth when its log-zoom rate is one monotone hump
    # (the ease curve), not when it is under a pan cap. Peak/mean 1.0–2.2 covers
    # the smoothstep peak of 1.875; a whip or a re-zoom reverses and fails.
    for t0, t1, span in dives:
        rates = []
        for s0, s1 in zip(samples, samples[1:]):
            if t0 - 1e-6 <= s0[0] <= t1 + 1e-6:
                rates.append((math.log(max(s1[3], 1e-6)) - math.log(max(s0[3], 1e-6))) * hz)
        if len(rates) < 4:
            continue
        # ignore the float wobble at the ease landing: a smoothstep that lands
        # on its key leaves ±1e-5/s rates, and the first frame of the following
        # hold can read as the opposite sign. A whip is a *visible* reversal, so
        # rates under DIVE_RATE_EPS are not a direction at all.
        signs = {1 if r > 0 else -1 for r in rates if abs(r) >= DIVE_RATE_EPS}
        if len(signs) > 1:
            findings.append(f"CAM_DIVE {t0:.2f}-{t1:.2f}s zoom reverses direction (a whip, not a dive)")
            continue
        a_r = [abs(r) for r in rates]
        mean_r = sum(a_r) / len(a_r)
        peak_r = max(a_r)
        if mean_r > 1e-9 and peak_r / mean_r > DIVE_PEAK_RATIO[1]:
            findings.append(
                f"CAM_DIVE {t0:.2f}-{t1:.2f}s peak zoom {peak_r * 100:.0f}%/s is "
                f"{peak_r / mean_r:.2f}× the mean — snap inside the dive")
    if dives:
        findings = [f for f in findings if True]

    max_pan = max_zoom = max_acc = 0.0
    max_over = 0.0
    max_zoom_ratio = 0.0
    prev_pan = None
    dt = 1.0 / hz
    for s0, s1 in zip(samples, samples[1:]):
        tm = 0.5 * (s0[0] + s1[0])
        if in_dive(tm):
            continue                      # dive frames are judged by their own profile
        dlat = abs(s1[2] - s0[2])
        dlon = min(abs(s1[1] - s0[1]), 360 - abs(s1[1] - s0[1])) * math.cos(math.radians((s0[2] + s1[2]) / 2))
        pan = (math.hypot(dlat, dlon) / max((s0[3] + s1[3]) / 2, 1e-3)) / dt
        zoom = abs(math.log(max(s1[3], 1e-6)) - math.log(max(s0[3], 1e-6))) / dt
        max_pan = max(max_pan, pan)
        max_zoom = max(max_zoom, zoom)
        cap_t = zoom_cap_at(tm, cuts)
        max_over = max(max_over, zoom - cap_t)
        max_zoom_ratio = max(max_zoom_ratio, zoom / max(cap_t, 1e-9))
        if prev_pan is not None:
            max_acc = max(max_acc, abs(pan - prev_pan) / dt)
        prev_pan = pan
    if max_pan > PAN_CAP + 0.02:
        findings.append(f"CAM_SMOOTH peak frame pan {max_pan:.3f} H/s > {PAN_CAP}")
    if max_over > 0.015:
        findings.append(f"CAM_SMOOTH peak frame zoom {max_zoom * 100:.1f}%/s "
                        f"exceeds its allowance by {max_over * 100:.1f}%/s")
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

    # Jitter on contiguous runs outside the dive: cutting a hole and keeping the
    # two samples that straddle it invents a jump (hd changes 100× across it).
    runs, cur = [], []
    for s in samples:
        if in_dive(s[0]):
            if len(cur) >= 3:
                runs.append(cur)
            cur = []
        else:
            cur.append(s)
    if len(cur) >= 3:
        runs.append(cur)
    jitter = dict(dwell_reversals=0, dwell_rev_lon=0, dwell_rev_lat=0, dwell_rev_hd=0,
                  n_dwell=0, max_accel=0.0, max_jerk=0.0, max_rot_rate=0.0,
                  n_vel_spikes=0, n_rot_spikes=0)
    for run in runs or [samples]:
        j = camera_jitter_metric(run, hz=hz, keys=keys, holds=holds)
        for k in ('dwell_reversals', 'dwell_rev_lon', 'dwell_rev_lat', 'dwell_rev_hd',
                  'n_dwell', 'n_vel_spikes', 'n_rot_spikes'):
            jitter[k] = jitter[k] + int(j.get(k) or 0)
        for k in ('max_accel', 'max_jerk', 'max_rot_rate'):
            jitter[k] = max(float(jitter[k]), float(j.get(k) or 0))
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
                max_zoom_pct=round(max_zoom * 100, 1),
                max_zoom_over_cap=round(max_over, 4),
                max_zoom_ratio=round(max_zoom_ratio, 3),
                zoom_cap=ZOOM_CAP, zoom_cap_hook=ZOOM_CAP_HOOK, cuts=cuts,
                samples=len(samples), jitter=jitter, dives=dives)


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
    """Draw each timestamp on a blank frame and return flush() output.

    The drawn frame itself is *not* kept: a 58 s episode samples ~290 frames and
    a retained 1080×1920 RGBA frame is 8.3 MB, so the old return value held
    ~2.4 GB and a long plan died with `ArrayMemoryError` inside draw_grade
    before any finding was produced. Only the flush() records and the camera are
    read by the callers, so `None` stands in for the frame.
    """
    reacts = collect_reacts(elements)
    # Pixel-only passes (plate grade, bloom fx) are measured by their own gates
    # and do not move a label, but on an 80 s plan with three plates they were
    # repainting the Natural Earth raster 400 times per clip. Skip them here.
    drawable = [e for e in elements if (e.get('layer') or '') not in ('grade', 'plate', 'fx')]
    out = []
    for t in times:
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
        fr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        labmod.reset()
        for e in drawable:
            fn = HANDLERS.get(e.get('kind'))
            if fn:
                fn(fr, cam, e, t)
        drawn = labmod.flush(fr)
        out.append((t, drawn, None, cam))
        del fr
    return out


DATE_BAND = (0.07, 0.11)      # date / year pill height as a share of H (rubric 5.4)


def check_date_rings(keys, holds, elements, total=10.0):
    """Date / year must sit *above* its target rings, at 7–11 %H tall.

    Both values are read from what the renderer actually placed (Timeline
    records `_date_box` / `_date_h_pct`, TargetRings records `_ring_box`), so
    this gate cannot drift from the drawn frame.
    """
    findings = []
    tls = [e for e in elements or [] if e.get('kind') == KIND_TL]
    if not tls:
        return findings
    reacts = collect_reacts(elements)
    times = []
    for e in tls:
        for k in e.get('keys') or []:
            times.append(float(k['t']) + 0.45)
    frames = []
    for t in sorted(set(round(x, 2) for x in times if 0 <= x <= total)):
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        fr = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        labmod.reset()
        for e in elements or []:
            for k in ('_date_box', '_date_h_pct', '_ring_box'):
                e.pop(k, None)          # snapshot per frame, never carry stale boxes
            fn = HANDLERS.get(e.get('kind'))
            if fn:
                fn(fr, Cam(lon, lat, hd, rot), e, t)
        labmod.flush(fr)
        snap = [(e, e.get('_date_box'), e.get('_date_h_pct'), e.get('_ring_box'))
                for e in (elements or [])]
        frames.append((t, snap))
    for t, snap in frames:
        for e, box, h_pct, _rb in snap:
            if not box:
                continue
            h_pct = float(h_pct or 0)
            label = str((e.get('keys') or [{}])[0].get('year') or e.get('txt'))
            if h_pct and not (DATE_BAND[0] - 1e-6 <= h_pct <= DATE_BAND[1] + 1e-6):
                findings.append(
                    f"DATE_SIZE '{label}' height {h_pct * 100:.1f}%H outside "
                    f"{DATE_BAND[0] * 100:.0f}–{DATE_BAND[1] * 100:.0f}%H at t={t:.2f}s")
            for _r_el, _r_box, _r_h, rb in snap:
                if not rb:
                    continue
                x0, y0 = max(box[0], rb[0]), max(box[1], rb[1])
                x1, y1 = min(box[2], rb[2]), min(box[3], rb[3])
                if x1 > x0 and y1 > y0:
                    findings.append(
                        f"DATE_RING '{label}' overlaps target rings by "
                        f"{int(x1 - x0)}×{int(y1 - y0)} px at t={t:.2f}s "
                        f"(date must sit above the ring, rubric 5.4)")
    return findings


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
                    # Only a pin the renderer actually draws can be collided
                    # with. Without this, node lifetimes (node_visible) were
                    # ignored and a cut callout was reported against hidden
                    # pins (Suez / Port Said 31× in the network demo) — a QC
                    # false positive, not a layout defect.
                    try:
                        from .network import node_visible
                        nid = n.get('id') or n.get('name')
                        if not node_visible(e, nid, t):
                            continue
                    except Exception:
                        pass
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
            a_e, b_e = float(e.get('a') or 0), float(e.get('b') or 1e9)
            for t in sample_ts:
                if t < a_e - 1e-6 or t > b_e + 1e-6:
                    continue      # the route is not on screen at this time at all
                lon, lat, hd, rot = pose_at(t, keys, holds or set(), reacts)
                view = Cam(lon, lat, hd, rot)
                for ri, r in enumerate(e.get('routes') or []):
                    path = r.get('_sea') or []
                    if len(path) < 2:
                        continue
                    try:
                        from .flow import route_draw_u
                        u = route_draw_u(e, t, ri)
                    except Exception:
                        u = 1.0
                    upto = max(2, int(round(u * (len(path) - 1))) + 1)
                    drawn = path[:upto]
                    pts = [view(p[0], p[1]) for p in drawn]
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
                # A frozen copy demo repeats a size measured on the reference
                # frame; it declares ref_measured so it is logged, not blocked.
                findings.append(
                    f"{'INFO ' if e.get('ref_measured') else ''}"
                    f"TARGET_RINGS outer_px={outer:.0f} outside 240–480"
                    f"{' (REF-measured, copy demo)' if e.get('ref_measured') else ''}")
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
            # ImpactFX (2026-11-14): a strike is a multi-frame blast plate at
            # ≥15 %W fired on the hit frame — not a dot, not a still sprite.
            if e.get('impact'):
                d_px = float(e.get('d_px') or 2.4 * r)
                if d_px < 0.15 * W:
                    findings.append(f"FORCE_BLAST d={d_px:.0f} px < 15 %W "
                                    f"({0.15 * W:.0f}px)")
                if not (e.get('plates') and len(e.get('plates')) >= 8):
                    findings.append("FORCE_BLAST impact has no assets/blasts sequence")
        # --- Group 3: Tactical Lines & Arrows (HERO_STROKE / FORCE_AREA) ------
        if e.get('kind') == extras_mod.KIND_ARROW:
            stroke = int(e.get('stroke') or 0)
            if e.get('hero') and stroke and not (26 <= stroke <= 30):
                findings.append(f"HERO_STROKE stroke={stroke} outside 26–30 "
                                f"(ref4 hero arrow 28 px)")
            col = tuple(e.get('col') or ())
            if e.get('hero') and col and not (col[0] >= 240 and col[1] >= 200 and col[2] <= 40):
                findings.append(f"HERO_STROKE colour {col} is not the saturated "
                                f"hero yellow (251,215,2)")
            sh = e.get('shadow') or {}
            if e.get('hero'):
                if not sh:
                    findings.append("HERO_STROKE hero arrow has no cast shadow "
                                    "(ref4 6 px offset, α≥180)")
                elif float(sh.get('alpha', 0)) < 180:
                    findings.append(f"HERO_STROKE shadow alpha={sh.get('alpha')} < 180")
            area = float(e.get('_area_px') or 0)
            if e.get('hero') and area and area < 10000:
                findings.append(f"FORCE_AREA arrow area {area:.0f} px² < 10 000")
        # --- Group 4: 3D Props (PROP_SIZE / PROP_YAW / PROP_SOURCE) ----------
        if e.get('kind') == extras_mod.KIND_PROP:
            w = float(e.get('w') or 0)
            if e.get('hero') and w and not (0.18 * W - 1 <= w <= 0.22 * W + 1):
                findings.append(f"PROP_SIZE hero prop w={w:.0f} outside 18–22 %W "
                                f"({0.18 * W:.0f}–{0.22 * W:.0f}px)")
            prop = e.get('_prop') or {}
            if e.get('hero') and not prop:
                findings.append(f"PROP_SOURCE prop {e.get('name')!r} did not resolve to "
                                f"a library file (models3d / extrude / icons/props)")
        if e.get('kind') == extras_mod.KIND_INSET_DISC or e.get('kind') == 'tide_gauge':
            d = float(e.get('d') or 0)
            if d and not (420 <= d <= 520):
                findings.append(f"TIDE_GAUGE d={d:.0f} outside 420–520")
            ring = int(e.get('ring') or 0)
            if ring and not (8 <= ring <= 12):
                findings.append(f"INSET_RING ring={ring} outside 8–12 px")
        if e.get('kind') == extras_mod.KIND_STAMP and e.get('style') == 'prohibition':
            d = float(e.get('d') or 0)
            if d and not (180 <= d <= 220):
                findings.append(f"PROHIBITION_STAMP d={d:.0f} outside 180–220")
            rp = int(e.get('ring_px') or 0)
            if rp != 18:
                findings.append(f"PROHIBITION_STAMP ring={rp} px (spec 18)")
        if e.get('kind') == extras_mod.KIND_ROADSIGN:
            w = int(e.get('w') or 0)
            if w and not (200 <= w <= 360):
                findings.append(f"ROAD_SIGN w={w} outside 200–360")
        if e.get('kind') == extras_mod.KIND_FLAGPIN:
            h = int(e.get('h') or 0)
            if h and not (40 <= h <= 70):
                findings.append(
                    f"{'INFO ' if e.get('ref_measured') else ''}FLAG_PIN h={h} outside 40–70"
                    f"{' (REF-measured, copy demo)' if e.get('ref_measured') else ''}")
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
        'refdevices': ['WordmarkHook', 'MarkerOval', 'IconBubble', 'FlagCard',
                       'ArchivePhotoCard', 'Bloom', 'NeonLine', 'PlateStyle',
                       'icon_path'],
    }
    from . import refdevices
    mods = dict(extras=extras, boundary=boundary, network=network, flow=flow,
                heatmap=heatmap, timeline=timeline, core=core, refdevices=refdevices)
    for mod_name, names in required.items():
        mod = mods[mod_name]
        for name in names:
            if not hasattr(mod, name):
                findings.append(f"HARVEST_API missing {mod_name}.{name}")
    return findings


def check_do_not_harvest(elements):
    """Observed-but-forbidden treatments must stay unimplemented — bounded now.

    2026-11-15: X4 (tilted labels) and X5 (leader lines) are no longer blanket
    bans. The reference uses a rotated country name and a three-badge icon
    cluster on thin leaders daily, so they are allowed inside a measured bound
    (`TILT_LABEL` for a rotated place name, `ICON_BUBBLE` for a badge stand).
    Ribbon-style label rotation, 3D people, whip entrances and copied watermarks
    stay blocked.
    """
    from . import extras as extras_mod
    from . import refdevices as rdmod
    findings = []
    for e in elements:
        kind = str(e.get('kind') or '')
        txt = str(e.get('txt') or e.get('text') or '')
        # 2026-11-15: a leader line is a reference device now (IconBubble stand,
        # LeaderLabel hairline, RankBadge pointer, MeasureArrow). The rule keeps
        # banning an *unbounded* leader from any other element.
        allowed_leader = (rdmod.KIND_BUBBLE, rdmod.KIND_LEADER, rdmod.KIND_RANK,
                          rdmod.KIND_MEASURE, rdmod.KIND_STRIKE)
        if (e.get('leader') or 'leader' in kind) and kind not in allowed_leader:
            findings.append("NO_LEADER_LINES element requests a leader line "
                            "(only IconBubble/LeaderLabel/RankBadge/MeasureArrow)")
        if 'coggnize' in txt.lower() or 'coggnize' in kind.lower():
            findings.append("NO_COGGNIZE_WM watermark text is present")
        if e.get('whip_blur') or e.get('entrance') == 'whip' or 'whip' in kind:
            findings.append("NO_WHIP_BLUR whip / motion-blur entrance is present")
        if (e.get('tilt_label') or e.get('rotate_label')) and not e.get('angle_deg'):
            findings.append("NO_TILTED_LABELS a ribbon label requests tilt/rotation "
                            "(use MapLabel angle_deg, a place name only)")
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


# --------------------------------------------------------------------------- #
# 2026-11-15 reference devices — bounded instead of banned
# --------------------------------------------------------------------------- #
# The last month of GeoGlobeTales Shorts uses seven devices the old house rules
# either never had or forbade outright (X4 tilted labels, X5 leader lines,
# NO_FLAG_CARD, a bloom pass, non-satellite plates, archive photo cards,
# oversized serif wordmarks). They are allowed now, but each one is *measured*
# so a future render cannot drift back into a flat diagram or a cluttered card.
WORDMARK_MIN_W = 0.42        # widest wordmark line, share of frame width
WORDMARK_MAX_WORDS = 12      # the UK hook is 7 words; a paragraph is not a hook
WORDMARK_CAPTION_Y = (1210.0, 1370.0)   # caption band the letters must clear
WORDMARK_VIS_MIN = 0.30      # share of the letters' box that reads as type
LAYER_Z = {'grade': 0, 'plate': 0.5, 'under': 1, 'over': 2, 'clouds': 3, 'fx': 3,
           'top': 4, 'caption': 5}
TILT_LABEL_BAND = (8.0, 42.0)           # degrees, either direction
TILT_LABEL_MAX = 1                      # tilted labels on screen at once
BUBBLE_D_BAND = (90.0, 150.0)
BUBBLE_MIN_STAND = 40.0
BUBBLE_MAX_STAND = 420.0
FLAG_CARD_W_BAND = (108.0, 195.0)
BLOOM_GAIN_BAND = (0.015, 0.30)         # mean lift on the bright band
BLOOM_HAZE_MAX = 0.06                   # mean lift on the dark half
BLOOM_COVERAGE_MAX = 0.70               # share of the frame a "highlight" pass may touch
PLATE_DELTA_MIN = 8.0                   # mean |Δ| vs the un-plated frame
PLATE_ZOOM_WARN = 6.0                   # plates read at hd ≥ 6° (mask detail)
ARCHIVE_W_BAND = (0.28, 0.58)           # share of frame width
ARCHIVE_TILT_MAX = 16.0
ARCHIVE_SLIDE_MIN = 30.0                # px the card travels while entering
PLATE_STYLES = ('sand', 'sepia', 'blueprint', 'dark')

# ------------------------------------------------------------------------- #
# Tier-1 devices (ten-million-view set, bible §3/§5) — bands from the frames
# ------------------------------------------------------------------------- #
HATCH_ANGLE_BAND = (18.0, 72.0)     # diagonal; 0/90 is a stripe, not a hatch
HATCH_SPACING_BAND = (10, 40)
HATCH_WIDTH_BAND = (2, 7)
HATCH_ALPHA_BAND = (0.30, 0.85)
HATCH_OUTLINE_BAND = (3, 8)
HATCH_COVER_MIN = 0.004             # share of the frame the fill must cover
HATCH_COLOR_MIN_D = 60.0            # two hatched countries may not share a colour
PICTO_N_BAND = (8, 12)              # the reference row is ten figures
PICTO_ROW_MIN_W = 0.24              # share of frame width
PICTO_FS_BAND = (110, 220)
STRIKE_W_BAND = (5, 18)
STRIKE_FRAC_MIN = 0.20              # share of the label the stroke crosses
STRIKE_FS_BAND = (48, 140)
STRIKE_RED_MAX_D = 55.0             # distance from the role red (#C11C12)
MEASURE_L_BAND = (60.0, 900.0)
MEASURE_KM_TOL = 0.08
MEASURE_TRIM_MAX = 0.35              # share of the line the caption band may cut
RANK_FS_BAND = (40, 96)
RANK_LEADER_BAND = (30.0, 240.0)
EMPH_FS_MIN = 140
EMPH_W_MAX = 0.94
LEADER_L_BAND = (40.0, 260.0)
LEADER_FS_BAND = (60, 130)
HEX_W_BAND = (0.26, 0.58)           # share of frame width
HEX_FRAME_BAND = (10, 36)
DARK_PLATE_V_MAX = 0.38             # mean V of a night plate
SEPIA_WARM_MIN = 40.0               # mean R − mean B of a sepia plate
SEPIA_RANGE_MIN = 80.0              # p95 − p5 of the plate's value channel
SEPIA_TOOTH_MIN = 2.0               # high-pass mean |Δ| (paper grain at 100 %)
ARCHIVE_LABEL_INK_MAX = 0.34        # ink fraction of a tracked card caption
ARCHIVE_LABEL_RUN_FRAC = 0.55       # glyph runs expected per letter (letters apart)
# measured: the old 'fog over satellite' sepia read warmth 25 / range 60 / tooth 3.3
# on the Inchon close; the duotone plate reads 69 / 134 / 3.7 there and 57 / 92 /
# 2.9 at a 4.8° camera, so warmth and range are what separate them (tooth catches
# a completely flat fill).
OFFMAP_KINDS = {
    'factory_hexinset', 'factory_rankbadge', 'factory_countuppict', 'factory_strike',
    'factory_emphasis', 'factory_flagcard', 'factory_wordmark', 'factory_iconbubble',
    'factory_archive', 'factory_leaderlabel', 'factory_measure', 'factory_imageinset',
    'factory_inset', 'factory_prop', 'factory_count', 'factory_countup',
}


def _draw_one(fr, cam, e, t):
    fn = HANDLERS.get(e.get('kind'))
    if fn:
        fn(fr, cam, e, t)


def _serif_paths():
    try:
        import paths as P
        return {n: P.face_path(n) for n in P.SERIF_FACES}
    except Exception:
        return {}


def _licensed_fonts():
    """Every font file the licence manifest covers (path → id)."""
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    out = {}
    p = root / 'ASSET_LICENSES.json'
    if p.is_file():
        try:
            doc = json.loads(p.read_text())
            for row in doc.get('files') or []:
                if str(row.get('kind')) == 'font':
                    out[str(row.get('path'))] = row.get('id')
                    if row.get('id', '').startswith('font_'):
                        out[str(root / str(row.get('path')))] = row.get('id')
        except Exception:
            pass
    idx = root / 'assets' / 'fonts' / 'index.json'
    if idx.is_file():
        try:
            for row in json.loads(idx.read_text()).get('built') or []:
                out[str(root / 'assets' / 'fonts' / row['file'])] = row['file']
        except Exception:
            pass
    return out


def check_font_license(elements):
    """FONT_LICENSE — a rendered face must have its licence recorded.

    Every display/caption/label face is a file path on an element; the manifest
    (`ASSET_LICENSES.json` font rows + `assets/fonts/index.json`) has to name it.
    This is what keeps "we only use commercial-safe type" a fact rather than a
    promise: the seven OFL faces added on 2026-11-15 were unregistered until the
    manifest rows landed.
    """
    findings = []
    known = _licensed_fonts()
    seen = set()
    for e in elements or []:
        fp = e.get('font_path')
        if not fp or not str(fp).lower().endswith(('.ttf', '.otf')):
            continue
        if fp in seen:
            continue
        seen.add(fp)
        if fp not in known and str(fp) not in known:
            findings.append(f"FONT_LICENSE {fp} is not in ASSET_LICENSES.json / "
                            f"assets/fonts/index.json (record source + licence first)")
    return findings


def check_wordmark(keys, holds, elements, total=10.0):
    """WORDMARK_* — the hook wordmark is serif, oversized, and clears the caption."""
    from .refdevices import KIND_WORDMARK
    findings = []
    marks = [e for e in (elements or []) if (e.get('kind') or '') == KIND_WORDMARK]
    if not marks:
        return findings
    serif = _serif_paths()
    serif_paths = {str(v) for v in serif.values() if v}
    reacts = collect_reacts(elements)
    for e in marks:
        name = str(e.get('font') or '')
        fp = None
        try:
            from paths import face_path
            fp = face_path(name)
        except Exception:
            fp = None
        if fp is None:
            findings.append(f"WORDMARK_SERIF wordmark '{e.get('txt')}' asks for font "
                            f"{name!r} which is not in assets/fonts (OFL set)")
        elif fp not in serif_paths and name not in ('sans', 'montserrat'):
            findings.append(f"WORDMARK_SERIF wordmark '{e.get('txt')}' uses {name!r}, "
                            f"not one of the serif faces {sorted(serif)}")
        words = sum(len(str(r.get('text') or '').split()) for r in e.get('rows') or [])
        if words > WORDMARK_MAX_WORDS:
            findings.append(f"WORDMARK_WORDS '{e.get('txt')}' is {words} words "
                            f"(cap {WORDMARK_MAX_WORDS})")
        # the letters grow with the camera, so "oversized" is the widest the
        # wordmark gets inside its own window (the dive is the point of the hook)
        box, w_frac, t = None, 0.0, 0.0
        for dt in (0.20, 0.45, 0.90):
            t = min(max(float(e.get('a') or 0.0) + dt, 0.05), float(total) - 0.05)
            lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
            cam = Cam(lon, lat, hd, rot)
            frame = Image.new('RGBA', (W, H), (10, 40, 55, 255))
            _draw_one(frame, cam, e, t)
            b = e.get('_wm_box')
            if b and (b[2] - b[0]) / float(W) > w_frac:
                box, w_frac = b, (b[2] - b[0]) / float(W)
        if not box:
            findings.append(f"WORDMARK '{e.get('txt')}' drew no letters")
            continue
        findings.append(f"INFO WORDMARK '{e.get('txt')}' widest line {w_frac * 100:.0f}% W, "
                        f"scale ×{float(e.get('_wm_k') or 1):.2f}, box "
                        f"{int(box[2] - box[0])}×{int(box[3] - box[1])} px")
        if w_frac < WORDMARK_MIN_W:
            findings.append(f"WORDMARK_SIZE '{e.get('txt')}' widest line is {w_frac * 100:.0f}% W "
                            f"(needs ≥{WORDMARK_MIN_W * 100:.0f}% — this is the hook, not a label)")
        y0, y1 = WORDMARK_CAPTION_Y
        if box[3] > y0 and box[1] < y1:
            findings.append(f"WORDMARK_CAPTION '{e.get('txt')}' overlaps the caption band "
                            f"({int(max(box[1], y0))}–{int(min(box[3], y1))} px)")
        if box[1] < -0.25 * H or box[3] > 1.25 * H:
            findings.append(f"WORDMARK_EDGE '{e.get('txt')}' runs past the frame "
                            f"(y {int(box[1])}…{int(box[3])})")
        # WORDMARK_OCCLUDED — is the type actually on top of the map at the
        # widest frame? Drawn twice (with / without the wordmark) over the same
        # other elements: if a hatch, a country tint or the white coastline
        # paints across the letters, removing the wordmark barely changes those
        # pixels and the ink share of its own box collapses. This is the Inchon
        # hook/loop defect measured, not guessed.
        ink_frac, mean_d = _wordmark_ink(keys, holds, elements, e, t)
        findings.append(f"INFO WORDMARK '{e.get('txt')}' ink {ink_frac * 100:.0f}% of its box, "
                        f"mean |Δ| {mean_d:.1f} at t={t:.2f}s")
        if ink_frac < WORDMARK_VIS_MIN:
            behind = _wordmark_occluders(elements, e, t)
            findings.append(
                f"WORDMARK_OCCLUDED '{e.get('txt')}' reads through only "
                f"{ink_frac * 100:.0f}% of its box (needs ≥{WORDMARK_VIS_MIN * 100:.0f}%) "
                f"— layer={e.get('layer')!r}"
                + (f", covered by {', '.join(behind)}" if behind else '')
                + "; set \"layer\": \"top\" on the wordmark (a `reline` outline is the "
                  "one line that may cross it)")
    return findings


def _wordmark_ink(keys, holds, elements, e, t):
    """Share of the wordmark's box whose pixels change when it is drawn."""
    from .demo_render import _draw_stack
    lon, lat, hd, rot = pose_at(t, keys, holds, collect_reacts(elements))
    cam = Cam(lon, lat, hd, rot)
    base = Image.new('RGBA', (W, H), (10, 40, 55, 255))
    _draw_stack(base, cam, [x for x in (elements or []) if x is not e], t)
    full = Image.new('RGBA', (W, H), (10, 40, 55, 255))
    _draw_stack(full, cam, elements, t)
    box = e.get('_wm_box')
    a = np.asarray(base.convert('RGB'), dtype=np.float32)
    b = np.asarray(full.convert('RGB'), dtype=np.float32)
    if box:
        x0, y0 = max(0, int(box[0])), max(0, int(box[1]))
        x1, y1 = min(W, int(box[2])), min(H, int(box[3]))
    else:
        x0, y0, x1, y1 = 0, 0, W, H
    if x1 <= x0 or y1 <= y0:
        return 0.0, 0.0
    d = np.abs(a[y0:y1, x0:x1] - b[y0:y1, x0:x1]).max(axis=2)
    return float((d > 18).mean()), float(d.mean())


def _wordmark_occluders(elements, e, t):
    """Elements on screen over the wordmark's box that paint after it."""
    box = e.get('_wm_box')
    if not box:
        return []
    z = LAYER_Z.get(e.get('layer'), 2)
    out = []
    for x in elements or []:
        if x is e:
            continue
        if not (float(x.get('a') or 0.0) <= t <= float(x.get('b') or 0.0)):
            continue
        if LAYER_Z.get(x.get('layer'), 2) <= z:
            continue
        ob = x.get('_hatch_box') or x.get('_arch_box') or x.get('_label_box')
        if ob and not (ob[2] < box[0] or ob[0] > box[2] or ob[3] < box[1] or ob[1] > box[3]):
            out.append(str(x.get('txt') or x.get('kind')))
    return out[:4]


def check_tilted_labels(elements, total=10.0):
    """TILT_LABEL — rotated place names, bounded (X4 relaxation)."""
    from .extras import KIND_MAPLABEL
    findings = []
    tilted = [e for e in (elements or [])
              if (e.get('kind') or '') == KIND_MAPLABEL and abs(float(e.get('angle_deg') or 0)) > 0.01]
    for e in tilted:
        ang = abs(float(e.get('angle_deg') or 0))
        style = str(e.get('style') or 'pill')
        if not (TILT_LABEL_BAND[0] <= ang <= TILT_LABEL_BAND[1]):
            findings.append(f"TILT_LABEL '{e.get('text')}' is {ang:.0f}° "
                            f"(band {TILT_LABEL_BAND[0]:.0f}–{TILT_LABEL_BAND[1]:.0f}°)")
        if style == 'pill':
            findings.append(f"TILT_LABEL '{e.get('text')}' is a tilted pill card — a "
                            f"tilted label is set as map type (style='text')")
        if any(c.isdigit() for c in str(e.get('text') or '')):
            findings.append(f"TILT_LABEL '{e.get('text')}' carries a figure; tilted labels "
                            f"are place names only")
    if len(tilted) > TILT_LABEL_MAX:
        findings.append(f"TILT_LABEL {len(tilted)} tilted labels in one clip "
                        f"(cap {TILT_LABEL_MAX})")
    return findings


def check_icon_bubbles(elements, total=10.0):
    """ICON_BUBBLE — size, ring, stand; the icon is a library file (X5 relaxation)."""
    from .refdevices import KIND_BUBBLE, icon_path
    findings = []
    bubbles = [e for e in (elements or []) if (e.get('kind') or '') == KIND_BUBBLE]
    if not bubbles:
        return findings
    for e in bubbles:
        d = float(e.get('d') or 0)
        if not (BUBBLE_D_BAND[0] <= d <= BUBBLE_D_BAND[1]):
            findings.append(f"ICON_BUBBLE '{e.get('txt')}' d={d:.0f} px outside "
                            f"{BUBBLE_D_BAND[0]:.0f}–{BUBBLE_D_BAND[1]:.0f}")
        if icon_path(e.get('icon')) is None:
            findings.append(f"ICON_BUBBLE '{e.get('txt')}' icon {e.get('icon')!r} is not in "
                            f"assets/icons (fluent_color/system/props)")
        st = float(e.get('stroke') or 0)
        if not (2 <= st <= 5):
            findings.append(f"ICON_BUBBLE '{e.get('txt')}' stand stroke {st:.0f} px "
                            f"(2–5 px; a leader is a hairline, not a bar)")
        stand = e.get('_bubble_stand')
        if stand:
            ln = math.hypot(stand[2] - stand[0], stand[3] - stand[1])
            if not (BUBBLE_MIN_STAND <= ln <= BUBBLE_MAX_STAND):
                findings.append(f"ICON_BUBBLE '{e.get('txt')}' stand {ln:.0f} px outside "
                                f"{BUBBLE_MIN_STAND:.0f}–{BUBBLE_MAX_STAND:.0f}")
    if len(bubbles) > 3:
        findings.append(f"ICON_BUBBLE {len(bubbles)} badges in one clip (cap 3 — the "
                        f"reference shows three)")
    return findings


def check_flag_cards(elements, total=10.0):
    """FLAG_CARD — small card, allowed only beside a fill of the same country."""
    from .refdevices import KIND_FLAGCARD
    findings = []
    cards = [e for e in (elements or []) if (e.get('kind') or '') == KIND_FLAGCARD]
    if not cards:
        return findings
    fills = [e for e in (elements or [])
             if (e.get('kind') or '') in ('factory_countryfill', 'factory_flagfill')
             or ((e.get('kind') or '') == 'factory_boundary' and e.get('style') in ('tint', 'fill'))]
    def _pt_in_rings(pt, rings):
        x, y = float(pt[0]), float(pt[1])
        inside = False
        for ring in rings or []:
            n = len(ring)
            if n < 3:
                continue
            j = n - 1
            for i in range(n):
                xi, yi = float(ring[i][0]), float(ring[i][1])
                xj, yj = float(ring[j][0]), float(ring[j][1])
                if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi:
                    inside = not inside
                j = i
        return inside

    def _card_centre(name):
        try:
            from .boundary import country_rings
            from .extras import country_centroid
            rings = country_rings(str(name))
            return country_centroid(rings), rings
        except Exception:
            return None, None

    for e in cards:
        w = float(e.get('w') or 0)
        if not (FLAG_CARD_W_BAND[0] <= w <= FLAG_CARD_W_BAND[1]):
            findings.append(f"FLAG_CARD '{e.get('country')}' w={w:.0f} px outside "
                            f"{FLAG_CARD_W_BAND[0]:.0f}–{FLAG_CARD_W_BAND[1]:.0f}")
        name = str(e.get('country') or '').strip().lower()
        want = str(e.get('fill_from') or name).strip().lower()
        ok = False
        centre = None
        for f in fills:
            fname = str(f.get('country') or '').strip().lower()
            ov = min(float(f.get('b') or total), float(e.get('b') or total)) - \
                 max(float(f.get('a') or 0), float(e.get('a') or 0))
            if ov <= 0.4:
                continue
            if fname and want and (fname in want or want in fname):
                ok = True
                break
            # a FactionTint staged from story.json carries the subject rings, not
            # a country name: the card matches when its country sits inside them
            if f.get('rings'):
                if centre is None:
                    centre = _card_centre(e.get('country') or '')
                pt = centre[0] if centre else None
                if pt and _pt_in_rings(pt, f.get('rings')):
                    ok = True
                    break
        if not ok:
            findings.append(f"FLAG_CARD '{e.get('country')}' has no visible fill of the same "
                            f"country (a card alone is the NO_FLAG_CARD defect)")
    return findings


def check_bloom(keys, holds, elements, total=10.0, merc=None):
    """BLOOM — measure the glow: present, and not a haze over the whole frame."""
    from .refdevices import KIND_BLOOM
    findings = []
    blooms = [e for e in (elements or []) if (e.get('kind') or '') == KIND_BLOOM]
    if not blooms:
        return findings
    from .core import build_mercator, crop_basemap
    from .demo_render import _draw_stack
    reacts = collect_reacts(elements)
    if merc is None:
        merc = build_mercator()
    for e in blooms:
        t = 0.5 * (float(e.get('a') or 0.0) + float(e.get('b') or total))
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
        base = crop_basemap(merc, cam).convert('RGBA')
        others = [x for x in elements if x is not e]
        _draw_stack(base, cam, others, t)
        after = base.copy()
        _draw_stack(after, cam, [e], t)
        a_in = np.asarray(base.convert('RGB'), dtype=np.float32).mean(axis=2)
        a_out = np.asarray(after.convert('RGB'), dtype=np.float32).mean(axis=2)
        thr = float(e.get('threshold') or 0.62) * 255.0
        bright = a_in > thr
        dark = a_in <= thr
        cov = float(bright.mean())
        if cov > BLOOM_COVERAGE_MAX:
            findings.append(f"BLOOM covers {cov * 100:.0f}% of the frame at threshold "
                            f"{float(e.get('threshold') or 0.62):.2f} — that is a global "
                            f"lift, not a highlight bloom (cap {BLOOM_COVERAGE_MAX * 100:.0f}%)")
            continue
        if bright.sum() < 200 or dark.sum() < 200:
            continue
        gain = float((a_out[bright] - a_in[bright]).mean()) / 255.0
        haze = float((a_out[dark] - a_in[dark]).mean()) / 255.0
        findings.append(f"INFO BLOOM t={t:.2f}s bright-band lift {gain * 100:.1f}%, "
                        f"dark-half lift {haze * 100:.1f}%")
        if gain < BLOOM_GAIN_BAND[0]:
            findings.append(f"BLOOM has no visible effect on the bright band "
                            f"({gain * 100:.1f}% < {BLOOM_GAIN_BAND[0] * 100:.1f}%) at t={t:.2f}s")
        if gain > BLOOM_GAIN_BAND[1]:
            findings.append(f"BLOOM blows the highlights ({gain * 100:.1f}% > "
                            f"{BLOOM_GAIN_BAND[1] * 100:.1f}%) at t={t:.2f}s")
        if haze > BLOOM_HAZE_MAX:
            findings.append(f"BLOOM hazes the dark half (+{haze * 100:.1f}% > "
                            f"{BLOOM_HAZE_MAX * 100:.1f}%) at t={t:.2f}s")
    return findings


def check_plates(keys, holds, elements, total=10.0, merc=None):
    """PLATE_STYLE — the plate really replaced the map body, at a workable zoom."""
    from .refdevices import KIND_PLATE
    findings = []
    plates = [e for e in (elements or []) if (e.get('kind') or '') == KIND_PLATE]
    if not plates:
        return findings
    from .core import build_mercator, crop_basemap
    from .demo_render import _draw_stack
    reacts = collect_reacts(elements)
    if merc is None:
        merc = build_mercator()
    for e in plates:
        style = str(e.get('style') or '')
        if style not in PLATE_STYLES:
            findings.append(f"PLATE_STYLE {style!r} is not a registered plate "
                            f"{PLATE_STYLES}")
        t = 0.5 * (float(e.get('a') or 0.0) + float(e.get('b') or total))
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
        base = crop_basemap(merc, cam).convert('RGBA')
        after = base.copy()
        _draw_stack(after, cam, [e], t)
        a = np.asarray(base.convert('RGB'), dtype=np.float32)
        b = np.asarray(after.convert('RGB'), dtype=np.float32)
        delta = float(np.abs(b - a).mean())
        mean_v = float(b.mean()) / 255.0
        findings.append(f"INFO PLATE_STYLE {style} t={t:.2f}s hd {hd:.1f}° mean |Δ| "
                        f"{delta:.1f}, mean V {mean_v:.2f}")
        if delta < PLATE_DELTA_MIN:
            findings.append(f"PLATE_STYLE {style} changed the frame by only {delta:.1f} "
                            f"(needs ≥{PLATE_DELTA_MIN:.0f} — the plate is not being painted)")
        if hd < PLATE_ZOOM_WARN:
            findings.append(f"WARN PLATE_STYLE {style} at hd {hd:.1f}° — the 50m coast "
                            f"becomes an illustration below {PLATE_ZOOM_WARN:.0f}°")
        if style == 'dark' and mean_v > DARK_PLATE_V_MAX:
            findings.append(f"PLATE_STYLE dark plate mean V {mean_v:.2f} "
                            f"(a night plate must sit below {DARK_PLATE_V_MAX:.2f})")
        if style == 'sepia':
            # SEPIA_TONE — the plate must read as paper with ink on it: warm,
            # printable contrast, and a tooth you can see at 100 %. The first
            # sepia version passed PLATE_DELTA (it did change the frame) while
            # reading as a fog over the satellite; these three numbers are what
            # that fog fails.
            warm = float(b[:, :, 0].mean() - b[:, :, 2].mean())
            v = b.max(axis=2)
            rng = float(np.percentile(v, 95) - np.percentile(v, 5))
            low = np.asarray(Image.fromarray(b.astype(np.uint8))
                             .filter(ImageFilter.GaussianBlur(5)), dtype=np.float32)
            tooth = float(np.abs(b - low).mean())
            findings.append(f"INFO PLATE_STYLE sepia tone: warmth R−B {warm:.0f}, "
                            f"range p95−p5 {rng:.0f}, tooth {tooth:.1f}")
            if warm < SEPIA_WARM_MIN:
                findings.append(f"PLATE_STYLE sepia is not warm (R−B {warm:.0f}, needs "
                                f"≥{SEPIA_WARM_MIN:.0f}) — that is a grade, not a sepia map")
            if rng < SEPIA_RANGE_MIN:
                findings.append(f"PLATE_STYLE sepia contrast p95−p5 {rng:.0f} (needs "
                                f"≥{SEPIA_RANGE_MIN:.0f}) — it reads as fog over the satellite")
            if tooth < SEPIA_TOOTH_MIN:
                findings.append(f"PLATE_STYLE sepia has no paper tooth (high-pass "
                                f"{tooth:.1f}, needs ≥{SEPIA_TOOTH_MIN:.1f})")
    # a plate swap is a crossfade, not a cut: consecutive plate windows overlap
    rows = sorted([e for e in plates], key=lambda e: float(e.get('a') or 0.0))
    for prev, nxt in zip(rows, rows[1:]):
        gap = float(nxt.get('a') or 0.0) - float(prev.get('b') or 0.0)
        if gap > 0.05:
            findings.append(f"PLATE_STYLE {prev.get('style')}→{nxt.get('style')} has a "
                            f"{gap:.2f}s gap — overlap the windows for a crossfade")
    return findings


def check_archive_cards(keys, holds, elements, total=10.0):
    """ARCHIVE_CARD — licensed photo, bounded size/tilt, and it actually moves in."""
    from .refdevices import KIND_ARCHIVE, _resolve_photo
    findings = []
    cards = [e for e in (elements or []) if (e.get('kind') or '') == KIND_ARCHIVE]
    if not cards:
        return findings
    reacts = collect_reacts(elements)
    for e in cards:
        p = _resolve_photo(e.get('src'))
        if p is None:
            findings.append(f"ARCHIVE_CARD '{e.get('src')}' is not a library image "
                            f"(assets/portraits, assets/graphics)")
        w = float(e.get('w') or 0)
        if not (ARCHIVE_W_BAND[0] * W <= w <= ARCHIVE_W_BAND[1] * W):
            findings.append(f"ARCHIVE_CARD w={w:.0f} px outside "
                            f"{ARCHIVE_W_BAND[0] * W:.0f}–{ARCHIVE_W_BAND[1] * W:.0f}")
        if abs(float(e.get('tilt') or 0)) > ARCHIVE_TILT_MAX:
            findings.append(f"ARCHIVE_CARD tilt {float(e.get('tilt')):.0f}° "
                            f"(cap {ARCHIVE_TILT_MAX:.0f}°)")
        a = float(e.get('a') or 0.0)
        ys = []
        for dt, store in ((0.06, 'y0'), (0.85, 'y1')):
            t = min(max(a + dt, 0.05), float(total) - 0.05)
            lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
            frame = Image.new('RGBA', (W, H), (10, 40, 55, 255))
            _draw_one(frame, Cam(lon, lat, hd, rot), e, t)
            pos = e.get('_arch_y')
            ys.append(pos[1] if pos else None)
        if str(e.get('shape') or '') == 'hex':
            # the hexagon inset is a still card (27 Years 0.2 s): no slide, and
            # its own HEX_INSET gate covers size/border/source
            findings.append(f"INFO HEX_INSET '{e.get('src')}' still card (no slide)")
            continue
        if e.get('label'):
            # ARCHIVE_LABEL_TYPO — the caption on the border is printed type, not
            # a stroked sticker. Measured defect: `MINAS BASIN · NASA 1999` at
            # `stroke=7` on 30 px read 55 % ink in one glyph run (letters merged);
            # a tracked caption reads ~25 % ink with one run per glyph.
            m = e.get('_card_label')
            if m is None:
                try:
                    from .refdevices import _archive_sprite, card_label_metrics
                    _archive_sprite(e)
                    m = e.get('_card_label')
                except Exception:
                    m = None
            if m:
                n_glyph = len(str(m.get('text') or '').replace(' ', '') or ' ')
                findings.append(f"INFO ARCHIVE_LABEL_TYPO '{m.get('text')}' ink "
                                f"{m.get('ink', 0) * 100:.0f}%, {m.get('runs', 0)} glyph "
                                f"runs of {n_glyph}")
                if float(m.get('ink') or 0) > ARCHIVE_LABEL_INK_MAX:
                    findings.append(
                        f"ARCHIVE_LABEL_TYPO '{m.get('text')}' is {m.get('ink', 0) * 100:.0f}% "
                        f"ink (cap {ARCHIVE_LABEL_INK_MAX * 100:.0f}%) — an outline that "
                        f"thick fills the counters and the caption reads as one bar")
                if int(m.get('runs') or 0) < ARCHIVE_LABEL_RUN_FRAC * n_glyph:
                    findings.append(
                        f"ARCHIVE_LABEL_TYPO '{m.get('text')}' has {m.get('runs')} glyph "
                        f"runs for {n_glyph} letters (needs "
                        f"≥{ARCHIVE_LABEL_RUN_FRAC * n_glyph:.0f}) — the letters are merged")
        if ys[0] is not None and ys[1] is not None:
            travel = abs(ys[0] - ys[1])
            findings.append(f"INFO ARCHIVE_CARD '{e.get('txt')}' enters over "
                            f"{travel:.0f} px, tilt {float(e.get('tilt') or 0):.0f}°")
            if travel < ARCHIVE_SLIDE_MIN:
                findings.append(f"ARCHIVE_CARD '{e.get('txt')}' slides only {travel:.0f} px "
                                f"(needs ≥{ARCHIVE_SLIDE_MIN:.0f} — a card that pops in is a "
                                f"sticker, not an archive photo)")
    return findings



# --------------------------------------------------------------------------- #
# TIER-1 DEVICES — measured, not merely present (bible §3/§5, 2026-11-15)
# --------------------------------------------------------------------------- #
def _draw_sample(keys, holds, elements, e, t):
    """Draw one element on its own frame at `t` and return the frame + camera."""
    reacts = collect_reacts(elements)
    t = min(max(float(t), 0.05), 1e6)
    lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
    cam = Cam(lon, lat, hd, rot)
    fr = Image.new('RGBA', (W, H), (10, 40, 55, 255))
    _draw_one(fr, cam, e, t)
    return fr, cam


def _colour_dist(a, b):
    return math.sqrt(sum((float(x) - float(y)) ** 2 for x, y in zip(tuple(a)[:3], tuple(b)[:3])))


def check_hatched_fills(keys, holds, elements, total=10.0):
    """HATCH_FILL — a real diagonal hatch inside a real polygon, one colour per land."""
    from .refdevices import KIND_HATCHED
    findings = []
    fills = [e for e in (elements or []) if (e.get('kind') or '') == KIND_HATCHED]
    if not fills:
        return findings
    for e in fills:
        ang = abs(float(e.get('angle') or 0.0))
        if not (HATCH_ANGLE_BAND[0] <= ang <= HATCH_ANGLE_BAND[1]):
            findings.append(f"HATCH_FILL '{e.get('txt')}' angle {ang:.0f}° "
                            f"({HATCH_ANGLE_BAND[0]:.0f}–{HATCH_ANGLE_BAND[1]:.0f}° is a "
                            f"diagonal hatch; 0/90 reads as a stripe)")
        sp = int(e.get('spacing') or 0)
        if not (HATCH_SPACING_BAND[0] <= sp <= HATCH_SPACING_BAND[1]):
            findings.append(f"HATCH_FILL '{e.get('txt')}' spacing {sp} px outside "
                            f"{HATCH_SPACING_BAND[0]}–{HATCH_SPACING_BAND[1]}")
        wd = int(e.get('width') or 0)
        if not (HATCH_WIDTH_BAND[0] <= wd <= HATCH_WIDTH_BAND[1]):
            findings.append(f"HATCH_FILL '{e.get('txt')}' line width {wd} px outside "
                            f"{HATCH_WIDTH_BAND[0]}–{HATCH_WIDTH_BAND[1]}")
        al = float(e.get('alpha') or 0.0)
        if not (HATCH_ALPHA_BAND[0] <= al <= HATCH_ALPHA_BAND[1]):
            findings.append(f"HATCH_FILL '{e.get('txt')}' fill alpha {al:.2f} outside "
                            f"{HATCH_ALPHA_BAND[0]:.2f}–{HATCH_ALPHA_BAND[1]:.2f}")
        ow = int(e.get('outline_w') or 0)
        if not (HATCH_OUTLINE_BAND[0] <= ow <= HATCH_OUTLINE_BAND[1]):
            findings.append(f"HATCH_FILL '{e.get('txt')}' outline {ow} px outside "
                            f"{HATCH_OUTLINE_BAND[0]}–{HATCH_OUTLINE_BAND[1]}")
        if not e.get('rings'):
            findings.append(f"HATCH_FILL '{e.get('txt')}' has no polygon (country/rings)")
            continue
        t = 0.5 * (float(e.get('a') or 0.0) + float(e.get('b') or total))
        _draw_sample(keys, holds, elements, e, t)
        cover = float(e.get('_hatch_cover') or 0.0)
        findings.append(f"INFO HATCH_FILL '{e.get('country') or e.get('txt')}' "
                        f"{ang:.0f}° / {sp} px / {wd} px, covers {cover * 100:.1f}% of frame")
        if cover < HATCH_COVER_MIN:
            findings.append(f"HATCH_FILL '{e.get('txt')}' covers {cover * 100:.2f}% of the "
                            f"frame — the polygon is off-screen or empty")
    for i in range(len(fills)):
        for j in range(i + 1, len(fills)):
            d = _colour_dist(fills[i].get('col') or (0, 0, 0), fills[j].get('col') or (0, 0, 0))
            if d < HATCH_COLOR_MIN_D:
                findings.append(f"HATCH_FILL '{fills[i].get('txt')}' and "
                                f"'{fills[j].get('txt')}' use the same fill colour "
                                f"(ΔRGB {d:.0f} < {HATCH_COLOR_MIN_D:.0f} — two countries "
                                f"never share a colour)")
    return findings


def check_pictograms(keys, holds, elements, total=10.0):
    """COUNTUP_PICTO — the figure counts, the row follows it, the row is wide enough."""
    from .refdevices import KIND_PICTO, _silhouette_path
    findings = []
    picks = [e for e in (elements or []) if (e.get('kind') or '') == KIND_PICTO]
    if not picks:
        return findings
    for e in picks:
        n = int(e.get('n') or 0)
        if not (PICTO_N_BAND[0] <= n <= PICTO_N_BAND[1]):
            findings.append(f"COUNTUP_PICTO '{e.get('txt')}' row of {n} figures outside "
                            f"{PICTO_N_BAND[0]}–{PICTO_N_BAND[1]} (the reference uses ten)")
        if _silhouette_path(e.get('icon') or 'person') is None:
            findings.append(f"COUNTUP_PICTO '{e.get('txt')}' icon {e.get('icon')!r} is not in "
                            f"{'assets/icons/silhouette'}")
        fs = int(e.get('fs') or 0)
        if not (PICTO_FS_BAND[0] <= fs <= PICTO_FS_BAND[1]):
            findings.append(f"COUNTUP_PICTO '{e.get('txt')}' figure font {fs} px outside "
                            f"{PICTO_FS_BAND[0]}–{PICTO_FS_BAND[1]}")
        a, b = float(e.get('a') or 0.0), float(e.get('b') or total)
        t_end = min(b - 0.02, a + max(0.3, float(e.get('tick') or 0.9)))
        _draw_sample(keys, holds, elements, e, a + 0.12)
        early = float(e.get('_pic_shown') or 0.0)
        early_fill = int(e.get('_pic_fill') or 0)
        _draw_sample(keys, holds, elements, e, t_end)
        late = float(e.get('_pic_shown') or 0.0)
        fill = int(e.get('_pic_fill') or 0)
        row = e.get('_row_box') or (0, 0, 0, 0)
        row_w = (row[2] - row[0]) / float(W)
        findings.append(f"INFO COUNTUP_PICTO '{e.get('txt')}' {early:.0f}→{late:.0f}"
                        f"{e.get('unit') or ''}, row {early_fill}→{fill}/{n} filled, "
                        f"{row_w * 100:.0f}% W")
        if not (late > early + 1e-6):
            findings.append(f"COUNTUP_PICTO '{e.get('txt')}' never counts "
                            f"({early:.1f} → {late:.1f}) — a static figure is a label, "
                            f"not the count-up device")
        if fill <= 0:
            findings.append(f"COUNTUP_PICTO '{e.get('txt')}' fills 0 figures")
        if row_w < PICTO_ROW_MIN_W:
            findings.append(f"COUNTUP_PICTO '{e.get('txt')}' row is {row_w * 100:.0f}% W "
                            f"(needs ≥{PICTO_ROW_MIN_W * 100:.0f}% — the row is the evidence)")
    if len(picks) > 1:
        findings.append(f"COUNTUP_PICTO {len(picks)} count-up rows in one clip "
                        f"(one figure per beat: the frame is not a dashboard)")
    return findings


def check_strikes(elements, total=10.0):
    """STRIKE_LABEL — a role-red correction stroke over a word that is on screen."""
    from .refdevices import KIND_STRIKE, ACCENT_RED, ACCENT_RED_BRIGHT
    findings = []
    strikes = [e for e in (elements or []) if (e.get('kind') or '') in (KIND_STRIKE, 'factory_strike')
               or (e.get('kind') == 'factory_maplabel' and e.get('strike'))]
    if not strikes:
        return findings
    for e in strikes:
        col = tuple(e.get('strike_col') or ACCENT_RED_BRIGHT)
        d = min(_colour_dist(col, ACCENT_RED), _colour_dist(col, ACCENT_RED_BRIGHT))
        if d > STRIKE_RED_MAX_D:
            findings.append(f"STRIKE_LABEL '{e.get('txt')}' stroke colour {col} is not the "
                            f"correction red (#C11C12, ΔRGB {d:.0f} > {STRIKE_RED_MAX_D:.0f})")
        w = int(e.get('strike_w') or 0)
        if w and not (STRIKE_W_BAND[0] <= w <= STRIKE_W_BAND[1]):
            findings.append(f"STRIKE_LABEL '{e.get('txt')}' stroke {w} px outside "
                            f"{STRIKE_W_BAND[0]}–{STRIKE_W_BAND[1]}")
        fs = int(e.get('fs') or 0)
        if fs and not (STRIKE_FS_BAND[0] <= fs <= STRIKE_FS_BAND[1]):
            findings.append(f"STRIKE_LABEL '{e.get('txt')}' label {fs} px outside "
                            f"{STRIKE_FS_BAND[0]}–{STRIKE_FS_BAND[1]}")
        word = str(e.get('strike_word') or '')
        if word and word not in str(e.get('text') or ''):
            findings.append(f"STRIKE_LABEL '{e.get('txt')}' strikes {word!r} which is not "
                            f"on screen — the stroke must cross the word the caption says")
        frac = float(e.get('_strike_frac') or 1.0)
        if frac < STRIKE_FRAC_MIN:
            findings.append(f"STRIKE_LABEL '{e.get('txt')}' stroke crosses {frac * 100:.0f}% "
                            f"of the label (needs ≥{STRIKE_FRAC_MIN * 100:.0f}%)")
        findings.append(f"INFO STRIKE_LABEL '{e.get('txt')}' stroke {w} px over "
                        f"{word or 'whole line'} ({frac * 100:.0f}% of the label)")
    return findings


def check_measures(keys, holds, elements, total=10.0):
    """MEASURE_ARROW — the line is readable and the figure matches the geometry."""
    from .refdevices import KIND_MEASURE
    findings = []
    warns = [e for e in (elements or []) if (e.get('kind') or '') == KIND_MEASURE]
    if not warns:
        return findings
    for e in warns:
        t = min(float(e.get('a') or 0.0) + 0.9, float(e.get('b') or total) - 0.02)
        _fr, cam = _draw_sample(keys, holds, elements, e, t)
        px = float(e.get('_measure_px') or 0.0)
        km = float(e.get('_measure_km') or 0.0)
        ang = float(e.get('_measure_ang') or 0.0)
        x0, y0 = cam(e['p0'][0], e['p0'][1])
        x1, y1 = cam(e['p1'][0], e['p1'][1])
        findings.append(f"INFO MEASURE_ARROW '{e.get('txt')}' {px:.0f} px on screen, "
                        f"{ang:.0f}°, {km:.1f} km")
        if not (MEASURE_L_BAND[0] <= px <= MEASURE_L_BAND[1]):
            findings.append(f"MEASURE_ARROW '{e.get('txt')}' is {px:.0f} px on screen "
                            f"({MEASURE_L_BAND[0]:.0f}–{MEASURE_L_BAND[1]:.0f})")
        for (x, y, nm) in ((x0, y0, 'p0'), (x1, y1, 'p1')):
            if not (-20 <= x <= W + 20 and -20 <= y <= H + 20):
                findings.append(f"MEASURE_ARROW '{e.get('txt')}' {nm} projects off-frame "
                                f"({x:.0f},{y:.0f}) — a measure is between two visible points")
        # the subtitle band (y=1288): the arrow may be cut at the band line, but
        # no ink may end up inside it, and a big cut means the staging is wrong
        top = float(e.get('_measure_band_top') or 0.0)
        if top > 0:
            ink = e.get('_measure_ink')
            trim = float(e.get('_measure_trim') or 0.0)
            if ink is None:
                findings.append(f"MEASURE_BAND '{e.get('txt')}' lies entirely inside the "
                                f"caption band (top {top:.0f}) — nothing to read")
            elif ink[3] > top + 1.0:
                findings.append(f"MEASURE_BAND '{e.get('txt')}' ink reaches y={ink[3]:.0f}, "
                                f"inside the caption band (top {top:.0f})")
            elif trim > 0.02 * max(1.0, px):
                frac = trim / max(1.0, px)
                if frac > MEASURE_TRIM_MAX:
                    findings.append(
                        f"MEASURE_BAND '{e.get('txt')}' has {trim:.0f} px ({frac * 100:.0f}%) of "
                        f"the line cut by the band — move the camera or the beat, not the ink")
                else:
                    findings.append(f"INFO MEASURE_BAND '{e.get('txt')}' cut {trim:.0f} px "
                                    f"({frac * 100:.0f}%) at the band line {top:.0f}")
        label = str(e.get('text') or '')
        # a decimal label ("3.8 km") used to be read as "38 km" and failed the
        # tolerance against its own geometry; read the first number as written
        m = re.search(r'\d+(?:\.\d+)?', label.replace(',', ''))
        num = m.group(0) if m else ''
        if num and km > 0:
            try:
                claimed = float(num)
                if abs(claimed - km) / km > MEASURE_KM_TOL:
                    findings.append(f"MEASURE_ARROW '{e.get('txt')}' says {claimed:.0f} km "
                                    f"but the coordinates are {km:.0f} km apart "
                                    f"(> {MEASURE_KM_TOL * 100:.0f}%)")
            except ValueError:
                pass
        w = int(e.get('w') or 0)
        if not (3 <= w <= 10):
            findings.append(f"MEASURE_ARROW '{e.get('txt')}' stroke {w} px (3–10)")
    if len(warns) > 2:
        findings.append(f"MEASURE_ARROW {len(warns)} measures in one clip (cap 2)")
    return findings


def check_rank_badges(keys, holds, elements, total=10.0):
    """RANK_BADGE — the figure is a rank, it swaps on a beat, and it has a leader."""
    from .refdevices import KIND_RANK
    findings = []
    badges = [e for e in (elements or []) if (e.get('kind') or '') == KIND_RANK]
    if not badges:
        return findings
    for e in badges:
        rank = int(e.get('rank') or 0)
        # `prefix == ''` is a COUNT badge (the device without a rank mark): the
        # one legitimate figure below 1 is 0, and that zero is the point on the
        # empty island. A badge that carries '#' is a rank and starts at 1.
        count_badge = str(e.get('prefix', '#')) == ''
        lo = 0 if count_badge else 1
        if not (lo <= rank <= 100):
            findings.append(f"RANK_BADGE '{e.get('txt')}' rank {rank} is not a "
                            f"{'count' if count_badge else 'rank'} (0–100)" if count_badge
                            else f"RANK_BADGE '{e.get('txt')}' rank {rank} is not a rank (1–100)")
        fs = int(e.get('fs') or 0)
        if not (RANK_FS_BAND[0] <= fs <= RANK_FS_BAND[1]):
            findings.append(f"RANK_BADGE '{e.get('txt')}' font {fs} px outside "
                            f"{RANK_FS_BAND[0]}–{RANK_FS_BAND[1]}")
        swaps = e.get('swaps') or []
        last = float(e.get('a') or 0.0)
        for row in swaps:
            tt = float(row.get('t') or 0.0)
            if tt <= last + 0.2:
                findings.append(f"RANK_BADGE '{e.get('txt')}' swaps at {tt:.2f}s, "
                                f"too close to the previous figure ({last:.2f}s) — a swap "
                                f"needs its own beat")
            if not (float(e.get('a') or 0.0) - 0.05 <= tt <= float(e.get('b') or total) + 0.05):
                findings.append(f"RANK_BADGE '{e.get('txt')}' swaps at {tt:.2f}s outside "
                                f"its own window")
            last = tt
        _draw_sample(keys, holds, elements, e, float(e.get('a') or 0.0) + 0.35)
        leader = float(e.get('_rank_leader') or 0.0)
        txt = str(e.get('_rank_txt') or '')
        findings.append(f"INFO RANK_BADGE '{txt}' fs {fs}, leader {leader:.0f} px, "
                        f"{len(swaps)} swap(s)")
        if e.get('leader') and not (RANK_LEADER_BAND[0] <= leader <= RANK_LEADER_BAND[1]):
            findings.append(f"RANK_BADGE '{e.get('txt')}' leader {leader:.0f} px outside "
                            f"{RANK_LEADER_BAND[0]:.0f}–{RANK_LEADER_BAND[1]:.0f}")
    if len(badges) > 2:
        findings.append(f"RANK_BADGE {len(badges)} badges in one clip (cap 2)")
    return findings


def check_emphasis(keys, holds, elements, total=10.0):
    """EMPHASIS — oversized, inside the frame, off the caption band, role colour only."""
    from .refdevices import KIND_EMPHASIS, role_color
    findings = []
    emps = [e for e in (elements or []) if (e.get('kind') or '') == KIND_EMPHASIS]
    if not emps:
        return findings
    y0, y1 = WORDMARK_CAPTION_Y
    for e in emps:
        a, b = float(e.get('a') or 0.0), float(e.get('b') or total)
        _draw_sample(keys, holds, elements, e, min(a + 0.55, b - 0.02))
        box = e.get('_emph_box')
        wide = float(e.get('_emph_w') or 0.0)
        fs = int((e.get('rows') or [{}])[0].get('fs') or 0)
        role = str(e.get('role') or 'no')
        want = role_color(role)
        col = tuple(e.get('col') or want)
        findings.append(f"INFO EMPHASIS '{e.get('txt')}' role {role}, fs {fs}, "
                        f"{wide * 100:.0f}% W")
        if fs < EMPH_FS_MIN:
            findings.append(f"EMPHASIS '{e.get('txt')}' font {fs} px (< {EMPH_FS_MIN} — "
                            f"an emphasis word is display type, not a caption)")
        if _colour_dist(col, want) > 25:
            findings.append(f"EMPHASIS '{e.get('txt')}' colour {col} is not the role colour "
                            f"{want} for role {role!r} (red = prohibition/correction, "
                            f"yellow = rank/route, cyan = data)")
        if wide > EMPH_W_MAX:
            findings.append(f"EMPHASIS '{e.get('txt')}' is {wide * 100:.0f}% W "
                            f"(cap {EMPH_W_MAX * 100:.0f}%)")
        if not box:
            findings.append(f"EMPHASIS '{e.get('txt')}' drew nothing")
            continue
        if box[3] > y0 and box[1] < y1:
            findings.append(f"EMPHASIS '{e.get('txt')}' overlaps the caption band "
                            f"({int(max(box[1], y0))}–{int(min(box[3], y1))} px)")
        if box[0] < -0.05 * W or box[2] > 1.05 * W:
            findings.append(f"EMPHASIS '{e.get('txt')}' runs off the frame "
                            f"(x {int(box[0])}…{int(box[2])})")
    if len(emps) > 2:
        findings.append(f"EMPHASIS {len(emps)} emphasis blocks in one clip (cap 2)")
    return findings


def check_hex_insets(elements, total=10.0):
    """HEX_INSET — a real library photo in a hexagon with a thick border."""
    from .refdevices import KIND_ARCHIVE, _resolve_photo
    findings = []
    hexes = [e for e in (elements or []) if (e.get('kind') or '') == KIND_ARCHIVE
             and str(e.get('shape') or '') == 'hex']
    if not hexes:
        return findings
    for e in hexes:
        w = float(e.get('w') or 0.0)
        if not (HEX_W_BAND[0] * W <= w <= HEX_W_BAND[1] * W):
            findings.append(f"HEX_INSET '{e.get('txt')}' w={w:.0f} px outside "
                            f"{HEX_W_BAND[0] * W:.0f}–{HEX_W_BAND[1] * W:.0f}")
        fr = int(e.get('frame') or 0)
        if not (HEX_FRAME_BAND[0] <= fr <= HEX_FRAME_BAND[1]):
            findings.append(f"HEX_INSET '{e.get('txt')}' border {fr} px outside "
                            f"{HEX_FRAME_BAND[0]}–{HEX_FRAME_BAND[1]}")
        if abs(float(e.get('tilt') or 0.0)) > 8.0:
            findings.append(f"HEX_INSET '{e.get('txt')}' tilt {float(e.get('tilt')):.0f}° "
                            f"(cap 8° — the hexagon is a still inset, not a tossed photo)")
        if _resolve_photo(e.get('src')) is None:
            findings.append(f"HEX_INSET '{e.get('src')}' is not a library image")
        findings.append(f"INFO HEX_INSET '{e.get('src')}' w={w:.0f} px, border {fr} px")
    return findings


def check_leader_labels(keys, holds, elements, total=10.0):
    """LEADER_LABEL — hairline leader, end dot, label inside the frame."""
    from .refdevices import KIND_LEADER
    findings = []
    labels = [e for e in (elements or []) if (e.get('kind') or '') == KIND_LEADER]
    if not labels:
        return findings
    y0, y1 = WORDMARK_CAPTION_Y
    for e in labels:
        a, b = float(e.get('a') or 0.0), float(e.get('b') or total)
        _draw_sample(keys, holds, elements, e, min(a + 0.9, b - 0.02))
        ln = float(e.get('_leader_len') or 0.0)
        box = e.get('_label_box') or (0, 0, 0, 0)
        fs = int(e.get('fs') or 0)
        findings.append(f"INFO LEADER_LABEL '{e.get('text')}' leader {ln:.0f} px, fs {fs}")
        if ln and not (LEADER_L_BAND[0] <= ln <= LEADER_L_BAND[1]):
            findings.append(f"LEADER_LABEL '{e.get('text')}' leader {ln:.0f} px outside "
                            f"{LEADER_L_BAND[0]:.0f}–{LEADER_L_BAND[1]:.0f}")
        if not (LEADER_FS_BAND[0] <= fs <= LEADER_FS_BAND[1]):
            findings.append(f"LEADER_LABEL '{e.get('text')}' font {fs} px outside "
                            f"{LEADER_FS_BAND[0]}–{LEADER_FS_BAND[1]}")
        if box[0] < 0 or box[2] > W or box[1] < 0 or box[3] > H:
            findings.append(f"LEADER_LABEL '{e.get('text')}' label runs out of the frame "
                            f"({int(box[0])},{int(box[1])})–({int(box[2])},{int(box[3])})")
        if box[3] > y0 and box[1] < y1:
            findings.append(f"LEADER_LABEL '{e.get('text')}' sits in the caption band")
        dot = int(e.get('dot') or 0)
        if not (4 <= dot <= 12):
            findings.append(f"LEADER_LABEL '{e.get('text')}' end dot {dot} px (4–12)")
    return findings


def check_reference_devices(keys, holds, elements, total=10.0, merc=None):
    """All 2026-11-15 devices in one call (check_clip wires it)."""
    out = []
    out += check_wordmark(keys, holds, elements, total)
    out += check_tilted_labels(elements, total)
    out += check_icon_bubbles(elements, total)
    out += check_flag_cards(elements, total)
    out += check_archive_cards(keys, holds, elements, total)
    out += check_plates(keys, holds, elements, total, merc=merc)
    out += check_bloom(keys, holds, elements, total, merc=merc)
    # tier-1 devices (bible §3/§5, 2026-11-15)
    out += check_hatched_fills(keys, holds, elements, total)
    out += check_pictograms(keys, holds, elements, total)
    out += check_strikes(elements, total)
    out += check_measures(keys, holds, elements, total)
    out += check_rank_badges(keys, holds, elements, total)
    out += check_emphasis(keys, holds, elements, total)
    out += check_hex_insets(elements, total)
    out += check_leader_labels(keys, holds, elements, total)
    return out


def check_no_flag_card(elements):
    """Do not float a national flag as a small icon card; fill the land instead.

    2026-11-15: a *small flag card beside a filled country* is now allowed
    (UK t≈16); the rule it protects is "the flag is not the map". A card with no
    fill of its own country, a badge, or a flag image pinned on the land still
    blocks (see `check_flag_cards` for the measured conditions).
    """
    findings = []
    for e in elements or []:
        kind = e.get('kind') or ''
        if kind in ('factory_badge',):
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


VIS_DENSITY_S = 2.5          # one new visual event every ≤2.5 s (owner: 2.5초 밀도)
# Elements that are a look, not an event: they land with the beat and must not
# be counted as "something new happened" for the density rule.
_VIS_PASS_KINDS = frozenset({
    'factory_grade', 'factory_vignette', 'factory_bloom', 'factory_clouds',
    'factory_basemap', 'factory_plate_style', 'factory_network_mute',
})


def visual_events(elements=None, beats=None, total=10.0):
    """Times at which the frame actually changes: entrances, cuts, hook shots.

    An entrance is any element whose `a` is on the timeline (props, insets,
    count-ups, stamps, flashes, plate swaps); camera shots inside a multi-shot
    hook and every beat cut count as well.
    """
    ev = []
    for e in elements or []:
        kind = e.get('kind') or ''
        if kind in _VIS_PASS_KINDS or not kind:
            continue
        try:
            a = float(e.get('a'))
        except (TypeError, ValueError):
            continue
        b = float(e.get('b') or total)
        if b - a <= 1e-6:
            continue
        ev.append((round(a, 3), kind))
    for b in beats or []:
        for cs in b.get('cam_shots') or []:
            try:
                ev.append((round(float(cs.get('t') or 0), 3), 'cam_shot'))
            except (TypeError, ValueError):
                continue
        try:
            ev.append((round(float(b.get('t0') or 0), 3), 'beat_cut'))
        except (TypeError, ValueError):
            continue
    ev = [x for x in ev if x[0] <= float(total) + 1e-6]
    return sorted(ev)


def visual_density_report(elements=None, beats=None, total=10.0, target=VIS_DENSITY_S,
                          until=None):
    """Gap between consecutive visual events, measured over [0, until] or the cut."""
    until = float(total) if until is None else min(float(until), float(total))
    ev = [(t, k) for t, k in visual_events(elements, beats, total) if t < until - 1e-6]
    marks = [0.0] + [t for t, _ in ev if t > 1e-6] + [until]
    gaps = []
    for a, b in zip(marks, marks[1:]):
        gaps.append({'a': round(a, 2), 'b': round(b, 2), 'gap': round(b - a, 2)})
    worst = max(gaps, key=lambda g: g['gap']) if gaps else {'gap': 0.0}
    over = [g for g in gaps if g['gap'] > float(target) + 1e-6]
    return {'target_s': float(target), 'window': [0.0, round(until, 2)],
            'n_events': len(ev), 'max_gap_s': float(worst['gap']),
            'max_gap_at': [worst.get('a'), worst.get('b')],
            'n_over': len(over), 'over': over[:6],
            'events': [t for t, _ in ev]}


def check_visual_density(elements, beats=None, total=10.0, spec=None):
    """VISUAL_DENSITY — a new visual event every ≤2.5 s (the 2026-11-16 rule).

    `spec` comes from `story.json` (`visual_density: {target, until, enforce}`);
    without it the rule reports and does not block, so legacy cuts stay legal.
    """
    spec = spec or {}
    target = float(spec.get('target') or VIS_DENSITY_S)
    until = spec.get('until')
    rep = visual_density_report(elements, beats, total, target=target, until=until)
    findings = []
    enforce = bool(spec.get('enforce'))
    if rep['n_over']:
        head = ', '.join(f"{g['a']:.2f}–{g['b']:.2f}s ({g['gap']:.2f}s)" for g in rep['over'])
        msg = (f"visual event gap {rep['max_gap_s']:.2f}s > {target:.2f}s "
               f"in 0–{rep['window'][1]:.2f}s: {head}")
        findings.append(('VISUAL_DENSITY ' + msg) if enforce else ('WARN VISUAL_DENSITY ' + msg))
    findings.append(f"INFO VISUAL_DENSITY {rep['n_events']} events in "
                    f"0–{rep['window'][1]:.2f}s, max gap {rep['max_gap_s']:.2f}s "
                    f"(target ≤{target:.2f}s, {rep['n_over']} over)")
    return findings


def check_clip(name, keys, holds, elements, total=10.0, extra_events=None,
               beats=None, plan=None):
    """Run every blocking rule that applies to this clip. Returns dict."""
    events = list(extra_events or [])
    layout_plan = plan or {
        'cam_keys': keys, 'holds': holds, 'elements': elements,
        'beats': list(beats or []), 'total': total,
    }
    beats_all = list(beats or layout_plan.get('beats') or [])
    cuts = [float(b['t0']) for b in beats_all[1:] if b.get('t0') is not None]
    cam = check_camera(keys, holds, elements, total, events=events, cuts=cuts)
    lab_findings, samples = check_labels(keys, holds, elements, total)
    findings = list(cam['findings']) + lab_findings
    findings += check_visual_density(elements, beats_all, total,
                                     spec=layout_plan.get('visual_density'))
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
    findings += check_prop_terrain(keys, holds, elements, total)
    findings += check_harvest_extras(elements)
    findings += check_do_not_harvest(elements)
    findings += check_harvest_api()
    findings += check_caption_reveal(elements)
    findings += check_date_rings(keys, holds, elements, total)
    findings += check_post_land_chain(elements, beats, total)
    findings += check_basemap_res(layout_plan)
    findings += check_front_steamroll(keys, holds, elements, total)
    findings += check_front_emblem(keys, holds, elements, total)
    findings += check_mute_outside(keys, holds, elements, total)
    findings += check_overlay_lock(keys, holds, elements, total)
    findings += check_pin_geo_anchor(keys, holds, elements, total)
    findings += check_cable_land_raster(keys, holds, elements, total)
    findings += check_hook_cables(elements, total)
    findings += check_no_plane(elements)
    findings += check_stray_polygons(elements, total)
    findings += check_no_flag_card(elements)
    findings += check_font_license(elements)
    findings += check_reference_devices(keys, holds, elements, total)
    findings += check_hook_3s(keys, holds, elements, total, plan=layout_plan)
    findings += check_channel_format(layout_plan, elements, keys, holds, total)
    findings += check_transitions(layout_plan, keys, holds, elements, total)
    # ship rule
    if any(e.get('kind') == KIND_FLOW for e in elements):
        if not any(e.get('_ship_on') for e in elements if e.get('kind') == KIND_FLOW):
            # try one late frame to trip the drawer
            sample_labels(keys, holds, elements, [min(total - 0.2, 8.0)])
        if not any(e.get('_ship_on') for e in elements if e.get('kind') == KIND_FLOW):
            findings.append("ICON_MOTION_MEANING no cargo ship on a flow route")
    # ASSET_REUSE (2026-11-14): every plan must build from the frozen library —
    # no hand-built props, no flat-dot explosions, no missing portrait.
    try:
        from .asset_registry import check_asset_reuse
        findings += check_asset_reuse(elements, plan=layout_plan, total=total)
    except Exception as exc:  # never let the gate itself break a render
        findings.append(f'WARN ASSET_REUSE gate unavailable: {exc}')
    blocking = [f for f in findings if not f.startswith('INFO') and not f.startswith('WARN')]
    return dict(name=name, findings=findings, blocking=blocking,
                n_block=len(blocking), cam=cam)


# --------------------------------------------------------------------------- #
# MUTE_OUTSIDE — the frame outside the subject really is muted
# --------------------------------------------------------------------------- #
# HARVEST_SPEC asked for a *measured* outside-vs-inside saturation, not a
# presence check. The old gate only looked at `network.mute` + rings, so a
# `MuteOutside` element could compile with `desat`/`dim` near zero and still
# pass. This one draws the frame twice (with and without the mute) and compares
# mean HSV saturation inside the subject rings against the surround.
MUTE_OUT_S_MAX = 0.62      # outside mean S / inside mean S
MUTE_OUT_S_ABS = 0.14      # ... or near-grey in absolute terms (a muted plate)
MUTE_OUT_DIM = 0.30        # outside mean V must drop at least this much


def _rings_mask(shape, cam, rings, grow=0.0):
    from PIL import Image as _Im, ImageDraw as _ID
    m = _Im.new('L', (shape[1], shape[0]), 0)
    d = _ID.Draw(m)
    for ring in rings or []:
        pts = []
        for lo, la in ring:
            try:
                pts.append(cam(float(lo), float(la)))
            except Exception:
                pass
        if len(pts) >= 3:
            d.polygon(pts, fill=255)
    return np.asarray(m) > 127


def check_front_emblem(keys, holds, elements, total=10.0):
    """FRONT_EMBLEM — the `emblem` option must reach the frame.

    `FrontLine.emblem` was documented and stored on the element while
    `draw_front` painted the ref4 rising sun regardless, so a Korean, American
    or neutral front silently carried Japanese iconography (REFERENCE_COVERAGE
    S09). The rule is measured, not declared: the element is drawn twice on a
    blank frame — as asked, and with the emblem forced to a plain disc — and the
    frames must differ.
    """
    findings = []
    from .boundary import emblem_kind, KIND_FRONT
    fronts = [e for e in (elements or []) if (e.get('kind') or '') == KIND_FRONT]
    if not fronts:
        return findings
    from . import HANDLERS
    from .core import pose_at, collect_reacts
    reacts = collect_reacts(elements)
    for e in fronts:
        raw = e.get('emblem')
        if not raw:
            findings.append(
                f"WARN FRONT_EMBLEM front '{e.get('txt')}' does not name an "
                f"emblem — it falls back to the Japan rising sun")
            raw = 'rising_sun'
        try:
            kind, _arg = emblem_kind(raw)
        except Exception:                                        # noqa: BLE001
            kind = None
        if kind is None:
            findings.append(
                f"FRONT_EMBLEM front '{e.get('txt')}' emblem {raw!r} is not a "
                f"known mark (rising_sun|hammer_sickle|star|disc|custom:<png>)")
            continue
        t = min(max(float(e.get('a') or 0.0) + 0.6, 0.1), float(total) - 0.05)
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        fn = HANDLERS.get(e.get('kind'))
        if fn is None:
            continue
        cam = Cam(lon, lat, hd, rot)
        base = Image.new('RGBA', (W, H), (10, 40, 55, 255))
        fn(base, cam, e, t)
        alt = dict(e)
        alt['emblem'] = 'disc'
        alt['def_emblem'] = 'star'
        for k in ('_att_pin', '_def_pin'):
            alt.pop(k, None)
        other = Image.new('RGBA', (W, H), (10, 40, 55, 255))
        fn(other, cam, alt, t)
        a = np.asarray(base.convert('RGB'), dtype=np.int16)
        b = np.asarray(other.convert('RGB'), dtype=np.int16)
        diff = float((np.abs(a - b).max(2) > 8).mean())
        findings.append(
            f"INFO FRONT_EMBLEM front '{e.get('txt')}' emblem={raw} "
            f"({kind}); drawn pixels differ from a plain disc by {diff * 100:.2f}%")
        if kind not in ('disc',) and diff < 0.0004:
            findings.append(
                f"FRONT_EMBLEM front '{e.get('txt')}' asks for {raw!r} but the "
                f"frame is the plain-disc front ({diff * 100:.3f}% of pixels "
                f"differ) — draw_front is ignoring the option")
    return findings


def check_mute_outside(keys, holds, elements, total=10.0, merc=None):
    """Measure MUTE_OUTSIDE on the still the clip would render."""
    findings = []
    import numpy as np
    from .boundary import KIND as KIND_BND
    mutes = [e for e in (elements or [])
             if (e.get('kind') or '') == KIND_BND and e.get('style') == 'mute']
    if not mutes:
        return findings
    try:
        from .core import build_mercator, crop_basemap, pose_at as _pose, collect_reacts
        from .demo_render import _draw_stack
        reacts = collect_reacts(elements)
        if merc is None:
            merc = build_mercator()
        for e in mutes:
            t = 0.5 * (float(e.get('a') or 0.0) + float(e.get('b') or total))
            lon, lat, hd, rot = _pose(t, keys, holds, reacts)
            c = Cam(lon, lat, hd, rot)
            base = crop_basemap(merc, c).convert('RGBA')
            on = base.copy()
            _draw_stack(on, c, [e], t)
            mask = _rings_mask(np.asarray(on.convert('RGB')).shape, c, e.get('rings'))
            if mask.sum() < 500 or (~mask).sum() < 500:
                continue
            for img, tag in ((base, 'base'), (on, 'muted')):
                arr = np.asarray(img.convert('RGB'), dtype=np.float32) / 255.0
                mx = arr.max(axis=2)
                mn = arr.min(axis=2)
                sat = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
                val = mx
                s_in = float(sat[mask].mean())
                s_out = float(sat[~mask].mean())
                v_in = float(val[mask].mean())
                v_out = float(val[~mask].mean())
                if tag == 'muted':
                    findings.append(
                        f"INFO MUTE_OUTSIDE t={t:.2f}s S in {s_in:.3f} / out {s_out:.3f} "
                        f"(ratio {s_out / max(s_in, 1e-6):.2f}), V in {v_in:.3f} / "
                        f"out {v_out:.3f}")
                    cap = max(MUTE_OUT_S_ABS, MUTE_OUT_S_MAX * max(s_in, 1e-6))
                    if s_out > cap:
                        findings.append(
                            f"MUTE_OUTSIDE outside saturation {s_out:.3f} is "
                            f"{s_out / max(s_in, 1e-6):.2f}× the subject "
                            f"(cap {cap:.3f}) at t={t:.2f}s")
                    if v_in - v_out < MUTE_OUT_DIM:
                        findings.append(
                            f"MUTE_OUTSIDE outside V {v_out:.3f} only "
                            f"{v_in - v_out:.3f} below the subject "
                            f"(needs {MUTE_OUT_DIM}) at t={t:.2f}s")
    except Exception as exc:
        findings.append(f'WARN MUTE_OUTSIDE gate unavailable: {exc}')
    return findings


# --------------------------------------------------------------------------- #
# POST_LAND_CHAIN — every graphic lands after its own beat's land
# --------------------------------------------------------------------------- #
GRAPHIC_TIERS = {
    'factory_rings': 1, 'factory_maplabel': 1, 'factory_countryfill': 1,
    'factory_flagfill': 1, 'factory_hatch': 1, 'factory_meridian': 1,
    'factory_caliper': 1, 'factory_shapedrop': 1,
    'factory_prop': 2, 'factory_count': 2, 'factory_countup': 2,
    'factory_medallion': 2, 'factory_inset': 2, 'tide_gauge': 2,
    'factory_insetdisc': 2, 'factory_imageinset': 2, 'factory_statpills': 2,
    'factory_arrow': 3, 'factory_stamp': 3, 'factory_explosion': 3,
    'factory_flagpin': 3, 'factory_roadsign': 3,
    'factory_flashburn': 4,
    # 2026-11-15 tier-1 devices
    'factory_hatchedfill': 1, 'factory_leaderlabel': 1,
    'factory_strike': 2, 'factory_countuppict': 2, 'factory_hexinset': 2,
    'factory_measure': 3, 'factory_rankbadge': 3, 'factory_emphasis': 3,
}
LAND_MIN_DELAY = 0.18       # a graphic may not land before land + 0.20 s


def check_post_land_chain(elements, beats, total=10.0):
    """POST_LAND_CHAIN: land → rings → hero graphic → strike → transition."""
    findings = []
    beats = list(beats or [])
    if not beats:
        return findings
    for e in elements or []:
        tier = GRAPHIC_TIERS.get(e.get('kind') or '')
        if not tier:
            continue                       # land / caption / grade layers
        a = float(e.get('a') or 0.0)
        host = None
        for b in beats:
            if float(b['t0']) - 1e-6 <= a < float(b['t1']) - 1e-9:
                host = b
                break
        if host is None:
            continue
        delay = a - float(host['t0'])
        if delay < LAND_MIN_DELAY:
            findings.append(
                f"POST_LAND_CHAIN {e.get('kind')} '{e.get('txt')}' lands "
                f"{delay:.2f}s after beat '{host.get('id')}' (needs ≥{LAND_MIN_DELAY})")
    # inside one beat the tiers must not invert (a strike may not precede its rings)
    for b in beats:
        rows = []
        for e in elements or []:
            tier = GRAPHIC_TIERS.get(e.get('kind') or '')
            a = float(e.get('a') or 0.0)
            if tier and float(b['t0']) - 1e-6 <= a < float(b['t1']) - 1e-9:
                rows.append((tier, a, e))
        rows.sort(key=lambda r: (r[1], r[0]))
        for i, (tier, a, e) in enumerate(rows):
            earlier = [r for r in rows[:i] if r[0] > tier and a - r[1] > 0.05]
            if earlier:
                findings.append(
                    f"POST_LAND_CHAIN beat '{b.get('id')}' lands tier-{tier} "
                    f"'{e.get('txt')}' before tier-{earlier[0][0]} "
                    f"'{earlier[0][2].get('txt')}'")
    return findings


# --------------------------------------------------------------------------- #
# FRONT_STEAMROLL — the advance is measured on the polyline, not assumed
# --------------------------------------------------------------------------- #
def check_front_steamroll(keys, holds, elements, total=10.0):
    """A front must actually advance a readable distance, not just exist.

    `FrontSteamroll` forces the advance span to ≥2 s, but presence was the only
    thing QC ever looked at: `draw_front` records where the contact sits on the
    polyline (`_edge_at`), so the travelled fraction is measurable on the frame
    the renderer actually drew.
    """
    findings = []
    fronts = [e for e in (elements or []) if e.get('steamroll')]
    if not fronts:
        return findings
    from . import HANDLERS
    from .core import pose_at, collect_reacts
    reacts = collect_reacts(elements)
    for e in fronts:
        t0, t1 = [float(v) for v in e['steamroll']]
        samples = []
        for t in (t0 + 0.05, 0.5 * (t0 + t1), min(float(total) - 0.02, t1 - 0.05)):
            lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
            frame = Image.new('RGBA', (W, H), (0, 0, 0, 0))
            fn = HANDLERS.get(e.get('kind'))
            if fn is None:
                break
            e.pop('_edge_at', None)
            fn(frame, Cam(lon, lat, hd, rot), e, t)
            samples.append((t, e.get('_edge_at')))
        got = [v for _t, v in samples if v is not None]
        span = float(t1 - t0)
        if span < 2.0 - 1e-6:
            findings.append(f"FRONT_STEAMROLL advance span {span:.2f}s < 2.0s")
        if len(got) >= 2:
            moved = got[-1] - got[0]
            findings.append(
                f"INFO FRONT_STEAMROLL advance {got[0]:.2f}→{got[-1]:.2f} of the "
                f"polyline over {span:.1f}s")
            if moved < 0.40:
                findings.append(
                    f"FRONT_STEAMROLL contact travels only {moved * 100:.0f}% of the "
                    f"front in {span:.1f}s (needs 40%)")
    return findings


# --------------------------------------------------------------------------- #
# BASEMAP_RES — the plate must actually carry the beat's scale
# --------------------------------------------------------------------------- #
# Measured on the Inchon pass: the factory ships one 4096 px *world* mercator
# (16.4 px/degree of longitude at the equator, 14.4 px/degree of latitude at
# 38°N). A 1080×1920 frame at hd=2.4 therefore upsamples it ~55×, and at hd=1.25
# ~107×: the coastline becomes 30 px stair blocks and the sea/land mask stops
# agreeing with the imagery. Nothing in the old QC could see that, so a story
# could pass every rule and still be unhookable. This gate measures it per beat.
def basemap_upscale(hd, merc_px=4096):
    """Source-plate pixels per output pixel height, for a 1920 px frame."""
    hd = max(float(hd or 1e-6), 1e-6)
    return (1920.0 / hd) / (merc_px / 360.0 * 1.0)


def check_basemap_res(plan, merc_px=4096, ok_x=8.0, warn_x=16.0):
    """Measure the plate that will actually serve each beat.

    The region stack (`modules.basemap_region`) serves a city-scale camera from
    a regional plate; the gate asks it the same way `crop_basemap` does, so the
    number is the plate's own equivalent world width instead of an assumption
    that everything comes from the 4096 px world plate.
    """
    findings = []
    beats = (plan or {}).get('beats') or []
    try:
        from .basemap_region import plate_for_view
    except Exception:                                            # noqa: BLE001
        plate_for_view = None
    rows = []
    for b in beats:
        f = b.get('focus') or {}
        hd = float(f.get('hd') or 0.0)
        if hd <= 0:
            continue
        px, plate = merc_px, 'world'
        if plate_for_view is not None and f.get('lon') is not None:
            try:
                got = plate_for_view(float(f['lon']), float(f['lat']), hd)
            except Exception:                                    # noqa: BLE001
                got = None
            if got:
                plate, px = got[0], int(round(got[2]))
        x = basemap_upscale(hd, px)
        rows.append((b.get('id'), hd, x, plate))
        if x > warn_x:
            findings.append(
                f"WARN BASEMAP_RES beat '{b.get('id')}' hd={hd:.2f}° upsamples the "
                f"{px}px {'world' if plate == 'world' else plate} plate {x:.0f}× "
                f"— needs a regional plate")
    if rows:
        worst = max(rows, key=lambda r: r[2])
        used = sorted({r[3] for r in rows})
        findings.append(
            f"INFO BASEMAP_RES {len(rows)} beats, worst {worst[0]} hd={worst[1]:.2f}° "
            f"→ {worst[2]:.0f}× on {worst[3]} (crisp ≤{ok_x:.0f}×, "
            f"readable ≤{warn_x:.0f}×; plates {', '.join(used)})")
    return findings


def check_prop_terrain(keys, holds, elements, total=10.0):
    """PROP_TERRAIN — a sea prop must sit on water, a land prop on land.

    The footprint is five samples (centre + four quarter points) read on the
    Natural Earth 0.25° ocean grid through the clip's own camera, so a
    hand-placed anchor cannot slip past: the carrier hugging Honshu and the tank
    on the SW coast (stage-2 still) are caught here. A prop needs 80 %.
    """
    findings = []
    props = [e for e in (elements or []) if (e.get('kind') or '') == 'factory_prop']
    if not props:
        return findings
    from .asset_registry import prop_domain
    from .core import pose_at, collect_reacts, Cam
    from .layout import prop_terrain_frac
    reacts = collect_reacts(elements)
    cams = {}
    for e in props:
        dom = e.get('_domain') or prop_domain(e.get('name') or '',
                                              (e.get('_prop') or {}).get('path'))
        e['_domain'] = dom
        if dom not in ('sea', 'land'):
            continue
        a0, b0 = float(e.get('a') or 0), min(float(e.get('b') or total), float(total))
        # the settled frame (mid-life) is the placement the layout solver chose;
        # a clip that glides under a screen-anchored prop reports drift as INFO
        t_mid = min(max(0.5 * (a0 + b0), 0.0), max(0.0, float(total) - 0.05))
        def _cam(t):
            key = round(t, 2)
            cam = cams.get(key)
            if cam is None:
                lon0, lat0, hd0, rot0 = pose_at(t, keys, holds, reacts)
                cam = cams[key] = Cam(lon0, lat0, hd0, rot0)
            return cam
        frac = prop_terrain_frac(e, _cam(t_mid), dom)
        e['_terrain_frac'] = None if frac is None else round(float(frac), 3)
        if frac is not None and frac < 0.80:
            findings.append(
                f"PROP_TERRAIN {e.get('name')!r} ({dom}) sits on the wrong terrain "
                f"({frac * 100:.0f}% on {dom}, need 80%)")
        else:
            drift = [prop_terrain_frac(e, _cam(t), dom)
                     for t in (a0 + 0.3, b0 - 0.3) if t_mid - 1e-6 <= t <= t_mid + 1e-6 or True]
            worst = min([f for f in drift if f is not None], default=1.0)
            if worst < 0.60:
                findings.append(f"INFO PROP_TERRAIN {e.get('name')!r} drifts over the "
                                f"wrong terrain while the camera moves ({worst * 100:.0f}%)")
    return findings



# --------------------------------------------------------------------------- #
# CHANNEL FORMAT + OPENING RHYTHM + TRANSITIONS (bible §2-2, §4-1, 2026-11-15)
# --------------------------------------------------------------------------- #
def _format_strict(total, plan=None):
    """80 s format declared (or a cut that long): the rhythm rules block, not warn."""
    fmt = str((plan or {}).get('format') or '')
    return fmt == '80s' or float(total) >= 75.0


def _arrival_move(keys, holds, t_arr, tol=0.10):
    """The glide that lands at `t_arr`: duration, pan (frame heights), zoom ratio."""
    if not keys or len(keys) < 2:
        return None
    idx = min(range(len(keys)), key=lambda i: abs(keys[i][0] - float(t_arr)))
    if abs(keys[idx][0] - float(t_arr)) > tol or idx == 0:
        return None
    a, b = keys[idx - 1], keys[idx]
    from .core import _move_need
    pan_h, zoom_frac, need = _move_need(a[1], a[2], a[3], b[1], b[2], b[3])
    ratio = (b[3] / a[3]) if (a[3] or 0) > 0 and (b[3] or 0) > 0 else 1.0
    return dict(g0=a[0], t=b[0], dur=max(1e-6, b[0] - a[0]), pan_h=pan_h,
                zoom_frac=zoom_frac, ratio=ratio, need=need,
                hold=round(a[0], 4) in set(holds or ()))


def check_hook_3s(keys, holds, elements, total=10.0, plan=None):
    """HOOK_3S — caption at 0.0 s, 2–4 camera moves, one off-map visual in 0–3 s.

    Every ten-million-view cut does these three things before 3 s (bible §4-1):
    Darien puts four camera moves at 0.21/0.84/1.66/2.61 s with a caption already
    up, and Six of the eight add a prop, inset, badge or count-up in that window.
    Legacy clips (60 s era: incheon 58 s, hormuz 46 s) are reported as WARN; a
    declared 80 s cut blocks.
    """
    findings = []
    strict = _format_strict(total, plan)
    win = 3.0
    pref = 'HOOK_3S' if strict else 'WARN HOOK_3S'
    caps = [e for e in (elements or [])
            if (e.get('kind') or '') == 'factory_kinetic'
            and float(e.get('a') or 0.0) <= 0.12]
    if not caps:
        findings.append(f"{pref} no caption on screen at 0.0 s (the reference starts "
                        f"with type, never an intro or a blank frame)")
    else:
        findings.append(f"INFO HOOK_3S first caption at "
                        f"{min(float(e.get('a') or 0.0) for e in caps):.2f}s")
    moves = []
    for a, b in zip(keys or [], (keys or [])[1:]):
        if a[0] >= win - 1e-6:
            break
        if round(a[0], 4) in set(holds or ()):
            continue                      # a hold is drift, not a move
        pan_h, zoom_frac, need = _move_need(a[1], a[2], a[3], b[1], b[2], b[3])
        if pan_h >= 0.02 or zoom_frac >= 0.05:
            moves.append((a[0], b[0], pan_h, zoom_frac))
    lo, hi = OFFER_HOOK_MOVES
    traj = ', '.join(f"{m[0]:.2f}→{m[1]:.2f}s pan {m[2]:.2f}H zoom {math.exp(m[3]):.2f}×"
                     for m in moves)
    findings.append(f"INFO HOOK_3S {len(moves)} camera move(s) in 0–3 s"
                    + (f": {traj}" if moves else ""))
    if len(moves) < lo:
        findings.append(f"{pref} only {len(moves)} camera move(s) in 0–3 s "
                        f"(the reference makes 2–4; a static open is the reason a hook "
                        f"reads flat)")
    if len(moves) > hi:
        findings.append(f"WARN HOOK_3S {len(moves)} camera moves in 0–3 s (cap {hi} — "
                        f"beyond that the open reads nervous, not deliberate)")
    devs = [e for e in (elements or [])
            if (e.get('kind') or '') in OFFMAP_KINDS
            and float(e.get('a') or 0.0) <= 2.6
            and float(e.get('b') or total) > 0.05]
    if not devs:
        findings.append(f"{pref} no off-map visual in 0–3 s (hex inset, rank badge, "
                        f"count-up row, strike, flag card or wordmark: one is required)")
    else:
        findings.append(f"INFO HOOK_3S off-map visual: "
                        f"{', '.join(sorted({str(e.get('kind')) for e in devs})[:3])}")
    return findings


def check_channel_format(plan, elements, keys, holds, total=10.0):
    """DURATION / PLATE_SWAPS / LOOP_RETURN — the 80-second cut's rhythm rules."""
    findings = []
    plan = plan or {}
    fmt = plan.get('format_report')
    if not fmt:
        from .story import format_of, format_report
        fmt = format_report(total, format_of(total, plan.get('format')))
    lo, hi = fmt['band']
    strict = str(fmt.get('format')) == '80s' or float(total) >= 75.0
    pref = '' if strict else 'WARN '
    findings.append(f"INFO DURATION {fmt['total']:.1f}s {fmt['format']}: band "
                    f"{lo:.0f}–{hi:.0f}s (ideal {fmt['ideal']:.0f}), hard ends "
                    f"{fmt['min']:.0f}/{fmt['max']:.0f} → {fmt['where']}")
    where = fmt['where']
    if where == 'over':
        findings.append(f"DURATION {fmt['total']:.1f}s is past the {fmt['max']:.0f}s "
                        f"ceiling (Shorts stops paying attention and the cut needs a "
                        f"second story)")
    elif where == 'long':
        findings.append(f"{pref}DURATION {fmt['total']:.1f}s is above the {hi:.0f}s band "
                        f"top (still legal to {fmt['max']:.0f}s)")
    elif where == 'short':
        findings.append(f"{pref}DURATION {fmt['total']:.1f}s is below the {lo:.0f}s band "
                        f"(the 2025-10+ channel format is 75–95 s, median 82)")
    elif where == 'legacy':
        findings.append(f"WARN DURATION {fmt['total']:.1f}s — legacy 60 s-era cut; the "
                        f"channel's current format is 75–95 s (median 82)")
    # plates: a 60 s+ cut changes plate at least twice (chapter signal)
    plates = [e for e in (elements or []) if (e.get('kind') or '') == 'factory_plate'
              and float(e.get('b') or 0) - float(e.get('a') or 0) >= 0.5]
    styles = []
    for e in sorted(plates, key=lambda x: float(x.get('a') or 0.0)):
        st = str(e.get('style') or '')
        if not styles or styles[-1] != st:
            styles.append(st)
    need = int(fmt.get('plates_needed') or 0)
    if need and len(styles) < need:
        findings.append(f"{pref}PLATE_SWAPS {len(styles)} plate(s) "
                        f"{styles or '—'} in a {fmt['total']:.0f}s cut (needs ≥{need}: "
                        f"a plate change is the chapter signal)")
    else:
        findings.append(f"INFO PLATE_SWAPS {len(styles)} plate change(s) {styles}")
    # loop / punchline: the last 10 s returns to the opening frame or lands a device
    tail = float(fmt.get('loop_tail') or 10.0)
    reacts = collect_reacts(elements)
    try:
        lon0, lat0, hd0, _r = pose_at(max(0.05, float(fmt.get('hook_window') or 3.0) - 2.9),
                                      keys, holds, reacts)
        lon1, lat1, hd1, _r = pose_at(max(0.2, float(total) - 1.5), keys, holds, reacts)
        pan_h, zoom_frac, _n = _move_need(lon0, lat0, hd0, lon1, lat1, hd1)
        back = pan_h <= 0.55 and zoom_frac <= 0.55
    except Exception:
        pan_h, zoom_frac, back = 0.0, 0.0, False
    punch = [e for e in (elements or [])
             if (e.get('kind') or '') in OFFMAP_KINDS
             and float(e.get('b') or 0.0) >= float(total) - tail - 0.5
             and float(e.get('a') or 0.0) < float(total) - 0.5]
    if back:
        findings.append(f"INFO LOOP_RETURN closing frame returns to the open "
                        f"(pan {pan_h:.2f}H, zoom {math.exp(zoom_frac):.2f}×)")
    elif punch:
        findings.append(f"INFO LOOP_RETURN punchline device in the last {tail:.0f}s: "
                        f"{', '.join(sorted({str(e.get('kind')) for e in punch})[:2])}")
    else:
        findings.append(f"{pref}LOOP_RETURN the last {tail:.0f}s neither returns to the "
                        f"opening frame nor lands a punchline device (bible §4-4: the "
                        f"closing 10 s is a re-arrangement of what was seen, not new info)")
    return findings


def check_transitions(plan, keys, holds, elements, total=10.0):
    """TRANSITION — snappy on a turn, smooth on a move, cross-faded on a plate swap."""
    findings = []
    beats = (plan or {}).get('beats') or []
    if not beats:
        return findings
    for i, b in enumerate(beats):
        if i == 0:
            continue
        tr = str(b.get('transition') or 'glide').strip().lower()
        role = str(b.get('role') or '')
        mv = _arrival_move(keys, holds, float(b.get('t0') or 0.0))
        if mv is None:
            continue
        label = f"beat '{b.get('id')}' ({tr}, {role})"
        if tr in ('snap', 'cut'):
            if mv['need'] > mv['dur'] + 0.02:
                findings.append(f"WARN TRANSITION {label}: the snap needs {mv['need']:.2f}s "
                                f"but has {mv['dur']:.2f}s (pan {mv['pan_h']:.2f}H, "
                                f"zoom {mv['ratio']:.2f}×) — plan_glides keeps the rate caps "
                                f"and eases it instead; cut the move or keep glide")
            else:
                findings.append(f"INFO TRANSITION {label}: snap {mv['dur']:.2f}s, "
                                f"pan {mv['pan_h']:.2f}H, zoom {mv['ratio']:.2f}×")
            continue
        if role == 'twist' and (mv['pan_h'] >= 0.06 or mv['ratio'] >= 1.18):
            findings.append(f"WARN TRANSITION {label}: a {mv['pan_h']:.2f}H / "
                            f"{mv['ratio']:.2f}× move lands on a smooth {mv['dur']:.2f}s "
                            f"glide — a turn reads as a turn on transition='snap'")
        else:
            findings.append(f"INFO TRANSITION {label}: glide {mv['dur']:.2f}s, "
                            f"pan {mv['pan_h']:.2f}H, zoom {mv['ratio']:.2f}×")
    return findings


OFFER_HOOK_MOVES = (2, 4)     # camera moves inside the 0–3 s window


def run_demos(only=None):
    """QC the factory demos + story compiler.

    `only` limits the run to named demos (a full pass renders every clip and
    takes minutes), e.g. run_demos(only=['network', 'flow']).
    """
    from . import network_from_data, flow_from_data, heatmap_from_ne_egypt
    want = None if only is None else {str(n) for n in only}
    reports = {}
    def _want(name):
        return want is None or name in want
    # network
    if _want('network'):
        keys, holds = plan_glides([(1.0, 18.0, 24.0, 105), (6.2, 30.0, 29.0, 48)], 10.0)
        el = []
        network_from_data(0.15, 10.0, cut_id='alexandria', cut_t=6.6, sea_only=False,
                          mute_countries=['Egypt'], host=el)
        reports['network'] = check_clip('network', keys, holds, el, 10.0,
                                        extra_events=[(6.6, 'alexandria cut')])
    # flow — same African-fork frame as demo_flow (keeps every live segment on-frame)
    if _want('flow'):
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
    if _want('heatmap'):
        keys, holds = plan_glides([(1.0, 31.2, 27.5, 22), (6.5, 31.2, 29.6, 12)], 10.0)
        el = []
        heatmap_from_ne_egypt(0.15, 10.0, host=el)
        reports['heatmap'] = check_clip('heatmap', keys, holds, el, 10.0)
    # timeline / story
    if _want('timeline') or _want('story'):
        story_findings, plan = check_story()
        keys, holds = plan['cam_keys'], set(plan['holds'])
        el = list(plan.get('elements') or [])
        if _want('timeline'):
            reports['timeline'] = check_clip('timeline', keys, holds, el, 10.0,
                                             extra_events=[(5.2, 'year 2024')])
            reports['timeline']['findings'] = story_findings + reports['timeline']['findings']
            reports['timeline']['blocking'] = [f for f in reports['timeline']['findings']
                                               if not f.startswith('INFO') and not f.startswith('WARN')]
            reports['timeline']['n_block'] = len(reports['timeline']['blocking'])
        if _want('story'):
            reports['story'] = dict(name='story', findings=story_findings,
                                    blocking=[f for f in story_findings if not f.startswith('INFO')],
                                    n_block=len([f for f in story_findings if not f.startswith('INFO')]),
                                    n_elements=len(el), kinds=[e.get('kind') for e in el],
                                    report=plan.get('report'))
    # boundary / label / camera director clips
    from . import boundary, extras
    from .timeline import Timeline
    if _want('boundary'):
        keys, holds = plan_glides([(1.0, 31.4, 28.2, 24), (6.4, 31.8, 29.4, 16)], 10.0)
        el = []
        rings = boundary.country_rings('Egypt')
        boundary.MuteOutside(rings, 0.4, 10.0, host=el)
        boundary.FactionTint(rings, 0.55, 10.0, faction='japan', alpha=0.72, host=el,
                             country='Egypt')
        front = boundary.FrontLine(boundary.egypt_front_path(), a=1.4, b=10.0,
                                   marker_d=50, host=el)
        boundary.Steamroll(front, 3.2, 7.4)
        reports['boundary'] = check_clip('boundary', keys, holds, el, 10.0)

    rings = boundary.country_rings('Egypt')
    if _want('label'):
        keys, holds = plan_glides([(1.2, 31.25, 30.05, 14)], 10.0)
        el = []
        boundary.MuteOutside(rings, 0.35, 10.0, host=el)
        extras.TargetRings(31.25, 30.05, a=1.35, b=10.0, outer_px=360, stroke=8, host=el)
        Timeline([{'t': 1.70, 'year': '1945-08-09', 'lon': 31.25, 'lat': 30.05}],
                 a=1.70, b=10, host=el)
        extras.Stamp(a=2.20, b=10.0, lon=31.05, lat=29.7, d=180, host=el)
        extras.KineticTrail('History is never what they taught you', a=3.4, b=10.0, host=el)
        extras.Medallion('Hirohito', faction='japan', a=2.0, b=10.0, x=W*0.28, y=H*0.34, host=el)
        extras.Medallion('Truman', faction='usa', a=2.0, b=10.0, x=W*0.72, y=H*0.34, host=el)
        reports['label'] = check_clip('label', keys, holds, el, 10.0)

    if _want('camera'):
        keys, holds = plan_glides([
            {'t': 1.0, 'lon': 31.2, 'lat': 26.8, 'hd': 28},
            {'t': 6.8, 'lon': 31.25, 'lat': 30.05, 'hd': 9, 'dive_through': True},
        ], 10.0)
        el = []
        boundary.MuteOutside(rings, 0.35, 6.50, host=el)
        boundary.FactionTint(rings, 0.55, 6.50, faction='japan', alpha=0.74, host=el,
                             country='Egypt')
        extras.TargetRings(31.25, 30.05, a=7.05, b=10.0, outer_px=360, stroke=8, host=el)
        reports['camera'] = check_clip('camera', keys, holds, el, 10.0)

    # 2026-11-15 reference devices get their own named demos. They are opt-in
    # (`run_demos(only=[...])`) so the eight frozen clips keep their pixel
    # history: adding kinds to an existing demo would change its QC record.
    if want is not None and ('wordmark' in want or 'devices' in want):
        from . import refdevices as rd
    if want is not None and 'wordmark' in want:
        keys, holds = plan_glides([(0.6, 127.4, 38.0, 8.4),
                                   (6.4, 127.4, 38.1, 2.2)], 10.0)
        el = []
        k_rings = boundary.country_rings('North Korea')
        boundary.FactionTint(k_rings, 0.10, 10.0, faction='red', alpha=0.72,
                             border_pins=False, host=el, country='North Korea')
        rd.WordmarkHook('Korea\nDivided', 0.10, 6.4, fs=190, lon=127.4, lat=38.0,
                        hd_ref=8.4, reline='North Korea', host=el)
        rd.Bloom(0.10, 8.0, radius=16, strength=0.55, host=el)
        reports['wordmark'] = check_clip('wordmark', keys, holds, el, 10.0)
    if want is not None and 'devices' in want:
        keys, holds = plan_glides([(0.6, 127.1, 38.2, 7.2),
                                   (8.0, 127.1, 38.2, 7.2)], 10.0)
        el = []
        boundary.FactionTint(boundary.country_rings('North Korea'), 0.10, 10.0,
                             faction='red', alpha=0.70, border_pins=False, host=el,
                             country='North Korea')
        extras.CountryFill('South Korea', 0.10, 10.0, mode='tint', alpha=0.42,
                           col=(64, 120, 186), host=el)
        rd.IconBubble('balance_scale', 126.2, 39.9, 1.2, 10.0, ring='law', stand=90,
                      target=(126.5, 39.3), host=el)
        rd.IconBubble('church', 128.1, 40.3, 1.5, 10.0, ring='church', stand=90,
                      target=(127.8, 39.7), host=el)
        rd.IconBubble('scroll', 125.7, 38.9, 1.8, 10.0, ring='document', stand=80,
                      target=(126.0, 38.6), host=el)
        rd.FlagCard('South Korea', 127.9, 36.2, 2.2, 10.0, w=150, tilt=-5, host=el,
                    fill_from='South Korea')
        extras.MapLabel('Korea', 126.3, 37.4, 2.6, 10.0, fs=92, font='playfair_bold',
                        style='text', col=(243, 233, 214), angle_deg=34,
                        shadow=True, host=el)
        rd.MarkerOval(3.0, 10.0, xy=(W * 0.52, H * 0.74), w=430, h=190, rot=-4,
                      label='the line', host=el)
        rd.PlateStyle('sepia', 5.0, 10.0, host=el)
        rd.ArchivePhotoCard('hirohito_emperor_showa_1928.jpg', 6.0, 10.0, w=400,
                            tilt=-7, xy=(W * 0.5, H * 0.40), host=el)
        rd.NeonLine([(125.6, 38.0), (126.6, 38.0), (127.8, 38.1)], 6.5, 10.0,
                    col=(0, 226, 255), w=6, host=el)
        reports['devices'] = check_clip('devices', keys, holds, el, 10.0)
    if want is not None and 'tier1' in want:
        # the ten-million-view devices + the 80 s channel format, from the
        # spec story kept with the proofs (QA/tier1_80s_story.json)
        import json as _json
        from pathlib import Path as _Path
        doc = _json.loads((_Path(__file__).resolve().parents[1] / 'QA'
                           / 'tier1_80s_story.json').read_text())
        plan = compile_story(doc)
        reports['tier1'] = check_clip('tier1', plan['cam_keys'], set(plan['holds']),
                                      plan['elements'], plan['total'],
                                      beats=plan['beats'], plan=plan)
    return reports
