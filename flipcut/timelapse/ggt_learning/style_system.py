#!/usr/bin/env python3
"""Single style-token bag for every map, asset, FX, and typography module.

Modules must read only these tokens (plus the current frame's camera / asset
transform). Per-beat hex colours, speeds, or easing constants are not allowed
in renderers. Values come from presets, rules.yaml, learned_coverage.json,
learned_usage_rules.json, learned_ident_zoom.json, kept_ours, and Coggnize
premium candidates (applied only when the selector says they fit).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import yaml

import learned_audit as LA
import grammar_ssot as GS

HERE = Path(__file__).resolve().parent


def exp_out(u: float, k: float = 0.75) -> float:
    u = max(0.0, min(1.0, float(u)))
    return 1.0 - math.exp(-k * 4.0 * u) / (1.0 - math.exp(-k * 4.0) or 1e-9) if k else u


def ease_in_out(u: float) -> float:
    u = max(0.0, min(1.0, float(u)))
    return 0.5 * (1.0 - math.cos(math.pi * u))


def min_jerk(u: float) -> float:
    """Flash-Hogan minimum-jerk; zero velocity and acceleration at both ends."""
    u = max(0.0, min(1.0, float(u)))
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text()) if path.exists() else {}


def load(root: Path | None = None) -> dict:
    """Build the token dict. Safe to call once per render."""
    root = Path(root) if root else HERE
    presets = _load_json(root / "geoglobetales_presets.json")
    rules = _load_yaml(root / "rules.yaml") or {}
    learned = _load_json(root / "learned_coverage.json")
    usage = _load_json(root / "learned_usage_rules.json")
    ident_zoom = _load_json(root / "learned_ident_zoom.json")
    refs = _load_json(root / "best_reference_examples.json")
    cog = _load_json(root / "coggnize_premium_candidates.json")
    learned_text = LA.track("learned_text_styles", _load_json(root / "learned_text_styles.json"))
    learned_attack = _load_json(root / "learned_attack_effects.json")
    learned_vessel = _load_json(root / "learned_vessel_water.json")
    learned_asset = _load_json(root / "learned_asset_placement.json")
    learned_extras = _load_json(root / "learned_reference_extras.json")
    learned_rhythm = LA.track("learned_rhythm", _load_json(root / "learned_rhythm.json"))
    # Design / motion / audio / narrative grammar (learned_grammar.json). The bytes that used to be
    # hand-copied into this file below are now read from this table, so a re-measurement moves both
    # the renderer and the QC gate at once.
    grammar = GS.tracked(root)
    # The measured flag / pin / ring / focus grammar of the reference corpus. The projector
    # (ggt_flag_callout_visual.json) is the primary measurement; learned_grammar.json carries
    # the same numbers as named rules, so a re-measurement moves the renderer and its gate.
    flag_callout = _load_json(root / "ggt_flag_callout_visual.json")

    def g(rule_id: str, default=None):
        return GS.value(grammar, rule_id, default)
    cam = (presets.get("camera_policy") or {})
    qc = (presets.get("qc_thresholds") or {})
    typ_rules = (rules.get("typography") or rules.get("qc_thresholds") or {})
    lab = rules.get("label_visibility") or {}
    cap_lab = (qc.get("caption_and_labels") or {})
    cap_top = float((cap_lab.get("caption_1080p_y_range") or [1340, 1465])[0])
    # typography shadow used by render_event_test
    tokens = {
        "schema": "flipcut.style_system/1.0",
        "episode_type": "modern_geo_route",
        "kept_ours": (refs.get("kept_ours") or {}).get("items") or {},
        "typography": {
            "min_dwell_s": float((rules.get("qc_thresholds") or {}).get("min_label_dwell_s")
                                 or typ_rules.get("min_label_dwell_s") or 1.0),
            # Label placement / lifetime (rules.yaml label_visibility -> modules.LabelSmoother,
            # qc_labels_region). Values describe the GGT label band, not a per-episode constant.
            "flicker_gap_s": float(lab.get("flicker_gap_s") or 0.6),
            "edge_margin_px": float(lab.get("edge_margin_px") or 12.0),
            "clamp_max_px": float(lab.get("clamp_max_px") or 60.0),
            "caption_top_px": cap_top,
            "caption_clear_px": float(lab.get("caption_clear_px") or 8.0),
            "anchor_drift_max_px": float(lab.get("anchor_drift_max_px") or 40.0),
            "number_drift_max_px": float(lab.get("number_drift_max_px") or 96.0),
            "drift_px_per_frame": float(lab.get("drift_px_per_frame") or 4.0),
            "anchor_freeze_px": float(lab.get("anchor_freeze_px") or 6.0),
            "line_obstacle_px": float(lab.get("line_obstacle_px") or 10.0),
            "edge_ink_penalty": float(lab.get("edge_ink_penalty") if lab.get("edge_ink_penalty") is not None else 1.0),
            "leader_trigger_px": float(lab.get("leader_trigger_px") if lab.get("leader_trigger_px") is not None else 36.0),
            "leader_reach_px": float(lab.get("leader_reach_px") if lab.get("leader_reach_px") is not None else 120.0),
            "leader_gap_px": float(lab.get("leader_gap_px") if lab.get("leader_gap_px") is not None else 8.0),
            "label_gap_px": float(lab.get("label_gap_px") if lab.get("label_gap_px") is not None else 16.0),
            "settle_pan_h_s": float(lab.get("settle_pan_h_s")
                                    or ((cam.get("pan_h_s_median_range") or [0.0, 0.1002])[-1])),
            "max_speed_px_s": float(lab.get("max_speed_px_s") or 406.08),
            "ident_hold_overflow_s": float(lab.get("ident_hold_overflow_s") or 0.4),
            "max_labels": int((cam.get("qc_bounds") or {}).get("max_labels_on_screen") or 4),
            "shadow_offset": (2, 3),
            "stroke_px_label": 2,
            "stroke_px_number": 3,
            # Measured map-number cap (rules.yaml typography.map_number_cap_h_px_1080).
            # Narration hero figures (a comparison, a period) are set at this size.
            "map_number_cap_h_px": float(typ_rules.get("map_number_cap_h_px_1080") or 80.0),
            "appear_fade_s": 0.20,          # GGT: cut-sync or fade <=0.25s, no slide-on
            "exit_fade_s": 0.20,
            "collision_hop_s": 0.35,        # eased reposition; min_jerk
            "collision_hysteresis_px": 10.0,
            "callout_dy": -60.0,            # ident tag preferred offset (px)
            "callout_gap_px": float(lab.get("callout_gap_px") or 14.0),
            "callout_on_screen_margin": 24.0,
            "follow_offset_p95_max_px": 2.0,
            "jerk_fail_px_s3": 18000.0,     # camera-compensated bbox jerk @1080
            "ident_tag_requires_proper_name": True,
            "generic_type_names": [
                "missile", "missiles", "drone", "drones", "tanker", "tankers",
                "container ship", "container", "aircraft", "ship", "ships",
                "fighter", "bomber", "jet", "jets", "plane", "planes",
            ],
        },
        "motion": {
            "easing": "exp_out",
            "easing_k": float((cam.get("easing_curve_shape") or {}).get("k") or 0.75),
            "ident_hold_s": 1.0,            # inside 0.8-1.2 GGT ident window
            "ident_hold_s_bounds": [0.8, 1.2],
            "ident_crawl_frac": 0.07,       # fraction of the path during the hold
            "ident_speed_max_px_s": 28.0,   # almost-stopped during ident
            # First-order speed ramp between ident and cruise (PR #25 §2 motion feedback):
            # the measured settle window, not a per-episode constant.
            "speed_tau_s": float(((learned_rhythm.get("motion") or {}).get("speed_tau_s")) or 0.4),
            # Placeholder until RFJ / corpus residual is folded in; load() overwrites
            # from learned_coverage if present.
            "asset_speed_px_s_p90": float(
                ((learned.get("motion") or {}).get("asset_speed_px_s_p90")) or 220.0
            ),
            "enter_exit_easing": "exp_out",
            "scale_as_perspective": True,   # Coggnize Tu-95 language, mild on ships
            "contact_shadow": True,
            "no_sprite_scale_pop": True,
            "no_teleport": True,
            # Wake is off by default. Only a close-zoom / hero-scale ship
            # (on-screen length >= this token) turns the wake module on.
            "wake_default": False,
            "wake_hero_min_px": 200.0,
            # Coggnize Tu-95 language (aircraft, missiles, drones)
            "tu95_bank_max_deg": 18.0,
            "tu95_curve_bulge": 0.18,
            "tu95_hero_scale": 1.35,
            "tu95_cruise_scale": 1.00,
            "tu95_hero_s": 0.80,
            "tu95_lift_px": 28.0,
        },
        "camera": {
            "hold_min_s": float((cam.get("qc_bounds") or {}).get("hold_min_s") or 0.5),
            "zoom_pct_s_p90": float((cam.get("qc_bounds") or {}).get("zoom_pct_s_p90_upper_bound") or 73.5),
            "pan_h_s_p90": float((cam.get("qc_bounds") or {}).get("pan_h_s_p90_upper_bound") or 0.376),
            "ident_zoom_s": 1.0,
            "ident_zoom_factor": 1.18,
            "no_shake_on_fx": True,         # Coggnize Tsar / GGT typography stay locked
        },
        "route": {
            "carryover_alpha": float((rules.get("route_policy") or {}).get("carryover_alpha") or 0.25),
            "carryover_max_beats": int((rules.get("route_policy") or {}).get("carryover_max_beats") or 3),
        },
        "region": {
            "default_border_px": 3.0,
            "emphasis_stroke_mult": 2.4,
            "glow_color": (248, 244, 230, 200),   # GGT white/cream, not Coggnize gold
            "glow_width_px": 7.0,
            "wash_color_bgr": (162, 134, 56),     # pale cream-orange (modern_geo)
            "wash_alpha": 0.22,
            "inner_wash_alpha": 0.32,
            "appear_s": 0.55,                     # 0.4-0.8 measured window
            "appear_s_bounds": [0.4, 0.8],
            "mute_dv": -12,                       # historical_war only
            "flag_fill": False,                   # modern_geo: omit
        },
        "color": {
            "grade_temp_br": float((learned.get("color") or {}).get("temp_br_p50") or 4.7),
            "grade_sat_scale": 1.0,
            "grade_contrast": 1.0,
            "shadow_dir": (2, 3),                 # above-front / south contact
            "shadow_alpha": 0.42,
            "shadow_blur_px": 4.0,
            "height_shadow_scale": 0.35,
            "no_neon": True,
            "neon_frac_fail": 0.012,
            "tone_delta_v_fail": 42.0,
            "tone_delta_s_fail": 55.0,
        },
        "fx": {
            "explosion_shake": False,
            "flash_s": 0.18,
            "shock_ring_s": 0.45,
            "smoke_s": 1.8,
            "max_concurrent_explosions": 3,
            "lock_typography_during_flash": True,
        },
        "audio": {
            "sfx_on_cuts_and_impacts": True,
            "music_duck_db": -8.0,
            "align_whoosh_to_beat_cut": True,
        },
        "premium": {
            "apply_coggnize": True,               # selector still gates each module
            "medallion_requires_licensed_person": True,
            "landmark_3d_requires_mesh": True,
        },
        "ggt": {
            "chokepoint_ring": g("visual.region.chokepoint_ring", {
                "style": "range ring", "rings": [1, 2], "radii_km": [250, 500],
                "rgba": [240, 191, 100, 150], "width_px": 1.2, "dash": [6, 6],
                "pulse": {"period_s": 2.4, "alpha_range": [0.25, 0.55]}}),
            "focus_dim": g("visual.palette.focus_dim", {"d_v": -0.08, "feather_px": 26}),
            "hatch": g("visual.region.hatch", {"style": "diagonal hatch",
                                                "rgba": [226, 74, 60, 70],
                                                "spacing_px": 7, "angle_deg": 45}),
            "pins": flag_callout.get("pins") or {},
            "ident_tag": {
                # ggt_flag_callout_visual.json fast_object_identification:
                # "first appearance of a type: 1.0-1.5s short name tag + brief sprite scale
                #  pop; omit on repeats of the same type"
                "hold_s": 1.3,
                "hold_bounds_s": [1.0, 1.5],
                "sprite_pop_peak": 1.12,
                "sprite_pop_s": 0.30,
                "omit_on_repeat": True,
                "allow_type_name": True,
                "source": "ggt_flag_callout_visual.json fast_object_identification",
            },
        },
        "text_styles": learned_text,
        "attack_effects": learned_attack,
        "vessel_water": learned_vessel,
        "asset_placement": learned_asset,
        "reference_extras": learned_extras,
        "rhythm": learned_rhythm,
        "sources": {
            "learned_coverage": str(root / "learned_coverage.json"),
            "learned_text_styles": str(root / "learned_text_styles.json"),
            "learned_attack_effects": str(root / "learned_attack_effects.json"),
            "learned_vessel_water": str(root / "learned_vessel_water.json"),
            "learned_asset_placement": str(root / "learned_asset_placement.json"),
            "learned_reference_extras": str(root / "learned_reference_extras.json"),
            "learned_rhythm": str(root / "learned_rhythm.json"),
            "learned_usage_rules": str(root / "learned_usage_rules.json"),
            "learned_ident_zoom": str(root / "learned_ident_zoom.json"),
            "presets": str(root / "geoglobetales_presets.json"),
        },
    }
    iz_tokens = (ident_zoom.get("tokens") or
                 ((usage.get("modules") or {}).get("ident_zoom") or {}).get("tokens") or {})
    cam = tokens["camera"]
    # Overlay measured ident-zoom tokens; keep the existing keys if a value is missing.
    if iz_tokens.get("ident_zoom_in_s") is not None:
        cam["ident_zoom_s"] = float(iz_tokens["ident_zoom_in_s"])
        cam["ident_zoom_in_s"] = float(iz_tokens["ident_zoom_in_s"])
    if iz_tokens.get("ident_zoom_hold_s") is not None:
        cam["ident_zoom_hold_s"] = float(iz_tokens["ident_zoom_hold_s"])
    if iz_tokens.get("ident_zoom_out_s") is not None:
        cam["ident_zoom_out_s"] = float(iz_tokens["ident_zoom_out_s"])
    if iz_tokens.get("ident_zoom_target_px") is not None:
        cam["ident_zoom_target_px"] = float(iz_tokens["ident_zoom_target_px"])
    if iz_tokens.get("ident_zoom_magnitude") is not None:
        cam["ident_zoom_factor"] = float(iz_tokens["ident_zoom_magnitude"])
    if iz_tokens.get("ident_zoom_size_driven") is not None:
        cam["ident_zoom_size_driven"] = bool(iz_tokens["ident_zoom_size_driven"])
    if iz_tokens.get("ident_zoom_target_source") is not None:
        cam["ident_zoom_target_source"] = str(iz_tokens["ident_zoom_target_source"])
    if iz_tokens.get("ident_zoom_word_offset_s") is not None:
        cam["ident_zoom_word_offset_s"] = float(iz_tokens["ident_zoom_word_offset_s"])
    # defaults if the learned file is not on disk yet
    cam.setdefault("ident_zoom_in_s", float(cam.get("ident_zoom_s") or 1.0))
    cam.setdefault("ident_zoom_hold_s", 0.8)
    cam.setdefault("ident_zoom_out_s", 0.6)
    cam.setdefault("ident_zoom_target_px", 180.0)
    cam.setdefault("ident_zoom_word_offset_s", 0.0)
    tokens["usage_rules"] = usage
    tokens["grammar"] = grammar
    # --- grammar-backed tokens (same values the renderer used before, now single-sourced) ------
    g_fade = g("motion.appear_fade", {}) or {}
    tokens["typography"]["appear_fade_s"] = float(g_fade.get("appear_fade_s") or 0.2)
    tokens["typography"]["exit_fade_s"] = float(g_fade.get("exit_fade_s") or 0.2)
    g_density = g("narrative.density", {}) or {}
    tokens["typography"]["max_labels"] = int(g_density.get("max_labels_on_screen") or 4)
    g_lead = g("visual.typography.leader", {}) or {}
    tokens["typography"]["leader_trigger_px"] = float(g_lead.get("trigger_px") or 36.0)
    tokens["typography"]["leader_reach_px"] = float(g_lead.get("reach_px") or 120.0)
    tokens["typography"]["leader_gap_px"] = float(g_lead.get("gap_px") or 8.0)
    g_ease = g("motion.easing", {}) or {}
    tokens["motion"]["easing"] = g_ease.get("type") or "exp_out"
    tokens["motion"]["easing_k"] = float(g_ease.get("k") or 0.75)
    g_ident = g("motion.ident_hold", {}) or {}
    tokens["motion"]["ident_hold_s"] = float(g_ident.get("ident_hold_s") or 1.0)
    tokens["motion"]["ident_hold_s_bounds"] = list(g_ident.get("bounds") or [0.8, 1.2])
    tokens["motion"]["ident_speed_max_px_s"] = float(g_ident.get("ident_speed_max_px_s") or 28.0)
    g_mix = g("audio.mix", {}) or {}
    tokens["audio"]["music_duck_db"] = float(g_mix.get("music_duck_db") or -8.0)
    tokens["audio"]["true_peak_db_max"] = float(g_mix.get("true_peak_db_max") or -1.0)
    g_props = {k: g(f"visual.props.{k}") for k in ("readable_px", "hero_pct", "heading")}
    tokens["asset_scale"] = {
        "readable_px_min": g_props["readable_px"],
        "hero_max_pct_fh": g_props["hero_pct"],
        "heading": dict(g_props["heading"]) if isinstance(g_props["heading"], dict) else g_props["heading"],
    }
    tokens["accent_hex"] = g("visual.typography.accent_hex") or "#FFC93C"
    # Measured plate look (dark navy briefing): the grade that turns a raw hillshade into the
    # reference's plate. Read by ggt_level.satellite_look from the same table qc_grammar uses.
    tokens["plate_look"] = dict(g("visual.plates.satellite", {}) or {})
    tokens["hatch"] = dict(g("visual.region.hatch", {}) or {})
    tokens["glow_rim"] = dict(g("visual.region.glow_rim", {}) or {})
    tokens["palette_samples"] = dict(g("visual.palette.samples", {}) or {})
    # Narration -> visual placement offsets (rules.yaml narration_visual). Layout only; the
    # selector and its renderer read them, so no per-episode offset lives in code (§9).
    tokens["narration_visual"] = {
        "layout": dict((rules.get("narration_visual") or {}).get("layout") or {})}
    return tokens


def look_for_episode_type(episode_type: str, tokens: dict | None = None) -> dict:
    """Look group names per learned table for one episode type (satellite / historical)."""
    t = tokens or load()
    out = {}
    for key, section in (("text", "text_styles"), ("asset", "asset_placement")):
        looks = (t.get(section) or {}).get("looks") or {}
        for name, g in looks.items():
            if episode_type in (g.get("episode_types") or []):
                out[key] = name
                break
        out.setdefault(key, "satellite" if "satellite" in looks else next(iter(looks), "satellite"))
    return out


def get(tokens: dict, dotted: str, default=None):
    cur: object = tokens
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur
