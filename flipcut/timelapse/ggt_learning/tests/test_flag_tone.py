#!/usr/bin/env python3
"""Flag branch rule + documentary tone parts (ggt_flag_rules / ggt_docu_tone)."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

import ggt_docu_tone as DTL
import ggt_flag_rules as FRG


def _square(x0, y0, x1, y1):
    return [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]


def test_rule_document_is_committed_and_consistent():
    r = FRG.rule()
    area_min, side_min = FRG.thresholds()
    assert area_min == r["thresholds"]["area_min_px2"] == 60000
    assert side_min == r["thresholds"]["min_side_px"] == 150
    # Three tiers (user, 2026-12-01): a country's flag, a micro/remote badge, and a hatch for a
    # state of the ground - never two of them on one polygon.
    assert set(r["modes"]) == {"territory_flag_fill", "floating_flag_card", "hatch_fill"}
    # The episode-level floor that pins one form per country is its own, looser number.
    assert FRG.episode_thresholds() == (30000.0, 150.0)
    # The hatch is the measured GGT occupation hatch, not a cream-striped country fill.
    h = r["hatch"]
    assert h["angle_deg"] == 45 and h["spacing_px"] == 7
    assert h["rgba"][:3] == [226, 74, 60]
    assert "learned_grammar.json" in h["source"]


def test_decide_order_remote_then_area_then_side():
    # The size rule decides BETWEEN flag forms inside a playlist that uses flags; the genre
    # gate (test_flag_genre.py) decides whether this playlist uses them at all.
    FLAGS = "historical_war"
    assert FRG.decide({"area_px2": 900000, "min_side_px": 900}, remote=True,
                      playlist=FLAGS)["mode"] == "floating_flag_card"
    assert FRG.decide({"area_px2": 900000, "min_side_px": 900}, remote=True,
                      playlist=FLAGS)["reason"] == "remote_power_out_of_view"
    d = FRG.decide({"area_px2": 38007, "min_side_px": 239}, playlist=FLAGS)
    assert d["mode"] == "floating_flag_card" and d["reason"] == "micro_territory_area"
    d = FRG.decide({"area_px2": 90000, "min_side_px": 120}, playlist=FLAGS)
    assert d["mode"] == "floating_flag_card" and d["reason"] == "micro_territory_side"
    d = FRG.decide({"area_px2": 311836, "min_side_px": 584}, playlist=FLAGS)
    assert d["mode"] == "territory_flag_fill" and d["reason"] == "visible_territory"


def test_measure_counts_pixels_and_box():
    m = FRG.measure(_square(100, 200, 400, 500))
    assert abs(m["area_px2"] - 300 * 300) <= 700   # cv2.fillPoly includes the edge row/col
    assert m["bbox_px"] == [301, 301]
    assert m["min_side_px"] == 301
    assert FRG.measure([])["area_px2"] == 0


def test_territory_flag_fill_paints_inside_only():
    frame = np.full((600, 600, 3), 60, np.uint8)
    out, rec = FRG.territory_flag_fill(frame, _square(100, 100, 400, 400), "YE", alpha=0.6)
    assert rec["drawn"] is True and rec["code"] == "YE"
    inside = out[250, 250]
    outside = out[520, 520]
    assert not np.array_equal(inside, frame[250, 250]), "the territory must change"
    assert np.array_equal(outside, frame[520, 520]), "nothing may be painted outside the polygon"
    # a country smaller than one pixel still returns a measurement, never a crash
    tiny, rec2 = FRG.territory_flag_fill(frame, [], "YE")
    assert rec2["drawn"] is False


def test_territory_flag_fill_keeps_relief():
    """The plate's own luma detail must survive inside the cloth (the hillshade reads through)."""
    frame = np.full((600, 600, 3), 90, np.uint8)
    frame[150:350, 150:350] = 200          # a bright hill inside the territory
    out, _ = FRG.territory_flag_fill(frame, _square(100, 100, 400, 400), "YE", alpha=0.6, relief=0.85)
    assert out[250, 250].mean() > out[120, 120].mean() + 10


def test_flag_texture_and_unknown_code():
    assert FRG.flag_texture("YE") is not None
    assert FRG.flag_texture("ZZ") is None
    ov = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    glow = Image.new("RGBA", (400, 400), (0, 0, 0, 0))
    assert FRG.micro_flag_pin(ov, glow, 200, 200, "ZZ")["drawn"] is False


