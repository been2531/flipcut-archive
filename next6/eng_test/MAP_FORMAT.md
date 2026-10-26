# GGT 스타일 지도 쇼츠 — 통합 가이드 (MAP_FORMAT)

## 1. 목적 · 포맷 요약
- 세로 1080×1920, 30 fps, 약 60 s 영어 쇼츠. 위성지도 위를 **컷 없이 연속으로 움직이는 카메라**로 한 나라의 공학·지리 이야기를 설명합니다.
- 구조: 나라 전체 오프닝(국기 웨이브 채움 + 대문자 국가 라벨 + 화살표) → 다이브 → 핵심 장소 → 줌아웃/줌인 비트 → 처음 화면으로 돌아오는 루프 엔딩.
- 단어 타이밍에 맞춘 아이콘·숫자·라벨, 하단 자막, AI 내레이션 + 배경음악.

## 2. 제작 파이프라인 (정확한 명령)
경로는 `/workspace/next6/eng_test/` 기준입니다. `EP=country/<slug>`
1. **주제 선정 / 사실 확인**: 공식 출처만 사용하고, URL을 `meta.json`의 description 출처와 REPORT.md에 기록합니다.
2. **대본 → TTS**: `$EP/lines.json`(L01..Lnn)을 작성한 뒤
   `/workspace/venv-kokoro/bin/python tools/takes_nolock.py $EP $EP/lines.json`
   → `tts/<L>_c.wav`, `tts/words.json`이 생성됩니다. 목표는 약 58 s 발화, 150–215 wpm입니다.
3. **계획 (ep_ggt.py)**: 아래 3번 템플릿 중 가장 가까운 것을 `$EP/ggt/ep_ggt.py`로 복사하고, tts와 lines.json도 `ggt/`에 복사합니다. 수정할 항목은 SEGS(카메라), actors(단어 인덱스 `on("Lxx",i)`), CAPS, LAYERS(지도 램프), 음악입니다.
   - 새 지도 레이어(maps3/):
     - 타일 받기: `python fetch2.py lon0 lat0 lon1 lat1 z srcs`
     - 모자이크: `python mosaic3.py z name lon0 lat0 lon1 lat1`
     - 바다/저배율 보강: `python bmng.py name`
     - 채도 보정: `python vivid.py name k green` → `name_v`
4. **프리플라이트** (풀 렌더 없이 계획·카메라·레이아웃·스틸 검사):
   `cd $EP/ggt && /workspace/venv-map/bin/python ../../../geo_template/preflight.py ep_ggt.py --target 60`
   → `PREFLIGHT PASS`가 나올 때까지 스틸로만 수정합니다. 빠른 반복에는 `--no-stills`를 씁니다.
   - 결과: `qc/preflight.json`, `qc/preflight_stills.jpg`
5. **렌더 1회**: `cd $EP/ggt && EPJ=2 nohup /workspace/venv-map/bin/python ep_ggt.py all > /tmp/render.log 2>&1 &`
   - 프로세스당 약 4.6 GB를 쓰므로 EPJ=6은 메모리 부족(OOM)이 납니다.
   - 출력: `ggt/<slug>.mp4`
   - 스틸 한 장: `python ep_ggt.py still 12.3,40 out_%.png`
6. **자동 QC**(심각한 플래그일 때만 재렌더). 절차는 [geo_template/qc_nl_example.sh](geo_template/qc_nl_example.sh)(NL용 예시, 경로·파일명만 바꿔 사용)를 따릅니다.
   - 모션: `motion_qc.py`(컷·정지)
   - 루프 이음매·선명도: `sharp_seam.py`
   - 라우드니스: `ffmpeg -af ebur128=peak=true`
   - 줌 블러 줄무늬: `geo_template/streak_qc.py`
   - 카메라 프로필: `research1021/motion2/camprof.py` + `camstats.py`
   - 레이아웃: `qc_kit`(preflight에 포함, Tokyo `ggtqc.py`)
   - 0.5 s 시트: `fps=2,tile=8x4`. **최종본에서 한 번만** 보고, 명백히 어색한 비트만 고칩니다.
   - 미리보기 720p: `ffmpeg -i V -vf scale=720:1280 -c:v libx264 -b:v 3000k -preset slow -c:a aac -b:a 128k qc/<slug>_preview720.mp4`
