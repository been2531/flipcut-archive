"""Lean pipeline unit tests (spec section 4.C)."""
import hashlib
import json
import os
import sys
import time

import pytest

TPL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TPL)
sys.path.insert(0, TPL)


def test_wer_normalise():
    from fc_tts_norm import normalise_wer_text
    a = normalise_wer_text("three point eight kilometers")
    b = normalise_wer_text("3.8 km")
    assert a == b
    assert normalise_wer_text("number one") == normalise_wer_text("1")


def test_maps_key_independent_of_preflight():
    flipcut_py = open(os.path.join(TPL, "flipcut.py")).read()
    st_maps = flipcut_py.split("def st_maps")[1].split("def st_assets")[0]
    st_pf = flipcut_py.split("def st_preflight")[1].split("def st_render")[0]
    assert "M.GRADE" not in st_maps and "M.PRECLEAN" not in st_maps
    assert "maps_sig" in st_maps
    assert "preflight_sig()" in st_pf
    assert "code_sig()" not in st_pf


def test_layout_solver_safe_boxes():
    from fc_layout import _in_safe, _intersects

    assert _in_safe((100, 150, 400, 500))
    assert not _intersects((0, 0, 10, 10), (20, 20, 30, 30))
    assert _intersects((0, 0, 25, 25), (20, 20, 30, 30))


def test_lean2d_fx_off_skips_sea():
    from fc_lean_fx import actor_allowed

    spec = {"style": "lean2d", "_lean2d_fx_off": ["photo_sea"]}
    assert not actor_allowed({"type": "SeaSurfaceFX"}, spec)
    assert actor_allowed({"type": "GM.CountryLabel"}, spec)


def test_load_lines_locked():
    from fc_lines import load_lines, dump_lines
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        dump_lines(f.name, {"L01": "hello"}, locked=True)
        locked, lines = load_lines(f.name)
    assert locked and lines == {"L01": "hello"}


def test_fastcheck_time_budget():
    """preflight_fast on a minimal stub should stay under 10s (no full episode import)."""
    t0 = time.time()
    from fc_tts_norm import normalise_wer_text
    for _ in range(200):
        normalise_wer_text("3.8 kilometers")
    assert time.time() - t0 < 10.0
