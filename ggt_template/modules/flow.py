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

KIND = 'factory_flow'

def FlowRoutes(routes, a, b, year=2024, highlight=None, host=None, txt='flow'):
    """routes: [{id,name,waypoints:[(lon,lat)|id], volume, chokepoints:[{name,lon,lat}]}]
    year selects EIA column when volume_key is used via from_eia_data().
    """
    e = dict(kind=KIND, routes=list(routes), a=a, b=b, year=year,
             highlight=highlight, txt=txt, layer='over')
    pts = []
    for r in routes:
        for wp in r.get('waypoints') or []:
            if isinstance(wp, dict):
                pts.append((wp['lon'], wp['lat']))
            elif isinstance(wp, (list, tuple)) and len(wp)>=2 and not isinstance(wp[0], str):
                pts.append((wp[0], wp[1]))
    e['pts'] = pts
    return _emit(e, host)

def from_eia_data(a, b, year=2024, highlight='hormuz', route_ids=None, host=None):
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
    d = ImageDraw.Draw(fr, 'RGBA')
    order = sorted(range(len(routes)), key=lambda i: vols[i])
    ship_track = None
    for i in order:
        r = routes[i]
        lls = _route_ll(r)
        if len(lls) < 2:
            continue
        path = r.get('_sea')
        if path is None:
            path = _gc_chain(lls)
            r['_sea'] = path
        pts = project_path(view, path)
        # draw progress is always from the element's original start — never restart on a year change
        stagger = e['a'] + 0.25 + i * 0.35
        u = ease((t - stagger) / 2.8)
        if u <= 0:
            continue
        Q = partial(pts, u)
        vol = vols[i]
        w = int(6 + 24 * (vol / vmax) ** 0.7)
        hot = (r.get('role') == 'alternate_cape' and (year == 2024 or highlight == 'cape_of_good_hope'))
        col = AMBER_HOT if hot else AMBER
        rgba = col + (int(225 * al),)
        thick_line(d, Q, rgba, w, outline=True)
        _chevrons(d, Q, WHITE + (int(200 * al),), max(3, w // 3), t, i)
        ids = {ch.get('id') for ch in (r.get('chokepoints') or [])}
        if highlight in ids or (ship_track is None and vol >= vmax):
            ship_track = (Q if u >= 0.99 else Q, u, t, e['a'])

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
                by = ch.get('volume_by_year') or {}
                vol = by.get(year, by.get(int(year) if str(year).isdigit() else year, ch.get('volume')))
                text = nm if vol is None else f"{nm}  {vol:g}M"
                labels.propose(text, x, y + rad + 28, col=WHITE, size=36, stroke=7,
                               kind='choke', priority=80, ax=x, ay=y, figure=vol is not None)

    if ship_track:
        Q, u, now, t0 = ship_track
        if len(Q) >= 2:
            # ride the drawn head, then keep cruising along the full path
            frac = u if u < 0.995 else ((now - t0) * 0.07) % 1.0
            x, y, dx, dy = point_along(Q if u < 0.995 else Q, frac if u < 0.995 else ((now - t0) * 0.07) % 1.0)
            # when fully drawn, Q is the partial (==full) path; cruise on it
            if u >= 0.995:
                x, y, dx, dy = point_along(Q, ((now - t0) * 0.07) % 1.0)
            ang = math.degrees(math.atan2(dy, dx))
            yaw = 0 if abs(ang) < 30 or abs(abs(ang) - 180) < 30 else (45 if abs(abs(ang) - 45) < 40 or abs(abs(ang) - 135) < 40 else 90)
            heading = -ang
            hbin = int(round(heading / 8.0) * 8)
            cache = e.setdefault('_ship', {})
            spr = cache.get((yaw, hbin))
            if spr is None:
                spr = load_library_prop('cargo_ship', height=100, yaw=yaw, with_shadow=True)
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
