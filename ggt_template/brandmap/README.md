# BrandMap — 지도 + 브랜드 로고 누적 템플릿

`@맵리지Mapledge` 스타일의 **한 국가 위에 행정구역을 하나씩 채우고, 그 지역에 본사를 둔
기업의 실제 로고를 얹어 쌓는** 숏폼 포맷입니다. `@globeflipx` 글로벌 영어 채널 스펙
(1080×1920 / 30 fps)으로 3편 세트를 찍었습니다.

| 편 | 제목 | 행정구역 | 브랜드 (8) | 길이 |
|---|---|---|---|---|
| `japan_brands` | The Brands That Keep Japan Alive | 도도부현 (JP-xx) | Toyota · Suzuki · Nissan · Honda · Panasonic · Nintendo · Mazda · TOTO | 29.8 s |
| `germany_brands` | The Brands That Keep Germany Alive | 주/Land (DE-xx) | BMW · adidas · Mercedes-Benz · SAP · BASF · thyssenkrupp · Beiersdorf (NIVEA) · Volkswagen | 29.6 s |
| `usa_brands` | The Brands That Keep America Alive | 주 (US-xx) | Microsoft · Apple · ExxonMobil · Walmart · Coca-Cola · Procter & Gamble · Ford · IBM | 32.0 s |

검수 시트: `downloads/flipcut_brandmap_sheet.png` (일본, 확정), `downloads/flipcut_brandmap_de_sheet.png`,
`downloads/flipcut_brandmap_us_sheet.png`.

## 구성

| 파일 | 역할 |
|---|---|
| `modules/brandmap.py` | 공용 모듈. admin-1 지오메트리, 누적 하이라이트, 지오-락 로고 덱(팝·단위 내 접합), 국가 포커스 리프트/외곽선 |
| `brandmap/build.py` | 스펙 → 카메라 플랜 → 스틸/시트/clip + 기계 QC + 설명란 생성 |
| `brandmap/spec/*.json` | 편별 스펙(지역·브랜드·자막·카메라·근거 URL) |
| `brandmap/descriptions/*.txt` | 유튜브 설명란(본사 주소·출처 + 지도 크레딧 + 상표 고지) |
| `tools/fetch_brand_logos.py` | Wikimedia Commons에서 실제 로고 PNG(투명) 확보 + `assets/brandmap/logos/manifest.json` |
| `tools/prep_region_plates.py` | 지역 위성판(NASA GIBS z8, PD) — `japan_bm8` / `germany_bm8` / `usa_bm8` / `usa_wide_bm8` |
| `tools/sync_brandmap_licenses.py` | 로고·위성판 라이선스 행을 `ASSET_LICENSES.json`(+`.md`)에 동기화 (`--check`로 검사) |

### 재사용한 공용 자산 (새로 짠 것 없음)

- `modules.core` — `build_mercator` / `crop_basemap`(지역 플레이트 스택) / `Cam` /
  `plan_glides` / `pose_at`(hold drift) / `text_sprite`
- `modules.demo_render.render_still` — 공장 스틸 호스트(그레이드·바다 마스크·모듈 핸들러)
- `modules.boundary.fill_rings` — 실제 촬영 해안선에 클립되는 하이라이트 채움
- `modules.basemap_region` — 카메라를 덮는 가장 정밀한 플레이트 자동 선택

## 실행

```bash
cd ggt_template
python3 tools/fetch_brand_logos.py                    # 로고(최초 1회, 재실행 시 캐시 유지)
python3 tools/prep_region_plates.py japan_bm8         # 지역 위성판
python3 tools/prep_region_plates.py usa_bm8 usa_wide_bm8   # (한 번에 두 장은 OOM — 한 장씩)
python3 brandmap/build.py brandmap/spec/japan_brands.json \
        --sheet /workspace/downloads/flipcut_brandmap_sheet.png \
        --qc /tmp/qc.json                              # QC 실패 시 exit 1
python3 brandmap/build.py brandmap/spec/japan_brands.json --stills 3.95,9.2
python3 brandmap/build.py brandmap/spec/japan_brands.json --clip /tmp/japan_brands.mp4
python3 brandmap/build.py brandmap/spec/japan_brands.json \
        --description brandmap/descriptions/japan_brands.txt
```

