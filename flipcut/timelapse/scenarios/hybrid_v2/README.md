# hybrid_v2 — 지도 + 실사 컷인 한 파일 구동 (`flipcut-hybrid/2.0`)

2026-11-23 구축. 55~58초 · 7~8컷 하이브리드 쇼츠 3편(성경·과거 전쟁·현대)의 **스키마·빌더·검증기·파일럿 JSON**이다.
MP4 렌더와 GitHub 푸시는 하지 않았다(브리프 지시). 기존 `historical_war/`·`modern_geo/` 12편 큐와
`biblical/`(다른 작업 소유)는 건드리지 않았고, 그 폴더의 검증기(`validate_all_scenarios.py`)도 그대로 통과한다.

```
scenarios/hybrid_v2/
  schema.json                    flipcut-hybrid/2.0 — 필드·타입·enum·필수항목 (map / vignette 분기)
  hybrid_core.py                 은행 로더 · ref 해석 · 카메라 창 · 출처 댓글 (scenario_core 재사용)
  build_hybrid_v2.py             3편 데이터 + 빌더 (핀/유닛 좌표·창·era를 은행에서 채움)
  validate_hybrid.py             검증기 (스키마 + 은행 재대조) — RESULT: PASS
  selftest_hybrid.py             검증기 음성 테스트 — 일부러 깨뜨린 17가지가 모두 잡히는지
  preview_vignettes.py           컷인 8장 정지 합성 (배경+스프라이트+story_fx 실제 호출)
  hybrid_timeline.py             3편 타임라인 시트
  hybrid_report.json             마지막 검증 결과
  selftest_report.json           음성 테스트 결과
  bible_01_hezekiah_sennacherib.json
  past_01_hannibal_cannae.json
  modern_01_hormuz_tsmc_chokepoint.json
```

## 3편 요약 (검증 통과 수치)

| # | 파일 | 재생목록 | 컷 | 길이 | map / vignette | 핀 | 유닛 | story_fx | 팩트 | 근거 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `bible_01_hezekiah_sennacherib` | biblical | 8 | 55.1 s | 5 / 3 | 8 | 9 | 4 | 2 | 2 Kgs 18–19 · Taylor Prism |
| 2 | `past_01_hannibal_cannae` | historical_war | 8 | 57.5 s | 5 / 3 | 7 | 9 | 2 | 5 | 폴리비오스 · 리비우스 |
| 3 | `modern_01_hormuz_tsmc_chokepoint` | modern_geo | 8 | 55.5 s | 6 / 2 | 11 | 12 | 4 | 7 | EIA · IEA · SIA/BCG · TrendForce |

합계 24컷(16 map / 8 vignette) · 26핀 · 30유닛 배치 · 9 story_fx 층(밤 컷 2개는 배경이 이미 밤이라 비움) ·
26 fact_refs · 2 data_refs.
가장 긴 자막 32자(제한 55). 모든 편이 55~58 s 안.

## 스키마 한눈에

```jsonc
{
  "schema": "flipcut-hybrid/2.0",
  "episode_id": "bible_01_hezekiah_sennacherib",
  "playlist": "biblical", "channel": "@globeflipx",
  "hook_question_en": "Why does the Assyrian record never say the city fell?",
  "audio": { "bed": "bib_temple_sub_60", "sfx_palette": ["sfx_temple_chime", "..."] },
  "fact_episodes": ["five_empires"],
  "cuts": [
    { "n": 1, "scene": "map", "seconds": 6.2, "narration_est_s": 4.8, "tail_s": 0.6,
      "pins": [{ "ref": "place:nineveh", "coords": [43.1528, 36.3594], "role": "origin" }],
      "units": [{ "asset_id": "unit_assyria_docu", "anchor_ref": "place:nineveh", "h": 0.8 }],
      "camera_mode": { "window": { "lon0": 34.2, "lon1": 44.1, "top_lat": 39.1, "bottom_lat": 30.9,
                                   "aspect": "9:16" }, "motion": "push_in" } },
    { "n": 3, "scene": "vignette", "backdrop": "bg_ancient_city_wall",
      "stage": { "y": 1290, "scale": 1.0 },
      "units": [{ "asset_id": "unit_assyria_docu", "x": 320, "foot_y": 1268, "h": 0.20, "depth": "near" }],
      "fx": [{ "fx": "fx_siege_pulse_breach", "from": 0.05, "to": 0.92,
               "params": { "x": 560, "y": 860, "radius": 210, "breach_at": 0.58 } }] }
  ]
}
```

