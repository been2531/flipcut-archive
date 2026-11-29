# PR #25 리뷰 요청서 구현 결과 (2026-11-29)

- 요청서: `flipcut/research/pickle_request_pr25_review_2026-11-29.md`
- 대상 브랜치: `fix/pr25-hormuz-typo-heading` (헤드 `80f59ac`)
- 검증 환경: 로컬 `--qc-only` 재현 + 구간 렌더(`--from-s/--to-s`) + 모션 스트립. 플레이트는 로컬 재생성(hormuz 포함).
- 비교 시트: `downloads/flipcut_pr25_review_compare.jpg` (레포 사본 `evidence/pr25_review/compare_v8c_vs_fix.jpg`)
- 진단 증거: `evidence/pr25_review/edge_smear_diagnose.json` (+ 스크립트)

## 0. 측정 한계 (먼저 읽을 것)

레퍼런스 MP4(`ggt_refs`, `ggt_japan`)가 이 호스트에 **없고** YouTube 다운로드도 봇 차단에 막혔다.
따라서 요청서가 요구한 **신규 레퍼런스 실측**(§1.4-1 화살표 대상 추적 비율, §1.4-4 선체 동시 노출
비율, §3.1 레퍼런스 가시 alpha)은 이번에 할 수 없었다. 대신 **레포에 커밋된 실측치**를 분포
근거로 썼다 — `evidence/pr25_review/arrow_summary.json`(ref 6편, 4fps 금색 화살표 검출 = 하한값),
`evidence/pr25_review/rhythm.json`(ref 6편), `learned_coverage.motion.ident_hold_s`(0.8–1.2s).
측정하지 못한 값은 표에 `status: "unmeasured"`로 남기고, 게이트는 그 값으로 FAIL하지 않는다
(요청서 §1.5 지시). 새 레퍼런스가 들어오면 `arrow_summary.json` 수치만 갱신하면 된다 —
렌더 코드는 테이블만 읽는다.

## 1. 화살표 — 지도 고정 주석으로 (사용자 확정 반영)

사용자 판단(2026-11-29): *"이미 항로 같은 그래픽 선이 그려져 있는데 황금색 이동선을 또 보여주려고
하니까 이상했고, 꼬불꼬불한 지역에 배 움직임에 따라 황금선이 같이 움직여져서 더 이상했던 것 같다."*

- `learned_asset_placement.json → visibility.flow`
  - `block_object_following: true`, `suppress_when: ["route_line_drawn", "single_hull_follow"]`,
    `allowed_only_in: ["formation_move","front_shift","coordinate_annotation"]`,
    `aesthetic_decision`(사용자 문장 요지), `follow_ratio_ref.status = "unmeasured"`.
  - `heading_arrow`: `draw_on_s 0.7–1.1`, `event_len_s {p50 1.0, p90 1.625, max 1.75}`,
    `events_per_min {p10 1.3, p50 3.5, p90 5.9}`, `arrow_time_frac_max 0.046`, `max_simultaneous 2`,
    `anchor: "map"` — 모두 `arrow_summary.json` 6편 분포에서.
- `episode_render.py`
  - `_heading_arrow`는 **항로선이 그려진 비트, 또는 선체 1척을 따라가는 비트에서 아예 호출되지 않는다**
    (`_flow_suppressed`). 남은 경로는 좌표 고정 주석(편대·전선 이동)뿐이며 그때도 이벤트 예산을 쓴다.
  - 이벤트는 **지도 좌표에 고정**(`_flow_anchor`: 경로 인덱스 기준 전방 지점) — 선체가 지나가도
    화살표는 그 자리에 남는다. 그래서 "배를 따라오는 금색 선"이 구조적으로 불가능하다.
  - 이벤트 예산: `max_events = events_per_min.p90 × 분`, `총 노출 ≤ arrow_time_frac_max × 길이`,
    최소 간격 `dur/max_events`. red_sea 기준 상한 8개/3.97s → 실제 0개(규칙상 억제).
  - `heading_records`에 `ax/ay/hx/hy/anchor/event/draw_frac`를 남기고, QC JSON의
    `bot_requests.heading_runs`가 `asset`별 연속 구간 `(t0,t1)`·`arrow_disp/hull_disp/follow_ratio/
    offset_drift`를 기록한다 (측정용).
