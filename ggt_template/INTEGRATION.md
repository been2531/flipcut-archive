# INTEGRATION.md — v1 공장(`modules/`) + v2 엔진(`v2core/`) 단일 파이프라인

작성 2026-11-17. 원격 푸시 없음(로컬 체크아웃 `box/ggt-factory-modules-ready`만 수정).

## 1. 구조

```
ggt_template/
  modules/             v1 공장 — 39개 모듈(베이스맵 스타일 8종, QC 게이트, refdevices 8장치,
                       story/element 그래프, narrate/SFX 뱅크, asset_registry …) 33,105 LOC
  engine.py            v1 에피소드 엔진
  make_episode.py      v1 스토리 컴파일러 + 렌더
  assets/              단일 자산 트리
    icons/extrude/     27개 압출 3D 아이콘(+1 캐시)
    icons/fluent_color/ 73 · icons/silhouette/ 51 · icons/system/ 60 · icons/props/ 3
    models3d/props/    92개 3D 베이크 프롭(348 파일: 그림자·yaw 변형 포함)
    blasts/            14 (explosion 00·03·06·08 / blackSmoke 5 / fire 2 / spark 3)
    basemaps/          v2 판 9장(uk 3 · darien 5 + **world_z4 신규**)
    portraits/ · graphics/ · emblems/ · flags/ · clouds/ · audio/
  v2core/              v2 엔진 — 22 모듈 7,156 LOC
    gv2.py             투영·타이포(sprite) — `modules/core.py` 프리미티브를 그대로 씀
    camera_burst.py    버스트+크리프 카메라 문법(합성 키 포함)
    plate.py           지역 판 서브픽셀 크롭 · 랜드마스크 · **경도 래핑/세계 판 폴백**
    comp.py            판 그레이드/룩 · 레이아웃 충돌 해소 · 20종 오버레이 · 클램프
    labels_v2.py       polylabel 기반 폴리곤 내부 라벨 배치
    qc_v2.py           19 게이트
    sfx.py             이벤트 SFX(카메라 버스트·판 전환·장치 등장) + −14 LUFS
    schema.py          story_v2.json 계약(봇 작성 → 검증)
    render_v2/render_frames/dwell_audit/make_sheet/make_strip/make_union_sheet
    audio_first/trim_pauses/synth_worker/prep_plates/episode/bridge_demo
  assets_bridge.py     v1 자산 ↔ v2 컴포지터의 **유일한 접점**
  episodes/v2/{uk,darien_gap,bridge_demo}/
  ggt.py               단일 CLI(v1 run_demos + v2 전 단계)
  SCHEMA.md            봇 작성 규격
```

## 2. 중복·충돌 지점 인벤토리 (대조 결과)

