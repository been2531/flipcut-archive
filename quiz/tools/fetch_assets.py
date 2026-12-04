#!/usr/bin/env python3
"""Fetch the quiz asset bank from Wikimedia Commons (public-domain files).

Flags and brand marks are the only two asset classes this line needs, and both
are hosted on Commons as public-domain files (flags: official symbols; brand
marks: simple geometric shapes/type below the copyright threshold). The tool
records what Commons reports for each file — file page, licence string, artist
— plus the sha256 of the exact bytes used, so `assets/manifest.json` can be
cited the way `ggt_template/ASSET_LICENSES.json` is.

Commons has no local SVG rasteriser on this host, so SVGs are requested through
Commons' own thumbnail renderer (`iiurlwidth`), the same renderer the file page
uses. Requests are paced and retried: Commons answers bursts with HTTP 429.

    python3 quiz/tools/fetch_assets.py            # everything missing
    python3 quiz/tools/fetch_assets.py flags
    python3 quiz/tools/fetch_assets.py logos --force
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from quiz import paths as P  # noqa: E402

UA = 'flipcut-ggt/1.0 (quiz asset prep; contact: been2531)'
API = 'https://commons.wikimedia.org/w/api.php'
THUMB_W = 1600

FLAGS = {
    'JP': ['File:Flag of Japan.svg'],
    'CA': ['File:Flag of Canada (Pantone).svg', 'File:Flag of Canada.svg'],
    'BR': ['File:Flag of Brazil.svg'],
    'KR': ['File:Flag of South Korea.svg'],
    'NP': ['File:Flag of Nepal.svg'],
    'BT': ['File:Flag of Bhutan.svg'],
    'IT': ['File:Flag of Italy.svg'],
    'NO': ['File:Flag of Norway.svg'],
    'CL': ['File:Flag of Chile.svg'],
    'LK': ['File:Flag of Sri Lanka.svg'],
    'NZ': ['File:Flag of New Zealand.svg'],
}

LOGOS = {
    'apple': ['File:Apple logo black.svg'],
    'mcdonalds': ["File:McDonald's Golden Arches.svg"],
    'nike': ['File:Logo NIKE.svg'],
    'toyota': ['File:Toyota Logo.svg', 'File:Toyota carlogo.svg'],
    'adidas': ['File:Adidas Logo.svg'],
    'cocacola': ['File:Coca-Cola logo.svg'],
}


def _request(url: str, tries: int = 5) -> bytes:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (429, 503):
                time.sleep(4.0 * (i + 1))
                continue
            raise
        except Exception as e:  # noqa: BLE001 — network flake, retry
            last = e
            time.sleep(2.0 * (i + 1))
    raise RuntimeError(f'request failed after {tries}: {last}')


def info(title: str):
    q = urllib.parse.urlencode(dict(
        action='query', format='json', prop='imageinfo',
        iiprop='url|size|mime|extmetadata', iiurlwidth=THUMB_W, titles=title))
    doc = json.loads(_request(f'{API}?{q}'))
    for p in doc.get('query', {}).get('pages', {}).values():
        if 'missing' in p or not p.get('imageinfo'):
            return None
        ii = p['imageinfo'][0]
        em = ii.get('extmetadata') or {}
        return dict(
            title=p['title'],
            page=ii.get('descriptionurl'),
            thumb=ii.get('thumburl') or ii['url'],
            source_w=ii['width'], source_h=ii['height'], mime=ii['mime'],
            licence=(em.get('LicenseShortName') or {}).get('value'),
            usage=(em.get('UsageTerms') or {}).get('value'),
            artist=(em.get('Artist') or {}).get('value'),
        )
    return None


def _clean(im: Image.Image) -> Image.Image:
    im = im.convert('RGBA')
    bb = im.getchannel('A').getbbox()
    if bb:
        im = im.crop(bb)
    return im


def fetch_one(kind: str, key: str, candidates, out_dir: Path, force=False) -> dict:
    dest = out_dir / f'{key}.png'
    meta_path = out_dir / f'{key}.json'
    if dest.is_file() and meta_path.is_file() and not force:
        return json.loads(meta_path.read_text())
    got = None
    for title in candidates:
        got = info(title)
        if got:
            break
        time.sleep(1.2)
    if not got:
        raise SystemExit(f'{kind}/{key}: no candidate found on Commons: {candidates}')
    blob = _request(got['thumb'])
    time.sleep(1.2)
    tmp = out_dir / f'{key}.raw'
    tmp.write_bytes(blob)
    im = _clean(Image.open(tmp))
    im.save(dest)
    tmp.unlink(missing_ok=True)
    rec = dict(kind=kind, id=key, file=f'{kind}/{key}.png',
               commons_title=got['title'], commons_page=got['page'],
               licence=got['licence'], usage=got['usage'],
               artist=(got['artist'] or '').strip()[:200],
               source_size=[got['source_w'], got['source_h']],
               sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
               fetched=time.strftime('%Y-%m-%d'))
    meta_path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + '\n')
    print(f'{kind}/{key}: {got["title"]} · {got["licence"]} · {im.size[0]}x{im.size[1]}')
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', nargs='*', default=['flags', 'logos'],
                    choices=['flags', 'logos'])
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    P.ensure_dirs()
    manifest_path = P.ASSETS / 'manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {'assets': []}
    keep = [r for r in manifest.get('assets', []) if r['kind'] not in set(a.what)]
    records = list(keep)
    if 'flags' in a.what:
        for k, cands in FLAGS.items():
            records.append(fetch_one('flags', k, cands, P.FLAGS, a.force))
    if 'logos' in a.what:
        for k, cands in LOGOS.items():
            records.append(fetch_one('logos', k, cands, P.LOGOS, a.force))
    records.sort(key=lambda r: (r['kind'], r['id']))
    manifest['assets'] = records
    manifest['source'] = 'Wikimedia Commons (public-domain flags and simple brand marks)'
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(f'manifest: {manifest_path} ({len(records)} assets)')


if __name__ == '__main__':
    main()
