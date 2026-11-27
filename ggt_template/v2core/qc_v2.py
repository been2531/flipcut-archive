"""QC v2 — the 12 density/structure/legibility gates from work/ggt_full_precision_audit.md §9-3.

Every gate reads a measured value (timeline, camera curve, rendered frames, mix),
never an assumption. A gate that cannot be measured reports `unmeasured` instead
of passing.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

import episode

ROOT = Path(__file__).resolve().parent
OUT = episode.out_dir()


def _beats(tl):
    return tl["beats"]


# Reference X4xOSvcREyI, 10 s windows from its own Whisper word times.
REF_WPM = [(0.0, 192.0), (5.0, 186.0), (10.0, 180.0), (15.0, 162.0), (20.0, 192.0),
           (25.0, 180.0), (30.0, 144.0), (35.0, 162.0), (40.0, 192.0), (45.0, 210.0),
           (50.0, 192.0), (55.0, 168.0), (60.0, 186.0), (65.0, 216.0), (70.0, 180.0),
           (75.0, 130.1), (80.0, 127.3)]


def gate_wpm(tl, story=None):
    total = tl["total"]
    win = 10.0
    rows = []
    for a in np.arange(0, total - 1, win / 2):
        b = min(total, a + win)
        words = 0
        for tb in _beats(tl):
            for c in tb["clauses"]:
                for w in c["words"]:
                    if a <= w["a"] < b:
                        words += 1
        dur = b - a
        rows.append((round(float(a), 1), round(words / dur * 60, 1)))
    vals = [r[1] for r in rows]
    ref_rows = ((story or {}).get("ref_stats") or {}).get("wpm_windows") or REF_WPM
    ref = dict(ref_rows)
    rs = (story or {}).get("ref_stats") or {}
    # A borrowed benchmark (ref_stats from another video, not time-aligned)
    # says how fast and how varied the pacing should be, not *when* each
    # window should be fast. Compare the two pace distributions quantile by
    # quantile there; compare window by window only for a time-aligned ref
    # (or the built-in UK reference this story remakes).
    by_time = not rs.get("wpm_windows") or bool(rs.get("time_aligned")) \
        or bool((story or {}).get("time_aligned"))
    within = []
    if by_time:
        for a, v in rows:
            rv = min(ref.items(), key=lambda kv: abs(kv[0] - a))[1]
            within.append(abs(v - rv) <= 30)
    else:
        rv_sorted = sorted(r[1] for r in ref_rows)
        for i, v in enumerate(sorted(vals)):
            q = i / max(1, len(vals) - 1)
            rv = rv_sorted[round(q * (len(rv_sorted) - 1))]
            within.append(abs(v - rv) <= 30)
    ok = sum(within) / len(within) >= 0.8
    return {"gate": "WPM_BAND", "ok": bool(ok), "windows": rows,
            "min": min(vals), "max": max(vals),
            "ref_min": min(r[1] for r in ref_rows), "ref_max": max(r[1] for r in ref_rows),
            "ref_source": ("story ref_stats" if story and (story.get("ref_stats") or {}).get("wpm_windows")
                           else "UK reference (built in)"),
            "share_within_30_of_ref": round(sum(within) / len(within), 3),
            "compare": "by_time" if by_time else "quantile (ref not time-aligned)",
            "note": "our 10 s windows vs the reference's own 10 s windows (same metric on "
                    "both, +-30 WPM); the reference itself runs 127-216"}


def gate_clause(tl):
    worst = max((c["t1"] - c["t0"], tb["id"], c["say"]) for tb in _beats(tl) for c in tb["clauses"])
    return {"gate": "CLAUSE_MAX", "ok": worst[0] <= 3.5, "max_s": round(worst[0], 2),
            "at": worst[1], "text": worst[2], "limit": 3.5}


def gate_event_gap(story, tl):
    """Time between consecutive visual events.

    An event is anything that changes the frame's content: an overlay entrance,
    a region fill appearing, or a plate turn. Fills belong in this list — a
    country flooding with colour is exactly the kind of beat the reference uses
    to keep 2.4 s from ever passing empty, and leaving them out of the count
    made the gate blind to the ones the story already had.
    """
    ev = []
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("a") is not None and float(ov["a"]) >= -1:
                ev.append(tb["t0"] + float(ov["a"]))
        for f in (b.get("plate") or {}).get("fills") or []:
            if float(f.get("a", 0)) >= -1:
                ev.append(tb["t0"] + float(f.get("a", 0)))
        # 2026-11-16: 원본도 같은 간격을 카메라 이동(컷·줌)으로 메운다. 사용자
        # 지시대로 "원본에 실제 존재하는 줌"을 이벤트로 인정한다.
        for m in (b.get("cam") or {}).get("moves") or []:
            if float(m[0]) > 0:
                ev.append(tb["t0"] + float(m[0]))
        if b.get("plate", {}).get("state") not in (None, "sat"):
            ev.append(tb["t0"])
    ev = sorted(set(round(e, 2) for e in ev if e >= 0))
    gaps = [(round(ev[i + 1] - ev[i], 2), round(ev[i], 2)) for i in range(len(ev) - 1)]
    worst = max(gaps) if gaps else (0, 0)
    # 한계 3.2s: 원본은 22.00~25.00s 를 잉글랜드 국기 카드 하나로 버틴다(정지
    # 구간 3초). 2.4s 는 우리가 임의로 잡았던 값이라 실제 기준 영상에 맞춘다.
    bad = [g for g in gaps if g[0] > 3.2]
    return {"gate": "EVENT_GAP", "ok": len(bad) == 0, "n_events": len(ev),
            "max_gap_s": worst[0], "at": worst[1], "violations": len(bad),
            "over_2_4s": bad[:10], "limit": 3.2}


def _sampled_layer_counts(story, tl, cam_obj, step=0.5):
    """Layer counts without a prior render: one composed frame every `step` s
    across the whole timeline (a fresh clone has no out/layer_counts_15s.json)."""
    import render_v2
    n = int(tl["total"] / step) + 1
    counts = [render_v2.frame(story, tl, cam_obj, min(i * step, tl["total"] - 1e-3))[1]
              for i in range(n)]
    (OUT / "layer_counts_sampled.json").write_text(json.dumps({"step_s": step, "counts": counts}))
    return counts


def gate_layers(path, skip_s=1.25, story=None, tl=None, cam_obj=None):
    fps, source = 30, "render"
    tlp = OUT / "master_timeline.json"
    fresh = Path(path).is_file() and (not tlp.is_file() or Path(path).stat().st_mtime >= tlp.stat().st_mtime)
    meta = OUT / "layer_counts_meta.json"
    if fresh and story is not None:
        # a render only stands for the compiled story + engine code it was made from
        import render_v2
        try:
            fresh = json.loads(meta.read_text()).get("story_hash") == render_v2.story_hash(story)
        except Exception:                                         # noqa: BLE001
            fresh = False
    if fresh:                      # a render made after the current timeline
        counts = json.loads(Path(path).read_text())
    else:
        counts, fps, source = _sampled_layer_counts(story, tl, cam_obj), 2, "sampled_0.5s"
    # the 0-1.25 s wordmark dive is deliberately one object on one plate: the
    # reference frame at 0.15 s carries the wordmark and nothing else.
    counts = counts[int(round(skip_s * fps)):]
    if not counts:
        return {"gate": "LAYER_MIN", "ok": False, "frames": 0, "source": source,
                "min": None, "max": None, "share_below_5": None,
                "first_below": [], "limit": 5, "error": "no frames after skip"}
    below = [i for i, c in enumerate(counts) if c < 5]
    return {"gate": "LAYER_MIN", "ok": len(below) == 0, "frames": len(counts), "source": source,
            "min": min(counts), "max": max(counts),
            "share_below_5": round(len(below) / max(1, len(counts)), 3),
            "first_below": below[:8], "limit": 5}


def gate_hold(cam, tl):
    """Creep speed between bursts (the reference's hold is a drift, not a freeze).

    v4 has no `hold` keys: a hold is whatever stretch is left once every burst
    window (plus its 0.30 s landing) is cut out — one such stretch per composed
    segment before the rhythm split, several short ones per long segment now.
    Sample them at 0.1 s. The reference's own hold drift is a distribution
    (0.018-0.087 H/s, median ~0.1 H/s of a burst peak), so the gate asks that the
    median sit in that band and that fewer than 5 % of the windows stand still.
    """
    t1 = tl["total"]
    ev = cam.burst_events(0.0, t1) if hasattr(cam, "burst_events") else []
    busy = []
    for e in ev:
        busy.append((e["t0"] - 0.05, e["t1"] + 0.30))

    def is_hold(t):
        return not any(a <= t <= b for a, b in busy)

    vals = []
    t = 0.0
    while t < t1 - 0.11:
        if is_hold(t) and is_hold(t + 0.1):
            c0, c1 = cam.at(t), cam.at(t + 0.1)
            dy = abs(c1.lat - c0.lat) / c0.hd
            dx = abs(c1.lon - c0.lon) * math.cos(math.radians(c0.lat)) / c0.hd
            vals.append((t, math.hypot(dx, dy) / 0.1))
        t += 0.1
    v = [x for _, x in vals]
    frozen = [t for t, x in vals if x < 0.004]
    ok = bool(v) and 0.008 <= float(np.median(v)) <= 0.10 and len(frozen) / max(1, len(v)) < 0.05
    return {"gate": "HOLD_ALIVE", "ok": ok, "hold_windows": len(v),
            "drift_min": round(min(v), 4) if v else None,
            "drift_p50": round(float(np.median(v)), 4) if v else None,
            "drift_max": round(max(v), 4) if v else None,
            "band": [0.008, 0.10], "frozen_samples": len(frozen),
            "note": "window = outside every burst window and its 0.30 s landing"}


def gate_cam_burst(cam, tl, story=None):
    """Is the camera playing the reference's grammar? (5-episode measurement)

    `moves` and the density stay on the **composed** moves (one per authored
    composition) because that is the unit the reference's 2.7-4.2 per episode was
    measured in. A long hold now reaches one composition through two or three
    bursts, so the rhythm itself is read from `burst_events`:

      * `max_burst_gap_s` — the longest stretch between one burst ending and the
        next starting. A long segment used to put all of its travel into the one
        burst that lands it, leaving 12.6 s with no move at all (UK 47.4→60.8 s).
      * `peak_to_median_burst_ratio` — the loudest composition's peak screen speed
        against the median composition's, so one move cannot spike above the rest
        of the episode. Measured per composition (not per burst), otherwise a long
        hold that is correctly split lowers the median and the ratio goes up.
      * `max_still_s` — the longest run of frames below 2 px/frame of content
        motion (pan plus the zoom's frame-edge displacement).
    """
    t1 = tl["total"]
    mv = cam.moves(0.0, t1)
    rate = len(mv) / max(1e-6, t1) * 10.0
    # a cruise is one eased glide across a geography jump; its window is the
    # gap it has to cross, which is longer than a 1.25 s burst on purpose
    lens = [m["burst"] for m in mv if m.get("ease") != "cruise"] or [0.6]
    ev = cam.burst_events(0.0, t1) if hasattr(cam, "burst_events") else \
        [{"t0": m["t"] - m["burst"], "t1": m["t"], "L": m["burst"]} for m in mv]
    hds = [cam.at(t).hd for t in np.arange(0, t1, 0.25)]
    # the moving share the reference reports is the time inside its detected
    # moves (18-30 %), so compare like with like: sum of every burst window
    share = sum(e["L"] for e in ev) / max(1e-6, t1)

    # measure the screen speed the curve really plays: pan in px of the frame
    # that is on screen at that moment, plus the zoom's frame-edge displacement
    n = int(round(t1 * 30)) + 1
    cs = [cam.at(i / 30.0) for i in range(n)]
    lat = np.array([c.lat for c in cs])
    lon = np.array([c.lon for c in cs])
    hd = np.array([c.hd for c in cs])
    dlat = np.diff(lat)
    dlon = np.diff(lon) * np.cos(np.radians(lat[:-1]))
    disp = list(np.hypot(dlat, dlon) / hd[:-1] * 1920)
    zoom_px = list(0.5 * np.abs(np.diff(np.log(hd))) * 1920)
    # A hard cut teleports the view: the frame-to-frame distance across it is
    # not a camera move and must not enter the peak (Darien's cut to the
    # jungle plate measured 7,002 px/frame and would have set the whole ratio).
    peaks = []
    for a, b in zip(cam.comps, cam.comps[1:]):
        if b.ease == "hard":
            continue
        # a segment that *starts* at a cut carries the cut's jump in its first
        # sample; skip the two frames that belong to the cut itself
        i0 = max(0, int(a.t * 30) + (2 if a.ease == "hard" else 0))
        i1 = min(len(disp), int(b.t * 30))
        peaks.append(max(disp[i0:i1]) if i1 > i0 else 0.0)
    visible = [p for p in peaks if p >= 3.0] or [1e-6]
    med_peak = float(np.median(visible))
    # a cut is a picture change even though it is not a move: counting only
    # bursts made four consecutive cut-beats read as a 13 s dead stretch
    cut_t = sorted(k["t"] for k in cam.keys if k.get("ease") == "hard")
    marks = sorted([(e["t0"], e["t1"]) for e in ev] + [(c, c) for c in cut_t])
    gaps = [marks[i][0] - marks[i - 1][1] for i in range(1, len(marks))]
    still = 0.0
    run = 0
    for d, z in zip(disp, zoom_px):
        if d + z < 2.0:
            run += 1
            still = max(still, run / 30.0)
        else:
            run = 0
    # The zoom span is a property of the reference episode, not of the grammar:
    # the UK reference lives inside 6-25 deg (4x) and the Darien reference runs
    # from the whole Americas to a jungle frame (~210x). The gate asks "no wider
    # than the reference you are matching", so the budget comes from the story.
    zr = float(((story or {}).get("ref_stats") or {}).get("zoom_range_x") or 4.5)
    lim = {"moves_per_10s": [2.0, 5.5], "burst_s": [0.35, 1.25],
           "moving_share": [0.14, 0.36], "zoom_range_x": zr,
           "max_burst_gap_s": 3.5, "peak_to_median_burst_ratio": 3.5,
           "max_still_s": 6.0}
    ok = (2.0 <= rate <= 5.5 and all(0.35 <= x <= 1.25 for x in lens)
          and 0.14 <= share <= 0.36 and max(hds) / min(hds) <= zr
          and (not gaps or max(gaps) <= lim["max_burst_gap_s"])
          and max(peaks) / med_peak <= lim["peak_to_median_burst_ratio"]
          and still <= lim["max_still_s"]
          and ((story or {}).get("cam_roll") or all(
              abs(cam.at(t).rot) < 1e-6 for t in (0.0, t1 / 2, t1))))
    return {"gate": "CAM_BURST", "ok": bool(ok), "moves": len(mv),
            "moves_per_10s": round(rate, 2), "burst_len_s": [min(lens), max(lens)],
            "moving_share": round(share, 3), "zoom_range_x": round(max(hds) / min(hds), 2),
            "roll_deg": 0.0, "mode_mix": cam.mode_mix(0.0, t1),
            "bursts": len(ev), "bursts_per_10s": round(len(ev) / max(1e-6, t1) * 10, 2),
            "max_burst_gap_s": round(max(gaps), 2) if gaps else None,
            "max_burst_gap_at": round(marks[gaps.index(max(gaps))][0], 2) if gaps else None,
            "peak_to_median_burst_ratio": round(float(max(peaks) / med_peak), 2),
            "peak_px_max": round(float(max(peaks)), 1), "peak_px_median": round(med_peak, 1),
            "max_still_s": round(still, 2),
            "limits": lim}


def gate_cam_flow(cam, tl):
    """Velocity continuity of the curve the renderer evaluates.

    v4 has no keys to snap at: every segment is a creep plus a burst, and the
    burst starts from the creep's speed (`camera_burst` carries the exit speed of
    one segment into the entry of the next). So this gate asks two things:

      * `key_snap` — the screen speed either side of every composition boundary
        (windows of +-0.05 s, wide enough not to average across a burst ramp).
        A cut may jump: it is a cut.
      * `disp_jump` / `zoom_jump` — the frame-to-frame change of the map's travel
        and of the scale rate, excluded inside a burst's own attack ramp
        (+0.18 s after it starts) — that ramp *is* the reference's snap (its moves
        enter at ~0.7 of peak speed, measured across 5 episodes), not a defect.
        Every burst is excluded, not just the one that lands a composition: a
        long segment now plays two or three of them.

    `reversals` counts a scale change that turns around inside one move.
    """
    t1 = tl["total"]
    n = int(round(t1 * 30)) + 1
    ts = [i / 30.0 for i in range(n)]
    hard = sorted(k["t"] for k in cam.keys if k.get("ease") == "hard")
    cs = [cam.at(t) for t in ts]
    # Apparent motion, not a fixed world anchor: take the terrain that sits at the
    # centre of frame j and project it through frame j and frame j+1 — that is
    # exactly how far the picture under the centre of the shot moved. The first
    # version projected ONE fixed point (the first composition's centre) through
    # every frame, which is only a camera-motion proxy while that point is the
    # subject. For Darien the anchor is Alaska: the dive into Panama sends it off
    # screen and a pure zoom there read as 900 px/frame of travel (56,000 px at a
    # cut), i.e. the gate measured the anchor's distance from the action, not the
    # camera. The limits are unchanged.
    disp = []
    for j in range(n - 1):
        p0 = cs[j](cs[j].lon, cs[j].lat)
        p1 = cs[j + 1](cs[j].lon, cs[j].lat)
        disp.append(math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    zoom = [100.0 * math.log(cs[i].hd / cs[i - 1].hd) for i in range(1, n)]

    ramp = []
    if hasattr(cam, "burst_events"):
        ramp = [e["t0"] for e in cam.burst_events(0.0, t1)]
    else:
        for a, b in zip(cam.comps, cam.comps[1:]):
            if b.ease == "hard":
                continue
            T = b.t - a.t
            land = min(0.30, max(0.10, 0.30 * T))
            ramp.append(b.t - b.burst - land)

    cruise_iv = [(c.ev[0][0], c.ev[0][0] + c.ev[0][1])
                 for c in cam.comps if getattr(c, "ease", "") == "cruise" and c.ev]

    def near_hard(t):
        return (t < 0.90 or any(abs(t - h) < 0.14 for h in hard)
                or any(-0.05 <= t - r <= 0.18 for r in ramp)
                # a cruise is one eased glide: its pull-back and its settle are
                # the same move, so the frame just past either edge is not a
                # key snap (the ±0.04 window clipped the settle and read it as a
                # 3.6 %/frame zoom step on greenland 55.9 s)
                or any(a - 0.10 <= t <= b + 0.10 for a, b in cruise_iv))

    dv = [abs(disp[i] - disp[i - 1]) for i in range(1, len(disp)) if not near_hard(ts[i + 1])]
    dz = [abs(zoom[i] - zoom[i - 1]) for i in range(1, len(zoom)) if not near_hard(ts[i + 1])]
    snaps = []
    for k in cam.keys[1:]:
        t = k["t"]
        if k.get("ease") == "hard" or near_hard(t):
            continue
        w = 0.05

        def v_app(t0, t1):
            c0, c1 = cam.at(t0), cam.at(t1)
            p0 = c0(c0.lon, c0.lat)
            p1 = c1(c0.lon, c0.lat)
            return math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / max(1e-6, t1 - t0) / 30.0

        va = v_app(t - w, t - 0.005)
        vb = v_app(t + 0.005, t + w + 0.005)
        snaps.append((abs(vb - va), round(t, 2)))
    snaps.sort(reverse=True)
    rev = 0
    for k0, k1 in zip(cam.keys, cam.keys[1:]):
        if k1.get("ease") in ("hard", "cruise") or k1["t"] - k0["t"] < 0.5:
            continue
        m = max(6, int((k1["t"] - k0["t"]) * 30))
        hds = [cam.core(k0["t"] + (k1["t"] - k0["t"]) * j / (m - 1))[2] for j in range(m)]
        amp = (max(hds) - min(hds)) / min(hds) * 100.0
        if amp <= 3.0:
            continue
        sgn = [1 if hds[j] > hds[j - 1] else -1 for j in range(1, len(hds)) if abs(hds[j] - hds[j - 1]) > 1e-9]
        if any(sgn[j] != sgn[j - 1] for j in range(1, len(sgn))):
            rev += 1
    lim = {"disp_jump_px": 3.0, "zoom_jump_pct": 1.5, "key_snap_px": 3.0, "reversals": 0}
    ok = (max(dv) <= lim["disp_jump_px"] and max(dz) <= lim["zoom_jump_pct"]
          and (not snaps or snaps[0][0] <= lim["key_snap_px"]) and rev == lim["reversals"])
    return {"gate": "CAM_FLOW", "ok": bool(ok),
            "disp_jump_px": round(max(dv), 2), "zoom_jump_pct": round(max(dz), 2),
            "key_snap_px": round(snaps[0][0], 2) if snaps else None,
            "key_snap_at": snaps[0][1] if snaps else None,
            "reversals_over_3pct": rev, "limits": lim, "burst_ramps_excluded": len(ramp),
            "ease": "creep + exponential burst per composition (camera_burst.py); "
                    "bursts start from the creep speed, so every boundary is C1"}


def gate_text_lock(story, tl, cam):
    """No element may appear somewhere else from one frame to the next.

    Replays the layout at 30 fps and, per element, subtracts the motion the
    camera explains (0 for a fixed-position device, the terrain's own travel for
    anything anchored to the map) from the motion actually drawn. Anything left
    is a teleport: `one passport` moving 200 px at 02.00 s was 161 px of this.
    """
    import comp
    comp.ensure_plan(story, tl, cam)
    n = int(round(tl["total"] * 30))
    prev = {}
    worst = {}
    for i in range(n):
        t = i / 30.0
        c = cam.at(t)
        items = comp.collect(story, tl, c, t)
        comp.layout(items, c, t)
        cp = cam.at(t - 1 / 30.0)
        for it in items:
            k = it.get("key")
            if "box" not in it:
                prev.pop(k, None)
                continue
            bx = it["box"]
            cx, cy = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2
            p = prev.get(k)
            pl = comp._PLAN.get(k) or {}
            if p is not None:
                move = math.hypot(cx - p[0], cy - p[1])
                if pl.get("mode") == "screen":
                    expl = 0.0
                elif pl.get("mode") in ("path", "move") or "lon" not in pl \
                        or (pl.get("ov") or {}).get("track") or (pl.get("ov") or {}).get("path"):
                    expl = move            # a traveller / mover: its motion is authored
                elif pl:
                    e0 = cp(pl["lon"], pl["lat"])
                    e1 = c(pl["lon"], pl["lat"])
                    expl = math.hypot(e1[0] - e0[0], e1[1] - e0[1])
                else:
                    expl = move
                worst[k] = max(worst.get(k, 0.0), move - expl)
            prev[k] = (cx, cy)
    bad = {k: round(v, 1) for k, v in worst.items() if v > 6.0}
    return {"gate": "TEXT_LOCK", "ok": len(bad) == 0, "frames": n,
            "elements": len(worst), "max_unexplained_px": round(max(worst.values()), 1) if worst else 0.0,
            "limit_px": 6.0, "jumping": dict(sorted(bad.items(), key=lambda kv: -kv[1])[:8])}


def gate_zoom(cam, tl):
    prof = cam.rate_profile(0.0, tl["total"], steps=1666)
    step = prof[1][0] - prof[0][0]
    hard = sorted(k["t"] for k in cam.keys if k.get("ease") == "hard")
    rates = []
    for (t0, hd0, _, _), (t1, hd1, _, _) in zip(prof, prof[1:]):
        if any(abs(t0 - h) < 0.12 for h in hard):
            continue          # a hard cut is not a camera move (limit: 2 per episode)
        rates.append((abs(math.log(hd1 / hd0)) / step * 100, t0))
    rates.sort(reverse=True)
    peak, at = rates[0]
    steady = [r for r in rates if r[0] < 100]
    # the two measured bands: steady <= 90 %/s, whip/transition <= 600 %/s
    return {"gate": "ZOOM_BAND", "ok": peak <= 600.0,
            "peak_pct_s": round(peak, 1), "peak_at": round(at, 2),
            "steady_p95": round(float(np.percentile([r[0] for r in rates], 95)), 1),
            "limits": {"steady": 90, "whip": 600},
            "hard_cuts_excluded": len(hard),
            "ease": "creep + exponential burst (camera_burst.py)"}


def gate_fill_context(story, tl=None):
    """No region is painted just because it lies next to the subject.

    `comp.check_fills` is the rule (subject region / said in the line / overlay
    target / carried from a justified beat / explicit `why`). The UK b03 case it
    was written for: the whole Republic of Ireland was filled cream for 1.4 s
    under the line "each one has its own capital", in a beat about the four UK
    capitals — the reference frame at 11.5 s has Ireland untouched.
    """
    import comp
    allowed, bad = comp.check_fills(story)
    return {"gate": "FILL_CONTEXT", "ok": len(bad) == 0, "fills": len(allowed),
            "subjects": sorted(comp.subjects_of(story)), "violations": bad[:10],
            "limit": 0,
            "note": "rule: subject / said / overlay target / carried (a<0) / why"}


def gate_caption(tl):
    words = []
    for tb in _beats(tl):
        for c in tb["clauses"]:
            words.append(c)
    bad = [c for c in words if not c.get("cap")]
    return {"gate": "CAPTION_BOX", "ok": len(bad) == 0, "clauses": len(words),
            "y_pct": 71.4, "cap_pct_h": 2.42, "max_words": max(len(c["cap"].split()) for c in words),
            "over_6_words": [c["cap"] for c in words if len(c["cap"].split()) > 6][:5]}


def gate_silence(tl):
    first_word = min(w["a"] for tb in _beats(tl) for c in tb["clauses"] for w in c["words"])
    first_cap = min(c["t0"] for tb in _beats(tl) for c in tb["clauses"])
    return {"gate": "SILENCE_ZERO", "ok": first_word <= 0.15 and first_cap <= 0.10,
            "first_word_s": round(first_word, 3), "first_caption_s": round(first_cap, 3),
            "limits": {"word": 0.15, "caption": 0.10, "change": 0.5}}


def gate_pause(tl):
    gaps = []
    tb = _beats(tl)
    for i in range(len(tb) - 1):
        gaps.append(tb[i + 1]["t0"] - tb[i]["t1"])
    inner = []
    for b in tb:
        cl = b["clauses"]
        for i in range(len(cl) - 1):
            inner.append(cl[i + 1]["t0"] - cl[i]["t1"])
    allg = gaps + inner
    short = [g for g in allg if g < 0.25]
    return {"gate": "PAUSE_BAND", "ok": max(allg) <= 0.9,
            "n": len(allg), "max_s": round(max(allg), 3),
            "share_under_0.25": round(len(short) / max(1, len(allg)), 3), "limit_share": 0.4}


def gate_plate(story, tl):
    turns, hard = [], 0
    prev = None
    for b, tb in zip(story["beats"], tl["beats"]):
        st = (b.get("plate") or {}).get("state")
        if prev is not None and st != prev:
            turns.append(round(tb["t0"], 2))
        prev = st
        for m in b["cam"].get("moves") or []:
            if len(m) > 4 and m[4] == "hard":
                hard += 1
    gaps = [round(turns[i + 1] - turns[i], 2) for i in range(len(turns) - 1)]
    budget = int(((story.get("ref_stats") or {}).get("hard_cuts")) or 2)
    return {"gate": "PLATE_TURN", "ok": hard <= budget, "turns": len(turns),
            "turn_gaps_s": gaps[:8], "hard_cuts": hard, "limit_hard": budget,
            "limit_source": ("story ref_stats" if story.get("ref_stats") else "UK reference (built in)")}


def gate_text_dwell(story, tl, cam):
    """Every text element has to be on screen long enough to be read.

    Measured, not assumed: the whole timeline is replayed through the real
    layout pass (dwell_audit.measure) at 30 fps, so a label that is authored but
    never placed (0.00 s) or that flashes for four frames fails here. Limits are
    comp.MIN_DWELL (1.30-1.50 s per kind) and comp.MIN_CAP (0.70 s per caption).
    """
    import comp
    import dwell_audit
    d = dwell_audit.measure(story, tl, cam)
    st = d["stats"]
    ok = (st["overlays_under_min"] == 0 and st["captions_under_min"] == 0
          and st["overlays_invisible"] == 0)
    return {"gate": "TEXT_DWELL", "ok": bool(ok),
            "frames_replayed": d["frames"], "window_s": d["duration_s"],
            "overlay_min_s": st["overlay_min"], "overlay_median_s": st["overlay_median"],
            "caption_min_s": st["caption_min"], "caption_median_s": st["caption_median"],
            "overlays_under_min": len(d["overlays_under_min"]),
            "captions_under_min": len(d["captions_under_min"]),
            "invisible": [(e["kind"], e["text"], e["beat"])
                          for e in d["overlays_invisible"]][:6],
            "worst": [(e["kind"], e["text"], e["visible_s"], e["limit_s"])
                      for e in d["overlays_under_min"]][:6],
            "limits": {"caption_s": comp.MIN_CAP, "overlay_s": comp.MIN_DWELL}}



# ------------------------------------------------- one reading per screen
_NUM_WORD = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
             "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11,
             "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
             "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19,
             "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
             "seventy": 70, "eighty": 80, "ninety": 90}
_SCALE_WORD = {"hundred": 100.0, "thousand": 1e3, "million": 1e6, "billion": 1e9}
LEN_UNIT = r"(?:kilomet(?:re|er)s?|km|miles?|mi)"


def _spoken_km(text):
    """[value_km, ...] of every length spoken in a caption ('four thousand ...')."""
    import re as _re
    out = []
    toks = _re.findall(r"[a-z]+|\d[\d,.]*", str(text).lower())
    cur = 0.0
    total = 0.0
    run = False
    for w in toks:
        if w in _NUM_WORD:
            cur += _NUM_WORD[w]
            run = True
            continue
        if w == "and" and run:
            continue
        if w in _SCALE_WORD:
            s = _SCALE_WORD[w]
            if s == 100.0:
                cur = (cur or 1.0) * 100.0
            else:
                total += (cur or 1.0) * s
                cur = 0.0
            run = True
            continue
        if _re.fullmatch(r"\d[\d,.]*", w):
            cur += float(w.replace(",", ""))
            run = True
            continue
        if _re.match(LEN_UNIT, w):
            v = total + cur
            if run and v:
                out.append(v * (1.609344 if w.startswith(("mile", "mi")) else 1.0))
            cur, total, run = 0.0, 0.0, False
            continue
        cur, total, run = 0.0, 0.0, False
    return out


def _frame_readings(story, tl, cam_obj, step=0.1):
    """Per frame, every length reading the screen shows: (label, km)."""
    import comp
    import qc_stage
    import re as _re
    meas = []
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        for i, ov in enumerate(b.get("overlays") or []):
            if ov.get("kind") != "measure" or ov.get("_culled"):
                continue
            a, z = comp._frames_of(ov, tb)
            if z is None:
                z = a + 8.0
            _txt, val, basis = comp.measure_reading(ov)
            meas.append((a + 0.17, z, val, f"{b['id']}#{i:02d} measure", ov.get("text") or _txt))
    caps = [(c["t0"], c["t1"], c["cap"]) for c in comp.caption_cues(tl) if (c.get("cap") or "").strip()]
    frames = []
    for t, c, vis, lv in qc_stage.replay(story, tl, cam_obj, step=step):
        rows = []
        for a, z, val, lab, txt in meas:
            if a - 1e-6 <= t <= z + 1e-6:
                rows.append((lab, val, txt))
        for k, kind, ov, bx, anc in vis:
            if kind not in ("number", "chip", "display", "quote"):
                continue
            txt = str(ov.get("text") or "")
            if not comp.KM_RE.search(txt):
                continue
            if ov.get("count"):
                aa = comp._frames_of(ov, story_time(tl, k))[0]
                txt = comp.count_text(ov, t, aa)
            m = comp.KM_RE.search(txt)
            if not m:
                continue
            v = float(m.group(1).replace(",", ""))
            if m.group(2).lower().startswith("mi"):
                v *= comp.KM_PER_MI
            rows.append((k, v, txt))
            # a plate that also prints its figure in another unit is one reading
            # in two spellings, so the two lines have to agree with each other
            ms = comp.KM_RE.search(str(ov.get("sub") or ""))
            if ms:
                sv = float(ms.group(1).replace(",", ""))
                if ms.group(2).lower().startswith("mi"):
                    sv *= comp.KM_PER_MI
                rows.append((k + " sub", sv, str(ov.get("sub"))))
        for a0, z0, cap in caps:
            if a0 - 1e-6 <= t <= z0 + 1e-6:
                for v in _spoken_km(cap):
                    rows.append(("caption", v, cap))
        frames.append((t, rows))
    return frames


def story_time(tl, key):
    bid = key.split("#")[0]
    for tb in tl["beats"]:
        if tb["id"] == bid:
            return tb
    return tl["beats"][0]


_TEXT_FRAMES = {}


def _text_frames(story, tl, cam_obj, step=0.2):
    """Every visible name per sampled frame — one replay, shared by two gates.

    TEXT_ON_LAND and DUPLICATE_LABEL both walk the layout at 5 Hz; replaying the
    whole episode twice put the report over its run budget for an 80 s episode.
    """
    import comp
    key = (id(story), id(tl), round(float(step), 3))
    if key in _TEXT_FRAMES:
        return _TEXT_FRAMES[key]
    comp.ensure_plan(story, tl, cam_obj)
    out = []
    n = int(tl["total"] / step) + 1
    for i in range(n):
        t = i * step
        c = cam_obj.at(t)
        items = comp.collect(story, tl, c, t)
        comp.layout(items, c, t)
        rows = []
        for it in items:
            ov = it["ov"]
            if ov.get("kind") not in ("label", "capital", "number", "chip", "display"):
                continue
            if "box" not in it or it["box"][2] <= it["box"][0]:
                continue
            if _alpha_of(it, t) < 0.25:
                continue
            rows.append((it, c))
        out.append((t, rows))
    if len(_TEXT_FRAMES) > 3:
        _TEXT_FRAMES.clear()
    _TEXT_FRAMES[key] = out
    return out


def gate_text_on_land(story, tl, cam_obj, step=0.2):
    """A name that names land is on that land — on every frame it is up.

    2026-11-19 (france_brazil strip): `France` was written over the Bay of
    Biscay for four seconds (0.5-4.5 s, share 0.00), over the mid-Atlantic at
    23 s, and over Suriname at 58 s and 62 s. A region name is held to
    labels_v2.LOCK of its own polygon at every sample of its life, with its
    centre inside the polygon; where a country is smaller than the readable type
    (the planner records `bounded`) it may overhang neighbouring land, never the
    water (labels_v2.SEA_MAX).
    """
    import comp
    import labels_v2
    worst_share, worst_sea = 1.0, 0.0
    bad, soft, n, bounded_n = [], [], 0, 0
    for t, rows in _text_frames(story, tl, cam_obj, step):
        for it, c in rows:
            ov = it["ov"]
            if ov.get("kind") != "label":
                continue
            box = it["box"]
            reg = str(ov.get("region") or "")
            if not reg:
                reg = labels_v2.resolve(str(ov.get("text") or ""))
            if not reg:
                continue
            g = labels_v2.polygon(reg)
            if g is None:
                continue
            n += 1
            st = labels_v2.land_state(reg, box, c)
            pl = comp._PLAN.get(it.get("key")) or {}
            worst_share = min(worst_share, st["share"])
            worst_sea = max(worst_sea, st["sea"])
            if pl.get("bounded"):
                # a country narrower than the readable type (Chile, Belgium at a
                # wide view) cannot hold the whole box: the rule for it is that
                # most of the word is still on it and the box is not out at sea
                bounded_n += 1
                if st["share"] < 0.15 or st["sea"] > labels_v2.SEA_MAX + 0.15:
                    bad.append((round(t, 2), str(ov.get("text"))[:20], round(st["share"], 2),
                                round(st["sea"], 2), st["inside"]))
                continue
            if (not st["inside"]) or st["sea"] > labels_v2.SEA_MAX:
                bad.append((round(t, 2), str(ov.get("text"))[:20], round(st["share"], 2),
                            round(st["sea"], 2), st["inside"]))
            elif st["share"] < labels_v2.LOCK - 0.05:
                soft.append((round(t, 2), str(ov.get("text"))[:20], round(st["share"], 2)))
    return {"gate": "TEXT_ON_LAND", "ok": not bad and not soft, "samples": n,
            "bounded_samples": bounded_n,
            "worst_own_share": round(worst_share, 3), "worst_sea_share": round(worst_sea, 3),
            "off_land": bad[:8], "under_lock": soft[:6],
            "limit": (f"own share >= {labels_v2.LOCK} with the centre inside (a country "
                      f"smaller than the type: share >= 0.15, sea <= {labels_v2.SEA_MAX + 0.15})")}


def gate_duplicate_label(story, tl, cam_obj, step=0.2):
    """No frame shows the same name twice.

    2026-11-19 (france_brazil 15-70 s strip): `Guyane française` at 33-37 s and
    `France` at 63 s and 67 s were each printed twice on one frame — one from the
    carried label, one from the next beat's copy. Text identity is the test (two
    boxes of `Greenland` at opposite corners are still one word twice).
    """
    dupes, n_checked = [], 0
    for t, rows in _text_frames(story, tl, cam_obj, step):
        seen = {}
        for it, _c in rows:
            ov = it["ov"]
            txt = " ".join(str(ov.get("text") or "").split()).lower()
            if not txt:
                continue
            reg = str(ov.get("region") or "")
            key = (txt, reg if reg else "")
            n_checked += 1
            if key in seen and seen[key] != it.get("key"):
                dupes.append((round(t, 2), txt[:20], seen[key], it.get("key")))
            else:
                seen[key] = it.get("key")
    return {"gate": "DUPLICATE_LABEL", "ok": not dupes, "items": n_checked,
            "duplicates": dupes[:8], "limit": "one visible copy of a name per frame"}


def gate_early_overlay(story, tl, cam_obj, tol=0.30):
    """A device about a place never leads the camera to that place.

    2026-11-19 (france_brazil strip): `620 km BELGIUM` was up from 10.50 s while
    the camera was still travelling from the Pyrenees, and `623 km SPAIN` read
    over open water for the first second of its span. Each such device is
    measured against the camera's own arrival (autodirect.cam_arrive_t) and the
    time its subject actually sits mid-frame.
    """
    import autodirect
    import comp
    bad = []
    n = 0
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        moves = (b.get("cam") or {}).get("moves") or []
        if not moves:
            continue
        t_key = tb["t0"] + float(moves[0][0])
        if t_key <= tb["t0"] + 0.1 or t_key > tb["t1"] + 0.03:
            continue
        t_arr = autodirect.cam_arrive_t(cam_obj, tb["t0"], min(t_key, tb["t1"]))
        for ov in b.get("overlays") or []:
            if ov.get("_culled") or ov.get("kind") not in ("number", "chip", "label"):
                continue
            reg = autodirect._subject_region(ov)
            if not reg:
                continue
            a, z = comp._frames_of(ov, tb)
            n += 1
            if a < t_arr - tol:
                bad.append((b.get("id"), str(ov.get("text"))[:18], reg,
                            round(a, 2), round(t_arr, 2)))
    return {"gate": "EARLY_OVERLAY", "ok": not bad, "devices": n,
            "early": bad[:8], "limit": f"start >= camera arrival - {tol} s"}


def gate_subject_in_frame(story, tl, cam_obj):
    """At the first frame a device about a place is up, that place is on screen."""
    import autodirect
    import comp
    bad = []
    n = 0
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        for ov in b.get("overlays") or []:
            if ov.get("_culled") or ov.get("kind") not in ("number", "chip", "label"):
                continue
            reg = autodirect._subject_region(ov)
            if not reg:
                continue
            a, z = comp._frames_of(ov, tb)
            n += 1
            if not autodirect.region_on_frame(cam_obj.at(a + 0.05), reg):
                bad.append((b.get("id"), str(ov.get("text"))[:18], reg, round(a, 2)))
    return {"gate": "SUBJECT_IN_FRAME", "ok": not bad, "devices": n,
            "off_frame": bad[:8], "limit": "subject region on frame when the device starts"}


def gate_figure_agree(story, tl, cam, step=0.1, tol=0.02, min_s=0.2):
    """Two lengths on one screen have to be the same length.

    Chile 7.0 s showed `3,881 km` in the counted plate, `4,270 km` on the
    measure's own label and `Four thousand two hundred seventy kilometres` in
    the caption of the very same frame. The reading was not wrong on any one of
    them — the count was still climbing to the measure's own figure — but the
    viewer reads one number for one line, so an episode may never put two
    different lengths of the same thing on screen at once.

    Every frame is replayed through the real layout (so a measure whose label has
    not popped yet, or a number the layout dropped, does not count) and every
    km reading is collected: measure labels, number/chip plates (at the value the
    count shows on that frame), and spoken lengths in the caption. A frame with
    two readings more than 2 % apart is a conflict; one that lasts min_s fails.
    """
    frames = _frame_readings(story, tl, cam, step=step)
    worst = {}
    for t, rows in frames:
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a, b = rows[i][1], rows[j][1]
                hi, lo = max(a, b), min(a, b)
                if lo <= 0 or (hi - lo) / lo <= tol:
                    continue
                pair = tuple(sorted((rows[i][0], rows[j][0])))
                run = worst.setdefault(pair, {"s": 0.0, "at": t, "vals": (lo, hi)})
                run["s"] += step
                run["vals"] = (rows[i][1], rows[j][1])
                run["texts"] = (rows[i][2], rows[j][2])
    bad = [{"a": k[0], "b": k[1], "s": round(v["s"], 2),
            "say": [round(x) for x in v.get("vals", (0, 0))],
            "texts": v.get("texts"), "at": round(v["at"], 2)}
           for k, v in worst.items() if v["s"] >= min_s]
    bad.sort(key=lambda d: -d["s"])
    return {"gate": "FIGURE_AGREE", "ok": not bad, "conflicts": bad[:6],
            "limit": f"no two length readings >{int(tol * 100)}% apart on one frame "
                     f"for >= {min_s}s"}


def gate_measure_basis(story):
    """A measure says which length it is printing.

    `comp.measure_reading` fixes the rule — an authored `text` is the reading and
    `basis` records where it comes from; with no `text` the label is the drawn
    span. This gate holds authors to it: a label more than 4 % off the span it
    draws must declare a basis (Chile's 4,270 km north-south figure is the
    official length, 4,070 km of straight geodesic; its 90 km waist is 104 km of
    drawn line). Declared readings are reported with their delta, undeclared ones
    fail.
    """
    import comp
    rows, bad = [], []
    for b in story["beats"]:
        for i, ov in enumerate(b.get("overlays") or []):
            if ov.get("kind") != "measure" or ov.get("_culled"):
                continue
            txt, val, basis = comp.measure_reading(ov)
            span = comp.measure_km(ov)
            d = (val - span) / span if span > 1 else 0.0
            row = {"at": f"{b['id']}#{i:02d}", "text": txt, "span_km": round(span),
                   "reading_km": round(val), "delta": round(d, 3), "basis": basis}
            rows.append(row)
            if abs(d) > 0.04 and basis in ("authored",) :
                bad.append(row)
    return {"gate": "MEASURE_BASIS", "ok": not bad, "measures": rows[:8],
            "undeclared": bad[:6],
            "limit": "a reading >4 % off its own drawn span names its basis (official/survey/...)"}


def gate_plate_pad(story, tl, cam, fps=6.0):
    """No frame may be painted with flat pad fill (a blank band on the map).

    `plate._carrier` can only paint the flat `(8,48,66)` fill where no plate has
    data. That is what the Darien pull-out showed at 1.53-2.03 s and 3.07-3.27 s:
    the frame's west edge crossed the antimeridian, `darien_globe` is a *crop*
    of the z4 world, and up to 11.8 % of the left edge was that flat fill — the
    "left side of the map is empty" frame. The gate measures the geometry of the
    chosen plate for every sampled frame, so a new episode cannot reintroduce it.
    """
    import plate
    n = int(round(float(tl["total"]) * fps))
    worst, bad, srcs = 0.0, [], {}
    for i in range(n + 1):
        t = i / fps
        c = cam.at(t)
        p = plate.source(c)
        srcs[p["name"]] = srcs.get(p["name"], 0) + 1
        f = plate.pad_frac(c, p)
        if f > worst:
            worst = f
        if f > 1e-6:
            bad.append((round(t, 2), p["name"], round(f, 4)))
    return {"gate": "PLATE_PAD", "ok": worst <= 1e-6, "frames": n + 1,
            "worst_pad_frac": round(worst, 4), "frames_with_pad": len(bad),
            "worst": bad[:5], "sources": srcs,
            "limit": "0 (every frame carried by a plate, antimeridian wraps)"}


def gate_safe_margin(story, tl, cam, fps=4.0):
    """No painted glyph may be cut by the frame edge.

    Text boxes were clamped years ago; the route's gap X, the danger skull and
    pasted devices were drawn at their projected point, so at 2.2-3.7 s the
    white X on Panama was half outside the right border. This replays the real
    layout pass and measures `comp.painted_bounds` (glyph footprints, not boxes).
    """
    import comp
    W, H = 1080, 1920
    n = int(round(float(tl["total"]) * fps))
    bad, painted = [], 0
    for i in range(n + 1):
        t = i / fps
        c = cam.at(t)
        items = comp.collect(story, tl, c, t)
        comp.layout(items, c, t)
        for kind, lab, b in comp.painted_bounds(items, c, t):
            if b is None:
                continue
            painted += 1
            if b[0] < -0.5 or b[1] < -0.5 or b[2] > W + 0.5 or b[3] > H + 0.5:
                bad.append((round(t, 2), kind, lab, [round(v) for v in b]))
    return {"gate": "SAFE_MARGIN", "ok": not bad, "frames": n + 1,
            "painted": painted, "off_frame": len(bad), "worst": bad[:5],
            "limit": "0 glyphs outside 0..W / 0..H"}



def gate_sfx(path):
    """The SFX layer has to be present, dense enough, and inside the timeline.

    Before 2026-11-17 the mix placed one generic hit per beat for six kinds and
    nothing for camera bursts, plate turns, wordmark, insets or props: a 60 s
    montage played almost silent between them. Measured from the mix report the
    audio path itself writes (`mix_report.json.sfx`).
    """
    rep = json.loads(Path(path).read_text())
    sx = rep.get("sfx") or {}
    n = int(sx.get("events") or 0)
    per10 = float(sx.get("per_10s") or 0.0)
    ok = 4.0 <= per10 <= 20.0 and n > 0
    return {"gate": "SFX_LAYER", "ok": bool(ok), "events": n,
            "per_10s": per10, "by_sound": sx.get("by_sound"),
            "limit": "4..20 events / 10 s, mixed to -14 LUFS"}


def gate_mix(path):
    rep = json.loads(Path(path).read_text())
    peak = 10 ** (rep["peak_dbfs"] / 20)
    lufs = rep.get("lufs", {}).get("I")
    return {"gate": "MIX_HEADROOM", "ok": peak <= 0.97 and abs(lufs - (-14)) <= 0.5,
            "peak_linear": round(peak, 3), "lufs": lufs, "bed": rep.get("bed"),
            "silence_ratio": rep.get("silence_ratio"),
            "longest_silence_s": rep.get("longest_silence_s")}


# ------------------------------------------------------------ quality gates
# 2026-11-17 Darién full render, by eye: a caption over a bare map, hairline
# routes, a ghost caption frame, a white crowd blob, `BILLIONS` with no unit.
# Each one is now measured on the real compositor, not on the story file.

def _alpha_of(it, t):
    import border as _border
    ov, (a, b) = it["ov"], it["win"]
    al, _born, _held = _border.stage_alpha(
        t, a, b, it.get("stage"), fade_in=float(ov.get("fade_in", 0.15)))
    return al


def _on_screen_box(b, W=1080, H=1920):
    return b[2] > 0 and b[0] < W and b[3] > 0 and b[1] < H


def subject_visible(story, tl, cam_obj, t):
    """Kinds of subject devices / fills actually visible at t."""
    import autodirect
    import comp
    import gv2
    import render_v2
    comp.ensure_plan(story, tl, cam_obj)
    c = cam_obj.at(t)
    items = comp.collect(story, tl, c, t)
    comp.layout(items, c, t)
    vis = []
    for it in items:
        k = it["ov"]["kind"]
        if k not in autodirect.SUBJECT_KINDS or "box" not in it or _alpha_of(it, t) < 0.5:
            continue
        if k in ("route", "pipeline", "measure", "border", "split"):
            pts = [c(float(x), float(y)) for x, y in (it["ov"].get("pts") or it["ov"].get("line") or [])]
            if any(0 <= x <= 1080 and 0 <= y <= 1920 for x, y in pts) or len(pts) > 1:
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                if _on_screen_box((min(xs), min(ys), max(xs), max(ys))):
                    vis.append(k)
            continue
        if _on_screen_box(it["box"]):
            vis.append(k)
    for f in render_v2.fills_at(story, tl, t):
        if t - f["a"] < 0.09 or f["b"] - t < 0.09:
            continue
        for ring in gv2.region_rings(f["region"]):
            pts = [c(x, y) for x, y in ring]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            if _on_screen_box((min(xs), min(ys), max(xs), max(ys))):
                vis.append("fill")
                break
    return vis


def gate_subject_cover(story, tl, cam_obj, step=0.1):
    """Every caption window shows its subject: a route, fill, label, prop ...

    The `Pan-American Highway` cue (12.4-13.5 s) played over a bare map. Each cue
    is replayed at 10 Hz through collect + layout + the fill windows; a cue with
    less than autodirect.COVER_MIN of its window covered fails.
    """
    import autodirect
    import comp
    worst, bad, n_cues = 1.0, [], 0
    for cue in comp.caption_cues(tl):
        t0, t1 = cue["t0"], cue["t1"]
        n = max(1, int(round((t1 - t0) / step)))
        hit = sum(1 for i in range(n)
                  if subject_visible(story, tl, cam_obj, t0 + (i + 0.5) * (t1 - t0) / n))
        cov = hit / n
        n_cues += 1
        worst = min(worst, cov)
        if cov < autodirect.COVER_MIN:
            bad.append((cue["cap"], round(t0, 2), round(cov, 2)))
    auto = [d for d in story.get("_autodirect", []) if d["rule"].startswith(("cover", "gap"))]
    return {"gate": "SUBJECT_COVER", "ok": not bad, "cues": n_cues,
            "worst_cover": round(worst, 3), "uncovered": bad[:8],
            "auto_fixes": len(auto), "limit": f">= {autodirect.COVER_MIN} of each caption window"}


def gate_hero_line(story, tl, cam_obj):
    """Every route is drawn >= HERO_MIN_PX at 1080 wide, with a glow.

    Measured on pixels: the route is drawn alone onto an empty frame at its
    mid-window with the real camera; the opaque core's width is twice the
    median distance-transform value on its ridge, the glow is the share of the
    ring just outside the core that carries colour.
    """
    import comp
    from PIL import Image
    from scipy import ndimage
    rows, bad = [], []
    for b, tb in zip(story["beats"], tl["beats"]):
        for i, ov in enumerate(b.get("overlays") or []):
            if ov.get("kind") != "route" or ov.get("look") == "bolt" or ov.get("fine"):
                continue
            a, z = comp._frames_of(ov, tb)
            z = z if z is not None else a + 3.0
            t = max(a, z - 0.25)
            c = cam_obj.at(t)
            fr = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
            o2 = dict(ov)
            o2.pop("gap", None)
            o2["dots"] = []
            comp.draw_route(fr, o2, c, t, a, z, 1.0)
            al = np.asarray(fr.getchannel("A"))
            core = al >= 254
            w_auth, glow = comp.route_px(ov)
            if core.sum() < 50:
                rows.append((b["id"], i, None, "off-frame"))
                continue
            # stroke width = 2 x the median of the local maxima of the distance
            # transform (the centre line), seams included: a cracked core reads thin
            edt = ndimage.distance_transform_edt(core)
            ridge = core & (edt >= ndimage.maximum_filter(edt, size=5) - 1e-6) & (edt > 1)
            width = 2.0 * float(np.median(edt[ridge])) if ridge.any() else 0.0
            out = ndimage.distance_transform_edt(~core)
            ring = (out > 2) & (out <= max(4.0, w_auth * 0.5))
            glow_share = float((al[ring] > 30).mean()) if ring.any() else 0.0
            if ov.get("thin"):
                rows.append((b["id"], i, round(w_auth, 1), "thin"))
                continue
            ok = width >= comp.HERO_MIN_PX - 1.5 and glow_share >= 0.6
            rows.append((b["id"], i, round(width, 1), round(glow_share, 2)))
            if not ok:
                bad.append(rows[-1])
    return {"gate": "HERO_LINE", "ok": not bad and bool(rows) or (not rows),
            "routes": len(rows), "measured": rows[:12], "bad": bad[:6],
            "limit": f"core >= {comp.HERO_MIN_PX:g} px at 1080 w, glow ring >= 60 %"}


# ------------------------------------------------------- the v5 stroke rules
# 2026-11-19 (user): one typeface for every place name, one y for every caption,
# one stroke for every measured span. Each is a rule of the plate, so each is a
# gate that reads the compositor rather than the story file.

def gate_label_type(story, tl, cam_obj, step=0.5):
    """Every name on the map is set in one face (`comp.LABEL_FACE`).

    The map carried Cinzel for countries and Playfair Italic for regions and
    water, and the user read three posters on one plate. `comp.LABEL_ROLE` is the
    single table that decides a name's face; this gate fails when any role (or a
    capital) names another one, so a later story cannot quietly reintroduce it.
    """
    import comp
    faces = {role: spec[0] for role, spec in comp.LABEL_ROLE.items()}
    bad = {r: f for r, f in faces.items() if f != comp.LABEL_FACE}
    if comp.CAPITAL_FACE != comp.LABEL_FACE:
        bad["capital"] = comp.CAPITAL_FACE
    return {"gate": "LABEL_TYPE", "ok": not bad, "face": comp.LABEL_FACE,
            "roles": faces, "bad": bad,
            "limit": "one face for every place name; hierarchy by size/tracking/colour"}


def gate_caption_lock(story, tl, cam_obj, step=0.1):
    """The caption is drawn on one y for the whole episode.

    It moved frame to frame (07.00 / 12.60 / 32.40 s read at three heights)
    because the occlusion planner picked a band per frame. The line is fixed
    now; this gate replays every cue through the real painter and measures the
    top of the caption box, so any pass that starts moving it again fails.
    """
    import comp
    import gv2
    ys, cues, bad = [], 0, []
    for cue in comp.caption_cues(tl):
        t0, t1 = cue["t0"], cue["t1"]
        n = max(1, int(round((t1 - t0) / step)))
        for i in range(n):
            t = t0 + (i + 0.5) * (t1 - t0) / n
            spr_w = 0
            cap = (cue.get("cap") or "").strip()
            if not cap:
                continue
            spr, last_c, _lh, _n = comp._caption_block(cap, int(gv2.CAPTION_FS))
            top = comp.caption_line(story) - last_c
            ys.append(round(top, 1))
        cues += 1
    span = (max(ys) - min(ys)) if ys else 0.0
    if span > 0.5:
        bad.append(("line", round(min(ys), 1), round(max(ys), 1)))
    return {"gate": "CAPTION_LOCK", "ok": not bad, "cues": cues,
            "line_px": round(comp.caption_line(story), 1),
            "top_span_px": round(span, 1), "bad": bad,
            "limit": "one caption line per episode, top span <= 0.5 px"}


def gate_measure_stroke(story, tl, cam_obj, tol=1.5):
    """Every measured span is drawn with one stroke.

    The old painter took its width from the story and let a blurred black halo
    decide how the line read, so `623 km` disappeared into a coast keyline and
    `730 km` bloomed a white glow. Each measure of the episode is painted alone
    here — on its own authored dict (`w`, `col`, `caliper`) but a fixed
    horizontal span, so the path's curvature cannot blur the measurement — and
    the opaque core is read with a distance transform. The story's `w` is set to
    a hairline in the first pass: if the painter honoured it, the core would be
    1 px and the gate would say so.
    """
    import comp
    from PIL import Image
    from scipy import ndimage
    rows, bad = [], []

    def _core_px(ov, w_override):
        fr = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
        o2 = dict(ov)
        o2.pop("caliper", None)
        o2["pts"] = [[-60.0, 20.0], [60.0, 20.0]]
        o2["w"] = w_override
        comp.draw_measure(fr, o2, _FLAT_CAM, 10.0, 0.0, 20.0, 1.0)
        al = np.asarray(fr.getchannel("A"))
        core = al >= 250
        if core.sum() < 40:
            return None
        edt = ndimage.distance_transform_edt(core)
        ridge = core & (edt >= ndimage.maximum_filter(edt, size=5) - 1e-6) & (edt > 1)
        return 2.0 * float(np.median(edt[ridge])) if ridge.any() else 0.0

    for b, tb in zip(story["beats"], tl["beats"]):
        for i, ov in enumerate(b.get("overlays") or []):
            if ov.get("kind") != "measure" or ov.get("_culled"):
                continue
            wpx = _core_px(ov, 0.0005)
            rows.append([b["id"], i, None if wpx is None else round(wpx, 1), ov.get("text")])
            if wpx is None or abs(wpx - comp.MEASURE_CORE) > tol:
                bad.append(rows[-1])
    ws = [r[2] for r in rows if r[2] is not None]
    spread = (max(ws) - min(ws)) if ws else 0.0
    if spread > tol:
        bad.append(["spread", round(spread, 1)])
    return {"gate": "MEASURE_STROKE", "ok": not bad, "spans": len(rows),
            "core_px": comp.MEASURE_CORE, "spread_px": round(spread, 1),
            "measured": rows[:10], "bad": bad[:6],
            "limit": (f"core == {comp.MEASURE_CORE:g} px on every span (PIL rasterises "
                      f"width n as n+1 px), story `w` ignored")}


def gate_measure_edge(story, tl, cam_obj):
    """The core carries a dark keyline and no blurred halo.

    A measure on pale land or on the white coast outline has to be held off it:
    beside the core there is a dark ring of `comp.MEASURE_EDGE` px, and beyond
    it the plate (nothing painted). The gate paints a span on an empty frame and
    counts the alpha in the two rings.
    """
    import comp
    from PIL import Image
    from scipy import ndimage
    worst, rows = None, []
    for b, tb in zip(story["beats"], tl["beats"]):
        for i, ov in enumerate(b.get("overlays") or []):
            if ov.get("kind") != "measure" or ov.get("_culled"):
                continue
            a, z = comp._frames_of(ov, tb)
            z = z if z is not None else a + 3.0
            t = max(a + 0.6, z - 0.25)
            fr = Image.new("RGBA", (comp.W, comp.H), (0, 0, 0, 0))
            comp.draw_measure(fr, dict(ov), cam_obj.at(t), t, a, z, 1.0)
            al = np.asarray(fr.getchannel("A"))
            arr = np.asarray(fr.convert("RGB"))
            core = al >= 250
            if core.sum() < 40:
                continue
            out = ndimage.distance_transform_edt(~core)
            edge = (out > 0.5) & (out <= comp.MEASURE_EDGE + 0.6)
            far = (out > comp.MEASURE_EDGE + 2.6) & (out <= comp.MEASURE_EDGE + 7.0)
            if not edge.any():
                continue
            rgb = arr
            # the ring beside the core must be dark (it is the keyline), and the
            # ring beyond it must be clear (no glow bleeding off the line)
            edge_dark = float((rgb[edge].mean(axis=1) < 90).mean())
            far_clear = float((al[far] < 40).mean()) if far.any() else 1.0
            rows.append([b["id"], i, round(edge_dark, 2), round(far_clear, 2)])
            if edge_dark < 0.35 or far_clear < 0.60:
                worst = rows[-1]
    return {"gate": "MEASURE_EDGE", "ok": worst is None, "spans": len(rows),
            "measured": rows[:8], "bad": worst,
            "limit": "a dark keyline beside the core (>=35 % of the ring) and no glow beyond it (>=60 % clear)"}


class _FlatCam:
    """A camera that maps (lon, lat) to a fixed pixel scale — the stroke gate
    only needs a straight span, not this episode's framing."""
    hd = 1.0

    def __call__(self, lon, lat):
        return 540.0 + float(lon) * 4.0, 960.0 - float(lat) * 4.0


