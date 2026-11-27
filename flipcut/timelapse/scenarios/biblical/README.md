# 성경 재생목록 시나리오 큐 — 12편

2026-11-23 · 브리프 `handoffs/📋-성경-재생목록-시나리오-json-12편-구축`
범위: **에피소드 시나리오 JSON 12편 + 검증 스크립트 + 인덱스**. MP4 렌더 없음 · GitHub 푸시 없음.

앞으로 성경 재생목록은 이 폴더에서 JSON 하나를 골라 렌더에 넘기면 된다. 각 컷의 유닛·지명·경로·영토·팩트·구절이
전부 실존 자산(`assets_docu` 60종 · `geo_bank/bible` 지명 175 · 경로 6 · `data/bible` 영토 11 · `fact_bank` 팩트 42 ·
`audio_bank` 배드 4·효과음 6)에 묶여 있고, 없는 ID는 검증 스크립트가 거부한다.

## 1. 산출물

| 경로 | 내용 |
|---|---|
| `scenarios/biblical/01…12_*.json` | 에피소드 12편. **정본은 JSON** (스키마 `flipcut-scenario/1.0`) |
| `scenarios/biblical/index.json` | 12편 요약 인덱스 (컷 수·경로·영토·플레이트·팩트 수). 검증할 때마다 자동 재생성 |
| `scenarios/biblical/validate_scenarios.py` | 12편 전수 검증 → `PASS 12/12`. `--self-test`로 게이트 자체를 시험 |
| `scenarios/biblical/scenario_view.py` | 시나리오 → 렌더용 숫자(카메라·핀·폴리라인·유닛 좌표·자막 토큰·오디오 경로) 변환 |
| `scenarios/biblical/fit_windows.py` | 컷별 카메라 창을 핀·플레이트·해상도에서 다시 계산 (편집 후 재실행) |
| `scenarios/biblical/verify_scripture.py` | 인용 구절 111개를 bible-api.com(KJV)으로 실조회 → `_scripture_cache.json` |
| `scenarios/biblical/build_06_v31.py` | 06편을 `bible3_civ.CUTS`에서 다시 생성 (v3.1 바인딩 재현용) |
| `scenarios/biblical/_validation_report.json` | 마지막 검증 결과 (검사별 오류 수·경고·편별 요약) |

## 2. 12편

| # | 파일 | 제목 | 시대 | 컷 | 팩트근거 | 배드 | 플레이트 |
|---|---|---|---|---|---|---|---|
| 1 | `01_patriarchs_canaan` | 족장들 — 가나안으로 들어간 길 | 2091–1800 BC | 7 | 2/7 | desert_wind | S2·S1 |
| 2 | `02_exodus_wilderness` | 출애굽 — 이집트에서 나오다 | 1446–1208 BC | 7 | 6/7 | march_dust | S2 |
| 3 | `03_conquest_jericho` | 정복 — 여리고와 그 땅 | 1400–1200 BC | 7 | 1/7 | march_dust | S1 |
| 4 | `04_david_united_kingdom` | 통일왕국 — 사울·다윗·솔로몬 | 1030–930 BC | 7 | 7/7 | lyre_dorian | S1 |
| 5 | `05_divided_kingdom_fall` | 분단왕국 — 사마리아와 유다의 몰락 | 930–586 BC | 8 | 6/8 | march_dust | S1·S2 |
| 6 | `06_five_empires_v3_1` | 성경 속 5대 제국 (v3.1 규격) | 722 BC–AD 70 | 8 | 7/8 | temple_sub | S2 고정 |
| 7 | `07_exile_return_ezra_nehemiah` | 귀환 — 에스라와 느헤미야 | 539–445 BC | 6 | 4/6 | desert_wind | S2·S1 |
| 8 | `08_jesus_galilee_ministry` | 갈릴리 — 예수의 공생애 | AD 27–33 | 7 | 5/7 | lyre_dorian | S1 |
| 9 | `09_paul_1st_2nd_journeys` | 1·2차 전도여행 — 안디옥에서 고린도 | AD 47–52 | 7 | 6/7 | lyre_dorian | MED |
| 10 | `10_paul_3rd_to_rome` | 마지막 항해 — 에베소에서 로마 | AD 52–61 | 8 | 8/8 | desert_wind | MED + WEST |
| 11 | `11_ad70_fall_of_jerusalem` | AD 70 — 성전이 무너지다 | AD 66–70 | 6 | 5/6 | temple_sub | S1·S2 + WEST |
| 12 | `12_revelation_seven_churches` | 일곱 교회 — 아시아로 간 편지 | AD 69–95 | 7 | 7/7 | temple_sub | MED |

