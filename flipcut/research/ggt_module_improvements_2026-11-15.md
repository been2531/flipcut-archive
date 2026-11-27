# ggt_template 모듈 개선 — 2026-11-15 (인천 1950 스틸 검증 중 발견·수정)

로컬 `/workspace/flipcut-archive/ggt_template`만 수정. 푸시·커밋 없음. MP4 렌더 없음(`--stills-only`만).

## 1. 와이어링 (story.json → call_module)

| 항목 | 변경 전 | 변경 후 | 파일 |
|---|---|---|---|
| `TideGauge` | `extras`에만 있고 `call_module`·`instantiate_modules` 화이트리스트에 없어 story.json에서 쓸 수 없었다 | `engine:"tide"` 로 스테이징 | `modules/story.py` |
| `CloudVignette` | REFERENCE_COVERAGE GGT-2b/2c가 "story beat이 이름조차 못 붙인다"로 PARTIAL | `engine:"clouds"` (`preset` 지원) | `modules/story.py` |
| `FlashBurn` | `anim.py` 전용(모듈 레이어 없음) | `extras.FlashBurn` + `factory_flashburn` 핸들러 + `engine:"flashburn"` (`at`, `dur`, `side`, `peak`) | `modules/extras.py`, `modules/story.py` |
| `CountGrid` 아이콘 | 내장 실루엣만 그렸다(라이브러리 자산 미사용) | `icon`/`aspect`/`origin`/`col` passthrough → `assets/icons/silhouette/*.png` | `modules/story.py` |
| `FactionTint` `border_pins` | 항상 True → **어떤 국가든** 국경에 rising-sun 핀 + 적색 원판(일본 문법, `lat_min 29.8`)을 그렸다 | `border_pins`/`dot_style`/`pin_ll`/`marker_d`/`outline` passthrough | `modules/story.py` |
| 카메라 프리셋 | 집(house) 기본값 0 = 완전 고정(58초에서 슬라이드쇼) | `story.json "camera": "cinematic"|"punchy"|"drift"|"locked"` 또는 `{preset, pan, rot, roll}` → `MOTION` ContextVar | `modules/core.py`, `modules/story.py` |

## 2. 카메라 흐름 (core.py)

| 결함 | 측정 증거 | 수정 |
|---|---|---|
| 홀드 드리프트가 **누적** | `punchy`(0.020 H/s) 프리셋에서 t=25 s에 0.6° 누적 → "261 ships" 프레임이 함대가 아니라 해안을 비췄다 | 드리프트를 **홀드 국소**로 만들고 다음 글라이드에서 ease로 풀어냈다(스냅 없음, 누적 없음) |
| 팬 상한 계산이 평균 hd 사용 | Pusan→Incheon 5.2 s 글라이드가 계획 0.35 → 실측 0.376 H/s (CAM_SMOOTH) | `_move_need`가 **가장 좁은 프레임**(`min(hd)`)으로 정규화 → 계획 0.333, 실측 0.364 |

## 3. 프롭 / 레이아웃 (extras.py, layout.py)

| 결함 | 증거 | 수정 |
|---|---|---|
| `draw_prop`의 `w`가 투명 여백 포함 | `pp_warship` 잉크 217/512 → 20 %W로 지정한 배가 9 %W로 그려졌다 | 본체 잉크 박스로 크롭 후 `w`만큼 확대(스코어카드 "본체가 박스를 채움"을 실제로 만족) |
| `chrome_box` 표지판 박스 0.62 비율 | `_road_sign_sprite`는 `(w+24) × 0.78w×(1+0.32)+12`로 그려진다 → 박스가 45 % 작아 표지판이 함체 위에 남았다 | 실제 스프라이트 기하로 계산 |
| 프롭 박스 높이 고정 0.62 | 캐리어(0.45)·탱크(0.8)에서 어긋남 | `extras._resolve_prop`로 실제 종횡비 측정(캐시) |
| `_chrome_dxy`(픽셀)를 **경도에 더했다** | 지도 고정 크롬이 한 번 밀리면 박스 계산이 대륙 단위로 어긋났다 | 투영 후 픽셀 델타로 적용 |
| 충돌 해소가 **한 시점(에피소드 중간)** 카메라 | 서로 다른 비트의 프롭·표지판을 강제로 밀어냈다 | **둘이 함께 화면에 있는 시점**에서 pairwise 해소(3패스), 이동 가능한 크롬만 이동 |
| 지형 스냅이 화면 밖으로 걸어감 | `warship`이 100 % 물을 찾아 0.69° 서쪽으로 → 프레임 밖 | 탐색 반경을 프레임의 1/3(0.35×hd)로 제한, 목표를 0.999→0.80→0.60 순으로 |

## 4. QC 게이트 (qc.py)

| 게이트 | 이전 | 이후 | 실측 |
|---|---|---|---|
| `MUTE_OUTSIDE` (row 3 / REF1-1) | 존재 여부만 확인, `desat`/`dim`이 0이어도 통과 | 프레임을 두 번 그려 **내부 vs 외부 채도·명도** 측정. 통과: 0.069 (ratio 0.40, ΔV 0.47) / 실제 no-op(desat 0, dim 1): 0.475로 차단 | Egypt 5.0 s |
| `POST_LAND_CHAIN` (row 7) | `a < 0.20`만 확인 | 비트별 착지 순서(land → rings → hero → strike → transition)와 `land+0.18 s` 검증 + `landing_offset` 계층 스태거(+0.25/0.45/0.65/0.85) | 인천 12비트 0건 |
| `BASEMAP_RES` (신규) | 없음 — 135× 업샘플도 통과 | 비트 hd → 4096px 세계판 업샘플 배율. >16× WARN, ≤8× 선명 | 인천: 20×(8.4°) ~ 135×(1.25°) |
| `FRONT_STEAMROLL` (row 6) | 존재만 확인 | `draw_front`가 기록한 `_edge_at`으로 폴리라인 진행률 측정(≥40 %, ≥2 s) | boundary 데모 0.00→1.00 / 4.2 s |
| `sample_labels` 메모리 | 샘플마다 1080×1920 RGBA 프레임 보관 → 58초(290샘플)에서 `ArrayMemoryError` | 프레임 미보관(None) — 호출부는 쓰지 않는다 | 58초 플랜 QC 통과 |

## 5. 자산/재질 (asset_registry.py)

| 항목 | 이전 | 이후 |
|---|---|---|
| `navy` 틴트 | (78,92,107) — 짙은 청록 바다(luma ~50) 위에서 배가 (42,51,59)로 사라짐 | (120,134,150) — 함체가 읽힘. `cargo` (158,96,74), `armor` (110,122,86), `air` (146,154,166)도 같은 이유로 상향 |
| 함대 모형 | `warship`(216×201) | `battleship`(255×188, 함교·주포 디테일) |

## 6. 검증 (재현 명령)

```
cd /workspace/flipcut-archive/ggt_template
python3 -c "from modules.qc import run_demos; import json; print({k:v['n_block'] for k,v in run_demos().items()})"
# → {'network': 0, 'flow': 0, 'heatmap': 0, 'timeline': 0, 'story': 0, 'boundary': 0, 'label': 0, 'camera': 0}

python3 make_episode.py episodes/incheon_1950 --stills-only \
  --stills-at 2.7,6.4,11.2,15.0,19.8,25.8,30.0,34.0,38.0,42.4,46.8,54.5 \
  --stills-out /workspace/downloads/incheon_stills
# → ok True, blocking 0, max_pan 0.364 (cap 0.35+0.02), max_zoom 40.0 %/s, accel 1.298 (cap 1.35)
```
