# FlipCut — 로컬 제작 엔진 스냅샷 (2026-11-24 기준)

`@globeflipx` 무인 숏폼 파이프라인의 실제 제작 코드·에셋·데이터·QC 게이트를 GitHub로 옮긴 스냅샷이다.
이전까지 저장소에는 v2core 시네마틱(`ggt_template/v2core`)만 있었고, 2026-11-20 이후
고정 지도·영토 타임랩스·성경/전쟁/현대 3대 재생목록·**GGT 1:1 순수 지도형**을 만든
`render_hybrid.py` 계열은 로컬에만 있었다. 이 PR이 그 전체를 올린다.

## 구성

```
flipcut/
  timelapse/                     제작 엔진 (JSON 1개 → 55~58초 1080×1920 MP4)
    render_hybrid.py             통합 렌더러 — 검증→TTS→화면→오디오→QC 5단계
    bible3b_video.py             base_plate / warp / unit_tiles (지도 판·카메라 창)
    bible_empires.py             Cam / measure / paste_text
    civ_sheet.py                 header / banner / header_fog
    docu_*.py                    컷인 배경·다큐 스프라이트·스타일 시트
    story_fx.py                  컷인용 6종 이펙트 시간축 구동
    ggt_1to1_sheet.py            GGT 실프레임 vs 내 렌더 1:1 비교 시트
    ggt_1to1_stills.py           비교용 정지 프레임 추출
    ggt_style_sheet.py           GGT 문법(GGT_ON) 시안 시트
    anim_flag*.py                국기 채움 애니메이션(@histomex 규격)
    bible_story_*.py             성경 1편=1사건 스토리(히스기야 등)
    data/                        베이스맵·경계(Cliopatria·CShapes·NE)·국기 등 입력
    assets_docu/ assets_civ/     다큐 스프라이트·컷인 배경·문명 에셋 뱅크
    stylegen/ anim/ anim_flag/   스타일 프리셋·유닛 스프라이트·국기 플레이트
    audio_bank/                  CC0 오디오 26종 + 팔레트
    geo_bank/ fact_bank/         지명·팩트 뱅크
    scenarios/                   시나리오 JSON + 하이브리드 v2 스키마/검증기
    qc/                          QC 산출물(리포트·시트)
    README.md / CIV_STYLE.md / DOCU_STYLE.md / STORY_FX.md / PLAYLIST_BANKS.md
  research/
    ggt_deep_channel_bible.md    GeoGlobeTales 168편 전수 바이블
    ref_territory/               @histomex·GeographyandSpace 실측(measurements.md)
    format_research/             30채널 포맷 실측 + EXPRESSION_STYLES_REPORT
    ggt_deep_analysis/ ggt_recent_analysis/ ggt_precision/   프레임 단위 분석 캡처
  episode_workspaces/
    ggt_1to1/                    GGT 1:1 비교 작업 JSON·로그 (프레임 PNG 제외)
    fb_lite/                     프랑스-브라질 Lite 제작 작업분 (코드·스토리 JSON)
    ggt_v2/                      v2core 로컬 작업분 (코드·JSON)
  legacy/                       2026-11-13~14 초기 작업 공간 (코드·에셋·정지 스틸)
    geoglobe/ geoglobe2/ geoglobe3/   GGT 레퍼런스 추출과 첫 문법 시도
    incheon/ incheon_80s/            인천 80초 편 반려 전 작업분
    stills/ stills_check/ stills_polish/ mapunites/ sheets/   스틸·유닛 시트
```

## 실행

```bash
cd flipcut/timelapse
python3 render_hybrid.py scenarios/hybrid_v2/bible_01_hezekiah_sennacherib.json \
        --out hezekiah_55s.mp4
python3 render_hybrid.py <json> --plan-only      # 검증 + 타임라인만
python3 render_hybrid.py <json> --stills         # 컷별 대표 정지 1장
python3 render_hybrid.py <json> --ggt-1to1 ...   # GeoGlobeTales 1:1 모드
python3 render_hybrid.py <json> --out x.mp4 --allow-vignette   # 컷인 잠금 해제
```

