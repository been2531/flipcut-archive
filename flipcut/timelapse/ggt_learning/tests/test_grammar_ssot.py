"""The grammar table is the single source of truth, and these tests hold it to that.

1. byte-exact regeneration  (build_learned_grammar.py --check / build_coggnize_catalog.py --check)
2. schema + provenance discipline (no re-typed numbers, no gate on an unmeasured value)
3. every rule names a consumer that exists in the code
4. every rule value is actually read at runtime by the token bag / qc_grammar (G-LEARN-USED)
5. coverage promise: 57 GGT audited + 10 Coggnize catalogued (4 measured, 6 metadata-only)
6. the gates catch what they claim to catch
"""
from __future__ import annotations

import json

import pytest

import build_coggnize_catalog as BCC
import build_learned_grammar as BLG
import grammar_checklist as GC
import grammar_ssot as GS
import learned_audit as LA
import qc_grammar as QC
import style_system as SS

PROVENANCE = {"measured", "measured_partial", "derived", "token", "proposal", "unmeasured"}
GATES = {"FAIL", "WARN", "SKIP"}


@pytest.fixture(scope="module")
def table() -> dict:
    return GS.load()


def test_generator_is_byte_exact():
    assert BLG.main(["--check"]) == 0
    assert BCC.main(["--check"]) == 0


def test_six_domain_checklist_has_no_gap():
    """Six domains (design / motion / audio / narrative / continuity / safe zone): no missing item."""
    assert GC.main(["--check"]) == 0
    doc = GC.build()
    assert doc["counts"]["MISSING"] == 0
    assert doc["counts"]["PASS"] + doc["counts"]["PARTIAL"] == len(doc["items"])
    # a PARTIAL item is allowed only when every rule behind it is non-gating (proposal/token/unmeasured)
    for row in doc["items"]:
        if row["verdict"] == "PARTIAL":
            assert all(d["provenance"] in GS.NOT_EVIDENCE or d["gate"] == "SKIP"
                       for d in row["rules"]), row["item"]
    assert {r["domain"] for r in doc["items"]} >= {"visual", "motion", "audio", "narrative",
                                                   "continuity", "safe_zone"}
    assert not doc["unused_rules"], doc["unused_rules"]


def test_schema_and_families(table):
    assert table["schema"] == "flipcut.learned_grammar/1.0"
    assert set(table["families"]) == {"visual", "motion", "audio", "narrative",
                                      "continuity", "safe_zone"}
    for fam in table["families"].values():
        assert fam["rules"], "a family with no rule is a claim with nothing behind it"


def test_every_rule_is_evidenced(table):
    for rid, r in GS.rules(table).items():
        assert r["provenance"] in PROVENANCE, rid
        assert r["gate"] in GATES, rid
        assert r["value"] is not None, rid
        assert r["unit"], rid
        assert r["note"], rid
        ev = r["evidence"]
        assert (GS.HERE / ev["file"]).exists(), f"{rid}: evidence file missing ({ev['file']})"
        assert ev["path"], rid


def test_no_gate_on_unmeasured_values(table):
    """A proposal or unmeasured row may be carried, but never fail a render."""
    for rid, r in GS.rules(table).items():
        if r["provenance"] in GS.NOT_EVIDENCE:
            assert r["gate"] == "SKIP", f"{rid} gates on a {r['provenance']} value"


def test_every_consumer_exists(table):
    missing = GS.missing_consumers(table)
    assert not missing, missing


def test_every_rule_is_read_at_runtime():
    """The runtime half of G-LEARN-USED: values, not key names."""
    LA.reset()
    tokens = SS.load()
    tab = tokens["grammar"]
    QC.run(tab, {"title": "Why is Hormuz a chokepoint?",
                 "duration_s": 80,
                 "first_move_s": 0.3, "first_word_s": 0.6, "motion_bursts_3s": 3,
                 "beats": [{"t0": 0, "t1": 2.0, "hold": 1.0}, {"t0": 2, "t1": 6, "hold": 0.8}],
                 "labels": [{"text": "A", "t0": 1, "t1": 2.2}, {"text": "B", "t0": 3, "t1": 4.5}],
                 "frames": [{"ocean_frac": 0.3, "sat_hi_frac": 0.2, "neon_frac": 0.01,
                             "boxed_text": False, "caption_y_pct": 71.4}],
                 "plate": "slate", "assets": [{"px": 80}], "audio": {"wpm": 180},
                 "transitions": ["cut", "zoom_through"]})
    accessed = LA.ACCESSED.get("learned_grammar", set())
    unread = [rid for rid in GS.rules(tab)
              if not any(a.startswith(f"families.{rid.split('.')[0]}.rules.{rid}") for a in accessed)]
    assert not unread, f"rules nobody reads: {unread}"
    audit = LA.audit("learned_grammar", tab)
    assert not audit["uncovered"], audit["uncovered"][:8]
    assert audit["consumed_frac"] > 0.99


