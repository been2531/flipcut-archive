# audio_bank — 3개 재생목록용 오디오 뱅크

2026-11-23 구축. 12개 배경 비트 + 18개 효과음, **전부 이 저장소에서 합성**(샘플 0개) → 라이선스는 CC0-1.0(우리 것). 기존 `modules/bgm.py`(2종)·`modules.narrate._sfx_bank`와는 다른 템포·조성·악기 조합으로 만들어 3개 재생목록이 서로 겹치지 않는다.

같은 날 저녁 **스토리 서사 효과음 8종**(`sfx_*`, playlist `story`)을 추가했다. 하이브리드
JSON 2.0 파일럿(`scenarios/hybrid_v2/`)의 컷인에서 한 줄에 하나씩 쓰는 세트다.

## 파일

```
audio_bank/
  build_audio_bank.py   합성·정규화 러너 (--only biblical|historical_war|modern_geo)
  build_story_fx.py     스토리 효과음 8종 러너 (자기 8개 id만 갱신, 기존 항목 불변)
  analyze.py            스펙트럼 중심·RMS·배드 간 상호상관(중복 측정)
  story_fx_report.py    8종 QC — 레벨·대역 분포·모노 합·상호상관·파형/스펙트로그램 시트
  manifest.json         id·bpm·loop·LUFS·true peak·seam·recipe·analysis
  beds/*.wav            12종, 48 kHz 24-bit stereo, 정확한 루프
  sfx/*.wav             18종 + 스토리 8종, 48 kHz 24-bit stereo
```

## 배드 12종

| playlist | id | 길이 | BPM | 재료 | LUFS |
|---|---|---|---|---|---|
| biblical | `bib_lyre_dorian_72` | 10.00 s | 72 | 도리안 리라 아르페지오 + 프레임 드럼 + D2 드론 | −23.0 |
| biblical | `bib_desert_wind_16` | 16.00 s | — | 사막 바람(밴드 노이즈) + 원거리 종 + 저역 드론 | −23.0 |
| biblical | `bib_temple_sub_60` | 12.00 s | 60 | 성전 서브 드론 + 배음 쉬머 + 심장 박 | −23.0 |
| biblical | `bib_march_dust_96` | 10.00 s | 96 | 먼지 행군(로우 탐 + 그레인) | −23.0 |
| historical_war | `his_drum_78` | 12.31 s | 78 | 저역 전쟁 드럼(실측 레퍼런스 78 BPM과 동일) | −23.0 |
| historical_war | `his_drum_113` | 8.50 s | 113 | 저역 전쟁 드럼(113 BPM) | −23.0 |
| historical_war | `his_steel_drone_16` | 16.00 s | — | 차가운 금속 공명 + 보잉 패드 | −23.0 |
| historical_war | `his_ticks_8` | 8.00 s | — | 시계 틱 + 서브 드론(긴장) | −23.0 |
| modern_geo | `mod_pulse_130` | 7.38 s | 130 | 뉴스 펄스(4-on-floor) | −23.0 |
| modern_geo | `mod_data_ticks_8` | 8.00 s | — | 디지털 틱 + 소프트 서브 | −23.0 |
| modern_geo | `mod_omen_16` | 16.00 s | — | 저역 오멘 드론 + 슬로우 라이저 | −23.0 |
| modern_geo | `mod_engine_12` | 12.00 s | — | 선박 엔진 험 + 소나 스웰 | −23.0 |

## 효과음 18종

| playlist | ids |
|---|---|
| biblical | `bib_shofar` `bib_stone_stamp` `bib_scroll` `bib_crowd` `bib_arrow` `bib_water_drop` |
| historical_war | `his_thud` `his_metal_clash` `his_cannon` `his_radio_click` `his_alarm` `his_fabric` |
| modern_geo | `mod_sonar` `mod_data_blip` `mod_beep` `mod_stamp_thud` `mod_heli` `mod_glitch` |

## 스토리 서사 효과음 8종 (playlist `story`, 2026-11-23)

`build_story_fx.py`가 만들고 `story_fx_report.py`가 검사한다. 기존 12배드·18효과음은
이 러너가 쓰지 않는다(항목·파일 mtime `2026-11-23 14:26` 그대로).

