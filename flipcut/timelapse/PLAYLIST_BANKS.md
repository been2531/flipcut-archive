# 3대 재생목록 기반 자원 — 지리DB · 오디오 뱅크 · 프리셋

2026-11-23 · 브리프 `handoffs/🗂️-3대-재생목록-지리db-오디오-프리셋-구축`
범위: 유닛 에셋 **외**에 무인 자동화가 필요로 하는 것 — 시대별 지리/국경/지명 DB, 시대별 오디오·효과음 뱅크, 그리고 3개 재생목록 프리셋(연대 레일·지도 베이스플레이트·그레이딩·국경/오버레이·유닛·오디오 매핑).
**MP4 렌더 없음. 시트 제작 없음. GitHub 푸시 없음.**

---

## 0. 한 줄 요약

| 자원 | 상태 | 위치 | 핵심 수치 |
|---|---|---|---|
| 성경 지리 | 완료 | `geo_bank/bible/` | 지명 176 · 경로 6 · 지파 14 · 전체 고대지명 1,335 |
| 과거 전쟁 국경 | 완료(라이선스 분리) | `geo_bank/historical_war/` | Cliopatria 13,412 정체 + 연도 스냅샷 11 · CShapes 710행/252국(비영리) |
| 현재 지정학 | 완료 | `geo_bank/modern_geo/` | 요충지 15 · 항로 8 · 감시 상자 12 |
| 오디오 뱅크 | 완료 | `audio_bank/` | 배드 12(−23.0 LUFS) · 효과음 18(−6 dBFS peak) · 전부 자체 합성 CC0 |
| 프리셋 | 완료 | `playlist_presets.json` | 3개 재생목록 × (레일·플레이트·그레이딩·오버레이·유닛·오디오) |
| QC | **PASS** | `geo_bank/verify.py` → `bank_report.json` | 0 errors, 0 warnings |

---

## 1. 기존 자산 대조 (중복 수집 금지 — 브리프 지시)

새로 받기 전에 `work/timelapse/data/`와 `flipcut-archive/ggt_template/`를 전수 확인했다.

| 이미 있던 것 | 실체 | 이번에 한 일 |
|---|---|---|
| `data/cliopatria/cliopatria_polities_only_v021.geojson` (172.9 MB) | Cliopatria v0.21, 13,797행, −3400~2024, **CC BY 4.0** | 재다운로드 없이 **인덱스 + 연도 스냅샷 11개**로 가공 |
| `data/cshapes/` (18.8 MB shp) + `cshapes.zip` | CShapes 2.0, 710행, 252국, 1886~2019, **CC BY-NC-SA 4.0** | 재다운로드 없이 인덱스 + 스냅샷, **비영리 플래그** |
| `data/world_*.geojson` 30개 | historical-basemaps 키 연도(−1500~1994), **GPL-3.0** | 30개 연도 인덱스(연도·피처 수·이름) |
| `data/bible/*.geojson` 11개 | Cliopatria에서 뽑은 제국 폴리곤 | 그대로 사용, 프리셋에 목록 고정 |
| `data/ne_rivers/`, `data/ohm/` | Natural Earth 하천(PD), OHM 폴란드 관계(CC0) | 인덱스에 출처만 기록(신규 수집 없음) |
| `modules/bgm.py` | 자체 합성 CC0 배드 2종(8 s 루프) | 중복 회피 — 새 12종은 템포·조성·악기 조합을 다르게 잡음 |
| `modules/narrate._sfx_bank` | whoosh/thud 등 절차적 SFX | 중복 회피 — 새 18종은 다른 합성 레시피 |
| `work/timelapse/anim*/audio/*.wav` | 편별 보이스+믹스 산출물(뱅크 아님) | 뱅크로 쓰지 않음 |
| OpenBible 성경 지명 | **없었음** | 신규 확보(CC BY 4.0) — 아래 2절 |

