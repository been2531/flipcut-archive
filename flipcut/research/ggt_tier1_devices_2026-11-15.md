# 1티어 장치 이식 + 80초 포맷 + 카메라 전환 — 2026-11-15

로컬 `/workspace/flipcut-archive/ggt_template`만 수정. **커밋·원격 푸시 없음, MP4 렌더 없음**
(`--stills-only` + 모듈 스틸만). 근거: `work/ggt_deep_channel_bible.md` §2-2·§3·§4·§5,
프레임 원본 `work/ggt_deep_analysis/frames/`.

---

## 0. 한 줄 요약

천만 뷰 7편이 쓰는 **장치 10종**을 `modules/refdevices.py` 정식 핸들러로 이식하고,
**80초 포맷(75~95초, 중앙 82초)**·**3초 오프닝 리듬**·**전환 문법**을 코드·게이트·
스펙 스토리로 정합시켰다. 신규 게이트 13종(장치 9 + 포맷 3 + 훅 1)이 실제로 문다는 것은
음성 테스트(`QA/tier1_gates_proof.py`)로 확인했고, **82초 스펙 스토리(`QA/tier1_80s_story.json`)가
`blocking 0`**, **기존 데모 8편 + wordmark/devices `blocking 0`**, **인천 1950 `--stills-only`
`ok true / blocking 0`** 회귀 없음을 실측했다. 검증 시트는 `downloads/ggt_tier1_devices_sheet.png`
(18패널, 실렌더 프레임 + 요소에서 읽은 실측값).

---

## 1. 무엇을 이식했나 (장치 10종)

| 장치 | 생성자 / `story.call_module` | 근거 프레임 | 확인한 실측 |
|---|---|---|---|
| 해치(빗금) 성형 | `HatchedFill` / `hatched_fill` | Spain `f3DnZlduEoE` 0.84s·10s | 각도 45°, 20px 간격, 3px 선, 대각 빗금 + 흰 외곽선, 프레임의 20.2% 덮음 |
| 카운트업 + 픽토그램 행 | `CountUpPictogram` / `countup_pictogram` | 80% Line `p5DfhG_DKSk` 0.6~2.7s | 0→27% 카운트, 행 0→3/10 채움, 행 폭 79%W, 아이콘 `assets/icons/silhouette/person_white.png` |
| 빨간 취소선 | `StrikethroughLabel` / `strike_label` (+ `MapLabel(strike=)`) | Caspian `xGmyqt_Ild0` 2.75s | "Sun"이 아니라 **지정 단어("Sea")만** 덮음 40%, 선 12px, 역할색 `#C11C12` 계열 |
| 측정 화살표 | `MeasureArrow` / `measure_arrow` | 27 Years `mtXDt-TJht4` 55.1s | 베링해협 두 곶 89.2km, 화면 642px, 143°, 라벨 수치 = 좌표 대권거리(자동) |
| 순위 배지 | `RankBadge` / `rank_badge` | Brazil `_t8ujQL3xnY` 0.9~2.7s | `#1`→`#5` 스왑(3.0s), 노란 역할색, 리더 56px + 끝 점 |
| 키네틱 강조어 + 역할색 | `KineticEmphasis` / `emphasis` | Spain 1.65s | 250px "NOT"(역할 red), 흰 외곽선 + 붉은 글로우, 71%W, 서브라인 "as simple as it looks" |
| 육각 사진 인셋 | `HexInset` = `ArchivePhotoCard(shape='hex')` | 27 Years 0.2s | 470px, 흰 테두리 22px, 그림자, 기울기 0(스틸 카드) |
| 리더라인 라벨 | `LeaderLabel` / `leader_label` | Diomede `kBR3Wi-fmns` 28.1s | "Diomede" 92px, 헤어라인 120px + 끝 점 7px |
| 다크 그레이딩 판 | `PlateStyle('dark')` (`basemap_style.paint_dark`) | Spain 10.0s | mean V 0.08, Δ45.9, 회색 해안선 |
| 오프닝 훅 프리셋 | `opening_hook(kind=…)` / `story.opening_hook` | Darien `ulmKClgP85g` 0.21/0.84/1.66/2.61s | 0~2.61s 카메라 3회 이동(pan 0.04→0.09H, zoom 1.10→1.17×), 0.0s 자막, 지도 밖 장치 1개 |

