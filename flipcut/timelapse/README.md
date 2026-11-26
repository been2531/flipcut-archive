# FlipCut — 고정 카메라 · 폴란드 국경 타임랩스 (4컷 시안)

산출물: `$FLIPCUT_ROOT/downloads/flipcut_timelapse_concepts.png` (2278×4304, 각 칸 1080×1920 실프레임)
개별 프레임: `out/cut_0_1795.png` · `cut_1_1918.png` · `cut_2_1939.png` · `cut_3_1945.png`

`flipcut-archive` 저장소 코드·PR은 건드리지 않았다. 이 폴더는 시안 전용 작업장이다.

## 재현

이 문서의 경로는 워크스페이스 루트를 `FLIPCUT_ROOT` 로 표기한다(기본값 `$FLIPCUT_ROOT=/workspace`).
다른 환경에서는 그 한 줄만 바꾸면 아래 명령이 그대로 돈다.

```bash
export FLIPCUT_ROOT=${FLIPCUT_ROOT:-$HOME/flipcut}   # 이 워크스페이스에서는 /workspace
cd "$FLIPCUT_ROOT/work/timelapse"
python3 render.py all     # 4컷 + 시트
python3 qc.py             # 판 동일성 · 텍스트 겹침 · 라벨 픽셀 고정 · 영토 면적
```

## 카메라 (4컷 공통 1대)

- 웹 메르카토르, 경도 13.0–29.0°E, 위도 59.0–44.07°N, 9:16 판(1080×1640 지도 + 280 자막 밴드)
- `Cam` 객체 하나를 네 컷이 공유하고, 바다·육지·해안선·하천 판(`plate()`)도 한 번만 만들어 복사한다.
  `qc.py`가 판 4회 생성 결과의 최대 픽셀 델타 0을 실측한다.
- 지명은 경위도에 고정되어 있어 컷이 달라도 같은 픽셀에 찍힌다(WARSAW 377.8, 808.7 세 컷 동일 — QC 확인).

## 데이터·검증

| 컷 | 영토 데이터 | 근거 |
|---|---|---|
| 1795 | historical-basemaps `world_1800` + `world_1700`(폴란드-리투아니아 1772) | 제3차 분할: 프로이센(바르샤바 포함), 러시아(빌뉴스 포함), 오스트리아(서부 갈리시아) — Wikipedia Third Partition of Poland |
| 1918 | CShapes 2.0 Poland 1921–1939 (387,934 km²) | 동부 국경은 1921 리가 조약 확정선(1918년 국경은 미확정) |
| 1939 | CShapes 2.0 Poland 1921–1939 + 9/28 조약 분할선 | IPN·treaty map: 피사–나레프–부크–산, 독일 48.4% / 소련 51.6% |
| 1945 | CShapes 2.0 Poland 1945–2019 (311,262 km²) | 386,418 → 312,679 km² (19.1% 감소), 오데르–나이세 / 커즌선 |

- 1939 분할선: 1946년 뉘른베르크 공개된 1939-09-28 조약 원본 지도(퍼블릭 도메인)를 아핀 지오레퍼런스로
  읽어 형태를 잡고, IPN의 서술(피사·나레프·부크·산, 수바우키/아우구스투프는 독일 측)과 도시 좌표로 앵커링했다.
  그려진 서·동 분할은 190,225 / 197,704 km² = 49.0 / 51.0% (역사값 48.4 / 51.6, 오차 0.6%p).
- 해안선·하천: Natural Earth 10m. 국경선은 육지 안쪽으로 클립해 바다 위 유령선을 제거했다.

## 시범 영상 (29.4초, 2026-11-20)

산출물: `$FLIPCUT_ROOT/downloads/flipcut_timelapse_proto.mp4` · `_sheet.png`(21컷) · `_strip.png`(2초 간격 15컷)

```bash
python3 anim_build.py 1795 ; python3 anim_build.py 1918   # 시대별 판을 한 프로세스씩 굽는다
python3 anim_build.py 1939 ; python3 anim_build.py 1945 ; python3 anim_build.py masks
python3 anim_render.py mp4 0 9.8 anim/out/seg_00.mp4         # 294프레임씩 3분할(포그라운드 5분 한도)
python3 anim_render.py mp4 9.8 19.6 anim/out/seg_01.mp4
python3 anim_render.py mp4 19.6 29.4 anim/out/seg_02.mp4
python3 anim_audio.py                                        # Supertonic M1 + bed + 종이/국경 전환 SFX
python3 anim_qc.py ; python3 anim_sheet.py
```

### 연출 결정과 이유

