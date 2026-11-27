# 기존 자산 전수 인벤토리 — `ggt_template`

기준: `been2531/flipcut-archive` @ `box/ggt-factory-modules-ready`
점검 시각: 2026-11-14 (Asia/Seoul) · 점검자: Pickle (중현 님 지시 "기존 자산 활용을 왜 빼먹어" 반영)

이 문서는 **새로 만든 목록이 아니라, 저장소에 실제로 있는 것을 전부 세어 장면에 매핑한 것**이다. 어떤 에피소드를 만들든 여기 있는 자산을 먼저 쓰고, 여기 없는 것만 새로 만든다.

체크아웃 방식: 저장소가 커서(12,996 파일) 일반 clone은 HTTP 413으로 실패한다. `git clone --filter=blob:none --no-checkout` 후 sparse-checkout으로 `ggt_template`의 코드/에셋/QA만 받았다. `assets/models3d/props`(348 파일)는 용량 때문에 받지 않고 `CATEGORY_COUNTS.json` 선언값으로 집계했다.

---

## 1. 에셋 패밀리 (디스크 실측)

| 패밀리 | 경로 | 파일 수 | 정체 / 라이선스 |
|---|---|---:|---|
| `extrude` | `assets/icons/extrude` | 28 (+캐시 1) | 3D 압출 아이콘 프롭. 함선·항모·전차·전투기·WTC·댐·로켓·유전 등. 자체 제작/CC0 |
| `silhouette` | `assets/icons/silhouette` | 51 | CountGrid·전선 마커용 평면 실루엣. CC0(Openclipart/FreeSVG) |
| `fluent_color` | `assets/icons/fluent_color` | 73 | 인셋 카드·스탯 필 색상 아이콘. MIT(Microsoft Fluent) |
| `system` | `assets/icons/system` | 60 | 링·화살표·핀 등 시스템 글리프. MIT |
| `props` | `assets/icons/props` | 3 | 실사 컷아웃(소총병 등). CC0 |
| `models3d` | `assets/models3d/props` | 92 (선언) · 348 파일 | 3D 프롭 렌더(y000/y045/y090 + shadow). ships 15 · buildings 28 · aircraft 8 · satellites 7 · rockets_space 6 · land_vehicles 12 · nature 8 · people 4 · weapons 3 · other 1. CC0 58 / PD 10 / CC-BY 3.0 21 / CC0 3 |
| `blasts` | `assets/blasts` | 14 | Kenney 멀티프레임 폭발·화염·연기. CC0. `explosion00/03/06/08`, `fire_01/02`, `spark_01/02/03`, `blackSmoke00~20` |
| `clouds` | `assets/clouds` | 4 plate (+LICENSES) | 큐뮬러스 사진 플레이트(구름 비네팅). Pexels 상업 사용 가능 |
| `emblems` | `assets/emblems` | 1 | `hammer_sickle.svg` (PD Wikimedia) |
| `flags` | `assets/flags` | 3 | 아이소메트릭 국기 카드 `EG/SA/YE` (PD) |
| `portraits` | `assets/portraits` | 4 | 히로히토 3종(`dress_uniform`, `emperor_showa_1928`, `loc_cph3b43933`) + 트루먼(`loc_1945`). LOC/PD |
| `graphics` | `assets/graphics` | 1 | 도로 표지판 베이스 등 자체 래스터 |
| `street` | `data/street` | 2 plate (+OSM/JSON) | GSI 우라카미 z18, Sentinel-2 z14 + OSM 추출. 라이선스는 `data/street/LICENSES.md` |
| `basemap` | `data/basemap_cache` | 3 | `merc_NE2_LR_LC_SR_W_4096.jpg`(NE2 판박, PD), `land_50m_s0.000_4096.png`(NE 50m 육지 마스크), `bm_land_ne_bathy_4096.jpg`(이번에 재생성한 BM+수심 플레이트) |

