# SCHEMA.md — `story_v2.json` 작성 규격 (Grok 봇 → v2core CLI)

이 문서는 **작성자(봇)와 검사기(`v2core/schema.py`) 사이의 계약**입니다. 봇은 주제만 받아
아래 형식의 `story_v2.json` 한 개를 쓰고, 그 뒤는 파이썬이 0토큰으로 검증·QC·렌더합니다.

```
봇: story_v2.json 작성
 → python3 ggt.py validate <ep>      # 형식 오류(코드) 반환, 통과해야 다음
 → python3 ggt.py narrate <ep>       # Supertonic M1 비트별 합성 + Whisper 정렬 → out/master_timeline.json
 → python3 ggt.py mix <ep>           # 보이스 + 이벤트 SFX, -14 LUFS
 → python3 ggt.py qc <ep>            # 실측 게이트 (story 컴파일러 autodirect 적용 후). Staging 7종은 qc_v2.gate_path_ride 외.
 → python3 ggt.py render <ep> --start 0 --end 450   # 프레임(+ --join 시 mp4)
 → python3 ggt.py sheet <ep>         # REF|OURS 비교 시트 (GGT_OUT 폴더, 기본 /workspace/downloads)
```

새 clone에서 처음 한 번: `python3 tools/fetch_ne.py` (Natural Earth 10m admin-0/1 → `data/ne*`, gitignore).
폰트는 `assets/fonts/`에 커밋돼 있다(Montserrat·Archivo Black OFL 정적 인스턴스, `tools/prep_fonts.py`).

`narrate` 세부:
* 비트마다 `say` 한 테이크(`v2core/synth_worker.py`, Supertonic `supertonic-3`, 목소리 `audio_first.voice` 기본 M1,
  속도 `audio_first.speed` 기본 1.13) → `<ep>/audio/m1/c_XXX.wav` + `takes.json`. 텍스트/속도가 바뀐 경우만 재합성.
* 목표 길이 = `ref_stats.duration` → `total_hint` → `format`("60s"). 비트 간격 0.15–0.80 s로 못 맞추면 속도를 한 번 재조정(0.9–1.5).
* `audio_first.py`가 voice.wav를 붙이고 faster-whisper 단어 정렬로 `out/master_timeline.json`을 쓴다.
* 인터프리터: `GGT_SUPERTONIC_PY`(기본 `/workspace/venv-supertonic/bin/python`), 현재 파이썬에 faster_whisper가 없으면
  `GGT_WHISPER_PY`(기본 `/workspace/venv-whisper`). 모델 `GGT_WHISPER_MODEL`(기본 base.en, 캐시에 small.en만 있으면 small.en).
* `qc`의 LAYER_MIN은 타임라인보다 새 렌더 산출물(`out/layer_counts_15s.json`, 렌더한 구간만)이 있으면 그것을, 없으면 0.5 s 간격 샘플로 전체 타임라인을 잰다. 전체 검사는 qc를 render 전에 돌릴 것.
* 합성은 테이크마다 시드 고정(`seed`, 기본 1234)이라 새 clone에서도 같은 음성·같은 QC 수치가 나온다.

## 1. 최상위

| 키 | 필수 | 형식 | 의미 |
|---|---|---|---|
| `id` | 권장 | str | 에피소드 식별자 |
| `title` | 권장 | str | 내부 제목 |
| `format` | – | `"60s"` / `"80s"` | 목표 길이 표기(게이트는 `ref_stats`를 우선) |
| `total_hint` | – | float | 예상 총 길이(초) |
| `cam_range` | – | `"authored"` \| `[lo, hi]` | 카메라 hd 압축 범위. 원본과 다른 스케일이면 `"authored"` |
| `projection.xs` | – | 0.4–3.0 | 수평 배율(원본이 세로 화각 같은데 론을 더 담는 경우 1.4~1.5) |
| `grade.land` / `grade.sea` | – | `[r,g,b]` 0–255 | 판 색조. 지역에 맞게(정글=녹색, 사막=황갈) |
| `cam_policy` | – | dict | 카메라 리듬 상수(`long_hold_s`, `sub_gap_s`, `sub_dist_max_h`, `burst_max`, `target_dv`) |
| `subjects` | – | [str] | 이 에피소드의 주체 지역. `FILL_CONTEXT`가 채색을 허용하는 근거 |
| `ref_stats` | – | dict | 레퍼런스 실측값. 있으면 QC가 이 값을 기준으로 판정 |
| `time_aligned` | – | bool | true면 비교 시트가 같은 시각을 본다 |
| `basemap.plates` | – | [str] | 사용할 판 이름(현재 `darien_*`, `uk_*`, `world_z4`) |
| `beats` | **필수** | [beat] | 아래 |

`ref_stats` 예: `{"duration":60.0,"words":184,"wpm":183,"hard_cuts":5,"zoom_range_x":210,
"moves_per_10s":2.7,"cut_times":[22.93,...],"wpm_windows":[[0,204],...]}` — 없으면 UK 기준값이 쓰인다.

## 2. beat

