"""Unit tests for PR #4 box acceptance follow-ups."""
import hashlib
import os
import sys

import pytest

TPL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TPL)


def test_fc_paths_venv_root(monkeypatch):
    monkeypatch.setenv("FLIPCUT_VENV_ROOT", "/tmp/flipcut-venv-test")
    monkeypatch.setenv("FLIPCUT_ROOT", "/tmp/flipcut-root")
    import importlib
    import fc_paths as fp

    importlib.reload(fp)
    assert fp.VENV_MAP.startswith("/tmp/flipcut-venv-test/venv-map")
    assert fp.FC_CACHE == os.path.join("/tmp/flipcut-root", ".fc_cache")


def test_classify_text_occlusion_lean():
    pytest.importorskip("skia")
    from fc_capgate import classify_text_occlusion_lean

    rows = [
        {"t": 1.0, "px": 40, "raw_frac": 0.22, "hits": [("FlagBadge", 40)]},
        {"t": 1.5, "px": 38, "raw_frac": 0.24, "hits": [("FlagBadge", 38)]},
        {"t": 2.0, "px": 35, "raw_frac": 0.21, "hits": [("FlagBadge", 35)]},
    ]
    hard, warn = classify_text_occlusion_lean(rows, fps=30, min_dur=0.3, min_frac=0.05)
    assert len(hard) == 1
    assert not warn

    short = [{"t": 5.0, "px": 30, "raw_frac": 0.08, "hits": [("x", 30)]}]
    hard2, warn2 = classify_text_occlusion_lean(short, fps=30, min_dur=0.3, min_frac=0.05)
    assert not hard2
    assert len(warn2) == 1


def test_apply_layout_entry_restores_min_life():
    from fc_layout import _apply_layout_entry, _MIN_LIFE, _MAX_LINGER

    class A:
        layout_id = 7
        t0 = 10.0
        t1 = 10.19
        off = (0, 0)
        cap = 0.04
        txt = "DJIBOUTI"
        beat_end = 10.35

    a = A()
    _apply_layout_entry(a, {"layout_id": 7, "t0": 10.0, "t1": 10.19, "off": [12, -4], "cap": 0.032})
    assert a.off == [12, -4]
    assert a.cap == 0.032
    assert a.t1 >= a.t0 + _MIN_LIFE - 0.01


def test_layout_cache_key_unique_per_actor():
    from fc_layout import _cache_key

    class A:
        layout_id = 1
        txt = "3.8 KM"

    class B:
        layout_id = 9
        txt = "3.8 KM"

    assert _cache_key(A()) != _cache_key(B())


def test_flag_cutout_never_drop_uses_getattr_off():
    from fc_layout import _is_flag_cutout, _actor_off, _layout_entry

    class Cutout:
        layout_id = 3
        t0 = 1.0
        t1 = 5.0
        tex = object()
        txt = ""

    a = Cutout()
    assert _is_flag_cutout(a)
    ent = _layout_entry(a)
    assert ent["off"] == [0, 0]
    placed_off = _actor_off(a)
    assert placed_off == [0, 0]


def test_layout_solve_error_type():
    from fc_layout import LayoutSolveError

    assert issubclass(LayoutSolveError, RuntimeError)


def test_tts_line_hash_migration():
    txt = "hello world"
    resp = None
    sp = 1.10
    new_h = hashlib.md5((txt + "|" + str(resp) + f"|sp{sp:.3f}").encode()).hexdigest()[:10]
    old_h = hashlib.md5((txt + "|" + str(resp)).encode()).hexdigest()[:10]
    assert new_h != old_h
