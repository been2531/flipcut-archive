# Pickle 요청 — 긴 빨간 공격 화살표를 짧은 탄흔·충격 FX로 교체 + 공격 유형별 학습 테이블

작성: 2026-11-27 (KST), 정정·범위 확대본
대상 렌더: PR #23 (`c962800`) `/workspace/ggt_learning_test_output/upload_pr_fix/red_sea.mp4` (같은 빨간 화살표 코드는 main `op_strikes`에도 있음)
1차 검증 레퍼런스: GGT `RFJhzBwVFSs` (`/workspace/research/ggt_japan/RFJhzBwVFSs.mp4`, 1080×1920)
허용 Coggnize 4편: `OwwIxhPXheI`, `sBbMTPhw91U`, `LCHCTQCA7YY`, `DB7JrTfqbpE` (`/workspace/research/coggnize_refs/`)
증거: `flipcut/research/evidence/asset_marking/`
이 문서는 분석·요청서예요. 렌더러 코드는 건드리지 않았어요.

중현 님 지적:
- "빨간선으로 전투기 같은거 나오는거 표시하는게 깔끔하진 않는 것 같은데"
- 정정: "연두색은 전투기가 공격한거 아니야??" → 맞아요. GGT t=13.5 s 근처의 연두색 점선은 **속도 잔상(speed streak)이 아니라, 공격기가 목표를 향해 쏘는 기관총 탄흔(gunfire tracer)** 이고, 옆에 작은 충격 폭발이 같이 있어요.
- 범위: "전투기 뿐만 아니라 다른 공격할 수 있는 것들에 대해서도 피클에서 조사하고 확인해서 처리할 수 있도록"

이전 초안의 `speed_streak` 해석은 **철회**합니다.

---

## 1. 우리 영상 문제 — 그 빨간선이 무엇인가

스프라이트 외곽선도, 항적(wake)도, 빨간 박스/브래킷도 아니에요.

**예멘 내륙(strike origin)에서 항로 위 피격 지점(strike target)까지 그리는 두꺼운 빨간 공격 화살표(launch-to-target vector)**예요. 미사일·드론처럼 보이는 스프라이트가 나올 때마다, 최신 타격 2개에 이 빨간 기둥이 붙어요.

- 코드: `episode_render.py:op_strikes` → `docu_bank.DocumentaryBank.paste_arrow(color="red", shaft_px=14, shorten=22, grow=EASE(raw))`
- 원판: `flipcut/timelapse/assets_docu/arrow_shaft_tile_red_docu.png` (소스 샤프트 두께 80 px, 중앙값 RGB [175, 45, 41]) + `arrow_head_red_docu.png`
- 선택기가 켜고 끄는 모듈이 **아니에요.** `SEL.has(...)` 가드 없이 `op: strikes`가 있으면 무조건 그려요. `rules.yaml`의 `attack_asset_cap.max_arrows: 2`만 개수를 제한해요.
- `shaft_px=14`, `color="red"`는 `op_strikes` 안의 상수예요. 토큰·학습 산출물을 읽지 않아요.

PR #23 `red_sea.mp4` b05_attacks 실측(1080×1920):

| 시각 | 화살 수 | 길이 px (프레임 너비 대비) | 샤프트 폭 px | 중앙값 RGB / hex | 머리 최대 높이 px |
|---|---|---|---|---|---|
| 30.6 s | 2 | 421.2 (39%), 86.2 | 13.1, 13.4 | [175, 45, 44] `#AF2D2C` | 20 |
| 32.6 s | 2 | 441.4, 120.8 | 12.7, 12.8 | [174, 44, 41] `#AE2C29` | — |
| 33.9 s | 1 | **758.8 (70%)** | 12.6 | [175, 45, 43] `#AF2D2B` | 22 |

글로우·셰브론은 없어요. 33.9 s에는 빨간 기둥이 화면을 가로질러 항공기 옆에 놓여 있어요.

증거: `ours_red_sea_t30.6s_two_red_arrows.jpg`, `ours_red_sea_t33.9s_long_red_shaft.jpg`, `compare_ggt_attacks_vs_ours_red_shafts.jpg`

---

## 2. 정정된 레퍼런스 — 공격은 어떻게 보이나 (직접 측정한 사례)

측정 소스: GGT `RFJhzBwVFSs`, 0.1 s 간격 프레임. 탄흔 검출은 밝은 연두/황백 점선(종횡비 ≥ 2, 폭 ≤ 16 px, 길이 8–130 px). 15.0 s 이후 카메라가 대륙으로 빠지므로 Pearl Harbor 구간은 **12.0–14.8 s**만 썼어요.

