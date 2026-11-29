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
    off = SEL.select(table, tags, flags={"ship_hero_scale": False}, usage_rules={})
    assert "speed_proportional_wakes" not in off
    on = SEL.select(table, tags, flags={"ship_hero_scale": True}, usage_rules={})
    assert "speed_proportional_wakes" in on
    assert "asset_height_shadow" in off


def test_selector_tu95_on_missile_and_drone_not_ships_alone():
    table = SEL.load()
    route = SEL.select(table, ["modern_geo", "moving_asset"], usage_rules={})
    assert "asset_tu95_motion" not in route
    strike = SEL.select(table, ["modern_geo", "explosion", "missile", "drone"], usage_rules={})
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


def test_selector_ident_tag_only_with_proper_name():
    table = SEL.load()
    tags = ["modern_geo", "moving_asset", "ident_asset"]
    # Without learned-file fire (empty rules) YAML fallback still honors the flag.
    off = SEL.select(table, tags, flags={"has_proper_name": False}, usage_rules={})
    assert "ident_tag" not in off
    on = SEL.select(table, tags, flags={"has_proper_name": True}, usage_rules={})
    assert "ident_tag" in on


def test_predict_module_first_mention_and_skip_repeat():
    rules = {
        "modules": {
            "ident_zoom": {
                "always": False,
                "fire": [{"when": "first_mention", "n": 10, "rate": 0.7}],
                "skip": [{"when": "repeat_mention", "n": 10, "rate": 0.1}],
            }
        }
    }
    assert SEL.predict_module(rules, "ident_zoom", {"first_mentions": ["missile"]}) is True
    assert SEL.predict_module(rules, "ident_zoom", {"repeat_mentions": ["missile"]}) is False
    assert SEL.predict_module(rules, "ident_zoom", {}) is False


def test_ident_zoom_opportunities_timed_to_line():
    tok = SS.load()
    zoom = M.IdentZoom(tok, usage_rules={
        "always": [],
        "modules": {
            "ident_zoom": {
                "always": False,
                "apply": "episode_asset_intro_or_focus_with_learned_timing",
                "fire": [],
                "skip": [],
                "tokens": {"ident_zoom_in_s": 0.6, "ident_zoom_hold_s": 0.8,
                           "ident_zoom_out_s": 0.4, "ident_zoom_target_px": 180.0,
                           "ident_zoom_word_offset_s": 0.0,
                           "apply": "episode_asset_intro_or_focus_with_learned_timing"},
            }
        }
    })
    spec = {
        "assets": [
            {"id": "missile", "type": "missile", "script_keys": ["missile", "missiles"],
             "design_px": 96, "lonlat": [43.0, 13.0], "beat_id": "b05_attacks"},
            {"id": "drone", "type": "drone", "script_keys": ["drone", "drones"],
             "design_px": 72, "lonlat": [43.1, 13.1], "beat_id": "b05_attacks"},
            {"id": "galaxy", "type": "ship", "proper_name": "GALAXY LEADER",
             "script_keys": ["galaxy leader"], "design_px": 124, "lonlat": [42.2, 15.0], "beat_id": "b05b_galaxy"},
        ],
        "beats": [
            {"beat_id": "b05_attacks", "t_start": 20.0, "t_end": 26.0,
             "beat_type": "battle_or_chokepoint_flash",
             "narration": "the Houthis began firing missiles and drones at merchant ships",
             "tags": ["modern_geo", "explosion", "missile", "drone"],
             "focus_assets": ["missile", "drone"], "focus_bbox": [40, 11, 46, 17]},
            {"beat_id": "b05b_galaxy", "t_start": 27.0, "t_end": 33.0,
             "beat_type": "battle_or_chokepoint_flash",
             "narration": "One car carrier, the Galaxy Leader, was even hijacked",
             "tags": ["modern_geo", "ident_asset", "moving_asset"],
             "focus_assets": ["galaxy"], "focus_bbox": [41, 14, 43, 16]},
            {"beat_id": "b08_cape", "t_start": 40.0, "t_end": 46.0,
             "beat_type": "route_or_corridor",
             "narration": "they sailed all the way around Africa, past the Cape of Good Hope.",
             "tags": ["modern_geo", "moving_asset"]},
        ],
    }
    ops = zoom.opportunities(spec)
    ids = {o.asset_id for o in ops}
    # PR #25 review (user 2026-11-29): a beat whose subject is an attack cluster does not
    # mount a hero zoom on one projectile — the cluster carries the shot, so the hull focus
    # (galaxy) still gets its zoom and the missiles/drones do not.
    assert "missile" not in ids
    assert "drone" not in ids
    assert "galaxy" in ids
    for o in ops:
        assert o.line_t0 - 1e-6 <= o.t0 <= o.line_t1
        assert o.t_hold1 <= o.line_t1 + 0.05
        assert o.t_hold1 - o.t_hold0 >= 0.35
    # the attack beat itself is left to its cluster (no ident ops at all)
    assert [o for o in ops if o.beat_id == "b05_attacks"] == []
    # cape has no first-mention object, so no ident zoom
    assert all(o.beat_id != "b08_cape" for o in ops)


