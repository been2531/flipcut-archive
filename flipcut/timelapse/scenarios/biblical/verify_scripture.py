#!/usr/bin/env python3
"""Verify every scripture_ref used by the biblical scenario queue.

Calls the same public-domain KJV lookup the fact bank used (bible-api.com,
BIB-S01) once per reference, and writes the resolved reference + first verse
text to `_scripture_cache.json`. `validate_scenarios.py` then checks the queue
offline against that cache, so the evidence is fixed and the validator needs no
network.

  python3 verify_scripture.py            # missing refs only
  python3 verify_scripture.py --refresh  # re-fetch everything
"""
from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE = HERE / "_scripture_cache.json"
API = "https://bible-api.com/{}?translation=kjv"

# bible-api asks clients to stay under ~15 requests / 30 s.
DELAY = 2.2


def collect() -> list[str]:
    refs: list[str] = []
    for p in sorted(HERE.glob("[0-9][0-9]_*.json")):
        doc = json.loads(p.read_text())
        for cut in doc["cuts"]:
            for r in cut.get("scripture_refs", []):
                if r not in refs:
                    refs.append(r)
    return refs


def fetch(ref: str) -> dict:
    url = API.format(urllib.parse.quote(ref))
    req = urllib.request.Request(url, headers={"User-Agent": "flipcut-scenario-verify/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read().decode("utf-8"))
    text = (d.get("text") or "").replace("\n", " ").strip()
    return {
        "reference": d.get("reference"),
        "verse_count": d.get("verse_count", len(d.get("verses") or [])),
        "first_verse": (text.split(".")[0] + ".") if text else "",
        "text_head": text[:180],
    }


def main() -> int:
    refresh = "--refresh" in sys.argv
    cache: dict = {}
    if CACHE.is_file() and not refresh:
        cache = json.loads(CACHE.read_text()).get("refs", {})
    refs = collect()
    todo = [r for r in refs if r not in cache]
    print(f"{len(refs)} refs in queue · {len(todo)} to fetch")
    bad = []
    for i, ref in enumerate(todo, 1):
        try:
            cache[ref] = fetch(ref)
            print(f"  [{i}/{len(todo)}] {ref:24s} -> {cache[ref]['reference']}"
                  f"  ({cache[ref]['verse_count']}v)")
        except Exception as e:                                        # noqa: BLE001
            bad.append((ref, str(e)))
            print(f"  [{i}/{len(todo)}] {ref:24s} FAILED {e}")
        time.sleep(DELAY)
    doc = {
        "source": "bible-api.com (KJV, public domain) — same service as fact_bank BIB-S01",
        "retrieved": time.strftime("%Y-%m-%d"),
        "count": len(cache),
        "refs": dict(sorted(cache.items())),
    }
    CACHE.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n")
    print(f"wrote {CACHE} ({len(cache)} refs)")
    if bad:
        print(f"FAILED {len(bad)}: {bad}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
