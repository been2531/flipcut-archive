#!/usr/bin/env python3
"""Six-domain extraction for one audited video, and the merge back into the SSOT inputs.

`audit_coverage.audit_video` measures a video once (pixels, colour, motion, audio, type/cuts).
This module re-reads that record and answers, for every one of the 74 grammar rules, "what does
this video actually show for it" — split into the six domains the checklist uses:

    visual (design) · motion · audio · narrative · continuity · safe_zone

Three honest outcomes per rule:

  * a measured value with the record path it came from (per-video evidence);
  * ``not_per_video`` with the reason, for rules that are style decisions (plate presets,
    title grammar) or that need instrumentation the audit pass does not have (native-resolution
    stroke width, event-aligned ident zoom, transcript-based WPM);
  * ``no_data`` when the record is missing the field (an older per-video JSON).

The merge writes ``inputs/coggnize_measured_extra.json`` (per-video evidence, idempotent) and
folds the exactly-addable fields into ``learned_coverage.json``. Pooled statistics (medians over
57 GGT + 4 Coggnize videos) are *not* re-derived here — they would need the 57 GGT MP4s on disk
(`--full-corpus` does that on the bot PC). They are listed as kept, never silently replaced.

Run as part of run_bot_learning.py; direct use:

    python3 six_domain.py --per-video coverage_audit/per_video/YYW8gmXmQyE.json
    python3 six_domain.py --report          # coverage of the 74 rules in the committed tables
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from pathlib import Path
from typing import Any, Callable

HERE = Path(__file__).resolve().parent
EXTRA = HERE / "inputs" / "coggnize_measured_extra.json"
COVERAGE = HERE / "learned_coverage.json"
GRAMMAR = HERE / "learned_grammar.json"
SCHEMA = "flipcut.coggnize_measured_extra/1.0"

DOMAINS = ("visual", "motion", "audio", "narrative", "continuity", "safe_zone")


def _walk(obj: Any, dotted: str) -> Any:
    cur = obj
    for part in dotted.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return None
    return cur


def _first(*dotted: str) -> Callable[[dict], Any]:
    """First non-None value among several record paths (a rule may have a p50 / p90 source)."""

    def f(rec: dict) -> Any:
        for d in dotted:
            v = _walk(rec, d)
            if v is not None:
                return v
        return None

    return f


def _appear_s(rec: dict) -> Any:
    vals = [e.get("appear_s") for evs in (rec.get("fill_onsets") or {}).values()
            for e in (evs or []) if e.get("appear_s") is not None]
    if not vals:
        return None
    vals.sort()
    return round(vals[len(vals) // 2], 2)


def _fill_hold_s(rec: dict) -> Any:
    vals = [e.get("hold_s") for evs in (rec.get("fill_onsets") or {}).values()
            for e in (evs or []) if e.get("hold_s") is not None]
    if not vals:
        return None
    vals.sort()
    return round(vals[len(vals) // 2], 2)


def _label_density(rec: dict) -> Any:
    n = _walk(rec, "text.map_labels_p90")
    return n


# rule_id -> (reader, note). A reader of None means "cannot be read from one video".
PER_VIDEO: dict[str, tuple[Callable[[dict], Any] | None, str]] = {
    # ---- visual / design ---------------------------------------------------------------
    "visual.palette.ocean_hex": (_first("palette.ocean_hex"), "dominant ocean cluster, audit res"),
    "visual.palette.land_hex": (_first("palette.land_hex"), "dominant land cluster, audit res"),
    "visual.palette.land_hsv": (_first("palette.land_hsv_median"), "median HSV of land cluster"),
    "visual.palette.ocean_hsv": (_first("palette.ocean_hsv_median"), "median HSV of ocean cluster"),
    "visual.palette.saturation_scale": (_first("palette.sat_hi_frac_p50"), "high-sat pixel share"),
    "visual.palette.vignette": (_first("palette.vignette_p50"), "corner/centre luma ratio"),
    "visual.palette.focus_dim": (_first("palette.focus_dim_p50"), "centre minus corner luma"),
    "visual.palette.neon_p90": (_first("color.neon_p90"), "neon pixel fraction p90"),
    "visual.palette.samples": (_first("palette.ocean_frac_p50", "palette.land_frac_p50"),
                               "ocean / land pixel share"),
    "visual.palette.grade_temp": (_first("color.temp_br_p50"), "B-R mid-frame proxy"),
    "visual.palette.hsv_band": (_first("palette.ocean_hsv_median"), "HSV band of the plate cluster"),
    "visual.region.chokepoint_ring": (_first("region_freq.yellow_ring"), "yellow ring frames"),
    "visual.region.appear_s": (_appear_s, "median rising edge of a region fill"),
    "visual.region.glow_rim": (_first("region_freq.yellow_ring"), "ring/rim frames"),
    "visual.region.fill_share": (_first("region_freq.red_fill"), "red fill frames"),
    "visual.region.mute_share": (_first("region_freq.mute_outside"), "muted-outside frames"),
    "visual.region.glow_share": (_first("region_freq.yellow_ring"), "glow frames"),
    "visual.typography.accent_hex": (_first("typography.accent_hex"), "accent type ink"),
    "visual.typography.caption": (_first("typography.caption_pct_h_p50"), "% of frame height"),
    "visual.typography.place_name": (_first("typography.place_name_pct_h_p50"), "%H of label"),
    "visual.typography.number_cap": (_first("typography.place_name_pct_h_p50"),
                                     "number caps share the label size (proxy)"),
    "visual.typography.min_dwell_s": (_first("text.dwell_s_p50"), "stable label run"),
    "visual.typography.measured_px": (_first("typography.place_name_px_p50"), "label px at 1080"),
    "visual.typography.boxed_text": (None, "a negative grammar rule; judged on renders by qc_grammar"),
    "visual.typography.stroke_px": (None, "needs a native-resolution stroke measurement"),
    "visual.typography.leader": (None, "curved leader geometry needs native resolution"),
    "visual.typography.chip": (None, "round-chip detector not part of the audit pass"),
    "visual.typography.native_crop": (None, "render-side gate (qc_grammar.check_native_crop)"),
    "visual.region.hatch": (None, "45-degree hatch stroke width: linework_policy, native res"),
    "visual.region.border": (None, "border hairline width: linework_policy, native res"),
    "visual.plates.satellite": (None, "plate choice is a style decision, not a video measurement"),
    "visual.plates.slate": (None, "plate choice is a style decision"),
    "visual.plates.parchment": (None, "plate choice is a style decision"),
    "visual.plates.painterly": (None, "plate choice is a style decision"),
    "visual.plates.muted": (None, "plate choice is a style decision"),
    "visual.plates.blueprint": (None, "proposal preset, no reference sample"),
    "visual.plates.swap": (None, "swap cadence needs a plate-identity classifier"),
    "visual.props.readable_px": (None, "prop size is asset-level, not measurable per video"),
    "visual.props.hero_pct": (None, "prop size is asset-level"),
    "visual.props.heading": (None, "prop heading is asset-level"),
    "visual.props.badge": (None, "prop badge is asset-level"),
    # ---- motion ------------------------------------------------------------------------
    "motion.hold": (_first("camera.hold_s_p50", "camera.static_frac"), "hold runs at 2 fps"),
    "motion.easing": (None, "needs an onset-curve fit between cuts; presets carry the GGT value"),
    "motion.ident_zoom": (None, "needs event-aligned caption timing"),
    "motion.ident_hold": (None, "needs event-aligned caption timing"),
    "motion.asset_speed": (None, "needs asset tracking (optical flow residual)"),
    "motion.settle_tau": (None, "settle needs sub-cut camera trace at full fps"),
    "motion.overlay_stride": (None, "overlay stacking needs per-overlay identity"),
    "motion.appear_fade": (None, "fade length is under the 2 fps sampling floor"),
    # ---- audio -------------------------------------------------------------------------
    "audio.sfx_density": (_first("audio.sfx_events_per_10s"), "event count per 10 s"),
    "audio.pauses": (_first("audio.pause_s_p50"), "silent runs 0.05-1.2 s"),
    "audio.mix": (_first("audio.speech_frac", "audio.music_frac"), "speech / music / silence split"),
    "audio.narration_pace": (None, "needs a transcript (WPM) — GGT corpus supplies the value"),
    "audio.cue_offset": (None, "needs separated stems"),
    "audio.caption_emphasis": (None, "render-side gate"),
    # ---- narrative ---------------------------------------------------------------------
    "narrative.hook": (_first("narrative.first_move_s", "narrative.first_cut_s"),
                       "first camera move / first cut"),
    "narrative.shot_len": (_first("narrative.shot_s_p50"), "shot length p50"),
    "narrative.transitions": (_first("transitions"), "transition census"),
    "narrative.density": (_label_density, "map labels p90 on screen"),
    "narrative.duration": (_first("duration_s"), "episode length"),
    "narrative.hook_rules": (_first("narrative.bursts_3s"), "motion bursts inside 3 s"),
    "narrative.title_grammar": (None, "channel-level metadata grammar (catalog, not pixels)"),
    "narrative.ending": (None, "ending shape needs a last-3-s classifier"),
    # ---- continuity --------------------------------------------------------------------
    "continuity.shot_min_s": (_first("continuity.shot_min_s"), "shortest shot"),
    "continuity.cut_sfx": (_first("continuity.cut_sfx_align_frac"), "cuts with an SFX within 0.15 s"),
    "continuity.transition_kinds": (_first("continuity.transition_kinds"), "kinds seen in this video"),
    "continuity.zoom_through_max_s": (_first("continuity.zoom_through_max_s"), "longest zoom-through"),
    "continuity.edge_smear": (None, "render-side gate (edge smear at cut boundary)"),
    "continuity.subtitle_overlap": (None, "render-side gate (caption crossfade)"),
    "continuity.plate_seam_luma": (None, "render-side gate (plate seam luma)"),
    # ---- safe zone ---------------------------------------------------------------------
    "safe_zone.top_pct": (_first("safe_zone.header_ink_p90", "safe_zone.header_ink_p50"),
                          "ink in the top 14 % band"),
    "safe_zone.side_margin_px": (_first("safe_zone.left_margin_ink_p50",
                                        "safe_zone.right_margin_ink_p50"), "ink in the 54 px margins"),
    "safe_zone.bottom_ui_pct": (_first("safe_zone.bottom_ui_ink_p50"), "ink in the bottom 30 %"),
    "safe_zone.right_rail_pct": (_first("safe_zone.rail_frames_with_ink"), "frames with ink in the rail"),
}

POOLED_FIELDS_KEPT = (
    "color.temp_br_p50", "color.neon_p90_median", "typography_motion.*", "audio.*",
    "region.fill_appear_s_p50", "region.red_fill_video_share_ggt",
    "region.mute_outside_video_share_ggt", "region.yellow_ring_video_share_ggt",
    "transitions.ggt_local", "transitions.ggt_scene_seg56", "motion.*", "fx.*", "arrows.*",
)


def rule_domains() -> dict[str, list[str]]:
    """Rule ids per domain, read from the built table (so the map cannot drift)."""
    table = json.loads(GRAMMAR.read_text())
    return {fam: sorted(v["rules"]) for fam, v in table["families"].items()}


def summarise(rec: dict) -> dict:
    """Six-domain view of one per-video audit record."""
    out: dict[str, Any] = {"id": rec.get("id"), "domains": {}, "not_per_video": {},
                           "no_data": [], "n_measured": 0}
    for fam, rids in rule_domains().items():
        block = {"rules": {}, "n_measured": 0, "n_not_per_video": 0}
        for rid in rids:
            reader, note = PER_VIDEO.get(rid, (None, "not mapped"))
            if reader is None:
                block["rules"][rid] = {"value": None, "evidence": None, "note": note}
                out["not_per_video"][rid] = note
                block["n_not_per_video"] += 1
                continue
            try:
                val = reader(rec)
            except Exception as e:  # a malformed record must not kill the run
                val = None
                note = f"reader failed: {e}"
            if val is None:
                block["rules"][rid] = {"value": None, "evidence": None, "note": note}
                out["no_data"].append(rid)
            else:
                block["rules"][rid] = {"value": val, "evidence": f"per_video:{rec.get('id')}", "note": note}
                block["n_measured"] += 1
                out["n_measured"] += 1
        out["domains"][fam] = block
    out["n_rules"] = sum(len(v) for v in rule_domains().values())
    return out


# --------------------------------------------------------------------------- merges

def _load_json(p: Path) -> dict:
    return json.loads(p.read_text()) if p.exists() else {}


def _dump(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def scoped_row(rec: dict, six: dict, meta: dict | None = None) -> dict:
    """One per-video row for inputs/coggnize_measured_extra.json (evidence, no derived claims)."""
    return {
        "id": rec["id"],
        "measured_on": (meta or {}).get("measured_on"),
        "mp4": (meta or {}).get("mp4") or rec.get("path"),
        "duration_s": rec.get("duration_s"),
        "sample_fps": rec.get("sample_fps"),
        "n_shots": rec.get("n_shots"),
        "transitions": rec.get("transitions"),
        "region_freq": rec.get("region_freq"),
        "audio": {k: v for k, v in (rec.get("audio") or {}).items()
                  if k in ("ok", "speech_frac", "music_frac", "silence_frac",
                           "sfx_events_per_10s", "pause_s_p50", "pause_s_p90")},
        "typography": rec.get("typography"),
        "narrative": rec.get("narrative"),
        "continuity": rec.get("continuity"),
        "safe_zone": rec.get("safe_zone"),
        "palette": rec.get("palette"),
        "six_domain": {fam: {"n_measured": b["n_measured"],
                             "values": {rid: r["value"] for rid, r in b["rules"].items()
                                        if r["value"] is not None}}
                       for fam, b in six["domains"].items()},
        "not_per_video": six["not_per_video"],
    }


def merge_extra(rows: list[dict], source: str = "run_bot_learning.py") -> dict:
    """Merge measured rows into inputs/coggnize_measured_extra.json (idempotent per id)."""
    doc = _load_json(EXTRA)
    vids = {r["id"]: r for r in doc.get("videos") or []}
    for r in rows:
        vids[r["id"]] = r
    doc = {
        "schema": SCHEMA,
        "generated_by": source,
        "what": "Per-video six-domain measurements taken on a host that can fetch the MP4s "
                "(the Grok bot PC). build_coggnize_catalog.py reads this file to mark an id "
                "measured; learned_coverage.json gets the exactly-addable fields folded in.",
        "videos": [vids[k] for k in sorted(vids)],
    }
    EXTRA.parent.mkdir(parents=True, exist_ok=True)
    EXTRA.write_text(_dump(doc))
    return doc


def merge_learned_coverage(base: dict, rows: list[dict]) -> tuple[dict, dict]:
    """Fold only the exactly-addable Coggnize fields; keep every pooled statistic.

    Additive: transition counts (a sum). Scoped: the red-fill video share over the audited
    Coggnize set (a mean of 0/1 outcomes, recoverable exactly from the 3-dp stored share).
    Everything measured over "all videos" (57 GGT + 4 Coggnize) is left untouched and reported.
    """
    import audit_coverage as A  # local import: keeps six_domain importable without cv2

    baseline = set(A.COG_IDS)
    new = [r for r in rows if r.get("id") and r["id"] not in baseline]
    report: dict[str, Any] = {"ids_added": [], "re_measured_not_folded": [], "fields": {}}
    out = json.loads(json.dumps(base))  # deep copy
    block = out.get("coggnize_measured") or {}
    already = set(block.get("ids_added") or [])
    add = [r for r in new if r["id"] not in already] if block else new
    report["re_measured_not_folded"] = sorted({r["id"] for r in rows if r["id"] in baseline})
    if not add:
        report["fields"]["n_cog_audited"] = {"value": out.get("n_cog_audited"), "changed": False}
        return out, report

    n_old = int(out.get("n_cog_audited") or len(baseline))
    trans = dict(((out.get("transitions") or {}).get("coggnize")) or {})
    for r in add:
        for k, n in (r.get("transitions") or {}).items():
            trans[k] = int(trans.get(k, 0) + int(n))
    out.setdefault("transitions", {})["coggnize"] = trans

    region = out.setdefault("region", {})
    share = float(region.get("red_fill_video_share_cog") or 0.0)
    positives = round(share * n_old)
    for r in add:
        if float((r.get("region_freq") or {}).get("red_fill") or 0.0) >= 0.08:
            positives += 1
    n_new = n_old + len(add)
    region["red_fill_video_share_cog"] = round(positives / max(1, n_new), 3)
    out["n_cog_audited"] = n_new

    block.update({
        "n_videos": n_new,
        "ids_added": sorted(already | {r["id"] for r in add}),
        "measured_on": (add[0].get("measured_on") if add else None),
        "source": "inputs/coggnize_measured_extra.json",
        "per_video": {r["id"]: {"duration_s": r.get("duration_s"),
                                "transitions": r.get("transitions"),
                                "audio": r.get("audio"),
                                "typography": {k: (r.get("typography") or {}).get(k)
                                               for k in ("caption_px_p50", "place_name_px_p50",
                                                         "accent_hex", "max_labels_on_screen")},
                                "safe_zone": r.get("safe_zone"),
                                "palette": {k: (r.get("palette") or {}).get(k)
                                            for k in ("ocean_hex", "land_hex", "vignette_p50")}}
                     for r in add},
        "folded_fields": ["n_cog_audited", "transitions.coggnize", "region.red_fill_video_share_cog"],
        "pooled_fields_kept": list(POOLED_FIELDS_KEPT),
        "note": "Pooled medians (57 GGT + 4 Coggnize) are unchanged: folding 6 more Coggnize "
                "videos into them needs the 57 GGT MP4s present and --full-corpus, which "
                "recomputes learned_coverage.json wholesale instead of merging.",
    })
    out["coggnize_measured"] = block
    report["ids_added"] = sorted(r["id"] for r in add)
    report["fields"] = {
        "n_cog_audited": {"value": n_new, "changed": True, "from": n_old},
        "transitions.coggnize": {"value": trans, "changed": True},
        "region.red_fill_video_share_cog": {"value": region["red_fill_video_share_cog"], "changed": True},
        "pooled": {"kept": list(POOLED_FIELDS_KEPT), "changed": False},
    }
    return out, report


def write_learned_coverage(doc: dict, backup: bool = True) -> Path | None:
    bak = None
    if backup and COVERAGE.exists():
        bak = COVERAGE.with_suffix(".json.bak")
        bak.write_text(COVERAGE.read_text())
    COVERAGE.write_text(_dump(doc))
    return bak


def rule_report() -> dict:
    """How much of the 74-rule table each source can speak to, for the summary report."""
    domains = rule_domains()
    tracks = 0
    per_domain = {}
    for fam, rids in domains.items():
        can = [r for r in rids if PER_VIDEO.get(r, (None,))[0] is not None]
        per_domain[fam] = {"rules": len(rids), "per_video_measurable": len(can),
                           "style_or_render_side": len(rids) - len(can)}
        tracks += len(can)
    return {"rules_total": sum(len(v) for v in domains.values()),
            "per_video_measurable": tracks, "domains": per_domain}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Six-domain extraction over a per-video audit record")
    ap.add_argument("--per-video", type=Path, action="append", default=[],
                    help="per_video/<id>.json written by audit_coverage.py")
    ap.add_argument("--report", action="store_true", help="print rule coverage of the 74 rules")
    ap.add_argument("--merge", action="store_true",
                    help="write inputs/coggnize_measured_extra.json and fold learned_coverage.json")
    args = ap.parse_args(argv)

    if args.report or not args.per_video:
        print(json.dumps(rule_report(), ensure_ascii=False, indent=1))
    rows, sixes = [], []
    for p in args.per_video:
        rec = json.loads(Path(p).read_text())
        six = summarise(rec)
        sixes.append(six)
        rows.append(scoped_row(rec, six))
        print(f"{rec.get('id')}: measured {six['n_measured']}/{six['n_rules']} rules, "
              f"no_data {len(six['no_data'])}")
    if args.merge and rows:
        merge_extra(rows)
        base = _load_json(COVERAGE)
        merged, rep = merge_learned_coverage(base, rows)
        write_learned_coverage(merged)
        print(json.dumps(rep, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
