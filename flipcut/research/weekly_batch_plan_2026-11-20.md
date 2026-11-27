---
title: 두 채널 일주일치(7+7편) 주제·1차팩트·대본·장면 설계 — 2026-11-20
kind: batch-plan
---

# 두 채널 일주일치 제작 설계서 (7 + 7편)

작성 2026-11-20 · 대상 `@globeflipx`(고정 카메라 영토 타임랩스) · `@HiddenSystemsX`(순수 장면 펜 드로잉)
상태: **주제·1차팩트·대본·컷 설계 확정.** MP4 렌더와 GitHub 푸시는 없다(브리프 지시).

## 0. 이 문서를 읽는 법

- **표기 규칙**
  - `[측정]` — 이 작업에서 데이터로 직접 계산한 값(스크립트·출력 경로 있음)
  - `[공표]` — 기관·1차 문서 출처가 있는 값(URL/문헌명 기재)
  - `[미검증]` — 아직 확인 못 한 값. 영상에 쓰기 전에 확인해야 함
- **데이터 검증 산출물** (모두 실제 실행 결과)
  - `work/timelapse/verify_week/verify3.py` — 7편 후보를 카메라 1대·컷별 폴리곤으로 그려 면적·정점 수를 계산
  - `work/timelapse/verify_week/make_sheet.py` → `downloads/globeflipx_week_sheet_2026-11-20.png` (7편×6컷 실측 시트)
  - `work/timelapse/verify_week/out/report3.json` — 컷별 `per_name` / `db_km2` / `vertices` 원본 수치
- **숫자 대조 방식**: CShapes 2.0은 레코드마다 `area` 필드(km²)를 갖고 있다. 내가 그린 폴리곤의 구면 면적과 이 필드를 대조해 **0.5% 이내**면 "데이터가 그려진다"로 판정했다.
- 아래 7편 중 6편은 **수작업 선 없이** 데이터만으로 6컷이 나온다. 멕시코 1편만 조약선 3종을 손으로 놓아야 한다(§G7에 좌표·검증·오차 기재).

---

# 1. `@globeflipx` — 고정 카메라 연도별 영토 타임랩스 7편

## 1.1 포맷 규격 (확정)

| 항목 | 값 | 근거 |
|---|---|---|
| 카메라 | 100% 고정 1대, 컷마다 판 픽셀 델타 0 | 11-20 03:16 시안 실측(4컷 델타 0) |
| 지도 판 | 기본 1080×1640(9:16) + 하단 280 자막 밴드 | `render.py` MAP_H/BAND |
| 대륙·광역 편 | 판 높이를 편별로: **G5 중국 1080×760**, **G6 인도 1080×1120** | 이 문서 실측 시트 |
| 컷 수 | 6컷 (45~58초) | 브리프: 6~8컷·45~60초 |
| 연도 | 상단 대형 숫자, 전환 중 카운트업 | `anim_render.year_at` |
| 지명 | 컷당 **최대 3개**, 경위도 고정 | 브리프 |
| 색 | 먹색 윤곽 + 강조 1색(테라코타 `#b4501e`) + 2색(슬레이트 `#2c4c5e`) + 고스트 파선 | `render.py` 팔레트 |
| 전환 | 새 시대 영토가 한 방향에서 번짐(kind: west/east/twofront/south) + 전환부 카운트업 | `anim_render.TRANS` |
| 금지 | 카메라 이동·줌·회전, 컷별 재구도 | 11-20 02:25 사용자 지적("카메라가 겁나 움직이네") |

### 컷 길이 배분 (6컷 기준, 총 52.0초)

```
ACT1 0.00–6.40   (6.40)   첫 상태 + 훅 캡션
TR1  6.40–9.40   (3.00)   카운트업 전환
ACT2 9.40–14.80  (5.40)
TR2 14.80–17.80  (3.00)
ACT3 17.80–23.20 (5.40)
TR3 23.20–26.20  (3.00)
ACT4 26.20–32.20 (6.00)   클라이맥스 컷 — 가장 길게
TR4 32.20–35.20  (3.00)
ACT5 35.20–40.60 (5.40)
TR5 40.60–43.60  (3.00)
ACT6 43.60–52.00 (8.40)   마지막 컷 + 출처/클로즈 여운
합계 52.00초 (ACT 6개 + TR 5개)
```
- 45초판: ACT1 −1.2, ACT3 −0.9, ACT5 −0.9, ACT4 −1.0, ACT6 −3.0 (합 −7.0)
- 58초판: ACT4 +1.5, ACT6 +4.5 (합 +6.0)
- 내레이션은 컷 안에서만 말한다(전환 3초는 무음 + 카운트업) — 폴란드 시안의 리듬 그대로

## 1.2 엔진 매핑 (1호기가 그대로 실행할 수 있게)

현재 `work/timelapse/`는 폴란드 4컷 전용이다. 7편 양산을 위해 필요한 변경은 **2개뿐**이다.

1. **에피소드 설정을 데이터로 분리** — `anim_render.py`의 `ACTS` / `TRANS` / `LABEL_LIFE` / `geo.LON0·LON1·LAT_TOP`가 전역 상수다. 편별 `episode.json`(카메라, 컷 목록, kicker/cap/src, 라벨 좌표, 전환 방향)을 읽도록 바꾼다. `render.Cam(lon0, lon1, lat_top, w, h)`는 이미 인자를 받으므로 카메라만 넘기면 된다.
2. **판 높이 파라미터** — `render.MAP_H = 1640` 상수를 `Cam`과 함께 받도록. 기본 1640, **G5 중국 760, G6 인도 1120** (나머지 5편은 1640). 판 높이가 바뀌면 자막 밴드도 같이 옴겨야 하므로 `BAND`도 함께 파라미터화한다(§G5·G6 실측 시트에서 확인).
   그 외 규칙(판 1회 생성 후 복사, 컷 픽셀 델타 0 검사, 지명 픽셀 고정 검사)은 `qc.py` 그대로 재사용한다.

편별 상태 정의는 `anim_build.STATES` 자리에 들어간다(연도 → `(fill_layer, line_layer, under_border_year)`).
`under_border_year`는 "이 컷의 국경선을 어느 연도 데이터로 그릴지"다. 배경 이웃 국가의 국경은 **그 해 데이터**로 그려야 1918·1945 같은 해에 새 나라가 보인다(아래 각 편의 `bg_year` 값).

## 1.3 7편 데이터 검증 요약 `[측정]`