- **map 컷**: 핀은 `ref`만 적고 좌표는 빌더가 은행에서 채운다. 카메라 창은 `scenario_core.window_for`가
  핀에서 계산하고(9:16 · 웹 메르카토르), 검증기가 **다시 계산해 0.002° 안에서 대조**한다.
- **vignette 컷**: `backdrops_manifest.json`의 무대(`stage.y` = 그 배경의 stage_y 그대로) 위에
  `assets_docu` 스프라이트를 1080×1920 그리드 `x` · `foot_y` · `h`(화면 높이 비율)로 얹고,
  `story_fx.py`의 그래픽 층을 `from`→`to`(0~1) 진행으로 건다.
- **여운**: 모든 컷 `tail_s` 0.5~0.7 s. `seconds = 0.35(리드인) + narration_est_s + tail_s`,
  `narration_est_s = 단어수 / 2.5`(기존 12편 큐에서 잰 다큐 영어 낭독 속도 2.5~3.0 w/s의 아래쪽).
  여운 칸에는 `sfx_breath_hold`를 -24 dB로 까는 것을 기본으로 적었다.
- **스키마가 실제로 검사된다**: `validate_hybrid.py`는 `schema.json`을 읽어 타입·필수항목·enum·패턴·
  min/max·`allOf`·`oneOf`·`not`·`$ref`를 스스로 해석한다(외부 패키지 없음). map 컷에 `backdrop`이 붙으면
  `oneOf`가 0개 분기로 떨어져 FAIL한다.

## 빌드 · 검증 · 시트

```bash
cd work/timelapse
python3 scenarios/hybrid_v2/build_hybrid_v2.py          # 3편 JSON 생성
python3 scenarios/hybrid_v2/validate_hybrid.py --json   # RESULT: PASS 여야 한다
python3 scenarios/hybrid_v2/selftest_hybrid.py          # 17/17 defects caught 여야 한다
python3 scenarios/hybrid_v2/preview_vignettes.py        # 컷인 8장 → out_hybrid_v2/
python3 scenarios/hybrid_v2/hybrid_timeline.py          # 타임라인 시트
```

빌더는 은행을 읽어 JSON을 쓰고, 검증기는 **은행을 처음부터 다시 읽어** 대조한다(핀 좌표·창·유닛 era·
배경 stage·fx 이름/파라미터·오디오 id·팩트 id·숫자 출처).

## 검증기가 보는 것

| | 내용 |
|---|---|
| A | 파일 3개 고정 이름, `episode_id`·`order`·`playlist` 일치 |
| B | 훅 질문이 `?`로 끝나고 **마지막 질문 절이 `loop_bridge_en`에 그대로 돌아오는지**, era_span, 길이 합계 55–58 |
| C | 유튜브 제목 ≤100자, 해시태그, 고정 댓글 URL이 **그 재생목록 팩트 뱅크 출처인지**, attribution |
| D | 컷 번호, 자막 ≤55자, `tail_s` 0.5–0.7, `seconds = 0.35 + est + tail`, `narration_est_s = 단어수/2.5` |
| E | 핀 ref 해석·좌표 일치·**재계산 창 안 포함**·창 비율 9:16·motion 어휘 |
| F | map 유닛: 에셋 실존, era·category가 매니페스트와 같음, 앵커 좌표 일치 |
| G | vignette: 배경 실존, `stage.y` = 매니페스트 값, 유닛이 무대선에 발이 닿는지, **1080 캔버스 밖으로 나가는지**, 스프라이트끼리 30% 넘게 겹치는지, depth 순서(near>mid>far) |
| H | `story_fx.py`에 있는 `fx_*`만, `from<to`, 함수별 필수/허용 파라미터만 |
| I | bed가 그 재생목록 오디오 뱅크에 있는지, sfx 팔레트 id·파일 실존 |
| J | fact id 실존, `data_refs` 값이 은행 값과 같은지, **나레이션·자막의 모든 숫자가 참조 팩트/데이터 또는 `number_basis_ko`로 설명되는지** |
| K | map ≥5컷, vignette ≥2컷, 컷인 비중 15~45%, 컷인 3연속 금지 |
| L | 편 간 훅·유튜브 제목 중복 금지 |

