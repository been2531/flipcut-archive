# 시대별 검증 팩트 뱅크 (`work/timelapse/fact_bank/`)

3개 재생목록(성경 / 과거 전쟁 / 현재 지정학)의 쇼츠 스크립트·자막·연대 표기에 바로 쓰는 **출처 검증 팩트 데이터베이스**.
모든 수치는 실제로 열람한 출처에만 근거하며, 값이 갈리면 범위로 적고, 확인되지 않은 것은 "확인되지 않음"으로 남겼다.

- 스키마: `pickle-factbank/1.0`
- 구축일: 2026-11-23
- 규모: 에피소드 15개 · 팩트 101개 · 출처 83건

| 파일 | 내용 | 에피소드 | 팩트 |
|---|---|---|---|
| `biblical_facts.json` / `.md` | 성경 — 출애굽, 통일왕국, 5대 제국, 예수 공생애, 바울 여행, 7교회 | 6 | 42 |
| `historical_wars_facts.json` / `.md` | 과거 전쟁 — 포에니, 나폴레옹, 1차대전, 2차대전, 한국전쟁 | 5 | 31 |
| `modern_geo_facts.json` / `.md` | 현재 지정학 — 수에즈·홍해, 호르무즈, 대만해협, 우크라이나 | 4 | 28 |
| `sources_index.json` | 전체 출처 색인(자동 생성) | — | 83 |
| `build.py` | 검증 + `.md` 렌더러 | — | — |
| `query.py` | 파이프라인용 조회 CLI | — | — |

**JSON이 원본이다.** `.md`는 `build.py`가 JSON에서 생성한다. 내용을 고칠 때는 JSON만 고치고 `python3 build.py`를 다시 돌린다.

### 검증 분포 (팩트 101개)

| 상태 | 팩트 수 | 비중 |
|---|---|---|
| `attested` — 1차 사료·공식 통계 | 55 | 54% |
| `consensus` — 다수 견해 | 20 | 20% |
| `debated` — 견해 대립 | 13 | 13% |
| `primary_text` — 원전 텍스트 | 9 | 9% |
| `reconstructed` — 계산·복원 | 4 | 4% |

즉 **4분의 3이 1차 사료나 공식 통계로 직접 확인된 값**이고, 나머지는 논쟁·계산값이다. 영상에서 단정해도 되는 것과 범위로 말해야 하는 것이 이 표로 갈린다.

---

## 1. 왜 만들었나

성경·전쟁·지정학 다큐는 연도나 수치가 하나만 어긋나도 댓글에서 바로 지적당한다. 이 뱅크는 세 가지를 고정한다.

1. **값** — 연대·병력·물동량 같은 숫자
2. **출처** — 그 숫자가 어디서 나왔는지 (발행처·URL·발행일·접속일)
3. **한계** — 어디까지가 확인이고 어디부터가 논쟁인지 (`caution_ko`, `open_questions_ko`)

영상에 쓸 때는 `subtitle_ko`(1줄 자막)와 `beats_ko`(나레이션 비트)를 그대로 쓰고, `avoid_ko`를 체크리스트로 쓴다.

---

## 2. 스키마

### 최상위

```json
{
  "schema": "pickle-factbank/1.0",
  "bank": "biblical | historical | modern",
  "title_ko": "…",
  "playlist": {"label_ko": "…", "channel_hint": "…"},
  "built": "2026-11-23",
  "editor_note_ko": "이 뱅크의 편집 원칙",
  "status_vocab": {"attested": "…", "consensus": "…", "debated": "…", "reconstructed": "…", "primary_text": "…"},
  "sources": {"BIB-S01": { … }},
  "episodes": [ … ]
}
```

### 에피소드

