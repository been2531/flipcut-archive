import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import fc_searoute as SR

searoute = pytest.importorskip("searoute")


def test_ny_to_le_harbor_route():
    pts = SR.route_lonlat([-74.0, 40.7], [2.35, 48.85])
    assert len(pts) > 10
    lons = [p[0] for p in pts]
    assert min(lons) < -50
    assert max(lons) > -10


def test_register_named():
    named = {}
    spec = {"sea_routes": {"x": {"from": [-74.0, 40.7], "to": [-70.0, 42.0], "as": "sea1"}}}
    SR.register_named(named, spec)
    assert "sea1" in named
    assert len(named["sea1"]) > 5
