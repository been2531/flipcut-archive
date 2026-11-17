# FlipCut 포맷 리서치 (2026-10-21, KST)

작업 폴더: `/workspace/next6/eng_test/research1021/`
원칙 준수: 업로드/삭제/채널 변경 없음, Grok 생성 0회, 토큰 출력 없음.

## 0. 수집 방법
- yt-dlp 2026.08.19. 기본 클라이언트는 "Sign in to confirm you're not a bot"으로 막힘 → `--remote-components ejs:github --extractor-args youtube:player_client=web_safari,ios,mweb`로 쿠키/로그인 없이 360p 다운로드 성공.
- 채널 목록(조회수 포함): `GeoGlobeTales.tsv`(161편), `zackdfilms.tsv`(최근 400편).
- 영상: `vids/` (레퍼런스 7편 + 우리 A1·B1 복사본)
- 정량 지표: `motion.py` → `motion.json` (6fps 샘플, 프레임 차이). `cuts.txt`(ffmpeg scene, 참고용 — 저화질·연속 카메라 이동이라 컷 검출은 신뢰도 낮음).
- 공정 비교 위해 A1·B1도 360p/450kbps로 재인코딩해 같은 지표 재측정(결과 동일 수준 → 비교 유효).

### 분석한 레퍼런스
| ID | 채널 | 조회수 | 길이 | 주제 |
|---|---|---|---|---|
| p5DfhG_DKSk | GeoGlobeTales | 38M | 60s | Why 80% of Americans live east of this line |
| kBR3Wi-fmns | GeoGlobeTales | 36M | 60s | US–Russia Diomede Islands |
| yCNSI_EUDow | GeoGlobeTales | 33M | 60s | Why planes don't fly over Tibet |
| f3DnZlduEoE | GeoGlobeTales | 46M | 97s | Spain's strangest borders |
| 0BZ1C83I2R4 | Zack D. Films | 41M | 24s | How electrical outlets work |
| WUfJ7Ph7D44 | Zack D. Films | 31M | 30s | Turtle shelter for tornadoes |
| W3NlT3SKkmQ | Zack D. Films | 33M | 30s | Water out of your ear |

### 핵심 시트
- **B1 vs 최고 레퍼런스(Tibet) 크게 나란히**: `compare_B1_vs_Tibet_big.jpg` (행: B1 0–18s / REF 0–18s / B1 18–36s / REF 18–36s)
- B1 vs GeoGlobeTales 3편 첫 30초: `compare_B1_vs_GeoGlobeTales.jpg`
- A1 vs Zack 2편 첫 30초: `compare_A1_vs_Zack.jpg`
- 영상별 1.5초 간격 시트: `contact_<id>.jpg` (A1, B1 포함)
- 첫 2.4초 훅 스트립: `hook_<id>.jpg`

## 1. 정량 비교
| 영상 | 길이 | 정지 프레임 비율* | 평균 움직임 | 시각 이벤트 간격** | 첫 2초 움직임 | 통합 음량 |
|---|---|---|---|---|---|---|
| **B1 (우리)** | 34.6s | **0.32** | 7.0 | 2.0s | 23.5 | −17.1 LUFS |
| **A1 (우리)** | 28.9s | **0.32** | 5.2 | 1.9s | 11.7 | −17.0 LUFS |
| GGT USA | 60s | 0.03 | 7.8 | 2.1s | 8.8 | −18.5 |
| GGT Diomede | 60s | 0.01 | 10.7 | 1.6s | 18.2 | −18.9 |
| GGT Tibet | 60s | 0.02 | 11.2 | 1.2s | 10.2 | −18.6 |
| GGT Spain | 97s | 0.00 | 11.8 | 1.1s | 14.8 | −19.2 |
| Zack outlet | 24s | 0.00 | 24.7 | 0.8s | 26.5 | −25.1 |
| Zack turtle | 30s | 0.00 | 18.1 | 0.8s | 20.9 | −10.7 |
| Zack ear | 30s | 0.00 | 17.3 | 0.8s | 25.7 | −11.5 |
\* 프레임 간 차이가 거의 0인 비율 = 화면이 멈춰 있는 시간. ** 큰 화면 변화(컷/급격한 이동) 사이 평균 간격.

**가장 큰 차이: 우리 두 영상은 러닝타임의 약 1/3이 정지 화면, 레퍼런스는 0~3%.** 레퍼런스는 카메라가 한순간도 멈추지 않음.
배경음: B1 무음 근접 구간(−45dB 이하) 6%, 레퍼런스 0~2% → 레퍼런스는 음악 베드가 계속 깔림(저화질 분석이라 SFX 종류까지는 귀로 확인 필요).

