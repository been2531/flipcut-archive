#!/usr/bin/env python3
"""Recompute every cut's camera window from its pins.

Rules
  · aspect — portrait frame: y_span = x_span * h / w in Mercator degrees
  · margin — pins keep >= 12% of the frame away from each edge
  · resolution — never crop the plate below 1080 px wide (no upscaling):
                 x_span >= 1080 / (256 * 2**z / 360)
  · plate — the window stays inside the plate bbox
"""
import json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent.parent
SC = Path(__file__).resolve().parent
PLATES = {p: json.loads((HERE / 'data' / f'{p}.json').read_text()) for p in
          ['bible_s1_z8', 'bible_s2_z7', 'bible_med_z8', 'bible_mid_z8', 'bible_west_z8']}
places = {}
for _p in json.loads((HERE / 'geo_bank/bible/places.json').read_text())['places']:
    if _p['key'] in places and places[_p['key']]['category'] == 'city' and _p['category'] != 'city':
        continue
    places[_p['key']] = _p
W, H = 1080.0, 1920.0
ASPECT = H / W
MARGIN = 0.12
PAD = 0.05
SKIP = {'06_five_empires_v3_1.json'}


def merc(lat):
    r = math.radians(max(-85.0, min(85.0, lat)))
    return math.degrees(math.log(math.tan(math.pi / 4 + r / 2)))


def imerc(y):
    return math.degrees(2 * math.atan(math.exp(math.radians(y))) - math.pi / 2)


def plate_box(cm):
    if cm.get('plate_status') == 'missing':
        s = cm['plate_spec']
        return s['lon0'], s['lon1'], s['lat0'], s['lat1'], 256 * 2 ** s.get('z', 8) / 360
    m = PLATES[cm['plate']]
    b = m['bbox']
    return b[0], b[2], b[1], b[3], m['wp'] / 360


def fit(cut, cm):
    pts = []
    for p in cut['pins']:
        pl = places[p['place_key']]
        pts.append(pl['coords'])
        if pl.get('label_point'):
            pts.append(pl['label_point'])
    for u in cut['units']:
        if 'lon' in u:
            pts.append([u['lon'], u['lat']])
    if not pts:
        pts = [[35.2, 31.8]]
    lons = [p[0] for p in pts]
    ms = [merc(p[1]) for p in pts]
    lon0p, lon1p, lat0p, lat1p, pxdeg = plate_box(cm)
    m0p, m1p = merc(lat0p), merc(lat1p)

    span = max((max(lons) - min(lons)) / (1 - 2 * MARGIN),
               (max(ms) - min(ms)) / (1 - 2 * MARGIN) / ASPECT,
               W / pxdeg)
    span = min(span, (lon1p - lon0p) - 2 * PAD)

    clon = (max(lons) + min(lons)) / 2
    cmerc = (max(ms) + min(ms)) / 2
    lon0 = min(max(clon - span / 2, lon0p + PAD), lon1p - PAD - span)
    lon1 = lon0 + span
    ytop = cmerc + span * ASPECT / 2
    ytop = min(ytop, m1p - PAD)
    if ytop - span * ASPECT < m0p + PAD:
        ytop = m0p + PAD + span * ASPECT
    return {'lon0': round(lon0, 3), 'lon1': round(lon1, 3), 'top_lat': round(imerc(ytop), 3)}


def main():
    for p in sorted(SC.glob('[0-9][0-9]_*.json')):
        if p.name in SKIP:
            continue
        doc = json.loads(p.read_text())
        for cut in doc['cuts']:
            cm = cut['camera_mode']
            w = fit(cut, cm)
            cm['window'] = w
            lon0p, lon1p, lat0p, lat1p, pxdeg = plate_box(cm)
            lat_bot = imerc(merc(w['top_lat']) - (w['lon1'] - w['lon0']) * ASPECT)
            for pin in cut['pins']:
                lon, lat = places[pin['place_key']]['coords']
                if not (w['lon0'] - .001 <= lon <= w['lon1'] + .001
                        and lat_bot - .001 <= lat <= w['top_lat'] + .001):
                    print(f"  ! {p.name} cut{cut['n']} pin {pin['place_key']} out of window")
                if not (lon0p - .001 <= lon <= lon1p + .001 and lat0p - .001 <= lat <= lat1p + .001):
                    print(f"  ! {p.name} cut{cut['n']} pin {pin['place_key']} out of plate")
            if w['lon1'] - w['lon0'] < 1080 / pxdeg - 0.02:
                print(f"  ! {p.name} cut{cut['n']} window below plate resolution")
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n")
        print(f"{p.name}: {len(doc['cuts'])} cuts fitted")


if __name__ == '__main__':
    main()
