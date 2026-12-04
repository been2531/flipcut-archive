#!/usr/bin/env python3
"""Fetch brand logos for the BrandMap template (transparent PNG, high-res).

The BrandMap format paints a company's hometown region and drops its real logo on
it, so every mark must be the genuine company logo, transparent, and sharp at
1.5-2x the size it is drawn (the module draws them 180-320 px wide).

Source: Wikimedia Commons (file page + licence/attribution recorded per logo in
`assets/brandmap/logos/manifest.json`). Commons hosts most corporate marks as
{{PD-textlogo}} (simple geometric shapes / type: not copyrightable) or under a
trademark note; the manifest keeps the file page, the licence string Commons
reports, and the sha256 of the exact bytes used, so the episode side can cite
them the way ASSET_LICENSES.json does.

No SVG rasteriser is installed on the factory host, so the PNG is requested from
Commons' own thumbnail renderer (`iiurlwidth`) of the SVG — that is the same
renderer the file page uses, not a local approximation.

    python3 tools/fetch_brand_logos.py            # every brand in BRANDS
    python3 tools/fetch_brand_logos.py toyota mazda
"""
from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets' / 'brandmap' / 'logos'
UA = 'flipcut-ggt/1.0 (asset-prep; contact: been2531)'
THUMB_W = 1600
# Marks that are a filled field by design (SAP's blue square, BMW's roundel): the
# opaque-border test above exists to catch flattened JPG exports, not these, so
# they are allowed through and drawn as the solid chip the brand actually uses.
FILLED_MARKS = {'sap'}

# commons file title candidates, first that exists wins
BRANDS = {
    'toyota': ['File:Toyota carlogo.svg', 'File:Toyota Logo.svg'],
    'lexus': ['File:Lexus logo.svg', 'File:Lexus car logo.svg'],
    'honda': ['File:Honda.svg', 'File:Honda logo.svg'],
    'nissan': ['File:Nissan 2020 logo.svg', 'File:Nissan logo.svg'],
    'mazda': ['File:Mazda Logo.svg', 'File:Mazda logo.svg', 'File:Mazda logo 2015.svg'],
    'suzuki': ['File:Suzuki logo.svg', 'File:Suzuki Motor logo.svg'],
    'subaru': ['File:Subaru logo.svg', 'File:Subaru Logo.svg'],
    'daihatsu': ['File:Daihatsu logo.svg', 'File:Daihatsu Logo.svg'],
    'mitsubishi': ['File:Mitsubishi motors logo.svg', 'File:Mitsubishi Motors logo.svg'],
    'nintendo': ['File:Nintendo logo.svg', 'File:Nintendo Logo.svg'],
    'sony': ['File:Sony logo.svg'],
    'panasonic': ['File:Panasonic logo (2023).svg', 'File:Panasonic logo.svg'],
    'bridgestone': ['File:Bridgestone logo.svg'],
    'shimano': ['File:Shimano logo.svg'],
    'toto': ['File:TOTO logo.svg', 'File:Toto logo.svg'],
    'kawasaki': ['File:Kawasaki logo.svg', 'File:Kawasaki Heavy Industries logo.svg'],
    'kyocera': ['File:Kyocera logo.svg'],
    # Germany (ep 2) — the mark people know, not the group wordmark where the two
    # differ: Beiersdorf ships NIVEA, its consumer brand.
    'volkswagen': ['File:Volkswagen logo 2019.svg', 'File:Volkswagen Logo.svg'],
    'nivea': ['File:NIVEA logo 2021.svg', 'File:Nivea logo.svg'],
    'thyssenkrupp': ['File:Thyssenkrupp AG Logo 2015.svg'],
    'basf': ['File:BASF-Logo.svg'],
    'sap': ['File:SAP 2011 logo.svg', 'File:SAP Logo 2014.svg', 'File:SAP logo.svg'],
    'mercedes': ['File:Mercedes-Benz Logo 2010.svg', 'File:Mercedes-Benz (2025).svg'],
    'adidas': ['File:Adidas Logo.svg', 'File:Adidas 2022 logo.svg'],
    'bmw': ['File:BMW.svg'],
    # United States (ep 3)
    'microsoft': ['File:Microsoft logo (2012).svg'],
    'apple': ['File:Apple logo black.svg'],
    'exxonmobil': ['File:ExxonMobil Logo.svg'],
    'walmart': ['File:Walmart logo (2025).svg', 'File:Walmart logo (2008).svg'],
    'ford': ['File:Ford Motor Company Logo.svg', 'File:Ford-Logo-Vector.svg'],
    'pg': ['File:Procter & Gamble logo.svg'],
    'cocacola': ['File:Coca-Cola logo.svg', 'File:The Coca-Cola Company (2020).svg'],
    'ibm': ['File:IBM logo.svg', 'File:IBM Logo.svg'],
}