### 2.1 전투기 기총 — 짧은 연두색 **탄흔 점선** + 목표 옆 **충격 폭발**

t=13.0 / 13.4 s 프레임을 보면 연두색 점선이 일본기 **뒤가 아니라 기수 쪽 전방**, 폭발·적기 **쪽으로** 뻗어요. 속도 잔상이 아니에요.

Pearl Harbor (t=12.4–14.8 s):

| 항목 | 실측 |
|---|---|
| 탄흔이 있는 구간 | 12.5–14.7 s, 길이 **2.3 s** (0.1 s 샘플 23장) |
| 충격 폭발(밝은 화염 픽셀 ≥ 100) | 12.5–14.7 s (12.6 s에 664 px로 커지고, 13.5 s에 1,331 px, 14.7 s에 188 px로 사그라짐) |
| 탄흔 vs 폭발 타이밍 | 첫 약한 화염은 12.4 s, 탄흔은 12.5 s부터. **거의 동시에 시작해서 끝까지 겹침.** 탄흔이 끝난 뒤에만 폭발이 나오는 구조가 아님 |
| 점선 길이 px | min 8.0 / p25 10.0 / **p50 13.4** / p75 18.6 / p90 32.3 / max 57.0 |
| 점선 폭 px | min 1.8 / p25 3.0 / **p50 4.1** / p75 5.9 / p90 7.8 / max 15.1 |
| 색 | 밝은 끝 [255, 247, 219] `#FFF7DB`, 몸통 쪽 연두/카키(분포 p10 [187, 192, 153]) |
| 개수 | 자동 검출은 파편까지 포함해 프레임당 p50 14, max 24. 기체 위 하이라이트를 제외한 공중 점선은 피크(13.2–13.5 s)에서 **8–11개**. 육안으로는 공격기→목표 사이 **2–4개 점선 무리** |
| 위치 | 공격기와 **가까운 목표 사이**의 짧은 구간. 내륙 출발지에서 지도를 가로지르지 않음. 기수(머즐)와의 정확한 px 오프셋은 이번 자동 검출이 날개 국적 마크를 잡아 확정치를 못 냄. 육안으로는 기수 앞 짧은 공백 뒤에 나타남 |

증거: `ggt_RFJhzBwVFSs_t13.0s_gunfire_tracers.jpg`, `ggt_RFJhzBwVFSs_t13.4s_gunfire_tracers.jpg`

Midway (t=25.0–28.5 s, 전투기는 약 25.8 s에 등장):

- 같은 언어예요. 짧은 연두 점선이 함선 쪽을 향하고, 함선 위에 충격 폭발이 커져요.
- 화염 픽셀 ≥ 100은 26.1 s(157 px)부터, 26.4 s에 1,259 px, 27.4 s에 9,814 px까지 커지고 28.5 s(샘플 끝)에도 남아 있어요. 탄흔과 폭발이 **겹쳐서** 진행돼요. 샘플이 28.5 s에서 끝나 폭발 지속 시간의 상한은 이번엔 못 잘랐어요(하한 약 2.5 s).
- 자동 개수는 화면 골드 자막("Battle of Midway")까지 잡아서 과다예요. 길이·폭의 자릿수는 Pearl과 비슷해요(검출 p50 길이 15.0 px, p90 27.8 px, max 40.3 px / p50 폭 4.0 px).
- **빨간 장거리 발사 벡터는 없어요.**

증거: `ggt_RFJhzBwVFSs_t26.4s_midway_tracers_and_impact.jpg`

### 2.2 함대 이동 — 짧은 **금색 heading arrow** (이건 공격 표시가 아님, 유지)

t=10.2–10.5 s, 4척 타격대가 금색 화살과 함께 진행 방향으로 이동해요. 출발지→목표 기둥이 아니에요.

| 시각 | 역할 | 길이 px | 폭 px | 중앙값 RGB / hex |
|---|---|---|---|---|
| 10.2 s | 자라는 머리·짧은 샤프트 | 보이는 구간 54.9–85.1 (일부 163.3×7.9는 두 척 밑이 이어진 것으로 보임) | 12.5–16.4 | `#B4A06A`–`#BCA36C` |
| 10.5 s | 거의 다 그려진 샤프트 3개 (왼쪽이 잘려 **길이 하한**) | **≥ 199.0, 206.9, 231.0** | **10.5, 10.6, 10.8** | [185–189, 159–162, 108–110] `#B99F6D`–`#BDA26E` |

정책: `heading_equals_velocity`, `arrow_draw_on_s: [0.7, 1.1]`, `japan_strike_group_uses_heading_arrows_instead: true`.

증거: `ggt_RFJhzBwVFSs_t10.2s_gold_heading_arrows.jpg`, `annot_ggt_t10.5s_heading_arrows.jpg`

