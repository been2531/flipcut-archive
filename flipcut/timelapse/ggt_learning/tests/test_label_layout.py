"""Deterministic label placement and occlusion math."""
from __future__ import annotations

import label_layout as LL


def test_zero_overlap_prefers_origin():
    spec = LL.LabelSpec("RED SEA", 540, 800, 200, 40)
    p = LL.place_one(spec, reserved=[])
    assert p.offset == (0, 0)
    assert p.occluded_frac == 0.0
    assert p.x == 540 and p.y == 800


def test_avoids_asset_then_is_stable():
    spec = LL.LabelSpec("YEMEN", 540, 800, 160, 40)
    asset = (500, 780, 580, 820)
    a = LL.place_one(spec, reserved=[asset])
    b = LL.place_one(spec, reserved=[asset])
    assert a.offset == b.offset
    assert a.occluded_frac == 0.0
    assert LL.iou_area(a.bbox, asset) == 0


def test_two_labels_do_not_stack():
    specs = [
        LL.LabelSpec("YEMEN", 540, 800, 160, 40, kind="place"),
        LL.LabelSpec("RED SEA", 540, 800, 200, 40, kind="place"),
    ]
    placed = LL.place_all(specs, asset_boxes=[])
    assert LL.iou_area(placed[0].bbox, placed[1].bbox) == 0


def test_occluded_frac_unit():
    a = (0, 0, 100, 100)
    assert LL.occluded_frac(a, [(0, 0, 50, 100)]) == 0.5
    assert LL.occluded_frac(a, []) == 0.0
