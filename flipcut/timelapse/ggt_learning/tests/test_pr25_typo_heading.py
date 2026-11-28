"""PR #25 residual fixes: route/typography knockout, flow-arrow clearance, heading vs path.

Generic helpers only — no episode names or topic-specific coordinates in the
production modules. Thresholds stay at the learned-table values.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))

import asset_placement as AP  # noqa: E402
import label_layout as LL  # noqa: E402
import qc_bot_requests as BQ  # noqa: E402


# ---------------------------------------------------------------- (a) route under typography

def test_gap_polyline_splits_a_line_through_a_label_box():
    # A wide water-body label sitting on a horizontal route (the Hormuz t=29
    # geometry, written as a generic box-vs-line case).
    box = (12, 644, 468, 708)
    route = [(0, 676), (800, 676)]
    pieces = LL.gap_polyline(route, [box], pad=10.0)
    assert pieces, "the route should survive on either side of the label"
    # Nothing painted inside the padded box.
    pad_box = LL.expand_box(box, 10.0)
    for piece in pieces:
        for i in range(len(piece) - 1):
            ax, ay = piece[i]
            bx, by = piece[i + 1]
            # Midpoint of every remaining segment is outside the padded box.
            mx, my = (ax + bx) * 0.5, (ay + by) * 0.5
            inside = pad_box[0] < mx < pad_box[2] and pad_box[1] < my < pad_box[3]
            assert not inside, (piece, mx, my)
    # The two remaining stubs still cover the approach and the departure.
    xs = [p[0] for piece in pieces for p in piece]
    assert min(xs) <= 12
    assert max(xs) >= 468


def test_gapped_line_cover_drops_below_the_occ_gate():
    """line_cover_frac after knockout is under the existing G-LBL-OCC 0.08 threshold.

    The threshold itself is not changed; the stroke under the ink is removed.
    """
    box = (12, 644, 468, 708)
    entry = {"pts": [(0, 676), (800, 676)], "w": 11.0, "duty": 1.0, "gap": True}
    before = LL.line_cover_frac(box, [entry], 10.0)
    assert before >= 0.08, before
    gapped = LL.gap_line_entries([entry], [box], pad=10.0)
    after = LL.line_cover_frac(box, gapped, 10.0)
    assert after < 0.08, after
    # And ideally ~0 once the halo has eaten the stroke under the ink.
    assert after < 1e-6, after


def test_gap_polyline_is_a_no_op_when_the_route_misses_the_box():
    box = (100, 100, 200, 140)
    route = [(0, 400), (800, 400)]
    pieces = LL.gap_polyline(route, [box], pad=10.0)
    assert len(pieces) == 1
    assert pieces[0][0] == (0.0, 400.0)
    assert pieces[0][-1] == (800.0, 400.0)


# ---------------------------------------------------------------- (b) gold arrows vs labels

def test_arrow_overlapping_a_label_is_hidden_when_it_cannot_clear():
    # Shaft runs through the middle of a wide label; shortening stays inside it.
    mark = {"x": 100.0, "y": 780.0, "angle_deg": 0.0, "length": 200.0, "width": 10.6}
    label = (80, 760, 400, 820)
    out = LL.resolve_heading_arrow(mark, [label], clear_px=10.0, abs_min=40.0)
    assert out is None


def test_arrow_near_a_label_is_shortened_or_shifted_to_clear():
    # Shaft ends just above a label (a few px of gap, less than line_obstacle_px).
    # Shortening the tail retracts it off the letter caps, or a lateral shift
    # lifts it past the clearance, or it is hidden — never left at the near-miss.
    mark = {"x": 260.0, "y": 745.0, "angle_deg": 0.0, "length": 250.0, "width": 10.6}
    label = (259, 750, 773, 816)
    out = LL.resolve_heading_arrow(mark, [label], clear_px=10.0, abs_min=40.0)
    # Original is a 5 px near-miss: must not be returned unchanged.
    if out is None:
        return
    assert out["length"] <= mark["length"] + 1e-6
    changed = (abs(out["length"] - mark["length"]) > 0.5
               or abs(out["x"] - mark["x"]) > 0.5
               or abs(out["y"] - mark["y"]) > 0.5)
    assert changed
    x0, y0, L = out["x"], out["y"], out["length"]
    x1 = x0 + math.cos(math.radians(out["angle_deg"])) * L
    y1 = y0 + math.sin(math.radians(out["angle_deg"])) * L
    assert LL.arrow_clears_boxes(x0, y0, x1, y1, out["width"], [label], 10.0)
    assert out["length"] >= 40.0 - 1e-6


def test_arrow_far_from_labels_is_unchanged():
    mark = {"x": 200.0, "y": 400.0, "angle_deg": 0.0, "length": 180.0, "width": 10.6}
    label = (200, 900, 600, 960)
    out = LL.resolve_heading_arrow(mark, [label], clear_px=10.0, abs_min=40.0)
    assert out is not None
    assert out["length"] == pytest.approx(180.0)
    assert out["x"] == pytest.approx(200.0)
    assert out["y"] == pytest.approx(400.0)


def test_shortened_arrow_never_goes_below_the_learned_floor():
    # A shaft that only needs a modest trim stays at or above abs_min.
    mark = {"x": 100.0, "y": 700.0, "angle_deg": 0.0, "length": 120.0, "width": 10.6}
    # Label covers the last ~30 px of the tail-end? Head is at x=220, tail at 100.
    # Put a box over the tail (x=90-130) so shortening the tail (moving x toward the
    # head, reducing L) clears it while staying well above 40.
    label = (80, 690, 130, 730)
    out = LL.resolve_heading_arrow(mark, [label], clear_px=10.0, abs_min=40.0)
    assert out is not None
    assert out["length"] >= 40.0 - 1e-6
    assert out["length"] < 120.0


# ---------------------------------------------------------------- (c) drawn nose vs path tangent

def test_drawn_nose_matches_path_when_rotation_is_correct():
    native = 0.0
    motion = 90.0  # screen +Y (down)
    pil = AP.pil_rotate_paste_ship(motion, native)
    # PIL rotate -90: +X nose points +Y down.
    assert AP.drawn_nose_deg(native, pil) == pytest.approx(90.0)
    assert AP.heading_error_from_draw(native, pil, motion) == pytest.approx(0.0)
    # Same for a left-facing sprite (native 180) under both blit conventions.
    for rot in (AP.pil_rotate_paste_ship(motion, 180.0), AP.pil_rotate_tu95(motion, 180.0)):
        assert AP.heading_error_from_draw(180.0, rot, motion) == pytest.approx(0.0)


def test_wrong_rotation_is_a_large_directed_error():
    native, motion = 0.0, 90.0
    # Forgotten rotation (identity) leaves the nose at +X, 90° off the path.
    assert AP.heading_error_from_draw(native, 0.0, motion) == pytest.approx(90.0)
    # A backward hull is 180°, not folded to 0 (unlike axis_error_deg).
    assert AP.heading_error_deg(0.0, 180.0) == pytest.approx(180.0)
    assert AP.axis_error_deg(0.0, 180.0) == pytest.approx(0.0)


def test_path_tangent_from_motion_samples():
    assert AP.path_tangent_deg(100, 100, 200, 100) == pytest.approx(0.0)
    assert AP.path_tangent_deg(100, 100, 100, 200) == pytest.approx(90.0)
    assert AP.path_tangent_deg(100, 100, 100.2, 100.2, min_px=1.0) is None


class _HeadRenderer:
    def __init__(self, records):
        self.asset = AP.AssetPlacement()
        self.asset.records = records
        self.duration = 10.0


def test_heading_gate_uses_the_table_p90_and_does_not_loosen():
    ap = AP.AssetPlacement()
    lim = float((ap.t.get("heading") or {}).get("max_error_deg"))
    # The gate must report the table value; it must not be hardcoded in qc.
    recs = [{"id": "s", "type": "container_ship", "t": 0.1 * i,
             "nose_error_deg": lim - 0.5, "px": 120.0} for i in range(12)]
    q = BQ.BotRequestQC(_HeadRenderer(recs))
    q._asset()
    g = q.res["G-ASSET-HEADING"]
    assert g["metrics"]["limit"] == pytest.approx(lim)
    assert g["status"] == "PASS"
    recs_bad = [{**r, "nose_error_deg": lim + 1.0} for r in recs]
    q2 = BQ.BotRequestQC(_HeadRenderer(recs_bad))
    q2._asset()
    assert q2.res["G-ASSET-HEADING"]["status"] == "FAIL"
    assert q2.res["G-ASSET-HEADING"]["metrics"]["limit"] == pytest.approx(lim)
    src = Path(BQ.__file__).read_text()
    assert 'tbl.get("heading")' in src or "tbl.get('heading')" in src
    assert "max_error_deg" in src


def test_revise_line_occ_never_raises_and_clears_line_cover():
    """Knockout may lower occ; it must not raise a place() value mid-hop."""
    import modules as MOD
    tokens = {
        "typography": {
            "appear_fade_s": 0.2, "exit_fade_s": 0.2, "min_dwell_s": 0.8,
            "flicker_gap_s": 0.3, "anchor_drift_max_px": 60, "drift_px_per_frame": 8,
            "clamp_max_px": 60, "edge_margin_px": 12, "line_obstacle_px": 10, "caption_clear_px": 8.0,
            "settle_pan_h_s": 0.35,
        },
        "motion": {"easing_k": 2.0},
    }
    # LabelSmoother reads caption band from typography optional keys via style-less defaults.
    # Provide the keys it actually reads in __init__.
    sm = MOD.LabelSmoother(tokens)
    sm._t_now = 29.2
    box = (12, 644, 468, 708)
    sm.traces.append({
        "t": 29.2, "id": "geo:SEA", "text": "SEA", "kind": "water_body",
        "ink": list(box), "occ": 0.2729, "asset_occ": 0.0, "alpha": 1.0,
    })
    # A second label whose place() occ is already low, but a mid-hop asset_occ is high.
    sm.traces.append({
        "t": 29.2, "id": "geo:CANAL", "text": "CANAL", "kind": "place",
        "ink": [678, 976, 1063, 1028], "occ": 0.031, "asset_occ": 0.1172, "alpha": 1.0,
    })
    route = {"pts": [(0, 676), (800, 676)], "w": 11.0, "duty": 1.0, "gap": True}
    gapped = LL.gap_line_entries([route], [box], pad=10.0)
    sm.revise_line_occ(gapped)
    sea = sm.traces[0]
    canal = sm.traces[1]
    assert sea["occ"] < 0.08, sea["occ"]
    assert sea["occ"] <= 0.2729
    assert canal["occ"] == pytest.approx(0.031)
    assert canal["occ"] < 0.08


def test_arrow_hidden_when_clearance_needs_below_flow_band():
    """Do not emit a 40 px stub behind a 108 px hull (G-ASSET-FLOW 0.7*hull floor)."""
    mark = {"x": 100.0, "y": 780.0, "angle_deg": 0.0, "length": 172.8, "width": 10.6, "hull_px": 108.0}
    # Label covers most of the shaft; only a very short tail would clear.
    label = (80, 760, 400, 820)
    band_min = 0.7 * 108.0
    out = LL.resolve_heading_arrow(mark, [label], clear_px=10.0, abs_min=band_min)
    assert out is None


def test_paste_ship_heading_error_is_zero_against_commanded_path():
    """Drawn nose follows the current-frame path heading for any table native."""
    for native in (0.0, 90.0, 163.9, 171.3, 178.6, 180.0):
        for motion in (0.0, 37.0, 90.0, -90.0, 180.0):
            pil = AP.pil_rotate_paste_ship(motion, native)
            err = AP.heading_error_from_draw(native, pil, motion)
            assert err == pytest.approx(0.0, abs=1e-6), (native, motion, err)


def test_suppress_occluded_after_knockout():
    """Route-only coverage is cleared by the gap; a hull still in the ink is withheld."""
    import modules as MOD
    import qc_labels_region as LQ
    tokens = {
        "typography": {
            "appear_fade_s": 0.2, "exit_fade_s": 0.2, "min_dwell_s": 0.8,
            "flicker_gap_s": 0.3, "anchor_drift_max_px": 60, "drift_px_per_frame": 8,
            "clamp_max_px": 60, "edge_margin_px": 12, "line_obstacle_px": 10,
            "caption_clear_px": 8.0, "settle_pan_h_s": 0.35,
        },
        "motion": {"easing_k": 2.0},
    }
    sm = MOD.LabelSmoother(tokens)
    sm._t_now = 29.2
    box = (12, 644, 468, 708)
    # Route-only: place() occ is the line cover; box_occ is 0.
    sm.traces.append({
        "t": 29.2, "id": "geo:SEA", "text": "SEA", "kind": "water_body",
        "ink": list(box), "occ": 0.2729, "asset_occ": 0.0, "alpha": 1.0,
    })
    # Hull still covers the ink after the route is gapped.
    sm.traces.append({
        "t": 29.2, "id": "geo:SEA2", "text": "SEA2", "kind": "water_body",
        "ink": list(box), "occ": 0.2729, "asset_occ": 0.2729, "alpha": 1.0,
    })
    route = {"pts": [(0, 676), (800, 676)], "w": 11.0, "duty": 1.0, "gap": True}
    gapped = LL.gap_line_entries([route], [box], pad=10.0)
    sm.revise_line_occ(gapped)
    assert sm.traces[0]["occ"] < LQ.OCC_OVERLAP_LIMIT
    assert sm.traces[1]["occ"] >= LQ.OCC_OVERLAP_LIMIT
    recs = [{"id": "geo:SEA", "alpha": 1.0}, {"id": "geo:SEA2", "alpha": 1.0}]
    recs = sm.suppress_occluded(recs, LQ.OCC_OVERLAP_LIMIT)
    assert recs[0]["alpha"] == 1.0
    assert recs[1]["alpha"] == 0.0
    assert sm.traces[0]["alpha"] == 1.0
    assert sm.traces[1]["alpha"] == 0.0
    # The gate threshold itself is unchanged.
    assert LQ.OCC_OVERLAP_LIMIT == 0.08
    assert LQ.OCC_FRAME_FRAC_LIMIT == 0.01


def test_episode_render_uses_occ_limit_alias():
    """The frame loop must use the existing qc_labels_region import alias (QLR)."""
    import episode_render as ER
    src = Path(ER.__file__).read_text()
    assert "QLR.OCC_OVERLAP_LIMIT" in src
    assert "LQ.OCC_OVERLAP_LIMIT" not in src


def test_flow_floor_survives_one_decimal_rounding():
    """A shaft shortened to the hull floor must still pass G-ASSET-FLOW once the record
    rounds len_px and hull_px to 0.1 (hormuz t=21.6: 82.8 vs 0.7*118.3 = 82.81)."""
    import episode_render as ER
    cls = next(v for v in vars(ER).values() if isinstance(v, type) and hasattr(v, "_flow_marks_to_draw"))
    for hull in (118.28, 118.3, 104.04, 133.37, 97.55):
        mark = {"x": 100.0, "y": 900.0, "angle_deg": 0.0, "length": hull * 1.6,
                "width": 10.6, "hull_px": round(hull, 1)}
        # A label sits so that only the shortest legal shaft clears it.
        head = 100.0 + hull * 1.6
        edge = head - 0.7 * round(hull, 1) - 16.0
        for covered in ((edge - 40, 880, edge, 920),):
            out = cls._flow_marks_to_draw(None, [mark], [covered], clear_px=10.0, abs_min=40.0)
            assert out, (hull, covered)  # the floor-length shaft clears, it is not hidden
            for m in out:
                assert round(float(m["length"]), 1) >= 0.7 * round(hull, 1) - 1e-9, (hull, m["length"])
