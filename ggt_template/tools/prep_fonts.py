#!/usr/bin/env python3
"""Instance the SIL OFL display faces into static TTFs the renderer pins.

`assets/fonts/src/*-VF.ttf` are the untouched variable fonts fetched from the
Google Fonts repository (see `assets/fonts/LICENSES.md` for URL + licence +
sha256). PIL can load a variable font, but a story render must not depend on the
default instance the loader happens to pick, so every weight the factory uses is
instanced once here and written to `assets/fonts/`.

    python3 tools/prep_fonts.py            # build missing instances
    python3 tools/prep_fonts.py --check    # verify files, hashes, index.json
    python3 tools/prep_fonts.py --force     # rebuild everything

Output: `assets/fonts/<Family>-<Weight>.ttf` + `assets/fonts/index.json`
(name -> file, sha256, source VF, axes, licence).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / 'assets' / 'fonts'
SRC = FONTS / 'src'

# (out_name, source VF, axes, family, style, licence file, note)
INSTANCES = [
    ('PlayfairDisplay-Black.ttf', 'PlayfairDisplay-VF.ttf', {'wght': 900},
     'Playfair Display', 'Black', 'OFL-PlayfairDisplay.txt',
     'didone-style high-contrast serif — the GeoGlobeTales wordmark face'),
    ('PlayfairDisplay-Bold.ttf', 'PlayfairDisplay-VF.ttf', {'wght': 700},
     'Playfair Display', 'Bold', 'OFL-PlayfairDisplay.txt', 'serif map label'),
    ('PlayfairDisplay-Italic-Black.ttf', 'PlayfairDisplay-Italic-VF.ttf', {'wght': 900},
     'Playfair Display Italic', 'Black', 'OFL-PlayfairDisplay.txt', 'slanted wordmark option'),
    ('Cinzel-Bold.ttf', 'Cinzel-VF.ttf', {'wght': 700},
     'Cinzel', 'Bold', 'OFL-Cinzel.txt', 'roman-capital serif for country names'),
    ('CormorantGaramond-SemiBold.ttf', 'CormorantGaramond-VF.ttf', {'wght': 600},
     'Cormorant Garamond', 'SemiBold', 'OFL-CormorantGaramond.txt',
     'small-caps historical-map label'),
    ('NotoSerif-Bold.ttf', 'NotoSerif-VF.ttf', {'wdth': 100, 'wght': 700},
     'Noto Serif', 'Bold', 'OFL-NotoSerif.txt',
     'wide-coverage serif fallback (Cyrillic/Greek/Korean punctuation)'),
    ('Caveat-Bold.ttf', 'Caveat-VF.ttf', {'wght': 700},
     'Caveat', 'Bold', 'OFL-Caveat.txt', 'handwriting script (marker annotations)'),
    # v2core display/caption faces (gv2._FACES); were absolute /workspace/research/fonts paths
    ('Montserrat-Black.ttf', 'Montserrat-VF.ttf', {'wght': 900},
     'Montserrat', 'Black', 'OFL-Montserrat.txt', 'v2 caption / display sans'),
    ('Montserrat-Bold.ttf', 'Montserrat-VF.ttf', {'wght': 700},
     'Montserrat', 'Bold', 'OFL-Montserrat.txt', 'v2 label sans'),
    ('Montserrat-SemiBold.ttf', 'Montserrat-VF.ttf', {'wght': 600},
     'Montserrat', 'SemiBold', 'OFL-Montserrat.txt', 'v2 two-tier text'),
    ('Montserrat-Medium.ttf', 'Montserrat-VF.ttf', {'wght': 500},
     'Montserrat', 'Medium', 'OFL-Montserrat.txt', 'v2 small text'),
    ('ArchivoBlack-Regular.ttf', 'ArchivoBlack-Regular.ttf', None,
     'Archivo Black', 'Regular', 'OFL-ArchivoBlack.txt', 'static source, copied as-is'),
]

SOURCE_URLS = {
    'PlayfairDisplay-VF.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf',
    'PlayfairDisplay-Italic-VF.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf',
    'Cinzel-VF.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/cinzel/Cinzel%5Bwght%5D.ttf',
    'CormorantGaramond-VF.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/cormorantgaramond/CormorantGaramond%5Bwght%5D.ttf',
    'NotoSerif-VF.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/notoserif/NotoSerif%5Bwdth,wght%5D.ttf',
    'Caveat-VF.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/caveat/Caveat%5Bwght%5D.ttf',
    'Montserrat-VF.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf',
    'ArchivoBlack-Regular.ttf': 'https://raw.githubusercontent.com/google/fonts/main/ofl/archivoblack/ArchivoBlack-Regular.ttf',
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def build(force=False):
    from fontTools.ttLib import TTFont
    from fontTools.varLib.instancer import instantiateVariableFont
    made = []
    for out, src, axes, _fam, _sty, _lic, _note in INSTANCES:
        src_p = SRC / src
        out_p = FONTS / out
        if out_p.is_file() and not force:
            continue
        if not src_p.is_file():
            raise SystemExit(f'missing source font {src_p}')
        if axes is None:                    # already static: copy
            import shutil
            shutil.copyfile(src_p, out_p)
            made.append(out)
            continue
        f = TTFont(str(src_p))
        inst = instantiateVariableFont(f, axes, inplace=False, updateFontNames=False)
        inst.save(str(out_p))
        made.append(out)
    return made


def write_index():
    rows = []
    for out, src, axes, fam, sty, lic, note in INSTANCES:
        out_p = FONTS / out
        if not out_p.is_file():
            continue
        rows.append(dict(
            file=out, family=fam, style=sty, axes=axes,
            source_file=src, source_url=SOURCE_URLS[src],
            license='SIL Open Font License 1.1',
            license_file=f'licenses/{lic}',
            license_url='https://openfontlicense.org',
            attribution='none required for rendered text in video',
            commercial_ok=True,
            sha256=sha256(out_p),
            bytes=out_p.stat().st_size,
            note=note,
        ))
    doc = dict(
        about=('Static instances of the variable fonts in assets/fonts/src/, built by '
               'tools/prep_fonts.py. All SIL OFL 1.1: free for commercial video use, '
               'no attribution required, do not resell the font files themselves.'),
        built=rows,
    )
    (FONTS / 'index.json').write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    return rows


def check():
    rows = json.loads((FONTS / 'index.json').read_text())['built'] if (FONTS / 'index.json').is_file() else []
    bad = []
    for r in rows:
        p = FONTS / r['file']
        if not p.is_file():
            bad.append(f"missing {r['file']}")
        elif sha256(p) != r['sha256']:
            bad.append(f"sha256 drift {r['file']}")
    have = {r['file'] for r in rows}
    for out, *_ in INSTANCES:
        if out not in have:
            bad.append(f'not in index {out}')
    print(json.dumps({'fonts': len(rows), 'problems': bad}, indent=1))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    if a.check:
        sys.exit(check())
    made = build(force=a.force)
    rows = write_index()
    print(f"built {len(made)} font(s); index has {len(rows)}")
    for r in rows:
        print(f"  {r['file']:36s} {r['bytes']:>9,d}  {r['sha256'][:16]}")


if __name__ == '__main__':
    main()
