"""Hidden Networks pilot: Red Sea Europe–Asia cable corridor.

Builds a factory plan (camera keys + elements) from Natural Earth landing
cities. Cables follow sea-only routes (Red Sea / Suez Canal / Mediterranean,
or the Atlantic Africa bypass) built with modules.searoute plus public
waterway vias. Not surveyed TeleGeography shapefiles (CC BY-NC-SA; cited
for facts only in sources.json).

Basemap: satellite (Hidden Networks = infrastructure, not history/exploration).
"""
from __future__ import annotations

import json
from pathlib import Path

from modules.core import plan_glides, load_json, W, WHITE
from modules.network import Network
from modules.boundary import country_rings
from modules.extras import BasemapStyle, KineticTrail, Stamp, ExplosionGlow
from modules.narrate import find_word


SLUG = 'red-sea-europe-asia-cables'
TITLE = 'Why Over 90% of Europe–Asia Internet Still Rides the Red Sea'
PLAYLIST = 'Hidden Networks'
TOTAL = 45.0
CUT_T = 28.5
CUT_ID = 'jeddah'

# Schematic highway + Africa bypass. City coords are Natural Earth populated
# places (public domain). Link geometries are sea-only (searoute + public
# waterway vias), not cable surveys.
MAIN_LINKS = [
    ('mumbai', 'aden'),
    ('aden', 'djibouti'),
    ('djibouti', 'jeddah'),
    ('jeddah', 'suez'),
    ('suez', 'alexandria'),
    ('alexandria', 'marseille'),
    ('marseille', 'london'),
]
ALT_LINKS = [
    ('mumbai', 'cape_town'),
    ('cape_town', 'lisbon'),
    ('lisbon', 'london'),
]

# Named vias: NE marine polygons / populated places, or open-ocean points
# verified wet on the factory ocean grid. Not TeleGeography geometries.
_WATER_VIAS = {
    'med_off_said': (32.20, 31.80),
    'med_off_alex': (30.40, 31.85),
    'med_south_crete': (24.00, 33.50),
    'med_ionian': (16.00, 35.50),
    'atl_namibia': (8.00, -20.00),
    'atl_angola': (5.00, -8.00),
    'atl_guinea': (-15.00, 5.00),
    'atl_canaries': (-18.00, 28.00),
    'atl_off_lisbon': (-12.00, 38.00),
    'bay_biscay': (-8.00, 45.00),
    'channel': (-4.50, 49.50),
    'red_sea_mid': (36.20, 24.80),
}
_LINK_VIAS = {
    ('aden', 'djibouti'): ['bab_el_mandeb'],
    ('jeddah', 'suez'): ['red_sea_mid', 'gulf_of_suez'],
    ('suez', 'alexandria'): ['port_said', 'med_off_said', 'med_off_alex'],
    ('alexandria', 'marseille'): ['med_south_crete', 'med_ionian'],
    ('marseille', 'london'): ['gibraltar', 'channel'],
    ('mumbai', 'cape_town'): ['mombasa'],
    ('cape_town', 'lisbon'): ['cape_of_good_hope', 'atl_namibia', 'atl_angola',
                             'atl_guinea', 'atl_canaries', 'atl_off_lisbon'],
    ('lisbon', 'london'): ['atl_off_lisbon', 'bay_biscay', 'channel'],
}

# Ref4 / approved label caption: y ≈ 1288 (67% H), size 72–88 px.
CAP_Y = 1288
CAP_FS = 80
# Two-line captions: ~16–18 chars/line (wider if the line still fits 1080-48px at fs=80).
# Wording from script.md / sources.json. "A 6,000 km detour" is not used:
# that figure is not in the narration or sources (our sea-path extra is ~8,700 km).
# (start, end, caption, narration line from script.md)
CAPTIONS = [
    (0.30, 7.10, 'Europe to Asia',
     'Your message to Asia does not fly through space.'),
    (7.10, 14.30, 'Over 90% of\nEurope–Asia capacity',
     'Over ninety percent of Europe–Asia capacity still rides cables under the Red Sea.'),
    (14.30, 20.50, 'Through the\nRed Sea',
     'Over ninety percent of Europe–Asia capacity still rides cables under the Red Sea.'),
    (20.50, 26.70, 'Via the\nSuez Canal',
     'Fiber lines climb out of the Indian Ocean, hug Yemen’s coast, then cross Egyptian land to the Mediterranean.'),
    (26.70, 33.10, 'Cables cut\nnear Jeddah',
     'In February twenty twenty-four, several of those cables failed at once.'),
    (33.10, 39.10, 'Detour around\nAfrica',
     'Operators rushed traffic onto longer detours.'),
    (39.10, 44.95, 'One narrow sea',
     'But the modern internet still depends on glass tubes on a single narrow sea floor.'),
]


