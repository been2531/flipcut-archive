"""Paths and shared inputs for the 3-Second Quiz line.

The quiz line lives beside the map factory, not inside it: it borrows the
factory's fonts, its Blue Marble plate and its orthographic globe projection,
and nothing else. No map camera, no boundary module, no documentary bed.
"""
from __future__ import annotations

import sys
from pathlib import Path

QUIZ = Path(__file__).resolve().parent
REPO = QUIZ.parent
GGT = REPO / 'ggt_template'

ASSETS = QUIZ / 'assets'
FLAGS = ASSETS / 'flags'
LOGOS = ASSETS / 'logos'
SHAPES = ASSETS / 'shapes'
BG = ASSETS / 'bg'
AUDIO = ASSETS / 'audio'
SPECS = QUIZ / 'spec'
BUILD = QUIZ / 'build'

FONTS = GGT / 'assets' / 'fonts'
DISPLAY = FONTS / 'ArchivoBlack-Regular.ttf'
SANS_SEMI = FONTS / 'Montserrat-SemiBold.ttf'
SANS_BOLD = FONTS / 'Montserrat-Bold.ttf'
SANS_MED = FONTS / 'Montserrat-Medium.ttf'

# Natural Earth / NASA Blue Marble true-colour plate already in the repo
# (used by the map factory's basemap stack). Public domain.
EARTH_EQ = GGT / 'data' / 'basemap_cache' / 'bm_land_ne_bathy_4096.jpg'
BACKDROP = BG / 'globe_backdrop.png'


def ensure_dirs():
    for d in (ASSETS, FLAGS, LOGOS, SHAPES, BG, AUDIO, BUILD, SPECS):
        d.mkdir(parents=True, exist_ok=True)


def ggt_importable() -> bool:
    """The globe projection is a ggt_template package module."""
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    try:
        from ggt_template.modules import globe_proj  # noqa: F401
        return True
    except Exception:
        return False
