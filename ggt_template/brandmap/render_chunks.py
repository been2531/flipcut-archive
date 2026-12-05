#!/usr/bin/env python3
"""Chunked BrandMap render — one budget-limited pass per call, resumable.

    python3 brandmap/render_chunks.py brandmap/spec/japan_brands.json \
            --out /workspace/downloads/brandmap_jp.mp4 \
            --work /workspace/work_brandmap_audio/jp --budget 250

The whole cut is ~36 min of single-core frame work on this box (2.1–2.3 s per
1080×1920 frame), longer than one shell call is allowed. So the render is cut on
frame boundaries into 4 s segments under `--work/seg/`; a call renders segments
until its budget runs out and exits with the count done. Once every segment
exists, the same call joins them with the concat demuxer (`-c copy`, identical
x264 settings) and muxes the mastered narration, then prints DONE.

Nothing here re-implements the builder: `build.clip` owns the frames.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / 'modules'))

_s = importlib.util.spec_from_file_location('bmbuild', HERE / 'build.py')
bm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bm)


def frames(spec):
    return int(round(float(spec['total']) * int(spec.get('fps', 30))))


def seg_path(seg_dir, k):
    return seg_dir / f'seg_{k:03d}.mp4'


def seg_done(seg_dir, k):
    p = seg_path(seg_dir, k)
    return p.is_file() and p.stat().st_size > 1000


def concat(segs, out):
    lst = Path(out).with_suffix('.concat.txt')
    lst.write_text(''.join(f"file '{p.resolve()}'\n" for p in segs))
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
                    '-f', 'concat', '-safe', '0', '-i', str(lst),
                    '-c', 'copy', str(out)], check=True)
    lst.unlink(missing_ok=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('spec')
    ap.add_argument('--out', required=True)
    ap.add_argument('--work', required=True)
    ap.add_argument('--budget', type=float, default=250)
    ap.add_argument('--seg-frames', type=int, default=64)
    ap.add_argument('--assume-per-frame', type=float, default=2.9,
                    help='first-segment time estimate (s/frame) under load')
    ap.add_argument('--audio', help='mastered wav to mux (default <work>/mix.wav)')
    ap.add_argument('--no-concat', action='store_true')
    a = ap.parse_args(argv)

    t_start = time.time()
    spec = bm.load(a.spec)
    work = Path(a.work)
    seg_dir = work / 'seg'
    seg_dir.mkdir(parents=True, exist_ok=True)
    nf = frames(spec)
    n = (nf + a.seg_frames - 1) // a.seg_frames
    fps = int(spec.get('fps', 30))
    merc = bm.build_mercator()

    for stale in seg_dir.glob('seg_*.part.mp4'):
        stale.unlink()                      # a call that died mid-encode
    done = sum(1 for k in range(n) if seg_done(seg_dir, k))
    rate = a.assume_per_frame
    for k in range(n):
        if seg_done(seg_dir, k):
            continue
        nfr = min(a.seg_frames, nf - k * a.seg_frames)
        # never start a segment the call cannot finish: a killed encode leaves
        # a file the next run must not trust, and the shell closes at 300 s
        if time.time() - t_start + nfr * rate * 1.15 > a.budget:
            break
        t0 = k * a.seg_frames / fps
        t1 = min(nf, (k + 1) * a.seg_frames) / fps
        part = seg_path(seg_dir, k).with_suffix('.part.mp4')
        t_seg = time.time()
        bm.clip(spec, str(part), fps=fps, merc=merc, t0=t0, t1=t1)
        if part.stat().st_size <= 1000:
            raise SystemExit(f'segment {k} came out empty')
        part.replace(seg_path(seg_dir, k))
        # a single fast segment must not make the next call over-commit
        rate = max(3.0, (time.time() - t_seg) / max(1, nfr))
        done += 1
    print(f'segments {done}/{n}  ({time.time() - t_start:.0f}s, {rate:.2f}s/frame)', flush=True)

    if done < n:
        return 0

    video = work / 'video.mp4'
    if not video.is_file():
        part = work / 'video.part.mp4'
        concat([seg_path(seg_dir, k) for k in range(n)], part)
        part.replace(video)
    if a.no_concat:
        print('DONE', video)
        return 0
    wav = Path(a.audio) if a.audio else work / 'mix.wav'
    # the last chunk can flush a few frames short; trim the audio to the picture
    bm._audio_mod().mux_exact(video, wav, Path(a.out))
    st = bm.streams(a.out)
    rep_path = work / 'audio_report.json'
    if rep_path.is_file():
        rep = json.loads(rep_path.read_text())
        rep['format'] = st
        rep_path.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + '\n')
    print('DONE', a.out, json.dumps(st, ensure_ascii=False))
    if not (st['has_video'] and st['has_audio']):
        raise SystemExit(f'missing stream in {a.out}: {st}')
    shutil.rmtree(seg_dir, ignore_errors=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
