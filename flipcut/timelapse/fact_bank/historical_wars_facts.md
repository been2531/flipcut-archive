# 과거 전쟁 재생목록 검증 팩트 뱅크

- 재생목록: **과거 전쟁 (고대~근현대 전쟁사)**
- 생성일: 2026-11-23 · 스키마 `pickle-factbank/1.0` · 에피소드 5개 · 팩트 31개 · 출처 25건
- 원본: `historical_wars_facts.json` (이 문서는 JSON에서 자동 생성 — 직접 고치지 말 것)

> 전투 수치는 사료마다 다르다. 그래서 병력·사상자는 단일 값이 아니라 '누가 센 숫자인지'를 함께 적었다. 고대 사료(Polybius/Livy)와 공식 기관(IWM·AWM·US Army CMH·NHHC·NPS)을 구분해 표기한다.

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
| 1 | [포에니 전쟁 — 한니발과 카르타고의 마지막](#punic_wars) | BC 264 ~ BC 146 | 6 |
| 2 | [나폴레옹 전쟁 — 아우스테를리츠에서 워털루까지](#napoleonic) | AD 1805 ~ AD 1815 | 7 |
| 3 | [1차 세계대전 — 베르됭·솜·갈리폴리](#ww1) | AD 1915 ~ AD 1916 | 7 |
| 4 | [2차 세계대전 — 스탈린그라드·노르망디·미드웨이](#ww2) | AD 1942 ~ AD 1944 | 6 |
| 5 | [한국전쟁 — 낙동강과 인천](#korean_war) | AD 1950 ~ AD 1953 | 5 |

<a id="punic_wars"></a>
## 1. 포에니 전쟁 — 한니발과 카르타고의 마지막

**시대** BC 264 ~ BC 146년 (118년, 세 차례)

**훅** 코끼리 37마리가 알프스를 넘었고, 6만 명이 하루에 죽었다

**한 줄 줄거리** 지중해의 두 강자가 세 번 싸운다. 두 번째 전쟁의 하루(칸나이)가 로마 역사에서 가장 잔인한 숫자로 남는다.

**전략적 전환점** 자마(BC 202) — 카르타고가 해외 영토와 함대를 잃고 로마의 지중해 패권이 굳는다. 칸나이는 전술적 완승이었지만 전쟁을 끝내지 못했다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 포에니 전쟁은 세 차례로, 264~146년 사이 43년간 이어졌다 | 1차 BC 264–241 · 2차 BC 218–201 · 3차 BC 149–146 | `consensus` | HIS-S03, HIS-S04 |
| 2 | 한니발은 BC 218년 가을 알프스를 24일 만에 넘었다 | BC 218년 · 24일 횡단 · 도착 시 보병 2만·기병 6천 | `attested` | HIS-S03 |
| 3 | 칸나이 전투(BC 216년 8월 2일)에서 로마군은 보병 8만·기병 6천, 카르타고군은 약 5만이었다 | BC 216.8.2 · 로마 80,000보병+6,000기병(총 86,400설) / 카르타고 약 50,000(32,000보병+10,000기병+8,000경보병) | `debated` | HIS-S01, HIS-S02 |
| 4 | 칸나이 하루에 로마군 4만8천~7만 명이 죽었다 — 사료에 따라 두 배 차이 | Polybius 70,000 전사 · Livy 48,200 전사 (+포로 1만~1.9만) | `debated` | HIS-S01, HIS-S02 |
| 5 | 자마에서 한니발이 스키피오에게 패하고 카르타고는 항복한다 — BC 202년 | BC 202년 자마 · BC 201년 강화 | `consensus` | HIS-S03 |
| 6 | 3차 전쟁 끝에 로마가 카르타고를 완전히 파괴하고 주민 5만을 노예로 팔았다 | BC 146년 · 생존자 50,000명 노예화 | `attested` | HIS-S03 |

### 자막 후보 (1줄 고정)

- `pw.span` — BC 264~146, 세 번의 포에니 전쟁
- `pw.alps` — BC 218 알프스 24일 — 보병 2만·기병 6천
- `pw.cannae_forces` — 칸나이 — 로마 8만 대 카르타고 5만
- `pw.cannae_losses` — 칸나이 하루, 로마 4만8천~7만 전사
- `pw.zama` — BC 202 자마 — 한니발의 마지막 패배
- `pw.carthage_146` — BC 146 카르타고 소멸 — 소금은 후대 창작

### 나레이션 비트

1. 지중해의 두 도시. 하나는 바다를 쥐고, 하나는 보병을 쥔다.
2. BC 218년, 한니발이 코끼리 37마리와 함께 알프스를 넘는다. 24일.
3. BC 216년 8월 2일, 칸나이. 로마 8만이 포위되고 하루에 수만 명이 죽는다.
4. BC 202년 자마. 한니발이 처음으로 완전히 진다.
5. BC 146년, 로마는 카르타고를 지도에서 지운다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 칸나이 | 41.3064 | 16.1325 | - | BC 216년 8월 2일 전투지 |
| 카르타고 | 36.8528 | 10.3233 | - | BC 146년 파괴 |
| 자마 | 36.1000 | 9.4000 | - | BC 202년 결정전 — 장소 논쟁 |
| 로마 | 41.8922 | 12.4852 | - | 승전의 종착지 |

*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*

### 쓰면 안 되는 말 (과장·오류)

- '카르타고에 소금을 뿌렸다' — 19세기 창작.
- '한니발이 알프스를 코끼리 37마리와 함께 넘어 37마리가 살아남았다' — 생존 수 미상.
- '칸나이에서 로마군 7만이 죽었다'를 확정 사실로 — Polybius 값이고 Livy는 4만8천.
- 카르타고를 '아프리카 제국'으로 단순화 — 실제로는 해상 무역 네트워크.

### 미확인 / 논쟁 중

- 칸나이 로마군 규모와 사상자 수.
- 자마 전투의 정확한 위치.
- 한니발의 알프스 횡단 경로(여러 후보).

---

<a id="napoleonic"></a>
## 2. 나폴레옹 전쟁 — 아우스테를리츠에서 워털루까지

**시대** AD 1805 ~ 1815년 (10년)

**훅** 정เสน의 하루, 그리고 몰락의 하루

**한 줄 줄거리** 같은 인물이 10년 사이에 완승과 완패를 모두 만든다. 아우스테를리츠와 워털루, 두 날의 병력과 손실을 나란히 놓는다.

**전략적 전환점** 아우스테를리츠(1805)가 프랑스의 전성기를 열고, 워털루(1815)가 23년 전쟁과 나폴레옹 시대를 닫는다. 같은 인물의 정점과 종점이 10년 사이에 놓인다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 아우스테를리츠 전투는 1805년 12월 2일, 모라비아에서 벌어졌다 | AD 1805년 12월 2일 · 아우스테를리츠(현 체코 슬라브코프) | `attested` | HIS-S05 |
| 2 | 프랑스군 6만5천~7만5천, 연합군 7만3천~8만9천이 맞섰다 | 프랑스 65,000–75,000 / 연합 73,000–89,000 | `debated` | HIS-S05 |
| 3 | 프랑스 손실 약 9천, 연합군 손실 2만7천~3만6천 | 프랑스 8,569–9,288 / 연합 27,000–36,000 (포로 11,000–12,000) | `debated` | HIS-S05, HIS-S06 |
| 4 | 이 전투로 제3차 대불동맹이 붕괴하고 신생로마제국이 해체됐다 | 프레스부르크 조약 1805.12.26 → 신성로마제국 해체 1806 | `consensus` | HIS-S05 |
| 5 | 워털루에서 프랑스 7만2천이 영연합 6만8천과 프로이센 5만을 상대했다 | 프랑스 72,000–73,000 / 앵글로연합 68,000 / 프로이센 약 50,000 | `attested` | HIS-S07, HIS-S08 |
| 6 | 워털루 하루에 양측 합계 약 5만 명이 죽거나 다쳤다 | 프랑스 26,000–27,000 / 연합 24,000 (영연합 17,000 + 프로이센 7,000) | `consensus` | HIS-S07, HIS-S08 |
| 7 | 워털루는 23년 전쟁을 끝내고 나폴레옹을 최종적으로 몰락시켰다 | 1815년 6월 18일 · 백일천하 종결 | `consensus` | HIS-S08 |

### 자막 후보 (1줄 고정)

- `np.austerlitz_date` — 1805년 12월 2일, 아우스테를리츠
- `np.austerlitz_forces` — 아우스테를리츠 — 6.5만 대 8만
- `np.austerlitz_losses` — 아우스테를리츠 — 프랑스 9천, 연합 3만
- `np.austerlitz_result` — 아우스테를리츠 이후 — 동맹 붕괴, 제국 해체
- `np.waterloo_forces` — 워털루 — 프랑스 7.2만 대 연합 11.8만
- `np.waterloo_losses` — 워털루 하루 — 양측 5만 명 손실
- `np.waterloo_result` — 워털루 — 23년 전쟁의 마지막 날

### 나레이션 비트

1. 1805년 12월 2일, 모라비아. 나폴레옹의 대관식 1주년.
2. 프랑스 7만, 연합 8만. 프랑스가 더 적다.
3. 연합군의 허를 찌르고, 하루 만에 3만을 잃게 만든다.
4. 10년 뒤, 1815년 6월 18일 벨기에의 작은 마을.
5. 프랑스 7만 2천 대 영연합 6만 8천, 그리고 오후에 도착하는 프로이센 5만.
6. 하루에 5만 명. 23년 전쟁이 여기서 끝난다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 아우스테를리츠 | 49.1280 | 16.7620 | - | 현 체코 슬라브코프 |
| 워털러 | 50.6781 | 4.4122 | - | 현 벨기에 |
| 브뤽셀 | 50.8503 | 4.3517 | - | 워털루 남쪽 14km |
| 파리 | 48.8566 | 2.3522 | - | 나폴레옹의 수도 |

*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*

### 쓰면 안 되는 말 (과장·오류)

- '아우스테를리츠에서 연합군이 10만이었다' — 나폴레옹 선전 수치.
- '워털루에서 프랑스가 처음부터 두 배에 싸웠다' — 프로이센군은 후반 증원.
- '나폴레옹이 워털루에서 전술적으로 실수만 했다' — 역사가 판단이지 사료 사실이 아니다.
- 부상자를 '사망자'로 부르는 표현.

### 미확인 / 논쟁 중

- 아우스테를리츠 연합군 실제 병력(7.3만~8.9만).
- 워털루 프랑스 손실 범위(2.6만~4만).

---

<a id="ww1"></a>
## 3. 1차 세계대전 — 베르됭·솜·갈리폴리

**시대** AD 1915 ~ 1916년

**훅** 열 달에 70만, 하루에 5만 7천, 8개월에 50만

**한 줄 줄거리** 세 전장, 세 가지 다른 참사. 참호와 상륙장에서 숫자를 어떻게 읽어야 하는지 비교한다.

**전략적 전환점** 1916년 베르됭과 솜에서 어느 쪽도 서부전선을 돌파하지 못했다. 전쟁은 영토 획득이 아닌 소모전으로 고정된다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 베르됭 전투는 1916년 2월 21일 07시 15분에 시작해 12월 18일 끝났다 | 1916.2.21 ~ 1916.12.18 · 약 300일 | `attested` | HIS-S11 |
| 2 | 베르됭에서 양측 70만 명이 죽거나 다쳤고, 사망만 30만 6천이었다 | 총 700,000 (사망·실종 306,000 + 부상 약 400,000) · 프랑스 사망 163,000 / 독일 143,000 | `consensus` | HIS-S11 |
| 3 | 솜 전투는 141일 동안 이어졌고 양측 100만 명 이상이 사상자가 됐다 | 1916.7.1 ~ 11.18 · 141일 · 사상자 1,000,000+ · 최대 진격 7마일(약 10km) | `attested` | HIS-S09, HIS-S10 |
| 4 | 솜 첫날 영국군은 57,470명의 사상자를 냈고, 19,240명이 죽었다 | 57,470 사상 · 19,240 전사 (1916.7.1) | `attested` | HIS-S09 |
| 5 | 갈리폴리 상륙은 1915년 4월 25일 새벽에 시작됐고, 1916년 1월 9일 철수로 끝났다 | 1915.4.25 ~ 1916.1.9 · 약 260일 | `attested` | HIS-S12 |
| 6 | 갈리폴리에서 연합군 11만 5천, 오스만군 18만 6천이 사상자가 됐다 | 연합 115,000 / 오스만 186,000 사상 · 사망은 영국 26,054, 프랑스 9,787, 호주 8,709, 오스만 86,700 | `attested` | HIS-S12, HIS-S13 |
| 7 | 갈리폴리 영국군 사상자 21만 3천 중 14만 5천은 전투가 아니라 질병이었다 | 213,000 중 145,000 (68%) 질병 | `attested` | HIS-S12 |

### 자막 후보 (1줄 고정)

- `w1.verdun_span` — 베르됭 1916.2.21~12.18 — 300일
- `w1.verdun_losses` — 베르됭 70만 사상 — 사망 30만 6천
- `w1.somme_span` — 솜 141일 — 100만 사상, 10km 전진
- `w1.somme_day1` — 솜 첫날 — 5만7천 사상, 1만9천 전사
- `w1.gallipoli_span` — 갈리폴리 1915.4.25~1916.1.9
- `w1.gallipoli_losses` — 갈리폴리 — 연합 11.5만, 오스만 18.6만
- `w1.gallipoli_illness` — 갈리폴리 영국 사상자 68%는 질병

### 나레이션 비트

1. 1916년 2월 21일, 베르됭. 1시간에 10만 발이 넘는 포탄.
2. 300일. 사망 30만 6천, 부상 40만. 땅은 거의 그대로.
3. 같은 해 7월 1일, 솜. 하루에 영국군 5만 7천 사상자.
4. 141일 뒤, 100만 사상자에 전진은 10킬로미터.
5. 남쪽에서는 갈리폴리. 1915년 4월 25일 새벽.
6. 8개월 만에 철수. 연합 11만 5천, 오스만 18만 6천.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 베르됭 | 49.1600 | 5.3800 | - | 뫼즈 강 요새 도시 |
| 솜 전장 | 50.0156 | 2.6975 | - | 피카르디 |
| 갈리폴리 | 40.2400 | 26.2800 | - | 다르다넬스 서안 |
| 이스탄불 | 41.0082 | 28.9784 | - | 콘스탄티노폴리스 — 캠페인의 목표 |

*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*

### 쓰면 안 되는 말 (과장·오류)

- '베르됭에서 프랑스가 영토를 되찾았으니 승리' — 전략적 평가는 학자마다 갈린다.
- '솜은 영국군만 싸운 전투' — 프랑스군도 6개 사단 참전.
- '갈리폴리는 호주·뉴질랜드만의 전투' — 영국·프랑스·인도군 포함.
- 사상자를 전사자로 바꿔 말하기.

### 미확인 / 논쟁 중

- 베르됭의 정확한 사망자 집계(프랑스 163,000 / 독일 143,000은 추정).
- 오스만군 사망자 66,000 대 86,700.

---

<a id="ww2"></a>
## 4. 2차 세계대전 — 스탈린그라드·노르망디·미드웨이

**시대** AD 1942 ~ 1944년

**훅** 다섯 달에 50만, 하루에 15만 6천, 오 분에 항모 3척

**한 줄 줄거리** 전쟁의 방향이 바뀔 때는 숫자가 먼저 움직인다. 동부전선·서부전선·태평양, 세 전환점의 실제 수치.

**전략적 전환점** 1942년 미드웨이에서 태평양의 주도권이, 1943년 스탈린그라드에서 동부전선의 주도권이 넘어간다고 평가된다. 1944년 노르망디는 서부전선을 연다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 스탈린그라드 전투는 1942년 8월 23일 시작해 1943년 2월 2일 끝났다 | 1942.8.23 ~ 1943.2.2 · 약 5개월 | `consensus` | HIS-S15 |
| 2 | 독일군은 스탈린그라드에서 50만을 잃고 9만 1천이 포로가 됐다 | 독일 손실 500,000 (그중 91,000 포로) | `consensus` | HIS-S14, HIS-S15 |
| 3 | 노르망디 상륙 첫날 15만 6천 명이 다섯 해변에 올랐다 | 156,000명 (해상 132,000~133,000 + 공수 18,000~23,000) · 함정 5,000~6,939척 · 항공기 11,000기 | `attested` | HIS-S16, HIS-S17 |
| 4 | D-Day 연합군 사상자는 약 1만, 그중 미군 6,603명이었다 | 미군 6,603(전사 1,465) / 영국 2,700 / 캐나다 1,074(전사 359) / 독일 4,000~9,000 | `attested` | HIS-S16, HIS-S17 |
| 5 | 미드웨이에서 일본 항모 4척이 침몰했다 — 1942년 6월 4일 | 1942.6.3~6.6 · 일본 항모 4척(아카기·가가·소류·히류) 격침 · 미군 요크타운 침몰 | `attested` | HIS-S18, HIS-S19 |
| 6 | 미드웨이에서 일본은 항공기 256기·3,000명 이상, 미군은 항공기 144기·300명을 잃었다 | 일본 256기·3,000+명 / 미군 144기·300명 | `attested` | HIS-S25 |

### 자막 후보 (1줄 고정)

- `w2.stalingrad_span` — 스탈린그라드 1942.8.23~1943.2.2
- `w2.stalingrad_losses` — 스탈린그라드 — 독일 50만 손실, 9.1만 포로
- `w2.normandy_forces` — D-Day — 15만 6천 명, 다섯 해변
- `w2.normandy_losses` — D-Day 사상 약 1만 — 전사는 그보다 적다
- `w2.midway` — 미드웨이 — 5분에 항모 3척, 총 4척
- `w2.midway_cost` — 미드웨이 손실 — 일본 256기, 미군 144기

### 나레이션 비트

1. 1942년 8월 23일, 볼가 강가의 도시. 독일 6군이 들어온다.
2. 거리 하나하나를 두고 5달. 독일 50만 손실, 포로 9만 1천.
3. 태평양, 1942년 6월 4일. 5분 사이 항모 3척이 불탄다.
4. 1944년 6월 6일. 15만 6천 명이 다섯 해변에 오른다.
5. 첫날 사상자 약 1만. 전사는 그보다 적다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 스탈린그라드 | 48.7000 | 44.5170 | - | 현 볼고그라드 |
| 오마하 해변 | 49.3690 | -0.8710 | - | D-Day 최대 격전지 |
| 미드웨이 환초 | 28.2070 | -177.3730 | - | 태평양 |
| 펄 하버 | 21.3640 | -157.9500 | - | 6개월 전 공습지 |

*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*

### 쓰면 안 되는 말 (과장·오류)

- '스탈린그라드에서 독일 30만이 전사' — 손실 50만은 사상·실종·포로 합계.
- 'D-Day에 1만 명이 죽었다' — 1만은 사상자.
- '미드웨이에서 일본 항모 4척만 잃었다' — 순양함·구축함·항공기 손실 포함.
- 노르망디를 '하루 만에 끝난 상륙작전'으로 묘사 — 교두보 확보는 6월 11일경.

### 미확인 / 논쟁 중

- 스탈린그라드 총 사상자 범위(80만~150만).
- D-Day 함정 수(5,000 대 6,939).

---

<a id="korean_war"></a>
## 5. 한국전쟁 — 낙동강과 인천

**시대** AD 1950 ~ 1953년

**훅** 100마일 방어진지, 그리고 110마일 뒤의 상륙

**한 줄 줄거리** 밀어붙이던 북한군이 낙동강에서 멈추고, 인천에 상륙한 유엔군이 허리를 끊는다. 3년 전쟁의 두 전환점.

**전략적 전환점** 인천상륙(1950.9.15)이 전쟁의 방향을 뒤집는다. 낙동강에서 버틴 8월이 없었다면 상륙도 없었다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 전쟁은 1950년 6월 25일에 시작해 1953년 7월 27일 정전협정으로 멈췄다 | 1950.6.25 ~ 1953.7.27 · 3년 1개월 · 정전협상 158회(2년 17일) | `attested` | HIS-S24 |
| 2 | 낙동강 방어선은 남북 100마일·동서 50마일의 직사각형이었다 | 1950.8.4 형성 · 약 160km × 80km · 9월 1일 유엔군 180,000명(한국군 92,000) | `attested` | HIS-S20 |
| 3 | 인천상륙작전은 1950년 9월 15일, 7만 5천 명과 260여 척으로 감행됐다 | 1950.9.15 · 병력 약 75,000 · 함정 261척(또는 약 230척) | `attested` | HIS-S21, HIS-S22 |
| 4 | 인천 상륙으로 북한군 보급선이 끊기고 서울이 13일 만에 되찾아졌다 | 9.15 상륙 → 9.19 김포 → 9.28 서울 탈환 | `attested` | HIS-S21 |
| 5 | 미군 전사자는 36,574명, 전쟁기간 사망자는 54,246명으로 집계된다 | 전사 36,574 + KATUSA 7,114 / 전쟁기간 미군 사망 54,246 · 부상 103,284 · 실종 8,177 · 포로 7,140 / 유엔군 사망 628,833 | `attested` | HIS-S23 |

### 자막 후보 (1줄 고정)

- `kw.span` — 1950.6.25~1953.7.27 — 정전, 평화조약 아님
- `kw.pusan` — 낙동강 방어선 — 160km × 80km
- `kw.inchon` — 1950.9.15 인천 — 7.5만 명, 260척
- `kw.inchon_effect` — 인천 13일 만에 서울 탈환
- `kw.casualties` — 미군 전사 3.6만, 전쟁기간 사망 5.4만

### 나레이션 비트

1. 1950년 6월 25일. 사흘 만에 서울이 떨어지고, 유엔군은 남쪽으로 밀린다.
2. 8월 4일, 낙동강. 남북 100마일, 동서 50마일의 마지막 사각형.
3. 9월 15일, 인천. 조수 간만의 차이 9m, 상륙은 만조 두 시간 안에.
4. 13일 만에 서울. 북한군의 보급선이 끊긴다.
5. 그리고 3년. 1953년 7월 27일, 정전협정.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 부산 | 35.1000 | 129.0400 | - | 낙동강 방어선의 최후 거점 |
| 낙동강 방어선 | 35.5500 | 128.4500 | - | 남북 100마일 |
| 인천 | 37.4560 | 126.5940 | - | 1950.9.15 상륙 |
| 서울 | 37.5665 | 126.9780 | - | 1950.9.28 탈환 |
| 38선 | 38.0000 | 127.5000 | - | 분단선 |

*좌표: 각 행의 coord_source 참조 — 근사치는 ±1km 수준*

### 쓰면 안 되는 말 (과장·오류)

- '한국전쟁이 끝났다' — 정전이다.
- '미군 5만 4천 명 전사' — 36,574는 전투 전사, 54,246은 전쟁기간 전체 사망.
- '인천상륙은 성공이 당연했다' — 조수·지형 때문에 반대가 많았다.
- '낙동강에서 북한군이 전멸했다' — 격퇴·지연이지 전멸이 아니다.

### 미확인 / 논쟁 중

- 남북한·중국군 사상자 수치.
- 인천상륙 함정 수(230 대 261).

---

## 출처 목록

| ID | 발행처 | 제목 | 발행일 | 접속일 | URL |
|---|---|---|---|---|---|
| HIS-S01 | Wikipedia | Battle of Cannae | 2026-11-17 | 2026-11-23 | <https://en.wikipedia.org/wiki/Battle_of_Cannae> |
| HIS-S02 | University of Richmond (Polybius, Histories III.107-118 trans.) | Polybius: The Battle of Cannae, 216 BCE | BC 2세기 원전 | 2026-11-23 | <https://facultystaff.richmond.edu/~wstevens/romanhistory/history222texts/polybiuscannae.pdf> |
| HIS-S03 | Wikipedia | Punic Wars | 2026-08-22 | 2026-11-23 | <https://en.wikipedia.org/wiki/Punic_Wars> |
| HIS-S04 | World History Encyclopedia | Punic Wars | n/a | 2026-11-23 | <https://www.worldhistory.org/Punic_Wars/> |
| HIS-S05 | Wikipedia | Battle of Austerlitz | 2026-11-18 | 2026-11-23 | <https://en.wikipedia.org/wiki/Battle_of_Austerlitz> |
| HIS-S06 | HistoryOfWar.org | Battle of Austerlitz, 2 December 1805 | n/a | 2026-11-23 | <https://www.historyofwar.org/articles/battles_austerlitz.html> |
| HIS-S07 | Wikipedia | Battle of Waterloo | 2026-11-16 | 2026-11-23 | <https://en.wikipedia.org/wiki/Battle_of_Waterloo> |
| HIS-S08 | National Army Museum (UK) | Battle of Waterloo | n/a | 2026-11-23 | <https://www.nam.ac.uk/explore/battle-waterloo> |
| HIS-S09 | Imperial War Museums | What Happened on the First Day of the Battle of the Somme? | n/a | 2026-11-23 | <https://www.iwm.org.uk/history/first-world-war/somme/first-day> |
| HIS-S10 | Imperial War Museums | The Battle of the Somme: 5 Things You Need to Know | n/a | 2026-11-23 | <https://www.iwm.org.uk/history/first-world-war/somme/key-facts> |
| HIS-S11 | Mémorial de Verdun | The Battle of Verdun | n/a | 2026-11-23 | <https://memorial-verdun.fr/en/ressources/la-bataille-de-verdun> |
| HIS-S12 | Imperial War Museums | The Gallipoli Campaign in the First World War | n/a | 2026-11-23 | <https://www.iwm.org.uk/history/first-world-war/gallipoli> |
| HIS-S13 | Australian War Memorial | The cost (Understanding Gallipoli) | n/a | 2026-11-23 | <https://www.awm.gov.au/learn/schools/resources/understanding-gallipoli/cost> |
| HIS-S14 | Imperial War Museums | What You Need To Know About The Battle Of Stalingrad | n/a | 2026-11-23 | <https://www.iwm.org.uk/history/second-world-war/eastern-front/what-you-need-to-know-about-the-battle-of-stalingrad> |
| HIS-S15 | Wikipedia | Battle of Stalingrad | 2026-11-12 | 2026-11-23 | <https://en.wikipedia.org/wiki/Battle_of_Stalingrad> |
| HIS-S16 | The National WWII Museum | Fact Sheet: The D-Day Invasion at Normandy – June 6, 1944 | n/a | 2026-11-23 | <https://www.nationalww2museum.org/sites/default/files/2017-07/normandy-dday-invasion-fact-sheet.pdf> |
| HIS-S17 | UK Government / Royal Military Academy Sandhurst (Dr Stephen Hart) | The D-Day Landings Northern France 6 June 1944 | n/a | 2026-11-23 | <https://assets.publishing.service.gov.uk/media/5a78d775ed915d07d35b2d91/ww2_dday.pdf> |
| HIS-S18 | Naval History and Heritage Command (U.S. Navy) | Battle of Midway Combat Narrative (75th Anniversary Edition) | 2017 | 2026-11-23 | <https://www.history.navy.mil/content/dam/nhhc/browse-by-topic/War%20and%20Conflict/WWII/midway-170519.pdf> |
| HIS-S19 | Naval History and Heritage Command (U.S. Navy) | June 3 — Today in History: Battle of Midway opens | n/a | 2026-11-23 | <https://www.history.navy.mil/today-in-history/june-3.html> |
| HIS-S20 | U.S. Army Center of Military History | The Korean War: The Outbreak (CMH Pub 19-6, William J. Webb) | n/a | 2026-11-23 | <https://history.army.mil/Portals/143/Images/Publications/Publication%20By%20Title%20Images/K%20Pdf/CMH_Pub_19-6.pdf> |
| HIS-S21 | Naval History and Heritage Command (U.S. Navy) | Inchon Landing (Operation Chromite) | n/a | 2026-11-23 | <https://www.history.navy.mil/browse-by-topic/wars-conflicts-and-operations/korean-war/korea-operations/inchon.html> |
| HIS-S22 | U.S. Department of Defense | U.S. Commemorates Those Who Served in Korean War | 2021-06-24 | 2026-11-23 | <https://www.defense.gov/News/Feature-Stories/Story/Article/2664200/us-commemorates-those-who-served-in-korean-war/> |
| HIS-S23 | U.S. National Park Service — Korean War Veterans Memorial | Wall and Pool of Remembrance | 2022-07-26 | 2026-11-23 | <https://www.nps.gov/kowa/learn/historyculture/wall-and-pool-of-remembrance.htm> |
| HIS-S24 | U.S. Department of Defense | Korean War Memorial — Facts | n/a | 2026-11-23 | <https://www.defense.gov/Multimedia/Experience/Korean-War-Memorial/> |
| HIS-S25 | U.S. Navy (navy.mil) | Gumption, Cunning, and Spirit: Winning the Battle of Midway | 2018-06-06 | 2026-11-23 | <https://www.navy.mil/Press-Office/News-Stories/Article/2249643/gumption-cunning-and-spirit-winning-the-battle-of-midway/> |

*모든 수치는 위 출처를 실제로 열람해 확인한 값만 실었다. 값이 출처마다 다르면 범위로 적고 어느 출처가 어떤 값을 주는지 팩트별 `caution_ko`에 남겼다.*
