# 지역 베이스맵 판 · FrontLine.emblem · 261 겹침 — 2026-11-15

로컬 `/workspace/flipcut-archive/ggt_template`만 수정. 커밋·푸시 없음, MP4 렌더 없음(`--stills-only`만).

## 1. 지역 베이스맵 판 (BASEMAP_RES WARN 해소)

| 비트 | hd | 개선 전 (4096 세계판) | 개선 후 (지역 판) |
|---|---|---|---|
| hook_split / close_chromite | 8.40° | 20× | **1.28×** `korea_bm8` |
| parallel | 5.20° | 32× | **2.06×** `korea_bm8` |
| front_south / pusan | 4.20° | 40× | **2.56×** `korea_bm8` |
| troops | 3.80° | 44× | **2.83×** `korea_bm8` (최악) |
| ships | 2.00° | 84× | **0.79×** `incheon_ls12` |
| wolmido | 1.35° | 125× | **1.17×** `incheon_ls12` |
| tide / supply_cut | 1.25° | 135× | **1.26×** `incheon_ls12` |
| landing | 1.30° | 130× | **1.21×** `incheon_ls12` |
| seoul | 2.60° | 65× | **0.61×** `incheon_ls12` |

- 판: `data/basemap_cache/regions/korea_bm8.jpg` (1538×3605, 228 px/도, sha 870d4b782283cf30,
  NASA BlueMarble NextGeneration z8), `incheon_ls12.jpg` (3412×4548, 1536 px/도, sha 6ebc07aef6615908,
  NASA/USGS Landsat WELD TrueColor 1999-12-01 z12).
  둘 다 퍼블릭 도메인(GIBS WMTS EPSG:3857), 출처·sha256·bbox는 `regions/index.json`.
- 코드: `modules/basemap_region.py` (신규) + `core.crop_basemap` 훅, `qc.check_basemap_res`가 판을 조회,
  `searoute.screen_ocean_mask`가 판을 샘플(월미도가 이제 육지), `reference_applied._source_px_at`도 판 기준.
- 빌드: `tools/prep_region_plates.py` (타일 캐시 `/workspace/research/gibs/tiles`, `--check`/`--fetch-only`).
- 해안선은 사진이 아니라 NE 10m admin-0 폴리곤에서 래스터화 → 오버레이(국경·바다 판정)와 픽셀 단위로 일치.
- 픽셀 크기: 개선 전 판 1px = 화면 135px(조수 컷), 개선 후 1px = 0.65px.
- 광역 판을 Landsat z10(1999)로도 시험했으나 **폐기**: WELD 연간 합성이 바다 위에
  검은 사각 장면 테두리를 남겨 hd 4~8°에서 유리 격자처럼 보였다(`korea_ls10` 시험판, index에서 제거).
- `GGT_NO_REGION=1`로 예전 세계판 경로 재현 가능(실측: WARN 12건 복귀).

## 2. FrontLine.emblem (S09)

- `emblem=rising_sun|hammer_sickle|star|disc|custom:<png>` + `def_emblem`, `att_col`, `def_col`.
  `emblem_pin()`이 실제로 분기하고, 스팀롤 없는 정적 전선은 1행=공격측 문양, 2행=수비측 원판.
- 새 QC `FRONT_EMBLEM`: 프레임을 두 번 그려(요청값 vs 평면 원판) 픽셀 차이를 측정 →
  옵션이 무시되면 차이 0.0004 미만으로 차단. 미지정 시 WARN("일본 rising sun 기본값").
- 증거: `QA/front_emblem_proof.jpg`(4문양 × 정적/진행 8렌더), `QA/front_emblem_proof.json`.
  rising_sun 1.46% / star 0.68% / hammer_sickle 0.77% 차이, disc 0.00%.
- `FactionTint`에도 `pin_emblem` 통과(국경 핀의 일본 문법 누출 차단).
- 인천 story에는 FrontLine이 원래 없어서(CurvedArrow/TargetRings 사용) 에피소드 내 실증 대신 데모/QC로 증명.

## 3. 261 ↔ ship_white CountGrid

- `layout.countgrid_box()` 신규 = `extras.draw_count`와 동일 산식(격자 5×5, cell 44, gap 10 → 110,360~370,620).
- `collect_chrome`('grid') / `card_obstacles`에 격자 추가 → `place_stat_cards`가 48px 마진으로 회피,
  `CHROME_OVERLAP … hits grid:` 규칙(32px) 신설.
- 스토리 파일은 수정하지 않음(작가 앵커는 검색 힌트로 유지, 규칙이 일반적으로 해결).
- 결과: `downloads/incheon_stills/still_25.80.png`에서 261이 격자 우측 열과 분리(하단 30px 이상 이격).

## 4. 재검증

- `make_episode.py episodes/incheon_1950 --stills-only` → **ok true, blocking 0**,
  findings: BASEMAP_RES INFO 1 + ASSET_REUSE WARN 2(기존과 동일: extrude/portraits 미사용).
  카메라: max_pan 0.364 H/s, max_zoom 40.0 %/s, dwell 반전 0.
- `run_demos()` 8클립 **전부 blocking 0** (network/flow/heatmap/timeline/boundary/label/camera/story).
- `source_px_per_shot` 최악값 0.009 → **0.245** (이제 도시 컷이 아니라 푸산→인천 이동 구간 hd 2.1).

## 5. 남은 한계 (사실)

- Landsat은 1999년 영상 → 인천공항·송도 매립 등 현대 지형이 보인다. 1950년 해안선이 필요하면 NARA/역사지도 별도 소재 필요.
- 광역 판은 500m 원본을 약 3× 업샘플 → hd 3.8에서 화면 2.8×(게이트 기준 crisp)지만 도시 판보다 부드럽다.
- 푸산→인천 5초 이동 중 hd≈2.1 구간은 두 판 사이 공백이라 광역 판(0.25 src px/out px)으로 떨어져 순간적으로 부드러워진다.
- Landsat WELD 2000-12-01 연간 합성은 한국 상공에 스캔갭 점선이 7.95% 섞인다(2002+는 타일 없음) → 1999-12-01 사용. 100% 확대에서 희미한 herringbone 잔재.
- TideGauge 원판은 완성 프레임을 2.4× 확대하는 기존 방식 → 원판 내부는 주변보다 부드럽다(판에서 재샘플하지 않음).
- 이 환경에 `cairosvg`가 없어 `pip install --user cairosvg`로 설치했다(hammer_sickle 문양 경로에 필요, 저장소 기존 의존성).
- ASSET_REUSE WARN 2건은 이전 단계와 동일한 의도된 예외(extrude·portraits).
