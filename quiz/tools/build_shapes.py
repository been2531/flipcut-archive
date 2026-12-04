#!/usr/bin/env python3
"""Build country-silhouette PNGs from Natural Earth 1:50m admin-0 (public domain).

A shape quiz needs the country alone: no neighbours, no labels, no graticule.
The tool takes the admin-0 polygons, keeps the mainland and its near islands
(remote possessions such as Easter Island or Svalbard would stretch the frame
and turn the silhouette into two unrelated blobs), projects them locally and
writes a transparent white shape normalised to a 1200 px box.

    python3 quiz/tools/build_shapes.py
    python3 quiz/tools/build_shapes.py ITA JPN
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from quiz import paths as P  # noqa: E402

NE_URL = ('https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/'
          'geojson/ne_50m_admin_0_countries.geojson')
CACHE = Path('/tmp/ne_quiz_50m.geojson')
COUNTRIES = {'ITA': 'italy', 'JPN': 'japan', 'NOR': 'norway',
             'CHL': 'chile', 'LKA': 'srilanka', 'NZL': 'newzealand'}
BOX = 1200
MARGIN = 8
SS = 2                      # supersample factor for clean edges
NEAR_DEG = 4.5              # keep islands within ~500 km of the mainland bbox


def load_ne() -> dict:
    if not CACHE.is_file():
        req = urllib.request.Request(NE_URL, headers={'User-Agent': 'flipcut-ggt/1.0'})
        CACHE.write_bytes(urllib.request.urlopen(req, timeout=120).read())
    return json.loads(CACHE.read_text())


def rings(geom):
    """Yield (ring, is_hole) for Polygon / MultiPolygon."""
    polys = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
    for poly in polys:
        for i, ring in enumerate(poly):
            yield ring, i > 0


def poly_bbox(poly):
    xs = [p[0] for p in poly[0]]
    ys = [p[1] for p in poly[0]]
    return min(xs), min(ys), max(xs), max(ys)


def build_feature(feat) -> Image.Image:
    geom = feat['geometry']
    polys = [geom['coordinates']] if geom['type'] == 'Polygon' else geom['coordinates']
    boxes = [poly_bbox(p) for p in polys]
    areas = [(b[2] - b[0]) * (b[3] - b[1]) for b in boxes]
    main = boxes[int(max(range(len(areas)), key=lambda i: areas[i]))]
    keep = []
    for poly, b in zip(polys, boxes):
        near = not (b[2] < main[0] - NEAR_DEG or b[0] > main[2] + NEAR_DEG or
                    b[3] < main[1] - NEAR_DEG or b[1] > main[3] + NEAR_DEG)
        if near:
            keep.append(poly)
    pts = [p for poly in keep for ring, hole in rings({'type': 'Polygon', 'coordinates': poly})
           if not hole for p in ring]
    lons = [p[0] for p in pts]
    lats = [p[1] for p in pts]
    lon0 = (min(lons) + max(lons)) / 2
    lat0 = (min(lats) + max(lats)) / 2
    kx = math.cos(math.radians(lat0))

    def proj(p):
        return ((p[0] - lon0) * kx, (lat0 - p[1]))

    pp = [proj(p) for p in pts]
    xs = [p[0] for p in pp]
    ys = [p[1] for p in pp]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    span = max(w, h)
    size = BOX * SS
    scale = (size - MARGIN * 2 * SS) / span
    im = Image.new('L', (size, size), 0)
    d = ImageDraw.Draw(im)
    for poly in keep:
        for ring, hole in rings({'type': 'Polygon', 'coordinates': poly}):
            q = []
            for p in ring:
                x, y = proj(p)
                q.append((size / 2 + (x - (min(xs) + max(xs)) / 2) * scale,
                          size / 2 + (y - (min(ys) + max(ys)) / 2) * scale))
            d.polygon(q, fill=0 if hole else 255)
    im = im.resize((BOX, BOX), Image.LANCZOS)
    out = Image.new('RGBA', im.size, (0, 0, 0, 0))
    out.paste((255, 255, 255, 255), (0, 0), im)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('codes', nargs='*', default=sorted(COUNTRIES))
    a = ap.parse_args()
    P.ensure_dirs()
    ne = load_ne()
    index = {f['properties'].get('ADM0_A3'): f for f in ne['features']}
    manifest_path = P.ASSETS / 'manifest.json'
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {'assets': []}
    manifest['assets'] = [r for r in manifest.get('assets', []) if r['kind'] != 'shapes']
    for code in a.codes:
        feat = index.get(code)
        if not feat:
            print(f'{code}: not in admin-0')
            continue
        im = build_feature(feat)
        dest = P.SHAPES / f'{code}.png'
        im.save(dest)
        rec = dict(kind='shapes', id=code, file=f'shapes/{code}.png',
                   name=feat['properties'].get('NAME'),
                   source='Natural Earth 1:50m admin-0 countries (public domain)',
                   source_url='https://www.naturalearthdata.com/downloads/50m-cultural-vectors/',
                   licence='Public domain', sha256=hashlib_sha(dest))
        manifest['assets'].append(rec)
        print(f'{code}: {feat["properties"].get("NAME")} -> {dest.name}')
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')


def hashlib_sha(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == '__main__':
    main()
