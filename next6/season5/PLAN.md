# 2026-10-17 신규 5편 (생활·계절, 규칙 A 오프닝)

| 슬롯 | slug | 제목 | BGM |
|---|---|---|---|
| 2026-10-20 12:00 KST | hotpack-sleep | 이 핫팩, 붙이고 자도 괜찮은 걸까? | Sneaky Business |
| 2026-10-21 12:00 KST | multitap-heater | 이 멀티탭, 히터 꽂아도 괜찮은 걸까? | Sneaky Business |
| 2026-10-22 12:00 KST | humid-mist | 이 가습기, 물만 채워 써도 괜찮은 걸까? | Sneaky Business |
| 2026-10-22 18:00 KST | drink-warm | 이 술 한 잔, 몸 녹여 주는 걸까? | Sneaky Business |
| 2026-10-23 12:00 KST | oyster-raw | 이 굴, 생으로 먹어도 괜찮은 걸까? | Sneaky Business |

중복 확인: 기존 FlipCut 제목·projects 전체에 핫팩·멀티탭·가습기·술/저체온·굴/노로 없음 (전기장판=접어 보관 화재, 텐트 난로=일산화탄소와 겹치지 않음).
각 폴더: SCRIPT.md (대사·장면·출처·댓글), <slug>-tall.voice.json (TTS용), image_requests.md (Seedream 4.5 프롬프트 9장).
## 10/17 build note
- subs.json for all 5 had only 9 cues -> the renderer's endCta moved line 9 into the CTA slot, so line 9 had NO caption at 16.8–19 s. Added a 10th silent CTA cue (19–21 s) to every season5 subs.json. Always check the warning "endCta: last caption moved" = missing CTA cue.
- Voice re-takes: /workspace/next6/improve/tools/voice_takes.py (lowest-crest take per line, level-matched, no limiter) + mix peak -1.8 dBFS -> ~-17 LUFS / -1.8 dBTP.

## A/B 형식 테스트 (2026-10-17 18:5x KST, 관리자 결정)
질문: 3D 말하는 사물 캐릭터(A)가 조회수를 깎는가? → 같은 대본·같은 목소리(Supertonic M1 voice.wav 그대로)·같은 BGM/믹스, **이미지만 실사 시각 반전(B)** 으로 바꿔 비교.

| 슬롯 (KST) | 편 | 팔 | 비교 상대 (같은 시각, 같은 생활·건강 주제) |
|---|---|---|---|
| 10/20 12:00 | 핫팩 | A 캐릭터 | — |
| 10/20 18:00 | 달걀 | A 캐릭터 | — |
| **10/21 12:00** | **멀티탭** | **B 실사** | P1: 핫팩 10/20 12:00 · 가습기 10/22 12:00 (A) |
| 10/21 18:00 | 독감 | A 캐릭터 | — |
| 10/22 12:00 | 가습기 | A 캐릭터 | — |
| **10/22 18:00** | **술 한 잔** | **B 실사** | P2: 달걀 10/20 18:00 · 독감 10/21 18:00 (A) |
| 10/23 12:00 | 굴 | A 캐릭터 | (P3 후보: 결론 안 나면 B로 바꿀 수 있음) |
- 한 슬롯에 한 편만 공개. 수동 동시 공개 금지 (하면 그 쌍은 무효).
- 지표 1순위: Data API 공개 24시간 조회수. 2순위: 공개 3일 뒤 Analytics의 넘기지 않고 본 비율(engagedViews/views)과 10% 지점 상대 유지(relativeRetentionPerformance). 참고: 좋아요/1천, 구독.
- 결정 규칙: 대부분의 쌍(P1·P2 둘 다 — 쌍이 2개뿐이라 "대부분" = 둘 다)에서 B의 24시간 조회수가 비교 A 평균의 1.5배 이상이고 넘기지 않고 본 비율이 낮지 않으면 → **B(실사)가 기본 형식**. 반대로 A가 1.5배 이상이면 A 유지. 그 밖은 결론 보류 → 굴(10/23)을 B로 바꿔 P3 추가 (또는 계속 번갈아 배치).
- 체크포인트: 엄마 폰(캐릭터 + 사기, 10/17 18:00 단독)이 **10/18 18:00 KST에 300회 미만이면 캐릭터 + 사기 조합 중단** (같은 조건의 112는 976회).
- 판정 시점: 24시간 값 = 10/22 12:00 (P1), 10/23 18:00 (P2). 넘기지 않고 본 비율·유지율 = 10/24–25 (Analytics는 2–3일 늦게 들어옴).
- 교란 요인 메모:
  - (1) B는 실사처럼 보이는 AI 장면이라 Studio "변경되거나 합성된 콘텐츠" = **예** (containsSyntheticMedia=true). A(만화 3D)는 아니요. 건강 주제(술·저체온)는 이 라벨이 영상 위에 보일 수 있어서, 라벨 효과까지 B에 포함해서 측정됨.
  - (2) 주제가 다름 (같은 생활·건강 범주로만 맞춤).
  - (3) 날짜·요일 효과 → 앞뒤 날짜의 A로 감싸서 비교.
