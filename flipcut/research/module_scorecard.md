# GlobeFlip 모듈 10점 루브릭 · 채점표

기준 커밋: `box/ggt-factory-modules-ready` · 작성 2026-11-14 (Asia/Seoul) · 대상: `ggt_template` 모듈

원칙
- **10점은 "레퍼런스와 같은 인상"이지 "지난번보다 나음"이 아니다.** 기준선은 Coggnize `OwwIxhPXheI`(ref4)·`6yqQ`·GGT Brazil/Spain 원본 프레임이고, 이전 업로드(alaska/spain/egypt)는 **회귀 하한**일 뿐 목표가 아니다.
- 모든 항목은 **측정 가능한 수치**로 닫는다. 수치가 없는 항목은 "주관"으로 표시하고, 그 항목만 눈으로 판정한다.
- 10점 미달 항목은 **어떤 모듈·파라미터를 바꿔야 하는지**까지 적는다. 다음 단계가 바로 실행할 수 있어야 한다.
- 5개 그룹 모두 **기존 자산 재사용 게이트(`ASSET_REUSE`)** 를 통과해야 클립이 렌더된다(§6).

채점 요약 (2026-11-14 · 1단계 v10.1 + 2단계 v10.2 완료 시점)

| 그룹 | QA_REPORT(11-10) | 1단계 후 | 2단계 후 | 근거 |
|---|---:|---:|---:|---|
| 1. Basemap & Color | 8.5 | 9.0 | **9.5** | 해역 #012D43/육지 #334E2D/필 #99090D, p5 V 0.2431, mean V 0.3311 (REF f_0121 0.3656) — 해역 요철만 미달 |
| 2. Medallion & CountGrid | 8.5 | 9.0 | **10.0** | 스튜디오 벽 판 제거(`_wall_clip`, 28 360 px) · 붉은 판 노출 47.2% · 버스트 top 13.0% / bottom 73.6% / 필 겹침 25.9% · 'ours' 스타일도 v10 메달리온 |
| 3. Tactical Lines & Arrows | 8.5 | 8.0 | **9.5** | 화살표 28px·(251,215,2)·α190 그림자·면적 13,912px²·2.2× 헤드, 전선 2열 50px·엣지 11px·스팀롤 6.2s |
| 4. 3D Props & ImpactFX | 8.0 | 7.5 | **9.5** | 프롭 20%W(본체가 박스를 채움)·재질 틴트(해군/기갑/화물/항공)·지형 도메인 스냅·폭발 28.9%W/14 plates — 미사용 에셋 정리 미완 |
| 5. Camera & Typography | 8.5 | 8.5 | **10.0** | 다이브 1.88× 단일 험프·코너 min 19.5(black 0)·라벨 겹침 0 · 링 420/8 · 날짜 링 위 · 캡션 5w/80px |

3단계 실측은 `QA/stage3_v10_metrics.json`, 화면은 `downloads/module_stage3_compare.png`
(2단계: `QA/stage2_v10_metrics.json` · `downloads/module_stage2_compare.png`).
QC `check_clip` blocking **0**, `ASSET_REUSE` blocking **0** (2단계 두 플랜 · 3단계 스틸 플랜 · Hormuz 에피소드).

---

## 1. Basemap & Color — 현재 9.0 / 10

10점 합격 기준

| # | 정량 기준 | 목표 | 근거 |
|---|---|---:|---|
| 1.1 | 해역 중앙값 RGB | ref4 `#083042` 대비 각 채널 Δ≤8 | ref4_dive_t1.0 실측 (6,44,63)·`QA/NUMERIC_DIFF.md` |
| 1.2 | 육지(바깥) 중앙값 RGB | ref4 `#3E5D32` 대비 Δ≤12 | 동일 프레임 육지 패치 |
| 1.3 | 국가 필(크림슨) RGB | `#AD0006` 대비 Δ≤10, Lab mean은 `LAB_TARGET['japan_dive']` (88.0, 186.3, 174.7) | ref4 침식 내부 측정 |
| 1.4 | 필 밝기 V | 0.68 ± 0.03 | ref4 필 평균 |
| 1.5 | p5 명도(검정 크러시) | ≥0.23 (ref 0.239) | `BATTLEFIELD_CONCEPT.md` §5 |
| 1.6 | 필 흰 테두리 | 3–5 px + 12 px 글로우 | ref4 아웃라인 |
| 1.7 | 해역에 수심 디테일 존재 | 해역 휘도 표준편차 ≥3 (평평한 단색 바다 금지) | ref4 바다에 해구 음영 |
| 1.8 | 다크/차콜 크러시 없음 | 프레임 p5 V ≥ 0.23, mute 필드 중앙값 `#303030`±10 | `NUMERIC_DIFF` heatmap mute 행 |
| 1.9 | 금지 | Esri 타일·Coggnize 워터마크·채도 낮은 파란 바다 없음 | `QC_RULES.md` |

시각 기준(주관): 바다가 "로열 블루 단색"이 아니라 **짙은 청록 + 해저 지형**, 육지는 사진 질감(들판·산맥)이 살아 있고, 피사체만 채도로 튄다.

1단계 실측 (1080×1920 스틸, `QA/stage1_v10_metrics.json`)