## 2. 지도형 갭 분석 (B1 vs GeoGlobeTales) + 해결 계획
| # | 항목 | 레퍼런스 | B1 | 해결 방법 (우리 파이프라인) | 무료 가능? |
|---|---|---|---|---|---|
|1|지도 질감|위성 사진급 지표(지형 음영·구름·빙하·바다 깊이색), 줌인해도 디테일 유지|단색 베이지/주황 채움 + 평평한 하늘색 바다, 일러스트 느낌|NASA Blue Marble(이미 보유) + **Sentinel-2 클라우드리스/Landsat**(도시 줌용 10–30m) + **SRTM/Copernicus DEM 30m 힐셰이드** 합성, 얇은 구름 레이어, 비네팅|예 (Sentinel/Copernicus는 크레딧 표기)|
|2|3D 지형/사선 시점|Tibet 18–37s: Google Earth 3D 산맥 비행(워터마크 "Google Earth"), Spain: 3D 도시 사선뷰|없음(전부 정수직 평면)|`@remotion/three`+three.js로 DEM 변위 메시 + 위성 텍스처, 사선 카메라 플라이스루. 도시는 OSM 건물 압출(ODbL 표기)|예. (Google Earth Studio도 무료지만 Google 로그인 필요 → 우리가 직접 로그인 금지, 쓰려면 사용자 도움 요청 + 표기 의무)|
|3|카메라 움직임|항상 천천히 밀고/패닝(정지 0~3%)|정지 32%|모든 씬에 최소 1–3%/s 줌/패닝, 0.5s 이상 홀드 금지, 라벨 레이어 패럴랙스|예|
|4|줌 전환|세계→지역→현장 끊김 없는 연속 줌(fly-to), 어두운 화면 와이프|글로브↔평면 지도 하드 컷(12–14s 구간 연속 컷 플리커)|로그 스케일 fly-to 보간(줌아웃-이동-줌인), 모션블러(`@remotion/motion-blur` 또는 프레임 블렌딩), 줌마다 whoosh|예|
|5|지도 위 그래픽|굵은 흰 지명이 **지형 위에** 놓임(그림자, 모양 따라 회전), 네온 글로우 국경선 드로우온, 빨간 발광 영역 펄스, 영토 안에 국기 채움, 경로 따라 움직이는 비행기·사람 아이콘, 카운터(30→63→80%)|상단 알약 라벨·카드형 박스("THE PAYOFF", "2x") 위주 = UI/인포그래픽 느낌|`MapLabel`(지형 정렬·그림자), `GlowBorder`(stroke-dash 드로우온+블룸), `RegionPulse`, `FlagFill`(국가 폴리곤 클립), `PathToken`(대권 경로 이동) 컴포넌트를 렌더러에 추가. 카드는 최소화|예|
|6|자막|작고 얇은 흰 문장체 1줄(3–5단어), 지도가 주인공|굵은 2줄+빨간 강조|지도형은 "GGT-lite": 흰색 1줄, 강조색 없거나 키워드 1개. 안전영역 규칙 그대로|예|
|7|첫 2초 훅|첫 프레임부터 **질문** 자막 + 지도에서 즉시 움직임(Tibet: 비행기→빨간 영역 발광 1.5s 내, USA: 사람 아이콘 카운터 30→80%)|"This country rewired" 서술형, 글로브 회전|질문형 오프닝("Why does every home in Switzerland…?") + 0.5s 안에 지도 위 긴장 요소(선 그어짐/영역 발광/카운터). 제목도 같은 질문|예|
|8|템포|1.1–1.6s마다 새 시각 이벤트|2.0s|자막 청크(≈1.2s)마다 지도 위 새 요소 1개|예|
|9|패턴 전환|Tibet 9–12s 어두운 "항공 트래커" 데이터 화면, Diomede 다크/플랫 컬러 맵 전환|없음|8–10s 지점에 실제 공공데이터 시각화 삽입(예: data.go.kr 대피소 좌표 점밀도)|예|
|10|사운드|음악 베드 지속(바닥 −39~−42dB)|음성 사이 무음 구간|−28 LUFS 수준 저음량 베드 + 줌 whoosh, 라벨 pop, 카운터 tick. 직접 합성(sox/ffmpeg) 또는 CC0 소스|예|
|11|길이|60–97s (지도형도 60s 유지 가능)|34.6s|일단 33–35s 유지, 리텐션 데이터 확인 후 40–50s 테스트|—|
|12|엔딩|지도 중간에서 뚝 끊김(루프 친화)|글로브 복귀 루프 + 배지|현행 유지(이미 좋음)|—|

