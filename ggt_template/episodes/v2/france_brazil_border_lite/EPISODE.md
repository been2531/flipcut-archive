# france_brazil_border_lite — 프랑스의 가장 긴 육상 국경은 브라질 (FlipCut Lite 63.6초)

`france_brazil_border`(70초, 16컷)를 **FlipCut Lite 포맷**으로 다시 쓴 편이다. 사실·지형·km 수치는
전편의 스토리(`../france_brazil_border/story_v2.json`)에서 그대로 가져오고, 문법만 Lite로 바꾼다.

FlipCut Lite의 네 규칙:

1. **컷 안에서 카메라가 움직이지 않는다.** 모든 beat가 같은 카메라 키 2개(0.0 s, dur−0.02 s)로 적힌다.
   움직이는 것은 잉크뿐 — fill이 차고, 측정선이 그려지고, 항로가 드러난다. 컷은 컷이다.
2. **컷당 지명 최대 2개**, Cinzel-Bold 한 얼굴, 칩·해치·도시점 0개. 말하지 못한 것은 캡션이 말한다.
3. **캡션 한 줄**, `caption_fixed`, `gv2.CAPTION_Y`(0.714H) 한 y.
4. **특이점**: 9컷에서 `cutout_straighten`이 두 국경선을 지도에서 떼어내 일자로 펴고 107 km 차이를 읽는다.

## 컷

| # | id | t (s) | 화면 | 캡션 | 지명 |
|---|---|---|---|---|---|
| 1 | c1_hook | 0.00–5.40 | 유럽, 프랑스 fill | France's longest border? | France |
| 2 | c2_spain | 5.40–13.60 | 피레네, 623 km 측정선 | Spain — 623 km | France · Spain |
| 3 | c3_turn | 13.60–19.60 | 유럽 넓게, 프랑스만 | 8 neighbours. Not one. | France |
| 4 | c4_atlantic | 19.60–24.70 | 대서양 항로(크림 코어 + 다크 키라인, `fine:true, glow:0`) | Cross the Atlantic | ATLANTIC |
| 5 | c5_guiana | 24.70–31.30 | 기아나 fill | French Guiana is France | French Guiana · Brazil |
| 6 | c6_border | 31.30–38.50 | 730 km 국경선 측정 | 730 km — with Brazil | Brazil |
| 7 | c7_river | 38.50–44.10 | 오야포크강 구간 427 km | 427 km is river | Oyapock |
| 8 | c8_1900 | 44.10–50.70 | 아마파 fill(골드) + 기아나(파랑) | 1900 — the line moved | Amapá |
| 9 | c9_cutout | 50.70–58.10 | **컷아웃 보드**: 730 vs 623, 107 km | 623 vs 730: 107 km | SPAIN · BRAZIL |
| 10 | c10_payoff | 58.10–63.60 | 기아나 클로즈 | France's longest: Brazil | France · Brazil |

음성: Supertonic M1, 1.18x, 10테이크 54.03 s, 167단어, 전체 157.5 wpm(발화 내부 약 186 wpm),
Whisper 단어 시각 정렬(`make_story.py --align`).

## 스토리가 딛고 선 사실

- 프랑스-브라질 국경 **730.4 km** (303.2 km 분수령 + 427.2 km 오야포크강). 프랑스 최장, 브라질 10개
  국경 중 최단.
- 프랑스 본토 8개 국경(긴 순): 스페인 623, 벨기에 620, 스위스 573, 이탈리아 488, 독일 451,
  룩셈부르크 73, 안도라 57, 모나코 4.4 km (CIA World Factbook 2025, 본토 합계 2,892.4 km).
- 프랑스령 기아나: 1946년 데파르트망, 83,000 km²(프랑스 최대), EU 최외곽 지역, 유로 사용.
- 1900년 프랑스-브라질 아마파 분쟁은 베른에서 스위스 중재로 오야포크강 선으로 확정됐다(프랑스가 잃었다).
- 오야포크 다리(378 m, 2017)는 프랑스와 브라질을 잇는 유일한 도로 연결이다(오야포크 ↔ 생조르주).

`measure` 라벨의 `basis`/`basis_note`는 전편과 같다 — 폴리라인은 굴곡을 버리므로 그려진 길이가
공식 수치보다 짧다(730.4 → 636, 623 → 577 등). `MEASURE_BASIS`가 그 차이를 보고한다.

## 검수 (실측)

| 항목 | 값 |
|---|---|
| 파일 | `downloads/flipcut_lite_france_brazil_full.mp4` · 63.60 s · 1080×1920 · 30 fps · AAC 48 kHz 스테레오 · 60.6 MB |
| 음량 | **−14.2 LUFS**, 피크 −1.5 dBFS (`MIX`, `SFX` 통과: BGM 없음, SFX 26개/4.09 per 10 s — 보드의 들기·착지·차이 읽기 소리 포함) |
| 프레임별 텍스트 겹침 | **1,908 프레임 전수 최대 0.000** (렌더가 매 프레임 기록한 박스쌍) |
| 캡션 y | `CAPTION_LOCK` top span **0.0 px** (10 cue), `CAPTION_HOLD` 고스트 프레임 0 |
| 카메라 | `CAM_FLOW` 0.52 px, `ZOOM` 정상, `HOLD` 510창 드리프트 0.002–0.069 |
| 지명 | `LABEL_TYPE` 전부 Cinzel-Bold, 컷당 최대 2개 |
| 측정선 | `MEASURE_BASIS` 3개 모두 basis 선언, `FILL_CONTEXT` 0 위반 |
| 특이점 | `CUTOUT_BOARD`: 788.4 / 672.8 px = 730 / 623 × 1.08, 좌단 x 동일, 금색 구간 122.0 px(계산 115.6) · `CUTOUT_LABEL` 겹침 0.000 |
| 게이트 | 저장 21개 중 **17 통과** (실패 4개는 아래 — 포맷의 결과) |

남은 실패 4개(측정값, 숨기지 않음):

- `WPM_BAND` 0.538 — 10초 창 132.6–192 wpm. 레퍼런스(UK, 127–216)와 ±30 안에 드는 창이 53.8 %.
  레퍼런스는 176 wpm 평탄, 이 편은 컷마다 말하고 쉰다. Lite는 홀드가 포맷의 일부다.
- `CLAUSE_PACE` 8.1 s — 캡션 절을 「그 컷의 문장」으로 두고 컷 끝까지 유지하기 때문(3.5초 한도는 절 단위 자막용).
- `EVENT_GAP` 7.88 s — 그려지는 장치가 컷당 1–2개뿐인 포맷이라 3.2초 한도를 넘는다.
- `CAM_BURST` 1.26 moves/10s (한도 2.0–5.5) — 컷 안 카메라 이동이 0인 것이 이 포맷의 정의다.

## 다시 만들기

```
cd ggt_template/episodes/v2/france_brazil_border_lite
python3 make_story.py --vo                 # Supertonic M1 테이크(10개) → audio/lite_m1/
python3 make_story.py --build --align      # 테이크 → story_v2.json + out/voice.wav + out/master_timeline.json
cd ../../../v2core
GGT_EPISODE=france_brazil_border_lite python3 render_v2.py mix      # voice + SFX, −14 LUFS
GGT_EPISODE=france_brazil_border_lite python3 render_v2.py pipe 0 5.3333 out/seg/seg_00000.mp4   # 구간별(약 160프레임)로 나눠 돌리고 concat
```

`out/`·`audio/`·`*.wav`·`*.mp4`는 `.gitignore` 대상이므로 저장소에는 스토리와 빌더만 들어간다.
