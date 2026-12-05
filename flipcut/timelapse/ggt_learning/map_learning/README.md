# 지도형 레퍼런스 분석기

공용 Python 코어는 검토자가 남긴 시간 주석을 `brandmap` 또는 `rankingmap` 프로필로 집계합니다. 원본 영상에서 사실이나 타임스탬프를 자동 추출하지 않으며, 만들어진 프로필은 제안일 뿐입니다. 분석 결과가 제작용 에피소드 JSON을 자동 수정하지 않습니다.

## 입력 매니페스트

필수 최상위 값은 다음과 같습니다.

- `schema`: `flipcut.map_reference_learning/1.0`
- `profile`: `brandmap` 또는 `rankingmap`
- `topic_family`: 비교할 주제군
- `references`: 검토된 영상 배열

각 영상에는 고유 `id`, `title`, `url`, 실제 `duration_s`, 시간순 `items`가 필요합니다. 각 항목에는 `label`, `start_s`, `end_s`가 필요합니다. `brandmap`에는 검증된 `location`이, `rankingmap`에는 양의 정수 `rank`, `location`, `value`도 필요합니다. 위치는 레퍼런스의 시각적 표현을 베끼지 말고, 별도 근거로 확인합니다. 브랜드맵 항목에는 선택적으로 정규화한 `location_key`(예: `JP-13`)와 사람이 관찰한 `display_mode`(`single`, `sequence`, `cluster`, `hero_plus_count`, `callout`, `unknown`)을 추가할 수 있습니다. 브랜드맵에는 `asset_type`, `overview` 구간, 로컬 파일 검사용 `video_file`도 선택 사항입니다. 랭킹맵은 상단 `metric`과 `direction`을 기록합니다.

항목에는 선택적으로 사람이 검토한 `cues` 객체를 둘 수 있습니다. 여기에 `region_start_s`, `logo_start_s`, `voice_start_s`/`voice_end_s`, `caption_start_s`/`caption_end_s`를 초 단위로 기록하고, 관찰 가능한 경우 `voice_text`, `caption_text`, `caption_relation`, `caption_position`, `caption_treatment`, `caption_line_count`, `readability`도 기록합니다. `caption_relation`은 `verbatim`, `faithful_paraphrase`, `partial`, `mismatch`, `none`, `unknown` 중 하나입니다. 누락된 시각은 추정해 채우지 말고 생략합니다. 분석기는 로고-지역, 음성-로고, 음성-자막의 시작 오프셋과 자막 종료-음성 종료 오프셋을 계산해 표본 분포와 주석 커버리지를 냅니다. 이는 관찰 통계이지 자연스러움 점수나 고정 타이밍 처방이 아닙니다.

영상 단위로 선택형 `camera_segments`를 기록해 줌·팬을 분석할 수 있습니다. 각 구간은 `start_s`, `end_s`, `movement`(`pan`, `zoom_in`, `zoom_out`, `pan_zoom`, `cut`, `hold`, `other`)와 `evidence_quality`(`pixel_measured`, `frame_estimated`, `model_estimate`, `unknown`)를 갖습니다. 선택 필드 `from_scale`/`to_scale`은 overview 기준 상대 확대율(예: `1`→`3`은 3배 확대), `from_center`/`to_center`는 `[longitude, latitude]`, `subject_key`는 연결된 지역 식별자입니다. 쌍으로 된 값은 둘 다 입력해야 합니다. 모델 추정값은 픽셀 계측값과 분리 집계되며, 카메라 주석이 없는 영상의 움직임을 분석기가 자동 추정하지 않습니다. BrandMap의 `unit_density`는 행정구역별 후보 수를 집계할 뿐 화면 용량을 추론하지 않으므로, 실제 표시 용량은 지도 폴리곤과 로고 배치의 렌더 검증으로 결정합니다.

분석에 쓸 시간 범위는 사람이 원본 영상에서 검토합니다. 시작·끝 시각은 항목이 실제로 보이는 구간으로 표기하고, 음성·자막·로고 큐도 실제 프레임/오디오를 기준으로 별도 측정합니다. 영상 길이·항목 수·분류를 불확실성 메모와 함께 관리합니다. 샘플 영상 분석과 사용자의 설명이 다르면 어느 한 쪽을 임의로 사실로 채택하지 않습니다.

## 실행

저장소 루트에서:

```bash
python3 -m flipcut.timelapse.ggt_learning.map_learning.run \
  --manifest path/to/reviewed-observations.json \
  --out /tmp/map-reference-analysis
```

`video_file`을 제공한 항목은 ffprobe로 실제 길이와 가로세로 크기를 대조합니다. `--contact-step 2`를 추가하면 로컬 영상에서 2초 간격 연락표를 만듭니다. 연락표 기능에는 `opencv-python-headless`와 `Pillow`가 필요합니다.

출력은 `analysis.json`과 `report.md`입니다. 프로필 요약에 기존 렌더러 기준 브랜치·경로·대응 설정이 포함됩니다. 브랜드맵은 `ggt_template/brandmap/spec/*.json`의 `regions[]`와 `narration/outro`, 랭킹맵은 `origin/feat/ranking-map-1to1`의 `flipcut/ranking_map/episodes/*.json`와 그 엔진 설정을 각각 참고합니다. 랭킹맵 브랜치가 아직 BrandMap PR에 합쳐지지 않았다면 해당 렌더러를 분석기가 실행하지 않습니다.

## 검사와 Actions

```bash
python3 -m pytest -q flipcut/timelapse/ggt_learning/map_learning/tests
```

GitHub Actions의 **map-reference-learning**은 `workflow_dispatch`에서 저장소에 이미 커밋한 검토 매니페스트 경로를 받아 같은 테스트·분석을 실행하고 30일 보관 아티팩트로 올립니다. 영상 내려받기, 채널 크롤링, 로고 수집 또는 게시 동작은 하지 않습니다. 분석 입력과 렌더 스펙은 분리되며, 승인 없이 렌더 규칙에 반영되지 않습니다.
