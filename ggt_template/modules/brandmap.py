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

The deck is GEO-LOCKED. Each mark's anchor is the pole of inaccessibility of its
own admin-1 polygon, and its size is solved in map degrees against the distance
from that seat to the polygon border. The renderer then asks only the camera:
`w = geo_w · H / hd`. So a pan carries the mark with its land pixel for pixel, a
zoom-out shrinks it by exactly the map's factor, and because the mark fits inside
its own polygon it can never be pushed into the sea or a neighbouring unit —
there is no layout pass, no separation cascade and no culling rule left to fail.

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

from .core import W, H, env, paste, text_sprite
from . import boundary

KIND_FILL = 'factory_brandmap_fill'
KIND_LOGO = 'factory_brandmap_logo'

REPO_ROOT = Path(__file__).resolve().parents[2]
_RUNTIME_ADMIN1 = Path('/workspace/research/ne/admin1/ne_10m_admin_1_states_provinces.shp')
_BUNDLED_ADMIN1 = (REPO_ROOT / 'ggt_template/data/boundaries/'
                   'natural_earth_10m_admin1_japan_v5.1.1/'
                   'ne_10m_admin_1_states_provinces.shp')
_RUNTIME_ADMIN0 = Path('/workspace/research/ne/admin0/ne_10m_admin_0_countries.shp')
_BUNDLED_ADMIN0 = (REPO_ROOT / 'flipcut/timelapse/data/ne_admin0/'
                   'ne_10m_admin_0_countries.shp')
NE_ADMIN1 = _RUNTIME_ADMIN1 if _RUNTIME_ADMIN1.is_file() else _BUNDLED_ADMIN1
NE_ADMIN0 = _RUNTIME_ADMIN0 if _RUNTIME_ADMIN0.is_file() else _BUNDLED_ADMIN0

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
    pad = max(5, int(round(width * 0.06)))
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


