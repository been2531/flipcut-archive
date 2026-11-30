# Grok 봇에게 — Coggnize 6편 대신 받아서 학습 파이프라인 완주 부탁

이 문서는 **사람이 읽는 요청서**이자, 봇이 그대로 따라 실행할 수 있는 **실행 지시서**입니다.
작성: Pickle (2026-11-30) · 대상 저장소: `been2531/flipcut-archive` · 브랜치: `feat/grammar-ssot-bot`

---

## 1. 왜 봇이 해야 하는가 (이쪽 호스트에서 막힌 지점, 실측)

`flipcut/timelapse/ggt_learning`의 학습 파이프라인은 **코드가 전부 완성**되어 있고, 이 호스트에서
`--skip-download`(기존 57 GGT + 4 Coggnize 데이터)와 `--dry-run`(6편 수집 계획)이 **에러 0**으로
통과했습니다. 막힌 것은 **Coggnize 6편의 MP4 픽셀** 하나뿐입니다. 실패 근거:

| # | 시도 | 결과 |
|---|---|---|
| 1 | 페이지 로드 | `playabilityStatus: LOGIN_REQUIRED`, `streamingData` 없음 |
| 2 | `yt-dlp` 기본 client | `ERROR: [youtube] … Sign in to confirm you're not a bot.` |
| 3 | `yt-dlp --extractor-args youtube:player_client=tv_embedded` + `--remote-components ejs:github` | 같은 봇 차단 (`Skipping unsupported client "tv_embedded"` 경고, JS 런타임 없음) |
| 4 | 페이지가 실제 요청한 `googlevideo` URL을 셸에서 직접 수신 | 이그레스 정책 거부 (`Requests to … are not sent from this shell`) |

즉 **6편은 제목·조회수·게시일만** 확보된 `metadata_only` 상태이고, 픽셀 규칙에는 쓰이지 않도록
테스트로 잠겨 있습니다(`tests/test_grammar_ssot.py::test_metadata_only_videos_are_not_pixel_evidence`).

---

## 2. 봇이 할 일 — 순서대로

### 준비 (한 번만)

```bash
cd <flipcut-archive 전폴더>
git fetch origin
git checkout -B feat/grammar-ssot-bot origin/feat/grammar-ssot-bot || git checkout -B feat/grammar-ssot-bot
python -m pip install -U -r flipcut/timelapse/ggt_learning/requirements.txt yt-dlp
ffmpeg -version && ffprobe -version            # 없으면 설치 후 FLIPCUT_FFMPEG/FLIPCUT_FFPROBE 지정
python -c "import cv2, numpy, yaml, PIL, pytest"   # 하나라도 실패하면 위 pip 재실행
```

> `ffprobe`는 **진짜 ffprobe**여야 합니다. `-of csv=p=0`을 무시하고 JSON만 찍는 대체 스크립트는
> `audit_coverage.py`가 읽지 못합니다(그 경우 파이프라인이 JSON 폴백을 시도하지만, 원본 권장).

### ① 미수집 Coggnize 6편 다운로드

```bash
python -m flipcut.timelapse.ggt_learning.run_bot_learning \
  --cookies-from-browser chrome \
  --yt-clients default,web_safari,tv,ios,android_vr,mweb,tv_embedded
```

- 대상 id(자동 선택, 카탈로그 `inputs/coggnize_catalog_meta.json`의 `metadata_only` 6편):
  `YYW8gmXmQyE`, `_NwUL3-o-I8`, `WrGEtN6Szm0`, `mzgh3y1UpKE`, `dVH_1ke1D1g`, `8fhTMC5ORcI`
- 이미 실측된 4편(`OwwIxhPXheI`, `sBbMTPhw91U`, `LCHCTQCA7YY`, `DB7JrTfqbpE`)은 **자동 스킵**.
- 쿠키: `--cookies-from-browser chrome` 또는 `--cookies path/to/cookies.txt`.
- 노트북처럼 브라우저가 없는 환경이면, PC에서 `yt-dlp`로 직접 받아 MP4만 옮겨도 됩니다:
  ```bash
  yt-dlp --cookies-from-browser chrome -f "bv*[height<=1080]+ba/b" --merge-output-format mp4 \
         -o "mp4/%(id)s.%(ext)s" https://www.youtube.com/watch?v=YYW8gmXmQyE   # 6편 반복
  python -m flipcut.timelapse.ggt_learning.run_bot_learning --mp4-dir mp4
  ```
- 한 편이라도 못 받으면 `--allow-missing`으로 나머지를 진행할 수 있지만, **6편 전부 받는 것이 목표**입니다
  (다 못 받은 id는 보고서에 실패로 남고 카탈로그는 `metadata_only`로 남습니다).

### ② 6대 영역 추출 · 카탈로그 병합 · SSOT 재빌드 · 체크리스트 & pytest (①이 자동으로 이어서 함)

위 명령 하나가 아래를 **순서대로 전부** 실행합니다. 각 단계는 건너뛰지 않고, 실패하면 exit code로 알립니다.

| 단계 | 하는 일 | 산출물 |
|---|---|---|
| S2 추출 | 다운로드 MP4 → `audit_coverage.audit_video` (픽셀·색·모션·오디오·자막/컷·세이프존) → `six_domain.summarise`로 74규칙 대응 | `bot_learning_out/coverage_audit/per_video/<id>.json`, `…/six_domain/<id>.json` |
| S3 병합 | `inputs/coggnize_measured_extra.json`(per-video 근거) + `learned_coverage.json`의 **가산 가능한 필드만** 반영 (`n_cog_audited`, `transitions.coggnize`, `region.red_fill_video_share_cog`) | 위 2개 파일, `learned_coverage.json.bak` |
| S4 재빌드 | `build_coggnize_catalog.py` → `build_learned_grammar.py` → `grammar_checklist.py --check` → `build_*_check` 2종(바이트 동일성) | `coggnize_catalog.json`, `learned_grammar.json`, `GRAMMAR_CHECKLIST.md`, `grammar_checklist.json` |
| S4 검증 | `pytest tests/test_grammar_ssot.py tests/test_grammar_render_link.py` | `passed` 수 |
| S5 보고 | 위 전부를 표로 | `bot_learning_out/SUMMARY.md`, `summary.json` |