역할색은 규칙으로 고정했다(`refdevices.role_color`): **빨강 = 금지·정정, 노랑 = 순위·경로,
시안 = 수치**, 나머지는 본문 흰색. 자막은 `{num:80%}` 마크업으로 토큰에 역할을 줄 수 있고,
렌더러가 마크업을 걷어내고 해당 토큰만 역할색으로 칠한다(`story._apply_captions`).

## 2. 80초 채널 포맷 (bible §2-2 근거)

| 시기 | 편수 | 길이 중앙값 | 정확히 60초 |
|---|---|---|---|
| 2024 Q1~2025 Q3 | 108 | 60초 | 87 |
| 2025 Q4 | 12 | 82.5초 | 0 |
| 2026 Q1~Q4 | 48 | 85.5 / 83 / 77.5 / 81.5 | 0 |

`story.fmt` → `FORMAT_80S(band 75–95, ideal 82, min 60, max 114, plates 2, hook 2–4/3s)`,
`FORMAT_60S(40–62, ideal 60, min 30, max 70, plates 1)`. `story.json`의 `total`이 70초
이상이거나 `"format": "80s"`이면 80초 포맷으로 판정하고, 카메라 프리셋을 `living`으로 올린다.
58초 인천·46초 호르무즈는 `WARN legacy`로만 남고 **차단되지 않는다.**

리듬 규칙 3개를 게이트로 옮겼다:
1. `HOOK_3S` — 0.0s 자막 / 0~3s 카메라 이동 2~4회 / 0~3s 지도 밖 비주얼 1개↑
2. `PLATE_SWAPS` — 60초+ 는 판 교체 최소 2회(스펙 스토리는 sepia→dark→blueprint 3회)
3. `LOOP_RETURN` — 마지막 10초가 오프닝 구도로 복귀(pan 0.00H, zoom 1.69×) 또는 펀치라인 장치

## 3. 카메라·전환 (요청 "카메라 이동 및 전환은 엄청 신경 써야 해")

1. **3초 오프닝 리듬** — `plan_glides(hook_k=1.0)` 경로를 새로 만들었다. 스토리가
   `cam_shots`(0.21/0.84/1.66/2.61s)를 주면 합성 1.7× 훅 줌을 만들지 않고 첫 샷 자세에서
   시작한다. 키 사이(정션)에는 `chain_ease`(CHAIN_KEEP 0.62)를 **양쪽에** 적용해
   정지 없이 이어지게 했고, 이징은 정션에서도 0으로 떨어지지 않는다. 정션 판정은
   **0~3.05초 창 안에서만** 적용한다 — 전 구간에 적용했더니 인천 1950의 peak pan accel이
   1.18 → 1.44 H/s²로 올라 `CAM_SMOOTH`가 물었다(회귀 실측).
2. **홀드 구간 살아있는 움직임** — `camera.preset: "living"` = pan 0.012 H/s · rot 0.34°/s ·
   roll 3.2 · **breath 0.013 log/s**(단조 푸시). 지터 0을 유지하려고 호흡은 되돌아오지 않는
   단조 곡선이고, 홀드 총 드리프트는 **프레임의 2%**로 클램프했다. 19초 홀드가 0.29H를
   끌고 가다 0.55초 스냅에서 놓아주면 1.4H/s·17.9H/s²가 나왔다(실측). 그래서 **다음 이동이
   0.8초 미만인 홀드는 정지**하고, 오프셋 해제는 반코사인(양끝 기울기 0)으로
   `|offset|·π/(2·0.6·PAN_CAP)`초 안에 끝낸다.