**우선순위(효과 큰 순):** 3 카메라 상시 이동 → 1 위성 질감+힐셰이드 → 5 지도 위 그래픽 → 7 질문 훅 → 4 연속 줌 → 10 사운드 → 2 3D 지형 → 6 자막 → 9 패턴 전환.
렌더러: 현재 B1 베이스는 `b1fb/mapr.py`(skia+numpy, Blue Marble 15 px/deg 전구 + 아시아 120 px/deg). 3D/연속 줌은 Remotion 쪽(`/workspace/wt-pair1/packages/render/src`)에 three.js 씬으로 옮기는 게 맞음. 현재 node_modules에 `three`/`@remotion/three` 없음 → 설치 필요(MIT, 무료). Blender는 박스에 없음(설치 가능하지만 CPU 렌더라 느림 — 컷어웨이 정도만).

### 만화형(A1 vs Zack) 참고 갭
- Zack: 사실풍 3D, 시네마틱 카메라 상시 이동, 0.8s마다 새 컷, **단면/컷어웨이·매크로 샷**, 화살표·빛 흐름이 **3D 장면 안에** 그려짐(터틀 쉘 돔 위 화살표, 콘센트 내부 전류). 별도 카드 화면 없음.
- A1: 정적 3D풍 배경 + 별도 플랫 카드 씬(3–15s) → 정지 32%.
- 계획(그림 생성은 사용자 승인/예산 확인 후): 씬당 와이드/클로즈업/단면 3컷 생성, 카드 대신 장면 위 원근 맞춘 화살표·하이라이트, 모든 컷에 푸시/패럴랙스(레이어 분리).

## 3. 마스코트(반창곰) 질문
- GeoGlobeTales 4편 1.5s 시트 총 185프레임 중 **호스트/마스코트 0프레임**(국기·아이콘·지명만).
- Zack D. Films 3편 시트 총 57프레임 중 **반복 마스코트 0프레임**. 사람은 나오지만 이야기 속 인물(CG)일 뿐, 진행자 없음. 상위 15편 제목에도 진행자 요소 없음.
- 우리 A1: 20프레임 중 반창곰 1프레임(16s, 약 5%). B1: 곰 없음(작업자 아이콘만).
- **권장: 영상 본편에서 반창곰 제거.** 최고 성과 레퍼런스 모두 "그 상황 속" 1인칭 몰입형이고, 마스코트가 나오는 순간은 이야기에서 빠져나오는 컷이 됨. 브랜드는 프로필/배너 + 구석 반창고 카운트 배지로만 유지. (A/B 근거는 레퍼런스 관찰 기반이며 우리 채널 실험 데이터는 아님 → 원하면 1편만 곰 포함 버전으로 비교 가능)

