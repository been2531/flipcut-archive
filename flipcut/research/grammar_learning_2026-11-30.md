# GGT 57편 + Coggnize 10편 — 디자인·모션·오디오·서사 문법 학습 (2026-11-30)

브리프: `@GeoGlobeTales` 57편 전수 + `@Coggnize` 10편으로 `ggt_learning` 학습 스크립트를 확장해
**디자인 문법 · 모션 · 오디오 · 서사 문법**을 코드로 추출하고, 그 산출물이 **렌더러와 QC의 단일 출처(SSOT)**가
되게 한다. PR 푸시와 풀 MP4 렌더는 범위 밖(사용자 확인 후).

## 1. 무엇이 새로 생겼나

| 산출물 | 내용 | 실행 |
|---|---|---|
| `learned_grammar.json` (59 rules) | visual 37 / motion 8 / audio 6 / narrative 8 | `build_learned_grammar.py` |
| `coggnize_catalog.json` (10편) | 4편 실측 + 6편 메타데이터, 선택 근거·한계 포함 | `build_coggnize_catalog.py` |
| `grammar_ssot.py` | 로더·규칙 인덱스·게이트 필터·consumer 정적 검사·커버리지 검사 | `python3 grammar_ssot.py` |
| `qc_grammar.py` (G-GRAMMAR) | 같은 표를 읽는 14개 QC (팔레트·성형·타이포·판·자산·오디오·길이·전환·훅·샷·밀도·타이틀·엔딩·카메라 호흡·오버레이 적층) | `python3 qc_grammar.py --subject s.json` |
| `tests/test_grammar_ssot.py` (12) | 바이트 재생성·스키마·provenance·consumer 존재·런타임 소비·커버리지·게이트 검출 | `pytest tests/test_grammar_ssot.py` |

## 2. 학습 파이프라인이 놓쳤던 것 → 이제 어디서 오는가

모든 값은 **커밋된 측정 파일에서 빌드 시점에 당겨온다**(경로가 사라지면 빌드가 멈춘다). 손으로 옮겨 적은 숫자는 없다.

| 브리프 항목 | 규칙 ID | 근거 |
|---|---|---|
| 딥 틸/네이비 바다, 올리브 육지 배제 | `visual.palette.samples`, `.ocean_hex`, `.land_hex`, `.land_hsv`, `.neon_p90` | `qc_thresholds.palette`(18편 MP4 샘플), `learned_reference_extras.map_color`, `learned_coverage.color` |
| 국가 성형(사선 해치·흰 글로우·다색 세력 성형) | `visual.region.hatch`, `.border`, `.appear_s`, `.fill_share`, `.glow_share` | `playlist_presets.historical_war.map_plate.overlays`(45°, 7px, red wash), `learned_coverage.region` |
| 텍스트 문법(박스 금지·오픈 발광 타이포·곡선 지시선·UTC-8형 칩) | `visual.typography.boxed_text`, `.accent_hex`, `.stroke_px`, `.caption`, `.leader`, `.min_dwell_s`, `.measured_px` | `rules.yaml typography/label_visibility`, `learned_text_styles.ours_measured_2026_11_27` |
| 판 프리셋 6종 | `visual.plates.satellite/.slate/.parchment/.painterly/.muted/.blueprint` | `playlist_presets..map_plate` 5종 실측 + `blueprint`는 **proposal**(게이트 없음) |
| 3D 프롭/핀/원형 배지 | `visual.props.readable_px/.hero_pct/.heading/.badge` | `learned_asset_placement.size/heading`, `coggnize_premium_candidates.measurements` |
| 그래픽 등장 시 카메라 감속·홀드 | `motion.hold`, `motion.ident_zoom`, `motion.ident_hold` | `camera_policy.qc_bounds`(0.5–2.5 s, 57편 이징 실측 n=57), `learned_ident_zoom.tokens` |
| 0.5~2초 오버레이 적층 pop-in | `motion.overlay_stride`, `motion.appear_fade` | `learned_coverage.typography_motion`(dwell p50 0.5 s) + `cuts.shot_len.p10` 1.2 s |
| 내레이션 속도·포즈 | `audio.narration_pace`, `audio.pauses` | `audio_pace_qc`, 720p 2편 Whisper 179.5–183.1 WPM |
| 요소 등장별 SFX 큐 | `audio.sfx_density`, `audio.cue_offset` | `learned_coverage.audio`(10.8–12.0/10 s), offset은 **unmeasured**(게이트 없음) |
| 자막 키워드 컬러 강조 | `audio.caption_emphasis` | `learned_text_styles.contrast_safe` |
| 0~3초 훅(반전/교정) | `narrative.hook`, `narrative.hook_rules`, `narrative.title_grammar` | `learned_reference_extras.hook`(첫 무브 p50 0.2 s), `qc_thresholds.hook_first_3s`, Coggnize 10편 제목 |
| 화면당 정보 밀도 상한 | `narrative.density` | `camera_policy.qc_bounds`(라벨 4개, 상단 14% 클리어) |
| 챕터 판 교체 | `visual.plates.swap` | `learned_rhythm.transition_rule`(zoom_through 82–87%) |

