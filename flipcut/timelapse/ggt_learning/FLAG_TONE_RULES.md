# 국기 표현 분기 + 다큐 방송국 톤 (2026-12-01)

`work_ggt/flipcut/timelapse/ggt_learning` · 정지 시트 1장 · **PR 미푸시 / 86초 MP4 재렌더 없음**(사용자 컨펌 대기).

| 경로 | 내용 |
|---|---|
| `downloads/flipcut_flag_and_docu_preview.jpg` | 1800×3524 비교 시트 (프레임 4컷 + 1:1 크롭 7컷 + 컴포넌트 스트립 + 규칙표) |
| `downloads/flipcut_flag_and_docu_preview.qc.json` | 시트에 쓰인 실측(판정·면적·마크 좌표·렌더 시각) |
| `flag_representation_rules.json` | **규칙 단일 출처**(임계값·모드·실측·폐기안) — `ggt_flag_rules.rule()` 이 읽는다 |
| `ggt_flag_rules.py` | 영토 국기 채움 / 마이크로 카드 / 원격 세력 카드 / 판정 함수 |
| `ggt_docu_tone.py` | 전술 마커·리티클·헤어라인 선·지시선·트래킹 캡션·스포트라이트 |
| `make_flag_docu_sheet.py` | 위 시트를 다시 만드는 스크립트 |

재생성:
```bash
cd work_ggt/flipcut/timelapse/ggt_learning
python3 make_flag_docu_sheet.py                 # 캐시된 패널 재사용
python3 make_flag_docu_sheet.py --force         # 4컷 다시 렌더(메모리 때문에 2회로 나눠 돌릴 것)
```

`learned_usage_rules.json` 이 아니라 별도 파일인 이유: 그 JSON 은 `learn_usage_rules.py` 가 레퍼런스
MP4 실측으로 **생성**하며 손으로 넣은 키는 재생성에서 지워진다. 국기 분기는 측정이 아니라 **우리 규칙**이므로
`flag_representation_rules.json`(기계 판독 단일 출처) + 이 문서(사람용)로 두고, 코드가 임계값을 그 JSON 에서 읽는다.

## 1. 국기 표현 분기 규칙 (3단 · 2026-12-01 확장)

질문: **언제 국기를 영토 안에 채우고, 언제 국기 배지로 띄우고, 언제 사선 빗금을 긋는가.**

| 모드 | 무엇 | 언제 |
|---|---|---|
| `territory_flag_fill` | 국가 폴리곤을 그 나라 국기로 채우고(지형 릴리프 보존 블렌드) 크림 테두리 + 영토 위 국가명 | 국가 자체를 지목하고, 에피소드 최소 등장 면적이 **≥ 30,000 px² 이고 최소 변 ≥ 150 px** |
| `floating_flag_card` | **평면 사각 국기 배지 + 어두운 이름표**(`ggt_level.flag_badge`) + 3.5 px 크림 지시선(어두운 외곽) | ① **화면 밖 원격 세력** ② **초소형 영토·섬·해협**(지부티·바브엘만데브) — 에피소드 최소 면적 미달 |
| `hatch_fill` | **45° 사선 빗금** rgba(226,74,60,70), 간격 7 px + 같은 적색 옅은 워시 + 5 px 크림 테두리 | 국가가 아니라 **상태·범위**를 말할 때: 후티 실효 지배 영역, 봉쇄·분쟁 해역, 위협 범위 |

판정 순서(`ggt_flag_rules`): **장르 게이트**(`genre_gate`, 아래) → `remote` → `area < 에피소드 최소` → `min_side < 150` → 그 외 채움.
**한 나라·한 폴리곤에 국기 채움과 빗금을 겹치지 않는다** — 국가 자체는 국기/배지, 세력권·위험구역은 빗금.

### 장르 게이트 — 이 플레이리스트에 국기를 그려도 되는가 (실측)

임계값보다 먼저 물어야 하는 것: **그 장르의 레퍼런스가 국기를 쓰는가.** `ggt_flag_callout_visual.json`
(16편 6키프레임 아틀라스 + 1080p 스틸) 실측 결과:

| 플레이리스트 | 국기 | 근거(실측 필드) | 남는 표현 |
|---|---|---|---|
| `modern_geo` | **금지(omit)** | `flags.modern_geo_route` = "country names sit on or near the land … **No flag, no 3D tack.**", `red_sea_v5_policy.flags` = "**omit entirely**" | 그 나라 **잉크 채움**(solid_fill: 색+헤치+크림 림) + 지명, 빗금(상태·세력권), 핀·링 |
| `historical_war` | 허용 | `flags.flag_fill_on_country_polygon` = "historical_war_identity_only (Korea t2: NK/SK flag-striped country fills)", `flags.flag_badge_plus_name` = "rectangular flag immediately above a dark name plate … **Not used in modern_geo**" | 채움·배지·빗금 3종 모두 |
| `biblical`(미측정) | 보류(omit) | 측정 없음 | 지명·핀만. 측정 전에 국기를 그리면 창작 |

