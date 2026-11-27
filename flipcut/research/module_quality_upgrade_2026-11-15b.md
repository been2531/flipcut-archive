# ggt_template 모듈 품질 고도화 — 2026-11-15 (2차)

로컬 `/workspace/flipcut-archive/ggt_template`만 수정. `git commit`/푸시 없음, MP4 렌더 없음(`--stills-only`만).
검증: `incheon_1950` · `diomede_gap` · `hormuz_chokepoint` · **신규 `fundy_tide`(3번째 80초)** 모두 QC blocking 0 · ASSET_REUSE blocking 0,
`run_demos()` 8/8 blocking 0 (network·flow·heatmap·timeline·story·boundary·label·camera).

## 1. 지시된 4개 결함

| # | 결함(측정) | 수정 | 파일 |
|---|---|---|---|
| 1 | `blueprint`/`sand`/`sepia`/`dark` 판이 4096px 세계 마스크를 최대 135× 업샘플 → 2° 카메라에서 Diomede 섬(이야기의 주인공)이 뭉개지거나 사라짐 | `land_field_vector()` — NE **10m admin-0** 폴리곤을 프레임 해상도로 직접 래스터화(2× 슈퍼샘플 → LANCZOS). `cam.k < 0.42`(≈3× 이상 업샘플)에서 자동 사용, 세계 스케일은 기존 래스터 유지. 0.44s/프레임(hd 2.2) | `modules/basemap_style.py` |
| 2 | models3d 프롭에 그림자가 **아예 없음**(“플레이트에 베이크됨” → 실제로는 본체 크롭에서 잘려나감) | `_ground_shadow()`: 본체 실루엣을 광원 방향으로 **투영(shear+squash)** 해 긴 그림자 + 접지 그림자, 바다 프롭은 수면 반사. 어두운 판에서는 그림자 대신 **빛 웅덩이**. `_rim_light()`로 좌상단 림 추가 | `modules/extras.py` |
| 3 | `sepia` 광역(hd 7.6)에서 종이 텍스처가 카무플라주처럼 얼룩 | 저주파(1.6–7px) 성분만 카메라 광역도에 비례해 감쇠(최대 0.30×), **고주파 이빨은 유지·증폭**(PLATE_STYLE tooth 게이트 2.39 ≥ 2.0, 임계값 변경 없음). 바다 톤 0.26→0.38로 밝혀 뭉개진 흑갈색 제거, 해안 잉크를 헤일로 **뒤에** 그려 선이 살아나게 | `modules/basemap_style.py` |
| 4 | `WordmarkHook`가 밝은 판/해안선 위에서 묻힘 | 기본 소프트 섀도(0,5,blur9,α150) + `_wm_scrim()`: 판의 휘도와 글자 휘도 차가 46 미만일 때만 뒤에 페더 스크림. 지도 라벨도 회색 UI 칩 → **세리프 + 소프트 섀도**, 배경 휘도로 크림/잉크 자동 선택 | `modules/refdevices.py`, `modules/extras.py` |

## 2. 레퍼런스 눈높이 추가 수정

- **타이포그래피**: 캡션 6px 검정 스트로크 → 2px + 소프트 섀도(`story._apply_captions`). 지도 라벨 `labels.propose` 기본 세리프(Playfair) + 섀도, 스트로크 6·7 → 2. `refdevices._face('montserrat')`가 Archivo Black으로 떨어지던 버그 수정(리더 라벨이 포스터 헤드라인처럼 보이던 원인).
- **위성 판 마감**(`satellite_finish`): 10m 해안 잉크(두께 = 지역 육지 두께에 비례, 작은 섬은 0.22×) + 바깥 에코 + 얕은 바다 셀프 + 육지 블루 스펙클 제거 + 약한 비네트 + 랜드 채도/명도 한 단계 하향(Landsat 육지가 레퍼런스보다 밝고 쨍함). copy 모드에서는 비활성(동결 증거 보존).
- **국가 외곽선**: 흰색 5px + 21px 글로우 밴드 → 4px 코어 + 7px/34% 헤일로(`boundary._glow_outline` ours 분기, copy 분기 불변).
- **해치**: 알파 파라미터화(기본 0.52) — 국가 전체를 주황으로 덮던 문제.
- **TideGauge**: 물 시트 세로 그라디언트 + 메니스커스, 라벨을 원 안 스트로크 텍스트 → **세리프 56px + 소프트 섀도**로 디스크 위.
- **RoadSign**: 3° 기울기 + 드롭섀도(스티커 → 지면에 꽂힌 표지).
- **플레이트 크로스페이드**: 모듈이 자체 창(`t1`/`dur`, plate는 `blend`)을 지정할 수 있게 해 `PLATE_STYLE 0.10s gap` 차단을 정면 해결(임계값 무변경).
- **지역 판 추가**: `fundy_bm8`(NASA Blue Marble z8, PD) — `tools/prep_region_plates.py` SPECS + `NE_WANT`에 Canada 추가(캐나다가 마스크에 없어 바다 98.8%로 나오던 버그).

## 3. 3번째 80초 에피소드 — `episodes/fundy_tide`

`story.json` + `sources.json`. 82초, 10비트: sand → (sand) → (sand) → (sand) → (sand) → (sand) → (sand) → blueprint → **sepia** → dark.
동원 기기: **TideGauge(480px)** · **RoadSign(320)** · **ArchivePhotoCard(470, PD NASA 컷)** · **IconBubble ×3(132px, stand 140–150)** ·
**MarkerOval** · 큐레이티드 화살표 2기(다단, 28px·(251,215,2)·α190 그림자) · CountUpPictogram · MeasureArrow · Timeline(1604) · WordmarkHook ×2 · LeaderLabel.
새 자산: `assets/graphics/fundy_minas_nasa.jpg`(지역 판 크롭, NASA PD) — 라이선스 표기 필요.

## 4. 남은 한계(정직 기록)

- `sand` 판의 육지는 여전히 레퍼런스보다 평평하다(NE2 저주파 음영만). 지형 디테일은 위성/세피아 판에서만 산다.
- 위성 판 10m 해안 잉크는 래스터 해안과 1–3px 어긋난다(벡터 vs Landsat). 작은 섬에서는 잉크를 0.22×로 줄여 완화했지만 완전히 없애려면 래스터 해안을 벡터로 대체해야 한다.
- `blueprint` 판의 두 섬은 이제 보이지만 20–40px 크기라 여전히 작다(과장 확대는 미적용).
- `sepia` hd ≤ 3에서 tooth가 1.6–1.7로 떨어진다(게이트 임계값은 그대로 2.0). 해당 에피소드는 hd 6에서만 세피아를 쓴다.
- `fundy_tide` 화살표는 게이트(FORCE_AREA ≥10,000px²)와 카메라 풀아웃이 충돌해 지리적 스팬을 1.0°까지 늘렸다 — 실제 보어 구간(수십 km)보다 길다.