def test_coverage_is_57_plus_10(table):
    cov = GS.coverage_check(table)
    assert cov["ok"], cov["problems"]
    assert cov["ggt_audited"] == 57
    assert cov["cog_catalog"] == 10
    cog = table["coverage"]["coggnize"]
    # 4 were audited here; run_bot_learning.py promotes the remaining ids as their MP4s get
    # measured on the bot PC, so the promise is "10 catalogued, 4..10 with pixels".
    assert 4 <= cog["n_measured"] <= 10
    assert cog["n_measured"] + cog["n_metadata_only"] == 10
    assert len(cog["measured_ids"]) == cog["n_measured"]
    assert len(set(cog["measured_ids"]) & set(cog["metadata_only_ids"])) == 0


def _measurement_rows() -> set[str]:
    """Every id with a measurement row behind it: the 4-video presets table or the bot merge."""
    presets = json.loads((GS.HERE / "channel_presets" / "coggnize_presets.json").read_text())
    raw = presets.get("per_video_measurements") or {}
    rows = {r["id"] for r in raw} if isinstance(raw, list) else set(raw)
    extra = GS.HERE / "inputs" / "coggnize_measured_extra.json"
    if extra.exists():
        rows |= {r["id"] for r in (json.loads(extra.read_text()).get("videos") or []) if r.get("id")}
    return rows


def test_catalog_measured_ids_match_the_measurement_table(table):
    """A catalogued id is 'measured' only when some measurement row exists for it.

    Otherwise the catalog would be claiming pixels nobody took.
    """
    cog = table["coverage"]["coggnize"]
    rows = _measurement_rows()
    assert set(cog["measured_ids"]) <= rows
    assert not (set(cog["metadata_only_ids"]) & rows)


def test_promoted_ids_carry_their_six_domain_row(table):
    """An id promoted by the bot run must come with its per-video extraction record."""
    extra = GS.HERE / "inputs" / "coggnize_measured_extra.json"
    if not extra.exists():
        pytest.skip("nothing merged from a bot run yet")
    cat = json.loads((GS.HERE / "coggnize_catalog.json").read_text())
    rows = {r["id"]: r for r in (json.loads(extra.read_text()).get("videos") or [])}
    promoted = [r for r in cat["videos"] if r.get("measured_in")]
    assert promoted, "extra rows exist but no catalog row was promoted"
    for r in promoted:
        assert r["measured_in"] == "inputs/coggnize_measured_extra.json"
        assert r["measured_rules"] > 0
        six = rows[r["id"]]["six_domain"]
        assert set(six) == {"visual", "motion", "audio", "narrative", "continuity", "safe_zone"}
        assert (rows[r["id"]].get("safe_zone") or {}).get("header_ink_p90") is not None


def test_metadata_only_videos_are_not_pixel_evidence(table):
    """The six catalogued ids may only back title/date/view grammar."""
    cog = table["coverage"]["coggnize"]
    for rid, r in GS.rules(table).items():
        if r["evidence"]["file"] == "coggnize_catalog.json":
            assert rid == "narrative.title_grammar", f"{rid} draws pixel evidence from metadata"
    assert cog["limitation"]


def test_catalog_measured_rows_match_the_presets_table():
    """The 4 locally audited ids must still have a row in the presets measurement table."""
    cat = json.loads((GS.HERE / "coggnize_catalog.json").read_text())
    presets = json.loads((GS.HERE / "channel_presets" / "coggnize_presets.json").read_text())
    raw = presets.get("per_video_measurements") or {}
    measured = {r["id"] for r in raw} if isinstance(raw, list) else set(raw)
    baseline = [r["id"] for r in cat["videos"] if not r.get("measured_in") and r["in_audit"]]
    assert baseline and set(baseline) <= measured


