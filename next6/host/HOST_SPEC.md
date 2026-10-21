# FlipCut 고정 호스트 캐릭터 — HOST_SPEC (v1, 2026-10-20 KST)

목표: 에피소드마다 이미지 9장을 새로 뽑지 않고, **고정 호스트 1명 + 포즈/배경 라이브러리**를 재사용한다. 에피소드마다 새로 만드는 건 2–3장뿐이다.
스타일 기준: 잘 나온 귀여운 3D 말하는 사물(전기장판 991회, 마스크 479회/43시간), 가습기 HU 이미지.
공통 스타일: 흰 몸통, 큰 동그란 눈, 흰 장갑, 흰 운동화, 따뜻한 주황 조명과 파란 림라이트.
Studio AI 라벨: 만화 3D라서 **아니요** (기존 규칙 그대로).

## 1. 콘셉트
**"삐뽀" — 집 안 화재경보기(연기감지기) 캐릭터.**
- 집 안 안전 경고를 알리는 물건이라 FlipCut 주제(생활 안전, "그거 사실은…")와 바로 맞는다.
- 흰 몸통이라 검증된 스타일과 같다. 정수리의 **빨간 LED**가 자막의 빨간 [[키워드]]와 같은 브랜드 색이다.
- 원형 실루엣이라 작게 줄여도 알아보기 쉽다. 손에 소품을 쥐여 주면 어떤 주제든 진행할 수 있다.
- 역할: 진행자. 주제 사물은 소품이나 첫 프레임 반전 이미지로 따로 등장한다. 이렇게 하면 "사물이 말한다"는 검증된 감각을 유지한다.

이름 후보:
1. 삐뽀 (1순위: 경보음, 짧고 기억하기 쉬움)
2. 띵동이
3. 알리미
4. 플립이 (채널명 연결)
5. 경보리

대안 콘셉트 (만약 삐뽀가 1차 마스터 시트에서 어색하면): **"반짝이" 전구 캐릭터.**
- "아하!" 순간을 표현할 수 있다.
- 흰 유리 몸통에 빨간 필라멘트 포인트를 둔다.

## 2. 고정 특징 (모든 프롬프트·QC의 기준)
| 항목 | 고정값 |
|---|---|
| 실루엣 | 정면에서 보면 **완전한 원형 원반 몸통**(머리=몸통). 두께는 지름의 0.35배이고 앞면이 살짝 돔처럼 볼록하다. 테두리를 따라 얇은 통풍 홈 링 1줄이 있다. 12시 방향 테두리 위에 작은 빨간 LED 돔이 있다. |
| 비율 (몸통 지름 D=1) | 다리 0.45D, 운동화 높이 0.15D, 전체 키 약 1.6D. 팔은 어깨(3시·9시 방향 테두리)에서 나오는 가는 막대 팔이고 길이는 0.6D. 장갑 지름은 0.22D. |
| 몸통색 | #F4F5F7 (그림자 #C9CED6) |
| 통풍 홈 링 | #A9B0BA |
| LED | #FF3B30 (글로우 #FF6A5E). 항상 켜져 있다. |
| 팔·다리 | 다크 네이비 #1E2A44 |
| 장갑 | 흰색 #FFFFFF, 손가락 4개 만화 장갑 |
| 운동화 | 흰색 #FFFFFF. 밑창 #D9DDE3. **빨간 신발끈 #FF3B30**. |
| 눈 | 원반 위쪽 1/3에 있는 큰 원형 눈 2개(각각 0.2D, 간격 0.08D). 흰자 #FFFFFF, 동공 #1A1A1A, 하이라이트 점 1개. 눈썹은 짧고 굵은 #3B3F47 캡슐. |
| 입 | 원반 중앙보다 약간 아래. 단순한 반원 입: 안쪽 #3A1F25, 혀 #E8606A. 이빨 없음. |
| 금지 | 글자, 숫자, 로고, 코, 귀, 머리카락, 옷, 3개 이상의 색 포인트, 실사 질감 |

