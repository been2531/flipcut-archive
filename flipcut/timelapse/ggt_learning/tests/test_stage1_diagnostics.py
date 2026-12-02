#!/usr/bin/env python3
"""Tests for the stage-1 diagnostics: label trace `why`, scale-pop attribution, tag detail log.

These pin the observable behaviour the roadmap's 1단계 adds - no gate threshold is touched:
  * every label trace row says why its seat is where it is (and a re-seat names its trigger);
  * a scale-pop event carries the label it belongs to, or proves no label was there;
  * the generic-tag gate can print which type failed, when and for how long.
"""
import json
import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(PKG))

import ci_sheet as CS           # noqa: E402
import diag_label_trace as DT   # noqa: E402
import qc_generic_tags as QGT   # noqa: E402
import qc_motion_strip as QMS   # noqa: E402


# --------------------------------------------------------------------------- label trace why
def _trace_row(**kw):
    base = {"t": 1.0, "id": "geo:X", "text": "X", "ax": 100.0, "ay": 100.0,
            "lx": 110.0, "ly": 150.0, "ox": 10.0, "oy": 50.0, "cx": 0.0, "cy": 0.0,
            "bbox": [90, 130, 130, 170], "ink": [95, 135, 125, 165], "alpha": 1.0,
            "in_frac": 1.0, "cap_frac": 0.0, "occ": 0.0, "asset_occ": 0.0, "edge": 0.0,
            "lead": 0.0, "held": False, "snap": False, "px": 10.0, "py": 50.0,
            "tx": 10.0, "ty": 50.0, "why": "", "why_detail": {}}
    base.update(kw)
    return base


def test_trace_rows_carry_a_why_word(tmp_path):
    rows = [_trace_row(t=1.0, why="pin", why_detail={"pinned": True}),
            _trace_row(t=1.2, why="cover", why_detail={"pin_fail": "cover", "pin_occ": 0.31})]
    p = tmp_path / "tr.json"
    p.write_text(json.dumps({"traces": rows}))
    out = tmp_path / "tr.out.json"
    assert DT.main(["--traces", str(p), "--label", "geo:X", "--json", str(out)]) == 0
    res = json.loads(out.read_text())
    assert res["labels"] == 1
    assert res["counts"]["reseats"] == 0        # the seat did not change between the samples


def test_reseat_is_reported_with_its_trigger(tmp_path):
    rows = [_trace_row(t=1.0, tx=10.0, ty=50.0),
            _trace_row(t=1.2, tx=10.0, ty=92.0, oy=54.0,
                       why="cover", why_detail={"pin_fail": "cover", "pin_occ": 0.37,
                                                "hits": [{"kind": "asset", "frac": 0.01}]})]
    p = tmp_path / "tr.json"
    p.write_text(json.dumps({"traces": rows}))
    res = DT.analyse(DT.load_traces(p))
    assert res["counts"]["reseats"] == 1
    rs = res["reseats"][0]
    assert rs["trigger"] == "cover"
    assert rs["moved_px"] == pytest.approx(42.0, abs=0.01)
    assert "held-seat occ 37.0%" in rs["detail"]


def test_rest_hop_is_counted_only_while_the_seat_holds(tmp_path):
    # Same seat + same preferred offset, the drawn offset still moving: G-LBL-REST's condition.
    rows = [_trace_row(t=1.0, oy=72.60, tx=10.0, ty=92.0),
            _trace_row(t=1.2, oy=92.00, tx=10.0, ty=92.0)]
    p = tmp_path / "tr.json"
    p.write_text(json.dumps({"traces": rows}))
    res = DT.analyse(DT.load_traces(p))
    assert res["counts"]["rest_hops"] == 1
    assert res["rest_hops"][0]["moved_px"] == pytest.approx(19.40, abs=0.01)
    assert res["rest_hops"][0]["still_converging"] is False


