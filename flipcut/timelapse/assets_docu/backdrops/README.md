# assets_docu/backdrops — 공용 9:16 컷인 배경 6종

2026-11-23. `map` 씬과 `vignette`(컷인) 씬을 번갈아 쓰는 하이브리드 파이프라인의
**컷인 배경 은행**. 모든 에피소드가 같은 6장을 재사용하고 그 위에 `assets_docu`
스프라이트를 JSON 좌표로 얹는다. MP4 렌더·GitHub 푸시 없음.

## 규약

| 항목 | 값 |
|---|---|
| 캔버스 | 1080×1920 RGB (9:16, 알파 없음 · 전면 불투명) |
| 원판 | `raw/*.png` 941×1672 (images 생성) → 1.15× LANCZOS 업스케일 |
| 그레이드 | docu 뱅크 톤 — 채도 0.52~0.66, 약한 S, 소프트 비네트 |
| 무대 | 배경마다 `stage_y`(유닛 발끝이 딛는 y) · `horizon_y` |
| 자막 안전대 | `y ≥ 1580` — 장면 요소 0. 2줄 자막(54px)이 1596~1723에 들어간다 |
| 자막 스크림 | 배경마다 `sub_scrim`(70~180) — 크림 #F7F2E7 대비 5.5:1을 만족하는 최소값 |
| 빈 무대 | 인물·글자·배 **0**. 배경에 무언가 박히면 다른 편에 다른 인물을 못 올린다 |

## 수록 6종

| id | 이름 | 용도 | stage_y | horizon_y | sub_scrim |
|---|---|---|---|---|---|
| `bg_temple_interior` | 고대 예루살렘 성전 내부 회랑 | 기도·계시·클라이맥스 (언약궤·제사장·선지자) | 1240 | 1010 | 140 |
| `bg_ancient_city_wall` | 고대 근동 석조 성벽과 성문 언덕 | 선전포고·협상·포위 대치 (군단·공성) | 1290 | 760 | 180 |
| `bg_night_encampment` | 밤 구릉지와 멀리 타오르는 군영 횃불 | 야간 정적·잠든 군대·밤의 반전 | 1420 | 700 | 70 |
| `bg_stormy_sea` | 폭풍우 지중해·홍해와 갈라지는 구름 | 항해·난파·기적 (배 없이 순수 배경) | 1180 | 905 | 70 |
| `bg_wilderness_desert` | 시내산·가나안 사막 협곡과 황혼 | 출애굽·광야 여정·족장 (성막·이주민) | 1430 | 930 | 85 |
| `bg_modern_war_room` | 현대 작전실·외교 회담실과 도시 야경 | 현대 지정학·외교·기술 (회담·브리핑) | 1560 | 980 | 70 |

## 파일

| 경로 | 내용 |
|---|---|
| `bg_*.png` | 그레이드 완료 1080×1920 배경 6장 |
| `raw/*.png` | 생성 원판 (`bg_temple_interior_v1.png`은 부조 인물이 있어 폐기한 1차 원판) |
| `../backdrops_manifest.json` | 인덱스 — id / ko / use / stage_y / horizon_y / light / sub_scrim / prompt / qc |
| `../../docu_backdrops.py` | 생성·그레이드·합성·시트·QC 모듈 |
| `../../../downloads/flipcut_story_backdrops_sheet.png` | 검증 시트 (6장 + 합성 3컷 + QC) |
| `../../out_docu/backdrops_qc.json` | QC 레코드 (알파·자막대·합성 기하·육안 판정) |

## 재생성

```bash
cd work/timelapse
python3 docu_backdrops.py --gen            # raw 결손분만 images 생성 (--id 로 한 장)
python3 docu_backdrops.py                  # raw → 1080×1920 → manifest
python3 docu_backdrops.py --check           # QC만 (쓰기 없음)
python3 docu_backdrops.py --sheet           # downloads/flipcut_story_backdrops_sheet.png
```

`--check`는 1080×1920·RGB·텍스트/인물 0·합성 유닛이 y<1580·자막이 안전대 안을
확인하고, 하나라도 어긋나면 exit 2로 멈춘다.

## 컷인에서 쓰는 법

배경 위에 유닛을 얹을 때는 `docu_backdrops.place()`를 쓴다 — 발판·링 없이
접지 그림자만 그리고, 배경 `light`로 색온도를 맞춘다.

```python
from docu_backdrops import compose
cut = dict(bg="bg_ancient_city_wall", layers=[
    ("unit_assyria_docu", 512, 1302, 326, 0.46, 0.70, 0.74),   # aid, cx, foot_y, h, sat, shadow, gain
], sub=("성문 앞, 아시리아 군단이 언덕을 오른다", "성벽은 아직 침묵한다"))
frame, boxes = compose(cut)      # 1080×1920 RGB, 스크림 + 2줄 자막 포함
```

- `sat`·`gain`으로 배경 채도·광량에 유닛을 맞춘다(낮 장면 0.74~0.82, 야경 0.42).
- 유닛 발끝은 `stage_y`에 맞춘다. `stage_y`가 안전대(1580)보다 낮은 배경이 없으므로
  큰 유닛은 발끝을 올려 잡아야 한다(예: 현대 작전실은 1560).
- 물 위 합성은 아직 보류다 — 이 뱅크의 선박 스프라이트가 3/4 부감(지도 문법)이라
  수면선이 맞지 않는다. 수평 시점 선박 스프라이트가 생기면 `bg_stormy_sea` 위에 얹는다
  (`place(..., water=True)`의 물밑 반사·물보라·앞 물마루 마스킹은 그때 쓰도록 남겨 뒀다).

## QC (2026-11-23)

- 6/6 1080×1920 RGB, 모서리 알파 255(불투명), 육안 확인 텍스트 0·인물 0.
- 컷인 예시 3컷: 유닛 발끝 y1252 / y1302 / y1470 — 모두 y<1580. 자막 2줄은
  1596~1723 안전대 안. 장면 요소가 안전대를 침범한 컷 0.
- 자막 대비(스크림 후 밴드 평균): 5.55:1 ~ 8.84:1. 스크림 전 최악은 성벽 3.14:1이라
  `sub_scrim`을 배경별로 올려 잡았다(성벽 180, 성전 140).
- 시트 텍스트 겹침 0, 프레임 이탈 0.
