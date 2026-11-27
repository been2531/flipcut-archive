# 피클 에셋 요청 브리프 (FlipCut documentary bank)

복붙용. 대상: 없는 에셋, 깨진 에셋만. 초상은 생성하지 말 것. 라이선스가 확인된 사진만 쓴다.

## 공통 납품 규격 (모든 항목)

- 캔버스: **512×512 RGBA**, 배경 완전 투명 (마젠타 키 없이 납품)
- 접지 앵커: **foot = `[256, 488]`** (가운데, 알파 하단). 측정 foot/pivot가 매니페스트 앵커와 같아야 함
- **halo = 0** (가장자리 컬러 번짐·핑크 링 0). `base=0` (받침·링·깃대 베이크 금지)
- 시점: 지도에 올리는 유닛·핀·랜드마크·FX는 **top-down 90°** (지평선 없음). 컷아웃 크기 비교도 원칙적으로 top-down. 메달리온만 정면 초상
- 스타일: 무광, 채도 낮은 자연색, 약간 위-왼쪽 주광. 네온·금빛 장식 금지
- 팔레트 토큰 (`style_system`): `color.no_neon=true`, `color.shadow_dir=(2,3)`, `typography.shadow_offset=(2,3)`, `region.glow_color=(248,244,230,200)`, `region.wash_color_bgr=(162,134,56)` (BGR). 강조 빨강은 맵 액센트 `(228,68,52)` — 핀도 이 빨강
- 파일명: `{id}.png`, id는 `snake_case` + `_docu` 접미. FX 시퀀스는 `assets_docu/fx/{name}/frame_00.png` …
- 경로: `flipcut/timelapse/assets_docu/` (FX만 `assets_docu/fx/{name}/`)
- 매니페스트 (`assets_docu/manifest.json`) 필드: `id`, `era`, `category`, `ko`, `file`, `canvas=[512,512]`, `bbox`, `size`, `anchor=[256,488]`, `foot=[256,488]`, `figure_h`, `base=0`, `style=docu`, `view`, `view_deg`, `pivot`/`pivot_mode`(화살·FX는 아래 예외), `use`, `source`, `license`, `qc`(`halo_ratio=0`, `halo_ok=true`, `measured_foot_y`가 foot과 일치)

---

## 1. 메달리온 초상 카드 (신규)

- 포맷:  Coggnize `OwwIxhPXheI`형 **팔각 플레이트**. 빨강/파랑 두 벌. 가장자리 헤어라인, 하단 이름 바, 드롭섀도. 히어로 폭 ≈ 프레임의 0.35. 초상은 사진 크롭만 (머리 ≈ 직경의 0.40, 어깨가 판 폭을 채움). **초상을 그리지 말 것. 라이선스 사진이 없으면 빈 플레이트만.**
- id 예: `medallion_plate_red_docu`, `medallion_plate_blue_docu` (빈 판). 인물 납품 시 `medallion_{slug}_docu`
- category: `figure`, view: 정면, foot `[256,488]`는 판의 하단
- 경로: `assets_docu/medallion_plate_red_docu.png` 등

### 초상 후보 (라이선스 확인 후에만 사용. 닮은꼴 생성 금지)

**홍해/Bab el-Mandeb 에피소드:** 후티 지도부·현직 정치인·선원 등 **살아 있는 인물은 퍼블릭 도메인이 아님**. 라이선스 사진이 오기 전에는 메달리온 슬롯을 비워 둔다. 생성 초상 금지.

**다른 에피소드에서 쓰기 좋은, 퍼블릭 도메인·정부 저작 후보** (납품 전 위키미디어/원 기관 태그를 다시 확인할 것):

- 해리 S. 트루먼 — 미국 연방 공식 초상, US government work (PD). Commons에서 official portrait 확인
- 드와이트 D. 아이젠하워 — 미국 공식 대통령 초상, US government work (PD)
- 더글러스 맥아더 — 미 육군 공식 사진, US government work (PD)
- 체스터 니미츠 — 미 해군 공식 사진, US government work (PD)
- 프랭클린 D. 루스벨트 — 미국 공식 초상, US government work (PD)
- 히로히토(쇼와): Commons에 PD로 표시된 **1946년 이전 공식 사진만** 후보. 태그가 PD/CC0가 아니면 제외. 새 얼굴 그리지 말 것
- 처칠·흐루쇼프·도조 등: Commons 라이선스가 PD/CC0로 확인된 파일만. 불확실하면 넣지 말 것

---

## 2. 3D 랜드마크 / 건물 프롭 (신규)

모두 지도 위 드롭용, **90° top-down**, 접지 그림자 없음(섀도는 모듈이 그림). 메시/프롭 한 장.

- `landmark_bab_el_mandeb_port_docu` — 현대 홍해 항만(부두·크레인·야드). era=modern, category=landmark. 바브엘만데브·아덴만 스케일. 경로: `assets_docu/landmark_bab_el_mandeb_port_docu.png`
- `landmark_pentagon_building_docu` — 오각형 관청 건물(펜타곤형). 실제 펜타곤 상표를 복제하지 말고, 다섯 날개 중정 관청 매스만. era=modern. `assets_docu/landmark_pentagon_building_docu.png`
- `landmark_kijongdong_village_docu` — 기정동형 선전 마을: 열 맞춰 선 건물 블록, top-down. era=modern. 특정 실존 건물 로고 복제 금지. `assets_docu/landmark_kijongdong_village_docu.png`

기존 은행 랜드마크는 고대/성서 쪽뿐이라 현대 지오 에피소드에 쓸 것이 없다.

---

