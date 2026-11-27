# FlipCut · Civilization(Civ) 스타일 인맵 모듈

2026-11-22 시안. 정적 시트만 — MP4 렌더·GitHub 푸시 없음.

## 산출물

| 경로 | 내용 |
|---|---|
| `downloads/flipcut_civ_style_sheet.png` | 2960×2530 컨택트 시트 (4컷 9:16 + 1:1 디테일 4종) |
| `work/timelapse/out_bible/civ_cut1..4.png` | 1620×2880 (1080×1920 @1.5x) 컷 원본 |
| `work/timelapse/out_bible/civ_cut*.json` | 컷별 QC 레코드(텍스트/배너/유닛 rect · overlaps) |

## 재생성

```bash
cd work/timelapse
python3 civ_sheet.py cut 1        # 컷 하나
python3 civ_sheet.py sheet        # 시트 전체 (컷 4개 + 디테일)
```

## 모듈

`civ_sheet.py` — 지도 위 전략 테이블톱 레이어

- `territory(img, base, cam, geom, key, alpha=…)` — 반투명 영토 워시(지형 relief 유지) +
  내부 글로우 + 외곽 소프트 글로우 + 진한 밑선 + 발광 리본(br 7.4px) + 크림 헤어라인(1.2px).
- `banner(img, cam, lon, lat, text, accent, capital, below, dx, icon)` — 다크 슬레이트
  시티 배너(팩션 스트라이프 + 캐피털 별/교회 십자 + 리더선 + 포인터 + 그림자).
- `unit(img, cam, kind, lon, lat, accent, scale, phase, ring, pennant, deep, wash)` —
  경사 팩션 링(그라데이션 디스크 + 브라이트 림 + 접지 그림자) 위에 3D 셰이드 스프라이트.
- `route(...)` — 골드 이동 벡터(글로우 + 다크 아웃라인 + 쉐브론 + 화살촉).
- `beacon(...)` — 교회 비컨(골드 광환 3단 + 십자 디스크 + 십자 아이콘 배너).
- `header(...)` — Cinzel 올캡 제목/연도/골드 서브캡션. 다크 필 박스 없음.
  `header_fog()`가 지도를 상단 밴드로 페이드시켜 제목 대비를 확보.
- `timeline(...)` — 1500 BC — AD 100 슬림 연대 레일 + 연도 다이아몬드.

`civ_sheet_build.py` — 시트 합성(컷 썸네일 680×1209, 1:1 디테일 크롭, 유닛 킷).

## 디자인 토큰

- 팔레트: `assyria (86,104,124)/(152,194,232)` · `babylon (54,74,140)/(126,170,248)` ·
  `persia (104,46,80)/(128,46,78)` · `rome (112,66,58)/(172,94,78)`
- 타이포: Cinzel Bold(제목·배너·지역명), PlayfairDisplay Italic(바다/지형 라벨),
  NotoSansKR(시트 캡션).
- 유닛 스프라이트: `stylegen/g_<kind>.png` (동판화 스타일, 마젠타 키 매트).
  `g_merchant_land.png`는 이번에 `images`로 1회 생성.

## 데이터

- 베이스맵: `data/bible_s2_z7.jpg`(S2 광역), `data/bible_med_z8.jpg`(지중해 MED).
- 영토: Cliopatria/Seshat v0.21 (CC BY 4.0). `persia_539`는 레반트가 빠져 있어
  `babylon_586`과 union(바빌론 정복지 포함)으로 채웠다.
- QC: 4컷 모두 텍스트/배너/유닛 rect 교차 0, 프레임 이탈 0.

## 적용 범위(Scope) 3안 비교 시트 — 2026-11-23

같은 두 씬(722 BC 아시리아 침공 / 586 BC 바빌론 포위) 위에 Civ 레이어를 어디까지 얹을지 비교한 정지 시트.

| 경로 | 내용 |
|---|---|
| `downloads/flipcut_civ_scope_3way_sheet.png` | 3004×2400 비교 시트 — 열 3개(안1/안2/안3), 각 열에 9:16 컷 2장 + 1:1 디테일 1장 |
| `work/timelapse/out_bible/scope/o{1,2,3}_{A,B}.png` | 1620×2880 컷 원본 (A=722 BC, B=586 BC) |
| `work/timelapse/out_bible/civ_scope3_sheet_qc.json` | 시트 QC 레코드 (텍스트 교차·프레임 이탈·카드 클리핑) |
| `work/timelapse/out_bible/scope/o*_*.json` | 컷별 QC (오버랩·이탈·허용된 부착) |