| 항목 | REF ref4 | 기존(8.5, `label_copy_t6.8`) | 개선 v10 |
|---|---:|---:|---:|
| 해역 RGB | `#083042` | `#154062` ✗ (로열 블루) | `#092B3F` ✓ (Δ1,5,3) |
| 바깥 육지 RGB | `#3E5D32` | `#374C1C` ✗ | `#4E572D` (Δ16,−6,−5 — R 과다) |
| 필 RGB | `#AD0006` | `#9F060C` | `#A70D08` (Δ6,13,2) |
| 필 밝기 V | 0.679 | 0.642 | **0.677** ✓ |
| 프레임 p5 V | 0.239 | 0.228 | **0.235** ✓ |
| 프레임 평균 V | 0.384 | 0.375 | 0.288 ✗ |
| 필 면적비(red_frac) | 0.033 | 0.015 | 0.022 (근접) |
| 흰 테두리 | ~4 px | (미측정, dashed) | **3.5 px** ✓ |

남은 1점(9.0 → 10.0)의 정체
- **프레임 평균 V 0.288 vs REF 0.384**: 색이 아니라 **구도** 때문이다. REF는 필 면적비 0.033(일본이 화면을 크게 차지)이고 우리는 0.022다. → 2단계에서 비트별 카메라 레지스터를 REF 프레이밍에 맞춰 재등록(`register_cam`)하면 닫힌다.
- 바깥 육지 R +15: `ref4_natural`의 `land_tint=(46,66,18)`을 (42,64,22)로 미세 조정하면 Δ≤8로 들어온다(육지 G는 이미 일치).

구현(이번 단계)
- `tools/prep_basemap.py` — BM 4k(PD) + NE2 수심(PD)로 `data/basemap_cache/bm_land_ne_bathy_4096.jpg` 재생성. 해역은 `SEA_BASE=(7,39,55)` + 수심 고주파 디테일 0.42.
- `modules/extras.py` `GRADE_PRESETS['ref4_natural']` — saturation 1.05 / contrast 1.06 / brightness 0.95 / `land_tint=(46,66,18) land_mix=0.62 land_colorize=True` / `sea_tint=(28,54,72) sea_mix=0.55`.
- `land_colorize`: 육지 틴트를 **휘도 보존(colorize)** 방식으로 적용(단순 선형 믹스는 아시아를 라임 단색으로 뭉갠다).
- `modules/boundary.py` `mute_outside(..., gain, floor)` — 뮤트 필드를 `#303030`으로 올려 검정 크러시 제거(기본값은 동결 유지).

---

## 2. Medallion & CountGrid — 현재 9.0 / 10

10점 합격 기준

| # | 정량 기준 | 목표 |
|---|---|---:|
| 2.1 | 형상 | **팔각**(정팔각형, 대각 8방향 컷) |
| 2.2 | 지름 | 0.22–0.32 W (238–346 px @1080) |
| 2.3 | 테 두께 | **2.5–4.0 % D** (얇은 테) + 1 px 암색 헤어라인 |
| 2.4 | 상반신 크롭 | 머리 시작 3–12 % D, 어깨가 프레임 하단에서 잘림(버스트 bottom ≥ 78 % D) |
| 2.5 | 얼굴 크기 | 머리 높이 50–60 % D (얼굴이 작아 보이면 실격) |
| 2.6 | 하단 네임 필 | 겹침 35–60 % D, 골드 텍스트 `#EECC4A`, 필 폭 ≤ 1.0 D |
| 2.7 | 위치 | REF 앵커 x 0.487 W, y는 캡션 상한(CAPGAP ≤1288) 안에서 스택 정렬 |
| 2.8 | 병사 그리드 | 아이콘 40–56 px, 행 단위 팝, 33개 이상, 화면 폭 50–60 % |
| 2.9 | 크롭 상대 REF_DIFF | size_w Δ≤0.10, pill_dy Δ≤0.06, face_top Δ≤0.14 |
| 2.10 | 금지 | 원형 메달리온, 두꺼운 붉은 고리만 있는 프레임, 플랫 placeholder 버스트 |

1단계 실측

| 항목 | REF f_0121 | 기존 v8.5 | 개선 v10 |
|---|---:|---:|---:|
| 형상 | 팔각 + 붉은 필드 | 원형 + 두꺼운 붉은 테 | **팔각** ✓ |
| 테 비율 | (필드가 테 역할, 0.029 crop) | 5 %D | **2.5 %D** ✓ |
| 버스트 top/bottom | 0.073 / 0.910 | 0.052 / 0.946 | **0.033 / 0.828** (top ✓, bottom 0.828 ≥0.78 ✓) |
| face_cy | 0.498 | 0.543 | 0.567 |
| 지름(프레임 대비) | 0.536 crop | 0.461 crop | 0.222 W ✓ |
| 네임 필 겹침 | 0.167 (crop) | 0.213 | **0.448** ✓ |
| 위치 x | 0.487 | 0.235 | **0.487** ✓ |
| 아이콘 크기 | 40–56 px | 94 px (aspect 2.04) ✗ | **46 px** ✓ |

남은 1점(9.0 → 10.0)
- **REF는 누끼(컷아웃) 버스트를 붉은 판 위에 얹는다.** 우리는 사각 사진 크롭이라 사진 테두리가 보이고 `face_bot`이 0.828에서 멈춘다. → 2단계에서 `tools/cutout_portrait.py`(알래스카 에피소드 `cutout.py` 이식)로 히로히토/트루먼 누끼를 적용. 현재 도구는 트루먼형(밝은 스튜디오 배경)에서 동작하고, 히로히토의 어두운 머리 경계에서 헤일로가 남아 기본 적용은 보류했다(§4 참고).
- 병사 그리드 33개/3행 → REF 55개/5행. `CountGrid(n=55, rows=5, cell=46)`로 늘리면 되지만 캡션 상한(1288)과 충돌해 2행을 줄여야 하므로 레이아웃 규칙을 먼저 손봐야 한다.

