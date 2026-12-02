#!/usr/bin/env python3
"""Build the learned tables for the five FlipCut bot requests (2026-11-27).

The five request documents in ``flipcut/research/`` measured reference videos that are
not committed to the repository. Their measured numbers are transcribed here once,
with the document + section they come from, and written into five JSON tables. The
renderers read ONLY the JSON tables, never these constants, so a later re-measurement
(``measure_reference_extras.py`` / ``measure_text_typography.py`` with the reference
MP4s present) can overwrite a row without touching drawing code.

Run:  python3 build_learned_bot_requests.py [--check]
      --check exits 1 when a committed table differs (byte-exact regeneration gate).

Provenance values
  measured            measured in the request document, reference frame(s) cited
  measured_partial    measured, but a sub-item (duration/offset) was not closed
  proposal            no reference for this class; value derived from the nearest
                      verified row and marked as a proposal (never a red long vector)
  unmeasured          not measured anywhere; kept out of gates until filled
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REF_SUMMARY = HERE.parents[1] / "research" / "evidence" / "reference_extras" / "data" / "summary.json"


def _ref_duration() -> dict:
    """Episode length distribution of ALL measured references (never typed in here)."""
    d = json.loads(REF_SUMMARY.read_text())["groups"]["refs_all"]["duration_s"]
    return {k: d[k] for k in ("n", "p10", "median", "p90")}

SCHEMA_VERSION = "flipcut.learned_bot_requests/1.0"
DOC_ATTACK = "flipcut/research/pickle_request_asset_marking.md"
DOC_VESSEL = "flipcut/research/pickle_request_vessel_water.md"
DOC_TEXT = "flipcut/research/pickle_request_text_typography.md"
DOC_EXTRAS = "flipcut/research/pickle_request_reference_extras.md"
DOC_PLACEMENT = "flipcut/research/pickle_request_asset_marking.md §7–8"
DOC_ENDINGS = "flipcut/research/pickle_request_reference_extras.md §7–9"
DOC_PR25 = "flipcut/research/pickle_request_pr25_review_2026-11-29.md"

# ---------------------------------------------------------------- 1. attack effects
# Measured frames: GGT RFJhzBwVFSs t=13.0/13.4 s (Pearl Harbor gunfire), t=26.4 s
# (Midway), t=10.2–10.5 s (gold heading arrows), t=54.5–56 s (bombing flash);
# Coggnize LCHCTQCA7YY t=21–29.7 s (parachute bomb → flash). Request doc §2.
ATTACK_TYPES = {
    "fighter": {
        "status": "measured",
        "channels": ["ggt"],
        "view_note": "individual aircraft, varied noses, tracers ahead of the nose",
        "effects": [
            {
                "kind": "tracer",
                "len_px": {"min": 8.0, "p25": 10.0, "p50": 13.4, "p75": 18.6, "p90": 32.3, "max": 57.0},
                "width_px": {"min": 1.8, "p25": 3.0, "p50": 4.1, "p75": 5.9, "p90": 7.8, "max": 15.1},
                "tip_hex": "#FFF7DB",
                "body_rgb": [187, 192, 153],
                "dashes_per_burst": [2, 4],
                "burst_s": 2.3,
                "muzzle_offset_px": [6, 18],
                "heading": "attacker_to_target_short",
                "crosses_map": False,
            }
        ],
        "impact": {"kind": "flash_then_explosion", "start_lag_s": 0.0, "overlap_with_tracer": True,
                   "flash_s": 2.3, "explosion_growth": "12.6s 664px -> 13.5s 1331px -> 14.7s 188px"},
        "examples": ["ggt RFJhzBwVFSs t=13.0s", "ggt RFJhzBwVFSs t=13.4s", "ggt RFJhzBwVFSs t=26.4s"],
        "source": f"{DOC_ATTACK} §2.1",
    },
    "bomber": {
        "status": "measured_partial",
        "channels": ["ggt", "coggnize"],
        "effects": [
            {"kind": "impact_flash", "len_px": None, "width_px": None, "tip_hex": "#FFF3D0",
             "body_rgb": [255, 240, 200], "flash_s": 1.4, "muzzle_offset_px": None,
             "heading": "none", "crosses_map": False}
        ],
        "impact": {"kind": "explosion", "start_lag_s": 0.0, "overlap_with_tracer": True,
                   "flash_s": 1.4, "note": "no tracer; bomb released off-screen, flash on target"},
        "examples": ["ggt RFJhzBwVFSs t=54.5–56s (Hiroshima flash)",
                     "coggnize LCHCTQCA7YY t=28.3–29.7s (peak flash 1.4s)"],
        "source": f"{DOC_ATTACK} §2.3",
    },
    "cruise_missile": {
        "status": "proposal",
        "channels": [],
        "nearest_verified": "fighter",
        "effects": [
            {"kind": "short_trail", "len_px": {"min": 18.0, "p50": 34.0, "max": 70.0},
             "width_px": {"min": 2.0, "p50": 3.0, "max": 4.0}, "tip_hex": "#FFECC0",
             "body_rgb": [230, 220, 190], "dashes_per_burst": [2, 3], "burst_s": 1.2,
             "muzzle_offset_px": [10, 26], "heading": "attacker_to_target_short", "crosses_map": False}
        ],
        "impact": {"kind": "explosion", "start_lag_s": 0.0, "overlap_with_tracer": True, "flash_s": 0.6},
        "examples": [],
        "source": f"{DOC_ATTACK} §2.4/§4 — no modern missile in the allowed references",
    },
    "ballistic_missile": {
        "status": "proposal",
        "channels": [],
        "nearest_verified": "fighter",
        "effects": [
            {"kind": "short_trail", "len_px": {"min": 24.0, "p50": 48.0, "max": 90.0},
             "width_px": {"min": 2.0, "p50": 3.5, "max": 5.0}, "tip_hex": "#FFE9B8",
             "body_rgb": [220, 214, 196], "dashes_per_burst": [1, 2], "burst_s": 1.0,
             "muzzle_offset_px": [10, 30], "heading": "attacker_to_target_short", "crosses_map": False}
        ],
        "impact": {"kind": "explosion", "start_lag_s": 0.0, "overlap_with_tracer": True, "flash_s": 0.8},
        "examples": [],
        "source": f"{DOC_ATTACK} §2.4/§4 — no ballistic missile in the allowed references",
    },
    "drone": {
        "status": "proposal",
        "channels": [],
        "nearest_verified": "fighter",
        "effects": [
            {"kind": "short_trail", "len_px": {"min": 14.0, "p50": 26.0, "max": 52.0},
             "width_px": {"min": 2.0, "p50": 3.0, "max": 4.0}, "tip_hex": "#FFECC0",
             "body_rgb": [225, 218, 195], "dashes_per_burst": [2, 3], "burst_s": 1.0,
             "muzzle_offset_px": [8, 20], "heading": "attacker_to_target_short", "crosses_map": False}
        ],
        "impact": {"kind": "explosion", "start_lag_s": 0.0, "overlap_with_tracer": True, "flash_s": 0.5},
        "examples": [],
        "source": f"{DOC_ATTACK} §2.4/§4 — no FPV drone in the allowed references",
    },
    "naval_gun": {
        "status": "proposal", "channels": [], "nearest_verified": "fighter",
        "effects": [{"kind": "tracer", "len_px": {"min": 8.0, "p50": 15.0, "max": 40.0},
                     "width_px": {"min": 2.0, "p50": 4.0, "max": 8.0}, "tip_hex": "#FFF7DB",
                     "body_rgb": [190, 190, 150], "dashes_per_burst": [2, 3], "burst_s": 1.4,
                     "muzzle_offset_px": [8, 24], "heading": "attacker_to_target_short", "crosses_map": False}],
        "impact": {"kind": "explosion", "start_lag_s": 0.0, "overlap_with_tracer": True, "flash_s": 0.6},
        "examples": [], "source": f"{DOC_ATTACK} §2.4",
    },
    "artillery": {
        "status": "no_reference", "channels": [], "nearest_verified": "bomber",
        "effects": [{"kind": "impact_flash", "len_px": None, "width_px": None, "tip_hex": "#FFE9B8",
                     "body_rgb": [235, 220, 190], "flash_s": 0.5, "muzzle_offset_px": None,
                     "heading": "none", "crosses_map": False}],
        "impact": {"kind": "explosion", "start_lag_s": 0.0, "overlap_with_tracer": False, "flash_s": 0.5},
        "examples": [], "source": f"{DOC_ATTACK} §2.4 (no ground artillery in allowed refs)",
    },
    "tank": {
        "status": "no_reference", "channels": [], "nearest_verified": "bomber",
        "effects": [{"kind": "muzzle_flash", "len_px": None, "width_px": None, "tip_hex": "#FFE9B8",
                     "body_rgb": [235, 220, 190], "flash_s": 0.2, "muzzle_offset_px": None,
                     "heading": "turret_axis", "crosses_map": False}],
        "impact": {"kind": "explosion", "start_lag_s": 0.0, "overlap_with_tracer": False, "flash_s": 0.4},
        "examples": [], "source": f"{DOC_ATTACK} §2.4",
    },
    "submarine_torpedo": {
        "status": "no_reference", "channels": [], "nearest_verified": "fighter",
        "effects": [{"kind": "wake_trail", "len_px": {"min": 20.0, "p50": 40.0, "max": 90.0},
                     "width_px": {"min": 2.0, "p50": 3.0, "max": 5.0}, "tip_hex": "#EAF6FF",
                     "body_rgb": [220, 236, 244], "dashes_per_burst": [0, 0], "burst_s": 2.0,
                     "muzzle_offset_px": [4, 12], "heading": "attacker_to_target_short", "crosses_map": False}],
        "impact": {"kind": "explosion", "start_lag_s": 0.0, "overlap_with_tracer": True, "flash_s": 0.7},
        "examples": [], "source": f"{DOC_ATTACK} §2.4",
    },
    "none": {
        "status": "n/a", "channels": [], "effects": [],
        "impact": {"kind": "none"}, "examples": [],
        "source": "no attacker class resolved for the spec asset",
    },
}

ATTACK = {
    "schema": SCHEMA_VERSION,
    "kind": "learned_attack_effects",
    "generated_by": "build_learned_bot_requests.py",
    "source_docs": [DOC_ATTACK, DOC_VESSEL],
    "policy": {
        "long_range_red_vector": False,
        "max_visible_attack_marks": 2,
        "heading_equals_velocity": True,
        "heading_arrow_separate_from_attack": True,
        "forbidden": ["origin_to_target_long_vector", "baked_multi_unit_pack"],
        "unresolved_type_fallback": "nearest_verified",
        "unresolved_must_be_reported": True,
    },
    "types": ATTACK_TYPES,
    "type_keys": {
        "cruise missile": "cruise_missile", "cruise_missile": "cruise_missile", "missile": "cruise_missile",
        "ballistic": "ballistic_missile", "icbm": "ballistic_missile",
        "fpv": "drone", "drone": "drone", "uav": "drone",
        "fighter": "fighter", "jet": "fighter", "interceptor": "fighter",
        "bomber": "bomber", "bomb": "bomber",
        "artillery": "artillery", "howitzer": "artillery", "mlrs": "artillery",
        "tank": "tank", "armor": "tank",
        "submarine": "submarine_torpedo", "torpedo": "submarine_torpedo",
        "naval gun": "naval_gun", "warship": "naval_gun", "destroyer": "naval_gun",
    },
    "heading_arrow": {
        "status": "measured",
        "shaft_width_px": [10.5, 10.8],
        "len_px_min": 199.0,
        "len_frame_frac_max": 0.30,
        "color_hex": ["#B99F6D", "#BDA26E"],
        "draw_on_s": [0.7, 1.1],
        "tail_offset_px": [40, 70],
        "examples": ["ggt RFJhzBwVFSs t=10.2s", "ggt RFJhzBwVFSs t=10.5s"],
        "source": f"{DOC_ATTACK} §2.2",
    },
    "impact": {
        "status": "measured",
        "flash_rgb": [255, 247, 219],
        "explosion_s": {"min": 2.3, "max": "unmeasured_upper", "note": "Midway still burning at sample end"},
        "ring_s": 0.45,
        "shake": False,
        "source": f"{DOC_ATTACK} §2.1/§2.3",
    },
    "qc": {
        "max_red_long_vector_px": 80.0,
        "red_dominance": 70,
        "tracer": {"len_px": [8.0, 70.0], "width_px": [2.0, 16.0]},
        "heading_shaft_px": [8.0, 16.0],
        "denominator_min": 1,
    },
}

# ---------------------------------------------------------------- 2. vessel water
VESSEL = {
    "schema": SCHEMA_VERSION,
    "kind": "learned_vessel_water",
    "generated_by": "build_learned_bot_requests.py",
    "source_docs": [DOC_VESSEL, DOC_ATTACK],
    "classes": {
        "ocean_liner": {
            "examples": ["container", "tanker", "vlcc", "carrier", "battleship"],
            "allowed": ["ocean", "strait", "canal_system"],
            "forbidden": ["river", "small_lake", "land"],
            "note": "Gatun / Great Bitter Lake are part of the canal system and allowed",
        },
        "medium": {
            "examples": ["frigate", "destroyer", "coastal_freighter"],
            "allowed": ["ocean", "strait", "canal_system", "wide_estuary"],
            "forbidden": ["small_river", "narrow_canal", "land"],
        },
        "small_craft": {
            "examples": ["patrol_boat", "barge", "ferry"],
            "allowed": ["river", "canal_system", "lake", "coastal"],
            "forbidden": ["land", "channel_narrower_than_beam"],
        },
        "submarine": {
            "examples": ["submarine"],
            "allowed": ["ocean", "strait", "canal_system"],
            "forbidden": ["land"],
        },
        "building": {
            "examples": ["shipyard_hull"],
            "allowed": ["land", "drydock"],
            "requires_spec_flag": ["shipbuilding", "drydock", "port_construction"],
        },
    },
    "waterways": {
        "ocean": {"nominal_width_km": [40.0, 10000.0], "source": "open sea"},
        "strait": {"nominal_width_km": [5.0, 200.0], "source": "NE coastline raster"},
        "canal": {"nominal_width_km": [0.03, 0.30], "source": "NE rivers_lake_centerlines featurecla Canal/River on the Panama-Suez corridors"},
        "lake_centerline": {"nominal_width_km": [10.0, 24.0], "source": "Gatun / Great Bitter nominal widths"},
        "river": {"nominal_width_km": [0.05, 1.5], "source": "NE river centerline class"},
        "small_lake": {"nominal_width_km": [1.0, 10.0], "source": "NE lake centerline class"},
    },
    "route_snap": {
        "sample_km": 2.0,
        "ocean_tolerance_km": 4.0,
        "max_land_km": 4.0,
        "grid_deg": 0.03,
        "grid_note": "0.03 deg ~ 3.3 km cell; the tolerance is one raster cell + rounding, "
                     "the request's 2 km is below this raster's resolution",
        "smooth_passes": 2,
        "snap_waterways": ["ocean", "strait", "canal", "lake_centerline"],
        "snap_waterways_small_craft": ["ocean", "strait", "canal", "lake_centerline", "river", "small_lake"],
        "land_penalty": True,
    },
    "placement": {
        "center_on_water": True,
        "max_footprint_land_frac": 0.30,
        "readable_max_land_frac": 0.60,
        "readable_max_geo_over_channel": 6.0,
        "readable_center_must_be_open_water": True,
        "readable_max_geo_note": "a readable hull is a visibility device, not a licence to draw a 84 km ship "
                                 "over a 6.6 km channel: the Panama isthmus frame (t=23.4, geo/channel 12.7) "
                                 "keeps the marker. Real straits stay inside 6x (Red Sea 1-2x).",
        "readable_note": "a liner may overhang a coast the way the reference hulls do (GGT t=26.4 carriers "
                         "overhang the atolls), but only where its centre sits on open water; a centre on a "
                         "canal/lake corridor inside land keeps the learned marker",
        "min_visible_ship_frames": 1,
        "icon_mode": "water_marker",
        "water_marker_px": [72.0, 104.0],
        "water_marker_note": "Editorial symbol band on a photographic plate. 40-56 px read as a speck "
                            "beside the route; 72-104 px stays at the ocean-liner readable floor (96 px) "
                            "and under the 15 %FH ceiling, so a canal centreline is a ship rather than a "
                            "geo hull. Wide shots take the low end, tight shots the high end. A 0.3 km "
                            "canal is still under 1 px at these spans, so the marker stays a symbol "
                            "(footprint exempt).",
        "channel_resolved_px": 40.0,
        "max_geo_len_over_channel": 3.0,
        "wake_only_in_icon_mode_off": True,
        "class_by_sprite": {
            "container": "ocean_liner", "tanker": "ocean_liner", "carrier": "ocean_liner",
            "battleship": "ocean_liner", "submarine": "submarine", "lng": "ocean_liner",
            "fishing_boat": "small_craft", "galley": "small_craft", "caravel": "small_craft",
        },
    },
    "qc": {
        "terrain": {"max_land_center_frac": 0.0, "denominator_min": 1},
        "route_water": {"max_land_km": 2.0, "sample_km": 2.0},
        "channel": {"denominator_min": 1},
        "plate": {"max_land_pixel_frac": 0.5},
        "class": {"denominator_min": 1},
    },
    "measured_defects": {
        "red_sea_asia_center_on_land_frac": 0.0885,
        "panama_canal_ship_center_on_land_frac": 0.0778,
        "red_sea_route_land_km": {"asia": 425.5, "cape": 910.2, "panama": 4.0},
        "sprite_geo_len_km": {"suez_asia": [270.0, 315.0], "panama_canal_ship": [82.4, 92.0]},
        "source": f"{DOC_VESSEL} §2–§4",
    },
}

# ---------------------------------------------------------------- 3. text styles
TEXT = {
    "schema": SCHEMA_VERSION,
    "kind": "learned_text_styles",
    "generated_by": "build_learned_bot_requests.py",
    "source_docs": [DOC_TEXT],
    "looks": {
        "satellite": {
            "episode_types": ["modern_geo_route", "modern_geo", "comparison", "chokepoint"],
            "sample_videos": ["6yqQ2N7Yy1Q", "DjhZuN0woDY", "FmWxPKSGdms", "mtXDt-TJht4", "odfKkOyob24"],
            "n_frames_measured": "5 videos, 4 fps OCR",
            "kinds": {
                "country": {
                    "n": 5, "low_n": True, "case": "title", "height_pct_h": {"p10": 1.85, "p50": 2.52, "p90": 4.47},
                    "px": {"p50": 48}, "fill_hex": "#F8FBF8", "fill_family": "white",
                    "outline": {"present": True, "hex": "#919A9A", "width_px": 1.4, "style": "thin_ring"},
                    "shadow": {"dx": 2, "dy": 3, "blur": 5, "alpha": 0.35},
                    "tilt_deg": {"p50": 2.7, "over4_frac": 0.40},
                    "dwell_s": {"p10": 1.1, "p50": 1.25, "p90": 2.85},
                    "pos_pct": {"cx": 68.6, "cy": 43.2},
                    "stroke_contrast": 0.55, "stem_h": 0.12, "width_per_char_h": 0.72,
                    "font_candidates": ["inter"], "font_choice": "inter",
                },
                "water_body": {
                    "n": 11, "case": "title", "height_pct_h": {"p10": 1.64, "p50": 2.58, "p90": 4.26},
                    "px": {"p50": 50}, "fill_hex": "#59C2A6", "fill_family": "teal",
                    "outline": {"present": True, "hex": "#8FA6A0", "width_px": 1.0, "style": "thin_ring_faint"},
                    "shadow": {"dx": 2, "dy": 3, "blur": 5, "alpha": 0.30},
                    "tilt_deg": {"p50": 5.6, "over4_frac": 0.64, "source": "waterway_axis"},
                    "dwell_s": {"p10": 1.5, "p50": 2.25, "p90": 4.5},
                    "pos_pct": {"cx": 61.6, "cy": 43.1},
                    "stroke_contrast": 0.52, "stem_h": 0.11, "width_per_char_h": 0.75,
                    "font_candidates": ["inter"], "font_choice": "inter",
                },
                "place": {
                    "n": 63, "case": "title", "height_pct_h": {"p10": 1.63, "p50": 2.04, "p90": 4.20},
                    "px": {"p50": 39}, "fill_hex": "#F8FBF8", "fill_family": "white",
                    "outline": {"present": True, "hex": "#949C9C", "width_px": 1.2, "style": "thin_ring"},
                    "shadow": {"dx": 2, "dy": 3, "blur": 4, "alpha": 0.35},
                    "tilt_deg": {"p50": 1.6, "over4_frac": 0.32},
                    "dwell_s": {"p10": 0.5, "p50": 1.75, "p90": 6.35},
                    "pos_pct": {"cx": 47.9, "cy": 39.8},
                    "stroke_contrast": 0.56, "stem_h": 0.13, "width_per_char_h": 0.72,
                    "font_candidates": ["inter"], "font_choice": "inter",
                },
                "event_title": {
                    "n": 9, "case": "title", "height_pct_h": {"p10": 2.0, "p50": 2.29, "p90": 2.6},
                    "px": {"p50": 44}, "fill_hex": "#333B30", "fill_family": "olive_dark",
                    "outline": {"present": False, "hex": "", "width_px": 0.0},
                    "shadow": {"dx": 1, "dy": 2, "blur": 4, "alpha": 0.30},
                    "tilt_deg": {"p50": 2.9, "over4_frac": 0.44},
                    "dwell_s": {"p10": 1.0, "p50": 2.0, "p90": 4.0},
                    "pos_pct": {"cx": 50.0, "cy": 34.0},
                    "stroke_contrast": 0.43, "stem_h": 0.11, "width_per_char_h": 0.70,
                    "font_candidates": ["dejavu_serif_bold"], "font_choice": "dejavu_serif_bold",
                    "historical_look_only": True,
                },
                "quantity": {
                    "n": 29, "case": "value_unit_single_line", "height_pct_h": {"p10": 2.01, "p50": 3.39, "p90": 5.48},
                    "px": {"p50": 65}, "fill_hex": "#FBEA2D", "fill_family": "yellow_then_white_unit",
                    "unit_fill_hex": "#F8FBF8", "unit_case": "lower",
                    "outline": {"present": False, "hex": "", "width_px": 0.0},
                    "shadow": {"dx": 2, "dy": 3, "blur": 6, "alpha": 0.40},
                    "tilt_deg": {"p50": 6.1, "over4_frac": 0.59, "source": "route_or_measure_axis"},
                    "dwell_s": {"p10": 0.5, "p50": 1.75, "p90": 3.55},
                    "pos_pct": {"cx": 51.6, "cy": 38.6},
                    "stroke_contrast": 0.58, "stem_h": 0.13, "width_per_char_h": 0.70,
                    "font_candidates": ["inter"], "font_choice": "inter",
                },
                "count": {
                    "n": 7, "case": "value_only", "height_pct_h": {"p10": 1.14, "p50": 2.27, "p90": 6.17},
                    "px": {"p50": 44}, "fill_hex": "#FBEA2D", "fill_family": "yellow",
                    "outline": {"present": False, "hex": "", "width_px": 0.0},
                    "shadow": {"dx": 2, "dy": 3, "blur": 6, "alpha": 0.40},
                    "tilt_deg": {"p50": 1.0, "over4_frac": 0.29},
                    "dwell_s": {"p10": 0.5, "p50": 0.5, "p90": 3.65, "lower_bound_only": True},
                    "pos_pct": {"cx": 50.8, "cy": 34.9},
                    "stroke_contrast": 0.58, "stem_h": 0.13, "width_per_char_h": 0.70,
                    "font_candidates": ["inter"], "font_choice": "inter",
                },
                "year": {
                    "n": 3, "low_n": True, "case": "value_only", "height_pct_h": {"p10": 2.31, "p50": 2.34, "p90": 4.80},
                    "px": {"p50": 40}, "fill_hex": "#F8FBF8", "fill_family": "white_or_yellow",
                    "outline": {"present": False, "hex": "", "width_px": 0.0},
                    "shadow": {"dx": 2, "dy": 3, "blur": 5, "alpha": 0.35},
                    "tilt_deg": {"p50": 0.5, "over4_frac": 0.0},
                    "dwell_s": {"p10": 0.6, "p50": 1.0, "p90": 1.6},
                    "pos_pct": {"cx": 39.1, "cy": 30.0},
                    "stroke_contrast": 0.58, "stem_h": 0.13, "width_per_char_h": 0.70,
                    "font_candidates": ["inter"], "font_choice": "inter",
                },
                "date": {
                    "n": 6, "case": "title", "height_pct_h": {"p10": 1.9, "p50": 2.08, "p90": 2.4},
                    "px": {"p50": 40}, "fill_hex": "#4E4A32", "fill_family": "subject_color",
                    "outline": {"present": False, "hex": "", "width_px": 0.0},
                    "shadow": {"dx": 1, "dy": 2, "blur": 4, "alpha": 0.30},
                    "tilt_deg": {"p50": 3.6, "over4_frac": 0.35, "source": "event_axis"},
                    "dwell_s": {"p10": 1.0, "p50": 2.0, "p90": 4.0},
                    "pos_pct": {"cx": 50.0, "cy": 36.0},
                    "stroke_contrast": 0.41, "stem_h": 0.11, "width_per_char_h": 0.70,
                    "font_candidates": ["dejavu_serif_bold"], "font_choice": "dejavu_serif_bold",
                    "historical_look_only": True,
                },
                "percent": {
                    "n": 0, "low_n": True, "default_on": False, "case": "value_only",
                    "height_pct_h": {"p10": 2.0, "p50": 2.4, "p90": 3.0}, "px": {"p50": 46},
                    "fill_hex": "#FBEA2D", "fill_family": "yellow",
                    "outline": {"present": False, "hex": "", "width_px": 0.0},
                    "shadow": {"dx": 2, "dy": 3, "blur": 6, "alpha": 0.40},
                    "tilt_deg": {"p50": 0.0, "over4_frac": 0.0},
                    "dwell_s": {"p10": 0.5, "p50": 1.0, "p90": 2.0},
                    "pos_pct": {"cx": 50.0, "cy": 34.0},
                    "stroke_contrast": 0.58, "stem_h": 0.13, "width_per_char_h": 0.70,
                    "font_candidates": ["inter"], "font_choice": "inter",
                    "note": "0 of 6 reference videos; 12% of the 13-video cross-check -> default OFF",
                },
                "micro_label": {
                    "n": 107, "case": "upper", "height_pct_h": {"p10": 0.7, "p50": 0.8, "p90": 0.9},
                    "px": {"p50": 16}, "fill_hex": "#F8FBF8", "fill_family": "white",
                    "outline": {"present": False, "hex": "", "width_px": 0.0},
                    "shadow": {"dx": 1, "dy": 2, "blur": 3, "alpha": 0.30},
                    "tilt_deg": {"p50": 0.0, "over4_frac": 0.0},
                    "dwell_s": {"p10": 0.5, "p50": 1.0, "p90": 2.0},
                    "pos_pct": {"cx": 50.0, "cy": 40.0},
                    "stroke_contrast": 0.58, "stem_h": 0.12, "width_per_char_h": 0.70,
                    "font_candidates": ["inter"], "font_choice": "inter",
                    "special_scenes_only": ["country_size_infographic"],
                },
            },
        },
        "historical": {
            "episode_types": ["historical_war", "bible", "ancient"],
            "sample_videos": ["RFJhzBwVFSs"],
            "kinds": {
                "event_title": {"case": "title", "px": {"p50": 44}, "fill_hex": "#333B30",
                                "outline": {"present": False, "width_px": 0.0},
                                "shadow": {"dx": 1, "dy": 2, "blur": 4, "alpha": 0.30},
                                "tilt_deg": {"p50": 2.9, "over4_frac": 0.44},
                                "dwell_s": {"p10": 1.0, "p50": 2.0, "p90": 4.0},
                                "pos_pct": {"cx": 50.0, "cy": 34.0}, "stroke_contrast": 0.43,
                                "font_choice": "dejavu_serif_bold", "date_second_line": True},
                "date": {"case": "title", "px": {"p50": 40}, "fill_hex": "#4E4A32",
                         "outline": {"present": False, "width_px": 0.0},
                         "shadow": {"dx": 1, "dy": 2, "blur": 4, "alpha": 0.30},
                         "tilt_deg": {"p50": 3.6, "over4_frac": 0.35},
                         "dwell_s": {"p10": 1.0, "p50": 2.0, "p90": 4.0},
                         "pos_pct": {"cx": 50.0, "cy": 36.0}, "stroke_contrast": 0.41,
                         "font_choice": "dejavu_serif_bold"},
                "country": {"case": "upper", "px": {"p50": 37}, "fill_hex": "#FBF6E4",
                            "outline": {"present": False, "width_px": 0.0},
                            "shadow": {"dx": 1, "dy": 2, "blur": 4, "alpha": 0.30},
                            "tilt_deg": {"p50": 0.0, "over4_frac": 0.0},
                            "dwell_s": {"p10": 1.0, "p50": 2.0, "p90": 3.0},
                            "pos_pct": {"cx": 50.0, "cy": 40.0}, "stroke_contrast": 0.50,
                            "font_choice": "dejavu_serif_bold", "banner_only": True},
                "count": {"case": "value_only", "px": {"p50": 40}, "fill_hex": "#33230C",
                          "outline": {"present": False, "width_px": 0.0},
                          "shadow": {"dx": 1, "dy": 2, "blur": 4, "alpha": 0.30},
                          "tilt_deg": {"p50": 0.0, "over4_frac": 0.0},
                          "dwell_s": {"p10": 1.0, "p50": 2.0, "p90": 3.0},
                          "pos_pct": {"cx": 50.0, "cy": 35.0}, "stroke_contrast": 0.50,
                          "font_choice": "dejavu_serif_bold"},
                "quantity": {"case": "value_unit_single_line", "px": {"p50": 25}, "fill_hex": "#4E4A32",
                             "outline": {"present": False, "width_px": 0.0},
                             "shadow": {"dx": 1, "dy": 2, "blur": 4, "alpha": 0.30},
                             "tilt_deg": {"p50": 0.0, "over4_frac": 0.0},
                             "dwell_s": {"p10": 1.0, "p50": 2.0, "p90": 3.0},
                             "pos_pct": {"cx": 50.0, "cy": 38.0}, "stroke_contrast": 0.50,
                             "font_choice": "dejavu_serif_bold"},
            },
        },
    },
    "ours_measured_2026_11_27": {
        "source": f"{DOC_TEXT} §2.3",
        "country": {"case": "upper", "px": 46, "outline_px": 2.9, "tilt": 0.0, "dwell_s": 6.0},
        "water_body": {"case": "upper", "px": 43, "outline_px": 2.9, "tilt": 0.0, "dwell_s": 4.33},
        "place": {"case": "upper", "px": 49, "outline_px": 3.4, "tilt": 0.0, "dwell_s": 2.33},
        "quantity": {"case": "upper", "px": 71, "outline_px": 3.7, "tilt": 0.0, "dwell_s": 3.17},
        "count": {"case": "value_only", "px": 87, "outline_px": 4.2, "tilt": 0.0, "dwell_s": 3.0},
        "percent": {"case": "value_only", "px": 89, "outline_px": 4.2, "tilt": 0.0, "dwell_s": 2.67},
        "text_visible_frac_of_runtime": [0.29, 0.49],
        "numeric_verbatim_in_narration_frac": 0.60,
    },
    "contrast_safe": {
        "note": "teal at #59C2A6 measures 2.75:1 over this plate's ocean; #6FD0B4 measures >=3.0 "
                "and stays in the reference teal family",
        "water_body_hex": "#6FD0B4",
        "min_ratio": 3.0,
        # A label whose measured pixel contrast is below this is not painted at all, not
        # "low contrast": the PR #25 review used 1.5 as the present/absent line for a box that
        # was 1.14-1.3 (NOV 2023). It is a measurement floor of the same method as min_ratio.
        "present_min_ratio": 1.5,
        # Trace ink vs painted glyph box: the static labels in the same review agreed within
        # 3 px (Yemen <= 3 px, moving BAB label 26-35 px). The gate fails past the static p95.
        "ink_match_tol_px": 3.0,
    },
    "classifier": {
        "kind_order": ["percent", "quantity", "count", "year", "date", "water_body", "country", "place"],
        "percent": {"regex": r"^\s*[-+]?\d+(?:\.\d+)?\s*%$"},
        "quantity": {"regex": r"^\s*[-+]?[$€£]?\d[\d,]*(?:\.\d+)?\s*(?:km|mi|m|kg|t|tons?|ft|years?|days?|weeks?|hours?|minutes?)\b",
                     "unit_regex": r"(km|mi|m|kg|t|tons?|ft|years?|days?|weeks?|hours?|minutes?)$"},
        "year": {"regex": r"^\s*(?:1[0-9]{3}|20[0-9]{2})\s*$"},
        "date": {"regex": r"^\s*(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(?:\d{1,2}(?:[,–-]\s*\d{1,2})?|\d{4})(?:,?\s*\d{4})?\s*$"},
        "count": {"regex": r"^\s*\$?\d[\d,]*(?:\.\d+)?\s*[BbMmKk]?\s*$"},
        "water_keywords": ["sea", "ocean", "gulf", "strait", "channel", "bay", "canal", "lake", "river", "sound", "passage", "reef"],
        "event_keywords": ["battle", "siege", "war", "attack", "invasion", "treaty", "hijack", "massacre", "revolution"],
        "byte_exact": True,
    },
    "placement_rules": {
        "sources": f"{DOC_TEXT} §3.4",
        "distance": {"anchor": "measure_line_midpoint", "offset_dir": "normal_to_line", "offset_min_text_h": 1.0,
                     "rotate_to": "line_angle", "keep_upright": True, "stack_secondary_same_angle": True},
        "duration": {"anchor": "path_segment_over_span", "rotate_to": "segment_angle"},
        "count": {"anchor": "asset_cluster_center", "offset_dir": "up", "tilt_deg": 0.0},
        "year": {"pos_pct": {"cx": [38, 46], "cy": [20, 30]}, "tilt_deg": 0.0},
        "date": {"anchor": "event_title", "offset_dir": "below", "same_axis": True},
        "percent": {"anchor": "affected_region_center", "avoid": ["place_labels"]},
        "corner_panel": {"allowed": False, "reason": "reference has <=14% fixed-corner numerics"},
        "caption_gap_pct_h_min": 12.0,
        "safe_top_pct_h": 14.5,
        "max_overlap_px": 0,
        "max_simultaneous_text_groups_p90": 3,
        "dwell_cap_s": 4.0,
        "text_visible_frac_max": 0.40,
    },
    "need_rules": {
        "sources": f"{DOC_TEXT} §3.5",
        "percent_default_on": False,
        "max_count_per_beat": 1,
        "allowed_reasons": ["precision_value", "beat_core", "era_anchor", "spoken_duplicate_hook"],
        "none_reason_action": "drop",
        "uppercase_explainer_line": False,
    },
    "font_candidates": {
        "note": "OFL fonts already vendored (Inter, Anton); distance re-check belongs to --calibrate.",
        "inter": {"file": "Inter-Variable.ttf", "license": "OFL-Inter.txt", "family_class": "humanist_sans_bold",
                  "stem_h": [0.12, 0.16], "stroke_contrast": [0.60, 0.80], "width_per_char_h": [0.59, 0.79],
                  "distance_to_satellite_labels": 0.22},
        "anton": {"file": "Anton-Regular.ttf", "license": "OFL-Anton.txt", "family_class": "condensed_sans",
                  "stem_h": [0.12, 0.14], "stroke_contrast": [0.76, 0.80], "width_per_char_h": [0.40, 0.47],
                  "distance_to_satellite_labels": 0.61,
                  "verdict": "too condensed for map numbers (reference uses wide humanist/geometric sans)"},
        "dejavu_serif_bold": {"file": "DejaVuSerif-Bold.ttf", "license": "DejaVu (free)",
                              "family_class": "old_style_serif", "stem_h": [0.09, 0.11],
                              "stroke_contrast": [0.40, 0.45], "width_per_char_h": [0.65, 0.75],
                              "distance_to_historical_labels": 0.18},
    },
    # G-LEARN-USED (request §7.3): who reads each top-level key. "render" = the renderer takes
    # the value; "qc_only" = only the QC/gates read it; "meta" = provenance. A key with no
    # reader and no row here fails build --check and the render-side gate.
    "consumers": {
        "schema": "meta", "kind": "meta", "generated_by": "meta", "source_docs": "meta",
        "looks": "render",
        "ours_measured_2026_11_27": "qc_only",
        "contrast_safe": "render+qc",
        "classifier": "render",
        "placement_rules": "render+qc",
        "need_rules": "render",
        "font_candidates": "qc_only",
        # Within looks.<look>.kinds.<kind>.* — the fields a reader actually takes.
        "kind_fields": {
            "px": "render", "fill_hex": "render", "unit_fill_hex": "render", "unit_case": "render",
            "outline": "render", "shadow": "render", "case": "render", "tilt_deg": "render",
            "dwell_s": "render", "font_choice": "render", "stem_h": "render",
            "historical_look_only": "render",
            "n": "qc_only", "low_n": "qc_only", "height_pct_h": "qc_only", "pos_pct": "qc_only",
            "stroke_contrast": "qc_only", "width_per_char_h": "qc_only", "font_candidates": "qc_only",
            "fill_family": "qc_only", "episode_types": "render", "sample_videos": "meta",
            "n_frames_measured": "meta", "default_on": "qc_only", "note": "meta",
            "special_scenes_only": "render", "banner_only": "qc_only", "date_second_line": "render",
        },
    },
}

# ---------------------------------------------------------------- 4. asset placement
ASSET = {
    "schema": SCHEMA_VERSION,
    "kind": "learned_asset_placement",
    "generated_by": "build_learned_bot_requests.py",
    "source_docs": [DOC_PLACEMENT, DOC_EXTRAS],
    "looks": {
        "satellite": {
            "episode_types": ["modern_geo_route", "modern_geo", "comparison", "chokepoint"],
            "style_class": "photoreal_3d",
            "allowed_classes": ["photoreal_3d", "stylized_3d"],
            "forbidden_classes": ["flat_cartoon", "sticker_white_outline"],
            "style_source": "measured 2026-11-28: the hulls this look draws are rendered 3D "
                            "(container_neopanamax_photoreal_3d.png: 112 quantised colours, edge density "
                            "0.237; tanker 0.336) and the GGT reference hulls are renders too. The old "
                            "row declared stylized_3d and forbade photoreal_3d while every drawn sprite "
                            "was '*_photoreal_3d.png' — the gate compared the field with itself.", 
            "map_bg": "flat_cartographic_hillshade",
            "outline": {"present": False, "hex": "", "width_px": 0.0},
            "delta_lsv": {"dL": [-3.0, 3.0], "dS": [-0.1, 0.1], "dV": [-0.05, 0.05]},
            "internal_contrast_std_max": 10.0,
        },
        "historical": {
            "episode_types": ["historical_war", "bible", "ancient"],
            "style_class": "stylized_3d", "allowed_classes": ["stylized_3d", "flat_cartoon"],
            "forbidden_classes": ["photoreal_3d"],
            "map_bg": "painted_relief",
            "outline": {"present": False, "hex": "", "width_px": 0.0},
            "delta_lsv": {"dL": [-10.0, 30.0], "dS": [-0.3, 0.1], "dV": [-0.2, 0.3]},
            "internal_contrast_std_max": 12.0,
        },
    },
    "types": {
        "container_ship": {
            "class": "ocean_liner", "sprite_keys": ["container_neopanamax_photoreal_3d"],
            "single_unit": True, "native_heading_deg": 0.0, "view": "topdown",
            "rotate_with_route": True, "scale_pct_fh": [3.0, 15.0], "style_class": "stylized_3d",
            "source": "GGT fleet t=10.4 measured 91-104 px on 1920 (4.7-5.4 %FH); ident hero up to 264 px (13.8 %FH)",
        },
        "tanker": {
            "class": "ocean_liner", "sprite_keys": ["tanker_vlcc_photoreal_3d"],
            "single_unit": True, "native_heading_deg": 0.0, "view": "topdown",
            "rotate_with_route": True, "scale_pct_fh": [3.0, 15.0], "style_class": "stylized_3d",
            "source": "no modern VLCC in the allowed refs (proposal); route alignment from the fleet rule",
        },
        "carrier": {
            "class": "ocean_liner", "sprite_keys": ["unit_carrier_docu"],
            "single_unit": True, "native_heading_deg": 163.9, "view": "three_quarter",
            "rotate_with_route": False, "scale_pct_fh": [3.0, 15.0], "style_class": "stylized_3d",
            "source": "manual nose left (163.9 deg); 3/4 pose is not in the reference — style proposal",
        },
        "fighter": {
            "class": "air", "sprite_keys": ["unit_fighter_jet_docu"], "baked_pack_keys": ["unit_fighter_docu"],
            "single_unit": True, "native_heading_deg": 0.0, "view": "topdown",
            "rotate_with_route": True, "scale_pct_fh": [3.3, 3.4],
            "formation": {"pattern": "2-2-2", "count": 6, "spacing": 0.55, "jitter": 0.15},
            "style_class": "stylized_3d",
            "source": "GGT Pearl t=13.0: 6 individual aircraft 63-65 px (3.3-3.4 %FH), varied noses",
        },
        "ww2_bomber": {
            "class": "air", "sprite_keys": ["unit_tu95_bomber_docu"],
            "baked_pack_keys": ["unit_ww2_bomber_docu"], "single_unit": True,
            "native_heading_deg": 0.0, "view": "topdown", "rotate_with_route": True,
            "scale_pct_fh": [3.0, 6.0], "formation": {"pattern": "line", "count": 3, "spacing": 0.7, "jitter": 0.1},
            "style_class": "stylized_3d", "source": "GGT t=54.5-56 s bombing: only the flash closes; formation unmeasured",
        },
        "cruise_missile": {
            "class": "air", "sprite_keys": ["unit_flying_missile_single_docu"],
            "baked_pack_keys": ["unit_flying_missile_docu"], "single_unit": True,
            "native_heading_deg": 171.3, "view": "three_quarter", "rotate_with_route": True,
            "scale_pct_fh": [2.0, 4.0], "formation": {"pattern": "none", "count": 1, "spacing": 0.0, "jitter": 0.0},
            "style_class": "stylized_3d",
            "source": "ours measured: nose 171.3 deg (white cap) vs motion 168-171 deg after correction; "
                      "reference has no modern missile (proposal)",
        },
        "fpv_drone": {
            "class": "air", "sprite_keys": ["unit_fpv_drone_single_docu"],
            "baked_pack_keys": ["unit_fpv_drone_docu"], "single_unit": True,
            "native_heading_deg": 178.6, "view": "three_quarter", "rotate_with_route": True,
            "scale_pct_fh": [1.8, 3.5], "formation": {"pattern": "none", "count": 1, "spacing": 0.0, "jitter": 0.0},
            "style_class": "stylized_3d",
            "source": "ours measured: unit nose 178.6 deg (mean of 3); no FPV drone in reference (proposal)",
        },
        "helicopter": {
            "class": "air", "sprite_keys": ["unit_helicopter_docu"], "single_unit": False,
            "native_heading_deg": 180.0, "view": "three_quarter", "rotate_with_route": True,
            "scale_pct_fh": [2.5, 5.0], "formation": {"pattern": "none", "count": 1, "spacing": 0.0, "jitter": 0.0},
            "style_class": "stylized_3d", "source": "no reference — proposal",
        },
        "tank": {
            "class": "ground", "sprite_keys": ["unit_ww2_tank"], "single_unit": False,
            "native_heading_deg": 0.0, "view": "three_quarter", "rotate_with_route": True,
            "scale_pct_fh": [2.0, 4.0], "formation": {"pattern": "line", "count": 3, "spacing": 0.5, "jitter": 0.1},
            "style_class": "stylized_3d", "source": "no reference — proposal",
        },
        "artillery": {
            "class": "ground", "sprite_keys": ["unit_artillery_mlrs_docu"], "single_unit": False,
            "native_heading_deg": 0.0, "view": "three_quarter", "rotate_with_route": True,
            "scale_pct_fh": [2.0, 4.0], "formation": {"pattern": "line", "count": 2, "spacing": 0.6, "jitter": 0.1},
            "style_class": "stylized_3d", "source": "no reference — proposal",
        },
        "submarine": {
            "class": "ocean_liner", "sprite_keys": ["unit_submarine"], "single_unit": True,
            "native_heading_deg": 0.0, "view": "topdown", "rotate_with_route": True,
            "scale_pct_fh": [3.0, 6.0], "formation": {"pattern": "none", "count": 1, "spacing": 0.0, "jitter": 0.0},
            "style_class": "stylized_3d", "source": "no reference — proposal",
        },
        "unknown": {
            "class": "unknown", "sprite_keys": [], "single_unit": True, "native_heading_deg": 0.0,
            "view": "topdown", "rotate_with_route": True, "scale_pct_fh": [2.0, 5.0],
            "style_class": "stylized_3d", "source": "unresolved type — reported by G-ASSET-STYLE, never a red vector",
        },
    },
    "heading": {"png_nose_plus_x": True, "max_error_deg": 20.0,
                "source": "GGT fleet nose vs gold arrow 14-17 deg endpoint error; container t=18 0.1-1.8 deg"},
    "size": {"readable_px_min": 63.0, "hero_max_pct_fh": 49.6, "zoom_modes": ["follow_camera", "constant_icon"]},
    "visibility": {
        "status": "measured_partial",
        "frame_w_ref": 1080,
        "zoom": {"tight_span_deg": 9.0, "wide_span_deg": 45.0, "wide_bonus": 0.15,
                 "source": "proposal: GGT keeps a near-constant hull px across 5-40 deg spans; the bonus "
                           "keeps the wide pull-out from shrinking the unit relative to the map"},
        "floor_by_class": {
            "ocean_liner": {"min_px": 96.0, "min_pct_w": 8.0,
                            "source": "measured: GGT RFJhzBwVFSs t=26.4 hulls 84.1-153.6 px (7.8-14.2 %W), "
                                      "p50 108 px; t=10.4 destroyers 75.9 px (7.0 %W)"},
            "air": {"min_px": 63.0, "min_pct_w": 5.8,
                    "source": "measured: GGT Pearl t=13.0 aircraft are 63-65 px (3.3-3.4 %FH, 5.8-6.0 %W). "
                              "PR #25 raised this floor to 84 px and then raised the per-type ceiling to fit "
                              "it; the floor is back on the measured reference and the ceiling back to "
                              "3.4/3.5/4.0 %FH (request §4.3)."},
            "ground": {"min_px": 76.0, "min_pct_w": 7.0, "source": "proposal (no ground unit in the refs)"},
            "unknown": {"min_px": 84.0, "min_pct_w": 7.8,
                        "source": "proposal: unresolved type never draws a red vector, it takes the air floor"},
        },
        "type_overrides": {"fpv_drone": 64.0, "cruise_missile": 74.0, "helicopter": 74.0},
        "type_overrides_note": "proposal: each sits inside its type band's ceiling (3.5 / 4.0 / 5.0 %FH) "
                               "with 1.5-3 px of slack, so the readability floor and the scale band can "
                               "never contradict each other",
        "separate": {
            "status": "proposal",
            "shadow_offset_frac": [0.05, 0.08], "shadow_alpha": 0.46, "shadow_blur_frac": 0.05,
            "rim_px": 2.0, "rim_hex": "#EAF2F6", "rim_alpha": 0.55,
            "halo_px": 3.0, "halo_hex": "#0B1116", "halo_alpha": 0.32,
            "source": "reference tone: GGT Midway hulls carry a soft dark offset shadow plus a light top "
                      "edge; the halo+rim pair separates a hull from both dark water and bright sand",
        },
        "flow": {
            "status": "measured",
            # PR #25 review §1: the arrow is a short annotation of the COURSE, pinned to the
            # map. The reference (RFJhzBwVFSs t=10.2/10.5) draws shafts beside the fleet's
            # heading, not behind one hull, and they are gone a moment later. Distribution
            # below is pooled from the 6 committed reference measurements in
            # research/evidence/pr25_review/arrow_summary.json (4 fps gold-shaft detector,
            # documented LOWER bound: it misses thin/short shafts, so counts and durations
            # are floors and the budget below is the measured ceiling, not a target).
            "block_object_following": True,
            "suppress_when": ["route_line_drawn", "single_hull_follow"],
            "allowed_only_in": ["formation_move", "front_shift", "coordinate_annotation"],
            "aesthetic_decision": "user 2026-11-29 (request §1.6): the gold line duplicates the route "
                                  "line that is already drawn, and on a curved strait it shook with the "
                                  "hull, so it is not drawn on a beat that paints a route line or follows "
                                  "one hull. Kept for the reference's other use — a fixed map annotation "
                                  "of a formation / front movement with no route line and no single "
                                  "tracked hull (never 'off entirely', request §5).",
            "follow_ratio_ref": {
                "status": "unmeasured",
                "value": None,
                "note": "reference arrow-centroid displacement / hull displacement could not be "
                        "measured: the reference MP4s are not on this host and YouTube refused the "
                        "download (bot check). The rule (no shaft riding a hull) comes from the "
                        "reference grammar (shafts beside the formation, RFJhzBwVFSs t=10.2/10.5, "
                        "cmp_arrow_ours_vs_ref.png) plus the viewer report (§0-1). G-ARROW-FOLLOW "
                        "therefore fails only on a definitional test (arrow moved with the hull "
                        "within 2 px per axis) and never on a guessed reference band.",
            },
            "heading_arrow": {"length_hull_mul": 1.6, "len_px_abs_min": 40.0, "len_frame_frac_max": 0.30,
                              "shaft_width_px": 10.6, "color_hex": "#B99F6D", "tail_gap_frac": 0.10,
                              "max_per_frame": 2, "alpha": 0.90,
                              "draw_on_s": [0.7, 1.1],
                              "event_len_s": {"p50": 1.0, "p90": 1.625, "max": 1.75},
                              "events_per_min": {"p10": 1.3, "p50": 3.5, "p90": 5.9},
                              "arrow_time_frac_max": 0.046,
                              "max_simultaneous": 2,
                              "anchor": "map",
                              "length_note": "measured: the reference's 199 px arrow flies behind a 199 px "
                                             "reference hull; the absolute 199 px floor put a 199 px shaft behind "
                                             "a 104 px canal hull (Panama isthmus). Length = hull x 1.6, 40-324 px.",
                              "dist_note": "arrow_summary.json, 6 refs: events/min 1.0-6.0 (p10 1.3 / p50 3.5 / "
                                           "p90 5.9), per-video longest event 0.25-1.75 s (p50 1.0 / p90 1.625), "
                                           "arrow-on-screen share 0.007-0.046 (max 0.046), max simultaneous 2. "
                                           "draw_on_s is the measured 0.7-1.1 s draw-on of the same fleet arrow."},
            "min_speed_px_s": 12.0,
            "source": "measured: GGT RFJhzBwVFSs t=10.2/10.5 fleet heading arrows (attack_effects.heading_arrow) "
                      "as a map-pinned course annotation, budgeted by the 6-reference distribution (PR #25 review §1)",
        },
        "qc": {"min_delta_l": 30.8, "min_dev_frac": 0.30, "contrast_samples_min": 1,
               "source": "measured: reference hull vs water dL 30.8-136.2 over 8 hulls; the floor is the "
                         "measured minimum itself (PR #25 had lowered it to 28). The footprint mask is the "
                         "sprite's outline (0.84 L x 0.22 L) and the ring is the water just outside it."},
        "ident_hero": {"max_span_deg": 12.0, "target_px_ref": 264.0,
                       "source": "measured: the reference ident hull (265 px, v8c) sits inside a regional "
                                 "shot that holds the waterway (span ~9-10 deg). PR #25 drew the same 264 px "
                                 "on a 14.4 deg Horn-of-Africa pull-out, where the hull covered two countries; "
                                 "outside 12 deg the unit goes back to its design size."},
    },
    "motion": {
        "rotate_to_tangent": True, "turn_bank_max_deg": 18.0,
        "enter_fade_s": 0.2, "enter_scale": [0.92, 1.0], "exit_fade_s": 0.2,
        "easing": "exp_out", "easing_source": "proposal (reference easing unmeasured)",
        "bank_on_turn": True,
    },
    "qc": {
        "heading_p90_max_deg": 20.0,
        "single_unit": True,
        "scale_pct_fh": [1.8, 6.0],
        "style_class": "photoreal_3d",
        "occlude_max_px": 0,
        "denominator_min": 1,
    },
}

# ---------------------------------------------------------------- 5. reference extras
EXTRAS = {
    "schema": SCHEMA_VERSION,
    "kind": "learned_reference_extras",
    "generated_by": "build_learned_bot_requests.py",
    "source_docs": [DOC_EXTRAS, DOC_ENDINGS],
    "hook": {
        "status": "measured_partial",
        "first_move_s": {"p50": 0.2, "p90": 0.8},
        "first_spoken_word_s": {"p50": 0.5, "p90": 1.1},
        "first_3s_zoom": {"map_pullout_frac": 1.0, "note": "every ref opens on a map pull-out, a 3D object, a wordmark or a photo card"},
        "types": ["map_pullout", "object_3d", "wordmark", "photo_card"],
        "required": {"first_move_s_max": 1.0, "first_word_s_max": 1.5},
        "source": f"{DOC_EXTRAS} §1",
    },
    "cuts": {
        "status": "measured_partial",
        "shot_len_s": {"p10": 1.2, "p50": 2.4, "p90": 4.6},
        "transitions": ["cut", "dissolve", "zoom_through", "whip_pan"],
        "cut_sfx": True,
        "min_shot_s": 0.4,
        "source": f"{DOC_EXTRAS} §2 (shared segment_scenes.detect_transitions)",
    },
    "audio": {
        "status": "measured_partial",
        "sfx_visual_pairing": "unmeasured",
        "sfx_offset_s": {"p50": None, "note": "needs stems; low confidence"},
        "music_duck_db": -8.0,
        "true_peak_db_max": -1.0,
        "source": f"{DOC_EXTRAS} §3",
    },
    "map_color": {
        "status": "measured",
        "ocean_hex": ["#2B5261", "#375E6B"],
        "land_hex": ["#565F3C", "#6A6B4A"],
        "ocean_hsv": {"s": 0.55, "v": 0.38},
        "land_hsv": {"s": 0.38, "v": 0.42},
        "vignette": {"corner_v_drop": 0.19, "centre_boost": 0.02},
        "focus_dim": {"d_v": -0.08, "feather_px": 26},
        "saturation_scale": 1.0,
        "canal_water_hex": "#4E7A86",
        "paint_water_classes": [1, 2],
        "source": f"{DOC_EXTRAS} §4",
    },
    "locators": {
        "status": "measured_partial",
        "devices": ["globe", "inset", "photo_card", "scale_bar", "ring_magnifier"],
        "ring_magnifier_px": {"outer": 388, "ring_px": 72},
        "inset_corner_margin_pct": 6.0,
        "source": f"{DOC_EXTRAS} §5 (auto detectors gave only candidates; device list is visual)",
    },
    "timecode": {"status": "measured", "kind": "year", "style_from": "text_styles.year",
                 "sequence_numbers_found": 0, "source": f"{DOC_EXTRAS} §6"},
    "path_line": {
        "status": "measured",
        "width_px": [4.0, 6.0], "outline_px": [10.0, 12.0],
        "dash_on_px": 24.0, "dash_off_px": 15.0,
        "draw_on_s": {"p50": 0.8, "p90": 1.4},
        "head_px": 14.0,
        "width_1080_confirmed": True,
        "source": f"{DOC_EXTRAS} §7 (960p quantised to 3.82 px; re-measured at 1080p)",
    },
    "ending": {
        "status": "measured",
        "kinds": ["fade_black", "globe_payoff", "date_title"],
        "last4s_brightness": {"p50": 0.42, "p90": 0.71},
        "audio_rms_last4s": {"p50": -31.0},
        "fade_s": 0.6,
        "loop_match": True,
        "source": f"{DOC_EXTRAS} §8",
    },
    "easing": {
        "status": "proposal",
        "camera": "exp_out", "text": "min_jerk", "asset": "exp_out",
        "curve_fit": "unmeasured",
        "source": f"{DOC_EXTRAS} §9",
    },
    "duration": {
        "status": "measured",
        "episode_s": _ref_duration(),
        "rule": "lower bound only: an episode shorter than the reference p10 FAILs; longer is allowed",
        "source": "flipcut/research/evidence/reference_extras/data/summary.json groups.refs_all.duration_s",
    },
    "qc": {
        "hook": {"first_move_s_max": 1.0, "first_word_s_max": 1.5, "denominator_min": 1},
        "cut": {"min_shot_s": 0.4, "denominator_min": 1},
        "duration": {"min_s_from": "duration.episode_s.p10", "denominator_min": 1},
        "color": {"ocean_hex_max_dist": 48.0, "land_hex_max_dist": 48.0, "denominator_min": 1},
        "path": {"width_px": [3.0, 8.0], "max_frame_frac": 1.0, "denominator_min": 1},
        "ending": {"fade_s_max": 1.2, "denominator_min": 1},
    },
}

# ---------------------------------------------------------------- 6 rhythm (PR #25 §2)
# Reference distribution measured 2026-11-29 by `research/evidence/pr25_review/rhythm.py`
# (270x480, 8 fps samples, `qc_motion_strip.segment_scenes` + camera-move classification) on
# the six `ggt_refs` / `ggt_japan` shorts. Per-video values, so p10/p50/p90 are the spread
# BETWEEN episodes — the target band is p10-p90, not the median.
RHYTHM_REF = {
    "RFJ": {"ref": "/workspace/research/ggt_japan/RFJhzBwVFSs.mp4",
            "transitions_per_min": 17.0, "beat_shot_median_s": 2.1, "camera_moves_per_min": 13.1,
            "move_dur_median_s": 2.7, "zoom_pct_s": {"p50": 15.3, "p90": 105.9},
            "pan_H_s": {"p50": 0.131, "p90": 0.57}, "static_frac": 0.155, "static_run_p90_s": 1.2},
    "mtX": {"ref": "/workspace/research/ggt_refs/ref_mtXDt-TJht4.mp4",
            "transitions_per_min": 24.6, "beat_shot_median_s": 1.65, "camera_moves_per_min": 20.0,
            "move_dur_median_s": 1.75, "zoom_pct_s": {"p50": 26.2, "p90": 139.1},
            "pan_H_s": {"p50": 0.18, "p90": 0.73}, "static_frac": 0.042, "static_run_p90_s": 0.375},
    "6yq": {"ref": "/workspace/research/ggt_refs/ref_6yqQ2N7Yy1Q.mp4",
            "transitions_per_min": 3.0, "beat_shot_median_s": 9.0, "camera_moves_per_min": 11.0,
            "move_dur_median_s": 5.9, "zoom_pct_s": {"p50": 9.5, "p90": 49.5},
            "pan_H_s": {"p50": 0.104, "p90": 0.389}, "static_frac": 0.495, "static_run_p90_s": 6.0},
}
# Transition-type mix, counted by the same detector (zoom_through / whip_pan / cut / dissolve):
# RFJ 17 transitions, 14 zoom_through; mtX 38 transitions, 33 zoom_through. Only these two
# episodes were counted type-by-type, so the share is reported as measured-on-2, not pooled.
RHYTHM = {
    "schema": SCHEMA_VERSION,
    "kind": "learned_rhythm",
    "generated_by": "build_learned_bot_requests.py",
    "source_docs": [f"{DOC_PR25} §2"],
    "source": "measured 2026-11-29: rhythm.py on 6 reference shorts (270x480, 8 fps, segment_scenes "
              "transition detector); per-video values, p10-p90 is the between-episode spread",
    "status": "measured_partial",
    "per_video": RHYTHM_REF,
    "bands": {
        "transitions_per_min": {"p10": 3.0, "p50": 18.5, "p90": 24.6,
                                "values": [17.0, 24.6, 3.0, 1.8, 3.9, 4.2]},
        "beat_shot_median_s": {"p10": 0.75, "p50": 2.1, "p90": 9.0,
                               "values": [2.1, 1.65, 9.0, 2.4, 2.4, 2.6]},
        "camera_moves_per_min": {"p10": 7.0, "p50": 13.1, "p90": 20.0,
                                 "values": [13.1, 20.0, 11.0, 12.9, 17.4, 17.7]},
        "move_dur_median_s": {"p10": 1.75, "p50": 2.7, "p90": 5.9,
                              "values": [2.7, 1.75, 5.9, 1.9, 2.5, 1.5]},
        "zoom_pct_s_p90": {"p10": 49.5, "p50": 105.9, "p90": 139.1,
                           "values": [105.9, 139.1, 49.5, 62.9, 33.0, 41.5]},
        "pan_H_s_p90": {"p10": 0.389, "p50": 0.57, "p90": 0.73,
                        "values": [0.57, 0.73, 0.389, 0.112, 0.365, 0.201]},
        "static_frac": {"p10": 0.042, "p50": 0.155, "p90": 0.495,
                        "values": [0.155, 0.042, 0.495, 0.475, 0.284, 0.339]},
        "static_run_p90_s": {"p10": 0.375, "p50": 1.2, "p90": 6.0,
                             "values": [1.2, 0.375, 6.0, 2.25, 1.0, 1.1]},
    },
    "transition_types": {"status": "measured_partial", "episodes_counted": 2,
                         "zoom_through_share": {"p50": 0.845, "values": [0.824, 0.868],
                                                "source": "RFJ 14/17, mtX 33/38"}},
    # What the QC does with the bands. Every row is WARN-only: the reference spread itself runs
    # from 3.0 to 24.6 transitions/min, so a slow episode is a reference-shaped choice, not a
    # defect; only falling outside the measured spread is worth reporting.
    "qc": {
        "status": "warn_only",
        "transitions_per_min_min": {"from": "transitions_per_min.p10", "value": 3.0},
        "beat_shot_median_s_max": {"from": "beat_shot_median_s.p90", "value": 9.0},
        "zoom_pct_s_p90_min": {"from": "zoom_pct_s_p90.p10", "value": 49.5},
        "pan_H_s_p90_min": {"from": "pan_H_s_p90.p10", "value": 0.389},
        "static_frac_max": {"from": "static_frac.p90", "value": 0.495},
        "static_run_p90_s_max": {"from": "static_run_p90_s.p90", "value": 6.0},
        "zoom_through_share_min": {"from": "transition_types.zoom_through_share.p50", "value": 0.845,
                                   "note": "measured on 2 reference episodes only; reported as WARN"},
        "denominator_min": 1,
    },
    "motion": {
        "status": "measured_partial",
        "speed_tau_s": 0.4,
        "source": "measured: ident_hold_s_p10 = 0.4 s (learned_coverage.motion, GGT ident window 0.8-1.2 s) "
                  "is the shortest measured settle window, so the hull's speed approaches its phase cap "
                  "within it instead of stepping 28 -> 220 px/s in one frame",
        "heading_window": "secant over one hull length (the hull's own px), i.e. a moving average of the "
                          "course; no tuned angle constant",
        "lane_end": "brake over speed x tau (the same settle window) instead of a dead stop",
    },
    "transition_rule": {
        "status": "measured_partial",
        "basis": "the reference changes scene with a fast zoom (zoom_through is 82-87 % of its "
                 "detected transitions), so a beat boundary that must change zoom is a zoom-through, "
                 "not a 0.9 s glide; a boundary whose new view does not overlap the old one at all is "
                 "a cut",
        "kinds": ["zoom_through", "cut", "glide"],
        "zoom_through": {"min_span_ratio": 1.5, "max_dur_s": 0.5,
                         "note": "min_span_ratio 1.5 x over 0.5 s = 300 %/s zoom, above the detector's "
                                 "measured 120 %/s zoom_through threshold; both are properties of the "
                                 "detector and the reference's fast-zoom grammar, not score targets"},
        "cut": {"center_shift_views_min": 1.0,
                "note": "the new view shares no area with the old one (centre moved by at least one "
                        "full view height)"},
    },
    # G-LEARN-USED: the camera planner reads `transition_rule` (these three numbers used to live
    # as a second copy in camera_planner.py) and `motion`; the bands and the transition mix are
    # measured reference distributions that only the QC reports.
    "consumers": {
        "schema": "meta", "kind": "meta", "generated_by": "meta", "source_docs": "meta",
        "source": "meta", "status": "meta",
        "per_video": "qc_only",
        "bands": "qc_only",
        "transition_types": "qc_only",
        "qc": "qc_only",
        "motion": "render",
        "transition_rule": "render",
    },
}

# ---------------------------------------------------------------- writer
TABLES = {
    "learned_attack_effects.json": ATTACK,
    "learned_vessel_water.json": VESSEL,
    "learned_text_styles.json": TEXT,
    "learned_asset_placement.json": ASSET,
    "learned_reference_extras.json": EXTRAS,
    "learned_rhythm.json": RHYTHM,
}

# Tables connected to the renderer by this change; their top-level keys must each declare a
# consumer (G-LEARN-USED). The other tables keep their current consumers.
AUDITED_TABLES = ("learned_text_styles.json", "learned_rhythm.json")


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true", help="fail when a committed table differs")
    ap.add_argument("--out-dir", type=Path, default=HERE)
    args = ap.parse_args(argv)
    bad = []
    for name, obj in TABLES.items():
        text = dumps(obj)
        p = Path(args.out_dir) / name
        if args.check:
            cur = p.read_text() if p.exists() else ""
            if cur != text:
                bad.append(name)
        else:
            p.write_text(text)
            print(f"wrote {p.relative_to(HERE.parent.parent.parent) if HERE in p.parents else p} ({len(text)} B)")
    if args.check:
        # G-LEARN-USED declaration consistency: a connected table has to say, for every
        # top-level key, who reads it. The runtime half of the gate (learned_audit) then checks
        # that the declared reader really takes the value.
        missing = []
        for name in AUDITED_TABLES:
            obj = TABLES.get(name) or {}
            decl = obj.get("consumers") or {}
            for key in obj:
                if key == "consumers":
                    continue
                if key not in decl:
                    missing.append(f"{name}:{key}")
        if missing:
            print("UNDECLARED: " + ", ".join(missing))
            return 1
        if bad:
            print("DIFF: " + ", ".join(bad))
            return 1
        print(f"OK: {len(TABLES)} learned tables byte-exact, consumers declared")
    return 0


if __name__ == "__main__":
    sys.exit(main())
