"""P1: live-mover framing (§7.2-1(i)), narration->visual selection (§9) and the pixel QC (§9/§10.5).

Every case is a rule that must hold for any episode: a synthetic topic is used wherever the
point is generalisation, and the real red_sea spec is only read as one more input.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest
import yaml
from PIL import Image, ImageDraw

PKG = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PKG))

import camera_planner as CP  # noqa: E402
import mover_plan as MV  # noqa: E402
import narr_visual as NV  # noqa: E402
import qc_aggregate as QA  # noqa: E402
import qc_bot_requests as BQ  # noqa: E402
import qc_narr_visual as QN  # noqa: E402
import qc_ref_sim as QS  # noqa: E402
import style_system as SS  # noqa: E402
import text_styles as TS  # noqa: E402

HERE = Path(__file__).resolve().parent


# ------------------------------------------------------------------ fixtures: a made-up topic

def _spec(topic="wheat"):
    """A synthetic episode: a route, a hull on it, and a narration with every concept type."""
    return {
        "id": f"{topic}_ep",
        "playlist": "modern_geo",
        "geo": {"routes": {"sea": {"waypoints": [[10.0, 10.0], [14.0, 12.0], [18.0, 14.0],
                                               [22.0, 16.0]]}},
                "points": {"PORT": [10.0, 10.0], "GULF": [18.0, 14.0]}},
        "assets": [{"id": "hull", "sprite": "container", "lonlat": [10.0, 10.0], "route": "sea"}],
        "beats": [
            {"id": "b1", "narration": "In 2023, twelve percent of the wheat moved through the gulf.",
             "focus": [8.0, 8.0, 20.0, 16.0], "tags": ["modern_geo"],
             "ops": [{"op": "route", "route": "sea", "ship": "hull"},
                     {"op": "number", "at": "PORT", "text": "12%", "type": "percent",
                      "at_frac": 0.9}]},
            {"id": "b2", "narration": "Freight rates more than tripled, to just 4,200 dollars.",
             "focus": [16.0, 12.0, 24.0, 18.0], "tags": ["modern_geo"],
             "ops": [{"op": "label", "at": "GULF", "text": "GULF"}]},
            {"id": "b3", "narration": "The detour adds two weeks and 6,000 kilometers.",
             "focus": [10.0, 10.0, 22.0, 16.0], "tags": ["modern_geo"],
             "ops": [{"op": "number", "at": "GULF", "text": "6,000 km", "type": "quantity",
                      "at_frac": 0.8}]},
            {"id": "b4", "narration": "Insurers raised their prices and the lines pulled out.",
             "focus": [12.0, 10.0, 20.0, 16.0], "tags": ["modern_geo"], "ops": []},
            {"id": "b5", "narration": "A helicopter seized the ship by the coast.",
             "focus": [14.0, 12.0, 22.0, 18.0], "tags": ["modern_geo"], "ops": []},
        ],
    }


def _timing(spec):
    """One 6 s beat per narration, words spread inside each beat."""
    starts, ends, words = [], [], []
    t = 0.0
    for b in spec["beats"]:
        toks = str(b["narration"]).split()
        starts.append(t)
        dur = 6.0
        step = dur / max(1, len(toks))
        for k, w in enumerate(toks):
            words.append({"text": w, "t0": round(t + k * step, 4), "dur": round(step, 4)})
        t += dur
        ends.append(t)
    return {"beat_starts": starts, "beat_ends": ends, "words": words,
            "lines": [b["narration"] for b in spec["beats"]],
            "infos": [{"words": []} for _ in spec["beats"]]}


def _scene(spec, timing):
    """The pieces of a scene spec the camera planner and the mover plan read."""
    beats = []
    for i, b in enumerate(spec["beats"]):
        beats.append({"beat_id": b["id"], "t_start": timing["beat_starts"][i],
                      "t_end": timing["beat_ends"][i], "focus_bbox": b.get("focus"),
                      "events": [{"type": "chokepoint_focus", "t": timing["beat_starts"][i],
                                  "t_arrive": timing["beat_starts"][i] + 0.8,
                                  "bbox": b["focus"]}] if b.get("focus") else [],
                      "narration": b["narration"], "beat_type": "modern_geo", "tags": b["tags"]})
    return {"beats": beats, "assets": spec["assets"]}


# ------------------------------------------------------------------ 1. live-mover framing

def test_mover_anchor_is_the_route_point_nearest_the_beat_subject():
    spec, timing = _spec(), _timing(_spec())
    scene = _scene(spec, timing)
    doc = MV.plan(spec, scene, timing)
    hull = doc["beats"]["b1"]["hulls"][0]
    assert hull["asset"] == "hull"
    # b1's subject is the centre of its focus box (14, 12): the route passes through it
    assert abs(hull["lonlat"][0] - 14.0) < 1.0 and abs(hull["lonlat"][1] - 12.0) < 1.0
    # and it is the *same numeric index* the route's own densification gives
    dense = MV.route_polylines(spec)["sea"]
    assert 0 <= hull["idx"] < len(dense)


def test_every_beat_that_draws_a_hull_frames_it():
    spec, timing = _spec(), _timing(_spec())
    scene = _scene(spec, timing)
    movers = MV.plan(spec, scene, timing)
    presets = json.loads((PKG / "geoglobetales_presets.json").read_text())
    plan = CP.build_event_camera_plan(scene, presets, movers=MV.camera_movers(movers))
    for bid, row in movers["beats"].items():
        x, y = row["hulls"][0]["lonlat"]
        for t in np.linspace(0.2, 5.8, 6):
            lon, lat, span, _ = plan.evaluate(float(t) + [b["t_start"] for b in scene["beats"]
                                                          if b["beat_id"] == bid][0])
            span_h = span * (1080.0 / 1920.0)
            inside = (abs(x - lon) <= span / 2.0) and (abs(lat - lat) <= span_h / 2.0)
            assert inside, f"{bid} framed the hull out at +{t:.1f}s"


def test_framing_union_only_adds_the_mover_point():
    box = [10.0, 10.0, 12.0, 12.0]
    assert CP._with_mover(box, None) == box
    assert CP._with_mover(box, [11.0, 11.0]) == box           # already inside
    grown = CP._with_mover(box, [15.0, 11.0])
    assert grown[2] == 15.0 and grown[0] == 10.0 and grown[1] == 10.0 and grown[3] == 12.0


class _Plan:
    def __init__(self, cut=False):
        self._cut = cut

    def in_cut(self, t):
        return self._cut


def _mono(rows, plan=None):
    stub = type("S", (), {})()
    stub.stage = type("S", (), {"motion_traces": rows, "labels": type("L", (), {"traces": []})()})()
    stub.plan = plan
    stub.text = None
    stub.text_pixel_checks = []
    stub.text_paint = []
    stub.route_strokes = []
    stub.duration = 60.0
    stub.timing = {"beat_starts": [], "beat_ends": []}
    stub.spec = {"beats": []}
    q = BQ.BotRequestQC(stub)
    q._ship_mono()
    return q.res["G-SHIP-MONO"]


def test_ship_reseat_is_allowed_only_when_the_hull_was_not_painted():
    first = {"t": 1.0, "id": "h", "x": 10, "y": 10, "s": 30.0, "speed_px_s": 100.0,
             "px_per_idx": 4.0, "visible": True}
    # the re-seat happens on the frame after the hull was hidden: the index jumps, and the
    # viewer never saw the hull it jumped from
    after_hidden = {"t": 1.2, "id": "h", "x": 10, "y": 10, "s": 8.0, "speed_px_s": 100.0,
                    "px_per_idx": 4.0, "visible": True}
    was_hidden = dict(first, visible=False)
    assert _mono([first, dict(after_hidden, visible=True)], _Plan(cut=False))["status"] == "FAIL"
    g = _mono([was_hidden, after_hidden], _Plan(cut=False))
    assert g["status"] == "PASS", g


# ------------------------------------------------------------------ 2. narration -> visual

def test_spoken_numbers_and_units_are_parsed():
    words = [{"text": t, "t0": i * 0.2} for i, t in enumerate(
        "Twelve percent of trade and ten billion dollars or two weeks and 6,000 kilometers".split())]
    nums = NV.parse_numbers(words)
    texts = [n.text for n in nums]
    assert "12%" in texts
    assert "$10B" in texts                     # word number + scale + currency
    assert any(n.family == "duration" for n in nums)
    assert any(n.text.startswith("6,000") for n in nums)
    # A bare year is temporal context, not a quantity
    years = NV.parse_numbers([{"text": "In", "t0": 0.0}, {"text": "2023", "t0": 0.1}])
    assert years == []


def test_comparison_uses_two_different_values_and_the_earlier_spoken_figure():
    words = [{"text": t, "t0": i * 0.3} for i, t in enumerate(
        "traffic collapsed by half to just 13,213 ships".split())]
    nums = NV.parse_numbers(words)
    prior = {"count": NV.Number(value=26434, text="26,434", unit="", kind="count",
                                family="count", t0=0.0, word_index=0)}
    cmp_ = NV._find_compare(words, nums, prior=prior)[0]
    assert cmp_["base"] == 26434 and cmp_["new"] == 13213
    assert cmp_["base_text"] == "26,434"       # the figure the episode already counted


def test_tripled_becomes_one_times_three():
    words = [{"text": t, "t0": i * 0.3} for i, t in enumerate("rates more than tripled".split())]
    cmp_ = NV._find_compare(words, NV.parse_numbers(words), prior={})[0]
    assert (cmp_["base"], cmp_["new"]) == (1.0, 3.0)
    assert cmp_["base_text"] == "1×" and cmp_["new_text"] == "3×"


def test_from_to_is_a_range_pair():
    words = [{"text": t, "t0": i * 0.3} for i, t in enumerate(
        "revenue fell from ten billion dollars to four billion".split())]
    cmp_ = NV._find_compare(words, NV.parse_numbers(words), prior={})[0]
    assert cmp_["kind"] == "range" and cmp_["base"] > cmp_["new"]
    assert cmp_["base_text"] == "$10B" and cmp_["new_text"] == "$4B"


def test_selector_generalises_to_a_new_topic_without_episode_branches():
    spec = _spec("wheat")
    timing = _timing(spec)
    doc = NV.plan(spec, _scene(spec, timing), timing, SS.load())
    by = {s["beat"]: s for s in doc["segments"]}
    # every segment gets a new visual (R-NARR-VIS-4), and nothing is left unclassified
    assert all(s["new_visual"] for s in doc["segments"])
    kinds = [o["op"] for s in doc["segments"] for o in s["ops"]]
    assert "compare" in kinds and "duration" in kinds     # tripled / two weeks
    assert by["b1"]["retime"][0]["text"] == "12%"         # the shouted percent, re-timed
    # "three" in "tripled, to just 4,200 dollars" is a comparison, not a stray figure
    assert any(c["type"] == "compare" for c in by["b2"]["concepts"])


def test_spoken_number_reveal_is_moved_onto_its_word():
    spec = _spec("wheat")
    timing = _timing(spec)
    doc = NV.plan(spec, _scene(spec, timing), timing, SS.load())
    row = next(r for s in doc["segments"] for r in s["retime"] if r["text"] == "6,000 km")
    t0 = timing["beat_starts"][2]
    dur = timing["beat_ends"][2] - t0
    word_t = next(w["t0"] for w in timing["words"] if w["text"] == "6,000")
    assert abs((t0 + row["to_at_frac"] * dur) - word_t) < 1e-3


def test_no_number_is_drawn_twice_in_one_segment():
    spec = _spec("wheat")
    timing = _timing(spec)
    doc = NV.plan(spec, _scene(spec, timing), timing, SS.load())
    for s in doc["segments"]:
        compare_texts = {o.get("new_text") for o in s["ops"] if o["op"] == "compare"}
        for o in s["ops"]:
            if o["op"] == "number":
                assert o["text"] not in compare_texts


def test_ambiguous_or_wrong_era_icon_is_not_pasted():
    idx = NV._bank_index()
    hits = NV.find_icons([{"text": "carrier", "t0": 0.0}], idx, era="modern")
    assert hits == []                          # WW2 carrier vs LNG carrier: not guessed
    heli = NV.find_icons([{"text": "helicopter", "t0": 0.0}], idx, era="modern")
    assert heli and heli[0]["asset"] == "unit_helicopter_docu"
    old = NV.find_icons([{"text": "chariot", "t0": 0.0}], idx, era="modern")
    assert old == []                           # an ancient asset in a modern look


# ------------------------------------------------------------------ 3. pixel QC

def _frames_blank(n=12, w=270, h=480):
    return [np.full((h, w, 3), 40, np.uint8) for _ in range(n)]


def test_coverage_detects_a_sticker_that_a_camera_pan_cannot_explain():
    h, w = 480, 270
    frames = _frames_blank(14, w, h)
    # 1) a pure pan: structured texture (blobs on a plate, like a map) shifted 3 px per frame
    rng = np.random.default_rng(7)
    tex = np.full((h, w * 2, 3), 60, np.uint8)
    for _ in range(120):
        cx, cy = int(rng.integers(0, w * 2)), int(rng.integers(0, h))
        cv2.circle(tex, (cx, cy), int(rng.integers(6, 26)), (90 + int(rng.integers(0, 120)),) * 3, -1)
    pan = [tex[:, 3 * i:3 * i + w] for i in range(14)]
    segs = [{"beat": "s1", "t0": 0.0, "t1": 1.0}, {"beat": "s2", "t0": 1.0, "t1": 1.75}]
    pan_tracks = QN.track(QN.frame_events(np.stack(pan)))
    cov_pan = QN.coverage(segs, pan_tracks)
    # 2) a sticker appearing at t=1.0 on a still plate -> a birth inside segment 2 only
    still = [f.copy() for f in frames]
    for i in range(9, len(still)):
        still[i][200:280, 90:170] = (60, 200, 240)
    tracks = QN.track(QN.frame_events(np.stack(still)))
    cov = QN.coverage(segs, tracks)
    assert cov["segments"][1]["covered"] is True
    assert cov["segments"][0]["covered"] is False
    assert cov_pan["segments"][1]["births"] <= 1           # a pan does not invent elements


def test_state_change_counts_when_an_element_grows():
    h, w = 480, 270
    frames = [np.full((h, w, 3), 40, np.uint8) for _ in range(12)]
    for i in range(12):
        hgt = 10 + 20 * i
        frames[i][300 - hgt:300, 120:170] = (60, 200, 240)
    tracks = QN.track(QN.frame_events(np.stack(frames)))
    assert tracks and tracks[0]["changes"], tracks
    cov = QN.coverage([{"beat": "s", "t0": 0.2, "t1": 1.4}], tracks)
    assert cov["segments"][0]["covered"] is True


def test_coverage_gate_is_warn_while_the_reference_is_missing():
    doc = {"coverage_gate": {"coverage": 0.8, "covered": 8, "n": 10},
           "density": {"per_min": 12.0, "dwell_median_s": 1.0, "entry_ratio": 0.5}}
    g = QN.gates(doc, {})
    assert g["G-NARR-VISUAL-COVERAGE"]["status"] == "WARN"
    assert "missing" in g["G-NARR-VISUAL-COVERAGE"]["detail"]
    assert g["G-NARR-VISUAL-COVERAGE"]["measured"] == 0.8


def test_measured_reference_is_read_from_the_shipped_10_episode_set():
    # The coverage band is no longer invented: it comes from the 10 Coggnize episodes measured
    # with this same V1 detector (inputs/ref_measure_3items_2026-12-02, SUMMARY.md §A).
    ref = QN.measured_reference()
    assert ref and ref.get("measured") is True
    band = ref["coverage"]
    assert band["p25"] == 0.885 and band["p50"] == 0.928
    assert band["min"] <= band["p25"] < band["p50"] <= band["p90"]
    assert ref["n"] == 10
    # density has no reference target (the V1 mask is contaminated on the reference set)
    assert "per_min" not in ref


def test_reference_bands_turn_coverage_into_a_verdict():
    doc = {"coverage_gate": {"coverage": 0.95, "covered": 19, "n": 20},
           "density": {"per_min": 12.0, "dwell_median_s": 1.0, "entry_ratio": 0.5}}
    ref = {"coverage": {"min": 0.750, "p25": 0.885, "p50": 0.928, "p90": 1.0}, "n": 10}
    g = QN.gates(doc, ref)
    assert g["G-NARR-VISUAL-COVERAGE"]["status"] == "PASS"      # at or above the reference p50
    doc["coverage_gate"]["coverage"] = 0.90
    assert QN.gates(doc, ref)["G-NARR-VISUAL-COVERAGE"]["status"] == "WARN"   # p25..p50
    doc["coverage_gate"]["coverage"] = 0.80
    assert QN.gates(doc, ref)["G-NARR-VISUAL-COVERAGE"]["status"] == "FAIL"   # below p25
    # density is reported, never scored against the reference (contaminated measurement)
    assert g["G-VISUAL-DENSITY"]["status"] == "WARN"
    assert "not used as a target" in g["G-VISUAL-DENSITY"]["detail"]


# ------------------------------------------------------------------ 4. reference-distance gate

def _metrics(**kw):
    m = {k: 1.0 for k in QS.BANDED}
    m.update(kw)
    return m


def test_ref_sim_score_is_zero_inside_every_band():
    band = {"transitions_per_min": {"min": 3.0, "max": 24.6, "p50": 18.5},
            "static_frac": {"min": 0.04, "max": 0.5, "p50": 0.15}}
    sc = QS.score({"transitions_per_min": 10.0, "static_frac": 0.3}, band)
    assert sc["S"] == 0.0 and sc["in_band"] == 2


def test_ref_sim_is_skipped_without_a_baseline_and_fails_when_worse():
    doc = {"score": {"S": 0.10, "metrics": {"static_frac": {"out": 0.1}}}}
    assert QS.gate(doc, None, None, "h")["status"] == "SKIP"
    base = {"S": 0.05, "eps": 0.005, "content_hash": "h",
            "metrics": {"static_frac": {"out": 0.0}}}
    g = QS.gate(doc, base, None, "h")
    assert g["status"] == "FAIL" and g["delta"] == pytest.approx(0.05, abs=1e-4)
    same = {"score": {"S": 0.052, "metrics": {"static_frac": {"out": 0.0}}}}
    assert QS.gate(same, base, None, "h")["status"] == "PASS"
    assert QS.gate(doc, base, None, "different")["status"] == "SKIP"


# ------------------------------------------------------------------ 5. aggregate

def _write(p: Path, doc: dict):
    p.write_text(json.dumps(doc))


def test_aggregate_reports_failures_and_missing_sidecars(tmp_path):
    ep = "demo"
    _write(tmp_path / f"{ep}.episode_qc.json", {"camera_passed": True,
                                                "label_gates": {"pass": True},
                                                "generic_tags": {"pass": True}})
    _write(tmp_path / f"{ep}.bot_qc.json", {"gates": {"G-A": {"status": "PASS"},
                                                      "G-B": {"status": "FAIL"}}})
    _write(tmp_path / f"{ep}_qc_motion_strip.json", {"status": "WARN"})
    doc = QA.summarize(tmp_path, ep)
    assert doc["status"] == "FAIL"
    assert doc["sections"]["bot_qc"]["fails"] == ["G-B"]
    assert doc["sections"]["audio_pace"]["status"] == "N/A"     # optional, absent
    assert doc["missing"] == []                                 # required are present


def test_aggregate_marks_a_missing_required_sidecar(tmp_path):
    _write(tmp_path / "demo.episode_qc.json", {"camera_passed": True,
                                               "label_gates": {"pass": True},
                                               "generic_tags": {"pass": True}})
    doc = QA.summarize(tmp_path, "demo")
    assert doc["status"] == "MISSING" and "bot_qc" in doc["missing"]


# ------------------------------------------------------------------ 6. golden layer masks

class _Stub:
    """Only what the narration primitives touch: styles, tokens, queues."""

    def __init__(self):
        tok = SS.load()
        self.tokens = tok
        self.text = TS.TextStyles(tok["text_styles"], look="satellite", tokens=tok)
        self._num_t0 = {}
        self.number_needs = []
        import docu_bank as DB
        self.stage = type("S", (), {"bank": DB.DocuBank(),
                                    "labels": type("L", (), {"min_dwell": 1.2})()})()

    def queue_number(self, ctx, text, x, y, **kw):
        ctx.setdefault("queued", []).append((text, round(float(x), 1), round(float(y), 1)))

    def queue_label(self, ctx, text, x, y, **kw):
        ctx.setdefault("queued", []).append((text, round(float(x), 1), round(float(y), 1)))


def _ctx(w=540, h=960, t=5.0):
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    asset = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return {"ov": ov, "d": ImageDraw.Draw(ov), "asset_ov": asset, "asset_d": ImageDraw.Draw(asset),
            "scr": lambda p: (w / 2.0, h / 2.0), "box_around": lambda *a, **k: None,
            "asset_boxes": [], "lines": [], "pending": [], "draw": {}, "t": t, "bid": "bt",
            "t_local": t, "dur": 6.0, "beat": {"narration": ""}, "drawn": {}, "measure": None}


_NARR = {"number": NV.__dict__.get("narr_number"), "compare": None, "duration": None,
         "marker": None, "sticker": None}


def _draw(kind: str, op: dict, t: float):
    """Draw one narration primitive on a 540x960 layer through the real handlers."""
    import episode_render as ER
    stub = _Stub()
    ctx = _ctx(t=t)
    op = dict(op, at=[18.0, 14.0])
    if kind == "compare":
        ER.narr_compare(stub, ctx, op)
    elif kind == "duration":
        ER.narr_duration(stub, ctx, op)
    elif kind == "marker":
        ER.narr_marker(stub, ctx, op)
    else:
        raise AssertionError(kind)
    return ctx["ov"], [p["text"] for p in ctx["pending"]]


def _mask(im: Image.Image) -> np.ndarray:
    return (np.asarray(im.split()[-1]) > 10).astype(np.uint8)


def _golden(kind: str, op: dict, t: float, name: str):
    im, queued = _draw(kind, op, t)
    m = _mask(im)
    path = HERE / "golden" / f"{name}.png"
    if not path.is_file():
        # A missing golden is an error, not a silent accept: refresh on purpose with
        # FLIPCUT_GOLDEN_WRITE=1 (and say so in the commit message).
        if os.environ.get("FLIPCUT_GOLDEN_WRITE") != "1":
            raise AssertionError(f"golden {path.name} is missing; regenerate with "
                                 f"FLIPCUT_GOLDEN_WRITE=1 pytest {Path(__file__).name}")
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.fromarray((m * 255).astype(np.uint8)).save(path)
    ref = (np.asarray(Image.open(path).convert("L")) > 10).astype(np.uint8)
    inter = float((m & ref).sum())
    union = float((m | ref).sum()) or 1.0
    assert inter / union >= 0.98, f"{name}: layer mask drifted (IoU {inter / union:.3f})"
    return m, queued


def _span(m: np.ndarray) -> tuple[int, int]:
    ys, xs = np.nonzero(m)
    if len(ys) == 0:
        return 0, 0
    return int(xs.max() - xs.min()), int(ys.max() - ys.min())


def test_golden_compare_type_layer_mask():
    m, queued = _golden("compare",
                        {"t0": 0.0, "ramp_s": 0.5, "base": 100.0, "new": 40.0,
                         "base_text": "100", "new_text": "40", "family": "count"},
                        5.0, "p1_compare_type")
    w, h = _span(m)
    assert m.sum() > 400                         # chevron + hairline really painted
    assert h < 140 and w > h                     # a rule under type, not a 300 px bar
    assert set(queued) == {"100", "40"}          # both values, together


def test_compare_rule_grows_and_both_values_hold():
    """The hairline lengthens through the ramp; the two values are up the whole read."""
    op = {"t0": 0.0, "ramp_s": 1.2, "base": 1.0, "new": 3.0,
          "base_text": "1×", "new_text": "3×", "family": "count"}
    early, q0 = _draw("compare", op, 0.35)
    late, q1 = _draw("compare", op, 1.2)
    # Accent ink (gold on an increase) is the part that moves. The resting track is white.
    def accent_px(im):
        a = np.asarray(im)
        rgb, al = a[..., :3].astype(int), a[..., 3]
        gold = (al > 40) & (rgb[..., 0] > 180) & (rgb[..., 1] > 120) & (rgb[..., 2] < 120)
        return int(gold.sum())
    assert accent_px(late) > accent_px(early) + 20
    assert set(q0) == {"1×", "3×"} and set(q1) == {"1×", "3×"}


def test_compare_stacks_when_the_pair_would_leave_the_frame():
    import episode_render as ER
    stub = _Stub()
    lay = dict(((stub.tokens.get("narration_visual") or {}).get("layout") or {}))
    lay["compare_max_w_px"] = 120
    stub.tokens = dict(stub.tokens)
    stub.tokens["narration_visual"] = {"layout": lay}
    ctx = _ctx(t=1.0)
    ER.narr_compare(stub, ctx, {"t0": 0.0, "ramp_s": 0.5, "base": 26434.0, "new": 13213.0,
                                "base_text": "26,434", "new_text": "13,213", "family": "count",
                                "at": [18.0, 14.0]})
    by_role = {}
    for p in ctx["pending"]:
        by_role[p["id"].rsplit(":", 1)[-1]] = (p["ax"] + p["pref_dx"], p["ay"] + p["pref_dy"])
    assert set(by_role) == {"base", "new"}
    assert abs(by_role["base"][0] - by_role["new"][0]) < 2.0          # one column
    assert by_role["new"][1] > by_role["base"][1] + 20.0               # new value below the base


def test_compare_typography_registers_with_the_coverage_detector():
    """The accented figure, not the hairline, is what frame_events keeps.

    Same detector the episode gate runs (palette, area floor, hairline reject), on a
    1080 frame scaled to the gate's 540x960. Thresholds are the module's own.
    """
    import episode_render as ER
    import qc_narr_visual as QN

    def plate_for(op, kind_draw):
        stub = _Stub()
        w, h = 1080, 1920
        ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ctx = {"ov": ov, "d": ImageDraw.Draw(ov),
               "scr": lambda p: (w / 2.0, h / 2.0), "box_around": lambda *a, **k: None,
               "lines": [], "pending": [], "t": 2.0, "bid": "bt", "t_local": 2.0, "dur": 6.0}
        if kind_draw == "compare":
            ER.narr_compare(stub, ctx, dict(op, at=[18.0, 14.0]))
        else:
            ER.narr_duration(stub, ctx, dict(op, at=[18.0, 14.0]))
        plate = Image.new("RGBA", (w, h), (12, 28, 48, 255))
        plate.alpha_composite(ov)
        typ = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for rec in ctx["pending"]:
            extra = rec.get("extra") or {}
            kind = extra.get("num_kind") or "count"
            stub.text.draw(typ, (rec["ax"] + rec["pref_dx"], rec["ay"] + rec["pref_dy"]),
                           rec["text"], kind, alpha=1.0, font=rec.get("font"),
                           px=rec.get("style_px"), tilt_deg=float(rec.get("tilt") or 0.0),
                           fill_lock=extra.get("fill_lock"))
        return plate, typ

    def kept(im):
        bgr = np.asarray(im.convert("RGB"))[:, :, ::-1]
        small = cv2.resize(bgr, (QN.W, QN.H), interpolation=cv2.INTER_AREA)
        return QN.frame_events(small[None, ...])[0]

    op = {"t0": 0.0, "ramp_s": 0.6, "base": 1.0, "new": 3.0,
          "base_text": "1×", "new_text": "3×", "family": "count"}
    plate, typ = plate_for(op, "compare")
    assert kept(plate) == []                         # rule + chevron are hairlines, not elements
    assert kept(Image.alpha_composite(plate, typ))   # the gold "3×" is
    drop = dict(op, base=100.0, new=40.0, base_text="100", new_text="40")
    plate, typ = plate_for(drop, "compare")
    assert kept(Image.alpha_composite(plate, typ))   # a drop is crimson, which the mask also keeps
    plate, typ = plate_for({"t0": 0.0, "ramp_s": 1.0, "days": 14, "text": "2 weeks"}, "duration")
    assert kept(plate) == []
    assert kept(Image.alpha_composite(plate, typ))


def test_drop_coral_clears_contrast_on_a_dark_sea():
    """The route red is ~2.5:1 on a dark sea (red_sea b10). The drop coral has to clear 3.0."""
    import episode_render as ER
    import qc_narr_visual as QN
    import text_metrics as TM
    plate = Image.new("RGBA", (520, 280), (18, 32, 48, 255))
    ov = Image.new("RGBA", plate.size, (0, 0, 0, 0))
    stub = _Stub()
    stub.text.draw(ov, (260, 140), "13,213", "count", alpha=1.0, px=80, tilt_deg=0.0,
                   fill_lock=ER._DROP)
    frame = np.asarray(Image.alpha_composite(plate, ov).convert("RGB"))
    box = stub.text.records[-1]["paint"]
    ratio, _ink, _bg = TM.pixel_text_contrast(frame, box)
    assert ratio >= 3.0
    assert int(QN._palette_mask(frame[:, :, ::-1]).sum()) > 200


def test_golden_duration_rule_layer_mask():
    m, queued = _golden("duration",
                        {"t0": 0.0, "ramp_s": 2.4, "days": 14, "text": "2 weeks"},
                        5.0, "p1_duration_rule")
    w, h = _span(m)
    assert m.sum() > 400
    assert h < 40 and w > 150                   # a timeline, not a row of 22 px squares
    assert queued and queued[0] == "2 weeks"


def test_golden_markers_layer_masks():
    for kind in ("rise", "exit", "focus"):
        m, _ = _golden("marker", {"t0": 0.0, "ramp_s": 0.5, "kind": kind}, 5.0,
                       f"p1_marker_{kind}")
        assert m.sum() > (150 if kind == "focus" else 300), kind
