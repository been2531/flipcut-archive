#!/usr/bin/env python3
"""Runtime consumption audit for the learned tables (G-LEARN-USED).

Why this exists
  The learned tables are generated from measurements and then partly ignored: `historical_look_only`
  and `stem_h` were written by the builder and read by nobody, so a level of "learning" changed
  nothing on screen (request §7.0 / §7.5). A grep for the key name cannot tell a real consumer
  from a string in a comment, and adding one line that reads a key just to silence the check is
  exactly the shortcut the request forbids. So the tables are handed out as tracked mappings:
  a key counts as consumed only when render/QC code takes its *value* out of the mapping.

What counts as consumed
  * ``tracked["key"]`` / ``tracked.get("key")``  -> that key's subtree is consumed
  * ``.items()`` / ``.values()``                 -> every child is consumed (the values are used)
  * ``.keys()``                                  -> nothing (asking for names is not using values)

Declarations
  A table key that no consumer reads is allowed only when the table itself declares who owns it
  (``"consumers": {"per_video": "qc_only", ...}``). The builder writes those declarations, and
  ``build_learned_bot_requests.py --check`` fails when a top-level key has no declaration.

Scope
  The gate runs on the two tables this change connects (`learned_rhythm`, `learned_text_styles`).
  The other learned files keep their current consumers; extending the audit to them is a
  follow-up, and the gate reports that as SKIP-with-reason instead of pretending they pass.
"""
from __future__ import annotations

from typing import Any

ACCESSED: dict[str, set[str]] = {}


def reset() -> None:
    ACCESSED.clear()


def _note(table: str, path: str, key: Any) -> None:
    p = f"{path}.{key}" if path else str(key)
    ACCESSED.setdefault(table, set()).add(p)


class Tracked(dict):
    """A dict that records which keys had their values taken out of it."""

    __slots__ = ("table", "path")

    def __init__(self, table: str, path: str, data: dict):
        super().__init__({k: _wrap(table, f"{path}.{k}" if path else str(k), v)
                          for k, v in (data or {}).items()})
        self.table = table
        self.path = path

    def __getitem__(self, key):
        _note(self.table, self.path, key)
        return dict.__getitem__(self, key)

    def get(self, key, default=None):
        if dict.__contains__(self, key):
            _note(self.table, self.path, key)
        return dict.get(self, key, default)

    def items(self):
        for k in dict.keys(self):
            _note(self.table, self.path, k)
        return dict.items(self)

    def values(self):
        for k in dict.keys(self):
            _note(self.table, self.path, k)
        return dict.values(self)

    def keys(self):
        return dict.keys(self)

    def __repr__(self) -> str:  # keeps debug output readable
        return f"Tracked({self.table}:{self.path or '.'}, {dict.__len__(self)} keys)"


def _wrap(table: str, path: str, value: Any) -> Any:
    if isinstance(value, dict):
        return Tracked(table, path, value)
    return value


def track(table: str, data: dict | None) -> dict:
    """Return ``data`` as a tracked mapping (idempotent, keeps plain dict semantics)."""
    if isinstance(data, Tracked):
        return data
    return Tracked(table, "", data or {})


def leaves(data: Any, prefix: str = "") -> list[str]:
    """Dotted leaf paths of a table (dict branch -> recurse, anything else -> leaf)."""
    out: list[str] = []
    if isinstance(data, dict):
        for k, v in dict.items(data) if isinstance(data, Tracked) else data.items():
            p = f"{prefix}.{k}" if prefix else str(k)
            out.extend(leaves(v, p))
    else:
        out.append(prefix)
    return out


def _covered_by(path: str, allowed: set[str]) -> bool:
    if path in allowed:
        return True
    parts = path.split(".")
    for i in range(1, len(parts)):
        if ".".join(parts[:i]) in allowed:
            return True
    return False


def audit(table: str, data: dict) -> dict:
    """Report which leaf paths were neither read nor declared in the table's ``consumers``."""
    accessed = set(ACCESSED.get(table, set()))
    declared = dict((data.get("consumers") or {})) if isinstance(data, dict) else {}
    declared_paths = {k for k in declared if k != "kind_fields"}
    # ``kind_fields`` declares a field name once for every kind row (px, stem_h, ...), so a leaf
    # whose last segment is declared there is covered wherever it appears.
    field_names = set((declared.get("kind_fields") or {}).keys())
    leaf_paths = leaves(data)
    uncovered = []
    for p in leaf_paths:
        if p == "consumers" or p.startswith("consumers."):
            continue
        if _covered_by(p, accessed) or _covered_by(p, declared_paths):
            continue
        if p.rsplit(".", 1)[-1] in field_names:
            continue
        uncovered.append(p)
    return {
        "table": table,
        "leaves": len(leaf_paths),
        "accessed": len(accessed),
        "declared": sorted(declared_paths),
        "uncovered": sorted(uncovered),
        "consumed_frac": round(1.0 - len(uncovered) / max(1, len(leaf_paths)), 4),
    }


def gate(tables: dict[str, dict]) -> dict:
    """G-LEARN-USED verdict over the given ``{table_id: table_data}``."""
    rows = [audit(name, data) for name, data in tables.items()]
    bad = [r for r in rows if r["uncovered"]]
    return {
        "status": "FAIL" if bad else "PASS",
        "metrics": {"tables": len(rows),
                    "uncovered": sum(len(r["uncovered"]) for r in rows),
                    "detail": [{k: r[k] for k in ("table", "leaves", "accessed", "uncovered")}
                               for r in rows]},
        "detail": ("; ".join(f"{r['table']}: {', '.join(r['uncovered'][:6])}" for r in bad))[:400],
        "denominator": len(rows),
    }
