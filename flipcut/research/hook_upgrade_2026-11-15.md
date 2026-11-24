# GeoGlobeTales 최신 훅·타이포·룰 보강 — 2026-11-15

로컬 `/workspace/flipcut-archive/ggt_template`만 수정. **커밋·원격 푸시 없음, MP4 렌더 없음**
(`--stills-only` + 모듈 스틸만). 근거 자료: `work/ggt_recent_shorts_analysis.md`,
`work/ggt_recent_analysis/frames/*.png`.

---

## 0. 한 줄 요약

최근 4주 레퍼런스(영국 `X4xOSvcREyI` 등)가 쓰는 **8개 연출 장치**를 `modules/refdevices.py`
정식 모듈로 구현하고 `story.call_module`에 연결했다. 하우스 룰이 금지하던 X4(기울어진 라벨)·
X5(지시선)·NO_FLAG_CARD(작은 국기 카드)는 **금지 → 측정 가능한 범위 허용**으로 바꿨고,
새 게이트 11종이 실제로 차단하는지 **20/20 음성 테스트로 증명**했다. 기존 8개 데모 클립은
전부 `blocking 0` 유지, 신규 2개 데모도 `blocking 0`, 인천 1950 `--stills-only`도
`ok true / blocking 0`.

---

## 1. 폰트 (세리프·스크립트 확보 + 라이선스 기록)

`ggt_template`에는 산세리프(Archivo Black/Montserrat/Roboto/Noto Sans KR)만 있었다.
Google Fonts 저장소(모두 **SIL OFL 1.1**)의 가변 폰트를 받아
`tools/prep_fonts.py`로 정적 인스턴스를 만들고 `assets/fonts/`에 넣었다.

| 파일 | 원본 | 축 | sha256(앞 16) | 용도 |
|---|---|---|---:|---|
| `PlayfairDisplay-Black.ttf` | ofl/playfairdisplay `PlayfairDisplay[wght].ttf` | wght 900 | `24be6806b294524e` | 워드마크 훅 |
| `PlayfairDisplay-Bold.ttf` | 〃 | wght 700 | `8ce2832e716fdebb` | 세리프 지도 라벨 |
| `PlayfairDisplay-Italic-Black.ttf` | `PlayfairDisplay-Italic[wght].ttf` | wght 900 | `43d57e4d8ff1e5ad` | 기울인 워드마크 |
| `Cinzel-Bold.ttf` | ofl/cinzel | wght 700 | `fcaff0191b420a4a` | 로만 캐피털 국가명 |
| `CormorantGaramond-SemiBold.ttf` | ofl/cormorantgaramond | wght 600 | `2d5bfe0628a6bbca` | 사료지도 소형 라벨 |
| `NotoSerif-Bold.ttf` | ofl/notoserif | wdth 100/wght 700 | `54736e0d79756c72` | 광역 세리프 폴백 |
| `Caveat-Bold.ttf` | ofl/caveat | wght 700 | `b326f1094bbe8c2d` | 필기체(마커 주석) |

- 원본 가변 폰트는 `assets/fonts/src/`, OFL 전문은 `assets/fonts/licenses/`,
  기계 판독용 인덱스는 `assets/fonts/index.json`(파일·축·출처 URL·sha256·라이선스).
- `paths.py`에 `face(name)` / `face_path` / `face_meta` / `SERIF_FACES` / `SCRIPT_FACES` 추가.
  얼굴이 없으면 `fallback=False`로 None을 돌려줘서 **조용히 산세리프로 대체되지 않게** 했다.
- `tools/register_fonts.py`가 `ASSET_LICENSES.json`에 폰트 18행(신규 7 + 기존
  Montserrat 6/Bodoni 계열 없음·Roboto 3/Noto Sans KR/Archivo Black)과
  국기 `KR`/`KP`(Wikimedia PD) 행을 쓰고, `ASSET_LICENSES.md`에
  `## Type & flag additions (2026-11-15)` 절을 추가한다. `sha1`은 로컬 파일 기준.
- 새 QC `FONT_LICENSE`: 요소가 렌더에 쓰는 `font_path`가 매니페스트/인덱스에 없으면 **차단**.
  (2026-11-15 이전에는 세리프 계열을 추가해도 라이선스 기록이 없어도 통과했다.)

## 2. 신규 모듈 — `modules/refdevices.py` (8장치)

