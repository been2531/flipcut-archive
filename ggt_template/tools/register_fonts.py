#!/usr/bin/env python3
"""Register the 2026-11-15 type/flag additions in ASSET_LICENSES.json + .md.

The licence manifest is the gate's source of truth (`modules.qc.check_font_license`
blocks a render that uses a font no row covers). `assets/fonts/index.json` holds
the sha256 + OFL text of the new serif/script family; this script copies those
rows into the manifest (sha1, source URL, licence, attribution) and appends the
markdown section. Idempotent: a row whose `path` already exists is updated.

    python3 tools/register_fonts.py            # write
    python3 tools/register_fonts.py --check    # report only
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / 'ASSET_LICENSES.json'
MD = ROOT / 'ASSET_LICENSES.md'
FONT_INDEX = ROOT / 'assets' / 'fonts' / 'index.json'

# existing factory faces (already used by every render, never registered)
LEGACY = [
    ('/workspace/research/fonts/Montserrat-Regular.ttf', 'Montserrat', 'Regular', 'SIL Open Font License 1.1',
     'https://github.com/JulietaUla/Montserrat'),
    ('/workspace/research/fonts/Montserrat-Medium.ttf', 'Montserrat', 'Medium', 'SIL Open Font License 1.1',
     'https://github.com/JulietaUla/Montserrat'),
    ('/workspace/research/fonts/Montserrat-SemiBold.ttf', 'Montserrat', 'SemiBold', 'SIL Open Font License 1.1',
     'https://github.com/JulietaUla/Montserrat'),
    ('/workspace/research/fonts/Montserrat-Bold.ttf', 'Montserrat', 'Bold', 'SIL Open Font License 1.1',
     'https://github.com/JulietaUla/Montserrat'),
    ('/workspace/research/fonts/Montserrat-ExtraBold.ttf', 'Montserrat', 'ExtraBold', 'SIL Open Font License 1.1',
     'https://github.com/JulietaUla/Montserrat'),
    ('/workspace/research/fonts/Montserrat-Black.ttf', 'Montserrat', 'Black', 'SIL Open Font License 1.1',
     'https://github.com/JulietaUla/Montserrat'),
    ('/workspace/research/fonts/Roboto-Regular.ttf', 'Roboto', 'Regular', 'Apache License 2.0',
     'https://github.com/googlefonts/roboto'),
    ('/workspace/research/fonts/Roboto-Medium.ttf', 'Roboto', 'Medium', 'Apache License 2.0',
     'https://github.com/googlefonts/roboto'),
    ('/workspace/research/fonts/Roboto-Bold.ttf', 'Roboto', 'Bold', 'Apache License 2.0',
     'https://github.com/googlefonts/roboto'),
    ('/workspace/research/fonts/NotoSansKR-Regular.ttf', 'Noto Sans KR', 'Regular', 'SIL Open Font License 1.1',
     'https://github.com/notofonts/noto-cjk'),
    ('/workspace/research/fonts/ArchivoBlack-Regular.ttf', 'Archivo Black', 'Regular', 'SIL Open Font License 1.1',
     'https://github.com/Omnibus-Type/ArchivoBlack'),
]

FLAGS = [
    ('assets/flags/KR.png', 'Flag of South Korea', 'PD',
     'https://commons.wikimedia.org/wiki/File:Flag_of_South_Korea.svg',
     'National flag of the Republic of Korea — public domain (geometric flag design).'),
    ('assets/flags/KP.png', 'Flag of North Korea', 'PD',
     'https://commons.wikimedia.org/wiki/File:Flag_of_North_Korea.svg',
     'National flag of the DPRK — public domain per Wikimedia Commons.'),
]


def sha1(p: Path) -> str:
    h = hashlib.sha1()
    with p.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def font_rows():
    rows = []
    idx = json.loads(FONT_INDEX.read_text())['built'] if FONT_INDEX.is_file() else []
    for r in idx:
        p = ROOT / 'assets' / 'fonts' / r['file']
        rows.append(dict(
            id=f"font_{Path(r['file']).stem.lower().replace('-', '_')}",
            path=str(p), kind='font',
            source_url=r['source_url'],
            license=r['license'] + f" ({r['license_url']})",
            attribution=r['attribution'],
            credit_required=False, commercial_ok=True,
            sha1=sha1(p),
            notes=(f"{r['family']} {r['style']} — static instance built by "
                   f"tools/prep_fonts.py from {r['source_file']} (axes {r['axes']}); "
                   f"licence text assets/fonts/{r['license_file']}. {r['note']}"),
        ))
    for path, fam, sty, lic, url in LEGACY:
        p = Path(path)
        if not p.is_file():
            continue
        rows.append(dict(
            id=f"font_{fam.lower().replace(' ', '_')}_{sty.lower()}",
            path=path, kind='font', source_url=url, license=lic,
            attribution='none required for rendered text in video',
            credit_required=False, commercial_ok=True,
            sha1=sha1(p),
            notes=f'{fam} {sty} — factory display/caption/timeline face on this host '
                  f'(/workspace/research/fonts).'),
        )
    for path, name, lic, url, note in FLAGS:
        p = ROOT / path
        if not p.is_file():
            continue
        rows.append(dict(id=f"flag_{Path(path).stem.lower()}", path=path, kind='flag',
                         source_url=url, license=lic, attribution='Wikimedia Commons, public domain',
                         credit_required=False, commercial_ok=True, sha1=sha1(p), notes=note))
    return rows


MD_SECTION = """
## Type & flag additions (2026-11-15) — serif/script family, KR/KP flags

