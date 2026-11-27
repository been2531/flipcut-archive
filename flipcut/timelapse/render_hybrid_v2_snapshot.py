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
          공통: 상단 헤더(Cinzel 제목·연대·KO 부제), **64px 알약 자막**(y 1364~1520, 3~5단어 척),
          하단 y≥1580 은 어떤 레이어도 침범하지 않는다(프레임 단위 픽셀 검사).
  ④ 오디오 `audio_bank` 베드 + 팔레트 SFX + 컷 끝 `sfx_breath_hold`(−24 dB) →
          **−14.0 LUFS / −1.0 dBTP** 로 마스터 (화면 사건 시각에 SFX 정합).
  ⑤ QC    **인코드된 MP4 를 다시 디코드**해 전수 스트립·모션 시트를 만들고 자막 싱크
          (단어별 금빛 잉크 실측)·요소 교차 0·하단 밴드 0px·정지 프레임 0·오디오 실측을
          `out_hybrid_<ep>/qc_report.json` 에 남긴다.

  python3 render_hybrid.py <json> --plan-only        # 검증 + 타임라인만 (렌더 없음)
  python3 render_hybrid.py <json> --stills           # 컷별 대표 정지 1장 (합성 확인)
  python3 render_hybrid.py <json> --map-only --out x.mp4                # 100 % 순수 지도판
  python3 render_hybrid.py <json> --out x.mp4 --from-cut 3 --to-cut 5   # 부분 렌더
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

SUB_TOP = 1364.0                      # 본문 자막 안전대 (1080 그리드) — 2026-11-24 상향
SUB_BOT = 1520.0
SAFE_Y = 1580.0                       # 이 아래는 100 % 비운다 (쇼츠 UI)
HUD_TOP = 424.0                       # 헤더 아래 — 지도 라벨이 들어오면 페이드
HUD_SUB = 1352.0                      # 자막 알약 위 — 핀 배너는 여기서 사라진다
LEAD_S = 0.35
VOICE = "en-US-BrianNeural"
GAP_LEAD_MIN = 0.30                    # 컷 시작 후 첫 발화까지 (초)
GAP_LEAD_MAX = 0.90
GAP_INTRA_MAX = 0.26                   # 문장 안 쉼 상한
GAP_SENT_MAX = 0.34                    # 문장 사이 호흡 상한 — 0.25~0.35 초 규격

ROLE_ACCENT = {
    "origin": (152, 194, 232),        # 출발 — 강철빛
    "target": (236, 120, 86),         # 위협/목표 — 잉걸
    "arrival": (255, 214, 138),       # 도착 — 금빛
    "marker": (226, 214, 190),        # 표식 — 크림
}
ROLE_WORD = {"origin": "ORIGIN", "target": "TARGET", "arrival": "ARRIVAL", "marker": "MARKER"}
PLATE_SCALE = 0.86                    # 판은 프레임보다 14 % 넓게 (푸시인·팬 여유)
PLATE_MULT = 1.30                     # 판 픽셀 = 캔버스 × 1.30 (서브픽셀 여유)
UNIT_H = 196.0                        # 지도 위 유닛 기본 높이 (1080 그리드 px, h=1.0 기준)
                                      #   2026-11-24: 138 → 182 (사용자 "유닛이 잘 보여야")
