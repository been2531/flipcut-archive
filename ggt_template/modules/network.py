"""Network Engine — nodes + animated links + node-removal cut.
Playlist fit: Hidden Networks, World on Edge.

Links are great-circles between Natural Earth landing cities.
They are corridors, not surveyed submarine-cable routes.
TeleGeography data is CC BY-NC-SA 3.0 and is not used.
"""
from __future__ import annotations
import math
from PIL import Image, ImageDraw, ImageFilter
from .core import (CYAN, CYAN_DIM, RED, WHITE, INK, W, H, AMBER, env, ease, ease_out,
                   great_circle, partial, project_path, thick_line, soft_disc,
                   paste, text_sprite, load_json, glow_lines, dwell_needed,
                   dive_react, load_library_prop, point_along, live_float)
from . import labels

KIND = 'factory_network'

def Network(nodes, links, a, b, cut=None, labels=None, host=None, draw_dur=2.4, txt='network'):
    """nodes: [{id,name,lon,lat}], links: [{id,a,b} or {a,b} id-or-coord].
    cut: {id, t} — at time t (absolute) the node is removed and incident links fail.
    """
    cut = cut or {}
    e = dict(kind=KIND, nodes=list(nodes), links=list(links), a=a, b=b,
             cut=cut, labels=list(labels or []), draw_dur=draw_dur,
             txt=txt, layer='over',
             cam_reacts=([dive_react(float(cut['t']), dur=0.45, pan_h=0.03, rot=0.6)]
                         if cut.get('t') is not None else []),
             node_d=110)
    # director._pts walks 'pts'
    e['pts'] = [('geo', n['lon'], n['lat']) if not isinstance(n.get('lon'), tuple)
                else n['lon'] for n in nodes]
    e['pts'] = [(n['lon'], n['lat']) for n in nodes]
    return _emit(e, host)

# Open-ocean / waterway vias (Natural Earth marine places or wet lon/lat).
# Used when an episode asks for a sea-only subset instead of the full graph.
WATER_VIAS = {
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
    'bab_el_mandeb_mid': (43.35, 12.75),
    'red_sea_south': (42.40, 16.20),
    'red_sea_dahlak_west': (41.35, 16.85),
    'red_sea_central': (40.10, 18.60),
    'red_sea_jeddah_off': (38.55, 21.45),
    'red_sea_north': (35.10, 26.60),
    'gulf_of_suez_mid': (33.00, 28.50),
    'gulf_of_aden': (48.00, 13.00),
    'arabian_sea': (65.00, 15.00),
    'e_africa_off': (42.40, -6.50),
    'moz_channel': (41.20, -16.00),
}
LINK_VIAS = {
    ('aden', 'djibouti'): ['bab_el_mandeb_mid'],
    ('djibouti', 'aden'): ['bab_el_mandeb_mid'],
    ('mumbai', 'aden'): ['arabian_sea', 'gulf_of_aden'],
    ('aden', 'mumbai'): ['gulf_of_aden', 'arabian_sea'],
    ('djibouti', 'jeddah'): ['bab_el_mandeb_mid', 'red_sea_south', 'red_sea_dahlak_west', 'red_sea_central', 'red_sea_jeddah_off'],
    ('jeddah', 'djibouti'): ['red_sea_jeddah_off', 'red_sea_central', 'red_sea_dahlak_west', 'red_sea_south', 'bab_el_mandeb_mid'],
    ('jeddah', 'suez'): ['red_sea_jeddah_off', 'red_sea_mid', 'red_sea_north', 'gulf_of_suez_mid'],
    ('suez', 'jeddah'): ['gulf_of_suez_mid', 'red_sea_north', 'red_sea_mid', 'red_sea_jeddah_off'],
    ('suez', 'alexandria'): ['port_said', 'med_off_said', 'med_off_alex'],
    ('alexandria', 'suez'): ['med_off_alex', 'med_off_said', 'port_said'],
    ('alexandria', 'marseille'): ['med_south_crete', 'med_ionian'],
    ('marseille', 'alexandria'): ['med_ionian', 'med_south_crete'],
    ('marseille', 'london'): ['gibraltar', 'channel'],
    ('london', 'marseille'): ['channel', 'gibraltar'],
    ('mumbai', 'cape_town'): ['mombasa', 'e_africa_off', 'moz_channel'],
    ('cape_town', 'mumbai'): ['moz_channel', 'e_africa_off', 'mombasa'],
    ('cape_town', 'lisbon'): ['cape_of_good_hope', 'atl_namibia', 'atl_angola',
                             'atl_guinea', 'atl_canaries', 'atl_off_lisbon'],
    ('lisbon', 'cape_town'): ['atl_off_lisbon', 'atl_canaries', 'atl_guinea',
                             'atl_angola', 'atl_namibia', 'cape_of_good_hope'],
    ('lisbon', 'london'): ['atl_off_lisbon', 'bay_biscay', 'channel'],
    ('london', 'lisbon'): ['channel', 'bay_biscay', 'atl_off_lisbon'],
}


def _ll(key, cities, marine, water_vias=None):
    water_vias = water_vias or WATER_VIAS
    if key in water_vias:
        return tuple(water_vias[key])
    if key in cities:
        c = cities[key]
        return (float(c['lon']), float(c['lat']))
    if key in marine:
        c = marine[key]
        return (float(c['lon']), float(c['lat']))
    raise KeyError(f'unknown sea via or city {key!r}')


def _pair_vias(a, b, link_vias):
    if (a, b) in link_vias:
        return list(link_vias[(a, b)])
    if (b, a) in link_vias:
        return list(reversed(link_vias[(b, a)]))
    return []