- 게이트
  - `G-ARROW-FOLLOW`: 화살표 중심이 선체와 **정확히 같이 움직이면**(양축 2px 이내) FAIL.
    레퍼런스 비율은 미측정이라 추측 임계값은 넣지 않았다(밴드 비교는 하지 않음).
  - `G-ASSET-FLOW`: 화살표 예산(개수·총 노출시간·프레임 상한) 초과 시 FAIL. 항로선이 있는
    에피소드에서 화살표 0개는 이제 **N/A**(규칙이지 공허 PASS/FAIL이 아님).
- 결과: red_sea 기록 화살표 **169개/142프레임 → 0개**. panama·hormuz 동일.

## 2. 리듬·속도감 — 학습 테이블 + WARN 게이트 + 전환 종류 규칙

- 신규 테이블 `learned_rhythm.json` (생성기 `build_learned_bot_requests.py`, `--check` 바이트 일치):
  `bands`(전환/분 p10 3.0·p50 18.5·p90 24.6, 비트 샷 p10 0.75·p50 2.1·p90 9.0, 카메라 이동/분,
  이동 길이, 줌 p90 p10 49.5, 팬 p90 p10 0.389, static_frac p90 0.495, static_run p90 6.0),
  `transition_types`(zoom_through 14/17, 33/38 = 0.82–0.87, 2편만 타입 집계), `qc`(전부 WARN 전용),
  `motion`(speed_tau 0.4 = ident hold p10), `transition_rule`.
- `qc_motion_strip.measure_rhythm()` + `rhythm_checks()`: 영상에서 같은 `segment_scenes` 검출기로
  리듬 지표를 재고 위 분포와 비교해 **WARN만** 낸다(FAIL 없음, 중앙값 목표 없음).
  동작 확인(red_sea 30–36s 클립): 전환/분 10.0 PASS, 샷 중앙 2.5s PASS, 줌 p90 59.1 PASS,
  **팬 p90 0.155 WARN**(레퍼런스 p10 0.389 — 우리 팬이 여전히 느리다). 이 WARN이 남은 §2 과제다.
- 전환 종류 선택 규칙(`camera_planner.transition_kind`): 스팬비 ≥1.5 & 창 ≥0.5s → `zoom_through`
  (선형 브리지, 감지기 120%/s 문턱을 넘는 균일 줌), 중심 이동 ≥1 뷰 → `cut`, 그 외 `glide`.
  비트 예산은 건드리지 않는다 — 브리지를 홀드로 압축하면 static_ratio 가 0.19→0.44 로 올라
  기존 카메라 게이트를 넘는다(실측). 계획 결과 red_sea 16 zoom_through / 27 glide 등, 계획 메트릭은
  HEAD 와 사실상 동일(줌 p90 58.2→59.6).

## 3. 개별 실패 2건

### 3.1 panama G-NUM-NOOVERLAP (t=30.4) — 배치 + 판정 정의

- 원인: "Atlantic"(앞 비트에서 유지 중이라 이번 프레임 요청 목록에 없음)의 **예약 박스**와 숫자
  블록의 예약 박스가 4px 겹쳤다. 글자 잉크끼리는 7px 떨어져 있었다(alpha 0 프레임).
- 수정 1(레이아웃, `modules.LabelSmoother._separate_numbers`): 화면에 남아 있는 **요청 없는 라벨의
  ink 박스**까지 회피 대상에 넣고, 이격 기준을 학습값 **ink 4px**으로 통일. 이동 후 다른 텍스트와
  다시 겹치지 않는 쪽만 채택.
- 수정 2(판정, `G-NUM-NOOVERLAP`): 겹침을 **예약 박스가 아니라 글리프 ink 박스**로 판정.
  alpha 0 프레임을 예외 처리하지 않는다 — alpha 0 이어도 ink가 겹치면 그대로 FAIL이므로
  "실제 겹침 미은폐" 회귀 테스트가 성립한다(테스트: `test_pr25_number_ink_overlap_still_fails`).
- 결과: panama `numeric_records 74, overlaps 0` **PASS**.

### 3.2 hormuz edge_smear 22px (t=60.8) — 측정 결함 (B) 로 확정

- 같은 프레임(t=58.0 대비) 플레이트 경계: `edge_smear_diagnose.json` — t=60.7 프레임의 뷰는
  `hormuz_z8t0` 가 덮고, **하단 마진 1063.7px · 상단 25.2px**. 즉 아래쪽으로 플레이트를 넘지
  않았다 → (A) 실제 이탈 아님.
