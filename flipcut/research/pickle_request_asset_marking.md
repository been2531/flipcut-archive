# Pickle 요청 — 전투기·미사일 표시용 빨간 공격 화살표 정리

작성: 2026-11-27 (KST)
대상 렌더: PR #23 (`c962800`) `/workspace/ggt_learning_test_output/upload_pr_fix/red_sea.mp4` (같은 빨간 화살표 코드는 main `op_strikes`에도 그대로 있음)
근거 영상: GGT `RFJhzBwVFSs` (`/workspace/research/ggt_japan/RFJhzBwVFSs.mp4`, 1080×1920) — `rules.yaml` / `best_reference_examples.json`이 이 에피소드의 모션 레퍼런스로 지정한 일본 편
증거: `flipcut/research/evidence/asset_marking/`
이 문서는 분석·요청서예요. 렌더러 코드는 건드리지 않았어요.

중현 님 지적(그대로): "빨간선으로 전투기 같은거 나오는거 표시하는게 깔끔하진 않는 것 같은데"

---

## 1. 문제 — 그 "빨간선"이 무엇인가

스프라이트 외곽선도, 항적(wake)도, 빨간 박스/브래킷도 아니에요.

**예멘 내륙(strike origin)에서 항로 위의 피격 지점(strike target)까지 그리는 두꺼운 빨간 공격 화살표(attack vector)**예요. 미사일·드론·전투기처럼 보이는 스프라이트가 나올 때마다, 최신 타격 2개에 이 빨간 기둥이 붙어요.

- 코드: `episode_render.py:op_strikes` → `docu_bank.DocumentaryBank.paste_arrow(color="red", shaft_px=14, shorten=22, grow=EASE(raw))`
- 원판: `flipcut/timelapse/assets_docu/arrow_shaft_tile_red_docu.png` (소스 샤프트 두께 80 px, 중앙값 RGB [175, 45, 41]) + `arrow_head_red_docu.png`
- 선택기가 켜고 끄는 모듈이 **아니에요.** `SEL.has(...)` 가드 없이 `op: strikes`가 있으면 무조건 그려요. `rules.yaml`의 `attack_asset_cap.max_arrows: 2`만 개수를 제한해요.
- `shaft_px=14`, `color="red"`, grow 구간 0.90 s, fade 0.25 s, shorten 22 px는 모두 `op_strikes` 안의 상수예요. `style_system` 토큰이나 학습 산출물을 읽지 않아요.

PR #23 `red_sea.mp4` b05_attacks에서 실측(1080×1920, 연결 성분 + 주축 폭):

| 시각 | 화살 수 | 길이 px (프레임 너비 대비) | 샤프트 폭 px | 중앙값 RGB / hex | 머리 최대 높이 px |
|---|---|---|---|---|---|
| 30.6 s | 2 | 421.2 (39%), 86.2 | 13.1, 13.4 | [175, 45, 44] `#AF2D2C` | 20 |
| 31.0 s | 2 | 353.8, 54.4 | 13.0, 13.1 | [174, 45, 43] `#AE2D2B` | — |
| 32.6 s | 2 | 441.4, 120.8 | 12.7, 12.8 | [174, 44, 41] `#AE2C29` | — |
| 33.9 s | 1 | **758.8 (70%)** | 12.6 | [175, 45, 43] `#AF2D2B` | 22 |

글로우·셰브론·외곽선은 없어요. 무광 빨간 샤프트 + 삼각 머리예요. 33.9 s에는 화면을 가로지르는 빨간 기둥이 항공기 옆에 그냥 놓여 있어요.

증거:
- `evidence/asset_marking/ours_red_sea_t30.6s_two_red_arrows.jpg`
- `evidence/asset_marking/ours_red_sea_t33.9s_long_red_shaft.jpg` (가장 심한 프레임)
- `evidence/asset_marking/compare_ggt_vs_ours_asset_marking.jpg` (레퍼런스와 나란히)

---

## 2. 레퍼런스 — GGT는 움직이는 군용 에셋을 어떻게 표시하나

측정 소스: `RFJhzBwVFSs` (How Did the U.S. Defeat Japan). 이미 학습·프리셋에 적힌 정책과 프레임 실측이 같아요.

