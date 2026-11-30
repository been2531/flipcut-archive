#!/usr/bin/env python3
"""Single source of truth for the learned grammar table (learned_grammar.json).

One loader for three consumers:

  * renderers (``episode_render.py`` / ``comp.py`` and the modules under them) take the
    tokens they draw from ``grammar_tokens()``;
  * QC (``qc_grammar.py``) takes the same rule values, so a gate and the drawing code can
    never disagree about what the reference looks like;
  * ``learned_audit`` (G-LEARN-USED) sees the reads, so a rule nobody draws is reported
    instead of quietly counting as "learned".

``consumer`` in the table is ``module.symbol``. ``missing_consumers()`` checks that the
module file exists and mentions the symbol; the runtime half (did the value get used) is
``learned_audit``.
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLE = "learned_grammar.json"

# Rules whose value is a family object rather than a scalar can still be read by path.
GATES = ("FAIL", "WARN", "SKIP")
NOT_EVIDENCE = ("proposal", "unmeasured", "token")


def load(root: Path | None = None) -> dict:
    root = Path(root) if root else HERE
    p = root / TABLE
    if not p.exists():
        raise FileNotFoundError(p)
    return json.loads(p.read_text())


def tracked(root: Path | None = None) -> dict:
    """The table as a ``learned_audit`` tracked mapping (call after audit.reset())."""
    import learned_audit as LA
    return LA.track("learned_grammar", load(root))


def rule(table: dict, rule_id: str) -> dict:
    fam = rule_id.split(".")[0]
    try:
        return table["families"][fam]["rules"][rule_id]
    except KeyError as e:
        raise KeyError(f"unknown grammar rule: {rule_id}") from e


def value(table: dict, rule_id: str, default=None):
    try:
        return rule(table, rule_id)["value"]
    except KeyError:
        return default


def rules(table: dict) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for fam in table["families"].values():
        out.update(fam["rules"])
    return out


def gating(table: dict, gate: str) -> dict[str, dict]:
    """Rules that may actually fail a render: the requested gate, backed by evidence."""
    return {rid: r for rid, r in rules(table).items()
            if r["gate"] == gate and r["provenance"] not in NOT_EVIDENCE}


def grammar_tokens(table: dict | None = None) -> dict:
    """Flat token bag for renderers: ``grammar_tokens()["visual.typography.accent_hex"]``."""
    table = table or load()
    return {rid: r["value"] for rid, r in rules(table).items()}


def _module_file(name: str) -> Path | None:
    """Resolve a consumer module name to a file in this package."""
    cand = HERE / f"{name.split('.')[0]}.py"
    if cand.exists():
        return cand
    # allow dotted sub-package paths (e.g. ``flipcut.timelapse...``) by last component
    for p in HERE.rglob(f"{name.split('.')[0]}.py"):
        return p
    return None


def missing_consumers(table: dict | None = None) -> list[str]:
    """Rules whose declared ``module.symbol`` consumer cannot be found in the source."""
    table = table or load()
    out = []
    for rid, r in rules(table).items():
        consumer = r.get("consumer") or ""
        if not consumer:
            out.append(f"{rid}: no consumer declared")
            continue
        mod, _, sym = consumer.partition(".")
        f = _module_file(mod)
        if f is None:
            out.append(f"{rid}: module {mod} not found")
            continue
        src = f.read_text()
        head = sym.split("(")[0].split(".")[0]
        if head and head not in src:
            out.append(f"{rid}: {mod} does not mention {head}")
    return out


def coverage_check(table: dict | None = None) -> dict:
    """The brief's coverage promise: 57 GGT audited + 10 Coggnize catalogued."""
    table = table or load()
    cov = table.get("coverage") or {}
    ggt = cov.get("ggt") or {}
    cog = cov.get("coggnize") or {}
    problems = []
    if ggt.get("n_audited") != 57:
        problems.append(f"ggt n_audited={ggt.get('n_audited')} (expected 57)")
    if cog.get("n_catalog") != 10:
        problems.append(f"coggnize n_catalog={cog.get('n_catalog')} (expected 10)")
    if cog.get("n_measured", 0) + cog.get("n_metadata_only", 0) != cog.get("n_catalog"):
        problems.append("coggnize measured + metadata_only != catalog")
    if len(cog.get("measured_ids") or []) != cog.get("n_measured"):
        problems.append("coggnize measured_ids length mismatch")
    return {"ok": not problems, "problems": problems,
            "ggt_audited": ggt.get("n_audited"), "cog_catalog": cog.get("n_catalog"),
            "cog_measured": cog.get("n_measured")}


if __name__ == "__main__":
    t = load()
    print(json.dumps({"rules": len(rules(t)), "counts": t.get("counts"),
                      "coverage": coverage_check(t),
                      "missing_consumers": missing_consumers(t)[:8]},
                     ensure_ascii=False, indent=1))
