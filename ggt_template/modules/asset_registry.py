"""ASSET_REUSE — the factory's existing assets must be used, and must exist.

Why this module exists (2026-11-14 audit): the Inchon / Red Sea passes hand-built
their own props, medallions and explosions in `work/incheon` and `globe_flip`
instead of the factory's frozen asset library, so `assets/icons/extrude` (28 3D
props), `assets/blasts` (14 Kenney CC0 plates), `assets/portraits` and the
octagon medallion never reached the render. The result read as a diagram, not a
CGTN-grade shot. This registry is the gate that stops that from happening again:

* `inventory()` — every asset family actually on disk (name, count, licence).
* `references(elements, plan)` — what a plan/element list actually points at.
* `check_asset_reuse(...)` — blocking when a referenced asset does not exist,
  blocking when a beat type that requires a family (medallion / hero prop /
  impact) is built without it, warning when a required family is unused.

Usage
-----
    from modules.asset_registry import check_asset_reuse, inventory
    findings = check_asset_reuse(elements, total=10.0)      # in modules.qc
    python3 -m modules.asset_registry                        # markdown inventory

The gate never renders and never edits an asset.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .core import ROOT

# family -> (folder, glob, what it is / licence note)
FAMILIES = {
    'extrude': ('assets/icons/extrude', '*.png',
                'Extruded 3D icon props (ship, carrier, tank, jet, wtc, dam, rocket …) — hand-built, CC0/own'),
    'silhouette': ('assets/icons/silhouette', '*.png',
                   'Flat silhouettes for CountGrid / front-line rows — CC0 Openclipart/FreeSVG'),
    'fluent_color': ('assets/icons/fluent_color', '*.png',
                     'Colour fluent icons for inset cards / stat pills — MIT (Microsoft Fluent)'),
    'system': ('assets/icons/system', '*.png',
               'System glyphs (rings, arrows, pins) — MIT'),
    'props': ('assets/icons/props', '*.png',
              'Photographic cut-outs (soldier with rifle) — CC0'),
    'models3d': ('assets/models3d/props', '*.png',
                 '3D prop renders with shadow / y045 / y090 angles — MANIFEST.json categories, CC0/PD/CC-BY 3.0'),
    'blasts': ('assets/blasts', '*.png',
               'Kenney multi-frame explosion / fire / smoke plates — CC0'),
    'clouds': ('assets/clouds', '*.jpg',
               'Vendored cumulus photo plates for the cloud vignette — Pexels commercial-OK'),
    'emblems': ('assets/emblems', '*.svg',
                'Faction emblems (hammer & sickle) — PD Wikimedia'),
    'flags': ('assets/flags', '*.png',
              'Isometric flag cards (EG / SA / YE) — PD'),
    'portraits': ('assets/portraits', '*.jpg',
                  'Licensed portrait photographs for medallions — LOC / PD'),
    'graphics': ('assets/graphics', '*.png',
                 'Misc raster graphics (road sign base etc.) — own'),
    'qa_refs': ('QA/refs', '*.jpg',
                'Coggnize / GGT reference frames used by every REF_DIFF and copy check'),
    'qa_proof': ('QA/harvest_proof', '*.jpg',
                 'Frozen approved stills per module (A/B copy + ours)'),
    'street': ('data/street', '*.jpg',
               'Legal street-level plates (GSI / Sentinel-2 / OSM) — see LICENSES.md'),
    'basemap': ('data/basemap_cache', '*.jpg',
                'Pinned mercator + Blue Marble/bathymetry plates (PD)'),
    'fonts': ('assets/fonts', '*.ttf',
              'Display / serif / script faces — SIL OFL 1.1 or Apache 2.0, sha256 in assets/fonts/index.json'),
}

# A story type that needs these families to reach the 10/10 look. The gate
# warns (not blocks) when one is unused, so a deliberate exception is visible
# in the QC output instead of silently shipping without it.
REQUIRED_BY_STORY = {
    'military': {'extrude', 'blasts', 'portraits'},
    'history': {'portraits', 'extrude'},
    'infrastructure': {'extrude', 'silhouette'},
    'terrain': {'extrude'},
    'data': {'silhouette'},
    'borders': {'extrude'},
    'people': {'portraits'},
}

# keyword -> candidate stems, in preference order. Extend here when a beat needs
# a new prop; the resolver never invents a file.
PROP_ALIASES = {
    'carrier': ['pp_warship', 'pp_battleship', 'ship_large'],
    'warship': ['pp_warship', 'pp_battleship'],
    'battleship': ['pp_battleship', 'pp_warship'],
    'cargo_ship': ['pp_cargo_ship', 'ship_cargo_a'],
    'cargo': ['pp_cargo_ship', 'ship_cargo_a'],
    'ship': ['pp_cargo_ship', 'ship_cargo_a', 'ship_large'],
    'tank': ['pp_tank', 'weapon_turret'],
    'jet': ['pp_jet', 'pp_airplane'],
    'plane': ['pp_airplane', 'pp_jet'],
    'helicopter': ['pp_helicopter', 'pp_helicopter_alt'],
    'dam': ['pp_dam'],
    'factory': ['pp_factory'],
    'castle': ['pp_castle', 'castle_tower_base'],
    'pyramid': ['pp_pyramid'],
    'bridge': ['pp_bridge', 'bridge_castle'],
    'temple': ['pp_temple'],
    'oil_rig': ['pp_oil_rig'],
    'satellite': ['pp_satellite', 'nasa_satellite_acrim'],
    'rocket': ['nasa_atlas_rocket', 'nasa_rocket_ares1'],
    'shuttle': ['nasa_shuttle'],
    'cooling_tower': ['pp_cooling_tower'],
    'nuclear': ['pp_nuclear_plant'],
    'truck': ['pp_truck', 'car_truck'],
    'train': ['train_diesel', 'train_loco', 'train_bullet'],
    'skyscraper': ['skyscraper_a', 'skyscraper_b', 'skyscraper_c'],
    'house': ['house_a', 'house_c', 'house_f'],
    'tree': ['tree_oak', 'tree_pine'],
    # hand-built extruded icons (assets/icons/extrude)
    'wtc': ['wtc'], 'pentagon': ['pentagon'], 'airplane': ['airplane_3d'],
    'document': ['document'], 'astronaut': ['astronaut'], 'cannon': ['cannon'],
    'submarine': ['submarine'], 'flag_pole': ['flag_pole'], 'building': ['building'],
    'landmark': ['pyramid'],
}

_SKIP = {'LICENSES.md', 'README.md', 'MANIFEST.json', 'CATEGORY_COUNTS.json',
         'LIBRARY_sheet.jpg', 'LIBRARY_vs_REF.jpg', 'README', '.gitignore'}


# --------------------------------------------------------------------------- #
# prop terrain domain + material (2026-11-14)
# --------------------------------------------------------------------------- #
# A warship belongs on water and a tank on land. The basemap is real, so a
# miniature in the wrong terrain reads as an error at a glance (measured on
# stage 2: the tank sat on Japan's SW coast and the carrier hugged Honshu).
PROP_DOMAINS = {
    'sea': ('warship', 'battleship', 'carrier', 'destroyer', 'submarine', 'frigate',
            'cargo_ship', 'cargo', 'tanker', 'oil_rig', 'liner', 'ship', 'boat', 'ferry'),
    'air': ('helicopter', 'aeroplane', 'airplane', 'fighter', 'jet', 'satellite',
            'rocket', 'shuttle', 'spacecraft', 'space_station', 'astronaut',
            'external_tank', 'srb', 'drone'),
    'land': ('cooling_tower', 'satellite_dish', 'firetruck', 'ambulance',
             'artillery', 'soldier', 'troop', 'turret', 'cannon', 'tank', 'armor',
             'factory', 'nuclear', 'building', 'skyscraper', 'pyramid', 'temple',
             'castle', 'bridge', 'house', 'truck', 'train', 'plant', 'dam', 'silo',
             'rock', 'tree', 'cliff', 'flag_pole', 'character', 'car'),
}
_DOMAIN_KEYS = sorted(((k, dom) for dom, ks in PROP_DOMAINS.items() for k in ks),
                      key=lambda kv: -len(kv[0]))


def prop_domain(keyword=None, path=None):
    """'sea' | 'land' | 'air' | None for a prop keyword or library file."""
    words = [w for w in __import__('re').split(r'[^a-z0-9]+',
                                               str(keyword or '').lower()) if w]
    if path:
        words += [w for w in __import__('re').split(
            r'[^a-z0-9]+', Path(str(path)).stem.lower()) if w]
    full = '_'.join(words)
    for key, dom in _DOMAIN_KEYS:
        if key in full:
            return dom
    return None


# Restrained miniature materials: the GeoGlobeTales models are painted renders,
# not white clay. Tint keeps every rendered highlight and ambient-occlusion
# shadow (luminance is preserved; only chroma is laid over it).
PROP_MATERIALS = {
    # `navy` was (78,92,107): on the deep-teal sea (#033245, luma ~50) a warship
    # tinted to luma ~55 disappeared — the "261 ships" beat measured RGB
    # (42,51,59) against sea (3,50,69). Painted metal reads at luma 120–135
    # (measured on the ref4 destroyer), so the family tints are lifted and the
    # specular is kept: the render's own shading still does the modelling.
    'navy': dict(tint=(120, 134, 150), spec=0.42,
                 keys=('warship', 'battleship', 'carrier', 'destroyer', 'frigate',
                       'submarine', 'ship_large', 'ship_medium', 'ship_small',
                       'ship_ocean_liner')),
    'cargo': dict(tint=(158, 96, 74), spec=0.45,
                  keys=('cargo', 'tanker', 'container', 'ship_cargo')),
    'armor': dict(tint=(110, 122, 86), spec=0.35,
                  keys=('tank', 'armor', 'artillery', 'soldier', 'troop', 'turret',
                        'cannon', 'siege', 'truck')),
    'air': dict(tint=(146, 154, 166), spec=0.75,
                keys=('jet', 'fighter', 'aeroplane', 'airplane', 'helicopter',
                      'ingenuity')),
    'fire': dict(tint=(184, 51, 42), spec=0.55, keys=('firetruck', 'ambulance')),
    'infra': dict(tint=(116, 112, 102), spec=0.50,
                  keys=('oil_rig', 'factory', 'refinery', 'cooling_tower', 'nuclear',
                        'plant', 'silo', 'dam')),
    'space': dict(tint=(196, 199, 203), spec=0.85,
                  keys=('rocket', 'shuttle', 'satellite', 'spacecraft',
                        'space_station', 'astronaut', 'apollo', 'srb',
                        'external_tank', 'lm')),
    'wood': dict(tint=(120, 92, 66), spec=0.40,
                 keys=('boat_sail', 'boat_row', 'ship_pirate', 'bridge_castle',
                       'catapult', 'pirate')),
}
_MATERIAL_KEYS = sorted(((k, name) for name, spec in PROP_MATERIALS.items()
                         for k in spec['keys']), key=lambda kv: -len(kv[0]))


def prop_material(keyword=None, path=None):
    """(family, tint, spec) for a prop's material, or None to leave it clay."""
    words = [w for w in __import__('re').split(r'[^a-z0-9]+',
                                               str(keyword or '').lower()) if w]
    if path:
        words += [w for w in __import__('re').split(
            r'[^a-z0-9]+', Path(str(path)).stem.lower()) if w]
    full = '_'.join(words)
    for key, name in _MATERIAL_KEYS:
        if key in full:
            spec = PROP_MATERIALS[name]
            return name, tuple(spec['tint']), float(spec['spec'])
    return None


