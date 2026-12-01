#!/usr/bin/env python3
"""Checklist audit: every item the brief named, four domains, nothing silently missing.

The brief listed what the design grammar, the motion grammar, the audio grammar and the narrative
grammar must cover. This file turns that list into a machine-checked table: each item names the
rule ids that carry it, and the check verifies that the rule exists, has evidence, has a consumer
that exists in the code, has a gate, and was actually read at runtime.

Verdicts
  PASS      every rule of the item is read at runtime and at least one carries a real gate
  PARTIAL   the item exists but only behind SKIP gates (proposal / token / unmeasured evidence)
  MISSING   no rule carries the item

Run:  python3 grammar_checklist.py [--check] [--json]
      --check exits 1 when any item is MISSING or a rule has no consumer (used by pytest).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import grammar_ssot as GS
import learned_audit as LA
import qc_grammar as QC
import style_system as SS

HERE = Path(__file__).resolve().parent
MD = HERE / "GRAMMAR_CHECKLIST.md"
JSON = HERE / "grammar_checklist.json"

ITEMS: list[tuple[str, str, list[str]]] = [
    # ---- design grammar
    ("visual", "바다/육지 색감 톤 (딥 틸·네이비 바다, 올리브 틴트 배제)",
     ["visual.palette.samples", "visual.palette.ocean_hex", "visual.palette.land_hex",
      "visual.palette.land_hsv", "visual.palette.ocean_hsv", "visual.palette.neon_p90",
      "visual.palette.grade_temp", "visual.palette.saturation_scale", "visual.palette.vignette",
      "visual.palette.focus_dim"]),
    ("visual", "국가 성형 스타일 (사선 해치·흰 글로우 테두리·다색 세력 성형)",
     ["visual.region.hatch", "visual.region.border", "visual.region.glow_rim",
      "visual.region.fill_share", "visual.region.mute_share", "visual.region.glow_share",
      "visual.region.appear_s", "visual.region.chokepoint_ring"]),
    ("visual", "텍스트·배지 문법 (박스 금지·오픈 발광 타이포·곡선 지시선·테두리 없는 칩)",
     ["visual.typography.boxed_text", "visual.typography.accent_hex", "visual.typography.stroke_px",
      "visual.typography.leader", "visual.typography.chip", "visual.typography.caption",
      "visual.typography.place_name", "visual.typography.number_cap",
      "visual.typography.min_dwell_s", "visual.typography.measured_px"]),
    ("visual", "판 프리셋 6종 + 3D 프롭/핀/원형 배지 규칙",
     ["visual.plates.satellite", "visual.plates.slate", "visual.plates.parchment",
      "visual.plates.painterly", "visual.plates.muted", "visual.plates.blueprint",
      "visual.plates.swap", "visual.props.readable_px", "visual.props.hero_pct",
      "visual.props.heading", "visual.props.badge"]),
    # ---- motion grammar
    ("motion", "그래픽/라벨 등장 시 카메라 감속·홀드",
     ["motion.easing", "motion.hold", "motion.ident_zoom", "motion.ident_hold",
      "motion.settle_tau", "motion.asset_speed"]),
    ("motion", "0.5~2초 간격 오버레이 적층(pop-in) 이징",
     ["motion.overlay_stride", "motion.appear_fade"]),
    # ---- audio grammar
    ("audio", "내레이션 속도·포즈 호흡", ["audio.narration_pace", "audio.pauses"]),
    ("audio", "요소 등장별 SFX 큐", ["audio.sfx_density", "audio.cue_offset", "audio.mix"]),
    ("audio", "자막 키워드 컬러 강조 타이밍", ["audio.caption_emphasis"]),
    # ---- narrative grammar
    ("narrative", "0~3초 훅의 반전/교정 제스처",
     ["narrative.hook", "narrative.hook_rules", "narrative.title_grammar"]),
    ("narrative", "한 화면 정보 밀도 상한", ["narrative.density"]),
    ("narrative", "챕터 전환용 판 교체 규칙", ["visual.plates.swap", "narrative.transitions"]),
    ("narrative", "길이·샷·엔딩", ["narrative.duration", "narrative.shot_len", "narrative.ending"]),
    # ---- continuity (5th domain)
    ("continuity", "컷 전환·연속성 (플래시 프레임·에지 스미어·자막 크로스페이드·컷 큐)",
     ["continuity.shot_min_s", "continuity.edge_smear", "continuity.subtitle_overlap",
      "continuity.zoom_through_max_s", "continuity.cut_sfx", "continuity.transition_kinds"]),
    ("continuity", "플레이트 이음매 0 (밴드 스텝 루마)",
     ["continuity.plate_seam_luma"]),
    # ---- safe zone (6th domain)
    ("safe_zone", "모바일 실환경 세이프존 (상단 헤더·하단 제목/검색바·우측 액션 레일·측면 마진)",
     ["safe_zone.top_pct", "safe_zone.bottom_ui_pct", "safe_zone.right_rail_pct",
      "safe_zone.side_margin_px"]),
    # ---- mechanical verification of the visual check (replaces eyeballing a shrunk sheet)
    ("verify", "HSV 색·명도·채도 분포 유사도 (레퍼런스 vs 출력)",
     ["visual.palette.hsv_band", "visual.palette.samples", "visual.palette.ocean_hsv",
      "visual.palette.land_hsv"]),
    ("verify", "1:1 원본 해상도 크롭 검증 (축소 시트 대체)",
     ["visual.typography.native_crop"]),
    ("verify", "세이프존 마스크 겹침 0px 검증", ["safe_zone.bottom_ui_pct", "safe_zone.right_rail_pct"]),
]

COVERAGE_ITEMS = [
    ("coverage", "@GeoGlobeTales 57편 전수", "coverage.ggt"),
    ("coverage", "@Coggnize 10편", "coverage.coggnize"),
]


def cog_label(cov: dict) -> str:
    """Item label that tells the truth after a bot run promotes ids to measured."""
    return (f"@Coggnize {cov['n_catalog']}편 "
            f"({cov['n_measured']} 실측 + {cov['n_metadata_only']} 메타)")


def _runtime_reads() -> set[str]:
    """Rule paths the runtime actually read: the renderer token bag plus the grammar QC pass."""
    LA.reset()
    tokens = SS.load()                 # renderer side: tracks every grammar rule render code draws
    # The grammar table itself, not a key guessed off another module's return value: SS.load()
    # carries it as "grammar" today, but this audit must not depend on that staying true.
    tab = tokens.get("grammar") or GS.tracked()
    QC.run(tab, {"title": "Why is Hormuz a chokepoint?", "duration_s": 80,
                 "first_move_s": 0.3, "first_word_s": 0.6, "motion_bursts_3s": 3,
                 "beats": [{"t0": 0, "t1": 2.0, "hold": 1.0}, {"t0": 2, "t1": 6, "hold": 0.8}],
                 "labels": [{"text": "A", "t0": 1, "t1": 2.2}, {"text": "B", "t0": 3, "t1": 4.5}],
                 "frames": [{"ocean_frac": 0.3, "sat_hi_frac": 0.2, "neon_frac": 0.01,
                             "boxed_text": False, "caption_y_pct": 71.4}],
                 "plate": "slate", "assets": [{"px": 80}], "audio": {"wpm": 180},
                 "transitions": ["cut", "zoom_through"]})
    return LA.ACCESSED.get("learned_grammar", set())


def build() -> dict:
    table = GS.load()
    rules = GS.rules(table)
    reads = _runtime_reads()
    missing_consumers = {m.split(":")[0] for m in GS.missing_consumers(table)}

    def read(rid: str) -> bool:
        fam = rid.split(".")[0]
        return any(a.startswith(f"families.{fam}.rules.{rid}") for a in reads)

    rows = []
    for domain, item, rids in ITEMS:
        detail = []
        for rid in rids:
            r = rules.get(rid)
            if r is None:
                detail.append({"rule": rid, "state": "missing-rule"})
                continue
            detail.append({
                "rule": rid,
                "gate": r["gate"],
                "provenance": r["provenance"],
                "consumer": r["consumer"],
                "consumer_ok": rid not in missing_consumers,
                "read_at_runtime": read(rid),
                "evidence": f'{r["evidence"]["file"]}:{r["evidence"]["path"]}',
            })
        if any(d.get("state") == "missing-rule" for d in detail):
            verdict = "MISSING"
        elif not any(d["gate"] in ("FAIL", "WARN") for d in detail):
            verdict = "PARTIAL"
        elif not all(d.get("read_at_runtime") and d.get("consumer_ok", True) for d in detail):
            verdict = "PARTIAL"
        else:
            verdict = "PASS"
        rows.append({"domain": domain, "item": item, "verdict": verdict, "rules": detail})

    cov = table["coverage"]
    cov_rows = [
        {"domain": "coverage", "item": COVERAGE_ITEMS[0][1],
         "verdict": "PASS" if cov["ggt"]["n_audited"] == 57 else "MISSING",
         "value": {"n_audited": cov["ggt"]["n_audited"], "n_catalog": cov["ggt"]["n_catalog"]}},
        {"domain": "coverage", "item": cog_label(cov["coggnize"]),
         "verdict": "PASS" if (cov["coggnize"]["n_catalog"] == 10
                               and 4 <= cov["coggnize"]["n_measured"] <= 10
                               and cov["coggnize"]["n_measured"]
                               + cov["coggnize"]["n_metadata_only"] == 10) else "MISSING",
         "value": {"n_catalog": cov["coggnize"]["n_catalog"],
                   "n_measured": cov["coggnize"]["n_measured"],
                   "n_metadata_only": cov["coggnize"]["n_metadata_only"]}},
    ]
    counts = {v: sum(1 for r in rows + cov_rows if r["verdict"] == v)
              for v in ("PASS", "PARTIAL", "MISSING")}
    return {"schema": "flipcut.grammar_checklist/1.0", "counts": counts,
            "rules_total": len(rules), "items": rows + cov_rows,
            "unused_rules": sorted(set(rules) - {d["rule"] for row in rows for d in row["rules"]})}


def markdown(doc: dict) -> str:
    lines = ["# 문법 학습 체크리스트 (6대 영역 전수)", "",
             f"- 규칙 {doc['rules_total']}종 · 항목 {len(doc['items'])}개 · "
             f"PASS {doc['counts']['PASS']} / PARTIAL {doc['counts']['PARTIAL']} / "
             f"MISSING {doc['counts']['MISSING']}",
             "- PARTIAL = 항목은 있으나 SKIP 게이트(proposal/token/unmeasured 근거)만 있음.",
             "", "| 영역 | 항목 | 판정 | 규칙 | 근거 |", "|---|---|---|---|---|"]
    for row in doc["items"]:
        if "rules" not in row:
            lines.append(f"| {row['domain']} | {row['item']} | {row['verdict']} | "
                         f"{json.dumps(row['value'], ensure_ascii=False)} | coverage |")
            continue
        rids = "<br>".join(f"`{d['rule']}` ({d.get('gate')}/{d.get('provenance')})"
                           for d in row["rules"] if d.get("rule"))
        src = "<br>".join(sorted({d.get("evidence", "") for d in row["rules"] if d.get("evidence")}))
        lines.append(f"| {row['domain']} | {row['item']} | {row['verdict']} | {rids} | {src} |")
    if doc["unused_rules"]:
        lines += ["", "## 이 항목표에 안 잡힌 규칙", ""] + [f"- `{r}`" for r in doc["unused_rules"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    doc = build()
    text = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
    if args.check:
        bad = doc["counts"]["MISSING"] or GS.missing_consumers()
        if bad:
            print(f"MISSING={doc['counts']['MISSING']} consumers={len(GS.missing_consumers())}")
            return 1
        print(f"OK: {len(doc['items'])} items, PASS {doc['counts']['PASS']} / "
              f"PARTIAL {doc['counts']['PARTIAL']} / MISSING 0")
        return 0
    MD.write_text(markdown(doc))
    JSON.write_text(text)
    print(f"wrote {MD.name} and {JSON.name}: PASS {doc['counts']['PASS']} / "
          f"PARTIAL {doc['counts']['PARTIAL']} / MISSING {doc['counts']['MISSING']}")
    if args.json:
        print(text)
    return 0 if not doc["counts"]["MISSING"] else 1


if __name__ == "__main__":
    sys.exit(main())
