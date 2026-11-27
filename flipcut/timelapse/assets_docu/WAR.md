# assets_docu — 전쟁 세트 (근세~현대전) 15종

2026-11-23. 성경 이후 근세 화약전 → 1·2차 세계대전 → 우크라이나·중동 현대전까지 덮는
다큐 실사 유닛 15종. 기존 `assets_docu` 27종 뱅크와 **같은 규약**을 쓰고, 매니페스트는
한 파일에 병합돼 있다. MP4 렌더·GitHub 푸시 없음.

## 규약 (기존 뱅크와 동일)

| 항목 | 값 |
|---|---|
| 캔버스 | 512×512 RGBA, 투명 배경 |
| 접지 | `foot` = 잉크의 마지막 질량 행, `anchor` = (256, 488) |
| 발판 | **0** — plinth·원형 링·기둥·받침대를 프롬프트에서 금지, QC로 확인 |
| 매팅 | `assets_civ/normalize.matte()` + `docu_war.defringe()` |
| QC | `halo_ratio 0.0000` · `corner_alpha 0` · `edge_key < 0.02` (15/15) |
| 사용 | `docu_sheet.unit(img, aid, lon, lat, h=84)` — 잉크 높이로 스케일, 타원 접지 그림자만 |

## 파일

| 경로 | 내용 |
|---|---|
| `unit_*_docu.png` / `marker_bunker_base_docu.png` | 정규화된 512 RGBA 스프라이트 15종 |
| `manifest.json` | 공용 매니페스트 (병합 저장 — 다른 작업의 엔트리를 지우지 않음) |
| `raw/*.png` | 마젠타 #FF00FF 생성 원판 |
| `../docu_war.py` | `WAR_SPECS` 15종 · 매팅/정규화/QC · 매니페스트 병합 |
| `../docu_war_catalog.py` | `downloads/flipcut_docu_war_assets_catalog_sheet.png` + 지도 접지 패널 |

## 재생성

```bash
cd work/timelapse
python3 docu_war.py                 # raw → 512 RGBA → manifest 병합 + QC (실패 시 exit 2)
python3 docu_war.py --id unit_x
python3 docu_war.py --check         # 쓰지 않고 QC만
python3 docu_war_catalog.py         # 카탈로그 시트 + out_docu/war_catalog_qc.json
```

생성 원판이 없으면 `docu_war.prompt_for(id)`의 프롬프트로 `images` 명령을 그대로 쓰면 된다
(`PROMPT_OVERRIDES`에 검열 회피 문구 2건이 들어 있다 — FPV 드론, 순항미사일).

## 수록 15종

| id | 이름 | 시대 | 분류 | size | figure_h |
|---|---|---|---|---|---|
| `unit_musketeer_line_docu` | 근세 전열보병(3인 대열) | earlymodern | military | 452×333 | 333 |
| `unit_field_cannon_docu` | 근세 야전 대포·포병(2인) | earlymodern | military | 470×278 | 278 |
| `unit_man_of_war_docu` | 3단 돛대 전열함 | earlymodern | naval | 470×385 | 385 |
| `unit_ww1_infantry_docu` | 1차대전 참호 보병(3인 대열) | worldwar | military | 452×237 | 237 |
| `unit_ww2_tank_docu` | 2차대전 중형전차(3량 종대) | worldwar | military | 470×370 | 370 |
| `unit_ww2_bomber_docu` | 2차대전 프로펠러 폭격기 편대(3기) | worldwar | air | 470×271 | 271 |
| `unit_battleship_ww2_docu` | 2차대전 전함·구축함 | worldwar | naval | 470×312 | 312 |
| `unit_submarine_docu` | 잠수함 수면 항주 | worldwar | naval | 470×263 | 263 |
| `unit_artillery_mlrs_docu` | 다연장로켓·자주포 | modern | military | 470×282 | 282 |
| `unit_missile_tel_docu` | 미사일 발사차량(TEL) | modern | military | 407×470 | 470 |
| `unit_fpv_drone_docu` | 전술·자폭 드론 편대(3기) | modern | air | 470×397 | 397 |
| `unit_sam_battery_docu` | 지대공 미사일 방공포대 | modern | military | 470×258 | 258 |
| `unit_amphibious_landing_docu` | 상륙정·상륙 보병 | modern | naval | 470×351 | 351 |
| `marker_bunker_base_docu` | 군사기지·지휘 벙커 | modern | marker | 460×344 | 344 |
| `unit_flying_missile_docu` | 순항·탄도 미사일 비행 편대(3기) | modern | air | 470×273 | 273 |

시대: 근세 3 · 세계대전 5 · 현대 7 / 분류: 군대 7 · 해군 4 · 공중 3 · 시설·표식 1

## 카탈로그 시트

`downloads/flipcut_docu_war_assets_catalog_sheet.png` — 2400×4614.
신규 15종(시대별 3블록) + 기존 뱅크 연결 10종(중세 기사·후사르·캐러벨 / 현대 보병·기갑·
전투기·공격헬기·항모·방공레이더·무인 정찰기) + 지도 접지 패널(1080×1920 원본 + 1:1 크롭 2)
+ 알파 QC 스트립. QC: 텍스트 항목 134개 겹침 0 · 프레임 이탈 0 · 데모 스프라이트 11점 교차 0.