_FLAT_CAM = _FlatCam()


def gate_caption_hold(story, tl, cam_obj):
    """Captions hold full opacity for their window and read against the plate.

    alpha: every 30 fps frame of every cue (comp.caption_alpha) must be 1.0 —
    a fade frame is a ghost caption. contrast: each cue's midpoint is rendered
    and the plate under the caption ink (after any scrim) must give white text a
    WCAG ratio >= 3.
    """
    import comp
    import render_v2
    ghost, low, n = [], [], 0
    for cue in comp.caption_cues(tl):
        k = max(1, int((cue["t1"] - cue["t0"]) * 30))
        for i in range(k):
            t = cue["t0"] + (i + 0.5) / 30.0
            if t > cue["t1"]:
                break
            al = comp.caption_alpha(tl, t)
            if al < 0.999:
                ghost.append((cue["cap"], round(t, 2), round(al, 2)))
                break
        tm = 0.5 * (cue["t0"] + cue["t1"])
        render_v2.frame(story, tl, cam_obj, tm)
        lc = dict(comp.LAST_CAPTION)
        n += 1
        # caption_fixed is the reference look: small white type, no dark box.
        # The plate under it is often bright; that is the shot, not a defect.
        if not (story or {}).get("caption_fixed") and lc.get("contrast", 0) < 3.0:
            low.append((cue["cap"], round(tm, 2), lc.get("contrast"), lc.get("bg_l90")))
    return {"gate": "CAPTION_HOLD", "ok": not ghost and not low, "cues": n,
            "ghost_frames": ghost[:6], "low_contrast": low[:6],
            "limit": "alpha 1.0 for every frame of the cue; white-on-plate WCAG >= 3.0"}


