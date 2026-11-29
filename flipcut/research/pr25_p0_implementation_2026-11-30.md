# PR #25 리뷰 P0 구현 결과 — 구조 수정·학습표 연결 (2026-11-30)

- 브랜치: `fix/pr25-hormuz-typo-heading` (PR #26, 머지 금지)
- 기준 요청서: `flipcut/research/pickle_request_pr25_review_2026-11-29.md` §7.2 P0 1–3, §7.3, §8, §10.5 P0
- 검증: `pytest` 257 통과 · `red_sea --qc-only` PASS(camera/label/bot) · `build_learned_bot_requests.py --check` OK
- 비교 시트: `/workspace/downloads/flipcut_p0_fix_compare.jpg` (before = d541a08, after = 이 커밋, 같은 스펙·같은 플레이트)

## 1. 배 경로 인덱스 단조성 (G-SHIP-MONO)

| | before (d541a08) | after |
|---|---|---|
| b04 줌 21–28 s `traveler.s` (30 fps) | 322 → 302 → 271 → **253** (줌인 때 뒤로 끌림) | 322 → 365 → 365 (앞으로만, 레인 끝에서 정지) |
| G-SHIP-MONO | (게이트 없음) | backwards 0 / jumps 0 (intervals 229) |

- `episode_render._lane_bounds`: `m = 140.0` 상수 제거 → **선체 화면 길이의 절반**(`0.5 × hull_px`)을 여백으로.
- `_draw_ship`: `min(max(s, lane_lo), lane_hi)` 클램프 제거. `s_max = max(s_now, lane_hi)`라 인덱스는 절대 줄지 않고, 레인이 뒤로 줄면 그 자리에 멈춘다. 프레이밍 밖이면 그리지 않고 `visible=False`로 기록만 한다(요청 §7.2-1(ii)).
- 재배치는 카메라 **컷 윈도우 안에서만** 허용: `camera_planner.EventCameraPlan.in_cut(t)` (cut 세그먼트가 유일한 근거).
- `modules.GeoPathTraveler`: 이동 예산을 `cap/fps`(호출당 1프레임) → `cap × 실제 경과 시간`으로. 0.2 s QC 리플레이가 영상보다 30배 느리게 배를 움직이던 문제(트레이스·픽셀 불일치의 한 축)를 없앴다. 30 fps 렌더에서는 값이 동일하다.
- `TravelFrame.motion_trace`에 `s`(경로 인덱스)와 `px_per_idx`(정지 카메라 기준 이동 호길이)를 기록 → G-SHIP-MONO가 화면 이동(카메라 팬)과 항해를 구분해 판정.

## 2. 항로선 연속성·z-order (R-ROUTE-1, R-Z-1)

- `frame()`에서 `gap_line_entries`(라벨 아래 노크아웃) 호출 제거. `_paint_route_strokes`는 큐에 쌓인 폴리라인을 **그대로** 그리고, 그린 조각(`painted`)과 전체(`pts`)를 `renderer.route_strokes`에 기록.
- `_queue_route_stroke`의 `gap: True` 장애물 항목은 이제 배치 점수에만 쓰이고, `revise_line_occ`는 선 교차를 `line_occ`로 **기록만** 한다(숨김 판단 없음).
- `suppress_occluded`는 자산 박스 점유(`occ`)만 본다 → 항로선 위 라벨을 지우지 않는다.
- 배경·자산·화살표·글자 순서는 기존 그대로이며, `frame()`이 `layer_order`를 기록하고 `_assert_zorder()`가 글자 이후 합성을 `captions`/`ending_fade`로 제한(R-Z-1, 런타임 assert).
- `G-ROUTE-CONTINUITY` 신설: 기록된 폴리라인 대비 안 그린 길이 `label_gap_px`(이제 항상 0) / `worst_gap_px` 판정. red_sea 436 스트로크, 끊김 0.

## 3. 라벨 정지·ink-픽셀 일치·그려지지 않는 라벨

- **히스테리시스**(`modules.LabelSmoother.place`): `tr.drawn`이면 현재 오프셋이 자산에 가려지지 않았고(`occ ≤ 0.02`) 밴드 안일 때 **그 자리를 유지**한다. 예전에는 `frozen`(카메라 이동 중)일 때만 유지해서, 정지 앵커의 숫자가 19.6 px/s로 미끄러졌다(§7.1-c). 항로선·해안선은 이동 이유가 아니다(선호도일 뿐).
- **홉은 시간 기반**: `drift_px_per_frame × (dt×30)` — 0.2 s 리플레이에서 6배 느리게 미끄러지던 문제 제거.
- **ink = 실제 그려진 글자 박스**:
  - `TextStyles.ink_size()`가 문자열 블록을 실제로 한 번 그려 `alpha ≥ 0.5` 박스를 측정(캐시). 기울어진 두 줄 블록이 회전 사각형을 다 채우지 않아 생기던 최대 30 px 오차 제거.
  - `TextStyles.draw()`는 **그려진 잉크 박스 중심**을 요청 좌표에 맞춰 붙인다(em 박스 앵커와 글자 박스는 다른 사각형).
  - `_queue_label`도 측정된 `block_w/h`를 넘겨 배치·클램프·게이트가 같은 사각형을 본다.
  - 결과: `G-LBL-INK-MATCH` p95 **0.5 px** (요청 측정 26–35 px, 정지 라벨 p95 3 px 이내).
- **그려지지 않는 라벨**: `historical_look_only` 종류가 현대 look에서 어두운 채움을 쓰던 경로를 없애고, 억제는 `suppress_occluded` 한 곳에서 trace alpha와 draw 레코드 alpha를 함께 0으로 만든다. 픽셀 기준 `G-TXT-INK-VISIBLE` 신설(alpha ≥ 0.5 전수, 대비 < 1.5면 FAIL): red_sea **458/458 통과**.

## 4. 학습표 단일 출처 (G-LEARN-USED)

- `learned_text_styles.historical_look_only`: 현대 look에서는 그 종류를 **그 look에서 가장 많이 측정된 밝은 종류**(satellite = `place`, n=63)의 fill/outline/shadow로 그린다. 종류 이름 분기 없음(특수 장면 전용 종류와 다른 look 종류는 후보에서 제외). → event_title 대비 2.6 → 6.89, 'NOV 2023' 1.14 → 가시.
- `stem_h` → 가변폰트 `wght`: `_stroke_ratio`(요청서 `stroke_style.py`와 같은 거리변환 능선 정의, 320 px 프로브)로 가중치별 획/높이 곡선을 측정하고 목표 `stem_h`에 가장 가까운 축값을 고른다. 고정 800 없음, 표에서만 계산.
  - red_sea: place/quantity/percent/count 485, country 410, water_body/date/event_title 385 (이전 전부 400). 종류 간 비율 spread **1.143 ≤ 표 1.182**(G-TXT-WEIGHT PASS).
- `learned_rhythm.transition_rule`: `camera_planner`의 `ZOOM_THROUGH_MIN_SPAN_RATIO` / `ZOOM_THROUGH_MAX_DUR_S` / `CUT_CENTER_SHIFT_VIEWS` 상수 삭제. `style_system.load()`의 표 값만 읽고, 표가 없으면 추측 대신 예외.
- `learned_audit.py`: 표를 `Tracked` 매핑으로 넘겨 **값을 실제로 꺼낸 경로만** 소비로 집계(`__getitem__`/`get`/`items`/`values`; `keys()`는 제외). 표에 `consumers` 선언을 두고, 미소비·미선언 키가 있으면 `G-LEARN-USED` FAIL. red_sea: text_styles 532 leaf / rhythm 118 leaf **미소비 0**.
- `build_learned_bot_requests.py`: TEXT·RHYTHM에 `consumers`(render / qc_only / meta, `kind_fields` 포함) 추가, `contrast_safe.present_min_ratio=1.5`·`ink_match_tol_px=3.0` 추가. `--check`가 **바이트 일치 + 연결 표의 모든 최상위 키 선언**을 함께 검사.

## 5. 게이트·테스트

신설/재정의 게이트: `G-SHIP-MONO`, `G-ROUTE-CONTINUITY`, `G-LBL-REST`, `G-LBL-INK-MATCH`, `G-TXT-INK-VISIBLE`, `G-TXT-WEIGHT`, `G-LEARN-USED`, `G-TXT-CONTRAST`(선언 fill 비교 → **측정 픽셀 대비 p10**, 전수).

| 게이트 | red_sea 결과 |
|---|---|
| G-SHIP-MONO | PASS · backwards 0 / jumps 0 |
| G-TXT-CONTRAST (픽셀) | PASS · p10 place 5.09 / number 4.97 / water_body 5.15 / country 3.21 / event_title 6.89 (기준 3.0) |
| G-TXT-INK-VISIBLE | PASS · 458/458 |
| G-LBL-INK-MATCH | PASS · p95 0.5 px |
| G-TXT-WEIGHT | PASS · 1.143 ≤ 1.182 |
| G-LEARN-USED | PASS · 미소비 0 |
| G-ROUTE-CONTINUITY | PASS · 436 스트로크, 끊김 0 |
| G-ASSET-BEAT | WARN · framed_out 3 (b05/b05b/b06: asia_container가 프레이밍 밖) |
| G-LBL-REST / G-LBL-ANCHOR / G-LBL-OCC / G-LBL-DWELL | PASS |

- `tests/test_p0_structure.py` 18건 추가: 배 인덱스(역행·컷 재배치·캡 초과 점프), 항로 연속성·레이어 순서, 라벨 히스테리시스·REST(홉 지속), historical_look_only 대체, stem_h→wght, ink=픽셀, 카메라 표 단일 출처, G-LEARN-USED, `--check` 선언, 픽셀 대비/가시성.
- 기존 knockout 테스트 2건은 R-ROUTE-1 규칙으로 교체.

## 6. 남은 것 / 미확정 (이번 범위 밖)

- **G-ASSET-BEAT WARN**: `asia_container`가 b05/b05b/b06에서 화면 밖(요청 §7.2-1(ii)가 허용한 숨김). 카메라 프레이밍에 살아 있는 이동체를 포함하는 (i) 방식은 P1(플래너 제약)로 남는다.
- **G-NUM-ANCHOR WARN**(기존): 화면 고정 숫자 4/9 — 이번 변경과 무관.
- **G-REF-CUT WARN**(기존): 컷 길이 중앙 6.05 s vs 레퍼런스 p90 4.6 — §2 리듬(전환 수) 작업은 P2.
- `learned_asset_placement`/`attack_effects` 등 나머지 학습표의 소비 감사는 아직 범위 밖(`G-LEARN-USED`가 SKIP 사유와 함께 표기).
- 글로우 필드는 비어 있다(측정 선행 조건). 굵기·외곽선·대비 규칙만 적용.
