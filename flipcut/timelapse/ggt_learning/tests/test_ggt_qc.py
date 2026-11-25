"""t177u review tests: (1) QC holes, (2) missing limits, (3) reproducibility/portability."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

import qc_fixtures as F
import qc_side_by_side as Q
import qc_motion_strip as M
import camera_planner as CP
import ggt_env as GE

PKG = Path(__file__).resolve().parents[1]
PRESETS = json.loads((PKG / "geoglobetales_presets.json").read_text())
BOUNDS = PRESETS["camera_policy"]["qc_bounds"]


def bgr(im):
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)


def n_boxes(im):
    return Q.measure_frame(im)["filled_dark_text_boxes"]


# ---------- 1a. dark text box detector must FAIL real boxes ----------
@pytest.fixture(scope="module")
def bg():
    return F.map_background()


@pytest.mark.parametrize("case", ["old_badge_land", "old_badge_ocean", "old_badge_no_outline", "pill_land", "pill_semi_ocean"])
def test_dark_boxes_fail(bg, case):
    im = {
        "old_badge_land": lambda: F.draw_old_badge(bg, 330, 700),             # exact pre-c4a6ad0 '12% GLOBAL TRADE'
        "old_badge_ocean": lambda: F.draw_old_badge(bg, 820, 1100),
        "old_badge_no_outline": lambda: F.draw_old_badge(bg, 330, 700, outline=False),
        "pill_land": lambda: F.draw_pill(bg, 330, 500),
        "pill_semi_ocean": lambda: F.draw_pill(bg, 800, 900, alpha=150),     # semi-transparent pill
    }[case]()
    assert n_boxes(im) >= 1


@pytest.mark.parametrize("case", ["clean", "stroked_number_land", "stroked_number_ocean", "stroked_label"])
def test_stroked_typography_passes(bg, case):
    im = {
        "clean": lambda: bg,
        "stroked_number_land": lambda: F.draw_stroked(bg, 330, 700, "12%"),
        "stroked_number_ocean": lambda: F.draw_stroked(bg, 820, 1100, "-50%"),
        "stroked_label": lambda: F.draw_stroked(bg, 330, 900, "YEMEN", 40, (255, 255, 255)),
    }[case]()
    assert n_boxes(im) == 0


def test_side_by_side_verdict_fails_on_box(bg):
    ref = Q.measure_frame(bg)
    ren = Q.measure_frame(F.draw_old_badge(bg, 330, 700))
    v = Q.compare_pair(ref, ren, {})
    assert v["status"] == "FAIL" and any("filled_dark_box" in f for f in v["flags"])


# ---------- 1b. subtitle Y jitter measured on baseline ----------
def caption(words, **kw):
    im, bb = F.caption_frame(words, **kw)
    return M.analyze_captions(bgr(im.resize((540, 960)))), bb


def test_lowercase_chunk_has_same_baseline():
    a, _ = caption("THE HOUTHIS BEGAN")
    b, _ = caption("a narrow gap")          # lowercase-only: x-height top ~10px lower
    c, _ = caption("and on into the")
    d, _ = caption("You might guess Yemen, right?")  # descenders
    base = [r["baseline_1080_px"] for r in (a, b, c, d)]
    assert max(base) - min(base) <= 2.0, base
    # the old cap-top metric would have jittered: tops differ by > 4px
    assert abs(a["top_1080_px"] - b["top_1080_px"]) > 4.0


def test_real_baseline_shift_detected():
    a, _ = caption("THE HOUTHIS BEGAN", baseline_y=1370)
    b, _ = caption("THE HOUTHIS BEGAN", baseline_y=1382)
    assert abs(b["baseline_1080_px"] - a["baseline_1080_px"]) >= 10


# ---------- 2a. subtitle max width ----------
def test_subtitle_width_measured_and_limited():
    ok, bb = caption("The Houthis began firing")
    assert abs(ok["width_1080_px"] - (bb[2] - bb[0])) <= 24
    wide, _ = caption("You might guess Yemen, right?")
    rules = __import__("yaml").safe_load((PKG / "rules.yaml").read_text())["motion_strip_qc"]
    lim = float(rules["subtitle_max_width_px"])
    assert lim <= 940.0
    assert ok["width_1080_px"] <= lim < wide["width_1080_px"]


# ---------- 2b. max single glide bound ----------
def test_glide_bound_from_measured_data():
    assert BOUNDS["max_single_glide_s"] is not None and BOUNDS["single_glide_s_warn"] is not None
    assert CP.check_glide_bound([1.2, 3.0], BOUNDS)[0] == "PASS"
    assert CP.check_glide_bound([4.93], BOUNDS)[0] in ("WARN", "FAIL")   # the Suez test's 4.93s glide
    assert CP.check_glide_bound([BOUNDS["max_single_glide_s"] + 0.5], BOUNDS)[0] == "FAIL"


def test_glide_runs_split_at_cut():
    dt = 0.1
    z = [20.0] * 30 + [900.0] + [20.0] * 30   # 3s move, a cut, 3s move
    p = [0.0] * len(z)
    assert CP.glide_runs(z, p, dt) == [3.0, 3.0]


# ---------- 2c. border stroke px at tight zoom ----------
def test_border_stroke_px_bound():
    import multi_plate as MP
    lo, hi = MP.BORDER_PX_BOUNDS_1080
    # z6 plate stretched for a 6.8 deg wide Suez shot -> ~12.6px border: must fail
    assert MP.effective_border_px(MP.Z6_OUTER_BORDER_PX, upscale=3.5) > hi
    # multi-LOD selection keeps upscale capped so the border stays inside the bound
    for span in (60.0, 25.0, 12.0, 6.8, 4.0):
        lod = MP.choose_lod(span_lon_deg=span, plates=MP.default_plate_specs())
        px = MP.effective_border_px(lod["border_px_at_plate"], lod["upscale"])
        assert lo <= px <= hi, (span, lod, px)


# ---------- 3a. presets regenerate byte-exact ----------
def test_presets_reproducible():
    r = subprocess.run([sys.executable, str(PKG / "check_presets.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


# ---------- 3b. no local path dependencies ----------
def test_env_overrides(monkeypatch, tmp_path):
    monkeypatch.setenv("FLIPCUT_FFMPEG", "/opt/custom/ffmpeg")
    assert GE.ffmpeg() == "/opt/custom/ffmpeg"
    monkeypatch.setenv("FLIPCUT_OUT_DIR", str(tmp_path))
    assert GE.out_dir() == tmp_path


def test_vendored_fonts_resolve(monkeypatch):
    monkeypatch.delenv("FLIPCUT_FONTS_DIR", raising=False)
    for fam, fn in (("anton", "Anton-Regular.ttf"), ("inter", "Inter-Variable.ttf")):
        p = GE.font_path(fam)
        assert p and Path(p).parent == PKG / "fonts" and Path(p).name == fn


def test_no_hardcoded_machine_paths():
    bad = re.compile(r'"/usr/share/fonts[^"]*\.tt[fc]"|\["ffmpeg"|\["ffprobe"|^\s+"ffmpeg",\s*$|^\s+"ffprobe",\s*$', re.M)
    offenders = []
    for f in PKG.glob("*.py"):
        if f.name == "ggt_env.py":
            continue
        for m in bad.finditer(f.read_text()):
            offenders.append(f"{f.name}: {m.group(0).strip()}")
    assert not offenders, offenders


def test_requirements_present():
    req = (PKG / "requirements.txt").read_text()
    for pkg in ("numpy", "opencv-python-headless", "Pillow", "PyYAML"):
        assert pkg in req


def test_dark_box_detected_at_qc_resolution(bg):
    """qc_side_by_side samples frames at 540x960; the detector scales with frame width."""
    small = lambda im: im.resize((540, 960))
    assert n_boxes(small(F.draw_old_badge(bg, 330, 700))) >= 1
    assert n_boxes(small(F.draw_pill(bg, 800, 900, alpha=150))) >= 1
    assert n_boxes(small(F.draw_stroked(bg, 330, 700, "12%"))) == 0


def test_rules_generated_block_in_sync():
    r = subprocess.run([sys.executable, str(PKG / "build_rules_ranges.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_lod_crossfade_stays_in_border_bounds():
    import multi_plate as MP
    st = MP.PlateStack.__new__(MP.PlateStack)
    st.plates = sorted(MP.default_plate_specs(), key=lambda p: p["z"])
    lo, hi = MP.BORDER_PX_BOUNDS_1080
    for center in ((43.4, 11.5), (32.55, 29.0), (40.0, 18.0)):
        for span in np.geomspace(7.6, 80.0, 120):
            parts = st.lod_weights(center[0], center[1], float(span))
            px = sum(w * MP.PlateStack.border_px(p, float(span)) for p, w in parts)
            assert lo <= px <= hi, (center, span, [(p["name"], w) for p, w in parts], px)
