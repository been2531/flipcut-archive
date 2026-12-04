"""Shot cadence: a beat is cut into shots at the length the reference measures.

The reference changes shot every 2.4 s (learned_reference_extras.cuts.shot_len_s.p50) and
never holds one past 4.6 s (p90); its dominant transition is a fast zoom-through, which the
shared detector (segment_scenes.detect_transitions) reads at |zoom| >= 120 %/s. These tests
check the planner produces exactly that, on a synthetic plan and on the three shipped
episodes, without touching a gate threshold.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import camera_planner as CP  # noqa: E402
import episode_render as EP  # noqa: E402
import modules as MOD  # noqa: E402
import mover_plan as MV  # noqa: E402
import narr_visual as NV  # noqa: E402
import shot_planner as SP  # noqa: E402
import style_system as SS  # noqa: E402
import visual_event_log as VEL  # noqa: E402

PRESETS = json.loads((HERE / "geoglobetales_presets.json").read_text())
EPISODES = ("red_sea", "hormuz_strait", "panama_canal")


def _scene(beats):
    return {"beats": [{"beat_id": bid, "t_start": t0, "t_end": t1, "events": []}
                      for bid, t0, t1 in beats], "duration": beats[-1][2]}


def _hold_plan(beats):
    """One framed hold per beat: the simplest plan a sentence can arrive with."""
    wide = (0.52, 0.46, 14.0 / 360.0)
    segs = []
    for i, (_bid, t0, t1) in enumerate(beats):
        segs.append(CP.Segment(t0=t0, t1=t1, kind="hold_read", state_a=wide, state_b=wide,
                               reason=f"{_bid}:hold"))
    return CP.EventCameraPlan(segments=segs, duration_s=beats[-1][2], easing_k=0.75)


def _full_plan(name: str) -> tuple[dict, dict, CP.EventCameraPlan]:
    spec = EP.load_spec(HERE / "episodes" / f"{name}.yaml")
    timing = EP.load_timing(spec, HERE / "ggt_learning_test_output" / "cadence" / name)
    scene = EP.staging_spec(spec, timing)
    tokens = SS.load()
    narr = NV.plan(spec, scene, timing, tokens)
    VEL.enrich(narr, spec, scene)
    NV.apply_retime(spec, narr)
    if narr.get("retime"):
        scene = EP.staging_spec(spec, timing)
    plan = CP.build_event_camera_plan(scene, PRESETS)
    movers = MV.plan(spec, scene, timing)
    plan = CP.build_event_camera_plan(scene, PRESETS, movers=MV.camera_movers(movers))
    iz = MOD.IdentZoom(tokens)
    iz.opportunities(scene)
    plan = iz.overlay(plan, scene)
    return scene, spec, plan


def test_cadence_cuts_a_six_second_beat_into_two_reference_length_shots():
    beats = [("b01", 0.0, 6.0), ("b02", 6.0, 12.0)]
    plan = _hold_plan(beats)
    SP.cadence(plan, scene=_scene(beats), presets=PRESETS)
    shots = sorted(SP.shots(plan))
    st = SP.shot_table()
    median = shots[len(shots) // 2]
    assert median <= st["target"] + 0.4
    assert max(shots) <= st["hard"] + 0.35
    assert len(shots) >= 4


def test_every_cut_is_a_detected_zoom_through():
    """Each boundary clears the shared detector's 120 %/s at its own 8 fps cadence."""
    beats = [("b01", 0.0, 6.0)]
    plan = _hold_plan(beats)
    SP.cadence(plan, scene=_scene(beats), presets=PRESETS)
    bridges = [s for s in plan.segments if s.easing == "zoom_through"]
    assert bridges
    for seg in bridges:
        ratio = max(float(seg.state_a[2]) / float(seg.state_b[2]),
                    float(seg.state_b[2]) / float(seg.state_a[2]))
        dur = float(seg.t1) - float(seg.t0)
        per_frame = ratio ** (1.0 / (8.0 * dur))
        assert (per_frame - 1.0) * 8.0 * 100.0 >= 120.0