# Named land crossings that may be drawn over land when an episode opts in.
# The Suez/Egypt terrestrial hop is the factory default because narration
# calls it out; anything else must be listed in terrestrial_crossings=.
NAMED_TERRESTRIAL_CROSSINGS = (frozenset(('suez', 'alexandria')),)


def _crossing_keys(extra=None):
    out = {frozenset(p) for p in NAMED_TERRESTRIAL_CROSSINGS}
    for item in extra or []:
        if isinstance(item, str) and '-' in item:
            aa, bb = item.split('-', 1)
            out.add(frozenset((aa, bb)))
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            out.add(frozenset((item[0], item[1])))
    return out


def is_terrestrial_crossing(aa, bb, extra=None):
    return frozenset((aa, bb)) in _crossing_keys(extra)


def from_landing_data(a, b, cut_id='alexandria', cut_t=6.5, labels=None, host=None,
                      links=None, sea_only=True, vias=None, water_vias=None,
                      mute_countries=None, traveler=None, orthogonal=None,
                      faction_fill=None, mute=None, cut_label_size=None,
                      cut_label_col=None, cut_label_stroke=None, draw_dur=2.4,
                      cut_until=None, draw_lead=None, terrestrial_crossings=None,
                      offshore_km=None, node_windows=None, pulses_per_link=None,
                      pulse_max=None):
    """Landing-city network. Cables are sea-routed by default.

    Pass links=[['mumbai','aden'], ...] for a subset. sea_only=False restores
    authored corridor chords (harvest freeze). terrestrial_crossings= lists
    extra named land hops; Suez–Alexandria is already in the default set.
    """
    cities = load_json('landing_cities.json')['cities']
    marine = load_json('marine_places.json')['places']
    corr = load_json('corridors.json')['links']
    water_vias = dict(WATER_VIAS if water_vias is None else water_vias)
    link_vias = dict(LINK_VIAS)
    if vias:
        for k, v in dict(vias).items():
            if isinstance(k, str) and '-' in k:
                aa, bb = k.split('-', 1)
                link_vias[(aa, bb)] = list(v)
            elif isinstance(k, (list, tuple)) and len(k) == 2:
                link_vias[(k[0], k[1])] = list(v)

    if links:
        pairs = []
        for item in links:
            if isinstance(item, dict):
                pairs.append((item['a'], item['b']))
            else:
                pairs.append((item[0], item[1]))
        ids = []
        for aa, bb in pairs:
            if aa not in ids:
                ids.append(aa)
            if bb not in ids:
                ids.append(bb)
        missing = [i for i in ids if i not in cities]
        if missing:
            raise KeyError(f'unknown landing cities {missing}')
        nodes = [{'id': i, 'name': cities[i].get('name') or i.replace('_', ' ').title(),
                  'lon': float(cities[i]['lon']), 'lat': float(cities[i]['lat'])}
                 for i in ids]
        built = []
        allowed_land = _crossing_keys(terrestrial_crossings)
        if sea_only:
            from .searoute import sea_chain
            for aa, bb in pairs:
                via = _pair_vias(aa, bb, link_vias)
                pts = [_ll(aa, cities, marine, water_vias)]
                pts.extend(_ll(v, cities, marine, water_vias) for v in via)
                pts.append(_ll(bb, cities, marine, water_vias))
                if frozenset((aa, bb)) in allowed_land:
                    built.append({'id': f'{aa}-{bb}', 'a': aa, 'b': bb,
                                  'path': pts, 'terrestrial': True})
                    continue
                if offshore_km:
                    from .searoute import sea_chain_clear
                    path = sea_chain_clear(pts, clear_km=float(offshore_km))
                else:
                    path = sea_chain(pts)
                if _interior_land_frac(path, pts[0], pts[-1]) > 0.03:
                    # Cannot be drawn at sea — drop rather than chord over land.
                    continue
                built.append({'id': f'{aa}-{bb}', 'a': aa, 'b': bb, 'path': path})
        else:
            by = {(lk['a'], lk['b']): lk for lk in corr}
            by.update({(lk['b'], lk['a']): lk for lk in corr})
            for aa, bb in pairs:
                lk = by.get((aa, bb))
                if lk:
                    built.append(dict(lk, a=aa, b=bb, id=lk.get('id') or f'{aa}-{bb}'))
                else:
                    built.append({'id': f'{aa}-{bb}', 'a': aa, 'b': bb})
        use_labels = labels if labels is not None else []
    else:
        nodes = [{'id': i, **c} for i, c in cities.items()]
        allowed_land = _crossing_keys(terrestrial_crossings)
        if sea_only:
            from .searoute import sea_chain
            built = []
            for lk in corr:
                aa, bb = lk['a'], lk['b']
                if aa not in cities or bb not in cities:
                    continue
                if frozenset((aa, bb)) in allowed_land:
                    built.append(dict(lk, terrestrial=True))
                    continue
                via = _pair_vias(aa, bb, link_vias)
                pts = [_ll(aa, cities, marine, water_vias)]
                pts.extend(_ll(v, cities, marine, water_vias) for v in via)
                pts.append(_ll(bb, cities, marine, water_vias))
                path = sea_chain(pts)
                if _interior_land_frac(path, pts[0], pts[-1]) > 0.03:
                    continue
                built.append({'id': lk.get('id') or f'{aa}-{bb}', 'a': aa, 'b': bb,
                              'path': path})
        else:
            built = [lk for lk in corr if lk['a'] in cities and lk['b'] in cities]
        use_labels = labels or ['new_york', 'london', 'alexandria', 'mumbai',
                                'singapore', 'tokyo', 'marseille', 'djibouti']

    cut = {'id': cut_id, 't': cut_t}
    if cut_until is not None:
        cut['until'] = float(cut_until)
    e = Network(nodes, built, a, b, cut=cut,
                labels=use_labels, host=host, draw_dur=draw_dur)
    if draw_lead is not None:
        e['draw_lead'] = float(draw_lead)
    elif float(a) <= 0.05 and (float(b) - float(a)) >= 15.0:
        # Full-episode network: cables must already be on in the hook
        # (stagger + draw_dur would otherwise hide the Red Sea until ~t=2s).
        # Harvest demos stay at default lead=0 (a=0.15 or duration < 15s).
        e['draw_lead'] = float(draw_dur) + 2.05
    if sea_only:
        e['sea_only'] = True
    e['terrestrial_crossings'] = [tuple(sorted(p)) for p in _crossing_keys(terrestrial_crossings)]
    if mute_countries:
        from .boundary import country_rings
        rings = []
        for name in mute_countries:
            rings.extend(country_rings(name))
        e['rings'] = rings
    if mute is not None:
        e['mute'] = bool(mute)
    if faction_fill is not None:
        e['faction_fill'] = bool(faction_fill)
    if orthogonal is not None:
        e['orthogonal'] = bool(orthogonal)
    if traveler is not None:
        e['traveler'] = traveler
    if cut_label_size is not None:
        e['cut_label_size'] = int(cut_label_size)
    if cut_label_col is not None:
        e['cut_label_col'] = tuple(cut_label_col)
    if cut_label_stroke is not None:
        e['cut_label_stroke'] = int(cut_label_stroke)
    if offshore_km:
        e['offshore_km'] = float(offshore_km)
    if node_windows is not None:
        e['node_windows'] = {str(k): [[float(w[0]), float(w[1])] for w in v]
                             for k, v in dict(node_windows).items()}
    if pulses_per_link is not None:
        e['pulses_per_link'] = int(pulses_per_link)
    if pulse_max is not None:
        e['pulse_max'] = int(pulse_max)
    return e


