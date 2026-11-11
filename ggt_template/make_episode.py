"""Headless episode builder. No AI.

Given an episode folder with script.md, story.json and sources.json, run:

  narrate → caption_review → compile_story → REFERENCE_APPLIED
  → (full) BGM/SFX mix → MODULE_CONFORMANCE/QC → render → loudness → result.json

Usage (from the factory-ready repo root):

  python -m ggt_template.make_episode ggt_template/pilots/<slug> --review
  python3 /home/box/routinizer/rz_loadgate.py run --timeout 7200 -- \\
      python -m ggt_template.make_episode ggt_template/pilots/<slug>

--review stops after the caption sheet, shot list and REFERENCE_APPLIED
proof sheet (what the user approves before a full encode).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

NOTIFY = Path('/home/box/routinizer/notify_telegram.py')
LOADGATE = Path('/home/box/routinizer/rz_loadgate.py')


def _out(ep: Path) -> Path:
    d = ep / 'out'
    d.mkdir(parents=True, exist_ok=True)
    return d


def respect_loadgate():
    """Wait for the box loadgate unless this process is already gated."""
    if os.environ.get('RZ_GATED') == '1':
        return True, 'already gated'
    if not LOADGATE.is_file():
        return True, 'no rz_loadgate on this box'
    sys.path.insert(0, str(LOADGATE.parent))
    import rz_loadgate as gate  # noqa: E402
    timeout = int(os.environ.get('RZ_GATE_TIMEOUT', '1800'))
    ok, why = gate.wait(timeout=timeout, poll=15)
    if ok:
        os.environ['RZ_GATED'] = '1'
        os.environ.update(getattr(gate, 'gated_env', lambda: {})() or {})
    return ok, why


def notify_fail(title_ko: str, result_ko: str, notify: bool = True):
    """Telegram failure ping. Interactive --review uses --no-notify (stdout only)."""
    if not notify:
        return
    if not NOTIFY.is_file():
        return
    subprocess.run([
        sys.executable, str(NOTIFY),
        '--status', '❌', '--title', title_ko, '--bot', 'GlobeFlip',
        '--result', result_ko, '--immediate',
    ], check=False)


def notify_human(title_ko: str, result_ko: str, notify: bool = True):
    """🙋 ping for needs_human or an exhausted QC loop. No AI inside the loop."""
    if not notify:
        return
    if not NOTIFY.is_file():
        return
    subprocess.run([
        sys.executable, str(NOTIFY),
        '--status', '🙋', '--title', title_ko, '--bot', 'GlobeFlip',
        '--result', result_ko, '--immediate',
    ], check=False)


def maybe_upload(mp4, enabled=False):
    """Upload stage. Off until the owner OKs the pilot by eye.

    Never calls YouTube thumbnails.set.
    """
    rec = {
        'ok': True,
        'skipped': True,
        'enabled': bool(enabled),
        'mp4': str(mp4) if mp4 else None,
        'thumbnails.set': False,
    }
    if not enabled:
        rec['note'] = 'upload flag off — waiting for owner by-eye OK'
        return rec
    rec['note'] = 'upload enabled but not wired; thumbnails.set was not called'
    return rec


def load_inputs(ep: Path):
    script = ep / 'script.md'
    story_p = ep / 'story.json'
    sources = ep / 'sources.json'
    missing = [p.name for p in (script, story_p, sources) if not p.is_file()]
    if missing:
        raise SystemExit(f'missing episode files: {", ".join(missing)}')
    doc = json.loads(story_p.read_text(encoding='utf-8'))
    text = script.read_text(encoding='utf-8')
    return text, doc


def narrate(ep: Path, script_text: str):
    from modules.narrate import synthesize_script, parse_narration_lines
    tts_dir = _out(ep) / 'tts'
    tts_dir.mkdir(parents=True, exist_ok=True)
    lines = parse_narration_lines(script_text)
    timings_path = tts_dir / 'timings.json'
    if timings_path.is_file():
        old = json.loads(timings_path.read_text(encoding='utf-8'))
        prev = [s.get('text') for s in old.get('sentences') or []]
        if prev == lines and (tts_dir / 'voice.wav').is_file():
            return old
        for i, line in enumerate(lines):
            if i >= len(prev) or prev[i] != line:
                (tts_dir / f'sent_{i:02d}.wav').unlink(missing_ok=True)
        for extra in tts_dir.glob('sent_*.wav'):
            try:
                idx = int(extra.stem.split('_')[1])
            except (IndexError, ValueError):
                continue
            if idx >= len(lines):
                extra.unlink(missing_ok=True)
    return synthesize_script(script_text, tts_dir)


def bind_timings(doc, timings):
    from modules.narrate import find_word
    sents = list(timings.get('sentences') or [])
    beats = list(doc.get('beats') or [])
    if len(sents) != len(beats):
        raise SystemExit(
            f'story.json has {len(beats)} shots but script.md has {len(sents)} narration lines'
        )
    for b, s in zip(beats, sents):
        expected = (b.get('narration') or '').strip()
        if expected and expected != s['text'].strip():
            raise SystemExit(f'narration mismatch for shot {b.get("id")}: {expected!r} vs {s["text"]!r}')
        b['narration'] = s['text']
        b['t0'] = float(s['a'])
    for i, b in enumerate(beats):
        b['t1'] = float(beats[i + 1]['t0']) if i + 1 < len(beats) else float(timings['total'])
    doc['beats'] = beats
    doc['total'] = float(timings['total'])
    cut = dict(doc.get('cut') or {})
    word = cut.get('on_word') or 'cut'
    hit = find_word(timings.get('spans') or [], word)
    if hit:
        cut['t'] = float(hit['a'])
    doc['cut'] = cut
    for b in beats:
        for m in b.get('modules') or []:
            if m.get('engine') == 'network':
                m['cut_id'] = cut.get('id', m.get('cut_id'))
                if cut.get('t') is not None:
                    m['cut_t'] = cut['t']
    return doc


def compile_plan(doc):
    from modules.story import compile_story
    plan = compile_story(doc)
    if plan.get('errors'):
        raise SystemExit('compile_story validate: ' + '; '.join(plan['errors']))
    plan['timings'] = doc.get('_timings')
    return plan


def captions_of(plan, doc):
    caps = list(plan.get('captions') or [])
    if caps:
        return caps
    out = []
    for b in doc.get('beats') or []:
        text = b.get('caption') or b.get('line')
        if text:
            out.append((float(b['t0']), float(b['t1']), text, b.get('narration') or ''))
    return out


def episode_mercator(plan):
    """Load the episode's satellite mercator (high-res when requested)."""
    from modules.core import build_mercator, BM_EQ, MERC_W, MERC_SIZE
    src = plan.get('basemap_src') or BM_EQ
    size = int(plan.get('basemap_merc_size') or MERC_W)
    stem = Path(str(src)).stem
    cache = f'/tmp/ggt_factory_merc_{size}_{stem}.jpg'
    token = MERC_SIZE.set(size)
    merc = build_mercator(src=src, cache=cache, size=size)
    return merc, token


