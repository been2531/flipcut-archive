# PR #25 리뷰 P1 구현 결과 — 살아 있는 이동체 프레이밍 · NarrVisualSelector · 픽셀 커버리지/회귀 (2026-11-30)

- 브랜치: `fix/pr25-hormuz-typo-heading` (PR #26, 머지 금지) — 기준 `702ce60` (P0)
- 요청서: `flipcut/research/pickle_request_pr25_review_2026-11-29.md` §7.2-1(i), §9 (R-NARR-VIS-1..4, G-NARR-VISUAL-COVERAGE, G-VISUAL-DENSITY), §10.5 P1 (G-REF-SIM-REGRESS, 골든, QC 집계)
- 검증: `pytest` **280 통과**(신규 23) · `red_sea` `--qc-only` **passed=True**(camera·label 모두 PASS, bot FAIL 0) · 비교 시트 `/workspace/downloads/flipcut_p1_compare.jpg`
- 원칙 준수: 주제/에피소드 분기 0건(모든 규칙이 일반 모듈), 레퍼런스 분포 미측정 항목은 숫자를 만들지 않고 `WARN + 실측값 + unmeasured`로 기록, `.github/workflows` 수정 없음(패치 파일만).

---

## 1. 살아 있는 이동체 프레이밍 (§7.2-1(i)) — `G-ASSET-BEAT framed_out 3 → 0`

P0는 카메라가 배를 두고 떠나면 배를 **숨기고** 인덱스만 보존했다(요청이 허용한 (ii)). 그 결과 b05/b05b/b06에서 그 비트의 주인공(배)이 화면에 없었다. P1은 요청의 (i)을 구현했다.

| 단계 | 구현 |
|---|---|
| 어디에 있는가 | `mover_plan.plan()` — 각 비트가 `route` op으로 그리는 배(라이브 무버)에 대해, 그 비트의 **자기 주제점**(`focus` 상자 중심, 없으면 그 비트 첫 카메라 프레이밍 상자 중심)에 가장 가까운 **경로 인덱스**를 앵커로 계산. 에피소드 분기 없음(비트 id·지명 미사용). |
| 프레이밍 포함 | `camera_planner.build_event_camera_plan(..., movers=)` — 그 무버 좌표를 비트의 프레이밍 bbox에 **합집합**한다. 그래서 카메라 계획 자체가 배를 화면 안에 넣고 계산된다(요청 (i)). 무버가 이미 상자 안이면 계획은 변하지 않는다(red_sea: b05 변화 0). |
| 화면 안 유지 | `_draw_ship`: 배가 **직전 프레임에 그려지지 않았을 때만**(`visible=False`) 앵커로 재배치. 본 적 없는 배의 이동이므로 점프가 보이지 않는다. 이후 기존 레인 제동이 프레임 가장자리에서 세워 화면 안에 남는다. 역행 없음. |
| 불변식 확장 | `G-SHIP-MONO`: 재배치는 컷 윈도우 **또는 "직전 샘플에서 그려지지 않은 경우"** 허용. |
| 트레이스 오염 제거 | 봇 요청 게이트가 스스로 프레임을 더 그리며 `motion_traces`를 뒤섞어 G-SHIP-MONO가 가짜 역행(-51 idx)을 보던 문제 → `qc_report`가 정규 리플레이 시점의 `motion_snapshot`을 남기고 두 게이트가 그것만 판정. |

red_sea 결과(0.25 s 리플레이): `G-ASSET-BEAT` **framed_out 0 / missing 0 (PASS)**, 비트별 `asia_container` 화면 내 프레임 — b03 12/14, b04 14/16, b05 15/16, b05b 15/16, b06 14/15 (P0: 0/16, 0/16, 0/15). `G-SHIP-MONO` intervals 183, **backwards 0 / jumps 0**.

---

## 2. `NarrVisualSelector` + `R-NARR-VIS-1..4` (§9) — `narr_visual.py`

나레이션의 **단어 타임라인**(`timing.words`)만 읽어 개념을 일반 타입으로 분류하고, 그 타입을 그릴 수 있는 것으로 매핑한다. 에피소드·지명·문장 분기는 0건이며, 사전은 *영어 개념어 → 시각 프리미티브* 매핑(언어이지 주제가 아님)이다.

| 개념 타입 | 검출 | 시각 (op) | 규칙 |
|---|---|---|---|
| 숫자·단위 | 수사·숫자 + 단위/배수(percent, km, $, ships, weeks) | `number` — 그 단어 `t0`에 등장, 기존 op이 같은 값을 이미 보여주면 **그 op의 `at_frac`만 재조정** | R-NARR-VIS-2 |
| 비교·배수 | tripled / doubled / half / third / from…to | `compare` — **크기가 다른 두 막대** + 말한 두 값 라벨(비율만 말하면 1×·N×) | R-NARR-VIS-3 |
| 기간 | "two weeks" | `duration` — 일(day) 셀 스트립이 채워짐 | R-NARR-VIS-3 |
| 행위자·도구 | 명사가 자산 뱅크 id 토큰과 일치 | `sticker` — 뱅크 아이콘을 주제점 위에 붙임 | R-NARR-VIS-1 |
| 행위·사건 | raised(prices) / pulled(out) / hijacked / fired | `marker` — 상승 벡터 / 떠나는 선박+방향 / 봉쇄 링 / 포커스 펄스 | R-NARR-VIS-1 |
| 아무것도 없음 | 비트의 기존 op이 정적이면 | `marker kind=focus` — 주제점 펄스 | R-NARR-VIS-4 |

**중복 방지 규칙(일반)**
- 아이콘은 (a) 같은 이름의 자산이 여럿이면 **모호 → 붙이지 않음**("carrier" = WW2 carrier / LNG carrier), (b) 이 에피소드 시대와 다른 시대 자산 금지(현대 지오에 고대 전차 금지), (c) 지도에 이미 배가 있으면 선박류 스티커 금지, (d) 이미 칠해진 영토(flag ↔ wash) 금지.
- 비교 막대가 값을 라벨로 가지면 그 값을 보여주던 **숫자 op은 흡수**(렌더 시 skip). 화면에 같은 숫자가 두 번 나오지 않는다.
- 선택 요소의 수명 = **그 문장**: 비트 종료 fade 전에 그리기를 멈춘다(막대 라벨이 최소 읽기 시간 1.0 s를 문장 안에서 채우도록 성장 시간을 역산). 이 규칙이 없으면 "3×"가 다음 비트의 "SUEZ Canal" 라벨 위에 남아 `G-NUM-NOOVERLAP` FAIL이 났다(실제로 났고, 고쳤다).
- 라벨은 그래픽 위에 그려진다(R-Z-1)는 전제로, 막대·마커·스티커는 **가림 상자로 등록하지 않는다**. 등록하면 라벨이 피할 수 없을 때 suppress되어 `G-LBL-DWELL`(0.5 s 런)이 깨졌다.

**red_sea 결과** (`red_sea.narr_visual.json`): 15 세그먼트 중 **15개가 창 안에 신규/변화 시각요소**를 가짐(셀렉터 6개 + 스펙 9개). 신규 op 9, 숫자 재조정 5, 흡수 1.

| 비트 | §9.2 지적 공백 | P1이 넣은 것 |
|---|---|---|
| b05b | 헬기 없음 | `unit_helicopter_docu` 스티커(38.74 s, "helicopter" 단어) + 봉쇄 링 |
| b07 | 보험료 인상·선사 철수 시각 없음 | 상승 벡터(48.3 s) + 떠나는 선박+방향(50.74 s) |
| b09 | "two weeks" 시각 없음 | 14일 스트립 |
| b09b | x3 라벨 하나 | 1× / 3× 두 막대(값 라벨 포함) |
| b10 | 26,434 vs 13,213 대비 없음 | 26,434 / 13,213 두 막대(앞 문장에서 말한 26,434를 그대로 사용 — half에서 역산한 26,426보다 우선) |
| b11 | from A to B 단일 라벨 | $10B / $4B 두 막대 |

재조정된 숫자(단어 t0와의 오차 0에 수렴): `12%` 0.55→0.0046 · `26,434` 0.45→0.2663 · `30%` 0.45→0.0892 · `30 km` 0.42→0.4664 · `+6,000 km` 0.42→0.2458.

---

## 3. 픽셀 커버리지·밀도·회귀 (§9, §10.5 P1)

### 3.1 `qc_narr_visual.py` — G-NARR-VISUAL-COVERAGE / G-VISUAL-DENSITY
- 입력: **최종 mp4만**. 8 fps, 540×960, 캡션 밴드(하단 22%) 제외.
- 요소 검출: 이 포맷의 **주석 잉크**(금 #FFC93C / 적 #E44434, 채도·명도 게이트)의 연결 성분 중 면적 ≥250 px·종횡비 ≤6. 경로선·점선은 종횡비로 배제 → 카메라 팬/줌이 요소를 만들어내지 않는다.
- 생애 추적: 중심 16 px 이내 매칭, 2프레임 이상 지속 = 요소. 첫 프레임 = **출생**, 면적 35% 변화 = **상태 변화**.
- 세그먼트 = `narration_meta`의 문장 창. 커버리지 = 출생 또는 상태 변화가 있는 문장 비율. 밀도 = 분당 서로 다른 요소 수, 체류 중앙값, 등장 모션 비율.
- 판정: 레퍼런스 분포가 있으면 **ref p75 미만 WARN / p90 이하 WARN(목표 미달) / p90 초과 PASS**, 없으면 **WARN + 실측값 + `unmeasured`**.
- **한계(명시)**: 사진 스프라이트(뱅크 아이콘)는 주석 잉크가 아니므로 검출하지 않는다 → 커버리지는 **하한값**. 요청서의 화살표 검출기와 같은 성격.
- 실측(현 환경, 레퍼런스 mp4 부재): after_b07 10.4 요소/분(1개, 체류 2.62 s) · after_b09b 43.6/분(3개, 체류 1.38 s, 등장모션 1.0) · after_b05b 0(헬기는 사진 스프라이트라 미검출). **정식 판정은 CI에서 전편 mp4로.**

### 3.2 `qc_ref_sim.py` — G-REF-SIM-REGRESS
- 최종 mp4에서 12지표 계산: 리듬 7종(전환/분, 비트 샷 중앙, 카메라 이동/분, 줌 p90, 팬 p90, 정지 비율, 정지 구간 p90) + 픽셀 5종(휘도 변화 p50/p90, 채도, RMS 대비, 독립 이동체 p90).
- 밴드는 `learned_rhythm.json`에 **실측된 것만** 사용(7종). 픽셀 5종은 밴드가 없으므로 `unmeasured`로 표기하고 점수에 넣지 않는다.
- 점수 S = 밴드 밖으로 벗어난 양 ÷ 밴드 폭의 평균. 기준선(`baseline_ref_sim.json`)이 없거나 에피소드 내용 해시가 다르면 **SKIP**(숫자를 지어내지 않음). 갱신은 `--write-baseline` 출력을 리뷰 후 커밋으로만.
- 실측(5.7 s 구간, 참고): S=0.0187, 판정 SKIP(기준선 없음).

### 3.3 `qc_aggregate.py` — 모션/오디오 QC 집계 + 종료코드
- `episode_qc`·`bot_qc`(필수) + `motion_strip`·`audio_pace`·`ref_sim`·`narr_visual`·`qc_narr_visual`(선택)를 한 표로. FAIL 있으면 exit 2, 필수 누락 exit 1, 아니면 0. CI의 `|| true`를 이 스크립트로 대체하면 종료코드가 결과를 반영한다 → 워크플로 패치: `flipcut/research/ci_patch_p1_aggregate.diff`.
- 실측: `qc_aggregate.py --dir out --episode red_sea` → `PASS`(bot은 WARN 4종: G-NUM-ANCHOR / G-TXT-DWELL / G-REF-CUT / G-REF-COLOR, 모두 P0 이전부터 있던 WARN).

### 3.4 골든 (tests/test_p1_structure.py + tests/golden/)
- 대표 시각은 요청대로 t=3·15·24.8·32·33·38 구간을 쓰되, 로컬에 플레이트가 없어도 결정적인 **레이어 마스크** 골든을 커밋: `p1_compare_bars.png`, `p1_duration_strip.png`, `p1_marker_rise/exit/focus.png` (540×960 알파 마스크, IoU ≥ 0.98). 없는 골든은 통과가 아니라 **오류**이며 `FLIPCUT_GOLDEN_WRITE=1`로 의도적으로만 갱신.
- 프레임 골든(실 렌더)은 CI 산출물에서 같은 시각을 떠서 만드는 방식으로 남긴다(로컬 플레이트 부재).

---

## 4. red_sea `--qc-only` 결과 (0.25 s 리플레이)

| 게이트 | 결과 |
|---|---|
| G-ASSET-BEAT | **PASS** (framed_out 3 → 0) |
| G-SHIP-MONO | **PASS** (183 intervals, backwards 0 / jumps 0) |
| G-NUM-NOOVERLAP | **PASS** (105 records, overlaps 0) |
| G-ROUTE-CONTINUITY / G-LBL-INK-MATCH / G-TXT-INK-VISIBLE / G-TXT-CONTRAST / G-TXT-WEIGHT / G-LEARN-USED | PASS |
| camera / label / generic tags | PASS (label violations 0) |
| G-NUM-ANCHOR · G-TXT-DWELL · G-REF-CUT · G-REF-COLOR | WARN (P0 이전부터 동일) |

`doc["passed"] = True`. (0.2 s 정규 간격은 로컬 셸 5분 상한(432 프레임 × 0.6 s ≈ 262 s + 게이트) 때문에 0.25 s로 측정했고, CI는 기존대로 0.2 s를 돈다.)

---

## 5. 테스트 — 280 통과 (신규 23)

`tests/test_p1_structure.py`: 무버 앵커/프레이밍 포함/불가시 재배치 허용 · 숫자·단위 파싱(연도 제외, 화폐 배수) · half/tripled/from-to · 새 주제(밀)로의 일반화 · 단어 t0 동기 · 한 세그먼트에 같은 숫자 1회 · 모호·시대 불일치 아이콘 배제 · 커버리지 검출(팬 vs 출생 vs 성장) · 게이트 WARN/PASS 전환 · ref-sim 점수/기준선 SKIP·FAIL · 집계 상태/누락 · 골든 레이어 마스크 4종.

---

## 6. 남은 것 / 미확정 (지어내지 않음)

- **레퍼런스 분포 미측정**: 이 박스에 레퍼런스 mp4가 없어(`/workspace/research/ggt_refs` 부재) 커버리지·밀도의 p75/p90 목표를 정하지 못했다 → 두 게이트는 WARN + 실측값. CI/봇 PC에서 `qc_narr_visual.py --refs <dir>`로 측정하면 그대로 판정으로 전환된다.
- **전편 커버리지**: 단컷 클립으로만 측정했다(위 수치는 클립 기준). 전편 판정은 CI가 mp4를 만들 때 `qc_narr_visual.py --video <mp4> --narration-meta <meta>`로.
- **baseline_ref_sim.json**: 아직 없다(두 번 렌더의 변동폭 eps 필요) → G-REF-SIM-REGRESS는 SKIP. 기준선 생성은 렌더 2회가 필요해 CI에서 해야 한다.
- **스티커 검출**: 사진 스프라이트는 픽셀 커버리지에서 빠진다(하한값).
- **미적 판단(사용자 몫)**: 상승 벡터·떠나는 선박 표식의 크기/위치, 1×/3× 막대가 지도 위에서 충분히 큰지, 헬기 스티커의 시대감.
