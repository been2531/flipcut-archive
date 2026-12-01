"""Asset visibility + flow: learned floors, background separation, heading arrows, gates.

User request (2026-11-28): "에셋도 잘 보이게 처리된 거야? 레퍼런스는 그런거 잘 처리되어 있잖아
흐름에 맞게" — the hulls were legally placed but read as small grey dots next to the route
line. These tests pin the three answers to that request and the gates that keep them:

1. a readable floor per unit class, raised by the learned %W and by the wide-zoom bonus,
2. a halo + rim pair that separates a hull from dark water and bright sand,
3. a gold heading arrow behind a moving hull, within the measured GGT band,
4. G-ASSET-VISIBLE / G-ASSET-CONTRAST / G-ASSET-FLOW failing when any of the three slips.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))

import asset_placement as AP  # noqa: E402
import attack_effects as AE  # noqa: E402
import episode_kit as K  # noqa: E402
import qc_bot_requests as BQ  # noqa: E402
import vessel_water as VW  # noqa: E402

W, H = 1080, 1920


# ---------------------------------------------------------------- learned table
def test_visibility_block_is_in_the_learned_table():
    t = AP.load_table()
    vis = t["visibility"]
    assert vis["floor_by_class"]["ocean_liner"]["min_px"] >= 90.0
    # air is the measured reference: GGT Pearl aircraft are 63-65 px, not the 84 px the
    # first patch invented (request §4.3).
    assert vis["floor_by_class"]["air"]["min_px"] == pytest.approx(63.0)
    assert vis["separate"]["rim_px"] > 0 and vis["separate"]["halo_px"] > 0
    assert vis["flow"]["heading_arrow"]["len_frame_frac_max"] <= 0.30
    assert vis["flow"]["heading_arrow"]["len_px_abs_min"] < 199.0
    # the contrast floor is the measured reference minimum itself, not below it
    assert vis["qc"]["min_delta_l"] >= 30.8
    for cls in ("ocean_liner", "air"):
        assert "measured" in vis["floor_by_class"][cls]["source"]


def test_every_type_band_contains_its_readability_floor():
    """No type may have a floor above its ceiling: that is what made the old gate vacuous."""
    ap = AP.AssetPlacement()
    vis = ap.t["visibility"]
    for typ, row in ap.t["types"].items():
        lo, hi = row["scale_pct_fh"]
        floor = ap.screen_floor(typ, W)
        assert floor >= lo * H / 100.0 - 1.5, typ
        assert floor <= hi * H / 100.0 + 1.5, typ


def test_screen_floor_takes_the_larger_of_px_and_width_share():
    ap = AP.AssetPlacement()
    floor = ap.screen_floor("container_ship", W)
    band = ap.t["visibility"]["floor_by_class"]["ocean_liner"]
    assert floor == max(band["min_px"], band["min_pct_w"] * W / 100.0)
    # a wider frame must not lower the %W term
    assert ap.screen_floor("container_ship", 1440) >= floor


def test_type_override_is_authoritative():
    ap = AP.AssetPlacement()
    over = ap.t["visibility"]["type_overrides"]
    assert ap.screen_floor("fpv_drone", W) == over["fpv_drone"]
    assert ap.screen_floor("cruise_missile", W) == over["cruise_missile"]


def test_visible_len_never_shrinks_and_grows_on_wide_shots():
    ap = AP.AssetPlacement()
    big = ap.visible_len("container_ship", 260.0, span_deg=5.0)
    assert big == 260.0  # ident hero size passes through untouched
    tight = ap.visible_len("container_ship", 40.0, span_deg=4.0)
    wide = ap.visible_len("container_ship", 40.0, span_deg=60.0)
    assert tight == pytest.approx(ap.screen_floor("container_ship"))
    assert wide > tight  # the wide pull-out gets the bonus, never smaller
    assert wide <= tight * 1.2
    assert ap.wide_weight(0.0) == 0.0 and ap.wide_weight(90.0) == 1.0


# ---------------------------------------------------------------- separation
def _hull_sprite(w=200, h=54) -> Image.Image:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, w - 3, h - 3), radius=12, fill=(168, 176, 182, 255))
    return im


def _ring(lum_shape, alpha: np.ndarray, d0: int, d1: int) -> np.ndarray:
    from scipy import ndimage
    m = alpha > 40
    inner = ndimage.binary_dilation(m, iterations=d0 - 1) if d0 > 1 else m
    return ndimage.binary_dilation(m, iterations=d1) & ~inner


def _placed(sep: dict, bg_rgb: tuple) -> tuple[np.ndarray, np.ndarray, float]:
    bg = Image.new("RGBA", (500, 400), tuple(bg_rgb) + (255,))
    spr = _hull_sprite().rotate(30, expand=True, resample=Image.BICUBIC)
    out = bg.copy()
    K.paste_hull(out, spr, 250, 200, sep)
    lum = np.asarray(out.convert("RGB")).astype(np.float32).mean(axis=2)
    alpha = np.zeros(lum.shape, np.float32)
    y0, x0 = 200 - spr.height // 2, 250 - spr.width // 2
    alpha[y0:y0 + spr.height, x0:x0 + spr.width] = np.asarray(spr.getchannel("A"))
    base = 0.299 * bg_rgb[0] + 0.587 * bg_rgb[1] + 0.114 * bg_rgb[2]
    return lum, alpha, base


def test_paste_hull_lightens_the_silhouette_edge_and_darkens_outside():
    sep = AP.AssetPlacement().separate()
    lum, alpha, base = _placed(sep, (22, 74, 108))  # dark ocean
    rim = _ring(lum.shape, alpha, 1, 3)
    assert rim.any()
    assert lum[rim].mean() > base + 6, "rim should lift the silhouette off dark water"
    far = _ring(lum.shape, alpha, 10, 13)
    assert lum[far].mean() < base + 3, "water further out is untouched"


def test_paste_hull_darkens_outside_on_bright_sand():
    sep = AP.AssetPlacement().separate()
    lum, alpha, base = _placed(sep, (205, 190, 150))  # bright desert
    halo = _ring(lum.shape, alpha, 4, 6)
    assert halo.any()
    assert lum[halo].mean() < base - 8, "halo should darken the edge on bright land"


def test_separation_is_off_when_the_table_has_no_rim():
    assert K.hull_layers(_hull_sprite(), {}) == ([], 0)


# ---------------------------------------------------------------- heading arrow
def test_heading_arrow_keeps_the_measured_band():
    at = AE.AttackEffects()
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    box = at.heading_arrow(ov, 300, 900, 15.0, 900.0, alpha=0.9, outline=False)
    assert box is not None
    arr = np.asarray(ov)[:, :, 3]
    assert arr.max() > 150, "the arrow must actually be inked"
    cfg = at.t["heading_arrow"]
    assert cfg["len_frame_frac_max"] * W <= 324.0 + 1e-6
    assert 8.0 <= float(np.mean(cfg["shaft_width_px"])) <= 16.0


def test_no_arrow_for_a_parked_hull():
    """`op_ship` without `arrow:` draws no vector — a parked vessel has no flow."""
    src = (PKG / "episode_render.py").read_text()
    assert 'if op.get("arrow"):' in src
    assert "speed_px_s=fr.cap" in src  # route hulls pass their real speed


# ---------------------------------------------------------------- readable mode
@pytest.fixture(scope="module")
def panama_grid():
    return VW.WaterGrid([-82.0, 6.0, -76.0, 11.0], log=lambda *a: None)


class _StubGrid:
    """Minimal water raster: open water everywhere, a narrow nominal channel."""

    def __init__(self, width_km=1.0, land_frac=0.1, land=False):
        self.width_km = width_km
        self.land_frac = land_frac
        self.land = land

    def channel_width_km(self, lon, lat):
        return self.width_km, ("canal" if self.land else "ocean")

    def is_land(self, lon, lat):
        return self.land

    def wclass(self, lon, lat):
        return "canal" if self.land else None

    def footprint_land_frac(self, lon, lat, angle_deg, len_km, width_km):
        return self.land_frac

    def near_corridor(self, lon, lat, r=2):
        return bool(self.land)


def test_readable_mode_keeps_a_hull_readable_over_open_water():
    # tight zoom + a 12 km channel: geo length blows past 3x the channel, but the centre is
    # open water, the footprint is mostly water and the hull still fits the channel at the
    # readable ratio (6x), so it keeps its readable size.
    vp = VW.VesselPlacement(VW.load_table(), _StubGrid(12.0, 0.2, land=False), span_fn=lambda t: 6.0)
    rec = vp.solve("ship", "container", -79.9, 9.3, 0.0, 96.0, min_px=96.0)
    assert rec["mode"] == "readable"
    assert rec["px"] == pytest.approx(96.0)


def test_a_hull_far_longer_than_its_channel_keeps_the_marker():
    # The Panama isthmus frame: 104 px at 7.9 deg is an 84 km hull over a 6.6 km channel.
    vp = VW.VesselPlacement(VW.load_table(), _StubGrid(6.6, 0.2, land=False), span_fn=lambda t: 7.9)
    rec = vp.solve("ship", "container", -79.8, 9.1, 0.0, 104.0, min_px=96.0)
    assert rec["mode"] == "water_marker"
    lo, hi = VW.load_table()["placement"]["water_marker_px"]
    assert lo <= rec["px"] <= hi


def test_marker_wins_when_the_footprint_is_mostly_land():
    vp = VW.VesselPlacement(VW.load_table(), _StubGrid(1.0, 0.95, land=True), span_fn=lambda t: 6.0)
    rec = vp.solve("ship", "container", -79.9, 9.3, 0.0, 96.0, min_px=96.0)
    assert rec["mode"] == "water_marker"


def test_marker_stays_where_the_centre_is_a_canal_corridor_inside_land(panama_grid):
    vp = VW.VesselPlacement(VW.load_table(), panama_grid, span_fn=lambda t: 8.0)
    rec = vp.solve("canal_ship", "container", -79.58, 9.10, 0.0, 264.0, min_px=96.0)
    assert rec["mode"] == "water_marker"
    lo, hi = VW.load_table()["placement"]["water_marker_px"]
    assert lo <= rec["px"] <= hi


def test_no_floor_means_no_readable_mode(panama_grid):
    vp = VW.VesselPlacement(VW.load_table(), panama_grid, span_fn=lambda t: 8.0)
    rec = vp.solve("canal_ship", "container", -79.58, 9.10, 0.0, 264.0)
    assert rec["mode"] == "water_marker"


# ---------------------------------------------------------------- contrast measure
def _frame_with_hull(lum_hull: float, x=540, y=900, span=200, axis=20.0) -> np.ndarray:
    bg = np.full((H, W, 3), 40, dtype=np.float32)
    bg[..., 2] += 30  # dark blue water
    img = Image.fromarray(bg.astype(np.uint8)).convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    c = int(lum_hull)
    d.rectangle((0, 0, span, int(span * 0.3)), fill=(c, c, c, 255))
    ov = ov.rotate(axis, center=(span * 0.5, span * 0.15), resample=Image.BICUBIC)
    img.alpha_composite(ov, (int(x - span * 0.5), int(y - span * 0.15)))
    return np.asarray(img.convert("RGB")).astype(np.float32)


def test_contrast_measure_flags_a_hull_that_matches_the_water():
    water = _frame_with_hull(52.0)  # hull luma ~ water luma
    bad = BQ._unit_contrast(water, 540, 900, 200.0, 20.0)
    assert bad is not None and bad["delta_l_p90"] < 20.0
    light = _frame_with_hull(210.0)
    good = BQ._unit_contrast(light, 540, 900, 200.0, 20.0)
    assert good["delta_l_p90"] > 60.0 and good["dev_frac"] > 0.5


# ---------------------------------------------------------------- gates
class _FakeRenderer:
    def __init__(self, records, heading=None, moving=True):
        self.asset = None
        self.duration = 10.0
        self.heading_records = heading or []
        ops = [{"op": "route", "route": "asia", "ship": "asia_container"}] if moving else []
        self.spec = {"beats": [{"id": "b1", "ops": ops}]}


def _gate_groups(records, heading=None, moving=True, frames=None):
    r = _FakeRenderer(records, heading, moving)
    q = BQ.BotRequestQC(r, frame_fn=(lambda t: Image.fromarray(frames[int(t)])) if frames is not None else None)
    ap = AP.AssetPlacement()
    vis = ap.t["visibility"]
    q._visible(records, ap, vis)
    q._flow(vis)
    return q.res


def test_visible_gate_fails_a_marker_sized_hull():
    recs = [{"id": "s", "type": "container_ship", "t": 1.0, "px": 34.0, "mode": "geo"}]
    res = _gate_groups(recs)
    assert res["G-ASSET-VISIBLE"]["status"] == "FAIL"
    assert res["G-ASSET-VISIBLE"]["metrics"]["below_floor"] == 1


def test_visible_gate_passes_at_the_floor_and_excuses_the_channel_marked_unit():
    floor = AP.AssetPlacement().screen_floor("container_ship", W)
    recs = [{"id": "s", "type": "container_ship", "t": 1.0, "px": floor, "mode": "readable"},
            {"id": "m", "type": "container_ship", "t": 1.2, "px": 30.0, "mode": "water_marker"}]
    res = _gate_groups(recs)
    assert res["G-ASSET-VISIBLE"]["status"] == "PASS"
    assert res["G-ASSET-VISIBLE"]["metrics"]["channel_limited"] == 1


def test_visible_gate_is_not_vacuous():
    res = _gate_groups([])
    assert res["G-ASSET-VISIBLE"]["status"] == "FAIL"


def test_flow_gate_is_n_a_where_the_route_line_already_states_the_direction():
    """User decision 2026-11-29 (§1.6): no gold vector next to a drawn route line.

    The gate therefore reports N/A with the rule named — not a vacuous pass and not a FAIL
    for obeying the rule.
    """
    recs = [{"id": "s", "type": "container_ship", "t": 1.0, "px": 120.0, "mode": "geo"}]
    res = _gate_groups(recs, heading=[])
    assert res["G-ASSET-FLOW"]["status"] == "N/A"
    assert "route line" in res["G-ASSET-FLOW"]["detail"]


def test_flow_gate_passes_inside_the_arrow_band_and_fails_outside_it():
    recs = [{"id": "s", "type": "container_ship", "t": 1.0, "px": 120.0, "mode": "geo"}]
    ok = _gate_groups(recs, heading=[{"t": 1.0, "width_px": 10.6, "len_px": 199.0, "kind": "vessel"}])
    assert ok["G-ASSET-FLOW"]["status"] == "PASS"
    bad = _gate_groups(recs, heading=[{"t": 1.0, "width_px": 30.0, "len_px": 500.0, "kind": "vessel"}])
    assert bad["G-ASSET-FLOW"]["status"] == "FAIL"


def test_flow_gate_is_not_vacuous_without_movement():
    res = _gate_groups([{"id": "s", "type": "container_ship", "t": 1.0, "px": 120.0, "mode": "geo"}],
                       heading=[], moving=False)
    assert res["G-ASSET-FLOW"]["status"] == "N/A"


# ---------------------------------------------------------------- gate gaming (request §4)
class _FakeVessel:
    def __init__(self, checks, table):
        self.checks = checks
        self.t = table


class _VesselRenderer:
    def __init__(self, checks):
        self.vessel = _FakeVessel(checks, VW.load_table())
        self.route_water_qc = {"asia": {"land_km": 0.0}}
        self.duration = 10.0


def _check(**kw):
    base = {"id": "s", "t": 1.0, "lon": 0.0, "lat": 0.0, "class": "ocean_liner", "mode": "geo",
            "px": 110.0, "geo_len_km": 40.0, "channel_km": 20.0, "channel_class": "ocean",
            "on_land_center": 0, "in_corridor": 1, "footprint_land_frac": 0.0, "near_corridor": 0}
    base.update(kw)
    return base


def _terrain(checks):
    q = BQ.BotRequestQC(_VesselRenderer(checks))
    q._vessel()
    return q.res["G-ASSET-TERRAIN"]


def test_terrain_gate_fails_on_a_hull_whose_footprint_is_mostly_land():
    """PR #25 passed with footprint_land_p90/max = 1.0 because only the centre was tested."""
    res = _terrain([_check(footprint_land_frac=1.0), _check(t=1.2, footprint_land_frac=0.8)])
    assert res["status"] == "FAIL"
    assert res["metrics"]["over_footprint"] == 2
    assert res["metrics"]["footprint_land_max"] == 1.0


