# assets_docu — 다큐 실사 공용 에셋 뱅크

2026-11-23. `안 1 지도 + 발판·기둥 없는 실사 비율 다큐 에셋` 확정 방향의 유닛 뱅크.
MP4 렌더·GitHub 푸시 없음. **116종 · 512×512 RGBA · alpha halo 0.0000 (116/116 전 항목)**.

- **2026-11-26 v8 — 원판 반경 프로파일 직접 피팅 (현재)**: v7 의 남은 두 차이("고리가 얇고
  창백" · "화구 균열이 덜 거칠다")를 원판 픽셀 계측으로 잡았다. 먼저 **반경 규약이 틀렸던 것**을
  찾았다 — 화구 반경을 '따뜻한 픽셀 92 백분위'로 재면 붉은 지도 틴트까지 삼켜 고리 안쪽 끝에
  찍혀 화구가 40 % 크게 잡혔다. v8 은 면적 등가 반경(sqrt(A/π))으로 다시 재고(`rf/Rog`
  0.693→0.388), 흰 김은 원판에서 잰 **Rog 단위 덮임률**(0.80 Rog 0.51 · 0.62 Rog 0.12 ·
  0.95 Rog 0.21)을 프레임마다 분위로 잘라 맞춘다. 화구는 판의 방사 줄무늬를 방위 블러로
  지우고 색 램프를 짙은 그을음까지 넓혀 균열을 세웠다(1:1 crack 0.29 · dark 0.10 · tone 0.53).
  원료는 v7 과 같은 CC0 1.0 판(Unity Labs Paris)이고 **추가 CC0 소스는 없다** — 출처는
  [fx/cc0/SOURCE.md](fx/cc0/SOURCE.md) 와 `manifest.json` 의 `fx_v8_sources`.
  합격선은 `docu_fx2.V8_GATE`(덮임률 0.80 Rog · 상승 기울기 · 균열 진폭 · 어두운 골 · 명암 폭 ·
  실루엣 변동계수 · 반경) 이고 `python3 docu_fx2.py --check` 가 **원판과 같은 자**(스프라이트를
  원판 화구 크기로 축소)로 프레임마다 판정한다. `--qc-only` 는 재생성 없이 QC·게이트만 다시 잰다.
- **2026-11-26 v7 — CC0 실사 VFX 판 폭발 (v8 이 대체)**: 폭발·화구 5세트를 **CC0 1.0 실사 VFX
  플립북** 원료로 다시 만들었다. 손으로 그린 난류·털·구멍(v4~v6)을 폐기하고, 화구는
  `Explosion02HD` 프레임의 알파·찢긴 테를 그대로 쓰고 흰 김 고리는 같은 판을 방사 줌 블러로
  늘려 고리로 자른 것이다. 원료 17종을 모두 보관하며 출처는 `fx_v7_sources`(v8 부터 `fx_v8_sources`).
- **2026-11-26 v5 — 실사 마스터 합성 폭발 (폐기)**:: 폭발·화구 6세트를 수학 도장 대신
  **90° 탑다운 실사 마스터 텍스처** 베이스로 다시 만들었다. 마스터 원판 3장은
  `assets_docu/fx/masters/` 에 함께 보관되어 0원 환경에서도 재실행된다. 아래
  [v5](#v5--실사-마스터-합성-폭발-2026-11-26) 참고.
- **2026-11-26 v3 — Coggnize 1:1 대조 업그레이드**: FX 9세트를 전부 **절차 생성**으로 다시 그렸고
  (`docu_fx2.py`), 핀 투영·메달리온 테·소재 톤을 다듬었다. v2 의 'AI 키프레임 1장 확대' 방식은 폐기.
  아래 [v3](#v3--coggnize-11-대조-업그레이드-2026-11-26) 참고.
- **2026-11-26 v2 보강 6군 17종 + 핀·점 교체 3종** — 90° 핀 2·점 1(교체), 단기 항공기 4,
  현대 랜드마크 3, Top-down 컷아웃 4, 메달리온 빈 판 2, FX 4세트(30프레임).
  동시에 기존 96종의 `foot`·`pivot`·`view`·`use` 메타를 픽셀에서 재측정해 재기입했다.
  아래 [v2 보강 6군](#v2-보강-6군-2026-11-26) 참고.
- **국기 3종**(예멘·이란·이스라엘, PR #18) 포함.

- **2026-11-25 FX·마커·화살표·크기 컷아웃 5팩 16종** 추가 — 폭발·연기 시퀀스 42프레임,
  지도 핀 3, 공격 화살표 2색(몸통 타일+화살촉), 크기 비교 컷아웃 4.
  아래 [FX·마커·화살표·컷아웃 5팩](#fx마커화살표컷아웃-5팩-2026-11-25) 참고.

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
| `fx/<set>/frame_*.png` | 폭발·연기 시퀀스 42프레임 (5세트, 512 RGBA) |
| `../docu_fx.py` | 폭발·연기 시퀀스 생성기 (키프레임 2장 → 극좌표 워프 프레임 + fx_clean) |
| `../docu_arrow.py` | 공격 화살표 몸통 타일·화살촉 생성기 + 이음새 QC (`compose()` 제공) |
| `../docu_marker_cut.py` | 3D 핀 2 + 점 마커 + 크기 컷아웃 4 (실루엣 정리·실척 메타) |
| `../docu_pack5_sheet.py` | `downloads/assets_docu_fx_pack_sheet.png` · `assets_docu_arrow_tile_test.png` |
| `../docu_bank.py` | manifest id 병합 공용 헬퍼 (다른 팩 id 보존) |
| `../docu_pack6.py` · `../docu_fx_blast.py` | v2 보강 6군 생성기 (핀·항공기·랜드마크·컷아웃·메달리온 / FX 4세트) |
| `../docu_align.py` · `../docu_bank_qc.py` | foot·피벗 전수 정합 / 납품 계약 검증 게이트 |
| `../docu_pack6_sheet.py` | `downloads/assets_docu_v2_props_sheet.png` · `assets_docu_v2_fx_sheet.png` |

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

## FX·마커·화살표·컷아웃 5팩 (2026-11-25)

지도 스토리 컷에 쓰는 **효과·표식·벡터·실척 비교**를 한 묶음으로 만들었다. 모두 512×512 RGBA,
`anchor [256,488]` 유지, 마젠타 잔존 0. 생성 4모듈 + 시트 1모듈 + manifest 병합 헬퍼 1개.

| 세트 | id | 구성 | view | pivot |
|---|---|---|---|---|
| 폭발 소형 | `fx_explosion_small_docu` | 8프레임 · 12fps · 667ms | 90° top-down | [256,256] 중앙 |
| 폭발 중형 | `fx_explosion_medium_docu` | 8프레임 | 90° | [256,256] |
| 대형 화염 | `fx_explosion_large_docu` | 10프레임 · 833ms | 90° | [256,256] |
| 유류 연기 | `fx_smoke_oil_docu` | 8프레임 | 90° | [256,256] |
| 먼지 구름 | `fx_smoke_dust_docu` | 8프레임 | 90° | [256,256] |
| 빨강 핀 | `marker_pin_red_docu` | 273×300 · 접지 그림자 | 60° 부감(지평선 없음) | tip = foot |
| 흰색 핀 | `marker_pin_white_docu` | 247×300 | 60° | tip = foot |
| 점 마커 | `marker_dot_docu` | 104×104 | 90° | [256,488] |
| 화살표 빨강 | `arrow_shaft_tile_red_docu` + `arrow_head_red_docu` | 타일 512 주기 · 몸통 80px | 90° | 타일 [0,256] / 촉 [32,256] |
| 화살표 파랑 | `arrow_shaft_tile_blue_docu` + `arrow_head_blue_docu` | 동일 | 90° | 동일 |
| 컷아웃 | `cutout_burj_khalifa_docu` · `cutout_eiffel_tower_docu` · `cutout_statue_liberty_docu` · `cutout_football_pitch_docu` | 정면 실루엣 | front elevation | [256,488] |

### 폭발·연기 시퀀스는 어떻게 만들었나 (`docu_fx.py`)

`images` 로 8프레임을 각각 뽑으면 같은 연기가 프레임마다 다른 모양이 되어 0.4초 스트립에서
깜빡인다. 세트당 **키프레임 2장**(불꽃 / 연기 상태)만 실사로 뽑고, 그 한 장을 극좌표 난류장으로
방사 팽창(k)·소용돌이·fBm 변위로 밀어 프레임을 만든다. 알파는 점화→팽창→소멸 곡선으로 깎고,
마지막 구간은 캔버스 고정 저주파 장으로 패치 단위 소멸을 준다.

- `fx_clean()` — 마젠타 판 위의 **반투명 연기** 전용 매팅. `matte()` 만 쓰면 관측색(= a·연기 +
  (1−a)·키)이 살아남아 분홍 테가 남는다. ① 키 비율로 알파를 다시 조이고 ② 색상환 246~358°
  구간의 채도만 14%로 깎고 ③ 잔여 스필을 R·B에서 직접 빼고 ④ 투명 영역 RGB까지 물체색으로
  채운다(리사이즈 시 분홍 번짐 차단).
- `polish()` — 프레임 완성 후 한 번 더 색 정리(LANCZOS 링잉이 되살리는 옅은 분홍 제거)와
  가장자리 무채색 회색을 그 효과 자신의 평균 색조로 미세 기울임(탄색 지도 위에서 보라로 읽히는
  동시대비 제거).
- `manifest` 에는 대표 컷(`file` = poster, `poster_index`) + `frames[]` + `frame_count/fps/
  duration_ms/loop/seq` 를 함께 적는다. 스프라이트 한 장이 필요한 컷은 `file` 만 쓰면 된다.

### 화살표 이음매 0 (`docu_arrow.py`)

몸통은 **512px 주기 가로 타일**, 화살촉은 별도 스프라이트(밑변 중앙 pivot)다. 길이는
`docu_arrow.compose(key, repeats)` 로 늘린다(2·5·10배 접합 오차 0.000 실측).

- 원본 화살 몸통 한 구간을 512폭으로 맞추고 **길이 방향 밝기 경사를 제거**한다.
- 잘린 양끝 픽셀 차이 d 를 폭 전체에 선형 분배(`seam_offset`)해 `tile[W−1] = tile[0]` 로 만든다 —
  접합 픽셀 오차가 정확히 0 이 된다(실측 rgb/alpha Δ 0.000).
- 화살촉은 몸통보다 넓게 벌어진 원본 비율(1.70~1.88×)을 유지하고, 밑변이 몸통 단면을 덮어
  접합부 틈 0px. 명암은 몸통 끝 평균색에 자동 보정한다.

### 크기 컷아웃 실척 메타

AI 실루엣의 계단 픽셀을 외곽선 단순화 + 4× 슈퍼샘플로 다시 채워 정리하고, 무채색 다큐 톤으로
채웠다. 실척 비교용 필드:

| id | real_height_m | real_length_m | compare_axis | compare_size_m | ratio_vs_field | px_per_m |
|---|---|---|---|---|---|---|
| `cutout_burj_khalifa_docu` | 828 | — | height | 828 | 7.886 | 0.568 |
| `cutout_eiffel_tower_docu` | 330 | — | height | 330 | 3.143 | 1.424 |
| `cutout_statue_liberty_docu` | 93 | — | height | 93 | 0.886 | 5.054 |
| `cutout_football_pitch_docu` | 28 | 105 | length | 105 | 1.000 | 4.305 |

`scale_group = "size_compare"`. 같은 배율에 놓으려면 `공통 ppm ÷ px_per_m` 을 곱한다
(예: 1 m = 0.5px → 부르즈 ×0.88, 축구장 ×0.116). `ratio_vs_field` 는 FIFA 105 m 기준.
축구장은 길이:높이를 105:28 로 고정해 그렸고, 나머지는 높이가 실척 기준이다(폭은 AI 실루엣 비율).

### 시트

| 경로 | 내용 |
|---|---|
| `downloads/assets_docu_fx_pack_sheet.png` | 5세트 프레임 스트립(지도색) + 체크보드 대표컷 + 핀·점·화살표 + 컷아웃 4 + 동일 배율 비교 + QC |
| `downloads/assets_docu_arrow_tile_test.png` | 빨강·파랑 3×/6× 이어붙임 + 접합부·화살촉 1:1 확대 + 접합 오차 수치 |

## v2 보강 6군 (2026-11-26)

GGT 브리프(우선순위 1~6)를 한 번에 받아 만든 묶음. 생성 3모듈 + 검증 2모듈 + 시트 1모듈이고,
핀·점·메달리온은 **AI 생성이 아니라 벡터로 직접 그렸다**(색·꼭짓점·슬롯을 픽셀 단위로 보장해야
하는 물건이라 생성에 맡기면 규격이 흔들린다).

| 군 | id | 구성 | view | 비고 |
|---|---|---|---|---|
| 핀 (교체) | `marker_pin_red_docu` · `marker_pin_white_docu` | 192×300 · 꼭짓점 = foot | 90° | 액센트 빨강 (228,68,52) / 크림 (248,244,230), 그림자 없음 |
| 점 (교체) | `marker_dot_docu` | 105×105 원판 | 90° | 앵커 = 원판 하단, 베이크 그림자 제거 |
| 단기 항공기 | `unit_fighter_jet_docu` · `unit_tu95_bomber_docu` · `unit_flying_missile_single_docu` · `unit_fpv_drone_single_docu` | 470×332 · 464×470 · 420×212 · 233×260 | 90° 정수리 | 기수 +X, 편대 아님 |
| 현대 랜드마크 | `landmark_bab_el_mandeb_port_docu` · `landmark_pentagon_building_docu` · `landmark_kijongdong_village_docu` | 470×319 · 470×463 · 470×409 | 90° 정수리 | 항만·오각 관청·선전 마을 |
| Top-down 컷아웃 | `cutout_{burj_khalifa,eiffel_tower,statue_liberty,football_pitch}_topdown_docu` | 470×416 · 470×466 · 460×470 · 470×304 | 90° 평면 | `scale_group=size_compare` |
| 메달리온 빈 판 | `medallion_plate_red_docu` · `medallion_plate_blue_docu` | 329×443 | 정면(0°) | 팔각·헤어라인·이름 바·드롭섀도, 초상 슬롯 비움 |
| FX | `fx_flash_core_docu`(6f) · `fx_shock_ring_docu`(8f) · `fx_fireball_docu`(8f) · `fx_mushroom_small_docu`(8f) | 30프레임 | 90° | pivot [256,256] · 셰이크 없음 |

### 핀을 그린 이유

생성에 맡기면 액센트 색이 (228,68,52)에서 벗어나고 꼭짓점이 한 픽셀에 오지 않는다.
90° 지도 핀은 결국 평면 도형이므로 4× 슈퍼샘플 벡터로 그렸다 — 머리 원 + 접선 두 변의 물방울꼴,
위-왼쪽 주광의 세로 그라데이션, 안쪽 원판, 림 안쪽 소프트 오클루전. 그림자는 베이크하지 않고
(`base=0`) 지도 모듈이 타원 접지 그림자를 그린다.

*(v3에서 핀 실루엣이 물방울 → 90° 원판으로 바뀌었다 — 아래 [v3](#v3--coggnize-11-대조-업그레이드-2026-11-26) 참고.)*

점 마커는 원판 **하단**이 앵커다(브리프의 foot 규약). 원판을 좌표에 정확히 중심 두고 싶은 모듈은
`visual_center`(= [256, 488 − fit/2])를 쓰면 된다.

### 컷아웃의 px_per_m — 평면에서는 '발자국'이 기준이다

정면 컷아웃의 `px_per_m`은 높이로 나눴지만, 위에서 본 스프라이트에서 탑의 높이는 보이지 않는다.
그래서 v2 컷아웃은 **발자국(평면) 스팬**으로 나누고 `footprint_m`과 그 출처를 함께 적는다.

| id | footprint_m | 출처 | px_per_m |
|---|---|---|---|
| `cutout_burj_khalifa_topdown_docu` | 158.3 × 147.5 | OSM way 446646206 (탑+포디엄 외곽, 실측) | 2.969 |
| `cutout_eiffel_tower_topdown_docu` | 125 × 125 | toureiffel.paris — 기부 정사각 125 m | 3.760 |
| `cutout_statue_liberty_topdown_docu` | 96.5 × 96.1 | OSM way 32965412 (11각 성채 Fort Wood, 실측) | 4.767 |
| `cutout_football_pitch_topdown_docu` | 105 × 68 | FIFA 경기장 규격 | 4.476 |

`real_height_m`(828 / 330 / 93 / —)은 참고용으로 남기지만 `px_per_m`의 분모가 아니다.
부르즈 할리파는 **탑 자체의 기부 폭이 공식 자료에 수치로 공개돼 있지 않아**(SOM·공식 구조 기록은
3.7 m 래프트 두께와 12,500 m³ 콘크리트만 준다) OSM 건물 폴리곤 외곽을 실측해 썼다 — 이 값에는
포디엄이 포함된다. 탑만의 Y 평면 폭을 쓰려면 치수 도면이 필요하다.

### 정직하게 남긴 것

- **기존 96종은 여전히 3/4 부감 스프라이트다.** 이번 90° 작업은 신규 항목에만 적용했고,
  기존 유닛·랜드마크의 `view_deg`는 45(명목값, `view_note`에 "생성 당시 각도 미기록")로 적었다.
  90° 정수리로 다시 그리는 것은 별도 렌더 작업이다.
- `landmark_pentagon_building_docu`는 실물 펜타곤의 복제가 아닌 **익명의 오각 관청 매스**다(상표·로고 없음).
- `fx_mushroom_small_docu`는 v2까지 90° 평면 판독이었으나 **v3에서 3/4 원근(35°)으로 교체**했다(정직 메타).
  90° 도넛은 버섯구름으로 읽히지 않는다는 판단이다.
- `fx_shock_ring_docu`는 AI 프레임 없이 거리장으로 그렸다(반지름 ±2.2 % 극좌표 fBm 변조, 폭 10→2.4 px,
  알파 (1−p³)). `fx_flash_core_docu`도 같은 이유로 그렸다 — 빛은 매팅된 물체가 아니다.

### 모듈

| 경로 | 역할 |
|---|---|
| `../docu_pack6.py` | 핀·점·메달리온 드로잉 + 항공기·랜드마크·컷아웃 생성·배치 (`--gen` / `--check` / `--id`) |
| `../docu_fx_blast.py` | FX 4세트 (flash·ring 드로잉, fireball·mushroom 합성) |
| `../docu_align.py` | 뱅크 전수 foot/피벗 정합 + 메타 재기입 + 고립 마젠타 잔점 제거 |
| `../docu_bank_qc.py` | 납품 계약 검증 게이트 (픽셀에서 다시 측정) |
| `../docu_pack6_sheet.py` | `downloads/assets_docu_v2_props_sheet.png` · `assets_docu_v2_fx_sheet.png` |

```bash
python3 docu_pack6.py --gen      # 결손 raw 만 생성
python3 docu_pack6.py            # matte → 배치 → manifest 병합
python3 docu_fx_blast.py         # FX 4세트 프레임 + manifest
python3 docu_align.py            # foot/pivot/view/use 전수 정합
python3 docu_bank_qc.py          # 계약 검증 (실패 시 exit 2)
python3 docu_pack6_sheet.py      # 검수 시트 2장
```

### 정합 규약 (v2에서 확정)

    foot = (잉크 bbox 중심 x, 마지막 잉크 행 + 1)  →  [256, 488]

- 픽셀 인덱스 487 행이 마지막 잉크면 그 스프라이트는 y = 488 선에 서 있다.
- 배치는 **정수 이동만** 한다(리샘플 없음) — 그래서 잉크 중심 x 오차는 최대 0.5 px이다.
- `qc.measured_foot_y` / `measured_foot_x` / `center_err_px` / `ground_hint_y`(질량 기반 옛 접지선)를
  함께 적는다. `pivot_mode`는 `foot`(기본) · `left-center`/`base-center`(화살표) · `center`(FX)뿐이다.
- 2026-11-26 이전 매니페스트는 `docu_assets.build()`의 질량 기반 ground line과 알파 하단이 섞여 있었다
  (예: `unit_persia_docu` foot=[256,425], 실제 알파 하단 487). 이제 정의는 하나다.


## v3 — Coggnize 1:1 대조 업그레이드 (2026-11-26)

레퍼런스: `@coggnize` 「Japan Surrendered For Something Far More Terrifying Than Nukes!」 실제 재생 프레임
(1:00 히로시마·나가사키 지도 폭발, 0:16 항모, 0:31·0:41 메달리온·금지 표지) + `ggt_template/QA/refs/ref4_dive_t8.50.jpg`.
캡처본은 `downloads/coggnize_ref_*.png` 에 남겼다.

### 왜 다시 그렸나

v2 FX 는 **AI 키프레임 1장을 극좌표로 늘린** 것이라, 프레임이 커져도 실루엣·내부 텍스처가 그대로였다
(같은 콜리플라워 테두리가 확대될 뿐). Coggnize 프레임과 나란히 놓으면 구조가 다르다:

| 층 | Coggnize | v2 | v3 |
|---|---|---|---|
| 바닥 그을음 | 폭발 아래 지도가 검붉게 죽는다 | 없음 (밝은 지도 위에 얹힘) | `scorch` 층 (alpha 0.36~0.46, 얼룩 윤곽) |
| 방사 섬유 | 각도마다 길이가 다른 흰 연기 줄기 | 원 하나 / 흐린 원판 | `streak_profile` 340~760가닥 + 각도별 reach |
| 화구 | 크림 심 + 호박 덩어리 + 짙은 균열 | 대칭 카툰 불꽃 스티커 | 6단 온도 램프 + domain warp + crack/plate |
| 잔광 | 폭발이 지도를 밝힌다 | 없음 | `add_light` 글로우 (화구 위 마스킹) |
| 연기 | 불이 죽은 뒤에도 계속 퍼진다 | 회색 덩어리가 사라짐 | billow smoke 2겹 + 풍하 드리프트 |

### 무엇이 바뀌었나

| id | 프레임 | view | 변경점 |
|---|---|---|---|
| `fx_explosion_small_docu` | 8 → **10f** 12fps | 90° | 절차 생성 (그을음·섬유·화구·연기) |
| `fx_explosion_medium_docu` | 8 → **12f** | 90° | 동일, 잔연 longer |
| `fx_explosion_large_docu` | 10 → **14f** | 90° | 넓은 그을음 + 가장 긴 잔연 |
| `fx_fireball_docu` | 8f | 90° | 근접 화구 — 크림 패치 + 녹는 테두리 |
| `fx_flash_core_docu` | 6f | 90° | 별 플레어 제거 → 부드러운 번짐 + 바닥 광 |
| `fx_shock_ring_docu` | 8f | 90° | 가는 와이어 원 → 폭 있는 먼지 띠(gaussian band) |
| `fx_smoke_oil_docu` | 8 → **12f** 10fps | 90° | 두 겹 billow + 풍하 드리프트 |
| `fx_smoke_dust_docu` | 8 → **12f** | 90° | 옅은 회백 연기 |
| `fx_mushroom_small_docu` | 8 → **12f** | **3/4 35°** | 90° 도넛 → 기둥·캡·지면 링·그림자 (`map_ok: false`) |

프롭:
- `marker_pin_*` — 물방울(옆모습) → **90° 원판 압정**: 돔 셰이딩, 금속 칼라 링, 가운데 바늘 점.
  앵커 규약은 `marker_dot_docu` 와 같다(원판 **하단** = foot 488, `visual_center` = [256, 488−fit/2]).
- `medallion_plate_*` — 2px 짙은 테 + 크림 명판 바 + 중성 리세스 슬롯(Coggnize 판 톤).
- 항공기·랜드마크·컷아웃 — `_surface_finish`: 대비 +10 %, 상단광, 테두리 AO, 마젠타 잔여 정리,
  옅은 잔여 알파(< 0.12) 0 처리(지도 위 사각 베일 제거).

### 모듈

| 경로 | 역할 |
|---|---|
| `../docu_fx2.py` | **FX v3 엔진 + 9세트 빌더** (`--id` / `--check`). 프레임의 유일한 소유자 |
| `../docu_fx2_test.py` | 실제 지형 플레이트 위 모션 테스트 → `downloads/assets_docu_v3_fx_test.mp4` + 0.25 s 스트립 |
| `../docu_fx2_sheet.py` | `assets_docu_v3_fx_sheet.png` · `assets_docu_v3_props_sheet.png` · `assets_docu_coggnize_compare_sheet.png` |
| `../docu_fx.py` · `../docu_fx_blast.py` | v2 경로. **v3가 소유한 세트는 건너뛴다**(회귀 방지 가드) |

```bash
python3 docu_fx2.py                 # 9세트 전부 재생성 + manifest 병합
python3 docu_fx2.py --id fx_explosion_medium_docu
python3 docu_fx2.py --check
python3 docu_fx2_test.py            # MP4 + 밀집 스트립
python3 docu_fx2_sheet.py           # 시트 3종
python3 docu_bank_qc.py --quiet     # 116종 0 실패
```

### 남은 갭 (정직하게)

- Coggnize 의 흰 섬유 띠는 **더 불투명하고 날카롭다**. v3 는 반투명 층이라 붉은 영토 위에서
  분홍빛으로 뜬다(비교 시트 ①의 3·4번 컷). 실사 클로즈업 컷에는 아직 한 단계 부족하다.
- 화구 내부의 크림 패치·균열은 512 정지 프레임에서는 보이지만, 지도 위 300~500 px 로 줄면 뭉개진다.
- `fx_mushroom_small_docu` 는 3/4 원근이라 **90° 순수 지도형 컷에는 쓰지 않는다**(`map_ok: false`).
- v3 는 전부 드로잉이라 AI 키프레임이 없다 — `raw` 필드는 `null`, `source` 에 절차 생성이라고 적었다.


## v4 — 시간축 실측 + 모듈화 + 필수 프롭 6종 (2026-11-26)

v3 는 형태는 맞췄지만 **초 단위 시간축이 추정**이었고, Grok 봇이 어떤 세트를 쓸지 고르는
규칙이 문서에만 있었다. v4 는 셋을 끝낸다: ① 실제 영상 프레임 스텝 실측 ② 선택 헬퍼 모듈화
③ 홍해·현대 지정학에 실제로 빠져 있던 프롭.

### ① 실측 — Coggnize 0:58~1:04 를 30 fps 로 한 프레임씩

플레이어를 멈추고 `currentTime` 을 1/30 초씩 옮겨 **화구 마스크의 면적·반경·중심색**을
매 프레임 쟀다(브라우저 캔버스 → 픽셀 통계). 소스는 30 fps(프레임 간격 0.0333 s)이고
팝은 60.45 s, 최대 반경은 +0.80 s, 컷은 +2.05 s.

| 시각(팝 후) | 화구 반경 / 최대 | 중심색 | 관찰 |
|---|---|---|---|
| +0.00 s | 0.31 | 254,196,139 | **섬광 프레임 없음** — 첫 프레임부터 이미 크림 덩어리 |
| +0.07 s | 0.37 | 254,190,131 | 솜다발 링이 함께 나타난다 |
| +0.18 s | 0.54 | 253,196,131 | |
| +0.38 s | 0.79 | 251,182,118 | |
| +0.52 s | 0.94 | 250,175,102 | |
| +0.80 s | **1.00** | 249,162,79 | 최대 반경 |
| +1.25 s | 0.98 | 247,157,71 | 크러스트가 짙어지고 균열이 벌어진다 |
| +1.65 s | 0.95 | 245,148,56 | |
| +2.05 s | — | 242,142,47 | 카메라 줌아웃과 함께 **컷** — 알파 페이드 없음 |

- **연기 전환 없음**: 폭발이 죽어 연기가 되는 구간이 없다. 마지막까지 불덩어리이고 그대로 잘린다.
- **그을음**: 화구를 감싸는 얇고 짙은 고리(0.40~0.60 R)만 남고, 넓은 갈색 구름은 없다.
- 이 실측값이 `docu_fx2._EXPAND` · `_COOL` 표에 그대로 들어가고, 프레임 번호가 아니라
  **팝 후 경과 초**로 성장·냉각을 계산한다(`expand_curve` / `cool_curve`).

### ② 무엇이 바뀌었나

| id | 프레임 | fps | duration | 변경 |
|---|---|---|---|---|
| `fx_explosion_small_docu` | 16f | 12 | 1330 ms | 꽃잎 화구 + 근흑 크러스트 + 솜뭉치 링, 연기 0 |
| `fx_explosion_medium_docu` | 24f | 12 | **2000 ms** | 실측 0.80 s 팽창 · 2.0 s 냉각 유지 · 컷 |
| `fx_explosion_large_docu` | 26f | 12 | 2170 ms | 가장 넓은 솜 반경 + 긴 냉각 |
| `fx_explosion_cinematic_docu` | 24f | 12 | 2000 ms | **대안 변형** — 그을음·발광 강화(교체 아님) |
| `fx_fireball_docu` | 16f | 12 | 1330 ms | 근접용 — 화구 1.14배 |
| `fx_debris_spark_docu` | 10f | 15 | 667 ms | **대안 변형** — 섬광 + 방사 스파크 + 파편 |

그리기 방식이 바뀐 곳:
- `layer_fire` — 구형 셰이딩 폐기. **꽃잎(로브) 덩어리**를 각도 프로파일로 그리고 골은 비워
  크러스트가 드러나게 했다(실측 3× 확대에서 보이던 짙은 균열). 화구 반경 0.40 R · 크러스트 0.40~0.60 R.
- `layer_spray` — 테이퍼 바늘 → **둥근 솜뭉치(puff) 다발** 세 겹(0.42~1.00 R) + 가는 털.
  spoke 34/42/26, 모서리는 위-왼쪽 밝고 아래-오른쪽 회색(실측 232~255 아이보리).
- `layer_soot_ring` — 새 층. 화구에 밀착한 짙은 적갈색 고리(0.34~0.70 R). 넓은 갈색 그을음
  구름(`layer_scorch`)은 폭발 세트에서 기본 0 이다.
- `compose_blast` 기본값 — `smoke_dens=0`, `scorch=0`, `ember=False`: 원본에 없는 것을 얹지 않는다.

### ③ 신규 프롭 6종 (Red Sea · 현대 지정학)

| id | 종류 | view | pivot | 왜 필요했나 |
|---|---|---|---|---|
| `badge_warning_ring_docu` | marker | 90° | center | 통항 금지·봉쇄 표식 — 뱅크에 금지/경고 기호가 아예 없었다 |
| `marker_target_ring_docu` | marker | 90° | center | 표적 지정 리티클 — 핀으로는 '조준'을 표현할 수 없다 |
| `unit_oil_tanker_topdown_docu` | naval_trade | 90° | foot | 기존 VLCC 는 3/4 뿐 — 90° 평면 지도에 세울 수 없었다 |
| `unit_container_ship_topdown_docu` | naval_trade | 90° | foot | 홍해 우회·공급망 차단 컷 |
| `unit_sam_battery_topdown_docu` | military | 90° | foot | 방공망 전개도 (기존 3/4) |
| `unit_radar_site_topdown_docu` | military | 90° | foot | 조기경보·탐지 (기존 3/4) |

배지·조준 링은 **벡터로 그렸다**(`docu_pack7.py`, 4× 슈퍼샘플). 반지름과 45° 슬래시가
정확해야 어떤 크기로 줄여도 기호로 읽히기 때문이다. 함정·방공 4종은 AI 생성 후
`matte → defringe → _surface_finish` 로 다큐 톤을 입혔다.

### ④ `docu_selector.py` — Grok 봇이 import 해서 쓰는 0토큰 선택기

`assets_docu/` 안에 있고 `manifest.json` 만 읽는다(모델 호출·토큰 0). 렌더러/플래너는
자기 모듈에서 그대로 import 해 id 하드코딩을 없앤다.

```python
from docu_selector import select_fx, select_sequence, select_prop, plan, selftest

hit = select_fx("airstrike", scale="medium", map_bg="red")
# id, frames(24개 파일), fps 12, duration_ms 2000, hold_from_frame 10,
# pivot [256,256], anchor 'center', draw_px 336, timeline{...}, why

for it in select_sequence("airstrike", "large", with_flash=True, with_ring=True):
    ...   # 그리는 순서: 섬광 → 폭발 → 압력 링

p = select_prop("oil tanker", view="top-down")
box = plan(hit, x=640, y=820, map_zoom=1.0)   # 화면 좌상단·크기까지 계산
selftest()                                     # manifest·실파일 전수 검증
```

**선택 규칙** (`FX_TABLE` · `PROP_RULES` 에 그대로 적혀 있다):

| 입력 | 선택 |
|---|---|
| event `airstrike`/`bombing`/`shelling`/`missile_hit`/`naval_hit` | small→`fx_explosion_small` · medium→`_medium` · large→`_large` |
| event `close_up` | `fx_fireball_docu` (화구가 주인공인 클로즈 컷) |
| event `impact` | `fx_debris_spark_docu` (폭발 직후 파편) |
| event `ignition` / `pressure_wave` | `fx_flash_core` / `fx_shock_ring` — **원본에는 없으니 연출용으로만** |
| event `oil_fire` / `collapse` / `nuke` | `fx_smoke_oil` / `fx_smoke_dust` / `fx_mushroom_small` |
| `scale` | small ≤140 px · medium ≤300 px · large >300 px (숫자를 넣으면 자동 환산) |
| `map_bg='bright'` (위성·사막) | blast 계열이면 `fx_explosion_cinematic_docu` (대비 +45 %) |
| `map_bg='dark'` / `'red'` | 기본 세트 — 실측 붉은 영토(176,34,28) 위에서도 크림 화구가 읽힌다 |
| 프롭 질의 | `tanker`→90° 유조선 · `container`→90° 컨테이너선 · `sam`→방공 포대 · `radar`→레이더 · `warning`→금지 배지 · `target`→조준 링 |

`selftest()` 는 12 이벤트 × 3 규모 × 3 지도밝기 = 108 조합 + 프롭 규칙 19개를 돌려
**id 실재 · fps/duration_ms/pivot 일치 · 프레임 파일 실재 · hold 인덱스 · plan 기하**를 확인한다.

### 모듈

| 경로 | 역할 |
|---|---|
| `../docu_fx2.py` | FX v4 엔진 + 11세트 (실측 시간축 소유) |
| `../docu_pack7.py` | 신규 프롭 6종 (벡터 2 + AI 4) |
| `docu_selector.py` | **Grok 봇용 선택 헬퍼** (`--test` 로 자체 검증) |
| `../docu_bank_qc.py` | 뱅크 QC 게이트 (124종) |
| `../docu_fx2_sheet.py` | FX·프롭·비교 시트 3종 |
| `../docu_fx2_test.py` | 지도 위 8초 모션 테스트 MP4 + 0.25 s 스트립 |

```bash
python3 docu_fx2.py                    # 11세트 재생성 + manifest 병합
python3 docu_pack7.py                  # 신규 프롭 6종
python3 docu_fx2_test.py                # downloads/assets_docu_v4_fx_test.mp4 + _strip.png
python3 docu_fx2_sheet.py               # v4 시트 3종
python3 docu_bank_qc.py --quiet         # 124종 0 실패
python3 assets_docu/docu_selector.py --test   # 선택기 0 실패
```

### 남은 갭 (정직하게)

- 솜뭉치는 원본의 **털 결**보다 성기다: 원본은 가는 실오라기 + 회색 음영이 겹쳐 털처럼 보이는데,
  v4 는 원(둥근 덩어리)을 찍어 붙여 경계가 또렷하다. 실루엣·색·시간축은 맞았고 **미세 질감**에서 갈린다.
- 화구 내부 균열은 512 정지 프레임에서는 보이지만 지도 위 300~500 px 로 줄면 얕아진다.
- 원본 폭발은 **카메라 줌인과 함께** 커진다. v4 는 스프라이트 고유 시간축만 담았고
  줌은 렌더러 몫이다(`shake=False` 유지).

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

- `halo_ratio` 0.0000 (124/124), 모서리 알파 0, `base=0` 124/124
- 2026-11-26 v4: `docu_bank_qc.py` 게이트 통과 — **124종 0 실패 · 0 경고**. FX 11세트 프레임 전부 halo 0,
  신규 6종(배지·조준 링·90° 함정·방공) 전부 `512×512 RGBA` · corner alpha 0 · `halo_ratio 0.0000`.
  `pivot_mode "center"` 는 이제 **fx 와 marker(지도 오버레이)** 둘 다 허용한다 — 배지·조준 링은
  한 점을 가리키는 장치라 발밑(foot) 기준이 성립하지 않는다(`docu_bank_qc.check()` 참조).
- 2026-11-26 v2: `docu_bank_qc.py` 게이트 통과 — 116종 전 항목 `512×512 RGBA` · corner alpha 0 ·
  halo 0.0000 · foot 모드 103/103 `measured_foot_y=488` · 잉크 중심 x 오차 ≤ 0.5 px ·
  bbox/size/figure_h 재측정 일치 · FX 30프레임 전부 halo 0 · 밝은 마젠타 잔점 0
  (`out_docu/docu_bank_qc.json` · `docu_align_qc.json` · `docu_pack6_qc.json` · `docu_fx_blast_qc.json`)
- 2026-11-25 신규 16종: `halo_ratio` 0.0000 (시퀀스 42프레임 포함 58파일 전부),
  `key_max` ≤ 0.008(마젠타 성분 2 level 이하), `corner_alpha` 0.000, 화살표 접합 Δ 0.000 (2·5·10배),
  화살촉 접합 틈 0px — `out_docu/docu_fx_qc.json` · `docu_arrow_qc.json` · `docu_marker_cut_qc.json`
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


## v5 — 실사 마스터 합성 폭발 (2026-11-26)

v4.1 은 형태를 절차로 그렸기 때문에, 16× 로 확대하면 바깥 고리가 여전히 **민들레/성게 털**
(균일한 방사 실오라기)로 읽히고 화구가 **납작한 보로노이 판**으로 보였다. v5 는 그 두 층을
수학이 아니라 **실사 마스터 텍스처**로 바꾼다.

### 마스터 원판 (생성 · `generated`)

| 파일 | 무엇 | 출처 |
|---|---|---|
| `fx/masters/master_fire.png` | 90° 탑다운 용융 화구 (마토한 주황 덩어리, 크림 하이라이트, 짙은 골) | 이 워크스페이스에서 image model 로 생성 (2026-11-26) |
| `fx/masters/master_smoke.png` | 90° 탑다운 흰 연기 고리 (쿠뮬러스 덩어리, 성긴 가장자리) | 위와 같음 |
| `fx/masters/master_fur.png` | 방사 섬유 결 (고리 안쪽 털 질감) | 위와 같음 |

- 라이선스: **Generated for this workspace — no third-party asset licence.** 원판을 저장소에
  함께 커밋했으므로 외부 서비스 없이 `python3 docu_fx2.py` 만으로 재생성된다.
- 레퍼런스 영상(`@coggnize`)의 프레임 픽셀은 **쓰지 않는다**. 마스터는 새로 생성했고,
  레퍼런스에서는 **색 분포·비율·시간축만 실측**해 상수로 옮겼다.

### 합성 방식 (`docu_fx2.py`)

1. **음영만 받는다** — 마스터는 luma 음영 필드로만 쓰고, 색은 실측 팔레트로 다시 입힌다.
   `FIRE_QS`/`FIRE_COLS` = Coggnize t60.90 화구 중심 r<1.05R 의 **휘도 분위수별 평균색**
   (0% (131,56,49) … 50% (247,175,108) … 100% (251,205,160)). 분위 전이(quantile transfer)라
   화구 색 분포가 원본과 같아진다.
2. **연기 고리** — `master_smoke` 를 1.0~2.1 Rf 로 반경 재배치하고 `master_fur` 로 결을 얹는다.
   안쪽은 이어지고 바깥으로 갈수록 섬유 틈으로 끊긴다(실측 고리의 성김).
3. **크러스트 테** — 화구 실루엣 바깥 2~5 px 에 들쭉날쭉한 近黑 띠를 따로 그린다. 흰 연기와
   화구가 칼로 자른 듯 맞닿던 v4 의 경계가 '눌러앉은 탄 자국'이 된다.
4. **시간축** — 실측 팽창 곡선(0.00 s 0.31 → +0.80 s 1.00)을 **전체 반경**에 적용해 작게
   터져 커지고, 냉각 곡선이 화구를 짙은 주황으로 끌어내린다. 알파 페이드는 0(컷).
5. **블룸** — 화구 빛이 연기로 번지는 가산광. 화구 픽셀은 건드리지 않는다.

### 검증

- `docu_fx2.py --check` 11세트 전부 `halo 0.0000 · key_max ≤ 0.0196`
- `docu_bank_qc.py` **124 assets · failures 0 · warnings 0**
- `docu_selector.py --test` 124 assets · events 12 · failures 0 / `docu_pack7.py --check` 6 checked
- 마스터 원판 포함 재생성: `python3 docu_fx2.py` (약 2분, 마스터 3장을 읽는다)
- 대조 시트: `downloads/assets_docu_coggnize_compare_sheet.png` (①실제 0.15 s ↔ ②v5 동일 시간축
  ③구조 ④남은 갭)

### 남은 갭 (정직하게)

- 원본은 720p 영상 압축이라 고리가 더 뭉개지고, 화구 덩이는 원본 쪽이 조금 더 크고 평평하다.
  v5 는 마스터의 셀 결이 살아 있어 확대하면 화구가 조금 더 **알갱이처럼** 보인다.
- 흰 고리의 불투명도는 원본보다 조금 높다(원본은 붉은 지도가 더 비친다).
- 실루엣·색 분포·시간축·크러스트 경계는 맞췄고, 남은 차이는 질감/해상도 차이다.


## 국기 3종 (Wikimedia public domain, 2026-11-25)

예멘·이란·이스라엘 국기를 공식 비율 그대로 512×512 RGBA 캔버스에 올렸다. 천의 하단이 foot `[256, 488]`, halo 0.

| id | 출처 | 라이선스 |
|---|---|---|
| `flag_yemen_docu` | [File:Flag_of_Yemen.svg](https://commons.wikimedia.org/wiki/File:Flag_of_Yemen.svg) | Public domain |
| `flag_iran_docu` | [File:Flag_of_Iran.svg](https://commons.wikimedia.org/wiki/File:Flag_of_Iran.svg) | Public domain |
| `flag_israel_docu` | [File:Flag_of_Israel.svg](https://commons.wikimedia.org/wiki/File:Flag_of_Israel.svg) | Public domain |

생성: `python3 make_docu_flags.py` (원본 SVG는 `assets_docu/raw/`). 이 3개는 PR #16 브랜치에서 추가했고 PR #17을 수정하지 않는다.