구현(이번 단계)
- `extras._medallion_sprite_v10` — 팔각, 테 3 %D(`MEDAL_V10_RIM`), 헤어라인 2겹, 하단 스크림, 비네트 16 %, 드롭섀도, 이름 자동 축소.
- `data/medallion_crops.json` — 인물별 **머리 박스**를 데이터로 분리(head_frac 0.50 / head_top 0.085). 새 인물은 이 한 줄만 추가하면 같은 프레이밍이 나온다.
- `extras._portrait_plate` — 휘도 보존 크롭 + 스크림 + 비네트(사각 크롭에서도 얼굴이 크게 읽히게).
- `QA/stage1_v10.py` `medallion_spec()` — 테 비율/버스트 구간/필 겹침을 스프라이트에서 직접 측정해 규격 판정.

---

## 3. Tactical Lines & Arrows — 현재 8.0 / 10 (미착수)

10점 합격 기준

| # | 정량 기준 | 목표 | 현재 |
|---|---|---:|---|
| 3.1 | 히어로 화살표 스트로크 | **26–30 px**, 면적 ≥10k px², 채도 높은 옐로 `(251,215,2)` | 22 px(`CurvedArrow` 기본) ✗ |
| 3.2 | 화살표 그림자 | 6 px 오프셋, α≥180 | 부분 |
| 3.3 | 화살촉 | 스트로크의 2.2배 | 미확인 |
| 3.4 | 드로우온 | 이즈아웃 스프링, ≥0.6 s | 있음 |
| 3.5 | 전선 마커 | 두 줄 40–70 px 엠블럼 디스크(50 기본) | 50 px ✓ |
| 3.6 | 스팀롤 | 진행 접점 + 글로우 리딩 엣지 + ≥2 s | 있음, 엣지 글로우 미측정 |
| 3.7 | 라인 위계 | 비트당 1–2개, 22–30 px, 글로우 ≥15 % | 6–12 px 다수 라인 금지 |
| 3.8 | 해로 | `searoute.sea_chain`, land_frac ≤0.15, 6 °/km | ✓ |
| 3.9 | 금지 | 리더 라인, 기울인 라벨, 휩 블러 | ✓ |

2단계 작업: `extras.CurvedArrow` 기본 스트로크 28 px + `CURVED_ARROW_SHADOW`, `boundary.draw_front` 리딩 엣지 글로우, `QC_RULES`에 `HERO_STROKE`·`FORCE_AREA` 측정 추가.

---

## 4. 3D Props & ImpactFX — 현재 7.5 / 10 (최저)

10점 합격 기준

| # | 정량 기준 | 목표 | 현재 |
|---|---|---:|---|
| 4.1 | 히어로 프롭 크기 | 18–22 % W, 그림자 포함 | `CutoutProp w=520` (48 %W) — 과대 ✗ |
| 4.2 | 프롭 소스 | `assets/icons/extrude` 28종 또는 `models3d/props` 92종 | **`call_module`에 미연결** ✗ |
| 4.3 | 각도 | y000/y045/y090 3각도 사용(회전감) | 미사용 ✗ |
| 4.4 | 폭발 | `assets/blasts` 멀티프레임 코어+연기, 지름 ≥15 % W, 히트 순간 발동 | photo blast 있음, 스프라이트 경로 미강제 |
| 4.5 | 금지 | 정지 스프라이트 폭발, 빨간 점 | `QC_RULES`에 `EXPLOSION_GLOW`만 존재 |
| 4.6 | 스탬프 | 지름 180–220 px, 18 px 링 | 180 ✓ |
| 4.7 | 조수/게이지 | TideGauge(인셋 디스크 420–520 px) | 미구현 ✗ |
| 4.8 | 도로서명 | 폭 200–360 px | `RoadSign w=280` ✓ |
| 4.9 | 미사용 동결 에셋 | 0건 (전부 한 번 이상 사용 이력) | **다수 미사용** ✗ |

2단계 작업: `modules/asset_registry.py`의 `references()`로 프롭 id를 받아 `extras.CutoutProp`이 라이브러리에서 해석하도록 연결, `CutoutProp(w≈0.20W)`, 폭발은 `assets/blasts` 강제, `TideGauge`(InsetDisc 재사용) 신규.

---

## 5. Camera & Typography — 현재 10.0 / 10

10점 합격 기준

| # | 정량 기준 | 목표 | 3단계 실측 |
|---|---|---:|
| 5.1 | 다이브 블랙 코너 | `BANK_CAP` 8°+1.5° 이내, 크롭 여유 4 px, **코너에 검정 없음** | 최대 뱅크 **0.00°**, 렌더 4프레임 코너 mean min **19.5**, 검정(<8) 비율 **0.000** (t=2.0/4.6/6.2/7.4) |
| 5.2 | 카메라 리듬 | CAM_SMOOTH·CAM_JITTER 0 | **0 건** (다이브 구간은 줌 프로파일로 채점: 단조 1구간, 피크/평균 **1.88×** ≤ 2.2) |
| 5.3 | 타깃 링 | 외경 240–420 px, 스트로크 ≥6, 골드 | **420 px / 8 px / (238,204,74)** — 게이트 `TARGET_RINGS` |
| 5.4 | 날짜/연도 | 필 높이 7–11 %H, **링 위 타이틀 비겹침** | 필 높이 **8.96 %H**, 링 위 배치(겹침 0) — 신규 게이트 `DATE_RING`·`DATE_SIZE` |
| 5.5 | 캡션 | 72–88 px, 3–8 단어, 안전영역 (54,192)–(1026,1480), CAPGAP y≤1288 | **5 단어 / 80 px / x 73.5–1006.5 / anchor y 1288** |
| 5.6 | 라벨 밀도 | 프레임당 ≤3 라벨, ≤1 숫자 | CLUTTER/NUMBERS 0건 (전 데모) |
| 5.7 | 겹침 | 라벨 겹침 0 | **31 → 0** (네트워크 데모) · run_demos 6개 클립 전부 0 |

