# 영토 변화 쇼츠 실측 기록 (2026-11-21)

측정 방법: 유튜브 페이지에서 실제 재생 → WebCodecs(MediaStreamTrackProcessor)로 프레임을 직접 받아
프레임별 픽셀 diff(라벨영역/지도영역), WebAudio로 비디오 오디오를 PCM 캡처해 FFT 밴드·온셋·BPM·변조 분석.
(youtube 쪽에서 shell/yt-dlp 다운로드가 봇 차단 403 → 브라우저 재생 기반 실측으로 대체)

## 1. @histomex — Evolution of Italy (Ly8s0ZmMI0U)
- 길이 25.321s / 720x1280(세로) / 실제 재생 확인
- 구조: 0~4.9s "ITALY 2025" + 지중해 광역→이탈리아 줌인 / 4.9~8.4s "EVOLUTION OF ITALY" 타이틀(정지)
  / 8.4~25.0s 연대기 / 25.0~25.32s "ITALY 2025" 아웃트로(광역 뷰)
- 연대기 16.6s 안에 라벨 22개(연도줄 변경 21회, 국명 변경 16회). 평균 체류 0.79s(0.46~1.15s)
- 전환: 텍스트 크로스디졸브 0.15~0.2s(30fps에서 3~5프레임). 하드컷 아님. 중간 연도 카운트업 없음.
  라벨영역 diff는 지도 변화까지 포함해 0.3~0.7s 지속.
- 라벨: 국명 1줄 + 연도 1줄, 화면 정중앙, 세로 14~21% 위치, 흰색 볼드 + 그림자
- 오디오: 내레이션 없음(3~6Hz 음절 변조 미검출). 비트 0.53s(113BPM)/강세 1.06s.
  전환 16개 전부 오디오 온셋과 0.005~0.145s 이내 정렬.
  밴드 에너지(연대기): 20–60Hz 77.4%, 60–250 19.3%, 250–800 2.8%, 800–2k 0.5%, 2k+ 0.1%
- 라벨 시퀀스(원본 720px 크롭 재확인): ETRUSCAN 720 BC / ROME 509 BC / ROME 264 BC /
  ROMAN EMPIRE 27 BC / DIVISION OF ROMAN EMPIRE 395 / FALL WESTERN ROMAN EMPIRE 476 /
  LOMBARD KINGDOM 568 / CAROLINGIAN EMPIRE 800→824 / HOLY ROMAN EMPIRE 962 /
  KINGDOM OF SICILY 1069→1071 / HOLY ROMAN EMPIRE 1201→1487→1527 /
  KINGDOM OF SARDINIA 1841→1861 / KINGDOM OF ITALY 1868 / WW2 1943 / ITALY 1947→1961→2025
- 라벨 글자 크기: 국명 캡높이 약 55px(1280px 프레임의 4.3%), 연도 약 50px. 두 줄 중앙정렬, 블록 세로 12.5~21.5%

## 2. @histomex — Evolution of France (fdMEiOjM7r0)
- 길이 24.801s / 76만회 / 동일 템플릿
- 구조: 0~4.8s "FRANCE 2025" 줌인 / 4.8~6.3s 타이틀 / 6.3~23.3s 연대기 / 23.3~24.8s 아웃트로
- 연대기 라벨 18개, 전환 18회, 평균 체류 0.94s
- 전환 18개 전부 강한 오디오 온셋과 ±0.05s 이내. 텍스트 전환 0.16~0.2s
- 오디오: 내레이션 없음. 비트 0.77s(78BPM), 0.39s 세분. 밴드: 20–250Hz 90.4%, 250–800 8.7%
- 라벨: FRANCE 2025 / GAULS 600 BC / CELTIC TRIBES 600 BC / ROMAN GALLIA 50 / ROMAN EMPIRE 100 /
  FRANCIA 481 / VIKING INVASION 820 / DUCHY OF NORMANDY 911 / KINGDOM OF FRANCE 1100 /
  HUNDRED YEARS WAR 1337 / 1ST COLONIAL EMPIRE 1534 / FRENCH REVOLUTION 1789 /
  NAPOLEONIC WARS 1803 / FRENCH EMPIRE 1812 / THE HUNDRED DAYS 1815 / 2ND COLONIAL EMPIRE 1938 /
  VICHY FRANCE 1940 / ALGERIAN WAR 1954 / FRANCE 2025

## 3. @GeographyandSpace — World War II in Europe (yn_-nfaYbqo)
- 길이 35.021s / 24만회 / 가로 영상이 세로 캔버스에 레터박스(위아래 검은 띠)
- 형식: 위성지도 위 영토를 국기 패턴으로 채움, 좌상단 날짜박스("1942 / 1st June"), 좌하단 범례
- 변화 양상: 프레임 간 지도 diff 중앙값 0.03 → 대부분 정지, 전체 1,133프레임 중 약 65프레임(5.7%)에서만 변화
  (연속 애니메이션 아님, 단계적 갱신). 변화는 1프레임 단위(하드 스텝)
- 오디오: 내레이션 없음(무음 구간 없는 일정 레벨 78~131). 펄스 1.0s(60BPM, 0.5/0.75 세분)
- 밴드: 20–250Hz 51.4%, 250–2k 37.1%, 2k+ 11.4% (histomex보다 중고역 풍부)

## 4. @SnapdragonEdits — Countries Territorial Evolution 🇺🇸🇩🇪🇬🇧 (8KCA9Q3fxgE)
- 길이 25.541s / 40만회 / 6일 전 / 720x1280
- 형식: 위성지도 + 해당국 영토를 국기 패턴으로 채움, 상단 중앙 국명만("UNITED KINGDOM"/"GERMANY"/"USA"),
  하단 중앙 워터마크. 연도 표기 없음.
- 3개 국가 세그먼트: UK 0.9~8.5s, Germany 8.5~18.0s, USA 18.0~25.5s
- 내부는 연속 모프(카메라 줌+영토 변화)가 1.5~2s 버스트로 진행되고 그 사이 정지 구간
- 오디오: 비트 0.53s(113.2BPM). 밴드: 250–800 65.8%, 800–2k 21.8%, 20–250 10.3% (중역 중심)

## 증거 이미지
- evidence/italy_labels_1·2 : 이탈리아 연대기 라벨 시퀀스(프레임 실측 시각 표기)
- evidence/italy_label_hi~hi4 : 원본 720px 라벨 크롭 — 연도 판독 근거
- evidence/italy_transition_476_568 : 476→568 전환 14프레임(크로스디졸브 확인)
- evidence/italy_full_a·b : 인트로/타이틀/연대기/아웃트로 구성
- evidence/france_labels_a·b : 프랑스 라벨 시퀀스
- evidence/snap_frames, snap_full : 스냅드래곤 레이아웃
- evidence/gs_ww2_map, ww2_layout : G&S 레이아웃/지도 변화
