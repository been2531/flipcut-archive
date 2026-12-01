"""PR #26 structural fixes: multi-line block clamp, coastline avoidance, shadow measurement.

Every case is written with the production helpers (text_styles / label_layout / modules /
qc_motion_strip), no episode ids and no per-episode coordinates:

  * a two-line number block is clamped on its *whole* width, so the unit line cannot leave the
    frame (hormuz t=30.5: "of world LNG" lost its left "o");
  * a candidate sitting on the plate's bright coastline / border hairline is penalised, so white
    type moves off the line (hormuz t=51.8: "Tanker War" on the Iranian coast);
  * the shadow measurement excludes a neighbour glyph's stroke/shadow and skips a cluster with a
    bright boundary line in its ring, while the learned std thresholds stay at 2.5 / 4.5 px.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))

import label_layout as LL  # noqa: E402
import modules as MOD  # noqa: E402
import qc_motion_strip as QS  # noqa: E402
import style_system as SS  # noqa: E402

W, H = 1080, 1920


def _font(px=62):
    import ggt_env as GE
    return GE.load_font("inter", px)


def _tokens():
    return SS.load()


# ---------------------------------------------------------------- (1) two-line block width
def test_number_block_reserves_the_wider_unit_line():
    """The reservation box must cover the unit line, not just the figure."""
    tok = _tokens()
    smooth = MOD.LabelSmoother(tok)
    font = _font(62)
    text, sub = "20%", "of world LNG"
    tw, th = LL.text_size(text, font)
    block_w = tw + 260.0          # a unit line clearly wider than the figure
    edge = int(tok["typography"]["edge_margin_px"])
    req = {"id": "number:t:20%", "text": text, "ax": float(edge + block_w / 2.0 - 26.0), "ay": 800.0,
           "pref_dx": 0.0, "pref_dy": 0.0, "kind": "number", "font": font,
           "follow": False, "extra": {"secondary": sub, "num_kind": "percent"},
           "block_h": th + 40.0, "block_w": block_w}
    recs = smooth.place(0.0, [req], [], lines=[])
    assert recs, "the block must be placed (it fits inside the clamp budget)"
    ink = recs[0]["ink"]
    assert ink[0] >= edge, ink
    assert ink[2] <= W - edge, ink
    assert smooth.traces[-1]["in_frac"] == 1.0
    # the box really is the block width, not the figure width
    assert (ink[2] - ink[0]) >= block_w - 2


def test_narrow_reservation_would_have_clipped_it():
    """Guard for the regression: without block_w the same request leaves the frame."""
    tok = _tokens()
    smooth = MOD.LabelSmoother(tok)
    font = _font(62)
    tw, th = LL.text_size("20%", font)
    block_w = tw + 260.0
    edge = int(tok["typography"]["edge_margin_px"])
    req = {"id": "number:t:20%", "text": "20%", "ax": float(edge + block_w / 2.0 - 26.0), "ay": 800.0,
           "pref_dx": 0.0, "pref_dy": 0.0, "kind": "number", "font": font,
           "follow": False, "extra": {"secondary": "of world LNG", "num_kind": "percent"},
           "block_h": th + 40.0}
    recs = smooth.place(0.0, [req], [], lines=[])
    ink = recs[0]["ink"]
    # The clamp only saw the figure, so the box is narrower than the painted unit line and the
    # clip check (in_frac) reported a clean frame while the unit line left the frame.
    assert (ink[2] - ink[0]) < block_w - 100
    assert smooth.traces[-1]["in_frac"] == 1.0


def test_block_that_cannot_fit_is_hidden_not_clipped():
    """When the whole block cannot be brought inside the safe margins, it is withheld."""
    tok = _tokens()
    smooth = MOD.LabelSmoother(tok)
    font = _font(62)
    tw, th = LL.text_size("20%", font)
    block_w = tw + 520.0
    req = {"id": "number:t:20%", "text": "20%", "ax": 60.0, "ay": 800.0,
           "pref_dx": 0.0, "pref_dy": 0.0, "kind": "number", "font": font,
           "follow": False, "extra": {"secondary": "of world LNG", "num_kind": "percent"},
           "block_h": th + 40.0, "block_w": block_w}
    assert smooth.place(0.0, [req], [], lines=[]) == []


# ---------------------------------------------------------------- (2) boundary ink on the plate
def _plate_with_coast(y: int, w: int = W, h: int = H, bright=(248, 240, 220)):
    plate = np.zeros((h, w, 3), np.uint8)
    plate[:] = (52, 78, 96)                      # water-ish, uniform
    plate[int(h * 0.55):, :] = (84, 96, 70)      # land-ish
    plate[max(0, y - 1):y + 2, :] = bright       # the ivory hairline
    return plate


def test_boundary_ink_map_reads_the_hairline_not_the_terrain():
    plate = _plate_with_coast(900)
    ink = LL.BoundaryInkMap.from_plate(plate)
    assert ink is not None and ink.ink_px > 0
    on_line = ink.cover((200, 880, 800, 920))
    off_line = ink.cover((200, 400, 800, 440))
    assert on_line > 0.05, on_line
    assert off_line == 0.0, off_line
    # A broadly bright (beach / desert) plate is not a line.
    beach = np.full((H, W, 3), 210, np.uint8)
    calm = LL.BoundaryInkMap.from_plate(beach)
    assert calm is not None and calm.cover((0, 0, W, H)) < 0.01


def test_label_steps_off_the_boundary_ink():
    tok = _tokens()
    smooth = MOD.LabelSmoother(tok)
    font = _font(58)
    plate = _plate_with_coast(800)
    ink_map = LL.BoundaryInkMap.from_plate(plate)
    tw, th = LL.text_size("TANKER WAR", font)
    req = {"id": "number:t:1984-88", "text": "1984-88", "ax": 540.0, "ay": 800.0,
           "pref_dx": 0.0, "pref_dy": 0.0, "kind": "number", "font": font,
           "follow": False, "extra": {"secondary": "Tanker War", "num_kind": "date"},
           "block_h": th, "block_w": tw}
    recs = smooth.place(0.0, [req], [], lines=[], boundary=ink_map)
    # The collision dodge is eased at drift_px_per_frame, so let the hop finish (the camera is
    # still, so the second frame is the settled placement).
    for k in range(1, 40):
        recs = smooth.place(k * 0.1, [req], [], lines=[], boundary=ink_map)
    assert recs
    chosen = recs[0]["ink"]
    at_pref = (540 - tw // 2, 800 - th // 2, 540 + tw // 2, 800 + th // 2)
    assert ink_map.cover(chosen) <= MOD.EDGE_EPS + 1e-6, (chosen, ink_map.cover(chosen))
    assert ink_map.cover(at_pref) > ink_map.cover(chosen), (ink_map.cover(at_pref), ink_map.cover(chosen))
    # …and it stayed inside its legal drift budget from the preferred offset.
    budget = float(tok["typography"]["number_drift_max_px"])
    assert abs(recs[0]["y"] - 800.0) <= budget + 1e-6


def test_without_a_boundary_map_the_preferred_offset_is_kept():
    tok = _tokens()
    smooth = MOD.LabelSmoother(tok)
    font = _font(58)
    tw, th = LL.text_size("TANKER WAR", font)
    req = {"id": "number:t:1984-88", "text": "1984-88", "ax": 540.0, "ay": 800.0,
           "pref_dx": 0.0, "pref_dy": 0.0, "kind": "number", "font": font,
           "follow": False, "extra": {"secondary": "Tanker War", "num_kind": "date"},
           "block_h": th, "block_w": tw}
    recs = smooth.place(0.0, [req], [], lines=[])
    assert recs and abs(recs[0]["y"] - 800.0) < 1e-6 and abs(recs[0]["x"] - 540.0) < 1e-6


# ---------------------------------------------------------------- (3) shadow measurement
def _draw(bgr, text, xy, shadow_off=(2, 3), px=62, stroke_px=3, fill=(250, 250, 250)):
    from PIL import Image
    import cv2
    import render_event_test as R
    import ggt_env as GE
    pil = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
    R.draw_stroked_text(pil, xy, text, GE.load_font("inter", px), fill=fill,
                        stroke_px=stroke_px, shadow_r=5, shadow_off=shadow_off, anchor="mm")
    return cv2.cvtColor(np.asarray(pil.convert("RGB")), cv2.COLOR_RGB2BGR)


def _flat(h=H, w=W, v=(52, 78, 96)):
    return np.full((h, w, 3), v, np.uint8)


def _half(bgr):
    import cv2
    return cv2.resize(bgr, (QS.ANALYZE_W, QS.ANALYZE_H), interpolation=cv2.INTER_AREA)


def _spaced(bgr, chars, y, x0=200, step=78, **kw):
    for i, ch in enumerate(chars):
        if ch == " ":
            continue
        bgr = _draw(bgr, ch, (x0 + i * step, y), **kw)
    return bgr


def test_shadow_offset_survives_a_neighbour_stroke(monkeypatch):
    """A glyph whose ring touches its neighbour's stroke keeps its own shadow offset.

    Measured on the PR #26 hormuz clip: the leftmost label glyph read the neighbour stroke as a
    16.8 px shadow while every real shadow sat at dx 2.0-3.9 px. The trim radius is the ring
    (SHADOW_HALO_R) plus the drawn stroke (SHADOW_STROKE_R); with it switched off the same frame
    reads the neighbour's ink as this glyph's shadow.
    """
    frame = _half(_draw(_draw(_flat(), "G", (400, 760)), "U", (452, 760)))  # 26 px gap @540
    stats: dict = {}
    trimmed = QS.measure_shadow_offsets(frame, stats=stats)
    assert trimmed, "two glyphs at this spacing must still be measurable"
    assert stats["neighbour_trim"] > 0, stats
    monkeypatch.setattr(QS, "SHADOW_HALO_R", 0)
    monkeypatch.setattr(QS, "SHADOW_STROKE_R", 0)
    untrimmed = QS.measure_shadow_offsets(frame)
    monkeypatch.undo()
    assert untrimmed
    # The real shadow of this text is (2, 3) px; the neighbour must not inflate the reading.
    assert max(abs(s["dx"]) for s in trimmed) < 3.0, trimmed
    assert max(abs(s["dx"]) for s in trimmed) <= max(abs(s["dx"]) for s in untrimmed) + 1e-9


def test_shadow_cluster_on_a_bright_coastline_is_skipped():
    plate = _plate_with_coast(780)
    img = _spaced(plate, "TA", 760, x0=420, step=60)
    stats: dict = {}
    samples = QS.measure_shadow_offsets(_half(img), stats=stats)
    assert stats.get("skipped_boundary", 0) > 0, stats
    assert samples == []


def test_shadow_std_thresholds_are_unchanged_and_still_fail():
    rules = {"shadow_offset_std_px_warn": 2.5, "shadow_offset_std_px_fail": 4.5}
    tight = [{"dx": 2.0, "dy": 3.0}, {"dx": 2.4, "dy": 3.2}, {"dx": 1.8, "dy": 2.8}]
    assert QS.summarize_shadow_offsets(tight, rules)["status"] == "PASS"
    spread = [{"dx": 2.0, "dy": 3.0}, {"dx": 2.4, "dy": 3.2}, {"dx": 12.0, "dy": 3.1}]
    assert QS.summarize_shadow_offsets(spread, rules)["status"] == "FAIL"
    # the learned values themselves are not loosened anywhere in the module
    import yaml
    loaded = yaml.safe_load((PKG / "rules.yaml").read_text())["motion_strip_qc"]
    assert float(loaded["shadow_offset_std_px_fail"]) == 4.5
    assert float(loaded["shadow_offset_std_px_warn"]) == 2.5