| 필드 | 필수 | 의미 |
|---|---|---|
| `id` | ✔ | 문서 내 고유 ID (`exodus`, `suez_red_sea`). 앵커·참조 키 |
| `order` | ✔ | 재생목록 안의 순서 |
| `title_ko` | ✔ | 제목 |
| `period_ko` | ✔ | 사람이 읽는 시대 표기 |
| `period.start` / `period.end` | ✔ | 정렬용 정수. **BC는 음수**(BC 722 → `-722`), 연도 0 없음 |
| `hook_ko` | ✔ | 첫 1초 훅 문장 |
| `logline_ko` |  | 한 줄 줄거리 |
| `turning_point_ko` |  | 전략적 전환점 (전쟁 뱅크) |
| `facts` | ✔ | 팩트 배열 |
| `geo` |  | 지도 좌표 배열 |
| `beats_ko` |  | 나레이션 비트(순서대로) |
| `guide_ko` |  | 서술 가이드(편향 회피) |
| `avoid_ko` |  | **쓰면 안 되는 말** — 과장·오류 |
| `open_questions_ko` |  | 미확인·논쟁 |

### 팩트

| 필드 | 필수 | 의미 |
|---|---|---|
| `id` | ✔ | 전역 고유 ID (`ex.430`, `sr.suez_2024`) |
| `claim_ko` | ✔ | 주장 문장 (팩트 자체) |
| `value_ko` |  | 수치·연대 요약 |
| `sort_year` |  | 정렬용 연도(BC 음수) |
| `status` | ✔ | 아래 상태 코드 |
| `scripture` |  | 성경 구절 (`"Exod 12:40-41"` 형식) |
| `evidence` |  | 근거 목록 `{kind, ref, note_ko}` |
| `sources` | ✔ | `sources` 키 배열 — 최소 1개 |
| `subtitle_ko` | ✔ | **자막 1줄 (60자 이내)** |
| `narration_ko` |  | 나레이션 1문장 |
| `caution_ko` |  | 주의. `debated`/`reconstructed`는 필수 권장 |

### 출처

| 필드 | 필수 | 의미 |
|---|---|---|
| `sources.<ID>` | ✔ | `BIB-S01`, `HIS-S07`, `MOD-S14` 형식 |
| `publisher` | ✔ | 발행 기관 |
| `title` | ✔ | 문서 제목 |
| `url` | ✔ | `http(s)` URL |
| `date` |  | 발행/개정일 |
| `accessed` | ✔ | 접속일 (이 뱅크는 `2026-11-23`) |
| `kind` |  | `official_statistics`, `museum`, `primary_text`, `peer_reviewed`, `think_tank`, `reference` 등 |
| `note_ko` |  | 이 출처에서 무엇을 가져왔는지 |

### 지도 좌표

두 방식 중 하나.

```json
{"place_key": "jerusalem", "note_ko": "성전 터"}
```

```json
{"name_ko": "워털루", "lat": 50.6781, "lon": 4.4122,
 "coord_source": "Wikipedia infobox (50°40′41″N 4°24′44″E)", "note_ko": "현 벨기에"}
```

- `place_key`는 이 저장소의 OpenBible 지명집(`work/timelapse/geo_bank/bible/places.json`, CC BY 4.0) 키다. `build.py`가 좌표와 신뢰도를 자동으로 붙인다.
- 성경 밖 지명은 `lat`·`lon` + `coord_source`를 직접 적는다. `coord_source`가 없으면 검증 실패.

### 상태 코드

| 코드 | 뜻 | 쓰는 곳 |
|---|---|---|
| `attested` | 1차 사료·공식 통계로 직접 확인 | 메르넵타 석비, SCA 통계, IWM |
| `consensus` | 학계·기관 다수 견해 | 분열 931/930 BC, D-Day 병력 |
| `debated` | 견해 대립 — 범위 제시 | 출애굽 연대, 칸나이 사상자 |
| `reconstructed` | 계산·복원값 (근거 있음) | 성전 착공 967 BC, 티베리우스 15년 |
| `primary_text` | 원전 텍스트 자체가 근거 | 성경 구절 |

---

## 3. 출처 규칙 (이 뱅크를 고칠 때 지킬 것)