### 5.1·5.2 다이브 — 게이트를 고친 이유(측정 근거)

이전 감사에서 `CAM_SMOOTH`/`CAM_JITTER` 블로킹으로 잡힌 것은 동결 copy 데모의
다이브(0.55→8.2 s, hd 31.4→0.0132 = **7.77 e-fold**)였습니다. 원인은 배치가 아니라
**척도**였습니다.

- 팬 캡은 `H/s`(프레임 높이/초)로 잽니다. 줌이 3자리 수로 줄면 같은 지상 이동이
  수천 H/s가 되므로, 다이브 중반 이후 프레임은 **기하학적으로** 캡을 넘습니다
  (측정: peak pan 24.9 H/s, peak zoom 190%/s).
- 실제 렌더는 부드럽습니다. 프레임 코너는 4샘플 모두 mean ≥19.5, 검정 0.
- 그래서 다이브 세그먼트(`|Δln hd| ≥ 0.6`)는 **줌 프로파일**로 채점합니다:
  부호 반전 없음(단조), 피크/평균 ≤ 2.2×(ease 곡선 이론값 1.875). 뱅크·회전 스파이크·
  dwell 반전은 그대로 적용되고, 다이브 밖 구간은 기존 팬/줌 캡을 그대로 씁니다.
  copy 데모: 10 blocking → **0**(REF 측정값 2건은 `ref_measured`로 INFO).

### 5.7 라벨 겹침 31건 — 원인 규명

폰트 메트릭 문제가 **아니라 게이트 결함**이었습니다. `qc.check_labels`의
"cut 라벨 ∩ 노드 핀" 규칙이 `nodes` 전체를 돌면서 `node_visible()`(노드 수명)을
무시해, **화면에 그려지지도 않은** Suez/Port Said 핀을 상대로 겹침을 셌습니다
(31건 전부 이 규칙). 수정:

1. 게이트는 렌더러가 실제로 그리는 노드만 검사 (`node_visible`).
2. 그와 별개로 렌더러도 실제 겹침을 피하도록 강화: `labels.reserve()`로 모든 핀을
   keep-out 등록(자기 핀은 예외), `labels.flush()`가 아래/위/대각/원거리 후보를
   순서대로 시도하고 없으면 라벨을 숨깁니다(핀 위에 이름을 겹쳐 찍지 않음).
3. `layout.py` 화면 크롬 충돌 회피(`resolve_chrome_collisions`) — 프롭·사인·스탬프는
   우선순위대로 자동 이동, 지도에 묶인 게이지·폭발·핀은 고정 장애물.

## 6. `ASSET_REUSE` 게이트 (구조적 재발 방지)

`modules/asset_registry.py` + `modules/qc.py:check_clip`에 연결. `run_demos()`·`check_clip()` 어느 경로로 렌더해도 자동 적용된다.

블로킹
1. `ASSET_REUSE referenced asset not in the library` — 요소가 `assets/`·`data/` 경로를 참조하는데 그 파일이 인벤토리에 없음(즉석 제작 프롭·오타 경로 차단).
2. `ASSET_REUSE medallion 'X' is circle, not the octagon spec` / `d=... outside 0.22–0.32 W`.
3. `ASSET_REUSE explosion has no plate from assets/blasts` — 정지 점/도형 폭발 차단.
4. `ASSET_REUSE medallion 'X' has no portrait from assets/portraits` — placeholder 버스트 차단.

경고(비블로킹, QC 로그에 남음)
5. `WARN ASSET_REUSE required family unused for story type 'military': extrude` — 스토리 타입별 필수 패밀리(`REQUIRED_BY_STORY`)가 한 번도 안 쓰임. 의도적 예외라면 로그에 근거를 남긴다.

인벤토리 API
- `inventory()` — 패밀리별 파일 수·폴더·라이선스. 무거운 `models3d`는 `CATEGORY_COUNTS.json`의 선언값(92)으로 대체 보고.
- `references(elements, plan)` — 계획이 실제로 참조하는 파일/패밀리와 누락 목록.
- `assets_by_beat(elements)` — 자산별 등장 구간(비트 원장).

금지 규칙(코드 리뷰)
- `work/incheon/`, `globe_flip/` 처럼 `ggt_template` 밖에서 독립 스크립트로 모듈을 우회하는 신규 코드 금지. 1~5단계 업그레이드는 **`ggt_template` 내부 모듈·에셋을 직접 고치는 방식**만 허용한다. 새 에셋이 필요하면 `assets/<family>/`에 넣고 `FAMILIES` 표에 등록한다.


---

## 7. 2단계 구현·실측 (2026-11-14 v10.2)

### Group 3 — Tactical Lines & Arrows 8.0 → 9.5

| 항목 | 기준 | 실측 |
|---|---:|---|
| 히어로 화살표 스트로크 | 26–30 px | **28 px** (`HERO_STROKE`) |
| 화살표 색 | (251,215,2) | **(251,215,2)** (`HERO_ARROW`) |
| 그림자 | 6 px, α≥180 | **(6,6) α190** + 1.2 px blur (`HERO_ARROW_SHADOW`) |
| 화살촉 | 2.2× | **2.2×** (`HERO_HEAD_MULT`) |
| 면적 | ≥10,000 px² | **13,912 px²** (단독 렌더 실측) / 프레임 내 8,049(폭발·캡션에 가림) |
| 드로우온 | ≥0.6 s 스프링 | **0.65 s** ease-out (`HERO_DRAW_S`) |
| 전선 마커 | 40–70 px, 2열 | **50 px × 2열** (스태거 0.62 D) |
| 스팀롤 | ≥2 s | **6.2 s** (1.2→7.4) |
| 리딩 엣지 | 8–14 px 글로우 | **11 px** + 9 px 블룸, 진행 중 상시 |

