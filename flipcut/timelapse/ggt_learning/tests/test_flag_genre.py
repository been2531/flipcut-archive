#!/usr/bin/env python3
"""The genre gate: does this playlist's measured corpus use flags at all?

`flag_representation_rules.json` carries two independent facts:

  1. ``genre_gate`` - whether the playlist's reference corpus draws flags (measured:
     modern_geo = no, historical_war = yes; anything else = unmeasured, so no flag).
  2. ``thresholds`` - which flag FORM a country gets (fill vs badge) inside a flag playlist.

These tests keep them apart, keep the episodes free of hand-placed flags, and keep the renderer
and the QC obeying the gate instead of a spec op.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

import ggt_flag_rules as FRG
import qc_grammar as QG

PKG = Path(__file__).resolve().parents[1]
EPISODES = PKG / "episodes"

BIG = {"area_px2": 311836, "min_side_px": 584}      # Yemen at b06, the measured fill case
SMALL = {"area_px2": 38007, "min_side_px": 239}     # Djibouti at b06, the measured badge case


def test_genre_gate_is_committed_with_its_measurement():
    doc = json.loads((PKG / "flag_representation_rules.json").read_text())
    gate = doc["genre_gate"]
    assert gate["playlists"]["modern_geo"]["flags"] == "omit"
    assert gate["playlists"]["modern_geo"]["reason"] == "genre_omits_flags"
    assert gate["playlists"]["historical_war"]["flags"] == "allow"
    ev = gate["playlists"]["modern_geo"]["evidence"]
    assert ev and all((PKG / e["file"]).exists() for e in ev)
    # The evidence really says it, in the measured artifact itself.
    visual = json.loads((PKG / "ggt_flag_callout_visual.json").read_text())
    assert "No flag" in visual["flags"]["modern_geo_route"]
    assert visual["red_sea_v5_policy"]["flags"] == "omit entirely"
    # An unmeasured playlist must not invent a flag.
    assert gate["default"]["flags"] == "omit"
    assert gate["default"]["provenance"] == "unmeasured"


def test_genre_gate_lookup():
    assert FRG.flags_allowed("modern_geo") is False
    assert FRG.flags_allowed("historical_war") is True
    assert FRG.flags_allowed("biblical") is False        # measured nothing -> no flag
    assert FRG.flags_allowed(None) is False
    g = FRG.genre_gate("modern_geo")
    assert g["matched"] is True and g["playlist"] == "modern_geo"
    assert FRG.genre_gate("biblical")["matched"] is False


def test_modern_geo_omits_flags_whatever_the_country_size():
    for meas in (BIG, SMALL, {"area_px2": 10 ** 7, "min_side_px": 3000}):
        d = FRG.decide(meas, playlist="modern_geo")
        assert d["mode"] == "none", d
        assert d["reason"] == "genre_omits_flags"
        # the size rule is not consulted at all: no fill/badge mode ever comes back
        assert d["mode"] not in ("territory_flag_fill", "floating_flag_card")
        # ... and the episode pin says the same
        e = FRG.decide_episode([dict(meas, t=1.0)], playlist="modern_geo", subject=True)
        assert e["mode"] == "none" and e["reason"] == "genre_omits_flags"


def test_a_flag_playlist_still_uses_the_size_rule():
    assert FRG.decide(BIG, playlist="historical_war")["mode"] == "territory_flag_fill"
    assert FRG.decide(SMALL, playlist="historical_war")["mode"] == "floating_flag_card"
    assert FRG.decide(BIG, playlist="historical_war", remote=True)["mode"] == "floating_flag_card"
    # the episode's own subject country is filled even when the wide shot makes it small
    e = FRG.decide_episode([dict(SMALL, t=1.0)], playlist="historical_war", subject=True)
    assert e["mode"] == "territory_flag_fill" and e["reason"] == "episode_subject_country"
    # unmeasured playlist: no flag, even for a huge subject country
    e = FRG.decide_episode([dict(BIG, t=1.0)], playlist="biblical", subject=True)
    assert e["mode"] == "none" and e["reason"] == "genre_unmeasured_omits_flags"


def test_no_episode_hand_places_flags_outside_a_flag_playlist():
    """A modern_geo episode names its countries; a flag op there is a spec bug, not a style."""
    offenders = []
    for p in sorted(EPISODES.glob("*.yaml")):
        spec = yaml.safe_load(p.read_text())
        if FRG.flags_allowed(spec.get("playlist")):
            continue
        for beat in spec.get("beats") or []:
            for op in beat.get("ops") or []:
                if op.get("op") == "micro_flag" or op.get("flag"):
                    offenders.append(f"{p.name}:{beat.get('id')}:{op.get('op')}")
    assert offenders == [], offenders


def test_hatch_is_the_one_flag_branch_mode_modern_geo_keeps():
    """A state of the ground (the Houthi pocket) is still drawn - as a hatch, never a flag."""
    spec = yaml.safe_load((EPISODES / "red_sea.yaml").read_text())
    kinds = [op.get("op") for beat in spec["beats"] for op in beat.get("ops") or []]
    assert "hatch_zone" in kinds
    assert "micro_flag" not in kinds


class _Plan:
    def evaluate(self, t):
        return (43.0, 12.5, 8.0, 0.0)


class _PinStub:
    """Just enough of EpisodeRenderer for _pin_episode_flags: spec, timing, plan, polygons."""

    def __init__(self, playlist: str, ops: list[dict]):
        self.spec = {"playlist": playlist, "beats": [{"id": "b01", "ops": ops}]}
        self.timing = {"beat_starts": [0.0], "beat_ends": [3.0]}
        self.plan = _Plan()

    def country_polys(self, name):
        return [[(41.0, 11.0), (45.0, 11.0), (45.0, 15.0), (41.0, 15.0)]]


def _pin(playlist: str, ops: list[dict]) -> dict:
    import episode_render as ER
    stub = _PinStub(playlist, ops)
    ER.EpisodeRenderer._pin_episode_flags(stub)
    return stub.flag_modes


def test_renderer_refuses_a_flag_op_in_a_modern_geo_spec():
    """A stale YAML cannot beat the measured genre: the pin comes back mode='none'."""
    modes = _pin("modern_geo", [{"op": "fill", "country": "Yemen", "flag": "YE",
                                 "subject": True, "at_frac": 0.1}])
    assert modes["Yemen"]["mode"] == "none"
    assert modes["Yemen"]["reason"] == "genre_omits_flags"
    assert modes["Yemen"]["genre"] == "modern_geo"


def test_renderer_pins_a_fill_in_a_flag_playlist():
    modes = _pin("historical_war", [{"op": "fill", "country": "Yemen", "flag": "YE",
                                     "subject": True, "at_frac": 0.1}])
    assert modes["Yemen"]["mode"] == "territory_flag_fill"


def test_qc_fails_when_a_flag_reaches_a_modern_geo_frame():
    import grammar_ssot as GS
    table = GS.load()
    subject = {"ggt": {"flag_genre": FRG.genre_gate("modern_geo"),
                      "flag_modes": [{"country": "Yemen", "mode": "territory_flag_fill",
                                      "grammar_ok": True}]}}
    res = QG.check_ggt_callout(table, subject)
    rows = {r["part"]: r for r in res.get("value") or []}
    assert rows["flag_genre"]["ok"] is False
    assert res["status"] == "FAIL"

    # nothing drawn in a modern_geo episode is the compliant case
    ok = {"ggt": {"flag_genre": FRG.genre_gate("modern_geo"), "flag_modes": []}}
    res2 = QG.check_ggt_callout(table, ok)
    rows2 = {r["part"]: r for r in res2.get("value") or []}
    assert rows2["flag_genre"]["ok"] is True
    assert res2["status"] != "FAIL"