추가로 받은 것: **Natural Earth 10m admin-0 국경** `data/ne_admin0/ne_10m_admin_0_countries.zip` (4.9 MB, Public domain). 현대 국경 레이어와 해협 폭 측정 검증에 쓴다. 기존 `flipcut-archive`는 `/tmp/ne/...` 경로에 의존해 이미 사라진 상태였다.

---

## 2. 성경 지리 DB — `geo_bank/bible/`

**출처**: OpenBible.info Bible Geocoding Data (GitHub `openbibleinfo/Bible-Geocoding-Data`, 데이터 `ancient.jsonl` 1,342 / `modern.jsonl` 1,596 / `geometry.jsonl` 588). 라이선스 **CC BY 4.0**, 상업 사용 가능. 출처 표기: `Bible geocoding data: OpenBible.info (CC BY 4.0)`.

| 파일 | 내용 |
|---|---|
| `places.json` | 핵심 지명 **176**개. 각 항목: key, 영문/한글명, 카테고리, `coords [lon,lat]`, `confidence`, 현대 지명·id, verses 수, 첫 구절, **대안 식별 5개**, `label_point` + `label_points`(강: p25/p45/p70), 지역은 `rough_boundary` 링 |
| `routes.json` | **6개 경로**: `exodus`(13역), `paul_1`(15), `paul_2`(14), `paul_3`(13), `paul_rome`(10), `rev7`(7). 각 역에 **성경 구절 ref**·한글명·신뢰도·bounds |
| `tribes.json` | **14개**(12지파 + 므낫세 동/서 분리 + 레위 성읍). 주요 성읍 좌표 + 볼록껍질 + 면적 + 경고문 |
| `all_places.json` | 고대 지명 **1,335**개 전체 해석(좌표·신뢰도·현대 id·지역 링) |
| `raw/` | 원본 jsonl + license.txt + readme.md (재현용) |

**경로 구성 방식**: 측량된 도로·항로가 아니라, OpenBible이 식별한 지명들을 성경 순서대로 이은 폴리라인이다. `exodus`는 전승적 시내산 경로(라암셋→숙곳→에담→비하히롯→마라→엘림→르비딤→시내산→가데스 바네아→부논→오봇→싯딤→여리고)이고, 학술적으로 북로·중로·남로설이 갈린다는 점을 `note`에 적었다.

**한계**
- 지명 식별은 후보가 여러 개인 경우가 있다(예: `Mount Sinai` 1순위 Jebel Musa 463점, Har Karkom 40점). 렌더는 `confidence >= 500` 권장.
- `Ur`은 도시 자체가 1순위에서 갈대아 지역으로 해석돼, 성읍 좌표는 `Ur 2`(텔 엘무카이야르 46.104E 30.962N)를 썼다.
- 라벨 좌표: 강·지역은 데이터셋 지오메트리에서 계산했다(강=p45 지점, 지역=polygon representative point). 유프라테스·티그리스는 대표점이 같은 Shatt al-Arab이라 그대로 쓰면 라벨이 겹친다 — `label_points`에서 카메라 안에 들어오는 지점을 고른다. 나일강은 p70(룩소르 부근)이 이집트 프레이밍에 맞다.
- **12지파 폴리곤은 성읍 볼록껍질**이다. 여호수아 13–19장 경계의 측량값이 아니고, 실제 분깃보다 작다(유다 936 km²). 영토 면적으로 표기하면 안 된다 — `tribes.json.hull_warning`에 명시.
- `Simeon`은 유다 안에, `Dan`은 해안 첫 분깃(북방 텔 단과 다름), `Levi`는 영토 없이 도피성 6곳.

---

## 3. 과거 전쟁 국경 DB — `geo_bank/historical_war/`

### 3.1 ⚠️ 라이선스가 결론을 바꾼다

**CShapes 2.0 = CC BY-NC-SA 4.0 (비영리 전용).** 근거: 데이터셋 논문(Schvitz et al., *Journal of Conflict Resolution* 66(1), 2022) "available free of charge for academic and other non-commercial purposes", 제3자 인용(PLOS One, atlas-of-empires 라이선스표) 일관 표기. ETH 다운로드 페이지의 License 항목은 비어 있고 코드북에도 라이선스 문구가 없다.