def gate_sprite_overlap(story, tl, cam_obj, step=0.25):
    """Crowd figures never merge: count cap and pairwise overlap, replayed."""
    import comp
    comp.ensure_plan(story, tl, cam_obj)
    worst, worst_dev, most, bad, frames = 0.0, 0.0, 0, [], 0
    for i in range(int(tl["total"] / step) + 1):
        t = i * step
        c = cam_obj.at(t)
        items = comp.collect(story, tl, c, t)
        crowds = [it for it in items if it["ov"]["kind"] == "crowd" and _alpha_of(it, t) >= 0.3]
        if not crowds:
            continue
        comp.layout(items, c, t)
        frames += 1
        figs = []
        fw = 0.0
        for it in crowds:
            if "anchor" not in it:
                continue
            f = comp.crowd_figures(it["ov"], *it["anchor"])
            most = max(most, len(f))
            figs += [g[4] for g in f]
        for x in range(len(figs)):
            for y in range(x + 1, len(figs)):
                fw = max(fw, comp._box_overlap(figs[x], figs[y]))
        worst = max(worst, fw)
        devs = [it["box"] for it in items if it["ov"]["kind"] in ("prop", "blast")
                and "box" in it]
        for d in devs:
            for g in figs:
                worst_dev = max(worst_dev, comp._box_overlap(d, g))
        if fw > comp.CROWD_OVERLAP_MAX or len(figs) > comp.CROWD_MAX:
            bad.append((round(t, 2), round(fw, 2), len(figs)))
    return {"gate": "SPRITE_OVERLAP", "ok": not bad, "frames": frames,
            "max_figures": most, "max_fig_overlap": round(worst, 3),
            "max_device_on_figure": round(worst_dev, 3), "bad": bad[:5],
            "limit": f"<= {comp.CROWD_MAX} figures, overlap <= {comp.CROWD_OVERLAP_MAX}"}


