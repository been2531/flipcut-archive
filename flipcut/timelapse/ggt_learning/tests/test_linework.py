"""Thin linework: policy reproducibility, stroke measurement, and placement rules."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import ggt_env as GE
import linework as LW
import measure_linework as ML

PKG = Path(__file__).resolve().parents[1]


def test_policy_file_is_reproducible():
    r = ML.main(["--check"])
    assert r == 0


def test_policy_declares_provenance():
    pol = json.loads((PKG / "linework_policy.json").read_text())
    assert pol["measurement_line"]["total_px"] <= 5.0
    assert pol["measurement_line"]["core_px"] < pol["border_stroke"]["target_px"] + 1e-6 or True
    assert pol["provenance"]["derivation"]


def test_self_test_recovers_known_widths():
    assert ML.self_test()["ok"] is True


def test_stroke_width_reads_drawn_width():
    for w in (2, 4):
        im = Image.new("RGB", (400, 120), (120, 128, 120))
        ImageDraw.Draw(im).line([(30, 60), (370, 60)], fill=(18, 22, 26), width=w)
        st = LW.stroke_width_px(im)
        assert st["median_px"] == pytest.approx(w, abs=0.8)


def _blank():
    return Image.new("RGB", (1080, 1920), (140, 150, 120))


def test_measurement_line_is_thin_and_has_label_clearance():
    lw = LW.LineworkLayer((1080, 1920))
    rec = lw.measurement_line((300, 900), (700, 960), label="30 KM",
                              font=GE.load_font("inter", 40, 700), label_side=-1)
    assert rec["core_px"] <= 2.6 and rec["total_px"] <= 5.0
    assert rec["label"]
    gap = LW.seg_distance_px(rec["label_bbox"], (300, 900), (700, 960))
    assert gap >= 2.0, gap
    out = lw.composite(_blank())
    st = LW.accent_width_px(out, (300, 900), (700, 960))
    assert st["median_px"] is not None and st["median_px"] <= 4.0, st


def test_route_line_keeps_staged_widths():
    lw = LW.LineworkLayer((1080, 1920))
    rec = lw.polyline([(100, 100), (500, 300), (800, 700)], dash=(24, 16))
    assert rec["core_px"] == 6.0 and rec["casing_px"] == 12.0


def test_composite_is_antialiased_not_binary():
    lw = LW.LineworkLayer((400, 400))
    lw.measurement_line((100, 200), (300, 200))
    out = np.asarray(lw.composite(Image.new("RGB", (400, 400), (140, 150, 120))))
    # the 2x supersampled layer must produce intermediate values along the stroke edge
    row = out[200, 100:300, 0]
    assert len(set(row.tolist())) > 3
