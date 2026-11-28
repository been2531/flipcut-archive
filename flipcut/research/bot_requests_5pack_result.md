# 봇 요청서 5건 구현 결과 (2026-11-28)

대상 요청서: `pickle_request_asset_marking.md`(§1–8), `pickle_request_vessel_water.md`,
`pickle_request_text_typography.md`, `pickle_request_reference_extras.md`,
`pickle_request_asset_marking.md` §7–8(전 에셋 배치 감사).
브랜치: `feat/bot-requests-5pack` (base `main` @ `ee748aed`).

## 0. 한 줄 요약

다섯 요청서의 측정값을 **학습 테이블 5개**로 커밋하고, 렌더러는 그 테이블만 읽어
공격 표시·선박 수역·텍스트 위계·에셋 배치·레퍼런스 부가 요소를 그립니다. 새 QC 게이트
32개가 러너(`episode_render.py --qc-only`)에서 호출되고, `red_sea`·`panama_canal` 두 편 모두
**FAIL 0**(red_sea PASS 30 / WARN 2, panama PASS 30 / WARN 2)입니다.

## 1. 학습 테이블 (하드코딩 금지 충족)

| 파일 | 내용 | 생성 |
|---|---|---|
| `learned_attack_effects.json` | 공격자 유형 11종 × 효과(tracer/trail/flash/muzzle) 길이·폭·색·버스트·임팩트 지연, heading arrow 대역, 금지 규칙 | `build_learned_bot_requests.py` |
| `learned_vessel_water.json` | 선박 등급 5종 → 허용 수역, 수로별 명목 폭, 항로 스냅 파라미터, 아이콘 모드, QC 임계 | 〃 |
| `learned_text_styles.json` | 룩 2종(satellite/historical) × 텍스트 종류 10종(높이·케이스·채움·외곽선·그림자·기울기·체류·위치), 분류 규칙, 배치 규칙, need 규칙, 폰트 후보 거리표 | 〃 |
| `learned_asset_placement.json` | 유형 11종(네이티브 기수·단일 스프라이트 키·베이크 팩 키·편대·스케일·스타일 계급), heading·size·motion 토큰 | 〃 |
| `learned_reference_extras.json` | 훅·컷 리듬·오디오·지도 색·위치 안내·시간 표시·경로선·엔딩·이징 | 〃 |

`python3 build_learned_bot_requests.py --check`가 **바이트 단위 재생성 게이트**입니다
(`tests/test_bot_requests.py::test_learned_tables_regenerate_byte_exact`).
표의 `provenance`는 `measured` / `measured_partial` / `proposal` / `no_reference`로 구분해
적었습니다. 레퍼런스 MP4가 레포에 없어 이 PR에서 재측정하지 못한 항목은 `proposal`로
표시하고, 요청서가 실측한 값은 `source`에 절·프레임을 적었습니다.

## 2. 요청 1 — 공격 표시: 긴 빨간 화살 → 짧은 탄흔·궤적 + 충격 FX

* `episode_render.op_strikes`에서 `bank.paste_arrow(..., "red", shaft_px=14)` 호출을 **삭제**하고
  `attack_effects.AttackEffects`로 대체했습니다.
* 유형 해석: 스펙 에셋의 sprite/keys → `type_keys`(missile→cruise_missile, drone→drone 등).
  레퍼런스가 없는 유형은 `nearest_verified` 행을 쓰고 `unresolved_types`로 보고합니다
  (빨간 기둥으로 메우지 않음).
* 탄흔: 전투기형은 기수→목표 짧은 점선(8–70 px, 2–16 px 폭), 미사일·드론은 기체 뒤 짧은 궤적.
  지도 횡단 벡터 없음. 충격은 작은 섬광(≤0.28 s) + 기존 폭발 FX 체인.
* 동시 공격 마크 상한 `max_visible_attack_marks=2`를 렌더 단계에서 적용.
* 함대 heading arrow는 별도 모듈(`heading_arrow`, 폭 10.5 px, 길이 ≤ 프레임 30%)로 분리.
* 게이트: G-MARK-ATTACK / TRACER / HEADING / STYLE / CAP.

**red_sea 결과**: 공격 프레임 21개 표본, 길이 >80 px 빨간 획 **0개**, 탄흔 78건 모두
길이·폭 대역 안, 임팩트 124건 전부 탄흔과 시간 겹침. t=30.6 s의 421 px·t=33.9 s의 759 px
샤프트 소멸.

## 3. 요청 2 — 선박은 항행 가능한 물 위 (등급별 수역·항로 스냅·수로 폭)

* `vessel_water.WaterGrid`: NE 10m 국가 폴리곤(육지) + NE 10m rivers·lakes centerline
  (파나마·수에즈·이스마일리야 운하가 이미 데이터에 있음)을 0.03° 격자로 굽고, 수로 등급
  (canal / lake_centerline / river)을 셀로 보관합니다.
* 항로는 직선 현이 아니라 **최소비용 물 경로(MCP)**로 다시 그립니다. 웨이포인트를 먼저 물로
  스냅하고, 구간별로 물 격자 위를 통과시킨 뒤 3회 스무딩(매번 재스냅) + 서브샘플 + 스냅으로
  그립니다. 좌표는 코드에 없습니다.