## 오디오 — TTS 내레이션 + BGM/SFX

포맷은 무음이었습니다(기존 3편은 영상만). 유튜브 YPP '반복적 콘텐츠' 판정은 편별
내레이션·해설이 있는지로 갈리므로, 공장의 기존 음성 모듈을 그대로 붙였습니다.

| 편 | 내레이션 | 발화 비율 | 최종 mp4 (ebur128) |
|---|---|---|---|
| 일본 | **11줄 · 12.3 s** (audio-first) | 41.4 % | **-14.6 LUFS · TP -2.1 dBTP · LRA 3.8** |
| 독일 | 7줄 · 14.7 s | 49.8 % | **-14.6 LUFS · TP -2.2 dBTP · LRA 8.6** |
| 미국 | 7줄 · 14.3 s | 44.6 % | **-14.6 LUFS · TP -2.1 dBTP · LRA 8.7** |

```bash
cd ggt_template
python3 brandmap/audio.py brandmap/spec/japan_brands.json --wav /tmp/mix.wav   # 음성만 검수
python3 brandmap/audio.py brandmap/spec/japan_brands.json --wav /tmp/mix.wav \
        --plan /tmp/plan.json            # audio-first: 테이크 측정 → 시각 시간 산출 (JSON)
python3 brandmap/build.py brandmap/spec/japan_brands.json --audio /tmp/mix.wav  # 위와 동일 + 검증
python3 brandmap/build.py brandmap/spec/japan_brands.json --mp4 out.mp4         # 렌더 + 먹스
python3 brandmap/build.py brandmap/spec/japan_brands.json --mp4 out.mp4 \
        --sheet04 sheet.jpg                                                     # 전달 mp4에서 0.4 s 시트
```

### 스펙의 `narration` 블록

```jsonc
"narration": {
  "voice": "M1", "speed": 1.1,
  "bgm": "assets/audio/bgm_docu_suspense_loop_01.wav",   // 저장소 내 CC0 루프
  "bed_db": -22.0, "lift_db": 8.0,                       // 목소리 대비 / 무발화 구간 리프트
  "target_lufs": -14.5, "max_tp": -2.0,
  "timeline": "audio-first",                             // 일본: 시각 시간을 음성에서 역산
  "hook_t": 0.30, "hook_gap": 1.00, "beat_min": 2.60, "beat_gap": 0.45,
  "outro_gap": 1.50, "outro_lead": 3.45, "cta_gap": 0.75, "tail": 1.00,
  "lines": [
    {"role": "hook",  "t": 0.30, "text": "Eight brands hold Japan together. You know all eight."},
    {"role": "beat",  "t": 3.87, "text": "Toyota in Aichi."},
    {"role": "beat",  "t": 6.47, "text": "Suzuki in Shizuoka."},   // …8개, 브랜드당 1줄
    {"role": "outro", "t": 25.52, "text": "Eight brands. Eight prefectures."},
    {"role": "cta",   "t": 27.72, "text": "Which brand did I miss?"}
  ],
  "measured": {"speed": 1.1, "durations": [2.57, 0.69, 1.03, …], "candidates": [[…]]}
}
```

- **audio-first (일본 1편, `--plan`)**: ① 줄마다 테이크를 3개 뽑아 **중앙값**을 채택(엔진의 길이 예측이
  확률적이라 같은 문장이 0.52 s와 0.91 s로 갈렸고, 짧은 쪽은 음절이 잘렸습니다) → ② 실측 길이로
  타임라인을 풀고 → ③ 그 값을 스펙에 **저작값으로 굳힙니다**. 각 브랜드의 `t_on`이 곧 그 줄의 시작
  시각이고, `logo_lead: 0.0`이라 로고 팝도 같은 프레임에서 시작합니다(카메라는 `arrive_lead` 0.2 s 전 도착).
  `measured.durations`는 QC용 대조군: 합성된 테이크가 ±0.02 s 넘게 어긋나면 믹스가 exit 1.