def test_micro_flag_pin_badge_carries_a_dark_name_plate():
    """GGT grammar: a flat rectangular flag immediately above a dark name plate.

    Replaces the old assertion that the name sat to the right of a 3D card - the corpus has no
    planted 3D flag tack (ggt_flag_callout_visual.json planted_3d_or_plate_flags_observed).
    """
    ov = Image.new("RGBA", (600, 400), (0, 0, 0, 0))
    glow = Image.new("RGBA", (600, 400), (0, 0, 0, 0))
    rec = FRG.micro_flag_pin(ov, glow, 200, 300, "DJ", w=84, dx=0, dy=-90, label="DJIBOUTI")
    assert rec["drawn"] is True
    assert rec["grammar"] == "ggt_flag_badge_plus_name_plate"
    x0, y0, x1, y1 = rec["box_px"]
    assert x1 - x0 >= 84                      # the badge is there
    a = np.asarray(ov)
    alpha = a[..., 3]
    # the plate spans the sprite width under the flag, and it is dark (a name plate, not a card)
    plate_rows = range(int(y0 + (y1 - y0) * 0.62), int(y1))
    plate_px = [a[y, int((x0 + x1) / 2)] for y in plate_rows]
    dark = [p for p in plate_px if p[3] > 100 and int(p[0]) + int(p[1]) + int(p[2]) < 140]
    assert dark, "the name plate must be there and dark"
    assert alpha[y0:y1, x0:x1].max() > 0


def test_hatch_zone_uses_the_ggt_occupation_hatch():
    frame = np.full((600, 600, 3), (70, 70, 70), np.uint8)
    before = frame.copy()
    out, rec = FRG.hatch_zone(frame, _square(100, 100, 400, 400))
    assert rec["drawn"] is True and rec["mode"] == "hatch_fill"
    assert rec["spacing_px"] == 7 and rec["angle_deg"] == 45
    assert not np.array_equal(out[250, 250], before[250, 250])     # inside is hatched
    assert np.array_equal(out[520, 520], before[520, 520])         # nothing outside the polygon


def test_flag_badge_and_pin_follow_the_callout_grammar():
    import ggt_level as GL
    badge = GL.flag_badge("YE", w=84, label="YEMEN")
    assert badge is not None
    # the flag rectangle keeps the grammar's 1.5 aspect (plus its plate below)
    assert badge.width >= 84 and badge.height > int(84 / 1.5)
    assert GL.flag_badge("ZZ", w=84) is None
    ov = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    glow = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    rec = GL.red_pin(ov, glow, 150, 250)
    assert rec["drawn"] is True
    assert (rec["w_px"], rec["h_px"]) == (53.0, 72.0)          # pins.size_px_1080x1920
    a = np.asarray(ov)[..., 3]
    assert a[250 - 60, 150] > 0 and a[250, 150] > 0             # head + tip on the point
    assert a[10, 10] == 0                                       # nothing at the frame corner


def test_tactical_hull_ratios_and_unknown_kind():
    for kind, ratio in (("container", 4.6), ("tanker", 5.4), ("carrier", 4.1), ("warship", 7.4)):
        im = DTL.tactical_hull(kind, 200)
        assert im is not None
        assert abs(im.width / im.height - ratio) < 0.35, (kind, im.size)
    assert DTL.tactical_hull("submarine", 200) is None


def test_thin_line_width_and_arrow():
    ov = Image.new("RGBA", (400, 300), (0, 0, 0, 0))
    rec = DTL.thin_line(ov, [(20, 150), (380, 150)], width=2.0, col=DTL.HAIRLINE, arrow=True)
    assert rec["drawn"] is True
    a = np.asarray(ov)[..., 3]
    col = a[:, 200]
    run = int((col > 40).sum())
    assert 1 <= run <= 5, f"a 2 px hairline must stay a hairline (got {run} px)"
    # the head sits at the end, above/below the shaft
    assert a[140:161, 360:381].max() > 0


def test_target_ring_and_spotlight():
    ov = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    glow = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    DTL.target_ring(ov, glow, 100, 100, r=40)
    a = np.asarray(ov)[..., 3]
    assert a[100, 60] > 0 and a[100, 140] > 0        # ring left/right
    assert a[100, 100] > 0                            # hot centre
    assert a[20, 20] == 0                             # nothing outside
    frame = np.full((400, 400, 3), 120, np.uint8)
    out = DTL.spotlight(frame, 0.08)
    assert out[5, 5].mean() < out[200, 200].mean()    # edges dim, centre untouched
    assert abs(int(out[200, 200].mean()) - 120) <= 1


def test_docu_label_draws_tracked_caps():
    ov = Image.new("RGBA", (400, 120), (0, 0, 0, 0))
    box = DTL.docu_label(ov, "YEMEN", 200, 60, size=30, tracking=0.12)
    x0, y0, x1, y1 = box
    assert x1 > x0 and y1 > y0
    a = np.asarray(ov)[..., 3]
    assert a[y0:y1, x0:x1].max() > 0
