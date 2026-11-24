# scenarios — 시나리오 큐 (성경 · 과거 전쟁 · 현재 지정학)

에피소드 1편 = JSON 1개. 렌더러가 읽는 **대기열**이고, 이 폴더 자체는 영상을 만들지 않는다.
성경 12편은 `biblical/`(다른 작업 소유), 이 문서가 다루는 것은 `historical_war/` 6편과
`modern_geo/` 6편이다. 지도+실사 컷인을 섞는 새 규격(`flipcut-hybrid/2.0`) 3편은
`hybrid_v2/`에 따로 있다(별도 검증기 `hybrid_v2/validate_hybrid.py`).

```
scenarios/
  historical_war/01_punic_hannibal_alps.json          … 06_korean_war_incheon.json
  modern_geo/01_red_sea_suez_crisis.json              … 06_malacca_strait_chokepoint.json
  scenario_core.py                 은행 로더 · ref 해석 · 카메라 창 계산 · 메타데이터 생성
  build_war_geo_scenarios.py       과거 전쟁 6편 데이터 + 공통 빌더
  modern_episodes.py               현재 지정학 6편 데이터
  unit_fill.py                     유닛이 비어 있던 컷의 스프라이트 배치표 + '스프라이트 없음' 사유
  validate_all_scenarios.py        12편 전수 검증 (PASS/FAIL)
  validation_report.json           마지막 검증 결과
```

## 다시 만들고 검증하기

```bash
cd work/timelapse
python3 geo_bank/build_places.py            # 지명 좌표표(없을 때만; 네트워크 사용)
python3 scenarios/build_war_geo_scenarios.py # JSON 12편 생성
python3 scenarios/validate_all_scenarios.py  # 전수 검사 — RESULT: PASS 여야 한다
```

`build_*`는 은행을 읽어 JSON을 쓰고, `validate_*`는 **은행을 다시 읽어** 대조한다.
빌더가 통과해도 검증기는 따로 돈다(핀이 창 밖으로 나가는지, 좌표가 표류했는지 등).

## 에피소드

| # | 파일 | 제목 | 컷 | 길이 |
|---|---|---|---|---|
| 1 | `historical_war/01_punic_hannibal_alps.json` | 한니발 — 알프스 24일, 칸나이 하루 | 9 | 48.0s |
| 2 | `historical_war/02_napoleon_austerlitz_waterloo.json` | 아우스테를리츠에서 워털루까지 — 10년 | 8 | 43.0s |
| 3 | `historical_war/03_ww1_western_front_gallipoli.json` | 베르됭·솜·갈리폴리 — 세 가지로 세는 법 | 8 | 42.5s |
| 4 | `historical_war/04_ww2_stalingrad_normandy.json` | 스탈린그라드에서 노르망디까지 — 두 개의 셈 | 7 | 37.5s |
| 5 | `historical_war/05_ww2_pacific_midway.json` | 미드웨이 — 5분, 항모 4척 | 8 | 41.5s |
| 6 | `historical_war/06_korean_war_incheon.json` | 낙동강에서 인천까지 — 13일 | 8 | 43.0s |
| 1 | `modern_geo/01_red_sea_suez_crisis.json` | 수에즈, 1년에 배의 절반을 잃다 | 8 | 42.0s |
| 2 | `modern_geo/02_strait_of_hormuz_chokepoint.json` | 호르무즈 — 21마일, 세계 원유의 5분의 1 | 7 | 38.0s |
| 3 | `modern_geo/03_taiwan_strait_chips_chain.json` | 대만 — 126km의 물길, 92%의 칩 | 8 | 42.5s |
| 4 | `modern_geo/04_ukraine_drone_missile_warfare.json` | 우크라이나 — 땅 0.8%, 드론 4배 | 8 | 42.5s |
| 5 | `modern_geo/05_black_sea_grain_corridor.json` | 흑해 — 하나의 출구, 2억 톤 | 7 | 37.0s |
| 6 | `modern_geo/06_malacca_strait_chokepoint.json` | 말라카 — 2.7km, 하루 2,250만 배럴 | 7 | 37.0s |

합계 93컷 · 151핀 · 유닛 배치 95 · 팩트 참조 89 · 데이터 참조 9. 모든 편이 재생목록 규격
30~75초 안에 들어간다. 스프라이트가 없는 1컷(호르무즈 가정 컷)은 에피소드 JSON의
`unitless_cuts`에 사유가 적혀 있고, 검증기는 사유 없이 비어 있는 컷을 오류로 잡는다.