7. **메타/리포트**
   - `meta.json`: doNotUpload=true, description에 "Narration: AI voice", 출처·라이선스·도식 요소 고지, category 27, madeForKids false
   - REPORT.md(라이선스, 아이콘 선택표), QC_SUMMARY.md, MISSING_ICONS.md, result.json
   - 기존 파일은 `*_backup`으로 **이름 변경**(삭제 금지)
7-1. **썸네일 (필수, 영상 재렌더 없음)**: 모든 에피소드는 **제목에 딱 맞는 1080×1920 썸네일**이 있어야 합니다.
   - 계획: `ep_ggt.py`에 `THUMB=dict(text=[2줄 이하·줄당 3단어 이하 영어], hero=<제목의 약속을 보여주는 히어로 그래픽>, t=<초>, view=<lon,lat,k>, label=<장소>)` → 프리플라이트 `thumb` 섹션이 검사합니다(제목 키워드 공유, 영어, 짧은 문구).
   - 배경: 자막·숫자 없이 히어로 프레임 스틸 `geo_template/thumbs/still2.py <ggt폴더> ep_ggt '[[t,lon,lat,k]]' out_%.png` (EXCL=BigNum,Prop,… 로 스티커 제외, OUTLINE_ISO=KOR 처럼 국가 흰 윤곽 추가).
   - 합성: `geo_template/thumbs/compose.py`(Fredoka Bold 큰 문구 + 부드러운 그림자, 노란 강조 1줄, GGT 장소 라벨 + 곡선 화살표, 비네팅) — 예시 `make_nl.py / make_ko.py / make_tk.py`. 문구는 위쪽 0.06–0.30H, 히어로는 0.35–0.70H, 라벨은 0.80H 위(하단 Shorts 제목 영역 회피), 오른쪽 가장자리 여백 ≥ 40 px.
   - 저장: `$EP/thumb/thumb_<slug>.jpg`(< 2 MB) + png. 적용: `python3 country/upload/set_thumb.py <videoId> <jpg>` (thumbnails.set + videos.list 검증, 토큰 출력 금지). 업로드 직후 바로 적용합니다. 릴리스 검사: `preflight.py ... --release`.
8. **동기화 1회**: `bash /workspace/next6/flipcut_sync.sh`(출력은 필터링하고, 토큰은 절대 출력하지 않습니다)

## 3. 참조 에피소드 (시작 템플릿)
| 에피소드 | 템플릿 | 특징 |
|---|---|---|
| Korea | [country/korea-shelters/ggt/ep_ggt.py](country/korea-shelters/ggt/ep_ggt.py) | 첫 GGT 버전, 도시 대피소 |
| Tokyo | [country/tokyo-gcans/ggt/ep_ggt.py](country/tokyo-gcans/ggt/ep_ggt.py) | t6b: CountryLabel, 국가 오프닝, GSI·OSM |
| Netherlands | [country/netherlands-maeslant/ggt/ep_ggt.py](country/netherlands-maeslant/ggt/ep_ggt.py) | ggt-nl-t1: 프리플라이트 후 1회 렌더, 애니메이션 갑문(Gates) |

