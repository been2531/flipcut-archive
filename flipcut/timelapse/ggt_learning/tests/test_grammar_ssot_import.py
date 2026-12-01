#!/usr/bin/env python3
"""The learned-grammar table and its one loader must ship together (the CI import failure).

PR #26 landed `style_system.py` / `qc_grammar.py` / `episode_render.py` reading
``grammar_ssot`` while the module and its table stayed on another branch, so the render job
died at import time with ``ModuleNotFoundError: No module named 'grammar_ssot'``. These tests
keep the pair committed and loadable from the same directory, and keep every path that imports
the renderer importable.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]


def test_the_loader_and_its_table_are_both_here():
    assert (PKG / "grammar_ssot.py").is_file(), "grammar_ssot.py must live beside its consumers"
    assert (PKG / "learned_grammar.json").is_file(), "the table grammar_ssot reads must be committed"


def test_the_table_loads_and_promises_what_it_claims():
    import grammar_ssot as GS
    t = GS.load()
    assert t["schema"] == "flipcut.learned_grammar/1.0"
    cov = GS.coverage_check(t)
    assert cov["ok"], cov["problems"]
    assert cov["ggt_audited"] == 57 and cov["cog_catalog"] == 10
    rules = GS.rules(t)
    assert len(rules) >= 60
    # Every rule points at an evidence file that is committed. The one exception is the
    # Coggnize catalogue: it is the bot branch's measured artifact (build_coggnize_catalog.py
    # lives on feat/grammar-ssot-bot), so this branch carries no copy of it. Keep the exception
    # explicit and exact - a new missing evidence file must fail this test.
    external = {"coggnize_catalog.json"}
    missing = {r["evidence"]["file"] for r in rules.values()
               if not (PKG / r["evidence"]["file"]).exists()}
    assert missing == external, f"evidence files missing: {sorted(missing - external)}"


def test_the_token_bag_and_the_renderer_import_with_the_table_present():
    import style_system as SS
    tokens = SS.load()
    assert tokens["grammar"] and tokens["accent_hex"]
    import camera_planner as CP     # noqa: F401  (style_system -> grammar_ssot chain)
    import episode_render as ER     # noqa: F401  (the import the CI job actually runs)
    assert "fill" in ER.OPS


def test_module_and_direct_execution_see_the_package_directory():
    """`python3 -m` and a direct script run both resolve grammar_ssot from this directory."""
    for argv in ([sys.executable, "-m", "grammar_ssot"],
                 [sys.executable, str(PKG / "grammar_ssot.py")]):
        r = subprocess.run(argv, cwd=PKG, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, (argv, r.stderr[-800:])
        doc = json.loads(r.stdout)
        assert doc["rules"] >= 60 and doc["coverage"]["ok"] is True