| 장치 | 생성자 | `story.call_module` | 근거 프레임 |
|---|---|---|---|
| 초대형 세리프 워드마크 훅 | `WordmarkHook` | `engine:"wordmark"` | 영국 t≈0–8 |
| 기울어진 세리프 지명 | `extras.MapLabel(angle_deg=, style='text', font=)` | `engine:"maplabel"` + `angle_deg` | 영국 t≈49 "Ireland" |
| 손그림 노란 타원 | `MarkerOval` | `engine:"marker"` | 의회 ≈0:07 |
| 원형 아이콘 버블 + 지시선 | `IconBubble` | `engine:"icon_bubble"` | 영국 t≈34 |
| 소형 국기 카드 | `FlagCard` | `engine:"flag_card"` | 영국 t≈16 |
| 기록사진 카드 | `ArchivePhotoCard` | `engine:"archive"` | 의회 ≈0:07–0:12 |
| 글로우/네온 | `Bloom`, `NeonLine` | `engine:"bloom"` / `"neon"` | 딩고 t≈0:06–0:12 |
| 판 프리셋 3종 | `PlateStyle` + `basemap_style.paint_sand/sepia/blueprint` | `engine:"plate"` | 딩고 0:22 / 뉴올리언스 0:28 / 의회 0:21 |

구현상 중요한 결정(그리고 실제로 부딪힌 문제):

1. **워드마크는 지도 평면에 고정**된다. `k = hd_ref / hd(t)`로 글자 크기를 카메라에
   비례해 키우고, 앵커는 경위도 → 화면 투영점이다. 그래서 다음 비트에서
   `dive_through`로 `hd`를 줄이면 **글자 사이로 들어가는** 다이브가 된다(영국 t≈8).
   `reline='North Korea'`처럼 국가를 주면 해안선을 글자 **위에** 다시 그려
   레퍼런스처럼 타이포가 지도에 붙어 보이게 한다.
2. **평면 판의 해안선이 계단으로 나왔다.** `crop_land_mask`는 4096px 세계 래스터를
   점 샘플하므로 6° 카메라에서 15px 계단이 생긴다. `crop_land_mask_smooth`를 새로 만들어
   래스터를 `cam.k`에 비례해 블러한 0–1 장으로 샘플·임계화한다(스텝의 1/4 셀).
   `paint_parchment`는 플로우 증거 프레임에 동결돼 있어 건드리지 않고, 세피아는
   자체 페인터(`paint_sepia`)로 분리했다.
3. **`basemap_style`이 `make_episode.py` 경로에서 import 즉시 죽는 버그**가 있었다
   (`from ..paths import` 실패 → `Path(None)`). 이 때문에 판 프리셋이 에피소드에서
   한 번도 도달 불가였다. `paths`/`data/basemap_cache` 폴백으로 고쳤다.
4. **`MapLabel`은 기존 픽셀을 유지**한다(그림자 기본 없음, `pill` 스타일 그대로).
   새 옵션(`angle_deg`, `font`, `style='text'`)만 추가했다.
5. `story.instantiate_modules`가 새 엔진을 라우팅하고(워드마크·판은 `under`,
   나머지는 `over`), 모듈별 **`dur`/`t1`**을 지원한다. 훅 워드마크가 카메라가
   떠나는 순간 프레임 밖으로 자라던 문제를 `dur: 3.6`으로 정리했다.

## 3. 하우스 룰 완화 — 금지 → 측정

| 기존 | 변경 | 근거 |
|---|---|---|
| `NO_TILTED_LABELS` (X4) | **지명 한정 허용**: `MapLabel(angle_deg)`, \|8–42°\|, `style='text'`, 도형/리본 회전은 여전히 차단 | 영국 t≈49 |
| `NO_LEADER_LINES` (X5) | **`IconBubble` 스탠드만 허용**: 2–5px, 40–420px, 최대 3개 | 영국 t≈34 |
| `NO_FLAG_CARD` | **성형이 함께 있을 때만 허용**: w 108–195px + 같은 국가 성형이 0.4s 이상 동시 노출. 배지·국기 핀은 계속 차단 | 영국 t≈16 |
| (신규) | `WORDMARK_SERIF/SIZE/WORDS/CAPTION/EDGE`, `TILT_LABEL`, `ICON_BUBBLE`, `FLAG_CARD`, `ARCHIVE_CARD`, `BLOOM`, `PLATE_STYLE`, `FONT_LICENSE` | 아래 4절 |
| `HARVEST_TRACE` X4/X5 | `NOT HARVESTED` → `BOUNDED, 2026-11-15` + R1–R8 행 8개 신설 | 문서 갱신 |

## 4. 게이트가 실제로 문다는 증명 (`QA/hook_gates_proof.py`)