1. **조회한 것만 적는다.** `web_search` 요약만 보고 출처 URL을 달지 않는다. 페이지를 열어 수치를 확인한 뒤 적는다.
2. **값이 갈리면 범위로.** 하나를 고르고 싶으면 `caution_ko`에 "어느 출처가 어떤 값"을 남긴다.
3. **개정 이력을 숨기지 않는다.** 예: EIA는 2023년 호르무즈 값을 20.9 → 21.8 Mb/d로 개정했다(`hz.revision`). 영상에 쓸 땐 판본을 밝힌다.
4. **사상자와 사망자를 구분한다.** "70만 사상"을 "70만 사망"으로 쓰지 않는다.
5. **당사자 발표는 당사자 발표라고 적는다.** 우크라이나 총참모부 사상자, 나폴레옹 선전 포고 수치 등.
6. **없는 증거를 만들어내지 않는다.** "직접 증거 없음"도 하나의 팩트다(`ex.no_evidence`).
7. **관측 기준일을 붙인다.** 지정학 수치는 `value_ko`에 `1H25`, `2025-10`처럼 기간을 명시.
8. **라이선스 확인.** OpenBible(CC BY 4.0)는 출처 표기 필수. Wikipedia 인용은 사실만 취하고 문장을 복제하지 않는다.
9. **원문 확인 수준을 숨기지 않는다.** 출처 15곳은 페이지 원문을 직접 열어 수치를 재확인했고, 나머지는 검색 결과가 인용한 원문 문장으로 확인했다. 모든 URL은 `sources_index.json`에서 바로 열 수 있으니, 방송 전에 의심 가는 항목은 원문을 다시 열어라.

### 수집에 쓴 1차 출처 계열

- **성경**: bible-api(KJV) 구절 대조, 대영박물관 소장품(키루스 원통·바빌론 연대기·나보니두스 연대기·테일러 프리즘), 이스라엘 박물관(빌라도 비문), 요세푸스·타키투스·아리안 원전 번역, BAS·LMU·Neotestamentica 학술 PDF
- **전쟁**: IWM, Australian War Memorial, Mémorial de Verdun, National Army Museum(UK), National WWII Museum, US Army CMH, NHHC(US Navy), US NPS
- **지정학**: EIA, IEA, UNCTAD, IMF PortWatch, Suez Canal Authority, SCA 연보, TrendForce, TSMC Annual Report, SIA/BCG, ISW, USPA, CSIS, Kyiv Dialogue

---

## 4. 사용법

### 조회 (파이프라인)

```bash
cd work/timelapse/fact_bank
python3 query.py --list                       # 에피소드 목록
python3 query.py --episode exodus             # 한 에피소드 전체
python3 query.py --status debated             # 논쟁 중인 팩트만
python3 query.py --tag subtitle --episode five_empires   # 자막 후보만
python3 query.py --json --episode hormuz      # 렌더러에 넘길 JSON
```

```python
import json, pathlib
bank = json.loads(pathlib.Path("work/timelapse/fact_bank/modern_geo_facts.json").read_text())
ep = next(e for e in bank["episodes"] if e["id"] == "hormuz")
for f in ep["facts"]:
    print(f["subtitle_ko"])          # 자막
    print(f["value_ko"], f["sources"])  # 수치 + 출처 ID
```

### 검증·재생성

```bash
python3 build.py --check   # 스키마 검증만
python3 build.py           # 검증 + .md 재생성 + sources_index.json
```

검증기가 잡는 것: 필수 키 누락, 중복 ID, 잘못된 상태 코드, 미정의 출처 참조, 사용되지 않은 출처, 자막 60자 초과, 좌표 범위, `place_key` 미존재, `period.start > end`, `debated` 팩트의 `caution_ko` 누락.

---

## 5. 에피소드 인덱스와 핵심 수치

### 성경 (`biblical_facts`)

