#!/usr/bin/env python3
"""Build the Coggnize reference catalog used by the grammar tables (10 videos).

Four ids were audited from local MP4s earlier (`learned_coverage.json`, n_cog_audited=4).
The brief asks for six more; this host cannot obtain their pixels (see ``coverage.limitation``),
so the six are catalogued from public metadata only and are marked ``metadata_only``: they may
support title/date/view grammar, never a pixel measurement.

Run:  python3 build_coggnize_catalog.py [--check]
      --check exits 1 when the committed catalog differs (byte-exact regeneration gate).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
META = HERE / "inputs" / "coggnize_catalog_meta.json"
CHANNEL_PRESETS = HERE / "channel_presets" / "coggnize_presets.json"
COVERAGE = HERE / "learned_coverage.json"
# Written by run_bot_learning.py on a host that can fetch the MP4s (the Grok bot PC):
# per-video six-domain measurements. Its presence promotes a catalogued id to "measured".
EXTRA = HERE / "inputs" / "coggnize_measured_extra.json"

SCHEMA = "flipcut.coggnize_catalog/1.0"

# A title shape is a structural claim, so each one is a regex over the reference title.
TITLE_PATTERNS = {
    "question_why": r"^\s*why\b",
    "question_how": r"^\s*how\b",
    "question_what_if": r"^\s*what if\b",
    "superlative_most": r"\b(most|biggest|smallest|tallest|powerful|deadliest)\b",
    "number_in_title": r"\d",
    "contrast_marker": r"\?|\bvs\b|\bthan\b",
    "caps_emphasis": r"\b[A-Z]{4,}\b",
    "tactic_verb": r"\b(checkmate|weakness|attacks?|protect|control|check|surrender)\b",
}


def title_grammar(rows: list[dict]) -> dict:
    n = len(rows)
    out = {}
    for name, pat in TITLE_PATTERNS.items():
        hit = [r["id"] for r in rows if re.search(pat, r["title"], flags=re.I)]
        out[name] = {"n": len(hit), "frac": round(len(hit) / max(1, n), 3), "ids": hit}
    out["n"] = n
    return out


def _limitation(metadata_only: list[str], extra_ids: list[str]) -> str:
    """Say exactly which ids are still without pixels, and why."""
    if not metadata_only:
        return (
            "None: all 10 catalogued ids carry pixel measurements. Six ids were measured on the "
            "Grok bot PC (yt-dlp MP4 -> audit_coverage six-domain pass) and merged through "
            "inputs/coggnize_measured_extra.json."
        )
    if len(metadata_only) == 6 and not extra_ids:
        return (
            "The 6 new ids are metadata-only on this host. Their pages are reachable but the "
            "player is bot-gated (playabilityStatus LOGIN_REQUIRED, no streamingData), plain "
            "yt-dlp clients are refused ('Sign in to confirm you're not a bot'), and a shell "
            "download of a googlevideo URL obtained from the page's own request is refused by "
            "the egress policy ('Requests to ... are not sent from this shell'). Only the 4 "
            "already-audited ids carry pixel evidence."
        )
    return (
        f"{len(metadata_only)} of the 10 catalogued ids are still metadata-only: "
        f"{', '.join(metadata_only)}. The rest carry pixel evidence (4 audited locally"
        + (", plus ids merged from inputs/coggnize_measured_extra.json" if extra_ids else "")
        + ")."
    )


def _next_step(metadata_only: list[str]) -> str:
    if not metadata_only:
        return (
            "Nothing outstanding for this catalog: all 10 ids are measured. A new batch means "
            "adding ids to inputs/coggnize_catalog_meta.json and re-running run_bot_learning.py."
        )
    return (
        "Run `python -m flipcut.timelapse.ggt_learning.run_bot_learning` on a host where the "
        "MP4s can be fetched (the Grok bot PC); it merges the six-domain rows and promotes the "
        "ids automatically. The catalog rows and their title grammar stay valid either way "
        "because they come from metadata."
    )


def build() -> dict:
    meta = json.loads(META.read_text())
    presets = json.loads(CHANNEL_PRESETS.read_text())
    covered = json.loads(COVERAGE.read_text())
    extra = json.loads(EXTRA.read_text()) if EXTRA.exists() else {}
    extra_rows = {r["id"]: r for r in (extra.get("videos") or []) if r.get("id")}
    measured_raw = presets.get("per_video_measurements") or {}
    if isinstance(measured_raw, list):
        measured = {row.get("id"): row for row in measured_raw if isinstance(row, dict)}
    else:
        measured = dict(measured_raw)
    rows = []
    for v in meta["videos"]:
        pid = v["id"]
        in_audit = v["evidence"] == "measured_mp4_audit" or pid in extra_rows
        row = dict(v)
        row["in_audit"] = in_audit
        # Cross-check the snapshot against the committed measurement table instead of trusting
        # a second hand-typed copy of the view count.
        ref = measured.get(pid) or {}
        if in_audit:
            if ref:
                row["views_in_presets"] = ref.get("views")
                row["title_in_presets"] = ref.get("title")
            elif pid in extra_rows:
                # measured on the bot PC: the audit record is the evidence, not the presets table
                row["measured_in"] = "inputs/coggnize_measured_extra.json"
                six = extra_rows[pid].get("six_domain") or {}
                row["measured_rules"] = sum(int((b or {}).get("n_measured") or 0)
                                            for b in six.values())
                row["measured_on"] = extra_rows[pid].get("measured_on")
            else:
                raise SystemExit(f"{pid}: marked audited but missing from both "
                                 "coggnize_presets per_video_measurements and "
                                 "inputs/coggnize_measured_extra.json")
        rows.append(row)
    n_audit = sum(1 for r in rows if r["in_audit"])
    catalog = {
        "schema": SCHEMA,
        "generated_by": "flipcut/timelapse/ggt_learning/build_coggnize_catalog.py",
        "channel": meta["channel"],
        "fetched": meta["fetched"],
        "how": meta["how"],
        "selection": meta["selection"],
        "coverage": {
            "n_catalog": len(rows),
            "n_measured": n_audit,
            "n_metadata_only": len(rows) - n_audit,
            "audit_aggregate": "learned_coverage.json",
            "audit_n_reported": covered.get("n_cog_audited"),
            "measured_ids": [r["id"] for r in rows if r["in_audit"]],
            "metadata_only_ids": [r["id"] for r in rows if not r["in_audit"]],
            "limitation": _limitation([r["id"] for r in rows if not r["in_audit"]],
                                      sorted(extra_rows)),
            "next_step": _next_step([r["id"] for r in rows if not r["in_audit"]]),
        },
        "title_grammar": title_grammar(rows),
        "videos": rows,
        "consumers": {
            "schema": "meta",
            "generated_by": "meta",
            "channel": "meta",
            "fetched": "meta",
            "how": "meta",
            "selection": "meta",
            "coverage": "qc_only",
            "title_grammar": "narration",
            "videos": "narration",
            "consumers": "meta",
        },
    }
    return catalog


def dumps(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--out", type=Path, default=HERE / "coggnize_catalog.json")
    args = ap.parse_args(argv)
    text = dumps(build())
    if args.check:
        cur = args.out.read_text() if args.out.exists() else ""
        if cur != text:
            print(f"DIFF: {args.out.name}")
            return 1
        print(f"OK: {args.out.name} byte-exact")
        return 0
    args.out.write_text(text)
    print(f"wrote {args.out.name} ({len(text)} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