### 2.3 폭격·핵 섬광 — 탄흔 없이 투하 + 플래시 (다른 공격 유형)

- GGT 같은 편 t=54.5–56 s: 폭격기가 일본 위로 들어온 뒤, 히로시마 위치에 **화면을 채우는 밝은 섬광**. 탄흔도, 빨간 장거리 화살도 없어요.
- Coggnize `LCHCTQCA7YY` (허용 4편, 608×1080): t=21–25 s 낙하산 폭탄 클로즈업 → t=28.3–29.7 s 백황색 화구(기존 측정 peak_flash **1.4 s**, 카메라 흔들림 없음) → 버섯구름·1,000 km 고리. 전투기 탄흔과 빨간 launch-to-target 샤프트는 없어요. 이 4편에는 전투기가 없고, 가장 가까운 항공기는 이 Tu-95 단기다(`coggnize_premium_candidates.json` `not_found_in_this_4.fighter_jets`).

증거: `coggnize_LCHCTQCA7YY_t23.5s_parachute_bomb.jpg`, `coggnize_LCHCTQCA7YY_t28.5s_bomb_flash.jpg`

### 2.4 이번 턴에 못 닫은 것

미사일(탄도/순항), 드론, 함포·함대 미사일, 포병, 전차, 잠수함/어뢰가 GGT·Coggnize에서 **어떻게** 그려지는지는 전수 조사를 하지 않았어요. 허용 Coggnize 4편 메모에는 전투기·미사일·드론이 없다고 적혀 있어요. 아래 §4에서 Pickle이 전 레퍼런스를 조사해 유형별 테이블을 만들어요.

`historical_war.front_arrow`(채움 RGBA [226, 74, 60, 200], glow 0.18 / 6 px, 셰브론)는 **전선·영토 화살표**예요. 항공기·미사일 공격 표시에 쓰면 안 돼요.

---

## 3. 목표 스타일 (이번 정정의 핵심)

공격을 표시할 때:

- **하지 말 것:** 발사 지점에서 목표까지 지도를 가로지르는 두꺼운 빨간 화살표(`paste_arrow` red, 폭 ≈ 13 px, 길이 수백 px).
- **할 것:** 공격자 **근처에서 목표 쪽으로** 짧게 나가는 탄흔/궤적 버스트 + 목표의 **충격 FX**(폭발·섬광). 함대 이동 표시는 기존처럼 짧은 금색 heading arrow.

우리 red_sea의 미사일·드론 장면도 이 원칙을 따르되, 정확한 형태(탄흔인지, 짧은 연기 궤적인지, 충격 플래시만인지)는 §4 학습 테이블의 **해당 공격자 유형 행**을 따릅니다. 전투기 숫자를 미사일에 복붙하지 않아요.

---

## 4. Pickle이 할 전수 조사 — 공격 유형별 학습 테이블

전투기만이 아니에요. 아래를 **재실행 가능한 스크립트**로 조사해 `learned_attack_effects.json`(이름은 스키마에 맞게)을 커밋해요.

**조사 범위 (이 밖으로 나가지 않음)**
- GGT: `/workspace/research/ggt_refs/`의 레퍼런스 MP4 + `/workspace/research/ggt_japan/RFJhzBwVFSs.mp4` (이미 학습 코퍼스로 쓰는 것들).
- Coggnize: 소유자가 허용한 **4편만** — `OwwIxhPXheI`, `sBbMTPhw91U`, `LCHCTQCA7YY`, `DB7JrTfqbpE`. 추가 Coggnize는 받지 않아요.

**찾아야 할 공격자 유형 (있는 것만 행을 만들고, 없는 유형은 `not_found`로 명시)**
전투기, 폭격기, 미사일(탄도/순항을 구분해 기록), 드론, 함포·함선 미사일 발사, 포병, 전차, 잠수함/어뢰, 그 밖에 레퍼런스에 실제로 등장하는 공격 수단.

**각 사례에서 측정할 것**
- 공격 표현 종류: tracer / short trail / muzzle flash / projectile sprite / impact flash / explosion / 기타(서술)
- 길이·폭(px, 1080폭 환산), 색(중앙값 RGB / hex), 한 화면의 개수, 지속 시간, 충격 FX와의 상대 시각(먼저/동시/이후, 초)
- 발사 위치 기준(기수·포신·함교 등)과의 오프셋, 지도 횡단 여부(origin→target 장거리 벡터인지)
- 영상 id, 시각, 증거 프레임 경로