기본 렌더는 **100 % 순수 지도형**(`map_only`)이다. 컷인(vignette) 컷은 `--allow-vignette`
없으면 지도 클로즈업으로 대체된다. `--ggt-1to1`은 플래그 하나로 GGT 문법 6종(색감·
헤더 제거·문장 자막·굵은 노란 점선·0~3초 훅·측정 눈금)을 켠다 — 플래그 OFF면 픽셀 동일.

## 2026-11-24 반영분 (5차~8차)

- **자막 고정**: `SUB_SIZE` 66px · `SUB_CAP_TOP` 1246 고정, 920px 초과 구문은 폰트 축소
  대신 2~3 단어 자동 분할. 컷별 크기·y 흔들림 0px.
- **순수 지도 잠금**: `apply_map_only()` — 컷인 컷을 `map_alt`로 대체, `render_mode=map_only`.
- **정속 TTS·BGM 단독**: `TTS_RATE_PCT` +0 %, `SFX_ON=False`, 베드 −14 LUFS.
- **유닛 그림자 제거**: `composite_unit(shadow=False)` 기본 — 발밑 접지 타원·투사 그림자 0px.
- **유닛 모션 정리**: 정사이즈 1.00 + 0.25s 알파 페이드인 + ease_in_out 슬라이드.
  팝(0.45→1.12)·기울기·바운스·스쿼시·먼지·착지 링 제거.
- **자막 하드 스왑**: `Subtitle.chunks_drawn(t)` — 동시 2구문 0프레임.
- **`ggt_plate_grade`**: 위성 RGB를 버리던 `grade_wh` 회갈색 재칠을 건너뛰고 실제 위성 색
  (채도 1.12·감마·국소대비)을 살리고 바다만 `GGT_SEA #085161` 청록으로 눕힌다(수심 결 15 % 보존).
- **경로·라벨**: `GGT_ROUTE_W` 7px / dash 34·22 노란 점선 + 양 끝 측정 눈금,
  `860 KM` 52px + 지명 56px. 숫자는 흰 잉크 + 이중 후광(대비 4.78:1 → 10.8:1).
- **GGT 자막**: `GGTSubtitle` 40px Montserrat-Medium 문장형(5~7단어), y 1452~1520 고정,
  금빛 카라오케·팝·대문자 OFF.
- **줌 리듬**: 로그 스케일 Catmull-Rom(`_series_cr`/`_kf_log`) — 단 경계에서 속도가 0이 되지 않는다.
- **개막 프레임**: 훅·첫 자막 첫 프레임 100 % (빈 화면 0/300 실측).

## QC 게이트 (렌더 후 인코딩 MP4를 다시 디코드해 전수 측정)

`qc_report.json`에 남는 판정: 자막 크기·y 편차 0px / 구문폭 ≤920 / 동시 2구문 0 /
유닛 발밑 그림자 0px / 유닛 교차 0 / 하단 y≥1580 침범 0 / 자막 싱크 오차 0프레임 /
자막 대비 ≥4.5:1 / 정지 프레임 0 / 빈 화면 0 / 바다·육지 실측색 / 카운터–영토 경계 교차 0 /
그레인·블룸·비네트 범위 / −14.0 LUFS·−1.0 dBTP.

## 이 스냅샷에서 뺀 것 (사용자 지시: 50MB 초과·미디어 렌더·캐시·tmp만 제외)

- `legacy/*/out/`·`frames/` 렌더·프레임 덤프 — 같은 작업 공간의 코드·`assets/`·정지 스틸은 포함.

- 미디어 렌더: `*.mp4 *.wav *.mp3` 924개 (컷별 TTS·인코드 산출물) — 소스에서 재생성 가능.
- `out_*` / `week` / `verify_week` / `tmp` 안의 프레임 PNG·JPG 979장 (렌더 프레임 덤프).
  같은 폴더의 `qc_report.json`·시트 메타·로그는 포함했다.
- `__pycache__`, `*.pyc`, `*.bak*` 백업 4개.
- 50MB 초과 2건: `timelapse/data/cliopatria/cliopatria_polities_only_v021.geojson` (172.9MB),
  `episode_workspaces/ggt_v2/bin/ffmpeg` (172.7MB 바이너리).

## 아직 미착수

- 지도 판 고급화(스무딩·Hillshade) — 착수하지 않았다. 현재 판은 위성 원본 + `ggt_plate_grade` 보정까지다.