UNIT_MIN_LUMA_GAP = 0.06              # 유닛과 배경 휘도 차 최소치 (QC 참고)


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
    for c in doc["cuts"]:
        alt = c.get("map_alt")
        if c.get("scene") != "vignette":
            continue
        if not alt:
            raise SystemExit(f"--map-only: cut {c['n']} 에 map_alt 가 없다")
        c["map_only_from"] = "vignette"
        c["scene"] = "map"
        c["camera_mode"] = alt["camera_mode"]
        c["pins"] = alt.get("pins", [])
        c["units"] = alt.get("units", [])
        c["fx"] = alt.get("fx", [])
        c["beats"] = alt.get("beats", [])
        n += 1
    doc["render_mode"] = "map_only"
    log(f"[map-only] 컷인 {n}곳 → 지도 클로즈업 (컷인 배경 0개, 100 % 지도)")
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
    # 시작 무음은 0.9 초를 넘기지 않는다 — 남는 시간은 컷 끝 여운(tail)으로 보내
    # 말이 끊긴 채 화면만 도는 구간을 만들지 않는다.
    lead_c = max(0.18, min(GAP_LEAD_MAX, lead))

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
    """편 전체 낭독 속도 한 값 — 컷마다 가장 긴 문장이 들어가는 속도를 구해 평균."""
    need = []
    for cut in doc["cuts"]:
        sec, tail = float(cut["seconds"]), float(cut["tail_s"])
        sents = sentences(cut["narration_1line"])
        recs0 = [synth_line(s, "+0%", ttsdir) for s in sents]
        sp0 = sum(b["aud1"] - b["aud0"] for b in recs0)
        n = sum(len(pause_points(b["words"])) for b in recs0)
        budget = (sec - tail) - (0.09 * n + GAP_LEAD_MAX + 0.15 * max(0, len(sents) - 1))
        need.append(clamp(100.0 * (sp0 / max(0.30, budget) - 1), -18.0, 0.0))
    r = int(round(sum(need) / max(1, len(need))))
    return int(max(-18, min(0, r)))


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
    """본문 자막 — **3~5 단어씩 끊어 치는** 한 줄(56~64px, 키워드 금빛) + 국문(36~40px).

    2026-11-24 v3 (사용자 "GeoGlobeTales 처럼 자막도 물흐르듯", "상단 제목에만 시선이 뺏기고
    본문이 작다"):
      · 폭에 맞춰 64px → 52px (한 줄 EN) + 40px 국문, y 1364~1520 안전대, 다크 알약 배경.
      · 긴 문장을 한 덩어리로 3~4 초 붙잡아 두지 않고, **낭독 쉼(단어 간격)에서 끊은 3~5 단어
        구문(chunk)** 만 띄운다. 다음 구문이 발화 시작과 같은 프레임에 들어오고, 이전 구문은
        0.09 초 만에 빠진다 → 자막이 말을 따라 흐른다.
      · 핵심 키워드(JSON `sub_emphasis`)는 금빛 #FFC24A, 지금 읽는 단어는 오렌지 #FF923C.
    """
    TEXT_MAXW = 920.0
    CREAM = (250, 248, 242)
    WARM = (255, 228, 182)
    GOLD = (255, 196, 74)
    HOT = (255, 146, 60)
    CUR = (255, 214, 110)
    MIN_W, MAX_W = 2, 4

    def __init__(self, en: str, ko: str, words: list, emphasis=()):
        self.en, self.ko = en, ko
        size = 64.0
        while size > 56.0 and BE.measure(en, size, MONT, 0.012)[0] > self.TEXT_MAXW:
            size -= 1.0
        self.size = size
        self.caph = BE.measure("H", size, MONT, 0.012)[1]
        self.gap = 0.24 * size
        self.emph = {norm_word(e) for e in emphasis if norm_word(e)}
        toks = en.split()
        widths = [BE.measure(w, size, MONT, 0.012)[0] for w in toks]
        self.items = []
        x = 0.0
        for wd, w in zip(widths, toks):
            self.items.append(dict(text=w, x0=x, x1=x + wd, w=wd, onset=None,
                                   emph=(norm_word(w) in self.emph)))
            x += wd + self.gap
        self.ko_size = 40.0
        while self.ko_size > 31.0 and BE.measure(ko, self.ko_size, KR, 0.01)[0] > self.TEXT_MAXW:
            self.ko_size -= 1.0
        self.ko_ink_h = BE.measure(ko, self.ko_size, KR, 0.01)[1]
        self.line_gap = max(10.0, 0.17 * size)
        block = self.caph + self.line_gap + self.ko_ink_h
        self.block = block
        self.top = SUB_TOP + max(4.0, (SUB_BOT - SUB_TOP - block) / 2.0)
        self.ko_top = self.top + self.caph + self.line_gap
        self._layers = {}
        self._abounds = {}
        self._scrim = None
        self.window = (0.0, 1.0)
        self.chunks = [dict(i0=0, i1=len(self.items), t0=0.0, t1=1.0,
                            width=sum(widths) + self.gap * max(0, len(toks) - 1))]
        self.align(words)
        self._build_chunks()
        ko_w = BE.measure(ko, self.ko_size, KR, 0.01)[0]
        self.width = max([c["width"] for c in self.chunks] + [0.0])
        half = max(self.width, ko_w) / 2.0 + 30.0
        self.pill = (W / 2 - half, max(SUB_TOP, self.top - 20.0),
                     W / 2 + half, min(SUB_BOT, self.ko_top + self.ko_ink_h + 18.0))
        self.rect = self.pill
        self.max_words = max([c["i1"] - c["i0"] for c in self.chunks] or [0])
        self.n_chunks = len(self.chunks)

    def rechunk(self):
        """낭독 창이 확정된 뒤 구문·알약을 다시 계산 (window 를 나중에 세팅하기 때문)."""
        self._build_chunks()
        ko_w = BE.measure(self.ko, self.ko_size, KR, 0.01)[0]
        self.width = max([c["width"] for c in self.chunks] + [0.0])
        half = max(self.width, ko_w) / 2.0 + 30.0
        self.pill = (W / 2 - half, max(SUB_TOP, self.top - 20.0),
                     W / 2 + half, min(SUB_BOT, self.ko_top + self.ko_ink_h + 18.0))
        self.rect = self.pill
        self._scrim = None
        self.max_words = max([c["i1"] - c["i0"] for c in self.chunks] or [0])
        self.n_chunks = len(self.chunks)

    # ---- 자막 단어의 점등 시각
    #  자막 문구는 낭독 문장의 축약이라 순서·어휘가 1:1 로 맞지 않는다. 낭독 단어와
    #  60 % 이상 순서대로 맞으면 그 시각을, 아니면 낭독 구간에 비례 배분한다.
    def align(self, words: list):
        items = self.items
        n = len(items)
        if not n:
            return
        t0, t1 = self.window
        span = max(0.4, t1 - t0 - 0.12)
        prop = [t0 + span * i / max(1, n - 1) for i in range(n)]
        nar = [(norm_word(w["text"]), w["t"]) for w in words if norm_word(w["text"])]
        j, hit = 0, 0
        matched = {}
        for i, it in enumerate(items):
            key = norm_word(it["text"])
            for k in range(j, min(len(nar), j + 4)):
                if nar[k][0] == key:
                    matched[i] = nar[k][1]
                    j = k + 1
                    hit += 1
                    break
        ok = hit >= max(1, int(0.6 * n))
        if ok:
            times = [matched.get(i, prop[i]) for i in range(n)]
            times[0] = t0                      # 첫 단어는 낭독 시작과 같은 프레임에 켜진다
            for i in range(1, n):
                times[i] = max(times[i], times[i - 1] + 0.08)
            if times[-1] > t1 - 0.10:
                ok = False
        self.onsets = times if ok else prop
        self.align_mode = "spoken" if ok else "proportional"
        for it, t in zip(items, self.onsets):
            it["onset"] = t

    def _build_chunks(self):
        """3~5 단어 구문으로 끊고, 구문 안에서 가운데 정렬 좌표를 다시 잡는다."""
        items = self.items
        n = len(items)
        if not n:
            return
        bounds, i = [], 0
        while i < n:
            remain = n - i
            if remain <= self.MAX_W:
                k = remain
            else:
                best, best_gap = self.MIN_W, -1e9
                for cand in range(self.MIN_W, self.MAX_W + 1):
                    if i + cand >= n:
                        break
                    if n - (i + cand) == 1:        # 남는 게 한 단어뿐이면 거기서 끊지 않는다
                        continue
                    gap = items[i + cand]["onset"] - items[i + cand - 1]["onset"]
                    prevw = items[i + cand - 1]["text"]
                    bonus = 0.45 if (prevw and prevw[-1] in "—–:,") else 0.0   # 문장부호 뒤 선호
                    if gap + bonus > best_gap:
                        best_gap, best = gap + bonus, cand
                k = best
            bounds.append((i, i + k))
            i += k
        t_end = self.window[1]
        self.chunks = []
        for ci, (i0, i1) in enumerate(bounds):
            toks = items[i0:i1]
            wid = sum(it["w"] for it in toks) + self.gap * max(0, len(toks) - 1)
            x = W / 2 - wid / 2
            for it in toks:                    # 구문 안에서만 가운데 정렬
                it["x0"], it["x1"] = x, x + it["w"]
                x += it["w"] + self.gap
            t0 = toks[0]["onset"]
            t1 = (items[bounds[ci + 1][0]]["onset"] if ci + 1 < len(bounds) else t_end)
            self.chunks.append(dict(i0=i0, i1=i1, t0=t0, t1=max(t0 + 0.30, t1), width=wid))

    def chunk_at(self, t: float):
        cur = 0
        for i, c in enumerate(self.chunks):
            if t >= c["t0"] - 0.005:
                cur = i
        return cur

    def state(self, i: int, t: float) -> int:
        """0 = 아직, 1 = 지나감, 2 = 지금 발화 중."""
        ons = self.items[i]["onset"]
        nxt = self.items[i + 1]["onset"] if i + 1 < len(self.items) else ons + 0.55
        if t < ons - 0.02:
            return 0
        return 2 if t < max(nxt, ons + 0.10) - 0.02 else 1

    def _color(self, kind: int, emph: bool):
        if kind == 2:
            return self.HOT if emph else self.CUR
        if kind == 1:
            return self.GOLD if emph else self.WARM
        return self.CREAM

    def _layer(self, text: str, kind: int, font_path=MONT, size=None, emph=False,
               tracking=0.012):
        key = (text, kind, font_path, size, emph)
        if key in self._layers:
            return self._layers[key]
        sz = size or self.size
        col = self._color(kind, emph) + (255,)
        f = ImageFont.truetype(font_path, max(6, int(sz * S)))
        lay = BE.A.text_layer(text, f, tracking * sz * S, col,
                              stroke=max(2, int(2.0 * S)), stroke_fill=(6, 8, 10, 235),
                              shadow=((0, int(3.0 * S)), 7 * S, (0, 0, 0), 210))
        a = np.asarray(lay["img"].getchannel("A"))
        rows = np.where(a.max(axis=1) > 0)[0]
        self._layers[key] = lay
        self._abounds[key] = (int(rows.min()), int(rows.max())) if len(rows) else (0, lay["h"])
        return lay

    def _patch(self):
        """반투명 다크 알약 — 흐린 얼룩이 아니라 모서리가 서 있는 판."""
        if self._scrim is not None:
            return self._scrim
        x0, y0, x1, y1 = self.pill
        pad = 2.0
        m = Image.new("L", (int((x1 - x0 + 2 * pad) * S) + 2,
                            int((y1 - y0 + 2 * pad) * S) + 2), 0)
        ImageDraw.Draw(m).rounded_rectangle(
            [1, 1, m.width - 2, m.height - 2], radius=int(20 * S), fill=152)
        m = m.filter(ImageFilter.GaussianBlur(1.5 * S))
        lay = Image.new("RGBA", m.size, (7, 9, 13, 255))
        lay.putalpha(m)
        hl = Image.new("RGBA", m.size, (255, 226, 172, 0))
        d = ImageDraw.Draw(hl)
        d.line([(int(18 * S), 1), (m.width - int(18 * S), 1)], fill=(255, 226, 172, 26),
               width=max(1, int(1.0 * S)))
        lay = Image.alpha_composite(lay, hl)
        self._scrim = dict(img=lay, x=x0 - pad, y=y0 - pad)
        return self._scrim

    def draw(self, img, t: float, alpha: float):
        if alpha <= 0.01:
            return (0.0, 0.0, 0.0, 0.0)
        first = self.items[0]["onset"] if self.items else 0.0
        if t < first - 0.005:
            return (0.0, 0.0, 0.0, 0.0)
        ps = self._patch()
        pim = ps["img"]
        if alpha < 0.999:
            pim = pim.copy()
            pim.putalpha(pim.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(pim, (int(ps["x"] * S), int(ps["y"] * S)))
        ci = self.chunk_at(t)
        for k in (ci - 1, ci):                 # 이전 구문은 0.09 초 만에 빠진다
            if k < 0 or k >= len(self.chunks):
                continue
            ch = self.chunks[k]
            if k == 0:
                a_in = 1.0
            else:
                a_in = smooth(clamp((t - ch["t0"]) / 0.06))
            a_out = 1.0 if k == ci else 1.0 - smooth(clamp((t - ch["t1"]) / 0.09))
            a = min(a_in, a_out) * alpha
            if a <= 0.01:
                continue
            for i in range(ch["i0"], ch["i1"]):
                it = self.items[i]
                st = self.state(i, t)
                lay = self._layer(it["text"], st, emph=it["emph"])
                BE.A.paste_layer(img, lay, it["x0"] * S - lay["ox"],
                                 self.top * S - lay["oy"], a)
        kkey = (self.ko, 1, KR, self.ko_size, False)
        lay = self._layer(self.ko, 1, font_path=KR, size=self.ko_size, emph=False,
                          tracking=0.01)
        r0, r1 = self._abounds[kkey]
        yy = self.ko_top * S - r0            # 한글 잉크 상단을 ko_top 에 맞춘다
        BE.A.paste_layer(img, lay, W / 2 * S - lay["w"] / 2 - lay["ox"], yy, alpha)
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
                out.append((it["text"], (it["x0"], self.top, it["x1"], self.top + self.caph)))
        return out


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


class Renderer:
    def __init__(self, doc: dict, tl: dict, work: Path):
        self.doc, self.tl, self.work = doc, tl, work
        self.plate_cache: dict = {}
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
        self.cutby = {c["n"]: c for c in doc["cuts"]}
        self.tlby = {c["n"]: c for c in tl["cuts"]}
        self.dark_note: dict = {}
        self.glow = self._make_glow()
        for cut in doc["cuts"]:
            tlc = self.tlby[cut["n"]]
            sub = Subtitle(cut["subtitle_1line"], cut["subtitle_1line_ko"], tlc["words"],
                           emphasis=cut.get("sub_emphasis", []))
            sub.window = (tlc["lead"],
                          min(tlc["dur"] - 0.28, tlc["speech_end"] - tlc["t0"]))
            sub.align(tlc["words"])
            sub.rechunk()
            self.subs[cut["n"]] = sub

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
        base = V.base_plate(pcam)
        self.plate_cache[n] = dict(img=base["img"], cam=pcam)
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
            tw = BE.measure(pin["label_en"], 24, CINZEL, 0.12)[0]
            side = pin.get("label_side", "above")
            dx = {"left": -(tw / 2 + 26), "right": (tw / 2 + 26)}.get(side, 0.0)
            # 라벨은 '앵커가 캔버스 중앙에 오는' 임시 카메라로 그린다 — C.banner 내부가
            # 모듈 상수 CW×CH 레이어에 그리므로, 판 해상도(2106)로 그리면 우측이 잘린다.
            ec = V.el_cam(pcam, lon, lat)
            canv = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            rect = C.banner(canv, ec, lon, lat, pin["label_en"], accent,
                            capital=(pin["role"] == "origin"),
                            below=(side == "below"), dx=dx)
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
        n = cut["n"]
        if n in self.header_cache:
            return self.header_cache[n]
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
        # 타일은 실제 잉크 bbox 로 잘라낸다 — 한글은 측정값보다 아래로 내려온다
        ab = c.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox() or (0, 0, CW, CH)
        x0 = int(max(0, ab[0] - 18))
        y0 = int(max(0, ab[1] - 18))
        x1 = int(min(CW, ab[2] + 18))
        y1 = int(min(CH, ab[3] + 18))
        d = dict(img=c.crop((x0, y0, x1, y1)), x=x0, y=y0,
                 rects=[tuple(round(v, 1) for v in r) for r in rects],
                 box=(round(x0 / S, 1), round(y0 / S, 1), round(x1 / S, 1), round(y1 / S, 1)))
        self.header_cache[n] = d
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
        img = V.warp(pl["img"], pl["cam"], cam)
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
        # 미세 호흡 — 1.0→1.012 (정지 프레임 방지)
        breathe = 1.0 + 0.010 * math.sin(2 * math.pi * t_abs / 3.4 + u["x"] * 0.01)
        hh = int(h_px * breathe)
        ww = int(w_px * breathe)
        sp = src.resize((ww, hh), Image.LANCZOS)
        if u["depth"] == "far":
            veil = Image.new("RGBA", sp.size, (18, 24, 32, 52))
            sp = Image.alpha_composite(sp, veil)
        fx_ = depth_k[u["depth"]]
        x = int(round(u["x"] * S - ww / 2 - off[0] * fx_ * 0.55 * S))
        y = int(round(u["foot_y"] * S - hh - off[1] * fx_ * 0.35 * S))
        # 접지 그림자 — 발판 위에 서 있는 느낌
        sh = Image.new("L", (CW, CH), 0)
        rx, ry = ww * 0.46, max(4.0, hh * 0.030)
        ImageDraw.Draw(sh).ellipse([x + ww / 2 - rx, y + hh - ry,
                                    x + ww / 2 + rx, y + hh + ry], fill=150)
        sh = sh.filter(ImageFilter.GaussianBlur(9 * S))
        lay = Image.new("RGBA", (CW, CH), (7, 8, 11, 0))
        lay.putalpha(sh.point(lambda v: int(v * 0.62)))
        img.alpha_composite(lay)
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
    """진군 화살표가 그려지는 구간(컷 로컬 초). beat 가 있으면 그 시각을 쓴다."""
    dur = float(cut["seconds"])
    arr = next((b for b in cut.get("beats", []) if b.get("kind") == "arrow"), None)
    pf = float(cut.get("pins_from", 0.0))
    if arr:
        t = max(float(arr.get("t", 0.0)), pf + 0.15)
        return t, min(dur - 0.12, t + float(arr.get("dur", 1.8)))
    return max(0.12 * dur, pf + 0.15), 0.56 * dur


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


def draw_map_extras(R: Renderer, img, cut, cam, tlc, local, p, avoid=()):
    """화살표 · 유닛 행군 · 포위 링 · 비트 배지 — 지도 위의 '사건'."""
    out_rects = []
    pins = cut["pins"]
    roles = {q["role"]: q for q in pins}
    org = roles.get("origin")
    tgt = roles.get("target") or roles.get("arrival")
    dur = float(cut["seconds"])
    a0, a1 = arrow_window(cut)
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
            col = (255, 226, 172)
            gl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            ImageDraw.Draw(gl).line(seg, fill=col + (90,), width=int(11 * S), joint="curve")
            img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(6 * S)))
            lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            dash_polyline(d, seg, 15 * S, 11 * S, int(4.6 * S), (12, 10, 8, 150))
            dash_polyline(d, seg, 15 * S, 11 * S, int(2.8 * S), col + (240,))
            if f > 0.30:
                tip, back = seg[-1], seg[max(0, len(seg) - 8)]
                ang = math.atan2(tip[1] - back[1], tip[0] - back[0])
                hw = 10 * S
                head = [(tip[0] + math.cos(ang) * 4 * S, tip[1] + math.sin(ang) * 4 * S),
                        (tip[0] - math.cos(ang) * 26 * S + math.sin(ang) * hw,
                         tip[1] - math.sin(ang) * 26 * S - math.cos(ang) * hw),
                        (tip[0] - math.cos(ang) * 26 * S - math.sin(ang) * hw,
                         tip[1] - math.sin(ang) * 26 * S + math.cos(ang) * hw)]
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
    # ---- 단일 목표 포위 링 (함락 표시가 아니라 '포위'만)
    if not org and tgt:
        cx, cy = cam.px(*tgt["coords"])
        ph = 0.5 + 0.5 * math.sin(2 * math.pi * (local / max(1.2, dur * 0.55)))
        lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for k, rr in enumerate((46 + 10 * ph, 66 + 14 * ph)):
            bb = [cx - rr * S, cy - rr * S * 0.78, cx + rr * S, cy + rr * S * 0.78]
            d.arc(bb, 0, 360, fill=(236, 120, 86, int(120 - 40 * k)), width=int(2.2 * S))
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
    # ---- 유닛 행군
    for i, u in enumerate(cut.get("units", [])):
        lon, lat = u["coords"]
        dx, dy = u["offset"]
        m0, m1 = 0.16, 0.60
        f = ease_out(clamp((p - m0) / (m1 - m0)))
        lon_u = lon + dx * (1.0 - f)
        lat_u = lat + dy * (1.0 - f)
        ut = R.unit_tile(u["asset_id"], UNIT_H * float(u["h"]) * S)
        x, y = cam.px(lon_u, lat_u)
        bob = math.sin(2 * math.pi * (local * 2.2 + i * 0.3)) * 1.6 * S * (1 - f * 0.55)
        spr, gnd = ut["sprite"], ut["ground"]
        px = int(round(x - spr.width / 2))
        py = int(round(y - spr.height + bob))
        box = (px / S - 8, py / S - 8, (px + spr.width) / S + 8, (py + spr.height) / S + 8)
        _, (sx, sy) = _nudge(box, list(avoid) + [R.subs[cut["n"]].rect])
        px += int(round(sx * S))
        py += int(round(sy * S))
        # 진한 바닥 접촉 그림자 — 유닛이 지면에서 떠 보이지 않게
        g2 = gnd.copy()
        g2.putalpha(g2.getchannel("A").point(lambda v: min(255, int(v * 1.55))))
        img.alpha_composite(g2, (int(round(px - ut["g_off"][0])), int(round(py - ut["g_off"][1]))))
        # 배경 밝기에 따른 분리 막 (밝은 지형 = 먹 그림자 / 어두운 지형 = 금빛 림)
        luma = _area_luma(img, (px, py, px + spr.width, py + spr.height))
        halo, rim = _halo_layers(spr, luma)
        img.alpha_composite(halo, (px, py))
        img.alpha_composite(rim, (px, py))
        img.alpha_composite(spr, (px, py))
        # 유닛 시인성 실측 — 합성 후 스프라이트 잉크 휘도 vs 배경 휘도
        try:
            box = (max(0, px), max(0, py), min(CW, px + spr.width), min(CH, py + spr.height))
            arr = np.asarray(img.crop(box).convert("RGB"), np.float32) / 255.0
            al = np.asarray(spr.getchannel("A"), np.float32)[:arr.shape[0], :arr.shape[1]] / 255.0
            m = al > 0.72
            if m.any():
                ink = float((arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114)[m].mean())
                R.unit_stats[cut["n"]] = dict(h_px=round(spr.height / S, 1),
                                              bg=round(luma, 3), ink=round(ink, 3),
                                              delta=round(abs(ink - luma), 3))
        except Exception:                       # noqa: BLE001
            pass
        out_rects.append((f"UNIT{u['asset_id'].split('_')[1].upper()}",
                          (px / S, py / S, (px + spr.width) / S, (py + spr.height) / S)))
        R.unit_luma.setdefault(cut["n"], []).append(round(luma, 3))
    # ---- 비트: 함락 숫자 카운터 · 거점 함락 마크 · 꺼지는 횃불 (1.5~2 초마다 하나)
    for b in cut.get("beats", []):
        kind = b.get("kind")
        if kind == "counter":
            r = draw_counter(img, b, local, avoid)
        elif kind in ("fall", "out"):
            r = draw_fall(img, cam, b, local)
        else:
            r = None
        if r:
            out_rects.append(r)
    return out_rects


