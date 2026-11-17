import json
import os
import sys

import pytest

TPL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TPL)
import fc_licence as L


def test_licence_flags_nc():
    fl = L.licence_flags("CC BY-NC 4.0")
    assert fl["commercial_ok"] is False
    assert fl["blocked_reason"]


def test_licence_flags_by_credit():
    fl = L.licence_flags("CC BY 4.0", commercial_ok=True)
    assert fl["commercial_ok"] is True
    assert fl["requires_credit"] is True


def test_map_sources_esri_not_commercial():
    src = L._map_sources()["esri"]
    assert src["commercial_ok"] is False


def test_map_sources_s2y16_commercial():
    src = L._map_sources()["s2y16"]
    assert src["commercial_ok"] is True


def test_archival_unverified_fails_release():
    fails, _ = L._check_archival("aws_logo.png", release=True)
    assert any("unverified" in f for f in fails)


def test_gate_rejects_allow_non_commercial_on_release(tmp_path):
    ggt = tmp_path / "ggt"
    ggt.mkdir()
    open(ggt / "episode.json", "w").write(json.dumps({"allow_non_commercial_map": True, "layers": []}))
    ok, fails, _ = L.gate(str(ggt), str(tmp_path), None, release=True)
    assert not ok
    assert any("allow_non_commercial" in f for f in fails)
