# 레퍼런스 채널 쇼츠 — 고정 댓글·쇼츠 탭 썸네일 실측

실측 시각 2026-11-18 19:20~20:30 (KST)

**요약**
- 고정 댓글: 레퍼런스 27개 채널 **118편 중 10편(8.5%)** 에만 있다. 6개 채널이 쓰고, 21개 채널은 0건.
- 고정 내용은 4가지로만 갈린다 — ① 채널 본인 "다음 편 링크+구독" ② 채널 본인 "원본/출처 링크" ③ 채널 본인 "시청자에게 던지는 질문" ④ 시청자 댓글(밈)을 채널이 골라 고정.
- 쇼츠 탭 썸네일: 15개 채널 **59편 실측**. **영상 정지 프레임이 기본값**이고, 큰 제목 텍스트가 박힌 썸네일은 sprouts(4/4)·kurzgesagt(1/4) 두 채널뿐. 별도 이미지(영상 프레임이 아닌 자산)를 쓰는 채널은 CleoAbram(5/5)·HalfAsInteresting(1/3)다.
- **주의: 기존에 저장된 `downloads/ref_styles/*/thumb_*.jpg`(hq1·hq2·hq3·maxresdefault)는 쇼츠 탭 실물이 아니다.** 화소 비교에서 탭 이미지와 MAE 45~132로 전부 불일치.

데이터: `work/format_research/probe/comments.json`(122편 댓글 판정), `probe/confirmed_served.json`·`probe/extra_served.json`(탭 썸네일로 실제 내려온 파일), 증거 이미지 `work/format_research/audit/served_1.png`·`served_2.png`·`served_3.png`(탭 실물 59장), `audit/ce_shorts_tab.png`, `audit/kurzgesagt_t0_frame.png`

---

## 1. 고정 댓글 — 27개 레퍼런스 채널 118편

| 채널 | 구독자 | 확인 편수 | 고정 있는 편 | 고정 내용 |
|---|---|---|---|---|
| Zack D. Films | 2,970만 | 5 | 0 | — |
| TheOdd1sOut | 2,090만 | 5 | 0 | — |
| Kurzgesagt | 2,580만 | 5 | 0 | — |
| TED-Ed | 2,300만 | 5 | 0 | — |
| Vox | 1,270만 | 5 | 0 | — |
| WhatIF江湖述士 | 3,450 | 2 | 0 | — |
| Cleo Abram | 897만 | 5 | **3** | 본인 댓글: "다음 편이 쇼츠 하단에 링크돼 있다, 제목은 ○○, 구독해달라" (♥96·161·238) |
| Johnny Harris | 802만 | 5 | 0 | — |
| Domics | 715만 | 5 | 0 | — |
| minutephysics | 599만 | 5 | 0 | — |
| Practical Engineering | 485만 | 5 | 0 | — |
| Casually Explained | 422만 | 5 | 0 | — |
| Ice Cream Sandwich | 384만 | 3 | 0 | — |
| MinuteEarth | 334만 | 5 | 0 | — |
| Half as Interesting | 295만 | 3 | 0 | — |
| PolyMatter | 193만 | 1 | **1** | 본인 댓글: "Watch Why Target Failed in Canada: youtu.be/DSGVlnFtSoo" (♥91) |
| Sprouts | 195만 | 5 | 0 | — |
| MetaBallStudios | 198만 | 4 | 0 | — |
| Productive Peter | 53.1만 | 5 | **2** | 본인 댓글: "📺 Source: youtu.be/aU9-oiO-Q6o" (2편 동일) |
| Tapakapa | 26.5만 | 5 | 0 | — |
| Revers Hub | 12.2만 | 5 | 0 | — |
| Nobody Gets In | 7.0만 | 3 | **2** | 본인 댓글 질문: "Would you have swum straight back to the beach?"(♥6) / "Did you know about the knob? Be honest."(♥11) |
| Yellow Dude Shorts | 6.5만 | 5 | 0 | — |
| Globaldata | 4.9만 | 5 | 0 | — |
| Mind Known | 2.35만 | 5 | 0 | — |
| Stick to it! | 3 | 2 | **1** | 본인 댓글 CTA: "Let me know if you want more of these videos down in the comments" (♥1) |
| GeoGlobeTales | 209만 | 5 | **1** | 시청자 @crazycodyscomedycorner의 시간대 농담을 채널이 고정 (♥83) |
| **합계** | | **118** | **10** | 채널 6곳 |