## 3. 일관성 방법
1. **마스터 시트 1장**을 만든다.
   - 구성: 정면, 3/4, 옆, 뒤 턴어라운드와 표정 4개(기본, 놀람, 웃음, 걱정).
   - 배경: 단색 #E6E8EC.
   - 최대 4–6번 뽑아서 가장 좋은 1장을 `host/master/MASTER.png`로 고정한다. 이후로는 바꾸지 않는다.
2. 모든 포즈와 표정은 **grok.com Imagine (Image 2.0)에서 MASTER.png를 참조 이미지로 첨부**해서 만든다.
   - 참조 이미지는 최대 5장까지 넣을 수 있다. MASTER와 승인된 포즈 1–2장을 같이 넣으면 일관성이 더 좋아진다.
   - 비율: 9:16, 2K.
3. 포즈 배경은 **단색 #E6E8EC + 부드러운 스튜디오 조명**(바닥 그림자는 약하게)으로 한다.
   - 이유 1: 배경 제거가 깨끗하다.
   - 이유 2: 장면 조명은 Remotion에서 배경별 색 보정과 그림자로 맞춘다.
4. 학습된 교훈: Grok Imagine은 참조 이미지의 구도를 그대로 따라가는 경향이 있다. 그래서 프롬프트마다 **카메라 높이와 몸 방향을 명시**한다.
5. **QC (나란히 비교)**
   - `host/tools/qc_side.py`(만들 예정, 아래 계획 참조): MASTER 정면과 새 포즈를 같은 높이로 맞춰 붙인 비교 시트를 만든다.
   - 체크리스트:
     - [ ] 원형 실루엣 (타원으로 찌그러지지 않음)
     - [ ] LED 1개, 12시 방향
     - [ ] 통풍 링 1줄
     - [ ] 눈 크기와 위치
     - [ ] 입 형태
     - [ ] 팔·다리 네이비색
     - [ ] 장갑 손가락 4개
     - [ ] 빨간 끈 운동화
     - [ ] 글자·숫자 없음
     - [ ] 손 모양 깨짐 없음
   - 한 항목이라도 실패하면 다시 뽑는다. 실패본은 `_failN` 접미사로 보관한다 (기존 관례).
6. 라이브러리 파일 규칙:
   - `host/poses/raw/Pxx.png`: 원본
   - `host/poses/cut/Pxx.png`: RGBA 컷아웃
   - `host/poses/anchors.json`: 포즈별 앵커 (눈 박스 2개, 입 중심·폭, 발 기준점, 손 소품 슬롯 좌표·회전)

## 4. 포즈·표정 라이브러리 (30개)
'용도'는 대본 큐 역할에 맞춘 것이다. 큐 역할: 훅, 경고, 오답, 정답, 설명, 숫자, 팁, CTA.
| ID | 포즈/표정 | 용도 |
|---|---|---|
| P01 | 정면 기본 서기, 살짝 미소 | 기본, 설명 |
| P02 | 깜짝 놀람: 두 손을 볼에, 눈 크게, 입 O | 훅, 반전 |
| P03 | 오른손 검지로 화면 오른쪽 위 가리키기 | 설명 (소품 가리키기) |
| P04 | 왼손 검지로 화면 왼쪽 가리키기 | 설명 (반대쪽) |
| P05 | 아래 가리키기 (두 손) | CTA (구독/댓글 쪽) |
| P06 | 두 팔로 X자, 단호한 표정 | 오답, 금지 |
| P07 | 두 팔로 O자 (머리 위 원) | 정답 |
| P08 | 엄지척, 윙크 | 정답, 팁 |
| P09 | 생각 중: 턱에 손, 눈 위로 | 질문 |
| P10 | 빈 경고 표지판(빨간 테두리 빈 삼각판)을 두 손으로 들기 | 경고 (글자는 Remotion에서 얹지 않음, 아이콘만 가능) |
| P11 | 빈 둥근 소품판을 오른손에 들고 내밀기 | 소품 슬롯 (주제 사물 붙이기) |
| P12 | 두 손바닥 위로 내밀기 (빈 손, 위에 소품 올릴 자리) | 소품 슬롯 |
| P13 | 얼굴 손바닥(facepalm) | 흔한 실수 |
| P14 | 달리기 (옆 3/4, 한쪽 다리 들림) | 전환, 긴급 |
| P15 | 잠자기: 눈 감고 기울어짐, 작은 침방울 없음 | 밤·수면 주제 |
| P16 | 걱정: 눈썹 처짐, 두 손 모음 | 위험 설명 |
| P17 | 무서워서 떨기: 몸 움츠림, 땀방울 1개 | 위험 강조 |
| P18 | 크게 웃기: 두 팔 벌림 | 해결, 엔딩 |
| P19 | 손가락 1개 펴기 (하나!) | 숫자, 순서 |
| P20 | 손가락 2개 펴기 | 숫자, 순서 |
| P21 | 손가락 3개 펴기 | 숫자, 순서 |
| P22 | 쉿 (검지 입에) | 비밀 팁 |
| P23 | 돋보기 들고 들여다보기 | 확인, 점검 |
| P24 | 손 귀에 대고 듣기 | 소리, 경고음 |
| P25 | 땀 닦기, 안도 | "다행히" |
| P26 | 화남: 주먹 쥐고 볼 부풂, LED 더 밝게 | 강한 경고 |
| P27 | 앉아서 설명 (바닥에 앉음, 정면) | 차분한 설명 |
| P28 | 뒤돌아보며 놀람 (3/4 뒤) | 반전 |
| P29 | 손 흔들기 인사 | 오프닝 대안, 엔딩 |
| P30 | 경례 + 자신감 표정 | 마무리 팁 |
변형 규칙:
- 좌우 반전은 Remotion에서 `scaleX(-1)`로 한다. LED와 얼굴이 대칭이라 안전하다. 다만 P19–P21처럼 손가락 방향이 중요한 포즈는 확인한다.
- 같은 포즈에 표정만 다른 게 필요하면 입은 Remotion 입 오버레이로 바꾼다 (5장 참조).

