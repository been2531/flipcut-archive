# 성경 재생목록 검증 팩트 뱅크

- 재생목록: **성경 (5대 제국 · 사도행전)**
- 생성일: 2026-11-23 · 스키마 `pickle-factbank/1.0` · 에피소드 6개 · 팩트 42개 · 출처 32건
- 원본: `biblical_facts.json` (이 문서는 JSON에서 자동 생성 — 직접 고치지 말 것)

> 성경 구절은 원전 텍스트(primary_text), 고고학·세속 사료는 extra-biblical 근거로 분리했다. 연대는 '본문이 말하는 값'과 '학계가 계산한 값'을 구분했고, 외부 사료가 없는 사건은 없다고 명시했다.

## 상태 표기

| 코드 | 의미 |
|---|---|
| `attested` | 1차 사료·공식 통계에서 직접 확인됨 |
| `consensus` | 학계·기관 다수 견해 |
| `debated` | 견해가 갈림 — 값은 범위로 제시 |
| `reconstructed` | 복원·추정값 (계산 근거 있음) |
| `primary_text` | 원전 텍스트 자체가 근거 (성경 구절 등) |

## 에피소드 인덱스

| # | 에피소드 | 시대 | 팩트 수 |
|---|---|---|---|
| 1 | [출애굽 — 이집트에서 시내산까지](#exodus) | BC 1446 ~ BC 1208 | 8 |
| 2 | [통일왕국 — 사울·다윗·솔로몬](#united_monarchy) | BC 1030 ~ BC 930 | 7 |
| 3 | [5대 제국 교체기 — 앗수르에서 로마까지](#five_empires) | BC 722 ~ AD 70 | 8 |
| 4 | [예수 공생애 — 갈릴리에서 예루살렘까지](#jesus_ministry) | AD 27 ~ AD 33 | 8 |
| 5 | [바울의 전도여행 — 안디옥에서 로마까지](#paul_journeys) | AD 34 ~ AD 62 | 7 |
| 6 | [요한계시록 7교회 — 아시아의 일곱 도시](#revelation_churches) | AD 69 ~ AD 95 | 4 |

<a id="exodus"></a>
## 1. 출애굽 — 이집트에서 시내산까지

**시대** BC 15세기설(전통) 또는 BC 13세기설 — 논쟁

**훅** 430년 만의 탈출, 그 경로에는 아직 확정된 지도가 없다

**한 줄 줄거리** 본문이 말하는 연대와 고고학이 말하는 연대가 200년 어긋나는 사건. 어느 쪽도 확정하지 않고 두 값을 나란히 세운다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 이집트 체류 기간은 430년으로 기록된다 | 430년 | `primary_text` | BIB-S01 |
| 2 | 성전 착공은 출애굽 후 480년 — 문자적으로 계산하면 출애굽은 BC 1446년 | 성전 착공 BC 967~966년 → 출애굽 BC 1446년 | `reconstructed` | BIB-S01, BIB-S16 |
| 3 | 출애굽 인원은 '도보로 걸은 남자 60만'으로 기록된다 | 남자 60만 명 — 가족 포함 약 200만 명으로 계산됨 | `primary_text` | BIB-S01, BIB-S19 |
| 4 | 국고성 라암셋과 비돔 건설 — 지명이 BC 13세기 람세스 시대와 맞물린다 | BC 13세기(후기 연대설의 근거) | `debated` | BIB-S19 |
| 5 | BC 1208년 메르넵타 석비에 '이스라엘'이 처음 등장한다 | BC 1208년 (메르넵타 5년) | `attested` | BIB-S02, BIB-S03 |
| 6 | 출애굽 사건 자체를 직접 입증하는 이집트·시나이 유물은 아직 없다 | 직접 증거 없음 (부재 증거) | `consensus` | BIB-S18, BIB-S19 |
| 7 | 시내산(호렙산)의 실제 위치는 확정되지 않았다 | 미확정 — 전승지 제벨 무사(시나이반도 남부) | `debated` | BIB-S01, BIB-S28 |
| 8 | 경로는 라암셋→숙곳→에담→비하히롯→바알스본→바다→마라→엘림→르비딤→시내산 순으로 기록된다 | 본문상 10개 지점 | `primary_text` | BIB-S01, BIB-S28 |

### 자막 후보 (1줄 고정)

- `ex.430` — 이집트 체류 430년, 그날에 나왔다
- `ex.480_1446` — 480년을 더하면 BC 1446 — 조기 연대
- `ex.600k` — 도보 남자 60만 — 가족 포함 200만
- `ex.ramesses` — 라암셋·비돔 → BC 13세기설의 근거
- `ex.merneptah` — BC 1208 메르넵타 석비 — 최초의 이스라엘
- `ex.no_evidence` — 출애굽 직접 증거는 아직 없다
- `ex.sinai` — 시내산 위치는 아직 확정되지 않았다
- `ex.itinerary` — 라암셋→숙곳→홍해→마라→엘림→시내산

### 나레이션 비트

1. 430년. 숫자 하나로 시작한다. 이집트에 머문 시간이 430년이라고 본문은 못박는다.
2. 라암셋을 떠나 숙곳, 에담. 광야 끝에 진을 친다.
3. 바다 앞, 비하히롯과 바알스본 사이. 뒤에는 바로의 군대.
4. 바다가 갈라지고, 마라의 쓴 물, 엘림의 열두 샘.
5. 르비딤에서 물이 없어 다투고, 석 달 만에 시내 광야에 닿는다.
6. 그런데 이 경로에는 확정된 지도가 없다. 1208년 메르넵타 석비가 '이스라엘'을 처음 부른다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 라암셋 | 30.7994 | 31.8342 | 514 | 출발지 |
| 숙곳(애굽) | 30.5527 | 32.0990 | 278 | 2차 진영 |
| 에담 | 30.5475 | 31.9636 | 263 | 광야 끝 |
| 비하히롯 | 30.2252 | 32.4695 | 64 | 바다 앞 진영 (신뢰도 낮음) |
| 바알스본 | 30.8606 | 32.1714 | 217 | 바다 건너 맞은편 (신뢰도 낮음) |
| 마라 | 29.3460 | 32.9428 | 287 | 쓴 물 |
| 엘림 | 29.2547 | 32.9158 | 448 | 12샘·70종려 |
| 르비딤 | 28.6231 | 33.8803 | 320 | 물 없음·아말렉 |
| 시내산 | 28.5397 | 33.9733 | 463 | 전승지 (신뢰도 463) |
| 가데스 바네아 | 30.6483 | 34.4222 | 773 | 광야 40년의 중심 기지 |

*좌표: OpenBible.info Bible Geocoding (CC BY 4.0) — confidence 1000=1차 비정, 500 이상 권장*

### 쓰면 안 되는 말 (과장·오류)

- '출애굽은 고고학으로 증명되었다' — 증명되지 않았다.
- '시내산은 시나이반도 제벨 무사가 맞다' — 전승지일 뿐이다.
- '60만 명이 40년 동안 시나이를 걸었다'는 규모를 단정 — 본문 숫자와 고고학이 충돌한다.
- 홍해를 '갈라진 바다의 정확한 좌표'로 표시 — 수심·지형 모델 없이 단정 금지.

### 미확인 / 논쟁 중

- 출애굽 연대: BC 1446년(조기) 대 BC 13세기(후기) — 어느 쪽도 확정 아님.
- 출애굽 사건의 역사성 자체가 학계 논쟁.
- 홍해(얌 수프) 위치와 도하 지점 미확정.

---

<a id="united_monarchy"></a>
## 2. 통일왕국 — 사울·다윗·솔로몬

**시대** BC 11세기 말 ~ BC 10세기 말 (약 120년)

**훅** 세 왕, 120년. 그리고 왕조의 이름이 적힌 돌이 나온다

**한 줄 줄거리** 성경 연대표와 아시리아·아람 사료를 맞물려 세운 120년. 다윗 왕조는 성경 밖 비문으로 확인되고, 왕국의 크기는 여전히 논쟁이다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 사울의 재위는 대략 BC 1030~1010년으로 잡힌다 | BC 1030–1010 (Galil) / 1021–1000 (Albright–Thiele) | `debated` | BIB-S16, BIB-S25 |
| 2 | 다윗은 40년을 다스렸고, 헤브론 7년 6개월·예루살렘 33년으로 기록된다 | BC 1010–970년 · 40년 (헤브론 7년 6개월 + 예루살렘 33년) | `consensus` | BIB-S01, BIB-S16, BIB-S25 |
| 3 | 솔로몬도 40년을 다스렸다 — BC 970~931년 | BC 970–931년 · 40년 | `consensus` | BIB-S01, BIB-S16, BIB-S25 |
| 4 | 성전은 솔로몬 4년째 지브월에 시작해 7년 만인 11년째 불월에 완성됐다 | 착공 BC 967/966년 · 완공 BC 960/959년 (7년 공사) | `reconstructed` | BIB-S01, BIB-S16 |
| 5 | BC 9세기 텔 단 석비에 '다윗의 집'이 새겨져 있다 | BC 9세기 (하사엘, BC 842~806년경) | `attested` | BIB-S04 |
| 6 | 왕국은 BC 931/930년에 둘로 나뉜다 | BC 931/930년 | `consensus` | BIB-S16, BIB-S26 |
| 7 | 다윗·솔로몬 왕국의 실재는 다수설이지만, 그 규모와 성격은 지금도 논쟁이다 | 실재 다수설 / 규모는 미확정 | `debated` | BIB-S27 |

### 자막 후보 (1줄 고정)

- `um.saul` — 사울, 대략 BC 1030~1010
- `um.david` — 다윗 40년 — 헤브론 7년 반, 예루살렘 33년
- `um.solomon` — 솔로몬 40년, BC 970~931
- `um.temple` — 성전 7년 공사 — BC 967~960
- `um.teldan` — BC 9세기 돌에 '다윗의 집' — 성경 밖 최초
- `um.division` — BC 931/930, 왕국이 둘로 갈라지다
- `um.scale` — 다윗 왕국, 실재는 인정·규모는 논쟁

### 나레이션 비트

1. 사울의 마지막 전투가 길보아 산에서 끝난다.
2. 다윗은 헤브론에서 7년 6개월, 그 뒤 예루살렘에서 33년을 다스린다.
3. 아들이 왕위를 이어받고, 4년째에 성전 기초를 놓는다. 7년 공사.
4. 9세기 아람의 승전비에 '다윗의 집'이 적힌다 — 성경 밖 첫 증거.
5. 솔로몬이 죽고, 왕국은 남과 북으로 갈라진다. 기원전 931년.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 기브온 | 31.8474 | 35.1833 | 1015 | 사울 시대 수도권 · 기브온 |
| 헤브론 | 31.5251 | 35.1022 | 500 | 다윗 첫 수도의 7년 반 |
| 예루살렘 | 31.7767 | 35.2342 | 500 | 다윗 33년 · 성전 터 |
| 단 | 33.2490 | 35.6520 | 500 | 텔 단 석비 출토지 |
| 므깃도 | 32.5853 | 35.1844 | 500 | 솔로몬 시대 요충지 |
| 게셀 | 31.8592 | 34.9192 | 948 | 바로가 솔로몬에게 준 성 |
| 세겜 | 32.2136 | 35.2819 | 500 | 분열 후 북왕국 중심 |

*좌표: OpenBible.info Bible Geocoding (CC BY 4.0) — confidence 1000=1차 비정, 500 이상 권장*

### 쓰면 안 되는 말 (과장·오류)

- '다윗 제국이 유프라테스까지 지배했다' — 성경 서술의 범위이지 고고학적 확정 영토가 아니다.
- '성전 위치가 정확히 확인됐다' — 성전 산 아래 구체 유구는 확인되지 않았다.
- '솔로몬의 말 4만 마리' 같은 수치를 사실로 제시 — 문학적 과장 가능.

### 미확인 / 논쟁 중

- 10세기 연대의 고저: Finkelstein 대 Mazar.
- 통일왕국의 실제 영토 범위.
- 사울 재위 기간(원문 손상).

---

<a id="five_empires"></a>
## 3. 5대 제국 교체기 — 앗수르에서 로마까지

**시대** BC 722 ~ AD 70 (약 790년)

**훅** 예루살렘을 지나간 다섯 제국, 그중 네 번은 성경 밖 사료로 교차 확인된다

**한 줄 줄거리** 한 도시를 두고 다섯 제국이 교체된다. 핵심 연도 중 네 개(722·701·597·539)는 성경 밖 사료로 이중 확인되고, 586년만 사료 공백에 걸린다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 앗수르가 사마리아를 함락하고 북이스라엘을 사로잡아 간다 — BC 722년 | BC 722년 (혹은 BC 720년 사르곤 2세 재정복설) | `debated` | BIB-S01, BIB-S08 |
| 2 | 산헤립의 BC 701년 원정 — 유다 46개 성을 쳤고 예루살렘은 함락되지 않았다 | BC 701년 | `attested` | BIB-S07, BIB-S01 |
| 3 | 바빌론이 예루살렘을 처음 함락한 것은 BC 597년 3월 15/16일이다 | BC 597년 3월 15/16일 (아달월 2일) | `attested` | BIB-S06, BIB-S01 |
| 4 | 성전이 불탄 것은 느부갓네살 19년 5월 7일 — 계산상 BC 586년 | BC 586년 (혹은 587년) — 성경만 말하는 연도 | `debated` | BIB-S01, BIB-S06, BIB-S31 |
| 5 | 페르시아 키루스가 바빌론을 함락하고 유대인 귀환을 허락했다 — BC 539년 | BC 539년 | `attested` | BIB-S05, BIB-S01, BIB-S29, BIB-S30 |
| 6 | 바빌론 성안은 싸우지 않고 열렸지만, 그 전에 오피스에서 전투가 있었다 | 오피스 전투 → 시파르 14일 무혈 함락 → 바빌론 16일 입성 → 키루스 3일 입성 (BC 539) | `attested` | BIB-S29, BIB-S30 |
| 7 | 알렉산드로스가 섬도시 두로를 7개월 공성 끝에 함락한다 — BC 332년 | BC 332년 1~7월, 약 6~7개월 | `attested` | BIB-S22, BIB-S23 |
| 8 | 로마가 예루살렘 성전을 불살랐다 — AD 70년 | AD 70년 (요세푸스: 루스/아브월 10일) | `attested` | BIB-S14, BIB-S15 |

### 자막 후보 (1줄 고정)

- `fe.assyria722` — BC 722 사마리아 함락 — 북이스라엘 멸망
- `fe.sennacherib701` — BC 701 산헤립 — 46개 성, 예루살렘은 못 뚫었다
- `fe.babylon597` — BC 597년 3월 15일 — 예루살렘 첫 함락
- `fe.babylon586` — BC 586 성전 소각 — 사료가 빈 연도
- `fe.persia539` — BC 539 바빌론 항복 — 키루스의 칙령
- `fe.persia_opis` — 바빌론은 무혈 — 그 전에 오피스 전투
- `fe.macedon332` — BC 332 두로 — 바다 위 1km 제방
- `fe.rome70` — AD 70 성전 소각 — 티투스의 개선문

### 나레이션 비트

1. BC 722. 앗수르가 사마리아를 넘긴다. 북쪽 열 지파가 사라진다.
2. BC 701. 산헤립이 유다 46개 성을 쓸어버리지만, 예루살렘은 남는다.
3. BC 597. 바빌론이 첫 번째로 예루살렘을 열고 왕을 잡아간다.
4. BC 586. 성전이 불탄다. 그러나 이 해를 적은 바빌론 기록은 남아 있지 않다.
5. BC 539. 키루스가 문을 열고 들어온다. 유대인은 고향으로 돌아간다.
6. BC 332. 알렉산드로스가 바다 위로 길을 놓아 두로를 무너뜨린다.
7. AD 70. 로마가 성전을 불사르고, 약탈품은 로마 개선문에 새겨진다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 니네베 | 36.3594 | 43.1528 | 500 | 앗수르 수도 |
| 사마리아 | 32.2761 | 35.1950 | 500 | 북이스라엘 수도 — BC 722 함락 |
| 라기스 | 31.5653 | 34.8492 | 500 | BC 701 산헤립 공성지 |
| 예루살렘 | 31.7767 | 35.2342 | 500 | BC 701·597·586·AD 70 |
| 바빌론 | 32.5433 | 44.4222 | 500 | 바빌론 제국 수도 |
| 수산 | 32.1892 | 48.2578 | 500 | 페르시아 왕성 · 에스더·다니엘 무대 |
| 두로 | 33.2708 | 35.1961 | 500 | BC 332 알렉산드로스 공성 |
| 로마 | 41.8922 | 12.4852 | 500 | AD 70 성전 기물이 개선 행렬로 들어간 곳 |

*좌표: OpenBible.info Bible Geocoding (CC BY 4.0) — confidence 1000=1차 비정, 500 이상 권장*

### 쓰면 안 되는 말 (과장·오류)

- '586년은 바빌론 기록으로 확인된다' — 연대기 결손 구간이다. 확인되는 것은 597년이다.
- '키루스 실린더는 유대인 귀환을 보장한 칙령' — 실린더에 유대인 언급은 없다.
- '알렉산드로스가 예루살렘을 정복했다' — 요세푸스 후대 서술 의존, 고고학적 확인 없음.
- '5대 제국' 색을 실제 국기 색처럼 제시 — 고대에 국기는 없었다.

### 미확인 / 논쟁 중

- 사마리아 함락 주체: 살만에셀 5세(722) 대 사르곤 2세(720) — 두 차례 공성설 포함.
- 예루살렘 파괴 연도 586 대 587.
- 산헤립이 예루살렘을 함락하지 못한 이유 — 성경은 천사를, 앗수르는 침묵으로 남긴다.

---

<a id="jesus_ministry"></a>
## 4. 예수 공생애 — 갈릴리에서 예루살렘까지

**시대** AD 27~30년 (혹은 AD 30~33년)

**훅** 티베리우스 15년에 시작해 유월절에 끝난 3년

**한 줄 줄거리** 로마 황제의 재위 연도로 시작점을 잡고, 총독의 임기로 끝점을 좁힌다. 남는 것은 AD 30년 혹은 33년, 두 개의 금요일.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 세례 요한의 활동은 티베리우스 15년에 시작된다 — 계산하면 AD 27/28년 또는 28/29년 | AD 27/28 ~ 28/29 (로마식 계산: AD 28/29) | `reconstructed` | BIB-S01, BIB-S17 |
| 2 | 세례 당시 예수의 나이는 '삼십 세쯤'으로 기록된다 | 약 30세 (근사치) | `primary_text` | BIB-S01 |
| 3 | 유월절이 세 번 나와 공생애는 2년 반~3년 반으로 계산된다 | 2.5~3.5년 (요한복음의 유월절 3회 기준) | `reconstructed` | BIB-S01, BIB-S17 |
| 4 | 십자가형은 AD 30년 4월 7일 또는 AD 33년 4월 3일 금요일로 좁혀진다 | AD 30.4.7 (다수설) 또는 AD 33.4.3 / 확실 범위 AD 29~34 | `debated` | BIB-S20, BIB-S21, BIB-S17 |
| 5 | 빌라도는 AD 26~36년 유대 총독이었고, 직함은 '장관(prefect)'이었다 | AD 26–36년 · praefectus Iudaeae | `attested` | BIB-S11, BIB-S01 |
| 6 | 로마 사가 타키투스도 '그리스도가 빌라도에 의해 처형됐다'고 적는다 | Annals XV.44 (AD 116년경 저술) | `attested` | BIB-S12, BIB-S13 |
| 7 | 나사렛을 떠나 가버나움을 활동 거점으로 삼는다 | 가버나움 (갈릴리 호수 북서쪽) | `primary_text` | BIB-S01 |
| 8 | 마지막 행로는 여리고를 지나 베다니·감람산을 거쳐 예루살렘으로 올라간다 | 여리고 → 베다니/벧바게 → 감람산 → 예루살렘 | `primary_text` | BIB-S01 |

### 자막 후보 (1줄 고정)

- `jm.tiberius` — 티베리우스 15년 — AD 27/28 혹은 28/29
- `jm.age30` — 세례 때 '삼십 세쯤'
- `jm.length` — 유월절 세 번 — 2년 반에서 3년 반
- `jm.crucifixion` — 십자가형 — AD 30년 혹은 33년 금요일
- `jm.pilate` — 가이사랴 빌라도 비문 — 직함은 '장관'
- `jm.tacitus` — 타키투스도 적었다 — 빌라도가 처형
- `jm.galilee` — 나사렛에서 가버나움으로 — 갈릴리 거점
- `jm.route` — 여리고→베다니→감람산→예루살렘

### 나레이션 비트

1. 티베리우스 15년. 요한이 광야에서 나타나고, 예수가 세례를 받는다. 서기 28년 무렵.
2. 나사렛을 떠나 가버나움으로. 갈릴리 호수를 중심으로 2년 넘게 활동한다.
3. 유월절이 세 번 지나간다. 봄이 되고, 또 봄이 온다.
4. 여리고를 지나 베다니로, 감람산을 넘어 예루살렘으로 올라간다.
5. 빌라도 장관 재임 중. 유월절 금요일. 서기 30년 혹은 33년.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 나사렛 | 32.7021 | 35.2977 | 500 | 성장지 |
| 가버나움 | 32.8811 | 35.5750 | 860 | 공생애 거점 (신뢰도 860) |
| 막달라 | 32.8271 | 35.5136 | 500 | 갈릴리 호서안 |
| 벳새다 | 32.9104 | 35.6310 | 330 | 오병이어 무대 |
| 디베랴 | 32.7736 | 35.5442 | 500 | 갈릴리 호숫가 도시 |
| 여리고 | 31.8717 | 35.4446 | 500 | 마지막 행로 |
| 베다니 | 31.7717 | 35.2559 | 753 | 감람산 동쪽 |
| 예루살렘 | 31.7767 | 35.2342 | 500 | 수난·십자가형 |
| 가이사랴 | 32.5000 | 34.8917 | 500 | 빌라도 비문 출토지 |

*좌표: OpenBible.info Bible Geocoding (CC BY 4.0) — confidence 1000=1차 비정, 500 이상 권장*

### 쓰면 안 되는 말 (과장·오류)

- '예수는 서기 1년에 태어났다' — 디오니시우스 계산 오류, 실제는 BC 6~4년.
- '십자가형이 AD 30년 4월 7일로 확정됐다' — 다수설이나 확정 아님.
- '공생애 3년'을 정확한 햇수로 표기 — 2년 반~3년 반 범위.
- 갈릴리 활동지를 현재 행정구역 명칭으로만 부르기 — 고대 지명을 함께 표기.

### 미확인 / 논쟁 중

- 티베리우스 15년의 계산법(로마식 vs 시리아식).
- 십자가형 연도 AD 30 대 33.
- 공생애 기간과 유월절 횟수 해석.

---

<a id="paul_journeys"></a>
## 5. 바울의 전도여행 — 안디옥에서 로마까지

**시대** AD 34 ~ AD 62년

**훅** 세 번의 여행, 하나의 비문, 그리고 배 위에서 끝나는 마지막 여정

**한 줄 줄거리** 바울 연대는 '갈리오 비문' 하나로 고정된다. 그 기준점에서 앞뒤로 여행 날짜를 채우면 안디옥에서 로마까지 25년이 나온다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 바울의 회심은 AD 34~35년으로 잡힌다 | AD 34/35년 (범위 33~36) | `consensus` | BIB-S17, BIB-S01 |
| 2 | 1차 전도여행은 구브로·소아시아 남부를 돌고 안디옥으로 돌아온다 — AD 47~48년 | AD 47–48년 · 사도행전 13~14장 | `consensus` | BIB-S01, BIB-S17 |
| 3 | 2차 전도여행은 마게도냐를 거쳐 고린도에 1년 6개월 머문다 — AD 49~52년 | AD 49–52년 · 고린도 체류 18개월 | `consensus` | BIB-S01, BIB-S17 |
| 4 | 갈리오 비문이 고린도 체류를 AD 51/52년으로 고정시킨다 | AD 51/52년 · 델포이 비문 | `attested` | BIB-S09, BIB-S10 |
| 5 | 3차 전도여행은 에베소에 2년 넘게 머물고 예루살렘으로 돌아간다 — AD 52/53~57년 | AD 52/53–55/56년 · 에베소 2년 3개월~3년 · 예루살렘 귀환 AD 57 | `consensus` | BIB-S01, BIB-S17 |
| 6 | 예루살렘에서 체포돼 가이사랴에 2년 갇힌다 — AD 57/58~59/60년 | 체포 AD 57/58년 · 가이사랴 2년 · 베스도 부임 AD 59/60년 | `consensus` | BIB-S01, BIB-S17 |
| 7 | 로마 압송길은 배가 부서져 멜리데에 떨어진 뒤 로마에 도착한다 — AD 60년경 | 출항 AD 59/60년 · 로마 도착 AD 60/61년 · 사도행전 27~28장 | `consensus` | BIB-S01, BIB-S17 |

### 자막 후보 (1줄 고정)

- `pj.conversion` — 바울 회심 — AD 34/35년 무렵
- `pj.first` — 1차 여행 AD 47~48 — 구브로·남부 갈라디아
- `pj.second` — 2차 여행 AD 49~52 — 고린도 18개월
- `pj.gallio` — 갈리오 비문 — 고린도 체류의 연대 나침반
- `pj.third` — 3차 여행 — 에베소 2년, 예루살렘 귀환 AD 57
- `pj.arrest` — 체포 AD 57/58 — 가이사랴 2년
- `pj.rome` — 로마 압송 — 배서고 멜리데, AD 60년

### 나레이션 비트

1. 다메섹 길. 박해자가 뒤집힌다. 서기 34년 무렵.
2. 안디옥에서 배를 타고 구브로로. 첫 여행이 시작된다.
3. 두 번째 여행. 에게해를 건너 빌립보·데살로니가·아테네, 그리고 고린도 18개월.
4. 고린도에서 갈리오 총독 앞에 선다. 서기 51년.
5. 에베소에서 2년. 은사 장사꾼들이 일어나고, 편지들이 쓰인다.
6. 예루살렘에서 붙잡혀 가이사랴에 2년, 그 뒤 로마로.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 안디옥(시리아) | 36.2267 | 36.1717 | 500 | 파견 교회 |
| 살라미 | 35.1849 | 33.9019 | 500 | 1차 · 구브로 |
| 바보 | 34.7557 | 32.4042 | 500 | 1차 · 서기오 바울 |
| 버가 | 36.9603 | 30.8537 | 500 | 1차 · 밤빌리아 |
| 안디옥(비시디아) | 38.3061 | 31.1892 | 500 | 1차 · 비시디아 |
| 루스드라 | 37.6017 | 32.3384 | 500 | 1차 · 디모데의 고향 |
| 드로아 | 39.7519 | 26.1586 | 500 | 2차 · 마게도냐 환상 |
| 빌립보 | 41.0121 | 24.2846 | 500 | 2차 · 첫 유럽 교회 |
| 데살로니가 | 40.6378 | 22.9458 | 500 | 2차 · 데살로니가전서 |
| 아테네 | 37.9719 | 23.7267 | 500 | 2차 · 아레오바고 |
| 고린도 | 37.9058 | 22.8787 | 500 | 2차 · 18개월, 갈리오 재판 |
| 에베소 | 37.9391 | 27.3407 | 500 | 3차 · 2년 이상 |
| 밀레도 | 37.5311 | 27.2756 | 500 | 3차 · 에베소 장로와 작별 |
| 가이사랴 | 32.5000 | 34.8917 | 500 | 체포 후 2년 구금 |
| 멜리데섬 | 35.9335 | 14.4117 | 500 | 난파 |
| 보디올 | 40.8261 | 14.1206 | 500 | 이탈리아 상륙 |
| 아비오 광장 | 41.4664 | 12.9975 | 500 | 로마 근교 |
| 로마 | 41.8922 | 12.4852 | 500 | 최종 도착 |

*좌표: OpenBible.info Bible Geocoding (CC BY 4.0) — confidence 1000=1차 비정, 500 이상 권장*

### 쓰면 안 되는 말 (과장·오류)

- '바울이 로마에서 순교한 것이 확인된다' — 사도행전은 로마 도착에서 끝난다.
- '1차 여행이 AD 46년' — 문헌에 따라 1년씩 다르다. 47~48로 통일할 것.
- '갈리오 비문이 바울을 증명한다' — 총독과 연대만 증명한다.

### 미확인 / 논쟁 중

- 회심 연도 정확치(AD 31~36).
- 갈리오 임기 51/52 대 52/53.
- 로마 체류 후 순교 여부·연도.

---

<a id="revelation_churches"></a>
## 6. 요한계시록 7교회 — 아시아의 일곱 도시

**시대** AD 69년 또는 AD 95년 — 논쟁

**훅** 밧모섬에서 출발해, 소아시아 일곱 도시로 편지가 간다

**한 줄 줄거리** 지도 위 일곱 점은 서로 다른 운명을 받는다. 그리고 그 편지가 언제 쓰였는지는 아직 정해지지 않았다.

### 검증 팩트

| # | 팩트 | 값 / 연대 | 상태 | 출처 |
|---|---|---|---|---|
| 1 | 일곱 교회는 에베소·서머나·버가모·두아디라·사데·빌라델비아·라오디게아다 | 7개 도시 (모두 소아시아 서부, 현 터키) | `primary_text` | BIB-S01 |
| 2 | 요한은 밧모섬에서 환상을 본다 | 밧모섬 (에게해, 현 그리스) | `primary_text` | BIB-S01 |
| 3 | 일곱 편지는 각 도시의 처지를 정확히 지적한다 — 칭찬과 책망이 갈린다 | 에베소: 첫 사랑 상실 / 서머나: 박해·충성 / 버가모: 사탄의 권좌 / 두아디라: 이세벨 / 사데: 살았다 하나 죽었음 / 빌라델비아: 열린 문 / 라오디게아: 미지근함 | `primary_text` | BIB-S01 |
| 4 | 작성 연대는 AD 95년설과 AD 69년설로 갈린다 | 도미티아누스 말년 AD 95년경(전승) 대 네로 사후 AD 69년경(초기설) | `debated` | BIB-S24, BIB-S32 |

### 자막 후보 (1줄 고정)

- `rv.seven` — 일곱 도시 — 에베소에서 라오디게아까지
- `rv.patmos` — 밧모섬 — 유배지에서 본 환상
- `rv.letters` — 일곱 편지 — 칭찬과 책망이 갈린다
- `rv.date` — 계시록 연대 — AD 95년설 혹은 69년설

### 나레이션 비트

1. 에게해의 작은 섬 밧모. 요한이 유배지에서 글을 쓴다.
2. 편지는 에게해 연안에서 시작된다. 에베소, 서머나, 버가모.
3. 내륙으로 꺾아 두아디라, 사데, 빌라델비아, 라오디게아.
4. 일곱 도시 중 두 곳만 책망이 없다. 나머지는 각자의 병을 지적받는다.
5. 그리고 이 편지가 언제 쓰였는지는, 아직 정해지지 않았다.

### 지도 좌표

| 지명 | 위도 | 경도 | 신뢰도 | 비고 |
|---|---|---|---|---|
| 밧모섬 | 37.3250 | 26.5417 | 500 | 환상의 장소 |
| 에베소 | 37.9391 | 27.3407 | 500 | 1번째 편지 |
| 서머나 | 38.4189 | 27.1378 | 500 | 2번째 편지 · 현 이즈미르 |
| 버가모 | 39.1322 | 27.1842 | 500 | 3번째 편지 · '사탄의 권좌' |
| 두아디라 | 38.9202 | 27.8365 | 500 | 4번째 편지 · 현 아키사르 |
| 사데 | 38.4883 | 28.0403 | 500 | 5번째 편지 |
| 빌라델비아 | 38.3500 | 28.5167 | 500 | 6번째 편지 · 현 알라셰히르 |
| 라오디게아 | 37.8358 | 29.1075 | 500 | 7번째 편지 · 현 데니즐리 인근 |

*좌표: OpenBible.info Bible Geocoding (CC BY 4.0) — confidence 1000=1차 비정, 500 이상 권장*

### 쓰면 안 되는 말 (과장·오류)

- '일곱 교회가 현재도 그대로 있다' — 모두 유적 또는 현대 도시다.
- '계시록 연대가 AD 95년으로 확정' — 논쟁 중.
- '라오디게아는 그대 검소한 도시' 같은 부가 설명 — 사료 없이 붙이지 말 것.

### 미확인 / 논쟁 중

- 작성 연대 AD 69년 대 95년.
- '일곱'의 상징성.
- 저자를 사도 요한으로 볼지 다른 요한으로 볼지.

---

## 출처 목록

| ID | 발행처 | 제목 | 발행일 | 접속일 | URL |
|---|---|---|---|---|---|
| BIB-S01 | bible-api.com | Bible text lookup API (KJV) — 구절별 조회 | n/a | 2026-11-23 | <https://bible-api.com/> |
| BIB-S02 | Wikipedia | Merneptah Stele | 2026-10-02 | 2026-11-23 | <https://en.wikipedia.org/wiki/Merneptah_Stele> |
| BIB-S03 | Biblical Archaeology Society (BAS Library) | The Merneptah Stela: Israel Enters History | 1997-07-01 | 2026-11-23 | <https://library.biblicalarchaeology.org/sidebar/the-merneptah-stela-israel-enters-history/> |
| BIB-S04 | The Jewish Museum (Israel Museum 소장품 대여 전시) | Tel Dan Stele | 2024-12-05 | 2026-11-23 | <https://thejewishmuseum.org/exhibitions/tel-dan-stele/> |
| BIB-S05 | The British Museum | The Cyrus Cylinder (museum number 90920) | 제작 BC 539년 이후 | 2026-11-23 | <https://www.britishmuseum.org/collection/object/W_1880-0617-1941> |
| BIB-S06 | The British Museum | Babylonian Chronicle BM 21946 (Nebuchadnezzar Chronicle) | BC 550~400년 제작 | 2026-11-23 | <https://www.britishmuseum.org/collection/object/W_1896-0409-51> |
| BIB-S07 | The British Museum | The Taylor Prism (Sennacherib Prism, museum number 91032) | BC 691년 제작 | 2026-11-23 | <https://www.britishmuseum.org/collection/object/W_1855-1003-1> |
| BIB-S08 | Ludwig-Maximilians-Universität München (BZAW 511) | Contextualizing the Last Days of the Kingdom of Israel — What Can Assyrian Official Inscriptions Tell Us? | 2018 | 2026-11-23 | <https://epub.ub.uni-muenchen.de/59091/1/Novotny_BZAW%20511%20%282018%29.pdf> |
| BIB-S09 | Bible Odyssey (Society of Biblical Literature) | Erastus, Gallio, and Paul | 2017-07-27 | 2026-11-23 | <https://www.bibleodyssey.org/articles/erastus-gallio-and-paul/> |
| BIB-S10 | Metzger Collection | Gallio Inscription, Corinth (MC 0463) | n/a | 2026-11-23 | <https://metzgercollection.pastperfectonline.com/webobject/5A78D1CB-4E6C-47DD-B008-499150464563> |
| BIB-S11 | The Israel Museum, Jerusalem | Latin dedicatory inscription mentioning Pontius Pilate, the procurator of Judea | 26–36 CE | 2026-11-23 | <https://www.imj.org.il/en/node/6580989> |
| BIB-S12 | Perseus Digital Library (Tufts University) | Tacitus, Annals XV.44 (Church & Brodribb trans.) | AD 116경 원전 | 2026-11-23 | <http://www.perseus.tufts.edu/cgi-bin/ptext?lookup=Tac.+Ann.+15.44> |
| BIB-S13 | Dickinson College Commentaries | Tacitus, Annals 15.44 — commentary | n/a | 2026-11-23 | <https://dcc.dickinson.edu/tacitus-annals/15-44> |
| BIB-S14 | Center for Online Judaic Studies (Josephus trans.) | Josephus, War VI, 149-266: The Final Roman Victory | AD 75경 원전 | 2026-11-23 | <https://cojs.org/josephus-_war_vi-_149-266-_the_final_roman_victory/> |
| BIB-S15 | History Today | Jerusalem Burning, AD 70 | 2022-02-17 | 2026-11-23 | <https://www.historytoday.com/archive/feature/jerusalem-burning-ad-70> |
| BIB-S16 | BiblicalTraining Library | Chronology of the Old Testament | n/a | 2026-11-23 | <https://www.biblicaltraining.org/library/chronology-of-the-old-testament> |
| BIB-S17 | BiblicalTraining Library | Chronology of the New Testament | n/a | 2026-11-23 | <https://www.biblicaltraining.org/library/chronology-of-the-new-testament> |
| BIB-S18 | Tel Aviv University | Exodus: History and myth, then and now | 2017-04-04 | 2026-11-23 | <https://english.tau.ac.il/news/exodus_history_and_myth> |
| BIB-S19 | biblical-archaeology.org | Was there an exodus from Egypt? | 2022-08-30 | 2026-11-23 | <https://biblical-archaeology.org/en/locations/was-there-an-exodus-from-egypt/> |
| BIB-S20 | New Testament Studies (Cambridge University Press) | Helen K. Bond, Dating the Death of Jesus: Memory and the Religious Imagination | 2013-09-03 | 2026-11-23 | <https://www.cambridge.org/core/journals/new-testament-studies/article/dating-the-death-of-jesus-memory-and-the-religious-imagination/0458FC0CA55BEF810BCC411AC2765860> |
| BIB-S21 | BYU Studies | Dating the Death of Jesus Christ | n/a | 2026-11-23 | <https://byustudies.byu.edu/article/dating-the-death-of-jesus-christ> |
| BIB-S22 | Wikipedia | Siege of Tyre (332 BC) | 2026-08-22 | 2026-11-23 | <https://en.wikipedia.org/wiki/Siege_of_Tyre_(332_BC)> |
| BIB-S23 | Wikisource (Arrian, Anabasis of Alexander II.XVIII) | Siege of Tyre — Construction of a Mole from the Mainland to the Island | 2세기 원전 | 2026-11-23 | <https://en.wikisource.org/wiki/The_Anabasis_of_Alexander/Book_II/Chapter_XVIII> |
| BIB-S24 | bible.org | Chapter 3: Dating the Apocalypse | n/a | 2026-11-23 | <https://bible.org/book/export/html/53> |
| BIB-S25 | Wikipedia | Kings of Israel and Judah | 2026-11-03 | 2026-11-23 | <https://en.wikipedia.org/wiki/Kings_of_Israel_and_Judah> |
| BIB-S26 | Biblical Archaeology Society (BAS Library) | Kenneth A. Kitchen, How We Know When Solomon Ruled | 2001-09-01 | 2026-11-23 | <https://library.biblicalarchaeology.org/article/how-we-know-when-solomon-ruled/> |
| BIB-S27 | Wikipedia | Kingdom of Israel (united monarchy) | 2026-11-14 | 2026-11-23 | <https://en.wikipedia.org/wiki/Kingdom_of_Israel_(united_monarchy)> |
| BIB-S28 | OpenBible.info (CC BY 4.0) | Bible Geocoding Data — repo 사본 geo_bank/bible/places.json | 2026-11-23 내려받음 | 2026-11-23 | <https://www.openbible.info/geo/> |
| BIB-S29 | The British Museum | Nabonidus Chronicle (museum number 35382) | 제작 BC 3~2세기 추정 | 2026-11-23 | <https://www.britishmuseum.org/collection/object/W_Sp-II-964> |
| BIB-S30 | Livius.org (A.K. Grayson, ABC 7 번역) | ABC 7 (Nabonidus Chronicle) | n/a | 2026-11-23 | <https://www.livius.org/sources/content/mesopotamian-chronicles-content/abc-7-nabonidus-chronicle/> |
| BIB-S31 | Center for Online Judaic Studies | The Babylonian Chronicle (Chronicle 5): Nebuchadnezzar Besieges Jerusalem, 597 BCE | n/a | 2026-11-23 | <https://cojs.org/the_babylonian_chronicle_-chronicle_5-_nebuchadnezzar_besieges_jerusalem-_597_bce/> |
| BIB-S32 | Neotestamentica 39.1 (Mark Wilson) | The Early Christians in Ephesus and the Date of Revelation, Again | 2005 | 2026-11-23 | <https://www.sevenchurches.org/wp-content/uploads/2020/03/Early-Christians-Ephesus-Date-of-Revelation-Wilson.pdf> |

*모든 수치는 위 출처를 실제로 열람해 확인한 값만 실었다. 값이 출처마다 다르면 범위로 적고 어느 출처가 어떤 값을 주는지 팩트별 `caution_ko`에 남겼다.*
