"""The GGT level pack and its two links into the engine.

`ggt_level.py` is the shared home of the four look upgrades (hook type + neon bloom + curved
arrow, 3D perspective tilt, clean night plate with solid fills, flag pair / glow pin). These
tests hold:

1. each part draws what it claims (tilt keeps the camera centre, the fill is ink inside the
   polygon in the right colour order, the night plate carries no hatch stripes);
2. the parts are reachable from a spec (`OPS` + `wide_open`), i.e. a topic other than red_sea
   gets them without new code;
3. the learned table's three machine checks (safe zone / palette similarity / native crop) run
   on the evidence of a real render, and catch what they claim to catch.
"""
from __future__ import annotations

import json

import numpy as np
import pytest
from PIL import Image

import ggt_level as GL
import qc_grammar as QG

W, H = GL.W, GL.H


# ---------------------------------------------------------------- 1. parts
def test_tilt_keeps_camera_centre_and_covers_the_frame():
    t = GL.TiltProjection(0.10)
    cx, cy = t.map((W / 2, H / 2))
    assert abs(cx - W / 2) < 0.5 and abs(cy - H / 2) < 0.5
    # the warped plate has no empty border (corners are pushed outside the frame)
    frame = np.full((H, W, 3), 255, np.uint8)
    out = t.warp(frame)
    assert out.shape == frame.shape
    assert float((out.mean(axis=2) < 250).mean()) < 0.02


def test_tilt_identity_when_disabled():
    t = GL.TiltProjection(0.0)
    assert t.map((123.0, 456.0)) == (123.0, 456.0)
    frame = np.random.randint(0, 255, (H, W, 3), np.uint8)
    assert np.array_equal(t.warp(frame), frame)


def test_tilt_compresses_the_top_edge():
    """Horizon perspective: equal x steps at the top cover less screen than at the bottom."""
    t = GL.TiltProjection(0.14)
    top = t.map((100, 100))[0], t.map((900, 100))[0]
    bot = t.map((100, H - 100))[0], t.map((900, H - 100))[0]
    assert (top[1] - top[0]) < (bot[1] - bot[0])


def test_hook_block_blooms_the_accent_word():
    sprite = GL.hook_block(("of world trade", "one 30-km gap"), "12%")
    a = np.asarray(sprite)
    assert sprite.width > 500 and sprite.height > 200
    alpha = a[..., 3]
    # the accent ink itself is red and fully opaque
    red = (a[..., 0] > 180) & (a[..., 1] < 90) & (alpha > 240)
    assert red.sum() > 2000
    # bloom: semi-transparent red light around it, not an opaque block
    glow = (a[..., 0] > 80) & (alpha > 15) & (alpha < 170)
    assert glow.sum() > 3000


def test_curved_arrow_is_thick_tapered_ink():
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    GL.curved_arrow(ov, (300, 400), (700, 900), width=12, t_draw=1.0)
    a = np.asarray(ov)[..., 3]
    assert (a > 40).sum() > 4000
    # measure the shaft's width across the middle of the curve
    row = a[int(400 + (900 - 400) * 0.55)]
    runs = np.flatnonzero(row > 120)
    assert len(runs) > 0
    assert (row > 120).sum() >= 10          # thicker than a hairline stroke


def test_solid_fill_is_inside_the_polygon_and_in_bgr_order():
    frame = np.zeros((H, W, 3), np.uint8)
    square = [[(200, 300), (600, 300), (600, 700), (200, 700)]]
    out = GL.solid_fill(frame, square, "#D9691F", alpha=0.9, rim_w=0, glow=0, hatch=False)
    inside = out[int(500), int(400)]
    assert inside[2] > 150 and inside[2] > inside[0]          # orange in BGR: R high, B low
    assert out[int(100), int(100)].tolist() == [0, 0, 0]      # nothing outside the polygon


def test_night_fill_has_no_hatch_stripes():
    frame = np.zeros((H, W, 3), np.uint8)
    square = [[(200, 300), (600, 300), (600, 700), (200, 700)]]
    plain = GL.solid_fill(frame.copy(), square, "#7A4A1E", alpha=0.9, hatch=False, rim_w=0, glow=0)
    striped = GL.solid_fill(frame.copy(), square, "#7A4A1E", alpha=0.9, hatch=True,
                            hatch_alpha=0.9, rim_w=0, glow=0)
    patch_plain = plain[420:480, 300:360].astype(np.float32)
    patch_striped = striped[420:480, 300:360].astype(np.float32)
    std_plain = float(patch_plain.std(axis=(0, 1)).max())
    std_striped = float(patch_striped.std(axis=(0, 1)).max())
    assert std_plain < 2.0                   # solid ink
    assert std_striped > std_plain + 3.0     # the hatch is visible when asked for


def test_night_frame_is_dark_and_flat():
    day = np.full((H, W, 3), (120, 150, 170), np.uint8)      # BGR sea-ish
    night = GL.night_frame(day)
    assert night.mean() < day.mean() * 0.6
    assert night.std() < 12.0