def terrain_ok(lon, lat, domain):
    """Is this point the right terrain for the prop's domain? (fine merc first)"""
    if domain not in ('sea', 'land'):
        return True
    try:
        from .searoute import is_ocean_fine, is_ocean
        try:
            wet = is_ocean_fine(float(lon), float(lat))
        except Exception:
            wet = is_ocean(float(lon), float(lat))
    except Exception:
        return True
    return bool(wet) if domain == 'sea' else (not wet)


def snap_terrain(lon, lat, domain, step=0.06, rings=14):
    """Nearest lon/lat of the prop's own terrain (never invents a place).

    Returns (lon, lat, moved_deg). A warship on land walks out to the nearest
    water; a tank on water walks in to the nearest shore.
    """
    if terrain_ok(lon, lat, domain):
        return float(lon), float(lat), 0.0
    return _snap_geo(lon, lat, domain, step=step, rings=rings)


def _snap_geo(lon, lat, domain, step=0.06, rings=14):
    import math
    best = None
    for r in range(1, rings + 1):
        rad = r * step
        n = max(8, int(round(2 * math.pi * r)))
        for k in range(n):
            ang = 2 * math.pi * k / n
            lo = lon + rad * math.cos(ang) / max(0.2, math.cos(math.radians(lat)))
            la = lat + rad * math.sin(ang)
            if la > 84 or la < -84:
                continue
            if terrain_ok(lo, la, domain):
                if best is None:
                    best = (lo, la, rad)
        if best is not None:
            break
    if best is None:
        return float(lon), float(lat), -1.0
    return best