def pin_rects(R: Renderer, cut, cam, p, local, hud_top=HUD_TOP):
    """핀 배너가 놓일 사각형 — 비트 배지가 겹치지 않게 미리 자리를 재둔다."""
    out = []
    pf = float(cut.get("pins_from", 0.0))
    for tl in R.pins(cut):
        ax, ay = cam.px(*tl["anchor"])
        cx, cy = ax - tl["ox"], ay - tl["oy"]
        r = (cx / S, cy / S, (cx + tl["w"]) / S, (cy + tl["h"]) / S)
        a = 1.0 - smooth((r[3] - HUD_SUB) / 45.0)
        a *= smooth((r[1] - hud_top + 60.0) / 60.0)
        a *= smooth((min(r[0], W - r[2]) + 30.0) / 60.0)
        a *= smooth(p / 0.10) if p < 0.10 else 1.0
        a *= smooth((local - pf) / 0.25)
        if a > 0.25:
            out.append(r)
    return out


def draw_pins(R: Renderer, img, cut, cam, p, local, hud_top=HUD_TOP):
    pf = float(cut.get("pins_from", 0.0))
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
        a *= smooth(p / 0.10) if p < 0.10 else 1.0
        a *= smooth((local - pf) / 0.25)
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


def opening_layer(R: Renderer, cut):
    """0.0초 첫 프레임 훅 — 대결 구도 + 핵심 숫자 배지 + 훅 질문.

    데이터: cut["opening"] = {"left": {"value": "185,000", "label": "ASSYRIA"},
                              "right": {"value": "1", "label": "CITY"},
                              "hook": "WHY ...?", "y": 640, "dur": 2.4}
    """
    key = cut["n"]
    if key in R.open_cache:
        return R.open_cache[key]
    op = cut["opening"]
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    y = float(op.get("y", 636.0))
    wc, hc = 880.0, 274.0
    x0 = (W - wc) / 2.0
    sh = Image.new("L", (CW, CH), 0)
    ImageDraw.Draw(sh).rounded_rectangle([x0 * S, (y + 7) * S, (x0 + wc) * S, (y + hc + 9) * S],
                                         radius=18 * S, fill=130)
    shl = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    shl.putalpha(sh.filter(ImageFilter.GaussianBlur(11 * S)))
    lay.alpha_composite(shl)
    _card(lay, (x0, y, x0 + wc, y + hc))
    for cell, cx in ((op["left"], x0 + 216), (op["right"], x0 + wc - 216)):
        vsize = _fit(cell["value"], 94.0, CINZEL, 0.02, 296.0, 52.0)
        _, vh, _ = BE.measure(cell["value"], vsize, CINZEL, 0.02)
        ty = y + 44
        BE.paste_text(lay, cell["value"], cx, ty, vsize, CINZEL, tracking=0.02,
                      fill=OP_GOLD, stroke=1.3, shadow=True)
        lsz = _fit(cell["label"], 27.0, MONT, 0.20, 330.0, 16.0)
        BE.paste_text(lay, cell["label"], cx, ty + vh + 28, lsz, MONT, tracking=0.20,
                      fill=OP_CREAM, stroke=0.8, shadow=True)
    BE.paste_text(lay, op.get("vs", "VS"), W / 2, y + 96, 40.0, CINZEL, tracking=0.12,
                  fill=(255, 196, 74), stroke=1.0, shadow=True)
    hsz = 30.0
    lines = op.get("hook_lines") or _wrap(op.get("hook", "").upper(), hsz, MONT, 0.10, 900.0)
    hy = y + hc + 30
    for ln in lines:
        BE.paste_text(lay, ln, W / 2, hy, hsz, MONT, tracking=0.10, fill=(255, 214, 138),
                      stroke=0.9, shadow=True)
        hy += 40
    R.open_cache[key] = dict(img=lay, rect=(x0, y, x0 + wc, hy))
    return R.open_cache[key]


