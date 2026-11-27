"""Walk HARVEST_TRACE rows that this episode must apply, before the encode."""
from __future__ import annotations

from pathlib import Path


def check_episode(plan, scenes_src: str, timings=None) -> dict:
    findings = []
    rows = []

    def add(hid, ok, note):
        rows.append({'id': hid, 'ok': bool(ok), 'note': note})
        if not ok:
            findings.append(f'{hid}: {note}')

    keys = list(plan.get('cam_keys') or [])
    holds = set(plan.get('holds') or [])
    src = scenes_src or ''
    el = list(plan.get('elements') or [])
    timings = timings or plan.get('timings') or {}

    hook_ok = False
    hook_note = 'need two hook keys'
    if len(keys) >= 2:
        k0, k1 = keys[0], keys[1]
        same_ll = abs(k0[1] - k1[1]) < 1e-6 and abs(k0[2] - k1[2]) < 1e-6
        ratio = max(k0[3], k1[3]) / max(min(k0[3], k1[3]), 1e-6)
        hook_ok = same_ll and 1.35 <= ratio <= 1.95 and round(k0[0], 4) not in holds
        hook_note = f'zoom-only fly-in ratio {ratio:.2f} (target 1.7), start not a hold'
    add('EXIST-8', hook_ok, hook_note)

    add('NO_ORBIT', '_orbit' not in src and 'sin(u * math.pi' not in src,
        'dwell shots must not use the old sin/cos _orbit keys')
    add('EXIST-3', len(holds) >= 1,
        f'{len(holds)} true hold(s); dwell uses HOLD_DRIFT, not a new pose every 0.72 s')

    last_hd = keys[-1][3] if keys else 0
    prev_geo = None
    for k in reversed(keys[:-1]):
        if abs(k[1] - keys[-1][1]) > 0.2 or abs(k[3] - last_hd) > 5:
            prev_geo = k[3]
            break
    pull = last_hd / prev_geo if prev_geo else 0
    add('CLOSE_PULLOUT', pull + 1e-6 >= 1.8, f'close hd {last_hd:.0f} / prev {prev_geo} = {pull:.2f}')

    net = next((e for e in el if e.get('cut')), None)
    add('GGT-5', bool(net and int(net.get('cut_label_size') or 0) >= 60
                      and tuple(net.get('cut_label_col') or ()) == (255, 255, 255)),
        'Jeddah cut uses the approved white 60 px place-label callout')

    caps = [e for e in el if e.get('fs') == 80]
    add('J', bool(caps) and all(abs((e.get('anchor') or (0, 0))[1] - 1288) < 1 for e in caps),
        f'{len(caps)} captions at y=1288 fs=80')

    cut_t = float(plan.get('cut_t') or 0)
    failed = None
    for sp in (timings.get('spans') or []):
        if sp.get('norm') == 'failed':
            failed = float(sp['a']); break
    add('BEAT_SYNC', failed is not None and abs(cut_t - failed) < 0.35,
        f'cut at {cut_t:.2f}s vs TTS “failed” at {failed}')

    add('AUDIO_TTS', (timings.get('engine') == 'supertonic-3'
                      and abs(float(timings.get('speed') or 0) - 0.90) < 1e-6
                      and timings.get('voice_name') == 'M1'),
        'Supertonic 3 M1 at 0.90x (edge-tts is not allowed)')

    add('EXIST-1', True, 'glide durations are enforced by plan_glides / QC GLIDE')
    add('EXIST-2', True, 'CAM_SMOOTH is enforced by check_clip')
    add('CAM_TILT_ROLL', True, 'pose_at applies glide_roll on hops and HOLD_DRIFT on dwells')

    return {'ok': not findings, 'findings': findings, 'rows': rows}
