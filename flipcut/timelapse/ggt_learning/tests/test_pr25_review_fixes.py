"""PR #25 review implementation (2026-11-29): arrows, rhythm, ink overlap, edge-smear guard.

Every test here checks a *structural* rule, not one episode's numbers: the same code runs for
any new spec (`make episode SPEC=...`).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))

import qc_bot_requests as BQ  # noqa: E402
import qc_motion_strip as MS  # noqa: E402
import style_system as SS  # noqa: E402


# ---------------------------------------------------------------- §1 arrows
def test_arrow_rule_is_in_the_learned_table():
    vis = SS.load()["asset_placement"]["visibility"]
    flow = vis["flow"]
    assert flow["block_object_following"] is True
    assert "route_line_drawn" in flow["suppress_when"]
    assert "single_hull_follow" in flow["suppress_when"]
    arrow = flow["heading_arrow"]
    assert arrow["anchor"] == "map", "the arrow is a map annotation, never a hull tail"
    for key in ("draw_on_s", "event_len_s", "events_per_min", "arrow_time_frac_max"):
        assert key in arrow, key
    # the reference-side follow ratio is not measured here, and must not be invented
    assert flow["follow_ratio_ref"]["status"] == "unmeasured"
    assert flow["follow_ratio_ref"]["value"] is None


def test_arrow_is_suppressed_on_a_route_line_beat():
    r = _stub_renderer()
    ctx = {"beat": {"id": "b1", "ops": [{"op": "route", "route": "asia", "ship": "ship_a"}]}}
    assert r._flow_suppressed(ctx) is True


def test_arrow_is_suppressed_when_one_hull_is_tracked():
    r = _stub_renderer()
    ctx = {"beat": {"id": "b2", "ops": [{"op": "route", "ship": "ship_a"}]}}
    assert r._flow_suppressed(ctx) is True


def test_arrow_stays_available_without_a_route_or_a_tracked_hull():
    """Request §5: not 'off everywhere'. A formation/front annotation keeps the mechanism."""
    r = _stub_renderer()
    ctx = {"beat": {"id": "b3", "ops": [{"op": "unit", "asset": "fighter"}]}}
    assert r._flow_suppressed(ctx) is False


def test_follow_gate_fails_only_on_a_definitional_follow():
    """An arrow that moves with its hull (both axes <= 2 px over the run) is attached: FAIL."""
    r = _stub_renderer()
    heads = [_rec(t, ax=100 + 30 * i, ay=500, hx=80 + 30 * i, hy=560, ev=0) for i, t in enumerate((1.0, 1.2))]
    qc = BQ.BotRequestQC(r)
    qc._arrow_follow({"flow": {"block_object_following": True}}, heads)
    assert qc.res["G-ARROW-FOLLOW"]["status"] == "FAIL"

    r2 = _stub_renderer()
    heads2 = [_rec(t, ax=100 + 10 * i, ay=500, hx=80 + 30 * i, hy=560, ev=1) for i, t in enumerate((1.0, 1.2))]
    qc2 = BQ.BotRequestQC(r2)
    qc2._arrow_follow({"flow": {"block_object_following": True}}, heads2)
    assert qc2.res["G-ARROW-FOLLOW"]["status"] == "PASS"
    runs = qc2._heading_runs(heads2)
    assert runs and runs[0]["anchor"] == "map"


# ---------------------------------------------------------------- §3.1 ink overlap
def test_number_ink_overlap_still_fails():
    """The gate judges glyph ink, so a real overlap cannot hide behind an alpha-0 frame."""
    r = _stub_renderer()
    r.stage.labels.traces = [
        {"t": 1.0, "id": "number:x", "text": "14,000", "kind": "count", "alpha": 0.0,
         "bbox": [100, 100, 300, 180], "ink": [110, 110, 290, 170]},
        {"t": 1.0, "id": "geo:ATLANTIC", "text": "ATLANTIC", "kind": "place", "alpha": 1.0,
         "bbox": [120, 150, 380, 210], "ink": [125, 155, 375, 205]},
    ]
    r.text.records = [{"text": "14,000", "kind": "count", "bbox": [100, 100, 300, 180],
                       "t": 1.0, "alpha": 0.0},
                      {"text": "ATLANTIC", "kind": "place", "bbox": [120, 110, 380, 170],
                       "t": 1.0, "alpha": 1.0}]
    qc = BQ.BotRequestQC(r)
    qc._text()
    assert qc.res["G-NUM-NOOVERLAP"]["status"] == "FAIL"
    assert qc.res["G-NUM-NOOVERLAP"]["metrics"]["box"] == "ink"


def test_reserved_box_touch_is_not_an_ink_overlap():
    """Panama t=30.4: reserve boxes touched by 4 px while the glyphs were 7 px apart."""
    r = _stub_renderer()
    r.stage.labels.traces = [
        {"t": 1.0, "id": "number:x", "text": "14,000", "kind": "count", "alpha": 0.0,
         "bbox": [100, 100, 300, 180], "ink": [110, 172, 290, 250]},
        {"t": 1.0, "id": "geo:ATLANTIC", "text": "ATLANTIC", "kind": "place", "alpha": 1.0,
         "bbox": [120, 110, 380, 170], "ink": [125, 115, 375, 165]},
    ]
    r.text.records = [{"text": "14,000", "kind": "count", "bbox": [100, 100, 300, 180],
                       "t": 1.0, "alpha": 0.0},
                      {"text": "ATLANTIC", "kind": "place", "bbox": [120, 110, 380, 170],
                       "t": 1.0, "alpha": 1.0}]
    qc = BQ.BotRequestQC(r)
    qc._text()
    assert qc.res["G-NUM-NOOVERLAP"]["status"] == "PASS"


# ---------------------------------------------------------------- §3.2 edge smear
def _strip_frame(replicate: int = 0, luma: float = 90.0) -> np.ndarray:
    """A 1080x1920 BGR frame with map-like texture and an optional replicated bottom edge."""
    rng = np.random.default_rng(7)
    # map-like detail: coarse shading plus a fine pattern, so a row has horizontal structure
    coarse = cv2.GaussianBlur(rng.normal(luma, 26.0, size=(1920, 1080, 3)).astype(np.float32), (0, 0), 7)
    fine = rng.normal(0.0, 12.0, size=(1920, 1080, 3)).astype(np.float32)
    tex = (coarse + fine).clip(0, 255).astype(np.uint8)
    if replicate:
        tex[1920 - replicate:, :] = tex[1920 - replicate - 1, :]
    return tex


def test_edge_smear_walks_a_real_replicated_edge():
    frame = _strip_frame(replicate=30)
    m = MS.measure_edge_smear(frame)
    assert m["max_smear_1080_px"] >= 20.0, m
    assert "bottom" not in m["skipped_edges"]


def test_edge_smear_skips_a_faded_edge():
    """The hormuz t=60.8 defect: no light left on the edge, so no streak can be counted."""
    faded = (np.asarray(_strip_frame(), np.float32) * 0.12).astype(np.uint8)
    m = MS.measure_edge_smear(faded)
    assert m["max_smear_1080_px"] == 0.0
    assert set(m["skipped_edges"]) >= {"left", "right", "top", "bottom"}


def test_motion_strip_fade_floor_is_relative_to_the_clip():
    src = (PKG / "qc_motion_strip.py").read_text()
    assert "edge_min_luma = max(8.0, 0.4 * _med)" in src


# ---------------------------------------------------------------- §2 rhythm
def test_rhythm_table_has_warn_only_bands():
    t = json.loads((PKG / "learned_rhythm.json").read_text())
    assert t["qc"]["status"] == "warn_only"
    for key in ("transitions_per_min_min", "beat_shot_median_s_max", "zoom_pct_s_p90_min",
                "pan_H_s_p90_min", "static_frac_max", "static_run_p90_s_max"):
        assert t["qc"][key]["value"] is not None, key
    assert t["transition_rule"]["kinds"] == ["zoom_through", "cut", "glide"]


def test_rhythm_checks_never_fail():
    t = json.loads((PKG / "learned_rhythm.json").read_text())
    slow = {"dur_s": 90.0, "transitions_per_min": 1.0, "beat_shot_median_s": 12.0,
            "zoom_pct_s_p90": 10.0, "pan_H_s_p90": 0.01, "static_frac": 0.9,
            "static_run_p90_s": 9.0, "zoom_through_share": 0.0}
    out = MS.rhythm_checks(slow, t)
    assert out and {c["status"] for c in out} == {"WARN"}
    fast = {**slow, "transitions_per_min": 20.0, "beat_shot_median_s": 2.0, "zoom_pct_s_p90": 120.0,
            "pan_H_s_p90": 0.9, "static_frac": 0.1, "static_run_p90_s": 0.5,
            "zoom_through_share": 0.9}
    assert {c["status"] for c in MS.rhythm_checks(fast, t)} == {"PASS"}


# ---------------------------------------------------------------- helpers
class _Text:
    look = "satellite"

    def __init__(self):
        self.records = []
        self.t = json.loads((PKG / "learned_text_styles.json").read_text())


class _Labels:
    traces: list = []


class _Stage:
    def __init__(self):
        self.labels = _Labels()
        self.motion_traces = []


class _Renderer:
    duration = 60.0
    spec = {"beats": []}

    def __init__(self):
        self.heading_records = []
        self.asset = type("A", (), {"records": []})()
        self.text = _Text()
        self.stage = _Stage()
        self.timing = {"beat_starts": [], "beat_ends": []}


def _stub_renderer():
    from episode_render import EpisodeRenderer
    r = _Renderer()
    r._flow_suppressed = EpisodeRenderer._flow_suppressed.__get__(r)
    r.asset_placement_flow = None
    r.asset.flow = lambda: SS.load()["asset_placement"]["visibility"]["flow"]
    return r


def _rec(t, ax, ay, hx, hy, ev=0):
    return {"t": t, "width_px": 10.6, "len_px": 120.0, "hull_px": 100.0, "asset": "ship_a",
            "kind": "vessel", "ax": ax, "ay": ay, "hx": hx, "hy": hy, "anchor": "map", "event": ev}
