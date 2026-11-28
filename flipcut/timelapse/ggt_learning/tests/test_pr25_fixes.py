"""PR #25 follow-up: camera-driven label drift, caption-band false overlap, QC parity."""
from __future__ import annotations

import inspect
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))

import episode_render as ER  # noqa: E402
import modules as MOD  # noqa: E402
import qc_motion_strip as MS  # noqa: E402
import style_system as SS  # noqa: E402


def _place(smoother, t, ax, ay, txt="RED SEA", kind="place", obstacles=(), pref=(0, 0)):
    req = {"id": "geo:RED SEA", "text": txt, "ax": ax, "ay": ay, "kind": kind,
           "pref_dx": pref[0], "pref_dy": pref[1], "follow": False, "font": None, "extra": None}
    return smoother.place(t, [req], list(obstacles), lines=[])


def test_label_keeps_its_offset_while_the_camera_sweeps():
    """§3.3: RED SEA / SUEZ CANAL drifted 54 px because the dodge re-ran every frame."""
    sm = MOD.LabelSmoother(SS.load())
    t = 0.0
    offsets = []
    for i in range(12):
        recs = _place(sm, t, 520.0, 1000.0 - 18.0 * i)
        if recs:
            offsets.append((recs[0]["ox"], recs[0]["oy"]))
            assert not recs[0].get("snap"), "a moving label must not snap mid-hop"
        t += 1 / 30.0
    assert offsets, "the label must stay drawn while its anchor is still in frame"
    assert max(abs(o[0] - offsets[0][0]) for o in offsets) < 1.0
    assert max(abs(o[1] - offsets[0][1]) for o in offsets) < 1.0


def test_label_still_dodges_while_moving_when_it_is_covered():
    """The freeze is about camera drag, not about leaving a value under a hull."""
    sm = MOD.LabelSmoother(SS.load())
    ob = [(500, 905, 590, 945)]          # a hull under the preferred offset
    recs = [_place(sm, 0.0, 540.0, 900.0, obstacles=ob)]
    recs.append(_place(sm, 1 / 30.0, 540.0, 880.0, obstacles=ob))
    assert recs[0] and (recs[0][0]["ox"] or recs[0][0]["oy"]), "a covered label must dodge on first placement"
    assert recs[1] and abs(recs[1][0]["ox"] - recs[0][0]["ox"]) < 1e-6
    assert abs(recs[1][0]["oy"] - recs[0][0]["oy"]) < 4.5   # no second hop while the camera moves


def _caption_frame(with_hull_ink: bool) -> np.ndarray:
    img = Image.new("RGB", (MS.ANALYZE_W, MS.ANALYZE_H), (46, 70, 60))
    d = ImageDraw.Draw(img)
    font = MS.load_font(30)
    text = "Houthis began firing"
    w = d.textlength(text, font=font)
    d.text((MS.ANALYZE_W / 2 - w / 2, MS.ANALYZE_H * 0.74), text, font=font, fill=(255, 255, 255),
           stroke_width=2, stroke_fill=(0, 0, 0))
    if with_hull_ink:
        # the ship that sat in the caption band at red_sea t=31.57: dark deck stripes on a
        # light hull, far right of the centred caption line
        d.rectangle((470, 690, 540, 740), fill=(196, 190, 180))
        for y in range(696, 736, 8):
            d.rectangle((474, y, 536, y + 4), fill=(120, 40, 40))
    return np.asarray(img)[:, :, ::-1].copy()   # analyze_captions takes BGR


def test_caption_overlap_ignores_asset_ink_in_the_band():
    """§3.7: one flagged frame at t=31.6 was a hull inside the band, not two caption lines."""
    plain = MS.analyze_captions(_caption_frame(False))
    with_hull = MS.analyze_captions(_caption_frame(True))
    assert plain["present"] and plain["band_count"] == 1
    assert with_hull["present"] and with_hull["band_count"] == 1


def test_both_cli_paths_judge_the_same_gate_records():
    """--qc-only and a rendered episode must measure the same samples (§3.5)."""
    src = inspect.getsource(ER)
    assert src.count("gate_replay(") >= 3      # definition + both callers
    assert "QC_GATE_STEP_S = 0.2" in src
    render_src = inspect.getsource(ER.render)
    assert "gate_replay(judge" in render_src and "_new_renderer(spec_path" in render_src
