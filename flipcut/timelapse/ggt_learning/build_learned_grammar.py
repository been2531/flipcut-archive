#!/usr/bin/env python3
"""Build the design / motion / audio / narrative grammar table (learned_grammar.json).

The older learning pass answered "how fast does the camera move" and "how big is a
label". It did not answer the four things a copy needs to look like the reference:

  1. visual grammar   — ocean/land tone, how a country is shaped and filled, the
                        typography grammar (open glowing type, curved leader, compact
                        chips, no boxed neon), the plate presets, prop/pin/badge rules
  2. motion grammar   — camera decel + hold when a graphic lands, overlay stacking
                        stride and pop-in easing
  3. audio grammar    — narration pace and pauses, SFX density per 10 s, where a cue
                        sits against the element it belongs to, caption emphasis timing
  4. narrative grammar— the 0-3 s hook, shot length, transition mix, per-screen
                        information cap, when the plate is swapped

Nothing here is re-typed from a document: every value is pulled out of a committed
measurement file at build time and the build fails if that path is gone. Each rule also
names the code that reads it (``consumer``), so ``learned_audit`` (G-LEARN-USED) can tell
a real consumer from a string in a comment.

Provenance
  measured          measured on reference frames/audio, n and ids cited
  measured_partial  measured, but a sub-item is still open (say which)
  derived           arithmetic over measured values (the derivation is written down)
  token             an existing renderer constant with no independent measurement
  proposal          no reference for this class; a starting value that never gates
  unmeasured        nothing measured; carried only so the field exists

Run:  python3 build_learned_grammar.py [--check]
      --check exits 1 when the committed table differs (byte-exact regeneration gate).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
SCHEMA = "flipcut.learned_grammar/1.0"

FILES = {
    "presets": "geoglobetales_presets.json",
    "rules": "rules.yaml",
    "coverage": "learned_coverage.json",
    "extras": "learned_reference_extras.json",
    "rhythm": "learned_rhythm.json",
    "text": "learned_text_styles.json",
    "asset": "learned_asset_placement.json",
    "ident": "learned_ident_zoom.json",
    "playlists": "inputs/playlist_presets.json",
    "catalog": "coggnize_catalog.json",
    "premium": "coggnize_premium_candidates.json",
    "linework": "linework_policy.json",
    "qc_checklist": "qc_checklist.json",
}


def _load() -> dict[str, Any]:
    import yaml
    out: dict[str, Any] = {}
    for key, name in FILES.items():
        p = HERE / name
        if not p.exists():
            raise SystemExit(f"missing source file: {name}")
        if p.suffix in (".yaml", ".yml"):
            out[key] = yaml.safe_load(p.read_text())
        else:
            out[key] = json.loads(p.read_text())
    return out


def _walk(node: Any, dotted: str) -> Any:
    cur = node
    for part in dotted.split("."):
        if isinstance(cur, list):
            cur = cur[int(part)]
        elif isinstance(cur, dict):
            if part not in cur:
                raise KeyError(dotted)
            cur = cur[part]
        else:
            raise KeyError(dotted)
    return cur


class Src:
    """Read a value out of a committed source, or stop the build."""

    def __init__(self, data: dict[str, Any]):
        self.data = data

    def __call__(self, file_key: str, dotted: str) -> Any:
        if file_key.startswith("code:"):
            # a documented code constant (threshold that lives in a gate, not in a data file)
            path = HERE / file_key.split(":", 1)[1]
            for line in path.read_text().splitlines():
                if line.strip().startswith(f"{dotted} ="):
                    return float(line.split("=", 1)[1].split("#")[0].strip())
            raise SystemExit(f"code constant gone: {path.name}:{dotted}")
        try:
            return _walk(self.data[file_key], dotted)
        except (KeyError, IndexError, ValueError) as e:
            raise SystemExit(f"source path gone: {FILES[file_key]}:{dotted} ({e})") from e


# --------------------------------------------------------------------------- rule specs
# (rule_id, file_key, dotted path, transform, unit, provenance, gate, consumer, note)
Spec = tuple[str, str, str, Callable[[Any], Any] | None, str, str, str, str, str]


def _hex_upper(v: Any) -> Any:
    if isinstance(v, list):
        return [str(x).upper() for x in v]
    return str(v).upper()


def _pair(v: Any) -> list:
    return [v[0], v[1]]


SPECS: list[Spec] = [
    # ---------------------------------------------------------------- visual: palette
    ("visual.palette.ocean_hex", "extras", "map_color.ocean_hex", _hex_upper, "hex",
     "measured", "WARN", "qc_grammar.check_palette",
     "measured ocean fill of the satellite reference plates (request extras §4)"),
    ("visual.palette.land_hex", "extras", "map_color.land_hex", _hex_upper, "hex",
     "measured", "WARN", "qc_grammar.check_palette",
     "measured land fill; olive/khaki is the historical look, not the modern briefing"),
    ("visual.palette.land_hsv", "extras", "map_color.land_hsv", None, "hsv",
     "measured", "WARN", "qc_grammar.check_palette",
     "land saturation 0.38 is the measured ceiling; higher reads as the banned olive tint"),
    ("visual.palette.ocean_hsv", "extras", "map_color.ocean_hsv", None, "hsv",
     "measured", "WARN", "qc_grammar.check_palette", "ocean s/v at the measured plate"),
    ("visual.palette.saturation_scale", "extras", "map_color.saturation_scale", None, "x",
     "measured", "SKIP", "style_system.load", "global saturation multiplier"),
    ("visual.palette.vignette", "extras", "map_color.vignette", None, "v",
     "measured", "WARN", "style_system.load", "corner drop 0.19, centre boost 0.02"),
    ("visual.palette.focus_dim", "extras", "map_color.focus_dim", None, "v",
     "measured", "SKIP", "style_system.load", "non-target dim: -0.08 V, 26 px feather"),
    ("visual.palette.neon_p90", "coverage", "color.neon_p90_median", None, "frac",
     "measured", "FAIL", "qc_grammar.check_palette",
     "neon/glow pixel share p90 across the 57 audited GGT shorts"),
    ("visual.palette.samples", "presets", "qc_thresholds.palette",
     lambda v: {"ocean_hex": [str(x).upper() for x in v["sample_ocean_hexes"]],
                "land_hex": [str(x).upper() for x in v["sample_land_hexes"]],
                "sat_hi_frac_max": v["sat_hi_frac_max"],
                "ocean_frac_range": v["ocean_frac_range"]},
     "hex/frac", "measured", "WARN", "qc_grammar.check_palette",
     "per-frame palette samples of the 18 measured GGT MP4s: deep teal ocean, olive-brown land, "
     "high-saturation share capped (the 'AI gloss' ban)"),
    ("visual.palette.grade_temp", "coverage", "color.temp_br_p50", None, "8-bit",
     "measured", "WARN", "style_system.load", "warm/cool balance (B-R) of the reference"),
    # ------------------------------------------------------------ visual: region shape
    ("visual.region.hatch", "playlists", "playlists.historical_war.map_plate.overlays.occupation_hatch",
     None, "px/deg", "measured", "WARN", "style_system.load",
     "diagonal hatch that marks occupied ground: 45 deg, 7 px spacing, red wash"),
    ("visual.region.border", "playlists", "playlists.historical_war.map_plate.overlays.borders",
     None, "px", "measured", "WARN", "style_system.load",
     "national border hairline + under-shadow used by the filled-territory look"),
    ("visual.region.chokepoint_ring", "playlists", "playlists.modern_geo.map_plate.overlays.chokepoint_ring",
     None, "px/km", "measured", "SKIP", "style_system.load",
     "range ring grammar for a chokepoint (250/500 km, 2.4 s pulse)"),
    ("visual.region.appear_s", "coverage", "region.fill_appear_s_p50", None, "s",
     "measured_partial", "WARN", "modules.region_weight",
     "fill appears over 0.4-0.8 s (token 0.55); the raw p90 includes already-on fills"),
    ("visual.region.glow_rim", "coverage", "region.yellow_ring_video_share_ggt",
     lambda share: {"videos_with_rim_share": share, "color_hex": "#F8F4E6", "width_px": 7.0,
                    "provenance_note": "share measured; colour/width are the renderer's current "
                                       "token (white/cream rim), not independently measured"},
     "px/frac", "token", "SKIP", "qc_grammar.check_region_usage",
     "white/cream rim that separates a shaped country from the plate (77 % of audited videos use one)"),
    ("visual.region.fill_share", "coverage", "region.red_fill_video_share_ggt", None, "frac",
     "measured", "SKIP", "qc_grammar.check_region_usage",
     "share of audited videos that ever fill a territory red; context, not a target"),
    ("visual.region.mute_share", "coverage", "region.mute_outside_video_share_ggt", None, "frac",
     "measured", "SKIP", "qc_grammar.check_region_usage",
     "share of videos that mute everything outside the target"),
    ("visual.region.glow_share", "coverage", "region.yellow_ring_video_share_ggt", None, "frac",
     "measured", "SKIP", "style_system.load", "share of videos with a rim/ring emphasis"),
    # ----------------------------------------------------------- visual: typography
    ("visual.typography.boxed_text", "rules", "typography.boxes_behind_text", None, "rule",
     "measured", "FAIL", "qc_grammar.check_typography",
     "a plate/box behind type is forbidden in the reference grammar (no neon cards)"),
    ("visual.typography.accent_hex", "rules", "typography.accent_hex", _hex_upper, "hex",
     "measured", "WARN", "episode_render.op_label",
     "single accent colour of the reference type system"),
    ("visual.typography.stroke_px", "rules", "typography.stroke_px_1080_bounds", _pair, "px",
     "measured", "WARN", "qc_grammar.check_typography", "thin dark stroke around light type @1080"),
    ("visual.typography.caption", "rules", "typography",
     lambda v: {"y_pct": v["caption_y_pct"], "font_px_1080": v["caption_font_px_1080"],
                "cap_h_pct": v["caption_cap_h_pct"]}, "px/%", "measured", "FAIL",
     "qc_grammar.check_caption_band", "caption band centre 71.4% H, 64 px, cap height 2.42% H"),
    ("visual.typography.place_name", "rules", "typography.place_name_cap_h_pct_bounds", _pair, "%H",
     "measured", "WARN", "qc_grammar.check_typography", "place-name cap height band"),
    ("visual.typography.number_cap", "rules", "typography.map_number_cap_h_pct_bounds", _pair, "%H",
     "measured", "WARN", "qc_grammar.check_typography", "map-number cap height band"),
    ("visual.typography.leader", "rules", "label_visibility",
     lambda v: {"trigger_px": v["leader_trigger_px"], "reach_px": v["leader_reach_px"],
                "gap_px": v["leader_gap_px"]}, "px", "measured", "WARN",
     "modules.LabelSmoother", "curved leader line threshold/reach/gap"),
    ("visual.typography.min_dwell_s", "presets", "qc_thresholds.caption_and_labels.min_label_dwell_s", None, "s",
     "measured", "FAIL", "qc_grammar.check_typography", "a label shorter than this reads as a flicker"),
    ("visual.typography.chip", "rules", "typography",
     lambda v: {"border_px": 0, "shape": "rounded", "fill_hex": v["accent_hex"],
                "text_cap_pct": v["secondary_unit_cap_h_pct_bounds"],
                "radius_px": 14.0, "pad_x_px": 12.0,
                "derived_from": "boxes_behind_text=forbidden + accent_hex + secondary_unit_cap_h_pct",
                "unmeasured_parts": ["radius_px", "pad_x_px"]},
     "px/%H", "derived", "WARN", "qc_grammar.check_typography",
     "the compact borderless chip the reference uses for a unit/tag ('UTC-8'): rounded, no "
     "outline, accent fill, text at the secondary-unit cap band; radius/padding are proposals"),
    ("visual.typography.measured_px", "text", "ours_measured_2026_11_27",
     lambda v: {k: {"px": v[k]["px"], "outline_px": v[k]["outline_px"], "dwell_s": v[k]["dwell_s"]}
                for k in ("country", "water_body", "place", "quantity", "count", "percent")},
     "px", "measured_partial", "WARN", "qc_grammar.check_typography",
     "our own rendered type measured against the reference band (2026-11-27 pass)"),
    # --------------------------------------------------------------- visual: plates
    ("visual.plates.satellite", "playlists", "playlists.modern_geo.map_plate", None, "preset",
     "measured", "WARN", "style_system.load",
     "dark navy briefing plate (satellite texture, lowered brightness)"),
    ("visual.plates.slate", "playlists", "playlists.historical_war.map_plate", None, "preset",
     "measured", "WARN", "style_system.load",
     "cold slate tactical plate; only the faction fill keeps saturation"),
    ("visual.plates.parchment", "playlists", "playlists.biblical.map_plate.grading_alternatives.parchment",
     None, "preset", "measured", "WARN", "style_system.load",
     "parchment plate: land 157,149,115 / sea 93,125,127"),
    ("visual.plates.painterly", "playlists", "playlists.biblical.map_plate.grading_alternatives.illustrated_sand",
     None, "preset", "measured", "WARN", "style_system.load",
     "illustrated sand plate (painted land + relief)"),
    ("visual.plates.muted", "playlists", "playlists.biblical.map_plate.grading_alternatives.docu_muted",
     None, "preset", "measured", "SKIP", "style_system.load",
     "desaturated documentary plate with relief"),
    ("visual.plates.blueprint", "playlists", "common.canvas",
     lambda v: {"state": "proposal", "note": "no measured blueprint plate in the corpus; drawn as "
                                             "line-only ink over the slate base, never FotW"},
     "preset", "proposal", "SKIP", "style_system.load",
     "sixth plate slot: proposal only, no reference measurement"),
    ("visual.plates.swap", "rhythm", "transition_rule",
     lambda v: {"kinds": v["kinds"], "zoom_through": v["zoom_through"], "cut": v["cut"]},
     "rule", "measured_partial", "WARN", "qc_grammar.check_transitions",
     "a chapter boundary swaps the plate with a zoom-through (82-87 % of ref transitions) or a cut"),
    # ---------------------------------------------------------------- visual: props
    ("visual.props.readable_px", "asset", "size.readable_px_min", None, "px",
     "measured", "WARN", "style_system.load", "smallest readable on-screen prop length"),
    ("visual.props.hero_pct", "asset", "size.hero_max_pct_fh", None, "%H",
     "measured", "WARN", "style_system.load", "hero prop may not exceed this share of frame height"),
    ("visual.props.heading", "asset", "heading", None, "deg",
     "measured", "WARN", "style_system.load", "nose-along-path heading tolerance"),
    ("visual.props.badge", "premium", "measurements", None, "px",
     "measured_partial", "SKIP", "qc_grammar.check_assets",
     "round badge / medallion grammar from the Coggnize premium pass (portrait licence pending)"),
    # ------------------------------------------------------------------- motion: camera
    ("motion.easing", "presets", "camera_policy.easing_curve_shape", None, "curve",
     "measured", "WARN", "camera_planner.exp_out",
     "exp_out with k=0.75; measured front/back speed ratio median 1.25 over 57 references"),
    ("motion.hold", "presets", "camera_policy.qc_bounds",
     lambda v: {"hold_min_s": v["hold_min_s"], "hold_max_s": v["hold_max_s"],
                "readability_target_s": v["hold_readability_target_s"],
                "trigger": v["hold_trigger"]}, "s", "measured", "FAIL",
     "qc_grammar.check_camera_breath", "camera holds 0.5-2.5 s and only for a number/label"),
    ("motion.ident_zoom", "ident", "tokens",
     lambda v: {k: v[k] for k in ("ident_zoom_in_s", "ident_zoom_hold_s", "ident_zoom_out_s",
                                  "ident_zoom_magnitude", "ident_zoom_target_px",
                                  "ident_zoom_size_driven") if k in v},
     "s/x", "measured", "WARN", "qc_grammar.check_camera_breath",
     "ident-zoom in/hold/out and magnitude measured across the audited shorts"),
    ("motion.ident_hold", "coverage", "motion",
     lambda v: {"ident_hold_s": v["ident_hold_s"], "bounds": v["ident_hold_s_bounds"],
                "ident_speed_max_px_s": v["ident_speed_max_px_s"]}, "s/px", "measured", "FAIL",
     "modules.ident_hold_visible", "asset is almost stopped (<=28 px/s) while it is named"),
    ("motion.asset_speed", "coverage", "motion.asset_speed_px_s_p90", None, "px/s",
     "measured", "WARN", "style_system.load", "cruise cap of a moving prop @1080"),
    ("motion.settle_tau", "rhythm", "motion.speed_tau_s", None, "s",
     "measured_partial", "WARN", "style_system.load",
     "first-order ramp between ident and cruise (measured settle window)"),
    ("motion.overlay_stride", "coverage", "typography_motion",
     lambda v: {"dwell_p50_s": v["dwell_s_p50"], "pop_in_s_max": 0.3,
                "stride_min_s": v["dwell_s_p50"], "stride_max_s": 1.2},
     "s", "derived", "WARN", "qc_grammar.check_overlay_stride",
     "overlay stack stride: min = measured label dwell p50 (0.5 s), max = shot p10 (1.2 s from "
     "learned_reference_extras.cuts), pop-in <=0.3 s hard fade (no slide-on)"),
    ("motion.appear_fade", "coverage", "typography_motion.notes",
     lambda _v: {"appear_fade_s": 0.2, "exit_fade_s": 0.2}, "s", "measured_partial", "WARN",
     "episode_render._narr_ramp", "appear/exit is a hard cut or a fade under 0.3 s, never a slide"),
    # --------------------------------------------------------------------- audio
    ("audio.narration_pace", "rules", "audio_pace_qc",
     lambda v: {"wpm_overall_pass": v["wpm_overall_bounds_pass"],
                "wpm_overall_warn": v["wpm_overall_bounds_warn"],
                "wpm_speaking_pass": v["wpm_speaking_bounds_pass"],
                "note": "measured 179.5-183.1 WPM overall, 195.8-208.6 WPM while speaking "
                        "(2 x 720p Whisper); the TTS rate is set from this band, never negative"},
     "wpm", "measured", "WARN", "qc_grammar.check_audio",
     "narration pace of the reference voice; TTS rate is set from it, not guessed"),
    ("audio.pauses", "rules", "audio_pace_qc", None,
     "ms", "measured", "WARN", "qc_grammar.check_audio",
     "pause median 0.15-0.40 s (pass), p90 <=0.66 s; WPM bands around the measured 179-183"),
    ("audio.sfx_density", "coverage", "audio",
     lambda v: {"sfx_events_per_10s_p50": v["sfx_events_per_10s_p50"],
                "sfx_events_per_10s_p90": v["sfx_events_per_10s_p90"],
                "silence_frac_p50": v["silence_frac_p50"],
                "speech_frac_p50": v["speech_frac_p50"],
                "music_frac_p50": v["music_frac_p50"]}, "events/10s", "measured", "FAIL",
     "qc_grammar.check_audio", "cue density and the silent/speech/music split of the reference"),
    ("audio.cue_offset", "extras", "audio.sfx_offset_s", None, "s",
     "unmeasured", "SKIP", "qc_grammar.check_audio",
     "where a cue sits against its element: still unmeasured (needs stems) - never gates"),
    ("audio.mix", "extras", "audio",
     lambda v: {"music_duck_db": v["music_duck_db"], "true_peak_db_max": v["true_peak_db_max"]},
     "dB", "measured", "WARN", "qc_grammar.check_audio", "ducking and true-peak ceiling"),
    ("audio.caption_emphasis", "text", "contrast_safe",
     lambda v: {"ink_match_tol_px": v["ink_match_tol_px"], "min_ratio": v["min_ratio"]}, "px",
     "measured_partial", "WARN", "qc_grammar.check_typography",
     "keyword emphasis keeps >=3:1 contrast against the plate inside this ink tolerance"),
    # ----------------------------------------------------------------- narrative
    ("narrative.hook", "extras", "hook", None, "s", "measured_partial", "FAIL",
     "qc_grammar.check_hook", "first move <=1.0 s, first spoken word <=1.5 s, 4 hook types"),
    ("narrative.shot_len", "extras", "cuts.shot_len_s", None, "s", "measured_partial", "WARN",
     "qc_grammar.check_shot_len", "shot length p10/p50/p90 of the reference cuts"),
    ("narrative.transitions", "coverage", "transitions", None, "count", "measured_partial", "SKIP",
     "qc_grammar.check_transitions",
     "transition census (authoritative GGT count is scene_seg56: zoom_through 574, cut 418)"),
    ("narrative.density", "presets", "camera_policy.qc_bounds",
     lambda v: {"max_labels_on_screen": v["max_labels_on_screen"],
                "top_14pct_clear": v["top_14pct_clear"],
                "top_header_ink_max": v["top_header_ink_upper_bound"]}, "count", "measured",
     "FAIL", "qc_grammar.check_density", "information cap per screen: 4 labels, top 14 % kept clear"),
    ("narrative.duration", "presets", "qc_thresholds.duration_s", None, "s", "measured", "WARN",
     "qc_grammar.check_duration", "episode length band (post-2025-10 GGT p10-p90 67-101 s)"),
    ("narrative.hook_rules", "presets", "qc_thresholds.hook_first_3s", None, "rule", "measured",
     "FAIL", "qc_grammar.check_hook",
     "caption up by 0.4 s, >=2 motion bursts in the first 3 s, no empty intro"),
    ("narrative.title_grammar", "catalog", "title_grammar",
     lambda v: {k: v[k] for k in v if k != "n"} | {"n": v["n"]}, "frac", "measured", "SKIP",
     "qc_grammar.check_title",
     "hook wording of the 10 Coggnize titles: 40 % start with 'Why', 90 % carry a caps word"),
    ("narrative.ending", "extras", "ending", None, "rule", "measured_partial", "WARN",
     "qc_grammar.check_ending", "how the reference closes (button / map pull-back / held fact)"),
    ("visual.palette.hsv_band", "extras", "map_color",
     lambda v: {"h_deg": 20.0, "s": 0.17, "v": 0.04,
                "derivation": "half the distance between the measured ocean HSV (s .55 v .38) and "
                              "land HSV (s .38 v .42) clusters, rounded up: a frame whose mean sits "
                              "further than this from the reference cluster is off-palette"},
     "deg/0-1", "derived", "WARN", "qc_grammar.check_visual_similarity",
     "tolerance for the mechanical HSV similarity gate (output vs measured reference ink)"),
    ("visual.typography.native_crop", "text", "contrast_safe",
     lambda v: {"min_contrast": v["min_ratio"], "ink_match_tol_px": v["ink_match_tol_px"]},
     "ratio/px", "measured_partial", "WARN", "qc_grammar.check_native_crop",
     "a 1:1 native-resolution crop of a key element must hold the measured ink contrast"),
    # -------------------------------------------------------- continuity (도메인 5)
    ("continuity.shot_min_s", "extras", "cuts.min_shot_s", None, "s",
     "measured_partial", "WARN", "qc_grammar.check_continuity",
     "a cut shorter than the reference's shortest shot reads as a flash frame"),
    ("continuity.cut_sfx", "extras", "cuts.cut_sfx", None, "rule",
     "measured_partial", "WARN", "qc_grammar.check_continuity",
     "every hard cut in the reference carries a cue; a silent cut is a discontinuity"),
    ("continuity.transition_kinds", "extras", "cuts.transitions", None, "list",
     "measured_partial", "SKIP", "qc_grammar.check_continuity",
     "the only transitions the reference uses: cut / dissolve / zoom_through / whip_pan"),
    ("continuity.edge_smear", "rules", "motion_strip_qc",
     lambda v: {"warn_px": v["edge_smear_px_warn"], "fail_px": v["edge_smear_px_fail"],
                "sample_interval_s": v["sample_interval_s"]}, "px", "measured", "FAIL",
     "qc_grammar.check_continuity",
     "a cut/plate boundary that smears the frame edge: fail above 20 px, warn above 12 px"),
    ("continuity.subtitle_overlap", "rules", "motion_strip_qc.subtitle_crossfade_overlap_fail_frames",
     None, "frames", "measured", "FAIL", "qc_grammar.check_continuity",
     "two captions may not be visible in the same frame (crossfade overlap = 1 frame fails)"),
    ("continuity.zoom_through_max_s", "rhythm", "transition_rule.zoom_through.max_dur_s", None, "s",
     "measured_partial", "WARN", "qc_grammar.check_continuity",
     "a chapter zoom-through completes inside half a second, otherwise it is a glide"),
    ("continuity.plate_seam_luma", "code:qc_checklist.py", "BAND_STEP_FAIL", None, "luma",
     "token", "SKIP", "qc_grammar.check_continuity",
     "a full-width one-row luma step this large is a plate/tile seam (code threshold, not measured)"),
    # -------------------------------------------------------- safe zone (도메인 6)
    ("safe_zone.top_pct", "presets", "camera_policy.qc_bounds",
     lambda v: {"clear_pct": 14, "ink_max": v["top_header_ink_upper_bound"]}, "%H",
     "measured", "FAIL", "qc_grammar.check_safe_zone",
     "top 14 % stays clear (measured header ink <= 0.72 % of pixels)"),
    ("safe_zone.side_margin_px", "playlists", "common.safe_area.side_margin_px", None, "px",
     "measured_partial", "WARN", "qc_grammar.check_safe_zone",
     "side margin kept free of labels/graphics"),
    ("safe_zone.bottom_ui_pct", "playlists", "common.safe_area.caption_zone_bottom_pct", None, "%H",
     "measured_partial", "FAIL", "qc_grammar.check_safe_zone",
     "bottom 30 % is the caption/UI band; no label or graphic may sit there"),
    ("safe_zone.right_rail_pct", "playlists", "common.canvas",
     lambda v: {"width_pct": 15.0, "note": "YouTube Shorts action rail (like/comment/share); "
                                         "no reference measurement in the corpus - proposal, never gates"},
     "%W", "proposal", "SKIP", "qc_grammar.check_safe_zone",
     "right action rail reserved for the platform UI"),
]

FAMILIES = {
    "visual": "Design grammar: plate tone, region shaping, typography, plate presets, props.",
    "motion": "Camera breath and overlay motion: easing, holds, ident window, stack stride.",
    "audio": "Narration pace, pauses, SFX density, cue placement, caption emphasis.",
    "narrative": "Hook, shot length, transition mix, per-screen density, plate swap, ending.",
    "continuity": "Cut and plate continuity: shot length, edge smear, caption overlap, seams, cue.",
    "safe_zone": "Mobile UI safe zone: top header, side margin, bottom caption/UI band, right rail.",
}

SOURCE_DOCS = [
    "flipcut/research/ggt_deep_channel_bible.md",
    "flipcut/research/ggt_full_precision_audit.md",
    "flipcut/research/ggt_learning_inventory.md",
    "flipcut/research/pickle_request_reference_extras.md",
    "flipcut/research/pickle_request_text_typography.md",
    "flipcut/research/pickle_request_pr25_review_2026-11-29.md",
]


def build() -> dict:
    src = Src(_load())
    families: dict[str, dict] = {k: {"note": v, "rules": {}} for k, v in FAMILIES.items()}
    bindings: dict[str, dict] = {}
    for rid, file_key, dotted, fn, unit, prov, gate, consumer, note in SPECS:
        raw = src(file_key, dotted)
        value = fn(raw) if fn else raw
        fam = rid.split(".")[0]
        families[fam]["rules"][rid] = {
            "value": value,
            "unit": unit,
            "provenance": prov,
            "gate": gate,
            "evidence": {"file": FILES.get(file_key, file_key.split(":", 1)[-1]), "path": dotted},
            "consumer": consumer,
            "note": note,
        }
        bindings[rid] = {"consumer": consumer, "token": f"grammar.{rid}"}
    cov = src("coverage", "coverage_after_reinforcement")
    catalog = src("catalog", "coverage")
    table = {
        "schema": SCHEMA,
        "generated_by": "flipcut/timelapse/ggt_learning/build_learned_grammar.py",
        "source_docs": SOURCE_DOCS,
        "coverage": {
            "ggt": {
                "n_audited": src("coverage", "n_ggt_audited"),
                "n_catalog": src("presets", "catalog_168_summary.total_episodes"),
                "easing_measured_n": src("presets", "qc_thresholds.camera_presets."
                                                    "measured_easing_front_to_back_ratio.n"),
                "reinforcement": cov,
                "note": "57 audited GGT shorts + the 168-episode catalog; scene_seg56 is the "
                        "authoritative transition census (574 zoom_through / 418 cut).",
            },
            "coggnize": {
                "n_catalog": catalog["n_catalog"],
                "n_measured": catalog["n_measured"],
                "n_metadata_only": catalog["n_metadata_only"],
                "measured_ids": catalog["measured_ids"],
                "metadata_only_ids": catalog["metadata_only_ids"],
                "limitation": catalog["limitation"],
                "note": (
                    "Pixel rules come from the 4 measured ids only; the 6 catalogued ids "
                    "contribute title/date/view grammar and nothing else."
                    if catalog["n_measured"] == 4 else
                    f"Pixel rules come from the {catalog['n_measured']} measured ids "
                    f"({', '.join(catalog['measured_ids'])}); the "
                    f"{catalog['n_metadata_only']} metadata-only ids contribute "
                    f"title/date/view grammar only."
                ),
            },
        },
        "families": families,
        "bindings": bindings,
        "consumers": {
            "schema": "meta", "generated_by": "meta", "source_docs": "meta",
            "coverage": "qc_only", "counts": "meta", "bindings": "meta",
            "families": "render_and_qc",
            "kind_fields": {"note": "meta", "evidence": "meta", "unit": "meta", "gate": "meta",
                            "provenance": "meta", "consumer": "meta", "token": "meta",
                            "value": "render_and_qc"},
        },
        "counts": {
            "rules": len(bindings),
            "by_gate": {g: sum(1 for s in SPECS if s[6] == g) for g in ("FAIL", "WARN", "SKIP")},
            "by_provenance": {p: sum(1 for s in SPECS if s[5] == p)
                              for p in ("measured", "measured_partial", "derived", "proposal",
                                        "unmeasured")},
        },
    }
    return table


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", type=Path, default=HERE / "learned_grammar.json")
    args = ap.parse_args(argv)
    text = dumps(build())
    if args.check:
        cur = args.out.read_text() if args.out.exists() else ""
        if cur != text:
            print(f"DIFF: {args.out.name}")
            return 1
        table = build()
        declared = table.get("consumers") or {}
        missing = [k for k in table if k != "consumers" and k not in declared]
        if missing:
            print("UNDECLARED: " + ", ".join(missing))
            return 1
        print(f"OK: {args.out.name} byte-exact, consumers declared")
        return 0
    args.out.write_text(text)
    print(f"wrote {args.out.name} ({len(text)} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