재생성:

```bash
cd work/timelapse
python3 civ_scope3.py all      # 컷 6장 + 시트
python3 civ_scope3.py cut 3 A  # 한 컷만
```

3안 정의(`civ_scope3.py`)

- **안 1 하이브리드(추천)** — 위성 베이스맵 + `assets_civ` 피스 + `civ_sheet.banner` 시티 배너 + 발광 국경 리본.
- **안 2 최소 적용** — 피스만. 영토는 저채도 반투명 채움 + 얇은 크림 아웃라인(`plain_territory`), 지명은 배너 없이 세리프 캡스 + 점(`plain_label`).
- **안 3 풀 보드게임** — 안1 + 육각 타일 오버레이(`hex_grid`) + HP 바(`hp_bar`, 부대·피해 도시) + 선택 링(`selected_ring`) + 상단 자원 HUD / 하단 유닛·도시·END TURN HUD.

공통 고정: 위성 베이스맵, Cinzel 제목(`header`/`header_fog`), 하단 연대 레일(`timeline`), 이동 경로·지명·지형 라벨.

## 안 1 + 다큐 유닛 합본 시트 — 2026-11-23

안 1의 지도/UI 레이어는 그대로 두고 유닛만 `assets_docu`의 발판·기둥 없는 실사 스프라이트로
교체했을 때의 정지 비교 시트. 안 1 지도 톤과 다큐 유닛의 접지감이 같이 가는지 확인용.

| 경로 | 내용 |
|---|---|
| `downloads/flipcut_hybrid_a_docu_sheet.png` | 2200×3056 비교 시트 — 9:16 컷 4장(씬 2 × 피스/다큐), 1:1 디테일 4장, 와이드 1:1 디테일 2장, QC 수치 |
| `work/timelapse/out_bible/docu_hybrid/{A,B}_{piece,docu}.png` | 1620×2880 컷 원본 (piece는 안 1 원형과 픽셀 동일) |
| `work/timelapse/out_bible/docu_hybrid/*.json` | 컷별 QC (overlaps · off_frame · arrow_hits · docu 유닛/그림자 치수) |
| `work/timelapse/out_bible/civ_docu_sheet_qc.json` | 시트 QC (텍스트 겹침 · 프레임 이탈 · 마진 이탈) |

재생성:

```bash
cd work/timelapse
python3 civ_docu.py all      # 4컷 + 시트
python3 civ_docu.py cut A docu --h 132 --sat 0.72
```

`civ_docu.py` 모듈

- `scene(sc, mode)` — `mode="piece"`는 `civ_scope3.scene(1, sc)` 그대로, `mode="docu"`는 같은
  파이프라인(영토 워시 → 강 → 경로 → 유닛 → 전투 표식 → 배너 → 지명 → 헤더/연대 레일)에서
  유닛 함수만 `docu_unit`으로 교체. 배너·국경·헤더는 `civ_sheet.py` 함수를 손대지 않고 호출한다.
- `docu_unit(...)` — 잉크 bbox 크롭 → 인물 높이 132px(1080 기준)로 정규화 → 채도 0.72 · 콘트라스트 1.05
  톤 조정 → 발끝 접지점에 이중 그림자(반폭 0.46 소프트 타원 + 0.30 코어). 발판·기둥·깃대 없음.
  QC rect는 스프라이트 bbox와 그림자 타원을 합쳐서 텍스트 교차를 그림자까지 검사한다.
- QC: 컷별 요소 교차 0 · 프레임 이탈 0. `arrow_hits`는 경로 시작선이 NINEVEH 배너에 닿는
  1건이 남는데, 안 1 원형(피스 컷)도 같은 상태여서 유닛 교체와 무관한 기존 조건으로 기록한다.

치수(1080×1920 기준): 다큐 인물 132×101px · 접지 소프트 타원 47×7px · 코어 30×3px.
피스 유닛 rect 163×153px 대비 인물 높이는 86%이고, 세로로 선 두 창병이라 '군단' 질량은 줄어든다.

## 성경 5대 제국 v3 합본 시트 — 2026-11-23

