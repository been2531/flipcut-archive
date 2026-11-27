#!/usr/bin/env python3
"""Fetch the Natural Earth 10m vectors the renderers read (public domain).

paths.py resolves admin-0 from GGT_NE_DIR, /tmp/ne, data/ne, research/ne/admin0
and admin-1 from GGT_NE_ADM1, data/ne_adm1, research/ne/admin1, /tmp/ne_adm1.
A fresh clone has none of them; this fills data/ne + data/ne_adm1 (gitignored).

    python3 tools/fetch_ne.py           # only what's missing
"""
from __future__ import annotations

import io
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import paths  # noqa: E402

BASE = "https://naciscdn.org/naturalearth/10m/cultural/"
SETS = [("ne_10m_admin_0_countries", ROOT / "data" / "ne", paths.ne_shp),
        ("ne_10m_admin_1_states_provinces", ROOT / "data" / "ne_adm1", paths.ne_adm1_shp)]


def main():
    for name, dest, resolver in SETS:
        if Path(resolver(name + ".shp")).is_file():
            print("have", resolver(name + ".shp"))
            continue
        dest.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(BASE + name + ".zip", headers={"User-Agent": "ggt-factory"})
        data = urllib.request.urlopen(req, timeout=120).read()
        zipfile.ZipFile(io.BytesIO(data)).extractall(dest)
        print("fetched", dest / (name + ".shp"))


if __name__ == "__main__":
    main()