- **텍스트 입체감**: Cinzel 연도/지명에 ① 돌출 베벨(13단, 위는 금빛·아래는 먹빛) ② 먹색 외곽선 8px
  ③ 2단 드롭 섀도우(원거리 30/40·blur 34, 근거리 8/11·blur 8) ④ 세로 그라디언트 면. 지명은 얇은 크림 halo 추가.
  실측: 연도 블록의 짙은 잉크 비율 0.1%(4컷 시안) → 12.0%, 엣지 에너지 5.37 → 10.92.
- **킥커 겹침 제거**: 4컷 시안은 `THIRD PARTITION`의 머리글자가 크림 숫자 위에 겹쳐 사라졌다. 영상은 연도 잉크
  하단에서 47.2px 아래에 킥커를 두고 외곽선을 넣어, 882프레임 전수 텍스트 겹침 0건.
- **전환**: 하드 와이프는 판 위에 원/직선 이음매를 만들어 지도가 아니라 렌즈처럼 보였다(시험 후 폐기). 최종은
  넓은 밴드(0.55)의 방향성 디졸브 — 1795→1918 서→동, 1918→1939 양쪽 국경에서 안쪽, 1939→1945 서→동.
  연도는 전환의 10~90% 구간에서 이징 카운트(중간 4px 모션 블러).
- **오디오**: 나레이션 4문장 14.56초(49.5%), 저장소 CC0 bed −22dB, 전환부 `fill`, 지명 진입 `label`,
  시대 착지점에 자체 제작 종이 히트(1.4–4.2kHz 대역 제한) −24dB — 다른 프로토타입에서 지적된 치지직(광대역 노이즈)을 피했다.
  최종 −14.6 LUFS / −1.1 dBTP(AAC 이후).
- **검수 실측**(`anim/out/qc_video.json`): 판 3회 생성 픽셀 델타 0, 바다 41,259px가 40프레임 내내 바다(편차 1px),
  t=27s를 t=1s에 정렬하면 최적 시프트 (0,0)px, 자막 잉크 상단 3473px 단일값, 지명 x 고정·y는 진입 4px 상승만.

## 남은 선택지 (사용자 결정용)

1. 1918 컷을 1921 국경 대신 CShapes 1918 형상(작은 콩그레스 폴란드+갈리치아)으로 바꿀지.
2. 1795 컷의 회색 면을 1772 영토 대신 1793 잔존 영토(데이터 없음, 별도 제작 필요)로 좁힐지.
3. 도시명 표기: 현재 WARSAW(영문) + WILNO·LWÓW·WROCŁAW·GDAŃSK(폴란드어). 1945 컷에서 BRESLAU→WROCŁAW처럼
   개칭을 장치로 쓸 수 있다.

## 국기채움 · 위성 베이스맵 4컷 (2026-11-21)

산출물: `$FLIPCUT_ROOT/downloads/flipcut_flag_timelapse_concepts.png` (2278×4336, 각 칸 1080×1920 실프레임)
개별 프레임: `out_flag/cut_{0..3}_{1795,1918,1939,1945}.png` · 마스크: `out_flag/masks/{연도}_{국가}.png`

```bash
python3 prep_base.py                       # 최초 1회: NASA GIBS BlueMarble_ShadedRelief z8 타일 → data/poland_z8.jpg
python3 render_flag.py 0                   # 컷 하나 (0..3)
python3 qc_flag.py                         # 실측 검수 → out_flag/qc_flag.json + zoom/labels_strip.png
python3 render_flag.py sheet               # 디스크의 4컷으로 시트만 재조립
```

- **베이스맵**: 카메라(13.0–29.0°E, 60.5°N에서 시작, 43.22°N까지, 1620×2880 → 1.5배 슈퍼샘플) 전체를 위성/지형
  릴리프로 채운다. 캡션 밴드 없음 — 하단 6% 구간의 균일행/흰행 실측 0개(중앙 휘도 59.7).
  NASA 원판이 어두워(중앙 휘도 0.195) 감마 0.72 + 육지 웜톤/바다 네이비 틴트 + 비네트 0.55로 띄웠다.
- **국기 채우기**: 영토 폴리곤을 마스크로 잘라 국기를 채우고 3.6px 먹색 컨투어 + 안쪽 1.6px 크림 헤어라인 + 드롭섀도.
  국기는 영토의 **두꺼운 행(core rows)** 에 맞춰 늘리고 첫/끝 밴드를 위아래로 확장한다 — 얇은 북쪽 돌기가
  검은 밴드를 화면 밖으로 밀어내지 않게 하려는 장치다. 마스크 안쪽 18%를 덮던 그림자 버그(전체가 어두워짐)는
  `mask − eroded mask` 링으로 바꿔 잡았다.