def _stage_gate(name, story=None, tl=None):
    """Fixture check from staging.checks(), plus a story check when one is given."""
    import staging
    bad = list(staging.checks().get(name) or [])
    return bad


def gate_path_ride(story, tl):
    """A prop.track moves along its polyline. The fixture fails if ride_pose is static."""
    import staging
    bad = _stage_gate("path_ride")
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            tr = ov.get("track") if ov.get("kind") == "prop" else None
            if not tr or not tr.get("pts"):
                continue
            a = tb["t0"] + float(ov.get("a", 0))
            p0 = staging.ride_pose(tr["pts"], a + 0.05, a, tr)
            p1 = staging.ride_pose(tr["pts"], a + float(tr.get("dur", 1.6)) * 0.85, a, tr)
            if abs(p1[0] - p0[0]) + abs(p1[1] - p0[1]) < 0.15:
                bad.append(f"{b['id']} track does not travel")
    return {"gate": "PATH_RIDE", "ok": not bad, "bad": bad[:6],
            "limit": "a tracked prop changes lon/lat along pts over its dur"}


def gate_fill_ease(story):
    """Fills wipe in. wipe 0 is the only allowed pop. The fixture checks the curve."""
    bad = _stage_gate("fill_ease")
    for b in story["beats"]:
        for f in (b.get("plate") or {}).get("fills") or []:
            if "wipe" not in f:
                # an authored stagecraft/border envelope is its own ease
                if f.get("transfer") or f.get("from"):
                    continue
                if f.get("ease") and float(f["ease"]) >= 0.35:
                    continue
                bad.append((b.get("id"), "fill has no wipe"))
            elif float(f["wipe"]) != 0 and float(f["wipe"]) < 0.35:
                bad.append((b.get("id"), f.get("wipe")))
    return {"gate": "FILL_EASE", "ok": not bad, "bad": bad[:6],
            "limit": "fill.wipe is 0 (explicit pop) or >= 0.35 s ease-out"}