- 댓글이 아예 0개인 편이 12편(주로 소규모 채널: MindKnown 3/5, ProductivePeter 2/5, GlobalData 5/5, yellowdudeshorts 1/5, STICKTOIT 1/2). 이 편들은 고정 댓글을 달 대상이 없다.
- 고정 판정: 영상 댓글 응답(YouTube InnerTube `next`)의 `commentViewModel.pinnedText` 필드 유무. **브라우저 실제 화면 4건과 대조 일치** — ① CleoAbram `Jt7gjSnGWvM`: "@CleoAbram님이 고정함" ② GeoGlobeTales `v2SCcxmWckI`: "@GeoGlobeTales님이 고정함" ③ NobodyGetsIn `HffN3n7vUYw`: "@NobodyGetsIn님이 고정함" + "Would you have swum straight back to the beach?" ④ ZackDFilms `vYaxCK7BJyY`: 678개 댓글에 고정 표시 없음.
- 표본: 영상당 첫 페이지(상위 댓글 20개). 고정 댓글은 항상 첫 페이지 최상단에 붙으므로 "없음" 판정에는 영향이 없다.

### 고정 10건 전문

| 채널 | 영상 | 고정한 주체 | 고정 댓글 |
|---|---|---|---|
| Cleo Abram | `Jt7gjSnGWvM` The Biggest Asteroid That Ever Hit Earth | @CleoAbram 본인 | "If you're looking for the next video, we've linked it at the bottom of the short. It's titled: 'This Asteroid Might Hit The Moon (really).' Subscribe for more optimistic science and tech videos." |
| Cleo Abram | `lG4atCDzv0E` There's Something Weird Inside Mars | @CleoAbram 본인 | "…next video… 'Why Are These Mysterious Tubes on Mars?' Subscribe for more optimistic science and tech videos." |
| Cleo Abram | `yXJFIm-VBVU` How Quiet Are the World's Quietest Rooms? | @CleoAbram 본인 | "…next video… 'They Found Something In King Tut's Tomb.' Subscribe…" |
| PolyMatter | `3KEi3lUXVoU` This is Not Target | @PolyMatter 본인 | "Watch Why Target Failed in Canada: https://youtu.be/DSGVlnFtSoo" |
| Productive Peter | `NrX2IDx-3Xc` Why your relationships matter more than cholesterol | @ProductivePeter 본인 | "📺 Source: https://youtu.be/aU9-oiO-Q6o" |
| Productive Peter | `Agx18Dgykzk` Relationships are not a destination… | @ProductivePeter 본인 | "📺 Source: https://youtu.be/aU9-oiO-Q6o" |
| Nobody Gets In | `HffN3n7vUYw` Caught in a Rip Current. Which Way Do You Swim? | @NobodyGetsIn 본인 | "Would you have swum straight back to the beach?" |
| Nobody Gets In | `ZdMMrXDOJi0` What Happens If You Get Locked in a Freezer? | @NobodyGetsIn 본인 | "Did you know about the knob? Be honest." |
| Stick to it! | `dMD9F7tArr8` Asmr Posca Marker edition | @sticktoit 본인 | "Let me know if you want more of these videos down in the comments section below!! 👇" |
| GeoGlobeTales | `v2SCcxmWckI` Why Time Zones Got So Weird | **시청자** @crazycodyscomedycorner (채널이 고정) | "Living 18 miles away from the Canadian border I've learned to convert kilometers to miles, Celsius to fahrenheit, dollar exchange and now I have to convert time… 😂😂😂" |

