# FlipCut 배치 QC 체크리스트 (합격 기준)

`BATCH_QC_REPORT.md`의 모든 판정은 이 체크리스트의 항목 ID로 기록된다.
기준값은 전부 실측·기존 게이트에서 가져왔고, 출처를 함께 적는다.


## A_script_binding

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| A1 | 카메라 세그먼트가 비트 이벤트에 바인딩 | 모든 transition/route/hold 세그먼트 reason이 비트 이벤트를 가리키고, 고정 타이머·좌표 하드코딩 세그먼트 0건 | camera_policy.target_and_timing_binding=event_bound_only (PR #16 검수에서 코드 확인) |
| A2 | 플랜 좌표 유한·범위 내 | 모든 세그먼트 state가 유한값이고 lon ∈ [-180,180], span ∈ (0, 90] | camera_planner 좌표계 |
| A3 | 라벨/숫자 개수·프레임 안·상단 14% 비움 | 동시 라벨 ≤4, 모든 라벨 bbox가 프레임 안, y_frac ≥0.14 | geoglobetales_presets.qc_thresholds.caption_and_labels |
| A4 | 자막 청크가 낭독 단어를 빠짐없이 덮음 | 청크 단어 합 == 낭독 단어 수, 청크당 ≤4단어, 청크 폭 ≤848px | render_full_episode.caption_chunks + rules.yaml subtitle_max_width_px |

## B_terrain

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| B1 | 영토 스플라인 면적 보존·공유 국경 중복 없음 | 면적 보존 0.985~1.015, 스무딩으로 늘어난 겹침 ≤40px²/1kpx, 최대 편차 ≤2.5px | spline_polygon.spline_qc (Chaikin 3.9% 수축·10.5px² 겹침 대체) |
| B2 | Hillshade 지형 기복이 살아 있음 | 지도 영역 Laplacian std ≥ 8.0 (납작 2D 판정선) | qc_side_by_side.compare_pair flat_2d_map(<8 vs ref ≥12) |
| B3 | DEM 바다 잡티 정리 | 판 메타에 speckle 정리 기록이 있고, 남은 소형 성분 ≤20개 | prep_terrain_borders.clean_speckles (PR #16 검수 462개 지적) |
| B5 | 엣지 늘어짐(스미어) 없음 | 프레임 외곽 5%에서 16px 이상 동일값 반복 픽셀 비율 ≤2% | rules.yaml motion_strip_qc.edge_smear_px_warn (판 미커버 시 BORDER_REPLICATE 스미어) |
| B4 | 판 업스케일 한계·국경 두께 | 업스케일 ≤1.6배, 화면 국경 두께 0.8~4.5px | multi_plate.UPSCALE_CAP / BORDER_PX_BOUNDS_1080 |
| B6 | 가로/세로 주기성 밴딩 없음 (Banding Index) | BI = max(전폭 행/열 단차/2.0 luma, 주기성 단차 진폭/0.10 × 가시성(밝기 진폭/1.2) × 반복상관) ≤0.6 PASS, ≤1.0 WARN, >1.0 FAIL (반복상관 = 같은 주기에서 프로파일 자기상관, 한 번뿐인 해안선·국경은 제외) | qc_checklist.banding_metrics — 합성 주입 캘리브레이션(2 luma 주기 밴딩 → BI 1.1, 2 luma 타일 단차 → BI 1.0), 30케이스 실측 0.03~0.78 |

## C_assets_linework

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| C1 | 측정선이 얇은 GGT 클래스 | 측정선 전체 두께 ≤5.0px (코어 2.2±0.8), 기존 10px 케이싱 대체 | linework_policy.measurement_line.qc_bounds_px |
| C2 | 측정선 양끝 눈금 존재 | 양끝 tick 길이 ≥6px, tick 두께 ≤3px | linework.measurement_line (tick 9px/2px) |
| C3 | 측정선 라벨 겹침 0px | 라벨 bbox와 선 bbox 교차 면적 0px², 라벨이 안전영역 안 | GGT 문법(박스 없는 스트로크 라벨) |
| C4 | 에셋 앵커·접지 | 스프라이트 접지점과 경로점 오차 ≤2px, 물/땅 판정 일치 | modules.contact_shadow/ground_water · PR #18 wake/asset 검수 |
| C5 | 헤일로·글로우 과하지 않음 | 고채도 픽셀 비율 ≤0.32 (네온 금지) | presets qc_thresholds.palette.sat_hi_frac_max |

## D_captions

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| D1 | 자막 중심 y 고정 | 자막 잉크 중심 y ∈ [1340,1465]px | ggt_precision caption_1080p_y_range |
| D2 | 자막 y 지터 | 케이스 내 샘플 프레임 자막 baseline 범위 ≤4px(경고)/8px(실패) | rules.yaml motion_strip_qc.subtitle_y_jitter_px_* |
| D3 | 자막-라벨 겹침 0px | 자막 bbox와 라벨/측정선 라벨 bbox 교차 면적 0px² | 사용자 지시: 겹침 0px |
| D4 | 자막 안전영역 | 좌우 여백 ≥40px, 하단 8% 미침범 | rules.yaml / GGT 문법 |
| D5 | 자막 폭 한계 | 한 줄 폭 ≤848px | rules.yaml motion_strip_qc.subtitle_max_width_px |

## E_camera_motion

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| E1 | 단일 글라이드 길이 | 최장 연속 이동 ≤5.5s (실측 p90), 경고 ≥4.0s | presets camera_policy.qc_bounds.max_single_glide_s (글라이드 실측 p90) |
| E2 | 홀드·정지 비율 | 홀드 0.45~2.5s, 정지 비율 0.043~0.389 | presets qc_bounds |
| E3 | 줌·팬 속도 상한 | zoom p90 ≤73.5%/s, pan p90 ≤0.376 H/s | presets qc_bounds |
| E4 | 블랙 프레임 없음 | 샘플 프레임 평균 luma ≥30 | QC 게이트(고장 판정) |
| E5 | 플리커·플래시 없음 | 연속 샘플 luma 차 ≤40, 국경 플리커 ≤0.20 | rules.yaml border_flicker_rel_warn |
| E6 | 줌 감속 커브(exp_out) | 이동 구간 전반/후반 속도비 ≥0.8 (전면 감속) | presets easing_front_to_back_ratio p10=0.804 |

## F_audio

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| F1 | 음량·페이스·싱크 | LUFS -16~-12, 발화 175~210 WPM, 자막 단어 타이밍 오차 ≤120ms | qc_audio_pace / render_event_test (MP4 필요 → 스틸 배치에서는 SKIP) |

## G_zoom

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| G1 | 줌인·줌아웃 혼합 | 줌인/줌아웃 세그먼트 모두 존재, 비율 0.3~3.0 | GGT 실측 moving_frac·zoom 방향 분포 |
| G2 | 줌 중 해상도·블러 | 모든 샘플에서 판 업스케일 ≤1.6배(캡), INTER_AREA 다운스케일만 | multi_plate.plate_cap |

## H_asset_motion

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| H1 | 에셋 이동이 대본 이벤트에 붙음 | 이동 시작 시각과 이벤트 시각 차 ≤0.15s | camera_planner 이벤트 바인딩 검수 |
| H2 | 에셋 이동 속도 상한 | 경로 이동 속도 ≤1.2 H/s, 프레임 간 점프 ≤80px | modules.GeoPathTraveler cap |
| H3 | 에셋-라벨 겹침 0 | 에셋 bbox와 라벨 bbox 교차 0px² | label_layout.place_all (occluded_frac) |

## I_script_flow

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| I1 | 훅(0~3초) | 0.4s 이전 자막 노출, 첫 3초 모션 버스트 ≥2 | presets qc_thresholds.hook_first_3s |
| I2 | 문장 속도·비트 길이 | 175~210 WPM, 각 비트 길이가 씬 타입 p10~p90 안 | rules.yaml scene_type_ranges |
| I3 | 줄바꿈·고아 단어 | 청크가 단어 경계에서 끊기고 고아 1단어 청크 0건(마지막 제외) | caption_chunks |
| I4 | 팩트-지도 매칭 | 숫자 라벨 텍스트가 해당 비트 낭독문에 등장, 라벨 좌표가 비트 bbox 안 | scene spec 이벤트 ↔ 낭독문 |

## J_pacing

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| J1 | 샷 체류 시간 분포 | 비트 길이 중앙값 5~12s, p10 ≥3s, p90 ≤18s | GGT 67~101s / 15비트 실측 |
| J2 | 지루한 무변화 구간 | 최장 무변화(정지+무자막변화) ≤3.0s | max_hold 2.5s + 여운 0.5s |
| J3 | 비트 전환 SFX 커버리지 | 모든 비트 시작에 SFX 큐 1개 이상 | render_full_episode sfx_plan |

## K_reference_measured_3items (2026-12-02)

레퍼런스 10편(Coggnize 카탈로그)을 직접 재서 채운 3항목. 원본: `inputs/ref_measure_3items_2026-12-02/`
(`SUMMARY.md`, `ref_measure_summary.json`). 측정 코드는 `scripts/`에 그대로 보관.

| ID | 항목 | 합격 기준 | 기준 출처 |
|---|---|---|---|
| K1 | 내레이션–시각 커버리지 | `qc_narr_visual` V1 커버리지 ≥ 0.928(PASS) / ≥ 0.885(WARN) / 미만 FAIL (구간 = 문장) | ref_measure_summary.json `A.sentence.v1_coverage` n=10 min 0.750 / p25 0.885 / p50 0.928 / p90 1.0 — 같은 `qc_narr_visual.py` 검출기를 레퍼런스에 그대로 import 해 측정 |
| K2 | 밀도(elements/min) | **레퍼런스 목표로 쓰지 않음** — 우리 값만 측정치로 보고(WARN) | SUMMARY.md §A: 금·빨강 마스크가 레퍼런스의 황록 지형·빨간 면 채움·노란 네온을 잡아 편별 마스크 면적 p50 6%(최대 16%), 87–524개/분. 우리 32개/분과 비교 불가 |
| K3 | 네온/글로우 라벨 | 글로우는 형식 문법이 아니라 **선택 장치**: 레퍼런스 전체 스타일 라벨 504트랙 중 글로우 26.6%(네온 후보 49.4%), 흰 글자+검정 외곽선이 다수(외곽선 있는 트랙 57%, 그림자 12%) | ref_measure_summary.json `B` — 우리 폰트 장치(흰 채움 + 3px 다크 컨투어, 글로우 없음)는 레퍼런스 다수파와 같은 쪽. 네온 후보 대비 p50 4.68 ≥ 우리 `contrast_safe.min_ratio` 3.0 |
| K4 | 경로선–라벨 노크아웃 | 라벨 아래 경로선을 **지우지 않는다**(글자를 선 위에 얹는다) — R-ROUTE-1 유지, 노크아웃 0건 | ref_measure_summary.json `C`: 자동 6건 + 육안 검토 전부 노크아웃 없음(점 중심 edge p50 17.6px, 노크아웃 반경 19px 안쪽 5/6). n=6이라 px 임계는 만들지 않고 R-ROUTE-1 근거로만 사용 |
