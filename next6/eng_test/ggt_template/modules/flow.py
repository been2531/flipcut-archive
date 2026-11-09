"""Route / Flow Engine — multi-route volume-weighted animated arrows.
Playlist fit: Global Flows, Global Chokepoints.

Volumes come from EIA World Oil Transit Chokepoints Table 1 (US government, public domain).
Waypoints are Natural Earth populated places. Paths are great-circle segments
between those named places, not surveyed traffic-separation lanes.
"""
from __future__ import annotations
import math
from PIL import ImageDraw
from .core import (AMBER, AMBER_HOT, WHITE, RED, CYAN, INK, W, H, env, ease,
                   great_circle, partial, project_path, thick_line, soft_disc,
                   paste, text_sprite, load_json)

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
        place_to_series = {'suez_canal':'suez_sumed','panama_canal':'panama'}
        chs = []
        for ck in r.get('chokepoints') or []:
            pl = marine.get(ck)
            if not pl:
                continue
            sk = ck if ck in eia['series'] else place_to_series.get(ck)
            vol = eia['series'][sk]['values'][yi] if sk else None
            chs.append({'id': ck, 'name': pl['name'], 'lon': pl['lon'], 'lat': pl['lat'],
                        'volume': vol})
        routes.append(dict(id=r['id'], name=r['name'], waypoints=wps, volume=vol,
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
    path = []
    for a,b in zip(lls, lls[1:]):
        gc = great_circle(a[0], a[1], b[0], b[1], n=n_seg)
        if path:
            path.extend(gc[1:])
        else:
            path.extend(gc)
    return path

def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.3, 0.2)
    if al <= 0:
        return
    routes = e['routes']
    vols = [max(0.0, float(r.get('volume') or 0)) for r in routes]
    vmax = max(vols) if vols else 1.0
    d = ImageDraw.Draw(fr, 'RGBA')
    highlight = e.get('highlight')
    # draw thinner (alternate) first so primary sits on top
    order = sorted(range(len(routes)), key=lambda i: vols[i])
    for i in order:
        r = routes[i]
        lls = _route_ll(r)
        if len(lls) < 2:
            continue
        path = _gc_chain(lls)
        pts = project_path(view, path)
        stagger = e['a'] + 0.25 + i*0.35
        u = ease((t-stagger)/2.8)
        if u <= 0:
            continue
        Q = partial(pts, u)
        vol = vols[i]
        w = int(4 + 26*(vol/vmax)**0.7)
        # colour: amber scale; highlighted chokepoint route a touch hotter
        hot = (r.get('role')=='alternate_cape' and (e.get('year')==2024 or highlight=='cape_of_good_hope'))
        col = AMBER_HOT if hot else AMBER
        rgba = col+(int(225*al),)
        thick_line(d, Q, rgba, w, outline=True)
        _chevrons(d, Q, WHITE+(int(200*al),), max(3, w//3), t, i)
        # volume tag parked on a named mid-waypoint (no leader, no invented position)
        if u > 0.55 and r.get('volume') is not None:
            wps = r['waypoints']
            mid = wps[min(len(wps)-1, max(0, len(wps)//2))]
            if isinstance(mid, dict):
                hx, hy = view(mid['lon'], mid['lat'])
            else:
                hx, hy = Q[min(len(Q)-1, max(1, int(len(Q)*0.5)))]
            label = f"{r['volume']:g}M b/d"
            lab = text_sprite(label, 32, col, stroke=6)
            hx = min(max(hx, lab.width/2+16), W-lab.width/2-16)
            hy = min(max(hy, 260), 1480)
            paste(fr, lab, hx, hy-30, al*min(1, (u-0.55)/0.2), 1.0)

    # chokepoint rings + EIA figure
    seen = set()
    for r in routes:
        for ch in r.get('chokepoints') or []:
            cid = ch.get('id') or ch.get('name')
            if cid in seen:
                continue
            seen.add(cid)
            x,y = view(ch['lon'], ch['lat'])
            if not (-20 <= x <= W+20 and 180 <= y <= 1500):
                continue
            on = (highlight is None) or (cid == highlight) or (highlight in (ch.get('id'), ch.get('name')))
            pulse = 1 + 0.12*math.sin(t*3.2)
            rad = (22 if on else 14)*pulse
            ring = soft_disc(rad, (255, 230, 200) if on else (240,220,190),
                             RED if on else AMBER, ring_w=4 if on else 3)
            paste(fr, ring, x, y, al*(1 if on else 0.7), 1.0)
            if on:
                nm = ch.get('name') or cid
                # shorten derived names
                nm = nm.replace(' (derived meeting point)','').replace(' (southern portal, Suez)','')
                nm = nm.replace(' (corridor midpoint)','')
                bits = [nm]
                # chokepoint's own EIA series if present
                vol = ch.get('volume')
                if vol is not None:
                    bits.append(f"{vol:g}M b/d")
                lab = text_sprite('  '.join(bits), 36 if on else 30, WHITE, stroke=7)
                paste(fr, lab, x, y+rad+26, al, 1.0)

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