## 4. 국가 시리즈 주제 후보 12개 (7개국)
모든 URL은 2026-10-21 박스에서 접속 확인(HTTP 200) 또는 WebFetch로 본문 확인. 실제 인물 얼굴 불필요.
| # | 나라 | 훅(영문 질문형) | 핵심 사실(공식 출처 기준) | 형식 | 출처 |
|---|---|---|---|---|---|
|1|🇰🇷 Korea|Why are there 17,000 bomb shelters hidden under Korean apartments?|아파트 지하·지하철역·지하상가 등 1만7천여 곳 민방위 대피소 지정, 지도앱에서 검색 가능(행안부 2023)|지도형(서울 점밀도, data.go.kr 좌표)|https://www.korea.kr/news/policyNewsView.do?newsId=148917037 (박스 curl은 타임아웃, WebFetch로 본문 확인) / 데이터: https://www.data.go.kr/data/15044951/fileData.do (박스 접속 불가, 미확인)|
|2|🇨🇭 Switzerland|Why does Switzerland have a shelter spot for every single person?|"1인 1대피소" 원칙, 약 37만 개 대피소, 신축 시 대피소를 짓거나 1자리당 CHF 1,400 납부|만화형(집 단면 컷어웨이) 또는 지도형|https://www.babs.admin.ch/en/shelters-for-the-population|
|3|🇨🇭 Switzerland|There's a 57 km tunnel under the Alps — with 2.3 km of rock on top|고트하르트 베이스 터널 57km, 세계 최장 철도 터널, 2016 개통|지도형 + 3D 지형 단면|https://www.uvek.admin.ch/en/nrla , https://www.newsd.admin.ch/newsd/message/attachments/39644.pdf|
|4|🇯🇵 Japan|Tokyo built an underground temple… to swallow floods|수도권외곽방수로 조압수조: 지하 22m, 177×78×18m, 기둥 59개(각 약 500t), 지붕 위는 축구장|지도형(도쿄→가스카베) → 지하 단면|https://www.ktr.mlit.go.jp/edogawa/edogawa00611.html|
|5|🇯🇵 Japan|Why do phones in Japan scream seconds before an earthquake?|P파(약 7km/s) 감지→S파(약 4km/s) 도달 전 긴급지진속보, 전국 약 690+1,000개 관측점|지도형(진원에서 퍼지는 파동 링)|https://www.jma.go.jp/jma/kishou/know/jishin/eew/shikumi/shikumi.html|
|6|🇩🇪 Germany|Why Germans never throw away a plastic bottle|일회용 음료 용기 최소 €0.25 보증금, DPG 마크, 판매점 반납 의무(VerpackDG §46)|만화형(반납기·병)|https://www.umweltbundesamt.de/themen/abfall-ressourcen/produktverantwortung-in-der-abfallwirtschaft/verpackungen/fragen-antworten-verpackungen-verpackungsabfaelle|
|7|🇩🇪 Germany|Germany's highways have no general speed limit — only a "suggestion"|1978 권고속도령: 아우토반 권고 130km/h(일반 제한 없음, 표지 구간은 제한)|지도형(아우토반 네트워크)|https://www.gesetze-im-internet.de/babrigeschwv_1978/__1.html|
|8|🇫🇷 France|In France, supermarkets are banned from trashing edible food|먹을 수 있는 미판매 식품 폐기 불가(표백 등 금지, 매출 0.1% 벌금), 400㎡ 초과 매장은 기부 협약 의무|만화형(마트 뒷문·컨테이너)|https://entreprendre.service-public.gouv.fr/vosdroits/F37829 (Légifrance 원문은 박스에서 403)|
|9|🇫🇷 France|France made a law about checking work email at night|노동법 L2242-17: 회사는 "연결되지 않을 권리" 규칙을 협상, 합의 없으면 사용자 헌장 작성|만화형(밤 책상 위 폰 알림)|https://code.travail.gouv.fr/code-du-travail/l2242-17|
|10|🇸🇬 Singapore|Why you can't buy chewing gum in Singapore|껌 수입 원칙적 금지(치료용·치과용 등 예외), 세관도 "absolutely prohibited" 명시. 벌금 액수는 원문 확인 전엔 쓰지 않기|만화형(세관 컨베이어)|https://sso.agc.gov.sg/SL/RIEA1995-RG4 , https://www.customs.gov.sg/doing-business/quick-links-for-traders/tradenet/competent-authorities-requirements-for-controlled-items/singapore-customs/|
|11|🇸🇬 Singapore|Singapore turns used water back into ultra-clean water|NEWater: 처리된 하수를 막·UV 3단계 정화, 최대 40% 수요 충족(2017 PUB), 2060년 55% 목표|지도형(섬→4개 수원)|https://www.pub.gov.sg/public/waterloop/ourwaterstory/newater , https://www.pub.gov.sg/-/media/PUB/Publications/Brochure/PDF/corporatebrochure2017.pdf|
|12|🇳🇱 Netherlands|The Dutch built two floating gates, each 210 m long, to stop the sea|마에슬란트 방벽: 문 2개 각 폭 210m·높이 22m, 물 채워 2시간 내 가라앉음, 볼조인트 지름 10m·680t, 완전 자동|지도형(로테르담 수로) + 3D|https://www.rijkswaterstaat.nl/en/projects/iconic-structures/maeslant-barrier|
주의: #11 현재 PUB 페이지는 "NEWater 공장 4개"로 표기(2017 브로셔는 5개) → 수치는 "up to 40%"만 쓰고 공장 수는 언급하지 않기. #1은 비공식 사이트의 "17,251개" 수치는 사용하지 말고 행안부 "1만7천여 개"만 사용.
시리즈 묶음 제안: #1↔#2(한국 vs 스위스 대피소), #4↔#12(도쿄 vs 네덜란드 홍수 방어) 비교 카드 에피소드로 확장 가능.

## 5. 요약 결론
1. 지도형의 핵심 격차는 "그림 품질"보다 **움직임(정지 32% vs 0%)과 지도 질감(평면 채색 vs 위성+지형 음영)**, 그리고 **질문형 훅**. 셋 다 무료 도구로 해결 가능.
2. 3D 지형 비행은 three.js(무료)로 구현 가능, Google Earth Studio는 사용자 계정 로그인 필요라 선택 사항.
3. 반창곰은 본편에서 빼고 채널 아이덴티티(프로필·배지)로만.
4. 국가 시리즈는 지도형 중심으로 12개 후보 확보(지도형 7, 만화형 5).
