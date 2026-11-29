# PR #26 — 공용 배치 구조 수정 (유닛 줄 폭·경계선 회피·리더라인) 2026-11-29

대상: `been2531/flipcut-archive` PR #26 (`fix/pr25-hormuz-typo-heading`).
사용자 지시(2026-11-29): **"그래 땜질은 하지말고"** — 편·문구 하드코딩 없이 공용 모듈로,
게이트 임계값은 그대로. 여기에 추가 지시로 **"텍스트가 그래픽이나 다른 텍스트랑 같이 있어서
시각적으로 표현이 어려운 경우 레퍼런스에서는 어떻게 했는지 알아보고 개선"** (panama t=9.8).

---

## 0. 레퍼런스 조사 — 좁고 복잡한 구간에서 GGT가 쓰는 장치

레포 안의 기존 실측 자료에서 확인했다(새 촬영 없음).

| 근거 | 내용 | 실측값 |
|---|---|---|
| `research/ggt_tier1_devices_2026-11-15.md` §1 | **리더라인 라벨** `LeaderLabel` — Diomede `kBR3Wi-fmns` 28.1s | 라벨 92px, 헤어라인 120px + 끝 점 7px |
| 같은 표 | **순위 배지** `RankBadge` — Brazil `_t8ujQL3xnY` 0.9~2.7s | 리더 56px + 끝 점 |
| `research/ggt_deep_channel_bible.md` §3-5 | Diomede 28.1s: "흰 라벨 'Diomede' + **가는 리더라인 + 점**이 마을을 지시" | — |
| `research/ggt_deep_analysis/frames/kBR3Wi-fmns_b2.png` | 실제 프레임: 라벨은 **빈 바다(어두운 위성 물)** 에 두고, 헤어라인이 마을 지붕까지 내려와 점으로 끝난다 | — |
| `research/ggt_precision/frames/uk720/t055.00.jpg` | Dublin: 라벨을 **가는 원형 링(백플레이트)** 안에 넣고 점으로 도시 지시 | — |
| `research/ggt_precision/frames/uk720/t081.50.jpg` | 번호 배지 1~4: **면 채움 위에 굵은 외곽선+그림자**로 대비 확보, 영역 중앙에 배치 | — |

정리하면 GGT의 해법은 세 가지다.
1. **빈 곳으로 빼고 헤어라인+점으로 연결** (LeaderLabel / RankBadge) — 가장 많이 쓰는 형태.
2. **백플레이트·링**으로 배경과 분리 (Dublin 원형 링).
3. **면 채움 + 굵은 외곽선**으로 텍스트가 배경 위에서도 읽히게 (UK 번호).

우리 채널의 확정 스타일은 "박스 없는 100% 순수 지도형"이므로(2026-11-24 확정) 2번(백플레이트)은
쓰지 않고, **1번(리더라인)을 공용 장치로 내재화**했다. 3번은 이미 지도 라벨의 검은 스트로크+그림자가
담당한다.

## 1. 콜아웃/숫자 블록이 화면 밖으로 잘림 (hormuz t=30.5)

**원인**: `LabelSmoother`가 예약·클램프에 쓰는 박스 폭을 `text_size(req["text"], font)`로 쟀다.
숫자 블록은 주 줄(`20%`) 아래 보조 줄(`of world LNG`)이 더 넓은데, 보조 줄 폭은 어디에도
반영되지 않아 박스가 실제로 그려지는 블록보다 좁았다. 좌우 안전 여백(`edge_margin_px`) 클램프가
좁은 박스 기준으로 끝나 보조 줄 왼쪽 `o`가 프레임 밖으로 나갔다.

**수정(공용)**
- `episode_render.op_number`: `text_styles.ink_size(kind, text, sub, tilt)`가 돌려주는 **실제 블록 폭**을
  `block_w`로 요청에 실어 보낸다(`block_h`는 이미 있었음).
- `modules.LabelSmoother.place` / `_separate_numbers`: 예약·잉크·클램프 박스 폭을
  `max(text_size, block_w)`로 잡는다 → 클램프가 **실제 전체 라인 폭** 기준으로 동작한다.