### 2.1 함대/타격대 — 짧은 **금색 heading arrow** (진행 방향, 출발지→목표 벡터 아님)

정책 (`rules.yaml` `asset_motion`, `best_reference_examples.json`):
- `japan_strike_group_uses_heading_arrows_instead: true`
- `heading_equals_velocity: true`
- `arrow_draw_on_s: [0.7, 1.1]`, `arrow_easing: smoothstep`
- 캘리빈 V-웨이크 대신 이 화살표를 씀

t=10.2 s (그리는 중) / t=10.5 s (거의 다 그려진 상태)에서, 함선 옆 금색 성분만 남기고 대륙 골드 필은 제외해 실측했어요.

| 시각 | 역할 | 길이 px | 폭 px | 중앙값 RGB / hex |
|---|---|---|---|---|
| 10.2 s | 아직 자라는 머리·짧은 샤프트 (함선 옆 4개) | 54.9–85.1 (한 개는 163.3×7.9, 두 척 밑이 이어진 것으로 보임) | 12.5–16.4 | [180–188, 160–163, 106–109] `#B4A06A`–`#BCA36C` |
| 10.5 s | 다 그려진 샤프트 3개 (왼쪽 프레임 밖으로 잘림 → 길이는 **하한**) | **≥ 199.0, 206.9, 231.0** | **10.5, 10.6, 10.8** | [185–189, 159–162, 108–110] `#B99F6D`–`#BDA26E` |

금색이고, 함선 진행 방향에 붙어 있어요. 내륙에서 목표까지 지도를 가로지르지 않아요. 우리가 쓰는 빨간 origin→target 기둥과는 종류가 달라요.

증거: `evidence/asset_marking/ggt_RFJhzBwVFSs_t10.2s_gold_heading_arrows.jpg`, `annot_ggt_t10.5s_heading_arrows.jpg`

### 2.2 빠른 비행기 — 짧은 **라임색 speed streak** (경로 화살표 없음)

정책: `speed_streaks_on_very_fast_planes: true`. "PiP 돋보기·스프라이트 스케일 팝이 아니라 짧은 라임 스트릭."

t=13.5 s (진주만 상공 비행기)에서 기체 뒤에 붙은 쌍 스트릭을 실측했어요. 섬 하이라이트·캡션은 제외했습니다.

- 길이 31.0–54.8 px, 폭 11.7–16.2 px
- 중앙값 RGB 약 [175–180, 184–191, 144–150], hex 약 `#AFB890`–`#B4BF94` (연한 라임/카키, 빨강 아님)
- 기체 바로 뒤의 짧은 잔상이지, 출발지를 가리키는 선이 아니에요
- t=26.4 s Midway도 같은 짧은 스트릭 + 스프라이트 + 폭발만 있고, **빨간 장거리 벡터는 0개**예요
- t=0.3 s 훅은 기체가 화면을 채울 뿐, 빨간 화살 성분 0개예요

증거: `evidence/asset_marking/ggt_RFJhzBwVFSs_t13.5s_lime_speed_streaks.jpg`, `ggt_RFJhzBwVFSs_t26.4s_midway_no_red_vector.jpg`

### 2.3 쓰지 말아야 할 것

`geoglobetales_presets.json`의 `historical_war.front_arrow`(채움 RGBA [226, 74, 60, 200], 외곽 [12, 10, 10, 220], glow alpha 0.18 / blur 6 px, 셰브론)는 **전선·영토 화살표**예요. 항공기·미사일 표시용이 아니에요.

이번 측정은 GGT 일본 편이 모션 레퍼런스라서 그걸 기준으로 했어요. Coggnize 캐시에서 전투기 스트릭을 따로 재측정하지는 않았어요.

---

## 3. 수정 요구 (하드코딩·땜질 금지)

원칙: 색·폭·길이·등장 시간을 `op_strikes` 상수로 박지 말고, **학습 산출물 / `rules.yaml` `asset_motion` / `style_system` 토큰 → `selector` → `modules`** 로 흘려요.