성공 기준(스크립트가 직접 판정해 출력):

```
RESULT: OK · 규칙 74 · 체크리스트 21항목 MISSING 0 · PASS 20 / PARTIAL 1
        Coggnize 실측 10 / 메타만 0 · consumer 누락 0 · pytest 22 passed
```

- `Coggnize 실측 10 / 메타만 0` ← 6편이 실제로 승격됐다는 뜻
- `MISSING 0` ← 6대 영역 체크리스트에 빈 항목 없음
- `consumer 누락 0` ← 규칙 74개를 읽는 코드가 전부 존재

만약 다운로드만 실패하면 exit 4, 게이트/테스트가 깨지면 exit 3, 도구가 없으면 exit 2로 끝납니다.
`bot_learning_out/SUMMARY.md`의 실패 사유를 그대로 전달해 주세요.

### ③ 완료된 JSON 수치만 커밋·푸시

```bash
git add flipcut/timelapse/ggt_learning/inputs/coggnize_measured_extra.json \
        flipcut/timelapse/ggt_learning/learned_coverage.json \
        flipcut/timelapse/ggt_learning/learned_grammar.json \
        flipcut/timelapse/ggt_learning/coggnize_catalog.json \
        flipcut/timelapse/ggt_learning/GRAMMAR_CHECKLIST.md \
        flipcut/timelapse/ggt_learning/grammar_checklist.json
git commit -m "feat(ggt): Coggnize 6편 6대 영역 실측 병합 + 학습 SSOT 재빌드"
git push origin feat/grammar-ssot-bot
```

**하지 말 것**

- `main`에 머지하지 마세요. PR도 **머지 금지**, 사용자 확인 후에만.
- `bot_learning_out/`, 내려받은 MP4, `*.bak`은 커밋하지 마세요(로컬 산출물입니다).
- 위 6개 경로 외의 파일(렌더러·에셋 등)을 같은 커밋에 섞지 마세요. 학습 수치만 올라가야 리뷰가 됩니다.

---

## 3. 실행 환경 메모 (봇 PC 기준)

- Python 3.9+. 필요 패키지: `numpy`, `opencv-python-headless`, `PyYAML`, `Pillow`, `pytest`, `yt-dlp`
  (`requirements.txt` + `yt-dlp`).
- `ffmpeg`/`ffprobe`는 PATH에 있거나 `FLIPCUT_FFMPEG`/`FLIPCUT_FFPROBE`로 지정.
- 폰트는 저장소의 `flipcut/timelapse/ggt_learning/fonts/`(Anton, Inter)를 그대로 씁니다.
- 샘플링 기본값 `2 fps · 360x640`(영상 1편당 대략 20~60초). 정밀도가 필요하면
  `--sample-fps 4 --width 540 --height 960` (시간 2~3배).
- 재실행은 안전합니다: 이미 받은 MP4·이미 잰 `per_video` JSON은 건너뛰고, 병합도 같은 id를
  두 번 더하지 않습니다(`--force`로만 다시 잽니다).
- 부분 클론(partial clone) 체크아웃에서는 커밋이 `promisor` fetch로 막힐 수 있습니다. 그때는
  **전체 클론**에서 실행하거나, 변경 파일만 복사해 커밋하세요.

---

## 4. 곁들여 확인한 것 — TOP 2(`@HiddenSystemsX`) 학습 스크립트

브리프가 언급한 `learn_data_style.py`는 **이 저장소에도, `been2531/hidden-shorts`(TOP 2 파이프라인)에도
없습니다**(GitHub 코드 검색 `learn_data_style` 0건, `hidden-shorts` 트리에 `learned_*` JSON 없음).
즉 봇이 지금 옮겨야 할 TOP 2 학습 스크립트는 **존재하지 않습니다**. 나중에 그 스크립트가 생기면
이 러너와 같은 계약(다운로드 → 추출 → 병합 → 재빌드 → 자기 검증 → 요약)만 지키면 되고,
`run_bot_learning.py`의 `stage_*` 함수 구조를 그대로 복제하면 됩니다.

---

## 5. 한 줄 요약 (채팅에 붙여넣을 것)

> `flipcut-archive`의 `feat/grammar-ssot-bot` 브랜치에서
> `python -m flipcut.timelapse.ggt_learning.run_bot_learning --cookies-from-browser chrome`
> 한 줄 실행해 주세요. Coggnize 미수집 6편(`YYW8gmXmQyE`, `_NwUL3-o-I8`, `WrGEtN6Szm0`,
> `mzgh3y1UpKE`, `dVH_1ke1D1g`, `8fhTMC5ORcI`)을 내려받아 6대 영역을 추출하고 카탈로그·`learned_grammar.json`을
> 재빌드한 뒤 체크리스트 21항목 MISSING 0과 pytest까지 통과시키는 것이 목표입니다. 끝나면
> `bot_learning_out/SUMMARY.md`의 RESULT 줄과 함께, `inputs/coggnize_measured_extra.json`·
> `learned_coverage.json`·`learned_grammar.json`·`coggnize_catalog.json`·`GRAMMAR_CHECKLIST.md`·
> `grammar_checklist.json` 6개 파일만 커밋해 같은 브랜치에 푸시해 주세요(머지 금지, PR은 사용자 확인 후).