def _family_files(folder, pattern):
    p = ROOT / folder
    if not p.is_dir():
        return []
    files = {f.name for f in p.glob(pattern) if f.name not in _SKIP}
    # 2026-11-15: portraits keep their sources at the top of the folder and the
    # house bust cut-outs in `cut/` (greyscale RGBA, one per source). The old
    # non-recursive glob only saw the .jpg sources, so an episode that placed a
    # HexInset reported "portraits unused" while using one.
    sfx = {Path(pattern).suffix.lower(), '.png', '.jpg', '.jpeg', '.webp'}
    files |= {f.name for f in p.glob('**/*')
              if f.is_file() and f.name not in _SKIP and f.parent != p
              and f.suffix.lower() in sfx}
    return sorted(files)


MANIFEST_COUNTS = {'models3d': ('assets/models3d/CATEGORY_COUNTS.json', 'count')}


def _manifest_count(folder):
    """Declared asset count when a heavy folder is not checked out locally."""
    spec = MANIFEST_COUNTS.get(folder)
    if not spec:
        return None, None
    p = ROOT / spec[0]
    if not p.is_file():
        return None, None
    try:
        doc = json.loads(p.read_text())
    except Exception:
        return None, None
    return int(doc.get(spec[1]) or 0), doc.get('categories')