def api(params):
    url = 'https://commons.wikimedia.org/w/api.php?' + urllib.parse.urlencode(dict(
        action='query', format='json', prop='imageinfo',
        iiprop='url|size|mime|extmetadata', iiurlwidth=THUMB_W, **params))
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.load(r)


def info(title):
    doc = api(dict(titles=title))
    pages = doc.get('query', {}).get('pages', {})
    for _, p in pages.items():
        if 'missing' in p or not p.get('imageinfo'):
            return None
        ii = p['imageinfo'][0]
        em = ii.get('extmetadata') or {}
        return dict(title=p['title'], page=ii['descriptionurl'],
                    thumb=ii.get('thumburl') or ii['url'],
                    licence=(em.get('LicenseShortName') or {}).get('value', ''),
                    artist=(em.get('Artist') or {}).get('value', ''))
    return None


def fetch(url, dest: Path):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=90) as r:
        dest.write_bytes(r.read())


def prep(src: Path, dest: Path, filled=False):
    """Trim the transparent margin and report the real ink coverage.

    A logo that arrives with a WHITE rectangle (a flattened JPG export) would
    break the format — the map would show a box. The check here is the one the
    sheet is judged by: alpha must exist and the corner pixels must be clear.
    """
    im = Image.open(src).convert('RGBA')
    a = np.asarray(im.getchannel('A'))
    # A flattened export (white/coloured rectangle behind the mark) shows up as
    # an opaque outer border; a real logo only touches the edge where a glyph
    # is cut off (the Mazda wordmark runs into all four edges).
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    if not filled and float((border > 200).mean()) > 0.5:
        return None, f'opaque border {(border > 200).mean() * 100:.0f}% (flattened background)'
    bbox = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bbox:
        return None, 'empty'
    im = im.crop(bbox)
    im.save(dest)
    ink = float((np.asarray(im.getchannel('A')) > 40).mean())
    return im, f'{im.width}x{im.height}, ink {ink * 100:.1f}%'


def main(argv):
    OUT.mkdir(parents=True, exist_ok=True)
    want = argv[1:] or list(BRANDS)
    man_p = OUT / 'manifest.json'
    man = json.loads(man_p.read_text()) if man_p.is_file() else {'logos': []}
    have = {e['key']: e for e in man['logos']}
    for key in want:
        got = None
        for title in BRANDS.get(key, []):
            time.sleep(3.0)                      # Commons API: 429 on bursts
            try:
                got = info(title)
            except Exception as e:                                   # noqa: BLE001
                print(f'{key}: api error on {title}: {e}')
                got = None
            if got:
                break
        if not got:
            print(f'{key}: NO COMMONS FILE among {BRANDS.get(key)}')
            continue
        tmp = OUT / f'_{key}.src'
        try:
            fetch(got['thumb'], tmp)
        except Exception as e:                                       # noqa: BLE001
            print(f'{key}: download failed {e}')
            continue
        dest = OUT / f'{key}.png'
        im, note = prep(tmp, dest, filled=key in FILLED_MARKS)
        tmp.unlink(missing_ok=True)
        if im is None:
            print(f'{key}: REJECTED ({note})')
            continue
        have[key] = dict(key=key, file=str(dest.relative_to(ROOT)), title=got['title'],
                         page=got['page'], licence=got['licence'], artist=got['artist'],
                         px=[im.width, im.height], note=note,
                         sha256=hashlib.sha256(dest.read_bytes()).hexdigest()[:16])
        print(f'{key}: ok {note}  {got["title"]}  [{got["licence"]}]')
    man['logos'] = [have[k] for k in sorted(have)]
    man['source'] = ('Wikimedia Commons file pages; raster = Commons SVG thumbnail '
                     'renderer (iiurlwidth)')
    man_p.write_text(json.dumps(man, indent=2, ensure_ascii=False) + '\n')
    print(f'manifest -> {man_p.relative_to(ROOT)}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