- **저작 모드(독일·미국)**: 영상이 정한 29.6/32.0 s 안에 말이 들어가는 쪽(공장의 `authored` 모드). 줄은
  비트 그리드 위에 놓입니다.
- **검증(`audio.validate`)**: 첫 줄 0.60 s 이내, 줄 순서, 컷 밖 시작 금지, `?`로 끝나는 댓글 유도,
  **8개 로고의 브랜드명이 실제로 발화되는지**, 그리고 **비트 줄 수 = 지역 수 + 각 비트 줄의 시작 = 그 지역의
  `t_on`** — 하나라도 빠지면 빌드가 exit 1.
- **줄 겹침**(`overruns`): 앞 줄 끝이 다음 줄 시작을 0.05 s 안으로 침범하면 실패.
- **본문 자막**(`beat_captions: true`): 비트마다 `Toyota — Aichi` 한 줄을 하단 밴드(CAP_Y 1400, 바다 위)에
  음성 0.1 s 전부터 띄웁니다. 무음 스크롤 시청자가 로고만 보고도 브랜드·현을 읽습니다. 아웃트로
  `8 brands, 8 prefectures` 뒤에는 스펙의 `cta_caption`을 같은 밴드에 띄웁니다(별도 배너 없음).
- **동기 검수 도구**: `brandmap/verify_sync.py`(voice/mix/mp4 3중 온셋 대조 + 엔벨로프 차트),
  `brandmap/sync_strip.py`(전달 mp4에서 브랜드별 t_on±프레임 8×4 스트립), `brandmap/probe_tts.py`(줄별 실측).

### 왜 VO 컴프레션인가

이 포맷은 발화가 45 %뿐이고 3–4 s짜리 빈 구간을 베드가 메웁니다. 무압축 M1 테이크는
크레스트가 18–22 dB라, -14.5 LUFS까지 게인을 올리면 플로시브가 트루피크 상한을 4–5 dB
넘고 리미터가 SFX가 아니라 **목소리**를 깎습니다. 그래서 VO만 3.5:1 @ -25 dB
(attack 5 ms · release 120 ms · knee 6 · makeup +3.5 dB)로 다듬은 뒤,
게인 + 트루피크 리미터를 **파일에 대고 반복 측정**해 -14.5 LUFS에 수렴시킵니다
(`audio.master`, 2패스에서 수렴). 리미터는 목표보다 0.4 dB 낮게(-2.4 dB) 걸어
AAC 인코딩 오버슈트(≈0.2 dB)가 mp4에서 -2.0 dBTP를 넘지 않게 합니다.

### SFX는 그래픽에 붙습니다

`audio.sfx()`가 비트 그리드에서 이벤트를 만듭니다: 훅 타이틀 `stamp`(-12 dB),
지역 채움 `fill`(-17 dB), 로고 팝 `popb`(-24 dB, fill +0.22 s), 아웃트로 컷 `whoosh`(-20 dB),
마지막 자막 `label`. 전부 `modules.narrate._sfx_bank`의 합성 음원이라 추가 라이선스가 없습니다.
베드는 저장소의 `bgm_docu_suspense_loop_01`(합성 CC0)이고, 발화 구간에서 목소리 -21.9 dB,
빈 구간에서 +8 dB로 올라갑니다(실측 `bed_vs_voice_gap_db` -14.3 dB).

### 렌더 (청크)