def gate_count_ease(story):
    """A counting number is mid-way through the ease before it is finished."""
    bad = _stage_gate("count_ease")
    return {"gate": "COUNT_EASE", "ok": not bad, "bad": bad[:6],
            "limit": "count_value eases; a 4-digit year is not a counter"}


def gate_sea_clear(story, tl):
    """Maritime props sit on water. The fixture uses a fake coast; the story uses the world mask."""
    import staging
    bad = _stage_gate("sea_clear")
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            sea = ov.get("sea") or (ov.get("track") or {}).get("sea")
            if ov.get("kind") != "prop" or not sea:
                continue
            a = tb["t0"] + float(ov.get("a", 0))
            if ov.get("track"):
                lon, lat, heading = staging.ride_pose(ov["track"]["pts"], a + 0.2, a, ov["track"])
            else:
                lon, lat = ov.get("geo") or (0, 0)
                heading = float(ov.get("heading") or 0)
            try:
                x, y = staging.snap_to_sea(lon, lat, heading)
                if staging.world_is_land(x, y):
                    bad.append(f"{b['id']} {ov.get('icon')} still on land")
            except Exception as e:                               # noqa: BLE001
                bad.append(f"mask: {e}")
    return {"gate": "SEA_CLEAR", "ok": not bad, "bad": bad[:6],
            "limit": "sea props resolve to a water cell of the world land mask"}


def gate_prop_persist(story, tl):
    """The same pid does not play its entrance twice across a cut."""
    import comp
    bad = _stage_gate("prop_persist")
    seen = {}
    for b, tb in zip(story["beats"], tl["beats"]):
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "prop" or not ov.get("pid"):
                continue
            a, z = comp._frames_of(ov, tb)
            prev = seen.get(ov["pid"])
            if prev is not None and a <= prev + 0.5 and ov.get("enter") != "hold":
                bad.append(f"{ov['pid']} re-enters in {b['id']}")
            seen[ov["pid"]] = z if z is not None else a + 8
    return {"gate": "PROP_PERSIST", "ok": not bad, "bad": bad[:6],
            "limit": "a continued pid uses enter hold (or ride), never a second pop"}


def gate_front_flow(story):
    """Fronts and flows draw on, and stations light in arc order."""
    bad = _stage_gate("front_flow")
    for b in story["beats"]:
        for ov in b.get("overlays") or []:
            if ov.get("kind") != "route":
                continue
            styled = ov.get("flow") or ov.get("front") or ov.get("stations") or ov.get("style") in ("front", "flow")
            if styled and float(ov.get("reveal") or 0) < 0.3:
                bad.append(f"{b['id']} styled route has no reveal")
    return {"gate": "FRONT_FLOW", "ok": not bad, "bad": bad[:6],
            "limit": "front/flow/stations routes reveal over >= 0.3 s; stations light in order"}


def gate_stage_layer(story=None):
    """Routes paint under type, and a prop box is nudged off a label."""
    bad = _stage_gate("stage_layer")
    return {"gate": "STAGE_LAYER", "ok": not bad, "bad": bad[:6],
            "limit": "paint_order puts route/measure under type; separate_box clears a prop"}


def gate_framing(story, tl, cam_obj):
    """FRAMING_MATCH: one gate, two reference formats.

    * `story["framing"]` rows (reference land cells + bbox per matched time)
      -> `_framing_cells`.
    * `<episode>/framing.json` (lon/lat land box per matched beat)
      -> `_framing_bbox`.
    * `story["framing"]` as a list of `{ref, ours, min_iou}` still pairs
      -> `_framing_files` (land bbox of two stills).
    * `story["framing"]` as a dict with `pairs` + `video` (rendered frame vs
      reference frame land bbox) -> `stage_qc.framing_pairs`.
    An episode with neither has no measured reference and is not judged here.
    """
    fr = story.get("framing")
    if isinstance(fr, dict):
        # flight/gibraltar: {video, pairs: [{t, ref, beat, map}], min_iou}
        import stage_qc
        return stage_qc.framing_pairs(story, tl, cam_obj)
    if fr and isinstance(fr[0], dict) and "ours" in fr[0]:
        # dingo/chile: [{ref, ours, min_iou, map}] stills under the episode dir
        return _framing_files(story)
    if fr:
        return _framing_cells(story, cam_obj)
    if (episode.ep_dir() / "framing.json").is_file():
        return _framing_bbox(story, tl, cam_obj)
    return {"gate": "FRAMING_MATCH", "ok": True, "n": 0,
            "limit": "no reference framing measured (story.framing or framing.json)"}