각 게이트마다 **결함 케이스**를 만들어 차단 문구가 나오는지 확인했다. **20/20 발화**
(`QA/hook_gates_proof.json`). 예:

| 케이스 | 나온 판정 |
|---|---|
| 산세리프 워드마크 | `WORDMARK_SERIF … 'montserrat' is not in assets/fonts (OFL set)` |
| fs 54 워드마크 | `WORDMARK_SIZE … 12% W (needs ≥42%)` |
| 15단어 워드마크 | `WORDMARK_WORDS … 15 words (cap 12)` |
| 캡션 밴드에 걸친 워드마크 | `WORDMARK_CAPTION … overlaps the caption band (1359–1370 px)` |
| 기울인 pill | `TILT_LABEL … tilted pill card — set as map type (style='text')` |
| 2° 라벨 | `TILT_LABEL … 2° (band 8–42°)` |
| 버블 2개 초과 | `TILT_LABEL` 아님 → `ICON_BUBBLE … 220 px outside 90–150` / `9 px bar` / `icon not in assets/icons` |
| 성형 없는 국기 카드 | `FLAG_CARD … no visible fill of the same country` |
| bloom strength 0 | `BLOOM has no visible effect on the bright band (0.1% < 1.5%)` |
| threshold 0.05 bloom | `BLOOM covers 95% of the frame … global lift` |
| `style='satellite'` 판 | `PLATE_STYLE … not a registered plate` |
| hd 1.2° 판 | `WARN PLATE_STYLE … below 6°` |
| 없는 사진 카드 | `ARCHIVE_CARD … is not a library image` |
| pop-in 사진 카드 | `ARCHIVE_CARD … slides only 0 px` |
| 등록 안 된 폰트 | `FONT_LICENSE … not in ASSET_LICENSES.json` |

## 5. 검증 결과 (실측)

```
run_demos()                    → 8/8 blocking 0   (network·flow·heatmap·timeline·story·boundary·label·camera)
run_demos(only=[wordmark])     → 0  (INFO widest line 69% W, BLOOM 9.7%/0.9%)
run_demos(only=[devices])      → 0  (INFO ARCHIVE 진입 186px, PLATE sepia Δ82.4·V0.53)
QA/hook_upgrade_proof.py       → 12패널 시트 (downloads/ggt_hook_upgrade_sheet.png + QA/hook_proof/)
QA/hook_gates_proof.py         → 20/20 게이트 발화
make_episode … --stills-only   → ok true, blocking 0, max_pan 0.364, max_zoom 40.0 %/s
```

`downloads/ggt_hook_upgrade_sheet.png` — 모듈 12패널(실제 렌더 프레임):

| 패널 | 실측 |
|---|---|
| 1·2 워드마크(와이드/다이브) | 최대 선폭 **70% W**, 다이브 시 k **×3.81** |
| 3 기울어진 라벨 | 34° |
| 4 손그림 타원 | — |
| 5 아이콘 버블 3개 | d 112px, 스탠드 172px |
| 6 국기 카드 | w 150px |
| 7·8 bloom off/on | gain 0.075 |
| 9·10·11 판 sand/sepia/blueprint | Δ108.2 V0.77 / Δ84.4 V0.58 / Δ27.6 V0.32 |
| 12 기록사진 카드 | w 430px, tilt −7°, 타원 마커 포함 |

`downloads/incheon_hook_upgrade_still.png` — 인천 1950 9컷(`--stills-only`):

- 1.2 / 2.6 / 3.4s: 워드마크 `Korea / Divided`(세리프, 크림, 글로우, 해안선 위 겹침) +
  1950 필 + KP 국기 카드. 카메라가 들어가며 글자가 커진다(ε 51% W @ 0.70).
- 7.0s: 38선 캘리퍼 + `North Korea` 라벨.
- 30.4s: **`Wolmido` 기울어진 세리프 지명** (−24°) — 영국 "Ireland" 문법.
- 나머지 비트는 기존 그대로(회귀 없음).

## 6. story.json 변경 내역 (`episodes/incheon_1950`)

| 비트 | 변경 |
|---|---|
| `hook_split` | `wordmark`(`Korea\nDivided`, fs150, `hd_ref`8.4, `reline` North Korea, glow14, `dur`3.6), `flag_card`(North Korea, w130, `dur`4.8), `bloom`(r18/s0.7/th0.55, `dur`4.0) 추가. 기존 `maplabel` 2개는 `parallel` 비트로 이동, 연도 필은 좌상단(`dx`−190/`dy`−250)으로 |
| `parallel` | `North Korea` / `South Korea` 라벨 이동 |
| `wolmido` | 지명을 세리프 기울임(`style:'text'`, 72px, −24°, `dxy` [0,−120]) |
| `reference` | 적용한 최신 장치 4종 주석 추가 |

