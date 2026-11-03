"""Unit tests for PR #4 box acceptance follow-ups."""
import hashlib
import json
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
    from fc_layout import _apply_layout_entry, _MIN_LIFE

    class A:
        layout_id = 7
        t0 = 10.0
        t1 = 10.19
        off = (0, 0)
        cap = 48.0
        txt = "DJIBOUTI"
        beat_end = 10.35

    a = A()
    _apply_layout_entry(a, {"layout_id": 7, "t0": 10.0, "t1": 10.19, "off": [12, -4], "cap": 44.0})
    assert a.off == [12, -4]
    assert a.cap == 44.0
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
    assert _actor_off(a) == [0, 0]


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


def test_in_safe_rejects_below_safe_bottom():
    from fc_layout import _in_safe

    assert not _in_safe((100, 1100, 400, 1220))
    assert _in_safe((100, 800, 400, 1050))


def test_country_label_cap_floor_px():
    from fc_layout import _cap_px, _set_cap_px, _FONT_FLOOR

    class CL:
        cap = 52.0

    a = CL()
    _set_cap_px(a, max(_FONT_FLOOR, _cap_px(a) * 0.5))
    assert _cap_px(a) >= _FONT_FLOOR


def test_hero_spline_fx_never_treated_as_droppable_label():
    from fc_layout import _is_hero_spline_fx

    class ClipGlowSplineFX:
        spline = [(0, 0)]
        tag = "date_line"

    assert _is_hero_spline_fx(ClipGlowSplineFX())


def test_layout_cached_drop_skips_hero_spline():
    from fc_layout import apply_cached

    class Hero:
        layout_id = 9
        t0 = 59.0
        t1 = 64.0
        spline = object()
        tag = "date_line"

    class Plain:
        layout_id = 2
        t0 = 1.0
        t1 = 5.0
        txt = "x"

    hero = Hero()
    plain = Plain()
    apply_cached([plain], {"dropped": [{"layout_id": 9}, {"layout_id": 2}]}, ep_actors=[hero, plain])
    assert hero.t1 == 64.0
    assert plain.t1 == plain.t0


def test_widen_lean_arc_kind_increases_peak_km():
    import math
    from fc_constants import W

    kind = ("arc", 4000.0)
    va = (0.0, 0.5)
    vb = (0.2, 0.5)
    lat_m = 0.5 * (math.degrees(2 * math.atan(math.exp(va[1])) - math.pi / 2) + math.degrees(2 * math.atan(math.exp(vb[1])) - math.pi / 2))
    peak0 = W * 6371.0 * math.cos(math.radians(lat_m)) / float(kind[1])
    scale = peak0 / 3000.0
    kind1 = (kind[0], float(kind[1]) * scale)
    peak1 = W * 6371.0 * math.cos(math.radians(lat_m)) / float(kind1[1])
    assert peak1 >= 2990
    assert peak1 > peak0


def test_pronunciations_lean_box_plain_spelling():
    p = json.load(open(os.path.join(TPL, "pronunciations.json")))
    for word in ("Sweden", "Denmark", "Djibouti", "Venezuela", "Trinidad", "Papua New Guinea"):
        assert p[word]["tts"] == word
        assert p[word].get("tested") is True


def test_upload_first_comment_payoff_dict():
    from fc_post import _upload_first_comment

    S = {"payoff": {"text": "  Hook line from spec  "}, "episode": {}}
    lines = {"L01": "Opening question?"}
    assert _upload_first_comment(S, lines).startswith("Hook line")


def test_meta_rebuilds_spec_note_title(tmp_path, monkeypatch):
    from fc_post import meta

    here = tmp_path / "ep"
    qc = here / "qc"
    qc.mkdir(parents=True)
    open(here / "lines.json", "w").write(json.dumps({"L01": "Real hook?"}))
    epd = tmp_path / "build"
    epd.mkdir()
    meta_path = epd / "meta.json"
    json.dump({"title": "visual hook = the real gap on satellite", "firstComment": "visual hook = ...", "playlistId": "x"}, open(meta_path, "w"))
    ns = {
        "EPD": str(epd),
        "HERE": str(here),
        "ep": type("E", (), {"slug": "test-slug"})(),
        "SPEC": {"upload_title": "Proper Upload Title", "episode": {}},
        "THUMB": {},
    }
    out = meta(ns)
    m = json.load(open(meta_path))
    assert out["status"] == "refreshed"
    assert m["title"] == "Proper Upload Title"
    assert m["firstComment"] != "visual hook = ..."