| 키 | 필수 | 형식 | 의미 |
|---|---|---|---|
| `id` | **필수** | str (유일) | 비트 식별자 |
| `role` | – | `hook`/`setup`/`turn`/`payoff`/… | 연출상 역할 |
| `say` | – | str | 내레이션 전체 문장(합성용) |
| `clauses[]` | **필수** | `{say, cap}` | 한 clause ≤ 3.5초, `cap` ≤ 6단어 |
| `cam` | **필수** | 아래 | 구도 |
| `plate` | – | `{state, fills[]}` | 판 상태/지역 채색 |
| `overlays[]` | – | [overlay] | 장치들 |

### cam

```json
"cam": {"lon": -79.5, "lat": 8.6, "hd": 4.6, "transition": "glide"}
"cam": {"moves": [[0.0, -148.0, 62.0, 11.0], [1.05, -144.0, 58.0, 40.0],
                  [2.45, -126.0, 40.0, 84.0], [4.0, -100.0, 16.0, 118.0]]}
```
* `moves[i] = [t, lon, lat, hd(, ease)]`, `t`는 **비트 시작 기준 초**, 그 시각이 "도착"이다.
* `ease`: `glide`(기본) · `hold`(그 자리 유지) · `cut`/`hard`(하드 컷; `ref_stats.hard_cuts` 예산 안에서만).
* `hd` = 세로 화각(도). 작을수록 확대. 원본의 줌 범위(예: 210배)를 그대로 쓰려면 `cam_range: "authored"`.

## 3. plate

```json
"plate": {"state": "sat",
          "fills": [{"region": "North America", "col": "#5EC8F6", "a": 2.95, "b": 5.9,
                     "alpha": 0.62, "why": "REF t=03.40 s floods the north"}]}
```
* `state`: `sat` · `night` · `pastel` · `flash` · `inverse` · `blueprint` · `sepia` · `dark` · `parchment`
  (`parchment` is an aged-paper grade: warm sheet over a little of the satellite relief, heavier fibre than sepia.)
  (마지막 4개는 v1 판 룩을 그대로 쓴다. 알 수 없는 값은 기본 그레이드로 렌더되고 경고만 낸다.)
* `fills[]`: `region`은 Natural Earth 이름(국가) 또는 `"Country|Province"`(admin-1).
  `a`/`b`는 비트 시작 기준 초. **a<0이면 앞 비트에서 승계**하는 채색이다.
  오버레이 `a`도 같다. 앞 비트에서 이미 그려진 선·프롭을 이어 가려면 `a`를
  그 장치의 출생 시각(절대)까지 되돌린다. 허용 범위는 −180…600 초.
  `why`가 없어도 되지만, 주체/발화/타깃/승계 중 어느 것도 해당하지 않으면 `FILL_CONTEXT`가 막는다.

## 4. overlay 종류

모든 overlay: `kind`(필수), `a`(비트 시작 기준 초, 기본 0), `b`(종료 초; 없으면 에피소드 끝까지 유지 → **꼭 지정**),
`pos: [x,y]`(화면 비율) 또는 `geo: [lon,lat]` 중 하나.

| kind | 필수 필드 | 선택 | 설명 |
|---|---|---|---|
| `wordmark` | `text` | `size_h`, `col`, `bleed`, `glow`, `sub` | 초대형 세리프. 폭은 항상 0.88W 이하로 클램프 |
| `display` | `text` | `size_h`, `col`, `sub` | 중간 크기 세리프 문구 |
| `number` | `text` | `size_h`, `chip`, `sub` | 숫자 카르투슈 |
| `label` | `text` (+`region` 권장) | `fs`, `leader` | 지역명. 폴리곤 안 배치 시도 → 밀리면 리더선 |
| `capital` | `text`, `geo` | `region` | 수도 점 + 이름 |
| `chip` | `text` | `pos` | 그라데이션 알약 라벨 |
| `quote` | `text` | `pos` | 인용(지도 위 타이포) |
| `flag_card` | `flag` | `size_w`, `crown` | 국기 카드 (`flags/<name>.png`) |
| `hex_badge` | `size_w` (0.05–0.6) | `col`, `icon`(`crown`/`passport`/`guard`) | 육각 메달리온 |
| `prop` | `icon` | `h`, `col`, `yaw` | 3D 프롭. `icon`은 `tank` / `model:car_sedan` / `extrude:ship` / `art:<fluent이름>` |
| `blast` | – | `look`(`explosion`/`smoke`/`fire`/`spark`), `size` | 폭발·연기·불꽃·스파크 아님: 시퀀스 애니메이션 |
| `eyes` | – | `size` | 만화 눈 장치 |
| `crowd` | – (`region` 권장) | `n`, `red`, `col`, `fig_h` | 인파. 최대 12명, 겹침 ≤0.12, 따뜻한 흰색+`red` 비율만큼 빨강, 개별 그림자·테두리. `region`이 있으면 그 지역 위 빈 자리에 선다 |
| `route` | `pts` (≥2) | `w`, `col`, `dash`, `glow`, `reveal`, `gap{lonlat,size}`, `dots` | 경로선(히어로 라인). `w`와 무관하게 1080폭 기준 **최소 22 px + 글로우 + 어두운 외곽선**(`comp.HERO_MIN_PX`). `gap`은 끊긴 지점의 X 표시 |
| `measure` | `pts`(2점) | `text`, `w` | 거리 화살표 + 회전 라벨 |
| `danger` | – | `geo`, `r`, `skull_h`, `col` | 붉은 위험지대 + 해골 |
| `flash` | – | `a`/`b` (짧게) | 판 전환 섬광 |
| `inset` | `src` | `size`, `aspect`, `pos`/`geo` | **실사·자료 인서트**(육각 프레임). `src`는 `assets/` 기준 경로(예: `graphics/fundy_minas_nasa.jpg`) |
| `archive` | `src` | `size`, `aspect`, `tilt` | **사료 사진 카드**(흰 프레임, 기울기, 그림자) |