def test_terrain_gate_does_not_count_the_canal_marker_as_a_hull():
    res = _terrain([_check(mode="water_marker", footprint_land_frac=1.0)])
    assert res["status"] == "PASS"
    assert res["metrics"]["hull_frames"] == 0


def _asset_gates(recs):
    class _R:
        pass
    r = _R()
    r.asset = AP.AssetPlacement()
    r.asset.records = list(recs)
    r.duration = 10.0
    q = BQ.BotRequestQC(r, frame_fn=None)
    q._asset()
    return q.res


def test_singleunit_gate_fails_a_baked_pack_even_when_the_type_is_known():
    recs = [{"id": "m", "type": "cruise_missile", "t": 1.0, "px": 74.0, "mode": "single",
             "sprite": "docu:unit_flying_missile_docu", "span_deg": 4.0}]
    res = _asset_gates(recs)
    assert res["G-ASSET-SINGLEUNIT"]["status"] == "FAIL"
    assert res["G-ASSET-SINGLEUNIT"]["metrics"]["baked_pack_drawn"] == 1


def test_singleunit_gate_passes_the_single_sprite():
    recs = [{"id": "m", "type": "cruise_missile", "t": 1.0, "px": 74.0, "mode": "single",
             "sprite": "docu:unit_flying_missile_single_docu", "span_deg": 4.0}]
    res = _asset_gates(recs)
    assert res["G-ASSET-SINGLEUNIT"]["status"] == "PASS"


