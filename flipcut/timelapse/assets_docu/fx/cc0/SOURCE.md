# 폭발·연기 FX CC0 소스 (Unity Labs Paris)

FlipCut 다큐 뱅크의 폭발 v7·v8 은 **실사 VFX 판(plate)** 을 원료로 쓴다.

v8 (2026-11-26)에서 추가한 CC0 소스는 **없다** — 고리는 원판에서 잰 반경 프로파일을 직접
그리는 방식으로 바뀌었고, 화구는 아래 Explosion02HD 판의 덩이를 방위 블러로 다듬어 쓰기
때문에 새 원료가 필요하지 않았다. (검토 후보였던 Sinestesia 2D Explosion Animations ·
CodeManu · Kenney Smoke Particles 는 탑다운 거친 결에 이점이 없어 채택하지 않았다.)
판은 아래 한 곳에서만 받았고, 라이선스는 **CC0 1.0 (퍼블릭 도메인 헌정)** 이다 —
상업 이용·수정·재배포 모두 허용되고 저작자 표시도 요구되지 않는다. 그래서
`been2531/flipcut-archive` 에 올려도 되고 유튜브 수익화 영상에도 그대로 쓸 수 있다.

## 출처

| 항목 | 값 |
|---|---|
| 배포 | Unity Technologies 블로그 「Free VFX image sequences and flipbooks」 (2016-11-28, Thomas ICHÉ · Unity Labs Paris) |
| 글 URL | https://unity.com/blog/engine-platform/free-vfx-image-sequences-flipbooks (원 다운로드 호스트: `unity3d.com`) |
| 라이선스 | **CC0 1.0 Universal** — 글 본문: “we release some of these sequences under CC0 license”, 링크: https://creativecommons.org/publicdomain/zero/1.0/ |
| 제작 | Unity Labs Paris 가 **Houdini** 로 저작한 실사 시퀀스 (플립북/EXR/TGA 배포) |
| 내려받은 날 | 2026-11-26 |
| 원본 형식 | `*-flipbooks.zip` 안의 무압축 `.tga` 플립북 시트 (예: `Explosion02HD_5x5.tga` 2048×2048) |
| 가공 | TGA → PNG(RGBA) 무손실 변환만 했다. 픽셀 값·그리드 배치는 원본 그대로이며 리터치·색보정 없음 |

원본 ZIP URL 규칙:
`https://unity3d.com/files/labs/downloads/vfx/assets01/<name>/<name>-flipbooks.zip`
(예: `.../Explosion02HD/Explosion02HD-flipbooks.zip`)

## 수록 파일

| 파일 | 그리드 | 프레임 | 내용 | 뱅크에서의 용도 |
|---|---|---|---|---|
| `Explosion02HD_5x5.png` | 5×5, 409 px | 64 | 폭발 화구→검은 연기 (HD, RGBA) | **v7 폭발 화구 + 연기 몸통** (엔진 사용) |
| `Explosion01-nofire_5x5.png` | 5×5, 204 px | 25 | 화구 없는 찢긴 검은 연기·그을음 (RGBA) | **v7 흰 김 고리 · 그을음 테** (엔진 사용) |
| `Explosion01_5x5.png` | 5×5, 204 px | 25 | 폭발 + 연기 (RGBA) | 예비 — 대안 연기 판 |
| `Explosion01-light_5x5.png` | 5×5, 204 px | 25 | 같은 폭발의 밝은 버전 (RGBA) | 예비 — 밝은 지도용 |
| `Explosion02_5x5.png` | 5×5, 204 px | 25 | 폭발 전체 (RGBA) | 예비 |
| `Explosion00_5x5.png` | 5×5, 204 px | 25 | 작은 폭발 (RGBA) | 예비 — 소형 타격 |
| `FireBall01..04_8x8.png` | 8×8, 128 px | 64 | 화구 단독 (RGB, 알파 없음) | 예비 — 근접 화구 |
| `Cloud01..04_8x8.png` | 8×8, 128 px | 64 | 흰 쿠뮬러스 덩이 (RGBA) | 예비 — 연기·구름 뭉치 |
| `WispySmoke01..02_8x8.png` | 8×8, 128 px | 64 | 가는 깃 연기 (RGBA) | 예비 — 잔깃·김 |
| `DiscSmoke01_16x4.png` | 16×4, 128×256 | 64 | 원반형 연기 기둥 (RGBA) | 예비 — 측면 연기 기둥 |

## 사용 규칙

- 이 폴더의 PNG 는 **원본 그대로** 둔다. 뱅크 스프라이트는 `docu_fx2.py` 가
  런타임에 읽어 `assets_docu/fx/<set>/frame_NN.png` 로 굽는다 — 원본을 직접
  편집하면 재현이 깨진다.
- 출처·라이선스 문구는 `assets_docu/manifest.json` 의 `fx_v7_sources` 와
  각 폭발 에셋의 `source` / `license` 필드에 같은 내용으로 들어 있다.
- 새 판을 추가할 때는 이 문서의 표와 `docu_fx2.V7_PLATES` 를 함께 갱신한다.