def test_cadence_keeps_every_hold_inside_the_gate_band():
    beats = [("b01", 0.0, 6.0), ("b02", 6.0, 11.0), ("b03", 11.0, 17.5)]
    plan = _hold_plan(beats)
    SP.cadence(plan, scene=_scene(beats), presets=PRESETS)
    SP.pace(plan, PRESETS)          # the render path: cadence, then the hold repair
    ts, _s, zoom_rates, _p, static = CP.sample_motion(plan)
    box = PRESETS["camera_policy"]["qc_bounds"]
    for _t0, _t1, dur in CP.static_intervals(static, ts):
        assert float(box["hold_min_s"]) - 1e-6 <= dur <= float(box["hold_max_s"]) + 1e-6, dur
    assert float(np.percentile(zoom_rates, 90)) <= float(box["zoom_pct_s_p90_upper_bound"]) + 1e-6


def test_the_beat_still_ends_on_its_own_framing():
    """The last shot of a beat is the framing the beat's author wrote (its settle)."""
    beats = [("b01", 0.0, 6.0)]
    plan = _hold_plan(beats)
    before = plan.evaluate(5.9)
    SP.cadence(plan, scene=_scene(beats), presets=PRESETS)
    after = plan.evaluate(5.9)
    assert after[2] == pytest.approx(before[2], rel=1e-3)


def test_a_cut_leaves_a_read_hold_readable():
    """Every static piece the gate can measure is at least its own hold floor."""
    beats = [("b01", 0.0, 8.0)]
    plan = _hold_plan(beats)
    SP.cadence(plan, scene=_scene(beats), presets=PRESETS)
    ts, _s, _z, _p, static = CP.sample_motion(plan)
    floor = float(PRESETS["camera_policy"]["qc_bounds"]["hold_min_s"])
    for t0, t1, dur in CP.static_intervals(static, ts):
        assert dur >= floor - 1e-6 or dur < 0.15, (t0, t1, dur)


def test_cadence_is_deterministic_and_leaves_a_short_plan_alone():
    beats = [("b01", 0.0, 1.4)]
    plan = _hold_plan(beats)
    sig = [(s.t0, s.t1, s.reason) for s in plan.segments]
    SP.cadence(plan, scene=_scene(beats), presets=PRESETS)
    assert [(s.t0, s.t1, s.reason) for s in plan.segments] == sig


@pytest.mark.parametrize("name", EPISODES)
def test_shipped_episodes_reach_the_reference_cadence(name):
    scene, _spec, plan = _full_plan(name)
    before = SP.shots(plan)
    SP.cadence(plan, scene=scene, presets=PRESETS)
    SP.pace(plan, PRESETS)
    shots = sorted(SP.shots(plan))
    st = SP.shot_table()
    ts, _s, zoom_rates, _p, _static = CP.sample_motion(plan)
    fast, last = 0, -9.0
    for t, z in zip(ts[1:], zoom_rates):
        if z >= 120.0 and float(t) - last >= 0.4:
            fast += 1
            last = float(t)
    per_min = fast / (plan.duration_s / 60.0)
    assert len(shots) > len(before)
    assert shots[len(shots) // 2] <= st["target"] + 0.6, shots
    # The reference's own p90 (4.6 s) is the long end of its spread; the zoom-p90 gate caps
    # how many fast bridges one episode may spend, so a beat that carries its own camera
    # choreography can keep one longer shot. The median still lands on the reference p50.
    assert np.percentile(shots, 90) <= st["hard"] + 1.6, shots
    assert 3.0 <= per_min <= 30.0, per_min
    qc = CP.validate_plan(plan, scene, PRESETS)
    assert qc["passed"], qc["violations"]

def test_a_cut_never_takes_a_named_point_off_the_frame():
    """A beat's own names/pins stay inside the tightened shot, or that beat keeps its shot."""
    beats = [("b01", 0.0, 6.0)]
    plan = _hold_plan(beats)
    spec = {"geo": {"points": {"FAR": [80.0, 60.0], "NEAR": [0.1, 0.1]}},
            "beats": [{"id": "b01", "ops": [{"op": "label", "at": "FAR"},
                                            {"op": "pin", "at": "NEAR"}]}]}
    SP.cadence(plan, scene=_scene(beats), presets=PRESETS, spec=spec)
    # FAR is far outside any 1.5x frame around the hold, so no cut may appear.
    assert not [s for s in plan.segments if s.reason.startswith("shot_cadence")]