→ 기존 `anim_flag.py`·`hist_poland.py`·`render.py`가 CShapes 국경을 출처로 단 렌더가 이미 있다. **앞으로의 프리셋은 Cliopatria(CC BY 4.0)를 기본으로** 하고, CShapes는 QA/대조용으로만 남긴다.

| 소스 | 커버리지 | 라이선스 | 상업 | 이번 산출물 |
|---|---|---|---|---|
| **Cliopatria v0.21** (기본) | −3400~2024, 13,412 정체 | CC BY 4.0 | ✅ | `cliopatria_index.json` + `cliopatria_snapshots/<year>.geojson` 11개 |
| CShapes 2.0 | 1886~2019, 710행/252국 | CC BY-NC-SA 4.0 | ❌ | `cshapes_index.json` + 스냅샷 11개 (**렌더 금지**) |
| historical-basemaps | −1500~1994, 30개 키 연도 | GPL-3.0 | ⚠️ copyleft | `historical_basemaps_index.json` |
| OpenHistoricalMap | 폴란드 수동 추출만 | CC0 | ✅ | 기존 `data/ohm/` 인덱스만 |
| Natural Earth | 현재 | PD | ✅ | `data/ne_admin0/` 신규 |

### 3.2 스냅샷 (11개 연도, 7월 1일 기준)

| 연도 | Cliopatria 피처 | CShapes 피처 |
|---|---|---|
| 1886 | 105 | 128 |
| 1900 | 88 | 151 |
| 1914 | 79 | 150 |
| 1918 | 83 | 154 |
| 1920 | 87 | 167 |
| 1939 | 87 | 172 |
| 1945 | 77 | 170 |
| 1960 | 107 | 164 |
| 1989 | 165 | 159 |
| 1994 | 189 | 177 |
| 2019 | 195 | 181 |

Cliopatria가 식민지 단위를 CShapes보다 성기게 잡는다(1900년 88 vs 151). 그래서 "제국 전성기" 컷은 Cliopatria, "식민지 경계 정밀 대조"는 CShapes로 역할을 나눈다.

### 3.3 한계

- 둘 다 **연 단위 행**이다. 1939년 9월 분할처럼 전쟁 중 점령은 드라마틱한 변경일이 없다 — 편별 조약선·점령 오버레이를 따로 저작해야 한다(폴란드 편이 그렇게 했다).
- **전선(front line) 데이터는 이번 뱅크에 넣지 않았다.** 다만 우크라이나는 확보 경로가 있다: DeepStateMap 일일 점령지 GeoJSON 미러(`cyterat/deepstate-map-data`, 2024-07-08~ 일 1회, GPL-3.0). 미러가 GPL-3.0이라 번들하지 않았고, DeepStateMap 자체 약관(출처 표기 시 재사용)은 1차 확인이 필요하다. 가자·수단 등은 일 단위 오픈 전선 레이어를 확인하지 못했다. `modern_geo/SOURCE.json.front_line_availability` 참조.
- CShapes는 10,000 km² 미만 변경·미승인 분리·전쟁 중 반전된 점령을 코드하지 않는다.

---

## 4. 현재 지정학 DB — `geo_bank/modern_geo/`

**출처**: Natural Earth(PD), U.S. EIA World Oil Transit Chokepoints Table 1(2020~1H25, 미국 정부 저작물 PD), EIA Today in Energy(폭 수치). 자체 저작: 감시 상자·항로 정의·리스크 문구.

