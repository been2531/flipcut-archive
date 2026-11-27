# GeoGlobeTales(GGT) 분석 자료 인벤토리 & 디폴트 분류 보고

- **작성 시각**: 2026-11-25 08:40 KST
- **1차 입력 소스**: FlipCut PR #15 (`feat/cutout-straighten` 병합 커밋 `d9054b5a`, 경로 `flipcut/research/`, `flipcut/timelapse/`)
- **추가 실측 소스**: 로컬에 저장된 GeoGlobeTales 원본 MP4 18편 (`/workspace/research/ggt_refs/`, 1080×1920 10편 + 720×1280 8편, 전편 오디오 포함)

---

## 1. 있는 데이터 전체 인벤토리

### A. PR #15 (`flipcut/research/`, `flipcut/timelapse/`)
1. **`flipcut/research/ggt_deep_channel_bible.md`** + `ggt_recent_analysis/`
   - `meta_all168_full.json` / `ranked168.json`: 168편 전체 메타데이터 (`2023-11-20` ~ `2026-11-12`, 총 16.486억 회).
   - 2025-10 기준 포맷 단절: 이전(112편) 87편이 정확히 60초, 이후(56편) 60초 0편·중앙값 82초(p10–p90 67–101초).
   - `ggt_deep_analysis/frames/`: 히트작 8편 59장 키프레임 PNG(476×846).
2. **`flipcut/research/ggt_full_precision_audit.md`** + `ggt_precision/raw/`
   - 영국(`X4xOSvcREyI`, 83.30s)·다리엔(`ulmKClgP85g`, 60.04s) 2편 720p/240p/48kHz PCM + Whisper 정밀 실측.
   - 발화 속도 179.5–183.1 WPM(발화 중 195.8–208.6 WPM), 자막 중심 Y `71.4% H`, cap height `2.42% H`, 무음 바닥 `-90..-96 dB`(BGM 베드 없음), 온셋 `1.16–1.18/s`.
3. **`flipcut/research/ref_territory/measurements.md`**: 영토 타임랩스 3채널 라벨 체류(`0.79–0.94s`), 디졸브(`0.15–0.20s`), 비트 싱크 측정.
4. **`flipcut/research/format_research/EXPRESSION_STYLES_REPORT.md`**: 24채널 색채·명암(`sat_hi`, `soft`, `n90`) 분포.
5. **`flipcut/research/asset_inventory.md`**: 제작 완료 에셋 목록(`extrude` 28, `silhouette` 51, `fluent_color` 73, `system` 60, `models3d` 92/348, `blasts` 14, `clouds` 4 등).
6. **`flipcut/timelapse/playlist_presets.json` & `PLAYLIST_BANKS.md`**: `biblical`, `historical_war`, `modern_geo` 3종 플레이리스트 색감/지리 DB(Cliopatria CC-BY vs CShapes NC-only 금지)/오디오 뱅크 정의.
7. **`flipcut/timelapse/render_hybrid.py`, `prep_base.py`, `proto_relief.py`**: 기존 렌더·베이스맵 엔진(`README.md`에 "지도 판 고급화(스무딩·Hillshade) — 착수하지 않았다" 명시).

### B. 본 작업에서 18편 원본 MP4(`extract_ggt_presets.py`)로 추가 실측한 범위 (평균 단독 금지, 중앙값·p10–p90)
- `N=18` MP4(H.264 1080p 10편 + AV1 720p 8편 모두 `ffmpeg` 파이프로 디코딩) 실측:
  - 길이: 중앙값 `83.0s` (`p10–p90 60.0–100.8s`)
  - 카메라 움직임 비율(`moving_frac`): 중앙값 `0.799` (`p10–p90 0.609–0.954`)
  - 줌 속도 중앙값(`zoom_pct_s_median`): `6.99 %/s` (`p10–p90 2.24–11.47 %/s`, `p90 cap 74.6 %/s`)
  - 이동 속도 중앙값(`pan_h_s_median`): `0.0723 H/s` (`p10–p90 0.0455–0.0983 H/s`)
  - **이징 전후 속도비(`easing_front_to_back_ratio`)**: 중앙값 **`1.189`** (`p10–p90 0.98–1.70`) → 전면 감속(`exp_out`) 실측 확인
  - 정지 홀드 중앙값: `0.75s` (`p10–p90 0.50–1.25s`)
  - 오디오: 18/18편 모두 음성 대역(300–3kHz) 바닥 `-68.1..-86.4 dB` (상시 BGM 베드 없음), 휴지 중앙값 `275ms` (`p10–p90 237.5–316.0ms`), 최대 휴지 `p90 0.66s`, 온셋 `1.35/s` (`p10–p90 1.22–1.48/s`)
  - **플레이리스트별 분기**:
    - `historical_war` (`n=6` MP4): 길이 `97.8s (p10–p90 86.6–100.9s)`, `moving_frac 0.864 (0.710–0.934)`, `zoom_med 9.08 %/s (4.53–10.50)`, `easing 1.245`, 양피지·따뜻한 어스 + 슬레이트 바다 색감 혼재.
    - `modern_geo` (`n=12` MP4): 길이 `67.7s (p10–p90 60.0–97.9s)`, `moving_frac 0.741 (0.604–0.943)`, `zoom_med 5.28 %/s (2.21–12.27)`, `easing 1.166`, 딥 틸 바다(`#053046`–`#24527d`) + 올리브 육지(`#495936`–`#876e50`).
    - `biblical` (`n=0` in GGT 168): GGT 168편 카탈로그에 성경 소재 **0편** → 리듬·자막·카메라·오디오 한계치는 GGT 실측 범위에서 상속하고, 색감·시대 경계·지리 DB는 `playlist_presets.json` 사용.

