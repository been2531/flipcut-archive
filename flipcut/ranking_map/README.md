# ranking_map — @histriphy 문법 1:1 랭킹 리빌 (`@globeflipx` / FlipCut)

2026-12-04. `@histriphy`(42.7만 구독)의 **숫자 랭킹 리빌** 숏폼을 프레임 단위로 뜯어
1:1로 재현한 엔진이다. 42° 틸트 위성 지도 위에 **영토를 국기 텍스처로 채우고**,
상단에 `#순위 + 국명`을, 그 **바로 아래**에 초록 값을 붙인다(정지 시안과 같은 문법 —
텍스트는 항상 영토 **위쪽 밴드**, 영토는 그 아래).
1호 《GDP 2075》 = 1080×1920 · 30fps · 42.0초.

이전 정지 시안(`work/histriphy_1to1/`)에서 이어받아 **모션·카운트업·오디오**를 붙였다.
프롭 스티커는 벡터 클립아트가 아마추어처럼 보여 **넣지 않는다**(레퍼런스처럼 위성 + 국기 채움 +
텍스트만). 정말 얹을 때는 실사 컷아웃을 별도 레이어로 붙인다.

## 실행

```bash
cd <repo root>

# 1) 오디오 (BGM 트랙 + 임팩트 SFX 믹스, -14.5 LUFS / TP -2.0 dBTP 마스터)
python3 -m flipcut.ranking_map.audio \
        --spec flipcut/ranking_map/episodes/gdp2075.json --out mix.wav

# 2) 영상 (raw 프레임을 ffmpeg로 파이프)
python3 -m flipcut.ranking_map.episode \
        flipcut/ranking_map/episodes/gdp2075.json --out gdp2075.mp4
#    분할 렌더(PNG/JPEG 시퀀스) 후 합치기
python3 -m flipcut.ranking_map.episode ... --frames frames --start 0 --end 11
ffmpeg -framerate 30 -i frames/f%05d.jpg -i mix.wav -c:v libx264 -crf 19 \
       -pix_fmt yuv420p -c:a aac -b:a 192k -shortest -movflags +faststart out.mp4

# 3) 검수 시트 (0.5초 간격)
python3 -m flipcut.ranking_map.qc_sheet out.mp4 sheet.jpg --step 0.5 --cols 7 --split 2
```

## 모듈

| 파일 | 역할 |
|---|---|
| `engine.py` | 42° 틸트 원근 카메라 · 메르카토르 캔버스 굽기(위성/국기/마스크) · **호모그래피 워프**(프레임당 1회) · 톤(탈색·바다·림·비네트·헤이즈) · 텍스트/스프라이트 합성 |
| `audio.py` | **실제 프로듀싱된 BGM + 임팩트 SFX 샘플**로 편집·덕킹·마스터 (템포 정렬, 라이저 스웰 정렬, loudnorm 2패스) |
| `episode.py` | 타임라인(인트로 3.2s → 국가 2.6s×10 → 몽타주 0.7s×10 → 히어로 5.8s) · 카운트업 · **안전 밴드 카메라 프레이밍(`fit_cam`)** · ffmpeg 파이프 |
| `qc_sheet.py` | 완성 MP4에서 0.5초 간격 검수 시트 |
| `qc/layout_qc.py` | **지도 가림 게이트** — 프레임별 영토 마스크 안에 들어온 텍스트 픽셀 수를 세어 0이어야 통과 |
| `tools/fetch_plate.py` | EOX Sentinel-2 타일 → 메르카토르 플레이트(`assets/plates/*.jpg` + `*.json`) |
| `episodes/gdp2075.json` | 편 스펙(순위·값·섹션 길이) |
| `cams.json` | 국가별 오토핏 카메라(경도·위도·고도·틸트·FOV) |

## 오디오 (실제 소스 · 2026-12-04 교체)

이전 버전은 신스·808을 파이썬으로 합성했다(외부 샘플 0). 전자음·아마추어 질감이 나서
**실제 프로듀싱된 BGM 1트랙 + 임팩트/브람/라이저/whoosh SFX 8종**으로 갈아엎었다.
`audio.py`는 편집·타이밍·덕킹·마스터만 한다(합성 코드 없음).

| 구간 | 오디오 |
|---|---|
| 인트로 0–3.2s | BGM의 808·킥을 하이패스로 걷어내고 로우패스가 열리는 빌드(0.14→1.0) + 라이저(피크가 3.2s에 오도록 배치) |
| 첫 국가 3.2s | **드롭** — 브람 + 딥 임팩트 + 저역 whoosh, BGM 풀밴드 |
| 국가 컷 10회 | 딥 임팩트 2종 교대 + 컷 직전 whoosh, BGM은 컷마다 4.2 dB 덕킹 |
| 몽타주 29.2–36.2s | 0.7초 임팩트를 **0.42초로 잘라** 겹침 방지, 덕킹 4.5 dB, 29.2s에 라이저+서브 라이즈 |
| 히어로 36.2s | 최대 타격(브람 0.74 + 서브 드롭 0.50 + 임팩트 0.50) + 4.4초 테일 |

