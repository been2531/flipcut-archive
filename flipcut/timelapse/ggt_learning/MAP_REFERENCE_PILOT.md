# Mapledge 지도형 레퍼런스 파일럿

## 결론

참고 영상은 편집 문법을 연구하는 출발점으로 유용하지만, 화면에서 연결한 회사-지역 관계를 사실 데이터로 쓰면 안 된다. 일본 기업 영상의 페이지 설명에는 **“The company brand and region are unrelated”**라고 표시되어 있다.[1] 따라서 큰 이름·순차 노출·지도 움직임·마지막 국가 뷰 같은 시각 요소는 참고하되, 기업 본사나 기원지의 진실성은 별도 출처로 검증해야 한다.

제작 유형은 회사 로고만으로 제한하지 않고 `개체 + 공개적으로 검증 가능한 지역 + 표시 자산`으로 일반화한다. 스포츠 스타, 구단, 브랜드, 기업, 대학, 엔터테이너는 위치가 일관되게 정의되고 사진·엠블럼·큰 이름으로 눈에 띄면 같은 위치형 엔티티맵의 주제팩이 될 수 있다. 랭킹맵은 기존 별도 엔진·에피소드 스펙을 그대로 사용한다.

## 표본과 근거

| 영상 | 역할 | 확인된 근거 | 한계 |
|---|---|---|---|
| [Companies and Brands That Keep Japan Afloat](https://www.youtube.com/shorts/h1MHflrLeFE) [1] | 핵심 브랜드맵 레퍼런스 | 공개 페이지에 제목·채널·기업 목록 자동 전사가 있음. `manus-analyze-video` 시청각 분석은 46초, 오프닝 약 2초, 기업군별 연속 나열, 일본 지도 이동, 마지막 전국 뷰를 보고함. 분석된 기업군은 자동차·중장비, 전자, 반도체·산업, 게임, 소비재·스포츠, 음료, 금융·통신 순이었다. | 페이지 전사상 마지막 이름은 44.3초경이지만 정확한 종료시간은 확인되지 않음. 사용자는 약 48초·40개 기업으로 설명했으며 시청각 모델은 46초로 추정해 수치가 엇갈린다. `yt-dlp`는 429/403으로 메타데이터를 가져오지 못했다. 시청각 모델이 추가 이름을 추정했으므로 정확한 전체 명단·타이밍은 원 설명/실제 프레임에서 다시 확인해야 한다. 페이지 설명이 브랜드와 지역은 무관하다고 명시하므로 위치 정확성의 근거로 쓰지 않는다. |
| [Companies and Brands That Feed South Korea](https://www.youtube.com/shorts/V_LwylftC6g) [2] | 직접 유사 비교편 | YouTube 페이지의 제목과 채널 표시에서 같은 국가별 기업·브랜드 시리즈임을 확인. | 페이지는 영상을 unavailable로 표시했고 실제 프레임·전사·길이·항목 수는 확인하지 못했다. |
| [Popular Car Brands by Country](https://www.youtube.com/shorts/OqHQHZDdE5c) [3] | 위치형 엔티티맵 비교편 | 채널 목록의 제목과 조회수 확인. 시청각 분석 도구는 국가별 자동차 브랜드 묶음과 북미→유럽→아시아 진행을 보고했다. | 직접 프레임을 독립 검증하지 못했다. 약 47초와 국가 순서는 시청각 분석 추정치다. 세부 기업 목록·이름별 체류시간을 검증된 값으로 취급하지 않는다. |
| [Mapping the World's Top 100 Companies: How Many Pins Are in Korea?](https://www.youtube.com/watch?v=1fhRJVTvMDc) [4] | 지도·랭킹 비교군 | 공개 페이지 전사에 매출·순이익·시가총액·직원 수 기준으로 기업 지도를 비교하고 한국·미국·중국·유럽의 분포를 설명하는 흐름이 나타난다. | 4분대 설명형 일반 영상이며 쇼츠의 속도 기준으로 쓰기 어렵다. 실제 핀 배치·카메라 움직임·가독성은 프레임 확인이 안 됐다. |
| [Why SK is planning to build a semiconductor plant in Japan](https://www.youtube.com/shorts/FevCgyYchCk) [5] | 약한 비교군 | 한 기업과 일본 지도 위치를 함께 쓰는 쇼츠라는 점만 참고 가능. | 단일 주장 중심의 서사형 영상이다. 다수 항목 열거 형식이 아니므로 브랜드맵·랭킹맵 템포 기준으로 쓰지 않는다. |

## 렌더 실험에 적용할 수 있는 규칙

아직 신뢰도 높은 초당 항목 수나 로고 체류시간은 얻지 못했다. 따라서 40개/48초를 통째로 규칙으로 하드코딩하지 않고, 실제 편집본에서 다음을 기록한다.

- 기업 또는 개체 목록은 입력 데이터에 고정하고, 화면·내레이션 순서가 동일한지 자동 검증한다.
- 지역 매핑은 출처 URL과 지역 의미(본사, 출신 도시, 구단 연고지, 대표 국가)를 함께 저장한다. 영상의 외형적 순서를 사실 출처로 오인하지 않는다.
- 지도 마커와 큰 개체명/워드마크는 별도 레이어로 운용해, 작은 행정구역이나 작은 로고가 읽기 어려운 문제를 줄인다.
- 항목별 실제 표시시간, 이름 글자 높이, 화면 내 점유 폭, 지도 강조 대비, 전환 간격, 전체 지도 장면의 시작·끝을 렌더에서 측정한다.
- 다음 분석 라운드에서는 항목별 지역 강조·로고 등장, 음성 시작/끝, 자막 시작/끝을 별도로 주석한다. 자막·발화의 문구 관계, 자막 위치·스타일·줄 수와 판독성도 함께 기록해, 자막 선행/후행 및 로고-음성 오프셋을 표본 간 비교한다. 현재 BrandMap 스펙의 타이밍은 기준선일 뿐 레퍼런스 학습 결과로 간주하지 않는다.
- 통과 기준은 항목 누락·중복·순서 오류 0, 위치 근거 누락 0, 잘림·겹침 0, 모바일 크기 이름 판독, 지역 이동 이해도, 마지막 범위 회수 장면으로 둔다.

기계 측정 결과는 프로필 제안으로만 출력한다. 사람의 승인 없이 `brandmap`/`ranking_map`의 렌더 스펙이나 공용 규칙을 덮어쓰지 않는다.

## 저장소 연결

- BrandMap 렌더 입력: `ggt_template/brandmap/spec/*.json` — 각 에피소드에 `regions`, `brand`, 내레이션·카메라·아웃트로 규칙이 포함됨. 빌더는 `ggt_template/brandmap/build.py`.
- RankingMap 렌더 입력: 다른 브랜치 `origin/feat/ranking-map-1to1`의 `flipcut/ranking_map/episodes/*.json` — `sections`와 순위 행을 담음. 예: `gdp2075.json`; 엔진은 `flipcut/ranking_map/episode.py`와 `engine.py`. 현재 BrandMap PR 브랜치에는 아직 포함되지 않아 분석부는 경로만 기록하고 해당 엔진을 실행/수정하지 않는다.
- 공용 분석 모듈은 두 스펙을 복제하지 않는다. 관찰 주석에서 측정값을 계산하고, 해당 렌더러에 적용할 후보만 별도로 보고한다.

### 렌더 자산 점검

일본 지역 베이스맵 `ggt_template/data/basemap_cache/regions/japan_bm8.jpg`는 이미 체크아웃에 있다. Admin-0 Natural Earth 파일은 Git 브랜치의 `flipcut/timelapse/data/ne_admin0`에 추적되지만, 이번 얕은 작업 트리의 sparse-checkout 설정 때문에 작업 디렉터리에는 풀리지 않았다. 렌더 준비에서는 기존 Git 파일을 임시 경로로 복원해 재사용했다. Admin-1 도도부현 셰이프 파일은 확인한 BrandMap/RankingMap/메인 브랜치 경로에 없어서 공식 Natural Earth 10m 자료 v5.1.1을 임시로 내려받아 렌더 검증에만 썼다.[6] 외부에서 보충한 Admin-1 파일은 PR에 포함하지 않는다.

## 조사 메모

YouTube 페이지 및 자막 추출은 2026-12-05에 수행했다. `manus-analyze-video`는 자동 시청각 분석이므로 정확한 기업명·프레임·타이밍은 원본 프레임을 다시 검수해야 한다. `yt-dlp` 메타데이터 조회는 HTTP 429/403으로 실패했다. 사용자 설명(48초·기업 40개)은 실험 목표 값으로 기록했으며, 공식 메타데이터로 독립 검증된 수치라고 주장하지 않는다.

## References

[1]: https://www.youtube.com/shorts/h1MHflrLeFE "Companies and Brands That Keep Japan Afloat"
[2]: https://www.youtube.com/shorts/V_LwylftC6g "Companies and Brands That Feed South Korea"
[3]: https://www.youtube.com/shorts/OqHQHZDdE5c "Popular Car Brands by Country"
[4]: https://www.youtube.com/watch?v=1fhRJVTvMDc "Mapping the World's Top 100 Companies: How Many Pins Are in Korea?"
[5]: https://www.youtube.com/shorts/FevCgyYchCk "Why SK is planning to build a semiconductor plant in Japan"
[6]: https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/ "Natural Earth 10m Admin 1 States and Provinces"
