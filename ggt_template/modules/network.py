"""Network Engine — nodes + animated links + node-removal cut.
Playlist fit: Hidden Networks, World on Edge.

Links are great-circles between Natural Earth landing cities.
They are corridors, not surveyed submarine-cable routes.
TeleGeography data is CC BY-NC-SA 3.0 and is not used.
"""
from __future__ import annotations
import math
from PIL import Image, ImageDraw, ImageFilter
from .core import (CYAN, CYAN_DIM, RED, WHITE, INK, W, H, env, ease, ease_out,
                   great_circle, partial, project_path, thick_line, soft_disc,
                   paste, text_sprite, load_json, glow_lines, dwell_needed)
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
             cam_reacts=([{'t': float(cut['t']), 'pan_h': 0.025, 'rot': 0.45, 'dur': 0.30}]
                         if cut.get('t') is not None else []))
    # director._pts walks 'pts'
    e['pts'] = [('geo', n['lon'], n['lat']) if not isinstance(n.get('lon'), tuple)
                else n['lon'] for n in nodes]
    e['pts'] = [(n['lon'], n['lat']) for n in nodes]
    return _emit(e, host)

def from_landing_data(a, b, cut_id='alexandria', cut_t=6.5, labels=None, host=None):
    cities = load_json('landing_cities.json')['cities']
    corr = load_json('corridors.json')['links']
    nodes = [{'id': i, **c} for i,c in cities.items()]
    links = []
    for lk in corr:
        if lk['a'] in cities and lk['b'] in cities:
            links.append(lk)
    labels = labels or ['new_york','london','alexandria','mumbai','singapore','tokyo','marseille','djibouti']
    return Network(nodes, links, a, b, cut={'id': cut_id, 't': cut_t}, labels=labels, host=host)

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


def draw(fr, view, e, t):
    al, sc = env(t, e['a'], e['b'], 0.35, 0.25)
    if al <= 0:
        return
    nodes = e['nodes']
    nodes_by_id = {n.get('id') or n.get('name'): n for n in nodes}
    cut = e.get('cut') or {}
    cut_id = cut.get('id')
    cut_t = cut.get('t', e['b'] + 99)
    cut_u = 0.0
    if t >= cut_t:
        cut_u = ease_out(min(1.0, (t - cut_t) / 0.55))

    draw_dur = e.get('draw_dur', 2.4)
    d = ImageDraw.Draw(fr, 'RGBA')
    xy = _node_xy(view, nodes)

    links = e['links']
    nL = max(1, len(links))
    live_segs, dead_segs = [], []
    for i, lk in enumerate(links):
        try:
            a_ll, b_ll = _link_ll(nodes_by_id, lk)
        except KeyError:
            continue
        gc = great_circle(a_ll[0], a_ll[1], b_ll[0], b_ll[1], n=48)
        pts = project_path(view, gc)
        stagger = e['a'] + 0.15 + (i / nL) * 1.1
        u = ease((t - stagger) / draw_dur)
        if u <= 0:
            continue
        dead = (lk.get('a') == cut_id or lk.get('b') == cut_id) and cut_u > 0
        Q = partial(pts, u)
        if dead:
            vis = max(0.0, 1.0 - cut_u)
            if vis <= 0.02:
                continue
            dead_segs.append((Q, vis))
        else:
            live_segs.append(Q)
            if 0.08 < u < 0.995 and len(Q) >= 2:
                hx, hy = Q[-1]
                pr = 7 + 3 * math.sin(t * 8 + i)
                d.ellipse([hx - pr, hy - pr, hx + pr, hy + pr], fill=(255, 255, 255, int(200 * al)))

    glow_lines(fr, live_segs, CYAN, 12, blur=7, extra=18, alpha=int(140 * al))
    d = ImageDraw.Draw(fr, 'RGBA')
    for Q in live_segs:
        thick_line(d, Q, CYAN + (int(230 * al),), 12, outline=True)
    for Q, vis in dead_segs:
        col = (int(CYAN[0] + (RED[0] - CYAN[0]) * cut_u),
               int(CYAN[1] + (RED[1] - CYAN[1]) * cut_u),
               int(CYAN[2] + (RED[2] - CYAN[2]) * cut_u),
               int(230 * al * vis))
        _dashed(d, Q, col, max(3, int(12 * (1 - 0.5 * cut_u))), t * 90)

    # rings (Loop-style, not leader-dots)
    label_set = set(e.get('labels') or [])
    candidates = []
    for nid, (p, n) in xy.items():
        x, y = p
        if not (-40 <= x <= W + 40 and -40 <= y <= H + 40):
            continue
        nal, nsc = env(t, e['a'] + 0.2, e['b'], 0.25, 0.2)
        if nal <= 0:
            continue
        is_cut = (nid == cut_id)
        name = n.get('name') or nid.replace('_', ' ').title()
        show = nid in label_set or (is_cut and t >= cut_t)
        # unlabeled leftover cities become orphan dots — skip them
        if not show:
            continue
        cut_label = f"{name} cut" if (is_cut and t >= cut_t) else None
        r = 26 * nsc
        if is_cut and t >= cut_t and cut_u > 0:
            flash = math.sin(min(1.0, cut_u) * math.pi)
            r = 26 * (1 - 0.35 * cut_u) + 10 * flash * (1 - 0.5 * cut_u)
            fill = (255, int(80 + 140 * (1 - cut_u)), int(80 * (1 - cut_u)))
            ring = RED
            nal *= (1 - 0.15 * cut_u)
        else:
            fill = (180, 236, 242)
            ring = CYAN
        spr = soft_disc(r, fill, ring, ring_w=5)
        paste(fr, spr, x, y, nal * al, 1.0)
        if show:
            lab = cut_label if cut_label else name
            pri = 500 if cut_label else int(400 - abs(x - W / 2) / 8 - abs(y - H / 2) / 8)
            candidates.append((pri, lab, x, y + r + 28, RED if cut_label else WHITE))
    for pri, lab, x, y, col in candidates:
        labels.propose(lab, x, y, col=col, size=34, stroke=6, kind='node',
                       priority=pri, ax=x, ay=y - 28)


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