* 규칙 단일 출처: `flag_representation_rules.json` → `genre_gate` (`ggt_flag_rules.genre_gate()` / `flags_allowed()`).
* 구현: `_pin_episode_flags` 가 `spec.playlist` 로 게이트를 먼저 통과시키고, 금지 장르면 국가별 판정이
  `mode='none', reason='genre_omits_flags'` 로 고정된다. 그래도 스펙에 `flag:`/`micro_flag` 가 남아 있으면
  렌더는 **그리지 않고** `flag_frames` 에 거부 기록만 남긴다(스펙이 실측 문법을 이기지 못한다).
* QC: `qc_grammar.check_ggt_callout` 의 `flag_genre` 행 — `modern_geo` 에서 국기 채움/배지가 한 번이라도
  그려지면 FAIL.
* 실측 예: `red_sea.yaml` 은 `modern_geo` 이므로 b01/b06 의 예멘 국기 채움과 지부티 배지를 **걷어냈다**(잉크 채움 +
  지명으로 대체). 위 "실측(2026-12-01)" 표의 면적·판정은 `historical_war` 류 에피소드에서 쓰는 크기 규칙의 근거다.

**에피소드 단위 1종 고정**: 같은 국가는 처음부터 끝까지 한 표현만 쓴다. 판정은 그 국가가 등장하는
**가장 줌아웃된 프레임(최소 면적)**에서 1회 계산해 영상 전체에 고정한다(줌인·줌아웃 중 카드↔채움 전환 금지,
사용자 2026-12-01).

### GeoGlobeTales 문법 정합 (필수)

국기·핀·빗금은 임의 스타일이 아니라 `ggt_flag_callout_visual.json` + `learned_grammar.json` 실측 문법을 따른다.

