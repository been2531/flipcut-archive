# 성경 속 5대 제국 v3.1 — 본편 MP4 렌더 (2026-11-23)

## 산출물

| 경로 | 사양 |
|---|---|
| `downloads/flipcut_bible_5empires_v3_1.mp4` | **30.167초 · 1080×1920 · 30fps · 905프레임 · H.264 High CRF17 + AAC 192k 48k 스테레오 · 14.7MB** · `76dfb973…` |
| `downloads/flipcut_bible_5empires_v3_1_strip.png` | 0.5초 간격 **61프레임 전수 스트립** (1394×4860) — 실제 MP4 디코드 · `ac58ccc9…` |
| `downloads/flipcut_bible_5empires_v3_1_motion_sheet.png` | 모션 검수 시트 (1410×1890) — 표지 펄스 6 · 전환 04→05 6 · 07→08 6 · 유닛 도착 6프레임 |
| `work/timelapse/out_bible_v3/video.mp4` | 무음 마스터 (인코드본) |
| `work/timelapse/out_bible_v3/mix.wav` · `mix_report.json` | 최종 믹스 · 실측 |
| `work/timelapse/out_bible_v3/qc_report.json` · `qc_0000.json` | QC 실측 전체 · 905프레임 rect 기록 |
| `work/timelapse/out_bible_v3/layers/` | 1620px 레이어 캐시 16MB (재렌더 3분→40초) |

모듈: `bible3_tts.py`(8줄 Brian TTS) · `bible3_plan.py`(8컷 시계) · `bible3_video.py`(프레임·인코드) · `bible3_audio.py`(믹스) · `bible3_qc.py`(검수·스트립·시트)
문서: `work/timelapse/CIV_STYLE.md`에 `## 성경 5대 제국 v3.1 본편 MP4` 절 추가(재렌더 명령 포함).
**GitHub 푸시 없음.** v3.1 정지 시트·`out_bible/v3_1` 컷 PNG는 손대지 않았다(14:32 그대로).

## 타임라인

| 컷 | 구간 | 제국 | 나레이션 (Brian) | 도착 임팩트 |
|---|---|---|---|---|
| 01 | 0.00–5.38 | JERUSALEM | One city. Five empires. Fifteen hundred years. | — |
| 02 | 5.38–8.95 | EGYPT 1400 BC | First came Pharaoh's army. | 6.53 |
| 03 | 8.95–12.45 | ISRAEL & JUDAH 900 BC | The homeland split in two. | — (경로 없음) |
| 04 | 12.45–16.15 | ASSYRIA 722 BC | Assyria wiped out the north. | 13.65 |
| 05 | 16.15–19.77 | BABYLON 586 BC | Babylon burned Jerusalem. | 17.25 |
| 06 | 19.77–23.64 | PERSIA 539 BC | Cyrus sent the exiles home. | 20.93 |
| 07 | 23.64–27.02 | MACEDON 332 BC | Then came Alexander. | 24.64 |
| 08 | 27.02–30.16 | ROME AD 70 | And Rome took it all. | 27.98 |

v2의 1~6줄 mp3/워드클록은 바이트 그대로 재사용, 7·8줄만 새로 합성했다(`out_bible_video/tts3.json`).

## 브리프 4건 처리

1. **하단 대청소** — `civ_sheet.timeline()` 호출 제거 + `civ_sheet.header(..., bot_scrim=0)`(기본값 42로 하위 호환).
   y≥1580에는 어떤 레이어도 그리지 않는다. 자막은 `SUB_Y=1495` 1줄 → **실측 잉크 y=1489~1528**(요청 1490~1530, 스트로크 1px).
2. **표지 훅** — ★ 예루살렘 4겹 펄스가 0.08→0.98초(0.90초)에 55ms 시차로 22·46·78·116px 기저에서 0.22→2.17배로 확장(폭 5.4→2.0px, 블룸). 5제국 경계는 **방사형 점등 파면**(0.10→0.72초, 전면 55px + 후광 200px)이 지나가며 켜지고, 정착 프레임은 승인 시트와 동일.
3. **전환 0.4초** — 이전 제국 워시(국경 리본 제외)가 알파 1→0으로 깔린 위로 다음 제국 영토가 **함락지 거리장**으로 번진다(전선 금빛). 제목·배너·유닛은 컷에서 한 번만 그려 겹침 0.
4. **유닛 도착** — `civ_docu` 톤·그림자 비율(SH_SOFT 0.46 / SH_CORE 0.30)을 1080 타일로 분해: ①국소 소프트 스크림(α 0.18, blur 15) ②넓은 타원+발끝 코어 그림자 ③스프라이트. 이동은 **배너·라벨 rect 교차 0인 조합을 자동 선택** — 경로 추종(수직 16~26px 비켜 걷기, 마지막 38%에서 승인 앵커로 수렴) 또는 경로 접선 진입. 02·04·08 80px, 05·06 110px, 07 150px.

