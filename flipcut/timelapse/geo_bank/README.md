# geo_bank — 3개 재생목록 지리 DB

2026-11-23 구축. 브리프: 유닛 에셋 외에 무인 자동화에 필요한 **지리·국경·지명 DB**를 기존 자산과 대조해 수집·정리. MP4 렌더·GitHub 푸시 없음.

세부 수치·라이선스·한계표는 상위 문서 [`../PLAYLIST_BANKS.md`](../PLAYLIST_BANKS.md)에 있고, 이 문서는 폴더 안에서 바로 쓰는 안내다.

## 폴더

```
geo_bank/
  bank.py                  통합 로더 (bible / borders / chokepoints / audio / presets)
  verify.py                QC — 지금 상태 그대로 0 errors
  bank_report.json         QC 결과
  file_inventory.json      파일 목록·크기·sha1(12)
  build_bible.py           OpenBible 다운로드·파싱·경로·지파 재생성
  build_historical.py      Cliopatria/CShapes/historical-basemaps 인덱스 + 연도 스냅샷
  build_modern.py          요충지·항로·감시 상자
  bible/
    SOURCE.json            출처·라이선스·sha1·카운트
    places.json            176개 핵심 지명 (좌표·신뢰도·대안 식별·verses)
    routes.json            exodus / paul_1·2·3 / paul_rome / rev7
    tribes.json            12지파 + 레위 (마을 볼록껍질)
    all_places.json        OpenBible 고대 지명 1,335개 전체 해석 결과
    raw/                   ancient.jsonl, modern.jsonl, geometry.jsonl, license.txt, readme.md
  historical_war/
    SOURCE.json, cliopatria_index.json, cshapes_index.json, historical_basemaps_index.json
    places.json            시나리오 핀용 지명 53개 (전장·수도·항구; 좌표 출처 행별 표기)
    cliopatria_snapshots/<year>.geojson   ← 상업 OK (CC BY 4.0)
    cshapes_snapshots/<year>.geojson      ← 비영리 전용 (CC BY-NC-SA 4.0) — QA/대조만
  modern_geo/
    SOURCE.json, chokepoints.json, shipping_routes.json, hotspots.json
    places.json            시나리오 핀용 지명 9개 (오데사·신주·라스타누라 등; OSM Nominatim)
```

## 좌표 규칙

- 모든 좌표는 **[lon, lat]** (GeoJSON 순서). 기존 렌더러 `cam.px(lon, lat)`와 같다.
- 지명 신뢰도는 OpenBible `best_path_score`(1000 = 해당 지명 페이지의 1순위 식별). 렌더에서는 `>=500`만 쓰는 것을 권장.

## 다시 만들기

```bash
cd work/timelapse
python3 geo_bank/build_bible.py            # --fetch 로 원본 재다운로드
python3 geo_bank/build_historical.py
python3 geo_bank/build_modern.py
python3 geo_bank/verify.py                 # PASS 여야 한다
```

## 쓰기

```python
from geo_bank import bank

bank.bible_place("jerusalem")      # {'coords': [35.23417, 31.77667], 'confidence': 500, ...}
bank.bible_route("paul_1")["stops"]  # 15 stops, 각 역에 scripture
bank.bible_tribe("Judah")["hull"]  # 스키매틱 볼록껍질
bank.borders(1939)                 # Cliopatria 스냅샷 features (CC BY 4.0)
bank.chokepoint("hormuz")["eia_flows"]
bank.shipping_route("gulf_to_suez")["path"]
bank.bed("his_drum_78")            # WAV 절대경로
bank.preset("modern_geo")
```

`places.json`은 `python3 geo_bank/build_places.py`로 다시 만든다(팩트 뱅크 geo 행을 우선 재사용,
나머지는 OpenStreetMap Nominatim 1req/s, osm_type/osm_id를 행에 남긴다).

CLI: `python3 geo_bank/bank.py list | place jerusalem | route rev7 | borders 1939 | chokepoints | audio biblical`

## 주의

- **CShapes 2.0은 CC BY-NC-SA 4.0(비영리)**. `cshapes_snapshots/`는 수익화 영상에 넣지 않는다. `bank.borders(year, "cshapes")`는 경고를 찍는다.
- `bible/tribes.json`의 폴리곤은 **주요 성읍의 볼록껍질**이지 여호수아 13–19장의 경계 측량값이 아니다. 영토 면적으로 읽히지 않게 라벨을 붙인다(유다 936 km², 실제 분깃보다 작다).
- `modern_geo/hotspots.json`은 **감시 상자**다. 전선·통제구역이 아니다.
- 해협 폭은 EIA가 밝힌 3곳(호르무즈 33.8 km·말라카 2.7 km·터키 해협 0.9 km)만 값이 있고 나머지는 `null`이다. Natural Earth 최단거리 측정은 섬 틈(Ceuta·Matsu)이 먼저 잡혀 폐기했다(`SOURCE.json` 참조).
