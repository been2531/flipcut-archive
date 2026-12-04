# ranking_map 오디오 에셋 — 출처와 라이선스

`audio.py`는 **외부에서 실제로 프로듀싱/녹음된 소스**를 쓴다(합성음 아님).
아래 표의 파일과 라이선스가 이 폴더의 전부이며, `manifest.json`에 sha256이 함께 있다.

## BGM (1트랙)

| 파일 | 트랙 / 아티스트 | 출처 | 라이선스 |
|---|---|---|---|
| `bgm/praise_the_lord_arulo_140.mp3` | **Praise the Lord** — Arulo (140 BPM, 1:39, Hip Hop/Trap) | Mixkit 무료 스톡뮤직, 트랙 262 · https://assets.mixkit.co/music/262/262.mp3 · https://mixkit.co/free-stock-music/trap/ | **Mixkit Stock Music Free License** · https://mixkit.co/license/#musicFree |

Mixkit Stock Music Free License 요지(2026-12-04 원문 확인):

> Items under the Mixkit Stock Music Free License can be used in your commercial and non-commercial
> projects for free. You're permitted to download, copy, modify, distribute and publicly perform the
> Music Items on any web or social media platform, including internet-based video on demand services,
> podcasts and advertisements. You're not allowed to use them in CDs or DVDs, video games or tv or
> radio broadcast. You're also not allowed to remix them (or incorporate in a music-only track),
> claim them as your own or register them on any rights management service.

- 이 편의 사용 형태는 **유튜브/숏폼 영상의 배경음악** = 라이선스가 명시적으로 허용하는 범주(YouTube videos / social media video posts). 음악만 단독 배포하는 형태가 아니다.
- 140 BPM → 138.46 BPM으로 **피치 유지 타임스트레치**(rubberband)해서 쓴다. 템포 보정은 "modify"에 해당하며 허용된다.
- 저작자 표시는 라이선스상 필수는 아니지만 영상 설명란과 이 문서에 표기한다(제3자 클레임 방지).

## SFX (8종 · 전부 CC0)

Freesound의 **Creative Commons 0 (퍼블릭 도메인 기증)** 사운드다. 재배포·변형·상업적 사용 모두 자유이며
저작자 표시 의무도 없다(아래 표기는 예의상 기록).

| 파일 | 원본 (Freesound) | 올린 사람 | 쓰는 곳 |
|---|---|---|---|
| `sfx/impact_deep_01.wav` | [DSGNImpt_Deep Cinematic Impact 1](https://freesound.org/s/754420/) | zazz.sound.design | 국가 컷 타격(주) |
| `sfx/impact_deep_02.wav` | [DSGNImpt_Deep Cinematic Impact 4](https://freesound.org/s/754423/) | zazz.sound.design | 국가 컷 타격(교대)·몽타주 |
| `sfx/braam_hit.wav` | [Apocalyptic Cinematic Brass Braam Impact](https://freesound.org/s/856173/) | brktkrgll | 드롭(3.2s)·히어로(36.2s) |
| `sfx/sub_drop.wav` | [Subterranean Deep Sub-Bass Rumble Drop](https://freesound.org/s/856174/) | brktkrgll | 히어로 서브 드롭 |
| `sfx/riser_cine.wav` | [Cinematic Riser #3 subtle](https://freesound.org/s/859482/) | BeaconStudio | 3.2s·36.2s 빌드 |
| `sfx/riser_sub.wav` | [Sub FX-Sub Drop and Rise 1-128bpm](https://freesound.org/s/860422/) | CAT-FOX_ALEX | 29.2s·36.2s 빌드 |
| `sfx/whoosh_low.wav` | [Low frequency whoosh](https://freesound.org/s/398638/) | DianneLaChauveSouris | 컷 직전 저역 스윕 |
| `sfx/whoosh_air.wav` | [Whoosh stereo light (transition)](https://freesound.org/s/701104/) | xkeril | 인트로·몽타주 공기층 |

가공: 48 kHz/16-bit 스테레오 WAV로 디코딩 → 앞무음 2 ms로 트림 → 피크 **-1.0 dBFS** 정규화 → 꼬리 60 ms 페이드.
(원본 mp3는 Freesound 미리보기 HQ 192 kbps. 원음을 그대로 다시 받으려면 `tools/fetch_audio.py`.)

## 이 폴더에 없는 것 / 하지 않은 것

- 레퍼런스(@histriphy)가 쓰는 트렌드 트랙은 라이선스를 확인할 수 없어 **쓰지 않는다**.
- 유료 스톡(Epidemic Sound, Artlist 등)도 쓰지 않는다 — 구독 계정과 별도 약관이 필요하다.
- 합성 신스/808은 더 이상 쓰지 않는다(`audio.py`에서 제거).