`WEST` = 서지중해 플레이트 `bible_west_z8` (7.1절). 85컷 전체에서 **64컷(75%)이 fact_bank 근거를 들고 있고, 나머지는 실조회한 성경 구절**을 근거로 쓴다.

합계: **12편 · 85컷 · 유닛 25종 · 지명 103개 · 경로 6개 전부 · 영토 9종 · 팩트 42건 전부 · 구절 111개**.

## 3. 스키마

### 에피소드
| 키 | 값 | 비고 |
|---|---|---|
| `schema` | `flipcut-scenario/1.0` | 고정 |
| `episode_id` / `order` | 파일명과 동일 / 1–12 | 불일치하면 검증 실패 |
| `playlist` / `channel` | `biblical` / `@globeflipx` | |
| `title_en` / `title_ko` / `logline_ko` | 제목·한 줄 소개 | 헤더와 설명란 |
| `era_span` | `start_year`·`end_year`·`label_en`·`label_ko`·`status`·`basis_ko` | **연대 근거를 `basis_ko`에 반드시 남긴다** |
| `audio_bed` / `sfx_palette` | `audio_bank`의 biblical 배드 1 + 효과음 N | 실존 id만 |
| `preset` | `playlist_presets.json#playlists.biblical`의 `rail_preset`·`stage`·`plate`·`grading` | 편별 기본값 |
| `fact_episodes` | 이 편이 쓰는 fact_bank 에피소드 id | `fact_refs`의 소속 검사에 쓰인다 |
| `territories` / `routes` | 이 편 전체에서 쓰는 Cliopatria 영토 키 / 경로 id | |
| `cuts` | 6–8개 | 아래 |

### 컷
| 키 | 값 | 렌더러 대응 |
|---|---|---|
| `n` | 1부터 연속 | 컷 순서 |
| `title` / `title_ko` | 화면 상단 제목 | `header()` Cinzel |
| `year_label` / `year_num` / `year_status` | `722 BC` / −722 / `attested` `consensus` `debated` `reconstructed` `primary_text` | 연도 표기·연대 레일. `year_label_alt`·`year_note_ko`가 있으면 두 값을 나란히 |
| `narration_1line` / `_ko` | 영어 8–14단어 / 한국어 | TTS (en-US, 프리셋 규격) |
| `subtitle_1line` / `_ko` | 영어 ≤55자 / 한국어 ≤60자, 1줄 | `y=1540` 자막대 |
| `empire_or_route` | `kind`(`territory`·`route`·`place_chain`·`none`) · `places[]` · `route_id` · `territory_keys[]` · `label_en/ko` | 영토 워시·경로 화살표 |
| `pins[]` | `place_key`·`label_en`·`role`(`origin`·`arrival`·`battle`·`capital`·`church`·`marker`)·`candidate` | 링 핀 + 라벨. **`candidate:true` = 점선 핀** |
| `units[]` | `asset_id` + (`place_key`+`offset[dlon,dlat]` 또는 `lon/lat`) + `h` | 다큐 스프라이트. `h=1.0`이 인물 138px(1080 기준) |
| `camera_mode` | `plate`·`stage`·`window{lon0,lon1,top_lat}`·`motion`(`hold`·`push_in`·`pan_*`…)·`note_ko` | `bible_empires.Cam(lon0, lon1, top_lat)`와 동일 인자 |
| `fact_refs[]` | `fact_bank/biblical_facts.json` 팩트 id | 하단 출처 크레딧 |
| `scripture_refs[]` | `_scripture_cache.json`에 실조회된 구절 | |

