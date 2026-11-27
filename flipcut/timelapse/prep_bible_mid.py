#!/usr/bin/env python3
"""Bake the in-between basemap plate for the 0.45 s S2 <-> S1 step-zoom.

The wide plate is z7 (91 px/deg) and the close plate z8 only covers 8.8 deg, so a
zoom rendered from either alone is either upscaled 2.4x at the end or cannot
cover the start. This one is z8 over the whole corridor both cameras cross.

  python3 prep_bible_mid.py
"""
from __future__ import annotations

import prep_bible as P

if __name__ == "__main__":
    P.bake("bible_mid_z8", 8, (26.5, 17.5, 46.5, 45.0))
