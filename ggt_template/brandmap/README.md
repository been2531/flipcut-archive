# BrandMap — 지도 + 브랜드 로고 누적 템플릿 (시범)

`@맵리지Mapledge` 스타일의 **한 국가 위에 행정구역을 하나씩 채우고, 그 지역에 본사를 둔
기업의 실제 로고를 얹어 쌓는** 숏폼 포맷입니다. 시범 편은 `@globeflipx` 글로벌 영어
채널 스펙(*The Brands That Keep Japan Alive*, 8 브랜드 / 27.4 s / 1080×1920).

![sheet](../../downloads/flipcut_brandmap_sheet.png)

## 구성

| 파일 | 역할 |
|---|---|
| `modules/brandmap.py` | 공용 모듈. admin-1(도도부현/주) 지오메트리, 누적 하이라이트, 로고 덱(팝·겹침 해소·엣지 처리), `logo_sprite` |
| `brandmap/build.py` | 스펙 → 카메라 플랜 → 스틸/시트/clip + 기계 QC |
| `brandmap/spec/japan_brands.json` | 1편 스펙(지역·브랜드·자막·카메라·근거 URL) |
| `tools/fetch_brand_logos.py` | Wikimedia Commons에서 실제 로고 PNG(투명) 확보 + `assets/brandmap/logos/manifest.json` |
| `tools/prep_region_plates.py` | `japan_bm8` 지역 위성판(NASA GIBS z8, PD) — 고정밀 국가 프레임 |
| `data/basemap_cache/regions/japan_bm8.jpg` | 위 플레이트 (4 428×4 910, 231 px/deg) |

### 재사용한 공용 자산 (새로 짠 것 없음)

- `modules.core` — `build_mercator` / `crop_basemap`(지역 플레이트 스택) / `Cam` /
  `plan_glides` / `pose_at`(hold drift) / `text_sprite`
- `modules.demo_render.render_still` — 공장 스틸 호스트(그레이드·바다 마스크·모듈 핸들러)
- `modules.boundary.fill_rings` — 실제 촬영 해안선에 클립되는 하이라이트 채움
- `modules.basemap_region` — `japan_bm8` 자동 선택(카메라가 덮으면 세계판 대신 사용)

## 실행

```bash
cd ggt_template
python3 tools/fetch_brand_logos.py                    # 로고(최초 1회, 재실행 시 캐시 유지)
python3 tools/prep_region_plates.py japan_bm8 --fetch-only
python3 tools/prep_region_plates.py japan_bm8         # 지역 위성판
python3 brandmap/build.py brandmap/spec/japan_brands.json \
        --sheet /workspace/downloads/flipcut_brandmap_sheet.png \
        --qc /tmp/qc.json                              # QC 실패 시 exit 1
python3 brandmap/build.py brandmap/spec/japan_brands.json --stills 3.95,9.2
python3 brandmap/build.py brandmap/spec/japan_brands.json --clip /tmp/japan_brands.mp4
```

## 스펙 필드

```jsonc
{
  "slug": "japan_brands",
  "country": "Japan",            // Natural Earth admin-1의 admin 필드
  "col": "#EAB308",              // 하이라이트 단색(대비 높은 색 1개)
  "alpha": 0.94, "outline": 4,
  "logo_w": 205,                 // 기본 로고 폭(지역별 자동 보정은 build.elements)
  "logo_off": 24.5,              // 이 시각에 덱 전체 페이드아웃(아웃트로)
  "hook":  {"lon":136.4,"lat":36.9,"hd":16.4,"kicker":"JAPAN",
            "title":["THE BRANDS THAT","KEEP JAPAN ALIVE"],"t0":0.45,"t1":2.85,
            "hold_to":2.75},
  "outro": {"lon":135.6,"lat":35.4,"hd":16.2,"arrive":25.0,
            "caption":"Where Japan's industrial base lives","caption_t":[25.3,27.2]},
  "regions": [{
      "key":"toyota", "iso":"JP-23", "name":"Aichi",
      "lon":137.156, "lat":35.082,        // 본사 좌표(폴리곤 안인지 빌드가 검사)
      "t_on":3.55,                        // 채움 시작(로고는 +0.22 s)
      "cam":{"lon":137.25,"lat":35.0,"hd":7.8},   // 그 비트의 카메라(벨트 프레이밍)
      "brand":{"key":"toyota","file":"assets/brandmap/logos/toyota.png",
               "crop":[0,0,1,0.845]},     // 선택: 파일 내 크롭(혼다 = 엠블럼만)
      "caption":"Toyota — Aichi"
  }],
  "total": 27.4, "fps": 30,
  "sheet_times": [1.3, 4.0, 6.6, 9.2, 11.8, 14.4, 17.0, 26.0]
}
```

- **자막**: `caption`은 `\n`으로 줄바꿈 가능(아웃트로는 2줄). 각 줄은 좌우 80 px 안전 여백
  (920 px)에 맞춰 자동 축소하고, 그래도 넘으면 `CAPTION_EDGE`로 QC 실패.
- **비트 리듬**: 훅(와이드 + 타이틀 2.4 s) → 지역 1개/2.6 s(도착 0.55 s 전, 채움 0.42 s,
  로고 팝 0.34 s, 홀드) → 아웃트로(전체 채움 + 클로징 한 줄).