| 편 | 카메라 (lon0..lon1 / lat_top..bottom / 판) | 컷 | 측정 면적 vs CShapes area 필드 | 판정 |
|---|---|---|---|---|
| G1 독일 1871–1990 | 4.5..24.5 / 55.6..39.4 / 1080×1640 | 1871·1919·1938·1945·1949·1990 | 538,093 vs 540,112 / 473,011 vs 474,783 / 578,521 vs 580,601 / 347,402(hb) / 355,625 vs 356,918 / 355,625 vs 356,917 | 0.3~0.4% ✔ |
| G2 오스트리아-헝가리 1914–1947 | 9.0..27.0 / 51.6..31.4 / 1080×1640 | 1914·1918·1919·1920·1939·1947 | 673,853 vs 675,719 / 533,622 vs 535,036 / 340,758 vs 341,654 / 92,738 vs 92,991 / 108,485 vs 108,785 / 92,738 vs 92,991 | 0.2~0.3% ✔ |
| G3 오스만 1700–1923 | 14.0..52.0 / 50.0..0.2 / 1080×1640 | 1700·1800·1886·1913·1920·1923 | 4,730,835(hb) / 3,089,141(hb) / 2,824,850 vs 2,823,075 / 1,785,219 vs 1,784,486 / 779,311 vs 779,964 / 779,311 vs 779,964 | 0.1% ✔ |
| G4 볼리비아-파라과이 1886–2020 | −74..−54 / 0..−29.0 / 1080×1640 | 1886·1903·1932·1935·1938·2020 | B 1,325,221→1,199,134→1,195,811→1,090,248, P 294,200→399,762 (db 1,320,610/1,191,908/1,086,609 · 293,507/398,806) | 0.3% ✔ |
| G5 중국 1800–1950 | 73..135 / 53..18.8 / **1080×760** | 1800·1886·1913·1921·1945·1950 | 12,202,395(hb) / 11,140,467 vs 11,146,801 / 9,217,165 vs 9,224,556 / 7,493,915 vs 7,496,584 / 7,529,988 vs 7,532,574 / 9,367,449 vs 9,369,266 | 0.06% ✔ |
| G6 인도 1886–1971 | 60..100 / 37..7.6 / 1080×1120 | 1886·1937·1947-08-14·1947-08-15·1949·1971 | 4,663,217 vs 4,652,716 / 4,236,393 vs 4,227,514 / 4,236,393 / 3,053,737 + 934,010 / 3,159,618 + 1,015,695 / 3,159,618 + 877,532 + 138,164 | 0.2~0.5% ✔ |
| G7 멕시코 1821–1853 | −120..−88 / 38..−8.4 / 1080×1640 | 1821·1836·1845·1848·1853·2020 | 재구성: 3,852,173 / 3,214,311 / 3,214,311 / 2,050,159 / 1,962,243 / 1,962,243 | 세션 14% 오차 → §G7 보정 지시 |

---

## G1. 독일 1871–1990 — "Four map changes in one country"

- 훅: 1871 상단에 한 나라로 채워진 중부 유럽 → 1990에 서쪽으로 밀린 같은 나라
- 카메라: `lon 4.5..24.5`, `lat_top 55.6` (bottom 39.4), 판 1080×1640 — **동프로이센(쾨니히스베르크 20.51E)까지 프레임 안** (1차 시안에서 19.0E로 잘려 수정함)
- 지명 3: `BERLIN 13.40,52.52` / `KÖNIGSBERG 20.51,54.71` / `VIENNA 16.37,48.21`

| # | 연도 | 데이터 | 강조 영토 | 측정 면적 | 배경 국경 | kicker | cap |
|---|---|---|---|---|---|---|---|
| 1 | 1871 | CShapes `Germany (Prussia)` 1886-06-01 | 독일제국 | 538,093 km² | 1886 | `ONE EMPIRE` | 39 states, one country |
| 2 | 1919 | CShapes 1919-07-01 | 바이마르 | 473,011 | 1919 | `VERSAILLES` | 13% of Europe, gone |
| 3 | 1938 | CShapes 1939-06-01 + `Austria` | 독일+오스트리아 | 494,809 + 83,712 | 1939 | `ANNEXED` | Austria, then the Sudetenland |
| 4 | 1945 | historical-basemaps `world_1945` 4개 점령지구 | 4 zones (2색 교차) | 347,402 | 1945 | `FOUR ARMIES` | The east goes to Poland |
| 5 | 1949 | CShapes `German Federal Republic` + `German Democratic Republic` | 서독/동독 | 246,796 + 108,829 | 1949 | `TWO GERMANYS` | One line of wire |
| 6 | 1990 | CShapes `German Federal Republic` 1995-06-01 | 통일 독일 | 355,625 | 1990 | `ONE AGAIN` | 24% smaller than 1871 |

- 전환: TR1 west, TR2 east, TR3 south(Austria 번짐), TR4 west, TR5 east
- 1차 출처 `[공표]`: 1871 제국 540,766 km² · 1919 베르사유 −72,100 km²(468,700) · 1990 357,000 km²(−111,700, 23.8%) — Eberhardt, *Geographia Polonica* 90(3), 2017; Oder–Neisse 1937년 영토 23.8% 상실 — Potsdam Agreement(1945-08-02); 베르사유 영토 13%·인구 7백만 — USHMM, "German territorial losses, Treaty of Versailles, 1919"
- 내레이션 (123 words, ≈52s)

> Every border on this map belongs to one country. In 1871, Prussia stitched thirty-nine states into a single empire, and it held the middle of Europe. After 1919, the map takes it back: Alsace, Posen, a corridor to the sea — one eighth of it, gone. In 1938 the empire grows again, swallowing Austria, then the Sudetenland. Then it is cut apart. In 1945, four armies stand on German soil, and the eastern quarter is handed to Poland and the Soviet Union. By 1949 there are two Germanys, one in each camp, facing each other across a line of wire. In 1990, one country again — but a different shape, and four hundred kilometres further west than the one that started this story.

- QC 목표: 4컷 판 델타 0px, 지명 픽셀 고정, 1945 4색 겹침 0, 상단 연도 대비(밝은 육지 위 흰 글자 금지 — 11-20 03:16 시안 지적 반영해 먹색+외곽선)

---

## G2. 오스트리아-헝가리 1914–1947 — "One empire, eleven nations, one treaty"

- 훅: 1914 제국 하나 → 1920 헝가리 93,000 km²
- 카메라: `lon 9.0..27.0`, `lat_top 51.6` (bottom 31.4), 판 1080×1640 — 갈리시아(26.5E)·달마티아·보스니아 포함
- 지명 3: `VIENNA 16.37,48.21` / `BUDAPEST 19.04,47.50` / `PRAGUE 14.42,50.09`

| # | 연도 | 데이터 | 강조 영토 | 측정 면적 | 배경 | kicker | cap |
|---|---|---|---|---|---|---|---|
| 1 | 1914 | CShapes `Austria-Hungary` 1914-06-01 | 제국 전체 | 673,853 | 1914 | `THE EMPIRE` | 675,000 km², second in Europe |
| 2 | 1918 | CShapes 1918-11-20 `Austria`/`Hungary` | 오스트리아+헝가리 | 211,325 + 322,297 | 1920 | `THE WAR ENDS` | The empire does not survive the peace |
| 3 | 1919 | CShapes 1919-10-01 | 오스트리아 84k + 헝가리 257k | 83,712 + 257,046 | 1920 | `SAINT-GERMAIN` | Austria becomes a small republic |
| 4 | 1920 | CShapes 1921-06-01 | 헝가리 | 92,738 | 1921 | `TRIANON` | −71.4% of the Kingdom of Hungary |
| 5 | 1939 | CShapes 1939-06-01 | 헝가리 | 108,485 | 1939 | `VIENNA AWARD` | Slovakia's south comes back |
| 6 | 1947 | CShapes 1950-01-01 | 헝가리 | 92,738 | 1947 | `PARIS` | Back to the Trianon line |

- 전환: TR1 west(오스트리아), TR2 east(헝가리 축소), TR3 north(헝가리), TR4 north(Vienna Award), TR5 north(반납)
- 1차 출처 `[공표]`: 성-germain 조약 1919-09-10 · 트리아농 조약 1920-06-04 · 빈 중재 1938-11-02 / 1940-08-30 · 파리 조약 1947-02-10. 헝가리 왕국 325,411 → 92,952 km², **−71.4%**(1910 인구 20,886,487 → 7,615,134) — Hajdú Zoltán, *Regional Statistics* 10(1), 2020 (KSH), Table 1 (1920 népszámlálás alapján)
- 내레이션 (124 words, ≈54s)

> One empire, eleven nations, one map. In 1914, Austria-Hungary covers 675,000 square kilometres — the second-largest country in Europe. Four years later the war ends, and the empire does not survive the peace. Austria is left a small alpine republic; Hungary keeps the plain and loses everything else. The army dissolves in October, and the maps are drawn in Paris. In 1920 the Treaty of Trianon takes another seventy percent — three million Hungarians wake up as minorities in five new countries. In 1938 Hitler hands part of Slovakia back. In 1940, northern Transylvania follows. Both are reversed in 1947. What is left is ninety-three thousand square kilometres, about the size of Portugal, and a border that still runs through villages, families and cemeteries.