## 오디오

`audio_bank` biblical(CC0)만 사용: `bib_temple_sub_60`(0.72) + `bib_desert_wind_16`(0.42) 타일링 → **7.5kHz LPF** → 보이스 아래 **−22dB**, 간격에서 +8dB. 효과음은 표지 `bib_shofar`(−17dB rel peak), 도착 6곳 `bib_stone_stamp`(−21dB). 브로드밴드 whoosh 없음(대표님 기준).
**−14.5 LUFS · True peak −1.0 dBTP · LRA 3.8 LU**, 음성 −19.5 dBFS / 간격 −29.8 dBFS(10.3dB 분리).

## QC 실측 (인코드된 MP4에서 다시 잰 값)

- **자막 싱크 36/36 단어** — 발화 프레임의 슬롯 #FFD166 잉크 0.99~1.00, 발화 직전 0.00, 강조어는 팝(잉크 +1.5% 이상). 06 `THE`는 직전 `SENT`의 60ms 핸드오프 중이라 '다른 단어' 집계에서 분리(프레임 확인: CYRUS/THE/EXILES만 금색).
- **요소 교차 0 / 905프레임** (유닛·자막 × 배너·핀·라벨·헤더), **하단 밴드 침범 0**.
- **경로 표본 200점 × 텍스트 rect 0** (6컷, 01·03은 경로 없음).
- **하단 20%**: 디코드 프레임 vs 같은 시각 '지도만' 렌더 평균차 **1.67/255**(H.264 노이즈) — UI·텍스트 0.
- 길이·프레임·해상도 ffprobe 실측, 전 구간 디코드 무결.

## 판단·특이사항

- **경로를 유닛 아래에 깔았다.** 정지 시트는 경로를 마지막에 그리지만, 행군하는 유닛 위로 화살표가 지나가면 다리가 가려진다. 정지 프레임 기준 경로×텍스트 교차는 두 경우 모두 0.
- **유닛 이동은 컷마다 방식이 다르다.** 02·07·08은 배너가 경로를 막고 있어(02는 MEMPHIS 배너가 174px 폭 전차부대 통로를 막음) 경로 접선 진입으로 자동 축소됐다. 03은 승인 컷에 경로 자체가 없어 페이드인 후 정지.
- **03 유닛이 제자리인 것**이 브리프의 "유닛 도착 모션"에서 유일한 예외 — 시트에 경로가 없는 컷이라 새 경로를 만들지 않았다.
- **텍스트는 컷에서 하드 스위치**(크로스페이드 없음). 제목 겹침 0을 보장하는 대신 연속성은 영토 덮어쓰기가 만든다.
- 표지 경계 발광은 원래 얇은 선이라 폰 화면에서 약하다 → 점등 파면을 넣어 "켜지는" 순간을 만들었고, 정착 상태는 승인 시트 그대로 뒀다.
- 뱅크 베드는 원래 7.5kHz 위 에너지가 거의 없다(상대 −76dB → LPF 후 −82dB). LPF는 적용했지만 실질적으로는 원음이 이미 어둡다.
- `civ_sheet.header`에 `bot_scrim` 인자만 추가(기본 42로 기존 시트 무영향).
- 레이어 캐시는 `LAYER_VER` + 소스 mtime으로 무효화된다. 캐시 지우면 첫 컷 47초, 이후 컷 10~20초.

## 재렌더

```bash
cd /workspace/work/timelapse
python3 bible3_tts.py && python3 bible3_audio.py
python3 bible3_video.py seg 0 905 out_bible_v3/video.mp4
ffmpeg -i out_bible_v3/video.mp4 -i out_bible_v3/mix.wav -c:v copy -c:a aac -b:a 192k \
       -movflags +faststart /workspace/downloads/flipcut_bible_5empires_v3_1.mp4
python3 bible3_qc.py
```