* 선박 등급표(`ocean_liner` 등)로 허용 수역을 정하고, 프레임마다 선체 중심이 물/운하 복도인지
  기록합니다. 수로가 화면에서 sub-pixel이면 **water_marker**(22–34 px 아이콘)로 표현하고,
  그때는 지리적 비율 대신 아이콘 상한을 게이트합니다(요청서 §7.4의 "학습된 대체 표현").
* 플레이트: DEM은 가툰·수에즈를 육지로 굽기 때문에, 운하·호수 centerline 셀을 물색으로
  덧칠합니다(`reference_extras.canal_water`).
* 게이트: G-ASSET-TERRAIN / ROUTE-WATER / CHANNEL / PLATE / CLASS.

**측정 결과**

| 항목 | 이전(요청서) | 이번 |
|---|---|---|
| red_sea asia 항로 육지 | 425.5 km (5.3 %) | **0 km** (2 km 간격 5,258 표본) |
| red_sea cape 항로 육지 | 910.2 km (5.1 %) | **0 km** (11,699 표본) |
| panama 항로 육지 | 4.0 km (1.5 %) | **0 km** |
| red_sea 선체 중심 육지 | 10/113 프레임 (8.85 %) | **0/228** |
| panama 선체 중심 육지 | 21/270 (7.78 %) | **0/45** |
| 수로 vs 스프라이트 | 수에즈 270–315 km, 파나마 82–92 km | 파나마는 water_marker(≤34 px), 넓은 해역은 geo 비율 ≤3× |

## 4. 요청 3 — 자막 외 텍스트의 종류·서체·색·위치·체류

* `text_styles.TextStyles`: 모든 문자열에 `kind`(country / water_body / place / event_title /
  quantity / count / year / date / percent / micro_label)를 붙이고, 룩 그룹(satellite)에서
  폰트·케이스·채움·외곽선·그림자·크기·기울기·체류를 읽습니다.
* `episode_render`의 `primary in ("HOUTHIS", "NOV 2023", "GALAXY LEADER")` 문자열 분기를 삭제하고,
  스펙 yaml의 `type:`으로 분류합니다(요청서 §4-3). `YELLOW/WHITE/stroke_px/shadow_r` 상수와
  Anton 86·64 px은 토큰으로 대체했습니다.
