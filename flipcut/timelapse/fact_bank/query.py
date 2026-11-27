#!/usr/bin/env python3
"""fact_bank 조회 CLI — 파이프라인/스크립트에서 팩트를 꺼내 쓴다.

    python3 query.py --list
    python3 query.py --episode exodus
    python3 query.py --status debated --bank biblical
    python3 query.py --tag subtitle --episode five_empires
    python3 query.py --search 메르넵타
    python3 query.py --json --episode hormuz
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = {
    "biblical": "biblical_facts.json",
    "historical": "historical_wars_facts.json",
    "modern": "modern_geo_facts.json",
}


def load(banks=None):
    out = {}
    for key, fname in FILES.items():
        if banks and key not in banks:
            continue
        p = HERE / fname
        if p.exists():
            out[key] = json.loads(p.read_text(encoding="utf-8"))
    return out


def iter_facts(banks):
    for key, bank in banks.items():
        for ep in bank["episodes"]:
            for f in ep["facts"]:
                yield key, bank, ep, f


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", choices=list(FILES), action="append")
    ap.add_argument("--episode")
    ap.add_argument("--status")
    ap.add_argument("--tag", choices=["claim", "value", "subtitle", "narration", "caution", "sources"])
    ap.add_argument("--search")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    banks = load(set(a.bank) if a.bank else None)
    if not banks:
        print("no bank files", file=sys.stderr)
        return 1

    if a.list:
        print(f"{'bank':10} {'episode':24} {'period':24} facts")
        for key, bank in banks.items():
            for ep in bank["episodes"]:
                print(f"{key:10} {ep['id']:24} {ep['period_ko'][:22]:24} {len(ep['facts'])}")
        return 0

    eps = [(k, b, e) for k, b in banks.items() for e in b["episodes"]]
    if a.episode:
        eps = [(k, b, e) for k, b, e in eps if e["id"] == a.episode]
        if not eps:
            print(f"episode not found: {a.episode}", file=sys.stderr)
            return 2

    if a.json:
        payload = []
        for key, bank, ep in eps:
            facts = [f for f in ep["facts"]
                     if (not a.status or f["status"] == a.status)
                     and (not a.search or a.search in json.dumps(f, ensure_ascii=False))]
            payload.append({**ep, "bank": key, "facts": facts,
                            "sources": {sid: bank["sources"][sid]
                                        for f in facts for sid in f["sources"]}})
        print(json.dumps(payload, ensure_ascii=False, indent=1))
        return 0

    for key, bank, ep in eps:
        print(f"## [{key}] {ep['title_ko']}  ({ep['period_ko']})")
        print(f"   {ep['hook_ko']}")
        for f in ep["facts"]:
            if a.status and f["status"] != a.status:
                continue
            if a.search and a.search not in json.dumps(f, ensure_ascii=False):
                continue
            print(f"\n- {f['id']}  [{f['status']}]  {f['claim_ko']}")
            if f.get("value_ko"):
                print(f"  값: {f['value_ko']}")
            if a.tag:
                field = {"claim": "claim_ko", "value": "value_ko", "subtitle": "subtitle_ko",
                         "narration": "narration_ko", "caution": "caution_ko"}.get(a.tag)
                if field:
                    print(f"  {a.tag}: {f.get(field, '')}")
                elif a.tag == "sources":
                    for sid in f["sources"]:
                        s = bank["sources"][sid]
                        print(f"  {sid}: {s['publisher']} — {s['title']} <{s['url']}>")
            elif f.get("subtitle_ko"):
                print(f"  자막: {f['subtitle_ko']}")
            if f.get("caution_ko"):
                print(f"  주의: {f['caution_ko']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
