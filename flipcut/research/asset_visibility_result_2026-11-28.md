# 에셋 시인성·흐름 개선 결과 (2026-11-28)

대상 지적: PR #24 비교 시트(`downloads/bot_requests_5pack/4_asset_placement.jpg`,
`4b_attack_closeup.jpg`)를 본 사용자 — "에셋도 잘 보이게 처리된 거야? 레퍼런스는 그런 거 잘
처리되어 있잖아 흐름에 맞게".
브랜치: `feat/asset-visibility-flow` (base `main` @ `1f753984`, PR #24 머지 커밋).

## 0. 한 줄 요약

선박·항공기·드론·미사일이 **화면에서 찾을 수 있는 크기**(클래스별 학습 하한)로 그려지고,
어두운 바다/밝은 사막 어디서든 **윤곽이 분리**되며(헤일로+림+그림자), 움직이는 선체 뒤로
**GGT의 금색 진행 화살표**가 붙습니다. 세 축 모두 **QC 게이트**로 고정했고, `red_sea`와
`panama_canal` 두 편 모두 **FAIL 0**(각 32 PASS / 3 WARN)입니다.

가장 큰 원인은 크기만이 아니었습니다: `red_sea`에서 `asia_container`는 에피소드 231프레임 중
**base 0프레임 / 이번 224프레임** 화면 안에 있었습니다. 여행자가 그려진 항로의 **끝 정점**까지
달려서, 카메라가 바브엘만데브를 잡고 있을 때 배는 지중해 끝(화면 밖 x=4110)에 있었습니다.

## 1. 레퍼런스 실측 (먼저 설계)

측정 스크립트: `measure_asset_visibility.py` (레포에 커밋, 절대경로 없음).
입력: `flipcut/research/evidence/vessel_water/ggt_RFJhzBwVFSs_t10.4s_fleet_on_water.jpg`,
`…t26.4s_midway_ships_on_water.jpg` (둘 다 1080×1920).

| 프레임 | 온전한 선체 | 길이 px | %W | 선체↔물 ΔL |
|---|---|---|---|---|
| GGT 함대 t=10.4 s | 6척 | 39–199 (p50 **71**) | 3.6–18.5 (p50 **7.5**) | 72–117 (p50 77) |
| GGT 미드웨이 t=26.4 s | 12척 | 31–154 (p50 **86**) | 2.9–14.2 (p50 **7.8**) | 31–147 (p50 63) |

읽어낸 세 가지 장치:

1. **크기**: 온전한 선체의 중앙값이 71–86 px(7.5–7.8 %W). 배가 지도 위의 점이 아니라
   "읽히는 아이콘"인 이유입니다. (작은 값 31–39 px은 선체 일부 조각이 분리된 것)
2. **분리**: 선체 휘도가 주변 물과 ΔL 31–147. 미드웨이 항모는 밝은 회색 선체 + **아래로
   진한 소프트 그림자**로 경계가 서고, 함대 구축함은 밝은 상갑판 + 어두운 선체로 대비를 만듭니다.
3. **흐름**: 함대 프레임의 금색 화살표(폭 10.5 px, 길이 ≥199 px, ≤0.30 W, `#B99F6D`)가
   선체 **뒤에서 앞으로** 뻗어 시선을 끌고 갑니다. 측정값은 PR #24의
   `learned_attack_effects.json → heading_arrow`에 이미 있었고, 이번에 **선박에도** 씁니다.

## 2. 설계 — 학습 테이블에 내재화

`build_learned_bot_requests.py` → `learned_asset_placement.json → visibility`
(`--check` 바이트 재생성 게이트 유지).

* **가독 하한 (`floor_by_class`)** — `max(min_px, min_pct_w × frame_w)`
  * 원양/유조/항모(`ocean_liner`): 96 px / 8.0 %W (measured, 레퍼런스 p50)
  * 항공(`air`): 84 px / 7.8 %W (measured, 미드웨이 84–111 px 대역의 아래끝)
  * 지상: 76 px / 7.0 %W (proposal), 미해결 유형: 84 px (proposal)
  * 유형 예외: `fpv_drone` 76, `cruise_missile` 88, `helicopter` 88
* **줌별 보정 (`zoom`)**: 9° 이하는 하한 그대로, 45° 이상은 +15 %. 넓은 풀아웃에서 유닛이
  지도에 비해 작아지지 않게. `visible_len()`은 **디자인 px을 절대 줄이지 않습니다**(식별
  히어로 264 px는 그대로 통과).
* **분리 (`separate`)**: 그림자(0.05/0.08 L, α 0.46, 블러 0.05 L) + **밝은 림**(2 px,
  `#EAF2F6`, α 0.55) + **어두운 헤일로**(3 px, `#0B1116`, α 0.32). 어두운 바다에서는 림이,
  밝은 사막에서는 헤일로가 경계를 세웁니다(실측 프로파일: 바다 d2 154 vs 배경 62, 사막 d4–6
  140 vs 배경 190). 렌더러에서는 `episode_kit.paste_hull()`이 선박·항공기 모두에 적용합니다.
* **흐름 (`flow`)**: `heading_arrow` — 선체 길이 ×1.6, 최소 199 px, ≤0.30 W, 폭 10.6 px,
  `#B99F6D`, α 0.90, **프레임당 최대 2개**, 이동 속도 ≥12 px/s일 때만. 정박·회전 중인
  유닛(`op_ship` without `arrow:`)에는 붙이지 않습니다.

## 3. 배치 — "점처럼 보임"의 실제 원인 3가지

1. **화면 밖으로 달려나감**: `_draw_ship`은 그려진 항로의 마지막 정점까지 여행자를 보냈습니다.
   비트가 항로를 전부 그리면 그 끝(지중해)은 프레임 밖입니다. 이제 `_lane_bounds()`가 **지금
   화면에 들어온(선체 여백 140 px) 구간**만 달리게 하고, 카메라가 옮겨간 뒤에는 그 구간의
   가까운 끝으로 되돌립니다. 물이 아닌 정점(운하가 해안에 반올림된 곳)은 정차 지점에서 제외.
2. **수로가 sub-pixel일 때의 22–34 px 아이콘**: `water_marker` 모드는 유지하되(운하 0.3 km를
   덮는 선체는 금지 — 사용자가 지적한 "지협보다 넓은 스프라이트" 회귀 방지),
   **중심이 육지로 판정된 운하/호수 코리더**에서만 씁니다. 중심이 열수면이면 새 모드
   **`readable`**로 가독 하한 크기의 선체를 그립니다(레퍼런스처럼 해안 위로 걸칠 수는 있되,
   중심은 물 위·발자국 육지 비율 ≤0.60). 마커 크기도 22–34 → **40–56 px**로 올려 운하
   클로즈업에서 "점"이 아니게 했습니다.
3. **캡션 밴드 감광**: 지도 오버레이는 자막 밴드에서 30 %로 감광됩니다. 선체·화살표는
   감광 뒤에 합성하는 **에셋 레이어**(`ctx["asset_ov"]`, `flow_marks`)로 옮겨, 화면 아래쪽에
   배가 걸린 샷에서도 100 %로 남습니다.

## 4. 새 QC 게이트 (회귀 방지)

`qc_bot_requests.py`에 3종 추가. 모두 분모 0이면 FAIL(공허 PASS 금지).

| 게이트 | 측정 | 임계 |
|---|---|---|
| `G-ASSET-VISIBLE` | 기록된 `px` vs 클래스 하한(`max(px, %W×W)`), `water_marker`/`clamped`는 `channel_limited`로 분리 보고 | 하한 미만 0 |
| `G-ASSET-CONTRAST` | 렌더 프레임에서 선체 방향 사각 마스크 vs 주변 물 고리: ΔL p90, 편차 픽셀 비율 | ΔL p90 ≥ 28, dev_frac ≥ 0.30 (레퍼런스 ΔL 최소 30.8 아래) |
| `G-ASSET-FLOW` | 이동 선박이 있는 비트에서 금색 화살표 기록: 폭 8–16 px, 길이 ≤0.30 W, 프레임당 ≤2 | 위반 0, 화살표 0이면 FAIL |

`G-ASSET-SCALE`은 **상한** 게이트로 정리했습니다(하한은 `G-ASSET-VISIBLE`의 몫). 유형별
`scale_pct_fh` 상한은 하한을 덮도록 올렸습니다(전투기 3.4→5.0 %FH, 드론 3.5→4.8, 미사일
4.0→5.0). `G-ASSET-CHANNEL`은 `readable` 모드를 받아들여 "중심 물 위 + 발자국 육지 ≤0.60"을
검사하고, `geo_len_over_channel` 초과는 **보고만** 합니다(레퍼런스도 수로보다 큰 선체를 씀).

## 5. 검증 수치

| 항목 | 결과 |
|---|---|
| `python3 -m pytest -q tests` | **180 passed** (신규 `tests/test_asset_visibility.py` 20개 포함) |
| `build_learned_bot_requests.py --check` | 5개 표 byte-exact |
| `red_sea --qc-only` | **35게이트 · 32 PASS · 3 WARN · FAIL 0** (base: 32게이트 29 PASS 3 WARN) |
| `panama_canal --qc-only` | **35게이트 · 32 PASS · 3 WARN · FAIL 0** (base: 32게이트 30 PASS 2 WARN) |
| `batch_qc --cases 6 --regions redsea,panama` | **222 PASS · 0 WARN · 0 FAIL · 12 SKIP** (PR #24와 동일) |
| 선박 화면 노출 (red_sea, 231 프레임) | base **7** → **224** |
| 선체 px (red_sea) | p10 92.2 / p50 108 (base p10 34.6=마커 상한) |
| 대비 (red_sea 표본 11) | ΔL p90 중앙 83.2 (최소 57.8), dev_frac 0.72 |
| 대비 (panama 표본 12) | ΔL p90 중앙 109.3, dev_frac 0.46 |
| 화살표 (red_sea / panama) | 254 / 26 프레임 기록, 대역 이탈 0, 프레임당 상한 위반 0 |
| 배치 모드 (red_sea 280표본) | geo 219 · readable 50 · water_marker 11 (base: geo 280) |
| 육지 중심 (G-ASSET-TERRAIN) | 0/280, 0/45 (유지) |

비교 시트: `downloads/asset_visibility_compare.jpg`
(레포 사본 `flipcut/research/evidence/asset_visibility/asset_visibility_compare.jpg`) —
GGT 레퍼런스 / `1f753984` / 이번 / 2배 크롭을 같은 타임스탬프로 나란히.

## 6. 정직하게 남긴 것

1. **WARN 3종** — `G-NUM-ANCHOR`(2/9 화면 고정), `G-REF-CUT`(비트 중앙값 6.05 s > p90 4.6 s)는
   base에도 있던 대본·비트 설계 영역입니다. `G-REF-COLOR`는 panama에서 새로 WARN이 됐는데,
   **플레이트 자체는 base와 동일**합니다(같은 카메라로 오버레이 없이 측정: panama 지면거리
   26.7 → 26.7, red_sea 43.8 → 43.8). 샘플 크롭(25–55 % 높이) 안에 커진 선체·화살표가 들어와
   밝은 픽셀 중앙값을 올린 **측정 부작용**입니다.
2. **캡션과의 겹침** — 배가 화면 아래쪽에 걸리는 샷(red_sea 34 s)에서 선체 일부가 자막 줄과
   겹칩니다. 자막 y 고정은 사용자 확정 사항이라 건드리지 않았고, 감광은 해제했습니다.
3. **운하 클로즈업** — 중심이 운하 코리더(육지)인 프레임은 여전히 마커(40–56 px)입니다.
   0.3 km 수로에 100 px 선체를 그리면 이전에 지적된 "지협을 덮는 스프라이트"로 돌아갑니다.
4. **레퍼런스 실측 범위** — 레포에 있는 두 프레임만 측정했습니다(레퍼런스 MP4 미보유).
   `separate`/`zoom` 파라미터는 `proposal`, 크기 하한과 화살표는 `measured`로 표에 표시했습니다.
