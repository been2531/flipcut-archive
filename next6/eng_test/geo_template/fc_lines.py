"""Load lines.json skipping metadata keys (locked flag)."""
import json
import re

_LINE_KEY = re.compile(r"^L\d", re.I)
_SKIP = frozenset(("locked", "_meta", "_doc"))


def load_lines(path):
    raw = json.load(open(path))
    locked = bool(raw.get("locked"))
    lines = {k: v for k, v in raw.items() if k not in _SKIP and _LINE_KEY.match(k) and isinstance(v, str)}
    return locked, lines


def dump_lines(path, lines, locked=None):
    out = dict(lines)
    if locked is not None:
        out["locked"] = bool(locked)
    json.dump(out, open(path, "w"), indent=1, ensure_ascii=False)
