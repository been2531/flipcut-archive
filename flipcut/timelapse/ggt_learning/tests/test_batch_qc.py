"""Batch QC battery: checklist wiring and a two-case smoke run (no network, cached plates)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import batch_qc as B
import camera_planner as CP
import ggt_env as GE
import qc_checklist as QC

PKG = Path(__file__).resolve().parents[1]


def test_checklist_doc_matches_code():
    doc = (PKG / "QC_CHECKLIST.md").read_text(encoding="utf-8")
    for item in QC.CHECKLIST:
        assert item["id"] in doc, item["id"]
        assert item["criterion"].split(",")[0][:12] in doc or item["title"][:6] in doc


def test_checklist_ids_unique_and_categories_complete():
    ids = [i["id"] for i in QC.CHECKLIST]
    assert len(ids) == len(set(ids))
    cats = {i["cat"] for i in QC.CHECKLIST}
    for need in ("A_script_binding", "B_terrain", "C_assets_linework", "D_captions",
                 "E_camera_motion", "F_audio", "G_zoom", "H_asset_motion", "I_script_flow", "J_pacing"):
        assert need in cats


def test_spec_builds_event_bound_plan():
    presets = json.loads((PKG / "geoglobetales_presets.json").read_text())
    spec = B.build_spec(B.REGIONS[0], B.VARIANTS[1], B.VARIANTS[1][1])
    plan = CP.build_event_camera_plan(spec, presets)
    qc = CP.validate_plan(plan, spec, presets)
    assert plan.segments
    assert all(":" in s.reason or s.reason.endswith("tail_hold") for s in plan.segments)
    assert qc["metrics"]["longest_glide_s"] <= 5.5


def test_border_probe_measures_policy_width():
    probe = B.border_stroke_probe()
    lo, hi = QC.BORDER_PX_BOUNDS
    assert lo <= probe["median_px"] <= hi, probe


def test_batch_runs_two_cases(tmp_path):
    out = tmp_path / "batch"
    rc = B.main(["--out-dir", str(out), "--cases", "2", "--regions", "redsea"])
    assert rc == 0, (out / "BATCH_QC_REPORT.md").read_text()[:800]
    rep = json.loads((out / "batch_qc.json").read_text())
    assert rep["summary"]["cases"] == 2
    assert rep["summary"]["totals"]["FAIL"] == 0
    assert (out / "BATCH_QC_REPORT.md").is_file()