def _ll(key, cities, marine):
    if key in _WATER_VIAS:
        return _WATER_VIAS[key]
    if key in cities:
        c = cities[key]
        return (float(c['lon']), float(c['lat']))
    if key in marine:
        c = marine[key]
        return (float(c['lon']), float(c['lat']))
    raise KeyError(f'unknown sea via or city {key!r}')


def _nodes_and_links():
    from modules.searoute import sea_chain
    cities = load_json('landing_cities.json')['cities']
    marine = load_json('marine_places.json')['places']
    ids = []
    for a, b in MAIN_LINKS + ALT_LINKS:
        if a not in ids:
            ids.append(a)
        if b not in ids:
            ids.append(b)
    nodes = []
    for i in ids:
        c = cities[i]
        nodes.append({'id': i, 'name': c.get('name') or i.replace('_', ' ').title(),
                      'lon': float(c['lon']), 'lat': float(c['lat'])})
    links = []
    for a, b in MAIN_LINKS + ALT_LINKS:
        vias = _LINK_VIAS.get((a, b), [])
        pts = [_ll(a, cities, marine)] + [_ll(v, cities, marine) for v in vias] + [_ll(b, cities, marine)]
        path = sea_chain(pts)
        links.append({'id': f'{a}-{b}', 'a': a, 'b': b, 'path': path})
    return nodes, links


def _mute_rings():
    rings = []
    for name in ('Egypt', 'Saudi Arabia', 'Yemen', 'Djibouti', 'Eritrea', 'Sudan'):
        rings.extend(country_rings(name))
    return rings


def _load_timings():
    p = Path(__file__).resolve().parent / 'out' / 'tts' / 'timings.json'
    if p.is_file():
        return json.loads(p.read_text(encoding='utf-8'))
    return None


def _spans(timings):
    if not timings:
        return []
    if timings.get('spans'):
        return timings['spans']
    out = []
    for s in timings.get('sentences') or []:
        out.extend(s.get('spans') or [])
    return out


def _t_word(spans, *needles, after=0.0, default=None):
    hit = find_word(spans, *needles, start_after=after) if spans else None
    return float(hit['a']) if hit else default


def _nar_at(timings, t):
    if not timings:
        return ''
    for s in timings.get('sentences') or []:
        if float(s['a']) - 0.08 <= t <= float(s['b']) + 0.20:
            return s['text']
    sents = timings.get('sentences') or []
    return sents[-1]['text'] if sents else ''


def build_captions(timings, total):
    """Place the locked key phrases on TTS keyword times (BEAT_SYNC)."""
    spans = _spans(timings)
    if not spans:
        return list(CAPTIONS)
    t_asia = _t_word(spans, 'asia', default=0.30)
    t_ninety = _t_word(spans, 'ninety', 'percent', after=t_asia, default=7.10)
    t_red = _t_word(spans, 'red', after=t_ninety, default=14.30)
    t_egypt = _t_word(spans, 'egyptian', 'mediterranean', after=t_red, default=20.50)
    t_fail = _t_word(spans, 'failed', after=t_egypt, default=26.70)
    t_detour = _t_word(spans, 'detours', 'detour', after=t_fail, default=33.10)
    t_narrow = _t_word(spans, 'narrow', after=t_detour, default=39.10)
    seq = [
        (max(0.12, t_asia - 0.04), t_ninety, 'Europe to Asia', _nar_at(timings, t_asia)),
        (t_ninety, t_red, 'Over 90% of\nEurope–Asia capacity', _nar_at(timings, t_ninety)),
        (t_red, t_egypt, 'Through the\nRed Sea', _nar_at(timings, t_red)),
        (t_egypt, t_fail, 'Via the\nSuez Canal', _nar_at(timings, t_egypt)),
        (t_fail, t_detour, 'Cables cut\nnear Jeddah', _nar_at(timings, t_fail)),
        (t_detour, t_narrow, 'Detour around\nAfrica', _nar_at(timings, t_detour)),
        (t_narrow, max(total - 0.05, t_narrow + 1.2), 'One narrow sea', _nar_at(timings, t_narrow)),
    ]
    cleaned = []
    for a, b, text, nar in seq:
        a = max(float(a), cleaned[-1][1] if cleaned else 0.0)
        b = float(b)
        if b <= a + 0.40:
            b = a + 0.50
        cleaned.append((a, min(b, total - 0.02), text, nar))
    return cleaned


