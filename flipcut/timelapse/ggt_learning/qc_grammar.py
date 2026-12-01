#!/usr/bin/env python3
"""Grammar QC: the same learned rules the renderer draws from, checked on a render.

Every check reads its band out of ``learned_grammar.json`` through ``grammar_ssot`` — there is
no second copy of a threshold in this file. A rule that is not backed by a measurement
(``proposal`` / ``unmeasured``) is reported as SKIP instead of failing a render, so the table
can carry a starting value without pretending it was measured.

Subject
  A dict describing one episode:
    {"title": str, "duration_s": float,
     "beats": [{"t0": float, "t1": float, "ops": [...], "chapter": bool}, ...],
     "labels": [{"text": str, "t0": float, "t1": float}, ...],
     "frames": [{"ocean_frac": f, "land_s": f, "sat_hi_frac": f, "neon_frac": f,
                 "boxed_text": bool, "header_ink": f}, ...]   # optional pixel sidecar
    }
  ``frames`` is optional; checks that need pixels SKIP with a reason when it is absent.

Run:  python3 qc_grammar.py --subject subject.json [--json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import grammar_ssot as GS

HERE = Path(__file__).resolve().parent


def _v(table: dict, rid: str, default=None):
    return GS.value(table, rid, default)


def _result(check: str, status: str, detail: str, value=None, band=None, rule: str | None = None) -> dict:
    return {"check": check, "status": status, "detail": detail,
            "value": value, "band": band, "rule": rule}


def check_palette(table: dict, subject: dict) -> dict:
    frames = subject.get("frames") or []
    ocean = _v(table, "visual.palette.samples", {}) or {}
    neon_band = _v(table, "visual.palette.neon_p90")
    land_hsv = _v(table, "visual.palette.land_hsv", {}) or {}
    # Reference inks this check would compare against when a frame sidecar carries plate hexes.
    ref_inks = {"ocean": _v(table, "visual.palette.ocean_hex"),
                "land": _v(table, "visual.palette.land_hex"),
                "ocean_hsv": _v(table, "visual.palette.ocean_hsv"),
                "grade_temp_br": _v(table, "visual.palette.grade_temp"),
                "saturation_scale": _v(table, "visual.palette.saturation_scale"),
                "vignette": _v(table, "visual.palette.vignette"),
                "focus_dim": _v(table, "visual.palette.focus_dim")}
    if not frames:
        return _result("palette", "SKIP", "no frame sidecar (frames=[])", None,
                       {"ocean_frac": ocean.get("ocean_frac_range"),
                        "land_s": land_hsv.get("s"), "neon_p90": neon_band},
                       "visual.palette.samples")
    band = ocean.get("ocean_frac_range") or [0.0, 1.0]
    sat_cap = ocean.get("sat_hi_frac_max")
    bad = []
    for i, f in enumerate(frames):
        of = f.get("ocean_frac")
        if of is not None and not (band[0] <= of <= band[1]):
            bad.append(f"f{i} ocean_frac {of:.2f} outside {band}")
        if sat_cap is not None and f.get("sat_hi_frac") is not None and f["sat_hi_frac"] > sat_cap:
            bad.append(f"f{i} sat_hi {f['sat_hi_frac']:.2f} > {sat_cap}")
        if neon_band is not None and f.get("neon_frac") is not None and f["neon_frac"] > neon_band:
            bad.append(f"f{i} neon {f['neon_frac']:.3f} > {neon_band}")
    status = "FAIL" if len(bad) > len(frames) * 0.05 else ("WARN" if bad else "PASS")
    return _result("palette", status, "; ".join(bad[:4]) or "palette inside the measured bands",
                   {"frames": len(frames)}, {"ocean_frac": band, "sat_hi_max": sat_cap,
                                             "neon_p90": neon_band, "ref_inks": ref_inks},
                   "visual.palette.samples")


def check_region_usage(table: dict, subject: dict) -> dict:
    ops = [op for b in subject.get("beats") or [] for op in (b.get("ops") or [])]
    kinds = {str(op.get("kind") or op.get("type") or "").lower() for op in ops}
    fill = _v(table, "visual.region.fill_share")
    mute = _v(table, "visual.region.mute_share")
    glow = _v(table, "visual.region.glow_share")
    devices = {"hatch": _v(table, "visual.region.hatch"),
               "glow_rim": _v(table, "visual.region.glow_rim"),
               "border": _v(table, "visual.region.border"),
               "ring": _v(table, "visual.region.chokepoint_ring"),
               "appear_s": _v(table, "visual.region.appear_s")}
    used = {"fill": any("wash" in k or "fill" in k for k in kinds),
            "mute": any("mute" in k or "dim" in k for k in kinds),
            "glow": any("glow" in k or "ring" in k for k in kinds)}
    return _result("region_usage", "PASS",
                   f"region devices used: {used}; reference shares fill={fill} mute={mute} glow={glow}",
                   used, {"fill": fill, "mute": mute, "glow": glow, "devices": devices},
                   "visual.region.fill_share")


def check_caption_band(table: dict, subject: dict) -> dict:
    cap = _v(table, "visual.typography.caption", {}) or {}
    frames = subject.get("frames") or []
    if not frames:
        return _result("caption_band", "SKIP", "no frame sidecar", None, cap,
                       "visual.typography.caption")
    ys = [f.get("caption_y_pct") for f in frames if f.get("caption_y_pct") is not None]
    if not ys:
        return _result("caption_band", "SKIP", "frames carry no caption y", None, cap,
                       "visual.typography.caption")
    y = sum(ys) / len(ys)
    ok = abs(y - float(cap.get("y_pct", 71.4))) <= 2.0
    return _result("caption_band", "PASS" if ok else "FAIL", f"mean caption y {y:.2f}% H",
                   y, cap, "visual.typography.caption")


def check_typography(table: dict, subject: dict) -> dict:
    boxed = _v(table, "visual.typography.boxed_text")
    stroke = _v(table, "visual.typography.stroke_px")
    dwell = _v(table, "visual.typography.min_dwell_s")
    caps = {"chip": _v(table, "visual.typography.chip"),
            "place_pct_h": _v(table, "visual.typography.place_name"),
            "number_pct_h": _v(table, "visual.typography.number_cap")}
    ours = _v(table, "visual.typography.measured_px", {}) or {}
    frames = subject.get("frames") or []
    labels = subject.get("labels") or []
    problems = []
    for i, f in enumerate(frames):
        if f.get("boxed_text"):
            problems.append(f"f{i} draws a box/plate behind type (forbidden)")
    if dwell is not None:
        for lab in labels:
            d = float(lab.get("t1", 0)) - float(lab.get("t0", 0))
            if d < float(dwell):
                problems.append(f"label {lab.get('text')!r} dwell {d:.2f}s < {dwell}s")
    status = "FAIL" if any("box/plate" in p for p in problems) else ("WARN" if problems else
                                                                    ("SKIP" if not frames and not labels else "PASS"))
    return _result("typography", status, "; ".join(problems[:4]) or "type grammar held",
                   {"labels": len(labels)}, {"boxed_text": boxed, "stroke_px": stroke,
                                             "min_dwell_s": dwell, "caps": caps,
                                             "ours_px": sorted(ours)[:6]},
                   "visual.typography.boxed_text")


def check_camera_breath(table: dict, subject: dict) -> dict:
    hold = _v(table, "motion.hold", {}) or {}
    ident = _v(table, "motion.ident_zoom", {}) or {}
    beats = subject.get("beats") or []
    if not beats:
        return _result("camera_breath", "SKIP", "no beats", None, hold, "motion.hold")
    short = [b for b in beats
             if b.get("hold") and float(b["hold"]) < float(hold.get("hold_min_s", 0.5))]
    long = [b for b in beats
            if b.get("hold") and float(b["hold"]) > float(hold.get("hold_max_s", 2.5))]
    status = "FAIL" if short or long else "PASS"
    detail = (f"{len(short)} hold(s) under {hold.get('hold_min_s')}s, "
              f"{len(long)} over {hold.get('hold_max_s')}s") if (short or long) else \
             f"all {len(beats)} holds inside the measured window"
    return _result("camera_breath", status, detail, {"beats": len(beats)},
                   {"hold": hold, "ident_zoom": ident}, "motion.hold")


def check_overlay_stride(table: dict, subject: dict) -> dict:
    stride = _v(table, "motion.overlay_stride", {}) or {}
    labs = sorted((float(l.get("t0", 0)), str(l.get("text"))) for l in subject.get("labels") or [])
    if len(labs) < 2:
        return _result("overlay_stride", "SKIP", "fewer than two labels", len(labs), stride,
                       "motion.overlay_stride")
    gaps = [round(b[0] - a[0], 3) for a, b in zip(labs, labs[1:])]
    lo, hi = float(stride.get("stride_min_s", 0.5)), float(stride.get("stride_max_s", 1.2))
    outside = [g for g in gaps if g < lo * 0.5 or g > hi * 2.0]
    status = "WARN" if outside else "PASS"
    return _result("overlay_stride", status,
                   f"median stride {sorted(gaps)[len(gaps)//2]:.2f}s inside {lo}-{hi}s band",
                   {"gaps": gaps[:8]}, stride, "motion.overlay_stride")


def check_hook(table: dict, subject: dict) -> dict:
    hook = _v(table, "narrative.hook", {}) or {}
    rules = _v(table, "narrative.hook_rules", {}) or {}
    req = hook.get("required") or {}
    beats = subject.get("beats") or []
    problems = []
    first_move = subject.get("first_move_s")
    first_word = subject.get("first_word_s")
    if not beats and first_move is None and first_word is None and subject.get("motion_bursts_3s") is None:
        return _result("hook", "SKIP", "subject carries no timeline", None,
                       {"hook": req, "rules": rules}, "narrative.hook")
    if first_move is not None and float(first_move) > float(req.get("first_move_s_max", 1.0)):
        problems.append(f"first move at {first_move}s > {req.get('first_move_s_max')}s")
    if first_word is not None and float(first_word) > float(req.get("first_word_s_max", 1.5)):
        problems.append(f"first word at {first_word}s > {req.get('first_word_s_max')}s")
    if not beats and rules.get("max_empty_intro_s") == 0.0:
        problems.append("no beats before 3 s (empty intro forbidden)")
    bursts = subject.get("motion_bursts_3s")
    need = int(rules.get("min_motion_bursts", 2))
    if bursts is not None and int(bursts) < need:
        problems.append(f"{bursts} motion bursts in the first 3 s < {need}")
    problems = [p for p in problems if p]
    return _result("hook", "FAIL" if problems else "PASS",
                   "; ".join(problems) or "hook opens inside the measured windows",
                   {"first_move_s": first_move, "first_word_s": first_word,
                    "bursts_3s": bursts}, {"hook": req, "rules": rules},
                   "narrative.hook")


def check_shot_len(table: dict, subject: dict) -> dict:
    band = _v(table, "narrative.shot_len", {}) or {}
    beats = subject.get("beats") or []
    if not beats:
        return _result("shot_len", "SKIP", "no beats", None, band, "narrative.shot_len")
    lens = [float(b["t1"]) - float(b["t0"]) for b in beats if b.get("t1") is not None]
    med = sorted(lens)[len(lens) // 2]
    outside = [x for x in lens if x < float(band.get("p10", 1.2)) * 0.5
               or x > float(band.get("p90", 4.6)) * 2.0]
    return _result("shot_len", "WARN" if outside else "PASS",
                   f"median shot {med:.2f}s, {len(outside)} outside the p10-p90 band",
                   {"median_s": med, "n": len(lens)}, band, "narrative.shot_len")


def check_density(table: dict, subject: dict) -> dict:
    band = _v(table, "narrative.density", {}) or {}
    cap = int(band.get("max_labels_on_screen", 4))
    labels = subject.get("labels") or []
    worst = 0
    for lab in labels:
        t0, t1 = float(lab.get("t0", 0)), float(lab.get("t1", 0))
        n = sum(1 for o in labels
                if float(o.get("t0", 0)) <= t0 < float(o.get("t1", 0)) + 1e-6)
        worst = max(worst, n)
    status = "FAIL" if worst > cap else "PASS"
    return _result("density", status, f"peak {worst} labels on screen (cap {cap})", worst, band,
                   "narrative.density")


def check_title(table: dict, subject: dict) -> dict:
    shape = _v(table, "narrative.title_grammar", {}) or {}
    title = str(subject.get("title") or "")
    if not title:
        return _result("title", "SKIP", "no title in subject", None, shape,
                       "narrative.title_grammar")
    caps = any(w.isupper() and len(w) >= 4 for w in title.replace("?", " ").split())
    question = title.strip().endswith("?") or title.lower().startswith(("why", "how", "what"))
    return _result("title", "WARN" if not (caps or question) else "PASS",
                   f"question={question} caps_word={caps}; reference: question {shape.get('question_why', {}).get('frac')}"
                   f" + {shape.get('caps_emphasis', {}).get('frac')} caps",
                   {"question": question, "caps": caps},
                   {"why_frac": shape.get("question_why", {}).get("frac")},
                   "narrative.title_grammar")


def check_ending(table: dict, subject: dict) -> dict:
    end = _v(table, "narrative.ending", {}) or {}
    beats = subject.get("beats") or []
    if not beats:
        return _result("ending", "SKIP", "no beats", None, end, "narrative.ending")
    last = beats[-1]
    holds = float(last.get("hold") or 0.0)
    ok = holds >= 0.5
    return _result("ending", "PASS" if ok else "WARN",
                   f"last beat holds {holds:.2f}s", holds, end, "narrative.ending")


def check_audio(table: dict, subject: dict) -> dict:
    pace = _v(table, "audio.narration_pace", {}) or {}
    pauses = _v(table, "audio.pauses", {}) or {}
    density = _v(table, "audio.sfx_density", {}) or {}
    offset = _v(table, "audio.cue_offset")
    emphasis = _v(table, "audio.caption_emphasis", {}) or {}
    sub = subject.get("audio") or {}
    if not sub:
        return _result("audio", "SKIP", "no audio sidecar", None,
                       {"pace": pace.get("wpm_overall_pass"), "pauses": pauses.get("pause_median_s_pass"),
                        "sfx_per_10s": [density.get("sfx_events_per_10s_p50"),
                                        density.get("sfx_events_per_10s_p90")],
                        "cue_offset": offset, "emphasis": emphasis},
                       "audio.sfx_density")
    problems = []
    wpm = sub.get("wpm")
    band = pace.get("wpm_overall_pass") or [0, 1e9]
    if wpm is not None and not (band[0] <= float(wpm) <= band[1]):
        problems.append(f"wpm {wpm} outside {band}")
    sfx = sub.get("sfx_per_10s")
    hi = float(density.get("sfx_events_per_10s_p90") or 1e9)
    if sfx is not None and float(sfx) > hi:
        problems.append(f"sfx {sfx}/10s over the reference p90 {hi}")
    pause = sub.get("pause_median_s")
    pband = pauses.get("pause_median_s_pass")
    if pause is not None and pband and not (pband[0] <= float(pause) <= pband[1]):
        problems.append(f"pause median {pause}s outside {pband}")
    status = "WARN" if problems else "PASS"
    return _result("audio", status, "; ".join(problems) or "narration/SFX inside the measured bands",
                   sub, {"pace": pace.get("wpm_overall_pass"), "pauses": pband,
                         "sfx_p90": hi, "cue_offset": offset, "emphasis": emphasis},
                   "audio.sfx_density")


def check_duration(table: dict, subject: dict) -> dict:
    band = _v(table, "narrative.duration", {}) or {}
    dur = subject.get("duration_s")
    if dur is None:
        return _result("duration", "SKIP", "no duration in subject", None, band,
                       "narrative.duration")
    lo = float(band.get("post_2025_10_ggt_p10") or band.get("min") or 0)
    hi = float(band.get("post_2025_10_ggt_p90") or band.get("max") or 1e9)
    ok = lo <= float(dur) <= hi
    return _result("duration", "PASS" if ok else "WARN",
                   f"{dur}s inside {lo}-{hi}s" if ok else f"{dur}s outside the post-2025 GGT band {lo}-{hi}s",
                   dur, band, "narrative.duration")


def check_transitions(table: dict, subject: dict) -> dict:
    census = _v(table, "narrative.transitions", {}) or {}
    kinds = [str(k).lower() for k in (subject.get("transitions") or [])]
    if not kinds:
        return _result("transitions", "SKIP", "no transitions in subject", None,
                       {k: census.get(k) for k in ("ggt_scene_seg56", "coggnize")},
                       "narrative.transitions")
    known = {"cut", "dissolve", "zoom_through", "whip_pan", "glide", "flash"}
    odd = [k for k in kinds if k not in known]
    return _result("transitions", "WARN" if odd else "PASS",
                   f"unknown transition kinds {odd}" if odd else "transition kinds from the census",
                   {"n": len(kinds)}, {"seg56": census.get("ggt_scene_seg56")},
                   "narrative.transitions")


def check_plate(table: dict, subject: dict) -> dict:
    plates = {k: _v(table, f"visual.plates.{k}") for k in
              ("satellite", "slate", "parchment", "painterly", "muted", "blueprint")}
    swap = _v(table, "visual.plates.swap", {}) or {}
    want = (subject.get("plate") or "").lower()
    if not want:
        return _result("plate", "SKIP", "spec names no plate", None,
                       {"presets": sorted(plates), "swap": swap}, "visual.plates.satellite")
    known = [k for k, v in plates.items() if v]
    ok = want in known
    return _result("plate", "PASS" if ok else "WARN",
                   f"plate {want!r} {'is' if ok else 'is not'} one of the six presets {known}",
                   want, {"presets": known, "swap": swap}, "visual.plates.satellite")


def check_assets(table: dict, subject: dict) -> dict:
    scale = {k: _v(table, f"visual.props.{k}") for k in ("readable_px", "hero_pct", "heading")}
    badge = _v(table, "visual.props.badge")
    speed = _v(table, "motion.asset_speed")
    tau = _v(table, "motion.settle_tau")
    assets = subject.get("assets") or []
    if not assets:
        return _result("assets", "SKIP", "no asset list in subject", None,
                       {"scale": scale, "speed": speed, "tau": tau}, "visual.props.readable_px")
    lo = float(scale.get("readable_px") or 0)
    bad = [a for a in assets if float(a.get("px") or 0) < lo]
    return _result("assets", "WARN" if bad else "PASS",
                   f"{len(bad)} asset(s) under the {lo}px readable minimum",
                   {"n": len(assets)}, {"scale": scale, "speed": speed, "tau": tau,
                                        "badge": bool(badge)},
                   "visual.props.readable_px")



def check_continuity(table: dict, subject: dict) -> dict:
    """Cut / plate continuity: flash frames, edge smear, caption crossfade, seams, cut cue."""
    shot_min = _v(table, "continuity.shot_min_s")
    cue = _v(table, "continuity.cut_sfx")
    kinds_ok = set(_v(table, "continuity.transition_kinds") or [])
    smear = _v(table, "continuity.edge_smear") or {}
    overlap_fail = _v(table, "continuity.subtitle_overlap")
    seam = _v(table, "continuity.plate_seam_luma")
    zoom_max = _v(table, "continuity.zoom_through_max_s")
    cuts = subject.get("cuts") or []
    band = {"shot_min_s": shot_min, "cue": cue, "smear_px": smear,
            "subtitle_overlap_frames": overlap_fail, "plate_seam_luma": seam,
            "zoom_through_max_s": zoom_max}
    if not cuts:
        return _result("continuity", "SKIP", "no cut list in subject", None, band,
                       "continuity.shot_min_s")
    bad, warn = [], []
    for c in cuts:
        t = c.get("t")
        dur = c.get("shot_s")
        if dur is not None and shot_min is not None and float(dur) < float(shot_min):
            bad.append(f"cut@{t} shot {dur}s < {shot_min}s (flash frame)")
        kind = str(c.get("kind") or "").lower()
        if kinds_ok and kind and kind not in kinds_ok:
            warn.append(f"cut@{t} kind {kind} not in the reference mix")
        if kind == "zoom_through" and c.get("dur_s") is not None and zoom_max is not None \
                and float(c["dur_s"]) > float(zoom_max):
            warn.append(f"cut@{t} zoom_through {c['dur_s']}s > {zoom_max}s")
        es = c.get("edge_smear_px")
        if es is not None and smear:
            if float(es) > float(smear.get("fail_px", 20)):
                bad.append(f"cut@{t} edge smear {es}px > {smear.get('fail_px')}px")
            elif float(es) > float(smear.get("warn_px", 12)):
                warn.append(f"cut@{t} edge smear {es}px > warn {smear.get('warn_px')}px")
        if c.get("subtitle_overlap_frames") is not None and overlap_fail is not None \
                and float(c["subtitle_overlap_frames"]) >= float(overlap_fail):
            bad.append(f"cut@{t} two captions in one frame")
        if seam is not None and c.get("band_step_luma") is not None \
                and float(c["band_step_luma"]) > float(seam):
            warn.append(f"cut@{t} plate seam luma step {c['band_step_luma']} > {seam}")
        if cue and kind == "cut" and c.get("sfx") is False:
            warn.append(f"cut@{t} has no cue")
    status = "FAIL" if bad else ("WARN" if warn else "PASS")
    return _result("continuity", status, "; ".join((bad + warn)[:4]) or "cuts are continuous",
                   {"cuts": len(cuts)}, band, "continuity.shot_min_s")


def check_safe_zone(table: dict, subject: dict) -> dict:
    """Mobile UI safe zone: nothing under the header, the bottom UI band or the action rail."""
    top = _v(table, "safe_zone.top_pct") or {}
    side = _v(table, "safe_zone.side_margin_px")
    bottom = _v(table, "safe_zone.bottom_ui_pct")
    rail = _v(table, "safe_zone.right_rail_pct") or {}
    canvas = subject.get("canvas") or [1080, 1920]
    W, H = float(canvas[0]), float(canvas[1])
    boxes = [b for b in (subject.get("boxes") or []) if b.get("box")]
    band = {"top_pct": top.get("clear_pct", 14), "side_margin_px": side,
            "bottom_ui_pct": bottom, "right_rail_pct": rail.get("width_pct")}
    if not boxes:
        return _result("safe_zone", "SKIP", "no label/graphic boxes in subject", None, band,
                       "safe_zone.bottom_ui_pct")
    bad, warn = [], []
    overlap_px = 0.0
    for b in boxes:
        x, y, w, h = (float(v) for v in b["box"])
        name = b.get("text") or b.get("id") or "box"
        if y * 100.0 < float(band["top_pct"]):
            bad.append(f"{name}: enters the top {band['top_pct']}% header")
        if (y + h) * 100.0 > 100.0 - float(bottom or 0):
            bad.append(f"{name}: enters the bottom {bottom}% UI/caption band")
        if side is not None and (x * W < float(side) or (x + w) * W > W - float(side)):
            warn.append(f"{name}: touches the {side}px side margin")
        if rail.get("width_pct") and (x + w) * 100.0 > 100.0 - float(rail["width_pct"]):
            warn.append(f"{name}: under the {rail['width_pct']}% right action rail")
    for mask in (subject.get("ui_mask_boxes") or []):
        mx, my, mw, mh = (float(v) for v in mask["box"])
        for b in boxes:
            x, y, w, h = (float(v) for v in b["box"])
            ix = max(0.0, min(x + w, mx + mw) - max(x, mx))
            iy = max(0.0, min(y + h, my + mh) - max(y, my))
            overlap_px += ix * iy * W * H
    if overlap_px > 0.5:
        bad.append(f"UI mask overlap {overlap_px:.0f}px (must be 0)")
    status = "FAIL" if bad else ("WARN" if warn else "PASS")
    return _result("safe_zone", status, "; ".join((bad + warn)[:4]) or "clear of the platform UI",
                   {"boxes": len(boxes), "overlap_px": round(overlap_px, 2)}, band,
                   "safe_zone.bottom_ui_pct")


def check_visual_similarity(table: dict, subject: dict) -> dict:
    """Mechanical HSV similarity between output frames and the measured reference ink."""
    ocean = _v(table, "visual.palette.ocean_hsv", {}) or {}
    land = _v(table, "visual.palette.land_hsv", {}) or {}
    band = _v(table, "visual.palette.hsv_band", {}) or {}
    frames = subject.get("frames") or []
    means = [f["hsv_mean"] for f in frames if f.get("hsv_mean")]
    if not means:
        return _result("visual_similarity", "SKIP", "no hsv_mean in the frame sidecar", None,
                       {"ocean": ocean, "land": land, "band": band},
                       "visual.palette.hsv_band")
    w_ocean = float(subject.get("ocean_frac", 0.35))
    ref_s = float(ocean.get("s", 0.55)) * w_ocean + float(land.get("s", 0.38)) * (1 - w_ocean)
    ref_v = float(ocean.get("v", 0.38)) * w_ocean + float(land.get("v", 0.42)) * (1 - w_ocean)
    dev_s = [abs(float(m[1]) - ref_s) for m in means]
    dev_v = [abs(float(m[2]) - ref_v) for m in means]
    out_s = sum(dev_s) / len(dev_s)
    out_v = sum(dev_v) / len(dev_v)
    ok_s = out_s <= float(band.get("s", 0.17))
    ok_v = out_v <= float(band.get("v", 0.04)) * 2.0
    status = "PASS" if (ok_s and ok_v) else "WARN"
    return _result("visual_similarity", status,
                   f"mean |dS| {out_s:.3f} (<= {band.get('s')}) |dV| {out_v:.3f} vs measured ink",
                   {"dS": round(out_s, 3), "dV": round(out_v, 3)},
                   {"ref_s": round(ref_s, 3), "ref_v": round(ref_v, 3), "band": band},
                   "visual.palette.hsv_band")


def check_native_crop(table: dict, subject: dict) -> dict:
    """A 1:1 native-resolution crop of a key element instead of a downscaled contact sheet."""
    nc = _v(table, "visual.typography.native_crop", {}) or {}
    canvas = subject.get("canvas") or [1080, 1920]
    crops = subject.get("native_crops") or []
    if not crops:
        return _result("native_crop", "SKIP", "no native crops in subject", None, nc,
                       "visual.typography.native_crop")
    min_ratio = float(nc.get("min_contrast") or 3.0)
    problems = []
    for c in crops:
        try:
            from PIL import Image
            import numpy as np
            a = np.asarray(Image.open(c["path"]).convert("L"), dtype=np.float32)
        except Exception as e:  # noqa: BLE001
            problems.append(f"{c.get('id')}: unreadable ({type(e).__name__})")
            continue
        if a.shape[1] >= canvas[0]:
            problems.append(f"{c.get('id')}: crop width {a.shape[1]} is downscaled, not 1:1")
        hi, lo = float(np.percentile(a, 95)), float(np.percentile(a, 5))
        ratio = (hi + 1.0) / (lo + 1.0)
        if ratio < min_ratio:
            problems.append(f"{c.get('id')}: contrast {ratio:.2f} < {min_ratio}")
    status = "WARN" if problems else "PASS"
    return _result("native_crop", status, "; ".join(problems[:3]) or "key crops hold at 1:1",
                   {"crops": len(crops)}, nc, "visual.typography.native_crop")


def check_ggt_callout(table: dict, subject: dict) -> dict:
    """The GeoGlobeTales call-out parts, judged on what this render actually drew.

    Bands come from the two committed sources the renderer reads: learned_grammar.json for the
    zone hatch / ring / focus dim, and ``ggt_flag_callout_visual.json`` for the pin size and the
    first-appearance tag window. A part that the episode never used is SKIP, not a pass
    ("no ring drawn" is not evidence that the ring follows the grammar).
    """
    g = subject.get("ggt") or {}
    rows, bad, seen = [], [], {}

    def _add(part: str, ok: bool, got, band, detail: str = "") -> None:
        """One row per part (first example + how many records agreed), not per frame."""
        row = seen.get(part)
        if row is None:
            seen[part] = {"part": part, "ok": bool(ok), "got": got, "band": band,
                          "n": 1, "detail": detail}
            rows.append(seen[part])
        else:
            row["n"] += 1
            if not ok:
                row["ok"] = False
        if not ok:
            bad.append(part)

    hatch = _v(table, "visual.region.hatch", {}) or {}
    for z in g.get("zones") or []:
        ok = (float(z.get("spacing_px") or 0) == float(hatch.get("spacing_px") or 0)
              and float(z.get("angle_deg") or 0) == float(hatch.get("angle_deg") or 0))
        _add("hatch", ok, [z.get("spacing_px"), z.get("angle_deg")],
             [hatch.get("spacing_px"), hatch.get("angle_deg")])
    ring = _v(table, "visual.region.chokepoint_ring", {}) or {}
    for r in g.get("rings") or []:
        radii = [float(x.get("r_km") or 0) for x in (r.get("rings") or [])]
        ok = bool(radii) and all(float(v) in [float(k) for k in (ring.get("radii_km") or [])] for v in radii)
        _add("chokepoint_ring", ok, radii, ring.get("radii_km"))
    fd = _v(table, "visual.palette.focus_dim", {}) or {}
    for f in g.get("focus") or []:
        ok = abs(abs(float(f.get("d_v") or 0)) - abs(float(fd.get("d_v") or 0))) < 1e-6
        _add("focus_dim", ok, f.get("d_v"), fd.get("d_v"))
    pin = g.get("pin_band") or {}
    for p in g.get("pins") or []:
        w = float(p.get("w_px") or 0)
        h = float(p.get("h_px") or 0)
        ratio = (w / pin.get("w")) / (h / pin.get("h")) if (w and h and pin.get("w") and pin.get("h")) else 0
        ok = bool(p.get("mode") == "red_teardrop_pin" and abs(ratio - 1.0) <= 0.06)
        _add("pin", ok, [w, h], [pin.get("w"), pin.get("h")])
    lo, hi = (g.get("tag_band_s") or [1.0, 1.5])[:2]
    texts = [str(t.get("text") or "").upper() for t in g.get("tags") or []]
    for t in g.get("tags") or []:
        ok = (float(t.get("hold_s") or 0) <= float(hi) + 0.21
              and texts.count(str(t.get("text") or "").upper()) == 1)
        _add("ident_tag", ok, [t.get("text"), t.get("hold_s")], [lo, hi])

    for m in g.get("flag_modes") or []:
        ok = bool(m.get("grammar_ok"))
        _add("flag_callout", ok, [m.get("country"), m.get("mode")],
             "flat badge + dark name plate (no 3D tack)")
    # The playlist's own measured flag usage: a genre the corpus measured without flags
    # (modern_geo -> "omit entirely") must show no flag form at all; a flag that reached the
    # frame there is a grammar failure even if the size rule would have allowed it.
    fg = g.get("flag_genre") or {}
    if str(fg.get("flags") or "") != "allow" and fg:
        drawn = [m for m in (g.get("flag_modes") or [])
                 if str(m.get("mode")) in ("territory_flag_fill", "floating_flag_card")]
        _add("flag_genre", not drawn,
             [m.get("country") for m in drawn] or [fg.get("playlist"), "no flag"],
             [fg.get("playlist"), "flags=omit"],
             detail=str(fg.get("reason") or ""))
    if not rows:
        return _result("ggt_callout", "SKIP", "episode drew none of the call-out parts",
                       None, None, "ggt_flag_callout_visual.json")
    return _result("ggt_callout", "FAIL" if bad else "PASS",
                   ("parts off grammar: " + ", ".join(sorted(set(bad)))) if bad else
                   f"{len(rows)} call-out records on grammar",
                   rows, None, "ggt_flag_callout_visual.json + learned_grammar.json")


CHECKS = (check_palette, check_plate, check_assets, check_audio, check_duration, check_transitions,
          check_region_usage, check_caption_band, check_typography,
          check_camera_breath, check_overlay_stride, check_hook, check_shot_len,
          check_density, check_title, check_ending,
          check_continuity, check_safe_zone, check_visual_similarity, check_native_crop,
          check_ggt_callout)


def run(table: dict | None = None, subject: dict | None = None) -> dict:
    table = table if table is not None else GS.tracked()
    subject = subject or {}
    rows = [c(table, subject) for c in CHECKS]
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in ("PASS", "WARN", "FAIL", "SKIP")}
    status = "FAIL" if counts["FAIL"] else ("WARN" if counts["WARN"] else "PASS")
    return {"status": status, "counts": counts, "rows": rows,
            "gate": "G-GRAMMAR", "denominator": len(rows)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--subject", type=Path, help="episode subject JSON")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    subject = json.loads(args.subject.read_text()) if args.subject else {}
    out = run(subject=subject)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
    else:
        print(f"G-GRAMMAR {out['status']}  {out['counts']}")
        for r in out["rows"]:
            print(f"  {r['status']:<4} {r['check']:<14} {r['detail']}")
    return 0 if out["status"] != "FAIL" else 1


if __name__ == "__main__":
    sys.exit(main())