- 블록이 안전 여백 안으로 들어올 수 없으면(클램프 예산 초과) 예전처럼 **그리지 않는다**(잘린 채 그리지 않음).

## 2. 라벨/주석이 해안선·국경선·영토 하이라이트 위에 겹침 (hormuz t=51.8, panama t=9.8)

**원인**: 배치 후보 평가기가 자산 박스와 항로 폴리라인만 장애물로 봤다. 베이스 플레이트가 긋는
**밝은 해안선/국경 헤어라인**과, wash 비트가 그 위에 다시 그리는 **영토 하이라이트 외곽선**은
아무도 보지 않았다.

**수정(공용)**
- `label_layout.BoundaryInkMap`: 플레이트에서 흰색 톱햇(top-hat)으로 **얇고 밝은 선**만 분리해
  셀 격자 밀도 맵으로 만든다(모래사장·사막처럼 넓게 밝은 면은 선이 아니므로 제외). `cover(box)`는
  박스가 경계선을 얼마나 지나는지 0~1로 돌려준다.
- `BoundaryInkMap.with_strokes()`: wash 비트의 **영토 외곽선 폴리라인**(화면 좌표)을 같은 맵에
  더한다. 즉 플레이트 경계선 + 이번 프레임에 덧그려지는 하이라이트 외곽선을 한 장애물로 본다.
- `LabelSmoother.place`: 후보 점수 = `max(자산 겹침, 항로 겹침) + edge_ink_penalty × 경계선 피복`.
  `EDGE_EPS`(3%) 미만은 안티에일리어싱으로 보고 0 처리. 임계값·게이트는 건드리지 않았다.
- 결과: 흰 글자가 흰 선 위에 서지 않고, 살짝 옆(빈 바다/육지)으로 물러난다.

## 3. 리더라인 — 물러난 라벨을 지목 지점에 다시 붙임

레퍼런스 1번 장치를 그대로 옮겼다.

- `label_layout.leader_line(box, anchor, max_len, gap_px)`: 라벨 박스에서 앵커에 가장 가까운 변의
  점에서 `gap_px`(8px) 밖에서 시작해 앵커까지 **직선 헤어라인**. `max_len`(120px, Diomede 실측)을
  넘으면 그리지 않는다(그 거리부터는 "저기를 가리킨다"로 읽히지 않는다).
- `LabelSmoother`: 라벨이 **자기 op가 요청한 위치에서 `leader_trigger_px`(36px) 이상 물러났을 때만**
  리더를 붙인다. 선체 위 ident 태그처럼 처음부터 그 자리가 지정된 라벨은 리더가 없다(트리거 0).
- `episode_render._draw_leader`: 어두운 케이싱 4px + 흰 헤어라인 2px + 앵커에 7px 점(레퍼런스 실측).
  타이포 레이어에 그려서 캡션 밴드 알파에 흐려지지 않는다.
- 토큰은 `rules.yaml label_visibility`: `leader_trigger_px: 36`, `leader_reach_px: 120`, `leader_gap_px: 8`.

## 4. `qc_motion_strip.measure_shadow_offsets()` 오측정 제거 (hormuz shadow_offset_std_px 5.4 FAIL)

**원인**: 클러스터 9개 중 2개가 **이웃 글자의 스트로크/그림자**를 자기 그림자로 읽었다
(왼쪽 끝 `G`가 `dx=16.75`; 실제 그림자는 2.0~3.9px). 또 하나는 밝은 해안선이 halo 안에 들어와
배경 대비 기준 자체가 흔들렸다.

**수정(구조)**
- `SHADOW_HALO_R(4) + SHADOW_STROKE_R(2)` = 6px 안에 **다른 글자 잉크**가 있으면 그 dark 픽셀은
  그 글자의 스트로크/그림자로 보고 측정에서 제외한다(넓은 창에서 이웃 성분을 dilate해 판정).
- halo 안에 **배경보다 40 이상 밝은 선**이 있으면(해안선·국경 헤어라인) 그 클러스터는 측정하지 않고
  `skipped_boundary`로 기록한다.