좌표는 **JSON에 직접 쓰지 않는다.** 핀은 `place_key`, 유닛은 `place_key`+오프셋으로만 두고, 좌표는 렌더 시점에
`geo_bank/bible/places.json`에서 읽는다. 그래야 지명 DB가 바뀌어도 시나리오가 어긋나지 않는다.
(`06`편만 v3.1 재현을 위해 `cuts[].units[].lon/lat`을 원본 값 그대로 보존한다.)

## 4. 쓰는 법

```bash
cd work/timelapse/scenarios/biblical

# 1) 한 편을 렌더용 숫자로 풀어 보기 (사람용 요약 / JSON)
python3 scenario_view.py 02
python3 scenario_view.py 02 --json          # 카메라·핀·폴리라인·유닛 좌표·자막 토큰·오디오 경로
python3 scenario_view.py --all --json > all_view.json

# 2) 전수 검증 (index.json 재생성 포함)
python3 validate_scenarios.py
python3 validate_scenarios.py --self-test   # 검증기가 실제로 오류를 잡는지 6가지 주입 시험

# 3) 컷을 고친 뒤 카메라 창을 다시 계산
python3 fit_windows.py && python3 validate_scenarios.py

# 4) 새 구절을 추가했다면 구절 실조회부터
python3 verify_scripture.py                 # 없는 것만 조회 (2.2초 간격)
```

`scenario_view.py` 출력의 `cam`이 그대로 `bible3_civ.scene()`에 넘길 카메라 값이고,
`pins[].dashed`가 점선 핀 여부, `sub_tokens`가 v3.1 자막 토큰(단어별 강조)이다.

## 5. 검증 — PASS 12/12

```
$ python3 validate_scenarios.py
episodes 12 · cuts 85 · units 54 · places 175 · routes 6 · territories 11 · facts 42 · verses 111

episode                          cuts    fact  vers route  ①unit   ②geo  ③copy  ④fact layout
01_patriarchs_canaan                7     2/7    12     0     ok     ok     ok     ok     ok
...
12_revelation_seven_churches        7     7/7     7     1     ok     ok     ok     ok     ok

PASS: 12/12 episodes · 0 errors · 2 warnings
checks: ①units 0err · ②geo 0err · ③copy 0err · ④facts 0err · layout 0err · v3.1 0err
```

| 검사 | 내용 |
|---|---|
| ① units | 모든 `asset_id`가 `assets_docu/manifest.json`(60종)에 있고 **PNG가 디스크에 있는지** |
| ② geo | 모든 핀이 `geo_bank/bible/places.json`(175키), 경로가 `routes.json`(6), 영토가 `data/bible/index.json`(11)에 실존 |
| ③ copy | 자막 한국어 ≤60자 · 영어 ≤55자, 줄바꿈 없음, 나레이션 7–16단어(프리셋 권장 8–14는 경고) |
| ④ facts | 모든 `fact_ref`가 `biblical_facts.json`에 실존하고 소속 에피소드가 선언됐는지, 모든 `scripture_ref`가 실조회 캐시에 있는지, 컷마다 근거가 1개 이상인지 |
| layout | 핀이 카메라 창 안·플레이트 안에 있는지, 창이 플레이트 **네이티브 해상도**(1080px/플레이트 px·deg)보다 좁지 않은지, 신뢰도 500 미만 지명이 `candidate`로 표시됐는지, 연도가 역행하지 않는지 |
| v3.1 | `06`편의 `cuts[].v31`이 `bible3_civ.py::CUTS`와 **tag·name·year·terr·units·cities·sub·region·sea 전부** 일치하는지 (ast로 원본을 읽어 대조) |

