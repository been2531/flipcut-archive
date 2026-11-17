# 만화풍/애니메이션 정보 쇼츠 벤치마크 (2026-10-20 KST)

질문: 만화풍(2D, 캐릭터, 양식화된 애니메이션) 중에 Zack D. Films처럼 정보·호기심 쇼츠로 크게 성공한 채널이 있나?
방법: YouTube Data API v3(2026-10-20 스냅샷). 각 채널의 Shorts 전용 재생목록(UUSH…) 최근 30편의 조회수 중앙값. 화풍과 첫 장면은 썸네일과 0.2/1/2/6초 프레임, 음성은 자동 자막(orig)으로 확인. 원자료: `growth/cartoon/data.json`, `timeline.json`, `frames0.jpg`, `frames1.jpg`, 스크립트 `growth/cartoon/an.py`, `disc.py`, `disc2.py`, `tl.py`.
표기: **FACT** = API·프레임·자막으로 직접 확인. **INFERENCE** = 그걸 바탕으로 한 판단.
기준선(FACT): Zack D. Films 구독 2,930만, 최근 30편 중앙값 **963만**(10/14–10/19 업로드라 아직 오르는 중. 50편 기준 1,054만), 길이 중앙값 35초, 현지화 제목 21개, 영어 음성.

## 1. 결과 표: 정보·호기심형 만화/애니 채널 (최근 30편 Shorts 중앙값 순)
| # | 채널 | 구독 | 최근 30편 중앙값 (Zack 대비) | 화풍 | 음성 / 언어 / 현지화 제목 수 | 길이 중앙값 | 성장 (FACT) |
|---|---|---|---|---|---|---|---|
| 1 | Professor Of How https://www.youtube.com/@professorofhow | 1,600만 | **700.9만** (73%) | 양식화된 3D(AI 3D 느낌) + 지도/그래픽, 진행자 얼굴 원형 배지 | 힌디어 내레이션 / 1 | 86초 | 2017 개설. 사건·사고 "(3D)" 재구성 |
| 2 | GeoGlobeTales https://www.youtube.com/@geoglobetales | 206만 | **399.6만** (41%) | 위성지도 + 2D 컷아웃(고추 모양 칠레 등), 카메라 줌/팬 | 영어 내레이션 / 1 | 80초 | 2023-11 첫 업로드, 16일 만에 첫 100만. 최고 3,348만 |
| 3 | Kurzgesagt https://www.youtube.com/@kurzgesagt | 2,570만 | **136.8만** (14%) | 2D 플랫 벡터, 고유 캐릭터 | 영어 내레이션 / 1 (언어별 채널 따로) | 71초 | 2013 개설, 롱폼에서 넘어온 팬덤 |
| 4 | PolyAssets https://www.youtube.com/@polyassets | 36.2만 | **57.7만** (6%) | 로우폴리 3D(블렌더) 미니어처 | **말소리 없음**(음악 + 화면 글자) / 1 | 29초 | 2024-12 첫 업로드, 2025-02 첫 100만 |
| 5 | Dr. Healthcare https://www.youtube.com/@dr_healthcare1 | 102만 | **56.1만** (6%) | 2D 만화, **말하는 신체 부위**(이빨·장기에 얼굴) | 영어 캐릭터 대사(여러 목소리) / 8 | 53초 | **2025-09-16 첫 업로드, 4일째 934만 히트, 13개월 만에 100만 구독** |
| 6 | Sciencephile the AI https://www.youtube.com/@SciencephiletheAI | 111만 | 32.2만 (3%) | 2D 손그림풍, 원시인 캐릭터("for cavemen") | 영어(원시인 말투) / 12 | 56초 | 쇼츠 15편뿐, 최고 1,222만("Nukes for cavemen") |
| 7 | The Infographics Show https://www.youtube.com/@TheInfographicsShow | 1,550만 | 34.6만 (4%) | 2D 플랫 캐릭터 | 영어 / 21 | 52초 | 쇼츠는 2023–24 위주, 지금은 거의 안 올림 |
| 8 | minutephysics / MinuteEarth / TED-Ed | 599만 / 334만 / 2,300만 | 20.9만 / 12.5만 / 12.7만 | 2D 손그림·플랫 | 영어 / 1 | 44–67초 | 롱폼 강자, 쇼츠는 약함 |
| 9 | Health Manager https://www.youtube.com/@healthmanager11 | 75.7만 | 5.7만 (0.6%) | Dr. Healthcare와 같은 말하는 신체 만화 | 영어 대사 / 8 | 58초 | 2025-04 시작, 최고 1,010만(2025-08)→ 최근 중앙값 5.7만으로 하락 |
| 10 | **사물궁이 잡학지식** https://www.youtube.com/@사물궁이 | 156만 | **4.1만** | 단순한 2D 그림(흰 캐릭터) + 자막 | 한국어 내레이션 / 3 | 72초 | 2018 개설, 한국 대표 만화 상식 채널 |
| 11 | 모모리툰 https://www.youtube.com/@momoritoon | 1.03만 | 2.9만 | 2D 웹툰풍 상황극 + 상식 반전 | 한국어 대사 / 2 | 49초 | 2026-03 시작, 최고 23.8만 |
| 12 | 만화잡학소 https://www.youtube.com/@만화잡학소 | 0.95만 | 1.8만 | 2D 웹툰풍(곤충·인체 의인화) | 한국어 대사 / 2 | 47초 | 2026-04 시작, 256편 대량 업로드 |

