# ref_measure_3items_2026-12-02

레퍼런스(Coggnize 카탈로그 10편) 미측정 3항목 실측. 원본 브랜치
`origin/data/ref-measure-3items`(`cd239212`)의 같은 경로.

이 PR에 들어온 것(기준치는 작음):
- `SUMMARY.md` — 방법·한계·표 전체
- `ref_measure_summary.json` — A/B/C 통합 요약(게이트가 읽는 파일)
- `data/B_summary.json` — 네온/글로우 라벨 분포
- `scripts/` — 측정 스크립트(재현용)

원본 브랜치에만 두는 것(검출 단위 raw 덤프, 수 MB):
- `data/A_narr_visual.json`, `data/B_labels_glow.json`, `data/C_route_breaks.json`
  → 필요하면 `git show origin/data/ref-measure-3items:<path>`.

쓰임:
- `qc_narr_visual.py` — A의 V1 커버리지 분포(p25 0.885 / p50 0.928)로 PASS/WARN/FAIL.
  elements/min은 오염(SUMMARY §A)으로 목표에서 제외.
- `QC_CHECKLIST.md` K1~K4 — 세 항목 기준표.
