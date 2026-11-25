from __future__ import annotations

import style_system as SS
import modules as M
import selector as SEL


def test_wake_off_below_hero_token():
    tok = SS.load()
    assert tok["motion"]["wake_hero_min_px"] == 200.0
    assert M.wake_enabled(tok, 108.0) is False
    assert M.wake_enabled(tok, 124.0) is False
    assert M.wake_enabled(tok, 200.0) is True
    assert M.wake_enabled(tok, 320.0) is True


def test_selector_wake_only_when_hero_scale():
    table = SEL.load()
    tags = ["modern_geo", "moving_asset"]
    off = SEL.select(table, tags, flags={"ship_hero_scale": False})
    assert "speed_proportional_wakes" not in off
    on = SEL.select(table, tags, flags={"ship_hero_scale": True})
    assert "speed_proportional_wakes" in on
    assert "asset_height_shadow" in off


def test_selector_tu95_on_missile_and_drone_not_ships_alone():
    table = SEL.load()
    route = SEL.select(table, ["modern_geo", "moving_asset"])
    assert "asset_tu95_motion" not in route
    strike = SEL.select(table, ["modern_geo", "explosion", "missile", "drone"])
    assert "asset_tu95_motion" in strike
    assert "fx_explosion_no_shake" in strike


def test_tu95_pose_curve_bank_and_hero_scale():
    tok = SS.load()
    flight = M.Tu95Motion(tok)
    p0, p1 = (100.0, 900.0), (700.0, 900.0)
    t0, t1 = 1.0, 2.4
    a = flight.pose(t0, t0, t1, p0, p1)
    assert abs(a.xy[0] - p0[0]) < 2
    assert a.scale == tok["motion"]["tu95_hero_scale"]
    mid = flight.pose(t0 + 0.20, t0, t1, p0, p1)  # mid-transit (hold is at the end)
    # bulge is perpendicular (up or down), not on the chord
    assert abs(mid.xy[1] - 900.0) > 8
    assert mid.bank_deg != 0.0
    end = flight.pose(t1, t0, t1, p0, p1)
    assert abs(end.xy[0] - p1[0]) < 3
    assert end.scale == tok["motion"]["tu95_cruise_scale"]
    assert end.phase == "ident"
    assert end.speed_frac == 0.0


def test_explosion_caps_at_three_and_no_shake():
    tok = SS.load()
    fx = M.ExplosionSequence(tok)
    assert fx.allow(0) and fx.allow(2) and not fx.allow(3)
    assert M.camera_shake_offset(tok) == (0.0, 0.0)


def test_landmark_and_medallion_noop_without_license_or_mesh():
    tok = SS.load()
    from PIL import Image
    ov = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    assert M.draw_landmark_3d(ov, None, "landmark_x", 500, 900, tok, has_mesh=False) is False
    assert M.draw_medallion(ov, None, 500, 900, tok, licensed=False) is False
    assert M.draw_medallion(ov, "/no/such/portrait.png", 500, 900, tok, licensed=True) is False
