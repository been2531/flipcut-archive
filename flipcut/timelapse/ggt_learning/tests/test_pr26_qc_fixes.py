"""PR #26 qc_aggregate 일괄 판정 4건의 회귀 고정.

각 테스트는 '게이트가 통과하는가'가 아니라 '왜 통과하는가'를 고정한다:

  * 첫 등장 타입 태그는 한 번, 1.0-1.5 s (반복/상시는 FAIL) — qc_generic_tags
  * 최소 읽기 시간은 선체가 글자를 지나가도 지켜지고, 가려진 라벨은 꼬리를 남기지 않는다
    — LabelSmoother.suppress_occluded
  * 한 번 보인 라벨의 필 색은 그 run 동안 바뀌지 않는다(중간에 청록->흰색으로 바뀌던
    모션 스트립 56 % 팝) — TextStyles.draw(fill_lock=...)
  * 밝은 바탕 위 흰 글자는 대비 플레이트로 3.0 을 넘긴다 — TextStyles._draw_contrast_plate
  * 2.5D 베이크 캐시는 0바이트/깨진 JSON 을 히트로 치지 않는다 — ggt_25d.baked_cache_ok
  * 두 줄 블록은 한 줄로 세지 않는다(줄 높이 팝) — qc_motion_strip._split_rows
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import ggt_25d as G25  # noqa: E402
import modules as MOD  # noqa: E402
import qc_generic_tags as QGT  # noqa: E402
import qc_motion_strip as QMS  # noqa: E402
import style_system as SS  # noqa: E402
import text_styles as TS  # noqa: E402


# --------------------------------------------------------------- generic type tags
def _traces(text: str, t0: float, hold: float, dt: float = 0.2, alpha: float = 1.0) -> list[dict]:
    n = int(round(hold / dt)) + 1
    return [{"t": round(t0 + i * dt, 2), "id": f"type:{text.lower()}", "text": text,
             "alpha": alpha} for i in range(n)]


def test_one_short_type_tag_passes():
    ev = QGT.evaluate(_traces("CONTAINER SHIP", 9.2, 1.4) + _traces("MISSILE", 30.4, 1.4))
    assert ev["pass"] is True and len(ev["tags"]) == 2


def test_repeated_type_tag_fails():
    # red_sea b05: the DRONE tag, one suppressed frame at 31.2 and the 0.4 s tail after it
    rows = _traces("DRONE", 30.4, 0.8) + [{"t": 31.2, "id": "type:drone", "text": "DRONE",
                                           "alpha": 0.0}] + _traces("DRONE", 31.4, 0.4)
    ev = QGT.evaluate(rows)
    assert ev["pass"] is False
    assert ev["violations"][0]["reason"] == "repeated"


def test_permanent_type_tag_fails():
    ev = QGT.evaluate(_traces("TANKER", 5.0, 6.0))
    assert ev["pass"] is False
    assert ev["violations"][0]["reason"] == "hold_out_of_window"


def test_proper_name_is_not_a_generic_tag():
    ev = QGT.evaluate([{"t": 1.0, "id": "geo:GALAXY LEADER", "text": "GALAXY LEADER", "alpha": 1.0}])
    assert ev["pass"] is True and ev["types"] == 0


# ------------------------------------------------------- occlusion suppression / runs
def _smoother() -> MOD.LabelSmoother:
    return MOD.LabelSmoother(SS.load())


def _track(sm: MOD.LabelSmoother, rid: str, vis_t0: float, text: str = "DRONE") -> MOD._Track:
    tr = MOD._Track(offset=(0.0, 0.0), from_off=(0.0, 0.0), to_off=(0.0, 0.0),
                    vis_t0=vis_t0, drawn=True, text=text, kind="callout")
    sm.tracks[rid] = tr
    return tr


def test_occlusion_does_not_cut_the_minimum_read_time():
    sm = _smoother()
    rid = "type:drone"
    tr = _track(sm, rid, vis_t0=0.5)
    sm._t_now = 1.0
    sm.traces.append({"t": 1.0, "id": rid, "text": "DRONE", "alpha": 1.0, "occ": 0.30})
    recs = [{"id": rid, "alpha": 1.0}]
    out = sm.suppress_occluded(recs, 0.08)
    # 0.5 s read owed (min_dwell 1.2): the hull crossing the tag cannot make it a flash
    assert out[0]["alpha"] == 1.0
    assert tr.drawn is True


def test_suppression_after_min_dwell_ends_the_run():
    sm = _smoother()
    rid = "type:drone"
    tr = _track(sm, rid, vis_t0=-0.5)
    sm._t_now = 1.0
    sm.traces.append({"t": 1.0, "id": rid, "text": "DRONE", "alpha": 1.0, "occ": 0.30})
    out = sm.suppress_occluded([{"id": rid, "alpha": 1.0}], 0.08)
    assert out[0]["alpha"] == 0.0
    assert tr.drawn is False                       # the visible run ends here
    assert tr.suppressed is True
    assert tr.block_until >= 1.0 + sm.flicker_gap  # no 0.2 s return inside the flicker gap


def test_suppressed_label_waits_when_its_read_cannot_fit_before_the_beat_ends():
    sm = _smoother()
    rid = "number:b05:nov 2023"
    tr = _track(sm, rid, vis_t0=1.0, text="NOV 2023")
    tr.suppressed = True
    tr.block_until = 0.0
    req = {"id": rid, "text": "NOV 2023", "ax": 540.0, "ay": 400.0, "kind": "number",
           "pref_dx": 0.0, "pref_dy": 0.0, "font": None, "follow": False, "extra": None,
           "tilt": 0.0, "style_px": None, "block_w": 160.0, "block_h": 60.0}
    out = sm.place(2.0, [req], [], beat_end=2.2)   # 0.2 s left: cannot hold min_dwell
    assert not [r for r in out if r["id"] == rid and float(r["alpha"]) > 0.0]


# --------------------------------------------------------- fill lock / contrast plate
def _styles() -> TS.TextStyles:
    tok = SS.load()
    looks = (tok.get("text_styles") or {}).get("looks") or {}
    look = "satellite" if "satellite" in looks else next(iter(looks))
    return TS.TextStyles(tok.get("text_styles"), look=look, tokens=tok)


def _draw_fill(bg: float, lock=None, canvas=None):
    st = _styles()
    canvas = canvas or Image.new("RGBA", (1200, 700), (0, 0, 0, 0))
    st.draw(canvas, (600.0, 350.0), "SUEZ CANAL", "water_body", bg_luma=bg,
            fill_lock=lock)
    return st.records[-1]["fill"], canvas


def test_fill_lock_keeps_the_run_colour():
    dark, _ = _draw_fill(0.05)
    bright, _ = _draw_fill(0.55)
    assert dark != bright, "the contrast rule must choose differently on the two grounds"
    locked, _ = _draw_fill(0.55, lock=tuple(dark[:3]))
    assert tuple(locked[:3]) == tuple(dark[:3])


def test_contrast_plate_clears_the_gate_minimum_on_a_bright_ground():
    """The plate is judged by the contrast gate it exists for, not by one alpha value.

    PR #26 shipped 0.34 alpha, which read as a grey lozenge on the Egypt hatch while the
    measured p10 of the values was 4.31:1 against a 3.0 minimum. The invariant is the gate's:
    on a bright, hatch-like ground the plate must bring the 14 px reading ring to >= 3.0 and
    still darken it. Any alpha that keeps both is allowed.
    """
    import text_metrics as TM
    st = _styles()
    ink = np.zeros((700, 1200, 3), np.uint8)
    ink[:, :] = (150, 170, 205)                      # bright hatch-ish ground (BGR)
    base = Image.fromarray(ink).convert("RGBA")
    bright = base.copy()
    st.draw(bright, (600.0, 350.0), "EGYPT", "country", bg_luma=0.42)
    rec = st.records[-1]
    assert rec["scrim"] is True, "a bright ground must switch the plate on"
    rgb = np.asarray(bright.convert("RGB"))
    got = TM.pixel_text_contrast(rgb, rec["paint"])
    assert got is not None and got[0] >= 3.0, f"contrast {got} must clear the 3.0 minimum"
    gray = np.asarray(bright.convert("L"), dtype=np.float32)
    box = rec["paint"]
    ring = gray[box[1] - 22:box[3] + 22, box[0] - 22:box[0] - 10]
    assert ring.size > 100
    assert float(np.median(ring)) < 0.95 * float(np.median(np.asarray(base.convert("L"), dtype=np.float32)))


# ------------------------------------------------------------------ 25d bake cache
def test_baked_cache_rejects_empty_and_broken_files(tmp_path: Path):
    jpg = tmp_path / "p.jpg"
    js = tmp_path / "p.json"
    jpg.write_bytes(b"\xff\xd8\xff")                 # a jpeg with bytes
    assert G25.baked_cache_ok(js, jpg) is False       # no json yet
    js.write_text("")                                 # killed mid-write
    assert G25.baked_cache_ok(js, jpg) is False
    js.write_text('{"name": "x_25d", "fi')            # half-written json
    assert G25.baked_cache_ok(js, jpg) is False
    js.write_text(json.dumps({"name": "x_25d", "file": str(jpg)}))
    assert G25.baked_cache_ok(js, jpg) is True
    jpg.write_bytes(b"")
    assert G25.baked_cache_ok(js, jpg) is False


# --------------------------------------------------------- two-line block is two lines
def test_split_rows_separates_a_stacked_block():
    img = np.zeros((120, 260), np.uint8)
    for x0 in (10, 40, 70):                           # a value row
        img[10:34, x0:x0 + 18] = 255
    for x0 in (10, 34, 58, 82):                       # its unit row, 8 px lower
        img[42:62, x0:x0 + 16] = 255
    boxes = QMS._split_rows(img, 0, 0, 260, 100)
    assert len(boxes) == 2
    assert boxes[0][1] < boxes[1][1]


def test_split_rows_keeps_a_single_line_whole():
    img = np.zeros((80, 220), np.uint8)
    for x0 in (10, 40, 70, 100):
        img[12:52, x0:x0 + 20] = 255                  # one row of tall caps
    boxes = QMS._split_rows(img, 0, 0, 220, 64)
    assert len(boxes) == 1
