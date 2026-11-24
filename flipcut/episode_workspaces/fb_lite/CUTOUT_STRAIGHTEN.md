# cutout_straighten — 모듈 구조 설계 (v2core 이식 대기)

FlipCut Lite 15초 테스트에서 확정한 **특이점(국경선 떼어내 일자 비교)** 장치의 재사용 모듈입니다.
`/workspace/flipcut-archive` 원격 푸시/PR은 하지 않았고, 로컬에서만 동작·검증했습니다.

## 1. 무엇을 하는가

1. 앞 컷에서 지도 위에 **이미 그려진 폴리라인**(측정선·국경·하천·경로 무엇이든)을 그 자리에서 들어올립니다
   (그림자 생성 + 살짝 떠오름 + 지도가 어두워짐). 떼어낸 자리에는 흐린 자국(ghost)이 남습니다.
2. 접시(board)로 날아가면서 **화면 좌표계의 코드(chord) 방향으로 회전**하고, km 실제 길이 기준 축척으로 줄어듭니다.
3. **왼쪽 끝을 고정한 채 당겨서** 곡선을 일자로 폅니다(당기는 앞쪽은 줄 위, 남은 꼬리는 그 형상을 유지한 채
   끌려오면서 서서히 회전 → 밧줄이 팽팽해지는 느낌).
4. 여러 개를 같은 축척으로 나란히 놓고, 가장 긴 것과 기준의 **차이 구간을 골드로 덧그립니다**
   (짧은 쪽 끝에서 수직 점선 낙하 + 차이 수치).

`france_brazil_border` 전용 코드는 없습니다. 입력은 **(lon/lat 폴리라인, 그 선을 그린 카메라, km)** 뿐이고,
행 위치·타이밍·색·차이 비교 대상은 전부 데이터입니다.

## 2. API

```python
from cutout_straighten import CutoutStraighten, Ribbon

# (a) 코드로 직접
board = CutoutStraighten(
    [Ribbon(pts_730, km=730, name="BRAZIL", cam=gv2.Cam(-52.8, 3.4, 9.0),
            row=0.495, t_fly=(0.26, 0.72), t_pull=(0.80, 1.55), lift=(0.08, 0.28),
            label_t=1.30),
     Ribbon(pts_623, km=623, name="SPAIN", cam=gv2.Cam(0.3, 43.3, 15.0),
            row=0.325, from_map=False, fly_from_px=(-320, 300),
            t_fly=(1.55, 1.85), t_pull=(1.85, 2.60))],
    x0=0.135, px_per_km=1.08, dim=(0.08, 0.95, 0.80),
    diff=("SPAIN", "BRAZIL"), gap_label="107 km")

board.draw(frame_rgba, t_local)      # 프레임에 바로 합성(RGBA in place)
board.boxes(t_local)                 # 이 레이어가 그린 글자 박스 → 겹침 QC에 그대로 투입
```

```python
# (b) 에피소드 JSON만으로 (render15.py가 실제로 쓰는 경로)
board = CutoutStraighten.from_story(beat, resolve, cam_factory=gv2.Cam)
```

`beat["cutout"]` 예시(현재 `ep15/story_v2.json` 5컷 그대로):

```json
"cutout": {
  "x0": 0.135, "px_per_km": 1.08, "dim": [0.08, 0.95, 0.80],
  "diff": ["SPAIN", "BRAZIL"], "gap_label": "107 km", "ghost": true,
  "ribbons": [
    {"measure": ["c4_guiana", "730 km"], "km": 730, "name": "BRAZIL",
     "row": 0.495, "cam": [-52.8, 3.4, 9.0], "from_map": true,
     "fly": [0.26, 0.72], "pull": [0.80, 1.55], "lift": [0.08, 0.28], "label_t": 1.30},
    {"measure": ["c2_pyrenees", "623 km"], "km": 623, "name": "SPAIN",
     "row": 0.325, "cam": [0.3, 43.3, 15.0], "from_map": false,
     "fly_from_px": [-320, 300], "fly": [1.55, 1.85], "pull": [1.85, 2.60], "label_t": 2.35}
  ]
}
```