## 4. 문서 · 모듈 링크
- 규칙·노하우: [GGT_PLAYBOOK.md](research1021/GGT_PLAYBOOK.md)(A–K), [PRERENDER_CHECKLIST.md](research1021/PRERENDER_CHECKLIST.md), [GRAPHICS.md](research1021/GRAPHICS.md)
- geo_template:
  - [gt.py](geo_template/gt.py): 지도 렌더 코어
  - [ggt_kit.py](geo_template/ggt_kit.py): GlobeEpisode, 자막 프리셋 `set_captions("ggt")`, OpenRing
  - [ggt_kit2.py](geo_template/ggt_kit2.py): NeonTerr, GlowRoute, Badge
  - [ggt_motion.py](geo_template/ggt_motion.py): Prop, BigNum, NoSign, EaseCam, CountryLabel
  - [ggt_fx.py](geo_template/ggt_fx.py): WaterSurge(실제 수면 위 해일 채움·흐름), StormFX(폭풍 오버레이), HeroFocus(실제 윤곽 트레이스·링·주변 감광) — 플레이북 L
  - [qc_kit.py](geo_template/qc_kit.py): 레이아웃 QC
  - [preflight.py](geo_template/preflight.py)
  - [icons_hf.py](geo_template/icons_hf.py): `enable_lib()`, `lib_path(name)`, `img()`
  - [streak_qc.py](geo_template/streak_qc.py)
- 타임라인: [remake/geo3d/epkit.py](remake/geo3d/epkit.py)
- 아이콘 라이브러리: [catalog.json](geo_template/assets/icon_lib/catalog.json), 검색 `python3 geo_template/assets/icon_lib/find.py "keyword"`, [README](geo_template/assets/icon_lib/README.md), [licences/](geo_template/assets/icon_lib/licences)(Fluent 3D MIT, 3dicons CC0), 웹 수집본 `geo_template/assets/icons_hf_web/`
- 지도 도구: `maps3/`(fetch2.py, mosaic3.py, bmng.py, vivid.py, gsifix*.py)

## 5. 지도 데이터 · 라이선스 (크레딧 문구)
- **EOX Sentinel-2 cloudless 2016**: "Sentinel-2 cloudless – https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)", CC BY 4.0
- NASA Blue Marble(BMNG): 퍼블릭 도메인
- Natural Earth admin-0/1: 퍼블릭 도메인
- OpenStreetMap(Overpass 도로·경계): ODbL, "© OpenStreetMap contributors"
- GSI 일본 항공사진: "出典：国土地理院"(크레딧 표기 시 상업적 이용 가능, 가공 사실 명시)
- PDOK Luchtfoto(네덜란드): CC BY 4.0
- 아이콘: Microsoft Fluent Emoji 3D(MIT), 3dicons(CC0). 라벨 폰트 Fredoka(SIL OFL 1.1), 자막 Roboto Medium
- **음악**: "The Curious Kitten"(Aaron Kenny, YouTube Audio Library, 저작자 표시 불필요). 현재 파일은 제3자 사본이므로 **업로드 전 YouTube Studio에서 다시 받아야 합니다**.
- GGT 원본 영상은 연구용으로만 쓰고, 릴리스 에셋에는 절대 넣지 않습니다.

## 6. 사용자 규칙 (필수)
- 자막: 약 50 px Roboto Medium, 중심 0.713H, 오프화이트(off-white). 최대 5단어 청크
- 강조: 얇은 약 2.3 px 흰 테두리 + 부드러운 드롭섀도. 두꺼운 네온, 주변 어둡게 하기 금지
- 오프닝: 나라 전체 + 국기 웨이브 채움 + **대문자** 국가 라벨 + 화살표. 루프 끝 화면 = 첫 화면
- 도시·장소 라벨: Mixed Case, 단어 타이밍. 자막 띠(>0.655H)와 Shorts 오른쪽 UI 열(x>0.86W, 0.42–0.80H)은 피합니다
- 아이콘: 문자 그대로 맞는 아이콘, 동시 Prop 최대 2개, 아이콘 비중 0.42–0.63, 단어 ±0.3 s 진입, 이징 진입·퇴장
- 카메라: 컷 0, 정지 ≤1.6 s, 최근접 ≥1 km, 끊김 없는 지도(레이어 범위 커버)
- 색감: 선명한 그레이드, 지도 채도 약 0.47(0.34–0.67)
- 오디오: 약 −17 LUFS, TP ≤ −1 dBFS. 내레이션은 "AI voice" 표기
- 진행 방식: **비교 시트·사이드바이사이드 금지**, 프리플라이트 통과 후 **렌더 1회**, PROGRESS.md 체크포인트, nohup 렌더
- 릴리스: **승인 전까지 doNotUpload=true**, READY_v2에 넣지 않음, 동기화 1회, 비밀값 커밋·출력 금지, 삭제 대신 백업 이름 변경
- 썸네일: 모든 에피소드에 제목 맞춤 썸네일 필수(2-7-1). 일반 프레임·저가 아이콘·애매한 배지 금지, 히어로가 제목의 약속을 직접 보여줘야 함
- 그래픽 위치(2026-10-22): 그래픽·아이콘은 **실제 위치에 앵커**(화면 고정 스티커 `("scr",…)` 금지), 라벨·숫자·자막을 가리지 않음, GGT 배치 기준(prop 0.2–0.8W·0.15–0.55H, 크기 ≤ 0.35W)으로 측정
- 프리미엄 소품만: 한국편 휴대폰처럼 납작한 벡터/카툰 화면을 가진 소품은 실패(평면 채움 패치 > 15). 고품질 3D 렌더 또는 지도 위 그래픽으로 대체