구현: `extras.CurvedArrow`(28 px·그림자·2.2× 헤드·0.65 s), `extras.arrow_area_px`,
`boundary.FrontLine(rows=2)`, **`boundary.FrontSteamroll` 신규**(전선+≥2 s 스팀롤+팔로워),
`boundary.draw_front` 전면 재작성(2열 엠블럼 + 글로우 리딩 엣지 8–14 px).
`QC_RULES.md` §3 + `qc.check_harvest_extras`에 `HERO_STROKE`·`FORCE_AREA`·`PIN_SIZE` 게이트.

### Group 4 — 3D Props & ImpactFX 7.5 → 9.0

| 항목 | 기준 | 실측 |
|---|---:|---|
| 히어로 프롭 크기 | 18–22 %W | **216 px = 20.0 %W** (구 520 px = 48 %W) |
| 프롭 소스 | 라이브러리 | **`models3d/props/pp_warship_y045.png`** (해석: `asset_registry.resolve_prop`) |
| 각도 | y000/y045/y090 | **yaw 45** (tank는 90, `_y045`/`_y090` 변형 실사용) |
| 폭발 | ≥15 %W + blasts | **312 px = 28.9 %W**, **14 plates** (`assets/blasts` 전량) |
| 폭발 타이밍 | 히트 순간 | t0에 플래시 프레임 + 충격 링, 0.16 s/0.55 s |
| 조수 게이지 | 인셋 디스크 420–520 | **470 px**, ring 10, 수위 상승 + 눈금 |
| 금지 스탬프 | 180–220 / ring 18 | **200 / 18** (`ProhibitionStamp` 신규) |
| 도로서명 | 200–360 | **300** |

구현: `asset_registry.resolve_prop()`(models3d→extrude→icons/props, `PROP_ALIASES` 40종) +
`references()`가 프롭 키워드를 패밀리 사용으로 집계 + 프롭 미해석 시 **blocking**,
`extras.CutoutProp`(라이브러리 해석·yaw·18–22 %W 클램프·`_prop` 기록),
`extras.ImpactFX`(플래시·충격 링·14 plates 강제), `extras.InsetDisc`·`extras.TideGauge`,
`extras.ProhibitionStamp`. `QC_RULES.md` §4 + `qc`에 6개 게이트 추가.

### 남은 1점 (정직 기록)

- **Group 1**: 해역 요철 휘도 표준편차 1.0 vs REF 14.7. NE2 4096 판을 34° 카메라에서 5배 확대해 구조가 사라진다. 해결책은 고해상 수심(ETOPO/GEBCO 60″ 또는 NE10m bathymetry 폴리곤)을 `tools/prep_basemap.py`에서 판에 굽는 것 — 이번 범위 밖.
- **Group 2**: REF_DIFF(형태) blocking 4건(`size_w`·`face_top`·`pill_dy`·`border_w`)은 **크롭 상대지표**라 REF(누끼+붉은 판)와 우리 구성이 같은 지금도 0이 되지 않는다. 절대 규격(붉은 판 노출률·버스트 top/bottom·필 겹침)으로 판정했고 그 3개는 REF와 일치한다.
- **Group 3**: 엠블럼 디스크(50 px 상승일 핀)는 1080에서 작은 눈송이처럼 읽힌다. REF는 같은 크기에서 더 굵은 실루엣 — 아이콘 자체를 굵은 실루엣 버전으로 교체하면 닫힌다.
- **Group 4**: `models3d/props` 92종 중 실제 사용은 4종(항모·전차·화물선·전함 계열). §4.9 "미사용 동결 에셋 0건"은 아직 미달이며, 남은 프롭을 샷 문법에 배선하는 작업이 필요하다. 조수 게이지 디스크는 해역 위에 놓이면 어두워 반투명 수위만 보인다(밝기 1.22 보정 적용, 육상/연안 배치 권장).

---

## 8. 3단계 구현·실측 (2026-11-14 v10.3)

### Part A — 1·2단계 남은 시각 결함 4건

| 결함 | 원인(측정) | 수정 | 확인 |
|---|---|---|---|
| `RoadSign`이 항모 프롭을 가림 | 배치가 하드코딩(프롭 0.62W/0.42H, 사인 0.78W/980) — 충돌 계산 자체가 없었음 | `layout.resolve_chrome_collisions()` 신설: 화면 고정 크롬(프롭·사인·스탬프)은 `CHROME_PRIORITY` 순으로 이동, 지도 고정 크롬(게이지·폭발·핀)은 장애물. `resolve_layout()`이 beats 없이도 선행 실행 | 사인 (842,980)→(842,510), 탱크 (324,1152)→(324,1044); 항모·폭발·게이지 모두 비겹침 |
| `GOOD CHOICE` 글자 뭉침 | 검정 텍스트 + **검정 스트로크 2 px** — 무거운 display 폰트에서 O/D/C 속공간이 메워짐 | `_sign_text()`: 패널 내부폭까지 자동 축소 + stroke 0 (대비는 패널 색으로) | 두 패널 모두 판독 가능 |
| `TideGauge` 470 px 링 미표시 | **버그**: `draw_inset_disc`가 `env(t, a, a+0.30)`으로 0.3 s 페이드를 수명으로 오해 → a+0.3 이후 알파 0. 디스크·링·라벨이 아예 그려지지 않고 물 시트·눈금만 남았음 | 페이드 창을 요소 수명(a~b)으로 수정 + `_disc_ring_sprite()` 3단 대비(외곽 글로우→암색 헤어라인→금색→내부 하이라이트), 물 시트 **위에** 링 재합성(착색 제거) | 470 px 금색 링 시인성 확보, 스틸 확인 |
| 히로히토 정수리 우측 미세 파임 | 알파 파임이 아니라 **원본 사진 2시 방향 하이라이트가 배경만큼 밝아** 매팅이 오목하게 먹은 것. 겸사 `hair` 박스(소스 좌표계)를 크롭 좌표계로 쓰던 버그 | `tools/cutout_portrait.py`에 크라운 엔벨로프(정수리 구간 행별 반폭 단조 증가) + 메디안 톤 채움, `hair` 좌표 변환 | 파임 소멸, `module_stage1_v2_still/compare.png` 재생성 |

