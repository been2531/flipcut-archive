# 호스트 에피소드 제작법 + Remotion 구현 계획 (v1, 2026-10-20 KST)
> **2026-10-20 업데이트:** 호스트가 반창곰으로 바뀌었다. 포즈는 30장이 아니라 12장이다(P01–P12).
> - 큐 9의 CTA 포즈는 P12다.
> - 반창고 추가 레이어(`bandaids`)와 역할별 기본 포즈(`role`)가 생겼다.
> - 곰은 에피소드마다 생성 비용 0이다. 새로 만드는 이미지는 E0과 소품 1~2장뿐이다.
> - 자세한 사용법: `README_flags.md` §3. 작업 템플릿: `test/bear_demo/build_bear_demo.sh`.
> - 아래 본문은 구현 전에 쓴 계획(삐뽀 기준)이라 그대로 남겨 둔다.

관련: `host/HOST_SPEC.md`. 아직 구현하지 않음 (계획만). 이번 작업에서 이미지 생성과 업로드는 하지 않았음.

## 1. 에피소드마다 하는 일 (새 이미지 2–3장)
1. 대본과 음성은 지금과 같다.
   - 큐는 10개, 길이 21초. 첫 대사는 1.6초 이하, 안전 정보는 2.2초부터 시작.
   - 음성: Supertonic M1 + voice_takes.py. TTS 작업은 동시에 돌리지 않는다.
2. 새 이미지는 grok.com Imagine으로 만든다:
   - E0: 첫 프레임 반전 (말하는 주제 사물, 글자 없음)
   - E1: 주제 사물 소품 1:1
   - E2: (선택) 라이브러리에 없는 장소
3. `host/tools/cutout.py E1.png --out <ep>/cut`로 소품을 컷아웃하고 QC 시트를 확인한다.
4. `video/projects/<slug>/<slug>.host.json`(타임라인)을 쓴다. 큐 10개마다 `{pose, bg, prop?, flip?, cam?}`를 정한다.
   - 큐 0 = E0 전체 화면 (기존처럼 punch-in)
   - 큐 1–8 = 호스트 + 배경 + 소품
   - 큐 9 = 조용한 CTA (P05 또는 P29, 배경을 어둡게)
5. `build_<slug>_host.sh`를 실행한다.
   - Remotion이 `video.mp4`(1080×1200, 30fps, 21초, 무음)를 렌더한다.
   - 기존 믹스 단계를 그대로 거친다: 효과음, BGM −20 dB, 2 dB 덕킹, 고정 게인, TP 검증 루프 ≤ −1.8 dBTP, −17 LUFS, 리미터 없음.
   - 결과를 `refs/<slug>/<slug>-tall-work.mp4`로 mux한다.
   - 마지막에 `npm run -s render -- …clip.json`을 실행한다. 타이틀 바, 빨간 [[키워드]] 자막, CTA, 크레딧은 **지금 렌더러를 그대로** 쓴다.
→ 바뀌는 부분은 지금 빌드 스크립트의 "PIL 크롭(BOX)/그레이드 → kenburns kb_clip" 단계 하나뿐이다. 그 뒤 단계는 손대지 않는다.

## 2. 지금 프로젝트 확인 결과 (/workspace/wt-pair1)
- 최종 렌더러: `packages/render/src/clip.ts` 등. ffmpeg 기반이고 Remotion이 아니다. 입력 `source`는 1080×1200 작업 mp4다. 예: `video/refs/humid-mist/humid-mist-tall-work.mp4` (21.0초, 오디오 포함).
- Remotion 4.0.528: `packages/kinetic`
  - `src/index.ts` → `src/Root.tsx` (`<Composition>` 8개, `loadTimeline()`으로 public JSON을 읽는 패턴이 이미 있음)
  - `src/components/*`, `src/compositions/*`
  - `src/grokAvatar/*` (blink 로직은 face.ts, engine.ts, states.ts에 있음, 참고용)
  - `@remotion/media-utils`, `@remotion/transitions`, `@remotion/shapes`가 설치되어 있다.
