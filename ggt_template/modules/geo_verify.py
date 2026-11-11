"""Ground-truth geo + fact verification. Headless, no AI.

Checks the compiled plan against public data:
  * pins      — network nodes / place labels vs Natural Earth 10m populated
                places (landing_cities.json) and NE marine centroids
                (marine_places.json); a pin > PIN_TOL_KM away is auto-snapped.
  * country   — a pin tagged with an NE country must fall inside that NE
                admin-0 polygon (buffered for coasts).
  * borders   — FlagFill/CountryFill rings vs NE admin-0 (IoU ≥ BORDER_IOU);
                mismatch auto-replaces the rings with NE.
  * cables    — each link starts/ends at an NE landing city, is sea-only
                (land fraction ≤ CABLE_LAND_MAX except declared terrestrial
                crossings) and its length is 1.0–CABLE_DETOUR_MAX × great
                circle. TeleGeography cable-geo is CC BY-NC-SA and not used.
  * distances/areas — "N km/miles" or "N km²/square miles" in narration vs
                great-circle between the beat's places / NE country area
                (±DIST_TOL); mismatch blocks.
  * numbers   — every figure spoken in narration (digits or words) must
                appear in sources.json claims; mismatch blocks (the approved
                script is never rewritten automatically).

Each finding is a frame_qc-style check dict with a fix rule or None.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = ROOT / 'data'
NE_ADMIN0 = Path('/tmp/ne/ne_10m_admin_0_countries.shp')
NE_LAND = Path('/tmp/ne/ne_50m_land.shp')

PIN_TOL_KM = 25.0
COUNTRY_BUF_DEG = 0.35
BORDER_IOU = 0.90
CABLE_LAND_MAX = 0.15
CABLE_DETOUR_MAX = 2.6
CABLE_SEA_DETOUR_MAX = 1.35
CABLE_EXCESS_KM = 250.0
DIST_TOL = 0.10

_CACHE = {}


def _check(name, ok, detail, fix=None, beat='', t=None, metric=0, limit=0, **kw):
    d = {'name': name, 'pass': bool(ok), 'beat': beat, 't': t, 'metric': metric,
         'limit': limit, 'detail': detail, 'fix': None if ok else fix}
    d.update(kw)
    return d


def haversine_km(a, b):
    lon1, lat1 = map(math.radians, a)
    lon2, lat2 = map(math.radians, b)
    dlon, dlat = lon2 - lon1, lat2 - lat1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * 6371.0088 * math.asin(min(1.0, math.sqrt(h)))


def _json(name):
    if name not in _CACHE:
        p = DATA / name
        _CACHE[name] = json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {}
    return _CACHE[name]


def gazetteer():
    g = {}
    for cid, c in (_json('landing_cities.json').get('cities') or {}).items():
        g[cid] = {'name': c['name'], 'lon': float(c['lon']), 'lat': float(c['lat']),
                  'adm0': c.get('adm0'), 'src': 'NE populated places'}
    for cid, c in (_json('cities_all_used.json').get('cities') or {}).items():
        g.setdefault(cid, {'name': c.get('name', cid), 'lon': float(c['lon']),
                           'lat': float(c['lat']), 'adm0': c.get('adm0'),
                           'src': 'NE populated places'})
    for pid, c in (_json('marine_places.json').get('places') or {}).items():
        g.setdefault(pid, {'name': c['name'], 'lon': float(c['lon']), 'lat': float(c['lat']),
                           'adm0': None, 'src': 'NE marine', 'marine': True})
    return g


def _by_name(g):
    out = {}
    for k, v in g.items():
        out.setdefault(str(v['name']).lower(), (k, v))
    return out


def ne_country(name):
    key = ('adm0', name)
    if key in _CACHE:
        return _CACHE[key]
    geom = None
    if NE_ADMIN0.is_file():
        import shapefile
        from shapely.geometry import shape
        r = shapefile.Reader(str(NE_ADMIN0))
        fields = [f[0] for f in r.fields[1:]]
        want = name.strip().lower()
        best = None
        for rec, shp in zip(r.iterRecords(), r.iterShapes()):
            d = dict(zip(fields, rec))
            # ADMIN exact wins; SOVEREIGNT alone would match overseas territories.
            for rank, k in enumerate(('ADMIN', 'NAME_LONG', 'NAME', 'NAME_EN')):
                if str(d.get(k) or '').strip().lower() == want:
                    if best is None or rank < best[0]:
                        best = (rank, shp)
                    break
            if best and best[0] == 0:
                break
        if best:
            geom = shape(best[1].__geo_interface__)
    _CACHE[key] = geom
    return geom


def ne_land():
    if 'land' not in _CACHE:
        geom = None
        if NE_LAND.is_file():
            import shapefile
            from shapely.geometry import shape
            from shapely.ops import unary_union
            r = shapefile.Reader(str(NE_LAND))
            geom = unary_union([shape(s.__geo_interface__) for s in r.iterShapes()])
            from shapely.prepared import prep
            _CACHE['land_prep'] = prep(geom)
        _CACHE['land'] = geom
    return _CACHE['land']


def _equal_area(geom):
    """Approximate equal-area (lon·cos(lat0)) for IoU/area at country scale."""
    from shapely.affinity import scale
    lat0 = geom.centroid.y
    return scale(geom, xfact=math.cos(math.radians(lat0)), yfact=1.0, origin=(0, 0))


def area_km2(geom):
    ea = _equal_area(geom)
    return ea.area * (111.32 ** 2)


# ---------------------------------------------------------------------------

def check_pins(plan):
    g = gazetteer()
    byname = _by_name(g)
    out = []
    for e in plan.get('elements') or []:
        if e.get('kind') == 'factory_network':
            for n in e.get('nodes') or []:
                ref = g.get(n.get('id')) or (byname.get(str(n.get('name', '')).lower()) or (None, None))[1]
                if not ref:
                    out.append(_check('geo_pin', False, f"GEO_PIN {n.get('id')} not in Natural Earth gazetteer",
                                      fix=None, place=n.get('id')))
                    continue
                d = haversine_km((float(n['lon']), float(n['lat'])), (ref['lon'], ref['lat']))
                out.append(_check('geo_pin', d <= PIN_TOL_KM,
                                  f"GEO_PIN {n.get('id')} {d:.1f} km from NE ({ref['src']})",
                                  fix='geo_snap_pin', metric=round(d, 2), limit=PIN_TOL_KM,
                                  place=n.get('id'), ref=[ref['lon'], ref['lat']]))
                if ref.get('adm0'):
                    out.append(check_point_in_country(n.get('id'), (float(n['lon']), float(n['lat'])),
                                                      ref['adm0']))
        if e.get('kind') == 'factory_maplabel' and e.get('lon') is not None:
            txt = str(e.get('text') or e.get('txt') or '')
            hit = byname.get(txt.lower())
            if not hit:
                continue  # country/sea names checked by borders/marine
            _, ref = hit
            d = haversine_km((float(e['lon']), float(e['lat'])), (ref['lon'], ref['lat']))
            tol = PIN_TOL_KM if not ref.get('marine') else 400.0
            out.append(_check('geo_pin', d <= tol,
                              f"GEO_PIN label '{txt}' {d:.1f} km from NE ({ref['src']})",
                              fix='geo_snap_pin', metric=round(d, 2), limit=tol,
                              place=txt, ref=[ref['lon'], ref['lat']]))
    return out


def check_point_in_country(pid, ll, country):
    from shapely.geometry import Point
    geom = ne_country(country)
    if geom is None:
        return _check('geo_country', True, f"GEO_COUNTRY {pid}: NE {country} unavailable (skipped)")
    ok = geom.buffer(COUNTRY_BUF_DEG).contains(Point(ll))
    return _check('geo_country', ok, f"GEO_COUNTRY {pid} {'inside' if ok else 'outside'} NE {country}",
                  fix='geo_snap_pin', place=pid)


def check_borders(plan):
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    out = []
    for e in plan.get('elements') or []:
        if e.get('kind') not in ('factory_flagfill', 'factory_countryfill'):
            continue
        name = e.get('country')
        rings = e.get('rings') or []
        ne = ne_country(name) if name else None
        if ne is None:
            out.append(_check('geo_border', True, f"GEO_BORDER {name}: NE unavailable (skipped)"))
            continue
        try:
            ours = unary_union([Polygon(r).buffer(0) for r in rings if len(r) >= 3])
        except Exception as exc:
            out.append(_check('geo_border', False, f"GEO_BORDER {name}: bad rings ({exc})",
                              fix='geo_replace_rings', country=name))
            continue
        a, b = _equal_area(ours), _equal_area(ne.buffer(0))
        inter = a.intersection(b).area
        union = a.union(b).area or 1e-9
        iou = inter / union
        out.append(_check('geo_border', iou >= BORDER_IOU,
                          f"GEO_BORDER {name} IoU={iou:.3f} vs NE admin-0",
                          fix='geo_replace_rings', metric=round(iou, 4), limit=BORDER_IOU,
                          country=name))
    return out


def _land_frac(path):
    ne_land()
    prep = _CACHE.get('land_prep')
    if prep is None or len(path) < 2:
        return 0.0
    from shapely.geometry import Point
    pts = []
    for (x0, y0), (x1, y1) in zip(path, path[1:]):
        for k in range(4):
            u = k / 4.0
            pts.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * u))
    pts.append(path[-1])
    inner = pts[2:-2] or pts  # endpoints are on the coast by design
    return sum(1 for p in inner if prep.contains(Point(p))) / max(len(inner), 1)


def check_cables(plan):
    g = gazetteer()
    out = []
    for e in plan.get('elements') or []:
        if e.get('kind') != 'factory_network':
            continue
        nodes = {n['id']: n for n in e.get('nodes') or []}
        terr = {tuple(sorted(x)) for x in (e.get('terrestrial_crossings') or [])}
        for ln in e.get('links') or []:
            a, b = ln.get('a'), ln.get('b')
            lid = ln.get('id') or f'{a}-{b}'
            for end in (a, b):
                if end not in g:
                    out.append(_check('geo_cable', False, f"GEO_CABLE {lid}: endpoint {end} not an NE landing city",
                                      fix=None))
            path = [(float(x), float(y)) for x, y in (ln.get('path') or [])]
            if len(path) < 2 and a in nodes and b in nodes:
                path = [(nodes[a]['lon'], nodes[a]['lat']), (nodes[b]['lon'], nodes[b]['lat'])]
            if len(path) < 2:
                continue
            length = sum(haversine_km(p, q) for p, q in zip(path, path[1:]))
            is_terr = tuple(sorted((a, b))) in terr
            base, base_name = haversine_km(path[0], path[-1]) or 1e-6, 'great circle'
            limit = CABLE_DETOUR_MAX
            if e.get('sea_only') and not is_terr:
                # Sea cables are judged against the shortest public sea path
                # (Natural Earth land mask), not the great circle over land.
                try:
                    from .searoute import sea_path
                    sp = sea_path(path[0][0], path[0][1], path[-1][0], path[-1][1])
                    sl = sum(haversine_km(p, q) for p, q in zip(sp, sp[1:]))
                    if sl > 0:
                        base, base_name, limit = sl, 'shortest sea path', CABLE_SEA_DETOUR_MAX
                except Exception:
                    pass
            ratio = length / base
            # Short hops drawn orthogonally may bloat the ratio; allow a small
            # absolute excess so only real misroutes fail.
            ok_len = 0.95 <= ratio <= limit or 0 <= (length - base) <= CABLE_EXCESS_KM
            out.append(_check('geo_cable', ok_len,
                              f"GEO_CABLE {lid} length {length:.0f} km = {ratio:.2f}× {base_name}",
                              fix=None, metric=round(ratio, 3), limit=limit))
            if e.get('sea_only') and tuple(sorted((a, b))) not in terr:
                lf = _land_frac(path)
                out.append(_check('geo_cable', lf <= CABLE_LAND_MAX,
                                  f"GEO_CABLE {lid} land fraction {lf:.2f} (sea-only cable)",
                                  fix=None, metric=round(lf, 3), limit=CABLE_LAND_MAX))
    return out


# ---------------------------------------------------------------------------
# Narration numbers
# ---------------------------------------------------------------------------

_ONES = {'zero': 0, 'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6,
         'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'eleven': 11, 'twelve': 12,
         'thirteen': 13, 'fourteen': 14, 'fifteen': 15, 'sixteen': 16,
         'seventeen': 17, 'eighteen': 18, 'nineteen': 19}
_TENS = {'twenty': 20, 'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60,
         'seventy': 70, 'eighty': 80, 'ninety': 90}
_SCALE = {'hundred': 100, 'thousand': 1000, 'million': 1_000_000, 'billion': 1_000_000_000}
# Numbers that are idiom, not a figure ("one sea", "one narrow sea").
_IDIOM_ONES = {1}


def _words_to_numbers(text):
    """Return numbers spelled in words, incl. years like 'twenty twenty-four'."""
    toks = re.findall(r"[a-z]+", text.lower().replace('-', ' '))
    nums = []
    i = 0
    while i < len(toks):
        t = toks[i]
        if t in _TENS or t in _ONES or t in _SCALE:
            cur = 0
            total = 0
            parts = []
            j = i
            while j < len(toks) and (toks[j] in _TENS or toks[j] in _ONES or toks[j] in _SCALE
                                     or toks[j] == 'and'):
                w = toks[j]
                if w == 'and':
                    j += 1
                    continue
                if w in _ONES:
                    cur += _ONES[w]
                elif w in _TENS:
                    # "twenty twenty four" = year: a second tens word starts a new pair
                    if cur and cur % 100 >= 10 and cur < 100:
                        parts.append(cur)
                        cur = 0
                    cur += _TENS[w]
                else:
                    cur = max(cur, 1) * _SCALE[w]
                    if _SCALE[w] >= 1000:
                        total += cur
                        cur = 0
                j += 1
            total += cur
            if parts and len(parts) == 1 and 10 <= parts[0] <= 21 and total < 100:
                nums.append(parts[0] * 100 + total)  # year
            else:
                nums.extend(parts + [total])
            i = j
        else:
            i += 1
    return nums


def narration_numbers(text):
    nums = [float(x.replace(',', '')) for x in re.findall(r'\d[\d,]*(?:\.\d+)?', text)
            if not re.match(r'^\d+-\d', x)]
    # skip digits inside system names like AAE-1
    named = set(re.findall(r'[A-Z]{2,}-(\d+)', text))
    nums = [n for n in nums if str(int(n)) not in named]
    nums += [float(n) for n in _words_to_numbers(text)]
    return [n for n in nums if n not in _IDIOM_ONES]


def source_numbers(sources):
    blob = ' '.join(f"{c.get('claim', '')} {c.get('source', '')}"
                    for c in (sources or {}).get('claims') or [])
    nums = {float(x.replace(',', '')) for x in re.findall(r'\d[\d,]*(?:\.\d+)?', blob)}
    nums |= {float(n) for n in _words_to_numbers(blob)}
    low = blob.lower()
    for w, n in {'three': 3, 'two': 2, 'four': 4, 'multiple': None}.items():
        if n and w in low:
            nums.add(float(n))
    return nums, blob


def check_numbers(story, sources):
    out = []
    have, blob = source_numbers(sources)
    for b in (story or {}).get('beats') or []:
        text = str(b.get('narration') or '')
        for n in narration_numbers(text):
            ok = n in have
            out.append(_check('fact_number', ok,
                              f"FACT_NUMBER {b.get('id')}: spoken {n:g} "
                              f"{'in' if ok else 'NOT in'} sources.json",
                              fix=None, beat=str(b.get('id') or ''), metric=n))
    return out


_DIST_RE = re.compile(r'(\d[\d,]*(?:\.\d+)?)\s*(km|kilomet(?:er|re)s?|miles?)\b(?!\s*(?:²|2|squared))', re.I)
_AREA_RE = re.compile(r'(\d[\d,]*(?:\.\d+)?)\s*(km²|km2|square\s+kilomet(?:er|re)s?|square\s+miles?)', re.I)


def check_distances_areas(story, plan=None):
    g = gazetteer()
    byname = _by_name(g)
    out = []
    for b in (story or {}).get('beats') or []:
        text = f"{b.get('narration') or ''} {b.get('caption') or ''}"
        places = [v for k, v in byname.items() if re.search(rf'\b{re.escape(k)}\b', text.lower())]
        for m in _DIST_RE.finditer(text):
            val = float(m.group(1).replace(',', ''))
            km = val * (1.609344 if m.group(2).lower().startswith('mile') else 1.0)
            if len(places) < 2:
                out.append(_check('geo_distance', False,
                                  f"GEO_DISTANCE {b.get('id')}: {m.group(0)} with <2 known places to verify",
                                  fix=None, beat=str(b.get('id') or '')))
                continue
            (_, p), (_, q) = places[0], places[1]
            true = haversine_km((p['lon'], p['lat']), (q['lon'], q['lat']))
            err = abs(km - true) / max(true, 1e-6)
            out.append(_check('geo_distance', err <= DIST_TOL,
                              f"GEO_DISTANCE {b.get('id')}: {m.group(0)} vs {p['name']}–{q['name']} {true:.0f} km",
                              fix=None, beat=str(b.get('id') or ''), metric=round(err, 3), limit=DIST_TOL))
        for m in _AREA_RE.finditer(text):
            val = float(m.group(1).replace(',', ''))
            km2 = val * (2.589988 if 'mile' in m.group(2).lower() else 1.0)
            name = None
            for f in (plan or {}).get('elements') or []:
                if f.get('kind') in ('factory_flagfill', 'factory_countryfill') and f.get('country'):
                    if str(f['country']).lower() in text.lower():
                        name = f['country']
            geom = ne_country(name) if name else None
            if geom is None:
                out.append(_check('geo_area', False,
                                  f"GEO_AREA {b.get('id')}: {m.group(0)} with no NE country to verify",
                                  fix=None, beat=str(b.get('id') or '')))
                continue
            true = area_km2(geom)
            err = abs(km2 - true) / max(true, 1e-6)
            out.append(_check('geo_area', err <= DIST_TOL,
                              f"GEO_AREA {b.get('id')}: {m.group(0)} vs NE {name} {true:,.0f} km²",
                              fix=None, beat=str(b.get('id') or ''), metric=round(err, 3), limit=DIST_TOL))
    return out


def verify(plan, story, sources):
    checks = []
    checks += check_pins(plan)
    checks += check_borders(plan)
    checks += check_cables(plan)
    checks += check_distances_areas(story, plan)
    checks += check_numbers(story, sources)
    return checks


# ---------------------------------------------------------------------------
# Auto-correct rules (bounded; called by frame_qc.apply_rules)
# ---------------------------------------------------------------------------

def rule_snap_pins(plan, story, params):
    g = gazetteer()
    byname = _by_name(g)
    moved = 0
    for e in plan.get('elements') or []:
        if e.get('kind') == 'factory_network':
            for n in e.get('nodes') or []:
                ref = g.get(n.get('id'))
                if ref and haversine_km((n['lon'], n['lat']), (ref['lon'], ref['lat'])) > PIN_TOL_KM:
                    n['lon'], n['lat'] = ref['lon'], ref['lat']
                    moved += 1
        if e.get('kind') == 'factory_maplabel' and e.get('lon') is not None:
            hit = byname.get(str(e.get('text') or '').lower())
            if hit and not hit[1].get('marine'):
                ref = hit[1]
                if haversine_km((float(e['lon']), float(e['lat'])), (ref['lon'], ref['lat'])) > PIN_TOL_KM:
                    e['lon'], e['lat'] = ref['lon'], ref['lat']
                    moved += 1
    old = params.get('geo_snapped', 0)
    params['geo_snapped'] = old + moved
    return old, params['geo_snapped']


def rule_replace_rings(plan, story, params):
    replaced = 0
    for e in plan.get('elements') or []:
        if e.get('kind') not in ('factory_flagfill', 'factory_countryfill'):
            continue
        geom = ne_country(e.get('country') or '')
        if geom is None:
            continue
        polys = list(getattr(geom, 'geoms', None) or [geom])
        rings = [[(float(x), float(y)) for x, y in p.exterior.coords] for p in polys]
        if rings != e.get('rings'):
            e['rings'] = rings
            replaced += 1
    old = params.get('geo_rings', 0)
    params['geo_rings'] = old + replaced
    return old, params['geo_rings']
