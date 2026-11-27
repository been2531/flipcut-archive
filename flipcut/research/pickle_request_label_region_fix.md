# Pickle 요청 — 라벨·영토 하이라이트 수정 + v8c 대비 퇴행 복구 + 새 QC 게이트

작성: 2026-11-27 (KST) · 대상: main @ e0f6c21 (PR #21 + #22 병합본) · 렌더: `upload_main/red_sea.mp4`(86.37 s), `upload_main/panama_canal.mp4`(43.27 s)
증거 폴더(박스): `/workspace/ggt_learning_test_output/upload_main/issues/` (이하 `issues/`)
이 문서는 분석·요청서예요. 코드/스펙은 건드리지 않았고, 측정 스크립트는 전부 `issues/*.py`에 있어요(레포 밖).

중현 님 지적(그대로):
1. 라벨이 그래픽 선에 겹쳐 뒤로 가 있음
2. 너무 빨라서 라벨이 보였다가 바로 사라짐
3. 에셋 움직임에 라벨이 밀리는 것처럼 보임
4. 해당 지역 경계선·내부 색 채움이 없음
5. 학습한 것이 잘 녹았는지 의심됨
6. 피클 작업 이후, 이전 렌더(v8c)에서 괜찮았던 것도 이상해짐

---

## 0. 결론 먼저

- **학습 결과는 "일부만" 반영돼요.** 토큰(타이포·모션·ident hold), 카메라 프리셋, ident zoom 모델, LabelSmoother는 실제로 쓰여요. 그런데 **영토 모듈(`region_outline_glow`, `region_soft_wash`)은 렌더 전체에서 한 프레임도 안 켜져요**(red_sea 2591프레임, panama 1298프레임 전부 tint/outline 0). 스펙에 `wash` op(Yemen, Egypt, Panama)가 3개나 적혀 있는데도요.
- **QC가 통과한 이유:** 라벨/occlusion/ident/anchor QC 스크립트는 레포에 있지만 **`episode_render.py`가 하나도 호출하지 않아요.** 호출해도 trace id 매칭이 비어(`tracks {}`) 0건을 PASS로 판정해요. 카메라 QC는 events 없는 `spec_for_qc`로 돌아서 `max_labels_on_screen`이 0으로 찍혀요(v8c는 3).
- **v8c 대비 퇴행은 대부분 PR #22(c59761b: yaml 스펙 변환)에서 생겼어요.** 훅 3단 pull-out 붕괴, ident zoom 4→2, 컨테이너가 ident 때 화면 밖, 이어지는 붉은 항로 소실, 라벨 잘림 증가, QC 결손이에요.

---

## 1. 학습 결과 사용 감사 (episode_render.py 기준)

| 학습/설정 산출물 | 실제로 쓰이나 | 위치 | 비고 |
|---|---|---|---|
| `learned_usage_rules.json` → 모듈 선택 | **부분** | `episode_render.py:Stage.__init__`(L374) → `selector.py:select/predict_module` | ctx에 `first_mentions=[]`, `repeat_mentions=[]` **고정 빈 리스트**. `fire`가 first/repeat_mention 기준인 모듈은 사실상 못 켜짐 |
| `region_outline_glow` | **아니오(죽음)** | `episode_render.py:frame` L560, `modules.py:draw_outline_glow` | 학습 규칙 `fire: []` → 항상 False. 코드는 정상(아래 §2-D 강제 렌더로 입증) |
| `region_soft_wash` | **아니오(죽음)** | `episode_render.py:_tint_for` L594 | 규칙 `fire: [repeat_mention 0.524]`만 있고 repeat_mentions는 항상 빈 값 |
| `selector.yaml` L17 `modern_geo → [region_outline_glow, region_soft_wash]` | **아니오** | `selector.py:select` | 학습 규칙에 해당 모듈 레코드가 있으면 yaml fallback이 덮어쓰여 안 켜짐. 스펙 태그도 `territory_focus`라 modern_geo가 아님. 직접 실험: 태그 `modern_geo` + 빈 mentions → region 모듈 0개 |
| 스펙 `op: wash` (red_sea L161 Yemen, L264 Egypt / panama L76 Panama) | **아니오** | `op_wash` → `beat["_wash_countries"]`만 채움 | 모듈이 안 켜져서 그림 없음. 주석 "houthi zone is drawn by the zone tint"는 사실이 아님 |
| `style_system` 토큰 `motion.ident_hold_s`(1.0, [0.8,1.2]) | 부분 | `modules.py:IdentMotion/IdentCallouts` | 카메라 ident hold는 `IdentZoom.opportunities`에서 라인 예산에 눌려 0.5–0.6 s (ident_zoom.json) |
| 토큰 `typography.min_dwell_s`(=presets `min_label_dwell_s` 1.0) | **아니오** | `style_system.py:64` 정의만 | 소비처 없음(`rg`로 확인). 라벨 최소 노출 시간 강제 없음 |
| presets `max_labels_on_screen` 4 | 보고만 | `camera_planner.validate_plan` | `spec_for_qc`가 라벨 정보 없이 호출 → 0 |
| `ident_zoom_model` (IZM) | 예 | `modules.py:IdentZoom.opportunities` | 단, `strikes`가 `assets`(복수)라서 missile/drone이 staging 안 됨 → 4→2 |
| 카메라 프리셋(GGT) | 예(버그 있음) | `episode_render.py:build_scene_spec` L250 | 훅 `at`이 초 단위인데 비율로 곱해짐(§4) |
| `learned_coverage.region.*` (fill appear 0.4–0.8 s, token `region.appear_s=0.55`) | **아니오** | `modules.py:region_weight`는 있으나 호출 경로 죽음 | |
| 하드코딩 | — | `episode_render.py:_blit`(HOUTHIS/NOV 2023/GALAXY LEADER 폰트 분기), `op_label` margin=60, `op_dot` dy=60, `op_ring` dy=64, `K.caption_band_alpha`(밴드 알파 0.3) | 학습값이 아니라 상수 |

---

## 2. 문제 4가지 — 측정 결과

측정 스크립트: `issues/audit_pass.py`(전 프레임 계측 렌더, 인코딩 없음), `analyze_dwell.py`, `analyze_follow.py`, `analyze_audit.py`. 원자료: `issues/data/*.json`.

### A. 라벨이 그래픽/캡션 뒤로 가거나 가려짐
코드상 z-order는 "ops 그래픽 → 라벨 blit → 전체 overlay에 캡션밴드 알파 곱 → 캡션" 순서라, **라벨이 선 "뒤"로 가는 건 재현 안 됐어요.** 대신 실제로 측정되는 건 아래 3가지예요.
1. **캡션 밴드 감쇠**: `frame()`이 라벨 포함 overlay 전체에 `band_a`(y≈1291–1441 ±40 구간 알파 0.3)를 곱해요. 라벨이 이 밴드에 걸리면 30%로 흐려지고 캡션이 그 위에 얹혀요. red_sea 142 라벨프레임(4.4%): RED SEA 8.9–11.8 s(2.9 s, 최저 0.56), CAPE OF GOOD HOPE 56.4–57.2, BAB EL-MANDEB 80.5–81.0.
2. **라벨-항로/그래픽 겹침**: 라벨 bbox 안 노랑·적·검정 그래픽 픽셀 ≥8%인 프레임 red_sea 116/3257(3.6%) — RED SEA 9.0–11.8 s, CAPE 55.1–55.7, BAB 22.7–23.2. panama 9/2457(0.4%). LabelSmoother는 **asset_boxes만 피하고 항로/선은 장애물로 안 봐요**(`modules.py:LabelSmoother.place`, `episode_render.py:frame`의 `asset_boxes`).
3. **화면 가장자리 잘림(눈에 가장 띔)**: panama `COLOMBIA` 170프레임(5.7 s), `COSTA RICA` 140프레임(4.7 s)이 "STA RICA", "COLOMB"로 잘려 나가요(panama 라벨프레임의 11.7%). red_sea 5.0%(RED SEA 2.8 s, CAPE 1.3 s, BAB 0.9 s, AFRICA 0.4 s) — v8c는 3.6%.
- 증거: `issues/ev_a2_label_clipped_at_edge_panama_20-24s.jpg`(대표), `issues/ev_a3_label_clipped_cape_red_sea_55s.jpg`, `issues/ev_a_label_under_caption_band_red_sea.jpg`
- 근본 원인: 라벨 가시성 게이트가 `on_screen(margin=60)` 중심점 검사뿐(`op_label`), bbox 전체 in-frame/장애물 검사 없음. 라벨 위치가 지리 앵커에 고정이라 카메라가 움직이면 가장자리로 밀려남.

### B. 너무 빨라서 라벨이 보였다 사라짐
- 라벨 구간(trace 기준, 프레임 밖 제외한 가시 시간): red_sea 30구간 중 **1.0 s 미만 3개(10%)**, v8c는 32구간 중 2개(6%). 중앙값은 정상(3.3 s)이라 "평균은 괜찮은데 특정 라벨만 순간 점멸"이에요.
  - **AFRICA** 54.1–54.7(가시 0.4 s) → 0.6 s 공백 → 55.53–55.63(0.1 s) → 56.23–57.2. 즉 한 라벨이 0.4 / 0.1 / 0.97 s로 세 번 깜빡여요(`flicker_reappear≤0.6s`).
  - panama COLOMBIA: 구간 5.8 s지만 **가시 0.63 s**(나머지는 잘림).
- **카메라 이동 중 라벨 속도**: GGT pan p90 상한 0.376 W/s(≈406 px/s @1080, `extract_ggt_presets.py:668`)보다 빠른 프레임이 red_sea 8개 라벨 트랙에서 15% 이상. 예: `BAB EL-MANDEB` 79.9–82.0 s 프레임의 78%, `CAPE OF GOOD HOPE` 55.1–57.2 s의 51%(최대 8,874 px/s), `geo:RED SEA` 8.4–11.8 s 최대 **32,446 px/s**(8.57 s에 한 프레임 만에 1,082 px 점프). → 라벨이 휙 지나가서 읽을 시간이 없어요.
- 나레이션 속도는 원인이 아니에요(새 183 wpm, v8c 192 wpm).
- 증거: `issues/ev_b_label_dwell_flicker_africa_red_sea.jpg`(대표), `issues/ev_b2_label_whip_red_sea_8s.jpg`
- 근본 원인: 라벨 노출이 카메라 상태와 무관하게 spec op 시점 + `on_screen` 토글이라 hysteresis/최소 dwell/settle 대기가 없어요. 토큰 `typography.min_dwell_s`는 정의만 있고 미사용. 카메라 hold도 새 렌더는 최대 1.0 s(v8c 2.3 s)라 읽을 정지 구간이 줄었어요.

### C. 에셋 움직임에 라벨이 밀림
- `lx−ax−ox` 잔차는 구조상 항상 0이라 "same-frame lock"은 맞아요. 하지만 **오프셋(ox,oy)이 충돌 회피로 계속 흘러가요.**
  - red_sea `geo:RED SEA` 17.73–22.67 s: 앵커에서 **245 px** 표류(오프셋 oy 0→−172를 약 1.2 s에 걸쳐 쓸려 올라감), 53프레임에서 프레임당 최대 14 px.
  - `number:NOV 2023` 31.2–35.4 s 55 px, `number:GALAXY LEADER` 37.9–41.6 s 44 px(프레임당 최대 7.7 px).
  - panama `geo:GATUN` 19.0–28.0 s: 88 px 표류, 42프레임. 선박이 지나갈 때마다 라벨이 아래로 밀려요(oy 51→130+).
- v8c도 RED SEA 334 px, NOV 2023 145 px, +6,000 km 177 px로 같은 문제가 있었어요(퇴행 아님, 기존 미해결). GALAXY 계열은 v8c 112/77 px → 새 44 px로 개선.
- 증거: `issues/ev_c_label_pushed_red_sea_18-22s.jpg`, `issues/ev_c_label_pushed_gatun_panama_19-28s.jpg`(대표, 앵커 청록선 vs 라벨 박스)
- 근본 원인: `LabelSmoother`가 에셋 박스와 충돌하면 이징 hop으로 오프셋을 옮기는데 복귀 규칙이 없어 오프셋이 누적돼요. 학습된 "라벨은 에셋 옆 고정 오프셋" 규칙이 없고 충돌 회피가 항상 우선이에요.

### D. 영토 경계선·색 채움 없음
- 계측: tint(soft wash) 프레임 **0/2591(red_sea), 0/1298(panama)**, outline glow 호출 **0/0**. 기본 지도 경계(`border_layer`)만 있어요.
- 같은 코드를 인프로세스로 `region_soft_wash`/`region_outline_glow`만 강제로 켜서 b04 25.5 s를 렌더하면 예멘 외곽 흰 글로우 + 옅은 채움이 정상 출력돼요 → 코드는 되고 **선택 경로가 죽은 것**이에요.
- 증거(대표): `issues/ev_d_region_missing_actual_vs_forced_yemen_red_sea_25p5s.jpg` (좌 실제, 우 강제 렌더)
- GGT 기준(`learned_coverage.json` region): red fill 영상 비율 0.386, mute outside 0.649, yellow ring 0.754, 채움 appear 0.4–0.8 s(토큰 0.55). 참고로 `audit_coverage.frame_cues`는 노랑 항로선을 yellow ring으로 오탐해서(새/ v8c 모두 87–90%) 우리 영상 판정에는 못 써요 → 새 게이트는 아래처럼 렌더러 내부 플래그로 판정해야 해요.
- 근본 원인: (1) `Stage.__init__` ctx의 mentions 빈 값, (2) 학습 규칙 `region_outline_glow.fire=[]`, (3) yaml fallback이 학습 레코드에 덮임, (4) 부차 버그: `op_wash`가 프레임마다 `_wash_countries`에 append(리스트 무한 증가)하고 `_tint_for`/글로우는 op 루프 **이전**에 읽어 1프레임 지연 + 같은 링을 중복으로 그림.
- v8c도 영토 채움이 없었어요(v8c 그랩 확인). 그래서 이건 퇴행이 아니라 **오래된 미구현**이고, 이번에 처음 눈에 띈 거예요.

---

## 3. QC가 통과한 이유

| 게이트 | 상태 | 이유 |
|---|---|---|
| `qc_label_follow.py` | 미호출. 직접 실행해도 `PASS tracks {}` | 새 id가 `geo:*`/`number:*`라 키워드(container/tanker/…) 매칭이 0건 → 평가 대상이 없어서 PASS. 설계도 `lx−ax−ox`만 봐서 항상 0 |
| `qc_text_jerk.py` | 미호출. 실행하면 spikes 0 | 오프셋 jerk 상한(18000)이 14 px/프레임 hop을 못 잡음 |
| `qc_occlusion.py` | 미호출. 사이드카 `n_frames: 0` | `renderer.occ_frames`가 초기화만 되고 append 안 됨 → worst 0.0 PASS |
| `qc_ident_zoom/speed`, `qc_wake`, `qc_consistency` | 미호출 | v8c는 `v8c_qc_ident_zoom/ident_speed/label_follow/occlusion/consistency.json`이 있었는데 새 러너 산출물엔 없음 |
| camera QC | PASS(공허) | `spec_for_qc`의 `events: []`라 훅 3단/이벤트 도착을 검증 못 함, `max_labels_on_screen: 0` |
| region/영토 | 게이트 자체 없음 | `region_*` 모듈 사용 여부를 보는 항목이 없음 |
| min dwell | 게이트 자체 없음 | 토큰만 있고 소비·검증 없음 |

---

## 4. v8c 대비 퇴행 (`full_redsea_bab_el_mandeb_v8c.mp4` 82.5 s vs `upload_main/red_sea.mp4` 86.4 s)

증거 시트(비트별 v8c|new, 30%/75% 시점 4타일): `issues/regression/beat_NN_<beat>_v8c_vs_new.jpg` (15개). 보기 쉬운 것: `beat_00_b01_hook`, `beat_01_b02_route`, `beat_05_b05_attacks`, `beat_06_b05b_galaxy`, `beat_09_b08_cape`, `beat_12_b10_collapse`, `beat_13_b11_egypt`.

| # | 항목 | v8c | 새 렌더 | 귀속·코드 원인 |
|---|---|---|---|---|
| R1 | 훅 3단 pull-out | 카메라 3스텝 0.95/0.8/1.0 s 후 넓은 화면 | 단일 4.8 s 전이(0.08–4.88), 스팬 11–18°에서 시작 | **PR #22 c59761b**. `red_sea.yaml` b01 `camera.at: [0.20,0.95] [0.95,1.75] [1.75,2.75]`는 초 단위인데 다른 비트(`[0.0,0.40]`)는 비율. `build_scene_spec` L250 `t_ev = t0 + at0*dur`가 모두 비율로 곱함 → 이벤트가 엉뚱한 시각/비트 밖(9.5 s)으로 밀림. panama p01도 동일 |
| R2 | 총 길이/말속도 | TTS +5%, 82.5 s, 192 wpm | +0%, 86.4 s, 183 wpm | **PR #22** timing.json 변환(rate 미이월). 비트가 4 s 길어져 모든 hold/glide 타이밍이 바뀜 |
| R3 | ident zoom | 4개(asia_container, missile, drone, galaxy_tanker) | 2개(asia_container, galaxy_tanker) | **PR #22**. `staging_spec`가 `op.get("asset") or op.get("ship")`만 읽는데 `strikes`는 `assets`(복수) → missile/drone 미staging → ident opportunities·motion trace 없음 |
| R4 | 컨테이너 ident 가시성 | ident 구간 30/30프레임 화면 안 | **0/30프레임 화면 밖** | **PR #22**(경로/카메라 변환) + R1 카메라 어긋남. 정확한 1차 원인은 Pickle이 확정 필요(후보: 카메라 at 단위, `op_route` 진행도 변환) |
| R5 | 이어지는 붉은 항로 | b10–b12에서 옅은 붉은 carry-over 항로 유지 | 소실 | **PR #22**. 스펙 `route` op 변환 과정에서 carry-over 표현이 빠진 것으로 보임(old `render_full_episode.py@1408979` 대비, 정확한 위치는 Pickle이 확인) |
| R6 | 라벨 잘림 | 3.6%(113/3148) | 5.1%(166/3282), RED SEA 13→84프레임 | R1 카메라 어긋남의 부작용 |
| R7 | 카메라 hold | 최대 2.3 s, 21개 | 최대 1.0 s, 19개 | R1/R2 파급. 읽을 정지 구간 감소 |
| R8 | 폭발 외형 | 실사 FX | 룩 변화 | **PR #19** FX v7/v8(49b3c46…13e014b) 뱅크 교체로 추정(A/B 미측정 — Pickle이 확인) |
| R9 | 영토/선 표현 | (둘 다 영토 채움 없음) | 동일 | 퇴행 아님. PR #20 8e31279(스플라인·얇은 측정선)·#21 e4b16dd(plate ladder)의 룩 변화는 시트로 육안 확인만 했고 수치 측정은 안 했어요(미측정) |
| R10 | QC 체계 | label_follow/ident/occlusion/consistency 결과가 있었음 | 러너가 호출 안 함 | **PR #22** |

PR #16/#18은 v8c 이전(또는 동시) 변경이라 퇴행 귀속 대상이 아니에요(#18의 ident zoom/learned rules가 v8c의 기반). 퇴행 원인은 #22 중심이고, #19(FX)·#20/#21(렌더 룩)은 부분적 가능성만 있어요.

---

## 5. 요청 사항 (수정 요구 — 하드코딩/땜질 금지)

원칙: 위치·타이밍·강도를 코드 상수로 박지 말고 **학습 산출물(`learned_usage_rules.json`, `geoglobetales_presets.json`, `learned_coverage.json`, `style_system` 토큰) → `selector` → `modules`** 경로로 흘려요. 값이 필요하면 `learn_usage_rules.py`/`extract_ggt_presets.py`에서 재생성하세요.

1. **ctx 복원**: `Stage.__init__`의 `first_mentions/repeat_mentions`를 스펙·나레이션 타이밍·`asset/country` 언급에서 실제로 계산해 넘겨요(`selector.predict_module` 입력 계약 유지).
2. **영토 모듈 활성화**: 스펙 `wash`/`focus_region` op가 있는 비트에서 `region_outline_glow`+`region_soft_wash`(또는 학습 결과에 맞는 조합)가 선택되게 `learn_usage_rules.py`의 region 규칙을 `fire: first_mention/beat_type` 기준으로 재학습하고, yaml fallback이 학습 레코드에 덮이지 않게 병합 규칙을 고쳐요. 학습 사용률(비트 유형별 10–39%)은 상한 참고값이고, **스펙이 영토를 명시한 비트는 반드시 켜요.** `_wash_countries` append 버그(프레임마다 증가, 1프레임 지연)도 같이 고쳐요.
3. **라벨 가시성 규칙(모듈화)**: ①bbox 전체 in-frame 검사 + 가장자리 clamp(`label_layout.place_all` 활용), ②카메라 settle 이후 appear / hysteresis로 점멸 금지, ③최소 가시 dwell ≥ `typography.min_dwell_s`(토큰, presets 1.0 s), ④캡션 밴드 영역 회피(알파 0.3으로 죽이지 말고 위치 회피), ⑤항로/측정선 폴리라인을 `LabelSmoother` 장애물에 포함, ⑥오프셋 표류 상한(앵커 거리 ≤ 토큰값) + 충돌 후 복귀.
4. **스펙 단위 모호성 제거**: 카메라 `at`이 초인지 비율인지 스키마로 구분(`at_s` / `at_frac`) 하고 로더에서 검증. 기존 episodes 2개 변환 시 v8c 타이밍(3스텝 0.95/0.8/1.0 s)으로 복원.
5. **퇴행 복구(§4 R1–R7, R10)**: TTS rate 이월(+5% 또는 스펙에 명시), `strikes assets` staging, 컨테이너 ident 가시성, carry-over 항로, QC 호출 복원.
6. **QC 배선(§6)**: 러너가 새 게이트를 호출하고 FAIL 시 렌더 실패로 처리.

---

## 6. 새 QC 게이트 (임계값은 레퍼런스 근거)

모든 게이트는 **분모 0이면 FAIL**(공허 PASS 금지)이고, 러너(`episode_render.py:qc_report`)가 직접 호출해요.

| 게이트 | 판정 | 임계값 / 출처 |
|---|---|---|
| G-LBL-DWELL | 라벨 id별 연속 가시 구간(bbox ≥95% in-frame, alpha ≥0.9) | 각 구간 ≥ 1.0 s (`geoglobetales_presets.json` `qc_thresholds.caption_and_labels.min_label_dwell_s`). 같은 text가 0.6 s 이내 재등장(점멸) 0건. 현재: red_sea 3개 위반, panama 1개 |
| G-LBL-CLIP | 라벨 bbox in-frame 비율 | alpha≥0.5인 프레임의 ≥95%가 완전 in-frame. 현재 5.0%/11.7% 잘림 → 0에 가깝게(제안: ≤0.5%, 확정은 GGT 라벨 trace로) |
| G-LBL-OCC | 라벨 bbox 안 항로/측정선/에셋/밴드 감쇠 픽셀 | 라벨 가시 프레임 중 선 겹침 ≥8% 프레임 ≤1%, 밴드 감쇠(`band_frac≥0.3`) 0 프레임. 현재 3.6%/4.4% |
| G-LBL-SPEED | 라벨 가시 구간 화면 속도 | ≤ 406 px/s(GGT pan_h_s p90 상한 0.376 W/s, `extract_ggt_presets.py:668`)인 프레임 ≥85%. 현재 8개 트랙이 15% 초과. (GGT 라벨 자체 속도 분포는 미측정 → `audit_coverage.text_motion`으로 측정해 확정 요청) |
| G-LBL-ANCHOR | 앵커↔라벨 오프셋 표류 | 트랙당 `max-min(offset)` ≤ 토큰값(제안 40 px), 프레임당 오프셋 변화 ≤ 4 px. 현재 RED SEA 245 px, GATUN 88 px |
| G-LBL-COUNT | 동시 라벨 수 | ≤ 4 (presets `max_labels_on_screen`), 카메라 QC에 실제 라벨 정보 주입해 0이 아닌 값이 나오게 |
| G-REGION | 스펙 `wash`/focus_region 비트마다 | 비트 시작 후 ≤ 0.8 s(토큰 `region.appear_s` 0.55, 0.4–0.8 s) 안에 `tw>0.05` 시작, 가시 ≥ 1.0 s, outline glow 프레임 ≥1. 현재 0건. 영상 전체 지표: 스펙에 region op가 있으면 `region_*` 사용 프레임 > 0 |
| G-IDENT-HOLD | ident zoom hold | 0.8–1.2 s(`ident_hold_s_bounds`). 현재 0.5–0.6 s(라인 예산에 눌림) → 예산 부족 시 FAIL 또는 비트 분할 |
| G-QC-LIVE | 게이트가 평가한 샘플 수 | `n_tracks>0`, `n_frames>0`, 카메라 `events>0`. 0이면 FAIL (현재 `tracks {}`, `n_frames: 0`, `max_labels_on_screen: 0`) |
| G-STAGING | 스펙의 모든 asset/strikes가 staged | ident/motion trace가 스펙의 asset 개수와 일치. 현재 missile/drone 누락 |
| G-REGRESS-V8C | v8c 기준값 비교 | 훅 카메라 3스텝 존재, ident zoom ≥ 4, ident 구간 컨테이너 가시 ≥ 90%, carry-over 항로 존재, 라벨 잘림 ≤ v8c(3.6%), 카메라 hold 최대 ≥ v8c 수준 |

---

## 7. 완료 기준 (Done)

1. red_sea, panama_canal을 `make episode`로 다시 렌더하고 **§6 모든 게이트 PASS**(공허 PASS 아님, 샘플 수 기록).
2. 영토 지적: red_sea Yemen(b04)·Egypt, panama Panama 비트에서 외곽선 + 채움이 0.8 s 안에 나타나고 1.0 s 이상 유지(`issues` 방식으로 전/후 그랩 첨부).
3. **v8c 대비 퇴행 없음**: §4 R1–R7, R10 항목이 v8c와 같거나 더 좋음(비트별 v8c|new 시트 15개를 재생성해 첨부). R8/R9는 A/B 측정 결과를 적고 의도된 변경이면 사유를 명시.
4. 단위 테스트 전체 통과, 새 게이트마다 양성/음성 테스트(공허 PASS 방지 포함).
5. 같은 입력 두 번 렌더 시 결과 동일(결정적, 프레임 해시/trace 동일).
6. 하드코딩 금지 확인: 새 상수는 토큰/학습 산출물에서 오고, 산출물 재생성 스크립트가 레포에 있음.
7. 스펙(`episodes/*.yaml`) 변경은 단위 스키마 변경(`at_s`/`at_frac`)과 `wash` 의도 반영만. 나머지는 코드/학습 쪽에서 해결.

---

## 8. 재현 방법
- 전 프레임 계측: `python3 issues/audit_pass.py red_sea` (→ `issues/data/red_sea.audit_pass.json`, 약 9분)
- 라벨 dwell/점멸: `python3 issues/analyze_dwell.py` → `issues/data/label_dwell.json`
- 라벨 속도/표류: `python3 issues/analyze_follow.py` → `issues/data/label_follow.json`
- 겹침/밴드/잘림 요약: `python3 issues/analyze_audit.py red_sea|panama_canal` → `*.audit_summary.json`
- 영토 강제 렌더(코드 정상 입증): `issues/region_demo.py <spec> <t> <1=강제|0=실제> <out.jpg>`
- 증거 시트: `issues/make_evidence.py`, 비트 비교 `issues/make_beat_sheets.py`

미측정/한계: PR #19·#20·#21의 룩 변화 수치, GGT 라벨 자체 속도·잘림 분포, R4의 1차 원인(후보만 제시)은 확정 못 했어요. 이 부분은 Pickle이 확인해 주세요.