1. **`op_strikes`에서 무조건 `paste_arrow(..., "red", shaft_px=14)` 호출을 제거**해요. 공격 표시는 모듈이 켜졌을 때만 그려요.
2. 새 모듈 (이름은 학습 스키마에 맞게):
   - `heading_arrow` — 함대/타격대. 속도 방향의 **짧은 금색** 화살. 토큰: 색(실측 `#B9A06C` 근처), 샤프트 폭 10–11 px(다 그려진 상태 10.5–10.8), 그리기 시간 `[0.7, 1.1]` s / smoothstep, 길이는 에셋 스케일에 비례하고 **프레임을 가로지르는 origin→target 금지**.
   - `speed_streak` — 미사일·드론·전투기처럼 빠른 공중 에셋. 기체 **뒤**의 짧은 라임 스트릭. 토큰: 색(`#B3BB96` 근처), 길이 31–55 px 범위(프레임 너비의 약 3–5%), 폭 12–16 px. 경로 화살표 없음.
3. `selector.yaml` / `learn_usage_rules.py`: modern_geo 타격 비트에서 공중 에셋은 `speed_streak`, 편대 함선은 `heading_arrow`. 학습 레코드가 yaml를 덮어 꺼버리지 않게 해요(이전 요청서와 같은 병합 규칙).
4. 공중 에셋에 빨간 장거리 공격 샤프트는 기본 꺼짐. 출발지를 꼭 보여야 하면 짧은 heading 마크나, 레퍼런스 폭의 금색/점선이지 14 px 빨간 기둥이 아니에요.
5. `historical_war.front_arrow`를 공중 에셋에 재사용하지 않아요.

---

## 4. 새 QC 게이트 (제안)

분모 0이면 FAIL. 임계값은 위 실측에서 왔어요.

| 게이트 | 판정 | 근거 |
|---|---|---|
| G-MARK-AIR | missile/drone/aircraft가 보이는 프레임에서, 빨강(R−G>70, R−B>70)이고 길이 **> 80 px**인 가늘고 긴 획이 **0개** | GGT는 공중 에셋에 빨간 벡터를 안 씀. 스트릭 최대 실측 54.8 px, 여유를 둔 상한 80 px |
| G-MARK-STREAK | `speed_streak`가 켜진 공중 에셋: 스트릭 길이 20–70 px, 폭 8–20 px, 색이 라임/카키 대역(빨강 아님) | t=13.5 s 실측 31–55 × 11.7–16.2, RGB ~[175–180, 184–191, 144–150] |
| G-MARK-HEADING | `heading_arrow`가 켜진 함선: 샤프트 폭 8–16 px, 색이 금색 대역, 방향이 속도 벡터와 정렬, 길이가 프레임 너비의 30%를 넘지 않음(우리 빨간 화살은 39–70%) | t=10.5 s 폭 10.5–10.8 px, 길이 하한 199–231 px(잘림), 금색 `#B9A06C` 근처 |
| G-MARK-CAP | 동시에 보이는 화살/스트릭 수 ≤ `attack_asset_cap.max_arrows`(2) | 기존 `rules.yaml` |

---

## 5. 완료 기준

1. `red_sea` b05를 다시 렌더해서, 30.6 s / 33.9 s에 있던 빨간 장거리 샤프트가 **0개**예요. 미사일·드론은 짧은 라임 스트릭(또는 표시 선 없음)이고, 출발지에서 지도를 가로지르는 빨간 기둥은 없어요.
2. GGT t=13.5 s / t=10.2 s와 나란히 붙인 그랩을 첨부해요. 공중 에셋은 스트릭 쪽, 함대는 금색 heading 쪽에 가까워요.
3. §4 게이트가 러너에서 호출되고, red_sea·panama 모두 PASS예요(공허 PASS 금지).
4. `shaft_px=14`, `color="red"` 같은 새 상수가 렌더러에 없고, 값은 토큰/학습 산출물에서 와요.
5. 단위 테스트 통과, 같은 입력 두 번 렌더 결과가 같아요.

관련: `flipcut/research/pickle_request_label_region_fix.md`의 라벨·영토 수정과는 별건이에요. 이번 빨간 화살표는 PR #23에도 그대로 남아 있어요.