def build_plan(timings=None):
    """Return dict with cam_keys, holds, elements, total, title.

    Camera: hook fly-in, then one geographic hold per TTS keyword (HOLD_DRIFT
    is the reference dwell — slow, single-direction, no orbit). Graphics pop
    on those same keyword times (BEAT_SYNC).
    """
    timings = timings or _load_timings()
    total = float(timings['total']) if timings else TOTAL
    spans = _spans(timings)
    t_asia = _t_word(spans, 'asia', default=2.60)
    t_ninety = _t_word(spans, 'ninety', 'percent', after=t_asia, default=8.00)
    t_fiber = _t_word(spans, 'fiber', 'yemen', after=t_ninety, default=14.00)
    t_egypt = _t_word(spans, 'egyptian', after=t_fiber, default=20.00)
    t_fail = _t_word(spans, 'failed', after=t_egypt, default=28.50)
    t_detour = _t_word(spans, 'detours', after=t_fail, default=33.00)
    t_close = _t_word(spans, 'satellites', 'narrow', after=t_detour, default=38.50)
    cut_t = float(t_fail)

    # Arrive on the keyword. plan_glides inserts a legal hook fly-in and
    # glide; leftover time on each pose is a true hold (EXIST-3 HOLD_DRIFT).
    shots = [
        (max(2.20, t_asia), 40.0, 20.0, 55.0),     # Red Sea, hook land
        (t_ninety, 48.0, 16.8, 78.0),              # corridor
        (t_fiber, 44.6, 13.6, 40.0),               # Bab-el-Mandeb
        (t_egypt, 32.5, 28.5, 22.0),               # Egypt / Suez
        (t_fail, 38.6, 18.0, 48.0),                # pull back for the cut
        (t_detour, 26.0, 3.0, 130.0),              # Africa bypass
        (t_close, 40.0, 16.0, 235.0),              # close ≥ 1.8× previous hd
    ]
    targets = [dict(t=float(tt), lon=lo, lat=la, hd=hd, dive_through=False)
               for tt, lo, la, hd in shots]
    keys, holds = plan_glides(targets, total)
    nodes, links = _nodes_and_links()
    el = []
    BasemapStyle('satellite', a=0.0, b=total, host=el)
    net = Network(nodes, links, a=0.35, b=total,
                  cut={'id': CUT_ID, 't': cut_t},
                  labels=[], draw_dur=2.8, txt='red-sea-cables', host=el)
    net['rings'] = _mute_rings()
    net['faction_fill'] = False
    net['mute'] = True
    net['orthogonal'] = True
    net['sea_only'] = True
    net['traveler'] = 'pulse'
    net['cut_label_size'] = 60
    net['cut_label_col'] = WHITE
    net['cut_label_stroke'] = 8

    captions = build_captions(timings, total)
    for item in captions:
        a, b, text = item[0], item[1], item[2]
        KineticTrail(text, a, b, anchor=(W / 2, CAP_Y), fs=CAP_FS, col=WHITE, host=el)

    cities = load_json('landing_cities.json')['cities']
    jlon, jlat = float(cities[CUT_ID]['lon']), float(cities[CUT_ID]['lat'])
    Stamp(cut_t, min(cut_t + 3.2, total), lon=jlon, lat=jlat, d=180, host=el)
    ExplosionGlow(jlon, jlat, cut_t, min(cut_t + 2.4, total), r=160, host=el)

    return dict(
        id=SLUG, playlist=PLAYLIST, title=TITLE, total=total,
        cam_keys=keys, holds=holds, elements=el,
        cut_t=cut_t, cut_id=CUT_ID, captions=captions,
        timings=timings,
    )


if __name__ == '__main__':
    plan = build_plan()
    print('keys', len(plan['cam_keys']), 'holds', sorted(plan['holds']))
    print('elements', len(plan['elements']),
          [e.get('kind') for e in plan['elements']])
