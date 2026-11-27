# cutout_straighten — 지도에서 국경선을 떼어내 일자로 펴서 비교하는 장치

`ggt_template/v2core/cutout_straighten.py` (2026-11-20 `feat/cutout-straighten`에서 정식 이식).

고정 카메라 지도가 움직이는 카메라에 없는 것을 하나 할 수 있다면, **잉크 자체가 지도를 떠나는 것**이다.
플레이트 위에 이미 그려진 폴리라인(국경·하천·벽·도로·해안 무엇이든)을 그 자리에서 들어올려
(그림자 + 살짝 떠오름 + 지도가 어두워짐, 떼어낸 자리에는 흐린 자국), 접시(board)로 날려 보내고,
**왼쪽 끝을 고정한 채 당겨서** 일자로 편다. 여러 개를 같은 축척으로 나란히 놓으면 길이를 서로 읽을 수 있고,
가장 긴 것과 기준의 **차이 구간을 골드로 덧그린다**(짧은 쪽 끝에서 수직 점선이 내려오고 차이 수치가 붙는다).

프랑스·브라질 전용 코드는 한 줄도 없다. 입력은 **(lon/lat 폴리라인, 그 선을 그린 카메라, km)** 뿐이고,
행 위치·타이밍·색·비교 대상은 전부 에피소드 데이터다.

## 1. API

```python
from cutout_straighten import CutoutStraighten, Ribbon, board_for_beat

# (a) 코드로 직접
board = CutoutStraighten(
    [Ribbon(pts_730, km=730, name="BRAZIL", cam=gv2.Cam(-52.7, 3.3, 14.5),
            row=0.495, t_fly=(0.10, 0.62), t_pull=(0.66, 1.45), lift=(0.02, 0.22),
            label_t=1.20),
     Ribbon(pts_623, km=623, name="SPAIN", cam=gv2.Cam(0.3, 43.3, 15.0),
            row=0.325, from_map=False, fly_from=(-320, 300),
            t_fly=(1.45, 1.78), t_pull=(1.78, 2.55), label_t=2.30)],
    x0=0.135, px_per_km=1.08, dim=(0.06, 0.85, 0.80),
    diff=("SPAIN", "BRAZIL"), gap_label="107 km")

board.draw(frame_rgba, t_local)      # 프레임에 바로 합성(RGBA in place)
board.boxes(t_local)                 # 이 레이어가 그린 글자 박스 → 겹침 QC에 그대로 투입
```

```python
# (b) 에피소드 데이터만으로 (렌더러·QC가 실제로 쓰는 경로)
board = board_for_beat(story, beat, cam_factory=gv2.Cam)
```

`beat["cutout"]` 예시(현재 `episodes/v2/france_brazil_border_lite/story_v2.json` 9컷 그대로):

```json
"cutout": {
  "x0": 0.135, "px_per_km": 1.08, "dim": [0.06, 0.85, 0.80],
  "diff": ["SPAIN", "BRAZIL"], "gap_label": "107 km", "ghost": true,
  "ribbons": [
    {"measure": ["c6_border", "730 km"], "km": 730, "name": "BRAZIL",
     "row": 0.495, "cam": [-52.7, 3.3, 14.5], "from_map": true,
     "fly": [0.10, 0.62], "pull": [0.66, 1.45], "lift": [0.02, 0.22], "label_t": 1.20},
    {"measure": ["c2_spain", "623 km"], "km": 623, "name": "SPAIN",
     "row": 0.325, "cam": [0.3, 43.3, 15.0], "from_map": false,
     "fly_from_px": [-320, 300], "fly": [1.45, 1.78], "pull": [1.78, 2.55],
     "label_t": 2.30, "lift": [0.0, 0.0]}
  ]
}
```

- `measure: [beat_id, text]` — 그 컷이 지도 위에 이미 그린 측정선을 그대로 가져오라는 참조다.
  `resolve_from_story(story)`가 그 컷의 오버레이 `pts`와 그 컷의 첫 카메라 키를 돌려주므로,
  떼어낸 잉크가 **보였던 그 자리·그 크기**에서 출발한다(같은 선을 두 번 그리지 않는다).
- `from_map: false`인 리본은 지도에 없던 선이다. `fly_from_px`(화면 px)에서 날아 들어오고,
  날아오기 전에는 화면 가장자리로도 새지 않는다(알파 0).
- 타임은 전부 **그 컷의 로컬 초**다.

## 2. 렌더러 훅

`render_v2.frame()` 한 곳에서만 붙는다(에피소드별 코드 0):

```python
board, board_t = cutout_at(story, tl, t)      # beat["cutout"]을 가진 컷이 t를 소유할 때만
if board is not None:
    board.draw(fr, board_t)                   # frame_plate 직후, draw_overlays 직전
    cut_boxes = list(board.boxes(board_t))    # 프레임 글자 겹침 감사에 합류
```