## 필드

에피소드 머리: `schema` · `episode_id` · `order` · `playlist` · `channel` · `title_en/ko` ·
`logline_ko` · **`hook_question_en`** · **`loop_bridge_en`** · `era_span` · `duration_target_s` ·
`audio_bed` · `sfx_palette` · `preset` · `rail` · `fact_episodes` · **`metadata`** · `cuts` ·
`qc_notes_ko` · `unreferenced_cuts` · `attribution`.

`metadata`는 팩트 뱅크에서 자동 생성된다: `youtube_title`(≤100자) · `hashtags` · `playlist` ·
`pinned_sources_comment`(쓰인 팩트의 출처 URL 전부 + 연대 범위 + 라이선스 표기).

컷 하나:

| 필드 | 내용 |
|---|---|
| `n` | 1부터. 연대순으로 자동 정렬·재번호된다(`sort_cuts` 끄면 작성 순서 유지) |
| `year_label` / `year_num` / `year_status` | 화면 연대, 레일용 숫자, 사료 상태 |
| `narration_1line` / `_ko` | TTS 한 줄 |
| `subtitle_1line` / `_ko` | 화면 자막. **영문 55자 이하**(현재 최장 36자) |
| `zoom` | `wide` 또는 `close` — 카메라 창 계산의 기준 |
| `pins[]` | `ref` · `coords` · `label_en` · `role`(origin/arrival/target/marker) · `label_side` |
| `units[]` | `asset_id` · `anchor_ref` · `coords` · `offset` · `h` · `era` · `category` |
| `camera_mode` | `base` · `zoom_level` · `window`(lon0·lon1·top_lat·bottom_lat) · `motion` · `note_ko` |
| `geo_refs` | `places` · `chokepoints` · `hotspots` · `ports` · `shipping_routes` · `cliopatria` |
| `fact_refs[]` | 팩트 뱅크 id (`pw.alps`, `w1.somme_day1`, `ua.grain`, …) |
| `data_refs[]` | 은행 수치 직접 인용 — `{ref, field, value}`. `width_km` 또는 `eia_flows.<연도>` |
| `year_rail` | `land`(레일에 연도 표시) 또는 `off`(회상 컷 — 레일 연대 비단조 허용) |

### ref 표기 (핀·유닛 앵커)

핀은 좌표를 직접 적지 않고 **ref**로 은행을 가리킨다. 빌더가 좌표를 풀어 넣고, 검증기가
다시 풀어 대조한다.

```
place:cannae                  geo_bank/historical_war/places.json
place:odesa                   geo_bank/modern_geo/places.json
chokepoint:hormuz             geo_bank/modern_geo/chokepoints.json (15)
hotspot:ukraine_front         geo_bank/modern_geo/hotspots.json (12)
port:gulf_to_suez/jeddah      shipping_routes.json의 항로 위 항만
```

### 카메라 창

핀 좌표에서 자동 계산한다. 9:16 · 웹 메르카토르, `close`는 최소 3.4°, `wide`는 최소 13° 폭,
핀이 프레임의 1/1.28 안에 들어오도록 확장한다. 적도 기준 경도 폭 × 1.7778 = 위도(메르카토르)
높이. 검증기가 비율(9:16 ±0.02)과 핀 포함 여부를 다시 계산한다.

## 검증기가 보는 것 (12편 전수)

A 파일 6+6, 파일명 고정, order 1~6 · B 훅 질문·루프 브리지·era_span·preset 키
C 유튜브 제목 100자·해시태그·고정 댓글의 URL이 팩트 뱅크 출처인지 · D 컷 번호·자막 55자·
zoom·초 합계 30~75초 · E 에셋 60종 실존·유닛 좌표 일치 · F 핀 실존·좌표 일치·창 안 포함·
창 비율 9:16 · G Cliopatria 정치체가 해당 연도를 덮는지·스냅샷 연도 실존 · H 요충지·감시상자·
항만이 해당 항로에 있는지 · I 팩트 id 실존, `data_refs` 값이 은행 값과 같은지, **나레이션의
모든 숫자가 참조한 팩트/데이터에 있는지**(또는 컷 note에 계산 근거가 있는지) · J 훅의 질문
구절이 루프 브리지에 다시 나오는지.

