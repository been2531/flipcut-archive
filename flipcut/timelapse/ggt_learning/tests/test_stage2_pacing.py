"""Stage 2: shot pacing (P0-A) and narration-visual binding (P0-B).

The camera hold cap and the narration-coverage band are the gates as they stand.
These tests show a plan that violates the hold cap is repaired by a framing breath,
and a sentence with no detector-visible mark gets an anchor the pixel gate can see.
No episode name is special-cased.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import camera_planner as CP  # noqa: E402
import episode_render as EP  # noqa: E402
import modules as MOD  # noqa: E402
import mover_plan as MV  # noqa: E402
import narr_visual as NV  # noqa: E402
import qc_narr_visual as QN  # noqa: E402
import shot_planner as SP  # noqa: E402
import style_system as SS  # noqa: E402
import visual_event_log as VEL  # noqa: E402

PRESETS = json.loads((HERE / "geoglobetales_presets.json").read_text())
EPISODES = ("red_sea", "hormuz_strait", "panama_canal")


def _bounds():
    return PRESETS["camera_policy"]["qc_bounds"]


def _plan(segments, duration):
    return CP.EventCameraPlan(segments, duration, easing_k=0.75)


def _zoom(a, b, t0, t1, reason):
    """A bridge whose zoom rate stays near 12 %/s: moving, and under the p90 cap."""
    return CP.Segment(t0, t1, "transition", a, b, reason=reason, easing="zoom_through")


def _hold_plan():
    """Two over-long reads inside an otherwise legal move. Only the holds fail the gate.

    The bridges change span by about 1.27x over 3 s (near 12 %/s). The two reads are
    4.1 s and 2.8 s. Static time is ~7 s of 24 s, inside the static-ratio band, so the
    unpaced plan fails on the hold cap alone.
    """
    wide = (0.52, 0.46, 16.0 / 360.0)
    tight = (0.52, 0.46, 12.6 / 360.0)
    segs = [
        _zoom(wide, tight, 0.0, 3.0, "arrive"),
        CP.Segment(3.0, 7.1, "hold_read", tight, tight, reason="read"),
        _zoom(tight, wide, 7.1, 10.1, "leave"),
        CP.Segment(10.1, 12.9, "hold_read", wide, wide, reason="park"),
        _zoom(wide, tight, 12.9, 15.9, "a"),
        _zoom(tight, wide, 15.9, 18.9, "b"),
        _zoom(wide, tight, 18.9, 21.9, "c"),
        _zoom(tight, wide, 21.9, 24.9, "d"),
    ]
    return _plan(segs, 24.9)


def _scene():
    return {"beats": [{"beat_id": "b", "labels": []}]}


def _sig(plan):
    return [(round(s.t0, 5), round(s.t1, 5), s.kind, s.reason, s.easing)
            for s in plan.segments]


def _sample(plan, t):
    lon, lat, span, kind = plan.evaluate(float(t))
    return (lon, lat, span, kind)


# ---------------------------------------------------------------- gates stay strict

def test_hold_and_coverage_thresholds_are_unchanged():
    box = _bounds()
    assert box["hold_max_s"] == 2.5
    assert box["hold_min_s"] == 0.5
    assert CP.STATIC_ZOOM_PCT_S == 2.5 and CP.STATIC_PAN_H_S == 0.025
    assert QN.MIN_AREA == 250 and QN.AREA_CHANGE == 0.35
    ref = QN.measured_reference()
    assert ref["coverage"]["p25"] == 0.885 and ref["coverage"]["p50"] == 0.928


def test_pacing_modules_do_not_name_an_episode():
    for name in ("shot_planner.py", "visual_event_log.py"):
        text = (HERE / name).read_text().lower()
        for token in ("panama", "hormuz", "red_sea", "red sea", "gatun"):
            assert token not in text, f"{name} mentions {token}"


# ---------------------------------------------------------------- P0-A shot planner

def test_unpaced_synthetic_holds_fail_the_gate():
    qc = CP.validate_plan(_hold_plan(), _scene(), PRESETS)
    assert qc["passed"] is False
    longs = [h for h in qc["metrics"]["holds_s"] if h > 2.5]
    assert 4.1 in longs and 2.8 in longs


def test_pace_brings_holds_inside_the_gate_without_moving_the_bridges():
    original = _hold_plan()
    # The bridges themselves are not static, so pacing must not move them.
    before = [_sample(original, t) for t in list(np.arange(0.0, 3.0, 0.1)) + list(np.arange(7.1, 10.1, 0.1))]
    plan = _hold_plan()
    SP.pace(plan, PRESETS)
    qc = CP.validate_plan(plan, _scene(), PRESETS)
    assert qc["passed"], qc["violations"]
    holds = qc["metrics"]["holds_s"]
    assert holds and all(0.5 <= h <= 2.5 for h in holds)
    assert any(s.reason.startswith("shot_breath:") for s in plan.segments)
    after = [_sample(plan, t) for t in list(np.arange(0.0, 3.0, 0.1)) + list(np.arange(7.1, 10.1, 0.1))]
    for a, b in zip(before, after):
        assert a[0] == pytest.approx(b[0], abs=1e-6)
        assert a[1] == pytest.approx(b[1], abs=1e-6)
        assert a[2] == pytest.approx(b[2], abs=1e-4)


def test_breath_is_a_real_zoom_under_the_speed_cap():
    plan = _hold_plan()
    SP.pace(plan, PRESETS)
    ts, _, zoom, pan, is_static = CP.sample_motion(plan)
    breath_z = []
    for i, st in enumerate(is_static):
        t = float(ts[i + 1])
        reason = ""
        for seg in plan.segments:
            if seg.t0 <= t <= seg.t1 + 1e-9:
                reason = seg.reason
                break
        if reason.startswith("shot_breath:"):
            breath_z.append(zoom[i])
            assert not st
    assert breath_z
    cap = float(_bounds()["zoom_pct_s_p90_upper_bound"])
    assert min(breath_z) > CP.STATIC_ZOOM_PCT_S
    assert max(breath_z) < cap


def test_pace_is_a_no_op_on_a_plan_the_gate_already_accepts():
    wide = (0.5, 0.4, 20.0 / 360.0)
    tight = (0.5, 0.4, 12.0 / 360.0)
    segs = [
        CP.Segment(0.0, 1.5, "transition", wide, tight, reason="in", easing="zoom_through"),
        CP.Segment(1.5, 3.0, "hold_read", tight, tight, reason="read"),
        CP.Segment(3.0, 4.5, "transition", tight, wide, reason="out", easing="zoom_through"),
    ]
    plan = _plan(segs, 4.5)
    before = _sig(plan)
    assert CP.validate_plan(plan, _scene(), PRESETS)["passed"]
    SP.pace(plan, PRESETS)
    assert _sig(plan) == before


def test_pace_is_idempotent():
    plan = _hold_plan()
    SP.pace(plan, PRESETS)
    once = _sig(plan)
    SP.pace(plan, PRESETS)
    assert _sig(plan) == once


def test_clipping_an_ease_keeps_the_parent_curve():
    wide = (0.40, 0.42, 40.0 / 360.0)
    tight = (0.55, 0.48, 8.0 / 360.0)
    seg = CP.Segment(0.0, 4.0, "transition", wide, tight, reason="glide", easing="")
    plan = _plan([seg], 4.0)
    # The flat tail of exp_out is where a hold gets glued on. The head must not move
    # when that tail is cut out for a breath.
    head = [_sample(plan, t) for t in (0.2, 0.6, 1.0)]
    plan.segments = [SP._clip(seg, 0.0, 1.4, 0.0, 1.4 / 4.0)]
    for t, prev in zip((0.2, 0.6, 1.0), head):
        got = _sample(plan, t)
        assert got[0] == pytest.approx(prev[0], abs=1e-6)
        assert got[1] == pytest.approx(prev[1], abs=1e-6)
        assert got[2] == pytest.approx(prev[2], abs=1e-4)


def test_route_follow_outside_a_breath_keeps_its_tip():
    """A route whose tip barely moves is one long static run. Pacing punches in and
    returns; the tip before that breath is the route's own tip."""
    wps = [[10.0, 20.0], [10.4, 20.0], [10.8, 20.05]]
    span = 12.0 / 360.0
    wide = (CP.lon_to_merc_x(8.0), CP.lat_to_merc_y(18.0), 18.0 / 360.0)
    start = (CP.lon_to_merc_x(10.0), CP.lat_to_merc_y(20.0), span)
    follow = dict(kind="route_follow", state_a=start, state_b=start, waypoints=wps,
                  span_mx_start=span, span_mx_end=span, reason="follow")
    segs = [
        _zoom(wide, start, 0.0, 4.0, "in"),
        CP.Segment(4.0, 8.5, **follow),
        _zoom(start, wide, 8.5, 16.0, "out"),
    ]
    original = _plan(segs, 16.0)
    assert any("holds above" in v for v in CP.validate_plan(original, _scene(), PRESETS)["violations"])
    before = _sample(original, 4.3)
    plan = _plan([
        _zoom(wide, start, 0.0, 4.0, "in"),
        CP.Segment(4.0, 8.5, **follow),
        _zoom(start, wide, 8.5, 16.0, "out"),
    ], 16.0)
    SP.pace(plan, PRESETS)
    qc = CP.validate_plan(plan, _scene(), PRESETS)
    assert qc["passed"], qc["violations"]
    got = _sample(plan, 4.3)
    assert got[0] == pytest.approx(before[0], abs=1e-4)
    assert got[1] == pytest.approx(before[1], abs=1e-4)
    assert got[2] == pytest.approx(before[2], abs=1e-3)