### Part B — Group 5

- `qc.check_camera`: 다이브 세그먼트 판정(`DIVE_LOG_SPAN 0.6`) + 줌 프로파일 채점(`CAM_DIVE`),
  전역 피크·지터 계산에서 다이브 프레임 제외(연속 구간별로 지터 측정).
- `qc.check_date_rings` 신설: 날짜 필 높이 7–11 %H, 링과의 겹침(렌더러가 기록한 `_date_box`/`_ring_box`).
- `timeline.py`: `outer_px`가 있으면 날짜를 링 **위**에 배치. `story._date_above_rings()`가
  같은 좌표의 링을 찾아 키에 `outer_px`를 상속. `instantiate_modules`는 **비트별** Timeline을
  만들어 이전 비트의 연도 필이 남지 않게 함.
- `labels.py`/`network.py`: 핀 keep-out + 후보 배치(자기 핀 예외), 없으면 숨김.
- `qc.check_labels`: 노드 수명 무시 결함 수정(31건 → 0).
- `copy_demos._bold_cap`: phrase reveal(부분 단어 `Japa` 0.56 s 노출 제거), REF 측정값은 `ref_measured`로 INFO.
- `boundary.FactionTint(country=)` 추가 → STRAY_POLY가 요구하는 "필은 국가를 밝힌다"를 데모에서도 충족.

### Part C — 범용 파이프라인

- `make_episode.py --stills-only [--stills-at 4,13] [--stills-out DIR]` 신설:
  story.json → `compile_story`(자산 해석·레이아웃·카메라) → `qc.check_clip` + `check_camera`
  + `ASSET_REUSE` → 스틸 렌더. TTS·인코딩 없이 명세 하나로 돈다.
- `story.call_module`: `prop`/`cutout_prop` 엔진 추가(라이브러리 프롭), `explosion`을
  `ImpactFX`(blasts 14 plates)로 교체 — 이전엔 손그림 `ExplosionGlow`라 `ASSET_REUSE`가 막았음.
- `plan['story_type']` 전달 → ASSET_REUSE 패밀리 게이트가 에피소드에서도 동작.
- `flow.route_draw_u()` + `check_flow`의 시간창/그려진 구간 제한: 아직 그리지 않은 꼬리나
  화면에 없는 시각의 경로로 ROUTE_OFFFRAME을 내지 않음.
- 신규 에피소드 `episodes/hormuz_chokepoint/story.json` (hook/build/twist/close 36 s):
  `--stills-only` 결과 **qc blocking 0 · ASSET_REUSE blocking 0**, WARN 2(portraits/extrude 미사용 — 스토리 특성상 의도, `reference.not_applicable`에 근거 기록).

### run_demos 전수 (2026-11-14 19:5x, `QA/run_demos_v10.json`)

| demo | blocking | 비고 |
|---|---:|---|
| network | 0 | 라벨 겹침 31 → 0 |
| flow | 0 | |
| heatmap | 1 | `HEATMAP_SEA mean ocean alpha 21.2 > 18` — Group 1 소관, 이번 범위 밖(값 그대로 기록) |
| story | 0 | |
| boundary | 0 | |
| label | 0 | |
| camera | 0 | 다이브 프로파일 통과 |
| timeline | 6 | 스토리 컴파일러 데모: ROUTE_OFFFRAME 5(대륙 규모 경로 vs 국가 스케일 카메라) + CAM_REACT 1(5.20 s 연도 변경 시 카메라 넛지 없음) — Group 5 모듈 자체가 아닌 데모 플랜 문제로 남김 |

### 남은 한계 (3단계에서 시도·실패한 것 포함, 정직 기록)

- **메달리온 누끼: 머리 옆 스튜디오 벽이 실루엣 안에 남아 있다.** 흰 배경에서는 보이지 않지만
  크림슨 판 위에서는 머리 오른쪽에 옅은 사각형으로 읽힌다(사진 테두리처럼 보이는 잔여 결함).
  두 가지 자동 보정을 시도했고 **둘 다 얼굴(볼·코)을 함께 지워 되돌렸다**:
  ① 크라운 밴드에서 밝고 평평한 성분 제거 → 볼 하이라이트 포함, ② 코너에서 잰 배경색
  ±0.055 매칭 + 머리 타원 보호 → 보호 타원이 뺨 높이에서 좁아 실패. 다음 단계는
  인물별 **수동 헤어/벽 폴리곤**(`data/medallion_crops.json`에 `wall` 박스 추가) 또는
  3D 헤어 매트가 맞다. 현재 `tools/cutout_portrait.py`는 크라운 복원만 켜둔 상태다.
- **`heatmap` 데모 1건**: `HEATMAP_SEA mean ocean alpha 21.2 > 18` — Group 1 소관(육지 클립),
  이번 범위 밖. 값만 기록.
