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
    man = {'texts': [l['text'] for l in ls], 'speed': speed}
    old = json.loads(man_path.read_text()) if man_path.is_file() else None
    if old != man:
        for f in tts_dir.glob('sent_*.wav'):
            f.unlink()
        for f in ('voice.wav', 'timings.json'):
            (tts_dir / f).unlink(missing_ok=True)
        man_path.write_text(json.dumps(man, ensure_ascii=False, indent=1) + '\n')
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
    lead = float(spec.get('logo_lead', 0.22))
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
    a = ap.parse_args(argv)
    spec = json.loads(Path(a.spec).read_text())
    base = Path(a.spec).resolve().parents[2]
    tts_dir = Path(a.tts_dir) if a.tts_dir else Path(a.wav).with_suffix('').parent / 'tts'
    timings = synthesize(spec, tts_dir, speed=a.speed)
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
