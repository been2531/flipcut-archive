import os
import sys

import pytest

TPL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TPL)
import fc_election_data as EL


def test_cross_check_ok():
    ok, msgs = EL.cross_check_csv("results_primary.csv", "results_crosscheck.csv")
    assert ok
    assert not msgs


def test_cross_check_detects_mismatch(tmp_path):
    a = tmp_path / "a.csv"
    b = tmp_path / "b.csv"
    a.write_text("state,called,party,house,senate,governor\nCA,yes,D,1,0,\n")
    b.write_text("state,called,party,house,senate,governor\nCA,yes,R,1,0,\n")
    ok, msgs = EL.cross_check_csv(str(a), str(b))
    assert not ok
    assert any("party" in m for m in msgs)


def test_load_results_called_flag():
    rows = EL.load_results_csv("results_primary.csv")
    assert rows["CA"]["called"] is True
    assert rows["FL"]["called"] is False


def test_gate_cross_check_spec():
    spec = {"election": {"cross_check": ["results_primary.csv", "results_crosscheck.csv"]}}
    ok, msgs = EL.gate_cross_check(spec)
    assert ok
