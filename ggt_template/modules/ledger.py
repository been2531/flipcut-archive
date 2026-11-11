"""Self-improvement ratchet. Headless, no AI. No retention analytics.

Every episode run appends its scores to QA/metrics_ledger.jsonl. Each
fingerprint metric is turned into a 0–1 closeness score against the
*reference* target range (1.0 = inside the refs' p20–p80). A passed episode
raises the floor: later episodes may not score below the best passed value on
any metric. The target itself stays the references (fingerprint_targets.json);
the ledger only ever sets floors.

A regression becomes a frame_qc check with the same fix rule as the
fingerprint metric (pushes toward the reference range); with no rule it is
needs_human → 🙋.
"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LEDGER = ROOT / 'QA' / 'metrics_ledger.jsonl'
EPS = 0.02


def closeness(v, lo, hi, one_sided=None):
    """1.0 inside [lo, hi]; decays with distance relative to the range width."""
    v, lo, hi = float(v), float(lo), float(hi)
    if one_sided == 'max':
        lo = float('-inf')
    if lo <= v <= hi:
        return 1.0
    width = max(hi - (lo if lo != float('-inf') else hi), abs(hi) * 0.25, 1e-6)
    d = (lo - v) if v < lo else (v - hi)
    return round(max(0.0, 1.0 - d / width), 4)


def metric_scores(metrics, st):
    from .fingerprint import load_targets, ONE_SIDED
    tg = load_targets(st) or {}
    out = {}
    for m, r in (tg.get('ranges') or {}).items():
        v = (metrics or {}).get(m)
        if v is None:
            continue
        out[m] = closeness(v, r['lo'], r['hi'], ONE_SIDED.get(m))
    return out


def read(path=LEDGER):
    if not Path(path).is_file():
        return []
    rows = []
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def floors(st=None, exclude=None, path=LEDGER):
    """Best passed score per metric (optionally per story type)."""
    best = {}
    for r in read(path):
        if not r.get('passed'):
            continue
        if exclude and r.get('episode') == exclude:
            continue
        if st and r.get('story_type') not in (st, None):
            continue
        for m, s in (r.get('scores') or {}).items():
            if s is None:
                continue
            if m not in best or s > best[m][0]:
                best[m] = (float(s), r.get('episode'))
    return best


def ratchet_checks(metrics, st, exclude=None, path=LEDGER):
    from .fingerprint import FIX_RULES, load_targets
    scores = metric_scores(metrics, st)
    fl = floors(st, exclude=exclude, path=path)
    tg = (load_targets(st) or {}).get('ranges') or {}
    out = []
    from .fingerprint import ADVISORY_ONLY
    for m, (floor, ep) in fl.items():
        if m in ADVISORY_ONLY:
            continue
        s = scores.get(m)
        if s is None:
            continue
        ok = s >= floor - EPS
        v = float(metrics.get(m))
        r = tg.get(m) or {}
        direction = None
        if not ok and r:
            direction = 'up' if v < float(r['lo']) else 'down'
        out.append({
            'name': f'ratchet_{m}', 'pass': ok, 'beat': '', 't': None,
            'metric': s, 'limit': floor,
            'detail': f"RATCHET {m} score {s:.3f} < floor {floor:.3f} (best passed: {ep})"
                      if not ok else f"RATCHET {m} score {s:.3f} ≥ floor {floor:.3f}",
            'fix': None if ok else FIX_RULES.get(m),
            'direction': direction, 'metric_key': m,
        })
    return out


def _git_sha():
    try:
        return subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=str(ROOT),
                              capture_output=True, text=True, check=False).stdout.strip()
    except Exception:
        return ''


def append(episode, st, metrics, passed, qc=None, path=LEDGER, extra=None):
    rec = {
        'ts': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'episode': episode,
        'story_type': st,
        'sha': _git_sha(),
        'passed': bool(passed),
        'metrics': metrics or {},
        'scores': metric_scores(metrics, st),
        'qc': qc or {},
    }
    if extra:
        rec.update(extra)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'a', encoding='utf-8') as f:
        f.write(json.dumps(rec, ensure_ascii=False, default=str) + '\n')
    return rec