- **덱 규칙**: 로고 x는 제 경도에서 벗어나지 않고, 겹침은 **세로 캐스케이드**로 푼다.
  · 충돌 박스 = **실제로 그려지는 범위**(잉크 + 키라인 + 그림자 오프셋). 잉크만 쓰면
    키라인끼리 화면에서 닿는데 QC는 "겹침 0"으로 통과했다.
  · 완화(스프링, 카메라 이동 중 팝 없음) 후 **하드 분리 패스**로 요청 간격 44 px를 보장.
  · **정직 상한(MAX_SHIFT 130 px)**: 제자리에서 130 px 넘게 밀려야 하는 로고는 그 프레임에
    그리지 않는다(넓은 아웃트로에서 스즈키가 태평양 위로 2° 밀려나간 것을 막음).
  · 프레임 밖 60 px 이상이면 그 프레임에서 제외.
- **줌 연동**: 로고 폭 = `기본 × sqrt(비트 hd / 현재 hd)` (하한 0.60). 아웃트로처럼 카메라가
  비트보다 넓게 빠지면 덱도 함께 줄어 현·이웃 로고를 덮지 않는다.
- **로고 크기**: `0.78 × 그 지역의 화면 폭`, 165–215 px로 클램프(도쿄처럼 작은 지역이
  가나가와를 덮어버리는 문제 방지). 높이는 폭의 74 %까지만 허용.
- **로고 키라인**: 잉크 둘레 흰 die-cut — 잉크 휘도 < 115인 검정/진파랑 마크(Nissan·Panasonic·
  TOTO)는 2.6 %·α1.0, 컬러 마크(Toyota 적색)는 1.8 %·α0.85로 **휘도에 따라 등급**. 그림자도
  어두운 마크에 더 짙게.
- **요소 수명**: `b`(페이드아웃 시각)는 스펙 `total`이다. 기본값 20 s를 쓰면 27 s 편의
  아웃트로에서 하이라이트·덱이 통째로 사라져 빈 지도가 된다(실제 발생 → 수정).

## 기계 QC (`build.qc`)

0.25 s 간격으로 전 구간을 훑어 아래를 검사하고, 하나라도 걸리면 exit 1:

| 코드 | 의미 |
|---|---|
| `OVERLAP` | 로고 잉크 박스끼리 겹침 |
| `EDGE` | 프레임 24 px 안쪽 침범 |
| `UI` | Shorts 하단 UI(y>1500) 침범 |
| `CAPTION_HIT` | 자막 밴드와 겹침 |
| `CAPTION_EDGE` | 자막이 좌우 80 px 안전 여백 침범(자동 축소·줄바꿈 실패) |
| `UNIT_SMALL` | 해당 비트에 지역 면적이 프레임의 0.12 % 미만 |
| `ANCHOR_OUTSIDE` | 본사 좌표가 그 행정구역 폴리곤 밖(스펙 오류) |

현재 시범 편: **ok true**, motion_share 0.55 (프레임의 55 %에서 카메라가 움직임 —
나머지는 hold drift), findings 0.

## 라이선스 / 표기

- 이미지: **NASA Blue Marble Next Generation** (NASA GIBS, 퍼블릭 도메인). 세계판이 아니라
  `japan_bm8` 지역판이 자동 선택된다.
- 해안선·행정구역: **Natural Earth 10m admin-0 / admin-1** (퍼블릭 도메인).
- 로고: Wikimedia Commons 파일(대개 `PD-textlogo`, 상표권은 각 사). 파일 페이지·라이선스·
  sha256은 `assets/brandmap/logos/manifest.json`에 기록. **양산 시 `ASSET_LICENSES.json`에
  로고 행(출처 URL·라이선스·상표 고지)을 추가하고, 영상 설명란에 로고는 각 기업의 상표임을
  명시**해야 한다(현재 템플릿은 validate 파이프라인을 타지 않는다).
- 위성판이 BMNG 겨울 합성이라 일본 알프스에 적설이 남는다. 여름 질감이 필요하면
  EOX `s2cloudless` 2016(CC BY 4.0, 설명란 크레딧 필수 — 공장 규칙상 허용)로 교체하는 것이
  다음 후보. MODIS 실사는 구름 때문에 부적합(2024-08-15 타일 실측).

## 다음 편 만들기

1. `brandmap/spec/<slug>.json` 복사 → `country`/`regions`(iso, 본사 좌표, `t_on`, `cam`) 교체.
2. 그 국가의 지역 위성판이 없으면 `tools/prep_region_plates.py`에 스펙 한 줄 추가 후 빌드.
3. `tools/fetch_brand_logos.py`에 브랜드 파일 후보 추가 → 로고 확보.
4. `build.py --sheet`로 시트 검수 → `--clip`으로 MP4.

독일(*The Brands Carrying Germany's Economy*)은 admin-1이 16개 주라 같은 코드로 바로
스펙만 쓰면 된다(예: VW=DE-NI, Mercedes/Porsche=DE-BW, BMW/Audi=DE-BY, SAP=DE-BW,
Bosch=DE-BW, Adidas=DE-BY, Bayer=DE-NW).