안 1 지도 문법(위성 릴리프 · 시티 배너 · 발광 국경 리본 · Cinzel 헤더 · 얇은 연대 레일)에
`assets_docu`의 발판·기둥 없는 3인 실사 유닛을 얹은 **전체 8컷** 정지 시트. v2 본편의
지적사항(지역명 매몰 · 컷 간 리셋 · NINEVEH 경로 접촉 · 자막대)을 네 곳에서 처리했다.

| 경로 | 내용 |
|---|---|
| `downloads/flipcut_bible_5empires_v3_sheet.png` | 2160×3900 합본 시트 — 8컷 + 1:1 디테일 2 + 전환 3단 + QC |
| `work/timelapse/out_bible/v3/0N_*.png` | 1620×2880 컷 원본 8장 (01 예루살렘 … 08 로마) |
| `work/timelapse/out_bible/v3/05-06_handoff.png` | 전환 0.2초 프레임(아래 설명) |
| `work/timelapse/out_bible/v3/0N_qc.json` | 컷별 QC — overlaps · off_frame · arrow_hits · sub_band · sub_overlaps · labels(대비비) |
| `work/timelapse/out_bible/bible3_sheet_qc.json` | 시트 QC + 컷별 요약 + 전환 겹침률 |

재생성:

```bash
cd work/timelapse
python3 bible3_data.py      # macedon_332 · rome_70 영토 추출 (1회)
python3 bible3_civ.py all   # 8컷 + 시트
python3 bible3_civ.py cut 4 # 한 컷만
python3 bible3_civ.py sheet # 시트만
```

컷 구성(카메라 S2 광역 / CUT 03만 S1):

| CUT | 제목 | 연도 | 영토 데이터 | 유닛 |
|---|---|---|---|---|
| 01 | JERUSALEM | 1500 BC – AD 100 | 5제국 고스트 워시(알파 46, 국경 없음) | — (표지) |
| 02 | EGYPT | 1400 BC | egypt_1400 | 이집트 전차부대 2량 |
| 03 | ISRAEL & JUDAH | 900 BC | israel_900 + judah_900 | 왕·선지자 2인 |
| 04 | ASSYRIA | 722 BC | assyria_722 ∪ israel_900 | 아시리아 중보병 3인 |
| 05 | BABYLON | 586 BC | babylon_586 | 아시리아·바빌론 중보병 3인 |
| 06 | PERSIA | 539 BC | persia_539 ∪ babylon_586 | 페르시아 불사신 3인 ×2 |
| 07 | MACEDON | 332 BC | macedon_332 | 마케도니아 팔랑크스 3인 |
| 08 | ROME | AD 70 | rome_70 | 로마 군단병 3인 |

`bible3_civ.py` 모듈 (기존 함수는 손대지 않고 호출만 한다)

- `scene(cut, residual=None)` — `civ_scope3.scene(1,…)`와 같은 순서(영토 → 강 → 유닛 → 표식 →
  배너 → 라벨 → 경로 → 헤더/레일/자막). `residual`은 전환 프레임용 이전 컷 워시(국경 없음).
- `docu_unit()` — `civ_docu.docu_unit` 그대로, 인물 높이 138px(1080 기준).
- `region_label_v3()` — 스크림(블러 15px·알파 96) + 스트로크 1.1px, 그리기 전/후 배경 휘도를
  실측해 대비비를 남긴다. 8컷 8개 라벨 최소 2.1:1 → 3.9:1.
- `route_v3()` — 요소를 모두 놓은 뒤 마지막에 그리고, `trim_ends()`로 양 끝 제어점을 요소
  rect에서 7px 뗀다. 잉크 밑선(폭 11) + 골드 코어(폭 6) 2회 호출로 사막·연회색 워시 위에서도 읽힌다.
- `handoff_frame(prev, next, alpha=58)` — 다음 컷 위에 이전 워시만 낮은 알파로 얹은 실제 렌더.
  헤더·배너·유닛은 다음 컷 것만 그려져 제목이 겹쳐 보이는 디졸브 아티팩트가 없다.
- `coverage_table()` — 정적도(경도 cos32°) 면적 기준으로 이전 영토가 다음 영토에 덮이는 비율.

데이터 보완 규칙(v2 `persia_539` 규칙 준용)

- `assyria_722` 행은 레반트 남부(이스라엘)가 비어 있어 `israel_900`과 union — 722년 합병 반영.
- `macedon_332`는 Cliopatria "Macedonian Empire" -333..-332 행(584,874 km²: 그리스·아나톨리아·레반트).
- `rome_70`은 "Roman Empire" 68..77 행.

