"""Hidden Networks pilot: Red Sea Europe–Asia cable corridor.

Builds a factory plan (camera keys + elements) from Natural Earth landing
cities and great-circle corridors. Not surveyed submarine-cable geometry.
TeleGeography is cited for facts only (see sources.json); its cable shapefiles
are CC BY-NC-SA and are not used.

Basemap: satellite (Hidden Networks = infrastructure, not history/exploration).
"""
from __future__ import annotations

from modules.core import plan_glides, load_json
from modules.network import Network
from modules.boundary import country_rings
from modules.extras import BasemapStyle, KineticTrail, Stamp, ExplosionGlow, CurvedArrow


SLUG = 'red-sea-europe-asia-cables'
TITLE = 'Why Over 90% of Europe–Asia Internet Still Rides the Red Sea'
PLAYLIST = 'Hidden Networks'
TOTAL = 45.0
CUT_T = 28.5
CUT_ID = 'jeddah'

# Schematic highway + Africa bypass. City coords are Natural Earth populated
# places (public domain). Links are great-circles, not cable surveys.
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


def _nodes_and_links():
    cities = load_json('landing_cities.json')['cities']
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
    links = [{'id': f'{a}-{b}', 'a': a, 'b': b} for a, b in MAIN_LINKS + ALT_LINKS]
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

    # On-screen lines stay short (spoken narration lives in script.md).
    KineticTrail('IT STILL SWIMS', 3.0, 6.4, fs=52, host=el)
    KineticTrail('90% THE HIGHWAY', 8.0, 12.2, fs=52, host=el)
    KineticTrail('RED SEA PINCH', 14.7, 18.2, fs=50, host=el)
    KineticTrail('EGYPT LAND BRIDGE', 21.2, 24.6, fs=48, host=el)
    KineticTrail('CABLES CUT HARD', 28.6, 33.2, fs=52, host=el)
    KineticTrail('THE LONG DETOUR', 35.8, 39.4, fs=50, host=el)
    KineticTrail('ONE NARROW SEA', 41.6, 44.8, fs=52, host=el)

    cities = load_json('landing_cities.json')['cities']
    jlon, jlat = float(cities[CUT_ID]['lon']), float(cities[CUT_ID]['lat'])
    mlon, mlat = float(cities['mumbai']['lon']), float(cities['mumbai']['lat'])
    clon, clat = float(cities['cape_town']['lon']), float(cities['cape_town']['lat'])
    Stamp(CUT_T, min(CUT_T + 3.2, TOTAL), lon=jlon, lat=jlat, d=180, host=el)
    ExplosionGlow(jlon, jlat, CUT_T, min(CUT_T + 2.4, TOTAL), r=160, host=el)
    # Alternate-path cue once the camera can see Africa.
    CurvedArrow((mlon, mlat), (clon, clat), 34.3, 40.0, bulge=0.18, stroke=20, host=el)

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
