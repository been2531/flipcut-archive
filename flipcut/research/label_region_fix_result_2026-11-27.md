# 라벨·영토 수정 결과 (2026-11-27)

요청서: `flipcut/research/pickle_request_label_region_fix.md` (main @ 2636dd9, 요청 기준 e0f6c21)
브랜치: `feat/label-region-qc` → `main`

## 1. 결론

* **영토 경계선·채움**: 스펙 `wash` 비트가 실제로 켜진다. red_sea b04(Yemen)·b11(Egypt),
  panama p02(Panama)에서 비트 시작 뒤 0.55 s 안에 채움이 들어오고 경계 하이라이트가 함께 그려진다.
  (수정 전: 전 프레임 tint 0 / glow 0)
* **라벨 가시성**: 가장자리 잘림 0(수정 전 red_sea 5.0%, panama 11.7%), 캡션 밴드 감쇠 0프레임
  (수정 전 red_sea 142 라벨프레임), 최소 노출 1.0 s 미만 0구간(수정 전 3/30), 0.6 s 이내 재등장 0건.
* **라벨 앵커**: 충돌 회피 드리프트가 토큰 상한(60 px) 이내이며 프레임당 4 px로만 움직인다
  (수정 전 RED SEA 245 px, GATUN 88 px 표류).
* **QC**: `qc_labels_region.py` 11개 게이트를 러너가 직접 호출하고 FAIL이면 렌더가 실패한다.
  분모가 0이면 FAIL(공허 PASS 금지).
* **v8c 퇴행 복구**: 훅 3단 pull-out(0.95/0.8/1.0 s) 복원, 어셋 staging(`strikes.assets`) 복원으로
  ident zoom 4개(수정 전 2), ident hold 0.8 s(수정 전 0.5–0.6 s), 붉은 항로 carry-over 복원,
  카메라 settle 뒤 읽기용 hold 추가.

## 2. 측정 (렌더러 트레이스, 10 fps 감사, 두 에피소드 전체)

| 게이트 | red_sea | panama_canal | 기준 |
|---|---|---|---|
| G-LBL-DWELL (구간 ≥ 1.0 s) | PASS · 30구간 | PASS · 14구간 | presets `min_label_dwell_s` 1.0 |
| G-LBL-FLICKER (0.6 s 내 재등장 0) | PASS | PASS | rules `label_visibility.flicker_gap_s` |
| G-LBL-CLIP (완전 in-frame ≥ 95%) | PASS · 잘림 0.0% (1,039프레임) | PASS · 0.0% | 요청 §6 |
| G-LBL-OCC (선/에셋 겹침 ≥8% 프레임 ≤1%, 밴드 0) | PASS · 0.29%, 밴드 0 | PASS · 0% | 요청 §6 |
| G-LBL-SPEED (≤ 406 px/s 프레임 ≥ 85%) | PASS · 98.2% (1,009쌍) | PASS | presets pan p90 × 1080 |
| G-LBL-ANCHOR (드리프트 ≤ 60 px, 프레임당 ≤ 4 px) | PASS · clamp 64프레임 보고 | PASS | rules `label_visibility` |
| G-LBL-COUNT (동시 ≤ 4) | PASS · 최대 3 | PASS | presets `max_labels_on_screen` |
| G-REGION (wash 비트 0.8 s 내 등장·1.0 s 유지·glow ≥1) | PASS · 2/2 비트 | PASS · 1/1 비트 | `region.appear_s` 0.55 |
| G-IDENT-HOLD (0.8–1.2 s) | PASS · 4개, 0.8 s | PASS · 1개 | style token |
| G-STAGING (스펙 어셋 전부 staged) | PASS · 5/5 | PASS · 1/1 | 요청 §6 |
| G-QC-LIVE (샘플 수 > 0) | PASS · 21트랙/668프레임/이벤트 47 | PASS · 12트랙/398프레임 | 요청 §6 |

카메라 QC(별도): 두 에피소드 모두 `passed=True` (static 0.233 / 0.250, holds 최소 0.5 s, glide 4.8 / 5.5 s).
`pytest` 134개 통과. 같은 입력 두 번 감사 → 트레이스/영토 프레임 SHA256 동일(결정적).

## 3. 무엇을 바꿨나 (하드코딩 없이)

