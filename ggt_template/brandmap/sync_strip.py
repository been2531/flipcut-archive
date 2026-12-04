#!/usr/bin/env python3
"""Frame-level proof that each logo pops ON its voice: 8 brands x 4 frames.

    python3 brandmap/sync_strip.py brandmap/spec/japan_brands.json \
            /workspace/downloads/brandmap_jp.mp4 /workspace/downloads/brandmap_jp_sync_strip.jpg

For every beat it pulls four frames out of the DELIVERED mp4 — 3 frames before
`t_on`, the `t_on` frame itself, +0.2 s and +0.6 s — and crops each around the
mark's solved screen box (build.qc's own `BM.deck`), so the crop shows the land
filling and the logo arriving. The audio row under each brand is the take's
measured start/end from the spec, i.e. the same numbers the mix used.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / 'modules'))

_s = importlib.util.spec_from_file_location('bmbuild', HERE / 'build.py')
bm = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bm)

from modules import brandmap as BM           # noqa: E402
from modules.core import pose_at, Cam, font as _font   # noqa: E402


def main(argv):
    spec_path, mp4, out = argv[0], Path(argv[1]), Path(argv[2])
    spec = bm.load(spec_path)
    keys, holds = bm.camera(spec)
    els = bm.elements(spec, keys, holds)
    fps = int(spec.get('fps', 30))
    lead = float(spec.get('logo_lead', 0.22))
    regions = els[0]['regions']
    marks = {r['key']: r for r in regions}
    res = []
    for r in spec['regions']:
        t0 = float(r['t_on'])
        n0 = int(round(t0 * fps))
        frames = [n0 - 3, n0, n0 + 6, n0 + 18]
        lon, lat, hd, rot = pose_at(t0 + 0.6, keys, holds)
        cam = Cam(lon, lat, hd, rot)
        q = {x['key']: x for x in BM.deck(regions, cam, t0 + 0.6, lead,
                                          int(spec.get('logo_w', 205)), True)}[r['key']]
        cx, cy = q['x'], q['y']
        m = 300
        box = (max(0, int(cx - m)), max(0, int(cy - m)), min(1080, int(cx + m)),
               min(1920, int(cy + m)))
        res.append(dict(key=r['key'], frames=frames, box=box, t0=t0))

    work = Path('/workspace/work_brandmap_audio/jp_v2/strip')
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    for row, rr in enumerate(res):
        sel = '+'.join(f'eq(n\\,{n})' for n in rr['frames'])
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
                        '-i', str(mp4), '-vf', f"select='{sel}'", '-fps_mode', 'passthrough',
                        '-q:v', '2', str(work / f'r{row}_%02d.jpg')], check=True)

    cw, ch = 300, 300
    head, lab = 120, 96
    S = Image.new('RGB', (4 * cw + 20, head + len(res) * (ch + lab)), (12, 14, 18))
    d = ImageDraw.Draw(S)
    d.text((24, 20), 'Logo pop vs voice start — frames decoded from the delivered mp4',
           fill=(255, 255, 255), font=_font(27))
    d.text((24, 60), f'{spec["title"]}  ·  col 1 = t_on − 3 frames · col 2 = t_on · col 3 = +0.2 s · col 4 = +0.6 s',
           fill=(160, 170, 185), font=_font(18))
    durs = spec['narration']['measured']['durations']
    lines = spec['narration']['lines']
    beat = [i for i, l in enumerate(lines) if l['role'] == 'beat']
    for row, rr in enumerate(res):
        y0 = head + row * (ch + lab)
        d.text((16, y0 + 4), f"{rr['key'].upper()}  t_on {rr['t0']:.2f}s  ·  voice "
                             f"{lines[beat[row]]['t']:.2f}–{lines[beat[row]]['t'] + durs[beat[row]]:.2f}s",
               fill=(234, 179, 8), font=_font(21))
        for j in range(4):
            f = work / f'r{row}_{j + 1:02d}.jpg'
            if not f.is_file():
                continue
            im = Image.open(f).crop(rr['box']).resize((cw - 8, ch - 8), Image.LANCZOS)
            x = 16 + j * cw
            S.paste(im, (x, y0 + 34))
            d.text((x + 4, y0 + 34 + ch - 26), f'n={rr["frames"][j]}  {rr["frames"][j] / 30:.2f}s',
                   fill=(240, 240, 240), font=_font(16))
            d.rectangle([x - 1, y0 + 33, x + cw - 7, y0 + 33 + ch - 7], outline=(60, 66, 78))
    S.save(out, quality=90)
    print('strip', out)
    shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
