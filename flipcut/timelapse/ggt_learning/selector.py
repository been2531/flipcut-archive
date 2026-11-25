"""Select modules for a beat from selector.yaml + style tokens. No per-beat hardcoding."""
from __future__ import annotations

from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent


def load(path: Path | None = None) -> dict:
    return yaml.safe_load((path or HERE / "selector.yaml").read_text())


def select(table: dict, tags: list[str] | tuple[str, ...] | None,
           flags: dict | None = None) -> list[str]:
    tags = list(tags or [])
    flags = flags or {}
    out: list[str] = list(table.get("always") or [])
    seen = set(out)
    for rule in table.get("rules") or []:
        when = rule.get("when") or {}
        tag = when.get("tag")
        if tag and tag not in tags:
            continue
        ok = True
        for k, v in when.items():
            if k == "tag":
                continue
            if flags.get(k, False) != v:
                ok = False
                break
        if not ok:
            continue
        for m in rule.get("modules") or []:
            if m not in seen:
                out.append(m)
                seen.add(m)
    return out


def has(mods: list[str], name: str) -> bool:
    return name in mods