검증기 자체는 음성 테스트를 거쳤다: 핀 좌표를 틀리게 바꾸면 `coords != bank`, 자막을 60자로
늘리면 `> 55`, 없는 에셋 id를 넣으면 `not in manifest`, 없는 팩트 id를 넣으면 `not in fact bank`,
카메라 창을 흐트러뜨리면 `aspect 0.209 != 9:16`, 나레이션 숫자를 바꾸면 `numbers not covered`로
각각 FAIL 하는 것을 확인하고 원복했다.

마지막 실행: **PASS** — 12편 93컷, 오류 0, 경고 0. 숫자 121개 중 119개가 팩트·데이터 참조로
직접 확인되고, 나머지 2개(나폴레옹 8컷의 15,000/46,000)는 병력 범위의 중앙값 차이 계산값으로
컷 note에 근거를 적어 두었다.

## 에셋 공백 (2026-11-23 갱신)

에셋 뱅크 80종 기준. 2026-11-23에 `unit_carthage_docu`·
`unit_ww2_infantry_docu`·`unit_landing_craft_docu`·`unit_ww2_carrier_docu`·
`unit_oil_tanker_docu`·`unit_lng_carrier_docu` 6종을 생성해 아래 컷들이 채워졌고,
화물이 원유인데 컨테이너선을 쓰던 컷은 원유 탱커로 바로잡았다.

| 채워진 것 | 이전 처리 | 지금 |
|---|---|---|
| 카르타고 병종·전투 코끼리 | 알프스 컷 유닛 없음 | 알프스·칸나이·자마에 로마 군단과 함께 배치 |
| 2차대전 보병 | 스탈린그라드 91,000 포로 컷 유닛 없음 | 포로 컷에 3인 대열 |
| 1944 상륙정(히긴스 보트) | 오마하 유닛 없음(현대 LCAC는 시대 불일치) | 오마하 D-Day + 인천 상륙(1950년에도 같은 선형) |
| 2차대전 항모 | 미드웨이 컷을 전함으로 대체 | 미드웨이 2컷에 1942년형 직선 갑판 항모 |
| 원유 탱커(VLCC) | 배럴 컷에 컨테이너선 | 홍해·호르무즈·말라카 원유 컷을 탱커로 교체 |
| 모스형 LNG선 | 홍해·호르무즈 LNG 컷 유닛 없음 | 두 컷에 LNG선 |
| 반도체 팹·EUV 장비 | 대만 3개 데이터 컷(92% / 70.2% / 74%) | `unit_euv_lithography_docu`+`unit_semiconductor_fab_docu`를 신주 앵커로 배치 |

남은 빈 컷 1개와 사유:

| 없는 것 | 영향 | 처리 |
|---|---|---|
| 무기 배치 이미지 금지 | 호르무즈 '닫히면' 컷 | 유닛 없음(가정을 사실처럼 만들지 않으려고) |

의도적으로 쓰지 않은 것: 1915년 갈리폴리 상륙은 함정 보트·트롤어선으로 했으므로 1944년
히긴스 보트를 얹지 않았다(시대가 다른 배는 연출이 거짓이 된다). 진주만·레이테·도쿄만은
표적·조인 함정이 전함이라 전함 스프라이트를 그대로 둔다.

`unit_fill.py`의 `GAPS`가 남은 1컷의 사유를 담고 있다. 새 에셋이 들어오면 FILL에 한 줄 추가하고
GAPS에서 지우면 된다. 대만 반도체 3컷은 2026-11-23에 이 방식으로 FILL로 넘어왔다.

## 데이터 공백

- `modern_geo` 팩트 뱅크에는 4개 에피소드만 있다(수에즈·호르무즈·대만·우크라이나).
  흑해 곡물 회랑은 우크라이나 에피소드의 `ua.grain`을, 말라카는 **팩트 뱅크 없이**
  `geo_bank/modern_geo/chokepoints.json`의 EIA 시계열·공표 폭을 `data_refs`로 직접 인용했다.
  검증기가 그 값을 은행에서 다시 읽어 대조하므로 수치는 추적 가능하지만, 별도 팩트 에피소드가
  생기면 그쪽을 우선 참조하도록 바꾸는 게 맞다.
- 호르무즈 폭: EIA는 `21 miles`(33.8km), IEA는 `21해리`(39km). 자막은 공통 표기인
  `21 MILES`로 두고 나레이션에서 두 환산을 병기했다(2번 컷 note 참조).

## 손대지 않은 것

- MP4 렌더·GitHub 푸시 없음(브리프 지시).
- `scenarios/biblical/`은 다른 작업 소유라 읽지도 쓰지도 않았다.
- `fact_bank/*.json`은 수정하지 않았다(다른 작업이 같은 날 만들고 있다).