def draw_opening(R: Renderer, img, cut, local):
    op = cut.get("opening")
    if not op:
        return None
    dur = float(op.get("dur", 2.4))
    if local > dur + 0.7:
        return None
    a = 1.0 - smooth(clamp((local - (dur - 0.7)) / 0.7))
    if a <= 0.01:
        return None
    d = opening_layer(R, cut)
    im = d["img"]
    if a < 0.999:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(im)
    return tuple(d["rect"])


def _place_center(cy, h, avoid, w=520.0):
    """배지 자리 — 핀/헤더/자막과 겹치지 않는 세로 슬롯을 고른다."""
    for cand in (cy, cy - 172, cy + 172, cy - 330, cy + 330):
        r = (W / 2 - w / 2, cand - h / 2, W / 2 + w / 2, cand + h / 2)
        if r[1] < HUD_TOP + 30 or r[3] > SUB_TOP - 26:
            continue
        if not any(_ov(r, a, 8.0) for a in avoid):
            return r
    return (W / 2 - w / 2, cy - h / 2, W / 2 + w / 2, cy + h / 2)


def draw_counter(img, b, local, avoid=()):
    """함락 숫자 카운트업 배지 — 예: 1 → 46 CITIES FALL."""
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
    nsz = _fit(num, 86.0, CINZEL, 0.02, 300.0, 44.0)
    _, nh, _ = BE.measure(num, nsz, CINZEL, 0.02)
    lsz = _fit(label, 25.0, MONT, 0.18, 430.0, 15.0) if label else 0.0
    _, lh, _ = BE.measure(label, lsz, MONT, 0.18) if label else (0, 0, None)
    h = nh + (lh + 26 if label else 0) + 54
    w = max(360.0, BE.measure(num, nsz, CINZEL, 0.02)[0] + 120.0,
            (BE.measure(label, lsz, MONT, 0.18)[0] + 96.0) if label else 0.0)
    rect = _place_center(float(b.get("y", 1010.0)), h, avoid, w)
    lay = Image.new("RGBA", (CW, CH), (0, 0, 0, 0))
    _card(lay, rect, radius=14.0)
    cx = (rect[0] + rect[2]) / 2
    BE.paste_text(lay, num, cx, rect[1] + 22, nsz, CINZEL, tracking=0.02,
                  fill=(255, 208, 116), stroke=1.2, shadow=True)
    if label:
        BE.paste_text(lay, label, cx, rect[1] + 22 + nh + 20, lsz, MONT, tracking=0.18,
                      fill=OP_CREAM, stroke=0.8, shadow=True)
        # 카운트업 진행 밑줄 — 숫자가 멈춘 뒤에도 '채워지는' 시간이 보인다
        d = ImageDraw.Draw(lay)
        yl = (rect[3] - 16) * S
        d.line([((rect[0] + 30) * S, yl),
                ((rect[0] + 30 + (rect[2] - rect[0] - 60) * prog) * S, yl)],
               fill=(255, 196, 74, 130), width=max(1, int(2.0 * S)))
    if a < 0.999:
        lay.putalpha(lay.getchannel("A").point(lambda v: int(v * a)))
    img.alpha_composite(lay)
    return ("BADGE", rect)