* 지명: 국가 흰색 Title Case + 얇은 연회색 링(1.4 px), 바다·해협은 청록(#6FD0B4) + 수역 축
  기울기, 도시·기타는 흰색 소형. 검은 2.9–3.4 px 외곽선은 폐기.
* 수치: 값+단위 **한 줄**(단위 소문자), 설명 줄은 소문자, 체류 상한 4 s·중앙값 1.75 s.
  체류는 `op_number`가 학습 dwell 창을 적용해 화면에서 내립니다(이전 3.0–3.2 s → 1.0 s p50).
* 위치: 수치 밴드·자막 간격 ≥12 %H·상단 14.5 %H 규칙을 게이트로 강제하고, 수치 상자가
  지명과 겹치면 수치를 먼저 옮기고 그래도 겹치면 지명을 밀어냅니다.
* 게이트: G-TXT-KIND / STYLE / DISTINCT / DWELL / SIMUL / CONTRAST / TILT,
  G-NUM-ZONE / NOOVERLAP / ANCHOR / NEED.

**red_sea 결과**: 텍스트 386건, kind 누락 0, 종류별 스타일 서명 3/3, 수치 62건 겹침 **0 px**,
수치 체류 p50 1.0 s, 수치 가시 시간 13 %(이전 29–49 %).

## 5. 요청 4 — 전 에셋 배치(단일 단위·기수·편대·스케일·스타일)

* `asset_placement.AssetPlacement`: 베이크 3팩(`unit_flying_missile_docu`, `unit_fpv_drone_docu`)
  대신 `*_single_docu`를 선택하고, PNG 네이티브 기수(미사일 171.3°, 드론 178.6°, 항모 163.9°)를
  보정해 `deg = -motion - nose`로 회전합니다(`modules.Tu95Motion.composite(nose_deg=...)`).
* 유형별 스케일 대역(%FH)과 편대 토큰(count/spacing/jitter/pattern)을 표에서 읽습니다.
  원양선은 ident hero(최대 264 px = 13.8 %FH)까지 허용하고, 그 상한을표에 적었습니다.
* 스타일 계급은 `stylized_3d` 하나로 통일(포토리얼 3/4 팩 + 탑다운 혼재 금지).
* 게이트: G-ASSET-HEADING / SINGLEUNIT / SCALE / STYLE / OCCLUDE / MOTION.

**결과**: 단위 341건 기수 오차 p90 **0.0°**(이전 미사일 전이 p50 168.1°), 미해결 유형 0,
스케일 대역 이탈 0, 같은 프레임 스타일 계급 1종.

## 6. 요청 5 — 레퍼런스 추가 9항목

| 항목 | 구현 | 상태 |
|---|---|---|
| 첫 3초 훅 | `G-REF-HOOK`: 첫 카메라 이동 ≤1.0 s 또는 첫 단어 ≤1.5 s | PASS (0.1 s / 0.1 s) |
| 컷 리듬 | 비트 길이 분포 측정, 0.4 s 미만 컷 FAIL | PASS (최소 4.09 s) / WARN(중앙값 6.05 s > 레퍼런스 p90 4.6 s) |
| 소리 싱크 | SFX↔시각 짝은 `unmeasured`로 표기(스템 필요) | 게이트 없음 |
| 지도 색감 | 팔레트·비네트·채도 토큰 적용, G-REF-COLOR(거리 지표) | PASS (해양 23.0 / 육지 47.9 ≤ 48) |
| 위치 안내 | 장치 목록·인셋/링 토큰 표에 기록(렌더 미적용) | `measured_partial` |
| 시간 표시 | 연도/날짜 스타일을 텍스트 토큰에서 공유 | PASS |
| 경로선 | 폭 6 px·외곽 10 px·점선 24/15·머리 14 px를 `op_route`가 사용 | PASS |
| 엔딩 | 0.6 s 페이드, G-REF-ENDING | PASS (밝기 72.6 → 5.6) |
| 이징 | 카메라 exp_out, 텍스트 min_jerk, 에셋 exp_out | `proposal`(곡선 피팅 미측정) |

## 6.1 비교 시트 (PR 첨부)

`flipcut/research/evidence/bot_requests_5pack/`:

* `1_attack_display.jpg` — GGT 탄흔 레퍼런스 · 이전(421 px / 759 px 빨간 샤프트) · 이번
* `2_vessel_water.jpg` — 함대 물 위 레퍼런스 · 이전(파나마 선체 13.4 km 내륙, 수에즈 현) · 이번
* `3_text_typography.jpg` — 레퍼런스 텍스트 종류 · 이전 수치 · 이번(청록 지명, 한 줄 수치)
* `4_asset_placement.jpg`, `4b_attack_closeup.jpg` — 베이크 3팩 이전 · 단일 유닛/충격 이번
* `5_reference_extras.jpg` — 훅 · 엔딩 · 지도 색

## 7. 검증

```
python3 -m pytest -q tests            # 139 passed
python3 build_learned_bot_requests.py --check   # byte-exact
make batch                            # 30-case 배터리 (batch_qc)
python3 episode_render.py --spec episodes/red_sea.yaml --qc-only --qc-step 0.25
python3 episode_render.py --spec episodes/panama_canal.yaml --qc-only
python3 episode_render.py --spec episodes/red_sea.yaml --audit-fps 10   # 10 fps 감사 렌더
python3 make_bot_requests_sheets.py --out OUT --ours red_sea=... panama_canal=...
```

* red_sea: 32 게이트 중 PASS 30 · WARN 2 · FAIL 0 (N/A: 공격 없음 항목 없음)
* panama_canal: PASS 30 · WARN 2 · FAIL 0 (공격 게이트 5개는 N/A — 이 편에 공격 이벤트 없음)
* WARN: G-NUM-ANCHOR(카메라 정지 구간 수치), G-REF-CUT(비트가 레퍼런스보다 길다).

## 8. 남은 한계·후속

1. **레퍼런스 재측정 미실시**: `measure_text_typography.py`/`measure_reference_extras.py`를
   그대로 쓸 수 있지만 레퍼런스 MP4가 레포에 없어 이 PR에서는 요청서가 기록한 실측값을
   표에 옮겼습니다. `provenance`에 그대로 적었고, MP4가 있는 환경에서 재측정하면 같은
   스키마로 덮어쓸 수 있습니다.
2. **항로 격자 해상도**: 0.03°(≈3.3 km) 셀. 요청서의 2 km 연안 허용 오차보다 거칠어
   `ocean_tolerance_km`을 4 km로 두고 이유를 표에 적었습니다. 0.01°로 올리면 메모리
   (약 3–4 GB) 때문에 이 호스트에서 렌더가 OOM으로 죽습니다.
3. **운하 클로즈업 표현**: 수로 폭이 화면에서 sub-pixel이면 `water_marker`(22–34 px 아이콘)로
   대체합니다. 지리적 정확도 대신 가독성을 택한 학습된 대체 표현이며, 게이트가 모드와
   상한을 확인하고 지리 비율을 함께 보고합니다.
4. **지도 팔레트**: G-REF-COLOR가 임계(48)에 근접(육지 47.9)합니다. 플레이트 자체 팔레트를
   레퍼런스 쪽으로 옮기는 작업은 별건입니다.
5. **컷 리듬**: 이번 두 편의 비트 길이(중앙값 6.05 s)가 레퍼런스 p90(4.6 s)보다 길어 WARN.
   대본·비트 재설계 영역이라 이 PR에서는 측정만 합니다.
6. **색·소리 항목**: SFX↔시각 오프셋과 이징 곡선 피팅은 `unmeasured`/`proposal`로 남겨
   숫자를 발명하지 않았습니다.
