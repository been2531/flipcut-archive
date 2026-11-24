#!/usr/bin/env python3
"""Bake the eastern-Mediterranean plate used by Paul's-voyage cuts.

Same source and tiling as prep_bible.py (NASA GIBS WMTS EPSG:3857, Blue Marble
Shaded Relief + Bathymetry, public domain), z8 so the Aegean/Levant crops stay
above frame resolution. The existing bible_s2_z7 plate starts at 24.35 E, which
leaves Corinth (22.93 E) and the Adriatic leg off-frame.

  python3 prep_med.py
"""
from __future__ import annotations

from pathlib import Path

import prep_bible as PB

HERE = Path(__file__).resolve().parent

PLATE = ("bible_med_z8", 8, (19.80, 15.60, 39.40, 45.60))

if __name__ == "__main__":
    name, z, bbox = PLATE
    out = HERE / "data" / f"{name}.json"
    if out.is_file():
        print(f"{name}: exists, skipping")
    else:
        PB.bake(name, z, bbox)