## LESSONS LOG (2026-10-22)
| # | 교훈 | 자동 검사(preflight) |
|---|---|---|
| a | 한국어·외국 지명은 빌드 전에 TTS→STT 왕복 테스트. 대체 철자는 `geo_template/pronunciations.json` (Saemangeum = Seh-mahn-gum), 자막은 원래 철자 | `PLACES` 목록 + 발음표 등록 |
| b | 위성사진 시대착오: 과거 장면(2016 이전)에 아직 없던 구조물은 지우기(페인트아웃) | `HISTORY` 선언 |
| c·g | 작고 흐리거나 납작한 소품 실패(새만금 바위, 한국 휴대폰) → 실제 위치에 앵커된 그래픽 우선 | prop ≥200 px, pale 검사 |
| d | 옛 경로와 새 경로가 겹쳐 닫힌 고리 모양 금지 → 옛 경로가 사라진 뒤 새 경로 | route_loop |
| e | 라벨은 패닝 전에 퇴장, 화면 밖으로 나가지 않음 | label_pan |
| f | 국기 채움 깜빡임(1 s 미만) 금지, 카메라 정지 ≤1.5 s | flash / still |
| h | 제목 맞춤 썸네일 필수 | thumb |
| i | 목표 길이 35–45 s (예외는 `LENGTH_WHY`) | length |
| j | 업로드: 현지화 24개(ko 포함)+en, 기본 언어·오디오 en, 합성 미디어 true, 썸네일, 재생목록, 영어 자막, 첫 댓글 대기열, videos.list 검증 | --release meta |
| k | 화면 거리·지오메트리 = 내레이션 숫자 (공식 방위각 등 실제 지오메트리, 불일치 시 내레이션 수정) | preflight `[geom]` (`.geo` 실측 비교) |
| l | 빈 비트 0.5초 초과 금지 (다음 그래픽은 제 단어에 도착) | preflight `[timing] empty beat` |
| m | 페이오프 하이라이트는 해당 단어에 정확히, 카메라 정착 상태 | preflight `PAYOFF` 검사 |
| n | 리서치 단계에서 공식 수치를 실제 지오메트리로 실측 확인 (불일치 시 내레이션을 사실대로) | plan 메모 |
| o | 렌더 전 YouTube 토큰 확인 (반쪽 업로드 방지) | preflight --release `youtube_token` |
| p | 대양 구간에는 움직임 단서 필수 (육지 < 6 %, 느린 카메라, 움직이는 그래픽 없음 → 1.0초 이하) | preflight `deep-ocean still` |
| q | 같은 나라 에피소드 오프닝 중복 금지 (카메라 경로·방향·줌·첫 포커스·국기 등장 방식 변경, 전국은 초반에 표시) | preflight `opening` (openings.json 비교) |
| r | 와이드 샷 육지 위 구름 얼룩 금지 (z≤12 레이어 구름형 흰 얼룩 ≤ 1.5 %, `cloud_qc.py` / `decloud.py`, 실제 눈·빙하는 CLOUD_OK 사유) | preflight `[map]` |
| s | 핵심 물체(배·비행기 등)는 폰에서 보여야 함 (vehicle / key=True 액터는 screen_px 선언, 중앙값 ≥ 화면 폭 6 % = 65 px) | preflight `[quality]` |
| t | 흰 국기 채움 위 자막은 안 읽힘 → 국기 채움(제주 등 섬 포함)은 자막 띠(0.655H) 위에만, 줌인 전에 퇴장 | 스틸 확인 |
| u | 고급 국기 채움: 매끈한 윤곽(본토+주요 섬, ±0.03° 버퍼로 만 메움), 섬도 같은 테두리·그림자, 잔잔한 천 효과(amp ≤0.005, shade ≤0.12). 도시에서 원형으로 퍼지는 `RadialCut` 등록 | preflight / qc_kit |
| v | 도시 스케일 줌아웃은 상세 레이어 범위 안에서만 (서울 S2는 프레임 폭 ≤ 32 km), 넘으면 z9 확대로 흐려짐 | 스틸 확인 |
| w | 점 상태 변화는 배경과 대비 (회색 점은 도시 위에서 사라짐 → 어두운 슬레이트) | 스틸 확인 |
| x | 유튜브 앱 UI: 상단 칩 줄 0.13–0.19H, 오른쪽 버튼 열 → 큰 숫자 ≥0.25H, 라벨 상단 0.19H 아래 | 레이아웃 |

