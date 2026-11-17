#!/usr/bin/env python3
"""REFERENCE | BEFORE | AFTER comparison sheet for a module-level fix.

    python3 tools/compare_sheet.py --out /workspace/downloads/sheet.png \
        --rows /tmp/rows.json

`rows.json` is a list of

    {"label": "blueprint 10m mask",
     "note": "islands the story is about were missing at 50 m",
     "ref": "QA/refs/ggt_brazil_cape_t25.jpg",      # optional
     "before": "/workspace/downloads/_dbg/still_58.90.png",
     "after":  "episodes/diomede_gap/out/stills/still_58.90.png"}

Paths may be absolute or relative to the repo root. The sheet keeps each frame
at a fixed thumbnail width, prints the row label + note, and marks the column
under each image (REF / BEFORE / AFTER / AFTER 2) so a reviewer can see what
changed without opening the files.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
TW = 300                      # thumbnail width
PAD, LABEL_H, HEAD = 16, 54, 64


def _font(size, bold=True):
    for p in ('assets/fonts/Montserrat-Bold.ttf', 'assets/fonts/Montserrat-SemiBold.ttf',
              '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        f = Path(p) if Path(p).is_absolute() else ROOT / p
        if f.is_file():
            try:
                return ImageFont.truetype(str(f), size)
            except Exception:                                   # noqa: BLE001
                pass
    return ImageFont.load_default()


def _load(p):
    if not p:
        return None
    p = Path(p)
    if not p.is_absolute():
        p = ROOT / p
    if not p.is_file():
        return None
    im = Image.open(p).convert('RGB')
    w = TW
    h = int(round(im.height * w / im.width))
    return im.resize((w, h), Image.LANCZOS)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--rows', required=True, help='JSON list of row dicts')
    ap.add_argument('--out', default='/workspace/downloads/module_quality_upgrade_sheet.png')
    ap.add_argument('--title', default='')
    a = ap.parse_args(argv)
    rows = json.loads(Path(a.rows).read_text(encoding='utf-8'))
    cols = ['ref', 'before', 'after', 'after2']
    heads = ['REFERENCE', 'BEFORE', 'AFTER', 'AFTER 2']
    imgs = [[_load(r.get(c)) for c in cols] for r in rows]
    heights = []
    for r, ims in zip(rows, imgs):
        h = max([im.height for im in ims if im] or [TW * 16 // 9])
        heights.append(h + 34)
    width = PAD + len(cols) * (TW + PAD)
    height = HEAD * 2 + PAD + sum(heights) + PAD
    sheet = Image.new('RGB', (width, height), (18, 20, 24))
    d = ImageDraw.Draw(sheet)
    title = a.title or 'module quality upgrade · REFERENCE vs BEFORE vs AFTER'
    d.text((PAD, 14), title, font=_font(26), fill=(246, 243, 236))
    d.text((PAD, 44), 'each row is the same beat, camera and time; only the module changed',
           font=_font(16), fill=(150, 156, 164))
    y = HEAD * 2
    for i, (r, ims) in enumerate(zip(rows, imgs)):
        d.text((PAD, y + 2), r.get('label', ''), font=_font(20), fill=(255, 232, 150))
        d.text((PAD + 4, y + 26), r.get('note', ''), font=_font(14), fill=(178, 184, 190))
        y += 34
        x = PAD
        for c, im, head in zip(cols, ims, heads):
            if im:
                sheet.paste(im, (x, y))
                d.rectangle([x, y, x + im.width - 1, y + im.height - 1],
                            outline=(48, 52, 60), width=1)
                d.text((x + 6, y + im.height + 4), head, font=_font(13),
                       fill=(150, 156, 164))
            x += TW + PAD
        y += heights[i]
    out = Path(a.out)
    sheet.save(out)
    print(f'{out}  {sheet.size[0]}×{sheet.size[1]}  {len(rows)} rows')


if __name__ == '__main__':
    main()