## 5. 배경 라이브러리 (10개, 9:16, 글자 없음, 사람 없음)
공통 조건:
- 아래쪽 45%의 가운데를 비워 둔다 (호스트가 설 자리, 바닥이 보이게).
- 얕은 심도. 위쪽 1/3은 조금 어둡게 (타이틀 바와 자막 가독성).
- 시그니처 조명: 따뜻한 주황 실내등 + 파란 림/창문빛. 밝은 장소는 강도만 낮춘다.

| ID | 장소 | 메모 |
|---|---|---|
| B01 | 부엌 | 가스레인지, 싱크대, 저녁, 주황 펜던트등 |
| B02 | 침실 | 침대와 협탁 램프, 밤, 파란 창문 |
| B03 | 욕실 | 흰 타일, 거울에 김 서림, 차가운 조명 + 따뜻한 전구 1개 |
| B04 | 거실 | 소파, 러그, 플로어 램프, 밤 |
| B05 | 겨울 거리 | 눈 오는 골목, 가로등 주황빛, 파란 저녁 하늘. 간판 글자 없음 |
| B06 | 자동차 안 | 운전석에서 본 대시보드, 밤, 계기판 빛 (숫자 없음) |
| B07 | 사무실 | 책상, 모니터(화면은 추상적인 파란 빛), 저녁 |
| B08 | 편의점 | 진열대, 냉장고 불빛. 상품 라벨 글자 없음 |
| B09 | 병원 로비 | 대기 의자, 부드러운 흰빛. 안내판 글자 없음 |
| B10 | 밤의 방 (시그니처) | 전기장판, 가습기 컷과 같은 어두운 방, 주황 램프 + 파란 림 |

## 6. grok.com Imagine 프롬프트 (그대로 복사해서 사용)
설정: Image 2.0, 비율 9:16, 2K. Higgsfield는 종료 예정이라 사용하지 않는다.