`--self-test`는 ①유닛 ②지명 ③자막길이 ④팩트 layout 핀 v3.1 바인딩에 각각 오류를 하나씩 주입해 6/6을 잡아낸다.
통과하지 못하는 검증기는 통과를 보증하지 못하므로, 이 시험을 게이트에 같이 둔다.

남은 경고 2건은 의도된 것이다: `01`(2/7)·`03`(1/7)은 fact_bank에 해당 시대 팩트가 적어 성경 구절로만 세운 컷이 많다(7.2절).

## 6. 연동 규칙 (어기면 검증이 막는다)

1. **존재하는 ID만.** 유닛 60종·지명 175·경로 6·영토 11·팩트 42·배드 4·효과음 6 밖의 값은 쓰지 않는다.
2. **자막은 1줄.** 한국어 60자·영어 55자. 쇼츠 UI가 하단을 덮으므로 문장을 늘리지 말고 숫자·지명으로 끊는다.
3. **신뢰도 500 미만 지명은 후보 핀.** OpenBible 식별 신뢰도가 낮은 곳(비하히로롯 64, 시내산 463 등)은
   `candidate:true`로만 찍는다. 확정 핀으로 그리면 시청자에게 오류를 심는다. 브리프·팩트뱅크의 `caution_ko`와 같은 규칙이다.
4. **카메라 창은 플레이트 해상도보다 넓게.** z8 플레이트는 1080px 기준 5.93°, z7은 11.86°가 최소다.
   그보다 좁히면 래스터가 업스케일돼 흐려진다(검증기가 오류로 잡는다).
5. **연대는 하나로 못박지 않는다.** `year_status`가 `debated`/`reconstructed`면 `year_note_ko`에 다른 값을 적고,
   `era_span.basis_ko`에 계산 근거를 남긴다. 팩트뱅크의 `caution_ko`(예: 586년은 사료 공백)를 화면 문장에 반영했다.

## 7. 남은 한계와 다음 단계

### 7.1 서지중해 플레이트 — 해결됨 (2026-11-23, `bible_west_z8`)

`10_paul_3rd_to_rome` 6·7·8번 컷(멜리데·수라쿠사·로마)과 `11_ad70_fall_of_jerusalem` 6번 컷(로마 개선문)은
기존 4개 플레이트 중 가장 서쪽(`bible_med_z8` 서단 19.8E)보다 서쪽에 있다. 이 4컷이 걸려 있던
`plate_status: "missing"` + `plate_spec`은 이제 **0건**이다.

```bash
# ① 플레이트 베이크 — prep_bible.PLATES에 등록됨(재현 가능). NASA GIBS PD.
python3 -c "import prep_bible as P; P.bake('bible_west_z8', 8, (6.0, 27.0, 27.0, 46.5))"
# ② 벡터 클립 상자 — bible_empires.land()/countries()의 reg = box(5.0, -2.0, 58.0, 50.0)
#    (18.0 → 5.0. 기존 S1/S2/MED 카메라는 모두 19.8E 동쪽이라 화면 결과는 픽셀 단위로 동일 — 마스크 diff 0)
```

②를 빼면 플레이트는 나오지만 이탈리아가 바다로 판정돼(land mask가 18E에서 잘림) 물색으로 칠해진다.

| 항목 | 값 |
|---|---|
| 플레이트 | `data/bible_west_z8.jpg` + `.json` — 3823×4476 px, 182.0 px/deg, bbox 6–27E / 27–46.5N |
| 검증기 | `validate_scenarios.py`의 `PLATES_META` 목록에 `bible_west_z8` 추가 → layout이 **실제 플레이트 bbox**로 창·핀을 검사 |
| 4컷 창 | top_lat 최대 46.335 ≤ 46.5 · 창 하단 최소 27.043 ≥ 27.0 · 창 폭 최소 5.932° ≥ 5.93°(z8 네이티브) |
| 육지 판정 | 로마·시칠리아·몰타·사르데냐·코르시카 = land, 기존 S1/S2 마스크 diff 0 px |
| 정지 프리뷰 | `scenarios/biblical/render_still.py` → `out_bible/west_preview/{10_06,10_07,10_08,11_06}.png` · 시트 `downloads/flipcut_bible_west_4cuts_sheet.png` |