def wordmark_sprite(text, width, font_size=112, max_height=None):
    """Exact text treatment for a brand with no cleared logo asset.

    This is deliberately neutral typography, not a generated or imitated logo.
    """
    text = str(text or '').strip()
    if not text:
        raise ValueError('a text wordmark needs a non-empty exact brand name')
    # An explicit line break is a layout instruction only: the original words,
    # spelling, and order are preserved. Rendering each line separately avoids
    # Pillow's single-line text metrics treating ``\n`` as a glyph.
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    stroke = max(3, int(font_size) // 16)
    parts = [text_sprite(line, int(font_size), (255, 255, 255),
                         stroke=stroke, sc=(8, 10, 14)) for line in lines]
    gap = max(4, int(font_size * 0.10))
    base_w = max(part.width for part in parts)
    base_h = sum(part.height for part in parts) + gap * (len(parts) - 1)
    base = Image.new('RGBA', (base_w, base_h), (0, 0, 0, 0))
    y = 0
    for part in parts:
        base.alpha_composite(part, ((base_w - part.width) // 2, y))
        y += part.height + gap
    scale = float(width) / max(1, base.width)
    if max_height:
        scale = min(scale, float(max_height) / max(1, base.height))
    size = (max(1, int(round(base.width * scale))),
            max(1, int(round(base.height * scale))))
    out = base.resize(size, Image.LANCZOS) if size != base.size else base
    out.info['ink'] = (0, 0, out.width, out.height)
    out.info['box'] = (0, 0, out.width, out.height)
    return out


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
             alpha=0.90, outline=4, mesh=(255, 255, 255, 108), mesh_w=2,
             logo_w=230, logo_lead=0.22, logo_off=None, host=None, txt='brandmap',
             country=None, lift=0.0, border=None, rigid=True,
             wordmark_policy='cumulative'):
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
                  rigid=rigid, policy=wordmark_policy,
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
    in_region = bool(spec.get('in_region_wordmarks'))
    units = country_units(country)
    regions = []
    for i, r in enumerate(spec['regions']):
        g = admin1(country, r['iso'])
        lon, lat = (r.get('lon'), r.get('lat'))
        if lon is None or lat is None:
            seat = unit_seat(widest_ring(g['rings']))
            lon, lat = seat['lon'], seat['lat']
        if not inside(g['rings'], lon, lat):
            seat = unit_seat(widest_ring(g['rings']))
            lon, lat = seat['lon'], seat['lat']
        regions.append(dict(key=r['key'], iso=r['iso'], name=r.get('name') or g['name'],
                            rings=g['rings'], lon=float(lon), lat=float(lat),
                            t_on=float(r['t_on']), brand=r['brand'],
                            logo_w=r.get('logo_w'), caption=r.get('caption', ''),
                            display_mode=('pinned' if in_region else r.get('display_mode', 'pinned')),
                            beat_hd=r.get('beat_hd'), off=r.get('off'),
                            off_out=r.get('off_out'), hd_beat=r.get('hd_beat'),
                            hd_out=r.get('hd_out')))
    # Geo-lock every mark: its anchor becomes the pole of inaccessibility of its
    # own admin-1 polygon (the spec's lon/lat only had to be somewhere inside it,
    # and a hand-placed point sat off-centre on units with an awkward shape), and
    # its size is solved against that polygon's clearances. The deck therefore has
    # no layout state to solve, interpolate or QC at run time: the camera alone
    # decides where and how big each mark is.
    hd_ref = float(spec.get('deck_hd') or 0) or float(
        (spec['regions'][0].get('beat_hd') or 0)) or 10.2
    base_px = float(spec.get('logo_w', 230))
    iso_count = {}
    for r_ in regions:
        if r_['display_mode'] == 'callout':
            continue
        iso_count[r_['iso']] = iso_count.get(r_['iso'], 0) + 1
    iso_seen = {}
    for r_ in regions:
        if r_['display_mode'] == 'callout' and not in_region:
            # The wordmark is rendered in a screen-space card by the episode
            # builder; it is not a geographic pin and must not be squeezed into
            # a tiny or false position inside a crowded prefecture.
            seat = unit_seat(widest_ring(r_['rings']))
            r_['anchor'] = (float(seat['lon']), float(seat['lat']))
            r_['geo_w'] = 0.0
            r_['spr_scale'] = 1.0
            continue
        k = iso_seen.get(r_['iso'], 0)
        iso_seen[r_['iso']] = k + 1
        seat_region(r_, hd_ref=hd_ref, base_px=base_px,
                    margin=float(spec.get('logo_fit_margin', 0.82)),
                    rows=iso_count[r_['iso']], row=k)
        if r_['display_mode'] == 'auto':
            beat_hd = max(0.01, float(r_.get('beat_hd') or hd_ref))
            min_px = float(spec.get('wordmark_min_px', 96))
            if float(r_.get('geo_w') or 0.0) * H / beat_hd < min_px and not in_region:
                r_['display_mode'] = 'callout'
                r_['geo_w'] = 0.0
                r_['spr_scale'] = 1.0
            else:
                r_['display_mode'] = 'pinned'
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
                    logo_lead=float(spec.get('logo_lead', 0.22)),
                    logo_off=spec.get('logo_off'),
                    host=host, txt=spec.get('slug', 'brandmap'),
                    country=country, lift=float(spec.get('lift') or 0.0),
                    border=spec.get('border'),
                    mesh=tuple(spec.get('mesh') or (255, 255, 255, 108)),
                    mesh_w=int(spec.get('mesh_w', 2)),
                    rigid=(spec.get('deck', 'flow') == 'rigid'),
                    wordmark_policy=spec.get('wordmark_policy', 'cumulative'))


def _rgb(v):
    if isinstance(v, (list, tuple)):
        return tuple(int(c) for c in v[:3])
    v = str(v).lstrip('#')
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


# --------------------------------------------------------------------------- #
# draw: fills + mesh
# --------------------------------------------------------------------------- #
MIN_RING_PX = 5.0          # a ring under 5×5 px on screen is an island speck


def _visible_rings(view, rings, min_px=MIN_RING_PX):
    out = []
    for ring in rings:
        pts = [view(lo, la) for lo, la in ring[::2]]
        if len(pts) < 3:
            continue
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if (max(xs) - min(xs)) * (max(ys) - min(ys)) < min_px * min_px:
            continue
        out.append(ring)
    return out or rings[:1]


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

    drawn_units = set()
    for r in e['regions']:
        if t < r['t_on']:
            continue
        if r['iso'] in drawn_units:
            continue
        drawn_units.add(r['iso'])
        u = min(1.0, (t - r['t_on']) / 0.42)
        a = float(e.get('alpha') or 0.9) * (0.35 + 0.65 * u)
        # Rings that project to a few pixels are the prefecture's outlying
        # islands (Tokyo runs to Ogasawara, 1 000 km south). Drawn at country
        # scale they are specks of yellow in empty sea that read as dirt, not as
        # the unit — so a ring smaller than MIN_RING_PX² is not painted. It comes
        # back on its own as soon as the camera is close enough for it to be a
        # shape.
        rings = _visible_rings(view, r['rings'])
        # fill_rings clips to the photographed coast and draws the glow outline
        boundary.fill_rings(fr, view, rings, col, alpha=a * al,
                            outline=0, blend='alpha')
        if u > 0.25:
            _outline(fr, view, rings, col, u, al)


def _outline(fr, view, rings, col, u, al):
    """Growing edge: a dark keyline under a white line, crawling around the unit.

    The reference separates its fill from the satellite green with a crisp
    dark-to-white edge, and that edge is what keeps the yellow readable when the
    camera pulls back and the units are 40 px wide. One overlay, dark first, no
    blur — the shadow is drawn as a 2 px skirt so the whole thing costs one
    composite per unit per frame.
    """
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    w = 4
    for ring in rings:
        pts = [view(lo, la) for lo, la in ring]
        if len(pts) < 3:
            continue
        p = _partial_ring(pts, u)
        if len(p) >= 2:
            d.line(p, fill=(8, 10, 12, int(120 * al)), width=w + 4, joint='curve')
    for ring in rings:
        pts = [view(lo, la) for lo, la in ring]
        if len(pts) < 3:
            continue
        p = _partial_ring(pts, u)
        if len(p) >= 2:
            d.line(p, fill=(255, 255, 255, int(225 * al)), width=w, joint='curve')
    fr.alpha_composite(ov)


# --------------------------------------------------------------------------- #
# geo-lock: the seat a mark is nailed to, and the land it may not leave
# --------------------------------------------------------------------------- #
_ASPECT = {}


def logo_aspect(path=None, crop=None, wordmark=None, font_size=112):
    """Height / width of a cleared logo or the exact text fallback."""
    key = (str(path or ''), tuple(crop or ()), str(wordmark or ''), int(font_size))
    if key in _ASPECT:
        return _ASPECT[key]
    if not path:
        im = wordmark_sprite(wordmark, 1200, font_size=font_size)
        _ASPECT[key] = im.height / max(1.0, float(im.width))
        return _ASPECT[key]
    im = Image.open(path).convert('RGBA')
    bb = im.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox()
    if bb:
        im = im.crop(bb)
    if crop:
        w0, h0 = im.size
        im = im.crop((int(crop[0] * w0), int(crop[1] * h0),
                      int(crop[2] * w0), int(crop[3] * h0)))
        bb = im.getchannel('A').point(lambda v: 255 if v > 12 else 0).getbbox()
        if bb:
            im = im.crop(bb)
    _ASPECT[key] = im.height / max(1.0, float(im.width))
    return _ASPECT[key]


def unit_seat(ring, px=560):
    """Pole of inaccessibility of one polygon + the clearances around it.

    The seat is measured on a raster of the ring in a local frame where one unit
    is one degree of latitude (x = lon·cos lat0). That is the map's own aspect at
    this latitude, so a distance in this frame converts to screen pixels with the
    single factor H / hd — the same factor the satellite plate is drawn with.

    The anchor is the pixel farthest from any border (the pole of inaccessibility,
    i.e. the centre of the largest inscribed circle), so it is where the unit has
    the most room. `clr` is the distance from that seat to the border along −x,
    +x, −y, +y: a mark centred on the seat whose half-width is min(l, r) and whose
    half-height is min(u, d) cannot leave this unit, whatever the camera does.
    """
    lat0 = sum(p[1] for p in ring) / max(1, len(ring))
    cs = math.cos(math.radians(lat0))
    pts = [(lo * cs, la) for lo, la in ring]
    x0 = min(p[0] for p in pts)
    x1 = max(p[0] for p in pts)
    y0 = min(p[1] for p in pts)
    y1 = max(p[1] for p in pts)
    res = max(x1 - x0, y1 - y0, 1e-3) / float(px)
    w = int((x1 - x0) / res) + 3
    h = int((y1 - y0) / res) + 3
    im = Image.new('L', (w, h), 0)
    ImageDraw.Draw(im).polygon(
        [((u - x0) / res + 1, (v - y0) / res + 1) for u, v in pts], fill=255)
    m = np.asarray(im) > 127
    if not m.any():
        raise ValueError('unit polygon rasterised empty')
    from scipy import ndimage
    dt = ndimage.distance_transform_edt(m) * res
    r, c = np.unravel_index(int(np.argmax(dt)), dt.shape)

    def ray(dr, dc):
        i, j, n = int(r) + dr, int(c) + dc, 0
        while 0 <= i < h and 0 <= j < w and m[i, j]:
            i += dr
            j += dc
            n += 1
        return n * res

    return dict(lon=(x0 + (c - 1) * res) / cs, lat=y0 + (r - 1) * res,
                radius=float(dt.max()),
                clr=(ray(0, -1), ray(0, 1), ray(-1, 0), ray(1, 0)))


KEYLINE = 0.05          # drawn white die-cut around the ink, as a share of width


def mark_fit(seat, aspect, margin=0.82):
    """Largest ink width (in local degrees) that stays inside the unit.

    The footprint is ink + keyline (see `logo_sprite`), i.e. 1 + 2·KEYLINE wide
    and the complete ink aspect + 2·KEYLINE tall. Both terms scale with the mark,
    so the answer is a property of the polygon, not of the current zoom: the mark
    covers the same share of its prefecture in every frame of the cut. The full
    aspect is required because the renderer restores the width of tall sprites.
    `margin` keeps the keyline off the border and absorbs the 6 % pop overshoot.
    """
    aw = 2.0 * min(seat['clr'][0], seat['clr'][1]) * margin
    ah = 2.0 * min(seat['clr'][2], seat['clr'][3]) * margin
    e = float(aspect)
    return max(0.0, min(aw / (1.0 + 2 * KEYLINE), ah / (e + 2 * KEYLINE)))


def seat_region(r, hd_ref=10.2, base_px=205.0, margin=0.82, rows=1, row=0):
    """Attach the geo-lock to one region: anchor + a size in map degrees.

    `base_px` is the deck's size at the beat scale (the spec's `logo_w`), kept as
    the ceiling so a unit that would allow a bigger mark does not outgrow the
    authored deck. `hd_ref` is the beat zoom, where that pixel size was authored.
    The result is a width in local degrees, so the renderer's only size input is
    the camera (`w = geo_w · H / hd`): zoom out 2×, the mark shrinks 2×.
    """
    ring = widest_ring(r['rings'])
    seat = unit_seat(ring)
    if rows > 1:
        # Two brands headquartered in ONE unit (Bavaria: BMW + Adidas; Baden-
        # Württemberg: Mercedes + SAP). Their seats would be the same point, so
        # the unit's vertical room is split into `rows` bands and each mark gets
        # its own — still inside the polygon, still locked to it, no screen-space
        # offset. A brand per unit (the Japan set) never enters this branch.
        span = 2.0 * min(seat['clr'][2], seat['clr'][3]) / rows
        dy = (row - (rows - 1) / 2.0) * span
        seat = dict(seat, lat=seat['lat'] + dy,
                    clr=(seat['clr'][0], seat['clr'][1], span / 2.0, span / 2.0))
    br = r.get('brand') or {}
    aspect = logo_aspect(br.get('file'), br.get('crop'),
                         wordmark=br.get('wordmark'),
                         font_size=br.get('wordmark_font_size', 112))
    fit = mark_fit(seat, aspect, margin)
    # The four cardinal clearances bound the rectangle only at the anchor's own
    # latitude/longitude: on a unit that tapers away from its seat (Kanagawa's
    # coast, Tokyo's bay side) a rectangle built from them can still clip a
    # corner. Walk the width down until all four footprint corners are inside the
    # polygon — the analytic fit is the start, the polygon is the judge.
    cs = math.cos(math.radians(seat['lat']))
    e = float(aspect)
    hw, hh = (1.0 + 2 * KEYLINE) / 2.0, (e + 2 * KEYLINE) / 2.0
    def footprint_inside(width):
        # Corner-only tests miss concave coasts: both corners can be land while
        # the long edge between them crosses a bay or a narrow peninsula neck.
        # Probe each edge densely and shrink until the whole rectangular ink
        # footprint stays in the same prefecture.
        steps = 48
        for i in range(steps + 1):
            f = i / steps
            points = (
                (seat['lon'] + (-hw + 2 * hw * f) * width / cs,
                 seat['lat'] - hh * width),
                (seat['lon'] + (-hw + 2 * hw * f) * width / cs,
                 seat['lat'] + hh * width),
                (seat['lon'] - hw * width / cs,
                 seat['lat'] + (-hh + 2 * hh * f) * width),
                (seat['lon'] + hw * width / cs,
                 seat['lat'] + (-hh + 2 * hh * f) * width),
            )
            if any(not inside([ring], lo, la) for lo, la in points):
                return False
        return True

    while fit > 0.02 and not footprint_inside(fit):
        fit *= 0.96
    base = float(base_px) * float(hd_ref) / float(H)      # same unit as `fit`
    geo = min(fit, base)
    r['anchor'] = (float(seat['lon']), float(seat['lat']))
    r['geo_w'] = float(geo)
    # `logo_sprite` fits into width × (width · LOGO_MAX_H): a mark squarer than
    # that is height-limited and comes out narrower than the width it was asked
    # for. `geo_w` is the INK width in degrees, so the request has to be scaled
    # back up for those marks or the fit would be violated by the caller.
    r['spr_scale'] = max(1.0, float(aspect) / LOGO_MAX_H)
    r['seat_clr'] = seat['clr']
    r['logo_aspect'] = float(aspect)
    return r


# --------------------------------------------------------------------------- #
# draw: logo deck
# --------------------------------------------------------------------------- #
def _emit_mark(fr, r, view, t, lead, b, deck):
    """One mark: its ink centre pinned to its seat, its size a map distance."""
    t0 = r['t_on'] + lead
    if t < t0:
        return
    hd = float(getattr(view, 'hd', 0) or 0)
    if hd <= 0:
        return
    w = float(r.get('geo_w') or 0.0) * H / hd
    if w <= 1.0:
        return
    spr = _sprite(r, w * float(r.get('spr_scale') or 1.0))
    ax, ay = view(r['anchor'][0], r['anchor'][1])
    ink = spr.info.get('ink') or (0, 0, spr.width, spr.height)
    ox = (ink[0] + ink[2]) / 2.0 - spr.width / 2.0
    oy = (ink[1] + ink[3]) / 2.0 - spr.height / 2.0
    al, sc = env(t, t0, b, 0.34, 0.30)
    if al <= 0:
        return
    # spring pop: 0 -> 106 % -> 100 %, the house anim-kit envelope. The fit keeps
    # 18 % of the unit free, so the overshoot stays inside the polygon.
    age = t - t0
    pop = 1.0 + 0.06 * math.sin(min(1.0, max(0.0, age / 0.34)) * math.pi) \
        if age < 0.34 else 1.0
    paste(fr, spr, ax - ox, ay - oy, al=al * deck, sc=sc * pop)


def draw_logo(fr, view, e, t):
    """The deck: every mark that has arrived, nailed to the map.

    There is no layout pass, no separation cascade and no culling rule here. A
    mark's anchor is a lon/lat (the pole of inaccessibility of its own admin-1
    polygon) and its size is a distance in degrees, so a pan translates it with
    its land and a zoom-out shrinks it by exactly the map's own factor. Because
    each mark is sized to fit inside its own polygon, two marks of two different
    prefectures cannot collide either — the land separates them, not a solver.

    A mark whose land leaves the frame slides out with it (the sprite is clipped
    by the frame edge). It is never dropped, faded early or clamped, which is
    what made Toyota/Nissan/Suzuki blink out mid-pan in the earlier build.
    """
    lead = float(e.get('lead') or 0.0)
    b = float(e.get('b') or 1e9)
    deck = 1.0
    off = e.get('t_off')
    if off is not None and t > off:
        deck = 1.0 - min(1.0, (t - off) / 0.35)
        if deck <= 0:
            return
    regions = e['regions']
    if e.get('policy') == 'active':
        r = active_region(regions, t, lead)
        regions = [r] if r and r.get('display_mode') != 'callout' else []
    for r in regions:
        if r.get('display_mode') == 'callout':
            continue
        _emit_mark(fr, r, view, t, lead, b, deck)


def _sprite(r, w):
    # Quantised width: the deck follows the zoom, so a continuously varying w
    # minted a new sprite every frame (hundreds of 300x300 RGBA buffers — the US
    # sheet render was OOM-killed on it). Fine steps below 120 px, 6 px above;
    # both are invisible on screen.
    step = 1 if w < 64 else 2 if w < 150 else 4
    w = max(8, int(round(float(w) / step)) * step)
    br = r.get('brand') or {}
    key = (br.get('file'), br.get('wordmark'), int(w), tuple(br.get('crop') or ()),
           int(br.get('wordmark_font_size', 112)))
    if key in _SPRITES:
        return _SPRITES[key]
    if len(_SPRITES) > 240:
        _SPRITES.clear()
    if br.get('file'):
        s = logo_sprite(br['file'], int(w), height=int(w * LOGO_MAX_H),
                        crop=br.get('crop'))
    else:
        s = wordmark_sprite(br.get('wordmark'), int(w),
                             font_size=br.get('wordmark_font_size', 112),
                             max_height=int(w * LOGO_MAX_H))
    _SPRITES[key] = s
    return s


_SPRITES = {}
LOGO_MAX_H = 0.74          # tallest mark = 74 % of the deck width (Honda/H)


# --------------------------------------------------------------------------- #
# QC helpers used by the builder
# --------------------------------------------------------------------------- #
def active_region(regions, t, lead=0.0):
    """Return the newest arrived entry; this is the single visible beat."""
    live = [r for r in regions if float(t) >= float(r['t_on']) + float(lead)]
    return max(live, key=lambda r: (float(r['t_on']), str(r['key']))) if live else None


def deck(regions, view, t, lead=0.0, logo_w=None, rigid=None,
         policy='cumulative', t_off=None):
    """Public: the deck at `t` — one entry per mark that has arrived.

    `box` is the drawn footprint (keyline and shadow included) and `ink` the
    mark's own rectangle; `seat` is the anchor on screen. The builder's
    self-check uses `ink` against the unit polygon (a mark may not leave its
    prefecture) and `seat` against the camera (it may not drift from it).
    `logo_w`/`rigid` are accepted for older callers and ignored: the size is the
    region's `geo_w` and the deck has no layout state any more.
    """
    hd = float(getattr(view, 'hd', 0) or 0)
    out = []
    if policy == 'active':
        current = active_region(regions, t, lead)
        if current is None or current.get('display_mode') == 'callout' or \
                (t_off is not None and float(t) >= float(t_off) + 0.35):
            return out
        regions = [current]
    for r in regions:
        if r.get('display_mode') == 'callout':
            continue
        t0 = r['t_on'] + lead
        if t < t0 or hd <= 0:
            continue
        w = float(r.get('geo_w') or 0.0) * H / hd
        if w <= 1.0:
            continue
        spr = _sprite(r, w * float(r.get('spr_scale') or 1.0))
        ax, ay = view(r['anchor'][0], r['anchor'][1])
        ink = spr.info.get('ink') or (0, 0, spr.width, spr.height)
        ox = (ink[0] + ink[2]) / 2.0 - spr.width / 2.0
        oy = (ink[1] + ink[3]) / 2.0 - spr.height / 2.0
        x, y = ax - ox, ay - oy
        box = spr.info.get('box') or (0, 0, spr.width, spr.height)
        # how much of the mark's ink is inside the frame (1 = whole)
        l, tp = x - spr.width / 2 + ink[0], y - spr.height / 2 + ink[1]
        rr, bt = x - spr.width / 2 + ink[2], y - spr.height / 2 + ink[3]
        on = max(0.0, min(rr, W) - max(l, 0.0)) * max(0.0, min(bt, H) - max(tp, 0.0))
        edge = on / max(1.0, (rr - l) * (bt - tp))
        out.append(dict(key=r['key'], x=x, y=y, seat=(ax, ay),
                        w=box[2] - box[0], h=box[3] - box[1],
                        box=(x - spr.width / 2 + box[0], y - spr.height / 2 + box[1],
                             x - spr.width / 2 + box[2], y - spr.height / 2 + box[3]),
                        ink=(l, tp, rr, bt), t0=t0, edge=edge))
    return out
