#!/usr/bin/env python3
"""Bake an episode's own base-map plates from a spec file, without editing
`v2core/prep_plates.py`'s built-in SPECS (several episodes bake concurrently).

    python3 tools/bake_plates.py episodes/v2/inchon_1950/plates.json [--force] [--keep-tiles]

The spec file is a JSON list of prep_plates specs
(`name`, `z`, `bbox` [lon0, lat0, lon1, lat1], optional `src`/`layer`/`fill_from`).
Tiles go to a private temp cache that is removed afterwards (low disk), and
`assets/basemaps/index.json` is re-read under a lock right before each write, so
two bakers never drop each other's entries.
"""
from __future__ import annotations

import fcntl
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(HERE / "v2core"), str(HERE)]
import prep_plates  # noqa: E402


def _merge_index(doc):
    idx = prep_plates.OUT / "index.json"
    lock = prep_plates.OUT / ".index.lock"
    with open(lock, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        cur = json.loads(idx.read_text()) if idx.is_file() else {"plates": []}
        cur["plates"] = [p for p in cur["plates"] if p["name"] != doc["name"]] + [doc]
        idx.write_text(json.dumps(cur, indent=1))
        fcntl.flock(lk, fcntl.LOCK_UN)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    specs = json.loads(Path(args[0]).read_text())
    force = "--force" in sys.argv
    tiles = Path(tempfile.mkdtemp(prefix="plate_tiles_"))
    prep_plates.TILES = tiles
    try:
        idx = prep_plates.OUT / "index.json"
        have = {p["name"] for p in json.loads(idx.read_text())["plates"]} if idx.is_file() else set()
        for spec in specs:
            spec = dict(spec, bbox=tuple(spec["bbox"]))
            if spec["name"] in have and not force:
                print("skip", spec["name"])
                continue
            d = prep_plates.bake(spec)
            _merge_index(d)
    finally:
        if "--keep-tiles" not in sys.argv:
            shutil.rmtree(tiles, ignore_errors=True)


if __name__ == "__main__":
    main()