## 7. 콘텐츠 트랙 확장 & 비재난 지도 스토리텔링 규칙 (2026-10-26)
GGT 연속 카메라 위성지도 포맷을 아래 5대 트랙으로 확장하며, **트랙 1(기업+지도)**과 **트랙 2(AI+지도)**를 주력으로 제작합니다.
1. **[MAIN] Track 1 — 기업 스토리 + 지도 (`TRACK="company"`)**: 글로벌 기업의 탄생지·전환점·공급망·본사를 실제 지도 좌표와 경로로 연결 (예: NVIDIA — 산호세 데니스 식당(1993) → 대만 신주 TSMC 팹 → 산타클라라 엔비디아 본사; 코카콜라 — 애틀랜타 펨버턴 약국 → 차타누가 첫 보틀링 → 글로벌 공급망).
2. **[MAIN] Track 2 — AI 트렌드 / AI 탄생·역사 스토리 + 지도 (`TRACK="ai"`)**: AI의 역사적 전환점과 글로벌 데이터센터·칩·모델 거점을 지도에 앵커링 (예: 1956 다트머스 워크숍 → 2012 토론토 → 2016 런던 딥마인드/서울 알파고 → 2022 샌프란시스코 OpenAI → 글로벌 기가와트 AI 데이터센터).
3. **Track 3 — 미스터리 사건 + 지도 (`TRACK="mystery"`)**: 실제 미스터리 사건의 지리적 패턴·거리·단서·동선을 고해상도 지도 위에서 수사학적으로 추적 (예: 1978–1995 유나바머 우편물 폭발 사건의 시카고→솔트레이크→샌프란시스코→몬태나 링컨 오두막 지리적 프로파일링, 또는 1888 런던 화이트채플 기하학적 클러스터). 자극적·폭력적 묘사 없이 지리·포렌식 팩트 중심으로 광고 친화적(YouTube-safe) 톤 유지.
4. **Track 4 — 역사 스토리 + 지도 (`TRACK="history"`)**: 백악기 공룡 지질·화석 벨트, 고구려·백제 지정학, 미국 독립전쟁 주요 전투 경로 등.
5. **Track 5 — 인물 스토리 + 지도 (`TRACK="people"`)**: 역사적 인물(예: 링컨의 켄터키 통나무집 → 일리노이 스프링필드 → 게티즈버그 → 워싱턴 D.C.)의 생애 여정을 지도 위에서 연결.