### `extrude` 28종 전체 목록
`airplane_3d, astronaut, bridge, building, cannon, cargo_ship, castle, dam, document, factory, flag_pole, helicopter, jet, oil_rig, pentagon, pyramid, rocket, ship, ship_large, shuttle, submarine, tank, temple, train, tree, truck, wtc` + `wtc_pentagon_on_map.jpg`, `_explosion_cache.png`

### `blasts` 14종 전체 목록
`explosion00, explosion03, explosion06, explosion08, fire_01, fire_02, spark_01, spark_02, spark_03, blackSmoke00, blackSmoke05, blackSmoke10, blackSmoke15, blackSmoke20`

---

## 2. 모듈 자산 (`modules/`, 34 파일)

| 모듈 | 핵심 진입점 | 재사용 장면 |
|---|---|---|
| `core.py` | `build_mercator`, `crop_basemap`, `plan_glides`, `pose_at`, `text_sprite`, `load_library_prop`, `dive_react` | 모든 샷의 베이스맵·카메라·텍스트 |
| `boundary.py` | `FactionTint`, `MuteOutside`, `FrontLine`, `Steamroll`, `country_rings`, `japan_buffered_coast`, `rising_sun_pin`, `hs_disc_pin` | 국가 채움, 전선/마커, 스팀롤, 외곽 뮤트 |
| `basemap_style.py` | `BasemapStyle`(parchment/satellite/clean_vector/mute), `paint_parchment` | 베이스맵 스타일 전환 |
| `extras.py` | `TargetRings`, `Medallion`(+v10), `CountGrid`, `KineticTrail`, `CurvedArrow`, `Caliper`, `Stamp`, `RoadSign`, `FlagPin`, `HatchZone`, `ShapeDrop`, `InsetCard`, `StatPills`, `ExplosionGlow`, `CutoutProp`, `ColorGrade`, `CloudVignette`, `FlagFill`, `CountryPack`, `MapLabel`, `CountUp`, `ImageInset` | 거의 모든 크롬/프롭/FX |
| `flow.py` | `FlowRoutes`, `from_eia_data` | 항로·케이블 이동, 선택 갈래 |
| `network.py` | `Network`, `from_landing_data`, `Corridor` | 노드·링크 네트워크 |
| `heatmap.py` | `Heatmap`, `from_ne_egypt`, `from_grid` | 인구·열점 히트맵 |
| `timeline.py` | `Timeline`, `from_events` | 연도 필, DATE_FLIP |
| `labels.py` / `layout.py` | `flush`, `squeeze`, `check_collisions`, `place_pill` | 캡션·라벨 배치와 충돌 QC |
| `story.py` | `compile_story`, `call_module` | 비트 JSON → 요소 컴파일 |
| `narrate.py` | `synthesize_script`, `mix_voice`, `mux` | TTS·믹싱·먹싱 |
| `qc.py` | `check_clip`, `run_demos` (+ 신규 `ASSET_REUSE`) | 블로킹 QC |
| `ref_diff.py` / `refmeasure.py` / `copy_metric.py` / `ref_checklist.py` | REF_DIFF, 리듬 측정, 카피 지표 | 레퍼런스 대조 |
| `register_cam.py` / `tilt_map.py` / `globe_proj.py` | 카메라 정합, 틸트, 구형 투영 | 카메라 작업 |
| `searoute.py` | `sea_chain`, `screen_ocean_mask` | 실제 해로 계산(육지 관통 금지) |
| `street_stack.py` | `render_street` | 거리 위성 샷(S2/GSI/OSM) |
| `geo_verify.py` / `render_gates.py` / `frame_qc.py` / `fingerprint.py` / `ledger.py` | 좌표 검증, 렌더 게이트, 프레임 QC, 리듬 지문, 래칫 | QA 체인 |
| `asset_registry.py` **(신규)** | `inventory`, `references`, `check_asset_reuse` | 자산 누락 방지 게이트 |
| `demo_render.py` / `copy_demos.py` / `_b_render_stills.py` / `_b_variants.py` | 데모 스틸·클립, 카피 플랜 | 모듈 검증 |
| `caption_review.py` / `story.py` | 캡션 사전 검수 | 렌더 전 캡션 승인 |