def test_flag_pair_draws_two_cards_and_skips_unknown_flags():
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    boxes = GL.flag_pair(ov, glow, 540, 900, ("YE", "DJ"))
    assert len(boxes) == 2
    assert all(b[2] > b[0] for b in boxes)
    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    assert GL.flag_pair(ov2, glow, 540, 900, ("ZZ", "QQ")) == []


def test_glow_pin_has_a_hot_core():
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    GL.glow_pin(ov, glow, 540, 960, r=12, pulse=0.5)
    a = np.asarray(ov)
    core = a[960, 540]
    assert core[3] > 240 and core[0] > 200            # hot centre
    assert np.asarray(glow)[..., 3].max() > 0         # light layer filled


# ---------------------------------------------------------------- 2. engine wiring
def test_level_ops_are_reachable_from_a_spec():
    import episode_render as ER
    for op in ("fill", "hook_text", "curve_arrow", "flag_pair", "glow_pin"):
        assert op in ER.OPS


def test_wide_open_is_planned_from_the_spec():
    import camera_planner as CP
    scene = {"beats": [{"beat_id": "b1", "t_start": 0.0, "t_end": 5.0,
                        "focus_bbox": [33.0, 6.0, 51.0, 25.0],
                        "events": [{"type": "territory_focus", "t": 0.0, "t_arrive": 1.4,
                                    "bbox": [33.0, 6.0, 51.0, 25.0], "pad_frac": 0.15,
                                    "min_span_deg": 17.0}]},
                       {"beat_id": "b2", "t_start": 5.0, "t_end": 8.0, "events": []}],
             "duration": 8.0,
             "wide_open": {"bbox": [12.0, -6.0, 62.0, 42.0], "t1": 1.5, "min_span_deg": 40.0}}
    plan = CP.build_event_camera_plan(scene, json.loads(
        (__import__("pathlib").Path(__file__).resolve().parent.parent / "geoglobetales_presets.json").read_text()))
    spans = [plan.evaluate(t)[2] for t in (0.1, 0.8, 1.5, 2.5)]
    assert spans[0] > 30.0                      # opens on the wide foreground
    assert spans[0] > spans[1] > spans[-1]      # and enters the point monotonically
    assert spans[-1] < spans[0] / 2.0


def test_label_case_can_be_pinned_by_the_spec():
    import style_system as SS
    import text_styles as TS
    tokens = SS.load()
    tokens["label_case"] = "upper"
    ts = TS.TextStyles(tokens.get("text_styles"), look="satellite", tokens=tokens)
    assert ts.case("country", "Yemen") == "YEMEN"


# ---------------------------------------------------------------- 3. G-GRAMMAR machine checks
@pytest.fixture(scope="module")
def table():
    import grammar_ssot as GS
    return GS.load()


def _subject(with_header_box: bool) -> dict:
    boxes = [{"id": "country", "text": "YEMEN", "box": [0.30, 0.42, 0.25, 0.04]}]
    if with_header_box:
        boxes.append({"id": "top", "text": "HOOK", "box": [0.4, 0.06, 0.2, 0.05]})
    return {"canvas": [W, H], "boxes": boxes,
            "frames": [{"t": float(i), "hsv_mean": [200.0, 0.52, 0.40]} for i in range(6)],
            "native_crops": [], "ui_mask_boxes": []}


def test_safe_zone_check_judges_the_header(table):
    ok = QG.check_safe_zone(table, _subject(False))
    assert ok["status"] in ("PASS", "WARN")
    bad = QG.check_safe_zone(table, _subject(True))
    assert bad["status"] == "FAIL"
    assert "top" in bad["detail"]


def test_visual_similarity_check_measures_the_reference_ink(table):
    near = QG.check_visual_similarity(table, _subject(False))
    assert near["status"] == "PASS"
    far = QG.check_visual_similarity(table, {
        "canvas": [W, H], "boxes": [],
        "frames": [{"t": 0.0, "hsv_mean": [200.0, 0.98, 0.95]}]})
    assert far["status"] == "WARN"
    empty = QG.check_visual_similarity(table, {"canvas": [W, H], "boxes": [], "frames": []})
    assert empty["status"] == "SKIP"


def test_native_crop_check_needs_a_real_1to1_crop(table, tmp_path):
    img = np.zeros((160, 420, 3), np.uint8)
    img[60:100, 80:340] = 255                     # high contrast ink band
    p = tmp_path / "crop.png"
    Image.fromarray(img).save(p)
    res = QG.check_native_crop(table, {"canvas": [W, H], "native_crops": [{"id": "hook", "path": str(p)}]})
    assert res["status"] == "PASS"
    flat = tmp_path / "flat.png"
    Image.fromarray(np.full((160, 420, 3), 128, np.uint8)).save(flat)
    bad = QG.check_native_crop(table, {"canvas": [W, H], "native_crops": [{"id": "flat", "path": str(flat)}]})
    assert bad["status"] == "WARN"
    assert "contrast" in bad["detail"]
