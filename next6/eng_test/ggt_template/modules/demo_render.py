"""Standalone 8–12s module demos + contact sheet. Low CPU priority."""
from __future__ import annotations
import os, sys, math, json, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np

# nice as early as possible
try:
    os.nice(15)
except Exception:
    pass

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'modules'))

from modules.core import (W, H, Cam, interpolate_cam, apply_hold_drift, plan_glides,
                          build_mercator, crop_basemap, text_sprite, paste, WHITE, INK)
from modules import (network_from_data, flow_from_data, heatmap_from_ne_egypt,
                     timeline_from_events, compile_story, HANDLERS)
from modules.flow import FlowRoutes, from_eia_data
from modules.core import load_json

FPS = 12
TOTAL = 10.0
OUT = HERE / 'samples'
SHEET = HERE / 'MODULES_sheet.jpg'


def _title(fr, text, y=1860):
    lab = text_sprite(text, 28, WHITE, stroke=5)
    paste(fr, lab, W/2, y, 0.9, 1.0)


def render_clip(name, keys, holds, elements, total=TOTAL, fps=FPS, title=''):
    OUT.mkdir(exist_ok=True)
    merc = build_mercator()
    n = int(round(total*fps))
    mp4 = OUT / f'{name}.mp4'
    cmd = [
        'ffmpeg','-hide_banner','-loglevel','error','-y',
        '-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(fps),
        '-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','20',
        str(mp4)
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    # keyframe times for the sheet: 1.5, 4.0, 6.8, 9.2
    shots = {}
    want = [1.5, 4.0, 6.8, 9.2]
    for i in range(n):
        t = i/fps
        lon,lat,hd = interpolate_cam(keys, t, holds)
        lon,lat,hd,rot = apply_hold_drift(lon, lat, hd, t, keys, holds)
        cam = Cam(lon, lat, hd, rot)
        rgb = crop_basemap(merc, cam)
        fr = rgb.convert('RGBA')
        for e in elements:
            fn = HANDLERS.get(e.get('kind'))
            if fn:
                fn(fr, cam, e, t)
        if title:
            _title(fr, title)
        proc.stdin.write(np.asarray(fr.convert('RGB')).tobytes())
        for w in want:
            if abs(t-w) < 0.5/fps and w not in shots:
                shots[w] = fr.convert('RGB')
    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f'ffmpeg failed for {name} rc={rc}')
    # guarantee 4 shots
    for w in want:
        if w not in shots:
            # nearest already captured? skip
            pass
    print(f'wrote {mp4} ({n} frames, {total:.1f}s @ {fps}fps) shots={sorted(shots)}')
    return mp4, shots


def demo_network():
    keys, holds = plan_glides([
        (1.0, 18.0, 24.0, 105),
        (6.2, 30.0, 29.0, 48),
    ], TOTAL)
    el = []
    network_from_data(0.15, TOTAL, cut_id='alexandria', cut_t=6.6, host=el)
    return render_clip('sample_network', keys, holds, el, title='NETWORK  ·  landing-city corridors')


def demo_flow():
    keys, holds = plan_glides([
        (1.0, 56.5, 25.5, 42),
        (4.4, 42.0, 16.0, 72),
        (7.2, 28.0, -8.0, 100),
    ], TOTAL)
    el = []
    # 2024 EIA volumes: Suez 4.8 vs Cape 9.3, Hormuz 20.7
    flow_from_data(0.2, TOTAL, year=2024, highlight='hormuz',
                   route_ids=['gulf_to_suez','gulf_to_cape'], host=el)
    return render_clip('sample_flow', keys, holds, el, title='FLOW  ·  EIA 2024 million b/d')


def demo_heatmap():
    keys, holds = plan_glides([
        (1.0, 31.2, 27.5, 22),
        (6.5, 31.2, 29.6, 12),
    ], TOTAL)
    el = []
    heatmap_from_ne_egypt(0.15, TOTAL, host=el)
    return render_clip('sample_heatmap', keys, holds, el, title='HEATMAP  ·  Natural Earth POP_MAX')


def demo_timeline():
    # Story-compiled Suez vs Cape, with a year pill driving 2023→2024
    plan = compile_story('story_suez_cape.json')
    keys, holds = plan['cam_keys'], set(plan['holds'])
    # overlay a 2023→2024 year clock matching the beats
    el = []
    from modules.timeline import Timeline
    Timeline([
        {'t': 0.25, 'year': 2023, 'label': 'Red Sea primary'},
        {'t': 5.2, 'year': 2024, 'label': 'Cape reroute'},
    ], a=0.0, b=TOTAL, host=el)
    flow_from_data(0.2, 5.2, year=2023, highlight='suez_canal',
                   route_ids=['gulf_to_suez','gulf_to_cape'], host=el)
    flow_from_data(5.2, TOTAL, year=2024, highlight='cape_of_good_hope',
                   route_ids=['gulf_to_suez','gulf_to_cape'], host=el)
    print('story plan', json.dumps(plan['report'], default=str), 'errors', plan['errors'])
    return render_clip('sample_timeline', keys, holds, el, title='TIMELINE + STORY  ·  2023→2024 EIA')


def contact_sheet(all_shots):
    """4 rows (modules) × 4 timestamp columns."""
    order = ['sample_network','sample_flow','sample_heatmap','sample_timeline']
    labels = ['NETWORK','FLOW','HEATMAP','TIMELINE']
    times = [1.5, 4.0, 6.8, 9.2]
    tw, th = 320, 569
    pad, top = 12, 64
    sheet = Image.new('RGB', (pad + 4*(tw+pad), top + 4*(th+pad) + 20), (12,14,18))
    d = ImageDraw.Draw(sheet)
    title = text_sprite('GGT factory modules   ·   10s demos', 36, WHITE, stroke=4)
    paste(sheet.convert('RGBA'), title, sheet.width/2, 32, 1, 1)  # can't paste on RGB this way
    # redo as RGBA
    sheet = Image.new('RGBA', sheet.size, (12,14,18,255))
    paste(sheet, title, sheet.width/2, 32, 1, 1)
    for c, t in enumerate(times):
        lab = text_sprite(f't = {t:.1f}s', 22, WHITE, stroke=3)
        paste(sheet, lab, pad + c*(tw+pad) + tw/2, 58, 1, 1)
    for r, (name, lab) in enumerate(zip(order, labels)):
        shots = all_shots.get(name) or {}
        for c, t in enumerate(times):
            im = shots.get(t)
            x = pad + c*(tw+pad)
            y = top + r*(th+pad)
            if im is None:
                continue
            thumb = im.resize((tw, th), Image.BILINEAR)
            sheet.paste(thumb.convert('RGBA'), (x, y))
        tag = text_sprite(lab, 24, WHITE, stroke=4)
        paste(sheet, tag, pad + 8 + tag.width/2, top + r*(th+pad) + 22, 1, 1)
    out = sheet.convert('RGB')
    out.save(SHEET, quality=92)
    print('wrote', SHEET, out.size)
    return SHEET


def main():
    shots = {}
    for fn, key in (
        (demo_network, 'sample_network'),
        (demo_flow, 'sample_flow'),
        (demo_heatmap, 'sample_heatmap'),
        (demo_timeline, 'sample_timeline'),
    ):
        _mp4, sh = fn()
        shots[key] = sh
    contact_sheet(shots)


if __name__ == '__main__':
    main()