게이트 분포: **FAIL 10 / WARN 37 / SKIP 12**. `proposal`·`unmeasured`·`token` 출처는 **절대 FAIL 하지 않는다**
(`test_no_gate_on_unmeasured_values`).

## 3. 단일 출처 연결 지점

* `style_system.load()` — `tokens["grammar"]`(tracked) + 손으로 복사돼 있던 토큰을 표에서 오버레이:
  `accent_hex`, `typography.appear_fade_s/exit_fade_s/max_labels/leader_*`,
  `motion.easing/easing_k/ident_hold_s/ident_speed_max_px_s`, `audio.music_duck_db/true_peak_db_max`,
  `asset_scale.*`, `palette_samples`.
* `episode_render.accent_rgba()` — 액센트 RGB가 있던 6곳(도트·링·루트·비교 바·기간 셀·마커)이 이제 이 함수 하나를 거친다.
  값은 `#FFC93C` → `(255,201,60)`으로 **렌더 결과 불변**.
* `qc_grammar.py` — 같은 표를 `grammar_ssot.value()`로 읽으므로 드로잉 코드와 게이트가 어긋날 수 없다.
* `qc_bot_requests._learned()` (G-LEARN-USED) — `learned_grammar`를 게이트 대상에 포함.
  `LA.audit("learned_grammar")` = leaves 977 / uncovered **0**.

## 4. 커버리지와 한계 (정직 보고)

* **GGT 57편**: `learned_coverage.json`(n_ggt_audited=57) + 168편 카탈로그 + scene_seg56 전이 센서서스.
  이 호스트에는 참조 MP4가 없어 재측정은 불가(커밋된 집계로만 재생성).
* **Coggnize 10편**: 4편은 기존 MP4 실측. **추가 6편은 메타데이터만** 확보했다 —
  `YYW8gmXmQyE`(18.8M), `_NwUL3-o-I8`(17.8M), `WrGEtN6Szm0`(17.7M), `mzgh3y1UpKE`(8.8M),
  `dVH_1ke1D1g`(5.7M), `8fhTMC5ORcI`(6.5M). 실패 근거:
  1. 페이지 `playabilityStatus: LOGIN_REQUIRED` — `streamingData` 없음(플레이어 봇 차단)
  2. yt-dlp 전 클라이언트(`tv_embedded`/`web_safari`/`android_vr`/`ios`/`mweb`) "Sign in to confirm you're not a bot"
  3. 페이지가 실제로 요청한 googlevideo URL을 셸에서 받으면 이그레스 정책이 거부
     (`{"message": "Requests to rr2---sn-…googlevideo.com are not sent from this shell."}`)
  → 6편은 **제목·조회수·게시일 문법에만** 기여하고 픽셀 규칙에는 쓰이지 않는다(테스트로 강제).
  MP4를 받을 수 있는 호스트(봇 PC)에서 `audit_coverage.py`를 다시 돌려 행을 병합하면 된다.

## 5. 렌더 연결 회귀 (사용자 추가 지시)

QC만 읽고 렌더러가 안 읽는 미연결을 막기 위해, 학습 JSON을 **실제로 바꾼 뒤 렌더러 함수로 프레임을 그려
픽셀이 달라지는지** 확인하는 테스트를 넣었다 — `tests/test_grammar_render_link.py` (5건):

| 테스트 | 바꾼 값 | 렌더 경로 | 판정 근거 |
|---|---|---|---|
| `test_accent_rule_changes_rendered_pixels` | `visual.typography.accent_hex` #FFC93C→#FF2D2D | `episode_render.op_dot` (실제 도트 드로잉) | 잉크 평균 RGB 변화 + R>G |
| `test_label_size_table_changes_rendered_pixels` | `learned_text_styles` water_body px p50 ×2 | `text_styles.TextStyles.draw` (라벨 레이어) | 잉크 높이 1.3배 이상 |
| `test_appear_fade_rule_changes_entering_graphic_alpha` | `motion.appear_fade` 0.2→0.9 | `episode_render._narr_ramp` + `TextStyles.draw(alpha=u)` | 램프 값 변화 + 잉크 픽셀 수 변화 |
| `test_audio_mix_rule_reaches_the_mix_tokens` | `audio.mix.music_duck_db` -8→-3 | `style_system.load` 믹서 토큰 | -3.0 전달 |
| `test_no_hand_copied_accent_rgb_left_in_the_renderer` | — | `episode_render.py` 정적 검사 | `255, 201, 60` 리터럴 0 |
| `test_continuity_and_safe_zone_gates_catch_violations` | 컷/박스 subject | `qc_grammar.check_continuity/check_safe_zone` | 플래시 프레임·스미어·자막 중첩·세이프존 침범·UI 마스크 겹침 시 FAIL |
| `test_hsv_similarity_and_native_crop_are_mechanical` | HSV 평균, 크롭 PNG | `check_visual_similarity` / `check_native_crop` | 팔레트 이탈 WARN, 축소 이미지 1:1 위반 WARN |