---

## 2. 쇼츠 탭 썸네일 — 15개 채널 59편

쇼츠 탭 `/shorts` 격자의 `<img>`가 실제로 받아오는 파일을 채널 페이지 DOM에서 직접 읽었다(`i.ytimg.com/vi/{영상ID}/{파일}.jpg`).

| 채널 | 확인 편수 | 탭이 내려준 이미지 | 썸네일 형태 (이미지 판독) | 큰 제목 텍스트 |
|---|---|---|---|---|
| Casually Explained | 5 | 자동 프레임 `oar2`·`oar3` | 본편 프레임. 상단 "Casually Explained: Cycling" 시리즈 라벨 + 하단 자막 한 줄 | 0/5 |
| minutephysics | 4 | 자동 프레임 `oar2`·`oar3` | 노트 위 손그림(화산·태양·공장·포털 도해). "Option #2" 같은 손글씨 라벨만 | 0/4 |
| MinuteEarth | 4 | 자동 프레임 `oar1`·`oar2`·`oar3` | 애니 장면 또는 실사 프레임. 삽입 텍스트 "1973" 수준 | 0/4 |
| **Sprouts** | 4 | 자동 프레임 `oardefault` | **만화 패널 위 굵은 제목**("Anchoring Bias", "Bipolar Disorder", "Optical Illusion", "Maternal Mental Stress") + 하단 "sprouts" 로고 | **4/4** |
| Tapakapa | 4 | `oar1`·`oardefault` | 단색 배경 그래픽(무게추 "1 lb", 국기, "BHARAT ARMY", "3"). 텍스트는 그래픽 요소 | 0/4 |
| Domics | 4 | `sardefault`(1편)·`oar2`·`oar3`·`oardefault` | 본편 애니 프레임 + 대사 자막. `CYzqXFtj5mU`만 별도 이미지(458×814, "Is this funny?" 표정) | 0/4 |
| Ice Cream Sandwich | 2 | `oardefault`·`oar1` | 카툰 프레임, 텍스트 없음 | 0/2 |
| Practical Engineering | 4 | 자동 프레임 `oar1`·`oar2`·`oar3` | 상·하 분할(상단 현장 클립, 하단 Grady 상반신) 3편 + 얼굴 클로즈업 1편("3 Million!") | 0/4 |
| Kurzgesagt | 4 | 자동 프레임 `oar1`·`oar2`·`oar3` | **1편만 큰 제목 타이틀 카드**("Can YOU Cool Down Your Room with a Fridge?"), 3편은 일러스트 장면 + 작은 라벨 | **1/4** |
| Zack D. Films | 4 | 자동 프레임 `oar1`·`oar3` | 3D 장면 프레임 + 하단 자막 한 줄("were human bones", "children", "pull it open") | 0/4 |
| **Cleo Abram** | 5 | **별도 이미지 `sardefault`**(1778×3160) | 인물 없는 토픽 비주얼(지구+소행성, 토성 고리, 화성 단면, 나선계단, 미로). 자동 프레임(`oar1~3`: 말하는 얼굴/그래픽)과 화소차 MAE 86~104 | 0/5 |
| GeoGlobeTales | 4 | 자동 프레임 `oardefault` | 지도 프레임 + 국가 색 강조 + 작은 캡션("exactly thrilled", "and governors", "now you know") | 0/4 |
| TheOdd1sOut | 5 | 자동 프레임 `oar1`·`oar2`·`oar3` | 카툰 장면 프레임, 텍스트 없음 | 0/5 |
| Half as Interesting | 3 | `oar2`·`oar3`·**`hq720_1`(1280×720)** | 2편은 장면 프레임(팝타르트+성조기, Blink-182 사진), **1편(`AI6GZpyCs2M`)은 16:9 가로 이미지에 "It's your Vault" 텍스트**가 박혀 세로 칸에 레터박스로 들어감 | 0/2 (1편은 가로 커스텀) |
| Johnny Harris | 3 | 자동 프레임 `oardefault` | 실사 촬영 프레임 + 하단 자막 한 줄 | 0/3 |