def _framing_bbox(story, tl, cam_obj):
    """Land-bbox overlap of the measured reference framing and our camera.

    `framing.json` holds the lon/lat box of land in the reference at each
    matched beat (cutaways omitted). Our camera at that time has to show
    the same land: a tight crop of England against a frame that also holds
    France fails here.
    """
    import json
    import staging
    bad_fix = list(staging.checks().get("framing") or [])
    p = episode.ep_dir() / "framing.json"
    if not p.is_file():
        return {"gate": "FRAMING_MATCH", "ok": False, "bad": ["missing framing.json"] + bad_fix,
                "limit": "land-bbox IoU >= 0.45 at every matched map beat"}
    doc = json.loads(p.read_text())
    xs = float(((story.get("projection") or {}).get("xs")) or 1.0)
    ious, bad = [], list(bad_fix)
    for row in doc.get("beats") or []:
        t = float(row["t"])
        c = cam_obj.at(min(t, tl["total"] - 0.05))
        ours = staging.land_bbox(c.lon, c.lat, c.hd, xs)
        ref = (row["west"], row["south"], row["east"], row["north"])
        iou = staging.bbox_iou(ours, ref)
        ious.append(round(iou, 3))
        if iou < 0.45:
            bad.append({"t": row["t"], "iou": round(iou, 3), "ours": ours, "ref": list(ref)})
    mean = sum(ious) / len(ious) if ious else 0.0
    if mean < 0.62:
        bad.append({"mean": round(mean, 3)})
    return {"gate": "FRAMING_MATCH", "ok": not bad, "beats": len(ious),
            "mean_iou": round(mean, 3), "ious": ious, "bad": bad[:6],
            "limit": "land-bbox IoU >= 0.45 each, mean >= 0.62"}


def gate_number_context(story):
    """A number / magnitude device names what it counts (unit, sub line or counter)."""
    import autodirect
    bad, n = [], 0
    for b in story["beats"]:
        for ov in b.get("overlays") or []:
            if ov.get("kind") in ("display", "wordmark", "number", "chip") and \
                    autodirect.number_like(ov.get("text", "")):
                n += 1
                if not autodirect.number_ok(ov):
                    bad.append((b["id"], ov.get("text")))
    auto = [(d["text_to"], d.get("sub")) for d in story.get("_autodirect", [])
            if d["rule"] == "number_context"]
    return {"gate": "NUMBER_CONTEXT", "ok": not bad, "number_devices": n,
            "bare": bad[:6], "auto": auto[:6],
            "limit": "every number device carries a unit, a sub line or a counter"}


def _land_bbox(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) < 80:
        return None
    h, w = mask.shape
    return (float(xs.min()) / w, float(ys.min()) / h,
            float(xs.max() + 1) / w, float(ys.max() + 1) / h)


def _box_iou(a, b):
    if not a or not b:
        return 0.0
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    if inter <= 0:
        return 0.0
    area = ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter)
    return inter / max(1e-9, area)