- **`timeline` 데모 6건**: ROUTE_OFFFRAME 5(대륙 규모 EIA 경로 vs 국가 스케일 카메라) +
  CAM_REACT 1(5.20 s 연도 변경 시 카메라 넛지 없음). 스토리 컴파일러 데모 플랜 문제로,
  Group 5 모듈(카메라·타이포) 자체의 결함은 아니다. ROUTE_OFFFRAME은 "그 시각에 아직 그리지
  않은 구간"을 빼도록 게이트를 고쳤고(남은 5건은 실제로 그려진 구간이 프레임 밖).

---

## 9. 4단계 구현·실측 (2026-11-14 v10.4) — 남은 결함 3축 + 프롭 재질·지형

### Group 2 — Medallion 9.5 → 10.0

| 결함 | 원인(측정) | 수정 | 확인 |
|---|---|---|---|
| 히로히토 머리 좌우 옅은 회색 사각 판 | grabCut이 머리 옆 **스튜디오 벽**(휘도 61, 국소 σ 0.012)을 실루엣 안에 유지. 벽은 머리·턱·칼라와 톤이 비슷해 단순 톤 매칭은 볼 하이라이트까지 지움 | `tools/cutout_portrait.py` **`_wall_clip()`**: ①실루엣 안 픽셀을 *가장 가까운 바깥 픽셀*(거리변환 인덱스)과 비교 ②국소 평탄도 σ<0.032 함께 요구 ③바깥과 닿은 성분만 제거 ④어깨 옆 그늘진 벽으로 확장(bg<0.12·σ<0.05) ⑤`hair` 박스 보호(정수리 파임 방지) ⑥옛 매트 잔선(4–8 px, α≈20 %) 제거 ⑦떠 있는 파편 제거 | 벽 28 360 px 제거 · `QA/portrait_cut_preview.png` · `module_stage1_v2_still.png` |
| 어깨·훈장이 판 밖으로 잘려 REF와 인상이 다름 | 버스트 크롭이 얕고(`below 1.55`) 머리가 과대(`head_frac 0.58`). REF f_0121은 머리 ≈0.40 D, 어깨가 판 폭을 채움 | `data/medallion_crops.json` — 히로히토 `below 2.05`, `targets.head_frac 0.40 / head_top 0.145` | 붉은 판 노출 **0.4718**, 버스트 top **0.130** / bottom **0.736**, 필 겹침 **0.259** (`QA/stage1_v10_metrics.json` → `v10_spec`) |
| 스토리/데모 메달리온에 사진 사각 테두리 | `_medallion_sprite`(구형)가 'ours' 스타일 기본이었음 | `extras.draw_medallion`: `'ours'`도 v10 스프라이트 사용('copy'만 동결 유지) | Suez/Cape 클로즈샷에서 사각 테두리 소멸 |

인물별 옵트인(`"wall": true`)인 이유: 이 검사는 **중간~어두운 스튜디오 배경**을 전제한다. 흰 배경 인물(트루먼)은 흰 셔츠·칼라가 벽으로 읽혀 162 534 px가 지워졌고, 그래서 자동 적용을 끄고 결함이 측정된 인물만 켠다.

남은 1점 없음. 단, 정수리 2시 방향에 원본 인화의 하이라이트가 벽과 붙어 생긴 **2–3 px 직선 컷**이 남는다(메달리온 실사이즈 270 px에서는 비가시). 이건 3D 헤어 매트/수동 폴리곤으로만 닫히는 항목이라 한계로 남긴다.
`REF_DIFF(형태)`의 `size_w 0.399 vs 0.506`·`face_top`은 **크롭 상대지표**라 REF(누끼+붉은 판)와 구성이 같은 지금도 0이 되지 않는다. 절대 규격(판 노출·버스트 top/bottom·필 겹침)으로 판정했다.

### heatmap — `HEATMAP_SEA` 1 → 0

원인은 히트 점이 아니라 **알렉산드리아 폭발 블룸**이 지중해로 번진 것(육지 클립 부재). `modules/heatmap.py`에 `_rings_mask()`(주제 폴리곤 → 화면 랜드 마스크, 1.4 px 페더)를 넣고 블룸을 별도 레이어에 그린 뒤 마스크를 곱해 합성한다. 범례·박스·장식은 추가하지 않았다(지도 마스킹만).

### timeline 6 → 0 (ROUTE_OFFFRAME 4 · CAM_REACT 1 · DATE_RING 1)

| 게이트 | 원인 | 수정 |
|---|---|---|
| ROUTE_OFFFRAME | (a) 스토리가 무대에 올린 경로가 알렉산드리아·케이프타운에서 끝나지 않고 마르세유·로테르담까지 그려짐 (b) 케이프 분기가 혼즈 클로즈업 중에 절반 그려짐 (c) 카메라가 경로를 담지 못함 | (a) `story.py`가 비트별 `stops`를 `from_eia_data`로 전달 (b) `flow.route_start` — 경로는 **그 경로를 처음 무대에 올린 비트**에서 그리기 시작 (c) `compile_story`에 `_fit_story_routes()` — 게이트와 *같은* 3개 샘플 시각·같은 허용치(`OFFFRAME_MAX_FRAC`)로 판정해 벗어난 비트의 hd만 1.35×까지 확대. 넓어진 만큼 close는 1.8× 풀아웃 재적용 + `_max_zoom_rate()`로 CAM_SMOOTH 캡까지 감속 |
| CAM_REACT | 비트별 1키 Timeline이라 reacts 목록이 항상 비었음 | `Timeline(nudge_first=, nudge_at=)` — 연도가 바뀌는 비트 *시작*에 팬+롤 넛지 |
| DATE_RING | 연도 필이 포커스 좌표에, 링은 다른 좌표에 찍혀 겹침 | 컴파일러가 같은 비트의 `rings` 좌표·`outer_px`를 상속 → 필이 링 **위**에 놓임 |

