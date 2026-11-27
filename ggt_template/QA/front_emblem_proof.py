#!/usr/bin/env python3
"""Proof sheet: `FrontLine.emblem` actually changes the frame (QC FRONT_EMBLEM).

Renders one static front and one steamrolling front per emblem with the real
module (no copies, no fake frames) and writes
`QA/front_emblem_proof.jpg` + `QA/front_emblem_proof.json`.

    python3 QA/front_emblem_proof.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PIL import Image, ImageDraw                                    # noqa: E402

from modules import boundary as B                                   # noqa: E402
from modules.core import Cam                                        # noqa: E402
from modules.demo_render import _draw_stack                          # noqa: E402
from modules.qc import check_front_emblem                            # noqa: E402
from paths import montserrat                                         # noqa: E402

EMBLEMS = ('rising_sun', 'star', 'hammer_sickle', 'disc')
OUT_JPG = ROOT / 'QA' / 'front_emblem_proof.jpg'
OUT_JSON = ROOT / 'QA' / 'front_emblem_proof.json'
KEYS = [(0.0, 32.4, 29.1, 5.2), (10.0, 32.4, 29.4, 5.6)]
HOLDS = {0.0}


def frame(el, t=5.0):
    fr = Image.new('RGBA', (1080, 1920), (10, 40, 55, 255))
    _draw_stack(fr, Cam(32.4, 29.2, 5.2), [el], t)
    return fr.convert('RGB')


def main() -> int:
    font = montserrat('bold')
    from PIL import ImageFont
    fb = ImageFont.truetype(font, 26)
    fs = ImageFont.truetype(font, 20)
    rows = []
    tile_w, tile_h = 300, 520
    sheet = Image.new('RGB', (60 + len(EMBLEMS) * (tile_w + 18), 110 + 2 * (tile_h + 40)),
                      (14, 17, 22))
    d = ImageDraw.Draw(sheet)
    d.text((24, 20), 'FrontLine.emblem — drawn by modules/boundary.py (static / advancing)',
           font=fb, fill=(238, 242, 248))
    d.text((24, 54), 'before the fix every front painted the Japan rising sun: emblem was '
                     'accepted and ignored (REFERENCE_COVERAGE S09)',
           font=fs, fill=(150, 162, 180))
    for col, em in enumerate(EMBLEMS):
        for row, steam in enumerate((False, True)):
            if steam:
                el = B.FrontSteamroll(B.egypt_front_path(), a=0, b=10, t0=1.0, t1=6.0,
                                      emblem=em)
            else:
                el = B.FrontLine(B.egypt_front_path(), a=0, b=10, emblem=em)
            img = frame(el)
            qc = check_front_emblem(KEYS, HOLDS, [el], 10.0)
            rows.append(dict(emblem=em, steamroll=steam, qc=qc))
            crop = img.crop((330, 250, 690, 880)).resize((tile_w, tile_h), Image.LANCZOS)
            x = 24 + col * (tile_w + 18)
            y = 100 + row * (tile_h + 40)
            sheet.paste(crop, (x, y))
            d.text((x, y + tile_h + 4),
                   f"{em} · {'advancing' if steam else 'static'}", font=fs,
                   fill=(226, 232, 240))
    strip = sheet.crop((0, 100, sheet.width, 100 + 2 * (tile_h + 40)))
    strip.save(OUT_JPG, quality=92)
    OUT_JSON.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + '\n',
                        encoding='utf-8')
    bad = [r for r in rows if any(not str(f).startswith(('INFO', 'WARN'))
                                  for f in r['qc'])]
    print(f'{OUT_JPG.name}: {len(rows)} renders, {len(bad)} blocking findings')
    for r in rows:
        print(' ', r['emblem'], 'advancing' if r['steamroll'] else 'static', r['qc'])
    return 0 if not bad else 1


if __name__ == '__main__':
    raise SystemExit(main())