**출력**
유형 → 채널(GGT/Coggnize) → 대표 통계와 예시 목록인 테이블. 생성 스크립트는 `ggt_learning`에 두고, 같은 입력으로 다시 돌리면 바이트 단위로 같아야 해요. §2의 전투기 탄흔·함대 heading·LCH 폭탄 섬광 숫자는 테이블의 **검증된 예시 행**으로 넣어요(철회된 speed_streak 해석은 넣지 않음).

**모듈화 (하드코딩 금지)**
- 유형별 공격 효과 모듈(예: `attack_effect`)이 `selector` + `style_system` 토큰(테이블에서 온 값)으로 켜져요.
- `op_strikes`의 무조건 `paste_arrow(..., "red", shaft_px=14)` 호출은 제거해요.
- 스펙의 공격 에셋 종류(missile, drone, 전투기 등)가 테이블 키와 맞으면 그 행의 스타일을 써요. 행이 없으면 가짜 빨간 기둥으로 메우지 말고, 가장 가까운 검증 행을 쓰되 `not_found` 유형은 QC에서 드러나게 해요.
- 함대 **이동** heading arrow와 공격 효과는 모듈을 분리해요.

---

## 5. 새 QC 게이트

분모 0이면 FAIL. 임계값의 출발점은 §2 실측이고, 전수 조사가 끝나면 테이블 값으로 갱신해요.

| 게이트 | 판정 | 근거 |
|---|---|---|
| G-MARK-ATTACK | 공격 이벤트(strikes/미사일/드론/기총 등)가 있는 프레임에서, 빨강(R−G>70, R−B>70)이고 길이 **> 80 px**인 가늘고 긴 획이 **0개** | GGT 전투기·Midway·LCH 모두 빨간 장거리 벡터를 안 씀. 전투기 탄흔 최대 실측 57 px, 여유를 둔 상한 80 px |
| G-MARK-TRACER | 테이블이 기총/탄흔으로 분류한 이벤트: 짧은 연두/황백 점선이 공격자–목표 사이에 있고, 길이 8–70 px, 폭 2–16 px, 충격 FX와 겹치는 시간이 있음 | Pearl p50 13.4×4.1 px, p90 32.3×7.8, max 57×15.1, 탄흔 2.3 s와 폭발이 동시 |
| G-MARK-HEADING | 함대 이동 heading arrow: 샤프트 폭 8–16 px, 금색 대역, 속도 방향, 길이가 프레임 너비의 30%를 넘지 않음 | t=10.5 s 폭 10.5–10.8 px, 길이 하한 199–231 px, 우리 빨간 화살은 39–70% |
| G-MARK-STYLE | 렌더된 각 공격 이벤트가 학습 테이블에서 해당 공격자 유형의 표현 종류(tracer/trail/flash/explosion 등)와 길이·색 범위를 따름. 테이블에 없는 유형을 빨간 장거리 화살로 메우면 FAIL | §4 |
| G-MARK-CAP | 동시에 보이는 공격 마크 수 ≤ `attack_asset_cap.max_arrows`(2) 또는 테이블의 유형별 상한 | 기존 `rules.yaml` + 조사 결과 |

---

## 6. 완료 기준

1. `learned_attack_effects.json`(또는 동등한 산출물)이 레포에 있고, 생성 스크립트를 다시 돌리면 같아요. GGT 코퍼스 + Coggnize 4편을 모두 돌렸고, §4 유형 목록마다 행 또는 `not_found`가 있어요.
2. `red_sea` b05를 다시 렌더해서 30.6 s / 33.9 s의 빨간 장거리 샤프트가 **0개**예요. 미사일·드론 공격은 테이블의 해당 유형 스타일(짧은 탄흔/궤적 버스트 + 충격 FX, 또는 조사된 다른 형태)이지, 내륙에서 지도를 가로지르는 빨간 기둥이 아니에요.
3. 함대 이동이 있으면 금색 heading arrow가 유지돼요(공격 표시와 섞지 않음).
4. GGT t=13.0 / 13.4 / 26.4, 필요하면 LCH 섬광과 나란히 붙인 그랩을 첨부해요.
5. §5 게이트가 러너에서 호출되고, red_sea·panama 모두 PASS예요(공허 PASS 금지). `G-MARK-STYLE`은 분모(공격 이벤트 수)가 0이 아니어야 해요.
6. `shaft_px=14`, `color="red"` 같은 공격 표시 상수가 렌더러에 없고, 값은 토큰/학습 테이블에서 와요.
7. 단위 테스트 통과, 같은 입력 두 번 렌더 결과가 같아요.

관련: `flipcut/research/pickle_request_label_region_fix.md`의 라벨·영토 수정과는 별건이에요. 이번 빨간 화살표는 PR #23에도 그대로 남아 있어요.