def test_gates_catch_violations(table):
    bad = {"title": "A story about a sea",
           "duration_s": 200,
           "first_move_s": 2.5, "first_word_s": 3.0, "motion_bursts_3s": 0,
           "beats": [{"t0": 0, "t1": 0.2, "hold": 0.1}],
           "labels": [{"text": f"L{i}", "t0": 0.0, "t1": 0.9} for i in range(6)],
           "frames": [{"ocean_frac": 0.9, "boxed_text": True, "neon_frac": 0.2}]}
    out = QC.run(table, bad)
    checks = {r["check"]: r["status"] for r in out["rows"]}
    assert checks["typography"] == "FAIL"          # box behind type
    assert checks["density"] == "FAIL"             # 6 labels at once, cap 4
    assert checks["hook"] == "FAIL"                # late move, no burst
    assert out["status"] == "FAIL"

    good = {"title": "Why is the US so BIG?", "duration_s": 80,
            "first_move_s": 0.2, "first_word_s": 0.5, "motion_bursts_3s": 3,
            "beats": [{"t0": 0, "t1": 2.5, "hold": 1.0}],
            "labels": [{"text": "A", "t0": 0.5, "t1": 2.0}],
            "frames": [{"ocean_frac": 0.3, "boxed_text": False, "neon_frac": 0.01,
                        "caption_y_pct": 71.4}]}
    assert QC.run(table, good)["status"] in ("PASS", "WARN")


def test_continuity_and_safe_zone_gates_catch_violations(table):
    ok = {"cuts": [{"t": 4, "kind": "cut", "shot_s": 3.0, "sfx": True, "edge_smear_px": 3}],
          "boxes": [{"text": "HORMUZ", "box": [0.2, 0.4, 0.2, 0.05]}],
          "ui_mask_boxes": [{"box": [0.84, 0.9, 0.16, 0.1]}],
          "canvas": [1080, 1920]}
    good = {r["check"]: r["status"] for r in QC.run(table, ok)["rows"]}
    assert good["continuity"] == "PASS" and good["safe_zone"] == "PASS"

    bad = {"cuts": [{"t": 1.0, "kind": "cut", "shot_s": 0.2, "sfx": False,
                     "edge_smear_px": 30, "subtitle_overlap_frames": 1, "band_step_luma": 9}],
           "boxes": [{"text": "LOW", "box": [0.2, 0.95, 0.3, 0.04]},
                     {"text": "RAIL", "box": [0.9, 0.4, 0.08, 0.05]}],
           "ui_mask_boxes": [{"box": [0.86, 0.0, 0.14, 1.0]}],
           "canvas": [1080, 1920]}
    checks = {r["check"]: r["status"] for r in QC.run(table, bad)["rows"]}
    assert checks["continuity"] == "FAIL"      # flash frame + smear + caption overlap
    assert checks["safe_zone"] == "FAIL"       # bottom UI band + UI mask overlap != 0


def test_hsv_similarity_and_native_crop_are_mechanical(table, tmp_path):
    from PIL import Image, ImageDraw
    on = {"frames": [{"hsv_mean": [190, 0.5, 0.4]}], "ocean_frac": 0.4}
    off = {"frames": [{"hsv_mean": [190, 0.98, 0.95]}], "ocean_frac": 0.4}
    assert {r["check"]: r["status"] for r in QC.run(table, on)["rows"]}["visual_similarity"] == "PASS"
    assert {r["check"]: r["status"] for r in QC.run(table, off)["rows"]}["visual_similarity"] == "WARN"

    native = tmp_path / "crop_native.png"
    img = Image.new("L", (240, 120), 30)
    ImageDraw.Draw(img).rectangle((60, 30, 180, 90), fill=230)
    img.save(native)
    ok = {"native_crops": [{"id": "hormuz", "path": str(native)}], "canvas": [1080, 1920]}
    assert {r["check"]: r["status"] for r in QC.run(table, ok)["rows"]}["native_crop"] == "PASS"

    sheet = tmp_path / "crop_sheet.png"
    Image.new("L", (1200, 400), 200).save(sheet)
    bad = {"native_crops": [{"id": "sheet", "path": str(sheet)}], "canvas": [1080, 1920]}
    assert {r["check"]: r["status"] for r in QC.run(table, bad)["rows"]}["native_crop"] == "WARN"


def test_tokens_carry_the_grammar_values():
    """Renderers see the same numbers the gates use (no second copy in style_system)."""
    tokens = SS.load()
    assert tokens["accent_hex"] == GS.value(tokens["grammar"], "visual.typography.accent_hex")
    assert tokens["typography"]["appear_fade_s"] == GS.value(
        tokens["grammar"], "motion.appear_fade")["appear_fade_s"]
    assert tokens["typography"]["max_labels"] == GS.value(
        tokens["grammar"], "narrative.density")["max_labels_on_screen"]
    assert tokens["motion"]["ident_hold_s"] == GS.value(
        tokens["grammar"], "motion.ident_hold")["ident_hold_s"]


def test_episode_render_accents_come_from_the_table():
    import episode_render as ER
    tokens = SS.load()
    assert ER.accent_rgba(tokens) == (255, 201, 60, 235)   # #FFC93C, the measured accent