- **국가명**: 영토 ∩ 프레임 ∩ 육지의 최대 내접원 중심(pole of inaccessibility)을 기준으로, **국기 한 밴드 안에만**
  들어가도록 크기·위치를 탐색(밴드 경계 여유 ≥ 5% 밴드높이, 국기 밖 0px, 프레임 여유 ≥ 24px).
  크림 글자는 어두운 밴드, 먹색 글자는 흰/노랑 밴드에 자동 배치(대비 실측 199–243).
  실측 라벨: 1795 PRUSSIA 72px·RUSSIA 66px·AUSTRIA 44px / 1918 POLAND 87px / 1939 GERMANY 64px·USSR 72px /
  1945 POLAND 92px — 국기 밖 0%, 밴드 걸침 0, 라벨 간 겹침 0.
- **1939 분할**: 9/28 조약선으로 자른 조각을 선의 반평면(서/동)으로 배정 — 이전 방식에서 헬 반도 조각이
  소련 쪽으로 새던 문제를 없앴다. 면적비 독일 48.7% / 소련 51.3%(역사값 48.4 / 51.6, 오차 0.3%p).
- **타이틀**: 상단 중앙 `POLAND`(tracking 13px) + 연도 252px + 킥커. 중심 오차 0.0px, 연도 잉크–킥커 간격 26px.
  킥커는 1795 컷에서 흰 러시아 밴드 위로 넘어가므로 얇은 먹색 스트로크를 준다.

## 국기채움 · 지형 블렌딩 · 28초 모션 시범 (2026-11-21)

산출물 (다운로드 폴더):
- `flipcut_flag_timelapse_proto.mp4` — 1080×1920, 30fps, 840프레임(28.000초), H.264 + AAC 192k, **−14.5 LUFS / −1.5 dBTP**
- `flipcut_flag_timelapse_proto_sheet.png` — 9컷 (1.30·4.00·6.80·9.70·11.60·15.10·18.60·22.40·26.20초)
- `flipcut_flag_timelapse_proto_strip.png` — 0.5초 간격 56컷 전수 스트립

재현:
```bash
python3 anim_flag.py build                     # 판 4장 + 라벨 배치 + timeline.json (약 2분)
python3 anim_flag.py mp4 0 14 anim_flag/seg_00.mp4
python3 anim_flag.py mp4 14 28 anim_flag/seg_01.mp4
$FLIPCUT_ROOT/bin/ffmpeg -f concat -safe 0 -i anim_flag/concat.txt -c copy anim_flag/video_silent.mp4
python3 flag_audio.py                          # edge-tts + whoosh/impact/swell/bed → mix.wav
$FLIPCUT_ROOT/bin/ffmpeg -i anim_flag/video_silent.mp4 -i anim_flag/audio/mix.wav \
  -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart \
  $FLIPCUT_ROOT/downloads/flipcut_flag_timelapse_proto.mp4
python3 flag_qc.py                             # 실측 → anim_flag/qc/report.json (+ 시트·스트립)
```

설계 결정:
- **지형 블렌딩**: `flag = flag × (1 − 0.20 × (1 − t))`, t는 영토 내 base 휘도의 2–98퍼센타일 정규화.
  multiply만 쓰면 흰 띠에서 밝은 쪽이 255로 클리핑돼 relief의 절반이 사라진다(첫 시도 실측: 흰 띠 표준편차 1.5).
  그래서 "능선은 원색, 골짜기만 최대 20% 어둡게" 모델로 바꾸고, 곱셈이 통하지 않는 검은 띠에는 실제 지형색을 10% 워시했다.
- **라벨**: 영토 면적중심(centroid), 폴리곤 밖이면 polylabel. 굵은 외곽선 0.075em + 드롭섀도우(4px/7px).
  잉크 박스의 60% 이상이 흰/노랑이면 먹색 글자+크림 외곽선, 아니면 크림 글자+먹색 외곽선으로 자동 선택.
  하단 출처 문구는 코드에서 제거(스케일 바만 유지).
- **연도**: 실제 정수 연도를 그리고 프레임 간 변화량에 비례한 세로 모션블러만 준다.
  오돔미터식 자릿수 롤은 35년/초에서 매 프레임 중간 회전이라 "1701" 같은 없는 연도가 보여서 폐기.