def test_ident_zoom_prefers_magnitude_over_blob_target_px():
    """Blob-detector target_px is land, not icons; use learned camera magnitude."""
    tok = {"camera": {"zoom_pct_s_p90": 73.5, "ident_zoom_factor": 1.534}}
    zoom = M.IdentZoom(tok, usage_rules={
        "always": [],
        "modules": {
            "ident_zoom": {
                "always": False,
                "apply": "episode_asset_intro_or_focus_with_learned_timing",
                "tokens": {
                    "ident_zoom_in_s": 0.6, "ident_zoom_hold_s": 0.6,
                    "ident_zoom_out_s": 0.4, "ident_zoom_target_px": 261.0,
                    "ident_zoom_magnitude": 1.534, "ident_zoom_word_offset_s": 0.0,
                    "apply": "episode_asset_intro_or_focus_with_learned_timing",
                },
            }
        }
    })
    # A hull, not an attack FX: the size-driven rule is what this test covers, and a
    # projectile would now be left to its cluster (PR #25 review §1.6).
    spec = {
        "assets": [{"id": "hull", "type": "ship", "script_keys": ["ships"],
                    "design_px": 96, "lonlat": [43.0, 13.0]}],
        "beats": [{"beat_id": "b05", "t_start": 0.0, "t_end": 6.0,
                   "narration": "ships passing", "tags": ["moving_asset"],
                   "focus_assets": ["hull"]}],
    }
    ops = zoom.opportunities(spec)
    assert len(ops) == 1
    assert abs(ops[0].factor - 1.534) < 1e-6
    assert abs(ops[0].target_px - 96 * 1.534) < 1e-6


def test_ident_zoom_generic_type_stays_on_staged_beat():
    """A later cape ship must not ident-zoom on an earlier generic 'ships' line."""
    tok = {"camera": {"zoom_pct_s_p90": 73.5, "ident_zoom_factor": 1.534}}
    zoom = M.IdentZoom(tok, usage_rules={
        "always": [],
        "modules": {"ident_zoom": {
            "always": False,
            "apply": "episode_asset_intro_or_focus_with_learned_timing",
            "tokens": {"ident_zoom_in_s": 0.6, "ident_zoom_hold_s": 0.6,
                       "ident_zoom_out_s": 0.3, "ident_zoom_magnitude": 1.534,
                       "ident_zoom_word_offset_s": 0.0,
                       "apply": "episode_asset_intro_or_focus_with_learned_timing"},
        }},
    })
    spec = {
        "assets": [
            {"id": "asia_container", "type": "ship", "script_keys": ["ship", "ships", "vessel"],
             "design_px": 108, "lonlat": [41.5, 15.8], "beat_id": "b02_route"},
            {"id": "cape_container", "type": "ship", "script_keys": ["ship", "ships", "vessel"],
             "design_px": 98, "lonlat": [18.5, -34.3], "beat_id": "b08_cape"},
            {"id": "galaxy_tanker", "type": "ship", "proper_name": "GALAXY LEADER",
             "script_keys": ["galaxy leader", "car carrier"],
             "design_px": 124, "lonlat": [42.2, 15.0], "beat_id": "b05b_galaxy"},
        ],
        "beats": [
            {"beat_id": "b02_route", "t_start": 5.0, "t_end": 11.0,
             "narration": "Ships coming from Asia pass Saudi Arabia, then squeeze through Bab el-Mandeb.",
             "tags": ["modern_geo", "moving_asset"]},
            {"beat_id": "b05b_galaxy", "t_start": 12.0, "t_end": 18.0,
             "narration": "One car carrier, the Galaxy Leader, was even hijacked.",
             "tags": ["modern_geo", "ident_asset"], "focus_assets": ["galaxy_tanker"]},
            {"beat_id": "b08_cape", "t_start": 19.0, "t_end": 25.0,
             "narration": "they sailed all the way around Africa, past the Cape of Good Hope.",
             "tags": ["modern_geo", "moving_asset"]},
        ],
    }
    ops = zoom.opportunities(spec)
    ids = [o.asset_id for o in ops]
    assert "asia_container" in ids
    assert "galaxy_tanker" in ids
    assert "cape_container" not in ids


def test_ident_zoom_size_driven_and_tracks_path():
    tok = {"camera": {"zoom_pct_s_p90": 73.5, "ident_zoom_size_driven": True,
                      "ident_zoom_target_source": "peak_icon", "ident_zoom_target_px": 200.0}}
    zoom = M.IdentZoom(tok, usage_rules={
        "always": [],
        "modules": {"ident_zoom": {
            "always": False,
            "apply": "episode_intro_or_focus_or_learned_model",
            "tokens": {"ident_zoom_in_s": 0.6, "ident_zoom_hold_s": 0.6,
                       "ident_zoom_out_s": 0.3, "ident_zoom_target_px": 200.0,
                       "ident_zoom_size_driven": True,
                       "ident_zoom_target_source": "peak_icon",
                       "ident_zoom_word_offset_s": 0.0,
                       "apply": "episode_intro_or_focus_or_learned_model"},
        }},
    })
    spec = {
        "assets": [{"id": "hull", "type": "ship", "script_keys": ["ships"],
                    "design_px": 80, "lonlat": [42.0, 14.9], "beat_id": "b05",
                    "path": [[41.0, 15.5], [42.0, 14.9]], "path_t0": 0.5, "path_t1": 2.0}],
        "beats": [{"beat_id": "b05", "t_start": 0.0, "t_end": 8.0,
                   "narration": "ships passing", "tags": ["moving_asset"],
                   "focus_assets": ["hull"]}],
    }
    ops = zoom.opportunities(spec)
    assert len(ops) == 1
    assert abs(ops[0].factor - (200.0 / 80.0)) < 1e-6
    assert abs(ops[0].target_px - 200.0) < 1e-6
    assert ops[0].path and len(ops[0].path) == 2
    mid = 0.5 * (ops[0].t0 + ops[0].t1)
    assert zoom.covers("hull", mid)
    assert not zoom.covers("drone", mid)
    assert not zoom.covers("missile", ops[0].t1 + 1.0)
