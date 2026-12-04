#!/usr/bin/env python3
"""Probe the real spoken length of each Japan narration line (audio-first step 1).

    python3 brandmap/probe_tts.py brandmap/spec/japan_brands.json /tmp/bm_jp_probe

Synthesizes every line with the same engine/speed the episode uses, prints the
take duration after the factory's silence trim, and writes `durations.json`.
Nothing is placed on a timeline here: these numbers are what the beats are built
from.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'modules'))

from modules import narrate as N  # noqa: E402


def main(argv):
    spec = json.loads(Path(argv[0]).read_text())
    out = Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    speed = float(spec['narration'].get('speed') or N.ST_SPEED)
    lines = spec['narration']['lines']
    durs = []
    for i, l in enumerate(lines):
        p = out / f'probe_{i:02d}.wav'
        if not (p.is_file() and p.stat().st_size > 1000):
            N._synth_sentence(l['text'], p, speed=speed)
        durs.append(round(N._duration(p), 3))
        print(f"{i:02d} {durs[-1]:6.3f}s  {l['role']:5s}  {l['text']}")
    data = {'speed': speed, 'durations': durs,
            'lines': [{'role': l['role'], 'text': l['text'], 'dur': d} for l, d in zip(lines, durs)],
            'speech_s': round(sum(durs), 3)}
    (out / 'durations.json').write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({'speech_s': data['speech_s'], 'durations': durs}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