### 예시 (인서트 + 3D 프롭 + 사료 카드)

```json
{"kind": "inset",   "src": "graphics/fundy_minas_nasa.jpg", "size": 0.62, "aspect": 112, "pos": [0.5, 0.47], "a": 0.2, "b": 1.9}
{"kind": "archive", "src": "portraits/cut/macarthur_nara_6233761_cut.png", "size": 0.46, "tilt": -4.5, "pos": [0.5, 0.40], "a": 0.3, "b": 2.0}
{"kind": "prop",    "icon": "model:car_sedan", "h": 0.115, "pos": [0.34, 0.46], "a": 0.1, "b": 1.9}
{"kind": "blast",   "look": "explosion", "size": 0.22, "pos": [0.5, 0.72], "a": 1.2, "b": 2.0}
```

### story 컴파일러 (`v2core/autodirect.py`, `episode.load()`에서 자동)

타임라인이 붙은 story에 렌더·믹스·QC 전에 한 번 돈다. 추가/변경한 것은 `"auto": "<규칙>"` 표시와
`story["_autodirect"]` 로그로 남는다. 끄기: 최상위 `"autodirect": false` 또는 `{"cover": false, "gaps": false, "numbers": false, "crowds": false}`.

* **cover** — 캡션 창의 75% 이상에 주제 장치(경로·채색·라벨·프롭·인파 등; `display`/`quote`/`flash` 제외)가 보여야 한다.
  모자라면 ① 같은 비트에서 늦게 시작하는 장치를 캡션 시작으로 당기고 ② 캡션이 선(highway/road/cable/pipeline/front…)을
  말하면 가장 가까운 route를 복사하고 ③ 캡션이 지역 이름을 말하면 그 지역을 채색하고 ④ 아니면 에피소드 주제 지역을 채색한다.
* **gaps** — 비트 사이 숨 구간에 맨 지도가 되지 않게 직전 채색/장치를 다음 장치까지 늘린다(LAYER_MIN).
* **numbers** — 숫자·크기 단어(`BILLIONS`, `30,000`) 장치에 단위가 없으면 문장에서 통화/단위와 주어를 뽑아
  `text`(`$ BILLIONS`)와 `sub`(`THE COST`)를 채운다. 직접 `sub`를 쓰면 그대로 쓴다. 4자리 연도는 예외.
* **crowds** — 같은 지역의 인파 두 개가 겹치면 앞의 것이 다음 것 등장 시점에 끝난다.

캡션은 창 전체에서 불투명도 1.0(페이드 프레임 없음), 밝은 판 위에서는 자동 스크림.

## 5. 검사기가 돌려주는 오류 코드 (`validate`)

`E_ROOT` `E_BEATS` `E_BEAT` `E_BEAT_ID` `E_BEAT_DUP` `E_CAM` `E_CAM_KEY` `E_MOVE` `E_MOVE_T`
`E_MOVE_GEO` `E_MOVE_EASE` `E_CLAUSES` `E_CLAUSE_SAY` `E_CAPTION_WORDS` `E_OV_KIND` `E_OV_TEXT`
`E_OV_ROUTE` `E_OV_MEASURE` `E_OV_SRC` `E_OV_ICON` `E_OV_FLAG` `E_OV_A` `E_OV_WINDOW` `E_OV_SIZE`
`E_PLATE_STATE`(→경고로 완화) `E_GRADE` `E_PROJECTION` `E_CAM_RANGE` `E_TOTAL`
경고: `W_PLATE_STATE` (알 수 없는 판 상태 — 기본 그레이드로 렌더됨)

## 6. QC 게이트 (모두 실측, `qc_v2.py`)