### 6.1 마스터 시트 (참조 이미지 없음)
```
Character design reference sheet of ONE original cute 3D cartoon mascot, Pixar-like soft 3D render, on a plain flat light grey background (#E6E8EC), soft even studio light, no text, no numbers, no logos.
The mascot is a household smoke detector come to life: a perfectly round disc-shaped white body (#F4F5F7) that is both head and body, slightly domed front face, thickness about one third of its diameter, one thin grey vent groove ring (#A9B0BA) around the rim, and one small glowing red LED dome (#FF3B30) on top of the rim at 12 o'clock.
Big round cartoon eyes in the upper third of the disc (white sclera, black pupils, one white highlight), short thick dark grey eyebrows, a simple half-moon open mouth below centre with a dark interior and pink tongue, no nose, no ears, no hair.
Thin dark navy (#1E2A44) noodle arms from the 3 and 9 o'clock rim with white four-finger cartoon gloves, short dark navy legs, white sneakers with red laces and light grey soles. Total height about 1.6 times the disc diameter.
Layout: top row = full-body turnaround (front, three-quarter, side, back) standing on the same floor line, same scale; bottom row = four head close-ups showing neutral smile, surprised, laughing, worried. Clean spacing between views.
```

### 6.2 포즈 공통 블록 (MASTER.png 첨부, 9:16)
```
Use the attached reference sheet. Same exact character: perfectly round white disc body, one red LED on top at 12 o'clock, one grey vent ring, big round eyes in the upper third, simple half-moon mouth, thin dark navy arms and legs, white four-finger gloves, white sneakers with red laces. Keep its proportions and colours exactly; do not add clothes, text, numbers or extra details.
Single full-body character, centered, whole body visible with feet at about 88% of image height, character fills about 60% of the image height, on a plain flat light grey background (#E6E8EC), soft studio light with a subtle cool blue rim light from the right, soft contact shadow only. Pixar-like soft 3D render, 9:16.
Camera: {CAMERA}. Pose: {POSE}.
```
`{CAMERA}` 기본값: `eye level, straight-on front view`. 변형: `slightly low angle, three-quarter view facing left` 같은 식.

### 6.3 포즈별 {POSE} 문구
| ID | {POSE} |
|---|---|
| P01 | standing relaxed, arms slightly out, gentle closed-mouth smile |
| P02 | shocked, both gloved hands on its cheeks, eyes very wide, mouth a small round O, body leaning back |
| P03 | pointing with its right index finger up and to the upper right of the frame, looking that way, confident smile |
| P04 | pointing with its left index finger to the left of the frame, looking that way, explaining expression |
| P05 | pointing down with both index fingers, cheerful open-mouth smile, slight bow |
| P06 | arms crossed in a big X shape in front of its body, firm serious frown |
| P07 | both arms making a big circle above its head, happy closed eyes |
| P08 | thumbs up with right hand, winking, confident grin |
| P09 | thinking, right glove on its chin, eyes looking up, mouth to one side |
| P10 | holding with both hands a blank triangular warning sign with a red border and nothing printed on it, worried eyebrows |
| P11 | holding out with its right hand a blank flat round white display board toward the viewer, nothing on it, friendly smile |
| P12 | both palms open facing up in front of its chest as if presenting something, nothing in its hands, eager smile |
| P13 | facepalm, right glove covering its eyes, slumped, mouth flat |
| P14 | running fast to the right, three-quarter side view, one leg lifted, arms swinging, determined face |
| P15 | sleeping while standing, eyes closed, body tilted to one side, small relaxed smile |
| P16 | worried, eyebrows tilted up, both gloves clasped in front of its body |
| P17 | scared and trembling, body hunched, one small sweat drop on the rim, eyes wide |
| P18 | laughing big with both arms spread wide, eyes squeezed happily |
| P19 | holding up one index finger, eyebrows raised, mouth open as if saying "one" |
| P20 | holding up two fingers (peace sign) toward the viewer, explaining face |
| P21 | holding up three fingers toward the viewer, explaining face |
| P22 | index finger in front of its mouth making a shush gesture, playful eyes |
| P23 | holding a simple magnifying glass up to one eye, curious face |
| P24 | one glove cupped behind the side of its body as if listening, eyes to the side |
| P25 | wiping its forehead with the back of a glove, relieved smile |
| P26 | angry, fists clenched at its sides, puffed cheeks, the red LED glowing brighter |
| P27 | sitting on the floor with legs stretched forward, hands on knees, calm explaining smile |
| P28 | seen from three-quarter back, turning its face over its shoulder toward the viewer, surprised |
| P29 | waving hello with its right hand, big friendly smile |
| P30 | saluting with its right hand, confident proud smile |