The 2026-11-12 GeoGlobeTales hook (`X4xOSvcREyI`) is an oversized **serif** country
wordmark; the factory only carried sans faces (Archivo Black, Montserrat, Roboto,
Noto Sans KR). Seven static instances were built from the Google Fonts
repositories (SIL OFL 1.1) by `tools/prep_fonts.py` and are pinned in
`assets/fonts/index.json` (sha256, source URL, axes, licence text path).

| file | family | use |
|---|---|---|
| `PlayfairDisplay-Black.ttf` | Playfair Display Black | the wordmark face (didone-style high-contrast serif) |
| `PlayfairDisplay-Bold.ttf` | Playfair Display Bold | serif map labels |
| `PlayfairDisplay-Italic-Black.ttf` | Playfair Display Italic Black | slanted wordmark |
| `Cinzel-Bold.ttf` | Cinzel Bold | roman-capital country names |
| `CormorantGaramond-SemiBold.ttf` | Cormorant Garamond SemiBold | small-caps historical labels |
| `NotoSerif-Bold.ttf` | Noto Serif Bold | wide-coverage serif fallback |
| `Caveat-Bold.ttf` | Caveat Bold | handwriting / marker annotations |

OFL 1.1: commercial video use allowed, no attribution required for rendered text,
the font files themselves may not be resold. Full licence text per family is in
`assets/fonts/licenses/`. Raw variable fonts are kept in `assets/fonts/src/`
(not used at render time).

`assets/flags/KR.png` and `assets/flags/KP.png` — national flags of the Republic
of Korea and the DPRK from Wikimedia Commons (public domain), added so a Korean
episode can show the small flag card beside the filled country (UK t≈16 grammar).
`modules/qc.check_font_license` blocks a render that names a font file the
manifest does not cover.
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    doc = json.loads(MANIFEST.read_text())
    files = doc.get('files') or []
    have = {str(r.get('path')): i for i, r in enumerate(files)}
    rows = font_rows()
    added, updated = [], []
    for r in rows:
        if r['path'] in have:
            files[have[r['path']]] = r
            updated.append(r['id'])
        else:
            files.append(r)
            have[r['path']] = len(files) - 1
            added.append(r['id'])
    print(json.dumps({'added': added, 'updated': len(updated),
                      'fonts': sum(1 for r in rows if r['kind'] == 'font'),
                      'flags': sum(1 for r in rows if r['kind'] == 'flag')}, indent=1))
    if a.check:
        return 0
    doc['files'] = files
    doc['updated'] = '2026-11-15T10:30:00+09:00'
    MANIFEST.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + '\n')
    md = MD.read_text()
    if 'Type & flag additions (2026-11-15)' not in md:
        MD.write_text(md.rstrip() + '\n' + MD_SECTION)
    return 0


if __name__ == '__main__':
    sys.exit(main())
