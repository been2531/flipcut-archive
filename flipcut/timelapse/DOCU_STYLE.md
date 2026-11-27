# FlipCut · 현실적 다큐멘터리 맵 모듈

2026-11-23. 시트 1장(정지). MP4·TTS·오디오·전수 스트립 없음. GitHub 푸시 없음.

## 산출물

| 경로 | 내용 |
|---|---|
| `downloads/flipcut_docu_realistic_sheet.png` | 2140×2090 컨택트 시트 (4컷 9:16 + 1:1 디테일 2컷) |
| `work/timelapse/out_docu/docu_A..D.png` | 1620×2880 (1080×1920 @1.5x) 컷 원본 |
| `work/timelapse/out_docu/docu_*.json` | 컷별 QC 레코드(텍스트/핀/유닛 rect, overlaps, arrow_hits) |
| `work/timelapse/out_docu/sheet_qc.json` | 시트 QC (텍스트 겹침·프레임 이탈) |

## 재생성

```bash
cd work/timelapse
python3 docu_sheet.py cut A     # A B C D
python3 docu_sheet.py sheet     # 시트 전체
```

## 게임풍 UI → 다큐 문법 대응표

| Civ 버전 (`civ_sheet.py`) | 다큐 버전 (`docu_sheet.py`) |
|---|---|
| 네온 글로우 국경 리본 + 내부 발광 | 진한 밑선(블러) + 크림 헤어라인 1.8px, 글로우 없음 |
| 육각 그리드 / HP바 / 자원 HUD / 유닛 바 | 전부 제거 |
| 다크 슬레이트 시티 배너(팩션 스트라이프·별) | 얇은 링 핀 + 트래킹 스페이스 세리프 (박스 없음) |
| 골드 쉐브론 이동 벡터 + 글로우 | 테이퍼 곡선 화살표(꼬리 0.72 → 헤드 2.05×), 글로우·쉐브론 없음 |
| 두꺼운 원형 발판 + 경사 진영 링 위 미니어처 | 발판 없는 실사 톤 유닛 + 타원 접지 그림자만 |
| 검은 알약 헤더 박스 | 상단 그라데이션 위 Cinzel 타이틀·연도·1줄 카피 |
| 상/하단 HUD 프레임 | 1px 연대 레일 + 스케일바 + N 컴퍼스 + 출처 크레딧 |

## 모듈 함수

- `plate()` — NASA Blue Marble(z8) 크롭 → 다큐 그레이드(채도 38%로 감쇠, 릴리프 재주입,
  S커브, 비네트) + 현대 국경 15% 점선 + 해안선.
- `territory(img, geom, key, alpha=152)` — 릴리프 보존 멀티플라이 워시 + 내부 엣지 셰이드 +
  Chaikin 스무딩 국경(밑선 2겹 + 크림 헤어라인, 2× 슈퍼샘플).
- `arrow(pts, ...)` — 카트멀 곡선 위 테이퍼 폴리곤 + 삼각 헤드. `head=False`면 점선 항로.
- `unit(aid, lon, lat, h)` — 채도 0.55로 톤다운한 스프라이트 + 타원 접지 그림자. 발판·링 없음.
- `pin(...)` — 그림자 + 크림 링 + 작은 코어, 라벨은 Cinzel 트래킹 0.19.
- `state_name(...)` / `region_label(...)` / `sea_label(...)` — 국가명·제국명·바다명 3계층.
- `header(...)`, `timeline(...)`, `scalebar(...)`, `compass(...)`, `credit(...)`.
- `aa_tile(...)` — 크리스프 도형(화살표·국경선)을 2× 타일에서 그려 다운샘플.

## 유닛 스프라이트

`assets_civ`의 아시리아·페르시아 유닛은 청동 원형 발판이 붙어 있어 그대로 쓸 수 없다.
그래서 받침대 없이 새로 생성했다(마젠타 키 → `normalize.matte`).

2026-11-23에 이 샘플 2종의 톤·질감·접지 비율을 기준선으로 **공용 뱅크 27종**을 구축했고,
같은 날 바빌론·근세·세계대전·현대 보강분 16종과 성경 전권(창세기~요한계시록)용 **11종**을
더해 60종이 됐다(2026-11-23 같은 날 공백 보강 6종 포함). 이어 스토리 중심 쇼츠용
**인물 6 + 도시·랜드마크 8**을 더해 74종이 됐다 → `assets_docu/README.md`.

- `docu_assets.py` — 매팅·512 정규화·defringe·QC·manifest (SPECS 39종)
- `docu_war.py` — 근세~현대전 15종 (자립 모듈, manifest 병합)
- `docu_story_assets.py` — 인물 6 + 랜드마크 8 (`STORY_SPECS`, `--gen` 포함)
- `docu_gen.py` — `images` 생성 러너 (raw 결손분만)
- `docu_catalog.py` — `downloads/flipcut_docu_assets_catalog_sheet.png` (카탈로그 + 지도 접지)
- `docu_extra6_sheet.py` — 공백 보강 6종 시트
- `docu_story_sheet.py` — `downloads/flipcut_story_assets_sheet.png` (14 카드 + 실좌표 접지 10패널)
- `assets_docu/raw/baseline_2p/` — 최초 2인 샘플 원판·manifest 보존

시트의 `unit()`이 읽는 경로는 그대로 `assets_docu/{aid}.png`다.

## 데이터

- 베이스맵: `data/bible_mid_z8.jpg` (26.5–46.5E, z8) — 프레임 30–46E / 42N top.
- 영토: Cliopatria / Seshat v0.21. `persia_539`는 레반트가 비어 있어 `babylon_586`과
  union 해서 539년 정복 상속분을 채웠다.
- 현대 국경: Natural Earth 10m admin0, 15% 점선.
- QC: 4컷 모두 텍스트/핀/유닛 rect 교차 0, 프레임 이탈 0, 화살표-라벨 접촉 0.
  시트 텍스트 겹침 0, 이탈 0.

## 프레임 규칙

9:16 풀블리드. 하단 약 30%는 자막 영역으로 비워 둔다(연대 레일·크레딧만).