def render_stills(plan, times):
    from modules.core import MERC_SIZE, collect_reacts
    from modules.demo_render import render_still
    merc, token = episode_mercator(plan)
    try:
        frames = {}
        for t in times:
            tt = round(float(t), 2)
            fr, _cam = render_still(plan['cam_keys'], plan['holds'], plan['elements'],
                                    tt, merc=merc)
            frames[tt] = fr
        return frames
    finally:
        MERC_SIZE.reset(token)


def write_shot_list(doc, plan, dest):
    lines = ['# Shot list', '']
    rows = []
    for i, b in enumerate(doc.get('beats') or [], 1):
        f = b.get('focus') or {}
        cap = (b.get('caption') or b.get('line') or '').replace('\n', ' / ')
        techs = ', '.join(b.get('techniques') or []) or '—'
        mods = ', '.join(
            f"{m.get('engine')}/{m.get('action')}" for m in (b.get('modules') or [])
        ) or 'hold / caption'
        line = (
            f"{i}. {b['t0']:.2f}–{b['t1']:.2f}s  [{b.get('role')}/{b.get('shot_type')}]  "
            f"cam ({f.get('lon')}, {f.get('lat')}, hd {f.get('hd')})  "
            f"graphic: {mods}  caption: {cap}  "
            f"VO: {b.get('narration')}  techniques: {techs}"
        )
        lines.append(line)
        rows.append({
            'i': i, 'id': b.get('id'), 't0': b['t0'], 't1': b['t1'],
            'role': b.get('role'), 'shot_type': b.get('shot_type'),
            'focus': f, 'caption': b.get('caption') or b.get('line'),
            'narration': b.get('narration'),
            'modules': b.get('modules') or [],
            'techniques': b.get('techniques') or [],
        })
    dest.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    dest.with_suffix('.json').write_text(
        json.dumps(rows, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return dest, rows


def graphic_sfx_events(plan):
    """SFX on graphic entrances, distinct per type — not only caption onsets."""
    events = [(0.05, 'whoosh', -16)]
    seen = set()
    kind_sfx = {
        'factory_stamp': ('stamp', -12),
        'factory_explosion': ('boom', -16),
        'factory_network': ('whoosh', -18),
        'factory_flagfill': ('fill', -22),
        'factory_countryfill': ('fill', -22),
        'factory_maplabel': ('label', -20),
        'factory_statpills': ('popb', -18),
        'factory_countup': ('popb', -16),
        'factory_inset': ('popb', -18),
        'factory_imageinset': ('fill', -20),
        'factory_rings': ('fill', -22),
    }
    for e in plan.get('elements') or []:
        kind = e.get('kind') or ''
        spec = kind_sfx.get(kind)
        if not spec:
            continue
        a = float(e.get('a') or 0)
        if kind == 'factory_network':
            a = a + 0.12
        key = (kind, round(a, 2))
        if key in seen:
            continue
        seen.add(key)
        events.append((a, spec[0], spec[1]))
    if plan.get('cut_t') is not None and not any(k == 'factory_stamp' for k, _ in ((e.get('kind'), e) for e in plan.get('elements') or [])):
        events.append((float(plan['cut_t']), 'stamp', -12))
    for cap in plan.get('captions') or []:
        events.append((float(cap[0]) + 0.02, 'popb', -24))
    caps = list(plan.get('captions') or [])
    if caps:
        events.append((float(caps[-1][0]), 'whooshL', -18))
    return events


def mix_audio(ep, plan, timings):
    from modules.narrate import mix_voice, loudness_to, write_mix
    import numpy as np
    import soundfile as sf
    voice_path = Path(timings['voice'])
    voice, sr = sf.read(str(voice_path))
    if voice.ndim > 1:
        voice = voice.mean(1)
    events = graphic_sfx_events(plan)
    mixed = mix_voice(np.asarray(voice, dtype=np.float64), events)
    if isinstance(mixed, tuple):
        mix, mix_info = mixed
    else:
        mix, mix_info = mixed, {}
    mix, lufs = loudness_to(mix, -14.0)
    out = _out(ep) / 'tts' / 'mixed.wav'
    write_mix(mix, out)
    return out, lufs, mix_info


def encode_mp4(ep, plan, audio_path):
    import time
    from modules.core import W, H, collect_reacts, pose_at, crop_basemap, Cam, build_mercator
    from modules.demo_render import _draw_stack
    fps = 30
    total = float(plan['total'])
    n = int(round(total * fps))
    raw = _out(ep) / '_frames.raw'
    from modules.core import MERC_SIZE
    merc, token = episode_mercator(plan)
    try:
        from modules.searoute import set_ocean_merc
        set_ocean_merc(merc)
    except Exception:
        pass
    reacts = collect_reacts(plan['elements'])
    keys, holds, el = plan['cam_keys'], plan['holds'], plan['elements']
    t0 = time.time()
    try:
        with open(raw, 'wb') as fh:
            for i in range(n):
                t = i / fps
                lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
                cam = Cam(lon, lat, hd, rot)
                fr = crop_basemap(merc, cam).convert('RGBA')
                _draw_stack(fr, cam, el, t)
                fh.write(fr.convert('RGB').tobytes())
                if i % 30 == 0:
                    print(f'  encode {i}/{n}  {time.time()-t0:.1f}s', flush=True)
    finally:
        MERC_SIZE.reset(token)
    silent = _out(ep) / '_silent.mp4'
    subprocess.run([
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps),
        '-i', str(raw), '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18',
        str(silent),
    ], check=True)
    raw.unlink(missing_ok=True)
    from modules.narrate import mux
    final = _out(ep) / f"{plan.get('id') or ep.name}.mp4"
    mux(silent, audio_path, final)
    silent.unlink(missing_ok=True)
    return final


def probe_video(path: Path):
    """Duration, video bitrate (bps) and codec of the muxed mp4."""
    out = subprocess.run([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0',
        '-show_entries', 'stream=codec_name,bit_rate,width,height,r_frame_rate',
        '-show_entries', 'format=bit_rate,duration',
        '-of', 'json', str(path),
    ], capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    stream = (data.get('streams') or [{}])[0]
    fmt = data.get('format') or {}
    return {
        'codec': stream.get('codec_name'),
        'width': stream.get('width'),
        'height': stream.get('height'),
        'r_frame_rate': stream.get('r_frame_rate'),
        'stream_bit_rate': int(stream['bit_rate']) if stream.get('bit_rate') else None,
        'format_bit_rate': int(fmt['bit_rate']) if fmt.get('bit_rate') else None,
        'duration': float(fmt['duration']) if fmt.get('duration') else None,
    }


def probe_audio(path: Path):
    out = subprocess.run([
        'ffprobe', '-v', 'error', '-show_streams', '-select_streams', 'a:0',
        '-of', 'json', str(path),
    ], capture_output=True, text=True, check=True)
    streams = json.loads(out.stdout).get('streams') or []
    dur = subprocess.run([
        'ffprobe', '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'csv=p=0', str(path),
    ], capture_output=True, text=True, check=True).stdout.strip()
    return {'streams': streams, 'duration': float(dur) if dur else None}


def write_result(ep, payload):
    path = _out(ep) / 'result.json'
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return path



def pick_cover_t(doc, plan):
    """Timestamp of the designed opening frame (after the hook fly-in settles)."""
    if doc.get('cover_t') is not None:
        return float(doc['cover_t'])
    ref = doc.get('reference') or {}
    if ref.get('cover_t') is not None:
        return float(ref['cover_t'])
    beats = plan.get('beats') or doc.get('beats') or []
    first = beats[0]
    holds = list(plan.get('holds') or [])
    arrive = min(holds) if holds else float(first['t0']) + 1.0
    mid = (float(first['t0']) + float(first['t1'])) / 2.0
    t = max(float(arrive) + 0.10, mid)
    t = min(t, float(first['t1']) - 0.08)
    return round(max(0.20, t), 2)


def preflight_cover(plan, t):
    """Shorts *grid* crop: title-like chrome must sit in y >= 160, x 90–990."""
    from modules.core import pose_at, Cam, collect_reacts
    findings = []
    keys, holds = plan['cam_keys'], set(plan['holds'] or [])
    lon, lat, hd, rot = pose_at(t, keys, holds, collect_reacts(plan.get('elements')))
    cam = Cam(lon, lat, hd, rot)
    for e in plan.get('elements') or []:
        if not (float(e.get('a') or 0) - 1e-6 <= t <= float(e.get('b') or 0) + 1e-6):
            continue
        kind = e.get('kind') or ''
        pts = []
        if kind == 'factory_countup':
            pts.append(tuple(e.get('xy') or (540, 520)))
        if kind == 'factory_kinetic' and e.get('anchor'):
            pts.append((float(e['anchor'][0]), float(e['anchor'][1])))
        if e.get('lon') is not None and e.get('lat') is not None and kind in (
                'factory_maplabel', 'factory_countup', 'factory_flagfill'):
            pts.append(cam(float(e['lon']), float(e['lat'])))
        for x, y in pts:
            if y < 160 or x < 90 or x > 990:
                findings.append(
                    f"COVER_SAFE_CROP {kind} {e.get('text') or e.get('txt') or ''} "
                    f"at ({x:.0f},{y:.0f}) outside x 90–990 / y≥160 (cover_t={t:.2f}s)"
                )
    return findings


def export_cover_frame(ep, plan, doc, frames):
    """Write out/cover.jpg and cover_t.json. Never calls YouTube thumbnails.set."""
    t = pick_cover_t(doc, plan)
    im = frames.get(t) or frames.get(round(t, 2))
    if im is None:
        extra = render_stills(plan, [t])
        frames.update(extra)
        im = extra.get(t)
    dest = _out(ep) / 'cover.jpg'
    if im is not None:
        im.convert('RGB').save(dest, quality=92)
    findings = preflight_cover(plan, t)
    rec = {'cover_t': t, 'path': str(dest), 'ok': not findings and im is not None,
           'findings': findings}
    (_out(ep) / 'cover_t.json').write_text(
        json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding='utf-8')
    return rec


def extract_cover_from_mp4(mp4, cover_t, dest):
    """Replace cover.jpg with a real decoded video frame. File only — no upload."""
    dest = Path(dest)
    cmd = ['ffmpeg', '-y', '-ss', f'{float(cover_t):.3f}', '-i', str(mp4),
           '-frames:v', '1', '-q:v', '2', str(dest)]
    subprocess.run(cmd, check=False, capture_output=True)
    return dest.is_file()


def _sources(ep: Path):
    p = ep / 'sources.json'
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {'claims': []}


def log_ledger(ep, doc, plan, passed, qc=None):
    """Append this run's fingerprint scores to the ratchet ledger."""
    try:
        from modules.ledger import append
        from modules.fingerprint import story_type
        return append(doc.get('id') or ep.name, story_type(doc),
                      plan.get('_fingerprint_metrics') or {}, passed, qc=qc)
    except Exception as exc:  # ledger must never break a render
        print(f'ledger: {exc}', file=sys.stderr)
        return None


def run(ep: Path, review: bool = False, notify: bool = True,
        upload: bool = False, max_qc_iter: int = 3, loadgate: bool = True) -> int:
    steps = []
    text, doc = load_inputs(ep)
    title_ko = doc.get('title_ko') or '영상 1편'
    sources = _sources(ep)

    ok_gate, why = respect_loadgate() if loadgate else (True, 'loadgate skipped (--no-loadgate)')
    steps.append({'step': 'loadgate', 'module': 'rz_loadgate', 'ok': ok_gate, 'note': why})
    if not ok_gate:
        write_result(ep, {'ok': False, 'mode': 'review' if review else 'render',
                          'steps': steps, 'error': 'loadgate timeout'})
        notify_fail(f'{title_ko} 제작 실패', '지금은 시작할 수 없어서 나중에 다시 시도해요.', notify=notify)
        return 2

    timings = narrate(ep, text)
    steps.append({
        'step': 'narrate', 'module': 'modules.narrate', 'ok': True,
        'note': f"Supertonic {timings.get('voice_name')} {timings.get('speed')}x, "
                f"{len(timings.get('sentences') or [])} lines, {timings['total']:.2f}s",
    })
    doc = bind_timings(doc, timings)
    doc['_timings'] = timings

    plan = compile_plan(doc)
    from modules.reference_applied import needed_merc_size
    bumped = needed_merc_size(plan, min_ratio=1.15)
    if bumped:
        plan['basemap_merc_size'] = bumped
    steps.append({
        'step': 'compile_story', 'module': 'modules.story', 'ok': True,
        'note': f"{plan['report']['n_beats']} beats, {plan['report']['n_elements']} elements, "
                f"kinds={plan['report']['element_kinds']}",
    })

    caps = captions_of(plan, doc)
    from modules.caption_review import review_pilot, compose_sheet
    times = [round((float(a) + float(b)) / 2.0, 2) for a, b, *_ in caps]
    report = review_pilot(ep, caps, times, fs=80, elements=plan.get('elements'))
    steps.append({
        'step': 'caption_review', 'module': 'modules.caption_review',
        'ok': report['ok'], 'note': '; '.join(report.get('findings') or []) or 'ok',
    })

    frames = render_stills(plan, times)
    sheet = compose_sheet(report['rows'], frames, _out(ep) / 'caption_sheet.jpg',
                          title=f"Pre-render caption sheet  ·  {doc.get('title') or ep.name}")
    (_out(ep) / 'caption_review.json').write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    if not report['ok']:
        write_result(ep, {'ok': False, 'mode': 'review' if review else 'render',
                          'steps': steps, 'caption_sheet': str(sheet)})
        notify_fail(f'{title_ko} 제작 실패', '자막을 확정하지 못해서 초안을 멈추었어요.', notify=notify)
        return 1

    shot_path, shot_rows = write_shot_list(doc, plan, _out(ep) / 'shot_list.md')
    steps.append({'step': 'shot_list', 'module': 'make_episode', 'ok': True,
                  'note': str(shot_path)})

    from modules.qc import check_camera
    cam = check_camera(plan['cam_keys'], plan['holds'], plan['elements'],
                       plan['total'])
    from modules.reference_applied import evaluate, write_report, compose_proof_sheet
    ref = evaluate(plan, doc, timings=timings, stills=frames, cam=cam)
    ref_path = write_report(ref, _out(ep) / 'reference_applied.json')
    our_by_type = {}
    for b in doc['beats']:
        st = b.get('shot_type')
        if not st or st in our_by_type:
            continue
        mid = round((float(b['t0']) + float(b['t1'])) / 2.0, 2)
        if mid not in frames:
            extra = render_stills(plan, [mid])
            frames.update(extra)
        our_by_type[st] = frames.get(mid)
    # caption example = first caption still
    if times:
        our_by_type.setdefault('caption', frames.get(times[0]))
    ref_sheet = compose_proof_sheet(ref, our_by_type, doc, _out(ep) / 'reference_applied_sheet.jpg')
    from modules.beats_the_reference import write_beats_the_reference
    btr = write_beats_the_reference(doc, plan, frames, _out(ep))
    steps.append({
        'step': 'beats_the_reference', 'module': 'modules.beats_the_reference',
        'ok': bool(btr.get('ok', True)),
        'note': btr.get('note') or str(btr.get('strip')),
    })
    if not btr.get('ok', True):
        write_result(ep, {
            'ok': False, 'mode': 'review' if review else 'render', 'steps': steps,
            'caption_sheet': str(sheet), 'shot_list': str(shot_path),
            'reference_applied': str(ref_path), 'reference_sheet': str(ref_sheet),
            'beats_the_reference': btr,
            'findings': list(ref.get('findings') or []) + list(btr.get('findings') or []),
        })
        notify_fail(f'{title_ko} 제작 실패', '참고 컷과 나란히 맞춰야 할 표현이 빠졌어요.', notify=notify)
        return 1
    cover = export_cover_frame(ep, plan, doc, frames)
    steps.append({
        'step': 'cover_frame', 'module': 'make_episode.export_cover_frame',
        'ok': bool(cover.get('ok')),
        'note': f"cover_t={cover.get('cover_t')} {cover.get('path')}",
    })
    if not cover.get('ok'):
        write_result(ep, {
            'ok': False, 'mode': 'review' if review else 'render', 'steps': steps,
            'caption_sheet': str(sheet), 'shot_list': str(shot_path),
            'reference_applied': str(ref_path), 'reference_sheet': str(ref_sheet),
            'cover': cover,
            'findings': list(ref.get('findings') or []) + list(cover.get('findings') or []),
        })
        notify_fail(f'{title_ko} 제작 실패', '커버 프레임이 쇼츠 그리드 안전 영역을 벗어났어요.', notify=notify)
        return 1
    steps.append({
        'step': 'REFERENCE_APPLIED', 'module': 'modules.reference_applied',
        'ok': ref['ok'],
        'note': f"{ref['applied']}/{ref['applicable']} applied ({ref['pct']}%), "
                f"{ref['na']} not applicable",
    })
    if not ref['ok']:
        write_result(ep, {
            'ok': False, 'mode': 'review' if review else 'render', 'steps': steps,
            'caption_sheet': str(sheet), 'shot_list': str(shot_path),
            'reference_applied': str(ref_path), 'reference_sheet': str(ref_sheet),
            'findings': ref.get('findings'),
        })
        notify_fail(f'{title_ko} 제작 실패', '참고 영상에 맞춰야 할 표현이 빠졌어요.', notify=notify)
        return 1

    payload = {
        'ok': True,
        'mode': 'review' if review else 'render',
        'episode': doc.get('id') or ep.name,
        'title': doc.get('title'),
        'duration': float(timings['total']),
        'voice': {'name': timings.get('voice_name'), 'speed': timings.get('speed'),
                  'engine': timings.get('engine')},
        'steps': steps,
        'caption_sheet': str(sheet),
        'shot_list': str(shot_path),
        'reference_applied': str(ref_path),
        'reference_sheet': str(ref_sheet),
        'applied': f"{ref['applied']}/{ref['applicable']}",
        'camera_jitter': cam.get('jitter'),
        'basemap_grade': ref.get('basemap_grade'),
        'na_rows': [{'id': r['id'], 'title': r['title'], 'reason': r.get('reason')}
                    for r in ref['rows'] if r.get('status') == 'not_applicable'
                    and not str(r.get('id', '')).startswith('X')],
        'forbidden_skipped': [r['id'] for r in ref['rows']
                              if r.get('status') == 'not_applicable'
                              and str(r.get('id', '')).startswith('X')],
    }

    if review:
        write_result(ep, payload)
        print(f"REVIEW OK  {ref['applied']}/{ref['applicable']} REFERENCE_APPLIED  "
              f"{timings['total']:.2f}s  sheet={sheet}")
        return 0

    from modules.core import MERC_SIZE, MERC_W
    from modules.qc import check_clip
    _qc_size = int(plan.get('basemap_merc_size') or MERC_W)
    _qc_tok = MERC_SIZE.set(_qc_size)
    qc = check_clip(doc.get('id') or ep.name, plan['cam_keys'], plan['holds'],
                    plan['elements'], plan['total'], beats=plan.get('beats'),
                    plan=plan)
    steps.append({'step': 'QC', 'module': 'modules.qc', 'ok': qc['n_block'] == 0,
                  'note': f"n_block={qc['n_block']}"})
    if qc['n_block']:
        MERC_SIZE.reset(_qc_tok)
        payload.update(ok=False, steps=steps, qc_blocking=qc['blocking'])
        write_result(ep, payload)
        notify_fail(f'{title_ko} 제작 실패', '품질 확인에서 막혀서 영상을 만들지 못했어요.', notify=notify)
        return 1

    from modules.qc import check_rendered_plates
    plate_qc = check_rendered_plates(plan)
    MERC_SIZE.reset(_qc_tok)
    steps.append({'step': 'plate_qc', 'module': 'modules.qc',
                  'ok': plate_qc['n_block'] == 0,
                  'note': f"n_block={plate_qc['n_block']}"})
    if plate_qc['n_block']:
        payload.update(ok=False, steps=steps, qc_blocking=plate_qc['blocking'],
                       plate_qc=plate_qc)
        write_result(ep, payload)
        notify_fail(f'{title_ko} 제작 실패', '품질 확인에서 막혀서 영상을 만들지 못했어요.', notify=notify)
        return 1

    from modules.frame_qc import run_qc_loop, run_frame_qc, replay_fixes, queue_fixes
    replayed, _ = replay_fixes(plan, doc, _out(ep))
    if replayed:
        steps.append({'step': 'fingerprint_replay', 'module': 'modules.frame_qc',
                      'ok': True, 'note': json.dumps(replayed, ensure_ascii=False, default=str)})
    # check_labels already ran in QC above; the loop re-runs the cheaper gates.
    loop = run_qc_loop(plan, doc, out_dir=_out(ep), max_iter=max_qc_iter, pixel=False,
                       sources=sources, labels=False)
    steps.append({'step': 'qc_loop', 'module': 'modules.frame_qc',
                  'ok': bool(loop.get('ok')),
                  'note': f"stop={loop.get('stop')} iters={len(loop.get('iterations') or [])} "
                          f"needs_human={loop.get('needs_human')}"})
    if not loop.get('ok'):
        payload.update(ok=False, steps=steps, qc_loop=loop,
                       qc_blocking=(loop.get('report') or {}).get('blocking'))
        write_result(ep, payload)
        log_ledger(ep, doc, plan, False, qc={'stage': 'qc_loop', 'stop': loop.get('stop'),
                                              'needs_human': loop.get('needs_human')})
        notify_human(f'{title_ko} 확인 필요',
                     '화면 검사를 고치다 사람이 봐야 할 문제가 남았어요.',
                     notify=notify)
        return 1

    audio_path, lufs_info, mix_info = mix_audio(ep, plan, timings)
    if isinstance(lufs_info, dict):
        lufs = float(lufs_info.get('I'))
        mix_info = dict(mix_info or {})
        mix_info.update(lufs_info)
    else:
        lufs = float(lufs_info)
    steps.append({'step': 'mix', 'module': 'modules.narrate', 'ok': True,
                  'note': f'LUFS {lufs:.2f}'})
    mp4 = encode_mp4(ep, plan, audio_path)
    info = probe_audio(mp4)
    vinfo = probe_video(mp4)
    steps.append({'step': 'render', 'module': 'make_episode.encode_mp4', 'ok': True,
                  'note': str(mp4)})
    cover_meta = {}
    ct_path = _out(ep) / 'cover_t.json'
    if ct_path.is_file():
        cover_meta = json.loads(ct_path.read_text(encoding='utf-8'))
        extract_cover_from_mp4(mp4, cover_meta.get('cover_t') or pick_cover_t(doc, plan),
                               _out(ep) / 'cover.jpg')
        cover_meta['path'] = str(_out(ep) / 'cover.jpg')
        cover_meta['from_mp4'] = True
        ct_path.write_text(json.dumps(cover_meta, indent=2, ensure_ascii=False) + '\n',
                           encoding='utf-8')
    from modules.beats_the_reference import write_beats_the_reference
    fqc = run_frame_qc(plan, doc, mp4=mp4, out_dir=_out(ep),
                       strip_path=_out(ep) / 'beats_the_reference.jpg', pixel=True,
                       sources=sources)
    steps.append({'step': 'frame_qc', 'module': 'modules.frame_qc',
                  'ok': fqc['n_block'] == 0,
                  'note': f"n_block={fqc['n_block']} advisories={len(fqc.get('advisories') or [])}"})
    queued, fp_human = queue_fixes(plan, doc, fqc, _out(ep))
    steps.append({'step': 'fingerprint', 'module': 'modules.fingerprint',
                  'ok': not fp_human,
                  'note': f"queued={[q['rule'] + ':' + str(q['for']) for q in queued]} "
                          f"needs_human={fp_human}"})
    # Refresh BTR from decoded mp4 frames + the chrome checklist.
    try:
        mids = [round((float(b['t0']) + float(b['t1'])) / 2.0, 2)
                for b in (plan.get('beats') or [])]
        decoded = {}
        rf = _out(ep) / 'review_frames'
        for t in mids:
            fp = rf / f'frame_t{t:.2f}.jpg'
            if fp.is_file():
                from PIL import Image as _Im
                decoded[t] = _Im.open(fp).convert('RGB')
        if decoded:
            btr = write_beats_the_reference(doc, plan, decoded, _out(ep))
            steps.append({'step': 'beats_the_reference_mp4',
                          'module': 'modules.beats_the_reference',
                          'ok': btr.get('ok', True),
                          'note': btr.get('note') or 'ok'})
    except Exception as exc:
        steps.append({'step': 'beats_the_reference_mp4',
                      'module': 'modules.beats_the_reference',
                      'ok': False, 'note': str(exc)})
    if fqc['n_block']:
        payload.update(ok=False, steps=steps, mp4=str(mp4), lufs=lufs,
                       audio=info, mix=mix_info, mode='render', video=vinfo,
                       cover=cover_meta, qc_blocking=fqc['blocking'],
                       frame_qc=fqc)
        blockers = [c for c in fqc.get('checks') or [] if not c.get('pass') and not c.get('soft')]
        only_ratchet = blockers and all(str(c.get('name', '')).startswith('ratchet_') for c in blockers)
        retry = bool(only_ratchet and queued and not fp_human)
        payload['retry_with_queued_fixes'] = retry
        write_result(ep, payload)
        log_ledger(ep, doc, plan, False, qc={'stage': 'frame_qc', 'n_block': fqc['n_block'],
                                              'retry_with_queued_fixes': retry})
        if not retry:  # ratchet regressions try their fix rules first
            notify_human(f'{title_ko} 확인 필요',
                         '최종 렌더 화면 검사에서 사람이 봐야 할 문제가 남았어요.',
                         notify=notify)
        return 1
    log_ledger(ep, doc, plan, True, qc={'stage': 'final', 'n_block': 0,
                                        'advisories': fqc.get('advisories') or []})
    if fp_human:
        notify_human(f'{title_ko} 확인 필요',
                     '참고 영상 기준이나 이전 최고 점수보다 떨어진 항목을 자동으로 고치지 못했어요.',
                     notify=notify)
    uploaded = maybe_upload(mp4, enabled=upload)
    steps.append({'step': 'upload', 'module': 'make_episode.maybe_upload',
                  'ok': uploaded.get('ok', True),
                  'note': uploaded.get('note')})
    payload.update(ok=True, steps=steps, mp4=str(mp4), lufs=lufs,
                   audio=info, mix=mix_info, mode='render', video=vinfo,
                   cover=cover_meta, frame_qc=fqc, upload=uploaded)
    write_result(ep, payload)
    print(f"RENDER OK  {mp4}  {info.get('duration')}s  LUFS {lufs:.2f}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Build a GlobeFlip factory episode (no AI).')
    ap.add_argument('episode_dir', help='Folder with script.md, story.json, sources.json')
    ap.add_argument('--review', action='store_true',
                    help='Stop after caption sheet, shot list and REFERENCE_APPLIED proof')
    ap.add_argument('--no-notify', action='store_true',
                    help='Print failures to stdout only; do not ping Telegram. '
                         'Routinizer does not pass this. Interactive --review '
                         'also skips Telegram even without the flag.')
    ap.add_argument('--upload', action='store_true',
                    help='Run the upload stage after a passing render. Off until '
                         'the owner OKs the pilot by eye. Never calls thumbnails.set.')
    ap.add_argument('--no-loadgate', action='store_true',
                    help='Skip the rz_loadgate wait (interactive priority renders).')
    ap.add_argument('--max-qc-iter', type=int, default=3,
                    help='Max low-res self-correcting QC iterations before the full render.')
    args = ap.parse_args(argv)
    ep = Path(args.episode_dir).resolve()
    title_ko = '영상'
    notify = not (args.no_notify or args.review)
    try:
        if (ep / 'story.json').is_file():
            title_ko = json.loads((ep / 'story.json').read_text(encoding='utf-8')).get('title_ko') or title_ko
        return run(ep, review=args.review, notify=notify,
                   upload=args.upload, max_qc_iter=args.max_qc_iter,
                   loadgate=not args.no_loadgate)
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 1
        if not isinstance(e.code, int):
            print(e.code, file=sys.stderr)
            code = 1
        if code:
            notify_fail(f'{title_ko} 제작 실패', '초안을 완성하지 못했어요.', notify=notify)
        return code or 0
    except Exception:
        traceback.print_exc()
        notify_fail(f'{title_ko} 제작 실패', '초안을 완성하지 못했어요.', notify=notify)
        return 1


if __name__ == '__main__':
    sys.exit(main())