| 항목 | 변경 |
|---|---|
| ctx 복원 | `episode_render.beat_mentions()`가 나레이션·focus 어셋·스펙 키에서 first/repeat mention을 계산해 `Stage` ctx로 전달 (기존 고정 빈 리스트) |
| 영토 모듈 | `selector.yaml` `intent.region_wash` + `context.region_requested`(스펙 `wash` 존재) → `region_outline_glow`/`region_soft_wash`; 학습 레코드가 yaml 규칙을 더 이상 덮지 않음(명시 `skip`만 거부권) |
| wash 버그 | `op_wash`가 프레임마다 리스트를 늘리던 것을 `Stage`에서 1회 수집; tint/glow는 op 루프 이전에 비트 기준으로 계산(1프레임 지연 제거) |
| 라벨 배치 | `LabelSmoother` 재작성: bbox 전체 in-frame 검사 + clamp(≤60 px), 드리프트 상한+프레임당 4 px 이징, 캡션 밴드 회피, 최소 노출 latch, 0.6 s 플리커 병합, 항로/측정선 폴리라인 장애물, 카메라 settle 전 등장 금지 |
| 타이포 레이어 | 라벨/숫자를 별도 레이어로 그린 뒤 캡션 밴드 알파를 그래픽에만 적용(라벨 30% 감쇠 제거) |
| 스펙 단위 | `at_s`(초)/`at_frac`(비율) 스키마 분리 + 로더 검증, 모호한 `at` 거부. 두 에피소드 변환, 훅은 v8c의 0.95/0.8/1.0 s |
| 스테이징 | `staging_spec`이 `strikes.assets`·`unit.asset`까지 staging (missile/drone ident zoom 복원) |
| ident hold | `ident_hold_s_bounds` 준수, 줄 예산이 부족하면 `ident_hold_overflow_s` 0.4 s까지 비트 경계를 넘김 |
| carry-over 항로 | `route_policy.carryover_alpha`(0.25)/`carryover_max_beats`(6) — b07·b09의 붉은 항로가 b12까지 옅게 남음 |
| QC 배선 | `qc_labels_region.py` 신규, `qc_report()`가 호출해 FAIL 시 렌더 실패. 감사 모드(`--audit-fps`), 청크(`--dump`/`--merge`, 2 s 워머프) 지원 |

토큰 출처: `rules.yaml` `label_visibility`(dwell·flicker·edge·clamp·drift·settle·speed·callout gap),
`route_policy`, `geoglobetales_presets.json`(min_label_dwell_s, max_labels_on_screen, pan p90),
`style_system`이 이를 `typography.*`/`route.*`로 노출. 렌더러 상수는 없다.

## 4. 재현

```
make test                                            # 134 passed
python3 episode_render.py --spec episodes/red_sea.yaml --plates-dir batch_out/plates \
    --out-mp4 out/red_sea.mp4 --work-dir out/work/red_sea       # 전체 렌더 + 게이트
# 작은 박스(2코어)에서 인코딩 없이 같은 프레임 루프로 감사:
python3 episode_render.py --spec episodes/red_sea.yaml --audit-fps 10 --to-s 30 \
    --dump outq/rs_a.json --plates-dir batch_out/plates
python3 episode_render.py --spec episodes/red_sea.yaml --audit-fps 10 --from-s 29.2 --to-s 57.2 \
    --dump outq/rs_b.json --plates-dir batch_out/plates
python3 qc_labels_region.py --merge outq/rs_a.json outq/rs_b.json --out outq/red_sea.label_qc.json
```

## 5. 남은 한계 (정직하게)

* **v8c 파일 A/B는 못 했다.** v8c MP4(`full_redsea_bab_el_mandeb_v8c.mp4`)와 증거 폴더
  `/workspace/ggt_learning_test_output/upload_main/issues/`는 이 작업 환경에 없다. 그래서
  §4 R1–R7 비교는 요청서에 적힌 v8c 수치를 기준으로 코드·계측으로 판정했고(훅 3스텝, ident 4,
  hold 0.8 s, carry-over), 15장 비트 시트는 **수정 전(main 코드) / 수정 후** 프레임으로 만들었다.
* **R2(나레이션 속도)**: 스펙이 `rate: "+0%"`를 명시하고 커밋된 타이밍 파일이 그 속도로 만들어져
  있다. 요청서의 "스펙에 명시" 경로를 택했고, 로더가 timing 파일과 스펙 rate가 어긋나면 실패하게
  되어 있다. v8c의 +5%로 되돌리려면 TTS 재합성(네트워크)과 타이밍 파일 재생성이 필요하다.
* **R7(카메라 hold 최대)**: red_sea 최대 hold 0.9 s (v8c 2.3 s). settle 뒤 읽기 hold(0.45 s)를
  추가했지만 v8c 수준의 긴 정지는 아직 아니다. 비트별 이벤트 밀도 문제라 라벨/영토 범위 밖으로 두었다.
* **R8(FX 룩), R9(스플라인/측정선)**: 픽셀 A/B 미측정. 이번 변경은 그 경로를 건드리지 않았다.
* **영토 모듈의 학습 재생성**: `learn_usage_rules.py`는 GGT 사용률이 후크 39% ~ territory_shift 3%로
  흩어져 있어 region 전용 fire 규칙을 만들지 못한다(이 환경에는 사용률 캐시·참조 MP4가 없다).
  그래서 영토 활성화는 **스펙 의도 + selector.yaml** 경로로 넣었고, 학습 규칙은 손대지 않았다.
* **감사 샘플 10 fps**: 게이트 판정은 10 fps 감사(프레임 루프는 동일)이고, mp4는 30 fps다.
  dwell/플리커 판정 해상도는 0.1 s다. 전체 렌더(30 fps, 인코딩)는 이 박스에서 에피소드당 20–30분이라
  별도로 돌려야 한다.