---

## 3. QA 기준 자산

| 경로 | 수량 | 용도 |
|---|---:|---|
| `QA/refs/` | 17 | 레퍼런스 원본 프레임. `ref4_dive_t1.0`(훅, 일본 크림슨), `ref4_dive_t8.50`, `ref4_stamp_t40.3`, `ref3_*`, `ggt_brazil_cape_t25/30/35`, `ggt_6yqQ_corridor_t5/12`, `ggt_spain_hook`, `flight_6/10`, `swim_18/25`, `walk_22` |
| `QA/harvest_proof/` | 59 | 모듈별 동결 승인 스틸(`*_copy_t*` / `*_ours_t*` / `*_t*`) + `extras_*`(countgrid·curvedarrow·flagpin·roadsign·stamp) |
| `QA/approved_snapshots/` | 92 | A/B/`B_bwork`/`freeze_timeline_6038728` 스냅샷(회귀 기준) |
| `QA/refs` 밖 기준 이미지 | — | `assets/icons/ICON_SYSTEM_sheet.jpg`(REF vs OURS 프롭 시트), `assets/icons/ref4_props_preview.png`, `MODULES_sheet.jpg`, `assets/models3d/LIBRARY_sheet.jpg`, `LIBRARY_vs_REF.jpg` |
| `pilots/red-sea-europe-asia-cables/` | 134 | 첫 파일럿(스크립트·sources·story·out 스틸) — 캡션/사실 검수 템플릿 |
| `docs` | `QC_RULES.md`, `QA/QA_REPORT.md`, `QA/COPY_METRIC.md`, `QA/NUMERIC_DIFF.md`, `BATTLEFIELD_CONCEPT.md`, `HARVEST_SPEC/TRACE.md`, `SHOT_GRAMMAR.md`, `MODULES_READY.md` | 10점 기준의 근거 문서 |

### 자산 외 검증 자산(다른 에피소드 폴더)
| 경로 | 내용 | 재사용 방법 |
|---|---|---|
| `country/alaska-purchase/ggt/` | `episode.json`, `canvas.py`, `people.py`, `lines.json`, `cam_solved.json`, `portraits/*_cut.png`, **`portraits/cutout.py`**(grabCut 헤드 + 실루엣 몸통 누끼) | 인물 누끼 파이프라인 그대로 이식 → `tools/cutout_portrait.py`로 포팅 완료(2단계에서 메달리온 컷아웃 적용) |
| `country/egypt-nile-ribbon/`, `country/spain-africa-cities/` | 나일 히트맵·지브롤터/세우타 회랑 에피소드 | 국지 채움/회랑 문법 참조 |
| `next6/eng_test/country/korea-shelters/` | `STORYBOARD.md`, `build_clean/`(sheetA~C, before_after), QC json | 한국 소재 에피소드의 사실·연출 참조 |
| `next6/eng_test/ggt_template/` | `MODULES_READY` 미러 사본 | 회귀 비교용 |

---

## 4. 장면(비트)별 재사용 매핑 — `BATTLEFIELD_CONCEPT.md` S01~S17