### 확인된 사실

1. **쇼츠 탭 썸네일의 기본값은 영상에서 뽑은 정지 프레임이다.** 확인한 15개 채널 중 13개는 전 편이 `oar1`·`oar2`·`oar3`(YouTube가 제안하는 프레임 3종) 또는 그 크기 변형(`oardefault`)이고, Half as Interesting도 3편 중 2편이 그렇다. `oardefault`가 자동 프레임과 같은 화면이라는 것은 화소 비교로 확인(sprouts `34fg8wBFsHI`: `oardefault` ↔ `oar1` MAE 1.0).
2. **큰 제목 텍스트가 박힌 썸네일은 Sprouts(4/4)와 Kurzgesagt(1/4)뿐.** 두 채널 모두 영상 오프닝 자체가 텍스트 카드라서 그 프레임이 탭에 걸린다(kurzgesagt `NKeZ_HRk_O8`은 재생 0초 화면이 `oar1`과 같음을 브라우저로 확인 — `audit/kurzgesagt_t0_frame.png`). 나머지 채널은 제목 텍스트 없는 장면·인물 프레임이다.
3. **영상 프레임이 아닌 별도 이미지를 탭 썸네일로 쓰는 채널이 있다.** CleoAbram 5/5는 1778×3160 고해상 토픽 이미지로 자동 프레임 3종과 화소차가 크게 다르다(MAE 86~104). HalfAsInteresting `AI6GZpyCs2M`은 1280×720 가로 이미지에 문구가 박혀 있다. YouTube는 2026-07부터 검증 계정에 쇼츠 커스텀 썸네일 업로드를 허용했고(YouTube 고객센터·보도 확인), `oar1~3`은 "제안 프레임"이다.
   → **다만 이 별도 이미지가 업로드한 커스텀 썸네일인지, 앱에서 따로 고른 프레임인지는 확정하지 못했다(미확인).**
4. **탭이 어느 프레임을 쓰는지는 영상마다 다르다.** 같은 채널에서도 `oar1`/`oar2`/`oar3`가 갈린다(예: Casually Explained `iX8MCEOJUgA`=`oar2`, `LW04hYyLCuQ`=`oar3`). 서버 HTML이 알려주는 후보와 브라우저가 실제로 그리는 파일이 12편 중 2편에서 달랐으므로, "탭에 뜨는 프레임"은 브라우저 DOM 실측으로만 확정된다.
5. **기존 저장 썸네일 파일은 탭 실물과 다르다.** `downloads/ref_styles/*/thumb_*.jpg`(hq1·hq2·hq3·maxresdefault)와 같은 영상의 탭 이미지는 화소차 MAE 45~132로 전부 불일치. 그 파일들은 16:9 보조 렌더이고 탭은 9:16 정지 이미지다. **썸네일 근거로 그 파일들을 쓰면 틀린다.**

### 함정 하나 — `@practicalengineering`은 다른 채널

핸들 `@practicalengineering`은 **"Practical Engineering Australia"**(구독 218명)라는 별개 채널이다. 그 쇼츠 탭의 4편은 실제 업로더가 `@Standing-Wave`이고 **4편 모두 댓글 0개**다. 레퍼런스는 `@PracticalEngineeringChannel`(구독 485만, Grady Hillhouse)이고 위 표는 그쪽 기준이다.

---

## 3. 남은 미확인

- CleoAbram·Domics·HalfAsInteresting의 "영상 프레임이 아닌 이미지"가 **업로드한 커스텀 썸네일인지, 앱에서 고른 프레임인지** 확정 못 함.
- 쇼츠 탭 썸네일은 15개 채널 59편만 실측했다. 나머지 12개 채널(TED-Ed·PolyMatter·MetaBallStudios·ReversHub·Nobody Gets In·WhatIF·Vox·Yellow Dude Shorts·Mind Known·Productive Peter·Globaldata·Stick to it!)은 댓글만 실측했고 썸네일 파일명은 읽지 않았다.
- 채널별 표본은 최신 5편(보유 편수가 적은 채널은 전수). 채널 전체로 넓히면 고정 댓글 비율은 달라질 수 있다.
- 모바일 앱 쇼츠 탭 썸네일은 확인하지 않았다(웹 채널 탭 기준).

