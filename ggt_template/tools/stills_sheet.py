#!/usr/bin/env python3
"""Contact sheet for `make_episode.py --stills-only` (beat name + time + shot).

    python3 tools/stills_sheet.py episodes/incheon_1950 --out /workspace/downloads/incheon_pipeline_stills_sheet.png

Reads `<episode>/out/stills_report.json` (written by --stills-only) so the sheet
always matches the run that produced the PNGs: beat id, clock, and the caption
line under each frame. No AI, no network.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TW = 360                      # thumb width
PAD, TOP, LAB = 18, 96, 44


def _font(size, bold=True):
    tries = [
        '/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-Bold.ttf',
        '/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-SemiBold.ttf',
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    ]
    for t in tries:
        if Path(t).is_file():
            try:
                return ImageFont.truetype(t, size)
            except Exception:                                    # noqa: BLE001
                pass
    return ImageFont.load_default()


def _plates(rep):
    """Plate names the QC run reported serving this episode's beats."""
    for f in (rep.get('qc') or {}).get('findings') or []:
        if 'BASEMAP_RES' in f and 'plates ' in f:
            return f.split('plates ', 1)[1].split(')', 1)[0]
    return 'see BASEMAP_RES'


def beat_for(beats, t):
    for b in beats:
        if float(b['t0']) - 1e-6 <= t <= float(b['t1']) + 1e-6:
            return b
    return beats[-1] if beats else {}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('episode')
    ap.add_argument('--out', default=None)
    ap.add_argument('--cols', type=int, default=4)
    ap.add_argument('--title', default=None)
    a = ap.parse_args(argv)
    ep = Path(a.episode)
    if not ep.is_absolute():
        ep = ROOT / ep
    rep = json.loads((ep / 'out' / 'stills_report.json').read_text(encoding='utf-8'))
    shots = []
    for t, path in sorted(rep.get('stills', {}).items(), key=lambda kv: float(kv[0])):
        if not path or not Path(path).is_file():
            continue
        b = beat_for(rep.get('beats') or [], float(t))
        shots.append((float(t), Path(path), b))
    if not shots:
        raise SystemExit('no stills in the report')
    th = int(round(TW * 1920 / 1080))
    cols = max(1, min(a.cols, len(shots)))
    rows = (len(shots) + cols - 1) // cols
    W = PAD + cols * (TW + PAD)
    H = TOP + rows * (th + LAB + PAD) + PAD
    sheet = Image.new('RGB', (W, H), (14, 17, 22))
    d = ImageDraw.Draw(sheet)
    title = a.title or f"{rep.get('title') or ep.name}  ·  {rep.get('total')}s  ·  {len(shots)} stills"
    d.text((PAD, 26), title, font=_font(30), fill=(238, 242, 248))
    sub = (f"plates: {_plates(rep)}   ·   ok={rep.get('ok')}  "
           f"blocking={rep['qc']['n_block']}   ·   {rep.get('title_ko') or ''}")
    d.text((PAD, 62), sub, font=_font(18), fill=(150, 162, 180))
    fb, fs = _font(20), _font(15)
    for i, (t, path, b) in enumerate(shots):
        r, c = divmod(i, cols)
        x = PAD + c * (TW + PAD)
        y = TOP + r * (th + LAB + PAD)
        im = Image.open(path).convert('RGB').resize((TW, th), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rectangle([x, y, x + TW - 1, y + th - 1], outline=(52, 58, 70))
        d.text((x + 2, y + th + 4), f"{t:05.2f}s  {b.get('id') or ''}", font=fb,
               fill=(232, 236, 244))
        cap = (b.get('caption') or b.get('line') or '')
        d.text((x + 2, y + th + 26), cap[:46], font=fs, fill=(150, 162, 180))
    out = Path(a.out) if a.out else Path('/workspace/downloads') / f'{ep.name}_pipeline_stills_sheet.png'
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f'{out}  {sheet.size[0]}×{sheet.size[1]}  {len(shots)} stills')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