이 박스(2 vCPU)에서 1080×1920 한 프레임이 2.1–3.6 s(`basemap_style.satellite_finish`가 병목)라
한 편이 33–36분입니다. 셸 한 번이 5분이므로 `brandmap/render_chunks.py`가 짧은 세그먼트(기본 64프레임)
로 잘라 예산 안에서 이어 돌고, 전부 차면 concat(`-c copy`) → 먹스까지 합니다.
```bash
python3 brandmap/render_chunks.py brandmap/spec/usa_brands.json \
        --out /workspace/downloads/brandmap_us.mp4 --work /tmp/bm_us --budget 240
```
- 세그먼트는 `.part.mp4`로 쓰고 완료 시 rename — 중간에 죽은 파일을 다음 호출이 신뢰하지 않습니다.
- **세그먼트 길이(`--seg-frames`)는 도중에 바꾸지 마세요.** 재개는 인덱스로 하므로 길이가 섞이면
  같은 구간이 두 번 들어갑니다(이번에 56→40으로 바꿔 3편의 앞부분에 중복이 생겼고, 프레임 대조로 찾아 제거했습니다).
- 마지막 세그먼트가 x264 flush에서 몇 프레임 짧게 나올 수 있어 `audio.mux_exact`가 오디오를
  영상 길이에 맞춰 자릅니다(영상 스트림은 copy).

### 훅 타이틀 자동 축소

84 px 고정이면 "KEEP GERMANY ALIVE"가 1 100 px로 프레임 밖까지 나갔습니다(일본 942 px, 미국 1 058 px —
자막 안전 여백 920 px 초과). `title_sprites`가 자막과 같은 규칙으로 920 px에 맞출 때까지 줄입니다
(독일 66 px, 미국 74 px, 일본 76 px).

## 스펙 필드

```jsonc
{
  "slug": "japan_brands",
  "country": "Japan",            // Natural Earth admin-0의 ADMIN
  "unit_name": "region",         // 설명란 문구용(region / state)
  "col": "#EAB308",              // 하이라이트 단색
  "alpha": 0.94, "outline": 4,
  "logo_w": 205,                 // 기본 로고 폭
  "logo_min": 165, "logo_max": 215,   // 지역 폭 보정 클램프(미국처럼 큰 주는 240–360)
  "lift": 0.09,                  // (선택) 대상국만 살짝 밝게 — 내륙국 훅의 실루엣용
  "border": {"col":"#FFFFFF","alpha":0.5,"w":3},   // (선택) 국가 외곽선
  "hook":  {"lon":136.4,"lat":36.9,"hd":16.4,"kicker":"JAPAN",
            "title":["THE BRANDS THAT","KEEP JAPAN ALIVE"],"t0":0.45,"t1":2.85,"hold_to":2.75},
  "arrive_lead": 0.20,            // (선택) 비트 시작 몇 초 전에 카메라가 도착해 있을지 (기본 0.55)
  "hold_beat": 1.35,             // (선택) 비트에서 같은 자세를 붙들 시간 (기본 1.35)
  "outro": {                      // 1컷이면 dict, 여러 컷이면 list. cut:true = 하드 컷
    "name":"JAPAN","arrive":25.2,"lon":134.90,"lat":35.00,"hd":15.2,"hd1":14.8,
    "caption":"8 brands,\n8 prefectures","caption_t":[25.45,29.35]
  },
  "regions": [{
      "key":"toyota", "iso":"JP-23", "name":"Aichi",
      "lon":137.156, "lat":35.082,        // 본사 좌표(폴리곤 안인지 빌드가 검사)
      "t_on":3.55,                        // 채움 시작(로고는 +0.22 s)
      "cut": false,                       // true면 이 비트부터 새 카메라 세그먼트(하드 컷 + 푸시인)
      "cam":{"lon":137.25,"lat":35.0,"hd":6.0},
      "brand":{"key":"toyota","file":"assets/brandmap/logos/toyota.png",
               "crop":[0,0,1,0.845]},     // 선택: 파일 내 크롭(혼다=엠블럼, 벤츠=별)
      "caption":"Toyota — Aichi"
  }],
  "total": 27.4, "fps": 30,
  "sheet_times": [1.3, 4.0, 6.6, 9.2, 11.8, 14.4, 17.0, 26.0],
  "sources": [{"brand":"Toyota","hq":"1 Toyota-cho, …","url":"https://…"}]
}
```