- 원인: 그 프레임은 엔딩 페이드로 평균 luma 15.5. 행간 차이가 전부 0.16 미만이 되어 "평평한 행"이
  끝까지 이어지고, 밝기만 다를 뿐 기하학적 스미어는 0이다. 페이드 배율 스윕(같은 프레임 ×1.0→×0.08)에서
  구 검출기는 14.8 luma 에서 4px, 10.3 luma 에서 8px 를 보고했고 지도가 보이는 프레임은 전부 0px.
- 수정(`measure_edge_smear`): 가장자리 바깥 3행의 평균 밝기가 문턱 미만이면 그 가장자리를
  `skipped_edges`로 건너뛴다(문턱은 같은 에피소드 실측: 콘텐츠 프레임 ≥79 luma, 페이드 15.5).
  `evaluate_motion_strip`은 클립 자체의 중앙 밝기 × 0.4 를 페이드 하한으로 넘겨, 밝은/어두운 작품
  모두에서 같은 규칙이 성립한다.
- 결과: hormuz 테일(55.5–60.98s) 모션 스트립 **PASS**, 최대 가장자리 스미어 0px. red_sea 테일 최대 6px
  (경고 12px 미만). red_sea 중간(30–36s) 스트립 전 항목 PASS.
- (A) 였다면 넣었을 카메라 마진 제약은 근거가 없으므로 **넣지 않았다**.

## 4. v8c 회귀 — 구조적 원인 2건 + 비트별 방어

1. **다른 선체까지 ident 배율로 확대** (`IdentZoom.size_px`): ident 줌 비트에서 식별 대상이 아닌
   선체도 `design × factor` 로 커졌다 — galaxy(264/124=2.13×) 비트에서 컨테이너선이 108→**229.9px**.
   이제 식별 대상만 커지고 나머지는 학습된 아이콘 크기를 유지한다(레퍼런스가 5–40° 스팬에서 선체
   크기를 일정하게 두는 것과 같은 규칙). 수정 후 108px.
2. **임팩트 군집 소실** (`op_strikes`): 폭발/연기는 "가장 최신 타격 2건"에만 그려져, 연속 타격 장면에
   불꽃이 1개만 남았다. 이제 살아 있는 임팩트(0.35–3.0s)를 **테이블 정책 `max_concurrent_explosions`(3)**
   까지 모두 그린다 — 비트·시각 하드코딩 없음. t=32 프레임에서 연기 2개 + 미사일 확인.
3. **`G-ASSET-BEAT` 신규 게이트**: 비트가 스테이징한 에셋이 그 비트 구간에 실제로 그려졌는지,
   `strikes` 비트에 공격 마크가 있는지 비트 단위로 검사한다. 에피소드 전체 카운트로 통과하던
   "한 장면만 사라짐"을 잡는 구조적 방어(요청서 §4.2-2).
4. 비교 시트 `compare_v8c_vs_fix.jpg`: v8c(11-26) vs 수정 후 t=3/15/32/38. 남은 차이는 의도된
   타이포(대소문자·청록)와 ident 히어로 크기이며, §6 미적 판단 항목으로 남긴다.
5. **주제 우선 규칙(사용자 추가 지적: "그 에피소드의 주제에 포커스")**:
   - `IdentZoom.opportunities`: `strikes` op의 에셋(미사일·드론)과 공격 태그 비트의 공중/FX 타입은
     히어로 줌 대상에서 제외 — 공격 비트의 주인공은 군집이다(264px 미사일이 습격 장면을 가리던 문제).
     모든 선체는 자기 비트의 `focus_assets`일 때만 히어로가 된다.
   - `G-ASSET-FOCUS` 신규: 공격 비트는 동시 마크 ≥2, 해협/운하 비트는 포커스 박스가 화면 안·상단
     판독 밴드 안(중심에서 ±35%), 히어로는 그 비트의 포커스 에셋일 것. red_sea `max_marks 2`,
     panama/hormuz 위반 0.
   - ident 태그처럼 배를 따라가는 라벨은 학습된 dwell의 **p90**을 쓴다(무버 랙이 정착한 뒤에도
     이름이 읽히도록; p50은 자유 수치용). t=38 "Galaxy Leader / Hijacked" 유지 확인.