---

## 2. 분류: "지금 당장 디폴트로 써먹을 수치" vs "새로 측정해야 할 수치"

### ✅ 지금 당장 디폴트로 써먹을 수치 (`geoglobetales_presets.json` / `rules.yaml` 반영 완료)
| 항목 | 실측 근거 (N) | 확정 디폴트 / 허용 범위 (p10–p90 또는 실측값) |
|---|---|---|
| 영상 길이(현재 GGT 포맷) | 168편 중 post-2025-10 (`n=56`) + 18편 MP4 | 목표 `67–101s` (`modern_geo 60–98s`, `historical_war 85–101s`) |
| 0–3초 훅 규격 | 18편 MP4 (`5 fps` 훅 구간) | `t=0` 빈 인트로 0s, 첫 3초 모션 버스트 `>=2`, 오프닝 자막 즉시 노출(`77.8%` 즉시 노출) |
| 카메라 이동률 & 속도 | 18편 MP4 ORB-RANSAC | `moving_frac 0.61–0.95`, `zoom_med 2.2–11.5 %/s` (상한 `74.6 %/s`), `pan_med 0.046–0.098 H/s` |
| 이징 커브 형태 | 18편 글라이드 전후 속도비 | `exp_out` (전반/후반 속도비 중앙값 `1.189`, `p10–p90 0.98–1.70`) |
| 정지 홀드 길이 | 18편 MP4 | 최소 `0.45s`, 중앙값 `0.50–1.25s`, 최대 상한 `2.5s` |
| 자막 밴드 & 크기 | 2편 720p 정밀 실측 + 18편 조성 스캔 | 중심 Y `71.4% H` (`1080p: 1340–1465px`), 대문자 높이 `2.42% H` (`40–66px`), 상단 14% 여백 유지(`top_header_ink <= 0.0013` p90) |
| 화면 라벨/색채 한계 | 18편 MP4 + `EXPRESSION_STYLES_REPORT` | 동시 라벨 `<=4`개(중앙값 `3.0`, p90 `4.65`), 체류 `>=1.0s`, 고채도(`sat_hi`) `<=0.319` (p90), 바다 `13.1–64.3%` |
| 오디오 & BGM 정책 | 18편 16kHz PCM + 2편 48kHz PCM | **상시 BGM 베드 꺼짐(`false`)**, 무음 휴지 중앙값 `238–316ms`(최대 `0.66s` p90), SFX/음성 온셋 `1.22–1.48/s`, 발화 `175–210 WPM` |

### ⏳ 새로 측정해야 할 수치 (현재 데이터로 대체 불가 / 보완 필요)
1. **성경(`biblical`) 플레이리스트 전용 레퍼런스 실측 (`n=0`)**: GGT 168편에 성경 에피소드가 0편이므로, 성경 지도/고대사 채널 별도 5–10편 수집·실측이 필요(현재는 GGT 리듬 + `playlist_presets.json` 양피지 톤 조합).
2. **1080p 라벨 stroke px / 박스 패딩 ±1px 정밀도**: `ggt_precision`은 720p 기준(`~2px` 테두리), 18편 MP4에서는 연결요소 근사만 산출했으므로 1080p OCR+바운딩 실측 필요.
3. **보이스 분리 후 순수 SFX 종류별(whoosh/pop/thud) dB 및 빈도**: 현재 `onsets_per_s (1.22–1.48/s)`는 화자 음절+SFX 혼합 지표.
4. **시청 지속률(retention) · CTR · 3초 이탈률**: 공개 HTML 메타(`views/likes`)만 존재하며 YouTube Studio 비공개 지표는 측정 불가.
5. **100% 정확한 베지어/AE 키프레임 핸들**: 프레임 간 ORB 어파인 차분으로 `exp_out` 비율(`1.189`)은 검증했으나, 정확한 cubic-bezier 제어점 4개는 프로젝트 원본 부재로 근사치만 사용 가능.

---

## 3. 산출물 및 실행 파이프라인 위치 (`flipcut/timelapse/ggt_learning/`)
1. `extract_ggt_presets.py` → `geoglobetales_presets.json` (168편 + 18편 MP4 중앙값/p10–p90 집계, 평균 단독 미사용)
2. `rules.yaml` (플레이리스트 × 씬 타입별 결정론적 효과/카메라/에셋/금지 규칙 테이블; 1:1 경로 복제 및 만화식 절차적 FX 금지)
3. `qc_side_by_side.py` (상위 조회수 레퍼런스 vs 우리 렌더를 동일 비트에서 1:1 나란히 배치하는 접촉 시트 PNG + 객관적 픽셀/팔레트/여백/기복도 Diff JSON 생성기, AI 미사용)
4. `prep_terrain_borders.py` (AWS Terrarium 공개 DEM 타일 기반 4방위 Horn Hillshade + 수심/고도 색채 + Natural Earth/GeoJSON 위상 보존 단순화 + Chaikin 스무딩 + 2× 슈퍼샘플링 경계선 전처리 스크립트)
