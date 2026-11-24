# assets_docu — 과거·현대 팩 (컷인 배경 4 + 현대 공백 에셋 3)

2026-11-23. 3대 재생목록(**성경 / 그 이후 과거 / 현대**) 중 과거 전쟁과 현대 지정학·테크를
덮는 팩. `docu_modern_war_pack.py` 하나가 배경과 유닛을 같이 다룬다.
**MP4 렌더·GitHub 푸시 없음.** 유닛 뱅크 74 → **77종**, 배경 6 → **10장**.

## 왜 이 팩인가

- `scenarios/README.md`의 남은 빈 컷 4개 중 3개가 대만 반도체 데이터 컷이었고, 사유가
  "반도체 팹·웨이퍼 스프라이트가 없다"였다(`unit_fill.GAPS`). 이 3종이 그 자리다.
- 컷인 배경 뱅크 6장은 성경(고대·광야·폐허)과 현대 회담실뿐이라, 중세·근세 전장과
  2차대전 상륙 해변, 현대 클린룸·항만에는 빈 무대가 없었다.

## 규약 (기존 뱅크와 동일)

| 항목 | 값 |
|---|---|
| 유닛 캔버스 | 512×512 RGBA · 접지 앵커 (256, 488) · `base=0` |
| 유닛 QC | `halo_ratio 0.0000` · `corner_alpha 0` · `edge_key < 0.02` (3/3) |
| 배경 | 1080×1920 RGB · 9:16 · `y≥1580` 장면 요소 0 (2줄 자막 안전대) |
| 배경 QC | 인물·글자·배 0 (육안 판정) · 자막 스크림 후 대비 4.5:1 이상 (4/4) |
| 매팅 | `assets_civ/normalize.matte()` + `docu_war.defringe()` |
| 그레이드 | `docu_backdrops.grade()` — chroma 0.44~0.52, gentle S, soft vignette |

## 수록

### 컷인 배경 4종 (`assets_docu/backdrops/`)

| id | 이름 | stage y | horizon y | sub scrim | 쓰는 장면 |
|---|---|---|---|---|---|
| `bg_medieval_battlefield` | 안개 낀 중세·근대 평원 전장 | 1450 | 980 | 70 | 진군·대치·패주 — 기사·후사르·전열보병·야전포 |
| `bg_ww2_landing_beach` | 2차대전 상륙 해변과 콘크리트 방벽 | 1520 | 760 | 95 | 상륙전 — 상륙정·보병·전차 |
| `bg_semiconductor_fab` | 현대 반도체 클린룸 내부 | 1470 | 880 | 220 | 클린룸 브리핑 — EUV·웨이퍼·기술자 |
| `bg_modern_strait_port` | 황혼의 컨테이너 항만과 좁은 해협(항공 부감) | 1400 | 110 | 70 | 해협·공급망 — 유조선·LNG선·컨테이너선 |

- 셋은 수평 시점(인물·지상 유닛용), `bg_modern_strait_port`만 **항공 부감(≈70°)**이다.
  배경의 카메라 각도가 유닛 스프라이트의 3/4 부감과 맞아야 배가 물에 얹힌다(아래 참조).
- `bg_semiconductor_fab`의 `sub_scrim 220`은 에폭시 바닥이 밝아서다. 자막대가 어두워지는 대신
  크림 자막 대비가 5.5:1을 넘는다. 다른 배경은 70~95.

### 현대 공백 유닛 3종 (`assets_docu/`)

| id | 이름 | era·category | size | figure_h |
|---|---|---|---|---|
| `unit_euv_lithography_docu` | EUV 노광 장비·웨이퍼 모듈 | modern·tech | 470×331 | 331 |
| `unit_semiconductor_fab_docu` | 현대 반도체 팹 클린룸 단지 | modern·tech | 470×276 | 276 |
| `unit_cyber_server_docu` | 데이터센터 서버랙·사이버 노드 | modern·tech | 279×470 | 470 |

- `category: "tech"`는 이 팩에서 새로 만든 분류다(군대·해상·민간·랜드마크 어디에도 안 맞는다).
- EUV 장비는 **콘솔·웨이퍼 카트까지 한 덩어리**로 그렸다. 클린룸 컷에서 인물 옆에 세우면
  장비 몸체가 인물의 2배가 넘는다(컷 01: 인물 300px · 장비 470px). 그보다 작게 얹으면 미니어처처럼 보인다.
- 서버랙은 **열린 앞 프레임**으로 그렸다. 문을 닫으면 512px에서 그냥 검은 상자가 된다.
  배경(마젠타)이 메시 구멍으로 비쳐 매팅 뒤 구멍이 투명해지는데, 실제 메시 도어와 같은 결과다.

## 배가 물에 뜨는 문제 — 이 팩에서 확인한 것

`assets_docu`의 선박은 전부 **3/4 부감(지도 문법)** 이다. 수평 시점 바다·항만 배경에 얹으면
배가 물 위에 떠 있는 것처럼 보인다(2026-11-23 `bg_stormy_sea`에서 이미 보류했던 문제).
이번에 항만 배경을 5번 뽑아 확인한 결과:

| 후보 | 카메라 | 결과 |
|---|---|---|
| v1·v2 | 수평 시점 부두 | 크레인·부두는 좋지만 배가 **뜬 것처럼** 보여 폐기 |
| v3 | 70° 부감(우측 끝 배 잘라냄) | 배는 얹히나 하늘이 넓어 해협이 강처럼 읽힘 |
| v4 | 거의 직하 부감 | 배는 잘 맞으나 부두가 화면 절반을 먹음 |
| **v5 (채택)** | 70° 부감, 부두가 대각선 | 수면이 넓고 배가 자연스럽게 앉는다 |

채택본에서도 스프라이트가 스튜디오 광으로 그려져 있어 그대로 얹으면 뜬다. `place_water_ship()`이
5단으로 처리한다: ① 채도·톤 감쇠(0.52 / 0.80) ② 선체 하단 30% 암부 ③ 선체 폭에 붙인 접지 그림자
④ 수면이 선체 하단 16px를 덮게 ⑤ 선수 물보라 + 선미 항적.
**근경 대형 배는 이 방법으로도 어색하다** — 그런 컷에는 수평 시점 선박 스프라이트가 따로 필요하다.

## 파일

| 경로 | 내용 |
|---|---|
| `assets_docu/backdrops/bg_{medieval_battlefield,ww2_landing_beach,semiconductor_fab,modern_strait_port}.png` | 정규화 배경 4장 |
| `assets_docu/backdrops/raw/*.png` | 생성 원판. `bg_modern_strait_port_v1~v5.png`는 시점 후보 기록 |
| `assets_docu/{unit_euv_lithography,unit_semiconductor_fab,unit_cyber_server}_docu.png` | 정규화 스프라이트 3종 |
| `assets_docu/manifest.json` | 유닛 뱅크 — **쓰기 직전 재읽기 후 id 병합**, 77종 |
| `assets_docu/backdrops_manifest.json` | 배경 뱅크 — id 병합, 10장 (기존 6장 보존) |
| `../docu_modern_war_pack.py` | SPECS·생성·정규화·QC·시트 |
| `../out_docu/modern_war_pack_qc.json` | 알파·자막대·합성 기하 QC |
| `/workspace/downloads/flipcut_modern_war_pack_sheet.png` | 검증 시트 3480×5651 |

## 재생성

```bash
cd work/timelapse
python3 docu_modern_war_pack.py --gen          # raw 결손분만 images 생성 (--id로 한 장)
python3 docu_modern_war_pack.py                # raw → 정규화 → manifest 병합 + QC
python3 docu_modern_war_pack.py --check        # QC만 (쓰기 없음, 실패 시 exit 2)
python3 docu_modern_war_pack.py --sheet        # downloads/flipcut_modern_war_pack_sheet.png
```

- `--gen`은 `images`를 부를 때 **절대경로**를 넘긴다. 상대경로를 주면 워크스페이스 루트
  (`/workspace/assets_docu/raw/`)에 저장된다.
- `docu_backdrops.py`는 이 팩 이전에 SPECS 6종만으로 manifest를 **덮어썼다**. 2026-11-23에
  "SPECS에 없는 id는 보존" 병합으로 고쳤다(`build()`의 `keep`). 시트는 6종 고정 레이아웃이라
  SPECS id만 그린다. 이 조치가 없으면 `python3 docu_backdrops.py` 한 번에 이 팩의 4장이 사라진다.

## 시트 (`flipcut_modern_war_pack_sheet.png`)

- A. 배경 4장 카드 (9:16) — stage/horizon/스크림·인물·글자 QC 문구
- B. 유닛 3종 카드 (512 원판, 접지 그림자)
- C. 합성 예시 2컷 (1080×1920 그대로)
  - CUT 01 `bg_semiconductor_fab` + `char_engineer_analyst_docu`(300px) + `unit_euv_lithography_docu`(470px)
  - CUT 02 `bg_modern_strait_port` + `unit_oil_tanker_docu`(300px, 수면 5단 접지)
- D. QC — 체커보드 위 알파 확대 3종(halo·corner·edge_key) + 배경 하단 밴드 4종 대비
- QC: 텍스트 겹침 **0** · 프레임 이탈 **0** · 유닛 발끝 < 1580 · 자막 박스 안전대 안

## 남은 것

- **시나리오 매핑**: `unit_fill.GAPS`의 대만 3컷(92% SUB-10NM / TSMC 70.2% / 74% BELOW 7NM)은
  이제 채울 수 있다. `FILL`에 한 줄씩 추가하고 `GAPS`에서 빼면 되지만, 이 팩은 에셋·시트까지만
  했고 시나리오 JSON은 건드리지 않았다(다른 작업이 같은 파일을 쓰고 있어 겹침을 피했다).
- **수평 시점 선박 스프라이트**(측면 뷰 유조선·LNG선·컨테이너선): 있으면 수평 시점 바다·항만
  배경이 살아난다. 지금은 항공 부감 배경에서만 배가 자연스럽다.
- `bg_modern_strait_port`는 사람 스케일 컷에 쓰지 않는다(1.75m 인물이 12px이 된다).
  인물이 서는 현대 컷은 `bg_modern_war_room`·`bg_semiconductor_fab`를 쓴다.