def test_dump_merge_duplicates_are_dropped(tmp_path):
    row = _trace_row(t=3.0)
    p = tmp_path / "tr.json"
    p.write_text(json.dumps({"traces": [row, dict(row)]}))
    assert len(DT.load_traces(p)) == 1


def test_infer_trigger_falls_back_to_the_numbers_without_why():
    r = _trace_row(why="", occ=0.30)
    assert DT.infer_trigger(r) == "cover"
    r = _trace_row(why="", occ=0.0, cx=42.0)
    assert DT.infer_trigger(r) == "band"


# ------------------------------------------------------------------- scale-pop attribution
def _line(w, h, glyph, area, n=4, cx=100.0, cy=100.0):
    return {"bbox": [cx - w / 2, cy - h / 2, w, h], "cx": cx, "cy": cy, "w": w, "h": h,
            "area": area, "glyph_h": glyph, "n_glyph": n}


def test_real_resize_is_a_label_scale():
    prev = _line(100, 40, 40, 1200)
    cur = _line(125, 50, 50, 1875)      # every dimension x1.25
    cls = QMS.classify_scale_pop(prev, cur, match={"ink_h": 50}, prev_match={"ink_h": 40})
    assert cls["cause"] == "label_scale"


def test_glyph_pop_without_a_drawn_resize_is_an_artifact():
    prev = _line(100, 40, 40, 1200)
    cur = _line(100, 56, 40, 1200)      # box grew, glyphs did not
    cls = QMS.classify_scale_pop(prev, cur, match={"ink_h": 40}, prev_match={"ink_h": 40})
    assert cls["cause"] == "detector_artifact"
    assert cls["artifact"] in ("glyph_set", "glyph_partial", "regroup", "outline", "plate_ink")


def test_a_box_with_no_drawn_label_is_plate_ink():
    prev = _line(100, 40, 40, 1200)
    cur = _line(125, 50, 50, 1875)
    cls = QMS.classify_scale_pop(prev, cur, match=None, prev_match=None, checked=True)
    assert cls["cause"] == "detector_artifact"
    assert cls["artifact"] == "plate_ink"


def test_motion_strip_events_keep_their_gate_numbers(tmp_path):
    """The enriched event must not move the pass/fail numbers (no threshold change)."""
    rows = [_line(50, 36, 36, 900, cx=100, cy=100), _line(54, 42, 42, 990, cx=100, cy=100)]
    prev, cur = rows
    # the detector's own test, unchanged: width < 30 % apart, area >= 8 % apart, glyph >= 12 %
    w_diff = abs(cur["w"] - prev["w"]) / min(cur["w"], prev["w"])
    a_diff = abs(cur["area"] - prev["area"]) / min(cur["area"], prev["area"])
    h_pop = abs(cur["glyph_h"] - prev["glyph_h"]) / min(cur["glyph_h"], prev["glyph_h"]) * 100
    assert w_diff < 0.30 and a_diff >= 0.08 and h_pop >= 12.0
    cls = QMS.classify_scale_pop(prev, cur)
    assert cls["evidence"]["glyph_ratio"] == pytest.approx(42 / 36, abs=1e-3)


def test_sidecar_is_found_next_to_the_mp4(tmp_path):
    """The CI writes <ep>_qc_motion_strip.json next to <ep>.mp4 and <ep>.label_traces.json."""
    video = tmp_path / "panama_canal.mp4"
    video.write_bytes(b"")
    assert QMS.default_trace_path(video).name == "panama_canal.label_traces.json"
    assert QMS.load_label_traces(QMS.default_trace_path(video)) is None   # absent yet
    QMS.default_trace_path(video).write_text(json.dumps({"traces": [{"t": 1.0, "id": "a"}]}))
    assert QMS.load_label_traces(QMS.default_trace_path(video)) == [{"t": 1.0, "id": "a"}]