- **전환**: 1795→1918은 제국 색이 지도로 빠진 뒤(drain) 바르샤바에서 radial로 차오르고, 1918→1939는 양쪽
  국경에서 안쪽(twofront), 1939→1945는 서→동(west). 밴드를 0.16–0.18로 좁혀 두 국기가 넓게 섞여 탁해지는 것을 줄였다.
- **1939 9/28 선**: 북→남으로 그려지고, 1945가 들어오면 0.9초에 걸쳐 사라진다. 1945에는 1939 국경이 점선 잔상.

실측 (`anim_flag/qc/report.json`):
- 카메라: 네 판 공통 120×120 해상 창 최대 픽셀 델타 **0**, 최적 시프트 **(0,0)**
- 텍스트: 840프레임에서 라벨·연도·자막 겹침 **0**, 프레임 밖 **0**, 연도 박스 x 216–864 단일값
- 깜빡임: 15fps 연속 프레임 차이 중앙값 0.02, 전환부 제외 스파이크 **0**
- 지형: 흰 띠 100×100 창 base 30–106 → 국기 206–227 (기울기 0.14–0.25) — 20% 세기 그대로 전달
- 라벨 중심: 7개 중 6개 오프셋 0px (RUSSIA만 프레임 우측 여유 때문에 −36.7px)
- 오디오: `en-US-GuyNeural` 4문장 18.77초(67%), −14.5 LUFS, −1.5 dBTP (AAC 이후 실측)

## @histomex 실측 규격 재제작 — 폴란드 17시대 (2026-11-22)

산출물: `$FLIPCUT_ROOT/downloads/flipcut_poland_histomex_sheet.png` (2014×4827, 20칸 정지 시트)
개별 프레임: `out_hist/beats/{01..20}_{key}.png` (1080×1920) · 실측: `out_hist/sheet_qc.json`, `out_hist/eras.json`

```bash
python3 ohm_hist.py fetch 2836145 2692495 ...   # OpenHistoricalMap 관계(CC0) → data/ohm/rel_<id>.json
python3 -c "import hist_poland as HP; HP.build_sheet()"   # 20칸 시트
python3 -c "import hist_poland as HP; HP.era_still('1939')[0].save('x.png')"
```

- **새 코드**: `hist_poland.py`(판·라벨·시트), `ohm_hist.py`(OHM 경계 수집/조립). 기존 `anim_flag.py`
  의 국기 채움·지형 릴리프를 그대로 쓰고, 릴리프는 9px 메디안 + 40px 블러의 넓은 지형 음영으로 바꿔
  흰 띠의 구름 같은 얼룩을 없앴다.
- **라벨**: 시대명 1줄 + 연도 1줄, 화면 13.0–21.1% 세로 구간(규격 12.5–21.5), 흰 볼드 + 그림자 + 1px
  먹 스트로크. 킥커·출처 문구·하단 바 없음. 20칸 전수 텍스트 겹침 0.
- **카메라**: 연대기 전 컷이 같은 판(캐시된 base)을 공유. 1918/1989 두 프레임의 영토·라벨 밖
  픽셀 델타 최대 0(해·육지 3개 창 실측) → 드리프트 0px.
- **국경 출처**: 1025·1569·1655·1807·1809·1815·1918·1945·1952·1989 = OpenHistoricalMap 관계
  (start/end date 명시, CC0), 1138·1320·1385·1772 = historical-basemaps, 1795 = 기존
  hb1800 ∩ 1700 Commonwealth 3분할, 1939 = CShapes 2.0 + 9/28 조약선(독일 49.0 / 소련 51.0%).
- **남은 일(사용자 승인 후)**: 113 BPM 저역 비트 합성 → 17개 시대 × 0.94초 + 0.15초 크로스디졸브,
  인트로 0–4.5s / 타이틀 4.5–7.5s / 연대기 7.5–23.5s / 아웃트로 23.5–25.0s, MP4 + 0.5초 스트립 +
  정량 QC(밴드 에너지·LUFS·겹침·비트 정렬).

## v2 — 재미요소 3종 (2026-11-22, 정지 시트만)

산출물: `$FLIPCUT_ROOT/downloads/flipcut_poland_v2_sheet.png` (2014×6663, 20칸 + 확대 검수 6컷)
실측: `out_hist/sheet_qc_v2.json` · 개별 프레임 `out_hist/v2_<era>.png`

```bash
python3 hist_poland.py sheet2        # 20칸 v2 시트 (MP4 렌더 없음)
python3 hist_poland.py still2 1795   # 한 컷만
python3 hist_poland.py still 1025    # v1 경로(회귀 확인)
```

