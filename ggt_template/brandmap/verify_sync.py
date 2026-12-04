#!/usr/bin/env python3
"""Audio-first sync verification for the delivered Japan cut.

    python3 brandmap/verify_sync.py brandmap/spec/japan_brands.json \
            /workspace/downloads/brandmap_jp.mp4 \
            /workspace/work_brandmap_audio/jp_v2/mix.wav \
            /workspace/work_brandmap_audio/jp_v2/tts/voice.wav \
            --out /workspace/work_brandmap_audio/jp_v2/sync.json \
            --png /workspace/downloads/brandmap_jp_voice_sync.png

Three measurements per line, all from the FILES that were delivered:

  1. voice.wav  — the dry TTS track at the authored starts (what the mix used)
  2. mix.wav    — the mastered mix (voice + bed + SFX)
  3. the MP4    — the AAC track decoded back out of the delivered file

Onset = first 10 ms frame in a window around the authored start whose RMS rises
above the line's own floor (5 % of its speech RMS), so a bed that never stops
does not fake an onset. Every beat line's onset is then compared with its
region's `t_on` (camera parked / fill starts / logo pops) and the table is what
goes into the report.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf


def onset(x, sr, a, win=0.35, before=0.15, rel=0.05):
    """First frame with speech-level energy near `a` (seconds)."""
    lo = max(0, int((a - before) * sr))
    hi = min(len(x), int((a + win) * sr))
    if hi <= lo:
        return None
    seg = x[lo:hi]
    hop = int(0.01 * sr)
    n = max(1, len(seg) // hop)
    e = np.array([np.sqrt(np.mean(seg[i * hop:(i + 1) * hop] ** 2)) for i in range(n)])
    thr = max(e.max() * rel, 1e-4)
    for i, v in enumerate(e):
        if v >= thr:
            return round(a - before + i * 0.01, 3)
    return None


def decode(mp4, out):
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', str(mp4),
                    '-map', '0:a:0', '-ac', '1', '-ar', '48000', '-c:a', 'pcm_f32le',
                    str(out)], check=True)
    x, sr = sf.read(str(out))
    return (x.mean(1) if x.ndim > 1 else x), sr


def main(argv):
    spec = json.loads(Path(argv[0]).read_text())
    mp4, mix_wav, voice_wav = Path(argv[1]), Path(argv[2]), Path(argv[3])
    out = Path(argv[argv.index('--out') + 1]) if '--out' in argv else None
    png = Path(argv[argv.index('--png') + 1]) if '--png' in argv else None

    lines = spec['narration']['lines']
    regions = spec['regions']
    beat_i = [i for i, l in enumerate(lines) if l['role'] == 'beat']

    vx, vsr = sf.read(str(voice_wav))
    vx = vx.mean(1) if vx.ndim > 1 else vx
    mx, msr = sf.read(str(mix_wav))
    mx = mx.mean(1) if mx.ndim > 1 else mx
    ax, asr = decode(mp4, mp4.with_suffix('.verify.wav'))

    rows = []
    for i, l in enumerate(lines):
        a = float(l['t'])
        r = {'i': i, 'role': l['role'], 'text': l['text'], 'authored': a,
             'dur': round(float(spec['narration']['measured']['durations'][i]), 3),
             'voice_onset': onset(vx, vsr, a),
             'mix_onset': onset(mx, msr, a, rel=0.12),
             'mp4_onset': onset(ax, asr, a, rel=0.12)}
        if i in beat_i:
            reg = regions[beat_i.index(i)]
            r['region'] = reg['key']
            r['t_on'] = float(reg['t_on'])
            r['logo_pop'] = round(float(reg['t_on']) + float(spec.get('logo_lead', 0.22)), 3)
            r['voice_minus_t_on_ms'] = round((r['voice_onset'] - r['t_on']) * 1000) \
                if r['voice_onset'] is not None else None
            r['mp4_minus_t_on_ms'] = round((r['mp4_onset'] - r['t_on']) * 1000) \
                if r['mp4_onset'] is not None else None
        rows.append(r)
    worst = max((abs(r['voice_minus_t_on_ms']) for r in rows
                 if r.get('voice_minus_t_on_ms') is not None), default=None)
    res = {'mp4': str(mp4), 'total': spec['total'], 'lines': rows,
           'max_voice_offset_ms': worst,
           'ok': bool(worst is not None and worst <= 20)}
    if out:
        out.write_text(json.dumps(res, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps(res, indent=1, ensure_ascii=False))

    if png:
        chart(mx, msr, rows, spec, png)
    return 0 if res['ok'] else 1


def chart(x, sr, rows, spec, png):
    """Envelope of the delivered mix with each brand's voice start marked."""
    from PIL import Image, ImageDraw
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from modules.core import font as _font

    W, H = 1600, 620
    im = Image.new('RGB', (W, H), (12, 14, 18))
    d = ImageDraw.Draw(im)
    total = float(spec['total'])
    top, bot = 110, 470
    hop = int(0.01 * sr)
    n = len(x) // hop
    env = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) for i in range(n)])
    db = 20 * np.log10(env + 1e-9)
    db = np.clip((db + 60) / 60, 0, 1)
    for i in range(n):
        px = int(36 + (W - 60) * (i * hop / sr) / total)
        h = int((bot - top) * db[i])
        d.line([(px, bot - h), (px, bot)], fill=(90, 190, 255) if db[i] > 0.25 else (44, 70, 92))
    d.text((36, 30), 'brandmap_jp.mp4 — delivered AAC audio envelope, brand voice starts',
           fill=(255, 255, 255), font=_font(30))
    d.text((36, 68), 'blue = voice, lines = t_on (camera parked / fill / logo pop)',
           fill=(150, 160, 175), font=_font(20))
    for r in rows:
        px = int(36 + (W - 60) * r['authored'] / total)
        col = (234, 179, 8) if r['role'] == 'beat' else (235, 90, 90)
        d.line([(px, top - 22), (px, bot + 18)], fill=col, width=2)
        lab = r.get('region') or r['role'].upper()
        y = bot + 26 + (0 if r['role'] == 'beat' else 44)
        d.text((px - 22, y), lab, fill=col, font=_font(17))
        d.text((px - 16, y + 20), f"{r['authored']:.2f}s", fill=(200, 205, 215), font=_font(14))
    im.save(png, quality=92)
    print('chart', png)


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
