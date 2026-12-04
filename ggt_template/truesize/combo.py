"""True Size **v5 combo** — three finished pairs in one 25 s cut.

v5 in motion (`v5motion.py`) spends 18–35 s on *one* pair: the shape flies in, then
the camera and the captions carry the rest.  On the measured reference sheet
(`downloads/truesize_vertical_refs_sheet.png`, 6 channels, 6–22 M views) the same
format is cut the other way round: a new country arrives every five to eight
seconds, each flight lands inside ~1.3 s, and the caption changes only two or
three times per pair.  The rhythm is the arrivals, not the explanation.

This module chains three finished stills (`specs/v5_compositions.json`) into that
cut.  Nothing about the look moves: every part is drawn by `HookRenderer` — the
same masks, fills, rims, labels, caption and grain — and the only thing this file
adds is the clock and the cut points.

    part 1  0.0 – 8.0 s   Greenland → Africa     (the map's biggest lie)
    part 2  8.0 – 16.5 s  China → Africa         (a third of the continent)
    part 3  16.5 – 25.0 s Alaska → Lower 48      (half the country? a fifth)

Each part opens with its own shape already in the air (`flight_q0`), lands at
`flight[1]`, and is cut away on the next part's first frame.  The parts are
rendered from `specs/v5_combo.json`; a part may override the still's camera or
landing anchor (`override`) when the shipped composition does not hold the pair
inside the frame.

Audio is the archive's own line: `modules.narrate` (Supertonic M1) at the
absolute times the cut gives each line, its synthetic SFX bank with a lift /
landing / label hit per part, the CC0 docu bed, then the two-pass loudness solve
to −14.5 LUFS with True Peak ≤ −2.0 dBTP (the shorts delivery target).

Usage
-----
    python3 -m ggt_template.truesize.combo --stills 0,1.3,8.5,17.8
    python3 -m ggt_template.truesize.combo --prepare
    python3 -m ggt_template.truesize.combo --segment 0:375
    python3 -m ggt_template.truesize.combo --finish
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .render import Cam, H, W, lerp
from .v5 import Cut
from .v5motion import (HookRenderer, MotionCut, _ffmpeg, hang, loudness, measure,
                       probe_streams)

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
SPEC = HERE / 'specs' / 'v5_combo.json'
V5_SPEC = HERE / 'specs' / 'v5_compositions.json'

TARGET_LUFS = -14.5
TARGET_TP = -2.0


# ------------------------------------------------------------------ renderer
class ComboPart(HookRenderer):
    """`HookRenderer` with a per-part choice of how wide the opening frame is.

    The hook renderer opens on the pair's own fit, which is right when the two
    countries sit at one latitude (Greenland / Africa).  A pair spread across
    8,000 km of Asia or North America fits a 9:16 frame only by turning the
    picture into a strip, so a part may name its opening zoom (`open_k`, km per
    pixel) and how far towards the pair's centre to sit (`open_at`, 0–1).
    """

    def hook_cams(self):
        if 'hcams' in self._spots:
            return self._spots['hcams']
        pair = hang(self.cut.pair_cam())
        final = hang(self.cut.cam())
        d = float(self.spec.get('open_at', 1.0))
        ok = float(self.spec.get('open_k') or pair.k)
        open_ = hang(Cam(lerp(final.cx, pair.cx, d), lerp(final.cy, pair.cy, d), ok))
        lx, ly = self.land_xy()
        press = hang(Cam(lerp(final.cx, lx, 0.05), lerp(final.cy, ly, 0.05),
                         final.k * self.press_k))
        self._spots['hcams'] = (open_, final, press)
        return self._spots['hcams']

    def plate_crop(self, cam):
        return south_fade(super().plate_crop(cam), cam)


def south_fade(img: Image.Image, cam: Cam, lat0=-54.0, lat1=-70.0, depth=0.94):
    """Carry the bottom of a frame into the same polar night the north gets.

    The baked plate's Antarctic coast is a smeared white edge (the docstring of
    `v5motion.hang` names it).  A still keeps it out of frame by holding the
    camera south end at 6,900 km, but a combo opening has to show the carried
    country's own place *and* the ground country at one scale, and that frame is
    taller than the map body — so the first second of the cut showed a dirty
    land band under the caption.  Fading it to the plate's deep water keeps the
    look the same and costs nothing when the frame does not reach that far.
    """
    from .projection import equal_earth_inv
    ys = np.arange(H, dtype=np.float64)
    y_km = cam.cy + (H / 2.0 - ys) * cam.k
    _, lat = equal_earth_inv(np.full_like(y_km, cam.cx), y_km)
    if float(lat.min()) > lat0 - 2:
        return img
    w = (np.clip((lat0 - lat) / (lat0 - lat1), 0, 1) ** 1.2) * depth
    arr = np.asarray(img, dtype=np.float32)
    bg = np.asarray((8, 22, 36), np.float32)
    arr = arr * (1 - w[:, None, None]) + bg * w[:, None, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


class ComboRenderer:
    """Three `ComboPart`s end to end, addressed by one absolute clock."""

    def __init__(self, doc: dict):
        stills = {c['id']: c for c in json.loads(V5_SPEC.read_text(encoding='utf-8'))['cuts']}
        self.doc = doc
        self.fps = int(doc.get('fps', 30))
        self.parts: list[tuple[float, float, ComboPart]] = []
        t = 0.0
        for c in doc['combos']:
            if c.get('still'):
                # a pair built for this cut alone: no shipped still owns it
                raw = dict(c['still'])
            else:
                raw = dict(stills[c['cut']])
            raw.update(c.get('override') or {})
            spec = dict(doc.get('defaults') or {})
            spec.update(c)
            spec['id'] = raw['id']
            spec['episode'] = raw.get('episode', raw['id'])
            cut = MotionCut(Cut(raw), spec)
            part = ComboPart(cut, spec)
            part.prepare(None)
            self.parts.append((t, t + part.total(), part))
            t += part.total()
        self.total_s = t

    def total(self):
        return self.total_s

    def part_at(self, t):
        for t0, t1, part in self.parts[:-1]:
            if t < t1 - 1e-6:
                return t0, t1, part
        t0, t1, part = self.parts[-1]
        return t0, t1, part

    def frame_at(self, t):
        t0, t1, part = self.part_at(t)
        local = max(0.0, min(t - t0, part.total() - 1e-3))
        return part.frame_at(local)

    # ------------------------------------------------------------- bookkeeping
    def timeline(self):
        rows = []
        for t0, t1, part in self.parts:
            for b in part.scenes_t:
                rows.append({'combo': part.cut.id, 'kind': b.kind, 't0': round(t0 + b.t0, 3),
                             't1': round(t0 + b.t1, 3), 'caption': b.caption, 'hi': b.hi})
        return rows

    def lines_with_starts(self):
        out = []
        for t0, t1, part in self.parts:
            for i, b in enumerate(part.scenes_t):
                lines = part.spec.get('lines') or []
                text = lines[i] if i < len(lines) else b.caption
                out.append({'text': text, 'start': round(t0 + b.t0 + b.text_at, 3),
                            'caption': b.caption})
        return out


# ------------------------------------------------------------------ story
def build(doc: dict | None = None) -> ComboRenderer:
    doc = doc or json.loads(SPEC.read_text(encoding='utf-8'))
    return ComboRenderer(doc)


def audio_plan(r: ComboRenderer):
    """Every lift, every landing, every caption change — on the absolute clock."""
    ev = []
    for t0, t1, part in r.parts:
        fl = part.spec.get('flight') or [0.0, 1.30]
        ev.append((t0 + float(fl[0]) + 0.00, 'whooshL', -16.0))
        ev.append((t0 + float(fl[0]) + 0.02, 'whoosh', -22.0))
        ev.append((t0 + float(fl[1]), 'boom', -15.5))
        ev.append((t0 + float(fl[1]) + 0.12, 'label', -26.0))
        ev.append((t0 + float(fl[1]) + 0.30, 'fill', -22.0))
        for b in part.scenes_t[2:]:
            ev.append((t0 + b.t0, 'whoosh', -27.0))
    ev.sort()
    starts = [ln['start'] for ln in r.lines_with_starts()]
    return starts, ev


def build_audio(r: ComboRenderer, out_dir: Path):
    from . import audio as _a
    import soundfile as sf

    narrate = _a._narrate()
    adir = out_dir / 'audio'
    adir.mkdir(parents=True, exist_ok=True)
    lines = [ln['text'] for ln in r.lines_with_starts()]
    starts, events = audio_plan(r)
    # `narrate.synthesize_lines` caches by index (`sent_00.wav`, …) and will
    # happily speak yesterday's sentence when a line is re-written. Keep the
    # text next to the audio and drop the cache when it no longer matches.
    stamp = adir / 'lines.json'
    if not stamp.is_file() or json.loads(stamp.read_text(encoding='utf-8')) != lines:
        for f in adir.glob('sent_*.wav'):
            f.unlink()
        stamp.write_text(json.dumps(lines, ensure_ascii=False, indent=1), encoding='utf-8')
    total = r.total()
    info = narrate.synthesize_lines(lines, adir, starts=starts, total=total, audio_first=False)
    print(f'  tts {info["speech_s"]:.2f}s of speech in {total:.2f}s '
          f'({info["speech_ratio"] * 100:.0f}%)')
    voice, _sr = sf.read(info['voice'])
    if voice.ndim > 1:
        voice = voice.mean(1)
    mix, mi = narrate.mix_voice(voice.astype('float64'), events)
    mix, ln = loudness(mix, adir / 'mix_norm.wav', TARGET_LUFS, TARGET_TP)
    wav = adir / 'mix.wav'
    sf.write(str(wav), np.stack([mix, mix], 1), narrate.SR)
    loud = measure(wav)
    mi.update(ln or {})
    mi.update({'events': len(events), 'total': round(total, 3),
               'speech_s': info['speech_s'], 'speech_ratio': info['speech_ratio'],
               'integrated_lufs': loud.get('I'), 'true_peak': loud.get('TP'),
               'target_lufs': TARGET_LUFS, 'target_tp': TARGET_TP})
    (adir / 'mix_info.json').write_text(json.dumps(mi, indent=1, ensure_ascii=False))
    print(f'  mix {loud.get("I")} LUFS / {loud.get("TP")} dBTP, bed {mi.get("bed_vs_voice_db")} dB')
    return wav, mi


# ------------------------------------------------------------------ encode
def encode(r: ComboRenderer, out_dir: Path, f0: int, f1: int, out_mp4: Path):
    ff = _ffmpeg()
    fps = r.fps
    cmd = [ff, '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
           '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
           '-g', '60', '-threads', '1', '-x264-params', 'rc-lookahead=10:ref=1:bframes=2',
           '-movflags', '+faststart', str(out_mp4)]
    err = open(out_dir / f'ffmpeg_{f0}-{f1}.log', 'wb')
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err)
    t_start = time.time()
    try:
        for i in range(f0, f1):
            img = r.frame_at(i / fps)
            proc.stdin.write(img.tobytes())
            if (i - f0) % 30 == 0:
                el = time.time() - t_start
                done = i - f0
                print(f'  [{f0}-{f1}] frame {done}/{f1 - f0}  '
                      f'{el / max(1, done + 1):.2f}s/f', flush=True)
        proc.stdin.close()
    except BrokenPipeError:
        print(f'  [{f0}-{f1}] ffmpeg closed the pipe early', flush=True)
    return proc.wait()


def probe_duration(mp4: Path):
    r = subprocess.run(['ffprobe', str(mp4)], capture_output=True, text=True)
    try:
        return float(json.loads(r.stdout)['format']['duration'])
    except Exception:
        return 0.0


def sheet_exact(mp4: Path, dest: Path, fps: int, step=0.4, cols=6, tw=200):
    """Contact sheet picked by frame number, not by the `fps` filter.

    `qc.extract_frames` resamples with `fps=1/step`, and on a concatenated cut
    it dropped one frame at a segment join: every label after 14 s sat 0.4 s
    early (the 16.4 s cell already showed the next combo).  Selecting
    `n = round(t*fps)` cannot drift — the label is the frame.
    """
    from . import qc
    dst = mp4.parent / 'qc_exact'
    dst.mkdir(parents=True, exist_ok=True)
    for f in dst.glob('*.png'):
        f.unlink()
    n_total = int(round(probe_duration(mp4) * fps))
    idx = [min(n_total - 1, int(round(i * step * fps))) for i in range(int(n_total / (step * fps)) + 1)]
    expr = '+'.join(f'eq(n\\,{n})' for n in idx)
    subprocess.run([_ffmpeg(), '-v', 'error', '-y', '-i', str(mp4),
                    '-vf', f"select='{expr}',scale=270:-1", '-fps_mode', 'passthrough',
                    str(dst / 'f_%03d.png')], check=True)
    paths = sorted(dst.glob('f_*.png'))
    labels = [f'{n / fps:.1f}s' for n in idx]
    qc.contact_sheet(paths, dest, cols=cols, tw=tw, labels=labels)
    return dest, len(paths)


def finish(r: ComboRenderer, out_dir: Path, dest: Path, name: str):
    segs = sorted(out_dir.glob('seg_*.mp4'))
    if not segs:
        raise SystemExit('no segments to join')
    lst = out_dir / 'segments.txt'
    lst.write_text(''.join(f"file '{s.name}'\n" for s in segs))
    mp4 = out_dir / f'{name}.mp4'
    subprocess.run([_ffmpeg(), '-y', '-v', 'error', '-f', 'concat', '-safe', '0',
                    '-i', str(lst), '-c', 'copy', str(mp4)], check=True)
    mix = out_dir / 'audio' / 'mix.wav'
    final = out_dir / f'{name}_av.mp4'
    subprocess.run([_ffmpeg(), '-y', '-v', 'error', '-i', str(mp4), '-i', str(mix),
                    '-map', '0:v:0', '-map', '1:a:0', '-c:v', 'copy', '-c:a', 'aac',
                    '-b:a', '192k', '-ar', '48000', '-ac', '2', '-shortest',
                    '-movflags', '+faststart', str(final)], check=True)
    dur = probe_duration(final)
    dest.mkdir(parents=True, exist_ok=True)
    shipped = dest / f'{name}.mp4'
    shipped.write_bytes(final.read_bytes())
    sheet = dest / f'{name}_sheet_0.4s.jpg'
    sheet_exact(shipped, sheet, r.fps)
    loud = measure(out_dir / 'audio' / 'mix.wav')
    out = {'mp4': str(shipped), 'sheet': str(sheet), 'seconds': round(dur, 2),
           'lufs': loud['I'], 'true_peak': loud['TP'], 'streams': probe_streams(shipped)}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return out


# ------------------------------------------------------------------ cli
def main(argv=None):
    ap = argparse.ArgumentParser(description='Render the True Size v5 combo cut.')
    ap.add_argument('--stills', default='')
    ap.add_argument('--prepare', action='store_true')
    ap.add_argument('--segment', default='')
    ap.add_argument('--finish', action='store_true')
    ap.add_argument('--dest', default='/workspace/downloads')
    ap.add_argument('--name', default='')
    args = ap.parse_args(argv)

    _ffmpeg()
    doc = json.loads(SPEC.read_text(encoding='utf-8'))
    name = args.name or doc.get('id', 'v5_combo1')
    # the work directory is the cut's own id; --name only renames what ships
    out_dir = OUT / doc.get('id', 'v5_combo1')
    r = build(doc)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f'[{name}] {r.total():.2f}s in {len(r.parts)} parts: '
          + ', '.join(f'{p.cut.id} {p.total():.2f}s' for _t0, _t1, p in r.parts))

    if args.stills:
        for t in [float(x) for x in args.stills.split(',') if x.strip()]:
            p = out_dir / f'still_{t:05.2f}.png'
            r.frame_at(t).save(p)
            print(p)
        return 0
    if args.prepare:
        wav, mi = build_audio(r, out_dir)
        (out_dir / 'timeline.json').write_text(json.dumps(
            {'cut': name, 'fps': r.fps, 'total': round(r.total(), 3),
             'beats': r.timeline(), 'lines': r.lines_with_starts(),
             'audio': mi}, indent=1, ensure_ascii=False))
        print(f'  audio {wav}')
        return 0
    if args.segment:
        f0, f1 = [int(v) for v in args.segment.split(':')]
        encode(r, out_dir, f0, f1, out_dir / f'seg_{f0:04d}.mp4')
        print(f'  segment {f0}:{f1} done')
        return 0
    if args.finish:
        finish(r, out_dir, Path(args.dest), name)
        return 0
    raise SystemExit('need --stills / --prepare / --segment / --finish')


if __name__ == '__main__':
    raise SystemExit(main())
