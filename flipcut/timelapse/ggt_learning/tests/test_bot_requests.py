"""Gates for the five 2026-11-27 bot requests.

Each test names the request it guards. The heavy reference measurement itself is not
re-run here (the reference MP4s are not committed); the tables are checked for
byte-exact regeneration and the modules are checked against the table values.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))

import asset_placement as AP  # noqa: E402
import attack_effects as AE  # noqa: E402
import episode_render as ER  # noqa: E402
import qc_bot_requests as BQ  # noqa: E402
import reference_extras as RX  # noqa: E402
import text_styles as TS  # noqa: E402
import vessel_water as VW  # noqa: E402


# ---------------------------------------------------------------- tables
def test_learned_tables_regenerate_byte_exact():
    r = subprocess.run([sys.executable, str(PKG / "build_learned_bot_requests.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("name", ["learned_attack_effects.json", "learned_vessel_water.json",
                                  "learned_text_styles.json", "learned_asset_placement.json",
                                  "learned_reference_extras.json"])
def test_learned_table_schema(name):
    doc = json.loads((PKG / name).read_text())
    assert doc["schema"].startswith("flipcut.learned_bot_requests/")
    assert doc["generated_by"] == "build_learned_bot_requests.py"
    assert doc.get("source_docs")


# ---------------------------------------------------------------- 1 attack
def test_attack_type_resolution_and_no_red_vector():
    at = AE.AttackEffects()
    assert at.type_for("docu:unit_flying_missile_docu", ["missile"]) == "cruise_missile"
    assert at.type_for("docu:unit_fpv_drone_docu", ["drone"]) == "drone"
    assert at.type_for("docu:unit_fighter_docu", ["fighter"]) == "fighter"
    assert at.type_for("docu:unit_carrier_docu", []) == "none"
    ov = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    boxes = at.tracer_burst(ov, 300, 800, 700, 900, "fighter", 0.4, seed=1)
    assert boxes
    eff = at.effect("fighter")
    assert eff["kind"] == "tracer"
    for b in at.records:
        assert eff["len_px"]["min"] <= b["len_px"] <= eff["len_px"]["max"]
        assert eff["width_px"]["min"] <= b["width_px"] <= eff["width_px"]["max"]
    # a short trail behind a missile is not a long red vector
    ov2 = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    at.tracer_burst(ov2, 500, 500, 520, 505, "cruise_missile", 0.3, seed=2)
    assert at.red_long_strokes(np.asarray(ov2.convert("RGB"))) == []


def test_red_long_stroke_gate_detects_the_old_mark():
    im = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line([(100, 800), (860, 800)], fill=(175, 45, 43, 255), width=13)
    hits = AE.AttackEffects.red_long_strokes(np.asarray(im.convert("RGB")), 80)
    assert hits and hits[0]["len_px"] > 600


def test_heading_arrow_band():
    at = AE.AttackEffects()
    ov = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    box = at.heading_arrow(ov, 200, 700, 0.0, 400, draw_frac=1.0)
    assert box is not None
    cfg = at.t["heading_arrow"]
    assert cfg["len_frame_frac_max"] * 1080 <= 324 + 1
    assert 8.0 <= float(np.mean(cfg["shaft_width_px"])) <= 16.0


# ---------------------------------------------------------------- 2 vessel
def test_geo_px_roundtrip():
    px = VW.VesselPlacement.px_for_km(20.0, 8.0, 10.0)
    km = VW.VesselPlacement.geo_len_km(px, 8.0, 10.0)
    assert abs(km - 20.0) < 1e-6


@pytest.fixture(scope="module")
def panama_grid():
    return VW.WaterGrid([-82.0, 6.0, -76.0, 11.0], log=lambda *a: None)


def test_panama_route_lands_on_water(panama_grid):
    wps = [[-79.90, 9.36], [-79.92, 9.27], [-79.70, 9.15], [-79.59, 8.99], [-79.55, 8.98], [-79.90, 7.20]]
    tol0 = panama_grid.table["route_snap"]["ocean_tolerance_km"]
    panama_grid.table["route_snap"]["ocean_tolerance_km"] = 0.0
    before = panama_grid.route_land_km(wps)
    panama_grid.table["route_snap"]["ocean_tolerance_km"] = tol0
    snapped = panama_grid.route_water(wps, log=lambda *a: None)
    dense = panama_grid.route_dense(snapped)
    after = panama_grid.land_km_path(dense)
    assert before["land_km"] > after["land_km"]
    tol = VW.load_table()["route_snap"]["max_land_km"]
    assert after["land_km"] <= tol, after


def test_channel_width_reports_canal_not_ocean(panama_grid):
    width, cls = panama_grid.channel_width_km(-79.58, 9.10)
    assert cls in ("canal", "lake_centerline")  # Gatun Lake shares the canal centreline
    assert width < 30.0


def test_vessel_marker_mode_for_subpixel_channel(panama_grid):
    vp = VW.VesselPlacement(VW.load_table(), panama_grid, span_fn=lambda t: 8.0)
    rec = vp.solve("canal_ship", "container", -79.58, 9.10, 0.0, 264.0)
    assert rec["mode"] == "water_marker"
    lo, hi = VW.load_table()["placement"]["water_marker_px"]
    assert lo <= rec["px"] <= hi


def test_vessel_class_table_has_no_land_for_liners():
    t = VW.load_table()
    liner = t["classes"]["ocean_liner"]
    assert "land" in liner["forbidden"]
    assert "canal_system" in liner["allowed"]
    assert t["waterways"]["canal"]["nominal_width_km"][1] <= 0.5


# ---------------------------------------------------------------- 3 text
def test_text_kinds_from_spec():
    ts = TS.TextStyles.for_episode("modern_geo_route")
    assert ts.label_kind("RED SEA") == "water_body"
    assert ts.label_kind("SUEZ CANAL") == "water_body"
    assert ts.label_kind("YEMEN") == "country"
    assert ts.label_kind("CAPE OF GOOD HOPE") == "place"
    assert ts.number_kind("12%") == "percent"
    assert ts.number_kind("26,434") == "count"
    assert ts.number_kind("30 km") == "quantity"
    assert ts.number_kind("NOV 2023") == "date"
    assert ts.number_kind("1998") == "year"


def test_place_kinds_have_distinct_signatures():
    ts = TS.TextStyles.for_episode("modern_geo_route")
    sig = {}
    for k in ("country", "water_body", "place"):
        st = ts.style(k)
        sig[k] = (st["fill_hex"], st["case"], st["px"]["p50"], st["tilt_deg"]["p50"])
    assert len(set(sig.values())) == 3


def test_style_draw_replaces_black_outline_with_thin_ring():
    ts = TS.TextStyles.for_episode("modern_geo_route")
    country = ts.style("country")
    assert country["outline"]["width_px"] <= 2.0
    assert country["fill_family"] == "white"
    assert ts.style("water_body")["fill_family"] == "teal"
    # the old constant sizes are gone: numbers are wide sans, not 86/64 px Anton
    assert ts.style("quantity")["px"]["p50"] < 80


def test_dwell_cap_and_need_reason():
    ts = TS.TextStyles.for_episode("modern_geo_route")
    assert ts.dwell("quantity", 9.0) <= 4.0
    assert ts.need_reason("count", "26,434", "ships", "a record 26,434 ships") == "spoken_duplicate_hook"
    assert ts.need_reason("year", "1941", None, "in 1941") == "era_anchor"


def test_no_string_special_cases_in_renderer():
    src = (PKG / "episode_render.py").read_text()
    assert 'in ("HOUTHIS"' not in src
    assert "shaft_px=14" not in src
    assert "paste_arrow" not in src


# ---------------------------------------------------------------- 4 assets
def test_single_unit_sprite_preferred():
    ap = AP.AssetPlacement()
    assert ap.single_sprite("cruise_missile", "docu:unit_flying_missile_docu") == "docu:unit_flying_missile_single_docu"
    assert ap.single_sprite("fpv_drone", "docu:unit_fpv_drone_docu") == "docu:unit_fpv_drone_single_docu"
    assert ap.single_sprite("container_ship", "container_neopanamax_photoreal_3d") == "container_neopanamax_photoreal_3d"


def test_nose_rotation_makes_left_facing_png_fly_left():
    ap = AP.AssetPlacement()
    # cruise missile PNG points left (171.3 deg); moving left (180 deg) -> almost no rotation
    deg = ap.rotate_deg("cruise_missile", 180.0) % 360.0
    assert abs(deg - 8.7) < 0.1  # PNG nose 171.3 + 8.7 -> 180 deg (motion)
    # a +X sprite moving right needs no rotation
    assert abs(ap.rotate_deg("container_ship", 0.0)) < 1e-6


def test_formation_uses_single_slots():
    ap = AP.AssetPlacement()
    slots = ap.formation("fighter", (500, 900), 0.0, 64.0)
    assert len(slots) == 6
    assert len({(round(x, 1), round(y, 1)) for x, y in slots}) == 6


# ---------------------------------------------------------------- 5 extras
def test_path_and_ending_tokens():
    ex = RX.ReferenceExtras()
    pl = ex.path_line()
    assert 3.0 <= pl["width"] <= 8.0
    assert pl["outline"] > pl["width"]
    frame = np.full((64, 64, 3), 200, dtype=np.uint8)
    faded = ex.ending_fade(frame, 9.9, 10.0)
    assert faded.mean() < frame.mean()


def test_hook_and_cut_diagnostics():
    ex = RX.ReferenceExtras()
    assert ex.hook(0.2, 0.5)["pass"]
    assert not ex.hook(3.0, 3.0)["pass"]
    assert ex.cut_rhythm([1.5, 2.0, 2.5])["pass"]
    assert not ex.cut_rhythm([0.1, 2.0])["pass"]


def test_only_canal_and_lake_painted_as_plate_water():
    t = RX.ReferenceExtras().t
    # class ids: 1 canal, 2 lake centreline (Gatun, Great Bitter). Rivers (3) stay off.
    assert t["map_color"]["paint_water_classes"] == [1, 2]


# ---------------------------------------------------------------- QC gates
class _FakeRenderer:
    def __init__(self):
        self.duration = 10.0
        self.plan = type("P", (), {"evaluate": staticmethod(lambda t: (0.0, 0.0, 10.0, None))})()
        self.spec = {"beats": [{"ops": [{"op": "strikes"}]}, {"ops": []}]}
        self.timing = {"beat_starts": [0, 5], "beat_ends": [5, 10], "words": [{"t0": 0.4}]}
        self.stage = type("S", (), {"labels": type("L", (), {"traces": []})()})()
        self.attack = AE.AttackEffects()
        self.vessel = None
        self.text = None
        self.asset = None
        self.extras = RX.ReferenceExtras()
        self.route_water_qc = {}
        self.attack_frames = []
        self.occlusion_worst = 0.0


def test_vacuous_denominator_is_fail():
    qc = BQ.BotRequestQC(_FakeRenderer(), frame_fn=None).run()
    assert qc["gates"]["G-MARK-ATTACK"]["status"] == "FAIL"
    assert qc["gates"]["G-ROUTE-WATER"]["status"] == "FAIL"
    assert not qc["pass"]
