"""Narration + bed + SFX for the true-size episodes.

Reuses the archive's audio line end to end: `modules.narrate` for the Supertonic
M1 voice and its licence-free synthetic SFX bank, the CC0 docu bed that ships in
`assets/audio`, and `mix_voice`/`loudness_to` for the -22 dB ducked bed and the
-14 LUFS master. Nothing new is recorded or downloaded.

Two passes, because the picture is cut to the voice:

    meta = synth(ep, out)        # speak every line, return durations
    … renderer.prepare(meta) …   # scene windows fall out of those durations
    mix  = build_mix(ep, windows, out)   # place the lines, add SFX at the beats

SFX are event-driven from the same scene table the renderer uses, so a whoosh
lands on the projection wipe, not 0.2 s beside it.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
if str(ROOT.parent) not in sys.path:
    sys.path.insert(0, str(ROOT.parent))

SR = 48000


def _ensure_ffmpeg():
    bindir = '/workspace/bin'
    if Path(bindir, 'ffmpeg').is_file():
        os.environ['PATH'] = bindir + os.pathsep + os.environ.get('PATH', '')


def _dur(path: Path) -> float:
    import soundfile as sf
    info = sf.info(str(path))
    return float(info.frames) / float(info.samplerate)


def _narrate():
    """`modules.narrate`, with duration measured by soundfile.

    narrate._duration shells out to ffprobe; the ffprobe in this build box only
    speaks JSON, so the float parse fails. Measuring the file we just wrote is
    both cheaper and portable, and it keeps the shared module untouched.
    """
    from ..modules import narrate
    narrate._duration = _dur
    return narrate


def lines_of(ep):
    out = []
    for sc in ep.scenes:
        out.append(sc.get('line', '').strip())
    return out


def synth(ep, out_dir: Path, speed: float | None = None):
    """Speak every scene's line; returns [{'text','dur','wav'}]."""
    _ensure_ffmpeg()
    narrate = _narrate()
    adir = out_dir / 'audio'
    adir.mkdir(parents=True, exist_ok=True)
    speed = float(speed or getattr(narrate, 'ST_SPEED', 1.10))
    meta = []
    for i, text in enumerate(lines_of(ep)):
        if not text:
            meta.append({'text': '', 'dur': 0.0, 'wav': None})
            continue
        wav = adir / f'line_{i:02d}.wav'
        if not (wav.is_file() and wav.stat().st_size > 1000):
            narrate._synth_sentence(text, wav, speed=speed)
        meta.append({'text': text, 'dur': _dur(wav), 'wav': str(wav)})
        print(f'  tts {i}: {meta[-1]["dur"]:.2f}s  {text}')
    (adir / 'lines.json').write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    return meta


def _events(ep, windows, lines_meta):
    """SFX placed off the same scene table the picture uses."""
    ev = []
    for i, (sc, w) in enumerate(zip(ep.scenes, windows)):
        kind = sc['kind']
        dur = w['t1'] - w['t0']
        if i == 0:
            ev.append((w['t0'] + 0.05, 'whoosh', -19.0))
        elif sc.get('wipe_in'):
            ev.append((w['t0'], 'whooshL', -15.0))
        else:
            ev.append((w['t0'], 'whoosh', -20.0))
        if kind == 'transplant':
            a, b = sc.get('move', (0.12, 0.62))
            ev.append((w['t0'] + dur * b, 'boom', -14.0))
        if kind == 'tiles':
            tiles = sc.get('count') or 0
            n = int(tiles) if tiles else 0
            for k in range(1, n):
                t = w['t0'] + dur * (0.06 + 0.76 * k / max(1, n - 1))
                ev.append((t, 'popb', -20.0))
        if kind == 'overflow':
            ev.append((w['t0'] + dur * 0.55, 'fill', -17.0))
        if sc.get('verdict'):
            ev.append((w['t0'] + 0.02, 'boom', -13.0))
        if kind in ('ee_compare',):
            ev.append((w['t0'] + 0.05, 'fill', -21.0))
    ev.sort()
    merged = []
    for t, name, db in ev:
        if merged and t - merged[-1][0] < 0.09:
            if db > merged[-1][2]:
                merged[-1] = (t, name, db)
            continue
        merged.append((t, name, db))
    return merged


def build_mix(ep, windows, lines_meta, out_dir: Path):
    """Place the spoken lines on the scene grid, add SFX + bed, master to -14 LUFS."""
    _ensure_ffmpeg()
    narrate = _narrate()
    import soundfile as sf

    adir = out_dir / 'audio'
    starts = []
    total = windows[-1]['t1'] if windows else 0.0
    for w, m in zip(windows, lines_meta):
        starts.append(w['t0'] + 0.10 if m['dur'] > 0 else w['t0'])
    lines = [m['text'] for m in lines_meta if m['text']]
    s2 = [s for s, m in zip(starts, lines_meta) if m['text']]
    if not lines:
        return None
    meta = narrate.synthesize_lines(lines, adir, starts=s2, total=total, audio_first=False)
    voice, _sr = sf.read(meta['voice'])
    if voice.ndim > 1:
        voice = voice.mean(1)
    ev = _events(ep, windows, lines_meta)
    mix, info = narrate.mix_voice(np.asarray(voice, dtype=np.float64), ev)
    mix, ln_info = narrate.loudness_to(mix)
    info.update(ln_info or {})
    wav = adir / 'mix.wav'
    sf.write(str(wav), np.stack([mix, mix], 1), SR)
    info.update({'events': len(ev), 'total': round(total, 3),
                 'speech_s': round(float(sum(m['dur'] for m in lines_meta)), 2)})
    (adir / 'mix_info.json').write_text(json.dumps(info, indent=1, ensure_ascii=False))
    mp4 = adir / 'mix.m4a'
    subprocess.run([os.environ.get('FFMPEG', 'ffmpeg'), '-v', 'error', '-y', '-i', str(wav),
                    '-c:a', 'aac', '-b:a', '192k', str(mp4)], check=True)
    print(f'  mix {wav} events={len(ev)} bed={info.get("bed_vs_voice_db")}dB')
    return str(wav)
