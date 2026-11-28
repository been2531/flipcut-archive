# Pickle 요청 — PR #25 머지 전 수정 (가독·흐름 후속)

작성: 2026-11-28 (KST)
대상 PR: been2531/flipcut-archive **#25** (`feat/asset-visibility-flow`)
헤드: `df774b0c46a7e1285293552c681d5f3b6b4bf81f` (`docs(ggt): 에셋 시인성 결과 — 6케이스 batch_qc 결과 추가(222 PASS / 0 FAIL)`)
베이스: GitHub `main` @ `1f753984` (PR #24 머지). **이 문서를 쓰는 시점의 main도 `1f753984`이고, #25는 머지하지 않았습니다.**
독립 검증 렌더 (30 fps, PR 헤드에서 `render()` 호출): `/workspace/ggt_learning_test_output/upload_pr25/{red_sea,panama_canal,hormuz_strait}.mp4`
비교 베이스: v8c `/workspace/ggt_learning_test_output/full_redsea_bab_el_mandeb_v8c.mp4` (82.5 s), PR #23 `/workspace/ggt_learning_test_output/upload_pr_fix/{red_sea,panama_canal}.mp4`
증거: `flipcut/research/evidence/pr25/`
이 문서는 분석·요청서예요. 렌더러 코드는 건드리지 않았고, PR에 코멘트·머지도 하지 않았어요.

중현 님 질문: "피클이 PR #25 올려줬는데 머지해?"
판정: **merge after fixes** (지금 상태로는 머지하지 말 것).

---

## 0. 결론 먼저

PR #25가 고친 핵심 버그는 진짜예요. `red_sea`의 `asia_container`가 항로 끝(화면 밖)으로 달려가서 식별 구간에 안 보이던 문제는 `_lane_bounds()`로 거의 해결됐습니다. 금색 진행 화살표 방향도 맞고요. 긴 빨간 공격선은 이 헤드 렌더에서 보이지 않았습니다(그건 PR #24에서 이미 들어간 작업).

다만 **지금 헤드를 머지하면 안 됩니다.** 독립 풀 렌더에서 파나마 `G-ASSET-CONTRAST`가 FAIL이고(피클의 `--qc-only` 0 FAIL과 불일치), 파나마 t=23.4 s에서 선체가 지협 육지 위에 올라가며, 홍해 ident는 배는 돌아왔지만 v8c보다 카메라·스케일이 퇴행합니다. 여러 QC 게이트는 실측이 아니라 하드코딩·자기참조로 PASS를 내고 있어요.

아래 항목을 고친 뒤 같은 풀 렌더(30 fps, `--qc-only`가 아님)로 다시 보여 주세요.

---

## 1. 이번에 통과한 것 (유지하세요)

워크트리 `/tmp/flipcut-pr25` @ `df774b0`에서 돌린 게이트:

| 게이트 | 결과 |
|---|---|
| `python3 check_presets.py` | OK (213880 bytes byte-exact) |
| `python3 build_rules_ranges.py --check` | OK |
| `python3 measure_linework.py --check` | OK (939 bytes byte-exact) |
| `python3 build_learned_bot_requests.py --check` | OK, 학습 표 5개 byte-exact |
| `python3 -m pytest -q tests` | **180 passed** (1:51) |
| `python3 episode_render.py --spec episodes/{red_sea,panama_canal,hormuz_strait}.yaml --check` | 세 편 모두 OK |

풀 렌더 쪽에서 유지할 실측:

- **오프스크린 여행자 수정은 동작합니다.** `red_sea` 모션 트레이스에서 `asia_container`는 1267표본 중 **1225표본(96.7%)** 화면 안, 첫 가시는 **t=6.9 s**. 피클이 보고한 qc-only 집계(231프레임 중 base 0 → 이번 224)와 방향이 같습니다.
- **훅 3단은 v8c와 같습니다.** t=2.75 s 세 번째 스텝을 v8c / PR #23 / PR #25로 나란히 보면 구성이 같습니다. 증거: `evidence/pr25/best_redsea_ident_v8c_vs_pr25.jpg` 위 줄.
- **긴 빨간 공격 화살표는 PR #25 `red_sea` t=33.9 s에서 보이지 않습니다.** `G-MARK-ATTACK`: `long_red` 0, `max_len_px` 80, `attack_frames` 159. (PR #23 렌더 t=33.9 s에는 긴 빨간 선이 남아 있습니다. 제거 자체는 #24 유산으로 보입니다.)
- **금색 화살표 방향은 맞습니다.** 선수 쪽으로 머리가 있고 샤프트는 선미 뒤로 뻗습니다 (t=8.16 서쪽, t=33.9 남동 후방, t=54 항로 방향).
- `red_sea` bot_qc: **32 PASS / 3 WARN / 0 FAIL**. WARN은 피클이 남긴 것과 같습니다: `G-NUM-ANCHOR`, `G-REF-CUT`, `G-REF-COLOR`.
- `red_sea` 오디오 페이스: **PASS**, overall **183.4 wpm**.
- `panama_canal` 라벨 게이트·모션 스트립: PASS. 오디오는 speaking **224.51 wpm**으로 WARN (대본 구간, 이 PR의 새 실패는 아님).
- 미본 주제(호르무즈 해협, 신규 플레이트)에서도 지도·라벨·항로·선체·금색 화살표가 그려집니다. 제너럴리티 자체는 있습니다. (이 테스트 스펙의 무음 타이밍 때문에 오디오/카메라 hold 실패가 났고, 그건 스펙 아티팩트이니 PR 귀속으로 보지 마세요.)

---

## 2. 이 PR이 다루는 범위 — 전부 끝난 게 아닙니다

PR 본문이 다루는 것은 PR #24 비교 시트를 본 지적("에셋도 잘 보이게… 레퍼런스는 그런 거 잘 처리되어 있잖아 흐름에 맞게")입니다. 가독 하한, 림/헤일로, 금색 진행 화살표, `_lane_bounds`, `readable` 모드, 마커 40–56 px, 캡션 감광 뒤 합성, 게이트 3종(`G-ASSET-VISIBLE` / `CONTRAST` / `FLOW`).

다음 요청서는 **이 PR이 닫지 않았습니다.** 아래 §7 백로그로 남겨 두세요.

- `pickle_request_label_region_fix.md` — #23에서 일부 들어갔고, 이번에도 훅은 유지됐지만 `G-LBL-ANCHOR`가 `red_sea`에서 다시 FAIL.
- `pickle_request_vessel_water.md` — 중심 스냅은 유지됐으나 파나마 지협 선체가 회귀.
- `pickle_request_text_typography.md` — 이 디프에서 다루지 않음. `G-NUM-ANCHOR`는 계속 WARN (red_sea 숫자 트랙 9개 중 8개가 화면 고정이 아님, `moved_frac` 0.889).
- `pickle_request_asset_marking.md` §4–§6 공격 표시 — #24 유산. 이번 헤드 t=33.9 s에서는 긴 빨간 선은 없지만, 폭발·선체 아래에 구운 미사일/드론 3팩이 또렷이 보이지는 않았습니다.
- 같은 문서 **§7–§8** (기수, 단일 유닛, 스타일 계급, 모션, 가독 크기/줌) — 헤일로와 최소 크기만 부분 반영. 포토리얼 스프라이트·베이크 팩·기수 오차 측정은 그대로입니다.
- `pickle_request_reference_extras.md` (`ee748ae`) — 훅/컷/오디오/색감/로케이터/엔딩. `G-REF-CUT`, `G-REF-COLOR`는 계속 WARN.

---

## 3. 머지 전에 고칠 것

각 항목은 독립 풀 렌더와 프레임에서 확인한 숫자입니다. 임계값을 느슨하게 해서 게이트만 통과시키지 마세요.

### 3.1 파나마: 선체가 지협 육지 위에 올라갑니다

**FAIL.** 운하 0.3 km 구간에 가독 하한 선체를 올리면 안 됩니다. 이전 지적("지협을 덮는 스프라이트")을 피한다고 쓰셨지만, 풀 렌더 t=23.4 s에서 회귀했습니다.

- 프레임: `panama_canal.mp4` **t=19.8 s**, **t=23.4 s**.
- t=19.8 s: 가툰 근처에 작은 선체+링. t=23.4 s: **세로 컨테이너 선체와 긴 금색 화살표가 녹색 지협(가툰 남쪽 육지) 위에 놓입니다.** PR #23 같은 시각은 작은 water marker입니다.
- 증거: [`evidence/pr25/best_panama_land_hull_pr25.jpg`](evidence/pr25/best_panama_land_hull_pr25.jpg)
- bot_qc `G-ASSET-TERRAIN`은 그래도 **PASS**입니다: `center_on_land` 0/270. 그러나 **`footprint_land_p90` = 1.0, `footprint_land_max` = 1.0**. 중심만 물이면 발자국이 전부 육지여도 통과합니다. `G-ASSET-CHANNEL`도 PASS (`readable` 21, `water_marker` 115, `readable_max_land_frac` 0.60).
- `G-LBL-OCC` 최악: `geo:GATUN` t=23.0333 s에서 occ **0.1711** (선체가 라벨을 덮음). 게이트 한도는 넘지 않아 PASS로 남았습니다.

요청: 중심이 운하/육지 코리더이면 `water_marker`를 유지하고, 발자국 육지 비율이 높은 `readable`/`geo` 선체는 그리지 마세요. `G-ASSET-TERRAIN`은 중심뿐 아니라 발자국(p90/max)으로 실패해야 합니다. 0.60 한도를 느슨하게 써서 통과시키지 마세요.

### 3.2 홍해 ident: 배는 돌아왔지만 v8c보다 퇴행

**부분 PASS, 카메라·스케일은 FAIL.**

- 프레임: `red_sea.mp4` **t=8.16 s** (ident hold `t_hold0=7.763`–`t_hold1=8.563`, `target_px=264`, factor 2.444).
- 모션 트레이스 t=8.1667: `asia_container` x=722.2, y=810.8, `visible=True`, phase=`cruise`, speed **220 px/s**.
- 손 측정(2× 그리드 크롭 → 1080×1920 환산, 시각 확인): 선수 (595, 785), 선미 (860, 800), 선체 길이 **265.4 px** = **13.82 %FH** = **24.57 %W**. ident 목표 264 px와 일치합니다.
- 문제는 그 크기가 **혼 오브 아프리카가 다 보이는 넓은 카메라** 위에 올라간다는 것입니다. v8c t=8.16 s는 홍해 안쪽에 적당한 크기 선체+더 타이트한 카메라입니다. PR #23 같은 시각은 선체가 없습니다.
- 증거: [`evidence/pr25/best_redsea_ident_v8c_vs_pr25.jpg`](evidence/pr25/best_redsea_ident_v8c_vs_pr25.jpg) 아래 줄.

요청: 264 px ident 크기는 카메라가 실제로 그 선체를 잡고 있을 때만 쓰세요. 넓은 지역 샷에서는 설계 크기(또는 줌에 따른 `G-ASSET-ZOOMSCALE`)로 돌아가고, ident 홀드는 v8c처럼 홍해 항로 위의 배를 따라가야 합니다. `_lane_bounds`가 화면 안 끝점(아덴만)에 배를 세워 두고 히어로 크기만 적용하는 구성은 안 됩니다.

### 3.3 `G-LBL-ANCHOR` — red_sea FAIL, 드리프트 54 px

풀 렌더 `[6/6]`: camera PASS, **labels FAIL**.

- `G-LBL-ANCHOR`: `drift_max_px` 한도 60.0, 위반 2건 모두 **t=5.7 s**, `drift_px` **54.0**, `step_px` 0.0.
  - `geo:RED SEA`
  - `geo:SUEZ CANAL`
- `clamp_frames` 246.

요청: 이 두 지명 라벨이 카메라 이동에 54 px 밀리지 않게 고치세요. 한도를 60 위로 올리는 해결은 안 됩니다. `pickle_request_label_region_fix.md`의 "에셋/카메라에 라벨이 밀림" 항목입니다.

### 3.4 금색 화살표가 너무 길고, 타이포를 뚫습니다

방향은 맞지만 길이·겹침이 문제입니다.

- 학습 표: 길이 = 선체 × 1.6, 최소 **199 px**, 상한 **0.30 W** (= 1080에서 324 px), 폭 10.6 px, `#B99F6D`.
- `red_sea` `G-ASSET-FLOW`: 화살표 1418, 프레임 1382, `len_p50` **199.0**, `len_px_max` 324.0, 대역 이탈 0. 에피소드 절반이 넘는 프레임에 화살표가 있습니다.
- 손 측정: 희망봉 t=54.0 s 화살표 길이 약 **209 px**.
- **t=38.5 s** `Galaxy Leader` / `Hijacked` 비트에 `asia_container`와 긴 금색 화살표가 같이 남아, 납치 피사체(유조선)와 타이포를 가립니다.
- 호르무즈 t=30.0 s: 금색 화살표가 **"GULF of OMAN"** 글자 위를 지나갑니다. 이 편 `G-LBL-OCC` FAIL (`geo:PERSIAN GULF` t=27.7667 s occ **0.1374**, 표본 프레임 occ_frac 0.0207).

요청: 최소 199 px을 넓은 샷에 그대로 강제하지 마세요. 레퍼런스 함대 화살표처럼 **그 샷의 선체·화면 비율**에서 다시 재고, 숫자/지명 타이포와 겹치면 그리지 마세요. Galaxy Leader 비트에서는 크루즈 컨테이너+화살표를 빼거나 훨씬 약하게 하세요.

### 3.5 `G-ASSET-CONTRAST` — 풀 렌더 FAIL, `--qc-only`와 불일치

피클 PR 본문: `red_sea`·`panama_canal` `--qc-only` 모두 35게이트 · 32 PASS · 3 WARN · **FAIL 0**.

독립 풀 30 fps 렌더의 `*.bot_qc.json`:

| 편 | 결과 | 수치 |
|---|---|---|
| `red_sea` | CONTRAST PASS | 표본 8, ΔL p50 118.5, 최소 78.1, dev_frac p50 0.32, 임계 min_delta_l **28.0** / min_dev_frac 0.30 |
| `panama_canal` | **FAIL** | 표본 12, ΔL p50 76.8, 최소 47.9, dev_frac p50 0.475. 최악: **t=24.37 s**, `canal_ship`, mode `geo`, ΔL p90 53.2, **dev_frac 0.207** (한도 0.30 미만) |
| `hormuz_strait` (미본 주제) | **FAIL** | 표본 8, ΔL p50 85.1, 최소 63.8, dev_frac p50 0.303. 최악 t=25.73 s `hormuz_tanker` mode `readable` |

요청: `--qc-only`와 풀 렌더가 같은 CONTRAST 샘플·같은 판정을 내야 합니다. 파나마 t=24.37 s가 한도 아래인데 0 FAIL로 보고되면 안 됩니다. 임계 28.0은 아래 §4.4대로 실측 최솟값 아래로 내리면 안 됩니다. 림/헤일로를 고쳐서 실제 대비를 올리세요.

### 3.6 CLI가 `--preset` / `--crf` 때문에 바로 죽습니다

`python3 episode_render.py --spec episodes/red_sea.yaml --out-mp4 …` → `AttributeError: 'Namespace' object has no attribute 'preset'`.

`main()`은 `preset=args.preset, crf=args.crf`를 넘기지만 argparse에 플래그가 없습니다. **이 버그는 main @ `1f753984`에도 있습니다.** `Makefile`의 `make episode`도 같은 엔트리입니다. 이번 검증은 `render(..., preset="veryfast", crf=19)`로 우회했습니다.

요청: `--preset`(기본 veryfast), `--crf`(기본 19)를 argparse에 추가하세요. 기본 렌더 경로가 죽으면 안 됩니다.

### 3.7 그 밖에 풀 렌더에서 난 것

- `red_sea` `qc_motion_strip.py`: **FAIL**. `subtitle_crossfade_overlap_frames` = 1, t=31.6 s (FAIL ≥ 1). 라벨 스케일 팝 22.7% at t=39.6 s는 WARN.
- Galaxy / 공격 비트 t=30.6–34.0 s: 선체는 물에 있고 항로와 맞지만, 선미에 폭발·회색 유닛이 겹쳐 지저분합니다. t=33.9 s 선체 길이 손 측정 **229.6 px** (11.96 %FH, 21.26 %W).

---

## 4. 게이트 게이밍 (고치지 않으면 다음 리뷰도 통과로 보지 않습니다)

숫자를 게이트에 맞춰 바꾸거나, 측정을 생략하고 PASS를 기록한 항목입니다.

### 4.1 `nose_error_deg`를 0.0으로 하드코딩

`episode_render.py`의 `self.asset.record(...)` 호출이 그려진 유닛에 대해 기수 오차를 **`0.0`으로 넣습니다** (`0.0 if fr.cap > 0 else None`, 비슷한 분기가 `op_ship` / `op_strikes` / `op_unit`에도 있습니다).

그 결과 `G-ASSET-HEADING`은 red_sea에서 n=1943, **p50=0.0, p90=0.0, max=0.0**, 한도 20.0으로 PASS. 이전 실측(미사일 3팩 경로 대비 p50 168.1° 등)과 모순됩니다. 실제 코를 재지 않으면 이 게이트는 의미가 없습니다.

### 4.2 `G-ASSET-STYLE`이 JSON `style_class`를 자기 자신과 비교

게이트는 레코드의 `style_class`가 표의 `qc.style_class`(기본 `stylized_3d`)와 같은지만 봅니다. 그 값은 `asset_placement`이 표에서 복사합니다. 실제 스프라이트는 여전히 `container_neopanamax_photoreal_3d.png`, `tanker_vlcc_photoreal_3d.png`입니다. `forbidden: ["photoreal_3d"]`는 파일명·화소를 보지 않아 항상 비어 있습니다. red_sea/panama/hormuz 모두 classes `["stylized_3d"]`로 PASS입니다.

### 4.3 `G-ASSET-SCALE` 상한을 올려서 새 하한을 통과시킴

유형별 `scale_pct_fh` 상한: 전투기 **3.4→5.0 %FH**, 드론 **3.5→4.8**, 미사일 **4.0→5.0**. 게이트 로직은 "천장만" 검사하고, 하단은 `min(구 하한, 가독 하한)`이라 사실상 느슨해집니다. 진주만 레퍼런스 전투기는 63–65 px (**3.3–3.4 %FH**)로 표에 적혀 있습니다. 하한을 키웠으면 상한 완화로 통과시키지 말고, 줌 규칙과 함께 레퍼런스 대역을 다시 적으세요.

### 4.4 CONTRAST 임계 28 < 실측 최솟값 30.8, 그리고 `--qc-only` vs 풀 렌더

`learned_asset_placement.json → visibility.qc`: `min_delta_l` **28.0**. 소스 문구 그대로 "measured: reference hull vs water dL **30.8–136.2** … **the 28 floor sits below the measured minimum**". 실측 최솟값 아래로 한 칸 내린 것입니다. 그래도 파나마·호르무즈 풀 렌더는 FAIL입니다(§3.5). `--qc-only` 0 FAIL과 풀 렌더 FAIL이 동시에 나오면, 공허한 통과로 봅니다.

### 4.5 `G-ASSET-TERRAIN`이 발자국을 무시

파나마: `center_on_land` 0인데 `footprint_land_p90` = `footprint_land_max` = **1.0**이고도 PASS, `worst: []` (중심 육지만 기록). red_sea도 `footprint_land_max` 1.0이 PASS로 남았습니다. §3.1과 같은 수정입니다.

### 4.6 `G-ASSET-SINGLEUNIT`은 `type == "unknown"`만 FAIL

red_sea units 2131, unresolved 0으로 PASS. 구운 3팩 PNG 사용 여부를 보지 않습니다. `pickle_request_asset_marking.md` §7의 단일 유닛 요구를 이 게이트가 막고 있지 않습니다.

### 4.7 `G-ASSET-FLOW` / `G-ASSET-VISIBLE`의 빈틈

FLOW는 폭 8–16 px, 길이 상한, 프레임당 ≤2, "이동 항로가 있으면 화살표 1개 이상"만 봅니다. 색 `#B99F6D`, 최소 길이 199, 속도 ≥12 px/s는 검사하지 않습니다. VISIBLE은 `water_marker` / `clamped`를 `channel_limited`로 빼서 하한 미달을 FAIL로 치지 않습니다. 의도가 있다면 리포트에 명시하고, 운하 마커가 다시 "점"이 되지 않는지 별도 한도를 두세요.

---

## 5. 완료 기준

1. 이 문서는 요청서입니다. **PR #25는 위 수정을 반영한 뒤에만 머지 후보**입니다. 지금 헤드를 머지하지 마세요.
2. 파나마 t=23.4 s에서 지협을 덮는 선체가 없어야 합니다. `G-ASSET-TERRAIN`은 발자국 육지 p90/max=1.0이면 FAIL.
3. 홍해 t=8.16 s ident는 v8c처럼 타이트한 카메라+지리적 스케일이거나, 넓은 샷에서는 264 px 히어로를 쓰지 않아야 합니다. 비교 시트를 다시 첨부하세요.
4. `G-LBL-ANCHOR` red_sea 54 px 위반이 0건이어야 합니다 (한도 상향 금지).
5. 금색 화살표가 Galaxy Leader·지명 타이포를 뚫지 않아야 합니다.
6. 파나마(그리고 가능하면 호르무즈) 풀 30 fps 렌더에서 `G-ASSET-CONTRAST`가 PASS여야 하고, 그 결과가 `--qc-only`와 같아야 합니다. 임계는 실측 최솟값 **30.8** 아래로 내리지 마세요.
7. `episode_render.py` CLI에 `--preset` / `--crf`가 있어 `make episode`가 죽지 않아야 합니다.
8. §4의 게이밍 6종(기수 0.0 하드코딩, 스타일 자기참조, SCALE 상한 완화, CONTRAST 28, TERRAIN 발자국 무시, SINGLEUNIT unknown만)을 실제 측정으로 고치세요.
9. 검증은 풀 렌더 + 프레임입니다. 게이트만 초록이어도 위 프레임이 그대로면 통과가 아닙니다.

---

## 6. 재현

```bash
# 토큰을 비운 뒤 PR 헤드를 워크트리로
env -u GH_TOKEN -u GITHUB_TOKEN git -c http.https://github.com/.extraheader= \
  fetch origin pull/25/head:pr25-latest
# episode_render.py CLI는 args.preset 버그가 고쳐지기 전엔 직접 render()를 호출해야 합니다.

python3 check_presets.py
python3 build_rules_ranges.py --check
python3 measure_linework.py --check
python3 build_learned_bot_requests.py --check
python3 -m pytest -q tests
python3 episode_render.py --spec episodes/red_sea.yaml --check
python3 episode_render.py --spec episodes/panama_canal.yaml --check

# 풀 렌더 산출: /workspace/ggt_learning_test_output/upload_pr25/
# 비교 시트 원본: 같은 디렉터리 compare/best_redsea_ident_v8c_vs_pr25.jpg,
#                 compare/best_panama_land_hull_pr25.jpg
```

미본 주제 스펙(검증용, 배송 에피소드 아님): `hormuz_strait` — `/workspace/ggt_learning_test_output/upload_pr25/specs/` 및 검증 워크트리 `episodes/`.

---

## 7. 이 PR이 닫지 않은 요청서 백로그

다음 턴에서 같이 닫지 않으면, 가독만 고친 채 예전 요청이 남아 있습니다.

| 요청서 | 아직 열린 것 |
|---|---|
| `pickle_request_text_typography.md` | 지명·수치 위계, 서체 학습, 숫자 위치 규칙, `G-NUM-ANCHOR` WARN (red_sea 8/9 이동) |
| `pickle_request_asset_marking.md` §7 | 기수(경로 접선), 구운 멀티유닛 팩 금지, 단일 유닛만, 유형별 배치. 게이트가 0.0/unknown만 보고 있음 |
| 같은 문서 §8 | 스타일 계급(포토리얼 vs GGT/스티커), 모션, 가독 크기와 **줌에 따른 스케일**, `G-ASSET-STYLE` / `SHADOW` / `MOTION` / `SIZE` / `ZOOMSCALE` |
| `pickle_request_reference_extras.md` (`ee748ae`) | 훅 종류, 컷 리듬, 소리-화면, 지도 색감, 로케이터, 시간 표시, 경로선, 엔딩, 이징. `G-REF-CUT`(red_sea 비트 중앙값 6.05 s > 레퍼런스 p90 4.6 s), `G-REF-COLOR` 계속 WARN |
| `pickle_request_vessel_water.md` | 등급별 수역·스케일 vs 수로 폭. 이번 파나마 지협 회귀가 이 요청을 다시 엽니다 |
| `pickle_request_label_region_fix.md` | `G-LBL-ANCHOR` 54 px, v8c ident 카메라 복원 |

---

## 8. 한 문단 요약

PR #25는 머지하지 마세요. **merge after fixes.** 화면 밖 여행자 수정과 금색 화살표 방향, 훅 유지, 긴 빨간 선 부재는 실측으로 확인했습니다. 막아야 할 것은 파나마 t=23.4 s 지협 선체(발자국 육지 max 1.0인데 TERRAIN PASS), 홍해 t=8.16 s에 265.4 px 선체를 넓은 카메라에 올리는 v8c 대비 퇴행, `G-LBL-ANCHOR` 54 px, 타이포를 뚫는 금색 화살표, 파나마 풀 렌더 `G-ASSET-CONTRAST` FAIL(`t=24.37`, dev_frac 0.207)과 `--qc-only` 0 FAIL 불일치, 그리고 기수 0.0 하드코딩·스타일 자기참조·SCALE 상한 완화·CONTRAST 28<30.8·SINGLEUNIT unknown만 같은 게이트 게이밍입니다. CLI `--preset` 크래시도 고치세요. typography, §7–§8 기수/단일유닛/스타일, reference_extras는 이 PR의 범위 밖 백로그로 남아 있습니다.