### 6.4 배경 공통 블록 (참조 이미지 없음, 9:16)
```
Empty interior/exterior background plate for a cute 3D animated short, Pixar-like soft 3D render style, vertical 9:16. {PLACE}. No people, no characters, no text, no letters, no numbers, no logos, no signs with writing. Keep the lower-centre 45% of the frame open with visible floor where a small character can stand. Shallow depth of field, slightly darker top third. Lighting: warm orange practical lamp light mixed with cool blue rim/window light, cozy cinematic mood.
```
| ID | {PLACE} |
|---|---|
| B01 | a cozy home kitchen at evening with a gas stove and sink on the sides, warm orange pendant lamp |
| B02 | a bedroom at night with a bed on the right and a bedside lamp, blue moonlight through the window |
| B03 | a small bathroom with white tiles, a steamy mirror, cool light plus one warm bulb |
| B04 | a living room at night with a sofa, a rug and a floor lamp |
| B05 | a narrow snowy residential alley at blue dusk, warm orange street lamps, falling snow, shop fronts with no readable signs |
| B06 | inside a car at night seen from the driver seat, dashboard glow without any digits, rain on the windshield |
| B07 | an office desk area in the evening, monitor showing only abstract soft blue light, desk lamp |
| B08 | a convenience store aisle with shelves and glowing drink fridges, products without readable labels |
| B09 | a hospital lobby with rows of waiting chairs and soft white light, signs without writing |
| B10 | a dark cozy room at night with a warm orange table lamp on the left and blue rim light from a window on the right (same mood as our electric blanket and humidifier episodes) |

### 6.5 에피소드마다 새로 만드는 이미지 (2–3장)
- **E0 첫 프레임 반전** (Rule A: 글자 없는 시각적 반전)
  - 기존 talking-object 템플릿(`/workspace/next6/image_prompt_template.md`)을 그대로 쓴다.
  - 주제 사물이 말하는 캐릭터로 나오는 컷이다. 호스트를 같이 넣을 때만 MASTER를 참조로 첨부한다.
- **E1 주제 사물 소품**
  - 프롬프트: `{OBJECT}, cute 3D cartoon style, single object, centered, plain flat light grey background (#E6E8EC), soft studio light, no text, 1:1`
  - 컷아웃해서 소품 슬롯(P11/P12의 손이나 화면 옆)에 넣는다.
- **E2 (선택) 주제 장면**
  - 라이브러리에 없는 장소만 새로 만든다. 6.4 배경 블록을 쓴다.

## 7. 배경 제거 (박스에서 검증 완료, 10/20 KST)
- 설치: `/workspace/venv-rembg` (rembg 2.0.85, onnxruntime 1.31.0 CPU). 모델 캐시: `~/.rembg/models/`.
- 도구: `/workspace/next6/host/tools/cutout.py IN.png ... --out DIR`
  - 출력: RGBA PNG (알파 bbox에 2% 여백으로 트림)와 `_qc.jpg` (마젠타 배경과 다크 네이비 배경 비교본).
  - 기본 처리: 마스크 2px 수축(erode), 1.5px 페더.
- 테스트 결과: HU1(김 + 어두운 방)과 HU5(거품 구름 + 세제통)에 실행. 2장에 5.5초, 1440px 기준 약 3–4초/장.
  - **isnet-general-use: 깨끗함.** 팔, 다리, 장갑, 운동화, 투명 물통까지 유지됨. 수증기 기둥은 제거됨 (호스트에는 오히려 좋음).
  - u2net: **다리와 팔 일부가 잘림.** 사용 금지.
  - birefnet-general-lite: 박스 메모리(15.6GB)가 부족해서 프로세스가 강제 종료됨. 사용 금지.
  - 결과 파일:
    - `host/rembg_test/compare_HU1.jpg` (원본 | isnet | u2net)
    - `host/rembg_test/tool_out/HU1.png`, `HU5.png`, `*_qc.jpg`
- 단색 #E6E8EC 배경으로 뽑은 포즈는 이보다 더 깨끗하게 분리될 것으로 예상한다. 팔과 몸 사이 틈은 QC 시트로 확인한다.