- **① 드라마 카피**: `DRAMA` dict 6컷(1569·1795·1807·1918·1939·1945)만. 연도 잉크 하단 +10px에
  Montserrat Bold 32px·자간 0.07em·금색 `#FFD166`·4px 먹 스트로크·페이드 그림자. 카피가 들어가는
  컷은 라벨 블록을 밴드 상단(12.5%)에 앵커해(`top_block(anchor="top")`) 캡션 자리를 만든다.
- **② 화살표·절단선**: `ARROWS`(경위도 tail→tip) → 테이퍼 폴리곤 + 다크 림 + 골드 글로우.
  1795는 3방향(프로이센 W / 러시아 E / 오스트리아 S), 1939는 2방향이 조약선에서 마주친다.
  절단선은 `_seam_geom()`: 1795는 `partition_zones()` 경계끼리 교차한 내부 선(공화국 내부로 클립),
  1939는 `w.line39`. 발광 패스 + 점선 코어 2패스. 라벨 이격은 `LABEL_BIAS`(1080프레임 px).
- **③ 면적 게이지**: `AREA_KM2`(천 km², 발행 면적 기준) → x 132–948, y 1662, 트랙 9px, 금색 그라디언트
  채움, 피크 눈금(1,068k) 고정, 1795·1939는 0 + 적색 빈 바. 좌측 `TERRITORY`, 우측 `1,068,000 km²`.
- **겹침 게이트**: 라벨/카피/지도 라벨/게이지/화살표 5종 상호 겹침 0건(`sheet_qc_v2.json`).
  카피 아래에 영토가 깔리는 폭은 `fill_under`로 따로 기록 — 07(1569) 36%, 10(1795) 24%,
  11·14·15·16은 0%.

## 성경 속 5대 제국 교체기 — 정지 시트 (2026-11-22)

산출물: `$FLIPCUT_ROOT/downloads/flipcut_bible_5empires_sheet.png` (2056×4051, 6.4 MB)
개별 컷: `out_bible/{01_intro,02_egypt,03_israel,04_assyria,05_babylon,06_persia,07_rome}.png` (1080×1920 @1.5x)
검수 기록: `out_bible/sheet_qc.json` · 시트에는 7컷 + 카메라 규칙 패널 + 범례 = 9칸

```bash
python3 bible_data.py          # Cliopatria 행 추출 → data/bible/*.geojson
python3 prep_bible.py          # GIBS 판 2장 (S1 z8, S2 z7) → data/bible_s1_z8 / s2_z7
python3 bible_empires.py sheet # 7컷 + 규칙 패널 + 범례 → downloads 시트
```

### 2단 카메라 (S1 클로즈 ↔ S2 와이드, 컷별 팬 없음)
- **S1** 31.8–39.3°E, 36.6–25.6°N (7.5° 폭): 03 이스라엘/유다(지역 왕국)
- **S2** 25.0–49.0°E, 48.0–12.2°N (24° 폭): 01 인트로, 02 이집트, 04–07 제국
- 예루살렘 핀은 두 단계 모두 같은 지점에 고정되고, 링 색이 해당 제국의 채움색으로 바뀐다.
- `out_bible`의 CAM 칸이 S2 프레임 안에 S1 프레임을 중첩해 규칙을 그대로 보여준다.

### 데이터·검증 (Cliopatria / Seshat, CC BY 4.0, v0.21)
| 컷 | Cliopatria 행 | 면적 | 비고 |
|---|---|---|---|
| 02 이집트 1400 BC | New Kingdom of Egypt −1400..−1301 | 708,814 km² | 가나안~안티오크 포함 |
| 03 이스라엘 900 BC | Kingdom of Israel −900..−801 | 13,747 km² | 분열 왕국 |
| 03 유다 900 BC | Kingdom of Judah −900..−801 | 3,684 km² | 합 17,431 km² |
| 04 아시리아 722 BC | Neo-Assyrian Empire −750..−701 | 479,764 km² | 사마리아는 다음 행(−700..−676)에 포함 — 화살·함락 표식으로 처리 |
| 05 바빌론 586 BC | Neo-Babylonian Empire −600..−551 | 703,405 km² | 예루살렘 포함 |
| 06 페르시아 539 BC | Achaemenid Empire −540..−531 | 3,706,443 km² | 레반트는 아직 바빌론 — 586 형상을 85% 오버레이 |
| 07 로마 AD 100 | Roman Empire 91..105 | 4,263,184 km² | 유대는 6 AD 속주 |