| 파일 | 내용 |
|---|---|
| `chokepoints.json` | **15개**: 호르무즈, 바브엘만데브, 수에즈, 말라카, 싱가포르, 대만, 터키(보스포루스/다르다넬스), 덴마크, 지브롤터, 케르치, 파나마, 희망봉, 순다, 롬복, 도버. 각 항목에 좌표·bbox·폭(출처 있는 값만)·**EIA 원유 통항량 시계열**·연결 항로·리스크 문구 |
| `shipping_routes.json` | **8개 항로**: 걸프→수에즈, 걸프→희망봉, 걸프→동아시아, 유럽→수에즈→동아시아, 대서양→지중해, 말라카 우회(순다·롬복), 태평양 횡단, 흑해→지중해. Natural Earth 도시 좌표 + 요충지 앵커 삽입 |
| `hotspots.json` | **12개 감시 상자**: 우크라이나, 흑해, 가자·레반트, 홍해, 남중국해, 한반도 DMZ, 발트/NATO, 사헬, 수단, 카슈미르, 나고르노-카라바흐, 북극 북동항로 |

**EIA 통항량(백만 b/d, 2024 / 1H25)**: 말라카 22.5/23.2, 호르무즈 20.7/20.9, 수에즈+SUMED 4.8/4.9, 바브엘만데브 4.1/4.2, 덴마크 4.9/4.9, 터키 3.6/3.7, 파나마 2.0/2.3, 희망봉 9.3/9.1. 8개 요충지가 이 시계열을 들고 있다.

**폭(검증된 값만)**: 호르무즈 33.8 km(21 mi, EIA 2012), 말라카·싱가포르 2.7 km(1.7 mi, EIA 2017), 터키 해협 0.9 km(0.5해리 미만, EIA 2024). 나머지는 `null` — 통설 수치를 출처 없이 쓰지 않았다.
Natural Earth 해안선으로 최단거리를 재는 방법도 구현해 봤지만, 상자 안에서 섬 틈이 먼저 잡혀(지브롤터 0.0 km=Ceuta, 대만 7.6 km=Matsu) 항로 폭이 아니게 되어 **폐기**했다. `modern_geo/SOURCE.json`에 방법과 기각 이유를 남겼다.

**한계**: 실시간 AIS 없음(EIA는 월/연 집계), 전선·통제구역 없음, 국가 이하 분쟁 지오메트리 없음. `hotspots.json.warning`에 "AREA BOXES — NOT control maps" 명시.

---

## 5. 오디오 뱅크 — `audio_bank/`

전부 **이 저장소에서 합성**(사인/노이즈 프리미티브, 샘플 0) → **CC0-1.0, 출처 표기 불필요**. 기존 `modules/bgm.py` 2종·`_sfx_bank`와 다른 레시피.

| 항목 | 값 |
|---|---|
| 배드 | 12종 (재생목록별 4) · 8~16 s 정확 루프 · 48 kHz 24-bit stereo · **−23.0 LUFS** |
| 효과음 | 18종 (재생목록별 6) · **true peak −6 dBFS** |
| 루프 이음매 | 샘플 단차/피크 최대 **0.022** (클릭 없음) |
| 배드 중복 | 최대 상호상관 **0.49**, 같은 재생목록 내 ≤0.26 → "겹치지 않음" 실측 |
| 상단 처리 | 7.5 kHz 위 감쇠 — "치지직 소리" 피드백 반영 |
| 최종 믹스 | 기존 규격 유지: 보이스 아래 −22 dB, 마스터 −14.5 LUFS |

시대/재생목록 성격:
- **biblical**: 리라 도리안 72, 사막 바람, 성전 서브 60, 먼지 행군 96 + 쇼파르/돌 인장/두루마리/군중/화살/물방울.
- **historical_war**: 전쟁 드럼 **78·113 BPM**(실측 레퍼런스와 동일 대역), 금속 드론, 시계 틱 + 대포/금속/라디오/경보/천 플랩/저역 타격.
- **modern_geo**: 뉴스 펄스 130, 데이터 틱, 오멘 드론, 엔진 험 + 소나/블립/비프/스탬프/헬기/글리치.

상세 표는 `audio_bank/README.md`.

---

## 6. 프리셋 — `playlist_presets.json`

