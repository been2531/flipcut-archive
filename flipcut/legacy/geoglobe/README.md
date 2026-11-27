# GeoGlobeTales 스타일 3D 지구 줌인 지리 숏츠 파이프라인

사람 손 없이 `config 하나 → 세로형 MP4 1편`을 뽑는 렌더링 파이프라인입니다.
GeoGlobeTales의 핵심 공식(우주에서 지구 전체 → 목표 지점 초고속 줌인 → 국경 네온 하이라이트 →
3D 핀/수치 팝업 → 나레이션·자막)을 코드만으로 재현합니다.

산출물: `/workspace/downloads/geoglobe_sample.mp4` (20.3 s, 1080×1920, 30 fps, H.264+AAC),
`/workspace/downloads/geoglobe_preview.png`, `/workspace/downloads/geoglobe_frames.png`.

---

## 1. 렌더링 방식 결정 (브리프 1단계)

| 항목 | 확인 결과 |
|---|---|
| Python | 3.12.16 |
| uv | 없음 |
| Node.js / Playwright / Chromium | **없음** → 브라우저 프레임 캡처 경로 사용 불가 |
| FFmpeg | 시스템 PATH에 없지만 `imageio-ffmpeg` 바이너리(9.0.2)로 실행 가능 |
| GPU / RAM | 2 vCPU, 컨테이너 메모리 약 1.5 GB, GPU 없음 |

→ **WebGL/Three.js 방식은 불가**(Node·Chromium 부재). 대신 **NumPy 벡터 연산으로 구면을
레이 트레이싱**하는 방식을 택했습니다. 프레임당 2.07 M 픽셀을 8개 가로 밴드로 나눠 계산해
메모리 피크를 500 MB 아래로 유지하고, 평균 **1.2 s/프레임**을 냅니다. 결과는 카메라 수학만으로
결정되므로 재현성이 100%이고, 브라우저 없이도 1080×1920 원본 해상도로 바로 나옵니다.

## 2. 데이터

| 자산 | 출처 | 비고 |
|---|---|---|
| 지구 텍스처 8192×4096 | NASA GIBS `BlueMarble_ShadedRelief_Bathymetry` (WMS) | 해저 지형 포함, 퍼블릭 도메인 |
| 고해상 디테일 패치 2860×3960 | 같은 레이어, 남미 bbox 전용 요청 | 줌인 후반 선명도 확보 |
| 국경선 | Natural Earth 1:10m `admin_0_boundary_lines_land` | CHL–ARG 피처 97개를 이어 붙임 |
| 국가 폴리곤 | Natural Earth 1:10m `admin_0_countries` | 영토 색칠 마스크 |
| 폰트 | Noto Sans KR (가변 웨이트) | 자막·타이틀 |

## 3. 코드 구조

```
work/geoglobe/
├── render.sh                     # 오디오 → 6개 구간 렌더 → concat → mux (전체 실행)
├── targets/chile_argentina.json  # 이 편의 모든 파라미터(카메라 키·비트·대본·자막·카드)
├── assets/                       # 텍스처·GeoJSON·폰트
├── out/                          # 세그먼트, mix.wav, cues.json, 프리뷰
└── geoglobe/
    ├── globe.py    구면 레이 트레이서(텍스처 샘플링·조명·대기광·영토 마스크·디테일 패치)
    ├── motion.py   이징 곡선 + 카메라 키프레임 트랙(log 거리 보간)
    ├── geo.py      Natural Earth 로딩, 국경 피처 체이닝, 등장방형 래스터화, 측지 거리
    ├── style.py    네온 라인(코어+2단 글로우+케이싱), 핀, 라벨 카드, 비네트, 방사형 모션블러
    ├── scene.py    프레임 합성: 카메라·마스크·국경 진행 애니메이션·타이포·자막·그레인
    ├── audio.py    Edge-TTS 나레이션 + 합성 SFX(드론·라이저·임팩트·쉬머) + 믹스
    └── pipeline.py CLI (전체 렌더 / 구간 렌더 / 스틸 미리보기)
```

## 4. 실행

```sh
cd /workspace/work/geoglobe
sh render.sh                      # 전체 (오디오 ~15 s + 렌더 ~12.5 min + mux 2 s)

# 특정 시점 미리보기(스틸)
python3 -m geoglobe.pipeline --config targets/chile_argentina.json --stills 8.6,12.4,17.5

# 구간만 다시 렌더 (셸 300초 제한 대응)
python3 -m geoglobe.pipeline --config targets/chile_argentina.json --skip-audio \
        --video-only --frames 300:400 --out out/seg/seg_300.mp4
```

## 5. 이번 편 타임라인 (20.3 s)

| 시각 | 화면 | 사운드/자막 |
|---|---|---|
| 0.0–1.3 | 우주에서 지구 전체, 타이틀 인 | "칠레와 아르헨티나는 5,308 km의 국경을 공유합니다" |
| 1.3–4.4 | 지구 자전하듯 남미로 회전 | 드론 + 라이저 시작 |
| 4.4–8.3 | 초고속 3D 줌인(방사형 모션블러) | "세계에서 세 번째로 긴 국경" |
| 8.3–8.6 | 도착 임팩트 플래시 | 임팩트 |
| 8.6–13.7 | 국경 네온 드로우온(북→남), 영토 색칠, 국가 라벨, "국경 길이 5,308 km" 카드 | "칠레 길이 4,300 km, 평균 폭은 177 km" |
| 13.7–20.3 | 안데스 능선 클로즈업 펀치인, "칠레 평균 폭 177 km" 카드 | "국경은 안데스 산맥 능선을 그대로 따라 그어졌습니다" |

## 6. 다른 지역으로 재사용

`targets/*.json` 하나만 새로 쓰면 됩니다.

- `border.a3` : 국경을 공유하는 두 나라 ISO3 (예: `["USA","RUS"]` → 베링해협)
- `camera.keys` : `{t, lat, lon, dist, fov, ease}` 목록. `dist`는 지구 반지름 배수(1.0=표면)
- `fills` : 영토 색칠(국가별 색·강도)
- `beats` : 임팩트·색칠·드로우온·라벨 시각
- `narration` : TTS 문장과 자막 문장(숫자는 TTS에서 한글 독음으로 적고 자막은 아라비아 숫자)
- `detail_patch` : 클로즈업 구간용 고해상 패치 bbox

## 7. 알려진 한계

- 국경선은 Natural Earth 10m 기준이라 실제 조약선과 수백 m~수 km 오차가 있고, 남극/빙원 구간처럼
  데이터가 끊긴 곳은 `gap_deg`에서 선이 분리됩니다. 그려진 선 길이(4,676 km)와 공식 5,308 km는
  다른 값이므로 화면 숫자는 공식 값을 씁니다.
- 영토 색칠 마스크는 4096×2048이라 줌인 후반에는 경계가 부드러워집니다(가까워지면 자동 페이드아웃).
- 텍스처는 GIBS Blue Marble(약 500 m/px) 한계로, 더 깊이 줌하면 디테일 패치도 부드러워집니다.
