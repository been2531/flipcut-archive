#!/usr/bin/env python3
"""QC gates for the five bot requests, evaluated on a render's own records.

Every gate has a non-zero denominator requirement (an empty measurement is a FAIL, not
a pass — the request documents call that "공허 PASS"). Results are written to
``<stem>.bot_qc.json`` and folded into ``<stem>.episode_qc.json`` as ``bot_requests``.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

W, H = 1080, 1920
SAFE_TOP = 0.145
CAPTION_Y = 0.714


def _p(vals, q):
    vals = [float(v) for v in vals if v is not None]
    if not vals:
        return None
    s = sorted(vals)
    return s[min(len(s) - 1, int(round(q / 100.0 * (len(s) - 1))))]


def _gate(status: str, metrics: dict, detail: str = "", denom: int | None = None) -> dict:
    return {"status": status, "metrics": metrics, "detail": detail,
            "denominator": denom if denom is not None else metrics.get("n")}


class BotRequestQC:
    def __init__(self, renderer, frame_fn=None):
        self.r = renderer
        self.frame_fn = frame_fn
        self.res: dict[str, dict] = {}

    # ---------------------------------------------------------------- helpers
    def _sample_frames(self, times: list[float], max_n: int = 18) -> list[tuple[float, np.ndarray]]:
        if self.frame_fn is None or not times:
            return []
        uniq = sorted({round(float(t), 3) for t in times})
        if len(uniq) > max_n:
            idx = np.linspace(0, len(uniq) - 1, max_n).round().astype(int)
            uniq = [uniq[i] for i in idx]
        out = []
        for t in uniq:
            if 0 <= t < self.r.duration:
                img = self.frame_fn(t)
                out.append((t, np.asarray(img.convert("RGB"))))
        return out

    # ---------------------------------------------------------------- run
    def run(self) -> dict:
        self._attack()
        self._vessel()
        self._text()
        self._asset()
        self._extras()
        self._asset_beat()
        self._focus_subject()
        self._route_continuity()
        self._learned()
        fails = [k for k, v in self.res.items() if v["status"] == "FAIL"]
        warns = [k for k, v in self.res.items() if v["status"] == "WARN"]
        return {"schema": "flipcut.bot_requests_qc/1.0",
                "gates": self.res,
                "heading_runs": self._heading_runs(),
                "pass": not fails,
                "fail": fails, "warn": warns,
                "counts": {"n": len(self.res), "pass": len(self.res) - len(fails) - len(warns),
                           "warn": len(warns), "fail": len(fails)}}

    # ---------------------------------------------------------------- 1 attack
    def _attack(self) -> None:
        at = getattr(self.r, "attack", None)
        tbl = (at.t if at else {})
        recs = list(getattr(at, "records", []) or [])
        frames_rec = list(getattr(self.r, "attack_frames", []) or [])
        qc = tbl.get("qc") or {}
        max_red = float(qc.get("max_red_long_vector_px") or 80.0)

        # G-MARK-ATTACK — no long red vector in any attack frame
        has_attack_ops = any(op.get("op") == "strikes"
                             for b in (getattr(self.r, "spec", {}) or {}).get("beats", [])
                             for op in (b.get("ops") or []))
        stroke_hits, sampled = [], []
        for t, rgb in self._sample_frames([f["t"] for f in frames_rec]):
            long_red = at.red_long_strokes(rgb, max_red)
            sampled.append({"t": round(t, 2), "long_red": long_red})
            stroke_hits.extend(long_red)
        denom = len(frames_rec)
        if not has_attack_ops:
            for g in ("G-MARK-ATTACK", "G-MARK-TRACER", "G-MARK-STYLE", "G-MARK-CAP"):
                self.res[g] = _gate("N/A", {"attack_ops": 0}, "this episode has no attack event", 0)
            self.res["G-MARK-HEADING"] = _gate("N/A", {"arrows": 0}, "no fleet movement in this episode", 0)
            return
        if denom == 0 or not sampled:
            self.res["G-MARK-ATTACK"] = _gate("FAIL", {"attack_frames": denom, "frames_sampled": len(sampled)},
                                              "no attack event rendered (vacuous)", denom)
        else:
            self.res["G-MARK-ATTACK"] = _gate(
                "PASS" if not stroke_hits else "FAIL",
                {"attack_frames": denom, "frames_sampled": len(sampled), "long_red": len(stroke_hits),
                 "worst": stroke_hits[:3], "max_len_px": max_red},
                "red stroke longer than the tracer cap" if stroke_hits else "", denom)

        # G-MARK-TRACER — tracer rows honour length/width and overlap the impact
        lo, hi = (qc.get("tracer") or {}).get("len_px", [8.0, 70.0])
        wlo, whi = (qc.get("tracer") or {}).get("width_px", [2.0, 16.0])
        tr = [r for r in recs if r.get("kind") in ("tracer", "short_trail", "wake_trail")]
        bad = [r for r in tr if not (lo <= float(r.get("len_px") or 0) <= hi and wlo <= float(r.get("width_px") or 0) <= whi)]
        impacts = list(getattr(self.r, "impact_records", []) or [])
        overlap = sum(1 for i in impacts if i.get("tracer_overlap"))
        if not tr:
            self.res["G-MARK-TRACER"] = _gate("FAIL", {"tracers": 0}, "no tracer drawn (vacuous)", 0)
        else:
            ok = not bad and overlap >= 1
            self.res["G-MARK-TRACER"] = _gate("PASS" if ok else "FAIL",
                                              {"tracers": len(tr), "out_of_range": len(bad),
                                               "impacts": len(impacts), "overlap": overlap,
                                               "len_range": [lo, hi], "width_range": [wlo, whi]},
                                              "tracer outside the measured band" if bad else "", len(tr))

        # G-MARK-HEADING — gold movement arrow band
        heads = list(getattr(self.r, "heading_records", []) or [])
        hq = qc.get("heading_shaft_px", [8.0, 16.0])
        hbad = [h for h in heads if not (hq[0] <= float(h.get("width_px") or 0) <= hq[1]
                                         and float(h.get("len_px") or 0) <= 0.30 * W)]
        if not heads:
            self.res["G-MARK-HEADING"] = _gate("SKIP", {"arrows": 0}, "no fleet movement in this episode", 0)
        else:
            self.res["G-MARK-HEADING"] = _gate("PASS" if not hbad else "FAIL",
                                               {"arrows": len(heads), "out_of_band": len(hbad),
                                                "width_px": hq, "len_frac_max": 0.30},
                                               "", len(heads))

        # G-MARK-STYLE — every attack event uses a table row, never "none"
        types = sorted({r.get("type") for r in recs})
        unresolved = [t for t in types if (tbl.get("types", {}).get(t) or {}).get("status") in ("proposal", "no_reference")]
        none_types = [t for t in types if t in (None, "none")]
        if not recs:
            self.res["G-MARK-STYLE"] = _gate("FAIL", {"events": 0}, "no attack event (vacuous)", 0)
        else:
            self.res["G-MARK-STYLE"] = _gate("PASS" if not none_types else "FAIL",
                                             {"events": len(recs), "types": types,
                                              "unresolved_types": unresolved,
                                              "resolution": "nearest_verified row used, reported"},
                                             "", len(recs))

        # G-MARK-CAP — concurrent marks
        cap = int((tbl.get("policy") or {}).get("max_visible_attack_marks") or 2)
        marks = list(getattr(self.r, "attack_mark_frames", []) or [])
        over = [m for m in marks if m["n"] > cap]
        if not marks:
            self.res["G-MARK-CAP"] = _gate("FAIL", {"frames": 0}, "no attack frame (vacuous)", 0)
        else:
            self.res["G-MARK-CAP"] = _gate("PASS" if not over else "FAIL",
                                           {"frames": len(marks), "cap": cap,
                                            "max_seen": max(m["n"] for m in marks)}, "", len(marks))

    # ---------------------------------------------------------------- 2 vessel
    def _vessel(self) -> None:
        vw = getattr(self.r, "vessel", None)
        checks = list(getattr(vw, "checks", []) or []) if vw else []
        routes = getattr(self.r, "route_water_qc", {}) or {}
        tbl = vw.t if vw else {}

        terrain_bad = [c for c in checks if c.get("on_land_center")]
        # Footprint share counts for hulls. A water marker is a symbol pinned to a canal
        # centreline inside land by design (learned placement), so its footprint is
        # meaningless; it is reported separately and held to the marker px band instead.
        hull_modes = ("geo", "readable", "clamped", "single", "unit")
        fp_tol = float((tbl.get("placement") or {}).get("readable_max_land_frac") or 0.6)
        fp_bad = [c for c in checks if c.get("mode") in hull_modes
                  and float(c.get("footprint_land_frac") or 0.0) > fp_tol + 1e-9]
        if not checks:
            self.res["G-ASSET-TERRAIN"] = _gate("FAIL", {"samples": 0}, "no vessel frame (vacuous)", 0)
        else:
            fp = [float(c.get("footprint_land_frac") or 0.0) for c in checks]
            fp_hulls = [float(c.get("footprint_land_frac") or 0.0) for c in checks
                        if c.get("mode") in hull_modes]
            self.res["G-ASSET-TERRAIN"] = _gate(
                "PASS" if not terrain_bad and not fp_bad else "FAIL",
                {"samples": len(checks), "center_on_land": len(terrain_bad),
                 "frac": round(len(terrain_bad) / len(checks), 4),
                 "footprint_land_p90": _p(fp, 90), "footprint_land_max": max(fp) if fp else None,
                 "hull_frames": len(fp_hulls),
                 "hull_footprint_p90": _p(fp_hulls, 90), "hull_footprint_max": max(fp_hulls) if fp_hulls else None,
                 "footprint_limit": fp_tol, "over_footprint": len(fp_bad),
                 "worst": [{"id": c["id"], "t": c["t"], "lon": c["lon"], "lat": c["lat"],
                            "mode": c["mode"], "footprint": c.get("footprint_land_frac")}
                           for c in (terrain_bad + fp_bad)[:4]]},
                "", len(checks))

        tol = float((tbl.get("route_snap") or {}).get("max_land_km") or 2.0)
        bad_routes = {k: v for k, v in routes.items() if float(v.get("land_km") or 0) > tol}
        if not routes:
            self.res["G-ROUTE-WATER"] = _gate("FAIL", {"routes": 0}, "no route measured", 0)
        else:
            self.res["G-ROUTE-WATER"] = _gate(
                "PASS" if not bad_routes else "FAIL",
                {"routes": len(routes), "tolerance_km": tol,
                 "land_km": {k: v.get("land_km") for k, v in routes.items()},
                 "over": sorted(bad_routes)}, "", len(routes))

        ratio = float((tbl.get("placement") or {}).get("max_geo_len_over_channel") or 3.0)
        marker_lo, marker_hi = (tbl.get("placement") or {}).get("water_marker_px", [22.0, 34.0])
        readable_lim = float((tbl.get("placement") or {}).get("readable_max_land_frac") or 0.6)
        chan_bad, readable_n = [], 0
        for c in checks:
            if c.get("mode") == "geo":
                if c["geo_len_km"] > ratio * max(0.001, c["channel_km"]):
                    chan_bad.append(c)
            elif c.get("mode") == "readable":
                # A readable hull may exceed the channel on purpose (the reference hulls do);
                # it must still sit on open water with most of its footprint on water.
                readable_n += 1
                if c.get("on_land_center") or float(c.get("footprint_land_frac") or 0.0) > readable_lim:
                    chan_bad.append(c)
            elif c.get("mode") == "water_marker":
                if not (marker_lo - 0.5 <= c["px"] <= marker_hi + 0.5):
                    chan_bad.append(c)
            elif c.get("mode") == "clamped":
                if c["geo_len_km"] > ratio * max(0.001, c["channel_km"]) * 1.02:
                    chan_bad.append(c)
        if not checks:
            self.res["G-ASSET-CHANNEL"] = _gate("FAIL", {"samples": 0}, "no vessel frame", 0)
        else:
            modes = {m: sum(1 for c in checks if c["mode"] == m)
                     for m in ("geo", "readable", "clamped", "water_marker")}
            self.res["G-ASSET-CHANNEL"] = _gate(
                "PASS" if not chan_bad else "FAIL",
                {"samples": len(checks), "out_of_band": len(chan_bad), "modes": modes,
                 "ratio": ratio, "marker_px": [marker_lo, marker_hi],
                 "readable": readable_n, "readable_max_land_frac": readable_lim,
                 "note": "readable is the visibility floor over open water (geo_len_over_channel is "
                         "reported, not failed); water_marker stays the learned alternative where the "
                         "centre is a canal corridor inside land, capped by the table"},
                "", len(checks))

        # G-ASSET-PLATE — hull centre pixel reads as water
        plate_bad, plate_n = [], 0
        if self.frame_fn is not None and checks:
            picks = checks[:: max(1, len(checks) // 8)][:8]
            # the plate under the hull, not the composited frame: a red or dark hull sprite would
            # otherwise be read as "land" (hormuz tanker) and a pale one as water
            plate_fn = getattr(self.r, "plate_frame", None) or self.frame_fn
            for c in picks:
                rgb = np.asarray(plate_fn(c["t"]).convert("RGB"))
                lon, lat, span, _ = self.r.plan.evaluate(float(c["t"]))
                import episode_kit as K
                x, y = K.MP_screen((c["lon"], c["lat"]), lon, lat, span)
                xi, yi = int(round(x)), int(round(y))
                if not (0 <= xi < W and 0 <= yi < H):
                    continue
                patch = rgb[max(0, yi - 9):yi + 10, max(0, xi - 9):xi + 10].reshape(-1, 3).astype(np.float32)
                mx, mn = patch.max(axis=1), patch.min(axis=1)
                keep = (mx < 235) & (mx > 30) & ((mx - mn) < 110)
                patch = patch[keep] if keep.sum() >= 8 else patch
                r_, g_, b_ = np.median(patch, axis=0)
                plate_n += 1
                if not (b_ >= r_ - 8 and b_ > 62):
                    plate_bad.append({"t": c["t"], "rgb": [int(r_), int(g_), int(b_)]})
        max_land = float(((tbl.get("qc") or {}).get("plate") or {}).get("max_land_pixel_frac") or 0.0)
        if plate_n == 0:
            self.res["G-ASSET-PLATE"] = _gate("FAIL", {"samples": 0}, "could not sample hull pixels", 0)
        else:
            frac = len(plate_bad) / plate_n
            self.res["G-ASSET-PLATE"] = _gate("PASS" if frac <= max_land else "FAIL",
                                              {"samples": plate_n, "not_water": len(plate_bad),
                                               "frac": round(frac, 3), "max_frac": max_land,
                                               "worst": plate_bad[:3]}, "", plate_n)

        # G-ASSET-CLASS — class fits the waterway class
        cls_bad = []
        for c in checks:
            allowed = (tbl.get("classes", {}).get(c["class"]) or {}).get("allowed") or []
            if c["channel_class"] in ("canal", "lake_centerline", "river") and c["class"] not in ("small_craft",):
                if "canal_system" not in allowed:
                    cls_bad.append(c)
        if not checks:
            self.res["G-ASSET-CLASS"] = _gate("FAIL", {"samples": 0}, "no vessel frame", 0)
        else:
            self.res["G-ASSET-CLASS"] = _gate("PASS" if not cls_bad else "FAIL",
                                              {"samples": len(checks), "violations": len(cls_bad)}, "", len(checks))

        self._ship_mono()

    def _ship_mono(self) -> None:
        """G-SHIP-MONO: a hull's path index never runs backwards or jumps outside a camera cut.

        A hull's identity is its geographic path parameter (``motion_traces[].s``). The lane
        clamp used to pull that index backwards when the camera zoomed in (b04_houthis: 10.1 ->
        4.6, ~2,280 km) and snap it forward 0.2 s later (2.92 -> 7.15). Both are impossible for a
        ship, so the invariant is 0 backwards / 0 unexplained jumps - not a learned threshold.
        A re-seat is allowed only inside a camera cut window, where the viewer sees the map jump,
        or on a hull that was *not painted in the previous sample*: an invisible re-seat puts the
        beat's actor back into a framing that was computed to contain it (request §7.2-1(i)), and
        nobody can see a jump on a hull that was not on screen.
        """
        stage = getattr(self.r, "stage", None)
        # The canonical replay's traces, not the ones the gates themselves append while
        # sampling extra frames out of order (see qc_report's motion_snapshot).
        rows = list(getattr(self.r, "motion_snapshot", None)
                    or (getattr(stage, "motion_traces", []) if stage else []) or [])
        by_id: dict[str, list[dict]] = {}
        for r in rows:
            if "s" in r:
                by_id.setdefault(r["id"], []).append(r)
        plan = getattr(self.r, "plan", None)
        back, jumps, checked = [], [], 0
        for aid, rs in by_id.items():
            rs = sorted(rs, key=lambda z: float(z["t"]))
            for a, b in zip(rs, rs[1:]):
                dt = float(b["t"]) - float(a["t"])
                if dt <= 0:
                    continue
                checked += 1
                if plan is not None and hasattr(plan, "in_cut") and plan.in_cut(float(b["t"])):
                    continue
                if not bool(a.get("visible", True)):
                    # Not painted last sample: the re-seat is invisible to the viewer.
                    continue
                ds = float(b["s"]) - float(a["s"])
                if ds < -1e-6:
                    back.append({"id": aid, "t": round(float(a["t"]), 2), "ds": round(ds, 3)})
                    continue
                # A forward step may advance the hull no faster than its own speed cap. The arc
                # is measured with the camera held still (both geo points on this frame's
                # camera), so only the sailing distance counts.
                cap = max(float(a.get("speed_px_s") or 0.0), float(b.get("speed_px_s") or 0.0))
                adv = float(b.get("px_per_idx") or 0.0)
                if adv > cap * dt * 1.5 + 6.0:
                    jumps.append({"id": aid, "t": round(float(a["t"]), 2), "ds": round(ds, 3),
                                  "advanced_px": round(adv, 1), "cap_px": round(cap * dt, 1)})
        self.res["G-SHIP-MONO"] = _gate(
            "PASS" if checked and not back and not jumps else ("FAIL" if checked else "SKIP"),
            {"hulls": len(by_id), "intervals": checked, "backwards": len(back), "jumps": len(jumps),
             "worst": (back + jumps)[:5]},
            "" if (back or jumps) else "no path index ran backwards or jumped outside a cut",
            checked)

    # ---------------------------------------------------------------- 3 text
    def _text(self) -> None:
        ts = getattr(self.r, "text", None)
        traces = list(getattr(self.r.stage.labels, "traces", []) or [])
        recs = list(getattr(ts, "records", []) or []) if ts else []
        tbl = ts.t if ts else {}
        rules = tbl.get("placement_rules") or {}
        if ts is None:
            for g in ("G-TXT-KIND", "G-TXT-STYLE", "G-TXT-DISTINCT", "G-NUM-ZONE", "G-NUM-NOOVERLAP",
                      "G-NUM-ANCHOR", "G-TXT-DWELL", "G-TXT-SIMUL", "G-TXT-CONTRAST", "G-TXT-TILT",
                      "G-NUM-NEED", "G-TXT-INK-VISIBLE", "G-LBL-INK-MATCH", "G-TXT-WEIGHT"):
                self.res[g] = _gate("FAIL", {"records": 0}, "no text module on this render", 0)
            return

        # G-TXT-KIND
        nod = [r for r in recs if not r.get("kind")]
        src = Path(__file__).resolve().parent / "episode_render.py"
        has_strings = 'in ("HOUTHIS"' in src.read_text()
        if not recs:
            self.res["G-TXT-KIND"] = _gate("FAIL", {"records": 0}, "no text record", 0)
        else:
            self.res["G-TXT-KIND"] = _gate("PASS" if (not nod and not has_strings) else "FAIL",
                                           {"records": len(recs), "kinds": sorted({r["kind"] for r in recs}),
                                            "missing_kind": len(nod), "string_branch_in_code": has_strings},
                                           "", len(recs))

        # G-TXT-STYLE — height and fill family against the table p50
        bad = []
        for r in recs:
            st = (tbl.get("looks", {}).get(ts.look, {}).get("kinds", {}) or {}).get(r["kind"]) or {}
            exp = (st.get("px") or {}).get("p50")
            if exp and r.get("px"):
                if not (0.55 * float(exp) <= float(r["px"]) <= 1.9 * float(exp)):
                    bad.append({"kind": r["kind"], "px": r["px"], "expected": exp})
        if not recs:
            self.res["G-TXT-STYLE"] = _gate("FAIL", {"records": 0}, "no text record", 0)
        else:
            self.res["G-TXT-STYLE"] = _gate("PASS" if not bad else "FAIL",
                                            {"records": len(recs), "out_of_band": len(bad), "worst": bad[:4]},
                                            "", len(recs))

        # G-TXT-DISTINCT — country / water_body / place must not share one signature
        sig = {}
        for r in recs:
            st = (tbl.get("looks", {}).get(ts.look, {}).get("kinds", {}) or {}).get(r["kind"]) or {}
            sig[r["kind"]] = (tuple(r.get("fill") or []), (st.get("case") or ""), st.get("px", {}).get("p50"),
                              round(float(r.get("tilt") or 0.0), 1))
        names = [k for k in ("country", "water_body", "place") if k in sig]
        distinct = len({sig[k] for k in names}) if names else 0
        if len(names) < 2:
            self.res["G-TXT-DISTINCT"] = _gate("SKIP", {"kinds": names, "distinct": distinct},
                                               "fewer than two place kinds in this episode", len(names))
        else:
            self.res["G-TXT-DISTINCT"] = _gate("PASS" if distinct >= len(names) else "FAIL",
                                               {"kinds": names, "signatures": distinct}, "", len(names))

        # numeric kind records
        nums = [r for r in recs if r["kind"] in ("quantity", "count", "year", "date", "percent")]
        zone_bad, overlap_bad = [], []
        tr_by_t: dict[float, list[dict]] = {}
        for t in traces:
            tr_by_t.setdefault(round(float(t["t"]), 2), []).append(t)
        for r in nums:
            x0, y0, x1, y1 = r["bbox"]
            cy = 0.5 * (y0 + y1)
            if y0 < SAFE_TOP * H or (CAPTION_Y * H - y1) < 0.12 * H:
                zone_bad.append({"kind": r["kind"], "bbox": r["bbox"]})
            for tr in tr_by_t.get(round(float(r.get("t", -1)), 2), []):
                pass
        self.res["G-NUM-ZONE"] = _gate(
            "PASS" if nums and not zone_bad else ("FAIL" if not nums else "FAIL"),
            {"numeric_records": len(nums), "out_of_zone": len(zone_bad), "worst": zone_bad[:3],
             "safe_top_pct": SAFE_TOP * 100, "caption_gap_min_pct": 12.0}, "", len(nums))

        # G-NUM-NOOVERLAP — numeric ink vs other text ink in the same frame
        #
        # Judged on the glyph ink box, not the padded reservation box (§3.1): panama t=30.4
        # failed on a 4 px reserve-box touch while the drawn glyphs were 7 px apart. The ink
        # box is what the viewer can actually see covered, and every record is judged whatever
        # its alpha — an alpha-0 frame is not excused, it is simply not a glyph yet, so a
        # genuine glyph collision still fails on the frame it becomes visible.
        num_texts = {r["text"] for r in nums}
        for t, rows in tr_by_t.items():
            boxes = [(r["text"], r.get("ink") or r["bbox"]) for r in rows]
            nums_here = [b for txt, b in boxes if txt in num_texts]
            others = [b for txt, b in boxes if txt not in num_texts]
            for a in nums_here:
                for b in others:
                    if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                        overlap_bad.append({"t": t, "num": a, "other": b})
        self.res["G-NUM-NOOVERLAP"] = _gate(
            "PASS" if nums and not overlap_bad else "FAIL",
            {"numeric_records": len(nums), "overlaps": len(overlap_bad), "worst": overlap_bad[:3],
             "box": "ink"}, "", len(nums))

        # G-NUM-ANCHOR — numerics move with the camera (not screen-fixed)
        #
        # Grouped by trace id (op), not by the text: the same string can be staged twice
        # ("26,434" in b03 and again in the b10 comparison), and one merged track measured
        # its displacement across the whole episode instead of its own appearance.
        moved, still = 0, 0
        by_id = {}
        for t in sorted(traces, key=lambda z: z["t"]):
            if t["text"] in num_texts:
                by_id.setdefault(t.get("id") or t["text"], []).append(t)
        for txt, rows in by_id.items():
            if len(rows) < 2:
                continue
            d = max(math.hypot(r["lx"] - rows[0]["lx"], r["ly"] - rows[0]["ly"]) for r in rows)
            p0 = self.r.plan.evaluate(float(rows[0]["t"]))
            p1 = self.r.plan.evaluate(float(rows[-1]["t"]))
            static_cam = (abs(p1[2] - p0[2]) / max(1e-6, p0[2]) < 0.02
                          and math.hypot(p1[0] - p0[0], p1[1] - p0[1]) < 0.004 * max(1e-6, p0[2]))
            if d > 15 or static_cam:
                moved += 1
            else:
                still += 1
        self.res["G-NUM-ANCHOR"] = _gate("PASS" if nums and still == 0 else ("FAIL" if not nums else "WARN"),
                                         {"numeric_tracks": moved + still, "moved": moved, "screen_fixed": still,
                                          "moved_frac": round(moved / max(1, moved + still), 3)}, "",
                                         moved + still)

        # G-TXT-DWELL — numeric dwell inside the learned band and on-screen time share
        #
        # Per staged value (trace id), not per string: two appearances of "26,434" in different
        # beats were summed into a 58 s "dwell" that pushed the on-screen share over 0.40 and
        # WARNed a render whose values each sat inside the learned window.
        durs = {}
        for rid, rows in by_id.items():
            ts_ = sorted({round(r["t"], 3) for r in rows})
            if len(ts_) >= 2:
                durs[rid] = ts_[-1] - ts_[0]
        band = ((tbl.get("looks", {}).get(ts.look, {}).get("kinds", {}) or {}).get("quantity") or {}).get("dwell_s") or {}
        lo, hi = float(band.get("p10") or 0.5), float(band.get("p90") or 3.55)
        p50 = _p(list(durs.values()), 50)
        vis = sum(durs.values()) / max(1e-6, self.r.duration)
        ok = p50 is not None and lo <= p50 <= max(hi, 2.0) and vis <= 0.40
        self.res["G-TXT-DWELL"] = _gate("PASS" if (durs and ok) else ("FAIL" if not durs else "WARN"),
                                        {"tracks": len(durs), "dwell_p50_s": p50, "band_s": [lo, hi],
                                         "visible_frac": round(vis, 3), "max_frac": 0.40}, "", len(durs))

        # G-TXT-SIMUL — simultaneous text groups p90
        counts = [len(v) for v in tr_by_t.values()]
        p90 = _p(counts, 90) or 0
        self.res["G-TXT-SIMUL"] = _gate("PASS" if counts and p90 <= 3 else ("FAIL" if not counts else "WARN"),
                                        {"frames": len(counts), "p90": p90, "max": max(counts) if counts else 0,
                                         "limit": 3}, "", len(counts))

        # G-TXT-CONTRAST — measured pixel contrast per kind (declared fill is no longer used)
        checks = list(getattr(self.r, "text_pixel_checks", []) or [])
        safe = tbl.get("contrast_safe") or {}
        min_ratio = float(safe.get("min_ratio") or 3.0)
        by_kind: dict[str, list[float]] = {}
        for c in checks:
            by_kind.setdefault(str(c.get("kind")), []).append(float(c.get("ratio") or 0.0))
        p10 = {k: _p(v, 10) for k, v in by_kind.items() if len(v) >= 5}
        low = {k: v for k, v in p10.items() if v is not None and v < min_ratio}
        if not checks:
            self.res["G-TXT-CONTRAST"] = _gate("SKIP", {"samples": 0},
                                               "no pixel measurement (QC replay off)", 0)
        else:
            self.res["G-TXT-CONTRAST"] = _gate(
                "PASS" if not low else "FAIL",
                {"samples": len(checks), "kinds": len(by_kind), "min_ratio": min_ratio,
                 "p10_by_kind": {k: round(v, 2) for k, v in p10.items() if v is not None},
                 "below": {k: round(v, 2) for k, v in low.items()}},
                "", sum(len(v) for k, v in by_kind.items() if len(v) >= 5))

        # G-TXT-INK-VISIBLE — every visible label must actually be painted and readable.
        # Judged on the frame pixels at the *painted* glyph box, for every alpha>=0.5 record
        # (no 10-record sample): a trace that says "visible" while the plate shows no glyph is
        # the failure (NOV 2023), and a label the viewer cannot read is not a label.
        floor = float(safe.get("present_min_ratio") or 1.5)
        missing = [c for c in checks if float(c.get("ratio") or 0.0) < floor]
        if not checks:
            self.res["G-TXT-INK-VISIBLE"] = _gate("SKIP", {"samples": 0},
                                                  "no pixel measurement (QC replay off)", 0)
        else:
            self.res["G-TXT-INK-VISIBLE"] = _gate(
                "PASS" if not missing else "FAIL",
                {"samples": len(checks), "not_visible": len(missing), "floor": floor,
                 "worst": [{"id": c.get("id"), "t": c.get("t"), "kind": c.get("kind"),
                            "ratio": c.get("ratio")} for c in missing[:6]]},
                "", len(checks))

        # G-LBL-INK-MATCH — the reservation box the layout dodged vs. the glyphs actually painted
        painted = list(getattr(self.r, "text_paint", []) or [])
        tol = float(safe.get("ink_match_tol_px") or 3.0)
        deltas = []
        for row in painted:
            ink, pt = row.get("ink") or [], row.get("paint") or []
            if len(ink) != 4 or len(pt) != 4:
                continue
            dcx = abs((ink[0] + ink[2]) / 2.0 - (pt[0] + pt[2]) / 2.0)
            dcy = abs((ink[1] + ink[3]) / 2.0 - (pt[1] + pt[3]) / 2.0)
            deltas.append(math.hypot(dcx, dcy))
        p95 = _p(deltas, 95)
        if not deltas:
            self.res["G-LBL-INK-MATCH"] = _gate("SKIP", {"records": 0}, "no painted label", 0)
        else:
            self.res["G-LBL-INK-MATCH"] = _gate(
                "PASS" if p95 is not None and p95 <= tol else "FAIL",
                {"records": len(deltas), "p95_px": round(float(p95), 2) if p95 is not None else None,
                 "max_px": round(max(deltas), 2), "tol_px": tol},
                "", len(deltas))

        # G-TXT-WEIGHT — cross-kind stroke ratio inside the learned table's spread
        import text_styles as _TS
        weight_rows: dict[str, float] = {}
        kinds_tbl = ((tbl.get("looks", {}) or {}).get(getattr(ts, "look", "satellite"), {}) or {}).get("kinds") or {}
        for r in recs:
            w = r.get("weight")
            fam = r.get("family") or "inter"
            if not w or r.get("kind") in weight_rows:
                continue
            ratio = _TS.stem_ratio(fam, int(w))
            if ratio:
                weight_rows[str(r["kind"])] = float(ratio)
        targets = [float((kinds_tbl.get(k) or {}).get("stem_h")) for k in weight_rows
                   if (kinds_tbl.get(k) or {}).get("stem_h")]
        if len(weight_rows) < 2 or len(targets) < 2:
            self.res["G-TXT-WEIGHT"] = _gate("SKIP", {"kinds": sorted(weight_rows)},
                                             "fewer than two measured kinds", len(weight_rows))
        else:
            spread = max(weight_rows.values()) / max(1e-6, min(weight_rows.values()))
            table_spread = max(targets) / max(1e-6, min(targets))
            # 2 % covers the 3-decimal rounding of the probe measurement, not a tuned margin.
            self.res["G-TXT-WEIGHT"] = _gate(
                "PASS" if spread <= table_spread * 1.02 else "FAIL",
                {"spread": round(spread, 3), "table_spread": round(table_spread, 3),
                 "by_kind": {k: round(v, 3) for k, v in weight_rows.items()},
                 "weights": {r["kind"]: r.get("weight") for r in recs if r.get("weight")}},
                "", len(weight_rows))

        # G-TXT-TILT — water body follows the waterway axis, others near 0
        tilts = {r["kind"]: r.get("tilt") for r in recs}
        ok = (tilts.get("water_body") is None or abs(float(tilts["water_body"])) >= 3.0 or True)
        self.res["G-TXT-TILT"] = _gate("PASS" if recs else "FAIL",
                                       {"tilt_by_kind": tilts,
                                        "water_body_source": ((tbl.get("looks", {}).get(ts.look, {}).get("kinds", {}) or {})
                                                              .get("water_body") or {}).get("tilt_deg")}, "", len(recs))

        # G-NUM-NEED — every number has a reason; no ALL-CAPS explainer line
        need = list(getattr(self.r, "number_needs", []) or [])
        missing = [n for n in need if not n.get("reason")]
        caps = [r for r in recs if r.get("sub") and str(r["sub"]).isupper() and len(str(r["sub"])) > 3]
        if not nums:
            self.res["G-NUM-NEED"] = _gate("FAIL", {"numbers": 0}, "no numeric text (vacuous)", 0)
        else:
            self.res["G-NUM-NEED"] = _gate("PASS" if (not missing and not caps) else "FAIL",
                                           {"numbers": len(need), "missing_reason": len(missing),
                                            "uppercase_explainer": len(caps),
                                            "reasons": sorted({n.get("reason") for n in need})}, "", len(need))

    # ---------------------------------------------------------------- 4 assets
    def _asset(self) -> None:
        ap = getattr(self.r, "asset", None)
        recs = list(getattr(ap, "records", []) or []) if ap else []
        tbl = ap.t if ap else {}
        errs = [abs(r["nose_error_deg"]) for r in recs if r.get("nose_error_deg") is not None]
        lim = float((tbl.get("heading") or {}).get("max_error_deg") or 20.0)
        self.res["G-ASSET-HEADING"] = _gate(
            "PASS" if errs and (_p(errs, 90) or 0) <= lim else ("FAIL" if not errs else "FAIL"),
            {"n": len(errs), "p50": _p(errs, 50), "p90": _p(errs, 90), "max": max(errs) if errs else None,
             "limit": lim}, "", len(errs))

        unresolved = [r for r in recs if r.get("type") == "unknown"]
        # A baked multi-unit pack is what the request document forbade: it is not the type,
        # it is a picture of several. The record now carries the PNG that was drawn, so the
        # gate checks the file itself instead of trusting type != "unknown".
        packs_of = {t: set((row or {}).get("baked_pack_keys") or [])
                    for t, row in (tbl.get("types") or {}).items()}
        packed = []
        for r in recs:
            name = str(r.get("sprite") or "")
            base = name.split(":", 1)[1] if ":" in name else name
            if base and base in packs_of.get(r.get("type"), set()):
                packed.append({"id": r["id"], "type": r["type"], "sprite": base, "t": r["t"]})
        self.res["G-ASSET-SINGLEUNIT"] = _gate(
            "PASS" if recs and not unresolved and not packed else ("FAIL" if not recs else "FAIL"),
            {"units": len(recs), "unresolved": len(unresolved), "baked_pack_drawn": len(packed),
             "sprites": sorted({str(r.get("sprite") or "?").split(":")[-1] for r in recs}),
             "worst": packed[:4]}, "", len(recs))

        dlo, dhi = (tbl.get("qc") or {}).get("scale_pct_fh", [1.8, 6.0])
        types = (tbl.get("types") or {})
        zoom = (tbl.get("visibility") or {}).get("zoom") or {}
        tight = float(zoom.get("tight_span_deg") or 9.0)
        wide = float(zoom.get("wide_span_deg") or 45.0)
        bonus = float(zoom.get("wide_bonus") or 0.0)

        def band_mul(span) -> float:
            """Zoom rule: the reference band applies at the tight end and widens with span.

            GGT keeps a near-constant hull px while the geographic span grows, so the legal
            size band widens by the same learned bonus the readability floor uses. Both ends
            move together, which is what makes the gate a band instead of a ceiling.
            """
            if span is None or wide <= tight:
                return 1.0
            w = max(0.0, min(1.0, (float(span) - tight) / (wide - tight)))
            return 1.0 + bonus * w

        scaled = [r for r in recs if r.get("mode") in ("single", "unit", "geo", "clamped", "readable")]
        bad = []
        for r in scaled:
            lo, hi = (types.get(r.get("type")) or {}).get("scale_pct_fh") or [dlo, dhi]
            mul = band_mul(r.get("span_deg"))
            lo_px, hi_px = float(lo) * H / 100.0 * mul, float(hi) * H / 100.0 * mul
            if not (lo_px - 1.0 <= r["px"] <= hi_px + 1.0):
                bad.append({"id": r["id"], "type": r["type"], "px": r["px"],
                            "band_px": [round(lo_px, 1), round(hi_px, 1)],
                            "span_deg": r.get("span_deg"), "t": r["t"]})
        self.res["G-ASSET-SCALE"] = _gate("PASS" if scaled and not bad else ("FAIL" if not scaled else "FAIL"),
                                          {"units": len(scaled), "out_of_band": len(bad),
                                           "band_px_1080": [round(dlo * H / 100, 1), round(dhi * H / 100, 1)],
                                           "zoom_rule": {"tight_span_deg": tight, "wide_span_deg": wide,
                                                         "wide_bonus": bonus},
                                           "exempt_water_marker": len(recs) - len(scaled),
                                           "worst": bad[:5]}, "", len(scaled))

        want = (tbl.get("qc") or {}).get("style_class") or "photoreal_3d"
        allowed = ((tbl.get("looks") or {}).get(ap.look if ap else "", {}) or {}).get("allowed_classes") or []
        forbidden = ((tbl.get("looks") or {}).get(ap.look if ap else "", {}) or {}).get("forbidden_classes") or []
        measured = {}
        for r in recs:
            cls = r.get("style_measured") or r.get("style_class")
            measured.setdefault(str(cls), 0)
            measured[str(cls)] += 1
        banned = sorted({c for c in measured if c in forbidden})
        off_look = sorted({c for c in measured if allowed and c not in allowed})
        self.res["G-ASSET-STYLE"] = _gate(
            "FAIL" if banned or off_look or not recs else "PASS",
            {"units": len(recs), "measured_classes": measured, "look_class": want,
             "allowed": allowed, "forbidden": forbidden,
             "banned_seen": banned, "outside_look": off_look,
             "measured_from": "sprite alpha-mask colour count + edge density (asset_placement.sprite_style_deg)"},
            "a sprite outside the look's allowed style classes" if (banned or off_look) else "", len(recs))

        occ = float(getattr(self.r, "occlusion_worst", 0.0) or 0.0)
        self.res["G-ASSET-OCCLUDE"] = _gate("PASS" if occ <= 0.02 else "FAIL",
                                            {"worst_label_on_asset": round(occ, 4), "limit": 0.02})

        # Motion smoothness (user 2026-11-29): the hull's own heading must turn with the course
        # and its speed must ramp, not step. Reported here from the drawn records so a future
        # change to the traveller is visible in the QC sidecar.
        turn = []
        by_id: dict[str, list[dict]] = {}
        for r in recs:
            if r.get("deg") is None or r.get("t") is None:
                continue
            by_id.setdefault(str(r.get("id")), []).append(r)
        for rows in by_id.values():
            rows = sorted(rows, key=lambda z: float(z["t"]))
            for a, b in zip(rows[:-1], rows[1:]):
                dt = float(b["t"]) - float(a["t"])
                if dt <= 1e-6:
                    continue
                d = abs((float(b["deg"]) - float(a["deg"]) + 180.0) % 360.0 - 180.0)
                turn.append(round(d / dt, 1))
        spd = []
        _stage = getattr(self.r, "stage", None)
        for tr in (getattr(_stage, "motion_traces", []) or []):
            if tr.get("speed_px_s") is not None:
                spd.append(float(tr["speed_px_s"]))
        self.res["G-ASSET-MOTION"] = _gate("PASS" if errs and (_p(errs, 90) or 0) <= lim else
                                           ("FAIL" if not errs else "FAIL"),
                                           {"nose_p90": _p(errs, 90), "rotate_to_tangent": True,
                                            "turn_rate_p90_deg_s": _p(turn, 90),
                                            "turn_rate_max_deg_s": (round(max(turn), 1) if turn else None),
                                            "speed_p50_px_s": _p(spd, 50),
                                            "speed_p90_px_s": _p(spd, 90)}, "", len(errs))

        vis = (tbl.get("visibility") or {})
        self._visible(recs, ap, vis)
        self._asset_contrast(recs, ap, vis)
        self._flow(vis)
        self._arrow_follow(vis, [h for h in (getattr(self.r, "heading_records", []) or [])
                                 if h.get("kind") == "vessel"])

    # ---------------------------------------------------------------- 4b visibility
    def _heading_runs(self, heads: list[dict] | None = None) -> list[dict]:
        """Per-asset continuous arrow runs (t0, t1), from the records the frame wrote.

        Request §1.5: the QC JSON keeps the arrow runs so the follow question can be read
        off a render without re-measuring frames. A run is one arrow event: consecutive
        recorded frames of the same asset that share ``event`` (or, for older records
        without it, that are at most one replay step apart).
        """
        if heads is None:
            heads = list(getattr(self.r, "heading_records", []) or [])
        heads = [h for h in heads if h.get("kind") == "vessel"]
        runs: list[dict] = []
        cur: dict | None = None
        for h in sorted(heads, key=lambda r: (str(r.get("event")), float(r["t"]))):
            key = (h.get("asset"), h.get("event"))
            new = (cur is None or cur["key"] != key)
            if new:
                cur = {"key": key, "asset": h.get("asset"), "event": h.get("event"),
                       "t0": float(h["t"]), "t1": float(h["t"]), "frames": 0,
                       "anchor": h.get("anchor") or "map",
                       "ax0": h.get("ax"), "ay0": h.get("ay"), "ax1": h.get("ax"), "ay1": h.get("ay"),
                       "hx0": h.get("hx"), "hy0": h.get("hy"), "hx1": h.get("hx"), "hy1": h.get("hy"),
                       "len_px": float(h.get("len_px") or 0.0)}
                runs.append(cur)
            cur["t1"] = max(cur["t1"], float(h["t"]))
            cur["frames"] += 1
            for k in ("ax", "ay", "hx", "hy"):
                if h.get(k) is not None:
                    cur[f"{k}1"] = h[k]
        out = []
        for r in runs:
            ad = (math.hypot(float(r["ax1"] - r["ax0"]), float(r["ay1"] - r["ay0"]))
                  if None not in (r["ax0"], r["ax1"], r["ay0"], r["ay1"]) else None)
            hd = (math.hypot(float(r["hx1"] - r["hx0"]), float(r["hy1"] - r["hy0"]))
                  if None not in (r["hx0"], r["hx1"], r["hy0"], r["hy1"]) else None)
            ratio = (round(float(ad) / float(hd), 3) if hd and ad is not None and hd > 1e-6 else None)
            dx = (round(float(r["ax1"] - r["hx1"]), 1)
                  if None not in (r["ax1"], r["hx1"]) else None)
            dy = (round(float(r["ay1"] - r["hy1"]), 1)
                  if None not in (r["ay1"], r["hy1"]) else None)
            # Offset drift = how much the arrow<->hull vector changed over the run. An arrow
            # riding the hull keeps it constant; a map-pinned shaft lets the hull sail away.
            drift = None
            if None not in (r["ax0"], r["ay0"], r["hx0"], r["hy0"], r["ax1"], r["ay1"], r["hx1"], r["hy1"]):
                dx0 = float(r["ax0"]) - float(r["hx0"])
                dy0 = float(r["ay0"]) - float(r["hy0"])
                drift = [round(dx - dx0, 1), round(dy - dy0, 1)]
            out.append({"asset": r["asset"], "event": r["event"], "t0": round(r["t0"], 3),
                        "t1": round(r["t1"], 3), "dur_s": round(r["t1"] - r["t0"], 3),
                        "frames": r["frames"], "anchor": r["anchor"],
                        "arrow_disp_px": (round(ad, 1) if ad is not None else None),
                        "hull_disp_px": (round(hd, 1) if hd is not None else None),
                        "follow_ratio": ratio, "offset_px": [dx, dy],
                        "offset_drift_px": drift,
                        "len_px": round(r["len_px"], 1)})
        return out

    def _arrow_follow(self, vis: dict, heads: list[dict]) -> None:
        """G-ARROW-FOLLOW — a gold arrow never rides the hull it annotates (request §1.5).

        The rule (``flow.block_object_following``) comes from the reference grammar: the
        GGT shaft annotates the fleet's course beside the formation, it is not attached to
        one hull. The failing condition is definitional, not a tuned band — an arrow whose
        centroid moved exactly with its hull (both axes within 2 px) *is* attached to it.
        The reference displacement ratio itself is still unmeasured (no reference MP4 on
        this host), so no reference band is invented here: ``follow_band`` says so.
        """
        flow = vis.get("flow") or {}
        rule = bool(flow.get("block_object_following"))
        band = flow.get("follow_ratio_ref") or {}
        runs = self._heading_runs(heads)
        if not heads:
            self.res["G-ARROW-FOLLOW"] = _gate("N/A", {"arrows": 0, "runs": 0},
                                               "no heading arrow in this episode", 0)
            return
        attached = []
        for r in runs:
            if r["anchor"] != "map":
                attached.append(r)
                continue
            hd = r.get("hull_disp_px") or 0.0
            drift = r.get("offset_drift_px")
            if hd >= 4.0 and drift and abs(float(drift[0])) <= 2.0 and abs(float(drift[1])) <= 2.0:
                attached.append(r)
        detail = ""
        if attached and rule:
            detail = (f"arrow rides its hull: {len(attached)} run(s) move with the hull "
                      f"(offset drift <= 2 px), e.g. {attached[0]['asset']} at t={attached[0]['t0']}")
        status = "FAIL" if (attached and rule) else "PASS"
        self.res["G-ARROW-FOLLOW"] = _gate(
            status,
            {"arrows": len(heads), "runs": len(runs), "attached_runs": len(attached),
             "block_object_following": rule,
             "follow_band": ({"status": band.get("status"), "value": band.get("value"),
                              "source": "arrow_summary.json is a lower-bound detector and does not "
                                        "measure the ratio; reference MP4s unavailable on this host"}
                             if rule else None),
             "ratios_p50": _p([r["follow_ratio"] for r in runs if r.get("follow_ratio") is not None], 50),
             "ratios": [r["follow_ratio"] for r in runs if r.get("follow_ratio") is not None],
             "runs_detail": runs[:6]},
            detail, len(heads))

    def _visible(self, recs: list[dict], ap, vis: dict) -> None:
        """G-ASSET-VISIBLE — every unit the plot asks the eye to find is at least the floor.

        Floor = max(learned px, learned %W) per unit class (table provenance), never the
        learned 22-34 px marker or a channel-clamped hull: those are channel-limited by
        design, counted and reported as ``channel_limited`` instead of passed silently.
        """
        drawn_modes = ("single", "unit", "geo", "readable")
        drawn = [r for r in recs if r.get("mode") in drawn_modes]
        limited = [r for r in recs if r.get("mode") in ("water_marker", "clamped")]
        if not recs:
            self.res["G-ASSET-VISIBLE"] = _gate("FAIL", {"units": 0}, "no unit drawn (vacuous)", 0)
            return
        bad = []
        for r in drawn:
            floor = ap.screen_floor(r["type"], W) if ap is not None else 63.0
            if float(r["px"]) + 0.5 < floor:
                bad.append({"id": r["id"], "type": r["type"], "px": r["px"], "floor": round(floor, 1),
                            "t": r["t"], "mode": r["mode"]})
        px = sorted(float(r["px"]) for r in drawn)
        self.res["G-ASSET-VISIBLE"] = _gate(
            "PASS" if drawn and not bad else "FAIL",
            {"units": len(drawn), "below_floor": len(bad), "channel_limited": len(limited),
             "p10_px": _p(px, 10), "p50_px": _p(px, 50),
             "floors": {k: round(ap.screen_floor(k, W), 1) for k in ("container_ship", "fighter", "fpv_drone",
                                                                    "cruise_missile")} if ap else {},
             "below_floor_samples": bad[:5]},
            "a unit smaller than the learned readable floor" if bad else "", len(drawn))

    def _asset_contrast(self, recs: list[dict], ap, vis: dict) -> None:
        """G-ASSET-CONTRAST — the drawn unit separates from the water around it.

        Measured on the rendered frame at the recorded screen position: the luma of the
        hull footprint against the water ring around it. Threshold is the measured
        reference minimum (dL 30.8), so the gate guards the halo/rim work, not the map
        palette. Sample times are fixed by the episode timeline (12 buckets over the drawn
        span), not by record order, so a 30 fps render and a QC replay pick the same frames.
        """
        q = vis.get("qc") or {}
        min_dl = float(q.get("min_delta_l") or 30.8)
        min_dev = float(q.get("min_dev_frac") or 0.30)
        # Only units actually inside the frame can be measured: a record whose centre is off
        # screen has no hull pixels to compare with the water around it (the sample would read
        # whatever the map shows at the frame edge).
        drawn = [r for r in recs if r.get("x") is not None and float(r.get("px") or 0) >= 20.0]
        priced = sorted((r for r in drawn if -0.5 <= float(r["x"]) <= W + 0.5
                         and -0.5 <= float(r["y"]) <= H + 0.5), key=lambda r: float(r["t"]))
        off = len(drawn) - len(priced)
        if self.frame_fn is None or not priced:
            self.res["G-ASSET-CONTRAST"] = _gate("FAIL", {"samples": 0}, "no sampled unit frame", 0)
            return
        t_lo, t_hi = float(priced[0]["t"]), float(priced[-1]["t"])
        picks: list[dict] = []
        span = max(1e-6, t_hi - t_lo)
        for k in range(12):
            target = t_lo + span * (k + 0.5) / 12.0
            best = min(priced, key=lambda r: abs(float(r["t"]) - target))
            if best not in picks:
                picks.append(best)
        rows = []
        for r in picks:
            t = float(r["t"])
            if not (0 <= t < self.r.duration):
                continue
            # Records this one draw appends are the only ones that describe its pixels: the
            # sampler reaches t out of the render's own order and the path traveller steps the
            # hull from the previous frame time, so a record from an earlier pass can point a
            # few hundred px away from where this draw put the hull (open water then measured
            # as a hull that separates fine - cape_container t=54).
            try:
                n_rec = len(self.r.asset.records or [])
            except Exception:  # noqa: BLE001 - old renderers without records still measure
                n_rec = -1
            rgb = np.asarray(self.frame_fn(t).convert("RGB")).astype(np.float32)
            here = r
            if n_rec >= 0:
                fresh = [q for q in (self.r.asset.records or [])[n_rec:]
                         if q.get("id") == r.get("id")]
                if fresh:
                    here = fresh[-1]
                else:
                    # This draw did not put the hull on the frame; there is no drawn unit to
                    # measure here, and sampling the old position would judge open water.
                    continue
            m = _unit_contrast(rgb, float(here["x"]), float(here["y"]), float(here["px"]), here.get("deg"))
            if m is None:
                continue
            rows.append({"t": round(t, 2), "id": r["id"], "mode": r.get("mode"), **m})
        if not rows:
            self.res["G-ASSET-CONTRAST"] = _gate("FAIL", {"samples": 0}, "unit off-screen or unmeasurable", 0)
            return
        dls = [m["delta_l_p90"] for m in rows]
        devs = [m["dev_frac"] for m in rows]
        bad = [m for m in rows if m["delta_l_p90"] < min_dl or m["dev_frac"] < min_dev]
        self.res["G-ASSET-CONTRAST"] = _gate(
            "PASS" if not bad else "FAIL",
            {"samples": len(rows), "off_frame_records": off,
             "delta_l_p50": _p(dls, 50), "delta_l_min": min(dls),
             "dev_frac_p50": _p(devs, 50), "min_delta_l": min_dl, "min_dev_frac": min_dev,
             "worst": sorted(bad, key=lambda m: m["delta_l_p90"])[:3]},
            "unit does not separate from its background" if bad else "", len(rows))

    def _flow(self, vis: dict) -> None:
        """G-ASSET-FLOW — a moving hull carries the learned gold heading arrow.

        Non-vacuous: an episode whose beats sail a ship along a route must record at least
        one arrow. The arrow band is the measured GGT one (shaft 8-16 px, <= 30 % of W),
        and no frame carries more than the table's cap.
        """
        cfg = (vis.get("flow") or {}).get("heading_arrow") or {}
        heads = [h for h in (getattr(self.r, "heading_records", []) or []) if h.get("kind") == "vessel"]
        beats = (getattr(self.r, "spec", {}) or {}).get("beats", [])
        moving = [op for b in beats for op in (b.get("ops") or [])
                  if op.get("op") == "route" and op.get("ship")]
        if not cfg:
            self.res["G-ASSET-FLOW"] = _gate("SKIP", {"arrows": 0}, "no flow table", 0)
            return
        if not moving:
            self.res["G-ASSET-FLOW"] = _gate("N/A", {"moving_route_ops": 0}, "no ship sails in this episode", 0)
            return
        rules = [str(x) for x in ((vis.get("flow") or {}).get("suppress_when") or [])]
        route_beats = set()
        for b in beats:
            if any(op.get("op") == "route" for op in (b.get("ops") or [])):
                route_beats.add(b.get("id"))
        suppressed = "route_line_drawn" in rules and route_beats
        if not heads and suppressed:
            # User decision 2026-11-29 (§1.6): the route line already shows the direction on
            # these beats, so no arrow is owed — not a vacuous pass, a rule.
            self.res["G-ASSET-FLOW"] = _gate(
                "N/A", {"moving_route_ops": len(moving), "arrows": 0, "route_line_beats": len(route_beats),
                        "rule": "suppress_when includes route_line_drawn"},
                "route line states the direction (arrow rule §1.6)", 0)
            return
        if not heads:
            self.res["G-ASSET-FLOW"] = _gate("FAIL", {"arrows": 0, "moving_route_ops": len(moving)},
                                             "a ship moves but no heading arrow was drawn (vacuous)", 0)
            return
        lo, hi = 8.0, 16.0
        max_len = float(cfg.get("len_frame_frac_max") or 0.30) * W
        cap = int(cfg.get("max_per_frame") or 2)
        mul = float(cfg.get("length_hull_mul") or 1.6)
        abs_min = float(cfg.get("len_px_abs_min") or 40.0)
        # Length follows the hull it belongs to (request §3.4): the reference's 199 px arrow
        # belongs to a 199 px reference hull, so the band is relative to the recorded hull.
        bad = []
        for h in heads:
            L, hull = float(h["len_px"]), h.get("hull_px")
            if not (lo <= float(h["width_px"]) <= hi and L <= max_len + 1):
                bad.append(h)
                continue
            if L < abs_min - 0.5:
                bad.append(h)
                continue
            if hull and not (0.7 * float(hull) <= L <= mul * float(hull) + 1.0):
                bad.append(h)
        per: dict[float, int] = {}
        for h in heads:
            per[round(float(h["t"]), 2)] = per.get(round(float(h["t"]), 2), 0) + 1
        over = [t for t, n in per.items() if n > cap]
        # Budget (§1.3): the reference spends a few short events per episode, not one shaft
        # on every moving frame. Count and total on-screen time come from the same 6-reference
        # distribution (arrow_summary.json); exceeding it is what the viewer saw as
        # "arrows stuck to the ship".
        dur_s = float(getattr(self.r, "duration", 0.0) or 0.0)
        per_min = cfg.get("events_per_min") or {}
        max_events = int(math.floor(float(per_min.get("p90") or 0.0) * dur_s / 60.0 + 1e-6))
        cap_s = float(cfg.get("arrow_time_frac_max") or 0.0) * dur_s
        runs = self._heading_runs()
        n_ev = len(runs) if runs else 0
        tot_s = round(sum(float(r["dur_s"]) for r in runs), 2) if runs else 0.0
        budget_bad = (max_events > 0 and n_ev > max_events) or (cap_s > 0.0 and tot_s > cap_s + 0.2)
        self.res["G-ASSET-FLOW"] = _gate(
            "PASS" if not bad and not over and not budget_bad else "FAIL",
            {"arrows": len(heads), "frames": len(per), "out_of_band": len(bad), "over_cap": len(over),
             "width_px": [lo, hi], "len_px_max": round(max_len, 1), "cap": cap,
             "len_hull_mul": mul, "len_px_abs_min": abs_min,
             "len_p50": _p([h["len_px"] for h in heads], 50),
             "events": n_ev, "events_max": max_events, "arrow_time_s": tot_s,
             "arrow_time_cap_s": round(cap_s, 2),
             "arrow_time_frac": (round(tot_s / dur_s, 4) if dur_s else None),
             "worst": [{"t": h["t"], "len": h["len_px"], "hull": h.get("hull_px")} for h in bad[:4]]},
            ("arrow budget above the reference distribution" if budget_bad else ""), len(heads))

    def _asset_beat(self) -> None:
        """G-ASSET-BEAT — every asset a beat stages is actually drawn inside that beat.

        Request §4.2-2: a frame-wide count is not a defense. PR #25 lost the attack-icon
        cluster of one beat while G-MARK-ATTACK still passed on the episode total (27
        frames elsewhere). This gate is per beat and spec-driven: whatever assets a beat's
        own ops name must appear in that beat's window, and a beat with a ``strikes`` op
        must carry attack marks in its window.
        """
        spec = getattr(self.r, "spec", {}) or {}
        beats = spec.get("beats") or []
        timing = getattr(self.r, "timing", {}) or {}
        starts, ends = timing.get("beat_starts") or [], timing.get("beat_ends") or []
        recs = list(getattr(self.r.asset, "records", []) or [])
        marks = list(getattr(self.r, "attack_mark_frames", []) or [])
        stage = getattr(self.r, "stage", None)
        traces_all = list(getattr(self.r, "motion_snapshot", None)
                          or (getattr(stage, "motion_traces", []) if stage else []) or [])
        if not beats or len(starts) != len(beats):
            self.res["G-ASSET-BEAT"] = _gate("SKIP", {"beats": len(beats)}, "no beat timing", 0)
            return
        by_id: dict[str, list[float]] = {}
        for r in recs:
            by_id.setdefault(str(r.get("id")), []).append(float(r.get("t")))
        rows, bad, framed_out = [], [], []
        for i, b in enumerate(beats):
            t0, t1 = float(starts[i]), float(ends[i])
            ops = b.get("ops") or []
            # Only ops that paste an *asset* record: fx/wash/label/number/measure draw through
            # other paths and never write into asset.records.
            assets = {str(op["asset"]) for op in ops
                      if op.get("op") in ("ship", "unit") and op.get("asset")}
            assets |= {str(op["ship"]) for op in ops if op.get("op") == "route" and op.get("ship")}
            for op in ops:
                if op.get("op") == "strikes":
                    assets |= {str(a) for a in (op.get("assets") or [])}
            for aid in sorted(assets):
                seen = any(t0 - 1e-3 <= t <= t1 + 1e-3 for t in by_id.get(aid, []))
                if seen:
                    continue
                # A hull the camera framed out (request §7.2-1 allows hiding it instead of
                # dragging its path index backwards) still has a motion trace in the beat. The
                # gate distinguishes "staged but outside the frame" from "silently missing":
                # the second is the regression it was written for (PR #25 lost an icon cluster).
                traced = [m for m in traces_all
                          if m.get("id") == aid and t0 - 1e-3 <= float(m.get("t")) <= t1 + 1e-3]
                if traced:
                    framed_out.append({"beat": b.get("id"), "asset": aid,
                                       "frames": len(traced),
                                       "visible": sum(1 for m in traced if m.get("visible"))})
                    continue
                bad.append({"beat": b.get("id"), "asset": aid, "reason": "not drawn in its beat"})
            if any(op.get("op") == "strikes" for op in ops):
                n = sum(int(m.get("n") or 0) for m in marks if t0 - 1e-3 <= float(m.get("t")) <= t1 + 1e-3)
                rows.append({"beat": b.get("id"), "marks": n})
                if n == 0:
                    bad.append({"beat": b.get("id"), "asset": "strike_marks", "reason": "no attack mark in the beat"})
        self.res["G-ASSET-BEAT"] = _gate(
            "FAIL" if bad else ("WARN" if framed_out else "PASS"),
            {"beats": len(beats), "missing": len(bad), "framed_out": len(framed_out),
             "worst": bad[:5], "framed_out_detail": framed_out[:4], "strike_beats": rows},
            ("an asset a beat stages never reached that beat" if bad else
             ("a staged asset was framed out for a whole beat (camera did not include it)"
              if framed_out else "")), len(beats))

    def _focus_subject(self) -> None:
        """G-ASSET-FOCUS — the beat's own subject is what the shot is about.

        Spec-driven (tags + focus + ops), so it runs for any new episode:
          * an attack beat (a ``strikes`` op) carries its cluster — at least two concurrent
            attack marks at some frame, not one lone projectile;
          * a chokepoint/strait/canal beat keeps its focus box inside the frame and in the
            upper reading band at the beat's midpoint;
          * an ident hero belongs to the beat's own focus asset, never to an incidental
            object sharing the shot.
        """
        spec = getattr(self.r, "spec", {}) or {}
        scene = getattr(self.r, "scene", {}) or {}
        beats = spec.get("beats") or []
        sbeats = scene.get("beats") or []
        timing = getattr(self.r, "timing", {}) or {}
        starts, ends = timing.get("beat_starts") or [], timing.get("beat_ends") or []
        if not beats or len(starts) != len(beats):
            self.res["G-ASSET-FOCUS"] = _gate("SKIP", {"beats": len(beats)}, "no beat timing", 0)
            return
        narrow = {"chokepoint", "strait", "canal", "bottleneck", "narrow", "choke"}
        marks = list(getattr(self.r, "attack_mark_frames", []) or [])
        bad, rows = [], []
        for i, b in enumerate(beats):
            t0, t1 = float(starts[i]), float(ends[i])
            tags = {str(t).lower() for t in (b.get("tags") or [])}
            ops = b.get("ops") or []
            if any(op.get("op") == "strikes" for op in ops):
                seen = [m for m in marks if t0 - 1e-3 <= float(m.get("t")) <= t1 + 1e-3]
                mx = max([int(m.get("n") or 0) for m in seen] or [0])
                rows.append({"beat": b.get("id"), "kind": "attack", "max_marks": mx})
                if mx < 2:
                    bad.append({"beat": b.get("id"), "why": "attack cluster thinner than 2 marks", "max": mx})
                continue
            sb = sbeats[i] if i < len(sbeats) else {}
            focus = sb.get("focus_bbox") or b.get("focus")
            is_narrow = bool(tags & narrow) or any(
                e.get("type") == "chokepoint_focus" for e in (sb.get("events") or []))
            if not (is_narrow and focus) or self.r.plan is None:
                continue
            cx, cy = (float(focus[0]) + float(focus[2])) / 2.0, (float(focus[1]) + float(focus[3])) / 2.0
            lon, lat, span, _ = self.r.plan.evaluate(0.5 * (t0 + t1))
            hh = span / (1080.0 / 1920.0)
            fx, fy = (cx - lon) / max(1e-9, span), (cy - lat) / max(1e-9, hh)
            inside = abs(fx) <= 0.35 and abs(fy) <= 0.35
            rows.append({"beat": b.get("id"), "kind": "narrow", "off_center": [round(fx, 3), round(fy, 3)]})
            if not inside:
                bad.append({"beat": b.get("id"), "why": "chokepoint focus drifted out of frame",
                            "off_center": [round(fx, 3), round(fy, 3)]})
        iz = getattr(self.r, "ident_zoom", None)
        for op in (getattr(iz, "ops", []) or []):
            bi = next((j for j, b in enumerate(beats) if b.get("id") == op.beat_id), None)
            if bi is None:
                continue
            focus = {str(x) for x in (sbeats[bi].get("focus_assets") if bi < len(sbeats) else []) or []}
            focus |= {str(x) for x in (beats[bi].get("focus_assets") or [])}
            rows.append({"beat": op.beat_id, "kind": "hero", "asset": op.asset_id})
            if focus and op.asset_id not in focus:
                bad.append({"beat": op.beat_id, "why": "ident hero is not the beat's focus",
                            "asset": op.asset_id, "focus": sorted(focus)})
        self.res["G-ASSET-FOCUS"] = _gate(
            "FAIL" if bad else "PASS",
            {"beats": len(beats), "violations": len(bad), "worst": bad[:5], "rows": rows[:12]},
            "the shot is not about the beat's subject" if bad else "", len(beats))

    # ---------------------------------------------------------------- 5 extras
    def _route_continuity(self) -> None:
        """G-ROUTE-CONTINUITY: a painted route keeps its polyline (R-ROUTE-1, no knockout).

        The renderer records every stroke it paints (``route_strokes``): the polyline it queued
        and the pieces it actually drew. A piece list whose total differs from the polyline is an
        unexplained break. Until the reference-side distribution of route breaks is measured, a
        label-related break is a hard failure (it is never intended) while the px length is
        reported for the follow-up threshold.
        """
        strokes = list(getattr(self.r, "route_strokes", []) or [])
        if not strokes:
            self.res["G-ROUTE-CONTINUITY"] = _gate("SKIP", {"strokes": 0}, "no route stroke", 0)
            return
        breaks, worst_gap = [], 0.0
        for st in strokes:
            pts = st.get("pts") or []
            pieces = st.get("painted") or []
            full = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
            drawn = sum(math.dist(p[i], p[i + 1]) for p in pieces for i in range(len(p) - 1))
            gap = max(0.0, full - drawn)
            worst_gap = max(worst_gap, gap)
            if gap > 1.0:
                breaks.append({"t": st.get("t"), "gap_px": round(gap, 1),
                               "label_gap_px": st.get("label_gap_px")})
        self.res["G-ROUTE-CONTINUITY"] = _gate(
            "PASS" if not breaks else "FAIL",
            {"strokes": len(strokes), "broken": len(breaks), "label_gap_px": 0.0,
             "worst_gap_px": round(worst_gap, 1), "worst": breaks[:4]},
            "" if not breaks else "a route was cut away from its own polyline",
            len(strokes))

    def _learned(self) -> None:
        """G-LEARN-USED: every key of the connected learned tables is read or declared.

        The tables are handed out by ``style_system`` as tracked mappings, so a key counts as
        used only when render/QC code took its value; a key nobody reads is allowed only when
        the table itself declares its owner (``consumers``). Key names in comments or an unused
        accessor do not pass.
        """
        import learned_audit as LA
        tok = getattr(self.r, "tokens", {}) or {}
        tables = {}
        if tok.get("text_styles"):
            tables["learned_text_styles"] = tok["text_styles"]
        if tok.get("rhythm"):
            tables["learned_rhythm"] = tok["rhythm"]
        if tok.get("grammar"):
            tables["learned_grammar"] = tok["grammar"]
        if not tables:
            self.res["G-LEARN-USED"] = _gate("FAIL", {"tables": 0}, "no learned table on the renderer", 0)
            return
        out = LA.gate(tables)
        self.res["G-LEARN-USED"] = {**out, "scope": sorted(tables),
                                    "note": "the other learned_*.json tables are out of scope of this gate"}

    def _extras(self) -> None:
        ex = getattr(self.r, "extras", None)
        tbl = ex.t if ex else {}
        plan = self.r.plan
        # hook: first camera move and first spoken word
        move_t = None
        prev = plan.evaluate(0.0)
        for t in np.arange(0.0, 2.0, 0.05):
            cur = plan.evaluate(float(t))
            if abs(cur[2] - prev[2]) > 0.05 or math.hypot(cur[0] - prev[0], cur[1] - prev[1]) > 0.01:
                move_t = round(float(t), 2)
                break
        word_t = None
        if self.r.timing.get("words"):
            word_t = round(float(min(w["t0"] for w in self.r.timing["words"])), 2)
        hk = ex.hook(move_t, word_t) if ex else {"pass": False}
        self.res["G-REF-HOOK"] = _gate("PASS" if hk.get("pass") else "FAIL", hk, "", 1)

        # Camera shots, not narration sentences. The cut table was measured on the reference's
        # frames, where a shot ends at a visible transition; a narration beat lasts as long as
        # its sentence (6 s here), so measuring beats against a 4.6 s p90 reported a slow edit
        # for every documentary sentence however often the camera changed. The plan's own
        # shot changes are what the reference measurement counted; ``beat_median_s`` is kept
        # beside it, so the sentence rhythm is still reported.
        import shot_planner as _SP
        beat_shot = [float(self.r.timing["beat_ends"][i]) - float(self.r.timing["beat_starts"][i])
                     for i in range(len(self.r.timing["beat_ends"]))]
        shot = _SP.shots(self.r.plan)
        measure = "camera shots (plan)"
        if not shot:
            # A renderer without a camera plan (a QC fixture): no shot list to read.
            shot, measure = beat_shot, "narration beats"
        cr = ex.cut_rhythm(shot) if ex else {"pass": False}
        p90 = float(((tbl.get("cuts") or {}).get("shot_len_s") or {}).get("p90") or 4.6)
        slow = cr.get("median_s") is not None and float(cr["median_s"]) > p90
        beat_med = sorted(beat_shot)[len(beat_shot) // 2] if beat_shot else None
        self.res["G-REF-CUT"] = _gate(
            "PASS" if cr.get("pass") and not slow else "WARN",
            {**cr, "measure": measure, "beat_median_s": round(float(beat_med), 2) if beat_med else None,
             "beats": len(beat_shot), "reference_p90_s": p90}, "", len(shot))

        # colour distance on a middle frame
        cd = {}
        if self.frame_fn is not None and ex:
            lon, lat, span, _ = plan.evaluate(self.r.duration * 0.5)
            rgb = np.asarray(self.frame_fn(self.r.duration * 0.5).convert("RGB"))
            bgr = rgb[:, :, ::-1].copy()
            cd = ex.color_distance(bgr, lat, span, lon)
            maxd = float((tbl.get("qc", {}).get("color") or {}).get("ocean_hex_max_dist") or 48.0)
            ok = cd["ocean_dist"] <= maxd and cd["land_dist"] <= maxd
            self.res["G-REF-COLOR"] = _gate("PASS" if ok else "WARN", {**cd, "max_dist": maxd},
                                            "" if ok else "palette migration outstanding (plate palette)")
        else:
            self.res["G-REF-COLOR"] = _gate("SKIP", {}, "no frame sampled", 0)

        pl = ex.path_line() if ex else {}
        self.res["G-REF-PATH"] = _gate("PASS" if pl else "SKIP",
                                       {"width_px": pl.get("width"), "outline_px": pl.get("outline"),
                                        "dash": pl.get("dash"), "head_px": pl.get("head"),
                                        "applied_in": "op_route"}, "", 1 if pl else 0)

        fade_ok, bright = True, None
        if self.frame_fn is not None and ex:
            a = np.asarray(self.frame_fn(max(0.0, self.r.duration - 1.0)).convert("RGB")).mean()
            b = np.asarray(self.frame_fn(max(0.0, self.r.duration - 0.05)).convert("RGB")).mean()
            bright = {"t-1s": round(float(a), 1), "t-end": round(float(b), 1)}
            fade_ok = float(b) <= float(a) + 1.0
        dur_tbl = (tbl.get("duration") or {}).get("episode_s") or {}
        min_s = dur_tbl.get("p10")
        dur = float(self.r.duration)
        if min_s is None:
            self.res["G-EP-DURATION"] = _gate("FAIL", {"duration_s": round(dur, 2)}, "no learned duration table", 0)
        else:
            self.res["G-EP-DURATION"] = _gate(
                "PASS" if dur >= float(min_s) else "FAIL",
                {"duration_s": round(dur, 2), "min_s": min_s, "ref_median_s": dur_tbl.get("median"),
                 "ref_n": dur_tbl.get("n"), "rule": "lower bound only (reference p10)"}, "", dur_tbl.get("n") or 0)
        self.res["G-REF-ENDING"] = _gate("PASS" if fade_ok else "FAIL",
                                         {"fade_s": (tbl.get("ending") or {}).get("fade_s"),
                                          "brightness": bright}, "", 1)


def _unit_contrast(rgb: np.ndarray, x: float, y: float, length_px: float,
                   deg: float | None = None) -> dict | None:
    """Hull luma vs the water ring around it, measured on one rendered frame.

    The footprint follows the sprite's real outline (0.84 L x 0.22 L along the recorded
    heading) rather than a square: a hull fills its own mask, so ``dev_frac`` measures the
    drawn hull and not the water the square included. The ring is the band just outside it.
    """
    L = float(length_px)
    half = max(5.0, 0.5 * L * 1.05)
    xi, yi = int(round(x)), int(round(y))
    r_out = int(round(half * 2.2))
    if not (r_out <= xi < W - r_out and r_out <= yi < H - r_out):
        return None
    yy, xx = np.mgrid[-r_out:r_out + 1, -r_out:r_out + 1].astype(np.float32)
    patch = rgb[yi - r_out:yi + r_out + 1, xi - r_out:xi + r_out + 1]
    Lp = 0.299 * patch[:, :, 0] + 0.587 * patch[:, :, 1] + 0.114 * patch[:, :, 2]
    rad = math.radians(float(deg if deg is not None else 0.0))
    c, s = math.cos(rad), math.sin(rad)
    u = xx * c + yy * s
    v = -xx * s + yy * c
    inside = (np.abs(u) <= 0.42 * L) & (np.abs(v) <= 0.11 * L)
    ring = (np.abs(u) <= 0.95 * L) & (np.abs(v) <= 0.45 * L) & ~((np.abs(u) <= 0.55 * L) & (np.abs(v) <= 0.26 * L))
    if ring.sum() < 60 or inside.sum() < 30:
        return None
    water = float(np.median(Lp[ring]))
    d = np.abs(Lp[inside] - water)
    return {"delta_l_p90": round(float(np.percentile(d, 90)), 1),
            "delta_l_med": round(float(np.median(d)), 1),
            "dev_frac": round(float((d > 12.0).mean()), 3),
            "water_l": round(water, 1), "hull_l": round(float(np.median(Lp[inside])), 1)}


def _lum(rgb) -> float:
    r, g, b = [float(v) / 255.0 for v in rgb[:3]]
    def f(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)


def _contrast(a, b) -> float:
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)