- 렌더 가능 여부를 오늘 확인했다.
  - `npx remotion browser ensure`로 headless shell을 받았다: `packages/kinetic/node_modules/.remotion/chrome-headless-shell/…`
  - `remotion render … KineticTypeReel --frames=0-29`: 번들링과 프레임 렌더까지는 정상이었다. 다만 그 컴포지션의 오디오 파일(public/audio/kinetic-type-mix.wav)이 없어서 404로 중단됐다. 기존 데모의 자산 문제이고 렌더 환경은 정상이다.
- `packages/character`는 다른 저장소(shorts-factory)를 가리키는 빈 껍데기다. **사용하지 않고 kinetic에 추가한다.**

## 3. 컴포넌트 설계 (packages/kinetic/src/host/)
| 파일 | 역할 |
|---|---|
| `host/types.ts` | `HostTimeline` 타입: `{fps, durationInFrames, width:1080, height:1200, envelope:string, cues:[{start,end,pose,bg,prop?,propSlot?,flip?,cam?:"in"\|"out"\|"panl"\|"panr"\|"punch", full?:string}]}` |
| `host/HostShort.tsx` | 컴포지션. 큐마다 `<Sequence>`를 둔다. 큐에 `full`(E0)이 있으면 전체 화면 플레이트에 kenburns를 적용하고, 없으면 `ParallaxBackground` + `HostLayer` + `PropSlot`을 그린다. 큐 사이 전환은 6프레임 크로스페이드 또는 화이트 팝(@remotion/transitions). 'AI 재현 이미지' 라벨은 기존 PNG를 재사용한다. |
| `host/ParallaxBackground.tsx` | 배경 `Img`. 큐 길이 동안 scale 1.06→1.12, x로 ±2% 이동해서 느린 레이어로 움직인다. 위쪽 어둡게, 아래쪽 네이비 그레이드(기존 GR과 같은 #080E22 그라디언트)를 CSS로 적용. 배경별 틴트 `tint`(multiply 색 + 밝기)는 `bgs.json`에서 읽는다. |
| `host/HostLayer.tsx` | 포즈 컷아웃 `Img`. 발 앵커 기준으로 배치하고 높이는 화면의 55%. 빠른 레이어라서 배경 반대 방향으로 ±4% 움직인다. 기능: (a) 포즈 전환 시 3프레임 squash(0.92)→overshoot(1.04) 스프링, (b) **음성 진폭에 따른 바운스**(env×0.03 scaleY, env×6px 위로), (c) **깜빡임**(앵커 눈 박스 위에 몸통색 #F4F5F7 눈꺼풀 SVG를 4프레임 동안 내렸다 올림. 2.5–4.5초 간격, 프레임 번호로 시드를 줘서 결정적으로 동작), (d) `flip` 시 scaleX(−1)이고 앵커 x도 같이 뒤집음, (e) 바닥 접촉 그림자 타원(blur, 투명도 0.35), (f) 배경 틴트에 맞춘 림라이트 오버레이(오른쪽 파란 그라디언트, screen 블렌드). |
| `host/Mouth.tsx` | v2. 입 앵커 위에 SVG 입 4종(닫힘, 작게, 크게, O)을 env 구간별로 바꿔서 그린다. 원래 입은 몸통색 패치로 덮는다. v1에서는 끄고 바운스만 쓴다. |
| `host/PropSlot.tsx` | 소품 컷아웃. 위치 모드: `hand`(앵커의 손 좌표·회전), `side`(호스트 옆 높은 곳, 천천히 떠다님 sin 6px), `center`(줌인 강조). 등장할 때 0.25초 pop 스케일. |
| `host/useEnvelope.ts` | `staticFile(envelope)` JSON(프레임별 0–1 RMS)을 `delayRender`로 불러온다. 진폭은 브라우저에서 디코딩하지 않고 미리 계산한다. 그래서 결정적이고 빠르다. |
| `host/Root.tsx`에 등록 | `src/Root.tsx`에 `<Composition id="HostShort" … calculateMetadata>`를 추가한다. 기존 `loadTimeline` 패턴처럼 `--props='{"timeline":"host/<slug>.json"}'`로 받는다. |

공용 자산 (kinetic/public/host/, 라이브러리 원본은 next6/host에 두고 복사하거나 심볼릭 링크):
- `public/host/poses/Pxx.png`, `public/host/anchors.json`
- `public/host/bgs/Bxx.jpg`, `public/host/bgs.json` (배경별 tint, 바닥 y값)
- `public/host/ep/<slug>/{E0.png,E1.png,timeline.json,envelope.json,label.png}`

## 4. 박스 쪽 스크립트 (next6)
| 파일 | 역할 |
|---|---|
| `host/tools/cutout.py` | **만들었음.** rembg isnet 일괄 컷아웃과 QC 시트 생성. |
| `host/tools/qc_side.py` | MASTER 정면과 새 포즈를 같은 높이로 맞춘 비교 시트. 10/20 계획만 있음. 20줄 정도로 간단함. |
| `host/tools/anchor_pick.py` | 포즈별 앵커를 잡는 도구. 10% 격자 오버레이 시트를 출력하고 좌표를 손으로 입력해 `anchors.json`에 쓴다. 눈 박스는 반자동으로 찾는다: 원형 몸통 안의 흰 원 2개를 OpenCV HoughCircles로 검출 (venv-cv에 cv2 있음). |
| `host/tools/envelope.py` | voice.wav → 30fps RMS → 0–1 정규화 → 2프레임 attack, 4프레임 release 스무딩 → `envelope.json`. |
| `host/tools/host_timeline.py` | `<slug>.subs.json`의 큐 시작·끝(2.2/2.0… 기존 LEN)과 포즈·배경 지정 YAML을 합쳐 `timeline.json`을 만든다. |
| `improve/build_<slug>_host.sh` | 기존 `build_humid_mist_tall.sh`를 복사해 시작한다. PIL과 kb_clip 블록(9–41행)을 `npx remotion render src/index.ts HostShort $O/video.mp4 --props=… --muted --concurrency=4`로 바꾼다. 42행 이후(효과음, BGM, TP 루프, mux)는 그대로 둔다. |

작업량 예상: 컴포넌트 v1(blink, 바운스, 포즈, 소품, 패럴랙스)에 반나절에서 하루. 도구 4개에 2–3시간. 첫 에피소드 통합과 QC에 2시간. 입 오버레이 v2는 반나절 추가.

## 5. 이미지 수와 시간 절감 추정
가정: 지금 1장 = 생성 + 재시도(가습기는 9장 중 3장이 실패해서 다시 뽑음, 실패 5회) + 다운로드 + 확인. 키퍼 1장당 약 4–5분. 그 밖에 BOX 크롭 재조정과 리핏이 약 20–30분.
| 항목 | 지금 | 호스트 방식 |
|---|---|---|
| 에피소드당 새 이미지 | 9장 (실제 생성 약 13–14회) | **2–3장** (실제 3–4회) |
| 이미지 시간 | 약 40–45분 | 약 10–15분 |
| 크롭과 리핏 | 20–30분 | 포즈와 배경을 타임라인에 지정하는 데 약 10분. 컷아웃은 자동(약 5초) |
| 에피소드당 합계 | 약 60–75분 | **약 20–25분 (약 −45~50분, 약 −65%)** |
| 이미지 수 절감 | – | 에피소드당 −6~7장 (−67~78%) |

한 번만 드는 비용:
- 이미지: 마스터 1장(4–6회 시도), 포즈 30장(재시도 1.5배 = 약 45회), 배경 10장(약 15회). 합계 키퍼 41장, 생성 약 65회, 약 3–4시간.
- 앵커 지정 약 30분, Remotion 개발 약 1–1.5일.
- 손익분기: 이미지 장수 기준 약 6–7편, 시간 기준(개발 포함) 약 12–15편. 하루 2편 기준 1–2주.

## 6. 위험과 검증
- 검증된 감각은 **주제 사물이 직접 말하는** 형식이었다. 호스트가 진행하면 그 감각이 약해질 수 있다. 대응: E0 반전 컷과 소품을 주제 사물로 유지한다. 원하면 큐 1에 주제 사물 E0 클로즈업을 한 번 더 넣는다.
- 반복 피로 대응: 배경과 카메라 모드를 돌려 쓰고, 같은 포즈를 한 편에 2번 넘게 쓰지 않는다.
- 판정: 호스트 방식으로 처음 3편을 만들고, 공개 48시간 조회수를 캐릭터 + 생활 기준(전기장판 991, 마스크 479/43시간)과 비교한다. 3편 중앙값이 300회 미만이면 기존 9장 방식으로 돌아간다.
