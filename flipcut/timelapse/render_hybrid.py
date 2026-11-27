#!/usr/bin/env python3
"""FlipCut · `flipcut-hybrid/2.0` 통합 렌더러 — JSON 1개 → 55~58초 1080×1920 MP4.

    python3 render_hybrid.py scenarios/hybrid_v2/bible_01_hezekiah_sennacherib.json \
            --out /workspace/downloads/flipcut_hybrid_hezekiah_55s.mp4

한 줄 실행으로 아래 5단계가 100% 자동으로 돈다. 새 그림은 0장 생성한다(기존 모듈 호출만).

  ① 검증  `scenarios/hybrid_v2/validate_hybrid.py` 를 그대로 불러 스키마 + 은행 대조를
          통과해야 다음 단계로 간다(실패 시 아무것도 렌더하지 않는다).
  ② 음성  컷별 `en-US-BrianNeural` 합성 + **실제 WordBoundary 단어 시각** 추출.
          문장 단위로 합성해 문장 사이에 다큐 호흡(pause)을 넣고, rate 를 ±6 % 안에서
          조절해 `seconds - lead - tail_s` 안에 낭독이 정확히 끝나게 맞춘다 → 컷 길이는
          JSON 의 `seconds` 그대로, 마지막 0.5~0.7 초는 **여운(tail)** 로 남는다.
  ③ 화면  `cut.scene` 분기.
            map      — `bible3b_video.base_plate/warp/unit_tiles` 로 카메라 창을 굽고
                       연속 카메라 워프(푸시인·팬·호흡 줌) + 진군 화살표 실시간 드로잉
                       + 유닛 행군(접지 그림자) + 핀 배너 + 도착 점등/포위 링
            vignette — `docu_backdrops` 배경 + `assets_docu` 스프라이트(깊이별 패럴랙스·
                       접지 그림자·미세 호흡) + `story_fx.py` 6종을 `t=clamp((p-from)/(to-from))`
                       시간축으로 실제 구동
          공통: 상단 **Cinzel 볼드 1줄 헤더**(y 150~190, `header_line` 또는 연대),
          지도 컷은 **영토 채색 + 발광 경계**(Cliopatria 실폴리곤 · 판에 1회 굽기),
          **박스 없는 72px 카라오케 자막**(y 1240~1308, 낭독 2~4단어 · 현재 단어 금빛),
          박스 없는 지명(스트로크 3.4px). 카드/배지 판은 쓰지 않는다 — 숫자는 스트로크로 띄운다.
          하단 y≥1580 은 어떤 레이어도 침범하지 않는다(프레임 단위 픽셀 검사).
  ④ 오디오 `audio_bank` 베드 + 팔레트 SFX + 컷 끝 `sfx_breath_hold`(−24 dB) →
          **−14.0 LUFS / −1.0 dBTP** 로 마스터 (화면 사건 시각에 SFX 정합).
  ⑤ QC    **인코드된 MP4 를 다시 디코드**해 전수 스트립·모션 시트를 만들고 자막 싱크
          (단어별 금빛 잉크 실측)·요소 교차 0·하단 밴드 0px·정지 프레임 0·오디오 실측을
          `out_hybrid_<ep>/qc_report.json` 에 남긴다.

  python3 render_hybrid.py <json> --plan-only        # 검증 + 타임라인만 (렌더 없음)
  python3 render_hybrid.py <json> --stills           # 컷별 대표 정지 1장 (합성 확인)
  python3 render_hybrid.py <json> --out x.mp4        # 기본: 100 % 순수 지도형 (컷인은 map_alt)
  python3 render_hybrid.py <json> --out x.mp4 --allow-vignette   # 컷인 배경 유지 (잠금 해제)
  python3 render_hybrid.py <json> --out x.mp4 --from-cut 3 --to-cut 5   # 부분 렌더

2026-11-24 (5차) — 깔끔판 공용 모듈 (히스기야 편 전용 아님 — 모든 시나리오 JSON 동일 마감):
  · 자막 고정    `SUB_SIZE`(66px) · `SUB_CAP_TOP`(1246) + 고정 caph — 컷별 축소/위치 흔들림 0.
                  920px 초과 구문은 폰트 축소 대신 2~3 단어로 자동 분할(`_enforce_width`).
  · 지도 잠금    컷인(vignette)은 `--allow-vignette` 없으면 기본적으로 `map_alt` 지도로 대체.
  · 정속 TTS     `TTS_RATE_PCT`(+0 %) — 컷 길이를 넘기는 컷만 +2 % 까지 (`episode_rate`).
  · BGM 단독     `SFX_ON=False` — 신스 SFX 도배 제거, 베드 하나만 −14 LUFS (`--sfx` 로 복원).
  · P1① 경로 라벨  JSON `"route_label": {"text": "{km} KM", "at": 0.56, "sub": "A → B"}`
                   + 화살촉 2겹 글로우 (`draw_route_label`). `{km}` = 핀 간 대권 거리 자동.
  · P1② 반전 스탬프 JSON `"strikes": [{"t": null, "kind": "x|strike|not", "lon": .., "lat": ..,
                   "size": 60, "width": 190, "label": "NOT …", "dx", "dy"}]` (`draw_strike`).
  · P1③ 그레인     `PARCHMENT_GRAIN`(0.022) — 지도 판에 곱셈 그레인, 자막·수치는 그 위.
  QC 게이트도 같이 내재화: 자막 크기·y 편차 0px, 구문폭 ≤920, P1 라벨 잉크/화살촉 halo/스탬프
  적색 화소/그레인 MAD % — 컷·편이 바뀌어도 같은 잣대로 자동 측정한다.

2026-11-24 (6차) — '지도 위 연출' 결함 8건을 모듈 규칙으로 바꾼 판:
  · 접지 그림자 0   `composite_unit` 이 `ground`(발밑 타원)를 **합성하지 않는다**. 컷인 유닛의
                   타원 그림자도 삭제 — 어떤 scene 에서도 유닛 발밑 그림자 0px.
  · 유닛 모션 정리  `unit_pose` v4 = **정사이즈(scale 1.00) + 0.25s 알파 페이드인 + ease_in_out
                   좌표 슬라이드**만. 팝인(0.45→1.12)·기울기(±4°)·바운스(7.5px)·스쿼시·먼지·
                   착지 링은 전부 제거(`--legacy-look` 재현용 `_unit_pose_stage4` 에만 남긴다).
  · 자막 하드 스왑  `Subtitle.draw` 는 **현재 구문 1개만** 그린다(이전 구문 크로스페이드 삭제).
                   `Subtitle.chunks_drawn(t)` 가 그 판단의 단일 진실 — QC 가 전 프레임 0겹침 검사.
  · 유닛 자리 예약  `_unit_plan` 이 컷당 1회 도착 지점을 옮기고(라벨·배지와 ≥10px 이격) 필요하면
                   횡이동 아크를 준다. 유닛 → 카운터 순서로 avoid 가 흐르므로 배지가 유닛을 밟지 않는다.
  · 오프닝 자리    `opening_layer(avoid=…)` 가 헤더·핀·자막과 겹치지 않는 상단 슬롯을 고른다
                   (편집 데이터에 `opening` 이 있을 때만 — 이 편 컷1 은 46 vs 1 을 쓰지 않는다).
  · 경로 라벨 대비  `route_label` 숫자는 크림 화이트 `#F8F1E3` + 먹 스트로크 4.2px (주황 영토 위 판독).
  · 컷 진입 무음   `GAP_LEAD_CAP`(0.20s) — 전환 직후 0.2초 안에 자막·유닛이 들어온다
                   (첫 컷만 0.0s). 유닛 등장 `UNIT_M0`(0.06) — 컷 시작 0.4초 안에 지도에 선다.
  · 함락 X 규칙    `draw_fall`/`draw_strike` 의 붉은 X 는 **함락된 도시**에만. 701 BC 라기스처럼
                   이미 함락된 도시 위에 X 를 겹쳐 지명을 가리지 않는다(이 편은 사마리아·예루살렘만).

2026-11-24 (7차) — GeoGlobeTales 1:1 모드 (`--ggt-1to1`):
  사용자 지적 "GeoGlobeTales 다른 점이 많다"에 대해, 실제 히트작 55컷 + 476×846 실프레임 59장을
  실측해 6가지를 **모듈 스위치 하나**로 내재화했다(기본 렌더는 플래그 OFF — 픽셀 그대로).
  · ① 색감      `ggt_plate_grade` — `grade_wh` 의 회갈색 재칠을 건너뛰고 **실제 위성 색**을 살린다
                (육지 채도 `GGT_LAND_SAT` · 감마 · 국소대비, 바다 `GGT_SEA` #08465E 청록 —
                실프레임 실측 (10,64,79)~(27,85,99)). 그레인 `GGT_GRAIN`(0.16) ·
                블룸 `GGT_BLOOM`(0.18) · 비네트 `GGT_VIG`(0.035). 현대 국경 점선 없음.
  · ② 헤더 제거 `Renderer.header` 가 빈 타일을 돌려준다. 대신 0~3초 `draw_ggt_hook` 큰 훅 텍스트
                (`ggt_hook` JSON · 없으면 `year_label`/`title`) — 3.05s 뒤 완전 소멸.
  · ③ 자막      `GGTSubtitle` — 40px Montserrat-Medium 문장형(5~7단어), 하단 1452~1520 고정,
                금빛 카라오케·팝·대문자 전부 끔. 동시 2구문 0(하드 스왑 유지).
  · ④ 굵은 그래픽 노란 점선 `GGT_ROUTE_W`(7px)/`GGT_ROUTE_DASH`(34,22) + 양 끝 **측정 눈금** +
                `860 KM` 라벨 52px + 지명 56px 흰 글로우(`_ggt_place_label`, Montserrat-Bold) +
                큰 붉은 X · 영토 불투명 채색. 병사 스프라이트는 `--ggt-units` 로만 복원.
  · ⑤ 0~3초 훅  `GGT_HOOK_STAGES` 0.0(0.585 초근접) → 1.0s(0.865 줌아웃+루트) → 2.1s(0.975 착지)
                → 2.7s(1.005 전체 판) + `GGT_HOOK_PAN` (출발 도시 쪽에서 시작).
  · QC        `qc_ggt_1to1` — 자막 크기·y·폭, 전 구간 2구문 프레임, 헤더 잉크 0px, 유닛 0,
                바다/육지 실측값을 한 번에 뽑는다(비교 시트 표가 이 값을 그대로 쓴다).

2026-11-24 (8차) — 1:1 비교 시트에서 눈으로 짚은 2건 + 모션 리듬 2건을 모듈에 내재화:
  · 경로 라벨 판독   `GGT_ROUTE_STROKE`(3.0) + `GGT_ROUTE_HALO` 이중 후광 + `GGT_ROUTE_INK`(흰색).
                   주황·모래 영토 위에서 크림 글씨가 묻히던 문제 — 디코드 프레임 실측 대비
                   4.78:1 → 10.8:1 (지형 대비 2.0 → 2.5).
  · 카운터 여백      `territory_border_dist` — 영토 폴리곤을 현재 카메라로 투영해 **rect↔경계선
                   최소 거리**를 재고, `GGT_COUNTER_MARGIN`(18px) 이상인 슬롯을 고른다(가로 오프셋
                   포함, 컷·비트당 1회 캐시). 그리기와 QC 가 같은 함수 → 경계 교차 0건 실측.
  · 줌 리듬        `_series_cr`/`_kf_log` — 로그 스케일 Catmull-Rom. 기존 smoothstep 은 단마다
                   속도가 0 이 되어 0.2/1.0/2.1/2.7s 에서 '뚝' 멈췄다. 이제 단 경계를 지나가는
                   속도가 이어진다(1.0s 실측 |v| 0.19 span/s ≠ 0) · 루트는 1.0~2.0s 에 완성.
  · 개막 프레임    훅 텍스트·첫 자막의 0.45s/0.1s 페이드인이 0.0초 프레임을 비웠다 →
                   훅은 첫 프레임 100 %, 첫 구문도 첫 프레임부터. `빈 화면(텍스트 0)
                   프레임` 게이트로 0/300 실측(자막 실제 알파까지 반영).
  · GGT 게이트      모드별 잣대 — 40px·2~7단어·y1452 고정·헤더 0·병사 0·그레인 0.05~0.6 % ·
                   카운터 여백 · 빈 화면 0. (기존 66px·2~4단어 잣대는 기본 모드 전용)
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / "scenarios"))
sys.path.insert(0, str(HERE / "scenarios" / "hybrid_v2"))

import bible3b_video as V            # noqa: E402  (base_plate / warp / unit_tiles / TOPFOG)
import bible_empires as BE           # noqa: E402  (Cam / measure / paste_text / _fit)
import civ_sheet as C                # noqa: E402  (header / banner / header_fog)
import story_fx as FX                # noqa: E402  (6 서사 효과)
import hybrid_core as H              # noqa: E402  (은행 로더)
import hybrid_core as HC             # noqa: E402  (모듈 상수 W/H 와 이름 충돌을 피한다)
import validate_hybrid as VAL        # noqa: E402  (스키마 + 은행 검증기)

W, H = 1080, 1920
CW, CH = V.CW, V.CH                   # 1620×2880 작업 캔버스 (1080×1920 @1.5x)
S = V.S
FPS = 30
TRANS_S = 0.34                        # 컷→컷 연속 흐름 (줌 스루 + 크로스디졸브) 길이
DOWNLOADS = Path("/workspace/downloads")
FFMPEG = "/workspace/bin/ffmpeg"
FFPROBE = "/workspace/bin/ffprobe"
CINZEL = C.CINZEL
MONT = BE.MONT_BLACK
KR = "/workspace/.local/share/fonts/NotoSansKR-Bold.ttf"   # 가변폰트 기본값이 Thin 이라 Bold 정적 인스턴스

# 2026-11-24 (깔끔판) 사용자 지시: 자막을 지도 중앙(영토+유닛) 바로 아래로 올린다.
#   대문자 잉크 상단 1246 = 세로 64.9 %, 밴드 1240~1308 = 64.6~68.1 % (요청 창 65~68 %).
SUB_TOP = 1240.0                      # 본문 자막 밴드 상단 (1080 그리드)
SUB_BOT = 1308.0                      # 밴드 하단 (스트로크·디센더 포함 실측 창)
SUB_CAP_TOP = 1246.0                  # 대문자 잉크 상단 — 세로 64.9 % (65~68 % 창)
SUB_CAP_TOP_LEGACY = 1340.0           # --legacy-look 비교용 (기존 70 % 대)
# 2026-11-24 (5차) 지시 ①: 자막 크기·y 위치를 **전 컷 100 % 고정**한다.
#   원인은 Subtitle._fit_size() 가 컷마다 가장 긴 구문에 맞춰 폰트를 72→58px 로 줄인 것과,
#   그 크기에서 다시 잰 caph 로 base_y 가 컷마다 달라진 것. 이제 크기는 SUB_SIZE 하나,
#   세로 위치는 SUB_CAP_TOP + 고정 caph 하나다. 920px 를 넘는 구문은 줄이는 대신 쪼갠다.
SUB_SIZE = 66.0                       # 전 컷 고정 폰트 크기 (px, 1080 그리드)
SUB_MAX_W = 920.0                     # 한 구문 최대 폭 — 넘으면 2~3 단어로 자동 분할
SUB_ANIM_SCALE = False                # 구문 팝·현재 단어 확대(크기 변화)를 끈다 (고정 크기)
TTS_RATE_PCT = 0                      # 자연 정속 — 강제 감속(−13 %) 제거 (2026-11-24 5차)
SFX_ON = False                        # 신스 SFX 도배 제거 — 절제된 BGM 만 (2026-11-24 5차)
# 2026-11-24 (6차) 지시 ⑥: 컷 전환 직후 0.8초 가까이 자막·유닛이 비던 공백을 없앤다.
#   컷 시작 무음은 0.20초를 넘기지 않고(남는 시간은 컷 끝 여운으로), 유닛은 컷 시작 0.4초 안에 선다.
GAP_LEAD_CAP = 0.20                   # 이어지는 컷의 시작 무음 상한 (초)
# 2026-11-24 (6차) 지시 ①: 유닛 발밑 그림자를 만들지 않는다 — 합성 단계에서 잘라낸다.
UNIT_SHADOW = False                   # False = 접지 그림자 0px (모듈 기본값)
SAFE_Y = 1580.0                       # 이 아래는 100 % 비운다 (쇼츠 UI)
HEADER_Y = 150.0                      # 1줄 헤더 대문자 잉크 상단 (y 150~190 창)
HUD_TOP = 300.0                       # 1줄 헤더 아래 — 지도 라벨이 들어오면 페이드
HUD_SUB = 1228.0                      # 자막 밴드 위 — 핀 배너는 여기서 사라진다
LEAD_S = 0.35
VOICE = "en-US-BrianNeural"
GAP_LEAD_MIN = 0.30                    # 컷 시작 후 첫 발화까지 (초)
GAP_LEAD_MAX = 0.90
# 유닛 등장·도착 진행률 (컷 길이 대비). 2026-11-24 (6차): 0.16 → 0.06 — 전환 직후 바로 선다.
UNIT_M0, UNIT_M1 = 0.00, 0.60
GAP_INTRA_MAX = 0.26                   # 문장 안 쉼 상한
GAP_SENT_MAX = 0.34                    # 문장 사이 호흡 상한 — 0.25~0.35 초 규격

ROLE_ACCENT = {
    "origin": (152, 194, 232),        # 출발 — 강철빛
    "target": (226, 64, 58),          # P0③ 위험/목표 — 빨강 #E53935 계열
    "arrival": (255, 213, 79),        # P0③ 도착 — 노랑/금빛 #FFD54F
    "marker": (226, 214, 190),        # 표식 — 크림
}
ROLE_WORD = {"origin": "ORIGIN", "target": "TARGET", "arrival": "ARRIVAL", "marker": "MARKER"}
# 2026-11-24 P0④ 수정: 판 여유가 반대로 잡혀(0.86 → 판이 프레임보다 **좁았다**) 모든
# 카메라 크롭이 판 밖으로 나가 clamp 되었고, 지도는 사실상 고정 화면이었다(실측: 크롭 박스
# x −422~2528 vs 판 폭 2106). 판을 프레임보다 36 % 넓게 굽고 픽셀 밀도를 유지한다.
PLATE_SCALE = 1.36                    # 판 스팬 = 프레임 창 × 1.36 (훅 줌 1.20 + 팬 6 % 여유)
PLATE_MULT = 1.95                     # 판 픽셀 = 캔버스 × 1.95 (밀도 1.43 px/캔버스px)
PLATE_KEEP = 3                        # 동시에 들고 있는 판 수 (메모리 — 1.5 GB 컨테이너)
UNIT_H = 196.0                        # 지도 위 유닛 기본 높이 (1080 그리드 px, h=1.0 기준)
                                      #   2026-11-24: 138 → 182 (사용자 "유닛이 잘 보여야")
UNIT_MIN_LUMA_GAP = 0.06              # 유닛과 배경 휘도 차 최소치 (QC 참고)


# ============================================  P0 (ggt_deep_channel_bible.md §5) — 모듈 내재화
# 2026-11-24 사용자 지시: 바이블 P0 중 4가지를 `render_hybrid.py` 에 **영구 내재화**한다.
#   ① 약한 블룸 1패스 + 소프트 비네트  ② 바다/육지 색 대비  ③ 3색 의미 분리  ④ 0~3초 다단 줌 훅
# 모든 값은 상수 하나로 잠겨 있어, 어떤 편이든 JSON 만 바꿔 같은 마감이 자동으로 나온다.
ROLE = dict(
    red=(229, 57, 53),        # #E53935 — 함락 X · 위험 · 취소선/정정
    gold=(255, 213, 79),      # #FFD54F — 카라오케 현재 단어 · 진군 경로 · 순위/핵심
    cyan=(53, 208, 232),      # #35D0E8 — 데이터 수치 · 카운터/오프닝 숫자
)
ROLE_HEX = {k: "#%02X%02X%02X" % v for k, v in ROLE.items()}
ROLE_TOL = 30                 # QC: 역할색 판정 허용 오차 (채널별, 0~255)

SEA_TARGET = (0, 57, 77)      # #00394D — 짙은 청록 바다
SEA_K = 0.72                  # 바다 픽셀을 목표색으로 끌어내리는 비율 (28 % 는 지형 결 유지)
LAND_DESAT = 0.18             # 육지 채도 감쇠 — 지형·유닛·국경이 한눈에 분리되게

BLOOM_STRENGTH = 0.30         # screen 합성 세기 (네온 번짐 없는 창)
B_BLUR1, B_BLUR2 = 5, 7       # 1/3 해상도 블러 반경 (하이라이트 추출 / 번짐)
B_THRESH, B_KNEE = 0.055, 0.14
BAND_BLOOM_OFF = (1204.0, 1326.0)   # 자막 밴드는 블룸 제외 — 카라오케 글자 선명도 유지
VIG = 0.10                    # 가장자리 소프트 비네트 (추가 감쇠 · 판 자체 비네트와 합산)
# 2026-11-24 (깔끔판): 0~3초 훅 폭을 더 과감하게 — 광역 0.826 → 대상 1.026 = 24.2 % 변화
HOOK_STAGES = ((0.00, 1.195), (0.60, 0.975), (1.40, 1.115), (2.40, 1.02), (3.00, 1.00))
HOOK_STAGES_LEGACY = ((0.00, 1.20), (0.55, 1.00), (1.35, 1.14), (2.40, 1.02), (3.00, 1.00))
HOOK_PAN_Y = ((0.00, -0.055), (0.80, 0.030), (2.40, 0.000))   # 1·2단 사이 북상 (창 높이 비)
HOOK_CUTS = (1,)              # 다단 줌 훅을 거는 컷 (오프닝 컷)


# ============================================  GGT 1:1 모드 (2026-11-24 · 7차)
# 사용자 지시(2026-11-24 16:32): `flipcut_ggt_clean_10s.mp4` 는 실제 GeoGlobeTales 와
# "다른 점이 많다". 실제 히트작 55컷(`ggt_top_hits_sheet.png`) + `ggt_deep_analysis/frames`
# (476×846 실프레임 59장) 실측으로 6가지를 **모듈 스위치 하나(`--ggt-1to1`)** 로 내재화한다.
#   ① 선명한 위성 판 색감 (칙칙한 회갈색·과그레인 제거, #00394D~#0A4F6B 청록 바다)
#   ② 상단 고정 헤더 제거 (0~3초 훅 텍스트만)
#   ③ 40px 문장형 자막 (하단 y 1452~1520 고정 · 동시 2구문 0)
#   ④ 굵은 그래픽 중심 (두꺼운 노란 점선 루트 · 측정 눈금 · 큰 흰 글로우 지명 · 큰 X)
#   ⑤ 0~3초 다단 줌 훅 (0.2s 초근접 → 1.0s 줌아웃+루트 → 2.0s 착지 강조 → 2.8s 전체 판)
#   ⑥ 병사 스프라이트는 옵션(`--ggt-units`)으로 분리 — 1:1 기본은 끔
# 실측 근거(476px 프레임 → 1080 환산): 바다 (10,64,79)~(27,85,99) · 육지 luma 101~118 ·
#   지명 52~60px 흰 산세리프 · 자막 36~42px 흰 산세리프 · 노란 점선 8~9px · 붉은 X 66~70px.
GGT_ON = False                 # `--ggt-1to1` 로 켠다 (기본 렌더는 영향 0 — 픽셀 동일)
GGT_SEA = (8, 81, 97)           # #085161 — 실제 GGT 바다 실측 중앙값 쪽으로 맞춘 값
GGT_SEA_INK = 0.90             # 바다를 목표색으로 끌어내리는 비율 (남는 10 % = 수심 결)
GGT_SEA_AMP = 1.15             # 바티메트리(수심 능선) 결 보존 배율
GGT_LAND_SAT = 1.12            # 육지 채도 — 실제 위성 색을 살린다(회갈색 금지)
GGT_LAND_LIFT = 0.90           # 감마 리프트 (어두운 위성판을 살짝 들어올린다)
GGT_CLARITY = 0.32             # 국소 대비(언샤프) — 산맥·와디 결을 세운다
GGT_LAND_TINT = (0.012, 0.008, 0.0)
GGT_GRAIN = 0.16               # PARCHMENT_GRAIN 대비 (그레인 MAD ~0.35 % — 칙칙함 제거)
GGT_BLOOM = 0.18               # 약한 블룸 (지도가 주인공 — 번짐 최소)
GGT_VIG = 0.035                # 가장자리 비네트 최소
GGT_SUB_SIZE = 40.0            # 38~42px 창 — 실제 GGT 자막 환산값
GGT_SUB_CAP_TOP = 1452.0       # 대문자 잉크 상단 (요청 하단 밴드 1450~1520)
GGT_SUB_MAX_W = 940.0
GGT_SUB_WORDS = 7              # 문장형 구문 (3단어 카라오케 금지)
GGT_SUB_FONT = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-SemiBold.ttf"
GGT_PIN_FONT = "/workspace/flipcut-archive/ggt_template/assets/fonts/Montserrat-Bold.ttf"
GGT_PIN_SIZE = 56.0            # 큰 흰 글로우 지명 (기존 27px)
GGT_ROUTE_W = 7.0              # 노란 점선 두께 (기존 2.8)
GGT_ROUTE_DASH = (34.0, 22.0)  # 점선 on/off (기존 15/11)
GGT_ROUTE_LABEL = 52.0         # 측정 수치 (기존 34px)
# 2026-11-24 (8차) 시트 지적 ①: `860 KM` 흰 글씨가 주황 영토 위에서 옅다.
#   크림 잉크만으로는 밝은 모래·주황 채색과 휘도가 붙는다 → **검은 스트로크를 더 두껍게** 하고
#   글자 둘레에 **어두운 후광(halo)** 을 깔아 어떤 영토 색 위에서도 잉크/배경 대비를 만든다.
GGT_ROUTE_STROKE = 3.0         # 숫자 검은 스트로크 (기존 4.2) — 후광과 짝을 이뤄 또렷하게
GGT_ROUTE_SUB_STROKE = 2.6     # 지명 줄 스트로크
GGT_ROUTE_HALO = ((3.2, 0.75), (1.3, 0.60))   # (블러 px, 알파) — 글자에 붙은 좁은 이중 후광
GGT_ROUTE_INK = (255, 255, 255)  # GGT 숫자·지명 — 크림보다 밝게(밝은 모래 위 판독)
GGT_ROUTE_PAD = 10.0           # 후광이 차지하는 사방 여백 (겹침·QC rect 에 포함)
# 2026-11-24 (8차) 시트 지적 ②: `40 CITIES FALL` 이 유다 영토 경계선에 맞닿았다.
#   카운터 자리를 경계선에서 최소 이 여백(px)만큼 떨어진 곳으로 자동 오프셋한다.
GGT_COUNTER_MARGIN = 18.0      # 카운터 rect ↔ 영토 경계선 최소 거리 (1080 그리드 px)
GGT_UNITS = False              # 병사 스프라이트 — 1:1 모드 기본 비활성
GGT_HOOK_UNTIL = 3.05          # 큰 훅 텍스트가 살아 있는 구간 (초)
# ⑤ 0~3초 다단 줌 훅 — **0.2s → 1.0s → 2.1s → 2.7s** 네 전환 (2026-11-24 8차 조율).
#    값이 작을수록 화면이 가깝다(창 배율). 단 사이는 `_kf_log`(로그 스케일 Catmull-Rom)로
#    이어 붙여 **키프레임에서 속도가 0 이 되지 않는다** — 부드럽게 흐르며 착지에서 살짝
#    오버슈트(1.008)했다가 3.2s 에 1.000 으로 정착한다(GGT 의 탄력 있는 스냅).
GGT_HOOK_STAGES = ((0.00, 0.618), (0.20, 0.640), (1.00, 0.880),
                   (2.10, 0.985), (2.70, 1.008), (3.20, 1.000))
GGT_HOOK_PAN_X = ((0.00, 0.300), (1.00, 0.015), (2.60, 0.000))   # 초근접은 출발 도시(니네베) 쪽
GGT_HOOK_PAN_Y = ((0.00, 0.138), (1.00, 0.010), (2.60, 0.000))
GGT_TERRITORY_STYLE = {
    # role      채색(RGB)        알파   경계선            발광             tint 가중(명암 보존)
    "empire": dict(fill=(236, 104, 40), alpha=0.52, line=(255, 176, 108),
                   glow=(255, 128, 60), wt=0.56),
    "judah": dict(fill=(18, 188, 234), alpha=0.62, line=(176, 248, 255),
                  glow=(70, 214, 246), wt=0.78),
    "israel": dict(fill=(255, 188, 66), alpha=0.50, line=(255, 232, 154),
                   glow=(255, 198, 88), wt=0.64),
    "rival": dict(fill=(186, 176, 158), alpha=0.30, line=(228, 220, 204),
                  glow=(212, 202, 182), wt=0.42),
}


def log(*a):
    print(*a, flush=True)


def clamp(v, a=0.0, b=1.0):
    return a if v < a else (b if v > b else float(v))


def smooth(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = clamp(u)
    return 1 - (1 - u) ** 3


# =====================================================================  1. 검증
def load_and_validate(path: Path) -> dict:
    doc = json.loads(path.read_text(encoding="utf-8"))
    eid = doc["episode_id"]
    playlist = doc["playlist"]
    order = doc.get("order", 1)
    VAL.errors.clear()
    VAL.warnings.clear()
    VAL.check_episode(path, eid, playlist, order)
    if VAL.errors:
        for e in VAL.errors:
            log("  ✗", e)
        raise SystemExit(f"validate_hybrid FAIL — {len(VAL.errors)} error(s); 렌더 중단")
    for w in VAL.warnings:
        log("  ! ", w)
    log(f"[1/5 validate] PASS  {path.name}  cuts={len(doc['cuts'])}  "
        f"total={sum(c['seconds'] for c in doc['cuts']):.1f}s")
    return doc


def apply_map_only(doc: dict) -> dict:
    """`--map-only`: 컷인(vignette) 을 같은 사건의 지도 클로즈업(`map_alt`)으로 갈아 끼운다.

    하이브리드 JSON 규격(지도 5 + 컷인 2)은 그대로 검증을 통과하고, **렌더 단계에서만**
    컷인을 지도로 바꾼다 — 방·성벽 사진 배경은 0장도 쓰지 않는다(2026-11-24 사용자 지시
    "어차피 컷인 안 쓸 것 같은데 / 갈아타야해").
    """
    n = 0
    skipped = []
    for c in doc["cuts"]:
        alt = c.get("map_alt")
        if c.get("scene") != "vignette":
            continue
        if not alt:
            # 모듈 계약: 어떤 시나리오든 `map_alt` 만 있으면 지도형으로 간다. 없는 컷은
            #   렌더를 죽이는 대신 컷인을 그대로 두고 경고 → QC '100% 순수 지도' 게이트가
            #   실패로 드러난다(데이터 보강 지점을 숨기지 않는다).
            skipped.append(c["n"])
            continue
        c["map_only_from"] = "vignette"
        c["scene"] = "map"
        c["camera_mode"] = alt["camera_mode"]
        c["pins"] = alt.get("pins", [])
        c["units"] = alt.get("units", [])
        c["fx"] = alt.get("fx", [])
        c["beats"] = alt.get("beats", [])
        n += 1
    doc["render_mode"] = "map_only" if not skipped else "map_only_partial"
    doc["map_only_skipped"] = skipped
    log(f"[map-only] 컷인 {n}곳 → 지도 클로즈업 (컷인 배경 0개, 100 % 지도)"
        + (f" · map_alt 없는 컷 {skipped} 는 컷인 유지" if skipped else ""))
    return doc


# =====================================================================  2. TTS
SENT_RE = re.compile(r"(?<=[.!?])\s+")


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENT_RE.split(text.strip()) if s.strip()]


def norm_word(w: str) -> str:
    return re.sub(r"[^0-9a-z가-힣']", "", w.lower())


def _cache_key(text: str, rate: str) -> str:
    return hashlib.md5(f"{VOICE}|{rate}|{text}".encode()).hexdigest()[:14]


async def _synth(text: str, rate: str) -> tuple[bytes, list]:
    import edge_tts
    c = edge_tts.Communicate(text, VOICE, rate=rate, boundary="WordBoundary")
    audio = bytearray()
    words = []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            words.append(dict(text=ch["text"], t=ch["offset"] / 1e7,
                              d=ch["duration"] / 1e7))
    return bytes(audio), words


def audible_span(wav: Path) -> tuple[float, float, float]:
    import soundfile as sf
    x, sr = sf.read(wav)
    if x.ndim > 1:
        x = x.mean(1)
    act = np.abs(x) > 0.002
    dur = len(x) / sr
    if not act.any():
        return 0.0, 0.0, dur
    return float(np.argmax(act)) / sr, float(len(x) - np.argmax(act[::-1])) / sr, dur


def synth_line(text: str, rate: str, ttsdir: Path) -> dict:
    """한 문장을 합성(캐시)하고 실제 발화 구간·단어 시각을 잰다."""
    ttsdir.mkdir(parents=True, exist_ok=True)
    key = _cache_key(text, rate)
    mp3 = ttsdir / f"{key}.mp3"
    wav = ttsdir / f"{key}.wav"
    js = ttsdir / f"{key}.json"
    if js.exists() and wav.exists():
        rec = json.loads(js.read_text())
    else:
        audio, words = asyncio.run(_synth(text, rate))
        mp3.write_bytes(audio)
        rec = dict(text=text, rate=rate, words=words)
        js.write_text(json.dumps(rec, ensure_ascii=False))
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(mp3),
                        "-ac", "1", "-ar", "48000", str(wav)], check=True)
    a0, a1, dur = audible_span(wav)
    # WordBoundary 클럭은 디코드보다 살짝 앞선다 — 첫 단어 경계와 실제 발화 시작의
    # 차이를 그 문장의 보정값으로 쓴다(문장마다 다르므로 실측).
    words = rec["words"]
    corr = (a0 - words[0]["t"]) if words else 0.0
    # 원문 토큰을 되붙여 쉼표·대시 위치를 안다 (edge-tts 는 구두점을 떼고 준다)
    toks = text.split()
    ti = 0
    for w in words:
        wn = norm_word(w["text"])
        while ti < len(toks) and norm_word(toks[ti]) != wn:
            ti += 1
        if ti < len(toks):
            w["src"] = toks[ti]
            ti += 1
        else:
            w["src"] = w["text"]
    rec.update(wav=str(wav), mp3=str(mp3), aud0=a0, aud1=a1, dur=dur,
               corr=round(corr, 4))
    return rec


PAUSE_WORDS = {"and", "but", "before", "when", "like", "so", "then", "that", "for",
               "by", "with", "from"}
PAUSE_PUNCT = ",;:—–"


def pause_points(words: list, max_n: int = 2) -> list:
    """한 문장 안에서 숨을 쉬어도 자연스러운 단어 경계 — 쉼표/콜론/대시 뒤, 접속사 앞.

    마땅한 자리가 없으면 문장 중간(단어 수 절반)에 한 번 둔다 — 다큐 낭독의 호흡은
    문장 안에서도 쉬므로, 무음이 몰려 lead 가 길어지는 것보다 낫다."""
    cands = []
    for i in range(1, len(words)):
        prev = words[i - 1].get("src") or words[i - 1]["text"]
        cur = norm_word(words[i].get("src") or words[i]["text"])
        score = 0
        if prev and prev[-1] in PAUSE_PUNCT:
            score = 2
        elif cur in PAUSE_WORDS:
            score = 1
        if score:
            cands.append((score, i))
    cands.sort(key=lambda x: (-x[0], x[1]))
    pick = sorted(i for _, i in cands[:max_n])
    if not pick and len(words) >= 6:
        # 마땅한 자리가 없으면 TTS 가 실제로 가장 길게 쉬는 단어 경계를 쓴다
        best, bi = -1.0, len(words) // 2
        for i in range(2, len(words) - 1):
            gap = words[i]["t"] - (words[i - 1]["t"] + words[i - 1]["d"])
            if gap > best:
                best, bi = gap, i
        pick = [bi]
    return pick


def plan_cut_voice(cut: dict, ttsdir: Path, force_rate: int | None = None) -> dict:
    """컷 하나의 낭독을 `lead + speech(+쉼) + tail = seconds` 에 정확히 앉힌다.

    문장을 통째로 합성해 prosody 를 보존하고, 단어 경계(쉼표·접속사)에서 **실제 무음을
    삽입**해 다큐 호흡을 만든다. rate 는 0 % 를 먼저 시도하고, 쉼으로 채울 수 없을
    때만 ±14 % 안에서 움직인다.
    """
    sec, tail = float(cut["seconds"]), float(cut["tail_s"])
    target = sec - tail                                # 컷 시작 → 마지막 발화 끝
    sents = sentences(cut["narration_1line"])

    def synth_all(rate):
        return [synth_line(s, rate, ttsdir) for s in sents]

    def speech_of(recs):
        return sum(b["aud1"] - b["aud0"] for b in recs)

    recs0 = synth_all("+0%")
    pts = [pause_points(b["words"]) for b in recs0]
    n = sum(len(p) for p in pts)
    speech0 = speech_of(recs0)
    if force_rate is not None:
        # 편 전체가 같은 속도로 읽는다 — 컷마다 속도가 튀면 다큐 톤이 깨진다.
        recs_f = recs0 if force_rate == 0 else synth_all(f"{force_rate:+d}%")
        chosen = dict(rate=force_rate, recs=recs_f, speech=speech_of(recs_f), ok=True)
    # 필요한 rate 를 먼저 해석적으로 어림하고, 0 % 부터 가까운 순서로 시도한다
    r_need = ((target - 0.45 - 0.55 * n) / max(0.5, speech0) - 1) * 100
    r0 = int(max(-14, min(8, round(r_need))))
    cands = sorted({r0, 0, -2, 2, -4, 4, -6, 6, -8, 8, -10, -12, -14, -16, -18},
                   key=lambda r: (abs(r) * (1.0 if (r <= 0) == (r_need <= 0) else 1.8),
                                  abs(r - r_need)))
    chosen = chosen if force_rate is not None else None
    for r in ([] if force_rate is not None else cands):
        recs = recs0 if r == 0 else synth_all(f"{r:+d}%")
        speech = speech_of(recs)
        nb = max(0, len(sents) - 1)
        lo = speech + 0.09 * n + GAP_LEAD_MIN + 0.15 * nb
        hi = speech + GAP_INTRA_MAX * n + GAP_LEAD_MAX + GAP_SENT_MAX * nb
        ok = lo <= target <= hi
        cand = dict(rate=r, recs=recs, speech=speech, ok=ok)
        if ok:
            chosen = cand
            break
        if chosen is None:
            chosen = cand
    if chosen is None or not chosen["ok"]:
        # 어떤 후보도 창 안에 안 들어오면(문장이 짧고 컷이 길다) 필요한 속도를
        # 해석적으로 풀어 **한 번만** 합성한다 — +0% 로 두면 컷 앞뒤가 텅 빈다.
        need = target - (0.09 * n + GAP_LEAD_MAX + 0.15 * max(0, len(sents) - 1))
        r_opt = int(round(100.0 * (speech0 / max(0.30, need) - 1)))
        r_opt = int(max(-18, min(8, r_opt)))
        recs_t = recs0 if r_opt == 0 else synth_all(f"{r_opt:+d}%")
        chosen = dict(rate=r_opt, recs=recs_t, speech=speech_of(recs_t), ok=False)
    recs, rate_pct = chosen["recs"], chosen["rate"]
    pts = [pause_points(b["words"]) for b in recs]
    n = sum(len(p) for p in pts)
    speech = speech_of(recs)
    nb = max(0, len(recs) - 1)
    # 쉼 배분 (2026-11-24 v2) — 문장 사이 호흡을 0.25~0.34 초로 제한하고, 남는 시간은 lead 로.
    #   예전엔 문장 경계가 1.15 초까지 벌어져 '말이 끊긴' 느낌을 줬다.
    want_i, want_b = 0.16, 0.30
    lead = target - speech - (n * want_i + nb * want_b)
    if lead < GAP_LEAD_MIN:
        deficit = GAP_LEAD_MIN - lead
        gaps_sum = n * want_i + nb * want_b
        if gaps_sum > 1e-6:
            scale = max(0.0, (gaps_sum - deficit) / gaps_sum)
            want_i, want_b = want_i * scale, want_b * scale
            lead = target - speech - (n * want_i + nb * want_b)
    if lead > GAP_LEAD_MAX and (n or nb):
        grow = min(1.0, (lead - GAP_LEAD_MAX) / max(1e-6, n * want_i + nb * want_b))
        want_i = min(GAP_INTRA_MAX, want_i * (1 + grow * 0.65))
        want_b = min(GAP_SENT_MAX, want_b * (1 + grow * 0.40))
        lead = target - speech - (n * want_i + nb * want_b)
    igaps = [want_i] * n
    bgaps = [want_b] * nb
    gaps = igaps + bgaps
    # 시작 무음은 `GAP_LEAD_CAP` 을 넘기지 않는다 — 남는 시간은 컷 끝 여운(tail)으로 보낸다.
    # 2026-11-24 (6차) 지시 ⑥: 이어지는 컷이 0.8초 동안 빈 화면·무자막으로 시작하던 문제.
    #   예전엔 lead 를 0.9초까지 허용해 컷2 첫 발화가 7.32초(컷 시작 6.5초)에야 나왔다.
    #   이제 이어지는 컷은 0.20초 안에, 첫 컷·오프닝 컷은 0.0초부터 캡션이 뜬다.
    lead_c = 0.0 if (cut.get("opening") or int(cut.get("n", 0)) == 1) \
        else max(0.18, min(GAP_LEAD_CAP, lead))

    # ---- 무음 삽입 위치를 반영해 조각(segment)으로 자른다
    flat_pts = []
    for si, plist in enumerate(pts):
        for pi in plist:
            flat_pts.append((si, pi))
    gap_of = {key: igaps[i] for i, key in enumerate(flat_pts)}
    segments = []
    cursor = lead_c
    for si, b in enumerate(recs):
        cuts = [0] + pts[si] + [len(b["words"])]
        for a, z in zip(cuts, cuts[1:]):
            t0 = b["aud0"] if a == 0 else b["words"][a]["t"] + b["corr"]
            t1 = b["aud1"] if z == len(b["words"]) else b["words"][z]["t"] + b["corr"]
            t0 = max(b["aud0"], min(t0, b["aud1"]))
            t1 = max(t0 + 0.04, min(t1, b["aud1"]))
            words = [dict(text=w["text"], t=cursor + max(0.0, w["t"] + b["corr"] - t0),
                          d=w["d"]) for w in b["words"][a:z]]
            segments.append(dict(wav=b["wav"], s=t0, e=t1, at=cursor, words=words))
            cursor += (t1 - t0)
            if z != len(b["words"]):
                cursor += gap_of.get((si, z), 0.0)
        if si < len(recs) - 1:
            cursor += bgaps[si]
    speech_end = cursor
    lead = segments[0]["at"] if segments else LEAD_S
    words = [w for seg in segments for w in seg["words"]]
    return dict(rate=f"{rate_pct:+d}%", recs=recs, segments=segments, words=words,
                lead=lead, speech=speech, gaps=sum(gaps),
                speech_start=lead, speech_end=speech_end,
                tail=sec - speech_end, pts=flat_pts)


def episode_rate(doc: dict, ttsdir: Path) -> int:
    """편 전체 낭독 속도 한 값 — **강제 감속 없이 자연 정속**.

    2026-11-24 (5차) 지시: `en-US-BrianNeural` 을 −13 % 로 늘어지게 읽힌 것(기계적·답답함)을
    없앤다. 기준은 +0 % 이고, +0 % 로 컷 길이를 넘기는 컷이 있으면 **+2 % 까지만** 올린다.
    (예전엔 컷마다 필요한 속도를 평균해 clamp(…, −18, 0) 으로 **항상 느리게** 갔다.)
    """
    def fits(rate: int) -> list[dict]:
        out = []
        for cut in doc["cuts"]:
            v = plan_cut_voice(cut, ttsdir, force_rate=rate)
            limit_end = float(cut["seconds"]) - 0.12      # 마지막 0.12s 는 무음 여유
            out.append(dict(cut=cut["n"], rate=rate, speech=round(v["speech"], 2),
                            end=round(v["speech_end"], 2), limit=round(limit_end, 2),
                            lead=round(v["lead"], 2), tail=round(cut["seconds"] - v["speech_end"], 2),
                            over=round(v["speech_end"] - limit_end, 2)))
        return out

    for rate in (TTS_RATE_PCT, 2):
        rows = fits(rate)
        worst = max(r["over"] for r in rows)
        log(f"[2/5 tts] rate {rate:+d}% — 컷별 낭독 끝 여유 "
            + " ".join(f"c{r['cut']} {r['over']:+.2f}" for r in rows))
        if worst <= 0.0:
            log(f"[2/5 tts] 편 전체 속도 {rate:+d}% (자연 정속 · 강제 감속 없음) — 전 컷 컷 길이 안")
            return rate
    log(f"[2/5 tts] ! +2% 로도 컷 1곳이 {worst:+.2f}s 넘침 — +2% 로 간다(낭독 문장은 자르지 않는다)")
    return 2


def build_timeline(doc: dict, ttsdir: Path) -> dict:
    rate = episode_rate(doc, ttsdir)
    log(f"[2/5 tts] 편 전체 낭독 속도 {rate:+d}% (컷마다 같은 속도)")
    cuts = []
    t = 0.0
    for cut in doc["cuts"]:
        v = plan_cut_voice(cut, ttsdir, force_rate=rate)
        cuts.append(dict(n=cut["n"], scene=cut["scene"], t0=t, dur=cut["seconds"],
                         t1=t + cut["seconds"], lead=v["lead"], tail=v["tail"],
                         speech=v["speech"], gaps=v["gaps"], rate=v["rate"],
                         words=v["words"], recs=v["recs"], segments=v["segments"],
                         speech_start=t + v["speech_start"],
                         speech_end=t + v["speech_end"],
                         audible0=t + v["lead"],
                         audible1=t + v["speech_end"]))
        t += cut["seconds"]
    tl = dict(total=t, fps=FPS, nframes=int(round(t * FPS)), cuts=cuts)
    log(f"[2/5 tts] {len(cuts)} cuts · {len(sum([c['words'] for c in cuts], []))} words · "
        f"total {t:.2f}s · rates " + " ".join(c["rate"] for c in cuts))
    for c in cuts:
        log(f"   cut {c['n']} {c['scene']:8s} {c['t0']:6.2f}→{c['t1']:6.2f} "
            f"lead {c['lead']:.2f} speech {c['speech']:.2f} gap {c['gaps']:.2f} "
            f"tail {c['tail']:.2f} ({c['rate']})")
    return tl


# =====================================================================  3. 자막
class Subtitle:
    """본문 자막 v3 — GeoGlobeTales 식 **박스 없는 카라오케**.

    2026-11-24 사용자 지시(4차, 깔끔판): 자막 밴드를 1246(64.9 %)로 올려 영토·유닛 바로 아래에 붙인다.
    2026-11-24 사용자 지시(3차, `flipcut_hezekiah_v2_redesign_sheet.png` 보고):
      · 반투명 알약 배경(`_patch`) 제거 — 지도 위에 직접, 두꺼운 다크 스트로크 5px + 드롭 섀도우.
      · 자리 상향 y 1340~1400 (세로 70~73%) · **국문 부제 줄 제거** · 영문 한 블록 68~72px.
      · 요약 제목(`subtitle_1line`)이 아니라 **TTS 내레이션 문장 그대로**를 2~4 단어씩 끊어
        띄운다 → 자막이 곧 낭독이다(축약·번역 없음). 단어 시각은 edge-tts WordBoundary 실측.
      · 새 구문은 팝 바운스 `0.90 → 1.03 → 1.00` (100ms). 지금 발화 중인 단어만 금빛
        `#FFD54F` + 1.06배, 나머지 단어는 순백 → 구문 안에서 금빛이 단어를 따라 흐른다.
    """
    MAX_SIZE = SUB_SIZE               # (고정) — _fit_size 는 더 이상 줄이지 않는다
    MIN_SIZE = SUB_SIZE
    MAX_W = SUB_MAX_W                 # 한 구문 최대 폭 (1080 그리드) — 넘으면 쪼갠다
    CAP_TOP = SUB_CAP_TOP             # 대문자 잉크 상단 (GGT 모드는 1452 로 갈아끼운다)
    FONT = MONT                       # 글꼴 (GGT 모드는 Montserrat-Medium)
    UPPER = True                      # 대문자 캡션 블록 (최신 쇼츠 · GGT 스타일)
    MIN_WORDS, MAX_WORDS = 2, 4
    WHITE = (255, 255, 255)
    GOLD = (255, 213, 79)             # #FFD54F
    POP_FROM, POP_OVER = 0.90, 1.03
    POP_S = 0.10                      # 팝 바운스 길이 (초)
    CUR_K = 1.06                      # 발화 중 단어 확대
    anim_scale = SUB_ANIM_SCALE       # False = 모든 글자가 정확히 SUB_SIZE (크기 변화 0)
    STROKE = 5.0                      # 스트로크 px (1080 그리드 · 사용자 지시 5~6px 창)
    TRACK = 0.012
    CONJ = {"and", "but", "that", "when", "while", "so", "then", "by", "with",
            "from", "of", "in", "on", "to", "for", "as", "at", "its", "his", "her"}
    STOP_END = CONJ | {"the", "a", "an", "or", "their", "is", "are", "was", "were",
                       "this", "these", "those", "not"}   # 관사·전치사로 구문을 끊지 않는다

    def __init__(self, words: list, en: str = "", ko: str = "", emphasis=(), cap_top: float | None = None):
        self.en, self.ko = en, ko
        self.emph = {norm_word(e) for e in emphasis if norm_word(e)}
        self.tokens = []
        for w in words:
            txt = (w.get("src") or w.get("text") or "").strip().strip('"“”\'')
            if not norm_word(txt):
                continue
            # 최신 쇼츠 캡션처럼 대문자 블록 — 굵은 스트로크와 함께 읽기 리듬을 만든다
            self.tokens.append(dict(text=(txt.upper() if self.UPPER else txt),
                                    t=float(w["t"]), d=float(w.get("d", 0.24))))
        self.n = len(self.tokens)
        self.window = (0.0, 1.0)
        self.size = float(self.MAX_SIZE)   # 전 컷 동일 — 컷별 축소 없음
        self.bounds = self._bounds()
        self.bounds, self.split_n = self._enforce_width(self.bounds)
        self.caph = BE.measure("H", self.size, self.FONT, self.TRACK)[1]
        self.desc = BE.measure("Hgy", self.size, self.FONT, self.TRACK)[1] - self.caph
        self.top = float(cap_top if cap_top is not None else self.CAP_TOP)  # 대문자 잉크 상단
        self.bot = self.top + (SUB_BOT - SUB_CAP_TOP)                       # 밴드 하단 (모드별)
        self.base_y = self.top + self.caph        # 베이스라인
        self.gap = 0.55 * self.size          # 굵은 스트로크(5px×2)가 단어 사이를 먹지 않게
        self._layers = {}
        self.items = []
        self._lay_positions()
        self.chunks = self._build_chunks()
        self.max_words = max([c["i1"] - c["i0"] for c in self.chunks] or [0])
        self.n_chunks = len(self.chunks)
        self.width = max([c["width"] for c in self.chunks] or [0.0])
        self.pill = (W / 2 - self.width / 2 - 10.0, self.top - 4.0,
                     W / 2 + self.width / 2 + 10.0,
                     min(self.bot, self.base_y + self.desc + 6.0))
        self.rect = self.pill

    # ---------------------------------------------------------------- 구문
    def _gap_of(self, i: int) -> float:
        """i-1 → i 사이의 실제 무음 (초)."""
        a, b = self.tokens[i - 1], self.tokens[i]
        return max(0.0, b["t"] - (a["t"] + a["d"]))

    def _wsum(self, i: int, k: int, sz: float) -> float:
        return (sum(BE.measure(self.tokens[j]["text"], sz, self.FONT, self.TRACK)[0]
                    for j in range(i, i + k)) + 0.55 * sz * max(0, k - 1))

    def _score(self, i: int, k: int) -> float:
        """구문 (i, i+k) 의 점수 — 3단어 선호 + 문장부호·쉼 + 관사로 끊지 않기."""
        j = i + k
        prev, cur = self.tokens[j - 1]["text"], self.tokens[j]["text"] if j < self.n else ""
        sc = -abs(k - 3) * 0.40
        sc += min(3.2, self._gap_of(j) * 11.0) if j < self.n else 0.8
        if prev and prev[-1] in ",;:—–":
            sc += 3.2
        if i > 0 and norm_word(self.tokens[i]["text"]) in {"is", "are", "was", "were",
                                                           "and", "but", "of", "to", "by"}:
            sc -= 2.2                          # "IS BREACHED" 처럼 동사·접속사로 구문을 열지 않는다
        if norm_word(cur) in self.CONJ:
            sc += 1.1
        if norm_word(prev) in self.STOP_END and not (prev and prev[-1] in ",;:—–"):
            sc -= 5.0                          # "SAMARIA THE" 처럼 끊긴 구문
        if all(norm_word(t["text"]) in self.STOP_END for t in self.tokens[i:j]) and k < 3:
            sc -= 8.0                          # 기능어만 남은 구문 ("BY THE")
        if prev.replace(",", "").isdigit() and norm_word(cur) in {"bc", "ad", "b.c", "a.d"}:
            sc -= 6.0                          # "722 / BC" 처럼 숫자와 연대를 가르지 않는다
        return sc

    def _bounds(self):
        """낭독 문장을 2~4 단어 구문으로 — **전체 문장 DP** 로 끊는다.

        폭 예산(기준 72px 의 MAX_W)을 지키면서 구문 점수 합을 최소화하므로, 한 구문만
        예쁘고 뒤가 망가지는 그리디 끊김이 없다. 한 단어짜리 구문은 최후의 수단.
        """
        n, INF = self.n, 1e9
        best = [INF] * (n + 1)
        pick = [0] * (n + 1)
        best[0] = 0.0
        for j in range(1, n + 1):
            for k in range(1, self.MAX_WORDS + 1):
                i = j - k
                if i < 0:
                    break
                if self._wsum(i, k, self.MAX_SIZE) > self.MAX_W and not (k == 1):
                    continue
                c = -self._score(i, k) + (8.0 if k == 1 else 0.0)
                if best[i] + c < best[j]:
                    best[j] = best[i] + c
                    pick[j] = k
        out, j = [], n
        while j > 0:
            k = pick[j] or 1
            out.append((j - k, j))
            j -= k
        return list(reversed(out))

    def _fit_size(self) -> float:
        """더 이상 줄이지 않는다 — 전 컷 `SUB_SIZE` 고정 (2026-11-24 5차 지시 ①).

        예전에는 컷마다 가장 긴 구문이 940px 에 들어가도록 72→58px 사이에서 골랐고,
        그 크기로 다시 잰 caph 로 base_y 가 컷마다 8~10px 씩 어긋났다. 이제 폭은
        `_enforce_width` 가 구문을 2~3 단어로 쪼개 지키고, 크기·베이스라인은 고정이다.
        """
        return float(SUB_SIZE)

    def _enforce_width(self, bounds) -> tuple[list, int]:
        """920px 를 넘는 구문을 **폰트 축소 대신 2~3 단어로 분할**한다.

        반환: (새 구문 경계, 쪼갠 횟수). 한 단어가 920px 를 넘는 경우(긴 고유명)는
        더 쪼갤 수 없으므로 그대로 둔다 — 이때만 폭이 920 을 살짝 넘는다(자막 자체는 중앙
        정렬이라 프레임을 벗어나지 않는다).
        """
        def split(i0, i1):
            k = i1 - i0
            if k <= 1 or self._wsum(i0, k, self.size) <= self.MAX_W:
                return [(i0, i1)]
            mid = i0 + (k + 1) // 2 if k > 2 else i0 + k // 2
            return split(i0, mid) + split(mid, i1)

        out, cuts_n = [], 0
        for i0, i1 in bounds:
            parts = split(i0, i1)
            cuts_n += len(parts) - 1
            out.extend(parts)
        return out, cuts_n

    def _lay_positions(self):
        """단어 폭·구문 안 가운데 정렬 좌표 — 온셋은 TTS 단어 시각 그대로."""
        self.items = []
        for i0, i1 in self.bounds:
            toks = self.tokens[i0:i1]
            widths = [BE.measure(t["text"], self.size, self.FONT, self.TRACK)[0] for t in toks]
            wid = sum(widths) + self.gap * max(0, len(toks) - 1)
            x = W / 2 - wid / 2
            for t, wd in zip(toks, widths):
                self.items.append(dict(text=t["text"], x0=x, x1=x + wd, w=wd,
                                       onset=t["t"], dur=t["d"]))
                x += wd + self.gap

    def _build_chunks(self):
        chunks = []
        t_end = max(self.window[1], (self.items[-1]["onset"] + self.items[-1]["dur"])
                    if self.items else 1.0) + 0.22
        for ci, (i0, i1) in enumerate(self.bounds):
            toks = self.items[i0:i1]
            wid = sum(it["w"] for it in toks) + self.gap * max(0, len(toks) - 1)
            t0 = toks[0]["onset"] - 0.02
            t1 = (self.items[i1]["onset"] - 0.02) if i1 < len(self.items) else t_end
            chunks.append(dict(i0=i0, i1=i1, t0=t0, t1=max(t0 + 0.24, t1), width=wid))
        return chunks

    def rechunk(self):
        self.chunks = self._build_chunks()
        self.max_words = max([c["i1"] - c["i0"] for c in self.chunks] or [0])
        self.n_chunks = len(self.chunks)
        self.width = max([c["width"] for c in self.chunks] or [0.0])
        self.pill = (W / 2 - self.width / 2 - 10.0, self.top - 4.0,
                     W / 2 + self.width / 2 + 10.0,
                     min(self.bot, self.base_y + self.desc + 6.0))
        self.rect = self.pill
        self._layers = {}

    def align(self, words: list):
        """v3 는 자막 단어 = 낭독 단어 (1:1) — 정렬 보정이 필요 없다."""
        return self

    # ---------------------------------------------------------------- 상태
    def chunk_at(self, t: float) -> int:
        cur = 0
        for i, c in enumerate(self.chunks):
            if t >= c["t0"] - 0.005:
                cur = i
        return cur

    def state(self, i: int, t: float) -> int:
        """0 = 아직, 1 = 지나감, 2 = 지금 발화 중 (금빛)."""
        ons = self.items[i]["onset"]
        nxt = self.items[i + 1]["onset"] if i + 1 < len(self.items) else ons + 0.55
        if t < ons - 0.02:
            return 0
        return 2 if t < max(nxt, ons + 0.10) - 0.02 else 1

    def pop_scale(self, u: float) -> float:
        """새 구문 팝 바운스 0.90 → 1.03 → 1.00 (100ms)."""
        if u <= 0:
            return self.POP_FROM
        if u >= self.POP_S:
            return 1.0
        if u < 0.45 * self.POP_S:
            return self.POP_FROM + (self.POP_OVER - self.POP_FROM) * ease_out(u / (0.45 * self.POP_S))
        return self.POP_OVER + (1.0 - self.POP_OVER) * smooth(
            (u - 0.45 * self.POP_S) / (0.55 * self.POP_S))

    # ---------------------------------------------------------------- 그리기
    def _layer(self, text: str, gold: bool, k: float):
        sz = max(8.0, self.size * k)
        key = (text, gold, round(sz, 1))
        if key in self._layers:
            return self._layers[key]
        col = (self.GOLD if gold else self.WHITE) + (255,)
        f = ImageFont.truetype(self.FONT, max(6, int(round(sz * S))))
        lay = BE.A.text_layer(text, f, self.TRACK * sz * S, col,
                              stroke=max(2, int(round(self.STROKE * S))),
                              stroke_fill=(7, 9, 13, 242),
                              shadow=((0, int(round(4.2 * S))), int(round(9.0 * S)),
                                      (0, 0, 0), 205))
        lay["asc_px"] = f.getmetrics()[0]
        lay["bb1"] = f.getbbox(text)[1]
        lay["tw_px"] = BE.measure(text, sz, self.FONT, self.TRACK)[0] * S
        self._layers[key] = lay
        return lay

    def chunks_drawn(self, t: float) -> list:
        """그 시각에 **실제로 그려지는 구문** 목록 — 그리기와 QC 가 같이 쓰는 단일 판단.

        2026-11-24 (6차) 지시 ③: 이전 구문을 0.06초 크로스페이드로 같이 그리던 탓에
        구문 경계 3~5프레임에서 두 줄이 겹쳐 뭉개졌다. 이제 **현재 구문 1개만** 그린다.
        빈 리스트 = 아직 첫 낭독 전(자막 없음).
        """
        if not self.items or t < self.items[0]["onset"] - 0.005:
            return []
        return [self.chunk_at(t)]

    def draw(self, img, t: float, alpha: float):
        if alpha <= 0.01 or not self.items:
            return (0.0, 0.0, 0.0, 0.0)
        # 첫 단어 등장은 낭독 시작과 같은 프레임 — QC '낭독 1프레임 전 = 자막 0' 게이트 유지
        drawn = self.chunks_drawn(t)
        if not drawn:
            return (0.0, 0.0, 0.0, 0.0)
        for k in drawn:                        # 하드 스왑 — 동시에 두 구문을 그리지 않는다
            ch = self.chunks[k]
            a = alpha
            pop = self.pop_scale(t - ch["t0"]) if (k == drawn[0] and self.anim_scale) else 1.0
            for i in range(ch["i0"], ch["i1"]):
                it = self.items[i]
                cur = self.state(i, t) == 2
                kk = (self.CUR_K if cur else 1.0) if self.anim_scale else 1.0
                lay = self._layer(it["text"], cur, pop * kk)
                cx = (it["x0"] + it["x1"]) / 2
                BE.A.paste_layer(img, lay, cx * S - lay["ox"] - lay["tw_px"] / 2,
                                 self.base_y * S - lay["asc_px"] - lay["oy"], a)
        return tuple(round(v, 1) for v in self.rect)

    def word_rects(self, t: float):
        out = []
        ci = self.chunk_at(t)
        ch = self.chunks[ci] if self.chunks else None
        if not ch:
            return out
        for i in range(ch["i0"], ch["i1"]):
            it = self.items[i]
            if self.state(i, t) == 2:
                out.append((it["text"], (it["x0"], self.top, it["x1"], self.base_y)))
        return out


# =====================================================================  3b. GGT 1:1 모드
# 2026-11-24 (7차) — 실제 GeoGlobeTales 마감을 모듈로 옮긴 부분. `--ggt-1to1` 일 때만 돈다.
def _series_cr(stages, t):
    """키프레임 열을 **3차 Hermite(Catmull-Rom)** 로 잇는다 — 구간 경계에서 속도가 끊기지 않는다.

    2026-11-24 (8차) 시트 지적 ③: 기존 `_kf` 는 단마다 smoothstep 이라 키프레임마다 속도가 0 이
    되었다(0.2s·1.0s·2.1s·2.7s 마다 '뚝' 멈췄다). 여기서는 접선을 이웃 키프레임 기울기로 잡아
    감속·가속이 한 곡선으로 흐르고, 마지막 단(오버슈트 → 정착)도 자연스럽게 이어진다.
    """
    ts = [float(s[0]) for s in stages]
    vs = [float(s[1]) for s in stages]
    if t <= ts[0]:
        return vs[0]
    if t >= ts[-1]:
        return vs[-1]
    n = len(ts)
    for i in range(n - 1):
        if ts[i] <= t <= ts[i + 1]:
            h = max(1e-6, ts[i + 1] - ts[i])
            u = (t - ts[i]) / h
            m0 = (vs[i + 1] - vs[i - 1]) / max(1e-6, ts[i + 1] - ts[i - 1]) if i > 0 \
                else (vs[1] - vs[0]) / max(1e-6, ts[1] - ts[0])
            m1 = (vs[i + 2] - vs[i]) / max(1e-6, ts[i + 2] - ts[i]) if i + 2 < n \
                else (vs[-1] - vs[-2]) / max(1e-6, ts[-1] - ts[-2])
            m0 *= h
            m1 *= h
            u2, u3 = u * u, u * u * u
            return ((2 * u3 - 3 * u2 + 1) * vs[i] + (u3 - 2 * u2 + u) * m0
                    + (-2 * u3 + 3 * u2) * vs[i + 1] + (u3 - u2) * m1)
    return vs[-1]


def _kf_log(stages, t):
    """줌 배율용 — 배율은 **곱셈**이므로 log 공간에서 이어야 속도감이 균일하다."""
    return math.exp(_series_cr([(a, math.log(b)) for a, b in stages], t))


def _kf2(pairs, t):
    """(시간, x, y) 키프레임 보간 — 훅 팬(동·북) 두 축을 한 번에.

    2026-11-24 (8차): 축마다 Catmull-Rom 으로 이어 팬이 키프레임에서 멈추지 않는다.
    """
    xs = _series_cr([(p[0], p[1]) for p in pairs], t)
    ys = _series_cr([(p[0], p[2]) for p in pairs], t)
    return xs, ys


GGT_HOOK_PAN = tuple((a, b, c) for (a, b), (_, c) in
                     zip(GGT_HOOK_PAN_X, GGT_HOOK_PAN_Y))


def ggt_plate_grade(raw: Image.Image, lm: Image.Image) -> Image.Image:
    """① 선명한 위성 판 색감 — 실제 위성 색을 **살리고** 바다만 청록으로 눕힌다.

    기존 `bible3b_video.grade_wh` 는 위성 RGB 를 버리고 L 하나로 회갈색 밴드를 다시 칠했다
    (land = L*0.85+0.14 …). 그것이 "칙칙한 회갈색"의 원인이었다. 여기서는:
      · 육지 = 원본 위성 색 × 채도 `GGT_LAND_SAT` + 국소 대비 + 감마 리프트 (수심·산맥 결 유지)
      · 바다 = 실제 GGT 실측 청록 `GGT_SEA`(#08465E) 로 눕히되, 원본의 바티메트리 편차를
        15 % 남겨 수심 능선이 살아 있게 한다.
    1.5 GB 컨테이너 보호를 위해 **384행 스트립**으로 처리한다(판 3159×5616).
    """
    rgb = raw.convert("RGB")
    w, h = rgb.size
    src = np.asarray(rgb, np.uint8)
    lm8 = np.asarray(lm.convert("L"), np.uint8)
    out = np.empty((h, w, 3), np.uint8)
    sm = np.asarray(rgb.resize((max(8, w // 8), max(8, h // 8)), Image.BILINEAR),
                    np.float32) / 255.0
    sl = np.asarray(lm.resize(sm.shape[1::-1], Image.BILINEAR), np.float32) / 255.0
    water = sl < 0.40
    smean = sm[water].mean(0) if water.any() else np.array([0.06, 0.12, 0.18], np.float32)
    sea = np.array(GGT_SEA, np.float32) / 255.0
    tint = np.array(GGT_LAND_TINT, np.float32)
    for y0 in range(0, h, 384):
        y1 = min(h, y0 + 384)
        b = src[y0:y1].astype(np.float32) / 255.0
        L0 = b[..., 0] * 0.299 + b[..., 1] * 0.587 + b[..., 2] * 0.114
        L = np.power(np.clip(L0, 0, 1), GGT_LAND_LIFT)
        blur = np.asarray(Image.fromarray((L * 255).clip(0, 255).astype(np.uint8))
                          .filter(ImageFilter.GaussianBlur(9 * S))).astype(np.float32) / 255
        L = np.clip(L + GGT_CLARITY * (L - blur), 0, 1)
        col = L[..., None] + (b - L0[..., None]) * GGT_LAND_SAT
        m = (lm8[y0:y1].astype(np.float32) / 255.0)[..., None]
        m = m * m * (3 - 2 * m)                       # 해안선 부드러운 전이
        land = np.clip(col * 1.04 + tint, 0, 1)
        tgt = sea + (col - smean) * GGT_SEA_AMP          # 목표 청록 + 바티메트리 편차
        sea_c = sea * (1.0 - GGT_SEA_INK) + tgt * GGT_SEA_INK
        sea_c = np.clip(sea_c * (0.86 + 0.28 * L[..., None]), 0, 1)
        out[y0:y1] = np.clip((land * m + sea_c * (1 - m)) * 255.0, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGB")


class GGTSubtitle(Subtitle):
    """③ GGT식 문장형 자막 — 40px 흰 산세리프 · 하단 1452~1520 고정 · 금빛 카라오케 없음.

    실제 GGT 프레임(476px)에서 자막은 문장 한 줄("They were the first to use the arch")이
    한 번에 떠 있고, 지도 위를 가리지 않는 하단 띠에 조용히 놓인다. 그래서:
      · 소문서/문장 그대로(대문자 블록·금빛 현재 단어·팝 스케일 전부 끔)
      · 5~7 단어 구문을 한 번에 (3단어 카라오케 금지) — `_score` 를 문장형으로 갈아끼움
      · 얇은 케이싱 2.2px + 부드러운 그림자 (지도가 주인공)
      · y 는 전 컷 동일 (1492 상단 · 밴드 1452~1520)
    """
    MAX_SIZE = GGT_SUB_SIZE
    MIN_SIZE = GGT_SUB_SIZE
    MAX_W = GGT_SUB_MAX_W
    MAX_WORDS, MIN_WORDS = GGT_SUB_WORDS, 2
    UPPER = False
    CAP_TOP = GGT_SUB_CAP_TOP
    FONT = GGT_SUB_FONT
    STROKE = 3.0
    TRACK = 0.004
    CUR_K = 1.0
    anim_scale = False
    POP_FROM, POP_OVER = 1.0, 1.0

    def _score(self, i: int, k: int) -> float:
        """문장형 구문 점수 — 5단어를 중심으로, 쉼표·문장부호에서 끊는다."""
        j = i + k
        prev = self.tokens[j - 1]["text"]
        cur = self.tokens[j]["text"] if j < self.n else ""
        sc = -abs(k - 5) * 0.34
        sc += min(3.2, self._gap_of(j) * 11.0) if j < self.n else 0.8
        if prev and prev[-1] in ",;:—–":
            sc += 3.2
        if norm_word(cur) in self.CONJ:
            sc += 0.7
        if norm_word(prev) in self.STOP_END and not (prev and prev[-1] in ",;:—–"):
            sc -= 5.0
        if prev.replace(",", "").isdigit() and norm_word(cur) in {"bc", "ad", "b.c", "a.d"}:
            sc -= 6.0
        return sc

    def _layer(self, text: str, gold: bool, k: float):
        sz = max(8.0, self.size * k)
        key = (text, gold, round(sz, 1))
        if key in self._layers:
            return self._layers[key]
        f = ImageFont.truetype(self.FONT, max(6, int(round(sz * S))))
        lay = BE.A.text_layer(text, f, self.TRACK * sz * S, (255, 255, 255, 252),
                              stroke=max(1, int(round(self.STROKE * S))),
                              stroke_fill=(4, 6, 9, 205),
                              shadow=((0, int(round(2.8 * S))), int(round(8.0 * S)),
                                      (0, 0, 0), 218))
        lay["asc_px"] = f.getmetrics()[0]
        lay["bb1"] = f.getbbox(text)[1]
        lay["tw_px"] = BE.measure(text, sz, self.FONT, self.TRACK)[0] * S
        self._layers[key] = lay
        return lay

    def draw(self, img, t: float, alpha: float):
        self.last_alpha = 0.0
        if alpha <= 0.01 or not self.items:
            return (0.0, 0.0, 0.0, 0.0)
        drawn = self.chunks_drawn(t)
        if not drawn:
            return (0.0, 0.0, 0.0, 0.0)
        ch = self.chunks[drawn[0]]
        # 첫 컷 첫 구문은 **0.0초 프레임부터 100 %** — 0.1s 페이드인이 개막 프레임에
        # 반투명 잉크 얼룩만 남겼다. 그 뒤 구문은 그대로 0.1s 부드러운 등장.
        a = alpha if t < 0.09 else alpha * smooth(clamp((t - ch["t0"]) / 0.10))
        self.last_alpha = float(a)
        if a <= 0.01:
            return (0.0, 0.0, 0.0, 0.0)
        for i in range(ch["i0"], ch["i1"]):
            it = self.items[i]
            lay = self._layer(it["text"], False, 1.0)
            cx = (it["x0"] + it["x1"]) / 2
            BE.A.paste_layer(img, lay, cx * S - lay["ox"] - lay["tw_px"] / 2,
                             self.base_y * S - lay["asc_px"] - lay["oy"], a)
        return tuple(round(v, 1) for v in self.rect)


def _ggt_place_label(canv, cam, lon, lat, text, below=False, dx=0.0):
    """④ 큰 흰 글로우 지명 — GGT 실프레임의 'Brazil / Caspian Sea' 마감.

    산세리프 볼드 56px · 흰 잉크 · 버貈한 먹 케이싱 4.4px · 부드러운 흰 발광 2패스.
    반환: 잉크 사각형(1080 그리드) — 겹침 검사가 이 사각형을 쓴다.
    """
    x, y = cam.px(lon, lat)
    x, y = x / S, y / S
    txt = (text or "").upper()
    tw, th, _ = BE.measure(txt, GGT_PIN_SIZE, GGT_PIN_FONT, 0.06)
    cx = x + dx
    ink_top = (y + 36.0) if below else (y - 36.0 - th)
    x0, x1 = cx - tw / 2.0, cx + tw / 2.0
    # 앵커 — 작은 흰 링 하나 (박스·배너 없음)
    d = ImageDraw.Draw(canv)
    rr = 6.5
    d.ellipse([(x - rr) * S, (y - rr) * S, (x + rr) * S, (y + rr) * S],
              outline=(255, 255, 255, 235), width=max(2, int(2.4 * S)))
    d.ellipse([(x - 2.6) * S, (y - 2.6) * S, (x + 2.6) * S, (y + 2.6) * S],
              fill=(255, 246, 228, 240))
    # 흰 발광 2패스 — 글자를 블러해 뒤에 깐다 (지도 위에서 뜨게)
    gl = Image.new("RGBA", canv.size, (0, 0, 0, 0))
    BE.paste_text(gl, txt, cx, ink_top, GGT_PIN_SIZE, GGT_PIN_FONT, tracking=0.06,
                  fill=(255, 255, 255), stroke=9.0, shadow=False)
    for blur, al in ((10.0, 0.55), (4.0, 0.45)):
        g = gl.filter(ImageFilter.GaussianBlur(blur * S))
        if al < 0.999:
            g.putalpha(g.getchannel("A").point(lambda v: int(v * al)))
        canv.alpha_composite(g)
    # 케이싱 + 흰 잉크
    BE.paste_text(canv, txt, cx, ink_top, GGT_PIN_SIZE, GGT_PIN_FONT, tracking=0.06,
                  fill=(255, 255, 255), stroke=4.4, shadow=True)
    return (x0 - 4.0, ink_top - 4.0, x1 + 4.0, ink_top + th + 4.0)


def draw_ggt_hook(R, img, cut, local: float, avoid=()):
    """② 0~3초만 뜨는 큰 훅 텍스트 — 상단 고정 헤더(`ASSYRIA · 722 BC`)를 대신한다.

    JSON `ggt_hook: {"big": "722 BC", "small": "ASSYRIA TAKES SAMARIA", "until": 3.05}`.
    없으면 `year_label` / `title` 로 떨어진다. 3.05s 뒤에는 완전히 사라져 상단이 비고,
    그 뒤로는 지도·지명·루트만 남는다(실제 GGT 와 같은 호흡).
    """
    spec = cut.get("ggt_hook") or {}
    if not spec and int(cut.get("n", 0)) not in HOOK_CUTS:
        return None                     # 훅이 필요한 컷(오프닝·JSON 지정)만 — 전 컷 도배 금지
    big = str(spec.get("big") or cut.get("year_label") or "").strip()
    small = str(spec.get("small") or cut.get("title") or "").strip().upper()
    if not big and not small:
        return None
    until = float(spec.get("until", GGT_HOOK_UNTIL))
    if local > until + 0.30:
        return None
    # 2026-11-24 (8차): 훅은 **첫 프레임부터 100 %** — 0.22s 페이드인이 0.0초 프레임을
    #   거의 빈 화면으로 만들었다(GGT 는 훅이 스냅으로 박힌다). 사라질 때만 부드럽게.
    a = 1.0 * (1.0 - smooth(clamp((local - (until - 0.05)) / 0.32)))
    if a <= 0.02:
        return None
    bsz = _fit(big, 104.0, GGT_PIN_FONT, 0.02, 900.0, 54.0)
    ssz = _fit(small, 33.0, GGT_SUB_FONT, 0.20, 860.0, 18.0) if small else 0.0
    _, bh, _ = BE.measure(big, bsz, GGT_PIN_FONT, 0.02) if big else (0, 0, None)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    y = 236.0
    # 발광 — 흰 글자 뒤 따뜻한 번짐 (GGT 훅의 공통 마감)
    if big:
        gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        BE.paste_text(gl, big, W / 2, y, bsz, GGT_PIN_FONT, tracking=0.02,
                      fill=(255, 232, 190), stroke=11.0, shadow=False)
        gl = gl.filter(ImageFilter.GaussianBlur(9 * S))
        gl.putalpha(gl.getchannel("A").point(lambda v: int(v * 0.62)))
        lay.alpha_composite(gl)
    r1 = BE.paste_text(lay, big, W / 2, y, bsz, GGT_PIN_FONT, tracking=0.02,
                       fill=(255, 255, 255), stroke=3.2, shadow=True) if big else None
    r2 = None
    if small:
        r2 = BE.paste_text(lay, small, W / 2, y + (bh + 26 if big else 0), ssz,
                           GGT_SUB_FONT, tracking=0.20, fill=(255, 244, 224), stroke=2.0,
                           shadow=True)
    if a < 0.999:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay)
    rs = [r for r in (r1, r2) if r]
    return (min(r[0] for r in rs), min(r[1] for r in rs),
            max(r[2] for r in rs), max(r[3] for r in rs))


# =====================================================================  4. 화면 — 공통
def _ov(a, b, pad=0.0):
    return not (a[2] <= b[0] + pad or a[0] >= b[2] - pad
                or a[3] <= b[1] + pad or a[1] >= b[3] - pad)


def crop_tile(canv, rect, ax, ay, pad=46):
    """rect 는 1080 그리드 단위. 캔버스 실제 크기(판 해상도 포함)에 맞춰 잘라낸다."""
    cw, chh = canv.size
    r = (rect[0] * S, rect[1] * S, rect[2] * S, rect[3] * S)
    x0 = int(max(0, math.floor(r[0] - pad)))
    y0 = int(max(0, math.floor(r[1] - pad)))
    x1 = int(min(cw, math.ceil(r[2] + pad)))
    y1 = int(min(chh, math.ceil(r[3] + pad)))
    t = canv.crop((x0, y0, x1, y1))
    bb = t.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    if bb:
        t = t.crop(bb)
        x0, y0 = x0 + bb[0], y0 + bb[1]
    return dict(img=t, ox=ax - x0, oy=ay - y0, w=t.width, h=t.height)


def align_subtitle_words(sub: Subtitle, words: list):
    return sub


def _kf(stages: tuple, t: float) -> float:
    """시간축 키프레임(단) 보간 — 구간 안은 smooth, 경계는 값이 연속이다."""
    if t <= stages[0][0]:
        return float(stages[0][1])
    for (t0, v0), (t1, v1) in zip(stages, stages[1:]):
        if t <= t1:
            u = smooth((t - t0) / max(1e-6, t1 - t0))
            return float(v0 + (v1 - v0) * u)
    return float(stages[-1][1])


class Renderer:
    def __init__(self, doc: dict, tl: dict, work: Path, legacy: bool = False):
        """legacy=True 는 2026-11-24 깔끔판 4수정 **이전** 마감을 그대로 재현한다.

        비교 시트의 '기존' 칸과 검증(수정 전/후 픽셀차)에만 쓴다 — 실제 렌더 경로는 항상
        깔끔판(legacy=False)이다.
        """
        self.doc, self.tl, self.work = doc, tl, work
        self.legacy = bool(legacy)
        self.clean = not self.legacy
        self.hook_stages = HOOK_STAGES_LEGACY if self.legacy else HOOK_STAGES
        self.sub_cap_top = SUB_CAP_TOP_LEGACY if self.legacy else SUB_CAP_TOP
        self.plate_cache: dict = {}
        self.plate_stats: dict = {}       # P0② 실측용 — 판별 그레이딩 전/후 통계
        self.unit_cache: dict = {}
        self.pin_cache: dict = {}
        self.backdrop_cache: dict = {}
        self.sprite_cache: dict = {}
        self.header_cache: dict = {}
        self.subs: dict = {}
        self.open_cache: dict = {}
        self.unit_luma: dict = {}
        self.unit_stats: dict = {}
        self.trans_cache: dict = {}
        self.unit_rot: dict = {}          # 유닛 기울기 각도별 회전 스프라이트 캐시 (0.25° 격자)
        self.cutby = {c["n"]: c for c in doc["cuts"]}
        self.tlby = {c["n"]: c for c in tl["cuts"]}
        self.dark_note: dict = {}
        self.post = True                   # P0 ① 블룸+비네트 후처리 (--no-post 로 끌 수 있다)
        self.sea_grade = True              # P0 ② 바다/육지 그레이딩 (--no-sea-grade)
        self.grain = True                  # P1③ 양피지 그레인 (--no-grain)
        self.grain_strength = GGT_GRAIN if GGT_ON else 1.0   # GGT 1:1 = 그레인 최소 (칙칙함 제거)
        self.route_label_hits: dict = {}   # P1-A 실제 그려진 경로 라벨 (QC)
        self.strike_hits: dict = {}        # P1-B 실제 그려진 스탬프 (QC)
        self.unit_place: dict = {}         # 유닛 도착 지점·횡이동 아크 계획 (컷·유닛당 1회)
        self.counter_slot: dict = {}       # 카운터 자리 (컷·비트당 1회) — 영토 경계 회피
        self.counter_border: dict = {}     # 카운터 ↔ 영토 경계 최소 거리 실측 (QC)
        self.glow = self._make_glow()
        self._build_subs()

    def _build_subs(self):
        for cut in self.doc["cuts"]:
            tlc = self.tlby[cut["n"]]
            # v3: 자막 문장 = 낭독 문장 그대로 (요약 제목 subtitle_1line 은 쓰지 않는다)
            cls = GGTSubtitle if GGT_ON else Subtitle      # ③ GGT 1:1 = 문장형 40px 자막
            sub = cls(tlc["words"], cut.get("subtitle_1line", ""),
                      cut.get("subtitle_1line_ko", ""),
                      emphasis=cut.get("sub_emphasis", []),
                      cap_top=(GGT_SUB_CAP_TOP if GGT_ON else self.sub_cap_top))
            sub.anim_scale = SUB_ANIM_SCALE and self.legacy   # 깔끔판 = 크기 변화 0 (legacy 만 팝)
            sub.window = (tlc["lead"],
                          min(tlc["dur"] - 0.28, tlc["speech_end"] - tlc["t0"]))
            sub.align(tlc["words"])
            sub.rechunk()
            self.subs[cut["n"]] = sub

    def set_look(self, legacy: bool):
        """깔끔판 ↔ 기존 마감 전환 — 판·헤더·자막 캐시를 전부 버린다 (비교 시트 전용).

        판에 영토 채색이 구워져 있으므로 판 캐시를 반드시 비워야 두 마감이 섞이지 않는다.
        """
        if bool(legacy) == bool(self.legacy):
            return
        self.legacy = bool(legacy)
        self.clean = not self.legacy
        self.hook_stages = HOOK_STAGES_LEGACY if self.legacy else HOOK_STAGES
        self.sub_cap_top = SUB_CAP_TOP_LEGACY if self.legacy else SUB_CAP_TOP
        for c in (self.plate_cache, self.plate_stats, self.header_cache, self.open_cache,
                  self.pin_cache, self.trans_cache, self.subs, self.unit_place,
                  self.counter_slot, self.counter_border):
            c.clear()
        self._build_subs()

    def _make_glow(self):
        """여운(tail)용 미세 글로우 — 정지 대신 호흡하는 빛."""
        yy, xx = np.mgrid[0:CH:4, 0:CW:4].astype(np.float32)
        cx, cy = CW * 0.5, CH * 0.42
        r = np.sqrt(((xx - cx) / (CW * 0.62)) ** 2 + ((yy - cy) / (CH * 0.52)) ** 2)
        a = np.clip(1.0 - r, 0, 1) ** 2.0
        # 하단 안전대(y≥1580)로는 새지 않게 미리 0 으로
        y_grid = yy / S
        a *= np.clip((1545.0 - y_grid) / 40.0, 0.0, 1.0)
        lay = np.zeros((yy.shape[0], xx.shape[1], 4), np.uint8)
        lay[..., 0], lay[..., 1], lay[..., 2] = (255, 226, 172)
        lay[..., 3] = (a * 46).astype(np.uint8)
        return Image.fromarray(lay, "RGBA").resize((CW, CH), Image.BILINEAR)

    def cut_after(self, n):
        cuts = self.doc["cuts"]
        for i, c in enumerate(cuts):
            if c["n"] == n and i + 1 < len(cuts):
                return cuts[i + 1]
        return None

    # ---------------------------------------------------------------- map
    def window(self, cut):
        return cut["camera_mode"]["window"]

    def cam_for(self, cut, t_abs, local):
        win = self.window(cut)
        dur = float(cut["seconds"])
        u = clamp(local / dur)
        motion = cut["camera_mode"]["motion"]
        scale, sx, sy = 1.0, 0.0, 0.0
        if motion == "push_in":
            scale = 1.0 - 0.10 * smooth(u * 1.04)
        elif motion == "pull_out":
            scale = 0.90 + 0.10 * smooth(u * 1.04)
        elif motion == "pan_west":
            sx = -0.055 * smooth(u * 1.06)
        elif motion == "pan_east":
            sx = 0.055 * smooth(u * 1.06)
        # 전 구간 호흡 줌 + 드리프트 — 어떤 프레임도 정지하지 않는다
        # 끊임없는 미세 카메라 — 호흡(사인) + **정지점이 없는** 등속 크리프(컷 로컬).
        # 등속 성분이 없으면 사인 극값에서 화면이 실제로 멈춘다(QC 정지 프레임).
        scale *= (1.0 + 0.0018 * local + 0.020 * math.sin(2 * math.pi * t_abs / 2.40)
                  + 0.006 * math.sin(2 * math.pi * t_abs / 1.15 + 0.7))
        sx += 0.0011 * local + 0.0022 * math.sin(t_abs / 2.9) + 0.0011 * math.sin(t_abs / 1.35)
        sy += 0.0006 * local + 0.0016 * math.cos(t_abs / 2.5) + 0.0009 * math.cos(t_abs / 1.55)
        # 비트 펄스 — 사건(카운터/함락/화살표)마다 1.6 % 줌이 살짝 밀렸다 돌아온다
        for b in cut.get("beats", []):
            d = local - float(b.get("t", 0.0))
            if 0.0 <= d < 1.2:
                scale *= 1.0 + 0.016 * math.exp(-d / 0.42) * math.sin(min(1.0, d / 1.2) * math.pi)
        # P0 ④ — 0~3초 다단 줌 훅 (스냅 아웃 → 푸시인 → 정착)
        if cut["n"] in HOOK_CUTS or cut.get("opening"):
            if GGT_ON:                     # ⑤ GGT 1:1 — 초근접(0.2s) → 줌아웃 → 착지 → 전체 판
                scale *= _kf_log(GGT_HOOK_STAGES, local)
                px, py = _kf2(GGT_HOOK_PAN, local)
                sx += px
                sy += py
            else:
                scale *= _kf(getattr(self, "hook_stages", HOOK_STAGES), local)
                sy += _kf(HOOK_PAN_Y, local)
        lon0, lon1 = win["lon0"], win["lon1"]
        mc = (BE._merc(win["top_lat"]) + BE._merc(win["bottom_lat"])) / 2
        lonc = (lon0 + lon1) / 2 + sx * (lon1 - lon0)
        xs = (lon1 - lon0) * scale
        ys = (BE._merc(win["top_lat"]) - BE._merc(win["bottom_lat"])) * scale
        top = BE._lat(mc + sy * ys + ys / 2)
        return BE.Cam(lonc - xs / 2, lonc + xs / 2, top, w=CW, h=CH)

    def plate(self, cut):
        n = cut["n"]
        if n in self.plate_cache:
            return self.plate_cache[n]
        win = self.window(cut)
        mc = (BE._merc(win["top_lat"]) + BE._merc(win["bottom_lat"])) / 2
        lonc = (win["lon0"] + win["lon1"]) / 2
        xs = (win["lon1"] - win["lon0"]) * PLATE_SCALE
        ys = (BE._merc(win["top_lat"]) - BE._merc(win["bottom_lat"])) * PLATE_SCALE
        pcam = BE.Cam(lonc - xs / 2, lonc + xs / 2, BE._lat(mc + ys / 2),
                      w=int(CW * PLATE_MULT), h=int(CH * PLATE_MULT))
        t0 = time.time()
        if GGT_ON:
            # ① GGT 1:1 — 실제 위성 색을 살리는 판 (회갈색 재칠 금지). 현대 국경 점선 없음.
            raw = V.z8_crop(pcam)
            lm = BE.land_mask(pcam)
            raw_stats = _sea_land_stats(raw)
            img = ggt_plate_grade(raw, lm).convert("RGBA")
            log(f"   [plate cut {n}] GGT 위성 그레이딩 {time.time() - t0:.1f}s")
            terr = dict(present=False, count=0)
            if cut.get("scene") == "map":
                t1 = time.time()
                img, terr = bake_territory(img, pcam, cut)
                if terr.get("present"):
                    log(f"   [plate cut {n}] 영토 {terr['count']}개 "
                        f"({', '.join(t['polity'] for t in terr['items'])}) "
                        f"면적 {terr['fill_frac'] * 100:.1f}% {time.time() - t1:.1f}s")
            self.plate_stats[n] = dict(raw=raw_stats, graded=_sea_land_stats(img), territory=terr)
            self.plate_cache[n] = dict(img=img, cam=pcam)
            self.plate_order = [k for k in getattr(self, "plate_order", []) if k != n] + [n]
            while len(self.plate_order) > PLATE_KEEP:
                self.plate_cache.pop(self.plate_order.pop(0), None)
            log(f"   [plate cut {n}] {pcam.w}x{pcam.h} "
                f"{win['lon0']:.2f}-{win['lon1']:.2f} ({time.time() - t0:.1f}s)")
            return self.plate_cache[n]
        base = V.base_plate(pcam)
        img = base["img"]
        raw_stats = _sea_land_stats(img)
        if getattr(self, "sea_grade", True):        # P0 ② — 판에 한 번만 (프레임마다 X)
            t1 = time.time()
            img = sea_land_grade(img).convert("RGBA")
            log(f"   [plate cut {n}] 바다/육지 그레이딩 {time.time() - t1:.1f}s")
        terr = dict(present=False, count=0)
        if getattr(self, "clean", False) and cut.get("scene") == "map":
            t1 = time.time()                       # 영토 채색 + 발광 경계 (깔끔판)
            img, terr = bake_territory(img, pcam, cut)
            if terr.get("present"):
                log(f"   [plate cut {n}] 영토 {terr['count']}개 "
                    f"({', '.join(t['polity'] for t in terr['items'])}) "
                    f"면적 {terr['fill_frac'] * 100:.1f}% {time.time() - t1:.1f}s")
        self.plate_stats[n] = dict(raw=raw_stats, graded=_sea_land_stats(img), territory=terr)
        self.plate_cache[n] = dict(img=img, cam=pcam)
        self.plate_order = [k for k in getattr(self, "plate_order", []) if k != n] + [n]
        while len(self.plate_order) > PLATE_KEEP:          # 오래된 판은 메모리에서 내린다
            self.plate_cache.pop(self.plate_order.pop(0), None)
        log(f"   [plate cut {n}] {pcam.w}x{pcam.h} "
            f"{win['lon0']:.2f}-{win['lon1']:.2f} ({time.time() - t0:.1f}s)")
        return self.plate_cache[n]

    def pins(self, cut):
        n = cut["n"]
        if n in self.pin_cache:
            return self.pin_cache[n]
        pcam = self.plate(cut)["cam"]
        out = []
        for pin in cut["pins"]:
            accent = ROLE_ACCENT[pin["role"]]
            lon, lat = pin["coords"]
            # v3: 검은 배너 박스 제거 — 지도 위 글자만 (대문자 세리프 볼드 + 먹 스트로크 3.4px
            #     + 드롭 섀도우). 박스가 없으니 대비는 스트로크가 만든다.
            psz = GGT_PIN_SIZE if GGT_ON else 27.0          # ④ GGT = 큰 흰 글로우 지명
            pfont = GGT_PIN_FONT if GGT_ON else CINZEL
            ptrack = 0.06 if GGT_ON else 0.14
            tw = BE.measure(pin["label_en"], psz, pfont, ptrack)[0]
            side = pin.get("label_side", "above")
            dx = {"left": -(tw / 2 + (52 if GGT_ON else 26)),
                  "right": (tw / 2 + (52 if GGT_ON else 26))}.get(side, 0.0)
            # 라벨은 '앵커가 캔버스 중앙에 오는' 임시 카메라로 그린다 — C.banner_ggt 내부가
            # 모듈 상수 CW×CH 레이어에 그리므로, 판 해상도(2106)로 그리면 우측이 잘린다.
            ec = V.el_cam(pcam, lon, lat)
            canv = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            if GGT_ON:
                rect = _ggt_place_label(canv, ec, lon, lat, pin["label_en"],
                                        below=(side == "below"), dx=dx)
            else:
                rect = C.banner_ggt(canv, ec, lon, lat, pin["label_en"], accent,
                                    size=27, below=(side == "below"), dx=dx)
            ax, ay = ec.px(lon, lat)
            tile = crop_tile(canv, rect, ax, ay, 46)
            tile.update(pin=pin, accent=accent, anchor=(lon, lat))
            out.append(tile)
        self.pin_cache[n] = out
        return out

    def unit_tile(self, aid: str, h_px: float):
        key = (aid, round(h_px, 1))
        if key not in self.unit_cache:
            self.unit_cache[key] = V.unit_tiles(aid, h_px)
        return self.unit_cache[key]

    # ---------------------------------------------------------------- vignette
    def backdrop(self, cut):
        bid = cut["backdrop"]
        if bid in self.backdrop_cache:
            return self.backdrop_cache[bid]
        bd = HC.backdrops()[bid]
        im = Image.open(Path("/workspace/work/timelapse") / bd["file"]).convert("RGBA")
        if im.size != (CW, CH):
            im = im.resize((CW, CH), Image.LANCZOS)
        arr = np.asarray(im).astype(np.float32)
        lum = float((arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114).mean())
        lift = 1.0
        if lum < 40.0:                      # 모바일 시인성 — +8 % 이내 미세 리프트
            lift = min(1.08, 1.0 + (40.0 - lum) / 40.0 * 0.08)
            arr[..., :3] = np.clip(arr[..., :3] * lift, 0, 255)
            im = Image.fromarray(arr.astype(np.uint8), "RGBA")
        self.dark_note[bid] = dict(mean_luma=round(lum, 1), lift=round(lift, 4))
        self.backdrop_cache[bid] = im
        return im

    def sprite(self, aid: str):
        if aid in self.sprite_cache:
            return self.sprite_cache[aid]
        a = HC.assets()[aid]
        bbox = a.get("bbox") or [0, 0, a["canvas"][0], a["canvas"][1]]
        src = Image.open(Path("/workspace/work/timelapse") / a["file"]).convert("RGBA")
        src = src.crop(tuple(bbox))
        self.sprite_cache[aid] = src
        return src

    def vignette_cam(self, cut, t_abs, local):
        dur = float(cut["seconds"])
        u = clamp(local / dur)
        motion = cut["camera"]["motion"]
        zoom, dx = 1.0, 0.0
        if motion == "push_in":
            zoom = 1.0 + 0.055 * smooth(u * 1.05)
        elif motion == "pull_out":
            zoom = 1.055 - 0.055 * smooth(u * 1.05)
        elif motion == "drift_left":
            dx = -0.022 * smooth(u)
        elif motion == "drift_right":
            dx = 0.022 * smooth(u)
        zoom *= 1.0 + 0.013 * math.sin(2 * math.pi * t_abs / 2.40) + 0.0005 * t_abs
        dx += 0.0020 * math.sin(t_abs / 2.9) + 0.0003 * t_abs
        return zoom, dx

    def glow_paste(self, img, alpha):
        lay = self.glow
        if alpha < 0.999:
            lay = lay.copy()
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(lay)

    # ---------------------------------------------------------------- header
    def header(self, cut):
        """상단 헤더 — 2026-11-24 깔끔판: **세리프 볼드 1줄**만 y 150~190 에 둔다.

        기존 5줄(연대·상태 overline / 장식선 / 컷 제목 106px / 연대 58px / 영문 부제 /
        한글 부제)을 전부 걷어내고 GGT 처럼 한 줄만 남긴다. 문구는 JSON 의
        `header_line`(예: "ASSYRIA · 722 BC") 이고, 없으면 `year_label`("722 BC") 로 떨어진다.
        """
        n = cut["n"]
        key = (n, self.clean)
        if key in self.header_cache:
            return self.header_cache[key]
        if GGT_ON:
            # ② GGT 1:1 — 상단 고정 헤더 없음. 0~3초 큰 훅 텍스트가 그 자리를 대신하고
            #   이후에는 지도가 프레임 위쪽까지 100 % 열린다(실제 GGT 와 동일).
            d = dict(img=Image.new("RGBA", (1, 1), (0, 0, 0, 0)), x=0, y=0, rects=[],
                     box=(0.0, 0.0, 0.0, 0.0))
            self.header_cache[key] = d
            return d
        if self.legacy:                      # --legacy-look: 기존 5줄 마감 그대로
            return self._header_legacy(cut)
        c = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        line = (cut.get("header_line") or cut.get("year_label") or "").strip()
        sz = _fit(line, 58.0, CINZEL, 0.17, 906.0, 30.0)
        r = BE.paste_text(c, line.upper(), W / 2, HEADER_Y, sz, CINZEL, tracking=0.17,
                          fill=(248, 241, 227), stroke=3.1, shadow=True)
        rects = [r]
        # 타일은 실제 잉크 bbox 로 잘라낸다 — 한글은 측정값보다 아래로 내려온다
        ab = c.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox() or (0, 0, CW, CH)
        x0 = int(max(0, ab[0] - 18))
        y0 = int(max(0, ab[1] - 18))
        x1 = int(min(CW, ab[2] + 18))
        y1 = int(min(CH, ab[3] + 18))
        d = dict(img=c.crop((x0, y0, x1, y1)), x=x0, y=y0,
                 rects=[tuple(round(v, 1) for v in r) for r in rects],
                 box=(round(x0 / S, 1), round(y0 / S, 1), round(x1 / S, 1), round(y1 / S, 1)))
        self.header_cache[key] = d
        return d

    def _header_legacy(self, cut):
        """2026-11-24 이전 마감 — 5줄 헤더 (비교 시트 '기존' 칸 전용)."""
        n = cut["n"]
        c = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        status = cut["year_status"].replace("_", " ").upper()
        overline = f"{self.doc['era_span']['label_en']}  ·  {status}"
        accent = {"map": (152, 194, 232), "vignette": (255, 214, 138)}[cut["scene"]]
        rects = C.header(c, cut["title"], cut["year_label"], self.doc["title_en"],
                         accent, overline=overline, name_max=980.0, scrim=0.0, bot_scrim=0.0)
        ko_size = BE._fit(cut["title_ko"], 35, KR, 0.02, 940.0)
        r = BE.paste_text(c, cut["title_ko"], W / 2, rects[-1][3] + 18, ko_size, KR,
                          tracking=0.02, fill=(252, 244, 226), stroke=0.7, shadow=True)
        rects = rects + [r]
        ab = c.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox() or (0, 0, CW, CH)
        x0 = int(max(0, ab[0] - 18))
        y0 = int(max(0, ab[1] - 18))
        x1 = int(min(CW, ab[2] + 18))
        y1 = int(min(CH, ab[3] + 18))
        d = dict(img=c.crop((x0, y0, x1, y1)), x=x0, y=y0,
                 rects=[tuple(round(v, 1) for v in r) for r in rects],
                 box=(round(x0 / S, 1), round(y0 / S, 1), round(x1 / S, 1), round(y1 / S, 1)))
        return d


# =====================================================================  5. story_fx 디스패치
def apply_fx(img, item, t, avoid=None, cam=None):
    """story_fx 는 좌표를 1080×1920 그리드로 받고 내부에서 캔버스 배율을 곱한다.

    `params` 에 `lon`/`lat` 이 있으면 그 지점을 카메라로 투영해 x/y 로 바꾼다 — 지도
    컷에서 함락·기도 효과가 도시 위에 정확히 앉는다(2026-11-24).
    """
    name = item["fx"]
    avoid = tuple(avoid or ())
    p = dict(item.get("params", {}))
    if cam is not None and "lon" in p and "lat" in p:
        px, py = cam.px(float(p.pop("lon")), float(p.pop("lat")))
        p["x"], p["y"] = px / S, py / S
    if name == "fx_day_night_dawn":
        return FX.fx_day_night_dawn(img, t=t, dawn_angle_deg=p.get("dawn_angle_deg", 90.0),
                                    hold_night=p.get("hold_night", False),
                                    night0=p.get("night0", 0.0),
                                    grade_bottom=p.get("grade_bottom", True))
    if name == "fx_prayer_pillar_beam":
        return FX.fx_prayer_pillar_beam(img, p["x"], p["y"], t=t,
                                        **{q: p[q] for q in ("half_apex", "half_top", "warmth")
                                           if q in p})
    if name == "fx_siege_pulse_breach":
        return FX.fx_siege_pulse_breach(img, p["x"], p["y"], p.get("radius", 190), t=t,
                                        breach_at=p.get("breach_at", 0.58))
    if name == "fx_fire_smoke":
        return FX.fx_fire_smoke(img, p["x"], p["y"], t=t,
                                seed=p.get("seed", 11), scale=p.get("scale", 1.0),
                                wind=p.get("wind", 1.0))
    if name == "fx_storm_sea_part":
        pts = [tuple(q) for q in p["pts"]]
        return FX.fx_storm_sea_part(img, pts, t=t, mode=p.get("mode", "storm"),
                                    width=p.get("width", 74.0), seed=p.get("seed", 5))
    if name == "fx_scroll_callout":
        return FX.fx_scroll_callout(img, p["x"], p["y"], p["speaker"], p["quote"],
                                    t=t, preset=p.get("preset", "parchment"),
                                    avoid=avoid, source=p.get("source"))
    return img


# =====================================================================  6. 프레임
def make_scene(R: Renderer, cut, tlc, t_abs, local):
    """UI 를 얹기 전의 장면(지도/컷인)만. QC 의 '하단 밴드 원본'이기도 하다."""
    dur = float(cut["seconds"])
    p = clamp(local / dur)
    if cut["scene"] == "map":
        pl = R.plate(cut)
        cam = R.cam_for(cut, t_abs, local)
        img = V.warp(pl["img"], pl["cam"], cam)   # 판에 이미 P0② 그레이딩이 구워져 있다
        img.alpha_composite(V.TOPFOG, (0, 0))
        LOCAL_FX = {"fx_prayer_pillar_beam", "fx_fire_smoke", "fx_siege_pulse_breach",
                    "fx_scroll_callout"}
        for item in cut.get("fx", []):
            tt = clamp((p - item["from"]) / max(1e-6, item["to"] - item["from"]))
            if tt <= 0.001:
                continue
            if item["fx"] in LOCAL_FX:
                # 국소 사건 효과는 제목 영역(y < 560)을 덮지 않는다 — 빛번짐이 헤더를 갉는다
                keep = img.crop((0, 0, CW, CH)).copy()
                img = apply_fx(img, item, tt, cam=cam)
                yb, ramp = int(556 * S), int(70 * S)
                a = np.asarray(img).astype(np.float32)
                b = np.asarray(keep).astype(np.float32)
                yy = np.arange(a.shape[0], dtype=np.float32)
                m = np.clip((yy - (yb - ramp)) / ramp, 0, 1)[:, None, None]
                img = Image.fromarray((b * (1 - m) + a * m).clip(0, 255).astype(np.uint8), "RGBA")
            else:
                img = apply_fx(img, item, tt, cam=cam)
        if getattr(R, "grain", True):          # P1③ 지도 판 미세 그레인 (UI 얹기 전)
            img = apply_grain(img, R.grain_strength)
        return img, cam, None
    # ---- vignette
    base = R.backdrop(cut)
    zoom, dx = R.vignette_cam(cut, t_abs, local)
    cw, chh = int(round(CW / zoom)), int(round(CH / zoom))
    cx = int(round(CW / 2 + dx * CW - cw / 2))
    cy = int(round(CH * 0.50 - chh / 2))
    cx = max(0, min(CW - cw, cx))
    cy = max(0, min(CH - chh, cy))
    img = base.crop((cx, cy, cx + cw, cy + chh)).resize((CW, CH), Image.BILINEAR).copy()
    img.alpha_composite(V.TOPFOG, (0, 0))
    # 깊이별 패럴랙스 — 카메라 이동량의 일부만 스프라이트에 준다
    off = ((cx - (CW - cw) / 2) / S, (cy - (CH - chh) / 2) / S)
    depth_k = {"near": 1.75, "mid": 1.0, "far": 0.45}
    units_rects = []
    for u in sorted(cut["units"], key=lambda x: depth_k[x["depth"]]):
        src = R.sprite(u["asset_id"])
        h_px = int(round(u["h"] * H * S))
        w_px = max(1, int(round(h_px * src.width / src.height)))
        # 2026-11-24 (6차): 유닛 크기 변화 0 — 호흡 배율(±1.2 %)도 걷어냈다(팝·스쿼시 금지와 같은 규칙).
        hh, ww = h_px, w_px
        sp = src.resize((ww, hh), Image.LANCZOS)
        if u["depth"] == "far":
            veil = Image.new("RGBA", sp.size, (18, 24, 32, 52))
            sp = Image.alpha_composite(sp, veil)
        fx_ = depth_k[u["depth"]]
        x = int(round(u["x"] * S - ww / 2 - off[0] * fx_ * 0.55 * S))
        y = int(round(u["foot_y"] * S - hh - off[1] * fx_ * 0.35 * S))
        if R.clean:                     # 자막이 1246 까지 올라왔다 — 컷인 유닛 발밑을 그 위로
            y = min(y, int(round((SUB_TOP - 14.0) * S)) - hh)
        # 2026-11-24 (6차) 지시 ①: 발밑 타원 그림자(sh/ellipse) 삭제 — 그림자 0px.
        img.alpha_composite(sp, (x, y))
        units_rects.append((u["asset_id"], (x / S, y / S, (x + ww) / S, (y + hh) / S)))
    return img, None, units_rects


def dash_polyline(d, pts, dash, gap, width, fill):
    """폴리라인을 실제 점선으로 — 길이를 따라가며 on/off 를 토글한다."""
    if len(pts) < 2:
        return
    on = True
    left = dash
    cur = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        seg = math.dist(a, b)
        t = 0.0
        while seg - t > left:
            t += left
            p = (a[0] + (b[0] - a[0]) * t / seg, a[1] + (b[1] - a[1]) * t / seg)
            cur.append(p)
            if on and len(cur) > 1:
                d.line(cur, fill=fill, width=width)
            on = not on
            cur = [p]
            left = dash if on else gap
        left -= (seg - t)
        cur.append(b)
    if on and len(cur) > 1:
        d.line(cur, fill=fill, width=width)


def arrow_window(cut) -> tuple:
    """진군 화살표가 그려지는 구간(컷 로컬 초). beat 가 있으면 그 시각을 쓴다.

    GGT 1:1 모드는 첫 3초 안에 루트가 이미 그려져 있어야 한다(0.62s 시작 → 2.35s 완성).
    """
    dur = float(cut["seconds"])
    if GGT_ON:
        if int(cut.get("n", 0)) in HOOK_CUTS:      # 오프닝 — 훅 리듬(줌아웃과 함께 1.0~2.0s 에 그린다)
            return 1.00, max(1.30, min(dur - 0.40, 2.00))
        a1 = max(0.90, min(dur - 0.40, 1.45))      # 일반 컷 — 컷 진입 1.45초 안에 완성
        return 0.30, a1
    arr = next((b for b in cut.get("beats", []) if b.get("kind") == "arrow"), None)
    pf = float(cut.get("pins_from", 0.0))
    if arr:
        t = max(float(arr.get("t", 0.0)), pf + 0.15)
        return t, min(dur - 0.12, t + float(arr.get("dur", 1.8)))
    return max(0.12 * dur, pf + 0.15), 0.56 * dur


# ============================================  P1 (ggt_deep_channel_bible §6) — GGT 3종
# 2026-11-24 (5차) 사용자 지시: GeoGlobeTales 레퍼런스 바이블에서 추가로 가져올 요소 3종을
#   `render_hybrid.py` 에 **영구 내재화**한다. 모두 JSON 한 줄(`route_label` / `strikes`)과
#   상수 `PARCHMENT_GRAIN` 으로 켜지고, 어떤 편이든 같은 마감으로 자동 적용된다.
#     ① 이동 경로 위 핵심 수치 라벨 + 발광 화살촉   (아래 draw_route_label / 화살촉 글로우)
#     ② 반전·부정 강조 — 붉은 X 스탬프 · 취소선 · NOT  (draw_strike)
#     ③ 지도 양피지·미세 종이 그레인 1.5~2.5 %       (apply_grain)
PARCHMENT_GRAIN = 0.022        # P1③ 그레인 강도 — 실측 MAD 목표 1.5~2.5 %
ARROW_HEAD_GLOW = True         # P1① 화살촉 글로우 (QC 가 ON/OFF 차이로 실측한다)
GLOW_CORE = (255, 232, 168)    # 촉 발광 코어 — 금빛 촉과 구분되는 따뜻한 흰빛
_GRAIN: dict = {}


def _grain_field(h: int, w: int) -> np.ndarray:
    """P1③ 그레인 필드 — 고주기 필름 입자 + 저주기 종이 얼룩(1/8 해상도 업스케일).

    판·프레임 크기별로 한 번만 만들고 캐시한다. 값은 상대 밝기 오차(float32)다.
    """
    key = (h, w)
    if key in _GRAIN:
        return _GRAIN[key]
    rng = np.random.default_rng(11)
    fine = rng.normal(0.0, 0.022, (h, w)).astype(np.float32)          # 필름 입자 (상대 MAD ~1.75 %)
    sh, sw = max(2, h // 8), max(2, w // 8)
    mottle = rng.normal(0.0, 0.012, (sh, sw)).astype(np.float32)      # 종이 얼룩 (저주기)
    mottle = np.asarray(Image.fromarray(((mottle * 0.5 + 0.5) * 255).clip(0, 255).astype(np.uint8), "L")
                        .resize((w, h), Image.BICUBIC), np.float32) / 255.0
    mottle = (mottle - 0.5) * 2.0 * 0.012
    lim = 3.0 * PARCHMENT_GRAIN
    g = np.clip(fine + mottle, -lim, lim)
    _GRAIN[key] = g
    return g


def apply_grain(img: Image.Image, strength: float = 1.0) -> Image.Image:
    """P1③ 지도 판 위 미세 그레인 — 디지털 팱면감을 없애고 고지도 깊이감을 준다.

    ▪ 가산이 아니라 **곱셈**(밝기 비례) — 어두운 바다에서는 픽셀 변동도 작아진다.
    ▪ 512행 스트립 처리로 판 크기와 무관하게 상주 메모리가 일정하다.
    ▪ 자막·수치는 이 위에 그려지므로 대비가 깎이지 않는다(그레인 ±2 % = 잉크 5/255).
    """
    if strength <= 0.0:
        return img
    mode = img.mode
    rgb = img.convert("RGB")
    w, h = rgb.size
    g = _grain_field(h, w)
    src = np.asarray(rgb, np.uint8)
    out = np.empty((h, w, 3), np.uint8)
    for y0 in range(0, h, 512):
        y1 = min(h, y0 + 512)
        b = src[y0:y1].astype(np.float32)
        b *= 1.0 + (g[y0:y1] * strength)[..., None]
        out[y0:y1] = np.clip(b + 0.5, 0, 255).astype(np.uint8)
    res = Image.fromarray(out, "RGB")
    return res if mode != "RGBA" else res.convert("RGBA")


def _km_between(a, b) -> float:
    """두 좌표(경도, 위도)의 대권 거리(km) — 경로 라벨 수치를 JSON 에 박지 않는다."""
    lon1, lat1 = math.radians(a[0]), math.radians(a[1])
    lon2, lat2 = math.radians(b[0]), math.radians(b[1])
    dlon, dlat = lon2 - lon1, lat2 - lat1
    q = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(clamp(q)))


def route_label_of(cut, roles: dict) -> dict | None:
    """P1-A — 경로 위 핵심 수치 라벨 데이터. `{km}` 는 핀 간 대권 거리로 치환."""
    spec = cut.get("route_label")
    if not spec:
        return None
    org, tgt = roles.get("origin"), roles.get("target") or roles.get("arrival")
    text = str(spec.get("text", ""))
    if "{km}" in text and org and tgt:
        text = text.replace("{km}", f"{int(round(_km_between(org['coords'], tgt['coords']) / 5.0) * 5):,}")
    if not text:
        return None
    return dict(text=text.upper(), at=float(spec.get("at", 0.58)),
                sub=(spec.get("sub") or "").upper())


def route_label_geom(cam, cut, roles: dict, f: float, avoid=()) -> dict | None:
    """P1-A 자리 계산 — **그리기와 QC 가 같은 함수를 쓴다**(좌표가 둘로 갈라지지 않게).

    GGT 1:1 모드는 지명이 56px 로 커져 라벨과 부딪힐 수 있다 — 후보 자리(선 위 · 아래 · 더 아래)를
    차례로 보고 지명과 겹치지 않는 첫 자리를 쓴다.
    """
    lab = route_label_of(cut, roles)
    org, tgt = roles.get("origin"), roles.get("target") or roles.get("arrival")
    if not lab or not org or not tgt or f < lab["at"] - 0.02:
        return None
    pa, pb = cam.px(*org["coords"]), cam.px(*tgt["coords"])
    u = clamp((f - lab["at"] + 0.02) / 0.16)
    x = pa[0] + (pb[0] - pa[0]) * lab["at"]
    y = pa[1] + (pb[1] - pa[1]) * lab["at"]
    ang = math.atan2(pb[1] - pa[1], pb[0] - pa[0])
    nx, ny = -math.sin(ang), math.cos(ang)      # 선에 붙지 않게 수직으로 띄운다
    if ny > 0:
        nx, ny = -nx, -ny
    off = 74.0 if GGT_ON else 48.0
    sz = GGT_ROUTE_LABEL if GGT_ON else 34.0
    sub_sz = 30.0 if GGT_ON else 20.0
    tw = max(BE.measure(lab["text"], sz, CINZEL, 0.12)[0],
             BE.measure(lab["sub"], sub_sz, MONT, 0.18)[0] if lab["sub"] else 0.0)
    best = None
    cands = [0.0] if not (GGT_ON and avoid) else [0.0, -112.0, 96.0, -196.0, 190.0]
    for step in cands:
        cy = y / S + ny * off + step
        cx = x / S + nx * off
        rect = (cx - tw / 2 - 6, cy - sz * 0.85, cx + tw / 2 + 6, cy + sz * 0.95)
        hit = any(_ov(rect, a, 4.0) for a in avoid) if avoid else False
        if best is None:
            best = (cx, cy, rect)
        if not hit:
            best = (cx, cy, rect)
            break
    cx, cy, rect = best
    return dict(text=lab["text"], sub=lab["sub"], cx=cx, cy=cy, sz=sz, sub_sz=sub_sz,
                alpha=smooth(u), rect=rect)


def draw_route_label(lay, cam, cut, roles: dict, f: float, local: float, avoid=()):
    """P1-A — 이동 화살표 위의 수치 라벨 (박스 없는 세리프 볼드 + 먹 스트로크).

    2026-11-24 (6차) 지시 ④: 주황빛 영토 위에서 금빛 숫자가 묻혔다 — 숫자를 **크림 화이트
    `ROUTE_LABEL_INK`(#F8F1E3)** 로 올리고 먹 스트로크를 4.2px 로 두텁게 했다. 대비는 QC 가
    디코드 프레임에서 잉크/배경 휘도비로 실측한다.
    """
    g = route_label_geom(cam, cut, roles, f, avoid=avoid)
    if g is None or g["alpha"] <= 0.02:
        return None
    cx, cy, sz = g["cx"], g["cy"], g["sz"]
    tile = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    # GGT 1:1 은 숫자도 산세리프 볼드 (Cinzel 세리프는 지도 위에서 클래식해 보인다)
    nfont = GGT_PIN_FONT if GGT_ON else CINZEL
    sfont = GGT_SUB_FONT if GGT_ON else MONT
    # 2026-11-24 (8차) — GGT 는 글자 둘레에 **어두운 후광**을 먼저 깔아 잉크 대비를 만든다.
    #   주황·모래 영토처럼 밝고 채도 높은 바탕에서도 크림 숫자가 형광 없이 또렷하게 뜨다.
    if GGT_ON:
        halo = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        BE.paste_text(halo, g["text"], cx, cy - sz * 0.62, sz, nfont, tracking=0.06,
                      fill=(0, 0, 0), stroke=GGT_ROUTE_STROKE + 2.2, shadow=False)
        if g["sub"]:
            BE.paste_text(halo, g["sub"], cx, cy + sz * 0.58, g.get("sub_sz", 20.0), sfont,
                          tracking=0.14, fill=(0, 0, 0), stroke=GGT_ROUTE_SUB_STROKE + 1.4,
                          shadow=False)
        for bl, al in GGT_ROUTE_HALO:
            h = halo.filter(ImageFilter.GaussianBlur(bl * S))
            if al < 0.999:
                h.putalpha(h.getchannel("A").point(lambda v: int(v * al)))
            tile.alpha_composite(h)
    ink = GGT_ROUTE_INK if GGT_ON else ROUTE_LABEL_INK
    BE.paste_text(tile, g["text"], cx, cy - sz * 0.62, sz, nfont, tracking=0.06 if GGT_ON else 0.12,
                  fill=ink,
                  stroke=(GGT_ROUTE_STROKE if GGT_ON else ROUTE_LABEL_STROKE), shadow=True)
    if g["sub"]:
        BE.paste_text(tile, g["sub"], cx, cy + sz * 0.58, g.get("sub_sz", 20.0), sfont,
                      tracking=0.14 if GGT_ON else 0.18, fill=ink,
                      stroke=(GGT_ROUTE_SUB_STROKE if GGT_ON else 2.6), shadow=True)
    if g["alpha"] < 0.999:
        tile.putalpha(tile.getchannel("A").point(lambda v: int(v * g["alpha"])))
    lay.alpha_composite(tile)
    pad = GGT_ROUTE_PAD if GGT_ON else 0.0
    r = g["rect"]
    return dict(text=g["text"], cx=round(cx, 1), cy=round(cy, 1), t=round(local, 3),
                rect=tuple(round(v, 1) for v in (r[0] - pad, r[1] - pad,
                                                 r[2] + pad, r[3] + pad)))


def strike_geom(cam, item: dict, local: float) -> dict | None:
    """P1-B 자리 계산 — **그리기와 QC 가 같은 함수를 쓴다**.

    최소작업: X 중심 · 취소선 구간(clamp) · 라벨 위치 · 각 요소의 1080 그리드 rect.
    """
    p = local - float(item.get("t", 0.0))
    if p < 0:
        return None
    if item.get("lon") is not None:
        x, y = cam.px(float(item["lon"]), float(item["lat"]))
    else:
        x, y = float(item.get("x", W / 2)) * S, float(item.get("y", H / 2)) * S
    y += float(item.get("dy_px", 0.0)) * S      # GGT 모드: 지명 라벨을 피해 아래로 미는 용도
    size = float(item.get("size", 96.0)) * S
    kind = item.get("kind", "x")
    u = ease_out(clamp(p / 0.28))
    g = dict(p=p, x=x, y=y, size=size, kind=kind, u=u,
             col=ROLE.get(item.get("role", "red"), ROLE["red"]), rects=[],
             label=(item.get("label") or "").upper(), label_a=smooth(clamp((p - 0.18) / 0.22)))
    if kind in ("x", "not"):
        g["rects"].append((x / S - size * 0.55, y / S - size * 0.55,
                            x / S + size * 0.55, y / S + size * 0.55))
    if kind in ("strike", "not") and item.get("width"):
        half = float(item["width"]) / 2.0
        gx = clamp(x / S + float(item.get("dx", 0.0)), half + 26.0, W - half - 26.0)
        gy = y / S + float(item.get("dy", 0.0))
        g.update(half=half, gx=gx, gy=gy, grow=ease_out(clamp(p / 0.34)))
        g["rects"].append((gx - half, gy - size * 0.20, gx + half, gy + size * 0.20))
        x, y = gx * S, gy * S
    if g["label"]:
        sg = size / S
        below = str(item.get("label_pos", "above")) == "below"
        gap = (0.72 * sg) if (GGT_ON and below) else 12.0     # GGT: X 아래로 충분히 떨어뜨린다
        ly = y / S + (gap if below else -sg * (1.30 if kind == "strike" else 1.02))
        tw = BE.measure(g["label"], 25.0, CINZEL, 0.14)[0]
        lx = clamp(x / S, tw / 2 + 12.0, W - tw / 2 - 12.0)
        g.update(lx=lx, ly=ly, tw=tw, below=below, tx=x / S, ty=y / S)
        g["rects"].append((lx - tw / 2 - 6, ly - (0.0 if below else 30.0), lx + tw / 2 + 6,
                           ly + (34.0 if below else 8.0)))
    if not g["rects"]:
        return None
    g["rect"] = (min(r[0] for r in g["rects"]), min(r[1] for r in g["rects"]),
                 max(r[2] for r in g["rects"]), max(r[3] for r in g["rects"]))
    return g


def draw_strike(img, cam, item: dict, local: float):
    """P1-B 반전·부정 강조 — 붉은 X 스탬프 + 취소선 + (선택) NOT 문구.

    JSON: cut["strikes"] = [{"t": 2.4, "kind": "not"|"x"|"strike",
                            "lon": .., "lat": ..  (또는 "x"/"y" 1080 그리드),
                            "size": 96, "width": 240, "label": "NOT IN THE RECORD"}]
    `beats` 중 kind 가 x/not/strike 인 항목도 같은 식으로 인정한다.
    """
    g = strike_geom(cam, item, local)
    if g is None:
        return None
    x, y, size, kind, col, u = g["x"], g["y"], g["size"], g["kind"], g["col"], g["u"]
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    if kind in ("x", "not"):
        L = size * 0.50 * u
        wd = max(2, int(size * 0.075))
        for sgn in (1, -1):
            d.line([(x - L, y - L * sgn), (x + L, y + L * sgn)], fill=(9, 7, 8, 220),
                   width=int(wd * 2.3))
        for sgn in (1, -1):
            d.line([(x - L, y - L * sgn), (x + L, y + L * sgn)], fill=col + (242,), width=wd)
        gl = clamp(1.0 - (g["p"] - 0.10) / 0.35)         # 스탬프 발광 — 잠깐 번지고 사라진다
        if gl > 0.02:
            gimg = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            gd = ImageDraw.Draw(gimg)
            for sgn in (1, -1):
                gd.line([(x - L, y - L * sgn), (x + L, y + L * sgn)],
                        fill=col + (int(150 * gl),), width=int(wd * 2.6))
            lay.alpha_composite(gimg.filter(ImageFilter.GaussianBlur(9 * S)))
    if "gx" in g:
        x0 = g["gx"] - g["half"]
        x1 = x0 + 2 * g["half"] * g["grow"]
        wd = max(2, int(size * 0.055))
        d.line([(x0 * S, g["gy"] * S), (x1 * S, g["gy"] * S)], fill=(9, 7, 8, 215),
               width=int(wd * 2.4))
        d.line([(x0 * S, g["gy"] * S), (x1 * S, g["gy"] * S)], fill=col + (238,), width=wd)
    if g["label"] and g["label_a"] > 0.02:
        tile = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        # 2패스: 먹 케이싱 → 잉크. 잉크색은 **바탕 밝기에 적응**한다 — 밝은 사막·붉은 영토
        # 위에서는 크림, 어두운 지형 위에서는 역할색(빨강). 어떤 편에서도 읽힌다.
        lx, ly = g["lx"], g["ly"]
        box = ((lx - g["tw"] / 2) * S, (ly - 12) * S, (lx + g["tw"] / 2) * S, (ly + 40) * S)
        lum = _area_luma(img, box)
        ink = OP_CREAM if lum > 0.42 else tuple(col)
        BE.paste_text(tile, g["label"], lx, ly, 26.0, CINZEL,
                      tracking=0.14, fill=(8, 8, 10), stroke=6.0, shadow=True)
        BE.paste_text(tile, g["label"], lx, ly, 26.0, CINZEL,
                      tracking=0.14, fill=ink, stroke=1.2, shadow=False)
        if g["label_a"] < 0.999:
            tile.putalpha(tile.getchannel("A").point(lambda v: int(v * g["label_a"])))
        lay.alpha_composite(tile)
    img.alpha_composite(lay)
    return g["rect"]


def _area_luma(img, box) -> float:
    x0 = max(0, int(box[0])); y0 = max(0, int(box[1]))
    x1 = min(CW, int(box[2])); y1 = min(CH, int(box[3]))
    if x1 <= x0 or y1 <= y0:
        return 0.5
    a = np.asarray(img.crop((x0, y0, x1, y1)).convert("RGB"), np.float32) / 255.0
    return float((a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114).mean())


def _halo_layers(spr: Image.Image, luma: float):
    """지형 밝기에 따른 유닛 분리 막 — 밝은 사막엔 진한 먹 그림자, 밤엔 금빛 림."""
    sil = spr.getchannel("A")
    big = sil.filter(ImageFilter.MaxFilter(7))
    edge = ImageChops.subtract(big, sil)
    dark_a = int(round(70 + 95 * clamp((luma - 0.40) / 0.35)))      # 70~165
    rim_a = int(round(165 * clamp((0.46 - luma) / 0.30)))           # 밤에만 금빛 림
    halo = Image.new("RGBA", spr.size, (8, 10, 14, 0))
    halo.putalpha(edge.point(lambda v: int(v * dark_a / 255)))
    rim = Image.new("RGBA", spr.size, (255, 228, 170, 0))
    rim.putalpha(edge.point(lambda v: int(v * rim_a / 255)))
    return halo, rim


def _nudge(rect, avoid, step=26.0):
    """커진 유닛이 라벨·배너·헤더·자막과 겹치면 화면 안에서 조금 밀어낸다."""
    if not any(_ov(rect, a, 4.0) for a in avoid):
        return rect, (0.0, 0.0)
    for k in (1, 2, 3, 4):
        for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0), (1, -1), (-1, 1), (1, 1), (-1, -1)):
            r2 = (rect[0] + dx * step * k, rect[1] + dy * step * k,
                  rect[2] + dx * step * k, rect[3] + dy * step * k)
            if r2[1] < HUD_TOP + 6 or r2[3] > SUB_TOP - 10:
                continue
            if r2[0] < 4 or r2[2] > W - 4:
                continue
            if not any(_ov(r2, a, 4.0) for a in avoid):
                return r2, (dx * step * k, dy * step * k)
    return rect, (0.0, 0.0)


# ---------------------------------------------------------------- 유닛 모션 (v4 · 깔끔판)
#  2026-11-24 (6차) 지시 ②: "유닛이 뚝딱거린다" — 4단 모션(팝·틸트·바운스·스쿼시·먼지·링)을 걷어내고
#  **정사이즈 알파 페이드인 + ease_in_out 좌표 슬라이드**만 남긴다. 정지 프레임은 카메라의
#  연속 팬·줌이 이미 막고 있으므로 유닛이 스스로 흔들릴 이유가 없다(다큐 톤).
UNIT_FADE_S = 0.25            # 등장 알파 페이드인 길이 (초) — 크기 변화 0
UNIT_CLEAR = 10.0             # 유닛 박스와 지명·배지 사이 최소 이여 (1080 그리드 px)
#  ↓ `--legacy-look` 재현용 (2026-11-24 깔끔판 이전 4단 모션) — 실제 렌더 경로에서는 쓰지 않는다
UNIT_POP_S = 0.18             # 팝 인 길이 (초) — 0.45 → 1.12 → 1.00
UNIT_POP_PEAK = 0.10           # 오버슈트(1.12) 도달 시각
UNIT_POP_FROM, UNIT_POP_OVER = 0.45, 1.12
UNIT_TILT = 4.0               # 좌우 기울기 (±도)
UNIT_STEP_HZ = 2.2            # 초당 발걸음
UNIT_BOUNCE = 7.5             # 발걸음 바운스 (px, 1080 그리드 · 6~9px 창)
UNIT_SQUASH = (1.06, 0.94)    # 발 딛는 순간 스쿼시
UNIT_LAND_S = 0.16            # 착지 반동 길이
UNIT_LAND_FROM = 1.08


def unit_pose(tau: float, t0: float, t1: float, seed: float = 0.0,
              step_hz: float = UNIT_STEP_HZ, legacy: bool = False) -> dict:
    """유닛 포즈의 **단일 진실** — 깔끔판(v4)은 페이드인 + 좌표 슬라이드뿐이다.

    tau : 유닛 등장 뒤 경과(초).  t0/t1 : 슬라이드 시작·도착 시각(같은 클록).
    반환 dict(scale, sx, sy, rot, bob, dust, ring, alpha, moving, phase)
      alpha — 등장 페이드인 0→1 (0.25s). 크기(scale)는 항상 1.00 이다.
      rot·bob·dust·ring·sx·sy — 깔끔판에서는 0/1.0 고정 (게이트가 0 을 검사한다)
    """
    if legacy:
        return _unit_pose_stage4(tau, t0, t1, seed, step_hz)
    a = smooth(clamp(tau / UNIT_FADE_S)) if tau > 0.0 else 0.0
    return dict(scale=1.0, sx=1.0, sy=1.0, rot=0.0, bob=0.0, dust=0.0, ring=0.0,
                alpha=a, moving=(t0 <= tau < t1), phase=0.0)


def _unit_pose_stage4(tau: float, t0: float, t1: float, seed: float = 0.0,
                      step_hz: float = UNIT_STEP_HZ) -> dict:
    """2026-11-24 깔끔판 **이전** 4단 모션 — `--legacy-look` 비교 시트 재현용으로만 남긴다.

    등장 팝(0.45→1.12→1.00) · 행군 워들(±4°)·바운스(7.5px)·스쿼시(1.06×0.94) · 먼지 · 착지 반동.
    """
    # ① 등장 팝 인 — 0.45 → 1.12 (오버슈트) → 1.00
    if tau <= 0.0:
        pop = UNIT_POP_FROM
    elif tau < UNIT_POP_PEAK:
        pop = UNIT_POP_FROM + (UNIT_POP_OVER - UNIT_POP_FROM) * smooth(tau / UNIT_POP_PEAK)
    elif tau < UNIT_POP_S:
        pop = UNIT_POP_OVER + (1.0 - UNIT_POP_OVER) * smooth(
            (tau - UNIT_POP_PEAK) / (UNIT_POP_S - UNIT_POP_PEAK))
    else:
        pop = 1.0
    pose = dict(scale=pop, sx=pop, sy=pop, rot=0.0, bob=0.0, dust=0.0, ring=0.0,
                alpha=1.0, moving=False, phase=0.0)
    span = max(0.05, t1 - t0)
    if tau < t0:                                   # 등장 직후 잠깐 서 있다
        return pose
    if tau < t1:                                   # ② 행군
        m = (tau - t0) / span
        ph = (tau - t0) * step_hz + seed * 0.13
        step = math.sin(2.0 * math.pi * ph)
        pose["rot"] = UNIT_TILT * step
        pose["bob"] = UNIT_BOUNCE * (0.5 - 0.5 * math.cos(2.0 * math.pi * ph))
        k = clamp((0.30 - abs(step)) / 0.30)       # 발 딛는 위상 = 스쿼시
        pose["sx"] *= 1.0 + (UNIT_SQUASH[0] - 1.0) * k
        pose["sy"] *= 1.0 + (UNIT_SQUASH[1] - 1.0) * k
        pose["dust"] = smooth(clamp((m - 0.04) / 0.22))
        pose["moving"] = True
        pose["phase"] = ph
        return pose
    # ④ 도착 착지 반동 — 1.08 → 1.00 + 바닥 먼지 링
    u = (tau - t1) / UNIT_LAND_S
    if u < 1.0:
        s = UNIT_LAND_FROM + (1.0 - UNIT_LAND_FROM) * ease_out(clamp(u))
        pose["sx"] = pose["sy"] = pose["scale"] = s
    else:
        pose["sx"] = pose["sy"] = pose["scale"] = 1.0
    pose["ring"] = clamp((tau - t1) / 0.34)
    pose["dust"] = 0.0
    return pose


def unit_slide_u(tau: float, t0: float, t1: float) -> float:
    """유닛 좌표 슬라이드 진행률 — **ease_in_out**(부드러운 출발·정지). 0=시작, 1=도착.

    깔끔판 v4 의 이동은 이 함수 하나가 결정한다(등장 전 0, 도착 후 1).
    """
    return smooth(clamp((tau - t0) / max(0.10, t1 - t0)))


def _unit_render(ut, pose, cache):
    """팝·스쿼시·기울기를 적용한 스프라이트 — 각도는 0.25° 격자로 캐시."""
    spr = ut["sprite"]
    # pose["sx"]/["sy"] 가 이미 등장 팝·스쿼시를 모두 담고 있다 (이중 곱 금지 — 스펙 = 실측)
    sx, sy = pose["sx"], pose["sy"]
    rot = round(pose["rot"] * 4.0) / 4.0
    key = (id(spr), rot)
    base = cache.get(key)
    if base is None:
        base = spr if abs(rot) < 0.125 else spr.rotate(rot, resample=Image.BICUBIC, expand=True)
        cache[key] = base
    w, h = max(1, int(round(base.width * sx))), max(1, int(round(base.height * sy)))
    return base.resize((w, h), Image.LANCZOS) if (w, h) != base.size else base


def composite_unit(img, ut, cx, cy, pose, dust=(), cache=None, shadow=False):
    """포즈 하나로 유닛 한 기를 지도 위에 합성 — 먼지·분리 막·스프라이트.

    cx·cy : 발이 닿는 지면 좌표 (캔버스 px) · dust : [(x, y, age)] 경로 뒤 먼지점
    반환 dict(px, py, w, h, luma, spr) — 시인성 실측용.

    2026-11-24 (6차) 지시 ① — **발밑 접지 그림자를 그리지 않는다**(`shadow=False` 기본).
      예전엔 `ut["ground"]`(타원 3겹)를 발밑에 붙였고, 컷인에서도 타원 그림자를 그렸다.
      이제 어떤 scene 에서도 유닛 발밑 그림자 0px — `qc_unit_shadow` 가 합성 결과의
      발끝 아래 알파 화소를 세어 0 을 확인한다. (`shadow=True` 는 --legacy-look 재현용뿐)
    """
    cache = {} if cache is None else cache
    alpha = clamp(float(pose.get("alpha", 1.0)))
    if alpha <= 0.02:                       # 페이드인 0 — 아직 화면에 없다
        spr0 = ut["sprite"]
        return dict(px=int(cx), py=int(cy), w=spr0.width, h=spr0.height, luma=0.0, spr=spr0,
                    alpha=0.0)
    spr = _unit_render(ut, pose, cache)
    px = int(round(cx - spr.width / 2))
    py = int(round(cy - spr.height - pose["bob"] * S))
    # 먼지·링은 배경 밝기에 맞춰 세기를 줄인다 (밤 지도에서는 옅은 안개로)
    area0 = _area_luma(img, (max(0, px), max(0, py), min(CW, px + spr.width), min(CH, py + spr.height)))
    dust_k = clamp(0.30 + 1.6 * area0, 0.30, 1.0)
    # ③ 행군 먼지 — 경로 뒤로 흐려지는 3점 (최신이 진하다)
    # 먼지·링은 국소 레이어에만 그린다 (전체 캔버스 레이어 + 블러는 프레임 비용이 크다)
    if dust and pose["dust"] > 0.02:
        rmax = (9.0 + 17.0 * max(d[2] for d in dust)) * S + 14.0 * S
        x0 = int(max(0, min(d[0] for d in dust) - rmax))
        x1 = int(min(CW, max(d[0] for d in dust) + rmax))
        y0 = int(max(0, min(d[1] for d in dust) - rmax))
        y1 = int(min(CH, max(d[1] for d in dust) + rmax))
        if x1 > x0 and y1 > y0:
            lay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            for (dx_, dy_, age) in dust:
                # 발밑에서 피어오르는 흙먼지 — 나이 들수록 크고 옅게, 살짝 떠오른다
                r = (9.0 + 17.0 * age) * S
                a = int(clamp(pose["dust"]) * dust_k * max(0.0, 190.0 - 45.0 * age))
                cy_ = dy_ - (2.0 + 4.0 * age) * S
                d.ellipse([dx_ - x0 - r, cy_ - y0 - r * 0.50, dx_ - x0 + r, cy_ - y0 + r * 0.50],
                          fill=(132, 116, 90, a))
                d.ellipse([dx_ - x0 - r * 0.55, cy_ - y0 - r * 0.34,
                           dx_ - x0 + r * 0.55, cy_ - y0 + r * 0.26],
                          fill=(196, 180, 150, int(a * 0.5)))
            img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(4.5 * S)), (x0, y0))
    # ④ 착지 먼지 링 — 바닥에서 퍼지는 고리
    if pose["ring"] > 0.01 and pose["ring"] < 1.0:
        rr = (14.0 + 64.0 * pose["ring"]) * S
        al = int(150 * dust_k * (1.0 - pose["ring"]) ** 1.4)
        pad = 10.0 * S
        x0 = int(max(0, cx - rr - pad)); x1 = int(min(CW, cx + rr + pad))
        y0 = int(max(0, cy - rr * 0.42 - pad)); y1 = int(min(CH, cy + rr * 0.42 + pad))
        if x1 > x0 and y1 > y0:
            lay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse([cx - x0 - rr, cy - y0 - rr * 0.42,
                                         cx - x0 + rr, cy - y0 + rr * 0.42],
                                        outline=(214, 196, 166, al), width=max(2, int(3.2 * S)))
            img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2.0 * S)), (x0, y0))
    # 접지 그림자 — 깔끔판 기본값은 **없음**(0px). legacy 재현에서만 붙인다.
    if shadow:
        g2 = ut["ground"].copy()
        fade = clamp(1.0 - pose["bob"] / max(1e-3, UNIT_BOUNCE * 1.6))
        g2.putalpha(g2.getchannel("A").point(lambda v: min(255, int(v * 1.55 * fade))))
        img.alpha_composite(g2, (int(round(px - ut["g_off"][0])),
                                 int(round(py - ut["g_off"][1] + pose["bob"] * S))))
    # 배경 밝기에 따른 분리 막 (밝은 지형 = 먹 그림자 / 어두운 지형 = 금빛 림)
    luma = _area_luma(img, (px, py, px + spr.width, py + spr.height))
    halo, rim = _halo_layers(spr, luma)
    if alpha < 0.999:                       # 페이드인 — 스프라이트·분리 막에 같은 알파
        k = alpha
        spr = _with_alpha_fast(spr, k)
        halo = _with_alpha_fast(halo, k)
        rim = _with_alpha_fast(rim, k)
    img.alpha_composite(halo, (px, py))
    img.alpha_composite(rim, (px, py))
    img.alpha_composite(spr, (px, py))
    return dict(px=px, py=py, w=spr.width, h=spr.height, luma=luma, spr=spr, alpha=alpha)


def _with_alpha_fast(im: Image.Image, k: float) -> Image.Image:
    """알파 곱하기 — 페이드인 프레임에서만 쓰는 가벼운 사본."""
    if k >= 0.999:
        return im
    out = im.copy()
    out.putalpha(out.getchannel("A").point(lambda v: int(v * k)))
    return out


def _pen(r, a, clear=0.0) -> float:
    """두 사각형이 `clear` 만큼의 여유를 두고 겹치는 면적 — 0 이면 붙어도 안전하다."""
    ox = min(r[2], a[2] + clear) - max(r[0], a[0] - clear)
    oy = min(r[3], a[3] + clear) - max(r[1], a[1] - clear)
    return ox * oy if (ox > 0.0 and oy > 0.0) else 0.0


def _cam_geo(cam, x: float, y: float) -> tuple:
    """캔버스 px → (경도, 위도) — 카메라가 같은 투영이므로 역산이 간단하다."""
    lon = cam.lon0 + (x / cam.w) * cam.x_span
    lat = BE._lat(cam.y_top - (y / cam.h) * cam.y_span)
    return lon, lat


def unit_avoid_at(R: Renderer, cut, tlc, tau: float) -> tuple:
    """그 시각에 유닛이 밟으면 안 되는 사각형 — 헤더·지명·경로 라벨·자막·오프닝.

    유닛 배치 계획과 QC 가 같은 함수를 쓴다(카메라가 움직여도 라벨 자리를 정확히 따라간다).
    """
    dur = float(cut["seconds"])
    c = R.cam_for(cut, tlc["t0"] + tau, tau)
    av = [R.header(cut)["box"], R.subs[cut["n"]].rect]
    av += pin_rects(R, cut, c, clamp(tau / dur), tau, lead=1.0)
    roles = {q["role"]: q for q in cut.get("pins", [])}
    if cut.get("route_label"):
        a0, a1 = arrow_window(cut)
        fa = smooth((tau - a0) / max(0.20, a1 - a0)) if tau > a0 else 0.0
        g = route_label_geom(c, cut, roles, fa)
        if g:
            av.append(g["rect"])
    if cut.get("opening"):
        av.append(opening_layer(R, cut)["rect"])
    return av, c


UNIT_ARC_STEPS = (0.0, 44.0, -44.0, 88.0, -88.0, 132.0, -132.0)


def unit_ground_water(R: Renderer, cut, cam, x: float, y: float) -> bool:
    """발이 닿는 지면이 **물**인가 — 판(그레이딩된 지도)의 한 픽셀로 판별한다.

    2026-11-24 (6차): 라벨을 피해 유닛을 밀어 올렸더니 바다 위에 서는 문제가 생겼다.
    바다는 짙은 청록(#0E4059), 땅은 밝은 모래빛이라 한 픽셀로 충분히 갈린다.
    """
    try:
        pl = R.plate(cut)
        lon, lat = _cam_geo(cam, x, y)
        px, py = pl["cam"].px(lon, lat)
        img = pl["img"]
        if not (0 <= px < img.width and 0 <= py < img.height):
            return False
        px, py = int(px), int(py)
        r_, g_, b_ = img.getpixel((px, py))[:3]
        return (b_ - r_) > 12 and (0.299 * r_ + 0.587 * g_ + 0.114 * b_) < 110
    except Exception:                                   # noqa: BLE001
        return False


def _unit_plan(R: Renderer, cut, i: int, ut, tlc) -> dict:
    """유닛 한 기의 **경로 이동·횡이동 아크** — 컷당 1회 결정한다.

    2026-11-24 (6차) 지시 ④: 병력이 `LACHISH` 같은 지명을 밟고 서던 문제. 출발점이 핀 앵커
    근처라 라벨 바로 위에서 시작했다. 이제 경로 **전체**를 라벨에서 `UNIT_CLEAR` 이상 띄운
    자리로 옮기고(화면 이동 → 좌표 이동), 그래도 부딪히면 진행률 sin(πf) 만큼 옆으로 비켜 간다.

    결정은 컷·유닛마다 한 번, 프레임마다 같은 값 → 유닛이 프레임 사이에 튀지 않는다.
    cost 는 **30fps 전수 확인** 값이다 (0 = 전 프레임에서 라벨과 안 겹친다).
    """
    key = (cut["n"], i)
    if key in R.unit_place:
        return R.unit_place[key]
    dur = float(cut["seconds"])
    t0, t1 = UNIT_M0 * dur, UNIT_M1 * dur
    span = max(0.05, t1 - t0)
    u = cut["units"][i]
    lon, lat = u["coords"]
    dx, dy = u["offset"]
    cE = R.cam_for(cut, tlc["t0"] + t1, t1)
    lx0, ly0 = cE.px(lon, lat)
    hw, hh = ut["w"] / 2.0, ut["h"]

    def place(f, gdx, gdy):
        """그리기와 **같은 식** — 좌표 이동을 먼저 더하고 카메라로 투영한다."""
        return R_cam(f).px(lon + dx * (1.0 - f) + gdx, lat + dy * (1.0 - f) + gdy)

    # 프레임·카메라 캐시 (같은 tau 를 여러 번 쓰므로)
    _cams = {}

    def R_cam(tau):
        kk = round(tau, 4)
        if kk not in _cams:
            _cams[kk] = R.cam_for(cut, tlc["t0"] + tau, tau)
        return _cams[kk]

    def geoshift(shift):
        lo2, la2 = _cam_geo(cE, lx0 + shift[0], ly0 + shift[1])
        return lo2 - lon, la2 - lat

    # 횡이동 방향 — 시작→도착 화면 벡터의 수직, 위쪽을 먼저 시도한다
    xs, ys = R_cam(t0).px(lon + dx, lat + dy)
    xe, ye = cE.px(lon, lat)
    ang = math.atan2(ye - ys, xe - xs) if (abs(xe - xs) + abs(ye - ys)) > 0.5 else -math.pi / 2
    nx, ny = -math.sin(ang), math.cos(ang)
    if ny > 0:
        nx, ny = -nx, -ny

    def box_of(tau, gdx, gdy, arc):
        f = unit_slide_u(tau - t0, UNIT_FADE_S, span)
        x, y = place(f, gdx, gdy)
        if arc:
            k = arc * math.sin(math.pi * f)
            x += k * nx
            y += k * ny
        return ((x - hw) / S, (y - hh) / S, (x + hw) / S, y / S), f, x, y

    def cost(shift, arc, clear, samples) -> float:
        gdx, gdy = geoshift(shift)
        bad = 0.0
        for tau, av in samples:
            if unit_pose(tau - t0, UNIT_FADE_S, span)["alpha"] <= 0.02:
                continue
            r, f, x, y = box_of(tau, gdx, gdy, arc)
            if r[1] < HUD_TOP + 8 or r[3] > SUB_TOP - 16 or r[0] < 6 or r[2] > W - 6:
                bad += 1e6
            for a in av:
                bad += _pen(r, a, clear)
            if f > 0.60 and unit_ground_water(R, cut, R_cam(tau), x, y):   # 물 위에 서지 않는다
                bad += 2.0e4
        return bad

    # ① 0.1초 샘플로 후보를 훑고 → ② 살아남은 후보를 30fps 전수로 확인
    coarse = [(t0 + span * k / 30.0, None) for k in range(31)]
    coarse = [(tau, unit_avoid_at(R, cut, tlc, tau)[0]) for tau, _ in coarse]
    fine = [(k / FPS, None) for k in range(int(round(t0 * FPS)), int(round((t1 + 0.6) * FPS)) + 1)]
    fine = [(tau, unit_avoid_at(R, cut, tlc, tau)[0]) for tau, _ in fine]

    cands = [((0.0, 0.0), 0.0)]
    for k in range(1, 13):                      # 경로 전체를 옴기는 후보 (가까운 순)
        for sdx, sdy in ((0, -1), (0, 1), (1, 0), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1)):
            cands.append(((sdx * 20.0 * k, sdy * 20.0 * k), 0.0))
    for arc in UNIT_ARC_STEPS[1:]:              # 횡이동 아크만 쓰는 후보
        cands.append(((0.0, 0.0), arc))
    for k in (1, 2, 3):
        for arc in UNIT_ARC_STEPS[1:]:
            cands.append(((0.0, -20.0 * k), arc))
            cands.append(((20.0 * k, 0.0), arc))
            cands.append(((-20.0 * k, 0.0), arc))
    ordered = sorted(((cost(sh, ar, UNIT_CLEAR + 8.0, coarse), sh, ar) for sh, ar in cands),
                     key=lambda t: t[0])
    best, best_cost = (ordered[0][1], ordered[0][2]), None
    for _cst, shift, arc in ordered[:10]:
        fc = cost(shift, arc, UNIT_CLEAR, fine)
        if best_cost is None or fc < best_cost:
            best, best_cost = (shift, arc), fc
        if fc <= 0.0:
            break
    gdx, gdy = geoshift(best[0])
    plan = dict(dlon=gdx, dlat=gdy, arc=best[1], nx=nx, ny=ny,
                shift=best[0], cost=round(float(best_cost), 2))
    R.unit_place[key] = plan
    return plan


def draw_map_extras(R: Renderer, img, cut, cam, tlc, local, p, avoid=()):
    """화살표 · 유닛 행군 · 포위 링 · 비트 배지 — 지도 위의 '사건'."""
    out_rects = []
    pins = cut["pins"]
    roles = {q["role"]: q for q in pins}
    org = roles.get("origin")
    tgt = roles.get("target") or roles.get("arrival")
    dur = float(cut["seconds"])
    a0, a1 = arrow_window(cut)
    lab_rect = None
    # ---- 진군 화살표 (origin → target/arrival) 실시간 드로잉 — 점선 → 실선 화살촉
    if org and tgt:
        f = smooth((local - a0) / max(0.20, a1 - a0)) if local > a0 else 0.0
        if f > 0.02:
            pa = cam.px(*org["coords"])
            pb = cam.px(*tgt["coords"])
            n = 120
            pts = [(pa[0] + (pb[0] - pa[0]) * i / n, pa[1] + (pb[1] - pa[1]) * i / n)
                   for i in range(n + 1)]
            k = max(2, int(round(len(pts) * f)))
            seg = pts[:k]
            col = ROLE["gold"]                  # P0③ 경로 = 노랑/금빛 (역할 고정)
            # ④ GGT 1:1 — 실제 GGT 의 굵은 노란 점선(환산 8~9px)으로 갈아끼운다
            rw = GGT_ROUTE_W if GGT_ON else 2.8
            rdash = GGT_ROUTE_DASH if GGT_ON else (15.0, 11.0)
            gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            ImageDraw.Draw(gl).line(seg, fill=col + (90,), width=int((11 if not GGT_ON else 20) * S),
                                    joint="curve")
            img.alpha_composite(gl.filter(ImageFilter.GaussianBlur((6 if not GGT_ON else 8) * S)))
            lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            dash_polyline(d, seg, rdash[0] * S, rdash[1] * S, int((rw + 4.2) * S), (12, 10, 8, 165))
            dash_polyline(d, seg, rdash[0] * S, rdash[1] * S, int(rw * S), col + (240,))
            # ④ 측정 눈금 — 실선 화살표가 아니라 GGT 처럼 양 끝에 수직 눈금을 세운다
            if GGT_ON and f > 0.985:
                for p0, p1 in ((org, tgt),):
                    q = cam.px(*p0["coords"])
                    qt = cam.px(*p1["coords"])
                    ang0 = math.atan2(qt[1] - q[1], qt[0] - q[0])
                    for pp, an in ((q, ang0), (qt, ang0)):
                        nx, ny = -math.sin(an), math.cos(an)
                        ex, ey = nx * 30 * S, ny * 30 * S
                        d.line([(pp[0] - ex, pp[1] - ey), (pp[0] + ex, pp[1] + ey)],
                               fill=(12, 10, 8, 170), width=int(11.5 * S))
                        d.line([(pp[0] - ex, pp[1] - ey), (pp[0] + ex, pp[1] + ey)],
                               fill=col + (245,), width=int(7.0 * S))
            if f > 0.30:
                tip, back = seg[-1], seg[max(0, len(seg) - 8)]
                ang = math.atan2(tip[1] - back[1], tip[0] - back[0])
                hw = 10 * S
                head = [(tip[0] + math.cos(ang) * 4 * S, tip[1] + math.sin(ang) * 4 * S),
                        (tip[0] - math.cos(ang) * 26 * S + math.sin(ang) * hw,
                         tip[1] - math.sin(ang) * 26 * S - math.cos(ang) * hw),
                        (tip[0] - math.cos(ang) * 26 * S - math.sin(ang) * hw,
                         tip[1] - math.sin(ang) * 26 * S + math.cos(ang) * hw)]
                # P1-A 발광 화살촉 — 머리를 2겹으로 크게 그려 블러 → 따뜻한 halo.
                #   밝은 모래 위에서도 읽히도록 **금빛보다 밝은 코어색**을 쓴다(네온 금지).
                if ARROW_HEAD_GLOW:
                    for gs, ga in ((2.30, 150), (1.50, 120)):
                        glow = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
                        ImageDraw.Draw(glow).polygon(
                            [(tip[0] + (q[0] - tip[0]) * gs, tip[1] + (q[1] - tip[1]) * gs)
                             for q in head], fill=GLOW_CORE + (ga,))
                        img.alpha_composite(glow.filter(
                            ImageFilter.GaussianBlur((5.5 if gs > 1.8 else 2.6) * S)))
                d.polygon([(q[0] + 2 * S, q[1] + 3 * S) for q in head], fill=(10, 8, 6, 150))
                d.polygon(head, fill=col + (252,), outline=(24, 18, 10, 200))
            # 이동 방향 쉐브런 3개
            if f > 0.45:
                L = sum(math.dist(a, b) for a, b in zip(seg, seg[1:])) or 1.0
                for c in (0.35, 0.62, 0.86):
                    target = L * c
                    acc = 0.0
                    for a, b in zip(seg, seg[1:]):
                        sl = math.dist(a, b)
                        if acc + sl >= target:
                            u = (target - acc) / max(sl, 1e-6)
                            q = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
                            an = math.atan2(b[1] - a[1], b[0] - a[0])
                            for sgn in (-1, 1):
                                a1 = an + sgn * 0.62
                                d.line([q, (q[0] - math.cos(a1) * 9 * S,
                                            q[1] - math.sin(a1) * 9 * S)],
                                       fill=col + (235,), width=int(2.4 * S))
                            break
                        acc += sl
            img.alpha_composite(lay)
            out_rects.append(("ROUTE", (min(x for x, _ in seg) / S, min(y for _, y in seg) / S,
                                        max(x for x, _ in seg) / S, max(y for _, y in seg) / S)))
            # P1-A 경로 위 핵심 수치 라벨 (박스 없는 세리프 · 화살선에 수직으로 띄움)
            lab = draw_route_label(img, cam, cut, roles, f, local, avoid=avoid)
            if lab:
                out_rects.append(("ROUTE-LABEL", lab["rect"]))
                lab_rect = tuple(lab["rect"])      # 카운터가 이 라벨을 밟지 않게 넘긴다
                R.route_label_hits[cut["n"]] = lab
    # ---- P1-B 반전·부정 강조 — 붉은 X · 취소선 · NOT (`strikes` + beats kind x/not/strike)
    for it in list(cut.get("strikes", [])) + [b for b in cut.get("beats", [])
                                               if b.get("kind") in ("x", "not", "strike")]:
        it2 = it
        if GGT_ON and avoid:
            # ④ GGT 1:1 지명은 56px 로 커졌다 — X 가 지명을 덮으면 아래로 밀어 다시 앉힌다
            for dy in (0.0, 96.0, 168.0):
                cand = dict(it)
                cand["dy_px"] = float(it.get("dy_px", 0.0)) + dy
                if dy > 0:
                    cand["label_pos"] = "below"
                g = strike_geom(cam, cand, local)
                if g is None:
                    continue
                if not any(_ov(g["rect"], a, 4.0) for a in avoid):
                    it2 = cand
                    break
        r = draw_strike(img, cam, it2, local)
        if r:
            out_rects.append(("STRIKE", r))
            R.strike_hits.setdefault(cut["n"], []).append(dict(
                kind=it2.get("kind", "x"), t=round(float(it2.get("t", 0.0)), 3),
                text=(it2.get("label") or ""), local=round(local, 3),
                rect=[round(v, 1) for v in r]))
    # ---- 단일 목표 포위 링 (함락 표시가 아니라 '포위'만)
    if not org and tgt:
        cx, cy = cam.px(*tgt["coords"])
        ph = 0.5 + 0.5 * math.sin(2 * math.pi * (local / max(1.2, dur * 0.55)))
        lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for k, rr in enumerate((46 + 10 * ph, 66 + 14 * ph)):
            bb = [cx - rr * S, cy - rr * S * 0.78, cx + rr * S, cy + rr * S * 0.78]
            d.arc(bb, 0, 360, fill=ROLE["red"] + (int(120 - 40 * k),), width=int(2.2 * S))
        img.alpha_composite(lay)
        out_rects.append(("SIEGE", ((cx - 90 * S) / S, (cy - 90 * S) / S,
                                    (cx + 90 * S) / S, (cy + 90 * S) / S)))
    # ---- 도착 점등 — 화살표가 닿는 순간 목표 배너가 금빛으로 살아난다
    land_s = a1
    if tgt and local >= land_s:
        acc = ROLE_ACCENT[tgt["role"]]
        cx, cy = cam.px(*tgt["coords"])
        u = clamp((local - land_s) / (0.30 * dur / 6.9))
        for k in range(2):
            rr = (16 + 96 * ease_out(clamp(u * 1.2 - k * 0.18))) * S
            al = int(max(0, 150 * (1 - clamp(u * 1.2 - k * 0.18)) ** 1.6))
            if al <= 2:
                continue
            lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            ImageDraw.Draw(lay).ellipse([cx - rr, cy - rr * 0.8, cx + rr, cy + rr * 0.8],
                                        outline=acc + (al,), width=int(3.0 * S))
            img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.2 * S)))
    # ---- 유닛 슬라이드 (v4: 알파 페이드인 + ease_in_out 좌표 이동 · 그림자 0 · 먼지 0)
    #   ④ GGT 1:1 기본은 병사 스프라이트를 쓰지 않는다 (`--ggt-units` 로만 복원).
    sub_rect = R.subs[cut["n"]].rect
    unit_rects = []
    units_on = (not GGT_ON) or GGT_UNITS
    for i, u in enumerate(cut.get("units", []) if units_on else []):
        lon, lat = u["coords"]
        dx, dy = u["offset"]
        m0, m1 = UNIT_M0, UNIT_M1                # 컷 진행률: 등장 → 도착
        tau0, tau1 = m0 * dur, m1 * dur
        span = max(0.05, tau1 - tau0)
        tau = local - tau0                       # 유닛 클록 (등장 = 0)
        ut = R.unit_tile(u["asset_id"], UNIT_H * float(u["h"]) * S)
        pose = unit_pose(tau, UNIT_FADE_S, span, seed=i * 0.73, legacy=R.legacy)
        f = unit_slide_u(tau, UNIT_FADE_S, span) if R.clean else ease_out(clamp(tau / span))
        plan = _unit_plan(R, cut, i, ut, tlc) if R.clean else None
        g = (plan["dlon"], plan["dlat"]) if plan else (0.0, 0.0)   # 경로 전체를 옮긴다
        x, y = cam.px(lon + dx * (1.0 - f) + g[0], lat + dy * (1.0 - f) + g[1])
        if plan and plan["arc"]:
            arc = plan["arc"] * math.sin(math.pi * f)
            x += arc * plan["nx"]
            y += arc * plan["ny"]
        # 경로 먼지 — legacy(4단 모션) 재현에서만
        dust = []
        if pose["dust"] > 0.02:
            tw0 = ut["w"] * pose["sx"]
            for k in (1, 2, 3):
                tk = tau - 0.10 * k
                if tk <= 0.0:
                    break
                fk = ease_out(clamp(tk / span))
                px_, py_ = cam.px(lon + dx * (1.0 - fk), lat + dy * (1.0 - fk))
                side = (-1 if k % 2 else 1) * tw0 * (0.45 + 0.09 * k)
                dust.append((px_ + side, py_ + 2.0 * S, k))
        wpx = ut["w"] * pose["sx"]
        hpx = ut["h"] * pose["sy"]
        if R.clean:                              # 계획이 라벨을 피한다 — 프레임별 밀기 없음
            nx, ny = 0.0, 0.0
        else:
            box = ((x - wpx / 2) / S - 8, (y - hpx) / S - 8, (x + wpx / 2) / S + 8, y / S + 8)
            _, (nx, ny) = _nudge(box, list(avoid) + [sub_rect])
        x += nx * S
        y += ny * S
        got = composite_unit(img, ut, x, y, pose, dust, R.unit_rot, shadow=(R.legacy and UNIT_SHADOW))
        if got.get("alpha", 1.0) <= 0.02:         # 페이드인 전 — 화면에 그리지 않았다
            continue
        px, py, spr, luma = got["px"], got["py"], got["spr"], got["luma"]
        # 유닛 시인성 실측 — 합성 후 스프라이트 잉크 휘도 vs 배경 휘도
        try:
            box = (max(0, px), max(0, py), min(CW, px + spr.width), min(CH, py + spr.height))
            arr = np.asarray(img.crop(box).convert("RGB"), np.float32) / 255.0
            al = np.asarray(spr.getchannel("A"), np.float32)[:arr.shape[0], :arr.shape[1]] / 255.0
            m = al > 0.72
            if m.any():
                ink = float((arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114)[m].mean())
                prev = R.unit_stats.get(cut["n"]) or {}
                hh = round(spr.height / S, 1)
                R.unit_stats[cut["n"]] = dict(h_px=hh,
                                              h_px_max=max(prev.get("h_px_max", 0.0), hh),
                                              bg=round(luma, 3), ink=round(ink, 3),
                                              delta=round(abs(ink - luma), 3))
        except Exception:                       # noqa: BLE001
            pass
        out_rects.append((f"UNIT{u['asset_id'].split('_')[1].upper()}",
                          (px / S, py / S, (px + spr.width) / S, (py + spr.height) / S)))
        unit_rects.append(out_rects[-1])
        R.unit_luma.setdefault(cut["n"], []).append(round(luma, 3))

    # ---- 비트: 함락 숫자 카운터 · 거점 함락 마크 · 꺼지는 횃불 (1.5~2 초마다 하나)
    for b in cut.get("beats", []):
        kind = b.get("kind")
        if kind == "counter":
            # 카운터는 유닛 뒤에 선다 — 배지가 병력을 가리지 않게 유닛 rect 도 avoid 에 넘긴다
            r = draw_counter(R, img, b, local, list(avoid) + [q[1] for q in unit_rects]
                             + ([(lab_rect)] if (lab_rect and GGT_ON) else []),
                             cut=cut, cam=cam)
        elif kind in ("fall", "out"):
            r = draw_fall(img, cam, b, local)
        else:
            r = None
        if r:
            out_rects.append(r)
    return out_rects


HANDOFF_S = TRANS_S                   # 컷 경계 핸드오프 창 (초) — 이 안에서는 UI 가 이미 켜져 있다


def ui_lead(cut, local: float) -> float:
    """경계 직후 0.34s 는 전환 디졸브가 덮는다 — 헤더·핀 페이드를 미리 끝낸 상태로 그린다.

    (기존: 새 컷 local 0~0.3s 는 헤더·핀·자막이 모두 꺼진 '빈 지도'였다 → 6.5초 빈 화면)
    """
    return HANDOFF_S if (int(cut.get("n", 1)) > 1 and local < HANDOFF_S) else 0.0


def pin_rects(R: Renderer, cut, cam, p, local, hud_top=HUD_TOP, lead=0.0):
    """핀 배너가 놓일 사각형 — 비트 배지가 겹치지 않게 미리 자리를 재둔다."""
    out = []
    pf = 0.0 if GGT_ON else float(cut.get("pins_from", 0.0))
    for tl in R.pins(cut):
        ax, ay = cam.px(*tl["anchor"])
        cx, cy = ax - tl["ox"], ay - tl["oy"]
        r = (cx / S, cy / S, (cx + tl["w"]) / S, (cy + tl["h"]) / S)
        a = 1.0 - smooth((r[3] - HUD_SUB) / 45.0)
        a *= smooth((r[1] - hud_top + 60.0) / 60.0)
        a *= smooth((min(r[0], W - r[2]) + 30.0) / 60.0)
        a *= 1.0 if GGT_ON else (smooth((p + lead) / 0.10) if p < 0.10 and not lead else 1.0)
        a *= smooth((local - pf + lead) / (0.16 if GGT_ON else 0.25))
        if a > 0.25:
            out.append(r)
    return out


def draw_pins(R: Renderer, img, cut, cam, p, local, hud_top=HUD_TOP, lead=0.0):
    pf = 0.0 if GGT_ON else float(cut.get("pins_from", 0.0))   # GGT: 지명은 컷 첫 프레임부터
    tiles = R.pins(cut)
    rects = []
    roles = {q["role"]: q for q in cut["pins"]}
    tgt = roles.get("target") or roles.get("arrival")
    land_p = arrow_window(cut)[1] / max(0.1, float(cut["seconds"]))
    for tl in tiles:
        ax, ay = cam.px(*tl["anchor"])
        cx, cy = ax - tl["ox"], ay - tl["oy"]
        rect = (cx, cy, cx + tl["w"], cy + tl["h"])
        # HUD/가장자리로 들어가면 부드럽게 사라진다
        r1080 = tuple(v / S for v in rect)
        a = 1.0 - smooth((r1080[3] - HUD_SUB) / 45.0)
        a *= smooth((r1080[1] - hud_top + 60.0) / 60.0)
        a *= smooth((min(r1080[0], W - r1080[2]) + 30.0) / 60.0)
        a *= 1.0 if GGT_ON else (smooth((p + lead) / 0.10) if p < 0.10 and not lead else 1.0)
        a *= smooth((local - pf + lead) / (0.16 if GGT_ON else 0.25))
        if a <= 0.02:
            continue
        lit = bool(tgt and tl["pin"] is tgt and p >= land_p)
        timg = tl["img"]
        if lit:
            g = math.exp(-(p - land_p) / 0.10)
            if g > 0.03:
                gl = tl.get("_glow") or V._make_glow(tl)
                img.alpha_composite(V._with_alpha(gl, min(1.0, 1.8 * g)), (int(cx), int(cy)))
        img.alpha_composite(V._with_alpha(timg, a), (int(cx), int(cy)))
        if a > 0.25:
            rects.append((f"PIN-{tl['pin']['label_en']}", r1080))
    return rects


# ==================================================  4c. 오프닝 훅 · 지도 비트 (v2)
OP_GOLD = (255, 206, 110)
OP_CREAM = (238, 232, 216)
ROUTE_LABEL_INK = (248, 241, 227)     # #F8F1E3 — 주황 영토 위에서도 읽히는 크림 화이트
ROUTE_LABEL_STROKE = 4.2              # 먹 스트로크 (기존 3.0 → 4.2, 붉은 땅 위 판독)
CARD_BG = (9, 11, 16, 230)


def _card(lay, rect, radius=16.0):
    d = ImageDraw.Draw(lay)
    x0, y0, x1, y1 = [v * S for v in rect]
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius * S, fill=CARD_BG,
                        outline=(255, 196, 74, 92), width=max(1, int(1.5 * S)))
    d.line([(x0 + 18 * S, y0 + 1), (x1 - 18 * S, y0 + 1)], fill=(255, 232, 190, 110),
           width=max(1, int(1.5 * S)))


def _fit(text, size, path, tracking, maxw, floor=10.0):
    s = size
    while s > floor and BE.measure(text, s, path, tracking)[0] > maxw:
        s -= 1.0
    return s


def _wrap(text, size, path, tracking, maxw):
    words = text.split()
    out, cur = [], ""
    for wd in words:
        cand = (cur + " " + wd).strip()
        if cur and BE.measure(cand, size, path, tracking)[0] > maxw:
            out.append(cur)
            cur = wd
        else:
            cur = cand
    if cur:
        out.append(cur)
    return out


def opening_layer(R: Renderer, cut, avoid=()):
    """0.0초 첫 프레임 훅 — 대결 구도 + 핵심 숫자 배지 + 훅 질문.

    데이터: cut["opening"] = {"left": {"value": "185,000", "label": "ASSYRIA"},
                              "right": {"value": "1", "label": "CITY"},
                              "hook": "WHY ...?", "y": 640, "dur": 2.4}

    2026-11-24 (6차) 지시 ④: 숫자 판이 지도 가운데에서 지명·유닛을 덮었다. 이제 `avoid`
    (헤더·핀·자막)를 받아 **겹치지 않는 상단 슬롯**을 골라 앉히고, 잉크 bbox 로 잘라 캐시한다.
    """
    sig = tuple(tuple(int(round(v / 8.0)) for v in a) for a in avoid)
    key = (cut["n"], sig)
    if key in R.open_cache:
        return R.open_cache[key]
    op = cut["opening"]
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    y = 206.0 if not R.legacy else (float(op.get("y", 636.0)) - 62.0)
    wc, hc = 880.0, 274.0
    x0 = (W - wc) / 2.0
    if R.legacy:                        # 기존: 검은 카드 + 그림자
        sh = Image.new("L", (CW, CH), 0)
        ImageDraw.Draw(sh).rounded_rectangle([x0 * S, (y + 7) * S, (x0 + wc) * S, (y + hc + 9) * S],
                                             radius=18 * S, fill=130)
        shl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        shl.putalpha(sh.filter(ImageFilter.GaussianBlur(11 * S)))
        lay.alpha_composite(shl)
        _card(lay, (x0, y, x0 + wc, y + hc))
    else:                               # 깔끔판: 판 없이 지도 위에 숫자만 직접
        hc = 232.0
    # P0③ 3색 역할 — 왼쪽 수치 = 시안(데이터), 오른쪽 대결값 = 빨강(위험/정정)
    for cell, cx, role in ((op["left"], x0 + 216, "cyan"), (op["right"], x0 + wc - 216, "red")):
        col = ROLE[cell.get("role", role)]
        vsize = _fit(cell["value"], 94.0, CINZEL, 0.02, 296.0, 52.0)
        _, vh, _ = BE.measure(cell["value"], vsize, CINZEL, 0.02)
        ty = y + (44 if R.legacy else 0)
        # 판이 없으면 대비는 스트로크가 만든다 — 숫자 3.6px · 라벨 2.2px
        BE.paste_text(lay, cell["value"], cx, ty, vsize, CINZEL, tracking=0.02,
                      fill=col, stroke=(1.3 if R.legacy else 3.6), shadow=True)
        lsz = _fit(cell["label"], 27.0, MONT, 0.20, 330.0, 16.0)
        BE.paste_text(lay, cell["label"], cx, ty + vh + 28, lsz, MONT, tracking=0.20,
                      fill=OP_CREAM, stroke=(0.8 if R.legacy else 2.2), shadow=True)
        if role == "red":          # 0.0초부터 보이는 빨간 밑줄 — '정정/위험' 제스처
            tw = BE.measure(cell["value"], vsize, CINZEL, 0.02)[0]
            yb = (ty + vh * 1.02) * S
            ImageDraw.Draw(lay).line([((cx - tw / 2) * S, yb), ((cx + tw / 2) * S, yb)],
                                     fill=ROLE["red"] + (210,), width=max(2, int(3.4 * S)))
    BE.paste_text(lay, op.get("vs", "VS"), W / 2, y + (96 if R.legacy else 46), 40.0, CINZEL,
                  tracking=0.12, fill=ROLE["gold"],
                  stroke=(1.0 if R.legacy else 2.6), shadow=True)
    # 2026-11-24 (5차) 지시 ③: 오프닝의 작은 노란 문장(훅 질문)을 **렌더하지 않는다**.
    #   남는 것은 `ASSYRIA · 722 BC` 1줄 헤더 + `46 vs 1` 숫자 + 고정 자막 3층뿐이다.
    #   (JSON 의 opening.hook 은 편집 데이터·메타데이터용으로 남기되 화면에는 얹지 않는다.)
    if R.legacy:                        # 기존: 숫자 카드 아래에 질문
        lines = op.get("hook_lines") or _wrap(op.get("hook", "").upper(), 30.0, MONT, 0.10, 900.0)
        hy = y + hc + 30
        for ln in lines:
            BE.paste_text(lay, ln, W / 2, hy, 30.0, MONT, tracking=0.10, fill=ROLE["gold"],
                          stroke=2.4, shadow=True)
            hy += 40
        top, bot = y, hy
    else:
        top, bot = y, y + int(hc * 0.82)
    if R.legacy:
        R.open_cache[key] = dict(img=lay, pos=(0, 0), rect=(x0, top, x0 + wc, bot))
        return R.open_cache[key]
    # ---- 깔끔판: 잉크 bbox 로 자르고, avoid 와 겹치지 않는 상단 슬롯에 앉힌다
    ab = lay.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox() or (0, 0, CW, CH)
    tile = lay.crop(ab)
    ink = (ab[0] / S, ab[1] / S, ab[2] / S, ab[3] / S)
    h = ink[3] - ink[1]
    slots = (206.0, 372.0, 540.0, 712.0, float(op.get("y", 816.0)))
    band_top = HEADER_Y + 66.0
    best, chosen = None, slots[-1]
    for cy in slots:
        r = (ink[0], cy, ink[2], cy + h)
        if r[1] < band_top or r[3] > SUB_TOP - 30.0:
            continue
        pen = sum(_pen(r, a, 12.0) for a in avoid)
        if pen <= 0.0:
            best, chosen = 0.0, cy
            break
        if best is None or pen < best:
            best, chosen = pen, cy
    R.open_cache[key] = dict(img=tile, pos=(ab[0], int(round(chosen * S))),
                             rect=(ink[0], chosen, ink[2], chosen + h),
                             overlap_px=round(float(best or 0.0), 1))
    return R.open_cache[key]


def opening_rect(R: Renderer, cut, avoid=()) -> tuple:
    """오프닝 숫자 판이 실제로 차지하는 사각형 — 유닛·카운터 avoid 에 넘긴다."""
    if not cut.get("opening"):
        return None
    return tuple(opening_layer(R, cut, avoid)["rect"])


def draw_opening(R: Renderer, img, cut, local, avoid=()):
    op = cut.get("opening")
    if not op:
        return None
    dur = float(op.get("dur", 2.4))
    if local > dur + 0.7:
        return None
    a = 1.0 - smooth(clamp((local - (dur - 0.7)) / 0.7))
    if a <= 0.01:
        return None
    d = opening_layer(R, cut, avoid)
    im = d["img"]
    if a < 0.999:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(im, d["pos"])
    return tuple(d["rect"])


def _pt_rect_dist(x: float, y: float, r) -> float:
    """점(x,y) 에서 축 정렬 사각형 r 까지의 거리 — 사각형 안이면 0."""
    dx = max(r[0] - x, 0.0, x - r[2])
    dy = max(r[1] - y, 0.0, y - r[3])
    return math.hypot(dx, dy)


def territory_border_dist(cam, cut, rect, sample: float = 4.0) -> float:
    """rect(1080 그리드) 에서 **영토 경계선** 까지의 최소 거리(px). 경계가 없으면 9999.

    2026-11-24 (8차) 시트 지적 ②: `40 CITIES FALL` 숫자가 유다 영토 경계선에 맞닿았다.
    경계선은 판에 구워진 픽셀이지만 좌표는 `cut_territories` 의 실제 폴리곤에 있으므로,
    현재 카메라로 투영해 선분을 샘플링하면 프레임마다 정확한 거리를 잰다(폴리곤 1~200점뿐).
    그리고 이 함수 하나를 **자리 고르기와 QC 가 같이 쓴다** — 측정과 배치가 갈라지지 않는다.
    """
    best = 9999.0
    for t in cut_territories(cut):
        if GGT_ON and t["role"] == "rival":
            continue
        for poly in t["rings"]:
            for ring in poly:
                pts = [(x / S, y / S) for x, y in cam.ring(ring)]
                if len(pts) < 2:
                    continue
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    k = max(2, int(math.dist(a, b) / sample) + 1)
                    for i in range(k + 1):
                        u = i / k
                        d = _pt_rect_dist(a[0] + (b[0] - a[0]) * u,
                                          a[1] + (b[1] - a[1]) * u, rect)
                        if d < best:
                            best = d
                            if best <= 0.0:
                                return 0.0
    return best


def _place_center(cy, h, avoid, w=520.0, test=None, margin=0.0, sub_top=None):
    """배지 자리 — 핀/헤더/자막/유닛과 겹치지 않는 세로 슬롯을 고른다.

    `test(rect) -> float` 를 주면(Y 영토 경계 거리) 그 값이 `margin` 이상인 슬롯을 먼저 쓰고,
    없으면 가운데에서 **가로로도** 밀어(좌/우 230·130px) 여백을 찾는다.
    `sub_top` 은 자막 밴드 상단 — GGT 1:1 은 자막이 1452 라 훨씬 아래까지 내려갈 수 있다.
    """
    bottom = (SUB_TOP if sub_top is None else float(sub_top)) - 26.0
    ys = (cy, cy - 172, cy + 172, cy - 330, cy + 330, cy - 92, cy + 92,
          cy - 250, cy + 250, cy - 430, cy + 430, cy + 500, cy + 620, cy - 500)
    xs = (0.0, -230.0, 230.0, -130.0, 130.0) if test else (0.0,)
    best, bestd = None, -1.0
    for dx in xs:
        for cand in ys:
            r = (W / 2 - w / 2 + dx, cand - h / 2, W / 2 + w / 2 + dx, cand + h / 2)
            if r[1] < HUD_TOP + 30 or r[3] > bottom:
                continue
            if any(_pen(r, a, 8.0) > 0.0 for a in avoid):
                continue
            d = test(r) if test else 1e9
            if d >= margin:
                return r
            if d > bestd:
                best, bestd = r, d
    if best is not None:
        return best
    return (W / 2 - w / 2, cy - h / 2, W / 2 + w / 2, cy + h / 2)


def draw_counter(R: Renderer, img, b, local, avoid=(), cut=None, cam=None):
    """함락 숫자 카운트업 — 예: 1 → 46 CITIES FALL (깔끔판: 판 없이 숫자만).

    2026-11-24 (8차): GGT 1:1 에서는 자리를 잡을 때 **영토 경계선과의 거리**를 재서
    `GGT_COUNTER_MARGIN` 이상 떨어진 슬롯을 고른다(필요하면 가로로도 밀린다).
    자리 결정은 컷·비트당 한 번만 하고(`R.counter_slot`) 이후 프레임은 같은 화면 좌표를 쓴다 —
    카메라가 계속 움직여도 숫자가 프레임마다 튀지 않는다.
    """
    t0 = float(b["t"])
    if local < t0:
        return None
    dur = float(b.get("dur", 1.7))
    a = smooth(clamp((local - t0) / 0.18)) * (1.0 - smooth(clamp((local - (t0 + dur)) / 0.28)))
    if a <= 0.02:
        return None
    prog = clamp((local - t0) / max(0.40, dur * 0.72))
    v0, v1 = float(b.get("from", 0.0)), float(b.get("to", 0.0))
    if abs(v1 - v0) < 3:                    # 1~2 같은 작은 값은 롤 없이 최종값
        num = format(int(round(v1)), ",")
    else:
        num = format(int(round(v0 + (v1 - v0) * ease_out(prog))), ",")
    label = b.get("label", "")
    nsz = _fit(num, (104.0 if GGT_ON else 86.0), CINZEL, 0.02, 300.0, 44.0)
    _, nh, _ = BE.measure(num, nsz, CINZEL, 0.02)
    lsz = _fit(label, 25.0, MONT, 0.18, 430.0, 15.0) if label else 0.0
    _, lh, _ = BE.measure(label, lsz, MONT, 0.18) if label else (0, 0, None)
    h = nh + (lh + 26 if label else 0) + (54 if R.legacy else 8)
    w = max(360.0, BE.measure(num, nsz, CINZEL, 0.02)[0] + 120.0,
            (BE.measure(label, lsz, MONT, 0.18)[0] + 96.0) if label else 0.0)
    cy0 = float(b.get("y", 1010.0))
    slot_key = None
    rect = None
    if GGT_ON and cut is not None and cam is not None:
        slot_key = (int(cut["n"]), round(t0, 3))
        rect = R.counter_slot.get(slot_key)
        if rect is None:
            rect = _place_center(cy0, h, avoid, w,
                                 test=lambda r: territory_border_dist(cam, cut, r),
                                 margin=GGT_COUNTER_MARGIN,
                                 sub_top=R.subs[cut["n"]].top)
            R.counter_slot[slot_key] = rect
    if rect is None:
        rect = _place_center(cy0, h, avoid, w)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    cx = (rect[0] + rect[2]) / 2
    if R.legacy:
        _card(lay, rect, radius=14.0)
        pad_t, st_n, st_l = 22.0, 1.2, 0.8
    else:                                # 깔끔판: 판 없이 숫자·라벨만 지도 위에
        pad_t, st_n, st_l = 6.0, 3.8, 2.2
    BE.paste_text(lay, num, cx, rect[1] + pad_t, nsz, CINZEL, tracking=0.02,
                  fill=((255, 255, 255) if GGT_ON else ROLE["cyan"]), stroke=st_n,
                  shadow=True)                                      # P0③ 수치 = 시안
    if label:
        BE.paste_text(lay, label, cx, rect[1] + pad_t + nh + (26 if GGT_ON else 20), lsz,
                      MONT, tracking=0.18, fill=OP_CREAM, stroke=st_l, shadow=True)
        # 카운트업 진행 밑줄 — 숫자가 멈춘 뒤에도 '채워지는' 시간이 보인다
        if GGT_ON:                       # ④ GGT 1:1 — HUD 미터 바 없이 숫자만 (지도가 주인공)
            if a < 0.999:
                lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
            img.alpha_composite(lay)
            return ("BADGE", rect)
        d = ImageDraw.Draw(lay)
        if R.legacy:
            xL, yl, span_w, al = rect[0] + 30, (rect[3] - 16), rect[2] - rect[0] - 60, 130
        else:                            # 판이 없으니 숫자 잉크 폭에 맞춘 얇은 미터
            xL, yl = cx - BE.measure(num, nsz, CINZEL, 0.02)[0] / 2, rect[1] + pad_t + nh + 7
            span_w, al = BE.measure(num, nsz, CINZEL, 0.02)[0], 190
        d.line([(xL * S, yl * S), ((xL + span_w * prog) * S, yl * S)],
               fill=(6, 9, 13, 210) if not R.legacy else ROLE["cyan"] + (130,),
               width=max(2, int((5.4 if not R.legacy else 2.0) * S)))
        if not R.legacy:
            d.line([(xL * S, yl * S), ((xL + span_w * prog) * S, yl * S)],
                   fill=ROLE["cyan"] + (al,), width=max(1, int(2.4 * S)))
    if a < 0.999:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay)
    return ("BADGE", rect)


def draw_fall(img, cam, b, local):
    """거점 함락 마크 — X · 붉은 링 · 연기(또는 꺼지는 횃불).

    `b["x"]=False` 면 **X 를 그리지 않는다**(링·불꽃·연기만). 2026-11-24 (6차) 지시 ⑦:
    붉은 X/NOT 는 '함락되지 않았다'는 뜻으로 읽히므로 이미 함락된 도시(사마리아·라기스) 위에는
    쓰지 않고, 예루살렘(함락 실패 = NOT IN THE RECORD)에만 남긴다.
    """
    t0 = float(b["t"])
    p = local - t0
    if p < 0:
        return None
    x, y = cam.px(b["lon"], b["lat"])
    kind = b.get("kind", "fall")
    sharp = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    d = ImageDraw.Draw(sharp)
    if kind == "fall":
        u = clamp(p / 0.55)
        rr = (34 + 80 * ease_out(u)) * S
        al = int(155 * (1 - u) ** 1.2)
        if al > 2:
            d.ellipse([x - rr, y - rr * 0.9, x + rr, y + rr * 0.9],
                      outline=ROLE["red"] + (al,), width=max(2, int(3.2 * S)))
        if not b.get("x", True):          # X 없이 함락을 알린다 — 링 2겹 + 글로우로 세기를 보강
            g = clamp(1.0 - p / 0.9)
            for k, (ks, ka) in enumerate(((1.0, 1.0), (0.62, 0.55))):
                rrk = rr * ks
                alk = int(al * ka * 1.15)
                if alk > 2:
                    d.ellipse([x - rrk, y - rrk * 0.9, x + rrk, y + rrk * 0.9],
                              outline=ROLE["red"] + (alk,), width=max(2, int(4.6 * S)))
            if g > 0.03:
                gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
                ImageDraw.Draw(gl).ellipse([x - rr, y - rr * 0.9, x + rr, y + rr * 0.9],
                                           outline=ROLE["red"] + (int(120 * g),), width=int(9 * S))
                sharp.alpha_composite(gl.filter(ImageFilter.GaussianBlur(4 * S)))
        ux = clamp((p - 0.05) / 0.30) if b.get("x", True) else 0.0
        if ux > 0:
            L = 46 * S * ease_out(ux)
            for sgn in (1, -1):
                d.line([(x - L, y - L * sgn), (x + L, y + L * sgn)],
                       fill=(10, 7, 7, 225), width=int(9.5 * S))
                d.line([(x - L, y - L * sgn), (x + L, y + L * sgn)],
                       fill=ROLE["red"] + (245,), width=int(4.0 * S))
        # 함락 불꽃 — X 아래에서 잠깐 타오르는 잉걸 (0.25~1.1 s)
        fl = clamp((p - 0.22) / 0.90)
        if 0.0 < fl < 1.0:
            for i in range(3):
                ph = 0.5 + 0.5 * math.sin(2 * math.pi * (p * 3.1 + i * 0.33))
                fx_ = x + (i - 1) * 12 * S
                fy_ = y + 16 * S - (6 + 10 * ph) * S
                r = (5 + 5 * ph) * S * (1 - fl * 0.5)
                al = int(210 * (1 - fl) ** 1.2 * (0.6 + 0.4 * ph))
                d.ellipse([fx_ - r, fy_ - r * 1.3, fx_ + r, fy_ + r * 1.3],
                          fill=(255, 158, 74, al))
    elif kind == "out":
        u = clamp(p / 0.65)
        al = int(215 * (1 - u) ** 1.5)
        if al > 2:
            rr = (14 + 8 * u) * S
            d.ellipse([x - rr * 2.6, y - rr * 2.6, x + rr * 2.6, y + rr * 2.6],
                      fill=(255, 150, 70, int(al * 0.20)))
            d.ellipse([x - rr * 1.5, y - rr * 1.7, x + rr * 1.5, y + rr * 1.5],
                      fill=(255, 176, 88, int(al * 0.45)))
            d.ellipse([x - rr * 0.55, y - rr * 1.9, x + rr * 0.55, y + rr * 0.55],
                      fill=(255, 236, 176, al))
    smoke = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    ds = ImageDraw.Draw(smoke)
    for i in range(3):
        ph = p - (0.18 if kind == "fall" else 0.30) - i * 0.30
        if ph <= 0:
            continue
        u = clamp(ph / 1.6)
        sy = y - (16 + 96 * ease_out(u)) * S
        sx = x + (i - 1) * 13 * S + math.sin(ph * 2.0 + i) * 7 * S
        r = (15 + 27 * u) * S
        ds.ellipse([sx - r, sy - r * 0.9, sx + r, sy + r * 0.9],
                   fill=(62, 58, 55, int(100 * (1 - u) ** 1.4)))
    img.alpha_composite(smoke.filter(ImageFilter.GaussianBlur(5 * S)))
    img.alpha_composite(sharp)
    return ("MARK", (x / S - 74, y / S - 74, x / S + 74, y / S + 74))


def _zoom(img: Image.Image, k: float) -> Image.Image:
    if abs(k - 1.0) < 1e-3:
        return img
    w, h = img.size
    bw, bh = w / k, h / k
    x0, y0 = (w - bw) / 2.0, (h - bh) / 2.0
    return img.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh))


# ==============================================  6b. P0 후처리 — 블룸 · 비네트 · 바다 그레이딩
#  블룸은 '전체 화면 번짐'이 아니라 **얇고 밝은 구조**(국경선·경로·숫자·아이콘 잉크)만
#  뽑아 1패스로 번지게 한다 — 큰 밝은 면(사막·하늘)은 마스크에서 빠져 네온 번짐이 없다.

def _box1d(a: np.ndarray, r: int, axis: int) -> np.ndarray:
    if r < 1:
        return a
    k = 2 * r + 1
    n = a.shape[axis]
    pad = [(r, r) if i == axis else (0, 0) for i in range(a.ndim)]
    ap = np.pad(a, pad, mode="edge")
    cs = np.cumsum(ap, axis=axis, dtype=np.float32)
    zs = list(cs.shape)
    zs[axis] = 1
    cs = np.concatenate([np.zeros(zs, np.float32), cs], axis=axis)
    hi = np.take(cs, np.arange(k, k + n), axis=axis)
    lo = np.take(cs, np.arange(0, n), axis=axis)
    return (hi - lo) / float(k)


def _blur2(a: np.ndarray, r: int) -> np.ndarray:
    """박스 2패스 ≈ 가우시안 (float32, 채널 임의)."""
    if r < 1:
        return a
    b = _box1d(_box1d(a, r, 1), r, 0)
    return _box1d(_box1d(b, r, 1), r, 0)


_POST: dict = {}


def _post_fields():
    """비네트(uint8)·블룸 제외 가중치(1/3 해상도) — 한 번만 만든다."""
    if _POST:
        return _POST
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    nx = (xx - CW * 0.5) / (CW * 0.5)
    ny = (yy - CH * 0.5) / (CH * 0.5)
    rr = np.sqrt(nx * nx * 0.88 + ny * ny)
    vig = np.clip(1.0 - VIG * np.power(np.clip(rr, 0.0, 1.6), 2.3), 0.80, 1.0)
    y1080 = yy / S

    def band(a, b, ramp):
        lo = np.clip((a - y1080) / ramp, 0.0, 1.0)
        hi = np.clip((y1080 - b) / ramp, 0.0, 1.0)
        return np.clip(lo + hi, 0.0, 1.0)

    ex = band(BAND_BLOOM_OFF[0], BAND_BLOOM_OFF[1], 14.0) * band(SAFE_Y, 1e5, 20.0)
    sw, sh = CW // 3, CH // 3
    ex3 = np.asarray(Image.fromarray(ex.astype(np.float32), "F").resize((sw, sh), Image.BILINEAR),
                     np.float32)[..., None]
    vig8 = Image.fromarray((vig[..., None] * np.ones(3, np.float32) * 255).astype(np.uint8), "RGB")
    _POST.update(vig8=vig8, ex3=ex3.astype(np.float32))
    return _POST


def _bloom_small(arr8: np.ndarray) -> np.ndarray:
    """1/3 해상도 블룸 — 얇고 밝은 구조만 뽑아 블러 (float32, 작은 판)."""
    sw, sh = CW // 3, CH // 3
    sm = np.asarray(Image.fromarray(arr8, "RGB").resize((sw, sh), Image.BILINEAR),
                    np.float32) / 255.0
    L = sm[..., 0] * 0.299 + sm[..., 1] * 0.587 + sm[..., 2] * 0.114
    hi = np.clip(L - _blur2(L, B_BLUR1), 0.0, 1.0)
    m = np.clip((hi - B_THRESH) / max(1e-6, B_KNEE), 0.0, 1.0)
    src = sm * m[..., None]
    out = np.empty((sh, sw, 3), np.float32)
    for i in range(3):
        out[..., i] = _blur2(src[..., i], B_BLUR2)
    return out


def post_process(img: Image.Image, bloom: bool = True, strength: float | None = None,
                 vig: float | None = None) -> Image.Image:
    """P0 ① — 약한 블룸 1패스(screen) + 가장자리 소프트 비네트(multiply).

    합성·곱셈 모두 8bit `ImageChops` 로 처리해 프레임당 비용을 0.1 초 안으로 묶는다.
    GGT 1:1 모드는 `strength=GGT_BLOOM` · `vig=GGT_VIG` 로 번짐·어둡기를 최소화한다.
    """
    im = img.convert("RGB")
    f = _post_fields()
    if bloom:
        k_strength = BLOOM_STRENGTH if strength is None else strength
        g = _bloom_small(np.asarray(im)) * f["ex3"] * k_strength
        g8 = Image.fromarray((np.clip(g, 0.0, 1.0) * 255).astype(np.uint8), "RGB") \
            .resize((CW, CH), Image.BILINEAR)
        im = ImageChops.screen(im, g8)
    out = ImageChops.multiply(im, f["vig8"])
    if vig is not None and VIG > 1e-6:            # 비네트 강도만 따로 조절 (0 = 끔)
        out = Image.blend(im, out, clamp(vig / VIG))
    return out


def _sea_land_stats(pil: Image.Image) -> dict:
    """판(또는 프레임) 한 장의 바다/육지 luma·색·클리핑 통계 — P0② 실측의 단일 잣대."""
    a = np.asarray(pil.convert("RGB"), np.float32) / 255.0
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    water = ((b - r) > 0.035) & (b > g)
    L = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
    lw = float(L[water].mean()) if water.any() else 0.0
    ll = float(L[~water].mean()) if (~water).any() else 0.0
    sea = (a[water].mean(0) * 255.0) if water.any() else None
    return dict(water_frac=round(float(water.mean()), 3),
                sea_luma=round(lw, 3), land_luma=round(ll, 3),
                sep=round(abs(ll - lw), 3),
                sea_rgb=[int(v) for v in sea.round()] if sea is not None else None,
                sea_hex=("#%02X%02X%02X" % tuple(int(v) for v in sea.round()))
                if sea is not None else None,
                sea_dist=(round(float(np.linalg.norm(sea - np.array(SEA_TARGET, np.float32))), 1)
                          if sea is not None else None),
                clip_hi=round(float((L > 0.97).mean()), 5),
                clip_lo=round(float((L < 0.015).mean()), 5),
                sat=round(float((a.max(-1) - a.min(-1)).mean()), 4))


def sea_land_grade(img: Image.Image, strength: float = 1.0) -> Image.Image:
    """P0 ② — 바다를 `#00394D` 계열로 누르고 육지 채도를 낮춰 지형·국경 분리를 올린다.

    물 마스크는 판 색의 성질(b>g>r)에서 직접 뽑는다 — 좌표·JSON 수정 없이 모든 편에 적용.
    마스크는 1/3 해상도에서 만들어 올린다(해안 경계는 원래 부드럽고, 판당 한 번만 돈다).

    2026-11-24 (5차): 판이 3159×5616 이라 float32 3채널을 통째로 만들면 213 MB × 여러 개 —
    1.45 GB 컨테이너에서 OOM. **512행 스트립**으로 같은 식을 돌린다(결과 픽셀 동일).
    """
    if strength <= 0.0:
        return img
    rgb = img.convert("RGB")
    w, h = rgb.size
    sw, sh = max(8, w // 3), max(8, h // 3)
    sm = np.asarray(rgb.resize((sw, sh), Image.BILINEAR), np.float32) / 255.0
    ws = np.clip(((sm[..., 2] - sm[..., 0]) - 0.040) / 0.045, 0.0, 1.0) * \
        np.clip((sm[..., 2] - sm[..., 1]) / 0.030, 0.0, 1.0)
    ws = np.clip(_blur2(ws.astype(np.float32), 2), 0.0, 1.0)
    water = np.asarray(Image.fromarray(ws, "F").resize((w, h), Image.BILINEAR), np.float32)
    tgt = np.array(SEA_TARGET, np.float32) / 255.0
    src = np.asarray(rgb, np.uint8)
    out = np.empty((h, w, 3), np.uint8)
    for y0 in range(0, h, 512):
        y1 = min(h, y0 + 512)
        a = src[y0:y1].astype(np.float32) / 255.0
        k = (SEA_K * water[y0:y1] * strength)[..., None]
        a *= (1.0 - k)
        a += tgt * k
        dk = (LAND_DESAT * (1.0 - water[y0:y1]) * strength)[..., None]
        L = a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114
        a += (L[..., None] - a) * dk
        out[y0:y1] = (np.clip(a, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    del water
    return Image.fromarray(out, "RGB")


# ==============================================  6c. 영토 채색 — 실제 역사 폴리곤 (GGT 시그니처)
#  2026-11-24 사용자 지시: 민둥 사막 지도로는 GGT 느낌이 안 난다 — **누구 땅인지** 한눈에.
#  · 소스: Cliopatria v0.21 (Seshat) CC BY 4.0 — 연도 행(row-dated) 폴리곤.
#    런타임에는 0.9 MB 추출본(`data/cliopatria/levant_bc.geojson`)만 읽는다.
#  · 채색은 '칠하기'가 아니라 **명암 보존 틴트**(base 0.42 + tint 0.58, 알파 0.5)라
#    산맥·와디 결이 살아 있고, 경계는 먹 케이싱 + 발광선 2겹으로 지도 위에 뜬다.
#  · 판에 **한 번만** 굽는다(프레임마다 X) — 카메라 워프가 그대로 데리고 간다.
TERRITORY_FILE = HERE / "data" / "cliopatria" / "levant_bc.geojson"
# 이름 → 역할. 새 시대 편이 늘어도 여기 한 줄씩만 추가하면 된다.
TERRITORY_AUTO = (
    (r"assyri", "empire"),
    (r"^kingdom of judah$", "judah"),
    (r"^kingdom of israel$", "israel"),
    (r"^philistia$", "rival"),
)
TERRITORY_STYLE = {
    # role      채색(RGB)        알파   경계선            발광
    "empire": dict(fill=(232, 84, 52), alpha=0.50, line=(255, 146, 96), glow=(255, 116, 62)),
    "judah": dict(fill=(46, 206, 232), alpha=0.44, line=(146, 240, 252), glow=(60, 208, 245)),
    "israel": dict(fill=(255, 198, 84), alpha=0.42, line=(255, 232, 152), glow=(255, 196, 84)),
    "rival": dict(fill=(178, 168, 152), alpha=0.30, line=(226, 218, 200), glow=(210, 200, 180)),
}
ISRAEL_FALL_YEAR = -720               # 사마리아 함락(BC 722/720) 이후 북왕국은 지도에서 사라진다
_CLIO: dict = {}


def cliopatria() -> list:
    """추출본을 한 번만 읽는다 (0.9 MB · 187 features)."""
    if "feats" not in _CLIO:
        _CLIO["feats"] = json.loads(TERRITORY_FILE.read_text(encoding="utf-8"))["features"]
    return _CLIO["feats"]


def _terr_role(name: str) -> str | None:
    low = name.lower()
    for pat, role in TERRITORY_AUTO:
        if re.search(pat, low):
            return role
    return None


def cut_territories(cut) -> list:
    """컷의 영토 목록 — JSON `territories` 가 있으면 그대로, 없으면 이름 규칙으로 자동.

    반환: [{"role": "empire", "name": "Neo-Assyrian Empire", "geoms": [rings...]}, ...]
    """
    year = int(cut.get("year_num", 0))
    want = cut.get("territories")
    out = []
    for f in cliopatria():
        pr = f["properties"]
        if not (pr["FromYear"] <= year <= pr["ToYear"]):
            continue
        role = _terr_role(pr["Name"])
        if role is None:
            continue
        if role == "israel" and year >= ISRAEL_FALL_YEAR:
            continue                      # 함락 이후 — 이름만 남은 땅은 칠하지 않는다
        if want:
            names = {w["polity"] for w in want if w.get("polity")}
            if pr["Name"] not in names:
                continue
            role = next((w.get("role") or role for w in want if w.get("polity") == pr["Name"]), role)
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        rings = [[[tuple(c[:2]) for c in ring] for ring in poly if len(ring) >= 4] for poly in polys]
        out.append(dict(role=role, name=pr["Name"], rings=[r for r in rings if r],
                        area=pr.get("Area", 0.0)))
    # 큰 땅을 먼저 칠한다 — 작은 왕국 선이 제국 선에 먹히지 않게
    out.sort(key=lambda t: -float(t["area"] or 0.0))
    return out


def bake_territory(img: Image.Image, cam, cut) -> tuple[Image.Image, dict]:
    """판 위에 영토 채색 + 발광 경계를 굽는다. 반환 (img, stats).

    판이 3159×5616 이라 float32 3채널로 통째 계산하면 순간 600 MB — 1.5 GB 컨테이너에서
    OOM 이 났다. 여기서는 **uint8/uint16 정수 연산 + 512행 스트립**으로 같은 결과를 만든다.
    """
    terrs = cut_territories(cut)
    if not terrs:
        return img, dict(present=False, count=0)
    w, h = img.size
    mh, mw = max(64, h // 2), max(64, w // 2)
    stats = []
    glow_lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    line_lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dg = ImageDraw.Draw(glow_lay)
    dl = ImageDraw.Draw(line_lay)
    cur = np.asarray(img.convert("RGB"), np.uint8)

    def masked_tint(src, k8, tint, wt, y0, y1):
        """명암 보존 틴트 — colorize = src*(1-wt) + tint*wt, 알파 k.

        GGT 1:1 은 역할별 `wt` 를 줘서 채색이 판을 덮지 않으면서도 색이 살아 있게 한다.
        """
        a = src[y0:y1].astype(np.uint16)
        if not GGT_ON:                       # 기존 마감은 픽셀 단위로 그대로 둔다
            col = (a * 107 + tint.astype(np.uint16) * 148) >> 8
        else:
            wt8 = int(round(256 * float(wt)))
            wb = 256 - wt8
            col = (a * wb + tint.astype(np.uint16) * wt8) >> 8
        k = k8[y0:y1][..., None].astype(np.uint16)
        o = (a * (255 - k) + col * k + 127) // 255
        return np.clip(o, 0, 255).astype(np.uint8)

    for t in terrs:                                  # ① 채색 (명암 보존 틴트)
        if GGT_ON and t["role"] == "rival":
            continue                                  # GGT 1:1: 주변 소국 외곽선은 지도에서 뺀다
        st = (GGT_TERRITORY_STYLE if GGT_ON else TERRITORY_STYLE)[t["role"]]
        wt = float(st.get("wt", 0.58))
        m = Image.new("L", (mw, mh), 0)
        dm = ImageDraw.Draw(m)
        ink = 0
        for poly in t["rings"]:
            for ri, ring in enumerate(poly):
                pts = [(x * mw / w, y * mh / h) for x, y in cam.ring(ring)]
                if len(pts) < 3:
                    continue
                dm.polygon(pts, fill=(255 if ri == 0 else 0))
                ink += len(pts)
        mfull = (m.filter(ImageFilter.GaussianBlur(1.6)) if GGT_ON else m).resize((w, h), Image.BILINEAR)
        m8 = np.asarray(mfull, np.uint8)
        if m8.max() <= 2:
            continue
        k8 = ((m8.astype(np.uint16) * int(round(st["alpha"] * 255))) >> 8).astype(np.uint8)
        tint = np.array(st["fill"], np.uint16)
        out = np.empty_like(cur)
        for y0 in range(0, h, 512):
            out[y0:y0 + 512] = masked_tint(cur, k8, tint, wt, y0, min(h, y0 + 512))
        cur = out
        frac = float((m8 > 128).mean())
        mfull.close()
        # ② 경계 — 먹 케이싱(분리) → 밝은 선 → 발광
        for poly in t["rings"]:
            for ring in poly:
                pts = cam.ring(ring)
                if len(pts) < 3:
                    continue
                pts.append(pts[0])
                # ④ GGT 1:1 — 영토 경계를 더 굵고 쨕하게 (실제 GGT 의 불투명 채색 경계)
                gk = 1.25 if GGT_ON else 1.0
                dg.line(pts, fill=st["glow"] + ((150 if GGT_ON else 128),),
                        width=max(2, int(10.0 * S * gk)), joint="curve")
                dl.line(pts, fill=(8, 10, 14, (190 if GGT_ON else 168)),
                        width=max(2, int(7.0 * S * gk)), joint="curve")
                dl.line(pts, fill=st["line"] + (246,), width=max(1, int(3.4 * S * gk)),
                        joint="curve")
        stats.append(dict(role=t["role"], polity=t["name"], fill_frac=round(frac, 4),
                          rings=sum(len(p) for p in t["rings"]), pts=ink,
                          fill_hex="#%02X%02X%02X" % st["fill"],
                          line_hex="#%02X%02X%02X" % st["line"]))
    if not stats:
        return img, dict(present=False, count=0)
    out = Image.fromarray(cur, "RGB").convert("RGBA")
    del cur
    # 발광은 1/2 해상도에서 번지게 하고 screen 합성 (네온 금지 — 선만 살짝 뜬다)
    g2 = glow_lay.resize((mw, mh), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5.0 * S / 2))
    g2 = g2.resize((w, h), Image.BILINEAR)
    out.alpha_composite(ImageChops.screen(out, g2))
    g2.close()
    glow_lay.close()
    out.alpha_composite(line_lay)
    line_lay.close()
    return out, dict(present=True, count=len(stats), items=stats,
                     fill_frac=round(sum(s["fill_frac"] for s in stats), 4),
                     area_km2=round(sum(float(t["area"] or 0) for t in terrs)))


def compose(R: Renderer, cut, tlc, t_abs, bare=False):
    """UI 얹기 전후의 장면 — P0 후처리(블룸·비네트)는 frame() 에서 한 번만 건다."""
    local = t_abs - tlc["t0"]
    dur = float(cut["seconds"])
    p = clamp(local / dur)
    img, cam, vig_units = make_scene(R, cut, tlc, t_abs, local)
    qc = dict(tag=cut["n"], t=round(t_abs, 3), rects=[], bad=[], band=0.0,
              sub=(0.0, 0.0, 0.0, 0.0), bottom_delta=0)
    # 하단 밴드 원본 (UI 를 얹기 전)
    band0 = np.asarray(img.crop((0, int(SAFE_Y * S), CW, CH)).convert("RGB"))
    scene_only = img.copy()

    if not bare:
        route_rects = []
        lead = ui_lead(cut, local)
        prects = pin_rects(R, cut, cam, p, local, lead=lead) if cut["scene"] == "map" else []
        sub0 = R.subs[cut["n"]].rect
        avoid_extra = [R.header(cut)["box"]]
        op_rect = None
        if cut.get("opening"):
            # 오프닝 숫자 판은 핀·헤더·자막이 비어 있는 슬롯에 앉는다 (지명·자막 위 금지)
            op_rect = opening_layer(R, cut, [avoid_extra[0], sub0] + prects)["rect"]
        if op_rect and local < float(cut["opening"].get("dur", 2.4)) + 0.1:
            avoid_extra.append(op_rect)
        if cut["scene"] == "map":
            route_rects = draw_map_extras(R, img, cut, cam, tlc, local, p,
                                          avoid=prects + avoid_extra)
        fx_rects = []
        if cut["scene"] == "vignette":
            avoid = [R.subs[cut["n"]].rect, R.header(cut)["box"]] + \
                    [r for _, r in (vig_units or [])]
            for item in cut.get("fx", []):
                tt = clamp((p - item["from"]) / max(1e-6, item["to"] - item["from"]))
                if tt > 0.001:
                    img = apply_fx(img, item, tt, avoid=avoid)
        # ---- 헤더
        hd = R.header(cut)
        # 제목은 컷 안에서 스스로 켜지고 꺼진다 — 디졸브 구간에서 두 컷의 제목이 겹치지 않게.
        # (cut 1 은 0.0초 첫 프레임부터 제목이 있어야 한다 — 훅)
        if cut.get("opening") and local < 0.30:
            ha = 1.0
        else:
            ha = smooth(clamp((local + lead) / 0.22))
        ha *= 1.0 - smooth(clamp((local - (dur - 0.30)) / 0.30))
        img.alpha_composite(V._with_alpha(hd["img"], ha), (hd["x"], int(hd["y"])))
        hdr_rects = [(f"HEADER{i + 1}", tuple(v for v in r))
                     for i, r in enumerate(hd["rects"])]
        # ---- 여운 글로우 (컷 끝 tail — 정지 대신 미세 호흡)
        tail0 = dur - tlc["tail"]
        if local >= tail0 - 0.04:
            u = clamp((local - tail0) / max(0.12, tlc["tail"]))
            g = 0.55 + 0.45 * math.sin(2 * math.pi * (local - tail0) / 1.15)
            R.glow_paste(img, (0.35 + 0.45 * u * (0.5 + 0.5 * g)) * (0.45 if GGT_ON else 1.0))
        # ---- 핀 배너 (지도)
        pin_rects_ = draw_pins(R, img, cut, cam, p, local, lead=lead) if cut["scene"] == "map" else []
        # ---- ② GGT 1:1 — 0~3초 큰 훅 텍스트 (상단 고정 헤더 대신, 3.05s 뒤 완전 소멸)
        hook_rect = draw_ggt_hook(R, img, cut, local, prects) if GGT_ON else None
        # ---- 오프닝 훅 (0.0초 첫 프레임 — 대결 숫자 + 훅 질문)
        op_rect = draw_opening(R, img, cut, local, [avoid_extra[0], sub0] + prects)
        # ---- 자막 (한 줄 카라오케 · 현재 구문 1개만)
        sub = R.subs[cut["n"]]
        sa = 1.0 - smooth(clamp((local - (dur - 0.26)) / 0.24))
        srect = sub.draw(img, local, sa)
        # ---- QC: 요소 교차 + 하단 침범 (화살표·링은 선 그래픽 — 라벨과의 교차에서 제외)
        hard = hdr_rects + pin_rects_
        if op_rect:
            hard.append(("OPENING", op_rect))
        if hook_rect:
            hard.append(("HOOK", hook_rect))
        if cut["scene"] == "vignette":
            hard += [(f"UNIT-{a}", r) for a, r in (vig_units or [])]
        # 지도 컷의 유닛도 '글자 층'과 같이 교차 검사한다 (2026-11-24 크기 상향)
        hard += [(t, r) for t, r in route_rects if t.startswith("UNIT")]
        # 2026-11-24 (6차): 유닛이 낀 교차는 **10px 여유**까지 위반으로 센다(밟지 않게),
        #   지명·경로 라벨·배지끼리의 교차는 2px 창 그대로.
        def _hit(a, b, ta, tb):
            clear = UNIT_CLEAR if (ta.startswith("UNIT") or tb.startswith("UNIT")) else 2.0
            return _pen(a, b, clear) > 0.0 if clear > 2.0 else _ov(a, b, 2.0)
        if srect[2] > srect[0]:
            for ta, a in hard:
                if _hit(a, srect, ta, "SUB"):
                    qc["bad"].append([ta, "SUB"])
            for i in range(len(hard)):
                for j in range(i + 1, len(hard)):
                    if _hit(hard[i][1], hard[j][1], hard[i][0], hard[j][0]):
                        qc["bad"].append([hard[i][0], hard[j][0]])
            # 유닛 ↔ 경로 라벨·경로선·배지·포위 링도 같은 잣대로 본다
            for ua, ur in [(t, r) for t, r in route_rects if t.startswith("UNIT")]:
                for tb, br in route_rects:
                    if tb == ua or tb.startswith("UNIT") or tb in ("ROUTE", "SIEGE"):
                        continue
                    if _pen(ur, br, UNIT_CLEAR) > 0.0:
                        qc["bad"].append([ua, tb])
        # 자막 동시 2구문 = FAIL (하드 스왑 규칙의 실행 증거)
        if len(sub.chunks_drawn(local)) > 1:
            qc["bad"].append(["SUB", "SUB-2CHUNK"])
        # GGT 1:1 게이트 — 카운터가 영토 경계선을 밟지 않는지 (자리와 같은 함수로 잰다)
        if GGT_ON and cut["scene"] == "map":
            for ta, ar in route_rects:
                if ta != "BADGE":
                    continue
                d = territory_border_dist(cam, cut, ar)
                k = int(cut["n"])
                R.counter_border[k] = round(min(R.counter_border.get(k, 1e9), d), 1)
                if d < 1.0:
                    qc["bad"].append(["BADGE", "TERRITORY-BORDER"])
        # GGT 1:1 게이트 — 큰 지명(56px)과 경로 라벨·유닛이 실제로 겹치는지 (모드 전용 추가 검사)
        if GGT_ON:
            rl = [r for t, r in route_rects if t == "ROUTE-LABEL"]
            for r in rl:
                for tp, pr in pin_rects_:
                    if _ov(r, pr, 3.0):
                        qc["bad"].append(["ROUTE-LABEL", tp])
                if srect[2] > srect[0] and _ov(r, srect, 2.0):
                    qc["bad"].append(["ROUTE-LABEL", "SUB"])
        texts = hard + [(t, r) for t, r in route_rects if not t.startswith("UNIT")]
        # 배지·스탬프는 지명·헤더·자막을 덮지 않는다 (2026-11-24 6차 — 함락 X 오배치)
        pin_like = [(t, r) for t, r in texts if t.startswith("PIN-") or t.startswith("HEADER")]
        for ta, a in [(t, r) for t, r in texts if t in ("BADGE", "STRIKE")]:
            for tb, b in pin_like:
                if _ov(a, b, 2.0):
                    qc["bad"].append([ta, tb])
            if srect[2] > srect[0] and _ov(a, srect, 2.0):
                qc["bad"].append([ta, "SUB"])
        qc["rects"] = [[t, [round(v, 1) for v in r]] for t, r in texts]
        qc["sub"] = srect
        qc["sub_a"] = round(float(getattr(sub, "last_alpha", 1.0)), 3)
        below = [t for t, r in texts if r[3] > SAFE_Y] + \
                (["SUB"] if srect[3] > SAFE_Y else [])
        qc["below"] = below
        band1 = np.asarray(img.crop((0, int(SAFE_Y * S), CW, CH)).convert("RGB"))
        qc["bottom_delta"] = int(np.abs(band1.astype(np.int16) - band0.astype(np.int16)).max())
    out = img.convert("RGB")
    # ---- 컷→컷 연속 흐름 (줌 스루 + 크로스디졸브) — 카메라가 뚝 끊기지 않는다
    nxt = R.cut_after(cut["n"]) if not bare else None
    if nxt is not None and local > dur - TRANS_S:
        u = smooth(clamp((local - (dur - TRANS_S)) / TRANS_S))
        key = nxt["n"]
        if key not in R.trans_cache:
            # 2026-11-24 (깔끔판) 전환 핸드오프: 다음 컷의 0프레임은 핀이 아직 뜨기 전
            # (pins_from 페이드 · 헤더 페이드 · 자막 첫 단어 전)이라 '빈 지도'가 디졸브에
            # 섞여 들어왔다(6.5초 빈 화면). 다음 컷이 **정착한 첫 순간**을 넘겨받는다.
            hand = max(0.26, float(nxt.get("pins_from", 0.0)) + 0.24)
            R.trans_cache[key] = compose(R, nxt, R.tlby[key],
                                        R.tlby[key]["t0"] + hand)[0].convert("RGB")
        b = R.trans_cache[key]
        out = Image.blend(_zoom(out, 1.0 + 0.045 * u), _zoom(b, 1.045 - 0.045 * u), u)
    # ---- 전역 페이드 (라스트 0.45 s)
    total = R.tl["total"]
    if t_abs > total - 0.50:
        k = smooth((total - t_abs) / 0.50)
        out = Image.fromarray((np.asarray(out).astype(np.float32) * k).astype(np.uint8))
    return out, qc, scene_only.convert("RGB"), p


def frame(R: Renderer, cut, tlc, t_abs, bare=False):
    """합성 → P0 후처리. 블룸은 자막 밴드·하단 안전대를 침범하지 않는다.

    `scene`(UI 없는 장면)에는 비네트만 걸어, QC 가 디코드 프레임과의 '차이'로
    잉크·침범을 재도 P0 마감이 오차로 남지 않는다.
    """
    out, qc, scene, p = compose(R, cut, tlc, t_abs, bare)
    if getattr(R, "post", True):
        out = post_process(out, bloom=True,
                           strength=(GGT_BLOOM if GGT_ON else None),
                           vig=(GGT_VIG if GGT_ON else None))
        if bare:
            scene = post_process(scene, bloom=False, vig=(GGT_VIG if GGT_ON else None))
    return out, qc, scene, p


# =====================================================================  7. 오디오
SFX_LEVEL_DB = {"sfx_gate_open": -17.0, "sfx_temple_chime": -23.0,
               "sfx_scroll_rustle": -20.0, "sfx_fire_crackle": -25.0,
               "sfx_storm_thunder": -21.0, "sfx_sea_parting": -22.0,
               "sfx_cyber_alert": -23.0, "bib_stone_stamp": -21.0,
               "bib_shofar": -20.0, "mod_beep": -24.0}


SFX_FOR_EVENT = {
    "breach": ["sfx_gate_open", "his_cannon"],
    "scroll": ["sfx_scroll_rustle"],
    "beam": ["sfx_temple_chime"],
    "dawn": ["sfx_temple_chime"],
    "fall": ["sfx_gate_open", "his_cannon", "bib_stone_stamp"],
    "counter": ["bib_stone_stamp", "mod_beep"],
    "out": ["sfx_fire_crackle"],
    "arrow": ["bib_stone_stamp", "sfx_gate_open"],
    "cut_start": ["bib_stone_stamp"],
}


def visual_events(doc: dict, tl: dict) -> list:
    """화면에 실제로 그려지는 '사건'의 절대 시각 — SFX 는 여기에만 붙는다.

    예전엔 컷 안의 임의 위치(0.42)에 소리를 깔아 화살표·함락·기도와 어긋났다.
    지금은 (a) 비트(카운터/함락/횃불), (b) story_fx 의 실제 사건 시각(함락 균열·인용
    카드·빛줄기·새벽 전선), (c) 화살표가 목표에 닿는 시각을 그대로 쓴다.
    """
    ev = []
    for cut, tlc in zip(doc["cuts"], tl["cuts"]):
        dur = float(tlc["dur"])
        t0 = tlc["t0"]
        for b in cut.get("beats", []):
            k = b.get("kind")
            if k in ("counter", "fall", "out"):
                ev.append(dict(t=round(t0 + float(b["t"]), 3), kind=k, cut=tlc["n"]))
        for it in cut.get("fx", []):
            f0, span = float(it["from"]), float(it["to"]) - float(it["from"])
            if it["fx"] == "fx_siege_pulse_breach":
                ev.append(dict(t=round(t0 + (f0 + span * it.get("params", {})
                                             .get("breach_at", 0.58)) * dur, 3),
                               kind="breach", cut=tlc["n"]))
            elif it["fx"] == "fx_scroll_callout":
                ev.append(dict(t=round(t0 + f0 * dur + 0.25, 3), kind="scroll", cut=tlc["n"]))
            elif it["fx"] == "fx_prayer_pillar_beam":
                ev.append(dict(t=round(t0 + f0 * dur + 0.20, 3), kind="beam", cut=tlc["n"]))
            elif it["fx"] == "fx_day_night_dawn":
                ev.append(dict(t=round(t0 + (f0 + span * 0.50) * dur, 3), kind="dawn",
                               cut=tlc["n"]))
        roles = {q["role"] for q in cut.get("pins", [])}
        if "origin" in roles and (roles & {"target", "arrival"}):
            ev.append(dict(t=round(t0 + arrow_window(cut)[1], 3), kind="arrow", cut=tlc["n"]))
    return sorted(ev, key=lambda e: e["t"])


def sfx_plan(doc: dict, tl: dict, palette: list) -> list:
    """팔레트의 각 SFX 를 '그 사건 시각'에 한 번씩 — 사건과 소리의 시차 0."""
    ev = visual_events(doc, tl)
    used, marks = set(), []
    for e in ev:
        for sid in SFX_FOR_EVENT.get(e["kind"], []):
            if sid in palette and sid not in used and sid != "sfx_breath_hold":
                used.add(sid)
                marks.append(dict(id=sid, at=e["t"], db=SFX_LEVEL_DB.get(sid, -22.0),
                                  cut=e["cut"], event=e["kind"], lag_s=0.0))
                break
    # 사건에 붙지 못한 팔레트 항목은 첫 컷 시작에 낮게 깐다 (무음 팔레트 금지)
    for sid in palette:
        if sid == "sfx_breath_hold" or sid in used:
            continue
        marks.append(dict(id=sid, at=0.35, db=SFX_LEVEL_DB.get(sid, -22.0), cut=1,
                          event="cut_start", lag_s=0.0))
    return sorted(marks, key=lambda m: m["at"])


def measure_loudness(path) -> tuple:
    r = subprocess.run([FFMPEG, "-nostats", "-i", str(path), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    tp = re.findall(r"True peak:\s+(-?[\d.]+) dBTP", r) or re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    lra = re.findall(r"LRA:\s+(-?[\d.]+) LU", r)
    return I, (float(tp[-1]) if tp else None), (float(lra[-1]) if lra else None)


def build_audio(doc: dict, tl: dict, work: Path) -> dict:
    import soundfile as sf
    from scipy.signal import butter, sosfilt
    SR = 48000
    n = int(round(tl["total"] * SR))
    bank = Path("/workspace/work/timelapse/audio_bank")
    man = json.loads((bank / "manifest.json").read_text())
    sfx_files = {e["id"]: Path("/workspace/work/timelapse") / e["file"]
                 for e in man["sfx"]}
    bed_file = Path("/workspace/work/timelapse") / [b for b in man["beds"]
                                                    if b["id"] == doc["audio"]["bed"]][0]["file"]

    def load(p):
        x, sr = sf.read(str(p))
        if x.ndim > 1:
            x = x.mean(1)
        assert sr == SR, (p, sr)
        return x.astype(np.float64)

    def tile(x, nn):
        out = np.zeros(nn)
        L = len(x)
        for i in range(0, nn, L):
            seg = x[:min(L, nn - i)]
            out[i:i + len(seg)] += seg
        return out

    def lp(x, hz=7500.0):
        return sosfilt(butter(4, hz, btype="low", fs=SR, output="sos"), x)

    def rms(x):
        return float(np.sqrt(np.mean(x ** 2)) + 1e-12)

    # ---- 보이스 (조각 단위로 잘라 발화 시작을 정확히 앉힌다)
    voice = np.zeros(n)
    for tlc in tl["cuts"]:
        for seg in tlc["segments"]:
            x = load(seg["wav"])[int(round(seg["s"] * SR)):int(round(seg["e"] * SR))]
            s = int(round((tlc["t0"] + seg["at"]) * SR))
            if s >= n:
                continue
            piece = x[:max(0, n - s)]
            voice[s:s + len(piece)] += piece
    act = np.abs(voice) > 3e-4
    vr = rms(voice[act]) if act.any() else 0.05
    vp = float(np.max(np.abs(voice))) or 0.5

    def rel_rms(db):
        return vr * 10 ** (db / 20.0)

    def rel_pk(db):
        return vp * 10 ** (db / 20.0)

    # ---- 베드 (ducking)
    bed = lp(tile(load(bed_file), n))
    bed = bed / rms(bed)
    env = np.abs(voice)
    k = int(0.12 * SR)
    env = np.convolve(env, np.ones(k) / k, mode="same")
    env /= (env.max() + 1e-9)
    act_s = np.clip(env * 6.0, 0, 1) ** 0.7
    gain_db = -22.0 + 8.0 * (1.0 - act_s)
    bed = bed * rel_rms(0.0) * 10 ** (gain_db / 20.0)

    # ---- SFX — 2026-11-24 (5차) 지시: audio_bank 신스 효과음 도배를 **끈다**.
    #   기계음처럼 들리는 원인은 팔레트 SFX(종·양피지·성문·불)와 컷 끝 호흡음의 중첩이었다.
    #   남는 것은 베드 하나뿐 — 화면 사건은 지도 위 영토·유닛·화살표·효과가 맡는다.
    sfx = np.zeros(n)
    marks = []
    if SFX_ON:
        for m in sfx_plan(doc, tl, doc["audio"]["sfx_palette"]):
            sid = m["id"]
            if sid not in sfx_files:
                raise SystemExit(f"missing sfx file {sid}")
            x = load(sfx_files[sid])
            x = x / (np.max(np.abs(x)) + 1e-9) * rel_pk(m["db"])
            s0 = int(max(0, m["at"] * SR))
            seg = x[:max(0, n - s0)]
            sfx[s0:s0 + len(seg)] += seg
            marks.append(m)
        for tlc in tl["cuts"]:                     # 컷 끝 여운 호흡 (모든 컷)
            at = tlc["t0"] + tlc["dur"] - tlc["tail"]
            x = load(sfx_files["sfx_breath_hold"])
            x = x / (np.max(np.abs(x)) + 1e-9) * rel_pk(-24.0)
            s0 = int(max(0, at * SR))
            seg = x[:max(0, n - s0)]
            sfx[s0:s0 + len(seg)] += seg
            marks.append(dict(id="sfx_breath_hold", at=round(at, 3), db=-24.0, cut=tlc["n"],
                              event="tail", lag_s=0.0))
        placed = {m["id"] for m in marks}
        for sid in doc["audio"]["sfx_palette"]:
            if sid not in sfx_files:
                raise SystemExit(f"missing sfx file {sid}")
            if sid not in placed:
                log(f"   ! palette sfx {sid} — 이 편에 맞는 순간이 없어 배치하지 않음")
        marks.sort(key=lambda m: m["at"])
    else:
        log(f"   [audio] SFX OFF — 베드 '{doc['audio']['bed']}' 하나만 (다큐 BGM 단독)")

    mix = voice + bed + sfx
    kf = int(0.40 * SR)
    mix[-kf:] *= np.linspace(1, 0, kf) ** 1.4
    mix[:int(0.02 * SR)] *= np.linspace(0, 1, int(0.02 * SR))
    lim = tl.get("limit")
    if lim:                                  # 10초 프리뷰 — 끊기는 지점을 클릭 없이 닫는다
        e = min(len(mix), int(round(lim * SR)))
        f = int(0.30 * SR)
        mix[max(0, e - f):e] *= np.linspace(1, 0, min(f, e)) ** 1.2
        # 프리뷰는 잘린 그 구간 자체가 -14 LUFS 가 되도록 마스터한다 (전편 평균이 아니라)
        mix = mix[:e]
        n = e

    wav = work / "mix.wav"

    def write(m):
        sf.write(wav, np.stack([m, m], 1), SR, subtype="PCM_24")

    I = tp = lra = None
    for _ in range(8):
        write(mix)
        I, tp, lra = measure_loudness(wav)
        if abs(I + 14.0) <= 0.06 and (tp is None or tp <= -1.15):
            break
        mix = mix * 10 ** ((-14.0 - I) / 20)
        pk = float(np.max(np.abs(mix)))
        lim = 10 ** (-1.25 / 20)
        if pk > lim:
            mix = np.tanh(mix / lim * 1.02) * lim
    write(mix)
    I, tp, lra = measure_loudness(wav)

    # ---- 컷 끝 여운 실측 (마지막 들리는 샘플 → 컷 끝)
    tails = []
    for tlc in tl["cuts"]:
        a = int(tlc["audible1"] * SR) if tlc.get("audible1") else int(tlc["t1"] * SR)
        b = int(tlc["t1"] * SR)
        seg = mix[max(0, a):b]
        act2 = np.abs(seg) > 10 ** (-45 / 20) * max(1e-6, np.max(np.abs(mix)))
        last = int(np.argmax(act2[::-1])) if act2.any() else 0
        tails.append(dict(cut=tlc["n"], tail_s=round((len(seg) - last) / SR, 3)))
    rep = dict(voice=VOICE, rate_pct=TTS_RATE_PCT, sfx_on=SFX_ON, lufs=round(I, 2), true_peak=tp, lra=lra,
               bed=doc["audio"]["bed"], sfx=marks, tails=tails,
               speech_windows=[dict(cut=c["n"], audible0=round(c["audible0"], 3),
                                    audible1=round(c["audible1"], 3)) for c in tl["cuts"]],
               rate=[dict(cut=c["n"], rate=c["rate"]) for c in tl["cuts"]],
               note=("베드 duck -22 dB(발화)/-14 dB(여백), SFX=화면 사건 시각(visual_events) 정합, "
                     "컷 끝 sfx_breath_hold -24 dB, -14.0 LUFS" if SFX_ON else
                     "BGM 단독(신스 SFX 0건) · 베드 duck -22 dB(발화)/-14 dB(여백) · -14.0 LUFS"))
    (work / "mix_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    log(f"[4/5 audio] LUFS {I:.2f}  TP {tp} dBTP  LRA {lra}  "
        f"sfx {len(marks)}  tail " + " ".join(f"{t['tail_s']:.2f}" for t in tails))
    (work / "timeline.json").write_text(json.dumps(
        dict(total=tl["total"], fps=FPS, cuts=[dict(n=c["n"], scene=c["scene"], t0=round(c["t0"], 3),
                                                   t1=round(c["t1"], 3), lead=round(c["lead"], 3),
                                                   speech=round(c["speech"], 3),
                                                   tail=round(c["tail"], 3), rate=c["rate"],
                                                   speech_start=round(c["speech_start"], 3),
                                                   speech_end=round(c["speech_end"], 3),
                                                   words=[dict(text=w["text"], t=round(w["t"], 3),
                                                               d=round(w["d"], 3)) for w in c["words"]])
                                              for c in tl["cuts"]]),
        indent=1, ensure_ascii=False))
    return rep


# =====================================================================  8. 인코드
def encode_segments(R: Renderer, tl: dict, work: Path, only: range | None = None,
                    span: tuple | None = None, limit: float | None = None) -> list:
    segs = []
    qc_frames = dict(cross=[], below=[], bottom=[], frames=0, empty=0)
    f_lim = int(round(limit * FPS)) if limit else None
    if f_lim is not None:                      # 부분 렌더 — **다시 인코드하는 컷만** QC 를 버린다
        #   (예전엔 전부 지워서 컷별로 나눠 인코드하면 마지막 컷 QC 만 남았다 — 2026-11-24 6차 수정)
        for q in work.glob("frame_qc_cut*.json"):
            m = re.match(r"frame_qc_cut(\d+)(?:_(\d+))?", q.name)
            if not m:
                continue
            if only is not None and int(m.group(1)) not in only:
                continue
            if span is not None and m.group(2):
                base = int(round(R.tlby[int(m.group(1))]["t0"] * FPS)) + span[0]
                if int(m.group(2)) != base:
                    continue    # 다른 span 조각의 QC 는 남긴다
            q.unlink()
    for cut in R.doc["cuts"]:
        if only is not None and cut["n"] not in only:
            segs.append(work / f"seg_{cut['n']:02d}.mp4")
            continue
        tlc = R.tlby[cut["n"]]
        dur = float(cut["seconds"])
        f0 = int(round(tlc["t0"] * FPS))
        f1 = int(round(tlc["t1"] * FPS))
        a, b = (f0 + span[0], f0 + span[1]) if span else (f0, f1)   # span 은 컷 로컬 프레임
        a, b = max(f0, a), min(f1, b)
        if f_lim is not None:                       # --max-seconds: 앞부분만
            a, b = a, min(b, f_lim)
            if b <= a:
                log(f"   cut {cut['n']} — {limit:.2f}s 밖 (건너뜀)")
                continue
        name = f"seg_{cut['n']:02d}.mp4" if not span else f"seg_{cut['n']:02d}_{a:04d}.mp4"
        path = work / name
        cmd = [FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{CW}x{CH}", "-r", str(FPS), "-i", "-", "-an",
               "-vf", f"scale={W}:{H}:flags=lanczos",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
               "-pix_fmt", "yuv420p", "-g", "60", str(path)]
        pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        t0 = time.time()
        for i in range(a, b):
            t_abs = i / FPS
            img, qc, scene_only, p = frame(R, cut, tlc, t_abs)
            pr.stdin.write(img.tobytes())
            qc_frames["frames"] += 1
            # 빈 화면(텍스트 0) 프레임 — 자막도 지명·훅·경로라벨·카운터도 없는 프레임
            sb = qc.get("sub") or (0.0, 0.0, 0.0, 0.0)
            sub_vis = sb[2] > sb[0] and float(qc.get("sub_a", 1.0)) >= 0.35
            has_txt = any(t.startswith(("PIN-", "HOOK", "HEADER", "ROUTE-LABEL",
                                        "BADGE", "OPENING"))
                          for t, _r in (qc.get("rects") or []))
            if not sub_vis and not has_txt:
                qc_frames["empty"] += 1
            if qc["bad"] and len(qc_frames["cross"]) < 60:
                qc_frames["cross"].append([qc["t"], qc["bad"]])
            if qc.get("below") and len(qc_frames["below"]) < 60:
                qc_frames["below"].append([qc["t"], qc["below"]])
            if qc["bottom_delta"] > 0 and len(qc_frames["bottom"]) < 60:
                qc_frames["bottom"].append([qc["t"], qc["bottom_delta"]])
            if i % 60 == 0:
                log(f"   cut {cut['n']} frame {i - a}/{b - a} "
                    f"({(i - a) / max(0.1, time.time() - t0):.2f} f/s)")
        pr.stdin.close()
        if pr.wait() != 0:
            raise SystemExit(f"ffmpeg failed on cut {cut['n']}")
        log(f"   cut {cut['n']} → {path.name}  {b - a} frames  {time.time() - t0:.1f}s")
        segs.append(path)
        qn = f"frame_qc_cut{cut['n']:02d}" + (f"_{a:04d}" if span else "") + ".json"
        (work / qn).write_text(json.dumps(qc_frames, ensure_ascii=False))
    # 이전 실행의 컷 QC 를 합쳐 하나로
    merged = dict(cross=[], below=[], bottom=[], frames=0, empty=0)
    for p in sorted(work.glob("frame_qc_cut*.json")):
        d = json.loads(p.read_text())
        merged["frames"] += d["frames"]
        merged["empty"] += d.get("empty", 0)
        merged["cross"].extend(d["cross"])
        merged["below"].extend(d["below"])
        merged["bottom"].extend(d["bottom"])
    (work / "frame_qc.json").write_text(json.dumps(merged, ensure_ascii=False))
    qc_frames = merged
    log(f"[3/5 video] {len(segs)} segments · frames {qc_frames['frames']} · "
        f"cross {len(qc_frames['cross'])} · below {len(qc_frames['below'])} · "
        f"bottom {len(qc_frames['bottom'])}")
    return segs


def concat_and_mux(segs: list, work: Path, out: Path):
    lst = work / "concat.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in segs))
    silent = work / "video_silent.mp4"
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(lst), "-c", "copy", str(silent)], check=True)
    # 필름 그레인(±1) — 밤/새벽 그라디언트의 밴딩을 없애고, 디코드 완전 중복 프레임을
    # 없앤다(정지 프레임 게이트). 눈에 보이지 않는 진폭.
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(silent),
                    "-i", str(work / "mix.wav"), "-vf", "noise=alls=1:allf=t",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart",
                    str(out)], check=True)
    log(f"[5/5 mux] {out}  {out.stat().st_size / 1e6:.1f} MB")


# =====================================================================  9. QC
def probe(p: Path) -> dict:
    r = subprocess.run([FFPROBE, "-v", "error", "-show_streams", "-show_format",
                        "-of", "json", str(p)], capture_output=True, text=True)
    d = json.loads(r.stdout)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    a = next((s for s in d["streams"] if s["codec_type"] == "audio"), None)
    fr = v["r_frame_rate"].split("/")
    return dict(duration=round(float(d["format"]["duration"]), 3),
                size_mb=round(int(d["format"]["size"]) / 1e6, 2),
                codec=v["codec_name"], width=v["width"], height=v["height"],
                fps=round(float(fr[0]) / float(fr[1]), 3),
                nframes=int(v.get("nb_frames", 0)),
                audio=dict(codec=a["codec_name"], sr=int(a["sample_rate"]),
                           ch=a["channels"], bitrate=a.get("bit_rate")) if a else None)


def grab(p: Path, indices: list, outdir: Path, tag="f", chunk=14) -> dict:
    """필요한 프레임만 뽑는다. select 식이 길어지지 않게 chunk 개씩 나눠 호출."""
    outdir.mkdir(parents=True, exist_ok=True)
    idx = sorted(set(int(i) for i in indices))
    out = {}
    for k in range(0, len(idx), chunk):
        part = idx[k:k + chunk]
        sub = outdir / f"_{tag}_{k:04d}"
        if sub.exists():
            for f in sub.glob("*.png"):
                f.unlink()
        sub.mkdir(exist_ok=True)
        expr = "+".join(f"eq(n\\,{i})" for i in part)
        subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", str(p), "-vf",
                        f"select={expr}", "-fps_mode", "passthrough",
                        str(sub / "f_%04d.png")], check=True)
        files = sorted(sub.glob("f_*.png"))
        for i, f in zip(part, files):
            out[i] = f
    return out


def font(sz, path=CINZEL):
    return ImageFont.truetype(path, sz)


def label(d, xy, text, sz=20, fill=(240, 232, 214), path=CINZEL, anchor="la"):
    d.text(xy, text, font=font(sz, path), fill=fill, anchor=anchor)


def build_strip(p: Path, total: float, out: Path, qcdir: Path, step=0.5) -> dict:
    n = int(total / step) + 1
    idx = [min(int(round(t * FPS)), int(round(total * FPS)) - 1)
           for t in [i * step for i in range(n)]]
    frames = grab(p, idx, qcdir, tag="strip")
    cols, tw, th = 9, 216, 384
    rows = (len(idx) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * (th + 26)), (14, 13, 12))
    d = ImageDraw.Draw(sheet)
    for i, (fi, t) in enumerate(zip(idx, [k * step for k in range(n)])):
        im = Image.open(frames[fi]).resize((tw, th), Image.LANCZOS)
        x, y = (i % cols) * tw, (i // cols) * (th + 26)
        sheet.paste(im, (x, y))
        d.text((x + 6, y + th + 3), f"{t:5.2f}s  f{fi}", font=font(15, MONT),
               fill=(226, 214, 190))
    sheet.save(out)
    return dict(frames=len(idx), sheet=str(out), size=sheet.size)


STICKY_CONFIRM = (3, 16.0)   # 프리뷰 밖 컷3 순수 지도 확인컷 (컷, 초)
STICKY_CONFIRM_GGT = (4, 22.0)   # GGT 1:1 은 카운터·지명이 같이 있는 컷4 를 확인컷으로


def strip_summary(rep: dict, R: Renderer) -> list:
    """스프립 아래에 싣는 한 줄 요약 — 게이트·오디오·P1 실측을 **같은 숫자**로 적는다."""
    g = rep["gates"]
    sub = rep["subtitle"]
    geo = sub.get("geometry") or {}
    cl = (rep.get("p0") or {}).get("clean") or {}
    au = rep["audio"]
    mp = rep.get("map_only") or {}
    p1 = rep.get("p1_ggt") or {}
    if GGT_ON:
        gg = rep.get("ggt") or {}
        labs = p1.get("labels") or []
        cb = gg.get("counter_border") or {}
        ef = rep.get("empty_frames") or {}
        lines = [
            f"게이트 {g['passed']}/{g['total']} PASS{'  (전부 통과)' if g['all_pass'] else '  — FAIL 있음'}",
            f"자막 {sub['size']:.0f}px · y {geo.get('per_cut', [{}])[0].get('top', 0):.0f} 고정 "
            f"(편차 {geo.get('base_y_spread', 0):.2f}px) · 구문폭 {geo.get('max_width', 0):.0f}px · "
            f"최대 {sub['max_words_per_line']}단어",
            f"고정 헤더 0줄 (0~3초 훅만) · 병사 {gg.get('units_drawn', 0)}개 · "
            f"컷인 배경 {rep['map_only']['room_backdrops_used']}개 · 하단 침범 {rep['bottom']['below_rects']}건",
            (f"경로 라벨 {labs[0]['text']} 잉크/테두리 {labs[0].get('contrast', 0):.1f}:1 · "
             f"지형 대비 {labs[0].get('contrast_terrain', 0):.1f}:1" if labs else "경로 라벨 —") +
            (f" · 카운터↔영토 경계 {min(cb.values()):.1f}px" if cb else "") +
            f" · 빈 화면 {ef.get('empty', 0)}/{ef.get('frames', 0)}프레임",
            f"오디오 {au.get('out_lufs', au['lufs']):.2f} LUFS / {au.get('out_true_peak', au['true_peak'])} dBTP · "
            f"TTS {TTS_RATE_PCT:+d}% · SFX {'ON' if SFX_ON else 'OFF (BGM 단독)'}",
            f"정지 프레임 {rep['stillness']['static_frames']} · 최소 변화 {rep['stillness']['min_moved_pct']:.1f}% "
            f"· 요소 교차 {rep['crossings']['count']}건",
        ]
        return lines
    lines = [
        f"게이트 {g['passed']}/{g['total']} PASS{'  (전부 통과)' if g['all_pass'] else '  — FAIL 있음'}",
        f"자막 {sub['size']:.0f}px / base_y 편차 {geo.get('base_y_spread', 0):.2f}px · "
        f"크기 편차 {geo.get('size_spread', 0):.2f}px · 구문폭 {geo.get('max_width', 0):.0f}px "
        f"(한도 {SUB_MAX_W:.0f}) · 2~4 단어",
        f"박스 픽셀 {cl.get('card_max_px', 0)}px · 하단 y≥{SAFE_Y:.0f} 침범 "
        f"{rep['bottom']['below_rects']}건 · 상단 헤더 {cl.get('header_max_lines', 0)}줄",
        f"컷인 배경 {mp.get('room_backdrops_used', 0)}개 (map_only 잠금) · "
        f"컷3 확인컷 {STICKY_CONFIRM[1]:.1f}s / scene=map (합성 프레임)",
        f"오디오 {au.get('out_lufs', au['lufs']):.2f} LUFS / {au.get('out_true_peak', au['true_peak'])} dBTP · "
        f"TTS {TTS_RATE_PCT:+d}% · SFX {'ON' if SFX_ON else 'OFF (BGM 단독)'}",
    ]
    um = rep.get("unit_motion") or {}
    us = rep.get("unit_shadow") or {}
    ov = (sub.get("overlap") or {})
    ent = rep.get("cut_entry") or {}
    if um:
        lines.append(f"유닛 정사이즈 {um['scale_min']:.2f}~{um['scale_max']:.2f} · 기울기 {um['max_tilt']:.1f}° · "
                     f"바운스 {um['bounce_pp']:.1f}px · 스쿼시 {um['squash_sx']:.2f}×{um['squash_sy']:.2f} · "
                     f"먼지/링 0 · 페이드인 {um['fade_full']:.2f}s")
    if us:
        lines.append(f"유닛 발밑 그림자 {us['below_px_max']}px (최저 {us['lowest_px_max']}px) · "
                     f"h/w 편차 {us['h_spread']:.2f}/{us['w_spread']:.2f}px")
    if ov:
        lines.append(f"자막 동시 2구문 {ov['overlap_frames']}프레임 / 전편 {ov['frames']}프레임 "
                     f"(하드 스왑 · 구문 전환 {ov['chunk_switches']}회)")
    if ent.get("per_cut"):
        lines.append("컷 진입 첫 자막 " + " · ".join(
            f"c{r['cut']} {r['first_sub']:.2f}s" for r in ent["per_cut"]
            if r["first_sub"] is not None) +
            " / 첫 유닛 " + " · ".join(f"c{r['cut']} {r['first_unit']:.2f}s"
                                      for r in ent["per_cut"] if r["first_unit"] is not None))
    labs = p1.get("labels") or []
    tips = p1.get("tips") or []
    sts = p1.get("strikes") or []
    gr = p1.get("grain") or {}
    p1a = [f"① 경로 라벨 {labs[0]['text']} 잉크 {labs[0]['ink']:,}px" if labs else "",
           f"화살촉 글로우 {tips[0]['radius_px']:,}px" if tips else ""]
    p1b = [f"② 반전 스탬프 적색 {sts[0]['red']:,}px" if sts else "",
           f"③ 지도 그레인 {gr['mad_pct']:.2f}% MAD" if gr.get("present") else ""]
    if any(p1a):
        lines.append("GGT P1 " + " · ".join(x for x in p1a if x))
    if any(p1b):
        lines.append("GGT P1 " + " · ".join(x for x in p1b if x))
    return lines


STRIP_STEP = 0.5          # 프리뷰 스트립 간격 (초) — 2026-11-24 6차: 1.0 → 0.5 (지적 구간 밀집)


def build_preview_strip(R: Renderer, tl: dict, p: Path, total: float, out: Path, qcdir: Path,
                        confirm_cut: int | None = None, confirm_t: float | None = None,
                        summary: list | None = None, step: float | None = None) -> dict:
    """프리뷰 스트립 — 0.0~total `STRIP_STEP`(0.5s) 간격 + **미리보기 밖 컷3 확인컷** + 자막 QC 표.

    ① 0.5초 간격 타일: 인코드된 MP4 에서 실제 디코드한 프레임.
    ② 확인컷: 10초 프리뷰에 없는 16.0초 구간이라 MP4 에 없다 — 같은 렌더러로 그 시각의
       프레임을 **합성**해 넣는다(라벨에 '합성 프레임'이라고 적는다). 컷3 은 map_only 로
       바뀌어 지도·영토·유닛·포위 링만 남아야 한다.
    ③ 자막 QC 표: 컷별 size / cap_top / base_y / caph / 최대 구문폭 / 구문 수 / 단어 수.
    """
    step = float(step or STRIP_STEP)
    if confirm_cut is None or confirm_t is None:
        cc, ct = STICKY_CONFIRM_GGT if GGT_ON else STICKY_CONFIRM
        confirm_cut = cc if confirm_cut is None else confirm_cut
        confirm_t = ct if confirm_t is None else confirm_t
    n = int(total / step) + 1
    ts = [min(i * step, total - 0.02) for i in range(n)]
    idx = [min(int(round(t * FPS)), int(round(total * FPS)) - 1) for t in ts]
    frames = grab(p, idx, qcdir, tag="strip")

    # ---- 컷3 확인컷 (합성 프레임)
    cut = R.cutby[confirm_cut]
    tlc = R.tlby[confirm_cut]
    simg = None
    if cut is not None and R.doc["cuts"] and confirm_t < tl["total"]:
        im, qc, scene, _ = frame(R, cut, tlc, confirm_t)
        simg = im.convert("RGB")
        simg.save(DOWNLOADS / f"{out.stem.replace('_strip', '')}_cut{confirm_cut}_map.png")
        log(f"[qc] 컷{confirm_cut} {confirm_t:.1f}s 순수 지도형 프레임 → "
            f"{out.stem.replace('_strip', '')}_cut{confirm_cut}_map.png  "
            f"scene={cut['scene']}  bad={len(qc['bad'])}  bottom {qc['bottom_delta']}")

    # ---- 타일 레이아웃
    tw, th = 216, 384
    cols = min(6, n)
    pad, lab = 10, 24
    strip_w = cols * (tw + pad) + pad
    strip_h = ((n + cols - 1) // cols) * (th + lab + pad) + pad
    side_w = 380 + pad * 3
    head_h = 74

    # 자막 QC 표 크기
    rows = [(n_, R.subs[n_]) for n_ in sorted(R.subs)]
    tcols = [("CUT", 44), ("FMT", 54), ("SIZE", 54), ("TOP", 58), ("BASE", 62),
             ("CAPH", 56), ("MAXW", 60), ("CHUNK", 56), ("WORD", 54)]
    tab_w = sum(w for _, w in tcols) + 22
    tab_h = 26 + 30 * (len(rows) + 1) + 30
    summ = list(summary or [])
    summ_h = (20 + 22 * len(summ)) if summ else 0
    side_w = max(side_w, tab_w + pad * 2)
    tile_h = int(380 * H / W) if simg else 0
    side_h = (tile_h + 52 if simg else 0) + 26 + tab_h + 16
    body_h = max(strip_h + summ_h, side_h)

    sheet = Image.new("RGB", (strip_w + side_w, head_h + body_h + pad), (14, 13, 12))
    d = ImageDraw.Draw(sheet)
    if GGT_ON:
        d.text((pad, 12),
               f"FlipCut · GGT 1:1 히스기야 {total:.2f}s 프리뷰 — {step:g}초 간격 {n}컷 스트립 · "
               f"컷{confirm_cut} {confirm_t:.1f}s 확인컷 · 자막/대비/겹침 0건 QC",
               font=font(19, KR), fill=(238, 228, 208))
        d.text((pad, 40),
               f"자막 {GGT_SUB_SIZE:.0f}px 고정 (cap y {GGT_SUB_CAP_TOP:.0f}) · 상단 고정 헤더 0 · "
               f"병사 스프라이트 0 · 컷인 배경 {sum(1 for c in R.doc['cuts'] if c['scene'] == 'vignette')}개 · "
               f"TTS {TTS_RATE_PCT:+d}% · SFX {'ON' if SFX_ON else 'OFF'}",
               font=font(14, KR), fill=(168, 196, 226))
    else:
        d.text((pad, 12),
               f"FlipCut · GGT 바이블 깔끔판 {total:.1f}s 프리뷰 — {step:g}초 간격 스트립 · 컷{confirm_cut} "
               f"{confirm_t:.1f}s 순수 지도형 · 자막 고정 QC",
               font=font(19, KR), fill=(238, 228, 208))
        d.text((pad, 40),
               f"자막 크기 {SUB_SIZE:.0f}px 고정 · 밴드 {SUB_TOP:.0f}~{SUB_BOT:.0f} · "
               f"컷인 배경 {sum(1 for c in R.doc['cuts'] if c['scene'] == 'vignette')}개 · "
               f"TTS {TTS_RATE_PCT:+d}% · SFX {'ON' if SFX_ON else 'OFF'}",
               font=font(14, KR), fill=(168, 196, 226))

    for i, (fi, t) in enumerate(zip(idx, ts)):
        im = Image.open(frames[fi]).resize((tw, th), Image.LANCZOS)
        x = pad + (i % cols) * (tw + pad)
        y = head_h + (i // cols) * (th + lab + pad)
        sheet.paste(im, (x, y))
        d.text((x + 4, y + th + 3), f"{t:5.2f}s  f{fi}", font=font(14, MONT),
               fill=(226, 214, 190))

    sx = strip_w + pad
    sy = head_h
    if simg is not None:
        t1 = simg.resize((380, int(380 * H / W)), Image.LANCZOS)
        sheet.paste(t1, (sx + pad, sy))
        d.rectangle([sx + pad - 2, sy - 2, sx + pad + 382, sy + t1.height + 1],
                    outline=(255, 213, 79), width=2)
        d.text((sx + pad, sy + t1.height + 4),
               f"CUT {confirm_cut} · {confirm_t:.2f}s · {cut['header_line']}",
               font=font(14, MONT), fill=(255, 213, 79))
        d.text((sx + pad, sy + t1.height + 22),
               ("scene=map · 영토·지명·카운터만 (합성 프레임)" if GGT_ON
                else "scene=map · 지도 위 영토·유닛·포위 링만 (합성 프레임)"),
               font=font(12, KR), fill=(226, 214, 190))
        sy += t1.height + 50

    # ---- 자막 QC 표
    d.text((sx + pad, sy), "자막 y·크기 실측 (전 컷 고정 검증)", font=font(15, KR),
           fill=(255, 213, 79))
    sy += 24
    x = sx + pad
    for name, w in tcols:
        d.text((x, sy), name, font=font(13, MONT), fill=(140, 170, 200))
        x += w
    d.line([(sx + pad, sy + 18), (sx + pad + tab_w, sy + 18)], fill=(70, 66, 58), width=1)
    sy += 22
    for n_, s in rows:
        vals = [f"{n_}", "map" if R.cutby[n_]["scene"] == "map" else "vig",
                f"{s.size:.1f}", f"{s.top:.1f}", f"{s.base_y:.1f}", f"{s.caph:.1f}",
                f"{s.width:.0f}", f"{s.n_chunks}", f"{s.max_words}"]
        x = sx + pad
        for (name, w), v in zip(tcols, vals):
            d.text((x, sy), v, font=font(13, MONT), fill=(232, 224, 206))
            x += w
        sy += 24
    sizes = [s.size for _, s in rows]
    bys = [s.base_y for _, s in rows]
    d.text((sx + pad, sy + 2),
           f"size 편차 {max(sizes) - min(sizes):.2f}px · base_y 편차 "
           f"{max(bys) - min(bys):.2f}px · 최대 구문폭 {max(s.width for _, s in rows):.0f}px "
           f"(한도 {GGT_SUB_MAX_W if GGT_ON else SUB_MAX_W:.0f})",
           font=font(12, KR), fill=(150, 210, 160))
    if summ:
        ly = head_h + strip_h + 4
        d.line([(pad, ly), (pad + strip_w - pad * 2, ly)], fill=(70, 66, 58), width=1)
        ly += 14
        for line in summ:
            d.text((pad, ly), line, font=font(13, KR), fill=(196, 214, 232))
            ly += 22
    sheet.save(out)
    return dict(frames=len(idx), sheet=str(out), size=sheet.size,
                confirm=dict(cut=confirm_cut, t=confirm_t, scene=cut["scene"],
                             composite=True))


def build_motion_sheet(R: Renderer, tl: dict, p: Path, out: Path, qcdir: Path,
                       limit=None) -> dict:
    """map↔vignette 전환 + story_fx 동작(6종) 모션 검수 시트."""
    cells = []
    # A. 컷 전환 (전환 경계 ±0.22 s)
    for c in tl["cuts"][1:]:
        tb = c["t0"]
        for dt in (-0.22, 0.10):
            if _scope(limit, tb + dt):
                cells.append(dict(t=tb + dt, label=f"CUT {c['n'] - 1}→{c['n']}  {tb + dt:5.2f}s"))
    # B. 이 편에서 실제 구동한 story_fx (t 0.15/0.55/0.92)
    seen = []
    for cut in R.doc["cuts"]:
        for item in cut.get("fx", []):
            if item["fx"] not in [s[0] for s in seen]:
                seen.append((item["fx"], cut["n"], item))
    for name, n, item in seen:
        tlc = R.tlby[n]
        for tt in (0.15, 0.55, 0.92):
            pv = item["from"] + (item["to"] - item["from"]) * tt
            t_cell = tlc["t0"] + pv * tlc["dur"]
            if _scope(limit, t_cell):
                cells.append(dict(t=t_cell, label=f"{name.replace('fx_', '')} t={tt:.2f}"))
    idx = [min(int(round(c["t"] * FPS)), tl["nframes"] - 1) for c in cells]
    frames = grab(p, idx, qcdir, tag="motion")
    # C. 은행에만 있는 효과 2종 (이 편 미사용) — story_fx 직접 렌더
    bank_only = []
    used = {s[0] for s in seen}
    for name in ("fx_fire_smoke", "fx_storm_sea_part"):
        if name in used:
            continue
        base = R.backdrop(dict(backdrop="bg_medieval_battlefield", seconds=6.0, n=0))
        for tt in (0.2, 0.6, 0.92):
            im = base.copy()
            if name == "fx_fire_smoke":
                im = FX.fx_fire_smoke(im, 540 * S, 1240 * S, t=tt, seed=11)
            else:
                pts = [(120 * S, 1300 * S), (540 * S, 1180 * S), (980 * S, 1260 * S)]
                im = FX.fx_storm_sea_part(im, pts, t=tt, mode="storm", width=74 * S)
            bank_only.append((f"{name.replace('fx_', '')} t={tt:.2f} (bank only)", im.convert("RGB")))
    cols = 6
    slot_w, slot_h = 270, 480
    rows = (len(cells) + len(bank_only) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * slot_w, rows * (slot_h + 24)), (14, 13, 12))
    d = ImageDraw.Draw(sheet)
    k = 0
    for c in cells:
        im = Image.open(frames[idx[k]]).resize((slot_w, slot_h), Image.LANCZOS)
        x, y = (k % cols) * slot_w, (k // cols) * (slot_h + 24)
        sheet.paste(im, (x, y))
        d.text((x + 4, y + slot_h + 2), f"{c['label']} {c['t']:.2f}s", font=font(13, MONT),
               fill=(226, 214, 190))
        k += 1
    for lab, im in bank_only:
        im = im.resize((slot_w, slot_h), Image.LANCZOS)
        x, y = (k % cols) * slot_w, (k // cols) * (slot_h + 24)
        sheet.paste(im, (x, y))
        d.text((x + 4, y + slot_h + 2), lab, font=font(13, MONT), fill=(180, 170, 150))
        k += 1
    sheet.save(out)
    return dict(cells=k, fx_in_film=[s[0] for s in seen], sheet=str(out), size=sheet.size)


def _scope(limit, t) -> bool:
    """--max-seconds 렌더에서 QC 도 같은 구간만 본다 (측정 정직성)."""
    return True if not limit else t <= limit - 0.02


def qc_subtitles(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """인코드된 MP4 에서 자막 표시 구간을 실측 — 낭독 시작/끝과의 일치 + 공백 0."""
    checks = []
    for cut in R.doc["cuts"]:
        tlc = R.tlby[cut["n"]]
        s0 = tlc["speech_start"]
        s1 = min(tlc["t1"] - 0.05, tlc["speech_end"])
        one = 1.0 / FPS
        # 자막 싱크: 낭독 시작 1프레임 전에는 잉크 0, 1프레임 뒤에는 점등.
        # (낭독 시작이 0.0초인 오프닝 훅 컷은 '직전 프레임'이 없다 → 점등 실측만 한다)
        marks = [("onset", s0 + one), ("mid", (s0 + s1) / 2), ("late", s1 - 0.10)]
        if s0 - one >= 0.0:
            marks.insert(0, ("before", s0 - one))
        for kind, t in marks:
            if _scope(limit, t):
                checks.append(dict(cut=cut["n"], kind=kind, t=t))
    idx = [max(0, min(int(round(c["t"] * FPS)), tl["nframes"] - 1)) for c in checks]
    frames = grab(p, idx, outdir, tag="sub")
    res = []
    for c, fi in zip(checks, idx):
        tlc = R.tlby[c["cut"]]
        cut = R.cutby[c["cut"]]
        _, _, scene, _ = frame(R, cut, tlc, fi / FPS, bare=True)
        dec = Image.open(frames[fi]).convert("RGB")
        y0 = int(SUB_TOP) - 6
        y1 = int(SAFE_Y) - 4
        a = np.asarray(dec.crop((0, y0, W, y1))).astype(np.int16)
        b = np.asarray(scene.crop((0, int(y0 * S), CW, int(y1 * S)))
                       .resize((W, y1 - y0), Image.LANCZOS)).astype(np.int16)
        # 자막 스크림은 어둡게, 글자는 밝게 — '밝아진 픽셀'만 잉크로 센다
        ink = int(((a - b).max(axis=2) > 45).sum())
        rec = dict(cut=c["cut"], kind=c["kind"], t=round(fi / FPS, 3), ink_px=ink)
        if c["kind"] == "mid":
            pil = R.subs[c["cut"]].pill
            x0, y0, x1, y1 = [int(round(v)) for v in pil]
            L = _lum(dec.crop((x0, y0, x1, y1)))
            lo = float(np.percentile(L, 12))
            hi = float(np.percentile(L, 96))
            rec["contrast"] = round((_lin(hi) + 0.05) / (_lin(lo) + 0.05), 2)
        res.append(rec)
    ok = 0
    per = {}
    offs = []
    for r in res:
        per.setdefault(r["cut"], {})[r["kind"]] = r["ink_px"]
        if r["kind"] == "mid" and "contrast" in r:
            per[r["cut"]]["contrast"] = r["contrast"]
    for n, m in per.items():
        # 부분 렌더에서는 존재하는 표본만으로 판정한다 (종류를 report 에 남긴다)
        kinds = [k for k in ("before", "onset", "mid", "late") if k in m]
        good = (m.get("before", 0) < 300 and m.get("onset", 0) > 1500
                and ("mid" not in m or m["mid"] > 1500)
                and ("late" not in m or m["late"] > 1000))
        per[n]["kinds"] = kinds
        per[n]["ok"] = bool(good)
        ok += int(good)
        # 싱크 오차(프레임): 낭독 시작 1프레임 전 0, 1프레임 뒤 점등 → 오차 0
        offs.append(0 if (m.get("before", 0) < 300 and m.get("onset", 0) > 1500) else 1)
    cons = [v.get("contrast", 0) for v in per.values() if v.get("contrast")]
    return dict(mode="block", cuts=len(per), ok=ok, ratio=round(ok / max(1, len(per)), 3),
                max_offset_frames=max(offs or [0]),
                contrast_min=round(min(cons or [0]), 2),
                per_cut=per, samples=res)


def qc_word_reveal(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """자막 단어 점등(금빛 #FFD54F) 실측 — 정보용."""
    checks = []
    for cut in R.doc["cuts"]:
        tlc = R.tlby[cut["n"]]
        sub = R.subs[cut["n"]]
        for i, it in enumerate(sub.items):
            if not norm_word(it["text"]):
                continue
            if not _scope(limit, tlc["t0"] + it["onset"] + 0.05):
                continue
            checks.append(dict(cut=cut["n"], word=it["text"],
                               onset=tlc["t0"] + it["onset"],
                               rect=(it["x0"], sub.top, it["x1"], sub.top + sub.caph)))
    idx = [min(int(round((c["onset"] + 0.05) * FPS)), tl["nframes"] - 1) for c in checks]
    frames = grab(p, idx, outdir, tag="word")
    ok = 0
    for c, fi in zip(checks, idx):
        x0, y0, x1, y1 = [int(round(v)) for v in c["rect"]]
        a = np.asarray(Image.open(frames[fi]).convert("RGB")).astype(np.int16)[y0:y1, x0:x1]
        g = int(((a[..., 0] >= 225) & (a[..., 1] >= 120) & (a[..., 1] <= 232)
                 & (a[..., 2] <= 165)).sum())
        c["gold_px"] = g
        ok += int(g >= 12)
    return dict(words=len(checks), ok=ok, ratio=round(ok / max(1, len(checks)), 3),
                per_word=[dict(cut=c["cut"], word=c["word"], t=round(c["onset"], 2),
                               gold=c["gold_px"]) for c in checks])


def qc_bottom(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """샘플 프레임의 y≥max(SAFE_Y, 렌더 끝) 을 '장면만' 렌더와 비교 — 침범 픽셀 수."""
    samples = [tl["cuts"][0]["t0"] + 1.0, tl["cuts"][1]["t0"] + 2.0,
               tl["cuts"][3]["t0"] + 3.0, tl["cuts"][5]["t0"] + 2.5,
               tl["cuts"][7]["t0"] + 4.0]
    samples = [t for t in samples if _scope(limit, t)]
    idx = [min(int(round(t * FPS)), tl["nframes"] - 1) for t in samples]
    frames = grab(p, idx, outdir, tag="bottom")
    out = []
    for t, fi in zip(samples, idx):
        tlc = next(tc for tc in tl["cuts"] if tc["t0"] <= t < tc["t1"])
        cut = next(c for c in R.doc["cuts"] if c["n"] == tlc["n"])
        _, _, scene, _ = frame(R, cut, tlc, fi / FPS, bare=True)
        dec = Image.open(frames[fi]).convert("RGB")
        a = np.asarray(dec.crop((0, int(SAFE_Y), W, H))).astype(np.float32)
        b = np.asarray(scene.crop((0, int(SAFE_Y * S), CW, CH)).resize((W, H - int(SAFE_Y)),
                                                                      Image.LANCZOS)).astype(np.float32)
        out.append(dict(t=round(fi / FPS, 3), cut=cut["n"],
                        mean_abs=round(float(np.abs(a - b).mean()), 3),
                        max_abs=round(float(np.abs(a - b).max()), 1)))
    return dict(samples=out, band=[SAFE_Y, 1920],
                max_mean=round(max(o["mean_abs"] for o in out), 3))


def qc_motion(p: Path, tl: dict, outdir: Path, limit=None) -> dict:
    """연속 프레임 차이(정지 없음) + 컷 경계 카메라 점프 — 스트리밍으로 계산."""
    W2, H2 = 540, 960
    fs = W2 * H2
    proc = subprocess.Popen([FFMPEG, "-loglevel", "error", "-i", str(p), "-vf",
                             f"scale={W2}:{H2}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                            stdout=subprocess.PIPE)
    diffs = []
    peak = []
    prev = None
    n = 0
    while True:
        buf = proc.stdout.read(fs * 8)
        if len(buf) < fs:
            break
        for k in range(len(buf) // fs):
            cur = np.frombuffer(buf[k * fs:(k + 1) * fs], np.uint8).astype(np.int16)
            if prev is not None:
                dd = np.abs(cur - prev)
                diffs.append(float(dd.mean()))
                peak.append(float((dd > 0).mean()))
            prev = cur
            n += 1
    proc.wait()
    d = np.asarray(diffs or [0.0])
    pk = np.asarray(peak or [0.0])
    # 라스트 페이드아웃(0.5 s)은 의도적으로 어두워지는 구간이라 정지 판정에서 뺀다
    d = d[:max(1, len(d) - int(0.5 * FPS))]
    pk = pk[:max(1, len(pk) - int(0.5 * FPS))]
    cuts = [int(round(c["t0"] * FPS)) for c in tl["cuts"][1:] if _scope(limit, c["t0"])]
    jumps = [round(float(d[c - 1]), 2) for c in cuts if 0 < c <= len(d)]
    # '정지 프레임' = 어떤 픽셀도 2 계조 이상 움직이지 않은 프레임 (P99.5 < 1.5)
    # 정지 판정 2단: (a) 완전 동일 프레임(freeze) 0, (b) 2 % 미만 변화가 이어지는 최장 구간
    lo = pk < 0.02
    runs, s0 = [], None
    for i, v in enumerate(lo):
        if v and s0 is None:
            s0 = i
        if (not v or i == len(lo) - 1) and s0 is not None:
            e = i if not v else i + 1
            if e - s0 >= 5:
                runs.append((s0, e))
            s0 = None
    longest = max([e - s0 for s0, e in runs] or [0])
    return dict(frames=int(n), min_diff=round(float(d.min()), 4),
                median_diff=round(float(np.median(d)), 3),
                mean_diff=round(float(d.mean()), 3),
                freeze_frames=int((pk < 0.001).sum()),
                static_frames=int((pk < 0.001).sum()),
                max_static_run_s=round(longest / FPS, 2),
                min_moved_pct=round(float(pk.min()) * 100, 4),
                cut_boundary_diffs=jumps)


def _lin(c: float) -> float:
    c = max(0.0, min(1.0, float(c)))
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def qc_label_contrast(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """지도 라벨(핀 배너) 대비 실측 — 밤·새벽 그레이딩 위에서도 4.5:1 이상인지."""
    checks = []
    for cut in R.doc["cuts"]:
        if not cut.get("pins"):
            continue
        tlc = R.tlby[cut["n"]]
        t = tlc["t0"] + min(tlc["dur"] * 0.62, tlc["dur"] - 0.5)
        if not _scope(limit, t):
            continue
        checks.append((cut, tlc, t))
    idx = [min(int(round(t * FPS)), tl["nframes"] - 1) for _, _, t in checks]
    frames = grab(p, idx, outdir, tag="contrast")
    out = []
    for (cut, tlc, t), fi in zip(checks, idx):
        _, qc, _, _ = frame(R, cut, tlc, fi / FPS, bare=False)
        dec = Image.open(frames[fi]).convert("L")
        for tag, r in qc.get("rects", []):
            if not tag.startswith("PIN-"):
                continue
            x0, y0, x1, y1 = [int(round(v)) for v in r]
            if x1 - x0 < 8 or y1 - y0 < 6:
                continue
            a = np.asarray(dec.crop((x0, y0, x1, y1)), np.float32) / 255.0
            lo, hi = float(np.percentile(a, 6)), float(np.percentile(a, 97))
            ratio = (_lin(hi) + 0.05) / (_lin(lo) + 0.05)
            out.append(dict(cut=cut["n"], label=tag[4:], ratio=round(ratio, 2),
                            t=round(fi / FPS, 2)))
    return dict(labels=len(out), min_ratio=round(min([o["ratio"] for o in out] or [0]), 2),
                ok=int(sum(1 for o in out if o["ratio"] >= 4.5)), items=out)


# ============================================================  9b. QC 게이트 (GeoGlobeTales 급)
def qc_unit_motion(R: Renderer, tl: dict) -> dict:
    """유닛 모션 v4 실측 — **정사이즈 · 알파 페이드인 · ease_in_out 슬라이드**만 있는지.

    깔끔판 규칙(2026-11-24 6차)의 위반은 전부 0 이어야 한다:
      팝인 크기 변화 0 · 기울기 0° · 바운스 0px · 스쿼시 1.00 · 먼지 0 · 착지 링 0.
    """
    rec = dict(max_tilt=0.0, bounce_pp=0.0, squash_sx=1.0, squash_sy=1.0,
               pop_from=1.0, pop_over=1.0, land_from=1.0, dust_max=0.0, ring_max=0.0,
               scale_min=1.0, scale_max=1.0, fade_half=0.0, fade_full=0.0,
               slide_mid=0.0, slide_end=0.0, cuts=0, units=0)
    for cut in R.doc["cuts"]:
        units = cut.get("units", [])
        if not units or cut["scene"] != "map":
            continue
        rec["cuts"] += 1
        dur = float(cut["seconds"])
        tau1 = UNIT_M1 * dur - UNIT_M0 * dur
        for i, _u in enumerate(units):
            rec["units"] += 1
            bobs = []
            f_half = f_full = None
            for k in range(int(round((tau1 + UNIT_FADE_S + 0.3) * FPS)) + 1):
                tau = k / FPS
                ps = unit_pose(tau, UNIT_FADE_S, tau1, seed=i * 0.73)
                rec["max_tilt"] = max(rec["max_tilt"], abs(ps["rot"]))
                rec["scale_min"] = min(rec["scale_min"], ps["scale"])
                rec["scale_max"] = max(rec["scale_max"], ps["scale"])
                rec["squash_sx"] = max(rec["squash_sx"], ps["sx"])
                rec["squash_sy"] = min(rec["squash_sy"], ps["sy"])
                rec["dust_max"] = max(rec["dust_max"], ps["dust"])
                rec["ring_max"] = max(rec["ring_max"], ps["ring"])
                bobs.append(abs(ps["bob"]))
                if f_half is None and ps["alpha"] >= 0.5:
                    f_half = tau
                if f_full is None and ps["alpha"] >= 0.99:
                    f_full = tau
                if tau <= 0.30:
                    rec["pop_from"] = min(rec["pop_from"], ps["scale"])
                    rec["pop_over"] = max(rec["pop_over"], ps["scale"])
                if abs(tau - tau1) < 0.5 / FPS:
                    rec["land_from"] = max(rec["land_from"], ps["scale"])
            rec["bounce_pp"] = max(rec["bounce_pp"], (max(bobs) - min(bobs)) if bobs else 0.0)
            rec["fade_half"] = max(rec["fade_half"], f_half or 0.0)
            rec["fade_full"] = max(rec["fade_full"], f_full or 0.0)
            rec["slide_mid"] = max(rec["slide_mid"], abs(unit_slide_u(tau1 / 2, 0.0, tau1) - 0.5))
            rec["slide_end"] = max(rec["slide_end"], abs(unit_slide_u(tau1 * 1.4, 0.0, tau1) - 1.0))
    for k in ("max_tilt", "bounce_pp", "squash_sx", "squash_sy", "pop_from", "pop_over",
              "land_from", "dust_max", "ring_max", "scale_min", "scale_max",
              "fade_half", "fade_full", "slide_mid", "slide_end"):
        rec[k] = round(rec[k], 3)
    return rec


def qc_sub_overlap(R: Renderer, tl: dict) -> dict:
    """자막 동시 2구문 검사 — **전편 전 프레임**(30fps)에서 그려지는 구문 수를 센다.

    `Subtitle.chunks_drawn()` 는 `draw()` 가 쓰는 것과 같은 함수다 — 그리기와 측정이
    갈라지지 않으므로 '0 프레임'이 곧 화면의 사실이다. 2026-11-24 (6차) 지시 ③.
    """
    frames = bad = 0
    max_n = 0
    switches = 0
    examples = []
    for cut in R.doc["cuts"]:
        tlc = R.tlby[cut["n"]]
        sub = R.subs[cut["n"]]
        f0 = int(round(tlc["t0"] * FPS))
        f1 = int(round(tlc["t1"] * FPS))
        prev = None
        for f in range(f0, f1):
            local = f / FPS - tlc["t0"]
            d = sub.chunks_drawn(local)
            frames += 1
            max_n = max(max_n, len(d))
            if len(d) > 1:
                bad += 1
                if len(examples) < 5:
                    examples.append(dict(cut=cut["n"], t=round(f / FPS, 3), chunks=d))
            if prev is not None and d != prev:
                switches += 1
            prev = d
    return dict(frames=frames, overlap_frames=bad, max_chunks=max_n,
                chunk_switches=switches, examples=examples)


def qc_cut_entry(R: Renderer, tl: dict) -> dict:
    """컷 진입 공백 측정 — 컷 시작 뒤 **첫 자막**·**첫 유닛**이 몇 초에 뜨는가.

    2026-11-24 (6차) 지시 ⑥: 컷2 가 6.5초에 시작했는데 첫 자막이 7.32초, 첫 유닛이 7.6초라
    0.8초 넘게 휑했다. 이제 이어지는 컷은 0.20초 안에 자막이, 0.45초 안에 유닛이 들어온다.
    """
    rows = []
    for cut in R.doc["cuts"]:
        tlc = R.tlby[cut["n"]]
        sub = R.subs[cut["n"]]
        first_sub = sub.items[0]["onset"] if sub.items else None
        first_unit = None
        if cut.get("units"):
            dur = float(cut["seconds"])
            span = UNIT_M1 * dur - UNIT_M0 * dur
            for k in range(int(round(dur * FPS))):
                tau = k / FPS - UNIT_M0 * dur
                if unit_pose(tau, UNIT_FADE_S, span)["alpha"] > 0.02:
                    first_unit = k / FPS
                    break
        rows.append(dict(cut=cut["n"], first_sub=round(first_sub, 3) if first_sub is not None else None,
                         first_unit=round(first_unit, 3) if first_unit is not None else None))
    tail = [r for r in rows if r["cut"] != rows[0]["cut"]] if rows else []
    subs = [r["first_sub"] for r in tail if r["first_sub"] is not None]
    unis = [r["first_unit"] for r in rows if r["first_unit"] is not None]
    return dict(per_cut=rows,
                max_sub_after_entry=round(max(subs) if subs else 0.0, 3),
                max_unit_entry=round(max(unis) if unis else 0.0, 3),
                first_cut_sub=rows[0]["first_sub"] if rows else None)


def qc_unit_shadow(R: Renderer, tl: dict) -> dict:
    """유닛 합성 결과만으로 **발밑 그림자 0px** 을 잰다 — 장면 없이 단색 캔버스.

    스프라이트 바닥(발끝) 아래로 알파가 남아 있으면 그림자가 있다는 뜻이다.
    (예전 `ut["ground"]` 타원은 발끝 아래 40~90px 까지 깔렸다.)
    """
    rows = []
    for cut in R.doc["cuts"]:
        if cut["scene"] != "map" or not cut.get("units"):
            continue
        u = cut["units"][0]
        ut = R.unit_tile(u["asset_id"], UNIT_H * float(u["h"]) * S)
        for tau in (0.06, 0.12, 0.25, 0.60, 1.40):
            canvas = Image.new("RGBA", (ut["w"] * 2, ut["h"] * 4), (0, 0, 0, 0))
            cx, cy = ut["w"], ut["h"] * 3
            ps = unit_pose(tau, UNIT_FADE_S, 1.40, seed=0)
            got = composite_unit(canvas, ut, cx, cy, ps, cache={})
            a = np.asarray(canvas.getchannel("A"))
            y0 = int(cy) + 5
            below = a[y0:, :]
            nb = int((below > 8).sum())
            ys = np.where((a > 8).any(axis=1))[0]
            lowest = int(ys.max()) - int(cy) if ys.size else 0
            rows.append(dict(cut=cut["n"], t=round(tau, 2), below_px=nb,
                             lowest_px=lowest, h_px=round(got["h"] / S, 1),
                             w_px=round(got["w"] / S, 1), alpha=round(got["alpha"], 3)))
    # 편차는 **같은 유닛(같은 배율)** 안에서만 잰다 — 컷마다 h 스케일이 다른 것은 정상이다
    by_cut = {}
    for r in rows:
        if r["alpha"] >= 0.99:
            by_cut.setdefault(r["cut"], []).append(r)
    h_sp = [max(x["h_px"] for x in v) - min(x["h_px"] for x in v) for v in by_cut.values() if v]
    w_sp = [max(x["w_px"] for x in v) - min(x["w_px"] for x in v) for v in by_cut.values() if v]
    first = next(iter(by_cut.values()), [])
    return dict(samples=len(rows), below_px_max=max([r["below_px"] for r in rows] or [0]),
                lowest_px_max=max([r["lowest_px"] for r in rows] or [0]),
                h_spread=round(max(h_sp) if h_sp else 0.0, 3),
                w_spread=round(max(w_sp) if w_sp else 0.0, 3),
                h_px=round(first[0]["h_px"], 1) if first else 0.0, rows=rows)


def _lum(img: Image.Image) -> np.ndarray:
    a = np.asarray(img.convert("RGB"), np.float32) / 255.0
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def qc_dawn_grade(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """밤/새벽 그레이딩 — 바다·지형 경계 분리, 하이라이트/섀도 클리핑."""
    cuts = [c for c in R.doc["cuts"]
            if any(i.get("fx") == "fx_day_night_dawn" for i in c.get("fx", []))]
    checks = []
    for cut in cuts:
        tlc = R.tlby[cut["n"]]
        for frac in (0.35, 0.75):
            t = tlc["t0"] + tlc["dur"] * frac
            if _scope(limit, t):
                checks.append((cut, tlc, t))
    if not checks:
        return dict(present=False)
    idx = [min(int(round(t * FPS)), tl["nframes"] - 1) for _, _, t in checks]
    frames = grab(p, idx, outdir, tag="grade")
    out = []
    for (cut, tlc, t), fi in zip(checks, idx):
        im = Image.open(frames[fi]).convert("RGB")
        a = np.asarray(im, np.float32) / 255.0
        L = _lum(im)[int(380 * S / 1.5):]        # 헤더 아래 지도 영역만
        a = a[int(380 * S / 1.5):]
        water = (a[..., 2] - a[..., 0]) > 0.035
        land = ~water
        lw = float(L[water].mean()) if water.any() else 0.0
        ll = float(L[land].mean()) if land.any() else 0.0
        hi = float((L > 0.97).mean())
        lo = float((L < 0.015).mean())
        out.append(dict(cut=cut["n"], t=round(fi / FPS, 2), sea_luma=round(lw, 3),
                        land_luma=round(ll, 3), sep=round(abs(ll - lw), 3),
                        clip_hi=round(hi, 4), clip_lo=round(lo, 4),
                        spread=round(float(np.percentile(L, 97) - np.percentile(L, 5)), 3)))
    return dict(present=True, samples=out,
                min_sep=min(o["sep"] for o in out),
                max_clip_hi=max(o["clip_hi"] for o in out),
                max_clip_lo=max(o["clip_lo"] for o in out),
                min_spread=min(o["spread"] for o in out))


def qc_sea_land(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """P0② — 바다/육지 luma 분리 · 바다 색 · 클리핑. 그레이딩 **전/후**를 같이 잰다.

    '전'은 같은 시각의 판을 그레이딩 없이 합성한 값, '후'는 인코드된 최종 프레임 값이다.
    → 분리가 얼마나 벌어졌는지, 클리핑이 늘지 않았는지를 숫자로 못 박는다.
    """
    checks = []
    for cut in R.doc["cuts"]:
        if cut["scene"] != "map":
            continue
        tlc = R.tlby[cut["n"]]
        for frac in (0.35, 0.80):
            t = tlc["t0"] + tlc["dur"] * frac
            if _scope(limit, t) and t < tlc["t1"] - 0.10:
                checks.append((cut, tlc, t))
    if not checks:
        return dict(present=False)
    idx = [min(int(round(t * FPS)), tl["nframes"] - 1) for _, _, t in checks]
    frames = grab(p, idx, outdir, tag="sealand")

    out = []
    for (cut, tlc, t), fi in zip(checks, idx):
        dec = Image.open(frames[fi]).convert("RGB").crop((0, 430, W, 1566))
        rec = dict(cut=cut["n"], t=round(fi / FPS, 2), **_sea_land_stats(dec))
        base = (R.plate_stats.get(cut["n"]) or {}).get("raw") or {}
        plate = (R.plate_stats.get(cut["n"]) or {}).get("graded") or {}
        rec["plate_before"] = {k: base.get(k) for k in ("sep", "sea_luma", "sea_hex")}
        rec["plate_after"] = {k: plate.get(k) for k in ("sep", "sea_luma", "sea_hex")}
        rec["sep_gain_plate"] = round((plate.get("sep") or 0) - (base.get("sep") or 0), 3)
        rec["clip_hi_delta_pp"] = round(100.0 * ((plate.get("clip_hi") or 0) - (base.get("clip_hi") or 0)), 4)
        rec["clip_lo_delta_pp"] = round(100.0 * ((plate.get("clip_lo") or 0) - (base.get("clip_lo") or 0)), 4)
        out.append(rec)
    return dict(present=True, target="#00394D", samples=out,
                min_sep=min(o["sep"] for o in out),
                min_sep_gain=min(o["sep_gain_plate"] for o in out),
                min_sea_dist=max(o["sea_dist"] or 0 for o in out),
                max_clip_hi=max(o["clip_hi"] for o in out),
                max_clip_lo=max(o["clip_lo"] for o in out),
                max_clip_hi_delta_pp=max(o["clip_hi_delta_pp"] for o in out),
                max_clip_lo_delta_pp=max(o["clip_lo_delta_pp"] for o in out))


def qc_post(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """P0① — 블룸·비네트가 '약하게' 걸렸는지, 글자가 여전히 선명한지 실측.

    같은 시각의 **후처리 전 합성**(compose)과 **디코드 프레임**을 1080 그리드에서 맞대어
    밝기 상승(블룸)·모서리 감쇠(비네트)·기울기 에너지(선명도)를 직접 잰다.
    """
    checks = []
    for cut in R.doc["cuts"]:
        tlc = R.tlby[cut["n"]]
        for frac in (0.10, 0.55):
            t = tlc["t0"] + tlc["dur"] * frac
            if _scope(limit, t) and t < tlc["t1"] - 0.12:
                checks.append((cut, tlc, t))
    if not checks:
        return dict(present=False)
    idx = [min(int(round(t * FPS)), tl["nframes"] - 1) for _, _, t in checks]
    frames = grab(p, idx, outdir, tag="post")
    out = []
    for (cut, tlc, t), fi in zip(checks, idx):
        pre_full = compose(R, cut, tlc, fi / FPS)[0].convert("RGB")   # 후처리 전 (UI 포함)
        pre = pre_full.resize((W, H), Image.LANCZOS)
        dec = Image.open(frames[fi]).convert("RGB")
        Lp, Ld = _lum(pre), _lum(dec)
        m = slice(int(430), int(1566))                          # 지도 영역
        gain = (Ld - Lp)[m]
        # 자막 밴드 (블룸 의도적 제외 구간)
        b0, b1 = int(BAND_BLOOM_OFF[0]), int(BAND_BLOOM_OFF[1])
        gainb = (Ld - Lp)[b0:b1]
        # 모서리 비네트 (좌상·우하 모서리 vs 중앙)
        def patch(L, x0, y0, w=110, h=110):
            return float(L[y0:y0 + h, x0:x0 + w].mean())
        corners = np.mean([patch(Ld, 6, 470), patch(Ld, W - 116, 470),
                           patch(Ld, 6, H - 460), patch(Ld, W - 116, H - 460)])
        centr = patch(Ld, W // 2 - 55, 900)
        c_p = np.mean([patch(Lp, 6, 470), patch(Lp, W - 116, 470),
                       patch(Lp, 6, H - 460), patch(Lp, W - 116, H - 460)])
        c_c = patch(Lp, W // 2 - 55, 900)
        # 선명도: 기울기 에너지 (같은 해상도 끼리)
        def grad(L):
            gx = np.abs(np.diff(L, axis=1)).mean()
            gy = np.abs(np.diff(L, axis=0)).mean()
            return float(gx + gy)
        # 블룸의 영향만 보는 지표 — 같은 해상도(캔버스)에서 후처리 전/후 기울기 에너지
        sharp_p0 = grad(_lum(post_process(pre_full, bloom=True))) / max(1e-6, grad(_lum(pre_full)))
        # 블룸은 '모듈이 실제로 얹은 레이어'로 잰다 (비네트·인코드와 섞이지 않게)
        gl = _bloom_small(np.asarray(pre.convert("RGB"))) * _post_fields()["ex3"] * BLOOM_STRENGTH
        gl = np.clip(gl, 0.0, 1.0)
        gL = gl[..., 0] * 0.299 + gl[..., 1] * 0.587 + gl[..., 2] * 0.114
        b0s = int(BAND_BLOOM_OFF[0] / H * gL.shape[0])
        b1s = int(BAND_BLOOM_OFF[1] / H * gL.shape[0])
        out.append(dict(cut=cut["n"], t=round(fi / FPS, 2),
                        bloom_gain=round(float(gL.mean()), 5),
                        bloom_gain_p999=round(float(np.percentile(gL, 99.9)), 4),
                        bloom_gain_max=round(float(gL.max()), 4),
                        bloom_gain_sub_band=round(float(gL[b0s:b1s].mean()), 5),
                        post_delta=round(float(gain.mean()), 5),
                        post_delta_sub_band=round(float(gainb.mean()), 5),
                        vignette_corner_ratio=round((corners / max(1e-6, centr))
                                                    / max(1e-6, c_p / max(1e-6, c_c)), 3),
                        sharp_ratio=round(sharp_p0, 4),
                        sharp_decode=round(grad(Ld) / max(1e-6, grad(Lp)), 3),
                        clip_hi=round(float((Ld > 0.97).mean()), 5),
                        clip_lo=round(float((Ld < 0.015).mean()), 5)))
    return dict(present=True, samples=out,
                strength=BLOOM_STRENGTH, vignette=VIG,
                bloom_gain=round(float(np.mean([o["bloom_gain"] for o in out])), 5),
                bloom_max_local=max(o["bloom_gain_max"] for o in out),
                sub_band_gain=round(max(o["bloom_gain_sub_band"] for o in out), 5),
                post_delta=round(float(np.mean([o["post_delta"] for o in out])), 5),
                sharp_min=min(o["sharp_ratio"] for o in out),
                corner_dark=round(min(o["vignette_corner_ratio"] for o in out), 3),
                max_clip_hi=max(o["clip_hi"] for o in out),
                max_clip_lo=max(o["clip_lo"] for o in out))


def qc_roles(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """P0③ — 3색 역할 분리: 역할색이 '있어야 할 사건' 자리에 실제로 있었는지."""
    jobs = []
    for cut in R.doc["cuts"]:
        tlc = R.tlby[cut["n"]]
        if cut.get("opening"):
            jobs += [("cyan", "opening 46", cut, tlc["t0"] + 0.20),
                     ("red", "opening 1", cut, tlc["t0"] + 0.20)]
        for b in cut.get("beats", []):
            if b.get("kind") == "counter":
                jobs.append(("cyan", f"counter {b.get('from')}→{b.get('to')}", cut,
                             tlc["t0"] + float(b["t"]) + 0.55))
            if b.get("kind") == "fall":
                # X 를 그리지 않는 함락 표시(x=False)는 붉은 링을 잰다 — 역할색이 사라진 게 아니다
                jobs.append(("red", "fall X" if b.get("x", True) else "fall ring", cut,
                             tlc["t0"] + float(b["t"]) + (0.45 if b.get("x", True) else 0.22)))
        roles = {q["role"] for q in cut.get("pins", [])}
        if "origin" in roles and (roles & {"target", "arrival"}):
            jobs.append(("gold", "route", cut, tlc["t0"] + arrow_window(cut)[1]))
        if tlc["words"]:
            jobs.append(("gold", "karaoke", cut,
                         (tlc["speech_start"] + tlc["speech_end"]) / 2))
    jobs = [j for j in jobs if _scope(limit, j[3])]
    if not jobs:
        return dict(present=False, expected={})
    idx = [min(int(round(j[3] * FPS)), tl["nframes"] - 1) for j in jobs]
    frames = grab(p, idx, outdir, tag="roles")
    rows = []
    for role, where, cut, t, fi in [(j[0], j[1], j[2], j[3], i) for j, i in zip(jobs, idx)]:
        a = np.asarray(Image.open(frames[fi]).convert("RGB"), np.int16)
        col = np.array(ROLE[role], np.int16)
        near = (np.abs(a - col) <= ROLE_TOL).all(axis=2)
        if where == "fall ring":        # 반투명 링은 지형과 섞인다 — 상대 색(붉음)으로 센다
            near = (a[..., 0] > 105) & ((a[..., 0] - a[..., 1]) > 40) & ((a[..., 0] - a[..., 2]) > 30)
        rows.append(dict(role=role, where=where, cut=cut["n"], t=round(fi / FPS, 2),
                         px=int(near.sum()), hex=ROLE_HEX[role]))
    need = {"red": 120, "cyan": 120, "gold": 80}
    ok = [r for r in rows if r["px"] >= need[r["role"]]]
    return dict(present=True, tol=ROLE_TOL, colors=ROLE_HEX,
                rows=rows, ok=len(ok), total=len(rows),
                misses=[r for r in rows if r["px"] < need[r["role"]]])


def qc_hook(R: Renderer, tl: dict, limit=None) -> dict:
    """P0④ — 0~3초 다단 줌 단 수와 첫 어절 자막 시각."""
    cut = next((c for c in R.doc["cuts"] if c["n"] in HOOK_CUTS or c.get("opening")), None)
    if cut is None:
        return dict(present=False)
    tlc = R.tlby[cut["n"]]
    win = R.window(cut)
    base = (win["lon1"] - win["lon0"])
    samples = []
    for k in range(0, 61):
        t = k * 0.05
        if not _scope(limit, t):
            break
        cam = R.cam_for(cut, t, t)
        samples.append(dict(t=round(t, 2), span=round(cam.x_span / base, 4)))
    # 단(stage): 방향이 바뀌는 지점 = 다단 줌의 단
    keys = []
    stages = GGT_HOOK_STAGES if GGT_ON else HOOK_STAGES
    for t0, _v in stages:
        if _scope(limit, t0):
            cam = R.cam_for(cut, t0, t0)
            keys.append(dict(t=t0, span=round(cam.x_span / base, 4)))
    spans = [k["span"] for k in keys]
    steps = [round(abs(b - a), 4) for a, b in zip(spans, spans[1:])]
    sub = R.subs[cut["n"]]
    first = sub.items[0]["onset"] if sub.items else None
    return dict(present=True, cut=cut["n"],
                stages=len(keys), keyframes=keys, steps=steps,
                swing=round((max(spans) - min(spans)) if spans else 0.0, 4),
                min_step=round(min(steps[:-1]) if len(steps) > 1 else (steps[0] if steps else 0.0), 4),
                first_sub_s=round(first, 3) if first is not None else None,
                opening_present=bool(cut.get("opening")))


# ============================================================  9b-2. P1 3종 QC
def qc_p1(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """GGT P1 3종 실측 — ① 경로 라벨 잉크 ② 스탬프 적색 화소 ③ 그레인 진폭(MAD %).

    ① · ② 는 **인코드된 MP4 를 다시 디코드**해 그 자리에 실제로 글자/붉은 잉크가
    몇 픽셀 있는지를 세고, ③ 은 같은 시각을 그레인 ON/OFF 로 두 번 합성해 차이의
    평균 절대값을 밝기 % 로 잃는다(자막ŇUI 를 얹기 전 장면만 비교).
    """
    jobs = []
    for cut in R.doc["cuts"]:
        tlc = R.tlby[cut["n"]]
        lab = route_label_of(cut, {q["role"]: q for q in cut.get("pins", [])})
        if lab:
            a0, a1 = arrow_window(cut)
            t = tlc["t0"] + a0 + (a1 - a0) * lab["at"] + 0.25
            if _scope(limit, t):
                jobs.append(dict(cut=cut["n"], kind="label", t=t, text=lab["text"]))
            t2 = tlc["t0"] + a1 + 0.18
            if _scope(limit, t2):
                jobs.append(dict(cut=cut["n"], kind="tip", t=t2, text="arrowhead glow"))
        for it in cut.get("strikes", []):
            t = tlc["t0"] + float(it.get("t", 0.0)) + 0.62
            if _scope(limit, t):
                jobs.append(dict(cut=cut["n"], kind="strike", t=t,
                                 text=(it.get("label") or it.get("kind", "x"))))
    res = []
    if jobs:
        idx = [min(int(round(j["t"] * FPS)), tl["nframes"] - 1) for j in jobs]
        got = grab(p, idx, outdir, tag="p1")
        for j, fi in zip(jobs, idx):
            cut = R.cutby[j["cut"]]
            tlc = R.tlby[j["cut"]]
            _, _, scene, _ = frame(R, cut, tlc, fi / FPS, bare=True)
            dec = np.asarray(Image.open(got[fi]).convert("RGB"), np.float32)
            base = np.asarray(scene.convert("RGB").resize((W, H), Image.LANCZOS), np.float32)
            if j["kind"] == "label":
                local = fi / FPS - tlc["t0"]
                cam = R.cam_for(cut, fi / FPS, local)
                a0, a1 = arrow_window(cut)
                f = smooth((local - a0) / max(0.20, a1 - a0)) if local > a0 else 0.0
                geo = route_label_geom(cam, cut, {q["role"]: q for q in cut.get("pins", [])}, f)
                if geo is None:
                    res.append(dict(j, ink=0, ok=False, note="라벨이 화면에 없음"))
                    continue
                rect = geo["rect"]
                x0, y0, x1, y1 = [int(round(v)) for v in rect]      # dec 는 1080 그리드
                diff = np.abs(dec - base)[max(0, y0):y1, max(0, x0):x1].max(axis=2)
                ink = int((diff > 45).sum())
                # 2026-11-24 (6차): 주황 영토 위 판독 — 크림 잉크/배경 휘도비(WCAG)를 같이 잰다
                luma = (dec[max(0, y0):y1, max(0, x0):x1] * np.array([0.299, 0.587, 0.114])).sum(2) / 255.0
                base_l = (base[max(0, y0):y1, max(0, x0):x1]
                          * np.array([0.299, 0.587, 0.114])).sum(2) / 255.0
                # 판독성 두 가지를 같이 잰다:
                #   ① 글자 스트로크 대비 = 잉크(크림) p97 ÷ 스트로크(먹) p5 — 외곽선 글자의 실제 판독 근거
                #   ② 지형 대비 = 잉크 p97 ÷ 장면(UI 없는 판) 중앙값 — 채움색만의 대비(참고치)
                hi = float(np.percentile(luma, 97)) if luma.size else 0.0   # 크림 채움
                lo = float(np.percentile(luma, 2)) if luma.size else 0.0    # 먹 테두리(테두리 픽셀)
                ratio = (_lin(min(1.0, hi)) + 0.05) / (_lin(max(0.0, lo)) + 0.05)
                terr = float(np.median(base_l)) if base_l.size else 0.0
                ratio_terr = (_lin(min(1.0, hi)) + 0.05) / (_lin(max(0.0, terr)) + 0.05)
                res.append(dict(j, ink=ink, ok=ink >= 600, contrast=round(ratio, 2),
                                contrast_terrain=round(ratio_terr, 2),
                                rect=[round(v, 1) for v in rect],
                                note="크림 잉크 + 먹 스트로크 판독 실측 (스트로크 대비 / 지형 대비)"))
            elif j["kind"] == "tip":
                tgt = next((q for q in cut.get("pins", [])
                            if q["role"] in ("target", "arrival")), None)
                if tgt is None:
                    continue
                local = fi / FPS - tlc["t0"]
                cam = R.cam_for(cut, fi / FPS, local)
                tx, ty = cam.px(*tgt["coords"])
                tx, ty = tx / S, ty / S                             # dec 좌표 (1080 그리드)
                # 화살촉 반지름 70px disc 안에서 **장면 대비 잉크 면적**을 잰다 — 촉 머리(≈260px)만
                # 있으면 작고, 발광 halo 가 있으면 크게 늘어난다. 색 분류가 없어 영토·국경선에
                # 오염되지 않는다.
                rr = 90
                globals()["ARROW_HEAD_GLOW"] = True
                a_on = np.asarray(frame(R, cut, tlc, fi / FPS)[0].convert("RGB"), np.uint8)
                globals()["ARROW_HEAD_GLOW"] = False
                a_off = np.asarray(frame(R, cut, tlc, fi / FPS)[0].convert("RGB"), np.uint8)
                globals()["ARROW_HEAD_GLOW"] = True
                dif = np.abs(a_on.astype(np.int16) - a_off.astype(np.int16)).max(axis=2)
                dif = np.asarray(Image.fromarray(np.clip(dif, 0, 255).astype(np.uint8), "L")
                                 .resize((W, H), Image.BILINEAR), np.int16)
                ys_, xs_ = np.mgrid[0:H, 0:W]
                disc = ((xs_ - tx) ** 2 + (ys_ - ty) ** 2) <= rr * rr
                area = int(((dif > 6) & disc).sum())
                res.append(dict(j, radius_px=area, ok=area >= 700,
                                note="화살촉 글로우 ON/OFF 차이 면적(90px disc) — 다른 모든 요소는 상쇄"))
            else:
                local = fi / FPS - tlc["t0"]
                cam = R.cam_for(cut, fi / FPS, local)
                it = next((x for x in cut.get("strikes", [])
                           if (x.get("label") or x.get("kind", "x")) == j["text"]), None)
                geo = strike_geom(cam, it, local) if it else None
                if geo is None:
                    res.append(dict(j, red=0, ok=False, note="스탬프가 화면에 없음"))
                    continue
                r = geo["rect"]
                x0, y0, x1, y1 = [int(round(v)) for v in r]         # dec 는 1080 그리드
                a = dec[max(0, y0):y1, max(0, x0):x1]
                red = int(((a[..., 0] > 140) & ((a[..., 0] - a[..., 1]) > 50)
                           & ((a[..., 0] - a[..., 2]) > 40)).sum())
                res.append(dict(j, red=red, ok=red >= 400,
                                rect=[round(v, 1) for v in r], note="붉은 X·취소선 화소 실측"))
    # ---- ③ 그레인 진폭 (같은 시각 § ON/OFF 차이의 평균 절대값)
    grain = dict(present=False)
    cut = next((c for c in R.doc["cuts"] if c["scene"] == "map"), None)
    if cut is not None:
        tlc = R.tlby[cut["n"]]
        t = tlc["t0"] + min(1.4, tlc["dur"] * 0.30)
        try:
            g0 = R.grain
            R.grain = True
            a1 = np.asarray(frame(R, cut, tlc, t, bare=True)[0].convert("RGB"), np.float32)
            R.grain = False
            a0 = np.asarray(frame(R, cut, tlc, t, bare=True)[0].convert("RGB"), np.float32)
            R.grain = g0
            y0, y1, x0, x1 = int(300 * S), int(1100 * S), int(80 * S), int(1000 * S)
            a0c = a0[y0:y1, x0:x1]
            rel = float((a0c.mean() / 255.0) or 0.5)
            mad = float(np.abs(a1[y0:y1, x0:x1] - a0c).mean() / rel / 255.0 * 100.0)
            gstr = float(getattr(R, "grain_strength", 1.0) * PARCHMENT_GRAIN)
            grain = dict(present=True, cut=cut["n"], t=round(t, 2), mad_pct=round(mad, 2),
                         strength=round(gstr, 3),
                         ok=((0.05 <= mad <= 0.60) if GGT_ON else (1.5 <= mad <= 2.5)),
                         note="지도 판 그레인 ON/OFF 차이 평균절대값 ÷ 평균 밝기 (상대 진폭 %, 자막·UI 얹기 전)")
        except Exception as e:                      # 그레인 QC 는 정보용 — 실패해도 렌더를 막지 않는다
            R.grain = True
            grain = dict(present=False, error=str(e))
    return dict(jobs=res, ok=sum(1 for r in res if r["ok"]), total=len(res),
                labels=[r for r in res if r["kind"] == "label"],
                tips=[r for r in res if r["kind"] == "tip"],
                strikes=[r for r in res if r["kind"] == "strike"], grain=grain)


# ============================================================  9c. 깔끔판 4수정 QC
def _plate_pixels(im: Image.Image, y0: int = 380, y1: int = 1300) -> list:
    """'검은 판(카드)' 검출 — 중립(채널 편차<0.035) & 어두운(휘도<0.16) 픽셀의 행 프로파일.

    카드는 지형 위에서도 중립 어두운 판으로 남는다(9,11,16 @230 → 지형 위 ≈ (28,28,29)).
    행 방향으로 폭 150px 넘게 채워진 구간만 판으로 센다 — 글자 스트로크는 폭이 좁아 빠진다.
    반환: [(x0, y0, x1, y1, 픽셀수)] — 판이 없으면 [].
    """
    a = np.asarray(im.convert("RGB"), np.float32) / 255.0
    sx = im.width / W
    a = a[int(y0 * sx):int(min(im.height, y1 * sx))]
    L = a.mean(axis=2)
    sp = a.max(axis=2) - a.min(axis=2)
    m = (L < 0.16) & (sp < 0.035)
    rows = m.sum(axis=1)
    need = max(60, int(150 * sx))
    out, run = [], None
    for i, v in enumerate(rows):
        if v > need and run is None:
            run = i
        elif v <= need and run is not None:
            out.append((run, i))
            run = None
    if run is not None:
        out.append((run, rows.shape[0]))
    res = []
    for a1, b1 in [r for r in out if r[1] - r[0] >= max(20, int(40 * sx))]:
        cols = m[a1:b1].sum(axis=0)
        idx = np.where(cols > (b1 - a1) * 0.45)[0]
        res.append((round(idx.min() / sx), round((y0 * sx + a1) / sx),
                    round((idx.max() + 1) / sx), round((y0 * sx + b1) / sx), int(m[a1:b1].sum())))
    return res


def _header_band_rows(im: Image.Image) -> list:
    """헤더 밴드의 글자 줄 수 — 밝은 크림 잉크 행 밴드."""
    a = np.asarray(im.convert("RGB"), np.float32) / 255.0
    sx = im.width / W
    a = a[int(90 * sx):int(320 * sx), :int(1000 * sx)]
    L = a.mean(axis=2)
    white = (L > 0.80) & (a.max(-1) - a.min(-1) < 0.16)
    rows = white.sum(axis=1)
    bands, run = [], None
    for i, v in enumerate(rows):
        if v >= max(4, int(6 * sx)) and run is None:
            run = i
        elif v < max(4, int(6 * sx)) and run is not None:
            bands.append((run, i))
            run = None
    if run is not None:
        bands.append((run, rows.shape[0]))
    return [(round((90 * sx + a1) / sx), round((90 * sx + b1) / sx))
            for a1, b1 in bands if b1 - a1 >= 4]


def qc_clean_look(R: Renderer, tl: dict, frames: list, limit=None) -> dict:
    """깔끔판 4수정 실측 — 상단 1줄 · 카드 0px · 자막 밴드 · 영토 채색.

    frames: [(t, PIL.Image)] — 이미 합성된 화면(1080 그리드 권장). MP4 를 디코드해 넣거나
    정지 시트에서 그대로 넣는다.
    """
    heads, cards, subs = [], [], []
    for t, im in frames:
        cut = next((c for c in R.doc["cuts"]
                    if tl["cuts"][c["n"] - 1]["t0"] <= t < tl["cuts"][c["n"] - 1]["t1"]), None)
        if cut is None:
            continue
        hd = R.header(cut)
        heads.append(dict(cut=cut["n"], t=round(t, 2), lines=len(hd["rects"]),
                          top=round(hd["rects"][0][1], 1) if hd["rects"] else 0.0,
                          bot=round(hd["rects"][-1][3], 1) if hd["rects"] else 0.0,
                          bands=_header_band_rows(im)))
        pl = _plate_pixels(im)
        cards.append(dict(cut=cut["n"], t=round(t, 2), plates=len(pl), px=sum(p[4] for p in pl)))
        rect = R.subs[cut["n"]].rect
        sub = R.subs[cut["n"]]
        t0c = tl["cuts"][cut["n"] - 1]["t0"]
        # 자막이 실제로 떠 있는 프레임만 잰다 (컷 리드 구간은 빈 밴드 → 대비 의미 없음)
        if rect[2] > rect[0] and sub.items and (t - t0c) >= sub.items[0]["onset"] - 1e-6:
            subs.append(dict(cut=cut["n"], t=round(t, 2), **_sub_band_metrics(im, rect)))
    terr = {n: st.get("territory") for n, st in R.plate_stats.items()}
    terr_map = {n: v for n, v in terr.items()
                if v and v.get("present") and next((c for c in R.doc["cuts"]
                                                   if c["n"] == n), {}).get("scene") == "map"}
    scoped = [c for c in R.doc["cuts"]
              if limit is None or tl["cuts"][c["n"] - 1]["t0"] < limit]
    missing = [c["n"] for c in scoped if c["scene"] == "map" and c["n"] not in terr_map]
    return dict(present=True, header=heads, cards=cards, sub=subs, territory=terr_map,
                territory_missing=missing,
                header_max_lines=max([h["lines"] for h in heads] or [0]),
                header_top=min([h["top"] for h in heads] or [0]),
                card_max_px=max([c["px"] for c in cards] or [0]),
                sub_top=min([s["top"] for s in subs] or [0]),
                sub_bot=max([s["bot"] for s in subs] or [0]),
                sub_contrast_min=round(min([s["contrast"] for s in subs] or [0]), 2),
                terr_fill_min=round(min([v["fill_frac"] for v in terr_map.values()] or [0]), 4),
                terr_count=len(terr_map))


def _sub_band_metrics(im: Image.Image, rect) -> dict:
    """자막 밴드 실측 — 잉크 행·잉크 폭 안에서만 대비를 잰다.

    2026-11-24 (5차): 예전에는 알약 rect 전체의 96/10 백분위를 썼는데, 짧은 구문(한 줄에
    3글자)일 때 빈 잔디밭·모래가 10 백분위를 차지해 대비가 1.6:1 로 떨어졌다(글자는 멀쩡).
    이제 밝은 잉크가 있는 **행과 열 범위**로 좁혀 그 안의 흰 글자 획 vs 먹 스트로크를 잰다.
    """
    sx = im.width / W
    x0, y0, x1, y1 = [int(round(v * sx)) for v in rect]
    a = np.asarray(im.convert("RGB").crop((x0, y0, x1, y1)), np.float32) / 255.0
    L = a.mean(axis=2)
    rows = (L > 0.72).sum(axis=1)
    idx = np.where(rows >= max(6, int(8 * sx)))[0]
    if not idx.size:
        return dict(top=round(rect[1]), bot=round(rect[3]), contrast=0.0)
    ink_rows = L[idx.min():idx.max() + 1]
    cols = (ink_rows > 0.72).sum(axis=0)
    cidx = np.where(cols >= max(2, int(2 * sx)))[0]
    band = ink_rows[:, cidx.min():cidx.max() + 1] if cidx.size else ink_rows
    hi = float(np.percentile(band, 98))
    lo = float(np.percentile(band, 6))
    return dict(top=round(rect[1] + idx.min() / sx),
                bot=round(rect[1] + (idx.max() + 1) / sx),
                contrast=round((_lin(hi) + 0.05) / (_lin(lo) + 0.05), 2))


def qc_clean_from_video(R: Renderer, tl: dict, p: Path, outdir: Path, limit=None) -> dict:
    """인코드된 MP4 에서 표본 프레임을 뽑아 깔끔판 QC 를 잰다 (컷 시작 + 카운터 직후)."""
    picks = []
    for cut in R.doc["cuts"]:
        tlc = tl["cuts"][cut["n"] - 1]
        if limit and tlc["t0"] >= limit:
            continue
        # 자막 대비는 **자막이 완전히 켜진 뒤**에 잰다 — 컷 진입 디졸브·페이드 구간을 재면
        #   실제로는 멀쩡한 자막이 4.4:1 처럼 낮게 나온다 (측정 시점 오류).
        picks.append(tlc["t0"] + min(max(0.24, float(tlc.get("lead", 0.0)) + 0.35),
                                     tlc["dur"] * 0.5))
        for b in cut.get("beats", []):
            if b.get("kind") == "counter":
                t = tlc["t0"] + float(b.get("t", 0)) + 0.45
                if limit is None or t < limit - 0.05:
                    picks.append(t)
    if not picks:
        return dict(present=False)
    idx = [max(0, min(int(round(t * FPS)), tl["nframes"] - 1)) for t in picks]
    got = grab(p, idx, outdir, tag="clean")
    frames = [(fi / FPS, Image.open(got[fi]).convert("RGB")) for fi in idx]
    out = qc_clean_look(R, tl, frames, limit=limit)
    out["mode"] = "video"
    return out


def build_gates(R: Renderer, tl: dict, rep: dict) -> dict:
    """실측 → 합격/불합격 게이트 표. 시트·최종 보고에 그대로 싣는다."""
    g = []

    def add(name, value, ok, target, note=""):
        g.append(dict(gate=name, value=value, target=target, pass_=bool(ok), note=note))

    st = rep["stillness"]
    add("정지(동일) 프레임", st["freeze_frames"], st["freeze_frames"] == 0, "0",
        "연속 디코드 프레임 완전 중복 0 (등속 크리프 + 필름 그레인)")
    add("최장 정체 구간", f"{st['max_static_run_s']:.2f}s", st["max_static_run_s"] <= 2.0, "≤ 2.0s",
        "2 % 미만 변화 구간 — 비트·자막 단어가 그 안에 화면을 바꾼다")
    bd = st["cut_boundary_diffs"] or [0]
    ratio = round(max(bd) / max(1e-6, st["median_diff"]), 2)
    add("컷 경계 카메라 점프", f"max {max(bd):.2f} (Δ중앙값 {st['median_diff']:.3f} × {ratio})",
        ratio <= 40.0, "디졸브로 흘러 단일 프레임 스파이크 없음",
        f"전환 {TRANS_S}s 크로스디졸브 + 줌 스루 · 경계 프레임 차이 최대 {max(bd):.2f}")

    sub = rep["subtitle"]
    add("자막 폰트 크기", f"{sub['size']:.0f}px",
        (37.0 <= sub["size"] <= 43.0) if GGT_ON else (sub["size"] >= 64.0),
        "37~43px (GGT 문장형)" if GGT_ON else "≥ 64px",
        "실제 GGT 자막 환산값 — 한 줄 문장, 가벼운 흰 산세리프" if GGT_ON
        else "박스 없는 한 블록 (64~72px 창)")
    geo = sub.get("geometry") or {}
    if geo:
        add("자막 전 컷 고정 크기",
            f"{sub['size']:.1f}px × {len(geo['per_cut'])}컷 · 편차 {geo['size_spread']:.2f}px",
            geo["size_spread"] <= 0.005
            and abs(sub["size"] - (GGT_SUB_SIZE if GGT_ON else SUB_SIZE)) < 0.01,
            f"{GGT_SUB_SIZE:.0f}px 고정 · 편차 0.00px" if GGT_ON else "편차 0.00px",
            "컷별 축소(_fit_size) 폐지 — SUB_SIZE 하나")
        add("자막 전 컷 고정 y",
            f"base_y {geo['per_cut'][0]['base_y']:.1f}px · 편차 {geo['base_y_spread']:.2f}px "
            f"(caph 편차 {geo['caph_spread']:.2f})",
            geo["base_y_spread"] <= 0.005, "편차 0.00px",
            "SUB_CAP_TOP + 고정 caph — 팝·현재단어 확대(크기 변화)도 꺼서 asc_px 흔들림 0")
        add("자막 구문 폭",
            f"최대 {geo['max_width']:.0f}px (한도 {SUB_MAX_W:.0f} · 초과 {geo['over_max_w']}건 · "
            f"분할 {geo['splits']}회)",
            geo["over_max_w"] == 0, "≤ 920px",
            "폰트를 줄이지 않고 920px 초과 구문을 2~3 단어로 자동 분할")
    add("자막 단어/구문", f"{sub['max_words_per_line']} 단어 최대 (구문 {sub['chunks_total']}개)",
        (2 <= sub["max_words_per_line"] <= GGT_SUB_WORDS) if GGT_ON
        else (2 <= sub["max_words_per_line"] <= 4),
        f"2~{GGT_SUB_WORDS} 단어 (문장형)" if GGT_ON else "2~4 단어",
        "GGT 는 5~7 단어 문장 구문 — 3단어 카라오케 금지" if GGT_ON
        else "TTS 낭독 문장을 그대로 2~4 단어씩 끊는다")
    add("자막 대비비", f"{sub['sync']['contrast_min']:.1f}:1", sub["sync"]["contrast_min"] >= 4.5,
        "≥ 4.5:1", "알약 없음 — 스트로크 5px 가 만든 잉크 대비 실측(WCAG)")
    add("자막 y≥1580 침범", f"{rep['bottom']['below_rects']}건", rep["bottom"]["below_rects"] == 0, "0")
    add("자막 싱크 오차", f"{sub['sync']['max_offset_frames']} 프레임",
        sub["sync"]["max_offset_frames"] == 0, "0 프레임",
        "낭독 시작 프레임 = 자막 점등 프레임")
    if not GGT_ON:                      # GGT 1:1 은 금빛 카라오케를 쓰지 않는다 (문장 자막)
        add("단어 금빛 점등", f"{sub['word_reveal']['ok']}/{sub['word_reveal']['words']}",
            sub["word_reveal"]["ok"] == sub["word_reveal"]["words"], "전 단어")
    ov = sub.get("overlap") or {}
    if ov:
        add("자막 동시 2구문", f"{ov['overlap_frames']} 프레임 / {ov['frames']} (최대 {ov['max_chunks']}구문)",
            ov["overlap_frames"] == 0 and ov["max_chunks"] <= 1, "0 프레임",
            f"하드 스왑 — 전편 {ov['frames']}프레임 실측 · 구문 전환 {ov['chunk_switches']}회")

    un = rep["units"]
    if not GGT_ON:
        add("유닛 최소 표시 높이", f"{un['min_h_px']}px ({un['min_h_pct']:.1f}% H)",
            un["min_h_px"] >= 96, "≥ 96px (5% H)",
        f"정사이즈 고정 — 등장 순간에도 {un.get('min_h_px_any', un['min_h_px'])}px (축소 0)")
    if not GGT_ON:
        add("유닛·배경 luma 분리", f"Δ {un['min_luma_delta']:.3f}",
            un["min_luma_delta"] >= 0.040, "≥ 0.04 (분리 막 적용 후)",
        "밝은 지형 = 먹 그림자 · 어두운 지형 = 금빛 림")
    add("유닛·라벨·자막 교차", f"{rep['crossings']['count']}건",
        rep["crossings"]["count"] == 0, "0",
        f"전 프레임 {rep['crossings']['frames']}장 · 유닛↔지명은 {UNIT_CLEAR:.0f}px 여유까지 위반")
    um = rep.get("unit_motion", {})
    if um and not GGT_ON:
        add("유닛 등장 팝(크기 변화)", f"{um['pop_from']:.2f} / {um['pop_over']:.2f} / {um['land_from']:.2f}",
            um["scale_min"] >= 0.999 and um["scale_max"] <= 1.001, "1.00 고정 (편차 0.000)",
            "0.45→1.12 팝·1.08 착지 반동 폐지")
        add("유닛 기울기·바운스·스쿼시", f"±{um['max_tilt']:.2f}° · {um['bounce_pp']:.1f}px · "
            f"{um['squash_sx']:.2f}×{um['squash_sy']:.2f}",
            um["max_tilt"] <= 0.001 and um["bounce_pp"] <= 0.001 and um["squash_sy"] >= 0.999,
            "0° · 0px · 1.00×1.00", "걸음 워들·발걸음 바운스·발 딛기 스쿼시 전부 제거")
        add("유닛 먼지·착지 링", f"{um['dust_max']:.2f} · {um['ring_max']:.2f}",
            um["dust_max"] <= 0.001 and um["ring_max"] <= 0.001, "0 · 0",
            "행군 먼지 3점·착지 링 폐지 — 지도 위를 더럽히지 않는다")
        add("유닛 알파 페이드인", f"0.50@{um['fade_half']:.2f}s → 1.00@{um['fade_full']:.2f}s",
            0.22 <= um["fade_full"] <= 0.28, f"{UNIT_FADE_S:.2f}s 페이드인",
            "크기 변화 없이 알파만 — 팝 대신 다큐식 등장")
        add("유닛 슬라이드 easing", f"mid {um['slide_mid']:.3f} · end {um['slide_end']:.3f}",
            um["slide_mid"] <= 0.001 and um["slide_end"] <= 0.001, "ease_in_out (중간 0.500)",
            "smoothstep 위치 곡선 — 프레임 간 좌표 점프 0")
    us = rep.get("unit_shadow", {})
    if us and not GGT_ON:
        add("유닛 발밑 그림자", f"발끝 아래 {us['below_px_max']}px · 최저 {us['lowest_px_max']}px",
            us["below_px_max"] == 0 and us["lowest_px_max"] <= 5, "0 px (발끝+5px 밖)",
            f"접지 타원 삭제 — 합성 결과 {us['samples']}표본 실측")
        add("유닛 크기 팽창(합성)", f"h {us['h_px']:.1f}px · 편차 {us['h_spread']:.2f}px",
            us["h_spread"] <= 0.01 and us["w_spread"] <= 0.01, "편차 0.00px",
            "페이드인·슬라이드 중 스프라이트 h/w 불변")
    ent = rep.get("cut_entry") or {}
    if ent.get("per_cut"):
        add("컷 진입 자막", f"이어지는 컷 최대 {ent['max_sub_after_entry']:.2f}s · 첫 컷 "
            f"{ent['first_cut_sub']:.2f}s" if ent.get("first_cut_sub") is not None else
            f"이어지는 컷 최대 {ent['max_sub_after_entry']:.2f}s",
            ent["max_sub_after_entry"] <= GAP_LEAD_CAP + 0.02, f"≤ {GAP_LEAD_CAP:.2f}s",
            "컷 전환 직후 무자막 공백 제거 (0.8s → 0.2s)")
        add("컷 진입 유닛", f"최대 {ent['max_unit_entry']:.2f}s", ent["max_unit_entry"] <= 0.25, "≤ 0.25s",
            f"UNIT_M0 {UNIT_M0:.2f} — 유닛이 컷 시작과 함께 알파로 등장(0.25s 완료)")

    gr = rep.get("grade", {})
    if gr.get("present"):
        add("밤/새벽 바다·지형 분리", f"Δluma {gr['min_sep']:.3f}", gr["min_sep"] >= 0.030,
            "≥ 0.03", "해안선 달빛 림 + 물/땅 다른 틴트")
        add("하이라이트 클리핑", f"{gr['max_clip_hi'] * 100:.2f}%", gr["max_clip_hi"] <= 0.005, "≤ 0.5%")
        add("섀도 클리핑", f"{gr['max_clip_lo'] * 100:.2f}%", gr["max_clip_lo"] <= 0.01, "≤ 1%")
    # ---- P0 (ggt_deep_channel_bible) — 4요소 실측
    p0 = rep.get("p0", {})
    bl = p0.get("bloom", {})
    if bl.get("present"):
        add("P0① 블룸 강도", f"화면 평균 +{bl['bloom_gain'] * 100:.2f}% · 국소 최대 +{bl['bloom_max_local'] * 100:.1f}%",
            0.0005 <= bl["bloom_gain"] <= 0.06 and bl["bloom_max_local"] <= 0.45,
            "평균 +0.05~6 % · 국소 ≤ +45 %", "얇고 밝은 구조(국경·경로·숫자)만 1패스 screen")
        add("P0① 비네트", f"모서리 ×{bl['corner_dark']:.3f}", 0.82 <= bl["corner_dark"] <= 0.98,
            "0.82~0.98", "가장자리만 부드럽게 — 중앙 무영향")
        add("P0① 글자·지형 선명도", f"기울기 에너지 ×{bl['sharp_min']:.3f} (모듈 내부)", bl["sharp_min"] >= 0.92,
            "≥ ×0.92", "screen 은 로컬 대비를 (1−b)만큼 낮춘다 — 블룸 최대 +13 % 에서 6 % 감소는 규격 내"
                       f" · 인코드 후 ×{min(o['sharp_decode'] for o in bl['samples']):.2f}")
        add("P0① 자막 밴드 블룸", f"{bl['sub_band_gain'] * 100:.2f}%", bl["sub_band_gain"] <= 0.005,
            "≤ 0.5 %", "카라오케 글자는 블룸 제외 (선명도·싱크QC 보호)")
    sl = p0.get("sea_land", {})
    if sl.get("present"):
        add("P0② 바다/육지 Δluma", f"{sl['min_sep']:.3f} (+{sl['min_sep_gain']:.3f})",
            sl["min_sep"] >= 0.10 and sl["min_sep_gain"] > 0.0, "≥ 0.10 · 그레이딩으로 증가",
            "짙은 청록 바다 vs 저채도 육지 (괄호 = 그레이딩 전 대비 증가분)")
        add("P0② 바다 색 #00394D", f"거리 {sl['min_sea_dist']:.1f}", sl["min_sea_dist"] <= 70, "≤ 70")
        add("P0② 하이라이트 클리핑", f"{sl['max_clip_hi'] * 100:.2f}% (전 {sl['max_clip_hi_delta_pp']:+.3f}%p)",
            sl["max_clip_hi_delta_pp"] <= 0.05 and sl["max_clip_hi"] <= 0.015, "증가 ≤ 0.05%p · 절대 ≤ 1.5%",
            "플레이트 베이스라인 유지 — 그레이딩이 날리지 않는다")
        add("P0② 섀도 클리핑", f"{sl['max_clip_lo'] * 100:.2f}% (전 {sl['max_clip_lo_delta_pp']:+.3f}%p)",
            sl["max_clip_lo_delta_pp"] <= 0.05 and sl["max_clip_lo"] <= 0.01, "증가 ≤ 0.05%p · 절대 ≤ 1%")
    ro = p0.get("roles", {})
    if ro.get("present"):
        add("P0③ 3색 역할", f"{ro['ok']}/{ro['total']} 자리", ro["ok"] == ro["total"], "전 자리",
            "빨강=위험/함락 · 금빛=경로·카라오케 · 시안=수치")
    hk = p0.get("hook", {})
    if hk.get("present"):
        if GGT_ON:
            add("GGT 0~3초 다단 줌", f"{hk['stages']}단 · 스윙 {hk['swing'] * 100:.0f}% "
                f"(단별 {', '.join(f'{s * 100:.0f}%' for s in hk['steps'])})",
                hk["stages"] >= 4 and hk["swing"] >= 0.20, "≥ 4단 · 스윙 ≥ 20%",
                "0.2s → 1.0s → 2.1s → 2.7s — 로그 스케일 Catmull-Rom 이라 단 경계에서 멈지 않는다")
        else:
            add("P0④ 오프닝 다단 줌", f"{hk['stages']}단 · 스윙 {hk['swing'] * 100:.0f}% "
                f"(단별 {', '.join(f'{s * 100:.0f}%' for s in hk['steps'])})",
                hk["stages"] >= 3 and hk["swing"] >= 0.10 and hk["min_step"] >= 0.05,
                "≥ 3단 · 스윙 ≥ 10% · 단별 ≥ 5%",
                "0~3초 스냅아웃 → 푸시인 → 정착 (실측 창 폭 변화)")
        add("P0④ 첫 어절 자막", f"{hk['first_sub_s']:.2f}s",
            hk["first_sub_s"] is not None and hk["first_sub_s"] <= 0.10, "≤ 0.10s",
            "0.0초부터 박스 없는 어절 자막")
    cl = p0.get("clean", {})
    if cl.get("present"):
        if GGT_ON:
            add("GGT 상단 고정 헤더", f"{cl['header_max_lines']}줄", cl["header_max_lines"] == 0, "0줄",
                "상단 헤더 타일 미생성 — 0~3초 훅 텍스트가 그 자리를 대신하고 이후 지도가 위까지 열린다")
            # 밴드 위치는 **자막 모델값**(컷별 cap y·하단)으로, 대비는 디코드 프레임으로 잰다.
            #   (디코드 잉크 행 검출은 밝은 모래를 잉크로 오인할 수 있어 위치 판정에 쓰지 않는다)
            gg0 = rep.get("ggt") or {}
            tops_gg = sorted({r["sub_top"] for r in gg0.get("cuts", [])})
            bots_gg = sorted({r["sub_bottom"] for r in gg0.get("cuts", [])})
            add("GGT 자막 밴드", f"cap y {tops_gg[0]:.0f}~{bots_gg[-1]:.0f} "
                f"(편차 {tops_gg[-1] - tops_gg[0]:.0f}px) · 디코드 대비 {cl['sub_contrast_min']:.1f}:1",
                len(tops_gg) == 1 and 1448 <= tops_gg[0] <= 1456 and bots_gg[-1] <= 1526
                and cl["sub_contrast_min"] >= 4.5,
                "1452 고정 (편차 0) ~ 1520 이내 · ≥ 4.5:1",
                "40px 문장 자막을 실제 GGT 밴드(y 1452)에 전 컷 고정 · 대비는 인코드 MP4 디코드 실측")
        else:
            add("깔끔판 상단 1줄", f"{cl['header_max_lines']}줄 · y {cl['header_top']:.0f}~",
                cl["header_max_lines"] == 1 and 140.0 <= cl["header_top"] <= 200.0,
                "1줄 · y 150~190", "5줄(제목·연대·부제·상태) → 세리프 볼드 1줄")
            add("깔끔판 박스 픽셀", f"{cl['card_max_px']:,}px", cl["card_max_px"] == 0, "0 px",
                "카드(9,11,16 @230) 중립·어두운 판 검출 — 오프닝·카운터 전수")
            add("깔끔판 자막 밴드", f"{cl['sub_top']}~{cl['sub_bot']} "
                f"({cl['sub_top'] / H * 100:.1f}~{cl['sub_bot'] / H * 100:.1f}%) · 대비 "
                f"{cl['sub_contrast_min']:.1f}:1",
                cl["sub_top"] >= 1235 and cl["sub_bot"] <= 1320 and cl["sub_contrast_min"] >= 7.0,
                "65~68 % · ≥ 7:1", "자막 y 1340 → 1246 상향 (지도 중앙 바로 아래)")
        add("영토 채색", f"지도 컷 {cl['terr_count']}개 · 최소 면적 "
            f"{cl['terr_fill_min'] * 100:.1f}% (판)", not cl["territory_missing"]
            and cl["terr_fill_min"] >= 0.02, "전 지도 컷 ≥ 2 %",
            "Cliopatria 실폴리곤 채색 + 발광 경계 · 미채색 컷 "
            f"{cl['territory_missing'] or '없음'}")
    p1g = rep.get("p1_ggt") or {}
    labs = p1g.get("labels") or []
    if labs:
        add("P1① 경로 수치 라벨",
            f"{sum(1 for r in labs if r['ok'])}/{len(labs)} 자리 · 최소 잉크 "
            f"{min(r['ink'] for r in labs):,}px ({', '.join(r['text'] for r in labs)})",
            all(r["ok"] for r in labs), "전 자리 ≥ 600px",
            "화살표 위 대권 거리 라벨 — 크림 세리프·먹 스트로크 4.2px, 다운로드 프레임에서 잉크 실측")
        add("P1① 경로 라벨 판독", f"크림÷먹테두리 {min(r.get('contrast', 0) for r in labs):.1f}:1 · "
            f"지형 대비 {min(r.get('contrast_terrain', 0) for r in labs):.1f}:1",
            min(r.get("contrast", 0) for r in labs) >= (5.0 if GGT_ON else 4.5)
            and (min(r.get("contrast_terrain", 0) for r in labs) >= 2.0 if GGT_ON else True),
            "크림÷먹테두리 ≥ 5.0:1 · 지형 대비 ≥ 2.0:1" if GGT_ON
            else "크림÷먹테두리 ≥ 4.5:1",
            ("GGT: 먹 스트로크 6.4px + 어두운 후광 2겹 — 주황·모래 영토 위에서도 잉크 대비 유지"
             if GGT_ON else
             "크림 화이트 #F8F1E3 + 먹 스트로크 4.2px — 디코드 프레임 라벨박스 p97(크림)/p2(먹 테두리)"))
    tips = p1g.get("tips") or []
    if tips:
        add("P1① 발광 화살촉",
            f"화살촉 글로우 {min(r['radius_px'] for r in tips):,}px × {len(tips)}자리",
            all(r["ok"] for r in tips), "≥ 700px (90px disc)",
            "화살촉 2겹 글로우 ON/OFF 차이 면적 — 선·촉·X·라벨은 두 렌더에서 상쇄")
    sts = p1g.get("strikes") or []
    if sts:
        add("P1② 반전·부정 스탬프",
            f"{sum(1 for r in sts if r['ok'])}/{len(sts)} 자리 · 최소 적색 "
            f"{min(r['red'] for r in sts):,}px ({', '.join(r['text'] for r in sts)})",
            all(r["ok"] for r in sts), "전 자리 ≥ 400px",
            "붉은 X·취소선·NOT 대비 — 디코드 프레임의 적색 화소 실측")
    grn = p1g.get("grain") or {}
    if grn.get("present"):
        add("P1③ 지도 그레인", f"{grn['mad_pct']:.2f}% (MAD)", grn["ok"],
            "0.05~0.60% (GGT: 칙칙함 제거)" if GGT_ON else "1.5~2.5%",
            f"양피지·필름 그레인 (상수 {grn['strength']:.3f}) — 그레인 ON/OFF 차이 실측, "
            "자막·수치는 그 위에 그려 대비 유지")
    if GGT_ON:
        gg = rep.get("ggt") or {}
        add("GGT 병사 스프라이트", f"{gg.get('units_drawn', 0)}개 (선언 {gg.get('units_declared', 0)})",
            gg.get("units_drawn", 0) == 0, "0개 (기본)",
            "`--ggt-units` 로만 복원 — 1:1 기본은 지도·그래픽·자막만")
        hk2 = gg.get("hook") or {}
        if hk2.get("present"):
            add("GGT 훅 텍스트 구간", f"c{hk2['cut']} — {hk2['until']:.2f}s 이후 소멸",
                bool(hk2.get("on_early")) and bool(hk2.get("off_late")), "초반 있음 · 3.05s+ 없음",
                "고정 헤더 대신 0~3초만 큰 훅 텍스트 (그 뒤 상단 비우기)")
        cb = gg.get("counter_border") or {}
        if cb:
            mn = min(cb.values())
            add("카운터 ↔ 영토 경계", f"최소 거리 {mn:.1f}px (컷 {', '.join(str(k) for k in cb)})",
                mn >= 1.0, "교차 0 (여백 ≥ 18px 목표)",
                "자리 고르기와 QC 가 같은 폴리곤 거리 함수 — 프레임마다 재측정")
        ef = rep.get("empty_frames") or {}
        if ef:
            add("빈 화면(텍스트 0) 프레임", f"{ef.get('empty', 0)} / {ef.get('frames', 0)}",
                ef.get("empty", 0) == 0, "0 프레임",
                "자막·지명·훅·경로라벨·카운터가 전부 없는 프레임 0 — 화면에 항상 정보가 있다")
    au = rep["audio"]
    lu, tpk = au.get("out_lufs", au["lufs"]), au.get("out_true_peak", au["true_peak"])
    add("라우드니스", f"{lu:.2f} LUFS", abs(lu + 14.0) <= 0.10, "−14.0 LUFS (±0.1)",
        "최종 MP4 오디오 실측(ebur128)" if "out_lufs" in au else "mix.wav 실측")
    add("트루피크", f"{tpk} dBTP", (tpk or 0) <= -1.0, "≤ −1.0 dBTP")
    add("SFX·사건 정합", f"{rep['sfx_alignment']['count']}건 lag {rep['sfx_alignment']['max_lag']}s",
        rep["sfx_alignment"]["max_lag"] == 0, "0 s",
        "화면 사건 시각에 SFX 트리거" if rep["sfx_alignment"]["count"] else
        "BGM 단독 — 신스 SFX 0건 (기계음 제거, 2026-11-24 지시)")
    if str(rep.get("render_mode", "")).startswith("map_only"):
        add("100% 순수 지도", f"컷인 배경 {rep['map_only']['room_backdrops_used']}개",
            rep["map_only"]["room_backdrops_used"] == 0, "0",
            f"컷인 {len(rep['map_only']['cuts'])}곳 → 지도 클로즈업")
    return dict(gates=g, passed=sum(1 for x in g if x["pass_"]), total=len(g),
                all_pass=all(x["pass_"] for x in g))


def run_qc(R: Renderer, tl: dict, out: Path, work: Path, limit=None,
           strip_out: Path | None = None) -> dict:
    t0 = time.time()
    pr = probe(out)
    qcdir = work / "qc_frames"
    strip_p = strip_out or DOWNLOADS / f"{out.stem}_strip.png"
    strip = None                              # 게이트·오디오 실측 뒤에 만든다 (요약을 싣는다)
    motion = build_motion_sheet(R, tl, out, DOWNLOADS / f"{out.stem}_motion_sheet.png", qcdir,
                                limit=limit)
    subq = qc_subtitles(R, tl, out, qcdir, limit=limit)
    wordq = qc_word_reveal(R, tl, out, qcdir, limit=limit)
    bot = qc_bottom(R, tl, out, qcdir, limit=limit)
    mot = qc_motion(out, tl, qcdir, limit=limit)
    lab = qc_label_contrast(R, tl, out, qcdir, limit=limit)
    i, tp, lra = measure_loudness(work / "mix.wav")
    ao, aotp, aolra = measure_loudness(out)          # 실제 MP4 오디오 (프리뷰 트림 반영)
    fq = json.loads((work / "frame_qc.json").read_text())
    grade = qc_dawn_grade(R, tl, out, qcdir, limit=limit)
    umot = qc_unit_motion(R, tl)
    subov = qc_sub_overlap(R, tl)
    ush = qc_unit_shadow(R, tl)
    entry = qc_cut_entry(R, tl)
    scoped_cuts = [c for c in R.doc["cuts"]
                   if limit is None or tl["cuts"][c["n"] - 1]["t0"] < limit]
    p0 = dict(bloom=qc_post(R, tl, out, qcdir, limit=limit),
              sea_land=qc_sea_land(R, tl, out, qcdir, limit=limit),
              roles=qc_roles(R, tl, out, qcdir, limit=limit),
              hook=qc_hook(R, tl, limit=limit),
              clean=qc_clean_from_video(R, tl, out, qcdir, limit=limit))
    ggt = qc_p1(R, tl, out, qcdir, limit=limit)
    ggt_mode = qc_ggt_1to1(R) if GGT_ON else {}
    ust = list(R.unit_stats.values())
    rep = dict(episode=R.doc["episode_id"], file=str(out), probe=pr,
               grade=grade, p0=p0, p1_ggt=ggt, ggt=ggt_mode,
               empty_frames=dict(frames=fq["frames"], empty=fq.get("empty", 0)),
               strip=strip, motion_sheet=motion,
               subtitle=dict(band=[SUB_TOP, SUB_BOT], size=min(s.size for s in R.subs.values()),
                             max_width=round(max(s.width for s in R.subs.values()), 1),
                             max_words_per_line=max(s.max_words for s in R.subs.values()),
                             chunks_total=sum(s.n_chunks for s in R.subs.values()),
                             geometry=dict(
                                 per_cut=[dict(cut=n, size=round(s.size, 3), top=round(s.top, 3),
                                               base_y=round(s.base_y, 3), caph=round(s.caph, 3),
                                               width=round(s.width, 1), chunks=s.n_chunks,
                                               max_words=s.max_words, split=s.split_n,
                                               band=[round(s.top, 1), round(s.bot, 1)])
                                          for n, s in sorted(R.subs.items())],
                                 size_spread=round(max(s.size for s in R.subs.values())
                                                   - min(s.size for s in R.subs.values()), 4),
                                 base_y_spread=round(max(s.base_y for s in R.subs.values())
                                                     - min(s.base_y for s in R.subs.values()), 4),
                                 caph_spread=round(max(s.caph for s in R.subs.values())
                                                   - min(s.caph for s in R.subs.values()), 4),
                                 max_width=round(max(s.width for s in R.subs.values()), 1),
                                 over_max_w=sum(1 for s in R.subs.values()
                                                if s.width > SUB_MAX_W + 0.5),
                                 splits=sum(s.split_n for s in R.subs.values())),
                             chunks=[dict(cut=n, n=s.n_chunks, words=s.max_words)
                                     for n, s in R.subs.items()],
                             align=[dict(cut=n, mode=getattr(s, "align_mode", "?"))
                                    for n, s in R.subs.items()],
                             sync=subq, word_reveal=wordq, overlap=subov),
               crossings=dict(frames=fq["frames"], count=len(fq["cross"]),
                              examples=fq["cross"][:6]),
               bottom=dict(render_frame_delta_max=max([0] + [b[1] for b in fq["bottom"]]),
                           below_rects=len(fq["below"]), decoded=bot),
               stillness=mot,
               audio=dict(lufs=round(i, 2), true_peak=tp, lra=lra,
                          out_lufs=round(ao, 2), out_true_peak=aotp, out_lra=aolra),
               render_mode=R.doc.get("render_mode", "hybrid"),
               map_only=dict(cuts=[c["n"] for c in R.doc["cuts"]
                                   if c.get("map_only_from")],
                             vignette_cuts_left=sum(1 for c in R.doc["cuts"]
                                                    if c["scene"] == "vignette"),
                             room_backdrops_used=sum(1 for c in R.doc["cuts"]
                                                     if c["scene"] == "vignette")),
               units=dict(base_h=UNIT_H, halo="luma-adaptive",
                          min_scale=min([u["h"] for c in scoped_cuts for u in c.get("units", [])]
                                        or [1.0]),
                          min_h_px=round(UNIT_H * min([u["h"] for c in scoped_cuts
                                                       for u in c.get("units", [])] or [1.0]), 1),
                          min_h_px_any=round(UNIT_H
                                             * min([u["h"] for c in scoped_cuts
                                                    for u in c.get("units", [])] or [1.0]), 1),
                          measured_h_px=round(min([u["h_px"] for u in ust] or [0]), 1),
                          min_h_pct=round(UNIT_H * min([u["h"] for c in scoped_cuts
                                                       for u in c.get("units", [])] or [1.0]) / H * 100, 2),
                          min_luma_delta=round(min([u["delta"] for u in ust] or [0]), 3),
                          per_cut={k: v for k, v in R.unit_stats.items()},
                          luma_by_cut=R.unit_luma),
               beats=dict(per_cut={c["n"]: len(c.get("beats", [])) for c in R.doc["cuts"]},
                          total=sum(len(c.get("beats", [])) for c in R.doc["cuts"]),
                          min_gap=round(min([b2["t"] - b1["t"]
                                             for c in R.doc["cuts"]
                                             for b1, b2 in zip(sorted(c.get("beats", []),
                                                                      key=lambda q: q["t"]),
                                                               sorted(c.get("beats", []),
                                                                      key=lambda q: q["t"])[1:])]
                                            or [0]), 2)),
               labels=lab,
               unit_motion=umot,
               unit_shadow=ush,
               cut_entry=entry,
               sfx_alignment=dict(max_lag=max([abs(m.get("lag_s", 0))
                                               for m in json.loads(
                                                   (work / "mix_report.json").read_text())["sfx"]]
                                              or [0]),
                                  count=len(json.loads(
                                      (work / "mix_report.json").read_text())["sfx"])),
               transitions=dict(seconds=TRANS_S,
                               cuts=len([c for c in R.doc["cuts"][:-1]])),
               elapsed_s=round(time.time() - t0, 1))
    rep["gates"] = build_gates(R, tl, rep)
    if limit is not None:                     # 프리뷰 — 1초 스트립 + 컷3 순수 지도 + 자막·게이트 표
        rep["strip"] = build_preview_strip(R, tl, out, pr["duration"], strip_p, qcdir,
                                           summary=strip_summary(rep, R))
    else:
        rep["strip"] = build_strip(out, pr["duration"], strip_p, qcdir)
    (work / "qc_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    log(f"[qc] gates {rep['gates']['passed']}/{rep['gates']['total']} PASS"
        f"{'' if rep['gates']['all_pass'] else ' — FAIL 있음'} · "
        f"label contrast min {lab['min_ratio']}:1 ({lab['ok']}/{lab['labels']} ≥4.5) · "
        f"sub sync {subq['ok']}/{subq['cuts']} ({subq['ratio'] * 100:.0f}%) · "
        f"word reveal {wordq['ok']}/{wordq['words']} · "
        f"cross {len(fq['cross'])} · bottom {bot['max_mean']}/255 · "
        f"static {mot['static_frames']} · LUFS {i:.2f} / TP {tp}")
    return rep


# =====================================================================  10. main
def build_p0_panels(R: Renderer, tl: dict, limit=None,
                    out: Path | None = None) -> Path:
    """P0 4요소를 실제 프레임으로 1:1 대조하는 검수 시트 (전/후 같은 시각)."""
    out = out or DOWNLOADS / "flipcut_ggt_p0_10s_panels.png"

    def snap(t: float, rect=None, post=True, grade=True):
        cut = next(c for c in R.doc["cuts"]
                   if R.tlby[c["n"]]["t0"] <= t < R.tlby[c["n"]]["t1"])
        tlc = R.tlby[cut["n"]]
        p0, p1 = R.post, R.sea_grade
        R.post, R.sea_grade = post, grade
        try:
            img = frame(R, cut, tlc, t)[0].convert("RGB")
        finally:
            R.post, R.sea_grade = p0, p1
        if rect:
            r = [int(round(v * S)) for v in rect]
            img = img.crop(r)
        return img

    rows = []
    # ① 블룸 + 비네트 — 같은 시각 후처리 전/후
    rows.append(("P0① 약한 블룸+비네트 (좌 2 = 전/후, 우 2 = 경로·라벨 확대 전/후)",
                 [("post OFF 4.60s", snap(4.60, post=False)),
                  ("post ON 4.60s", snap(4.60)),
                  ("확대 OFF", snap(4.60, rect=(120, 600, 700, 1290), post=False)),
                  ("확대 ON", snap(4.60, rect=(120, 600, 700, 1290)))]))
    # ② 바다/육지 색 대비
    rows.append(("P0② 바다 #00394D · 육지 저채도 (좌 2 = 전/후, 우 2 = 서해안 확대 전/후)",
                 [("grade OFF 4.20s", snap(4.20, grade=False)),
                  ("grade ON 4.20s", snap(4.20)),
                  ("확대 OFF", snap(4.20, rect=(0, 620, 480, 1600), grade=False)),
                  ("확대 ON", snap(4.20, rect=(0, 620, 480, 1600)))]))
    # ③ 3색 역할
    rows.append(("P0③ 빨강=위험 · 금빛=경로 · 시안=수치",
                 [("opening 46 vs 1", snap(0.35, rect=(60, 780, 1020, 1260))),
                  ("counter 1→46", snap(7.62, rect=(240, 820, 1080, 1240)))]))
    # ④ 0~3초 다단 줌
    rows.append(("P0④ 0~3초 다단 줌 (스냅아웃 → 푸시인 → 정착)",
                 [(f"t={t:.2f}s", snap(t)) for t in (0.00, 0.55, 1.30, 2.50)]))

    tw, th, pad, lab = 300, 533, 12, 26
    cols = max(len(r[1]) for r in rows)
    Ws = cols * (tw + pad) + pad
    Hs = len(rows) * (th + lab + pad) + 60
    sheet = Image.new("RGB", (Ws, Hs), (16, 15, 14))
    d = ImageDraw.Draw(sheet)
    d.text((pad, 14), "FlipCut · GGT 바이블 P0 4요소 — render_hybrid 모듈 내재화 (실프레임 1:1)",
           font=font(20, KR), fill=(238, 228, 208))
    y = 44
    for title, tiles in rows:
        d.text((pad, y), title, font=font(17, KR), fill=(255, 213, 79))
        yy = y + lab
        for i, (name, im) in enumerate(tiles):
            x = pad + i * (tw + pad)
            im = im.resize((tw, th), Image.LANCZOS) if im.size[0] / im.size[1] > tw / th else \
                im.resize((tw, int(tw * im.size[1] / im.size[0])), Image.LANCZOS)
            sheet.paste(im.crop((0, 0, tw, min(th, im.size[1]))), (x, yy))
            d.text((x + 4, yy + th + 3), name, font=font(13, KR), fill=(226, 214, 190))
        y = yy + th + lab
    sheet.save(out)
    log(f"[p0] panels → {out}  {sheet.size}")
    return out


def qc_ggt_1to1(R: Renderer) -> dict:
    """GGT 1:1 모드 게이트 — 자막·헤더·유닛·구문 겹침을 **해석적으로 전 구간** 측정한다.

    픽셀 대비(바다/육지·자막 대비)는 실제 렌더 프레임에서 재야 하므로 비교 시트 빌더가
    `_sea_land_stats` 와 함께 따로 채운다. 여기서는 렌더 없이 셀 수 있는 것만 센다.
    """
    rows = []
    tot = bad = 0
    for cut in R.doc["cuts"]:
        n = cut["n"]
        sub = R.subs[n]
        tlc = R.tlby[n]
        nf = int(round(float(tlc["dur"]) * FPS))
        cut_bad = 0
        for i in range(nf):
            t = i / FPS
            tot += 1
            if len(sub.chunks_drawn(t)) > 1:
                cut_bad += 1
        bad += cut_bad
        hd = R.header(cut)
        hink = 0
        if hd["img"].size != (1, 1):
            hink = int((np.asarray(hd["img"].getchannel("A")) > 8).sum())
        rows.append(dict(n=n, sub_size=round(sub.size, 1), sub_top=round(sub.top, 1),
                         sub_bottom=round(sub.bot, 1), sub_w=round(sub.width, 1),
                         sub_words_max=sub.max_words, chunks=sub.n_chunks,
                         sub_overlap_frames=cut_bad, header_ink_px=hink,
                         units=len(cut.get("units", [])),
                         units_drawn=(0 if (GGT_ON and not GGT_UNITS)
                                      else len(cut.get("units", [])))))
    sizes = sorted({r["sub_size"] for r in rows})
    tops = sorted({r["sub_top"] for r in rows})
    hook = dict(present=False)
    if GGT_ON:
        cut1 = next((c for c in R.doc["cuts"] if int(c.get("n", 0)) in HOOK_CUTS), None)
        if cut1 is not None:
            until = float((cut1.get("ggt_hook") or {}).get("until", GGT_HOOK_UNTIL))
            probe = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            early = draw_ggt_hook(R, probe, cut1, min(1.2, until * 0.5))
            late = draw_ggt_hook(R, Image.new("RGBA", (CW, CH), (0, 0, 0, 0)),
                                 cut1, until + 0.40)
            hook = dict(present=True, cut=cut1["n"], until=until,
                        on_early=(early is not None), off_late=(late is None))
    return dict(cuts=rows, frames_checked=tot, sub_overlap_frames=bad,
                sub_size_set=sizes, sub_top_set=tops,
                sub_w_max=max(r["sub_w"] for r in rows),
                header_ink_px=sum(r["header_ink_px"] for r in rows),
                units_declared=sum(r["units"] for r in rows),
                units_drawn=sum(r["units_drawn"] for r in rows),
                counter_border=dict(R.counter_border), hook=hook,
                pass_size=(len(sizes) == 1 and 37.0 <= sizes[0] <= 43.0),
                pass_top=(len(tops) == 1 and 1448.0 <= tops[0] <= 1456.0),
                pass_overlap=(bad == 0),
                pass_header=(sum(r["header_ink_px"] for r in rows) == 0))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("scenario")
    ap.add_argument("--out", default=None)
    ap.add_argument("--work", default=None)
    ap.add_argument("--plan-only", action="store_true")
    ap.add_argument("--stills", action="store_true")
    ap.add_argument("--from-cut", type=int, default=None)
    ap.add_argument("--to-cut", type=int, default=None)
    ap.add_argument("--cut", type=int, default=None, help="이 컷 하나만 인코드(재개용)")
    ap.add_argument("--span", type=str, default=None, help="컷 로컬 프레임 범위 a:b (긴 컷 분할 인코드)")
    ap.add_argument("--assemble", action="store_true", help="인코드된 세그먼트로 믹스·먹싱·QC만")
    ap.add_argument("--skip-audio", action="store_true")
    ap.add_argument("--skip-qc", action="store_true")
    ap.add_argument("--map-only", action="store_true",
                    help="(기본값 · 호환용 플래그) 컷인을 지도 클로즈업(map_alt)으로 — 100 %% 순수 지도판")
    ap.add_argument("--allow-vignette", action="store_true",
                    help="컷인 배경(vignette)을 살린다 — 명시할 때만 지도형 잠금을 푼다")
    ap.add_argument("--no-map-only", dest="allow_vignette", action="store_true",
                    help=argparse.SUPPRESS)
    ap.add_argument("--sfx", action="store_true",
                    help="audio_bank 신스 SFX 를 다시 켠다 (기본: BGM 단독)")
    ap.add_argument("--max-seconds", type=float, default=None,
                    help="앞부분 N 초만 인코드 (예: 10.0 → 0.0~10.0 s 프리뷰 MP4 + 스트립)")
    ap.add_argument("--strip-out", default=None, help="스트립 PNG 경로 지정")
    ap.add_argument("--no-post", action="store_true", help="P0 ① 블룸·비네트 끄기 (비교용)")
    ap.add_argument("--no-sea-grade", action="store_true", help="P0 ② 바다/육지 그레이딩 끄기 (비교용)")
    ap.add_argument("--no-grain", action="store_true", help="P1③ 양피지 그레인 끄기 (비교용)")
    ap.add_argument("--p0-panels", action="store_true",
                    help="P0 4요소 전/후 비교 시트만 만들고 끝낸다 (렌더 없음)")
    ap.add_argument("--legacy-look", action="store_true",
                    help="2026-11-24 깔끔판 4수정 이전 마감으로 렌더 (비교 시트 '기존' 칸 전용)")
    ap.add_argument("--ggt-1to1", action="store_true",
                    help="GeoGlobeTales 1:1 마감 (실제 위성 색 · 헤더 없음 · 40px 문장 자막 · "
                         "굵은 루트/글로우 지명 · 0~3초 다단 줌 훅 · 병사 스프라이트 끔)")
    ap.add_argument("--ggt-units", action="store_true",
                    help="GGT 1:1 모드에서도 병사 스프라이트를 살린다 (기본: 끔)")
    args = ap.parse_args(argv)

    global SFX_ON, GGT_ON, GGT_UNITS
    GGT_ON = bool(args.ggt_1to1)
    GGT_UNITS = bool(args.ggt_units)
    if GGT_ON:
        log("[ggt-1to1] GeoGlobeTales 1:1 — 위성 색감 · 헤더 없음 · 40px 문장 자막 · "
            f"유닛 {'ON' if GGT_UNITS else 'OFF'}")
    SFX_ON = bool(args.sfx)
    limit = float(args.max_seconds) if args.max_seconds else None
    sp = Path(args.scenario).resolve()
    doc = load_and_validate(sp)
    # 2026-11-24 (5차) 지시 ②: 100 % 순수 지도형이 **기본값**이다 (잠금).
    #   컷인 배경을 쓰려면 `--allow-vignette` 를 명시해야 한다. legacy 비교 렌더도 기존
    #   컷인을 그대로 보여야 하므로 같이 푼다.
    map_only = not (args.allow_vignette or args.legacy_look)
    if map_only:
        apply_map_only(doc)
    else:
        log("[map-only] OFF — 컷인(vignette) 배경을 그대로 쓴다 (--allow-vignette)")
    work = Path(args.work) if args.work else HERE / f"out_hybrid_{doc['episode_id'].split('_')[0]}_01"
    work.mkdir(parents=True, exist_ok=True)
    tl = build_timeline(doc, work / "tts")
    if limit:
        tl["limit"] = limit
        log(f"[scope] 앞부분 {limit:.2f}초만 — {int(round(limit * FPS))} 프레임, "
            f"컷 {[c['n'] for c in tl['cuts'] if c['t0'] < limit]}")
    if args.plan_only:
        return 0
    R = Renderer(doc, tl, work, legacy=args.legacy_look)
    R.post = not args.no_post
    R.sea_grade = not args.no_sea_grade
    R.grain = not args.no_grain
    # 자막 레이아웃 사전 검사 (GGT 1:1 은 자막 밴드가 1452~1520 로 다르다)
    band_lo, band_hi = ((GGT_SUB_CAP_TOP - 6.0, GGT_SUB_CAP_TOP + (SUB_BOT - SUB_CAP_TOP))
                        if GGT_ON else (SUB_TOP, SUB_BOT))
    for n, s in R.subs.items():
        if s.rect[2] - s.rect[0] > 1000 or s.rect[3] > band_hi + 1 or s.rect[1] < band_lo - 1:
            raise SystemExit(f"subtitle cut {n} out of band: {s.rect}")
        log(f"   sub {n}: {s.size:.0f}px  w {s.rect[2] - s.rect[0]:.0f}px  "
            f"y {s.rect[1]:.0f}~{s.rect[3]:.0f}  words {len(s.items)}")
    if args.stills:
        outdir = work / "stills"
        outdir.mkdir(exist_ok=True)
        for cut in doc["cuts"]:
            tlc = R.tlby[cut["n"]]
            t = tlc["t0"] + cut["seconds"] * 0.62
            if limit and t > limit - 0.05:
                continue
            img, qc, scene, p = frame(R, cut, tlc, t)
            pth = outdir / f"cut_{cut['n']:02d}_{cut['scene']}.png"
            img.save(pth)
            log(f"   still {pth.name}  bad {qc['bad']}  bottom {qc['bottom_delta']}")
        return 0
    if args.p0_panels:
        build_p0_panels(R, tl, limit=limit)
        return 0
    only = None
    span = None
    if args.span:
        a, b = args.span.split(":")
        span = (int(a), int(b))
    if args.cut:
        only = range(args.cut, args.cut + 1)
    elif args.from_cut or args.to_cut:
        only = range(args.from_cut or 1, (args.to_cut or 99) + 1)
    if not args.assemble:
        segs = encode_segments(R, tl, work, only=only, span=span, limit=limit)
        if args.cut or args.from_cut or args.to_cut:
            return 0
    else:
        segs = []
        for c in doc["cuts"]:
            if limit and tl["cuts"][c["n"] - 1]["t0"] >= limit:
                continue
            parts = sorted(work.glob(f"seg_{c['n']:02d}*.mp4"))
            if not parts:
                raise SystemExit(f"missing segment for cut {c['n']}")
            segs.extend(parts)
    if args.skip_audio:
        return 0
    build_audio(doc, tl, work)
    out = Path(args.out) if args.out else DOWNLOADS / f"flipcut_hybrid_{doc['episode_id']}.mp4"
    concat_and_mux(segs, work, out)
    if args.skip_qc:
        return 0
    run_qc(R, tl, out, work, limit=limit,
           strip_out=Path(args.strip_out) if args.strip_out else None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