- QC 목표: 1918/1919 두 색 경계가 1920에 한 색으로 합쳐질 때 0.4초 여운, 1939 확장분이 1947에 되돌아가는 동작이 같은 방향(북)으로 읽히게

---

## G3. 오스만 제국 1700–1923 — "From Budapest to Basra, then to one peninsula"

- 훅: 1700 지중해를 감싸는 덩어리 → 1923 아나톨리아 하나
- 카메라: `lon 14..52`, `lat_top 50` (bottom 0.2), 판 1080×1640 — 부다페스트·카이로·바그다드·바스라가 한 화면
- 지명 3: `ISTANBUL 28.98,41.01` / `CAIRO 31.24,30.04` / `BAGHDAD 44.36,33.31`

| # | 연도 | 데이터 | 측정 면적 | 배경 | kicker | cap |
|---|---|---|---|---|---|---|
| 1 | 1700 | hb `Ottoman Empire` world_1700 | 4,730,835 | 1700 | `AT ITS HEIGHT` | Budapest to the Red Sea |
| 2 | 1800 | hb world_1800 | 3,089,141 | 1800 | `THE FIRST LOSSES` | Crimea and the Black Sea coast |
| 3 | 1886 | CShapes 1900-01-01 | 2,824,850 | 1900 | `THE BALKANS GO` | Serbia, Romania, Bulgaria |
| 4 | 1913 | CShapes 1913-06-01 | 1,785,219 | 1913 | `EDIRNE` | The last European war |
| 5 | 1920 | CShapes 1920-06-01 | 779,311 | 1920 | `SÈVRES` | A rump in the middle of Anatolia |
| 6 | 1923 | CShapes 1925-01-01 | 779,311 | 1923 | `LAUSANNE` | One republic; 21 countries behind it |

- 전환: TR1 twofront(북·남), TR2 west, TR3 west, TR4 west, TR5(1920→1923) **고스트 파선 장치** — 두 해의 폴리곤이 같으므로, 1920 컷에 Sèvres가 제안한 그리스·쿠르드·아르메니아 구역을 빨간 파선으로 남기고 1923 컷에서 파선만 지운다(X표 지우기 장치의 지도판). 파선 좌표는 §"보류·필요 작업" 참조.
- 1차 출처 `[공표]`: 카를로비츠 1699 · 베를린 1878 · 세브르 1920-08-10 · 로잔 1923-07-24 (Lausanne 조약 전문: Avalon Project, Yale Law School, `avalon.law.yale.edu/20th_century/lausanne.asp`); 1914 오스만 영토 1,784,486 km² — CShapes 2.0 레코드
- 내레이션 (130 words, ≈55s)

> At its height this empire rings the Mediterranean. Four point seven million square kilometres, from Budapest to Basra, from the Crimea to the head of the Red Sea. Then the map begins to peel. Greece goes in eighteen thirty. Egypt in eighteen eighty-two. The Balkans in eighteen seventy-eight, and again in nineteen thirteen. In nineteen twelve it loses Libya, and the rest of Europe in a single month. By nineteen fourteen the empire is a third of what it was, and it joins the wrong side of a world war. Nineteen twenty: the Treaty of Sèvres leaves a rump in the middle of Anatolia. Nineteen twenty-three: the Treaty of Lausanne gives Turkey the shape it has today. Everything else on this screen became other countries, and the water between them.

- QC 목표: 1700·1800 컷은 hb 데이터라 해안선이 거칠다 → `smooth_geom(iters=2)` + NE 10m 해안선 위에 클립(폴란드 1945 컷과 동일 처리). 이집트가 1886 컷까지 오스만 색인 것은 명목 종주권(1914까지)이므로 캡션에 `NOMINAL, UNTIL 1914` 보조 표기

---

## G4. 볼리비아–파라과이 1886–2020 — "Two landlocked countries, one patch of dry forest"

- 훅: 볼리비아에서 두 번(1903 아크레, 1938 차코) 땅이 빠져나간다
- 카메라: `lon −74..−54`, `lat_top 0` (bottom −29.0), 판 1080×1640
- 지명 2: `LA PAZ −68.15,−16.50` / `ASUNCIÓN −57.63,−25.26` (3번째는 컷별 `ACRE −70.0,−9.0`)

| # | 연도 | 데이터 | 볼리비아 | 파라과이 | kicker | cap |
|---|---|---|---|---|---|---|
| 1 | 1886 | CShapes 1900-01-01 | 1,325,221 | 294,200 | `LANDLOCKED` | Bolivia already has no coast |
| 2 | 1903 | CShapes 1904-06-01 | 1,199,134 | 294,200 | `ACRE` | 191,000 km² of rubber, for £2m |
| 3 | 1932 | CShapes 1932-06-01 | 1,195,811 | 294,200 | `THE CHACO WAR` | 100,000 dead, three years |
| 4 | 1935 | CShapes 1938-06-01 (+1945년 점령선 파선 장치) | 1,195,811 | 294,200 | `ARMISTICE` | Paraguay holds the ground |
| 5 | 1938 | CShapes 1940-06-01 | 1,090,248 | 399,762 | `THE TREATY` | Three quarters of the Chaco |
| 6 | 2020 | CShapes 2015-06-01 | 1,090,248 | 399,762 | `PUERTO BUSCH` | A riverbank, and no port |

- 전환: TR1 north, TR2 south, TR3 north(파라과이 점령선), TR4 north, TR5 none(정지 + 라벨만)
- 1차 출처 `[공표]`: 페트로폴리스 조약 1903-11-17 — Acre **191,000 km²** 할양, Brazil £2,000,000 + 3,000 km² 교환 (UN Treaty Series Vol.888 No.698 원문 Art. III; 내레이션 수치는 조약 기준) · 차코 전쟁 1932-09-09~1935-06-12, 휴전 의정서 1935-06-12 · 부에노스아이레스 조약 1938-07-21(분쟁 차코 4분의 3 파라과이) — Britannica "Chaco War", ABC Color(2014-06-12)
- 1938년 이동 면적 **105,514 km²** `[측정: CShapes 1,195,811→1,090,248 / 294,200→399,762]`
- **수치 기준 차이 2건 (1호기 주의)**: ① 아크레 — 조약 191,000 km² vs 화면 변화 125,399 km²(CShapes는 국경선 이동만 모델링). 내레이션은 조약 수치를 쓰고, 자막에 두 숫자를 동시에 노출하지 않는다. ② 차코 — "분쟁 차코 전체"(약 25만 km²)와 "실제 이동분"(105,514 km²)이 다르므로 자막에는 이동분만 쓴다
- 내레이션 (129 words, ≈53s)

> Two landlocked countries, one patch of dry forest. Bolivia has already lost its coast to Chile when this map begins. In nineteen oh three it loses Acre — a hundred and ninety thousand square kilometres of rubber forest — to Brazil, for two million pounds. Then it looks south: the Chaco, a thorn scrub the size of Britain, and possibly oil underneath. In nineteen thirty-two Bolivia and Paraguay go to war over it. Three years, a hundred thousand dead, and Paraguay is holding most of the ground. The treaty of nineteen thirty-eight confirms it: Paraguay takes three quarters of the disputed Chaco, and Bolivia's last road to the Paraguay River. Bolivia keeps the riverbank at Puerto Busch — a promise of an Atlantic port it still has not built.