| 영역 | v1 | v2 | 처리 |
|---|---|---|---|
| 투영/좌표 | `modules/core.py` (`MERC_SIZE`, `Cam`, `wx/wy`) | `gv2.Cam`(core 위에 얹음) | **충돌**: `core.MERC_SIZE`는 전역 단일값. v1 래스터는 4096, v2 판은 8192. v2가 8192로 고정하므로 v1 `basemap_style.paint_*`를 v2 렌더 중에 호출하면 랜드필드가 전부 육지로 나온다(실측: `land_field_for` mean=1.0) → **v1 페인터 직접 호출 금지**, 팔레트만 `assets_bridge.PLATE_LOOKS`로 이식 |
| 판(베이스맵) | 머케이터 4096 + `paint_*` 8종 룩 | GIBS 지역 판 9종 + 그레이드 상태 8종 | 룩 이름을 v2 `plate.state`로 통일(`satellite/blueprint/sepia/dark` + `night/pastel/flash/inverse/sat`), 픽셀 파이프라인은 v2 단일 |
| 카메라 | `modules/register_cam`, `story`의 cam_keys(귀환곡선) | `camera_burst`(버스트+크리프, C1) | v2가 정본. v1 `run_demos`는 자기 카메라 그대로 유지(회귀 8/8) |
| 라벨·타이포 | `modules/labels.py`, `core.text_sprite` | `labels_v2` + `gv2.text_sprite`(2배 슈퍼샘플) | v2가 정본. v1 문법(리더선·회전 라벨)은 v2가 이미 이식 |
| 장치 8종(refdevices) | `draw_wordmark/marker/iconbubble/flagcard/archive/bloom/neon/plate` | 오버레이 20종(wordmark·label·chip·hex_badge·flag_card·prop·blast·eyes·crowd·route·measure·danger·flash·inset·archive…) | `assets_bridge.DEVICE_MAP`에 1:1 대응표. v1 핸들러는 element/view 모델에 묶여 있어 그대로 호출 불가 → v2가 자체 구현하고 **자산만** 공유 |
| 인서트(비지도 컷) | `HexInset`/`ArchivePhotoCard`(refdevices) | **없었음** | v2 `inset`/`archive` 신설 + `assets_bridge.load_image/cover_crop`. v1 사진 자산(`graphics/`, `portraits/cut/`)을 그대로 사용 |
| SFX | `modules/narrate._sfx_bank`(합성 8종), `mix_voice` | `render_v2.make_mix`(6종 오버레이 × 비트 1회) | `v2core/sfx.py`로 이벤트 기반 재작성. 뱅크는 v1 것 재사용(자산 추가 없음) |
| QC | `modules/qc.py`(클립 8종 + 규칙), `QC_RULES.md` | `qc_v2.py` 19 게이트 | 두 계층 유지: v1은 공장 클립, v2는 에피소드. `ggt.py v1-qa` / `ggt.py qc` |
| 오디오 합성 | `modules/narrate` | `audio_first` + `synth_worker`(Supertonic) | 공존. 음성 생성은 v2, 마스터링 유틸은 v1 함수 재사용 |
| ffmpeg 경로 | PATH의 `ffmpeg` 가정 | `bin/ffmpeg` 심볼릭 | `episode._ensure_ffmpeg_on_path()`가 imageio 바이너리로 `v2core/bin/ffmpeg` 심볼릭을 만들고 PATH 선두에 둔다(이 머신엔 PATH에 없었음 — 마스터링이 즉시 실패하던 원인) |

## 3. 자산 연결(브리지) 계약

```python
import assets_bridge as B
B.prop_sprite("tank", 120)            # extrude 3D 아이콘
B.prop_sprite("model:car_sedan", 120) # models3d 3D 베이크(+yaw, 그림자)
B.prop_sprite("cannon", 120, col=(230,220,200))
B.blast_sprite("explosion", 0.6)      # 0..1 phase → 00/03/06/08
B.plate_look("blueprint", frame, land_mask)
B.load_image("graphics/fundy_minas_nasa.jpg")   # inset/archive 소스
```
3D 프롭은 `models3d`/`extrude`일 때 `modules.asset_registry.prop_material()`의 재질 틴트를
적용해 흰 점토가 아니라 카테고리 색을 띤다(휘도·AO 보존).

## 4. 검증 (2026-11-17 실행)

| 항목 | 결과 |
|---|---|
| `ggt.py v1-qa` (v1 `run_demos`) | 8개 클립 **blocking 0** (network/flow/heatmap/timeline/story/boundary/label/camera) |
| `ggt.py qc darien_gap` | **19/19** (PLATE_PAD 0.0%, SAFE_MARGIN 0, SFX 11.2/10s, −14.2 LUFS) |
| `ggt.py qc uk` | **19/19** (PLATE_PAD 0.0%, SAFE_MARGIN 0, SFX 13.2/10s) |
| `ggt.py bridge-check` | errors 0 (prop model/extrude/icon · blast 4종 · plate look 3종) |
| `ggt.py validate` | uk 0 errors · darien 0 · bridge_demo 0 |
| 통합 시트 | `downloads/unified_v1_v2_check_sheet.png` (10패널, 직접 육안 확인) |
| v2 15초 MP4 | 재렌더하지 않음(지시). 프레임/믹스/QC만 갱신 |

## 5. `work/ggt_v2/` 정리 계획 (삭제는 하지 않음)

`work/ggt_v2/`는 통합 전 작업 트리로 **역사적 근거**다. 아래는 "통합본으로 대체된 것" 목록이며,
지우지 않고 이름만 정리하거나 그대로 둔다(원본 자산·테스트 산출물 보존 원칙).