- **historical-basemaps는 배제**: `world_bc1500` / `bc1000` / `bc700`의 Egypt·Assyria·Babylonia·"Kingdom of David and Solomon" 형상이
  `.equals() == True`(면적 동일)로 확인됐다. 기원전 1400/900/722를 구분할 수 없어 쓰지 않았다.
- 기준 교차 확인: 아케메네스 최대 5.55M km²(bc500), 로마 4.26M(100 AD), 신아시리아 최대 1.40M(671 BC) — 통설 면적과 일치.
- 그리스/알렉산더(332 BC) 컷은 제외: Cliopatria의 −333..−332 행이 이집트·메소포타미아를 포함하지 않아(면적 584,874 km²)
  알렉산더 제국 상태가 아니고, −323 행은 사후 분할기다. 깨끗한 데이터가 없어 5제국에 집중했다.
- 03은 분열 왕국(900 BC) 컷이다. 통일 왕국(다윗·솔로몬, c. 1000–930)은 −1000..−901 행(20,072 km²)으로 존재하지만 컷 수를 7개로 묶느라 넣지 않았다.

### 표식 (전부 코드 생성, 결정적)
- 부대 기치: 침공 경로 위 1–2개, 제국색 방패 + 크림 셰브론/별
- 함락 표식: 사마리아(04) · 예루살렘(05–07) · 바빌론(06) 8방 광선
- 예루살렘 핀: 3중 동심 링(제국색) + 십자 틱 + 크림 코어
- 화살: 침공(굵은 실선) / 유배·귀환(점선) — 각각 EXILE·RETURN 라벨
- 현대 국경: Natural Earth admin-0 외곽선, 15% 점선 + 어두운 동반 점선

## 성경 재생목록 시나리오 큐 12편 (2026-11-23)

`scenarios/biblical/` — 렌더할 편을 골라 그대로 넘길 수 있는 에피소드 JSON 12편(85컷).
유닛 60종·지명 175·경로 6·영토 11·팩트 42·구절 111에 전부 묶여 있고, `validate_scenarios.py`가 **PASS 12/12**로 검사한다.

```bash
cd scenarios/biblical
python3 scenario_view.py 02        # 시나리오 → 카메라·핀·폴리라인·유닛 좌표
python3 validate_scenarios.py      # 전수 검증 + index.json
```

상세: `scenarios/biblical/README.md`

## 하이브리드 큐 3편 — `flipcut-hybrid/2.0` (2026-11-23)

지도 컷(map)과 실사 컷인(vignette)을 **한 JSON**으로 구동하는 55~58초 파일럿 3편.
`scenarios/hybrid_v2/`에 스키마(`schema.json`)·빌더·검증기·정지 합성 시트가 있고, 검증 **PASS
(3편 24컷, 16 map / 8 vignette, 오류 0·경고 0)**, 검증기 음성 테스트 **18/18**.

| 파일 | 재생목록 | 길이 | 컷인 |
|---|---|---|---|
| `bible_01_hezekiah_sennacherib.json` | biblical | 55.1 s | 성벽 포위 · 성전 편지 · 밤 진영 |
| `past_01_hannibal_cannae.json` | historical_war | 57.5 s | 사군툼 성벽 · 전날 밤 · 전장 |
| `modern_01_hormuz_tsmc_chokepoint.json` | modern_geo | 55.5 s | 해협 탱커 · 클린룸 |

```bash
python3 scenarios/hybrid_v2/build_hybrid_v2.py
python3 scenarios/hybrid_v2/validate_hybrid.py --json
python3 scenarios/hybrid_v2/selftest_hybrid.py
python3 scenarios/hybrid_v2/preview_vignettes.py     # 컷인 8장 → out_hybrid_v2/
python3 scenarios/hybrid_v2/hybrid_timeline.py       # 타임라인 시트
```

스토리 효과음 8종(`sfx_*`)은 `audio_bank/build_story_fx.py`가 만들고 `story_fx_report.py`가 검사한다.
상세: `scenarios/hybrid_v2/README.md` · `audio_bank/README.md`

## 2026-11-24 (5차) — 깔끔판 공용 모듈 계약 (`render_hybrid.py`)

히스기야 편 전용 수정이 아니라 **모든 시나리오 JSON에 동일하게 걸리는 모듈 상수·계약**이다.