- 남은 결함(정직하게): 4번 컷(1935 점령선)은 CShapes에 1935 국경이 없다. 계획은 **1935 휴전선을 파선 장치로 그리는 것**(1938 조약선과의 차이를 보여줌). 파선을 넣지 않으면 4번 컷은 3번과 동일 도형이므로, 그 경우 3·4번을 합쳐 5컷(45초)으로 줄인다.

---

## G5. 중국 1800–1950 — "Largest empire on earth, then a line nobody drew"

- 훅: 1800 칭(淸) 최대판 → 1950 오늘의 중국
- 카메라: `lon 73..135`, `lat_top 53` (bottom 18.8), **판 1080×760(와이드)** — 신장·몽골·만주·티베트가 한 판에. 9:16 세로 판으로는 73~96E(신장 서부)가 잘려 이 이야기가 성립하지 않는다(실측)
- 지명 3: `BEIJING 116.40,39.90` / `URGA 106.90,47.90` / `LHASA 91.14,29.65`

| # | 연도 | 데이터 | 측정 면적 | 배경 | kicker | cap |
|---|---|---|---|---|---|---|
| 1 | 1800 | hb `Qing Empire` world_1800 | 12,202,395 | 1800 | `THE QING PEAK` | Tibet to the Amur |
| 2 | 1886 | CShapes `China` 1886-06-01 | 11,140,467 | 1886 | `THE AMUR` | 1858–60: 900,000 km², and the Sea of Japan |
| 3 | 1913 | CShapes 1913-06-01 | 9,217,165 | 1913 | `THE EMPIRE FALLS` | Mongolia walks away |
| 4 | 1921 | CShapes 1921-06-01 | 7,493,915 | 1921 | `TIBET` | The shape the world still calls China |
| 5 | 1945 | CShapes 1946-06-01 | 7,529,988 | 1945 | `AFTER THE WAR` | Manchuria comes back |
| 6 | 1950 | CShapes 1951-06-01 | 9,367,449 | 1950 | `CHAMDO` | Tibet is absorbed |

- 전환: TR1 north-east(아무르 방향), TR2 north(몽골), TR3 south-west(티베트), TR4 east(만주), TR5 west(티베트 복귀)
- 1차 출처 `[공표]`: 아이훈 조약 1858-05-28(600,000 km²+) · 베이징 협약 1860-11-14 → **외만주 910,000 km²** 상실 — "Outer Manchuria"/"Amur Annexation" (Aigun 1858, Peking 1860 조약 원문 기반 서술) · 1913/1921/1950의 몽골·티베트 이탈·복귀는 CShapes 2.0의 날짜부여 레코드(모델링 선택)임을 캡션에 명시
- 내레이션 (129 words, ≈56s)

> In eighteen hundred this is the largest empire on earth: twelve million square kilometres, from Tibet to the Amur. Half a century later, Russia takes the north bank of the Amur and the whole coast down to Korea — nine hundred thousand square kilometres — and China loses the Sea of Japan. In nineteen eleven the empire itself falls. Mongolia breaks away and stays away. Tibet follows. By nineteen twenty-one the map shows seven and a half million square kilometres, the shape most of the world still calls China. Then it grows back: Tibet is absorbed in nineteen fifty. What moves on this map is not an army. It is a line on a treaty, drawn where nobody was looking, and a country that has never quite accepted it.

- QC 목표: 와이드 판 상단 연도·하단 출처 밴드가 지도와 겹치지 않게. 1886 컷에서 아무르 이북이 빠진 것이 화면에서 읽히는지(1.06M km² 차이) 반드시 프레임 시트로 확인

---

## G6. 인도 1886–1971 — "Five weeks, one line, three countries"

- 훅: 1947-08-14 한 덩어리 → 1947-08-15 두 나라 (연도 숫자가 하루 만에 바뀌는 장치)
- 카메라: `lon 60..100`, `lat_top 37` (bottom 7.6), 판 1080×1120
- 지명 3: `DELHI 77.20,28.60` / `KARACHI 67.00,24.90` / `DHAKA 90.40,23.80`

| # | 연도 | 데이터 | 측정 면적 | 배경 | kicker | cap |
|---|---|---|---|---|---|---|
| 1 | 1886 | CShapes `India` 1886 | 4,663,217 | 1886 | `THE RAJ` | Burma is still attached |
| 2 | 1937 | CShapes 1937 | 4,236,393 | 1937 | `BURMA LEAVES` | A separate colony |
| 3 | 1947 AUG 14 | CShapes 1947-08-14 | 4,236,393 | 1947 | `ONE COUNTRY` | 390 million people |
| 4 | 1947 AUG 15 | CShapes 1947-08-15 `India`+`Pakistan` | 3,053,737 + 934,010 | 1947 | `THE LINE` | Five weeks, 450,000 km² |
| 5 | 1949 | CShapes 1949 | 3,159,618 + 1,015,695 | 1949 | `KASHMIR` | The line moves in the mountains |
| 6 | 1971 | CShapes 1972-06-01 `+Bangladesh` | 3,159,618 + 877,532 + 138,164 | 1971 | `EAST PAKISTAN` | A third country |

- 전환: TR1 east(버마), TR2 none(정지, 날짜만), TR3 **twofront(서북·동북에서 파키스탄이 갈라져 나옴)**, TR4 north, TR5 east(방글라데시)
- 1차 출처 `[공표]`: 인도 독립법 1947 · Radcliffe 5주·175,000 sq mi/450,000 km²·8,800만 명 — "Radcliffe Line" · 이동 1,200~2,000만, 사망 20만~200만 — BBC News 2022-08-14("Partition: Why was British India divided 75 years ago?"), 1951 파키스탄 인구센서스 7,226,600 / 인도 7,295,870
- 내레이션 (132 words, ≈55s)

> One country, three hundred and ninety million people, and a lawyer who has never been to India. In nineteen forty-seven Cyril Radcliffe is given five weeks to divide British India in two. He lands in July, sees the maps, and draws a line through Punjab and Bengal — four hundred and fifty thousand square kilometres of the most densely farmed land on earth. The line is published two days after independence, so nobody can argue with it. Fifteen million people walk to the other side. Between two hundred thousand and two million never arrive. Twenty-four years later, the eastern half of Pakistan votes, is invaded, and becomes Bangladesh — and one line becomes three countries. On this map the borders look small. On the ground, they were the largest migration in history.

- QC 목표: 3번→4번 컷에서 연도 숫자가 `1947 AUG 14`→`AUG 15`로만 바뀌고 지도는 한 번에 갈라지는 리듬(정지 5.2s 안에 색 분할 1.6s). 파키스탄 2색이 1971에 3색이 될 때 방글라데시가 화면 우측 하단에 있어 라벨 겹침 위험 → `DHAKA` 라벨 y를 22.4로 내림

---

## G7. 멕시코 1821–1853 — "Half of it, for fifteen million dollars"

- 훅: 1821 북미 최대 국가 → 1853 오늘의 멕시코. **이 편만 조약선 3종을 손으로 놓는다.**
- 카메라: `lon −120..−88`, `lat_top 38` (bottom −8.4), 판 1080×1640
- 지명 2: `MEXICO CITY −99.13,19.43` / `SAN FRANCISCO −122.42,37.77`

| # | 연도 | 구성 | 측정 면적 | kicker | cap |
|---|---|---|---|---|---|
| 1 | 1821 | NE Mexico ∪ 1848 cession ∪ Gadsden ∪ Texas | 3,852,173 | `NEW SPAIN` | Panama to Oregon |
| 2 | 1836 | NE Mexico ∪ cession ∪ Gadsden | 3,214,311 | `TEXAS LEAVES` | A republic for nine years |
| 3 | 1845 | 동일(텍사스만 미국색) | 3,214,311 | `ANNEXED` | The United States says yes |
| 4 | 1848 | NE Mexico ∪ Gadsden | 2,050,159 | `GUADALUPE HIDALGO` | 1,359,744 km² for $15m |
| 5 | 1853 | NE Mexico | 1,962,243 | `GADSDEN` | 76,845 km² for $10m |
| 6 | 2020 | CShapes `Mexico` 2015 | 1,956,766 | `TODAY` | 1.96 million km² |