3. **전환 문법** — 비트별 `transition: glide | snap | cut`.
   - 지역 이동 = 기본 `glide`
   - 대조/반전 = `snap`(0.55초에 예산을 몰아 쓰되 캡을 넘으면 `plan_glides`가 일반 글라이드로
     되돌리고 `TRANSITION`이 WARN으로 알린다) 또는 `cut`(+공장 flash-burn 자동 배치)
   - 판 교체 = 창을 0.6초 겹쳐 `draw_plate`의 `env` 크로스페이드(갭이 있으면 게이트가 잡음)
4. **정량 검증 유지** — `CAM_SMOOTH`(pan 0.35H/s, zoom 40%/s, accel 1.2H/s²),
   `CAM_JITTER`(dwell 반전 0, velocity/rot spike 0), `BANK_CAP`(±8°) 모두 통과.
   시트 17번 패널에 0.2/0.9/1.7/2.7초의 카메라 중심(lon/lat)과 `hd`, 홉별 pan(H)/zoom(×)를 수치로 넣었다.

## 4. 검증 (실측)

```
run_demos()                        network flow heatmap timeline boundary label camera story → 8/8 blocking 0
run_demos(only=['wordmark'])       blocking 0 (widest line 72% W, BLOOM 9.7%/0.9%)
run_demos(only=['devices'])        blocking 0 (ARCHIVE 186px, PLATE sepia Δ82.4·V0.53)
run_demos(only=['tier1'])          blocking 0  ← 신규 82초 스펙 스토리
make_episode episodes/incheon_1950 --stills-only   ok true / qc blocking 0 / asset_reuse 0
QA/tier1_gates_proof.py            신규 게이트 발화 확인 (아래 5절)
QA/tier1_devices_proof.py          18패널 시트 + JSON 실측
```

82초 스펙 스토리(`QA/tier1_80s_story.json`, 파나마 다리엔)의 QC 출력 요지:
- `DURATION 82.0s 80s: band 75–95 (ideal 82), hard ends 60/114 → in`
- `PLATE_SWAPS 3 plate change(s) ['sepia','dark','blueprint']`
- `LOOP_RETURN closing frame returns to the open (pan 0.00H, zoom 1.69×)`
- `HOOK_3S first caption at 0.00s` / `3 camera move(s) in 0–3s: 0.00→0.84 pan 0.09H zoom 1.26×,
  0.84→1.66 pan 0.15H zoom 1.28×, 1.66→2.61 pan 0.06H zoom 1.00×` / `off-map: factory_archive, factory_leaderlabel`
- `TRANSITION build_gap glide 2.58s / turn_measure snap 0.55s pen 0.04H zoom 1.09× / close glide 2.76s`
- 장치: `HATCH_FILL Panama 45°/20px/3px 4.6%`, `HATCH_FILL Colombia 45°/24px 29.4%`,
  `COUNTUP_PICTO 0→27% row 0→3/10 78%W`, `STRIKE_LABEL 12px over Canal 40%`,
  `MEASURE_ARROW 213px 63° 99.2km`, `RANK_BADGE #1 fs64 leader 56px 1 swap`,
  `EMPHASIS NO ROAD role no fs170 45%W`, `HEX_INSET 470px border 22px`,
  `LEADER_LABEL Panama 60px / Darien 120px`, `PLATE dark Δ42.4 V0.08`

## 5. 게이트가 실제로 무는지 (음성 테스트)

`QA/tier1_gates_proof.py`가 결함 케이스를 만들어 **차단 문구가 실제로 나오는지** 확인한다
(INFO 접두 줄은 통과로 세지 않는다). 결과 `QA/tier1_gates_proof.json` **27/27 PASS**.
케이스: 해치 각도 0°(스트라이프) · 간격 4px · 선 9px · 같은 색 두 나라 · 픽토그램 5개 ·
없는 아이콘 · 카운트업 정지 · 화면에 없는 단어 취소선 · 취소선 노랑 · 측정 라벨 불일치 ·
순위 0 · 스왑 0.05초 간격 · 강조어 120px · 금지 비트에 노랑 강조어 · 강조어가 자막 밴드 침범 ·
육각 테두리 4px · 없는 사진 · 리더라벨이 자막 밴드 · 0.0초 자막 없음 · 3초 내 이동 1회 ·
지도 밖 장치 0개 · 120초 · 65초(80초 선언) · 46초 레거시는 **차단되지 않아야** 함 ·
판 1회 · 마지막 10초가 다른 곳 · 반전 비트가 긴 글라이드(WARN).

