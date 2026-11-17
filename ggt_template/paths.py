"""Resolver for factory inputs that used to be hard-coded host paths.

Background: `modules/core.py` (font, Blue Marble plate), `modules/boundary.py`
(Natural Earth admin-0) and `modules/basemap_style.py` (parchment rasters)
pointed at one machine's absolute paths (`/usr/share/fonts/.../sand-box/...`,
`/workspace/research/basemap/bm_land_ne_bathy_8192.jpg`, `/tmp/ne`). On any
other host the first render died with `OSError: cannot open resource`.

Resolution order is: explicit environment variable → the original frozen path
→ the pinned copy under `ggt_template/data/` → a sibling workspace checkout.
The original paths still win when they exist, so frozen module proofs keep
their pixels.

Environment variables
---------------------
GGT_FONT        Archivo Black / Montserrat display face
GGT_FONT_DIR    folder holding the display faces (also searched: workspace/research/fonts)
GGT_FONT_LIB    folder with the serif/script family instances (default assets/fonts)
GGT_BASEMAP     Blue Marble + bathymetry equirectangular plate
GGT_MERC_CACHE  writable mercator cache file
GGT_NE_DIR      folder holding ne_10m_admin_0_countries.shp
GGT_NE_ADM1     folder holding ne_10m_admin_1_states_provinces.shp
GGT_CACHE_DIR   scratch folder for basemap rasters
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'

# Directories that may carry prepared inputs on this or another machine.
_WORKSPACE_HINTS = [
    Path('/workspace/research'),
    ROOT.parent / 'research',
    Path.home() / 'research',
]


def _first(paths):
    for p in paths:
        if not p:
            continue
        p = Path(p).expanduser()
        if p.is_file():
            return p
    return None


def _first_dir(paths):
    for p in paths:
        if not p:
            continue
        p = Path(p).expanduser()
        if p.is_dir():
            return p
    return _first(paths)


# --- display font -----------------------------------------------------------
FONT_CANDIDATES = [
    os.environ.get('GGT_FONT'),
    '/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf',
] + [d / 'fonts' / 'ArchivoBlack-Regular.ttf' for d in _WORKSPACE_HINTS] + [
    '/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf',
    '/usr/share/fonts/truetype/montserrat/Montserrat-ExtraBold.ttf',
]
FONT_PATH = _first(FONT_CANDIDATES)
# Fallbacks used only if the primary face is missing; keeps a render alive
# instead of raising on a fresh host.
FONT_FALLBACKS = [p for p in [
    os.environ.get('GGT_FONT_FALLBACK'),
] + [d / 'fonts' / 'Montserrat-ExtraBold.ttf' for d in _WORKSPACE_HINTS] + [
    '/usr/share/fonts/truetype/montserrat/Montserrat-ExtraBold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
    '/usr/share/fonts/truetype/freefont/FreeSansBold.ttf',
] if p and Path(p).is_file()]


def font_file():
    """Existing display face, or the first usable fallback."""
    if FONT_PATH and Path(FONT_PATH).is_file():
        return str(FONT_PATH)
    for p in FONT_FALLBACKS:
        if Path(p).is_file():
            return str(p)
    raise FileNotFoundError(
        'no display font found: set GGT_FONT to Archivo Black or Montserrat')


def _face(names, env=None, extra=()):
    """First existing file among `names` (basename) in the font folders."""
    dirs = [os.environ.get('GGT_FONT_DIR')] + [str(d / 'fonts') for d in _WORKSPACE_HINTS] + [
        '/usr/share/fonts/truetype/montserrat',
        '/usr/share/fonts/truetype/google-fonts',
    ]
    cands = ([os.environ.get(env)] if env else []) + list(extra)
    for n in names:
        cands += [Path(d) / n for d in dirs if d]
    for p in cands:
        if p and Path(p).is_file():
            return str(p)
    return font_file()


# --- serif / script family (assets/fonts, SIL OFL 1.1) ----------------------
# The 2026-11-12 GeoGlobeTales hook is an oversized *serif* country wordmark;
# the factory only had sans faces. `tools/prep_fonts.py` instanced these from
# the OFL variable fonts and wrote `assets/fonts/index.json` (sha256 + licence).
FONT_LIB = Path(os.environ.get('GGT_FONT_LIB', ROOT / 'assets' / 'fonts'))
FACE_FILES = {
    'playfair_black': 'PlayfairDisplay-Black.ttf',
    'playfair_bold': 'PlayfairDisplay-Bold.ttf',
    'playfair_italic_black': 'PlayfairDisplay-Italic-Black.ttf',
    'cinzel_bold': 'Cinzel-Bold.ttf',
    'cormorant_semibold': 'CormorantGaramond-SemiBold.ttf',
    'notoserif_bold': 'NotoSerif-Bold.ttf',
    'caveat_bold': 'Caveat-Bold.ttf',
    'montserrat_black': 'Montserrat-Black.ttf',
    'montserrat_bold': 'Montserrat-Bold.ttf',
    'montserrat_semibold': 'Montserrat-SemiBold.ttf',
    'montserrat_medium': 'Montserrat-Medium.ttf',
    'archivo_black': 'ArchivoBlack-Regular.ttf',
}
SERIF_FACES = ('playfair_black', 'playfair_bold', 'playfair_italic_black',
               'cinzel_bold', 'cormorant_semibold', 'notoserif_bold')
SCRIPT_FACES = ('caveat_bold',)
_FACE_CACHE: dict = {}


def _font_index():
    p = FONT_LIB / 'index.json'
    if not p.is_file():
        return {}
    try:
        import json
        rows = json.loads(p.read_text(encoding='utf-8')).get('built') or []
        return {Path(r['file']).stem: r for r in rows}
    except Exception:
        return {}


def face_path(name):
    """Path of a serif/script face ('playfair_black', …) or None if absent."""
    name = str(name or '').strip()
    if name in _FACE_CACHE:
        return _FACE_CACHE[name]
    p = None
    fname = FACE_FILES.get(name)
    if fname:
        cand = FONT_LIB / fname
        if cand.is_file():
            p = str(cand)
        elif (FONT_LIB / 'src' / fname).is_file():
            p = str(FONT_LIB / 'src' / fname)
    _FACE_CACHE[name] = p
    return p


def face(name, fallback=True):
    """Resolve a face by name; optionally fall back to the sans display face.

    `fallback=False` returns None so a caller can report the missing OFL face
    instead of silently rendering the wrong typeface (WORDMARK_SERIF).
    """
    p = face_path(name)
    if p:
        return p
    return font_file() if fallback else None


def face_meta(name):
    """Licence row for a face from assets/fonts/index.json (or None)."""
    fname = FACE_FILES.get(str(name or '').strip())
    if not fname:
        return None
    return _font_index().get(Path(fname).stem)


def montserrat(weight='bold'):
    """Montserrat face used by captions / timeline chrome (host-resolved)."""
    w = str(weight).lower()
    table = {
        'regular': ['Montserrat-Regular.ttf'],
        'medium': ['Montserrat-Medium.ttf'],
        'semibold': ['Montserrat-SemiBold.ttf'],
        'bold': ['Montserrat-Bold.ttf', 'Montserrat-ExtraBold.ttf'],
        'extrabold': ['Montserrat-ExtraBold.ttf', 'Montserrat-Bold.ttf'],
        'black': ['Montserrat-Black.ttf', 'Montserrat-ExtraBold.ttf'],
    }
    return _face(table.get(w, table['bold']), 'GGT_FONT_MONTSERRAT')


def roboto(weight='regular'):
    """Roboto face used by the timeline odometer (host-resolved)."""
    w = str(weight).lower()
    table = {
        'regular': ['Roboto-Regular.ttf'],
        'medium': ['Roboto-Medium.ttf'],
        'bold': ['Roboto-Bold.ttf'],
    }
    return _face(table.get(w, table['regular']), 'GGT_FONT_ROBOTO')


# --- basemap plate ----------------------------------------------------------
BM_CANDIDATES = [
    os.environ.get('GGT_BASEMAP'),
    DATA / 'basemap_cache' / 'bm_land_ne_bathy_8192.jpg',
    # the plate `tools/prep_basemap.py` builds on this host (Blue Marble land +
    # NE2 bathymetry). Without it `BM_EQ` fell through to the raw Blue Marble,
    # whose ocean is a flat fill — the ref4 sea reads as relief, not a fill.
    DATA / 'basemap_cache' / 'bm_land_ne_bathy_4096.jpg',
    '/workspace/research/basemap/bm_land_ne_bathy_8192.jpg',
] + [d / 'basemap' / 'bm_land_ne_bathy_8192.jpg' for d in _WORKSPACE_HINTS] + [
    '/workspace/research/basemap/2_no_clouds_4k.jpg',
] + [d / 'basemap' / '2_no_clouds_4k.jpg' for d in _WORKSPACE_HINTS]
BM_EQ = _first(BM_CANDIDATES)

# Mercator cache: prefer a writable workspace file over /tmp, whose contents
# do not survive between runs on this host.
MERC_CACHE = Path(os.environ.get(
    'GGT_MERC_CACHE',
    (DATA / 'basemap_cache' / 'merc_ggt_4096.jpg') if os.access(DATA / 'basemap_cache', os.W_OK)
    else '/tmp/ggt_factory_merc_4096.jpg'))
PINNED_MERC = DATA / 'basemap_cache' / 'merc_NE2_LR_LC_SR_W_4096.jpg'

# --- Natural Earth vectors --------------------------------------------------
NE_CANDIDATES = [
    os.environ.get('GGT_NE_DIR'),
    '/tmp/ne',
    DATA / 'ne',
    '/workspace/research/ne/admin0',
] + [d / 'ne' / 'admin0' for d in _WORKSPACE_HINTS]
NE_DIR = _first_dir(NE_CANDIDATES)


def ne_shp(name='ne_10m_admin_0_countries.shp'):
    if NE_DIR is None:
        return Path('/tmp/ne') / name
    return Path(NE_DIR) / name


# Natural Earth 10m admin-1 (states/provinces, public domain) — needed by the
# 1945 Manchukuo extent in `modules/boundary.py`. Same resolution order as
# admin-0; `NE_DIR` itself may be the admin-1 folder on a host that keeps both
# in one directory.
NE_ADM1_CANDIDATES = [
    os.environ.get('GGT_NE_ADM1'),
    DATA / 'ne_adm1',
    '/workspace/research/ne/admin1',
    '/tmp/ne_adm1',
] + [d / 'ne' / 'admin1' for d in _WORKSPACE_HINTS] + ([NE_DIR] if NE_DIR else [])
NE_ADM1_DIR = _first_dir(NE_ADM1_CANDIDATES)


def ne_adm1_shp(name='ne_10m_admin_1_states_provinces.shp'):
    if NE_ADM1_DIR is None:
        return Path('/tmp/ne_adm1') / name
    return Path(NE_ADM1_DIR) / name


CACHE_DIR = Path(os.environ.get('GGT_CACHE_DIR', '/tmp/ggt_basemap'))


def report():
    """Readiness line items for the environment check."""
    return {
        'font': font_file(),
        'fonts_ofl': {n: face_path(n) for n in FACE_FILES},
        'basemap': str(BM_EQ) if BM_EQ else None,
        'merc_cache': str(MERC_CACHE),
        'pinned_merc': str(PINNED_MERC) if PINNED_MERC.is_file() else None,
        'ne_dir': str(NE_DIR) if NE_DIR else None,
        'ne_admin0': str(ne_shp()) if ne_shp().is_file() else None,
        'ne_admin1': str(ne_adm1_shp()) if ne_adm1_shp().is_file() else None,
    }


if __name__ == '__main__':
    import json
    print(json.dumps(report(), indent=2))
