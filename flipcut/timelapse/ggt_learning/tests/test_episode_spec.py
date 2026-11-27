"""Episode spec + runner contract.

What is pinned here:
  * both shipped specs validate, and a broken spec is reported with the offending key
  * every op an episode can use exists in the runner (spec is data, but not free-form)
  * the scene the spec produces is deterministic and feeds camera_planner without AI
  * the camera plan for both episodes passes its own QC (holds/glide/zoom bounds)
  * no generic English type tag reaches the label layer (qc_generic_tags)
  * the Red Sea episode no longer lives in render_full_episode.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest
import yaml

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import camera_planner as CP  # noqa: E402
import episode_render as EP  # noqa: E402
import qc_generic_tags as QGT  # noqa: E402
import style_system as SS  # noqa: E402
import modules as MOD  # noqa: E402
import selector as SEL  # noqa: E402

SPECS = sorted((HERE / "episodes").glob("*.yaml"))


def test_specs_present():
    ids = {p.stem for p in SPECS}
    assert {"red_sea", "panama_canal"} <= ids


@pytest.mark.parametrize("path", SPECS, ids=lambda p: p.stem)
def test_spec_validates(path):
    spec = EP.load_spec(path)
    assert spec["id"] == path.stem
    assert len(spec["beats"]) >= 2
    for beat in spec["beats"]:
        assert beat["narration"].strip()
        assert beat["ops"], f"{beat['id']} has no ops"


def test_broken_spec_reports_the_key(tmp_path):
    doc = yaml.safe_load((HERE / "episodes" / "red_sea.yaml").read_text())
    doc["beats"][3].pop("narration")
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(doc))
    with pytest.raises(EP.SpecError) as exc:
        EP.load_spec(bad)
    assert "narration" in str(exc.value)


def test_unknown_op_is_rejected(tmp_path):
    doc = yaml.safe_load((HERE / "episodes" / "red_sea.yaml").read_text())
    doc["beats"][0]["ops"][0]["op"] = "sparkle"
    bad = tmp_path / "bad.yaml"
    bad.write_text(yaml.safe_dump(doc))
    # keep the timing next to the copied spec so the unknown op is the only problem
    (tmp_path / doc["timing"]).write_text((HERE / "episodes" / doc["timing"]).read_text())
    with pytest.raises(EP.SpecError) as exc:
        EP.load_spec(bad)
    assert "unknown op 'sparkle'" in str(exc.value)


def test_every_op_used_by_specs_is_implemented():
    used = set()
    for path in SPECS:
        for beat in yaml.safe_load(path.read_text())["beats"]:
            for op in beat["ops"]:
                used.add(op["op"])
    assert used <= set(EP.OPS), f"missing handlers: {used - set(EP.OPS)}"


def test_scene_is_deterministic():
    spec = EP.load_spec(HERE / "episodes" / "red_sea.yaml")
    timing = EP.load_timing(spec, HERE / "ggt_learning_test_output" / "ep_spec_test")
    a = EP.staging_spec(spec, timing)
    b = EP.staging_spec(spec, timing)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    presets = json.loads((HERE / "geoglobetales_presets.json").read_text())
    pa = CP.build_event_camera_plan(a, presets)
    pb = CP.build_event_camera_plan(b, presets)
    assert [(s.t0, s.t1, s.kind, s.reason) for s in pa.segments] == \
           [(s.t0, s.t1, s.kind, s.reason) for s in pb.segments]


@pytest.mark.parametrize("path", SPECS, ids=lambda p: p.stem)
def test_camera_plan_passes_qc(path):
    spec = EP.load_spec(path)
    timing = EP.load_timing(spec, HERE / "ggt_learning_test_output" / "ep_spec_test")
    presets = json.loads((HERE / "geoglobetales_presets.json").read_text())
    scene = EP.staging_spec(spec, timing)
    tokens = SS.load()
    plan = CP.build_event_camera_plan(scene, presets)
    plan = MOD.IdentZoom(tokens).overlay(plan, scene)
    qc = CP.validate_plan(plan, scene, presets)
    assert qc["passed"], qc["violations"]


def test_timing_file_matches_narration():
    for path in SPECS:
        spec = EP.load_spec(path)
        timing = json.loads((path.parent / spec["timing"]).read_text())
        assert timing["lines"] == [b["narration"] for b in spec["beats"]]
        assert len(timing["beat_starts"]) == len(spec["beats"])


def test_no_generic_type_tags_in_spec_labels():
    """Labels and numbers come from the script; a bare MISSILE / DRONE / SHIP tag is a defect."""
    rows = []
    for path in SPECS:
        for beat in yaml.safe_load(path.read_text())["beats"]:
            for op in beat["ops"]:
                if op["op"] == "number":
                    rows.append({"text": op["text"]})
                for key in ("label",):
                    if isinstance(op.get(key), dict):
                        rows.append({"text": op[key]["text"]})
                if op["op"] == "label":
                    rows.append({"text": op["text"]})
    ev = QGT.evaluate(rows)
    assert ev["pass"], ev["hits"]


def test_selector_gives_every_beat_modules():
    sel = SEL.load()
    for path in SPECS:
        for beat in yaml.safe_load(path.read_text())["beats"]:
            mods = SEL.select(sel, beat.get("tags") or [], flags={}, context={"beat_type": beat["type"]})
            assert mods, f"{path.stem}/{beat['id']} selected no module"


def test_red_sea_staging_left_the_wrapper():
    """The wrapper must stay a wrapper: no ship/wake/strike staging, no Red Sea coordinates."""
    src = (HERE / "render_full_episode.py").read_text()
    for needle in ("paste_ship_with_wake", "43.40", "GALAXY", "b05_attacks", "def build_scene_spec"):
        assert needle not in src, f"render_full_episode.py still carries {needle!r}"
    assert "episodes" in src and "episode_render" in src


def test_episode_spec_has_no_absolute_paths():
    for path in SPECS:
        raw = path.read_text()
        assert "/workspace/" not in raw
        assert "/home/" not in raw