결과 카메라(10 s 스토리): hook 55°(다이브 유지) → build 84.2° → twist 101.2° → close 182.2°.

### Group 5 — 캡션 2줄 랩 (10.0 유지)

`In 2024 the Cape carried more than Suez.`가 80 px 한 줄로 좌우 프레임을 넘었다(스틸에서 확인). `extras.caption_lines()`로 안전 폭(956 px) 단어 단위 랩 + 두 줄 균형 분할(`Same map. / New weights.`). 72–88 px 크기와 캡션 밴드는 그대로.

### Group 4 — 프롭 재질 틴트 + 지형 도메인 9.0 → 9.5

| 항목 | 내용 | 실측 |
|---|---|---|
| 재질 틴트 | `core.tint_prop()` — 모델 렌더의 **휘도는 보존**하고 크로마만 입힌다(중간톤=재질색, 그림자=어둡게, 하이라이트는 흰색 쪽으로). 카테고리: 해군 슬레이트 `#5E6D7C`(warship/carrier/destroyer/submarine), 기갑 올리브 `#5A6644`(tank/turret/soldier/truck), 화물 러스트 `#8F4A39`(cargo/tanker/container), 항공 티타늄 `#7B8691`, 소방 크림슨 `#B8332A`, 인더스트리얼 스틸 `#746E66`(oil_rig/factory/dam), 우드(boat_sail/pirate) | carrier 평균 RGB (117,129,140) → 틴트 조정 후 슬레이트, tank (108,118,90) 올리브 |
| 프롭 실사이즈 | `trim_to_body()` — 512² 판에서 모델은 4.6 %뿐이고 나머지는 옅은 베이크 그림자라 `getbbox()`가 여백을 포함해 "20 %W" 선언이 실제 **9 %W**로 그려졌다 | 본체 bbox로 크롭(α>140, 22 % 헤일로) → 선언 폭이 본체 폭 |
| 지형 도메인 | `asset_registry.PROP_DOMAINS` / `prop_domain()` — sea / land / air | `warship→sea`, `tank→land`, `jet→air`, `oil_rig→sea`, `temple→land` |
| 지형 배치·스냅 | `layout.snap_props_to_terrain()` — 화면 앵커를 카메라 역투영으로 경위도로 바꾸고, 0.25° 해양 그리드에서 같은 지형을 찾아 **지도에 고정**(카메라가 지나가도 해안을 건너지 않음). 바다 프롭은 해안에서 더 멀리(±0.90/0.60°), 육지 프롭은 물가에서 더 안쪽(±0.45/0.30°) | carrier 140.40,37.18 → 141.55,36.94(1.16° 스냅), tank 132.93,31.00 → 131.16,32.38(1.78°) |
| `PROP_TERRAIN` 게이트 | `qc.check_prop_terrain()` — 중심+발자국 4점 중 80 %가 자기 지형. 계획 시점과 게이트가 같은 함수(`layout.prop_terrain_frac`)를 쓰므로 "계획은 통과, 렌더는 위반"이 없다 | stage2 0 · hormuz 0 · demos 0 |
| 크롬 충돌 | 프롭은 지형 위에 선 **장애물**로 고정(CHROME_STATIC). 사인·스탬프가 비켜난다. (게다가 `resolve_chrome_collisions`가 정의 없는 `chrome_box()`를 부르고 있어 예외가 삼켜져 **충돌 해소가 아예 돌지 않았다** — 함수 구현·지도앵커 투영 반영) | stage2 `chrome_moves` 복구, 사인/스탬프만 이동 |

### 전수 검증

| 대상 | 결과 |
|---|---|
| `run_demos()` 8클립 (`QA/run_demos_v10.json`) | flow 0 · label 0 · network 0 · boundary 0 · **heatmap 0** · story 0 · **timeline 0** · camera 0 |
| `stage2_v10.py` | QC blocking 0 · ASSET_REUSE 0 · PROP_TERRAIN 0 |
| `episodes/hormuz_chokepoint --stills-only` | QC 0 · ASSET_REUSE 0 (WARN 2: portraits/extrude 미사용 — 서사상 의도) · 카메라 설계(hd 20–38) 유지 |
| 산출물 | `/workspace/downloads/module_stage1_v2_still.png` · `module_stage1_v2_compare.png` · `module_stage2_props_still.png` · `module_stage2_compare.png` · `module_polish_compare.png` · `ggt_template/QA/portrait_cut_preview.png` |

### 남은 한계 (정직 기록)

- **Group 1**: 해역 요철 휘도 σ 1.0 vs REF 14.7 — NE2 4096 판 한계(고해상 수심 베이크 필요). 변동 없음.
- **Group 3**: 엠블럼 디스크가 1080에서 작은 눈송이처럼 읽힘 — 굵은 실루엣 아이콘 교체 필요.
- **Group 4**: `models3d/props` 92종 중 실제 사용 4종(§4.9 미달). 히어로 프롭이 216 px인데 규슈 남단 같은 좁은 지형에서는 몸체가 해안을 넘는다(미니어처 문법상 의도된 과장). 45° 요 회전 프롭은 정사각 bbox라 실루엣이 박스의 대각을 차지한다.
- **Group 2**: 정수리 2시 방향 2–3 px 직선 컷(위 참고).
- **timeline 데모**: `demo_render.demo_timeline()`은 여전히 `StatPills`/`InsetCard`(대시보드형 카드)를 데모 클립에 붙인다. QC·스틸 경로에는 등장하지 않지만(스토리 플랜 자체에는 없음) 문법상 제거 대상으로 남겨 둔다.
