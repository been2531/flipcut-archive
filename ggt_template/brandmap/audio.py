#!/usr/bin/env python3
"""BrandMap narration mix — TTS (`modules.narrate`) + house bed + graphic SFX.

    python3 brandmap/audio.py brandmap/spec/japan_brands.json --wav /tmp/mix.wav

The only new data on a BrandMap episode is its `narration` block: every line
carries an authored start (`t`) on the cut's own beat grid, so the voice lands on
the fill/logo it names instead of being stacked back to back (see README
"오디오"). Everything else is the factory audio chain, not a second one:

  * `modules.narrate.synthesize_lines` — Supertonic 3 M1 takes, authored starts,
    `voice.wav` laid out to the cut's exact length.
  * `modules.narrate.mix_voice` — CC0 in-repo bed (8 s loop) at -22 dB under the
    voice with the +8 dB lift in the non-speech windows, plus the synthetic SFX
    bank fired on the graphics (fill / logo pop / hook stamp / outro whoosh).
  * `master()` — one gain stage into a true-peak limiter, iterated against
    `ebur128` on the written file, to the channel spec (-14.5 LUFS,
    TP <= -2.0 dBTP). The limiter is set `max_tp - 0.3` dB so the AAC encode
    cannot push the muxed MP4 over the ceiling.

`report()` returns the numbers that go into the PR: line-by-line placement
(collisions and overruns), brand coverage (every logo named once), loudness,
true peak, LRA and the bed's measured level under the voice.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]          # ggt_template/
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'modules'))

from modules import narrate as N                    # noqa: E402

FFMPEG = shutil.which('ffmpeg') or '/workspace/bin/ffmpeg'
FFPROBE = shutil.which('ffprobe') or '/workspace/bin/ffprobe'
SR = N.SR


# --------------------------------------------------------------------------- #
# spec
# --------------------------------------------------------------------------- #
def block(spec):
    return spec.get('narration') or {}


def lines(spec):
    out = []
    for i, l in enumerate(block(spec).get('lines') or []):
        out.append(dict(i=i, t=round(float(l['t']), 3), text=str(l['text']).strip(),
                        role=str(l.get('role') or 'beat')))
    return sorted(out, key=lambda l: l['t'])


def outro_shots(spec):
    o = spec['outro']
    return [o] if isinstance(o, dict) else list(o)


def validate(spec, ls=None):
    """Hard checks the episode cannot ship with: hook in the first second, a
    comment prompt at the close, every logo on the map named by the voice."""
    ls = lines(spec) if ls is None else ls
    total = float(spec['total'])
    errs = []
    # Audio-first 1:1: a beat line's start IS its region's `t_on` (the moment the
    # camera is parked, the fill starts and the logo pops). Grouping two brands
    # into one line, or holding a beat off the voice, is what this catches. The
    # authored episodes (Germany/US: 4 lines of 2 brands) do not claim 1:1 per
    # region, so the rule only binds where the spec asks for it (or where the
    # line count already matches one-per-region).
    beats = [l for l in ls if l['role'] == 'beat']
    if str(block(spec).get('timeline')) == 'audio-first' or \
            len(beats) == len(spec['regions']):
        if len(beats) != len(spec['regions']):
            errs.append(f'{len(beats)} beat lines for {len(spec["regions"])} regions')
        for l, r in zip(beats, spec['regions']):
            if abs(float(l['t']) - float(r['t_on'])) > 1e-3:
                errs.append(f"{r['key']}: beat line at {float(l['t']):.3f}s but t_on "
                            f"{float(r['t_on']):.3f}s")
    if not ls:
        return ['no narration lines']
    if ls[0]['t'] > 0.6:
        errs.append(f"hook starts at {ls[0]['t']:.2f}s (must be <= 0.60s)")
    if ls[0].get('role') != 'hook':
        errs.append('first line is not role=hook')
    for a, b in zip(ls, ls[1:]):
        if b['t'] <= a['t']:
            errs.append(f"lines out of order at {b['t']:.2f}s")
    for l in ls:
        if l['t'] >= total - 0.2:
            errs.append(f"line starts at {l['t']:.2f}s, past the cut ({total:.2f}s)")
    if not any(l['text'].rstrip().endswith('?') for l in ls):
        errs.append('no comment prompt (a line must end with "?")')
    blob = ' '.join(l['text'] for l in ls).lower().replace('-', ' ')
    for r in spec['regions']:
        name = r['caption'].split('—')[0]
        toks = [t for t in re.split(r'[\s()&/\-]+', name) if len(t) >= 3]
        if not any(t.lower() in blob for t in toks):
            errs.append(f"brand not named by the voice: {name.strip()}")
    return errs


# --------------------------------------------------------------------------- #
# TTS
# --------------------------------------------------------------------------- #
def _syllables(text):
    """Cheap syllable count, only used to tell a complete take from a clipped one."""
    n = 0
    for w in re.findall(r"[A-Za-z]+", text):
        n += max(1, len(re.findall(r"[aeiouy]+", w.lower())))
    return n


def measure_takes(spec, tts_dir, speed=None, tries=3, quiet=True):
    """Audio-first step 1: one complete take per line, then measure it.

    Supertonic's duration predictor is stochastic — the same line came back as
    0.52 s and 0.91 s in back-to-back runs, and the short take held about half
    the energy onsets of the long one (syllables clipped). So each line gets
    `tries` candidates and the MEDIAN take is kept: the pacing the voice chose,
    without the clipped tail of its own distribution. The chosen take is written
    to the same `sent_NN.wav` cache `narrate.synthesize_lines` reads, so the mix
    that follows uses exactly the takes measured here.
    """
    ls = lines(spec)
    speed = float(speed or block(spec).get('speed') or N.ST_SPEED)
    tts_dir = Path(tts_dir)
    tts_dir.mkdir(parents=True, exist_ok=True)
    cand_dir = tts_dir / 'cand'
    cand_dir.mkdir(exist_ok=True)
    man_path = tts_dir / 'lines.json'
    man = {'texts': [l['text'] for l in ls], 'speed': speed, 'tries': int(tries)}
    old = json.loads(man_path.read_text()) if man_path.is_file() else None
    if old != man:
        for f in list(tts_dir.glob('sent_*.wav')) + list(cand_dir.glob('*.wav')):
            f.unlink()
        for f in ('voice.wav', 'timings.json'):
            (tts_dir / f).unlink(missing_ok=True)
    man_path.write_text(json.dumps(man, ensure_ascii=False, indent=1) + '\n')
    durs, cands = [], []
    for i, l in enumerate(ls):
        dest = tts_dir / f'sent_{i:02d}.wav'
        if dest.is_file() and dest.stat().st_size > 1000:
            try:
                cached = round(N._duration(dest), 3)
            except (ValueError, subprocess.CalledProcessError):
                cached = 0.0
            if math.isfinite(cached) and cached >= 0.12:
                durs.append(cached)
                cands.append([cached])
                continue
            dest.unlink(missing_ok=True)
        got = []
        wanted = max(1, int(tries))
        # Supertonic can occasionally emit an empty/silent take. Keep the valid
        # median sample set intact and allow a few replacement attempts rather
        # than letting one zero-duration WAV abort the whole episode.
        max_attempts = wanted + 4
        for k in range(max_attempts):
            if len(got) >= wanted:
                break
            p = cand_dir / f'take_{i:02d}_{k}.wav'
            if not (p.is_file() and p.stat().st_size > 1000):
                N._synth_sentence(l['text'], p, speed=speed)
            try:
                duration = round(N._duration(p), 3)
            except (ValueError, subprocess.CalledProcessError):
                duration = 0.0
            if not math.isfinite(duration) or duration < 0.12:
                p.unlink(missing_ok=True)
                if not quiet:
                    print(f"  skip invalid TTS take {i:02d}/{k}: {l['text']}")
                continue
            got.append((duration, p))
        if not got:
            raise RuntimeError(f"no valid TTS take after {max_attempts} attempts: {l['text']}")
        got.sort()
        pick = got[len(got) // 2]
        shutil.copyfile(pick[1], dest)
        durs.append(pick[0])
        cands.append([g[0] for g in got])
        if not quiet:
            print(f"  take {i:02d} {pick[0]:6.3f}s (of {[g[0] for g in got]})  {l['text']}")
    return {'durations': durs, 'candidates': cands, 'speed': speed,
            'syllables': [_syllables(l['text']) for l in ls],
            's_per_syllable': [round(d / max(1, s), 3)
                               for d, s in zip(durs, [_syllables(l['text']) for l in ls])],
            'speech_s': round(sum(durs), 3)}


def plan_timeline(spec, durs):
    """Audio-first step 2: the visuals move onto the voice's own clock.

    The old spec placed 7 authored lines on a 2.6 s beat grid and the beats sat
    wherever they were typed (Toyota's fill at 3.55 s, its voice at 3.75 s, and
    Suzuki's voice sharing that same line while its fill waited until 6.15 s).
    Here every visual time is DERIVED from the measured takes:

      * hook voice at `hook_t`; the title stamps in on it and leaves when it ends
      * 8 brand lines, one per region: `t_on` = that line's measured onset, so
        camera arrival (t_on − arrive_lead), fill and logo pop are on the word
      * a beat never crowds the previous one (`beat_gap`) and never opens sooner
        than `beat_min` after it, so the camera keeps its 2.6 s rhythm and only
        stretches when a take is genuinely long
      * the outro line lands on the pull-back's settle frame and on its caption
      * the cut ends `tail` after the comment prompt, rounded to a frame
    """
    cfg = block(spec)
    ls = lines(spec)
    fps = float(spec.get('fps', 30))
    roles = [l['role'] for l in ls]
    starts = [0.0] * len(ls)

    hi = roles.index('hook') if 'hook' in roles else 0
    starts[hi] = float(cfg.get('hook_t', 0.30))
    beat_idx = [i for i, r in enumerate(roles) if r == 'beat']
    prev = hi
    for n, i in enumerate(beat_idx):
        if n == 0:
            starts[i] = starts[prev] + durs[prev] + float(cfg.get('hook_gap', 0.75))
        else:
            starts[i] = max(starts[prev] + durs[prev] + float(cfg.get('beat_gap', 0.45)),
                            starts[prev] + float(cfg.get('beat_min', 2.6)))
        prev = i
    last = beat_idx[-1]
    oi = roles.index('outro') if 'outro' in roles else None
    if oi is not None:
        starts[oi] = max(starts[last] + durs[last] + float(cfg.get('outro_gap', 1.50)),
                         starts[last] + float(cfg.get('outro_lead', 3.45)))
        prev = oi
    ci = roles.index('cta') if 'cta' in roles else None
    if ci is not None:
        starts[ci] = max(starts[prev] + durs[prev] + float(cfg.get('cta_gap', 0.75)),
                         starts[prev] + float(cfg.get('cta_lead', 2.05)))
        prev = ci
    tail = float(cfg.get('tail', 1.00))
    total = round(math.ceil((starts[prev] + durs[prev] + tail) * fps) / fps, 3)

    hold = float(spec.get('hold_beat', 1.35))
    lead = float(spec.get('arrive_lead', 0.20))
    first_beat = starts[beat_idx[0]]
    hook_t0 = round(starts[hi], 3)
    hook_t1 = round(starts[hi] + durs[hi] + float(cfg.get('hook_title_tail', 0.25)), 3)
    # The hook pose is held until `hook_glide` before the first beat's arrival, so
    # the 16.4 → 10.2 push-in keeps the ~0.85 s it has in the approved cut instead
    # of being squeezed into whatever is left after a long take. The title may
    # still be fading while the camera starts: that is how 21ee99c had it.
    hold_to = round(min(first_beat - lead - float(cfg.get('hook_glide', 0.85)),
                        starts[hi] + durs[hi]), 3)
    out = {
        'starts': [round(s, 3) for s in starts],
        'total': total,
        'hook': {'t0': hook_t0, 't1': hook_t1, 'hold_to': hold_to},
        'regions': [{'key': r['key'], 't_on': round(starts[beat_idx[n]], 3),
                     'logo_pop': round(starts[beat_idx[n]] + float(spec.get('logo_lead', 0.22)), 3),
                     'arrive': round(starts[beat_idx[n]] - lead, 3)}
                    for n, r in enumerate(spec['regions'])],
        'lines': [{'i': i, 'role': l['role'], 'text': l['text'], 'dur': durs[i],
                   'a': round(starts[i], 3), 'b': round(starts[i] + durs[i], 3),
                   'gap_after': round(starts[i + 1] - (starts[i] + durs[i]), 3)
                   if i + 1 < len(ls) else round(total - (starts[i] + durs[i]), 3)}
                  for i, l in enumerate(ls)],
    }
    if oi is not None:
        out['outro'] = {'a': round(starts[oi], 3), 'arrive': round(starts[oi] - 0.10, 3),
                        'caption_t': [round(starts[oi], 3), total]}
    return out


def synthesize(spec, tts_dir, speed=None, quiet=True):
    """Authored-start synthesis with a text guard on the take cache.

    `modules.narrate.synthesize_lines` reuses `sent_NN.wav` by index alone, so a
    rewritten line would silently keep the old take. The sidecar manifest makes
    a text/speed change invalidate the cache first.
    """
    ls = lines(spec)
    speed = float(speed or block(spec).get('speed') or N.ST_SPEED)
    tts_dir = Path(tts_dir)
    tts_dir.mkdir(parents=True, exist_ok=True)
    man_path = tts_dir / 'lines.json'
    texts = [l['text'] for l in ls]
    same = False
    if man_path.is_file():
        try:
            old = json.loads(man_path.read_text())
            same = (old.get('texts') == texts
                    and abs(float(old.get('speed') or 0) - speed) < 1e-9)
        except ValueError:
            same = False
    # Only text and speed decide whether the cached takes are still the right
    # ones: the manifest also carries the take count `measure_takes` wrote, and
    # rewriting it wholesale would invalidate the very takes the timeline was
    # measured from.
    if not same:
        for f in tts_dir.glob('sent_*.wav'):
            f.unlink()
        for f in ('voice.wav', 'timings.json'):
            (tts_dir / f).unlink(missing_ok=True)
        man_path.write_text(json.dumps({'texts': texts, 'speed': speed},
                                       ensure_ascii=False, indent=1) + '\n')
    timings = N.synthesize_lines([l['text'] for l in ls], tts_dir,
                                 starts=[l['t'] for l in ls], total=spec['total'],
                                 speed=speed)
    if not quiet:
        print(f"tts {len(ls)} lines  speech {timings['speech_s']:.2f}s"
              f"  {timings['speech_ratio'] * 100:.0f}% of {timings['total']:.2f}s")
    return timings


# --------------------------------------------------------------------------- #
# SFX on the graphics
# --------------------------------------------------------------------------- #
def sfx(spec):
    """(t, bank name, dB rel. voice RMS) for the graphic entrances.

    The same three moments the visuals already have: the hook title stamps in,
    each region's fill lands (logo pop 0.22 s later), and the outro cuts punch
    with a whoosh. Levels are the house pairs from `make_episode.graphic_sfx_events`.
    """
    ev = []
    h = spec.get('hook') or {}
    ev.append((round(float(h.get('t0', 0.45)), 3), 'stamp', -12.0))
    # The pop sound is placed by `sfx_pop_lead`, not by the visual `logo_lead`:
    # Japan pops its logo exactly on the voice (logo_lead 0), and the thump still
    # wants to land a beat after the fill sweep starts, not on top of it.
    lead = float(spec.get('sfx_pop_lead', 0.22))
    for r in spec['regions']:
        t = round(float(r['t_on']), 3)
        ev.append((t, 'fill', -17.0))
        ev.append((round(t + lead, 3), 'popb', -24.0))
    shots = outro_shots(spec)
    for i, s in enumerate(shots):
        ev.append((round(float(s['arrive']), 3), 'whoosh' if i == 0 else 'whooshL', -20.0))
    last = shots[-1]
    cap_t = last.get('caption_t') or [last['arrive'] + 0.3, spec['total']]
    ev.append((round(float(cap_t[0]), 3), 'label', -26.0))
    return sorted(ev)


# --------------------------------------------------------------------------- #
# measurement / mastering
# --------------------------------------------------------------------------- #
def measure(path):
    """Integrated LUFS / true peak / LRA of a file (ebur128, ffmpeg's own meter).

    Only the Summary block is read: the per-100 ms log lines repeat `I:`/`LRA:`
    and their last value is not the gated summary. ffmpeg 7/8 print the true
    peak as `Peak:` under a `True peak:` heading (dBFS), ffmpeg 9 as
    `True peak: x dBTP`; both are accepted.
    """
    r = subprocess.run([FFMPEG, '-nostats', '-hide_banner', '-i', str(path),
                        '-af', 'ebur128=peak=true', '-f', 'null', '-'],
                       capture_output=True, text=True)
    blob = r.stderr
    summary = blob.rsplit('Summary:', 1)[-1]
    I = re.search(r'I:\s+(-?[\d.]+) LUFS', summary)
    LRA = re.search(r'LRA:\s+(-?[\d.]+) LU', summary)
    TP = (re.search(r'True peak:\s*(-?[\d.]+) dBTP', summary)
          or re.search(r'True peak:\s*\n\s*Peak:\s*(-?[\d.]+)', summary))
    if not I:
        raise RuntimeError(f'ebur128 gave no integrated value for {path}')
    return {'I': float(I.group(1)),
            'TP': round(float(TP.group(1)), 2) if TP else None,
            'LRA': float(LRA.group(1)) if LRA else None}


def _write_wav(path, x, stereo=True):
    import soundfile as sf
    x = np.asarray(x, dtype=np.float64)
    data = np.stack([x, x], 1) if stereo else x
    sf.write(str(path), data, SR, subtype='FLOAT')
    return path


def voice_chain(timings, tts_dir, comp=None, quiet=True):
    """Broadcast-style VO compression before the mix.

    BrandMap is a sparse format (≈45 % speech, 3–4 s holes that carry the bed),
    so an uncompressed M1 take has a 18–22 dB crest: a single gain to -14.5 LUFS
    would put its plosives 4–5 dB over the true-peak ceiling and the limiter
    would eat the voice instead of the SFX. 3.5:1 at -25 dB brings the crest down
    to ~12 dB, which is what lets the limiter stand at the ceiling and touch only
    the graphic thumps. The compressed take is what the bed and SFX levels are
    referenced against, so the -22 dB bed rule is measured on the real VO.
    """
    import soundfile as sf
    c = {'threshold_db': -25.0, 'ratio': 3.5, 'attack_ms': 5.0,
         'release_ms': 120.0, 'knee_db': 6.0, 'makeup_db': 3.5}
    c.update(comp or {})
    src = Path(timings['voice'])
    dst = Path(tts_dir) / 'voice_comp.wav'
    subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y', '-i', str(src),
                    '-af', (f'acompressor=threshold={c["threshold_db"]}dB:'
                            f'ratio={c["ratio"]}:attack={c["attack_ms"]}:'
                            f'release={c["release_ms"]}:knee={c["knee_db"]}:'
                            f'makeup={10 ** (c["makeup_db"] / 20):.4f}'),
                    '-ar', str(SR), '-ac', '1', '-c:a', 'pcm_f32le', str(dst)],
                   check=True)
    x, _ = sf.read(str(dst))
    if not quiet:
        print(f'  vo comp {c["ratio"]}:1 @ {c["threshold_db"]} dB -> peak '
              f'{20 * np.log10(np.abs(x).max() + 1e-9):.1f} dBFS')
    return dst


def master(src, dst, target=-14.5, max_tp=-2.0, headroom=0.4, iters=6, quiet=True):
    """Gain + true-peak limiter, iterated on the rendered file to the spec.

    Each pass adds the remaining loudness delta to the previous pass's output;
    the limiter is the ceiling, so the integrated value walks up while the true
    peak stays pinned. `headroom` (0.4 dB) is the margin below `max_tp` the
    limiter is set to: the AAC pass in `mux` adds up to ~0.2 dB of true peak and
    the spec applies to the MP4, not to the WAV.
    """
    src, dst = Path(src), Path(dst)
    lim_db = max_tp - headroom
    lim = 10 ** (lim_db / 20)
    cur = src
    info = measure(cur)
    for i in range(iters):
        delta = target - info['I']
        if abs(delta) <= 0.12 and (info['TP'] or -99) <= max_tp + 0.05:
            break
        step = dst.with_name(dst.stem + f'.p{i}' + dst.suffix)
        subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y',
                        '-i', str(cur),
                        '-af', f'volume={delta:.2f}dB,alimiter=limit={lim:.6f}:'
                               f'attack=1:release=120:level=false:latency=true',
                        '-ar', str(SR), '-ac', '2', '-c:a', 'pcm_f32le', str(step)],
                       check=True)
        info = measure(step)
        if not quiet:
            tp = 'n/a' if info['TP'] is None else f'{info["TP"]:.2f}'
            print(f'  master pass {i + 1}: {delta:+.2f} dB -> I {info["I"]:.2f} LUFS'
                  f'  TP {tp} dBTP')
        cur = step
    if cur != dst:
        shutil.move(str(cur), str(dst))
    for leftover in dst.parent.glob(dst.stem + '.p*.wav'):
        leftover.unlink(missing_ok=True)
    info = measure(dst)
    info.update({'target_lufs': target, 'max_tp': max_tp,
                 'limiter_db': round(lim_db, 2),
                 'ok': bool(abs(info['I'] - target) <= 0.2 and (info['TP'] or -99) <= max_tp)})
    return info
    for leftover in dst.parent.glob(dst.stem + '.p*.wav'):
        leftover.unlink(missing_ok=True)
    info = dict(measure(dst))
    info['target_lufs'] = target
    info['max_tp'] = max_tp
    info['limiter_db'] = round(lim_db, 2)
    info['gain_db'] = round(g, 2)
    info['ok'] = bool(abs(info['I'] - target) <= 0.25 and (info['TP'] or -99) <= max_tp)
    return info


# --------------------------------------------------------------------------- #
# mix
# --------------------------------------------------------------------------- #
def mix(spec, timings, out_wav, quiet=True):
    import soundfile as sf
    nar = block(spec)
    vpath = voice_chain(timings, Path(timings['voice']).parent, comp=nar.get('voice_comp'),
                        quiet=quiet)
    voice, sr = sf.read(str(vpath))
    if voice.ndim > 1:
        voice = voice.mean(1)
    if sr != SR:
        raise RuntimeError(f'voice is {sr} Hz, expected {SR}')
    bgm = Path(nar.get('bgm') or 'assets/audio/bgm_docu_suspense_loop_01.wav')
    if not bgm.is_absolute():
        bgm = HERE / bgm
    ev = sfx(spec)
    mixed, mix_info = N.mix_voice(np.asarray(voice, dtype=np.float64), ev,
                                  bgm_path=bgm,
                                  bed_rel_db=float(nar.get('bed_db', N.BED_REL_DB)),
                                  lift_db=float(nar.get('lift_db', N.BED_LIFT_DB)))
    pre = Path(out_wav).with_suffix('.pre.wav')
    _write_wav(pre, mixed)
    target = float(nar.get('target_lufs', -14.5))
    max_tp = float(nar.get('max_tp', -2.0))
    loud = master(pre, out_wav, target=target, max_tp=max_tp, quiet=quiet)
    pre.unlink(missing_ok=True)
    return mix_info, loud


def report(spec, timings, out_wav, mix_info, loud, fmt=None):
    """The audio half of the episode's QC record."""
    ls = lines(spec)
    sents = timings.get('sentences') or []
    placed, overruns = [], []
    for i, (l, s) in enumerate(zip(ls, sents)):
        nxt = ls[i + 1]['t'] if i + 1 < len(ls) else float(spec['total'])
        gap = round(nxt - float(s['b']), 3)
        placed.append({'i': i, 'role': l['role'], 't': l['t'],
                       'a': round(float(s['a']), 3), 'b': round(float(s['b']), 3),
                       'dur': round(float(s['b']) - float(s['a']), 3),
                       'gap_to_next': gap, 'text': l['text']})
        if gap < 0.05 or float(s['b']) > float(spec['total']):
            overruns.append({'i': i, 'gap_to_next': gap,
                             'end': round(float(s['b']), 3), 'text': l['text']})
    return {
        'slug': spec['slug'],
        'format': fmt or {},
        'wav': str(out_wav),
        'total_s': round(_wav_len(out_wav), 3),
        'lines': placed,
        'overruns': overruns,
        'speech_s': timings.get('speech_s'),
        'speech_ratio': timings.get('speech_ratio'),
        'words': timings.get('words'),
        'words_per_s': timings.get('words_per_s'),
        'timeline_mode': timings.get('timeline_mode'),
        'gaps': timings.get('gaps'),
        'voice': {'engine': timings.get('engine'), 'name': timings.get('voice_name'),
                  'speed': timings.get('speed')},
        'loudness': loud,
        'mix': mix_info,
        'errors': validate(spec, ls),
    }


def _wav_len(path):
    import soundfile as sf
    return float(sf.info(str(path)).duration)


def loudness_file(path):
    return measure(path)


def stream_durations(path):
    """(video, audio) stream durations in seconds, from ffprobe."""
    r = subprocess.run([FFPROBE, '-v', 'error', '-show_entries',
                        'stream=codec_type,duration', '-of', 'csv=p=0', str(path)],
                       capture_output=True, text=True)
    out = {}
    for line in r.stdout.splitlines():
        parts = line.split(',')
        if len(parts) >= 2 and parts[0] in ('video', 'audio'):
            try:
                out[parts[0]] = float(parts[1])
            except ValueError:
                pass
    return out.get('video'), out.get('audio')


def mux_exact(video, wav, out):
    """Mux with the audio cut to the video's own length.

    `narrate.mux` maps `-shortest`, but the chunked render's last segment can
    come out a few frames short (x264 flush at the pipe close), so the assembled
    video is sometimes 0.1 s shorter than the authored cut while the WAV is
    exactly `total`. Leaving that alone makes the AAC track outlast the picture
    by three frames; this trims the audio to the video instead of padding the
    picture, keeping the delivered video stream a stream copy.
    """
    vdur, _ = stream_durations(video)
    if vdur is None:
        raise SystemExit(f'no video duration for {video}')
    subprocess.run([FFMPEG, '-hide_banner', '-loglevel', 'error', '-y',
                    '-i', str(video), '-i', str(wav),
                    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
                    '-t', f'{vdur:.6f}', '-movflags', '+faststart', str(out)],
                   check=True)
    return out, vdur


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description='BrandMap narration mix')
    ap.add_argument('spec')
    ap.add_argument('--wav', required=True)
    ap.add_argument('--tts-dir')
    ap.add_argument('--report')
    ap.add_argument('--speed', type=float)
    ap.add_argument('--plan', help='audio-first: measure takes and print the derived '
                                  'timeline (visual times) as JSON')
    ap.add_argument('--tries', type=int, default=3, help='takes per line, median kept')
    a = ap.parse_args(argv)
    spec = json.loads(Path(a.spec).read_text())
    tts_dir = Path(a.tts_dir) if a.tts_dir else Path(a.wav).with_suffix('').parent / 'tts'
    if a.plan:
        m = measure_takes(spec, tts_dir, speed=a.speed, tries=a.tries)
        plan = plan_timeline(spec, m['durations'])
        plan['measured'] = m
        Path(a.plan).write_text(json.dumps(plan, indent=1, ensure_ascii=False) + '\n')
        print(json.dumps(plan, indent=1, ensure_ascii=False))
        return 0
    timings = synthesize(spec, tts_dir, speed=a.speed)
    m = (block(spec).get('measured') or {})
    if m.get('durations'):
        got = [round(float(s['b']) - float(s['a']), 3) for s in timings['sentences']]
        bad = [(i, want, have) for i, (want, have)
               in enumerate(zip(m['durations'], got)) if abs(want - have) > 0.02]
        if bad:
            raise SystemExit(f'takes differ from the measured timeline (i, spec, take): {bad}'
                             ' — re-run --plan and re-bake the spec')
    mix_info, loud = mix(spec, timings, a.wav)
    rep = report(spec, timings, a.wav, mix_info, loud)
    if a.report:
        Path(a.report).write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({k: rep[k] for k in ('slug', 'total_s', 'speech_s', 'speech_ratio',
                                          'loudness', 'overruns', 'errors')},
                     indent=1, ensure_ascii=False))
    return 0 if not rep['errors'] and not rep['overruns'] and loud['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
