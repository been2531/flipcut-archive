"""Render the Hidden Networks Red Sea pilot: 1080x1920 mp4 + 6 stills + sheet."""
from __future__ import annotations
import importlib.util
import json
import os
import sys
import time
import subprocess
from pathlib import Path

try:
    os.nice(15)
except Exception:
    pass

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]  # ggt_template/
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'modules'))

from PIL import Image, ImageDraw
import numpy as np
from modules.core import W, H, Cam, collect_reacts, pose_at, build_mercator, crop_basemap, text_sprite, paste, WHITE
from modules.demo_render import _draw_stack
from modules.caption_review import review_pilot, compose_sheet
from modules.narrate import synthesize_script, mix_voice, loudness_to, write_mix, mux
from modules.ref_checklist import check_episode

FPS = int(os.environ.get('GGT_FPS', '30'))
OUT = HERE / 'out'


def still_times(total):
    # six evenly spaced samples, inset from the ends
    step = float(total) / 6.0
    return [round(step * (i + 0.5), 2) for i in range(6)]


def load_scenes():
    spec = importlib.util.spec_from_file_location('redsea_scenes', HERE / 'scenes.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_plan():
    return load_scenes().build_plan()


def draw_frame(merc, keys, holds, reacts, elements, t):
    lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
    cam = Cam(lon, lat, hd, rot)
    rgb = crop_basemap(merc, cam)
    fr = rgb.convert('RGBA')
    _draw_stack(fr, cam, elements, t)
    return fr.convert('RGB')


def pre_render_captions(mod, plan, merc, keys, holds, reacts, elements, times):
    """Settle caption wording before the encode. Aborts if the review fails."""
    captions = list(plan.get('captions') or mod.CAPTIONS)
    report = review_pilot(HERE, captions, times, fs=int(mod.CAP_FS))
    frames = {}
    for row in report['rows']:
        t_shot = float(row['t_shot'])
        if t_shot not in frames:
            frames[t_shot] = draw_frame(merc, keys, holds, reacts, elements, t_shot)
    sheet = compose_sheet(report['rows'], frames, OUT / 'caption_sheet.jpg',
                          title='Pre-render caption sheet  ·  Red Sea cables')
    (OUT / 'caption_review.json').write_text(
        json.dumps({k: report[k] for k in ('ok', 'findings', 'rows', 'still_times')},
                   indent=2, ensure_ascii=False) + '\n')
    print('caption review', 'OK' if report['ok'] else 'FAIL', flush=True)
    for f in report['findings']:
        print(' ', f, flush=True)
    print('wrote', sheet, flush=True)
    if not report['ok']:
        raise SystemExit('caption review failed; settle wording before rendering')
    return report


def contact_sheet(shots, path, times):
    tw, th = 360, 640
    pad, top = 16, 72
    cols, rows = 3, 2
    sheet = Image.new('RGBA', (pad + cols * (tw + pad), top + rows * (th + pad) + 16), (12, 14, 18, 255))
    title = text_sprite('Hidden Networks  ·  Red Sea cables  ·  45s', 32, WHITE, stroke=4)
    paste(sheet, title, sheet.width / 2, 28, 1, 1)
    for i, t in enumerate(times):
        r, c = divmod(i, cols)
        fr = shots[t].resize((tw, th), Image.Resampling.LANCZOS)
        x = pad + c * (tw + pad)
        y = top + r * (th + pad)
        sheet.paste(fr, (x, y))
        lab = text_sprite(f't = {t:.2f}s', 20, WHITE, stroke=3)
        paste(sheet, lab, x + tw / 2, y + th + 8, 1, 1)
    rgb = sheet.convert('RGB')
    rgb.save(path, quality=92)
    return path


def build_audio(mod):
    """TTS + BGM + SFX before any video render. Returns timings and mix path."""
    import numpy as np, soundfile as sf
    script = (HERE / 'script.md').read_text(encoding='utf-8')
    tts_dir = OUT / 'tts'
    timings = synthesize_script(script, tts_dir)
    voice, sr = sf.read(timings['voice'])
    if voice.ndim > 1:
        voice = voice.mean(1)
    plan_preview = mod.build_plan(timings)
    events = [(0.12, 'whoosh', -16)]
    for cap in plan_preview.get('captions') or []:
        if cap[2].startswith('Over 90%') or cap[2].startswith('Cables cut') or cap[2].startswith('One narrow'):
            events.append((float(cap[0]), 'popb', -22))
    events.append((float(plan_preview['cut_t']), 'stamp', -14))
    events.append((float((plan_preview.get('captions') or [[0]])[-1][0]), 'whooshL', -18))
    mix, minfo = mix_voice(voice.astype(float), events)
    mix, lufs = loudness_to(mix, -14.0)
    mix_path = write_mix(mix, OUT / 'mix.wav')
    timings['mix'] = str(mix_path)
    timings['lufs'] = lufs
    timings['mix_info'] = minfo
    (tts_dir / 'timings.json').write_text(__import__('json').dumps(timings, indent=2, ensure_ascii=False) + '\n')
    print('TTS total', round(timings['total'], 2), 'LUFS', lufs, 'bed', minfo, flush=True)
    return timings, mix_path


def main():
    OUT.mkdir(exist_ok=True)
    mod = load_scenes()
    timings, mix_path = build_audio(mod)
    plan = mod.build_plan(timings)
    keys, holds, elements, total = plan['cam_keys'], plan['holds'], plan['elements'], plan['total']
    times = still_times(total)
    merc = build_mercator()
    reacts = collect_reacts(elements)
    src = (HERE / 'scenes.py').read_text(encoding='utf-8')
    chk = check_episode(plan, src, timings)
    (OUT / 'ref_checklist.json').write_text(
        __import__('json').dumps(chk, indent=2, ensure_ascii=False) + '\n')
    print('ref checklist', 'OK' if chk['ok'] else 'FAIL', flush=True)
    for row in chk['rows']:
        print(f"  [{'OK' if row['ok'] else 'NO'}] {row['id']}: {row['note']}", flush=True)
    if not chk['ok']:
        raise SystemExit('reference-technique checklist failed; do not render')
    pre_render_captions(mod, plan, merc, keys, holds, reacts, elements, times)
    n = int(round(total * FPS))
    mp4 = OUT / 'red-sea-europe-asia-cables.mp4'
    cmd = [
        'ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
        '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20',
        str(mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    shots = {}
    want = set(times)
    t0 = time.time()
    for i in range(n):
        t = i / FPS
        lon, lat, hd, rot = pose_at(t, keys, holds, reacts)
        cam = Cam(lon, lat, hd, rot)
        rgb = crop_basemap(merc, cam)
        fr = rgb.convert('RGBA')
        _draw_stack(fr, cam, elements, t)
        frame = fr.convert('RGB')
        for w in list(want):
            if abs(t - w) < 0.5 / FPS and w not in shots:
                shots[w] = frame.copy()
        proc.stdin.write(np.asarray(frame).tobytes())
        if i % 60 == 0 or i == n - 1:
            elapsed = time.time() - t0
            rate = (i + 1) / max(elapsed, 1e-3)
            eta = (n - i - 1) / max(rate, 1e-3)
            print(f'frame {i+1}/{n} t={t:.2f}s rate={rate:.2f} fps eta={eta:.0f}s', flush=True)
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f'ffmpeg failed rc={rc}')
    silent = OUT / '_silent.mp4'
    if mp4.exists():
        mp4.rename(silent)
    mux(silent, mix_path, mp4)
    silent.unlink(missing_ok=True)
    print('muxed AAC from', mix_path, flush=True)

    # fill any missing stills by a dedicated draw
    for w in times:
        if w not in shots:
            lon, lat, hd, rot = pose_at(min(w, total - 1e-3), keys, holds, reacts)
            cam = Cam(lon, lat, hd, rot)
            rgb = crop_basemap(merc, cam)
            fr = rgb.convert('RGBA')
            _draw_stack(fr, cam, elements, min(w, total - 1e-3))
            shots[w] = fr.convert('RGB')
        dest = OUT / f'still_t{w:.2f}.jpg'
        shots[w].save(dest, quality=92)
        print('wrote', dest)

    sheet = contact_sheet(shots, OUT / 'contact_sheet.jpg', times)
    print('wrote', sheet)
    print(f'wrote {mp4} ({n} frames, {total:.1f}s @ {FPS}fps)')
    meta = {
        'mp4': str(mp4),
        'total': total,
        'fps': FPS,
        'frames': n,
        'stills': [str(OUT / f'still_t{w:.2f}.jpg') for w in STILL_TIMES],
        'contact_sheet': str(sheet),
        'caption_sheet': str(OUT / 'caption_sheet.jpg'),
        'caption_review': str(OUT / 'caption_review.json'),
        'still_times': times,
        'elapsed_s': round(time.time() - t0, 1),
    }
    (OUT / 'render_meta.json').write_text(json.dumps(meta, indent=2) + '\n')


if __name__ == '__main__':
    main()