각 재생목록에 `geo` · `map_plate(그레이딩·오버레이)` · `rail` · `palette` · `units` · `audio` · `attribution`을 고정했다. 편별 JSON은 이 값을 덮어쓰기만 하면 된다. **"시대별로 지도도 맞춰가야겠지" 지시 반영: 베이스플레이트 색감·그레이딩 파라미터와 국경/오버레이 스타일을 수치로 못 박았다.**

### 6.1 biblical — 따뜻한 고대 사막/양피지 + 세리프 + 다크 슬레이트 배너 + 발광 제국 경계

- **플레이트**: NASA Blue Marble z8 + `bible_empires.grade` — 휘도 감마 0.80, 언샤프 0.60/σ9, 육지 틴트 `L*0.85+0.140 / L*0.80+0.130 / L*0.68+0.100`(따뜻한 모래), 바다 틴트 `L*0.35+0.090 / L*0.55+0.170 / L*0.75+0.250`(딥 틸), 비네트 0.12/2.2, 그레인 σ0.004.
- **대안**: `docu_muted`(채도를 34%로 눌러 릴리프 0.70 재주입, 콘트라스트 1.16), `illustrated_sand`(모래 211,189,143 / 바다 58,108,152, 릴리프 0.30, 종이 이빨 0.028), `parchment`(157,149,115 / 93,125,127).
- **국경/오버레이**: 현대 국경 15% 점선(dash 9·7, 밝은 선 rgba 238,244,250,40 + 어두운 1 px 오프셋), 해안 헤어라인 0.9 px, 영토는 fill α152 + Chaikin 스무딩 + 헤어라인 1.8 px, 도시는 **다크 슬레이트 배너**(18,22,28,216 + 팩션 스트라이프 6 px), 경로는 **테이퍼 화살표**(꼬리 0.72 → 머리 2.05, 골드 글로우 α0.35/8 px).
- **레일**: −1500~AD 100, 250년 틱, 8개 프리셋(족장/출애굽·정복/사사/통일왕국/분열왕국/포로·귀환/제2성전/계시록), 카메라 S1(31.8–39.3E) / S2(25–49E).
- **유닛**: `assets_docu` ancient 14종 + `unit_sprites` 실루엣 9종.

### 6.2 historical_war — 차가운 슬레이트/전술 지도 + 당시 국경 + 진군/전선 화살표

- **플레이트**: `paint_mute` — **채도 0.16**, 콘트라스트 1.04, 밝기 0.62, 육지 (46,48,50)·바다 (26,32,38)를 각각 42%/48% 혼합, 바다 판정 `b>r+10 && g>r+2`. 국기채움 모드는 위성 릴리프를 **20%(RELIEF_K)**, 암부 10%, 블러 6 px로 굽는다(측정 레퍼런스 18~25%).
- **국경/오버레이**: Cliopatria 연도 스냅샷 실선(rgba 238,244,250,40 / 1.3 px), **조약선** 적색 3 px 수작도(north→south 1.25 s), **진군 화살표** 꼬리 0.55 → 머리 2.6 + 쉐브론 14 px 간격, 점령 해칭 45°, 연도 카운터 Montserrat 700/92 px(홀드 중 롤링 없음), 영토 게이지 바.
- **색 규칙**: 적색 `#E24A3C`는 "상실/진군" 한 의미로만. 같은 컷에서 두 의미 금지.
- **레일**: 1795~2019(50년 틱), 8개 프리셋(분할/빈 회의/제국 전성기/1차대전/전간기/2차대전/냉전/탈냉전). 1886 이전은 historical-basemaps/OHM, 1886부터 Cliopatria로 전환.
- **유닛**: medieval 3 · earlymodern 3 · worldwar 5 · modern 4.

### 6.3 modern_geo — 다크 네이비/차콜 위성 브리핑 + 현대 국경 + 해협 항로·사거리 링