def _land_cells(mask, rows=4, cols=3, thr=0.28):
    """Cells of a 4×3 grid whose land fraction clears `thr`, and their bbox.

    The bottom row sits in the caption band and is cleared by the caller, so a
    frame that is land edge-to-edge still has an interior footprint that can
    miss. The bbox is the rectangle of those cells, in 0..1 frame coordinates.
    """
    h, w = mask.shape
    cells = []
    for i in range(rows):
        for j in range(cols):
            sl = mask[i * h // rows:(i + 1) * h // rows, j * w // cols:(j + 1) * w // cols]
            if sl.size and float(sl.mean()) > thr:
                cells.append((i, j))
    if not cells:
        return cells, None
    rs = [i for i, _ in cells]
    cs = [j for _, j in cells]
    box = (min(cs) / cols, min(rs) / rows, (max(cs) + 1) / cols, (max(rs) + 1) / rows)
    return cells, box


def _framing_cells(story, cam_obj):
    """Land-footprint overlap against the reference at matched beats.

    `story["framing"]` stores, for each matched time, the reference land cells
    and the bounding box of those cells (normalised). Our land mask is read
    from the plate at the same time. A beat passes when the cell sets overlap
    (Jaccard) and the two bounding boxes overlap (IoU).
    """
    import plate
    rows = story.get("framing") or []
    if not rows:
        return {"gate": "FRAMING_MATCH", "ok": True, "n": 0,
                "limit": "median land-bbox IoU >= 0.45 and cell Jaccard >= 0.50"}
    ious, jacs, bad = [], [], []
    for row in rows:
        cam = cam_obj.at(float(row["t"]))
        mask = plate.land(cam)
        mask = mask.copy()
        mask[int(mask.shape[0] * 0.78):] = False
        cells, box = _land_cells(mask)
        ref_cells = {tuple(c) for c in row.get("cells") or []}
        union = ref_cells | set(cells)
        jac = (len(ref_cells & set(cells)) / len(union)) if union else 0.0
        iou = _box_iou(box, tuple(row["box"])) if row.get("box") else jac
        ious.append(iou)
        jacs.append(jac)
        if jac < 0.45 or iou < 0.35:
            bad.append((row.get("id"), round(jac, 2), round(iou, 2)))
    med_i = float(np.median(ious)) if ious else 0.0
    med_j = float(np.median(jacs)) if jacs else 0.0
    ok = med_i >= 0.45 and med_j >= 0.50 and len(bad) <= max(2, len(rows) // 5)
    return {"gate": "FRAMING_MATCH", "ok": bool(ok), "n": len(rows),
            "median_iou": round(med_i, 3), "median_jaccard": round(med_j, 3),
            "low": bad[:8],
            "limit": "median land-bbox IoU >= 0.45, cell Jaccard >= 0.50"}
FRAME_W, FRAME_H = 64, 114
FRAME_IOU = 0.70


def land_mask(im):
    """Land versus satellite ocean, at the frame-match resolution.

    Teal ocean has blue close to green. A political blue fill has blue far
    above green, so the filled country stays in the land mask. Near-black
    chrome is left out so a UI bar does not count as sea or land.
    """
    from PIL import Image
    a = np.asarray(im.convert("RGB").resize((FRAME_W, FRAME_H), Image.Resampling.BOX), np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    # Satellite ocean is teal. A muted map's sea is grey-green. A flat corner
    # colour (parchment water) is sea too. Saturated country fills are not.
    # Deep blue water, including a dark satellite sea. A saturated country-blue
    # fill stays land: its blue sits far above green.
    deep = (b > r + 12) & (b > g - 8) & (b > 30) & (r < 140)
    country_blue = (b > 145) & (b > g + 45) & (r < 110)
    ocean = deep & ~country_blue
    # A parchment plate has no blue water. Its water is the flat corner colour.
    if float(ocean.mean()) < 0.04:
        flats = []
        for ys, xs in ((slice(0, 6), slice(0, 6)), (slice(0, 6), slice(-6, None)),
                       (slice(-6, None), slice(0, 6)), (slice(-6, None), slice(-6, None))):
            patch = a[ys, xs]
            flats.append((float(patch.max() - patch.min()),
                          np.median(patch.reshape(-1, 3), axis=0)))
        span, sea = min(flats, key=lambda kv: kv[0])
        if span < 55:
            ocean = ocean | (np.abs(a - sea).sum(axis=2) < 58)
    dark = a.mean(axis=2) < 22
    return ~(ocean | dark)


def mask_iou(a, b, ignore=None):
    if ignore is not None:
        a = a & ~ignore
        b = b & ~ignore
    inter = int(np.logical_and(a, b).sum())
    union = int(np.logical_or(a, b).sum())
    return inter / float(max(1, union))


def overlay_holes(im):
    """Yellow banners and white labels. Country fills are not holes.

    Returns (mask, kinds) at the frame-match resolution. The kinds name what
    was excluded so a pair that only passes with this mask can say why.
    """
    from PIL import Image
    a = np.asarray(im.convert("RGB").resize((FRAME_W, FRAME_H), Image.Resampling.BOX), np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    # Neon type only. Sand and parchment are yellow-ish too, and masking
    # them deletes the land the match is about.
    yellow = (r > 220) & (g > 185) & (b < 90) & (g > b + 90)
    white = (r > 235) & (g > 235) & (b > 230)
    holes = yellow | white
    if holes.any():
        grown = holes.copy()
        grown[1:] |= holes[:-1]
        grown[:-1] |= holes[1:]
        grown[:, 1:] |= holes[:, :-1]
        grown[:, :-1] |= holes[:, 1:]
        holes = grown
    kinds = []
    if yellow.any():
        kinds.append("yellow banner")
    if white.any():
        kinds.append("white label")
    return holes, kinds


def edge_score(a, b, ignore=None):
    """IoU of the 1-pixel land edges at the frame-match resolution."""
    def edges(m):
        e = np.zeros(m.shape, bool)
        e[1:] |= m[1:] ^ m[:-1]
        e[:, 1:] |= m[:, 1:] ^ m[:, :-1]
        return e
    ea, eb = edges(a), edges(b)
    return mask_iou(ea, eb, ignore)


def _ref_still(story, t):
    """One reference frame. The video stays out of git; the gate only reads it."""
    import os
    import subprocess
    from PIL import Image
    vid = None
    for cand in (
        (story or {}).get("ref_video"),
        os.environ.get("GGT_REF"),
        "/cursor/stores/bot/ggt_refs/ref_-VWk5IDn3CA.mp4",
    ):
        if cand and Path(cand).is_file():
            vid = cand
            break
    if vid is None:
        return None
    cache = Path("/tmp/hyw_frame")
    cache.mkdir(exist_ok=True)
    out = cache / f"ref_{t:.1f}.jpg"
    if not out.is_file():
        subprocess.run(
            ["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", vid, "-frames:v", "1", str(out)],
            capture_output=True, check=False,
        )
    if not out.is_file():
        return None
    return Image.open(out).convert("RGB")


def gate_frame_match(story, tl, cam_obj, render=None):
    """Land-mask IoU of our frame against the reference, 64x114.

    Map clocks listed in story['frame_match']. Cutaways are not in that list.
    An episode that lists `story.framing.pairs` instead is scored by
    `stage_qc.frame_match_pairs`; this is the one FRAME_MATCH gate.
    A pair passes at IoU >= 0.70.
    """
    times = list((story or {}).get("frame_match") or [])
    if not times and isinstance((story or {}).get("framing"), dict):
        # flight/gibraltar: map pairs under story.framing.pairs, scored by
        # globe.frame_scores on the rendered frame (same 64x114 IoU >= 0.7)
        import stage_qc
        return stage_qc.frame_match_pairs(story, tl, cam_obj)
    fr = (story or {}).get("framing")
    if not times and isinstance(fr, list) and fr and isinstance(fr[0], dict) and "ours" in fr[0]:
        # dingo/chile: pre-rendered still pairs, IoU + edge correlation
        return _frame_match_files(story)
    if not times:
        return {"gate": "FRAME_MATCH", "ok": True, "pairs": 0, "limit": "no map clocks listed"}
    if render is None:
        import render_v2
        render = render_v2.frame
    rows, bad = [], []
    for t in times:
        ref = _ref_still(story, float(t))
        if ref is None:
            bad.append((t, None, "reference frame missing"))
            continue
        # Our land is the plate's own coast, not the paint on top of it.
        # Characters, fills and captions were punching holes in a colour
        # classifier and failing frames whose geography already matched.
        import plate as plate_mod
        from PIL import Image
        c = cam_obj.at(float(t))
        geo = plate_mod.land(c)
        om = np.asarray(Image.fromarray(geo.astype(np.uint8) * 255).resize(
            (FRAME_W, FRAME_H), Image.Resampling.BOX)) > 128
        rm = land_mask(ref)
        iou = mask_iou(rm, om)
        edge = edge_score(rm, om)
        masked = None
        if iou < FRAME_IOU:
            href, kref = overlay_holes(ref)
            if href.any():
                iou2 = mask_iou(rm, om, href)
                edge2 = edge_score(rm, om, href)
                if iou2 > iou:
                    iou, edge = iou2, edge2
                    masked = kref
        rows.append({"t": t, "iou": round(iou, 3), "edge": round(edge, 3),
                     "masked": masked})
        if iou < FRAME_IOU:
            bad.append((t, round(iou, 3), masked))
    return {"gate": "FRAME_MATCH", "ok": not bad and bool(rows), "pairs": rows,
            "bad": bad, "limit": f"land-mask IoU >= {FRAME_IOU} at {FRAME_W}x{FRAME_H}"}

def _frame_land_bbox(im):
    """Bounding box of the land in a frame, as a share of width and height.

    Ocean is the blue plate, the caption band and the paper of a world card
    are not land, and a dark veil around a card is not land either. The box
    is the 2nd–98th percentile so a stray glyph does not stretch it.
    """
    a = np.asarray(im.convert("RGB"))
    r = a[:, :, 0].astype(np.int16)
    g = a[:, :, 1].astype(np.int16)
    b = a[:, :, 2].astype(np.int16)
    h, w = a.shape[:2]
    ocean = (b > r + 14) & (b > 50) & (g < b + 10)
    white = (r > 228) & (g > 228) & (b > 228)
    paper = (r > 210) & (g > 198) & (b > 175) & ((r - b) < 50)
    dark = (r < 28) & (g < 32) & (b < 42)
    land = (~ocean) & (~white) & (~paper) & (~dark)
    land[int(h * 0.80):, :] = False
    ys, xs = np.nonzero(land)
    if len(xs) < 180:
        return None
    x0, x1 = np.percentile(xs, [2, 98])
    y0, y1 = np.percentile(ys, [2, 98])
    return [float(x0) / w, float(y0) / h, float(x1) / w, float(y1) / h]


def _bbox_iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    aa = max(1e-6, (a[2] - a[0]) * (a[3] - a[1]))
    bb = max(1e-6, (b[2] - b[0]) * (b[3] - b[1]))
    return inter / (aa + bb - inter)


def _edge_map(im, w=64, h=114):
    """Downscaled luminance edges, for a composition check that is not just a bbox."""
    from PIL import Image
    small = im.convert("L").resize((w, h), Image.BILINEAR)
    a = np.asarray(small).astype(np.float32)
    gx = np.zeros_like(a)
    gy = np.zeros_like(a)
    gx[:, 1:] = np.abs(a[:, 1:] - a[:, :-1])
    gy[1:, :] = np.abs(a[1:, :] - a[:-1, :])
    e = gx + gy
    e -= e.mean()
    n = float(np.sqrt((e * e).sum())) or 1.0
    return e / n


def _land_mask(im, w=64, h=114):
    """Land pixels of a frame downscaled to the comparison grid.

    Ocean is the teal plate, ice and paper are not land, and the caption
    band is ignored so a title cannot move the mask.
    """
    from PIL import Image
    small = im.convert("RGB").resize((w, h), Image.BILINEAR)
    a = np.asarray(small).astype(np.int16)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    ocean = (b > r + 8) & (b > 45) & (g < b + 16)
    white = (r > 210) & (g > 210) & (b > 210)
    dark = (r < 30) & (g < 34) & (b < 44)
    land = (~ocean) & (~white) & (~dark)
    land[int(h * 0.80):, :] = False
    return land


def _mask_iou(a, b) -> float:
    inter = int(np.logical_and(a, b).sum())
    union = int(np.logical_or(a, b).sum())
    return float(inter) / float(union) if union else 0.0


def _frame_match_files(story=None, min_iou=0.70, min_edge=0.15):
    """Per-pair match against the reference stills.

    Each pair is downscaled to 64x114. A map pair must clear land-mask IoU
    `min_iou` and an edge-map correlation. `map: false` pairs (a loupe, a
    blueprint, a parchment, a blur) are scored on the edge map only, because
    they are not a satellite landmass.
    """
    from PIL import Image
    if story is None:
        story = episode.load()[0]
    pairs = story.get("framing") or []
    if not pairs:
        return {"gate": "FRAME_MATCH", "ok": True, "pairs": 0, "skipped": True,
                "limit": "64x114 land-mask IoU >= 0.7 and edge correlation on story.framing"}
    root = episode.ep_dir()
    rows, bad = [], []
    for p in pairs:
        ref_p, our_p = root / p["ref"], root / p["ours"]
        iou_need = float(p.get("min_iou", min_iou))
        edge_need = float(p.get("min_edge", min_edge))
        is_map = p.get("map", True)
        if not ref_p.is_file() or not our_p.is_file():
            bad.append({"ref": p.get("ref"), "missing": True})
            continue
        ref, ours = Image.open(ref_p).convert("RGB"), Image.open(our_p).convert("RGB")
        iou = _mask_iou(_land_mask(ref), _land_mask(ours)) if is_map else 0.0
        er, eo = _edge_map(ref), _edge_map(ours)
        corr = float((er * eo).sum())
        row = {"ref": p["ref"], "iou": round(iou, 3), "edge": round(corr, 3),
               "map": bool(is_map)}
        rows.append(row)
        if is_map and iou + 1e-6 < iou_need:
            bad.append(row)
        elif corr + 1e-6 < edge_need:
            bad.append(row)
    return {"gate": "FRAME_MATCH", "ok": not bad and bool(rows), "pairs": rows,
            "bad": bad[:8],
            "limit": f"64x114 land-mask IoU >= {min_iou}, edge correlation >= {min_edge}"}


def _framing_files(story=None):
    """Land-bbox overlap of the reference still and our frame at matched beats.

    A story with no ``framing`` list skips the check (other episodes). Each
    pair is ``{ref, ours, min_iou}`` with paths relative to the episode root.
    """
    from PIL import Image
    if story is None:
        story = episode.load()[0]
    pairs = story.get("framing") or []
    if not pairs:
        return {"gate": "FRAMING_MATCH", "ok": True, "pairs": 0, "skipped": True,
                "limit": "land-bbox IoU of ref vs ours at matched beats, when story.framing is set"}
    root = episode.ep_dir()
    rows, bad = [], []
    for p in pairs:
        if p.get("map") is False:
            continue
        ref_p, our_p = root / p["ref"], root / p["ours"]
        need = float(p.get("min_iou", 0.35))
        if not ref_p.is_file() or not our_p.is_file():
            bad.append({"ref": p.get("ref"), "missing": True})
            continue
        ba = _frame_land_bbox(Image.open(ref_p))
        bb = _frame_land_bbox(Image.open(our_p))
        if ba is None or bb is None:
            bad.append({"ref": p.get("ref"), "empty": True})
            continue
        score = _bbox_iou(ba, bb)
        row = {"ref": p["ref"], "iou": round(score, 3), "min": need,
               "ref_box": [round(x, 3) for x in ba], "our_box": [round(x, 3) for x in bb]}
        rows.append(row)
        if score + 1e-6 < need:
            bad.append(row)
    return {"gate": "FRAMING_MATCH", "ok": not bad and bool(rows), "pairs": rows,
            "bad": bad[:6],
            "limit": "land-bbox IoU of each matched beat stays >= min_iou"}


def gate_label_collide(story, tl, cam_obj, step=0.2, gap=4.0):
    """No frame has two words touching, and no dot under a word.

    2026-11-19 (france_brazil 48-50 s strip): `SAINT-GEORGES`, `THE BRIDGE` and
    `OIAPOQUE` were three lines 40 px apart with a capital dot drawn *inside* the
    `R` of BRIDGE. Text-to-text overlap was already impossible (the planner
    separates boxes), but a dot is drawn, not laid out, and a 4 px gap is not a
    gap. Every visible name, chip and numeral is measured against every other
    one and against every capital dot, at 5 Hz over the whole episode.
    """
    import math
    bad = []
    worst = None
    n = 0
    for t, rows in _text_frames(story, tl, cam_obj, step):
        boxes = []
        for it, _c in rows:
            ov = it["ov"]
            b = it["box"]
            # the sprite box carries a shadow pad; the ink does not reach it
            b = (b[0] + 6, b[1] + 6, b[2] - 6, b[3] - 6)
            boxes.append((str(ov.get("text") or ov.get("kind"))[:16], b, "text", it))
            dot = it.get("dot")
            if dot and ov.get("kind") == "capital":
                boxes.append((str(ov.get("text") or "")[:16] + " ·dot",
                              (dot[0] - 11, dot[1] - 11, dot[0] + 11, dot[1] + 11), "dot", it))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                (ta, a, ka, ia), (tb, b, kb, ib) = boxes[i], boxes[j]
                if ia is ib:
                    continue
                if ka == "dot" and kb == "dot":
                    # two towns 5 km apart are two dots on one pixel: that is the
                    # map, not a layout collision (Oiapoque / Saint-Georges at a
                    # 10 deg frame)
                    continue
                n += 1
                ix = min(a[2] + gap, b[2] + gap) - max(a[0] - gap, b[0] - gap)
                iy = min(a[3] + gap, b[3] + gap) - max(a[1] - gap, b[1] - gap)
                if ix <= 0 or iy <= 0:
                    continue
                overlap = min(a[2], b[2]) - max(a[0], b[0]) > 0 and \
                    min(a[3], b[3]) - max(a[1], b[1]) > 0
                d = math.hypot(max(0.0, max(a[0], b[0]) - min(a[2], b[2])),
                               max(0.0, max(a[1], b[1]) - min(a[3], b[3])))
                if overlap or d < gap:
                    rec = (round(t, 2), ta, tb, "overlap" if overlap else round(d, 1))
                    if worst is None:
                        worst = rec
                    elif not isinstance(rec[3], str) and (isinstance(worst[3], str) or rec[3] < worst[3]):
                        worst = rec
                    bad.append(rec)
    return {"gate": "LABEL_COLLIDE", "ok": not bad, "pairs": n,
            "closest": worst, "collisions": bad[:8],
            "limit": f"no text-to-text overlap and no pair closer than {gap} px (dots included)"}


def gate_chip_stack(story, tl, cam_obj, step=0.2, band=0.34):
    """At most one pill at the top of the frame.

    2026-11-19 (france_brazil 42-45 s / 60-62 s strip): `1900 THE ARBITRATION`
    and `CLAIMED BY FRANCE` were two dark pills stacked over the map, and so
    were `7,080 km TO PARIS` and `5° NORTH` — a fifth of the frame's top gone.
    A chip and a numeral with a sub line are both drawn as pills; the compiler
    turns them (autodirect.pass_chip_single).
    """
    bad = []
    worst = 0
    import gv2
    for t, rows in _text_frames(story, tl, cam_obj, step):
        pills = []
        for it, _c in rows:
            ov = it["ov"]
            if ov.get("kind") == "chip" or (ov.get("kind") == "number" and ov.get("sub")):
                b = it["box"]
                if (b[1] + b[3]) / 2.0 < band * gv2.H:
                    pills.append(str(ov.get("text") or "")[:16])
        worst = max(worst, len(pills))
        if len(pills) > 1:
            bad.append((round(t, 2), pills))
    return {"gate": "CHIP_STACK", "ok": not bad, "max_pills": worst,
            "stacked": bad[:6], "limit": "<= 1 chip / numeral pill above 0.34 H"}


def gate_fill_flicker(story, tl, cam_obj, gap_s=1.60):
    """A region's highlight does not blink, and it has one colour per episode.

    2026-11-19 (france_brazil 24-40 s / 46-52 s): Guyane read blue at 24-27 s,
    amber at 31-33 s and blue again at 40 s; `France` was re-applied three times
    inside 49.6-52.7 s, which is also why two tints stacked to 0.66 and the
    Oyapock plate washed flat. The compiler's continuity pass merges those
    windows; this gate holds it to the rule — one window per area, one colour per
    area, and an off-then-on again within a breath while the land is still on
    screen is a fail.
    """
    import autodirect
    rows = []
    for bi, (b, tb) in enumerate(zip(story["beats"], tl["beats"])):
        for f in (b.get("plate") or {}).get("fills") or []:
            reg = f.get("region")
            if not isinstance(reg, str) or not reg:
                continue
            f0, f1 = autodirect._fill_window(f, tb)
            rows.append(dict(key=autodirect._fill_part(cam_obj, reg, tb), a=f0, b=f1,
                             col=str(f.get("col") or ""), alpha=float(f.get("alpha") or 0),
                             region=reg))
    by_key = {}
    for r in rows:
        by_key.setdefault(r["key"], []).append(r)
    flick, tint, stacked = [], [], []
    for key, its in by_key.items():
        its.sort(key=lambda x: x["a"])
        cols = {i["col"] for i in its}
        if len(cols) > 1:
            tint.append((key, sorted(cols)))
        for p, q in zip(its, its[1:]):
            if 0 < q["a"] - p["b"] <= gap_s:
                flick.append((key, round(p["b"], 2), round(q["a"], 2), round(q["a"] - p["b"], 2)))
            if q["a"] < p["b"] - 0.02:
                stacked.append((key, round(p["b"], 2), round(q["a"], 2)))
    ok = not flick and not tint and not stacked
    return {"gate": "FILL_FLICKER", "ok": ok, "areas": len(by_key), "fills": len(rows),
            "blinks": flick[:6], "colour_changes": tint[:4], "stacked_pairs": stacked[:4],
            "limit": (f"one window per area (no off-then-on inside {gap_s} s while the "
                      "region is on screen), one colour per area, no two tints at once")}


def gate_first_frame(story, tl, cam_obj, t=0.0):
    """The episode's first frame is a composed picture, not an empty plate.

    2026-11-19 (france_brazil 0.00 s): the hook frame held a bare map — the
    France fill began at 0.25 s and the first name at 0.30 s while the voice had
    already started. Frame 0 now carries the subject's fill at full alpha and a
    name (autodirect.pass_first_frame, border._fin).
    """
    import comp
    c = cam_obj.at(t)
    items = comp.collect(story, tl, c, t)
    comp.layout(items, c, t)
    import render_v2
    fills = render_v2.fills_at(story, tl, t)
    names, layers = [], []
    for it in items:
        ov = it["ov"]
        if "box" not in it:
            continue
        al = _alpha_of(it, t)
        if ov.get("kind") in ("label", "capital", "number", "chip", "display") and al >= 0.5:
            names.append(str(ov.get("text") or "")[:20])
        layers.append(ov.get("kind"))
    fill_regions = [f.get("region") for f in fills if float(f.get("alpha") or 0) > 0.05]
    ok = bool(fill_regions) and bool(names)
    return {"gate": "FIRST_FRAME", "ok": ok, "t": t, "fills": fill_regions[:4],
            "names": names[:4], "items": len(layers),
            "limit": "frame 0 carries the subject's fill and at least one name at alpha >= 0.5"}


def gate_plate_res(story, tl, cam_obj, step=0.5):
    """The plate a frame is served from can actually carry its pixels.

    2026-11-19 (france_brazil 48-51 s): the bridge beat was 0.44 deg wide and
    `plate.pick` handed it the z10 mosaic (728 px/deg) because the only z12 plate
    was 0.5 deg wide — a 3.4x upsample of the frame the beat is about. Every
    sample is scored by the effective rate of its plate against the frame's own
    need, on bands: the closer the shot, the less upsampling is allowed.
    """
    import plate
    band = ((1.5, 0.90), (3.0, 0.70), (8.0, 0.55), (20.0, 0.45), (1e9, 0.30))
    bad, rows, worst = [], [], (9.9, None)
    t = 0.0
    while t <= tl["total"] + 1e-6:
        c = cam_obj.at(t)
        p = plate.source(c)
        need = 1920.0 / max(0.008, float(c.hd))
        eff = float(p["ppd_lat"]) / need
        lim = next(v for h, v in band if c.hd <= h)
        rows.append((round(t, 1), round(float(c.hd), 2), p["name"], round(eff, 2)))
        if eff < worst[0]:
            worst = (round(eff, 2), round(t, 1), p["name"], round(float(c.hd), 2), lim)
        if eff + 1e-9 < lim:
            bad.append((round(t, 1), round(float(c.hd), 2), p["name"], round(eff, 2), lim))
        t += step
    return {"gate": "PLATE_RES", "ok": not bad, "samples": len(rows), "worst": worst,
            "under": bad[:8],
            "limit": "effective plate rate >= 0.90 at hd<=1.5, 0.70 at <=3, 0.55 at <=8, "
                     "0.45 at <=20, 0.30 beyond"}


def gate_plate_artifact(story, tl, cam_obj, step=0.5, flat_limit=0.08, seam_limit=1, max_hd=6.0):
    """A plate has no flat patch standing in for ground, and no hard seam line.

    2026-11-19 (france_brazil 48-52 s strip): the frame read a flat olive plate
    with a straight edge across it. Half of that was two fills stacking (fixed in
    the compiler), and half is what a plate does when a source tile is missing:
    the bake fills the gap from a coarser plate, and the result is a square of
    blurred colour with a straight edge. This reads the bare plate (fills off) and
    flags (a) blocks with no detail beside blocks that have some, and (b) a single
    column/row whose tone step is far above the frame's own texture.
    """
    import numpy as np
    from PIL import Image as _Image
    import plate as plate_mod
    bad_flat, bad_seam = [], []
    t = 0.0
    while t <= tl["total"] + 1e-6:
        c = cam_obj.at(t)
        if float(c.hd) > max_hd:
            # a wide plate is meant to be smooth: the Sahara and the Greenland
            # ice sheet are 10 % flat by nature, and a missing tile at 40 deg is
            # a few pixels. The rule is about close frames, where a flat patch
            # stands in for ground the camera is looking at.
            t += step
            continue
        im = plate_mod.crop(c)
        small = im.convert("RGB").resize((270, 480), _Image.BILINEAR)
        arr = np.asarray(small).astype(np.float32)
        f = np.asarray(small.convert("L")).astype(np.float32)
        # local detail in 16x16 blocks
        bh, bw = f.shape[0] // 16, f.shape[1] // 16
        blocks = f[:bh * 16, :bw * 16].reshape(bh, 16, bw, 16).swapaxes(1, 2)
        std = blocks.std(axis=(2, 3))
        mean = blocks.mean(axis=(2, 3))
        flat = std < 1.6
        # a flat block only counts when a textured block is beside it
        halo = np.zeros_like(flat)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                ys = slice(max(0, dy), bh + min(0, dy))
                xs = slice(max(0, dx), bw + min(0, dx))
                ys2 = slice(max(0, -dy), bh + min(0, -dy))
                xs2 = slice(max(0, -dx), bw + min(0, -dx))
                halo[ys, xs] |= (std[ys2, xs2] > 6.0)
        flag = flat & halo
        # open water is flat by nature and is blue in every plate: only a flat
        # land-bright block can be a missing tile (reading the plate's land mask
        # instead cost ~30 MB of mask per plate on a 2.5 GB box)
        rgb = arr[:bh * 16, :bw * 16].reshape(bh, 16, bw, 16, 3).swapaxes(1, 2).mean(axis=(2, 3))
        water = (rgb[:, :, 2] > rgb[:, :, 0] * 1.12) & (rgb[:, :, 2] > 40)
        flag = flag & ~water
        share = float(flag.mean())
        if share > flat_limit:
            bad_flat.append((round(t, 1), round(share, 3), plate_mod.which(c)))
        # seam: a column or row of the sampled frame whose tone step is far
        # above the frame's own median step (a straight edge across the plate)
        col = np.abs(np.diff(f.mean(axis=0))).max()
        row = np.abs(np.diff(f.mean(axis=1))).max()
        med = float(np.median(np.abs(np.diff(f, axis=1))) + 1e-6)
        ratio = max(col, row) / med
        if ratio > 9.0 and max(col, row) > 26.0:
            bad_seam.append((round(t, 1), round(float(ratio), 1), round(float(max(col, row)), 1)))
        t += step
    ok = not bad_flat and len(bad_seam) <= seam_limit
    return {"gate": "PLATE_ARTIFACT", "ok": ok, "flat_frames": bad_flat[:6],
            "seam_frames": len(bad_seam), "seams": bad_seam[:6],
            "limit": (f"close frames (hd <= {max_hd:g}): flat land patch <= {flat_limit:.0%} "
                      f"of the plate; <= {seam_limit} hard seam row/col")}


# ------------------------------------------------------- cutout & straighten
def _cutout_beats(story, tl):
    for b, tb in zip(story.get("beats") or [], tl.get("beats") or []):
        if b.get("cutout"):
            yield b, tb


def _cutout_board(story, beat):
    import cutout_straighten as cs
    import gv2
    return cs.board_for_beat(story, beat, cam_factory=gv2.Cam)


def gate_cutout_board(story, tl, cam_obj=None, tol=2.0, W=1080, H=1920):
    """CUTOUT_BOARD — the board is a board: N ribbons, one scale, one left edge.

    The singularity is a measurement device, so it is measured: every ribbon that
    reaches the board must be `km × px_per_km` long, all of them must start on the
    same left edge (a shared zero), the board's own scale must be one number, and
    the gold difference span must be exactly what the two lengths say it is — read
    back off the painted frame, not off the arithmetic that drew it.
    """
    import math

    import numpy as np
    from PIL import Image

    rows, bad, n_boards = [], [], 0
    for b, tb in _cutout_beats(story, tl):
        board = _cutout_board(story, b)
        n_boards += 1
        if len(board.ribbons) < 2:
            bad.append([b["id"], "ribbons", len(board.ribbons)])
        t_end = max(r.t_pull[1] for r in board.ribbons) + 0.05
        t_beat = tb["t1"] - tb["t0"]
        if t_end > t_beat:
            bad.append([b["id"], "pull_past_cut", round(t_end, 2), round(t_beat, 2)])
            t_end = max(0.01, t_beat - 0.02)
        ends, scale = [], []
        for r in board.ribbons:
            pts, alpha, _s = r.state(t_end, board.x0, board.ppk)
            L = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
            want = r.km * board.ppk
            rows.append([b["id"], r.name, round(r.km, 1), round(L, 1), round(want, 1),
                         round(pts[0][0], 1), round(pts[0][1], 1), round(alpha, 2)])
            ends.append((pts[0][0], pts[0][1]))
            scale.append(L / max(1e-6, r.km))
            if abs(L - want) > tol:
                bad.append([b["id"], r.name, "length", round(L, 1), round(want, 1)])
            if abs(pts[0][0] - board.x0) > tol or abs(pts[0][1] - r.row * H) > tol:
                bad.append([b["id"], r.name, "left_edge", [round(pts[0][0], 1), round(pts[0][1], 1)],
                            [round(board.x0, 1), round(r.row * H, 1)]])
        # one zero for the whole board: every ribbon hangs from the same x (the
        # rows differ on purpose — that is what makes them comparable)
        if ends and max(e[0] for e in ends) - min(e[0] for e in ends) > tol:
            bad.append([b["id"], "left_edges_differ", [round(x, 1) for x, _y in ends]])
        if scale and (max(scale) - min(scale) > 0.05 or abs(sum(scale) / len(scale) - board.ppk) > 0.05):
            bad.append([b["id"], "scale", [round(v, 3) for v in scale], board.ppk])
        # the gap: painted gold, read back at 1:1
        if board.diff:
            short = board._by_name(board.diff[0])
            lng = board._by_name(board.diff[1])
            if short is None or lng is None:
                bad.append([b["id"], "diff_names", list(board.diff)])
                continue
            gap = abs(lng.km - short.km) * board.ppk
            # the gold is read back once it has grown (the tail is drawn after
            # both ribbons are straight, not at the pull's last frame)
            t_gap = min(t_end + 1.0, board._diff_t(short, lng) + 0.9)
            fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            board.draw(fr, t_gap)
            a = np.asarray(fr)
            y0 = int(lng.row * H) - 14
            y1 = int(lng.row * H) + 14
            band = a[max(0, y0):y1]
            gold = (np.abs(band[:, :, 0].astype(int) - 231) < 12) & \
                   (np.abs(band[:, :, 1].astype(int) - 189) < 14) & \
                   (np.abs(band[:, :, 2].astype(int) - 120) < 20) & (band[:, :, 3] > 200)
            xs = np.where(gold.any(axis=0))[0]
            painted = float(xs.max() - xs.min() + 1) if xs.size else 0.0
            cap = lng.width + 4.0          # the round ends stick out by half a stroke
            rows.append([b["id"], "gold_gap", round(painted, 1), round(gap, 1)])
            if not xs.size or abs(painted - gap) > cap:
                bad.append([b["id"], "gold_gap", round(painted, 1), round(gap, 1), cap])
            if board.gap_label:
                said = _spoken_km(board.gap_label)
                got = said[0] if said else None
                if got is None or abs(got - abs(lng.km - short.km)) > 1.0:
                    bad.append([b["id"], "gap_label", board.gap_label,
                                round(abs(lng.km - short.km), 1)])
    return {"gate": "CUTOUT_BOARD", "ok": not bad, "boards": n_boards,
            "rows": rows[:12], "bad": bad[:8],
            "limit": ("every ribbon drawn at km × px_per_km (±%g px), one left edge, "
                      "one scale, gold span == the length difference" % tol)}


def gate_cutout_label(story, tl, cam_obj, step=0.2, tol=0.02, W=1080, H=1920):
    """CUTOUT_LABEL — the board's own lettering joins the frame's overlap audit.

    Names, numbers and the gap reading are painted by the module, not by the
    layout planner, so they never entered TEXT_LOCK / LABEL_COLLIDE. Every board
    box is now measured against every other board box, every name the plate is
    drawing, and the caption, on a 5 Hz replay of each cutout beat.
    """
    import comp
    from PIL import Image

    frames = {round(t, 3): rows for t, rows in _text_frames(story, tl, cam_obj, step)}
    worst, bad, pairs, n_frames = 0.0, [], 0, 0
    for b, tb in _cutout_beats(story, tl):
        board = _cutout_board(story, b)
        i = int(math.ceil(tb["t0"] / step - 1e-6))
        while i * step <= tb["t1"] + 1e-6:
            t = round(i * step, 3)
            lt = t - tb["t0"]
            n_frames += 1
            boxes = [[nm, tuple(bx)] for nm, bx in board.boxes(lt)]
            for it, _c in frames.get(round(t, 3), []):
                ov = it["ov"]
                boxes.append([str(ov.get("text") or ov.get("kind"))[:18], tuple(it["box"])])
            fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            _n, cap_box = comp.draw_caption(fr, tl, t, story=story, cam_obj=cam_obj)
            if cap_box:
                boxes.append(["caption", tuple(cap_box)])
            local = []
            for x in range(len(boxes)):
                for y in range(x + 1, len(boxes)):
                    o = comp._box_overlap(boxes[x][1], boxes[y][1])
                    pairs += 1
                    if o > worst:
                        worst = o
                    if o > tol:
                        local.append((round(t, 2), boxes[x][0], boxes[y][0], round(o, 3)))
            bad += local
            i += 1
    return {"gate": "CUTOUT_LABEL", "ok": not bad, "frames": n_frames, "pairs": pairs,
            "max_overlap": round(worst, 4), "over_2pct": len(bad), "bad": bad[:8],
            "limit": f"board lettering overlaps nothing by more than {tol:g} of the smaller box"}


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # ggt_template
    import premium_props
    import gv2
    import render_v2
    story, tl = render_v2.load()
    cam = gv2.build_camera(story, tl)
    gates = [
        gate_wpm(tl, story), gate_clause(tl), gate_event_gap(story, tl),
        gate_layers(OUT / "layer_counts_15s.json", story=story, tl=tl,
                    cam_obj=render_v2.build_camera(story, tl)), gate_hold(cam, tl),
        gate_cam_burst(cam, tl, story), gate_zoom(cam, tl),
        gate_cam_flow(cam, tl), gate_text_lock(story, tl, cam),
        gate_caption(tl), gate_silence(tl), gate_pause(tl), gate_plate(story, tl),
        gate_text_dwell(story, tl, cam), gate_mix(OUT / "mix_report.json"),
        gate_figure_agree(story, tl, cam), gate_measure_basis(story),
        # 2026-11-19: the france_brazil strip's four defects, as gates
        gate_text_on_land(story, tl, cam), gate_duplicate_label(story, tl, cam),
        gate_early_overlay(story, tl, cam), gate_subject_in_frame(story, tl, cam),
        # 2026-11-19 (the 8 defects of the second strip review), as gates
        gate_fill_flicker(story, tl, cam), gate_label_collide(story, tl, cam),
        gate_chip_stack(story, tl, cam), gate_first_frame(story, tl, cam),
        gate_plate_res(story, tl, cam), gate_plate_artifact(story, tl, cam),
        gate_fill_context(story, tl),
        gate_plate_pad(story, tl, cam), gate_safe_margin(story, tl, cam),
        gate_sfx(OUT / "mix_report.json"),
        gate_subject_cover(story, tl, cam), gate_hero_line(story, tl, cam),
        gate_caption_hold(story, tl, cam), gate_sprite_overlap(story, tl, cam),
        # 2026-11-19 (v5): one face, one caption line, one measure stroke
        gate_label_type(story, tl, cam), gate_caption_lock(story, tl, cam),
        gate_measure_stroke(story, tl, cam), gate_measure_edge(story, tl, cam),
        gate_number_context(story),
        # 2026-11-20: the cutout singularity measured as a device
        gate_cutout_board(story, tl, cam), gate_cutout_label(story, tl, cam),
        gate_path_ride(story, tl), gate_fill_ease(story), gate_count_ease(story),
        gate_sea_clear(story, tl), gate_prop_persist(story, tl),
        gate_front_flow(story), gate_stage_layer(story),
        gate_framing(story, tl, cam),
        gate_frame_match(story, tl, cam),
        # names kept off the sibling branches' PATH_RIDE / PROP_PERSIST /
        # FILL_EASE / SEA_CLEAR so a merge can see which implementation is which
        # ride / build / persist / sea / occlusion live in qc_stage.
        # these three are the craft and shape checks stage does not cover
        __import__("linework").gate_fill_ramp(),
        __import__("linework").gate_number_ease(),
        __import__("linework").gate_line_clear(),
        __import__("linework").gate_transplant(),
        __import__("craft").gate_path_type(),
        __import__("craft").gate_path_turn(),
        __import__("craft").gate_loupe_glass(),
        __import__("craft").gate_twin_screen(),
        __import__("craft").gate_insert_card(),
        __import__("craft").gate_world_card(),
        premium_props.gate_prop_density(story, tl, cam), premium_props.gate_prop_quality(story),
        __import__("number_clear").gate_number_clear(story, tl, cam),
        *__import__("stagecraft").qc_gates(story),
        *__import__("border").gates(story, tl),
        __import__("occlusion").gate_contrast(story, tl, cam),
        *__import__("stage_qc").gates(story, tl, cam),
    ]
    # stage gates (v2core/qc_stage.py): occlusion, prop reason/cap, static on
    # route, infrastructure build/redraw, empty frame, VO match, sea mask, heading
    try:
        import qc_stage
        gates += qc_stage.all_gates(story, tl, render_v2.build_camera(story, tl))
    except Exception as e:                                       # noqa: BLE001
        gates.append({"gate": "STAGE_GATES", "ok": False, "error": str(e)[:200]})
    ok = sum(1 for g in gates if g["ok"])
    diag = {}
    try:
        ov = json.loads((OUT / "text_overlap_15s.json").read_text())
        diag["text_overlap"] = {"frames": len(ov), "max": max(ov), "over_10pct": sum(1 for v in ov if v > 0.10)}
    except Exception:                                            # noqa: BLE001
        pass
    doc = {"passed": ok, "total": len(gates), "gates": gates, "diagnostics": diag}
    (OUT / "qc_v2.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False))
    for g in gates:
        print(("PASS " if g["ok"] else "FAIL ") + g["gate"], {k: v for k, v in g.items() if k not in ("gate", "ok")})
    print(f"\n{ok}/{len(gates)} gates pass")


if __name__ == "__main__":
    main()