### G7 조약선 좌표 (그대로 코드에 넣는다)

- **1848 (관달루페-이달고 제5조 원문 앵커)**: 리오그란데 하구 `(−97.15,25.96)` → 하구~엘파소 17점 → `(−106.53,31.78)`(뉴멕시코 남단) → 서측 `(−107.30,31.60) (−108.20,31.42)` → 북측 `(−108.20,32.10) (−108.25,32.80) (−108.20,33.20)` → 히만 강 하류 7점 → `(−114.55,32.72)`(히만·콜로라도 합류) → `(−117.12,32.53)`(샌디에이고 1해리 남) → 북측 경계 `42°N` 4점(`−124.20 −120 −114 −109.05`) → `(−108.60,40.50) (−108.30,38.50) (−108.20,36.00) (−108.20,34.20)`
- **1853 (개즈던 조약 제1조 원문 — 내 초안보다 정확)**: `(−106.53,31.78)` → **서로 100마일** `(−108.20,31.78)` → 남으로 `31°20′` `(−108.20,31.333)` → `111°W`까지 `(−111.0,31.333)` → 콜로라도 강(Gila 합류점 20마일 아래) `(−114.82,32.49)` → 강을 따라 북상 `(−114.55,32.72)`
- **텍사스 공화국(1836–45)**: 리오그란데 17점 + 멕시코만 + 사빈 강 + `36.5°N` + `103°W` — 32점(코드 참조 `verify_week/verify3.py: TEXAS`)

### G7 검증 상태 (숨기지 않는다)

- `[측정]` 1853 멕시코 = NE 10m 1,962,243 km² ✔(공표 1,972,550과 0.5% 차)
- `[측정]` 1848 잔여 = 2,050,159 km², 1821 복원 = 3,852,173 km²
- `[미검증/오차]` 내 1848 cession 폴리곤 = **1,164,438 km²**, 공표 525,000 sq mi = **1,359,744 km²** → **14% 작다.** 원인은 (a) 뉴멕시코 남단·서단 앵커를 Disturnell 1847 지도가 아니라 근사치로 잡은 것, (b) 42°N 북측 경계를 대륙분수령 대신 경도선으로 근사한 것.
- **보정 지시(1호기)**: 조약 부속 지도인 **Disturnell 1847 "Map of the United Mexican States"**(퍼블릭 도메인)를 아핀 지오레퍼런스해 남단·서단 앵커를 읽는다 — 폴란드 1939 분할선에 쓴 방법 그대로. 목표: cession 1,359,744 ± 3%, Gadsden 76,845 ± 3%.
- 이 편을 빼고 싶으면 대체는 G4를 2편으로 나누는 것(§4). 다만 "땅을 뺏긴" 서사가 가장 강한 소재라 보정 후 쓰는 쪽을 권한다.
- 1차 출처 `[공표]`: 관달루페-이달고 조약 1848-02-02 제5조·제12조(1,500만 달러) — National Archives 원문 / Avalon Project · cession 525,000 sq mi = 1,359,744 km², $15m + $3.25m claims — U.S. Dept. of State, Office of the Historian "Texas Annexation" · 개즈던 29,670 sq mi = 76,845 km², $10m — Office of the Historian "Gadsden Purchase, 1853–1854", Avalon 조약 원문
- 내레이션 (120 words, ≈53s)

> This map starts as the largest country in North America: four million square kilometres, from Panama to Oregon. In eighteen thirty-six Texas leaves, and nine years later the United States takes it. In eighteen forty-six the two countries go to war over the border. When it ends, in eighteen forty-eight, Mexico signs away one point three six million square kilometres — California, Nevada, Utah, most of Arizona and New Mexico — for fifteen million dollars. Half of everything it had. Five years later it sells one more strip, seventy-seven thousand square kilometres, for ten million: the land for a southern railway. Mexico keeps one point nine six million square kilometres, and one grievance that shaped its politics for a century.

---

# 2. `@HiddenSystemsX` — 순수 장면 펜 드로잉 7편 (차트 0%)

## 2.1 포맷 규격 (11-20 확정분 반영)

| 항목 | 값 |
|---|---|
| 그림 | 차트·표·막대·게이지·저울·격자 **0%**. 종이 위 펜 장면만 |
| 색 | 종이 `#f7f2e7` · 먹 `#1e1a14` · 슬레이트 `#4a6b7c`(정상·비교) · **빨강 1점 `#c0392b`**(병목·X표·핵심). 이 4값 외 금지 |
| 길이 | 35~45초 / **5컷**(특별편 6컷) |
| 오프닝 | 0.0~0.2s **펜 훅**: 빈 종이에 빨간 원/윤곽이 먼저 그려지며 시작 |
| 장치 순서 | ① X표 지우기(틀린 통념) → ② 사람 실루엣 스케일 → ③ 여백 화살표 메모 → ④ **로우앵글 클라이맥스** |
| 여운 | 획 완성 후 `HOLD_TAIL 0.85s`, 컷 진입은 `ENTRY_LEAD 0.32s`(빈 종이 대기 제거) |
| 동기화 | 내레이션 단어 타이밍(edge-tts `WordBoundary`)에 해당 사물·화살표·X표가 **그 단어에서** 그려짐 |
| 드로잉 속도 | 18.7초 프로토타입의 **70% 속도** |
| 소리 | 연속 잡음 금지. 선 시작·X표·빨간 점에만 펜촉 소리 `≤ −20 dB` |
| TTS | edge-tts 정속(0%), 차분한 다큐 톤(Brian/Ryan 계열) |

## 2.2 이번 주 신규 `sketch_prop` (레지스트리 등록 목록)

`cable_xsec` `cable_ship` `seafloor` `anchor` `hull_keel`(로우앵글) · `mine_pit` `haul_truck` `headframe` `concentrator` · `euv_body` `tin_droplet` `laser_beam` `mirror_stack` `wafer` · `lock_gate` `container_ship` `rain_gauge` `lake_dam` · `turbine_hall` `generator` `clock_face` `transmission_tower` · `brine_pond` `refinery_train` `silo` `battery_cell` · `radar_tower` `scope_wall` `strip_board` `plane_silhouette` `satellite_clock`

재사용: `silhouette`(1.7m 사람) · `margin_arrow` · `x_mark` · `reaction_bang`(`!`/`?`) · `hold_tail` · `entry_lead`

---

## H1. The Internet Is a Cable on the Floor — 해저 케이블

- 훅: 위성 접시에 빨간 X → 화면 아래로 여백 화살표, 해저 단면.
- 컷: 5 · 길이 40s · 내레이션 91 words · 로우앵글 = CUT 4

| # | 초 | 내레이션 | 사물 블록 | 장치 |
|---|---|---|---|---|
| 1 | 0.0–6.5 | "Everything you call the cloud is a cable lying on the seafloor, and there is no backup in the sky." | `sat_dish` → `x_mark` | 0.2s 펜 훅 = 빨간 원이 접시를 감쌈 → X표 긋고 흐리게 지움 |
| 2 | 6.5–15.0 | "Over six hundred of them, one and a half million kilometres, laid by ships that look like small factories." | `cable_ship` `seafloor` `cable_xsec` | 여백 화살표 `1.5M km` · 사람 실루엣이 케이블 단면(3cm) 옆에 서서 굵기 대비 |
| 3 | 15.0–23.5 | "Ninety-nine percent of international traffic runs through these three-centimetre strands, not satellites. One cable carries 224 terabits a second." | `cable_xsec` + `silhouette` | 슬레이트로 '정상 흐름' 광선, 빨간 점 하나가 끊긴 지점 |
| 4 | 23.5–32.5 | "They lie unprotected under anchors and trawls, in water three kilometres deep." | `hull_keel`(로우앵글) `anchor` | **로우앵글**: 해저에서 올려다본 배 밑바닥, 닻이 내려와 선을 스침 |
| 5 | 32.5–40.0 | "So a broken cable off Egypt can slow Asia by Tuesday afternoon, and the repair ship is the thing to watch." | `repair_ship` `margin_arrow` | 빨간 점 1개 + `99%` 손글씨, 여운 0.85s |