| 그룹 | 예 | 처리 |
|---|---|---|
| 코어 모듈(대체됨) | `gv2.py` `comp.py` `plate.py` `camera_burst.py` `qc_v2.py` `render_*` `episode.py` … | `ggt_template/v2core/`가 정본. work 쪽은 참조용으로 보존 |
| 디버그 스틸 | `dbg_*.png` (약 40장, 24 MB) | 보존(삭제 안 함). 필요 시 `work/ggt_v2/dbg/`로 이동만 |
| 진단 스크립트 | `cam_diag.py` `text_diag.py` `paircheck.py` `allpairs.py` `framing_audit.py` `plate_subpix_*` `mp4_flow_check.py` `frame_flow_check.py` `verify_flow.py` `sheets_full.py` `render_full.py` | 그대로. v2core로 옮기지 않음(실험용) |
| 백업 사본 | `*.pre_*` `*.exp_burst_v1` `*.bak` `story_v2.json.pre83` 등 12개 | **코어에서 제외 완료**(v2core에 복사 안 함). work에만 남김 |
| 렌더 산출물 | `out/` 989 MB, `episodes/darien_gap/out/` 971 MB (프레임 PNG) | 정리 대상 1순위(프레임은 `ggt.py frames`로 재생성 가능). 지금은 보존 |
| 판 캐시 | `cache/gibs` | 보존(재베이크 시간 절약) |

## 6. 남은 한계 (사실대로)

1. **v1 `paint_*` 직접 호출 불가** — `MERC_SIZE` 충돌(§2). 팔레트만 이식했으므로 v2의 blueprint/sepia/dark는
   v1의 안티에일리어스 해안선·종이 섬유 질감까지는 재현하지 않는다(해안선은 랜드마스크 엣지에서 생성).
2. **전체 MP4 미렌더** — 지시대로 15초/스틸/QC까지만. `ggt.py render --end`로 언제든 가능.
3. **v1 장치 핸들러 8종은 여전히 v1 element 모델 전용** — 대응표만 있고 코드 공유는 없다.
4. `world_z4`는 z4(≈11.4 px/deg)라 넓은 프레임의 해상도 상한은 그대로다(빈 화면 제거가 목적).
5. `bridge_demo` 에피소드는 오디오가 없어 `mix`/`qc` 대상이 아니다(장치 확인용 스틸 전용).

## 7. `ggt.py produce` — 한 번에 끝까지

봇은 `story_v2.json`만 쓰고, 나머지는 헤드리스 스크립트가 돈다. 업로드와 `thumbnails.set`은 하지 않는다.

```
python3 ggt.py produce darien_gap
scripts/produce.sh darien_gap                          # cron / Routinizer
python3 ggt.py produce darien_gap --end 90 --chunks 2 --no-notify
python3 ggt.py produce darien_gap --preflight --no-notify
```

`GGT_WHISPER_MODEL=small.en`을 기본으로 켠다(`base.en`은 단어를 자주 잘못 듣는다).

단계:

1. **preflight** — 스토리 스키마, 필요한 판·모형·사진·국기, Supertonic/Whisper venv, ffmpeg, 디스크 여유(기본 8 GB), 같은 편을 이미 렌더 중인 프로세스. 하나라도 없으면 이유와 함께 즉시 중단.
2. **narrate → mix → 렌더 전 QC** — 내레이션(`small.en`)과 믹스, 그다음 스토리·오디오 게이트(WPM, 캡션, 믹스 헤드룸 등). 프레임을 많이 그리는 게이트는 렌더 후로 미룬다. 스토리+입력 해시가 같고 산출물이 있으면 해당 단계는 건너뛴다(`--force`로 무시).
3. **청크 병렬 렌더** — `nice 19`(기본 6청크, `--chunks` / `GGT_PRODUCE_CHUNKS`로 조절), 빠진 프레임만 재개(`--resume`). 붙인 영상은 항상 `/workspace/review/<ep>/<ep>_final.mp4`, 콘택트 시트는 `/workspace/review/<ep>/<ep>_sheet.jpg`.
4. **렌더 후 QC** — 기존 전체 게이트. 엔진이 고칠 수 있는 것(믹스 재생성, 빠진·오래된 프레임 재렌더)은 **한 번만** 재시도한다. 스토리 자체의 실패는 사람 검수.
5. **상태 기록** — `/workspace/review/<ep>/produce_status.json`과 `produce.log`. 실패는 텔레그램 ❌ `--immediate`, 성공은 🙋 결정 필요(「영상 검수 부탁」— 업로드 가능하다고 알리지 않음). 시험할 때는 `--no-notify`.

`master_timeline.json`이 없으면 produce가 narrate부터 돌리므로, 예전에 렌더 스크립트가 그 파일 없이 바로 멈추던 일은 없다. `--join` 경로도 위 최종 경로로 고정된다.