| id | class | 길이 | 소리 | 대역(에너지 %) | LUFS | 피크 |
|---|---|---|---|---|---|---|
| `sfx_fire_crackle` | ambience | 2.80 s | 불길 타오름 + 불규칙 튀김, 48 Hz 서브 | 저42.9 / 중42.2 / 5k+0.0 | −16.9 | −6.0 |
| `sfx_storm_thunder` | ambience | 3.60 s | 바다 폭풍 — 근거리 균열 + 긴 저역 롤 | 서브74.0 / 저20.3 / 중5.6 | −18.9 | −6.0 |
| `sfx_sea_parting` | impact | 3.40 s | 물벽이 갈라지고 마른 틈이 열린 뒤 물러남 | 서브79.4 / 중13.4 | −16.0 | −6.0 |
| `sfx_temple_chime` | texture | 3.00 s | G2(98 Hz) 절제된 종 — 불협 배음 4개 | 저97.8 / 중0.8 | −13.6 | −6.0 |
| `sfx_scroll_rustle` | texture | 1.25 s | 양피지 세 번 펼침 + 종이 툭 | 중32.0 / 고68.0 | −16.3 | −6.0 |
| `sfx_gate_open` | impact | 2.90 s | 석문 갈림(7.5 Hz 트레몰로) → 1.62 s 착지 타격 | 서브69.7 / 중14.2 | −17.6 | −6.0 |
| `sfx_cyber_alert` | ui | 1.45 s | 작전실 경보 3펄스(520/780 Hz) + 데이터 틱 | 중92.4 | −10.8 | −6.0 |
| `sfx_breath_hold` | texture | 1.35 s | 문장 끝 여운 — 공기 + 58→36 Hz 서브 드롭 | 서브35.6 / 중48.7 | −18.8 | −6.0 |

- 정규화는 기존 효과음과 같은 **true peak −6 dBFS**(재생 길이가 짧아 LUFS는 참고값).
- **모노 합 손실 2 dB 이하**: 저역이 있는 종·경보·숨은 좌우 동일 채널(하스 지연 0)로 두어
  폰 스피커에서 합쳐질 때 상쇄되지 않는다. 노이즈 계열만 3~6 ms 지연.
- `sfx_breath_hold`는 0.10 s −3.6 dB → 0.35 s −14.1 dB → 0.60 s −20.9 dB로 빠진다(파일 기준 피크 대비).
  그래서 0.5~0.7 s 여운 칸에 깔아도 다음 컷 첫 음절을 덮지 않는다.
- 8종 상호 최대 정규화 상호상관 **0.28**(`sfx_sea_parting` × `sfx_breath_hold`, 둘 다 34 Hz 서브) → 서로 구분된다.
- 5 kHz 위 에너지는 8종 모두 **0.01% 이하** — "치지직" 스태틱 없음.
- 정지 시트: `out_story_fx/story_fx_sheet.png` (파형 + 스펙트로그램 8행), 사본 `downloads/flipcut_story_fx_audio_sheet.png`.
  수치: `out_story_fx/story_fx_qc.json`.

## 라우드니스

- **배드**: 통합 −23.0 LUFS (측정값 −23.01 ~ −23.00). 최종 컷에서 `modules.narrate.mix_voice`가 보이스 기준 −22 dB로 깔고, 마스터는 −14.5 LUFS.
- **효과음**: true peak −6 dBFS (원샷은 LUFS가 의미 없어 피크로 정규화, LUFS는 manifest에 참고 기록). `his_radio_click`·`mod_data_blip`은 0.25~0.30 s로 loudnorm 게이팅 블록보다 짧아 LUFS가 `-inf` → `lufs_note`에 명시.
- 상단(7.5 kHz 위)은 낮춰 뒀다. 대표 피드백 "치지직 소리가 너무 큼"에 맞춰 브라이트 노이즈가 스태틱으로 들리지 않게 한 처리다.

## 검증된 것

- 루프 이음매: 샘플 단차/피크 ≤ **0.022** (12종 전부) — 이음매 클릭 없음.
- 배드 간 중복: 최대 정규화 상호상관 **0.49** (`bib_temple_sub_60` vs `his_drum_113`, 둘 다 저역 드론이라 부분 상관). 같은 재생목록 안에서는 0.26 이하.
- 스펙트럼 중심은 manifest `analysis`에 기록(예: `bib_temple_sub_60` 179 Hz, `mod_engine_12` 366 Hz, `bib_lyre_dorian_72` 4.1 kHz).

## 쓰기

```python
from geo_bank import bank
import soundfile as sf
bed, sr = sf.read(bank.bed("his_drum_78"))
sfx, sr = sf.read(bank.sfx("sfx_sea_parting"))     # 스토리 8종도 같은 뱅크
```

재생목록별 기본값은 `playlist_presets.json`의 `playlists.<id>.audio`에 있다.
하이브리드 시나리오는 `audio.sfx_palette`에 `sfx_*` id를 직접 적는다(재생목록 무관).