`render_still.py`는 시나리오 컷을 v3.1 `CUTS` 모양으로 옮겨 `bible3_civ.scene()`으로 그린다(플레이트 그레이드·영토 워시·경로 화살표·다큐 유닛·시티 배너·헤더·연대 레일·자막이 모두 실제 렌더 경로).

```bash
cd work/timelapse/scenarios/biblical
python3 render_still.py 10:6,7,8 11:6 --sheet /workspace/downloads/flipcut_bible_west_4cuts_sheet.png
```

프리뷰 QC에서 드러나 함께 고친 것: `10`-7 갈리(보디올)와 `10`-8·`11`-6 로마 군단 유닛 오프셋이
바다(header 안개)를 가리키고 있어 각각 `[0.38,-0.23]`·`[0.68,0.06]`으로 육지에 올렸고(이전 `[-0.4,0.35]`·`[-0.45,-0.35]`),
배너 `dx/below`는 렌더 어댑터에서 경로·유닛과 겹치지 않게 잡았다. 최종 4컷 요소 교차 0·프레임 이탈 0·자막 안전대 침범 0.

### 7.2 fact_bank 공백기 — 족장·정복·귀환·AD 70

팩트뱅크 6개 에피소드(출애굽·통일왕국·5제국·예수·바울·계시록)에는 족장기·정복기·귀환기·AD 70 전용 팩트가 없다.
그래서 `01`은 2/7, `03`은 1/7만 팩트로 세우고 나머지는 실조회한 성경 구절로 채웠다. 이 상태도 렌더는 되지만
"성경 밖 근거"가 얇다. 다음 팩트를 추가하면 12편이 모두 70% 이상 팩트 근거를 갖는다(제안 id):

- `pa.ur_harran` 우르~하란 이주(청동기 중기 교역로), `pa.chronology` 족장 연대 논쟁(전통 2091 vs 수정 연대)
- `cj.jericho_layers` 여리고 파괴층(Kenyon 1550 vs 1400 논쟁), `cj.merneptah_land` 정복 후 정착 범위
- `er.cyrus_decree` 칙령 연대(538/537), `er.nehemiah_52` 성벽 52일, `er.yehud_seal` 예후드 인장·속주 규모
- `j7.josephus` 요세푸스 『유대전쟁』 아브월 10일, `j7.titus_arch` 개선문 약탈품, `j7.masada` 마사다 함락(73/74)

### 7.3 기타

- **S2 동쪽 끝**: 바빌론(44.4E)·수산(48.3E)은 S2 최동단 49.65E에 붙어 프레임이 서쪽으로 밀린다(`07` 1·4·6컷).
  `bible_east_z8`(lon 38–52)를 뽑으면 해결된다.
- **자막 토큰 강조**는 `06`(v3.1 원본)만 단어별 강조값을 갖는다. 나머지는 `subtitle_1line`을 단어로 쪼개 균일 강조로 넘긴다 —
  필요하면 `subtitle_tokens`를 편별로 저작하면 된다.
- **12지파 폴리곤**은 쓰지 않았다. `tribes.json`의 hull은 성읍 볼록껍질이라 실제 분깃보다 작고, 영토 면적으로 표기하면 안 된다.
- **연대 레일**은 `playlist_presets.json`의 8개 프리셋 id만 지정했다(컷별 눈금은 렌더러가 계산).
- 인용·지명 출처 표기는 각 JSON `attribution`에 고정: OpenBible(CC BY 4.0) · Cliopatria v0.21(CC BY 4.0) · Natural Earth(PD) · AI voice.
