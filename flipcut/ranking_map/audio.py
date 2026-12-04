"""《GDP 2075》 오디오 — 실제 프로듀싱된 트랙 + 임팩트 SFX 샘플로 믹스한다.

기존 버전은 파이썬 합성(신스·808)만 써서 전자음·아마추어 질감이 났다. 지금은
`assets/audio/`의 **실제 녹음·프로듀싱 소스**(BGM 1트랙 + 임팩트/브람/라이저/whoosh
SFX 8종)를 그대로 쓰고, 이 파일은 **편집·타이밍·덕킹·마스터**만 담당한다.

    python3 -m flipcut.ranking_map.audio --spec flipcut/ranking_map/episodes/gdp2075.json --out mix.wav

구조 (레퍼런스 @histriphy 문법):
- 국가 1컷 = 2.6초 = **6박** → BGM을 138.46 BPM으로 정확히 맞춘다(피치 유지 타임스트레치).
  그래야 컷마다 임팩트가 박 위에 떨어진다.
- 인트로 3.2초는 BGM 본체의 **로우패스 스윕 + 볼륨 램프**(필터가 열리는 빌드) → 3.2초에 풀 드롭.
- 컷마다 임팩트(2종 교대) + 직전 whoosh, 몽타주는 임팩트를 얇게 깔고, 29.2/36.2에 라이저.
- 임팩트 순간 BGM을 덕킹(사이드체인 근사)해서 타격이 드러나게 한다.
- 마스터: 22 Hz 하이패스 → loudnorm 2패스 **-14.5 LUFS / TP -2.4 dBTP**(AAC 인코딩 후 실측 -2.0 dBTP 이하).

라이선스: `assets/audio/LICENSE.md` (BGM = Mixkit Stock Music Free License, SFX = Freesound CC0).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
TARGET_BED_DB = -22.5          # BGM 베드 기준 RMS(dBFS) — 마스터 -14.5 LUFS에서 약 -18 LU 아래
ROOT = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(ROOT, "assets", "audio")


def ffmpeg():
    for p in ("/workspace/bin/ffmpeg", "/usr/local/bin/ffmpeg", "ffmpeg"):
        if os.path.sep not in p or os.path.exists(p):
            return p
    return "ffmpeg"


# ---------------------------------------------------------------- io
def load(path):
    """파일 → (n, 2) float32 @48 kHz. 디코딩은 ffmpeg에 맡긴다(mp3/wav 공통)."""
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"{path} 없음 — `python3 flipcut/ranking_map/tools/fetch_audio.py`로 에셋을 받아라")
    p = subprocess.run([ffmpeg(), "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR),
                        "-f", "f32le", "-"], capture_output=True)
    if p.returncode != 0 or not p.stdout:
        raise RuntimeError("decode failed: %s\n%s" % (path, p.stderr.decode()[:400]))
    return np.frombuffer(p.stdout, dtype=np.float32).reshape(-1, 2).copy()


def write_wav(path, x, bits=24):
    import wave
    y = np.clip(x, -1.0, 1.0)
    if bits == 16:
        data = (y * 32767).astype("<i2").tobytes()
        sw = 2
    else:
        i24 = np.ascontiguousarray((y.reshape(-1) * 8388607).astype("<i4"))
        data = i24.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
        sw = 3
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(sw)
        w.setframerate(SR)
        w.writeframes(data)


# ---------------------------------------------------------------- dsp bits
def hp(x, fc, order=2):
    sos = butter(order, fc / (SR / 2), btype="high", output="sos")
    return sosfilt(sos, x, axis=0)


def sweep_lowpass(x, f0, f1, block=256):
    """시변 1차 로우패스(블록별 계수) — 필터가 열리는 인트로 빌드용."""
    y = np.zeros_like(x)
    fc = np.linspace(f0, f1, max(1, math.ceil(len(x) / block)))
    prev = np.zeros(x.shape[1], np.float32)
    for i in range(len(fc)):
        a = 1.0 - math.exp(-2.0 * math.pi * fc[i] / SR)
        s = i * block
        e = min(len(x), s + block)
        seg = x[s:e]
        out = np.empty_like(seg)
        for j in range(len(seg)):
            prev = prev + a * (seg[j] - prev)
            out[j] = prev
        y[s:e] = out
    return y


def add(buf, sig, at, gain=1.0, pan=0.0):
    """버퍼에 신호를 더한다. pan -1(좌)~+1(우), 등출력 팬."""
    i = int(round(at * SR))
    if i >= len(buf) or i + len(sig) <= 0:
        return
    s0 = max(0, -i)
    j = max(0, i)
    m = min(len(sig) - s0, len(buf) - j)
    if m <= 0:
        return
    mon = sig.mean(1) if sig.ndim == 2 else sig
    gl = math.cos((pan + 1) * math.pi / 4) * math.sqrt(2)
    gr = math.sin((pan + 1) * math.pi / 4) * math.sqrt(2)
    buf[j:j + m, 0] += mon[s0:s0 + m] * gain * gl
    buf[j:j + m, 1] += mon[s0:s0 + m] * gain * gr


def limit_peaks(x, thresh_db=-12.0, lookahead=0.004, release=0.09):
    """베드의 킥 트랜지언트만 눌러 크레스트를 낮춘다(룩어헤드 피크 리미터)."""
    thr = 10 ** (thresh_db / 20.0)
    mon = np.abs(x).max(1)
    la = max(1, int(lookahead * SR))
    peak = np.maximum(mon, np.concatenate([mon[la:], np.zeros(la, mon.dtype)]))
    gain = np.minimum(1.0, thr / (peak + 1e-9))
    # 릴리즈 평활
    a = math.exp(-1.0 / (release * SR))
    out = np.empty_like(gain)
    prev = 1.0
    for i in range(len(gain)):
        g = gain[i]
        prev = g if g < prev else a * prev + (1 - a) * g
        out[i] = prev
    return x * out[:, None]


def cut_short(sig, dur=0.45, fade=0.25):
    """몽타주처럼 0.7초 간격으로 쏠 때 쓰는 짧은 타격(긴 잔향을 잘라 겹침을 막는다)."""
    n = min(len(sig), int(dur * SR))
    out = sig[:n].copy()
    f = int(min(fade, dur * 0.8) * SR)
    if f > 1:
        out[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.5
    return out


def add_swell(buf, sig, t_peak, gain=1.0):
    """스웰(라이저)을 '자기 피크'가 t_peak에 오도록 놓는다."""
    i = int(np.argmax(np.abs(sig).max(1)))
    add(buf, sig, t_peak - i / SR, gain)


def duck_gain(n, hits, attack=0.012, hold=0.045, release=0.22):
    """컷 순간 BGM을 눌러주는 게인 커브(0..1). hits = [(t, depth_db), ...]"""
    g = np.ones(n, np.float32)
    for t, depth in hits:
        i0 = int(max(0, (t - attack) * SR))
        if i0 >= n:
            continue
        d = 1.0 - 10 ** (-abs(depth) / 20.0)
        na, nh = int(attack * SR), int(hold * SR)
        nr = int(release * SR)
        seg = min(n, i0 + na + nh + nr) - i0
        env = np.zeros(seg, np.float32)
        a = min(na, seg)
        env[:a] = np.linspace(0, 1, a) if a else env[:a]
        h = min(seg, na + nh)
        if h > na:
            env[na:h] = 1.0
        if seg > h:
            env[h:] = np.exp(-np.arange(seg - h) / max(1.0, nr / 3.0))
        g[i0:i0 + seg] *= (1.0 - d * env)
    return g


def stretch(x, factor):
    """피치 유지 템포 변경(rubberband). factor = 원본BPM/목표BPM (>1이면 느리게)."""
    if abs(factor - 1.0) < 0.0015:
        return x
    tmp_in = "/tmp/_rm_stretch_in.wav"
    tmp_out = "/tmp/_rm_stretch_out.wav"
    write_wav(tmp_in, x, bits=16)
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-i", tmp_in, "-af",
                    "rubberband=tempo=%.6f:pitch=1.0" % (1.0 / factor), "-ac", "2",
                    "-ar", str(SR), tmp_out], check=True)
    return load(tmp_out)


def compress(x, thresh_db=-20.0, ratio=3.0, attack=0.008, release=0.18, makeup_db=0.0):
    """간단한 피드포워드 컴프레서 — BGM의 큰 킥 트랜지언트를 눌러 임팩트가 드러나게 한다."""
    mon = np.abs(x).max(1)
    env = np.empty_like(mon)
    a = math.exp(-1.0 / (attack * SR))
    r = math.exp(-1.0 / (release * SR))
    prev = 0.0
    for i in range(len(mon)):                       # 1차 엔벨로프 (어택/릴리즈 비대칭)
        v = mon[i]
        c = a if v > prev else r
        prev = c * prev + (1 - c) * v
        env[i] = prev
    lvl = 20 * np.log10(env + 1e-6)
    over = np.maximum(0.0, lvl - thresh_db)
    gain = 10 ** (-(over * (1 - 1.0 / ratio)) / 20.0)
    return x * gain[:, None] * (10 ** (makeup_db / 20.0))


def rms_db(x, t0=None, t1=None):
    seg = x if t0 is None else x[int(t0 * SR):int(t1 * SR)]
    return 20 * math.log10(math.sqrt(float((seg ** 2).mean())) + 1e-12)


# ---------------------------------------------------------------- timeline
def timeline(spec):
    sec = spec["sections"]
    t = 0.0
    cuts = []
    t += sec["intro"]
    rank = []
    for _ in spec["rank"]:
        rank.append(t)
        cuts.append(("rank", t))
        t += sec["rank"]
    montage = []
    for _ in spec["rank"]:
        montage.append(t)
        cuts.append(("montage", t))
        t += sec["montage"]
    finale = t
    cuts.append(("finale", t))
    t += sec["finale"]
    return dict(dur=t, intro=sec["intro"], rank=rank, montage=montage,
                montage_start=montage[0], finale=finale, cuts=cuts)


# ---------------------------------------------------------------- mix
def build(spec, cue=None, bgm_gain_db=0.0, fx_gain_db=0.0, verbose=True):
    tl = timeline(spec)
    dur = tl["dur"]
    n = int(round(dur * SR))
    cue = cue or json.load(open(os.path.join(ASSETS, "bgm", "cue.json")))
    target_bpm = 6.0 * 60.0 / spec["sections"]["rank"]          # 컷 1개 = 6박

    # --- BGM: 템포 맞추고 드롭을 intro 끝(3.2s)에 앉힌다
    bgm = load(os.path.join(ASSETS, cue["file"]))
    f = cue["bpm"] / target_bpm
    bgm = stretch(bgm, f)
    bos = int(round(cue["drop"] / f * SR))
    seg = bgm[bos:bos + n]
    if len(seg) < n:                                            # 트랙이 짧으면 이어붙임
        reps = math.ceil(n / max(1, len(seg)))
        seg = np.tile(seg, (reps, 1))[:n]
    bed = seg.astype(np.float32).copy()

    # 인트로: 로우패스가 열리는 빌드 (0 → 1.0 비율로 게인 회복)
    intro_n = int(tl["intro"] * SR)
    if intro_n > 0:
        # 808·킥 저역을 걷어내고(하이패스) 위쪽만 남긴 뒤 필터가 열리게 한다
        top = hp(bed[:intro_n], 165.0, order=2)
        opened = sweep_lowpass(top, 260.0, 5200.0)
        ramp = np.linspace(0.0, 1.0, intro_n)[:, None] ** 1.6
        bed[:intro_n] = opened * (0.14 + 0.86 * ramp)

    # --- SFX
    sfx = {k: load(os.path.join(ASSETS, "sfx", k + ".wav"))
           for k in ("impact_deep_01", "impact_deep_02", "braam_hit", "sub_drop",
                     "riser_cine", "riser_sub", "whoosh_low", "whoosh_air")}
    fx = np.zeros((n, 2), np.float32)
    hits = []                                                   # (t, duck dB)

    add(fx, sfx["braam_hit"], 0.00, 0.12)                       # 첫 프레임 저역 앵커
    add(fx, sfx["whoosh_air"], 0.10, 0.12)
    add_swell(fx, sfx["riser_cine"], tl["intro"], 0.30)
    hits.append((0.0, 2.5))
    # 드롭 = 첫 국가 컷
    add(fx, sfx["braam_hit"], tl["intro"], 0.50)
    add(fx, sfx["impact_deep_01"], tl["intro"], 0.46)
    add(fx, sfx["whoosh_low"], tl["intro"] - 0.42, 0.34)
    hits.append((tl["intro"], 6.0))

    for i, t in enumerate(tl["rank"]):
        s = sfx["impact_deep_01"] if i % 2 == 0 else sfx["impact_deep_02"]
        g = 0.33 if i % 2 == 0 else 0.29
        add(fx, s, t, g)
        add(fx, sfx["whoosh_low"], t - 0.40, 0.16)
        hits.append((t, 4.2))
    short_a = cut_short(sfx["impact_deep_01"], 0.42, 0.22)
    short_b = cut_short(sfx["impact_deep_02"], 0.42, 0.22)
    for i, t in enumerate(tl["montage"]):
        add(fx, short_b if i % 2 else short_a, t, 0.34 if i % 2 else 0.38)
        if i % 3 == 0:
            add(fx, sfx["whoosh_air"], t - 0.18, 0.08)
        hits.append((t, 4.5))
    # 빌드업 → 몽타주, 몽타주 → 히어로
    add_swell(fx, sfx["riser_sub"], tl["montage_start"], 0.30)
    add(fx, sfx["impact_deep_01"], tl["montage_start"], 0.36)
    hits.append((tl["montage_start"], 4.5))
    add_swell(fx, sfx["riser_cine"], tl["finale"], 0.52)
    add_swell(fx, sfx["riser_sub"], tl["finale"], 0.26)
    # 히어로 = 최대 타격
    add(fx, sfx["braam_hit"], tl["finale"], 0.74)
    add(fx, sfx["sub_drop"], tl["finale"], 0.50)
    add(fx, sfx["impact_deep_01"], tl["finale"], 0.50)
    add(fx, sfx["whoosh_low"], tl["finale"] - 0.45, 0.28)
    hits.append((tl["finale"], 7.0))

    bed = compress(bed, thresh_db=-20.0, ratio=3.2, attack=0.006, release=0.16)
    bed = limit_peaks(bed, thresh_db=-13.0)
    bed *= duck_gain(n, hits, release=0.22)[:, None]
    # 벤치마크 구간(컷 사이 0.6초) 실측 RMS로 베드 레벨을 고정한다
    t0 = min(tl["rank"][0] + 1.1, dur - 1.0)
    probe = bed[int(t0 * SR):int((t0 + 0.6) * SR)]
    bed *= 10 ** ((TARGET_BED_DB + bgm_gain_db - rms_db(probe)) / 20.0)
    fx *= 10 ** (fx_gain_db / 20.0)

    mix = bed + fx
    build.last = {"bed": bed, "fx": fx, "hits": hits}
    mix = hp(mix, 22.0, order=2)
    pk = float(np.abs(mix).max())
    if pk > 10 ** (-1.0 / 20):
        mix *= (10 ** (-1.0 / 20) / pk)
    # 인/아웃 페이드
    fi, fo = int(0.12 * SR), int(0.45 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)[:, None]
    mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
    if verbose:
        print("timeline", {k: tl[k] for k in ("dur", "intro", "montage_start", "finale")})
        print("bgm bpm %.2f -> %.2f (x%.4f), drop %.2fs" % (cue["bpm"], target_bpm, f, cue["drop"]))
    return mix, tl


# ---------------------------------------------------------------- master
def loudnorm(path, target=-14.5, tp=-2.4, lra=11.0):
    """ffmpeg loudnorm 2패스 — 측정 → 선형 게인 + 리미터."""
    p = subprocess.run([ffmpeg(), "-hide_banner", "-i", path, "-af",
                        f"loudnorm=I={target}:TP={tp}:LRA={lra}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    txt = p.stderr
    js = txt[txt.rfind("{"):txt.rfind("}") + 1]
    m = json.loads(js)
    af = (f"loudnorm=I={target}:TP={tp}:LRA={lra}:"
          f"measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:"
          f"offset={m['target_offset']}:linear=true")
    tmp = path.replace(".wav", "_ln.wav")
    subprocess.run([ffmpeg(), "-hide_banner", "-y", "-i", path, "-af", af,
                    "-ar", str(SR), "-c:a", "pcm_s24le", tmp], check=True, capture_output=True)
    return tmp, m


def measure(path):
    """실측: 통합 라우드니스 · LRA · 트루피크 (ebur128)."""
    p = subprocess.run([ffmpeg(), "-hide_banner", "-i", path, "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True)
    t = p.stderr
    out = {}
    for key, tag in (("I", "Integrated loudness"), ("LRA", "Loudness range"), ("TP", "True peak")):
        i = t.find(tag)
        if i > 0:
            out[key] = t[i:i + 240].split("\n")[1].split(":")[1].strip()
    return out


def cut_report(fx, tl):
    """컷 시각 대비 SFX 타격의 실제 어택 위치(ms) — 배치가 밀리지 않았는지 검사."""
    m = np.abs(fx).max(1)
    hop = int(0.001 * SR)
    env = np.array([m[i:i + hop].max() for i in range(0, len(m), hop)])
    rows = []
    for kind, t in tl["cuts"]:
        i0 = int(max(0, (t - 0.010) * SR / hop))
        i1 = int(min(len(env), (t + 0.080) * SR / hop))
        seg = env[i0:i1]
        if not len(seg) or seg.max() <= 0:
            rows.append({"kind": kind, "cut": round(t, 3), "attack_ms": None})
            continue
        j = i0 + int(np.argmax(seg >= 0.25 * seg.max()))
        rows.append({"kind": kind, "cut": round(t, 3),
                     "attack_ms": round((j * hop / SR - t) * 1000.0, 1),
                     "fx_peak_dbfs": round(20 * math.log10(float(seg.max()) + 1e-9), 1)})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", default=None, help="QC JSON 경로")
    ap.add_argument("--bgm-gain", type=float, default=0.0, help="BGM 레벨 보정 dB")
    ap.add_argument("--fx-gain", type=float, default=0.0, help="SFX 레벨 보정 dB")
    ap.add_argument("--no-loudnorm", action="store_true")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    mix, tl = build(spec, bgm_gain_db=a.bgm_gain, fx_gain_db=a.fx_gain)
    write_wav(a.out, mix, bits=24)
    if not a.no_loudnorm:
        tmp, m = loudnorm(a.out)
        os.replace(tmp, a.out)
    m = measure(a.out)
    rows = cut_report(build.last["fx"], tl)
    worst = max((r for r in rows if r["attack_ms"] is not None), key=lambda r: abs(r["attack_ms"]))
    report = {"file": a.out, "spec": spec.get("id"), "timeline": {k: tl[k] for k in
              ("dur", "intro", "montage_start", "finale")},
              "loudness": m, "cuts": rows, "worst_cut_attack_ms": worst["attack_ms"],
              "cut_count": len(rows)}
    print(json.dumps({k: report[k] for k in ("loudness", "worst_cut_attack_ms", "cut_count")},
                     ensure_ascii=False))
    if a.report:
        json.dump(report, open(a.report, "w"), ensure_ascii=False, indent=2)
        print("report", a.report)


if __name__ == "__main__":
    main()