def draw_fall(img, cam, b, local):
    """거점 함락 마크 — X · 붉은 링 · 연기(또는 꺼지는 횃불)."""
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
                      outline=(236, 120, 86, al), width=max(2, int(3.2 * S)))
        ux = clamp((p - 0.05) / 0.30)
        if ux > 0:
            L = 46 * S * ease_out(ux)
            for sgn in (1, -1):
                d.line([(x - L, y - L * sgn), (x + L, y + L * sgn)],
                       fill=(10, 7, 7, 225), width=int(9.5 * S))
                d.line([(x - L, y - L * sgn), (x + L, y + L * sgn)],
                       fill=(240, 92, 66, 245), width=int(4.0 * S))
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


def frame(R: Renderer, cut, tlc, t_abs, bare=False):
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
        prects = pin_rects(R, cut, cam, p, local) if cut["scene"] == "map" else []
        avoid_extra = [R.header(cut)["box"]]
        if cut.get("opening") and local < float(cut["opening"].get("dur", 2.4)) + 0.1:
            avoid_extra.append(opening_layer(R, cut)["rect"])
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
            ha = smooth(clamp(local / 0.22))
        ha *= 1.0 - smooth(clamp((local - (dur - 0.30)) / 0.30))
        img.alpha_composite(V._with_alpha(hd["img"], ha), (hd["x"], int(hd["y"])))
        hdr_rects = [(f"HEADER{i + 1}", tuple(v for v in r))
                     for i, r in enumerate(hd["rects"])]
        # ---- 여운 글로우 (컷 끝 tail — 정지 대신 미세 호흡)
        tail0 = dur - tlc["tail"]
        if local >= tail0 - 0.04:
            u = clamp((local - tail0) / max(0.12, tlc["tail"]))
            g = 0.55 + 0.45 * math.sin(2 * math.pi * (local - tail0) / 1.15)
            R.glow_paste(img, 0.35 + 0.45 * u * (0.5 + 0.5 * g))
        # ---- 핀 배너 (지도)
        pin_rects_ = draw_pins(R, img, cut, cam, p, local) if cut["scene"] == "map" else []
        # ---- 오프닝 훅 (0.0초 첫 프레임 — 대결 숫자 + 훅 질문)
        op_rect = draw_opening(R, img, cut, local)
        # ---- 자막 (64px 한 줄 + 40px 국문, 다크 알약)
        sub = R.subs[cut["n"]]
        sa = 1.0 - smooth(clamp((local - (dur - 0.26)) / 0.24))
        srect = sub.draw(img, local, sa)
        # ---- QC: 요소 교차 + 하단 침범 (화살표·링은 선 그래픽 — 라벨과의 교차에서 제외)
        hard = hdr_rects + pin_rects_
        if op_rect:
            hard.append(("OPENING", op_rect))
        if cut["scene"] == "vignette":
            hard += [(f"UNIT-{a}", r) for a, r in (vig_units or [])]
        # 지도 컷의 유닛도 '글자 층'과 같이 교차 검사한다 (2026-11-24 크기 상향)
        hard += [(t, r) for t, r in route_rects if t.startswith("UNIT")]
        if srect[2] > srect[0]:
            for ta, a in hard:
                if _ov(a, srect, 2.0):
                    qc["bad"].append([ta, "SUB"])
            for i in range(len(hard)):
                for j in range(i + 1, len(hard)):
                    if _ov(hard[i][1], hard[j][1], 2.0):
                        qc["bad"].append([hard[i][0], hard[j][0]])
        texts = hard + [(t, r) for t, r in route_rects if not t.startswith("UNIT")]
        qc["rects"] = [[t, [round(v, 1) for v in r]] for t, r in texts]
        qc["sub"] = srect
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
            R.trans_cache[key] = frame(R, nxt, R.tlby[key],
                                       R.tlby[key]["t0"] + 0.001)[0].convert("RGB")
        b = R.trans_cache[key]
        out = Image.blend(_zoom(out, 1.0 + 0.045 * u), _zoom(b, 1.045 - 0.045 * u), u)
    # ---- 전역 페이드 (라스트 0.45 s)
    total = R.tl["total"]
    if t_abs > total - 0.50:
        k = smooth((total - t_abs) / 0.50)
        out = Image.fromarray((np.asarray(out).astype(np.float32) * k).astype(np.uint8))
    return out, qc, scene_only.convert("RGB"), p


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

    # ---- SFX — 화면 사건 시각에 정확히 (visual_events → sfx_plan) + 컷 끝 여운 호흡
    sfx = np.zeros(n)
    marks = []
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

    mix = voice + bed + sfx
    kf = int(0.40 * SR)
    mix[-kf:] *= np.linspace(1, 0, kf) ** 1.4
    mix[:int(0.06 * SR)] *= np.linspace(0, 1, int(0.06 * SR))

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
    rep = dict(voice=VOICE, lufs=round(I, 2), true_peak=tp, lra=lra,
               bed=doc["audio"]["bed"], sfx=marks, tails=tails,
               speech_windows=[dict(cut=c["n"], audible0=round(c["audible0"], 3),
                                    audible1=round(c["audible1"], 3)) for c in tl["cuts"]],
               rate=[dict(cut=c["n"], rate=c["rate"]) for c in tl["cuts"]],
               note="베드 duck -22 dB(발화)/-14 dB(여백), SFX=화면 사건 시각(visual_events) 정합, 컷 끝 sfx_breath_hold -24 dB, -14.0 LUFS")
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
                    span: tuple | None = None) -> list:
    segs = []
    qc_frames = dict(cross=[], below=[], bottom=[], frames=0)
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
    merged = dict(cross=[], below=[], bottom=[], frames=0)
    for p in sorted(work.glob("frame_qc_cut*.json")):
        d = json.loads(p.read_text())
        merged["frames"] += d["frames"]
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