음성 테스트(`selftest_hybrid.py`)는 핀 좌표 흔들기, 자막 60자, tail 0.9 s, 없는 에셋/팩트/배경,
stage.y 불일치, 근거 없는 숫자(999), 없는 fx 이름, data_ref 값 바꾸기, 다른 재생목록 bed,
fx 구간 역전, fx 필수 파라미터 누락, seconds 조작, map을 vignette로 선언, 자막 안전대 침범,
depth 순서 깨기 — **18가지 전부 잡혔다**. 복원 후 다시 PASS.

## 컷인 정지 시트

`preview_vignettes.py`는 배경 PNG 위에 스프라이트를 JSON 좌표대로 붙이고 **`story_fx`를 실제로 호출**해
컷인 8장을 만든다(모션 아님, 합성 확인용).

- 시트: `out_hybrid_v2/vignette_sheet.png` → `downloads/flipcut_hybrid_vignette_sheet.png`
- 개별 1080×1920: `out_hybrid_v2/vignette_<episode>_<n>.png`
- 타임라인: `out_hybrid_v2/hybrid_timeline.png` → `downloads/flipcut_hybrid_timeline.png`

합성하면서 고친 것: 성전 컷의 바닥 두루마리 프롭이 211 px로 커서 '거대한 종이'로 보여 제거했고,
칸나이 들판 컷의 `fx_fire_smoke`가 실사 배경 위에서 클립아트처럼 보여 `fx_day_night_dawn`(서쪽 광원)으로
바꿨다. 밤 배경 2컷은 배경 자체가 이미 밤이라 `fx_day_night_dawn`을 **더 걸지 않았다**(걸면 평균 휘도 14로
떨어져 폰에서 검은 화면이 된다).

## 남은 것 / 다음 단계

- **렌더러 연결**: 이 스키마를 읽는 렌더러는 아직 없다. 다음 작업에서 필요한 것은 ① `cut.scene` 분기,
  ② vignette에서 `fx` 진행률 `t = clamp((local - from) / (to - from))`, ③ 모든 컷 끝 `tail_s` 동안 마지막
  프레임 유지(모션 정지, 오디오만 여운), ④ map 컷은 기존 지도 렌더 경로 재사용.
- **밤 컷 휘도**: `bg_night_encampment` 두 컷의 정지 프레임 평균 휘도 22/255(p90 42). 배경 자체가 어두워
  그레이딩으로 더 내리지 않았다. 폰 실기기 확인이 필요하면 이 두 컷만 +8% 리프트를 렌더 단계에서 준다.
- **호르무즈 폭 단위**: 자막·나레이션은 EIA `21 miles = 33.8 km`, 팩트 뱅크 `hz.width`는 IEA `21해리 = 39 km`.
  한 컷에 두 단위를 섞지 않았고 컷 note에 차이를 적었다. 봉쇄 시나리오 결과 수치는 쓰지 않았다.
- **연도 표기**: 92%(2019 SIA/BCG)와 70.2%(2Q25 TrendForce)는 해가 다르므로 자막에 연도를 붙이지 않고
  컷 note에만 남겼다. 렌더 시 하단 출처 라인에 연도를 넣는 편이 안전하다.
- MP4 렌더·GitHub 푸시 없음. `story_fx.py` · `assets_docu/manifest.json` · `scenarios/unit_fill.py`는
  읽기만 했다(수정 0).
