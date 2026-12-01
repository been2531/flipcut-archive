#!/usr/bin/env python3
"""The two numbers `702ce60c` left ambiguous must stay separated and documented.

  1. lane margin ``0.5 × hull_px`` - a DERIVED (geometry) value, not a corpus measurement, and
     the cut re-seat licence that goes with it;
  2. ``ink_match_tol_px`` = 3.0 px = the GATE tolerance, while the measured p95 (0.5 px) is a
     result, not a threshold.

The doc `flipcut/research/pr25_p0_implementation_2026-11-30.md` is the human record; these
tests keep the code, the table and the doc saying the same thing.
"""
from __future__ import annotations

import json
from pathlib import Path

import episode_render as ER

PKG = Path(__file__).resolve().parents[1]
DOC = PKG.parents[1] / "research" / "pr25_p0_implementation_2026-11-30.md"


class _Ctx:
    """Kept for readability of the stub below: a renderer with no water grid."""

    water_grid = None


def _lane(margin_hull_px: float, xs: list[float]) -> tuple[float, float]:
    """First/last route index in shot, for a synthetic route at the given screen x values."""
    pts = list(xs)

    def scr(p):
        return (pts[int(p[0])], 600.0)

    dense = [(float(i), 0.0) for i in range(len(pts))]
    stub = type("S", (), {"water_grid": None})()
    return ER.EpisodeRenderer._lane_bounds(stub, {"scr": scr}, dense, len(dense),
                                           "ocean_liner", hull_px=margin_hull_px)


def test_lane_margin_is_half_the_hull_length():
    # 1080 wide: a 96 px hull keeps a 48 px margin, a 240 px hull a 120 px one.
    assert _lane(96.0, [40.0, 200.0, 900.0]) == (1.0, 2.0)    # 40 < 48 -> out of shot
    assert _lane(240.0, [80.0, 140.0, 900.0]) == (1.0, 2.0)   # 80 < 120 -> out of shot
    # a narrower margin admits the same point the wide one rejects (the old m=140 ignored the hull)
    assert _lane(96.0, [60.0, 900.0]) == (0.0, 1.0)
    assert _lane(240.0, [60.0, 900.0]) == (1.0, 1.0)


def test_ink_match_tolerance_is_the_table_value_and_the_code_default():
    tab = json.loads((PKG / "learned_text_styles.json").read_text())
    assert tab["contrast_safe"]["ink_match_tol_px"] == 3.0
    src = (PKG / "qc_bot_requests.py").read_text()
    assert 'safe.get("ink_match_tol_px") or 3.0' in src


def test_doc_records_both_bases():
    text = DOC.read_text()
    # 1. the lane margin and the re-seat licence, with their provenance
    assert "0.5 × hull_px" in text
    assert "derived" in text and "unmeasured" in text
    assert "컷 재좌석" in text and "in_cut" in text
    # 2. the tolerance vs the measurement, in the same document
    assert "게이트 허용치" in text and "3.0" in text
    assert "측정 p95 0.5" in text


def test_code_comments_name_the_provenance():
    src = (PKG / "episode_render.py").read_text()
    assert "Provenance: derived, not measured." in src
    assert "0.5 * max(1.0, float(hull_px))" in src
    assert "pr25_p0_implementation_2026-11-30" in src