| 게이트 | 무엇을 재나 | 한계 |
|---|---|---|
| `WPM_BAND` | 10초 창 발화 속도 vs 레퍼런스 창 | ±30 WPM, 90% 이상 창 |
| `CLAUSE_MAX` | 가장 긴 clause | ≤ 3.5 s |
| `EVENT_GAP` | 시각적 이벤트 사이 간격 | ≤ 3.2 s |
| `LAYER_MIN` | 렌더 프레임의 레이어 수 | ≥ 5 (첫 1.25 s 제외) |
| `HOLD_ALIVE` | 정지 구간 카메라 크리프 | 0.008–0.10 H/s, 정지샘플 <5% |
| `CAM_BURST` | 무브 밀도·버스트 길이·이동비중·줌범위·롤 | 2.0–5.5/10s, 0.35–1.25s, 14–36%, ≤4.5x(UK) |
| `ZOOM_BAND` | 줌률 | steady ≤90 %/s, whip ≤600 %/s |
| `CAM_FLOW` | 프레임간 겉보기 이동/줌 점프/키 스냅 | 3.0 px/f², 1.5 %/f, 3.0 px |
| `TEXT_LOCK` | 글자 텔레포트 | 0 px(6 px 이하) |
| `CAPTION_BOX` | 캡션 위치·크기·길이 | y 71.4 %H, cap 2.42 %H, ≤6단어 |
| `SILENCE_ZERO` | 첫 단어/캡션 지연 | ≤0.15 s / ≤0.1 s |
| `PAUSE_BAND` | 최대 침묵 | ≤0.9 s(0.25s 미만 비중 ≤0.4) |
| `PLATE_TURN` | 판 전환 수 vs 하드컷 예산 | 하드컷 ≤ `ref_stats.hard_cuts` |
| `TEXT_DWELL` | 요소별 실제 노출 초(30fps 리플레이) | 라벨 1.30 s 등, 캡션 0.70 s |
| `MIX_HEADROOM` | 피크/LUFS | peak ≤0.97, −14±0.5 LUFS |
| `FILL_CONTEXT` | 채색 근거 | 위반 0 |
| `PLATE_PAD` | 판이 못 덮는 프레임(단색 채움) | 0 (안티메리디안 래핑 포함) |
| `SAFE_MARGIN` | 프레임 밖으로 잘린 글리프 | 0 |
| `SFX_LAYER` | 이벤트 SFX 밀도 | 4–20개/10s, −14 LUFS |
| `SUBJECT_COVER` | 캡션 창마다 화면에 실제로 보이는 주제 장치/채색 비율(10 Hz, collect+layout) | 각 창 ≥ 0.75 |
| `HERO_LINE` | route를 빈 프레임에 그려 잰 코어 굵기(거리변환 능선 중앙값)·글로우 링 | ≥ 22 px @1080w, 글로우 ≥ 60 % |
| `CAPTION_HOLD` | 캡션 30fps 불투명도 + 캡션 밑 판 밝기 p90 → 흰 글자 WCAG 대비 | alpha 1.0 전 프레임, 대비 ≥ 3.0 |
| `SPRITE_OVERLAP` | 인파 인물 박스 쌍별 겹침·인원 | ≤ 12명, 겹침 ≤ 0.12 |
| `NUMBER_CONTEXT` | 숫자 장치의 단위/`sub`/카운터 | 맨숫자 0 |

`LAYER_MIN`은 렌더 산출물(`layer_counts_15s.json`)을 `layer_counts_meta.json`의 story+엔진 코드 해시가 지금과 같을 때만 쓴다.

## 7. 작성 규칙 (게이트가 직접 재는 것들)

1. **비트당 카메라 키 1~4개**, 키 간격 ≥ 0.6 s, 이동은 "정지 → 0.6~0.9 s 버스트" 문법.
   긴 홀드는 2.4 s마다 서브버스트로 나뉜다(`cam_policy`로 조정).
2. **캡션은 6단어 이하**, 비트 시작과 함께(≤0.1 s). 침묵 0.9 s 초과 금지.
3. **판 전환은 예산 안에서**: `ref_stats.hard_cuts`(원본 실측) ≤ 기본 2회.
4. **채색은 근거가 있을 때만**: 주체 지역 / 그 비트에서 말한 이름 / 오버레이 타깃 / 앞 비트 승계(a<0) / `why`.
5. **워드마크·디스플레이는 0.88 W를 넘지 않는다**(자동 클램프). 의도적으로 화면을 넘기려 해도 잘리지 않는다.
6. **모든 오버레이는 `b`를 준다.** 없으면 에피소드 끝까지 남는다.
7. **인서트 사진은 `assets/` 안의 파일**이어야 한다(라이선스가 기록된 자산만).

## Battlefield devices (Inchon 1950, 2026-11-17)

- `pulse` — strike rings at `geo` (or `pos`): `n` rings, `period` s per ring, outer radius `r` (share of W), `col`.
  Use it instead of an explosion sprite: the hit is marked where it lands.
- `gauge` — tide / level gauge at `pos`: `rise: [from, to]` over `dur` s, `max`, `unit`, height `h` (share of H),
  `marks: [[23, "LANDING CRAFT"], [29, "LST"]]` light up when the level passes them.
- `route.head: true` — arrowhead on the drawn tip (fronts advancing, counter-strokes, seesaw arrows).
- `crowd.icon` — a crowd repeats a prop (`warship` fleet, `landing_craft` wave, `armed_figure` troops) at `fig_h`,
  optional `rows`, instead of the drawn figure. Red figures get a light rim so they cut out of a red fill.
- `plate.fills[].region` may be an inline ring list (`[[[lon, lat], ...]]`) with a `name` for the layer log.
- beat `tts` — pronunciation respelling with the same words as `say` (`Seoul` -> `Soul`); captions/alignment keep `say`.
- Alignment: Whisper digits the script spells out (`230` vs `two hundred and thirty`) are expanded before matching,
  and when the long-form pass matches < 90 % of words, takes are transcribed one by one and the better alignment wins.