def node_visible(e, nid, t):
    """Pin/label lifetime for a network node — shared by draw, layout and QC.

    With e['node_windows'] (beat-scoped, set by the story compiler) a node is
    only on screen inside its windows, plus the cut node from the cut-label
    time until the cut callout fades. Without windows: legacy whole-video
    pins for label_set nodes (approved harvest stills unchanged).
    """
    cut = e.get('cut') or {}
    cut_id = cut.get('id')
    wins = e.get('node_windows')
    if wins is None:
        if nid in set(e.get('labels') or []):
            return True
        return nid == cut_id and t >= float(cut.get('t', e['b'] + 99))
    for a, b in wins.get(str(nid)) or []:
        if a - 1e-6 <= t <= b + 1e-6:
            return True
    if nid == cut_id:
        t0 = float(cut.get('label_t', cut.get('t', e['b'] + 99)))
        t1 = float(cut.get('until') if cut.get('until') is not None else e['b']) + 0.45
        return t0 - 1e-6 <= t <= t1
    return False


def link_geometry(e, view, t):
    """Visible link polylines at t, exactly as draw() strokes them.

    Returns dict(ew=[(id, Q)], ns=[(id, Q)], dead=[(id, Q, vis)], cut_u).
    Shared with the route-on-land gate so QC checks the drawn pixels.
    """
    nodes_by_id = {n.get('id') or n.get('name'): n for n in e['nodes']}
    cut = e.get('cut') or {}
    cut_id = cut.get('id')
    cut_t = cut.get('t', e['b'] + 99)
    cut_u = ease_out(min(1.0, (t - cut_t) / 0.55)) if t >= cut_t else 0.0
    draw_dur = e.get('draw_dur', 2.4)
    links = e['links']
    nL = max(1, len(links))
    ortho = e.get('orthogonal', True)
    out = {'ew': [], 'ns': [], 'dead': [], 'cut_u': cut_u}
    for i, lk in enumerate(links):
        try:
            a_ll, b_ll = _link_ll(nodes_by_id, lk)
        except KeyError:
            continue
        raw = lk.get('path') or lk.get('_sea')
        if raw and len(raw) >= 2:
            gc = [(float(p[0]), float(p[1])) for p in raw]
        else:
            gc = great_circle(a_ll[0], a_ll[1], b_ll[0], b_ll[1], n=48)
        pts = project_path(view, gc)
        stagger = e['a'] + 0.15 + (i / nL) * 1.1 - float(e.get('draw_lead') or 0)
        ns = bool(ortho) and abs(b_ll[1] - a_ll[1]) >= abs(b_ll[0] - a_ll[0])
        if ns:
            stagger = stagger + 0.80  # Bible M2: second group 0.80s later
        u = ease((t - stagger) / draw_dur)
        if u <= 0:
            continue
        lid = lk.get('id') or f"{lk.get('a')}-{lk.get('b')}"
        dead = (lk.get('a') == cut_id or lk.get('b') == cut_id) and cut_u > 0
        Q = partial(pts, u)
        if dead:
            vis = max(0.0, 1.0 - cut_u)
            if vis <= 0.02:
                continue
            out['dead'].append((lid, Q, vis))
        elif len(Q) >= 2:
            # skip very short traces so they don't read as cyan edge stubs
            sl = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(Q, Q[1:]))
            if sl >= 14:
                out['ns' if ns else 'ew'].append((lid, Q))
    return out


def _emit(e, host):
    if host is not None:
        host.append(e); return e
    try:
        import anim
        return anim._add(**e)
    except Exception:
        return e

def _node_xy(view, nodes):
    out = {}
    for n in nodes:
        nid = n.get('id') or n.get('name')
        out[nid] = (view(n['lon'], n['lat']), n)
    return out

