import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fc_mapfetch as MF


def test_release_src_commercial():
    src = MF.release_src()
    assert "esri" not in src
    assert "usgs" in src


def test_resolve_src_blocks_esri_on_release():
    out = MF.resolve_src("esri", spec={}, for_release=True)
    assert "esri" not in out


def test_meta_bounds():
    meta = {"x0": -0.94, "x1": -0.90, "ytop": 0.11, "ybot": 0.06}
    b = MF.meta_bounds_lonlat(meta)
    assert b[0] < b[2]
    assert b[1] < b[3]