| # | 에피소드 | 핵심 수치 |
|---|---|---|
| 1 | 출애굽 | 체류 430년 / 성전 480년 → BC 1446(조기) / 메르넵타 석비 BC 1208 / 직접 증거 없음 |
| 2 | 통일왕국 | 다윗 1010–970 / 솔로몬 970–931 / 성전 착공 967·완공 960 / 텔 단 석비 BC 9세기 / 분열 931/930 |
| 3 | 5대 제국 | 앗수르 722 / 산헤립 701 / 바빌론 597(사료 확인)·586(사료 공백) / 페르시아 539(오피스 전투 후 무혈 입성) / 마케도니아 332 / 로마 70 |
| 4 | 예수 공생애 | 티베리우스 15년 AD 27/28~28/29 / 공생애 2.5~3.5년 / 십자가형 AD 30 또는 33 / 빌라도 26–36 |
| 5 | 바울 여행 | 회심 34/35 / 1차 47–48 / 2차 49–52 / 갈리오 51/52 / 3차 52/53–57 / 로마 60경 |
| 6 | 7교회 | 에베소·서머나·버가모·두아디라·사데·빌라델비아·라오디게아 / 작성 AD 69 또는 95 |

### 전쟁 (`historical_wars_facts`)

| # | 에피소드 | 핵심 수치 |
|---|---|---|
| 1 | 포에니 | 264–241 / 218–201 / 149–146 BC / 알프스 24일 / 칸나이 로마 8만 vs 5만 / 사상 4.8만~7만 |
| 2 | 나폴레옹 | 아우스테를리츠 1805.12.2 (6.5–7.5만 vs 7.3–8.9만) / 워털루 1815.6.18 (7.2만 vs 11.8만, 양측 5만 손실) |
| 3 | 1차대전 | 베르됭 1916.2.21–12.18, 70만 사상 / 솜 141일, 첫날 57,470 사상 / 갈리폴리 1915.4.25–1916.1.9, 11.5만 vs 18.6만 |
| 4 | 2차대전 | 스탈린그라드 1942.8.23–1943.2.2, 독일 50만·포로 9.1만 / D-Day 15.6만 / 미드웨이 항모 4척 |
| 5 | 한국전쟁 | 1950.6.25–1953.7.27 / 낙동강 160×80km / 인천 7.5만·260척 / 미군 전사 36,574 |

### 지정학 (`modern_geo_facts`)

| # | 에피소드 | 핵심 수치 (관측 기준일) |
|---|---|---|
| 1 | 수에즈·홍해 | 2023년 26,434척 → 2024년 13,213척(−50%) / 컨테이너 −70.1% / 원유 8.8→4.9 Mb/d(1H25) / LNG 0 |
| 2 | 호르무즈 | 최협 39km·항로 11km / 원유 20.9 Mb/d(1H25) / LNG 11.4 Bcf/d |
| 3 | 대만해협 | 최협 126–130km / 중간선 1955 / 10nm 이하 92%(2019) / TSMC 70.2%(2Q25), 7nm 이하 매출 74%(2025) |
| 4 | 우크라이나 | 활성 전선 1,200km / 점유 19–20% / 2025년 4,831km²(0.8%) / 회랑 2억 톤 / 10월 드론 5,312대 |

---

## 6. 이 뱅크에 없는 것 / 다음 단계

- **없음**: MP4·TTS·자막 렌더, GitHub 푸시 (지시대로 하지 않았다), 민간인 피해 통계(UN OHCHR 별도 집계 필요), 대체 송유관 용량.
- **다음 단계 후보**
  1. 에피소드별로 `beats_ko`를 15줄 JSON(공용 렌더러 입력)으로 변환
  2. `open_questions_ko`를 별도 리서치 큐로 분리
  3. 지정학 뱅크는 분기별 갱신(관측 기준일이 지나면 `stale` 표시) — `build.py`에 신선도 검사 추가
  4. 성경 뱅크는 지명 좌표를 OpenBible confidence 500 미만은 지도에 점선 처리하는 규칙을 렌더러에 내장