참고로 걸러낸 채널(FACT): FactoHolic(중앙값 2,157만)은 실제 진행자 얼굴이 중심, Hoodie Guy(1,217만, 2025-05 개설)는 실사 진행자 + CG 동물 인터뷰, BlobbyClips(783만)는 마인크래프트 오락 콩트, DarDar(165만)는 실사 어린이물이라 "만화풍 정보"에서 뺐어요. Bright Side 쇼츠는 3.6만, Life Noggin은 2025-02 이후 쇼츠 중단(7,499), AumSum 8.2만.

## 2. 첫 1–2초 (FACT: 프레임과 자막)
- **Kurzgesagt** "The Deadliest Thing in Your Kitchen": 0.2초에 이미 캐릭터가 쓰러져 있고 큰 글자 "Something in Your Kitchen Killed You!". 결과(죽음)부터 보여 줌.
- **GeoGlobeTales** "Why Chile Is So Long": 0초 지구본 → 1초 칠레 줌 → 2초 칠레 자리에 빨간 고추가 끼워짐. 첫 말 "Let's take a look at Chile. Um, not this Chile, this Chile." 말장난 + 시각 개그.
- **Dr. Healthcare** "Chain … Hidden Tooth": 0초부터 얼굴 있는 이빨들이 놀라는 표정, 첫 대사 "Huh? Is that a tooth? How did it end up there?" → 2초 만에 "AH! STOP IT!" 비명. 의문문 + 고통 리액션.
- **Health Manager**: 막힌 장 속에 눈 달린 변이 끼어 있고 "WHAT'S BLOCKING the way?" 고함.
- **Sciencephile**: 원시인이 서 있고 제목 "Nukes for cavemen in 60 seconds" + "me explain big boom". 형식 자체가 훅.
- **Professor Of How**: 비행기 3D와 진행자 배지, 첫 문장이 사건 핵심("부기장이 기장을 칼로 찔렀다").
- **PolyAssets**: 체르노빌 미니어처 디오라마 + 연표 바. 말 없이 화면 글자와 음악만.
- **사물궁이**: 상단 고정 질문("수술실에서 방귀 뀌면 오염시키는 걸까?") + 첫 문장 "2001년 한 논문에 따르면…". 질문 제목이 훅이고 화면 움직임은 적음.
- **모모리툰/만화잡학소**: 상단 고정 제목 + 0초부터 인물이 대사를 하는 상황극(바퀴벌레 비명, 이사 장면).
공통점(INFERENCE): 2D든 3D든 잘되는 채널은 **0초에 사람 목소리가 나오고**, 첫 문장이 질문이나 사고 결과이며, 0초부터 화면이 움직여요. 성공한 채널 중 무음은 PolyAssets 하나뿐이고 그것도 Zack의 6% 수준이에요.