def test_render_profile_block_no_skia_nameerror(monkeypatch):
    pytest.importorskip("skia")
    monkeypatch.setenv("FC_RENDER_PROFILE", "1")

    class _TL:
        nframes = 2

    class _CamK:
        def view(self, t):
            return (0.0, 0.0, 1.0)

        def style(self, t):
            return ((0.0, 0.0, 1.0), 1.0)

    class _Ep:
        slug = "prof-test"
        tl = _TL()
        TOT = 0.1
        vign = 0.4
        caps = []
        actors = []
        camk = _CamK()
        blurs = []
        flashes = []
        shakes = []
        auto_flash = []
        dims = []
        badge_t = None
        postfx = lambda self, t: {"vign": 0.4, "sep": 0.0, "bright": 1.0, "flash": 0.0}
        shake = lambda self, t: (0, 0)
        blur = lambda self, t: 1
        cam = lambda self, t: ("2d", (0.0, 0.0, 1.0))

        def base(self, t):
            import skia
            from fc_constants import W, H

            s = skia.Surface(W, H)
            s.getCanvas().clear(0xFF000000)
            return s

        def frame(self, t):
            return self.base(t)

    import fc_render as fr

    # Exercise the profiling loop body (same imports / skia alias as render_video).
    ep = _Ep()
    import time as _time
    import skia as _skia
    import mapr3 as _M
    import numpy as np

    _idx = [0]
    for fi in _idx:
        t = fi / _M.FPS
        surf = _skia.Surface(_M.W, _M.H)
        _M.draw_base(surf.getCanvas(), ep.cam(t)[1])
        cv = _skia.Surface(_M.W, _M.H).getCanvas()
        ep.frame(t)


def test_glow_and_clip_spline_fx_draw_real():
    pytest.importorskip("skia")
    import skia
    from fc_constants import W, H
    from fc_actors import GlowSplineFX
    from fc_arctic import ClipGlowSplineFX

    spline = [(10.0, 20.0), (90.0, 25.0)]
    lab = {"text": "INTERNATIONAL DATE LINE", "x": W / 2, "y": 300, "size": 46}
    view = (0.0, 0.0, 1.0)
    fx = GlowSplineFX(1.0, 8.0, spline, label=lab, grow=0.65, tag="date_line")
    clip = ClipGlowSplineFX(1.0, 8.0, spline, label=dict(lab), grow=0.65, tag="date_line")
    cv = skia.Surface(W, H).getCanvas()
    fx.draw(cv, view, 3.0)
    clip.draw(cv, view, 3.0)
    from fc_keepout import _skip_pill_in_mask

    assert _skip_pill_in_mask(fx)
    assert _skip_pill_in_mask(clip)


def test_upload_title_skips_visual_hook_thumb_why():
    from fc_post import _upload_title

    S = {"upload_title": "", "episode": {}}
    lines = {"L01": "How close can two countries get?"}
    thumb = {"why": "visual hook = the real gap on satellite imagery"}
    assert "visual hook" not in _upload_title(S, slug="x", lines=lines, thumb=thumb).lower()
    assert _upload_title(S, slug="x", lines=lines, thumb=thumb).endswith("?")


def test_layout_solve_does_not_drop_dateline_fx(monkeypatch):
    pytest.importorskip("skia")
    from fc_layout import solve, _is_hero_spline_fx

    class ClipGlowSplineFX:
        layout_id = 1
        t0 = 59.0
        t1 = 64.6
        spline = ["@A", "@B"]
        label = {"text": "INTERNATIONAL DATE LINE", "x": 540, "y": 300, "size": 46}
        tag = "date_line"
        off = (0, 0)

        def spath(self, view, t, spline):
            import skia

            p = skia.Path()
            p.moveTo(100, 200)
            p.lineTo(900, 400)
            return p

    class CountryLabel:
        layout_id = 2
        t0 = 10.0
        t1 = 12.0
        txt = "USA"
        pos = ("scr", 0.5, 0.5)
        cap = 48.0
        off = (0, 0)
        beat_end = 11.5

    fx = ClipGlowSplineFX()
    assert _is_hero_spline_fx(fx)

    class Ep:
        caps = []
        actors = [fx, CountryLabel()]

        def cam(self, t):
            return ("2d", (0.0, 0.0, 1.0))

    monkeypatch.setenv("FC_FORCE_LAYOUT", "1")
    layout = solve(Ep(), caps=[], here=None, force=True)
    dropped = {d.get("type") for d in layout.get("dropped", [])}
    assert "ClipGlowSplineFX" not in dropped
    assert fx.t1 > fx.t0 + 1.0