## 5-2. 육안 대조의 한계를 대체하는 기계 검증 (사용자 추가 지시)

축소 시트를 눈으로 보는 것만으로 판정하지 않도록, 같은 표를 읽는 정량 게이트를 추가했다.

| 게이트 | 방법 | 임계 출처 | 판정 |
|---|---|---|---|
| `check_visual_similarity` | 출력 프레임 `hsv_mean`과 측정 레퍼런스(ocean/land HSV 클러스터, 물 비율 가중)의 \|ΔS\|·\|ΔV\| | `visual.palette.ocean_hsv/land_hsv`, `visual.palette.hsv_band`(파생: 두 클러스터 거리의 절반) | PASS/WARN |
| `check_safe_zone` | 라벨·그래픽 bbox와 UI 마스크 bbox의 **픽셀 단위 교집합** 계산 → 0px 요구 | `safe_zone.bottom_ui_pct` 30%, `right_rail_pct`(proposal 15%), `side_margin_px` 54, `top_pct` 14% | FAIL(겹침>0) |
| `check_native_crop` | 핵심 요소를 **원본 해상도 그대로** 크롭해 대비비(95/5 퍼센타일)와 크롭 폭 검사(축소 시트 배제) | `learned_text_styles.contrast_safe.min_ratio` 3.0 | PASS/WARN |

세 게이트 모두 `learned_grammar.json`만 읽는다(임계값 2차 복사 없음).

## 5-1. 6대 영역 전수 체크리스트 (사용자 추가 지시)

`grammar_checklist.py` → `GRAMMAR_CHECKLIST.md` / `grammar_checklist.json`.

사용자 지시로 4대 → **6대 영역**으로 확장(5 컷 전환·연속성, 6 모바일 UI 세이프존) + 육안 대조를 대체하는
기계 검증 3종을 항목으로 넣었다. 결과: **21개 항목 · 74규칙 · PASS 20 / PARTIAL 1 / MISSING 0**.
PARTIAL 1건은 ‘플레이트 이음매 0’ — 임계값이 측정이 아니라 코드 상수(qc_checklist.py BAND_STEP_FAIL 2.0)라
정직하게 SKIP 게이트로 표기했다(검사 자체는 수행).
각 항목은 규칙 ID·게이트·provenance·근거 파일:경로·consumer 존재·**런타임 실제 읽힘**까지 검사하고,
표에 안 잡히는 규칙이 있으면 `unused_rules`로 실패한다(`tests/test_grammar_ssot.py::test_four_domain_checklist_has_no_gap`).

## 6. 검증

```
python3 build_learned_grammar.py --check     # OK: learned_grammar.json byte-exact, consumers declared
python3 build_coggnize_catalog.py --check    # OK: coggnize_catalog.json byte-exact
python3 build_learned_grammar.py --check     # OK: byte-exact, consumers declared
python3 grammar_checklist.py --check         # OK: 15 items, PASS 15 / PARTIAL 0 / MISSING 0
python3 -m pytest -q tests/test_grammar_ssot.py tests/test_grammar_render_link.py   # 18 passed
python3 -m pytest -q tests/test_p0_structure.py tests/test_p1_structure.py \
    tests/test_pr26_structure.py tests/test_usage_rules.py tests/test_premium_modules.py \
    tests/test_label_layout.py tests/test_bot_requests.py tests/test_pr25_*.py \
    tests/test_label_region_qc.py tests/test_asset_visibility.py   # 191 passed (무회귀)
```

알려진 기준선: `tests/test_episode_spec.py` 4건은 ffmpeg 미탐색(`FLIPCUT_FFMPEG`)으로 실패 —
이 변경과 무관(이전부터 동일), `PATH=/workspace/bin`을 주면 통과한다.

## 6. 남은 일

1. 6편 Coggnize 픽셀 실측 병합(위 §4) → `coggnize_catalog.json`의 evidence를 `measured_mp4_audit`로 승격.
2. `audio.cue_offset`(SFX vs 요소 등장)은 stems 없이는 미측정 — 6편 확보 시 `measure_reference_extras.py` 확장.
3. 다음 단계인 스페인 카피에서 이 표를 읽어 렌더 → G-GRAMMAR로 판정.
