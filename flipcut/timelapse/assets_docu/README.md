# assets_docu — 다큐 실사 공용 에셋 뱅크

2026-11-23. `안 1 지도 + 발판·기둥 없는 실사 비율 다큐 에셋` 확정 방향의 유닛 뱅크.
MP4 렌더·GitHub 푸시 없음. 80종 · 512×512 RGBA · alpha halo 0.0000 (80/80).

- 27종(초기 뱅크) → `unit_babylon_docu`(5대 제국 v3.1) → 근세·세계대전·현대 보강분 →
  성경 전권 확장 11종(창세기~요한계시록) → **전쟁·지정학 공백 보강 6종** →
  **스토리 인물 6 + 도시·랜드마크 8**(2026-11-23, `docu_story_assets.py`).
- 공백 보강 6종은 12편 시나리오(`scenarios/`)에서 "에셋이 없어 비운 컷"을 채우려고 만들었다:
  카르타고 보병·전투 코끼리, 2차대전 보병, 2차대전 상륙정, 2차대전 항모, VLCC 원유 탱커,
  모스형 LNG선. 이 6종으로 빈 유닛 컷이 10 → 4로 줄었다(남은 4개는 반도체 팩 3 + 가정 컷 1).
- **과거·현대 팩 3종**(2026-11-23, `docu_modern_war_pack.py`): 반도체 팹 3컷을 채우는
  `unit_euv_lithography·unit_semiconductor_fab·unit_cyber_server_docu` — 컷인 배경 4장과 함께
  [PAST_MODERN.md](PAST_MODERN.md)에 정리했다. 이 3종으로 12편 시나리오의 빈 유닛 컷은 4 → 1
  (호르무즈 가정 컷 하나)로 줄었다.