- 판정 통계는 `summarize_shadow_offsets(samples, rules)`로 뽑고 **임계값(2.5 / 4.5px)은 그대로**다.
- 실측: CI 렌더(`run_46214952304/hormuz/hormuz_strait.mp4`) → 클러스터 7개, `std=(1.23, 0.55)` **PASS**
  (이전 9개, `std=5.4` FAIL). `skipped_boundary=11`, `neighbour_trim=14`.

## 5. 부수적으로 고친 공용 결함 (전부 구조)

- **새로 나타나는 라벨은 최종 위치에서 나타난다**: 화면에 없던 라벨을 eased hop으로 끌어오면
  이동 중 다른 라벨/밴드를 지나 매 프레임 `snap`이 찍혔다(hormuz t=50: 6회, 게이트 허용 3회).
  `tr.drawn == False`면 선택된 오프셋에서 바로 시작한다.
- **snap 카운트**: 이미 목표에 서 있는 프레임을 snap으로 세지 않는다(같은 원인).
- **숫자-지명 간격 검사**: `moved` 후보 판정이 y축 거리만 봐서 대각 이동이 drift 예산을 넘었다
  (96 → 103.6px). 반경 거리로 바꾸고, 학습된 ink gap 4px을 적용했다.
- **숫자 세로 밴드**: `G-NUM-ZONE`은 숫자 바닥이 캡션선에서 12% 위에 있어야 한다고 보는데
  배치는 그보다 100px 아래까지 허용했다. 배치가 자기 게이트를 지키도록 `number_band`를 gate와
  같은 값으로 맞췄다.
- **`ci_sheet.py` 휴대성**: CI 커밋이 `/usr/share/fonts/...`와 `["ffmpeg"]`를 직접 넣어
  `test_no_hardcoded_machine_paths`가 깨져 있었다 → `ggt_env`의 `ffmpeg()/ffprobe()/font_path()`로 교체.

## 6. 검증

| 항목 | 결과 |
|---|---|
| `pytest -q flipcut/timelapse/ggt_learning/tests` | **239 passed** (신규 9: `tests/test_pr26_structure.py`) |
| `build_learned_bot_requests.py --check` | `OK: 6 learned tables byte-exact` |
| `--qc-only` hormuz_strait | label_qc **PASS**, bot_qc **PASS**, tags **PASS** |
| `--qc-only` panama_canal | label_qc **PASS**, bot_qc **PASS**(WARN 2: 기존 G-NUM-ANCHOR·G-REF-CUT) |
| `--qc-only` red_sea | label_qc **PASS**, bot_qc **PASS**(WARN 2: 동일) |
| `qc_motion_strip.py` (CI hormuz mp4) | WARN(PASS 12 / WARN 3 / **FAIL 0**), `shadow_offset_std_px 1.23 PASS` |
| 단컷 재렌더 | hormuz 29~32s, 50~53s, panama 8~11.5s |

비교 시트: `downloads/flipcut_hormuz_fix_compare.jpg`(호르무즈 2건),
`downloads/flipcut_pr26_placement_compare.jpg`(3건 + Diomede 레퍼런스 프레임).

## 7. 남은 것 / 한계

- `Pacific`은 여전히 `Panama` 바로 아래에 붙어 있다 — 두 라벨의 스펙 앵커(PACIFIC 지오 포인트)가
  원래 그 자리여서 배치로는 벌릴 수 없다. 벌리려면 스펙의 라벨 앵커를 손대야 한다.
- 리더라인은 그림자 QC처럼 "레퍼런스 분포"로 검증할 실측이 아직 없다(길이 상한만 Diomede 120px).
  다음 단계에서 GGT 리더라인 프레임을 여러 장 재서 길이/점 크기 분포를 학습 테이블로 넣는 것이 맞다.
- `G-TXT-CONTRAST`는 표본 10개 중 1개가 2.99로 기준 3.0에 붙어 있다(이번 수정 후 PASS). 배경 밝기까지
  후보 점수에 넣는 것은 다음 작업.
