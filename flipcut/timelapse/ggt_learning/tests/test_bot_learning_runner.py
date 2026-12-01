"""The one-click bot runner: what it selects, plans, merges and proves.

These tests exist because this pipeline has already shipped twice with a step silently missing
(render not reading the learned JSON; the design grammar left out of the learning pass). So the
runner is held to:

1. the six metadata-only ids are the ones it fetches, and measured ids are skipped;
2. `--dry-run` prints a command for every stage and writes nothing;
3. every one of the 74 rules is either readable from one video or carries a written reason;
4. the merge is idempotent and never touches the 57-video GGT statistics;
5. an id with a six-domain row is promoted to "measured" in the catalog, and the gates stay green;
6. `--skip-download` ends green on the committed data (the SSOT chain without network).
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import build_coggnize_catalog as BCC
import grammar_ssot as GS
import run_bot_learning as RB
import six_domain as SD

HERE = Path(__file__).resolve().parents[1]
SIX_NEW = ["YYW8gmXmQyE", "_NwUL3-o-I8", "WrGEtN6Szm0", "mzgh3y1UpKE", "dVH_1ke1D1g", "8fhTMC5ORcI"]
# The four ids that always carried pixel evidence, and the six the runner had to fetch. These
# are the rule being tested, so they are written here: once inputs/coggnize_measured_extra.json
# lands, the committed data has no metadata-only id left and a test read off it would assert
# nothing (or fail) depending on which data commit is checked out.
BASE_MEASURED = ("OwwIxhPXheI", "sBbMTPhw91U", "LCHCTQCA7YY", "DB7JrTfqbpE")
PRE_MERGE_CATALOG = list(BASE_MEASURED) + SIX_NEW
# learned_coverage.json as it stood with only the four baseline ids audited: no id folded in yet,
# their pooled Coggnize transition counts, and the 4-video red-fill share (3 of 4 = 0.75).
COGGNIZE_BASELINE = {"n_cog_audited": len(BASE_MEASURED), "red_fill_video_share_cog": 0.75,
                     "transitions_coggnize": {"whip_pan": 9, "flash": 4, "hold_or_glide": 12,
                                              "cut": 20}}


def _args(**kw) -> SimpleNamespace:
    base = dict(ids=[], ids_file=[], mp4_dir=[], audit_dir=str(HERE / "bot_learning_out" / "audit"),
                force=False, yt_clients=list(RB.DEFAULT_CLIENTS), cookies=None,
                cookies_from_browser=None, yt_extra=[], channel=None, channel_limit=5,
                sample_fps=2.0, width=360, height=640, mode="skip-download", skip_tests=True,
                skip_extract=False)
    base.update(kw)
    return SimpleNamespace(**base)


def _metadata_only_base(monkeypatch) -> None:
    """Put the runner back on the day the six ids were still metadata-only."""
    monkeypatch.setattr(RB, "catalog_ids", lambda: list(PRE_MERGE_CATALOG))
    monkeypatch.setattr(RB, "_measured_ids", lambda: set(BASE_MEASURED))
    monkeypatch.setattr(RB, "_search_mp4_dirs", lambda: [])


def _pre_merge_coverage() -> dict:
    """The committed coverage doc with the six-id merge not folded in yet."""
    base = json.loads((HERE / "learned_coverage.json").read_text())
    base.pop("coggnize_measured", None)
    base["n_cog_audited"] = COGGNIZE_BASELINE["n_cog_audited"]
    base["region"]["red_fill_video_share_cog"] = COGGNIZE_BASELINE["red_fill_video_share_cog"]
    base["transitions"]["coggnize"] = dict(COGGNIZE_BASELINE["transitions_coggnize"])
    return base


def test_targets_are_the_metadata_only_ids(tmp_path, monkeypatch):
    _metadata_only_base(monkeypatch)
    t = RB.select_targets(_args(audit_dir=str(tmp_path)))
    todo = [r["id"] for r in t["todo"]]
    for vid in SIX_NEW:
        assert vid in todo, f"{vid} must be fetched: it has no pixel evidence yet"
    assert not set(todo) & set(BASE_MEASURED), "an id with pixel evidence is never re-fetched"
    # an id whose per-video record already exists is skipped, not re-downloaded. Built here
    # instead of read off whatever a previous run left behind, so a clean clone tests the rule.
    (tmp_path / "per_video").mkdir()
    (tmp_path / "per_video" / f"{SIX_NEW[0]}.json").write_text("{}")
    again = RB.select_targets(_args(audit_dir=str(tmp_path)))
    assert SIX_NEW[0] in [r["id"] for r in again["skipped"]], again["skipped"]
    assert SIX_NEW[0] not in [r["id"] for r in again["todo"]]


def test_dry_run_plans_every_stage_and_writes_nothing(capsys, tmp_path, monkeypatch):
    _metadata_only_base(monkeypatch)
    out_dir = HERE / "bot_learning_out"
    before = sorted(p.name for p in out_dir.glob("*")) if out_dir.exists() else []
    rc = RB.main(["--dry-run", "--audit-dir", str(tmp_path / "audit"),
                  "--mp4-dir", str(tmp_path / "mp4")])
    out = capsys.readouterr().out
    assert rc == 0
    assert "DRY-RUN OK" in out
    for vid in SIX_NEW:
        assert f"--output {out_dir / 'mp4' / (vid + '.%(ext)s')}" in out
    for needle in ("[S1] 수집 대상", "[S2] 6대 영역 추출", "[S3] 병합", "[S4] 재빌드", "[S5] 보고서",
                   "build_coggnize_catalog.py", "build_learned_grammar.py",
                   "grammar_checklist.py --check", "tests/test_grammar_ssot.py"):
        assert needle in out, needle
    after = sorted(p.name for p in out_dir.glob("*")) if out_dir.exists() else []
    assert after == before, "dry-run wrote into the workspace"


def test_every_rule_is_mapped_or_reasoned():
    doms = SD.rule_domains()
    assert sum(len(v) for v in doms.values()) == 74
    for rid in (r for v in doms.values() for r in v):
        assert rid in SD.PER_VIDEO, f"{rid} has no entry in the six-domain map"
        reader, note = SD.PER_VIDEO[rid]
        if reader is None:
            assert note and len(note) > 12, f"{rid}: an unmeasured rule needs a real reason"
    rep = SD.rule_report()
    assert rep["per_video_measurable"] >= 35
    assert rep["rules_total"] == 74


def _fake_row(vid: str, transitions=None, red_fill=0.5) -> dict:
    return {"id": vid, "measured_on": "2026-12-01 00:00:00 KST", "mp4": f"{vid}.mp4",
            "duration_s": 30.0, "sample_fps": 2.0, "n_shots": 12,
            "transitions": transitions or {"cut": 8, "zoom_through": 2},
            "region_freq": {"red_fill": red_fill},
            "audio": {"ok": True, "speech_frac": 0.4, "sfx_events_per_10s": 10.0},
            "typography": {"caption_px_p50": 60.0, "place_name_px_p50": 44.0, "accent_hex": "#FFC93C",
                           "max_labels_on_screen": 3},
            "safe_zone": {"header_ink_p90": 0.01, "bottom_ui_ink_p50": 0.02},
            "palette": {"ocean_hex": "#123A46", "land_hex": "#5A5A3A", "vignette_p50": 0.9},
            "six_domain": {d: {"n_measured": 3, "values": {}} for d in SD.DOMAINS}}


def test_merge_is_idempotent_and_keeps_ggt_stats():
    base = _pre_merge_coverage()
    rows = [_fake_row("YYW8gmXmQyE"), _fake_row("_NwUL3-o-I8", red_fill=0.0)]
    once, rep1 = SD.merge_learned_coverage(base, rows)
    twice, rep2 = SD.merge_learned_coverage(once, rows)
    assert rep1["ids_added"] == ["YYW8gmXmQyE", "_NwUL3-o-I8"]
    assert rep2["ids_added"] == [], "a second run must not add the same ids again"
    assert twice["n_cog_audited"] == once["n_cog_audited"] == base["n_cog_audited"] + 2
    for key in ("n_ggt_audited", "region", "audio", "color", "typography_motion", "motion", "fx"):
        # pooled statistics are copied through untouched (the region dict is mutated only in
        # the one coggnize-scoped field)
        if key == "region":
            assert {k: v for k, v in once[key].items() if not k.startswith("red_fill_video_share_cog")} \
                == {k: v for k, v in base[key].items() if not k.startswith("red_fill_video_share_cog")}
        else:
            assert once[key] == base[key], key
    # transition counts are additive
    assert once["transitions"]["coggnize"]["cut"] == base["transitions"]["coggnize"].get("cut", 0) + 16
    assert "pooled" in rep1["fields"]


def test_zero_red_fill_video_does_not_raise_the_cog_share():
    base = _pre_merge_coverage()
    before = float(base["region"]["red_fill_video_share_cog"])
    merged, _ = SD.merge_learned_coverage(base, [_fake_row("mzgh3y1UpKE", red_fill=0.0)])
    assert float(merged["region"]["red_fill_video_share_cog"]) <= before


def test_promotion_roundtrip_keeps_gates_green(tmp_path, monkeypatch):
    extra = tmp_path / "coggnize_measured_extra.json"
    extra.write_text(json.dumps({"schema": SD.SCHEMA, "videos": [_fake_row("YYW8gmXmQyE")]}))
    monkeypatch.setattr(BCC, "EXTRA", extra)
    cat = BCC.build()
    assert cat["coverage"]["n_measured"] == 5
    assert cat["coverage"]["n_metadata_only"] == 5
    assert "YYW8gmXmQyE" in cat["coverage"]["measured_ids"]
    row = next(r for r in cat["videos"] if r["id"] == "YYW8gmXmQyE")
    assert row["measured_in"] == "inputs/coggnize_measured_extra.json"
    assert row["measured_rules"] > 0
    assert "5 of the 10" in cat["coverage"]["limitation"]
    # the metadata-only promise still holds: promoted ids are gone from that list
    assert "YYW8gmXmQyE" not in cat["coverage"]["metadata_only_ids"]


def test_preflight_accepts_a_cookies_browser_argument():
    """S0 must not die on its own argument list (add() takes 4-5, the call passed 6)."""
    ok = RB.preflight(_args(mode="full", skip_tests=False, skip_extract=False,
                            cookies_from_browser="chrome"))
    row = {c["name"]: c for c in ok["checks"]}["cookies-browser"]
    assert row["ok"] is True and row["needed"] is True and row["detail"] == "chrome"
    bad = RB.preflight(_args(mode="full", skip_tests=False, skip_extract=False,
                             cookies_from_browser="netscape"))
    row = {c["name"]: c for c in bad["checks"]}["cookies-browser"]
    assert row["ok"] is False, "an unknown browser name must stop the run at preflight"
    assert bad["ok"] is False


def test_skip_download_ends_green(tmp_path):
    out = tmp_path / "out"
    rc = RB.main(["--skip-download", "--skip-tests", "--out", str(out)])
    assert rc == 0
    md = (out / "SUMMARY.md").read_text()
    assert "MISSING 0" in md
    assert "74" in md and "20" in md
    summary = json.loads((out / "summary.json").read_text())
    assert summary["ok"] is True
    assert summary["rebuild"]["gates"]["coverage"]["ok"] is True