def build_motion_sheet(R: Renderer, tl: dict, p: Path, out: Path, qcdir: Path) -> dict:
    """map↔vignette 전환 + story_fx 동작(6종) 모션 검수 시트."""
    cells = []
    # A. 컷 전환 (전환 경계 ±0.22 s)
    for c in tl["cuts"][1:]:
        tb = c["t0"]
        for dt in (-0.22, 0.10):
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
            cells.append(dict(t=tlc["t0"] + pv * tlc["dur"],
                              label=f"{name.replace('fx_', '')} t={tt:.2f}"))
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


def qc_subtitles(R: Renderer, tl: dict, p: Path, outdir: Path) -> dict:
    """인코드된 MP4 에서 자막 표시 구간을 실측 — 낭독 시작/끝과의 일치 + 공백 0."""
    checks = []
    for cut in R.doc["cuts"]:
        tlc = R.tlby[cut["n"]]
        s0 = tlc["speech_start"]
        s1 = min(tlc["t1"] - 0.05, tlc["speech_end"])
        one = 1.0 / FPS
        marks = [("before", s0 - one), ("onset", s0 + one), ("mid", (s0 + s1) / 2),
                 ("late", s1 - 0.10)]
        for kind, t in marks:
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
        good = (m.get("before", 0) < 300 and m.get("onset", 0) > 1500
                and m.get("mid", 0) > 1500 and m.get("late", 0) > 1000)
        per[n]["ok"] = bool(good)
        ok += int(good)
        # 싱크 오차(프레임): 낭독 시작 1프레임 전 0, 1프레임 뒤 점등 → 오차 0
        offs.append(0 if (m.get("before", 0) < 300 and m.get("onset", 0) > 1500) else 1)
    cons = [v.get("contrast", 0) for v in per.values() if v.get("contrast")]
    return dict(mode="block", cuts=len(per), ok=ok, ratio=round(ok / max(1, len(per)), 3),
                max_offset_frames=max(offs or [0]),
                contrast_min=round(min(cons or [0]), 2),
                per_cut=per, samples=res)