def _full_plan(name: str):
    spec = EP.load_spec(HERE / "episodes" / f"{name}.yaml")
    timing = EP.load_timing(spec, HERE / "ggt_learning_test_output" / "stage2" / name)
    scene = EP.staging_spec(spec, timing)
    tokens = SS.load()
    narr = NV.plan(spec, scene, timing, tokens)
    VEL.enrich(narr, spec, scene)
    NV.apply_retime(spec, narr)
    if narr.get("retime"):
        scene = EP.staging_spec(spec, timing)
    presets = PRESETS
    plan = CP.build_event_camera_plan(scene, presets)
    movers = MV.plan(spec, scene, timing)
    plan = CP.build_event_camera_plan(scene, presets, movers=MV.camera_movers(movers))
    iz = MOD.IdentZoom(tokens)
    iz.opportunities(scene)
    plan = iz.overlay(plan, scene)
    return spec, scene, narr, plan


@pytest.mark.parametrize("name", EPISODES)
def test_shipped_episodes_pass_camera_after_pacing(name):
    spec, scene, _narr, plan = _full_plan(name)
    raw = CP.validate_plan(plan, scene, PRESETS)
    SP.pace(plan, PRESETS)
    qc = CP.validate_plan(plan, scene, PRESETS)
    assert qc["passed"], (name, qc["violations"])
    holds = qc["metrics"]["holds_s"]
    assert all(0.5 <= h <= 2.5 for h in holds)
    # The two Panama runs the gate reported (2.8 s, 4.1 s) are the ones pacing exists for.
    if name == "panama_canal":
        assert raw["passed"] is False
        assert any(h > 2.5 for h in raw["metrics"]["holds_s"])
    else:
        assert raw["passed"] is True