- **자막**: `caption`은 `\n`으로 줄바꿈 가능. 각 줄은 좌우 80 px 안전 여백(920 px)에 맞춰
  자동 축소하고, 그래도 넘으면 `CAPTION_EDGE`로 QC 실패.
- **비트 리듬**: 훅(와이드 + 타이틀 2.4 s) → 지역 1개/2.6 s(도착 `arrive_lead` 초 전, 채움 0.42 s,
  로고 팝 0.34 s, 홀드 `hold_beat` 초) → 아웃트로.
- **아웃트로 문법**: **한 번의 연속 풀백**이 기본입니다. 마지막 비트 프레임에서 벨트 전체가 한
  프레임에 들어오는 가장 타이트한 프레임(`hd` 13–16)까지 빼면서 8개 로고가 전부 화면에 남습니다
  (일본 25.4 s, `hd 6.0 → 15.2`; 현 폭 합이 9.8°라 그보다 당기면 부산물이 잘립니다).
  초판은 동/서 2컷 + 하드 컷이었는데, 컷 순간 절반이 사라져 `8 brands` 자막과 어긋났습니다.
  여러 컷이 정말 필요한 경우는 한 프레임에 큰 로고가 도저히 안 들어갈 때뿐입니다(미국 GA–NY 10.7°).
- **한 벨트 = 한 줌**: 비트 `hd`를 전부 같게 두면(일본 6.0) 비트 간 이동이 **순수 팬**이 되어
  덱이 지도와 함께 강체로 움직입니다. 팬이 비트보다 길면 `arrive_lead`·`hold_beat`로 도착 시간을
  당겨, 새 로고가 뜨자마자 다음 이동에 밀려나지 않게 합니다(일본 도쿄→오사카 4.2° 되돌아감).
- **하드 컷 비트(`"cut": true`)**: 대륙 크기 국가는 비트 간 거리가 10–23°라 하우스 팬 상한
  (0.35 H/s)으로는 2.6 s 비트에 글로브가 물리적으로 못 들어갑니다(텍사스 비트에 9 s 글라이드가
  배정됨 → 채움이 네바다 위에서 터짐). `cut`은 세그먼트를 끊고, 세그먼트 시작은 **16 % 넓게
  + 살짝 축외**에서 푸시인해 정지 화면이 되지 않게 합니다.
- **덱 = 지오-락**: 로고는 화면 오프셋이 아니라 **경위도에 못 박힙니다**.
  · **앵커**: `unit_seat()`이 그 행정구역 폴리곤을 로컬 등장방형(1단위 = 위도 1°)으로 래스터화하고
    `scipy.ndimage.distance_transform_edt`로 **최대 내접원 중심(pole of inaccessibility)**을 찾습니다.
    스펙의 `lon/lat`은 "폴리곤 안" 검증용일 뿐, 그리기는 이 중심을 씁니다.
  · **크기**: 중심에서 국경까지 동/서/남/북 네 방향 거리를 재고(`clr`), 잉크+키라인 박스가 그 안에
    들어가는 최대 폭을 **지도 각도(°)로** 풉니다(`mark_fit`). 그러고도 네 모서리를 폴리곤에 직접
    넣어 보고(`inside`), 모서리가 걸리면 4 %씩 줄입니다 — 테이퍼진 해안(가나가와·도쿄만)에서
    사각형이 모서리로 새는 것을 막는 마지막 판정입니다.
  · **줌 연동**: 렌더는 `w = geo_w · H / hd` 하나뿐입니다. 팬하면 지도와 같은 프레임에 같이 움직이고
    (1 px 오차 없음), 줌아웃하면 **지도 축소 배율 그대로** 작아집니다.
  · **레이아웃·삭제·클램프 없음**: `solve_layout`(세로 캐스케이드)·`resolve`·`MAX_SHIFT`/`PULL`
    (밀리거나 가장자리면 미표시)·`_edge_alpha`(가장자리 페이드)·y 클램프는 전부 **삭제**했습니다.
    각 마크가 제 폴리곤 안에 들어가므로 이웃 현 로고와 겹칠 수 없고(땅이 갈라놓음), 화면 밖으로
    나가는 마크는 제 땅과 함께 프레임 밖으로 미끄러져 나갑니다(스프라이트가 프레임에 클립됨).
  · **한 현에 두 브랜드**(독일: 바이에른 BMW+아디다스): 그 현의 세로 여유를 행 수만큼 나눠 각자
    한 밴드를 받습니다 — 여전히 폴리곤 안, 화면 오프셋 아님.
  · 스프라이트 폭은 64 px 미만 1 px, 150 px 미만 2 px, 그 위 4 px 단위로 양자화(프레임마다 새
    스프라이트를 만들면 시트 렌더가 OOM).
