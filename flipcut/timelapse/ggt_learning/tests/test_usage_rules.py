from __future__ import annotations

import json
from pathlib import Path

import selector as SEL
import learn_usage_rules as L


def test_rules_for_compare_drops_volatile_fields():
    a = {"schema": "x", "generated_at": "now", "holdout": {"tp": 1}, "modules": {"ident_zoom": {"ggt_used": 3}}}
    b = {"schema": "x", "generated_at": "later", "holdout": {"tp": 9}, "modules": {"ident_zoom": {"ggt_used": 3}}}
    assert L.rules_for_compare(a) == L.rules_for_compare(b)


def test_words_to_lines_and_mention_class():
    words = [{"t": 1.0, "w": "firing"}, {"t": 1.2, "w": "missiles"},
             {"t": 1.4, "w": "and"}, {"t": 1.5, "w": "drones"},
             {"t": 5.0, "w": "the"}, {"t": 5.2, "w": "Galaxy"}, {"t": 5.4, "w": "Leader"}]
    lines = L.words_to_lines(words)
    assert len(lines) == 2
    assert "missile" in L.mention_class(lines[0]["text"])
    assert "drone" in L.mention_class(lines[0]["text"])


def test_qc_generic_tags_detects_missile_and_allows_proper_name():
    import qc_generic_tags as Q
    ev = Q.evaluate([{"t": 1, "id": "m", "text": "MISSILE"}, {"t": 2, "id": "g", "text": "GALAXY LEADER"}])
    assert ev["pass"] is False and ev["hits"]
    ev2 = Q.evaluate([{"t": 2, "id": "g", "text": "GALAXY LEADER"}])
    assert ev2["pass"] is True


def test_qc_ident_zoom_line_timing():
    import qc_ident_zoom as Z
    side = {"ops": [{
        "asset_id": "missile", "beat_id": "b05",
        "t0": 20.1, "t_hold0": 20.8, "t_hold1": 21.6, "t1": 22.0,
        "line_t0": 20.0, "line_t1": 26.0, "target_px": 180,
    }]}
    ev = Z.evaluate(side)
    assert ev["pass"] is True
    side["ops"][0]["t0"] = 10.0  # not on the line
    ev = Z.evaluate(side)
    assert ev["pass"] is False


def test_caption_fingerprint_ignores_id_order():
    ids = ["HA1hs67ThXc", "RFJhzBwVFSs", "sBbMTPhw91U", "missing_id_zzz"]
    assert L.caption_fingerprint(ids) == L.caption_fingerprint(list(reversed(ids)))


def test_rules_diff_reports_fingerprint_mismatch():
    a = {"schema": "x", "caption_fingerprint": "aaa", "generated_at": "t1"}
    b = {"schema": "x", "caption_fingerprint": "bbb", "generated_at": "t2"}
    d = L.rules_diff(a, b)
    assert d and "caption_fingerprint" in d[0]
    assert L.rules_diff(a, {"schema": "x", "caption_fingerprint": "aaa"}) == []


def test_qc_ident_zoom_fails_when_required_missing():
    import qc_ident_zoom as Z
    side = {"ops": [{
        "asset_id": "missile", "beat_id": "b05",
        "t0": 20.1, "t_hold0": 20.8, "t_hold1": 21.6, "t1": 22.0,
        "line_t0": 20.0, "line_t1": 26.0, "target_px": 150,
    }], "required": [
        {"asset_id": "missile", "beat_id": "b05", "reason": "focus"},
        {"asset_id": "drone", "beat_id": "b05", "reason": "focus"},
    ]}
    ev = Z.evaluate(side)
    assert ev["pass"] is False and "drone" in ev["missing"]
    side["ops"].append({
        "asset_id": "drone", "beat_id": "b05",
        "t0": 22.1, "t_hold0": 22.8, "t_hold1": 23.6, "t1": 24.0,
        "line_t0": 20.0, "line_t1": 26.0, "target_px": 110,
    })
    ev = Z.evaluate(side)
    assert ev["pass"] is True and ev["missing"] == []


def test_has_named_referent_and_beat_pos():
    import ident_zoom_model as IZM
    assert IZM.has_named_referent("the Galaxy Leader was hijacked")
    assert IZM.has_named_referent("This is the island of Ireland, home to Ireland")
    assert not IZM.has_named_referent("always, is history. back in the time")
    assert IZM.beat_pos(2.0, 80.0) == "intro"
    assert IZM.beat_pos(40.0, 80.0) == "escalation"
    assert IZM.beat_pos(70.0, 80.0) == "climax"
    assert IZM.shot_class("route_or_corridor") == "route"
    assert IZM.shot_class("battle_or_chokepoint_flash") == "chokepoint"


def test_ident_zoom_tree_predicts_from_features():
    import ident_zoom_model as IZM
    used = [{"t0": 10, "line": "The Celts arrived in Ireland", "beat_type": "establishing_or_other",
             "size_before_px": 90, "quiet_s": 2.0, "duration_s": 80, "used": True, "id": "a"}
            for _ in range(20)]
    unused = [{"t0": 12, "line": "always, is history back in the time", "beat_type": "hook_3step_pullout",
               "size_before_px": 400, "quiet_s": 0.1, "duration_s": 80, "used": False, "id": "a"}
              for _ in range(40)]
    model = IZM.fit_ident_zoom_tree(used, unused)
    assert model["tree"]
    hit = IZM.predict_ident_zoom(model, IZM.features_from_row(used[0], None))
    miss = IZM.predict_ident_zoom(model, IZM.features_from_row(unused[0], None))
    assert hit is True
    assert miss is False


def test_select_keeps_unlearned_yaml_modules():
    """Tu-95 motion is YAML-only (GGT never scored it); learned rules must not drop it."""
    import selector as SEL
    table = SEL.load()
    mods = SEL.select(table, ["modern_geo", "explosion", "moving_asset", "ident_asset", "missile", "drone"],
                      flags={"has_mesh": False, "licensed": False})
    assert "asset_tu95_motion" in mods
    hook = SEL.select(table, ["modern_geo"], flags={"has_mesh": False, "licensed": False})
    assert "asset_tu95_motion" not in hook