| 샷 | 레퍼런스 문법 | 지금 있는 자산으로 만드는 방법 (새 제작 금지) |
|---|---|---|
| S01 훅 다이브 | 크림슨 국가 채움 + 흰 외곽 | `boundary.FactionTint(texture=True, lab_target='japan_dive')` + `MuteOutside` + `basemap_style.paint_satellite` |
| S02 폭격 지점 | 사진 폭발 코어 + 연기 링 | `assets/blasts/explosion06+blackSmoke10`, `extras.photo_blast_sprite`, `ExplosionGlow` |
| S03 키네틱 문장 | 노란 아치 텍스트 | `extras.KineticTrail(highlights=...)` |
| S04 거리 위성 하드컷 | 거리 플레이트 + 링 + 날짜 | `street_stack.render_street`, `TargetRings`, `timeline.Timeline` |
| S06 항모 프롭 | 3D 회색 항모 18~22% W | `assets/models3d/props/woe_carrier*.png`(y045/y090/shadow) 또는 `extrude/ship_large.png` + `CutoutProp` |
| S07 메달리온 + 병사 그리드 | 팔각 메달리온 + 40~56px 병사 | `extras.Medallion(style='v10', shape='octagon')` + `CountGrid(cell=46, aspect=1.0, icon=assets/icons/silhouette/*.png)` + `portraits/*.jpg` |
| S09 전선 | 두 줄 엠블럼 디스크 50px | `boundary.FrontLine(marker_d=50)` + `rising_sun_pin/hs_disc_pin` |
| S10 스팀롤 | 채움 경계가 밀려오는 와시 | `boundary.Steamroll(elem, t0, t1)` |
| S11 설명 홀드 | 메달리온→스탬프→핀서 화살표 | `Medallion`, `Stamp(d=180~200)`, `CurvedArrow(stroke=26~30)` |
| S12 히어로 반응 다이브 | 큰 메달리온 300px + 표지판 | `Medallion(hero=True, d≈300)`, `RoadSign` |
| S13 선택 갈래 | 흰 포크 화살 | `flow.FlowRoutes`(2개 경로 동시), `CurvedArrow` |
| S14 날짜 플립 | 깃발 핀 위 날짜 | `FlagPin` + `assets/flags/*.png` + `Timeline` DATE_FLIP |
| S15 폭발 콜백 | 연기 재등장 | `assets/blasts/blackSmoke*` |
| S17 클로저 | 큰 풀아웃 + 문장 | `core.plan_glides` + `KineticTrail` |
| 인셋/배율 버블 | 원형 확대 | `extras.InsetCard`, `ImageInset`, `assets/icons/fluent_color` |
| 지역 위험 해치 | 대각 해치 존 | `extras.HatchZone`(NE 링 위) |
| 국기 텍스처 채움 | 국기로 지역 채움 | `extras.FlagFill` + `assets/flags` |

### 아직 3D GLB가 렌더에 연결되지 않은 부분
`assets/models3d/raw`(GLB 원본)는 리포지토리에 없고, `props/`에는 **렌더된 PNG(각도 4종 + 그림자)**만 있다. 즉 3D 회전은 불가능하지만, y000/y045/y090 세 각도 스프라이트로 "카메라가 돌 때 각도가 바뀌는" 효과는 지금 자산으로 만들 수 있다. Remotion/three.js 도입 전까지는 이 3각도 스프라이트가 표준이다.

---

## 5. 누락·주의

- `assets/gsi/`(GSI 거리 플레이트, PDL 1.0): 이번 부분 체크아웃에는 포함되지 않았다(파일 1개). 필요 시 `git sparse-checkout add ggt_template/assets/gsi`.
- `assets/models3d/props` 348 파일: 용량 때문에 미체크아웃. 매니페스트상 92 프롭.
- `/workspace/research/basemap/bm_land_ne_bathy_8192.jpg`(원본 BM 8k 플레이트)는 원 개발 박스에만 있었다. 이번에 `tools/prep_basemap.py`로 **PD 소스(BM 4k + NE2 수심)** 로 `data/basemap_cache/bm_land_ne_bathy_4096.jpg`를 재생성해 대체했다.
- 폰트: `/usr/share/fonts/.../sand-box/google/...` 경로는 이 환경에 없다. Archivo Black/Montserrat/Noto Sans KR을 OFL로 확보해 `paths.py`가 해석하도록 고쳤다(원본 경로가 있으면 그쪽이 우선).
- Esri 타일·Coggnize 워터마크는 계속 금지(`QC_RULES.md` `NO_ESRI_TILES` / `NO_COGGNIZE_WM`).