---

## 부록 — 쇼츠 탭 썸네일 파일 59편

| 채널 | 영상 ID | 파일 |
|---|---|---|
| Casually Explained | iX8MCEOJUgA / LW04hYyLCuQ / -jXUOsVlS0s / K9pmErnC8-4 / Gb8UkejFaF8 | oar2 / oar3 / oar3 / oar3 / oar3 |
| minutephysics | YBKuWCA5pug / 31kyER-8dak / bU9xvXyWrdk / XYfv0T2k4h8 | oar3 / oar2 / oar2 / oar3 |
| MinuteEarth | 0S6dgC3J7Do / PwZdtsIbXps / EVGE1Mu9PTQ / 1bjkZYmQefA | oar1 / oar2 / oar3 / oar1 |
| Sprouts | 34fg8wBFsHI / 7nPvR8BnwXY / -yYKSiNuG5A / 6LgGqNuzvAs | oardefault ×4 |
| Tapakapa | blYZpFO53k8 / 6ku3shA2CA0 / oNzSROVYpXk / p8XZL3Bvc-c | oar1 / oardefault ×3 |
| Domics | CYzqXFtj5mU / OHxtY1mn1vI / MuQ_bsHlPMc / OXlnzhlOWpg | sardefault / oar2 / oar3 / oardefault |
| Ice Cream Sandwich | 1JNJdwZMLJ0 / AVOutzgkN3s | oardefault / oar1 |
| Practical Engineering | oEV3FYaRULQ / 3GUpquh6ctc / CTX8BKeoey0 / MJt1fOLuaZc | oar1 / oar3 / oar1 / oar2 |
| Kurzgesagt | NKeZ_HRk_O8 / Y1vEGsnNYek / KBfIo9sZbC4 / 35No369rmq0 | oar1(제목 카드) / oar3 / oar2 / oar3 |
| Zack D. Films | vYaxCK7BJyY / X4HlBBPM6l0 / Ov5Wsh_ZuoI / ALeCVSLvwL8 | oar3 / oar3 / oar1 / oar3 |
| Cleo Abram | Jt7gjSnGWvM / rkPSB5WjL5o / lG4atCDzv0E / yXJFIm-VBVU / kCD532ylVGc | sardefault ×5 |
| GeoGlobeTales | X4xOSvcREyI / ZwZo-3ZLbA4 / v2SCcxmWckI / fkAESEp1ZiA | oardefault ×4 |
| TheOdd1sOut | H7dbrYI9IlI / URSh5cXUPEs / 4jG2d9ZAxKs / bUPg-aL19Jc / fgAWb0maUDc | oar2 / oar1 / oar2 / oar3 / oar1 |
| Half as Interesting | rEabdfDchTE / _f0GXNp38ko / AI6GZpyCs2M | oar2 / oar3 / hq720_1(가로 1280×720) |
| Johnny Harris | Obfdb_krtzI / H3on2bJG88w / HELyBiuMG5c | oardefault ×3 |

(브라우저가 타일 이미지를 아직 렌더하지 않아 파일명을 읽지 못한 편: MinuteEarth `Tl-5u1AHQjo`, Sprouts `dUW9kYAb18w`, Tapakapa `ra5VwakT0ps`, Domics `K1m5pseRIKU`, Ice Cream Sandwich `ajlwbJHG3W4`, Practical Engineering `DES25ImqaG4`, Kurzgesagt `b1EMX3wyqCY`, Zack D. Films `drcLZMuyAHI` — 해당 채널의 표시 패턴은 위와 같다.)