## 6. 바꾼 파일

- 신규: `QA/tier1_devices_proof.py`, `QA/tier1_80s_story.json`, `QA/tier1_gates_proof.py`,
  `QA/tier1_gates_proof.json`, `work/ggt_tier1_devices_2026-11-15.md`(이 문서)
- 수정: `modules/refdevices.py`(장치 10 + 역할색 + 프리셋), `modules/extras.py`
  (`MapLabel(strike=…)`), `modules/basemap_style.py`(`paint_dark`, BASEMAP_STYLES),
  `modules/core.py`(`chain_ease`/`segment_ease`, `living` 프리셋 + `hold_breath`,
  `HOLD_DRIFT_MAX_H`, 드리프트 해제 반코사인, `plan_glides(snap=)`·`hook_k<=1.0` 경로,
  `_plan_hook` 분리), `modules/story.py`(장치 라우팅·`landing_tier`, `cam_shots`,
  `transition`, `format`/`format_report`, `apply_opening_hook`, 캡션 역할 토큰,
  `t1/dur` kw 충돌 수정), `modules/qc.py`(장치 게이트 8 + `HOOK_3S`/`DURATION`/
  `PLATE_SWAPS`/`LOOP_RETURN`/`TRANSITION`, `tier1` 데모, 라벨 샘플링에서 grade/fx 스킵),
  `QC_RULES.md`(3개 절 추가)

## 7. 남은 한계 (사실만)

- **오프닝 줌 폭**: 레퍼런스는 2.7초에 ~8× 풀아웃을 하지만 우리 `CAM_SMOOTH`(40%/s)는
  같은 시간에 1.4×까지만 허용한다. 프리셋은 3회 이동·0.0s 자막·지도 밖 장치를 지키고
  줌 폭은 캡 안으로 줄였다. 늘리려면 캡을 완화해야 하고, 그건 별도 결정이다.
- **스냅·컷의 정의**: 엔진에 하드 컷(텔레포트)은 없다. `cut`은 0.55초 스냅 + flash-burn이며,
  0.55초에 캡을 넘는 이동이면 게이트가 WARN하고 일반 글라이드로 되돌린다.
- **다크 판의 행정 경계**: Spain 10초 프레임은 주(州) 내부 경계까지 보여주지만 우리에겐
  admin-1 벡터가 없다. 다크 판은 해안선만 그린다.
- **데이터랩(경도 ±180)**: `MeasureArrow`는 경도가 ±180을 넘는 두 점(디오미데 본섬 등)에서
  화면 투영이 끊긴다. 시트 6번은 같은 해협의 두 곶(168°W·169°W)으로 그렸다.
- **`HexInset`은 슬라이드 연출 없음**(레퍼런스도 스틸). `ARCHIVE_CARD`의 "30px 이상 진입"
  규칙에서 면제했고 별도 `HEX_INSET` 게이트가 크기·테두리·출처를 본다.
- **인천 1950에는 새 장치를 적용하지 않았다**(회귀 확인만). 58초 컷에 80초 포맷 게이트는
  `WARN legacy`로만 붙는다.
- **BASEMAP_RES WARN**: 82초 스펙의 7~8° 비트는 4096px 세계 판을 22× 업샘플한다
  (WARN, 차단 아님). 지역 판(`data/basemap_cache`)을 깔면 해소된다.
- 스펙 스토리의 **27%·#1/#5는 구조 시연용 값**이다(발행용 주장 아님). 거리 수치는
  좌표에서 계산되므로 그대로 사실이다.