- 파일:
  - 프롬프트: season5/multitap-heater/image_requests_real.md (MR0–MR8), season5/drink-warm/image_requests_real.md (DRR0–DRR8)
  - 이미지 위치: new3/img/<slug>-real/
  - 빌드: improve/build_multitap_heater_real.sh, improve/build_drink_warm_real.sh (출력 video/out/2026-10-18/<slug>-real-tall/; DATE=로 바꿀 수 있음)
  - 메타: season5/<slug>/upload_meta_real.json
  - 캐릭터 멀티탭 season5/multitap-heater/upload_meta.json = doNotUpload (yt_new_upload.py가 업로드 거부)

## 2026-10-20 13:2x KST 복구 상태
- 10/18–10/20 루틴이 전부 실패함(계정 사용량 소진). 예약 공개는 정상 진행: 마스크(10/18 18:00), 텐트 난로(10/19 18:00), 핫팩(10/20 12:00).
- 업로드 완료(비공개 예약):
  - 가습기 A 8mRKSlImkhM (10/22 12:00)
  - 굴 A uzGtVmcaFvI (10/23 12:00)
- **빈 슬롯: 10/21 12:00 (멀티탭 B)과 10/22 18:00 (술 B).** B 이미지가 없어 빌드도 아직 못 함. 캐릭터 멀티탭은 올리지 않음(doNotUpload).
- B를 제때 못 만들면 A/B 비교 1·2가 모두 미뤄짐. 그러면 이후 슬롯으로 날짜를 옮기거나, 굴 슬롯을 B로 쓰는 쪽으로 다시 계획해야 함.
- 체크포인트: 엄마 폰은 10/20 13:1x KST 기준 181회. 300회 기준 미달 → **캐릭터 + 사기 조합은 중단**.

## 2026-10-20 13:4x KST 결정 반영 (매니저)
- **A/B는 멀티탭 B 1편으로 축소.** 10/21 12:00 공개. 비교 대상은 앞뒤 A(독감 10/21 18:00, 가습기 A 10/22 12:00). B 이미지 MR0–8이 아직 없어서 10/21 12:00 전에 생성, 빌드, 업로드가 필요함.
- **술 B(drink-warm-real) 중단.** 10/22 18:00 슬롯은 비어 있음. upload_meta_real.json과 빌드 스크립트는 보관만 함.
- **캐릭터 + 사기 조합 중단.** 엄마 폰이 181회로 300 기준에 못 미침.
- 새 방향: 고정 호스트 캐릭터("삐뽀" 화재경보기) 라이브러리. `/workspace/next6/host/HOST_SPEC.md`, `/workspace/next6/host/EPISODE_RECIPE_AND_REMOTION_PLAN.md` 참조. 에피소드당 새 이미지 9장 → 2–3장.