- **로고 크기 상한**: 스펙 `logo_w`는 **비트 스케일에서의 픽셀 상한**입니다(`geo_w`로 환산해 비교).
  실제 크기는 대개 그 현의 내접 여유가 결정합니다 — 도쿄(작음)의 혼다가 아이치의 토요타보다 작은
  것은 버그가 아니라 지리입니다. 비트 `hd`가 넓을수록 마크는 작아집니다(일본 `hd 6.0` 정착 기준
  토요타 156 · 스즈키 140 · 마쓰다 150 · TOTO 110 · 닌텐도 90 · 닛산 67 · 파나소닉 62 · 혼다 45 px).
- **로고 키라인**: 잉크 휘도 < 115인 검정/진파랑 마크는 흰 die-cut 2.6 %, 컬러 마크는 1.8 %.
- **요소 수명**: `b`(페이드아웃 시각)는 스펙 `total`이다(기본 20 s를 쓰면 27 s 편의 아웃트로에서
  하이라이트·덱이 통째로 사라짐).
- **국가 포커스(`lift` + `border`)**: 일본은 바다가 국가를 그려주지만 독일·미국은 이웃 나라와
  같은 위성 톤이라 훅에서 "어디가 그 나라인지"가 안 보입니다. `lift`는 admin-0 폴리곤 안쪽만
  9 % 밝게(바다는 손대지 않아 해안 헤일로 없음), `border`는 외곽선을 그림자+흰선으로 그립니다.
  일본 스펙은 두 값을 쓰지 않습니다(확정 시안 그대로).

## 기계 QC (`build.qc`)

0.25 s 간격으로 전 구간을 훑어 아래를 검사하고, 하나라도 걸리면 exit 1:

| 코드 | 의미 |
|---|---|
| `PIN` | 마크 잉크 중심이 `camera(seat)`에서 1.5 px 넘게 벗어남(지오-락 회귀) |
| `SCALE` | `잉크 폭 · hd / H`가 `geo_w`와 2 % 넘게 다름(줌 비례 회귀) |
| `OUTSIDE_UNIT` | 마크 잉크 네 모서리 중 하나가 제 행정구역 폴리곤 밖 |
| `OVERLAP` | 로고 잉크 박스끼리 겹침 |
| `MISSING` | 살아 있어야 할 마크가 덱에 없음 |
| `UI` | Shorts 하단 UI(y>1500) 침범 |
| `CAPTION_HIT` | 자막 밴드와 겹침 |
| `CAPTION_EDGE` | 자막이 좌우 80 px 안전 여백 침범 |
| `OWN_MARK_MISSING` | 비트의 자기 로고가 없음 |
| `OWN_MARK_OFFFRAME` | 비트 정착 시 자기 로고가 프레임에 온전히 없음 |
| `MARK_LOST` | 화면 안 좌표의 마크가 덱에서 사라짐(초판의 이동 중 소멸 회귀 검사) |