## 3. 반복 마스코트
- FACT: Sciencephile(원시인), Kurzgesagt(새·작은 인간 캐릭터), Dr. Healthcare / Health Manager(의인화된 장기, 주인공 "Hugh Jass"), 사물궁이(흰 캐릭터)는 반복 캐릭터를 써요. GeoGlobeTales·Professor Of How·PolyAssets는 마스코트가 없어요.
- INFERENCE: 마스코트가 조회수를 만든다기보다 **매 편 같은 "형식 약속"**(for cavemen in 60s, 장기가 투덜댐, 지도에 사물 끼워 넣기)이 핵심이에요. 반창곰은 이런 형식 장치의 주인공으로는 쓸 수 있어요.

## 4. 결론 (정직하게)
1. **만화풍으로 Zack 규모(중앙값 1천만)에 꾸준히 닿은 순수 2D 정보 채널은 이번 표본에 없어요(FACT).** 가장 가까운 2D는 GeoGlobeTales 400만(41%), 3D까지 넓히면 Professor Of How 701만(73%, 힌디어 시장). 다만 **한 편 단위 1천만~3천만 히트는 만화풍으로도 나와요**(GeoGlobeTales 3,348만, Sciencephile 1,222만, Health Manager 1,010만, Dr. Healthcare 934만).
2. **조건(INFERENCE, 위 사실 근거)**: ① 목소리 필수(내레이션이나 캐릭터 대사). ② 영어(또는 힌디어 같은 큰 언어권). 한국어 만화 상식은 156만 구독 사물궁이도 편당 4만 수준이 천장. ③ 전 세계 누구나 궁금한 주제(몸, 지도·국가, 역사, 위험한 사고). ④ 첫 문장이 질문이거나 사고 결과, 0초부터 움직임. ⑤ 길이 50–80초도 괜찮음(Zack 35초보다 김).
3. **위험(FACT)**: 말하는 신체 만화는 2025년에 빨리 컸지만 Health Manager는 최고 1,010만에서 최근 중앙값 5.7만으로 꺾였어요. 같은 템플릿 채널이 많아져 포화된 걸로 보여요(INFERENCE). Reddit r/ReelFarmer(2026-03)도 "말하는 음식·장기 AI 영상"을 돈 되는 유행으로 소개하고 있어요 https://www.reddit.com/r/ReelFarmer/comments/1rpyvb4/
4. **Grok 이미지 + Remotion(2D 모션)으로 가능한가(INFERENCE)**:
   - **가능, 저비용**: GeoGlobeTales형(지도 + 컷아웃 사물 + 줌·팬 + 영어 TTS)과 사물궁이/Sciencephile형(단순 그림 + 질문 제목 + 내레이션). 지도는 공개 지도 자료, 사물 컷아웃은 Grok 이미지 편당 5–8장, 움직임은 Remotion 줌·팬·튀어나옴으로 충분해요. "한국에서는 이렇다"를 지도에서 한국으로 줌인하는 장치와도 잘 맞아요.
   - **가능하지만 품질은 낮아짐**: Dr. Healthcare형 말하는 캐릭터. 캐릭터당 표정 3–6장(Grok)에 입 모양 교체·흔들림·말풍선(Remotion) + 여러 목소리 TTS로 흉내는 낼 수 있어요. 반창곰이나 의인화된 콘센트·멀티탭을 캐릭터로 쓸 수 있어요. 다만 원본처럼 프레임 단위 연기는 안 돼요.
   - **불가능에 가까움**: Kurzgesagt 수준의 디자인·모션(전문 팀 작업).
   - 주간 Grok 사용량 규칙상 편당 이미지 8장 안팎, 영상(I2V)은 0–1개가 현실적이에요. 캐릭터 시트를 한 번 만들어 재사용하면 줄일 수 있어요.
5. **FlipCut 적용 제안(INFERENCE)**: 지금 1순위안(영어 내레이션 + 자동 더빙 + 코리아 앵글)은 그대로 두고, 화풍만 "사실적 3D" 대신 **만화풍 2개를 같이 시험**하는 게 맞아요. A) 지도 줌인 + 2D 컷아웃 해설(GeoGlobeTales형), B) 말하는 사물·반창곰 대사극(Dr. Healthcare형). 둘 다 영어 음성이 들어가야 하고, 무음 + 자막 형식은 어떤 화풍이든 근거가 약해요.