QC (8컷 전수, 허용 0px)

- 요소 교차 0 · 프레임 이탈 0 · 경로 표본 200점 × 요소 rect 교차 0 · 자막대(y=1540±70) 침범 0 ·
  자막 rect ↔ 헤더·레일 교차 0 · 시트 텍스트 겹침 0 · 여백 이탈 0.
- 남은 한계: 정지 컷 QC다. 전환 0.4초의 프레임 단위 검수는 본편 렌더 단계에서 따로 본다.

## 성경 5대 제국 v3.1 — 2026-11-23

v3 시트에서 확인한 개선 4건만 반영한 판. 정지 시트만 — MP4·TTS·오디오·GitHub 푸시 없음.

| 경로 | 내용 |
|---|---|
| `downloads/flipcut_bible_5empires_v3_1_sheet.png` | 2160×3900 합본 시트 v3.1 (8컷 + 1:1 디테일 2 + 전환 3단 + QC 6카드) |
| `downloads/flipcut_bible_5empires_v3_sheet.png` | 비교용 v3 원본 (덮어쓰지 않고 보존) |
| `work/timelapse/out_bible/v3_1/0N_*.png` | 1620×2880 컷 원본 8장 (v3 컷은 `out_bible/v3/`에 그대로) |
| `work/timelapse/out_bible/bible3_v3_1_sheet_qc.json` | 시트 QC |

```bash
cd work/timelapse
python3 bible3_civ.py all     # 8컷 → v3_1 + 시트
python3 bible3_civ.py cut 3   # 한 컷만
python3 bible3_civ.py sheet   # 시트만 (컷 PNG 재사용)
```

### 4건 처리

1. **바빌론 전용 유닛** — `docu_assets.SPECS`에 `unit_babylon_docu`(452/사자 방패·라피스 블루·청동
   비늘갑 3인) 추가 → `docu_gen.py --id` → `docu_assets.py --id` 로 512 RGBA·base 0·halo 0.0000.
   CUT 05 유닛을 `unit_assyria_docu` → `unit_babylon_docu`로 교체(CUT 04와 중복 0).
2. **페르시아 1기** — CUT 06 `units`의 ×2 항목 삭제. 유닛 화면 면적 28.8k → 16.6k px²(−42.6%).
3. **CUT 03 카메라 통일** — `cam="S1"` 제거로 8컷 전부 S2. S2 첫 시도에서 `UNIT-PROPHET`↔
   `REGION-ISRAEL`·`PIN-SAMARIA`·`PIN-JERUSALEM`, `JERUSALEM`↔`REGION-JUDAH` 등 6건이 겹쳐
   배너 dx·라벨 좌표·유닛 위치를 재배치(유닛 38.30/34.90, SAMARIA dx+120, JERUSALEM dx−152,
   ISRAEL 35.55/33.55, JUDAH 34.05/30.20, Mare Nostrum 30.6/33.9) → 교차 0.
4. **표지 훅** — `cover=dict(pulse=True, borders=True)`.

### 새 모듈 함수

- `cover_borders(img, cam, keys, focus=…)` — 5제국 국경을 각자 팔레트(br) 색으로 겹쳐 그리고
  누적 강도 `1-exp(-tot/210)`로 알파를 포화(한 겹 0.93), 두 겹 이상은 백금빛 코어로 태운다.
  `focus`에서 멀어질수록 알파 `(0.12+0.88w)^1.2`·금빛 혼합 `0.34w`로 초점이 살아난다.
  합성은 글로우=screen, 국경선=over(밝은 사막 위에서 색이 죽지 않게).
- `pulse_ring(img, cam, lon, lat, radii=(22,46,78,116))` — ★ 도시 중심 4겹 링 + 원형 거리장
  발광(캔버스에 직접 그려 사각 경계 없음). 영상에서는 0→1로 피는 펄스의 대표 프레임.
- `region_label_v3(..., dx, dy)` — 광역 카메라에서 라벨을 미는 오프셋 추가.

### QC (8컷 + 시트)

- 컷: 요소 교차 0 · 프레임 이탈 0 · 경로×요소 접촉 0 · 자막대 침범 0 · 자막↔헤더/레일 0 (8/8).
- 지역명 최소 대비비 3.65:1 (JUDAH, S2 남부로 이동해 배경이 밝아짐 · v3는 3.87:1 · 기준 3.0:1).
- 시트: 텍스트 겹침 0 · 프레임 이탈 0 · 여백 이탈 0 (rect 139).