def _link_ll(nodes_by_id, lk):
    a, b = lk['a'], lk['b']
    if isinstance(a, (list, tuple)):
        a_ll = (a[0], a[1])
    else:
        n = nodes_by_id[a]; a_ll = (n['lon'], n['lat'])
    if isinstance(b, (list, tuple)):
        b_ll = (b[0], b[1])
    else:
        n = nodes_by_id[b]; b_ll = (n['lon'], n['lat'])
    return a_ll, b_ll


def Corridor(a_id, b_id, a, b, host=None, distance_at=5.6, show_names=True,
             a_ll=None, b_ll=None, end_pin='teardrop', distance_units='km',
             line_w=11, distance_text=None, end_pin_d=None, distance_fs=None,
             start_pin_h=None, line_end_ll=None, mark_land=True,
             distance_off=None, distance_xy=None):
    """Straight corridor + red map pins + land-crossing X marks (GGT 6yqQ2N7Yy1Q).

    Pass a_ll/b_ll=(lon,lat) to use a measured ref endpoint instead of a
    named landing city. end_pin='target' draws the large Antarctic-style
    location disc used on 6yqQ t12.
    """
    cities = load_json('landing_cities.json')['cities']

    def _node(i, ident, ll):
        if ll is not None:
            lon, lat = float(ll[0]), float(ll[1])
            return dict(id=ident, name=ident.replace('_', ' ').title(),
                        lon=lon, lat=lat)
        if ident not in cities:
            raise KeyError(f'unknown landing city {ident!r}')
        n = dict(cities[ident])
        n['id'] = ident
        return n

    na, nb = _node(0, a_id, a_ll), _node(1, b_id, b_ll)
    nodes = [na, nb]
    links = [{'id': f"{na['id']}_{nb['id']}", 'a': na['id'], 'b': nb['id']}]
    e = Network(nodes, links, a, b, cut=None, labels=[na['id'], nb['id']], host=None)
    e['grammar'] = 'straight_corridor'
    e['mute'] = False
    e['faction_fill'] = False
    e['orthogonal'] = False
    e['distance_at'] = distance_at
    e['show_names'] = bool(show_names)
    e['end_pin'] = end_pin
    e['distance_units'] = distance_units
    e['line_w'] = int(line_w)
    e['distance_text'] = distance_text
    if end_pin_d is not None:
        e['end_pin_d'] = int(end_pin_d)
    if distance_fs is not None:
        e['distance_fs'] = int(distance_fs)
    if start_pin_h is not None:
        e['start_pin_h'] = int(start_pin_h)
    if line_end_ll is not None:
        e['line_end_ll'] = (float(line_end_ll[0]), float(line_end_ll[1]))
    e['mark_land'] = bool(mark_land)
    if distance_off is not None:
        e['distance_off'] = float(distance_off)
    if distance_xy is not None:
        e['distance_xy'] = (float(distance_xy[0]), float(distance_xy[1]))
    return _emit(e, host)


def _teardrop_pin(h=88):
    w = max(28, int(h * 0.62))
    im = Image.new('RGBA', (w, h + 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    r = w // 2 - 2
    cx, cy = w / 2, r + 3
    red, dark = (220, 36, 36, 255), (170, 18, 18, 255)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=red, outline=dark, width=3)
    tip = (cx, h - 1)
    d.polygon([(cx - r + 1, cy + r * 0.25), (cx + r - 1, cy + r * 0.25), tip], fill=red)
    ir = max(5, int(r * 0.42))
    d.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=(255, 255, 255, 255))
    return im