| 계약 | 상수 / JSON 키 | 동작 |
|---|---|---|
| 자막 크기 고정 | `SUB_SIZE=66.0` · `SUB_CAP_TOP=1246.0` | 전 컷 같은 크기·같은 베이스라인. 컷별 축소(`_fit_size`) 폐지, 팝·현재단어 확대도 꺼짐(`SUB_ANIM_SCALE=False`) |
| 구문 폭 | `SUB_MAX_W=920.0` | 920px 초과 구문은 폰트를 줄이지 않고 2~3 단어로 자동 분할(`_enforce_width`) |
| 순수 지도 기본 | `--allow-vignette` 없으면 `map_alt` 로 대체 | 컷인 배경 0개. `map_alt` 없는 컷은 경고 후 컷인 유지 → QC 게이트가 FAIL 로 드러냄 |
| 정속 TTS | `TTS_RATE_PCT=0` | 컷 길이를 넘기는 컷이 있을 때만 +2 % 까지 (`episode_rate`) |
| BGM 단독 | `SFX_ON=False` (`--sfx` 로 복원) | 신스 SFX 0건, 베드 하나만 ducking → −14 LUFS |
| P1① 경로 라벨 | `"route_label": {"text": "{km} KM", "at": 0.56, "sub": "A → B"}` | `{km}` = 핀 간 대권 거리 자동. 화살촉 2겹 글로우(`draw_route_label`) |
| P1② 반전 스탬프 | `"strikes": [{"t", "kind":"x|strike|not", "lon","lat", "size","width","label","dx","dy","label_pos"}]` | 붉은 X · 취소선 · NOT 문구(`draw_strike`). `beats` kind `x/not/strike` 도 인정 |
| P1③ 그레인 | `PARCHMENT_GRAIN=0.022` | 지도 판에 곱셈 그레인(상대 MAD ~1.75 %). UI·자막은 그 위에 그려 대비 유지 |

QC 게이트도 함께 내재화: `자막 전 컷 고정 크기/고정 y(편차 0.00px)`, `자막 구문 폭 ≤920`,
`P1① 라벨 잉크 ≥600px / 화살촉 halo ≥34px`, `P1② 스탬프 적색 ≥400px`, `P1③ 그레인 1.5~2.5 % MAD`.
측정은 **인코드된 MP4 를 다시 디코드**해 세고, 라벨·스탬프 좌표는 그리기와 QC 가 같은
`route_label_geom` / `strike_geom` 를 쓴다(좌표가 둘로 갈라지지 않게).

메모리: 판이 3159×5616 이라 full-float 행렬은 1.45 GB 컨테이너에서 OOM 이 났다.
`bible3b_video.grade_wh`(384행) · `sea_land_grade`(512행)를 스트립 처리로 바꿔 결과 픽셀은
그대로 두고 상주 메모리만 낮췄다.

## 2026-11-24 (6차) — 지도 위 연출 규칙 (`render_hybrid.py`)

"에셋이 작았다 커졌다" · "다른 거랑 겹친다"는 지적 8건을 **편 땜질이 아니라 모듈 규칙**으로 바꿨다.

| 규칙 | 상수 / 함수 | 동작 |
|---|---|---|
| 접지 그림자 0 | `UNIT_SHADOW=False` · `composite_unit(shadow=…)` | `ut["ground"]`(발밑 타원 3겹)를 합성하지 않는다. 컷인 유닛의 타원 그림자도 삭제 — 어떤 scene 에서도 0px |
| 유닛 모션 v4 | `unit_pose()` · `UNIT_FADE_S=0.25` · `unit_slide_u()` | 정사이즈(1.00) + 0.25s 알파 페이드인 + ease_in_out 좌표 슬라이드만. 팝(0.45→1.12)·기울기(±4°)·바운스(7.5px)·스쿼시·먼지·착지 링 전부 제거 |
| (재현용) 4단 모션 | `_unit_pose_stage4()` | `--legacy-look` 비교 시트에서만 |
| 자막 하드 스왑 | `Subtitle.chunks_drawn(t)` | 현재 구문 1개만 그린다. 이전 구문 크로스페이드 삭제 — QC 가 전편 프레임에서 2구문 0 확인 |
| 유닛 자리 예약 | `_unit_plan()` · `UNIT_CLEAR=10` · `unit_avoid_at()` | 컷당 1회 경로 전체를 라벨에서 10px 이상 띄우고(화면→좌표 이동), 필요하면 sin(πf) 횡이동 아크. 물 위에 서면 감점(`unit_ground_water`). 30fps 전수 재확인 |
| 배지→유닛 순서 | `draw_map_extras` | 카운터는 유닛 rect 를 avoid 로 받는다 — 병력을 덮지 않는다 |
| 오프닝 자리 | `opening_layer(avoid=…)` | 헤더·핀·자막이 빈 상단 슬롯에 앉힌다(잉크 bbox 로 잘라 캐시) |
| 경로 라벨 판독 | `ROUTE_LABEL_INK=#F8F1E3` · `ROUTE_LABEL_STROKE=4.2` | 주황 영토 위에서도 읽히는 크림 화이트 + 두꺼운 먹 스트로크 |
| 컷 진입 무음 | `GAP_LEAD_CAP=0.20` · `UNIT_M0=0.00` | 이어지는 컷은 0.20s 안에 자막, 컷 시작과 동시에 유닛 페이드인(첫 컷만 0.0s) |

