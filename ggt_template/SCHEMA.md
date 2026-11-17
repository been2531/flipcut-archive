# SCHEMA.md — `story_v2.json` 작성 규격 (Grok 봇 → v2core CLI)

이 문서는 **작성자(봇)와 검사기(`v2core/schema.py`) 사이의 계약**입니다. 봇은 주제만 받아
아래 형식의 `story_v2.json` 한 개를 쓰고, 그 뒤는 파이썬이 0토큰으로 검증·QC·렌더합니다.

```
봇: story_v2.json 작성
 → python3 ggt.py validate <ep>      # 형식 오류(코드) 반환, 통과해야 다음
 → python3 ggt.py narrate <ep>       # Supertonic M1 비트별 합성 + Whisper 정렬 → out/master_timeline.json
 → python3 ggt.py mix <ep>           # 보이스 + 이벤트 SFX, -14 LUFS
 → python3 ggt.py qc <ep>            # 24개 실측 게이트 (story 컴파일러 autodirect 적용 후)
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
* `state`: `sat` · `night` · `pastel` · `flash` · `inverse` · `blueprint` · `sepia` · `dark`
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

## 6. QC 게이트 24종 (모두 실측, `qc_v2.py`)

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

## Staged linework (Chile / Dingo Fence, 2026-11-17)

A fence, pipeline, railway or sea lane is drawn, not dropped as one mesh. These
fields are optional. Routes that omit them render exactly as before. The
behaviours are the v2 port of factory `modules/flow.py` (`_ship_on`, chevrons,
sequential light-up) and `anim.py` `ICON_MOTION` (the prop acts out the path).

### route

| field | format | meaning |
|---|---|---|
| `reveal` | seconds | draw-on. The head eases across the polyline. `0` draws it complete |
| `flow` | bool | white chevrons march along the revealed stroke |
| `stations` | `[{geo, label, fs}]` | a dot and a label that light only once the head reaches that point |
| `ends` | `[{geo, label}]` or `true` | caps. The start cap shows as soon as the line begins; the end cap shows when the head arrives. `true` is compiled into the first and last vertex (`autodirect` rule `linework`) |
| `rider` | `{icon, h, cruise, sea}` | a `props3d` vehicle on the drawn head, then looping the finished path (`cruise` is laps per second, default 0.12). `sea: false` keeps a land vehicle (a truck on a fence) from being walked onto water |

Station and endpoint labels step off the stroke and off any type already on the frame (`LINE_CLEAR`).

### prop

| field | format | meaning |
|---|---|---|
| `persist` | str | shared id. The pop plays at the first window only; a later beat holds full size |
| `stage` | `enter` / `hold` / `exit` | `hold` skips the pop. `exit` scales and fades over the last 0.4 s |
| `sea` | bool | `true` forces a water seat. Hulls (`container_ship`, `cruise_ship`, `tanker`, `warship`, `carrier`, `submarine`, `dinghy`) are seated in water unless `sea` is `false` |

### fill and number

| field | format | meaning |
|---|---|---|
| `fills[].ease` | seconds | cubic ramp of the fill alpha. Omit it and the old 0.18 s linear fade is used |
| `number.count` | `[from, to]` | the glyph runs from `from` to `to` over `dur` seconds (default 1.2). `text` stays the final reading so layout and `NUMBER_CONTEXT` see the full string |
| `number.count_ease` | `"linear"` | omit it for a cubic ease-out. `linear` stays in step with a line that is still drawing |
| `number.unit` / `fmt` | str | appended unit, Python format for the live value |

`"autodirect": {"ease": true}` writes `ease: 0.62` onto fills that omitted it, and a `dur` onto counted numbers. It is off unless a story asks, so older episodes keep the 0.18 s fade.

### QC gates (`v2core/linework.py`, called from `qc_v2.main`)

| gate | function | fails when |
|---|---|---|
Gate names are kept off the sibling branches (`PATH_RIDE`, `PROP_PERSIST`, `FILL_EASE`, `SEA_CLEAR`).

| `HEAD_RIDER` | `gate_head_rider` | `draw_route` does not paint a rider on the head, or the rider has not advanced |
| `BUILT_LINE` | `gate_built_line` | stations do not light in order, an end cap shows early, or flow ticks are missing |
| `BORN_ONCE` | `gate_born_once` | a persisted prop replays its pop, or an `exit` does not shrink |
| `FILL_RAMP` | `gate_fill_ramp` | the cubic ramp is gone, or `frame_plate` no longer calls `fill_alpha` |
| `NUMBER_EASE` | `gate_number_ease` | the count jumps, or `draw_overlays` no longer calls `count_text` |
| `HULL_OFFSHORE` | `gate_hull_offshore` | an inland hull is left on land, or an ocean point is moved |
| `LINE_CLEAR` | `gate_line_clear` | a line label is left on top of a box that already owns that spot |
| `TRANSPLANT` | `gate_transplant` | `transplant_rings` misses either control point |
| `PATH_TYPE` | `craft.gate_path_type` | letters set along a bent path stay on one horizontal line |
| `PATH_TURN` | `craft.gate_path_turn` | glyphs flip at a turn-back, or a step exceeds 40° |
| `LOUPE_GLASS` | `craft.gate_loupe_glass` | the loupe does not record a zoom, or the line inside the glass is a hairline |
| `WORLD_CARD` | `craft.gate_world_card` | the opener card is missing or its edge is not tilted |
| `OCCLUSION` | `occlusion.gate_occlusion` | the unsolved fence frame is already clean, or the solved frame still overlaps |
| `LAND_FRAME` | `qc_v2.gate_land_frame` | land-bbox IoU of a matched ref/ours pair is under `min_iou` |
| `TWIN_SCREEN` | `craft.gate_twin_screen` | a split does not cover one side with a second camera |
| `INSERT_CARD` | `craft.gate_insert_card` | an archive card loses its light frame |

`pathtext` sets `text` along `pts`, one glyph per step. The tangent is smoothed and clamped so a turn-back cannot flip a glyph (rotation stays inside ±80° and steps at most 40°).
`loupe` looks at `geo` through a tighter plate (`zoom`, `r` as a fraction of width, `hd` the unmagnified field, `pos` where the glass sits). `line` is a polyline drawn inside the glass, dark bed plus a white core at least 11 px.
`world_card` is the tilted opener: a plate crop (`lon`, `lat`, `hd`, default a wide world) on a paper card, rotated by `tilt` degrees, at `pos`. `w` is the card width as a fraction of the frame.
`occlusion.Board` is armed for every frame. Station and end labels, and any label that lands on a stroke, a prop or the caption band, are offset and get a leader. `OCCLUSION` fails unless the unsolved fence frame overlaps and the solved one does not.
`framing` on a story is a list of `{ref, ours, min_iou}`. Paths are relative to the episode. `LAND_FRAME` compares the land bounding boxes.
`split` covers `side` (`right` by default) from `seam` with camera `right: {lon, lat, hd}`. `measure` is two lon/lat points in that camera and `measure_text` its label.
`archive` is the insert card: a tilted picture with a light frame (`src` under `assets/`).

`linework.transplant_rings(rings, src_a, dst_a, src_b, dst_b)` returns a new ring
list that can go straight into `fills[].region`. `src_a` lands on `dst_a` and
`src_b` on `dst_b`. Simplify the coast before calling it.

Each gate renders through the production function (or checks that function's call), so deleting the hook fails the gate on every episode.