## Stagecraft (`v2core/stagecraft.py`)

Opt-in. Stories that omit these fields render as before. Each one has a QC gate
(`TRANSFER_EASE`, `COUNT_EASE`, `MEDALLION_RING`, `COMPARE_SLIDE`, `RIDE_ALONG`,
`SEA_BERTH`, `PROP_PERSIST`, `ROUTE_STATIONS`, `STAGE_EXIT`).

| Field | Where | What it does |
|---|---|---|
| `plate.fills[].transfer` | `{dur, dir}` `dir` = east/west/north/south/radial | The new `col` sweeps on over `ease` seconds. `from` is the colour already there (a territory changing hands). |
| `plate.fills[].ease` | seconds | Smootherstep fade in and out, instead of the 0.18 s linear ramp. |
| `number.count` | `{from, to, dur, fmt}` | Digits climb. `fmt`: `money`, `cents`, `year`, `compact`, `tenth`, `group`. The last frame shows `text`. |
| `medallion` | `src`, `name`, `size` (share of W), optional `crop` [x,y,w,h] | Circular portrait, white ring, shadow, name pill. `src` is under `assets/`. |
| `compare` | `src`, `onto`, `col`, `slide`, `detach`, `fit`, `area` | Lifts `src` (region, `Africa`, or inline rings) and slides it onto `onto`. Default keeps screen scale. `area` divides out Mercator stretch (`cos lat`) so the shape shows its true size. `fit` (share of frame height) is a symbolic cutout. |
| `prop.ride` | `{pts, dur, delay}` | The prop travels the polyline. `enter`: `pop` (default), `rise`, or `hold`. |
| `prop.sea` | true | A maritime prop is stepped off land (`berth`) before it is drawn. |
| `prop.pid` | string | The same id across abutting windows does not re-pop (`enter` becomes `hold`). `STAGE_EXIT` requires `b`. |
| `route.flow` | true | Chevrons march along the revealed stroke. |
| `route.stations` | `[{geo, label}]` | Discs light when the draw head reaches them. `caps: true` adds the two endpoints. |
| `route.reveal` | seconds | Draw-on time. Stations follow this head. |
| `route.look` | `"bolt"` | A branching lightning stroke with a glow and a draw-on. HERO_LINE does not measure it. |
| `cam` ease `cruise` | | One smootherstep across the whole gap. A long jump widens, pans, then settles. |
| `card` | `face` | `insert` (full-frame illustrated cutaway; `scene` is `field`, `camp` or `snow`), `board` (easel map), `title` (`text`/`sub`), `sold` (placard), `compass`. |
| `number.bleed` / `display.bleed` | true | The glyph is drawn at the authored size even when it is wider than the frame. SAFE_MARGIN skips it. |
| `plate.state` `photo` | | The satellite plate with contrast only. No land tint, so a close-up keeps its photo. |

Silent clock, when `ggt.py narrate` cannot run: `stagecraft.silent_timeline(story)` writes `out/master_timeline.json` from the clauses (no TTS). Then `ggt.py render <ep> --start --end --join`.

New schema codes: `E_OV_COMPARE`, `E_OV_RIDE`, `E_OV_COUNT`. A medallion with no `src` reuses `E_OV_SRC`.
## Border devices (Märket / Cyprus, 2026-11-17)

These live in `v2core/border.py`. They are generic: a story passes points and colours.

| kind | required | optional | what it does |
|---|---|---|---|
| `border` | `pts` (≥2 lon/lat) | `reveal` (s), `w`, `col`, `dash` ([on, off] px, or fractions of W if < 4), `flow`, `stations` [[lon,lat]], `ends` | The line **draws on** with smootherstep. Stations light only once the pen reaches them. `flow` runs a bright packet along the drawn part (a pipeline, not a static mesh). |
| `split` | `region`, `line` (≥2) | `a_col`, `b_col`, `alpha`, `ease`, `reveal`, `hatch` (`"a"` or `"b"`), `hatch_col`, `flip`, `line_col`, `line_w` | Cuts one region (NE name or inline rings) into two fills. Left of an eastward line is north (`a_col`). The dividing line draws on. |
| `rider` | `pts`, `icon` | `travel` (s), `lag`, `reveal`, `h`, `water`, `pid` | A 3D prop rides the polyline (factory `flow._ship_on`). It never runs ahead of a drawing line. `water: true` walks the anchor off the land mask. |
| `beacon` | `geo` or `pos` | `h`, `col`, `band`, `sweep`, `pid` | A drawn lighthouse (tower, lamp, sweeping beam). There is no lighthouse in `props3d`; this is geometry, like `pulse`, not a flat emoji. |

Also on existing kinds:

- `plate.fills[]` `ease` (default **0.48 s**, smootherstep in and out — a 0.18 s linear ramp read as a pop), `flag` (ISO code, clipped flag fill from `assets/flags3d`), `hatch` + `hatch_col`.
- `number.tally` (seconds): the figure counts up. Every number also scale-settles from its birth.
- `pid` on a prop, beacon, rider or number: windows of the same id that meet within 0.15 s are one life. The entrance plays once; a beat cut does not re-pop the object.
- `route.rider`: `{icon, h, travel, water}` — the same rider, on a route.
- `cam_range: "authored"` keeps hd down to **0.008°** (a few hundred metres). The old floor was 0.4°.
- `prop.water: true`: the anchor is moved to the nearest water pixel so a hull does not clip the coast.