## 3. 항공기 / 전투기 스프라이트 (신규·교체)

지금 은행: `unit_ww2_bomber_docu`, `unit_flying_missile_docu`, `unit_fpv_drone_docu`는 **3기 편대**이고 90° top-down이 불명확함. 지도 스케일에는 **단기·90° top-down**이 필요.

- `unit_fighter_jet_docu` — 현대 전투기 단기, 기수 +X, 90° top-down. era=modern, category=air. (Coggnize 4편에는 전투기가 없음 — 빈 슬롯 채움)
- `unit_tu95_bomber_docu` — 터보프롭 장거리 폭격기 단기(Tu-95형 실루엣, 역추진 프로펠러). 기수 +X, 90° top-down. era=modern, category=air
- `unit_flying_missile_single_docu` — 순항 미사일 **1기**, 기수 +X, 90° top-down. 기존 3기 편대를 대체해 홍해 타격 비트에 씀
- `unit_fpv_drone_single_docu` — 전술/자폭 드론 **1기**, 90° top-down

경로: 모두 `assets_docu/{id}.png`. 날개/동체 피벗이 캔버스 중심에 가깝게, foot는 동체 하단 `[256,488]`.

---

## 4. PR #17 수정 — 핀, 컷아웃, 피벗

### 4-1. 90° top-down 핀 + 진짜 빨강 핀 (교체)

현재 `marker_pin_red_docu` / `marker_pin_white_docu`는 **view_deg=60** 부감이라 지도에 눕혀 쓰기에 어색하다.

- `marker_pin_red_docu` — **90° top-down** 지도 핀. 색은 맵 액센트 빨강 `(228,68,52)` (주황·갈색 금지). 꼭짓점=foot `[256,488]`. tip = foot
- `marker_pin_white_docu` — 같은 형태, 흰색/크림 `(248,244,230)`
- `marker_dot_docu`는 이미 90°·104px라 유지. 앵커만 재측정해 `[256,488]`과 일치시키면 됨

경로: 기존 파일 교체 `assets_docu/marker_pin_red_docu.png`, `assets_docu/marker_pin_white_docu.png`. `view="top-down 90°"`, `view_deg=90`.

### 4-2. Top-down 크기 비교 컷아웃 (신규 또는 교체)

현재 컷아웃 4종(부르즈 할리파, 에펠탑, 자유의 여신상, 축구장)은 **정면 실루엣**이라 탑다운 지도와 안 맞는다.

- `cutout_burj_khalifa_topdown_docu`
- `cutout_eiffel_tower_topdown_docu`
- `cutout_statue_liberty_topdown_docu`
- `cutout_football_pitch_topdown_docu` — 105×68m 피치 평면 (이미 길이가 축이므로 이게 본 용도)

view=`top-down 90°`, `view_deg=90`, foot `[256,488]`, `scale_group=size_compare`, 매니페스트에 `real_height_m`/`real_length_m`/`px_per_m` 유지(축구장 105m = 비교 기준). 경로: `assets_docu/{id}.png`.

### 4-3. 피벗 = 매니페스트 앵커 (재작업)

여러 에셋의 측정 `foot`이 선언 앵커 `[256,488]`과 어긋남 (예: 보병 유닛 foot y=425–486, 랜드마크 450–486). 화살표는 예외로 매니페스트대로 — 샤프트 `pivot=[0,256]` `pivot_mode=left-center`, 화살촉 `pivot` 밑변 중앙 `base-center`. FX는 `pivot=[256,256]` `pivot_mode=center`.

- 발/접지가 있는 스프라이트: 픽셀 foot를 **정확히 `[256,488]`**에 놓고 매니페스트를 그에 맞출 것
- 다시 측정해 `qc.measured_foot_y`가 `foot[1]`과 같게

우선 재작업: 모든 `military` 유닛, `landmark_*`, `unit_flying_missile_docu`, `unit_fpv_drone_docu`, `unit_ww2_bomber_docu`, 핀, 컷아웃.

---

## 5. FX 공백 (신규 시퀀스)

기존: `fx_explosion_{small,medium,large}_docu`, `fx_smoke_oil_docu`, `fx_smoke_dust_docu` (8–10프레임, 90°, pivot `[256,256]`). 유지.

Coggnize Tsar/나가사키 시퀀스에 없는 것:

- `fx_flash_core_docu` — 짧은 섬광 핵, 6프레임, 흰색/크림 (네온 금지), 90°, pivot `[256,256]`
- `fx_shock_ring_docu` — 팽창 충격 링, 8프레임, 얇은 크림 원, 90°, pivot `[256,256]`
- `fx_fireball_docu` — 3D형 화구, 8프레임, 90°, pivot `[256,256]`
- `fx_mushroom_small_docu` — 작은 버섯구름 (나가사키형 지도 위 변형), 8프레임, 90°, pivot `[256,256]` (발은 기둥 하단)

경로: `assets_docu/fx/{flash_core,shock_ring,fireball,mushroom_small}/frame_00.png` … 매니페스트 id는 위 이름, category=`fx`, `view_deg=90`. **카메라 셰이크는 에셋에 넣지 말 것** (모듈이 흔들림 0으로 고정).

---

## 6. 우선순위

1. 90° 빨강/흰 핀 + foot/피벗 정합 (PR #17)
2. 단기 미사일·드론·전투기·Tu-95형 폭격기 top-down
3. FX: flash core, shock ring, fireball, mushroom small
4. 3D 랜드마크 3종 (항만, 오각형 관청, 기정동형 마을)
5. Top-down 크기 비교 컷아웃
6. 메달리온 빈 플레이트. 초상은 라이선스 사진이 올 때만