def test_episodes_the_gate_already_accepted_are_not_repaced():
    for name in ("red_sea", "hormuz_strait"):
        _spec, _scene, _narr, plan = _full_plan(name)
        before = _sig(plan)
        SP.pace(plan, PRESETS)
        assert _sig(plan) == before


# ---------------------------------------------------------------- P0-B visual event log

def _narr_doc():
    return {
        "segments": [
            {"beat": "a", "t0": 0.0, "t1": 4.0, "ops": [
                {"op": "compare", "t0": 1.0, "base": 1, "new": 3}]},
            {"beat": "b", "t0": 4.0, "t1": 8.0, "ops": [
                {"op": "number", "t0": 4.5, "text": "12%"}]},
        ],
        "by_beat": {},
        "counts": {},
    }


def test_only_a_compact_growing_primitive_registers():
    assert VEL.op_registers({"op": "compare"}) is True
    assert VEL.op_registers({"op": "anchor"}) is True
    for kind in ("number", "label", "route", "ring", "dot", "measure", "sticker", "marker", "wash"):
        assert VEL.op_registers({"op": kind}) is False


def test_enrich_adds_one_anchor_only_where_nothing_registers():
    spec = {"region": {"bbox": [0.0, 0.0, 10.0, 10.0]}, "beats": []}
    scene = {"beats": [
        {"beat_id": "a", "focus_bbox": [1, 1, 3, 3]},
        {"beat_id": "b", "focus_bbox": [4, 4, 6, 6]},
    ]}
    doc = _narr_doc()
    # by_beat shares the segment op lists, the way narr_visual.plan builds them
    doc["by_beat"] = {s["beat"]: s["ops"] for s in doc["segments"]}
    VEL.enrich(doc, spec, scene)
    VEL.enrich(doc, spec, scene)
    by = {s["beat"]: s for s in doc["segments"]}
    assert by["a"]["detector_bound"] == "selector"
    assert all(o["op"] != "anchor" for o in by["a"]["ops"])
    assert by["b"]["detector_bound"] == "anchor"
    anchors = [o for o in by["b"]["ops"] if o["op"] == "anchor"]
    assert len(anchors) == 1
    assert anchors[0]["t0"] > by["b"]["t0"]
    assert doc["counts"]["anchors"] == 1
    assert doc["counts"]["detector_bound"] == 2


