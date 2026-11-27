# 현재 지정학 재생목록 검증 팩트 뱅크

- 재생목록: **현재 지정학·전쟁 (해협·공급망·전선)**
- 생성일: 2026-11-23 · 스키마 `pickle-factbank/1.0` · 에피소드 4개 · 팩트 28개 · 출처 26건
- 원본: `modern_geo_facts.json` (이 문서는 JSON에서 자동 생성 — 직접 고치지 말 것)

> 이 뱅크의 모든 수치는 '관측 기준일'과 '집계 기관'이 붙어 있다. 기관별로 집계 범위가 달라 값이 다르면 둘 다 적었다. 전쟁 당사국 발표 수치는 검증 주체를 명시했다.

## 상태 표기

| 코드 | 의미 |
|---|---|
| `attested` | 1차 사료·공식 통계에서 직접 확인됨 |
| `consensus` | 학계·기관 다수 견해 |
| `debated` | 견해가 갈림 — 값은 범위로 제시 |
| `reconstructed` | 복원·추정값 (계산 근거 있음) |
| `primary_text` | 원전 텍스트 자체가 근거 |

## 에피소드 인덱스

| # | 에피소드 | 시대 | 팩트 수 |
|---|---|---|---|
| 1 | [수에즈·홍해 — 바브엘만데브가 막히자](#suez_red_sea) | AD 2023 ~ AD 2026 | 9 |
| 2 | [호르무즈 해협 — 하루 2,090만 배럴의 목구멍](#hormuz) | AD 2023 ~ AD 2025 | 5 |
| 3 | [대만 해협 — 126km의 폭, 92%의 칩](#taiwan_strait) | AD 2025 | 6 |
| 4 | [우크라이나 전선 — 드론·미사일·흑해](#ukraine_war) | AD 2022 ~ AD 2026 | 8 |

<a id="suez_red_sea"></a>
## 1. 수에즈·홍해 — 바브엘만데브가 막히자

**시대** 2023 ~ 2026년 (관측 기준일별)

**훅** 세계 컨테이너 22%가 지나던 운하, 1년 만에 절반이 사라졌다

**한 줄 줄거리** 수에즈 통항 척수는 26,434척에서 13,213척으로 반토막. 화물선은 아프리카를 돌아 12일을 더 달린다. 숫자는 기관별로 다르므로 기준일과 함께 읽는다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 2023년 수에즈 운하는 26,434척이 통과했다 — 역대 최다 | 26,434척 · 순톤수 15억 6,826만 톤 (2023) | `attested` | MOD-S07 |
| 2 | 2024년 통항은 13,213척으로 반토막, 컨테이너선은 70% 줄었다 | 13,213척(−50.0%) · 순톤수 −66.6% · 컨테이너 −70.1% · LNG −85.5% · 자동차선 −88.7% | `attested` | MOD-S08 |
| 3 | UNCTAD는 수에즈 통항이 첨두 대비 42% 감소했다고 집계했다 | 첨두 대비 −42% · 주간 컨테이너 선박 통항 −67% · 파나마 −49% | `attested` | MOD-S03 |
| 4 | 희망봉 우회는 페르시아만→유럽 항로를 42% 늘린다 | 라스타누라→로테르담 10,358km(수에즈) → 17,975km(희망봉) · 선전→로테르담 10,000해리/31일 → 13,000해리/41일 | `attested` | MOD-S06, MOD-S05 |
| 5 | 우회는 아시아~유럽 항해에 약 12일을 더하고 컨테이너 선복 9%를 깎는다 | +12일 · 운항시간 약 30% 증가 · 글로벌 컨테이너 선복 약 9% 감소 · 컨테이너 선박 수요 +12% | `attested` | MOD-S04, MOD-S05 |
| 6 | 수에즈·바브엘만데브를 지나는 원유는 2023년의 절반으로 줄었다 | 수에즈+SUMED 8.8 → 4.9 Mb/d · 바브엘만데브 9.3 → 4.2 Mb/d (2023 → 1H25) | `attested` | MOD-S01 |
| 7 | 바브엘만데브를 지나는 LNG는 2024년 이후 사실상 0이 됐다 | 4.2 Bcf/d(2023) → 0.0(2024) → 0.0(1H25) | `attested` | MOD-S01 |
| 8 | 희망봉 원유 통과량은 2023년 620만에서 2024년 930만 b/d로 늘었다 | 6.2 → 9.3 → 9.1 Mb/d (2023 → 2024 → 1H25) | `attested` | MOD-S01 |
| 9 | PortWatch 기준 수에즈 통항량은 2024년 3분기 전년 대비 70% 줄었다 | 2024Q3 수에즈 −70% y/y · 희망봉 +50% 이상 · 2024년 3월 말 수에즈·바브엘만데브 절반 | `attested` | MOD-S09, MOD-S10 |

### 자막 후보 (1줄 고정)

- `sr.suez_2023` — 2023년 수에즈 26,434척 — 역대 최다
- `sr.suez_2024` — 2024년 수에즈 −50%, 컨테이너 −70%
- `sr.unctad_transit` — UNCTAD — 수에즈 42% 감소, 컨테이너 67%
- `sr.reroute_distance` — 희망봉 우회 — 항로 42%, 10일 더
- `sr.days_capacity` — 우회하면 12일 더, 선복 9% 감소
- `sr.oil_flows` — 홍해 원유 880만→490만 b/d
- `sr.lng_zero` — 홍해 LNG 0 — 카타르가 돌아갔다
- `sr.cape` — 희망봉 원유 620만→930만 b/d
- `sr.portwatch` — PortWatch — 수에즈 70% 감소(2024 Q3)

### 서술 가이드

- 수에즈 '통항 척수'와 '화물량'과 '톤수'는 다른 지표다. 하나를 말할 때 무엇인지 밝힌다.
- '홍해가 봉쇄됐다'가 아니라 '민간 선박 공격으로 통항이 줄었다'가 사실에 맞다.
- 운하를 관리하는 이집트(Suez Canal Authority)와 이를 이용하는 화주·수입국의 이해가 다르다. 어느 쪽 발표인지 붙인다.
- 선박이 AIS를 끄면 집계에서 빠진다 — PortWatch 수치는 '탐지된 통항'이다.

### 나레이션 비트

1. 2023년, 수에즈를 지난 배는 2만 6,434척. 역사상 최다.
2. 그해 11월, 홍해에서 민간 선박 공격이 시작된다.
3. 2024년 통항은 1만 3,213척. 컨테이너선은 70%가 사라졌다.
4. 배는 아프리카를 돈다. 12일 더, 7,600km 더.
5. 원유는 880만 배럴에서 490만 배럴로. LNG는 0이 된다.
6. 그리고 2026년, 통항은 아직 돌아오지 않았다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 수에즈 운하 | 30.5000 | 32.3200 | - | 지중해~홍해 |
| 바브엘만데브 해협 | 12.5800 | 43.3300 | - | 홍해 남단, 폭 약 26~32km |
| 희망봉 | -34.3600 | 18.4700 | - | 우회 항로 |
| 수에즈 | 29.9700 | 32.5300 | - | 운하 북단 도시 |

*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*

### 쓰면 안 되는 말 (과장·오류)

- '수에즈 운하가 폐쇄됐다' — 폐쇄가 아니라 통항 급감이다.
- '홍해 물동량 절반'을 모든 선종에 적용 — 선종별 감소율이 41~89%로 다르다.
- '희망봉 우회는 10일 더 걸린다'만 말하고 거리·비용을 빼기 — 42% 거리 증가가 핵심.
- 예멘 후티를 '국가'로 단정 — 비국가 무장세력으로 표기.

### 미확인 / 논쟁 중

- 2025~2026년 통항 회복 여부(기관별 수치 상이).
- AIS 미탐지 선박 규모.
- 운하 수입 손실액(이집트 발표와 IMF 추정이 다름).

---

<a id="hormuz"></a>
## 2. 호르무즈 해협 — 하루 2,090만 배럴의 목구멍

**시대** 2023 ~ 2025년 상반기 (관측 기준일별)

**훅** 폭 39km, 그 안에 세계 원유의 4분의 1이 지나간다

**한 줄 줄거리** 해협 폭은 39km지만 실제로 탱커가 다니는 폭은 11km. 세계 석유 소비의 20%, LNG 교역의 20%가 이 좁은 길에 걸려 있다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 호르무즈 최협부는 21해리(39km)이고, 실제 항로는 2해리 차선 두 개뿐이다 | 최협 21해리 = 39km · 진입 2해리 + 진출 2해리 + 완충 2해리 = 약 11km | `attested` | MOD-S11 |
| 2 | 2025년 상반기 호르무즈를 지난 원유는 하루 2,090만 배럴이다 | 20.9 Mb/d (1H25) = 세계 석유액체 소비의 약 20%, 해상 수송 원유의 약 4분의 1 | `attested` | MOD-S01, MOD-S11 |
| 3 | 호르무즈를 지나는 LNG는 하루 114억 큐빅피트로 세계 LNG 교역의 20%를 넘는다 | 11.4 Bcf/d (1H25) · 세계 LNG 교역의 20% 이상 · 대부분 카타르발 | `attested` | MOD-S01 |
| 4 | EIA는 2023년 호르무즈 원유 통과량을 2,090만에서 2,180만 b/d로 개정했다 | 2023: 20.9(2024년 판) → 21.8(2026년 개정판) Mb/d | `attested` | MOD-S02, MOD-S01 |
| 5 | 호르무즈를 피할 수 있는 송유관 여력은 하루 350만~550만 배럴이다 | 우회 송유관 3.5–5.5 Mb/d (IEA) = 호르무즈 원유 20.9 Mb/d의 약 17~26% | `attested` | MOD-S01, MOD-S11 |

### 자막 후보 (1줄 고정)

- `hz.width` — 호르무즈 39km, 항로는 11km뿐
- `hz.oil` — 호르무즈 원유 2,090만 b/d
- `hz.lng` — 호르무즈 LNG 114억 ft³/d
- `hz.revision` — EIA도 값을 고쳤다 — 2023년 20.9→21.8
- `hz.alternatives` — 우회 송유관 350~550만 b/d뿐

### 서술 가이드

- '봉쇄되면 세계 경제가 마비된다'는 시나리오이지 사실이 아니다. EIA는 '대체로 일부만 우회 가능'이라고만 말한다.
- 이란·오만·미국·사우디의 이해가 모두 다르다. 수치를 말할 때 기관을 붙인다.
- 해협 폭을 말할 때 '최협 39km'와 '항로 폭 11km'를 구분한다.

### 나레이션 비트

1. 페르시아만의 목구멍, 호르무즈. 폭 39킬로미터.
2. 하루 2,090만 배럴의 원유가 지난다. 세계 소비의 20%.
3. LNG도 하루 114억 큐빅피트. 카타르에서 아시아로.
4. 항로는 11킬로미터. 배 한 척이 멈추면 뒤가 막힌다.
5. 대안은 있지만, 호르무즈만큼은 아니다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 호르무즈 해협 | 26.6000 | 56.5000 | - | 최협 39km |
| 반다르아바스 | 27.1800 | 56.2700 | - | 이란 측 항구 |
| 무산담 반도 | 26.2000 | 56.2500 | - | 오만 측 |
| 라스타누라 | 26.6500 | 50.1600 | - | 사우디 최대 원유 수출항 |

*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*

### 쓰면 안 되는 말 (과장·오류)

- '호르무즈가 봉쇄되면 유가 300달러' — 시나리오이지 사실이 아니다.
- '세계 원유의 30%' — EIA 기준 약 20%(석유액체 소비).
- 해협 폭을 '최협 39km'만 말하기.
- 이란의 위협을 '호르무즈 폐쇄 능력'으로 단정 — 실제 봉쇄 여부는 별개.

### 미확인 / 논쟁 중

- 우회 송유관의 실제 가동률·정치적 제약(IEA는 명목 용량만 제시).
- 2026년 통항량(분쟁 영향, 최신 EIA 개정 전).

---

<a id="taiwan_strait"></a>
## 3. 대만 해협 — 126km의 폭, 92%의 칩

**시대** 2025년 기준 (기관별 관측일)

**훅** 폭 126km의 해협이 세계 최첨단 칩의 92%를 지고 있다

**한 줄 줄거리** 지리(폭·중간선)와 산업(파운드리 점유율)을 분리해 놓는다. 두 숫자는 서로 다른 출처, 다른 연도다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 대만 해협은 평균 폭 180km, 최협 126~130km, 길이 약 330~370km다 | 평균 180km · 최협 126~130km · 길이 약 330~370km | `attested` | MOD-S12, MOD-S13 |
| 2 | '중간선'은 1955년 미 공군이 그은 비공식선으로, 중국은 인정하지 않는다 | 데이비스 라인(1955) · 대만 국방부 좌표 27°N 122°E ~ 23°N 118°E · 중국 2020년 부존재 주장 | `attested` | MOD-S13 |
| 3 | 10nm 미만 최첨단 로직 생산능력의 92%가 대만에 있다 | 대만 92% · 한국 8% · 2019년 데이터, SIA/BCG 2021년 보고서 | `attested` | MOD-S16 |
| 4 | TSMC는 세계 파운드리 매출의 70.2%를 차지한다 | 70.2% (2025년 2분기 매출 기준) · 삼성 7.3% · SMIC 5.1% | `attested` | MOD-S14 |
| 5 | TSMC 매출의 74%가 7nm 이하 첨단 공정에서 나온다 | 2025년 웨이퍼 매출의 74%가 7nm 이하 (2024년 69%) | `attested` | MOD-S15 |
| 6 | 대만은 '제1도련선'의 중심에 위치한다고 평가된다 | 제1도련선: 일본~류큐~대만~필리핀 | `consensus` | MOD-S25 |

### 자막 후보 (1줄 고정)

- `tw.width` — 대만해협 평균 180km, 최협 126~130km
- `tw.median` — 중간선은 1955년 비공식선, 중국 부인
- `tw.advanced_capacity` — 최첨단 칩 92%가 대만에서 나온다
- `tw.tsmc_share` — TSMC 점유율 70.2% — 사상 최고
- `tw.tsmc_advanced` — TSMC 매출 74%가 7nm 이하
- `tw.first_island` — 대만은 제1도련선의 중심

### 서술 가이드

- '대만 해협은 국제수역'이라는 주장과 '중국 내해'라는 주장이 충돌한다. 다큐는 양측 주장을 병기하고 어느 쪽도 법적 결론으로 제시하지 않는다.
- '침공 임박' 류의 전망은 수치가 아니다. 이 뱅크는 능력·지리·공급망 수치만 담는다.
- 대만을 '국가'로 부를지 '체제'로 부를지는 정치적 선택이다. 영상에서는 '대만'으로 지칭하고 법적 지위는 서술하지 않는다.

### 나레이션 비트

1. 대만 해협. 폭 180킬로미터, 가장 좁은 곳 126킬로미터.
2. 1955년 그어진 중간선. 중국은 인정하지 않는다.
3. 이 섬에서 나오는 10나노 이하 칩이 세계의 92%.
4. 파운드리 매출 70.2%. 한 회사, TSMC.
5. 바다 폭과 공장 숫자가 같은 지도 위에 놓인다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 대만 해협 | 24.8111 | 119.9283 | - | 평균 폭 180km |
| 타이베이 | 25.0330 | 121.5654 | - | 대만 북부 |
| 신주 | 24.8138 | 120.9675 | - | TSMC 본사·주요 팹 |
| 핑탄섬 | 25.5000 | 119.7500 | - | 최협부 인접 |
| 타이난 | 22.9999 | 120.2269 | - | TSMC 첨단 팹 |

*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*

### 쓰면 안 되는 말 (과장·오류)

- '대만은 세계 최첨단 칩의 92%를 생산한다'를 현재형으로 — 2019년 데이터다.
- '중간선이 국경' — 법적 효력 없다.
- '대만 해협 봉쇄 시 세계 경제 붕괴' — 시나리오.
- 대만의 법적 지위를 단정하는 표현.

### 미확인 / 논쟁 중

- 최신 첨단노드 생산능력 비중(2019년 이후 변화).
- 대만 해협 통과 선박·물동량 공식 통계.

---

<a id="ukraine_war"></a>
## 4. 우크라이나 전선 — 드론·미사일·흑해

**시대** 2022 ~ 2026년 (관측 기준일별)

**훅** 하루 200대의 드론, 1,200km의 전선, 2억 톤의 곡물

**한 줄 줄거리** 전선 길이·점유율·곡물 수송·공습량은 각각 다른 기관이 센다. 이 에피소드는 '누가 센 숫자인지'를 화면에 붙이는 것을 기본 규칙으로 한다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 활성 전선은 약 1,200km, 국경 포함 총 전선은 약 2,100km다 | 활성 전선 약 1,200km(시르스키, 2026-02) · 트래커 1,000~1,100km · 총 전선 2,100km(ISW) | `debated` | MOD-S18, MOD-S26 |
| 2 | 러시아 점유지는 우크라이나 영토의 약 19~20%다 | 19.25%(116,165km², 2026-01-01 DeepState) · 약 20%(ISW, 2025-02) | `consensus` | MOD-S18, MOD-S19 |
| 3 | 2025년 러시아는 4,800km² 안팎을 얻었다 — 영토의 0.8% | ISW 4,831km²(+쿠르스크 473km²) · DeepState 4,336km² · 우크라이나 영토의 0.8% · 일평균 13.24km² | `attested` | MOD-S17, MOD-S18 |
| 4 | 우크라이나 총참모부는 2025년 러시아 사상자를 41만 6,570명으로 집계한다 | 416,570명(2025) · km²당 78명 · 우크라이나 측 발표 | `attested` | MOD-S17 |
| 5 | 우크라이나 해상 회랑으로 2억 톤의 화물이 나갔다 | 200백만 톤(2023-08~2026-06) · 농산물 117.5백만 톤 · 56개국 | `attested` | MOD-S20, MOD-S21 |
| 6 | 2025년 10월 러시아는 드론 5,312대와 미사일 270발을 발사했다 | 드론 5,312대(요격·교란 4,242, 약 80%) · 미사일 270발(146, 54%) — 우크라이나 공군 발표 | `attested` | MOD-S22, MOD-S23 |
| 7 | 2025년 우크라이나 민간 대상 공습은 5만 6,700회로, 2024년의 4배가 넘는다 | 약 56,700회(2025) vs 약 13,300회(2024) · 드론 공격 약 54,700회 vs 11,000회 · 전체 공중무기의 96%가 드론 | `attested` | MOD-S24 |
| 8 | 최대 규모 공습은 2025년 9월 6~7일 밤, 드론 810대와 탄도미사일 13발이었다 | 810대 드론 + 13발 탄도미사일 (2025-09-06/07) | `attested` | MOD-S24 |

### 자막 후보 (1줄 고정)

- `ua.front_length` — 활성 전선 1,200km, 총 2,100km
- `ua.occupied` — 러시아 점유지 약 19~20%
- `ua.gains_2025` — 2025년 러시아 점령 4,800km², 0.8%
- `ua.casualties` — 러시아 사상자 41.6만 명(우크라이나 발표)
- `ua.grain` — 흑해 회랑 2억 톤, 농산물 1.17억 톤
- `ua.drones_oct2025` — 10월 드론 5,312대·미사일 270발
- `ua.air_2025` — 2025년 공습 5.67만 회 — 4배
- `ua.largest_attack` — 최대 공습 — 드론 810대, 9월 6~7일

### 서술 가이드

- 러시아·우크라이나 양측 발표는 모두 전쟁 당사자 자료다. 검증 주체(ISW, UN, 위성)가 없으면 '당국 발표'로 표기한다.
- 점유 면적·사상자는 집계 방법이 다르면 값이 크게 달라진다(DeepState 대 ISW).
- 곡물 수송은 '수송량'이지 '수출액'이 아니다. 톤과 달러를 섞지 않는다.
- 민간 피해 수치는 UN 인권사무소(OHCHR)가 별도 집계한다. 이 뱅크에는 미포함 — 필요하면 별도 확인.

### 나레이션 비트

1. 2022년 2월, 전선은 수도까지 왔다. 2026년, 전선은 동쪽에 고정됐다.
2. 활성 전선 1,200킬로미터. 점유지는 19~20%.
3. 2025년 한 해 러시아가 얻은 땅은 0.8%. 대신 드론은 4배가 됐다.
4. 10월 한 달, 드론 5,312대. 최대 공습은 810대.
5. 흑해는 다르다. 2억 톤의 화물이 오데사에서 나갔다.
6. 땅은 거의 안 움직였는데, 하늘과 바다는 완전히 바뀌었다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 키이우 | 50.4501 | 30.5234 | - | 수도 |
| 오데사 | 46.4825 | 30.7233 | - | 해상 회랑 출발항 |
| 크림반도 | 45.3000 | 34.4000 | - | 2014년 합병 |
| 케르치 해협 | 45.3000 | 36.5000 | - | 아조프해 입구 |
| 도네츠크 | 48.0000 | 37.8000 | - | 주요 전선 |
| 포크롭스크 | 48.2800 | 37.1800 | - | 2025년 최대 격전지 |

*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*

### 쓰면 안 되는 말 (과장·오류)

- '러시아 사상자 41.6만 명'을 검증된 사실로 — 우크라이나 발표다.
- '우크라이나 영토 20% 점령'과 '전선 1,200km'를 같은 지도에서 혼용.
- '곡물 2억 톤 수출' — 누적 화물량이고 곡물은 그 절반 정도.
- '드론 810대 격추' — 발사 수와 격추 수를 구분.
- 점유지 변화율을 '진격 속도'로만 표현 — 방어선·회색지대 때문.

### 미확인 / 논쟁 중

- 민간인 사상자(UN OHCHR 집계 별도).
- 2026년 전선 변화(최신 ISW/DeepState).
- 곡물 회랑의 보험료·운임.

---

## 출처 목록

| ID | 발행처 | 제목 | 발행일 | 접속일 | URL |
|---|---|---|---|---|---|
| MOD-S01 | U.S. Energy Information Administration (EIA) | World Oil Transit Chokepoints | Last updated 2026-03-03 | 2026-11-23 | <https://www.eia.gov/international/analysis/special-topics/World_Oil_Transit_Chokepoints> |
| MOD-S02 | U.S. EIA (copy hosted by Eskom) | 2024 World Oil Transit Chokepoints (June 25, 2024 edition) | 2024-06-25 | 2026-11-23 | <https://www.eskom.co.za/wp-content/uploads/2026/10/68.US-EIA-World-Oil.pdf> |
| MOD-S03 | UNCTAD | Unprecedented shipping disruptions raise risk to global trade, UNCTAD warns | 2024 | 2026-11-23 | <https://unctad.org/news/unprecedented-shipping-disruptions-raise-risk-global-trade-unctad-warns> |
| MOD-S04 | UNCTAD | Red Sea crisis and implications for trade facilitation in Africa | 2024 | 2026-11-23 | <https://unctad.org/news/red-sea-crisis-and-implications-trade-facilitation-africa> |
| MOD-S05 | UNCTAD — Review of Maritime Transport 2024, Chapter II | World shipping fleet and services | 2024 | 2026-11-23 | <https://unctad.org/system/files/official-document/rmt2024ch2_en.pdf> |
| MOD-S06 | UNCTAD Rapid Assessment | Navigating troubled waters: impact to global trade of disruption of shipping routes in the Red Sea, Black Sea and Panama Canal | 2024-02 | 2026-11-23 | <https://unctad.org/system/files/official-document/osginf2024d2_en.pdf> |
| MOD-S07 | Suez Canal Authority — Information Center | Annual Report 2023 (navigation statistics) | 2024 | 2026-11-23 | <https://www.suezcanal.gov.eg/English/Downloads/DownloadsDocLibrary/Navigation%20Reports/Annual%20Reports%E2%80%8B%E2%80%8B%E2%80%8B/2023.pdf> |
| MOD-S08 | Suez Canal Authority — Information Center | Annual Report 2024 (navigation statistics) | 2025 | 2026-11-23 | <https://www.suezcanal.gov.eg/English/Downloads/DownloadsDocLibrary/Navigation%20Reports/Annual%20Reports%E2%80%8B%E2%80%8B%E2%80%8B/2024.pdf> |
| MOD-S09 | International Monetary Fund — PortWatch | Shipping volume through the Suez Canal down 70% y/y in 2024Q3 (PortWatch alert) | 2024-10-10 | 2026-11-23 | <https://www.linkedin.com/posts/international-monetary-fund_shipping-volume-through-the-suez-canal-was-activity-7250119152936398848-vouj> |
| MOD-S10 | World Bank (PortWatch 데이터 기반 분석) | Navigating troubled waters: The Red Sea shipping crisis and its global repercussions | 2024-05-16 | 2026-11-23 | <https://blogs.worldbank.org/en/developmenttalk/navigating-troubled-waters--the-red-sea-shipping-crisis-and-its-> |
| MOD-S11 | International Energy Agency (IEA) | Strait of Hormuz — Oil and LNG Trade Facts | Last updated 2026-02 | 2026-11-23 | <https://www.iea.org/about/strait-of-hormuz> |
| MOD-S12 | Taiwan Government Information Office (archived Yearbook) | Geography — Taiwan Strait | 2010-12-29 (archive) | 2026-11-23 | <https://web.archive.org/web/20101229223825/www.gio.gov.tw/taiwan-website/5-gp/yearbook/2001/chpt01-1.htm> |
| MOD-S13 | Wikipedia | Taiwan Strait | 2026-08-14 | 2026-11-23 | <https://en.wikipedia.org/wiki/Taiwan_Strait> |
| MOD-S14 | TrendForce | 2Q25 Foundry Revenue Surges 14.6% to Record High, TSMC's Market Share Hits 70% | 2025-09-01 | 2026-11-23 | <https://www.trendforce.com/presscenter/news/20250901-12691.html> |
| MOD-S15 | TSMC | 2025 Annual Report, Chapter 2 — Market/Business Summary | 2026 | 2026-11-23 | <https://investor.tsmc.com/static/annualReports/2025/english/pdf/2025_tsmc_ar_e_ch2.pdf> |
| MOD-S16 | Semiconductor Industry Association (SIA) / Boston Consulting Group | Strengthening the Global Semiconductor Supply Chain in an Uncertain Era | 2021-04 | 2026-11-23 | <https://www.semiconductors.org/strengthening-the-global-semiconductor-supply-chain-in-an-uncertain-era/> |
| MOD-S17 | Institute for the Study of War (ISW) | Russian Offensive Campaign Assessment, December 31, 2025 | 2025-12-31 | 2026-11-23 | <https://understandingwar.org/research/russia-ukraine/russian-offensive-campaign-assessment-december-31-2025/> |
| MOD-S18 | militaryspend.org (트래커 집계) | Ukraine War Map: How Much of Ukraine Russia Controls (~19%) | 2026-11-14 (checked) | 2026-11-23 | <https://militaryspend.org/russia-ukraine-front-line> |
| MOD-S19 | Institute for the Study of War (ISW) | Ukraine Fact Sheet, February 21, 2025 | 2025-02-21 | 2026-11-23 | <https://understandingwar.org/research/russia-ukraine/ukraine-fact-sheet-february-21-2025/> |
| MOD-S20 | Ukrainian Sea Ports Authority (USPA / АМПУ) | Український морський коридор: 200 млн тонн вантажів | 2026-06-04 | 2026-11-23 | <https://www.uspa.gov.ua/news/uspa-coridor> |
| MOD-S21 | USPA / Interfax-Ukraine | Some 100 mln tonnes of grain transported via Ukrainian sea corridor since its launch in Aug 2023 | 2026-01-23 | 2026-11-23 | <https://en.interfax.com.ua/news/general/1139057.html> |
| MOD-S22 | ABC News (우크라이나 공군 데이터 분석) | Ukraine's interception rates of Russia's drones and missiles are slipping, data show | 2025-11-12 | 2026-11-23 | <https://abcnews.com/International/ukraines-interception-rates-russias-drones-missiles-slipping-data/story?id=127216305> |
| MOD-S23 | Center for Strategic and International Studies (CSIS) | Russia's Intense Air Campaign in October | 2025-11-14 | 2026-11-23 | <https://www.csis.org/analysis/russias-intense-air-campaign-october> |
| MOD-S24 | Kyiv Dialogue — Ukraine Air War Monitor Vol. XII | Ukraine Air War Monitor Vol. XII (2025 annual review) | 2026-01-20 | 2026-11-23 | <https://www.kyiv-dialogue.org/index.php/en/news/newsreader/ukraine-air-war-monitor-vol-xii.html> |
| MOD-S25 | Journal for Peace and Nuclear Disarmament (Taylor & Francis) | Towards Instability: The Shifting Nuclear-Conventional Dynamics In The Taiwan Strait | 2022-03-31 | 2026-11-23 | <https://doi.org/10.1080/25751654.2022.2055912> |
| MOD-S26 | Euromaidan Press (ISW 인용) | ISW: Russia maintains claims on unoccupied Ukrainian territories despite peace talks | 2025-03-17 | 2026-11-23 | <https://euromaidanpress.com/2025/03/17/isw-russia-maintains-claims-on-unoccupied-ukrainian-territories-despite-peace-talks/> |

*모든 수치는 위 출처를 실제로 열람해 확인한 값만 실었다. 값이 출처마다 다르면 범위로 적고 어느 출처가 어떤 값을 주는지 팩트별 `caution_ko`에 남겼다.*