### 비재난 트랙 공통 지도 규칙
- 모든 비트는 반드시 **실제 좌표(도시·건물·도로·해협·시설)**에 앵커링되어야 하며, 추상적 설명만 흐르는 빈 구간이 없어야 합니다.
- 고해상도 타일(`maps3/mosaic_hr.py`): z≥13 상세 레이어는 `esri`/`usgs`/`s2y20` 등 +1~+2 줌 오버샘플링 + Lanczos 리샘플링 + Unsharp Mask로 제작하여 건물·도로·시설 줌인 시 칼같은 선명도를 유지합니다 (`preflight.py` `lap_var_p85 ≥ 350`, `edge_grad_p85 ≥ 8.0`).
- 기상/태풍 그래픽(`geo_template/weather_fx.py`): 단순 평면 호/리본 대신 다층 나선형 비구름(`TyphoonSpiralFX` / `StormDeckFX`), 뚜렷한 태풍의 눈·아이월, 입자 풍향 흐름을 사용합니다.

### 추가 교훈 (2026-10-26)
| # | 교훈 | 자동 검사(preflight) |
|---|---|---|
| y | 고배율(z≥13) 지도 타일 흐림 금지: `mosaic_hr.py`로 +1/+2 줌 스티칭(Esri/USGS/S2-2020) + Lanczos + Unsharp 적용 | preflight `[map] sharpness` (`lap_var_p85 ≥ 350`, `edge_grad_p85 ≥ 8.0`) |
| z | 태풍·폭풍 그래픽은 다층 나선형 구름(`weather_fx.TyphoonSpiralFX`/`StormDeckFX`) + 눈(eye) + 풍향 입자 필수 | preflight `[quality] weather_fx` |
| aa | 5대 콘텐츠 트랙(`company`, `ai`, `mystery`, `history`, `people`) 선언 및 모든 비트 실제 지리 좌표 앵커링 | preflight `TRACK` |
| ab | 고해상도 Esri/USGS 레이어는 `ggt2` LUT 통과 후 채도 중앙값이 0.34–0.67에 들어오도록 크로마 보정 확인, 썸네일 배경 추출(`still2.py`) 시 `EXCL=BigNum` 필수 | preflight `stills` / `thumb` |

## 8. Step 0: 스토리·연출 기획안 선행 규칙 & 지역 전환·모바일 그리드 썸네일 기준 (2026-10-26)
- **Step 0 (렌더링/코드 작성 전 필수 기획 단계)**: 바로 렌더링하거나 기계적으로 템플릿에 끼워 넣지 않고, 반드시 먼저 **스토리·연출 기획안(Story & Visual Direction Blueprint)**을 수립합니다:
  1. **핵심 지리적 질문 & 훅(Hook)**: 왜 이 이야기를 지도 위에서 봐야 하는가?
  2. **비트별 스토리 전개(Beat-by-Beat Narrative Arc)**: 각 장소가 지리적·역사적·산업적으로 왜 중요한지 지도가 스스로 설명하도록 구성.
  3. **맞춤형 이펙트·그래픽·아이콘 설계(Bespoke Visuals)**: 단순 원(Ring)/점(Dot) 반복을 금지하고, 각 비트의 핵심 개념에 딱 맞는 전용 그래픽(예: 데니스 식당 부스 설계도, 300mm 웨이퍼 노광 스캔, 알파고 바둑판 수순, 우체국 소인 삼각측량망 등)을 설계.
  4. **카메라 & 지역 간 전환 안무(Camera & Cross-Region Choreography)**: 한 도시/국가에서 다른 지역으로 이동할 때의 줌아웃→이동→줌인 탄도(Ballistic) 경로와 판(Plate) 전환 설계.