`measure: [beat_id, measure_text]` 는 그 컷이 이미 그린 측정선을 그대로 가져오라는 참조입니다.
`resolve(ref) -> (lonlat_pts, cam_tuple)` 만 에피소드 쪽에서 제공하면 됩니다(현재 `render15.Board._measure`).

## 3. 그리기 규격

| 항목 | 값 | 이유 |
|---|---|---|
| 리본 코어 | 11 px, 크림 `(255,244,220)` | 지도 위 측정선(7 px)보다 굵게 = 종이에서 떠서 가까워짐 |
| 다크 키라인 | 좌우 3.2 px `(12,10,9)` α224 | comp의 `MEASURE_EDGE`와 같은 규격 |
| 끝 틱 | 26 px 수직 | 화살촉 대신 자(ruler) 끝처럼 — 측정이 아니라 물체로 읽히게 |
| 이름 | Cinzel-Bold 54, 자간 0.06em | 지명 폰트 단일 규격 |
| 수치 | PlayfairDisplay-Bold 58 | comp의 measure 라벨 폰트 |
| 차이 표기 | 골드 `(231,189,120)` 꼬리 + 밝은 골드 `(255,214,96)` 107 km | 어두운 접시 위 판독성 |
| 그림자 | 오프셋 없이 블러 9, α150×lift | 들린 정도를 그림자로만 표현 |

## 4. v2core 이식안

1. `ggt_template/v2core/cutout_straighten.py` 로 파일 이동 (PIL/numpy만 의존, 현재 그대로 동작).
2. `render_v2.frame()` 한 곳에 훅:
   ```python
   cut = next((b for b in story["beats"] if b.get("cutout")), None)
   if cut and <이 프레임이 그 컷>: 
       board = CutoutStraighten.from_story(cut, resolve, cam_factory=gv2.Cam)  # 캐시
       board.draw(fr, t)   # frame_plate 직후, draw_overlays 직전
   ```
   `resolve`는 `comp.collect`가 만든 measure item과 같은 폴리라인을 쓰면 카메라·좌표가 자동 일치.
3. QC 게이트 신설 2종:
   - `CUTOUT_BOARD`: 보드 컷에서 (a) 리본 수 ≥ 2, (b) `px_per_km` 동일, (c) 두 리본의 왼쪽 끝 x 동일,
     (d) `diff` 구간 길이 == (긴 km − 짧은 km) × px_per_km ±2 px
   - `CUTOUT_LABEL`: 보드가 그린 글자 박스를 기존 겹침 감사에 합류(현재 `boxes()`로 이미 노출됨)
4. 카메라 잠금은 모듈이 아니라 렌더러 몫: 이 테스트는 `allow_reframe=False`로 그렸습니다
   (`render_v2.frame`은 occlusion 리프레임을 허용해 고정 카메라에서 줌 펄스가 됨).

## 5. 남은 결함 / 판단 필요

- 보드 컷에서 지도 라벨(`GUYANE FRANÇAISE`·`BRAZIL`)은 일부러 모두 뺐습니다. 리본이 이름을 들고 오므로
  같은 이름이 두 번 나오지 않게 한 것인데, 컷 전환 순간 지도 라벨이 사라지는 게 어색하면
  `beat["cutout"]["keep_map_labels"]` 같은 스위치로 0.3초 페이드아웃을 넣을 수 있습니다.
- `107 km`는 공식 측정치가 아니라 730−623의 산술 차이입니다(두 값 자체는 story의 `basis_note` 기준 공식 수치).
- 보드 컷 첫 프레임(33 ms)은 자막이 아직 없습니다(`cap_lead=0.03`). 훅 규칙을 0.0초로 조이려면
  `cap_lead=0`으로 빌드 후 재렌더.