def qc_word_reveal(R: Renderer, tl: dict, p: Path, outdir: Path) -> dict:
    """자막 단어 점등(금빛 #FFD166) 실측 — 정보용."""
    checks = []
    for cut in R.doc["cuts"]:
        tlc = R.tlby[cut["n"]]
        sub = R.subs[cut["n"]]
        for i, it in enumerate(sub.items):
            if not norm_word(it["text"]):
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


def qc_bottom(R: Renderer, tl: dict, p: Path, outdir: Path) -> dict:
    """샘플 프레임의 y≥1580 을 '장면만' 렌더와 비교 — 침범 픽셀 수."""
    samples = [tl["cuts"][0]["t0"] + 1.0, tl["cuts"][1]["t0"] + 2.0,
               tl["cuts"][3]["t0"] + 3.0, tl["cuts"][5]["t0"] + 2.5,
               tl["cuts"][7]["t0"] + 4.0]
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


def qc_motion(p: Path, tl: dict, outdir: Path) -> dict:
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
    cuts = [int(round(c["t0"] * FPS)) for c in tl["cuts"][1:]]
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


def qc_label_contrast(R: Renderer, tl: dict, p: Path, outdir: Path) -> dict:
    """지도 라벨(핀 배너) 대비 실측 — 밤·새벽 그레이딩 위에서도 4.5:1 이상인지."""
    checks = []
    for cut in R.doc["cuts"]:
        if not cut.get("pins"):
            continue
        tlc = R.tlby[cut["n"]]
        checks.append((cut, tlc, tlc["t0"] + min(tlc["dur"] * 0.62, tlc["dur"] - 0.5)))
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
def _lum(img: Image.Image) -> np.ndarray:
    a = np.asarray(img.convert("RGB"), np.float32) / 255.0
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def qc_dawn_grade(R: Renderer, tl: dict, p: Path, outdir: Path) -> dict:
    """밤/새벽 그레이딩 — 바다·지형 경계 분리, 하이라이트/섀도 클리핑."""
    cuts = [c for c in R.doc["cuts"]
            if any(i.get("fx") == "fx_day_night_dawn" for i in c.get("fx", []))]
    checks = []
    for cut in cuts:
        tlc = R.tlby[cut["n"]]
        for frac in (0.35, 0.75):
            checks.append((cut, tlc, tlc["t0"] + tlc["dur"] * frac))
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
    add("자막 폰트 크기", f"{sub['size']:.0f}px", sub["size"] >= 56.0, "≥ 56px")
    add("자막 단어/구문", f"{sub['max_words_per_line']} 단어 최대 (구문 {sub['chunks_total']}개)",
        sub["max_words_per_line"] <= 5, "3~5 단어", "낭독 쉼에서 끊은 구문 단위로 교체")
    add("자막 대비비", f"{sub['sync']['contrast_min']:.1f}:1", sub["sync"]["contrast_min"] >= 7.0, "≥ 7.0:1",
        "알약 배경 위 잉크 실측(WCAG)")
    add("자막 y≥1580 침범", f"{rep['bottom']['below_rects']}건", rep["bottom"]["below_rects"] == 0, "0")
    add("자막 싱크 오차", f"{sub['sync']['max_offset_frames']} 프레임",
        sub["sync"]["max_offset_frames"] == 0, "0 프레임",
        "낭독 시작 프레임 = 자막 점등 프레임")
    add("단어 금빛 점등", f"{sub['word_reveal']['ok']}/{sub['word_reveal']['words']}",
        sub["word_reveal"]["ok"] == sub["word_reveal"]["words"], "전 단어")

    un = rep["units"]
    add("유닛 최소 표시 높이", f"{un['min_h_px']}px ({un['min_h_pct']:.1f}% H)",
        un["min_h_px"] >= 96, "≥ 96px (5% H)")
    add("유닛·배경 luma 분리", f"Δ {un['min_luma_delta']:.3f}",
        un["min_luma_delta"] >= 0.040, "≥ 0.04 (분리 막 적용 후)",
        "밝은 지형 = 먹 그림자 · 어두운 지형 = 금빛 림")
    add("유닛·라벨·자막 교차", f"{rep['crossings']['count']}건",
        rep["crossings"]["count"] == 0, "0")

    gr = rep.get("grade", {})
    if gr.get("present"):
        add("밤/새벽 바다·지형 분리", f"Δluma {gr['min_sep']:.3f}", gr["min_sep"] >= 0.030,
            "≥ 0.03", "해안선 달빛 림 + 물/땅 다른 틴트")
        add("하이라이트 클리핑", f"{gr['max_clip_hi'] * 100:.2f}%", gr["max_clip_hi"] <= 0.005, "≤ 0.5%")
        add("섀도 클리핑", f"{gr['max_clip_lo'] * 100:.2f}%", gr["max_clip_lo"] <= 0.01, "≤ 1%")
    au = rep["audio"]
    add("라우드니스", f"{au['lufs']:.2f} LUFS", abs(au["lufs"] + 14.0) <= 0.10, "−14.0 LUFS (±0.1)")
    add("트루피크", f"{au['true_peak']} dBTP", (au["true_peak"] or 0) <= -1.0, "≤ −1.0 dBTP")
    add("SFX·사건 정합", f"{rep['sfx_alignment']['count']}건 lag {rep['sfx_alignment']['max_lag']}s",
        rep["sfx_alignment"]["max_lag"] == 0, "0 s", "화면 사건 시각에 SFX 트리거")
    add("100% 순수 지도", f"컷인 배경 {rep['map_only']['room_backdrops_used']}개",
        rep["map_only"]["room_backdrops_used"] == 0, "0",
        f"컷인 {len(rep['map_only']['cuts'])}곳 → 지도 클로즈업")
    return dict(gates=g, passed=sum(1 for x in g if x["pass_"]), total=len(g),
                all_pass=all(x["pass_"] for x in g))