- **지역 간 화면 전환(Cross-Region Transition) 필수 규칙 (교훈 ac·ad)**:
  - (ac) **탄도 아크(Ballistic Zoom-Out -> Pan -> Zoom-In) & 날짜변경선 최단경로**: 두 지역 간 거리 `D > 60 km` 이동 시 고배율(`w = 10~30 km`) 상태 그대로 수평 이동하면 저해상도 베이스 타일이 뭉개져 스쳐 지나가며 어색해집니다. 반드시 광역 스케일(`w_apex >= min(800 km, 0.5 * D)`)로 먼저 줌아웃한 뒤 이동하고 목적지 위에서 줌인해야 하며, 태평양 횡단(`-122° <-> +121°/+127°`)은 날짜변경선(`±180°`) 최단 경로로 이동합니다.
  - (ad) **국지 고해상도 판(Plate) 경계 노출 금지**: 9:16 세로 화면의 높이는 폭의 `1.78배`(`H = 1.78 W`)입니다. 상세 레이어(`z >= 11`)가 켜지는 스케일 `s0`에서 레이어 영역이 화면 높이보다 작으면 화면 안에 사각형 패치 경계선이 그대로 노출됩니다. 모든 레이어는 `s >= s0`인 모든 프레임에서 화면 전체(100%)를 덮어야 합니다 (`preflight.py` `[camera] partial_layer_edge == 0`).
- **유튜브 모바일 Shorts 3열 그리드 썸네일 안전 영역 (교훈 ae)**:
  - 모바일 채널 Shorts 탭 3열 그리드(`390×651`, 비율 `3:5`)는 `1080×1920` 원본 썸네일을 **`CROP_BOX = (x: 52..1028, y: 152..1768)`**로 상하좌우 크롭하며 하단 `y = 1610..1768`에는 조회수 바가 겹칩니다.
  - 모든 썸네일 상단 제목과 지도 라벨(외곽선·그림자 포함)은 반드시 **`SAFE_BOX = (x: 110..970, y: 220..1540)`** 안쪽에 배치해야 하며(`compose.py` `y0 >= 245`, `max_w <= 790`), `preflight.py`가 `thumb_<slug>_layout.json`으로 자동 검증합니다.
| af | 대륙/해양 간 이동(`D > 500 km`) 시 최소 `0.45 * min(D, 6000 km)` 폭으로 줌아웃하여 출발·도착지와 연결 궤적이 함께 보이게 하고 전환 구간 모션블러 제거 | preflight `[camera] ballistic_fails` |
| ag | 맞춤 그래픽/콜아웃 카드는 실제 건물 윤곽(`HeroFocus`)이나 `CountryLabel` 화살표를 가리지 않도록 아래쪽(`dy = +175..+230 px`)으로 오프셋하고 지시선(leader line)으로 연결 | preflight `[place] callout_offset` |
| ah | 미스터리·수사·기업·AI 트랙은 평면 도형 대신 `cinema_fx.py`의 다크 스포트라이트(`CinemaSpotlightFX`, Firefly Cartography 방식 주변부 감광·채도 억제 + 핵심 구역 스포트라이트)와 740–850px 대구경 입체 그래픽(마닐라 사건 파일, 폴라로이드, 폴리스라인 테이프, 3D 압정+처지는 붉은 실, 타임라인 스크럽 바, 신문·편지 하이라이터 비교, 3D 바둑판, 300mm EUV 웨이퍼·벤치마크 HUD) 필수 | `cinema_fx.py` + 스틸 시트 검수 |
| ai | 조잡한 다중 텍스트 박스·어두운 대시보드 카드 금지: GeoGlobeTales 원본 문법대로 밝고 선명한 위성지도(화면의 85~90%) 위에 7~8px 흰색 다이컷 스티커 테두리+드롭섀도가 적용된 3D/벡터 스티커(`ggt_sprites.py`: 범인 실루엣, 수사관, 경광등 경찰차, 3D 웨이퍼, 3D 바둑판 등) + 짧은 1~3단어 Pill 라벨만 배치하여 직관적으로 의미 전달 | `ggt_sprites.py` + 스틸 검수 |