- 1차 수치: **600+ active/planned cables**, **1.5M km in service**, **99%** of international traffic, MAREA **224 Tbps** — TeleGeography, *Submarine Cable FAQs* (`www2.telegeography.com/submarine-cable-faqs-frequently-asked-questions`, as of 2026); 케이블 지름 약 3cm·해저 평균 수심 약 3,600m — Hinrich Foundation, *The New Geopolitics of Undersea Cables* (2024)
- **X표 지우기**: CUT 1, 위성 접시 윤곽 위에 빨간 X → 0.4s에 걸쳐 알파 0.15로 지움(잔상 유지)
- **사람 리액션**: CUT 4에서 닻이 선을 스치는 순간 실루엣이 한 걸음 물러나고 머리 위 빨간 `!` 2프레임
- QC: X표 지우기 후 잔상 잉크가 다음 컷으로 넘어가지 않게(알파 0.15 이하), 로우앵글 컷에서 지면선이 화면 하단 1/3 고정

---

## H2. Seventeen Years — 구리 광산

- 훅: 칩 그림에 X → 같은 자리에 구리 덩어리.
- 컷: 5 · 40s · 내레이션 95 words · 로우앵글 = CUT 4

| # | 초 | 내레이션 | 사물 블록 | 장치 |
|---|---|---|---|---|
| 1 | 0.0–6.0 | "The story is not the chip. It is the seventeen years before the chip." | 칩 윤곽 + `x_mark` → `mine_pit` | 빨간 X를 긋고 지운 뒤, 여백 화살표가 땅 아래로 |
| 2 | 6.0–14.5 | "A copper mine starts as a hole someone has to find, permit, finance and dig, and every year of that wait is a year of demand." | `mine_pit` `drill_rig` `haul_truck` | 사람 실루엣을 트럭 바퀴 옆에 → 바퀴가 사람 키의 2배 |
| 3 | 14.5–23.0 | "Discovery to first ore takes seventeen years on average. Ore grades have fallen forty percent since ninety-one." | **17개 작은 광산문이 늘어선 대기열**, 마지막 하나만 열림 | 차트 대신 `queue` 장치(문 17개 = 연 1개). 열린 문에 빨간 점 |
| 4 | 23.0–32.0 | "Of two hundred and thirty-nine copper deposits found since nineteen ninety, only fourteen were found in the last decade." | `mine_pit` 단면(로우앵글) `concentrator` | **로우앵글**: 갱 바닥에서 올려다본 채굴장 가장자리 |
| 5 | 32.0–40.0 | "So by twenty thirty-five demand runs thirty percent ahead of supply. The bottleneck is a pit nobody has opened." | `margin_arrow` + 빨간 점 | `30%` 손글씨, 여운 |

- 1차 수치: 발견→생산 **평균 17년**, 2035년 **30% 공급 부족**, 1991년 이후 광석 품위 **−40%**, 1990~2023 발견 239개 중 최근 10년 **14개** — IEA, *Global Critical Minerals Outlook 2025*, Copper (2025-05-21, `www.iea.org/reports/copper-2`)
- **X표 지우기**: CUT 1, 칩 윤곽 위 X → 지운 자리에 삽/구덩이 첫 획
- **사람 리액션**: CUT 4 갱 바닥의 실루엣이 위를 올려다보며 `?` 2프레임(로우앵글 컷과 같은 인물)
- QC: 17개 문이 화면 폭을 넘지 않게 3+3+3+3+3+2 배치 금지(한 줄 17개, 폭 1080 안). 숫자 `17`은 문 위가 아니라 손글씨 메모로 우측 여백

---

## H3. The Machine That Bounces Light — EUV 노광기

- 훅: 프린터에 X → 진공 챔버.
- 컷: 5 · 42s · 내레이션 94 words · 로우앵글 = CUT 4

| # | 초 | 내레이션 | 사물 블록 | 장치 |
|---|---|---|---|---|
| 1 | 0.0–6.0 | "Nobody prints a chip. A machine throws a droplet of tin into the laser, twice, and turns it into plasma." | 잉크 프린터 + `x_mark` → `tin_droplet` | X표 지우고 그 자리에 주석 방울 |
| 2 | 6.0–15.0 | "That plasma glows at thirteen point five nanometres, a wavelength air absorbs, so the whole thing happens in vacuum." | `tin_droplet` `laser_beam` + 진공 챔버 테두리 | 빨간 점 = 플라스마 한 점 |
| 3 | 15.0–24.5 | "The light bounces off mirrors so flat that, if one were the size of Germany, its highest bump would be a millimetre." | `mirror_stack` + `silhouette` | 슬레이트 = 광로, 사람 실루엣이 거울 앞 → 거울이 사람보다 큼 |
| 4 | 24.5–34.0 | "Three hundred thousand parts, seven hundred suppliers, three countries, and it ships in dozens of crates." | `euv_body`(로우앵글) `wafer` | **로우앵글**: 작업대 위 거대 본체를 아래에서 올려다봄 |
| 5 | 34.0–42.0 | "That is why the smallest thing you own is also the hardest thing on earth to make." | `wafer` + 여백 화살표 `13.5 nm` | 여운 |

- 1차 수치: 파장 **13.5 nm**, 일부 제품 **30만 개 부품·700개 공급사**, 2021년 말까지 EUV 누적 **5,900만 웨이퍼** — ASML Holding N.V., Form 20-F (FY2021, SEC EDGAR `asml-20211231.htm`). **가격(€2억 대)은 `[미검증]`** — 쓰려면 ASML 분기 실적(`ASML Q2 2026 results`)에서 확인 후 넣는다
- **X표 지우기**: CUT 1, 잉크 프린터 노즐 위 X → 그 자리에 주석 방울
- **사람 리액션**: CUT 2 플라스마가 터지는 순간 실루엣이 두 손으로 눈을 가림(2획)
- QC: "50,000 droplets/sec"는 `[미검증]` — ASML 공식 기술 페이지에서 확인 전에는 내레이션에서 빼고 "twice per droplet"만 말한다

---

## H4. The Canal Runs on Rain — 파나마 운하

- 훅: 평평한 운하 단면에 X → 계단식 갑문.
- 컷: 5 · 40s · 내레이션 91 words · 로우앵글 = CUT 4

| # | 초 | 내레이션 | 사물 블록 | 장치 |
|---|---|---|---|---|
| 1 | 0.0–6.0 | "A canal is not a ditch. It is a staircase of water, running uphill to a lake and downhill again." | 평평한 수로 + `x_mark` → `lock_gate` | X표 위에 갑문 3단을 다시 그림 |
| 2 | 6.0–14.5 | "Every ship that climbs it lifts and drops fifty million gallons of fresh water into the sea." | `lock_gate` `container_ship` + 양동이 6개 대기열 | 양동이 = 물 5천만 갤런(차트 대신 사물) |
| 3 | 14.5–23.0 | "In October twenty twenty-three the rain fell forty-one percent short, the driest month on record." | `rain_gauge` + 호수 단면 `lake_dam` | 빨간 점 = 게이지의 낮은 눈금 |
| 4 | 23.0–32.0 | "So transits dropped from thirty-six a day to twenty-two, and every ship carried less. Ships waited weeks for a slot." | 갑문 안에서 올려다본 배(로우앵글) | **로우앵글**: 갑문 벽 사이로 배가 머리 위를 지나감 |
| 5 | 32.0–40.0 | "The same lake supplies drinking water to half the country. Panama is choosing, every day, between ships and taps." | `lake_dam` + 사람 실루엣 군집 | 여백 메모 `36 → 22`, 여운 |