## 성경 5대 제국 v3.1 본편 MP4 — 2026-11-23

v3.1 정지 시트를 그대로 움직인다. **하단 연대 레일(y=1700)과 눈금을 제거**하고 y≥1580을 비운
쇼츠 UI 회피판. 시트의 시각 문법(지도·영토·국경 리본·배너·라벨·유닛·헤더)은 호출로만 쓰고 다시 만들지 않는다.

| 경로 | 내용 |
|---|---|
| `downloads/flipcut_bible_5empires_v3_1.mp4` | 30.17초 · 1080×1920 · 30fps · 905프레임 · H.264 CRF17 + AAC 192k (14.7MB) |
| `downloads/flipcut_bible_5empires_v3_1_strip.png` | 0.5초 간격 61프레임 전수 스트립 (1394×4860) |
| `downloads/flipcut_bible_5empires_v3_1_motion_sheet.png` | 표지 펄스 · 전환 04→05 · 07→08 · 유닛 도착 프레임 검수 (1410×1890) |
| `work/timelapse/out_bible_v3/{video.mp4,mix.wav,qc_report.json,mix_report.json}` | 중간 산출물 + 실측 기록 |
| `work/timelapse/out_bible_v3/layers/` | 1620px 레이어 캐시(영토·워시·하천·텍스트·커버) — 재렌더 시 재사용 |

```bash
cd work/timelapse
python3 bible3_tts.py      # 8줄 Brian TTS (v2의 1~6줄은 그대로 재사용) → tts3.json
python3 bible3_plan.py     # 8컷 시계 출력
python3 bible3_video.py seg 0 905 out_bible_v3/video.mp4
python3 bible3_audio.py    # audio_bank biblical 베드/효과음 + −14.5 LUFS
ffmpeg -i out_bible_v3/video.mp4 -i out_bible_v3/mix.wav -c:v copy -c:a aac -b:a 192k \
       -movflags +faststart downloads/flipcut_bible_5empires_v3_1.mp4
python3 bible3_qc.py       # 스트립 · 모션 시트 · 자막 싱크 · rect · 하단 밴드 · LUFS
```

### v2 본편에서 바뀐 것

1. **하단 대청소** — `civ_sheet.timeline()` 호출 제거, `civ_sheet.header(..., bot_scrim=0)`으로
   y>1690 스크림도 끔. 자막은 `SUB_Y=1495` 1줄 → 실측 잉크 **y=1492~1527**(요청 1490~1530).
   하단 20%(y≥1580)에는 어떤 레이어도 그리지 않는다.
2. **표지 훅** — 4겹 펄스 링이 0.08→0.98초에 시차(55ms)를 두고 22·46·78·116px 기저에서
   0.22→2.17배로 확장(폭 5.4→2.0px, 블룸 포함). 5제국 국경은 예루살렘에서 **방사형 점등 파면**
   (0.10→0.72초, 전면 55px + 후광 200px)이 지나가며 켜지고, 정착 프레임은 승인 시트와 같다.
3. **컷 전환 0.4초** — 이전 제국 워시(국경 제외)가 알파 1→0으로 깔린 위로 다음 제국 영토가
   함락지 거리장으로 번진다(`Spread`). 제목·배너·유닛은 컷에서 한 번만 그려 겹침 0.
4. **유닛 도착** — `civ_docu.docu_unit`의 톤·그림자 비율(SH_SOFT 0.46 / SH_CORE 0.30)을 1080
   스케일 타일로 분해해 움직인다. ①국소 소프트 스크림(α 0.18, blur 15) ②넓은 타원+발끝 코어
   ③스프라이트. 이동은 두 방식 중 **배너·라벨 rect 교차 0인 조합을 자동 선택**:
   A) 경로 추종(수직 16~26px 비켜 걷기, 마지막 38%에서 앵커로 수렴) B) 경로 접선 진입(막힌 컷).
   → 02·04 80px, 05·06 110px, 07 150px, 08 80px 이동, 03은 경로가 없어 제자리.
5. **오디오** — `audio_bank`의 `bib_temple_sub_60` + `bib_desert_wind_16`을 타일링·7.5kHz LPF,
   보이스 아래 −22dB(간격 +8dB), 도착마다 `bib_stone_stamp`, 표지에 `bib_shofar`.
   마스터 −14.5 LUFS · True peak −1.0 dBTP · LRA 3.8 LU.