def _prop_dir(family):
    folder = FAMILIES.get(family, ('', '', ''))[0]
    return ROOT / folder


def resolve_prop(keyword, yaw=0):
    """Resolve a prop keyword to a file in the frozen library.

    Order: models3d render (with `_y045`/`_y090` angle variants) → extruded icon
    → photographic cut-out in `assets/icons/props`. Returns
    `{'path', 'family', 'stem', 'yaw'}` or None. The render path
    (`extras.CutoutProp`) and the gate (`check_asset_reuse`) both call this, so
    a beat cannot ship a prop that the inventory does not have.
    """
    kw = str(keyword or '').lower().strip()
    if not kw:
        return None
    # a plan may name the file itself ('uss_reagan_cvn76.png'); resolve by stem
    if kw.endswith(('.png', '.jpg', '.jpeg')):
        kw = Path(kw).stem
    stems = PROP_ALIASES.get(kw) or []
    if not stems:
        stems = [f'pp_{kw}', kw]
    root3 = _prop_dir('models3d')
    for stem in stems:
        p = root3 / f'{stem}.png'
        if not p.is_file():
            continue
        out = {'path': str(p), 'family': 'models3d', 'stem': stem, 'yaw': int(round(yaw or 0))}
        if yaw:
            yp = root3 / f'{stem}_y{int(round(float(yaw))):03d}.png'
            if yp.is_file():
                out['path'] = str(yp)
        return out
    ext = _prop_dir('extrude')
    for stem in stems:
        p = ext / f'{stem}.png'
        if p.is_file():
            return {'path': str(p), 'family': 'extrude', 'stem': stem, 'yaw': 0}
    props = _prop_dir('props')
    for stem in stems + [kw]:
        for cand in (props / f'{stem}.png', props / f'{stem}.jpg'):
            if cand.is_file():
                return {'path': str(cand), 'family': 'icons/props', 'stem': stem, 'yaw': 0}
    return None


def prop_reference(keyword, yaw=0):
    """(family, filename) a prop keyword resolves to, for `references()`."""
    hit = resolve_prop(keyword, yaw=yaw)
    return (hit['family'], Path(hit['path']).name) if hit else (None, None)


def inventory():
    """{family: {'folder', 'count', 'files', 'note', 'manifest'}} for what is on disk.

    `manifest` carries the declared count/categories for a family whose folder
    is too heavy to check out everywhere (models3d props); a CI or a partial
    clone then still reports the true library size instead of 0.
    """
    out = {}
    for fam, (folder, pattern, note) in FAMILIES.items():
        files = _family_files(folder, pattern)
        declared, cats = _manifest_count(fam)
        out[fam] = {'folder': folder, 'count': len(files), 'files': files, 'note': note,
                    'manifest': ({'count': declared, 'categories': cats}
                                 if declared is not None else None)}
    return out


# --------------------------------------------------------------------------- #
# what a plan actually references
# --------------------------------------------------------------------------- #
def _iter_strings(obj, depth=0):
    if depth > 6:
        return
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _iter_strings(v, depth + 1)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _iter_strings(v, depth + 1)


