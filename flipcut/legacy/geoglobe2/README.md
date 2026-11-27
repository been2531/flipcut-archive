# GeoGlobeTales 1:1 스타일 숏츠 렌더 파이프라인 v2

config 한 벌 → 1080×1920 / 30fps / H.264 MP4 한 편을 사람 손 없이 뽑는 렌더러입니다.
v1(구면 레이 트레이싱 지구본)의 조잡한 질감 문제를 없애기 위해, **지도 평면 카메라 + 국기
클로스 텍스처 + 딥 글로우 네온 + 글래스모피즘 HUD** 로 렌더 방식을 전부 새로 작성했습니다.

산출물(이번 편):
* `/workspace/downloads/geoglobe_v2_sample.mp4`  — 20.0 s, 600 frames, H.264 High + AAC 48 kHz 스테레오
* `/workspace/downloads/geoglobe_v2_preview.png` — 대표 프리뷰(국기·네온 국경·HUD 카드)
* `/workspace/downloads/geoglobe_v2_frames.png`  — 12프레임 시퀀스 시트

---

## 1. v2에서 바뀐 것 (레퍼런스 4장 분석 반영)

| v1 문제 | v2 구현 |
|---|---|
| 흐릿한 저해상도 텍스처 | NASA Blue Marble 6144×3072 단일 티어 + 타일 단위 시네마틱 그레이딩/샤프닝 (이음새 없음) |
| 단색 영토 | 국기 텍스처를 국가 bbox에 매핑 + 접힘(클로스) 셰이딩·스페큘러·원단 그레인을 미리 구워 넣음 (`bake_flag`) |
| 밋밋한 선 | 국경 외곽선 = 화이트 코어 + 골드 헤일로, 네온 국경 = 5단 멀티스케일 딥 글로우 + 다크 케이싱 + 핫 코어 + 진행 헤드 스파크 |
| 어색한 UI 박스 | 글래스모피즘 카드(백드롭 블러 48px, 1px 그라디언트 보더, 코너 틱, 좌측 액센트 바, 모노 라벨 + Inter 800 숫자) |
| — | 3D 광택 핀(스프라이트) + 지면 그림자 + 펄스 링, 트래블링 펄스, 베지어 이징 카메라, 촬영 톤(비네트·헤이즈·그레인·블룸) |

## 2. 구조

```
work/geoglobe2/
├── assets/            world_6k.jpg, us.png, ca.png, Inter.ttf, NotoSansKR.ttf, JetBrainsMono.ttf
├── out/prep/          미리 계산해 둔 지리 캐시 (링 좌표, 지구본 국경 마스크, 국경 폴리라인)
├── prep_assets.py     캐시 생성 (한 번만 실행)
├── audio_build.py     나레이션(Edge-TTS) + 드론/라이저/임팩트/후시미 + 덕킹 + 마스터 → out/mix.wav
└── gg2/
    ├── cam.py         평면(맵 테이블) 핀홀 카메라 → 호모그래피, 이징, 키프레임 트랙
    ├── textures.py    티어 로드 + 타일 그레이딩 + 워프
    ├── geo.py         Natural Earth 로딩/국경 추출/측지 거리
    ├── flags.py       국기 클로스 베이크, 영토 마스크, 화면 워프
    ├── borders.py     국경 트림패스 드로우온 + 딥 글로우
    ├── fx.py          글로우/블룸/비네트/그레인/그리드/플래시/셰이크
    ├── ui.py          타이포, 글래스 패널, 3D 핀, 리더 라인
    ├── globe.py       오프닝용 정사영 지구본(대기광·성단·국경 발광)
    ├── scene.py       타임라인(=config) + 프레임 합성
    └── render.py      CLI (구간 렌더 / 스틸)
```

## 3. 실행

```sh
cd /workspace/work/geoglobe2
python3 prep_assets.py                     # 1회 (지리 캐시)
python3 audio_build.py                     # 나레이션·사운드 → out/mix.wav
python3 -m gg2.render --stills 0.4,6.2,9.5 # 미리보기 스틸
python3 -m gg2.render --start 0 --end 4 --out out/seg/seg_000.mp4   # 셸 300s 제한 때문에 4초씩 5분할
# 이후 concat + mux (ffmpeg concat demuxer → -c copy, 그다음 mix.wav mux)
```

프레임당 약 1.3–2.4 s (2 vCPU), 600프레임 ≈ 13분. 피크 RSS 약 650 MB.

## 4. 타임라인 (이번 편)

| 구간 | 화면 | 사운드 |
|---|---|---|
| 0.0–3.25 | 우주에서 지구본 줌인, 국경 라인 발광 | 드론 + 라이저 |
| 3.25 | 임팩트 + 화이트 플래시로 맵 뷰 전환 | 임팩트 |
| 3.4–5.2 | 미국(성조기)·캐나다(단풍잎기) 국기가 서→동으로 펼쳐짐 | 후시미 + 클로스 사운드 |
| 7.6–11.4 | 국경 네온 드로우온(태평양→대서양), 핀 낙하, HUD 카드 팝업 | 일렉트릭 험 + 카드 클릭/차임 |
| 11.4–13.3 | 국경 전체를 보여주며 카드 유지 | — |
| 13.3–19.0 | 49선 클로즈업 푸시인 | 후시미 + 임팩트 |
| 19.0–20.0 | 페이드아웃 | 리버브 테일 |

## 5. 다른 나라로 재사용

`gg2/scene.py` 상단의 `CAM_KEYS`(t, lon, lat, zoom, tilt, bearing, ax, ay)와
`BEAT`/`SUBS`만 바꾸고, `prep_assets.py`의 `save_rings(a3, lon_min)`에 대상 국가 ISO3를 추가하면
같은 파이프라인으로 다른 국경 편을 만들 수 있습니다. 국기 PNG는 flagcdn.com의 w2560을 사용했습니다.

## 6. 검증 / 한계

* 출력 스펙: 20.00 s, 600 frames, 1080×1920, 30 fps, H.264 High, AAC 192 kbps — ffprobe로 확인.
* 나레이션: 문장별 TTS 실측 길이(2.61 / 3.95 / 5.15 / 2.50 / 3.09 s)에 맞춰 자막·비트를 배치.
  300–3200 Hz 대역 에너지로 발화 구간이 계획 시각과 일치함을 확인(육안/청취 검수는 미실시).
* 국경 길이: 화면 수치는 공식 8,891 km. Natural Earth 10m 국경 폴리라인 자체의 측지 길이는
  본토 구간 약 5,776 km(알래스카 구간 별도)이라 그린 선과 숫자는 다른 값입니다.
* 국기는 국가 bbox에 맞춰 늘려 매핑(레퍼런스와 동일한 방식). 알래스카·하와이는 bbox에서 제외.
* 텍스처는 Blue Marble(약 500 m/px) 한계로 최대 줌(≈55 px/deg)에서는 다소 부드러워집니다.