- 보드는 `_CUTOUT_BOARDS`에 (스토리, 컷 id)로 한 번만 만든다 — 펴는 동작은 순수 계산이다.
- `story["cam_lock"] = true`면 `occlusion.apply(..., allow_reframe=False)`. 고정 카메라 에피소드에서
  occlusion 솔버가 피사체를 담으려 카메라를 넓히면 그게 곧 줌 펄스이기 때문이다(포맷이 금지).
  카메라 잠금은 모듈이 아니라 렌더러 몫이다.
- 고정 카메라 에피소드의 렌더는 `python3 render_v2.py pipe <t0> <t1> <out.mp4>` — PNG 왕복 없이
  x264로 바로 흘리고, 프레임별 글자 박스·겹침을 함께 기록한다(1컷 1플레이트에서는 PNG 저장이 그리기보다 비싸다).

## 3. 그리기 규격

| 항목 | 값 | 이유 |
|---|---|---|
| 리본 코어 | 11 px, 크림 `(255,244,220)` | 지도 위 측정선(7 px)보다 굵게 = 종이에서 떠서 가까워짐 |
| 다크 키라인 | 좌우 3.2 px `(12,10,9)` α224 | comp의 `MEASURE_EDGE`와 같은 규격 |
| 끝 틱 | 26 px 수직 | 화살촉 대신 자(ruler) 끝처럼 — 측정이 아니라 물체로 읽히게 |
| 이름 | Cinzel-Bold 54, 자간 0.06em | 지명 폰트 단일 규격(`LABEL_TYPE`과 같은 얼굴) |
| 수치 | PlayfairDisplay-Bold 58 | comp의 measure 라벨 폰트 |
| 차이 표기 | 골드 `(231,189,120)` 꼬리 + 밝은 골드 `(255,214,96)` 107 km | 어두운 접시 위 판독성 |
| 그림자 | 오프셋 없이 블러 9, α150×lift | 들린 정도를 그림자로만 표현 |

## 4. QC 게이트 2종 (`qc_v2.py`)

- **`CUTOUT_BOARD`** — 보드가 보드인지 잰다:
  (a) 리본 ≥ 2, (b) 모든 리본의 그려진 길이 = `km × px_per_km` ±2 px, (c) 모든 리본의 왼쪽 끝 **x** 동일
  (행은 달라야 한다 — 그게 비교를 만든다), (d) 보드 축척이 한 값, (e) **금색 차이 구간을 그린 프레임에서 되읽어**
  `(긴 − 짧은) × px_per_km`와 대조(둥근 끝 반폭 허용), (f) `gap_label` 수치 = 두 km의 차,
  (g) 펴기가 컷 안에서 끝나야 한다.
- **`CUTOUT_LABEL`** — 보드가 그린 이름·수치·차이 라벨 박스를 같은 프레임의 지도 텍스트·캡션과 함께 겹침 감사에 넣는다
  (플래너가 그리는 글자가 아니라 모듈이 직접 그리므로 `TEXT_LOCK`·`LABEL_COLLIDE`가 보지 못하던 층이다).

둘 다 `qc_v2.main()` 게이트 목록에 등록되어 있다.

## 5. 테스트

```
cd ggt_template/v2core && python3 -m unittest discover -s tests -v
```

10개: 리샘플/정규화(코드 방향)/당기기 끝점·단조성, 리본 길이 = km×축척, km만 바꾸면 길이만 바뀜,
실제 에피소드 스토리에서 보드 구성(측정선 재사용, 라벨 4→5개), RGBA 요구·잉크/골드 픽셀 검출,
글자 박스 프레임 내부.

## 6. 실측 결과

| 편 | 보드 | 측정값 |
|---|---|---|
| 15초 테스트 (`work/fb_lite`, 2026-11-19) | 5컷 중 마지막 1컷, 623 vs 730 | 장치 성립 확인 |
| 64초 본편 (`france_brazil_border_lite`, 2026-11-20) | 9/10컷, 730(브라질) 788.4 px vs 623(스페인) 672.8 px @1.08 px/km | 금색 구간 122.0 px 그려짐 / 계산 115.6 px, `CUTOUT_LABEL` 겹침 0.000(15프레임·154쌍) |

## 7. 남은 결함 / 판단 필요

- 보드 컷에서 지도 라벨은 일부러 모두 뺐다(리본이 이름을 들고 오므로 같은 이름이 두 번 나오지 않게).
  컷 전환 순간 지도 라벨이 사라지는 게 어색하면 `beat["cutout"]["keep_map_labels"]` 같은 스위치로
  페이드아웃을 넣을 수 있다 — 지금은 넣지 않았다.
- `107 km`는 공식 측정치가 아니라 730 − 623의 산술 차이다(두 값 자체는 `basis: official`).
- 보드가 있는 컷의 첫 프레임(33 ms)에는 자막이 아직 없다(`cap_lead=0.03`). 0으로 조이면 첫 프레임부터 실린다.
- 펴는 동작은 화면 좌표계 코드(chord) 기준이다. 투영이 극단적으로 왜곡되는 위도에서는
  리본의 형태가 지도 위에서 보이던 것과 달라 보일 수 있다(현재 두 사례는 위도 3°·43°로 문제 없음).