- 1차 수치: 정상 **36척/일** → 2023-12 **22척** → 2024-01 **24척**, 2023년 10월 강수 **−41%**(기록상 가장 건조), 1척당 **약 5,000만 갤런**, 담수 공급 인구 **파나마 인구의 50% 초과** — Autoridad del Canal de Panamá, 보도자료 2023-12-15·2024-02-14 (`pancanal.com`)
- **X표 지우기**: CUT 1, 평평한 수로 단면 위 X → 위에 갑문 3단을 다시 그림
- **사람 리액션**: CUT 3 강수 게이지 앞 실루엣이 허리를 굽혀 눈금을 보고 `?` 2프레임
- QC: 갑문 로우앵글에서 배가 화면 상단을 넘지 않게(연도/자막 밴드 보호), 물 높이 변화는 3단으로만

---

## H5. The Grid Is One Clock — 50/60 Hz

- 훅: 배터리 아이콘에 X ("전기는 저장된다"는 통념).
- 컷: 5 · 41s · 내레이션 92 words · 로우앵글 = CUT 4

| # | 초 | 내레이션 | 사물 블록 | 장치 |
|---|---|---|---|---|
| 1 | 0.0–6.0 | "You cannot store electricity. You make it, at the same instant, exactly as much as the country is using." | `battery_cell` + `x_mark` | X 지우고 같은 자리에 `turbine_hall` |
| 2 | 6.0–15.0 | "And every generator making it is locked to the same speed: fifty cycles a second in Europe, sixty in America." | `generator` 여러 대 + `silhouette`(크랭크 돌리는 사람) | 슬레이트 = 회전 동조 |
| 3 | 15.0–24.0 | "The grid may drift two tenths of a hertz. Below forty-nine, the system starts shedding load to save itself." | `clock_face` 둘 (50/60) + `transmission_tower` | 시계판 2개를 나란히 — 차트 아님, 사물 |
| 4 | 24.0–33.0 | "A coal plant in Poland and a wind farm in Spain are, in a real sense, one huge clock." | `turbine_hall`(로우앵글) `control_room_wall` | **로우앵글**: 터빈 홀 바닥에서 올려다본 회전축 |
| 5 | 33.0–41.0 | "Somebody has to hold the second, every second, for a hundred million people at once." | `clock_face` + 빨간 점 | 여백 메모 `±0.2 Hz`, 여운 |

- 1차 수치: 명목 **50 Hz**(유럽) / **60 Hz**(북미), 표준주파수범위 **±200 mHz**(대륙유럽), 기준사고 **3,000 MW**, **47.5 / 51.5 Hz**에서 정전 회피 불가 — ENTSO-E, *Frequency Stability Evaluation Criteria for the Synchronous Zone of Continental Europe* (2016), ENTSO-E SO Regulation Article 127
- **X표 지우기**: CUT 1, 배터리 아이콘 위 X → 같은 자리에 터빈 홀 윤곽
- **사람 리액션**: CUT 3 시계판 앞 실루엣이 자기 손목시계를 확인(2획) — "내 시계도 같은 초"
- QC: 시계판 두 개가 동시에 돌면 산만 → CUT 3은 좌 50Hz만 돌고 우 60Hz는 정지 후 첫 틱에서 멈춤

---

## H6. The White Salt of Every Battery — 리튬 정제

- 훅: 돌덩이에 X → 증발 연못 사다리.
- 컷: 5 · 39s · 내레이션 90 words · 로우앵글 = CUT 4

| # | 초 | 내레이션 | 사물 블록 | 장치 |
|---|---|---|---|---|
| 1 | 0.0–6.0 | "Lithium is not rare. Refining it is." | `battery_cell` + `x_mark` → `brine_pond` | X 지우고 연못 사다리 |
| 2 | 6.0–14.5 | "Australia digs most of it. China takes the rock, the brine and the clay, and turns it into something a battery can use." | `brine_pond` `haul_truck` `refinery_train` | 슬레이트 = 정상 흐름(광석→정제) |
| 3 | 14.5–23.0 | "Seventy percent of the world's refining, ninety-five percent of hard-rock processing, while mining only twenty-two percent itself." | `refinery_train` + `silhouette` | 사람 실루엣이 배관 아래 → 관 지름이 사람보다 큼 |
| 4 | 23.0–31.5 | "The top three countries do ninety-six percent of the refining, and a new refinery needs permits, acid and cheap gas." | `silo`(로우앵글) | **로우앵글**: 사일로 아래에서 올려다봄 |
| 5 | 31.5–39.0 | "So the bottleneck between a salt flat and a car is not the salt. It is the tank of acid in the middle." | `tanker_truck` + 빨간 점 | 여백 `22% → 70%`, 여운 |

- 1차 수치: 중국 리튬 **채굴 22% / 정제 70% / 경암 처리 95%**, 상위 3개국 정제 비중 **96%(2024) → 85%(2030)**, 2035년 리튬 **40% 부족** — IEA, *Global Critical Minerals Outlook 2025*, Lithium (`www.iea.org/reports/lithium-2`); "China extracts only 22% … controls 70% of global refining and 95% of hard-rock lithium processing" (IEA 보고서 인용, Argus Media 2025-05-21)
- **X표 지우기**: CUT 1, 돌덩이 위 X → 그 자리에 증발 연못 사다리
- **사람 리액션**: CUT 4 사일로 아래 실루엣이 고개를 젖히고 `!` 2프레임
- QC: 연못 사다리가 지도처럼 보이지 않게(경계선 없이 면 채움만), `22% → 70%`는 차트가 아니라 여백 손글씨

---

## H7. Five Thousand Planes, One Hand — 항공관제

- 훅: 자동조종 장치에 X ("비행기는 스스로 난다").
- 컷: 5 · 41s · 내레이션 90 words · 로우앵글 = CUT 4

| # | 초 | 내레이션 | 사물 블록 | 장치 |
|---|---|---|---|---|
| 1 | 0.0–6.0 | "Nothing in the sky is flying itself. Somebody is watching, on the ground." | 조종실 패널 + `x_mark` → `scope_wall` | X 지우고 관제 화면 |
| 2 | 6.0–15.0 | "Forty-four thousand flights a day. Five and a half thousand in the air at once, at the peak." | `plane_silhouette` 대기열 `scope_wall` | 사람 실루엣 1명 옆에 스트립(종이) 다발 |
| 3 | 15.0–24.0 | "The safe separation, a thousand feet and three miles, is arithmetic done in the head, between people." | `strip_board` + 손글씨 거리 표시 | 슬레이트 = 안전 간격선 |
| 4 | 24.0–33.5 | "There are thirteen thousand eight hundred and fifty-three of them, and their clock is not a clock." | `radar_tower`(로우앵글) `satellite_clock` | **로우앵글**: 타워 아래에서 안테나를 올려다봄. 위성 시계가 빨간 점 |
| 5 | 33.5–41.0 | "It is a satellite, timing every radar sweep to a few billionths of a second. Take that away, and the sky stops being a map." | `satellite_clock` + 여백 메모 | `5,500` / `13,853` 손글씨, 여운 |

