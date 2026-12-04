"""BrandMap — country admin-1 highlight + real brand-logo accumulation.

Format (reference: @맵리지Mapledge shorts, 2026-12-04): a satellite country view
where each beat fills ONE admin-1 unit (prefecture / state) in a single high-
contrast colour and drops the company whose headquarters sit there onto that
unit. The logo stays for the rest of the cut, so the map accumulates the
country's industrial backbone; captions name the brand and its hometown.

Why a module and not a new renderer: the camera, the satellite plate (regional
GIBS stack), the coast mask, the caption band and the still/clip host all
already exist in `modules.core` / `modules.basemap_region`, and the highlight
fill is `modules.boundary.fill_rings` clipped to the photographed coastline. So
this file only adds the two things the format was missing: admin-1 geometry
keyed by ISO 3166-2, and a logo deck that pops in, never overlaps, and stays.

Data contract (see `brandmap/spec/*.json`):
    regions: [{key, iso, name, lon, lat, brand: {key, file}, hd, caption}]
    headless: []            # one-country template -> nothing else needed

Element kinds:
    factory_brandmap_fill  (layer 'under')  country mesh + cumulative fills
    factory_brandmap_logo  (layer 'over')   the logo deck
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .core import W, H, env, paste
from . import boundary

KIND_FILL = 'factory_brandmap_fill'
KIND_LOGO = 'factory_brandmap_logo'

NE_ADMIN1 = Path('/workspace/research/ne/admin1/ne_10m_admin_1_states_provinces.shp')
NE_ADMIN0 = Path('/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp')

_GEOM = {}
_GEOM0 = {}


# --------------------------------------------------------------------------- #
# admin-1 geometry
# --------------------------------------------------------------------------- #
def _read_admin1(country):
    """{iso: {'name':.., 'rings':[[(lon,lat),..],..]}} for one country (10m, PD)."""
    if country in _GEOM:
        return _GEOM[country]
    import shapefile

    r = shapefile.Reader(str(NE_ADMIN1))
    fields = [f[0] for f in r.fields[1:]]
    out = {}
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        if str(d.get('admin') or '') != country:
            continue
        pts = shp.points
        parts = list(shp.parts) + [len(pts)]
        rings = [pts[parts[i]:parts[i + 1]] for i in range(len(parts) - 1)]
        rings = [r_ for r_ in rings if len(r_) >= 4]
        if not rings:
            continue
        iso = str(d.get('iso_3166_2') or '')
        out[iso] = dict(iso=iso, name=str(d.get('name_en') or d.get('name') or iso),
                        local=str(d.get('name_local') or d.get('name') or ''),
                        type=str(d.get('type_en') or ''),
                        rings=[list(map(tuple, r_)) for r_ in rings])
    _GEOM[country] = out
    return out


def country_rings(country):
    """Outer rings of one admin-0 country (10m, PD) in lon/lat.

    Used by the focus lift: an inland country shares the base plate's tone with
    its neighbours, so at the hook nothing says "this is Germany" — the sea does
    that job for Japan and cannot for Germany or the US.
    """
    if country in _GEOM0:
        return _GEOM0[country]
    import shapefile

    r = shapefile.Reader(str(NE_ADMIN0))
    fields = [f[0] for f in r.fields[1:]]
    out = []
    for rec, shp in zip(r.iterRecords(), r.iterShapes()):
        d = dict(zip(fields, rec))
        if str(d.get('ADMIN') or '') != country:
            continue
        pts = shp.points
        parts = list(shp.parts) + [len(pts)]
        for i in range(len(parts) - 1):
            ring = pts[parts[i]:parts[i + 1]]
            if len(ring) >= 4:
                out.append(list(map(tuple, ring)))
    _GEOM0[country] = out
    return out


def admin1(country, iso):
    g = _read_admin1(country).get(iso)
    if g is None:
        raise KeyError(f'{country} has no admin-1 unit {iso}')
    return g


def country_units(country):
    return list(_read_admin1(country).values())


def widest_ring(rings):
    """The dominant polygon (mainland part) — the others are islands."""
    best = max(rings, key=lambda r: len(r))
    return best


def centroid(rings):
    """Area centroid of the largest ring, in lon/lat (shoelace, degrees)."""
    ring = widest_ring(rings)
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        f = x0 * y1 - x1 * y0
        a += f
        cx += (x0 + x1) * f
        cy += (y0 + y1) * f
    if abs(a) < 1e-12:
        return ring[0]
    a *= 0.5
    return cx / (6 * a), cy / (6 * a)


def inside(rings, lon, lat):
    """Ray casting, any ring (holes ignored: admin-1 units have no holes here)."""
    hit = False
    for ring in rings:
        n = len(ring)
        j = n - 1
        for i in range(n):
            xi, yi = ring[i]
            xj, yj = ring[j]
            if (yi > lat) != (yj > lat):
                if lon < (xj - xi) * (lat - yi) / (yj - yi) + xi:
                    hit = not hit
            j = i
    return hit


def extent(rings):
    allp = [p for r in rings for p in r]
    return (min(p[0] for p in allp), min(p[1] for p in allp),
            max(p[0] for p in allp), max(p[1] for p in allp))


# --------------------------------------------------------------------------- #
# logo sprites
# --------------------------------------------------------------------------- #
def logo_sprite(path, width, shadow=True, ink=None, height=None, crop=None):
    """Logo PNG trimmed to its ink, fitted in `width`×`height` px, soft shadow.

    The mark keeps its own colours (that is what makes it the real logo); the
    shadow is only there so a black mark still separates from dark terrain when
    it overhangs its highlighted unit. `ink` recolours the mark to one flat
    colour (used by the end card, which reads as type, not as the deck).
    `crop` is a fractional box (x0,y0,x1,y1) applied after trimming — Honda's
    file is the H emblem stacked over the wordmark, and at deck size the wordmark
    is noise under the emblem.

    Fit is by width AND height: a square emblem (Honda) at a 205 px width would
    otherwise stand twice as tall as a wordmark (Suzuki) and take over the frame.
    """
    im = Image.open(path).convert('RGBA')
    bb = im.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox()
    if bb:
        im = im.crop(bb)
    if crop:
        w0, h0 = im.size
        im = im.crop((int(crop[0] * w0), int(crop[1] * h0),
                      int(crop[2] * w0), int(crop[3] * h0)))
        im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox())
    s = float(width) / im.width
    if height:
        s = min(s, float(height) / im.height)
    w, h = max(1, int(round(im.width * s))), max(1, int(round(im.height * s)))
    im = im.resize((w, h), Image.LANCZOS)
    if ink is not None:
        a = im.getchannel('A')
        flat = Image.new('RGBA', im.size, tuple(ink) + (255,))
        flat.putalpha(a)
        im = flat
    if not shadow:
        im.info['ink'] = (0, 0, im.width, im.height)
        return im
    pad = max(10, int(width * 0.06))
    # The keyline carries the mark off dark terrain. It is graded by how dark the
    # mark's own ink is: a black wordmark (Nissan, Panasonic) or a deep blue one
    # (TOTO) gets a full 3 % white die-cut, a coloured mark (Toyota red) a thinner
    # 2 % one so it separates from the yellow without reading as a sticker.
    a0 = np.asarray(im)
    vis = a0[..., 3] > 40
    lum = float((a0[..., 0] * 0.30 + a0[..., 1] * 0.59 + a0[..., 2] * 0.11)[vis].mean()) \
        if vis.any() else 255.0
    dark = lum < 115
    kl = max(3, int(round(im.width * (0.026 if dark else 0.018))))
    ring = im.getchannel('A').filter(ImageFilter.MaxFilter(2 * kl + 1))
    ring = Image.fromarray(np.clip(np.asarray(ring, int) - np.asarray(im.getchannel('A'), int), 0, 255).astype('uint8'))
    white = Image.new('RGBA', im.size, (255, 255, 255, 0))
    white.putalpha(ring.point(lambda v: int(v * (1.0 if dark else 0.85))))
    o = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
    sh.putalpha(im.getchannel('A').point(lambda v: int(v * (0.70 if dark else 0.50))))
    o.paste(sh, (pad + int(pad * 0.40), pad + int(pad * 0.55)), sh)
    o = o.filter(ImageFilter.GaussianBlur(pad * 0.42))
    o.alpha_composite(white, (pad, pad))
    o.alpha_composite(im, (pad, pad))
    # Collision box = what is actually drawn: ink + the keyline (and the shadow's
    # visible offset). Using the bare ink let the keyline/halo of two neighbouring
    # marks touch on screen while QC still reported "no overlap".
    m = kl + int(pad * 0.55)
    o.info['ink'] = (pad, pad, pad + im.width, pad + im.height)
    o.info['box'] = (pad - m, pad - m, pad + im.width + m, pad + im.height + m)
    o.info['dark'] = dark
    return o


# --------------------------------------------------------------------------- #
# elements
# --------------------------------------------------------------------------- #
def _emit(e, host):
    if host is not None:
        host.append(e)
        return e
    try:
        import anim
        return anim._add(**e)
    except Exception:                                               # noqa: BLE001
        return e


def BrandMap(regions, units=None, a=0.0, b=10.0, col=(234, 179, 8),
             alpha=0.90, outline=4, mesh=(255, 255, 255, 78), mesh_w=2,
             logo_w=230, logo_lead=0.22, logo_off=None, host=None, txt='brandmap',
             country=None, lift=0.0, border=None):
    """Emit the fill element and the logo element for one episode.

    regions: [{iso, name, t_on, lon, lat, brand:{key,file}, logo_w?, label?}]
    units:   every admin-1 unit of the country (the mesh); defaults to the
             regions' own country lookup when `country` is passed in the spec
             helper (`from_spec`).
    logo_off: time the whole deck fades out — the end card pulls back to the
             accumulated country, where 8 logos at country scale cannot sit over
             8 neighbouring prefectures without lying about where they are.
    """
    e_fill = dict(kind=KIND_FILL, regions=list(regions), units=list(units or []),
                  a=a, b=b, col=tuple(col), alpha=alpha, outline=outline,
                  mesh=tuple(mesh), mesh_w=mesh_w, txt=txt, layer='under',
                  country=country, lift=lift, border=border)
    e_logo = dict(kind=KIND_LOGO, regions=list(regions), a=a, b=b,
                  logo_w=logo_w, lead=logo_lead, t_off=logo_off,
                  txt=txt + ':logos', layer='over')
    out = [_emit(e_fill, host)]
    if host is not None:
        _emit(e_logo, host)
    else:
        out.append(_emit(e_logo, None))
    return out


def from_spec(spec, country=None, host=None):
    """Build both elements from a loaded spec dict (see brandmap/spec/*.json)."""
    country = country or spec['country']
    units = country_units(country)
    regions = []
    for i, r in enumerate(spec['regions']):
        g = admin1(country, r['iso'])
        lon, lat = (r.get('lon'), r.get('lat'))
        if lon is None or lat is None:
            lon, lat = centroid(g['rings'])
        if not inside(g['rings'], lon, lat):
            raise ValueError(f"{r['key']}: ({lon},{lat}) is outside {r['iso']}")
        regions.append(dict(key=r['key'], iso=r['iso'], name=r.get('name') or g['name'],
                            rings=g['rings'], lon=float(lon), lat=float(lat),
                            t_on=float(r['t_on']), brand=r['brand'],
                            logo_w=r.get('logo_w'), caption=r.get('caption', '')))
    # b = end of the ELEMENT lifetime. It must be the episode length, not a
    # default: at `b` the fills and the deck fade out (env()), so a 20 s default
    # deleted the whole accumulated belt during a 27 s outro — the map went empty
    # exactly when the payoff is read.
    b = float(spec.get('b') or spec.get('total') or 20.0)
    return BrandMap(regions, units=units, a=spec.get('a', 0.0), b=b,
                    col=_rgb(spec.get('col', '#EAB308')),
                    alpha=float(spec.get('alpha', 0.90)),
                    outline=int(spec.get('outline', 4)),
                    logo_w=int(spec.get('logo_w', 230)),
                    logo_off=spec.get('logo_off'),
                    host=host, txt=spec.get('slug', 'brandmap'),
                    country=country, lift=float(spec.get('lift') or 0.0),
                    border=spec.get('border'))


def _rgb(v):
    if isinstance(v, (list, tuple)):
        return tuple(int(c) for c in v[:3])
    v = str(v).lstrip('#')
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


# --------------------------------------------------------------------------- #
# draw: fills + mesh
# --------------------------------------------------------------------------- #
def _partial_ring(pts, frac):
    if frac >= 0.999 or len(pts) < 2:
        return pts
    n = max(2, int(len(pts) * frac))
    return pts[:n]


def draw_fill(fr, view, e, t):
    al, _ = env(t, e['a'], e['b'], 0.30, 0.30)
    if al <= 0:
        return
    col = tuple(e.get('col') or (234, 179, 8))

    # Focus lift: the target country reads ~8% brighter than the land around it,
    # so the hook's silhouette is legible on an inland plate where every
    # neighbouring country shares the same satellite tone. The sea is untouched
    # (the polygon is land-only), so no halo appears along the coast.
    lift = float(e.get('lift') or 0.0)
    if lift > 0 and e.get('country'):
        ov = Image.new('RGBA', (W, H), (255, 255, 255, 0))
        d0 = ImageDraw.Draw(ov)
        for ring in country_rings(e['country']):
            pts = [view(lo, la) for lo, la in ring[::2]]
            if len(pts) >= 3:
                d0.polygon(pts, fill=(255, 255, 255, int(round(255 * lift))))
        fr.alpha_composite(ov.filter(ImageFilter.GaussianBlur(2.0)))
    # Country edge: the lift alone is a tone step, not a shape — on a hook where
    # every neighbour is the same green, the outline is what tells the eye where
    # the country starts. Drawn as a dark halo under a light line so it survives
    # both snow and forest.
    bd = e.get('border')
    if bd and e.get('country'):
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d0 = ImageDraw.Draw(ov)
        for ring in country_rings(e['country']):
            pts = [view(lo, la) for lo, la in ring]
            if len(pts) >= 3:
                w = int(bd.get('w', 3))
                d0.line(pts, fill=tuple(bd.get('halo', (0, 0, 0))) + (int(170 * bd.get('alpha', 0.55)),),
                        width=w + 3, joint='curve')
        ov = ov.filter(ImageFilter.GaussianBlur(1.4))
        fr.alpha_composite(ov)
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d0 = ImageDraw.Draw(ov)
        for ring in country_rings(e['country']):
            pts = [view(lo, la) for lo, la in ring]
            if len(pts) >= 3:
                d0.line(pts, fill=_rgb(bd.get('col', '#FFFFFF')) + (int(255 * bd.get('alpha', 0.55)),),
                        width=int(bd.get('w', 3)), joint='curve')
        fr.alpha_composite(ov)

    # Country mesh: every admin-1 border, so the country reads as provinces
    # before any of them is filled (the reference's thin light lines).
    mesh = e.get('mesh')
    if mesh and e.get('units'):
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        for u in e['units']:
            for ring in u['rings']:
                pts = [view(lo, la) for lo, la in ring[::2]]
                if len(pts) >= 2:
                    d.line(pts, fill=tuple(mesh[:3]) + (int(mesh[3] * al),),
                           width=int(e.get('mesh_w') or 2), joint='curve')
        fr.alpha_composite(ov)

    for r in e['regions']:
        if t < r['t_on']:
            continue
        u = min(1.0, (t - r['t_on']) / 0.42)
        a = float(e.get('alpha') or 0.9) * (0.35 + 0.65 * u)
        # fill_rings clips to the photographed coast and draws the glow outline
        boundary.fill_rings(fr, view, r['rings'], col, alpha=a * al,
                            outline=0, blend='alpha')
        if u > 0.25:
            _outline(fr, view, r['rings'], col, u, al)


def _outline(fr, view, rings, col, u, al):
    """Growing white edge: the highlight crawls around the unit (0.45 s)."""
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    w = 4
    for ring in rings:
        pts = [view(lo, la) for lo, la in ring]
        if len(pts) < 3:
            continue
        p = _partial_ring(pts, u)
        if len(p) >= 2:
            d.line(p, fill=(255, 255, 255, int(210 * al)), width=w, joint='curve')
    fr.alpha_composite(ov)


# --------------------------------------------------------------------------- #
# draw: logo deck
# --------------------------------------------------------------------------- #
def _boxes(regions, view, t, lead, logo_w, safe=(24, 210, W - 24, 1316)):
    """Screen box of every logo that is on screen at `t`, in placement order.

    Safe bottom is 1316, not 1330: the caption band sits at CAP_Y=1400 and a
    TWO-LINE closing line reaches up to y≈1321, so a deck logo clamped to 1330
    touched it (measured on the US east outro: Coca-Cola 1177–1330 vs caption
    top 1321).

    A logo whose hometown is outside the frame is not drawn at all — a deck cut
    by the frame edge reads as a mistake.

    The deck also follows the zoom: at the outro the camera pulls back past the
    beat's framing, and a mark held at beat size would swallow three prefectures
    and collide with its neighbours. `sqrt(beat_hd / hd)` keeps the deck glued to
    the map (0.60 floor) instead of floating at a fixed pixel size.
    """
    out = []
    l, top, rgt, bot = safe
    hd = float(getattr(view, 'hd', 0) or 0)
    for r in regions:
        t0 = r['t_on'] + lead
        if t < t0:
            continue
        w = int(r.get('logo_w') or logo_w)
        bh = float(r.get('beat_hd') or hd or 1.0)
        if hd > 0 and bh > 0:
            w = int(round(w * min(1.0, max(0.60, (bh / hd) ** 0.5))))
        spr = _sprite(r, w)
        x, y = view(r['lon'], r['lat'])
        box = spr.info.get('box') or (0, 0, spr.width, spr.height)
        bw, bh_ = box[2] - box[0], box[3] - box[1]
        if y < top - bh_ / 2 or y > bot + bh_ / 2:
            continue
        xc = min(max(x, l + bw / 2), rgt - bw / 2)
        if abs(xc - x) > PULL:
            continue
        out.append(dict(r=r, spr=spr, w=bw, h=bh_, x=xc, y=y,
                        t0=t0, age=t - t0))
    return out


PULL = 60


def _sprite(r, w):
    # Quantised width: the deck follows the zoom, so a continuously varying w
    # minted a new sprite every frame (hundreds of 300x300 RGBA buffers — the US
    # sheet render was OOM-killed on it). 6 px steps are invisible on screen.
    w = max(48, int(round(w / 6.0)) * 6)
    br = r.get('brand') or {}
    key = (br['file'], int(w), tuple(br.get('crop') or ()))
    if key in _SPRITES:
        return _SPRITES[key]
    if len(_SPRITES) > 240:
        _SPRITES.clear()
    s = logo_sprite(br['file'], int(w), height=int(w * LOGO_MAX_H),
                    crop=br.get('crop'))
    _SPRITES[key] = s
    return s


_SPRITES = {}
LOGO_MAX_H = 0.74          # tallest mark = 74 % of the deck width (Honda/H) 

def resolve(boxes, top=210, bottom=1316, gap=44, iters=240, safe_x=(24, W - 24)):
    """Lay the deck out without overlaps, keeping each logo over its own longitude.

    Separation is VERTICAL only: a logo's x is its hometown (clamped into the safe
    columns), and crowded marks cascade downward/upward like the reference's
    Kanto stack. That keeps the geography readable — a relaxation that moved in
    both axes slid Panasonic (Osaka) east of Nintendo (Kyoto) while making room,
    which reads as a lie on a map.

    Two passes: a spring relaxation (continuous, so nothing pops while the camera
    moves) followed by a hard separation that guarantees the requested gap — the
    spring equilibrium alone left ~20 px, which still read as "touching" on
    screen once the keyline and the drop shadow were drawn.
    """
    if not boxes:
        return []
    bx = [dict(b) for b in boxes]
    px = [min(max(b['x'], safe_x[0] + b['w'] / 2), safe_x[1] - b['w'] / 2) for b in bx]
    py = [b['y'] for b in bx]
    for _ in range(iters):
        fy = [0.0] * len(bx)
        for i in range(len(bx)):
            for j in range(i + 1, len(bx)):
                a, b = bx[i], bx[j]
                ox = (a['w'] + b['w']) / 2 + gap - abs(px[i] - px[j])
                oy = (a['h'] + b['h']) / 2 + gap - abs(py[i] - py[j])
                if ox > 0 and oy > 0:
                    s = (1.0 if py[i] >= py[j] else -1.0) * oy * 0.5
                    fy[i] += s
                    fy[j] -= s
        for i, b in enumerate(bx):
            py[i] += fy[i] * 0.55 + (b['y'] - py[i]) * 0.02
            py[i] = min(max(py[i], top + b['h'] / 2), bottom - b['h'] / 2)
    # hard pass: guarantee the gap (the spring leaves a few px of deficit)
    for _ in range(80):
        moved = False
        for i in range(len(bx)):
            for j in range(i + 1, len(bx)):
                a, b = bx[i], bx[j]
                ox = (a['w'] + b['w']) / 2 + gap - abs(px[i] - px[j])
                oy = (a['h'] + b['h']) / 2 + gap - abs(py[i] - py[j])
                if ox > 0 and oy > 0:
                    d = oy * 0.5
                    if py[i] >= py[j]:
                        py[i] += d
                        py[j] -= d
                    else:
                        py[i] -= d
                        py[j] += d
                    moved = True
        for i, b in enumerate(bx):
            py[i] = min(max(py[i], top + b['h'] / 2), bottom - b['h'] / 2)
        if not moved:
            break
    out = []
    for b, x, y in zip(bx, px, py):
        # Honesty cap: a mark pushed further than MAX_SHIFT from its hometown is
        # not drawn on this frame at all. Suzuki parked 2° out in the Pacific to
        # make room at a wide outro reads as a wrong location, which is worse
        # than the mark being absent (its own beat introduced it).
        b['drift'] = abs(y - b['y'])
        b['box'] = (x - b['w'] / 2, y - b['h'] / 2, x + b['w'] / 2, y + b['h'] / 2)
        b['cx'], b['cy'] = x, y
        if b['drift'] <= MAX_SHIFT:
            out.append(b)
    return out


MAX_SHIFT = 130


def _overlap(a, b, gap=0):
    return not (a[2] + gap <= b[0] or b[2] + gap <= a[0]
                or a[3] + gap <= b[1] or b[3] + gap <= a[1])


def draw_logo(fr, view, e, t):
    boxes = _boxes(e['regions'], view, t, float(e.get('lead') or 0.22),
                   int(e.get('logo_w') or 230))
    if not boxes:
        return
    deck = 1.0
    off = e.get('t_off')
    if off is not None and t > off:
        deck = 1.0 - min(1.0, (t - off) / 0.35)
        if deck <= 0:
            return
    for b in resolve(boxes):
        al, sc = env(t, b['t0'], e['b'], 0.34, 0.30)
        if al <= 0:
            continue
        # spring pop: 0 -> 106 % -> 100 % (house anim kit envelope)
        pop = 1.0 + 0.10 * math.sin(min(1.0, max(0.0, b['age'] / 0.34)) * math.pi) \
            if b['age'] < 0.34 else 1.0
        paste(fr, b['spr'], b['box'][0] + b['w'] / 2, b['box'][1] + b['h'] / 2,
              al=al * deck, sc=sc * pop)


# --------------------------------------------------------------------------- #
# QC helpers used by the builder
# --------------------------------------------------------------------------- #
def logo_boxes(regions, view, t, lead=0.22, logo_w=230):
    """Public: resolved logo boxes at `t` (builder self-check, sheet labels)."""
    boxes = _boxes(regions, view, t, lead, logo_w)
    if not boxes:
        return []
    return [(b['r']['key'], b['box']) for b in resolve(boxes)]