**움직이지 않은 것**: 내러티브·캡션·비트 타이밍·카메라·자막. 총 길이 58.0s 그대로.

## 7. 한계·남은 사항 (사실만)

- **기록사진 카드는 인천에 적용하지 않았다.** `assets/portraits`에 히로히토·트루먼 4컷뿐이라
  한국전 사진이 없다. 라이선스(P범위 PD/LOC) 행을 먼저 추가해야 쓸 수 있다.
  모듈 자체는 `QA/hook_proof/archive_card.jpg`로 증명.
- **판 프리셋은 hd ≥ 6°에서만** 쓴다. 50m 해안선을 래스터에서 뽑기 때문에 그보다 당기면
  일러스트가 되고, 게이트가 WARN을 낸다. 인천에는 판을 적용하지 않았다(위성 문법 유지).
- **`South Korea`·`Pusan` 지명은 레이아웃 솔버가 계속 숨긴다**(수정 전과 동일, 내가 만든
  회귀 아님: `story_before.json`으로 재컴파일해 확인). `South Korea`는 두 비트 모두 `hide`,
  `Pusan`은 비트 중앙 시점에 앵커가 프레임 밖이라 `hide`다. 이건 솔버 정책 문제로 남겨 둔다.
- **스틸 1.2s의 워드마크는 카메라 이동 중이라 k<1** (0.70) — 훅 초반 0.4초는 글자가 작다.
  의도된 동작(지도 평면 고정)이지만, 첫 프레임을 최대 크기로 원하면 카메라를 더 고정해야 한다.
- 새 데모 2종은 `run_demos(only=…)`로만 실행된다. 8개 동결 클립의 QC 기록을 바꾸지 않으려고
  기본 패스에 넣지 않았다.
- QC 비용이 늘었다: 판/블룸이 있는 플랜은 `sample_labels`가 매 0.2s마다 판을 칠한다
  (인천 58s 스틸 검증 1회 ≈ 수 분). 실패가 아니라 비용.
- `tools/stills_sheet.py`는 여전히 `assets/fonts/Montserrat-Bold.ttf`를 찾고 없으면 DejaVu로
  떨어진다(시트 라벨용, 렌더 프레임에는 영향 없음). 이번 작업 범위 밖이라 고치지 않았다.

## 8. 재현 명령

```
cd /workspace/flipcut-archive/ggt_template
python3 tools/prep_fonts.py --check
python3 tools/register_fonts.py --check
python3 QA/hook_gates_proof.py
python3 QA/hook_upgrade_proof.py
python3 QA/demos_v10.py --json QA/run_demos_v10.json network flow
python3 QA/demos_v10.py --json QA/run_demos_v10.json heatmap timeline
python3 QA/demos_v10.py --json QA/run_demos_v10.json boundary label camera story
python3 QA/demos_v10.py --json QA/run_demos_v10.json wordmark devices
python3 make_episode.py episodes/incheon_1950 --stills-only --no-notify \
  --stills-at 1.2,2.6,3.4,7.0,15.0,25.8,30.4,47.6,52.0 \
  --stills-out /workspace/downloads/incheon_hook_stills
python3 tools/stills_sheet.py episodes/incheon_1950 \
  --out /workspace/downloads/incheon_hook_upgrade_still.png
```

## 9. 이번 작업에서 바꾼 파일

- 신규: `modules/refdevices.py`, `tools/prep_fonts.py`, `tools/register_fonts.py`,
  `QA/hook_upgrade_proof.py`, `QA/hook_gates_proof.py`, `QA/hook_gates_proof.json`,
  `QA/hook_proof/*.jpg`(13), `assets/fonts/**`(폰트 7 + src 6 + OFL 5 + index.json),
  `assets/flags/KR.png`, `assets/flags/KP.png`
- 수정: `modules/{story,qc,extras,basemap_style,asset_registry,__init__}.py`, `paths.py`,
  `QC_RULES.md`, `HARVEST_TRACE.md`, `REFERENCE_COVERAGE.md`, `MODULES_READY.md`,
  `ASSET_LICENSES.json`, `ASSET_LICENSES.md`, `episodes/incheon_1950/story.json`,
  `QA/run_demos_v10.json`
- 산출물: `downloads/ggt_hook_upgrade_sheet.png` (+ `.json`),
  `downloads/incheon_hook_upgrade_still.png`, `downloads/incheon_hook_stills/*.png`(9)