def _target_pin(d=220):
    """6yqQ t12 Antarctic badge: large red disc + white Lucide map-pin (ISC)."""
    from pathlib import Path as _P
    import numpy as _np
    S = int(d) + 28
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    cx = cy = S / 2.0
    r = d / 2.0
    # soft drop shadow
    dr.ellipse([cx - r + 6, cy - r + 10, cx + r + 6, cy + r + 10], fill=(0, 0, 0, 90))
    im = im.filter(ImageFilter.GaussianBlur(6))
    dr = ImageDraw.Draw(im)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(230, 28, 32, 255))
    # White map-pin from the vendored Lucide ISC glyph (assets/icons/system/map_pin.png).
    pin_path = _P(__file__).resolve().parents[1] / 'assets' / 'icons' / 'system' / 'map_pin.png'
    glyph = None
    if pin_path.is_file():
        src = Image.open(pin_path).convert('RGBA')
        arr = _np.asarray(src)
        # House disc is a white circle + red ring + dark pin on a black
        # field. Keep only the opaque dark pin in the centre.
        lum = (arr[:, :, 0].astype(_np.float32) * 0.3
               + arr[:, :, 1].astype(_np.float32) * 0.59
               + arr[:, :, 2].astype(_np.float32) * 0.11)
        a = _np.where((lum < 80) & (arr[:, :, 3] > 200),
                      arr[:, :, 3], 0).astype(_np.uint8)
        ys, xs = _np.where(a > 40)
        if len(xs) > 20:
            y0, y1 = int(ys.min()), int(ys.max()) + 1
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            crop_a = a[y0:y1, x0:x1]
            g = _np.zeros((y1 - y0, x1 - x0, 4), _np.uint8)
            # Fill the teardrop body (Lucide ships the outline; the ref is a
            # solid white pin). Seed just below the inner hole.
            fill = crop_a > 40
            h0, w0 = fill.shape
            seed = (h0 * 2 // 3, w0 // 2)
            vis = _np.zeros_like(fill)
            stack = [seed]
            while stack:
                y, x = stack.pop()
                if y < 0 or x < 0 or y >= h0 or x >= w0 or vis[y, x] or fill[y, x]:
                    continue
                vis[y, x] = True
                stack.extend(((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)))
            # vis is the interior (and the hole if the seed leaked). The hole
            # is the top-centre empty region — keep it open: only take the
            # component whose centroid is in the lower 70%.
            body = vis
            crop_a = _np.maximum(crop_a, body.astype(_np.uint8) * 255)
            g = _np.zeros((h0, w0, 4), _np.uint8)
            g[:, :, 0] = 255
            g[:, :, 1] = 255
            g[:, :, 2] = 255
            g[:, :, 3] = crop_a
            glyph = Image.fromarray(g, 'RGBA')
    if glyph is not None:
        tw = max(8, int(r * 1.05))
        th = int(tw * glyph.height / max(1, glyph.width))
        glyph = glyph.resize((tw, th), Image.LANCZOS)
        im.alpha_composite(glyph, (int(cx - tw / 2), int(cy - th / 2 + r * 0.02)))
    else:
        # fallback: drawn teardrop (own work) if the Lucide file is missing
        pr = r * 0.36
        dr.ellipse([cx - pr, cy - pr * 1.25, cx + pr, cy + pr * 0.55], fill=(255, 255, 255, 255))
        tip_y = cy + r * 0.46
        dr.polygon([(cx - pr * 0.78, cy + pr * 0.10),
                    (cx + pr * 0.78, cy + pr * 0.10),
                    (cx, tip_y)], fill=(255, 255, 255, 255))
        ir = r * 0.14
        dr.ellipse([cx - ir, cy - ir * 1.05, cx + ir, cy + ir * 0.55], fill=(230, 28, 32, 255))
    return im


def _x_mark(size=78, col=(230, 18, 18, 255), w=18):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    p = 6
    d.line([(p, p), (size - p, size - p)], fill=col, width=w)
    d.line([(size - p, p), (p, size - p)], fill=col, width=w)
    return im


def _haversine_km(a_ll, b_ll):
    lon1, lat1, lon2, lat2 = map(math.radians, (a_ll[0], a_ll[1], b_ll[0], b_ll[1]))
    dlon, dlat = lon2 - lon1, lat2 - lat1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2 * math.asin(min(1.0, math.sqrt(h)))


def _interior_land_frac(path, start, end, exempt_km=10.0):
    """Land fraction of a sea path, ignoring ~10 km coastal landings."""
    from .searoute import is_ocean
    interior = []
    for p in path or []:
        if _haversine_km(p, start) < exempt_km or _haversine_km(p, end) < exempt_km:
            continue
        interior.append(p)
    if len(interior) < 4:
        return 0.0
    wet = sum(1 for p in interior if is_ocean(float(p[0]), float(p[1])))
    return 1.0 - wet / float(len(interior))


def _land_crossings(a_ll, b_ll, n=90):
    """Midpoints of contiguous land runs along the interpolated corridor."""
    from .searoute import is_ocean
    lon1, lat1 = a_ll[0], a_ll[1]
    lon2, lat2 = b_ll[0], b_ll[1]
    dlo = lon2 - lon1
    if dlo > 180:
        lon2 -= 360
    elif dlo < -180:
        lon2 += 360
    samples = []
    for i in range(n + 1):
        u = i / n
        lon = lon1 + (lon2 - lon1) * u
        if lon > 180:
            lon -= 360
        elif lon < -180:
            lon += 360
        lat = lat1 + (lat2 - lat1) * u
        try:
            land = not is_ocean(lon, lat)
        except Exception:
            land = False
        samples.append((u, lon, lat, land))
    runs, i = [], 0
    while i < len(samples):
        if not samples[i][3]:
            i += 1
            continue
        j = i
        while j < len(samples) and samples[j][3]:
            j += 1
        # skip tiny coastal clips and the endpoint pins themselves
        if j - i >= 3 and not (i == 0 or j == len(samples)):
            mid = samples[(i + j - 1) // 2]
            runs.append((mid[1], mid[2]))
        i = j
    return runs[:6]


def _draw_straight_corridor(fr, view, e, t, al):
    """GGT 6yqQ grammar: straight line, red teardrop pins, red X on land crossings."""
    from .style import is_copy
    nodes = e['nodes']
    if len(nodes) < 2:
        return
    a_ll = (nodes[0]['lon'], nodes[0]['lat'])
    b_ll = (nodes[1]['lon'], nodes[1]['lat'])
    line_b = e.get('line_end_ll') or b_ll
    p0, p1 = view(*a_ll), view(*line_b)
    col = (255, 224, 17) if is_copy() else CYAN
    d = ImageDraw.Draw(fr, 'RGBA')
    lw = int(e.get('line_w') or 11)
    # Thin copy lines (t5) must stay a clean yellow stroke near the ref
    # width; a lw+5 dark under-stroke made them look thick and beaded.
    # Thicker lines (t12) keep the original under-stroke.
    if lw <= 4:
        # Supersampled yellow stroke with a soft halo, no dark under-stroke.
        s = 2
        ov = Image.new('RGBA', (W * s, H * s), (0, 0, 0, 0))
        d2 = ImageDraw.Draw(ov)
        q0, q1 = (p0[0] * s, p0[1] * s), (p1[0] * s, p1[1] * s)
        d2.line([q0, q1], fill=(255, 230, 80, int(160 * al)), width=(lw + 2) * s)
        d2.line([q0, q1], fill=col + (int(255 * al),), width=max(2, lw) * s)
        fr.alpha_composite(ov.resize((W, H), Image.Resampling.LANCZOS))
    else:
        d.line([p0, p1], fill=(30, 24, 8, int(180 * al)), width=lw + 5)
        d.line([p0, p1], fill=col + (int(240 * al),), width=lw)
    if e.get('mark_land', True):
        for lon, lat in _land_crossings(a_ll, b_ll):
            x, y = view(lon, lat)
            paste(fr, _x_mark(), x, y, al, 1.0)
    start_pin = _teardrop_pin(int(e.get('start_pin_h') or 88))
    end_kind = e.get('end_pin') or 'teardrop'
    end_pin = _target_pin(int(e.get('end_pin_d') or 280)) if end_kind == 'target' else start_pin
    for i, n in enumerate(nodes):
        pin = end_pin if (i == 1 and end_kind == 'target') else start_pin
        x, y = view(n['lon'], n['lat'])
        # teardrop tip sits on the point; the target disc is centred on it
        oy = 0 if (i == 1 and end_kind == 'target') else -pin.height * 0.42
        paste(fr, pin, x, y + oy, al, 1.0)
        if e.get('show_names', True):
            name = n.get('name') or n.get('id', '')
            labels.propose(name, x, y + 28, col=WHITE, size=34, stroke=6,
                           kind='node', priority=700, ax=x, ay=y)
    dist_at = e.get('distance_at')
    if dist_at is not None and t >= float(dist_at):
        km = _haversine_km(a_ll, b_ll)
        miles = km / 1.609344
        units = e.get('distance_units') or 'km'
        if e.get('distance_text'):
            txt = str(e['distance_text'])
        elif units == 'mi_km':
            txt = f"{miles:,.0f} mi ({km:,.0f} km)"
        elif units == 'mi':
            txt = f"{miles:,.0f} mi"
        else:
            txt = f"{km:,.0f} km"
        fs = int(e.get("distance_fs") or 28)
        if e.get('distance_text') and '(' in txt and ')' in txt and '\n' not in txt:
            head, rest = txt.split('(', 1)
            lines = [head.strip(), '(' + rest.strip()]
        else:
            lines = [ln for ln in txt.split('\n') if ln] or [txt]
        from modules.extras import MONTSERRAT_BOLD
        sprites = [text_sprite(ln, size=fs if i == 0 else max(22, int(fs * 0.72)),
                               col=WHITE, stroke=3, font_path=MONTSERRAT_BOLD, weight=700,
                               shadow=dict(dx=2, dy=3, blur=3, alpha=180))
                   for i, ln in enumerate(lines)]
        gap = 6
        tw = max(s.width for s in sprites)
        th = sum(s.height for s in sprites) + gap * (len(sprites) - 1)
        stacked = Image.new('RGBA', (tw, th), (0, 0, 0, 0))
        yy = 0
        for s in sprites:
            stacked.alpha_composite(s, ((tw - s.width) // 2, yy))
            yy += s.height + gap
        spr = stacked
        mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]
        L = math.hypot(dx, dy) or 1
        ang = math.degrees(math.atan2(dy, dx))
        rot = ang if -90 <= ang <= 90 else ang + 180
        off = float(e.get('distance_off') or 72)
        ax = mx + (-dy / L) * off
        ay = my + (dx / L) * off
        if e.get('distance_xy'):
            ax, ay = float(e['distance_xy'][0]), float(e['distance_xy'][1])
        spr_r = spr.rotate(-rot, expand=True, resample=Image.BILINEAR)
        paste(fr, spr_r, ax, ay, al, 1.0)
    # house 3D plane travels the corridor (ours; copy may show it too, softer)
    track = [p0, p1]
    frac = min(1.0, max(0.0, (t - e['a']) * 0.10))
    px = p0[0] + (p1[0] - p0[0]) * frac
    py = p0[1] + (p1[1] - p0[1]) * frac
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    if not is_copy():
        cache = e.setdefault('_plane', {})
        hbin = int(round(-ang / 8.0) * 8)
        spr = cache.get(hbin)
        if spr is None:
            spr = load_library_prop('airplane', height=int(0.14 * W), yaw=0, with_shadow=True)
            if spr is not None:
                spr = spr.rotate(hbin, expand=True, resample=Image.BILINEAR)
            cache[hbin] = spr
        if spr is not None:
            paste(fr, spr, px, py + live_float(t, amp=5.0, period=2.6, seed=4), al, 1.0)
            e['_plane_on'] = True



def _draw_cable_pulses(fr, segs, t, al, per_link=2, cap=None):
    """Glowing data pulses along sea-routed cables (no vehicle icon).

    per_link / cap thin the cream dots (they read as extra labels at 270p).
    """
    if cap is not None:
        segs = sorted(segs, key=lambda Q: -sum(
            math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(Q, Q[1:])))
        segs = segs[:max(0, int(cap) // max(1, int(per_link)))]
    for si, Q in enumerate(segs):
        if len(Q) < 2:
            continue
        for k in range(max(0, int(per_link))):
            frac = ((t * 0.11) + si * 0.13 + k * (0.94 / max(1, int(per_link)))) % 1.0
            px, py, dx, dy = point_along(Q, frac)
            glow = soft_disc(24, (255, 252, 230), (255, 214, 70), ring_w=3)
            paste(fr, glow, px, py, al * 0.85, 1.0)
            core = soft_disc(11, (255, 255, 255), (255, 236, 170), ring_w=2)
            paste(fr, core, px, py, al, 1.0)


def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.35, 0.25)
    if al <= 0:
        return
    if e.get('grammar') == 'straight_corridor':
        _draw_straight_corridor(fr, view, e, t, al)
        return
    nodes = e['nodes']
    nodes_by_id = {n.get('id') or n.get('name'): n for n in nodes}
    cut = e.get('cut') or {}
    cut_id = cut.get('id')
    cut_t = cut.get('t', e['b'] + 99)
    cut_until = cut.get('until')
    cut_label_t = cut.get('label_t', cut_t)
    try:
        cut_label_t = float(cut_label_t)
    except (TypeError, ValueError):
        cut_label_t = cut_t
    cut_u = 0.0
    if t >= cut_t:
        cut_u = ease_out(min(1.0, (t - cut_t) / 0.55))
    cut_lab_u = 0.0
    if t >= cut_label_t:
        fade_in = ease_out(min(1.0, (t - cut_label_t) / 0.55))
        fade_out = 1.0
        if cut_until is not None:
            fade_out = 1.0 - ease(min(1.0, max(0.0, (t - float(cut_until)) / 0.45)))
        cut_lab_u = fade_in * fade_out

    draw_dur = e.get('draw_dur', 2.4)
    if e.get('mute', True):
        from . import boundary
        rings = e.get('rings') or boundary.country_rings('Egypt')
        boundary.mute_outside(fr, view, rings, desat=0.90, dim=0.48, alpha=al, outline=4)
        if e.get('faction_fill', True):
            boundary.fill_rings(fr, view, rings, (163, 0, 2),
                                alpha=0.62 * al, outline=4)
    d = ImageDraw.Draw(fr, 'RGBA')
    xy = _node_xy(view, nodes)

    geo = link_geometry(e, view, t)
    live_ew = [Q for _, Q in geo['ew']]
    live_ns = [Q for _, Q in geo['ns']]
    dead_segs = [(Q, vis) for _, Q, vis in geo['dead']]

    from .style import is_copy
    if is_copy():
        # Stage A: single yellow corridor colour (GGT 6yqQ2N7Yy1Q t=5/12)
        YEL = (255, 224, 17)
        glow_lines(fr, live_ew + live_ns, YEL, 12, blur=7, extra=18, alpha=int(140 * al))
        d = ImageDraw.Draw(fr, 'RGBA')
        for Q in live_ew + live_ns:
            thick_line(d, Q, YEL + (int(230 * al),), 12, outline=True)
    else:
        glow_lines(fr, live_ew, CYAN, 12, blur=7, extra=18, alpha=int(140 * al))
        glow_lines(fr, live_ns, AMBER, 12, blur=7, extra=18, alpha=int(140 * al))
        d = ImageDraw.Draw(fr, 'RGBA')
        for Q in live_ew:
            thick_line(d, Q, CYAN + (int(230 * al),), 12, outline=True)
        for Q in live_ns:
            thick_line(d, Q, AMBER + (int(230 * al),), 12, outline=True)
    for Q, vis in dead_segs:
        col = (int(CYAN[0] + (RED[0] - CYAN[0]) * cut_u),
               int(CYAN[1] + (RED[1] - CYAN[1]) * cut_u),
               int(CYAN[2] + (RED[2] - CYAN[2]) * cut_u),
               int(230 * al * vis))
        _dashed(d, Q, col, max(6, int(10 * (1 - 0.35 * cut_u))), t * 90, on=16, off=10)

    # NODE_WEIGHT: big red ring pins, D 90–130 px (default 110)
    node_d = float(e.get('node_d') or 110)
    node_d = max(90.0, min(130.0, node_d))
    r = node_d / 2.0
    label_set = set(e.get('labels') or [])
    label_at = float(e.get('label_at') or (e['a'] + 1.25))  # after hook land + 0.25
    candidates = []
    for nid, (p, n) in xy.items():
        x, y = p
        if not (-80 <= x <= W + 80 and -80 <= y <= H + 80):
            continue
        is_cut = (nid == cut_id)
        name = n.get('name') or nid.replace('_', ' ').title()
        if not node_visible(e, nid, t):
            continue
        pin_t0 = e['a'] + 0.15
        nal, nsc = env(t, pin_t0, e['b'], 0.25, 0.2)
        if nal <= 0:
            continue
        yb = y + live_float(t, amp=3.0, period=2.9, seed=hash(nid) % 7)
        cut_label = f"{name} cut" if (is_cut and cut_lab_u > 0.05) else None
        rr = r * nsc
        fill, ring, rw = (255, 236, 230), (200, 30, 30), 8
        if is_cut and t >= cut_t and cut_u > 0:
            # pop out over 0.25 s then hold the scar
            pop = min(1.0, (t - cut_t) / 0.25)
            flash = math.sin(min(1.0, pop) * math.pi)
            rr = r * (1 - 0.25 * cut_u) + 14 * flash * (1 - 0.4 * cut_u)
            fill = (255, int(80 + 140 * (1 - cut_u)), int(80 * (1 - cut_u)))
            ring = RED
            nal *= (1 - 0.10 * cut_u)
        # glow ≈ 1.4× D
        glow = soft_disc(rr * 1.4, ring, ring, ring_w=2)
        paste(fr, glow, x, yb, nal * al * 0.45, 1.0)
        spr = soft_disc(rr, fill, ring, ring_w=rw)
        paste(fr, spr, x, yb, nal * al, 1.0)
        # inner rising-sun disc
        inner = soft_disc(max(8, rr * 0.38), (200, 30, 30), (255, 220, 220), ring_w=2)
        paste(fr, inner, x, yb, nal * al, 1.0)
        # every pin is a keep-out for labels: a cut callout must not print over
        # the next city's disc (the zoomed Suez / Port Said overlap)
        labels.reserve((x - rr * 1.15, yb - rr * 1.15, x + rr * 1.15, yb + rr * 1.15),
                       margin=6.0, owner=nid)
        # After the cut callout fades, do not fall back to the bare city name
        # (that leftover "Jeddah" was still colliding with nodes when zoomed out).
        if e.get('node_windows') is not None:
            want_label = bool(cut_label) or not is_cut
        else:
            want_label = bool(cut_label) or (nid in label_set and t >= label_at)
        hide_spec = e.get('hide_labels') or []
        ldx, ldy = 0.0, 0.0
        if want_label and hide_spec:
            nl = (name or nid).lower().replace('_', ' ')
            hidden_now = False
            for h in hide_spec:
                key = str(h.get('name') or h.get('id') or '').lower().replace('_', ' ')
                if key and (key == nl or key == str(nid).lower() or key in nl or nl in key):
                    if float(h.get('a') or 0) - 1e-6 <= t <= float(h.get('b') or 0) + 1e-6:
                        if h.get('dxy'):
                            ldx, ldy = float(h['dxy'][0]), float(h['dxy'][1])
                        else:
                            hidden_now = True
            if hidden_now:
                want_label = False
        if want_label:
            lab = cut_label if cut_label else name
            pri = 500 if cut_label else int(400 - abs(x - W / 2) / 8 - abs(y - H / 2) / 8)
            if cut_label:
                cut_fs = int(e.get('cut_label_size') or 36)
                cut_col = tuple(e.get('cut_label_col') or RED)
                y_lab = yb + rr + max(30, int(cut_fs * 0.55)) + ldy
                candidates.append((pri, lab, x + ldx, y_lab, cut_col, yb, cut_fs,
                                   int(e.get('cut_label_stroke') or 2), nid))
            else:
                candidates.append((pri, lab, x + ldx, yb + rr + 30 + ldy, WHITE, yb, 36, 2, nid))
    for item in candidates:
        pri, lab, x, y, col, ay = item[:6]
        size = item[6] if len(item) > 6 else 36
        stroke = item[7] if len(item) > 7 else 2
        labels.propose(lab, x, y, col=col, size=size, stroke=stroke, kind='node',
                       priority=pri, ax=x, ay=ay, owner=item[8] if len(item) > 8 else None)

    # Traveller on live links. Default remains the library plane so approved
    # network stills do not change. Hidden-network cables set traveler='pulse'.
    live_segs = live_ew + live_ns
    traveler = str(e.get('traveler') or 'plane')
    if traveler == 'pulse' and live_segs:
        _draw_cable_pulses(fr, live_segs, t, al,
                           per_link=int(e.get('pulses_per_link') or 2),
                           cap=e.get('pulse_max'))
    elif traveler == 'plane' and live_segs:
        track = max(live_segs, key=lambda Q: sum(
            math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(Q, Q[1:])) if len(Q) > 1 else 0)
        if len(track) >= 2:
            frac = ((t - e['a']) * 0.12) % 1.0
            px, py, dx, dy = point_along(track, frac)
            ang = math.degrees(math.atan2(dy, dx))
            heading = -ang
            hbin = int(round(heading / 8.0) * 8)
            cache = e.setdefault('_plane', {})
            spr = cache.get(hbin)
            if spr is None:
                hgt = int(0.16 * W)
                spr = load_library_prop('airplane', height=hgt, yaw=0, with_shadow=True)
                if spr is not None:
                    spr = spr.rotate(hbin, expand=True, resample=__import__('PIL').Image.BILINEAR)
                cache[hbin] = spr
            if spr is not None:
                bob = live_float(t, amp=6.0, period=2.6, seed=4)
                paste(fr, spr, px, py + bob, al, 1.0)
                e['_plane_on'] = True


def _dotted(d, pts, col, radius=5.5, phase=0.0, spacing=22):
    """Round dots along a polyline (Brazil Cape green route)."""
    if len(pts) < 2:
        return
    spacing = max(float(spacing), 1.0)
    rad = float(radius)
    acc = float(phase) % spacing
    for p, q in zip(pts, pts[1:]):
        dx, dy = q[0] - p[0], q[1] - p[1]
        L = math.hypot(dx, dy)
        if L < 1e-6:
            continue
        t0 = 0.0
        while t0 < L:
            need = spacing - acc
            step = min(L - t0, need)
            t0 += step
            acc += step
            if acc >= spacing - 1e-6:
                u = t0 / L
                x = p[0] + dx * u
                y = p[1] + dy * u
                d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=col)
                acc = 0.0

def _dashed(d, pts, col, w, phase, on=16, off=12):
    if len(pts) < 2:
        return
    acc = phase % (on+off); draw_on = acc < on; acc = acc if draw_on else acc-on
    seg = [pts[0]]
    for p,q in zip(pts, pts[1:]):
        L = math.hypot(q[0]-p[0], q[1]-p[1]); s0 = 0.0
        while s0 < L:
            step = min(L-s0, (on if draw_on else off)-acc)
            s1 = s0+step
            pt = (p[0]+(q[0]-p[0])*s1/max(L,1e-9), p[1]+(q[1]-p[1])*s1/max(L,1e-9))
            if draw_on: seg.append(pt)
            acc += step; s0 = s1
            if acc >= (on if draw_on else off):
                if draw_on and len(seg)>1:
                    d.line(seg, fill=col, width=w, joint='curve')
                draw_on = not draw_on; acc = 0; seg = [pt]
    if draw_on and len(seg)>1:
        d.line(seg, fill=col, width=w, joint='curve')

def _flow_ticks(d, pts, col, w, phase, spacing=80):
    if len(pts) < 2:
        return
    total = 0.0
    lens = []
    for p,q in zip(pts, pts[1:]):
        l = math.hypot(q[0]-p[0], q[1]-p[1]); lens.append(l); total += l
    if total < 8:
        return
    pos = phase % spacing
    while pos < total:
        acc = 0.0
        for (p,q), l in zip(zip(pts, pts[1:]), lens):
            if acc+l >= pos and l > 0:
                u = (pos-acc)/l
                x = p[0]+(q[0]-p[0])*u; y = p[1]+(q[1]-p[1])*u
                dx, dy = q[0]-p[0], q[1]-p[1]
                L = math.hypot(dx,dy) or 1
                nx, ny = dx/L, dy/L
                d.line([(x-6*nx, y-6*ny), (x+6*nx, y+6*ny)], fill=col, width=w)
                break
            acc += l
        pos += spacing