### QC 실측 (인코드된 MP4에서)

- 자막 싱크 **36/36 단어** — 발화 프레임의 슬롯 #FFD166 잉크 0.99~1.00, 발화 직전 0.00.
  강조어는 팝(잉크 +1.5% 이상)으로 확인. 06 `THE`는 직전 `SENT`가 60ms 핸드오프 중이라
  '다른 단어' 집계에서 분리 기록.
- 요소 교차 **0 / 905프레임** (유닛·자막 × 배너·핀·라벨·헤더), 하단 밴드 침범 **0**.
- 경로 표본 200점 × 텍스트 rect **0** (6컷).
- 하단 20%: 디코드 프레임 vs 같은 시각 '지도만' 렌더 평균차 **1.7/255**(H.264 노이즈) — UI·텍스트 0.
- 길이 30.167초 · 905프레임 · 1080×1920 · 30fps — ffprobe 실측.

## 성경 5대 제국 v3.2 본편 MP4 — 2026-11-23 (연속 줌 · 액션 릴레이 · UI 크로스)

산출물: `downloads/flipcut_bible_5empires_v3_2.mp4` (**15.700초 · 1080×1920 · 30fps · 471프레임 · 22.2MB**),
`_strip.png`(0.5초 32프레임), `_motion_sheet.png`(24컷). 상세 = `out_bible_v32/RENDER_NOTES.md`.
모듈: `bible3b_plan.py` · `bible3b_video.py` · `bible3b_audio.py` · `bible3b_qc.py` (v3.1 모듈은 그대로 호출).

v3.1 지적(툭툭 끊김 · 줌아웃 과다) → v3.2 처리
1. **컷별 맞춤 프레이밍 + 연속 줌** — 컷 키프레임 `FRAMES`(11.8°→24.0°), 컷 경계에서 카메라 창 동일
   (경도 점프 ≤0.003°, span ≤0.18 %), 컷 안에서 smoothstep 이동 + 전 구간 ±1.8 % 호흡 줌 + 2px 드리프트.
   컷마다 z8 판을 키프레임 px/deg 로 직접 굽고(최대 2815×4224) 프레임마다 서브픽셀 워프, 지도 라벨은 앵커에
   1:1 로 붙여 화면 크기 고정.
2. **정지 구간 0** — 영토 번짐 → 화살표 실시간 드로잉 → 유닛 행군 → 도착 링 + 배너 금빛 점등(1.11배 팝)
   → 예루살렘 펄스 + 호흡. 실측: 471프레임 정지 0개(최소 프레임차 0.201/255).
3. **UI 0.15초 크로스+슬라이드** — 상단 제목·시티 배너가 1프레임 하드 스위치 없이 3~10프레임에 분산 전환.
4. **오디오 타이트 컷** — 문장 간 무음 0.05초(실측 최대 무음 0.00초), 전환 저역 붐(68→38 Hz 합성) 7개 +
   도착 스탬프·화살표 개시·샤파르 = 22 SFX. **−14.5 LUFS · −1.0 dBTP · LRA 1.3 LU**. 하단 y≥1580 계속 비움.

QC: 자막 싱크 36/36 · 요소 교차 0/471 · 하단 밴드 침범 0 · 하단 평균차 1.6~2.3/255 · 정지 0.
남은 결함: 03(이스라엘·유다) 프레임 점유 13 %(11° 하한), 06·08 은 대륙 규모라 42/28 %만 담김,
유닛 행군은 승인 앵커 때문에 200px 이내(대신 도착 링을 점등 배너 자리에 묶음). 길이 15.7초는
브리프의 0.05초 무음에서 나온 값 — `bible3b_plan.GAP` 하나로 조절된다.

## 성경 스토리 파일럿 — 히스기야 vs 산헤립 6컷 시트 (2026-11-23)

"1편 = 1개 성경 이야기(요약 금지, 성경 읽듯이)" 방향의 첫 파일럿. 열왕기하 18–19장(701 BC)을
45초 6비트로 끊어 **정지 스토리보드 시트 1장**으로 만들었다. MP4·TTS·GitHub 푸시 없음.

