# BrandMap — 지도 + 브랜드 로고 누적 템플릿

`@맵리지Mapledge` 스타일의 **한 국가 위에 행정구역을 하나씩 채우고, 그 지역에 본사를 둔
기업의 실제 로고를 얹어 쌓는** 숏폼 포맷입니다. `@globeflipx` 글로벌 영어 채널 스펙
(1080×1920 / 30 fps)으로 3편 세트를 찍었습니다.

| 편 | 제목 | 행정구역 | 브랜드 (8) | 길이 |
|---|---|---|---|---|
| `japan_brands` | The Brands That Keep Japan Alive | 도도부현 (JP-xx) | Toyota · Suzuki · Nissan · Honda · Panasonic · Nintendo · Mazda · TOTO | 29.6 s |
| `germany_brands` | The Brands That Keep Germany Alive | 주/Land (DE-xx) | BMW · adidas · Mercedes-Benz · SAP · BASF · thyssenkrupp · Beiersdorf (NIVEA) · Volkswagen | 29.6 s |
| `usa_brands` | The Brands That Keep America Alive | 주 (US-xx) | Microsoft · Apple · ExxonMobil · Walmart · Coca-Cola · Procter & Gamble · Ford · IBM | 32.0 s |

검수 시트: `downloads/flipcut_brandmap_sheet.png` (일본, 확정), `downloads/flipcut_brandmap_de_sheet.png`,
`downloads/flipcut_brandmap_us_sheet.png`.

## 구성

| 파일 | 역할 |
|---|---|
| `modules/brandmap.py` | 공용 모듈. admin-1 지오메트리, 누적 하이라이트, 로고 덱(팝·겹침 해소·엣지 처리), 국가 포커스 리프트/외곽선 |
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
  "outro": [                      // 1컷이면 dict, 여러 컷이면 list. cut:true = 하드 컷
    {"name":"WEST","arrive":24.9,"lon":133.35,"lat":34.45,"hd":11.9,"hd1":12.3,
     "caption":"Kyushu to Kansai","caption_t":[25.2,26.8]},
    {"name":"EAST","arrive":27.0,"cut":true,"lon":138.5,"lat":35.35,"hd":7.7,"hd1":8.0,
     "caption":"8 brands,\n8 prefectures","caption_t":[27.35,29.4]}
  ],
  "regions": [{
      "key":"toyota", "iso":"JP-23", "name":"Aichi",
      "lon":137.156, "lat":35.082,        // 본사 좌표(폴리곤 안인지 빌드가 검사)
      "t_on":3.55,                        // 채움 시작(로고는 +0.22 s)
      "cut": false,                       // true면 이 비트부터 새 카메라 세그먼트(하드 컷 + 푸시인)
      "cam":{"lon":137.25,"lat":35.0,"hd":7.8},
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
- **비트 리듬**: 훅(와이드 + 타이틀 2.4 s) → 지역 1개/2.6 s(도착 0.55 s 전, 채움 0.42 s,
  로고 팝 0.34 s, 홀드) → 아웃트로.
- **아웃트로 문법(2편 확정)**: 일본처럼 벨트가 세로로 길면 **동/서 2컷** — 마지막 비트가 끝난
  쪽으로 풀백(잔여 로고 4개) → 하드 컷 → 반대쪽 벨트(4개) + 클로징 한 줄. 한 컷으로 8개를 다
  담으면 모듈의 정직 상한(제자리 130 px 이상 밀린 로고는 그리지 않음) 때문에 8번째가 사라집니다
  (일본 초판에서 TOTO가 실제로 사라졌음). 미국은 3컷(WEST / CENTER / EAST) — GA–NY가 10.7°라
  한 프레임에 4개 큰 로고가 들어가지 않습니다.
- **하드 컷 비트(`"cut": true`)**: 대륙 크기 국가는 비트 간 거리가 10–23°라 하우스 팬 상한
  (0.35 H/s)으로는 2.6 s 비트에 글로브가 물리적으로 못 들어갑니다(텍사스 비트에 9 s 글라이드가
  배정됨 → 채움이 네바다 위에서 터짐). `cut`은 세그먼트를 끊고, 세그먼트 시작은 **16 % 넓게
  + 살짝 축외**에서 푸시인해 정지 화면이 되지 않게 합니다.
- **덱 규칙**: 로고 x는 제 경도에서 벗어나지 않고, 겹침은 **세로 캐스케이드**로 풉니다.
  · 충돌 박스 = **실제로 그려지는 범위**(잉크 + 키라인 + 그림자 오프셋).
  · 완화(스프링) 후 **하드 분리 패스**로 요청 간격 44 px를 보장.
  · **정직 상한(MAX_SHIFT 130 px)**: 제자리에서 130 px 넘게 밀려야 하는 로고는 그 프레임에
    그리지 않습니다.
  · 프레임 밖 60 px 이상이면 그 프레임에서 제외.
  · 스프라이트 폭은 6 px 단위로 양자화(프레임마다 새 스프라이트를 만들면 시트 렌더가 OOM).
- **줌 연동**: 로고 폭 = `기본 × sqrt(비트 hd / 현재 hd)` (하한 0.60).
- **로고 크기**: `0.78 × 그 지역의 화면 폭`, `logo_min`–`logo_max`로 클램프. 미국처럼 주가
  화면의 500 px 이상이면 205 px 기본값은 너무 작아 240–360으로 올립니다.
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
| `OVERLAP` | 로고 잉크 박스끼리 겹침 |
| `EDGE` | 프레임 24 px 안쪽 침범 |
| `UI` | Shorts 하단 UI(y>1500) 침범 |
| `CAPTION_HIT` | 자막 밴드와 겹침 |
| `CAPTION_EDGE` | 자막이 좌우 80 px 안전 여백 침범 |
| `UNIT_SMALL` | 해당 비트에 지역 면적이 프레임의 0.12 % 미만 |
| `ANCHOR_OUTSIDE` | 본사 좌표가 그 행정구역 폴리곤 밖(스펙 오류) |

현재 3편 모두 **ok true, findings 0**. motion_share: 일본 0.59 · 독일 0.66 · 미국 0.71
(미국은 하드 컷 + 푸시인이라 비트마다 프레임이 살아 있음).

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