Also, still generic:

- `magnifier` — a glass (`geo`, `r`, `zoom`) that redraws the plate tighter inside the lens, plus a handle.
- `thumb` — a drawn dimensional thumbs-up (`geo`, `h`). Not a flat emoji.
- `emblem` — `mark: "crescent"` seated at `region`'s interior (`region_heart`), so the crescent sits inside the country.
- `label.aim: "coast"` with `region` — the label keeps its authored geo and the leader hits the facing coast (`coast_aim`), not the sea and not the polygon's middle.
- `number` with `region` — `seat_number` keeps the glyph inside the polygon and above the caption band.
- `data/hi_rings.json` — a higher-res ring (Cyprus, geoBoundaries) that `region_rings` prefers over the Natural Earth 10m cache.
- Plate `grade: "photo"` — a close satellite plate is not recolored as sea. `market_z15` is the 300 m skerry.

QC names are `FILL_SMOOTH`, `PID_HOLD`, `DASH_RUNS`, `LEADER_COAST`, `SPLIT_SHARE`, `EMBLEM_IN`, `NUMBER_SEAT`, plus `BORDER_DRAW`, `SPLIT_SIDES`, `RIDER_TRACK`, `WATER_CLEAR`. They are not `FILL_EASE` or `PROP_PERSIST`; those names belong to the unmerged staging and stagecraft modules.

Silent timings, when Supertonic is not on the machine:

```bash
python3 -m v2core.silent_tl episodes/v2/<slug>
python3 ggt.py render <slug> --start 0 --end 90 --join
```

`silent_tl` writes `out/master_timeline.json` from the clauses at 176 wpm. It is not a voice.

`border.gates` does not register `OCCLUSION`. That name belongs to `qc_stage`.
## Staging (path riders, fronts, eased fills) — 2026-11-17

Generic, in `v2core/staging.py`. The story compiler (`autodirect.pass_stage`, on unless
`"autodirect": {"stage": false}`) fills in the defaults. `wipe: 0` opts out of the fill ease.

| field | where | meaning |
|---|---|---|
| `prop.track` | `{pts, dur, ease, loop, sea}` | the prop rides `pts` over `dur` seconds from its `a`. `ease` is `out` (default) or `linear`. `loop` patrols. Heading picks the baked yaw (0/45/90). |
| `prop.enter` | `pop` \| `ride` \| `hold` | first entrance pops; a rider settles once; `hold` is already on screen (no second pop). |
| `prop.pid` | str | the same id continued within 0.5 s is forced to `enter: hold`. |
| `prop.sea` | bool | lon/lat is nudged onto water before draw (also `track.sea`). |
| `prop.lock` | bool | do not nudge this prop off nearby type. |
| `route.style` | `front` \| `flow` | `front` = perpendicular ticks; `flow` = chevrons that keep moving. |
| `route.flow` / `route.front` | bool | same as style, so a route can be both a front and a flow. |
| `route.reveal` | seconds | the stroke draws on. The compiler sets 1.15 s when style/flow/stations are set and reveal is missing. |
| `route.stations` | `[{geo, name}]` | discs light in arc order as the pen passes. |
| `route.ends` | bool | discs on the first and last drawn vertex. |
| `route.head` | bool | arrowhead on the tip (already). |
| `route.fine` | bool | a march or supply trace. Skips the 22 px hero minimum and uses the authored width (floor 4 px). |
| `inset.frame` | `"full"` | the picture replaces the map for its window (a cutaway), instead of sitting in the hex mount. |
| `game_ui` | overlay | a strategy-game frame: `resources`, `log`, `notes`, `tabs`. Panels are narrow (`GAME_UI_SIDE` 0.145), pinned to the edges, and semi-transparent (`GAME_UI_ALPHA` 118). The map is the hero. |
| `framing.json` | episode file | land bounding box of the reference at each matched map beat. `FRAMING_MATCH` (`qc_v2.gate_framing`) fails when our camera's land box overlaps that box under 0.45. |
| lakes | `data/lakes_major.json` | major Natural Earth lakes count as water in `snap_to_sea`, even though admin-0 paints them as land. |
| station names | auto | `pass_stage` turns `route.stations[].name` into `label` overlays so the text planner places them. |
| `plate.fills[].wipe` | seconds | directional ease-out. Compiler writes 0.55 when the key is absent. |
| `plate.fills[].wipe_angle` | degrees | wipe direction, default 210. |
| `number.count` | `[from, to]` | the glyph eases. Compiler sets it for a bare magnitude. A 4-digit year is left alone. |
| `number.dur` | seconds | count duration, default 0.75. |

Painter's order (`staging.paint_order`): routes and measures, then crowds, then type and props. A line cannot cover a word. A prop whose box overlaps type is nudged (`separate_box`) unless `lock` is set.

QC gates (fixture + this story), all in `qc_v2.py`:

