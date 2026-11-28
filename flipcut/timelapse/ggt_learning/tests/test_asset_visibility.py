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
    assert vis["floor_by_class"]["air"]["min_px"] >= 80.0
    assert vis["separate"]["rim_px"] > 0 and vis["separate"]["halo_px"] > 0
    assert vis["flow"]["heading_arrow"]["len_frame_frac_max"] <= 0.30
    assert vis["qc"]["min_delta_l"] > 0
    for cls in ("ocean_liner", "air"):
        assert "measured" in vis["floor_by_class"][cls]["source"]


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


def test_readable_mode_keeps_a_hull_readable_over_open_water():
    # tight zoom + 1 km nominal channel: geo length blows past 3x the channel, but the centre
    # is open water and the footprint is mostly water, so the hull keeps its readable size.
    vp = VW.VesselPlacement(VW.load_table(), _StubGrid(1.0, 0.2, land=False), span_fn=lambda t: 6.0)
    rec = vp.solve("ship", "container", -79.9, 9.3, 0.0, 96.0, min_px=96.0)
    assert rec["mode"] == "readable"
    assert rec["px"] == pytest.approx(96.0)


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


def test_flow_gate_fails_when_a_ship_sails_without_an_arrow():
    recs = [{"id": "s", "type": "container_ship", "t": 1.0, "px": 120.0, "mode": "geo"}]
    res = _gate_groups(recs, heading=[])
    assert res["G-ASSET-FLOW"]["status"] == "FAIL"
    assert "vacuous" in res["G-ASSET-FLOW"]["detail"]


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