def test_scale_gate_is_a_band_not_a_ceiling():
    ap = AP.AssetPlacement()
    lo, hi = ap.t["types"]["cruise_missile"]["scale_pct_fh"]
    over = hi * H / 100.0 + 20.0
    recs = [{"id": "m", "type": "cruise_missile", "t": 1.0, "px": over, "mode": "single",
             "sprite": "docu:unit_flying_missile_single_docu", "span_deg": 4.0}]
    res = _asset_gates(recs)
    assert res["G-ASSET-SCALE"]["status"] == "FAIL"
    # below the band's lower end fails too: the old gate only looked at the ceiling
    recs[0]["px"] = max(8.0, lo * H / 100.0 - 12.0)
    assert _asset_gates(recs)["G-ASSET-SCALE"]["status"] == "FAIL"


def test_scale_gate_widens_with_the_span():
    ap = AP.AssetPlacement()
    hi = ap.t["types"]["container_ship"]["scale_pct_fh"][1] * H / 100.0
    px = hi * 1.10
    tight = [{"id": "s", "type": "container_ship", "t": 1.0, "px": px, "mode": "geo",
              "sprite": "container_neopanamax_photoreal_3d", "span_deg": 6.0}]
    wide = [dict(tight[0], span_deg=45.0)]
    assert _asset_gates(tight)["G-ASSET-SCALE"]["status"] == "FAIL"
    assert _asset_gates(wide)["G-ASSET-SCALE"]["status"] == "PASS"


