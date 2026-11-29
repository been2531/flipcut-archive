"""P0 structure fixes (request PR #25 review §7.2 / §8): ship path index, route continuity,
label rest, learned-table wiring and the pixel gates that judge them.

Every case is a rule, not one episode's numbers: the same code runs for any spec, and each
gate is exercised on synthetic records so a FAIL cannot be confused with a missing measurement.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw, ImageFont

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))

import camera_planner as CP  # noqa: E402
import learned_audit as LA  # noqa: E402
import modules as MOD  # noqa: E402
import qc_bot_requests as BQ  # noqa: E402
import qc_labels_region as LQ  # noqa: E402
import style_system as SS  # noqa: E402
import text_metrics as TM  # noqa: E402
import text_styles as TS  # noqa: E402

W, H = 1080, 1920


# ---------------------------------------------------------------- 1. ship path index (G-SHIP-MONO)
class _Stub:
    def __init__(self, plan=None):
        self.stage = type("S", (), {"motion_traces": [],
                                   "labels": type("L", (), {"traces": []})()})()
        self.plan = plan
        self.text = None
        self.text_pixel_checks = []
        self.text_paint = []
        self.route_strokes = []
        self.duration = 60.0
        self.plan = plan
        self.timing = {"beat_starts": [], "beat_ends": []}
        self.spec = {"beats": []}


def _mono(rows, plan=None):
    q = BQ.BotRequestQC(_Stub(plan))
    q.r.stage.motion_traces = rows
    q._ship_mono()
    return q.res["G-SHIP-MONO"]


def test_ship_index_never_runs_backwards_outside_a_cut():
    rows = [{"t": 1.0, "id": "ship", "x": 100, "y": 100, "s": 10.0, "speed_px_s": 100, "px_per_idx": 5.0},
            {"t": 1.2, "id": "ship", "x": 120, "y": 100, "s": 9.0, "speed_px_s": 100, "px_per_idx": 5.0}]
    g = _mono(rows)
    assert g["status"] == "FAIL"
    assert g["metrics"]["backwards"] == 1


def test_ship_index_reseat_is_allowed_inside_a_cut():
    plan = CP.EventCameraPlan([CP.Segment(t0=1.0, t1=1.2, kind="transition", state_a=(0, 0, 1),
                                          state_b=(0, 0, 1), easing="cut")], 5.0)
    rows = [{"t": 1.0, "id": "ship", "x": 100, "y": 100, "s": 10.0, "speed_px_s": 100, "px_per_idx": 5.0},
            {"t": 1.2, "id": "ship", "x": 100, "y": 100, "s": 4.0, "speed_px_s": 100, "px_per_idx": 5.0}]
    g = _mono(rows, plan=plan)
    assert g["status"] == "PASS", g


def test_ship_index_forward_jump_beyond_the_speed_cap_fails():
    rows = [{"t": 1.0, "id": "ship", "x": 100, "y": 100, "s": 10.0, "speed_px_s": 100, "px_per_idx": 40.0},
            {"t": 1.2, "id": "ship", "x": 140, "y": 100, "s": 30.0, "speed_px_s": 100, "px_per_idx": 40.0}]
    g = _mono(rows)
    assert g["status"] == "FAIL" and g["metrics"]["jumps"] == 1


def test_motion_trace_carries_the_path_index():
    fr = MOD.TravelFrame(xy=(10.0, 20.0), angle=0.0, cap=12.0, phase="cruise", visible=True,
                         s=4.25, t_on=0.0)
    tr = fr.motion_trace(1.5, "ship", px_per_idx=3.0)
    assert tr["s"] == pytest.approx(4.25)
    assert tr["px_per_idx"] == pytest.approx(3.0)


# ---------------------------------------------------------------- 2. route continuity
def _route_qc(strokes):
    q = BQ.BotRequestQC(_Stub())
    q.r.route_strokes = strokes
    q._route_continuity()
    return q.res["G-ROUTE-CONTINUITY"]


def test_route_with_no_knockout_is_continuous():
    pts = [[0, 100], [400, 100], [800, 160]]
    g = _route_qc([{"t": 1.0, "pts": pts, "painted": [pts], "label_gap_px": 0.0}])
    assert g["status"] == "PASS"


def test_route_cut_away_from_its_polyline_fails():
    pts = [[0, 100], [400, 100], [800, 100]]
    pieces = [[[0, 100], [100, 100]], [[500, 100], [800, 100]]]
    g = _route_qc([{"t": 1.0, "pts": pts, "painted": pieces, "label_gap_px": 300}])
    assert g["status"] == "FAIL"
    assert g["metrics"]["worst_gap_px"] >= 300


def test_frame_pipeline_does_not_gap_routes_under_labels():
    """R-ROUTE-1: the knockout is gone from the frame loop (a label never cuts its own line)."""
    src = Path(__file__).resolve().parents[1] / "episode_render.py"
    text = src.read_text()
    assert "gap_line_entries" not in text.split("def _paint_route_strokes")[0].split("def frame(")[1]
    assert "_paint_route_strokes(ctx)" in text


def test_layer_order_keeps_typography_above_map_graphics():
    r = type("R", (), {})()
    r.layer_order = ["plate", "route_strokes", "assets", "arrows", "typography", "captions", "ending_fade"]
    import episode_render as ER
    ER.EpisodeRenderer._assert_zorder(r)  # must not raise
    r.layer_order = ["plate", "typography", "route_strokes"]
    with pytest.raises(AssertionError):
        ER.EpisodeRenderer._assert_zorder(r)


# ---------------------------------------------------------------- 3. label rest
def _tokens():
    return {
        "typography": {
            "appear_fade_s": 0.2, "exit_fade_s": 0.2, "min_dwell_s": 0.8,
            "flicker_gap_s": 0.3, "anchor_drift_max_px": 60, "drift_px_per_frame": 8,
            "clamp_max_px": 60, "edge_margin_px": 12, "line_obstacle_px": 10,
            "caption_clear_px": 8.0, "settle_pan_h_s": 0.35,
        },
        "motion": {"easing_k": 2.0},
    }


def test_a_clear_label_holds_its_offset_with_a_still_anchor():
    sm = MOD.LabelSmoother(_tokens())
    font = ImageFont.load_default()
    req = {"id": "geo:SEA", "text": "SEA", "ax": 540.0, "ay": 900.0, "pref_dx": 0.0, "pref_dy": 0.0,
           "kind": "place", "font": font, "follow": False, "extra": None, "block_w": 120.0,
           "block_h": 40.0}
    sm.place(0.0, [req], [], lines=[])
    first = sm.traces[-1]
    for k in range(1, 8):
        sm.place(k * 0.2, [dict(req)], [], lines=[])
    last = sm.traces[-1]
    assert (last["ox"], last["oy"]) == pytest.approx((first["ox"], first["oy"]))


def test_label_rest_gate_flags_a_hop_that_never_arrives():
    row = {"t": 0.0, "id": "geo:SEA", "text": "SEA", "kind": "place", "alpha": 1.0,
           "in_frac": 1.0, "occ": 0.0, "px": 0.0, "py": 0.0, "tx": 0.0, "ty": 0.0,
           "ox": 0.0, "oy": 0.0, "lx": 500.0, "ly": 900.0, "ink": [440, 880, 560, 920]}
    ts = [round(-0.2 + 0.2 * i, 2) for i in range(20)]
    settled = [dict(row, t=t) for t in ts]
    # Offset keeps chasing a target it never reaches: a slide, not an ease.
    crawling = [dict(row, t=t, ox=min(6.0, 2.0 * max(0.0, t + 0.2))) for t in ts]
    tokens = SS.load()
    assert LQ.evaluate(settled, tokens)["gates"]["G-LBL-REST"]["pass"] is True
    assert LQ.evaluate(crawling, tokens)["gates"]["G-LBL-REST"]["pass"] is False


# ---------------------------------------------------------------- 4. learned tables wired
def test_historical_only_kind_uses_the_modern_looks_bright_rule():
    tab = json.loads((PKG / "learned_text_styles.json").read_text())
    modern = TS.TextStyles(tab, look="satellite")
    hist = TS.TextStyles(tab, look="historical")
    st = modern.style("event_title")
    ref = modern._bright_reference()
    assert st["fill_hex"] == ref["fill_hex"]
    assert float((st.get("outline") or {}).get("width_px") or 0) > 0
    # the historical look keeps its own measured style
    assert hist.style("event_title")["fill_hex"] == "#333B30"


def test_font_weight_follows_the_learned_stroke_ratio():
    tab = json.loads((PKG / "learned_text_styles.json").read_text())
    kinds = tab["looks"]["satellite"]["kinds"]
    ratios = {}
    for kind in ("country", "water_body", "place", "quantity"):
        target = float(kinds[kind]["stem_h"])
        w = TS.weight_for_stem("inter", target)
        assert w is not None
        ratios[kind] = TS.stem_ratio("inter", w)
    spread = max(ratios.values()) / min(ratios.values())
    table = (max(float(kinds[k]["stem_h"]) for k in ("country", "water_body", "place", "quantity"))
             / min(float(kinds[k]["stem_h"]) for k in ("country", "water_body", "place", "quantity")))
    assert spread <= table * 1.02


def test_ink_box_is_the_painted_box_for_a_tilted_two_line_block():
    tab = json.loads((PKG / "learned_text_styles.json").read_text())
    t = TS.TextStyles(tab, look="satellite")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    t.draw(ov, (500.0, 900.0), "+6,000 km", "quantity", sub="3,700 mi", tilt_deg=6.1,
           alpha=1.0, font=t.font("quantity"), px=65)
    rec = t.records[-1]
    paint = rec["paint"]
    w, h = t.ink_size("quantity", "+6,000 km", "3,700 mi", px=65, tilt_deg=6.1)
    assert (paint[2] - paint[0]) == pytest.approx(w, abs=1.5)
    assert (paint[3] - paint[1]) == pytest.approx(h, abs=1.5)
    assert (paint[0] + paint[2]) / 2 == pytest.approx(500, abs=1.5)
    assert (paint[1] + paint[3]) / 2 == pytest.approx(900, abs=1.5)


def test_camera_planner_reads_the_learned_rhythm_table():
    tab = json.loads((PKG / "learned_rhythm.json").read_text())
    rule = tab["transition_rule"]
    got = CP.transition_rule()
    assert float(got["zoom_through"]["min_span_ratio"]) == float(rule["zoom_through"]["min_span_ratio"])
    assert float(got["cut"]["center_shift_views_min"]) == float(rule["cut"]["center_shift_views_min"])
    src = Path(CP.__file__).read_text()
    for name in ("ZOOM_THROUGH_MIN_SPAN_RATIO", "ZOOM_THROUGH_MAX_DUR_S", "CUT_CENTER_SHIFT_VIEWS"):
        assert f"{name} = " not in src, f"{name} is a second copy of the learned rule"


def test_learned_tables_have_no_unread_undeclared_key():
    LA.reset()
    tok = SS.load()
    t = TS.TextStyles(tok["text_styles"], look="satellite", tokens=tok)
    for kind in ("country", "water_body", "place", "event_title", "quantity", "count", "year", "date"):
        t.style(kind)
        t.font(kind)
        t.case(kind, "A")
        t.dwell(kind)
        t.tilt(kind)
        t.ink_size(kind, "A")
    t.label_kind("SEA")
    t.number_kind("12%")
    CP.transition_rule()
    gaps = LA.audit("learned_text_styles", tok["text_styles"])
    rhythm = LA.audit("learned_rhythm", tok["rhythm"])
    assert gaps["uncovered"] == [], gaps["uncovered"][:8]
    assert rhythm["uncovered"] == [], rhythm["uncovered"][:8]
    gate = LA.gate({"learned_text_styles": tok["text_styles"], "learned_rhythm": tok["rhythm"]})
    assert gate["status"] == "PASS"


def test_build_check_declares_every_connected_table_key():
    import build_learned_bot_requests as B
    for name in B.AUDITED_TABLES:
        obj = B.TABLES[name]
        declared = obj.get("consumers") or {}
        missing = [k for k in obj if k != "consumers" and k not in declared]
        assert not missing, (name, missing)


# ---------------------------------------------------------------- 5. pixel gates
def _frame_with(text_colour, x=300, y=1200):
    """Text on the dark (ocean) half - the case the request measured for NOV 2023."""
    img = Image.new("RGB", (W, H), (30, 60, 74))
    ImageDraw.Draw(img).rectangle((0, 0, W, H // 2), fill=(190, 175, 140))  # bright land above
    f = ImageFont.truetype(str(TS.GE.font_path("inter") or ""), 48)
    ImageDraw.Draw(img).text((x, y), "NOV 2023", font=f, fill=text_colour)
    return np.asarray(img), (x + 2, y + 8, x + 220, y + 56)


def test_ink_visible_separates_a_dark_fill_from_a_bright_one():
    dark, box = _frame_with((70, 66, 50))
    bright, _ = _frame_with((250, 250, 248))
    assert TM.pixel_text_contrast(bright, box)[0] > TM.pixel_text_contrast(dark, box)[0]
    assert TM.text_present(dark, box, min_ratio=1.5) is False
    assert TM.text_present(bright, box, min_ratio=1.5) is True


def test_text_contrast_floor_comes_from_the_table():
    tab = json.loads((PKG / "learned_text_styles.json").read_text())
    assert tab["contrast_safe"]["present_min_ratio"] == 1.5
    assert tab["contrast_safe"]["ink_match_tol_px"] == 3.0
    q = BQ.BotRequestQC(_Stub())
    tab = json.loads((PKG / "learned_text_styles.json").read_text())
    q.r.text = TS.TextStyles(tab, look="satellite")
    q.r.text_pixel_checks = [{"t": 1.0, "kind": "event_title", "ratio": 1.2, "id": "x"}]
    q._text()
    assert q.res["G-TXT-INK-VISIBLE"]["status"] == "FAIL"
    q.r.text_pixel_checks = [{"t": 1.0, "kind": "event_title", "ratio": 4.0, "id": "x"}]
    q._text()
    assert q.res["G-TXT-INK-VISIBLE"]["status"] == "PASS"