## 5. 모션 스무딩 (사용자 추가 피드백)

- `IdentMotion.ease_cap`: ident 캡(28px/s)에서 크루즈 캡(220px/s)으로 **1프레임 점프 → 1차 지연
  (τ=0.4s, 학습된 ident hold p10)** 로 전환. 정지도 같은 τ 로 감속(레인 끝 데드스톱 제거).
- 기수 각도: 고정 인덱스 ±0.2/±0.4 대신 **선체 길이(px)에 해당하는 화면 현(secant)** 으로 계산 —
  조밀한 곡선 해협에서 정점마다 각도가 떨리던 문제를 이동평균으로 없앤다(상수 없음).
- `G-ASSET-MOTION`에 `turn_rate_p90/max`, `speed_p50/p90` 기록 추가로 회귀 관측.
  red_sea `G-ASSET-HEADING p90 17.4°(한도 20)`, `G-ASSET-VISIBLE below_floor 0` 유지.

## 6. 검증 요약 (로컬, `--qc-only`)

| 에피소드 | FAIL | WARN | 비고 |
|---|---|---|---|
| red_sea | 0 | G-NUM-ANCHOR, G-REF-CUT | G-ASSET-FLOW N/A(규칙), G-ASSET-BEAT PASS(공격 비트 마크 87) |
| panama_canal | 0 | G-NUM-ANCHOR, G-REF-CUT | G-NUM-NOOVERLAP **PASS**(겹침 0) |
| hormuz_strait | 0 | G-NUM-ANCHOR, G-TXT-DWELL, G-TXT-SIMUL, G-REF-CUT, G-REF-COLOR | G-ASSET-FLOW N/A, 가장자리 스미어 0 |

- 모션 스트립(구간 렌더): hormuz 55.5–60.98s **PASS**, red_sea 30–36s **PASS**, red_sea 테일 최대 6px.
- `pytest`: 전체 통과(아래 커밋 기준).

## 7. Actions 워크플로 — 토큰/시간 방어 (무인 검증)

`.github/workflows/pr25-rerender.yml` 재구성:

- 트리거: `workflow_dispatch` + `pull_request(paths: flipcut/timelapse/ggt_learning/**)` +
  워크플로 파일 자체 변경 push. 문서·리서치만 바뀐 커밋은 러너를 쓰지 않는다.
- `strategy.matrix.episode: [red_sea, panama_canal, hormuz_strait]`, `fail-fast: false` — 3편 병렬.
  각 레그가 렌더 → `qc_motion_strip` → `qc_audio_pace` → 에피소드별 아티팩트 업로드.
- 후속 `publish_and_notify`(`needs: render`, `if: always()`): 아티팩트 수집 → `ci_sheet.py` 로
  비교 시트 1장 생성 → QC FAIL 이 없는 편만 비공개 업로드 → 텔레그램 **1회**(텍스트 + 시트 사진).
- 자동 재시도·AI 자동 수정 루프 없음: 실패는 사유 요약 1회 알림 후 종료.
- 포크 PR 가드: `workflow_dispatch` 또는 `head.repo.full_name == github.repository` 일 때만 실행.

## 8. 남은 항목 (사용자 판단 필요)

1. **팬 속도**: red_sea/panama/hormuz 모두 팬 p90 0.05–0.16 H/s 로 레퍼런스 p10(0.389) 아래 →
   리듬 WARN 이 계속 뜬다. 카메라 이동 폭을 늘리면 라벨·에셋 안정성 게이트와 충돌하므로 별도 판단 필요.
2. **전환 수/분**: 비트 수가 대본 문장 수에 묶여 있다(15문장/86s). 레퍼런스 중앙 18.5/분을 맞추려면
   문장 안에서 샷을 나누는 서브샷 플래너가 필요하다 — 이번 범위에 넣지 않았다.
3. **타이포 위계**: place/country/event_title 의 `case: title`, 청록 계열은 `learned_text_styles`의
   레퍼런스 실측값이다. v8c 의 흰색 대문자와 다르며, 사용자가 "이전이 낫다"고 하면 테이블 한 줄로
   되돌릴 수 있다(§6.3 미적 판단).
4. **선체 동시 노출 비율 / 화살표 추적 비율**: 레퍼런스 MP4 확보 후 `arrow_detect.py` 확장으로 실측.