QC 게이트(신규·개정): `자막 동시 2구문 0프레임`, `유닛 발밑 그림자 0px(합성 40표본)`,
`유닛 크기 편차 0.00px`, `유닛 팝/기울기/바운스/스쿼시/먼지/링 = 0`, `유닛 알파 페이드인 0.25s`,
`컷 진입 자막 ≤0.20s · 유닛 ≤0.25s`, `유닛·라벨 교차 0(전 프레임·10px 여유)`,
`P1① 경로 라벨 판독(크림÷먹테두리 ≥4.5:1)`.
`--max-seconds` 프리뷰 스트립 간격은 `STRIP_STEP=0.5s`.

## 2026-11-26 (7차) — docu FX v4.1: 솜다발 실오라기 · 화구 크러스트 균열

문서형(다큐) 폭발 스프라이트의 남은 두 갭을 닫았다. 레퍼런스는 Coggnize
「Japan Surrendered For Something Far More Terrifying Than Nukes!」 0:58~1:04의
히로시마·나가사키 폭발 컷(공개 영상, 프레임 스텝으로 실측만 수행 — 이미지·영상 파일은
저장소에 넣지 않는다). 모든 픽셀은 `docu_fx2.py`의 NumPy/Pillow 절차 생성이다.

| 갭 | v4.0 | v4.1 |
|---|---|---|
| 솜다발 | spoke 위에 원을 이어 찍은 **둥근 솜뭉치**(`_puff_mask`) — 경계가 일정해 '도장 덩어리'로 읽힘 | 0.1 R 안팎의 **짧은 실오라기를 4겹**으로 쌓음(`_shingle_mask`: 극좌표 각도 bin = 가닥 하나). 가닥마다 시작·끝 반경·밝기가 달라 바깥이 길이가 제각각인 털 끝으로 풀린다 |
| 솜 색 | 균일한 아이보리 → 도넛처럼 평평 | **가닥별 회색/아이보리 톤**(`sprof`·`samp`) + 위-왼쪽 방향광 → 회색 음영 그라데이션 |
| 화구 균열 | 큰 꽃잎 골만 얕게 | **보로노이 덩이 이음새**(`_voronoi_seam`, 44셀) → 촘촘한 호박색 균열 + 크러스트 근처 근흑 균열 |
| 크러스트 | 두꺼운 적갈색 띠 | 얇고 들쭉날쭉한 **근흑 테두리** + 내부 고주파 검은 홈 |
| 화구–솜 경계 | 갈색 그을음만 | 화구 **위에** 반투명 회색 베일(`layer_spray_veil`) |

재생성·검증(전부 통과):

```
python3 docu_fx2.py            # FX 11종 재생성 → manifest 124 assets (11 replaced)
python3 docu_fx2.py --check    # 11 sets · failures []
python3 docu_bank_qc.py        # assets 124 · failures 0 · warnings 0
python3 assets_docu/docu_selector.py --test   # 124 assets · events 12 · prop rules 19 · failures 0
```

영향 범위: `fx_explosion_{small,medium,large,cinematic}_docu` 4종 + 같은 레이어를 쓰는
`fx_fireball_docu`(총 106프레임 + `manifest.json`). 대조 시트·FX 시트·8초 테스트 MP4는
`downloads/assets_docu_coggnize_compare_sheet.png` · `_v4_fx_sheet.png` ·
`_v4_fx_test.mp4` · `_v4_fx_strip.png`로 재생성했다.

경로 상수(`ROOT`·`DOWN`·`FFMPEG`·폰트)는 `FLIPCUT_ROOT` / `FLIPCUT_DOWNLOADS` /
`FLIPCUT_TMP` / `FLIPCUT_FFMPEG` / `FLIPCUT_FONTDIR` 환경변수로 덮어쓸 수 있고,
기본값만 워크스페이스 규약을 따른다. 남은 차이는 원본 720p 영상 압축으로 가닥이
뭉개진 정도 — 확대하면 우리 스프라이트가 더 선명하고 화구 덩이가 조금 옅다.