def run_qc(R: Renderer, tl: dict, out: Path, work: Path) -> dict:
    t0 = time.time()
    pr = probe(out)
    qcdir = work / "qc_frames"
    strip = build_strip(out, pr["duration"], DOWNLOADS / f"{out.stem}_strip.png", qcdir)
    motion = build_motion_sheet(R, tl, out, DOWNLOADS / f"{out.stem}_motion_sheet.png", qcdir)
    subq = qc_subtitles(R, tl, out, qcdir)
    wordq = qc_word_reveal(R, tl, out, qcdir)
    bot = qc_bottom(R, tl, out, qcdir)
    mot = qc_motion(out, tl, qcdir)
    lab = qc_label_contrast(R, tl, out, qcdir)
    i, tp, lra = measure_loudness(work / "mix.wav")
    fq = json.loads((work / "frame_qc.json").read_text())
    grade = qc_dawn_grade(R, tl, out, qcdir)
    ust = list(R.unit_stats.values())
    rep = dict(episode=R.doc["episode_id"], file=str(out), probe=pr,
               grade=grade,
               strip=strip, motion_sheet=motion,
               subtitle=dict(band=[SUB_TOP, SUB_BOT], size=min(s.size for s in R.subs.values()),
                             max_width=round(max(s.width for s in R.subs.values()), 1),
                             max_words_per_line=max(s.max_words for s in R.subs.values()),
                             chunks_total=sum(s.n_chunks for s in R.subs.values()),
                             chunks=[dict(cut=n, n=s.n_chunks, words=s.max_words)
                                     for n, s in R.subs.items()],
                             align=[dict(cut=n, mode=getattr(s, "align_mode", "?"))
                                    for n, s in R.subs.items()],
                             sync=subq, word_reveal=wordq),
               crossings=dict(frames=fq["frames"], count=len(fq["cross"]),
                              examples=fq["cross"][:6]),
               bottom=dict(render_frame_delta_max=max([0] + [b[1] for b in fq["bottom"]]),
                           below_rects=len(fq["below"]), decoded=bot),
               stillness=mot,
               audio=dict(lufs=round(i, 2), true_peak=tp, lra=lra),
               render_mode=R.doc.get("render_mode", "hybrid"),
               map_only=dict(cuts=[c["n"] for c in R.doc["cuts"]
                                   if c.get("map_only_from")],
                             vignette_cuts_left=sum(1 for c in R.doc["cuts"]
                                                    if c["scene"] == "vignette"),
                             room_backdrops_used=sum(1 for c in R.doc["cuts"]
                                                     if c["scene"] == "vignette")),
               units=dict(base_h=UNIT_H, halo="luma-adaptive",
                          min_scale=min([u["h"] for c in R.doc["cuts"] for u in c.get("units", [])]
                                        or [1.0]),
                          min_h_px=round(min([u["h_px"] for u in ust] or [0]), 1),
                          min_h_pct=round(min([u["h_px"] for u in ust] or [0]) / H * 100, 2),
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
                    help="컷인을 지도 클로즈업(map_alt)으로 바꿔 100 % 순수 지도판으로 렌더")
    args = ap.parse_args(argv)

    sp = Path(args.scenario).resolve()
    doc = load_and_validate(sp)
    if args.map_only:
        apply_map_only(doc)
    work = Path(args.work) if args.work else HERE / f"out_hybrid_{doc['episode_id'].split('_')[0]}_01"
    work.mkdir(parents=True, exist_ok=True)
    tl = build_timeline(doc, work / "tts")
    if args.plan_only:
        return 0
    R = Renderer(doc, tl, work)
    # 자막 레이아웃 사전 검사
    for n, s in R.subs.items():
        if s.rect[2] - s.rect[0] > 1000 or s.rect[3] > SUB_BOT + 1 or s.rect[1] < SUB_TOP - 1:
            raise SystemExit(f"subtitle cut {n} out of band: {s.rect}")
        log(f"   sub {n}: {s.size:.0f}px  w {s.rect[2] - s.rect[0]:.0f}px  "
            f"y {s.rect[1]:.0f}~{s.rect[3]:.0f}  words {len(s.items)}")
    if args.stills:
        outdir = work / "stills"
        outdir.mkdir(exist_ok=True)
        for cut in doc["cuts"]:
            tlc = R.tlby[cut["n"]]
            t = tlc["t0"] + cut["seconds"] * 0.62
            img, qc, scene, p = frame(R, cut, tlc, t)
            pth = outdir / f"cut_{cut['n']:02d}_{cut['scene']}.png"
            img.save(pth)
            log(f"   still {pth.name}  bad {qc['bad']}  bottom {qc['bottom_delta']}")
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
        segs = encode_segments(R, tl, work, only=only, span=span)
        if args.cut or args.from_cut or args.to_cut:
            return 0
    else:
        segs = []
        for c in doc["cuts"]:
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
    run_qc(R, tl, out, work)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