`PIN`/`SCALE`은 0.25 s 전 구간에서, `OUTSIDE_UNIT`은 비트 정착·정착 직후·아웃트로 정착 세 시점에서
검사합니다. 프레임 밖으로 나가는 것(`EDGE`)은 더 이상 규칙이 아닙니다 — 마크는 제 땅과 함께
나가야 하고, 렌더러는 자르지 않습니다(클립).

일본 편은 **ok true, findings 0** (`logo_px` = 비트 정착 시 잉크 폭). 독일·미국은 지오-락 자체는
통과하지만 아웃트로 프레임에서 일부 마크가 자막 밴드(y 1400) 안에 들어옵니다(오하이오·메르세데스) —
그 두 편의 아웃트로 작도/자막 위치를 손볼 때 다시 렌더합니다.

시트 검수는 기계 QC로 끝내지 않습니다 — `read_file`로 시트를 직접 보고 (1) 로고 겹침/잘림,
(2) 자막 잘림, (3) 어두운·밝은 로고 시인성, (4) 국가 실루엣을 확인합니다. 이번 3편에서 육안으로
잡은 것: 벤츠=별만 크롭(워드마크는 덱 크기에서 죽음), 미시간 오대호가 **검게** 나옴(NE lakes
레이어를 바다로 빼서 해결), 아웃트로에서 TOTO/IBM이 밴드 밖으로 나가 사라짐(2·3컷 + hd 재산정).

## 라이선스 / 표기

- 이미지: **NASA Blue Marble Next Generation**(NASA GIBS, 퍼블릭 도메인). 국가별 지역판이 자동 선택됩니다.
- 해안선·행정구역·호수: **Natural Earth 10m admin-0 / admin-1 / lakes**(퍼블릭 도메인).
- 로고: Wikimedia Commons 파일(`PD-textlogo` 등, 상표권은 각 사). 파일 페이지·라이선스·sha256은
  `assets/brandmap/logos/manifest.json`, 편별 사용 이력·상표 소유자는 `ASSET_LICENSES.json`의
  `brandmap` 블록(`tools/sync_brandmap_licenses.py`로 생성).
- **업로드 설명란에 반드시**: 지도 크레딧 1줄 + 상표 고지 1줄(`brandmap/descriptions/*.txt`에 생성됨).
- 위성판이 BMNG 겨울 합성이라 알프스·일본 알프스에 적설이 남습니다. 여름 질감이 필요하면
  EOX `s2cloudless` 2016(CC BY 4.0, 설명란 크레딧 필수)로 교체하는 것이 다음 후보.

## 다음 편 만들기

1. `brandmap/spec/<slug>.json` 복사 → `country`/`unit_name`/`regions`(iso, 본사 좌표, `t_on`, `cam`) 교체.
2. 그 국가를 덮는 지역 위성판이 없으면 `tools/prep_region_plates.py`의 `SPECS`에 한 줄 추가
   (bbox는 **훅 프레임과 모든 비트 프레임을 덮도록** 잡아야 합니다 — 안 덮으면 조용히 4096 px
   세계판으로 폴백해 흐려집니다). 한 번에 한 장씩 빌드(27 MP급 2장 동시 = OOM).
3. `tools/fetch_brand_logos.py`의 `BRANDS`에 브랜드 파일 후보 추가 → 로고 확보
   (Commons API는 버스트에 429를 주므로 3 s 간격, 실패는 재실행).
4. 본사 주소는 공식 사이트(독일=Impressum, 미국=SEC 10-K/submissions)로 확인해 `sources`에 넣고,
   좌표가 그 행정구역 폴리곤 안인지 빌드가 검사합니다.
5. `--sheet`로 시트 검수(육안) → `--clip` → `--description` → `tools/sync_brandmap_licenses.py`.

다음 후보: 프랑스(13 regions — Airbus/Occitanie, Michelin/Auvergne-Rhône-Alpes, Lactalis/Pays de la
Loire, Decathlon/Hauts-de-France), 이탈리아(20 regions — Ferrari·Lamborghini/Emilia-Romagna,
Fiat/Piedmont, Gucci/Tuscany, Barilla/Emilia-Romagna).