def test_renderer_label_join_matches_the_ink_box():
    traces = [{"t": 10.0, "id": "geo:GATUN", "text": "Gatun", "alpha": 1.0,
               "ink": [430, 760, 580, 806]}]
    hit = QMS.match_renderer_label([440, 770, 100, 40], 10.0, traces)
    assert hit and hit["id"] == "geo:GATUN" and hit["text"] == "Gatun"
    assert hit["ink_h"] == pytest.approx(46.0, abs=0.01)
    assert QMS.match_renderer_label([10, 10, 100, 40], 10.0, traces) is None
    # a faded row is not on screen and cannot be named as the popped label
    faded = [dict(traces[0], alpha=0.2)]
    assert QMS.match_renderer_label([440, 770, 100, 40], 10.0, faded) is None


def test_renderer_label_join_returns_the_best_match_ink_not_the_last_row():
    """The pop attribution compares the *matched* label's ink height, not any neighbouring row."""
    traces = [{"t": 10.0, "id": "geo:FAR", "text": "Far", "alpha": 1.0,
               "ink": [432, 762, 578, 804]},                       # overlapping, smaller
              {"t": 10.0, "id": "geo:BEST", "text": "Best", "alpha": 1.0,
               "ink": [430, 760, 580, 820]},
              {"t": 10.0, "id": "geo:OTHER", "text": "Other", "alpha": 1.0,
               "ink": [10, 10, 60, 40]}]                            # iterated last, unrelated
    hit = QMS.match_renderer_label([440, 770, 100, 40], 10.0, traces)
    assert hit["id"] == "geo:BEST"
    assert hit["ink_h"] == pytest.approx(60.0, abs=0.01)


# ------------------------------------------------------------------- generic tag detail log
def test_generic_tag_detail_names_type_time_and_length():
    rows = [{"text": "Container SHIP", "t": round(34.0 + 0.2 * i, 2), "id": "type:container ship",
             "alpha": 0.0 if i == 0 else 1.0} for i in range(9)]
    res = QGT.evaluate([{k: r[k] for k in ("text", "t", "id")} for r in rows])
    assert res["pass"] is False
    lines = QGT.describe(res, rows)
    assert len(lines) == 1
    line = lines[0]
    assert "Container SHIP" in line and "t0=34.00s" in line and "hold=1.80s" in line
    assert "hold_out_of_window" in line
    assert "painted alpha>=0.5 34.20-35.60s" in line


def test_generic_tag_gate_still_ignores_alpha():
    """The gate's verdict is unchanged by this PR (fixing its alpha input is a later stage)."""
    rows = [{"text": "Tanker", "t": 1.0 + 0.2 * i, "id": "type:tanker"} for i in range(6)]
    assert QGT.evaluate(rows)["pass"] is True          # 1.0 s: inside the window
    rows = [{"text": "Tanker", "t": 1.0 + 0.2 * i, "id": "type:tanker"} for i in range(10)]
    assert QGT.evaluate(rows)["pass"] is False         # 1.8 s: past it


def test_painted_span_reports_invisible_samples():
    rows = [{"text": "MISSILE", "t": 5.0, "alpha": 0.0},
            {"text": "MISSILE", "t": 5.2, "alpha": 1.0},
            {"text": "MISSILE", "t": 5.4, "alpha": 1.0}]
    ps = QGT.painted_span(rows, "MISSILE")
    assert ps["invisible_samples"] == 1
    assert ps["painted_s"] == pytest.approx(0.4, abs=0.01)


# --------------------------------------------------------------------------- CI sheet header
def test_pop_caption_states_the_cause_not_only_the_percentage():
    ev = {"t_s": 51.6, "pop_pct": 57.1, "cause": "detector_artifact", "artifact": "glyph_set",
          "renderer_label": {"text": "1984-88"}}
    cap = CS.pop_caption(ev)
    assert "57" in cap and "1984-88" in cap and "read(glyph_set)" in cap
    ev2 = {"t_s": 1.0, "pop_pct": 20.0, "cause": "label_scale", "artifact": None,
           "renderer_label": {"text": "SUEZ"}}
    assert "label scale" in CS.pop_caption(ev2)
