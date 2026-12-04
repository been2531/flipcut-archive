"""Build the 3-Second Quiz pilots end to end.

    python3 -m quiz.render --all                 # every spec under quiz/spec
    python3 -m quiz.render flag_quiz --sheet     # one spec + review sheet
    python3 -m quiz.render --all --no-tts        # bed + SFX only

One run does what the factory's episodes do: QC the spec, plan the cut, build
the mix, render the frames straight into ffmpeg, mux, then measure the result
(duration, loudness, true peak, QC frame scan) into `build/<id>.json`.
`--sheet` also writes the review contact sheet used for eyeball inspection.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import audio, engine, paths as P

SHEET_W = 1080


def load_spec(name: str) -> tuple[Path, dict]:
    p = Path(name)
    if not p.suffix:
        p = P.SPECS / f'{name}.json'
    elif not p.is_file():
        p = P.SPECS / Path(name).name
    if not p.is_file():
        raise SystemExit(f'spec not found: {name}')
    return p, json.loads(p.read_text())


def frames(spec: dict, fps: int):
    pl = engine.plan(spec)
    n = int(round(pl['total'] * fps))
    for i in range(n):
        yield np.asarray(engine.render(spec, i / fps).convert('RGB'))


def build(spec: dict, fps=30, tts=True, sheet=False) -> dict:
    errs = engine.validate(spec)
    if errs:
        raise SystemExit(f"{spec['id']}: spec problems: {errs}")
    pl = engine.plan(spec)
    P.BUILD.mkdir(parents=True, exist_ok=True)
    sid = spec['id']
    wav = P.BUILD / f'{sid}.wav'
    vid = P.BUILD / f'{sid}_video.mp4'
    out = P.BUILD / f'{sid}.mp4'

    t0 = time.time()
    lines = audio.ensure_lines(spec) if tts else []
    a_rep = audio.build_audio(spec, pl, wav, tts=tts, lines=lines)
    t_audio = time.time() - t0

    t1 = time.time()
    audio.encode_video(frames(spec, fps), fps, vid)
    t_video = time.time() - t1
    audio.mux(vid, wav, out)

    qc = engine.qc_frames(spec, step=0.2)
    rep = dict(id=sid, title=spec['title'], kind=spec['kind'],
               questions=len(spec['questions']),
               plan={k: (round(v, 3) if isinstance(v, float) else v)
                     for k, v in pl.items() if k not in ('qs', 'timing')},
               timing=pl['timing'],
               video=str(out.relative_to(P.REPO)),
               audio=str(wav.relative_to(P.REPO)),
               bytes=out.stat().st_size,
               fps=fps,
               audio_report=audio.audio_report(wav),
               mix=a_rep,
               audio_seconds=round(t_audio, 1),
               render_seconds=round(t_video, 1),
               qc=dict(ok=qc['ok'], findings=qc['findings'], frames=qc['frames']))
    (P.BUILD / f'{sid}.json').write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    if sheet:
        rep['sheet'] = str(make_sheet(spec).relative_to(P.REPO))
    return rep


# ---- review sheet ----------------------------------------------------------
def _cell(sheet: Image.Image, im: Image.Image, x: int, y: int, w: int, h: int,
          label: str = '', note: str = ''):
    d = ImageDraw.Draw(sheet)
    k = min(w / im.width, h / im.height)
    th, tw = round(im.height * k), round(im.width * k)
    sheet.paste(im.resize((tw, th), Image.LANCZOS), (x + (w - tw) // 2, y + (h - th) // 2))
    if label or note:
        d.rectangle((x, y + h, x + w, y + h + 44), fill=(16, 18, 24))
    if label:
        d.text((x + 8, y + h + 4), label, font=engine.font(str(P.SANS_SEMI), 20),
               fill=(232, 179, 58))
    if note:
        d.text((x + 8, y + h + 25), note, font=engine.font(str(P.SANS_MED), 16),
               fill=(150, 160, 175))


def make_sheet(spec: dict) -> Path:
    """Contact sheet: every question's count + answer, plus a gauge strip."""
    pl = engine.plan(spec)
    t = pl['timing']
    shots = [('INTRO', 0.9)]
    for q in pl['qs']:
        shots.append((f"Q{q['i'] + 1} COUNT", q['a'] + 1.5))
        shots.append((f"Q{q['i'] + 1} ANSWER", q['count_b'] + 0.36))
    shots.append(('OUTRO', pl['outro'][0] + 1.3))

    cols, cw, ch = 5, SHEET_W // 5, 384
    cap = 44
    rows = (len(shots) + cols - 1) // cols
    strip_n = 6
    sw, sh = SHEET_W // strip_n, 320
    head = 74
    H = head + rows * (ch + cap) + 52 + sh + cap + 30
    sheet = Image.new('RGB', (SHEET_W, H), (10, 12, 17))
    d = ImageDraw.Draw(sheet)
    d.text((24, 18), f"{spec['title']}  ·  {spec['id']}", font=engine.font(str(P.DISPLAY), 30),
           fill=(244, 241, 233))
    d.text((24, 52), f"{len(spec['questions'])} questions · {pl['total']:.2f}s · "
                     f"1080x1920 · {engine.FPS} fps", font=engine.font(str(P.SANS_MED), 19),
           fill=(152, 162, 179))

    for i, (label, tt) in enumerate(shots):
        fr = engine.render(spec, min(tt, pl['total'] - 0.01))
        r, c = divmod(i, cols)
        x, y = c * cw, head + r * (ch + cap)
        q = (i - 1) // 2 if 0 < i <= 2 * len(pl['qs']) else None
        note = f"t={tt:.2f}s"
        if q is not None:
            note += f" · {spec['questions'][q].get('tier', '')}"
        _cell(sheet, fr, x, y, cw, ch, label, note)

    y0 = head + rows * (ch + cap) + 34
    d.text((24, y0 - 8), 'GAUGE · Q1 every 0.5 s', font=engine.font(str(P.SANS_SEMI), 19),
           fill=(152, 162, 179))
    for i in range(strip_n):
        tt = pl['qs'][0]['a'] + i * 0.5
        fr = engine.render(spec, tt)
        _cell(sheet, fr, i * sw, y0 + 26, sw, sh, f'{tt - pl["qs"][0]["a"]:.1f}s')

    out = P.BUILD / f"{spec['id']}_sheet.png"
    sheet.save(out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('specs', nargs='*', help='spec id or path (default: all)')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--no-tts', action='store_true')
    ap.add_argument('--sheet', action='store_true')
    a = ap.parse_args(argv)

    if a.all or not a.specs:
        names = sorted(p.stem for p in P.SPECS.glob('*.json'))
    else:
        names = a.specs

    reps = []
    for nm in names:
        path, spec = load_spec(nm)
        print(f'== {spec["id"]} ({path.name})', flush=True)
        rep = build(spec, fps=a.fps, tts=not a.no_tts, sheet=a.sheet)
        print(f"   {rep['plan']['total']}s · {rep['bytes'] / 1e6:.2f} MB · "
              f"render {rep['render_seconds']}s · qc {'ok' if rep['qc']['ok'] else rep['qc']['findings']}",
              flush=True)
        reps.append(rep)

    summary = P.BUILD / 'summary.json'
    prev = json.loads(summary.read_text()) if summary.is_file() else {}
    for r in reps:
        prev[r['id']] = {k: r[k] for k in ('title', 'kind', 'questions', 'plan', 'video',
                                           'audio', 'bytes', 'audio_report', 'qc')}
        prev[r['id']]['sheet'] = r.get('sheet')
    summary.write_text(json.dumps(prev, indent=2, ensure_ascii=False))
    print(f'wrote {summary}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