| 요소 | GGT 문법 | 우리 구현 |
|---|---|---|
| 국기 콜아웃 | `flags.flag_badge_plus_name`: **평면 사각 국기 바로 위 + 어두운 이름판**. `planted_3d_or_plate_flags_observed: false` → 기울어진 3D 국기 압정/판 금지 | `ggt_level.flag_badge` (aspect 1.5, 이름표 #0A0E14 α226, 이름 26 px 크림) |
| 점령·분쟁 구역 | `occupation_hatch` 45°, 7 px, rgba(226,74,60,70) | `ggt_level.hatch_zone` / `ggt_flag_rules.hatch_zone` |
| 항로 지점 | `pins.style`: **빨간 물방울(흰 중심)**, 53×72 px @1080×1920 — 3D 압정 아님 | `ggt_level.red_pin` / op `pin` |
| 요충지 강조 | `visual.region.chokepoint_ring`: 250/500 km 2중 점선 링, #F0BF64, 2.4 s 펄스 | `ggt_level.range_rings` / op `chokepoint_ring` |
| 주변국 톤 다운 | `visual.palette.focus_dim`: −0.08 V, 26 px feather | `_plate_image` 의 `focus_dim` 패스 |
| 첫 등장 이름표 | 1.0~1.5 s 짧은 이름표 + 스케일 팝, **같은 종류 반복 시 생략** | `IdentCallouts` type tag + `sprite_pop` |
프레임마다 재면 채움이 중간에 사라지며 팝이 생긴다.

실측(2026-12-01, `episodes/red_sea.yaml`, Natural Earth 10m admin-0 + 프레임 자신의 scr):

| 비트 | 시각 | 국가 | 면적 px² | 최소 변 px | 판정 |
|---|---|---|---|---|---|
| b06_30km | 42.58 s | Yemen | 311,836 | 584 | 채움 |
| b06_30km | 42.58 s | Djibouti | 38,007 | 239 | 카드 (면적 미달) |
| b04_houthis | 23.34 s | Yemen | 96,286 | 335 | 채움 |
| b04_houthis | 23.34 s | Djibouti | 5,064 | 86 | 카드 (면적·최소 변 모두 미달) |

### 채움 스타일

| 항목 | 값 | 이유 |
|---|---|---|
| alpha | 0.58 | 지형이 비쳐야 '지도 위 국기'로 읽힌다 |
| relief | 0.85 | 판의 고주파 루마(산줄기·와디)를 국기에 곱해 천 안으로 지형이 통과 |
| dye | 0.92 | 흰 띠가 사막 위에서 타지 않게 살짝 눌러 인쇄 |
| 테두리 | 크림 `#F8F4E6` 3 px + 외곽 글로우 0.28 | 국경 헤어라인이 국기 밖에서도 이어진다 |
| 국가명 | 영토 위, **국기의 가장 어두운 띠** 위 | 흰 띠 위 cream 글자는 1.75:1, 검은 띠 위는 **4.88:1** (실측) |

### 쓰는 법 (스펙 op — 국기 허용 장르에서만)

```yaml
# flag_representation_rules.json genre_gate.playlists.<playlist>.flags == "allow" 인 에피소드에서만.
- {op: fill, country: Yemen, flag: YE, mode: auto, at_frac: 0.16,
   alpha: 0.58, relief: 0.85, rim_w: 3, glow: 0.28}          # auto = 규칙이 채움/스킵 결정
- {op: micro_flag, at: [42.85, 11.75], country: Djibouti, code: DJ, mode: auto,
   w: 62, dx: 46, dy: -74, at_frac: 0.26, label: DJIBOUTI}
```

`modern_geo`(현재 red_sea·hormuz·panama 전부)에서는 위 두 op 을 쓰지 않는다 — 국가는
`{op: fill, country: …}`(잉크) + `{op: label, …}` 로 지명만 한다.

### 폐기한 안

* **모든 국경에 `flag_pair`**: b06 이전 상태. 카드 두 장이 바브엘만데브와 30 km 측정선을 덮어 정작 지형을 가렸다(시트 BEFORE).
* **국기 타일링 채움**(타일 300~430 px, 미러): 플래그 뱅크 PNG 자체의 테두리 하이라이트가 이음매로 드러나고 띠가 위아래 뒤집혀 보인다. cover-fit 한 장이 국기로 읽힌다.
* **모든 국가에 채움**: b09(대서양 전경)에서 예멘은 폭 40 px — 채우면 색 픽셀 하나다. 그때는 카드가 유일한 판독형.

## 2. 다큐 방송국 톤

스티커 톤(썸네일용)과 브리핑 톤(방송 데스크)의 차이는 채도보다 **선 굵기와 재질**이다.

| 요소 | 스티커/굵은 스타일 | 다큐 톤 (`ggt_docu_tone.TONE`) |
|---|---|---|
| 항로 | 6–8 px 금색 + 검은 외곽선 | **1.5–2.5 px** 크림 헤어라인 + 9 px 열린 화살촉 |
| 지명 | 굵은 글리프 스트로크 | 1 px 지시선 + 트래킹 0.12 캡션 + 얇은 그림자(2 px offset · blur 2) |
| 지명 잉크 | 흰 글자 + 두꺼운 스트로크 | 판의 국소 휘도로 자동 선택: **> 100 → 어두운 잉크 + 밝은 헤일로**, 그 외 **크림 + 그림자** (실측 4.7:1 / 4.2:1) |
| 선박 | 실사 3D 스프라이트 + 켈빈 웨이크 | 톱뷰 평면 실루엣(컨테이너·유조선·항모·구축함), 저채도 0.18, 스틸 `#60686F`, 1 px 헤어라인, 웨이크·그림자 없음 |
| 지점 | 글로우 핀(원반) | 리티클: 1.5 px 링 + 4 틱 + 2 px 코어 |
| 국가 | 사선 해치 + 두꺼운 크림 림 | 절제된 워시 + 크림 국경 헤어라인 |
| 비네트 | 기본 비네트 | 중앙 가중 **8 % 스포트라이트**(가장자리만 감광, 중심 불변) |
| 구름 | — | **0 %** (2.5D 지형 베이크에 구름 레이어 없음) |

스펙 op: `route {tone: docu}`(항로+선박 동시 전환) · `tactical {kind, w, angle, ring}` · `target {r}` ·
`leader {at, dx, dy, text}` · `render.tone: docu`(스포트라이트).

## 3. 검증 (시트를 직접 열어 확인한 것)

* 국기 채움: b06 44.4 s 에서 예멘 408,657 px² 채움, 지부티 38,007 px² → 카드. 띠 경계·해안 림·릴리프가 1:1 크롭에서 보인다.
* 국가명: cream/검은 띠 4.88:1 · 흰 띠에 두면 1.75:1 (둘 다 실측) → 가장 어두운 띠에 배치.
* 항로 굵기: 같은 행 스캔에서 스티커 프레임 최장 밝은 구간 417 px(해치 대각선), 다큐 프레임 3–7 px(헤어라인).
* 지명 대비: 어두운 바다 위 크림 4.2:1, 밝은 워시(휘도 100+) 위 크림 1.4:1 → 잉크 자동 전환 후 **4.7:1**.
* 라벨·마커 겹침: 4컷 모두 라벨이 마커/링과 겹치지 않음. b06 카드 라벨은 카드 오른쪽(아래에 두면 지시선 점과 겹쳤다).
* 남은 것: 이 시트는 **픽셀 검수용 정지**다. 86초 전체 재렌더·뉴스 보이스·SFX·QC 게이트는 컨펌 후.