- **수평 시점 선박 3종**(2026-11-23, `docu_horizon_pack.py`): `bg_stormy_sea` 같은 수평 바다
  컷인용 정측면 배. 기존 배는 전부 3/4 부감(지도용)이라 수평 배경에서 떠 보였다 — 아래
  [수평 시점 선박 3종](#수평-시점-선박-3종-2026-11-23) 참고.

## 규약 (assets_civ와 동일)

| 항목 | 값 |
|---|---|
| 캔버스 | 512×512 RGBA, 투명 배경 |
| 접지 | `foot` = 잉크의 마지막 질량 행, `anchor` = (256, 488) |
| 스케일 | `fit` = 잉크 긴 변의 픽셀 길이 (215~470) |
| 메타 | `manifest.json` — id / era / category / ko / size / figure_h / prompt / qc |
| 발판 | **0** — plinth·원형 링·기둥·깃대를 프롬프트에서 금지하고 QC로 확인 |
| 매팅 | `assets_civ/normalize.matte()` + `docu_assets.defringe()` |
| 사용 | `docu_sheet.unit(img, aid, lon, lat, h=84)` — 스프라이트를 잉크 높이로 스케일, 타원 접지 그림자만 합성 |

`figure_h` = 스프라이트 잉크 높이(px). 지도에 얹을 때 `h`(장면 높이)를 이 값과 함께 보면
인물 한 명의 화면 크기를 바로 알 수 있다. 3인 대열 유닛은 잉크 폭이 넓고 `figure_h`가
인물 키에 해당한다.

## 파일

| 경로 | 내용 |
|---|---|
| `unit_*.png` / `marker_*.png` / `landmark_*.png` / `char_*.png` | 정규화된 512 RGBA 스프라이트 74종 |
| `manifest.json` | 뱅크 매니페스트 (assets_civ와 같은 스키마 + `figure_h`, `base=0`) |
| `raw/*.png` | 생성 원판 (마젠타 #FF00FF 키, 1024~1536px) |
| `raw/baseline_2p/` | 최초 2인 샘플 원판 + 당시 manifest (보존용) |
| `../docu_assets.py` | 매팅·정규화·QC·manifest 생성기 (SPECS 포함) |
| `../docu_gen.py` | `images` 생성 호출 러너 (raw 결손분만) |
| `../docu_catalog.py` | 카탈로그 시트 + 지도 접지 패널 |
| `../docu_extra6_sheet.py` | 공백 보강 6종 시트 (카드 + 실좌표 접지 + 알파 QC) |
| `../docu_story_assets.py` | 스토리 인물 6 + 랜드마크 8 생성기 (STORY_SPECS·`--gen`·병합 manifest) |
| `../docu_story_sheet.py` | 스토리 14종 시트 (14 카드 + 실좌표 접지 10패널 + 알파 QC) |
| `../docu_horizon_pack.py` | 수평 시점 선박 3종 생성기·합성 예시·시트 (자립 모듈) |

## 재생성

```bash
cd work/timelapse
python3 docu_gen.py                  # raw 결손분만 생성 (--id / --era / --force)
python3 docu_assets.py               # matte → 512 RGBA → manifest + QC
python3 docu_assets.py --check       # QC만 (쓰기 없음)
python3 docu_catalog.py              # downloads/flipcut_docu_assets_catalog_sheet.png
python3 docu_extra6_sheet.py         # downloads/flipcut_docu_extra6_sheet.png (6종)
python3 docu_story_assets.py --gen    # 스토리 14종 raw 결손분 생성
python3 docu_story_assets.py          # 스토리 14종 matte → manifest 병합
python3 docu_story_sheet.py           # downloads/flipcut_story_assets_sheet.png (14종)
python3 docu_horizon_pack.py --gen    # 수평 선박 3종 raw 생성 (--id / --force)
python3 docu_horizon_pack.py          # 수평 선박 matte → manifest 병합
python3 docu_horizon_pack.py --sheet  # downloads/flipcut_horizon_ships_sheet.png
```

`docu_assets.py`는 QC 실패(`halo_ratio != 0.0000` 또는 모서리 알파 != 0) 시 exit 2로 멈춘다.
manifest는 읽고 병합해 쓴다 — SPECS에 없는 id(다른 파이프라인이 넣은 유닛)는 목록 뒤에 보존된다.

## 수록 60종

| id | 이름 | 시대 | 분류 | size | figure_h |
|---|---|---|---|---|---|
| `unit_assyria_docu` | 아시리아 중보병(3인 대열) | ancient | military | 391×452 | 452 |
| `unit_babylon_docu` | 신바빌로니아 왕실 군단(3인 대열) | ancient | military | 452×384 | 384 |
| `unit_persia_docu` | 페르시아 불사신(3인 대열) | ancient | military | 394×452 | 452 |
| `unit_rome_legion_docu` | 로마 군단병(3인 대열) | ancient | military | 405×452 | 452 |
| `unit_macedon_docu` | 마케도니아 팔랑크스(3인 대열) | ancient | military | 265×452 | 452 |
| `unit_egypt_chariot_docu` | 이집트 전차부대(2량) | ancient | military | 470×291 | 291 |
| `unit_exodus_docu` | 출애굽 이주민 무리 | ancient | civilian | 412×452 | 452 |
| `unit_builders_docu` | 성벽 건축자 | ancient | civilian | 452×369 | 369 |
| `unit_harvest_docu` | 농부·수확꾼 | ancient | civilian | 452×361 | 361 |
| `unit_apostle_docu` | 사도·순례자(2인) | ancient | figure | 336×452 | 452 |
| `unit_prophet_docu` | 왕·선지자 | ancient | figure | 302×452 | 452 |
| `unit_galley_docu` | 고대 갤리선 | ancient | naval_trade | 470×339 | 339 |
| `unit_merchant_ship_docu` | 로마·페니키아 상선 | ancient | naval_trade | 470×414 | 414 |
| `unit_camel_caravan_docu` | 낙타 상단 | ancient | naval_trade | 470×293 | 293 |
| `unit_patriarch_shepherd_docu` | 족장·양떼 목자 무리 | ancient | civilian | 452×422 | 422 |
| `unit_ark_covenant_docu` | 언약궤 행렬(레위 제사장 4인) | ancient | figure | 452×280 | 280 |
| `unit_israelite_army_docu` | 고대 이스라엘 전사 3인 대열 | ancient | military | 452×451 | 451 |
| `landmark_tabernacle_docu` | 광야 성막(회막) | ancient | landmark | 460×272 | 272 |
| `landmark_temple_docu` | 예루살렘 성전 | ancient | landmark | 460×275 | 275 |
| `landmark_walled_city_docu` | 고대 성곽 도시(여리고·사마리아) | ancient | landmark | 470×262 | 262 |
| `unit_disciples_docu` | 갈릴리 제자 무리(4인) | ancient | figure | 452×362 | 362 |
| `unit_fishing_boat_docu` | 1세기 갈릴리 어선 | ancient | naval_trade | 470×395 | 395 |
| `unit_roman_siege_docu` | 로마 공성 병기(발리스타·공병) | ancient | military | 470×365 | 365 |
| `landmark_early_church_docu` | 초대교회·회당 | ancient | landmark | 460×312 | 312 |
| `marker_epistle_scroll_docu` | 고대 양피지 두루마리 | ancient | marker | 452×322 | 322 |
| `unit_carthage_docu` | 카르타고 보병·전투 코끼리 편성 | ancient | military | 378×452 | 452 |
| `unit_ww2_infantry_docu` | 2차 세계대전 보병(3인 대열) | worldwar | military | 452×305 | 305 |
| `unit_landing_craft_docu` | 2차대전 상륙정(LCVP·히긴스 보트) | worldwar | naval | 470×327 | 327 |
| `unit_ww2_carrier_docu` | 2차대전 항공모함 | worldwar | naval | 470×260 | 260 |
| `unit_oil_tanker_docu` | 대형 원유 운반선(VLCC) | modern | naval_trade | 470×286 | 286 |
| `unit_lng_carrier_docu` | 모스형 LNG 운반선 | modern | naval_trade | 470×258 | 258 |
| `unit_knights_docu` | 중세 기사·기병(3기 열) | medieval | military | 310×470 | 470 |
| `unit_hussar_docu` | 폴란드 후사르(3기 열) | medieval | military | 470×429 | 429 |
| `unit_caravel_docu` | 캐러벨 범선 | medieval | naval_trade | 470×439 | 439 |
| `unit_field_cannon_docu` | 근세 야전 대포·포병(2인) | earlymodern | military | 470×278 | 278 |
| `unit_man_of_war_docu` | 3단 돛대 전열함 | earlymodern | naval | 470×385 | 385 |
| `unit_musketeer_line_docu` | 근세 전열보병(3인 대열) | earlymodern | military | 452×333 | 333 |
| `unit_battleship_ww2_docu` | 2차대전 전함·구축함 | worldwar | naval | 470×312 | 312 |
| `unit_submarine_docu` | 잠수함 수면 항주 | worldwar | naval | 470×263 | 263 |
| `unit_ww1_infantry_docu` | 1차대전 참호 보병(3인 대열) | worldwar | military | 452×237 | 237 |
| `unit_ww2_bomber_docu` | 2차대전 프로펠러 폭격기 편대(3기) | worldwar | air | 470×271 | 271 |
| `unit_ww2_tank_docu` | 2차대전 중형전차(3량 종대) | worldwar | military | 470×370 | 370 |
| `unit_infantry_docu` | 현대 보병 분대(3인 대열) | modern | military | 452×448 | 448 |
| `unit_armor_docu` | 현대 기갑부대(3량 종대) | modern | military | 470×359 | 359 |
| `unit_fighter_docu` | 현대 전투기 편대(3기) | modern | military | 470×260 | 260 |
| `unit_helicopter_docu` | 공격헬기 편대(3기) | modern | military | 470×267 | 267 |
| `marker_radar_docu` | 방공 레이더 기지 | modern | marker | 460×310 | 310 |
| `unit_carrier_docu` | 항공모함 | modern | naval_trade | 470×278 | 278 |
| `unit_container_ship_docu` | 컨테이너 화물선 | modern | naval_trade | 470×331 | 331 |
| `unit_refugee_docu` | 난민 행렬 | modern | civilian | 452×329 | 329 |
| `marker_bunker_base_docu` | 군사기지·지휘 벙커 | modern | marker | 460×344 | 344 |
| `unit_amphibious_landing_docu` | 상륙정·상륙 보병 | modern | naval | 470×351 | 351 |
| `unit_artillery_mlrs_docu` | 다연장로켓·자주포 | modern | military | 470×282 | 282 |
| `unit_flying_missile_docu` | 순항·탄도 미사일 비행 편대(3기) | modern | air | 470×273 | 273 |
| `unit_fpv_drone_docu` | 전술·자폭 드론 편대(3기) | modern | air | 470×397 | 397 |
| `unit_missile_tel_docu` | 미사일 발사차량(TEL) | modern | military | 407×470 | 470 |
| `unit_sam_battery_docu` | 지대공 미사일 방공포대 | modern | military | 470×258 | 258 |
| `unit_satellite_docu` | 정찰 위성 | future | military | 460×246 | 246 |
| `unit_drone_docu` | 무인 정찰기 편대(3기) | future | military | 470×215 | 215 |
| `marker_spaceport_docu` | 우주발사대 | future | marker | 460×434 | 434 |

시대: 고대 25 · 중세 3 · 근세 3 · 세계대전 5 · 현대 15 · 미래 3
분류: 군대 23 · 해상·교역 7 · 민간 5 · 인물 4 · 시설·표식 4 · 랜드마크 4 · 해군 4 · 공군 3

## 성경 전권 확장 11종 (2026-11-23)

창세기~요한계시록을 27종 초기 뱅크만으로는 다 덮지 못했다. 빠진 축은 셋이었다 —
족장·언약궤·이스라엘군 같은 **구약 전용 인물/부대**, 성막·성전·성곽도시·초대교회 같은
**접지 랜드마크**(초기 뱅크는 `marker_spaceport_docu`만 시설이었다), 그리고 갈릴리 어선·
제자 무리·로마 공성 병기 같은 **신약 전용 유닛**이다.

| id | 덮는 본문 | 구별 기준 |
|---|---|---|
| `unit_patriarch_shepherd_docu` | 창세기 족장 시대(가나안 이주·목축) | `unit_exodus_docu`(이주민 행렬)와 달리 양떼·천막·가축 중심 |
| `unit_ark_covenant_docu` | 출애굽·여리고·예루살렘 입성 | 제사장 4인이 채로 운반, 세워진 상자가 아니라 **행렬** |
| `unit_israelite_army_docu` | 사사기~다윗 왕국 | 아시리아(첨탑 투구·버들 방패)·바빌론(청색 예복·사자 방패)과 구별되는 원뿔 청동 투구·무염 대열 |
| `landmark_tabernacle_docu` | 광야 시대 성막·회막 | 뜰 울타리·번제단·물두멍까지 포함한 지상 구조물 |
| `landmark_temple_docu` | 솔로몬 성전 / 제2성전 | 석조 플랫폼·주랑 현관·계단 — 지도 위 랜드마크용 |
| `landmark_walled_city_docu` | 여리고·사마리아 등 성곽 도시 | 성벽·성문 탑·글라시스 사면. 도시 매스가 지형에 접지 |
| `unit_disciples_docu` | 갈릴리 사역·제자 파송 | `unit_apostle_docu`(지팡이 든 순례자 2인)와 달리 어부·평복 4인 |
| `unit_fishing_boat_docu` | 갈릴리 호수 사역 | 갤리선(충각·노 2열)·상선(암포라 적재)과 구별되는 소형 목조 어선 |
| `unit_roman_siege_docu` | AD 70 예루살렘 공방전 | 군단병 대열이 아니라 발리스타·오나게르 + 공병 |
| `landmark_early_church_docu` | 요한계시록 7교회·안디옥·고린도·에베소 | 주랑 없는 소형 회당·가정교회, 십자 표식 없음 |
| `marker_epistle_scroll_docu` | 바울 서신·복음 전파 경로 | 발판 없이 지면에 놓인 두루마리 + 갈대펜·잉크병 |

`unit_ark_covenant_docu`만 `GOLD_OK` 예외로 STYLE의 "no gold ornament"를
"the only gold is plain hammered sheet gold"로 바꿔 쓴다(언약궤의 금은 소재 자체).

## 스토리 인물 6 + 도시·랜드마크 8 (2026-11-23)

`docu_story_assets.py` · `STORY_SPECS`. 스토리 중심 쇼츠("성경 읽듯이" · 과거/현대 지정학)의
**대사·선택·협상 컷**에는 인물 주역이 필요하고, 장면 전환의 장소는 도시·랜드마크로 고정된다.
기존 뱅크는 군대·함선·부대 단위는 두터웠지만 1~2인이 마주 서는 컷과 도시 전경이 비어 있었다.

| id | group | 이름 | 쓰는 장면 |
|---|---|---|---|
| `char_king_ancient_docu` | story-cast | 고대 왕(유다·근동) | 대사·선언·재판 컷의 발화자 |
| `char_prophet_priest_docu` | story-cast | 선지자·제사장 | 경고·예언·제단 장면의 발화자 |
| `char_envoy_general_docu` | story-cast | 사신·지휘관 2인 | 전령·선전포고·협상 대치 |
| `char_scholar_scribe_docu` | story-cast | 서기관·역사가 | 기록·연대기·해설 |
| `char_leader_modern_docu` | story-cast | 현대 외교관 2인 — 3/4 반후면 | 정상회담·외교 협상(정면 얼굴 0, 실존 인물 비유사) |
| `char_engineer_analyst_docu` | story-cast | 기술자·분석가 2인 | 기술·공급망·시설 브리핑 |
| `landmark_babylon_gate_docu` | story-landmark | 바빌론 이슈타르 성문 | 메소포타미아 편 도시 정체성 |
| `landmark_nineveh_citadel_docu` | story-landmark | 니네베 성채·성문 | 아시리아 편 |
| `landmark_roman_forum_docu` | story-landmark | 로마 원형경기장·포룸 | 신약·로마 시대 |
| `landmark_ancient_port_docu` | story-landmark | 지중해 고대 항구 | 바울 항해·해상 무역 |
| `landmark_wilderness_camp_docu` | story-landmark | 광야 천막 진영 | 출애굽·광야 여정 |
| `landmark_medieval_keep_docu` | story-landmark | 중세 석조 성채·망루 | 중세 전쟁·십자군 |
| `landmark_modern_capitol_docu` | story-landmark | 현대 국회의사당·정부 청사 | 현대 지정학·정상회담(대체 스프라이트) |
| `landmark_industrial_hub_docu` | story-landmark | 현대 항만 크레인·물류 허브 | 해협·공급망 |

- 매니페스트에 `group`(story-cast / story-landmark)과 `use`(쓰는 장면)가 추가됐다 — 기존 60종
  항목은 그대로다. 시트는 `group`으로 14종을 뽑아 쓴다.
- `char_king_ancient_docu`만 `GOLD_OK`(금은 왕관 밴드 소재 자체) — `char_ark` 계열과 같은 규칙.
- `char_leader_modern_docu`는 정면 얼굴이 실존 정치인과 비슷하게 읽힐 수 있어 2026-11-23에
  **3/4 반후면 회의 구도**로 교체했다(두 사람 모두 카메라를 등지고 서고, 얼굴은 옆선 한 조각만).
  이전 정면 원판은 `raw/_superseded/char_leader_modern_docu_frontal*.png`로 보존했고 뱅크·시트에서는
  쓰지 않는다. 인물 자산은 얼굴이 도해적으로 읽히는 것이 목적이지 실명 인물 재현이 아니다.
- 랜드마크는 기존 `landmark_temple/walled_city/tabernacle` 관례를 따른다: 건물 자체의 기단·성벽·
  부두가 지면에 닿는 것으로 접지를 만들고, 받침대·깃대는 넣지 않는다. `landmark_modern_capitol_docu`는
  특정 실물의 복제가 아닌 대체 스프라이트다.

## 수평 시점 선박 3종 (2026-11-23)

`docu_horizon_pack.py` · `SHIP_SPECS`. 바다가 **수평으로 놓인** 컷인 배경(`bg_stormy_sea`)에
얹을 배가 없었다. 기존 배 8종(갤리선·상선·캐러벨·항모·컨테이너선·VLCC·LNG선·2차대전 항모)은
전부 3/4 부감이라 지도 위에서는 맞지만, 수평 바다에서는 물 위에 떠 보인다.

규칙이 다르다 — **해수면 높이의 정측면(side elevation)**:

- 수선(waterline)이 캔버스 가로선과 나란하고 그 선에서 **평평하게 잘린다**. 물속·물보라·반사는
  그리지 않고, 생성 원판에 수선 아래로 남은 노끝 같은 잉크는 매팅 단계에서 잘라낸다.
- 그래서 `foot`(= 잉크 최하단)이 곧 **수면선**이다. 배경의 물 표면 y에 foot을 맞추면 접지가 맞는다.
  manifest에 `view: "side_elevation_sea_level"` · `waterline: [x, y]` · `waterline_y`를 함께 적는다.
- `fit`은 스프라이트 **폭**이다(배는 가로로 길다). `figure_h`(잉크 높이)가 작은 것이 정상이다.

| id | 이름 | era / category | size | figure_h | 쓰는 곳 |
|---|---|---|---|---|---|
| `ship_horizon_galley_docu` | 고대 갤리선(수평 측면) | ancient / naval | 470×211 | 211 | 폭풍우 바다·항해 컷인 |
| `ship_horizon_tanker_docu` | 현대 VLCC 원유 유조선(수평 측면) | modern / naval_trade | 492×75 | 75 | 해협·공급망 컷인 |
| `ship_horizon_warship_docu` | 현대 이지스 구축함(수평 측면) | modern / naval | 492×127 | 127 | 해전·호위·항모전단 컷인 |

합성 예시는 `bg_stormy_sea`(stage y1180) 위 1:1 1080×1920 — 갤리선 수선 y1180, 유닛 박스
y848~1180, 하단 `y≥1580` 비움, 유닛–자막 겹침 0 (`out_docu/horizon_pack_qc.json`).

## 스타일 블록

모든 프롬프트가 공유하는 문장(`docu_assets.STYLE`):

> photorealistic documentary still, realistic human and machine proportions, matte materials
> (iron, cloth, leather, wood, weathered paint), muted desaturated natural palette, no glossy
> highlights, no gold ornament, soft even daylight from slightly above, crisp fine detail,
> isolated single subject … flat solid magenta #FF00FF background … **no display base, no pedestal,
> no plinth, no circular ring, no stand, no pole, no flagpole**, no scenery, no ground plane, no cast shadow

공중 유닛(전투기·헬기·드론·위성)에는 `no support structure, no pylon, no strings, flying unsupported`
문장이 추가된다. 랜드마크는 건물 자체의 기단·성벽·울타리가 지면에 닿는 것으로 접지를 만든다
(미니어처 받침대 금지).

## QC

- `halo_ratio` 0.0000 (80/80), 모서리 알파 0, `base=0` 80/80
- `defringe()`: 반투명 경계에서 마젠타가 20~30% 섞인 픽셀(머리카락·수염 끝)을 가장 가까운
  내부 색으로 교체하고 잔여 마젠타를 감쇠. 보라 망토 같은 실제 색은 내부라 건드리지 않는다.
- 카탈로그 시트 텍스트 겹침 0, 프레임 이탈 0 (`out_docu/catalog_qc.json`)
- 스토리 14종 시트: 카드 14 · 실좌표 접지 10패널 · 텍스트/스프라이트 겹침 0 · 이탈 0
  (`out_docu/story_assets_sheet_qc.json`)

## 남은 것

- 성경 전권 기준으로 아직 없는 축: 홍해 도하·다윗 성/왕궁·바벨탑·니느웨 같은 **대형 건축 랜드마크**,
  사도행전 항해용 **소형 범선**, 계시록 환상용 **상징 유닛**. 필요해지면 SPECS에 한 줄씩 추가하면 된다.
- `marker_spaceport_docu`는 유닛이 아니라 시설이다. 콘크리트 apron은 발사대의 실제 지반이며
  미니어처 받침대가 아니다(지도에서는 시설 마커로 쓴다).