- 1차 수치: 연간 **16,191,379편**, 일평균 **44,360편**, 동시 최대 **5,500기**, 미국 영공 **530만 sq mi**, 관제사 **14,000+**(FY2023 13,853), NAVAIDS **12,799** — FAA, *Air Traffic By the Numbers* (`www.faa.gov/airtraffic/air-traffic-numbers`; ATO Fact Book 2024 PDF)
- **X표 지우기**: CUT 1, 조종실 자동조종 패널 위 X → 관제 화면으로 전환
- **사람 리액션**: CUT 2 스트립 다발을 받아 든 실루엣 머리 위에 빨간 `!` 2프레임
- QC: `plane_silhouette` 5,500기를 다 그리지 않는다(대기열 12~15기 + 손글씨 숫자). 줄이 화면을 덮으면 실패

---

# 3. 14편 요약표

| # | 채널 | 제목(작업명) | 핵심 훅 | 1차 출처 | 길이 |
|---|---|---|---|---|---|
| G1 | globeflipx | Four Map Changes | 1871 540k → 1990 357k (국경이 서쪽으로 수백 km) | CShapes 2.0 · Potsdam 1945 · Eberhardt 2017 · USHMM | 52s |
| G2 | globeflipx | One Empire, Eleven Nations | 제국 675,719 → 헝가리 92,991 (헝가리 왕국 대비 −71.4%) | Saint-Germain 1919 · Trianon 1920 · KSH/Hajdú 2020 | 54s |
| G3 | globeflipx | Budapest to Basra | 4.73M → 779k (−83.5%) | CShapes · Karlowitz 1699 · Lausanne 1923 | 55s |
| G4 | globeflipx | Two Landlocked Countries | 아크레 −125k(조약 191k), 차코 +105k | Petrópolis 1903 · Chaco 1932–35 · Buenos Aires 1938 | 53s |
| G5 | globeflipx | The Qing Peak | 12.2M → 7.5M → 9.37M | Aigun 1858 · Peking 1860 · CShapes | 56s |
| G6 | globeflipx | Five Weeks, One Line | 1947-08-14 → 08-15, 4.24M → 3.05M+0.93M | Indian Independence Act · Radcliffe · BBC | 55s |
| G7 | globeflipx | Half of It, for $15m | 3.85M → 1.96M | Guadalupe Hidalgo 1848 · Gadsden 1853 · NARA | 53s |
| H1 | hidden | Internet Is a Cable | 위성 X → 해저 600+ / 1.5M km / 99% | TeleGeography FAQ · Hinrich 2024 | 40s |
| H2 | hidden | Seventeen Years | 칩 X → 구리 17년 | IEA GCMO 2025 (Copper) | 40s |
| H3 | hidden | Bounces Light | 프린터 X → 13.5nm | ASML 20-F FY2021 | 42s |
| H4 | hidden | Runs on Rain | 운하 X → 36→22척/일 | ACP 2023-12-15 · 2024-02-14 | 40s |
| H5 | hidden | One Clock | 배터리 X → ±0.2Hz | ENTSO-E 2016 · SO Reg. Art.127 | 41s |
| H6 | hidden | White Salt | 돌 X → 22% 채굴 / 70% 정제 | IEA GCMO 2025 (Lithium) | 39s |
| H7 | hidden | One Hand | 자동조종 X → 44,360편/일 | FAA Air Traffic By the Numbers | 41s |

합계 14편 · **11분 1초** 분량(쇼츠 14편/주 = 하루 2편 업로드 여유).

# 4. 제작 순서와 남은 작업

## 4.1 권장 순서 (1호기 연속 양산)

1. **엔진 2건 먼저**(약 0.5일): ① `episode.json` 설정 분리(`ACTS/TRANS/LABEL_LIFE/카메라`) ② 판 높이 파라미터(`MAP_H`). 이걸 안 하면 7편을 매번 스크립트 복사로 만들어야 한다
2. **G1 독일** 1편 완성 → 사용자 검수(카메라·색·자막) → 승인 후 나머지 6편
3. globeflipx 6편: G2→G3→G6→G5→G4→G7 (G7은 조약선 보정이 필요하므로 마지막)
4. Hidden 7편: H1→H2→H5→H4→H7→H6→H3 (H3는 가격 수치 확인 전까지 마지막)
5. 각 편 QC: 판 델타 0px · 지명 픽셀 고정 · 텍스트 겹침 0 · 컷당 카운트업 정확 · 자막 밴드 보호

## 4.2 이번 설계에서 실제로 확인한 것 / 못 한 것

- 확인 `[측정]`: 7편 42개 컷의 폴리곤이 데이터에서 **실제로 그려진다**(`downloads/globeflipx_week_sheet_2026-11-20.png`). 면적은 CShapes area 필드와 0.5% 이내
- 확인 `[공표]`: G1~G6의 조약·면적 수치는 기관/1차 문서에서 확인. Hidden 7편의 수치도 기관 페이지(TeleGeography·IEA·ASML 20-F·ACP·ENTSO-E·FAA)에서 확인
- 못 한 것: **G7 cession 14% 오차**(Disturnell 1847 지도 지오레퍼런스 필요), **H3 가격(€2억 대)**과 **"50,000 droplets/sec"** → H3는 파장(13.5nm)·부품·공급사·누적 웨이퍼 수만 확인된 상태이므로, 이 두 수치는 영상에 쓰지 않는다

## 4.3 보류·대체 근거 (브리프 예시 중 데이터가 안 받는 것)

| 후보 | 판정 | 근거 `[측정]` |
|---|---|---|
| **프랑스 1789→1815** | **보류** | hb 1783/1800/1815 프랑스 = 534,152 / 543,089 / 539,064 km² — 혁명·나폴레옹 합병 부서가 데이터에 없어 **세 컷이 거의 같은 도형**. 1812 130개 데파르트망은 수작업 폴리곤(대륙 규모) → 이번 주에서 제외 |
| 아프리카 1880→1960 | **보류** | 1880(83개 토착 정치체)·1914(73개 식민령)·1960(83개) 모두 데이터는 있으나, 한 색으로 채우면 **국경 격자 변화가 컷에서 즉시 읽히지 않는다**(`out/ep_af.png` 실측). 이 포맷의 강점인 '면적이 줄어드는' 서사가 아님 |
| 소련 1922→1991 | **보류** | 안티메리디언 시프트 + 북극권 포함 카메라(lat 78, 판 1080×654)로 재면 1922 21,448,288 → 1945 21,959,356 → 1991 21,959,356 km² = **1922→1945 +2.4%, 1945→1991 0%**. 대륙 프레임에서 네 컷이 사실상 정지 화면이 된다. 1991년의 15개 공화국 분할은 내부 국경으로만 표현되므로 이 포맷의 '면적이 줄어드는' 서사가 아니다 |
| 한반도/만주 | **보류** | 1945 이전까지 CShapes 한국 219,399 km² 고정, 변화는 38선·휴전선 **직선 1개** = 이 포맷에서 시각적 변화가 가장 약함 |
| 유고슬라비아 1918→2008 | **차순위** | 데이터는 완비(Bosnia-Herzegovina 1992-04~, Macedonia (FYROM/North Macedonia), Kosovo 2008-02~ 레코드 확인). 다만 G2(오스트리아-헝가리)와 지역·서사가 겹치고, 1991년 분할은 CShapes 날짜가 1991-11-20/1992-04-27로 늦게 잡혀 "하루에 갈라지는" 리듬이 안 나온다. 다음 주 1순위 후보 |

## 4.4 사용자 결정이 필요한 것 (하나)

- **G7 멕시코**를 ① Disturnell 지도 보정 후 제작(권장, 반나절 추가) ② 이번 주에서 빼고 G4를 아크레·차코 2편으로 분리 ③ 그대로 14% 오차를 안고 제작 — 이 3개 중 선택. 나머지 13편은 결정 없이 바로 양산 가능.