def test_log_records_one_birth_and_binds_only_the_window_that_contains_it():
    log = VEL.VisualEventLog()
    ctx = {"bid": "b", "t": 4.4, "scr": lambda p: (540.0, 700.0)}
    op = {"op": "anchor", "t0": 4.2, "ramp_s": 0.45, "index": 1, "at": [1.0, 2.0]}
    for t in (4.4, 4.6, 4.8, 5.2):
        ctx["t"] = t
        log.note_op(ctx, op, 1080, 1920)
    births = [e for e in log.events if e["phase"] == "birth"]
    assert len(births) == 1 and births[0]["qualifies"] is True
    doc = log.report([
        {"beat": "a", "t0": 0.0, "t1": 4.0},
        {"beat": "b", "t0": 4.0, "t1": 8.0},
    ])
    assert doc["binding"][0]["covered"] is False
    assert doc["binding"][1]["covered"] is True
    assert doc["coverage"] == 0.5


def test_consecutive_anchors_are_farther_apart_than_the_tracker_match():
    gap = VEL.stagger_px(1080, QN.W)
    assert gap / (1080 / QN.W) > QN.MATCH_PX
    a = VEL.anchor_rect(540, 800, 1.0, 0.2, 0.45, 0, 1080, 1920)
    b = VEL.anchor_rect(540, 800, 1.0, 0.2, 0.45, 1, 1080, 1920)
    assert a is not None and b is not None
    ac = ((a[0] + a[2]) / 2, (a[1] + a[3]) / 2)
    bc = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
    dist_at_detector = (np.hypot(ac[0] - bc[0], ac[1] - bc[1])) * (QN.W / 1080)
    assert dist_at_detector > QN.MATCH_PX


def test_anchor_plate_clears_the_area_floor_at_the_detector_scale():
    side = VEL.plate_side(1080, QN.W) * (QN.W / 1080)
    # A 3x3 open eats about two pixels. What remains is still a component.
    assert (side - 2) ** 2 > QN.MIN_AREA
    rect = VEL.anchor_rect(540, 800, 1.0, 0.0, 0.45, 0, 1080, 1920)
    w, h = rect[2] - rect[0], rect[3] - rect[1]
    assert max(w, h) / max(1.0, min(w, h)) <= 6.0
    assert rect[1] > 0.14 * 1920
    assert rect[3] < QN.BODY_FRAC * 1920


def _paint_episode(n_beats=4, beat_s=1.25, draw=True):
    fw, fh = 1080, 1920
    n = int(round(n_beats * beat_s * QN.FPS))
    frames = []
    for i in range(n):
        t = i / QN.FPS
        img = Image.new("RGB", (fw, fh), (32, 48, 64))
        if draw:
            bi = min(n_beats - 1, int(t / beat_s))
            t0, t1 = bi * beat_s, (bi + 1) * beat_s
            if t0 + 0.12 <= t <= t1 - 0.22:
                VEL.paint_anchor(ImageDraw.Draw(img), fw / 2, fh * 0.42, t,
                                 {"t0": t0 + 0.12, "ramp_s": 0.45, "index": bi},
                                 (255, 201, 60, 255), fw, fh)
        bgr = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)
        frames.append(cv2.resize(bgr, (QN.W, QN.H), interpolation=cv2.INTER_AREA))
    segs = [{"beat": f"s{k}", "t0": k * beat_s, "t1": (k + 1) * beat_s} for k in range(n_beats)]
    tracks = QN.track(QN.frame_events(np.stack(frames)))
    return QN.coverage(segs, tracks)


def test_pixel_gate_covers_every_sentence_that_got_an_anchor():
    blank = _paint_episode(draw=False)
    assert blank["covered"] == 0
    cov = _paint_episode(draw=True)
    assert cov["n"] == 4
    assert cov["coverage"] == 1.0
    assert all(row["covered"] for row in cov["segments"])


def test_shipped_episodes_bind_every_narration_window():
    for name in EPISODES:
        spec, _scene, narr, _plan = _full_plan(name)
        assert narr["counts"]["detector_bound"] == len(spec["beats"])
        assert all(seg.get("detector_bound") for seg in narr["segments"])
        for seg in narr["segments"]:
            if seg["detector_bound"] == "anchor":
                assert any(o["op"] == "anchor" for o in seg["ops"])
            else:
                assert any(VEL.op_registers(o) and o["op"] != "anchor" for o in seg["ops"])