def test_style_gate_uses_the_measured_sprite_not_the_table_field():
    recs = [{"id": "s", "type": "container_ship", "t": 1.0, "px": 110.0, "mode": "geo",
             "sprite": "sticker_boat", "span_deg": 6.0, "style_class": "photoreal_3d",
             "style_measured": "flat_cartoon"}]
    res = _asset_gates(recs)
    assert res["G-ASSET-STYLE"]["status"] == "FAIL"
    assert res["G-ASSET-STYLE"]["metrics"]["banned_seen"] == ["flat_cartoon"]


def test_sprite_axis_and_style_are_measured_from_pixels():
    hull = _hull_sprite(300, 60)          # long flat silhouette
    axis = AP.sprite_axis_deg(hull)
    assert axis is not None and abs(axis[0]) < 3.0 and axis[1] > 3.0
    square = Image.new("RGBA", (80, 80), (0, 0, 0, 0))
    ImageDraw.Draw(square).ellipse((4, 4, 76, 76), fill=(120, 120, 120, 255))
    assert AP.sprite_axis_deg(square) is None   # no hull axis to measure
    assert AP.sprite_style(hull, "hull") == "flat_cartoon"   # one flat fill
    noisy = Image.new("RGBA", (120, 40))
    px = noisy.load()
    rng = np.random.default_rng(3)
    for x in range(120):
        for y in range(40):
            c = rng.integers(0, 256, size=3)
            px[x, y] = (int(c[0]), int(c[1]), int(c[2]), 255)
    assert AP.sprite_style(noisy, "detail") == "photoreal_3d"
    assert AP.sprite_style(hull, "container_neopanamax_photoreal_3d") == "photoreal_3d"
    flat = Image.new("RGBA", (60, 60), (30, 90, 160, 255))
    assert AP.sprite_style(flat, "icon") == "flat_cartoon"


def test_axis_error_folds_across_the_180_degree_ambiguity():
    assert AP.axis_error_deg(0.0, 0.0) == pytest.approx(0.0)
    assert AP.axis_error_deg(180.0, 0.0) == pytest.approx(0.0)
    assert AP.axis_error_deg(0.0, 171.3) == pytest.approx(8.7, abs=1e-6)