- **플레이트**: `satellite_finish` + 네이비 틴트 — 육지 채도 0.86·밝기 0.90, 대륙붕 0.18(바다 26,92,112), despeckle, 육지 목표 (24,30,40)·바다 목표 (10,18,30)를 24%/34% 혼합, 콘트라스트 1.08, 비네트 0.10, 해안 잉크 1.7 px(α0.44, echo 0.15).
- **국경/오버레이**: Natural Earth 실선 헤어라인(rgba 214,226,238,90 / 1.1 px, 점선 없음), **요충지 사거리 링** 250·500 km(골드 α150, dash 6·6, 2.4 s 펄스), **항로** 청록 테이퍼(α210, 2.4 px, 요충지 통과점 화살촉, 우회로는 dash 8·6), 분쟁 상자 적색 α26 면 + dash 5·5, 통항량 카운터 Montserrat 700/64 px.
- **레일**: 2000~현재(5년 틱, 기본 3년 창), 5개 프리셋(홍해 위기 2023-11~ / 우크라이나 2022-02~ / 대만 2020~ / 세계 요충지 정적 / 에너지 흐름 정적). `'now'`는 렌더 시점, 수치는 EIA 최신 발표 연도 고정.
- **유닛**: modern 15 · future 3.

---

## 7. 검증

```
$ python3 geo_bank/verify.py
  · bible: 0 places with confidence < 100
  · modern: 8/15 chokepoints carry EIA flow series
  · modern: published widths only for ['hormuz','malacca','singapore_strait','turkish_straits']
  · preset biblical: rail -1500..100, grading keys 8, units 14
  · preset historical_war: rail 1795..2019, grading keys 11, units 15
  · preset modern_geo: rail 2000..current_year, grading keys 9, units 18
PASS: 0 errors, 0 warnings
```

검사 항목: JSON 파싱 / 지명 176·좌표 창 / 경로 역·구절 / 지파 hull 폐합·면적 / Cliopatria·CShapes 카운트·라이선스 플래그 / 스냅샷 11개 연도·피처 수 / 요충지 bbox·EIA 배열 길이·항로 id / 감시 상자 anchor 포함 / 배드 −23.0±0.3 LUFS·이음매 <0.05·효과음 −6±0.3 dBFS·재생목록별 3종 이상 / 프리셋 3종의 필수 키·유닛 id 실존·오디오 id 실존·CShapes 비영리 플래그.

---

## 8. 남은 한계와 다음 단계

1. **전선 데이터** — 우크라이나는 DeepStateMap 일일 GeoJSON(미러 GPL-3.0)으로 확보 가능하나 라이선스 확인 후 렌더 시점에 받는 방식이 안전하다. 가자·수단 등은 편별 저작이 필요하다.
2. **12지파 폴리곤은 스키매틱** — 실제 경계가 필요하면 별도 소스(예: CC BY-SA 지도) 라이선스 판단이 먼저다.
3. **해협 폭 3곳만 출처 확보** — 나머지는 `null`. EIA 원문 PDF 표에서 폭 항목을 더 찾거나, 위성 영상 기반 측정을 제대로 하려면 수심·항로 중심선 데이터가 필요하다.
4. **Cliopatria 해상도** — 연 단위. 분할·합병이 많은 시대는 편별 조약선 오버레이가 필수.
5. **오디오는 합성음** — 실제 악기 샘플이 필요하면 CC0 라이브러리(예: FreePats, VSCO 2 CE) 라이선스를 별도로 검토해야 한다.
6. **렌더/시트/푸시 없음** — 브리프대로 하지 않았다. 실제 적용은 `geo_bank/bank.py`로 값을 읽어 기존 렌더러에 연결하면 된다.
7. **Grok 봇 전달** — GitHub 업데이트로 넘길 때 `geo_bank/`(60 MB, 그중 CShapes NC 스냅샷 37 MB·OpenBible 원본 11.5 MB)와 `audio_bank/`(44 MB)는 그대로 올리지 말고, JSON·코드·배드/효과음만 선별하는 편이 낫다. CShapes 스냅샷은 재생성 가능하므로 제외 권장.