- **템포 정렬**: 국가 1컷 2.6초 = **6박** → BGM을 140 → **138.46 BPM**으로 피치 유지 타임스트레치(rubberband).
  그래야 21개 컷이 전부 박 위에 떨어지고, 42초 내내 위상이 밀리지 않는다.
- **BGM 다듬기**: 컴프레서(3.2:1) + 룩어헤드 피크 리미터(-13 dBFS)로 원곡의 큰 킥만 눌러
  임팩트가 드러나게 하고, 컷마다 사이드체인 근사 덕킹. 베드는 RMS **-22.5 dBFS** 고정.
- **마스터**: 22 Hz 하이패스 → loudnorm 2패스 **-14.5 LUFS / TP -2.4 dBTP**
  (AAC 인코딩 후 실측 **-14.5 LUFS · -2.2 dBTP · LRA 3.9 LU**).
- **QC**: `qc/audio_gdp2075.json` — 컷 21개 전부 SFX 어택이 **±15 ms 이내**(겹치는 whoosh 포함 측정)에 떨어지는지 자동 검사.
  스펙트로그램 `qc/audio_gdp2075_spectrogram.png`.
- 에셋 재생성: `python3 flipcut/ranking_map/tools/fetch_audio.py` (BGM 트랙 교체는 `--bgm <Mixkit 번호>` + `bgm/cue.json`의 bpm/drop 수정)

## 레이아웃 규칙 (지도 가림 0건)

정지 시안 실측을 상수로 고정했다(`episode.py` 상단).

| 요소 | 값 |
|---|---|
| 국명 | 중심 `0.185H` · 92px (몽타주 74 · 히어로 132) |
| 초록 값 | 중심 `0.2445H` — 국명 바로 아래 · 124px → 폭 0.55~0.63W |
| 영토 안전 밴드 | 세로 `0.308~0.738H` · 가로 `0.035~0.965W` |
| 히어로 `IN 2075` | 값 아래 `0.313H` (영토 위가 아님) |
| 크레딧 | 하단 두 줄 `0.796H` / `0.822H` — 한 줄이면 프레임 폭을 넘어 잘린다 |

`fit_cam()`이 샷의 **줌 양 끝**(rank 1.16→0.93, montage 1.00→0.93, 히어로 0.92→1.14)에서
영토 bbox를 재어 안전 밴드에 넣는다. `alt`는 **키우기만**(줌아웃 — 위성 화질 보존) 하고,
세로는 카메라 주점 `cy` 평행이동으로 민다(42° 틸트·구도는 그대로).

```bash
# 지도 가림 게이트 — 10개국 + 몽타주 + 히어로 전 구간, 위반 0건이어야 PASS
python3 -m flipcut.ranking_map.qc.layout_qc --json layout_qc.json
```

### 엔진 핵심 — 왜 호모그래피인가

정지 시안은 화면 픽셀마다 역투영(`tilt_map.invert_grid`)으로 위성을 다시 샘플링했다.
지면이 평면이고 카메라가 원근 카메라이므로 **지도↔화면 매핑은 정확히 호모그래피**다.
그래서 위성·국기·마스크를 메르카토르 픽셀 공간에 **한 번만** 굽고, 프레임마다
`cv2.warpPerspective` 한 번으로 투영한다(같은 화질에 프레임당 약 3배 빠름, 1080×1920 기준 0.4~0.7s).

플레이트 사각형 밖(원거리)은 **안쪽 사각형에서 시작하는 코버리지 페이드**로 어둠에 잠기게 해서
플레이트 경계선이 화면에 드러나지 않게 했다.

## 리듬 (레퍼런스 실측)

- 국가 전환 **2.6초**, 그 안 **+1.1초**에 값이 한 번 더 튀는 리빌(스케일 펄스 + 글로우 부스트)
- 후반 **0.7초** 급속 몽타주 10컷
- 카메라: 컷마다 alt×1.16 → ×0.93 줌인(이징), 히어로 컷은 ×0.92 → ×1.14 줌아웃
- 값: 1.05초 카운트업(자릿수 고정 `$00.0 TRILLION`)

## 라이선스 / 출처

- 위성: **EOX Sentinel-2 cloudless 2016 by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016), CC BY 4.0** — 영상 설명란·고정댓글 크레딧 필수(`episodes/gdp2075_description.txt`에 포함)
- 국경: Natural Earth 10m admin-0 (public domain)
- 국기: flagcdn.com (public domain)
- 서체: Anton, Montserrat (SIL OFL 1.1)
- 음악: Mixkit Stock Music Free License — Arulo, “Praise the Lord”(트랙 262). 효과음: Freesound **CC0** 8종.
  파일·출처·라이선스 원문은 `assets/audio/LICENSE.md`, 해시는 `assets/audio/manifest.json`.

## 알려진 한계

- 위성은 **정사영 플레이트**다. 레퍼런스(Google Earth)의 3D 지형 돌출은 없다 — 틸트 원근과 지형 셰이딩으로 근사.
- 플레이트 해상도(z5~z6) 때문에 강한 줌인(1.3배 이상)에서는 위성이 부드러워진다.
- 프롭 없음 — 벡터 클립아트는 아마추어처럼 보여 뺐다(`[#31840]`). 실사 컷아웃을 쓸 수 있으면 그때 붙인다.
