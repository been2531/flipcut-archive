"""Hidden Networks pilot: Red Sea Europe–Asia cable corridor.

Builds a factory plan (camera keys + elements) from Natural Earth landing
cities. Cables follow sea-only routes (Red Sea / Suez Canal / Mediterranean,
or the Atlantic Africa bypass) built with modules.searoute plus public
waterway vias. Not surveyed TeleGeography shapefiles (CC BY-NC-SA; cited
for facts only in sources.json).

Basemap: satellite (Hidden Networks = infrastructure, not history/exploration).
"""
from __future__ import annotations

from modules.core import plan_glides, load_json, W, WHITE
from modules.network import Network
from modules.boundary import country_rings
from modules.extras import BasemapStyle, KineticTrail, Stamp, ExplosionGlow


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


def _chain_targets(waypoints, hook_t=2.6):
    """Space arrives so plan_glides discards mid-beat holds (g0 ≈ previous t)."""
    from modules.core import _move_need
    first = waypoints[0]
    targets = [dict(t=float(hook_t), lon=first[0], lat=first[1], hd=first[2],
                    dive_through=False)]
    for wp in waypoints[1:]:
        lon, lat, hd = wp[0], wp[1], wp[2]
        prev = targets[-1]
        _p, _z, need = _move_need(prev['lon'], prev['lat'], prev['hd'], lon, lat, hd)
        targets.append(dict(t=prev['t'] + need + 0.04, lon=lon, lat=lat, hd=hd,
                            dive_through=False))
    return targets


def _orbit(lon, lat, hd, seconds):
    """Tiny drifting poses so we linger without a true hold (no HOLD_DRIFT rot)."""
    import math
    n = max(2, int(round(float(seconds) / 0.72)))
    steps = []
    for i in range(1, n + 1):
        u = i / n
        steps.append((
            lon + 0.20 * math.sin(u * math.pi * 2.0),
            lat + 0.10 * math.cos(u * math.pi * 2.0),
            hd + 0.22 * math.sin(u * math.pi),
        ))
    return steps


def build_plan():
    """Return dict with cam_keys, holds, elements, total, title."""
    # Geography hops, with orbital dwells so the 45s fill does not bank-cap.
    waypoints = []
    waypoints.append((40.0, 20.0, 55))                 # hook land
    waypoints.extend(_orbit(40.0, 20.0, 55, 4.2))      # linger Red Sea (hook text)
    waypoints.append((48.0, 16.8, 78))                 # corridor
    waypoints.extend(_orbit(48.0, 16.8, 78, 4.6))
    waypoints.append((44.6, 13.6, 40))                 # Bab-el-Mandeb
    waypoints.extend(_orbit(44.6, 13.6, 40, 3.8))
    waypoints.append((38.5, 21.0, 31))                 # north up the Red Sea (split the pan)
    waypoints.append((32.5, 28.5, 22))                 # Egypt
    waypoints.extend(_orbit(32.5, 28.5, 22, 3.2))
    waypoints.append((38.6, 18.0, 48))                 # pull back for the cut
    waypoints.extend(_orbit(38.6, 18.0, 48, 5.0))
    waypoints.append((26.0, 3.0, 130))                 # Cape / Africa
    waypoints.extend(_orbit(26.0, 3.0, 130, 3.6))
    waypoints.append((40.0, 16.0, 235))                # close
    targets = _chain_targets(waypoints)
    keys, holds = plan_glides(targets, TOTAL)
    nodes, links = _nodes_and_links()
    el = []
    BasemapStyle('satellite', a=0.0, b=TOTAL, host=el)
    net = Network(nodes, links, a=0.35, b=TOTAL,
                  cut={'id': CUT_ID, 't': CUT_T},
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

    # Captions: approved label / ref4 spec (white, fs 80, y = 1288). Wording
    # from script.md narration; windows cover every contact-sheet still.
    for item in CAPTIONS:
        a, b, text = item[0], item[1], item[2]
        KineticTrail(text, a, b, anchor=(W / 2, CAP_Y), fs=CAP_FS, col=WHITE, host=el)

    cities = load_json('landing_cities.json')['cities']
    jlon, jlat = float(cities[CUT_ID]['lon']), float(cities[CUT_ID]['lat'])
    Stamp(CUT_T, min(CUT_T + 3.2, TOTAL), lon=jlon, lat=jlat, d=180, host=el)
    ExplosionGlow(jlon, jlat, CUT_T, min(CUT_T + 2.4, TOTAL), r=160, host=el)

    return dict(
        id=SLUG, playlist=PLAYLIST, title=TITLE, total=TOTAL,
        cam_keys=keys, holds=holds, elements=el,
        cut_t=CUT_T, cut_id=CUT_ID,
    )


if __name__ == '__main__':
    plan = build_plan()
    print('keys', len(plan['cam_keys']), 'holds', sorted(plan['holds']))
    print('elements', len(plan['elements']),
          [e.get('kind') for e in plan['elements']])