def references(elements, plan=None):
    """Asset families + file names a plan/element list points at."""
    inv = {fam: set(meta['files']) for fam, meta in inventory().items()}
    names_any = set().union(*inv.values()) if inv else set()
    used = {fam: set() for fam in inv}
    missing = []
    strings = list(_iter_strings(elements or [])) + list(_iter_strings(plan or {}))
    for s in strings:
        base = Path(str(s)).name
        for fam, files in inv.items():
            if base and base in files:
                used[fam].add(base)
    # portrait names referenced by name rather than file
    for e in elements or []:
        if e.get('kind') != 'factory_medallion':
            continue
        name = (e.get('name') or '').lower()
        for f in inv.get('portraits', ()):
            stem = Path(f).stem.lower()
            if stem.split('_')[0] in name or name.split()[0] in stem:
                used['portraits'].add(f)
    # prop keywords resolve through the library (models3d / extrude / props)
    for e in elements or []:
        if e.get('kind') not in ('factory_prop', 'ref4_prop'):
            continue
        fam, fname = prop_reference(e.get('name') or '', yaw=e.get('yaw') or 0)
        if fam and fname:
            used.setdefault(fam, set()).add(fname)
        elif (e.get('name') or '').strip():
            missing.append(f"prop:{e.get('name')}")
    # basemap / street plates named by plan
    for s in strings:
        low = str(s).lower()
        if 'merc_' in low or 'bm_land' in low:
            used['basemap'].add(Path(low).name)
        if low.endswith('.jpg') or low.endswith('.png'):
            if Path(low).name not in names_any:
                if 'assets/' in low or '/ggt_template/' in low or low.startswith('data/'):
                    missing.append(str(s))
    return used, missing


def assets_by_beat(elements, total=10.0):
    """{(family, name): [t0, t1]} so the ledger can say which beat used what."""
    span = {}
    for e in elements or []:
        t0, t1 = float(e.get('a') or 0.0), float(e.get('b') or total)
        for s in _iter_strings(e):
            base = Path(str(s)).name
            span.setdefault(base, []).append((t0, t1))
    return span


# --------------------------------------------------------------------------- #
# the gate
# --------------------------------------------------------------------------- #
def check_asset_reuse(elements, plan=None, total=10.0, story_type=None,
                      require=None, blocking_missing=True):
    """Blocking findings for a plan that skips or invents assets.

    Returns a list of strings. Anything not starting with 'WARN ' blocks the
    clip in `modules.qc.check_clip`, matching the rest of the QC vocabulary.
    """
    out = []
    inv = inventory()
    used, missing = references(elements, plan)

    if blocking_missing:
        for m in missing:
            out.append(f'ASSET_REUSE referenced asset not in the library: {m}')

    fams = {fam for fam, names in used.items() if names}

    # beat-type requirements: a medallion must be a v10 octagon, an impact must
    # use a blast plate, a hero prop must be a library prop.
    for e in elements or []:
        kind = e.get('kind')
        if kind == 'factory_medallion':
            if (e.get('shape') or 'octagon') != 'octagon':
                out.append(f"ASSET_REUSE medallion {e.get('name')!r} is {e.get('shape')}, "
                           f"not the octagon spec")
            d = float(e.get('d') or 0.25 * 1080)
            if not (0.22 * 1080 <= d <= 0.32 * 1080):
                out.append(f"ASSET_REUSE medallion {e.get('name')!r} d={d:.0f} px outside "
                           f"0.22-0.32 W")
        if kind in ('factory_prop', 'ref4_prop') and not e.get('src'):
            hit = resolve_prop(e.get('name') or '', yaw=e.get('yaw') or 0)
            if hit is None:
                out.append(f"ASSET_REUSE prop {e.get('name')!r} is not in the library "
                           f"(add it to assets/models3d/props or assets/icons/props and PROP_ALIASES)")
        if kind == 'factory_explosion' and not used.get('blasts'):
            out.append('ASSET_REUSE explosion has no plate from assets/blasts '
                       '(a flat dot is not an impact)')

    # families a story type is expected to reach for
    st = story_type
    if st is None:
        st = (plan or {}).get('story_type') or (plan or {}).get('type')
    req = set(require or [])
    if st:
        req |= REQUIRED_BY_STORY.get(str(st).lower(), set())
    for fam in sorted(req - fams):
        out.append(f'WARN ASSET_REUSE required family unused for story type {st!r}: {fam} '
                   f'({inv.get(fam, {}).get("count", 0)} on disk in '
                   f'{inv.get(fam, {}).get("folder", "?")})')

    # medallion without a licensed portrait
    for e in elements or []:
        if e.get('kind') == 'factory_medallion' and not used.get('portraits'):
            out.append(f"ASSET_REUSE medallion {e.get('name')!r} has no portrait from "
                       f"assets/portraits (placeholder bust)")
    return out


def report_markdown():
    inv = inventory()
    lines = ['| family | folder | files | what / licence |', '|---|---|---:|---|']
    for fam, meta in inv.items():
        n = meta['count']
        man = meta.get('manifest')
        label = f'{n}' + (f' (manifest {man['count']})' if man and not n else '')
        lines.append(f"| `{fam}` | `{meta['folder']}` | {label} | {meta['note']} |")
    return '\n'.join(lines)


if __name__ == '__main__':
    print(report_markdown())
