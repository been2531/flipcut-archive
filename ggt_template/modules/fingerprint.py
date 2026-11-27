"""Reference fingerprint scoring. Headless, no AI.

Builds per-story-type target ranges from *external* high-performing refs
(refs_metrics.json harvest + a light pixel pass over each ref mp4) and scores
an episode against them. Out-of-range values become frame_qc checks with fix
rules. Our own channel is never a target (see OWN_CHANNEL_MARKERS).

Metrics (same extractor on refs and on our mp4, so the numbers are comparable):
  cut_rate_per_10s       hard cuts per 10 s (frame-diff + histogram drop)
  text_h_frac            median tallest stroked-text band height / H
  labels_per_frame       median stroked-text blobs on screen
  first_text_t           first on-screen text (s)
  first_graphic_t        first overlay/text (s)
  hook_big_text_t        first big-text card onset (h >= 6% H) — hook payoff
  big_text_cards_per_min big-text card onsets per minute (number-card proxy;
                         no OCR on this box)
Harvest metrics (refs_metrics.json for refs; our mp4 measured with the same
optical-flow / frame-diff method, ported from research/ggt_refs/tools/
measure_motion.py so both sides are comparable):
  pan_h_s_median, zoom_pct_s_median, cam_moves_per_10s, entrances_per_10s

Fingerprint checks are measured on the rendered mp4. They are soft: their fix
rules are queued in out/fingerprint_fixes.json and replayed at the start of the
next render, so the render the owner is reviewing is never altered after the
fact.

Build targets:   python3 -m ggt_template.modules.fingerprint build
Score an mp4:    python3 -m ggt_template.modules.fingerprint score <mp4> [--type route]
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REFS_METRICS = ROOT / 'refs_metrics.json'
REF_FP = ROOT / 'data' / 'ref_fingerprints.json'
TARGETS = ROOT / 'data' / 'fingerprint_targets.json'

# Never use our own channel/outputs as a target.
OWN_CHANNEL_MARKERS = ('globeflip', 'flipcut', 'glob_flip', '/pilots/', '/out/',
                       'shorts_labs', 'ggt_template/')

# Story playlist / series → harvest story type.
PLAYLIST_TYPE = {
    'hidden networks': 'route',
    'global chokepoints': 'route',
    'hidden chokepoints': 'route',
    'global flows': 'route',
    'borders': 'borders',
    'why': 'why',
    'size': 'size',
    'people': 'people',
}

FW, FH = 270, 480          # analysis size (9:16)
FPS = 4.0
BIG_TEXT_FRAC = 0.06

# metric → (fix rule or None, direction note). None = needs_human.
FIX_RULES = {
    'text_h_frac': 'caption_scale',
    'labels_per_frame': 'label_dedupe',
    'first_graphic_t': 'first_graphic_earlier',
    'first_text_t': 'first_graphic_earlier',
    'hook_big_text_t': 'first_graphic_earlier',
    # Owner rule: camera stays locked or one slow single-direction move —
    # pan/zoom fingerprint deltas are advisory only, never auto-fixed.
    'pan_h_s_median': None,
    'zoom_pct_s_median': None,
    'cam_moves_per_10s': None,         # shot structure — human
    'cut_rate_per_10s': None,          # script structure — human
    'big_text_cards_per_min': None,    # needs a number card in the story
    'entrances_per_10s': None,
}

# Reported, never queued, never ratcheted, never escalated (owner rule /
# script structure). labels_per_frame is NOT here: it is a blocking gate
# (render_gates.check_label_density).
ADVISORY_ONLY = {'pan_h_s_median', 'zoom_pct_s_median', 'cam_moves_per_10s',
                 'cut_rate_per_10s', 'entrances_per_10s'}

# Only score metrics both sides measure the same way.
SCORED = ('cut_rate_per_10s', 'text_h_frac', 'labels_per_frame', 'first_text_t',
          'first_graphic_t', 'hook_big_text_t', 'big_text_cards_per_min',
          'pan_h_s_median', 'zoom_pct_s_median', 'cam_moves_per_10s',
          'entrances_per_10s')

# one-sided metrics: only fail if worse in this direction
ONE_SIDED = {
    'first_text_t': 'max',
    'first_graphic_t': 'max',
    'hook_big_text_t': 'max',
}


def is_own_channel(ref_id, rec):
    blob = f"{ref_id} {rec.get('file', '')} {rec.get('channel', '')} {rec.get('group', '')}".lower()
    return any(m in blob for m in OWN_CHANNEL_MARKERS) or rec.get('group') == 'ours'


def story_type(story):
    st = (story or {}).get('story_type') or (story or {}).get('series_type')
    if st:
        return str(st)
    pl = str((story or {}).get('playlist') or '').lower()
    return PLAYLIST_TYPE.get(pl, 'why')


# ---------------------------------------------------------------------------
# Pixel extractor
# ---------------------------------------------------------------------------

def _frames(mp4, fps=FPS, max_s=None):
    cmd = ['nice', '-n', '19', 'ffmpeg', '-hide_banner', '-loglevel', 'error',
           '-threads', '2', '-i', str(mp4)]
    if max_s:
        cmd += ['-t', f'{float(max_s):.2f}']
    cmd += ['-vf', f'fps={fps},scale={FW}:{FH}:flags=area',
            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = FW * FH * 3
    try:
        while True:
            buf = p.stdout.read(n)
            if len(buf) < n:
                break
            yield np.frombuffer(buf, np.uint8).reshape(FH, FW, 3)
    finally:
        p.stdout.close()
        p.wait()


def _text_mask(rgb):
    """Bright/yellow strokes next to dark outline = rendered text."""
    import cv2
    g = rgb.mean(axis=2)
    bright = g > 205
    r, gg, b = rgb[..., 0].astype(int), rgb[..., 1].astype(int), rgb[..., 2].astype(int)
    yellow = (r > 200) & (gg > 170) & (b < 110)
    red = (r > 200) & (gg < 90) & (b < 90)
    fg = (bright | yellow | red).astype(np.uint8)
    dark = (g < 70).astype(np.uint8)
    k = np.ones((3, 3), np.uint8)
    near_dark = cv2.dilate(dark, k, iterations=1)
    return (fg & near_dark).astype(np.uint8)


def _text_bands(mask):
    rows = mask.sum(axis=1)
    on = rows >= max(4, FW * 0.015)
    bands = []
    i = 0
    n = len(on)
    while i < n:
        if on[i]:
            j = i
            gap = 0
            while j + 1 < n and (on[j + 1] or gap < 2):
                gap = 0 if on[j + 1] else gap + 1
                j += 1
            h = j - i + 1 - gap
            if h >= FH * 0.012:
                bands.append((i, i + h))
            i = j + 1
        else:
            i += 1
    return bands


def _blobs(mask):
    import cv2
    k = np.ones((5, 9), np.uint8)
    m = cv2.dilate(mask, k, iterations=1)
    n, _, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    cnt = 0
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area >= 60 and h >= FH * 0.012 and w >= 10:
            cnt += 1
    return cnt


def _sat(rgb):
    mx = rgb.max(axis=2).astype(np.float32)
    mn = rgb.min(axis=2).astype(np.float32)
    s = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0)
    return float(((s > 0.6) & (mx > 150)).mean())


def video_fingerprint(mp4, max_s=None):
    prev = None
    prev_hist = None
    cuts = 0
    text_h = []
    blobs = []
    first_text_t = None
    first_graphic_t = None
    big_on = False
    big_onsets = []
    s0 = None
    n = 0
    for i, fr in enumerate(_frames(mp4, max_s=max_s)):
        t = i / FPS
        n += 1
        g = fr.mean(axis=2)
        hist = np.histogram(g, bins=32, range=(0, 255))[0].astype(np.float32)
        hist /= max(hist.sum(), 1)
        if prev is not None:
            mad = float(np.abs(g - prev).mean())
            corr = float(np.minimum(hist, prev_hist).sum())
            if mad > 38 and corr < 0.55:
                cuts += 1
        prev, prev_hist = g, hist
        m = _text_mask(fr)
        bands = _text_bands(m)
        hmax = max((b - a for a, b in bands), default=0) / FH
        if bands:
            text_h.append(hmax)
            blobs.append(_blobs(m))
            if first_text_t is None:
                first_text_t = t
        else:
            blobs.append(0)
        s = _sat(fr)
        if s0 is None:
            s0 = s
        if first_graphic_t is None and (bands or s - s0 > 0.01):
            first_graphic_t = t
        big = hmax >= BIG_TEXT_FRAC
        if big and not big_on:
            big_onsets.append(t)
        big_on = big
    dur = n / FPS if n else 0.0
    return {
        'duration': round(dur, 2),
        'cut_rate_per_10s': round(cuts / max(dur, 1e-6) * 10.0, 3),
        'text_h_frac': round(float(np.median(text_h)), 4) if text_h else 0.0,
        'labels_per_frame': round(float(np.median(blobs)), 2) if blobs else 0.0,
        'first_text_t': None if first_text_t is None else round(first_text_t, 2),
        'first_graphic_t': None if first_graphic_t is None else round(first_graphic_t, 2),
        'hook_big_text_t': round(big_onsets[0], 2) if big_onsets else None,
        'big_text_cards_per_min': round(len(big_onsets) / max(dur, 1e-6) * 60.0, 3),
    }


# ---------------------------------------------------------------------------
# Motion metrics — same method as research/ggt_refs/tools/measure_motion.py
# (optical_flow_series + local_events), so our mp4 is comparable to the
# refs_metrics.json harvest numbers.
# ---------------------------------------------------------------------------

def _gray_frames(mp4, hz, size):
    w, h = size
    cmd = ['nice', '-n', '19', 'ffmpeg', '-hide_banner', '-loglevel', 'error',
           '-threads', '2', '-i', str(mp4), '-vf', f'fps={hz},scale={w}:{h}:flags=area',
           '-f', 'rawvideo', '-pix_fmt', 'gray', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    n = w * h
    try:
        while True:
            buf = p.stdout.read(n)
            if len(buf) < n:
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w)
    finally:
        p.stdout.close()
        p.wait()


def motion_metrics(mp4, max_s=None):
    import cv2
    hz = 6
    Z, P, moving, times = [], [], [], []
    prev = None
    for i, g in enumerate(_gray_frames(mp4, hz, (270, 480))):
        t = i / hz
        if max_s and t > max_s:
            break
        if prev is not None:
            z = pan = 0.0
            p0 = cv2.goodFeaturesToTrack(prev, 300, 0.01, 6)
            if p0 is not None and len(p0) > 12:
                p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p0, None)
                a, b = p0[st == 1], p1[st == 1]
                if len(a) > 12:
                    M, inl = cv2.estimateAffinePartial2D(a, b, ransacReprojThreshold=2.0)
                    if M is not None and inl.sum() > 10:
                        sc = float(np.hypot(M[0, 0], M[1, 0]))
                        z = abs(np.log(sc)) * hz * 100
                        pan = float(np.hypot(M[0, 2], M[1, 2])) * hz / 480
            Z.append(z)
            P.append(pan)
            moving.append(z > 1.0 or pan > 0.02)
            times.append(t)
        prev = g
    segs, in_m = 0, False
    for m in moving:
        if m and not in_m:
            segs += 1
        in_m = m
    T = times[-1] if times else 0.0
    # local graphic events (entrances)
    sig = []
    prevg = None
    for i, g in enumerate(_gray_frames(mp4, 10, (108, 192))):
        t = i / 10
        if max_s and t > max_s:
            break
        g = g.astype(np.int16)
        if prevg is not None:
            d = np.abs(g - prevg)
            sig.append((t, float(np.percentile(d, 98))))
        prevg = g
    ev = []
    if sig:
        tt = np.array([x[0] for x in sig])
        p98 = np.array([x[1] for x in sig])
        thr = max(25, float(np.median(p98)) * 2.2)
        for k in range(1, len(tt) - 1):
            if p98[k] >= thr and p98[k] >= p98[k - 1] and p98[k] >= p98[k + 1] and \
                    (not ev or tt[k] - ev[-1] > 0.35):
                ev.append(float(tt[k]))
    Te = sig[-1][0] if sig else 0.0
    return {
        'zoom_pct_s_median': round(float(np.median(Z)), 2) if Z else None,
        'pan_h_s_median': round(float(np.median(P)), 3) if P else None,
        'cam_moves_per_10s': round(segs / max(0.1, T) * 10, 2),
        'entrances_per_10s': round(len(ev) / max(0.1, Te) * 10, 2),
    }


# ---------------------------------------------------------------------------
# Plan-side metrics (informational; not scored — different method from refs)
# ---------------------------------------------------------------------------

def plan_metrics(plan):
    from .core import pose_at, Cam, collect_reacts, H
    keys = plan.get('cam_keys') or []
    holds = set(plan.get('holds') or [])
    total = float(plan.get('total') or 0)
    out = {}
    if keys and total > 0:
        reacts = collect_reacts(plan.get('elements'))
        dt = 0.1
        pans, zooms, moving = [], [], []
        prev = pose_at(0.0, keys, holds, reacts)
        t = dt
        while t <= total + 1e-6:
            cur = pose_at(t, keys, holds, reacts)
            cam0 = Cam(*prev)
            x, y = cam0(cur[0], cur[1])
            from .core import W
            pan = math.hypot(x - W / 2, y - H / 2) / H / dt
            zoom = abs(math.log(max(cur[2], 1e-6) / max(prev[2], 1e-6))) / dt * 100
            m = pan > 0.01 or zoom > 2.0
            moving.append(m)
            if m:
                pans.append(pan)
                zooms.append(zoom)
            prev = cur
            t += dt
        out['pan_h_s_median'] = round(float(np.median(pans)), 4) if pans else 0.0
        out['zoom_pct_s_median'] = round(float(np.median(zooms)), 3) if zooms else 0.0
        # glide durations = consecutive moving runs
        runs, run = [], 0
        for m in moving:
            if m:
                run += 1
            elif run:
                runs.append(run * dt)
                run = 0
        if run:
            runs.append(run * dt)
        runs = [r for r in runs if r >= 0.3]
        out['glide_dur_med'] = round(float(np.median(runs)), 3) if runs else 0.0
    els = [e for e in plan.get('elements') or []
           if e.get('a') is not None and str(e.get('kind', '')).startswith('factory_')]
    if total > 0:
        out['entrances_per_10s'] = round(len(els) / total * 10.0, 3)
        out['beats_per_10s'] = round(len(plan.get('beats') or []) / total * 10.0, 3)
    return out


# ---------------------------------------------------------------------------
# Targets
# ---------------------------------------------------------------------------

def _ref_records():
    d = json.loads(REFS_METRICS.read_text(encoding='utf-8'))
    out = {}
    for rid, rec in (d.get('refs') or {}).items():
        if is_own_channel(rid, rec):
            continue
        out[rid] = rec
    return out


def build_ref_fingerprints(max_s=60.0, only=None, log=print):
    cache = {}
    if REF_FP.is_file():
        cache = json.loads(REF_FP.read_text(encoding='utf-8')).get('refs') or {}
    recs = _ref_records()
    for rid, rec in recs.items():
        if only and rid not in only:
            continue
        mp4 = Path(rec.get('file') or '')
        if rid in cache or not mp4.is_file():
            continue
        fp = video_fingerprint(mp4, max_s=max_s)
        fp['file'] = str(mp4)
        cache[rid] = fp
        log(f'{rid}: {fp}')
        REF_FP.write_text(json.dumps({
            'note': 'Pixel fingerprints of external refs (first 60 s). Own channel excluded.',
            'fps': FPS, 'size': [FW, FH], 'refs': cache,
        }, indent=1) + '\n', encoding='utf-8')
    return cache


HARVEST_KEYS = ('pan_h_s_median', 'zoom_pct_s_median', 'cam_moves_per_10s', 'entrances_per_10s')


def build_targets():
    recs = _ref_records()
    fps = {}
    if REF_FP.is_file():
        fps = json.loads(REF_FP.read_text(encoding='utf-8')).get('refs') or {}
    rows = {}
    for rid, rec in recs.items():
        row = {k: rec.get(k) for k in HARVEST_KEYS}
        row.update({k: v for k, v in (fps.get(rid) or {}).items() if k in SCORED})
        row['types'] = list(rec.get('types') or [])
        row['group'] = rec.get('group')
        rows[rid] = row
    types = sorted({t for r in rows.values() for t in r['types']})
    targets = {}
    for st in types + ['all']:
        sel = {k: r for k, r in rows.items() if st == 'all' or st in r['types']}
        rng = {}
        for m in SCORED:
            vals = [float(r[m]) for r in sel.values() if r.get(m) is not None]
            if len(vals) < 3:
                continue
            lo, hi = np.percentile(vals, 20), np.percentile(vals, 80)
            rng[m] = {'lo': round(float(lo), 4), 'hi': round(float(hi), 4),
                      'median': round(float(np.median(vals)), 4), 'n': len(vals)}
        targets[st] = {'refs': sorted(sel), 'n': len(sel), 'ranges': rng}
    doc = {
        'note': ('Per-story-type target ranges (p20–p80) from external high-performing '
                 'refs only. Our own channel is never a target.'),
        'own_channel_excluded': list(OWN_CHANNEL_MARKERS),
        'sources': [str(REFS_METRICS.name), str(REF_FP.name)],
        'types': targets,
    }
    TARGETS.write_text(json.dumps(doc, indent=1) + '\n', encoding='utf-8')
    return doc


def load_targets(st):
    if not TARGETS.is_file():
        return None
    d = json.loads(TARGETS.read_text(encoding='utf-8'))
    types = d.get('types') or {}
    t = types.get(st)
    base = types.get('all') or {}
    if not t:
        return base
    # fill thin per-type metrics from 'all'
    rng = dict(base.get('ranges') or {})
    rng.update(t.get('ranges') or {})
    return {**t, 'ranges': rng}


def score(metrics, st, plan=None):
    tg = load_targets(st)
    checks = []
    if not tg:
        return checks
    for m, r in (tg.get('ranges') or {}).items():
        v = metrics.get(m)
        if v is None:
            continue
        lo, hi = float(r['lo']), float(r['hi'])
        side = ONE_SIDED.get(m)
        if side == 'max':
            ok = float(v) <= hi + 1e-9
        else:
            ok = lo - 1e-9 <= float(v) <= hi + 1e-9
        checks.append({
            'name': f'fingerprint_{m}', 'pass': ok, 'beat': '', 't': None,
            'metric': float(v), 'limit': [lo, hi], 'detail':
                f"FINGERPRINT {m}={v} target {lo}–{hi} ({st}, n={r.get('n')})",
            'fix': None if ok else FIX_RULES.get(m),
            'direction': None if ok else ('up' if float(v) < lo else 'down'),
            'metric_key': m,
        })
    return checks


def episode_metrics(plan, mp4=None, max_s=60.0):
    """Scored metrics come from the rendered mp4 only (same extractors as refs)."""
    m = {}
    if mp4 and Path(mp4).is_file():
        m.update(video_fingerprint(mp4, max_s=max_s))
        m.update(motion_metrics(mp4, max_s=max_s))
    return m


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd')
    b = sub.add_parser('build')
    b.add_argument('--only', nargs='*')
    s = sub.add_parser('score')
    s.add_argument('mp4')
    s.add_argument('--type', default='route')
    args = ap.parse_args(argv)
    if args.cmd == 'build':
        build_ref_fingerprints(only=args.only)
        d = build_targets()
        print(json.dumps({k: v['n'] for k, v in d['types'].items()}))
    elif args.cmd == 'score':
        m = episode_metrics(None, args.mp4)
        print(json.dumps(m, indent=1))
        for c in score(m, args.type):
            print(('PASS ' if c['pass'] else 'FAIL ') + c['detail'])
    else:
        ap.print_help()
    return 0


if __name__ == '__main__':
    sys.exit(main())
