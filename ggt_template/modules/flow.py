"""Route / Flow Engine — multi-route volume-weighted animated arrows.
Playlist fit: Global Flows, Global Chokepoints.

Volumes come from EIA World Oil Transit Chokepoints Table 1 (US government, public domain).
Waypoints are Natural Earth populated places. Paths are sea-routed between
those named places (ocean A* + canal hops), not surveyed TSS lanes.
"""
from __future__ import annotations
import math
from PIL import ImageDraw
from .core import (AMBER, AMBER_HOT, WHITE, RED, CYAN, INK, W, H, env, ease,
                   great_circle, partial, project_path, thick_line, soft_disc,
                   paste, text_sprite, load_json, load_library_prop, point_along)
from .searoute import sea_chain
from . import labels
from . import boundary
from . import extras

KIND = 'factory_flow'

def _tint_galleon(spr):
    """The library pirate sprite is an unpainted white clay render.
    Recolor hull brown / sails cream so it reads like the ref galleon."""
    import numpy as np
    from PIL import Image
    a = np.asarray(spr).astype(np.float32)
    rgb, al = a[:, :, :3], a[:, :, 3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    # White clay sits at lum ~180–255, so a wide 70–200 ramp painted
    # everything cream. Multiply into brown, then lift only true highlights.
    brown = rgb * np.array([0.70, 0.44, 0.24], np.float32)
    highlight = np.clip((lum - 200.0) / 40.0, 0.0, 1.0)
    cream = np.array([248.0, 236.0, 214.0], np.float32)
    col = brown * (1.0 - highlight[:, :, None]) + cream * highlight[:, :, None]
    shade = np.clip(lum / 200.0, 0.45, 1.15)
    a[:, :, :3] = np.clip(col * shade[:, :, None], 0, 255)
    a[:, :, 3] = al
    return Image.fromarray(a.astype(np.uint8), 'RGBA')



def FlowRoutes(routes, a, b, year=2024, highlight=None, host=None, txt='flow'):
    """routes: [{id,name,waypoints:[(lon,lat)|id], volume, chokepoints:[{name,lon,lat}]}]
    year selects EIA column when volume_key is used via from_eia_data().
    """
    from .style import is_copy
    # Ref paints ships and dashes over the cloud plate (t30 Atlantic dashes
    # stay visible). Copy follows that stack so the ship is not washed out
    # by the hole-edge fade.
    e = dict(kind=KIND, routes=list(routes), a=a, b=b, year=year,
             highlight=highlight, txt=txt, layer='top' if is_copy() else 'over')
    pts = []
    for r in routes:
        for wp in r.get('waypoints') or []:
            if isinstance(wp, dict):
                pts.append((wp['lon'], wp['lat']))
            elif isinstance(wp, (list, tuple)) and len(wp)>=2 and not isinstance(wp[0], str):
                pts.append((wp[0], wp[1]))
    e['pts'] = pts
    return _emit(e, host)

def from_eia_data(a, b, year=2024, highlight='hormuz', route_ids=None, host=None, route_stops=None):
    cities = load_json('cities_all_used.json')['cities']
    marine = load_json('marine_places.json')['places']
    eia = load_json('eia_chokepoints.json')
    spec = load_json('flow_routes.json')['routes']
    years = eia['years']
    # 2024 is index 4
    try:
        yi = years.index(year)
    except ValueError:
        yi = years.index(str(year)) if str(year) in years else 4
    routes = []
    for r in spec:
        if route_ids and r['id'] not in route_ids:
            continue
        wps = []
        for cid in r['waypoints']:
            c = cities.get(cid)
            if not c:
                continue
            wps.append({'id': cid, 'name': c['name'], 'lon': c['lon'], 'lat': c['lat']})
            if route_stops and route_stops.get(r['id']) == cid:
                break
        series = eia['series'][r['volume_key']]
        vol = series['values'][yi]
        volume_by_year = {}
        for y, val in zip(years, series['values']):
            try:
                volume_by_year[int(y)] = val
            except (TypeError, ValueError):
                volume_by_year[y] = val
        place_to_series = {'suez_canal':'suez_sumed','panama_canal':'panama'}
        chs = []
        for ck in r.get('chokepoints') or []:
            pl = marine.get(ck)
            if not pl:
                continue
            sk = ck if ck in eia['series'] else place_to_series.get(ck)
            ch_vol = eia['series'][sk]['values'][yi] if sk else None
            ch_by = {}
            if sk:
                for y, val in zip(years, eia['series'][sk]['values']):
                    try:
                        ch_by[int(y)] = val
                    except (TypeError, ValueError):
                        ch_by[y] = val
            chs.append({'id': ck, 'name': pl['name'], 'lon': pl['lon'], 'lat': pl['lat'],
                        'volume': ch_vol, 'volume_by_year': ch_by})
        routes.append(dict(id=r['id'], name=r['name'], waypoints=wps, volume=vol,
                           volume_by_year=volume_by_year,
                           unit='million b/d', volume_name=series['name'],
                           role=r.get('role'), chokepoints=chs, volume_key=r['volume_key']))
    return FlowRoutes(routes, a, b, year=year, highlight=highlight, host=host)

def _emit(e, host):
    if host is not None:
        host.append(e); return e
    try:
        import anim
        return anim._add(**e)
    except Exception:
        return e

def _route_ll(r):
    out = []
    for wp in r['waypoints']:
        if isinstance(wp, dict):
            out.append((wp['lon'], wp['lat']))
        else:
            out.append((wp[0], wp[1]))
    return out

def _gc_chain(lls, n_seg=24):
    """Legacy name: now sea-routes between waypoints so paths stay over water."""
    return sea_chain(lls, n_seg=n_seg)

def _keyed(pairs, t, default=None):
    cur = default
    for tt, val in sorted(pairs or [], key=lambda kv: kv[0]):
        if t >= tt:
            cur = val
    return cur

def _vol_for(r, year):
    by = r.get('volume_by_year') or {}
    if year in by:
        return by[year]
    try:
        if int(year) in by:
            return by[int(year)]
    except (TypeError, ValueError):
        pass
    return r.get('volume')


def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.3, 0.2)
    if al <= 0:
        return
    year = _keyed(e.get('year_at'), t, e.get('year'))
    highlight = _keyed(e.get('highlight_at'), t, e.get('highlight'))
    routes = e['routes']
    vols = [max(0.0, float(_vol_for(r, year) or 0)) for r in routes]
    vmax = max(vols) if vols else 1.0
    # SEQUENTIAL_LIGHTUP: tint named sea regions as the leading head crosses
    _seq_lightup(fr, view, e, t, al)
    d = ImageDraw.Draw(fr, 'RGBA')
    order = sorted(range(len(routes)), key=lambda i: vols[i])
    ship_track = None
    ship_tracks = []
    for i in order:
        r = routes[i]
        lls = _route_ll(r)
        if len(lls) < 2:
            continue
        from .style import is_copy
        if is_copy():
            # Stage A: draw the authored polyline. sea_chain invented extra
            # Florida/Asia hops that read as a second dashed line.
            path = lls
        else:
            path = r.get('_sea')
            if path is None:
                path = _gc_chain(lls)
                r['_sea'] = path
        pts = project_path(view, path)
        # draw progress is always from the element's original start — never restart on a year change
        stagger = _stagger(e, i)
        u = ease((t - stagger) / 2.8)
        if u <= 0:
            continue
        Q = partial(pts, u)
        vol = vols[i]
        w = int(6 + 24 * (vol / vmax) ** 0.7)
        hot = (r.get('role') == 'alternate_cape' and (year == 2024 or highlight == 'cape_of_good_hope'))
        from .style import is_copy
        if is_copy():
            # Stage A: GGT Brazil `_t8ujQL3xnY` t=25 — dashed Cape (green) / Suez (orange)
            cape = bool(hot) or 'cape' in str(r.get('id') or r.get('role') or '')
            col = (46, 196, 72) if cape else (232, 140, 42)
            rgba = col + (int(230 * al),)
            from .network import _dashed, _dotted
            if cape:
                # Ref t=25: round green dots, ~11 px across, ending at India.
                _dotted(d, Q, rgba, radius=5.5, phase=t * 40, spacing=22)
            else:
                # Ref t=30: longer orange dashes across the Atlantic.
                _dashed(d, Q, rgba, 6, t * 40, on=18, off=14)
        else:
            col = AMBER_HOT if hot else AMBER
            rgba = col + (int(225 * al),)
            thick_line(d, Q, rgba, w, outline=True)
            _chevrons(d, Q, WHITE + (int(200 * al),), max(3, w // 3), t, i)
        ids = {ch.get('id') for ch in (r.get('chokepoints') or [])}
        packed = (Q if u >= 0.99 else Q, u, t, e['a'], r.get('ship_frac'))
        if is_copy():
            if r.get('ship_frac') is not None:
                ship_tracks.append(packed)
        elif highlight in ids or (ship_track is None and vol >= vmax):
            ship_track = packed

    # one figure: the highlighted chokepoint (word/number caps via labels.flush)
    seen = set()
    for r in routes:
        for ch in r.get('chokepoints') or []:
            cid = ch.get('id') or ch.get('name')
            if cid in seen:
                continue
            seen.add(cid)
            x, y = view(ch['lon'], ch['lat'])
            if not (-20 <= x <= W + 20 and 180 <= y <= 1500):
                continue
            on = (highlight is None) or (cid == highlight) or (highlight in (ch.get('id'), ch.get('name')))
            pulse = 1 + 0.12 * math.sin(t * 3.2)
            rad = (22 if on else 14) * pulse
            ring = soft_disc(rad, (255, 230, 200) if on else (240, 220, 190),
                             RED if on else AMBER, ring_w=4 if on else 3)
            paste(fr, ring, x, y, al * (1 if on else 0.55), 1.0)
            if on:
                nm = ch.get('name') or cid
                nm = nm.replace(' (derived meeting point)', '').replace(' (southern portal, Suez)', '')
                nm = nm.replace(' (corridor midpoint)', '')
                # short name only — the one allowed figure lives on the caliper
                # keep a single toponym (Hormuz / Suez / Cape) — WORDS cap + clarity
                toks = [w for w in nm.replace('Strait of ', '').replace('Cape of ', 'Cape ').split() if w]
                short = {'good': 'Cape', 'hope': 'Cape'}.get((toks[-1].lower() if toks else ''), None)
                if short is None:
                    if 'hormuz' in nm.lower() or (cid or '').startswith('hormuz'):
                        short = 'Hormuz'
                    elif 'suez' in nm.lower() or (cid or '').startswith('suez'):
                        short = 'Suez'
                    elif 'mandeb' in nm.lower() or 'mandab' in nm.lower():
                        short = 'Mandeb'
                    else:
                        short = toks[-1] if toks else str(cid)
                labels.propose(short, x, y + rad + 28, col=WHITE, size=36, stroke=2,
                               kind='choke', priority=80, ax=x, ay=y, figure=False)

    # after nodes so the number cannot paint under the disc
    _maybe_caliper(fr, view, e, t, highlight)

    tracks = ship_tracks if ship_tracks else ([ship_track] if ship_track else [])
    for ship_track in tracks:
        if not ship_track:
            continue
        Q, u, now, t0 = ship_track[:4]
        pin = ship_track[4] if len(ship_track) > 4 else None
        if len(Q) >= 2:
            # ride the drawn head, then keep cruising along the full path
            if pin is not None:
                frac = float(pin)
            else:
                frac = u if u < 0.995 else ((now - t0) * 0.07) % 1.0
            x, y, dx, dy = point_along(Q, frac)
            if pin is None and u >= 0.995:
                x, y, dx, dy = point_along(Q, ((now - t0) * 0.07) % 1.0)
            ang = math.degrees(math.atan2(dy, dx))
            yaw = 0 if abs(ang) < 30 or abs(abs(ang) - 180) < 30 else (45 if abs(abs(ang) - 45) < 40 or abs(abs(ang) - 135) < 40 else 90)
            heading = -ang
            hbin = int(round(heading / 8.0) * 8)
            cache = e.setdefault('_ship', {})
            spr = cache.get((yaw, hbin))
            if spr is None:
                from .style import is_copy
                # Ref sailing ship is clearly visible (~76 px). cargo_ship at
                # 42 px read as missing/tiny; use the library galleon instead.
                h_ship = 96 if is_copy() else 86
                ship_key = 'ship_pirate' if is_copy() else 'cargo_ship'
                spr = load_library_prop(ship_key, height=h_ship, yaw=yaw, with_shadow=True)
                if spr is None:
                    spr = load_library_prop('cargo_ship', height=h_ship, yaw=yaw, with_shadow=True)
                if spr is not None and is_copy() and ship_key == 'ship_pirate':
                    spr = _tint_galleon(spr)
                if spr is not None:
                    spr = spr.rotate(hbin, expand=True, resample=__import__('PIL').Image.BILINEAR)
                cache[(yaw, hbin)] = spr
            if spr is not None:
                paste(fr, spr, x, y, al, 1.0)
                e['_ship_on'] = True


def _chevrons(d, pts, col, w, t, seed, spacing=70):
    if len(pts) < 2:
        return
    total = 0.0; lens=[]
    for p,q in zip(pts, pts[1:]):
        l = math.hypot(q[0]-p[0], q[1]-p[1]); lens.append(l); total += l
    if total < 10:
        return
    phase = (t*55 + seed*17) % spacing
    pos = phase
    while pos < total:
        acc=0.0
        for (p,q),l in zip(zip(pts,pts[1:]), lens):
            if acc+l >= pos and l>0:
                u=(pos-acc)/l
                x=p[0]+(q[0]-p[0])*u; y=p[1]+(q[1]-p[1])*u
                dx,dy=q[0]-p[0], q[1]-p[1]
                L=math.hypot(dx,dy) or 1
                nx,ny=dx/L, dy/L
                px,py=-ny, nx
                ah=10
                d.line([(x-ah*nx+6*px, y-ah*ny+6*py), (x,y),
                        (x-ah*nx-6*px, y-ah*ny-6*py)], fill=col, width=max(2,w), joint='curve')
                break
            acc += l
        pos += spacing


# named regions the Gulf–Suez–Cape routes cross (lon/lat boxes → simple rings)
_SEQ_REGIONS = [
    ('Gulf', [(48.0, 24.0), (56.5, 24.0), (56.5, 30.2), (48.0, 30.2)]),
    ('Red Sea', [(32.4, 12.5), (44.0, 12.5), (44.0, 28.5), (32.4, 28.5)]),
    ('Cape', [(14.0, -36.5), (28.0, -36.5), (28.0, -28.0), (14.0, -28.0)]),
]


def _stagger(e, i):
    """Draw start of route i.

    `e['route_start']` (route id -> t) delays a route to the beat that stages
    it: the Cape branch must not be half drawn while the camera still sits on
    Hormuz (measured: ROUTE_OFFFRAME on a route the story had not introduced).
    """
    routes = e.get('routes') or []
    rid = routes[i].get('id') if i < len(routes) else None
    start = float((e.get('route_start') or {}).get(rid, e['a']))
    return max(e['a'], start) + 0.25 + i * 0.35


def route_draw_u(e, t, i):
    """0–1 share of route i that has been drawn by time t (same easing as the
    head). Used by the ROUTE_OFFFRAME gate: an undrawn tail cannot be off-frame."""
    stagger = _stagger(e, i)
    return ease((t - stagger) / 2.8)


def _head_ll(e, t):
    """Lon/lat of the leading drawn head across routes."""
    year = _keyed(e.get('year_at'), t, e.get('year'))
    routes = e.get('routes') or []
    best = None
    for i, r in enumerate(routes):
        lls = _route_ll(r)
        if len(lls) < 2:
            continue
        path = r.get('_sea')
        if path is None:
            path = _gc_chain(lls)
            r['_sea'] = path
        stagger = _stagger(e, i)
        u = ease((t - stagger) / 2.8)
        if u <= 0:
            continue
        idx = min(len(path) - 1, int(u * (len(path) - 1)))
        best = path[idx]
    return best


def _seq_lightup(fr, view, e, t, al):
    """Record region-cross times as the head advances.

    We do not paint bbox rectangles (those read as square blobs against ref4's
    organic fills). Callers that have real subject rings can FactionTint them
    using e['_seq_crossed'].
    """
    head = _head_ll(e, t)
    if not head:
        return
    crossed = e.setdefault('_seq_crossed', {})
    for name, ring in _SEQ_REGIONS:
        xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
        inside = (min(xs) <= head[0] <= max(xs)) and (min(ys) <= head[1] <= max(ys))
        if inside and name not in crossed:
            crossed[name] = t
    # paint NE country fills for regions we can resolve (no bbox rectangles)
    _SEQ_NE = {'Red Sea': 'Egypt'}
    if crossed:
        from . import boundary
        for name in crossed:
            country = _SEQ_NE.get(name)
            if not country:
                continue
            rings = boundary.country_rings(country)
            boundary.fill_rings(fr, view, rings, (163, 0, 2), alpha=0.40 * al, outline=4)


def _maybe_caliper(fr, view, e, t, highlight):
    """CHOKE_CALIPER — opposite-coast ticks + one number on the highlighted strait."""
    # published widths: Hormuz 39 km (21 nmi); Bab el-Mandeb ~29 km
    specs = {
        'hormuz': ((56.17, 27.05), (56.38, 26.17), '39 km'),
        'suez_canal': ((32.35, 30.85), (32.58, 29.92), '193 km'),
        'cape_of_good_hope': None,  # not a strait
    }
    spec = specs.get(highlight)
    if not spec:
        return
    a_ll, b_ll, text = spec
    x0, y0 = view(*a_ll); x1, y1 = view(*b_ll)
    # both coasts must be on-frame (otherwise the number floats in empty space)
    if not (40 < x0 < W - 40 and 200 < y0 < 1480 and 40 < x1 < W - 40 and 200 < y1 < 1480):
        return
    # keep "39 km" off the Hormuz (or other highlight) name
    hx, hy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    highlight = e.get('highlight') or highlight
    hl = str(highlight or '').lower()
    for n in e.get('nodes') or []:
        nid = str(n.get('id') or n.get('name') or '').lower()
        if hl and (hl == nid or hl in nid or nid in hl):
            try:
                hx, hy = view(n['lon'], n['lat'])
            except Exception:
                pass
            break
    for r in e.get('routes') or []:
        for ch in r.get('chokepoints') or []:
            cid = str(ch.get('id') or ch.get('name') or '').lower()
            if hl and (hl == cid or hl in cid or cid in hl):
                try:
                    hx, hy = view(ch['lon'], ch['lat'])
                except Exception:
                    pass
    node_rad = 40
    avoids = [
        [hx - node_rad, hy - node_rad, hx + node_rad, hy + node_rad],
        [hx - 110, hy + 14, hx + 110, hy + 92],
    ]
    fake = dict(kind=extras.KIND_CALIPER, a_ll=a_ll, b_ll=b_ll, text=text,
                a=e['a'] + 1.2, b=e['b'], fs=48, col=WHITE, avoid=(hx, hy),
                avoid_boxes=avoids)
    extras.draw_caliper(fr, view, fake, t)
    e['_caliper_on'] = True
    if fake.get('_caliper_box'):
        e['_caliper_box'] = fake['_caliper_box']
        e['_caliper_text'] = fake.get('_caliper_text')
