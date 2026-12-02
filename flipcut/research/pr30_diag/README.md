# 1단계 진단 증거 (P0-C 라벨 트레이스 · P1-A scale_pop · P1-C generic tags)

기준: `been2531/flipcut-archive` `main @0c1c152` (= CI 실행 `46795970827`, 2026-12-02 11:33 KST).

## 무엇을 어떻게 떴나

`main` 코드 그대로 `--qc-only` 정규 리플레이(0.2 s 게이트 cadence)를 로컬에서 돌려
`<episode>.label_traces.json` / `<episode>.label_qc.json` / `<episode>_qc_motion_strip.json`을
만들었고, CI 아티팩트와 같은 수치가 나오는 것을 먼저 확인했다.

* `panama_canal`: `G-LBL-REST` `geo:GATUN t=35.6 moved_px=19.47` — CI와 동일
* `hormuz_strait`: `geo:PERSIAN GULF t=37.8 16.25` · `geo:GULF OF OMAN t=38.0 2.0` — CI와 동일
* `motion_strip` `max_label_scale_pop_pct`: panama 23.1 % (4건, WARN) · hormuz 57.1 % (6건, FAIL) — CI와 동일

## 파일

| 파일 | 내용 |
|---|---|
| `panama_GATUN_trace.txt` / `.json` | `geo:GATUN` t=33.8–36.2 샘플별 `why`·offset·seat·pref·clamp·occ·edge + 재배치/호프 판정 |
| `hormuz_PERSIAN_GULF_trace.txt` / `.json` | `geo:PERSIAN GULF` t=36.8–38.2 |
| `hormuz_GULF_OF_OMAN_trace.txt` / `.json` | `geo:GULF OF OMAN` t=37.2–38.6 |
| `scale_pop_events_panama.json` | `label_scale_pop_events` 4건 (라벨 식별·원인 분류 포함) |
| `scale_pop_events_hormuz.json` | `label_scale_pop_events` 6건 |
| `../pr30_sheets/pr30_pop_events.jpg` | 10건 전부 prev/cur 크롭 + 분류 캡션 |
| `../pr30_sheets/pr30_ci_sheet.jpg` | `ci_sheet.py` 새 비교 시트(에피소드별 3프레임 + scale-pop 크롭) |

## 재현

```
cd flipcut/timelapse/ggt_learning
python3 episode_render.py --spec episodes/panama_canal.yaml --plates-dir <plates> \
    --work-dir <work> --out-mp4 <out>/panama_canal.mp4 --qc-only
python3 qc_motion_strip.py --video <run17>/panama_canal.mp4 \
    --out-png strip.png --out-json strip.json --label-traces <out>/panama_canal.label_traces.json
python3 diag_label_trace.py --traces <out>/panama_canal.label_traces.json \
    --qc <out>/panama_canal.label_qc.json --label geo:GATUN --from-s 33.8 --to-s 36.2
```

`<run17>`는 CI 실행 `46795970827`의 `render-panama_canal` / `render-hormuz_strait` 아티팩트
(`gh run download 46795970827 -R been2531/flipcut-archive -n render-panama_canal`).
