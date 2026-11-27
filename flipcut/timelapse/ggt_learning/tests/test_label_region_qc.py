"""Label visibility, territory activation, spec units and the new label/region gates.

Every gate is exercised twice: once with a trace that should pass and once with a trace
that breaks exactly that rule, so an empty or one-sided gate cannot pass silently
(request §6/§7-4 "새 게이트마다 양성/음성 테스트(공허 PASS 방지 포함)").
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import episode_render as EP  # noqa: E402
import label_layout as LL  # noqa: E402
import modules as M  # noqa: E402
import qc_labels_region as Q  # noqa: E402
import selector as SEL  # noqa: E402
import style_system as SS  # noqa: E402

TOK = SS.load()


class _F:
    def getbbox(self, text):
        return (0, 0, 8 * len(text), 20)


def _req(rid="geo:RED SEA", text="RED SEA", ax=500.0, ay=900.0, dx=0.0, dy=0.0):
    return {"id": rid, "text": text, "ax": ax, "ay": ay, "kind": "place",
            "pref_dx": dx, "pref_dy": dy, "follow": False, "font": _F()}


def _run(sm, frames, req=None, boxes=None, lines=None, busy=False):
    out = []
    for i in range(frames):
        out.append(sm.place(i / 30.0, [req or _req()], boxes or [], lines=lines, cam_busy=busy))
    return out


# --------------------------------------------------------------- placement rules

def test_label_near_edge_stays_fully_in_frame():
    sm = M.LabelSmoother(TOK)
    # anchor 30 px from the right edge: the box would overflow, so it is nudged inside
    recs = _run(sm, 20, req=_req(ax=1060.0, ay=900.0))
    drawn = [r[0] for r in recs if r]
    assert drawn, "a label whose anchor is inside the frame must still be drawn"
    for r in drawn:
        assert r["in_frac"] if "in_frac" in r else True
    trace = [t for t in sm.traces if t["alpha"] >= 0.5]
    assert trace and all(t["in_frac"] == 1.0 for t in trace)
    assert any(abs(t["cx"]) > 0 for t in trace), "the in-frame correction is reported as cx"


def test_label_anchor_inside_caption_band_is_lifted_above_it():
    sm = M.LabelSmoother(TOK)
    _run(sm, 20, req=_req(ay=float(LL.CAPTION_BAND_TOP) + 20))
    trace = [t for t in sm.traces if t["alpha"] >= 0.5]
    assert trace, "the label is still shown, just above the caption band"
    assert all(t["cap_frac"] < 0.3 for t in trace)
    assert all(t["bbox"][3] <= sm.band[1] + 1 for t in trace)


def test_label_keeps_min_dwell_after_its_op_ends():
    sm = M.LabelSmoother(TOK)
    recs = _run(sm, 6)                       # 0.2 s of requests
    more = [sm.place(0.2 + i / 30.0, [], []) for i in range(40)]
    drawn_t = [t["t"] for t in sm.traces if t["alpha"] >= 0.9]
    assert drawn_t, "the label is latched, so it keeps drawing after its op ends"
    assert max(drawn_t) - min(drawn_t) >= TOK["typography"]["min_dwell_s"] - 1e-6


def test_label_returns_inside_flicker_gap_is_one_run():
    sm = M.LabelSmoother(TOK)
    _run(sm, 9)                                    # 0..0.27 s
    for i in range(6):                             # 0.3 s gap
        sm.place(0.3 + i / 30.0, [], [])
    _run(sm, 20)                                   # comes back
    runs = Q._runs([t for t in sm.traces if Q._visible(t)], Q._visible)
    assert len(runs) == 1, f"expected one continuous run, got {[Q._span(r) for r in runs]}"


def test_route_line_is_a_label_obstacle():
    sm = M.LabelSmoother(TOK)
    # a horizontal route line right through the preferred label position
    line = [(300.0, 900.0), (800.0, 900.0)]
    recs = _run(sm, 20, lines=[line])
    trace = [t for t in sm.traces if t["alpha"] >= 0.5]
    assert trace
    assert min(t["occ"] for t in trace[-8:]) < 0.08, "the label must clear the route stroke"


# --------------------------------------------------------------- territory activation

def test_spec_wash_turns_on_region_modules():
    mods = SEL.select(SEL.load(), ["territory_focus"],
                      context={"beat_type": "territory_shift", "region_requested": True})
    assert "region_outline_glow" in mods and "region_soft_wash" in mods


def test_yaml_rule_still_applies_when_the_learner_has_a_record():
    # modern_geo is a selector.yaml rule; region records exist in learned_usage_rules.json
    mods = SEL.select(SEL.load(), ["modern_geo"], context={"beat_type": "comparison_or_reveal"})
    assert "region_soft_wash" in mods


def test_learned_skip_still_vetoes_the_spec_intent():
    rules = {"modules": {"region_soft_wash": {"skip": [{"when": "beat_type", "beat_type": "territory_shift"}]}}}
    mods = SEL.select(SEL.load(), ["territory_focus"],
                      context={"beat_type": "territory_shift", "region_requested": True},
                      usage_rules=rules)
    assert "region_soft_wash" not in mods


def test_wash_op_is_collected_once_not_per_frame(tmp_path):
    spec = EP.load_spec(HERE / "episodes" / "red_sea.yaml")
    timing = EP.load_timing(spec, tmp_path)
    scene = EP.staging_spec(spec, timing)
    stage = EP.Stage(spec, scene, TOK, SEL.load(), HERE / "episodes" / "red_sea.yaml")
    assert stage.wash["b04_houthis"] == ["Yemen"]
    assert stage.wash["b11_egypt"] == ["Egypt"]
    assert "_wash_countries" not in spec["beats"][3]


# --------------------------------------------------------------- spec units

def test_camera_at_without_unit_is_rejected(tmp_path):
    src = (HERE / "episodes" / "panama_canal.yaml").read_text()
    bad = src.replace("at_frac: [0.0, 0.40]", "at: [0.0, 0.40]")
    p = tmp_path / "bad.yaml"
    p.write_text(bad)
    with pytest.raises(EP.SpecError) as exc:
        EP.load_spec(p)
    assert "at_s" in str(exc.value)


def test_camera_at_s_is_seconds_and_at_frac_is_share_of_beat(tmp_path):
    spec = EP.load_spec(HERE / "episodes" / "red_sea.yaml")
    timing = EP.load_timing(spec, tmp_path)
    scene = EP.build_scene_spec(spec, timing)
    b01 = scene["beats"][0]
    dur = b01["t_end"] - b01["t_start"]
    ev = [e for e in b01["events"] if e["type"] == "territory_focus"]
    assert [round(e["t"] - b01["t_start"], 2) for e in ev[:3]] == [0.0, 0.95, 1.75]
    assert round(ev[1]["t_arrive"] - ev[1]["t"], 2) == 0.8
    assert round(ev[2]["t_arrive"] - ev[2]["t"], 2) == 1.0
    # a fraction camera keeps its share of the beat
    b02 = scene["beats"][1]
    ev2 = [e for e in b02["events"] if e["type"] != "number_label"]
    assert round(ev2[1]["t"] - b02["t_start"], 3) == round(0.58 * (b02["t_end"] - b02["t_start"]), 3)


# --------------------------------------------------------------- gates

def _trace(t, rid="geo:RED SEA", text="RED SEA", x=500.0, y=900.0, alpha=1.0,
           in_frac=1.0, cap=0.0, occ=0.0, ox=0.0, oy=0.0, px=0.0, py=0.0):
    return {"t": round(t, 4), "id": rid, "text": text, "kind": "place",
            "ax": x - ox, "ay": y - oy, "lx": x, "ly": y, "ox": ox, "oy": oy,
            "cx": 0.0, "cy": 0.0, "bbox": [int(x - 40), int(y - 15), int(x + 40), int(y + 15)],
            "alpha": alpha, "in_frac": in_frac, "cap_frac": cap, "occ": occ,
            "held": False, "px": px, "py": py}


def _seq(t0=0.0, dur=2.0, **kw):
    n = int(round(dur * 30))
    return [_trace(t0 + i / 30.0, **kw) for i in range(n)]


def _region_frames(beat="b04", t0=20.0, dur=3.0, tw_from=0.2, glow=True):
    out = []
    for i in range(int(dur * 30)):
        t = t0 + i / 30.0
        tw = 1.0 if i / 30.0 >= tw_from else 0.0
        out.append({"t": round(t, 4), "beat": beat, "tw": tw, "glow": bool(glow and tw > 0.05)})
    return out


def _eval(traces, **kw):
    base = dict(region_frames=_region_frames(), wash_beats={"b04": 0.0},
                spec_beat_times={"b04": (20.0, 26.0)},
                ident_ops=[{"asset_id": "a", "beat_id": "b04", "t_hold0": 1.0, "t_hold1": 1.8}],
                staged_ids={"a"}, required_asset_ids={"a"}, camera_events=3, max_labels_on_screen=2)
    base.update(kw)
    return Q.evaluate(traces, TOK, **base)


def test_gates_pass_on_a_clean_trace():
    ev = _eval(_seq())
    assert ev["pass"], ev["violations"]


def test_gate_dwell_catches_a_blink():
    traces = _seq(0.0, 0.4) + _seq(3.0, 2.0)
    ev = _eval(traces)
    assert not ev["gates"]["G-LBL-DWELL"]["pass"]


def test_gate_clip_catches_an_edge_cut():
    traces = _seq(in_frac=0.6)
    ev = _eval(traces)
    assert not ev["gates"]["G-LBL-CLIP"]["pass"]


def test_gate_occ_catches_caption_band_and_route_overlap():
    ev = _eval(_seq(cap=0.8))
    assert not ev["gates"]["G-LBL-OCC"]["pass"]
    ev2 = _eval(_seq(occ=0.5))
    assert not ev2["gates"]["G-LBL-OCC"]["pass"]


def test_gate_speed_catches_a_whip():
    traces = []
    for i in range(60):
        traces.append(_trace(i / 30.0, x=200.0 + i * 20.0))   # 600 px/frame
    ev = _eval(traces)
    assert not ev["gates"]["G-LBL-SPEED"]["pass"]


def test_gate_anchor_catches_drift_from_the_preferred_offset():
    traces = [_trace(i / 30.0, ox=min(90.0, i * 3.0), px=0.0) for i in range(30)]
    ev = _eval(traces)
    assert not ev["gates"]["G-LBL-ANCHOR"]["pass"]


def test_gate_region_catches_a_missing_wash():
    ev = _eval(_seq(20.0, 2.0), region_frames=_region_frames(dur=0.5, glow=False))
    assert not ev["gates"]["G-REGION"]["pass"]


def test_gate_ident_hold_catches_short_holds():
    ev = _eval(_seq(), ident_ops=[{"asset_id": "a", "beat_id": "b04", "t_hold0": 1.0, "t_hold1": 1.5}])
    assert not ev["gates"]["G-IDENT-HOLD"]["pass"]


def test_gate_staging_catches_a_missing_asset():
    ev = _eval(_seq(), required_asset_ids={"a", "b"}, staged_ids={"a"})
    assert not ev["gates"]["G-STAGING"]["pass"]


def test_empty_trace_fails_instead_of_passing_vacuously():
    ev = _eval([])
    assert not ev["pass"]
    for name in ("G-LBL-DWELL", "G-LBL-CLIP", "G-LBL-OCC", "G-LBL-SPEED", "G-LBL-ANCHOR", "G-QC-LIVE"):
        assert not ev["gates"][name]["pass"], name