| gate | function | fails when |
|---|---|---|
| `PATH_RIDE` | `gate_path_ride` | `ride_pose` does not move, or a story track is static |
| `FILL_EASE` | `gate_fill_ease` | the wipe curve pops, or a fill's `wipe` is missing or under 0.35 s (except 0) |
| `COUNT_EASE` | `gate_count_ease` | `count_value` jumps, or a year is parsed as a counter |
| `SEA_CLEAR` | `gate_sea_clear` | `snap_to_sea` leaves a point on land |
| `PROP_PERSIST` | `gate_prop_persist` | `enter: hold` still scales, or a continued `pid` is not `hold` |
| `FRONT_FLOW` | `gate_front_flow` | stations light out of order, or a styled route has no `reveal` |
| `STAGE_LAYER` | `gate_stage_layer` | a route paints over type, or a prop box stays on a label |

Schema: `E_OV_TRACK` (track pts), `E_OV_ENTER` (enter not pop/hold/ride).

Map props stay 3D bakes (`assets/props3d`). `flag_card` resolves `assets/flags3d/<CC>.png` when `assets/flags/` has no file. `england` is drawn (St George's cross) when no bake exists.

## Stage (v2core/stage.py, 2026-11-17 Hormuz)
## Stage (v2core/stage.py)

The story says what. `stage.compile_stage_pre` / `compile_stage_post` decide how, before QC. Remakes use this module only.

- `route.id` continues the same line in a later beat. `route.flow` marches comets. `route.reveal` is the draw-on time. `route.style: "barber"` is a white ribbon under coloured dashes.
- `pipeline`: `pts`, `build`, `stations`, `ends`, `measure`, `flow`. Infrastructure is built, never a sticker.
- `prop.id` is identity across beats. `prop.along` or `prop.path` rides a line. `prop.span`, `prop.travel`, `prop.exit` (`pop` / `fade` / `sail`), `prop.why`.
- At most 3 map props. Ships are walked onto water. Paint order is `comp.Z_ORDER`.

### Marks (`v2core/marks.py`)

Drawn devices, not a second stage.

- `fills[].hatch` and `rim`. `fills[].photo` samples a named satellite plate inside the polygon.
- `timer`, `pin`, `ban`, `ring`, `flag_ring`, `ballot` (`hand` is the lit 3D hand bake), `card` (`look: plane` is the lit top-down airliner with NONSTOP on the fuselage; `look: cabin` is the lit cabin bake).
- `prop` icon `sail` is `assets/props3d/sail_ship.png`, a lit 3D bake.
- `plate.proj: "globe"` with `disk`, `span` (above 92 is equidistant), `shift` and `roll`. `plate.xs` widens longitude and `plate.ys` (0.6–1.4) squeezes latitude. `plate.blur` softens an opening. `plate.clouds` and `plate.warm` lay clouds and a warm sun over a plate. `plate.tint` flattens land and sea for a silhouette. `plate.ice` keeps near-white ice white and paints the frame south of the world plate as the Antarctic cap.
- `FRAME_MATCH` treats near-white ice as land. A blue channel a few points above red is still ice, not sea. Red pins, the dashed route, yellow type, the green 19H and isolated white marks are masked out of both frames before the score.
- `story.framing` feeds `FRAMING_MATCH`. `FRAME_MATCH` rescales each pair to 64×114 and requires land/sea IoU ≥ `frame_iou` (0.7) on every pair marked `map`, and records the edge-map correlation. `ggt.py frame-solve` searches lon, lat and zoom so the Mercator basemap matches one reference frame.


### Region figures
`stage.pass_region_seat` (from `compile_stage_post`) seats a lone prop that stands inside one filled region on that region's pole of inaccessibility, and caps its width at a third of the region on screen. Labels and the caption then move off that mask. `qc_stage.gate_occlusion` rasterises the same masks and fails when text shares cells with a graphic for >= 0.5 s. There is one occlusion gate, in `qc_stage.py`.

### Gates

`qc_stage.py`: OCCLUSION, PROP_REASON, PROP_CAP, STATIC_ON_ROUTE, INFRA_BUILD, EMPTY_FRAME, VO_MATCH, SEA_MASK, TRAVEL_HEADING.

`stage_qc.py` adds only the checks qc_stage does not cover: HATCH_FILL, BAN_MARK, TIMER_CHIP, FLAG_RING, BALLOT, CALIPER, GLOBE, INSERTS, FRAMING_MATCH, FRAME_MATCH.
### Props
- `prop.id`: identity across beats, so there is no re-pop after a cut.
- `prop.along`: a route id the prop rides. `prop.path` gives an explicit lon/lat path instead. Error `E_OV_PATH`.
- `prop.span`: `[f0, f1]`, the part of the path covered over the prop's life.
- `prop.travel`: `[t0, t1]`, beat-relative. Default: the prop's whole life.
- `prop.reverse`: ride the path backwards.
- `prop.span_fixed`: keep the authored span. Without it, the framing pass may slide or trim the span and shrink the hull, to stay out of the caption band, in frame, on water and apart from other travellers.
- `prop.why`: the beat reason. Without it, the icon's noun must appear in the beat's words (gate `PROP_REASON`).
- `prop.static`: never auto-attached to a line.
- `prop.land_ok`: a ship that is meant to be on a beach or mud flat. `landing_craft` is always exempt from the sea push.
- `prop.land_only`: nudges keep the prop on land.
- `prop.exit`: `pop` (default, 0.22 s).
- Auto-attach: a ship or vehicle within 120 px of a visible line rides it, but only when its `why` or its beat says it moves.
- `PROP_MAX = 3` props are on screen at once. The oldest authored static prop ends when a newcomer arrives.
- Compiler-added props with no clean spot are culled.
- `galleon` is maritime, so a period hull takes the same sea push and heading rig as a tanker.

### Numbers
- `number.count_from`: counts up or down from this value.
- `number.count_dur`: count length in seconds. Default 0.8.
- `number.count`: `[from, to]` still counts through `linework.count_text` when `count_from` is absent.
- A changed figure without a count fails `VO_MATCH`.

### Layout
- Z-order:
  - danger 0
  - route/pipeline 1
  - measure 2
  - split 3
  - pulse 3
  - crowd/eyes 4
  - prop 5
  - blast 6
  - gauge 7
  - media/flags 8
  - pathtext/label/capital 9
  - number/display 10
  - chip/quote/wordmark 11
  - loupe 12
  - world_card 13
  - flash 20
- Obstacles: lines, the caption band, and screen-placed gauges, chips, numbers and insets all count as obstacles.
- Capitals and nudged props ride their own dot at a screen offset.

### Gates
`v2core/qc_stage.py` runs these gates. They are listed in qc_v2.json. There is one `OCCLUSION` gate, this one.
- `OCCLUSION`
- `PROP_REASON`
- `PROP_CAP`
- `STATIC_ON_ROUTE`
- `INFRA_BUILD` (includes the redraw check)
- `EMPTY_FRAME`
- `VO_MATCH`
- `SEA_MASK`
- `TRAVEL_HEADING`

Only `PROP_REASON`, `INFRA_BUILD` and `VO_MATCH` also run in produce pre-QC.

### Craft devices (not a second stage)

These sit on top of stage. They do not ride paths, seat hulls, or solve occlusion.

`pathtext` sets `text` along `pts`. The tangent is smoothed and clamped (`PATH_TURN`: upright, steps ≤ 40°). `PATH_TYPE` checks that a bend is followed.
`loupe` looks at `geo` through a tighter plate (`zoom`, `r`, `hd`, `pos`). `line` is drawn inside the glass with a dark bed and a white core (`LOUPE_GLASS`).
`split` covers `side` from `seam` with camera `right` (`TWIN_SCREEN`).
`world_card` is the tilted opener: a plate crop on a paper card, `tilt` degrees, at `pos` (`WORLD_CARD`).
`archive` is the insert card (`INSERT_CARD`).
`linework.transplant_rings` lays one coast onto another pair of control points (`TRANSPLANT`).
`framing` is `{ref, ours, min_iou}` relative to the episode. `LAND_FRAME` compares land bounding boxes.
`fills[].ease` selects the cubic ramp (`FILL_RAMP`).



## Cutout & straighten (`v2core/cutout_straighten.py`, 2026-11-20)

고정 카메라 포맷 전용 장치. 앞 컷이 지도 위에 **그려 둔 선**을 떼어내 접시 위에서 일자로 펴서
길이를 비교한다. 설계·게이트·실측은 `v2core/CUTOUT_STRAIGHTEN.md`.

| 필드 | 위치 | 의미 |
|---|---|---|
| `cam_lock` | 최상위 | `true`면 `render_v2.frame`이 occlusion 리프레임을 끈다(컷 안 카메라 이동 0) |
| `beat.cutout` | beat | 보드 하나. 없으면 그 컷은 평소대로 그려진다 |
| `cutout.x0` | 0–1 또는 px | 모든 리본의 왼쪽 기준점(보드의 0). 행만 다르고 x는 같다 |
| `cutout.px_per_km` | px/km | 보드 축척. 모든 리본이 이 값을 쓴다(비교가 성립하는 이유) |
| `cutout.dim` | `[t0, t1, alpha]` | 떼어낸 뒤 지도를 덮는 어두운 베일(로컬 초) |
| `cutout.diff` | `[짧은이름, 긴이름]` | 골드 차이 구간을 그릴 두 리본 |
| `cutout.gap_label` | 문자열 | 차이 수치(`107 km`). `CUTOUT_BOARD`가 두 km의 차와 대조한다 |
| `cutout.ribbons[]` | | `measure: [beat_id, text]`, `km`, `name`, `row`, `cam`, `from_map`, `fly_from_px`, `fly`, `pull`, `lift`, `label_t` |

게이트: **`CUTOUT_BOARD`**(리본 ≥2, 길이 = km×px_per_km ±2 px, 좌단 x 동일, 축척 하나,
그려진 금색 구간을 되읽어 차이와 대조, gap_label 값), **`CUTOUT_LABEL`**(보드 글자를 프레임 텍스트·캡션과
겹침 감사에 합류). 단위 테스트: `v2core/tests/test_cutout_straighten.py`.

고정 카메라 렌더: `python3 render_v2.py pipe <t0> <t1> <out.mp4> [audio] [qc.json]`.