| 경로 | 내용 |
|---|---|
| `downloads/flipcut_hezekiah_story_sheet.png` | 2160×4702 합본 시트 — 6컷 + 1:1 디테일 3 + 자동 QC 표 |
| `work/timelapse/out_bible/hezekiah_sheet/0N_*.png` | 1620×2880 컷 원본 6장 |
| `work/timelapse/out_bible/hezekiah_sheet/0N_qc.json` | 컷별 QC (rect·교차·이탈·화살표·자막밴드·하단) |
| `work/timelapse/out_bible/hezekiah_sheet_qc.json` | 시트 QC + 6컷 요약 |

```bash
cd work/timelapse
python3 bible_story_hezekiah.py cut 3      # 한 컷
python3 bible_story_hezekiah.py all        # 6컷
python3 bible_story_hezekiah_sheet.py      # 시트만 (컷 PNG 재사용)
```

### 6비트 (45초 · 문장 끝 여운 0.6초)

| 컷 | 구간 | 절 | 제목 | 카메라 | 그래픽 이벤트 |
|---|---|---|---|---|---|
| 01 | 0–8s | 18:13 | THE LAND SWALLOWED | 5.6° | 앗수르 워시가 유다까지 · 성읍 함락 X 6 · 금빛 예루살렘 링 · 해안로 종대 |
| 02 | 8–18s | 18:35 | THE MOCKERY | 4.4° | 성곽 도시 + 포위 링 2겹·방사 틱 + 라브사게 외침 호 |
| 03 | 18–27s | 19:14 | THE LETTER | 3.2° | 성전 + 금빛 빛줄기 1줄 + 왕·편지 · 전투 표식 0 |
| 04 | 27–33s | 19:35a | THE NIGHT | 6.2° | 야간 그레이딩 · 진영 7좌 · 185,000 · 성 하나만 켜짐 |
| 05 | 33–39s | 19:35b | THE DAWN | 5.9° | 동쪽 새벽 · 진영 62% 잔상 + X · 링 소멸 |
| 06 | 39–45s | 19:36 | THE RETREAT | 13.4° | 니네베 등장 · 퇴각 점선 화살표 · 성전 금빛 여운 |

### 새 모듈 함수

- `subtitle2()` — 2줄 자막. 48px 고정(44~52 자동), 최대 폭 970px, 중심 y=1500, 단어별 금빛 강조.
  v4의 1줄 31px 축소 문제를 없애려고 한 줄 최대 34자로 대본을 다듬었다(원문은 캡션에 보존).
- `story_head()` — 컴팩트 제목. 출처 배지(`2 KINGS 18–19 · 701 BC`) + 비트 제목(Cinzel 70px) + 절 표기.
- `night_grade()` / `dusk_grade()` / `dawn_mask()` / `sun_glow()` / `warm_pool()` — 지도·유닛 위에 얹는 톤.
  UI(배너·제목·자막)는 그레이딩 뒤에 올려 글자가 눌리지 않는다.
- `beam()` — 성전 위 빛줄기(위 58px → 아래 208px 사다리꼴 + 아래로 짙어지는 알파).
- `siege_dark()` — 모래 위에서 링이 읽히도록 까만 점선 밑그림. `fall_wash()` — 함락지 핏빛 그을음.
- `ground_shadow()` / `warm_pool()` — 큰 랜드마크 접지 그림자, 밤의 빛 웅덩이.

### 판단 기록

1. **카메라는 브리프보다 당겼다** — 9:16 프레임에서 9~10°는 위도 17°(터키~이집트)를 담아 유다가
   폭의 3%로 줄고 성이 바다 위에 뜬다. 줌 리듬은 유지하고 앞 5컷을 5.6/4.4/3.2/6.2/5.9°로,
   마지막 컷만 예루살렘–니네베(8°)가 한 프레임에 들어오는 최소값 13.4°로 뒀다.
2. **자막은 2줄·48px 고정** — 원문 109자를 48px 2줄에 넣으면 한 줄 34자가 한계라 수식만 덜었다.
3. **영토는 근사** — 701 BC 자료가 없어 `judah_900` / `israel_900`(앗수르 합병) / `assyria_722`을 조합.
   지도의 X 6개는 유다 성읍 표본이고, 46개 성은 산헤립 프리즘 기록(팩트뱅크 #2 attested).
4. **QC** — 6컷 요소 교차 0 · 이탈 0 · 화살표×요소 0 · 자막밴드 0 · y≥1580 0. 시트 텍스트 겹침 0.
   허용 목록(핀↔자기 배너, 유닛↔유닛 종대, 유닛·편지↔성전 앞 부착)만 컷별 JSON에 남겼다.
